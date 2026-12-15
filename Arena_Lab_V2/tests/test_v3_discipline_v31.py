# -*- coding: utf-8 -*-
"""
Arena Lab V3.1 — Tactical Discipline & Potential Verification Suite
(`tests/test_v3_discipline_v31.py`).

Pure-Python / NumPy test suite verifying every match-derived V3.1 training rule on live
`BattleEngine` states (including Spell-deck style-neutrality & zero speed regression).
"""

from __future__ import annotations

import ast
import os
import random
import sys
import time

import numpy as np

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from engine.battle_engine import AETHER_DRAW_ACTION_V3, BattleEngine
from engine.benchmark_ruler import ensure_canonical_decks
from engine.card_model import BOARD_SLOTS, HandCard, get_card_db
from engine.discipline_v3 import (
    SKIP_SAFE_SKILL_KINDS,
    compute_action_discipline_penalty_v3,
    compute_state_potential_v3,
)


def _fresh_engine(db):
    cd = ensure_canonical_decks(db)
    dk = cd["decks"][cd["deck_names"][0]]
    eng = BattleEngine(db)
    eng.reset(dk, dk, seed=20261205)
    return eng


def test_1_style_neutral_potential(db) -> None:
    # 1a. Summoning a monster increases potential
    eng = _fresh_engine(db)
    me = eng.players[0]
    me.mana = 5
    me.max_mana = 5
    me.hand = [HandCard(card_id=1000, drawn_turn=1)]  # Earth Hybrids Defender #1000 (Cost 2)
    phi0 = compute_state_potential_v3(eng, 0)
    eng.step_v3(8 + 0 * BOARD_SLOTS + 0)  # Summon hand[0] in slot 0
    phi1 = compute_state_potential_v3(eng, 0)
    assert phi1 > phi0, f"Summoning monster must increase Phi ({phi0:.4f} -> {phi1:.4f})"

    # 1b. Casting an offensive Spell increases potential (100% style-neutral for Spell decks!)
    eng_sp = _fresh_engine(db)
    eng_sp.players[0].mana = 10
    eng_sp.players[0].max_mana = 10
    eng_sp.players[1].mana = 10
    eng_sp.players[1].max_mana = 10
    # Place enemy monster #1000 in enemy slot 0
    eng_sp.players[1].hand = [HandCard(card_id=1000, drawn_turn=1)]
    eng_sp.active = 1
    eng_sp.step_v3(8 + 0 * BOARD_SLOTS + 0)
    eng_sp.active = 0
    # Find a damage spell targeting enemy
    dmg_spell_id = None
    for c in db.cards.values():
        if c.type == "spell" and isinstance(c.spell_ops, dict) and c.spell_ops.get("kind") in ("dmg_single", "cleave_enemy"):
            dmg_spell_id = c.id
            break
    assert dmg_spell_id is not None
    eng_sp.players[0].hand = [HandCard(card_id=dmg_spell_id, drawn_turn=1)]
    phi_sp0 = compute_state_potential_v3(eng_sp, 0)
    eng_sp.step_v3(8 + 0 * BOARD_SLOTS + 0)  # Cast spell on enemy slot 0
    phi_sp1 = compute_state_potential_v3(eng_sp, 0)
    assert phi_sp1 > phi_sp0, f"Casting damage spell must increase Phi ({phi_sp0:.4f} -> {phi_sp1:.4f})"

    # 1c. Activating Water Undead Support #669 War Cry immediately boosts Phi!
    eng_wc = _fresh_engine(db)
    p0 = eng_wc.players[0]
    p0.mana = 20
    p0.max_mana = 20
    p0.hand = [HandCard(card_id=669, drawn_turn=1), HandCard(card_id=1000, drawn_turn=1)]
    eng_wc.step_v3(8 + 0 * BOARD_SLOTS + 0)  # Summon #669 in slot 0
    eng_wc.step_v3(8 + 0 * BOARD_SLOTS + 1)  # Summon #1000 in slot 1
    phi_wc0 = compute_state_potential_v3(eng_wc, 0)
    # Skill 0 on slot 0 is aoe_ally (War Cry)
    act_wc = 50 + (0 * 2 + 0) * BOARD_SLOTS + 0
    lm = eng_wc.get_legal_mask_v3(0)
    assert lm[act_wc], "War Cry on #669 must be legal!"
    eng_wc.step_v3(act_wc)
    phi_wc1 = compute_state_potential_v3(eng_wc, 0)
    assert phi_wc1 > phi_wc0, f"War Cry must immediately raise Phi ({phi_wc0:.4f} -> {phi_wc1:.4f})"

    # 1d. Sudden Death survival margin: healing 99 -> 140 HP matters MUCH more at Turn 40 than Turn 10!
    eng_sd = _fresh_engine(db)
    eng_sd.turn = 10
    eng_sd.players[0].hp = 99
    eng_sd.players[1].hp = 246
    d_t10 = compute_state_potential_v3(eng_sd, 0)
    eng_sd.players[0].hp = 140
    gain_t10 = compute_state_potential_v3(eng_sd, 0) - d_t10

    eng_sd.turn = 40
    eng_sd.players[0].hp = 99
    d_t40 = compute_state_potential_v3(eng_sd, 0)
    eng_sd.players[0].hp = 140
    gain_t40 = compute_state_potential_v3(eng_sd, 0) - d_t40
    assert gain_t40 > gain_t10 * 3.0, f"Turn 40 Sudden Death survival gain ({gain_t40:.4f}) must dwarf Turn 10 ({gain_t10:.4f})"
    print(
        f"[PASS] Test 1: Style-neutral Potential verified "
        f"(Summon +{phi1 - phi0:.4f}, Spell +{phi_sp1 - phi_sp0:.4f}, WarCry +{phi_wc1 - phi_wc0:.4f}, "
        f"SD-T40 heal +{gain_t40:.4f} vs T10 +{gain_t10:.4f})"
    )


