# -*- coding: utf-8 -*-
"""
Exhaustive verification suite for ALL 30 Evolving Monsters (#1471 - #1500):
  1. Verifies EVERY SINGLE ONE of the 30 unique Evolution Conditions transitions Stage 1 -> Stage 2 -> Stage 3.
  2. Verifies immediate DEF heal on evolve, Stage 3 hard cap, and Max 1 Evolution per Turn.
  3. Verifies Silence pause, Recall reset to Stage 1, Revive reset to Stage 1, and #1487 board copy (ally + enemy).
  4. Verifies 1,500/1,500 lossless CardCatalogEncoderV3 round-trip and live V4.1 Evo feature vector v[48..51].
  5. Verifies 100% 4-layer parity: Excel <-> Python JSON <-> Unity JSON <-> Python/Unity Target Sides.
"""

from __future__ import annotations

import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine.battle_engine import ACTIVE_TARGET_SIDE, AETHER_DRAW_ACTION, BattleEngine
from engine.card_encoder_v3 import CardCatalogEncoderV3, LIVE_FEAT_DIM_V3, StateTokenizerV3
from engine.card_model import CardDB, HandCard


def make_eng(db: CardDB, seed: int = 42) -> BattleEngine:
    eng = BattleEngine(db=db, seed=seed)
    d0 = [471 + (i % 20) for i in range(40)]
    d1 = [471 + (i % 20) for i in range(40)]
    eng.reset(d0, d1)
    # Give both sides generous mana and clean boards
    for s in (0, 1):
        eng.players[s].board = [None] * 6
        eng.players[s].max_mana = 12
        eng.players[s].mana = 12
        eng.players[s].temp_mana = 0
        eng.players[s].hp = 500
        eng.players[s].max_hp = 500
    eng.active = 0
    return eng


def reset_turn_gate(eng: BattleEngine) -> None:
    for s in (0, 1):
        eng.players[s].mana = 12
        eng.players[s].mana_spent_this_turn = 0
        eng.players[s].summons_turn = 0
        eng.players[s].sacrificed_this_turn = False
        eng.players[s].aether_drawn_this_turn = False
        for u in eng.players[s].board_units():
            u.evo_evolved_this_turn = False
            u.skill_uses_this_turn = [0, 0]
            u.skills_used_this_turn = 0
            u.can_attack = True
            u.attacked_this_turn = False
            if u.evo_cond == "turn_summon_burst":
                u.evo_progress = 0
    eng.turn += 1


def summon(eng: BattleEngine, side: int, cid: int, slot: int):
    u = eng._summon_monster(side, eng.db.get(cid), slot)
    assert u is not None, f"Failed to summon #{cid} on side {side} slot {slot}"
    return u


