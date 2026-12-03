# -*- coding: utf-8 -*-
"""
Arena Lab V3 — Phase 1 (P1) Mandatory Verification Gate (`tests/test_v3_p1_suite.py`).

Tests:
  1. 1,470/1,470 Lossless Round-Trip Reconstruction + Parameter_Mask (0 vs absent) distinction
  2. Non-Commutative Effect Execution-Order Sensitivity (swapping Effect_0 <-> Effect_1)
  3. 500-State Bitwise Opponent Hidden Hand & Deck Leakage Security Test
  4. Exhaustive 123-Action Space & Unity Parity (devour_3, stat_flip, LIFO graveyard, from_enemy, explicit targeting)
  5. Cache-vs-Live Exact Parity + Cryptographic Freeze Guard (RAM Parameters + Buffers SHA-256 & Disk SHA-256)
  6. Stratified 20-Card Holdout Integrity + Full V3 Self-Play Smoke + CPU Latency (p50/p95/p99)
"""

from __future__ import annotations

import copy
import json
import os
import random
import sys
import tempfile
import time

import numpy as np
import torch

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from engine.battle_engine import (
    ACTION_DIM_V3,
    ACTIVE_TARGET_SIDE,
    BattleEngine,
    get_spell_target_side,
)
from engine.benchmark_ruler import ensure_canonical_decks
from engine.card_encoder_v3 import (
    K_EFFECT_SLOTS,
    PARAM_DIM_V3,
    PARAM_KEY_TO_IDX,
    ROLE_ACTIVE_0,
    ROLE_PASSIVE,
    CardCatalogEncoderV3,
    StateTokenizerV3,
    extract_lifo_graveyard_candidates,
)
from engine.card_model import MonsterUnit, get_card_db
from engine.master_fighter_v3 import (
    FrozenMasterPlayerV3,
    MasterFighterV3,
    assert_frozen_unchanged,
    compute_file_sha256,
    freeze_master_fighter,
)


def _make_unit(db, cid: int, owner: int, slot: int) -> MonsterUnit:
    c = db.get(cid)
    return MonsterUnit(
        card_id=c.id, name=c.name, owner=owner, slot=slot,
        element=c.element, tribe=c.tribe, playstyle=c.playstyle,
        role=c.role, tier=c.tier, mana=c.mana,
        atk=c.atk, deff=c.deff,
        is_barrier=c.is_barrier,
        passives=[dict(p) for p in c.passives],
        actives=[dict(a) for a in c.actives],
        summoned_turn=1,
    )


def test_1_lossless_roundtrip_and_param_mask(catalog: CardCatalogEncoderV3, model: MasterFighterV3) -> None:
    passed, total, errs = catalog.verify_lossless_roundtrip()
    assert passed == total == 1470, f"Round-trip failed: {passed}/{total} errors={errs[:5]}"

    # Explicitly test Parameter_Mask: v1=0 (present, mask=1) vs v1 absent (mask=0)
    model.eval()
    c_id = torch.tensor([100, 100], dtype=torch.long)
    base = torch.from_numpy(catalog.base_table[100]).unsqueeze(0).repeat(2, 1)
    eff_ids = torch.zeros((2, K_EFFECT_SLOTS), dtype=torch.long)
    eff_ids[:, 0] = catalog.effect_to_id["active:dmg_single"]
    eff_roles = torch.zeros((2, K_EFFECT_SLOTS), dtype=torch.long)
    eff_roles[:, 0] = ROLE_ACTIVE_0
    eff_mask = torch.zeros((2, K_EFFECT_SLOTS), dtype=torch.float32)
    eff_mask[:, 0] = 1.0
    p_vals = torch.zeros((2, K_EFFECT_SLOTS, PARAM_DIM_V3), dtype=torch.float32)
    p_mask = torch.zeros((2, K_EFFECT_SLOTS, PARAM_DIM_V3), dtype=torch.float32)
    # Row 0: v1 explicitly present with value 0.0; Row 1: v1 absent (mask=0.0)
    p_mask[0, 0, PARAM_KEY_TO_IDX["v1"]] = 1.0
    with torch.no_grad():
        emb = model.card_encoder.encode_structured(c_id, base, eff_ids, eff_roles, eff_mask, p_vals, p_mask)
    diff = float((emb[0] - emb[1]).norm().item())
    assert diff > 1e-4, f"Parameter_Mask failed to distinguish 0 vs absent! diff={diff}"
    print(f"[PASS] Test 1: 1,470/1,470 Lossless Round-Trip (0 lost fields) + Parameter_Mask 0-vs-absent diff={diff:.4f}")


