# -*- coding: utf-8 -*-
"""
Comprehensive end-to-end verification test suite for Arena_Lab_V2.
Tests all 2,270 cards, strict integer rounding, Constitution rules, all 40 models,
Free-10 disjointness, Warm-Start promotion, PPO training loop, Advisor, and UI modules.
"""

from __future__ import annotations

import os
import shutil
import sys
import tempfile
import time

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import numpy as np

from engine import ai_brain
from engine.ai_brain import DeckDrafter, ModelBrain, get_warm_start_info, promote_model_to_warm_start_base
from engine.battle_engine import ACTION_DIM, OBS_DIM, BattleEngine
from engine.card_model import (
    BUFF_CAP_ATK,
    BUFF_CAP_DEF,
    DECK_SIZE,
    MAX_COPIES,
    MAX_HAND,
    CardDB,
    MatchResult,
    MatchTelemetry,
    PlayerState,
    get_card_db,
    pct_of,
)
from engine.roster_40 import (
    ROSTER_40,
    build_legal_card_mask,
    compute_match_reward,
    get_model_spec,
)
from trainer.session_runner import (
    build_berger_schedule,
    load_league_state,
    run_mandatory_fair_league,
    run_match_session,
    suggest_matchups,
)
from trainer.stats_store import StatsStore


def test_1_card_database(db: CardDB) -> None:
    assert db.num_cards == 1470
    assert len(db.envs) == 10
    assert len(db.leaders) == 60
    assert len(db.covenants) == 100
    assert len(db.spells) == 300
    assert len(db.monsters) == 1000
    assert len(db.barriers) == 200
    assert len(db.combat_monsters) == 800

    for bid in db.barriers:
        c = db.get(bid)
        assert c.is_barrier and c.atk == 0 and c.tribe == -1 and c.a_cnt == 0 and len(c.actives) == 0

    all_atk_cards = [c for c in db.cards.values() if c.is_all_attack]
    assert len(all_atk_cards) == 10, f"Expected 10 All-Attack cards, got {len(all_atk_cards)}"
    print("[PASS] Test 1: 1,470-card DB integrity (10 Envs, 60 Leaders, 100 Covenants, 300 Spells, 800 Combat + 200 Neutral Barriers)")


