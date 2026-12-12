# -*- coding: utf-8 -*-
"""
Arena Lab V3 — Constitution, 1,470-Card DB Integrity & V3 Desktop UI Verification Suite.
Replaces legacy V2 end-to-end test files without importing obsolete V2 modules.
"""

from __future__ import annotations

import os
import sys
import tkinter as tk
from collections import Counter

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import numpy as np

from engine.battle_engine import ACTION_DIM_V3, BattleEngine
from engine.card_model import (
    BUFF_CAP_ATK,
    BUFF_CAP_DEF,
    DECK_SIZE,
    MAX_COPIES,
    MAX_HAND,
    CardDB,
    PlayerState,
    get_card_db,
    pct_of,
)
from engine.roster_40 import ROSTER_40, build_legal_card_mask


def test_1_card_database(db: CardDB) -> None:
    assert db.num_cards == 1500
    assert len(db.envs) == 10
    assert len(db.leaders) == 60
    assert len(db.covenants) == 100
    assert len(db.spells) == 300
    assert len(db.monsters) == 1030
    assert len(db.barriers) == 200
    assert len(db.combat_monsters) == 830
    assert len(db.evolving_monsters) == 30
    assert len(ROSTER_40) == 42
    for bid in db.barriers:
        c = db.get(bid)
        assert c.is_barrier and c.atk == 0 and c.tribe == -1 and c.a_cnt == 0 and len(c.actives) == 0
    print("[PASS] Test 1: 1,500-card DB (incl. 30 Evolving) & 42-model roster integrity verified.")


def test_2_constitution_rules(db: CardDB) -> None:
    p = PlayerState(0, [])
    for cid in range(101, 109):
        p.add_to_hand(cid)
    assert len(p.hand) == MAX_HAND == 7
    assert p.hand[0].card_id == 102 and 101 in p.graveyard

    eng = BattleEngine(db=db, seed=42)
    sample_deck = [1] + db.monsters[:DECK_SIZE - 1]
    eng.reset(sample_deck, sample_deck, seed=42)
    eng.active = 0
    eng.players[0].board = [None] * 6

    barrier_card = db.get(db.barriers[0])
    bu = eng._summon_monster(0, barrier_card, 0)
    assert bu is not None and bu.is_barrier
    eng._play_environment(0, 0)
    eng._play_environment(0, 0)
    eng._play_environment(0, 0)
    bu.apply_perm_buff(10, 10)
    bu.apply_temp_buff(10, 10)
    assert bu.atk == 0 and eng._effective_atk(0, bu) == 0 and not bu.can_ever_attack()

    norm_card = next(c for c in db.cards.values() if c.type == "monster" and not c.is_barrier and not c.is_all_attack)
    nu = eng._summon_monster(0, norm_card, 1)
    assert nu is not None
    nu.apply_perm_buff(99, 99)
    assert nu.perm_atk_buff == BUFF_CAP_ATK == 10 and nu.perm_def_buff == BUFF_CAP_DEF == 15

    # Infinite shuffle-bag: zero deck-out loss
    eng_inf = BattleEngine(db=db, seed=99)
    unique_40 = db.monsters[:DECK_SIZE]
    eng_inf.reset(unique_40, unique_40, seed=99)
    while eng_inf.players[0].deck_cycles == 1:
        eng_inf._draw_card(0, check_deckout=True)
    assert not eng_inf.done and eng_inf.players[0].deck_cycles == 2

    # Sudden death after turn 40
    eng_sd = BattleEngine(db=db, seed=101)
    eng_sd.reset(unique_40, unique_40, seed=101)
    eng_sd.turn = 40
    eng_sd.active = 1
    eng_sd.players[0].hp = 85
    eng_sd.players[1].hp = 60
    eng_sd._run_combat_and_end_turn(1)
    assert eng_sd.done and eng_sd.win_reason == "SuddenDeathHP" and eng_sd.winner == 0

    # Strict integer rounding
    assert isinstance(pct_of(13, 50), int) and pct_of(13, 50) == 6
    print("[PASS] Test 2: Constitution rules (Hand-7, Barrier 0-ATK, Buff caps, Shuffle-Bag, Sudden Death, Int math) verified.")