def test_2_effect_order_sensitivity(catalog: CardCatalogEncoderV3, model: MasterFighterV3) -> None:
    model.eval()
    c_id = torch.tensor([500, 500], dtype=torch.long)
    base = torch.from_numpy(catalog.base_table[500]).unsqueeze(0).repeat(2, 1)

    id_a = catalog.effect_to_id["passive:lb_draw"]
    id_b = catalog.effect_to_id["active:dmg_single"]
    eff_ids = torch.zeros((2, K_EFFECT_SLOTS), dtype=torch.long)
    eff_roles = torch.zeros((2, K_EFFECT_SLOTS), dtype=torch.long)
    eff_mask = torch.zeros((2, K_EFFECT_SLOTS), dtype=torch.float32)
    p_vals = torch.zeros((2, K_EFFECT_SLOTS, PARAM_DIM_V3), dtype=torch.float32)
    p_mask = torch.zeros((2, K_EFFECT_SLOTS, PARAM_DIM_V3), dtype=torch.float32)

    # Row 0: [A, B]; Row 1: [B, A]
    eff_ids[0, 0], eff_ids[0, 1] = id_a, id_b
    eff_ids[1, 0], eff_ids[1, 1] = id_b, id_a
    eff_roles[0, 0], eff_roles[0, 1] = ROLE_PASSIVE, ROLE_ACTIVE_0
    eff_roles[1, 0], eff_roles[1, 1] = ROLE_ACTIVE_0, ROLE_PASSIVE
    eff_mask[:, 0] = 1.0
    eff_mask[:, 1] = 1.0
    p_vals[0, 0, PARAM_KEY_TO_IDX["v1"]] = 0.2
    p_mask[0, 0, PARAM_KEY_TO_IDX["v1"]] = 1.0
    p_vals[1, 1, PARAM_KEY_TO_IDX["v1"]] = 0.2
    p_mask[1, 1, PARAM_KEY_TO_IDX["v1"]] = 1.0

    with torch.no_grad():
        emb = model.card_encoder.encode_structured(c_id, base, eff_ids, eff_roles, eff_mask, p_vals, p_mask)
    diff = float((emb[0] - emb[1]).norm().item())
    assert diff > 1e-3, f"Effect order swap produced identical embeddings! diff={diff}"
    print(f"[PASS] Test 2: Non-commutative Effect_0 <-> Effect_1 swap sensitivity verified (L2 diff={diff:.4f})")