def test_2_constitution_rules(db: CardDB) -> None:
    # 2a. Max Hand = 7 burns oldest card to Graveyard
    p = PlayerState(0, [])
    for cid in range(101, 109):
        p.add_to_hand(cid)
    assert len(p.hand) == MAX_HAND == 7
    assert p.hand[0].card_id == 102
    assert p.hand[-1].card_id == 108
    assert 101 in p.graveyard
    assert p.telemetry.cards_burned_hand7 == 1

    # 2b. Barrier 0 ATK locked forever (even under Fire Arena L3, perm/temp buff, Stat Flip)
    eng = BattleEngine(db=db, seed=42)
    sample_deck = [1] + db.monsters[:49]
    eng.reset(sample_deck, sample_deck, seed=42)
    eng.players[0].board = [None] * 6
    barrier_card = db.get(db.barriers[0])
    bu = eng._summon_monster(0, barrier_card, 0)
    assert bu is not None and bu.is_barrier
    eng._play_environment(0, 0)  # Fire L1
    eng._play_environment(0, 0)  # Fire L2
    eng._play_environment(0, 0)  # Fire L3 (+6 ATK to non-barriers)
    bu.apply_perm_buff(10, 10)
    bu.apply_temp_buff(10, 10)
    assert bu.atk == 0
    assert eng._effective_atk(0, bu) == 0
    assert not bu.can_ever_attack()
    # Cast Stat Flip spell targeting slot 0 -> must NOT raise Barrier ATK!
    sf_card = next(c for c in db.cards.values() if c.type == "spell" and c.spell_ops and c.spell_ops.get("kind") == "stat_flip")
    eng._cast_spell(0, sf_card, 0)
    assert bu.atk == 0 and eng._effective_atk(0, bu) == 0

    # 2c. All-Attack ATK locked forever
    aa_card = next(c for c in db.cards.values() if c.is_all_attack)
    aau = eng._summon_monster(0, aa_card, 1)
    assert aau is not None and aau.atk_locked
    orig_a = aau.base_atk
    aau.apply_perm_buff(10, 10)
    aau.apply_temp_buff(10, 0)
    assert aau.atk == orig_a
    assert eng._effective_atk(0, aau) == orig_a

    # 2d. Permanent buff cap (+10 ATK / +15 DEF)
    norm_card = next(c for c in db.cards.values() if c.type == "monster" and not c.is_barrier and not c.is_all_attack)
    nu = eng._summon_monster(0, norm_card, 2)
    assert nu is not None
    nu.apply_perm_buff(99, 99)
    assert nu.perm_atk_buff == BUFF_CAP_ATK == 10
    assert nu.perm_def_buff == BUFF_CAP_DEF == 15

    # 2e. Undying 1 DEF once-per-game save
    nu.undying_ready = True
    nu.undying_used = False
    eng._damage_unit(0, nu, 999, source_side=1)
    assert nu.deff == 1 and nu.undying_used and not nu.undying_ready
    eng._damage_unit(0, nu, 1, source_side=1)
    assert nu.deff == 0

    # 2f. Hydra Split strict integer rounding on odd stats
    hydra_card = next(c for c in db.cards.values() if c.type == "monster" and any(pa.get("kind") == "hydra_split" for pa in c.passives))
    hu = eng._summon_monster(0, hydra_card, 3)
    assert hu is not None
    hu.atk = 13
    hu.deff = 17
    hu.max_def = 20
    eng._damage_unit(0, hu, 2, source_side=1)  # Survives at 15 DEF -> splits!
    clones = [u for u in eng.players[0].board_units() if u.name == "Hydra Head"]
    assert len(clones) == 1
    assert isinstance(clones[0].atk, int) and isinstance(clones[0].deff, int)
    assert clones[0].atk == pct_of(13, 50) and clones[0].deff == pct_of(15, 50)

    # 2g. Devour <= 3 Mana restriction
    eng.players[1].board = [None] * 6
    high_card = next(c for c in db.cards.values() if c.type == "monster" and not c.is_barrier and c.mana >= 5)
    low_card = next(c for c in db.cards.values() if c.type == "monster" and not c.is_barrier and c.mana <= 2)
    hi_u = eng._summon_monster(1, high_card, 0)
    assert eng._find_devour_target(0, hu) is None or eng._find_devour_target(0, hu)[1].mana <= 3
    lo_u = eng._summon_monster(1, low_card, 1)
    dt = eng._find_devour_target(0, hu)
    assert dt is not None and dt[1] is lo_u and dt[1].mana <= 3

    # 2h. Infinite Shuffle-Bag (ZERO Deck-Out loss; all 40 cards drawn per cycle, then Cycle 2 refills!)
    eng_inf = BattleEngine(db=db, seed=99)
    unique_40 = db.monsters[:DECK_SIZE]
    eng_inf.reset(unique_40, unique_40, seed=99)
    seen_cycle1 = set(hc.card_id for hc in eng_inf.players[0].hand)
    while eng_inf.players[0].deck_cycles == 1:
        eng_inf._draw_card(0, check_deckout=True)
        if eng_inf.players[0].deck_cycles == 1:
            seen_cycle1.add(eng_inf.players[0].hand[-1].card_id)
    assert not eng_inf.done, "Infinite Shuffle-Bag must NEVER cause Deck-Out loss!"
    assert eng_inf.players[0].deck_cycles == 2
    assert len(seen_cycle1) == DECK_SIZE, f"Expected all {DECK_SIZE} cards to appear in Cycle 1, got {len(seen_cycle1)}"

    # 2i. Sudden Death Penalty after Turn 40 (-100 HP to BOTH players per round; higher HP wins on double KO!)
    eng_sd = BattleEngine(db=db, seed=101)
    eng_sd.reset(unique_40, unique_40, seed=101)
    eng_sd.turn = 40
    eng_sd.active = 1
    eng_sd.players[0].hp = 85
    eng_sd.players[1].hp = 60
    eng_sd._run_combat_and_end_turn(1)  # Advances to Turn 41 -> BOTH take -100 HP!
    assert eng_sd.done and eng_sd.win_reason == "SuddenDeathHP" and eng_sd.winner == 0

    # 2j. Shared Environment Permanence & Symmetric Upgrade/Downgrade/Neutralize Rule
    eng_env = BattleEngine(db=db, seed=202)
    eng_env.reset(unique_40, unique_40, seed=202)
    assert eng_env.env_id == -1 and eng_env.env_level == 0
    eng_env._play_environment(0, 0)  # Player 0 plays Fire -> Lv1
    assert eng_env.env_id == 0 and eng_env.env_level == 1
    eng_env._play_environment(1, 0)  # Player 1 plays Fire -> Lv2 (shared!)
    assert eng_env.env_id == 0 and eng_env.env_level == 2
    eng_env._play_environment(0, 0)  # Player 0 plays Fire -> Lv3
    assert eng_env.env_id == 0 and eng_env.env_level == 3
    for t in range(15):
        eng_env._begin_turn(t % 2)
        assert eng_env.env_id == 0 and eng_env.env_level == 3, "Environment must remain permanent across turns!"
    eng_env._play_environment(1, 1)  # Opponent plays Water -> Downgrades Fire Lv3 -> Lv2
    assert eng_env.env_id == 0 and eng_env.env_level == 2
    eng_env._play_environment(0, 2)  # Player plays Nature -> Downgrades Fire Lv2 -> Lv1
    assert eng_env.env_id == 0 and eng_env.env_level == 1
    eng_env._play_environment(1, 1)  # Opponent plays Water at Lv1 -> Cancels back to Neutral (-1)
    assert eng_env.env_id == -1 and eng_env.env_level == 0

    print("[PASS] Test 2: All Constitution rules verified (Hand-7 burn, Barrier 0-ATK, All-Attack, Buff Caps, Undying 1 DEF, Hydra Int, Devour <=3, Infinite Shuffle-Bag, Turn 40+ Sudden Death, Shared Permanent Environment)")


def test_3_all_40_models_and_free10_disjoint(db: CardDB) -> None:
    drafter = DeckDrafter(db)
    rng = np.random.default_rng(123)

    free_claimed: set = set()
    for spec in ROSTER_40:
        excl = free_claimed if spec.category == "Free" else None
        lmask = build_legal_card_mask(spec, db, free_excluded_ids=excl)
        deck = drafter.build_deck(lmask, spec.required_card_id, deterministic=False, rng=rng)
        assert len(deck) == DECK_SIZE, f"{spec.model_id}: got {len(deck)} cards"

        # Max 3 copies
        from collections import Counter
        cnts = Counter(deck)
        assert max(cnts.values()) <= MAX_COPIES, f"{spec.model_id}: exceeded 3 copies"

        # Category-specific constraints
        if spec.category in ("Playstyle", "Blitz"):
            assert int(lmask.sum()) == 1470
        elif spec.category == "Environment":
            if spec.required_card_id and spec.required_card_id > 0:
                assert spec.required_card_id in deck
            for cid in deck:
                c = db.get(cid)
                if c.type == "monster":
                    assert (c.element == spec.sub_index) or c.is_barrier, f"{spec.model_id} drafted foreign element monster {cid}"
        elif spec.category == "Tribe":
            for cid in deck:
                c = db.get(cid)
                if c.type == "monster":
                    assert (c.tribe == spec.sub_index) or c.is_barrier, f"{spec.model_id} drafted foreign tribe monster {cid}"
        elif spec.category == "Free":
            overlap = free_claimed.intersection(deck)
            assert len(overlap) == 0, f"{spec.model_id} overlapped Free-10 cards: {overlap}"
            free_claimed.update(deck)

    assert len(ROSTER_40) == 42, f"Expected 42 models, got {len(ROSTER_40)}"
    print(f"[PASS] Test 3: All 42 models (incl. Blitz_42) drafted legal {DECK_SIZE}-card decks! Free-10 claimed {len(free_claimed)} strictly disjoint unique cards (0 overlaps).")