def test_all_30_conditions(db: CardDB) -> None:
    # 1. #1471 ally_summons [3, 3]
    eng = make_eng(db)
    u = summon(eng, 0, 1471, 0)
    for sl in (1, 2, 3):
        summon(eng, 0, 471, sl)
    assert u.evo_stage == 2, f"#1471 failed S2: stage={u.evo_stage} prog={u.evo_progress}"
    # S2 has summon_token passive that spawns an ally too; clear slots & summon 3 more next turn
    reset_turn_gate(eng)
    for sl in range(1, 6):
        eng.players[0].board[sl] = None
    for sl in (1, 2, 3):
        summon(eng, 0, 471, sl)
    assert u.evo_stage == 3, f"#1471 failed S3: stage={u.evo_stage} prog={u.evo_progress}"

    # 2. #1472 self_attacks_survive [2, 2]
    eng = make_eng(db)
    u = summon(eng, 0, 1472, 0)
    for _ in range(2):
        reset_turn_gate(eng)
        eng._run_combat_and_end_turn(0)
        eng.active = 0
    assert u.evo_stage == 2, f"#1472 failed S2: {u.evo_stage}/{u.evo_progress}"
    for _ in range(2):
        reset_turn_gate(eng)
        eng._run_combat_and_end_turn(0)
        eng.active = 0
    assert u.evo_stage == 3, f"#1472 failed S3: {u.evo_stage}/{u.evo_progress}"

    # 3. #1473 opp_lane_end_turn [1, 2]
    eng = make_eng(db)
    u = summon(eng, 0, 1473, 2)
    eu = summon(eng, 1, 471, 2)
    eu.base_def = eu.max_def = eu.deff = 200
    eng._run_combat_and_end_turn(0)
    assert u.evo_stage == 2, f"#1473 failed S2: {u.evo_stage}/{u.evo_progress}"
    for _ in range(2):
        reset_turn_gate(eng)
        eng._run_combat_and_end_turn(0)
    assert u.evo_stage == 3, f"#1473 failed S3: {u.evo_stage}/{u.evo_progress}"

    # 4. #1474 ally_deaths [2, 2]
    eng = make_eng(db)
    u = summon(eng, 0, 1474, 0)
    for sl in (1, 2):
        a = summon(eng, 0, 471, sl)
        eng._destroy_unit(0, a, killer_side=1)
    assert u.evo_stage == 2
    reset_turn_gate(eng)
    for sl in (1, 2):
        a = summon(eng, 0, 471, sl)
        eng._destroy_unit(0, a, killer_side=1)
    assert u.evo_stage == 3

    # 5. #1475 aether_well_actions [2, 2]
    eng = make_eng(db)
    u = summon(eng, 0, 1475, 0)
    eng.players[0].max_mana = 4
    eng.players[0].mana = 6
    eng.players[0].hand = [HandCard(471), HandCard(472)]
    eng.step(1)  # sacrifice card 0
    eng.step(AETHER_DRAW_ACTION)  # aether well draw
    assert u.evo_stage == 2, f"#1475 failed S2: {u.evo_stage}/{u.evo_progress}"
    reset_turn_gate(eng)
    eng.players[0].max_mana = 5
    eng.players[0].hand = [HandCard(471), HandCard(472)]
    eng.step(1)
    eng.step(AETHER_DRAW_ACTION)
    assert u.evo_stage == 3

    # 6. #1476 unspent_mana_eot [1, 2]
    eng = make_eng(db)
    u = summon(eng, 0, 1476, 0)
    eng.players[0].mana = 2
    eng._run_combat_and_end_turn(0)
    assert u.evo_stage == 2
    for _ in range(2):
        reset_turn_gate(eng)
        eng.players[0].mana = 3
        eng._run_combat_and_end_turn(0)
    assert u.evo_stage == 3

    # 7. #1477 attack_wounded_enemy [1, 2]
    eng = make_eng(db)
    u = summon(eng, 0, 1477, 0)
    eu = summon(eng, 1, 471, 0)
    eu.max_def = 200
    eu.deff = 150  # wounded!
    eu.atk = 0
    eng._resolve_monster_strike(0, u, eu, u.atk)
    assert u.evo_stage == 2
    reset_turn_gate(eng)
    eng._resolve_monster_strike(0, u, eu, u.atk)
    eng._resolve_monster_strike(0, u, eu, u.atk)
    assert u.evo_stage == 3

    # 8. #1478 turns_survived [2, 2]
    eng = make_eng(db)
    u = summon(eng, 0, 1478, 0)
    for _ in range(2):
        reset_turn_gate(eng)
        eng._run_combat_and_end_turn(0)
    assert u.evo_stage == 2
    for _ in range(2):
        reset_turn_gate(eng)
        eng._run_combat_and_end_turn(0)
    assert u.evo_stage == 3

    # 9. #1479 self_kills [2, 2]
    eng = make_eng(db)
    u = summon(eng, 0, 1479, 0)
    for _ in range(2):
        eu = summon(eng, 1, 471, 0)
        eu.deff = 5
        eu.atk = 0
        eng._resolve_monster_strike(0, u, eu, u.atk)
    assert u.evo_stage == 2
    reset_turn_gate(eng)
    for _ in range(2):
        eu = summon(eng, 1, 471, 0)
        eu.deff = 5
        eu.atk = 0
        eng._resolve_monster_strike(0, u, eu, u.atk)
    assert u.evo_stage == 3

    # 10. #1480 any_spells_cast [3, 3]
    eng = make_eng(db)
    u = summon(eng, 0, 1480, 0)
    sp_id = db.spells[0]
    for _ in range(3):
        eng.players[0].hand = [HandCard(sp_id)]
        eng._play_hand_card(0, 0, 0)
    assert u.evo_stage == 2
    reset_turn_gate(eng)
    for _ in range(3):
        eng.players[1].hand = [HandCard(sp_id)]
        eng._play_hand_card(1, 0, 0)
    assert u.evo_stage == 3

    # 11. #1481 lower_hp_eot [1, 2]
    eng = make_eng(db)
    u = summon(eng, 0, 1481, 0)
    eng.players[0].hp = 350
    eng.players[1].hp = 500
    eng._run_combat_and_end_turn(0)
    assert u.evo_stage == 2
    for _ in range(2):
        reset_turn_gate(eng)
        eng.players[0].hp = 300
        eng.players[1].hp = 500
        eng._run_combat_and_end_turn(0)
    assert u.evo_stage == 3

    # 12. #1482 self_buff_skill_used [1, 2]
    eng = make_eng(db)
    u = summon(eng, 0, 1482, 0)
    eng._use_active_skill(0, 0, 0, target_slot=0)
    assert u.evo_stage == 2
    for _ in range(2):
        reset_turn_gate(eng)
        eng._use_active_skill(0, 0, 0, target_slot=0)
    assert u.evo_stage == 3

    # 13. #1483 self_dmg_taken [2, 2]
    eng = make_eng(db)
    u = summon(eng, 0, 1483, 0)
    eng._damage_unit(0, u, 2, source_side=1)
    eng._damage_unit(0, u, 2, source_side=1)
    assert u.evo_stage == 2
    reset_turn_gate(eng)
    eng._damage_unit(0, u, 2, source_side=1)
    eng._damage_unit(0, u, 2, source_side=1)
    assert u.evo_stage == 3

    # 14. #1484 self_sac_ally_used [2, 2]
    eng = make_eng(db)
    u = summon(eng, 0, 1484, 0)
    eng.players[0].max_mana = 4
    for _ in range(2):
        reset_turn_gate(eng)
        summon(eng, 0, 471, 1)
        eng._use_active_skill(0, 0, 0, target_slot=1)
    assert u.evo_stage == 2
    for _ in range(2):
        reset_turn_gate(eng)
        summon(eng, 0, 471, 1)
        eng._use_active_skill(0, 0, 0, target_slot=1)
    assert u.evo_stage == 3

    # 15. #1485 self_heal_skill_used [1, 2]
    eng = make_eng(db)
    u = summon(eng, 0, 1485, 0)
    eng._use_active_skill(0, 0, 0, target_slot=0)
    assert u.evo_stage == 2
    for _ in range(2):
        reset_turn_gate(eng)
        eng._use_active_skill(0, 0, 0, target_slot=0)
    assert u.evo_stage == 3

    # 16. #1486 self_mana_lock_used [1, 2]
    eng = make_eng(db)
    u = summon(eng, 0, 1486, 0)
    eng._use_active_skill(0, 0, 0, target_slot=0)
    assert u.evo_stage == 2
    for _ in range(2):
        reset_turn_gate(eng)
        eng._use_active_skill(0, 0, 0, target_slot=0)
    assert u.evo_stage == 3

    # 17. #1487 copy_effects_used [1, 2] — ALSO tests copying BOTH ally AND enemy on board!
    eng = make_eng(db)
    u = summon(eng, 0, 1487, 0)
    ally_t = summon(eng, 0, 500, 1)
    enemy_t = summon(eng, 1, 600, 2)
    eng.players[0].hand = []
    # Skill 0: copy_ally_to_hand targeting ally #500 at slot 1
    eng._use_active_skill(0, 0, 0, target_slot=1)
    assert any(hc.card_id == 500 for hc in eng.players[0].hand), "#1487 failed to copy ally #500 to hand!"
    assert u.evo_stage == 2, f"#1487 failed S2: {u.evo_stage}/{u.evo_progress}"
    # Next turn: Skill 1 copy_enemy_to_hand targeting enemy #600 at slot 2 AND Skill 0 copy ally -> S3!
    reset_turn_gate(eng)
    eng._use_active_skill(0, 0, 1, target_slot=2)
    assert any(hc.card_id == 600 and hc.cost_mod == -1 for hc in eng.players[0].hand), "#1487 S2 failed to copy enemy #600 with -1 discount!"
    eng._use_active_skill(0, 0, 0, target_slot=1)
    assert u.evo_stage == 3, f"#1487 failed S3: {u.evo_stage}/{u.evo_progress}"

    # 18. #1488 enemy_deaths [2, 2]
    eng = make_eng(db)
    u = summon(eng, 0, 1488, 0)
    for sl in (0, 1):
        e = summon(eng, 1, 471, sl)
        eng._destroy_unit(1, e, killer_side=0)
    assert u.evo_stage == 2
    reset_turn_gate(eng)
    for sl in (0, 1):
        e = summon(eng, 1, 471, sl)
        eng._destroy_unit(1, e, killer_side=0)
    assert u.evo_stage == 3

    # 19. #1489 self_hits_commander [1, 1]
    eng = make_eng(db)
    u = summon(eng, 0, 1489, 0)
    eng._strike_commander(0, u, u.atk)
    assert u.evo_stage == 2
    reset_turn_gate(eng)
    eng._strike_commander(0, u, u.atk)
    assert u.evo_stage == 3

    # 20. #1490 opp_spells_cast [2, 2]
    eng = make_eng(db)
    u = summon(eng, 0, 1490, 0)
    sp_id = db.spells[0]
    # Own spell must NOT advance #1490!
    eng.players[0].hand = [HandCard(sp_id)]
    eng._play_hand_card(0, 0, 0)
    assert u.evo_progress == 0, "#1490 incorrectly advanced on OWN spell!"
    for _ in range(2):
        eng.players[1].hand = [HandCard(sp_id)]
        eng._play_hand_card(1, 0, 0)
    assert u.evo_stage == 2
    reset_turn_gate(eng)
    for _ in range(2):
        eng.players[1].hand = [HandCard(sp_id)]
        eng._play_hand_card(1, 0, 0)
    assert u.evo_stage == 3

    # 21. #1491 wide_board_4_eot [1, 2]
    eng = make_eng(db)
    u = summon(eng, 0, 1491, 0)
    for sl in (1, 2, 3):
        summon(eng, 0, 471, sl)
    eng._run_combat_and_end_turn(0)
    assert u.evo_stage == 2
    for _ in range(2):
        reset_turn_gate(eng)
        eng._run_combat_and_end_turn(0)
    assert u.evo_stage == 3

    # 22. #1492 full_def_eot [2, 2]
    eng = make_eng(db)
    u = summon(eng, 0, 1492, 0)
    for _ in range(2):
        reset_turn_gate(eng)
        u.deff = u.max_def
        eng._run_combat_and_end_turn(0)
    assert u.evo_stage == 2
    for _ in range(2):
        reset_turn_gate(eng)
        u.deff = u.max_def
        eng._run_combat_and_end_turn(0)
    assert u.evo_stage == 3

    # 23. #1493 self_relocate_used [1, 2]
    eng = make_eng(db)
    u = summon(eng, 0, 1493, 0)
    eng._use_active_skill(0, u.slot, 0, target_slot=0)
    assert u.evo_stage == 2
    for _ in range(2):
        reset_turn_gate(eng)
        eng._use_active_skill(0, u.slot, 0, target_slot=0)
    assert u.evo_stage == 3

    # 24. #1494 opp_abilities_used [3, 3]
    eng = make_eng(db)
    u = summon(eng, 0, 1494, 0)
    # Opponent has #1482 (1M buff_ally) on slot 0
    oa = summon(eng, 1, 1482, 0)
    for _ in range(3):
        reset_turn_gate(eng)
        eng._use_active_skill(1, 0, 0, target_slot=0)
    assert u.evo_stage == 2, f"#1494 failed S2: {u.evo_stage}/{u.evo_progress}"
    for _ in range(3):
        reset_turn_gate(eng)
        eng._use_active_skill(1, 0, 0, target_slot=0)
    assert u.evo_stage == 3

    # 25. #1495 ally_abilities_used [3, 3]
    eng = make_eng(db)
    u = summon(eng, 0, 1495, 0)
    ally_sk = summon(eng, 0, 1482, 1)
    for _ in range(3):
        reset_turn_gate(eng)
        eng._use_active_skill(0, 1, 0, target_slot=0)
    assert u.evo_stage == 2
    for _ in range(3):
        reset_turn_gate(eng)
        eng._use_active_skill(0, 1, 0, target_slot=0)
    assert u.evo_stage == 3

    # 26. #1496 self_burn_skill_used [1, 2]
    eng = make_eng(db)
    u = summon(eng, 0, 1496, 0)
    eu = summon(eng, 1, 471, 0)
    eu.max_def = eu.deff = 200
    eng._use_active_skill(0, 0, 0, target_slot=0)
    assert u.evo_stage == 2
    for _ in range(2):
        reset_turn_gate(eng)
        eng._use_active_skill(0, 0, 0, target_slot=0)
    assert u.evo_stage == 3

    # 27. #1497 self_corpse_skill_used [1, 2]
    eng = make_eng(db)
    u = summon(eng, 0, 1497, 0)
    eng.players[0].graveyard = [471, 472, 473, 474, 475, 476, 477, 478]
    eng._use_active_skill(0, 0, 0, target_slot=0)
    assert u.evo_stage == 2
    for _ in range(2):
        reset_turn_gate(eng)
        eng._use_active_skill(0, 0, 0, target_slot=0)
    assert u.evo_stage == 3

    # 28. #1498 turn_summon_burst [2, 3] (MONSTERS ONLY!)
    eng = make_eng(db)
    eng.players[0].hand = [HandCard(1498), HandCard(db.spells[0]), HandCard(db.spells[1])]
    eng._play_hand_card(0, 0, 0)  # Monster 1 (#1498 itself)
    u = eng.players[0].board[0]
    eng._play_hand_card(0, 0, 0)  # Spell 1 (must NOT count!)
    eng._play_hand_card(0, 0, 0)  # Spell 2 (must NOT count!)
    assert u.evo_stage == 1, "#1498 evolved from Spells! Must be Monsters only!"
    eng.players[0].hand = [HandCard(471)]
    eng._play_hand_card(0, 0, 1)  # Monster 2 in same turn -> S2!
    assert u.evo_stage == 2, f"#1498 failed S2: {u.evo_stage}/{u.evo_progress}"
    reset_turn_gate(eng)
    eng.players[0].board[1] = None
    eng.players[0].hand = [HandCard(471), HandCard(472), HandCard(473)]
    eng._play_hand_card(0, 0, 1)
    eng._play_hand_card(0, 0, 2)
    assert u.evo_stage == 2  # only 2 monsters this turn; needs 3 for S3!
    eng._play_hand_card(0, 0, 3)  # 3rd monster in same turn -> S3!
    assert u.evo_stage == 3, f"#1498 failed S3: {u.evo_stage}/{u.evo_progress}"

    # 29. #1499 low_hand_3_eot [2, 2]
    eng = make_eng(db)
    u = summon(eng, 0, 1499, 0)
    for _ in range(2):
        reset_turn_gate(eng)
        eng.players[0].hand = [HandCard(471), HandCard(472)]
        eng._run_combat_and_end_turn(0)
    assert u.evo_stage == 2
    for _ in range(2):
        reset_turn_gate(eng)
        eng.players[0].hand = [HandCard(471)]
        eng._run_combat_and_end_turn(0)
    assert u.evo_stage == 3

    # 30. #1500 spend_10_mana_turn [1, 1]
    eng = make_eng(db)
    u = summon(eng, 0, 1500, 0)
    eng._spend_mana(0, 9)
    assert u.evo_stage == 1
    eng._spend_mana(0, 1)  # total = 10 in single turn -> S2!
    assert u.evo_stage == 2
    reset_turn_gate(eng)
    eng._spend_mana(0, 10)  # total = 10 next turn -> S3!
    assert u.evo_stage == 3

    print("[PASS] ALL 30/30 UNIQUE EVOLVING CONDITIONS VERIFIED S1 -> S2 -> S3!")