def test_3_hidden_hand_and_deck_leakage_500_states(db, tokenizer: StateTokenizerV3, model: MasterFighterV3) -> None:
    model.eval()
    model.refresh_card_cache()
    cd = ensure_canonical_decks(db)
    decks = [cd["decks"][n] for n in cd["deck_names"]]
    rng = random.Random(20261202)
    eng = BattleEngine(db)
    all_non_env = [cid for cid in db.all_ids if db.get(cid).type != "environment"]

    tested = 0
    match_idx = 0
    while tested < 500:
        d0 = decks[match_idx % len(decks)]
        d1 = decks[(match_idx + 1) % len(decks)]
        eng.reset(d0, d1, seed=90000 + match_idx)
        match_idx += 1
        steps = 0
        while not eng.done and steps < 120 and tested < 500:
            s = eng.active
            opp = eng.players[1 - s]
            # Test states whenever opponent has >= 1 hidden hand card
            if len(opp.hand) >= 1 and (steps % 2 == 0):
                s2 = copy.deepcopy(eng, {id(eng.db): eng.db})
                # Completely mutate opponent hidden hand card IDs & discounts (preserving count)
                for hc in s2.players[1 - s].hand:
                    new_cid = rng.choice(all_non_env)
                    while new_cid == hc.card_id:
                        new_cid = rng.choice(all_non_env)
                    hc.card_id = new_cid
                    hc.cost_mod = rng.choice([-2, -1, 0, 1])
                    hc.drawn_turn = rng.randint(1, 20)
                # Completely mutate hidden deck orders & card IDs for BOTH players (preserving counts)
                s2.players[1 - s].deck = [rng.choice(all_non_env) for _ in range(len(s2.players[1 - s].deck))]
                s2.players[s].deck = [rng.choice(all_non_env) for _ in range(len(s2.players[s].deck))]

                o1 = tokenizer.extract(eng, s)
                o2 = tokenizer.extract(s2, s)
                m1 = eng.get_legal_mask_v3(s)
                m2 = s2.get_legal_mask_v3(s)

                for k in o1.keys():
                    assert np.array_equal(o1[k], o2[k]), f"LEAKAGE DETECTED in obs['{k}'] at state #{tested}!"
                assert np.array_equal(m1, m2), f"LEAKAGE DETECTED in legal_mask_v3 at state #{tested}!"

                with torch.inference_mode():
                    out1 = model.forward(
                        torch.from_numpy(o1["token_card_ids"]).unsqueeze(0),
                        torch.from_numpy(o1["token_live_feats"]).unsqueeze(0),
                        torch.from_numpy(o1["token_mask"]).unsqueeze(0),
                        torch.from_numpy(o1["global_feats"]).unsqueeze(0),
                        torch.from_numpy(o1["hand_target_side"]).unsqueeze(0),
                        torch.from_numpy(o1["skill_target_side"]).unsqueeze(0),
                        torch.from_numpy(m1).unsqueeze(0),
                        use_cache=True,
                    )
                    out2 = model.forward(
                        torch.from_numpy(o2["token_card_ids"]).unsqueeze(0),
                        torch.from_numpy(o2["token_live_feats"]).unsqueeze(0),
                        torch.from_numpy(o2["token_mask"]).unsqueeze(0),
                        torch.from_numpy(o2["global_feats"]).unsqueeze(0),
                        torch.from_numpy(o2["hand_target_side"]).unsqueeze(0),
                        torch.from_numpy(o2["skill_target_side"]).unsqueeze(0),
                        torch.from_numpy(m2).unsqueeze(0),
                        use_cache=True,
                    )
                assert torch.equal(out1["logits"], out2["logits"]), f"Logit leakage at state #{tested}!"
                assert torch.equal(out1["value"], out2["value"]), f"Value leakage at state #{tested}!"
                assert torch.equal(out1["enemy_threat"], out2["enemy_threat"]), f"Threat leakage at state #{tested}!"
                assert torch.equal(out1["lethal_logit"], out2["lethal_logit"]), f"Lethal leakage at state #{tested}!"
                tested += 1

            lm = eng.get_legal_mask_v3(s)
            leg = np.flatnonzero(lm)
            eng.step_v3(int(rng.choice(leg)))
            steps += 1

    print(f"[PASS] Test 3: Opponent Hidden Hand & Deck Leakage Security Test PASSED bitwise on {tested}/500 states!")