def test_4_strict_integers_across_40_full_battles(db: CardDB) -> None:
    drafter = DeckDrafter(db)
    rng = np.random.default_rng(777)
    eng = BattleEngine(db=db, seed=777)
    full_mask = np.ones(db.num_cards, dtype=np.bool_)

    t0 = time.perf_counter()
    for i in range(40):
        d0 = drafter.build_deck(full_mask, deterministic=False, rng=rng)
        d1 = drafter.build_deck(full_mask, deterministic=False, rng=rng)
        eng.reset(d0, d1, seed=1000 + i)
        steps = 0
        while not eng.done and steps < 1500:
            obs = eng.get_obs()
            lmask = eng.get_legal_mask()
            assert obs.shape == (OBS_DIM,) and np.all(np.isfinite(obs))
            assert lmask.shape == (ACTION_DIM,) and lmask[0]
            legal_idxs = np.flatnonzero(lmask)
            act = int(rng.choice(legal_idxs))
            eng.step(act)
            steps += 1

            # Assert ZERO fractional stats anywhere on board or commanders
            for s in (0, 1):
                pl = eng.players[s]
                assert isinstance(pl.hp, int) and isinstance(pl.mana, int)
                for u in pl.board_units():
                    assert isinstance(u.atk, int) and isinstance(u.deff, int) and isinstance(u.max_def, int)
                    ea = eng._effective_atk(s, u)
                    assert isinstance(ea, int)
                    if u.is_barrier:
                        assert u.atk == 0 and ea == 0
        if not eng.done:
            eng._finish(0, "Guard")

    dt = time.perf_counter() - t0
    print(f"[PASS] Test 4: 40 full battles simulated cleanly in {dt:.2f}s ({40.0/dt:.1f} matches/sec) with 100% strict integer stats & Barrier 0-ATK invariant!")


def test_5_end_to_end_training_and_warm_start(db: CardDB) -> None:
    tmp_dir = tempfile.mkdtemp(prefix="arena_lab_v2_test_")
    old_saved = ai_brain.SAVED_MODELS_DIR
    old_ws = ai_brain.WARM_START_PATH
    try:
        ai_brain.SAVED_MODELS_DIR = os.path.join(tmp_dir, "saved_models")
        ai_brain.WARM_START_PATH = os.path.join(ai_brain.SAVED_MODELS_DIR, "warm_start_base", "fighter_base.pt")
        store = StatsStore(logs_dir=os.path.join(tmp_dir, "logs"))

        # Phase A: Train Free_01 vs Free_02 for 16 matches (1 full background PPO + Drafter batch)
        res1 = run_match_session(
            model_a_id="free_01",
            model_b_id="free_02",
            num_matches=16,
            cpu_preset="Fast (75% CPU)",
            use_warm_start=True,
            batch_size=8,
            db=db,
            store=store,
        )
        assert res1["completed"] == 16
        store.reload()
        d_f1 = set(store.free10_decks["free_01"])
        d_f2 = set(store.free10_decks["free_02"])
        assert len(d_f1) > 10 and len(d_f2) > 10
        assert d_f1.isdisjoint(d_f2), f"Free_01 & Free_02 settled decks overlapped: {d_f1 & d_f2}"

        # Phase B: 1-Click Promote Free_01 to Warm-Start Base
        ws_path = promote_model_to_warm_start_base("free_01", db)
        assert os.path.isfile(ws_path)
        info = get_warm_start_info()
        assert info is not None and info["source_model_id"] == "free_01"

        # Phase C: Train Style (Bastion) vs Environment (Fire) using Warm-Start Base
        res2 = run_match_session(
            model_a_id="style_bastion",
            model_b_id="env_fire",
            num_matches=8,
            cpu_preset="Balanced (55% CPU)",
            use_warm_start=True,
            batch_size=8,
            db=db,
            store=store,
        )
        assert res2["completed"] == 8
        assert res2["warm_started_a"] is True and res2["warm_started_b"] is True

        # Phase D: Train Model #41 (Glitch_41 Anomaly Hunter) vs Free_01 and verify Excitement & Anomaly telemetry!
        res3 = run_match_session(
            model_a_id="anomaly_glitch",
            model_b_id="free_01",
            num_matches=8,
            cpu_preset="Fast (75% CPU)",
            use_warm_start=True,
            batch_size=8,
            db=db,
            store=store,
        )
        assert res3["completed"] == 8
        store.reload()
        assert store.excitement["total_matches"] == 32
        assert store.excitement["avg_excitement"] > 0.0

        # Phase E: Smart Matchup Advisor check
        sugs = suggest_matchups(store, limit=6)
        assert len(sugs) >= 4
        print(
            f"[PASS] Test 5: End-to-end PPO + Drafter + Warm-Start + Free-10 Disjoint + Glitch_41 Anomaly Hunter + Excitement Lab verified! "
            f"(Avg Excitement: {store.excitement['avg_excitement']:.1f}/100, Anomalies Logged: {len(store.excitement['anomalies'])})"
        )
    finally:
        ai_brain.SAVED_MODELS_DIR = old_saved
        ai_brain.WARM_START_PATH = old_ws
        shutil.rmtree(tmp_dir, ignore_errors=True)