def test_2_bloated_aether_draw_vs_safe_draw(db) -> None:
    eng = _fresh_engine(db)
    me = eng.players[0]
    me.mana = 3
    me.max_mana = 3
    eng.turn = 4
    # 6 cards in hand including playable 2-mana monster #1000
    me.hand = [HandCard(card_id=1000, drawn_turn=1) for _ in range(6)]
    lm = eng.get_legal_mask_v3(0)
    assert lm[AETHER_DRAW_ACTION_V3]
    pen_bloat, fl_bloat = compute_action_discipline_penalty_v3(eng, 0, AETHER_DRAW_ACTION_V3, lm)
    assert pen_bloat < -0.02 and fl_bloat["bloated_draw"] == 1

    # Low hand (2 cards) -> ZERO penalty!
    me.hand = [HandCard(card_id=1000, drawn_turn=1) for _ in range(2)]
    lm2 = eng.get_legal_mask_v3(0)
    pen_low, fl_low = compute_action_discipline_penalty_v3(eng, 0, AETHER_DRAW_ACTION_V3, lm2)
    assert pen_low == 0.0 and fl_low["bloated_draw"] == 0

    # High hand (6 cards) but ALL cards cost 7 Mana (nothing playable at 3 Mana!) -> ZERO penalty!
    me.hand = [HandCard(card_id=770, drawn_turn=1) for _ in range(6)]
    lm3 = eng.get_legal_mask_v3(0)
    assert not lm3[8:50].any()
    pen_brick, fl_brick = compute_action_discipline_penalty_v3(eng, 0, AETHER_DRAW_ACTION_V3, lm3)
    assert pen_brick == 0.0 and fl_brick["bloated_draw"] == 0
    print(
        f"[PASS] Test 2: Aether Draw discipline verified "
        f"(Bloated 6/7={pen_bloat:.3f}, Low 2/7={pen_low:.3f}, Bricked 6/7={pen_brick:.3f})"
    )