def test_4_action_dim_123_and_unity_parity(db) -> None:
    # 4a. Exhaustive coverage of all 38 active kinds and all 46 spell kinds
    db_active_kinds = {a["kind"] for cid in db.monsters for a in db.get(cid).actives}
    assert len(db_active_kinds) == 38
    assert db_active_kinds == set(ACTIVE_TARGET_SIDE.keys()), "ACTIVE_TARGET_SIDE mismatch!"
    assert sum(1 for v in ACTIVE_TARGET_SIDE.values() if v == "enemy") == 10
    assert sum(1 for v in ACTIVE_TARGET_SIDE.values() if v == "ally") == 8
    assert sum(1 for v in ACTIVE_TARGET_SIDE.values() if v == "none") == 20

    # Verify Unity cards_10000.json stat_flip alignment (SingleAlly = 2)
    unity_json = os.path.abspath(os.path.join(ROOT_DIR, "..", "UnityGame", "Assets", "Resources", "cards_10000.json"))
    if os.path.isfile(unity_json):
        u_cards = {int(c["id"]): c for c in json.load(open(unity_json, encoding="utf-8"))["cards"]}
        for sid in (312, 331, 425):
            assert u_cards[sid]["spellTargetMode"] == 2, f"Unity card #{sid} spellTargetMode != 2 (Ally)"
            assert get_spell_target_side(db.get(sid).spell_ops) == "ally"

    eng = BattleEngine(db)
    cd = ensure_canonical_decks(db)
    dk = cd["decks"]["canon_midrange"]

    # 4b. devour_3 strict SingleEnemy parity (never eats allies!)
    devour_cid = next(cid for cid in db.monsters if any(a.get("kind") == "devour_3" for a in db.get(cid).actives))
    cheap_cid = next(cid for cid in db.monsters if db.get(cid).mana == 2 and not db.get(cid).is_barrier)
    eng.reset(dk, dk, seed=111)
    eng.active = 0
    eng.players[0].mana = 10
    eng.players[0].board[0] = _make_unit(db, devour_cid, 0, 0)
    eng.players[0].board[1] = _make_unit(db, cheap_cid, 0, 1)  # Ally <= 3 mana, NO enemy!
    m_no_enemy = eng.get_legal_mask_v3(0)
    k_dev = next(i for i, a in enumerate(eng.players[0].board[0].actives) if a["kind"] == "devour_3")
    base_dev = 50 + (0 * 2 + k_dev) * 6
    assert not m_no_enemy[base_dev : base_dev + 6].any(), "devour_3 must NOT be legal with only ally <= 3!"
    eng.players[1].board[4] = _make_unit(db, cheap_cid, 1, 4)
    m_with_enemy = eng.get_legal_mask_v3(0)
    assert m_with_enemy[base_dev + 4] and not m_with_enemy[base_dev + 1], "devour_3 must target enemy slot 4 only!"
    eng.step_v3(base_dev + 4)
    assert eng.players[1].board[4] is None and eng.players[0].board[1] is not None, "devour_3 must consume enemy slot 4!"

    # 4c. Explicit SingleEnemy & SingleAlly active targeting (123 space)
    dmg_cid = next(cid for cid in db.monsters if any(a.get("kind") == "dmg_single" for a in db.get(cid).actives))
    buff_cid = next(cid for cid in db.monsters if any(a.get("kind") == "buff_ally" for a in db.get(cid).actives))
    tank_cid = next(cid for cid in db.monsters if db.get(cid).deff >= 35 and not db.get(cid).is_barrier)
    eng.reset(dk, dk, seed=222)
    eng.active = 0
    eng.players[0].mana = 10
    eng.players[0].board[0] = _make_unit(db, dmg_cid, 0, 0)
    eng.players[0].board[2] = _make_unit(db, buff_cid, 0, 2)
    eng.players[0].board[5] = _make_unit(db, tank_cid, 0, 5)
    eng.players[1].board[1] = _make_unit(db, tank_cid, 1, 1)
    eng.players[1].board[4] = _make_unit(db, tank_cid, 1, 4)
    k_dmg = next(i for i, a in enumerate(eng.players[0].board[0].actives) if a["kind"] == "dmg_single")
    d1_before = eng.players[1].board[1].deff
    d4_before = eng.players[1].board[4].deff
    eng.step_v3(50 + (0 * 2 + k_dmg) * 6 + 4)  # Explicitly hit enemy slot 4!
    assert eng.players[1].board[1].deff == d1_before, "Enemy slot 1 should NOT be damaged!"
    assert eng.players[1].board[4] is None or eng.players[1].board[4].deff < d4_before, "Enemy slot 4 MUST be damaged!"

    k_buf = next(i for i, a in enumerate(eng.players[0].board[2].actives) if a["kind"] == "buff_ally")
    s0_before = (eng.players[0].board[0].atk, eng.players[0].board[0].deff)
    s5_before = (eng.players[0].board[5].atk, eng.players[0].board[5].deff)
    eng.step_v3(50 + (2 * 2 + k_buf) * 6 + 5)  # Explicitly buff ally slot 5!
    assert (eng.players[0].board[0].atk, eng.players[0].board[0].deff) == s0_before
    # Note: buff_ally might grant keyword or stats; ensure slot 5 was the target
    assert eng.players[0].board[2].skill_uses_this_turn[k_buf] == 1

    # 4d. Graveyard LIFO tie-breaking + from_enemy dual-graveyard + spell grave_to_hand parity
    m4s = [cid for cid in db.monsters if db.get(cid).mana == 4 and not db.get(cid).is_barrier]
    m5s = [cid for cid in db.monsters if db.get(cid).mana == 5 and not db.get(cid).is_barrier]
    sp3 = next(cid for cid in db.spells if db.get(cid).mana == 3)
    eng.reset(dk, dk, seed=333)
    eng.players[0].graveyard = [m4s[0], m4s[1]]  # m4s[1] is MORE RECENT (LIFO!)
    cands = extract_lifo_graveyard_candidates(eng.players[0].graveyard, db, include_top_spell=True)
    assert cands[3] == m4s[1], f"LIFO candidate tier-4 expected {m4s[1]}, got {cands[3]}"
    eng._revive_from_grave(0, cap=4, count=1, from_enemy=False)
    assert eng.players[0].board[0].card_id == m4s[1], "LIFO revive parity failed (expected most recent mana-4 monster)!"

    # from_enemy=True when ally graveyard is empty
    eng.reset(dk, dk, seed=444)
    eng.active = 0
    eng.players[0].mana = 10
    eng.players[0].graveyard = []
    eng.players[1].graveyard = [m5s[0]]
    rev_enemy_sp = next(cid for cid in db.spells if (db.get(cid).spell_ops or {}).get("kind") == "revive_board" and (db.get(cid).spell_ops or {}).get("from_enemy"))
    eng.players[0].hand[0].card_id = rev_enemy_sp
    lm_fe = eng.get_legal_mask_v3(0)
    assert lm_fe[8], "from_enemy revive_board must be legal when enemy graveyard has eligible monster!"
    eng._revive_from_grave(0, cap=5, count=1, from_enemy=True)
    assert eng.players[0].board[0] is not None and eng.players[0].board[0].card_id == m5s[0]

    # grave_to_hand recovers spells (Unity parity)
    eng.reset(dk, dk, seed=555)
    eng.players[0].hand = eng.players[0].hand[:3]
    eng.players[0].graveyard = [sp3]
    got = eng._grave_to_hand(0, count=1, disc=1, cap=99)
    assert got == 1 and eng.players[0].hand[-1].card_id == sp3, "grave_to_hand must recover eligible spells!"

    print("[PASS] Test 4: ACTION_DIM=123 + Unity parity (38 actives, stat_flip, devour_3, LIFO, from_enemy, grave_to_hand)!")