def test_6_ui_modules_import() -> None:
    import Arena_Analytics
    import Arena_Lab_Hub
    import Arena_Trainer
    import export_to_unity
    import pc2_headless_worker
    assert hasattr(Arena_Trainer, "ArenaTrainerApp")
    assert hasattr(Arena_Analytics, "ArenaAnalyticsApp")
    assert hasattr(Arena_Lab_Hub, "ArenaLabHubApp")
    assert hasattr(pc2_headless_worker, "PC2HeadlessWorker")
    assert hasattr(export_to_unity, "export_42_neural_brains_and_roster")
    print("[PASS] Test 6: All V2 UI, Hub, PC2 Worker & Unity Exporter modules imported cleanly!")


def test_7_blitz42_and_berger_league_crash_resume(db: CardDB) -> None:
    from collections import Counter
    import pc2_headless_worker

    # 1. Verify Blitz_42 win-only speed reward & anti-reward-hacking on losses
    blitz_spec = get_model_spec("blitz_42")
    assert blitz_spec.category == "Blitz"

    def _mk_res(winner: int, turns: int) -> MatchResult:
        t0, t1 = MatchTelemetry(), MatchTelemetry()
        t0.final_hp = 500 if winner == 0 else 0
        t1.final_hp = 500 if winner == 1 else 0
        t0.max_hp_end = 500
        t1.max_hp_end = 500
        return MatchResult(
            winner=winner,
            turns=turns,
            win_reason="HP0",
            telemetry=(t0, t1),
            final_hp=(t0.final_hp, t1.final_hp),
            decks=([], []),
        )

    rew_fast, st_fast = compute_match_reward(blitz_spec, _mk_res(0, 5), 0)
    rew_mid, st_mid = compute_match_reward(blitz_spec, _mk_res(0, 12), 0)
    rew_slow, st_slow = compute_match_reward(blitz_spec, _mk_res(0, 18), 0)
    rew_loss_fast, st_loss = compute_match_reward(blitz_spec, _mk_res(1, 3), 0)
    assert st_fast == 1.0 and rew_fast > 1.50
    assert abs(st_mid - 0.5) < 1e-6 and rew_mid > rew_slow
    assert st_slow == 0.0
    assert st_loss == 0.0 and rew_loss_fast < -0.9, f"Fast loss must NOT receive speed bonus: {rew_loss_fast}, {st_loss}"

    # 2. Verify Berger Schedule exact symmetry across 42 models (41 rounds x 21 pairs = 861 unique pairs)
    sched = build_berger_schedule(season=1)
    assert len(sched) == 861
    pair_sets = {frozenset((a, b)) for _, a, b in sched}
    assert len(pair_sets) == 861
    round_counts = Counter(r for r, _, _ in sched)
    assert len(round_counts) == 41 and all(v == 21 for v in round_counts.values())
    model_apps = Counter()
    for _, a, b in sched:
        assert a != b
        model_apps[a] += 1
        model_apps[b] += 1
    assert len(model_apps) == 42 and all(v == 41 for v in model_apps.values())

    # 3. Verify mid-pair stop/crash checkpoint & exact resume + Clean Full League Reset (Warm-Start OFF)
    tmp_dir = tempfile.mkdtemp(prefix="arena_league_resume_")
    old_saved = ai_brain.SAVED_MODELS_DIR
    old_ws = ai_brain.WARM_START_PATH
    try:
        saved_dir = os.path.join(tmp_dir, "saved_models")
        logs_dir = os.path.join(tmp_dir, "logs")
        ai_brain.SAVED_MODELS_DIR = saved_dir
        ws_dir = os.path.join(saved_dir, "warm_start_base")
        os.makedirs(ws_dir, exist_ok=True)
        ai_brain.WARM_START_PATH = os.path.join(ws_dir, "fighter_base.pt")
        with open(ai_brain.WARM_START_PATH, "wb") as f:
            f.write(b"stale_warm_start")

        store = StatsStore(logs_dir=logs_dir, saved_models_dir=saved_dir)

        # Part A: Stop mid-pair at exact 6 matches out of block_n=10
        r1 = run_mandatory_fair_league(
            target_matches=6,
            block_n=10,
            cpu_preset="Fast (75% CPU)",
            batch_size=2,
            db=db,
            store=store,
            resume_if_exists=True,
        )
        assert r1["league_matches_done"] == 6
        assert r1["pair_index"] == 0 and r1["pair_matches_done"] == 6

        # Part B: Simulate crash -> resume up to target=14 (must run 4 remaining in Pair 0 + 4 in Pair 1)
        st = load_league_state(store)
        assert st["use_warm_start"] is False
        st["status"] = "running"
        from trainer.session_runner import save_league_state
        save_league_state(store, st)

        r2 = run_mandatory_fair_league(
            target_matches=14,
            block_n=10,
            cpu_preset="Fast (75% CPU)",
            batch_size=2,
            db=db,
            store=store,
            resume_if_exists=True,
        )
        assert r2["resumed"] is True
        assert r2["league_matches_done"] == 14
        assert r2["pair_index"] == 1 and r2["pair_matches_done"] == 4
        assert r2["matches_run_this_call"] == 8

        # Verify actual logged matches per pair match exact 10 & 4
        p0_a, p0_b = sched[0][1], sched[0][2]
        p1_a, p1_b = sched[1][1], sched[1][2]
        store.reload()
        assert sum(r["matches"] for r in store.roster.values()) // 2 == 14

        # Part C: Clean Full League Reset removes league_state.json, stats, AND warm_start_base
        reset_res = pc2_headless_worker.perform_smart_v22_reset(tmp_dir, archive_warm_start=True)
        assert reset_res["archived_logs"] >= 1
        assert not os.path.exists(ai_brain.WARM_START_PATH)
        assert load_league_state(store) == {}
        store.reload()
        assert sum(r["matches"] for r in store.roster.values()) == 0
        print(
            f"[PASS] Test 7: Blitz_42 win-only speed reward, 42-model Berger symmetry (861 pairs, 41 rounds), "
            f"mid-pair crash resume ({p0_a}/{p0_b} -> {p1_a}/{p1_b}), & Clean League Reset verified!"
        )
    finally:
        ai_brain.SAVED_MODELS_DIR = old_saved
        ai_brain.WARM_START_PATH = old_ws
        shutil.rmtree(tmp_dir, ignore_errors=True)