def test_3_overramp_aether_discard_vs_early_ramp(db) -> None:
    eng = _fresh_engine(db)
    me = eng.players[0]
    me.mana = 20
    me.max_mana = 20
    me.hand = [HandCard(card_id=770, drawn_turn=1)]
    eng.step_v3(8 + 0 * BOARD_SLOTS + 0)  # Summon #770 in slot 0
    act_disc = 50 + (0 * 2 + 0) * BOARD_SLOTS + 0  # skill 0 = discard_hand_2aether

    # Case A: Over-ramp at max_mana=20 with 3 cards in hand -> penalized!
    me.hand = [HandCard(card_id=1000, drawn_turn=1) for _ in range(3)]
    lm = eng.get_legal_mask_v3(0)
    assert lm[act_disc]
    pen_over, fl_over = compute_action_discipline_penalty_v3(eng, 0, act_disc, lm)
    assert pen_over <= -0.035 and fl_over["overramp_discard"] == 1

    # Case B: Draw-then-immediately-trash sole card at max_mana=8 -> penalized!
    me.max_mana = 8
    me.mana = 6
    me.aether_drawn_this_turn = True
    me.hand = [HandCard(card_id=1000, drawn_turn=eng.turn)]
    lm_tr = eng.get_legal_mask_v3(0)
    pen_tr, fl_tr = compute_action_discipline_penalty_v3(eng, 0, act_disc, lm_tr)
    assert pen_tr <= -0.035 and fl_tr["overramp_discard"] == 1

    # Case C: Legitimate early ramp at max_mana=7 with 4 cards in hand -> ZERO penalty!
    me.max_mana = 7
    me.mana = 5
    me.aether_drawn_this_turn = False
    me.hand = [HandCard(card_id=1000, drawn_turn=1) for _ in range(4)]
    lm_ok = eng.get_legal_mask_v3(0)
    pen_ok, fl_ok = compute_action_discipline_penalty_v3(eng, 0, act_disc, lm_ok)
    assert pen_ok == 0.0 and fl_ok["overramp_discard"] == 0
    print(
        f"[PASS] Test 3: Aether Discard discipline verified "
        f"(OverRamp@20M={pen_over:.3f}, DrawTrash={pen_tr:.3f}, EarlyRamp@7M={pen_ok:.3f})"
    )


def test_4_premature_pass_and_turn40_emergency(db) -> None:
    eng = _fresh_engine(db)
    me = eng.players[0]
    me.mana = 30
    me.max_mana = 30
    me.hand = [HandCard(card_id=669, drawn_turn=1)]
    eng.step_v3(8 + 0 * BOARD_SLOTS + 0)  # Summon #669 (War Cry + Necro Call) in slot 0
    me.hand = []  # Empty hand — only War Cry on board is available!

    # Turn 34, healthy HP, passing with 23 Mana while War Cry is legal -> penalized!
    eng.turn = 34
    me.hp = 300
    lm = eng.get_legal_mask_v3(0)
    pen_t34, fl_t34 = compute_action_discipline_penalty_v3(eng, 0, 0, lm)
    assert pen_t34 <= -0.05 and fl_t34["premature_pass"] == 1 and fl_t34["sd_emergency_pass"] == 0

    # Turn 40, HP=99 (exact match scenario!), passing with 23 Mana while War Cry is legal -> max emergency penalty!
    eng.turn = 40
    me.hp = 99
    pen_t40, fl_t40 = compute_action_discipline_penalty_v3(eng, 0, 0, lm)
    assert pen_t40 < pen_t34 and fl_t40["sd_emergency_pass"] == 1

    # Passing with 1 Mana -> ZERO penalty!
    me.mana = 1
    lm1 = eng.get_legal_mask_v3(0)
    pen_1m, fl_1m = compute_action_discipline_penalty_v3(eng, 0, 0, lm1)
    assert pen_1m == 0.0 and fl_1m["premature_pass"] == 0

    # Passing with 10 Mana when ONLY relocate_self (#991) + Aether Draw are legal -> ZERO penalty!
    eng2 = _fresh_engine(db)
    p2 = eng2.players[0]
    p2.mana = 12
    p2.max_mana = 12
    p2.hand = [HandCard(card_id=991, drawn_turn=1)]  # #991 has ONLY relocate_self
    eng2.step_v3(8 + 0 * BOARD_SLOTS + 0)
    p2.hand = []
    lm_rel = eng2.get_legal_mask_v3(0)
    pen_rel, fl_rel = compute_action_discipline_penalty_v3(eng2, 0, 0, lm_rel)
    assert pen_rel == 0.0 and fl_rel["premature_pass"] == 0
    print(
        f"[PASS] Test 4: Premature Pass & Turn-40 SD verified "
        f"(T34SkipWarCry={pen_t34:.3f}, T40@99HP={pen_t40:.3f}, 1Mana={pen_1m:.3f}, OnlyRelocate={pen_rel:.3f})"
    )