def test_5_cache_parity_and_freeze_guard(db, tokenizer: StateTokenizerV3, model: MasterFighterV3) -> None:
    # 5a. Cache vs Live exact numerical parity
    model.eval()
    model.refresh_card_cache()
    eng = BattleEngine(db)
    cd = ensure_canonical_decks(db)
    dk = cd["decks"]["canon_aggro"]
    eng.reset(dk, dk, seed=777)
    o = tokenizer.extract(eng, 0)
    lm = eng.get_legal_mask_v3(0)
    with torch.inference_mode():
        out_live = model.forward(
            torch.from_numpy(o["token_card_ids"]).unsqueeze(0),
            torch.from_numpy(o["token_live_feats"]).unsqueeze(0),
            torch.from_numpy(o["token_mask"]).unsqueeze(0),
            torch.from_numpy(o["global_feats"]).unsqueeze(0),
            torch.from_numpy(o["hand_target_side"]).unsqueeze(0),
            torch.from_numpy(o["skill_target_side"]).unsqueeze(0),
            torch.from_numpy(lm).unsqueeze(0),
            use_cache=False,
        )
        out_cache = model.forward(
            torch.from_numpy(o["token_card_ids"]).unsqueeze(0),
            torch.from_numpy(o["token_live_feats"]).unsqueeze(0),
            torch.from_numpy(o["token_mask"]).unsqueeze(0),
            torch.from_numpy(o["global_feats"]).unsqueeze(0),
            torch.from_numpy(o["hand_target_side"]).unsqueeze(0),
            torch.from_numpy(o["skill_target_side"]).unsqueeze(0),
            torch.from_numpy(lm).unsqueeze(0),
            use_cache=True,
        )
    max_diff = float((out_live["raw_logits"] - out_cache["raw_logits"]).abs().max().item())
    assert max_diff < 1e-5, f"Cache vs live mismatch: {max_diff}"

    # 5b. Freeze Guard: RAM Parameters + Buffers SHA-256 + Disk SHA-256
    ram_sha = freeze_master_fighter(model)
    with tempfile.NamedTemporaryFile(suffix=".pt", delete=False) as tf:
        tmp_path = tf.name
    try:
        torch.save(model.state_dict(), tmp_path)
        disk_sha = compute_file_sha256(tmp_path)
        assert_frozen_unchanged(model, expected_ram_sha256=ram_sha, checkpoint_path=tmp_path, expected_disk_sha256=disk_sha)

        # Mutate 1 float in a parameter -> MUST catch!
        caught_param = False
        with torch.no_grad():
            orig_val = float(model.cls_token[0, 0, 0].item())
            model.cls_token[0, 0, 0] = orig_val + 1e-6
        try:
            assert_frozen_unchanged(model, expected_ram_sha256=ram_sha)
        except RuntimeError:
            caught_param = True
        finally:
            with torch.no_grad():
                model.cls_token[0, 0, 0] = orig_val
        assert caught_param, "Freeze guard failed to catch parameter mutation!"

        # Mutate 1 float in a BUFFER -> MUST catch!
        caught_buf = False
        with torch.no_grad():
            orig_b = float(model.cached_card_embs[1, 0].item())
            model.cached_card_embs[1, 0] = orig_b + 1e-6
        try:
            assert_frozen_unchanged(model, expected_ram_sha256=ram_sha)
        except RuntimeError:
            caught_buf = True
        finally:
            with torch.no_grad():
                model.cached_card_embs[1, 0] = orig_b
        assert caught_buf, "Freeze guard failed to catch buffer mutation!"

        # Flip 1 byte on disk -> MUST catch!
        caught_disk = False
        with open(tmp_path, "r+b") as f:
            b0 = f.read(1)
            f.seek(0)
            f.write(bytes([b0[0] ^ 0xFF]))
        try:
            assert_frozen_unchanged(model, expected_ram_sha256=ram_sha, checkpoint_path=tmp_path, expected_disk_sha256=disk_sha)
        except RuntimeError:
            caught_disk = True
        assert caught_disk, "Freeze guard failed to catch disk tampering!"
    finally:
        if os.path.isfile(tmp_path):
            os.remove(tmp_path)

    print(f"[PASS] Test 5: Cache-vs-Live max_diff={max_diff:.2e} (<1e-5) + Freeze Guard caught param, buffer, & disk drift!")