def test_8_balance_global_vs_h2h_explorer(db: CardDB) -> None:
    import tkinter as tk
    from balance_tab import ArchetypeBalanceTab, analyze_global_vs_h2h

    # Construct synthetic roster & head-to-head illustrating the exact user dilemma:
    # - Fire (env_fire): 50% Global WR, yet 76% vs Ghosts and 24% vs Water -> "deadly_h2h" (needs Tech Card, NOT overall nerf!)
    # - Water (env_water): 50% Global WR, 76% vs Fire and 40% vs Ghosts
    # - Ghosts (tribe_ghosts): 50% Global WR, 60% vs Water (healthy!) and 24% vs Fire
    # - Free_01 (free_01): 66% Global WR -> "op_global" (needs Tab-17 card nerf)
    # - Blitz_42 (blitz_42): 50% Global WR, healthy 55%/45% H2H -> "balanced"
    roster = {
        "env_fire": {"matches": 200, "wins": 100, "elo": 1005.0},
        "env_water": {"matches": 200, "wins": 100, "elo": 1002.0},
        "tribe_ghosts": {"matches": 200, "wins": 100, "elo": 998.0},
        "free_01": {"matches": 200, "wins": 132, "elo": 1180.0},
        "blitz_42": {"matches": 200, "wins": 100, "elo": 1000.0},
    }
    h2h = {
        "env_fire|env_water": {"a": "env_fire", "b": "env_water", "m": 100, "wa": 24, "wb": 76, "d": 0},
        "env_fire|tribe_ghosts": {"a": "env_fire", "b": "tribe_ghosts", "m": 100, "wa": 76, "wb": 24, "d": 0},
        "env_water|tribe_ghosts": {"a": "env_water", "b": "tribe_ghosts", "m": 100, "wa": 40, "wb": 60, "d": 0},
        "blitz_42|free_01": {"a": "blitz_42", "b": "free_01", "m": 50, "wa": 23, "wb": 27, "d": 0},
    }
    res = analyze_global_vs_h2h(roster, h2h)
    by_id = {r["model_id"]: r for r in res["model_rows"]}
    assert by_id["env_fire"]["diag_tag"] == "deadly_h2h", by_id["env_fire"]
    assert "Tech" in by_id["env_fire"]["decision"]
    assert abs(by_id["env_fire"]["h2h_spread"] - 52.0) < 1e-6
    assert by_id["free_01"]["diag_tag"] == "op_global", by_id["free_01"]
    assert by_id["blitz_42"]["diag_tag"] == "balanced", by_id["blitz_42"]
    assert len(res["pair_rows"]) == 4
    # Top pairwise row should be 76% - 24% recommending Tech Card (since both sides ~50% global)
    assert "Tech" in res["pair_rows"][0]["advice"]

    # Live Tkinter UI render test on ArchetypeBalanceTab with synthetic data
    tmp_dir = tempfile.mkdtemp(prefix="arena_bal_ui_")
    try:
        store = StatsStore(logs_dir=tmp_dir, read_only=False)
        store.roster.update({k: dict(store.roster[k], **v) for k, v in roster.items()})
        store.head_to_head = h2h
        r = tk.Tk()
        r.withdraw()
        tab = ArchetypeBalanceTab(r, db, store)
        tab.refresh()
        r.update_idletasks()
        assert len(tab.bal_tree.get_children()) == 14
        assert len(tab.model_h2h_tree.get_children()) == 42
        assert len(tab.h2h_pairs_tree.get_children()) == 4
        tab._set_h2h_filter("deadly_h2h")
        assert len(tab.model_h2h_tree.get_children()) >= 3
        tab._set_h2h_filter("all")
        tab._select_model_profile("env_fire")
        assert len(tab.cv_h2h_profile.find_all()) > 2
        tab._set_chart_mode("Special")
        r.update_idletasks()
        r.destroy()
        print("[PASS] Test 8: Balance Tab Global (45-55%) vs Pairwise H2H Explorer, Tech vs Tab-17 classification, & live canvas rendering verified!")
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def test_9_ai_iq_tab_and_human_tiers(db: CardDB) -> None:
    import random as _rnd
    import tkinter as tk
    from ai_iq_tab import (
        ModelIntelligenceTab,
        SmartHeuristicPlayer,
        classify_human_tier,
        compute_model_iq_score,
        run_roster_iq_benchmark,
    )

    # 1. Verify Human Skill Tier mapping & IQ formula
    iq_gm, _ = compute_model_iq_score(92.0, 78.0, 84.0, 32.0, 16.0, 42.0, 50000)
    assert iq_gm is not None and iq_gm >= 82.0
    assert classify_human_tier(iq_gm, 92.0, 78.0)[0] == "grandmaster"

    iq_pro, _ = compute_model_iq_score(78.0, 60.0, 68.0, 42.0, 10.0, 22.0, 25000)
    assert iq_pro is not None and 68.0 <= iq_pro < 82.0
    assert classify_human_tier(iq_pro, 78.0, 60.0)[0] == "pro"

    iq_mid, _ = compute_model_iq_score(68.0, 46.0, 60.0, 62.0, 4.0, 6.0, 11000)
    assert iq_mid is not None
    assert classify_human_tier(iq_mid, 68.0, 46.0)[0] in ("mid", "novice")

    # 2. Verify SmartHeuristicPlayer executes valid BattleEngine actions cleanly
    rng = _rnd.Random(2026)
    heur = SmartHeuristicPlayer(db, rng)
    eng = BattleEngine(db, seed=2026)
    d = [spec.required_card_id or 1 for spec in ROSTER_40[:1]] * 2
    from engine.roster_40 import get_model_spec
    drafter = DeckDrafter(db)
    s0 = get_model_spec("free_01")
    deck_t = drafter.build_deck(build_legal_card_mask(s0, db), 0, deterministic=True)
    eng.reset(deck_t, deck_t, seed=99)
    steps = 0
    while not eng.done and steps < 120:
        sd = eng.active
        lmask = eng.get_legal_mask(sd)
        act = heur.select_action(eng, sd, lmask)
        assert lmask[act], f"Heuristic picked illegal action {act}"
        eng.step(act)
        steps += 1

    # 2b. Verify OnePlyTacticalPlayer executes valid BattleEngine actions deterministically
    from engine.iq_evaluator import OnePlyTacticalPlayer, evaluate_head_to_head_paired
    oneply = OnePlyTacticalPlayer(db)
    eng.reset(deck_t, deck_t, seed=99)
    act_1 = oneply.select_action(eng, eng.active, eng.get_legal_mask(eng.active))
    act_2 = oneply.select_action(eng, eng.active, eng.get_legal_mask(eng.active))
    assert act_1 == act_2 and eng.get_legal_mask(eng.active)[act_1], "OnePlyTacticalPlayer must be 100% deterministic & legal!"

    # 3. Verify non-destructive 42-model V4 Fixed-Ruler benchmark & Tab 18 UI rendering in temp dir
    tmp_dir = tempfile.mkdtemp(prefix="arena_iq_tab_")
    try:
        saved_dir = os.path.join(tmp_dir, "saved_models")
        logs_dir = os.path.join(tmp_dir, "logs")
        os.makedirs(saved_dir, exist_ok=True)
        os.makedirs(logs_dir, exist_ok=True)
        res = run_roster_iq_benchmark(db, saved_models_dir=saved_dir, games_per_model_mode=1)
        assert len(res["models"]) == 42
        assert res["total_games"] >= 42 * 6
        sample_m = res["models"]["free_05"]
        assert "combat_elo" in sample_m and "elo_ci_half" in sample_m and "vs_oneply_wr" in sample_m
        assert "deck_power_wr" in sample_m and "puzzle_acc_pct" in sample_m

        store = StatsStore(logs_dir=logs_dir, saved_models_dir=saved_dir, read_only=False)
        r = tk.Tk()
        r.withdraw()
        tab = ModelIntelligenceTab(r, db, store)
        tab.cache_path = os.path.join(tmp_dir, "iq_cache_test.json")
        tab._save_cache(res)
        tab.refresh()
        r.update_idletasks()
        assert len(tab.iq_tree.get_children()) == 42
        assert len(tab.cv_hero.find_all()) > 2
        assert len(tab.cv_ladder.find_all()) > 4
        tab._set_filter("free")
        assert len(tab.iq_tree.get_children()) == 10
        tab._set_filter("top")
        tab._set_filter("all")
        assert len(tab.iq_tree.get_children()) == 42
        r.destroy()
        print("[PASS] Test 9: Tab #18 V4 Fixed-Ruler (OnePly, Paired Elo +/- CI, Deck Power, 42-model UI) verified!")
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def test_10_monster_820_relocate_and_949_sacrifice(db: CardDB) -> None:
    # Verify card #820 (relocate_self) & #949 (sac_ally_draw2) Excel/Python/mask/execution guards
    c820 = db.get(820)
    c949 = db.get(949)
    assert c820.actives and c820.actives[0]["kind"] == "relocate_self"
    assert c949.actives and c949.actives[0]["kind"] == "sac_ally_draw2"

    eng = BattleEngine(db=db, seed=101)
    sample_deck = [1] + db.monsters[:49]
    eng.reset(sample_deck, sample_deck, seed=101)
    p0 = eng.players[0]
    p0.board = [None] * 6
    eng.players[1].board = [None] * 6

    # --- 1. #820 relocate_self moves when empty slot exists, locks when board full or rooted ---
    u820 = eng._summon_monster(0, c820, 0)
    assert u820 is not None
    p0.mana = 5
    mask = eng.get_legal_mask(0)
    assert mask[50], "#820 relocate_self must be legal when board has empty slots and not rooted"
    eng.step(50)
    assert p0.mana == 4
    assert u820.slot != 0 and p0.board[0] is None and p0.board[u820.slot] is u820

    # Fill remaining 5 slots -> board completely full -> relocate_self MUST be locked!
    filler = next(db.get(cid) for cid in db.monsters if cid not in (820, 949))
    for s in range(6):
        if p0.board[s] is None:
            eng._summon_monster(0, filler, s)
    u820.skill_uses_this_turn = [0, 0]
    p0.mana = 5
    act_820 = 50 + u820.slot * 2
    assert not eng.get_legal_mask(0)[act_820], "#820 relocate_self MUST lock when board is full"
    eng._use_active_skill(0, u820.slot, 0)
    assert p0.mana == 5 and u820.skill_uses_this_turn[0] == 0, "Blocked relocate_self must not spend mana"

    # Open slot 1 again, but root #820 -> relocate_self MUST remain locked!
    free_sl = next(s for s in range(6) if s != u820.slot)
    p0.board[free_sl] = None
    u820.rooted = 1
    assert not eng.get_legal_mask(0)[act_820], "#820 relocate_self MUST lock when Rooted"
    eng._use_active_skill(0, u820.slot, 0)
    assert p0.mana == 5

    # --- 2. #949 sac_ally_draw2 requires another ally + hand room + no draw ban, sacrifices ally & draws 2 ---
    p0.board = [None] * 6
    u949 = eng._summon_monster(0, c949, 0)
    assert u949 is not None
    p0.mana = 5
    p0.hand = p0.hand[:3]
    p0.no_draw_turns = 0
    assert not eng.get_legal_mask(0)[50], "#949 needs another ally to sacrifice"
    eng._use_active_skill(0, 0, 0)
    assert p0.mana == 5 and p0.board[0] is u949

    ally = eng._summon_monster(0, filler, 1)
    assert ally is not None
    # Hand full (7) -> blocked
    while len(p0.hand) < MAX_HAND:
        p0.add_to_hand(filler.id)
    assert not eng.get_legal_mask(0)[50], "#949 must lock when hand is already full (7/7)"
    eng._use_active_skill(0, 0, 0)
    assert p0.mana == 5 and p0.board[1] is ally

    # Hand has space, draw blocked -> locked
    p0.hand = p0.hand[:3]
    p0.no_draw_turns = 1
    assert not eng.get_legal_mask(0)[50], "#949 must lock when drawing is banned"
    eng._use_active_skill(0, 0, 0)
    assert p0.mana == 5 and p0.board[1] is ally

    # Valid conditions -> sacrifices ally & draws 2 cards
    p0.no_draw_turns = 0
    assert eng.get_legal_mask(0)[50]
    hand_before = len(p0.hand)
    eng.step(50)
    assert p0.mana == 4
    assert p0.board[0] is u949 and u949.deff > 0
    assert p0.board[1] is None, "Chosen/other ally must be sacrificed"
    assert len(p0.hand) == hand_before + 2, f"Expected +2 cards drawn, got {len(p0.hand) - hand_before}"
    print("[PASS] Test 10: #820 (relocate_self full/rooted lock) & #949 (sac_ally_draw2 sacrifice + 2 draw + guards) verified!")


