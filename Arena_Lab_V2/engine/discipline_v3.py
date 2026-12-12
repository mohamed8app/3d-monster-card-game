# -*- coding: utf-8 -*-
"""
Arena Lab V3.1 — Style-Neutral Tactical Discipline & State Potential
(`engine/discipline_v3.py`).

Pure-Python / NumPy module (zero PyTorch dependency) providing:
  1. `compute_state_potential_v3(eng, side)`:
     Bounded, archetype-neutral potential function Phi(s) covering:
       - Commander HP advantage
       - Board presence advantage (ATK/DEF/skills/keywords — rewards summoning monsters,
         casting removal/buff Spells, and firing War Cry / Necro Call / Tempest Wave equally!)
       - Sudden-Death clock survival margin (Turns >= 34 around the -100 HP Round 41 cliff)
  2. `compute_action_discipline_penalty_v3(eng, side, act, lm)`:
     Surgical anti-blunder discipline check evaluated BEFORE `eng.step_v3(act)`:
       - Bloated-hand Aether Draw (`hand >= 5` with playable cards available, or drawing to cap)
       - Pointless Over-Ramp / Self-Trash Aether Discard (`max_mana >= 12` or discarding
         the sole card just drawn via Aether Draw, since max card cost in the entire DB is 7)
       - Premature Pass (`act == 0`) with >= 2 unspent Mana while playable cards or beneficial
         Active Skills sit unused — plus Sudden Death emergency urgency (`turn >= 36`, `hp <= 115`)
     Strictly archetype-neutral: NEVER penalizes Spell-heavy playstyles, low-hand Aether Draw,
     early ramping, or skipping situational/self-costing skills.
"""

from __future__ import annotations

import math
from typing import Any, Dict, Tuple

import numpy as np

from .battle_engine import AETHER_DRAW_ACTION_V3, BattleEngine
from .card_model import BOARD_SLOTS

# Active-skill kinds that are situational, positional, or self-costing
# (skipping them before passing is NEVER a blunder — spending mana recklessly on them can lose the game!)
SKIP_SAFE_SKILL_KINDS = frozenset({
    "discard_hand_2aether",
    "discard_hand_mana",
    "sac_ally_aether",
    "sac_ally_draw2",
    "relocate_self",
    "reposition_ally",
    "swap_ally_lanes",
    "push_swap_enemies",
    "recall_ally",
    "recall_enemy",
    "absorb_ally_atk",
    "ally_atk_to_def",
    "def_to_atk",
    "betray_commander",
    "gain_temp_mana",
    "flip_enemy_stats",
    "swap_atk_with_enemy",
    "pull_hook",
    "arm_stance_a",
    "arm_stance_b",
    "blood_pact_strike",
    "suicide_phoenix_revive",
    "devour_3",
    "recycle_hand_draw",
    "echo_spell_ready",
    "polymorph_weak_1t",
    "phantom_boss_clone",
    "copy_ally_to_hand",
    "copy_enemy_to_hand",
    "mana_burst_freeze",
})

# Strictly offensive / defensive active skills that directly damage enemies, protect/buff allies, or heal an injured leader
DIRECT_VALUE_SKILL_KINDS = frozenset({
    "dmg_leader",
    "dmg_face_aether",
    "dmg_single",
    "cleave_enemy",
    "aoe_enemy",
    "split_damage_enemies",
    "pierce_column_shot",
    "execute_wounded",
    "def_crush_strike",
    "siphon_stat_strike",
    "swarm_bite_strike",
    "molt_venom_strike",
    "wounded_hunter_leap",
    "mana_spent_lance",
    "steal_atk_to_def",
    "solar_arena_burst",
    "corpse_explosion",
    "detonate_dots",
    "heal_leader",
    "heal_to_damage",
    "fortress_heal_self",
    "buff_ally",
    "aoe_ally",
    "buff_center",
    "elem_surge_buff",
    "tribe_rally_buff",
    "grave_empower_self",
    "grant_double_strike",
    "guard_link_ally",
    "grant_ability_ward",
    "spawn_token",
    "warrior_call",
    "revive_board",
    "mind_control_temp",
})