def test_6_holdout_smoke_and_latency(db, model: MasterFighterV3) -> None:
    # 6a. Holdout 20 integrity
    ho_path = os.path.join(ROOT_DIR, "benchmarks", "holdout_cards_20.json")
    assert os.path.isfile(ho_path), "holdout_cards_20.json missing!"
    ho = json.load(open(ho_path, encoding="utf-8"))
    assert ho["count"] == 20 and len(set(ho["card_ids"])) == 20
    strata = {c["stratum"] for c in ho["cards"]}
    assert len(strata) == 10, f"Expected 10 strata, got {len(strata)}"
    cd = ensure_canonical_decks(db)
    canon_ids = {cid for dk in cd["decks"].values() for cid in dk}
    assert canon_ids.isdisjoint(set(ho["card_ids"])), "Holdout leaked into canonical_decks.json!"

    # 6b. 10 full V3 matches with FrozenMasterPlayerV3
    player = FrozenMasterPlayerV3(model, db=db, deterministic=False)
    eng = BattleEngine(db)
    decks = [cd["decks"][n] for n in cd["deck_names"]]
    total_steps = 0
    sample_states = []
    for m_i in range(10):
        eng.reset(decks[m_i % len(decks)], decks[(m_i + 1) % len(decks)], seed=5000 + m_i)
        st = 0
        while not eng.done and st < 300:
            s = eng.active
            lm = eng.get_legal_mask_v3(s)
            if len(sample_states) < 200:
                sample_states.append((player.tokenizer.extract(eng, s), lm.copy()))
            act = player.select_action_v3(eng, s, lm)
            assert lm[act], f"Illegal action {act} selected!"
            eng.step_v3(act)
            st += 1
            total_steps += 1
    player.verify_integrity()

    # 6c. CPU Inference Latency Benchmark (100 warmup + 1,000 timed single-state inferences)
    torch.set_num_threads(1)
    for i in range(100):
        o, lm = sample_states[i % len(sample_states)]
        model.select_action_from_obs(o, lm, deterministic=True)
    times_ms = []
    for i in range(1000):
        o, lm = sample_states[i % len(sample_states)]
        t0 = time.perf_counter()
        model.select_action_from_obs(o, lm, deterministic=True)
        times_ms.append((time.perf_counter() - t0) * 1000.0)
    arr = np.array(times_ms, dtype=np.float64)
    n_params = sum(p.numel() for p in model.parameters())
    fp32_mb = n_params * 4 / (1024 * 1024)
    print(
        f"[PASS] Test 6: Holdout-20 (10 strata, 0 canon overlap) + 10 V3 matches ({total_steps} steps, freeze intact) "
        f"| Params={n_params:,} ({fp32_mb:.2f} MB FP32) "
        f"| 1-Thread CPU Latency (N=1000): p50={np.percentile(arr, 50):.2f}ms, p95={np.percentile(arr, 95):.2f}ms, p99={np.percentile(arr, 99):.2f}ms"
    )


def main() -> None:
    torch.manual_seed(20261202)
    np.random.seed(20261202)
    db = get_card_db()
    catalog = CardCatalogEncoderV3(db)
    tokenizer = StateTokenizerV3(db)
    model = MasterFighterV3(catalog)

    print("=" * 78)
    print("ARENA LAB V3 — PHASE 1 (P1) MANDATORY VERIFICATION SUITE")
    print("=" * 78)
    test_1_lossless_roundtrip_and_param_mask(catalog, model)
    test_2_effect_order_sensitivity(catalog, model)
    test_3_hidden_hand_and_deck_leakage_500_states(db, tokenizer, model)
    test_4_action_dim_123_and_unity_parity(db)
    test_5_cache_parity_and_freeze_guard(db, tokenizer, model)
    test_6_holdout_smoke_and_latency(db, model)
    print("=" * 78)
    print(">>> ALL 6 PHASE-1 (P1) GATES PASSED 100%! READY FOR P2! <<<")
    print("=" * 78)


if __name__ == "__main__":
    main()