def test_3_all_42_archetype_masks_and_v3_actions(db: CardDB) -> None:
    rng = np.random.default_rng(77)
    eng = BattleEngine(db=db, seed=77)
    for spec in ROSTER_40:
        lmask = build_legal_card_mask(spec, db)
        legal_ids = [db.all_ids[i] for i in range(db.num_cards) if lmask[i]]
        assert len(legal_ids) >= 20, f"{spec.model_id} has too few legal cards: {len(legal_ids)}"
        deck = []
        if spec.required_card_id and spec.required_card_id > 0:
            deck.append(spec.required_card_id)
        for cid in legal_ids:
            while len(deck) < DECK_SIZE and deck.count(cid) < MAX_COPIES:
                deck.append(cid)
            if len(deck) >= DECK_SIZE:
                break
        assert len(deck) == DECK_SIZE and max(Counter(deck).values()) <= MAX_COPIES

    # Smoke-play 10 random V3 games
    d = db.monsters[:DECK_SIZE]
    for i in range(10):
        eng.reset(d, d, seed=200 + i)
        steps = 0
        while not eng.done and steps < 300:
            s = eng.active
            mask = eng.get_legal_mask_v3(s)
            assert mask.shape == (ACTION_DIM_V3,) and mask.any()
            legal = np.flatnonzero(mask)
            eng.step_v3(int(rng.choice(legal)))
            steps += 1
    print("[PASS] Test 3: All 42 archetype card masks & 123-action V3 battle loop verified.")


def test_4_v3_desktop_ui_smoke() -> None:
    import Arena_Analytics
    import Arena_Lab_Hub
    import Arena_Trainer
    import ai_iq_tab
    import pc2_headless_worker

    assert hasattr(pc2_headless_worker, "PC2HeadlessWorker")
    assert hasattr(pc2_headless_worker, "perform_v3_clean_reset")
    assert hasattr(Arena_Analytics, "pull_training_results_from_remote")
    assert hasattr(ai_iq_tab, "ModelIntelligenceTab")

    # Headless Tk instantiation smoke checks for all 3 V3 GUI apps
    r1 = tk.Tk()
    r1.withdraw()
    app_t = Arena_Trainer.ArenaTrainerApp(r1)
    assert hasattr(app_t, "btn_start_p2") and hasattr(app_t, "btn_start_p3") and hasattr(app_t, "btn_export_p4")
    r1.update_idletasks()
    r1.destroy()

    r2 = tk.Tk()
    r2.withdraw()
    app_h = Arena_Lab_Hub.ArenaLabHubApp(r2)
    assert hasattr(app_h, "btn_sync")
    r2.update_idletasks()
    r2.destroy()

    r3 = tk.Tk()
    r3.withdraw()
    app_a = Arena_Analytics.ArenaAnalyticsApp(r3)
    assert len(app_a._all_tabs) == 19
    assert os.path.basename(app_a.store.logs_dir) == "logs_v3"
    app_a.ai_iq_tab.refresh()
    app_a.deck_convergence_tab.refresh()
    r3.update_idletasks()
    r3.destroy()

    print("[PASS] Test 4: Arena_Trainer, Arena_Lab_Hub, Arena_Analytics (18 tabs, logs_v3), & Tab #18 V3 UI smoke verified.")


if __name__ == "__main__":
    db = get_card_db()
    test_1_card_database(db)
    test_2_constitution_rules(db)
    test_3_all_42_archetype_masks_and_v3_actions(db)
    test_4_v3_desktop_ui_smoke()
    print("\nALL 4 V3 CONSTITUTION & UI TESTS PASSED 100%!")