def compute_state_potential_v3(eng: BattleEngine, side: int) -> float:
    """
    Style-neutral, potential-based state evaluator Phi(s) for MasterFighter V3.1.
    Because shaping uses the telescoping difference Phi(s') - Phi(s), it cannot be
    reward-hacked and stays strictly subordinate to the +/-1.0 terminal Win/Loss reward.
    """
    me = eng.players[side]
    opp = eng.players[1 - side]

    hp_diff = (me.hp - opp.hp) / 500.0

    my_b = 0.0
    for u in me.board:
        if u is None:
            continue
        e_atk = eng._effective_atk(side, u)
        my_b += (
            e_atk * 1.4
            + u.deff * 0.45
            + len(u.actives) * 4.0
            + (8.0 if (u.double_strike or u.double_strike_temp or u.is_all_attack) else 0.0)
            + (5.0 if u.taunt else 0.0)
            + (4.0 if u.life_leech_pct > 0 else 0.0)
            + (4.0 if u.spell_power > 0 else 0.0)
        )

    opp_b = 0.0
    for u in opp.board:
        if u is None:
            continue
        e_atk = eng._effective_atk(1 - side, u)
        opp_b += (
            e_atk * 1.4
            + u.deff * 0.45
            + len(u.actives) * 4.0
            + (8.0 if (u.double_strike or u.double_strike_temp or u.is_all_attack) else 0.0)
            + (5.0 if u.taunt else 0.0)
            + (4.0 if u.life_leech_pct > 0 else 0.0)
            + (4.0 if u.spell_power > 0 else 0.0)
        )

    board_diff = math.tanh((my_b - opp_b) / 220.0)

    sd_term = 0.0
    if eng.turn >= 34:
        sd_urgency = min(1.0, (eng.turn - 33) / 7.0)
        my_sd = math.tanh((me.hp - 110.0) / 40.0)
        opp_sd = math.tanh((opp.hp - 110.0) / 40.0)
        sd_term = 0.06 * sd_urgency * (my_sd - opp_sd)

    return float(0.10 * hp_diff + 0.07 * board_diff + sd_term)


def has_beneficial_legal_active_skill(eng: BattleEngine, side: int, lm: np.ndarray) -> bool:
    """
    Returns True ONLY if a legal Active Skill in `lm[50:122]` delivers unambiguous positive
    value (free 0-mana initial Hidden-Stance arming, direct enemy damage / kill pressure,
    healing when actually injured, or real board defense/buff — NEVER positional swaps,
    self-costing sacrifices, or 1-mana Hidden-Stance re-switching!).
    """
    me = eng.players[side]
    opp = eng.players[1 - side]
    opp_has_units = any(eu is not None and not eu.is_spy for eu in opp.board)
    for sl in range(BOARD_SLOTS):
        u = me.board[sl]
        if u is None or not u.actives:
            continue
        n_sk = min(2, len(u.actives))
        for k in range(n_sk):
            base = 50 + (sl * 2 + k) * BOARD_SLOTS
            if not lm[base : base + BOARD_SLOTS].any():
                continue
            op = u.actives[k]
            kind = str(op.get("kind", "") if isinstance(op, dict) else "")
            # Free 0-mana initial arming of an UNARMED Hidden-Stance unit is strictly beneficial
            if kind in ("arm_stance_a", "arm_stance_b"):
                if u.hidden_stance_mode == 0 and (not u.hidden_stance_armed_once) and int(op.get("cost", 0)) == 0:
                    return True
                continue
            if kind in SKIP_SAFE_SKILL_KINDS or kind not in DIRECT_VALUE_SKILL_KINDS:
                continue
            if kind == "heal_leader" and me.hp >= me.max_hp and int(op.get("v2", 0)) <= 0:
                continue
            if kind == "fortress_heal_self" and u.deff >= u.max_def:
                continue
            if kind in (
                "cleave_enemy", "aoe_enemy", "split_damage_enemies", "pierce_column_shot",
                "execute_wounded", "def_crush_strike", "siphon_stat_strike", "swarm_bite_strike",
                "steal_atk_to_def", "corpse_explosion", "detonate_dots", "mind_control_temp",
            ) and not opp_has_units:
                continue
            return True
    return False