def test_5_ast_and_speed_overhead(db) -> None:
    # Verify master_trainer_v3.py parses cleanly & contains all V3.1 symbols
    mt_path = os.path.join(ROOT_DIR, "trainer", "master_trainer_v3.py")
    src = open(mt_path, "r", encoding="utf-8").read()
    tree = ast.parse(src, filename=mt_path)
    assert len(tree.body) > 5
    for sym in [
        "compute_state_potential_v3",
        "compute_action_discipline_penalty_v3",
        "challenger_patience_cycles",
        "challenger_collapse_wr_pct",
        "apex_ent_floor",
        "evaluate_vs_frozen_anchor",
        "champion_dirty_for_apex",
    ]:
        assert sym in src, f"Missing V3.1 symbol in master_trainer_v3.py: {sym}"

    # Benchmark per-step runtime overhead across 10 full random games
    cd = ensure_canonical_decks(db)
    decks = [cd["decks"][n] for n in cd["deck_names"]]
    eng = BattleEngine(db)
    rng = random.Random(42)
    t_disc = 0.0
    n_steps = 0
    for g in range(10):
        eng.reset(decks[g % len(decks)], decks[(g + 1) % len(decks)], seed=1000 + g)
        steps = 0
        while not eng.done and steps < 400:
            s = eng.active
            lm = eng.get_legal_mask_v3(s)
            legal_ids = np.flatnonzero(lm)
            act = int(legal_ids[rng.randrange(len(legal_ids))])
            t0 = time.perf_counter()
            _ = compute_action_discipline_penalty_v3(eng, s, act, lm)
            _ = compute_state_potential_v3(eng, s)
            t_disc += time.perf_counter() - t0
            eng.step_v3(act)
            n_steps += 1
            steps += 1
    ms_per_step = (t_disc / max(1, n_steps)) * 1000.0
    assert ms_per_step < 0.25, f"Discipline overhead too high: {ms_per_step:.4f} ms/step"
    print(f"[PASS] Test 5: AST verified + Discipline overhead = {ms_per_step:.4f} ms/step across {n_steps} steps (negligible!)")


def main() -> None:
    db = get_card_db()
    print("=" * 78)
    print("ARENA LAB V3.1 — TACTICAL DISCIPLINE & POTENTIAL VERIFICATION SUITE")
    print("=" * 78)
    test_1_style_neutral_potential(db)
    test_2_bloated_aether_draw_vs_safe_draw(db)
    test_3_overramp_aether_discard_vs_early_ramp(db)
    test_4_premature_pass_and_turn40_emergency(db)
    test_5_ast_and_speed_overhead(db)
    print("=" * 78)
    print(">>> ALL 5 V3.1 DISCIPLINE & SPEED TESTS PASSED 100%! <<<")
    print("=" * 78)


if __name__ == "__main__":
    main()