def test_rules_and_counterplay(db: CardDB) -> None:
    # 1. Immediate DEF heal on evolve & Hard Cap Stage 3
    eng = make_eng(db)
    u = summon(eng, 0, 1483, 0)  # 7/15 -> 12/23 (+8 DEF) -> 17/35 (+12 DEF)
    eng._damage_unit(0, u, 5, source_side=1)  # 10/15, prog=1
    assert u.deff == 10 and u.evo_stage == 1
    eng._damage_unit(0, u, 5, source_side=1)  # 5/15 -> evolves (+8 max_def, heals +8 -> 13/23)!
    assert u.evo_stage == 2 and u.max_def == 23 and u.deff == 13, f"Heal on evolve mismatch: {u.deff}/{u.max_def}"
    # Max 1 evo per turn: taking 2 more hits same turn must NOT evolve to S3!
    eng._damage_unit(0, u, 1, source_side=1)
    eng._damage_unit(0, u, 1, source_side=1)
    assert u.evo_stage == 2, "Violated Max 1 Evolution per Turn!"
    # Next turn -> S3, then further hits stay capped at S3
    reset_turn_gate(eng)
    eng._damage_unit(0, u, 1, source_side=1)
    eng._damage_unit(0, u, 1, source_side=1)
    assert u.evo_stage == 3
    reset_turn_gate(eng)
    eng._damage_unit(0, u, 1, source_side=1)
    eng._damage_unit(0, u, 1, source_side=1)
    assert u.evo_stage == 3, "Exceeded Stage 3 hard cap!"

    # 2. Silence pauses progress without erasing it
    eng = make_eng(db)
    u = summon(eng, 0, 1474, 0)
    a1 = summon(eng, 0, 471, 1)
    eng._destroy_unit(0, a1, killer_side=1)
    assert u.evo_progress == 1
    u.silenced = 1
    a2 = summon(eng, 0, 471, 1)
    eng._destroy_unit(0, a2, killer_side=1)
    assert u.evo_stage == 1 and u.evo_progress == 1, "Silence failed to pause progress cleanly!"
    u.silenced = 0
    a3 = summon(eng, 0, 471, 1)
    eng._destroy_unit(0, a3, killer_side=1)
    assert u.evo_stage == 2, "Progress did not resume cleanly after Silence wore off!"

    # 3. Recall & Revive reset unit back to Stage 1
    eng._recall_unit(0, u, source_side=1)
    assert eng.players[0].board[0] is None
    assert any(hc.card_id == 1474 for hc in eng.players[0].hand)
    u_replayed = summon(eng, 0, 1474, 0)
    assert u_replayed.evo_stage == 1 and u_replayed.evo_progress == 0, "Recall did not reset to Stage 1!"
    eng.players[0].graveyard = []
    eng._destroy_unit(0, u_replayed, killer_side=1)
    eng._revive_from_grave(0, cap=7)
    u_rev = eng.players[0].board[0]
    assert u_rev is not None and u_rev.card_id == 1474 and u_rev.evo_stage == 1, "Revive did not reset to Stage 1!"

    # 4. Encoder live features v[48..51]
    tok = StateTokenizerV3(db)
    obs = tok.extract(eng, side=0)
    live0 = obs["token_live_feats"][0]
    assert live0.shape == (LIVE_FEAT_DIM_V3,) and LIVE_FEAT_DIM_V3 >= 52
    assert live0[48] == 1.0 and live0[49] == 0.0 and live0[50] == 0.0 and live0[51] == 0.0

    print("[PASS] ALL EVOLUTION RULES, COUNTERPLAY & ENCODER LIVE FEATURES VERIFIED!")