def has_urgent_value_card_play(eng: BattleEngine, side: int, lm: np.ndarray) -> bool:
    """
    Returns True ONLY if passing leaves a clearly valuable Monster play unused when:
      - Your board is empty (zero pressure / zero protection), OR
      - An enemy attacker faces an open lane threatening your Commander HP (playing a monster
        directly reduces incoming face damage or applies counter-pressure!).
    Holding situational Spells, Covenants, Environments, or saving Mana on a stable board is NEVER penalized.
    """
    me = eng.players[side]
    opp = eng.players[1 - side]
    if me.board_count() >= me.board_limit():
        return False
    has_playable_monster = False
    for h in range(min(7, len(me.hand))):
        base = 8 + h * BOARD_SLOTS
        if lm[base : base + BOARD_SLOTS].any():
            c = eng.db.get(me.hand[h].card_id)
            if c.type == "monster":
                has_playable_monster = True
                break
    if not has_playable_monster:
        return False
    if me.board_count() == 0:
        return True
    my_has_taunt = any(u is not None and u.taunt for u in me.board)
    if not my_has_taunt:
        for sl in range(BOARD_SLOTS):
            eu = opp.board[sl]
            if eu is not None and me.board[sl] is None and eu.can_ever_attack() and eu.frozen <= 0 and eng._effective_atk(1 - side, eu) > 0:
                return True
    return False


def compute_action_discipline_penalty_v3(
    eng: BattleEngine, side: int, act: int, lm: np.ndarray
) -> Tuple[float, Dict[str, int]]:
    """
    Surgical, archetype-neutral anti-blunder discipline check evaluated BEFORE `eng.step_v3(act)`.
    Returns `(penalty <= 0.0, telemetry_flags)`.
    """
    me = eng.players[side]
    avail_mana = int(me.mana + me.temp_mana)
    hand_n = len(me.hand)
    hand_lim = int(me.hand_limit())
    has_playable_card = bool(lm[8:50].any())

    pen = 0.0
    flags = {
        "bloated_draw": 0,
        "overramp_discard": 0,
        "premature_pass": 0,
        "sd_emergency_pass": 0,
        "hand_burn_risk": 0,
        "good_skill_used": 0,
        "pass_count": 0,
        "pass_unspent_mana": 0,
    }

    if act == AETHER_DRAW_ACTION_V3:
        if hand_n >= hand_lim - 1 and has_playable_card:
            pen -= 0.028
            flags["bloated_draw"] = 1
        elif hand_n >= 5 and has_playable_card and (eng.turn <= 10 or sum(1 for u in me.board if u is not None) <= 1):
            pen -= 0.020
            flags["bloated_draw"] = 1

    elif 50 <= act < AETHER_DRAW_ACTION_V3:
        rel = act - 50
        sk_flat = rel // BOARD_SLOTS
        sl = sk_flat // 2
        k = sk_flat % 2
        u = me.board[sl] if 0 <= sl < BOARD_SLOTS else None
        if u is not None and 0 <= k < len(u.actives):
            op = u.actives[k]
            kind = str(op.get("kind", "") if isinstance(op, dict) else "")
            if kind in ("arm_stance_a", "arm_stance_b"):
                if u.hidden_stance_mode == 0:
                    flags["good_skill_used"] = 1
            elif kind not in SKIP_SAFE_SKILL_KINDS:
                flags["good_skill_used"] = 1
            if kind == "discard_hand_2aether":
                if me.max_mana >= 12 or (me.aether_drawn_this_turn and hand_n <= 1):
                    pen -= 0.038
                    flags["overramp_discard"] = 1
                elif me.max_mana >= 9 and hand_n <= 2:
                    pen -= 0.025
                    flags["overramp_discard"] = 1
            elif kind == "discard_hand_mana":
                if avail_mana >= 10 or (me.aether_drawn_this_turn and hand_n <= 1):
                    pen -= 0.030
                    flags["overramp_discard"] = 1
            elif kind == "sac_ally_aether":
                if me.max_mana >= 12:
                    pen -= 0.030
                    flags["overramp_discard"] = 1

    elif act == 0:
        flags["pass_count"] = 1
        flags["pass_unspent_mana"] = avail_mana
        has_good_skill = has_beneficial_legal_active_skill(eng, side, lm)
        has_urgent_play = has_urgent_value_card_play(eng, side, lm)
        if has_good_skill or (has_urgent_play and avail_mana >= 2):
            pen -= min(0.035, 0.0040 * max(2, avail_mana))
            flags["premature_pass"] = 1
            if has_good_skill and avail_mana >= 3:
                pen -= 0.012
            if eng.turn >= 36 and me.hp <= 115:
                pen -= 0.035
                flags["sd_emergency_pass"] = 1
        if hand_n >= hand_lim and has_playable_card:
            pen -= 0.015
            flags["hand_burn_risk"] = 1

    return float(max(-0.08, pen)), flags