def test_11_iq_improvement_league_zero_logs_and_auto_stop(db: CardDB) -> None:
    import tkinter as tk
    import pc2_headless_worker
    from Arena_Trainer import ArenaTrainerApp
    from trainer.session_runner import (
        load_iq_league_state,
        run_iq_improvement_league,
        run_match_session,
    )

    tmp_dir = tempfile.mkdtemp(prefix="arena_iq_league_")
    old_saved = ai_brain.SAVED_MODELS_DIR
    old_ws = ai_brain.WARM_START_PATH
    try:
        logs_dir = os.path.join(tmp_dir, "logs")
        saved_dir = os.path.join(tmp_dir, "saved_models")
        os.makedirs(logs_dir, exist_ok=True)
        os.makedirs(saved_dir, exist_ok=True)
        ai_brain.SAVED_MODELS_DIR = saved_dir
        ai_brain.WARM_START_PATH = os.path.join(saved_dir, "warm_start_base", "fighter_base.pt")

        store = StatsStore(logs_dir=logs_dir, saved_models_dir=saved_dir, read_only=False)
        store.save_all()

        # 1. Verify record_logs=False + freeze_b=True trains ONLY Model A with ZERO log pollution
        res_s = run_match_session(
            model_a_id="free_01",
            model_b_id="free_02",
            num_matches=4,
            cpu_preset="Fast (75% CPU)",
            use_warm_start=False,
            batch_size=4,
            db=db,
            store=store,
            record_logs=False,
            freeze_b=True,
        )
        assert res_s["completed"] == 4
        b_a = ModelBrain.load_or_create("free_01", db, use_warm_start=False)
        b_b = ModelBrain.load_or_create("free_02", db, use_warm_start=False)
        assert b_a.matches_trained == 4, f"Expected Model A=4 trained matches, got {b_a.matches_trained}"
        assert b_b.matches_trained == 0, f"Frozen teacher Model B must remain 0m, got {b_b.matches_trained}"
        assert sum(r["matches"] for r in store.roster.values()) == 0
        assert not os.path.exists(store.history_path), "IQ training must NOT create match_history.jsonl!"
        assert len(store.head_to_head) == 0 and len(store.card_stats) == 0

        # 2. Verify automatic IQ Improvement League auto-schedules weak model + stops cleanly at target/cap with ZERO logs
        import inspect
        from engine.iq_evaluator import DEFAULT_RELIABLE_EVAL_GAMES, IQ_EVAL_VERSION, evaluate_single_model_iq, load_iq_audit_cache_entry, load_model_brain_and_deck
        from trainer.session_runner import _snapshot_best_brain, _restore_best_brain
        assert DEFAULT_RELIABLE_EVAL_GAMES == 20
        assert inspect.signature(run_iq_improvement_league).parameters["eval_games_per_mode"].default == 20

        # Verify Best-Brain Rollback Guard restores brain.pt & settled_deck.json after simulated collapse
        _snapshot_best_brain(saved_dir, "free_01", overwrite=True)
        pt_p = os.path.join(saved_dir, "free_01", "brain.pt")
        orig_pt = open(pt_p, "rb").read()
        with open(pt_p, "wb") as f:
            f.write(b"CORRUPTED_REGRESSION")
        assert _restore_best_brain(saved_dir, "free_01") is True
        assert open(pt_p, "rb").read() == orig_pt, "Best-Brain Rollback Guard must restore exact brain.pt bytes!"

        # Deterministic isolation: evaluating the exact same brain twice yields bit-identical IQ scores (even with 35%-blunder mode)
        b_det, dk_det, foc_det = load_model_brain_and_deck("free_01", db, saved_dir)
        ev1 = evaluate_single_model_iq(b_det, dk_det, foc_det, db, games_per_mode=4, seed=20261125)
        ev2 = evaluate_single_model_iq(b_det, dk_det, foc_det, db, games_per_mode=4, seed=20261125)
        assert ev1["eval_version"] == IQ_EVAL_VERSION and ev1["iq_score"] == ev2["iq_score"]
        assert ev1["vs_blunder_wr"] == ev2["vs_blunder_wr"] and ev1["vs_heuristic_wr"] == ev2["vs_heuristic_wr"]

        sm_auto = run_iq_improvement_league(
            target_iq_override=None,
            cpu_preset="Fast (75% CPU)",
            eval_games_per_mode=1,
            max_total_matches=4,
            max_stagnant_blocks=2,
            max_block_n=4,
            batch_size=4,
            db=db,
            store=store,
            resume_if_exists=False,
        )
        assert sm_auto["matches_run_this_call"] == 4
        assert not os.path.exists(store.history_path), "IQ League must leave match_history.jsonl absent!"
        iq_ckpt = load_iq_audit_cache_entry([os.path.join(logs_dir, "ai_iq_audit_cache.json")], saved_dir)
        assert isinstance(iq_ckpt, dict) and len(iq_ckpt.get("models", {})) == 42, "IQ League must populate synced Tab #18 audit cache!"
        iq_state_ckpt = load_iq_league_state(store)
        assert iq_state_ckpt.get("mode") == "iq_improvement" and iq_state_ckpt.get("record_logs") is False
        assert int(iq_state_ckpt.get("eval_version", 0)) == IQ_EVAL_VERSION
        assert float(iq_state_ckpt.get("target_iq", 0.0)) >= 68.0

        # Auto-stop immediately when all models already meet target IQ
        sm_done = run_iq_improvement_league(
            target_iq_override=0.0,
            cpu_preset="Fast (75% CPU)",
            eval_games_per_mode=1,
            max_total_matches=16,
            db=db,
            store=store,
            resume_if_exists=False,
        )
        assert sm_done["already_reached"] is True and sm_done["reached_count"] == 42 and sm_done["remaining_count"] == 0

        # 3. Verify perform_logs_only_reset_keep_brains clears logs cleanly WITHOUT losing brains OR auto-recovering fake stats
        lr_res = pc2_headless_worker.perform_logs_only_reset_keep_brains(tmp_dir)
        assert lr_res["kept_brains"] >= 1
        b_a_after = ModelBrain.load_or_create("free_01", db, use_warm_start=False)
        assert b_a_after.matches_trained >= 4, "Smart brains MUST stay intact after logs-only reset!"
        store_reloaded = StatsStore(logs_dir=logs_dir, saved_models_dir=saved_dir, read_only=False)
        assert sum(r["matches"] for r in store_reloaded.roster.values()) == 0, "Offset must prevent fake recovery backfill!"

        # 4. Smoke-check ArenaTrainerApp UI has IQ League button, Target selector, & Logs Reset button
        r = tk.Tk()
        r.withdraw()
        app = ArenaTrainerApp(r)
        assert hasattr(app, "btn_start_iq_league") and hasattr(app, "btn_logs_reset")
        assert list(app.iq_target_combo["values"]) == ["Auto (Smart Top-25%)", "10%", "20%", "30%", "40%", "50%", "60%", "70%", "80%", "90%", "100%"]
        assert app._parse_iq_target_override() is None
        app.iq_target_var.set("70%")
        assert app._parse_iq_target_override() == 70.0
        app.iq_target_var.set("100%")
        assert app._parse_iq_target_override() == 100.0
        r.update_idletasks()
        r.destroy()
        print("[PASS] Test 11: IQ Improvement League (auto-schedule, zero logs, frozen teacher, keep-brains logs reset, Trainer UI) verified!")
    finally:
        ai_brain.SAVED_MODELS_DIR = old_saved
        ai_brain.WARM_START_PATH = old_ws
        shutil.rmtree(tmp_dir, ignore_errors=True)


if __name__ == "__main__":
    db = get_card_db()
    test_1_card_database(db)
    test_2_constitution_rules(db)
    test_3_all_40_models_and_free10_disjoint(db)
    test_4_strict_integers_across_40_full_battles(db)
    test_5_end_to_end_training_and_warm_start(db)
    test_6_ui_modules_import()
    test_7_blitz42_and_berger_league_crash_resume(db)
    test_8_balance_global_vs_h2h_explorer(db)
    test_9_ai_iq_tab_and_human_tiers(db)
    test_10_monster_820_relocate_and_949_sacrifice(db)
    test_11_iq_improvement_league_zero_logs_and_auto_stop(db)
    print("\nALL 11 END-TO-END TESTS PASSED 100%!")