def test_4_layer_parity(db: CardDB) -> None:
    import openpyxl

    py_data = json.load(open(os.path.join(ROOT, "data", "cards_v2_2270.json"), encoding="utf-8"))
    u_data = json.load(open(r"D:\deck game\UnityGame\Assets\Resources\cards_10000.json", encoding="utf-8"))
    wb = openpyxl.load_workbook(r"D:\deck game\Docs\التصنيف الشامل.xlsx", data_only=True)
    ws = wb["التصنيف الشامل مع وصف المهارات "]

    assert len(py_data["cards"]) == 1500
    assert len(u_data["cards"]) == 1500
    assert ws.max_row == 1501  # header + 1500 cards

    py_by_id = {c["id"]: c for c in py_data["cards"]}
    u_by_id = {c["id"]: c for c in u_data["cards"]}

    for cid in range(1471, 1501):
        pc = py_by_id[cid]
        uc = u_by_id[cid]
        assert pc["is_evolving"] is True and uc["is_evolving"] is True
        assert pc["evo_cond"] == uc["evo_cond"]
        assert pc["evo_targets"][0] == uc["evo_target_s2"]
        assert pc["evo_targets"][1] == uc["evo_target_s3"]
        assert pc["atk"] == uc["atk"] and pc["def"] == uc["def"] and pc["mana"] == uc["cost"]
        assert pc["element_name"] == uc["element"] and pc["tribe_name"] == uc["tribe"]
        assert pc["playstyle_name"] == uc["playstyle"] and pc["role_name"] == uc["role"]
        u_stages = json.loads(uc["evo_stages_json"])["stages"]
        assert len(u_stages) == 2 and len(pc["evo_stages"]) == 2
        for si in (0, 1):
            assert pc["evo_stages"][si]["name"] == u_stages[si]["name"]
            assert pc["evo_stages"][si]["atk"] == u_stages[si]["atk"]
            assert pc["evo_stages"][si]["def"] == u_stages[si]["def"]
            assert pc["evo_stages"][si]["passives"] == u_stages[si]["passives"]
            assert pc["evo_stages"][si]["actives"] == u_stages[si]["actives"]
        # Verify Excel row matches
        ex_row = cid + 1
        assert ws.cell(ex_row, 1).value == cid
        assert int(ws.cell(ex_row, 11).value) == pc["mana"]
        assert int(ws.cell(ex_row, 12).value) == pc["atk"]
        assert int(ws.cell(ex_row, 13).value) == pc["def"]
        assert ws.cell(ex_row, 15).value == pc["name"]

    # Layer 4: Verify Python ACTIVE_TARGET_SIDE == Unity V3MasterFighterBrain == Unity CombatSystem
    v3_cs = open(r"D:\deck game\UnityGame\Assets\Scripts\Core\V3MasterFighterBrain.cs", encoding="utf-8").read()
    m_v3 = re.search(r"GetTargetSideCodeForActive\(string kind\)\s*\{(.*?)\n\s{8}\}", v3_cs, re.S)
    assert m_v3 is not None
    v3_body = m_v3.group(1)
    unity_map = {}
    cur_cases = []
    for line in v3_body.splitlines():
        mc = re.search(r'case "([^"]+)":', line)
        if mc:
            cur_cases.append(mc.group(1))
        mr = re.search(r"return (\d);", line)
        if mr:
            code = int(mr.group(1))
            side_str = {0: "none", 1: "ally", 2: "enemy"}[code]
            for k in cur_cases:
                unity_map[k] = side_str
            cur_cases = []

    for k, py_side in ACTIVE_TARGET_SIDE.items():
        u_side = unity_map.get(k, "none")
        assert u_side == py_side, f"Target side mismatch for '{k}': py={py_side} vs unity={u_side}"

    enc = CardCatalogEncoderV3(db)
    passed, total, errs = enc.verify_lossless_roundtrip()
    assert passed == total == 1500 and not errs, f"Roundtrip failed: {passed}/{total} {errs[:3]}"

    print(f"[PASS] 4-LAYER PARITY AUDIT PASSED 100% (1,500 cards, {len(ACTIVE_TARGET_SIDE)} actives, schema={enc.schema_hash})!")


if __name__ == "__main__":
    db = CardDB()
    test_all_30_conditions(db)
    test_rules_and_counterplay(db)
    test_4_layer_parity(db)
    print("\n=== ALL EVOLVING 30 VERIFICATION SUITES PASSED 100%! ===")
