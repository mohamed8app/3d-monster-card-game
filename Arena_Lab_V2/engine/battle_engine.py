# -*- coding: utf-8 -*-
"""
Pure-Python Battle Engine implementing all 35 Constitution Rules,
25 Locked Effects, 10 Shared Environments, 60 Leaders, 100 Covenants,
300 Spells, and 1,800 Monsters (including all 17 new signature mechanics).

Zero floats ever enter game state: every percentage calculation uses strict
integer rounding via `pct_of()` / `ri()`.
"""

from __future__ import annotations

import random
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from .card_model import (
    BOARD_SLOTS,
    CENTER_SLOTS,
    DECK_SIZE,
    FLANK_SLOTS,
    LEADER_HP,
    MAX_HAND,
    MAX_MANA_CAP,
    MAX_TURNS,
    CardDB,
    CardDef,
    HandCard,
    MatchResult,
    MonsterUnit,
    PlayerState,
    get_card_db,
    pct_of,
    ri,
)
from . import evo_mechanics as _evo
from . import bar_mechanics as _bar
from . import mon_mechanics as _mon

# === Fixed RL Interface Dimensions ===
AETHER_DRAW_COST = 2
AETHER_DRAW_ACTION = 62
ACTION_DIM = 63   # Legacy V2: 0: EndTurn, 1..7: Sacrifice h, 8..49: Play h@s, 50..61: Active (s,k), 62: Aether Draw
OBS_DIM = 220     # Legacy V2 flat observation vector

# === Arena Lab V3 Explicit-Target Action Space (123 Actions) ===
#   0      : EndTurn (Combat + End Turn)
#   1..7   : Sacrifice hand card h (0..6) for +1 Permanent Aether
#   8..49  : Play hand card h (0..6) on target/board slot s (0..5) -> 8 + h*6 + s
#   50..121: Active skill (caster slot s in 0..5, skill k in 0..1, target slot t in 0..5)
#            -> 50 + (s*2 + k)*6 + t
#   122    : Aether Well Draw (2 Mana, 1x/turn)
AETHER_DRAW_ACTION_V3 = 122
ACTION_DIM_V3 = 123

# Exact static target-side mapping for all 38 V2/V3 Active Skill kinds
# (100% parity with Unity CombatSystem.GetV2OpTargetMode: 10 SingleEnemy, 8 SingleAlly, 20 None)
ACTIVE_TARGET_SIDE: Dict[str, str] = {
    # 10 SingleEnemy kinds (target = enemy slot 0..5)
    "dmg_single": "enemy",
    "cleave_enemy": "enemy",
    "recall_enemy": "enemy",
    "mind_control_temp": "enemy",
    "devour_3": "enemy",
    "pull_hook": "enemy",
    "shifting_curse": "enemy",
    "flip_enemy_stats": "enemy",
    "mirror_enemy_exact": "enemy",
    "betray_commander": "enemy",
    # V2.6 12 new SingleEnemy kinds
    "execute_wounded": "enemy",
    "def_crush_strike": "enemy",
    "siphon_stat_strike": "enemy",
    "pierce_column_shot": "enemy",
    "strip_passives_1t": "enemy",
    "curse_vulnerable": "enemy",
    "steal_buffs_enemy": "enemy",
    "swap_atk_with_enemy": "enemy",
    "poison_spread": "enemy",
    "freeze_lane_lock": "enemy",
    "mirror_aether_strike": "enemy",
    "polymorph_weak_1t": "enemy",
    "copy_enemy_to_hand": "enemy",
    # V4.2 Mythic Evolution SingleEnemy Actives
    "molt_venom_strike": "enemy",
    "wounded_hunter_leap": "enemy",
    "steal_atk_to_def": "enemy",
    # V4.4 Contagion & Status Overhaul
    "contagion_shot": "enemy",
    "vuln_shot": "enemy",
    "mana_spent_lance": "enemy",
    # 8 + 6 SingleAlly kinds (target = ally slot 0..5)
    "buff_ally": "ally",
    "double_skill_1t": "ally",
    "grant_double_strike": "ally",
    "recall_ally": "ally",
    "sac_ally_draw2": "ally",
    "sac_ally_aether": "ally",
    "reposition_ally": "ally",
    "ally_atk_to_def": "ally",
    "swap_ally_lanes": "ally",
    "grant_ability_ward": "ally",
    "trigger_ally_lb": "ally",
    "heal_to_damage": "ally",
    "guard_link_ally": "ally",
    "copy_ally_to_hand": "ally",
    # 20 + 13 Non-Targeted / Global kinds (target = t=0 only)
    "absorb_ally_atk": "none",
    "aoe_ally": "none",
    "aoe_enemy": "none",
    "buff_center": "none",
    "copy_enemy_hand": "none",
    "def_to_atk": "none",
    "detonate_dots": "none",
    "discard_hand_2aether": "none",
    "discard_hand_mana": "none",
    "discount_hand_spells": "none",
    "dmg_face_aether": "none",
    "dmg_leader": "none",
    "drain_enemy_mana": "none",
    "gain_temp_mana": "none",
    "grave_to_hand": "none",
    "heal_leader": "none",
    "relocate_self": "none",
    "revive_board": "none",
    "spawn_token": "none",
    "warrior_call": "none",
    "elem_surge_buff": "none",
    "tribe_rally_buff": "none",
    "push_swap_enemies": "enemy",
    "tax_enemy_hand": "none",
    "corpse_explosion": "none",
    "split_damage_enemies": "none",
    "blood_pact_strike": "none",
    "recycle_hand_draw": "none",
    "echo_spell_ready": "none",
    "fortress_heal_self": "none",
    "swarm_bite_strike": "none",
    "grave_empower_self": "none",
    "silence_all_enemies_1t": "none",
    # V4.2 Hidden Dual-Stance & Mythic Evolution Non-Targeted Actives
    "arm_stance_a": "none",
    "arm_stance_b": "none",
    "mana_burst_freeze": "none",
    "solar_arena_burst": "none",
    "phantom_boss_clone": "none",
    "suicide_phoenix_revive": "none",
}
ACTIVE_TARGET_SIDE.update(_evo.EVO_ACTIVE_TARGET_SIDE)


def get_active_target_side(kind: str) -> str:
    """Returns deterministic target side ('enemy', 'ally', or 'none') for any Active Skill kind."""
    return ACTIVE_TARGET_SIDE.get(str(kind or ""), "none")


def get_spell_target_side(spell_ops: Optional[Dict[str, Any]]) -> str:
    """
    Returns deterministic target side ('enemy', 'ally', 'empty_enemy', or 'none')
    for all 46 V2/V3 Spell kinds (100% parity with Unity cards_10000.json after stat_flip Ally alignment).
    """
    if not spell_ops:
        return "enemy"
    sk = str(spell_ops.get("kind", "dmg_single") or "dmg_single")
    if sk in ("spy_plant_spell", "forbidden_slot", "slot_trap"):
        return "empty_enemy"
    if sk == "melt_enemy_def":
        return "none" if spell_ops.get("aoe") else "enemy"
    if sk == "def_slam":
        return "none" if spell_ops.get("center_aoe") else "enemy"
    if sk == "recall_spell":
        return "enemy" if spell_ops.get("enemy") else "ally"
    if sk == "clone_board":
        return "enemy" if spell_ops.get("from_enemy") else "ally"
    if sk in (
        "dmg_single", "execute_enemy", "polymorph", "pull_hook_spell",
        "mind_control", "shifting_curse", "cleave_enemy",
        "disarm_enemy", "mercy_execute", "barrier_breaker", "shared_pain",
        "death_prophecy", "plague_spread", "memory_lock", "puppet_rebel",
        "reset_stats", "giant_slayer", "halve_enemy_atk_single", "apply_contagion",
        "strip_buffs_heal_3x", "silence_enemy", "freeze_enemy",
        "dispel_single_buffs", "weaken_single_perm", "recall_enemy_tax1",
        "phase_out_enemy_1r", "piercing_bolt_overkill", "burn_single_2r",
        "bounty_strike_mana", "exec_damaged_enemy_12", "ember_splash_adj",
        "titan_scorch_30pct", "overkill_cannon_ally_atk",
        "poison_single_perm", "bleed_single_3r", "corrode_enemy_max_def_6",
        "apply_vulnerable_1r", "apply_contagion_3r",
        "blighted_fang_strike", "sleep_enemy_2r", "blind_and_poison_enemy",
        "poison_target_and_adj", "acid_melt_halve_max_def",
        "mercy_kill_dot_below_50", "plague_spread_all", "shifting_curse_heavy_8",
        "root_enemy_2r", "def_slam_single_50", "def_slam_cleave_60",
        "steal_atk_3_to_weakest_ally", "mirage_lane_swap_enemy",
        "buff_heist_50", "flip_enemy_atk_def", "doppelganger_enemy_t3", "brief_hijack_t2_1t",
        "polymorph_enemy_t5", "blood_mind_control_t3_perm",
        "perm_mind_control_t5", "doppelganger_enemy_t5_haste", "perm_mind_control_any", "capture_enemy_to_hand_any",
        "necro_siphon_dmg9_kill_heal15", "tomb_curse_sac_weakest_exec_t3", "death_prophecy_t4_2r",
        "execute_damaged_enemy_t4",
        "pull_hook_center_vuln_1t",
        "mana_overload_4_plus_4_per_spell",
        "melt_enemy_cur_def_50",
        "arcane_cleave_11_adj_6",
    ):
        return "enemy"
    if sk in (
        "buff_ally", "stat_flip", "grant_double_strike", "double_skill_1t",
        "trigger_lb", "swap_lanes", "swap_atk_enemy",
        "elixir_immortality", "justice_mirror", "cursed_mirror", "body_swap",
        "delayed_vengeance", "phase_out", "forced_duel", "martyr_shield",
        "battle_legacy", "purge_to_mana", "vengeful_curse", "shadow_split",
        "temp_evolve_hand", "fate_link", "refresh_ally", "double_atk_1t",
        "hero_sacrifice", "glass_or_iron", "heal_ally", "blood_to_ally_def",
        "grant_ability_ward", "grant_leech_25", "time_rewind_single",
        "grant_blood_siphon_50", "heal_ally_strike_strongest_2x",
        "grant_haste_1", "pain_to_atk_buff_1", "grant_on_hit_poison",
        "grant_on_hit_bleed_double_strike", "buff_ally_def_7",
        "grant_taunt_perm", "grant_reflect_50_perm", "grant_armor_reduce_3_perm",
        "grant_spell_immune_perm", "grant_undying_1r",
        "grant_damage_cap_armor_8", "grant_spell_intercept_perm",
        "copy_highest_def_to_ally", "double_ally_def_taunt",
        "grant_stealth_1r", "grant_evasion_1r", "thief_recall_ally_disc1", "phantom_copy_ally_50",
        "power_mirror_enemy_max_atk",
        "swap_ally_atk_with_strongest_enemy", "mirage_army_two_phantoms_t4",
        "clone_ally_full_token", "clone_ally_two_full_haste",
        "pack_solidarity_per_ally", "tactical_harvest_sac_draw_2", "burst_spawn_clone_ally_t2",
        "fission_sac_summon_two_t1_deck",
        "feed_the_queen_sac_transfer", "alpha_rampage_atk5_dbl_1t",
        "soul_bargain_sac_mana_2", "grave_whisper_legacy_3_3", "vengeful_curse_10_on_kill",
        "bloodrush_pact_hp15_atk5_haste",
        "fate_link_ally_opposing", "rebirth_scroll_self_revive_1x",
        "tactical_shift_open_lane", "clear_mind_unsilence_buff3", "tactical_edge_skill_ally_3_3", "double_skill_burst_1_ally",
        "tempest_strike_skill_ally_atk2_dbl", "skill_recharge_reset_and_cost1",
        "formation_bypass_atk3_1t", "twin_battle_tempo_dbl_strike_skill",
        "focus_maneuver_buff2_strike5",
        "mana_recycler_buff_1_per_spell",
    ):
        return "ally"
    return "none"


class BattleEngine:
    """Fast deterministic-seedable Pure-Python simulator for Arena_Lab_V2."""

    def __init__(self, db: Optional[CardDB] = None, seed: Optional[int] = None) -> None:
        self.db: CardDB = db if db is not None else get_card_db()
        self.rng: random.Random = random.Random(seed)

        self.players: List[PlayerState] = []
        self.turn: int = 1
        self.active: int = 0
        self.done: bool = False
        self.winner: int = -1
        self.win_reason: str = ""
        self.actions_this_turn: int = 0

        # Shared Environment Arena state (-1 = none)
        self.env_id: int = -1
        self.env_level: int = 0
        self.env_turns: int = 0

        self._initial_decks: Tuple[List[int], List[int]] = ([], [])
        self._turn_dmg: int = 0
        self._turn_kills: int = 0
        self._turn_highlights: int = 0
        self._lead_side: int = -1
        self._max_deficit: List[int] = [0, 0]
        self._turn_events: List[Tuple[int, ...]] = []
        self._dmg_cause: str = "passive"
        self._pace_first_summon: int = 0
        self._pace_first_attack: int = 0
        self._pace_first_death: int = 0
        self._pace_first_defense: int = 0
        self._pace_last_impact_turn: int = 0
        self._pace_turn_skills: int = 0
        self._pace_turn_attacks: int = 0
        self._turn_mana_spent: int = 0
        self._turn_recorded: bool = True
        self._turn_face_dmg: int = 0
        self._vc_kill_channel: int = 5
        self._hp_history: List[Tuple[int, int, int]] = []
        self._in_hs_trigger: bool = False
        # Multi-step choice state (TwoEnemies / TwoAllies / AllyToEmptySlot / Multi-Sacrifice):
        # dict with keys: side, kind, choice_space ('board_slot'|'hand_idx'), valid_indices, remaining, picked, payload
        self.pending_choice: Optional[Dict[str, Any]] = None

    def _add_highlight(self, side: int, tag: str) -> None:
        if side in (0, 1):
            t = self.players[side].telemetry
            t.highlight_triggers += 1
            t.highlight_tags[tag] = t.highlight_tags.get(tag, 0) + 1
            self._turn_highlights += 1

    # ------------------------------------------------------------------
    # Reset & Setup
    # ------------------------------------------------------------------
    def reset(
        self,
        deck0: List[int],
        deck1: List[int],
        seed: Optional[int] = None,
    ) -> None:
        if seed is not None:
            self.rng.seed(seed)

        d0 = list(deck0)
        d1 = list(deck1)
        self._initial_decks = (list(d0), list(d1))

        self.players = [PlayerState(0, d0), PlayerState(1, d1)]
        self.players[0].opp_ref = self.players[1]
        self.players[1].opp_ref = self.players[0]
        self.players[0].deck = self._shuffle_cycle_deck(d0)
        self.players[1].deck = self._shuffle_cycle_deck(d1)
        self.turn = 1
        self.active = self.rng.randint(0, 1)
        self.done = False
        self.winner = -1
        self.win_reason = ""
        self.actions_this_turn = 0

        self.env_id = -1
        self.env_level = 0
        self.env_turns = 0
        self._turn_dmg = 0
        self._turn_kills = 0
        self._turn_highlights = 0
        self._pace_turn_skills = 0
        self._pace_turn_attacks = 0
        self._lead_side = -1
        self._max_deficit = [0, 0]
        self._turn_events = []
        self._dmg_cause = "passive"
        self._pace_first_summon = 0
        self._pace_first_attack = 0
        self._pace_first_death = 0
        self._pace_first_defense = 0
        self._pace_last_impact_turn = 0
        self._pace_turn_skills = 0
        self._pace_turn_attacks = 0
        self._turn_mana_spent = 0
        self._turn_played_cids: List[int] = []
        self._seen_coplay_pairs: List[set] = [set(), set()]
        self._turn_recorded = True
        self._turn_face_dmg = 0
        self._vc_kill_channel = 5
        self.pending_choice = None
        self._hp_history = []
        self._mf_t6_recorded = False
        self._mf_state_history: List[Tuple[int, int, int, int, int]] = []
        self.players[self.active].telemetry.went_first = True

        # Opening hands: first player draws 4, second player draws 5
        for side in (0, 1):
            n_open = 4 if side == self.active else 5
            for _ in range(n_open):
                self._draw_card(side, check_deckout=False)
            p_cur = self.players[side]
            p_cur.telemetry.opening_hand_ids = [int(hc.card_id) for hc in p_cur.hand]
            p_cur.telemetry.cf_open_playable = any(self.db.get(hc.card_id).mana <= 2 for hc in p_cur.hand)
            if any(self.db.get(hc.card_id).type in ("leader", "covenant") for hc in p_cur.hand):
                p_cur.telemetry.cf_early_special = True

        self._begin_turn(self.active)

    # ------------------------------------------------------------------
    # Turn Lifecycle
    # ------------------------------------------------------------------
    def _begin_turn(self, side: int) -> None:
        p = self.players[side]
        opp = self.players[1 - side]
        self.actions_this_turn = 0
        self._turn_dmg = 0
        self._turn_kills = 0
        self._turn_highlights = 0
        self._pace_turn_skills = 0
        self._pace_turn_attacks = 0
        self._turn_mana_spent = 0
        self._turn_played_cids = []
        self._turn_recorded = False
        self._turn_face_dmg = 0
        self._dmg_cause = "passive"
        self._in_hs_trigger = False
        p.sacrificed_this_turn = False
        p.aether_drawn_this_turn = False
        p.hs_special_played_turn = False
        p.copy_disc_used_turn = False
        opp.hs_ally_died_opp_turn = False
        opp.hs_face_dmg_taken_turn = 0
        if self.turn == 4 and not self.players[0].telemetry.cf_t4_recorded:
            p1_s = 0 if self.players[0].telemetry.went_first else 1
            self.players[0].telemetry.cf_t4_hp_diff = self.players[p1_s].hp - self.players[1 - p1_s].hp
            self.players[0].telemetry.cf_t4_recorded = True
        if self.turn == 6 and not self._mf_t6_recorded:
            self._mf_t6_recorded = True
            p0, p1 = self.players[0], self.players[1]
            adv0 = (p0.hp - p1.hp) + 18 * (p0.board_count() - p1.board_count()) + 15 * (p0.max_mana - p1.max_mana)
            self.players[0].telemetry.mf_t6_lead_side = 0 if adv0 >= 45 else (1 if adv0 <= -45 else -1)
        p.cards_played_turn = 0
        p.summons_turn = 0
        p.leader_tribe_summons_turn = 0
        p.leader_spell_disc_used_turn = False
        p.leader_heavy_mana_turn = False
        p.mana_spent_this_turn = 0
        p.echo_next_spell = False
        for _side_i in (0, 1):
            for _eu in self.players[_side_i].board_units():
                _eu.evo_evolved_this_turn = False
                if _side_i == side and _eu.is_evolving and _eu.evo_cond == "turn_summon_burst":
                    _eu.evo_progress = 0
        p.spell_power_temp = 0
        p.next_spell_power_bonus = 0
        p.skill_bonus_temp = 0
        p.skill_discount_temp = 0
        p._manual_skills_turn = 0
        for _bu_ts in p.board_units():
            if _bu_ts.frozen <= 0 and getattr(_bu_ts, "_bar_frz_wk_done", False):
                _bu_ts._bar_frz_wk_done = False
        _evo.evo_on_turn_start(self, side)
        _bar.bar_on_turn_start(self, side)
        _mon.mon_on_turn_start(self, side)

        # Shared environment is permanent until countered/downgraded to Neutral by an opposing element card.
        if self.env_id >= 0:
            self.env_turns = 10

        # Leader & Covenant mute countdowns
        if p.leader_muted_turns > 0:
            p.leader_muted_turns -= 1
            if p.leader_muted_turns == 0:
                self._sync_leader_def_aura(side)
        if p.covenant_muted_turns > 0:
            p.covenant_muted_turns -= 1

        # Pure-Sacrifice Aether Economy: NO automatic +1 permanent Aether!
        # Every turn grants +1 baseline Mana on top of permanent Aether (Turn Mana = min(cap, Aether + 1) - locked).
        # Permanent Aether grows ONLY through Sacrifice (+1 Aether & +1 Mana) or Aether cards/skills!
        cov_ts0 = p.active_covenant_ops()
        if cov_ts0 and cov_ts0.get("cov_double_mana_ramp"):
            p.max_mana = min(p.mana_cap(), p.max_mana + 1)
        if p.max_mana > p.mana_cap():
            p.max_mana = p.mana_cap()
        if p.max_mana >= min(10, p.mana_cap()) and p.telemetry.re_reach_cap_turn == 0:
            p.telemetry.re_reach_cap_turn = self.turn
        locked = p.locked_mana_next
        p.locked_mana_next = 0
        base_turn_mana = min(p.mana_cap(), p.max_mana + (0 if (cov_ts0 and cov_ts0.get("freeze_max_mana_ramp")) else 1))
        p.mana = max(0, base_turn_mana - locked)
        # V4.3 Reform #9 (P2 Fair Start): Second player receives 2 Mana instead of 1 on their first turn only (3 with sacrifice)
        if not p.telemetry.went_first and p.telemetry.hand_turns == 0:
            p.mana = min(p.mana_cap(), p.mana + 1)
        p.temp_mana = 0
        p.spells_played_turn = 0
        if p.leader_spell_skill_immune_turns > 0:
            p.leader_spell_skill_immune_turns -= 1
        if p.leader_face_recoil_turns > 0:
            p.leader_face_recoil_turns -= 1
        p.monsters_summoned_turn = 0
        p.attacks_made_turn = 0
        p.leader_tribe_skills_turn = 0
        p.leader_all_skills_turn = 0
        p.leader_sf_next_summon_disc = 0
        if p.leader_mana_bank_next > 0:
            p.temp_mana += p.leader_mana_bank_next
            p.leader_mana_bank_next = 0
        # V4.3 World Covenants: Mana Bank & Graveyard Death Mana carry-over
        if p.cov_mana_bank_next > 0:
            p.temp_mana += p.cov_mana_bank_next
            p.cov_mana_bank_next = 0
        if p.cov_death_mana_next > 0:
            p.temp_mana += p.cov_death_mana_next
            p.cov_death_mana_next = 0

        # Covenant start-of-turn checks & triggers (Own + World Symmetric + Opponent Tax Laws)
        cov = p.active_covenant_ops()
        if cov:
            _cov_cid = int(p.covenant_card_id)
            _cov_st = None
            if _cov_cid > 0:
                _cov_st = p.telemetry.cov_card_stats.get(_cov_cid)
                if _cov_st is None:
                    _cov_st = [0, 0, 0, 0, 0]  # [active_turns, reward_trig, penalty_trig, blocked_plays, tax_paid]
                    p.telemetry.cov_card_stats[_cov_cid] = _cov_st
                _cov_st[0] += 1
            if cov.get("turn_limit_lose", 0) > 0 and p.covenant_played_turn > 0 and (self.turn - p.covenant_played_turn) >= int(cov["turn_limit_lose"]):
                if _cov_st is not None:
                    _cov_st[2] += 1
                self._finish(1 - side, "CovenantTurnLimit")
                return
            win_hp_c = int(cov.get("cov_uncap_hp_win_at_500", 0))
            if win_hp_c > 0 and p.hp >= win_hp_c:
                self.done = True
                self.winner = side
                self.win_reason = "covenant_500_hp"
                return
            self_hp_loss = int(cov.get("self_hp_turn", 0))
            if self_hp_loss > 0:
                if _cov_st is not None:
                    _cov_st[2] += 1
                    _cov_st[4] += self_hp_loss
                self._damage_commander(side, self_hp_loss, source_side=-1)
                if self.done:
                    return
            if cov.get("discard_random_on_turn_start") and p.hand:
                disc_c = p.hand.pop(self.rng.randrange(len(p.hand)))
                p.graveyard.append(disc_c.card_id)
            if cov.get("cov_turn_start_revive_random_50def") and p.empty_slots() and p.board_count() < p.board_limit():
                g_mons = [cid for cid in p.graveyard if 0 < cid < 9000 and self.db.get(cid).type == "monster"]
                if g_mons:
                    rc_g = self.db.get(self.rng.choice(g_mons))
                    nu_rg = self._summon_monster(side, rc_g, p.empty_slots()[0], is_resurrected=True)
                    if nu_rg is not None:
                        half_d = max(1, pct_of(nu_rg.base_def, 50))
                        nu_rg.deff = min(nu_rg.deff, half_d)
            if cov.get("cov_turn_start_fill_t12_and_5atk_2x"):
                _t12_pool = [c for c in self.db.cards.values() if c.type == "monster" and not c.is_barrier and not c.is_evolving and c.tier in (1, 2)]
                while _t12_pool and p.empty_slots() and p.board_count() < p.board_limit():
                    rc_f = self.rng.choice(_t12_pool)
                    self._spawn_token(side, rc_f.atk, rc_f.deff, name=rc_f.name, slot=p.empty_slots()[0], tribe=rc_f.tribe, spawn_id=rc_f.id, use_card_stats=True)
            if cov.get("rew_cleanse"):
                for _cu in p.board_units():
                    _cu.cleanse()
            _st_3t = int(cov.get("cov_copy_opp_hand_and_steal_3t", 0))
            if _st_3t > 0 and p.covenant_played_turn > 0 and self.turn > p.covenant_played_turn and ((self.turn - p.covenant_played_turn) % _st_3t == 0):
                if opp.hand and len(p.hand) < p.hand_limit():
                    stolen_c = opp.hand.pop(self.rng.randrange(len(opp.hand)))
                    p.add_to_hand(stolen_c.card_id, is_copied=True)
                    p.telemetry.clones_made += 1
            if cov.get("cov_turn_start_cleanse_heal75"):
                for _cu in p.board_units():
                    _cu.cleanse()
                    _miss = max(0, _cu.max_def - _cu.deff)
                    if _miss > 0:
                        p.telemetry.def_healed += _cu.heal_def(max(1, pct_of(_miss, 75)))
            if cov.get("sac_every_2nd") and self.turn % 2 == 0:
                weak_ally = min(p.board_units(), key=lambda u: u.atk + u.deff, default=None)
                if weak_ally is not None:
                    if _cov_st is not None:
                        _cov_st[2] += 1
                    self._destroy_unit(side, weak_ally, killer_side=-1)
            rew_hp = int(cov.get("rew_hp_turn", 0))
            if rew_hp > 0:
                if _cov_st is not None:
                    _cov_st[1] += 1
                self._heal_commander_with_hooks(side, rew_hp)
            rew_face = int(cov.get("rew_enemy_face", 0))
            if rew_face > 0:
                if _cov_st is not None:
                    _cov_st[1] += 1
                self._damage_commander(1 - side, rew_face, source_side=side)
                if self.done:
                    return
            if cov.get("rew_enemy_mana_loss", 0) > 0:
                if _cov_st is not None:
                    _cov_st[1] += 1
                opp.locked_mana_next = min(3, opp.locked_mana_next + 1)
            if cov.get("rew_temp_mana", 0) > 0:
                if _cov_st is not None:
                    _cov_st[1] += 1
                p.temp_mana += int(cov["rew_temp_mana"])
            if cov.get("rew_disrupt_eot") and self.turn % 2 == 0:
                if opp.hand:
                    if _cov_st is not None:
                        _cov_st[1] += 1
                    opp.graveyard.append(opp.hand.pop(self.rng.randrange(len(opp.hand))).card_id)
                    p.telemetry.disruptions_applied += 1
            if cov.get("rew_steal_copy") and self.turn % 2 == 0:
                if opp.hand:
                    if _cov_st is not None:
                        _cov_st[1] += 1
                    p.add_to_hand(self.rng.choice(opp.hand).card_id, cost_mod=-1)
                    p.telemetry.clones_made += 1
            if cov.get("self_mana_tax_if_lt2") and p.board_count() < 2:
                if _cov_st is not None:
                    _cov_st[2] += 1
                    _cov_st[4] += 1
                p.mana = max(0, p.mana - 1)
            tok_n = int(cov.get("rew_token_turn", 0))
            if tok_n > 0:
                if _cov_st is not None:
                    _cov_st[1] += 1
                cov_sid = int(cov.get("spawn_id", 0))
                for _ in range(tok_n):
                    self._spawn_token(side, 4, 5, name="Covenant Token", haste=bool(cov.get("rew_haste", False)), spawn_id=cov_sid)

        # V4.3 Symmetric World & Opponent Start-of-Turn Covenant Laws (both_hp_turn, both_hp_escalate_step, opp_hp_turn)
        both_hp_t = self._world_cov_sum("both_hp_turn")
        both_hp_esc = self._world_cov_sum("both_hp_escalate_step")
        if both_hp_esc > 0:
            both_hp_t += both_hp_esc * max(1, self.turn)
        if both_hp_t > 0:
            self._damage_commander(side, both_hp_t, source_side=-1)
            if self.done:
                return
        opp_cov_st = opp.active_covenant_ops()
        if opp_cov_st:
            opp_hp_t = int(opp_cov_st.get("opp_hp_turn", 0))
            if opp_hp_t > 0:
                self._damage_commander(side, opp_hp_t, source_side=1 - side)
                if self.done:
                    return

        # Shared Environment start-of-turn blessing (Pure Positive, Matching-Element Monsters ONLY!)
        #   - Nature Arena (2): Alive Nature monsters grow +4/+8/+12 permanent DEF each turn
        if self.env_id == 2 and self.env_level > 0:
            lvl_idx = min(2, max(0, self.env_level - 1))
            grow_d = (4, 8, 12)[lvl_idx]
            cov_cap = int(cov.get("self_def_cap", 0)) if cov else 0
            for u in p.board_units():
                if u.element == 2:
                    u.apply_perm_buff(0, grow_d)
                    if cov_cap > 0:
                        u.max_def = min(u.max_def, cov_cap)
                        u.deff = min(u.deff, cov_cap)

        # Active Leader Spirit continuous start-of-turn tribal blessings (Owner-Only, Pure Continuous!)
        if self._leader_aura_on(side) and p.leader_ops:
            lops = p.leader_ops
            l_hp = int(lops.get("aura_heal_hp", 0))
            if l_hp > 0 and self._has_matching_tribe_ally(side):
                self._heal_commander_with_hooks(side, l_hp)
            l_hdef = int(lops.get("aura_heal_def", 0))
            if l_hdef > 0:
                for au in p.board_units():
                    if self._unit_matches_leader(side, au):
                        p.telemetry.def_healed += au.heal_def(l_hdef)
            l_cln = int(lops.get("aura_cleanse_turn", 0))
            if l_cln > 0:
                for au in p.board_units():
                    if self._unit_matches_leader(side, au):
                        au.cleanse()
                        p.telemetry.def_healed += au.heal_def(l_cln)
            l_tm = int(lops.get("aura_tribe_turn_mana", 0))
            if l_tm > 0 and self._has_matching_tribe_ally(side):
                p.temp_mana += l_tm
            l_ar = int(lops.get("aura_tribe_aether_ramp", 0))
            if l_ar > 0 and p.max_mana < p.mana_cap():
                t_cnt_r = sum(1 for au in p.board_units() if self._unit_matches_leader(side, au))
                if t_cnt_r >= 2:
                    p.max_mana = min(p.mana_cap(), p.max_mana + l_ar)
                    p.mana = min(p.mana_cap(), p.mana + l_ar)
            l_ban = int(lops.get("aura_banner_token", 0))
            if l_ban > 0 and p.board_count() <= 2 and p.board_count() < p.board_limit():
                l_tr = int(lops.get("tribe", 9))
                l_sid = int(lops.get("spawn_id", 0))
                tok = self._spawn_token(side, l_ban, l_ban + 2, name="Tribal Banner", haste=False, tribe=l_tr, spawn_id=l_sid)
                if tok is not None:
                    self._sync_leader_def_aura(side)
            # V4.5 Dual-Passive Leader System (tribe_passive 75% + sf_passive 25%) — Turn Start
            tp = lops.get("tribe_passive") or {}
            sp_l = lops.get("sf_passive") or {}
            tk = str(tp.get("kind", ""))
            sk = str(sp_l.get("kind", ""))
            if tk == "turn_grant_blood_siphon_one":
                elig = [au for au in p.board_units() if self._unit_matches_leader(side, au) and not au.is_barrier and au.blood_siphon_pct <= 0 and au.life_leech_pct <= 0]
                if elig:
                    elig[0].grant_blood_siphon(50)
            elif tk == "turn_grant_leech_one":
                elig = [au for au in p.board_units() if self._unit_matches_leader(side, au) and not au.is_barrier and au.life_leech_pct <= 0 and au.blood_siphon_pct <= 0]
                if elig:
                    elig[0].grant_leech(25)
            elif tk == "turn_start_heal_leader":
                amt = int(tp.get("v1", 10))
                if sk == "sf_presence_bonus_leader_heal" and any(self._unit_matches_leader_sf(side, au) for au in p.board_units()):
                    amt += int(sp_l.get("v1", 5))
                if amt > 0:
                    self._heal_commander_with_hooks(side, amt)
            if sk == "sf_turn_start_heal_def":
                hv = int(sp_l.get("v1", 3))
                for au in p.board_units():
                    if self._unit_matches_leader_sf(side, au):
                        p.telemetry.def_healed += au.heal_def(hv)
            elif sk == "sf_opp_first_spell_tax" and any(self._unit_matches_leader_sf(side, au) for au in p.board_units()):
                self._heal_commander_with_hooks(side, int(sp_l.get("v1", 3)))
            elif sk == "sf_turn_grant_blood_siphon_rand":
                elig_sf = [au for au in p.board_units() if self._unit_matches_leader_sf(side, au) and not au.is_barrier and au.life_leech_pct <= 0 and au.blood_siphon_pct <= 0]
                if elig_sf:
                    self.rng.choice(elig_sf).grant_blood_siphon(50)
            elif sk == "sf_turn_cleanse_one" and p.leader_cleanse_turn != self.turn:
                for au in p.board_units():
                    if self._unit_matches_leader_sf(side, au) and au.cleanse():
                        p.leader_cleanse_turn = self.turn
                        break
            if tk == "turn_start_temp_mana_if_tribe" and self._has_matching_tribe_ally(side):
                p.temp_mana += int(tp.get("v1", 1))
            elif tk == "turn_start_aoe_enemies_if_tribe" and self._has_matching_tribe_ally(side):
                aoe_d = int(tp.get("v1", 2))
                for eu in list(opp.board_units()):
                    if not eu.is_spy and eu.deff > 0:
                        self._damage_unit(1 - side, eu, aoe_d, source_side=side, is_aoe=True)
            elif tk == "turn_start_strongest_tribe_perm_def" and self._has_matching_tribe_ally(side):
                t_allies = [au for au in p.board_units() if self._unit_matches_leader(side, au)]
                if t_allies:
                    strongest = max(t_allies, key=lambda x: (x.atk + x.deff, x.tier))
                    strongest.apply_perm_buff(0, int(tp.get("v1", 2)))
            elif tk == "turn_start_2t_copy_opp_grave" and self._has_matching_tribe_ally(side):
                if (self.turn - p.leader_grave_copy_turn) >= 2 and len(p.hand) < p.hand_limit():
                    opp_mons = [cid for cid in opp.graveyard if self.db.get(cid).type == "monster"]
                    if opp_mons:
                        p.leader_grave_copy_turn = self.turn
                        p.add_to_hand(opp_mons[-1], is_copied=True)
                        p.telemetry.clones_made += 1
            elif tk == "turn_start_le2_spawn_tribe_t1_vanilla" and self._has_matching_tribe_ally(side):
                if p.board_count() <= int(tp.get("v1", 2)):
                    self._spawn_vanilla_catalog_t1(side, int(lops.get("tribe", 2)), 0)
            elif tk == "turn_start_2t_return_best_tribe_grave" and self._has_matching_tribe_ally(side):
                if (self.turn - p.leader_best_grave_turn) >= 2 and len(p.hand) < p.hand_limit():
                    l_tr_bg = int(lops.get("tribe", 3))
                    g_tribe = [cid for cid in p.graveyard if 0 < cid <= self.db.num_cards and self.db.get(cid).type == "monster" and self.db.get(cid).tribe == l_tr_bg]
                    if g_tribe:
                        best_cid = max(g_tribe, key=lambda cid: (self.db.get(cid).mana, self.db.get(cid).atk + self.db.get(cid).deff))
                        p.leader_best_grave_turn = self.turn
                        p.add_to_hand(best_cid, cost_mod=-int(tp.get("v1", 1)))
                        self._on_grave_recover(side)
            elif tk == "turn_start_poison_strongest_opp" and self._has_matching_tribe_ally(side):
                non_p = [eu for eu in opp.board_units() if not eu.is_spy and eu.deff > 0 and eu.poison <= 0]
                if non_p:
                    tgt_p = max(non_p, key=lambda x: (x.atk + x.deff, x.tier))
                    self._apply_status(1 - side, tgt_p, "poison", 1, source_side=side)
                else:
                    all_eu = [eu for eu in opp.board_units() if not eu.is_spy and eu.deff > 0]
                    if all_eu:
                        tgt_p = max(all_eu, key=lambda x: (x.atk + x.deff, x.tier))
                        self._damage_unit(1 - side, tgt_p, int(tp.get("v1", 3)), source_side=side)
            elif tk == "turn_start_strongest_perm_def" and self._has_matching_tribe_ally(side):
                m_allies = [au for au in p.board_units() if self._unit_matches_leader(side, au) and au.deff > 0]
                if m_allies:
                    strongest = max(m_allies, key=lambda x: (x.atk + x.deff, x.tier))
                    strongest.apply_perm_buff(0, int(tp.get("v1", 2)))

        # Draw 1 card (plus Covenant extra draw unless ban_self_extra_draw is active)
        if p.no_draw_turns > 0:
            p.no_draw_turns -= 1
        else:
            cov_xd = p.active_covenant_ops()
            ban_xd = bool(cov_xd and cov_xd.get("ban_self_extra_draw"))
            extra_d = 0 if ban_xd else ((int(cov_xd.get("rew_extra_draw", 0)) if cov_xd else 0) + self._world_cov_sum("both_extra_draw"))
            skip_h4 = bool(cov_xd and int(cov_xd.get("skip_draw_if_hand_ge4", 0)) > 0 and len(p.hand) >= int(cov_xd["skip_draw_if_hand_ge4"]))
            draws = (0 if skip_h4 else 1) + extra_d
            for _ in range(draws):
                self._draw_card(side, check_deckout=True)
                if self.done:
                    return

        # Record start-of-turn hand size (after draw) for Hand Economy analytics
        p.telemetry.hand_sum_start += len(p.hand)
        p.telemetry.hand_turns += 1
        self._turn_start_hand = len(p.hand)

        # Refresh own board units & decrement locked lanes
        if p.skill_tax_turns > 0:
            p.skill_tax_turns -= 1
            if p.skill_tax_turns <= 0:
                p.skill_tax_amt = 0
        if p.spell_tax_turns > 0:
            p.spell_tax_turns -= 1
            if p.spell_tax_turns <= 0:
                p.spell_tax_amt = 0
        if p.monster_tax_turns > 0:
            p.monster_tax_turns -= 1
            if p.monster_tax_turns <= 0:
                p.monster_tax_amt = 0
        if p.no_sac_turns > 0:
            p.no_sac_turns -= 1
        for sl_i in range(BOARD_SLOTS):
            if p.lane_locked_turns[sl_i] > 0:
                p.lane_locked_turns[sl_i] -= 1
        self._dmg_cause = "passive"
        for u in list(p.board_units()):
            if self.turn > u.last_own_turn:
                u.own_turns_survived += 1
                u.last_own_turn = self.turn
            u.prev_turn_def = u.deff
            u.temp_atk_buff = 0
            if u.temp_def_buff > 0:
                u.max_def = max(1, u.max_def - u.temp_def_buff)
                u.deff = min(u.deff, u.max_def)
                u.temp_def_buff = 0
            if u.ability_immune_turns > 0:
                u.ability_immune_turns -= 1
            if u.spell_immune_temp_turns > 0:
                u.spell_immune_temp_turns -= 1
                if u.spell_immune_temp_turns <= 0 and not any(pa.get("kind") == "spell_immune" for pa in u.passives):
                    u.spell_immune = False
            if u.vulnerable_turns > 0:
                u.vulnerable_turns -= 1
            # Protective self-buffs expire at the start of the owner's next turn (after shielding through opp turn).
            # Enemy debuffs (frozen, silenced, rooted, weakened, disarm_turns, skill_locked_turns, shared_pain_turns,
            # atk_halved_turns, atk_override_1t) tick ONLY at end of the affected owner's turn (Reform #12)!
            if u.cocoon_turns > 0:
                u.cocoon_turns -= 1
            if u.undying_turns > 0:
                u.undying_turns -= 1
            if u.half_dmg_turns > 0:
                u.half_dmg_turns -= 1
            if u.stealth_turns > 0:
                u.stealth_turns -= 1
                if u.stealth_turns <= 0 and not any(pa.get("kind") == "stealth" for pa in u.passives):
                    u.stealth = False
            if u.evasion_turns > 0:
                u.evasion_turns -= 1
            if u.mana_siphon_spy and p.mana > 0:
                p.mana -= 1
                opp.cov_mana_bank_next += 1
            if u.vengeance_turns > 0:
                u.vengeance_turns -= 1
                if u.vengeance_stored > 0:
                    self._damage_commander(1 - side, u.vengeance_stored, source_side=side)
                    u.vengeance_stored = 0
            if u.death_prophecy_turns > 0:
                u.death_prophecy_turns -= 1
                if u.death_prophecy_turns <= 0 and u.deff > 0:
                    _dp_dmg = max(1, u.deff)
                    self._destroy_unit(side, u, killer_side=1 - side, cause="spell")
                    self._rec_status(1 - side, "death_prophecy", dmg=_dp_dmg, kills=1)
                    continue
            u.guard_link_slot = -1
            u.attacked_this_turn = False
            u.skills_used_this_turn = 0
            u.skill_uses_this_turn = [0, 0]
            u.double_skill_1t = False
            u.double_strike_temp = False
            u.can_attack = u.can_ever_attack() and (u.frozen <= 0) and (u.sleep_turns <= 0) and (u.disarm_turns <= 0) and (u.cocoon_turns <= 0)

            # Ascend turn progress
            if not u.ascended and not u.is_silenced():
                for pa in u.passives:
                    if pa.get("kind") == "ascend":
                        u.ascend_turns += 1
                        if u.ascend_turns >= 2:
                            self._trigger_ascend(side, u, pa)

            # Turn-start unit heal/cleanse auras
            if not u.is_silenced():
                if u.turn_heal_def > 0:
                    for ally in p.board_units():
                        p.telemetry.def_healed += ally.heal_def(u.turn_heal_def)
                if u.turn_heal_hp > 0:
                    p.heal_hp(u.turn_heal_hp)
                if u.cleanse_aura_def > 0:
                    for ally in p.board_units():
                        if ally.cleanse():
                            p.telemetry.def_healed += ally.heal_def(u.cleanse_aura_def)
                            break
                for pa_ts in u.passives:
                    pk_ts = pa_ts.get("kind", "")
                    if pk_ts == "barrier_aegis_turn_def":
                        others_ts = [a for a in p.board_units() if a is not u and a.deff > 0]
                        if others_ts:
                            wk_ts = min(others_ts, key=lambda x: (x.deff, x.slot))
                            wk_ts.apply_perm_buff(0, max(1, int(pa_ts.get("v1", 5))))
                    elif pk_ts == "barrier_alpha_turn_leader_heal":
                        self._heal_commander_with_hooks(side, max(1, int(pa_ts.get("v1", 8))))
                    elif pk_ts == "barrier_alpha_adj_cleanse_heal":
                        hv_a = max(1, int(pa_ts.get("v1", 8)))
                        for _as in (u.slot - 1, u.slot + 1):
                            if 0 <= _as < BOARD_SLOTS and p.board[_as] is not None and p.board[_as].deff > 0:
                                p.board[_as].cleanse()
                                p.telemetry.def_healed += p.board[_as].heal_def(hv_a)
                    elif pk_ts == "barrier_pyro_turn_burn_pulse":
                        if any(not eu.is_spy and eu.deff > 0 and eu.burn_turns > 0 for eu in self.players[1 - side].board_units()):
                            self._damage_commander(1 - side, max(1, int(pa_ts.get("v1", 4))), source_side=side)
                    elif pk_ts == "barrier_viper_turn_poison_weakest":
                        cands_vp = [eu for eu in self.players[1 - side].board_units() if not eu.is_spy and not eu.is_barrier and eu.deff > 0 and eu.poison <= 0 and not eu.status_immune]
                        if cands_vp:
                            wk_vp = min(cands_vp, key=lambda x: (x.deff, x.slot))
                            self._apply_status(1 - side, wk_vp, "poison", 1, source_side=side)
                    elif pk_ts == "barrier_mirage_turn_stealth_weakest":
                        cands_ms = [a for a in p.board_units() if not a.is_barrier and a.deff > 0 and not a.stealth]
                        if cands_ms:
                            wk_ms = min(cands_ms, key=lambda x: (x.deff, x.slot))
                            wk_ms.stealth = True
                    elif pk_ts == "barrier_hive_turn_swarm_def":
                        if p.board_count() >= 3:
                            inc_h = max(1, int(pa_ts.get("v1", 2)))
                            cap_h = max(inc_h, int(pa_ts.get("cap", 10)))
                            for a in p.board_units():
                                if a.deff > 0 and a.hive970_def_gained < cap_h:
                                    add_h = min(inc_h, cap_h - a.hive970_def_gained)
                                    a.apply_perm_buff(0, add_h)
                                    a.hive970_def_gained += add_h
                    elif pk_ts == "barrier_reaper_turn_entomb":
                        if self.turn % 2 == 0:
                            self._hs_entomb_top_from_deck(side)
                            self._heal_commander_with_hooks(side, max(1, int(pa_ts.get("v1", 8))))
                    elif pk_ts == "barrier_tactician_turn_skill_disc":
                        p.next_skill_disc_1t = max(p.next_skill_disc_1t, max(1, int(pa_ts.get("v1", 1))))
                    elif pk_ts == "barrier_tactician_turn_skill_ally_def":
                        cands_t = [a for a in p.board_units() if a.deff > 0 and self._hs_unit_has_active_skill(a) and a.tact1251_def_gained < 15]
                        if cands_t:
                            wk_t = min(cands_t, key=lambda x: (x.deff, x.slot))
                            add_t = min(max(1, int(pa_ts.get("v1", 5))), 15 - wk_t.tact1251_def_gained)
                            wk_t.apply_perm_buff(0, add_t)
                            wk_t.tact1251_def_gained += add_t
                    elif pk_ts == "barrier_arcane_turn_spell_power":
                        p.spell_power_temp += max(1, int(pa_ts.get("v1", 2)))
                    elif pk_ts == "barrier_arcane_turn_spell_disc":
                        p.first_spell_disc_1t = max(p.first_spell_disc_1t, max(1, int(pa_ts.get("v1", 1))))

        b_cnt = p.board_count()
        if b_cnt > p.telemetry.max_board_units:
            p.telemetry.max_board_units = b_cnt
        # V5.0 Hive #810: snapshot opponent's weakest ally at start of active player's turn
        opp_sn = self.players[1 - side]
        opp_allies_sn = [a for a in opp_sn.board_units() if a.deff > 0]
        if opp_allies_sn:
            non810 = [a for a in opp_allies_sn if not (a.has_hidden_stance and a.hidden_stance_id == 163)]
            pool_sn = non810 if non810 else opp_allies_sn
            opp_sn.hs_weakest_ally_start_ref = min(pool_sn, key=lambda x: (x.deff, x.slot))
        else:
            opp_sn.hs_weakest_ally_start_ref = None
        opp_sn.hs_weakest_ally_died_turn = False
        # V5.0 Reaper #1112: snapshot active player's graveyard length at start of their turn
        opp_sn.hs_opp_grave_start_len = len(p.graveyard)
        opp_sn.hs_opp_sac_or_discard_turn = False
        # V5.0 Tactician: apply pending next-turn skill buffs/discounts/double-skill cleanly for active player p
        if p.hs_next_skill_bonus > 0:
            p.skill_bonus_temp += p.hs_next_skill_bonus
            p.hs_next_skill_bonus = 0
        if p.hs_next_skill_disc > 0:
            p.turn_skill_disc_1t = max(p.turn_skill_disc_1t, p.hs_next_skill_disc)
            p.hs_next_skill_disc = 0
        if p.hs_next_skill_cap1:
            p.turn_skill_disc_1t = max(p.turn_skill_disc_1t, 7)
            p.hs_next_skill_cap1 = False
        for au_ds in p.board_units():
            if au_ds.hs_next_double_skill:
                au_ds.hs_next_double_skill = False
                au_ds.double_skill_1t = True
        # V5.0 Arcane: apply pending next-turn Spell Power & non-stacking Echo cleanly
        if p.hs_next_spell_power > 0:
            p.spell_power_temp += p.hs_next_spell_power
            p.hs_next_spell_power = 0
        if p.hs_next_echo_spell:
            p.echo_next_spell = True
            p.hs_next_echo_spell = False
        if b_cnt >= 5:
            p.telemetry.turns_with_full_board += 1

        # Pillar #4 & #9: Start-of-turn hand playability + Strategic Intelligence choice depth (1 single mask call!)
        lmask = self.get_legal_mask(side)
        _n_leg = int(lmask.sum())
        p.telemetry.si_legal_actions_sum += _n_leg
        _has_sac = bool(lmask[1:8].any())
        if _has_sac:
            p.telemetry.si_sac_avail_turns += 1
        _playable_cards = 0
        if p.hand:
            p.telemetry.cu_hand_checks_cards += len(p.hand)
            for h_i in range(len(p.hand)):
                base_a = 8 + h_i * BOARD_SLOTS
                if lmask[base_a : base_a + BOARD_SLOTS].any():
                    _playable_cards += 1
                else:
                    p.telemetry.cu_hand_unplayable_cards += 1
        _n_skills_leg = int(lmask[50:62].sum())
        _dist_ch = (1 if _has_sac else 0) + _playable_cards + _n_skills_leg + (1 if bool(lmask[AETHER_DRAW_ACTION]) else 0)
        p.telemetry.si_distinct_choices_sum += _dist_ch
        if _dist_ch == 0:
            p.telemetry.si_forced_pass_turns += 1
            p.telemetry.si_choice_hist[0] += 1
        elif _dist_ch == 1:
            p.telemetry.si_choice_hist[1] += 1
        elif _dist_ch <= 3:
            p.telemetry.si_choice_hist[2] += 1
        elif _dist_ch <= 5:
            p.telemetry.si_choice_hist[3] += 1
        elif _dist_ch <= 7:
            p.telemetry.si_choice_hist[4] += 1
        else:
            p.telemetry.si_choice_hist[5] += 1

    # ------------------------------------------------------------------
    # Dynamic Stat & Aura Calculations (Strict Integer!)
    # ------------------------------------------------------------------
    def _leader_aura_on(self, side: int) -> bool:
        p = self.players[side]
        _cov_ml = p.active_covenant_ops()
        if _cov_ml and _cov_ml.get("mute_own_leader"):
            return False
        return p.leader_active and (not p.leader_exorcised) and (p.leader_muted_turns <= 0)

    def _unit_matches_leader(self, side: int, u: MonsterUnit) -> bool:
        p = self.players[side]
        if not self._leader_aura_on(side) or not p.leader_ops:
            return False
        if u.is_barrier or u.is_spy:
            return False
        if u.chameleon and not u.is_silenced():
            return True
        return u.tribe == int(p.leader_ops.get("tribe", -2))

    def _unit_matches_leader_sf(self, side: int, u: MonsterUnit) -> bool:
        if not self._unit_matches_leader(side, u):
            return False
        p = self.players[side]
        sf_id = int((p.leader_ops or {}).get("subfaction_id", 0) or 0)
        return sf_id > 0 and int(u.visual_family_id) == sf_id

    def _has_matching_tribe_ally(self, side: int) -> bool:
        if not self._leader_aura_on(side):
            return False
        p = self.players[side]
        return any(self._unit_matches_leader(side, u) for u in p.board_units())

    def _sync_leader_def_aura(self, side: int) -> None:
        """Synchronizes continuous Leader +DEF aura cleanly across all matching-Tribe allies on board."""
        p = self.players[side]
        target_def = int(p.leader_ops.get("aura_def", 0)) if (self._leader_aura_on(side) and p.leader_ops) else 0
        for u in p.board_units():
            want = target_def if (target_def > 0 and self._unit_matches_leader(side, u)) else 0
            diff = want - u.leader_def_applied
            if diff > 0:
                u.max_def += diff
                u.deff += diff
                u.leader_def_applied = want
            elif diff < 0:
                u.max_def = max(1, u.max_def + diff)
                u.deff = max(1, min(u.deff, u.max_def))
                u.leader_def_applied = want

    def _effective_atk(self, side: int, u: MonsterUnit) -> int:
        """Computes strict integer effective ATK respecting Barrier/All-Attack/Spy ATK lock."""
        if u.is_barrier:
            return 0
        if u.is_spy:
            return 1
        if u.atk_locked:
            # All-Attack units can NEVER gain ATK from ANY source; only weakened reduces them
            return max(0, int(u.base_atk - u.weakened - int(getattr(u, "_evo_atk_damp_1t", 0))))

        p = self.players[side]
        opp = self.players[1 - side]
        atk = int(u.atk + u.temp_atk_buff)

        # Shared Environment Bespoke ATK Modifiers:
        # Shared Environment Pure-Positive Home ATK Auras (Matching-Element Monsters ONLY!):
        #   - Fire Arena  (0): +4/+8/+12 ATK for Fire monsters
        #   - Ice Arena   (4): +3/+6/+10 ATK for Ice monsters
        #   - Light Arena (7): +4/+8/+12 ATK for Light monsters
        if self.env_id >= 0 and self.env_level > 0 and u.element == self.env_id:
            el_idx = min(2, max(0, self.env_level - 1))
            if self.env_id == 0:
                atk += (5, 10, 15)[el_idx]
            elif self.env_id == 7:
                atk += (2, 4, 6)[el_idx]
            elif self.env_id == 4:
                atk += (3, 6, 10)[el_idx]

        # Leader Owner-Only Pure Continuous Tribal ATK Auras
        if self._unit_matches_leader(side, u) and p.leader_ops:
            lops = p.leader_ops
            atk += int(lops.get("aura_atk", 0))
            if u.slot in CENTER_SLOTS:
                atk += int(lops.get("aura_center_atk", 0))
            if u.slot in FLANK_SLOTS:
                atk += int(lops.get("aura_flank_atk", 0))
            if opp.board[u.slot] is None:
                atk += int(lops.get("aura_open_lane_atk", 0))
            l_pack = int(lops.get("aura_pack_atk", 0))
            if l_pack > 0:
                t_cnt = sum(1 for au in p.board_units() if self._unit_matches_leader(side, au))
                if t_cnt > 1:
                    atk += l_pack * (t_cnt - 1)
            l_grave = int(lops.get("aura_grave_atk", 0))
            if l_grave > 0:
                l_tr = int(lops.get("tribe", -2))
                g_cnt = sum(1 for cid in p.graveyard if self.db.get(cid).tribe == l_tr)
                atk += min(l_grave, g_cnt * 3)
            l_low = int(lops.get("aura_low_hp_atk", 0))
            if l_low > 0 and p.hp <= 220:
                atk += l_low
            l_high = int(lops.get("aura_high_hp_atk", 0))
            if l_high > 0 and p.hp >= 280:
                atk += l_high
            _tp_ea = lops.get("tribe_passive") or {}
            if _tp_ea.get("kind") == "aura_3plus_board_tribe_atk" and p.board_count() >= 3:
                atk += int(_tp_ea.get("v1", 3))
            elif _tp_ea.get("kind") == "aura_pack_atk_per_other_ally":
                others_cnt = max(0, p.board_count() - 1)
                atk += int(_tp_ea.get("v1", 1)) * others_cnt
            elif _tp_ea.get("kind") == "aura_tribe_grave_scale_atk_def":
                g_mon_cnt = sum(1 for cid in p.graveyard if 0 < cid <= self.db.num_cards and self.db.get(cid).type == "monster")
                atk += min(int(_tp_ea.get("v2", 6)), (g_mon_cnt // 2) * int(_tp_ea.get("v1", 1)))
            _sp_ea = lops.get("sf_passive") or {}
            if self._unit_matches_leader_sf(side, u):
                if _sp_ea.get("kind") == "sf_flank_1_6_aura_atk" and u.slot in (0, 5):
                    atk += int(_sp_ea.get("v1", 3))
                elif _sp_ea.get("kind") == "sf_center_3_4_aura_atk_def" and u.slot in (2, 3):
                    atk += int(_sp_ea.get("v1", 2))
                elif _sp_ea.get("kind") == "sf_3plus_abilities_aura_atk_def" and (len(u.passives) + len(u.actives)) >= 3:
                    atk += int(_sp_ea.get("v1", 3))
                elif _sp_ea.get("kind") == "sf_hand_spells_aura_atk":
                    sp_h = sum(1 for hc in p.hand if self.db.get(hc.card_id).type == "spell")
                    atk += min(int(_sp_ea.get("v2", 6)), sp_h * int(_sp_ea.get("v1", 2)))

        # Covenant bonus / penalty
        cov = p.active_covenant_ops()
        if cov:
            if cov.get("cov_strike_with_def") and not u.is_barrier:
                return max(0, u.deff)
            atk += int(cov.get("rew_atk", 0))
            atk -= int(cov.get("self_atk_pen", 0))
            spct = int(cov.get("rew_stat_pct", 0))
            if spct > 0:
                atk += pct_of(u.base_atk, spct)
            pen_pct = int(cov.get("self_atk_pct_pen", 0))
            if pen_pct > 0:
                atk -= pct_of(atk, pen_pct)

        # Dynamic monster passives (only when not silenced)
        if not u.is_silenced():
            if u.enrage_active and u.enrage_atk > 0:
                atk += u.enrage_atk
            if u.full_def_double_atk > 0 and u.deff >= u.max_def:
                atk += u.full_def_double_atk
            if u.lone_wolf_atk > 0 and p.board_count() == 1:
                atk += u.lone_wolf_atk
            if u.open_lane_atk > 0 and opp.board[u.slot] is None:
                atk += u.open_lane_atk
            if u.flank_atk > 0 and u.slot in FLANK_SLOTS:
                atk += u.flank_atk
            if u.pack_atk > 0:
                atk += u.pack_atk * max(0, p.board_count() - 1)
            if u.grave_scale_atk > 0:
                atk += min(12, u.grave_scale_atk * (len(p.graveyard) // 3))

        # V4.2 Team low-hand frenzy aura (active whenever any unsilenced ally has low_hand_frenzy_atk & hand <= 3)
        if len(p.hand) <= 3:
            for _au in p.board_units():
                if not _au.is_silenced() and _au.low_hand_frenzy_atk > 0:
                    atk += _au.low_hand_frenzy_atk

        # V2.6 Allied continuous ATK auras (Same-Tribe %, Same-Element %, Adjacent Ally flat)
        for au in p.board_units():
            if au.is_silenced():
                continue
            if au.aura_tribe_atk_pct > 0 and au is not u and (u.chameleon or (au.tribe >= 0 and au.tribe == u.tribe)):
                atk += max(1, pct_of(u.base_atk, au.aura_tribe_atk_pct))
            if au.aura_elem_atk_pct > 0 and au is not u and au.element >= 0 and au.element == u.element:
                atk += max(1, pct_of(u.base_atk, au.aura_elem_atk_pct))
            if au.aura_adj_atk > 0 and abs(au.slot - u.slot) == 1:
                atk += au.aura_adj_atk

        # Opposing weakening auras
        opp_u = opp.board[u.slot]
        if opp_u is not None and not opp_u.is_silenced():
            if opp_u.aura_weaken_opp > 0:
                atk -= opp_u.aura_weaken_opp
            for pa in opp_u.passives:
                if pa.get("kind") == "barrier_skill_tax_aura" and int(pa.get("v2", 0)) > 0:
                    atk -= int(pa["v2"])
        if self._has_matching_tribe_ally(1 - side) and opp.leader_ops:
            atk -= int(opp.leader_ops.get("aura_weaken_opp", 0))

        # Weakened debuff & V4.3/V4.4 spell ATK modifiers (including Berserk +45% ATK)
        atk -= int(u.weakened) + int(getattr(u, "_evo_atk_damp_1t", 0))
        if u.berserk_turns > 0 and atk > 0:
            atk += max(1, pct_of(atk, u.berserk_atk_pct))
        if u.atk_override_1t >= 0:
            return max(0, int(u.atk_override_1t))
        if u.atk_halved_turns > 0:
            atk = max(0, atk // 2)
        if cov and cov.get("freeze_self_base_atk"):
            atk = min(atk, u.base_atk)
        return max(0, int(atk))

    def _world_cov_sum(self, key: str) -> int:
        tot = 0
        for pl in self.players:
            c = pl.active_covenant_ops()
            if c:
                tot += int(c.get(key, 0))
        return tot

    def _world_cov_any(self, key: str) -> bool:
        for pl in self.players:
            c = pl.active_covenant_ops()
            if c and c.get(key):
                return True
        return False

    def _allowed_summon_slots(self, side: int) -> List[int]:
        p = self.players[side]
        opp = self.players[1 - side]
        empty = p.empty_slots()
        if not empty:
            return empty
        _cov_fl = p.active_covenant_ops()
        if _cov_fl and _cov_fl.get("ban_flank_1_6_summon"):
            empty = [sl for sl in empty if sl not in (0, 5)]
            if not empty:
                return empty
        # World Narrow Bridge Law (4 lanes = seal 0 & 5; 3 lanes = seal 0, 1, 5)
        narrow = 6
        for pl in self.players:
            wc = pl.active_covenant_ops()
            if wc:
                nl = int(wc.get("both_narrow_lanes", 0))
                if 0 < nl < narrow:
                    narrow = nl
        if narrow == 4:
            empty = [sl for sl in empty if sl in (1, 2, 3, 4)]
        elif narrow <= 3:
            empty = [sl for sl in empty if sl in (2, 3, 4)]
        cov = p.active_covenant_ops()
        if not cov or not empty:
            return empty
        if cov.get("center_only_summon"):
            empty = [sl for sl in empty if sl in CENTER_SLOTS]
        if cov.get("flanks_only_summon"):
            empty = [sl for sl in empty if sl in FLANK_SLOTS]
        if cov.get("only_opposing_summon"):
            opp_s = [sl for sl in empty if opp.board[sl] is not None]
            if opp_s:
                empty = opp_s
        if cov.get("only_open_lane_summon"):
            open_s = [sl for sl in empty if opp.board[sl] is None]
            if open_s:
                empty = open_s
        return empty

    def _effective_evasion(self, side: int, u: MonsterUnit) -> int:
        opp_cov_te = self.players[1 - side].active_covenant_ops()
        if (opp_cov_te and opp_cov_te.get("opp_disable_taunt_evasion")) or self.players[1 - side].ignore_opp_ref_ev_turn == self.turn:
            return 0
        ev = 0 if (u.is_silenced() or u.is_barrier) else int(u.evasion_pct)
        if u.evasion_turns > 0:
            ev = max(ev, 50)
        _ocov_ev = self.players[1 - side].active_covenant_ops()
        if _ocov_ev and _ocov_ev.get("cov_pierce_reduce_evasion"):
            return 0
        if self.env_id >= 0 and self.env_level > 0 and u.element == self.env_id:
            el_idx = min(2, max(0, self.env_level - 1))
            if self.env_id == 8:  # Air Arena: +6/+12/+18% Evasion for Air monsters ONLY
                ev += (6, 12, 18)[el_idx]
            elif self.env_id == 9:  # Sand Arena: +5/+10/+15% Evasion for Sand monsters ONLY
                ev += (5, 10, 15)[el_idx]
        if self._unit_matches_leader(side, u) and self.players[side].leader_ops:
            ev += int(self.players[side].leader_ops.get("aura_evasion", 0))
            _tp_ev = self.players[side].leader_ops.get("tribe_passive") or {}
            if _tp_ev.get("kind") == "tribe_evasion_pct":
                ev += int(_tp_ev.get("v1", 12))
        cov_ev = self.players[side].active_covenant_ops()
        if cov_ev:
            ev += int(cov_ev.get("rew_evasion", 0))
        ev += _evo.evo_extra_evasion(self, side, u)
        ev += _bar.bar_get_evasion_bonus(self, side, u)
        ev += _mon.mon_get_evasion_bonus(self, side, u)
        return min(65, max(0, int(ev)))

    def _effective_reflect(self, side: int, u: MonsterUnit) -> Tuple[int, int]:
        flat = 0 if u.is_silenced() else int(u.reflect_flat)
        rpct = 0 if u.is_silenced() else int(u.reflect_pct)
        if not u.is_silenced() and u.enrage_active:
            flat += u.enrage_reflect
        if self.env_id >= 0 and self.env_level > 0 and u.element == self.env_id:
            el_idx = min(2, max(0, self.env_level - 1))
            if self.env_id == 5:  # Earth Arena: +6/+12/+18 Reflect for Earth monsters ONLY
                flat += (6, 12, 18)[el_idx]
            elif self.env_id == 4:  # Ice Arena: +4/+8/+12 Reflect for Ice monsters ONLY
                flat += (4, 8, 12)[el_idx]
        p = self.players[side]
        if self._unit_matches_leader(side, u) and p.leader_ops:
            flat += int(p.leader_ops.get("aura_reflect", 0))
            _tp_rf = p.leader_ops.get("tribe_passive") or {}
            if _tp_rf.get("kind") in ("aura_tribe_reflect_flat", "tribe_reflect_flat"):
                flat += int(_tp_rf.get("v1", 3))
        cov_ref = p.active_covenant_ops()
        if cov_ref:
            flat += int(cov_ref.get("rew_reflect", 0))
            if int(cov_ref.get("rew_reflect_pct", 0)) > 0:
                rpct = 50
        # Fixed 50% Percentage Reflect Law (non-stacking across passives, buffs, and covenants)
        rpct = 50 if rpct > 0 else 0
        return max(0, flat), rpct

    def _effective_card_cost(self, side: int, hc: HandCard) -> int:
        c = self.db.get(hc.card_id)
        cost = int(c.mana) + int(hc.cost_mod)
        p = self.players[side]
        # Electric Arena (3): Electric Monsters in hand cost -1/-2/-3 less Mana (floor 0, never negative!)
        if self.env_id == 3 and self.env_level > 0 and c.type == "monster" and c.element == 3:
            cost -= (1, 2, 3)[min(2, max(0, self.env_level - 1))]
        # High-Tier Cost Discount passives on board
        for u in p.board_units():
            if u.is_silenced():
                continue
            if u.cost_discount_mode == 0 and c.type == "spell":
                cost -= 1
            elif u.cost_discount_mode == 1 and c.type == "monster":
                cost -= 1
            elif u.cost_discount_mode == 2:
                cost -= 1
        # Mages Tribe-Path first-spell-turn -1 discount aura (#1375 P1 / #1330 P1, non-stacking, min 1 Mana)
        if c.type == "spell" and p.spells_played_turn == 0 and cost > 1:
            from . import tribe_mechanics as _tr_c
            if _tr_c.tr_has_first_spell_discount_aura(self, side):
                cost = max(1, cost - 1)
        # V4.3 Leader Pure-Positive Tribal Card Cost Discounts (1st matching tribe monster or 1st spell while tribe on board)
        if self._leader_aura_on(side) and p.leader_ops:
            lops_c = p.leader_ops
            if c.type == "monster" and not c.is_barrier and p.leader_tribe_summons_turn == 0:
                l_tr_c = int(lops_c.get("tribe", -2))
                c_disc = int(lops_c.get("aura_tribe_cost_disc", 0))
                _tp_c = lops_c.get("tribe_passive") or {}
                if _tp_c.get("kind") == "first_tribe_summon_disc":
                    c_disc += int(_tp_c.get("v1", 1))
                if c_disc > 0 and (c.tribe == l_tr_c or any(pa.get("kind") == "chameleon" for pa in c.passives)):
                    cost = max(1, cost - c_disc) if cost >= 1 else 0
            if c.type == "monster" and not c.is_barrier and c.tier == 2:
                _sp_t2 = lops_c.get("sf_passive") or {}
                if _sp_t2.get("kind") == "sf_t2_cost_1":
                    l_tr_t2 = int(lops_c.get("tribe", -2))
                    l_sf_t2 = int(lops_c.get("subfaction_id", 0) or 0)
                    if c.tribe == l_tr_t2 and l_sf_t2 > 0 and int(c.visual_family_id) == l_sf_t2:
                        cost = min(cost, int(_sp_t2.get("v1", 1)))
            if c.type == "monster" and p.leader_sf_next_summon_disc > 0:
                cost = max(1, cost - p.leader_sf_next_summon_disc) if cost >= 1 else 0
            elif c.type == "spell" and not p.leader_spell_disc_used_turn:
                sp_disc = int(lops_c.get("aura_spell_disc", 0))
                if sp_disc > 0 and self._has_matching_tribe_ally(side):
                    cost -= sp_disc
                _sp_sd3 = lops_c.get("sf_passive") or {}
                if _sp_sd3.get("kind") == "sf_turn_start_3grave_first_spell_disc" and p.spells_played_turn == 0:
                    if any(self._unit_matches_leader_sf(side, au) for au in p.board_units()):
                        g_m3 = sum(1 for cid in p.graveyard if 0 < cid <= self.db.num_cards and self.db.get(cid).type == "monster")
                        if g_m3 >= int(_sp_sd3.get("v2", 3)):
                            cost -= int(_sp_sd3.get("v1", 1))
                _tp_sp_d = lops_c.get("tribe_passive") or {}
                if _tp_sp_d.get("kind") == "first_spell_disc_if_tribe" and p.spells_played_turn == 0 and self._has_matching_tribe_ally(side):
                    cost -= int(_tp_sp_d.get("v1", 1))
            if c.type == "spell" and self._has_matching_tribe_ally(side):
                _tp_hsd = lops_c.get("tribe_passive") or {}
                if _tp_hsd.get("kind") == "heavy_spell_4plus_cost_disc" and c.mana >= int(_tp_hsd.get("v2", 4)):
                    cost -= int(_tp_hsd.get("v1", 1))
        # V4.5 Opponent Sparta Leader Taxes (Golden Middle Rule: active only when matching Tribe/SF is on board!)
        opp_p = self.players[1 - side]
        if self._leader_aura_on(1 - side) and opp_p.leader_ops:
            olops = opp_p.leader_ops
            otp = olops.get("tribe_passive") or {}
            osp = olops.get("sf_passive") or {}
            if False and c.type == "spell" and p.spells_played_turn == 0 and osp.get("kind") == "sf_opp_first_spell_tax":
                if any(self._unit_matches_leader_sf(1 - side, eu) for eu in opp_p.board_units()):
                    cost += int(osp.get("v1", 1))
            elif c.type == "monster" and p.monsters_summoned_turn == 0 and otp.get("kind") == "outnumber_opp_first_monster_tax":
                if self._has_matching_tribe_ally(1 - side) and opp_p.board_count() > p.board_count():
                    cost += int(otp.get("v1", 2))
        # Covenant spell discounts & cost taxes
        cov = p.active_covenant_ops()
        if cov:
            if cov.get("cov_first_play_free_0m") and p.cards_played_turn == 0:
                return 0
            if cov.get("cov_copied_cards_disc_2", 0) > 0 and hc.is_copied:
                d_cp = int(cov["cov_copied_cards_disc_2"])
                cost = max(1, cost - d_cp) if c.type == "monster" else max(0, cost - d_cp)
            if cov.get("orig_monster_tax", 0) > 0 and c.type == "monster" and not hc.is_copied:
                cost += int(cov["orig_monster_tax"])
            if cov.get("cov_topdeck_disc_1") and hc.drawn_turn == self.turn:
                cost = max(1, cost - 1) if c.type == "monster" else max(0, cost - 1)
            if cov.get("cov_second_play_half_cost") and p.cards_played_turn == 1 and cost > 0:
                cost = (cost + 1) // 2
            if c.type == "spell":
                cost -= int(cov.get("rew_spell_disc", 0))
                cost += int(cov.get("spell_tax_all", 0))
                if p.spell_tax_turns > 0 and p.spell_tax_amt > 0:
                    cost += p.spell_tax_amt
                if int(cov.get("cov_first_spell_turn_disc_1", 0)) > 0 and p.spells_played_turn == 0:
                    cost = max(0, cost - int(cov["cov_first_spell_turn_disc_1"]))
                if int(cov.get("cov_all_spells_double_cast_and_disc2", 0)) > 0:
                    cost = max(1, cost - int(cov["cov_all_spells_double_cast_and_disc2"]))
            elif c.type == "monster":
                cost += int(cov.get("monster_tax_all", 0))
                if p.monster_tax_turns > 0 and p.monster_tax_amt > 0:
                    cost += p.monster_tax_amt
                if c.tier >= 5:
                    cost += int(cov.get("monster_tax_high", 0))
                if int(cov.get("tax_low_monsters_t13_plus1", 0)) > 0 and c.tier in (1, 2, 3):
                    cost += int(cov["tax_low_monsters_t13_plus1"])
                if int(cov.get("tax_summon_before_spell_turn", 0)) > 0 and p.spells_played_turn == 0:
                    cost += int(cov["tax_summon_before_spell_turn"])
        if c.type == "spell" and p.first_spell_disc_1t > 0 and p.spells_played_turn == 0:
            cost = max(0, cost - p.first_spell_disc_1t)
        if c.type == "spell" and int(getattr(p, "_evo_first_mage_disc", 0)) > 0 and p.spells_played_turn == 0:
            cost = max(0, cost - int(p._evo_first_mage_disc))
        return max(0, int(cost))

    def _effective_skill_cost(self, side: int, u: MonsterUnit, op: Dict[str, Any]) -> int:
        cost = int(op.get("cost", 1))
        p = self.players[side]
        # Skill Conduit / Leader / Covenant / Spell buff discounts (Environments never tax/alter skill cost!)
        for ally in p.board_units():
            if not ally.is_silenced() and ally.skill_conduit > 0:
                cost -= 1
                break
        # #774 P2: Star-Spark Discount (first Electric manual Active Skill each turn costs -1 Mana, min 1, non-stacking)
        if u is not None and u.element == 3 and not getattr(p, "_mon_774_disc_used", False) and cost > 1:
            if any(not a.is_silenced() and any(pa.get("kind") == "mon_el_774_star_spark_discount" for pa in a.passives) for a in p.board_units()):
                cost = max(1, cost - 1)
        if self._unit_matches_leader(side, u) and p.leader_ops:
            cost -= int(p.leader_ops.get("aura_skill_disc", 0))
        cov_skd = p.active_covenant_ops()
        if cov_skd:
            if cov_skd.get("cov_single_skill_free_double_trigger") and p.leader_all_skills_turn == 0:
                return 0
            if int(cov_skd.get("cov_all_skills_cost_1_and_12_face", 0)) > 0:
                return min(1, max(0, int(op.get("cost", 1))))
            cost -= int(cov_skd.get("rew_skill_disc", 0))
            cost += int(cov_skd.get("self_skill_tax", 0))
        cost -= p.skill_discount_temp
        if p.skill_tax_turns > 0 and p.skill_tax_amt > 0:
            cost += p.skill_tax_amt
        if p.free_skills_1t:
            return 0
        if p.next_skill_disc_1t > 0 and cost > 1:
            cost = max(1, cost - p.next_skill_disc_1t)
        if p.turn_skill_disc_1t > 0 and cost > 1:
            cost = max(1, cost - p.turn_skill_disc_1t)
        if u is not None and u.next_skill_cost1 and cost > 1:
            cost = 1
        if u is not None and int(getattr(u, "_tr_de_next_skill_disc", 0)) > 0 and cost > 1:
            cost = max(1, cost - int(getattr(u, "_tr_de_next_skill_disc", 0)))
        for eu in self.players[1 - side].board_units():
            if not eu.is_silenced():
                for pa in eu.passives:
                    if pa.get("kind") == "barrier_skill_tax_aura":
                        cost += max(1, int(pa.get("v1", 1)))
        if self._leader_aura_on(side) and p.leader_ops and u is not None and self._unit_matches_leader(side, u):
            _tp_skc = p.leader_ops.get("tribe_passive") or {}
            if _tp_skc.get("kind") == "first_tribe_skill_cost_disc" and p.leader_tribe_skills_turn == 0:
                cost -= int(_tp_skc.get("v1", 1))
        opp_sk = self.players[1 - side]
        if self._leader_aura_on(1 - side) and opp_sk.leader_ops:
            _otp_sk = opp_sk.leader_ops.get("tribe_passive") or {}
            if _otp_sk.get("kind") == "aura_opp_skill_tax" and self._has_matching_tribe_ally(1 - side):
                cost += int(_otp_sk.get("v1", 1))
        # V5.2 Evolving skill cost discounts (#1025, #1491, #1479)
        if int(getattr(p, "_evo_next_skill_disc", 0)) > 0:
            cost -= int(p._evo_next_skill_disc)
        _td_map = getattr(p, "_evo_next_tribe_skill_disc", None)
        if _td_map and u is not None and int(_td_map.get(u.tribe, 0)) > 0:
            cost -= int(_td_map[u.tribe])
        if int(getattr(p, "_evo_first_mage_disc", 0)) > 0 and u is not None and u.tribe == 1:
            cost -= int(p._evo_first_mage_disc)
        return max(0, int(cost))

    def _effective_skill_power_bonus(self, side: int, u: Optional[MonsterUnit] = None) -> int:
        p = self.players[side]
        bonus = p.skill_bonus_temp
        if u is not None and self._unit_matches_leader(side, u) and p.leader_ops:
            bonus += int(p.leader_ops.get("aura_skill_power", 0))
            _sp_skp = p.leader_ops.get("sf_passive") or {}
            if _sp_skp.get("kind") == "sf_skill_power_bonus" and self._unit_matches_leader_sf(side, u):
                bonus += int(_sp_skp.get("v1", 4))
            _tp_skp = p.leader_ops.get("tribe_passive") or {}
            if _tp_skp.get("kind") == "tribe_skill_dmg_bonus":
                bonus += int(_tp_skp.get("v1", 3))
        cov_skp = p.active_covenant_ops()
        if cov_skp:
            bonus += int(cov_skp.get("rew_skill_power", 0))
        for au in p.board_units():
            if not au.is_silenced() and au.skill_conduit > 0:
                bonus += au.skill_conduit
        return int(bonus)

    def _effective_spell_power(self, side: int) -> int:
        p = self.players[side]
        sp = p.spell_power_temp
        if self._has_matching_tribe_ally(side) and p.leader_ops:
            sp += int(p.leader_ops.get("aura_spell_power", 0))
            _tp_spw = p.leader_ops.get("tribe_passive") or {}
            if False and _tp_spw.get("kind") == "aura_tribe_spell_power":
                sp += int(_tp_spw.get("v1", 4))
        cov = p.active_covenant_ops()
        if cov:
            sp += int(cov.get("rew_spell_power", 0))
            if int(cov.get("cov_spell_storm_chain_plus4", 0)) > 0 and p.spells_played_turn > 1:
                sp += (p.spells_played_turn - 1) * int(cov["cov_spell_storm_chain_plus4"])
        sp += self._world_cov_sum("both_spell_power")
        for u in p.board_units():
            if not u.is_silenced() and u.spell_power > 0:
                sp += u.spell_power
        return int(sp)

    # ------------------------------------------------------------------
    # Multi-Step Pending Choice Engine (TwoEnemies / TwoAllies / AllyToEmpty / Multi-Sacrifice)
    # ------------------------------------------------------------------
    def begin_pending_choice(
        self,
        side: int,
        kind: str,
        choice_space: str,
        valid_indices: List[int],
        remaining: int = 1,
        picked: Optional[List[int]] = None,
        payload: Optional[Dict[str, Any]] = None,
    ) -> None:
        """
        Enters multi-step target/card selection mode without expanding ACTION_DIM_V3 (123).
        - choice_space='board_slot' -> legal actions are 8 + slot (8..13)
        - choice_space='hand_idx'   -> legal actions are 1 + hand_idx (1..7)
        Supports any N-step pick (e.g., sacrifice 2 allies, discard 2 hand cards, swap 2 enemies).
        """
        clean_valids = sorted({int(i) for i in valid_indices if (0 <= int(i) < (BOARD_SLOTS if choice_space == "board_slot" else 7))})
        if not clean_valids or remaining <= 0:
            self.pending_choice = None
            return
        self.pending_choice = {
            "side": int(side),
            "kind": str(kind),
            "choice_space": str(choice_space),
            "valid_indices": clean_valids,
            "remaining": int(remaining),
            "picked": list(picked or []),
            "payload": dict(payload or {}),
        }

    def _sanitize_pending_valid_indices(self, pc: Dict[str, Any]) -> List[int]:
        """Filters valid_indices against live board/hand bounds so pending choice can NEVER deadlock."""
        side = int(pc.get("side", self.active))
        p = self.players[side]
        cspace = pc.get("choice_space", "board_slot")
        max_idx = BOARD_SLOTS if cspace == "board_slot" else len(p.hand)
        valids = [i for i in pc.get("valid_indices", []) if 0 <= i < max_idx]
        pc["valid_indices"] = valids
        return valids

    def _resolve_pending_choice(self, action: int) -> bool:
        """Consumes one step of `self.pending_choice` and executes once all picks are collected."""
        pc = self.pending_choice
        if pc is None:
            return self.done
        cspace = pc.get("choice_space", "board_slot")
        valids = self._sanitize_pending_valid_indices(pc)
        if not valids:
            self.pending_choice = None
            return self.done

        chosen = (action - 8) if cspace == "board_slot" else (action - 1)
        if chosen not in valids:
            chosen = valids[0]

        pc["picked"].append(chosen)
        pc["remaining"] = max(0, int(pc.get("remaining", 1)) - 1)
        pc["valid_indices"] = [i for i in valids if i != chosen]

        if pc["remaining"] > 0 and pc["valid_indices"]:
            return self.done

        # All required picks collected -> clear state first, then execute
        self.pending_choice = None
        self._execute_pending_choice(pc)
        return self.done

    def _execute_pending_choice(self, pc: Dict[str, Any]) -> None:
        """Dispatches completed multi-step selection to its exact game mechanic."""
        side = int(pc["side"])
        kind = str(pc["kind"])
        picked: List[int] = list(pc["picked"])
        payload: Dict[str, Any] = pc.get("payload") or {}
        p = self.players[side]
        opp = self.players[1 - side]

        if kind == "reposition_ally" and len(picked) >= 2:
            src_slot, dst_slot = picked[0], picked[1]
            ally = p.board[src_slot] if 0 <= src_slot < BOARD_SLOTS else None
            if ally is not None and 0 <= dst_slot < BOARD_SLOTS and p.board[dst_slot] is None and ally.rooted <= 0:
                p.board[src_slot] = None
                ally.slot = dst_slot
                p.board[dst_slot] = ally
                p.telemetry.mf_lane_moves += 1
            return

        if kind == "push_swap_enemies" and len(picked) >= 2:
            s1, s2 = picked[0], picked[1]
            e1 = opp.board[s1] if 0 <= s1 < BOARD_SLOTS else None
            e2 = opp.board[s2] if 0 <= s2 < BOARD_SLOTS else None
            if e1 is not None and e2 is not None and e1 is not e2:
                v1 = max(1, int(payload.get("v1", 2)))
                opp.board[s1], opp.board[s2] = e2, e1
                e1.slot, e2.slot = s2, s1
                e1.weakened += v1
                e2.weakened += v1
                p.telemetry.disruptions_applied += 1
            return

        if kind == "sac_multi_allies":
            # Sacrifice all picked allied board slots (e.g., 2 allies), then run optional reward payload
            sacrificed = 0
            for sl in sorted(set(picked), reverse=True):
                if 0 <= sl < BOARD_SLOTS and p.board[sl] is not None:
                    u_sac = p.board[sl]
                    self._destroy_unit(side, u_sac, killer_side=side, cause="sacrifice")
                    sacrificed += 1
            if sacrificed > 0:
                if int(payload.get("draw", 0)) > 0:
                    for _ in range(int(payload["draw"])):
                        self._draw_card(side)
                if int(payload.get("dmg_leader", 0)) > 0:
                    self._damage_commander(1 - side, int(payload["dmg_leader"]), source_side=side)
                if int(payload.get("heal_leader", 0)) > 0:
                    self._heal_commander(side, int(payload["heal_leader"]))
                if int(payload.get("temp_mana", 0)) > 0:
                    p.temp_mana += int(payload["temp_mana"])
            return

        if kind == "sac_multi_hand":
            # Discard/sacrifice all picked hand cards (sorted descending so indices never shift!)
            discarded = 0
            for h_idx in sorted(set(picked), reverse=True):
                if 0 <= h_idx < len(p.hand):
                    hc = p.hand.pop(h_idx)
                    p.graveyard.append(hc.card_id)
                    discarded += 1
            if discarded > 0:
                if int(payload.get("draw", 0)) > 0:
                    for _ in range(int(payload["draw"])):
                        self._draw_card(side)
                if int(payload.get("aether", 0)) > 0:
                    p.max_mana = min(p.mana_cap(), p.max_mana + int(payload["aether"]))
                if int(payload.get("temp_mana", 0)) > 0:
                    p.temp_mana += int(payload["temp_mana"])
                if int(payload.get("dmg_leader", 0)) > 0:
                    self._damage_commander(1 - side, int(payload["dmg_leader"]), source_side=side)
            return

        if kind == "two_enemies_dmg":
            dmg = max(1, int(payload.get("dmg", 10)))
            fx = str(payload.get("fx", "") or "")
            for sl in sorted(set(picked)):
                if 0 <= sl < BOARD_SLOTS and opp.board[sl] is not None:
                    eu = opp.board[sl]
                    self._damage_unit(1 - side, eu, dmg, source_side=side, cause="skill")
                    if fx == "weaken" and eu.deff > 0:
                        eu.weakened += max(1, int(payload.get("fx_v", 3)))
                    elif fx == "freeze" and eu.deff > 0:
                        eu.frozen = max(eu.frozen, 1)
            return

    # ------------------------------------------------------------------
    # Legal Action Mask & Stepping
    # ------------------------------------------------------------------
    def get_legal_mask(self, side: Optional[int] = None) -> np.ndarray:
        mask = np.zeros(ACTION_DIM, dtype=np.bool_)
        if self.done:
            mask[0] = True
            return mask

        s = self.active if side is None else side
        # Multi-step Pending Choice Mode (2+ targets, multi-sacrifice, AllyToEmptySlot):
        if self.pending_choice is not None and self.pending_choice.get("side") == s:
            valids = self._sanitize_pending_valid_indices(self.pending_choice)
            if valids:
                cspace = self.pending_choice.get("choice_space", "board_slot")
                for idx_v in valids:
                    act_id = (8 + idx_v) if cspace == "board_slot" else (1 + idx_v)
                    if 0 <= act_id < ACTION_DIM:
                        mask[act_id] = True
                if mask.any():
                    return mask
            # Fallback if no valid indices remain: clear pending choice cleanly (zero deadlock)
            self.pending_choice = None

        p = self.players[s]
        opp = self.players[1 - s]
        mask[0] = True  # End Main Phase is always legal

        if self.actions_this_turn >= 24:
            # Safety loop guard: finish main phase
            return mask

        # Covenant skip-every-3rd-turn restriction
        cov = p.active_covenant_ops()
        if cov and cov.get("skip_every_3rd") and self.turn % 3 == 0:
            return mask

        avail_mana = p.mana + p.temp_mana

        # 1..7: Sacrifice hand card h for +1 permanent Aether & +1 Mana (1x/turn, UNBOUNDED Aether — never locks at 6/7/10!)
        if not p.sacrificed_this_turn and p.no_draw_turns <= 0 and p.no_sac_turns <= 0 and p.max_mana < p.mana_cap() and not (cov and cov.get("ban_self_sacrifice")):
            for h in range(len(p.hand)):
                mask[1 + h] = True

        # 8..49: Play hand card h at slot slot_idx
        b_cnt = p.board_count()
        b_lim = p.board_limit()
        ban_spells = bool(cov and cov.get("ban_self_spells", False))
        max_plays = int(cov.get("max_plays_turn", 99)) if cov else 99
        max_summons = int(cov.get("max_summons_turn", 99)) if cov else 99
        ban_mon_ge = int(cov.get("ban_hand_monster_ge", 99)) if cov else 99
        ban_mon_le = int(cov.get("ban_summon_tier_le", 0)) if cov else 0
        bm_hp_cost = int(cov.get("cov_blood_mana_hp_per_mana", 0)) if cov else 0

        if p.cards_played_turn < max_plays:
            for h, hc in enumerate(p.hand):
                c = self.db.get(hc.card_id)
                cost = self._effective_card_cost(s, hc)
                if cost > avail_mana:
                    if not (bm_hp_cost > 0 and (cost - avail_mana) * bm_hp_cost < p.hp):
                        continue
                base = 8 + h * BOARD_SLOTS
                if c.type == "monster":
                    if p.summons_turn >= max_summons or c.mana >= ban_mon_ge or (ban_mon_le > 0 and c.tier <= ban_mon_le):
                        continue
                    if cov and int(cov.get("ban_orig_monster_ge", 0)) > 0 and not hc.is_copied and c.tier >= int(cov["ban_orig_monster_ge"]):
                        continue
                    if cov and int(cov.get("ban_summon_tier_ge4", 0)) > 0 and c.tier >= int(cov["ban_summon_tier_ge4"]):
                        continue
                    if cov and cov.get("ban_all_hand_summons_forever"):
                        continue
                    if cov and cov.get("max_1_summon_on_spell_turn") and p.spells_played_turn > 0 and p.summons_turn >= 1:
                        continue
                    if cov and int(cov.get("ban_summon_from_hand_if_board_ge3", 0)) > 0 and b_cnt >= int(cov["ban_summon_from_hand_if_board_ge3"]):
                        continue
                    if cov and cov.get("ban_self_barriers") and c.is_barrier:
                        continue
                    if b_cnt < b_lim:
                        for slot in self._allowed_summon_slots(s):
                            mask[base + slot] = True
                elif c.type == "environment":
                    if not (cov and cov.get("ban_self_environments")):
                        mask[base] = True
                elif c.type == "leader":
                    if not p.leader_exorcised and (not p.leader_active or p.leader_card_id != hc.card_id):
                        mask[base] = True
                elif c.type == "covenant":
                    # Covenant Ascension Law: play freely when Altar is empty, or upgrade ONLY to a strictly higher Tier (newTier > activeTier)
                    _active_cov_tier = int(self.db.get(p.covenant_card_id).tier) if (p.covenant_active and p.covenant_card_id > 0) else 0
                    if not p.covenant_destroyed and (not p.covenant_active or int(c.tier) > _active_cov_tier):
                        cops = c.covenant_ops or {}
                        if cops.get("self_hp_init_loss", 0) <= 0 or p.hp > int(cops["self_hp_init_loss"]):
                            req_s3 = int(cops.get("require_sac_3_allies_on_play", 0))
                            if req_s3 <= 0 or b_cnt >= req_s3:
                                mask[base] = True
                elif c.type == "spell":
                    if ban_spells:
                        continue
                    if cov and cov.get("ban_orig_spells") and not hc.is_copied:
                        continue
                    if cov and int(cov.get("ban_spell_ge_3", 0)) > 0 and c.mana >= int(cov["ban_spell_ge_3"]):
                        continue
                    sop = c.spell_ops or {}
                    sk = sop.get("kind", "dmg_single")
                    if cov and cov.get("ban_face_spell") and sk == "dmg_leader":
                        continue
                    s_side = get_spell_target_side(sop)
                    cost_cap = int(sop.get("cap", 99) or 99)
                    if sk in ("doppelganger_spell", "spawn_tokens", "revive_board"):
                        if b_cnt >= b_lim:
                            continue
                        if sk == "revive_board":
                            if cov and cov.get("ban_self_revive"):
                                continue
                            has_rev = self._has_eligible_grave_card(p.graveyard, cost_cap, allow_spells=False)
                            if not has_rev and sop.get("from_enemy"):
                                has_rev = self._has_eligible_grave_card(opp.graveyard, cost_cap, allow_spells=False)
                            if not has_rev:
                                continue
                        elif sk == "doppelganger_spell":
                            if not any(
                                not eu.stealth and not eu.is_spy and eu.mana <= cost_cap
                                for eu in opp.board_units()
                            ):
                                continue
                        mask[base] = True
                    elif sk == "grave_to_hand":
                        if not self._has_eligible_grave_card(p.graveyard, cost_cap, allow_spells=True):
                            continue
                        mask[base] = True
                    elif sk == "clone_board":
                        if b_cnt >= b_lim:
                            continue
                        if s_side == "enemy":
                            for slot in range(BOARD_SLOTS):
                                u = opp.board[slot]
                                if u is not None and not u.stealth and not u.is_spy and u.mana <= cost_cap:
                                    mask[base + slot] = True
                        else:
                            for slot in range(BOARD_SLOTS):
                                u = p.board[slot]
                                if u is not None and not u.is_spy and u.mana <= cost_cap:
                                    mask[base + slot] = True
                    elif s_side == "enemy":
                        any_t = False
                        _ign_si = bool(cov and int(cov.get("opp_spell_vuln_pct", 0)) > 0)
                        for slot in range(BOARD_SLOTS):
                            u = opp.board[slot]
                            if u is not None and not u.stealth and not u.is_spy and (_ign_si or not u.spell_immune):
                                if cost_cap < 99 and u.mana > cost_cap:
                                    continue
                                if sk == "mind_control" and b_cnt >= b_lim:
                                    continue
                                mask[base + slot] = True
                                any_t = True
                        if not any_t and sk in ("dmg_single", "cleave_enemy", "def_slam"):
                            if opp.board_count() > 0 or sk == "def_slam":
                                if sk != "def_slam" or p.board_count() > 0:
                                    mask[base] = True
                    elif s_side == "ally":
                        for slot in range(BOARD_SLOTS):
                            u = p.board[slot]
                            if u is not None and not u.is_spy:
                                if sk in ("stat_flip", "swap_atk_enemy") and (u.is_barrier or u.atk_locked):
                                    continue
                                if sk == "recall_spell" and cost_cap < 99 and u.mana > cost_cap:
                                    continue
                                if sk == "swap_atk_enemy" and not any(
                                    not eu.is_barrier and not eu.is_spy and not eu.atk_locked and not eu.spell_immune and not eu.stealth
                                    for eu in opp.board_units()
                                ):
                                    continue
                                mask[base + slot] = True
                    elif s_side == "empty_enemy":
                        empties = opp.empty_slots()
                        if empties:
                            for slot in empties:
                                mask[base + slot] = True
                        elif opp.board_count() > 0:
                            mask[base] = True
                    else:
                        mask[base] = True

        # 50..61: Active skills (slot 0..5, skill 0..1)
        ban_skill_gt1 = bool(cov and cov.get("ban_skill_gt1"))
        ban_all_skills = bool(cov and cov.get("ban_self_active_skills"))
        if cov and int(cov.get("max_1_skill_per_turn", 0)) > 0 and p.leader_all_skills_turn >= int(cov["max_1_skill_per_turn"]):
            ban_all_skills = True
        for slot in range(0 if ban_all_skills else BOARD_SLOTS):
            u = p.board[slot]
            if u is None or (u.is_barrier and not u.has_hidden_stance) or u.is_spy or u.is_silenced() or u.frozen > 0 or u.sleep_turns > 0:
                continue
            max_per_skill = 2 if (u.double_skill_1t or (cov and (cov.get("rew_double_skill") or cov.get("cov_all_skills_usable_twice_turn")))) else 1
            for k, op in enumerate(u.actives[:2]):
                ak = op.get("kind", "")
                if ak in ("arm_stance_a", "arm_stance_b"):
                    # V4.2 Same-Turn Lock: arming either A or B immediately locks BOTH buttons for this turn!
                    # On every new turn, BOTH A and B unlock so the player can switch or bluff-refresh freely.
                    if u.skills_used_this_turn >= 1:
                        continue
                    sc = 0 if (not u.hidden_stance_armed_once and int(op.get("cost", 0)) == 0) else max(1, int(op.get("cost", 1)))
                else:
                    if u.skill_locked_turns > 0 or u.berserk_turns > 0 or u.skill_uses_this_turn[k] >= max_per_skill:
                        continue
                    if cov and cov.get("self_summon_skill_delay") and u.summoned_turn == self.turn:
                        continue
                    # V4.4 Smart No-Waste Guard: block pure 0-effect heals/self-buffs at cap
                    if ak == "heal_leader" and (p.hp >= p.max_hp or p.anti_heal_turns > 0) and not op.get("draw") and not op.get("v2"):
                        continue
                    if ak in ("heal_self", "self_heal") and (u.deff >= u.max_def or u.anti_heal_turns > 0) and not op.get("cleanse"):
                        continue
                    if ak in ("buff_self", "self_buff"):
                        _want_a = int(op.get("atk", 0) or 0) > 0
                        _want_d = int(op.get("deff", 0) or 0) > 0
                        _a_full = (not _want_a) or u.is_barrier or u.atk_locked or (u.perm_atk_buff >= u.base_atk)
                        _d_full = (not _want_d) or (u.perm_def_buff >= u.base_def)
                        if (_want_a or _want_d) and _a_full and _d_full and not op.get("ev") and not op.get("cleanse"):
                            continue
                    if ak == "buff_ally" and not op.get("ev") and not op.get("cleanse") and not op.get("draw"):
                        _want_a = int(op.get("atk", 0) or 0) > 0
                        _want_d = int(op.get("deff", 0) or 0) > 0
                        if _want_a or _want_d:
                            _any_can_grow = any(
                                (_want_a and not au.is_barrier and not au.atk_locked and au.perm_atk_buff < au.base_atk)
                                or (_want_d and au.perm_def_buff < au.base_def)
                                for au in p.board_units()
                            )
                            if not _any_can_grow:
                                continue
                    if ak == "aoe_ally" and not op.get("ev") and not op.get("cleanse") and not op.get("draw"):
                        _want_a = int(op.get("atk", 0) or 0) > 0
                        _want_d = int(op.get("deff", 0) or 0) > 0
                        _want_h = int(op.get("v1", 0) or 0) > 0 and not (_want_a or _want_d)
                        if _want_a or _want_d:
                            if not any((_want_a and not au.is_barrier and not au.atk_locked and au.perm_atk_buff < au.base_atk) or (_want_d and au.perm_def_buff < au.base_def) for au in p.board_units()):
                                continue
                        elif _want_h:
                            if not any(au.deff < au.max_def and au.anti_heal_turns <= 0 for au in p.board_units()):
                                continue
                    if ak == "cleanse_ally":
                        if not any((au.burn > 0 or au.poison > 0 or au.bleed > 0 or au.contagion_turns > 0 or au.frozen > 0 or au.silenced > 0 or au.rooted > 0 or au.weakened > 0 or au.sleep_turns > 0 or au.anti_heal_turns > 0 or au.blind_turns > 0 or au.disarm_turns > 0 or au.skill_locked_turns > 0) for au in p.board_units()):
                            continue
                    if ak in ("pure_draw", "draw_cards") and len(p.hand) >= p.hand_limit():
                        continue
                    if ak == "perm_mana" and p.max_mana >= p.mana_cap():
                        continue
                    if ak == "grant_double_strike":
                        if not any((not au.is_barrier and not au.is_spy and not au.double_strike and not au.double_strike_temp) for au in p.board_units()):
                            continue
                    sc = self._effective_skill_cost(s, u, op)
                if ban_skill_gt1 and sc > 1:
                    continue
                if sc <= avail_mana:
                    if ak == "devour_3":
                        if not self._find_devour_target(s, u, max_cost=int(op.get("max_cost", 3) or 3)):
                            continue
                    elif ak == "absorb_ally_atk":
                        if u.atk_locked or not any(
                            au is not u and not au.is_barrier and not au.is_spy and self._effective_atk(s, au) > 0
                            for au in p.board_units()
                        ):
                            continue
                    elif ak == "def_to_atk":
                        v_req = max(1, int(op.get("v1", 4)))
                        if u.atk_locked or u.deff <= v_req + 1 or u.perm_atk_buff >= 10:
                            continue
                    elif ak == "flip_enemy_stats":
                        if not any(
                            not eu.is_barrier and not eu.is_spy and not eu.atk_locked and not eu.spell_immune and not eu.is_ability_immune() and not eu.stealth
                            for eu in opp.board_units()
                        ):
                            continue
                    elif ak == "sac_ally_draw2":
                        ban_xd_sk = bool(cov and cov.get("ban_self_extra_draw"))
                        if (
                            ban_xd_sk
                            or p.no_draw_turns > 0
                            or len(p.hand) >= p.hand_limit()
                            or not any(au is not u for au in p.board_units())
                        ):
                            continue
                    elif ak == "sac_ally_aether":
                        if p.max_mana >= p.mana_cap() or not any(au is not u for au in p.board_units()):
                            continue
                    elif ak == "mirror_enemy_exact":
                        if not any(
                            not eu.is_barrier and not eu.is_spy and not eu.is_ability_immune() and not eu.stealth
                            for eu in opp.board_units()
                        ):
                            continue
                    elif ak == "discard_hand_mana":
                        if not p.hand:
                            continue
                    elif ak == "discard_hand_2aether":
                        if not p.hand or p.max_mana >= p.mana_cap():
                            continue
                    elif ak == "dmg_face_aether":
                        if p.max_mana <= 0:
                            continue
                    elif ak == "relocate_self":
                        if u.rooted > 0 or not p.empty_slots():
                            continue
                    elif ak == "reposition_ally":
                        if not p.empty_slots() or not any(
                            au is not u and au.rooted <= 0
                            for au in p.board_units()
                        ):
                            continue
                    elif ak == "ally_atk_to_def":
                        if not any(
                            au is not u and not au.is_barrier and not au.is_spy and not au.atk_locked and au.atk > 0
                            for au in p.board_units()
                        ):
                            continue
                    elif ak == "betray_commander":
                        if not any(
                            not eu.is_barrier and not eu.is_spy and not eu.spell_immune and not eu.is_ability_immune() and not eu.stealth and self._effective_atk(1 - s, eu) > 0
                            for eu in opp.board_units()
                        ):
                            continue
                    elif ak == "recall_enemy":
                        rc_cap = int(op.get("cap", 99) or 99)
                        if not any(not eu.stealth and not eu.is_spy and not eu.is_ability_immune() and eu.mana <= rc_cap for eu in opp.board_units()):
                            continue
                    elif ak in ("spawn_token", "warrior_call"):
                        if p.board_count() >= p.board_limit():
                            continue
                    elif ak == "revive_board":
                        if (
                            (cov and cov.get("ban_self_revive"))
                            or p.board_count() >= p.board_limit()
                            or not self._has_eligible_grave_card(p.graveyard, int(op.get("cap", 99) or 99), allow_spells=False)
                        ):
                            continue
                    elif ak in ("cleave_enemy", "pull_hook"):
                        if not any(not eu.stealth and not eu.is_spy and not eu.is_ability_immune() for eu in opp.board_units()):
                            continue
                    elif ak in ("aoe_enemy", "silence_all_enemies_1t"):
                        if opp.board_count() <= 0:
                            continue
                    elif ak == "mind_control_temp":
                        mc_cap = int(op.get("cap", 99) or 99)
                        if (
                            p.board_count() >= p.board_limit()
                            or not any(
                                not eu.stealth and not eu.is_spy and not eu.is_ability_immune() and eu.mana <= mc_cap
                                for eu in opp.board_units()
                            )
                        ):
                            continue
                    elif ak == "grave_to_hand":
                        if (
                            len(p.hand) >= p.hand_limit()
                            or not self._has_eligible_grave_card(p.graveyard, int(op.get("cap", 99) or 99), allow_spells=True)
                        ):
                            continue
                    elif ak == "copy_enemy_hand":
                        if not opp.hand or len(p.hand) >= p.hand_limit():
                            continue
                    elif ak == "copy_ally_to_hand":
                        if len(p.hand) >= p.hand_limit() or not any(not au.is_spy and au.card_id > 0 for au in p.board_units()):
                            continue
                    elif ak == "copy_enemy_to_hand":
                        if len(p.hand) >= p.hand_limit() or not any(not eu.stealth and not eu.is_spy and not eu.is_ability_immune() and eu.card_id > 0 for eu in opp.board_units()):
                            continue
                    elif ak == "heal_leader":
                        if p.hp >= p.max_hp and int(op.get("v2", 0)) <= 0 and not (u.is_evolving and u.evo_stage < 3):
                            continue
                    # V2.6 new 30 Active preconditions
                    elif ak in ("execute_wounded", "def_crush_strike", "siphon_stat_strike", "pierce_column_shot", "strip_passives_1t", "curse_vulnerable", "steal_buffs_enemy", "poison_spread", "freeze_lane_lock", "mirror_aether_strike"):
                        if not any(not eu.stealth and not eu.is_spy and not eu.is_ability_immune() for eu in opp.board_units()):
                            continue
                    elif ak == "swap_atk_with_enemy":
                        if u.atk_locked or not any(not eu.is_barrier and not eu.is_spy and not eu.atk_locked and not eu.is_ability_immune() and not eu.stealth for eu in opp.board_units()):
                            continue
                    elif ak == "polymorph_weak_1t":
                        pm_cap = int(op.get("cap", 6) or 6)
                        if not any(not eu.is_barrier and not eu.is_spy and not eu.is_ability_immune() and not eu.stealth and eu.mana <= pm_cap for eu in opp.board_units()):
                            continue
                    elif ak == "swap_ally_lanes":
                        if u.rooted > 0 or not any(au is not u and au.rooted <= 0 for au in p.board_units()):
                            continue
                    elif ak == "guard_link_ally":
                        if not any(au is not u and not au.is_spy for au in p.board_units()):
                            continue
                    elif ak == "push_swap_enemies":
                        if sum(1 for eu in opp.board_units() if not eu.is_spy) < 2:
                            continue
                    elif ak == "tax_enemy_hand":
                        if not opp.hand:
                            continue
                    elif ak == "corpse_explosion":
                        if len(p.graveyard) < 1:
                            continue
                    elif ak == "blood_pact_strike":
                        if p.hp <= int(op.get("v1", 10)):
                            continue
                    elif ak == "recycle_hand_draw":
                        ban_xd_r = bool(cov and cov.get("ban_self_extra_draw"))
                        if ban_xd_r or p.no_draw_turns > 0 or not p.hand:
                            continue
                    elif ak == "grave_empower_self":
                        if len(p.graveyard) < 2:
                            continue
                    elif ak in ("molt_venom_strike", "wounded_hunter_leap", "steal_atk_to_def"):
                        if not any(not eu.stealth and not eu.is_spy and not eu.is_ability_immune() for eu in opp.board_units()):
                            continue
                    elif ak == "phantom_boss_clone":
                        if p.board_count() >= p.board_limit() or not any(not eu.stealth and not eu.is_spy for eu in opp.board_units()):
                            continue
                    elif ak == "suicide_phoenix_revive":
                        if (cov and cov.get("ban_self_revive")) or p.board_count() >= p.board_limit() or not self._has_eligible_grave_card(p.graveyard, int(op.get("cap", 6) or 6), allow_spells=False):
                            continue
                    elif ak.startswith("evo_"):
                        if not _evo.evo_can_use_active(self, s, u, op):
                            continue
                    mask[50 + slot * 2 + k] = True

        # 62: Aether Well Draw — Spend 2 Mana to draw +1 extra card (1x/turn, flat 2 Mana, every turn, hand < limit)
        ban_xd = bool(cov and cov.get("ban_self_extra_draw"))
        if (
            not p.aether_drawn_this_turn
            and avail_mana >= AETHER_DRAW_COST
            and len(p.hand) < p.hand_limit()
            and p.no_draw_turns <= 0
            and not ban_xd
        ):
            mask[AETHER_DRAW_ACTION] = True

        return mask

    def _valid_active_target_slots(self, side: int, caster_slot: int, op: Dict[str, Any]) -> List[int]:
        """Returns exact legal target slots (0..5) for an Active Skill in V3 123-action space."""
        p = self.players[side]
        opp = self.players[1 - side]
        u = p.board[caster_slot]
        if u is None:
            return []
        ak = str(op.get("kind", "dmg_single") or "dmg_single")
        t_side = get_active_target_side(ak)
        if t_side == "none":
            return [0]

        if t_side == "enemy":
            slots: List[int] = []
            if ak == "devour_3":
                max_c = int(op.get("max_cost", 3) or 3)
                for ts in range(BOARD_SLOTS):
                    eu = opp.board[ts]
                    if eu is not None and not eu.stealth and not eu.is_spy and not eu.is_ability_immune() and eu.mana <= max_c:
                        slots.append(ts)
            elif ak == "flip_enemy_stats":
                for ts in range(BOARD_SLOTS):
                    eu = opp.board[ts]
                    if eu is not None and not eu.is_barrier and not eu.is_spy and not eu.atk_locked and not eu.spell_immune and not eu.is_ability_immune() and not eu.stealth:
                        slots.append(ts)
            elif ak == "mirror_enemy_exact":
                for ts in range(BOARD_SLOTS):
                    eu = opp.board[ts]
                    if eu is not None and not eu.is_barrier and not eu.is_spy and not eu.is_ability_immune() and not eu.stealth:
                        slots.append(ts)
            elif ak == "betray_commander":
                for ts in range(BOARD_SLOTS):
                    eu = opp.board[ts]
                    if eu is not None and not eu.is_barrier and not eu.is_spy and not eu.spell_immune and not eu.is_ability_immune() and not eu.stealth and self._effective_atk(1 - side, eu) > 0:
                        slots.append(ts)
            elif ak == "swap_atk_with_enemy":
                for ts in range(BOARD_SLOTS):
                    eu = opp.board[ts]
                    if eu is not None and not eu.is_barrier and not eu.is_spy and not eu.atk_locked and not eu.is_ability_immune() and not eu.stealth:
                        slots.append(ts)
            elif ak == "polymorph_weak_1t":
                cap_v = int(op.get("cap", 6) or 6)
                for ts in range(BOARD_SLOTS):
                    eu = opp.board[ts]
                    if eu is not None and not eu.is_barrier and not eu.is_spy and not eu.is_ability_immune() and not eu.stealth and eu.mana <= cap_v:
                        slots.append(ts)
            elif ak in ("mind_control_temp", "recall_enemy"):
                cap_v = int(op.get("cap", 99) or 99)
                for ts in range(BOARD_SLOTS):
                    eu = opp.board[ts]
                    if eu is not None and not eu.stealth and not eu.is_spy and not eu.is_ability_immune() and eu.mana <= cap_v:
                        slots.append(ts)
            elif ak in (
                "cleave_enemy", "pull_hook", "shifting_curse",
                "execute_wounded", "def_crush_strike", "siphon_stat_strike",
                "pierce_column_shot", "strip_passives_1t", "curse_vulnerable",
                "steal_buffs_enemy", "poison_spread", "freeze_lane_lock", "mirror_aether_strike",
                "molt_venom_strike", "wounded_hunter_leap", "steal_atk_to_def",
            ):
                for ts in range(BOARD_SLOTS):
                    eu = opp.board[ts]
                    if eu is not None and not eu.stealth and not eu.is_spy and not eu.is_ability_immune():
                        slots.append(ts)
            elif ak == "copy_enemy_to_hand":
                for ts in range(BOARD_SLOTS):
                    eu = opp.board[ts]
                    if eu is not None and not eu.stealth and not eu.is_spy and not eu.is_ability_immune() and eu.card_id > 0:
                        slots.append(ts)
            elif ak == "evo_swap_enemy_stats":
                for ts in range(BOARD_SLOTS):
                    eu = opp.board[ts]
                    if eu is not None and not eu.is_barrier and not eu.is_spy and not eu.atk_locked and not eu.is_ability_immune() and not eu.stealth:
                        slots.append(ts)
            elif ak == "evo_bounce_enemy_tax_1t":
                for ts in range(BOARD_SLOTS):
                    eu = opp.board[ts]
                    if eu is not None and not eu.stealth and not eu.is_spy and not eu.is_ability_immune() and eu.rooted <= 0:
                        slots.append(ts)
            elif ak.startswith("evo_"):
                for ts in range(BOARD_SLOTS):
                    eu = opp.board[ts]
                    if eu is not None and not eu.stealth and not eu.is_spy and not eu.is_ability_immune():
                        slots.append(ts)
            else:
                # dmg_single: target any visible non-ability-immune enemy unit, OR t=0 fallback to strike enemy commander face
                for ts in range(BOARD_SLOTS):
                    eu = opp.board[ts]
                    if eu is not None and not eu.stealth and not eu.is_spy and not eu.is_ability_immune():
                        slots.append(ts)
                if not slots:
                    slots = [0]
            return slots

        # t_side == "ally"
        slots = []
        if ak in ("reposition_ally", "swap_ally_lanes"):
            for ts in range(BOARD_SLOTS):
                au = p.board[ts]
                if au is not None and au is not u and au.rooted <= 0:
                    slots.append(ts)
        elif ak in ("sac_ally_aether", "sac_ally_draw2", "recall_ally", "guard_link_ally"):
            for ts in range(BOARD_SLOTS):
                au = p.board[ts]
                if au is not None and au is not u and not au.is_spy:
                    slots.append(ts)
        elif ak == "ally_atk_to_def":
            for ts in range(BOARD_SLOTS):
                au = p.board[ts]
                if au is not None and au is not u and not au.is_barrier and not au.is_spy and not au.atk_locked and au.atk > 0:
                    slots.append(ts)
        elif ak == "double_skill_1t":
            for ts in range(BOARD_SLOTS):
                au = p.board[ts]
                if au is not None and not au.is_barrier and not au.is_spy:
                    slots.append(ts)
            if not slots:
                slots = [caster_slot]
        elif ak == "grant_double_strike":
            for ts in range(BOARD_SLOTS):
                au = p.board[ts]
                if au is not None and not au.is_barrier and not au.is_spy:
                    slots.append(ts)
            if not slots:
                slots = [caster_slot]
        elif ak == "copy_ally_to_hand":
            for ts in range(BOARD_SLOTS):
                au = p.board[ts]
                if au is not None and not au.is_spy and au.card_id > 0:
                    slots.append(ts)
        elif ak == "evo_swap_ally_pos_buff":
            for ts in range(BOARD_SLOTS):
                au = p.board[ts]
                if au is not None and au is not u and not au.is_spy and au.rooted <= 0:
                    slots.append(ts)
        elif ak == "evo_protect_ally_1t":
            for ts in range(BOARD_SLOTS):
                au = p.board[ts]
                if au is not None and au is not u and not au.is_spy:
                    slots.append(ts)
        elif ak == "evo_trigger_tribe_lb_multi":
            for ts in range(BOARD_SLOTS):
                au = p.board[ts]
                if au is not None and au is not u and not au.is_spy and au.tribe == u.tribe and not au.is_silenced():
                    if any(str(pa.get("kind", "")).startswith(("lb_", "evo_lb_")) for pa in au.passives):
                        slots.append(ts)
        else:
            # buff_ally: any occupied ally slot (including self)
            for ts in range(BOARD_SLOTS):
                au = p.board[ts]
                if au is not None and not au.is_spy:
                    slots.append(ts)
        return slots

    def get_legal_mask_v3(self, side: Optional[int] = None) -> np.ndarray:
        """
        Returns V3 123-action boolean legal mask:
          0      : EndTurn
          1..7   : Sacrifice hand card h
          8..49  : Play hand card h at target/board slot s
          50..121: Active skill (caster slot s, skill k, explicit target slot t)
          122    : Aether Well Draw
        """
        s = self.active if side is None else side
        v2_mask = self.get_legal_mask(s)
        mask = np.zeros(ACTION_DIM_V3, dtype=bool)
        if self.pending_choice is not None and self.pending_choice.get("side") == s:
            # Pending choice uses actions 1..7 (hand_idx) or 8..13 (board_slot) directly in V3 mask
            mask[:50] = v2_mask[:50]
            return mask
        mask[:50] = v2_mask[:50]
        mask[AETHER_DRAW_ACTION_V3] = v2_mask[AETHER_DRAW_ACTION]

        p = self.players[s]
        for slot in range(BOARD_SLOTS):
            u = p.board[slot]
            if u is None:
                continue
            for k in range(min(2, len(u.actives))):
                if not v2_mask[50 + slot * 2 + k]:
                    continue
                op = u.actives[k]
                valid_targets = self._valid_active_target_slots(s, slot, op)
                base_idx = 50 + (slot * 2 + k) * BOARD_SLOTS
                for ts in valid_targets:
                    mask[base_idx + ts] = True

        return mask

    def step_v3(self, action: int) -> bool:
        """Executes one V3 123-space action for `self.active`. Returns True if match ended."""
        if self.done:
            return True
        if self.pending_choice is not None:
            return self._resolve_pending_choice(int(action))
        action = int(action)
        if 0 <= action <= 49:
            return self.step(action)
        if action == AETHER_DRAW_ACTION_V3:
            return self.step(AETHER_DRAW_ACTION)
        if 50 <= action < AETHER_DRAW_ACTION_V3:
            s = self.active
            self.actions_this_turn += 1
            rel = action - 50
            sk_flat = rel // BOARD_SLOTS
            target_slot = rel % BOARD_SLOTS
            slot = sk_flat // 2
            k = sk_flat % 2
            self._use_active_skill(s, slot, k, target_slot=target_slot)
            return self.done
        return self.done

    def step(self, action: int) -> bool:
        """Executes one action for `self.active`. Returns True if match ended."""
        if self.done:
            return True
        if self.pending_choice is not None:
            return self._resolve_pending_choice(int(action))

        s = self.active
        p = self.players[s]
        action = int(action)
        self.actions_this_turn += 1

        if action == 0:
            # Pillar #9 + Contextual Unplayed Hand Telemetry
            if p.mana + p.temp_mana > 0 or p.hand:
                _em = self.get_legal_mask(s)
                if _em[8:ACTION_DIM].any():
                    p.telemetry.si_restraint_passes += 1
                avail_mana = p.mana + p.temp_mana
                for h, hc in enumerate(p.hand):
                    cid = int(hc.card_id)
                    ctx = p.telemetry.cards_unplayed_context.get(cid)
                    if ctx is None:
                        ctx = [0, 0, 0]
                        p.telemetry.cards_unplayed_context[cid] = ctx
                    if _em[8 + h * 6 : 8 + (h + 1) * 6].any():
                        p.telemetry.cards_opp_wasted[cid] = p.telemetry.cards_opp_wasted.get(cid, 0) + 1
                        ctx[0] += 1  # playable_skipped
                    else:
                        cdef = self.db.get(cid)
                        eff_cost = max(0, cdef.mana + hc.cost_mod)
                        if avail_mana < eff_cost:
                            ctx[1] += 1  # mana_locked
                        else:
                            ctx[2] += 1  # blocked_or_no_target (board full / covenant / no target)
                            if p.covenant_active and p.covenant_card_id > 0:
                                _cov_b = p.telemetry.cov_card_stats.get(int(p.covenant_card_id))
                                if _cov_b is None:
                                    _cov_b = [0, 0, 0, 0, 0]
                                    p.telemetry.cov_card_stats[int(p.covenant_card_id)] = _cov_b
                                _cov_b[3] += 1
            self._run_combat_and_end_turn(s)
            return self.done

        if 1 <= action <= 7:
            h = action - 1
            if h < len(p.hand) and not p.sacrificed_this_turn and p.no_draw_turns <= 0 and p.max_mana < p.mana_cap():
                _sm = self.get_legal_mask(s)
                was_playable = bool(_sm[8 + h * 6 : 8 + (h + 1) * 6].any())
                alt_opts = sum(
                    1 for hh in range(len(p.hand))
                    if hh != h and _sm[8 + hh * 6 : 8 + (hh + 1) * 6].any()
                )
                hc = p.hand.pop(h)
                cid = int(hc.card_id)
                cdef = self.db.get(cid)
                eff_cost = max(0, cdef.mana + hc.cost_mod)
                mana_locked = (p.mana + p.temp_mana) < eff_cost
                sctx = p.telemetry.cards_sac_context.get(cid)
                if sctx is None:
                    sctx = [0, 0, 0, 0, 0]
                    p.telemetry.cards_sac_context[cid] = sctx
                sctx[0] += 1
                if was_playable:
                    sctx[1] += 1
                if mana_locked:
                    sctx[2] += 1
                if self.turn <= 4:
                    sctx[3] += 1
                if alt_opts > 0:
                    sctx[4] += 1
                p.graveyard.append(hc.card_id)
                _cov_sac_fr = p.active_covenant_ops()
                if not (_cov_sac_fr and _cov_sac_fr.get("freeze_max_mana_ramp")):
                    p.max_mana += 1
                p.mana += 1
                p.sacrificed_this_turn = True
                p.telemetry.sacrifices_made += 1
                _sac_hp_c = self._world_cov_sum("both_sac_hp_cost")
                if _sac_hp_c > 0:
                    self._damage_commander(s, _sac_hp_c, source_side=-1)
                    if self.done:
                        return True
                if p.max_mana >= min(10, p.mana_cap()) and p.telemetry.re_reach_cap_turn == 0:
                    p.telemetry.re_reach_cap_turn = self.turn
                self._advance_board_evo(s, "aether_well_actions", 1)
                self._trigger_hidden_stances(1 - s, "aether_sac")
            return self.done

        if 8 <= action <= 49:
            rel = action - 8
            h = rel // BOARD_SLOTS
            slot = rel % BOARD_SLOTS
            if h < len(p.hand):
                self._play_hand_card(s, h, slot)
            return self.done

        if 50 <= action <= 61:
            rel = action - 50
            slot = rel // 2
            k = rel % 2
            self._use_active_skill(s, slot, k)
            return self.done

        if action == AETHER_DRAW_ACTION:
            cov = p.active_covenant_ops()
            ban_xd = bool(cov and cov.get("ban_self_extra_draw"))
            if (
                not p.aether_drawn_this_turn
                and (p.mana + p.temp_mana) >= AETHER_DRAW_COST
                and len(p.hand) < p.hand_limit()
                and p.no_draw_turns <= 0
                and not ban_xd
            ):
                self._spend_mana(s, AETHER_DRAW_COST)
                p.aether_drawn_this_turn = True
                p.telemetry.re_aether_draws += 1
                p.telemetry.re_mana_spent_other += AETHER_DRAW_COST
                p.telemetry.re_mana_defense += AETHER_DRAW_COST
                p.telemetry.si_total_decisions += 1
                self._draw_card(s, check_deckout=True)
                self._advance_board_evo(s, "aether_well_actions", 1)
                self._trigger_hidden_stances(1 - s, "aether_draw")
            return self.done

        return self.done

    # ------------------------------------------------------------------
    # Playing Cards
    # ------------------------------------------------------------------
    def _spend_mana(self, side: int, cost: int) -> None:
        p = self.players[side]
        c = max(0, int(cost))
        paid = c
        if c > 0:
            self._turn_mana_spent += c
            p.mana_spent_this_turn += c
        use_temp = min(p.temp_mana, c)
        p.temp_mana -= use_temp
        c -= use_temp
        if c > p.mana:
            deficit = c - p.mana
            p.mana = 0
            _cov_bm = p.active_covenant_ops()
            _bm_hp = int(_cov_bm.get("cov_blood_mana_hp_per_mana", 0)) if _cov_bm else 0
            if _bm_hp > 0:
                self._damage_commander(side, deficit * _bm_hp, source_side=-1)
        else:
            p.mana = max(0, p.mana - c)
        if paid > 0 and p.mana_spent_this_turn >= 10:
            for eu in list(p.board_units()):
                if eu.is_evolving and eu.evo_cond == "spend_10_mana_turn" and eu.evo_mana10_done_turn != self.turn:
                    eu.evo_mana10_done_turn = self.turn
                    self._advance_evo(side, eu, "spend_10_mana_turn", 1)

    def _play_hand_card(self, side: int, hand_idx: int, slot: int) -> None:
        p = self.players[side]
        hc = p.hand[hand_idx]
        card = self.db.get(hc.card_id)
        cost = self._effective_card_cost(side, hc)
        _cov_ph = p.active_covenant_ops()
        _bm_ph = int(_cov_ph.get("cov_blood_mana_hp_per_mana", 0)) if _cov_ph else 0
        if cost > p.mana + p.temp_mana:
            if not (_bm_ph > 0 and (cost - (p.mana + p.temp_mana)) * _bm_ph < p.hp):
                return

        p.hand.pop(hand_idx)
        self._spend_mana(side, cost)
        p.cards_played_turn += 1
        if not self.done and _cov_ph and int(_cov_ph.get("cov_play_cost_x2_face_dmg", 0)) > 0 and cost > 0:
            self._damage_commander(1 - side, cost * int(_cov_ph["cov_play_cost_x2_face_dmg"]), source_side=side)
        if not self.done and _cov_ph and hc.is_copied:
            if int(_cov_ph.get("self_hp_on_copied_play", 0)) > 0:
                self._damage_commander(side, int(_cov_ph["self_hp_on_copied_play"]), source_side=-1)
            if _cov_ph.get("cov_first_copied_echo_plus1") and p.cov_echo_turn != self.turn:
                p.cov_echo_turn = self.turn
                p.cov_echo_card_id = card.id
        # V4.5 Leader #33 (Mirage Mages): first copied/stolen card played each turn refunds 1 Mana + draws 1 card
        if hc.is_copied and p.leader_copied_play_turn != self.turn and self._leader_aura_on(side) and p.leader_ops and self._has_matching_tribe_ally(side):
            _tp_cp = p.leader_ops.get("tribe_passive") or {}
            if _tp_cp.get("kind") == "first_copied_play_refund_draw":
                p.leader_copied_play_turn = self.turn
                p.temp_mana += int(_tp_cp.get("v1", 1))
                _cov_cp = p.active_covenant_ops()
                if p.no_draw_turns <= 0 and not (_cov_cp and _cov_cp.get("ban_self_extra_draw")):
                    self._draw_card(side, check_deckout=False)
        # V4.3 Overplay Punish (العقاب المزدوج): >2 cards played -> take leader damage once
        if p.overplay_punish_dmg > 0 and p.cards_played_turn > 2:
            pun = p.overplay_punish_dmg
            p.overplay_punish_dmg = 0
            self._dmg_cause = "spell"
            self._damage_commander(side, pun, source_side=1 - side)
        p.telemetry.cards_played_ids.append(card.id)
        # V4.5 Pillar #3: Win-More vs Comeback HP-diff state on play
        _hp_diff = int(p.hp) - int(self.players[1 - side].hp)
        _cps = p.telemetry.card_play_state.get(card.id)
        if _cps is None:
            _cps = [0, 0, 0, 0]  # [ahead_plays, even_plays, behind_plays, hp_diff_sum]
            p.telemetry.card_play_state[card.id] = _cps
        if _hp_diff >= 50:
            _cps[0] += 1
        elif _hp_diff <= -50:
            _cps[2] += 1
        else:
            _cps[1] += 1
        _cps[3] += _hp_diff
        # V4.5 Pillar #5: Track cards played in the same turn for Co-Play Combo Lift
        if self._turn_played_cids:
            _seen_set = self._seen_coplay_pairs[side]
            for _prev_cid in self._turn_played_cids:
                if _prev_cid != card.id:
                    _pair = (_prev_cid, card.id) if _prev_cid < card.id else (card.id, _prev_cid)
                    if _pair not in _seen_set:
                        _seen_set.add(_pair)
                        p.telemetry.same_turn_pairs.append(_pair)
        self._turn_played_cids.append(card.id)
        # V4.5 Pillar #2: Track Covenant spell/card cost tax or discount when paid
        if p.covenant_active and p.covenant_card_id > 0:
            _base_c = max(0, card.mana + hc.cost_mod)
            if cost != _base_c:
                _cov_st_p = p.telemetry.cov_card_stats.get(int(p.covenant_card_id))
                if _cov_st_p is None:
                    _cov_st_p = [0, 0, 0, 0, 0]
                    p.telemetry.cov_card_stats[int(p.covenant_card_id)] = _cov_st_p
                if cost > _base_c:
                    _cov_st_p[2] += 1
                    _cov_st_p[4] += (cost - _base_c)
                else:
                    _cov_st_p[1] += 1
        p.telemetry.cu_played_count += 1
        p.telemetry.cu_play_turn_sum += self.turn
        if hc.drawn_turn > 0 and hc.drawn_turn == self.turn:
            p.telemetry.cu_played_on_draw_turn += 1
        if card.type == "monster":
            p.telemetry.cu_played_by_type[1 if card.is_barrier else 0] += 1
        elif card.type == "spell":
            p.telemetry.cu_played_by_type[2] += 1
        elif card.type == "leader":
            p.telemetry.cu_played_by_type[3] += 1
        elif card.type == "covenant":
            p.telemetry.cu_played_by_type[4] += 1
        elif card.type == "environment":
            p.telemetry.cu_played_by_type[5] += 1

        # Pillar #5 & #9: Resource Economy & Strategic Intelligence decision attribution
        _cb = min(7, max(0, int(cost)))
        p.telemetry.re_card_cost_played[_cb] += 1
        p.telemetry.si_total_decisions += 1
        _is_def_play = False
        if card.type == "monster" and not card.is_barrier:
            _is_def_play = (card.role in (2, 3, 4, 5))
        elif card.type == "spell":
            _sk_re = str((card.spell_ops or {}).get("kind", ""))
            _is_def_play = _sk_re in (
                "heal_leader", "buff_ally", "aoe_ally", "freeze_enemy", "silence_enemy",
                "time_rewind", "recall_enemy", "recall_ally", "cleanse_all",
                "counter_betrayal", "counter_stand_alone", "counter_oblivion", "counter_exorcism",
            ) or bool((card.spell_ops or {}).get("cleanse"))
        else:
            _is_def_play = bool(card.is_barrier or (card.type == "environment" and card.env_id in (1, 2, 4, 5, 7)))
        if _is_def_play:
            p.telemetry.si_reactive_decisions += 1
        if cost > 0:
            p.telemetry.re_mana_spent_cards += cost
            if card.type == "monster" and not card.is_barrier:
                p.telemetry.re_mana_spent_monsters += cost
            elif card.type == "spell":
                p.telemetry.re_mana_spent_spells += cost
            else:
                p.telemetry.re_mana_spent_other += cost
            if _is_def_play:
                p.telemetry.re_mana_defense += cost
            else:
                p.telemetry.re_mana_offense += cost

        if card.type == "environment":
            self._dmg_cause = "passive"
            p.hs_special_played_turn = True
            if not self._trigger_hidden_stances(1 - side, "special_card", special_type="environment"):
                self._play_environment(side, card.env_id)
            p.graveyard.append(card.id)
        elif card.type == "leader":
            self._dmg_cause = "passive"
            p.hs_special_played_turn = True
            self._play_leader(side, card)
            self._trigger_hidden_stances(1 - side, "special_card", special_type="leader")
        elif card.type == "covenant":
            self._dmg_cause = "passive"
            p.hs_special_played_turn = True
            self._play_covenant(side, card)
            self._trigger_hidden_stances(1 - side, "special_card", special_type="covenant")
        elif card.type == "spell":
            self._dmg_cause = "spell"
            if self._pace_first_defense == 0 and card.spell_ops:
                sk_def = str(card.spell_ops.get("kind", ""))
                if sk_def in (
                    "heal_leader", "buff_ally", "aoe_ally", "freeze_enemy", "silence_enemy",
                    "time_rewind", "recall_enemy", "recall_ally", "cleanse_all",
                ) or card.spell_ops.get("cleanse"):
                    self._pace_first_defense = self.turn
            p.telemetry.spells_cast += 1
            p.spells_played_turn += 1
            if self._leader_aura_on(side) and p.leader_ops and int(p.leader_ops.get("aura_spell_disc", 0)) > 0 and self._has_matching_tribe_ally(side):
                p.leader_spell_disc_used_turn = True
            _sp_snap = (
                p.telemetry.dmg_to_face + p.telemetry.dmg_to_monsters + p.telemetry.hp_healed
                + p.telemetry.def_healed + p.telemetry.cards_drawn + p.telemetry.disruptions_applied
                + p.telemetry.tokens_spawned + p.telemetry.clones_made + p.telemetry.revives_done
                + p.telemetry.grave_returns + p.temp_mana + p.max_mana
            )
            _sp_k = str((card.spell_ops or {}).get("kind", ""))
            is_echo_setup = (_sp_k == "echo_next_spell")
            echo = (not is_echo_setup) and p.echo_next_spell
            next_sp = 0
            if not is_echo_setup:
                p.echo_next_spell = False
                next_sp = p.next_spell_power_bonus
                p.next_spell_power_bonus = 0
                p.spell_power_temp += next_sp
            _cov_sp_vuln = p.active_covenant_ops()
            _strip_si_units = []
            if _cov_sp_vuln and (int(_cov_sp_vuln.get("opp_spell_vuln_pct", 0)) > 0 or _cov_sp_vuln.get("cov_spells_pierce_spell_immune")):
                for _eu_si in self.players[1 - side].board_units():
                    if _eu_si.spell_immune:
                        _eu_si.spell_immune = False
                        _strip_si_units.append(_eu_si)
            try:
                self._cast_spell(side, card, slot)
                if echo and not self.done:
                    self._cast_spell(side, card, slot)
                if not self.done and _cov_sp_vuln and int(_cov_sp_vuln.get("cov_all_spells_double_cast_and_disc2", 0)) > 0:
                    self._cast_spell(side, card, slot)
            finally:
                for _eu_si in _strip_si_units:
                    if _eu_si.deff > 0:
                        _eu_si.spell_immune = True
            if next_sp > 0:
                p.spell_power_temp = max(0, p.spell_power_temp - next_sp)
            p.graveyard.append(card.id)
            _sp_after = (
                p.telemetry.dmg_to_face + p.telemetry.dmg_to_monsters + p.telemetry.hp_healed
                + p.telemetry.def_healed + p.telemetry.cards_drawn + p.telemetry.disruptions_applied
                + p.telemetry.tokens_spawned + p.telemetry.clones_made + p.telemetry.revives_done
                + p.telemetry.grave_returns + p.temp_mana + p.max_mana
            )
            if _sp_after <= _sp_snap and _sp_k not in ("buff_ally", "aoe_ally", "grant_double_strike", "double_skill_1t", "boost_skills", "echo_next_spell", "stat_flip", "swap_lanes", "time_rewind"):
                p.telemetry.cu_low_value_plays += 1
            # Trigger ally on-spell passives & Leader spell-ping aura
            if not self.done:
                for u in p.board_units():
                    if not u.is_silenced():
                        if u.on_spell_atk > 0 or u.on_spell_def > 0:
                            u.apply_perm_buff(u.on_spell_atk, u.on_spell_def)
                        if u.spell_ping_dmg > 0:
                            self._damage_commander(1 - side, u.spell_ping_dmg, source_side=side)
                if self._has_matching_tribe_ally(side) and p.leader_ops and p.leader_ops.get("aura_spell_ping", 0) > 0:
                    self._damage_commander(1 - side, int(p.leader_ops["aura_spell_ping"]), source_side=side)
                if self._leader_aura_on(side) and p.leader_ops:
                    _tp_sp = p.leader_ops.get("tribe_passive") or {}
                    _sp_sp = p.leader_ops.get("sf_passive") or {}
                    if _tp_sp.get("kind") == "spell_heal_weakest_and_leader":
                        m_allies = [au for au in p.board_units() if self._unit_matches_leader(side, au) and au.deff < au.max_def]
                        if m_allies:
                            weakest = min(m_allies, key=lambda x: x.deff)
                            p.telemetry.def_healed += weakest.heal_def(int(_tp_sp.get("v1", 5)))
                        self._heal_commander_with_hooks(side, int(_tp_sp.get("v2", 5)))
                    elif _tp_sp.get("kind") == "spell_ping_leader_if_tribe" and self._has_matching_tribe_ally(side):
                        self._damage_commander(1 - side, int(_tp_sp.get("v1", 5)), source_side=side)
                    elif _tp_sp.get("kind") == "spell_poison_random_opp" and self._has_matching_tribe_ally(side):
                        eus_sp = [eu for eu in self.players[1 - side].board_units() if not eu.is_spy and eu.deff > 0]
                        if eus_sp:
                            self._apply_status(1 - side, self.rng.choice(eus_sp), "poison", 1, source_side=side)
                    elif _tp_sp.get("kind") == "spell_2t_spawn_sf_t1_vanilla" and self._has_matching_tribe_ally(side):
                        if (self.turn - p.leader_spell_spawn_turn) >= 2:
                            tok_s = self._spawn_vanilla_catalog_t1(side, int(p.leader_ops.get("tribe", 3)), int(p.leader_ops.get("subfaction_id", 3) or 0))
                            if tok_s is not None:
                                p.leader_spell_spawn_turn = self.turn
                    if _sp_sp.get("kind") == "sf_turn_cleanse_one" and p.leader_cleanse_turn != self.turn:
                        for au in p.board_units():
                            if self._unit_matches_leader_sf(side, au) and au.cleanse():
                                p.leader_cleanse_turn = self.turn
                                break
                    elif _sp_sp.get("kind") == "sf_spell_if_3grave_spells_refund_ping" and p.leader_sf_3spell_refund_turn != self.turn:
                        if any(self._unit_matches_leader_sf(side, au) for au in p.board_units()):
                            g_sp3 = sum(1 for cid in p.graveyard if 0 < cid <= self.db.num_cards and self.db.get(cid).type == "spell")
                            if g_sp3 >= 3:
                                p.leader_sf_3spell_refund_turn = self.turn
                                p.temp_mana += int(_sp_sp.get("v1", 1))
                                self._damage_commander(1 - side, int(_sp_sp.get("v2", 5)), source_side=side)
                    elif _sp_sp.get("kind") == "sf_spell_ping_debuffed_enemies_once" and p.leader_sf_spell_ping_deb_turn != self.turn:
                        if any(self._unit_matches_leader_sf(side, au) for au in p.board_units()):
                            deb_eus = [eu for eu in list(self.players[1 - side].board_units()) if not eu.is_spy and eu.deff > 0 and (eu.frozen_turns > 0 or eu.silenced_turns > 0 or eu.rooted_turns > 0 or eu.blind_turns > 0 or eu.sleep_turns > 0 or eu.anti_heal_turns > 0 or eu.poison > 0 or eu.bleed > 0 or eu.burn_turns > 0 or eu.contagion_turns > 0)]
                            if deb_eus:
                                p.leader_sf_spell_ping_deb_turn = self.turn
                                d_deb = int(_sp_sp.get("v1", 4))
                                for eu in deb_eus:
                                    if eu.deff > 0:
                                        self._damage_unit(1 - side, eu, d_deb, source_side=side)
                    elif _sp_sp.get("kind") == "sf_spell_strongest_perm_atk_def_once" and p.leader_sf_spell_strong_turn != self.turn:
                        sf_aus = [au for au in p.board_units() if self._unit_matches_leader_sf(side, au)]
                        if sf_aus:
                            p.leader_sf_spell_strong_turn = self.turn
                            max(sf_aus, key=lambda x: (x.atk + x.deff, x.tier)).apply_perm_buff(int(_sp_sp.get("v1", 2)), int(_sp_sp.get("v2", 2)))
                    elif _sp_sp.get("kind") == "sf_second_spell_draw_once" and p.spells_played_turn == 2 and p.leader_sf_2nd_spell_draw_turn != self.turn:
                        if any(self._unit_matches_leader_sf(side, au) for au in p.board_units()):
                            _cov_2sd = p.active_covenant_ops()
                            if p.no_draw_turns <= 0 and not (_cov_2sd and _cov_2sd.get("ban_self_extra_draw")):
                                p.leader_sf_2nd_spell_draw_turn = self.turn
                                self._draw_card(side, check_deckout=False)
                    if _tp_sp.get("kind") == "second_spell_aoe_enemies_once" and p.spells_played_turn == 2 and p.leader_2nd_spell_aoe_turn != self.turn and self._has_matching_tribe_ally(side):
                        p.leader_2nd_spell_aoe_turn = self.turn
                        aoe_2s = int(_tp_sp.get("v1", 5))
                        for eu in list(self.players[1 - side].board_units()):
                            if not eu.is_spy and eu.deff > 0:
                                self._damage_unit(1 - side, eu, aoe_2s, source_side=side)
                    elif _tp_sp.get("kind") == "spell_all_tribe_perm_atk_def_once" and p.leader_spell_all_tribe_turn != self.turn and self._has_matching_tribe_ally(side):
                        p.leader_spell_all_tribe_turn = self.turn
                        ta1, td1 = int(_tp_sp.get("v1", 1)), int(_tp_sp.get("v2", 1))
                        for au in p.board_units():
                            if self._unit_matches_leader(side, au):
                                au.apply_perm_buff(ta1, td1)
                    elif _tp_sp.get("kind") == "heavy_spell_3plus_refund_mana_once" and card.mana >= int(_tp_sp.get("v2", 3)) and p.leader_heavy_spell_ref_turn != self.turn and self._has_matching_tribe_ally(side):
                        p.leader_heavy_spell_ref_turn = self.turn
                        p.temp_mana += int(_tp_sp.get("v1", 2))
                # V4.3 Covenant Spell hooks (self_hp_extra_spell_dmg & opp_spell_heal_you)
                _sp_cov_s = p.active_covenant_ops()
                if _sp_cov_s and int(_sp_cov_s.get("self_hp_extra_spell_dmg", 0)) > 0:
                    self._damage_commander(side, int(_sp_cov_s["self_hp_extra_spell_dmg"]), source_side=-1)
                if not self.done and _sp_cov_s and int(_sp_cov_s.get("self_hp_on_spell_skill", 0)) > 0:
                    self._damage_commander(side, int(_sp_cov_s["self_hp_on_spell_skill"]), source_side=-1)
                if not self.done and _sp_cov_s and _sp_cov_s.get("cov_dmg_spell_double_cast"):
                    _sp_op_dc = card.spell_ops or {}
                    _sp_k_dc = str(_sp_op_dc.get("kind", ""))
                    if _sp_k_dc.startswith("dmg_") or _sp_k_dc in ("vuln_shot", "contagion_shot", "life_drain", "corpse_explosion") or int(_sp_op_dc.get("dmg", 0)) > 0:
                        self._cast_spell(side, card, slot)
                if not self.done and _sp_cov_s:
                    if int(_sp_cov_s.get("self_spell_weakens_weakest_ally_1atk", 0)) > 0:
                        w_al = min([au for au in p.board_units() if not au.is_barrier and au.atk > 1], key=lambda x: (x.atk, x.deff), default=None)
                        if w_al is not None:
                            w_al.atk = max(1, w_al.atk - int(_sp_cov_s["self_spell_weakens_weakest_ally_1atk"]))
                    if int(_sp_cov_s.get("self_board_2_dmg_on_spell", 0)) > 0:
                        sd_sp = int(_sp_cov_s["self_board_2_dmg_on_spell"])
                        for _au_sd in list(p.board_units()):
                            if not self.done and _au_sd.deff > 0:
                                self._damage_unit(side, _au_sd, sd_sp, source_side=-1)
                    if not self.done and int(_sp_cov_s.get("cov_every_2_spells_ping_strongest_6", 0)) > 0 and p.spells_played_turn % 2 == 0:
                        eus_s6 = [eu for eu in self.players[1 - side].board_units() if not eu.is_spy and eu.deff > 0]
                        if eus_s6:
                            st_e6 = max(eus_s6, key=lambda x: (x.atk + x.deff, x.tier))
                            self._damage_unit(1 - side, st_e6, int(_sp_cov_s["cov_every_2_spells_ping_strongest_6"]), source_side=side)
                    if not self.done and int(_sp_cov_s.get("cov_spell_play_draw1_cap2", 0)) > 0 and p.spells_played_turn <= int(_sp_cov_s["cov_spell_play_draw1_cap2"]):
                        if p.no_draw_turns <= 0 and not _sp_cov_s.get("ban_self_extra_draw"):
                            self._draw_card(side, check_deckout=False)
                    if not self.done and int(_sp_cov_s.get("cov_spells_plus50pct_and_aoe4", 0)) > 0:
                        aoe4 = int(_sp_cov_s["cov_spells_plus50pct_and_aoe4"])
                        for _eu_a4 in list(self.players[1 - side].board_units()):
                            if not self.done and not _eu_a4.is_spy and _eu_a4.deff > 0:
                                self._damage_unit(1 - side, _eu_a4, aoe4, source_side=side)
                _sp_cov_o = self.players[1 - side].active_covenant_ops()
                if not self.done and _sp_cov_o and int(_sp_cov_o.get("opp_spell_heal_you", 0)) > 0:
                    self._heal_commander_with_hooks(1 - side, int(_sp_cov_o["opp_spell_heal_you"]))
                if not self.done and _sp_cov_o and int(_sp_cov_o.get("cov_opp_spell_bank_mana", 0)) > 0:
                    self.players[1 - side].cov_mana_bank_next += int(_sp_cov_o["cov_opp_spell_bank_mana"])
                # V2.8 Evolving triggers on Spell cast
                self._advance_board_evo(side, "any_spells_cast", 1)
                self._advance_board_evo(1 - side, "any_spells_cast", 1)
                self._advance_board_evo(1 - side, "opp_spells_cast", 1)
                if _sp_k == "clone_board":
                    self._advance_board_evo(side, "copy_effects_used", 1)
                # V4.5 Leader #139 (Mirage Mirror Entities): mirror opponent's first spell each turn to hand (-1 cost)
                opp_ms = self.players[1 - side]
                if not self.done and self._leader_aura_on(1 - side) and opp_ms.leader_ops and opp_ms.leader_opp_spell_mirror_turn != self.turn:
                    _otp_ms = opp_ms.leader_ops.get("tribe_passive") or {}
                    if _otp_ms.get("kind") == "opp_first_spell_mirror_to_hand" and self._has_matching_tribe_ally(1 - side) and len(opp_ms.hand) < opp_ms.hand_limit():
                        opp_ms.leader_opp_spell_mirror_turn = self.turn
                        opp_ms.add_to_hand(card.id, cost_mod=-int(_otp_ms.get("v1", 1)), is_copied=True)
                        opp_ms.telemetry.clones_made += 1
        elif card.type == "monster":
            self._dmg_cause = "passive"
            _cov_bar = p.active_covenant_ops()
            if _cov_bar and _cov_bar.get("ban_self_barriers") and card.is_barrier:
                return
            if p.board[slot] is None and p.lane_locked_turns[slot] <= 0 and p.board_count() < p.board_limit() and slot in self._allowed_summon_slots(side):
                p.summons_turn += 1
                p.monsters_summoned_turn += 1
                if p.leader_sf_next_summon_disc > 0:
                    p.leader_sf_next_summon_disc = 0
                if 0 <= slot < BOARD_SLOTS:
                    p.telemetry.si_slot_summons[slot] += 1
                summoned = self._summon_monster(side, card, slot)
                if summoned is not None and not self.done and summoned.is_barrier and self._has_matching_tribe_ally(side) and p.leader_ops:
                    _tp_bar = p.leader_ops.get("tribe_passive") or {}
                    if _tp_bar.get("kind") == "barrier_summon_perm_def_if_tribe":
                        summoned.apply_perm_buff(0, int(_tp_bar.get("v1", 4)))
                if summoned is not None and not self.done and self._leader_aura_on(side) and p.leader_ops:
                    _sp_adj = p.leader_ops.get("sf_passive") or {}
                    if _sp_adj.get("kind") == "sf_on_ally_summon_buff_adj" and any(self._unit_matches_leader_sf(side, au) for au in p.board_units()):
                        ba, bd = int(_sp_adj.get("v1", 1)), int(_sp_adj.get("v2", 2))
                        for adj in (slot - 1, slot + 1):
                            if 0 <= adj < BOARD_SLOTS and p.board[adj] is not None and p.board[adj] is not summoned:
                                p.board[adj].apply_perm_buff(ba, bd)
                if summoned is not None and not self.done and card.is_barrier and self._leader_aura_on(side) and p.leader_ops:
                    _tp_bar = p.leader_ops.get("tribe_passive") or {}
                    if _tp_bar.get("kind") == "aura_barrier_summon_perm_def" and self._has_matching_tribe_ally(side):
                        summoned.apply_perm_buff(0, int(_tp_bar.get("v1", 4)))
                if summoned is not None and not self.done and self._unit_matches_leader(side, summoned) and p.leader_ops:
                    p.leader_tribe_summons_turn += 1
                    lops_s = p.leader_ops
                    _cov_xd_l = p.active_covenant_ops()
                    _can_ldraw = (p.no_draw_turns <= 0 and not (_cov_xd_l and _cov_xd_l.get("ban_self_extra_draw")))
                    if p.leader_tribe_summons_turn == 1:
                        if int(lops_s.get("aura_tribe_summon_draw", 0)) > 0 and _can_ldraw:
                            self._draw_card(side, check_deckout=False)
                        if int(lops_s.get("aura_tribe_summon_mana", 0)) > 0:
                            p.temp_mana += int(lops_s["aura_tribe_summon_mana"])
                    elif p.leader_tribe_summons_turn == 2:
                        if int(lops_s.get("aura_tribe_2nd_draw_mana", 0)) > 0:
                            p.temp_mana += int(lops_s["aura_tribe_2nd_draw_mana"])
                            if _can_ldraw:
                                self._draw_card(side, check_deckout=False)
                    if not p.leader_heavy_mana_turn and card.mana >= 5 and int(lops_s.get("aura_heavy_tribe_mana", 0)) > 0:
                        p.leader_heavy_mana_turn = True
                        p.temp_mana += int(lops_s["aura_heavy_tribe_mana"])
                    # V4.5 Dual-Passive Leader System — On Summon
                    _tp_sum = lops_s.get("tribe_passive") or {}
                    _sp_sum = lops_s.get("sf_passive") or {}
                    if _tp_sum.get("kind") == "summon_heal_leader_and_weakest":
                        self._heal_commander_with_hooks(side, int(_tp_sum.get("v1", 8)))
                        dmg_allies = [au for au in p.board_units() if au.deff < au.max_def]
                        if dmg_allies:
                            weakest = min(dmg_allies, key=lambda x: x.deff)
                            p.telemetry.def_healed += weakest.heal_def(int(_tp_sum.get("v2", 4)))
                    if _sp_sum.get("kind") == "sf_summon_perm_def" and self._unit_matches_leader_sf(side, summoned):
                        summoned.apply_perm_buff(0, int(_sp_sum.get("v1", 2)))
                    if _tp_sum.get("kind") == "first_heavy_tribe_refund_mana" and not p.leader_heavy_mana_turn and card.mana >= int(_tp_sum.get("v2", 5)):
                        p.leader_heavy_mana_turn = True
                        p.temp_mana += int(_tp_sum.get("v1", 2))
                    if _sp_sum.get("kind") == "sf_summon_lock_or_disarm_opp" and self._unit_matches_leader_sf(side, summoned):
                        opp_s = self.players[1 - side]
                        if 0 <= slot < BOARD_SLOTS:
                            if opp_s.board[slot] is None:
                                opp_s.lane_locked_turns[slot] = max(opp_s.lane_locked_turns[slot], 1)
                            elif not opp_s.board[slot].is_barrier and not opp_s.board[slot].is_spy:
                                self._apply_status(1 - side, opp_s.board[slot], "disarm", 1, source_side=side)
                    elif _sp_sum.get("kind") == "sf_summon_silence_strongest_opp" and self._unit_matches_leader_sf(side, summoned):
                        opp_s = self.players[1 - side]
                        cands = [eu for eu in opp_s.board_units() if not eu.is_spy and eu.deff > 0]
                        if cands:
                            best_eu = max(cands, key=lambda x: (x.atk + x.deff, x.tier))
                            self._apply_status(1 - side, best_eu, "silence", 1, source_side=side)
                    elif _sp_sum.get("kind") == "sf_summon_root_opp" and self._unit_matches_leader_sf(side, summoned):
                        opp_s = self.players[1 - side]
                        if 0 <= slot < BOARD_SLOTS and opp_s.board[slot] is not None and not opp_s.board[slot].is_spy:
                            self._apply_status(1 - side, opp_s.board[slot], "root", 1, source_side=side)
                    if _tp_sum.get("kind") == "summon_ping_opp_or_leader":
                        opp_s = self.players[1 - side]
                        pd = int(_tp_sum.get("v1", 6))
                        if 0 <= slot < BOARD_SLOTS and opp_s.board[slot] is not None and not opp_s.board[slot].is_spy and opp_s.board[slot].deff > 0:
                            self._damage_unit(1 - side, opp_s.board[slot], pd, source_side=side)
                        else:
                            self._damage_commander(1 - side, pd, source_side=side)
                    elif _tp_sum.get("kind") == "first_tribe_summon_burn_opp" and p.leader_tribe_summons_turn == 1:
                        opp_s = self.players[1 - side]
                        opp_tgt = opp_s.board[slot] if (0 <= slot < BOARD_SLOTS and opp_s.board[slot] is not None and not opp_s.board[slot].is_spy) else None
                        if opp_tgt is not None:
                            self._apply_status(1 - side, opp_tgt, "burn", 2, source_side=side)
                        if _sp_sum.get("kind") == "sf_summon_burn_other_or_burst" and self._unit_matches_leader_sf(side, summoned):
                            others = [eu for eu in opp_s.board_units() if eu is not opp_tgt and not eu.is_spy and eu.deff > 0]
                            if others:
                                pick_eu = self.rng.choice(others)
                                if pick_eu.burn > 0:
                                    self._damage_unit(1 - side, pick_eu, int(_sp_sum.get("v1", 4)), source_side=side)
                                else:
                                    self._apply_status(1 - side, pick_eu, "burn", 2, source_side=side)
                    elif _tp_sum.get("kind") == "first_tribe_summon_poison_opp" and p.leader_tribe_summons_turn == 1:
                        opp_s = self.players[1 - side]
                        if 0 <= slot < BOARD_SLOTS and opp_s.board[slot] is not None and not opp_s.board[slot].is_spy:
                            self._apply_status(1 - side, opp_s.board[slot], "poison", 1, source_side=side)
                    elif _tp_sum.get("kind") == "tribe_summon_perm_def":
                        summoned.apply_perm_buff(0, int(_tp_sum.get("v1", 3)))
                    elif _tp_sum.get("kind") == "first_tribe_summon_stealth_1t" and p.leader_tribe_summons_turn == 1:
                        if not summoned.taunt:
                            summoned.stealth = True
                    elif _tp_sum.get("kind") == "summon_steal_or_copy_opp_hand_2t" and (self.turn - p.leader_hand_steal_turn) >= 2:
                        opp_hs = self.players[1 - side]
                        if opp_hs.hand and len(p.hand) < p.hand_limit():
                            p.leader_hand_steal_turn = self.turn
                            r_idx = self.rng.randrange(len(opp_hs.hand))
                            if len(opp_hs.hand) >= int(_tp_sum.get("v1", 4)):
                                stolen_hc = opp_hs.hand.pop(r_idx)
                                p.add_to_hand(stolen_hc.card_id, is_copied=True)
                                p.telemetry.disruptions_applied += 1
                            else:
                                p.add_to_hand(opp_hs.hand[r_idx].card_id, is_copied=True)
                            p.telemetry.clones_made += 1
                    if _sp_sum.get("kind") == "sf_summon_copy_opp_deck_once" and p.leader_sf_copy_deck_turn != self.turn and self._unit_matches_leader_sf(side, summoned):
                        opp_cd = self.players[1 - side]
                        if opp_cd.deck and len(p.hand) < p.hand_limit():
                            p.leader_sf_copy_deck_turn = self.turn
                            p.add_to_hand(self.rng.choice(opp_cd.deck), is_copied=True)
                            p.telemetry.clones_made += 1
                    elif _sp_sum.get("kind") == "sf_first_summon_haste" and p.leader_sf_haste_turn != self.turn and self._unit_matches_leader_sf(side, summoned):
                        if summoned.can_ever_attack():
                            p.leader_sf_haste_turn = self.turn
                            summoned.haste = True
                            summoned.can_attack = True
                    if _tp_sum.get("kind") == "second_tribe_summon_allies_perm_atk" and p.leader_tribe_summons_turn == 2:
                        atk_b2 = int(_tp_sum.get("v1", 2))
                        for au in p.board_units():
                            au.apply_perm_buff(atk_b2, 0)
                    elif _tp_sum.get("kind") == "summon_adj_ally_perm_atk_def":
                        has_adj = any(0 <= a_i < BOARD_SLOTS and p.board[a_i] is not None and p.board[a_i] is not summoned for a_i in (slot - 1, slot + 1))
                        if has_adj:
                            summoned.apply_perm_buff(int(_tp_sum.get("v1", 2)), int(_tp_sum.get("v2", 2)))
                    if _sp_sum.get("kind") == "sf_grant_taunt_if_no_stealth" and self._unit_matches_leader_sf(side, summoned):
                        if not summoned.stealth:
                            summoned.taunt = True
                    elif _sp_sum.get("kind") == "sf_first_summon_ability_immune_1t" and p.leader_sf_ab_imm_turn != self.turn and self._unit_matches_leader_sf(side, summoned):
                        summoned.ability_immune_turns = max(summoned.ability_immune_turns, int(_sp_sum.get("v1", 1)))
                        p.leader_sf_ab_imm_turn = self.turn
                    elif _tp_sum.get("kind") == "tribe_summon_perm_def":
                        summoned.apply_perm_buff(0, int(_tp_sum.get("v1", 3)))
                    elif _tp_sum.get("kind") == "first_tribe_summon_stealth_1t" and p.leader_tribe_summons_turn == 1:
                        if not summoned.taunt:
                            summoned.stealth = True
                    elif _tp_sum.get("kind") == "summon_steal_or_copy_opp_hand_2t" and (self.turn - p.leader_hand_steal_turn) >= 2:
                        opp_hs = self.players[1 - side]
                        if opp_hs.hand and len(p.hand) < p.hand_limit():
                            p.leader_hand_steal_turn = self.turn
                            r_idx = self.rng.randrange(len(opp_hs.hand))
                            if len(opp_hs.hand) >= int(_tp_sum.get("v1", 4)):
                                stolen_hc = opp_hs.hand.pop(r_idx)
                                p.add_to_hand(stolen_hc.card_id, is_copied=True)
                                p.telemetry.disruptions_applied += 1
                            else:
                                p.add_to_hand(opp_hs.hand[r_idx].card_id, is_copied=True)
                            p.telemetry.clones_made += 1
                    if _sp_sum.get("kind") == "sf_summon_copy_opp_deck_once" and p.leader_sf_copy_deck_turn != self.turn and self._unit_matches_leader_sf(side, summoned):
                        opp_cd = self.players[1 - side]
                        if opp_cd.deck and len(p.hand) < p.hand_limit():
                            p.leader_sf_copy_deck_turn = self.turn
                            p.add_to_hand(self.rng.choice(opp_cd.deck), is_copied=True)
                            p.telemetry.clones_made += 1
                    elif _sp_sum.get("kind") == "sf_first_summon_haste" and p.leader_sf_haste_turn != self.turn and self._unit_matches_leader_sf(side, summoned):
                        if summoned.can_ever_attack():
                            p.leader_sf_haste_turn = self.turn
                            summoned.haste = True
                            summoned.can_attack = True
                    if _tp_sum.get("kind") == "second_tribe_summon_allies_perm_atk" and p.leader_tribe_summons_turn == 2:
                        atk_b2 = int(_tp_sum.get("v1", 2))
                        for au in p.board_units():
                            au.apply_perm_buff(atk_b2, 0)
                    elif _tp_sum.get("kind") == "summon_adj_ally_perm_atk_def":
                        has_adj = any(0 <= a_i < BOARD_SLOTS and p.board[a_i] is not None and p.board[a_i] is not summoned for a_i in (slot - 1, slot + 1))
                        if has_adj:
                            summoned.apply_perm_buff(int(_tp_sum.get("v1", 2)), int(_tp_sum.get("v2", 2)))
                    elif _tp_sum.get("kind") == "tribe_summon_entomb_perm_atk_def_once" and p.leader_entomb_turn != self.turn:
                        for d_idx in range(len(p.deck) - 1, -1, -1):
                            if self.db.get(p.deck[d_idx]).type == "monster":
                                p.leader_entomb_turn = self.turn
                                p.graveyard.append(p.deck.pop(d_idx))
                                summoned.apply_perm_buff(int(_tp_sum.get("v1", 2)), int(_tp_sum.get("v2", 2)))
                                break
                    if _sp_sum.get("kind") == "sf_summon_scale_tribe_grave_perm" and self._unit_matches_leader_sf(side, summoned):
                        l_tr_sg = int(p.leader_ops.get("tribe", 9))
                        g_tr_c = sum(1 for cid in p.graveyard if 0 < cid <= self.db.num_cards and self.db.get(cid).type == "monster" and self.db.get(cid).tribe == l_tr_sg)
                        bon_sg = min(int(_sp_sum.get("v2", 5)), (g_tr_c // 2) * int(_sp_sum.get("v1", 1)))
                        if bon_sg > 0:
                            summoned.apply_perm_buff(bon_sg, bon_sg)
                    elif _sp_sum.get("kind") == "sf_first_summon_spell_immune_1t" and p.leader_sf_spell_imm_turn != self.turn and self._unit_matches_leader_sf(side, summoned):
                        p.leader_sf_spell_imm_turn = self.turn
                        summoned.spell_immune = True
                        summoned.spell_immune_temp_turns = max(summoned.spell_immune_temp_turns, int(_sp_sum.get("v1", 1)))
                    elif _sp_sum.get("kind") == "sf_summon_draw_spell_once" and p.leader_sf_sum_draw_spell_turn != self.turn and self._unit_matches_leader_sf(side, summoned):
                        _cov_sds = p.active_covenant_ops()
                        if p.no_draw_turns <= 0 and not (_cov_sds and _cov_sds.get("ban_self_extra_draw")) and len(p.hand) < p.hand_limit():
                            sp_idxs = [i_d for i_d, cid_d in enumerate(p.deck) if self.db.get(cid_d).type == "spell"]
                            if sp_idxs:
                                p.leader_sf_sum_draw_spell_turn = self.turn
                                p.add_to_hand(p.deck.pop(self.rng.choice(sp_idxs)))
                                p.telemetry.cards_drawn += 1
                    if _sp_sum.get("kind") == "sf_summon_weaken_opp_perm" and self._unit_matches_leader_sf(side, summoned):
                        opp_s = self.players[1 - side]
                        if 0 <= slot < BOARD_SLOTS and opp_s.board[slot] is not None and not opp_s.board[slot].is_spy and not opp_s.board[slot].is_barrier:
                            eu_w = opp_s.board[slot]
                            w_amt = int(_sp_sum.get("v2", 3)) if (eu_w.poison > 0 or eu_w.bleed > 0) else int(_sp_sum.get("v1", 2))
                            eu_w.atk = max(0, eu_w.atk - w_amt)
                    elif _sp_sum.get("kind") == "sf_summon_corrode_opp_max_def" and self._unit_matches_leader_sf(side, summoned):
                        opp_s = self.players[1 - side]
                        if 0 <= slot < BOARD_SLOTS and opp_s.board[slot] is not None and not opp_s.board[slot].is_spy:
                            eu_c = opp_s.board[slot]
                            dmg_c = max(1, int(_sp_sum.get("v1", 4)))
                            self._damage_unit(1 - side, eu_c, dmg_c, source_side=side)
                            if eu_c.deff > 0:
                                self._apply_status(1 - side, eu_c, "anti_heal", 1, source_side=side)
                if not self.done:
                    _ms_cov_o = self.players[1 - side].active_covenant_ops()
                    if _ms_cov_o:
                        if int(_ms_cov_o.get("opp_summon_hp_dmg", 0)) > 0:
                            self._damage_commander(side, int(_ms_cov_o["opp_summon_hp_dmg"]), source_side=1 - side)
                        if not self.done and p.summons_turn > 1 and int(_ms_cov_o.get("opp_multi_summon_dmg", 0)) > 0:
                            self._damage_commander(side, int(_ms_cov_o["opp_multi_summon_dmg"]), source_side=1 - side)
                if summoned is not None and not self.done:
                    for eu in list(p.board_units()):
                        if eu.is_evolving and eu.evo_cond == "turn_summon_burst":
                            self._check_burst_evo(side, eu, p.summons_turn)

    def _sync_env_def_aura(self) -> None:
        """
        Synchronizes continuous Environment DEF auras cleanly across BOTH boards (zero farming exploits!):
          - Earth Arena  (5): +5/+10/+15 DEF for Earth monsters ONLY
          - Light Arena  (7): +5/+10/+15 DEF for Light monsters ONLY
          - Desert Arena (9): +3/+6/+9 DEF for Desert monsters ONLY
        """
        lvl_idx = min(2, max(0, self.env_level - 1))
        for side_i in (0, 1):
            pl = self.players[side_i]
            cov = pl.active_covenant_ops()
            cov_cap = int(cov.get("self_def_cap", 0)) if cov else 0
            for u in pl.board_units():
                if self.env_level > 0 and u.element == self.env_id:
                    if self.env_id == 5:
                        want = (7, 14, 20)[lvl_idx]
                    elif self.env_id == 7:
                        want = (3, 6, 9)[lvl_idx]
                    elif self.env_id == 9:
                        want = (4, 8, 12)[lvl_idx]
                    else:
                        want = 0
                else:
                    want = 0
                if self._leader_aura_on(side_i) and pl.leader_ops and self._unit_matches_leader(side_i, u):
                    _tp_gd = pl.leader_ops.get("tribe_passive") or {}
                    if _tp_gd.get("kind") == "aura_tribe_grave_scale_atk_def":
                        g_mc = sum(1 for cid in pl.graveyard if 0 < cid <= self.db.num_cards and self.db.get(cid).type == "monster")
                        want += min(int(_tp_gd.get("v2", 6)), (g_mc // 2) * int(_tp_gd.get("v1", 1)))
                    _sp_gd = pl.leader_ops.get("sf_passive") or {}
                    if self._unit_matches_leader_sf(side_i, u):
                        if _sp_gd.get("kind") == "sf_center_3_4_aura_atk_def" and u.slot in (2, 3):
                            want += int(_sp_gd.get("v2", 2))
                        elif _sp_gd.get("kind") == "sf_3plus_abilities_aura_atk_def" and (len(u.passives) + len(u.actives)) >= 3:
                            want += int(_sp_gd.get("v2", 3))
                delta = want - int(u.env_def_applied)
                if delta > 0:
                    u.max_def += delta
                    u.deff += delta
                    if cov_cap > 0:
                        u.max_def = min(u.max_def, cov_cap)
                        u.deff = min(u.deff, cov_cap)
                    u.env_def_applied = want
                elif delta < 0:
                    u.max_def = max(1, u.max_def + delta)
                    u.deff = max(1, min(u.deff, u.max_def))
                    u.env_def_applied = want

    def _play_environment(self, side: int, env_id: int) -> None:
        """
        Pure-Positive Shared Environment Rules (Matching-Element Monsters ONLY):
          - Neutral -> Activate at Level 1
          - Same Element -> Escalate Level 1 -> 2 -> 3
          - Opposing Element -> Step down Level 3 -> 2 -> 1 -> Neutral
          - ZERO On-Play Surges, ZERO Commander effects, ZERO Spell effects, ZERO Foreign penalties!
        """
        if 0 <= env_id < 10:
            self.players[side].telemetry.mf_env_played_mask |= (1 << env_id)
        if self.env_id < 0:
            self.env_id = env_id
            self.env_level = 1
            self.env_turns = 10
        elif self.env_id == env_id:
            self.env_level = min(3, self.env_level + 1)
            self.env_turns = 10
            self.players[side].telemetry.mp_env_upgrades += 1
        else:
            # Opposing element counters/downgrades shared environment by 1 level (3->2->1->Neutral)
            self.players[side].telemetry.mf_env_flips += 1
            if self.env_level > 1:
                self.env_level -= 1
                self.env_turns = 10
            else:
                self.env_id = -1
                self.env_level = 0
                self.env_turns = 0

        self._sync_env_def_aura()

        # V4.3 Reform #11: Instant Pure Matching-Element Monster Surge on play (ZERO draw, ZERO Leader HP, ZERO enemy touch!)
        p_cast = self.players[side]
        if env_id == 3:  # Electric: -1 skill cost this turn
            p_cast.skill_discount_temp += 1
        else:
            for au in p_cast.board_units():
                if au.element != env_id:
                    continue
                if env_id == 0:    # Fire: +4 temp ATK
                    au.apply_temp_buff(4, 0)
                elif env_id == 1:  # Water: cleanse + heal +12 DEF
                    au.cleanse()
                    p_cast.telemetry.def_healed += au.heal_def(12)
                elif env_id == 2:  # Nature: +6 perm DEF
                    au.apply_perm_buff(0, 6)
                elif env_id == 4:  # Ice: +8 perm DEF
                    au.apply_perm_buff(0, 8)
                elif env_id == 5:  # Earth: +10 perm DEF
                    au.apply_perm_buff(0, 10)
                elif env_id == 6:  # Dark: +5 perm ATK
                    au.apply_perm_buff(5, 0)
                elif env_id == 7:  # Light: cleanse + +8 perm DEF
                    au.cleanse()
                    au.apply_perm_buff(0, 8)
                elif env_id == 8:  # Air: +6 temp ATK
                    au.apply_temp_buff(6, 0)
                elif env_id == 9:  # Desert: +5 perm DEF
                    au.apply_perm_buff(0, 5)

    def _play_leader(self, side: int, card: CardDef) -> None:
        """V4.2 Tribal Ancestor Blessing: Playstyle On-Play Effect + Dual Continuous Tribal Auras."""
        p = self.players[side]
        opp = self.players[1 - side]
        if p.leader_active and p.leader_card_id > 0:
            p.graveyard.append(p.leader_card_id)
        ops = card.leader_ops or {}
        p.leader_card_id = card.id
        p.leader_active = True
        p.leader_ops = ops

        # Track tribal fit telemetry
        leader_tribe = int(ops.get("tribe", -2))
        has_tribe_fit = any(
            (not u.is_barrier and not u.is_spy and (u.tribe == leader_tribe or (u.chameleon and not u.is_silenced())))
            for u in p.board_units()
        ) or any(
            self.db.get(cid).type == "monster" and not self.db.get(cid).is_barrier and self.db.get(cid).tribe == leader_tribe
            for cid in self._initial_decks[side]
        )
        p.telemetry.cu_cond_attempts += 1
        if has_tribe_fit:
            p.telemetry.cu_cond_success += 1

        # Immediately synchronize continuous +DEF aura to all existing matching-Tribe allies on board
        self._sync_leader_def_aura(side)

        # V4.2 Immediate Playstyle-Themed On-Play Effects (stops AI sacrificing Leaders as Aether firewood!)
        cov = p.active_covenant_ops()
        ban_xd = bool(cov and cov.get("ban_self_extra_draw"))
        op_draw = int(ops.get("on_play_draw", 0))
        if op_draw > 0 and not ban_xd and p.no_draw_turns <= 0:
            for _ in range(op_draw):
                if len(p.hand) < p.hand_limit():
                    self._draw_card(side, check_deckout=False)
        op_heal = int(ops.get("on_play_heal_hp", 0))
        if op_heal > 0:
            self._heal_commander_with_hooks(side, op_heal)
        op_face = int(ops.get("on_play_dmg_face", 0))
        if op_face > 0 and not self.done:
            self._damage_commander(1 - side, op_face, source_side=side)
        op_dmg_e = int(ops.get("on_play_dmg_enemy", 0))
        if op_dmg_e > 0 and not self.done:
            tgt = self._best_enemy_unit(side)
            if tgt is not None:
                self._damage_unit(1 - side, tgt, op_dmg_e, source_side=side)
            else:
                self._damage_commander(1 - side, op_dmg_e, source_side=side)
        op_dot_k = int(ops.get("on_play_dot_k", 0))
        op_dot_v = int(ops.get("on_play_dot_v", 0))
        if op_dot_k > 0 and op_dot_v > 0 and not self.done:
            dot_nm = {1: "burn", 2: "poison", 3: "bleed"}.get(op_dot_k, "")
            tgt = self._best_enemy_unit(side)
            if dot_nm and tgt is not None:
                self._apply_status(1 - side, tgt, dot_nm, op_dot_v, source_side=side)
        op_ba = int(ops.get("on_play_buff_atk", 0))
        op_bd = int(ops.get("on_play_buff_def", 0))
        if (op_ba > 0 or op_bd > 0) and not self.done:
            for au in p.board_units():
                if self._unit_matches_leader(side, au):
                    au.apply_perm_buff(op_ba, op_bd)
        op_sa = int(ops.get("on_play_spawn_atk", 0))
        op_sd = int(ops.get("on_play_spawn_def", 0))
        if op_sd > 0 and not self.done and p.board_count() < p.board_limit():
            is_bar_tok = (op_sa == 0)
            tok = self._spawn_token(
                side, op_sa, op_sd,
                name="Leader Guard" if not is_bar_tok else "Leader Barrier",
                haste=False, tribe=(-1 if is_bar_tok else leader_tribe),
                spawn_id=int(ops.get("spawn_id", 0)),
            )
            if tok is not None:
                if is_bar_tok:
                    tok.is_barrier = True
                    tok.atk_locked = True
                    tok.atk = 0
                self._sync_leader_def_aura(side)
        op_ml = int(ops.get("on_play_mana_lock", 0))
        if op_ml > 0:
            opp.locked_mana_next = min(3, opp.locked_mana_next + op_ml)
            p.telemetry.disruptions_applied += op_ml
        op_tm = int(ops.get("on_play_temp_mana", 0))
        if op_tm > 0:
            p.temp_mana += op_tm
        if int(ops.get("on_play_cleanse", 0)) > 0:
            for au in p.board_units():
                au.cleanse()
        op_ds = int(ops.get("on_play_disc_spells", 0))
        if op_ds > 0:
            for hc in p.hand:
                if self.db.get(hc.card_id).type == "spell":
                    hc.cost_mod = max(-3, hc.cost_mod - op_ds)

    def _remove_covenant_effects(self, side: int, send_to_grave: bool = True) -> None:
        p = self.players[side]
        if not p.covenant_active:
            return
        old_ops = p.covenant_ops or {}
        # 1. Revert monster board bonuses and penalties applied directly to units
        for u in p.board_units():
            if u.cov_def_applied != 0:
                u.max_def = max(1, u.max_def - u.cov_def_applied)
                u.deff = max(1, min(u.deff, u.max_def))
                u.cov_def_applied = 0
            if u.cov_taunt_applied:
                u.taunt = any(pa.get("kind") in ("taunt", "taunt_evasion", "taunt_reflect_pct") for pa in u.passives)
                u.cov_taunt_applied = False
            if old_ops.get("rew_leech_pct"):
                has_p_leech = any(pa.get("kind") == "life_leech" for pa in u.passives)
                u.life_leech_pct = 25 if (has_p_leech and u.blood_siphon_pct <= 0) else 0
            if old_ops.get("rew_burn"):
                u.on_hit_burn = max(0, u.on_hit_burn - int(old_ops["rew_burn"]))
            if old_ops.get("rew_poison"):
                u.on_hit_poison = max(0, u.on_hit_poison - int(old_ops["rew_poison"]))
            if old_ops.get("rew_bleed"):
                u.on_hit_bleed = max(0, u.on_hit_bleed - int(old_ops["rew_bleed"]))
        # 2. Revert player-level restrictions
        if old_ops.get("self_hp_cap", 0) > 0:
            p.max_hp = max(p.hp, LEADER_HP - p.cov_perm_hp_lost)
        if send_to_grave and p.covenant_card_id > 0:
            p.graveyard.append(p.covenant_card_id)
        p.covenant_active = False
        p.covenant_muted_turns = 0
        p.covenant_card_id = 0
        p.covenant_ops = None

    def _apply_covenant_effects(self, side: int, ops: Dict[str, Any]) -> None:
        p = self.players[side]
        net_def = int(ops.get("rew_def", 0)) - int(ops.get("self_def_pen", 0))
        for u in p.board_units():
            if net_def != 0:
                u.cov_def_applied = net_def
                u.max_def = max(1, u.max_def + net_def)
                u.deff = max(1, min(u.deff, u.max_def)) if net_def < 0 else (u.deff + net_def)
            if ops.get("rew_taunt") and not u.taunt:
                u.taunt = True
                u.cov_taunt_applied = True
            if ops.get("rew_haste") and u.can_ever_attack():
                u.haste = True
                u.can_attack = True
            if ops.get("rew_leech_pct", 0) > 0:
                u.grant_leech(25)
            u.on_hit_burn += int(ops.get("rew_burn", 0))
            u.on_hit_poison += int(ops.get("rew_poison", 0))
            u.on_hit_bleed += int(ops.get("rew_bleed", 0))
            dcap = int(ops.get("self_def_cap", 0))
            if dcap > 0:
                u.max_def = min(u.max_def, dcap)
                u.deff = min(u.deff, dcap)

    def _play_covenant(self, side: int, card: CardDef) -> None:
        p = self.players[side]
        # Covenant Ascension Law: cannot play if shattered-locked; if active, ONLY strictly higher Tier may ascend (zero blood tax)
        if p.covenant_destroyed:
            return
        if p.covenant_active:
            old_tier = int(self.db.get(p.covenant_card_id).tier) if p.covenant_card_id > 0 else 0
            if int(card.tier) <= old_tier:
                return
            self._remove_covenant_effects(side, send_to_grave=True)
        ops = card.covenant_ops or {}
        p.covenant_card_id = card.id
        p.covenant_active = True
        p.covenant_played_turn = self.turn
        p.covenant_muted_turns = 0
        p.covenant_ops = ops
        if ops.get("cov_all_allies_taunt"):
            for au in p.board_units():
                if not au.stealth:
                    au.taunt = True
        if ops.get("cov_all_allies_spell_status_immune"):
            for au in p.board_units():
                au.spell_immune = True
                au.status_immune = True
        if ops.get("discard_hand_on_play"):
            while p.hand:
                p.graveyard.append(p.hand.pop().card_id)
        if int(ops.get("cov_copy_opp_hand_and_steal_3t", 0)) > 0:
            opp_ch = self.players[1 - side]
            for ohc in opp_ch.hand:
                if len(p.hand) < p.hand_limit():
                    p.add_to_hand(ohc.card_id, is_copied=True)
                    p.telemetry.clones_made += 1
        if int(ops.get("require_sac_3_allies_on_play", 0)) > 0:
            for au in list(p.board_units()):
                self._destroy_unit(side, au, killer_side=-1)
        if ops.get("cov_mirror_opp_board_and_2t_50def"):
            opp_mb = self.players[1 - side]
            for eu in list(opp_mb.board_units()):
                if eu.is_spy or eu.card_id <= 0:
                    continue
                empties_m = p.empty_slots()
                if not empties_m or p.board_count() >= p.board_limit():
                    break
                cl_m = self._spawn_token(side, eu.atk, eu.deff, name=eu.name, slot=empties_m[0], tribe=eu.tribe, spawn_id=eu.card_id, use_card_stats=True)
                if cl_m is not None:
                    cl_m.atk = eu.atk
                    cl_m.deff = eu.deff
                    cl_m.max_def = eu.max_def
                    cl_m.is_token = True
        if ops.get("cov_lone_colossus_taunt_2x_cap15_ref50"):
            for au in p.board_units():
                au.taunt = True
                au.max_def = au.base_def * 2
                au.deff = min(au.max_def, au.deff * 2)

        # Apply immediate self-restriction caps
        hp_init_loss = int(ops.get("self_hp_init_loss", 0))
        if hp_init_loss > 0:
            p.cov_perm_hp_lost += hp_init_loss
            p.max_hp = max(50, p.max_hp - hp_init_loss)
            p.hp = min(p.hp, p.max_hp)
        hp_cap = int(ops.get("self_hp_cap", 0))
        if hp_cap > 0:
            p.max_hp = min(p.max_hp, hp_cap)
            p.hp = min(p.hp, p.max_hp)
        if ops.get("cov_lich_king_fill_revive_50pct_boost"):
            # Fill all empty slots with strongest monsters in graveyard (with Haste + 50% boost via is_resurrected)
            g_mons = [cid for cid in p.graveyard if 0 < cid < 9000 and self.db.get(cid).type == "monster"]
            g_mons.sort(key=lambda cid: (self.db.get(cid).mana, self.db.get(cid).atk + self.db.get(cid).deff), reverse=True)
            for cid_lk in g_mons:
                if not p.empty_slots() or p.board_count() >= p.board_limit():
                    break
                nu_lk = self._summon_monster(side, self.db.get(cid_lk), p.empty_slots()[0], is_resurrected=True)
                if nu_lk is not None and nu_lk.can_ever_attack():
                    nu_lk.haste = True
                    nu_lk.can_attack = True
        cov_ts0 = p.active_covenant_ops()
        if cov_ts0 and cov_ts0.get("cov_double_mana_ramp"):
            p.max_mana = min(p.mana_cap(), p.max_mana + 1)
        if p.max_mana > p.mana_cap():
            p.max_mana = p.mana_cap()
            p.mana = min(p.mana, p.mana_cap())
        # Enforce hand cap (burns oldest)
        cap_h = p.hand_limit()
        while len(p.hand) > cap_h:
            p.graveyard.append(p.hand.pop(0).card_id)

        # Synchronize board bonuses and penalties to existing monsters
        self._apply_covenant_effects(side, ops)

    # ------------------------------------------------------------------
    # Monster Summoning & Passive Initialization
    # ------------------------------------------------------------------
    def _summon_monster(
        self,
        side: int,
        card: CardDef,
        slot: int,
        is_clone: bool = False,
        is_resurrected: bool = False,
        stat_pct: int = 100,
    ) -> Optional[MonsterUnit]:
        p = self.players[side]
        if p.board[slot] is not None or p.board_count() >= p.board_limit():
            return None

        atk = 0 if card.is_barrier else max(0, pct_of(card.atk, stat_pct))
        deff = max(1, pct_of(card.deff, stat_pct))

        # Covenant summon stat laws (Swap ATK/DEF, Cross-Axis % cuts, Symmetric Glass/Titan Weight, Own DEF bonus/penalty)
        cov_def = 0
        cov = p.active_covenant_ops()
        opp_cov_s = self.players[1 - side].active_covenant_ops()
        if cov and cov.get("swap_stats_on_summon") and not card.is_barrier:
            atk, deff = deff, max(1, atk)
        if cov:
            _sa_cut = int(cov.get("self_summon_atk_pct_cut", 0))
            if _sa_cut > 0 and not card.is_barrier:
                atk = max(1, atk - pct_of(atk, _sa_cut))
            _sd_cut = int(cov.get("self_summon_def_pct_cut", 0))
            if _sd_cut > 0:
                deff = max(1, deff - pct_of(deff, _sd_cut))
        if opp_cov_s:
            _oa_cut = int(opp_cov_s.get("opp_summon_atk_pct_cut", 0))
            if _oa_cut > 0 and not card.is_barrier:
                atk = max(1, atk - pct_of(atk, _oa_cut))
            _od_cut = int(opp_cov_s.get("opp_summon_def_pct_cut", 0))
            if _od_cut > 0:
                deff = max(1, deff - pct_of(deff, _od_cut))
            _oh_ge = int(opp_cov_s.get("opp_heavy_cost_ge", 0))
            _oh_cut = int(opp_cov_s.get("opp_heavy_def_pct_cut", 0))
            if _oh_ge > 0 and _oh_cut > 0 and card.mana >= _oh_ge:
                deff = max(1, deff - pct_of(deff, _oh_cut))
        both_atk_b = self._world_cov_sum("both_atk_boost")
        if both_atk_b > 0 and not card.is_barrier:
            atk += both_atk_b
        both_def_c = self._world_cov_sum("both_def_cut")
        if both_def_c > 0:
            deff = max(1, deff - both_def_c)
        for _wpl in self.players:
            _wcov = _wpl.active_covenant_ops()
            if _wcov:
                _hge = int(_wcov.get("both_heavy_cost_ge", 0))
                _hdmg = int(_wcov.get("both_heavy_summon_dmg", 0))
                if _hge > 0 and _hdmg > 0 and card.mana >= _hge:
                    deff = max(1, deff - _hdmg)
        if cov:
            cov_def = int(cov.get("rew_def", 0)) - int(cov.get("self_def_pen", 0))
            dpct = int(cov.get("self_def_pct_pen", 0))
            if dpct > 0:
                cov_def -= pct_of(deff, dpct)
            deff = max(1, deff + cov_def)
            dcap = int(cov.get("self_def_cap", 0))
            if dcap > 0:
                deff = min(deff, dcap)

        u = MonsterUnit(
            card_id=card.id,
            name=card.name,
            owner=side,
            slot=slot,
            element=card.element,
            tribe=card.tribe,
            playstyle=card.playstyle,
            role=card.role,
            tier=card.tier,
            mana=card.mana,
            atk=atk,
            deff=deff,
            is_barrier=card.is_barrier,
            is_all_attack=card.is_all_attack,
            is_clone=is_clone,
            is_resurrected=is_resurrected,
            passives=card.passives,
            actives=card.actives,
            summoned_turn=self.turn,
        )
        u.visual_family_id = card.visual_family_id
        if u.visual_family_id and self._leader_aura_on(side) and p.leader_ops:
            _sp_s = p.leader_ops.get("sf_passive") or {}
            if _sp_s.get("kind") == "sf_grant_taunt_no_stealth" and self._unit_matches_leader_sf(side, u) and not u.stealth:
                u.taunt = True
            elif _sp_s.get("kind") == "sf_first_summon_ability_immune_1t" and self._unit_matches_leader_sf(side, u) and p.leader_tribe_summons_turn == 0:
                u.ability_immune_turns = max(u.ability_immune_turns, int(_sp_s.get("v1", 1)))
        u.cov_def_applied = cov_def
        if card.is_evolving:
            u.is_evolving = True
            u.evo_cond = card.evo_cond
            u.evo_targets = card.evo_targets
            u.evo_stages = card.evo_stages
            u.evo_stage = 1
            u.evo_progress = 0
            u.evo_evolved_this_turn = False
        p.board[slot] = u
        # V4.3 Slot Trap trigger on summon
        if 0 <= slot < BOARD_SLOTS and p.slot_traps[slot] > 0:
            trap_dmg = p.slot_traps[slot]
            p.slot_traps[slot] = 0
            self._dmg_cause = "spell"
            self._damage_unit(side, u, trap_dmg, source_side=1 - side)
            if u.deff <= 0:
                return None
        if self._pace_first_summon == 0:
            self._pace_first_summon = self.turn
        if self._pace_first_defense == 0 and (card.is_barrier or any(pa.get("kind") in ("taunt", "taunt_reflect_pct", "taunt_evasion", "summon_freeze", "summon_silence", "cleanse_heal_aura", "turn_heal_aura") for pa in card.passives)):
            self._pace_first_defense = self.turn
        if any(
            pa.get("kind") in (
                "summon_draw", "summon_freeze", "summon_silence", "summon_clone_self",
                "summon_recall_enemy", "summon_steal_atk", "summon_tax_mana", "mana_lock_summon",
                "temp_mana_summon", "perm_mana_summon", "arena_upgrade_once", "env_summon", "root_lock",
                "doppelganger",
            ) or (pa.get("kind") == "cleanse_heal_aura" and pa.get("summon"))
            for pa in card.passives
        ):
            u.had_impact = True
            u.first_impact_turn = self.turn

        # Leader Owner-Only Pure Continuous DEF aura on summon (other combat auras evaluated dynamically!)
        if self._unit_matches_leader(side, u) and p.leader_ops:
            ldef = int(p.leader_ops.get("aura_def", 0))
            if ldef > 0:
                u.deff += ldef
                u.max_def += ldef
                u.leader_def_applied = ldef

        # Covenant summon keywords
        cov = p.active_covenant_ops()
        if cov:
            if cov.get("rew_haste") and u.can_ever_attack():
                u.haste = True
            if cov.get("rew_taunt") and not u.taunt:
                u.taunt = True
                u.cov_taunt_applied = True
            if cov.get("rew_leech_pct", 0) > 0:
                u.grant_leech(25)
            u.on_hit_burn += int(cov.get("rew_burn", 0))
            u.on_hit_poison += int(cov.get("rew_poison", 0))
            u.on_hit_bleed += int(cov.get("rew_bleed", 0))

        # Apply continuous Light/Desert DEF aura on summon if matching Environment is active
        self._sync_env_def_aura()


        u._on_heal_cb = self._on_unit_healed
        # Register & trigger monster passives (including Domain Herald `env_summon`)
        self._init_unit_passives(side, u)

        # Re-sync DEF aura in case `env_summon` just activated/escalated Light or Desert Arena!
        self._sync_env_def_aura()


        # V2.6 Trigger allied board summon-ping passives (any ally / same element / same tribe)
        if not self.done and not u.is_spy:
            opp_s = self.players[1 - side]
            for au in list(p.board_units()):
                if au is u or au.is_silenced() or au.deff <= 0 or self.done:
                    continue
                if au.on_summon_ping_leader > 0:
                    self._dmg_cause = "passive"
                    self._damage_commander(1 - side, au.on_summon_ping_leader, source_side=side)
                    p.telemetry.mp_passive_triggers += 1
                if au.on_elem_summon_ping_leader > 0 and au.element >= 0 and au.element == u.element:
                    self._dmg_cause = "passive"
                    self._damage_commander(1 - side, au.on_elem_summon_ping_leader, source_side=side)
                    p.telemetry.mp_passive_triggers += 1
                if au.on_tribe_summon_ping_leader > 0 and (u.chameleon or (au.tribe >= 0 and au.tribe == u.tribe)):
                    self._dmg_cause = "passive"
                    self._damage_commander(1 - side, au.on_tribe_summon_ping_leader, source_side=side)
                    p.telemetry.mp_passive_triggers += 1
                if au.on_elem_summon_ping_opp > 0 and au.element >= 0 and au.element == u.element:
                    tgt_o = opp_s.board[au.slot] if opp_s.board[au.slot] is not None else self._best_enemy_unit(side)
                    if tgt_o is not None:
                        self._dmg_cause = "passive"
                        self._damage_unit(1 - side, tgt_o, au.on_elem_summon_ping_opp, source_side=side)
                        p.telemetry.mp_passive_triggers += 1
                if au.on_tribe_summon_ping_opp > 0 and (u.chameleon or (au.tribe >= 0 and au.tribe == u.tribe)):
                    tgt_o = opp_s.board[au.slot] if opp_s.board[au.slot] is not None else self._best_enemy_unit(side)
                    if tgt_o is not None:
                        self._dmg_cause = "passive"
                        self._damage_unit(1 - side, tgt_o, au.on_tribe_summon_ping_opp, source_side=side)
                        p.telemetry.mp_passive_triggers += 1

        if is_resurrected and self._leader_aura_on(side) and p.leader_ops:
            _tp_rv = p.leader_ops.get("tribe_passive") or {}
            if _tp_rv.get("kind") == "tribe_revived_perm_atk_def" and self._unit_matches_leader(side, u):
                u.apply_perm_buff(int(_tp_rv.get("v1", 3)), int(_tp_rv.get("v2", 3)))
            self._on_grave_recover(side)
        if is_resurrected and cov:
            if cov.get("cov_revived_units_gain_haste") and u.can_ever_attack():
                u.haste = True
                u.can_attack = True
            if cov.get("cov_lich_king_fill_revive_50pct_boost"):
                u.apply_perm_buff(pct_of(u.base_atk, 50), pct_of(u.base_def, 50))
            if int(cov.get("self_hp_on_revive", 0)) > 0 and not self.done:
                self._damage_commander(side, int(cov["self_hp_on_revive"]), source_side=-1)

        if cov and cov.get("ban_self_taunt_stealth"):
            u.taunt = False
            u.stealth = False
        if cov and cov.get("self_summon_poisoned"):
            u.poison = 3
        if cov and cov.get("ban_self_haste"):
            u.haste = False
            u.can_attack = False
        if cov and cov.get("cov_all_allies_taunt") and not u.stealth:
            u.taunt = True
        if cov and cov.get("cov_all_allies_spell_status_immune"):
            u.spell_immune = True
            u.status_immune = True
        if cov and cov.get("cov_lone_colossus_taunt_2x_cap15_ref50"):
            u.taunt = True
            u.max_def = u.base_def * 2
            u.deff = min(u.max_def, u.deff * 2)

        if cov and cov.get("cov_adj_pair_first_summon_haste") and not is_clone and p.cov_haste_turn != self.turn:
            has_pair = any(p.board[i] is not None and p.board[i + 1] is not None for i in range(BOARD_SLOTS - 1))
            if has_pair and u.can_ever_attack():
                p.cov_haste_turn = self.turn
                u.haste = True
                u.can_attack = True
        if cov and cov.get("cov_t12_summon_spawn_t1_tribe_once") and not is_clone and u.tier in (1, 2) and p.cov_t12_spawn_turn != self.turn:
            if p.empty_slots() and p.board_count() < p.board_limit():
                p.cov_t12_spawn_turn = self.turn
                self._spawn_vanilla_catalog_t1(side, u.tribe, 0)
        if cov and cov.get("cov_first_t13_summon_clone_once") and not is_clone and u.tier in (1, 2, 3) and p.cov_t13_clone_turn != self.turn:
            if p.empty_slots() and p.board_count() < p.board_limit():
                p.cov_t13_clone_turn = self.turn
                self._spawn_token(side, u.atk, u.deff, name=u.name, slot=p.empty_slots()[0], tribe=u.tribe, spawn_id=u.card_id, use_card_stats=True)
        if cov and cov.get("cov_first_summon_phantom_twin_50") and not is_clone and p.cov_twin_turn != self.turn:
            empties_tw = p.empty_slots()
            if empties_tw and p.board_count() < p.board_limit():
                p.cov_twin_turn = self.turn
                ta50 = 0 if u.is_barrier else max(1, pct_of(u.base_atk, 50))
                td50 = max(1, pct_of(u.base_def, 50))
                tw_u = self._spawn_token(side, ta50, td50, name=u.name, slot=empties_tw[0], tribe=u.tribe, spawn_id=u.card_id, use_card_stats=True)
                if tw_u is not None:
                    tw_u.base_atk = ta50
                    tw_u.atk = ta50
                    tw_u.base_def = td50
                    tw_u.deff = td50
                    tw_u.max_def = td50
                    tw_u.is_token = True
        _opp_cov_post = self.players[1 - side].active_covenant_ops()
        if _opp_cov_post and not is_clone and not u.is_spy and u.card_id > 0:
            opp_p_post = self.players[1 - side]
            if int(_opp_cov_post.get("cov_opp_first_summon_copy_disc2", 0)) > 0 and opp_p_post.cov_opp_sum_copy_turn != self.turn:
                if len(opp_p_post.hand) < opp_p_post.hand_limit():
                    opp_p_post.cov_opp_sum_copy_turn = self.turn
                    opp_p_post.add_to_hand(u.card_id, cost_mod=-int(_opp_cov_post["cov_opp_first_summon_copy_disc2"]), is_copied=True)
                    opp_p_post.telemetry.clones_made += 1
            if _opp_cov_post.get("cov_mirror_opp_board_and_2t_50def") and (self.turn - opp_p_post.cov_mirror_2t_turn) >= 2:
                empties_o = opp_p_post.empty_slots()
                if empties_o and opp_p_post.board_count() < opp_p_post.board_limit():
                    opp_p_post.cov_mirror_2t_turn = self.turn
                    hd50 = max(1, pct_of(u.base_def, 50))
                    mr_u = self._spawn_token(1 - side, u.atk, hd50, name=u.name, slot=empties_o[0], tribe=u.tribe, spawn_id=u.card_id, use_card_stats=True)
                    if mr_u is not None:
                        mr_u.base_def = hd50
                        mr_u.deff = hd50
                        mr_u.max_def = hd50
                        mr_u.is_token = True
        if _opp_cov_post:
            if _opp_cov_post.get("opp_disable_haste"):
                u.haste = False
                u.can_attack = False
            _osw = int(_opp_cov_post.get("opp_summon_weaken", 0))
            if _osw > 0 and not u.is_barrier:
                self._apply_status(side, u, "weaken", _osw, source_side=1 - side)
        if u.haste and u.can_ever_attack():
            u.can_attack = True
        if not self.done and not u.is_spy:
            # V4.2 copy_discount_aura: first ally summoned each turn gains +v1/+v2 & +1 temp mana
            if not p.copy_disc_used_turn:
                for au in p.board_units():
                    if au is not u and not au.is_silenced() and (au.copy_disc_atk > 0 or au.copy_disc_def > 0):
                        u.apply_perm_buff(au.copy_disc_atk, au.copy_disc_def)
                        p.temp_mana += 1
                        p.copy_disc_used_turn = True
                        break
            self._advance_board_evo(side, "ally_summons", 1, exclude=u)
            _evo.evo_on_summon(self, side, u)
            _bar.bar_on_summon(self, side, u)
            _mon.mon_on_summon(self, side, u)
            # Gravity Pull (On Enemy Summon): once/turn, opponent unit with `gravity_pull_enemy_summon`
            # pulls newly summoned enemy into its empty opposite lane (respects Root & lane lock)
            if u.deff > 0 and u.rooted <= 0 and not u.is_spy and 0 <= u.slot < BOARD_SLOTS:
                opp_gp = self.players[1 - side]
                gp_cands = [
                    eu for eu in opp_gp.board_units()
                    if eu.deff > 0 and not eu.is_silenced() and eu.gravity_pull_turn != self.turn
                    and eu.slot != u.slot and p.board[eu.slot] is None and p.lane_locked_turns[eu.slot] <= 0
                    and any(pa.get("kind") == "gravity_pull_enemy_summon" for pa in eu.passives)
                ]
                if gp_cands:
                    gp_cands.sort(key=lambda eu: abs(eu.slot - u.slot))
                    puller = gp_cands[0]
                    puller.gravity_pull_turn = self.turn
                    p.board[u.slot] = None
                    u.slot = puller.slot
                    p.board[puller.slot] = u
                    p.telemetry.mf_lane_moves += 1
            self._trigger_hidden_stances(1 - side, "summon_unit", unit=u, slot=slot)
        return u

    def _init_unit_passives(self, side: int, u: MonsterUnit) -> None:
        p = self.players[side]
        opp = self.players[1 - side]
        for pa in u.passives:
            k = pa.get("kind", "")
            v1 = int(pa.get("v1", 0))
            v2 = int(pa.get("v2", 0))
            pct = int(pa.get("pct", 0))

            if k == "all_attack":
                u.is_all_attack = True
                u.atk_locked = True
                if v1 > 0:
                    u.apply_perm_buff(0, v1)
                if pa.get("spell_imm"):
                    u.spell_immune = True
            elif k == "spy_plant":
                _spy_sid = int(pa.get("spawn_id", 0)) or u.card_id
                _spy_fx = str(pa.get("fx", "") or ("poison" if pa.get("poison") else "none"))
                self._plant_spy(side, deff=max(8, v1), dmg=max(3, v2), poison=bool(pa.get("poison")), spawn_id=_spy_sid, fx=_spy_fx)
            elif k == "deck_burn_summon":
                burned = 0
                for _ in range(max(1, v1)):
                    if opp.deck:
                        opp.graveyard.append(opp.deck.pop())
                        burned += 1
                p.telemetry.disruptions_applied += burned
            elif k == "hand_discard_summon":
                if opp.hand:
                    idx = self.rng.randrange(len(opp.hand))
                    opp.graveyard.append(opp.hand.pop(idx).card_id)
                    p.telemetry.disruptions_applied += 1
                if v2 > 0:
                    self._damage_commander(1 - side, v2, source_side=side)
            elif k == "perm_mana_summon":
                if p.max_mana < p.mana_cap():
                    p.max_mana += 1
                if pa.get("temp"):
                    p.temp_mana += 1
                if v2 > 0:
                    p.heal_hp(v2)
                if pa.get("bdef", 0) > 0:
                    u.apply_perm_buff(0, int(pa["bdef"]))
            elif k == "temp_mana_summon":
                p.temp_mana += max(1, v1)
                if v2 > 0:
                    u.apply_perm_buff(0, v2)
            elif k == "summon_token":
                sid = int(pa.get("spawn_id", 0))
                for _ in range(int(pa.get("count", 1))):
                    self._spawn_token(side, v1, v2, name="Hive Token", spawn_id=sid)
            elif k == "lone_wolf":
                u.lone_wolf_atk += v1
                u.lone_wolf_def += v2
                if p.board_count() == 1:
                    u.apply_perm_buff(0, v2)
            elif k == "open_lane":
                u.open_lane_atk += v1
            elif k == "chameleon":
                u.chameleon = True
                if v1 > 0:
                    u.apply_perm_buff(0, v1)
            elif k == "doppelganger":
                target = self._best_enemy_unit(side, max_mana=v1)
                if target is not None and not u.is_barrier:
                    u.atk = 0 if target.is_barrier else target.atk
                    u.deff = max(1, target.deff + v2)
                    u.max_def = u.deff
                    u.taunt = target.taunt
                    u.haste = target.haste
                    u.evasion_pct = target.evasion_pct
                    p.telemetry.clones_made += 1
            elif k == "cost_discount":
                u.cost_discount_mode = v1
            elif k == "mana_lock_summon":
                opp.locked_mana_next = min(4, opp.locked_mana_next + max(1, v1))
                p.telemetry.disruptions_applied += max(1, v1)
            elif k == "undying_1def":
                u.undying_ready = True
                if v1 > 0:
                    u.apply_perm_buff(0, v1)
            elif k == "reflect_50":
                u.reflect_pct = max(u.reflect_pct, 50)
            elif k == "arena_upgrade_once":
                if self.env_id >= 0:
                    self.env_level = min(3, self.env_level + 1)
                    self.env_turns = 10
                    self._sync_env_def_aura()

                elif 0 <= u.element < 10:
                    self._play_environment(side, u.element)
            elif k == "env_summon":
                target_env = v1 if (0 <= v1 < 10) else u.element
                if 0 <= target_env < 10:
                    self._play_environment(side, target_env)
            elif k == "on_summon_bounce_opp":
                if 0 <= u.slot < BOARD_SLOTS:
                    opp_u = self.players[1 - side].board[u.slot]
                    if opp_u is not None and opp_u.deff > 0 and not opp_u.is_spy and opp_u.rooted <= 0 and opp_u.cocoon_turns <= 0:
                        self._recall_unit(1 - side, opp_u, source_side=side)
            elif k == "grave_scaling":
                u.grave_scale_atk += v1
                u.grave_scale_def += v2
            elif k == "summon_draw":
                self._draw_card(side, check_deckout=True)
                if v2 > 0:
                    u.apply_perm_buff(0, v2)
            elif k == "summon_clone_self":
                if not u.is_clone:
                    empties = p.empty_slots()
                    if empties and p.board_count() < p.board_limit():
                        self._summon_monster(side, self.db.get(u.card_id), empties[0], is_clone=True, stat_pct=max(30, pct))
                        p.telemetry.clones_made += 1
            elif k == "taunt_reflect_pct":
                u.taunt = True
                u.reflect_pct = 50
                if v1 > 0:
                    u.apply_perm_buff(0, v1)
            elif k == "taunt_evasion":
                u.taunt = True
                u.evasion_pct += pct
            elif k == "taunt":
                u.taunt = True
                if v1 > 0:
                    u.apply_perm_buff(0, v1)
            elif k == "double_strike":
                u.double_strike = True
                u.apply_perm_buff(v1, v2)
            elif k == "haste":
                u.haste = True
                if v1 > 0:
                    u.apply_perm_buff(v1, 0)
                if v2 > 0:
                    u.on_hit_burn += v2
                if pa.get("tok_atk", 0) > 0:
                    for ally in p.board_units():
                        if ally.is_token:
                            ally.apply_perm_buff(int(pa["tok_atk"]), 0)
            elif k == "cleave":
                u.cleave_pct += pct
                if v1 > 0:
                    u.on_hit_burn += v1
            elif k == "spell_ping":
                u.spell_ping_dmg += max(1, v1)
            elif k == "steal_aether_face":
                u.steal_aether_face = True
            elif k in ("bypass", "pierce"):
                u.bypass_pct = max(u.bypass_pct, pct)
            elif k == "stealth":
                u.stealth = True
                if v1 > 0:
                    u.apply_perm_buff(v1, 0)
            elif k == "evasion":
                u.evasion_pct += pct
                if v1 > 0:
                    u.apply_perm_buff(v1, 0)
            elif k in ("bypass", "pierce", "enrage"):
                pass
            elif k == "spell_immune":
                u.spell_immune = True
                if v1 > 0:
                    u.apply_perm_buff(0, v1)
            elif k == "reflect":
                u.reflect_flat += v1
            elif k == "on_hit_burn":
                u.on_hit_burn += v1
            elif k == "on_hit_poison":
                u.on_hit_poison += v1
            elif k == "on_hit_bleed":
                u.on_hit_bleed += v1
            elif k == "on_hit_contagion":
                u.on_hit_contagion += max(1, v1)
            elif k == "on_death_regen":
                u.on_death_regen_def += v1
                u.on_death_regen_hp += v2
            elif k == "life_leech":
                u.grant_leech(25)
                if v1 > 0:
                    u.apply_perm_buff(v1, 0)
            elif k == "blood_siphon":
                u.grant_blood_siphon(50)
            elif k == "summon_freeze":
                t = self._best_enemy_unit(side, max_mana=v1)
                if t:
                    self._apply_status(1 - side, t, "freeze", 1, source_side=side)
                    if v2 > 0:
                        self._damage_unit(1 - side, t, v2, source_side=side)
            elif k == "summon_silence":
                t = self._best_enemy_unit(side)
                if t:
                    self._apply_status(1 - side, t, "silence", int(pa.get("dur", 1)), source_side=side)
                    if v1 > 0:
                        self._damage_unit(1 - side, t, v1, source_side=side)
            elif k == "rooted_immune_regen":
                u.status_immune = True
                if v1 > 0:
                    u.apply_perm_buff(0, v1)
                if v2 > 0:
                    u.dmg_reduce_flat += v2
            elif k == "dmg_reduce":
                u.dmg_reduce_flat += max(1, v1)
            elif k == "root_lock":
                t = self._best_enemy_unit(side)
                if t:
                    self._apply_status(1 - side, t, "root", int(pa.get("dur", 1)), source_side=side)
                    if pa.get("silence"):
                        self._apply_status(1 - side, t, "silence", 1, source_side=side)
                    if v1 > 0:
                        self._damage_unit(1 - side, t, v1, source_side=side)
            elif k == "summon_recall_enemy":
                t = self._best_enemy_unit(side, max_mana=v1)
                if t:
                    self._recall_unit(1 - side, t, source_side=side)
                if v2 > 0:
                    u.apply_perm_buff(0, v2)
            elif k == "summon_steal_atk":
                t = self._best_enemy_unit(side)
                if t:
                    t.weakened += v1
                    u.apply_perm_buff(v1, 0)
                    p.telemetry.disruptions_applied += 1
            elif k == "strip_buffs_hit":
                u.strip_buffs_bonus += v1
            elif k == "aura_weaken_opp":
                u.aura_weaken_opp += v1
            elif k == "summon_tax_mana":
                opp.locked_mana_next = min(4, opp.locked_mana_next + 1)
                p.telemetry.disruptions_applied += 1
                if v2 > 0:
                    self._damage_commander(1 - side, v2, source_side=side)
            elif k == "cleanse_heal_aura":
                if pa.get("summon"):
                    for ally in p.board_units():
                        ally.cleanse()
                        p.telemetry.def_healed += ally.heal_def(v1)
                else:
                    u.cleanse_aura_def += v1
            elif k == "turn_heal_aura":
                u.turn_heal_def += v1
                u.turn_heal_hp += v2
            elif k == "status_immune":
                u.status_immune = True
                if v1 > 0:
                    u.apply_perm_buff(0, v1)
            elif k == "skill_conduit":
                u.skill_conduit += max(1, v2)
            elif k == "on_spell_grow":
                u.on_spell_atk += v1
                u.on_spell_def += v2
            elif k == "on_skill_grow":
                u.on_skill_atk += v1
                u.on_skill_def += v2
            elif k == "on_death_grow":
                u.on_death_atk += v1
                u.on_death_def += v2
                u.on_death_dmg += int(pa.get("dmg", 0))
            elif k == "flank_bonus":
                u.flank_atk += v1
            elif k == "pack_aura":
                u.pack_atk += v1
                u.pack_def += v2
            elif k == "adj_buff_summon":
                for adj in (u.slot - 1, u.slot + 1):
                    if 0 <= adj < BOARD_SLOTS and p.board[adj] is not None:
                        p.board[adj].apply_perm_buff(v1, v2)
            elif k == "spell_power_aura":
                u.spell_power += max(1, v1)
            elif k == "bonus_stats_summon":
                u.apply_perm_buff(v1, v2)
            # V2.6 New Passives (18 kinds)
            elif k == "ability_immune":
                u.ability_immune = True
                if v1 > 0:
                    u.apply_perm_buff(0, v1)
            elif k == "spell_intercept":
                u.spell_intercept_dmg = max(4, v1 if v1 > 0 else 10)
            elif k == "burn_enemy_aether_face":
                u.burn_enemy_aether_face = True
            elif k == "strike_lane_and_commander":
                u.strike_lane_and_commander = True
                u.atk_locked = True
            elif k == "all_board_and_commander":
                u.all_board_and_commander = True
                u.atk_locked = True
            elif k == "on_summon_ping_leader":
                u.on_summon_ping_leader += max(1, v1)
            elif k == "on_elem_summon_ping_leader":
                u.on_elem_summon_ping_leader += max(1, v1)
            elif k == "on_tribe_summon_ping_leader":
                u.on_tribe_summon_ping_leader += max(1, v1)
            elif k == "on_elem_summon_ping_opp":
                u.on_elem_summon_ping_opp += max(1, v1)
            elif k == "on_tribe_summon_ping_opp":
                u.on_tribe_summon_ping_opp += max(1, v1)
            elif k == "on_elem_ability_ping_leader":
                u.on_elem_ability_ping_leader += max(1, v1)
            elif k == "on_tribe_ability_ping_leader":
                u.on_tribe_ability_ping_leader += max(1, v1)
            elif k == "aura_tribe_atk_pct":
                u.aura_tribe_atk_pct += max(10, pct if pct > 0 else v1)
            elif k == "aura_elem_atk_pct":
                u.aura_elem_atk_pct += max(10, pct if pct > 0 else v1)
            elif k == "aura_adj_atk":
                u.aura_adj_atk += max(1, v1)
            # V4.2 10 Brand-New Mythic Evolution Passives (supported if cloned/copied directly)
            elif k == "corrode_max_def":
                u.corrode_max_def += max(2, v1)
                dk = str(pa.get("dot_k", ""))
                dv = int(pa.get("dot_v", 0))
                if dk == "poison" and dv > 0:
                    u.on_hit_poison += dv
                elif dk == "burn" and dv > 0:
                    u.on_hit_burn += dv
                elif dk == "bleed" and dv > 0:
                    u.on_hit_bleed += dv
            elif k == "damage_cap_armor":
                u.damage_cap_armor = min(u.damage_cap_armor, v1) if u.damage_cap_armor > 0 else max(6, v1)
            elif k == "overheal_to_shield":
                u.overheal_shield_v1 += max(2, v1)
                u.overheal_ping_v2 += max(2, v2)
            elif k == "savior_sacrifice":
                u.savior_sacrifice_hp = max(u.savior_sacrifice_hp, max(20, v1))
            elif k == "unspent_mana_forge":
                u.unspent_mana_atk += max(1, v1)
                u.unspent_mana_def += max(1, v2)
            elif k == "burn_escalate_aura":
                u.burn_escalate_v += max(2, v1)
            elif k == "kill_chain_explode":
                u.kill_chain_dmg += max(4, v1)
            elif k == "full_def_double":
                u.full_def_double_atk += max(2, v1)
            elif k == "low_hand_frenzy":
                u.low_hand_frenzy_atk += max(2, v1)
                if v2 > 0:
                    u.low_hand_double = True
            elif k == "copy_discount_aura":
                u.copy_disc_atk += max(1, v1)
                u.copy_disc_def += max(2, v2)

            # Optional elemental/tribal rider
            rider = pa.get("rider")
            if rider:
                rk = rider.get("r", "")
                rv = int(rider.get("v", 0))
                if rk == "burn":
                    u.on_hit_burn += rv
                elif rk == "poison":
                    u.on_hit_poison += rv
                elif rk == "cleanse_def":
                    u.cleanse()
                    u.apply_perm_buff(0, rv)
                elif rk == "heal_hp":
                    p.heal_hp(rv)
                elif rk == "ping_opp":
                    t = self._best_enemy_unit(side)
                    if t:
                        self._damage_unit(1 - side, t, rv, source_side=side)
                elif rk == "weaken_opp":
                    t = self._best_enemy_unit(side)
                    if t:
                        t.weakened += rv
                elif rk == "def_reflect":
                    u.apply_perm_buff(0, rv)
                    u.reflect_flat += int(rider.get("v2", 2))
                elif rk == "leech_hp":
                    p.heal_hp(rv)
                elif rk == "evasion":
                    u.evasion_pct += rv
                elif rk == "root_opp":
                    t = self._best_enemy_unit(side)
                    if t:
                        self._apply_status(1 - side, t, "root", 1, source_side=side)
                elif rk == "def_bonus":
                    u.apply_perm_buff(0, rv)

    # ------------------------------------------------------------------
    # Active Skills (Monster Slots 0..5, Skill 0..1)
    # ------------------------------------------------------------------
    def _use_active_skill(self, side: int, slot: int, skill_idx: int, target_slot: int = -1, _is_free_repeat: bool = False) -> None:
        p = self.players[side]
        opp = self.players[1 - side]
        u = p.board[slot]
        if u is None or (u.is_barrier and not u.has_hidden_stance) or u.is_spy or u.is_silenced() or u.frozen > 0 or u.sleep_turns > 0:
            return
        if skill_idx < 0 or skill_idx >= len(u.actives) or skill_idx >= 2:
            return
        cov = p.active_covenant_ops()
        if not _is_free_repeat and cov and int(cov.get("max_1_skill_per_turn", 0)) > 0 and p.leader_all_skills_turn >= int(cov["max_1_skill_per_turn"]):
            return
        max_per_skill = 2 if (u.double_skill_1t or (cov and (cov.get("rew_double_skill") or cov.get("cov_all_skills_usable_twice_turn")))) else 1
        op = u.actives[skill_idx]
        k = op.get("kind", "dmg_single")
        if k in ("arm_stance_a", "arm_stance_b"):
            # V4.2 Same-Turn Lock: once either A or B is armed this turn, both stance buttons lock until next turn!
            if u.skills_used_this_turn >= 1:
                return
            cost = 0 if (not u.hidden_stance_armed_once and int(op.get("cost", 0)) == 0) else max(1, int(op.get("cost", 1)))
        else:
            if not _is_free_repeat:
                if u.skill_locked_turns > 0 or u.berserk_turns > 0 or u.skill_uses_this_turn[skill_idx] >= max_per_skill:
                    return
                if cov and cov.get("self_summon_skill_delay") and u.summoned_turn == self.turn:
                    return
                cost = self._effective_skill_cost(side, u, op)
            else:
                cost = 0
        if cost > p.mana + p.temp_mana:
            return

        # Strict Execution Precondition Guards:
        if k in ("spawn_token", "warrior_call") and p.board_count() >= p.board_limit():
            return
        if k == "revive_board" and (
            (cov and cov.get("ban_self_revive"))
            or p.board_count() >= p.board_limit()
            or not self._has_eligible_grave_card(p.graveyard, int(op.get("cap", 99) or 99), allow_spells=False)
        ):
            return
        if k in ("cleave_enemy", "pull_hook", "aoe_enemy") and opp.board_count() <= 0:
            return
        if k == "mind_control_temp" and (
            p.board_count() >= p.board_limit()
            or not any(
                not eu.stealth and not eu.is_spy and eu.mana <= int(op.get("cap", 99) or 99)
                for eu in opp.board_units()
            )
        ):
            return
        if k == "grave_to_hand" and (
            len(p.hand) >= p.hand_limit()
            or not self._has_eligible_grave_card(p.graveyard, int(op.get("cap", 99) or 99), allow_spells=True)
        ):
            return
        if k == "copy_enemy_hand" and (not opp.hand or len(p.hand) >= p.hand_limit()):
            return
        if k == "copy_ally_to_hand" and (
            len(p.hand) >= p.hand_limit() or not any(not au.is_spy and au.card_id > 0 for au in p.board_units())
        ):
            return
        if k == "copy_enemy_to_hand" and (
            len(p.hand) >= p.hand_limit()
            or not any(not eu.stealth and not eu.is_spy and not eu.is_ability_immune() and eu.card_id > 0 for eu in opp.board_units())
        ):
            return
        if k == "heal_leader" and p.hp >= p.max_hp and int(op.get("v2", 0)) <= 0 and not (u.is_evolving and u.evo_stage < 3):
            return
        if k == "sac_ally_aether" and (
            p.max_mana >= p.mana_cap() or not any(au is not u for au in p.board_units())
        ):
            return
        cov_draw = p.active_covenant_ops()
        if k == "sac_ally_draw2" and (
            (cov_draw and cov_draw.get("ban_self_extra_draw"))
            or p.no_draw_turns > 0
            or len(p.hand) >= p.hand_limit()
            or not any(au is not u for au in p.board_units())
        ):
            return
        if k in ("discard_hand_mana", "discard_hand_2aether") and not p.hand:
            return
        if k == "relocate_self" and (
            u.rooted > 0 or not p.empty_slots()
        ):
            return
        if k == "reposition_ally" and (
            not p.empty_slots()
            or not any(
                au is not u and au.rooted <= 0
                for au in p.board_units()
            )
        ):
            return
        if k == "phantom_boss_clone" and (
            p.board_count() >= p.board_limit()
            or not any(not eu.stealth and not eu.is_spy for eu in opp.board_units())
        ):
            return
        if k == "suicide_phoenix_revive" and (
            (cov and cov.get("ban_self_revive"))
            or p.board_count() >= p.board_limit()
            or not self._has_eligible_grave_card(p.graveyard, int(op.get("cap", 6) or 6), allow_spells=False)
        ):
            return
        if k.startswith("evo_") and not _evo.evo_can_use_active(self, side, u, op):
            return
        if k.startswith("mon_") and not _mon.mon_can_use_active(self, side, u, op):
            return
        if k.startswith("tr_"):
            from . import tribe_mechanics as _tr
            if not _tr.tr_can_use_active(self, side, u, op):
                return

        self._spend_mana(side, cost)
        # V4.2 Fast path for Secret Dual-Stance arming (never triggers enemy active-skill traps!)
        if k in ("arm_stance_a", "arm_stance_b"):
            # Immediately lock BOTH stance buttons for the remainder of this turn (no same-turn undo/flip!)
            u.skill_uses_this_turn[0] = max(u.skill_uses_this_turn[0], max_per_skill)
            if len(u.skill_uses_this_turn) > 1:
                u.skill_uses_this_turn[1] = max(u.skill_uses_this_turn[1], max_per_skill)
            u.skills_used_this_turn += 1
            u.skills_used_total += 1
            _mon.mon_on_manual_skill_pre(self, side, u)
            u.had_impact = True
            if u.first_impact_turn < 0:
                u.first_impact_turn = self.turn
            _new_hs_mode = 1 if k == "arm_stance_a" else 2
            _hs_st = p.telemetry.hs_card_stats.get(u.card_id)
            if _hs_st is None:
                _hs_st = [0, 0, 0, 0, 0]  # [arm_a, arm_b, trig_a, trig_b, switches]
                p.telemetry.hs_card_stats[u.card_id] = _hs_st
            if _new_hs_mode == 1:
                _hs_st[0] += 1
            else:
                _hs_st[1] += 1
            if u.hidden_stance_last_mode in (1, 2) and u.hidden_stance_last_mode != _new_hs_mode:
                _hs_st[4] += 1
            u.hidden_stance_last_mode = _new_hs_mode
            u.hidden_stance_mode = _new_hs_mode
            u.hidden_stance_id = int(op.get("stance_id", u.hidden_stance_id))
            u.hidden_stance_v1 = int(op.get("v1", u.hidden_stance_v1))
            u.hidden_stance_v2 = int(op.get("v2", u.hidden_stance_v2))
            u.hidden_stance_armed_once = True
            p.telemetry.actives_used += 1
            p.telemetry.si_total_decisions += 1
            p.telemetry.si_reactive_decisions += 1
            if cost > 0:
                p.telemetry.re_mana_spent_skills += cost
                p.telemetry.re_mana_defense += cost
            self._add_highlight(side, f"HiddenStance_Armed")
            return

        # V4.2 Hidden Stance Interception on Enemy Active Skill (HS-02B Absorb / HS-07B Deflect / HS-08A Silence!)
        _hs_tgt_u = opp.board[target_slot] if (0 <= target_slot < BOARD_SLOTS and get_active_target_side(k) == "enemy") else None
        if self._trigger_hidden_stances(1 - side, "active_skill", caster=u, target_unit=_hs_tgt_u, skill_kind=k):
            u.skill_uses_this_turn[skill_idx] += 1
            u.skills_used_this_turn += 1
            u.skills_used_total += 1
            _mon.mon_on_manual_skill_pre(self, side, u)
            p.telemetry.actives_used += 1
            return
        if self.done or u.deff <= 0 or p.board[slot] is not u:
            return
        # V4.5 Leader #44 SF: Leader Spirit deals damage ONCE when opponent activates a monster skill
        if self._leader_aura_on(1 - side) and opp.leader_ops:
            _osp_sk = opp.leader_ops.get("sf_passive") or {}
            if _osp_sk.get("kind") == "sf_on_opp_skill_ping_leader" and any(self._unit_matches_leader_sf(1 - side, eu) for eu in opp.board_units()):
                self._damage_commander(side, int(_osp_sk.get("v1", 4)), source_side=1 - side)
                if self.done or u.deff <= 0 or p.board[slot] is not u:
                    return
        # V4.3 Covenant Active Skill Tax (both_skill_self_dmg & opp_skill_self_dmg)
        _sk_cov_dmg = self._world_cov_sum("both_skill_self_dmg")
        _opp_sk_cov = opp.active_covenant_ops()
        if _opp_sk_cov:
            _sk_cov_dmg += int(_opp_sk_cov.get("opp_skill_self_dmg", 0))
        if _sk_cov_dmg > 0:
            self._damage_commander(side, _sk_cov_dmg, source_side=-1)
            if self.done:
                return
        _self_sk_cov = p.active_covenant_ops()
        if not _is_free_repeat and _self_sk_cov:
            if int(_self_sk_cov.get("self_hp_on_spell_skill", 0)) > 0:
                self._damage_commander(side, int(_self_sk_cov["self_hp_on_spell_skill"]), source_side=-1)
                if self.done:
                    return
            if int(_self_sk_cov.get("self_hp_on_skill_use", 0)) > 0:
                self._damage_commander(side, int(_self_sk_cov["self_hp_on_skill_use"]), source_side=-1)
                if self.done:
                    return
            if _self_sk_cov.get("self_skill_user_skip_attack"):
                u.can_attack = False
            if int(_self_sk_cov.get("self_skill_costs_2_def", 0)) > 0:
                self._damage_unit(side, u, int(_self_sk_cov["self_skill_costs_2_def"]), source_side=-1)
                if u.deff <= 0 or self.done:
                    return
        p.telemetry.si_total_decisions += 1
        _sk_re2 = str(op.get("kind", ""))
        _is_def_sk = _sk_re2 in (
            "heal_leader", "buff_ally", "aoe_ally", "buff_center",
            "recall_ally", "recall_enemy", "discount_hand_spells",
            "flip_enemy_stats", "relocate_self", "reposition_ally", "ally_atk_to_def",
        ) or bool(op.get("cleanse") or op.get("taunt")) or (op.get("fx") in ("freeze", "silence", "weaken"))
        if _is_def_sk:
            p.telemetry.si_reactive_decisions += 1
        if cost > 0:
            p.telemetry.re_mana_spent_skills += cost
            if _is_def_sk:
                p.telemetry.re_mana_defense += cost
            else:
                p.telemetry.re_mana_offense += cost
        if not _is_free_repeat:
            u.skill_uses_this_turn[skill_idx] += 1
            u.skills_used_this_turn += 1
            u.skills_used_total += 1
            _mon.mon_on_manual_skill_pre(self, side, u)
            u.next_skill_cost1 = False
            u._tr_de_next_skill_disc = 0
            p.next_skill_disc_1t = 0
            p._evo_next_skill_disc = 0
            if getattr(p, "_evo_next_tribe_skill_disc", None) and u.tribe in p._evo_next_tribe_skill_disc:
                p._evo_next_tribe_skill_disc[u.tribe] = 0
            if u.tribe == 1 and int(getattr(p, "_evo_first_mage_disc", 0)) > 0:
                p._evo_first_mage_disc = 0
            p.leader_all_skills_turn += 1
            if p.skill_mana_refund_rem > 0:
                p.skill_mana_refund_rem -= 1
                p.temp_mana += 1
            if _self_sk_cov:
                if int(_self_sk_cov.get("cov_first_skill_turn_refund_1m", 0)) > 0 and p.leader_all_skills_turn == 1:
                    p.temp_mana += int(_self_sk_cov["cov_first_skill_turn_refund_1m"])
                if _self_sk_cov.get("cov_first_skill_silence_immune_1r") and p.leader_all_skills_turn == 1:
                    u.ability_immune_turns = max(u.ability_immune_turns, 1)
                _e2s = int(_self_sk_cov.get("cov_every_2_skills_draw1_and_1m", 0))
                if _e2s > 0 and p.leader_all_skills_turn % _e2s == 0:
                    if p.no_draw_turns <= 0 and not _self_sk_cov.get("ban_self_extra_draw"):
                        self._draw_card(side, check_deckout=False)
                    p.temp_mana += 1
                if int(_self_sk_cov.get("cov_all_skills_cost_1_and_12_face", 0)) > 0 and not self.done:
                    self._damage_commander(1 - side, int(_self_sk_cov["cov_all_skills_cost_1_and_12_face"]), source_side=side)
                    if self.done:
                        return
        if self._leader_aura_on(side) and p.leader_ops:
            _tp_skx = p.leader_ops.get("tribe_passive") or {}
            _sp_skx = p.leader_ops.get("sf_passive") or {}
            _is_tr_sk = self._unit_matches_leader(side, u)
            _is_sf_sk = self._unit_matches_leader_sf(side, u)
            if _is_tr_sk:
                p.leader_tribe_skills_turn += 1
                if _tp_skx.get("kind") == "tribe_skill_use_draw_once" and p.leader_skill_draw_turn != self.turn:
                    _cov_skd2 = p.active_covenant_ops()
                    if p.no_draw_turns <= 0 and not (_cov_skd2 and _cov_skd2.get("ban_self_extra_draw")):
                        p.leader_skill_draw_turn = self.turn
                        self._draw_card(side, check_deckout=False)
                elif _tp_skx.get("kind") == "tribe_skill_use_refund_mana_once" and p.leader_skill_mana_ref_turn != self.turn:
                    p.leader_skill_mana_ref_turn = self.turn
                    p.temp_mana += int(_tp_skx.get("v1", 1))
            if _tp_skx.get("kind") == "second_skill_turn_allies_perm_atk_def" and p.leader_all_skills_turn == 2 and p.leader_2nd_skill_buff_turn != self.turn and self._has_matching_tribe_ally(side):
                p.leader_2nd_skill_buff_turn = self.turn
                b2a, b2d = int(_tp_skx.get("v1", 2)), int(_tp_skx.get("v2", 2))
                for au in p.board_units():
                    au.apply_perm_buff(b2a, b2d)
            if _is_sf_sk:
                if _sp_skx.get("kind") == "sf_skill_use_self_def_and_leader_heal_once" and p.leader_sf_skill_def_heal_turn != self.turn:
                    p.leader_sf_skill_def_heal_turn = self.turn
                    u.apply_perm_buff(0, int(_sp_skx.get("v1", 2)))
                    self._heal_commander_with_hooks(side, int(_sp_skx.get("v2", 6)))
                elif _sp_skx.get("kind") == "sf_first_skill_recast_once" and p.leader_sf_recast_turn != self.turn:
                    p.leader_sf_recast_turn = self.turn
                    u.skill_uses_this_turn[skill_idx] = max(0, u.skill_uses_this_turn[skill_idx] - 1)
                elif _sp_skx.get("kind") == "sf_skill_use_weaken_strongest_opp_once" and p.leader_sf_skill_weaken_turn != self.turn:
                    eus_w = [eu for eu in opp.board_units() if not eu.is_spy and not eu.is_barrier and eu.deff > 0]
                    if eus_w:
                        p.leader_sf_skill_weaken_turn = self.turn
                        st_ew = max(eus_w, key=lambda x: (x.atk, x.deff))
                        st_ew.atk = max(0, st_ew.atk - int(_sp_skx.get("v1", 2)))
                elif _sp_skx.get("kind") == "sf_skill_use_next_summon_disc_once" and p.leader_sf_next_summon_disc_turn != self.turn:
                    p.leader_sf_next_summon_disc_turn = self.turn
                    p.leader_sf_next_summon_disc = max(p.leader_sf_next_summon_disc, int(_sp_skx.get("v1", 1)))
                elif _sp_skx.get("kind") == "sf_skill_use_self_perm_atk_def_once" and p.leader_sf_skill_self_buff_turn != self.turn:
                    p.leader_sf_skill_self_buff_turn = self.turn
                    u.apply_perm_buff(int(_sp_skx.get("v1", 2)), int(_sp_skx.get("v2", 2)))
        u.had_impact = True
        if u.first_impact_turn < 0:
            u.first_impact_turn = self.turn
        p.telemetry.actives_used += 1
        self._pace_turn_skills += 1
        if self._pace_first_defense == 0:
            sk_k = str(op.get("kind", ""))
            if sk_k in ("heal_leader", "buff_ally", "aoe_ally", "recall_ally", "recall_enemy") or op.get("cleanse") or op.get("taunt") or op.get("fx") in ("freeze", "silence", "weaken"):
                self._pace_first_defense = self.turn
        self._active_skill_caster = u
        self._dmg_cause = "active"
        _sk_dmg_before = p.telemetry.cq_skill_dmg_total
        _sk_dm0 = p.telemetry.dmg_to_monsters
        _sk_df0 = p.telemetry.dmg_to_face
        _sk_hl0 = p.telemetry.hp_healed + p.telemetry.def_healed
        _sk_kl0 = p.telemetry.monsters_killed
        _sk_ds0 = p.telemetry.disruptions_applied
        _sk_ut0 = (
            p.telemetry.cards_drawn + p.telemetry.tokens_spawned
            + p.telemetry.clones_made + p.telemetry.revives_done + p.telemetry.grave_returns
        )
        _sk_ae0 = p.max_mana
        _sk_tm0 = p.temp_mana
        _sk_base_cost = int(op.get("cost", 0))
        _sk_kind_key = str(op.get("kind", "dmg_single"))
        _sk_is_buff = _sk_kind_key in (
            "aoe_ally", "buff_ally", "buff_center", "def_to_atk",
            "ally_atk_to_def", "absorb_ally_atk", "devour_3",
            "grant_double_strike", "double_skill_1t", "mirror_enemy_exact",
        )
        _sk_stats0 = sum(au.atk + au.deff for au in p.board_units()) if _sk_is_buff else 0

        # Trigger on-skill passives (including V2.6 Element/Tribe Ability Commander Pings)
        for ally in list(p.board_units()):
            if ally.is_silenced() or self.done:
                continue
            if ally.on_skill_atk > 0 or ally.on_skill_def > 0:
                ally.apply_perm_buff(ally.on_skill_atk, ally.on_skill_def)
            if ally.on_elem_ability_ping_leader > 0 and ally.element >= 0 and ally.element == u.element:
                self._damage_commander(1 - side, ally.on_elem_ability_ping_leader, source_side=side)
                p.telemetry.mp_passive_triggers += 1
            if ally.on_tribe_ability_ping_leader > 0 and (u.chameleon or (ally.tribe >= 0 and ally.tribe == u.tribe)):
                self._damage_commander(1 - side, ally.on_tribe_ability_ping_leader, source_side=side)
                p.telemetry.mp_passive_triggers += 1

        bonus = self._effective_skill_power_bonus(side, u)
        k = op.get("kind", "dmg_single")
        v1 = int(op.get("v1", 0))
        v2 = int(op.get("v2", 0))
        if self._leader_aura_on(side) and p.leader_ops and self._unit_matches_leader(side, u):
            _tp_amp = p.leader_ops.get("tribe_passive") or {}
            if _tp_amp.get("kind") == "tribe_skill_buff_heal_amp":
                amp_v = int(_tp_amp.get("v1", 2))
                if k in ("heal_leader", "buff_ally", "aoe_ally", "buff_center", "heal_ally", "heal_self", "heal_all_allies"):
                    if v1 > 0:
                        v1 += amp_v
                    if v2 > 0:
                        v2 += amp_v
        if _self_sk_cov and int(_self_sk_cov.get("cov_skill_power_plus_50pct", 0)) > 0:
            _skp_pct = int(_self_sk_cov["cov_skill_power_plus_50pct"])
            if v1 > 0:
                v1 += max(1, pct_of(v1, _skp_pct))
            if v2 > 0:
                v2 += max(1, pct_of(v2, _skp_pct))

        if k == "warrior_call":
            self._exec_warrior_call(side, op)
        elif k == "devour_3":
            max_c = int(op.get("max_cost", 3) or 3)
            target_info = self._find_devour_target(side, u, max_cost=max_c, target_slot=target_slot)
            if target_info is not None:
                t_side, t_unit = target_info
                pct = int(op.get("pct", 50))
                g_atk = 0 if t_unit.is_barrier else pct_of(t_unit.atk, pct)
                g_def = pct_of(t_unit.deff, pct)
                self._destroy_unit(t_side, t_unit, killer_side=side)
                u.apply_perm_buff(g_atk, g_def)
        elif k == "pull_hook":
            self._exec_pull_hook(side, u.slot, dmg=v1 + bonus, victim_slot=target_slot)
        elif k == "shifting_curse":
            t = self._pick_enemy_target(side, target_slot) if target_slot >= 0 else self._best_enemy_unit(side)
            if t:
                t.shifting_curse_dmg = max(1, t.mana)
                t.shifting_curse_enemy_only = bool(op.get("enemy_only", True))
                p.telemetry.disruptions_applied += 1
        elif k == "contagion_shot":
            t = self._pick_enemy_target(side, target_slot) if target_slot >= 0 else self._best_enemy_unit(side)
            if t and not t.is_barrier:
                self._apply_status(1 - side, t, "contagion", 4, source_side=side)
        elif k == "vuln_shot":
            t = self._pick_enemy_target(side, target_slot) if target_slot >= 0 else self._best_enemy_unit(side)
            if t:
                if v1 + bonus > 0:
                    self._damage_unit(1 - side, t, v1 + bonus, source_side=side)
                if t.deff > 0:
                    t.vulnerable_turns = max(t.vulnerable_turns, max(1, int(op.get("dur", 2))))
                    self._rec_status(side, "vulnerable", applied=1)
        elif k == "mind_control_temp":
            mc_cap = int(op.get("cap", 99) or 99)
            t = self._pick_enemy_target(side, target_slot, max_mana=mc_cap) if target_slot >= 0 else self._best_enemy_unit(side, max_mana=mc_cap)
            empties = p.empty_slots()
            if t and empties and p.board_count() < p.board_limit():
                opp.board[t.slot] = None
                ns = empties[0]
                t.owner = side
                t.slot = ns
                t.temp_mc_orig_owner = 1 - side
                t.can_attack = t.can_ever_attack()
                t.apply_temp_buff(v1, 0)
                p.board[ns] = t
                p.telemetry.disruptions_applied += 1
                p.telemetry.clones_made += 1
        elif k == "double_skill_1t":
            ally = self._pick_ally_target(side, target_slot, non_barrier=True) if target_slot >= 0 else (self._best_ally_unit(side, exclude=u, non_barrier=True) or u)
            if ally is None:
                ally = u
            ally.double_skill_1t = True
            p.skill_bonus_temp += max(0, v1)
        elif k == "grant_double_strike":
            ally = self._pick_ally_target(side, target_slot, non_barrier=True) if target_slot >= 0 else (self._best_ally_unit(side, non_barrier=True) or u)
            if ally is None:
                ally = u
            ally.double_strike_temp = True
            ally.apply_temp_buff(v1, 0)
        elif k == "recall_ally":
            ally = self._pick_ally_target(side, target_slot, exclude=u) if target_slot >= 0 else self._best_ally_unit(side, exclude=u)
            if ally:
                if self._recall_unit(side, ally, source_side=side):
                    if v1 > 0:
                        p.heal_hp(v1)
                    if op.get("mana", 0) > 0:
                        p.temp_mana += int(op["mana"])
        elif k == "recall_enemy":
            rc_cap = int(op.get("cap", 99) or 99)
            t = self._pick_enemy_target(side, target_slot, max_mana=rc_cap) if target_slot >= 0 else self._best_enemy_unit(side, max_mana=rc_cap)
            if t:
                if v1 > 0:
                    self._damage_unit(1 - side, t, v1 + bonus, source_side=side)
                if t.deff > 0:
                    self._recall_unit(1 - side, t, source_side=side)
        elif k == "aoe_enemy":
            dmg = max(1, v1 + bonus)
            fx = op.get("fx", "")
            dur = int(op.get("dur", 1))
            wk = int(op.get("weaken", 0))
            for eu in list(opp.board_units()):
                dealt = self._damage_unit(1 - side, eu, dmg, source_side=side, is_aoe=True)
                if op.get("leech", 0) > 0 and dealt > 0:
                    p.heal_hp(dealt)
                if fx and eu.deff > 0:
                    self._apply_status(1 - side, eu, fx, v2 if fx in ("burn", "poison", "bleed", "weaken") else dur, source_side=side)
                if wk > 0 and eu.deff > 0:
                    self._apply_status(1 - side, eu, "weaken", wk, source_side=side)
            if op.get("cleanse"):
                u.cleanse()
        elif k == "cleave_enemy":
            t = self._pick_enemy_target(side, target_slot) if target_slot >= 0 else self._best_enemy_unit(side)
            if t:
                dmg = max(1, v1 + bonus)
                fx = op.get("fx", "")
                for sl in (t.slot - 1, t.slot, t.slot + 1):
                    if 0 <= sl < BOARD_SLOTS and opp.board[sl] is not None:
                        eu = opp.board[sl]
                        hd = dmg if sl == t.slot else max(1, dmg // 2)
                        self._damage_unit(1 - side, eu, hd, source_side=side, is_aoe=True)
                        if fx and eu.deff > 0:
                            self._apply_status(1 - side, eu, fx, v2, source_side=side)
                if op.get("heal_hp", 0) > 0:
                    p.heal_hp(int(op["heal_hp"]))
                if op.get("self_def", 0) > 0:
                    u.apply_perm_buff(0, int(op["self_def"]))
        elif k == "aoe_ally":
            for au in p.board_units():
                au.apply_perm_buff(int(op.get("atk", 0)), int(op.get("deff", 0)) + (bonus if op.get("deff", 0) > 0 else 0))
                if op.get("cleanse"):
                    au.cleanse()
                if op.get("haste") and au.can_ever_attack():
                    au.haste = True
                    au.can_attack = True
                if op.get("reflect", 0) > 0:
                    au.reflect_flat += int(op["reflect"])
                if op.get("ev", 0) > 0:
                    au.evasion_pct += int(op["ev"])
                if op.get("leech", 0) > 0:
                    au.grant_leech(25)
                if op.get("imm"):
                    au.status_immune = True
            if op.get("hp", 0) > 0:
                p.heal_hp(int(op["hp"]) + bonus)
        elif k == "buff_ally":
            au = self._pick_ally_target(side, target_slot) if target_slot >= 0 else (self._best_ally_unit(side) or u)
            if au is None:
                au = u
            au.apply_perm_buff(int(op.get("atk", 0)), int(op.get("deff", 0)) + (bonus if op.get("deff", 0) > 0 else 0))
            if op.get("cleanse"):
                au.cleanse()
            if op.get("haste") and au.can_ever_attack():
                au.haste = True
                au.can_attack = True
            if op.get("taunt"):
                au.taunt = True
            if op.get("stealth"):
                au.stealth = True
            if op.get("imm"):
                au.status_immune = True
            if op.get("reflect", 0) > 0:
                au.reflect_flat += int(op["reflect"])
            if op.get("ev", 0) > 0:
                au.evasion_pct += int(op["ev"])
            if op.get("leech", 0) > 0:
                au.grant_leech(25)
            if op.get("self_dmg", 0) > 0:
                self._damage_commander(side, int(op["self_dmg"]), source_side=-1)
        elif k == "revive_board":
            self._revive_from_grave(side, cap=int(op.get("cap", 99)), count=1, bonus_atk=v1)
        elif k == "grave_to_hand":
            self._grave_to_hand(side, count=1, disc=1, cap=int(op.get("cap", 99)))
        elif k == "spawn_token":
            sid = int(op.get("spawn_id", 0))
            for _ in range(int(op.get("count", 1))):
                self._spawn_token(side, v1, v2, name="Summoned Token", haste=bool(op.get("haste")), spawn_id=sid)
        elif k == "gain_temp_mana":
            p.temp_mana += max(1, v1)
            if v2 > 0:
                p.heal_hp(v2)
        elif k == "drain_enemy_mana":
            opp.locked_mana_next = min(4, opp.locked_mana_next + max(1, v1))
            p.telemetry.disruptions_applied += max(1, v1)
            if v2 > 0:
                self._damage_commander(1 - side, v2 + bonus, source_side=side)
        elif k == "detonate_dots":
            self._detonate_dots(side, mult=1, extra_dmg=v1 + bonus)
        elif k == "copy_enemy_hand":
            if opp.hand:
                chosen = self.rng.choice(opp.hand)
                p.add_to_hand(chosen.card_id, cost_mod=-1)
                p.telemetry.clones_made += 1
            if v1 > 0:
                u.apply_perm_buff(0, v1)
        elif k == "heal_leader":
            self._heal_commander_with_hooks(side, v1 + bonus)
            if v2 > 0:
                u.apply_perm_buff(0, v2)
            if op.get("cleanse"):
                u.cleanse()
        elif k == "dmg_leader":
            self._damage_commander(1 - side, max(1, v1 + bonus), source_side=side)
            if op.get("heal", 0) > 0:
                p.heal_hp(int(op["heal"]))
            if op.get("weaken", 0) > 0:
                t_wk = self._best_enemy_unit(side)
                if t_wk is not None:
                    self._apply_status(1 - side, t_wk, "weaken", int(op["weaken"]), source_side=side)
            if op.get("double_burn"):
                for eu in opp.board_units():
                    if eu.burn > 0:
                        eu.burn = min(30, eu.burn * 2)
        elif k == "discount_hand_spells":
            for hc in p.hand:
                if self.db.get(hc.card_id).type == "spell":
                    hc.cost_mod = max(-4, hc.cost_mod - 1)
            if v2 > 0:
                p.heal_hp(v2)
        elif k == "buff_center":
            for cs in CENTER_SLOTS:
                if p.board[cs] is not None:
                    p.board[cs].apply_perm_buff(0, v1)
            if v2 > 0:
                p.heal_hp(v2 + bonus)
        elif k == "absorb_ally_atk":
            p.telemetry.mf_new15_uses += 1
            if not u.atk_locked:
                cap_a = max(1, int(op.get("cap", 14)))
                total_a = sum(
                    self._effective_atk(side, au)
                    for au in p.board_units()
                    if au is not u and not au.is_barrier and not au.is_spy
                )
                gain = min(cap_a, max(0, total_a))
                if gain > 0:
                    u.apply_temp_buff(gain, 0)
        elif k == "def_to_atk":
            p.telemetry.mf_new15_uses += 1
            if not u.atk_locked:
                req = max(1, v1 if v1 > 0 else 4)
                avail_d = max(0, u.deff - 2)
                want = min(req, avail_d)
                if want > 0:
                    gained_a, _ = u.apply_perm_buff(want, 0)
                    if gained_a > 0:
                        u.deff = max(1, u.deff - gained_a)
                        u.max_def = max(u.deff, u.max_def - gained_a)
        elif k == "flip_enemy_stats":
            p.telemetry.mf_new15_uses += 1
            t = None
            if 0 <= target_slot < BOARD_SLOTS:
                cand_t = opp.board[target_slot]
                if cand_t is not None and not cand_t.is_barrier and not cand_t.is_spy and not cand_t.atk_locked and not cand_t.spell_immune and not cand_t.stealth:
                    t = cand_t
            if t is None:
                cands = [
                    eu for eu in opp.board_units()
                    if not eu.is_barrier and not eu.is_spy and not eu.atk_locked and not eu.spell_immune and not eu.stealth
                ]
                if cands:
                    cands.sort(key=lambda eu: (abs(eu.atk - eu.deff) + eu.atk, eu.deff), reverse=True)
                    t = cands[0]
            if t is not None:
                old_a, old_d = max(0, t.atk), max(1, t.deff)
                t.atk = old_d
                t.deff = max(1, old_a)
                t.max_def = max(t.max_def, t.deff)
                p.telemetry.disruptions_applied += 1
        elif k == "sac_ally_draw2":
            p.telemetry.mf_new15_uses += 1
            sac_u = self._pick_ally_target(side, target_slot, exclude=u) if target_slot >= 0 else None
            if sac_u is None:
                others = [au for au in p.board_units() if au is not u]
                if others:
                    others.sort(key=lambda au: (0 if au.is_token else 1, au.atk + au.deff))
                    sac_u = others[0]
            if sac_u is not None:
                self._destroy_unit(side, sac_u, killer_side=side)
                draw_cnt = max(1, v1 if v1 > 0 else 2)
                ban_xd_s = bool(cov and cov.get("ban_self_extra_draw"))
                if not ban_xd_s and p.no_draw_turns <= 0:
                    for _ in range(draw_cnt):
                        if len(p.hand) < p.hand_limit():
                            self._draw_card(side, check_deckout=False)
        elif k == "sac_ally_aether":
            p.telemetry.mf_new15_uses += 1
            sac_u = self._pick_ally_target(side, target_slot, exclude=u) if target_slot >= 0 else None
            if sac_u is None:
                others = [au for au in p.board_units() if au is not u]
                if others:
                    others.sort(key=lambda au: (0 if au.is_token else 1, au.atk + au.deff))
                    sac_u = others[0]
            if sac_u is not None:
                self._destroy_unit(side, sac_u, killer_side=side)
                if p.max_mana < p.mana_cap():
                    p.max_mana = min(p.mana_cap(), p.max_mana + max(1, v1 if v1 > 0 else 1))
                    if p.max_mana >= min(10, p.mana_cap()) and p.telemetry.re_reach_cap_turn == 0:
                        p.telemetry.re_reach_cap_turn = self.turn
                p.mana += 1
        elif k == "mirror_enemy_exact":
            p.telemetry.mf_new15_uses += 1
            src = None
            if 0 <= target_slot < BOARD_SLOTS:
                cand_m = opp.board[target_slot]
                if cand_m is not None and not cand_m.is_barrier and not cand_m.is_spy and not cand_m.stealth:
                    src = cand_m
            if src is None:
                cands = [
                    eu for eu in opp.board_units()
                    if not eu.is_barrier and not eu.is_spy and not eu.stealth
                ]
                if cands:
                    cands.sort(key=lambda eu: (eu.atk + eu.deff, eu.mana), reverse=True)
                    src = cands[0]
            if src is not None:
                u.card_id = src.card_id
                u.name = src.name
                u.element = src.element
                u.tribe = src.tribe
                u.playstyle = src.playstyle
                u.role = src.role
                u.tier = src.tier
                u.mana = src.mana
                u.is_all_attack = src.is_all_attack
                u.atk_locked = src.atk_locked
                u.base_atk = src.base_atk
                u.base_def = src.base_def
                u.atk = src.atk
                u.deff = max(1, src.deff)
                u.max_def = max(u.deff, src.max_def)
                u.perm_atk_buff = src.perm_atk_buff
                u.perm_def_buff = src.perm_def_buff
                u.temp_atk_buff = 0
                u.temp_def_buff = 0
                u.leader_def_applied = 0
                u.passives = [dict(pa) for pa in src.passives]
                u.actives = [dict(ac) for ac in src.actives]
                u.taunt = src.taunt
                u.haste = src.haste
                u.double_strike = src.double_strike
                u.evasion_pct = src.evasion_pct
                u.life_leech_pct = src.life_leech_pct
                u.blood_siphon_pct = src.blood_siphon_pct
                u.reflect_flat = src.reflect_flat
                u.reflect_pct = src.reflect_pct
                u.cleave_pct = src.cleave_pct
                u.bypass_pct = src.bypass_pct
                u.spell_immune = src.spell_immune
                u.status_immune = src.status_immune
                u.enrage_atk = src.enrage_atk
                u.enrage_reflect = src.enrage_reflect
                u.undying_ready = src.undying_ready and not u.undying_used
                u.chameleon = src.chameleon
                u.lone_wolf_atk = src.lone_wolf_atk
                u.lone_wolf_def = src.lone_wolf_def
                u.open_lane_atk = src.open_lane_atk
                u.flank_atk = src.flank_atk
                u.pack_atk = src.pack_atk
                u.pack_def = src.pack_def
                u.skill_conduit = src.skill_conduit
                u.spell_power = src.spell_power
                u.cost_discount_mode = src.cost_discount_mode
                u.grave_scale_atk = src.grave_scale_atk
                u.grave_scale_def = src.grave_scale_def
                u.aura_weaken_opp = src.aura_weaken_opp
                u.on_spell_atk = src.on_spell_atk
                u.on_spell_def = src.on_spell_def
                u.on_skill_atk = src.on_skill_atk
                u.on_skill_def = src.on_skill_def
                u.on_death_atk = src.on_death_atk
                u.on_death_def = src.on_death_def
                u.on_death_dmg = src.on_death_dmg
                u.on_death_regen_def = src.on_death_regen_def
                u.on_death_regen_hp = src.on_death_regen_hp
                u.on_hit_burn = src.on_hit_burn
                u.on_hit_poison = src.on_hit_poison
                u.on_hit_bleed = src.on_hit_bleed
                u.strip_buffs_bonus = src.strip_buffs_bonus
                u.turn_heal_def = src.turn_heal_def
                u.turn_heal_hp = src.turn_heal_hp
                u.cleanse_aura_def = src.cleanse_aura_def
                u.dmg_reduce_flat = src.dmg_reduce_flat
                u.spell_ping_dmg = src.spell_ping_dmg
                u.steal_aether_face = src.steal_aether_face
                u.can_attack = u.can_ever_attack() and (u.can_attack or u.haste)
                # Lock copied active skills for remainder of this turn (prevents infinite copy loops)
                u.skill_uses_this_turn = [2, 2]
                self._sync_leader_def_aura(side)
                p.telemetry.clones_made += 1
        elif k == "discard_hand_mana":
            p.telemetry.mf_new15_uses += 1
            if p.hand:
                cheapest_i = min(range(len(p.hand)), key=lambda idx: self.db.get(p.hand[idx].card_id).mana)
                hc = p.hand.pop(cheapest_i)
                p.graveyard.append(hc.card_id)
                p.temp_mana += max(2, v1 if v1 > 0 else 3)
        elif k == "discard_hand_2aether":
            p.telemetry.mf_new15_uses += 1
            if p.hand:
                cheapest_i = min(range(len(p.hand)), key=lambda idx: self.db.get(p.hand[idx].card_id).mana)
                hc = p.hand.pop(cheapest_i)
                p.graveyard.append(hc.card_id)
                gain_ae = max(1, v1 if v1 > 0 else 2)
                if p.max_mana < p.mana_cap():
                    p.max_mana = min(p.mana_cap(), p.max_mana + gain_ae)
                    if p.max_mana >= min(10, p.mana_cap()) and p.telemetry.re_reach_cap_turn == 0:
                        p.telemetry.re_reach_cap_turn = self.turn
                p.mana += max(0, v2 if v2 > 0 else 1)
        elif k == "dmg_face_aether":
            p.telemetry.mf_new15_uses += 1
            dmg_ae = max(1, p.max_mana + bonus)
            self._damage_commander(1 - side, dmg_ae, source_side=side)
        elif k == "relocate_self":
            p.telemetry.mf_new15_uses += 1
            empties = p.empty_slots()
            if empties and u.rooted <= 0:
                u_eff = self._effective_atk(side, u)
                open_lanes = [sl for sl in empties if opp.board[sl] is None]
                block_lanes = [sl for sl in empties if opp.board[sl] is not None and not opp.board[sl].is_barrier]
                if u_eff >= u.deff and open_lanes:
                    dst = open_lanes[0]
                elif block_lanes:
                    block_lanes.sort(key=lambda sl: self._effective_atk(1 - side, opp.board[sl]), reverse=True)
                    dst = block_lanes[0]
                else:
                    dst = empties[0]
                p.board[u.slot] = None
                u.slot = dst
                p.board[dst] = u
                p.telemetry.mf_lane_moves += 1
                _evo.evo_on_relocate(self, side, u)
                _bar.bar_on_relocate(self, side, u)
            _mon.mon_on_relocate(self, side, u)
        elif k == "reposition_ally":
            p.telemetry.mf_new15_uses += 1
            empties = p.empty_slots()
            ally = None
            if 0 <= target_slot < BOARD_SLOTS:
                cand_r = p.board[target_slot]
                if cand_r is not None and cand_r is not u and cand_r.rooted <= 0:
                    ally = cand_r
            if ally is None:
                movables = [au for au in p.board_units() if au is not u and au.rooted <= 0]
                if movables:
                    movables.sort(key=lambda au: (1 if opp.board[au.slot] is not None else 0, -(au.deff + au.atk)))
                    ally = movables[0]
            if empties and ally is not None:
                if len(empties) == 1:
                    dst = empties[0]
                    p.board[ally.slot] = None
                    ally.slot = dst
                    p.board[dst] = ally
                    p.telemetry.mf_lane_moves += 1
                else:
                    # Two-step AllyToEmptySlot choice: Master Fighter picks exact destination empty slot!
                    self.begin_pending_choice(
                        side=side,
                        kind="reposition_ally",
                        choice_space="board_slot",
                        valid_indices=list(empties),
                        remaining=1,
                        picked=[ally.slot],
                        payload={"ally_slot": ally.slot},
                    )
        elif k == "ally_atk_to_def":
            p.telemetry.mf_new15_uses += 1
            ally = None
            if 0 <= target_slot < BOARD_SLOTS:
                cand_a = p.board[target_slot]
                if cand_a is not None and cand_a is not u and not cand_a.is_barrier and not cand_a.is_spy and not cand_a.atk_locked and cand_a.atk > 0:
                    ally = cand_a
            if ally is None:
                cands = [
                    au for au in p.board_units()
                    if au is not u and not au.is_barrier and not au.is_spy and not au.atk_locked and au.atk > 0
                ]
                if cands:
                    cands.sort(key=lambda au: (au.atk, -au.deff), reverse=True)
                    ally = cands[0]
            if ally is not None:
                gain_d = max(1, ally.atk)
                ally.apply_perm_buff(0, gain_d)
                ally.atk = 0
                ally.base_atk = 0
                ally.perm_atk_buff = 0
                ally.temp_atk_buff = 0
                ally.taunt = True
        elif k == "betray_commander":
            p.telemetry.mf_new15_uses += 1
            traitor = None
            if 0 <= target_slot < BOARD_SLOTS:
                cand_b = opp.board[target_slot]
                if cand_b is not None and not cand_b.is_barrier and not cand_b.is_spy and not cand_b.spell_immune and not cand_b.is_ability_immune() and not cand_b.stealth and self._effective_atk(1 - side, cand_b) > 0:
                    traitor = cand_b
            if traitor is None:
                cands = [
                    eu for eu in opp.board_units()
                    if not eu.is_barrier and not eu.is_spy and not eu.spell_immune and not eu.is_ability_immune() and not eu.stealth and self._effective_atk(1 - side, eu) > 0
                ]
                if cands:
                    cands.sort(key=lambda eu: self._effective_atk(1 - side, eu), reverse=True)
                    traitor = cands[0]
            if traitor is not None:
                betray_dmg = self._effective_atk(1 - side, traitor)
                if betray_dmg > 0:
                    self._damage_commander(1 - side, betray_dmg, source_side=side)
                    p.telemetry.disruptions_applied += 1
        # ==============================================================
        # V2.6 — 30 NEW STRATEGIC ACTIVE ABILITIES
        # ==============================================================
        elif k == "execute_wounded":
            t = self._pick_ability_enemy(side, target_slot)
            if t is not None:
                thresh = max(4, v1 + bonus)
                if t.deff < t.max_def and t.deff <= thresh:
                    self._destroy_unit(1 - side, t, killer_side=side)
                else:
                    raw_d = max(4, (v2 if v2 > 0 else v1) + bonus)
                    self._damage_unit(1 - side, t, raw_d if t.deff < t.max_def else max(2, raw_d // 2), source_side=side)
        elif k == "def_crush_strike":
            t = self._pick_ability_enemy(side, target_slot)
            if t is not None:
                pct = max(25, int(op.get("pct", 50)))
                dmg_dc = max(3, pct_of(u.deff, pct) + bonus)
                self._damage_unit(1 - side, t, dmg_dc, source_side=side)
        elif k == "siphon_stat_strike":
            t = self._pick_ability_enemy(side, target_slot)
            if t is not None:
                st_a = max(1, v1)
                st_d = max(1, v2 + bonus)
                g_a = 0
                if not t.is_barrier and not t.atk_locked and t.atk > 0:
                    g_a = min(st_a, t.atk)
                    t.atk -= g_a
                    t.base_atk = max(0, t.base_atk - g_a)
                dealt_s = self._damage_unit(1 - side, t, st_d, source_side=side)
                u.apply_perm_buff(g_a, max(1, min(st_d, dealt_s if dealt_s > 0 else st_d)))
        elif k == "pierce_column_shot":
            t = self._pick_ability_enemy(side, target_slot)
            dmg_pc = max(2, v1 + bonus)
            if t is not None:
                self._damage_unit(1 - side, t, dmg_pc, source_side=side)
                self._damage_commander(1 - side, max(1, dmg_pc // 2), source_side=side)
            else:
                self._damage_commander(1 - side, dmg_pc, source_side=side)
        elif k == "strip_passives_1t":
            t = self._pick_ability_enemy(side, target_slot)
            if t is not None:
                dur_s = max(1, int(op.get("dur", 2)))
                self._apply_status(1 - side, t, "silence", dur_s, source_side=side)
                t.taunt = False
                if t.perm_atk_buff > 0:
                    t.atk = max(0, t.atk - t.perm_atk_buff)
                    t.perm_atk_buff = 0
                t.temp_atk_buff = 0
                if v1 > 0:
                    self._damage_unit(1 - side, t, v1 + bonus, source_side=side)
                p.telemetry.disruptions_applied += 1
        elif k == "curse_vulnerable":
            t = self._pick_ability_enemy(side, target_slot)
            if t is not None:
                t.vulnerable_turns = max(t.vulnerable_turns, 1)
                if v1 > 0:
                    self._damage_unit(1 - side, t, v1 + bonus, source_side=side)
                p.telemetry.disruptions_applied += 1
        elif k == "steal_buffs_enemy":
            t = self._pick_ability_enemy(side, target_slot)
            if t is not None:
                stolen_a = max(0, t.perm_atk_buff + t.temp_atk_buff)
                stolen_d = max(0, t.perm_def_buff + t.temp_def_buff)
                if stolen_a > 0:
                    t.atk = max(0, t.atk - t.perm_atk_buff)
                    t.perm_atk_buff = 0
                    t.temp_atk_buff = 0
                if stolen_d > 0:
                    t.max_def = max(1, t.max_def - t.perm_def_buff - t.temp_def_buff)
                    t.deff = min(t.deff, t.max_def)
                    t.perm_def_buff = 0
                    t.temp_def_buff = 0
                min_b = max(2, v1)
                u.apply_perm_buff(max(min_b, stolen_a), max(min_b, stolen_d))
                p.telemetry.disruptions_applied += 1
        elif k == "swap_atk_with_enemy":
            t = self._pick_ability_enemy(side, target_slot, non_barrier=True, non_locked=True)
            if t is not None and not u.atk_locked:
                ua, ta = u.atk, t.atk
                u.atk = ta; u.base_atk = ta
                t.atk = ua; t.base_atk = ua
                p.telemetry.disruptions_applied += 1
        elif k == "poison_spread":
            t = self._pick_ability_enemy(side, target_slot)
            if t is not None:
                dot_kind = str(op.get("fx", "poison") or "poison")
                self._apply_status(1 - side, t, dot_kind, max(1, v1), source_side=side)
                b_v, p_v, bl_v = t.burn, t.poison, t.bleed
                for adj_s in (t.slot - 1, t.slot + 1):
                    if 0 <= adj_s < BOARD_SLOTS and opp.board[adj_s] is not None and not opp.board[adj_s].is_spy:
                        adj_u = opp.board[adj_s]
                        if b_v > 0: self._apply_status(1 - side, adj_u, "burn", b_v, source_side=side)
                        if p_v > 0: self._apply_status(1 - side, adj_u, "poison", p_v, source_side=side)
                        if bl_v > 0: self._apply_status(1 - side, adj_u, "bleed", bl_v, source_side=side)
                p.telemetry.disruptions_applied += 1
        elif k == "freeze_lane_lock":
            t = self._pick_ability_enemy(side, target_slot)
            if t is not None:
                self._apply_status(1 - side, t, "freeze", 1, source_side=side)
                t.freeze_lock_slot = True
                if v1 > 0:
                    self._damage_unit(1 - side, t, v1 + bonus, source_side=side)
                p.telemetry.disruptions_applied += 1
        elif k == "mirror_aether_strike":
            t = self._pick_ability_enemy(side, target_slot)
            dmg_ma = max(2, opp.max_mana + v1 + bonus)
            if t is not None:
                self._damage_unit(1 - side, t, dmg_ma, source_side=side)
            else:
                self._damage_commander(1 - side, dmg_ma, source_side=side)
        elif k == "polymorph_weak_1t":
            pm_cap = int(op.get("cap", 6) or 6)
            t = self._pick_ability_enemy(side, target_slot, max_mana=pm_cap, non_barrier=True)
            if t is not None:
                t.atk = min(t.atk, 3); t.base_atk = min(t.base_atk, 3)
                t.deff = min(t.deff, 3); t.max_def = min(t.max_def, 3)
                t.perm_atk_buff = 0; t.temp_atk_buff = 0; t.perm_def_buff = 0; t.temp_def_buff = 0
                t.silenced = max(t.silenced, 1)
                p.telemetry.disruptions_applied += 1
        elif k == "swap_ally_lanes":
            ally = None
            if 0 <= target_slot < BOARD_SLOTS:
                cand_sw = p.board[target_slot]
                if cand_sw is not None and cand_sw is not u and cand_sw.rooted <= 0:
                    ally = cand_sw
            if ally is None:
                cands_sw = [au for au in p.board_units() if au is not u and au.rooted <= 0]
                if cands_sw:
                    ally = cands_sw[0]
            if ally is not None and u.rooted <= 0:
                s1, s2 = u.slot, ally.slot
                p.board[s1], p.board[s2] = ally, u
                u.slot, ally.slot = s2, s1
                if v1 > 0:
                    u.apply_perm_buff(0, v1)
                    ally.apply_perm_buff(0, v1)
                p.telemetry.mf_lane_moves += 1
        elif k == "grant_ability_ward":
            ally = self._pick_ally_target(side, target_slot, caster=u)
            if ally is not None:
                ally.ability_immune_turns = max(ally.ability_immune_turns, 2)
                if v1 > 0:
                    p.telemetry.def_healed += ally.heal_def(v1 + bonus)
                    ally.apply_perm_buff(0, max(1, v1 // 2))
        elif k == "trigger_ally_lb":
            ally = self._pick_ally_target(side, target_slot, caster=u, prefer_lb=True)
            if ally is not None:
                has_lb = any(str(pa.get("kind", "")).startswith("lb_") for pa in ally.passives)
                if has_lb and not ally.is_silenced():
                    self._trigger_last_breath(side, ally)
                    if v1 > 0:
                        p.telemetry.def_healed += ally.heal_def(v1)
                else:
                    ally.apply_perm_buff(max(2, v1), max(2, v1))
        elif k == "heal_to_damage":
            ally = self._pick_ally_target(side, target_slot, caster=u)
            val_h = max(4, v1 + bonus)
            if ally is not None:
                p.telemetry.def_healed += ally.heal_def(val_h)
                opp_u = opp.board[ally.slot]
                if opp_u is not None and not opp_u.is_ability_immune():
                    self._damage_unit(1 - side, opp_u, val_h, source_side=side)
                else:
                    self._damage_commander(1 - side, max(2, val_h // 2), source_side=side)
        elif k == "guard_link_ally":
            ally = None
            if 0 <= target_slot < BOARD_SLOTS:
                cand_g = p.board[target_slot]
                if cand_g is not None and cand_g is not u and not cand_g.is_spy:
                    ally = cand_g
            if ally is None:
                cands_g = [au for au in p.board_units() if au is not u and not au.is_spy]
                if cands_g:
                    cands_g.sort(key=lambda au: au.deff)
                    ally = cands_g[0]
            if ally is not None:
                u.guard_link_slot = ally.slot
                if v1 > 0:
                    u.apply_perm_buff(0, v1 + bonus)
        elif k == "elem_surge_buff":
            for au in p.board_units():
                if au.element >= 0 and au.element == u.element:
                    au.apply_perm_buff(v1, v2 + bonus)
        elif k == "tribe_rally_buff":
            for au in p.board_units():
                if au.chameleon or (u.tribe >= 0 and au.tribe == u.tribe):
                    au.apply_perm_buff(v1, v2 + bonus)
                    au.cleanse()
        elif k == "push_swap_enemies":
            eus = [eu for eu in opp.board_units() if not eu.is_spy]
            if len(eus) >= 2:
                e1 = None
                if 0 <= target_slot < BOARD_SLOTS and opp.board[target_slot] is not None and not opp.board[target_slot].is_spy:
                    e1 = opp.board[target_slot]
                if e1 is None:
                    e1 = eus[0]
                other_slots = [eu.slot for eu in eus if eu is not e1]
                if len(other_slots) == 1:
                    e2 = opp.board[other_slots[0]]
                    s1, s2 = e1.slot, e2.slot
                    opp.board[s1], opp.board[s2] = e2, e1
                    e1.slot, e2.slot = s2, s1
                    e1.weakened += max(1, v1)
                    e2.weakened += max(1, v1)
                    p.telemetry.disruptions_applied += 1
                elif len(other_slots) > 1:
                    # Two-step TwoEnemies choice: Master Fighter explicitly picks Enemy #2!
                    self.begin_pending_choice(
                        side=side,
                        kind="push_swap_enemies",
                        choice_space="board_slot",
                        valid_indices=other_slots,
                        remaining=1,
                        picked=[e1.slot],
                        payload={"v1": max(1, v1)},
                    )
        elif k == "tax_enemy_hand":
            n_tax = max(1, v1)
            for _ in range(n_tax):
                if opp.hand:
                    hc_t = self.rng.choice(opp.hand)
                    hc_t.cost_mod = min(4, hc_t.cost_mod + 1)
            if v2 > 0:
                self._damage_commander(1 - side, v2 + bonus, source_side=side)
            p.telemetry.disruptions_applied += n_tax
        elif k == "corpse_explosion":
            consumed = 0
            while consumed < 2 and p.graveyard:
                p.graveyard.pop()
                consumed += 1
            if consumed > 0:
                dmg_ce = max(3, (v1 + bonus) * consumed // 2)
                eus = list(opp.board_units())
                if eus:
                    for eu in eus:
                        self._damage_unit(1 - side, eu, dmg_ce, source_side=side, is_aoe=True)
                else:
                    self._damage_commander(1 - side, dmg_ce, source_side=side)
        elif k == "split_damage_enemies":
            bolts = max(2, int(op.get("cnt", 3)))
            bolt_d = max(2, v1 + (1 if bonus >= 3 else 0))
            for _ in range(bolts):
                if self.done:
                    break
                eus = [eu for eu in opp.board_units() if not eu.is_spy and eu.deff > 0]
                if eus:
                    self._damage_unit(1 - side, self.rng.choice(eus), bolt_d, source_side=side)
                else:
                    self._damage_commander(1 - side, bolt_d, source_side=side)
        elif k == "blood_pact_strike":
            hp_cost = max(4, v1)
            if p.hp > hp_cost:
                self._damage_commander(side, hp_cost, source_side=-1)
                if not self.done:
                    u.apply_perm_buff(max(3, v2 + bonus), 0)
                    t = self._pick_ability_enemy(side, -1)
                    if t is not None:
                        self._damage_unit(1 - side, t, max(4, v2 + bonus), source_side=side)
                    else:
                        self._damage_commander(1 - side, max(4, v2 + bonus), source_side=side)
        elif k == "recycle_hand_draw":
            if p.hand:
                hc_r = p.hand.pop(self.rng.randrange(len(p.hand)))
                p.deck.insert(0, hc_r.card_id)
                for _ in range(max(1, v1)):
                    self._draw_card(side, check_deckout=True)
        elif k == "echo_spell_ready":
            p.echo_next_spell = True
            if v1 > 0:
                p.heal_hp(v1 + bonus)
        elif k == "fortress_heal_self":
            missing = max(0, u.max_def - u.deff)
            heal_amt = max(v1 + bonus, missing // 2)
            u.apply_perm_buff(0, max(2, v1))
            p.telemetry.def_healed += u.heal_def(heal_amt)
        elif k == "swarm_bite_strike":
            dmg_sb = max(3, max(1, v1) * p.board_count() + bonus)
            t = self._pick_ability_enemy(side, -1)
            if t is not None:
                self._damage_unit(1 - side, t, dmg_sb, source_side=side)
            else:
                self._damage_commander(1 - side, dmg_sb, source_side=side)
        elif k == "grave_empower_self":
            stacks = len(p.graveyard) // 2
            gain_g = min(14, max(2, v1 * stacks))
            u.apply_perm_buff(gain_g, gain_g)
        elif k == "silence_all_enemies_1t":
            for eu in list(opp.board_units()):
                if not eu.is_spy:
                    self._apply_status(1 - side, eu, "silence", 1, source_side=side)
                    if v1 > 0:
                        self._damage_unit(1 - side, eu, v1 + bonus, source_side=side, is_aoe=True)
            p.telemetry.disruptions_applied += 2
        elif k == "copy_ally_to_hand":
            ally_c = None
            if 0 <= target_slot < BOARD_SLOTS:
                cand_a = p.board[target_slot]
                if cand_a is not None and not cand_a.is_spy and cand_a.card_id > 0:
                    ally_c = cand_a
            if ally_c is None:
                cands_a = [au for au in p.board_units() if not au.is_spy and au.card_id > 0]
                if cands_a:
                    ally_c = max(cands_a, key=lambda au: au.mana * 10 + au.atk + au.deff)
            if ally_c is not None and 0 < ally_c.card_id <= self.db.num_cards:
                disc = int(op.get("disc", 0) or 0)
                p.add_to_hand(ally_c.card_id, cost_mod=-disc, drawn_turn=self.turn)
                p.telemetry.clones_made += 1
                if v1 > 0:
                    u.apply_perm_buff(v1, 0)
        elif k == "copy_enemy_to_hand":
            enemy_c = self._pick_ability_enemy(side, target_slot)
            if enemy_c is not None and 0 < enemy_c.card_id <= self.db.num_cards:
                disc = int(op.get("disc", 0) or 0)
                p.add_to_hand(enemy_c.card_id, cost_mod=-disc, drawn_turn=self.turn)
                p.telemetry.clones_made += 1
                if v1 > 0:
                    u.apply_perm_buff(v1, 0)
        # --- V4.2 8 Brand-New Mythic Evolution Active Abilities ---
        elif k == "molt_venom_strike":
            u.cleanse()
            p.telemetry.def_healed += u.heal_def(max(4, v1))
            t = self._pick_ability_enemy(side, target_slot)
            if t is not None:
                dots_tot = t.poison + t.burn + t.bleed
                dmg_mv = max(4, v2 + bonus + dots_tot * 3)
                self._damage_unit(1 - side, t, dmg_mv, source_side=side, killer_unit=u)
                if t.deff > 0:
                    self._apply_status(1 - side, t, "poison", 2, source_side=side)
            else:
                self._damage_commander(1 - side, max(4, v2 + bonus), source_side=side)
        elif k == "mana_burst_freeze":
            extra = min(3, p.mana + p.temp_mana)
            if extra > 0:
                self._spend_mana(side, extra)
            hits_n = max(1, extra)
            cands_f = [eu for eu in opp.board_units() if not eu.is_spy and not eu.is_ability_immune()]
            for _ in range(hits_n):
                if self.done or not cands_f:
                    break
                tgt_f = self.rng.choice(cands_f)
                self._damage_unit(1 - side, tgt_f, max(3, v1 + bonus), source_side=side, killer_unit=u)
                if tgt_f.deff > 0:
                    self._apply_status(1 - side, tgt_f, "freeze", 1, source_side=side)
                else:
                    cands_f = [x for x in cands_f if x.deff > 0]
            if not opp.board_units() and not self.done:
                self._damage_commander(1 - side, max(4, v1 * hits_n), source_side=side)
        elif k == "wounded_hunter_leap":
            t = self._pick_ability_enemy(side, target_slot)
            if t is not None:
                is_w = (t.deff < t.max_def)
                dmg_wl = (v1 + bonus) * (2 if is_w else 1)
                self._damage_unit(1 - side, t, max(4, dmg_wl), source_side=side, killer_unit=u)
                if t.deff <= 0:
                    p.telemetry.def_healed += u.heal_def(max(4, v2))
                    if not self.done:
                        self._damage_commander(1 - side, max(4, v2), source_side=side)
            else:
                self._damage_commander(1 - side, max(4, v1 + bonus), source_side=side)
        elif k == "solar_arena_burst":
            dmg_sa = max(4, v1 + bonus)
            for eu in list(opp.board_units()):
                if not eu.is_spy and not eu.is_ability_immune() and not self.done:
                    self._damage_unit(1 - side, eu, dmg_sa, source_side=side, killer_unit=u, is_aoe=True)
            if not self.done and 0 <= u.element < 10:
                self._play_environment(side, u.element)
        elif k == "steal_atk_to_def":
            t = self._pick_ability_enemy(side, target_slot)
            if t is not None:
                steal_v = max(2, v1)
                self._apply_status(1 - side, t, "weaken", steal_v, source_side=side)
                u.apply_perm_buff(0, steal_v * 2)
                self._damage_unit(1 - side, t, steal_v + bonus, source_side=side, killer_unit=u)
        elif k == "phantom_boss_clone":
            cands_b = [eu for eu in opp.board_units() if not eu.stealth and not eu.is_spy]
            empties = p.empty_slots()
            if cands_b and empties and p.board_count() < p.board_limit():
                boss = max(cands_b, key=lambda eu: self._effective_atk(1 - side, eu) + eu.deff)
                pct_c = max(40, v1 if v1 > 0 else 55)
                pa_c = max(2, pct_of(max(2, self._effective_atk(1 - side, boss)), pct_c))
                pd_c = max(4, pct_of(max(4, boss.max_def), pct_c))
                self._spawn_token(side, pa_c, pd_c, name=f"Phantom {boss.name}", haste=True, slot=empties[0], spawn_id=boss.card_id, use_card_stats=False)
                p.telemetry.clones_made += 1
        elif k == "suicide_phoenix_revive":
            cap_v = int(op.get("cap", 6) or 6)
            empties = p.empty_slots()
            if empties and p.board_count() < p.board_limit():
                elig = [i for i, cid in enumerate(p.graveyard) if 0 < cid <= self.db.num_cards and self.db.get(cid).type == "monster" and self.db.get(cid).mana <= cap_v]
                if elig:
                    pick_i = max(elig, key=lambda idx_g: self.db.get(p.graveyard[idx_g]).mana)
                    rcid = p.graveyard.pop(pick_i)
                    rc = self.db.get(rcid)
                    rev_u = self._summon_monster(side, rc, empties[0], is_resurrected=True)
                    if rev_u is not None:
                        if rev_u.can_ever_attack():
                            rev_u.haste = True
                            rev_u.can_attack = True
                        rev_u.apply_perm_buff(max(2, v1), 0)
                        p.telemetry.revives_done += 1
                    if v2 > 0 and not self.done:
                        self._damage_commander(1 - side, v2, source_side=side)
        elif k == "mana_spent_lance":
            dmg_ml = max(4, v1 + bonus + min(24, p.mana_spent_this_turn * 2))
            t = self._pick_ability_enemy(side, target_slot)
            if t is not None:
                self._damage_unit(1 - side, t, dmg_ml, source_side=side, killer_unit=u)
            else:
                self._damage_commander(1 - side, dmg_ml, source_side=side)
        elif k.startswith("evo_"):
            _evo.evo_execute_active(self, side, u, op, target_slot)
        elif k.startswith("mon_"):
            _mon.mon_execute_active(self, side, u, op, target_slot)
        elif k.startswith("tr_"):
            from . import tribe_mechanics as _tr
            _tr.tr_execute_active(self, side, u, op, target_slot)
        else:
            # Single-target damage / status active (respects ability_immune)
            t = self._pick_ability_enemy(side, target_slot)
            dmg = max(1, v1 + bonus)
            if t is not None:
                dealt = self._damage_unit(1 - side, t, dmg, source_side=side)
                if op.get("exec_below", 0) > 0 and t.deff > 0 and t.deff <= int(op["exec_below"]):
                    self._destroy_unit(1 - side, t, killer_side=side)
                if op.get("leech", 0) > 0 and dealt > 0:
                    p.heal_hp(max(1, pct_of(dealt, 25)))
                fx = op.get("fx", "")
                if fx and t.deff > 0:
                    self._apply_status(1 - side, t, fx, v2 if fx in ("burn", "poison", "bleed", "weaken") else int(op.get("dur", 1)), source_side=side)
            else:
                self._damage_commander(1 - side, dmg, source_side=side)
            if op.get("heal_hp", 0) > 0:
                p.heal_hp(int(op["heal_hp"]))
            if op.get("self_def", 0) > 0:
                u.apply_perm_buff(0, int(op["self_def"]))
            st = op.get("spawn_tok")
            if st:
                self._spawn_token(side, int(st[0]), int(st[1]), name="Skill Token")
        _sk_delta = p.telemetry.cq_skill_dmg_total - _sk_dmg_before
        if _sk_delta > 0:
            u.dmg_dealt_total += _sk_delta
        # Pillar #17: Record exact per-active-skill impact & mana telemetry
        _d_mon = max(0, p.telemetry.dmg_to_monsters - _sk_dm0)
        _d_face = max(0, p.telemetry.dmg_to_face - _sk_df0)
        _d_hb = max(0, (p.telemetry.hp_healed + p.telemetry.def_healed) - _sk_hl0)
        if _sk_is_buff:
            _sk_stats1 = sum(au.atk + au.deff for au in p.board_units())
            if _sk_stats1 > _sk_stats0:
                _d_hb += (_sk_stats1 - _sk_stats0)
        _d_kl = max(0, p.telemetry.monsters_killed - _sk_kl0)
        _d_ds = max(0, p.telemetry.disruptions_applied - _sk_ds0)
        # V2.8 Evolving triggers on Active Skill execution
        if not self.done:
            self._advance_board_evo(side, "ally_abilities_used", 1)
            self._advance_board_evo(1 - side, "opp_abilities_used", 1)
            if k in ("copy_ally_to_hand", "copy_enemy_to_hand", "copy_enemy_hand", "mirror_enemy_exact"):
                self._advance_board_evo(side, "copy_effects_used", 1)
            if k in ("sac_ally_aether", "sac_ally_draw2"):
                self._advance_board_evo(side, "self_sac_ally_used", 1)
            if u.deff > 0 and u.is_evolving:
                if k in ("buff_ally", "aoe_ally", "double_skill_1t", "grant_ability_ward", "elem_surge_buff"):
                    self._advance_evo(side, u, "self_buff_skill_used", 1)
                if k in ("heal_leader", "heal_to_damage"):
                    self._advance_evo(side, u, "self_heal_skill_used", 1)
                if k in ("drain_enemy_mana", "tax_enemy_hand"):
                    self._advance_evo(side, u, "self_mana_lock_used", 1)
                if k == "relocate_self":
                    self._advance_evo(side, u, "self_relocate_used", 1)
                if k in ("dmg_single", "curse_vulnerable", "detonate_dots") and (k != "dmg_single" or op.get("fx") == "burn"):
                    self._advance_evo(side, u, "self_burn_skill_used", 1)
                if k in ("corpse_explosion", "grave_empower_self", "revive_board"):
                    self._advance_evo(side, u, "self_corpse_skill_used", 1)
                if _d_kl > 0:
                    self._advance_evo(side, u, "self_kills", _d_kl)
                if _d_face > 0:
                    self._advance_evo(side, u, "self_hits_commander", 1)
            if k in ("reposition_ally", "swap_ally_lanes"):
                for _au in list(p.board_units()):
                    if _au.is_evolving and _au.evo_cond == "self_relocate_used":
                        self._advance_evo(side, _au, "self_relocate_used", 1)
            _evo.evo_on_skill_activated(self, side, u, op, is_manual=not _is_free_repeat)
            if not _is_free_repeat:
                _bar.bar_on_manual_skill(self, side, u)
        _d_ut = max(0, (
            p.telemetry.cards_drawn + p.telemetry.tokens_spawned
            + p.telemetry.clones_made + p.telemetry.revives_done + p.telemetry.grave_returns
        ) - _sk_ut0)
        _d_ae = max(0, p.max_mana - _sk_ae0)
        _d_tm = max(0, p.temp_mana - _sk_tm0)
        if _d_ae > 0:
            _d_ut += _d_ae * 3
        if _d_tm > 0:
            _d_ut += _d_tm
        if _sk_kind_key in ("double_skill_1t", "grant_double_strike", "discount_hand_spells", "reposition_ally", "relocate_self"):
            _d_ut += 1
        _skey = f"{_sk_kind_key}|{_sk_base_cost}"
        _srec = p.telemetry.skill_telemetry.get(_skey)
        if _srec is None:
            p.telemetry.skill_telemetry[_skey] = [1, cost, _d_mon, _d_face, _d_hb, _d_kl, _d_ds, _d_ut]
        else:
            _srec[0] += 1
            _srec[1] += cost
            _srec[2] += _d_mon
            _srec[3] += _d_face
            _srec[4] += _d_hb
            _srec[5] += _d_kl
            _srec[6] += _d_ds
            _srec[7] += _d_ut
        if not _is_free_repeat and _self_sk_cov and _self_sk_cov.get("cov_single_skill_free_double_trigger") and not self.done and u.deff > 0:
            self._use_active_skill(side, slot, skill_idx, target_slot=target_slot, _is_free_repeat=True)
        # V5.2 #1479 Echo Repeat: primed next Mage skill repeats once for free (cannot re-prime or re-trigger manual passives)
        if not _is_free_repeat and getattr(p, "_evo_echo_tribe_primed", False) and u.tribe == 1 and k != "evo_prime_tribe_skill_echo" and not self.done and u.deff > 0:
            p._evo_echo_tribe_primed = False
            self._use_active_skill(side, slot, skill_idx, target_slot=target_slot, _is_free_repeat=True)

    # ------------------------------------------------------------------
    # Spell Casting (All 300 Spells & 41 Opcodes)
    # ------------------------------------------------------------------
    def _cast_spell(self, side: int, card: CardDef, slot: int) -> None:
        p = self.players[side]
        opp = self.players[1 - side]
        op = card.spell_ops or {"kind": "dmg_single", "v1": 10}
        k = op.get("kind", "dmg_single")
        if card.id > 0:
            p.last_spell_played_id = card.id
        if self._leader_aura_on(side) and p.leader_ops and self._has_matching_tribe_ally(side):
            _tp_sba = p.leader_ops.get("tribe_passive") or {}
            if _tp_sba.get("kind") == "tribe_spell_buff_heal_amp" and k in ("heal_leader", "buff_ally", "aoe_ally", "heal_ally", "heal_all_allies"):
                amp_s = int(_tp_sba.get("v1", 3))
                op = dict(op)
                for _fk in ("v1", "v2", "hp", "heal", "atk", "deff"):
                    if int(op.get(_fk, 0)) > 0:
                        op[_fk] = int(op[_fk]) + amp_s
        _cov_sp50 = p.active_covenant_ops()
        if _cov_sp50 and int(_cov_sp50.get("cov_spells_plus50pct_and_aoe4", 0)) > 0:
            op = dict(op)
            for _fk in ("v1", "v2", "dmg", "hp", "heal", "atk", "deff"):
                if int(op.get(_fk, 0)) > 0:
                    op[_fk] = int(op[_fk]) + max(1, pct_of(int(op[_fk]), 50))
        sp = self._effective_spell_power(side)
        draw_n = int(op.get("draw", 0))

        # V4.2 Hidden Dual-Stance triggers on Enemy Spell Cast (HS-02A Cancel / HS-03A Blast / HS-07B Deflect / HS-11A Copy / HS-16A-B)
        _sp_tgt = opp.board[slot] if (0 <= slot < BOARD_SLOTS and get_spell_target_side(op) == "enemy") else None
        if self._trigger_hidden_stances(1 - side, "spell_cast", spell_card=card, spell_kind=k, target_unit=_sp_tgt):
            return

        # V2.6 Spell Intercept Passive (once per turn: absorbs offensive/disruptive enemy spell by taking fixed DEF damage!)
        non_interceptable = {
            "heal_leader", "heal_ally", "blood_to_ally_def", "heal_all_allies",
            "cleanse_all", "heal_most_injured_pct", "grant_ability_ward",
            "grant_leech_25", "heal_leader_per_ally", "leader_sanctuary_1r",
            "cleanse_antiheal_heal_leader", "time_rewind_single", "equalize_allies_def",
            "heal_all_and_leader", "cleanse_all_heal_cleansed", "heal_leader_half_deficit",
            "grant_blood_siphon_50", "heal_ally_strike_strongest_2x", "heal_all_allies_pct",
            "martyr_shield", "elixir_immortality",
            "full_heal_cleanse_all_allies", "sanctuary_all_allies_1r",
            "heal_leader_top2_allies_def", "sacred_balance_heal_75", "eternal_radiance_t7",
            "heal_leader_missing_pct", "grant_haste_1", "pain_to_atk_buff_1",
            "supernova_allies_atk_haste", "grant_on_hit_poison",
            "grant_on_hit_bleed_double_strike", "buff_ally_def_7",
            "grant_taunt_perm", "grant_reflect_50_perm", "fortify_barriers_taunts_5",
            "grant_armor_reduce_3_perm", "fortify_center_allies_4", "leader_face_recoil_50_1r",
            "summon_real_barrier_t2", "grant_spell_immune_perm", "grant_undying_1r",
            "cursed_mirror", "delayed_vengeance", "phalanx_def5_center_taunt",
            "grant_damage_cap_armor_8", "grant_spell_intercept_perm",
            "summon_real_barrier_t4", "copy_highest_def_to_ally",
            "justice_mirror", "all_allies_armor4_cleanse",
            "barrier_sum_aoe_40", "all_allies_half_dmg_1r", "double_ally_def_taunt",
            "summon_two_real_barriers_t3", "siphon_enemy_atk_to_ally_def", "total_board_def_aoe_face_50",
            "copy_enemy_deck_card", "grant_stealth_1r", "grant_evasion_1r",
            "thief_recall_ally_disc1", "copy_last_enemy_spell", "phantom_copy_ally_50",
            "copy_strongest_enemy_grave", "power_mirror_enemy_max_atk",
            "steal_highest_tier_enemy_deck", "swap_ally_atk_with_strongest_enemy",
            "all_allies_stealth_evasion_1r", "mirage_army_two_phantoms_t4", "copy_two_enemy_hand_spells",
            "clone_ally_full_token", "clone_ally_two_full_haste",
            "summon_deck_monster_t1", "pack_howl_all_atk_2", "swift_deck_clone_t1_ephemeral",
            "pack_solidarity_per_ally", "swarm_spark_mana_2_if_3", "tutor_deck_monster_t1",
            "tactical_harvest_sac_draw_2", "burst_spawn_clone_ally_t2",
            "summon_deck_monster_t2", "stampede_all_haste_atk_1", "tutor_two_deck_monsters_t12",
            "fission_sac_summon_two_t1_deck", "flank_ambush_atk4_cleave_1t",
            "summon_two_deck_monsters_t1", "pack_roar_all_3_3", "swarm_refill_draw_per_empty",
            "feed_the_queen_sac_transfer", "hive_invasion_all_cleave_1t", "alpha_rampage_atk5_dbl_1t",
            "summon_two_deck_monsters_t2", "empire_swarm_all_plus_per_ally",
            "summon_three_deck_monsters_t12", "apex_stampede_all_5_3_haste",
            "hive_evolution_sac_weakest_summon_top_deck", "omni_swarm_tutor_3_disc1",
            "overwhelming_numbers_all_atk3_dbl",
            "arcane_salvage_last_spell", "monster_extraction_grave_t3", "revive_grave_monster_t1",
            "soul_bargain_sac_mana_2", "entomb_top_deck_monster", "grave_whisper_legacy_3_3",
            "vengeful_curse_10_on_kill", "death_mana_aura_1t_cap3",
            "revive_grave_best_t2", "bloodrush_pact_hp15_atk5_haste",
            "wraith_surge_temp_grave_t3", "call_fallen_top_grave_to_hand",
            "revive_grave_best_t3_buff2", "grave_hoard_two_monsters_t4", "fate_link_ally_opposing",
            "return_two_grave_spells", "demonic_pact_hp30_revive_t5_haste",
            "rebirth_scroll_self_revive_1x", "revive_two_grave_monsters_t2",
            "corpse_theft_revive_enemy_t5", "titan_reanimation_any_grave", "mass_unearth_two_best_t4",
            "tactical_shift_open_lane", "quick_charge_next_skill_disc2", "clear_mind_unsilence_buff3",
            "tactical_edge_skill_ally_3_3", "double_skill_burst_1_ally", "tutor_active_skill_monster",
            "skill_power_aura_1t_4", "tempest_strike_skill_ally_atk2_dbl",
            "tutor_two_active_skill_monsters", "rank_synergy_if_skill_used_3_3",
            "skill_recharge_reset_and_cost1", "field_conductor_two_double_skill",
            "tactical_battery_skill_refund_cap4", "twin_formation_skill_allies_4_2",
            "formation_bypass_atk3_1t", "tactical_draft_all_skills_disc2_1t",
            "masters_aegis_skill_allies_ward_def4", "grand_skill_surge_power_8_1t",
            "twin_battle_tempo_dbl_strike_skill", "full_arsenal_free_skills_1t",
            "apex_maestro_summon_deck_skill_t3",
            "tactical_battery_instant_mana_per_skill_ally", "arena_symphony_reset_all_mana2",
            "grand_double_tempo_all_skills", "golden_formation_5_5_roles",
            "mastery_of_war_summon_two_skill_t4", "arcane_skill_amp_t7_6_6_reset_mana4",
            "aether_surge_mana2_if_spell", "tutor_first_spell_deck", "discount_one_hand_spell_1",
            "quick_conversion_discard_top_draw_2", "mana_recycler_buff_1_per_spell", "arcane_mulligan_hand",
            "tutor_two_spells_deck", "aether_spring_perm_mana_1",
            "discount_all_hand_spells_1", "copy_cheapest_hand_spell_t3",
            "deep_insight_draw_3", "power_battery_perm1_temp2",
            "arcane_echo_copy_last_own_spell_1m", "ancient_mana_flood_perm_2",
            "magic_torrent_discount_all_hand_2_draw1", "grand_echo_copy_2x_last_spell_minus2",
            "overwhelming_aether_max7_tutor2_temp2",
            "buff_ally", "aoe_ally", "pure_draw", "temp_mana", "perm_mana",
            "revive_board", "grave_to_hand", "spawn_tokens", "echo_next_spell", "time_rewind",
            "boost_skills", "grant_double_strike", "double_skill_1t", "trigger_lb", "swap_lanes", "stat_flip",
        }
        if k not in non_interceptable and not (k == "recall_spell" and not op.get("enemy")) and not (k == "clone_board" and not op.get("from_enemy")):
            # V4.3 Cursed Mirror reflection shield on targeted enemy monster
            if _sp_tgt is not None and _sp_tgt.spell_reflect_shield:
                _sp_tgt.spell_reflect_shield = False
                self._dmg_cause = "spell"
                self._damage_commander(side, max(12, card.mana * 8), source_side=1 - side)
                self._add_highlight(1 - side, "Cursed_Mirror_Reflect")
                return
            for iu in opp.board_units():
                if not iu.is_silenced() and iu.spell_intercept_turn != self.turn:
                    mirror_v = 0
                    for pa in iu.passives:
                        if pa.get("kind") == "barrier_spell_mirror":
                            mirror_v = max(10, int(pa.get("v1", 15)))
                            break
                    if mirror_v > 0:
                        iu.spell_intercept_turn = self.turn
                        self._dmg_cause = "spell"
                        self._damage_commander(side, mirror_v, source_side=1 - side)
                        opp.telemetry.mp_passive_triggers += 1
                        p.telemetry.disruptions_applied += 1
                        return
                if not iu.is_silenced() and iu.spell_intercept_dmg > 0 and iu.spell_intercept_turn != self.turn:
                    iu.spell_intercept_turn = self.turn
                    self._dmg_cause = "spell"
                    self._damage_unit(1 - side, iu, iu.spell_intercept_dmg, source_side=side)
                    opp.telemetry.mp_passive_triggers += 1
                    p.telemetry.disruptions_applied += 1
                    return

        # --- 4 Counter Tech Spells ---
        if k == "counter_betrayal":
            self._damage_commander(side, int(op.get("self_dmg", 40)), source_side=-1)
            if opp.covenant_active:
                self._remove_covenant_effects(1 - side, send_to_grave=True)
                # V4.3 Option A: Betrayal shatters & unlocks the Altar (the sole way to break a Sacred Oath!)
                opp.covenant_destroyed = False
                p.telemetry.disruptions_applied += 3
                self._add_highlight(side, "Counter_Tech_Break")
        elif k == "counter_stand_alone":
            mute_dur = int(op.get("dur", 3))
            if opp.leader_active:
                opp.leader_muted_turns = max(opp.leader_muted_turns, mute_dur)
                self._sync_leader_def_aura(1 - side)
            if opp.covenant_active:
                opp.covenant_muted_turns = max(opp.covenant_muted_turns, mute_dur)
            if opp.leader_active or opp.covenant_active:
                p.telemetry.disruptions_applied += 2
                self._add_highlight(side, "Counter_Tech_Break")
        elif k == "counter_oblivion":
            if opp.covenant_active:
                self._remove_covenant_effects(1 - side, send_to_grave=True)
                # V4.3 Option A: Shattering an active Covenant unlocks the Altar!
                opp.covenant_destroyed = False
                p.telemetry.disruptions_applied += 3
                self._add_highlight(side, "Counter_Tech_Break")
        elif k == "counter_exorcism":
            if opp.leader_active:
                opp.leader_active = False
                opp.leader_exorcised = True
                opp.leader_ops = None
                self._sync_leader_def_aura(1 - side)
                p.telemetry.disruptions_applied += 3
                self._add_highlight(side, "Counter_Tech_Break")

        # --- New Signature Spells ---
        elif k == "heal_ally":
            au = self._pick_ally_target(side, slot)
            if au is not None:
                p.telemetry.def_healed += self._heal_unit_with_hooks(side, au, max(1, int(op.get("v1", 10))))
        elif k == "blood_to_ally_def":
            au = self._pick_ally_target(side, slot)
            hp_cost = max(1, int(op.get("v1", 15)))
            def_gain = max(1, int(op.get("deff", 8)))
            if au is not None and p.hp > hp_cost:
                self._damage_commander(side, hp_cost, source_side=-1)
                if not self.done and au.deff > 0:
                    au.apply_perm_buff(0, def_gain)
        elif k == "heal_all_allies":
            h_amt = max(1, int(op.get("v1", 4)))
            for au in p.board_units():
                p.telemetry.def_healed += self._heal_unit_with_hooks(side, au, h_amt)
        elif k == "cleanse_all":
            for au in p.board_units():
                au.cleanse()
        elif k == "heal_most_injured_pct":
            pct_h = max(1, int(op.get("pct", 50)))
            injured = [au for au in p.board_units() if au.deff < au.max_def]
            if injured:
                most_inj = max(injured, key=lambda x: (x.max_def - x.deff, x.tier))
                miss_d = most_inj.max_def - most_inj.deff
                p.telemetry.def_healed += self._heal_unit_with_hooks(side, most_inj, max(1, pct_of(miss_d, pct_h)))
        elif k == "grant_ability_ward":
            au = self._pick_ally_target(side, slot)
            if au is not None:
                au.ability_immune_turns = max(au.ability_immune_turns, max(1, int(op.get("dur", 1))))
        elif k == "grant_leech_25":
            au = self._pick_ally_target(side, slot)
            if au is not None and not au.is_barrier:
                au.grant_leech(25)
        elif k == "strip_buffs_heal_3x":
            t = self._pick_enemy_target(side, slot)
            if t is not None and not t.spell_immune:
                stripped = max(0, t.perm_atk_buff) + max(0, t.perm_def_buff)
                if stripped > 0:
                    if t.perm_atk_buff > 0:
                        t.atk = max(0, t.atk - t.perm_atk_buff)
                        t.perm_atk_buff = 0
                    if t.perm_def_buff > 0:
                        t.max_def = max(1, t.max_def - t.perm_def_buff)
                        t.deff = min(t.deff, t.max_def)
                        t.perm_def_buff = 0
                    self._heal_commander_with_hooks(side, stripped * max(1, int(op.get("v1", 3))))
        elif k == "heal_leader_per_ally":
            cnt_al = p.board_count()
            if cnt_al > 0:
                self._heal_commander_with_hooks(side, cnt_al * max(1, int(op.get("v1", 10))))
        elif k == "leader_sanctuary_1r":
            p.leader_spell_skill_immune_turns = max(p.leader_spell_skill_immune_turns, max(1, int(op.get("dur", 1))))
        elif k == "cleanse_antiheal_heal_leader":
            p.anti_heal_turns = 0
            self._heal_commander_with_hooks(side, max(1, int(op.get("v1", 25))))
        elif k == "time_rewind_single":
            au = self._pick_ally_target(side, slot)
            if au is not None:
                au.cleanse()
                miss_rw = max(0, au.max_def - au.deff)
                if miss_rw > 0:
                    p.telemetry.def_healed += self._heal_unit_with_hooks(side, au, miss_rw)
        elif k == "equalize_allies_def":
            units_eq = p.board_units()
            if len(units_eq) >= 2:
                tot_d = sum(u.deff for u in units_eq)
                n_eq = len(units_eq)
                base_d = tot_d // n_eq
                rem_d = tot_d % n_eq
                overflow = 0
                for idx_e, u in enumerate(units_eq):
                    tgt_d = base_d + (1 if idx_e < rem_d else 0)
                    cap_d = max(1, u.max_def)
                    if tgt_d > cap_d:
                        overflow += (tgt_d - cap_d)
                        u.deff = cap_d
                    else:
                        u.deff = max(1, tgt_d)
                if overflow > 0:
                    for u in sorted(units_eq, key=lambda x: max(0, x.max_def - x.deff), reverse=True):
                        room = max(0, u.max_def - u.deff)
                        add_o = min(room, overflow)
                        u.deff += add_o
                        overflow -= add_o
                        if overflow <= 0:
                            break
        elif k == "heal_all_and_leader":
            h_u = max(1, int(op.get("v1", 8)))
            h_l = max(1, int(op.get("hp", 15)))
            for au in p.board_units():
                p.telemetry.def_healed += self._heal_unit_with_hooks(side, au, h_u)
            self._heal_commander_with_hooks(side, h_l)
        elif k == "cleanse_all_heal_cleansed":
            h_cl = max(1, int(op.get("v1", 12)))
            for au in p.board_units():
                if au.cleanse():
                    p.telemetry.def_healed += self._heal_unit_with_hooks(side, au, h_cl)
        elif k == "heal_leader_half_deficit":
            diff_hp = opp.hp - p.hp
            if diff_hp > 0:
                pct_d = max(1, int(op.get("pct", 50)))
                min_h = max(1, int(op.get("v1", 15)))
                self._heal_commander_with_hooks(side, max(min_h, pct_of(diff_hp, pct_d)))
        elif k == "grant_blood_siphon_50":
            au = self._pick_ally_target(side, slot)
            if au is not None and not au.is_barrier:
                au.blood_siphon_pct = 50
                au.life_leech_pct = 0
        elif k == "heal_ally_strike_strongest_2x":
            au = self._pick_ally_target(side, slot)
            if au is not None:
                healed_a = self._heal_unit_with_hooks(side, au, max(1, int(op.get("v1", 12))))
                if healed_a > 0:
                    eus_r = [eu for eu in opp.board_units() if not eu.is_spy and not eu.spell_immune and eu.deff > 0]
                    if eus_r:
                        st_r = max(eus_r, key=lambda x: (x.atk + x.deff, x.tier))
                        self._damage_unit(1 - side, st_r, healed_a * max(1, int(op.get("v2", 2))), source_side=side)
        elif k == "heal_all_allies_pct":
            pct_a = max(1, int(op.get("pct", 50)))
            for au in p.board_units():
                miss_a = max(0, au.max_def - au.deff)
                if miss_a > 0:
                    p.telemetry.def_healed += self._heal_unit_with_hooks(side, au, max(1, pct_of(miss_a, pct_a)))
        elif k == "full_heal_cleanse_all_allies":
            for au in p.board_units():
                au.cleanse()
                miss_fh = max(0, au.max_def - au.deff)
                if miss_fh > 0:
                    p.telemetry.def_healed += self._heal_unit_with_hooks(side, au, miss_fh)
        elif k == "sanctuary_all_allies_1r":
            dur_s = max(1, int(op.get("dur", 1)))
            for au in p.board_units():
                au.spell_immune = True
                au.spell_immune_temp_turns = max(au.spell_immune_temp_turns, dur_s)
                au.ability_immune_turns = max(au.ability_immune_turns, dur_s)
        elif k == "heal_leader_top2_allies_def":
            top2 = sorted([au.deff for au in p.board_units()], reverse=True)[:2]
            if top2:
                self._heal_commander_with_hooks(side, sum(top2))
        elif k == "hp_lead_strike_leader_50pct":
            lead_hp = p.hp - opp.hp
            if lead_hp > 0:
                dmg_l = min(max(1, int(op.get("cap", 60))), max(1, pct_of(lead_hp, max(1, int(op.get("pct", 50))))))
                self._damage_commander(1 - side, dmg_l, source_side=side)
        elif k == "sacred_balance_heal_75":
            p.anti_heal_turns = 0
            self._heal_commander_with_hooks(side, max(1, int(op.get("v1", 75))))
            for au in p.board_units():
                au.cleanse()
        elif k == "heal_leader_missing_pct":
            miss_hp = max(0, p.max_hp - p.hp)
            if miss_hp > 0:
                pct_m = max(1, int(op.get("pct", 25)))
                min_h = max(1, int(op.get("v1", 25)))
                self._heal_commander_with_hooks(side, max(min_h, pct_of(miss_hp, pct_m)))
        elif k == "eternal_radiance_t7":
            p.anti_heal_turns = 0
            self._heal_commander_with_hooks(side, max(1, int(op.get("v1", 80))))
            for au in p.board_units():
                miss_er = max(0, au.max_def - au.deff)
                if miss_er > 0:
                    p.telemetry.def_healed += self._heal_unit_with_hooks(side, au, miss_er)
                if not au.is_barrier:
                    au.elixir_revive = True
        elif k == "silence_enemy":
            t = self._pick_enemy_target(side, slot)
            if t is not None and not t.spell_immune:
                self._apply_status(1 - side, t, "silence", max(1, int(op.get("dur", 1))), source_side=side)
        elif k == "freeze_enemy":
            cap_f = int(op.get("cap", 99) or 99)
            t = self._pick_enemy_target(side, slot, max_mana=cap_f)
            if t is not None and not t.spell_immune:
                self._apply_status(1 - side, t, "freeze", max(1, int(op.get("dur", 1))), source_side=side)
        elif k == "dispel_single_buffs":
            t = self._pick_enemy_target(side, slot)
            if t is not None and not t.spell_immune:
                if t.perm_atk_buff > 0:
                    t.atk = max(0, t.atk - t.perm_atk_buff)
                    t.perm_atk_buff = 0
                if t.perm_def_buff > 0:
                    t.max_def = max(1, t.max_def - t.perm_def_buff)
                    t.deff = min(t.deff, t.max_def)
                    t.perm_def_buff = 0
                p.telemetry.disruptions_applied += 1
        elif k == "weaken_single_perm":
            t = self._pick_enemy_target(side, slot)
            if t is not None and not t.spell_immune and not t.is_barrier and t.atk > 1:
                t.atk = max(1, t.atk - max(1, int(op.get("v1", 4))))
                p.telemetry.disruptions_applied += 1
        elif k == "deny_enemy_draw_1t":
            opp.no_draw_turns = max(opp.no_draw_turns, max(1, int(op.get("dur", 1))))
            p.telemetry.disruptions_applied += 1
        elif k == "recall_enemy_tax1":
            cap_r = int(op.get("cap", 3) or 3)
            t = self._pick_enemy_target(side, slot, max_mana=cap_r)
            if t is not None and not t.spell_immune:
                pre_h = len(opp.hand)
                self._recall_unit(1 - side, t, source_side=side)
                if len(opp.hand) > pre_h:
                    opp.hand[-1].cost_mod += max(1, int(op.get("v1", 1)))
        elif k == "steal_enemy_mana_1":
            amt_s = max(1, int(op.get("v1", 1)))
            opp.locked_mana_next = min(3, opp.locked_mana_next + amt_s)
            p.temp_mana += amt_s
            p.telemetry.disruptions_applied += 1
        elif k == "spell_tax_enemy_1r":
            opp.locked_mana_next = min(4, opp.locked_mana_next + max(1, int(op.get("v1", 2))))
            self._damage_commander(1 - side, 3, source_side=side)
            p.telemetry.disruptions_applied += 1
        elif k == "punish_enemy_hand_ge4":
            min_h = max(1, int(op.get("v2", 4)))
            if len(opp.hand) >= min_h:
                dmg_p = len(opp.hand) * max(1, int(op.get("v1", 6)))
                self._damage_commander(1 - side, dmg_p, source_side=side)
        elif k == "shatter_enemy_aether_1":
            cut_a = max(1, int(op.get("v1", 1)))
            if opp.max_mana > 1:
                opp.max_mana = max(1, opp.max_mana - cut_a)
                p.telemetry.disruptions_applied += 2
        elif k == "freeze_enemy_center_1r":
            dur_fc = max(1, int(op.get("dur", 1)))
            for sl_c in (2, 3):
                eu_c = opp.board[sl_c]
                if eu_c is not None and not eu_c.spell_immune and eu_c.deff > 0:
                    self._apply_status(1 - side, eu_c, "freeze", dur_fc, source_side=side)
        elif k == "phase_out_enemy_1r":
            t = self._pick_enemy_target(side, slot)
            if t is not None and not t.spell_immune:
                t.cocoon_turns = max(t.cocoon_turns, max(1, int(op.get("dur", 1))))
                t.can_attack = False
                p.telemetry.disruptions_applied += 2
        elif k == "monster_tax_enemy_1r":
            opp.monster_tax_turns = max(opp.monster_tax_turns, max(1, int(op.get("dur", 1))))
            opp.monster_tax_amt = max(opp.monster_tax_amt, max(1, int(op.get("v1", 2))))
            p.telemetry.disruptions_applied += 2
        elif k == "silence_all_enemies_1r":
            dur_sa = max(1, int(op.get("dur", 1)))
            for eu_s in list(opp.board_units()):
                if not eu_s.spell_immune and eu_s.deff > 0:
                    self._apply_status(1 - side, eu_s, "silence", dur_sa, source_side=side)
        elif k == "narrow_enemy_lanes_2r":
            dur_nl = max(1, int(op.get("dur", 2)))
            for fl_i in (0, 5):
                opp.lane_locked_turns[fl_i] = max(opp.lane_locked_turns[fl_i], dur_nl)
                eu_f = opp.board[fl_i]
                if eu_f is not None and not eu_f.spell_immune and eu_f.deff > 0:
                    self._apply_status(1 - side, eu_f, "freeze", 1, source_side=side)
            p.telemetry.disruptions_applied += 2
        elif k == "equalize_mana_and_hand":
            max_m_cut = max(1, int(op.get("v1", 2)))
            max_h_cut = max(1, int(op.get("v2", 2)))
            if opp.max_mana > p.max_mana:
                cut_m = min(max_m_cut, opp.max_mana - p.max_mana)
                opp.max_mana = max(1, opp.max_mana - cut_m)
                p.telemetry.disruptions_applied += 2
            if len(opp.hand) > len(p.hand):
                cut_h = min(max_h_cut, len(opp.hand) - len(p.hand))
                for _ in range(cut_h):
                    if opp.hand:
                        dc = opp.hand.pop(self.rng.randrange(len(opp.hand)))
                        opp.graveyard.append(dc.card_id)
                p.telemetry.disruptions_applied += 2
        elif k == "lock_enemy_mana_3":
            opp.locked_mana_next = min(3, opp.locked_mana_next + max(1, int(op.get("v1", 3))))
            opp.no_sac_turns = max(opp.no_sac_turns, 1)
            p.telemetry.disruptions_applied += 3
        elif k == "banish_top2_enemies_to_deck":
            cnt_b = max(1, int(op.get("cnt", 2)))
            cands_b = sorted([eu for eu in opp.board_units() if not eu.spell_immune and eu.deff > 0], key=lambda x: (x.mana, x.atk + x.deff), reverse=True)[:cnt_b]
            for eu_b in cands_b:
                opp.board[eu_b.slot] = None
                if not eu_b.is_token and eu_b.card_id > 0:
                    opp.deck.append(eu_b.card_id)
                p.telemetry.disruptions_applied += 2
        elif k == "piercing_bolt_overkill":
            t = self._pick_enemy_target(side, slot)
            if t is not None and not t.spell_immune:
                dmg_p = max(1, int(op.get("v1", 7))) + sp
                pre_d = t.deff
                self._damage_unit(1 - side, t, dmg_p, source_side=side)
                ov_p = max(0, dmg_p - pre_d)
                if ov_p > 0 and not self.done:
                    self._damage_commander(1 - side, ov_p, source_side=side)
        elif k == "burn_single_2r":
            t = self._pick_enemy_target(side, slot)
            if t is not None and not t.spell_immune:
                self._apply_status(1 - side, t, "burn", max(1, int(op.get("dur", 2))), source_side=side)
        elif k == "grant_haste_1":
            au = self._pick_ally_target(side, slot)
            if au is not None and au.can_ever_attack():
                au.haste = True
                au.can_attack = True
        elif k == "pain_to_atk_buff_1":
            au = self._pick_ally_target(side, slot)
            self_d = max(1, int(op.get("v1", 3)))
            atk_g = max(1, int(op.get("atk", 5)))
            if au is not None and not au.is_barrier and au.deff > self_d:
                self._damage_unit(side, au, self_d, source_side=-1)
                if au.deff > 0 and not self.done:
                    au.apply_perm_buff(atk_g, 0)
        elif k == "extend_all_burns_1r":
            add_r = max(1, int(op.get("dur", 1)))
            ping_b = max(1, int(op.get("v1", 3))) + sp
            for eu_b in list(opp.board_units()):
                if not eu_b.spell_immune and eu_b.deff > 0 and eu_b.burn_turns > 0:
                    eu_b.burn_turns += add_r
                    self._damage_unit(1 - side, eu_b, ping_b, source_side=side, is_aoe=True)
        elif k == "dmg_enemy_center_6":
            dmg_c = max(1, int(op.get("v1", 6))) + sp
            for sl_c in (2, 3):
                eu_c = opp.board[sl_c]
                if eu_c is not None and not eu_c.spell_immune and eu_c.deff > 0:
                    self._damage_unit(1 - side, eu_c, dmg_c, source_side=side, is_aoe=True)
        elif k == "bounty_strike_mana":
            t = self._pick_enemy_target(side, slot)
            if t is not None and not t.spell_immune:
                dmg_b = max(1, int(op.get("v1", 11))) + sp
                self._damage_unit(1 - side, t, dmg_b, source_side=side)
                if t.deff <= 0 and not self.done:
                    p.temp_mana += max(1, int(op.get("v2", 2)))
        elif k == "exec_damaged_enemy_12":
            t = self._pick_enemy_target(side, slot)
            if t is not None and not t.spell_immune:
                base_d = max(1, int(op.get("v1", 8)))
                is_vuln = (t.deff < t.max_def) or (t.burn_turns > 0)
                dmg_e = (base_d * 2 if is_vuln else base_d) + sp
                self._damage_unit(1 - side, t, dmg_e, source_side=side)
        elif k == "dmg_leader_if_opp_below_200":
            thresh = max(1, int(op.get("cap", 200)))
            dmg_f = (max(1, int(op.get("v2", 28))) if opp.hp <= thresh else max(1, int(op.get("v1", 15)))) + sp
            self._damage_commander(1 - side, dmg_f, source_side=side)
        elif k == "dmg_leader_per_enemy_5":
            cnt_e = opp.board_count()
            if cnt_e > 0:
                dmg_pe = cnt_e * max(1, int(op.get("v1", 6))) + sp
                self._damage_commander(1 - side, dmg_pe, source_side=side)
        elif k == "ember_splash_adj":
            t = self._pick_enemy_target(side, slot)
            if t is not None and not t.spell_immune:
                t_sl = t.slot
                main_d = max(1, int(op.get("v1", 8))) + sp
                adj_d = max(1, int(op.get("v2", 4))) + sp
                self._damage_unit(1 - side, t, main_d, source_side=side)
                for asl in (t_sl - 1, t_sl + 1):
                    if 0 <= asl < BOARD_SLOTS and opp.board[asl] is not None and not opp.board[asl].spell_immune and opp.board[asl].deff > 0:
                        self._damage_unit(1 - side, opp.board[asl], adj_d, source_side=side, is_aoe=True)
        elif k == "titan_scorch_30pct":
            t = self._pick_enemy_target(side, slot)
            if t is not None and not t.spell_immune:
                dmg_ts = max(max(1, int(op.get("v1", 6))), pct_of(t.max_def, max(1, int(op.get("pct", 35))))) + sp
                self._damage_unit(1 - side, t, dmg_ts, source_side=side)
        elif k == "overkill_cannon_ally_atk":
            t = self._pick_enemy_target(side, slot)
            allies_atk = [au for au in p.board_units() if not au.is_barrier and au.atk > 0]
            if t is not None and not t.spell_immune and allies_atk:
                best_a = max(self._effective_atk(side, au) for au in allies_atk)
                dmg_oc = best_a + sp
                pre_d = t.deff
                self._damage_unit(1 - side, t, dmg_oc, source_side=side)
                ov_c = max(0, dmg_oc - pre_d)
                if ov_c > 0 and not self.done:
                    self._damage_commander(1 - side, ov_c, source_side=side)
        elif k == "random_bolts_fire":
            n_b = max(1, int(op.get("cnt", 4)))
            d_b = max(1, int(op.get("v1", 6))) + sp
            for _ in range(n_b):
                if self.done:
                    break
                eus_b = [eu for eu in opp.board_units() if not eu.is_spy and not eu.spell_immune and eu.deff > 0]
                if eus_b:
                    self._damage_unit(1 - side, self.rng.choice(eus_b), d_b, source_side=side)
                else:
                    self._damage_commander(1 - side, d_b, source_side=side)
        elif k == "aoe_burn_all_2r":
            dur_ab = max(1, int(op.get("dur", 2)))
            for eu_b in list(opp.board_units()):
                if not eu_b.spell_immune and eu_b.deff > 0:
                    self._apply_status(1 - side, eu_b, "burn", dur_ab, source_side=side)
        elif k == "break_reflect_evasion_1t":
            ping_re = max(1, int(op.get("v1", 6))) + sp
            for eu_re in list(opp.board_units()):
                if not eu_re.spell_immune and eu_re.deff > 0 and (eu_re.reflect_pct > 0 or eu_re.reflect_flat > 0 or eu_re.evasion_pct > 0 or eu_re.evasion_turns > 0):
                    eu_re.reflect_pct = 0
                    eu_re.reflect_flat = 0
                    eu_re.evasion_pct = 0
                    eu_re.evasion_turns = 0
                    self._damage_unit(1 - side, eu_re, ping_re, source_side=side, is_aoe=True)
        elif k == "dmg_leader_per_own_hand_5":
            cnt_h = len(p.hand)
            if cnt_h > 0:
                self._damage_commander(1 - side, cnt_h * max(1, int(op.get("v1", 5))) + sp, source_side=side)
        elif k == "solar_strike_blood":
            hp_c = max(1, int(op.get("self_dmg", 15)))
            if p.hp > hp_c:
                self._damage_commander(side, hp_c, source_side=-1)
                if not self.done:
                    self._damage_commander(1 - side, max(1, int(op.get("v1", 34))) + sp, source_side=side)
        elif k == "aoe_enemy_and_leader_10":
            dmg_v = max(1, int(op.get("v1", 10))) + sp
            for eu_v in list(opp.board_units()):
                if not eu_v.spell_immune and eu_v.deff > 0:
                    self._damage_unit(1 - side, eu_v, dmg_v, source_side=side, is_aoe=True)
            if not self.done:
                self._damage_commander(1 - side, dmg_v, source_side=side)
        elif k == "detonate_burns_x2":
            mult_b = max(1, int(op.get("v1", 2)))
            for eu_db in list(opp.board_units()):
                if not eu_db.spell_immune and eu_db.deff > 0 and eu_db.burn_turns > 0:
                    rem_b = eu_db.burn_turns * 6
                    eu_db.burn_turns = 0
                    eu_db.burn = 0
                    self._damage_unit(1 - side, eu_db, rem_b * mult_b + sp, source_side=side, is_aoe=True)
        elif k == "meteor_shatter_barriers":
            base_m = max(1, int(op.get("v1", 12)))
            for eu_m in list(opp.board_units()):
                if not eu_m.spell_immune and eu_m.deff > 0:
                    dm = (base_m * 2 if (eu_m.is_barrier or eu_m.taunt) else base_m) + sp
                    self._damage_unit(1 - side, eu_m, dm, source_side=side, is_aoe=True)
        elif k == "arena_firestorm_16_burn":
            dmg_fs = max(1, int(op.get("v1", 16))) + sp
            dur_fs = max(1, int(op.get("dur", 2)))
            for eu_fs in list(opp.board_units()):
                if not eu_fs.spell_immune and eu_fs.deff > 0:
                    self._damage_unit(1 - side, eu_fs, dmg_fs, source_side=side, is_aoe=True)
                    if eu_fs.deff > 0 and not self.done:
                        self._apply_status(1 - side, eu_fs, "burn", dur_fs, source_side=side)
        elif k == "triple_blaze_3x12":
            hits_tb = max(1, int(op.get("cnt", 3)))
            dmg_tb = max(1, int(op.get("v1", 12))) + sp
            elig_tb = [eu for eu in opp.board_units() if not eu.is_spy and not eu.spell_immune and eu.deff > 0]
            self.rng.shuffle(elig_tb)
            chosen_tb = elig_tb[:hits_tb]
            for eu_tb in chosen_tb:
                if not self.done and eu_tb.deff > 0:
                    self._damage_unit(1 - side, eu_tb, dmg_tb, source_side=side)
            leftover = hits_tb - len(chosen_tb)
            if leftover > 0 and not self.done:
                self._damage_commander(1 - side, leftover * dmg_tb, source_side=side)
        elif k == "pyro_apocalypse_both_18":
            dmg_pa = max(1, int(op.get("v1", 18))) + sp
            per_kill = max(1, int(op.get("v2", 8)))
            kills_pa = 0
            for bs_pa in (side, 1 - side):
                for u_pa in list(self.players[bs_pa].board_units()):
                    if not self.done and u_pa.deff > 0 and (bs_pa == side or not u_pa.spell_immune):
                        self._damage_unit(bs_pa, u_pa, dmg_pa, source_side=side, is_aoe=True)
                        if bs_pa == (1 - side) and u_pa.deff <= 0:
                            kills_pa += 1
            if kills_pa > 0 and not self.done:
                self._damage_commander(1 - side, kills_pa * per_kill, source_side=side)
        elif k == "pyroclasm_20pct_leader":
            pct_pc = max(1, int(op.get("pct", 20)))
            min_pc = max(1, int(op.get("v1", 25)))
            cap_pc = max(min_pc, int(op.get("cap", 60)))
            dmg_pc = min(cap_pc, max(min_pc, pct_of(opp.hp, pct_pc))) + sp
            self._damage_commander(1 - side, dmg_pc, source_side=side)
        elif k == "supernova_allies_atk_haste":
            atk_sn = max(1, int(op.get("atk", 6)))
            for au_sn in p.board_units():
                if not au_sn.is_barrier:
                    au_sn.apply_perm_buff(atk_sn, 0)
                    if au_sn.can_ever_attack():
                        au_sn.haste = True
                        au_sn.can_attack = True
        elif k == "starfire_cataclysm_t7":
            dmg_aoe = max(1, int(op.get("v1", 22))) + sp
            dmg_face = max(1, int(op.get("v2", 35))) + sp
            dur_sc = max(1, int(op.get("dur", 3)))
            for eu_sc in list(opp.board_units()):
                if not eu_sc.spell_immune and eu_sc.deff > 0:
                    self._damage_unit(1 - side, eu_sc, dmg_aoe, source_side=side, is_aoe=True)
                    if eu_sc.deff > 0 and not self.done:
                        self._apply_status(1 - side, eu_sc, "burn", dur_sc, source_side=side)
            if not self.done:
                self._damage_commander(1 - side, dmg_face, source_side=side)
        elif k == "poison_single_perm":
            t = self._pick_enemy_target(side, slot)
            if t is not None and not t.spell_immune:
                self._apply_status(1 - side, t, "poison", 1, source_side=side)
        elif k == "bleed_single_3r":
            t = self._pick_enemy_target(side, slot)
            if t is not None and not t.spell_immune and not t.is_barrier:
                self._apply_status(1 - side, t, "bleed", max(1, int(op.get("dur", 3))), source_side=side)
        elif k == "grant_on_hit_poison":
            au = self._pick_ally_target(side, slot)
            if au is not None and not au.is_barrier:
                au.on_hit_poison = max(au.on_hit_poison, 3)
        elif k == "corrode_enemy_max_def_6":
            t = self._pick_enemy_target(side, slot)
            if t is not None and not t.spell_immune:
                dmg_d = max(1, int(op.get("v1", 6))) + sp
                self._damage_unit(1 - side, t, dmg_d, source_side=side)
                if t.deff > 0:
                    self._apply_status(1 - side, t, "anti_heal", 2, source_side=side)
                p.telemetry.disruptions_applied += 1
        elif k == "apply_vulnerable_1r":
            t = self._pick_enemy_target(side, slot)
            if t is not None and not t.spell_immune and not t.status_immune:
                t.vulnerable_turns = max(t.vulnerable_turns, max(1, int(op.get("dur", 1))))
                p.telemetry.disruptions_applied += 1
        elif k == "apply_contagion_3r":
            t = self._pick_enemy_target(side, slot)
            if t is not None and not t.spell_immune and not t.is_barrier:
                self._apply_status(1 - side, t, "contagion", max(1, int(op.get("dur", 3))), source_side=side)
        elif k == "anti_heal_leader_1r":
            opp.anti_heal_turns = max(opp.anti_heal_turns, max(1, int(op.get("dur", 1))))
            p.telemetry.disruptions_applied += 1
        elif k == "blighted_fang_strike":
            t = self._pick_enemy_target(side, slot)
            if t is not None and not t.spell_immune:
                has_dot = (t.poison > 0 or t.bleed > 0 or t.contagion_turns > 0)
                dmg_bf = (max(1, int(op.get("v2", 15))) if has_dot else max(1, int(op.get("v1", 7)))) + sp
                self._damage_unit(1 - side, t, dmg_bf, source_side=side)
        elif k == "bleed_two_random_3r":
            dur_bt = max(1, int(op.get("dur", 3)))
            cands_bt = [eu for eu in opp.board_units() if not eu.is_barrier and not eu.spell_immune and eu.deff > 0]
            self.rng.shuffle(cands_bt)
            for eu_bt in cands_bt[:max(1, int(op.get("cnt", 2)))]:
                self._apply_status(1 - side, eu_bt, "bleed", dur_bt, source_side=side)
        elif k == "trigger_all_dots_now":
            for eu_td in list(opp.board_units()):
                if not eu_td.spell_immune and eu_td.deff > 0:
                    tot_dot = (3 if eu_td.poison > 0 else 0) + (5 if eu_td.bleed > 0 else 0) + (2 if eu_td.contagion_turns > 0 else 0)
                    if tot_dot > 0:
                        self._damage_unit(1 - side, eu_td, tot_dot, source_side=side, is_dot=True)
        elif k == "sleep_enemy_2r":
            t = self._pick_enemy_target(side, slot)
            if t is not None and not t.spell_immune:
                self._apply_status(1 - side, t, "sleep", max(1, int(op.get("dur", 2))), source_side=side)
        elif k == "blind_and_poison_enemy":
            t = self._pick_enemy_target(side, slot)
            if t is not None and not t.spell_immune:
                self._apply_status(1 - side, t, "blind", max(1, int(op.get("dur", 1))), source_side=side)
                self._apply_status(1 - side, t, "poison", 1, source_side=side)
        elif k == "poison_target_and_adj":
            t = self._pick_enemy_target(side, slot)
            if t is not None and not t.spell_immune:
                t_sl = t.slot
                for psl in (t_sl - 1, t_sl, t_sl + 1):
                    if 0 <= psl < BOARD_SLOTS and opp.board[psl] is not None and not opp.board[psl].spell_immune and opp.board[psl].deff > 0:
                        self._apply_status(1 - side, opp.board[psl], "poison", 1, source_side=side)
        elif k == "aoe_bleed_all_3r":
            dur_ba = max(1, int(op.get("dur", 3)))
            for eu_b in list(opp.board_units()):
                if not eu_b.is_barrier and not eu_b.spell_immune and eu_b.deff > 0:
                    self._apply_status(1 - side, eu_b, "bleed", dur_ba, source_side=side)
        elif k == "acid_melt_halve_max_def":
            t = self._pick_enemy_target(side, slot)
            if t is not None and not t.spell_immune:
                pct_am = max(1, int(op.get("pct", 40)))
                dmg_am = max(6, pct_of(t.deff, pct_am)) + sp
                self._damage_unit(1 - side, t, dmg_am, source_side=side)
                if t.deff > 0 and not t.status_immune:
                    t.vulnerable_turns = max(t.vulnerable_turns, 2)
                p.telemetry.disruptions_applied += 2
        elif k == "mercy_kill_dot_below_50":
            t = self._pick_enemy_target(side, slot)
            if t is not None and not t.spell_immune and (t.poison > 0 or t.bleed > 0 or t.contagion_turns > 0):
                thresh_mk = max(1, pct_of(t.max_def, max(1, int(op.get("pct", 50)))))
                if t.deff <= thresh_mk:
                    self._destroy_unit(1 - side, t, killer_side=side)
        elif k == "aoe_contagion_all_4r":
            dur_ca = max(1, int(op.get("dur", 4)))
            for eu_c in list(opp.board_units()):
                if not eu_c.is_barrier and not eu_c.spell_immune and eu_c.deff > 0:
                    self._apply_status(1 - side, eu_c, "contagion", dur_ca, source_side=side)
        elif k == "grant_on_hit_bleed_double_strike":
            au = self._pick_ally_target(side, slot)
            if au is not None and not au.is_barrier:
                au.on_hit_bleed = max(au.on_hit_bleed, 5)
                au.double_strike = True
        elif k == "hemorrhage_bleed_to_leader":
            u_dmg = max(1, int(op.get("v1", 6))) + sp
            l_dmg = max(1, int(op.get("v2", 8)))
            hits_hm = 0
            for eu_h in list(opp.board_units()):
                if not eu_h.spell_immune and eu_h.deff > 0 and (eu_h.poison > 0 or eu_h.bleed > 0 or eu_h.contagion_turns > 0):
                    hits_hm += 1
                    self._damage_unit(1 - side, eu_h, u_dmg, source_side=side, is_aoe=True)
            if hits_hm > 0 and not self.done:
                self._damage_commander(1 - side, hits_hm * l_dmg, source_side=side)
        elif k == "plague_spread_all":
            t = self._pick_enemy_target(side, slot)
            if t is not None and not t.spell_immune:
                for eu_ps in list(opp.board_units()):
                    if eu_ps is not t and not eu_ps.spell_immune and eu_ps.deff > 0:
                        if t.poison > 0:
                            self._apply_status(1 - side, eu_ps, "poison", 1, source_side=side)
                        if t.bleed > 0 and t.bleed_turns > 0 and not eu_ps.is_barrier:
                            self._apply_status(1 - side, eu_ps, "bleed", t.bleed_turns, source_side=side)
                        if t.contagion_turns > 0 and not eu_ps.is_barrier:
                            self._apply_status(1 - side, eu_ps, "contagion", max(1, t.contagion_turns), source_side=side)
                        if t.burn_turns > 0:
                            self._apply_status(1 - side, eu_ps, "burn", max(1, t.burn_turns), source_side=side)
        elif k == "no_heal_all_2r":
            dur_nh = max(1, int(op.get("dur", 2)))
            dmg_nh = max(1, int(op.get("v1", 6))) + sp
            opp.anti_heal_turns = max(opp.anti_heal_turns, dur_nh)
            for eu_nh in list(opp.board_units()):
                if not eu_nh.spell_immune and eu_nh.deff > 0:
                    self._apply_status(1 - side, eu_nh, "anti_heal", dur_nh, source_side=side)
                    self._damage_unit(1 - side, eu_nh, dmg_nh, source_side=side, is_aoe=True)
        elif k == "shifting_curse_heavy_8":
            t = self._pick_enemy_target(side, slot)
            if t is not None and not t.spell_immune:
                self._damage_unit(1 - side, t, 6 + sp, source_side=side)
                if t.deff > 0:
                    if not t.is_barrier:
                        self._apply_status(1 - side, t, "contagion", 4, source_side=side)
                    self._apply_status(1 - side, t, "poison", 1, source_side=side)
                p.telemetry.disruptions_applied += 2
        elif k == "plague_cloud_poison_vuln_all":
            dur_pv = max(1, int(op.get("dur", 1)))
            for eu_pv in list(opp.board_units()):
                if not eu_pv.spell_immune and eu_pv.deff > 0:
                    self._apply_status(1 - side, eu_pv, "poison", 1, source_side=side)
                    if not eu_pv.status_immune:
                        eu_pv.vulnerable_turns = max(eu_pv.vulnerable_turns, dur_pv)
        elif k == "black_pestilence_triple_dot":
            top2_bp = sorted([eu for eu in opp.board_units() if not eu.spell_immune and eu.deff > 0], key=lambda x: (x.mana, x.atk + x.deff), reverse=True)[:max(1, int(op.get("cnt", 2)))]
            for eu_bp in top2_bp:
                self._apply_status(1 - side, eu_bp, "poison", 1, source_side=side)
                if not eu_bp.is_barrier:
                    self._apply_status(1 - side, eu_bp, "bleed", 3, source_side=side)
                    self._apply_status(1 - side, eu_bp, "contagion", 4, source_side=side)
        elif k == "corrode_all_enemies_30pct":
            pct_ca = max(1, int(op.get("pct", 30)))
            for eu_ca in list(opp.board_units()):
                if not eu_ca.spell_immune and eu_ca.deff > 0:
                    dmg_ca = max(4, pct_of(eu_ca.deff, pct_ca)) + sp
                    self._damage_unit(1 - side, eu_ca, dmg_ca, source_side=side, is_aoe=True)
                    if eu_ca.deff > 0:
                        self._apply_status(1 - side, eu_ca, "anti_heal", 2, source_side=side)
            p.telemetry.disruptions_applied += 2
        elif k == "mass_sleep_and_blind_2r":
            dur_sl = max(1, int(op.get("dur", 2)))
            for eu_sb in list(opp.board_units()):
                if not eu_sb.spell_immune and eu_sb.deff > 0:
                    if eu_sb.poison > 0 or eu_sb.bleed > 0 or eu_sb.contagion_turns > 0:
                        self._apply_status(1 - side, eu_sb, "sleep", dur_sl, source_side=side)
                    else:
                        self._apply_status(1 - side, eu_sb, "blind", 1, source_side=side)
        elif k == "plague_drain_exec_heal":
            heal_k = max(1, int(op.get("v1", 15)))
            kills_pd = 0
            for eu_pd in list(opp.board_units()):
                if not eu_pd.spell_immune and eu_pd.deff > 0:
                    aff_cnt = (1 if eu_pd.poison > 0 else 0) + (1 if eu_pd.bleed > 0 else 0) + (1 if eu_pd.contagion_turns > 0 else 0)
                    if aff_cnt >= 2:
                        self._destroy_unit(1 - side, eu_pd, killer_side=side)
                        kills_pd += 1
            if kills_pd > 0 and not self.done:
                self._heal_commander_with_hooks(side, kills_pd * heal_k)
        elif k == "eternal_viper_doom_t7":
            dmg_vd = max(1, int(op.get("v1", 20))) + sp
            for eu_vd in list(opp.board_units()):
                if not eu_vd.spell_immune and eu_vd.deff > 0:
                    self._apply_status(1 - side, eu_vd, "poison", 1, source_side=side)
                    if not eu_vd.is_barrier:
                        self._apply_status(1 - side, eu_vd, "bleed", 3, source_side=side)
                        self._apply_status(1 - side, eu_vd, "contagion", 4, source_side=side)
                    self._damage_unit(1 - side, eu_vd, dmg_vd, source_side=side, is_aoe=True)
        elif k == "buff_ally_def_7":
            au = self._pick_ally_target(side, slot)
            if au is not None:
                au.apply_perm_buff(0, max(1, int(op.get("deff", 7))))
        elif k == "grant_taunt_perm":
            au = self._pick_ally_target(side, slot)
            if au is not None and not au.stealth:
                au.taunt = True
        elif k == "grant_reflect_50_perm":
            au = self._pick_ally_target(side, slot)
            if au is not None:
                au.reflect_pct = 50
        elif k == "root_enemy_2r":
            t = self._pick_enemy_target(side, slot)
            if t is not None and not t.spell_immune:
                self._apply_status(1 - side, t, "root", max(1, int(op.get("dur", 2))), source_side=side)
        elif k == "fortify_barriers_taunts_5":
            def_b = max(1, int(op.get("deff", 5)))
            for au in p.board_units():
                if au.is_barrier or au.taunt:
                    au.apply_perm_buff(0, def_b)
        elif k == "grant_armor_reduce_3_perm":
            au = self._pick_ally_target(side, slot)
            if au is not None:
                au.dmg_reduce_flat += max(1, int(op.get("v1", 3)))
        elif k == "fortify_center_allies_4":
            def_c = max(1, int(op.get("deff", 4)))
            for ci in (2, 3):
                if p.board[ci] is not None and p.board[ci].deff > 0:
                    p.board[ci].apply_perm_buff(0, def_c)
        elif k == "leader_face_recoil_50_1r":
            p.leader_face_recoil_turns = max(p.leader_face_recoil_turns, max(1, int(op.get("dur", 1))))
        elif k == "summon_real_barrier_t2":
            if p.empty_slots() and p.board_count() < p.board_limit():
                b_tier = max(1, int(op.get("v1", 2)))
                b_pool = [c for c in self.db.cards.values() if c.type == "monster" and c.is_barrier and c.tier == b_tier]
                if b_pool:
                    rb = self.rng.choice(b_pool)
                    self._spawn_token(side, rb.atk, rb.deff, name=rb.name, slot=p.empty_slots()[0], tribe=rb.tribe, spawn_id=rb.id, use_card_stats=True)
        elif k == "grant_spell_immune_perm":
            au = self._pick_ally_target(side, slot)
            if au is not None:
                au.spell_immune = True
                au.spell_immune_temp_turns = 0
        elif k == "def_slam_single_50":
            t = self._pick_enemy_target(side, slot)
            top_d = max((au.deff for au in p.board_units()), default=0)
            if t is not None and not t.spell_immune and top_d > 0:
                dmg_ds = min(max(1, int(op.get("cap", 22))), max(1, pct_of(top_d, max(1, int(op.get("pct", 50)))))) + sp
                self._damage_unit(1 - side, t, dmg_ds, source_side=side)
        elif k == "grant_undying_1r":
            au = self._pick_ally_target(side, slot)
            if au is not None:
                au.undying_turns = max(au.undying_turns, max(1, int(op.get("dur", 1))))
        elif k == "phalanx_def5_center_taunt":
            def_p = max(1, int(op.get("deff", 5)))
            for au in p.board_units():
                au.apply_perm_buff(0, def_p)
            for ci in (2, 3):
                if p.board[ci] is not None and p.board[ci].deff > 0 and not p.board[ci].stealth:
                    p.board[ci].taunt = True
        elif k == "grant_damage_cap_armor_8":
            au = self._pick_ally_target(side, slot)
            cap_a = max(1, int(op.get("v1", 8)))
            if au is not None:
                au.damage_cap_armor = cap_a if au.damage_cap_armor <= 0 else min(au.damage_cap_armor, cap_a)
        elif k == "grant_spell_intercept_perm":
            au = self._pick_ally_target(side, slot)
            if au is not None:
                au.spell_intercept_dmg = max(1, int(op.get("v1", 8)))
        elif k == "retribution_seal_50_atk":
            eus_rs = [eu for eu in opp.board_units() if not eu.is_barrier and not eu.spell_immune and eu.deff > 0 and eu.atk > 0]
            if eus_rs:
                st_rs = max(eus_rs, key=lambda x: (self._effective_atk(1 - side, x), x.deff))
                dmg_rs = max(1, pct_of(self._effective_atk(1 - side, st_rs), 50)) + sp
                self._damage_unit(1 - side, st_rs, dmg_rs, source_side=side)
            for au in p.board_units():
                if au.is_barrier:
                    au.reflect_pct = 50
        elif k == "def_slam_cleave_60":
            t = self._pick_enemy_target(side, slot)
            top_d = max((au.deff for au in p.board_units()), default=0)
            if t is not None and not t.spell_immune and top_d > 0:
                t_sl = t.slot
                main_dc = min(max(1, int(op.get("cap", 28))), max(1, pct_of(top_d, max(1, int(op.get("pct", 60)))))) + sp
                adj_dc = max(1, pct_of(main_dc, 50))
                self._damage_unit(1 - side, t, main_dc, source_side=side)
                for asl in (t_sl - 1, t_sl + 1):
                    if 0 <= asl < BOARD_SLOTS and opp.board[asl] is not None and not opp.board[asl].spell_immune and opp.board[asl].deff > 0:
                        self._damage_unit(1 - side, opp.board[asl], adj_dc, source_side=side, is_aoe=True)
        elif k == "summon_real_barrier_t4":
            if p.empty_slots() and p.board_count() < p.board_limit():
                b_tier = max(1, int(op.get("v1", 4)))
                b_pool = [c for c in self.db.cards.values() if c.type == "monster" and c.is_barrier and c.tier == b_tier]
                if b_pool:
                    rb = self.rng.choice(b_pool)
                    self._spawn_token(side, rb.atk, rb.deff, name=rb.name, slot=p.empty_slots()[0], tribe=rb.tribe, spawn_id=rb.id, use_card_stats=True)
        elif k == "copy_highest_def_to_ally":
            au = self._pick_ally_target(side, slot)
            all_u = list(p.board_units()) + list(opp.board_units())
            max_d = max((u.deff for u in all_u), default=0)
            if au is not None and max_d > au.deff:
                au.apply_perm_buff(0, max_d - au.deff)
        elif k == "all_allies_armor4_cleanse":
            arm_v = max(1, int(op.get("v1", 4)))
            for au in p.board_units():
                au.dmg_reduce_flat += arm_v
                au.cleanse()
        elif k == "barrier_sum_aoe_40":
            b_sum = sum(au.deff for au in p.board_units() if au.is_barrier)
            if b_sum > 0:
                aoe_d = min(int(op.get("cap", 28)), max(1, pct_of(b_sum, int(op.get("pct", 40)))))
            else:
                aoe_d = max(1, int(op.get("v1", 6)))
            for eu in list(opp.board_units()):
                if not eu.spell_immune and eu.deff > 0:
                    self._damage_unit(1 - side, eu, aoe_d, source_side=side, is_aoe=True)
        elif k == "all_allies_half_dmg_1r":
            dur_h = max(1, int(op.get("dur", 1)))
            for au in p.board_units():
                au.half_dmg_turns = max(au.half_dmg_turns, dur_h)
        elif k == "double_ally_def_taunt":
            au = self._pick_ally_target(side, slot)
            if au is not None:
                add_d = min(int(op.get("cap", 35)), max(0, au.deff))
                if add_d > 0:
                    au.apply_perm_buff(0, add_d)
                if not au.stealth:
                    au.taunt = True
        elif k == "summon_two_real_barriers_t3":
            b_tier = max(1, int(op.get("v1", 3)))
            cnt_b = max(1, int(op.get("cnt", 2)))
            b_pool = [c for c in self.db.cards.values() if c.type == "monster" and c.is_barrier and c.tier == b_tier]
            if b_pool:
                for _ in range(cnt_b):
                    empties = p.empty_slots()
                    if not empties or p.board_count() >= p.board_limit():
                        break
                    rb = self.rng.choice(b_pool)
                    self._spawn_token(side, rb.atk, rb.deff, name=rb.name, slot=empties[0], tribe=rb.tribe, spawn_id=rb.id, use_card_stats=True)
        elif k == "siphon_enemy_atk_to_ally_def":
            pct_s = max(1, int(op.get("pct", 50)))
            cap_s = max(1, int(op.get("cap", 45)))
            drained = 0
            for eu in opp.board_units():
                if not eu.spell_immune and eu.atk > 0:
                    cut = min(eu.atk, max(1, pct_of(eu.atk, pct_s)))
                    eu.atk = max(0, eu.atk - cut)
                    drained += cut
            if drained > 0:
                allies_b = list(p.board_units())
                if allies_b:
                    top_a = max(allies_b, key=lambda x: x.deff)
                    top_a.apply_perm_buff(0, min(cap_s, drained))
        elif k == "total_board_def_aoe_face_50":
            tot_d = sum(au.deff for au in p.board_units())
            if tot_d > 0:
                aoe_f = min(int(op.get("cap", 50)), max(1, pct_of(tot_d, int(op.get("pct", 50)))))
                for eu in list(opp.board_units()):
                    if not eu.spell_immune and eu.deff > 0:
                        self._damage_unit(1 - side, eu, aoe_f, source_side=side, is_aoe=True)
                self._damage_commander(1 - side, aoe_f, source_side=side)
        elif k == "copy_enemy_deck_card":
            if opp.deck and len(p.hand) < p.hand_limit():
                cid_cp = self.rng.choice(opp.deck)
                p.hand.append(HandCard(card_id=cid_cp, cost_mod=0))
                p.telemetry.cards_drawn += 1
        elif k == "grant_stealth_1r":
            au = self._pick_ally_target(side, slot)
            if au is not None:
                au.stealth = True
                au.stealth_turns = max(au.stealth_turns, max(1, int(op.get("dur", 1))))
        elif k == "grant_evasion_1r":
            au = self._pick_ally_target(side, slot)
            if au is not None:
                au.evasion_turns = max(au.evasion_turns, max(1, int(op.get("dur", 1))))
        elif k == "steal_atk_3_to_weakest_ally":
            t = self._pick_enemy_target(side, slot)
            if t is not None and not t.spell_immune:
                steal_v = min(t.atk, max(1, int(op.get("v1", 3))))
                if steal_v > 0:
                    t.atk = max(0, t.atk - steal_v)
                    elig = [au for au in p.board_units() if not au.is_barrier]
                    if elig:
                        wk = min(elig, key=lambda x: x.atk)
                        wk.apply_perm_buff(steal_v, 0)
        elif k == "mirage_lane_swap_enemy":
            t = self._pick_enemy_target(side, slot)
            if t is not None and not t.spell_immune:
                allies_m = list(p.board_units())
                if allies_m:
                    best_a = max(allies_m, key=lambda x: (x.atk, x.deff))
                    dst = best_a.slot
                    src = t.slot
                    if 0 <= dst < BOARD_SLOTS and 0 <= src < BOARD_SLOTS and dst != src:
                        other = opp.board[dst]
                        opp.board[dst] = t
                        t.slot = dst
                        opp.board[src] = other
                        if other is not None:
                            other.slot = src
                        p.telemetry.disruptions_applied += 1
        elif k == "thief_recall_ally_disc1":
            au = self._pick_ally_target(side, slot)
            if au is not None and not au.is_token and au.card_id > 0 and len(p.hand) < p.hand_limit():
                p.board[au.slot] = None
                base_c = self.db.get(au.card_id)
                disc_m = 0
                if au.card_id not in p.recalled_discounted_ids and base_c.mana > 1:
                    p.recalled_discounted_ids.add(au.card_id)
                    disc_m = -1
                p.hand.append(HandCard(card_id=au.card_id, cost_mod=disc_m))
        elif k == "copy_last_enemy_spell":
            if len(p.hand) < p.hand_limit():
                cid_sp = opp.last_spell_played_id
                if cid_sp <= 0:
                    sp_deck = [cid for cid in opp.deck if self.db.get(cid).type == "spell"]
                    if sp_deck:
                        cid_sp = self.rng.choice(sp_deck)
                if cid_sp > 0:
                    p.hand.append(HandCard(card_id=cid_sp, cost_mod=0))
                    p.telemetry.cards_drawn += 1
        elif k == "phantom_copy_ally_50":
            au = self._pick_ally_target(side, slot)
            cap_t = int(op.get("cap", 3))
            if au is not None and au.tier <= cap_t and p.empty_slots() and p.board_count() < p.board_limit():
                pct_c = int(op.get("pct", 50))
                pa = 0 if au.is_barrier else max(1, pct_of(au.atk, pct_c))
                pd = max(1, pct_of(au.deff, pct_c))
                self._spawn_token(side, pa, pd, name=f"Phantom {au.name}", slot=p.empty_slots()[0], tribe=au.tribe)
                p.telemetry.clones_made += 1
        elif k == "buff_heist_50":
            t = self._pick_enemy_target(side, slot)
            if t is not None and not t.spell_immune:
                add_a = max(0, t.atk - t.base_atk)
                add_d = max(0, t.deff - t.base_def)
                if add_a > 0:
                    t.atk = t.base_atk
                if add_d > 0:
                    t.deff = t.base_def
                    t.max_def = min(t.max_def, t.base_def)
                if add_a > 0 or add_d > 0:
                    cap_bh = int(op.get("cap", 8))
                    ga = min(cap_bh, pct_of(add_a, 50)) if add_a > 0 else 0
                    gd = min(cap_bh, pct_of(add_d, 50)) if add_d > 0 else 0
                    allies_bh = list(p.board_units())
                    if allies_bh and (ga > 0 or gd > 0):
                        best_a = max(allies_bh, key=lambda x: (x.atk + x.deff, x.tier))
                        best_a.apply_perm_buff(0 if best_a.is_barrier else ga, gd)
        elif k == "plant_spy_mana_siphon":
            empties_e = opp.empty_slots()
            if empties_e and opp.board_count() < opp.board_limit():
                sp_u = self._spawn_token(1 - side, 0, max(1, int(op.get("deff", 4))), name="Mirage Spy", slot=empties_e[0], tribe=0)
                if sp_u is not None:
                    sp_u.mana_siphon_spy = True
                    p.telemetry.disruptions_applied += 1
        elif k == "flip_enemy_atk_def":
            t = self._pick_enemy_target(side, slot)
            if t is not None and not t.spell_immune and not t.is_barrier and not t.atk_locked:
                old_a, old_d = t.atk, t.deff
                t.atk = max(0, old_d)
                t.deff = max(1, old_a)
                t.max_def = max(t.max_def, t.deff)
        elif k == "copy_strongest_enemy_grave":
            if len(p.hand) < p.hand_limit() and opp.graveyard:
                g_mons = [cid for cid in opp.graveyard if self.db.get(cid).type == "monster"]
                if g_mons:
                    best_cid = max(g_mons, key=lambda cid: (self.db.get(cid).tier, self.db.get(cid).atk + self.db.get(cid).deff))
                    p.hand.append(HandCard(card_id=best_cid, cost_mod=0))
                    p.telemetry.cards_drawn += 1
        elif k == "power_mirror_enemy_max_atk":
            au = self._pick_ally_target(side, slot, non_barrier=True)
            if au is not None and not au.is_barrier and not au.atk_locked:
                max_ea = max((eu.atk for eu in opp.board_units()), default=0)
                if max_ea > au.atk:
                    gain = min(int(op.get("cap", 10)), max_ea - au.atk)
                    if gain > 0:
                        au.apply_perm_buff(gain, 0)
        elif k == "doppelganger_enemy_t3":
            cap_dg = int(op.get("cap", 3))
            t = self._pick_enemy_target(side, slot, max_mana=cap_dg)
            if t is not None and not t.spell_immune and t.tier <= cap_dg and p.empty_slots() and p.board_count() < p.board_limit():
                self._spawn_token(side, 0 if t.is_barrier else t.base_atk, max(1, t.base_def), name=f"Doppel {t.name}", slot=p.empty_slots()[0], tribe=t.tribe)
                p.telemetry.clones_made += 1
        elif k == "brief_hijack_t2_1t":
            cap_hj = int(op.get("cap", 2))
            t = self._pick_enemy_target(side, slot, max_mana=cap_hj)
            empties = p.empty_slots()
            if t is not None and not t.spell_immune and t.tier <= cap_hj and empties and p.board_count() < p.board_limit():
                opp.board[t.slot] = None
                ns = empties[0]
                t.owner = side
                t.slot = ns
                t.temp_mc_orig_owner = 1 - side
                t.can_attack = t.can_ever_attack()
                p.board[ns] = t
                p.telemetry.disruptions_applied += 2
        elif k == "steal_highest_tier_enemy_deck":
            if opp.deck and len(p.hand) < p.hand_limit():
                best_idx = max(range(len(opp.deck)), key=lambda i: self.db.get(opp.deck[i]).tier)
                stolen_cid = opp.deck.pop(best_idx)
                p.hand.append(HandCard(card_id=stolen_cid, cost_mod=0))
                p.telemetry.cards_drawn += 1
                p.telemetry.disruptions_applied += 1
        elif k == "swap_ally_atk_with_strongest_enemy":
            au = self._pick_ally_target(side, slot, non_barrier=True)
            elig_e = [eu for eu in opp.board_units() if not eu.is_barrier and not eu.spell_immune and not eu.atk_locked]
            if au is not None and not au.is_barrier and not au.atk_locked and elig_e:
                top_e = max(elig_e, key=lambda x: (x.atk, x.tier))
                au.atk, top_e.atk = top_e.atk, au.atk
        elif k == "twin_bounce_enemy_t4":
            cap_tb = int(op.get("cap", 4))
            cnt_tb = int(op.get("cnt", 2))
            space = max(0, 10 - len(opp.hand))
            elig_b = [eu for eu in opp.board_units() if not eu.spell_immune and not eu.is_token and eu.card_id > 0 and eu.tier <= cap_tb]
            elig_b.sort(key=lambda x: (x.tier, x.atk), reverse=True)
            for eu in elig_b[:min(cnt_tb, space)]:
                opp.board[eu.slot] = None
                opp.hand.append(HandCard(card_id=eu.card_id, cost_mod=0))
                p.telemetry.disruptions_applied += 1
        elif k == "polymorph_enemy_t5":
            cap_pm = int(op.get("cap", 5))
            t = self._pick_enemy_target(side, slot, max_mana=cap_pm)
            if t is not None and not t.spell_immune and t.tier <= cap_pm:
                ts = t.slot
                sheep = MonsterUnit(
                    card_id=0, name="Sheep Token", owner=1 - side, slot=ts,
                    element=-1, tribe=-1, playstyle=-1, role=0, tier=1, mana=1,
                    atk=1, deff=1, is_token=True, summoned_turn=self.turn,
                )
                sheep.fate_link_slot = t.fate_link_slot
                opp.board[ts] = sheep
                p.telemetry.disruptions_applied += 2
        elif k == "all_allies_stealth_evasion_1r":
            dur_se = max(1, int(op.get("dur", 1)))
            for au in p.board_units():
                au.stealth = True
                au.stealth_turns = max(au.stealth_turns, dur_se)
                au.evasion_turns = max(au.evasion_turns, dur_se)
        elif k == "blood_mind_control_t3_perm":
            cap_bm = int(op.get("cap", 3))
            hp_c = max(1, int(op.get("hp_cost", 30)))
            t = self._pick_enemy_target(side, slot, max_mana=cap_bm)
            empties = p.empty_slots()
            if p.hp > hp_c and t is not None and not t.spell_immune and t.tier <= cap_bm and empties and p.board_count() < p.board_limit():
                p.hp -= hp_c
                opp.board[t.slot] = None
                ns = empties[0]
                t.owner = side
                t.slot = ns
                t.temp_mc_orig_owner = -1
                t.can_attack = False
                p.board[ns] = t
                p.telemetry.disruptions_applied += 3
        elif k == "steal_enemy_aura_keywords":
            elig_at = [eu for eu in opp.board_units() if not eu.spell_immune]
            allies_at = list(p.board_units())
            if elig_at and allies_at:
                top_e = max(elig_at, key=lambda x: (x.tier, x.atk + x.deff))
                top_a = max(allies_at, key=lambda x: (x.tier, x.atk + x.deff))
                if top_e.taunt:
                    top_e.taunt = False
                    if not top_a.stealth:
                        top_a.taunt = True
                if top_e.reflect_pct > 0:
                    top_e.reflect_pct = 0
                    top_a.reflect_pct = 50
                if top_e.evasion_pct > 0 or top_e.evasion_turns > 0:
                    ev_s = max(top_e.evasion_pct, 50 if top_e.evasion_turns > 0 else 0)
                    top_e.evasion_pct = 0
                    top_e.evasion_turns = 0
                    top_a.evasion_pct = max(top_a.evasion_pct, ev_s)
        elif k == "mirage_army_two_phantoms_t4":
            au = self._pick_ally_target(side, slot)
            cap_ma = int(op.get("cap", 4))
            cnt_ma = int(op.get("cnt", 2))
            pct_ma = int(op.get("pct", 50))
            if au is not None and au.tier <= cap_ma:
                pa = 0 if au.is_barrier else max(1, pct_of(au.atk, pct_ma))
                pd = max(1, pct_of(au.deff, pct_ma))
                for _ in range(cnt_ma):
                    empties = p.empty_slots()
                    if not empties or p.board_count() >= p.board_limit():
                        break
                    self._spawn_token(side, pa, pd, name=f"Mirage {au.name}", slot=empties[0], tribe=au.tribe)
                    p.telemetry.clones_made += 1
        elif k == "copy_two_enemy_hand_spells":
            cnt_cs = int(op.get("cnt", 2))
            e_spells = [hc.card_id for hc in opp.hand if self.db.get(hc.card_id).type == "spell"]
            if e_spells:
                self.rng.shuffle(e_spells)
                for cid_s in e_spells[:cnt_cs]:
                    if len(p.hand) >= 10:
                        break
                    p.hand.append(HandCard(card_id=cid_s, cost_mod=0))
                    p.telemetry.cards_drawn += 1
        elif k == "clone_ally_full_token":
            au = self._pick_ally_target(side, slot)
            empties = p.empty_slots()
            if au is not None and au.card_id > 0 and empties and p.board_count() < p.board_limit():
                cl = self._summon_monster(side, self.db.get(au.card_id), empties[0], is_clone=True, stat_pct=100)
                if cl is not None:
                    cl.is_token = True
                    cl.can_attack = False
                    p.telemetry.clones_made += 1
        elif k == "perm_mind_control_t5":
            cap_mc = int(op.get("cap", 5))
            t = self._pick_enemy_target(side, slot, max_mana=cap_mc)
            empties = p.empty_slots()
            if t is not None and not t.spell_immune and t.tier <= cap_mc and empties and p.board_count() < p.board_limit():
                opp.board[t.slot] = None
                ns = empties[0]
                t.owner = side
                t.slot = ns
                t.temp_mc_orig_owner = -1
                t.can_attack = False
                p.board[ns] = t
                p.telemetry.disruptions_applied += 3
        elif k == "doppelganger_enemy_t5_haste":
            cap_dg5 = int(op.get("cap", 5))
            t = self._pick_enemy_target(side, slot, max_mana=cap_dg5)
            empties = p.empty_slots()
            if t is not None and not t.spell_immune and t.tier <= cap_dg5 and t.card_id > 0 and empties and p.board_count() < p.board_limit():
                cl = self._summon_monster(side, self.db.get(t.card_id), empties[0], is_clone=True, stat_pct=100)
                if cl is not None:
                    cl.is_token = True
                    cl.can_attack = cl.can_ever_attack()
                    p.telemetry.clones_made += 1
        elif k in ("capture_enemy_to_hand_any", "perm_mind_control_any"):
            t = self._pick_enemy_target(side, slot)
            if t is not None and not t.spell_immune:
                opp.board[t.slot] = None
                if not t.is_token and t.card_id > 0 and len(p.hand) < p.hand_limit():
                    p.add_to_hand(t.card_id, cost_mod=-2, is_copied=True)
                p.telemetry.disruptions_applied += 3
        elif k == "destiny_theft_two_haste_dbl":
            cnt_dt = int(op.get("cnt", 2))
            cands_dt = [eu for eu in opp.board_units() if not eu.spell_immune]
            cands_dt.sort(key=lambda x: (x.tier, x.atk), reverse=True)
            for t in cands_dt[:cnt_dt]:
                empties = p.empty_slots()
                if not empties or p.board_count() >= p.board_limit():
                    break
                opp.board[t.slot] = None
                ns = empties[0]
                t.owner = side
                t.slot = ns
                t.temp_mc_orig_owner = 1 - side
                t.can_attack = t.can_ever_attack()
                if not t.is_barrier:
                    t.double_strike_temp = True
                p.board[ns] = t
                p.telemetry.disruptions_applied += 3
        elif k == "clone_ally_two_full_haste":
            au = self._pick_ally_target(side, slot)
            cnt_c2 = int(op.get("cnt", 2))
            if au is not None and au.card_id > 0:
                for _ in range(cnt_c2):
                    empties = p.empty_slots()
                    if not empties or p.board_count() >= p.board_limit():
                        break
                    cl = self._summon_monster(side, self.db.get(au.card_id), empties[0], is_clone=True, stat_pct=100)
                    if cl is not None:
                        cl.is_token = True
                        cl.can_attack = cl.can_ever_attack()
                        p.telemetry.clones_made += 1
        elif k == "summon_deck_monster_t1":
            t_req = int(op.get("v1", 1))
            empties = p.empty_slots()
            if empties and p.board_count() < p.board_limit() and p.deck:
                idxs = [i for i, cid in enumerate(p.deck) if self.db.get(cid).type == "monster" and not self.db.get(cid).is_barrier and self.db.get(cid).tier == t_req]
                if idxs:
                    pick_i = self.rng.choice(idxs)
                    cid_s = p.deck.pop(pick_i)
                    u_s = self._summon_monster(side, self.db.get(cid_s), empties[0])
                    if u_s is not None:
                        u_s.can_attack = False
        elif k == "pack_howl_all_atk_2":
            atk_p = max(1, int(op.get("atk", 2)))
            for au in p.board_units():
                if not au.is_barrier and not au.atk_locked:
                    au.apply_perm_buff(atk_p, 0)
        elif k == "swift_deck_clone_t1_ephemeral":
            t_req = int(op.get("v1", 1))
            empties = p.empty_slots()
            if empties and p.board_count() < p.board_limit() and p.deck:
                cands = [cid for cid in p.deck if self.db.get(cid).type == "monster" and not self.db.get(cid).is_barrier and self.db.get(cid).tier == t_req]
                if cands:
                    cid_c = self.rng.choice(cands)
                    cl = self._summon_monster(side, self.db.get(cid_c), empties[0], is_clone=True, stat_pct=100)
                    if cl is not None:
                        cl.is_token = True
                        cl.can_attack = cl.can_ever_attack()
                        cl.ephemeral_die_eot = True
                        p.telemetry.clones_made += 1
        elif k == "pack_solidarity_per_ally":
            au = self._pick_ally_target(side, slot)
            if au is not None:
                others = max(0, p.board_count() - 1)
                cap_ps = int(op.get("cap", 5))
                gain = min(cap_ps, others)
                if gain > 0:
                    au.apply_perm_buff(0 if (au.is_barrier or au.atk_locked) else gain, gain)
        elif k == "swarm_spark_mana_2_if_3":
            req_n = int(op.get("v2", 3))
            if p.board_count() >= req_n:
                p.temp_mana += max(1, int(op.get("v1", 2)))
        elif k == "tutor_deck_monster_t1":
            t_req = int(op.get("v1", 1))
            if len(p.hand) < p.hand_limit() and p.deck:
                for i, cid in enumerate(p.deck):
                    cd = self.db.get(cid)
                    if cd.type == "monster" and cd.tier == t_req:
                        p.deck.pop(i)
                        p.hand.append(HandCard(card_id=cid, cost_mod=0))
                        p.telemetry.cards_drawn += 1
                        break
        elif k == "tactical_harvest_sac_draw_2":
            au = self._pick_ally_target(side, slot)
            if au is not None:
                self._destroy_unit(side, au, killer_side=side, cause="spell")
                for _ in range(max(1, int(op.get("draw", 2)))):
                    if len(p.hand) < p.hand_limit():
                        self._draw_one(side)
        elif k == "burst_spawn_clone_ally_t2":
            au = self._pick_ally_target(side, slot, non_barrier=True)
            cap_bs = int(op.get("cap", 2))
            empties = p.empty_slots()
            if au is not None and not au.is_barrier and au.tier <= cap_bs and au.card_id > 0 and empties and p.board_count() < p.board_limit():
                cl = self._summon_monster(side, self.db.get(au.card_id), empties[0], is_clone=True, stat_pct=100)
                if cl is not None:
                    cl.is_token = True
                    cl.can_attack = False
                    p.telemetry.clones_made += 1
        elif k == "summon_deck_monster_t2":
            t_req = int(op.get("v1", 2))
            empties = p.empty_slots()
            if empties and p.board_count() < p.board_limit() and p.deck:
                idxs = [i for i, cid in enumerate(p.deck) if self.db.get(cid).type == "monster" and not self.db.get(cid).is_barrier and self.db.get(cid).tier == t_req]
                if idxs:
                    pick_i = self.rng.choice(idxs)
                    cid_s = p.deck.pop(pick_i)
                    u_s = self._summon_monster(side, self.db.get(cid_s), empties[0])
                    if u_s is not None:
                        u_s.can_attack = False
        elif k == "stampede_all_haste_atk_1":
            atk_st = max(1, int(op.get("atk", 1)))
            for au in p.board_units():
                if not au.is_barrier:
                    if not au.atk_locked:
                        au.apply_perm_buff(atk_st, 0)
                    au.can_attack = au.can_ever_attack()
        elif k == "tutor_two_deck_monsters_t12":
            cnt_tu = int(op.get("cnt", 2))
            cap_tu = int(op.get("cap", 2))
            for _ in range(cnt_tu):
                if len(p.hand) >= 10 or not p.deck:
                    break
                idxs = [i for i, cid in enumerate(p.deck) if self.db.get(cid).type == "monster" and self.db.get(cid).tier <= cap_tu]
                if not idxs:
                    break
                pick_i = self.rng.choice(idxs)
                cid_t = p.deck.pop(pick_i)
                p.hand.append(HandCard(card_id=cid_t, cost_mod=0))
                p.telemetry.cards_drawn += 1
        elif k == "fission_sac_summon_two_t1_deck":
            au = self._pick_ally_target(side, slot, non_barrier=True)
            cnt_fs = int(op.get("cnt", 2))
            if au is not None and not au.is_barrier and au.tier >= 2:
                self._destroy_unit(side, au, killer_side=side, cause="spell")
                for _ in range(cnt_fs):
                    empties = p.empty_slots()
                    if not empties or p.board_count() >= p.board_limit() or not p.deck:
                        break
                    idxs = [i for i, cid in enumerate(p.deck) if self.db.get(cid).type == "monster" and not self.db.get(cid).is_barrier and self.db.get(cid).tier == 1]
                    if not idxs:
                        break
                    pick_i = self.rng.choice(idxs)
                    cid_s = p.deck.pop(pick_i)
                    u_s = self._summon_monster(side, self.db.get(cid_s), empties[0])
                    if u_s is not None:
                        u_s.can_attack = False
        elif k == "flank_ambush_atk4_cleave_1t":
            atk_fl = max(1, int(op.get("atk", 4)))
            for fsl in (0, BOARD_SLOTS - 1):
                au = p.board[fsl]
                if au is not None and not au.is_barrier:
                    if not au.atk_locked:
                        au.apply_perm_buff(atk_fl, 0)
                    au.temp_cleave_1t = True
        elif k == "swarm_slot_trap_10":
            empties_e = opp.empty_slots()
            if empties_e:
                tr_sl = self.rng.choice(empties_e)
                opp.slot_traps[tr_sl] = max(opp.slot_traps[tr_sl], max(1, int(op.get("v1", 10))) + sp)
        elif k == "locust_overrun_4_per_ally":
            allies_cnt = p.board_count()
            elig_e = [eu for eu in opp.board_units() if not eu.spell_immune and eu.deff > 0]
            if allies_cnt > 0 and elig_e:
                top_e = max(elig_e, key=lambda x: (x.tier, x.atk))
                dmg_lo = min(int(op.get("cap", 24)), allies_cnt * max(1, int(op.get("v1", 4)))) + sp
                self._damage_unit(1 - side, top_e, dmg_lo, source_side=side)
        elif k in ("summon_two_deck_monsters_t1", "summon_two_deck_monsters_t2"):
            t_req = int(op.get("v1", 1 if k.endswith("t1") else 2))
            cnt_sd = int(op.get("cnt", 2))
            for _ in range(cnt_sd):
                empties = p.empty_slots()
                if not empties or p.board_count() >= p.board_limit() or not p.deck:
                    break
                idxs = [i for i, cid in enumerate(p.deck) if self.db.get(cid).type == "monster" and not self.db.get(cid).is_barrier and self.db.get(cid).tier == t_req]
                if not idxs:
                    break
                pick_i = self.rng.choice(idxs)
                cid_s = p.deck.pop(pick_i)
                u_s = self._summon_monster(side, self.db.get(cid_s), empties[0])
                if u_s is not None:
                    u_s.can_attack = False
        elif k == "pack_roar_all_3_3":
            atk_r = max(1, int(op.get("atk", 3)))
            def_r = max(1, int(op.get("deff", 3)))
            for au in p.board_units():
                au.apply_perm_buff(0 if (au.is_barrier or au.atk_locked) else atk_r, def_r)
        elif k == "swarm_refill_draw_per_empty":
            cap_sr = int(op.get("cap", 3))
            n_draw = min(cap_sr, len(p.empty_slots()))
            for _ in range(n_draw):
                if len(p.hand) < p.hand_limit():
                    self._draw_one(side)
        elif k == "feed_the_queen_sac_transfer":
            au = self._pick_ally_target(side, slot)
            others = [u for u in p.board_units() if u is not au]
            if au is not None and others:
                cap_fq = int(op.get("cap", 12))
                ga = min(cap_fq, max(0, au.base_atk))
                gd = min(cap_fq, max(0, au.base_def))
                self._destroy_unit(side, au, killer_side=side, cause="spell")
                rem_others = [u for u in p.board_units() if u.deff > 0]
                if rem_others:
                    queen = max(rem_others, key=lambda x: (x.tier, x.atk + x.deff))
                    queen.apply_perm_buff(0 if (queen.is_barrier or queen.atk_locked) else ga, gd)
        elif k == "hive_invasion_all_cleave_1t":
            for au in p.board_units():
                if not au.is_barrier:
                    au.temp_cleave_1t = True
        elif k == "alpha_rampage_atk5_dbl_1t":
            au = self._pick_ally_target(side, slot, non_barrier=True)
            if au is not None and not au.is_barrier:
                if not au.atk_locked:
                    au.apply_perm_buff(max(1, int(op.get("atk", 5))), 0)
                au.double_strike_temp = True
        elif k == "swarm_detonation_aoe_face_4_per_ally":
            allies_cnt = p.board_count()
            if allies_cnt > 0:
                dmg_sd = min(int(op.get("cap", 24)), allies_cnt * max(1, int(op.get("v1", 4)))) + sp
                for eu in list(opp.board_units()):
                    if not eu.spell_immune and eu.deff > 0:
                        self._damage_unit(1 - side, eu, dmg_sd, source_side=side, is_aoe=True)
                self._damage_commander(1 - side, dmg_sd, source_side=side)
        elif k == "empire_swarm_all_plus_per_ally":
            allies_cnt = p.board_count()
            if allies_cnt > 0:
                for au in p.board_units():
                    au.apply_perm_buff(0 if (au.is_barrier or au.atk_locked) else allies_cnt, allies_cnt)
        elif k == "summon_three_deck_monsters_t12":
            cnt_s3 = int(op.get("cnt", 3))
            cap_s3 = int(op.get("cap", 2))
            for _ in range(cnt_s3):
                empties = p.empty_slots()
                if not empties or p.board_count() >= p.board_limit() or not p.deck:
                    break
                idxs = [i for i, cid in enumerate(p.deck) if self.db.get(cid).type == "monster" and not self.db.get(cid).is_barrier and self.db.get(cid).tier <= cap_s3]
                if not idxs:
                    break
                pick_i = self.rng.choice(idxs)
                cid_s = p.deck.pop(pick_i)
                u_s = self._summon_monster(side, self.db.get(cid_s), empties[0])
                if u_s is not None:
                    u_s.can_attack = False
        elif k == "apex_stampede_all_5_3_haste":
            atk_ap = max(1, int(op.get("atk", 5)))
            def_ap = max(1, int(op.get("deff", 3)))
            for au in p.board_units():
                if not au.is_barrier:
                    au.apply_perm_buff(0 if au.atk_locked else atk_ap, def_ap)
                    au.can_attack = au.can_ever_attack()
        elif k == "hive_evolution_sac_weakest_summon_top_deck":
            cap_he = int(op.get("cap", 6))
            allies_he = list(p.board_units())
            idxs_he = [i for i, cid in enumerate(p.deck) if self.db.get(cid).type == "monster" and not self.db.get(cid).is_barrier and self.db.get(cid).tier <= cap_he]
            if allies_he and idxs_he:
                wk = min(allies_he, key=lambda x: (x.tier, x.atk + x.deff))
                sl_wk = wk.slot
                self._destroy_unit(side, wk, killer_side=side, cause="spell")
                best_i = max(idxs_he, key=lambda i: (self.db.get(p.deck[i]).tier, self.db.get(p.deck[i]).atk + self.db.get(p.deck[i]).deff))
                cid_top = p.deck.pop(best_i)
                dst_sl = sl_wk if p.board[sl_wk] is None else (p.empty_slots()[0] if p.empty_slots() else -1)
                if 0 <= dst_sl < BOARD_SLOTS:
                    u_top = self._summon_monster(side, self.db.get(cid_top), dst_sl)
                    if u_top is not None:
                        u_top.can_attack = u_top.can_ever_attack()
        elif k == "omni_swarm_tutor_3_disc1":
            cnt_os = int(op.get("cnt", 3))
            drawn_os = 0
            i = 0
            while i < len(p.deck) and drawn_os < cnt_os and len(p.hand) < p.hand_limit():
                cid = p.deck[i]
                cd = self.db.get(cid)
                if cd.type == "monster":
                    p.deck.pop(i)
                    disc_m = -1 if (cid not in p.recalled_discounted_ids and cd.mana > 1) else 0
                    if disc_m < 0:
                        p.recalled_discounted_ids.add(cid)
                    p.hand.append(HandCard(card_id=cid, cost_mod=disc_m))
                    p.telemetry.cards_drawn += 1
                    drawn_os += 1
                else:
                    i += 1
        elif k == "overwhelming_numbers_all_atk3_dbl":
            atk_on = max(1, int(op.get("atk", 3)))
            for au in p.board_units():
                if not au.is_barrier:
                    if not au.atk_locked:
                        au.apply_perm_buff(atk_on, 0)
                    au.double_strike_temp = True
        elif k == "final_stampede_board_atk_face":
            tot_atk = sum(self._effective_atk(side, au) for au in p.board_units() if not au.is_barrier)
            if tot_atk > 0:
                dmg_fs = min(int(op.get("cap", 55)), tot_atk) + sp
                self._damage_commander(1 - side, dmg_fs, source_side=side)
        elif k == "arcane_salvage_last_spell":
            if len(p.hand) < p.hand_limit() and p.graveyard:
                for gi in range(len(p.graveyard) - 1, -1, -1):
                    gcid = p.graveyard[gi]
                    if gcid != 381 and self.db.get(gcid).type == "spell":
                        p.graveyard.pop(gi)
                        p.hand.append(HandCard(card_id=gcid, cost_mod=0))
                        p.telemetry.grave_returns += 1
                        break
        elif k == "monster_extraction_grave_t3":
            cap_me = int(op.get("cap", 3))
            if len(p.hand) < p.hand_limit() and p.graveyard:
                for gi in range(len(p.graveyard) - 1, -1, -1):
                    gcid = p.graveyard[gi]
                    cd = self.db.get(gcid)
                    if cd.type == "monster" and cd.tier <= cap_me:
                        p.graveyard.pop(gi)
                        p.hand.append(HandCard(card_id=gcid, cost_mod=0))
                        p.telemetry.grave_returns += 1
                        break
        elif k == "revive_grave_monster_t1":
            t_req = int(op.get("v1", 1))
            empties = p.empty_slots()
            if empties and p.board_count() < p.board_limit() and p.graveyard:
                for gi, gcid in enumerate(p.graveyard):
                    cd = self.db.get(gcid)
                    if cd.type == "monster" and cd.tier == t_req:
                        p.graveyard.pop(gi)
                        rv = self._summon_monster(side, cd, empties[0])
                        if rv is not None:
                            rv.can_attack = False
                            p.telemetry.revives_done += 1
                        break
        elif k == "soul_bargain_sac_mana_2":
            au = self._pick_ally_target(side, slot)
            if au is not None:
                self._destroy_unit(side, au, killer_side=side, cause="spell")
                p.temp_mana += max(1, int(op.get("v1", 2)))
        elif k == "entomb_top_deck_monster":
            if p.deck:
                m_idxs = [i for i, cid in enumerate(p.deck) if self.db.get(cid).type == "monster"]
                if m_idxs:
                    best_i = max(m_idxs, key=lambda i: (self.db.get(p.deck[i]).tier, self.db.get(p.deck[i]).atk + self.db.get(p.deck[i]).deff))
                    p.graveyard.append(p.deck.pop(best_i))
        elif k == "grave_whisper_legacy_3_3":
            au = self._pick_ally_target(side, slot)
            if au is not None:
                au.death_legacy_buff += max(1, int(op.get("v1", 3)))
        elif k == "vengeful_curse_10_on_kill":
            au = self._pick_ally_target(side, slot)
            if au is not None:
                if au.anti_heal_turns <= 0:
                    au.deff = min(au.max_def, au.deff + 3)
                opp_u = opp.board[au.slot] if 0 <= au.slot < BOARD_SLOTS else None
                if opp_u is not None and not opp_u.is_spy and opp_u.deff > 0:
                    self._damage_unit(1 - side, opp_u, 7 + sp, source_side=side)
                elif not self.done:
                    self._damage_commander(1 - side, 5 + sp, source_side=side)
        elif k == "death_mana_aura_1t_cap3":
            if any(self.db.get(gcid).type == "monster" for gcid in p.graveyard):
                p.temp_mana += max(1, int(op.get("v1", 2)))
        elif k == "revive_grave_best_t2":
            cap_rv = int(op.get("cap", 2))
            empties = p.empty_slots()
            if empties and p.board_count() < p.board_limit() and p.graveyard:
                g_idxs = [gi for gi, gcid in enumerate(p.graveyard) if self.db.get(gcid).type == "monster" and self.db.get(gcid).tier <= cap_rv]
                if g_idxs:
                    best_gi = max(g_idxs, key=lambda gi: (self.db.get(p.graveyard[gi]).tier, self.db.get(p.graveyard[gi]).atk + self.db.get(p.graveyard[gi]).deff))
                    cd = self.db.get(p.graveyard.pop(best_gi))
                    rv = self._summon_monster(side, cd, empties[0])
                    if rv is not None:
                        rv.can_attack = False
                        p.telemetry.revives_done += 1
        elif k == "bloodrush_pact_hp15_atk5_haste":
            hp_c = max(1, int(op.get("hp_cost", 15)))
            au = self._pick_ally_target(side, slot, non_barrier=True)
            if p.hp > hp_c and au is not None and not au.is_barrier:
                p.hp -= hp_c
                if not au.atk_locked:
                    au.apply_perm_buff(max(1, int(op.get("atk", 5))), 0)
                au.can_attack = au.can_ever_attack()
        elif k == "necro_siphon_dmg9_kill_heal15":
            t = self._pick_enemy_target(side, slot)
            if t is not None and not t.spell_immune:
                dmg_ns = max(1, int(op.get("v1", 9))) + sp
                self._damage_unit(1 - side, t, dmg_ns, source_side=side)
                if t.deff <= 0:
                    self._heal_commander_with_hooks(side, max(1, int(op.get("hp", 15))))
        elif k == "tomb_curse_sac_weakest_exec_t3":
            cap_tc = int(op.get("cap", 3))
            allies_tc = list(p.board_units())
            t = self._pick_enemy_target(side, slot, max_mana=cap_tc)
            if allies_tc and t is not None and not t.spell_immune and t.tier <= cap_tc:
                wk = min(allies_tc, key=lambda x: (x.tier, x.atk + x.deff))
                self._destroy_unit(side, wk, killer_side=side, cause="spell")
                self._destroy_unit(1 - side, t, killer_side=side, cause="spell")
        elif k == "wraith_surge_temp_grave_t3":
            cap_ws = int(op.get("cap", 3))
            empties = p.empty_slots()
            if empties and p.board_count() < p.board_limit() and p.graveyard:
                for gi in range(len(p.graveyard) - 1, -1, -1):
                    cd = self.db.get(p.graveyard[gi])
                    if cd.type == "monster" and cd.tier <= cap_ws:
                        wu = self._spawn_token(side, 0 if cd.is_barrier else cd.atk, max(1, cd.deff), name=f"Wraith {cd.name}", slot=empties[0], tribe=cd.tribe)
                        if wu is not None:
                            wu.can_attack = wu.can_ever_attack()
                            wu.ephemeral_die_eot = True
                        break
        elif k == "call_fallen_top_grave_to_hand":
            if len(p.hand) < p.hand_limit() and p.graveyard:
                g_idxs = [gi for gi, gcid in enumerate(p.graveyard) if self.db.get(gcid).type == "monster"]
                if g_idxs:
                    best_gi = max(g_idxs, key=lambda gi: (self.db.get(p.graveyard[gi]).tier, self.db.get(p.graveyard[gi]).atk + self.db.get(p.graveyard[gi]).deff))
                    p.hand.append(HandCard(card_id=p.graveyard.pop(best_gi), cost_mod=0))
                    p.telemetry.grave_returns += 1
        elif k == "death_prophecy_t4_2r":
            cap_dp = int(op.get("cap", 4))
            t = self._pick_enemy_target(side, slot, max_mana=cap_dp)
            if t is not None and not t.spell_immune and t.tier <= cap_dp:
                t.death_prophecy_turns = max(t.death_prophecy_turns, max(1, int(op.get("dur", 2))))
                p.telemetry.disruptions_applied += 2
        elif k == "revive_grave_best_t3_buff2":
            cap_rv = int(op.get("cap", 3))
            b_v = max(1, int(op.get("v1", 2)))
            empties = p.empty_slots()
            if empties and p.board_count() < p.board_limit() and p.graveyard:
                g_idxs = [gi for gi, gcid in enumerate(p.graveyard) if self.db.get(gcid).type == "monster" and self.db.get(gcid).tier <= cap_rv]
                if g_idxs:
                    best_gi = max(g_idxs, key=lambda gi: (self.db.get(p.graveyard[gi]).tier, self.db.get(p.graveyard[gi]).atk + self.db.get(p.graveyard[gi]).deff))
                    cd = self.db.get(p.graveyard.pop(best_gi))
                    rv = self._summon_monster(side, cd, empties[0])
                    if rv is not None:
                        rv.apply_perm_buff(0 if (rv.is_barrier or rv.atk_locked) else b_v, b_v)
                        rv.can_attack = False
                        p.telemetry.revives_done += 1
        elif k == "grave_hoard_two_monsters_t4":
            cnt_gh = int(op.get("cnt", 2))
            cap_gh = int(op.get("cap", 4))
            for _ in range(cnt_gh):
                if len(p.hand) >= 10 or not p.graveyard:
                    break
                g_idxs = [gi for gi, gcid in enumerate(p.graveyard) if self.db.get(gcid).type == "monster" and self.db.get(gcid).tier <= cap_gh]
                if not g_idxs:
                    break
                pick_gi = self.rng.choice(g_idxs)
                p.hand.append(HandCard(card_id=p.graveyard.pop(pick_gi), cost_mod=0))
                p.telemetry.grave_returns += 1
        elif k == "execute_damaged_enemy_t4":
            cap_ex = int(op.get("cap", 4))
            t = self._pick_enemy_target(side, slot, max_mana=cap_ex)
            if t is not None and not t.spell_immune and t.tier <= cap_ex and t.deff < t.max_def:
                self._destroy_unit(1 - side, t, killer_side=side, cause="spell")
        elif k == "fate_link_ally_opposing":
            au = self._pick_ally_target(side, slot)
            if au is not None:
                eu = opp.board[au.slot] if (0 <= au.slot < BOARD_SLOTS and opp.board[au.slot] is not None and not opp.board[au.slot].spell_immune) else None
                if eu is None:
                    cands_fl = [u for u in opp.board_units() if not u.spell_immune]
                    if cands_fl:
                        eu = max(cands_fl, key=lambda x: (x.tier, x.atk + x.deff))
                if eu is not None:
                    au.fate_link_slot = eu.slot
        elif k == "return_two_grave_spells":
            cnt_rs = int(op.get("cnt", 2))
            for _ in range(cnt_rs):
                if len(p.hand) >= 10 or not p.graveyard:
                    break
                found_i = -1
                for gi in range(len(p.graveyard) - 1, -1, -1):
                    gcid = p.graveyard[gi]
                    if gcid != 407 and self.db.get(gcid).type == "spell":
                        found_i = gi
                        break
                if found_i < 0:
                    break
                p.hand.append(HandCard(card_id=p.graveyard.pop(found_i), cost_mod=0))
                p.telemetry.grave_returns += 1
        elif k == "demonic_pact_hp30_revive_t5_haste":
            hp_c = max(1, int(op.get("hp_cost", 30)))
            cap_dp = int(op.get("cap", 5))
            empties = p.empty_slots()
            g_idxs = [gi for gi, gcid in enumerate(p.graveyard) if self.db.get(gcid).type == "monster" and self.db.get(gcid).tier <= cap_dp]
            if p.hp > hp_c and empties and p.board_count() < p.board_limit() and g_idxs:
                p.hp -= hp_c
                best_gi = max(g_idxs, key=lambda gi: (self.db.get(p.graveyard[gi]).tier, self.db.get(p.graveyard[gi]).atk + self.db.get(p.graveyard[gi]).deff))
                cd = self.db.get(p.graveyard.pop(best_gi))
                rv = self._summon_monster(side, cd, empties[0])
                if rv is not None:
                    rv.can_attack = rv.can_ever_attack()
                    p.telemetry.revives_done += 1
        elif k == "rebirth_scroll_self_revive_1x":
            au = self._pick_ally_target(side, slot)
            if au is not None and not au.is_token:
                au.full_rebirth_1x = True
        elif k == "altar_of_souls_sac_aoe_face_12":
            allies_as = list(p.board_units())
            if allies_as:
                wk = min(allies_as, key=lambda x: (x.tier, x.atk + x.deff))
                self._destroy_unit(side, wk, killer_side=side, cause="spell")
                dmg_as = max(1, int(op.get("v1", 12))) + sp
                for eu in list(opp.board_units()):
                    if not eu.spell_immune and eu.deff > 0:
                        self._damage_unit(1 - side, eu, dmg_as, source_side=side, is_aoe=True)
                self._damage_commander(1 - side, dmg_as, source_side=side)
        elif k == "revive_two_grave_monsters_t2":
            cnt_r2 = int(op.get("cnt", 2))
            cap_r2 = int(op.get("cap", 2))
            for _ in range(cnt_r2):
                empties = p.empty_slots()
                if not empties or p.board_count() >= p.board_limit() or not p.graveyard:
                    break
                g_idxs = [gi for gi, gcid in enumerate(p.graveyard) if self.db.get(gcid).type == "monster" and self.db.get(gcid).tier <= cap_r2]
                if not g_idxs:
                    break
                pick_gi = self.rng.choice(g_idxs)
                cd = self.db.get(p.graveyard.pop(pick_gi))
                rv = self._summon_monster(side, cd, empties[0])
                if rv is not None:
                    rv.can_attack = False
                    p.telemetry.revives_done += 1
        elif k == "corpse_theft_revive_enemy_t5":
            cap_ct = int(op.get("cap", 5))
            empties = p.empty_slots()
            if empties and p.board_count() < p.board_limit() and opp.graveyard:
                g_idxs = [gi for gi, gcid in enumerate(opp.graveyard) if self.db.get(gcid).type == "monster" and self.db.get(gcid).tier <= cap_ct]
                if g_idxs:
                    best_gi = max(g_idxs, key=lambda gi: (self.db.get(opp.graveyard[gi]).tier, self.db.get(opp.graveyard[gi]).atk + self.db.get(opp.graveyard[gi]).deff))
                    cd = self.db.get(opp.graveyard.pop(best_gi))
                    rv = self._summon_monster(side, cd, empties[0])
                    if rv is not None:
                        rv.can_attack = False
                        p.telemetry.revives_done += 1
        elif k == "titan_reanimation_any_grave":
            empties = p.empty_slots()
            if empties and p.board_count() < p.board_limit() and p.graveyard:
                g_idxs = [gi for gi, gcid in enumerate(p.graveyard) if self.db.get(gcid).type == "monster"]
                if g_idxs:
                    best_gi = max(g_idxs, key=lambda gi: (self.db.get(p.graveyard[gi]).tier, self.db.get(p.graveyard[gi]).atk + self.db.get(p.graveyard[gi]).deff))
                    cd = self.db.get(p.graveyard.pop(best_gi))
                    rv = self._summon_monster(side, cd, empties[0])
                    if rv is not None:
                        rv.can_attack = False
                        p.telemetry.revives_done += 1
        elif k == "corpse_explosion_sac_strongest_def":
            allies_ce = list(p.board_units())
            if allies_ce:
                top_a = max(allies_ce, key=lambda x: (x.max_def, x.tier))
                dmg_ce = min(int(op.get("cap", 32)), max(1, top_a.max_def)) + sp
                self._destroy_unit(side, top_a, killer_side=side, cause="spell")
                for eu in list(opp.board_units()):
                    if not eu.spell_immune and eu.deff > 0:
                        self._damage_unit(1 - side, eu, dmg_ce, source_side=side, is_aoe=True)
                self._damage_commander(1 - side, dmg_ce, source_side=side)
        elif k == "mass_unearth_two_best_t4":
            cnt_mu = int(op.get("cnt", 2))
            cap_mu = int(op.get("cap", 4))
            for _ in range(cnt_mu):
                empties = p.empty_slots()
                if not empties or p.board_count() >= p.board_limit() or not p.graveyard:
                    break
                g_idxs = [gi for gi, gcid in enumerate(p.graveyard) if self.db.get(gcid).type == "monster" and self.db.get(gcid).tier <= cap_mu]
                if not g_idxs:
                    break
                best_gi = max(g_idxs, key=lambda gi: (self.db.get(p.graveyard[gi]).tier, self.db.get(p.graveyard[gi]).atk + self.db.get(p.graveyard[gi]).deff))
                cd = self.db.get(p.graveyard.pop(best_gi))
                rv = self._summon_monster(side, cd, empties[0])
                if rv is not None:
                    rv.can_attack = False
                    p.telemetry.revives_done += 1
        elif k == "underworld_harvest_exec_strongest_heal":
            elig_uh = [eu for eu in opp.board_units() if not eu.spell_immune and eu.deff > 0]
            if elig_uh:
                top_e = max(elig_uh, key=lambda x: (x.tier, x.atk))
                heal_v = min(int(op.get("cap", 45)), max(1, top_e.max_def))
                self._destroy_unit(1 - side, top_e, killer_side=side, cause="spell")
                self._heal_commander_with_hooks(side, heal_v)
        elif k == "soul_cataclysm_wipe_revive_2":
            for bs_sc in (side, 1 - side):
                for u_sc in list(self.players[bs_sc].board_units()):
                    if u_sc.deff > 0 and (bs_sc == side or not u_sc.spell_immune):
                        self._destroy_unit(bs_sc, u_sc, killer_side=side, cause="spell")
            cnt_sc = int(op.get("cnt", 2))
            for _ in range(cnt_sc):
                empties = p.empty_slots()
                if not empties or p.board_count() >= p.board_limit() or not p.graveyard:
                    break
                g_idxs = [gi for gi, gcid in enumerate(p.graveyard) if self.db.get(gcid).type == "monster"]
                if not g_idxs:
                    break
                best_gi = max(g_idxs, key=lambda gi: (self.db.get(p.graveyard[gi]).tier, self.db.get(p.graveyard[gi]).atk + self.db.get(p.graveyard[gi]).deff))
                cd = self.db.get(p.graveyard.pop(best_gi))
                rv = self._summon_monster(side, cd, empties[0])
                if rv is not None:
                    rv.can_attack = False
                    p.telemetry.revives_done += 1
        elif k == "tactical_shift_open_lane":
            au = self._pick_ally_target(side, slot)
            if au is not None:
                open_lanes = [sl for sl in range(BOARD_SLOTS) if opp.board[sl] is None and sl != au.slot]
                if open_lanes:
                    dst = min(open_lanes, key=lambda sl: abs(sl - au.slot))
                    src = au.slot
                    other = p.board[dst]
                    p.board[dst] = au
                    au.slot = dst
                    p.board[src] = other
                    if other is not None:
                        other.slot = src
        elif k == "quick_charge_next_skill_disc2":
            p.next_skill_disc_1t = max(p.next_skill_disc_1t, max(1, int(op.get("v1", 2))))
        elif k == "clear_mind_unsilence_buff3":
            au = self._pick_ally_target(side, slot)
            if au is not None:
                au.silenced = 0
                au.skill_locked_turns = 0
                au.frozen = 0
                if au.actives:
                    bv = max(1, int(op.get("v1", 3)))
                    if au.is_barrier:
                        au.apply_perm_buff(0, bv)
                    elif not au.atk_locked:
                        au.apply_perm_buff(bv, 0)
        elif k == "tactical_edge_skill_ally_3_3":
            au = self._pick_ally_target(side, slot)
            if au is not None and au.actives:
                bv = max(1, int(op.get("v1", 3)))
                au.apply_perm_buff(0 if (au.is_barrier or au.atk_locked) else bv, bv)
        elif k == "pull_hook_center_vuln_1t":
            t = self._pick_enemy_target(side, slot)
            if t is not None and not t.spell_immune:
                if t.slot not in (2, 3):
                    dst = 2 if opp.board[2] is None else (3 if opp.board[3] is None else (2 if abs(t.slot - 2) <= abs(t.slot - 3) else 3))
                    src = t.slot
                    other = opp.board[dst]
                    opp.board[dst] = t
                    t.slot = dst
                    opp.board[src] = other
                    if other is not None:
                        other.slot = src
                t.vulnerable_turns = max(t.vulnerable_turns, 1)
                p.telemetry.disruptions_applied += 1
        elif k == "double_skill_burst_1_ally":
            au = self._pick_ally_target(side, slot)
            if au is not None and au.actives and not au.is_barrier:
                au.double_skill_1t = True
        elif k == "tutor_active_skill_monster":
            if len(p.hand) < p.hand_limit() and p.deck:
                for i, cid in enumerate(p.deck):
                    cd = self.db.get(cid)
                    if cd.type == "monster" and cd.actives:
                        p.deck.pop(i)
                        p.hand.append(HandCard(card_id=cid, cost_mod=0))
                        p.telemetry.cards_drawn += 1
                        break
        elif k == "skill_spark_5_per_skill_ally":
            sk_cnt = sum(1 for au in p.board_units() if au.actives)
            elig_e = [eu for eu in opp.board_units() if not eu.spell_immune and eu.deff > 0]
            if sk_cnt > 0 and elig_e:
                top_e = max(elig_e, key=lambda x: (x.tier, x.atk))
                dmg_ss = min(int(op.get("cap", 25)), sk_cnt * max(1, int(op.get("v1", 5)))) + sp
                self._damage_unit(1 - side, top_e, dmg_ss, source_side=side)
        elif k == "tempest_strike_skill_ally_atk2_dbl":
            au = self._pick_ally_target(side, slot, non_barrier=True)
            if au is not None and au.actives and not au.is_barrier:
                if not au.atk_locked:
                    au.apply_perm_buff(max(1, int(op.get("atk", 2))), 0)
                au.double_strike_temp = True
        elif k == "tutor_two_active_skill_monsters":
            cnt_ts = int(op.get("cnt", 2))
            for _ in range(cnt_ts):
                if len(p.hand) >= 10 or not p.deck:
                    break
                found_i = -1
                for i, cid in enumerate(p.deck):
                    cd = self.db.get(cid)
                    if cd.type == "monster" and cd.actives:
                        found_i = i
                        break
                if found_i < 0:
                    break
                p.hand.append(HandCard(card_id=p.deck.pop(found_i), cost_mod=0))
                p.telemetry.cards_drawn += 1
        elif k == "rank_synergy_if_skill_used_3_3":
            if p.leader_all_skills_turn > 0:
                bv = max(1, int(op.get("v1", 3)))
                for au in p.board_units():
                    au.apply_perm_buff(0 if (au.is_barrier or au.atk_locked) else bv, bv)
        elif k == "skill_recharge_reset_and_cost1":
            au = self._pick_ally_target(side, slot)
            if au is not None and au.actives and not au.is_barrier:
                au.skills_used_this_turn = 0
                au.skill_uses_this_turn = [0, 0]
                au.next_skill_cost1 = True
        elif k == "field_conductor_two_double_skill":
            cnt_fc = int(op.get("cnt", 2))
            sk_allies = [au for au in p.board_units() if au.actives and not au.is_barrier]
            sk_allies.sort(key=lambda x: (x.tier, x.atk + x.deff), reverse=True)
            for au in sk_allies[:cnt_fc]:
                au.double_skill_1t = True
        elif k == "twin_formation_skill_allies_4_2":
            atk_tf = max(1, int(op.get("atk", 4)))
            def_tf = max(1, int(op.get("deff", 2)))
            for au in p.board_units():
                if au.actives:
                    if au.is_barrier:
                        au.apply_perm_buff(0, atk_tf)
                    else:
                        au.apply_perm_buff(0 if au.atk_locked else atk_tf, def_tf)
        elif k == "formation_bypass_atk3_1t":
            au = self._pick_ally_target(side, slot, non_barrier=True)
            if au is not None and not au.is_barrier:
                if not au.atk_locked:
                    au.apply_perm_buff(max(1, int(op.get("atk", 3))), 0)
                au.temp_bypass_1t = True
                au.bypass_pct = max(au.bypass_pct, 100)
        elif k == "flank_crush_dmg12_freeze_1r":
            dmg_fc = max(1, int(op.get("v1", 12))) + sp
            dur_fc = max(1, int(op.get("dur", 1)))
            for fsl in (0, BOARD_SLOTS - 1):
                eu = opp.board[fsl]
                if eu is not None and not eu.spell_immune and eu.deff > 0:
                    self._damage_unit(1 - side, eu, dmg_fc, source_side=side, is_aoe=True)
                    if eu.deff > 0:
                        self._apply_status(1 - side, eu, "freeze", dur_fc, source_side=side)
        elif k == "tactical_draft_all_skills_disc2_1t":
            p.turn_skill_disc_1t = max(p.turn_skill_disc_1t, max(1, int(op.get("v1", 2))))
        elif k == "masters_aegis_skill_allies_ward_def4":
            def_ma = max(1, int(op.get("deff", 4)))
            dur_ma = max(1, int(op.get("dur", 1)))
            for au in p.board_units():
                if au.actives:
                    au.apply_perm_buff(0, def_ma)
                    au.ability_immune_turns = max(au.ability_immune_turns, dur_ma)
                    au.silenced = 0
                    au.skill_locked_turns = 0
        elif k == "twin_battle_tempo_dbl_strike_skill":
            au = self._pick_ally_target(side, slot, non_barrier=True)
            if au is not None and au.actives and not au.is_barrier:
                au.double_strike_temp = True
                au.double_skill_1t = True
        elif k == "full_arsenal_free_skills_1t":
            p.free_skills_1t = True
        elif k == "apex_maestro_summon_deck_skill_t3":
            cap_am = int(op.get("cap", 3))
            empties = p.empty_slots()
            if empties and p.board_count() < p.board_limit() and p.deck:
                idxs = [i for i, cid in enumerate(p.deck) if self.db.get(cid).type == "monster" and self.db.get(cid).actives and self.db.get(cid).tier <= cap_am]
                if idxs:
                    best_i = max(idxs, key=lambda i: (self.db.get(p.deck[i]).tier, self.db.get(p.deck[i]).atk + self.db.get(p.deck[i]).deff))
                    cd = self.db.get(p.deck.pop(best_i))
                    u_s = self._summon_monster(side, cd, empties[0])
                    if u_s is not None:
                        u_s.can_attack = False
        elif k == "focus_maneuver_buff2_strike5":
            au = self._pick_ally_target(side, slot)
            if au is not None and au.actives:
                if not au.is_barrier and not au.atk_locked:
                    au.apply_perm_buff(max(1, int(op.get("atk", 2))), 0)
                dmg_fm = max(1, int(op.get("v1", 5))) + sp
                eu = opp.board[au.slot] if (0 <= au.slot < BOARD_SLOTS) else None
                if eu is not None and not eu.spell_immune and eu.deff > 0:
                    self._damage_unit(1 - side, eu, dmg_fm, source_side=side)
                else:
                    self._damage_commander(1 - side, dmg_fm, source_side=side)
        elif k == "tactical_battery_instant_mana_per_skill_ally":
            sk_cnt = sum(1 for au in p.board_units() if au.actives)
            if sk_cnt > 0:
                p.temp_mana += min(int(op.get("cap", 4)), sk_cnt)
        elif k == "grand_skill_surge_buff3_aoe8":
            atk_gs = max(1, int(op.get("atk", 3)))
            dmg_gs = max(1, int(op.get("v1", 8))) + sp
            for au in p.board_units():
                if au.actives and not au.is_barrier and not au.atk_locked:
                    au.apply_perm_buff(atk_gs, 0)
            for eu in list(opp.board_units()):
                if not eu.spell_immune and eu.deff > 0:
                    self._damage_unit(1 - side, eu, dmg_gs, source_side=side, is_aoe=True)
        elif k == "arena_symphony_reset_all_mana2":
            any_sk = False
            for au in p.board_units():
                if au.actives and not au.is_barrier:
                    au.skills_used_this_turn = 0
                    au.skill_uses_this_turn = [0, 0]
                    any_sk = True
            if any_sk:
                p.temp_mana += max(1, int(op.get("v1", 2)))
        elif k == "unified_strike_6_per_skill_ally":
            sk_cnt = sum(1 for au in p.board_units() if au.actives)
            if sk_cnt > 0:
                dmg_us = min(int(op.get("cap", 30)), sk_cnt * max(1, int(op.get("v1", 6)))) + sp
                for eu in list(opp.board_units()):
                    if not eu.spell_immune and eu.deff > 0:
                        self._damage_unit(1 - side, eu, dmg_us, source_side=side, is_aoe=True)
                self._damage_commander(1 - side, dmg_us, source_side=side)
        elif k == "grand_double_tempo_all_skills":
            for au in p.board_units():
                if au.actives and not au.is_barrier:
                    au.double_skill_1t = True
        elif k == "golden_formation_5_5_roles":
            bv = max(1, int(op.get("v1", 5)))
            for au in p.board_units():
                au.apply_perm_buff(0 if (au.is_barrier or au.atk_locked) else bv, bv)
                if au.slot in (2, 3):
                    if not au.stealth:
                        au.taunt = True
                elif au.slot in (0, BOARD_SLOTS - 1) and not au.is_barrier:
                    au.can_attack = au.can_ever_attack()
        elif k == "mastery_of_war_summon_two_skill_t4":
            cnt_mw = int(op.get("cnt", 2))
            cap_mw = int(op.get("cap", 4))
            for _ in range(cnt_mw):
                empties = p.empty_slots()
                if not empties or p.board_count() >= p.board_limit() or not p.deck:
                    break
                idxs = [i for i, cid in enumerate(p.deck) if self.db.get(cid).type == "monster" and self.db.get(cid).actives and self.db.get(cid).tier <= cap_mw]
                if not idxs:
                    break
                best_i = max(idxs, key=lambda i: (self.db.get(p.deck[i]).tier, self.db.get(p.deck[i]).atk + self.db.get(p.deck[i]).deff))
                cd = self.db.get(p.deck.pop(best_i))
                u_s = self._summon_monster(side, cd, empties[0])
                if u_s is not None:
                    u_s.can_attack = False
        elif k == "arcane_skill_amp_t7_6_6_reset_mana4":
            bv = max(1, int(op.get("v1", 6)))
            for au in p.board_units():
                if au.actives:
                    au.apply_perm_buff(0 if (au.is_barrier or au.atk_locked) else bv, bv)
                    if not au.is_barrier:
                        au.skills_used_this_turn = 0
                        au.skill_uses_this_turn = [0, 0]
            p.temp_mana += max(1, int(op.get("v2", 4)))
        elif k == "aether_surge_mana2_if_spell":
            if max(0, p.spells_played_turn - 1) >= 1:
                p.temp_mana += max(1, int(op.get("v1", 2)))
        elif k == "tutor_first_spell_deck":
            if len(p.hand) < p.hand_limit() and p.deck:
                for i, cid in enumerate(p.deck):
                    if self.db.get(cid).type == "spell":
                        p.hand.append(HandCard(card_id=p.deck.pop(i), cost_mod=0))
                        p.telemetry.cards_drawn += 1
                        break
        elif k == "discount_one_hand_spell_1":
            elig_s = [hc for hc in p.hand if self.db.get(hc.card_id).type == "spell" and self._effective_card_cost(side, hc) > 1 and hc.card_id not in p.recalled_discounted_ids]
            if elig_s:
                pick_hc = self.rng.choice(elig_s)
                p.recalled_discounted_ids.add(pick_hc.card_id)
                pick_hc.cost_mod -= 1
        elif k == "mana_overload_4_plus_4_per_spell":
            t = self._pick_enemy_target(side, slot)
            if t is not None and not t.spell_immune:
                prev_sp = max(0, p.spells_played_turn - 1)
                dmg_mo = min(int(op.get("cap", 16)), max(1, int(op.get("v1", 4))) * (1 + prev_sp)) + sp
                self._damage_unit(1 - side, t, dmg_mo, source_side=side)
        elif k == "chain_spark_aoe_3":
            dmg_cs = max(1, int(op.get("v1", 3))) + sp
            for eu in list(opp.board_units()):
                if not eu.spell_immune and eu.deff > 0:
                    self._damage_unit(1 - side, eu, dmg_cs, source_side=side, is_aoe=True)
        elif k == "quick_conversion_discard_top_draw_2":
            if p.hand:
                top_i = max(range(len(p.hand)), key=lambda i: self.db.get(p.hand[i].card_id).tier)
                disc_hc = p.hand.pop(top_i)
                p.graveyard.append(disc_hc.card_id)
                for _ in range(max(1, int(op.get("draw", 2)))):
                    if len(p.hand) < p.hand_limit():
                        self._draw_one(side)
        elif k == "mana_recycler_buff_1_per_spell":
            au = self._pick_ally_target(side, slot)
            if au is not None:
                prev_sp = max(0, p.spells_played_turn - 1)
                gain = min(int(op.get("cap", 5)), 1 + prev_sp)
                au.apply_perm_buff(0 if (au.is_barrier or au.atk_locked) else gain, gain)
        elif k == "arcane_mulligan_hand":
            n_m = len(p.hand)
            if n_m > 0:
                for hc in p.hand:
                    p.deck.append(hc.card_id)
                p.hand.clear()
                self.rng.shuffle(p.deck)
                for _ in range(n_m):
                    if len(p.hand) < p.hand_limit():
                        self._draw_one(side)
        elif k == "tutor_two_spells_deck":
            cnt_ts = int(op.get("cnt", 2))
            for _ in range(cnt_ts):
                if len(p.hand) >= 10 or not p.deck:
                    break
                found_i = -1
                for i, cid in enumerate(p.deck):
                    if self.db.get(cid).type == "spell":
                        found_i = i
                        break
                if found_i < 0:
                    break
                p.hand.append(HandCard(card_id=p.deck.pop(found_i), cost_mod=0))
                p.telemetry.cards_drawn += 1
        elif k == "aether_spring_perm_mana_1":
            _cov_as = p.active_covenant_ops()
            if not (_cov_as and _cov_as.get("freeze_max_mana_ramp")):
                p.max_mana = min(p.mana_cap(), p.max_mana + max(1, int(op.get("v1", 1))))
        elif k == "arcane_bolt_3x5_random":
            cnt_ab = int(op.get("cnt", 3))
            dmg_ab = max(1, int(op.get("v1", 5))) + sp
            for _ in range(cnt_ab):
                if self.done:
                    break
                targets_ab = [eu for eu in opp.board_units() if not eu.spell_immune and eu.deff > 0]
                if targets_ab and self.rng.random() < (len(targets_ab) / (len(targets_ab) + 1.0)):
                    self._damage_unit(1 - side, self.rng.choice(targets_ab), dmg_ab, source_side=side)
                else:
                    self._damage_commander(1 - side, dmg_ab, source_side=side)
        elif k == "discount_all_hand_spells_1":
            for hc in p.hand:
                if self.db.get(hc.card_id).type == "spell" and self._effective_card_cost(side, hc) > 1 and hc.card_id not in p.recalled_discounted_ids:
                    p.recalled_discounted_ids.add(hc.card_id)
                    hc.cost_mod -= 1
        elif k == "copy_cheapest_hand_spell_t3":
            cap_ch = int(op.get("cap", 3))
            if len(p.hand) < p.hand_limit():
                sp_h = [hc for hc in p.hand if self.db.get(hc.card_id).type == "spell" and self.db.get(hc.card_id).tier <= cap_ch]
                if sp_h:
                    cheapest = min(sp_h, key=lambda hc: self.db.get(hc.card_id).tier)
                    p.hand.append(HandCard(card_id=cheapest.card_id, cost_mod=0))
                    p.telemetry.cards_drawn += 1
        elif k == "melt_enemy_cur_def_50":
            t = self._pick_enemy_target(side, slot)
            if t is not None and not t.spell_immune and t.deff > 1:
                cut_d = max(1, pct_of(t.deff, int(op.get("pct", 50))))
                t.deff = max(1, t.deff - cut_d)
        elif k == "starstorm_aoe_3_plus_2_per_spell":
            prev_sp = max(0, p.spells_played_turn - 1)
            dmg_st = min(int(op.get("cap", 11)), max(1, int(op.get("v1", 3))) + prev_sp * max(1, int(op.get("v2", 2)))) + sp
            for eu in list(opp.board_units()):
                if not eu.spell_immune and eu.deff > 0:
                    self._damage_unit(1 - side, eu, dmg_st, source_side=side, is_aoe=True)
        elif k == "deep_insight_draw_3":
            for _ in range(max(1, int(op.get("draw", 3)))):
                if len(p.hand) < p.hand_limit():
                    self._draw_one(side)
        elif k == "mind_storm_6_per_hand_spell":
            sp_cnt = sum(1 for hc in p.hand if self.db.get(hc.card_id).type == "spell")
            if sp_cnt > 0:
                dmg_ms = min(int(op.get("cap", 30)), sp_cnt * max(1, int(op.get("v1", 6)))) + sp
                self._damage_commander(1 - side, dmg_ms, source_side=side)
        elif k == "power_battery_perm1_temp2":
            _cov_pb = p.active_covenant_ops()
            if not (_cov_pb and _cov_pb.get("freeze_max_mana_ramp")):
                p.max_mana = min(p.mana_cap(), p.max_mana + max(1, int(op.get("v1", 1))))
            p.temp_mana += max(1, int(op.get("v2", 2)))
        elif k == "arcane_echo_copy_last_own_spell_1m":
            cap_ae = int(op.get("cap", 4))
            if len(p.hand) < p.hand_limit() and p.graveyard:
                for gi in range(len(p.graveyard) - 1, -1, -1):
                    gcid = p.graveyard[gi]
                    cd = self.db.get(gcid)
                    if gcid != 457 and cd.type == "spell" and cd.tier <= cap_ae:
                        p.hand.append(HandCard(card_id=gcid, cost_mod=-max(0, cd.mana - 1)))
                        p.telemetry.cards_drawn += 1
                        break
        elif k == "arcane_cleave_11_adj_6":
            t = self._pick_enemy_target(side, slot)
            if t is not None and not t.spell_immune:
                tsl = t.slot
                d_main = max(1, int(op.get("v1", 11))) + sp
                d_adj = max(1, int(op.get("v2", 6))) + sp
                self._damage_unit(1 - side, t, d_main, source_side=side)
                for asl in (tsl - 1, tsl + 1):
                    if 0 <= asl < BOARD_SLOTS and opp.board[asl] is not None and not opp.board[asl].spell_immune and opp.board[asl].deff > 0:
                        self._damage_unit(1 - side, opp.board[asl], d_adj, source_side=side, is_aoe=True)
        elif k == "ancient_mana_flood_perm_2":
            _cov_amf = p.active_covenant_ops()
            if not (_cov_amf and _cov_amf.get("freeze_max_mana_ramp")):
                p.max_mana = min(p.mana_cap(), p.max_mana + max(1, int(op.get("v1", 2))))
        elif k == "magic_torrent_discount_all_hand_2_draw1":
            disc_mt = max(1, int(op.get("v1", 2)))
            for hc in p.hand:
                cur_c = self._effective_card_cost(side, hc)
                if cur_c > 1 and hc.card_id not in p.recalled_discounted_ids:
                    p.recalled_discounted_ids.add(hc.card_id)
                    hc.cost_mod -= min(disc_mt, cur_c - 1)
            if len(p.hand) < p.hand_limit():
                self._draw_one(side)
        elif k == "archive_wisdom_bounce_deck_t5_tutor":
            cap_aw = int(op.get("cap", 5))
            elig_aw = [eu for eu in opp.board_units() if not eu.spell_immune and eu.tier <= cap_aw]
            if elig_aw:
                top_e = max(elig_aw, key=lambda x: (x.tier, x.atk))
                opp.board[top_e.slot] = None
                if not top_e.is_token and top_e.card_id > 0:
                    opp.deck.append(top_e.card_id)
                p.telemetry.disruptions_applied += 2
            if len(p.hand) < p.hand_limit() and p.deck:
                for i, cid in enumerate(p.deck):
                    if self.db.get(cid).type == "spell":
                        p.hand.append(HandCard(card_id=p.deck.pop(i), cost_mod=0))
                        p.telemetry.cards_drawn += 1
                        break
        elif k == "divine_power_burst_4x8_random":
            cnt_dp = int(op.get("cnt", 4))
            dmg_dp = max(1, int(op.get("v1", 8))) + sp
            for _ in range(cnt_dp):
                if self.done:
                    break
                targets_dp = [eu for eu in opp.board_units() if not eu.spell_immune and eu.deff > 0]
                if targets_dp and self.rng.random() < (len(targets_dp) / (len(targets_dp) + 1.0)):
                    self._damage_unit(1 - side, self.rng.choice(targets_dp), dmg_dp, source_side=side)
                else:
                    self._damage_commander(1 - side, dmg_dp, source_side=side)
        elif k == "starfall_volley_6x7_random":
            cnt_sv = int(op.get("cnt", 6))
            dmg_sv = max(1, int(op.get("v1", 7))) + sp
            for _ in range(cnt_sv):
                if self.done:
                    break
                targets_sv = [eu for eu in opp.board_units() if not eu.spell_immune and eu.deff > 0]
                if targets_sv and self.rng.random() < (len(targets_sv) / (len(targets_sv) + 1.0)):
                    self._damage_unit(1 - side, self.rng.choice(targets_sv), dmg_sv, source_side=side)
                else:
                    self._damage_commander(1 - side, dmg_sv, source_side=side)
        elif k == "grand_echo_copy_2x_last_spell_minus2":
            cap_ge = int(op.get("cap", 5))
            copies_ge = max(1, int(op.get("cnt", 2)))
            disc_ge = max(1, int(op.get("v1", 2)))
            if len(p.hand) < p.hand_limit() and p.graveyard:
                for gi in range(len(p.graveyard) - 1, -1, -1):
                    gcid = p.graveyard[gi]
                    cd = self.db.get(gcid)
                    if gcid != 465 and cd.type == "spell" and cd.tier <= cap_ge:
                        mod_ge = -min(disc_ge, max(0, cd.mana - 1))
                        for _ in range(copies_ge):
                            if len(p.hand) < p.hand_limit():
                                p.hand.append(HandCard(card_id=gcid, cost_mod=mod_ge))
                                p.telemetry.cards_drawn += 1
                        break
        elif k == "overwhelming_aether_max7_tutor2_temp2":
            _cov_oa = p.active_covenant_ops()
            if not (_cov_oa and _cov_oa.get("freeze_max_mana_ramp")):
                p.max_mana = max(p.max_mana, min(7, p.mana_cap()))
            p.temp_mana += max(1, int(op.get("v1", 2)))
            want_oa = max(1, int(op.get("cnt", 2)))
            got_oa = 0
            while got_oa < want_oa and len(p.hand) < p.hand_limit() and p.deck:
                found_idx = -1
                for i, cid in enumerate(p.deck):
                    if self.db.get(cid).type == "spell":
                        found_idx = i
                        break
                if found_idx < 0:
                    break
                p.hand.append(HandCard(card_id=p.deck.pop(found_idx), cost_mod=0))
                p.telemetry.cards_drawn += 1
                got_oa += 1
        elif k == "arcane_tempest_aoe14_draw_per_kill":
            dmg_at = max(1, int(op.get("v1", 14))) + sp
            kills_at = 0
            for eu in list(opp.board_units()):
                if not eu.spell_immune and eu.deff > 0:
                    self._damage_unit(1 - side, eu, dmg_at, source_side=side, is_aoe=True)
                    if eu.deff <= 0:
                        kills_at += 1
            for _ in range(min(int(op.get("cap", 3)), kills_at)):
                if len(p.hand) < p.hand_limit():
                    self._draw_one(side)
        elif k == "grand_polymorph_all_enemies_sheep":
            poly_cnt = 0
            for eu in list(opp.board_units()):
                if not eu.spell_immune:
                    ts = eu.slot
                    sheep_g = MonsterUnit(
                        card_id=0, name="Sheep Token", owner=1 - side, slot=ts,
                        element=-1, tribe=-1, playstyle=-1, role=0, tier=1, mana=1,
                        atk=1, deff=1, is_token=True, summoned_turn=self.turn,
                    )
                    sheep_g.fate_link_slot = eu.fate_link_slot
                    opp.board[ts] = sheep_g
                    poly_cnt += 1
            if poly_cnt > 0:
                p.telemetry.disruptions_applied += poly_cnt * 2
                self._add_highlight(side, "Grand_Polymorph")
        elif k == "spellbook_nova_16_plus_4_per_spell_cap36":
            hand_sp = sum(1 for hc in p.hand if self.db.get(hc.card_id).type == "spell")
            turn_sp = max(0, p.spells_played_turn - 1)
            dmg_sn = min(int(op.get("cap", 36)), max(1, int(op.get("v1", 16))) + (hand_sp + turn_sp) * max(1, int(op.get("v2", 4)))) + sp
            for eu in list(opp.board_units()):
                if not eu.spell_immune and eu.deff > 0:
                    self._damage_unit(1 - side, eu, dmg_sn, source_side=side, is_aoe=True)
            self._damage_commander(1 - side, dmg_sn, source_side=side)
        elif k == "stat_flip":
            self._add_highlight(side, "Stat_Flip_Surprise")
            targets: List[MonsterUnit] = []
            au = p.board[slot] if (0 <= slot < BOARD_SLOTS and p.board[slot] is not None) else None
            if au is not None and not au.is_barrier and not au.atk_locked:
                targets.append(au)
            else:
                for u in p.board_units():
                    if not u.is_barrier and not u.atk_locked:
                        targets.append(u)
                        if not op.get("twin") or len(targets) >= 2:
                            break
            if op.get("twin") and len(targets) == 1:
                for u in p.board_units():
                    if u is not targets[0] and not u.is_barrier and not u.atk_locked:
                        targets.append(u)
                        break
            for u in targets:
                old_a, old_d = u.atk, u.deff
                u.atk = max(0, old_d)
                u.deff = max(1, old_a + int(op.get("bonus_def", 0)))
                u.max_def = max(u.max_def, u.deff)
            if op.get("hp", 0) > 0:
                p.heal_hp(int(op["hp"]))
        elif k == "shifting_curse":
            t = self._pick_enemy_target(side, slot)
            if t and not t.spell_immune:
                self._damage_unit(1 - side, t, 3 + sp, source_side=side)
                if t.deff > 0 and not t.is_barrier:
                    self._apply_status(1 - side, t, "contagion", 3, source_side=side)
                p.telemetry.disruptions_applied += 1
        elif k == "hand_discard_spell":
            if opp.hand:
                opp.graveyard.append(opp.hand.pop(self.rng.randrange(len(opp.hand))).card_id)
                p.telemetry.disruptions_applied += 1
            if op.get("dmg", 0) > 0:
                self._damage_commander(1 - side, int(op["dmg"]) + sp, source_side=side)

        # --- Core Spells ---
        elif k == "recall_spell":
            cnt = int(op.get("cnt", 1))
            rc_cap = int(op.get("cap", 99) or 99)
            to_deck = bool(op.get("to_deck", False))
            if op.get("enemy"):
                for ri in range(cnt):
                    t = self._pick_enemy_target(side, slot if ri == 0 else -1, max_mana=rc_cap)
                    if t and not t.spell_immune:
                        if to_deck:
                            opp.board[t.slot] = None
                            if not t.is_token and t.card_id > 0:
                                opp.deck.append(t.card_id)
                            p.telemetry.disruptions_applied += 1
                        else:
                            self._recall_unit(1 - side, t, source_side=side)
            else:
                for ri in range(cnt):
                    au = self._pick_ally_target(side, slot if ri == 0 else -1, max_mana=rc_cap)
                    if au:
                        self._recall_unit(side, au, source_side=side)
            if op.get("hp", 0) > 0:
                p.heal_hp(int(op["hp"]))
            if op.get("mana", 0) > 0:
                p.temp_mana += int(op["mana"])
            if op.get("spawn") or op.get("spawn_id"):
                ta, td = op.get("spawn", [3, 4])
                self._spawn_token(side, int(ta), int(td), name="Recall Token", spawn_id=int(op.get("spawn_id", 0)))
        elif k == "drain_enemy_mana":
            opp.locked_mana_next = min(4, opp.locked_mana_next + max(1, int(op.get("v1", 2))))
            p.telemetry.disruptions_applied += 2
            if op.get("gain", 0) > 0:
                p.temp_mana += int(op["gain"])
            if op.get("freeze"):
                t = self._best_enemy_unit(side)
                if t:
                    self._apply_status(1 - side, t, "freeze", 1, source_side=side)
        elif k == "dmg_leader":
            bcap = int(op.get("board_atk_cap", 0))
            if bcap > 0:
                dmg = min(bcap, sum(self._effective_atk(side, au) for au in p.board_units())) + sp
            else:
                dmg = int(op.get("v1", 18)) + sp
                gm = int(op.get("grave_mult", 0))
                if gm > 0:
                    dmg += min(60, gm * len(p.graveyard))
            if dmg > 0:
                self._damage_commander(1 - side, dmg, source_side=side)
                p.telemetry.direct_face_spells += 1
            if op.get("self_dmg", 0) > 0:
                self._damage_commander(side, int(op["self_dmg"]), source_side=-1)
        elif k == "heal_leader":
            mhp = int(op.get("max_hp", 0))
            if mhp > 0:
                p.max_hp = min(700, p.max_hp + mhp)
            self._heal_commander_with_hooks(side, int(op.get("v1", 25)))
            if op.get("cleanse"):
                for au in p.board_units():
                    au.cleanse()
        elif k == "elixir_immortality":
            au = self._pick_ally_target(side, slot, non_barrier=True)
            if au and not au.is_barrier:
                au.elixir_revive = True
        elif k == "justice_mirror":
            au = self._pick_ally_target(side, slot)
            if au:
                eu = opp.board[au.slot] if (0 <= au.slot < BOARD_SLOTS and opp.board[au.slot] is not None) else self._best_enemy_unit(side)
                if eu:
                    au.deff = max(1, eu.deff)
                    au.max_def = max(au.max_def, au.deff)
                    if not au.is_barrier and not au.atk_locked:
                        au.atk = max(0, eu.atk)
        elif k == "disarm_enemy":
            t = self._pick_enemy_target(side, slot)
            if t and not t.spell_immune:
                t.disarm_turns = max(t.disarm_turns, int(op.get("dur", 2)))
                t.can_attack = False
                self._rec_status(side, "disarm", applied=1)
                p.telemetry.disruptions_applied += 1
        elif k == "shared_pain":
            t = self._pick_enemy_target(side, slot)
            eus = [u for u in opp.board_units() if not u.spell_immune]
            if t and not t.spell_immune and len(eus) >= 2:
                partner = next((u for u in eus if u is not t and abs(u.slot - t.slot) == 1), next((u for u in eus if u is not t), None))
                if partner:
                    dur = int(op.get("dur", 1))
                    t.shared_pain_turns = max(t.shared_pain_turns, dur)
                    partner.shared_pain_turns = max(partner.shared_pain_turns, dur)
                    self._rec_status(side, "shared_pain", applied=2)
        elif k == "forbidden_slot":
            target_sl = slot if (0 <= slot < BOARD_SLOTS and opp.board[slot] is None) else (opp.empty_slots()[0] if opp.empty_slots() else -1)
            if 0 <= target_sl < BOARD_SLOTS:
                opp.lane_locked_turns[target_sl] = max(opp.lane_locked_turns[target_sl], int(op.get("dur", 2)))
                p.telemetry.disruptions_applied += 1
        elif k == "cursed_mirror":
            au = self._pick_ally_target(side, slot)
            if au:
                au.spell_reflect_shield = True
        elif k == "delayed_vengeance":
            au = self._pick_ally_target(side, slot)
            if au:
                au.vengeance_turns = max(au.vengeance_turns, int(op.get("dur", 1)))
        elif k == "skill_tax":
            opp.skill_tax_turns = max(opp.skill_tax_turns, int(op.get("dur", 1)))
            opp.skill_tax_amt = max(opp.skill_tax_amt, int(op.get("v1", 2)))
            p.telemetry.disruptions_applied += 1
        elif k == "martyr_shield":
            au = self._pick_ally_target(side, slot)
            if au:
                au.undying_turns = max(au.undying_turns, int(op.get("dur", 1)))
        elif k == "memory_lock":
            t = self._pick_enemy_target(side, slot)
            if t and not t.spell_immune:
                t.skill_locked_turns = max(t.skill_locked_turns, int(op.get("dur", 2)))
                self._rec_status(side, "skill_lock", applied=1)
                p.telemetry.disruptions_applied += 1
        elif k == "purge_enemy_buffs":
            for eu in opp.board_units():
                if not eu.spell_immune:
                    eu.perm_atk_buff = 0
                    eu.perm_def_buff = 0
                    eu.temp_atk_buff = 0
                    eu.temp_def_buff = 0
                    eu.atk = eu.base_atk
                    eu.max_def = eu.base_def
                    eu.deff = min(eu.deff, eu.max_def)
                    eu.taunt = False
                    eu.status_immune = False
                    eu.reflect_flat = 0
                    eu.reflect_pct = 0
                    eu.haste = False
            p.telemetry.disruptions_applied += 2
        elif k == "hero_sacrifice":
            au = self._pick_ally_target(side, slot, non_barrier=True)
            if au:
                pct_hs = max(1, int(op.get("pct", 50)))
                cap_hs = max(1, int(op.get("cap", 12)))
                dmg = min(cap_hs, max(1, pct_of(self._effective_atk(side, au), pct_hs))) + sp
                self._destroy_unit(side, au, killer_side=side, cause="spell")
                for eu in list(opp.board_units()):
                    if not eu.spell_immune and eu.deff > 0:
                        self._damage_unit(1 - side, eu, dmg, source_side=side, is_aoe=True)
                self._damage_commander(1 - side, dmg, source_side=side)
        elif k == "mana_burn":
            opp.mana_burn_turns = max(opp.mana_burn_turns, max(1, int(op.get("dur", 2))))
            opp.mana_burn_dmg = max(opp.mana_burn_dmg, max(1, int(op.get("v1", 8))))
            p.telemetry.disruptions_applied += 2
        else:
            # Default single-target damage / pure-status spell
            t = self._pick_enemy_target(side, slot, max_mana=int(op.get("cap", 99)))
            raw_v1 = int(op.get("v1", 10))
            dmg = (raw_v1 + sp) if raw_v1 > 0 else 0
            if t is not None and not t.spell_immune:
                if op.get("bonus_if_dmg", 0) > 0 and t.deff < t.max_def:
                    dmg = max(dmg, int(op["bonus_if_dmg"]) + sp)
                pre_def = t.deff
                dealt = self._damage_unit(1 - side, t, dmg, source_side=side) if dmg > 0 else 0
                if op.get("leech", 0) > 0 and dealt > 0:
                    p.heal_hp(int(op["leech"]))
                if op.get("overkill") and dmg > pre_def:
                    self._damage_commander(1 - side, dmg - pre_def, source_side=side)
                if op.get("mana_on_kill") and t.deff <= 0:
                    p.temp_mana += 1
                fx = op.get("fx", "")
                if fx and t.deff > 0:
                    v2 = int(op.get("v2", 3))
                    dur = int(op.get("dur", 1))
                    self._apply_status(1 - side, t, fx, v2 if fx in ("burn", "poison", "bleed", "weaken") else dur, source_side=side)
                if op.get("weaken", 0) > 0 and t.deff > 0:
                    self._apply_status(1 - side, t, "weaken", int(op["weaken"]), source_side=side)
                if op.get("bleed", 0) > 0 and t.deff > 0:
                    self._apply_status(1 - side, t, "bleed", int(op["bleed"]), source_side=side)
                if op.get("root") and t.deff > 0:
                    self._apply_status(1 - side, t, "root", int(op.get("dur", 1)), source_side=side)
                if op.get("silence") and t.deff > 0:
                    self._apply_status(1 - side, t, "silence", int(op.get("dur", 1)), source_side=side)
            elif dmg > 0:
                self._damage_commander(1 - side, dmg, source_side=side)
                p.telemetry.direct_face_spells += 1

        # Draw riders attached to spells (and apply draw-cost discount to newly drawn cards in pure_draw)
        draw_disc = int(op.get("disc", 0)) if k == "pure_draw" else 0
        for _ in range(draw_n):
            if self.done:
                break
            pre_len = len(p.hand)
            self._draw_card(side, check_deckout=True)
            if draw_disc > 0 and p.hand and (len(p.hand) > pre_len or len(p.hand) == p.hand_limit()):
                p.hand[-1].cost_mod = max(-4, p.hand[-1].cost_mod - draw_disc)
        if int(getattr(p, "_evo_first_mage_disc", 0)) > 0:
            p._evo_first_mage_disc = 0
        _evo.evo_on_spell_cast(self, side)
        _bar.bar_on_spell_cast(self, side)
        _mon.mon_on_spell_cast(self, side)
        # #31 Leader (Mages): on spell cast while controlling a Mage, deal 4 direct damage to strongest enemy
        if not self.done and p.leader_ops:
            _tp_sc = p.leader_ops.get("tribe_passive") or {}
            if _tp_sc.get("kind") == "aura_tribe_spell_power" and self._has_matching_tribe_ally(side):
                cands_sc = [eu for eu in opp.board_units() if not eu.is_spy and eu.deff > 0]
                if cands_sc:
                    tgt_sc = max(cands_sc, key=lambda x: (x.atk + x.deff, x.tier, -x.slot))
                    self._damage_unit(1 - side, tgt_sc, max(1, int(_tp_sc.get("v1", 4))), source_side=side)

    # ------------------------------------------------------------------
    # Combat Phase & End of Turn
    # ------------------------------------------------------------------
    def _run_combat_and_end_turn(self, side: int) -> None:
        p = self.players[side]
        opp = self.players[1 - side]

        # V2.8 Evolving pre-combat unspent mana check (#1476 unspent_mana_eot) & V4.2 unspent_mana_forge
        unsp_m = p.mana + p.temp_mana
        if unsp_m >= 2:
            self._advance_board_evo(side, "unspent_mana_eot", 1)
        if unsp_m >= 1:
            n_forge = min(3, unsp_m)
            for _fu in p.board_units():
                if not _fu.is_silenced() and (_fu.unspent_mana_atk > 0 or _fu.unspent_mana_def > 0):
                    _fu.apply_perm_buff(_fu.unspent_mana_atk * n_forge, _fu.unspent_mana_def * n_forge)

        cov = p.active_covenant_ops()
        ban_normal = bool(cov and cov.get("ban_normal_attack")) or bool(cov and cov.get("skip_every_3rd") and self.turn % 3 == 0) or bool(cov and cov.get("ban_attack_if_no_skill_turn") and p.leader_all_skills_turn <= 0)
        ban_face = bool(cov and (cov.get("ban_face_attack") or (int(cov.get("ban_face_attack_lt3_board", 0)) > 0 and p.board_count() < int(cov["ban_face_attack_lt3_board"]))))
        hp_on_atk = int(cov.get("self_hp_on_attack", 0)) if cov else 0
        single_atk = bool(cov and cov.get("single_attacker_turn"))
        attackers_done = 0

        if not ban_normal:
            for slot in range(BOARD_SLOTS):
                if self.done:
                    break
                if single_atk and attackers_done >= 1:
                    break
                u = p.board[slot]
                if u is None or not u.can_attack or u.attacked_this_turn or u.frozen > 0 or u.sleep_turns > 0 or u.disarm_turns > 0 or u.cocoon_turns > 0 or not u.can_ever_attack():
                    continue
                atk = self._effective_atk(side, u)
                if atk <= 0:
                    continue

                attackers_done += 1
                if hp_on_atk > 0:
                    self._damage_commander(side, hp_on_atk, source_side=-1)
                    if self.done:
                        break

                _evo_dbl = (
                    (not u.is_silenced() and u.full_def_double_atk > 0 and u.deff >= u.max_def)
                    or (len(p.hand) <= 3 and any(not _au.is_silenced() and _au.low_hand_double for _au in p.board_units()))
                )
                strikes = 2 if ((u.double_strike and not u.is_silenced()) or u.double_strike_temp or _evo_dbl) else 1
                u.attacked_this_turn = True
                u.attacks_made += 1
                u.had_impact = True
                if u.first_impact_turn < 0:
                    u.first_impact_turn = self.turn
                self._pace_turn_attacks += 1
                if self._pace_first_attack == 0:
                    self._pace_first_attack = self.turn

                for _ in range(strikes):
                    if self.done or p.board[slot] is not u or u.deff <= 0:
                        break
                    # Bleed triggers on attack (attacking monsters only, fixed 5 dmg, no Commander splash)
                    if u.bleed > 0 and not u.is_barrier:
                        bleed_d = 5
                        self._dmg_cause = "dot"
                        dealt_bl = self._damage_unit(side, u, bleed_d, source_side=1 - side, is_dot=True)
                        self._rec_status(1 - side, "bleed", dmg=dealt_bl, kills=1 if u.deff <= 0 else 0)
                        if dealt_bl > 0:
                            self._on_enemy_poison_or_bleed_dmg(side)
                        if u.deff <= 0:
                            break

                    # V4.4 Berserk self-recoil damage on each attack
                    if u.berserk_turns > 0 and u.berserk_recoil > 0:
                        self._dmg_cause = "dot"
                        dealt_bk = self._damage_unit(side, u, u.berserk_recoil, source_side=-1, is_dot=True)
                        self._rec_status(side, "berserk_recoil", dmg=dealt_bk, kills=1 if u.deff <= 0 else 0)
                        if u.deff <= 0:
                            break

                    atk = self._effective_atk(side, u)
                    if atk <= 0:
                        break

                    if u.all_board_and_commander and not u.is_silenced():
                        # Total Sweep: hits ALL enemy monsters AND Enemy Commander simultaneously (low locked ATK)
                        for eu in list(opp.board_units()):
                            if not self.done and u.deff > 0:
                                self._resolve_monster_strike(side, u, eu, atk, is_aoe=True)
                        if not self.done and u.deff > 0 and not ban_face:
                            self._strike_commander(side, u, atk)
                    elif u.is_all_attack:
                        # All-Attack strikes ALL enemy monsters simultaneously (or face if empty)
                        enemies = list(opp.board_units())
                        if enemies:
                            for eu in enemies:
                                if not self.done and u.deff > 0:
                                    self._resolve_monster_strike(side, u, eu, atk, is_aoe=True)
                        elif not ban_face:
                            self._strike_commander(side, u, atk)
                    elif u.strike_lane_and_commander and not u.is_silenced():
                        # Dual Assault: hits opposing monster (or Taunt) AND Enemy Commander simultaneously
                        target = self._pick_combat_target(side, u.slot)
                        if target is not None:
                            self._resolve_monster_strike(side, u, target, atk)
                        if not self.done and u.deff > 0 and not ban_face:
                            self._strike_commander(side, u, atk)
                    else:
                        if u.blind_turns > 0:
                            # Law #33 (Chaotic Blind): attacks ANY random target on the entire battlefield
                            # (enemy monster, other allied monster, enemy Commander, or own Commander)!
                            blind_pool = []
                            for eu in opp.board_units():
                                if not eu.stealth:
                                    blind_pool.append(("enemy_unit", eu))
                            for au in p.board_units():
                                if au is not u:
                                    blind_pool.append(("ally_unit", au))
                            if not ban_face:
                                blind_pool.append(("enemy_leader", None))
                            blind_pool.append(("own_leader", None))
                            b_kind, b_tgt = self.rng.choice(blind_pool)
                            if b_kind == "enemy_unit":
                                self._resolve_monster_strike(side, u, b_tgt, atk)
                            elif b_kind == "ally_unit":
                                self._dmg_cause = "attack"
                                self._damage_unit(side, b_tgt, atk, source_side=side)
                            elif b_kind == "enemy_leader":
                                self._strike_commander(side, u, atk)
                            else:
                                self._dmg_cause = "attack"
                                self._damage_commander(side, atk, source_side=-1)
                        else:
                            target = self._pick_combat_target(side, u.slot)
                            if target is not None:
                                self._resolve_monster_strike(side, u, target, atk)
                            elif not ban_face:
                                self._strike_commander(side, u, atk)

                # V2.8 Evolving: survived combat attack (#1472 self_attacks_survive)
                if not self.done and p.board[slot] is u and u.deff > 0 and u.is_evolving:
                    self._advance_evo(side, u, "self_attacks_survive", 1)

        if self.done:
            return

        # --- End of Turn Phase ---
        # 1. Spy tokens planted on enemy board damage adjacent enemy monsters
        for s_slot in range(BOARD_SLOTS):
            eu = opp.board[s_slot]
            if eu is not None and eu.is_spy:
                sfx = (eu.spy_fx or ("poison" if eu.spy_poison else "none")).lower()
                freeze_pick = None
                freeze_best_atk = -1
                for adj in (s_slot - 1, s_slot + 1):
                    if 0 <= adj < BOARD_SLOTS and opp.board[adj] is not None and not opp.board[adj].is_spy:
                        adj_u = opp.board[adj]
                        self._damage_unit(1 - side, adj_u, eu.spy_dmg, source_side=side, is_dot=True)
                        if adj_u.deff > 0:
                            if sfx == "poison":
                                self._apply_status(1 - side, adj_u, "poison", max(2, (eu.spy_dmg // 2) + 1), source_side=side)
                            elif sfx == "burn":
                                self._apply_status(1 - side, adj_u, "burn", max(2, eu.spy_dmg // 2), source_side=side)
                            elif sfx == "bleed":
                                self._apply_status(1 - side, adj_u, "bleed", max(2, eu.spy_dmg // 2), source_side=side)
                            elif sfx == "weaken":
                                self._apply_status(1 - side, adj_u, "weaken", 2, source_side=side)
                            elif sfx == "freeze" and adj_u.frozen <= 0:
                                ea = self._effective_atk(1 - side, adj_u)
                                if ea > freeze_best_atk:
                                    freeze_best_atk = ea
                                    freeze_pick = adj_u
                if sfx == "freeze" and freeze_pick is not None and freeze_pick.deff > 0:
                    self._apply_status(1 - side, freeze_pick, "freeze", 1, source_side=side)

        # 1c. Regular Monsters End-of-Turn pre-Burn hooks (#471, #472, #562, #541 stealth expire)
        if not self.done:
            _mon.mon_on_turn_end_pre_burn(self, side)

        # 2. DoTs & Shifting Curse tick on active player's units (and return temp mind control)
        for slot in range(BOARD_SLOTS):
            if self.done:
                break
            u = p.board[slot]
            if u is None:
                continue

            # Burn ticks (fixed 6 + escalate aura, hits monsters & barriers, NO Commander splash)
            if u.burn > 0:
                esc_v = sum(eu.burn_escalate_v for eu in opp.board_units() if not eu.is_silenced() and eu.burn_escalate_v > 0)
                if self._leader_aura_on(1 - side) and opp.leader_ops:
                    _osp_b = opp.leader_ops.get("sf_passive") or {}
                    if _osp_b.get("kind") == "sf_bonus_burn_dmg" and any(self._unit_matches_leader_sf(1 - side, eu) for eu in opp.board_units()):
                        esc_v += int(_osp_b.get("v1", 2))
                bd = 6 + esc_v + _mon.mon_get_burn_tick_bonus(self, 1 - side)
                _ocov_bd = opp.active_covenant_ops()
                if _ocov_bd and _ocov_bd.get("cov_double_burn_dmg"):
                    bd *= 2
                self._dmg_cause = "dot"
                dealt_bu = self._damage_unit(side, u, bd, source_side=1 - side, is_dot=True)
                if dealt_bu > 0 and not self.done:
                    _mon.mon_on_burn_tick(self, 1 - side)
                if u.deff > 0 and esc_v <= 0:
                    u.burn_turns = max(0, u.burn_turns - 1)
                    if u.burn_turns <= 0:
                        u.burn = 0
                self._rec_status(1 - side, "burn", dmg=dealt_bu, kills=1 if u.deff <= 0 else 0)
            if p.board[slot] is not u or u.deff <= 0:
                continue

            # Poison ticks (fixed 3 + #759 Blight-Lich bonus, permanent until cleansed or death)
            if u.poison > 0:
                self._dmg_cause = "dot"
                p_d = 3 + _mon.mon_get_poison_tick_bonus(self, 1 - side)
                if self._leader_aura_on(1 - side) and opp.leader_ops:
                    _osp_p = opp.leader_ops.get("sf_passive") or {}
                    if _osp_p.get("kind") == "sf_bonus_poison_dmg" and any(self._unit_matches_leader_sf(1 - side, eu) for eu in opp.board_units()):
                        p_d += int(_osp_p.get("v1", 2))
                _ocov_p2 = opp.active_covenant_ops()
                if _ocov_p2 and _ocov_p2.get("cov_dot_uncleanse_double_tick"):
                    p_d *= 2
                dealt_po = self._damage_unit(side, u, p_d, source_side=1 - side, is_dot=True)
                self._rec_status(1 - side, "poison", dmg=dealt_po, kills=1 if u.deff <= 0 else 0)
                if dealt_po > 0:
                    self._on_enemy_poison_or_bleed_dmg(side)
            if p.board[slot] is not u or u.deff <= 0:
                continue

            # Contagion (العدوى): fixed 2 dmg for 4 turns, attackers only, spreads to 1 adjacent healthy attacker (max 6)
            if u.contagion_turns > 0 and not u.is_barrier:
                self._dmg_cause = "dot"
                dealt_cg = self._damage_unit(side, u, 2, source_side=1 - side, is_dot=True)
                self._rec_status(1 - side, "contagion", dmg=dealt_cg, kills=1 if u.deff <= 0 else 0)
                if u.deff > 0:
                    infected_cnt = sum(1 for _bu in p.board_units() if _bu.contagion_turns > 0)
                    if infected_cnt < 6:
                        for _adj in (slot - 1, slot + 1):
                            if 0 <= _adj < BOARD_SLOTS:
                                _au = p.board[_adj]
                                if _au is not None and not _au.is_barrier and _au.contagion_turns <= 0 and _au.deff > 0:
                                    _au.contagion_turns = 4
                                    self._rec_status(1 - side, "contagion", applied=1)
                                    break
                    u.contagion_turns = max(0, u.contagion_turns - 1)
            if p.board[slot] is not u or u.deff <= 0:
                continue

            # Removed mechanic (Shifting Curse): disabled per Charter Law #26
            u.shifting_curse_dmg = 0

            # V4.5 Dual-Passive Leader System — Turn End
        if not self.done and self._leader_aura_on(side) and p.leader_ops:
            _tp_e = p.leader_ops.get("tribe_passive") or {}
            _sp_e = p.leader_ops.get("sf_passive") or {}
            if _tp_e.get("kind") == "turn_end_heal_all_tribe_def":
                hv_e = int(_tp_e.get("v1", 3))
                for au in p.board_units():
                    if self._unit_matches_leader(side, au):
                        p.telemetry.def_healed += au.heal_def(hv_e)
            elif _tp_e.get("kind") == "turn_end_ping_leader_if_tribe" and self._has_matching_tribe_ally(side):
                self._damage_commander(1 - side, int(_tp_e.get("v1", 5)), source_side=side)
            elif _tp_e.get("kind") == "turn_end_ping_poison_bleed_enemies" and self._has_matching_tribe_ally(side):
                pv_e = int(_tp_e.get("v1", 3))
                for eu in list(opp.board_units()):
                    if not eu.is_spy and eu.deff > 0 and (eu.poison > 0 or eu.bleed > 0):
                        self._damage_unit(1 - side, eu, pv_e, source_side=side, is_aoe=True)
            if _sp_e.get("kind") == "sf_turn_end_weakest_ally_perm_def" and any(self._unit_matches_leader_sf(side, au) for au in p.board_units()):
                allies_e = p.board_units()
                if allies_e:
                    weak_e = min(allies_e, key=lambda x: x.deff)
                    weak_e.apply_perm_buff(0, int(_sp_e.get("v1", 3)))
            elif _sp_e.get("kind") == "sf_turn_end_swarm4_allies_perm_def" and p.board_count() >= 4 and any(self._unit_matches_leader_sf(side, au) for au in p.board_units()):
                df_sw = int(_sp_e.get("v1", 2))
                for au in p.board_units():
                    au.apply_perm_buff(0, df_sw)
            elif _sp_e.get("kind") == "sf_turn_end_after_spell_perm_def" and p.spells_played_turn > 0:
                df_as = int(_sp_e.get("v1", 3))
                for au in p.board_units():
                    if self._unit_matches_leader_sf(side, au):
                        au.apply_perm_buff(0, df_as)
            if _sp_e.get("kind") == "sf_turn_end_full_def_perm_atk":
                av_e = int(_sp_e.get("v1", 2))
                for au in p.board_units():
                    if self._unit_matches_leader_sf(side, au) and au.deff >= au.max_def:
                        au.apply_perm_buff(av_e, 0)
            elif _sp_e.get("kind") == "sf_turn_end_weakest_perm_def":
                if any(self._unit_matches_leader_sf(side, au) for au in p.board_units()):
                    all_au = [au for au in p.board_units() if au.deff > 0]
                    if all_au:
                        weakest_e = min(all_au, key=lambda x: x.deff)
                        weakest_e.apply_perm_buff(0, int(_sp_e.get("v1", 3)))

        # Decrement timed debuffs at END of affected owner's turn (Reform #12 — Turn vs Full Round)
        for slot in range(BOARD_SLOTS):
            u = p.board[slot]
            if u is None or u.deff <= 0:
                continue
            if u.frozen > 0:
                u.frozen -= 1
            if u.silenced > 0:
                u.silenced -= 1
            if u.rooted > 0:
                u.rooted -= 1
            if u.bleed_turns > 0:
                u.bleed_turns -= 1
                if u.bleed_turns <= 0:
                    u.bleed = 0
            if u.weakened > 0:
                u.weakened = 0
            if u.disarm_turns > 0:
                u.disarm_turns -= 1
            if u.skill_locked_turns > 0:
                u.skill_locked_turns -= 1
            if u.shared_pain_turns > 0:
                u.shared_pain_turns -= 1
            if u.atk_halved_turns > 0:
                u.atk_halved_turns -= 1
            if u.sleep_turns > 0:
                u.sleep_turns -= 1
            if u.anti_heal_turns > 0:
                u.anti_heal_turns -= 1
            if u.blind_turns > 0:
                u.blind_turns -= 1
            if u.berserk_turns > 0:
                u.berserk_turns -= 1
            if u.status_immune_turns > 0:
                u.status_immune_turns -= 1
            u.atk_override_1t = -1

            # Return temporary mind-controlled unit at end of turn (Law #43: full board -> original owner's hand)
            if u.temp_mc_orig_owner >= 0 and u.temp_mc_orig_owner != side:
                orig = u.temp_mc_orig_owner
                orig_p = self.players[orig]
                empties = orig_p.empty_slots()
                p.board[slot] = None
                if empties:
                    ns = empties[0]
                    u.owner = orig
                    u.slot = ns
                    u.temp_mc_orig_owner = -1
                    orig_p.board[ns] = u
                elif not u.is_token and u.card_id > 0 and len(orig_p.hand) < orig_p.hand_limit():
                    orig_p.hand.append(HandCard(card_id=u.card_id, cost_mod=0))

        if self.done:
            return

        # 3. Covenant End-of-Turn self-restrictions (e.g., ID 146 Discard Whole Hand, Ally Self-Dmg, Discard Cheapest)
        cov = p.active_covenant_ops()
        if cov:
            _cov_e_cid = int(p.covenant_card_id)
            _cov_e_st = p.telemetry.cov_card_stats.get(_cov_e_cid) if _cov_e_cid > 0 else None
            if _cov_e_cid > 0 and _cov_e_st is None:
                _cov_e_st = [0, 0, 0, 0, 0]
                p.telemetry.cov_card_stats[_cov_e_cid] = _cov_e_st
            if cov.get("discard_hand_eot") and p.hand:
                if _cov_e_st is not None:
                    _cov_e_st[2] += 1
                    _cov_e_st[3] += len(p.hand)
                while p.hand:
                    p.graveyard.append(p.hand.pop().card_id)
            elif cov.get("discard_cheapest_2t") and self.turn % 2 == 0 and p.hand:
                if _cov_e_st is not None:
                    _cov_e_st[2] += 1
                    _cov_e_st[3] += 1
                cheap_i = min(range(len(p.hand)), key=lambda idx: self.db.get(p.hand[idx].card_id).mana)
                p.graveyard.append(p.hand.pop(cheap_i).card_id)
            elif cov.get("discard_cheapest_eot") and p.hand:
                if _cov_e_st is not None:
                    _cov_e_st[2] += 1
                    _cov_e_st[3] += 1
                cheap_i = min(range(len(p.hand)), key=lambda idx: self.db.get(p.hand[idx].card_id).mana)
                p.graveyard.append(p.hand.pop(cheap_i).card_id)
            ally_dmg = int(cov.get("ally_dmg_eot", 0))
            if ally_dmg > 0:
                _units_hit = list(p.board_units())
                if _units_hit and _cov_e_st is not None:
                    _cov_e_st[2] += 1
                    _cov_e_st[4] += ally_dmg * len(_units_hit)
                for au in _units_hit:
                    self._damage_unit(side, au, ally_dmg, source_side=-1, is_dot=True)
            if int(cov.get("self_hp_eot_if_no_copied_hand", 0)) > 0 and not any(hc.is_copied for hc in p.hand):
                self._damage_commander(side, int(cov["self_hp_eot_if_no_copied_hand"]), source_side=-1)
            if cov.get("cov_first_copied_echo_plus1") and p.cov_echo_card_id > 0:
                if len(p.hand) < p.hand_limit():
                    p.add_to_hand(p.cov_echo_card_id, cost_mod=1, is_copied=True)
                    p.telemetry.clones_made += 1
                p.cov_echo_card_id = 0
            if int(cov.get("self_hp_eot_lt3_board", 0)) > 0 and p.board_count() < 3:
                self._damage_commander(side, int(cov["self_hp_eot_lt3_board"]), source_side=-1)
            if int(cov.get("self_hp_eot_not_full6", 0)) > 0 and p.board_count() < 6:
                self._damage_commander(side, int(cov["self_hp_eot_not_full6"]), source_side=-1)
            if int(cov.get("self_hp_eot_if_grave_lt3", 0)) > 0 and len(p.graveyard) < 3:
                self._damage_commander(side, int(cov["self_hp_eot_if_grave_lt3"]), source_side=-1)
            if cov.get("self_sac_weakest_eot") and not self.done:
                weak_e = min(p.board_units(), key=lambda u: u.atk + u.deff, default=None)
                if weak_e is not None:
                    self._destroy_unit(side, weak_e, killer_side=-1)
            if int(cov.get("self_hp_eot_if_no_skill_turn", 0)) > 0 and p.leader_all_skills_turn <= 0 and not self.done:
                self._damage_commander(side, int(cov["self_hp_eot_if_no_skill_turn"]), source_side=-1)
            if cov.get("self_2nd_skill_user_dies_eot") and not self.done:
                for _u2s in list(p.board_units()):
                    if _u2s.skills_used_this_turn >= 2 and not self.done:
                        self._destroy_unit(side, _u2s, killer_side=-1)
            if int(cov.get("lock_1_mana_next_if_no_spell_turn", 0)) > 0 and p.spells_played_turn <= 0:
                p.locked_mana_next = min(3, p.locked_mana_next + int(cov["lock_1_mana_next_if_no_spell_turn"]))
            if int(cov.get("eot_discard_monster_if_gt2_in_hand", 0)) > 0:
                m_idxs = [hi for hi, hc in enumerate(p.hand) if self.db.get(hc.card_id).type == "monster"]
                if len(m_idxs) > int(cov["eot_discard_monster_if_gt2_in_hand"]):
                    di_m = self.rng.choice(m_idxs)
                    p.graveyard.append(p.hand.pop(di_m).card_id)
            if int(cov.get("cov_empty_hand_eot_draw3_t13_1m", 0)) > 0 and len(p.hand) == 0:
                n_d3 = int(cov["cov_empty_hand_eot_draw3_t13_1m"])
                for _ in range(n_d3):
                    pre_h = len(p.hand)
                    self._draw_card(side, check_deckout=False)
                    if len(p.hand) > pre_h:
                        nhc = p.hand[-1]
                        nc_d = self.db.get(nhc.card_id)
                        if nc_d.type == "monster" and nc_d.tier in (1, 2, 3):
                            nhc.cost_mod -= max(0, nc_d.mana - 1)

        # 3a. V4.3 Symmetric World End-of-Turn Covenant Laws (both_eot_board_dmg, both_hand_ge5_dmg, both_unspent_mana_dmg)
        for _eu_eph in list(p.board_units()):
            if _eu_eph.ephemeral_die_eot:
                p.board[_eu_eph.slot] = None
            elif _eu_eph.temp_cleave_1t:
                _eu_eph.temp_cleave_1t = False
        p.death_mana_turn_rem = 0
        p.next_skill_disc_1t = 0
        p.turn_skill_disc_1t = 0
        p.first_spell_disc_1t = 0
        p.free_skills_1t = False
        p.skill_mana_refund_rem = 0
        for _u_sc1 in p.board_units():
            _u_sc1.next_skill_cost1 = False
            _u_sc1._tr_de_next_skill_disc = 0
            if _u_sc1.temp_bypass_1t:
                _u_sc1.temp_bypass_1t = False
                if not any(pa.get("kind") in ("bypass", "pierce") for pa in _u_sc1.passives):
                    _u_sc1.bypass_pct = 0
        if not self.done:
            _eot_b_dmg = self._world_cov_sum("both_eot_board_dmg")
            if _eot_b_dmg > 0:
                for _bs in (0, 1):
                    for _bu in list(self.players[_bs].board_units()):
                        if not self.done:
                            self._damage_unit(_bs, _bu, _eot_b_dmg, source_side=-1, is_dot=True)
        if not self.done and len(p.hand) >= 5:
            _h5_dmg = self._world_cov_sum("both_hand_ge5_dmg")
            if _h5_dmg > 0:
                self._damage_commander(side, _h5_dmg, source_side=-1)
        if not self.done:
            _unsp_cov = self._world_cov_sum("both_unspent_mana_dmg")
            _unsp_m_now = p.mana + p.temp_mana
            if _unsp_cov > 0 and _unsp_m_now > 0:
                self._damage_commander(side, _unsp_cov * _unsp_m_now, source_side=-1)
            if p.mana_burn_turns > 0:
                p.mana_burn_turns -= 1
                if _unsp_m_now > 0 and p.mana_burn_dmg > 0:
                    mb_dmg = min(40, p.mana_burn_dmg * _unsp_m_now)
                    self._damage_commander(side, mb_dmg, source_side=1 - side)
                if p.mana_burn_turns <= 0:
                    p.mana_burn_dmg = 0
        # V4.3 Mana Bank & Tempo Rhythm (both_mana_bank_cap, both_idle_dmg, both_active3_heal)
        if not self.done:
            _mb_cap = self._world_cov_sum("both_mana_bank_cap")
            _cov_mb = p.active_covenant_ops()
            if _cov_mb and int(_cov_mb.get("cov_mana_bank_cap", 0)) > 0:
                _mb_cap += int(_cov_mb["cov_mana_bank_cap"])
            p.cov_mana_bank_next = min(_mb_cap, p.mana + p.temp_mana) if _mb_cap > 0 else 0
            if p.cards_played_turn == 0:
                _id_dmg = self._world_cov_sum("both_idle_dmg")
                if _id_dmg > 0:
                    self._damage_commander(side, _id_dmg, source_side=-1)
            elif p.cards_played_turn >= 3:
                _a3_h = self._world_cov_sum("both_active3_heal")
                if _a3_h > 0:
                    self._heal_commander_with_hooks(side, _a3_h)

        # 3b. V2.8 End-of-Turn Evolving condition checks (#1473, #1478, #1481, #1491, #1492, #1499)
        if not self.done:
            self._advance_board_evo(side, "turns_survived", 1)
            if p.hp < opp.hp:
                self._advance_board_evo(side, "lower_hp_eot", 1)
            if p.board_count() >= 4:
                self._advance_board_evo(side, "wide_board_4_eot", 1)
            if len(p.hand) <= 3:
                self._advance_board_evo(side, "low_hand_3_eot", 1)
            for _u in list(p.board_units()):
                if _u.deff <= 0 or not _u.is_evolving:
                    continue
                if _u.evo_cond == "opp_lane_end_turn":
                    if 0 <= _u.slot < BOARD_SLOTS and opp.board[_u.slot] is not None and opp.board[_u.slot].deff > 0 and not opp.board[_u.slot].is_spy:
                        self._advance_evo(side, _u, "opp_lane_end_turn", 1)
                elif _u.evo_cond == "full_def_eot":
                    if _u.deff >= _u.max_def:
                        self._advance_evo(side, _u, "full_def_eot", 1)

        # 3c. V4.2 End-of-Turn Hidden Dual-Stance checks for defender (1 - side):
        #     HS-06B (no ally died), HS-13A/B (high/low mana spend), HS-15B (no special played), HS-18A/B (hand size), HS-20B (survived!)
        if not self.done:
            self._trigger_hidden_stances(1 - side, "opp_end_turn", unspent_mana=p.mana + p.temp_mana)

        # 4. Roll up turn-level Excitement & Anomaly telemetry (zero overhead!)
        if not self.done:
            _evo.evo_on_turn_end(self, side)
            _bar.bar_on_turn_end(self, side, unspent_mana=int(p.mana + p.temp_mana))
        self._record_turn_excitement(side)

        if self.done:
            return

        # Advance turn
        self.active = 1 - side
        if self.active == 0:
            self.turn += 1
            # Constitution Sudden Death Penalty: after Turn 40, BOTH players lose 100 HP every round!
            if self.turn > 40:
                p0, p1 = self.players[0], self.players[1]
                p0.hp -= 100
                p1.hp -= 100
                if p0.hp <= 0 or p1.hp <= 0:
                    if p0.hp > p1.hp:
                        p0.hp = max(0, p0.hp)
                        p1.hp = max(0, p1.hp)
                        self._finish(0, "SuddenDeathHP")
                    elif p1.hp > p0.hp:
                        p0.hp = max(0, p0.hp)
                        p1.hp = max(0, p1.hp)
                        self._finish(1, "SuddenDeathHP")
                    else:
                        p0.hp = max(0, p0.hp)
                        p1.hp = max(0, p1.hp)
                        self._finish(-1, "SuddenDeathDraw")
                    return
        if self.turn > MAX_TURNS:
            if self.players[0].hp > self.players[1].hp:
                self._finish(0, "TurnLimitHP")
            elif self.players[1].hp > self.players[0].hp:
                self._finish(1, "TurnLimitHP")
            else:
                self._finish(-1, "TurnLimitDraw")
            return

        self._begin_turn(self.active)

    def _pick_combat_target(self, side: int, slot: int) -> Optional[MonsterUnit]:
        opp = self.players[1 - side]
        _att_cov = self.players[side].active_covenant_ops()
        _hive_bypass_taunt = bool(_att_cov and _att_cov.get("cov_4plus_board_ignore_taunt") and len(self.players[side].board_units()) >= 4)
        _ignore_taunt = bool((_att_cov and _att_cov.get("opp_disable_taunt_evasion")) or _hive_bypass_taunt)
        # Taunt takes priority (nearest Taunt) unless disabled by Covenant
        if not _ignore_taunt:
            taunts = [u for u in opp.board_units() if u.taunt and not u.stealth]
            if taunts:
                taunts.sort(key=lambda u: abs(u.slot - slot))
                return taunts[0]
        # Direct opposite lane (Hive #134 also bypasses opposing Taunt/Barrier to strike Commander directly)
        opp_u = opp.board[slot]
        if opp_u is not None and not opp_u.stealth:
            if _hive_bypass_taunt and (opp_u.taunt or opp_u.is_barrier):
                return None
            return opp_u
        return None

    def _resolve_monster_strike(self, side: int, attacker: MonsterUnit, defender: MonsterUnit, atk: int, is_aoe: bool = False) -> None:
        p = self.players[side]
        opp_side = 1 - side
        opp = self.players[opp_side]
        # V4.2 Hidden Stance on Enemy Attack (smart Spy guard: 1-ATK undercover spy never wastes planter's Hidden Stance!)
        if (not attacker.is_spy) and self._trigger_hidden_stances(opp_side, "attack_unit", attacker=attacker, defender=defender, atk=atk):
            return
        if defender.deff <= 0 or attacker.deff <= 0 or self.done:
            return
        pt = p.telemetry
        pt.cq_total_strikes += 1
        pt.cq_unit_clashes += 1
        if defender.is_barrier or defender.taunt:
            pt.cq_intercepted_strikes += 1

        # Evasion check
        ev = self._effective_evasion(opp_side, defender)
        if getattr(defender, "_evo_first_evade_turn", -1) != self.turn and any(pa.get("kind") == "evo_air_first_evade_pct" for pa in defender.passives):
            defender._evo_first_evade_turn = self.turn
        if ev > 0 and self.rng.random() * 100.0 < ev:
            opp.telemetry.evasions_triggered += 1
            opp.telemetry.mp_passive_triggers += 1
            pt.cq_whiff_strikes += 1
            _evo.evo_on_evade(self, opp_side, defender, side, attacker)
            _bar.bar_on_evade(self, opp_side, defender, side, attacker)
            _mon.mon_on_evade(self, opp_side, defender, side, attacker)
            return

        # Strip buffs bonus passive & Leader Anti-Barrier/Taunt continuous blessing
        dmg = int(atk)
        _cb_red = self._world_cov_sum("both_combat_dmg_reduce")
        if _cb_red > 0 and dmg > 0:
            dmg = max(1, dmg - _cb_red)
        if self._unit_matches_leader(side, attacker) and p.leader_ops:
            l_ab = int(p.leader_ops.get("aura_anti_barrier", 0))
            if l_ab > 0 and (defender.is_barrier or defender.taunt):
                dmg += l_ab
            _sp_b = p.leader_ops.get("sf_passive") or {}
            if _sp_b.get("kind") == "sf_bonus_vs_barrier" and defender.is_barrier and self._unit_matches_leader_sf(side, attacker):
                dmg += int(_sp_b.get("v1", 5))
            elif _sp_b.get("kind") == "sf_bonus_vs_bleeding" and defender.bleed > 0 and self._unit_matches_leader_sf(side, attacker):
                dmg += int(_sp_b.get("v1", 4))
            _tp_b = p.leader_ops.get("tribe_passive") or {}
            if _tp_b.get("kind") == "tribe_post_skill_attack_bonus_once" and attacker.skills_used_this_turn > 0 and p.leader_post_skill_atk_turn != self.turn:
                p.leader_post_skill_atk_turn = self.turn
                dmg += int(_tp_b.get("v1", 5))
            if _sp_b.get("kind") == "sf_post_spell_first_attack_bonus_once" and p.spells_played_turn > 0 and p.leader_sf_post_spell_atk_turn != self.turn and self._unit_matches_leader_sf(side, attacker):
                p.leader_sf_post_spell_atk_turn = self.turn
                dmg += int(_sp_b.get("v1", 4))
        _cov_dv = p.active_covenant_ops()
        if _cov_dv and int(_cov_dv.get("cov_dot_enemy_vuln_25", 0)) > 0 and (defender.poison > 0 or defender.bleed > 0):
            dmg += max(1, pct_of(dmg, int(_cov_dv["cov_dot_enemy_vuln_25"])))
        p.attacks_made_turn += 1
        if _cov_dv and _cov_dv.get("cov_turn_start_fill_t12_and_5atk_2x") and p.attacks_made_turn >= 5:
            dmg *= 2
        if _cov_dv and int(_cov_dv.get("self_combat_atk_halved", 0)) > 0 and dmg > 0:
            dmg = max(1, pct_of(dmg, 100 - int(_cov_dv["self_combat_atk_halved"])))
        if not attacker.is_silenced() and attacker.strip_buffs_bonus > 0:
            if defender.perm_atk_buff > 0 or defender.perm_def_buff > 0:
                defender.atk = max(0, defender.atk - defender.perm_atk_buff)
                defender.perm_atk_buff = 0
                dmg += attacker.strip_buffs_bonus

        atk_pre_def = attacker.deff
        def_pre_def = defender.deff
        def_was_wounded = (defender.deff < defender.max_def)
        def_was_burning = (defender.burn_turns > 0)
        def_was_poisoned = (defender.poison > 0)
        def_was_rooted = (defender.rooted > 0)
        def_was_impaired = (defender.frozen > 0 or defender.disarm_turns > 0 or defender.sleep_turns > 0 or defender.skill_locked_turns > 0)
        def_was_weakened = (defender.weakened > 0 or defender.atk < defender.base_atk)
        if def_was_impaired:
            defender._mon_was_impaired_death = True
        def_tier = defender.tier
        pre_diff = p.hp - opp.hp

        self._dmg_cause = "attack"
        dmg += _evo.evo_attack_bonus_dmg(self, side, attacker, defender)
        dmg += _mon.mon_attack_bonus_dmg(self, side, attacker, defender)
        dmg = max(0, dmg + _bar.bar_get_atk_mod(self, side, attacker))
        _bar_bp = _bar.bar_get_bypass_pct(self, side, attacker)
        if _bar_bp > 0 and defender.is_barrier and dmg > 0:
            self._damage_commander(opp_side, max(1, pct_of(dmg, _bar_bp)), source_side=side)
        dealt = self._damage_unit(opp_side, defender, dmg, source_side=side, killer_unit=attacker, is_aoe=is_aoe)
        if dealt > 0 and attacker.deff > 0 and not self.done:
            _bar.bar_on_combat_retaliate(self, opp_side, defender, side, attacker)
            _mon.mon_on_combat_defended(self, opp_side, defender, side, attacker, dealt)
        attacker.dmg_dealt_total += dealt
        if dealt > 0 and def_was_wounded and attacker.deff > 0 and attacker.is_evolving:
            self._advance_evo(side, attacker, "attack_wounded_enemy", 1)
        _evo.evo_on_attack_after(self, side, attacker, defender, def_was_wounded)
        _mon.mon_on_attack_after(self, side, attacker, defender, dmg, dealt, def_pre_def, def_was_burning, def_was_poisoned, def_was_rooted, def_was_impaired, def_was_weakened)
        if defender.deff > 0:
            defender._mon_was_impaired_death = False
        if dealt <= 0:
            pt.cq_whiff_strikes += 1
        def_died = (defender.deff <= 0)
        if def_died:
            pt.cq_lethal_strikes += 1
            # V4.3 Covenant Overkill carryover (both_overkill_pct + rew_overkill_pct)
            if not self.done and dmg > def_pre_def:
                _att_cov_ov = p.active_covenant_ops()
                _ov_pct = min(100, self._world_cov_sum("both_overkill_pct") + (int(_att_cov_ov.get("rew_overkill_pct", 0)) if _att_cov_ov else 0))
                if _ov_pct > 0:
                    _ov_dmg = max(1, pct_of(dmg - def_pre_def, _ov_pct))
                    self._damage_commander(opp_side, _ov_dmg, source_side=side)

        # Dark Arena (6): Dark non-Barrier attackers restore +5/+10/+15 fixed DEF to themselves on attack!
        if dealt > 0 and attacker.deff > 0 and not attacker.is_barrier and self.env_id == 6 and self.env_level > 0 and attacker.element == 6:
            drain_d = (5, 10, 15)[min(2, max(0, self.env_level - 1))]
            p.telemetry.def_healed += attacker.heal_def(drain_d)

        # On-hit DoTs, Fixed Blood Siphon (50% Self-DEF) / Fixed Life Leech (25% Commander HP, mutually exclusive)
        if dealt > 0:
            _lops = p.leader_ops if (self._unit_matches_leader(side, attacker) and p.leader_ops) else None
            _l_leech_m = int(_lops.get("aura_leech", 0)) if _lops else 0
            if attacker.has_active_blood_siphon() and attacker.deff > 0:
                siphon_amt = max(1, pct_of(dealt, 50))
                if attacker.anti_heal_turns <= 0:
                    healed_s = attacker.heal_def(siphon_amt)
                    over_s = max(0, siphon_amt - healed_s)
                    _, added_s = attacker.apply_perm_buff(0, over_s) if over_s > 0 else (0, 0)
                    p.telemetry.def_healed += healed_s + added_s
                pt.mp_passive_triggers += 1
            elif attacker.has_active_leech(_l_leech_m):
                p.heal_hp(max(1, pct_of(dealt, 25)))
                pt.mp_passive_triggers += 1
            if defender.deff > 0:
                if not attacker.is_silenced() and attacker.corrode_max_def > 0:
                    defender.max_def = max(1, defender.max_def - attacker.corrode_max_def)
                    defender.deff = min(defender.deff, defender.max_def)
                _cov_cor = p.active_covenant_ops()
                if _cov_cor and int(_cov_cor.get("rew_corrode_max_def", 0)) > 0:
                    defender.max_def = max(1, defender.max_def - int(_cov_cor["rew_corrode_max_def"]))
                    defender.deff = min(defender.deff, defender.max_def)
                b_amt = (0 if attacker.is_silenced() else attacker.on_hit_burn) + (int(_lops.get("aura_burn", 0)) if _lops else 0)
                if b_amt > 0:
                    self._apply_status(opp_side, defender, "burn", b_amt, source_side=side)
                    pt.mp_passive_triggers += 1
                p_amt = (0 if attacker.is_silenced() else attacker.on_hit_poison) + (int(_lops.get("aura_poison", 0)) if _lops else 0)
                if p_amt > 0:
                    self._apply_status(opp_side, defender, "poison", p_amt, source_side=side)
                    pt.mp_passive_triggers += 1
                bl_amt = (0 if attacker.is_silenced() else attacker.on_hit_bleed) + (int(_lops.get("aura_bleed", 0)) if _lops else 0)
                if bl_amt > 0:
                    self._apply_status(opp_side, defender, "bleed", bl_amt, source_side=side)
                    pt.mp_passive_triggers += 1
                if not attacker.is_silenced() and attacker.on_hit_contagion > 0 and not defender.is_barrier:
                    self._apply_status(opp_side, defender, "contagion", 4, source_side=side)
                    pt.mp_passive_triggers += 1

            # Cleave splash to adjacent enemy slots (50% of main damage)
            clv_pct = (0 if attacker.is_silenced() else attacker.cleave_pct) + (int(_lops.get("aura_cleave_pct", 0)) if _lops else 0) + (50 if attacker.temp_cleave_1t else 0)
            if clv_pct > 0:
                pt.mp_passive_triggers += 1
                cdmg = max(1, dmg // 2)
                for adj in (defender.slot - 1, defender.slot + 1):
                    if 0 <= adj < BOARD_SLOTS and opp.board[adj] is not None:
                        c_dealt = self._damage_unit(opp_side, opp.board[adj], cdmg, source_side=side, is_aoe=True)
                        attacker.dmg_dealt_total += c_dealt
            # V4.5 Pyro Leader Combat Hooks (#11, #54, #66)
            if _lops and not self.done:
                _sp_cb = _lops.get("sf_passive") or {}
                _sk_cb = str(_sp_cb.get("kind", ""))
                if _sk_cb == "sf_combat_splash_leader" and self._unit_matches_leader_sf(side, attacker):
                    self._damage_commander(opp_side, int(_sp_cb.get("v1", 3)), source_side=side)
                elif _sk_cb == "sf_attack_cleave_flat_once" and p.leader_sf_cleave_turn != self.turn and self._unit_matches_leader_sf(side, attacker):
                    p.leader_sf_cleave_turn = self.turn
                    fl_d = int(_sp_cb.get("v1", 3))
                    for adj in (defender.slot - 1, defender.slot + 1):
                        if 0 <= adj < BOARD_SLOTS and opp.board[adj] is not None and not opp.board[adj].is_spy:
                            self._damage_unit(opp_side, opp.board[adj], fl_d, source_side=side, is_aoe=True)
                elif _sk_cb == "sf_combat_25pct_leader_no_barrier" and not defender.is_barrier and self._unit_matches_leader_sf(side, attacker):
                    pct_d = max(1, pct_of(dealt, int(_sp_cb.get("v1", 25))))
                    self._damage_commander(opp_side, pct_d, source_side=side)
                elif _sk_cb == "sf_attack_dot_heal_self" and (defender.poison > 0 or defender.bleed > 0) and attacker.deff > 0 and self._unit_matches_leader_sf(side, attacker):
                    p.telemetry.def_healed += attacker.heal_def(int(_sp_cb.get("v1", 3)))
                elif _sk_cb == "sf_attack_steal_perm_buffs" and attacker.deff > 0 and self._unit_matches_leader_sf(side, attacker):
                    st_a = max(0, defender.perm_atk_buff)
                    st_d = max(0, defender.perm_def_buff)
                    if st_a > 0:
                        defender.atk = max(0, defender.atk - st_a)
                        defender.perm_atk_buff = 0
                    if st_d > 0:
                        defender.max_def = max(1, defender.max_def - st_d)
                        defender.deff = min(defender.deff, defender.max_def)
                        defender.perm_def_buff = 0
                    if st_a > 0 or st_d > 0:
                        attacker.apply_perm_buff(st_a, st_d)
                elif _sk_cb == "sf_attack_blind_1t" and not defender.is_barrier and defender.deff > 0 and self._unit_matches_leader_sf(side, attacker):
                    self._apply_status(opp_side, defender, "blind", int(_sp_cb.get("v1", 1)), source_side=side)
                elif _sk_cb == "sf_attack_steal_perm_def" and attacker.deff > 0 and self._unit_matches_leader_sf(side, attacker):
                    st_v = int(_sp_cb.get("v1", 2))
                    if defender.max_def > 1:
                        actual_st = min(st_v, defender.max_def - 1)
                        defender.max_def = max(1, defender.max_def - actual_st)
                        defender.deff = min(defender.deff, defender.max_def)
                        attacker.apply_perm_buff(0, actual_st)
                elif _sk_cb == "sf_attack_swarm4_ping_per_ally_once" and p.leader_swarm4_ping_turn != self.turn and p.board_count() >= 4 and self._unit_matches_leader_sf(side, attacker):
                    p.leader_swarm4_ping_turn = self.turn
                    sw_dmg = int(_sp_cb.get("v1", 2)) * max(1, p.board_count() - 1)
                    self._damage_commander(opp_side, sw_dmg, source_side=side)
                _tp_cb = _lops.get("tribe_passive") or {}
                _tk_cb = str(_tp_cb.get("kind", ""))
                if _tk_cb == "tribe_attack_bleed" and not defender.is_barrier and defender.deff > 0:
                    self._apply_status(opp_side, defender, "bleed", int(_tp_cb.get("v1", 3)), source_side=side)
                elif _tk_cb == "tribe_attack_poison" and defender.deff > 0:
                    self._apply_status(opp_side, defender, "poison", 1, source_side=side)

        # Reflect / Thorns retaliation (automatic, works even on Barriers; skipped under both_no_reflect!)
        if not attacker.is_spy and not self._world_cov_any("both_no_reflect"):
            if self._unit_matches_leader_sf(opp_side, defender) and opp.leader_ops:
                _osp_wk = opp.leader_ops.get("sf_passive") or {}
                if _osp_wk.get("kind") == "sf_on_attacked_weaken_attacker_perm" and attacker.deff > 0 and not attacker.is_barrier:
                    attacker.atk = max(0, attacker.atk - int(_osp_wk.get("v1", 2)))
            self._dmg_cause = "counter"
            r_flat, r_pct = self._effective_reflect(opp_side, defender)
            ref_dmg = r_flat + (pct_of(dmg, r_pct) if r_pct > 0 else 0)
            if ref_dmg > 0 and attacker.deff > 0:
                opp.telemetry.reflect_dmg_dealt += ref_dmg
                opp.telemetry.mp_passive_triggers += 1
                r_dealt = self._damage_unit(side, attacker, ref_dmg, source_side=opp_side)
                defender.dmg_dealt_total += r_dealt

        # Defender counter-attack (skipped under both_no_counter!)
        if not self._world_cov_any("both_no_counter") and defender.deff > 0 and attacker.deff > 0 and defender.can_ever_attack() and defender.frozen <= 0:
            c_atk = self._effective_atk(opp_side, defender)
            if c_atk > 0:
                cnt_dealt = self._damage_unit(side, attacker, c_atk, source_side=opp_side)
                defender.dmg_dealt_total += cnt_dealt

        if not self.done and self._unit_matches_leader(opp_side, defender) and opp.leader_ops:
            _sp_def = opp.leader_ops.get("sf_passive") or {}
            if _sp_def.get("kind") == "sf_on_attacked_weaken_attacker_perm" and self._unit_matches_leader_sf(opp_side, defender):
                if not attacker.is_barrier and attacker.deff > 0:
                    attacker.atk = max(0, attacker.atk - int(_sp_def.get("v1", 2)))
        if dealt > 0 and attacker.deff > 0 and not self.done and self._unit_matches_leader(side, attacker) and p.leader_ops:
            _tp_surv_a = p.leader_ops.get("tribe_passive") or {}
            if _tp_surv_a.get("kind") == "tribe_attack_survive_perm_def":
                attacker.apply_perm_buff(0, int(_tp_surv_a.get("v1", 2)))

        atk_taken = max(0, atk_pre_def - attacker.deff)
        atk_died = (attacker.deff <= 0)
        if not atk_died and self._unit_matches_leader(side, attacker) and p.leader_ops:
            _tp_as = p.leader_ops.get("tribe_passive") or {}
            if _tp_as.get("kind") == "tribe_attack_survive_perm_def":
                attacker.apply_perm_buff(0, int(_tp_as.get("v1", 2)))
        if not atk_died and not self.done:
            _cov_csa = p.active_covenant_ops()
            if _cov_csa and _cov_csa.get("cov_combat_survive_full_def") and attacker.deff < attacker.max_def:
                p.telemetry.def_healed += attacker.heal_def(attacker.max_def)
            if _cov_csa and _cov_csa.get("cov_combat_inflicts_poison") and not def_died and defender.deff > 0:
                self._apply_status(1 - side, defender, "poison", 1, source_side=side)
        if not def_died and not self.done:
            _cov_csd = opp.active_covenant_ops()
            if _cov_csd and _cov_csd.get("cov_combat_survive_full_def") and defender.deff < defender.max_def:
                opp.telemetry.def_healed += defender.heal_def(defender.max_def)
            if _cov_csd and _cov_csd.get("cov_combat_inflicts_poison") and not atk_died and attacker.deff > 0:
                self._apply_status(side, attacker, "poison", 1, source_side=1 - side)
            if _cov_csd and _cov_csd.get("cov_double_counter_and_barrier_ref50") and dealt > 0:
                if defender.is_barrier:
                    ref_b = max(1, pct_of(dealt, 50))
                    if attacker.deff > 0:
                        self._damage_unit(side, attacker, ref_b, source_side=opp_side, is_dot=True)
                    if not self.done:
                        self._damage_commander(side, ref_b, source_side=opp_side)
                elif attacker.deff > 0 and defender.atk > 0:
                    self._damage_unit(side, attacker, self._effective_atk(opp_side, defender), source_side=opp_side, is_dot=True)
        if def_died and atk_died:
            pt.cq_mutual_kills += 1
            pt.cq_fair_trades += 1
        elif def_died and atk_taken == 0:
            pt.cq_clean_kills += 1
        elif dealt > 0 and atk_taken > 0:
            pt.cq_fair_trades += 1
        if (def_died and def_tier >= 5) or dealt >= 25 or (pre_diff < 0 and (p.hp - opp.hp) >= 0):
            pt.cq_swing_strikes += 1

    def _strike_commander(self, side: int, attacker: MonsterUnit, dmg: int) -> None:
        p = self.players[side]
        opp = self.players[1 - side]
        # V4.2 Hidden Stance on Face Attack (smart Spy guard)
        if (not attacker.is_spy) and self._trigger_hidden_stances(1 - side, "attack_face", attacker=attacker, dmg=dmg):
            return
        if self.done or attacker.deff <= 0:
            return
        _cb_red_f = self._world_cov_sum("both_combat_dmg_reduce")
        if _cb_red_f > 0 and dmg > 0:
            dmg = max(1, dmg - _cb_red_f)
        pre_diff = p.hp - opp.hp
        p.telemetry.cq_total_strikes += 1
        p.telemetry.cq_face_strikes += 1
        if 0 <= attacker.slot < BOARD_SLOTS and opp.board[attacker.slot] is None:
            p.telemetry.mf_open_lane_strikes += 1
        attacker.dmg_dealt_total += max(0, int(dmg))
        self._dmg_cause = "attack"
        self._damage_commander(1 - side, dmg, source_side=side)
        if dmg > 0 and not self.done:
            _bar.bar_on_hit_leader(self, side)
        _mon.mon_on_hit_leader(self, side, attacker)
        _w_fr_pct = 0
        if dmg > 0 and not self.done:
            _fr_cov = opp.active_covenant_ops()
            if _fr_cov and int(_fr_cov.get("opp_face_hit_recoil", 0)) > 0:
                self._damage_commander(side, int(_fr_cov["opp_face_hit_recoil"]), source_side=1 - side)
            _w_fr_pct = min(80, self._world_cov_sum("both_face_recoil_pct"))
        if opp.leader_face_recoil_turns > 0:
            _w_fr_pct = max(_w_fr_pct, 50)
            if _w_fr_pct > 0 and attacker.deff > 0 and not self.done:
                self._damage_unit(side, attacker, max(1, pct_of(dmg, _w_fr_pct)), source_side=1 - side, is_dot=True)
        if dmg > 0 and attacker.deff > 0 and attacker.is_evolving and not self.done:
            self._advance_evo(side, attacker, "self_hits_commander", 1)
        # Dark Arena (6): Dark non-Barrier attackers restore +5/+10/+15 fixed DEF to themselves on attack!
        if dmg > 0 and attacker.deff > 0 and not attacker.is_barrier and self.env_id == 6 and self.env_level > 0 and attacker.element == 6:
            drain_d = (5, 10, 15)[min(2, max(0, self.env_level - 1))]
            p.telemetry.def_healed += attacker.heal_def(drain_d)
        _l_leech = int(p.leader_ops.get("aura_leech", 0)) if (self._unit_matches_leader(side, attacker) and p.leader_ops) else 0
        if dmg > 0 and attacker.has_active_blood_siphon() and attacker.deff > 0:
            siphon_face = max(1, pct_of(dmg, 50))
            if attacker.anti_heal_turns <= 0:
                healed_sf = attacker.heal_def(siphon_face)
                over_sf = max(0, siphon_face - healed_sf)
                _, added_sf = attacker.apply_perm_buff(0, over_sf) if over_sf > 0 else (0, 0)
                p.telemetry.def_healed += healed_sf + added_sf
            p.telemetry.mp_passive_triggers += 1
        elif dmg > 0 and attacker.has_active_leech(_l_leech):
            p.heal_hp(max(1, pct_of(dmg, 25)))
        if dmg > 0 and not self.done and self._unit_matches_leader(side, attacker) and p.leader_ops:
            _tp_f = p.leader_ops.get("tribe_passive") or {}
            _sp_f = p.leader_ops.get("sf_passive") or {}
            if p.leader_face_hit_turn != self.turn and _tp_f.get("kind") == "first_face_hit_draw":
                p.leader_face_hit_turn = self.turn
                _cov_f = p.active_covenant_ops()
                if p.no_draw_turns <= 0 and not (_cov_f and _cov_f.get("ban_self_extra_draw")):
                    self._draw_card(side, check_deckout=False)
                if _sp_f.get("kind") == "sf_face_hit_bank_mana" and self._unit_matches_leader_sf(side, attacker):
                    p.leader_mana_bank_next += int(_sp_f.get("v1", 1))
            elif _sp_f.get("kind") == "sf_face_hit_bank_mana" and self._unit_matches_leader_sf(side, attacker) and p.leader_face_hit_turn != self.turn:
                p.leader_face_hit_turn = self.turn
                p.leader_mana_bank_next += int(_sp_f.get("v1", 1))
            if _tp_f.get("kind") == "face_hit_steal_opp_deck_every_2t" and (self.turn - p.leader_face_steal_turn) >= 2:
                if opp.deck and len(p.hand) < p.hand_limit():
                    p.leader_face_steal_turn = self.turn
                    r_di = self.rng.randrange(len(opp.deck))
                    stolen_cid = opp.deck.pop(r_di)
                    p.add_to_hand(stolen_cid, is_copied=True)
                    p.telemetry.disruptions_applied += 1
                    p.telemetry.clones_made += 1
        if dmg > 0 and not attacker.is_silenced() and attacker.steal_aether_face and opp.max_mana > 0:
            opp.max_mana = max(0, opp.max_mana - 1)
            opp.mana = min(opp.mana, opp.max_mana + 1)
            if p.max_mana < p.mana_cap():
                p.max_mana += 1
                if p.max_mana >= min(10, p.mana_cap()) and p.telemetry.re_reach_cap_turn == 0:
                    p.telemetry.re_reach_cap_turn = self.turn
            p.telemetry.disruptions_applied += 1
            p.telemetry.mp_passive_triggers += 1
            p.telemetry.mf_new15_uses += 1
        elif dmg > 0 and not attacker.is_silenced() and attacker.burn_enemy_aether_face and opp.max_mana > 0:
            opp.max_mana = max(0, opp.max_mana - 1)
            opp.mana = min(opp.mana, opp.max_mana + 1)
            p.telemetry.disruptions_applied += 1
            p.telemetry.mp_passive_triggers += 1
        if dmg >= 25 or (pre_diff < 0 and (p.hp - opp.hp) >= 0):
            p.telemetry.cq_swing_strikes += 1

    # ------------------------------------------------------------------
    # Damage, Death, Undying, Hydra Split, Last Breath & Special Helpers
    # ------------------------------------------------------------------
    def _on_unit_healed(self, phase: str, u: MonsterUnit, val: int, excess: int) -> int:
        if self.done or u.owner not in (0, 1):
            return val
        if phase == "pre":
            if (u.poison > 0 or u.bleed > 0):
                _ocov_bh = self.players[1 - u.owner].active_covenant_ops()
                if _ocov_bh and _ocov_bh.get("cov_dot_blocks_enemy_heal"):
                    return 0
            cov = self.players[u.owner].active_covenant_ops()
            if cov and cov.get("cov_double_all_healing"):
                return val * 2
            return val
        cov = self.players[u.owner].active_covenant_ops()
        if not cov:
            return val
        if excess > 0 and cov.get("cov_overheal_to_opp_leader"):
            self._damage_commander(1 - u.owner, excess, source_side=u.owner)
        if val > 0 and cov.get("cov_unit_heal_mirrors_leader") and not self.done:
            self._heal_commander_with_hooks(u.owner, val)
        return val

    def _heal_unit_with_hooks(self, side: int, u: MonsterUnit, amount: int) -> int:
        if u is None or u.deff <= 0 or amount <= 0 or self.done:
            return 0
        p = self.players[side]
        cov = p.active_covenant_ops()
        if cov and (cov.get("ban_self_heal") or cov.get("both_no_heal")):
            return 0
        healed = u.heal_def(max(0, int(amount)))
        if healed > 0:
            _evo.evo_on_actual_heal(self, side, u, healed)
            _bar.bar_on_actual_heal(self, side, healed)
            _mon.mon_on_actual_heal(self, side, healed, healed_unit=None)
        return healed

    def _draw_one(self, side: int) -> None:
        p = self.players[side]
        cov = p.active_covenant_ops()
        if cov and cov.get("ban_self_extra_draw"):
            return
        if p.no_draw_turns > 0 or len(p.hand) >= p.hand_limit():
            return
        self._draw_card(side)

    def _heal_commander_with_hooks(self, side: int, amount: int) -> int:
        p = self.players[side]
        amt = max(0, int(amount))
        if amt <= 0 or self.done:
            return 0
        # HS-16A: Enemy hidden stance can reverse heal into damage!
        if side == self.active and self._trigger_hidden_stances(1 - side, "enemy_heal", amount=amt):
            return 0
        gained = p.heal_hp(amt)
        cov_h = p.active_covenant_ops()
        if cov_h and not self.done:
            if p.last_overheal > 0 and cov_h.get("cov_overheal_to_opp_leader"):
                self._damage_commander(1 - side, p.last_overheal, source_side=side)
            if gained > 0 and cov_h.get("cov_leader_heal_dmg_opp_100") and not self.done:
                self._damage_commander(1 - side, gained, source_side=side)
        # V4.2 overheal_to_shield passive: heals trigger shield + ping!
        for au in list(p.board_units()):
            if not au.is_silenced() and (au.overheal_shield_v1 > 0 or au.overheal_ping_v2 > 0) and not self.done:
                weak_a = min(p.board_units(), key=lambda x: x.deff, default=None)
                if weak_a is not None and au.overheal_shield_v1 > 0:
                    weak_a.apply_perm_buff(0, au.overheal_shield_v1)
                if au.overheal_ping_v2 > 0:
                    tgt_e = self._best_enemy_unit(side)
                    if tgt_e is not None:
                        self._damage_unit(1 - side, tgt_e, au.overheal_ping_v2, source_side=side)
                    else:
                        self._damage_commander(1 - side, au.overheal_ping_v2, source_side=side)
        return gained

    def _trigger_hidden_stances(self, defender_side: int, event: str, **ctx: Any) -> bool:
        """
        V4.2 Hidden Dual-Stance Trigger Dispatcher (HS-01..HS-20).
        Fires automatically on opponent's turn with ZERO time pauses, reveals & resets stance to 0.
        Returns True if the triggering action was cancelled/intercepted!
        """
        if self.done or self._in_hs_trigger or defender_side not in (0, 1):
            return False
        if self.active == defender_side:
            return False  # Only fires during OPPONENT'S turn!
        self._in_hs_trigger = True
        cancelled = False
        try:
            dp = self.players[defender_side]
            ap = self.players[1 - defender_side]
            # V5.0 Centralized per-opponent-turn tracking for Alpha..Arcane 100 unique A/B stances
            if event == "attack_unit":
                dp.hs_opp_attacked_unit_turn = True
                dp.hs_opp_any_attack_turn = True
                dp.hs_opp_attacks_turn += 1
                if dp.hs_opp_first_init == 0:
                    dp.hs_opp_first_init = 1
                _att_tr = ctx.get("attacker")
                if _att_tr is not None:
                    _att_tr.hs_did_attack_turn = True
                    if int(_att_tr.tier) >= 4:
                        dp.hs_opp_heavy_tier_atk_turn = True
                    if self._hs_unit_has_active_skill(_att_tr):
                        dp.hs_opp_skill_attacker_turn = True
                _atk_v = int(ctx.get("atk", 0))
                if _atk_v >= 10:
                    dp.hs_opp_heavy_atk10_turn = True
                for _du_chk in dp.board_units():
                    if _du_chk.has_hidden_stance and _du_chk.hidden_stance_id == 141 and _atk_v > self._effective_atk(defender_side, _du_chk):
                        _du_chk.hs_opp_stronger_atk_seen = True
                _du_tr = ctx.get("defender")
                if _du_tr is not None:
                    _du_tr.hs_attacked_this_opp_turn = True
                    _du_tr.hs_targeted_this_opp_turn = True
                    dp.hs_attacked_allies_set.add(id(_du_tr))
                    if self._hs_unit_has_active_skill(_du_tr):
                        dp.hs_opp_attacked_skill_ally_turn = True
                    _du_tr.hs_combat_hits_opp_turn += 1
                    if _du_tr.hs_combat_hits_opp_turn >= 2:
                        dp.hs_opp_focus_fired_turn = True
                    if not _du_tr.is_barrier and not _du_tr.taunt:
                        dp.hs_opp_attacked_unprotected_turn = True
                    _all_allies = [a for a in dp.board_units() if a.deff > 0]
                    if _all_allies:
                        _max_a = max(self._effective_atk(defender_side, a) for a in _all_allies)
                        if self._effective_atk(defender_side, _du_tr) >= _max_a:
                            dp.hs_opp_attacked_top_atk_turn = True
            elif event == "attack_face":
                dp.hs_opp_attacked_face_turn = True
                dp.hs_opp_any_attack_turn = True
                dp.hs_opp_attacks_turn += 1
                if dp.hs_opp_first_init == 0:
                    dp.hs_opp_first_init = 1
                _att_tr = ctx.get("attacker")
                if _att_tr is not None:
                    _att_tr.hs_did_attack_turn = True
                    if int(_att_tr.tier) >= 4:
                        dp.hs_opp_heavy_tier_atk_turn = True
                    if self._hs_unit_has_active_skill(_att_tr):
                        dp.hs_opp_skill_attacker_turn = True
                _atk_v = int(ctx.get("dmg", 0))
                if _atk_v >= 10:
                    dp.hs_opp_heavy_atk10_turn = True
                for _du_chk in dp.board_units():
                    if _du_chk.has_hidden_stance and _du_chk.hidden_stance_id == 141 and _atk_v > self._effective_atk(defender_side, _du_chk):
                        _du_chk.hs_opp_stronger_atk_seen = True
            elif event == "summon_unit":
                dp.hs_opp_played_card_turn = True
                dp.hs_opp_summoned_turn = True
                dp.hs_opp_cards_played_turn += 1
                _su_tr = ctx.get("unit")
                if _su_tr is not None and int(_su_tr.mana) >= 4:
                    dp.hs_opp_played_4plus_ms_turn = True
                if _su_tr is not None and self._hs_unit_has_active_skill(_su_tr):
                    dp.hs_opp_summoned_skill_turn = True
            elif event == "spell_cast":
                dp.hs_opp_played_card_turn = True
                dp.hs_opp_cards_played_turn += 1
                if dp.hs_opp_first_init == 0:
                    dp.hs_opp_first_init = 2
                _sc_tr = ctx.get("spell_card")
                _sk_tr = str(ctx.get("spell_kind", "") or "")
                if _sc_tr is not None and int(_sc_tr.mana) >= 4:
                    dp.hs_opp_played_4plus_ms_turn = True
                    dp.hs_opp_heavy_spell_turn = True
                if _sc_tr is not None and int(_sc_tr.mana) >= 3:
                    dp.hs_opp_3plus_ss_turn = True
                if self._hs_spell_is_damage(_sk_tr):
                    dp.hs_opp_dmg_spell_turn = True
                else:
                    dp.hs_opp_non_dmg_spell_turn = True
                if self._hs_spell_is_aoe_or_face(_sk_tr):
                    dp.hs_opp_aoe_or_face_spell_turn = True
                if not dp.hs_opp_any_attack_turn:
                    dp.hs_opp_pre_atk_spell_turn = True
                _tu_tr = ctx.get("target_unit")
                if _tu_tr is not None:
                    _tu_tr.hs_targeted_this_opp_turn = True
                    if not self._hs_spell_is_aoe_or_face(_sk_tr):
                        dp.hs_opp_single_ally_spell_turn = True
            elif event == "special_card":
                dp.hs_opp_played_card_turn = True
                dp.hs_opp_cards_played_turn += 1
            elif event == "active_skill":
                dp.hs_opp_used_skill_turn = True
                dp.hs_opp_skills_turn += 1
                if dp.hs_opp_first_init == 0:
                    dp.hs_opp_first_init = 2
                if int(ctx.get("cost", 0)) >= 3:
                    dp.hs_opp_3plus_ss_turn = True
                _tu_tr = ctx.get("target_unit")
                if _tu_tr is not None:
                    _tu_tr.hs_targeted_this_opp_turn = True
            elif event == "ally_cc":
                dp.hs_opp_cc_ally_turn = True
            elif event == "aether_sac":
                dp.hs_opp_sac_or_discard_turn = True
            elif event == "extra_draw":
                dp.hs_opp_extra_draw_turn = True
            elif event == "ally_aoe_dmg":
                dp.hs_opp_aoe_dmg_turn = True
            elif event == "ally_died":
                dp.hs_any_death_opp_turn = True
                dp.hs_ally_deaths_opp_turn += 1
                _dead_1124 = ctx.get("dead_unit")
                if _dead_1124 is not None and 0 <= _dead_1124.slot < BOARD_SLOTS:
                    for _b_sl in (_dead_1124.slot - 1, _dead_1124.slot + 1):
                        if 0 <= _b_sl < BOARD_SLOTS and dp.board[_b_sl] is not None and dp.board[_b_sl].is_barrier and dp.board[_b_sl].deff > 0 and not dp.board[_b_sl].is_silenced():
                            _b1124 = dp.board[_b_sl]
                            for _pa1124 in _b1124.passives:
                                if _pa1124.get("kind") == "barrier_hive_adj_death_buff":
                                    _bv = max(1, int(_pa1124.get("v1", 2)))
                                    for _nb_sl in (_b1124.slot - 1, _b1124.slot + 1):
                                        if 0 <= _nb_sl < BOARD_SLOTS and dp.board[_nb_sl] is not None and dp.board[_nb_sl] is not _dead_1124 and dp.board[_nb_sl].deff > 0:
                                            _al_n = dp.board[_nb_sl]
                                            _al_n.apply_perm_buff(0 if _al_n.is_barrier else _bv, _bv)
                if ctx.get("dead_unit") is dp.hs_weakest_ally_start_ref:
                    dp.hs_weakest_ally_died_turn = True
            elif event == "enemy_heal":
                dp.hs_opp_healed_turn = True
            elif event == "enemy_died":
                dp.hs_opp_enemy_died_turn = True
                dp.hs_any_death_opp_turn = True
            elif event == "ally_dmg_taken":
                dp.hs_ally_dmg_taken_opp_turn = True
                _du_bm = ctx.get("unit")
                if _du_bm is not None and (_du_bm.deff <= 0 or (_du_bm.deff * 2 < _du_bm.max_def)):
                    dp.hs_opp_broke_50pct_turn = True
            if event == "self_died_hs":
                du_self = ctx.get("dead_unit")
                candidates = [du_self] if du_self is not None else []
            else:
                candidates = list(dp.board_units())
            for u in candidates:
                if self.done or (event != "self_died_hs" and u.deff <= 0) or u.is_silenced() or u.hidden_stance_mode not in (1, 2):
                    continue
                sid = u.hidden_stance_id
                mode = u.hidden_stance_mode  # 1=A, 2=B
                v1 = max(1, u.hidden_stance_v1)
                v2 = max(0, u.hidden_stance_v2)
                fired = False

                # HS-01: A=face hit or face dmg -> burn enemy hand + dmg | B=ally struck -> draw discounted card
                if sid == 1:
                    if mode == 1 and event in ("attack_face", "face_dmg_taken"):
                        fired = True
                        if ap.hand:
                            ap.graveyard.append(ap.hand.pop(self.rng.randrange(len(ap.hand))).card_id)
                            dp.telemetry.disruptions_applied += 1
                        if v1 > 0:
                            self._damage_commander(1 - defender_side, v1 + 4, source_side=defender_side)
                    elif mode == 2 and event == "attack_unit":
                        fired = True
                        if len(dp.hand) < dp.hand_limit() and dp.no_draw_turns <= 0:
                            self._draw_card(defender_side, check_deckout=False)
                            if dp.hand and v2 > 0:
                                dp.hand[-1].cost_mod = max(-3, dp.hand[-1].cost_mod - v2)

                # HS-02: A=cancel first Spell (-v1 HP) | B=absorb & cancel first Active Skill (-v2 DEF)
                elif sid == 2:
                    if mode == 1 and event == "spell_cast" and dp.hp > v1:
                        fired = True
                        cancelled = True
                        self._damage_commander(defender_side, v1, source_side=-1)
                        dp.telemetry.disruptions_applied += 1
                    elif mode == 2 and event == "active_skill":
                        fired = True
                        cancelled = True
                        self._damage_unit(defender_side, u, max(4, v2), source_side=1 - defender_side)
                        dp.telemetry.disruptions_applied += 1

                # HS-03: A=enemy spell -> blast face | B=enemy attack -> freeze attacker + gain DEF
                elif sid == 3:
                    if mode == 1 and event == "spell_cast":
                        fired = True
                        self._damage_commander(1 - defender_side, v1, source_side=defender_side)
                    elif mode == 2 and event == "attack_unit":
                        att = ctx.get("attacker")
                        if att is not None and att.deff > 0:
                            fired = True
                            self._apply_status(1 - defender_side, att, "freeze", 1, source_side=defender_side)
                            u.apply_perm_buff(0, max(2, v2))

                # HS-04: A=summon in opposing/adjacent lane -> dmg+root | B=open-lane face hit -> summon emergency barrier
                elif sid == 4:
                    if mode == 1 and event == "summon_unit":
                        su = ctx.get("unit")
                        if su is not None and abs(su.slot - u.slot) <= 1:
                            fired = True
                            self._damage_unit(1 - defender_side, su, v1, source_side=defender_side)
                            if su.deff > 0:
                                self._apply_status(1 - defender_side, su, "root", 1, source_side=defender_side)
                    elif mode == 2 and event == "attack_face":
                        empties = dp.empty_slots()
                        if empties and dp.board_count() < dp.board_limit():
                            fired = True
                            tok = self._spawn_token(defender_side, 0, max(8, v2), name="Emergency Barrier", haste=False, slot=empties[0])
                            if tok is not None:
                                tok.is_barrier = True
                                tok.atk_locked = True
                                tok.atk = 0

                # HS-05: A=enemy sacrifice -> lock 1 mana + face dmg | B=enemy aether draw -> strip DEF + gain aether
                elif sid == 5:
                    if mode == 1 and event == "aether_sac":
                        fired = True
                        ap.locked_mana_next = min(3, ap.locked_mana_next + 1)
                        self._damage_commander(1 - defender_side, v1, source_side=defender_side)
                        dp.telemetry.disruptions_applied += 1
                    elif mode == 2 and event == "aether_draw":
                        fired = True
                        be = self._best_enemy_unit(defender_side)
                        if be is not None:
                            self._damage_unit(1 - defender_side, be, max(4, v2), source_side=defender_side)
                        if dp.max_mana < dp.mana_cap():
                            dp.max_mana += 1

                # HS-06: A=ally died -> buff strongest ally | B=no ally died at EOT -> heal Commander
                elif sid == 6:
                    if mode == 1 and event == "ally_died":
                        fired = True
                        allies = dp.board_units()
                        if allies:
                            sa = max(allies, key=lambda x: x.atk + x.deff)
                            sa.apply_perm_buff(v1, v1 + 2)
                    elif mode == 2 and event == "opp_end_turn" and not dp.hs_ally_died_opp_turn:
                        fired = True
                        dp.heal_hp(max(8, v2))

                # HS-07: A=this unit attacked -> relocate & dodge + ATK | B=this unit targeted by spell/skill -> negate & blast
                elif sid == 7:
                    if mode == 1 and event == "attack_unit" and ctx.get("defender") is u:
                        empties = dp.empty_slots()
                        if empties and u.rooted <= 0:
                            fired = True
                            cancelled = True
                            dp.board[u.slot] = None
                            ns = empties[0]
                            u.slot = ns
                            dp.board[ns] = u
                            u.apply_perm_buff(v1, 0)
                            dp.telemetry.mf_lane_moves += 1
                    elif mode == 2 and event in ("spell_cast", "active_skill") and ctx.get("target_unit") is u:
                        fired = True
                        cancelled = True
                        be = self._best_enemy_unit(defender_side)
                        if be is not None:
                            self._damage_unit(1 - defender_side, be, max(6, v2), source_side=defender_side)
                        else:
                            self._damage_commander(1 - defender_side, max(6, v2), source_side=defender_side)

                # HS-08: A=enemy active skill -> silence & dmg caster | B=enemy summons 2+ units -> AoE all enemies
                elif sid == 8:
                    if mode == 1 and event == "active_skill":
                        cst = ctx.get("caster")
                        if cst is not None and cst.deff > 0:
                            fired = True
                            self._apply_status(1 - defender_side, cst, "silence", 1, source_side=defender_side)
                            self._damage_unit(1 - defender_side, cst, v1, source_side=defender_side)
                    elif mode == 2 and event == "summon_unit" and ap.summons_turn >= 2:
                        fired = True
                        for eu in list(ap.board_units()):
                            if not eu.is_spy and not self.done:
                                self._damage_unit(1 - defender_side, eu, max(3, v2), source_side=defender_side)

                # HS-09: A=enemy attacks -> Poison attacker & neighbors | B=enemy summons -> Bleed & heal self
                elif sid == 9:
                    if mode == 1 and event == "attack_unit":
                        att = ctx.get("attacker")
                        if att is not None and att.deff > 0:
                            fired = True
                            for sl in (att.slot - 1, att.slot, att.slot + 1):
                                if 0 <= sl < BOARD_SLOTS and ap.board[sl] is not None:
                                    self._apply_status(1 - defender_side, ap.board[sl], "poison", v1, source_side=defender_side)
                    elif mode == 2 and event == "summon_unit":
                        su = ctx.get("unit")
                        if su is not None and su.deff > 0:
                            fired = True
                            self._apply_status(1 - defender_side, su, "bleed", max(2, v1 + 1), source_side=defender_side)
                            dp.telemetry.def_healed += u.heal_def(max(4, v2))

                # HS-10: A=ally died -> return copy to hand (-1 cost) & ghost token | B=enemy died -> explode face
                elif sid == 10:
                    if mode == 1 and event == "ally_died":
                        du = ctx.get("dead_unit")
                        if du is not None and du is not u:
                            fired = True
                            if 0 < du.card_id <= self.db.num_cards and len(dp.hand) < dp.hand_limit():
                                dp.add_to_hand(du.card_id, cost_mod=-1, drawn_turn=self.turn)
                                dp.telemetry.grave_returns += 1
                            empties = dp.empty_slots()
                            if empties and dp.board_count() < dp.board_limit():
                                self._spawn_token(defender_side, v1, v1 * 2, name="Vengeful Spirit", slot=empties[0])
                    elif mode == 2 and event == "enemy_died":
                        fired = True
                        self._damage_commander(1 - defender_side, max(6, v2), source_side=defender_side)

                # HS-11: A=enemy spell -> copy spell to hand (-v1) | B=enemy summons 3+ cost -> copy monster + ATK
                elif sid == 11:
                    if mode == 1 and event == "spell_cast":
                        scard = ctx.get("spell_card")
                        if scard is not None and len(dp.hand) < dp.hand_limit():
                            fired = True
                            dp.add_to_hand(scard.id, cost_mod=-max(1, v1), drawn_turn=self.turn)
                            dp.telemetry.clones_made += 1
                    elif mode == 2 and event == "summon_unit":
                        su = ctx.get("unit")
                        if su is not None and su.mana >= 3 and 0 < su.card_id <= self.db.num_cards and len(dp.hand) < dp.hand_limit():
                            fired = True
                            dp.add_to_hand(su.card_id, cost_mod=-1, drawn_turn=self.turn)
                            u.apply_perm_buff(max(1, v2), 0)
                            dp.telemetry.clones_made += 1

                # HS-12: A=this unit attacked -> reflect v1% + weaken | B=other ally/Commander attacked -> intercept at -45%
                elif sid == 12:
                    if mode == 1 and event == "attack_unit" and ctx.get("defender") is u:
                        att = ctx.get("attacker")
                        atk_v = int(ctx.get("atk", 0))
                        if att is not None and att.deff > 0 and atk_v > 0:
                            fired = True
                            self._damage_unit(1 - defender_side, att, max(2, pct_of(atk_v, v1)), source_side=defender_side)
                            if att.deff > 0:
                                self._apply_status(1 - defender_side, att, "weaken", max(2, v2), source_side=defender_side)
                    elif mode == 2 and (event == "attack_face" or (event == "attack_unit" and ctx.get("defender") is not u)):
                        fired = True
                        cancelled = True
                        in_dmg = int(ctx.get("dmg", ctx.get("atk", 0)))
                        self._damage_unit(defender_side, u, max(1, pct_of(in_dmg, 55)), source_side=1 - defender_side)

                # HS-13: A=enemy spent v2+ mana -> lock mana + face dmg | B=enemy left 2+ unspent mana -> +1 Aether + draw
                elif sid == 13:
                    if mode == 1 and event == "opp_end_turn" and ap.mana_spent_this_turn >= max(3, v2):
                        fired = True
                        ap.locked_mana_next = min(3, ap.locked_mana_next + 1)
                        self._damage_commander(1 - defender_side, v1, source_side=defender_side)
                        dp.telemetry.disruptions_applied += 1
                    elif mode == 2 and event == "opp_end_turn" and int(ctx.get("unspent_mana", 0)) >= 2:
                        fired = True
                        if dp.max_mana < dp.mana_cap():
                            dp.max_mana += 1
                        if len(dp.hand) < dp.hand_limit() and dp.no_draw_turns <= 0:
                            self._draw_card(defender_side, check_deckout=False)

                # HS-14: A=enemy reaches 3+ units -> summon 2 tokens | B=enemy summons high ATK -> halve ATK
                elif sid == 14:
                    if mode == 1 and event == "summon_unit" and ap.board_count() >= 3:
                        fired = True
                        for _ in range(2):
                            emp = dp.empty_slots()
                            if emp and dp.board_count() < dp.board_limit():
                                self._spawn_token(defender_side, v1, v1 * 2, name="Swarm Ambush", slot=emp[0])
                    elif mode == 2 and event == "summon_unit":
                        su = ctx.get("unit")
                        if su is not None and not su.is_barrier and self._effective_atk(1 - defender_side, su) >= max(8, v2):
                            fired = True
                            self._apply_status(1 - defender_side, su, "weaken", max(3, su.atk // 2), source_side=defender_side)

                # HS-15: A=enemy plays env/leader/covenant -> mute 2t + face dmg | B=none played at EOT -> team buff
                elif sid == 15:
                    if mode == 1 and event == "special_card":
                        fired = True
                        st_t = ctx.get("special_type", "")
                        if st_t == "leader":
                            ap.leader_muted_turns = max(ap.leader_muted_turns, 2)
                        elif st_t == "covenant":
                            ap.covenant_muted_turns = max(ap.covenant_muted_turns, 2)
                        elif st_t == "environment":
                            cancelled = True
                        self._damage_commander(1 - defender_side, v1, source_side=defender_side)
                        dp.telemetry.disruptions_applied += 1
                    elif mode == 2 and event == "opp_end_turn" and not ap.hs_special_played_turn:
                        fired = True
                        for au in dp.board_units():
                            au.apply_perm_buff(max(1, v2), max(2, v2 + 1))

                # HS-16: A=enemy heals or casts heal/def spell -> reverse into damage | B=enemy buffs -> steal buff to strongest ally
                elif sid == 16:
                    if mode == 1 and (event == "enemy_heal" or (event == "spell_cast" and ctx.get("spell_kind") == "heal_leader")):
                        fired = True
                        cancelled = True
                        amt_h = min(v1, max(6, int(ctx.get("amount", v1))))
                        self._damage_commander(1 - defender_side, amt_h, source_side=defender_side)
                    elif mode == 2 and event == "spell_cast" and ctx.get("spell_kind") in ("buff_ally", "aoe_ally"):
                        fired = True
                        allies = dp.board_units()
                        if allies:
                            sa = max(allies, key=lambda x: x.atk + x.deff)
                            sa.apply_perm_buff(max(2, v2), max(2, v2))

                # HS-17: A=enemy summons in Center -> dmg+freeze | B=enemy summons in Flank -> strip DEF
                elif sid == 17:
                    if mode == 1 and event == "summon_unit":
                        su = ctx.get("unit")
                        if su is not None and su.slot in CENTER_SLOTS:
                            fired = True
                            self._damage_unit(1 - defender_side, su, v1, source_side=defender_side)
                            if su.deff > 0:
                                self._apply_status(1 - defender_side, su, "freeze", 1, source_side=defender_side)
                    elif mode == 2 and event == "summon_unit":
                        su = ctx.get("unit")
                        if su is not None and su.slot in FLANK_SLOTS:
                            fired = True
                            self._damage_unit(1 - defender_side, su, max(4, v2), source_side=defender_side)

                # HS-18: A=enemy ends turn w/ 5+ hand -> burn highest card + face dmg | B=<=2 hand -> deny draw + draw 1
                elif sid == 18:
                    if mode == 1 and event == "opp_end_turn" and len(ap.hand) >= 5:
                        fired = True
                        hi_i = max(range(len(ap.hand)), key=lambda idx_h: self.db.get(ap.hand[idx_h].card_id).mana)
                        ap.graveyard.append(ap.hand.pop(hi_i).card_id)
                        self._damage_commander(1 - defender_side, v1, source_side=defender_side)
                        dp.telemetry.disruptions_applied += 1
                    elif mode == 2 and event == "opp_end_turn" and len(ap.hand) <= 2:
                        fired = True
                        ap.no_draw_turns = max(ap.no_draw_turns, 1)
                        if len(dp.hand) < dp.hand_limit() and dp.no_draw_turns <= 0:
                            self._draw_card(defender_side, check_deckout=False)
                        dp.telemetry.disruptions_applied += 1

                # HS-19: A=Commander takes 8+ dmg on enemy turn -> blast face | B=ally takes non-lethal dmg -> chain lightning
                elif sid == 19:
                    if mode == 1 and event == "face_dmg_taken" and dp.hs_face_dmg_taken_turn >= 8:
                        fired = True
                        self._damage_commander(1 - defender_side, v1, source_side=defender_side)
                        be = self._best_enemy_unit(defender_side)
                        if be is not None:
                            self._apply_status(1 - defender_side, be, "burn", 3, source_side=defender_side)
                    elif mode == 2 and event == "ally_nonlethal_dmg":
                        fired = True
                        enemies = [eu for eu in ap.board_units() if not eu.is_spy]
                        for eu in enemies[:3]:
                            if not self.done:
                                self._damage_unit(1 - defender_side, eu, max(3, v2), source_side=defender_side)

                # HS-20: A=this unit dies on enemy turn -> AoE + lock opposing lane | B=survived enemy turn -> face dmg + grow
                elif sid == 20:
                    if mode == 1 and event == "self_died_hs" and ctx.get("dead_unit") is u:
                        fired = True
                        for eu in list(ap.board_units()):
                            if not eu.is_spy and not self.done:
                                self._damage_unit(1 - defender_side, eu, v1, source_side=defender_side)
                        if 0 <= u.slot < BOARD_SLOTS:
                            ap.lane_locked_turns[u.slot] = max(ap.lane_locked_turns[u.slot], 1)
                    elif mode == 2 and event == "opp_end_turn":
                        fired = True
                        self._damage_commander(1 - defender_side, max(6, v2), source_side=defender_side)
                        u.apply_perm_buff(max(2, v1 // 3), max(2, v1 // 3))

                # === V5.0 ALPHA (HEALING) 10 UNIQUE A/B STANCES (sid 101..110) ===
                # HS-101 (#806 T1): A=attacked -> heal leader +14 & attacker -2 perm ATK | B=end turn unattacked -> weakest other ally +8 DEF & leader +10 HP
                elif sid == 101:
                    if mode == 1 and event == "attack_unit" and ctx.get("defender") is u:
                        u.hidden_stance_mode = 0
                        fired = True
                        dp.heal_hp(14)
                        att = ctx.get("attacker")
                        if att is not None and att.deff > 0 and not att.is_barrier:
                            att.atk = max(1, att.atk - 2)
                    elif mode == 2 and event == "opp_end_turn" and not u.hs_attacked_this_opp_turn:
                        u.hidden_stance_mode = 0
                        fired = True
                        others = [au for au in dp.board_units() if au is not u and au.deff > 0]
                        if others:
                            w_al = min(others, key=lambda x: (x.deff, x.slot))
                            dp.telemetry.def_healed += w_al.heal_def(8)
                        dp.heal_hp(10)

                # HS-102 (#1371 T2): A=attacked -> -50% hit dmg & self +8 DEF | B=enemy attacks other/face while self unattacked -> leader +22 HP & Blind attacker 1r
                elif sid == 102:
                    if mode == 1 and event == "attack_unit" and ctx.get("defender") is u:
                        u.hidden_stance_mode = 0
                        fired = True
                        cancelled = True
                        raw_atk = max(0, int(ctx.get("atk", 0)))
                        halved = max(0, raw_atk - pct_of(raw_atk, 50))
                        if halved > 0:
                            self._damage_unit(defender_side, u, halved, source_side=1 - defender_side)
                        if u.deff > 0:
                            dp.telemetry.def_healed += u.heal_def(8)
                    elif mode == 2 and event in ("attack_unit", "attack_face") and not u.hs_attacked_this_opp_turn:
                        if event == "attack_face" or ctx.get("defender") is not u:
                            u.hidden_stance_mode = 0
                            fired = True
                            dp.heal_hp(22)
                            att = ctx.get("attacker")
                            if att is not None and att.deff > 0:
                                self._apply_status(1 - defender_side, att, "blind", 2, source_side=defender_side)

                # HS-103 (#689 T3): A=dies on enemy turn -> all allies +10 DEF & cleanse | B=survives enemy turn -> self +4 perm ATK & +10 DEF
                elif sid == 103:
                    if mode == 1 and event == "self_died_hs" and ctx.get("dead_unit") is u:
                        u.hidden_stance_mode = 0
                        fired = True
                        for au in dp.board_units():
                            if au is not u and au.deff > 0:
                                au.cleanse()
                                dp.telemetry.def_healed += au.heal_def(10)
                    elif mode == 2 and event == "opp_end_turn" and u.deff > 0:
                        u.hidden_stance_mode = 0
                        fired = True
                        u.apply_perm_buff(4, 0)
                        dp.telemetry.def_healed += u.heal_def(10)

                # HS-104 (#610 T4): A=opp 1st spell -> cleanse all allies & leader +28 HP | B=opp attacks with 0 spells cast -> attacker -4 perm ATK & target +12 DEF/HP
                elif sid == 104:
                    if mode == 1 and event == "spell_cast":
                        u.hidden_stance_mode = 0
                        fired = True
                        for au in dp.board_units():
                            au.cleanse()
                        dp.heal_hp(28)
                    elif mode == 2 and event in ("attack_unit", "attack_face") and ap.spells_played_turn == 0:
                        u.hidden_stance_mode = 0
                        fired = True
                        att = ctx.get("attacker")
                        if att is not None and att.deff > 0 and not att.is_barrier:
                            att.atk = max(1, att.atk - 4)
                        if event == "attack_unit":
                            du_t = ctx.get("defender")
                            if du_t is not None and du_t.deff > 0:
                                dp.telemetry.def_healed += du_t.heal_def(12)
                        else:
                            dp.heal_hp(12)

                # HS-105 (#1234 T5): A=attacked/targeted -> heal leader for actual DEF lost (cap 35, 0 if non-dmg curse) | B=end turn untouched -> 100% DEF & Double Strike next turn
                elif sid == 105:
                    if mode == 1 and event == "attack_unit" and ctx.get("defender") is u:
                        u.hidden_stance_mode = 0
                        fired = True
                        cancelled = True
                        before_d = max(0, u.deff)
                        raw_atk = max(0, int(ctx.get("atk", 0)))
                        if raw_atk > 0:
                            self._damage_unit(defender_side, u, raw_atk, source_side=1 - defender_side)
                        lost_d = max(0, before_d - max(0, u.deff))
                        if lost_d > 0:
                            dp.heal_hp(min(35, lost_d))
                    elif mode == 1 and event == "ally_nonlethal_dmg" and ctx.get("unit") is u:
                        u.hidden_stance_mode = 0
                        fired = True
                        lost_d = max(0, int(ctx.get("dmg", 0)))
                        if lost_d > 0:
                            dp.heal_hp(min(35, lost_d))
                    elif mode == 1 and event == "self_died_hs" and ctx.get("dead_unit") is u:
                        u.hidden_stance_mode = 0
                        fired = True
                        dp.heal_hp(min(35, max(0, u.max_def)))
                    elif mode == 1 and event == "opp_end_turn" and u.hs_targeted_this_opp_turn:
                        u.hidden_stance_mode = 0
                        fired = True
                    elif mode == 2 and event == "opp_end_turn" and not u.hs_targeted_this_opp_turn and u.deff > 0:
                        u.hidden_stance_mode = 0
                        fired = True
                        dp.telemetry.def_healed += u.heal_def(max(0, u.max_def - u.deff))
                        u.double_strike_temp = True

                # HS-106 (#1069 T6): A=opp attacks face -> leader +40 HP & 18 dmg to attacker | B=end turn opp attacked units & 0 face -> all allies heal 50% missing DEF & self spell immune 1r
                elif sid == 106:
                    if mode == 1 and event == "attack_face":
                        u.hidden_stance_mode = 0
                        fired = True
                        dp.heal_hp(40)
                        att = ctx.get("attacker")
                        if att is not None and att.deff > 0:
                            self._damage_unit(1 - defender_side, att, 18, source_side=defender_side)
                    elif mode == 2 and event == "opp_end_turn" and dp.hs_opp_attacked_unit_turn and not dp.hs_opp_attacked_face_turn:
                        u.hidden_stance_mode = 0
                        fired = True
                        for au in dp.board_units():
                            if au.deff > 0 and au.max_def > au.deff:
                                dp.telemetry.def_healed += au.heal_def(pct_of(au.max_def - au.deff, 50))
                        u.spell_immune_temp_turns = max(u.spell_immune_temp_turns, 1)

                # HS-107 (#969 T7): A=opp spell or active skill -> freeze strongest enemy (tier/atk/slot) 1r & leader +45 HP & cleanse all | B=end turn 0 spells & 0 skills -> 100% DEF + Survival Shield 1x all allies
                elif sid == 107:
                    if mode == 1 and event in ("spell_cast", "active_skill"):
                        u.hidden_stance_mode = 0
                        fired = True
                        e_cands = [eu for eu in ap.board_units() if not eu.is_spy and eu.deff > 0 and not eu.status_immune]
                        if e_cands:
                            top_e = max(e_cands, key=lambda x: (x.tier, x.atk, -x.slot))
                            self._apply_status(1 - defender_side, top_e, "freeze", 1, source_side=defender_side)
                        dp.heal_hp(45)
                        for au in dp.board_units():
                            au.cleanse()
                    elif mode == 2 and event == "opp_end_turn" and ap.spells_played_turn == 0 and not dp.hs_opp_used_skill_turn:
                        u.hidden_stance_mode = 0
                        fired = True
                        for au in dp.board_units():
                            if au.deff > 0:
                                dp.telemetry.def_healed += au.heal_def(max(0, au.max_def - au.deff))
                                au.immortality_shield = True

                # HS-108 (#525 T3 Bar): A=opp attacks other ally while barrier unhit -> absorb 50% to barrier (no overflow) & heal ally +10 DEF | B=opp summons in i-1..i+1 -> 8 dmg & leader +18 HP
                elif sid == 108:
                    if mode == 1 and event == "attack_unit" and ctx.get("defender") is not u and not u.hs_attacked_this_opp_turn:
                        u.hidden_stance_mode = 0
                        fired = True
                        cancelled = True
                        du_t = ctx.get("defender")
                        raw_atk = max(0, int(ctx.get("atk", 0)))
                        absorbed = pct_of(raw_atk, 50)
                        rem_dmg = max(0, raw_atk - absorbed)
                        if absorbed > 0 and u.deff > 0:
                            self._damage_unit(defender_side, u, absorbed, source_side=1 - defender_side)
                        if du_t is not None and du_t.deff > 0:
                            if rem_dmg > 0:
                                self._damage_unit(defender_side, du_t, rem_dmg, source_side=1 - defender_side)
                            if du_t.deff > 0:
                                dp.telemetry.def_healed += du_t.heal_def(10)
                    elif mode == 2 and event == "summon_unit":
                        su = ctx.get("unit")
                        if su is not None and su.deff > 0 and abs(su.slot - u.slot) <= 1:
                            u.hidden_stance_mode = 0
                            fired = True
                            self._damage_unit(1 - defender_side, su, 8, source_side=defender_side)
                            dp.heal_hp(18)

                # HS-109 (#1454 T5 Bar): A=opp attacks adjacent neighbor -> heal neighbor +18 DEF & Blind attacker 1r | B=opp active skill -> leader +30 HP & self +20 DEF
                elif sid == 109:
                    if mode == 1 and event == "attack_unit":
                        du_t = ctx.get("defender")
                        if du_t is not None and du_t is not u and abs(du_t.slot - u.slot) == 1:
                            u.hidden_stance_mode = 0
                            fired = True
                            dp.telemetry.def_healed += du_t.heal_def(18)
                            att = ctx.get("attacker")
                            if att is not None and att.deff > 0:
                                self._apply_status(1 - defender_side, att, "blind", 2, source_side=defender_side)
                    elif mode == 2 and event == "active_skill":
                        u.hidden_stance_mode = 0
                        fired = True
                        dp.heal_hp(30)
                        dp.telemetry.def_healed += u.heal_def(20)

                # HS-110 (#1370 T7 Bar): A=combat attack on self -> leader +55 HP & bounce attacker to hand (cancel attack; freeze 1r if hand full) | B=end turn 0 combat hits on self -> clear Anti-Heal, leader +40 HP, all allies +25 DEF
                elif sid == 110:
                    if mode == 1 and event == "attack_unit" and ctx.get("defender") is u:
                        u.hidden_stance_mode = 0
                        fired = True
                        cancelled = True
                        dp.heal_hp(55)
                        att = ctx.get("attacker")
                    if mode == 1 and event == "summon_unit":
                        su = ctx.get("unit")
                        if su is not None and int(su.mana) >= 4:
                            u.hidden_stance_mode = 0
                            fired = True
                            if not su.is_token and su.card_id > 0 and len(ap.hand) < 10:
                                if 0 <= su.slot < BOARD_SLOTS and ap.board[su.slot] is su:
                                    ap.board[su.slot] = None
                                ap.hand.append(HandCard(card_id=su.card_id, cost_mod=1))
                            else:
                                self._apply_status(1 - defender_side, su, "freeze", 2, source_side=defender_side)
                            dp.telemetry.disruptions_applied += 1
                    elif mode == 1 and event == "spell_cast":
                        sc = ctx.get("spell_card")
                        if sc is not None and int(sc.mana) >= 4:
                            u.hidden_stance_mode = 0
                            fired = True
                            ap.locked_mana_next = min(3, ap.locked_mana_next + 2)
                            dp.telemetry.disruptions_applied += 1
                    elif mode == 2 and event == "opp_end_turn" and not dp.hs_opp_played_4plus_ms_turn:
                        u.hidden_stance_mode = 0
                        fired = True
                        ap.no_draw_turns = max(ap.no_draw_turns, 1)
                        dp.telemetry.disruptions_applied += 2

                # HS-114 (#812 T4): A=opp 2nd hand summon in turn -> Silence 2 & Root 2 on 2nd summon & lock 1 mana | B=opp_end_turn <=1 summon -> lock 1st empty opp slot (dur=2) & strongest enemy -4 perm ATK
                elif sid == 114:
                    if mode == 1 and event == "summon_unit" and ap.summons_turn >= 2:
                        su = ctx.get("unit")
                        if su is not None and su.deff > 0:
                            u.hidden_stance_mode = 0
                            fired = True
                            self._apply_status(1 - defender_side, su, "silence", 2, source_side=defender_side)
                            self._apply_status(1 - defender_side, su, "root", 2, source_side=defender_side)
                            ap.locked_mana_next = min(3, ap.locked_mana_next + 1)
                            dp.telemetry.disruptions_applied += 2
                    elif mode == 2 and event == "opp_end_turn" and ap.summons_turn <= 1:
                        u.hidden_stance_mode = 0
                        fired = True
                        empties = ap.empty_slots()
                        if empties:
                            ap.lane_locked_turns[empties[0]] = max(ap.lane_locked_turns[empties[0]], 2)
                        e_cands = [eu for eu in ap.board_units() if not eu.is_spy and eu.deff > 0 and not eu.is_barrier]
                        if e_cands:
                            top_e = max(e_cands, key=lambda x: (x.tier, x.atk, -x.slot))
                            top_e.atk = max(1, top_e.atk - 4)
                        dp.telemetry.disruptions_applied += 1

                # HS-115 (#765 T5): A=opp_end_turn hand>=4 -> discard 2 random & 12 face dmg | B=opp_end_turn hand<=3 -> deny draw next turn & self +5 perm ATK
                elif sid == 115:
                    if mode == 1 and event == "opp_end_turn" and len(ap.hand) >= 4:
                        u.hidden_stance_mode = 0
                        fired = True
                        for _ in range(min(2, len(ap.hand))):
                            ap.graveyard.append(ap.hand.pop(self.rng.randrange(len(ap.hand))).card_id)
                        self._damage_commander(1 - defender_side, 12, source_side=defender_side)
                        dp.telemetry.disruptions_applied += 2
                    elif mode == 2 and event == "opp_end_turn" and len(ap.hand) <= 3:
                        u.hidden_stance_mode = 0
                        fired = True
                        ap.no_draw_turns = max(ap.no_draw_turns, 1)
                        u.apply_perm_buff(5, 0)
                        dp.telemetry.disruptions_applied += 2

                # HS-116 (#617 T6): A=opp spell or special_card -> opp max_mana -1 (min 1) & lock 1 mana next | B=opp_end_turn 0 spells & 0 specials -> freeze top 2 enemies (dur=2) & strip perm ATK/DEF stat buffs
                elif sid == 116:
                    if mode == 1 and event in ("spell_cast", "special_card"):
                        u.hidden_stance_mode = 0
                        fired = True
                        ap.max_mana = max(1, ap.max_mana - 1)
                        ap.locked_mana_next = min(3, ap.locked_mana_next + 1)
                        dp.telemetry.disruptions_applied += 2
                    elif mode == 2 and event == "opp_end_turn" and ap.spells_played_turn == 0 and not ap.hs_special_played_turn:
                        u.hidden_stance_mode = 0
                        fired = True
                        e_cands = sorted([eu for eu in ap.board_units() if not eu.is_spy and eu.deff > 0], key=lambda x: (x.tier, x.atk, -x.slot), reverse=True)
                        for te in e_cands[:2]:
                            self._apply_status(1 - defender_side, te, "freeze", 2, source_side=defender_side)
                            if te.atk > te.base_atk:
                                te.atk = te.base_atk
                            if te.max_def > te.base_def:
                                te.max_def = te.base_def
                                te.deff = min(te.deff, te.max_def)
                        dp.telemetry.disruptions_applied += 2

                # HS-117 (#1245 T7): A=opp plays 2nd card (cards_played_turn>=2) -> lock 3 mana next, silence all enemies (dur=2), no_sac (dur=2) | B=opp_end_turn cards_played_turn<=1 -> discard 2 random, max_mana -1, return top enemy to deck (tokens vanish)
                elif sid == 117:
                    if mode == 1 and event in ("summon_unit", "spell_cast", "special_card") and ap.cards_played_turn >= 2:
                        u.hidden_stance_mode = 0
                        fired = True
                        ap.locked_mana_next = min(3, ap.locked_mana_next + 3)
                        for eu in ap.board_units():
                            if not eu.is_spy and eu.deff > 0:
                                self._apply_status(1 - defender_side, eu, "silence", 2, source_side=defender_side)
                        ap.no_sac_turns = max(ap.no_sac_turns, 2)
                        dp.telemetry.disruptions_applied += 3
                    elif mode == 2 and event == "opp_end_turn" and ap.cards_played_turn <= 1:
                        u.hidden_stance_mode = 0
                        fired = True
                        for _ in range(min(2, len(ap.hand))):
                            ap.graveyard.append(ap.hand.pop(self.rng.randrange(len(ap.hand))).card_id)
                        ap.max_mana = max(1, ap.max_mana - 1)
                        e_cands = [eu for eu in ap.board_units() if not eu.is_spy and eu.deff > 0 and not eu.spell_immune]
                        if e_cands:
                            top_e = max(e_cands, key=lambda x: (x.tier, x.atk, -x.slot))
                            if 0 <= top_e.slot < BOARD_SLOTS and ap.board[top_e.slot] is top_e:
                                ap.board[top_e.slot] = None
                            if not top_e.is_token and top_e.card_id > 0:
                                ap.deck.append(top_e.card_id)
                        dp.telemetry.disruptions_applied += 3

                # HS-118 (#621 T3 Bar): A=first attack (unit or face) with eff ATK>=10 -> Disarm attacker (dur=2) & lock 1 mana next | B=opp_end_turn 0 heavy ATK>=10 attacks -> skill tax +1 (dur=2) & lock 1st empty opp slot (dur=2)
                elif sid == 118:
                    if mode == 1 and event in ("attack_unit", "attack_face"):
                        hit_v = int(ctx.get("atk", 0)) if event == "attack_unit" else int(ctx.get("dmg", 0))
                        if hit_v >= 10:
                            u.hidden_stance_mode = 0
                            fired = True
                            att = ctx.get("attacker")
                            if att is not None and att.deff > 0:
                                self._apply_status(1 - defender_side, att, "disarm", 2, source_side=defender_side)
                            ap.locked_mana_next = min(3, ap.locked_mana_next + 1)
                            dp.telemetry.disruptions_applied += 1
                    elif mode == 2 and event == "opp_end_turn" and not dp.hs_opp_heavy_atk10_turn:
                        u.hidden_stance_mode = 0
                        fired = True
                        ap.skill_tax_turns = max(ap.skill_tax_turns, 2)
                        ap.skill_tax_amt = max(ap.skill_tax_amt, 1)
                        empties = ap.empty_slots()
                        if empties:
                            ap.lane_locked_turns[empties[0]] = max(ap.lane_locked_turns[empties[0]], 2)
                        dp.telemetry.disruptions_applied += 1

                # HS-119 (#553 T5 Bar): A=opp 1st active_skill -> skill_lock caster (dur=2), 15 face dmg, lock 2 mana next | B=opp_end_turn 0 skills -> spell tax +2 (dur=2) & strip perm ATK/DEF buffs on strongest enemy
                elif sid == 119:
                    if mode == 1 and event == "active_skill":
                        u.hidden_stance_mode = 0
                        fired = True
                        cu = ctx.get("caster")
                        if cu is not None and cu.deff > 0:
                            self._apply_status(1 - defender_side, cu, "skill_lock", 2, source_side=defender_side)
                        self._damage_commander(1 - defender_side, 15, source_side=defender_side)
                        ap.locked_mana_next = min(3, ap.locked_mana_next + 2)
                        dp.telemetry.disruptions_applied += 2
                    elif mode == 2 and event == "opp_end_turn" and not dp.hs_opp_used_skill_turn:
                        u.hidden_stance_mode = 0
                        fired = True
                        ap.spell_tax_turns = max(ap.spell_tax_turns, 2)
                        ap.spell_tax_amt = max(ap.spell_tax_amt, 2)
                        e_cands = [eu for eu in ap.board_units() if not eu.is_spy and eu.deff > 0]
                        if e_cands:
                            top_e = max(e_cands, key=lambda x: (x.tier, x.atk, -x.slot))
                            if top_e.atk > top_e.base_atk:
                                top_e.atk = top_e.base_atk
                            if top_e.max_def > top_e.base_def:
                                top_e.max_def = top_e.base_def
                                top_e.deff = min(top_e.deff, top_e.max_def)
                        dp.telemetry.disruptions_applied += 2

                # HS-120 (#1470 T7 Bar): A=opp 1st combat attack (unit or face) -> bounce attacker (no extra per-card tax so no +4 stack!) & cancel attack (freeze 2 if hand full) + monster tax +2 next turn (dur=2) | B=opp_end_turn 0 combat attacks -> shatter opp covenant (or max_mana -1), lock 2 mana next, deny draw next turn
                elif sid == 120:
                    if mode == 1 and event in ("attack_unit", "attack_face"):
                        u.hidden_stance_mode = 0
                        fired = True
                        cancelled = True
                        att = ctx.get("attacker")
                        if att is not None and att.deff > 0:
                            if att.is_token or att.card_id <= 0:
                                if 0 <= att.slot < BOARD_SLOTS and ap.board[att.slot] is att:
                                    ap.board[att.slot] = None
                            elif len(ap.hand) < 10:
                                if 0 <= att.slot < BOARD_SLOTS and ap.board[att.slot] is att:
                                    ap.board[att.slot] = None
                                ap.hand.append(HandCard(card_id=att.card_id, cost_mod=0))
                            else:
                                self._apply_status(1 - defender_side, att, "freeze", 2, source_side=defender_side)
                        ap.monster_tax_turns = max(ap.monster_tax_turns, 2)
                        ap.monster_tax_amt = max(ap.monster_tax_amt, 2)
                        dp.telemetry.disruptions_applied += 3
                    elif mode == 2 and event == "opp_end_turn" and not dp.hs_opp_any_attack_turn:
                        u.hidden_stance_mode = 0
                        fired = True
                        if ap.covenant_card_id > 0:
                            ap.graveyard.append(ap.covenant_card_id)
                            ap.covenant_card_id = 0
                            ap.covenant_ops = {}
                        else:
                            ap.max_mana = max(1, ap.max_mana - 1)
                        ap.locked_mana_next = min(3, ap.locked_mana_next + 2)
                        ap.no_draw_turns = max(ap.no_draw_turns, 1)
                        dp.telemetry.disruptions_applied += 3

                # === V5.0 PYRO (DIRECT BURN) 10 UNIQUE A/B STANCES (sid 121..130) ===
                # HS-121 (#1201 T1): A=ally_died on opp turn -> Burn (6/turn, 2r) killer/strongest enemy & 6 face dmg | B=opp_end_turn 0 ally deaths -> 4 dmg to opposing/adj enemies (i-1..i+1) & self +2 perm ATK
                elif sid == 121:
                    if mode == 1 and event == "ally_died" and ctx.get("dead_unit") is not u:
                        u.hidden_stance_mode = 0
                        fired = True
                        ku = ctx.get("killer_unit")
                        if ku is None or ku.owner != (1 - defender_side) or ku.deff <= 0:
                            e_cands = [eu for eu in ap.board_units() if not eu.is_spy and eu.deff > 0]
                            ku = max(e_cands, key=lambda x: (x.tier, x.atk, -x.slot)) if e_cands else None
                        if ku is not None:
                            self._apply_status(1 - defender_side, ku, "burn", 2, source_side=defender_side)
                        self._damage_commander(1 - defender_side, 6, source_side=defender_side)
                    elif mode == 2 and event == "opp_end_turn" and not dp.hs_ally_died_opp_turn:
                        u.hidden_stance_mode = 0
                        fired = True
                        for esl in (u.slot - 1, u.slot, u.slot + 1):
                            if 0 <= esl < BOARD_SLOTS and ap.board[esl] is not None and not ap.board[esl].is_spy and ap.board[esl].deff > 0:
                                self._damage_unit(1 - defender_side, ap.board[esl], 4, source_side=defender_side, is_aoe=True)
                        u.apply_perm_buff(2, 0)

                # HS-122 (#876 T2): A=enemy_heal -> Anti-Heal leader (dur=2) & 12 face dmg | B=opp_end_turn 0 opp heal -> weakest enemy (cur DEF, slot) 9 dmg & Burn (6/turn, 2r)
                elif sid == 122:
                    if mode == 1 and event == "enemy_heal":
                        u.hidden_stance_mode = 0
                        fired = True
                        ap.anti_heal_turns = max(ap.anti_heal_turns, 2)
                        self._damage_commander(1 - defender_side, 12, source_side=defender_side)
                    elif mode == 2 and event == "opp_end_turn" and not dp.hs_opp_healed_turn:
                        u.hidden_stance_mode = 0
                        fired = True
                        e_cands = [eu for eu in ap.board_units() if not eu.is_spy and eu.deff > 0]
                        if e_cands:
                            w_e = min(e_cands, key=lambda x: (x.deff, x.slot))
                            self._damage_unit(1 - defender_side, w_e, 9, source_side=defender_side)
                            if w_e.deff > 0:
                                self._apply_status(1 - defender_side, w_e, "burn", 2, source_side=defender_side)

                # HS-123 (#999 T3): A=opp_end_turn >=1 enemy in Center (slots 2,3 / 3&4) -> 10 dmg + Burn 2r to Center enemies | B=opp_end_turn Center empty -> 8 dmg to Flanks (0,1,4,5) + 10 face dmg
                elif sid == 123:
                    if mode == 1 and event == "opp_end_turn":
                        c_ens = [ap.board[sl] for sl in (2, 3) if ap.board[sl] is not None and not ap.board[sl].is_spy and ap.board[sl].deff > 0]
                        if c_ens:
                            u.hidden_stance_mode = 0
                            fired = True
                            for ce in c_ens:
                                self._damage_unit(1 - defender_side, ce, 10, source_side=defender_side, is_aoe=True)
                                if ce.deff > 0:
                                    self._apply_status(1 - defender_side, ce, "burn", 2, source_side=defender_side)
                    elif mode == 2 and event == "opp_end_turn":
                        c_ens = [ap.board[sl] for sl in (2, 3) if ap.board[sl] is not None and not ap.board[sl].is_spy and ap.board[sl].deff > 0]
                        if not c_ens:
                            u.hidden_stance_mode = 0
                            fired = True
                            for sl in (0, 1, 4, 5):
                                fe = ap.board[sl]
                                if fe is not None and not fe.is_spy and fe.deff > 0:
                                    self._damage_unit(1 - defender_side, fe, 8, source_side=defender_side, is_aoe=True)
                            self._damage_commander(1 - defender_side, 10, source_side=defender_side)

                # HS-124 (#1073 T4): A=opp_end_turn >=1 burning enemy -> detonate & consume Burn (12 dmg each + 8 face/unit cap 24) | B=opp_end_turn 0 burning -> Burn all enemies (6/turn, 2r) & self +4 perm ATK
                elif sid == 124:
                    if mode == 1 and event == "opp_end_turn":
                        b_ens = [eu for eu in ap.board_units() if not eu.is_spy and eu.deff > 0 and eu.burn_turns > 0]
                        if b_ens:
                            u.hidden_stance_mode = 0
                            fired = True
                            b_cnt = len(b_ens)
                            for be in b_ens:
                                be.burn_turns = 0
                                be.burn = 0
                                self._damage_unit(1 - defender_side, be, 12, source_side=defender_side, is_aoe=True)
                            self._damage_commander(1 - defender_side, min(24, b_cnt * 8), source_side=defender_side)
                    elif mode == 2 and event == "opp_end_turn":
                        b_ens = [eu for eu in ap.board_units() if not eu.is_spy and eu.deff > 0 and eu.burn_turns > 0]
                        if not b_ens:
                            u.hidden_stance_mode = 0
                            fired = True
                            for eu in ap.board_units():
                                if not eu.is_spy and eu.deff > 0:
                                    self._apply_status(1 - defender_side, eu, "burn", 2, source_side=defender_side)
                            u.apply_perm_buff(4, 0)

                # HS-125 (#1343 T5): A=opp_end_turn >=3 living enemies -> 10 AoE + Burn 2r all | B=opp_end_turn <=2 living enemies -> 22 face dmg & strip granted Reflect/Evasion bonuses from all enemies
                elif sid == 125:
                    if mode == 1 and event == "opp_end_turn":
                        e_all = [eu for eu in ap.board_units() if not eu.is_spy and eu.deff > 0]
                        if len(e_all) >= 3:
                            u.hidden_stance_mode = 0
                            fired = True
                            for eu in e_all:
                                self._damage_unit(1 - defender_side, eu, 10, source_side=defender_side, is_aoe=True)
                                if eu.deff > 0:
                                    self._apply_status(1 - defender_side, eu, "burn", 2, source_side=defender_side)
                    elif mode == 2 and event == "opp_end_turn":
                        e_all = [eu for eu in ap.board_units() if not eu.is_spy and eu.deff > 0]
                        if len(e_all) <= 2:
                            u.hidden_stance_mode = 0
                            fired = True
                            self._damage_commander(1 - defender_side, 22, source_side=defender_side)
                            for eu in e_all:
                                eu.reflect_pct = 0
                                eu.reflect_flat = 0
                                eu.evasion_pct = 0

                # HS-126 (#558 T6): A=face_dmg_taken (enemy source) -> 12 AoE enemies & 18 face dmg | B=opp_end_turn 0 face dmg taken -> self +9 perm ATK (within +100% cap) & 3 random 8-dmg fire bolts (repeatable, incl Commander)
                elif sid == 126:
                    if mode == 1 and event == "face_dmg_taken":
                        u.hidden_stance_mode = 0
                        fired = True
                        for eu in list(ap.board_units()):
                            if not eu.is_spy and eu.deff > 0:
                                self._damage_unit(1 - defender_side, eu, 12, source_side=defender_side, is_aoe=True)
                        self._damage_commander(1 - defender_side, 18, source_side=defender_side)
                    elif mode == 2 and event == "opp_end_turn" and dp.hs_face_dmg_taken_turn == 0:
                        u.hidden_stance_mode = 0
                        fired = True
                        u.apply_perm_buff(9, 0)
                        for _ in range(3):
                            if self.done:
                                break
                            pool_b = [eu for eu in ap.board_units() if not eu.is_spy and eu.deff > 0]
                            pick = self.rng.randrange(len(pool_b) + 1)
                            if pick < len(pool_b):
                                self._damage_unit(1 - defender_side, pool_b[pick], 8, source_side=defender_side)
                            else:
                                self._damage_commander(1 - defender_side, 8, source_side=defender_side)

                # HS-127 (#1469 T7): A=enemy_died on opp turn -> 14 AoE all other enemies & 20 face dmg | B=opp_end_turn 0 enemy deaths -> 14 AoE all enemies, 25 face dmg & Burn 2r survivors
                elif sid == 127:
                    if mode == 1 and event == "enemy_died":
                        u.hidden_stance_mode = 0
                        fired = True
                        du_e = ctx.get("dead_unit")
                        for eu in list(ap.board_units()):
                            if eu is not du_e and not eu.is_spy and eu.deff > 0:
                                self._damage_unit(1 - defender_side, eu, 14, source_side=defender_side, is_aoe=True)
                        self._damage_commander(1 - defender_side, 20, source_side=defender_side)
                    elif mode == 2 and event == "opp_end_turn" and not dp.hs_opp_enemy_died_turn:
                        u.hidden_stance_mode = 0
                        fired = True
                        for eu in list(ap.board_units()):
                            if not eu.is_spy and eu.deff > 0:
                                self._damage_unit(1 - defender_side, eu, 14, source_side=defender_side, is_aoe=True)
                                if eu.deff > 0:
                                    self._apply_status(1 - defender_side, eu, "burn", 2, source_side=defender_side)
                        self._damage_commander(1 - defender_side, 25, source_side=defender_side)

                # HS-128 (#722 T3 Bar): A=combat attack on self -> 8 dmg, Burn 2r & Vulnerable 1r (active on your upcoming turn!) | B=opp_end_turn unattacked -> highest max-DEF enemy takes 30% max DEF (min 8, max 18)
                elif sid == 128:
                    if mode == 1 and event == "attack_unit" and ctx.get("defender") is u:
                        u.hidden_stance_mode = 0
                        fired = True
                        att = ctx.get("attacker")
                        if att is not None and att.deff > 0:
                            self._damage_unit(1 - defender_side, att, 8, source_side=defender_side)
                            if att.deff > 0:
                                self._apply_status(1 - defender_side, att, "burn", 2, source_side=defender_side)
                                att.vulnerable_turns = max(att.vulnerable_turns, 1)
                    elif mode == 2 and event == "opp_end_turn" and not u.hs_attacked_this_opp_turn:
                        u.hidden_stance_mode = 0
                        fired = True
                        e_cands = [eu for eu in ap.board_units() if not eu.is_spy and eu.deff > 0]
                        if e_cands:
                            top_d = max(e_cands, key=lambda x: (x.max_def, x.tier, -x.slot))
                            dmg_d = max(8, min(18, pct_of(top_d.max_def, 30)))
                            self._damage_unit(1 - defender_side, top_d, dmg_d, source_side=defender_side)

                # HS-129 (#652 T5 Bar): A=summon_unit on outer edge slots (0 or 5 / 1&6) -> 14 dmg to summoned & 12 face dmg | B=summon_unit on interior slots (1..4 / 2..5) -> 10 dmg to summoned, 8 dmg to adj neighbors & Burn 2r all
                elif sid == 129:
                    if mode == 1 and event == "summon_unit":
                        su = ctx.get("unit")
                        if su is not None and su.deff > 0 and su.slot in (0, 5):
                            u.hidden_stance_mode = 0
                            fired = True
                            self._damage_unit(1 - defender_side, su, 14, source_side=defender_side)
                            self._damage_commander(1 - defender_side, 12, source_side=defender_side)
                    elif mode == 2 and event == "summon_unit":
                        su = ctx.get("unit")
                        if su is not None and su.deff > 0 and su.slot in (1, 2, 3, 4):
                            u.hidden_stance_mode = 0
                            fired = True
                            sl_s = su.slot
                            self._damage_unit(1 - defender_side, su, 10, source_side=defender_side)
                            if su.deff > 0:
                                self._apply_status(1 - defender_side, su, "burn", 2, source_side=defender_side)
                            for asl in (sl_s - 1, sl_s + 1):
                                if 0 <= asl < BOARD_SLOTS and ap.board[asl] is not None and not ap.board[asl].is_spy and ap.board[asl].deff > 0:
                                    self._damage_unit(1 - defender_side, ap.board[asl], 8, source_side=defender_side, is_aoe=True)
                                    if ap.board[asl] is not None and ap.board[asl].deff > 0:
                                        self._apply_status(1 - defender_side, ap.board[asl], "burn", 2, source_side=defender_side)

                # HS-130 (#569 T7 Bar): A=self_died_hs on opp turn -> +30 face dmg & Burn 3r all surviving enemies | B=opp_end_turn self alive -> 12 AoE all enemies (27 total to enemies burning before blast) + 24 face dmg
                elif sid == 130:
                    if mode == 1 and event == "self_died_hs" and ctx.get("dead_unit") is u:
                        u.hidden_stance_mode = 0
                        fired = True
                        self._damage_commander(1 - defender_side, 30, source_side=defender_side)
                        for eu in list(ap.board_units()):
                            if not eu.is_spy and eu.deff > 0:
                                self._apply_status(1 - defender_side, eu, "burn", 3, source_side=defender_side)
                    elif mode == 2 and event == "opp_end_turn" and u.deff > 0:
                        u.hidden_stance_mode = 0
                        fired = True
                        for eu in list(ap.board_units()):
                            if not eu.is_spy and eu.deff > 0:
                                hit_b = 27 if eu.burn_turns > 0 else 12
                                self._damage_unit(1 - defender_side, eu, hit_b, source_side=defender_side, is_aoe=True)
                        self._damage_commander(1 - defender_side, 24, source_side=defender_side)

                # ===== V5.0 VIPER A/B STANCES (131..140) =====
                elif sid == 131:
                    # #576 (T1) A: 2nd combat attack -> Bleed 3r (dur=4) & -3 max DEF | B: <=1 attacks at EOT -> Poison strongest & 3 dmg (4 face if empty)
                    if mode == 1 and event in ("attack_unit", "attack_face") and dp.hs_opp_attacks_turn == 2:
                        u.hidden_stance_mode = 0
                        fired = True
                        att = ctx.get("attacker")
                        if att is not None and att.deff > 0:
                            if not att.is_barrier:
                                self._apply_status(1 - defender_side, att, "bleed", 4, source_side=defender_side)
                            att.max_def = max(1, att.max_def - 3)
                            att.deff = min(att.deff, att.max_def)
                    elif mode == 2 and event == "opp_end_turn" and dp.hs_opp_attacks_turn <= 1:
                        u.hidden_stance_mode = 0
                        fired = True
                        cand = [eu for eu in ap.board_units() if not eu.is_spy and eu.deff > 0]
                        if cand:
                            tgt = max(cand, key=lambda x: (x.tier, x.atk, -x.slot))
                            self._apply_status(1 - defender_side, tgt, "poison", 1, source_side=defender_side)
                            self._damage_unit(1 - defender_side, tgt, 3, source_side=defender_side, is_dot=True)
                        else:
                            self._damage_commander(1 - defender_side, 4, source_side=defender_side)

                elif sid == 132:
                    # #771 (T2) A: Adjacent enemy pair at EOT -> Contagion 4r (non-barriers) & 3 dmg each | B: No adjacent pair -> -6 max DEF & Poison strongest (8 face if empty)
                    if mode == 1 and event == "opp_end_turn":
                        pair = None
                        for _s in range(BOARD_SLOTS - 1):
                            e1, e2 = ap.board[_s], ap.board[_s + 1]
                            if e1 is not None and not e1.is_spy and e1.deff > 0 and not e1.is_barrier and e2 is not None and not e2.is_spy and e2.deff > 0 and not e2.is_barrier:
                                pair = (e1, e2)
                                break
                        if pair is None:
                            for _s in range(BOARD_SLOTS - 1):
                                e1, e2 = ap.board[_s], ap.board[_s + 1]
                                if e1 is not None and not e1.is_spy and e1.deff > 0 and e2 is not None and not e2.is_spy and e2.deff > 0:
                                    pair = (e1, e2)
                                    break
                        if pair is not None:
                            u.hidden_stance_mode = 0
                            fired = True
                            for ex in pair:
                                if not ex.is_barrier:
                                    self._apply_status(1 - defender_side, ex, "contagion", 4, source_side=defender_side)
                                self._damage_unit(1 - defender_side, ex, 3, source_side=defender_side, is_aoe=True)
                    elif mode == 2 and event == "opp_end_turn":
                        has_adj = any(
                            ap.board[_s] is not None and not ap.board[_s].is_spy and ap.board[_s].deff > 0
                            and ap.board[_s + 1] is not None and not ap.board[_s + 1].is_spy and ap.board[_s + 1].deff > 0
                            for _s in range(BOARD_SLOTS - 1)
                        )
                        if not has_adj:
                            u.hidden_stance_mode = 0
                            fired = True
                            cand = [eu for eu in ap.board_units() if not eu.is_spy and eu.deff > 0]
                            if cand:
                                tgt = max(cand, key=lambda x: (x.tier, x.atk, -x.slot))
                                tgt.max_def = max(1, tgt.max_def - 6)
                                tgt.deff = min(tgt.deff, tgt.max_def)
                                self._apply_status(1 - defender_side, tgt, "poison", 1, source_side=defender_side)
                            else:
                                self._damage_commander(1 - defender_side, 8, source_side=defender_side)

                elif sid == 133:
                    # #1200 (T3) A: Summon adjacent to ally -> Contagion 4r + 4 dmg & Poison neighbors | B: Isolated summon -> Shifting Curse 5 & -5 max DEF
                    if mode == 1 and event == "summon_unit":
                        su = ctx.get("unit")
                        if su is not None and su.deff > 0:
                            adjs = [ap.board[_a] for _a in (su.slot - 1, su.slot + 1) if 0 <= _a < BOARD_SLOTS and ap.board[_a] is not None and not ap.board[_a].is_spy and ap.board[_a].deff > 0]
                            if adjs:
                                u.hidden_stance_mode = 0
                                fired = True
                                if not su.is_barrier:
                                    self._apply_status(1 - defender_side, su, "contagion", 4, source_side=defender_side)
                                self._damage_unit(1 - defender_side, su, 4, source_side=defender_side)
                                for _au in adjs:
                                    if _au.deff > 0:
                                        self._apply_status(1 - defender_side, _au, "poison", 1, source_side=defender_side)
                    elif mode == 2 and event == "summon_unit":
                        su = ctx.get("unit")
                        if su is not None and su.deff > 0:
                            adjs = [ap.board[_a] for _a in (su.slot - 1, su.slot + 1) if 0 <= _a < BOARD_SLOTS and ap.board[_a] is not None and not ap.board[_a].is_spy and ap.board[_a].deff > 0]
                            if not adjs:
                                u.hidden_stance_mode = 0
                                fired = True
                                self._damage_unit(1 - defender_side, su, 5, source_side=defender_side)
                                if su.deff > 0 and not su.is_barrier:
                                    self._apply_status(1 - defender_side, su, "contagion", 3, source_side=defender_side)

                elif sid == 134:
                    # #1377 (T4) A: Attack damaged ally -> Bleed 3r (dur=4), Vulnerable 1t, 6 dmg | B: Attack full-DEF ally -> Poison, -8 max DEF, ally +4 perm DEF
                    if mode == 1 and event == "attack_unit":
                        du = ctx.get("defender")
                        att = ctx.get("attacker")
                        if du is not None and du.deff < du.max_def:
                            u.hidden_stance_mode = 0
                            fired = True
                            if att is not None and att.deff > 0:
                                if not att.is_barrier:
                                    self._apply_status(1 - defender_side, att, "bleed", 4, source_side=defender_side)
                                att.vulnerable_turns = max(att.vulnerable_turns, 1)
                                self._damage_unit(1 - defender_side, att, 6, source_side=defender_side)
                    elif mode == 2 and event == "attack_unit":
                        du = ctx.get("defender")
                        att = ctx.get("attacker")
                        if du is not None and du.deff >= du.max_def:
                            u.hidden_stance_mode = 0
                            fired = True
                            if att is not None and att.deff > 0:
                                self._apply_status(1 - defender_side, att, "poison", 1, source_side=defender_side)
                                att.max_def = max(1, att.max_def - 8)
                                att.deff = min(att.deff, att.max_def)
                            du.apply_perm_buff(0, 4)

                elif sid == 135:
                    # #1097 (T5) A: Afflicted enemy at EOT -> periodic DoT extra tick (Poison/Contagion/Burn only) + >=2 distinct ailments: +8 dmg & -6 max DEF | B: 0 afflicted -> Poison+Contagion top1 & Bleed top2 (or top1)
                    if mode == 1 and event == "opp_end_turn":
                        aff = [eu for eu in ap.board_units() if not eu.is_spy and eu.deff > 0 and (eu.poison > 0 or eu.bleed > 0 or eu.contagion_turns > 0 or eu.burn_turns > 0)]
                        if aff:
                            u.hidden_stance_mode = 0
                            fired = True
                            for eu in aff:
                                dist_cnt = (1 if eu.poison > 0 else 0) + (1 if eu.bleed > 0 else 0) + (1 if eu.contagion_turns > 0 else 0) + (1 if eu.burn_turns > 0 else 0)
                                tick_dmg = (3 if eu.poison > 0 else 0) + (2 if eu.contagion_turns > 0 else 0) + (6 if eu.burn_turns > 0 else 0)
                                if tick_dmg > 0 and eu.deff > 0:
                                    self._damage_unit(1 - defender_side, eu, tick_dmg, source_side=defender_side, is_dot=True)
                                if dist_cnt >= 2 and eu.deff > 0:
                                    eu.max_def = max(1, eu.max_def - 6)
                                    eu.deff = min(eu.deff, eu.max_def)
                                    self._damage_unit(1 - defender_side, eu, 8, source_side=defender_side, is_dot=True)
                    elif mode == 2 and event == "opp_end_turn":
                        aff = [eu for eu in ap.board_units() if not eu.is_spy and eu.deff > 0 and (eu.poison > 0 or eu.bleed > 0 or eu.contagion_turns > 0 or eu.burn_turns > 0)]
                        if not aff:
                            u.hidden_stance_mode = 0
                            fired = True
                            cand = sorted([eu for eu in ap.board_units() if not eu.is_spy and eu.deff > 0], key=lambda x: (x.tier, x.atk, -x.slot), reverse=True)
                            if cand:
                                t1 = cand[0]
                                self._apply_status(1 - defender_side, t1, "poison", 1, source_side=defender_side)
                                if not t1.is_barrier:
                                    self._apply_status(1 - defender_side, t1, "contagion", 4, source_side=defender_side)
                                t2 = cand[1] if len(cand) >= 2 else t1
                                if not t2.is_barrier and t2.deff > 0:
                                    self._apply_status(1 - defender_side, t2, "bleed", 4, source_side=defender_side)
                            else:
                                self._damage_commander(1 - defender_side, 16, source_side=defender_side)

                elif sid == 136:
                    # #761 (T6) A: Spell cast -> Poison all, Anti-Heal leader, -12 max DEF strongest | B: Summon -> Contagion+Sleep+Shared Pain with strongest other (or Poison)
                    if mode == 1 and event == "spell_cast":
                        u.hidden_stance_mode = 0
                        fired = True
                        for eu in list(ap.board_units()):
                            if not eu.is_spy and eu.deff > 0:
                                self._apply_status(1 - defender_side, eu, "poison", 1, source_side=defender_side)
                        ap.anti_heal_turns = max(ap.anti_heal_turns, 2)
                        cand = [eu for eu in ap.board_units() if not eu.is_spy and eu.deff > 0]
                        if cand:
                            tgt = max(cand, key=lambda x: (x.tier, x.atk, -x.slot))
                            tgt.max_def = max(1, tgt.max_def - 12)
                            tgt.deff = min(tgt.deff, tgt.max_def)
                    elif mode == 2 and event == "summon_unit":
                        su = ctx.get("unit")
                        if su is not None and su.deff > 0:
                            u.hidden_stance_mode = 0
                            fired = True
                            if not su.is_barrier:
                                self._apply_status(1 - defender_side, su, "contagion", 4, source_side=defender_side)
                            self._apply_status(1 - defender_side, su, "sleep", 2, source_side=defender_side)
                            others = [eu for eu in ap.board_units() if eu is not su and not eu.is_spy and eu.deff > 0]
                            if others:
                                partner = max(others, key=lambda x: (x.tier, x.atk, -x.slot))
                                su.shared_pain_turns = max(su.shared_pain_turns, 2)
                                partner.shared_pain_turns = max(partner.shared_pain_turns, 2)
                            else:
                                self._apply_status(1 - defender_side, su, "poison", 1, source_side=defender_side)

                elif sid == 137:
                    # #1340 (T7) A: Any ally damaged -> Poison+Contagion all, -25% cur max_def, 10 dmg if >=2 distinct ailments | B: 0 ally dmg -> Execute strongest afflicted (normal death) or Poison+Bleed+Sleep top2 + 18 face & Anti-Heal
                    if mode == 1 and event == "ally_dmg_taken":
                        u.hidden_stance_mode = 0
                        fired = True
                        for eu in list(ap.board_units()):
                            if not eu.is_spy and eu.deff > 0:
                                self._apply_status(1 - defender_side, eu, "poison", 1, source_side=defender_side)
                                if not eu.is_barrier:
                                    self._apply_status(1 - defender_side, eu, "contagion", 4, source_side=defender_side)
                                cut = max(1, pct_of(eu.max_def, 25))
                                eu.max_def = max(1, eu.max_def - cut)
                                eu.deff = min(eu.deff, eu.max_def)
                                dist_cnt = (1 if eu.poison > 0 else 0) + (1 if eu.bleed > 0 else 0) + (1 if eu.contagion_turns > 0 else 0) + (1 if eu.burn_turns > 0 else 0)
                                if dist_cnt >= 2 and eu.deff > 0:
                                    self._damage_unit(1 - defender_side, eu, 10, source_side=defender_side, is_aoe=True)
                    elif mode == 2 and event == "opp_end_turn" and not dp.hs_ally_dmg_taken_opp_turn:
                        u.hidden_stance_mode = 0
                        fired = True
                        aff = [eu for eu in ap.board_units() if not eu.is_spy and eu.deff > 0 and (eu.poison > 0 or eu.bleed > 0 or eu.contagion_turns > 0 or eu.burn_turns > 0)]
                        if aff:
                            tgt = max(aff, key=lambda x: (x.tier, x.atk, -x.slot))
                            self._damage_unit(1 - defender_side, tgt, max(tgt.deff, tgt.max_def, 999), source_side=defender_side)
                        else:
                            top2 = sorted([eu for eu in ap.board_units() if not eu.is_spy and eu.deff > 0], key=lambda x: (x.tier, x.atk, -x.slot), reverse=True)[:2]
                            for eu in top2:
                                self._apply_status(1 - defender_side, eu, "poison", 1, source_side=defender_side)
                                if not eu.is_barrier:
                                    self._apply_status(1 - defender_side, eu, "bleed", 4, source_side=defender_side)
                                self._apply_status(1 - defender_side, eu, "sleep", 2, source_side=defender_side)
                        self._damage_commander(1 - defender_side, 18, source_side=defender_side)
                        ap.anti_heal_turns = max(ap.anti_heal_turns, 2)

                elif sid == 138:
                    # #824 (T3 Bar) A: Attack ally in center (2,3) -> Bleed 3r, Poison, 6 dmg | B: Attack ally in flanks (0,1,4,5) -> Contagion 4r, -6 max DEF, 4 dmg to attacker's neighbors
                    if mode == 1 and event == "attack_unit":
                        du = ctx.get("defender")
                        att = ctx.get("attacker")
                        if du is not None and du.slot in (2, 3):
                            u.hidden_stance_mode = 0
                            fired = True
                            if att is not None and att.deff > 0:
                                if not att.is_barrier:
                                    self._apply_status(1 - defender_side, att, "bleed", 4, source_side=defender_side)
                                self._apply_status(1 - defender_side, att, "poison", 1, source_side=defender_side)
                                self._damage_unit(1 - defender_side, att, 6, source_side=defender_side)
                    elif mode == 2 and event == "attack_unit":
                        du = ctx.get("defender")
                        att = ctx.get("attacker")
                        if du is not None and du.slot in (0, 1, 4, 5):
                            u.hidden_stance_mode = 0
                            fired = True
                            if att is not None and att.deff > 0:
                                if not att.is_barrier:
                                    self._apply_status(1 - defender_side, att, "contagion", 4, source_side=defender_side)
                                att.max_def = max(1, att.max_def - 6)
                                att.deff = min(att.deff, att.max_def)
                                for _adj in (att.slot - 1, att.slot + 1):
                                    if 0 <= _adj < BOARD_SLOTS and ap.board[_adj] is not None and not ap.board[_adj].is_spy and ap.board[_adj].deff > 0:
                                        self._damage_unit(1 - defender_side, ap.board[_adj], 4, source_side=defender_side, is_aoe=True)

                elif sid == 139:
                    # #754 (T5 Bar) A: Cum dmg >= 15 OR dies on opp turn -> Poison all, -8 max DEF top2, 12 face | B: Alive at EOT & dmg < 15 -> Bleed+Sleep top1 & Shifting Curse 6 on top2 (or top1)
                    if mode == 1 and ((event == "ally_dmg_taken" and ctx.get("unit") is u and u.hs_dmg_taken_opp_turn >= 15) or (event == "self_died_hs" and ctx.get("dead_unit") is u)):
                        u.hidden_stance_mode = 0
                        fired = True
                        for eu in list(ap.board_units()):
                            if not eu.is_spy and eu.deff > 0:
                                self._apply_status(1 - defender_side, eu, "poison", 1, source_side=defender_side)
                        top2 = sorted([eu for eu in ap.board_units() if not eu.is_spy and eu.deff > 0], key=lambda x: (x.tier, x.atk, -x.slot), reverse=True)[:2]
                        for eu in top2:
                            eu.max_def = max(1, eu.max_def - 8)
                            eu.deff = min(eu.deff, eu.max_def)
                        self._damage_commander(1 - defender_side, 12, source_side=defender_side)
                    elif mode == 2 and event == "opp_end_turn" and u.deff > 0 and u.hs_dmg_taken_opp_turn < 15:
                        u.hidden_stance_mode = 0
                        fired = True
                        cand = sorted([eu for eu in ap.board_units() if not eu.is_spy and eu.deff > 0], key=lambda x: (x.tier, x.atk, -x.slot), reverse=True)
                        if cand:
                            t1 = cand[0]
                            if not t1.is_barrier:
                                self._apply_status(1 - defender_side, t1, "bleed", 4, source_side=defender_side)
                            self._apply_status(1 - defender_side, t1, "sleep", 2, source_side=defender_side)
                            t2 = cand[1] if len(cand) >= 2 else t1
                            if not t2.status_immune:
                                if not t2.is_barrier:
                                    self._apply_status(1 - defender_side, t2, "contagion", 4, source_side=defender_side)
                                self._apply_status(1 - defender_side, t2, "poison", 1, source_side=defender_side)

                elif sid == 140:
                    # #668 (T7 Bar) A: First init action is Combat Attack -> Bleed all (non-barriers) & Vulnerable all, -40% max DEF attacker, 20 face | B: First init is Spell/Skill (or 0 actions at EOT) -> Poison+Contagion all + periodic extra tick (incl. newly applied) + 22 face & Anti-Heal
                    if mode == 1 and event in ("attack_unit", "attack_face") and dp.hs_opp_first_init == 1:
                        u.hidden_stance_mode = 0
                        fired = True
                        for eu in list(ap.board_units()):
                            if not eu.is_spy and eu.deff > 0:
                                if not eu.is_barrier:
                                    self._apply_status(1 - defender_side, eu, "bleed", 4, source_side=defender_side)
                                eu.vulnerable_turns = max(eu.vulnerable_turns, 1)
                        att = ctx.get("attacker")
                        if att is not None and att.deff > 0:
                            cut = max(1, pct_of(att.max_def, 40))
                            att.max_def = max(1, att.max_def - cut)
                            att.deff = min(att.deff, att.max_def)
                        self._damage_commander(1 - defender_side, 20, source_side=defender_side)
                    elif mode == 2 and ((event in ("spell_cast", "active_skill") and dp.hs_opp_first_init == 2) or (event == "opp_end_turn" and dp.hs_opp_first_init == 0)):
                        u.hidden_stance_mode = 0
                        fired = True
                        for eu in list(ap.board_units()):
                            if not eu.is_spy and eu.deff > 0:
                                self._apply_status(1 - defender_side, eu, "poison", 1, source_side=defender_side)
                                if not eu.is_barrier:
                                    self._apply_status(1 - defender_side, eu, "contagion", 4, source_side=defender_side)
                        for eu in list(ap.board_units()):
                            if not eu.is_spy and eu.deff > 0:
                                td = (3 if eu.poison > 0 else 0) + (2 if eu.contagion_turns > 0 else 0) + (6 if eu.burn_turns > 0 else 0)
                                if td > 0:
                                    self._damage_unit(1 - defender_side, eu, td, source_side=defender_side, is_dot=True)
                        self._damage_commander(1 - defender_side, 22, source_side=defender_side)
                        ap.anti_heal_turns = max(ap.anti_heal_turns, 2)

                # ===== V5.0 BASTION A/B STANCES (141..150) =====
                elif sid == 141:
                    # #1278 (T1) A: Opp attacks with effective ATK > self effective ATK -> self -4 dmg reduce rest of opp turn (incl. this hit) & weakest ally +5 perm DEF
                    # B: No such attack at EOT -> self +4 perm DEF & Taunt 1r + 4 dmg strongest enemy (or face)
                    if mode == 1 and event in ("attack_unit", "attack_face"):
                        _hit_a = int(ctx.get("atk", 0)) if event == "attack_unit" else int(ctx.get("dmg", 0))
                        if _hit_a > self._effective_atk(defender_side, u):
                            u.hidden_stance_mode = 0
                            fired = True
                            u.hs_temp_dmg_reduce_flat = max(u.hs_temp_dmg_reduce_flat, 4)
                            allies141 = [a for a in dp.board_units() if a.deff > 0]
                            if allies141:
                                wk141 = min(allies141, key=lambda x: (x.deff, x.slot))
                                wk141.apply_perm_buff(0, 5)
                    elif mode == 2 and event == "opp_end_turn" and not u.hs_opp_stronger_atk_seen:
                        u.hidden_stance_mode = 0
                        fired = True
                        u.apply_perm_buff(0, 4)
                        u.taunt = True
                        cand = [eu for eu in ap.board_units() if not eu.is_spy and eu.deff > 0]
                        if cand:
                            tgt = max(cand, key=lambda x: (x.tier, x.atk, -x.slot))
                            self._damage_unit(1 - defender_side, tgt, 4, source_side=defender_side)
                        else:
                            self._damage_commander(1 - defender_side, 4, source_side=defender_side)

                elif sid == 142:
                    # #681 (T2) A: EOT opp board > own board -> all allies +3 perm DEF & self 50% Reflect (non-stacking)
                    # B: EOT opp board <= own board -> self +6 perm DEF first, then deal clamp(round(25% cur_def), 4, 12) to highest-ATK enemy (or face)
                    if mode == 1 and event == "opp_end_turn" and ap.board_count() > dp.board_count():
                        u.hidden_stance_mode = 0
                        fired = True
                        for a in dp.board_units():
                            if a.deff > 0:
                                a.apply_perm_buff(0, 3)
                        u.reflect_pct = max(u.reflect_pct, 50)
                    elif mode == 2 and event == "opp_end_turn" and ap.board_count() <= dp.board_count():
                        u.hidden_stance_mode = 0
                        fired = True
                        u.apply_perm_buff(0, 6)
                        dmg142 = min(12, max(4, pct_of(u.deff, 25)))
                        cand = [eu for eu in ap.board_units() if not eu.is_spy and eu.deff > 0]
                        if cand:
                            tgt = max(cand, key=lambda x: (self._effective_atk(1 - defender_side, x), x.tier, -x.slot))
                            self._damage_unit(1 - defender_side, tgt, dmg142, source_side=defender_side)
                        else:
                            self._damage_commander(1 - defender_side, dmg142, source_side=defender_side)

                elif sid == 143:
                    # #588 (T3) A: Attack unprotected ally (not barrier, not taunt) -> cap triggering combat hit at 8, self +5 perm DEF, 7 dmg to attacker
                    # B: No unprotected ally attacked at EOT -> existing barriers/taunts (or self) +6 perm DEF BEFORE spawning Stone Wall 0/14 Taunt
                    if mode == 1 and event == "attack_unit":
                        du = ctx.get("defender")
                        att = ctx.get("attacker")
                        if du is not None and not du.is_barrier and not du.taunt:
                            u.hidden_stance_mode = 0
                            fired = True
                            du.hs_temp_hit_cap = 8
                            u.apply_perm_buff(0, 5)
                            if att is not None and att.deff > 0:
                                self._damage_unit(1 - defender_side, att, 7, source_side=defender_side)
                    elif mode == 2 and event == "opp_end_turn" and not dp.hs_opp_attacked_unprotected_turn:
                        u.hidden_stance_mode = 0
                        fired = True
                        prot = [a for a in dp.board_units() if a.deff > 0 and (a.is_barrier or a.taunt)]
                        if not prot and u.deff > 0:
                            prot = [u]
                        for a in prot:
                            a.apply_perm_buff(0, 6)
                        empties = dp.empty_slots()
                        if empties and dp.board_count() < dp.board_limit():
                            tok = self._spawn_token(defender_side, 0, 14, name="Stone Wall", slot=empties[0])
                            if tok is not None:
                                tok.is_barrier = True
                                tok.atk_locked = True
                                tok.atk = 0
                                tok.taunt = True

                elif sid == 144:
                    # #538 (T4) A: Attack highest-ATK ally -> ally +8 perm DEF before hit, counter 50% attacker effective ATK (if attacker dies, cancels hit)
                    # B: Highest-ATK ally not attacked at EOT -> self +10 perm DEF & Spell Immune 1r + 10 dmg opposite slot (or face)
                    if mode == 1 and event == "attack_unit":
                        du = ctx.get("defender")
                        att = ctx.get("attacker")
                        all_a = [a for a in dp.board_units() if a.deff > 0]
                        if du is not None and all_a:
                            top_a = max(self._effective_atk(defender_side, a) for a in all_a)
                            if self._effective_atk(defender_side, du) >= top_a:
                                u.hidden_stance_mode = 0
                                fired = True
                                du.apply_perm_buff(0, 8)
                                if att is not None and att.deff > 0:
                                    cnt_d = max(1, pct_of(int(ctx.get("atk", att.atk)), 50))
                                    self._damage_unit(1 - defender_side, att, cnt_d, source_side=defender_side)
                                    if att.deff <= 0:
                                        cancelled = True
                    elif mode == 2 and event == "opp_end_turn" and not dp.hs_opp_attacked_top_atk_turn:
                        u.hidden_stance_mode = 0
                        fired = True
                        u.apply_perm_buff(0, 10)
                        u.spell_immune_temp_turns = max(u.spell_immune_temp_turns, 1)
                        opp_u = ap.board[u.slot] if (0 <= u.slot < BOARD_SLOTS and ap.board[u.slot] is not None and not ap.board[u.slot].is_spy and ap.board[u.slot].deff > 0) else None
                        if opp_u is not None:
                            self._damage_unit(1 - defender_side, opp_u, 10, source_side=defender_side)
                        else:
                            self._damage_commander(1 - defender_side, 10, source_side=defender_side)

                elif sid == 145:
                    # #831 (T5) A: Same ally receives 2nd combat attack -> ally +14 perm DEF, Freeze 2nd attacker (dur=2, hit completes) & 10 dmg
                    # B: No ally focus-fired at EOT -> all allies +5 perm DEF & 2 weakest allies Survival Shield (non-stacking)
                    if mode == 1 and event == "attack_unit":
                        du = ctx.get("defender")
                        att = ctx.get("attacker")
                        if du is not None and du.hs_combat_hits_opp_turn >= 2:
                            u.hidden_stance_mode = 0
                            fired = True
                            du.apply_perm_buff(0, 14)
                            if att is not None and att.deff > 0:
                                self._apply_status(1 - defender_side, att, "freeze", 2, source_side=defender_side)
                                self._damage_unit(1 - defender_side, att, 10, source_side=defender_side)
                    elif mode == 2 and event == "opp_end_turn" and not dp.hs_opp_focus_fired_turn:
                        u.hidden_stance_mode = 0
                        fired = True
                        allies145 = [a for a in dp.board_units() if a.deff > 0]
                        for a in allies145:
                            a.apply_perm_buff(0, 5)
                        wk2 = sorted(allies145, key=lambda x: (x.deff, x.slot))[:2]
                        for a in wk2:
                            a.undying_ready = True

                elif sid == 146:
                    # #1261 (T6) A: Opp damages ally leaving it <50% cur max_def OR kills it -> all allies +8 perm DEF & -5 dmg reduce rest of turn, deal min(22, 50% self cur DEF) to strongest enemy
                    # B: No such event all turn -> self +10 perm DEF & 50% Reflect + 16 dmg strongest enemy & 16 face
                    if mode == 1 and event == "ally_dmg_taken":
                        du = ctx.get("unit")
                        if du is not None and (du.deff <= 0 or (du.deff * 2 < du.max_def)):
                            u.hidden_stance_mode = 0
                            fired = True
                            for a in dp.board_units():
                                if a.deff > 0:
                                    a.apply_perm_buff(0, 8)
                                    a.hs_temp_dmg_reduce_flat = max(a.hs_temp_dmg_reduce_flat, 5)
                            dmg146 = min(22, max(1, pct_of(u.deff, 50)))
                            cand = [eu for eu in ap.board_units() if not eu.is_spy and eu.deff > 0]
                            if cand:
                                tgt = max(cand, key=lambda x: (x.tier, x.atk, -x.slot))
                                self._damage_unit(1 - defender_side, tgt, dmg146, source_side=defender_side)
                    elif mode == 2 and event == "opp_end_turn" and not dp.hs_opp_broke_50pct_turn:
                        u.hidden_stance_mode = 0
                        fired = True
                        u.apply_perm_buff(0, 10)
                        u.reflect_pct = max(u.reflect_pct, 50)
                        cand = [eu for eu in ap.board_units() if not eu.is_spy and eu.deff > 0]
                        if cand:
                            tgt = max(cand, key=lambda x: (x.tier, x.atk, -x.slot))
                            self._damage_unit(1 - defender_side, tgt, 16, source_side=defender_side)
                        self._damage_commander(1 - defender_side, 16, source_side=defender_side)

                elif sid == 147:
                    # #1037 (T7) A: Total actual opp dmg (units + Commander) >= 25 -> all allies +10 perm DEF & 50% Reflect + 20 AoE all enemies (incl barriers) & 20 face
                    # B: EOT total opp dmg < 25 -> AoE clamp(round(50% self max_def), 18, 30) all enemies + self Taunt, Spell Immune 1r & Survival Shield
                    if mode == 1 and event in ("ally_dmg_taken", "face_dmg_taken") and dp.hs_total_opp_dmg_turn >= 25:
                        u.hidden_stance_mode = 0
                        fired = True
                        for a in dp.board_units():
                            if a.deff > 0:
                                a.apply_perm_buff(0, 10)
                                a.reflect_pct = max(a.reflect_pct, 50)
                        for eu in list(ap.board_units()):
                            if not eu.is_spy and eu.deff > 0:
                                self._damage_unit(1 - defender_side, eu, 20, source_side=defender_side, is_aoe=True)
                        self._damage_commander(1 - defender_side, 20, source_side=defender_side)
                    elif mode == 2 and event == "opp_end_turn" and dp.hs_total_opp_dmg_turn < 25:
                        u.hidden_stance_mode = 0
                        fired = True
                        dmg147 = min(30, max(18, pct_of(u.max_def, 50)))
                        for eu in list(ap.board_units()):
                            if not eu.is_spy and eu.deff > 0:
                                self._damage_unit(1 - defender_side, eu, dmg147, source_side=defender_side, is_aoe=True)
                        u.taunt = True
                        u.spell_immune_temp_turns = max(u.spell_immune_temp_turns, 1)
                        u.undying_ready = True

                elif sid == 148:
                    # #926 (T3 Bar) A: Attack ally in left half (0,1,2) -> left allies +6 perm DEF, Freeze attacker (dur=2) & 6 dmg
                    # B: Attack ally in right half (3,4,5) -> right allies +6 perm DEF, Disarm attacker (dur=2) & 6 dmg
                    if mode == 1 and event == "attack_unit":
                        du = ctx.get("defender")
                        att = ctx.get("attacker")
                        if du is not None and du.slot in (0, 1, 2):
                            u.hidden_stance_mode = 0
                            fired = True
                            for s_i in (0, 1, 2):
                                al = dp.board[s_i]
                                if al is not None and al.deff > 0:
                                    al.apply_perm_buff(0, 6)
                            if att is not None and att.deff > 0:
                                self._apply_status(1 - defender_side, att, "freeze", 2, source_side=defender_side)
                                self._damage_unit(1 - defender_side, att, 6, source_side=defender_side)
                    elif mode == 2 and event == "attack_unit":
                        du = ctx.get("defender")
                        att = ctx.get("attacker")
                        if du is not None and du.slot in (3, 4, 5):
                            u.hidden_stance_mode = 0
                            fired = True
                            for s_i in (3, 4, 5):
                                al = dp.board[s_i]
                                if al is not None and al.deff > 0:
                                    al.apply_perm_buff(0, 6)
                            if att is not None and att.deff > 0:
                                att.disarm_turns = max(att.disarm_turns, 2)
                                self._damage_unit(1 - defender_side, att, 6, source_side=defender_side)

                elif sid == 149:
                    # #856 (T5 Bar) A: 2+ direct (non-DoT) opp hits on this barrier OR dies on opp turn -> heal +18 if alive, all non-barrier enemies -4 perm ATK (min 1) & 8 AoE
                    # B: Alive at EOT with 0-1 direct hits -> top 2 allies +8 perm DEF & 50% Reflect + 12 dmg strongest enemy
                    if mode == 1 and ((event == "ally_dmg_taken" and ctx.get("unit") is u and u.hs_direct_hits_opp_turn >= 2) or (event == "self_died_hs" and ctx.get("dead_unit") is u)):
                        u.hidden_stance_mode = 0
                        fired = True
                        if u.deff > 0:
                            dp.telemetry.def_healed += u.heal_def(18)
                        for eu in list(ap.board_units()):
                            if not eu.is_spy and eu.deff > 0:
                                if not eu.is_barrier:
                                    eu.atk = max(1, eu.atk - 4)
                                self._damage_unit(1 - defender_side, eu, 8, source_side=defender_side, is_aoe=True)
                    elif mode == 2 and event == "opp_end_turn" and u.deff > 0 and u.hs_direct_hits_opp_turn <= 1:
                        u.hidden_stance_mode = 0
                        fired = True
                        top2a = sorted([a for a in dp.board_units() if a.deff > 0], key=lambda x: (x.tier, x.atk, -x.slot), reverse=True)[:2]
                        for a in top2a:
                            a.apply_perm_buff(0, 8)
                            a.reflect_pct = max(a.reflect_pct, 50)
                        cand = [eu for eu in ap.board_units() if not eu.is_spy and eu.deff > 0]
                        if cand:
                            tgt = max(cand, key=lambda x: (x.tier, x.atk, -x.slot))
                            self._damage_unit(1 - defender_side, tgt, 12, source_side=defender_side)

                elif sid == 150:
                    # #768 (T7 Bar) A: Opp BOTH makes combat attack AND plays >=1 card in same turn -> all allies +10 perm DEF & Survival Shield, 15 AoE (25 total on units that attacked), Disarm strongest non-barrier enemy (dur=2)
                    # B: EOT without both -> spawn up to 2 Stone Walls (0/18 Taunt), all allies 50% Reflect & Spell Immune 1r, 22 face dmg
                    if mode == 1 and event in ("attack_unit", "attack_face", "summon_unit", "spell_cast", "special_card") and dp.hs_opp_any_attack_turn and dp.hs_opp_played_card_turn:
                        u.hidden_stance_mode = 0
                        fired = True
                        for a in dp.board_units():
                            if a.deff > 0:
                                a.apply_perm_buff(0, 10)
                                a.undying_ready = True
                        for eu in list(ap.board_units()):
                            if not eu.is_spy and eu.deff > 0:
                                hit150 = 25 if eu.hs_did_attack_turn else 15
                                self._damage_unit(1 - defender_side, eu, hit150, source_side=defender_side, is_aoe=True)
                        nb_cand = [eu for eu in ap.board_units() if not eu.is_spy and not eu.is_barrier and eu.deff > 0]
                        if nb_cand:
                            top_nb = max(nb_cand, key=lambda x: (x.tier, x.atk, -x.slot))
                            top_nb.disarm_turns = max(top_nb.disarm_turns, 2)
                    elif mode == 2 and event == "opp_end_turn" and not (dp.hs_opp_any_attack_turn and dp.hs_opp_played_card_turn):
                        u.hidden_stance_mode = 0
                        fired = True
                        for _w in range(2):
                            empties = dp.empty_slots()
                            if empties and dp.board_count() < dp.board_limit():
                                tok = self._spawn_token(defender_side, 0, 18, name="Stone Wall", slot=empties[0])
                                if tok is not None:
                                    tok.is_barrier = True
                                    tok.atk_locked = True
                                    tok.atk = 0
                                    tok.taunt = True
                        for a in dp.board_units():
                            if a.deff > 0:
                                a.reflect_pct = max(a.reflect_pct, 50)
                                a.spell_immune_temp_turns = max(a.spell_immune_temp_turns, 1)
                        self._damage_commander(1 - defender_side, 22, source_side=defender_side)

                # ===== V5.0 MIRAGE A/B STANCES (151..160) =====
                elif sid == 151:
                    # #683 (T1) A: Opp extra draw -> copy random card from opp deck to hand (-1m, non-destructive)
                    # B: 0 extra draws at EOT -> self Stealth & +3 perm ATK + copy cheapest opp hand card (random tie-break)
                    if mode == 1 and event == "extra_draw":
                        u.hidden_stance_mode = 0
                        fired = True
                        if ap.deck and len(dp.hand) < dp.hand_limit():
                            rcid = self.rng.choice(ap.deck)
                            dp.add_to_hand(rcid, cost_mod=-1, is_copied=True)
                            dp.telemetry.clones_made += 1
                    elif mode == 2 and event == "opp_end_turn" and not dp.hs_opp_extra_draw_turn:
                        u.hidden_stance_mode = 0
                        fired = True
                        if not u.is_barrier:
                            u.stealth = True
                        u.apply_perm_buff(3, 0)
                        if ap.hand and len(dp.hand) < dp.hand_limit():
                            min_c = min(int(self.db.get(hc.card_id).mana) for hc in ap.hand)
                            pool = [hc for hc in ap.hand if int(self.db.get(hc.card_id).mana) == min_c]
                            pick = self.rng.choice(pool)
                            dp.add_to_hand(pick.card_id, cost_mod=0, is_copied=True)
                            dp.telemetry.clones_made += 1

                elif sid == 152:
                    # #1276 (T2) A: EOT any enemy has positive perm ATK/DEF buff above base -> steal up to +6/+6 perm from strongest buffed enemy to self
                    # B: EOT 0 buffed enemies -> self Stealth, +25% Evasion (cap 50%) & +3 perm ATK
                    if mode == 1 and event == "opp_end_turn":
                        buffed = [eu for eu in ap.board_units() if not eu.is_spy and eu.deff > 0 and (eu.atk > eu.base_atk or eu.max_def > eu.base_def)]
                        if buffed:
                            u.hidden_stance_mode = 0
                            fired = True
                            tgt = max(buffed, key=lambda x: (x.tier, x.atk, -x.slot))
                            st_atk = min(6, max(0, tgt.atk - tgt.base_atk))
                            st_def = min(6, max(0, tgt.max_def - tgt.base_def))
                            if st_atk > 0:
                                tgt.atk = max(tgt.base_atk, tgt.atk - st_atk)
                            if st_def > 0:
                                tgt.max_def = max(tgt.base_def, tgt.max_def - st_def)
                                tgt.deff = min(tgt.deff, tgt.max_def)
                            if st_atk > 0 or st_def > 0:
                                u.apply_perm_buff(st_atk, st_def)
                    elif mode == 2 and event == "opp_end_turn":
                        buffed = [eu for eu in ap.board_units() if not eu.is_spy and eu.deff > 0 and (eu.atk > eu.base_atk or eu.max_def > eu.base_def)]
                        if not buffed:
                            u.hidden_stance_mode = 0
                            fired = True
                            if not u.is_barrier:
                                u.stealth = True
                            u.evasion_pct = min(50, u.evasion_pct + 25)
                            u.apply_perm_buff(3, 0)

                elif sid == 153:
                    # #1374 (T3) A: Opp summons T1-T3 -> summon clean base copy on own board (or hand -1m if full) & self Stealth
                    # B: Opp summons T4-T7 -> flip ATK<->DEF (non-barriers, min 1) & copy base card to hand (-1m)
                    if mode == 1 and event == "summon_unit":
                        su = ctx.get("unit")
                        if su is not None and su.deff > 0 and 1 <= int(su.tier) <= 3:
                            u.hidden_stance_mode = 0
                            fired = True
                            if not u.is_barrier:
                                u.stealth = True
                            if su.card_id > 0:
                                empties = dp.empty_slots()
                                if empties and dp.board_count() < dp.board_limit():
                                    self._summon_monster(defender_side, self.db.get(su.card_id), empties[0], is_clone=True)
                                elif len(dp.hand) < dp.hand_limit():
                                    dp.add_to_hand(su.card_id, cost_mod=-1, is_copied=True)
                                    dp.telemetry.clones_made += 1
                    elif mode == 2 and event == "summon_unit":
                        su = ctx.get("unit")
                        if su is not None and su.deff > 0 and int(su.tier) >= 4:
                            u.hidden_stance_mode = 0
                            fired = True
                            if not su.is_barrier:
                                old_a, old_d = max(1, su.atk), max(1, su.deff)
                                su.atk = old_d
                                su.max_def = max(1, old_a)
                                su.deff = max(1, old_a)
                            if su.card_id > 0 and len(dp.hand) < dp.hand_limit():
                                dp.add_to_hand(su.card_id, cost_mod=-1, is_copied=True)
                                dp.telemetry.clones_made += 1

                elif sid == 154:
                    # #1047 (T4) A: Attack opposite slot (att.slot == def.slot) -> swap self & defender positions, swap attacker ATK <-> self ATK (non-barriers), self Stealth
                    # B: Attack non-opposite slot (att.slot != def.slot) -> swap attacker pos with weakest other enemy, Blind attacker (dur=2), copy attacker to hand
                    if mode == 1 and event == "attack_unit":
                        att = ctx.get("attacker")
                        du = ctx.get("defender")
                        if att is not None and du is not None and att.slot == du.slot:
                            u.hidden_stance_mode = 0
                            fired = True
                            if du is not u and 0 <= u.slot < BOARD_SLOTS and 0 <= du.slot < BOARD_SLOTS:
                                s1, s2 = u.slot, du.slot
                                dp.board[s1], dp.board[s2] = du, u
                                du.slot, u.slot = s1, s2
                            if not att.is_barrier and not u.is_barrier:
                                a_atk, u_atk = max(1, att.atk), max(1, u.atk)
                                att.atk, u.atk = u_atk, a_atk
                            if not u.is_barrier:
                                u.stealth = True
                    elif mode == 2 and event == "attack_unit":
                        att = ctx.get("attacker")
                        du = ctx.get("defender")
                        if att is not None and du is not None and att.slot != du.slot:
                            u.hidden_stance_mode = 0
                            fired = True
                            others = [eu for eu in ap.board_units() if eu is not att and not eu.is_spy and eu.deff > 0]
                            if others and 0 <= att.slot < BOARD_SLOTS:
                                wk = min(others, key=lambda x: (x.deff, x.slot))
                                s1, s2 = att.slot, wk.slot
                                ap.board[s1], ap.board[s2] = wk, att
                                wk.slot, att.slot = s1, s2
                            if att.deff > 0:
                                att.blind_turns = max(att.blind_turns, 2)
                                if att.card_id > 0 and len(dp.hand) < dp.hand_limit():
                                    dp.add_to_hand(att.card_id, cost_mod=0, is_copied=True)
                                    dp.telemetry.clones_made += 1

                elif sid == 155:
                    # #670 (T5) A: EOT opp.hand > own.hand -> Steal 1 real random card (-1m, priority 1) + Copy 1 different random card (0m, priority 2)
                    # B: EOT opp.hand <= own.hand -> Swap self ATK with highest-ATK non-barrier enemy (if higher, else +6 perm ATK) & self Stealth
                    if mode == 1 and event == "opp_end_turn" and len(ap.hand) > len(dp.hand):
                        u.hidden_stance_mode = 0
                        fired = True
                        if ap.hand and len(dp.hand) < dp.hand_limit():
                            r_idx = self.rng.randrange(len(ap.hand))
                            stolen = ap.hand.pop(r_idx)
                            dp.add_to_hand(stolen.card_id, cost_mod=-1, is_copied=True)
                            dp.telemetry.clones_made += 1
                        if ap.hand and len(dp.hand) < dp.hand_limit():
                            cp = self.rng.choice(ap.hand)
                            dp.add_to_hand(cp.card_id, cost_mod=0, is_copied=True)
                            dp.telemetry.clones_made += 1
                    elif mode == 2 and event == "opp_end_turn" and len(ap.hand) <= len(dp.hand):
                        u.hidden_stance_mode = 0
                        fired = True
                        nb = [eu for eu in ap.board_units() if not eu.is_spy and not eu.is_barrier and eu.deff > 0]
                        if nb:
                            top_e = max(nb, key=lambda x: (self._effective_atk(1 - defender_side, x), x.tier, -x.slot))
                            if top_e.atk > u.atk:
                                u.atk, top_e.atk = top_e.atk, u.atk
                            else:
                                u.apply_perm_buff(6, 0)
                        else:
                            u.apply_perm_buff(6, 0)
                        if not u.is_barrier:
                            u.stealth = True

                elif sid == 156:
                    # #925 (T6) A: Opp attacks with T4-T7 monster -> summon clean base copy on own board (or hand -2m if full; skip if token) & self Stealth
                    # B: 0 T4-T7 attacks at EOT -> Steal 1 real card (-1m) + Copy 1 different card (-1m) & Stealth to top 2 non-barrier allies
                    if mode == 1 and event in ("attack_unit", "attack_face"):
                        att = ctx.get("attacker")
                        if att is not None and int(att.tier) >= 4:
                            u.hidden_stance_mode = 0
                            fired = True
                            if not u.is_barrier:
                                u.stealth = True
                            if att.card_id > 0:
                                empties = dp.empty_slots()
                                if empties and dp.board_count() < dp.board_limit():
                                    self._summon_monster(defender_side, self.db.get(att.card_id), empties[0], is_clone=True)
                                elif len(dp.hand) < dp.hand_limit():
                                    dp.add_to_hand(att.card_id, cost_mod=-2, is_copied=True)
                                    dp.telemetry.clones_made += 1
                    elif mode == 2 and event == "opp_end_turn" and not dp.hs_opp_heavy_tier_atk_turn:
                        u.hidden_stance_mode = 0
                        fired = True
                        if ap.hand and len(dp.hand) < dp.hand_limit():
                            stolen = ap.hand.pop(self.rng.randrange(len(ap.hand)))
                            dp.add_to_hand(stolen.card_id, cost_mod=-1, is_copied=True)
                            dp.telemetry.clones_made += 1
                        if ap.hand and len(dp.hand) < dp.hand_limit():
                            cp = self.rng.choice(ap.hand)
                            dp.add_to_hand(cp.card_id, cost_mod=-1, is_copied=True)
                            dp.telemetry.clones_made += 1
                        top2_nb = sorted([a for a in dp.board_units() if a.deff > 0 and not a.is_barrier], key=lambda x: (x.tier, x.atk, -x.slot), reverse=True)[:2]
                        for a in top2_nb:
                            a.stealth = True

                elif sid == 157:
                    # #1170 (T7) A: EOT >=1 living non-barrier enemy did not attack -> Control-Steal strongest idle non-barrier enemy (or bounce to deck/vanish token + steal 1 hand card if board full) + copy highest-tier opp hand card at 1 Mana
                    # B: EOT all living non-barrier enemies attacked (or 0 non-barriers) -> all non-barrier allies Stealth & +30% Evasion (cap 50%), summon up to 2 distinct copies of strongest enemies (or steal up to 2 hand cards -2m)
                    if mode == 1 and event == "opp_end_turn":
                        idle_nb = [eu for eu in ap.board_units() if not eu.is_spy and not eu.is_barrier and eu.deff > 0 and not eu.hs_did_attack_turn and eu.summoned_turn < self.turn]
                        if idle_nb:
                            u.hidden_stance_mode = 0
                            fired = True
                            tgt = max(idle_nb, key=lambda x: (x.tier, x.atk, -x.slot))
                            empties = dp.empty_slots()
                            if empties and dp.board_count() < dp.board_limit():
                                ap.board[tgt.slot] = None
                                tgt.slot = empties[0]
                                tgt.owner = defender_side
                                tgt.summoned_turn = self.turn
                                dp.board[empties[0]] = tgt
                            else:
                                ap.board[tgt.slot] = None
                                if tgt.card_id > 0:
                                    ap.deck.append(tgt.card_id)
                                if ap.hand and len(dp.hand) < dp.hand_limit():
                                    st = ap.hand.pop(self.rng.randrange(len(ap.hand)))
                                    dp.add_to_hand(st.card_id, cost_mod=-1, is_copied=True)
                            if ap.hand and len(dp.hand) < dp.hand_limit():
                                best_hc = max(ap.hand, key=lambda hc: int(self.db.get(hc.card_id).mana))
                                base_m = int(self.db.get(best_hc.card_id).mana)
                                dp.add_to_hand(best_hc.card_id, cost_mod=min(0, 1 - base_m), is_copied=True)
                                dp.telemetry.clones_made += 1
                    elif mode == 2 and event == "opp_end_turn":
                        idle_nb = [eu for eu in ap.board_units() if not eu.is_spy and not eu.is_barrier and eu.deff > 0 and not eu.hs_did_attack_turn]
                        if not idle_nb:
                            u.hidden_stance_mode = 0
                            fired = True
                            for a in dp.board_units():
                                if a.deff > 0 and not a.is_barrier:
                                    a.stealth = True
                                    a.evasion_pct = min(50, a.evasion_pct + 30)
                            top2_e = sorted([eu for eu in ap.board_units() if not eu.is_spy and eu.deff > 0 and eu.card_id > 0], key=lambda x: (x.tier, x.atk, -x.slot), reverse=True)[:2]
                            summoned_c = 0
                            for eu in top2_e:
                                empties = dp.empty_slots()
                                if empties and dp.board_count() < dp.board_limit():
                                    self._summon_monster(defender_side, self.db.get(eu.card_id), empties[0], is_clone=True)
                                    summoned_c += 1
                            if summoned_c == 0:
                                for _ in range(2):
                                    if ap.hand and len(dp.hand) < dp.hand_limit():
                                        st = ap.hand.pop(self.rng.randrange(len(ap.hand)))
                                        dp.add_to_hand(st.card_id, cost_mod=-2, is_copied=True)
                                        dp.telemetry.clones_made += 1

                elif sid == 158:
                    # #1026 (T3 Bar) A: Combat attack on this Barrier -> copy attacker to hand (-1m, skip if token), swap Barrier pos with strongest non-barrier ally & grant that ally Stealth
                    # B: 0 combat attacks on this Barrier at EOT -> steal 1 real card from opp hand (0m) & grant Stealth to adjacent non-barrier allies
                    if mode == 1 and event == "attack_unit" and ctx.get("defender") is u:
                        u.hidden_stance_mode = 0
                        fired = True
                        att = ctx.get("attacker")
                        if att is not None and att.card_id > 0 and len(dp.hand) < dp.hand_limit():
                            dp.add_to_hand(att.card_id, cost_mod=-1, is_copied=True)
                            dp.telemetry.clones_made += 1
                        nb_allies = [a for a in dp.board_units() if a is not u and not a.is_barrier and a.deff > 0]
                        if nb_allies and u.deff > 0 and 0 <= u.slot < BOARD_SLOTS:
                            top_a = max(nb_allies, key=lambda x: (x.tier, x.atk, -x.slot))
                            s1, s2 = u.slot, top_a.slot
                            dp.board[s1], dp.board[s2] = top_a, u
                            top_a.slot, u.slot = s1, s2
                            top_a.stealth = True
                    elif mode == 2 and event == "opp_end_turn" and not u.hs_attacked_this_opp_turn:
                        u.hidden_stance_mode = 0
                        fired = True
                        if ap.hand and len(dp.hand) < dp.hand_limit():
                            st = ap.hand.pop(self.rng.randrange(len(ap.hand)))
                            dp.add_to_hand(st.card_id, cost_mod=0, is_copied=True)
                            dp.telemetry.clones_made += 1
                        for _adj in (u.slot - 1, u.slot + 1):
                            if 0 <= _adj < BOARD_SLOTS and dp.board[_adj] is not None and not dp.board[_adj].is_barrier and dp.board[_adj].deff > 0:
                                dp.board[_adj].stealth = True

                elif sid == 159:
                    # #956 (T5 Bar) A: First death on either board -> copy dead real monster to hand (-2m, skip if token) & Stealth to top 2 non-barrier allies
                    # B: 0 deaths on either board at EOT -> swap weakest non-barrier ally ATK with strongest non-barrier enemy ATK (if enemy higher) & steal 1 real card from opp hand
                    if mode == 1 and event in ("ally_died", "enemy_died"):
                        u.hidden_stance_mode = 0
                        fired = True
                        dead_u = ctx.get("dead_unit")
                        if dead_u is not None and dead_u.card_id > 0 and len(dp.hand) < dp.hand_limit():
                            dp.add_to_hand(dead_u.card_id, cost_mod=-2, is_copied=True)
                            dp.telemetry.clones_made += 1
                        top2_nb = sorted([a for a in dp.board_units() if a.deff > 0 and not a.is_barrier], key=lambda x: (x.tier, x.atk, -x.slot), reverse=True)[:2]
                        for a in top2_nb:
                            a.stealth = True
                    elif mode == 2 and event == "opp_end_turn" and not dp.hs_any_death_opp_turn:
                        u.hidden_stance_mode = 0
                        fired = True
                        nb_a = [a for a in dp.board_units() if a.deff > 0 and not a.is_barrier]
                        nb_e = [e for e in ap.board_units() if not e.is_spy and not e.is_barrier and e.deff > 0]
                        if nb_a and nb_e:
                            wk_a = min(nb_a, key=lambda x: (x.atk, x.slot))
                            top_e = max(nb_e, key=lambda x: (x.atk, x.tier, -x.slot))
                            if top_e.atk > wk_a.atk:
                                wk_a.atk, top_e.atk = top_e.atk, wk_a.atk
                        if ap.hand and len(dp.hand) < dp.hand_limit():
                            st = ap.hand.pop(self.rng.randrange(len(ap.hand)))
                            dp.add_to_hand(st.card_id, cost_mod=0, is_copied=True)
                            dp.telemetry.clones_made += 1

                elif sid == 160:
                    # #869 (T7 Bar) A: Opp casts 3+ Spell OR activates 3+ Active Skill -> steal 1 real card (priority 1) + copy that Spell/Monster twice at 1 Mana (clean 2 pillars)
                    # B: 0 3+ Spells/Skills at EOT -> Control-Steal strongest non-barrier enemy (or steal 2 real cards -2m if full) & Stealth all non-barrier allies
                    if mode == 1 and ((event == "spell_cast" and ctx.get("spell_card") is not None and int(ctx.get("spell_card").mana) >= 3) or (event == "active_skill" and int(ctx.get("cost", 0)) >= 3)):
                        u.hidden_stance_mode = 0
                        fired = True
                        if ap.hand and len(dp.hand) < dp.hand_limit():
                            st = ap.hand.pop(self.rng.randrange(len(ap.hand)))
                            dp.add_to_hand(st.card_id, cost_mod=0, is_copied=True)
                            dp.telemetry.clones_made += 1
                        cp_id = 0
                        if event == "spell_cast" and ctx.get("spell_card") is not None:
                            cp_id = int(ctx["spell_card"].id)
                        elif event == "active_skill" and ctx.get("caster") is not None and ctx["caster"].card_id > 0:
                            cp_id = int(ctx["caster"].card_id)
                        if cp_id > 0:
                            base_m = int(self.db.get(cp_id).mana)
                            for _ in range(2):
                                if len(dp.hand) < dp.hand_limit():
                                    dp.add_to_hand(cp_id, cost_mod=min(0, 1 - base_m), is_copied=True)
                                    dp.telemetry.clones_made += 1
                    elif mode == 2 and event == "opp_end_turn" and not dp.hs_opp_3plus_ss_turn:
                        u.hidden_stance_mode = 0
                        fired = True
                        nb_e = [e for e in ap.board_units() if not e.is_spy and not e.is_barrier and e.deff > 0]
                        empties = dp.empty_slots()
                        if nb_e and empties and dp.board_count() < dp.board_limit():
                            tgt = max(nb_e, key=lambda x: (x.tier, x.atk, -x.slot))
                            ap.board[tgt.slot] = None
                            tgt.slot = empties[0]
                            tgt.owner = defender_side
                            tgt.summoned_turn = self.turn
                            dp.board[empties[0]] = tgt
                        else:
                            for _ in range(2):
                                if ap.hand and len(dp.hand) < dp.hand_limit():
                                    st = ap.hand.pop(self.rng.randrange(len(ap.hand)))
                                    dp.add_to_hand(st.card_id, cost_mod=-2, is_copied=True)
                                    dp.telemetry.clones_made += 1
                        for a in dp.board_units():
                            if a.deff > 0 and not a.is_barrier:
                                a.stealth = True

                # ===== V5.0 HIVE A/B STANCES (161..170) =====
                elif sid == 161:
                    # #877 (T1) A: Attack isolated ally (no living neighbors) -> deck-summon T1-T2 in lowest adjacent empty slot (or first empty, or draw 1) & ally +3 perm DEF
                    # B: Attack grouped ally (>=1 living neighbor) -> ally & living neighbors +2/+2 perm (DEF only on barriers) & 4 dmg to attacker
                    if mode == 1 and event == "attack_unit":
                        du = ctx.get("defender")
                        if du is not None:
                            has_n = any(0 <= _a < BOARD_SLOTS and dp.board[_a] is not None and dp.board[_a].deff > 0 for _a in (du.slot - 1, du.slot + 1))
                            if not has_n:
                                u.hidden_stance_mode = 0
                                fired = True
                                pref_s = next((_a for _a in (du.slot - 1, du.slot + 1) if 0 <= _a < BOARD_SLOTS and dp.board[_a] is None and dp.lane_locked_turns[_a] <= 0), None)
                                if not self._hs_summon_from_deck(defender_side, 1, 2, slot_pref=pref_s):
                                    self._draw_card(defender_side, check_deckout=False)
                                du.apply_perm_buff(0, 3)
                    elif mode == 2 and event == "attack_unit":
                        du = ctx.get("defender")
                        att = ctx.get("attacker")
                        if du is not None:
                            adjs = [dp.board[_a] for _a in (du.slot - 1, du.slot + 1) if 0 <= _a < BOARD_SLOTS and dp.board[_a] is not None and dp.board[_a].deff > 0]
                            if adjs:
                                u.hidden_stance_mode = 0
                                fired = True
                                for _al in [du] + adjs:
                                    _al.apply_perm_buff(0 if _al.is_barrier else 2, 2)
                                if att is not None and att.deff > 0:
                                    self._damage_unit(1 - defender_side, att, 4, source_side=defender_side)

                elif sid == 162:
                    # #627 (T2) A: First enemy AoE on your board -> deck-summon T1-T2 (fallback draw 1) & surviving allies +3 perm DEF
                    # B: 0 enemy AoE at EOT -> deck-summon T1 (or all allies +2/+1 perm if full/none) & draw 1
                    if mode == 1 and event == "ally_aoe_dmg":
                        u.hidden_stance_mode = 0
                        fired = True
                        if not self._hs_summon_from_deck(defender_side, 1, 2):
                            self._draw_card(defender_side, check_deckout=False)
                        for a in dp.board_units():
                            if a.deff > 0:
                                a.apply_perm_buff(0, 3)
                    elif mode == 2 and event == "opp_end_turn" and not dp.hs_opp_aoe_dmg_turn:
                        u.hidden_stance_mode = 0
                        fired = True
                        if not self._hs_summon_from_deck(defender_side, 1, 1):
                            for a in dp.board_units():
                                if a.deff > 0:
                                    a.apply_perm_buff(0 if a.is_barrier else 2, 1)
                        self._draw_card(defender_side, check_deckout=False)

                elif sid == 163:
                    # #810 (T3) A: Snapshotted weakest ally dies during opp turn -> deck-summon T1-T3 & all other allies +2/+2 perm (DEF only on barriers)
                    # B: Snapshotted weakest ally survives -> sacrifice weakest other ally (normal death), then deck-summon strongest T2-T4 with Haste (else self +4/+4)
                    if mode == 1 and event == "ally_died" and ctx.get("dead_unit") is dp.hs_weakest_ally_start_ref:
                        u.hidden_stance_mode = 0
                        fired = True
                        self._hs_summon_from_deck(defender_side, 1, 3)
                        for a in dp.board_units():
                            if a.deff > 0:
                                a.apply_perm_buff(0 if a.is_barrier else 2, 2)
                    elif mode == 2 and event == "opp_end_turn" and not dp.hs_weakest_ally_died_turn:
                        u.hidden_stance_mode = 0
                        fired = True
                        others = [a for a in dp.board_units() if a is not u and a.deff > 0]
                        if others:
                            sac_u = min(others, key=lambda x: (x.deff, x.slot))
                            self._damage_unit(defender_side, sac_u, max(sac_u.deff, sac_u.max_def, 999), source_side=-1)
                            self._hs_summon_from_deck(defender_side, 2, 4, haste=True)
                        else:
                            u.apply_perm_buff(4, 4)

                elif sid == 164:
                    # #692 (T4) A: EOT >=4 living allies -> non-barrier allies +3 perm ATK & min(24, 4 * living_allies) face dmg
                    # B: EOT <=3 living allies -> deck-summon up to 2 T1-T3 (draw 1 for each unsummoned)
                    if mode == 1 and event == "opp_end_turn" and dp.board_count() >= 4:
                        u.hidden_stance_mode = 0
                        fired = True
                        cnt_a = dp.board_count()
                        for a in dp.board_units():
                            if a.deff > 0 and not a.is_barrier:
                                a.apply_perm_buff(3, 0)
                        self._damage_commander(1 - defender_side, min(24, cnt_a * 4), source_side=defender_side)
                    elif mode == 2 and event == "opp_end_turn" and dp.board_count() <= 3:
                        u.hidden_stance_mode = 0
                        fired = True
                        for _ in range(2):
                            if not self._hs_summon_from_deck(defender_side, 1, 3):
                                self._draw_card(defender_side, check_deckout=False)

                elif sid == 165:
                    # #1410 (T5) A: EOT >=2 living allies share a tribe (largest count, tie-break lowest tribe_id) -> all allies of that tribe +4/+4 perm & deck-summon T1-T4 (prefer tribe)
                    # B: No shared tribe -> deck-summon strongest T1-T4 FIRST, then tutor 2 remaining monsters from deck to hand (-1m)
                    if mode == 1 and event == "opp_end_turn":
                        tr_cnt: Dict[int, int] = {}
                        for a in dp.board_units():
                            if a.deff > 0 and a.tribe >= 0:
                                tr_cnt[a.tribe] = tr_cnt.get(a.tribe, 0) + 1
                        valid_tr = [(cnt, -tid, tid) for tid, cnt in tr_cnt.items() if cnt >= 2]
                        if valid_tr:
                            u.hidden_stance_mode = 0
                            fired = True
                            best_tid = max(valid_tr)[2]
                            for a in dp.board_units():
                                if a.deff > 0 and a.tribe == best_tid:
                                    a.apply_perm_buff(0 if a.is_barrier else 4, 4)
                            self._hs_summon_from_deck(defender_side, 1, 4, prefer_tribe=best_tid)
                    elif mode == 2 and event == "opp_end_turn":
                        tr_cnt2: Dict[int, int] = {}
                        for a in dp.board_units():
                            if a.deff > 0 and a.tribe >= 0:
                                tr_cnt2[a.tribe] = tr_cnt2.get(a.tribe, 0) + 1
                        if not any(cnt >= 2 for cnt in tr_cnt2.values()):
                            u.hidden_stance_mode = 0
                            fired = True
                            self._hs_summon_from_deck(defender_side, 1, 4)
                            pulled = 0
                            for idx_d in range(len(dp.deck) - 1, -1, -1):
                                if pulled >= 2 or len(dp.hand) >= dp.hand_limit():
                                    break
                                if self.db.get(dp.deck[idx_d]).type == "monster":
                                    mcid = dp.deck.pop(idx_d)
                                    dp.add_to_hand(mcid, cost_mod=-1)
                                    pulled += 1

                elif sid == 166:
                    # #1151 (T6) A: Opp attacks 2nd distinct ally in same turn -> deck-summon T2-T5, all allies +3/+3 perm (DEF only on barriers) & 10 dmg to 2nd attacker
                    # B: Opp attacked <=1 distinct ally at EOT -> sacrifice weakest other ally (normal death), remaining allies +5/+3 perm & Double Strike to strongest remaining non-barrier (incl. self); if 0 other allies -> self +5/+5 & deck-summon T1-T4
                    if mode == 1 and event == "attack_unit" and len(dp.hs_attacked_allies_set) >= 2:
                        u.hidden_stance_mode = 0
                        fired = True
                        self._hs_summon_from_deck(defender_side, 2, 5)
                        for a in dp.board_units():
                            if a.deff > 0:
                                a.apply_perm_buff(0 if a.is_barrier else 3, 3)
                        att = ctx.get("attacker")
                        if att is not None and att.deff > 0:
                            self._damage_unit(1 - defender_side, att, 10, source_side=defender_side)
                    elif mode == 2 and event == "opp_end_turn" and len(dp.hs_attacked_allies_set) <= 1:
                        u.hidden_stance_mode = 0
                        fired = True
                        others = [a for a in dp.board_units() if a is not u and a.deff > 0]
                        if others:
                            sac_u = min(others, key=lambda x: (x.deff, x.slot))
                            self._damage_unit(defender_side, sac_u, max(sac_u.deff, sac_u.max_def, 999), source_side=-1)
                            rem = [a for a in dp.board_units() if a.deff > 0]
                            for a in rem:
                                a.apply_perm_buff(0 if a.is_barrier else 5, 3)
                            nb_rem = [a for a in rem if not a.is_barrier]
                            if nb_rem:
                                top_nb = max(nb_rem, key=lambda x: (x.tier, x.atk, -x.slot))
                                top_nb.double_strike_temp = True
                        else:
                            u.apply_perm_buff(5, 5)
                            self._hs_summon_from_deck(defender_side, 1, 4)

                elif sid == 167:
                    # #560 (T7) A: 2nd ally death during opp turn -> deck-summon 2 strongest T1-T6 + 18 AoE enemies & 18 face dmg
                    # B: 0-1 ally deaths at EOT -> deck-summon up to 2 T1-T5 FIRST, then all allies +4/+4 perm (DEF only on barriers) & min(30, 5 * living_allies) face dmg
                    if mode == 1 and event == "ally_died" and dp.hs_ally_deaths_opp_turn >= 2:
                        u.hidden_stance_mode = 0
                        fired = True
                        for _ in range(2):
                            self._hs_summon_from_deck(defender_side, 1, 6)
                        for eu in list(ap.board_units()):
                            if not eu.is_spy and eu.deff > 0:
                                self._damage_unit(1 - defender_side, eu, 18, source_side=defender_side, is_aoe=True)
                        self._damage_commander(1 - defender_side, 18, source_side=defender_side)
                    elif mode == 2 and event == "opp_end_turn" and dp.hs_ally_deaths_opp_turn <= 1:
                        u.hidden_stance_mode = 0
                        fired = True
                        for _ in range(2):
                            self._hs_summon_from_deck(defender_side, 1, 5)
                        for a in dp.board_units():
                            if a.deff > 0:
                                a.apply_perm_buff(0 if a.is_barrier else 4, 4)

                        self._damage_commander(1 - defender_side, min(30, dp.board_count() * 5), source_side=defender_side)

                elif sid == 168:
                    # #1124 (T3 Bar) A: All existing adjacent slots occupied by living allies -> adjacent allies +4/+4 perm (DEF only on barriers) & 8 dmg strongest enemy
                    # B: >=1 adjacent slot empty -> deck-summon T1-T3 into first empty adjacent slot & grant it +3 perm DEF (fallback: draw 1)
                    if mode == 1 and event == "opp_end_turn":
                        adj_idx = [_a for _a in (u.slot - 1, u.slot + 1) if 0 <= _a < BOARD_SLOTS]
                        if adj_idx and all(dp.board[_a] is not None and dp.board[_a].deff > 0 for _a in adj_idx):
                            u.hidden_stance_mode = 0
                            fired = True
                            for _a in adj_idx:
                                al = dp.board[_a]
                                al.apply_perm_buff(0 if al.is_barrier else 4, 4)
                            cand = [eu for eu in ap.board_units() if not eu.is_spy and eu.deff > 0]
                            if cand:
                                tgt = max(cand, key=lambda x: (x.tier, x.atk, -x.slot))
                                self._damage_unit(1 - defender_side, tgt, 8, source_side=defender_side)
                    elif mode == 2 and event == "opp_end_turn":
                        adj_emp = [_a for _a in (u.slot - 1, u.slot + 1) if 0 <= _a < BOARD_SLOTS and dp.board[_a] is None and dp.lane_locked_turns[_a] <= 0]
                        if adj_emp:
                            u.hidden_stance_mode = 0
                            fired = True
                            su168 = self._hs_summon_from_deck(defender_side, 1, 3, slot_pref=adj_emp[0], strict_slot=True)
                            if su168 is not None:
                                su168.apply_perm_buff(0, 3)
                            else:
                                self._draw_card(defender_side, check_deckout=False)

                elif sid == 169:
                    # #1054 (T5 Bar) A: First opp summon -> deck-summon strongest T1..min(4, opp.tier) & all allies +2/+2 perm (DEF only on barriers)
                    # B: 0 opp summons at EOT -> deck-summon up to 2 T1-T3 (draw 1 at -1m for each unsummoned)
                    if mode == 1 and event == "summon_unit":
                        su = ctx.get("unit")
                        u.hidden_stance_mode = 0
                        fired = True
                        cap_t = min(4, max(1, int(su.tier) if su is not None else 4))
                        self._hs_summon_from_deck(defender_side, 1, cap_t)
                        for a in dp.board_units():
                            if a.deff > 0:
                                a.apply_perm_buff(0 if a.is_barrier else 2, 2)
                    elif mode == 2 and event == "opp_end_turn" and not dp.hs_opp_summoned_turn:
                        u.hidden_stance_mode = 0
                        fired = True
                        for _ in range(2):
                            if not self._hs_summon_from_deck(defender_side, 1, 3):
                                if dp.deck and len(dp.hand) < dp.hand_limit():
                                    dc = dp.deck.pop()
                                    dp.add_to_hand(dc, cost_mod=-1)

                elif sid == 170:
                    # #970 (T7 Bar) A: Opp plays 3rd real card in same turn -> deck-summon strongest T1-T6, all allies +4/+4 perm (DEF only on barriers) & 16 dmg strongest enemy
                    # B: Opp played 0-2 real cards at EOT -> deck-summon up to 2 T1-T4 (draw 1 -1m per unsummoned), Freeze top 2 non-barrier enemies (dur=2) & draw 2 (-1m)
                    if mode == 1 and event in ("summon_unit", "spell_cast", "special_card") and dp.hs_opp_cards_played_turn >= 3:
                        u.hidden_stance_mode = 0
                        fired = True
                        self._hs_summon_from_deck(defender_side, 1, 6)
                        for a in dp.board_units():
                            if a.deff > 0:
                                a.apply_perm_buff(0 if a.is_barrier else 4, 4)

                        cand = [eu for eu in ap.board_units() if not eu.is_spy and eu.deff > 0]
                        if cand:
                            tgt = max(cand, key=lambda x: (x.tier, x.atk, -x.slot))
                            self._damage_unit(1 - defender_side, tgt, 16, source_side=defender_side)
                    elif mode == 2 and event == "opp_end_turn" and dp.hs_opp_cards_played_turn <= 2:
                        u.hidden_stance_mode = 0
                        fired = True
                        extra_dr = 2
                        for _ in range(2):
                            if not self._hs_summon_from_deck(defender_side, 1, 4):
                                extra_dr += 1
                        top2_nb = sorted([eu for eu in ap.board_units() if not eu.is_spy and not eu.is_barrier and eu.deff > 0], key=lambda x: (x.tier, x.atk, -x.slot), reverse=True)[:2]
                        for eu in top2_nb:
                            self._apply_status(1 - defender_side, eu, "freeze", 2, source_side=defender_side)
                        for _ in range(extra_dr):
                            if dp.deck and len(dp.hand) < dp.hand_limit():
                                dc = dp.deck.pop()
                                dp.add_to_hand(dc, cost_mod=-1)

                # ===== V5.0 REAPER A/B STANCES (171..180) =====
                elif sid == 171:
                    # #1018 (T1) A: Self dies on opp turn -> recover latest T1-T2 monster from own grave (-1m) BEFORE entombing top monster from deck
                    # B: Self alive at EOT -> revive latest T1 from own grave (fallback: entomb top monster from deck & self +2 perm ATK)
                    if mode == 1 and event == "self_died_hs" and ctx.get("dead_unit") is u:
                        u.hidden_stance_mode = 0
                        fired = True
                        self._hs_recover_from_grave(defender_side, want_type="monster", min_t=1, max_t=2, latest=True, cost_mod=-1)
                        self._hs_entomb_top_from_deck(defender_side)
                    elif mode == 2 and event == "opp_end_turn" and u.deff > 0:
                        u.hidden_stance_mode = 0
                        fired = True
                        if self._hs_revive_from_grave(defender_side, defender_side, 1, 1, latest=True) is None:
                            self._hs_entomb_top_from_deck(defender_side)
                            u.apply_perm_buff(2, 0)

                elif sid == 172:
                    # #1112 (T2) A: EOT opp graveyard grew during their turn (real cards entered) -> revive highest T1-T2 from opp grave (fallback 1: latest own spell; fallback 2: 8 face dmg)
                    # B: EOT opp graveyard did NOT grow -> pay full 8 HP (requires hp > 8) -> self +4 perm ATK, Leech 25% & entomb top deck monster
                    if mode == 1 and event == "opp_end_turn" and len(ap.graveyard) > dp.hs_opp_grave_start_len:
                        u.hidden_stance_mode = 0
                        fired = True
                        if self._hs_revive_from_grave(defender_side, 1 - defender_side, 1, 2, latest=False) is None:
                            if not self._hs_recover_from_grave(defender_side, want_type="spell", latest=True, cost_mod=0):
                                self._damage_commander(1 - defender_side, 8, source_side=defender_side)
                    elif mode == 2 and event == "opp_end_turn" and len(ap.graveyard) <= dp.hs_opp_grave_start_len:
                        if dp.hp > 8:
                            u.hidden_stance_mode = 0
                            fired = True
                            dp.hp -= 8
                            u.apply_perm_buff(4, 0)
                            u.grant_leech(25)
                            self._hs_entomb_top_from_deck(defender_side)

                elif sid == 173:
                    # #893 (T3) A: First other ally dies on opp turn -> revive highest T1-T3 from own grave & 8 dmg to killer (or strongest enemy)
                    # B: 0 other allies died at EOT -> sacrifice weakest other ally (normal death; or pay full 10 HP if none) -> Freeze strongest non-barrier enemy (dur=2) & recover highest monster from own grave (-2m)
                    if mode == 1 and event == "ally_died" and ctx.get("dead_unit") is not u:
                        u.hidden_stance_mode = 0
                        fired = True
                        self._hs_revive_from_grave(defender_side, defender_side, 1, 3, latest=False)
                        kl = ctx.get("killer")
                        if kl is not None and kl.owner != defender_side and kl.deff > 0:
                            self._damage_unit(1 - defender_side, kl, 8, source_side=defender_side)
                        else:
                            cand = [eu for eu in ap.board_units() if not eu.is_spy and eu.deff > 0]
                            if cand:
                                tgt = max(cand, key=lambda x: (x.tier, x.atk, -x.slot))
                                self._damage_unit(1 - defender_side, tgt, 8, source_side=defender_side)
                    elif mode == 2 and event == "opp_end_turn" and not dp.hs_ally_died_opp_turn:
                        others = [a for a in dp.board_units() if a is not u and a.deff > 0]
                        can_pay = bool(others) or (dp.hp > 10)
                        if can_pay:
                            u.hidden_stance_mode = 0
                            fired = True
                            if others:
                                sac_u = min(others, key=lambda x: (x.deff, x.slot))
                                self._damage_unit(defender_side, sac_u, max(sac_u.deff, sac_u.max_def, 999), source_side=-1)
                            else:
                                dp.hp -= 10
                            nb_e = [eu for eu in ap.board_units() if not eu.is_spy and not eu.is_barrier and eu.deff > 0]
                            if nb_e:
                                top_nb = max(nb_e, key=lambda x: (x.tier, x.atk, -x.slot))
                                self._apply_status(1 - defender_side, top_nb, "freeze", 2, source_side=defender_side)
                            self._hs_recover_from_grave(defender_side, want_type="monster", min_t=1, max_t=7, latest=False, cost_mod=-2)

                elif sid == 174:
                    # #1315 (T4) A: Actual face dmg taken >= 12 -> revive highest T1-T4 from own grave with Haste, heal +15 HP & 12 face dmg
                    # B: EOT face dmg < 12 -> pay full 12 HP -> self +6 perm ATK & 14 dmg strongest enemy; if that hit kills real enemy, revive it from opp grave to own board
                    if mode == 1 and event == "face_dmg_taken" and dp.hs_face_dmg_taken_turn >= 12:
                        u.hidden_stance_mode = 0
                        fired = True
                        self._hs_revive_from_grave(defender_side, defender_side, 1, 4, latest=False, haste=True)
                        self._heal_commander_with_hooks(defender_side, 15)
                        self._damage_commander(1 - defender_side, 12, source_side=defender_side)
                    elif mode == 2 and event == "opp_end_turn" and dp.hs_face_dmg_taken_turn < 12:
                        if dp.hp > 12:
                            u.hidden_stance_mode = 0
                            fired = True
                            dp.hp -= 12
                            u.apply_perm_buff(6, 0)
                            cand = [eu for eu in ap.board_units() if not eu.is_spy and eu.deff > 0]
                            if cand:
                                tgt = max(cand, key=lambda x: (x.tier, x.atk, -x.slot))
                                t_cid = int(tgt.card_id)
                                self._damage_unit(1 - defender_side, tgt, 14, source_side=defender_side)
                                if tgt.deff <= 0 and t_cid > 0:
                                    self._hs_revive_specific_from_grave(defender_side, 1 - defender_side, t_cid)

                elif sid == 175:
                    # #536 (T5) A: Opp casts Spell -> recover latest spell from own grave (-2m), 8 AoE enemies & entomb top deck monster
                    # B: 0 opp spells at EOT -> ONLY if valid T1-T5 exists in own grave AND slot open (or freed by sac): sac weakest other (or pay 15 HP) -> revive highest pre-existing T1-T5 with +3/+3 perm
                    if mode == 1 and event == "spell_cast":
                        u.hidden_stance_mode = 0
                        fired = True
                        self._hs_recover_from_grave(defender_side, want_type="spell", latest=True, cost_mod=-2)
                        for eu in list(ap.board_units()):
                            if not eu.is_spy and eu.deff > 0:
                                self._damage_unit(1 - defender_side, eu, 8, source_side=defender_side, is_aoe=True)
                        self._hs_entomb_top_from_deck(defender_side)
                    elif mode == 2 and event == "opp_end_turn" and ap.spells_played_turn == 0:
                        pre_cands = [cid for cid in dp.graveyard if self.db.get(cid).type == "monster" and 1 <= int(self.db.get(cid).tier) <= 5]
                        others = [a for a in dp.board_units() if a is not u and a.deff > 0]
                        has_space = bool(dp.empty_slots()) or bool(others)
                        if pre_cands and has_space and (bool(others) or dp.hp > 15):
                            u.hidden_stance_mode = 0
                            fired = True
                            pick_cid = max(pre_cands, key=lambda cid: (int(self.db.get(cid).tier), int(self.db.get(cid).atk), -int(cid)))
                            if others:
                                sac_u = min(others, key=lambda x: (x.deff, x.slot))
                                self._damage_unit(defender_side, sac_u, max(sac_u.deff, sac_u.max_def, 999), source_side=-1)
                            else:
                                dp.hp -= 15
                            rev = self._hs_revive_specific_from_grave(defender_side, defender_side, pick_cid)
                            if rev is not None:
                                rev.apply_perm_buff(0 if rev.is_barrier else 3, 3)

                elif sid == 176:
                    # #838 (T6) A: EOT >=1 damaged enemy -> execute weakest damaged enemy (natural death); if dies, heal +20 HP (even if token) & revive it from opp grave if real
                    # B: EOT 0 damaged enemies -> pay full 15 HP -> revive highest T1-T6 from own grave & 16 dmg strongest enemy (or face)
                    if mode == 1 and event == "opp_end_turn":
                        dmged = [eu for eu in ap.board_units() if not eu.is_spy and eu.deff > 0 and eu.deff < eu.max_def]
                        if dmged:
                            u.hidden_stance_mode = 0
                            fired = True
                            tgt = min(dmged, key=lambda x: (x.deff, x.slot))
                            t_cid = int(tgt.card_id)
                            self._damage_unit(1 - defender_side, tgt, max(tgt.deff, tgt.max_def, 999), source_side=defender_side)
                            if tgt.deff <= 0:
                                self._heal_commander_with_hooks(defender_side, 20)
                                if t_cid > 0:
                                    self._hs_revive_specific_from_grave(defender_side, 1 - defender_side, t_cid)
                    elif mode == 2 and event == "opp_end_turn":
                        dmged = [eu for eu in ap.board_units() if not eu.is_spy and eu.deff > 0 and eu.deff < eu.max_def]
                        if not dmged and dp.hp > 15:
                            u.hidden_stance_mode = 0
                            fired = True
                            dp.hp -= 15
                            self._hs_revive_from_grave(defender_side, defender_side, 1, 6, latest=False)
                            cand = [eu for eu in ap.board_units() if not eu.is_spy and eu.deff > 0]
                            if cand:
                                tgt = max(cand, key=lambda x: (x.tier, x.atk, -x.slot))
                                self._damage_unit(1 - defender_side, tgt, 16, source_side=defender_side)
                            else:
                                self._damage_commander(1 - defender_side, 16, source_side=defender_side)

                elif sid == 177:
                    # #667 (T7) A: Combat attack on this monster -> execute attacker (natural death), heal +30 HP & revive highest T1-T6 from own grave
                    # B: 0 combat attacks on this monster at EOT -> pay full 20 HP -> revive up to 2 highest T1-T7 from own grave & 18 face dmg
                    if mode == 1 and event == "attack_unit" and ctx.get("defender") is u:
                        u.hidden_stance_mode = 0
                        fired = True
                        att = ctx.get("attacker")
                        if att is not None and att.deff > 0:
                            self._damage_unit(1 - defender_side, att, max(att.deff, att.max_def, 999), source_side=defender_side)
                        self._heal_commander_with_hooks(defender_side, 30)
                        self._hs_revive_from_grave(defender_side, defender_side, 1, 6, latest=False)
                    elif mode == 2 and event == "opp_end_turn" and not u.hs_attacked_this_opp_turn:
                        if dp.hp > 20:
                            u.hidden_stance_mode = 0
                            fired = True
                            dp.hp -= 20
                            for _ in range(2):
                                self._hs_revive_from_grave(defender_side, defender_side, 1, 7, latest=False)
                            self._damage_commander(1 - defender_side, 18, source_side=defender_side)

                elif sid == 178:
                    # #1215 (T3 Bar) A: Self dies on opp turn -> revive highest T1-T4 from own grave (pref dead slot) & heal +15 HP
                    # B: Self alive at EOT -> recover latest monster from own grave (-1m) BEFORE entombing top deck monster
                    if mode == 1 and event == "self_died_hs" and ctx.get("dead_unit") is u:
                        u.hidden_stance_mode = 0
                        fired = True
                        self._hs_revive_from_grave(defender_side, defender_side, 1, 4, latest=False, slot_pref=u.slot)
                        self._heal_commander_with_hooks(defender_side, 15)
                    elif mode == 2 and event == "opp_end_turn" and u.deff > 0:
                        u.hidden_stance_mode = 0
                        fired = True
                        self._hs_recover_from_grave(defender_side, want_type="monster", min_t=1, max_t=7, latest=True, cost_mod=-1)
                        self._hs_entomb_top_from_deck(defender_side)

                elif sid == 179:
                    # #1154 (T5 Bar) A: Opp Aether Sac or hand discard -> revive highest T1-T5 from opp grave (fallback: 16 face dmg & heal +16 HP)
                    # B: 0 sac/discard at EOT -> pay full 14 HP -> revive highest T1-T5 from own grave FIRST, then all allies +3 perm DEF
                    if mode == 1 and event == "aether_sac":
                        u.hidden_stance_mode = 0
                        fired = True
                        if self._hs_revive_from_grave(defender_side, 1 - defender_side, 1, 5, latest=False) is None:
                            self._damage_commander(1 - defender_side, 16, source_side=defender_side)
                            self._heal_commander_with_hooks(defender_side, 16)
                    elif mode == 2 and event == "opp_end_turn" and not dp.hs_opp_sac_or_discard_turn:
                        if dp.hp > 14:
                            u.hidden_stance_mode = 0
                            fired = True
                            dp.hp -= 14
                            self._hs_revive_from_grave(defender_side, defender_side, 1, 5, latest=False)
                            for a in dp.board_units():
                                if a.deff > 0:
                                    a.apply_perm_buff(0, 3)

                elif sid == 180:
                    # #1068 (T7 Bar) A: EOT opp.hp > own.hp -> 25 face dmg, heal +25 HP & revive up to 2 highest T1-T7 from own grave
                    # B: EOT opp.hp <= own.hp -> execute strongest enemy (natural death), then revive highest T1-T7 from opp grave (incl. executed enemy if real & died)
                    if mode == 1 and event == "opp_end_turn" and ap.hp > dp.hp:
                        u.hidden_stance_mode = 0
                        fired = True
                        self._damage_commander(1 - defender_side, 25, source_side=defender_side)
                        self._heal_commander_with_hooks(defender_side, 25)
                        for _ in range(2):
                            self._hs_revive_from_grave(defender_side, defender_side, 1, 7, latest=False)
                    elif mode == 2 and event == "opp_end_turn" and ap.hp <= dp.hp:
                        u.hidden_stance_mode = 0
                        fired = True
                        cand = [eu for eu in ap.board_units() if not eu.is_spy and eu.deff > 0]
                        if cand:
                            tgt = max(cand, key=lambda x: (x.tier, x.atk, -x.slot))
                            self._damage_unit(1 - defender_side, tgt, max(tgt.deff, tgt.max_def, 999), source_side=defender_side)
                        self._hs_revive_from_grave(defender_side, 1 - defender_side, 1, 7, latest=False)

                # ===== V5.0 TACTICIAN A/B STANCES (181..190) =====
                elif sid == 181:
                    # #528 (T1) A: Opp attacks active-skill ally -> ally +4 perm DEF & status-immune until end of your next turn + 4 dmg attacker
                    # B: 0 attacks on active-skill allies at EOT -> strongest active-skill ally (or self) +3 perm ATK & first skill next turn -1 Mana
                    if mode == 1 and event == "attack_unit":
                        du = ctx.get("defender")
                        att = ctx.get("attacker")
                        if du is not None and self._hs_unit_has_active_skill(du):
                            u.hidden_stance_mode = 0
                            fired = True
                            du.apply_perm_buff(0, 4)
                            du.status_immune_turns = max(getattr(du, "status_immune_turns", 0), 1)
                            if att is not None and att.deff > 0:
                                self._damage_unit(1 - defender_side, att, 4, source_side=defender_side)
                    elif mode == 2 and event == "opp_end_turn" and not dp.hs_opp_attacked_skill_ally_turn:
                        u.hidden_stance_mode = 0
                        fired = True
                        sk_a = [a for a in dp.board_units() if a.deff > 0 and self._hs_unit_has_active_skill(a)]
                        tgt_a = max(sk_a, key=lambda x: (x.tier, x.atk, -x.slot)) if sk_a else u
                        if tgt_a is not None and tgt_a.deff > 0 and not tgt_a.is_barrier:
                            tgt_a.apply_perm_buff(3, 0)
                        dp.next_skill_disc_1t = max(dp.next_skill_disc_1t, 1)

                elif sid == 182:
                    # #1177 (T2) A: First opp Active Skill -> lock that unit's skills through next turn (dur=2, current skill completes), 6 dmg to it & +1 temp Mana next turn
                    # B: 0 opp Active Skills at EOT -> tutor first active-skill monster from deck (or regular draw) & self +3/+3 perm
                    if mode == 1 and event == "active_skill":
                        u.hidden_stance_mode = 0
                        fired = True
                        cs_u = ctx.get("caster")
                        if cs_u is not None and cs_u.deff > 0:
                            if not (cs_u.status_immune or cs_u.status_immune_turns > 0):
                                cs_u.skill_locked_turns = max(cs_u.skill_locked_turns, 2)
                            self._damage_unit(1 - defender_side, cs_u, 6, source_side=defender_side)
                        dp.cov_mana_bank_next = min(7, dp.cov_mana_bank_next + 1)
                    elif mode == 2 and event == "opp_end_turn" and not dp.hs_opp_used_skill_turn:
                        u.hidden_stance_mode = 0
                        fired = True
                        if not self._hs_tutor_skill_monster(defender_side, 1, 7, cost_mod=0):
                            self._draw_card(defender_side, check_deckout=False)
                        u.apply_perm_buff(3, 3)

                elif sid == 183:
                    # #1157 (T3) A: Opp attacks with active-skill monster -> Silence attacker (dur=2, hit completes), 8 dmg & strongest active-skill ally (or self) +3/+3 perm
                    # B: 0 attacks by opp active-skill monsters at EOT -> all active-skill allies +2/+2 perm (or self +4/+2) & 6 dmg strongest enemy (or face)
                    if mode == 1 and event in ("attack_unit", "attack_face"):
                        att = ctx.get("attacker")
                        if att is not None and self._hs_unit_has_active_skill(att):
                            u.hidden_stance_mode = 0
                            fired = True
                            self._apply_status(1 - defender_side, att, "silence", 2, source_side=defender_side)
                            self._damage_unit(1 - defender_side, att, 8, source_side=defender_side)
                            sk_a = [a for a in dp.board_units() if a.deff > 0 and self._hs_unit_has_active_skill(a)]
                            tgt_a = max(sk_a, key=lambda x: (x.tier, x.atk, -x.slot)) if sk_a else u
                            if tgt_a is not None and tgt_a.deff > 0:
                                tgt_a.apply_perm_buff(0 if tgt_a.is_barrier else 3, 3)
                    elif mode == 2 and event == "opp_end_turn" and not dp.hs_opp_skill_attacker_turn:
                        u.hidden_stance_mode = 0
                        fired = True
                        sk_a = [a for a in dp.board_units() if a.deff > 0 and self._hs_unit_has_active_skill(a)]
                        if sk_a:
                            for a in sk_a:
                                a.apply_perm_buff(0 if a.is_barrier else 2, 2)
                        else:
                            u.apply_perm_buff(4, 2)
                        cand = [eu for eu in ap.board_units() if not eu.is_spy and eu.deff > 0]
                        if cand:
                            tgt = max(cand, key=lambda x: (x.tier, x.atk, -x.slot))
                            self._damage_unit(1 - defender_side, tgt, 6, source_side=defender_side)
                        else:
                            self._damage_commander(1 - defender_side, 6, source_side=defender_side)

                elif sid == 184:
                    # #914 (T4) A: EOT enemy in outer slots (0 or 5) -> 10 dmg & Freeze (dur=2) each + own center allies (2,3) +3/+3 perm (DEF only on barriers)
                    # B: EOT outer slots (0 & 5) empty -> lock slot 0 (pref) for next turn (dur=2) & 8 dmg to each interior enemy (1..4)
                    if mode == 1 and event == "opp_end_turn":
                        outer_e = [ap.board[s] for s in (0, 5) if ap.board[s] is not None and not ap.board[s].is_spy and ap.board[s].deff > 0]
                        if outer_e:
                            u.hidden_stance_mode = 0
                            fired = True
                            for eu in outer_e:
                                self._damage_unit(1 - defender_side, eu, 10, source_side=defender_side, is_aoe=True)
                                if eu.deff > 0:
                                    self._apply_status(1 - defender_side, eu, "freeze", 2, source_side=defender_side)
                            for s_c in (2, 3):
                                ca = dp.board[s_c]
                                if ca is not None and ca.deff > 0:
                                    ca.apply_perm_buff(0 if ca.is_barrier else 3, 3)
                    elif mode == 2 and event == "opp_end_turn":
                        outer_e = [ap.board[s] for s in (0, 5) if ap.board[s] is not None and not ap.board[s].is_spy and ap.board[s].deff > 0]
                        if not outer_e:
                            u.hidden_stance_mode = 0
                            fired = True
                            ap.lane_locked_turns[0] = max(ap.lane_locked_turns[0], 2)
                            for s_i in (1, 2, 3, 4):
                                eu = ap.board[s_i]
                                if eu is not None and not eu.is_spy and eu.deff > 0:
                                    self._damage_unit(1 - defender_side, eu, 8, source_side=defender_side, is_aoe=True)

                elif sid == 185:
                    # #1036 (T5) A: Opp spends >=4 Mana in turn -> next turn your active skills +4 power & -1 cost (min 1 on >=2 cost) + 10 dmg strongest enemy
                    # B: Opp spends <=3 Mana at EOT -> strongest active-skill ally gets double-skill next turn (cap 2 total) & all active-skill allies +4/+2 perm
                    if mode == 1 and event in ("summon_unit", "spell_cast", "active_skill", "special_card") and ap.mana_spent_this_turn >= 4:
                        u.hidden_stance_mode = 0
                        fired = True
                        dp.hs_next_skill_bonus += 4
                        dp.hs_next_skill_disc = max(dp.hs_next_skill_disc, 1)
                        cand = [eu for eu in ap.board_units() if not eu.is_spy and eu.deff > 0]
                        if cand:
                            tgt = max(cand, key=lambda x: (x.tier, x.atk, -x.slot))
                            self._damage_unit(1 - defender_side, tgt, 10, source_side=defender_side)
                    elif mode == 2 and event == "opp_end_turn" and ap.mana_spent_this_turn <= 3:
                        u.hidden_stance_mode = 0
                        fired = True
                        sk_a = [a for a in dp.board_units() if a.deff > 0 and self._hs_unit_has_active_skill(a)]
                        if sk_a:
                            top_sk = max(sk_a, key=lambda x: (x.tier, x.atk, -x.slot))
                            top_sk.hs_next_double_skill = True
                            for a in sk_a:
                                a.apply_perm_buff(0 if a.is_barrier else 4, 2)
                        else:
                            u.apply_perm_buff(4, 2)

                elif sid == 186:
                    # #1339 (T6) A: First opp CC on any ally -> Cleanse all allies, all allies +3/+3 perm (DEF only on barriers) & 12 dmg strongest enemy
                    # B: 0 opp CC on allies at EOT -> all active-skill allies +4/+4 perm (or self +4/+4) & +2 temp Mana next turn
                    if mode == 1 and event == "ally_cc":
                        u.hidden_stance_mode = 0
                        fired = True
                        for a in dp.board_units():
                            if a.deff > 0:
                                a.cleanse()
                                a.apply_perm_buff(0 if a.is_barrier else 3, 3)
                        cand = [eu for eu in ap.board_units() if not eu.is_spy and eu.deff > 0]
                        if cand:
                            tgt = max(cand, key=lambda x: (x.tier, x.atk, -x.slot))
                            self._damage_unit(1 - defender_side, tgt, 12, source_side=defender_side)
                    elif mode == 2 and event == "opp_end_turn" and not dp.hs_opp_cc_ally_turn:
                        u.hidden_stance_mode = 0
                        fired = True
                        sk_a = [a for a in dp.board_units() if a.deff > 0 and self._hs_unit_has_active_skill(a)]
                        if sk_a:
                            for a in sk_a:
                                a.apply_perm_buff(0 if a.is_barrier else 4, 4)
                        else:
                            u.apply_perm_buff(4, 4)
                        dp.cov_mana_bank_next = min(7, dp.cov_mana_bank_next + 2)

                elif sid == 187:
                    # #769 (T7) A: Opp attacks + active skills >= 2 -> Silence top 2 non-barrier enemies (dur=2), 14 AoE enemies & +2 temp Mana next turn
                    # B: EOT attacks + active skills <= 1 -> all active-skill allies +6/+6 perm & double-skill next turn (max 2 total) + 18 face dmg
                    if mode == 1 and event in ("attack_unit", "attack_face", "active_skill") and (dp.hs_opp_attacks_turn + dp.hs_opp_skills_turn) >= 2:
                        u.hidden_stance_mode = 0
                        fired = True
                        top2_nb = sorted([eu for eu in ap.board_units() if not eu.is_spy and not eu.is_barrier and eu.deff > 0], key=lambda x: (x.tier, x.atk, -x.slot), reverse=True)[:2]
                        for eu in top2_nb:
                            self._apply_status(1 - defender_side, eu, "silence", 2, source_side=defender_side)
                        for eu in list(ap.board_units()):
                            if not eu.is_spy and eu.deff > 0:
                                self._damage_unit(1 - defender_side, eu, 14, source_side=defender_side, is_aoe=True)
                        dp.cov_mana_bank_next = min(7, dp.cov_mana_bank_next + 2)
                    elif mode == 2 and event == "opp_end_turn" and (dp.hs_opp_attacks_turn + dp.hs_opp_skills_turn) <= 1:
                        u.hidden_stance_mode = 0
                        fired = True
                        for a in dp.board_units():
                            if a.deff > 0 and self._hs_unit_has_active_skill(a):
                                a.apply_perm_buff(0 if a.is_barrier else 6, 6)
                                a.hs_next_double_skill = True
                        self._damage_commander(1 - defender_side, 18, source_side=defender_side)

                elif sid == 188:
                    # #1326 (T3 Bar) A: Opp summons active-skill monster -> lock its skills through next turn (dur=2), 8 dmg to it & draw 1
                    # B: 0 active-skill summons at EOT -> tutor strongest T1-T4 active-skill monster from deck at -1 Mana (fallback: regular draw)
                    if mode == 1 and event == "summon_unit":
                        su = ctx.get("unit")
                        if su is not None and su.deff > 0 and self._hs_unit_has_active_skill(su):
                            u.hidden_stance_mode = 0
                            fired = True
                            if not (su.status_immune or su.status_immune_turns > 0):
                                su.skill_locked_turns = max(su.skill_locked_turns, 2)
                            self._damage_unit(1 - defender_side, su, 8, source_side=defender_side)
                            self._draw_card(defender_side, check_deckout=False)
                    elif mode == 2 and event == "opp_end_turn" and not dp.hs_opp_summoned_skill_turn:
                        u.hidden_stance_mode = 0
                        fired = True
                        if not self._hs_tutor_skill_monster(defender_side, 1, 4, cost_mod=-1):
                            self._draw_card(defender_side, check_deckout=False)

                elif sid == 189:
                    # #1251 (T5 Bar) A: EOT >=2 living active-skill allies -> 4 dmg per active-skill ally (max 20) to all enemies & YOUR active-skill allies +3/+3 perm (DEF only on barriers)
                    # B: EOT <=1 active-skill ally -> deck-summon strongest T1-T4 active-skill monster (fallback: tutor at -2m or draw 1)
                    if mode == 1 and event == "opp_end_turn":
                        sk_a = [a for a in dp.board_units() if a.deff > 0 and self._hs_unit_has_active_skill(a)]
                        if len(sk_a) >= 2:
                            u.hidden_stance_mode = 0
                            fired = True
                            aoe_d = min(20, len(sk_a) * 4)
                            for eu in list(ap.board_units()):
                                if not eu.is_spy and eu.deff > 0:
                                    self._damage_unit(1 - defender_side, eu, aoe_d, source_side=defender_side, is_aoe=True)
                            for a in sk_a:
                                a.apply_perm_buff(0 if a.is_barrier else 3, 3)
                    elif mode == 2 and event == "opp_end_turn":
                        sk_a = [a for a in dp.board_units() if a.deff > 0 and self._hs_unit_has_active_skill(a)]
                        if len(sk_a) <= 1:
                            u.hidden_stance_mode = 0
                            fired = True
                            if self._hs_summon_skill_from_deck(defender_side, 1, 4) is None:
                                if not self._hs_tutor_skill_monster(defender_side, 1, 4, cost_mod=-2):
                                    self._draw_card(defender_side, check_deckout=False)

                elif sid == 190:
                    # #1168 (T7 Bar) A: Opp combines BOTH a Spell AND an Active Skill in same turn (any order) -> Silence all enemies (dur=2), cap your skill costs <= 1 next turn & 18 face dmg
                    # B: EOT without both -> deck-summon up to 2 strongest T1-T4 active-skill monsters (tutor at -2m for any unsummoned) & all allies +4/+4 perm (DEF only on barriers)
                    if mode == 1 and event in ("spell_cast", "active_skill") and ap.spells_played_turn > 0 and dp.hs_opp_used_skill_turn:
                        u.hidden_stance_mode = 0
                        fired = True
                        for eu in list(ap.board_units()):
                            if not eu.is_spy and eu.deff > 0:
                                self._apply_status(1 - defender_side, eu, "silence", 2, source_side=defender_side)
                        dp.hs_next_skill_cap1 = True
                        self._damage_commander(1 - defender_side, 18, source_side=defender_side)
                    elif mode == 2 and event == "opp_end_turn" and not (ap.spells_played_turn > 0 and dp.hs_opp_used_skill_turn):
                        u.hidden_stance_mode = 0
                        fired = True
                        for _ in range(2):
                            if self._hs_summon_skill_from_deck(defender_side, 1, 4) is None:
                                self._hs_tutor_skill_monster(defender_side, 1, 4, cost_mod=-2)
                        for a in dp.board_units():
                            if a.deff > 0:
                                a.apply_perm_buff(0 if a.is_barrier else 4, 4)

                # ===== V5.0 ARCANE A/B STANCES (191..200) =====
                elif sid == 191:
                    # #1118 (T1) A: First opp Damage Spell -> 5 face dmg & +2 Spell Power next turn
                    # B: 0 opp Damage Spells at EOT -> tutor cheapest Spell (fallback: regular draw) & self +2/+2 perm
                    _sk91 = str(ctx.get("spell_kind", "") or "")
                    if mode == 1 and event == "spell_cast" and self._hs_spell_is_damage(_sk91):
                        u.hidden_stance_mode = 0
                        fired = True
                        self._damage_commander(1 - defender_side, 5, source_side=defender_side)
                        dp.hs_next_spell_power += 2
                    elif mode == 2 and event == "opp_end_turn" and not dp.hs_opp_dmg_spell_turn:
                        u.hidden_stance_mode = 0
                        fired = True
                        if not self._hs_tutor_spell(defender_side, 1, 7, cheapest=True, cost_mod=0):
                            self._draw_card(defender_side, check_deckout=False)
                        u.apply_perm_buff(2, 2)

                elif sid == 192:
                    # #978 (T2) A: Opp single-target Spell targeting an ally -> CANCEL spell & target ally +4 perm DEF
                    # B: 0 single-target Spells on allies at EOT -> +3 Spell Power next turn & tutor strongest T1-T3 Spell (fallback: draw 1)
                    _sk92 = str(ctx.get("spell_kind", "") or "")
                    _tu92 = ctx.get("target_unit")
                    if mode == 1 and event == "spell_cast" and _tu92 is not None and not self._hs_spell_is_aoe_or_face(_sk92):
                        u.hidden_stance_mode = 0
                        fired = True
                        cancelled = True
                        if _tu92.deff > 0:
                            _tu92.apply_perm_buff(0, 4)
                    elif mode == 2 and event == "opp_end_turn" and not dp.hs_opp_single_ally_spell_turn:
                        u.hidden_stance_mode = 0
                        fired = True
                        dp.hs_next_spell_power += 3
                        if not self._hs_tutor_spell(defender_side, 1, 3, cheapest=False, cost_mod=0):
                            self._draw_card(defender_side, check_deckout=False)

                elif sid == 193:
                    # #517 (T3) A: Opp casts Spell BEFORE any combat attack -> +1 Spell Tax through opp's next turn (dur=2) & 8 dmg strongest enemy (or face)
                    # B: 0 pre-attack Spells at EOT -> recover latest Spell from grave at -1 Mana (fallback: tutor strongest Spell at -1 Mana) & self +3/+4 perm
                    if mode == 1 and event == "spell_cast" and not dp.hs_opp_any_attack_turn:
                        u.hidden_stance_mode = 0
                        fired = True
                        ap.spell_tax_turns = max(ap.spell_tax_turns, 2)
                        ap.spell_tax_amt = max(ap.spell_tax_amt, 1)
                        cand = [eu for eu in ap.board_units() if not eu.is_spy and eu.deff > 0]
                        if cand:
                            tgt = max(cand, key=lambda x: (x.tier, x.atk, -x.slot))
                            self._damage_unit(1 - defender_side, tgt, 8, source_side=defender_side)
                        else:
                            self._damage_commander(1 - defender_side, 8, source_side=defender_side)
                    elif mode == 2 and event == "opp_end_turn" and not dp.hs_opp_pre_atk_spell_turn:
                        u.hidden_stance_mode = 0
                        fired = True
                        if not self._hs_recover_from_grave(defender_side, "spell", 1, 7, latest=True, cost_mod=-1):
                            self._hs_tutor_spell(defender_side, 1, 7, cheapest=False, cost_mod=-1)
                        u.apply_perm_buff(3, 4)

                elif sid == 194:
                    # #1244 (T4) A: Opp's 2nd Spell in same turn -> CANCEL it, 10 AoE enemies & copy that Spell to your hand at -1 Mana (min 0)
                    # B: <=1 opp Spell at EOT -> Echo next turn (non-stacking) & +3 Spell Power next turn
                    if mode == 1 and event == "spell_cast" and ap.spells_played_turn >= 2:
                        u.hidden_stance_mode = 0
                        fired = True
                        cancelled = True
                        for eu in list(ap.board_units()):
                            if not eu.is_spy and eu.deff > 0:
                                self._damage_unit(1 - defender_side, eu, 10, source_side=defender_side, is_aoe=True)
                        _sc94 = ctx.get("spell_card")
                        if _sc94 is not None and len(dp.hand) < dp.hand_limit():
                            dp.add_to_hand(_sc94.id, cost_mod=-1, is_copied=True)
                    elif mode == 2 and event == "opp_end_turn" and ap.spells_played_turn <= 1:
                        u.hidden_stance_mode = 0
                        fired = True
                        dp.hs_next_echo_spell = True
                        dp.hs_next_spell_power += 3

                elif sid == 195:
                    # #947 (T5) A: First opp Non-Damage Spell -> Freeze top non-barrier enemy (dur=2) & 12 dmg to it (fallback: face) + self & top other ally +4/+4 perm (DEF only on barriers)
                    # B: 0 opp Non-Damage Spells at EOT -> self & top 2 other allies Spell Immune (dur=2) + self +4/+6 perm
                    _sk95 = str(ctx.get("spell_kind", "") or "")
                    if mode == 1 and event == "spell_cast" and not self._hs_spell_is_damage(_sk95):
                        u.hidden_stance_mode = 0
                        fired = True
                        nb_e = [eu for eu in ap.board_units() if not eu.is_spy and not eu.is_barrier and eu.deff > 0]
                        if nb_e:
                            tgt = max(nb_e, key=lambda x: (x.tier, x.atk, -x.slot))
                            self._apply_status(1 - defender_side, tgt, "freeze", 2, source_side=defender_side)
                            self._damage_unit(1 - defender_side, tgt, 12, source_side=defender_side)
                        else:
                            self._damage_commander(1 - defender_side, 12, source_side=defender_side)
                        u.apply_perm_buff(4, 4)
                        oth_a = [a for a in dp.board_units() if a is not u and a.deff > 0]
                        if oth_a:
                            top_o = max(oth_a, key=lambda x: (x.tier, x.atk, -x.slot))
                            top_o.apply_perm_buff(0 if top_o.is_barrier else 4, 4)
                    elif mode == 2 and event == "opp_end_turn" and not dp.hs_opp_non_dmg_spell_turn:
                        u.hidden_stance_mode = 0
                        fired = True
                        u.spell_immune_temp_turns = max(u.spell_immune_temp_turns, 2)
                        u.apply_perm_buff(4, 6)
                        oth2 = sorted([a for a in dp.board_units() if a is not u and a.deff > 0], key=lambda x: (x.tier, x.atk, -x.slot), reverse=True)[:2]
                        for a in oth2:
                            a.spell_immune_temp_turns = max(a.spell_immune_temp_turns, 2)

                elif sid == 196:
                    # #1467 (T6) A: Opp AoE or Direct-Face Spell -> CANCEL it, heal leader +15, 12 AoE enemies & self gains Spell Reflect Shield
                    # B: 0 AoE/Face Spells at EOT -> tutor top 2 Spells at -1 Mana (fallback: regular draw per missing) & +4 Spell Power next turn
                    _sk96 = str(ctx.get("spell_kind", "") or "")
                    if mode == 1 and event == "spell_cast" and self._hs_spell_is_aoe_or_face(_sk96):
                        u.hidden_stance_mode = 0
                        fired = True
                        cancelled = True
                        self._heal_commander_with_hooks(defender_side, 15)
                        for eu in list(ap.board_units()):
                            if not eu.is_spy and eu.deff > 0:
                                self._damage_unit(1 - defender_side, eu, 12, source_side=defender_side, is_aoe=True)
                        u.spell_reflect_shield = True
                    elif mode == 2 and event == "opp_end_turn" and not dp.hs_opp_aoe_or_face_spell_turn:
                        u.hidden_stance_mode = 0
                        fired = True
                        for _ in range(2):
                            if not self._hs_tutor_spell(defender_side, 1, 7, cheapest=False, cost_mod=-1):
                                self._draw_card(defender_side, check_deckout=False)
                        dp.hs_next_spell_power += 4

                elif sid == 197:
                    # #862 (T7) A: Opp's 1st Spell -> CANCEL it, add 0-Mana copy to your hand, +2 Spell Tax (dur=2) & top 3 allies Spell Immune (dur=2)
                    # B: 0 opp Spells at EOT -> Echo next turn, +5 Spell Power next turn & recover strongest Spell from grave (fallback: tutor strongest Spell)
                    if mode == 1 and event == "spell_cast":
                        u.hidden_stance_mode = 0
                        fired = True
                        cancelled = True
                        _sc97 = ctx.get("spell_card")
                        if _sc97 is not None and len(dp.hand) < dp.hand_limit():
                            dp.add_to_hand(_sc97.id, cost_mod=-int(_sc97.mana), is_copied=True)
                        ap.spell_tax_turns = max(ap.spell_tax_turns, 2)
                        ap.spell_tax_amt = max(ap.spell_tax_amt, 2)
                        top3_a = sorted([a for a in dp.board_units() if a.deff > 0], key=lambda x: (x.tier, x.atk, -x.slot), reverse=True)[:3]
                        for a in top3_a:
                            a.spell_immune_temp_turns = max(a.spell_immune_temp_turns, 2)
                    elif mode == 2 and event == "opp_end_turn" and ap.spells_played_turn == 0:
                        u.hidden_stance_mode = 0
                        fired = True
                        dp.hs_next_echo_spell = True
                        dp.hs_next_spell_power += 5
                        if not self._hs_recover_from_grave(defender_side, "spell", 1, 7, latest=False, cost_mod=0):
                            self._hs_tutor_spell(defender_side, 1, 7, cheapest=False, cost_mod=0)

                elif sid == 198:
                    # #1424 (T3 Bar) A: Direct spell damage to this Barrier or its neighbors -> Barrier heals +12 DEF, leader +10 HP & tutor strongest Spell (fallback: draw 1)
                    # B: 0 direct spell damage to Barrier/neighbors at EOT -> strongest non-barrier ally gains Spell Reflect Shield & +2 Spell Power next turn
                    if mode == 1 and event == "ally_spell_dmg":
                        vu = ctx.get("unit")
                        if vu is not None and (vu is u or abs(vu.slot - u.slot) == 1):
                            u.hidden_stance_mode = 0
                            fired = True
                            if u.deff > 0:
                                u.heal_def(12)
                            self._heal_commander_with_hooks(defender_side, 10)
                            if not self._hs_tutor_spell(defender_side, 1, 7, cheapest=False, cost_mod=0):
                                self._draw_card(defender_side, check_deckout=False)
                    elif mode == 2 and event == "opp_end_turn":
                        # Check if neither barrier nor neighbors took direct spell dmg (tracked via hs_dmg_taken_opp_turn? Use dedicated flag on unit: hs_spell_dmg_opp_turn)
                        _hit_sp = any(
                            dp.board[s] is not None and getattr(dp.board[s], "hs_spell_dmg_opp_turn", False)
                            for s in (u.slot - 1, u.slot, u.slot + 1) if 0 <= s < BOARD_SLOTS
                        )
                        if not _hit_sp:
                            u.hidden_stance_mode = 0
                            fired = True
                            nb_a = [a for a in dp.board_units() if a.deff > 0 and not a.is_barrier]
                            if nb_a:
                                max(nb_a, key=lambda x: (x.tier, x.atk, -x.slot)).spell_reflect_shield = True
                            dp.hs_next_spell_power += 2

                elif sid == 199:
                    # #1357 (T5 Bar) A: EOT >=2 Spells in your hand -> 4 AoE dmg per Spell in hand (cap 20) to enemies & Echo next turn
                    # B: EOT <=1 Spell in your hand -> tutor up to 2 Spells (fallback: regular draw per missing) & Barrier heals +16 DEF
                    if mode == 1 and event == "opp_end_turn":
                        sp_in_hand = sum(1 for hc in dp.hand if self.db.get(hc.card_id) is not None and self.db.get(hc.card_id).type == "spell")
                        if sp_in_hand >= 2:
                            u.hidden_stance_mode = 0
                            fired = True
                            aoe_d = min(20, sp_in_hand * 4)
                            for eu in list(ap.board_units()):
                                if not eu.is_spy and eu.deff > 0:
                                    self._damage_unit(1 - defender_side, eu, aoe_d, source_side=defender_side, is_aoe=True)
                            dp.hs_next_echo_spell = True
                    elif mode == 2 and event == "opp_end_turn":
                        sp_in_hand = sum(1 for hc in dp.hand if self.db.get(hc.card_id) is not None and self.db.get(hc.card_id).type == "spell")
                        if sp_in_hand <= 1:
                            u.hidden_stance_mode = 0
                            fired = True
                            for _ in range(2):
                                if len(dp.hand) < dp.hand_limit():
                                    if not self._hs_tutor_spell(defender_side, 1, 7, cheapest=False, cost_mod=0):
                                        self._draw_card(defender_side, check_deckout=False)
                            if u.deff > 0:
                                u.heal_def(16)

                elif sid == 200:
                    # #1270 (T7 Bar) A: Opp casts 4+ Mana Spell OR 2nd Spell in same turn (single trigger) -> CANCEL it, return to opp hand at +2 Mana (if opp hand full, stays in opp grave & you get -2 Mana copy), 15 face dmg & Cleanse all allies
                    # B: EOT without 4+ Mana Spell and <=1 Spell -> all allies Spell Immune (dur=2), +4 Spell Power next turn, Echo next turn (non-stacking) & recover strongest Spell from grave at -2 Mana (fallback: tutor at -2 Mana)
                    _sc200 = ctx.get("spell_card")
                    if mode == 1 and event == "spell_cast" and ((_sc200 is not None and int(_sc200.mana) >= 4) or ap.spells_played_turn >= 2):
                        u.hidden_stance_mode = 0
                        fired = True
                        cancelled = True
                        if _sc200 is not None:
                            if len(ap.hand) < ap.hand_limit():
                                # Remove from opp grave if already placed, return to opp hand with +2 cost tax
                                if ap.graveyard and ap.graveyard[-1] == _sc200.id:
                                    ap.graveyard.pop()
                                ap.add_to_hand(_sc200.id, cost_mod=2)
                            elif len(dp.hand) < dp.hand_limit():
                                dp.add_to_hand(_sc200.id, cost_mod=-2, is_copied=True)
                        self._damage_commander(1 - defender_side, 15, source_side=defender_side)
                        for a in dp.board_units():
                            if a.deff > 0:
                                a.cleanse()
                    elif mode == 2 and event == "opp_end_turn" and not dp.hs_opp_heavy_spell_turn and ap.spells_played_turn <= 1:
                        u.hidden_stance_mode = 0
                        fired = True
                        for a in dp.board_units():
                            if a.deff > 0:
                                a.spell_immune_temp_turns = max(a.spell_immune_temp_turns, 2)
                        dp.hs_next_spell_power += 4
                        dp.hs_next_echo_spell = True
                        if not self._hs_recover_from_grave(defender_side, "spell", 1, 7, latest=False, cost_mod=-2):
                            self._hs_tutor_spell(defender_side, 1, 7, cheapest=False, cost_mod=-2)

                if fired:
                    _hs_tr = dp.telemetry.hs_card_stats.get(u.card_id)
                    if _hs_tr is None:
                        _hs_tr = [0, 0, 0, 0, 0]
                        dp.telemetry.hs_card_stats[u.card_id] = _hs_tr
                    if mode == 1:
                        _hs_tr[2] += 1
                    elif mode == 2:
                        _hs_tr[3] += 1
                    u.hidden_stance_mode = 0
                    dp.telemetry.mp_passive_triggers += 1
                    self._add_highlight(defender_side, f"HiddenStance_HS{sid:02d}")
                    if cancelled:
                        break
        finally:
            if event == "opp_end_turn":
                dp.hs_opp_attacked_unit_turn = False
                dp.hs_opp_attacked_face_turn = False
                dp.hs_opp_used_skill_turn = False
                dp.hs_opp_played_4plus_ms_turn = False
                dp.hs_opp_heavy_atk10_turn = False
                dp.hs_opp_any_attack_turn = False
                dp.hs_opp_healed_turn = False
                dp.hs_opp_enemy_died_turn = False
                dp.hs_opp_attacks_turn = 0
                dp.hs_opp_first_init = 0
                dp.hs_ally_dmg_taken_opp_turn = False
                dp.hs_opp_attacked_unprotected_turn = False
                dp.hs_opp_attacked_top_atk_turn = False
                dp.hs_opp_focus_fired_turn = False
                dp.hs_opp_broke_50pct_turn = False
                dp.hs_total_opp_dmg_turn = 0
                dp.hs_opp_played_card_turn = False
                dp.hs_opp_extra_draw_turn = False
                dp.hs_opp_heavy_tier_atk_turn = False
                dp.hs_any_death_opp_turn = False
                dp.hs_opp_3plus_ss_turn = False
                dp.hs_opp_aoe_dmg_turn = False
                dp.hs_weakest_ally_died_turn = False
                dp.hs_attacked_allies_set.clear()
                dp.hs_ally_deaths_opp_turn = 0
                dp.hs_opp_summoned_turn = False
                dp.hs_opp_cards_played_turn = 0
                dp.hs_opp_skills_turn = 0
                dp.hs_opp_dmg_spell_turn = False
                dp.hs_opp_non_dmg_spell_turn = False
                dp.hs_opp_single_ally_spell_turn = False
                dp.hs_opp_pre_atk_spell_turn = False
                dp.hs_opp_aoe_or_face_spell_turn = False
                dp.hs_opp_heavy_spell_turn = False
                for _au_sp in dp.board_units():
                    _au_sp.hs_spell_dmg_opp_turn = False
                dp.hs_opp_cc_ally_turn = False
                dp.hs_opp_attacked_skill_ally_turn = False
                dp.hs_opp_skill_attacker_turn = False
                dp.hs_opp_summoned_skill_turn = False
                for _ru in dp.board_units():
                    _ru.hs_attacked_this_opp_turn = False
                    _ru.hs_targeted_this_opp_turn = False
                    _ru.hs_dmg_taken_opp_turn = 0
                    _ru.hs_combat_hits_opp_turn = 0
                    _ru.hs_direct_hits_opp_turn = 0
                    _ru.hs_temp_dmg_reduce_flat = 0
                    _ru.hs_temp_hit_cap = 0
                    _ru.hs_opp_stronger_atk_seen = False
                for _au in ap.board_units():
                    _au.hs_did_attack_turn = False
            self._in_hs_trigger = False
        return cancelled

    def _damage_commander(self, target_side: int, amount: int, source_side: int) -> None:
        amt = max(0, int(amount))
        if amt <= 0 or self.done:
            return
        tp = self.players[target_side]
        if source_side in (0, 1) and source_side != target_side and tp.leader_spell_skill_immune_turns > 0 and self._dmg_cause in ("spell", "active"):
            return
        if source_side in (0, 1) and source_side != target_side:
            _scov_2x = self.players[source_side].active_covenant_ops()
            if _scov_2x and _scov_2x.get("cov_double_opp_leader_dmg"):
                amt *= 2
        if source_side in (0, 1) and source_side != target_side and self._leader_aura_on(target_side) and tp.leader_ops and self._has_matching_tribe_ally(target_side):
            _tp_cd = tp.leader_ops.get("tribe_passive") or {}
            if _tp_cd.get("kind") in ("aura_reduce_commander_dmg", "aura_reduce_leader_dmg_if_tribe"):
                amt = max(1, amt - int(_tp_cd.get("v1", 3)))
        tp.hp -= amt
        if source_side in (0, 1) and source_side != target_side:
            tp.hs_face_dmg_taken_turn += amt
            tp.hs_total_opp_dmg_turn += amt
            st_src = self.players[source_side].telemetry
            st_src.dmg_to_face += amt
            c_tag = self._dmg_cause
            if c_tag == "attack":
                ch_i = 0
            elif c_tag == "active":
                ch_i = 1
                st_src.cq_skill_dmg_total += amt
            elif c_tag == "spell":
                ch_i = 2
            elif c_tag == "dot":
                ch_i = 3
            else:
                ch_i = 4
            st_src.vc_face_by_ch[ch_i] += amt
            self._turn_dmg += amt
            self._turn_face_dmg += amt
        else:
            ch_i = 5
            self.players[1 - target_side].telemetry.vc_face_by_ch[5] += amt
        # Update live HP deficits for comeback detection
        d0 = self.players[1].hp - self.players[0].hp
        if d0 > self._max_deficit[0]:
            self._max_deficit[0] = d0
        if -d0 > self._max_deficit[1]:
            self._max_deficit[1] = -d0
        if tp.hp <= 0:
            # V4.2 Savior Sacrifice (#1481 S3): sacrifices itself to save Commander from lethal damage once/match!
            if not tp.savior_used_match:
                savior = next((au for au in tp.board_units() if not au.is_silenced() and au.savior_sacrifice_hp > 0), None)
                if savior is not None:
                    tp.savior_used_match = True
                    tp.hp = max(15, savior.savior_sacrifice_hp)
                    self._destroy_unit(target_side, savior, killer_side=-1, cause="passive")
                    self._add_highlight(target_side, "Savior_Sacrifice")
                    return
            tp.hp = 0
            self._vc_kill_channel = ch_i
            self._finish(1 - target_side, "CommanderHP")
            return
        if source_side in (0, 1) and source_side != target_side and amt > 0:
            self._trigger_hidden_stances(target_side, "face_dmg_taken")
        elif source_side == target_side and amt > 0 and not getattr(self, "_in_evo_hp_pay", False):
            _evo.evo_on_hp_paid(self, target_side, amt)
            _bar.bar_on_hp_paid(self, target_side, amt)

    def _damage_unit(
        self,
        owner_side: int,
        u: MonsterUnit,
        amount: int,
        source_side: int,
        is_dot: bool = False,
        killer_unit: Optional[MonsterUnit] = None,
        is_aoe: bool = False,
    ) -> int:
        if u.deff <= 0 or self.done:
            return 0
        if u.cocoon_turns > 0:
            return 0
        if int(getattr(u, "_evo_dmg_immune_turns", 0)) > 0:
            return 0
        raw_amt = int(amount)
        if raw_amt <= 0:
            return 0
        u._mon_was_wounded_bleed_death = bool(u.deff < u.max_def or u.bleed_turns > 0)
        if not is_dot and u.sleep_turns > 0:
            # V4.4 Sleep: first non-DoT hit wakes the unit immediately and deals +40% wake-up bonus damage
            _wake_extra = max(1, pct_of(raw_amt, u.sleep_wake_bonus_pct))
            raw_amt = raw_amt + _wake_extra
            u.sleep_turns = 0
            self._rec_status(1 - owner_side, "sleep_wake", dmg=_wake_extra)
        if not is_dot and u.vulnerable_turns > 0:
            _vuln_extra = max(1, raw_amt // 2)
            raw_amt = raw_amt + _vuln_extra
            self._rec_status(1 - owner_side, "vulnerable", dmg=_vuln_extra)
        # V4.3 Covenant Cross-Axis Vulnerability & Ignore Damage Reduction
        _src_cov = self.players[source_side].active_covenant_ops() if (source_side in (0, 1) and source_side != owner_side) else None
        if not is_dot and _src_cov:
            if self._dmg_cause == "spell" and int(_src_cov.get("opp_spell_vuln_pct", 0)) > 0:
                raw_amt += max(1, pct_of(raw_amt, int(_src_cov["opp_spell_vuln_pct"])))
            if (u.is_barrier or u.taunt) and int(_src_cov.get("opp_barrier_taunt_vuln_pct", 0)) > 0:
                raw_amt += max(1, pct_of(raw_amt, int(_src_cov["opp_barrier_taunt_vuln_pct"])))
        _ign_red = bool(not is_dot and _src_cov and (_src_cov.get("rew_ignore_dmg_reduce") or _src_cov.get("cov_pierce_reduce_evasion")))
        amt = raw_amt if _ign_red else max(0, raw_amt - (0 if u.is_silenced() else u.dmg_reduce_flat) - u.hs_temp_dmg_reduce_flat)
        # Water Arena (1): Water monsters reduce incoming non-DoT damage by -4/-8/-12 per hit (min 1)
        if not is_dot and not _ign_red and amt > 0 and self.env_id == 1 and self.env_level > 0 and u.element == 1:
            w_red = (4, 8, 12)[min(2, max(0, self.env_level - 1))]
            amt = max(1, amt - w_red)
        if not _ign_red and amt > 0 and self._unit_matches_leader(owner_side, u) and self.players[owner_side].leader_ops:
            l_red = int(self.players[owner_side].leader_ops.get("aura_dmg_reduce", 0))
            if l_red > 0:
                amt = max(1, amt - l_red)
            _lops_dr = self.players[owner_side].leader_ops
            _sp_dr = _lops_dr.get("sf_passive") or {}
            if self._dmg_cause == "attack" and _sp_dr.get("kind") in ("sf_combat_dmg_reduce", "sf_dmg_reduce_flat") and self._unit_matches_leader_sf(owner_side, u):
                amt = max(1, amt - int(_sp_dr.get("v1", 2)))
            if self._dmg_cause == "active" and _sp_dr.get("kind") == "sf_skill_dmg_cap" and self._unit_matches_leader_sf(owner_side, u):
                amt = min(amt, int(_sp_dr.get("v1", 8)))
        if not is_dot and not _ign_red and amt > 0 and self._dmg_cause in ("active", "spell") and self._leader_aura_on(owner_side) and self.players[owner_side].leader_ops and self._has_matching_tribe_ally(owner_side):
            _tp_sr = self.players[owner_side].leader_ops.get("tribe_passive") or {}
            if _tp_sr.get("kind") in ("aura_reduce_skill_spell_dmg_if_tribe", "aura_reduce_spell_skill_dmg_if_tribe"):
                amt = max(1, amt - int(_tp_sr.get("v1", 3)))
        if is_aoe and not is_dot and not _ign_red and amt > 0 and self._leader_aura_on(owner_side) and self.players[owner_side].leader_ops and self._has_matching_tribe_ally(owner_side):
            _tp_aoe = self.players[owner_side].leader_ops.get("tribe_passive") or {}
            if _tp_aoe.get("kind") == "aura_3plus_board_aoe_reduce_50" and self.players[owner_side].board_count() >= 3:
                amt = max(1, amt - pct_of(amt, int(_tp_aoe.get("v1", 50))))
        if not is_dot and not _ign_red and amt > 0:
            _cov_dr = self.players[owner_side].active_covenant_ops()
            if _cov_dr and int(_cov_dr.get("rew_dmg_reduce", 0)) > 0:
                amt = max(1, amt - int(_cov_dr["rew_dmg_reduce"]))
        _evo_red_amt = 0
        if not is_dot and not _ign_red and amt > 0:
            _er = _evo.evo_extra_dmg_reduce(self, owner_side, u, killer_unit, is_dot) + _bar.bar_get_dmg_reduce(self, owner_side, u)
            if self._dmg_cause == "attack":
                _er += _mon.mon_get_combat_dmg_reduce(self, owner_side, u, killer_unit)
            if is_aoe:
                from . import tribe_mechanics as _tr
                _er += _tr.tr_get_aoe_dmg_reduce(self, owner_side, u)
            if _er > 0:
                _pre_er = amt
                amt = max(1 if self._dmg_cause == "attack" else 0, amt - _er)
                _evo_red_amt = max(0, _pre_er - amt)
        if not is_dot and self._dmg_cause == "attack" and amt >= 2:
            amt = _bar.bar_try_adj_guard_50(self, owner_side, u, amt)
        # Law #35 Arrival Ward (30%): newly summoned non-Barrier, non-Haste monsters in Summoning Sickness
        # take 30% reduced incoming combat damage until their owner's next turn (spells & active skills bypass it!)
        if (
            not is_dot and not _ign_red and self._dmg_cause == "attack" and amt > 0
            and not u.is_barrier and not u.is_spy and not u.haste
            and u.own_turns_survived == 0 and u.attacks_made == 0
        ):
            amt = max(1, amt - pct_of(amt, 30))
        # Bastion T5 #313 Law of Granite: 50% damage reduction for 1 full round
        if not is_dot and u.half_dmg_turns > 0 and amt > 0:
            amt = max(1, pct_of(amt, 50))
        # V4.2 damage_cap_armor: caps any single non-DoT hit to u.damage_cap_armor!
        if not is_dot and not u.is_silenced() and u.damage_cap_armor > 0 and amt > u.damage_cap_armor:
            amt = u.damage_cap_armor
        if self._dmg_cause == "attack" and not u.is_silenced():
            _mon_cap = _mon.mon_get_combat_dmg_cap(u)
            if _mon_cap > 0 and amt > _mon_cap:
                amt = _mon_cap
            for _pa_cap in u.passives:
                if _pa_cap.get("kind") == "evo_combat_dmg_cap":
                    _cap_v = int(_pa_cap.get("v1", 14))
                    if _cap_v > 0 and amt > _cap_v:
                        amt = _cap_v
                    break
        if self._dmg_cause == "attack" and u.hs_temp_hit_cap > 0:
            if amt > u.hs_temp_hit_cap:
                amt = u.hs_temp_hit_cap
            u.hs_temp_hit_cap = 0
        # V5.0 Bastion #856 passive: barrier_bastion_guard_adj_first_hit reduces first combat hit on adjacent ally by 4
        if self._dmg_cause == "attack" and amt > 0 and 0 <= u.slot < BOARD_SLOTS:
            op_p8 = self.players[owner_side]
            for adj_sl in (u.slot - 1, u.slot + 1):
                if 0 <= adj_sl < BOARD_SLOTS and op_p8.board[adj_sl] is not None:
                    bu8 = op_p8.board[adj_sl]
                    if bu8.is_barrier and bu8.deff > 0 and not bu8.is_silenced() and bu8.spell_intercept_turn != self.turn:
                        for pa8 in bu8.passives:
                            if pa8.get("kind") == "barrier_bastion_guard_adj_first_hit":
                                bu8.spell_intercept_turn = self.turn
                                amt = max(0, amt - max(1, int(pa8.get("v1", 4))))
                                break
        # V4.3 Barrier Gravity Ward Tower (barrier_guard_adj): adjacent Barrier absorbs v1% of non-DoT hit
        if not is_dot and not u.is_barrier and 0 <= u.slot < BOARD_SLOTS and amt > 1:
            op_p = self.players[owner_side]
            for adj_sl in (u.slot - 1, u.slot + 1):
                if 0 <= adj_sl < BOARD_SLOTS and op_p.board[adj_sl] is not None:
                    bu = op_p.board[adj_sl]
                    if bu.is_barrier and bu.deff > 0 and not bu.is_silenced():
                        pct_abs = 0
                        for pa in bu.passives:
                            if pa.get("kind") == "barrier_guard_adj":
                                pct_abs = int(pa.get("v1", 40))
                                break
                        if pct_abs > 0:
                            share = max(1, pct_of(amt, pct_abs))
                            amt = max(1, amt - share)
                            self._damage_unit(owner_side, bu, share, source_side=source_side, is_dot=True)
                            break
        if amt <= 0:
            return 0
        _own_cov_d = self.players[owner_side].active_covenant_ops()
        if is_aoe and _own_cov_d and _own_cov_d.get("cov_4plus_board_aoe_immune") and self.players[owner_side].board_count() >= 4:
            return 0
        if not is_dot and _own_cov_d and int(_own_cov_d.get("self_vuln_50_le2_board", 0)) > 0 and self.players[owner_side].board_count() <= 2:
            amt += max(1, pct_of(amt, int(_own_cov_d["self_vuln_50_le2_board"])))
        if _own_cov_d and _own_cov_d.get("cov_lone_colossus_taunt_2x_cap15_ref50"):
            amt = min(amt, 15)
        if not is_dot and self._dmg_cause == "attack" and not u.is_barrier and amt >= 2 and _own_cov_d and _own_cov_d.get("cov_split_dmg_with_barrier_50"):
            bars = [bu for bu in self.players[owner_side].board_units() if bu.is_barrier and bu.deff > 0]
            if bars:
                best_b = max(bars, key=lambda x: x.deff)
                half_b = amt // 2
                amt -= half_b
                best_b.deff = max(0, best_b.deff - half_b)
                if best_b.deff <= 0:
                    self._destroy_unit(owner_side, best_b, killer_side=source_side)

        # Law #39 Shared Pain: single-target damage splits 50/50 between linked units (AoE hits each normally, no recursion)
        _sp_partner = None
        _sp_half = 0
        if amt >= 2 and u.shared_pain_turns > 0 and not is_dot and not is_aoe and not getattr(self, "_in_shared_pain", False):
            for _su in self.players[owner_side].board_units():
                if _su is not u and _su.shared_pain_turns > 0 and _su.deff > 0:
                    _sp_partner = _su
                    _sp_half = amt // 2
                    amt -= _sp_half
                    break

        # Undying 1 DEF once-per-game save or V4.3 Martyr's Shield (undying_turns)
        pre_def = u.deff
        overkill = 0
        if amt >= u.deff and u.undying_turns > 0:
            dealt = max(0, u.deff - 1)
            u.deff = 1
        elif amt >= u.deff and u.undying_ready and not u.undying_used and not u.is_silenced():
            dealt = max(0, u.deff - 1)
            u.deff = 1
            u.undying_used = True
            u.undying_ready = False
            self._add_highlight(owner_side, "Undying_1DEF_Save")
        elif amt >= u.deff and not u.cov_first_lethal_used and (self.players[owner_side].active_covenant_ops() or {}).get("cov_first_lethal_survive_1def"):
            dealt = max(0, u.deff - 1)
            u.deff = 1
            u.cov_first_lethal_used = True
            self._add_highlight(owner_side, "Covenant_1DEF_Save")
        elif amt >= u.deff and _evo.evo_check_undying_save(self, owner_side, u):
            dealt = max(0, u.deff - 1)
            u.deff = 1
            self._add_highlight(owner_side, "Evo_Undying_1DEF_Save")
        else:
            dealt = min(u.deff, amt)
            overkill = max(0, amt - pre_def)
            u.deff -= dealt
            if overkill > 0 and self._dmg_cause == "attack" and _src_cov and _src_cov.get("cov_overkill_to_opp_leader"):
                self._damage_commander(owner_side, overkill, source_side=source_side)
            if is_dot and dealt > 0 and _src_cov and int(_src_cov.get("cov_dot_50pct_to_opp_leader", 0)) > 0:
                self._damage_commander(owner_side, max(1, pct_of(dealt, int(_src_cov["cov_dot_50pct_to_opp_leader"]))), source_side=source_side)
            if u.deff > 0 and (u.poison > 0 or u.bleed > 0) and u.base_def > 0:
                _ocov_ex35 = self.players[1 - owner_side].active_covenant_ops()
                if _ocov_ex35 and int(_ocov_ex35.get("cov_dot_exec_below_35", 0)) > 0:
                    if (u.deff * 100) <= (u.base_def * int(_ocov_ex35["cov_dot_exec_below_35"])):
                        u.deff = 0
            if dealt > 0 and not is_dot and source_side in (0, 1) and source_side != owner_side and _own_cov_d:
                if self._dmg_cause in ("spell", "active") and _own_cov_d.get("cov_reflect_spell_skill_50_leader"):
                    self._damage_commander(source_side, max(1, pct_of(dealt, 50)), source_side=owner_side)
                if _own_cov_d.get("cov_lone_colossus_taunt_2x_cap15_ref50"):
                    ref_lc = max(1, pct_of(dealt, 50))
                    if killer_unit is not None and killer_unit.deff > 0:
                        self._damage_unit(source_side, killer_unit, ref_lc, source_side=owner_side, is_dot=True)
                    if not self.done:
                        self._damage_commander(source_side, ref_lc, source_side=owner_side)

        if dealt > 0 and self._dmg_cause == "active" and source_side in (0, 1) and source_side != owner_side:
            _ac = getattr(self, "_active_skill_caster", None)
            if _ac is not None and _ac.deff > 0 and self._leader_aura_on(owner_side) and self.players[owner_side].leader_ops:
                _sp_ar = self.players[owner_side].leader_ops.get("sf_passive") or {}
                if _sp_ar.get("kind") == "sf_on_ally_skill_dmg_reflect_caster" and any(self._unit_matches_leader_sf(owner_side, au) for au in self.players[owner_side].board_units()):
                    self._active_skill_caster = None
                    self._damage_unit(source_side, _ac, int(_sp_ar.get("v1", 4)), source_side=owner_side, is_dot=True)
        if dealt > 0 and u.vengeance_turns > 0:
            u.vengeance_stored += dealt
        if _sp_partner is not None and _sp_half > 0 and _sp_partner.deff > 0:
            self._in_shared_pain = True
            try:
                _sp_dealt = self._damage_unit(owner_side, _sp_partner, _sp_half, source_side=source_side, is_dot=False, is_aoe=True)
                self._rec_status(1 - owner_side, "shared_pain", dmg=_sp_dealt, kills=1 if _sp_partner.deff <= 0 else 0)
            finally:
                self._in_shared_pain = False

        u.dmg_taken_total += dealt
        u.hits_taken_total += 1
        if u.is_barrier and dealt > 0:
            self.players[owner_side].telemetry.cq_barrier_dmg_absorbed += dealt
            if not u.is_silenced():
                for pa in u.passives:
                    pk = pa.get("kind", "")
                    if pk == "barrier_absorb_heal":
                        hv = max(1, pct_of(dealt, int(pa.get("v1", 45))))
                        self._heal_commander_with_hooks(owner_side, hv)
                    elif pk == "barrier_survive_draw":
                        th = max(10, int(pa.get("v1", 18)))
                        if (u.dmg_taken_total // th) > ((u.dmg_taken_total - dealt) // th):
                            self._draw_card(owner_side, check_deckout=False)
                    elif pk == "barrier_retaliate_cc" and killer_unit is not None and killer_unit.deff > 0 and killer_unit.owner != owner_side:
                        fx = str(pa.get("fx", "freeze"))
                        dur = max(1, int(pa.get("dur", 1)))
                        ex = int(pa.get("v1", 0))
                        if fx == "disarm":
                            killer_unit.disarm_turns = max(killer_unit.disarm_turns, dur)
                            killer_unit.can_attack = False
                            if ex > 0:
                                killer_unit.weakened += ex
                        elif fx == "silence":
                            self._apply_status(killer_unit.owner, killer_unit, "silence", dur, source_side=owner_side)
                            if ex > 0:
                                killer_unit.deff = max(1, killer_unit.deff - ex)
                        else:
                            self._apply_status(killer_unit.owner, killer_unit, "freeze", dur, source_side=owner_side)
                            if ex > 0:
                                self._damage_unit(killer_unit.owner, killer_unit, ex, source_side=owner_side, is_dot=True)
                    elif pk == "barrier_retaliate_dot" and killer_unit is not None and killer_unit.deff > 0 and killer_unit.owner != owner_side:
                        fx = str(pa.get("fx", "burn"))
                        sv = max(1, int(pa.get("v1", 5)))
                        self._apply_status(killer_unit.owner, killer_unit, fx, sv, source_side=owner_side)
                    elif pk == "barrier_survive_mana" and u.deff > 0 and u.spell_intercept_turn != self.turn:
                        u.spell_intercept_turn = self.turn
                        self.players[owner_side].temp_mana += max(1, int(pa.get("v1", 1)))
                        if int(pa.get("v2", 0)) > 0:
                            self._heal_commander_with_hooks(owner_side, int(pa["v2"]))
                    elif pk == "barrier_mana_tax_on_hit" and u.spell_intercept_turn != self.turn and source_side in (0, 1) and source_side != owner_side:
                        u.spell_intercept_turn = self.turn
                        self.players[source_side].locked_mana_next += max(1, int(pa.get("v1", 1)))
                    elif pk == "barrier_retaliate_copy_deck" and not is_dot and u.spell_intercept_turn != self.turn and source_side in (0, 1) and source_side != owner_side:
                        u.spell_intercept_turn = self.turn
                        opp_b = self.players[source_side]
                        own_b = self.players[owner_side]
                        if opp_b.deck and len(own_b.hand) < own_b.hand_limit():
                            own_b.add_to_hand(self.rng.choice(opp_b.deck), cost_mod=0, is_copied=True)
                            own_b.telemetry.clones_made += 1
                    elif pk == "barrier_alpha_hit_sustain" and not is_dot and u.spell_intercept_turn != self.turn and source_side in (0, 1) and source_side != owner_side:
                        u.spell_intercept_turn = self.turn
                        self._heal_commander_with_hooks(owner_side, max(1, int(pa.get("v1", 12))))
                        others_al = [a for a in self.players[owner_side].board_units() if a is not u and a.deff > 0]
                        if others_al:
                            wk_al = min(others_al, key=lambda x: (x.deff, x.slot))
                            wk_al.apply_perm_buff(0, max(1, int(pa.get("v2", 6))))
                    elif pk == "barrier_sparta_hit_drain_mana" and not is_dot and u.spell_intercept_turn != self.turn and source_side in (0, 1) and source_side != owner_side:
                        u.spell_intercept_turn = self.turn
                        self.players[source_side].mana = max(0, self.players[source_side].mana - max(1, int(pa.get("v1", 1))))
                    elif pk == "barrier_viper_hit_poison" and self._dmg_cause == "attack" and u.spell_intercept_turn != self.turn and killer_unit is not None and killer_unit.deff > 0 and killer_unit.owner != owner_side:
                        u.spell_intercept_turn = self.turn
                        self._apply_status(killer_unit.owner, killer_unit, "poison", 1, source_side=owner_side)
                    elif pk == "barrier_bastion_hit_fortify" and self._dmg_cause == "attack" and u.deff > 0 and u.spell_intercept_turn != self.turn and source_side in (0, 1) and source_side != owner_side:
                        u.spell_intercept_turn = self.turn
                        u.apply_perm_buff(0, max(1, int(pa.get("v1", 4))))
                    elif pk == "barrier_wall_split" and u.deff > 0 and u.hydra_split_turn < 0:
                        bp = self.players[owner_side]
                        empties = bp.empty_slots()
                        if empties and bp.board_count() < bp.board_limit():
                            u.hydra_split_turn = self.turn
                            wd = max(10, int(pa.get("v1", 20)))
                            tok = self._spawn_token(owner_side, 0, wd, name="Stone Wall", slot=empties[0])
                            if tok is not None:
                                tok.is_barrier = True
                                tok.atk_locked = True
                                tok.atk = 0
        if dealt > 0 and (u.is_barrier or u.taunt):
            u.had_impact = True
            if u.first_impact_turn < 0:
                u.first_impact_turn = self.turn

        cause = "dot" if is_dot else self._dmg_cause
        if source_side in (0, 1) and source_side != owner_side:
            st = self.players[source_side].telemetry
            st.dmg_to_monsters += dealt
            st.cq_raw_unit_dmg += amt
            st.cq_overkill_dmg += overkill
            st.cq_total_unit_hits += 1
            if 1 <= u.deff <= 2:
                st.cq_near_death_hits += 1
            self._turn_dmg += dealt
            if is_dot:
                st.dot_dmg_dealt += dealt
            if cause == "active":
                st.dmg_m_by_active += dealt
                st.cq_skill_dmg_total += dealt
            elif cause == "attack":
                st.dmg_m_by_attack += dealt
            elif cause == "spell":
                st.dmg_m_by_spell += dealt
            elif cause == "counter":
                st.dmg_m_by_counter += dealt
            elif cause == "dot":
                st.dmg_m_by_dot += dealt
            else:
                st.dmg_m_by_passive += dealt

        if u.deff <= 0:
            self._destroy_unit(owner_side, u, killer_side=source_side, killer_unit=killer_unit, cause=cause)
            return dealt
        # V4.3 World Covenants: Execution Threshold & Pain to Fury
        if dealt > 0 and not self.done:
            _ex_pct = min(50, self._world_cov_sum("both_execute_below_pct"))
            if _ex_pct > 0 and u.max_def > 0 and (u.deff * 100) <= (u.max_def * _ex_pct):
                self._destroy_unit(owner_side, u, killer_side=source_side, killer_unit=killer_unit, cause=cause)
                return dealt
            _p2a = self._world_cov_sum("both_pain_to_atk_pct")
            if _p2a > 0 and not u.is_barrier and not u.atk_locked:
                u.apply_perm_buff(max(1, pct_of(dealt, _p2a)), 0)

        if dealt > 0 and self._dmg_cause == "active" and killer_unit is not None and killer_unit.deff > 0 and source_side in (0, 1) and source_side != owner_side:
            if self._leader_aura_on(owner_side) and self.players[owner_side].leader_ops:
                _sp_sr = self.players[owner_side].leader_ops.get("sf_passive") or {}
                if _sp_sr.get("kind") == "sf_on_ally_skill_dmg_reflect_leader" and any(self._unit_matches_leader_sf(owner_side, au) for au in self.players[owner_side].board_units()):
                    prev_c = self._dmg_cause
                    self._dmg_cause = "counter"
                    self._damage_unit(source_side, killer_unit, int(_sp_sr.get("v1", 4)), source_side=owner_side)
                    self._dmg_cause = prev_c
        # V5.0 Viper/Bastion A/B: Track opponent-turn damage on ally units (lethal or non-lethal)
        if dealt > 0 and source_side in (0, 1) and source_side != owner_side and self.active != owner_side:
            u.hs_dmg_taken_opp_turn += dealt
            if not is_dot:
                u.hs_direct_hits_opp_turn += 1
            if is_aoe:
                self._trigger_hidden_stances(owner_side, "ally_aoe_dmg", unit=u, dmg=dealt)
            if not is_dot and self._dmg_cause == "spell":
                u.hs_spell_dmg_opp_turn = True
                self._trigger_hidden_stances(owner_side, "ally_spell_dmg", unit=u, dmg=dealt)
            self.players[owner_side].hs_total_opp_dmg_turn += dealt
            self._trigger_hidden_stances(owner_side, "ally_dmg_taken", unit=u, dmg=dealt)
        # Survived hit -> Leader Battle-Hardened aura + Enrage activation, HS-19B & Hydra Split check
        if dealt > 0 and u.deff > 0 and source_side in (0, 1) and source_side != owner_side:
            self._trigger_hidden_stances(owner_side, "ally_nonlethal_dmg", unit=u, dmg=dealt)
        if dealt > 0 and u.deff > 0 and u.is_evolving:
            self._advance_evo(owner_side, u, "self_dmg_taken", 1)
        if dealt > 0 and u.deff > 0:
            _evo.evo_on_damage_taken(
                self, owner_side, u, source_side, killer_unit, dealt, _evo_red_amt,
                is_combat=(self._dmg_cause == "attack"),
            )
            _bar.bar_on_survive_hit(
                self, owner_side, u, dealt, is_combat=(self._dmg_cause == "attack"),
                att_side=source_side, attacker=killer_unit,
            )
        if dealt > 0 and self._unit_matches_leader(owner_side, u) and self.players[owner_side].leader_ops:
            l_surv = int(self.players[owner_side].leader_ops.get("aura_survive_atk", 0))
            if l_surv > 0 and not u.atk_locked:
                u.apply_perm_buff(l_surv, 0)
            _lops_sv = self.players[owner_side].leader_ops
            _tp_sv = _lops_sv.get("tribe_passive") or {}
            _sp_sv = _lops_sv.get("sf_passive") or {}
            if u.deff > 0 and u.survive_heal_turn != self.turn:
                triggered_sv = False
                if _tp_sv.get("kind") == "survive_hit_heal_def":
                    self.players[owner_side].telemetry.def_healed += u.heal_def(int(_tp_sv.get("v1", 4)))
                    triggered_sv = True
                if _sp_sv.get("kind") == "sf_survive_hit_perm_def" and self._unit_matches_leader_sf(owner_side, u):
                    u.apply_perm_buff(0, int(_sp_sv.get("v1", 1)))
                    triggered_sv = True
                if triggered_sv:
                    u.survive_heal_turn = self.turn
            if u.deff > 0 and _tp_sv.get("kind") == "survive_hit_ping_leader_once" and self.players[owner_side].leader_survive_ping_turn != self.turn:
                self.players[owner_side].leader_survive_ping_turn = self.turn
                self._damage_commander(1 - owner_side, int(_tp_sv.get("v1", 4)), source_side=owner_side)
            elif u.deff > 0 and _tp_sv.get("kind") == "survive_hit_contagion_attacker_once" and killer_unit is not None and not killer_unit.is_barrier and killer_unit.deff > 0 and source_side in (0, 1) and source_side != owner_side:
                if self.players[owner_side].leader_survive_contagion_turn != self.turn:
                    self.players[owner_side].leader_survive_contagion_turn = self.turn
                    self._apply_status(source_side, killer_unit, "contagion", int(_tp_sv.get("v1", 4)), source_side=owner_side)
            elif u.deff > 0 and _tp_sv.get("kind") == "survive_hit_adapt_atk_once" and killer_unit is not None and source_side in (0, 1) and source_side != owner_side:
                if self.players[owner_side].leader_adapt_atk_turn != self.turn and u.atk < killer_unit.atk:
                    self.players[owner_side].leader_adapt_atk_turn = self.turn
                    gain_ad = min(int(_tp_sv.get("v1", 2)), max(0, killer_unit.atk - u.atk))
                    if gain_ad > 0:
                        u.apply_perm_buff(gain_ad, 0)
            if u.deff > 0 and _sp_sv.get("kind") == "sf_survive_spawn_mirror_token_once" and self._unit_matches_leader_sf(owner_side, u):
                if self.players[owner_side].leader_sf_mirror_tok_turn != self.turn:
                    tok = self._spawn_token(owner_side, int(_sp_sv.get("v1", 1)), int(_sp_sv.get("v2", 3)), name="Illusion Twin", haste=False, use_card_stats=False)
                    if tok is not None:
                        self.players[owner_side].leader_sf_mirror_tok_turn = self.turn
                        self.players[owner_side].telemetry.clones_made += 1
        if not u.is_silenced():
            if not u.enrage_active and (u.enrage_atk > 0 or u.enrage_reflect > 0) and u.deff < u.max_def:
                u.enrage_active = True
            if u.hydra_split_turn != self.turn:
                for pa in u.passives:
                    if pa.get("kind") == "hydra_split":
                        p = self.players[owner_side]
                        empties = p.empty_slots()
                        if empties and p.board_count() < p.board_limit():
                            u.hydra_split_turn = self.turn
                            ca = 0 if u.is_barrier else max(1, pct_of(u.atk, int(pa.get("pct", 50))))
                            cd = max(1, pct_of(u.deff, int(pa.get("pct", 50))))
                            self._spawn_token(owner_side, ca, cd, name=u.name, slot=empties[0],
                                              spawn_id=u.card_id, use_card_stats=False)
                            p.telemetry.clones_made += 1
                            self._add_highlight(owner_side, "Hydra_Split")
                        break
        return dealt

    def _destroy_unit(
        self,
        owner_side: int,
        u: MonsterUnit,
        killer_side: int = -1,
        killer_unit: Optional[MonsterUnit] = None,
        cause: Optional[str] = None,
    ) -> None:
        p = self.players[owner_side]
        # V4.3 Elixir of Immortality: revive immediately in place at half ATK & DEF (non-Barrier)
        if u.elixir_revive and not u.is_barrier:
            u.elixir_revive = False
            u.atk = max(1, u.atk // 2)
            u.max_def = max(1, u.max_def // 2)
            u.deff = u.max_def
            u.cleanse()
            self._add_highlight(owner_side, "Elixir_Immortality_Revive")
            return
        # V4.3 Battle Legacy: transfer half ATK to nearest ally on death
        if u.full_rebirth_1x and not u.is_token:
            u.full_rebirth_1x = False
            u.atk = u.base_atk
            u.deff = max(1, u.base_def)
            u.max_def = max(1, u.base_def)
            u.cleanse()
            p.telemetry.revives_done += 1
            return
        if u.death_legacy_buff > 0:
            dl_v = u.death_legacy_buff
            u.death_legacy_buff = 0
            other_al = [au for au in p.board_units() if au is not u and au.deff > 0]
            if other_al:
                top_al = max(other_al, key=lambda x: (x.tier, x.atk + x.deff))
                top_al.apply_perm_buff(0 if (top_al.is_barrier or top_al.atk_locked) else dl_v, dl_v)
        # Removed mechanic (Vengeful Curse): disabled per Charter Law #26
        u.vengeful_curse_dmg = 0
        if self.players[self.active].death_mana_turn_rem > 0:
            self.players[self.active].death_mana_turn_rem -= 1
            self.players[self.active].temp_mana += 1
        if u.legacy_transfer and u.atk > 0:
            u.legacy_transfer = False
            bonus_a = max(1, u.atk // 2)
            allies = [au for au in p.board_units() if au is not u and not au.is_barrier and not au.atk_locked]
            if allies:
                allies.sort(key=lambda x: abs(x.slot - u.slot))
                allies[0].apply_perm_buff(bonus_a, 0)
        # V4.3 Vengeful Curse: kill the enemy monster that killed this unit
        _rk_target = killer_unit if (u.revenge_kill and killer_unit is not None and killer_unit is not u and killer_unit.deff > 0) else None
        u.revenge_kill = False
        # V4.3 Fate Link: kill linked unit on opposing board
        _fl_slot = u.fate_link_slot
        u.fate_link_slot = -1
        if 0 <= u.slot < BOARD_SLOTS and p.board[u.slot] is u:
            p.board[u.slot] = None
            if u.freeze_lock_slot:
                p.lane_locked_turns[u.slot] = max(p.lane_locked_turns[u.slot], 1)
        u.deff = 0
        if _rk_target is not None and _rk_target.deff > 0:
            self._destroy_unit(_rk_target.owner, _rk_target, killer_side=owner_side, cause="spell")
        if 0 <= _fl_slot < BOARD_SLOTS:
            opp_u = self.players[1 - owner_side].board[_fl_slot]
            if opp_u is not None and opp_u.deff > 0:
                opp_u.fate_link_slot = -1
                _fl_dmg = opp_u.deff
                self._destroy_unit(1 - owner_side, opp_u, killer_side=owner_side, cause="spell")
                self._rec_status(owner_side, "fate_link", dmg=_fl_dmg, kills=1)
        if not u.is_token and not u.is_spy and u.card_id > 0:
            _grave_owner = self.players[u.temp_mc_orig_owner] if (u.temp_mc_orig_owner >= 0 and u.temp_mc_orig_owner != owner_side) else p
            _ret_hand = (not u.is_silenced()) and any(pa.get("kind") == "death_return_to_hand" for pa in u.passives)
            if _ret_hand and len(_grave_owner.hand) < _grave_owner.hand_limit():
                _grave_owner.hand.append(HandCard(card_id=u.card_id))
            else:
                _grave_owner.graveyard.append(u.card_id)
        # V4.3 Symmetric World Death Laws (both_death_face_dmg & both_death_mana_cap)
        if not self.done and not u.is_spy:
            _death_f = self._world_cov_sum("both_death_face_dmg")
            if _death_f > 0:
                self._damage_commander(owner_side, _death_f, source_side=-1)
            _dm_cap = self._world_cov_sum("both_death_mana_cap")
            if _dm_cap > 0:
                p.cov_death_mana_next = min(_dm_cap, p.cov_death_mana_next + 1)

        c_tag = cause or self._dmg_cause

        # Track monster board lifespan & survival buckets (non-token, non-spy units)
        if not u.is_token and not u.is_spy:
            if self._pace_first_death == 0:
                self._pace_first_death = self.turn
            if not u.is_silenced() and any(str(pa.get("kind", "")).startswith("lb_") for pa in u.passives):
                u.had_impact = True
                if u.first_impact_turn < 0:
                    u.first_impact_turn = self.turn
            ot = p.telemetry
            ot.units_died_count += 1
            rnds = max(0, u.own_turns_survived)
            ot.units_died_rounds_sum += rnds
            ot.unit_life_hist[min(6, rnds)] += 1
            if rnds <= 0:
                ot.units_died_0rnd += 1
            elif rnds == 1:
                ot.units_died_1rnd += 1
            elif rnds == 2:
                ot.units_died_2rnd += 1
            else:
                ot.units_died_3p_rnd += 1

            if 1 <= u.tier <= 7:
                ot.unit_tier_sum[u.tier] += rnds
                ot.unit_tier_cnt[u.tier] += 1
            if 0 <= u.role < 6:
                ot.unit_role_sum[u.role] += rnds
                ot.unit_role_cnt[u.role] += 1
            if 0 <= u.tribe < 10:
                ot.unit_tribe_sum[u.tribe] += rnds
                ot.unit_tribe_cnt[u.tribe] += 1
            if 0 <= u.element < 10:
                ot.unit_elem_sum[u.element] += rnds
                ot.unit_elem_cnt[u.element] += 1

            ot.unit_dmg_absorbed_sum += u.dmg_taken_total
            ot.unit_base_def_sum += max(1, u.base_def)
            ot.cq_hits_to_kill_sum += max(1, u.hits_taken_total)

            if not u.is_barrier:
                ot.combat_died_count += 1
                ot.unit_attacks_died_sum += u.attacks_made
                ot.cq_unit_dmg_dealt_sum += u.dmg_dealt_total
                if u.attacks_made == 0:
                    ot.combat_died_0atk += 1
                if not u.had_impact:
                    ot.unit_zero_impact_died += 1
                    ot.cu_low_value_plays += 1
            if u.actives:
                ot.unit_skill_holders_died += 1
                ot.unit_skills_died_sum += u.skills_used_total
            if u.first_impact_turn >= 0:
                ot.unit_first_impact_wait_sum += max(0, u.first_impact_turn - u.summoned_turn)
                ot.unit_first_impact_cnt += 1
            if killer_side == owner_side or (killer_side == -1 and c_tag != "dot"):
                ot.exits_sacrifice += 1

        if killer_side in (0, 1) and killer_side != owner_side:
            kt = self.players[killer_side].telemetry
            kt.monsters_killed += 1
            self._turn_kills += 1
            if not u.is_token and not u.is_spy:
                if c_tag == "active":
                    kt.kills_by_active += 1
                elif c_tag == "attack":
                    kt.kills_by_attack += 1
                elif c_tag == "spell":
                    kt.kills_by_spell += 1
                elif c_tag == "counter":
                    kt.kills_by_counter += 1
                elif c_tag == "dot":
                    kt.kills_by_dot += 1
                else:
                    kt.kills_by_passive += 1

        # Killer unit Ascend, V4.2 kill_chain_explode & Evolving kill check
        if killer_unit is not None and killer_unit.deff > 0 and killer_side == killer_unit.owner and killer_side != owner_side:
            if killer_unit.is_evolving:
                self._advance_evo(killer_side, killer_unit, "self_kills", 1)
            if not killer_unit.is_silenced() and killer_unit.kill_chain_dmg > 0 and not self.done:
                kc_d = killer_unit.kill_chain_dmg
                self._damage_commander(owner_side, kc_d, source_side=killer_side)
                for adj in (u.slot - 1, u.slot + 1):
                    if 0 <= adj < BOARD_SLOTS and p.board[adj] is not None and not self.done:
                        self._damage_unit(owner_side, p.board[adj], kc_d, source_side=killer_side)

        # V5.2 Evolving unit death hooks (tribe_ally_deaths, tribe_kills, Banshee/Revenant/Shadow/Blood passives)
        if not self.done:
            _bar.bar_on_last_breath(self, owner_side, u)
            _evo.evo_on_unit_death(self, owner_side, u, killer_side, killer_unit)
            _bar.bar_on_unit_death(self, owner_side, u, killer_side)
            _mon.mon_on_unit_death(self, owner_side, u, killer_side, killer_unit=killer_unit)

        # V4.2 Hidden Stance death hooks: HS-20A (self_died_hs), HS-06A/10A (ally_died), HS-10B (enemy_died)
        if not self.done:
            if u.hidden_stance_mode == 1 and u.hidden_stance_id in (20, 103, 105, 130) and owner_side != self.active:
                self._trigger_hidden_stances(owner_side, "self_died_hs", dead_unit=u)
            if owner_side != self.active:
                p.hs_ally_died_opp_turn = True
                self._trigger_hidden_stances(owner_side, "ally_died", dead_unit=u, killer_unit=killer_unit)
            else:
                self._trigger_hidden_stances(1 - owner_side, "enemy_died", dead_unit=u)
        if killer_unit is not None and killer_unit.deff > 0 and not killer_unit.ascended and not killer_unit.is_silenced():
            for pa in killer_unit.passives:
                if pa.get("kind") == "ascend":
                    killer_unit.ascend_kills += 1
                    self._trigger_ascend(killer_unit.owner, killer_unit, pa)
                    break

        # Removed mechanic (Shifting Curse jump): disabled per Charter Law #26
        u.shifting_curse_dmg = 0

        # Last Breath triggers (isolate cause tag so LB deaths credit 'passive'!)
        if not u.is_silenced():
            _prev_cause = self._dmg_cause
            self._dmg_cause = "passive"
            self._trigger_last_breath(owner_side, u)
            self._dmg_cause = _prev_cause

        # Leader Owner-Only Pure-Positive Tribal Death & Kill Auras
        if self._unit_matches_leader(owner_side, u) and p.leader_ops:
            dp = int(p.leader_ops.get("aura_death_ping", 0))
            if dp > 0:
                self._damage_commander(1 - owner_side, dp, source_side=owner_side)
            if int(p.leader_ops.get("aura_tribe_death_draw", 0)) > 0 and p.leader_death_draw_turn != self.turn:
                _cov_dd = p.active_covenant_ops()
                if p.no_draw_turns <= 0 and not (_cov_dd and _cov_dd.get("ban_self_extra_draw")):
                    p.leader_death_draw_turn = self.turn
                    self._draw_card(owner_side, check_deckout=False)
            _tp_od = p.leader_ops.get("tribe_passive") or {}
            if self.active != owner_side and _tp_od.get("kind") == "opp_turn_death_hand_disc" and p.leader_opp_death_disc_round != self.turn and p.hand:
                elig_hc = [hc for hc in p.hand if self._effective_card_cost(owner_side, hc) > 1]
                if elig_hc:
                    self.rng.choice(elig_hc).cost_mod -= int(_tp_od.get("v1", 1))
                    p.leader_opp_death_disc_round = self.turn
            if _tp_od.get("kind") == "tribe_death_ping_leader":
                self._damage_commander(1 - owner_side, int(_tp_od.get("v1", 5)), source_side=owner_side)
                _sp_od = p.leader_ops.get("sf_passive") or {}
                if _sp_od.get("kind") == "sf_death_aoe_enemies" and self._unit_matches_leader_sf(owner_side, u):
                    aoe_d = int(_sp_od.get("v1", 3))
                    for eu in list(self.players[1 - owner_side].board_units()):
                        if not eu.is_spy and eu.deff > 0:
                            self._damage_unit(1 - owner_side, eu, aoe_d, source_side=owner_side, is_aoe=True)
            elif _tp_od.get("kind") == "tribe_death_bleed_killer_or_strongest":
                opp_d = self.players[1 - owner_side]
                if killer_unit is not None and killer_side == (1 - owner_side) and killer_unit.deff > 0 and not killer_unit.is_barrier and not killer_unit.is_spy:
                    self._apply_status(1 - owner_side, killer_unit, "bleed", int(_tp_od.get("v1", 3)), source_side=owner_side)
                else:
                    nb_eus = [eu for eu in opp_d.board_units() if not eu.is_barrier and not eu.is_spy and eu.deff > 0]
                    if nb_eus:
                        self._apply_status(1 - owner_side, max(nb_eus, key=lambda x: (x.atk + x.deff, x.tier)), "bleed", int(_tp_od.get("v1", 3)), source_side=owner_side)
            _sp_od2 = p.leader_ops.get("sf_passive") or {}
            if _sp_od2.get("kind") == "sf_death_plant_spy" and self._unit_matches_leader_sf(owner_side, u):
                self._plant_spy(owner_side, deff=int(_sp_od2.get("v2", 4)), dmg=2)
            elif _sp_od2.get("kind") == "sf_death_draw_monster_once" and p.leader_sf_death_draw_turn != self.turn and self._unit_matches_leader_sf(owner_side, u):
                _cov_md = p.active_covenant_ops()
                if p.no_draw_turns <= 0 and not (_cov_md and _cov_md.get("ban_self_extra_draw")) and len(p.hand) < p.hand_limit():
                    mon_idxs = [idx_d for idx_d, cid_d in enumerate(p.deck) if self.db.get(cid_d).type == "monster"]
                    if mon_idxs:
                        p.leader_sf_death_draw_turn = self.turn
                        p.add_to_hand(p.deck.pop(self.rng.choice(mon_idxs)))
                        p.telemetry.cards_drawn += 1
            if _tp_od.get("kind") == "tribe_nontoken_death_split_50_once" and not u.is_token and p.leader_split50_turn != self.turn:
                if p.board[u.slot] is None and p.board_count() < p.board_limit():
                    p.leader_split50_turn = self.turn
                    ca50 = max(1, pct_of(u.base_atk, int(_tp_od.get("v1", 50)))) if not u.is_barrier else 0
                    cd50 = max(1, pct_of(u.base_def, int(_tp_od.get("v1", 50))))
                    sp50 = self._spawn_token(owner_side, ca50, cd50, name=u.name, slot=u.slot, tribe=u.tribe, spawn_id=u.card_id, use_card_stats=True)
                    if sp50 is not None:
                        sp50.base_atk = ca50
                        sp50.atk = ca50
                        sp50.base_def = cd50
                        sp50.deff = cd50
                        sp50.max_def = cd50
                        sp50.is_token = True
            elif _tp_od.get("kind") == "tribe_death_return_rand_spell_once" and p.leader_death_spell_ret_turn != self.turn:
                if len(p.hand) < p.hand_limit():
                    sp_g = [cid for cid in p.graveyard if 0 < cid <= self.db.num_cards and self.db.get(cid).type == "spell"]
                    if sp_g:
                        p.leader_death_spell_ret_turn = self.turn
                        p.add_to_hand(self.rng.choice(sp_g))
                        self._on_grave_recover(owner_side)
            elif _tp_od.get("kind") == "tribe_death_disc_priciest_hand_once" and p.leader_death_disc_hand_turn != self.turn:
                l_tr_dh = int(p.leader_ops.get("tribe", 9))
                t_hand = [hc for hc in p.hand if self.db.get(hc.card_id).type == "monster" and self.db.get(hc.card_id).tribe == l_tr_dh and max(1, self.db.get(hc.card_id).mana + hc.cost_mod) > 1]
                if t_hand:
                    p.leader_death_disc_hand_turn = self.turn
                    priciest = max(t_hand, key=lambda hc: self.db.get(hc.card_id).mana + hc.cost_mod)
                    priciest.cost_mod -= int(_tp_od.get("v1", 1))
            elif _tp_od.get("kind") == "tribe_death_2t_30pct_atk_strike_heal" and (self.turn - p.leader_eclipse_death_turn) >= 2:
                ec_dmg = max(1, pct_of(u.base_atk, int(_tp_od.get("v1", 30))))
                p.leader_eclipse_death_turn = self.turn
                opp_ec = self.players[1 - owner_side]
                if 0 <= u.slot < BOARD_SLOTS and opp_ec.board[u.slot] is not None and not opp_ec.board[u.slot].is_spy:
                    self._damage_unit(1 - owner_side, opp_ec.board[u.slot], ec_dmg, source_side=owner_side)
                else:
                    self._damage_commander(1 - owner_side, ec_dmg, source_side=owner_side)
                self._heal_commander_with_hooks(owner_side, ec_dmg)
            if _sp_od2.get("kind") == "sf_first_death_return_hand_disc" and p.leader_sf_death_hand_turn != self.turn and self._unit_matches_leader_sf(owner_side, u):
                if u.card_id > 0 and len(p.hand) < p.hand_limit():
                    p.leader_sf_death_hand_turn = self.turn
                    p.add_to_hand(u.card_id, cost_mod=-int(_sp_od2.get("v1", 1)))
                    self._on_grave_recover(owner_side)
            elif _sp_od2.get("kind") == "sf_death_weaken_strongest_opp_grave5" and self._unit_matches_leader_sf(owner_side, u):
                opp_wk = self.players[1 - owner_side]
                eus_wk = [eu for eu in opp_wk.board_units() if not eu.is_spy and not eu.is_barrier and eu.deff > 0]
                if eus_wk:
                    st_e = max(eus_wk, key=lambda x: (x.atk, x.deff))
                    g_m5 = sum(1 for cid in p.graveyard if 0 < cid <= self.db.num_cards and self.db.get(cid).type == "monster")
                    wk_v = int(_sp_od2.get("v2", 4)) if g_m5 >= 5 else int(_sp_od2.get("v1", 2))
                    st_e.atk = max(0, st_e.atk - wk_v)
            elif _sp_od2.get("kind") == "sf_death_weakest_ally_perm_atk" and self._unit_matches_leader_sf(owner_side, u):
                surv_a = [au for au in p.board_units() if au is not u and au.deff > 0 and not au.is_barrier]
                if surv_a:
                    wk_a = min(surv_a, key=lambda x: (x.atk + x.deff, x.deff))
                    wk_a.apply_perm_buff(int(_sp_od2.get("v1", 4)), 0)
        # V4.5 Leader #23 TP: when an enemy dies while controlling Undead (once/turn), revive random Tier 1-2 monster from graveyard
        opp_rev = self.players[1 - owner_side]
        if self._leader_aura_on(1 - owner_side) and opp_rev.leader_ops and opp_rev.leader_opp_death_rev_turn != self.turn:
            _otp_rv = opp_rev.leader_ops.get("tribe_passive") or {}
            if _otp_rv.get("kind") == "opp_death_revive_t12_if_tribe_once" and self._has_matching_tribe_ally(1 - owner_side):
                _cov_rv = opp_rev.active_covenant_ops()
                empties_rv = opp_rev.empty_slots()
                if empties_rv and opp_rev.board_count() < opp_rev.board_limit() and not (_cov_rv and _cov_rv.get("ban_self_revive")):
                    max_t_rv = int(_otp_rv.get("v1", 2))
                    g_t12 = [cid for cid in opp_rev.graveyard if 0 < cid <= self.db.num_cards and self.db.get(cid).type == "monster" and not self.db.get(cid).is_barrier and self.db.get(cid).tier <= max_t_rv]
                    if g_t12:
                        opp_rev.leader_opp_death_rev_turn = self.turn
                        self._summon_monster(1 - owner_side, self.db.get(self.rng.choice(g_t12)), empties_rv[0], is_resurrected=True)
        # V4.5 Leader #143 SF: when ANY ally dies while a Skeleton is on board (once/turn), strongest Skeleton gains +2/+2
        if self._leader_aura_on(owner_side) and p.leader_ops and p.leader_sf_ally_death_buff_turn != self.turn:
            _sp_ad = p.leader_ops.get("sf_passive") or {}
            if _sp_ad.get("kind") == "sf_ally_death_strongest_perm_atk_def_once":
                sf_allies = [au for au in p.board_units() if self._unit_matches_leader_sf(owner_side, au)]
                if sf_allies:
                    p.leader_sf_ally_death_buff_turn = self.turn
                    strong_sf = max(sf_allies, key=lambda x: (x.atk + x.deff, x.tier))
                    strong_sf.apply_perm_buff(int(_sp_ad.get("v1", 2)), int(_sp_ad.get("v2", 2)))
        # V4.5 Leader #138 SF: DoT-afflicted enemy death pings enemy Commander
        opp_ld = self.players[1 - owner_side]
        if (u.poison > 0 or u.bleed > 0 or u.contagion_turns > 0) and self._leader_aura_on(1 - owner_side) and opp_ld.leader_ops:
            _osp_dd = opp_ld.leader_ops.get("sf_passive") or {}
            if _osp_dd.get("kind") == "sf_dot_enemy_death_ping_leader" and any(self._unit_matches_leader_sf(1 - owner_side, eu) for eu in opp_ld.board_units()):
                self._damage_commander(owner_side, int(_osp_dd.get("v1", 5)), source_side=1 - owner_side)
        if killer_side in (0, 1) and killer_side != owner_side:
            _kcov_m = self.players[killer_side].active_covenant_ops()
            if _kcov_m and int(_kcov_m.get("cov_kill_grant_mana", 0)) > 0:
                self.players[killer_side].temp_mana += int(_kcov_m["cov_kill_grant_mana"])
            if _kcov_m and _kcov_m.get("cov_kill_copy_victim_once") and u.card_id > 0:
                kp_c = self.players[killer_side]
                if kp_c.cov_kill_copy_turn != self.turn and len(kp_c.hand) < kp_c.hand_limit():
                    kp_c.cov_kill_copy_turn = self.turn
                    kp_c.add_to_hand(u.card_id, is_copied=True)
                    kp_c.telemetry.clones_made += 1
        _opp_rd = self.players[1 - owner_side]
        _ocov_rd = _opp_rd.active_covenant_ops()
        if _ocov_rd and _ocov_rd.get("cov_first_enemy_death_revive_ally_50") and u.card_id > 0 and not self.done:
            if _opp_rd.cov_enemy_death_revive_turn != self.turn and _opp_rd.empty_slots() and _opp_rd.board_count() < _opp_rd.board_limit():
                _opp_rd.cov_enemy_death_revive_turn = self.turn
                nu_er = self._summon_monster(1 - owner_side, self.db.get(u.card_id), _opp_rd.empty_slots()[0], is_resurrected=True)
                if nu_er is not None:
                    nu_er.deff = min(nu_er.deff, max(1, pct_of(nu_er.base_def, 50)))
        _cov_ad50 = p.active_covenant_ops()
        if _cov_ad50 and int(_cov_ad50.get("self_hp_on_ally_death", 0)) > 0 and not self.done:
            self._damage_commander(owner_side, int(_cov_ad50["self_hp_on_ally_death"]), source_side=-1)
        if _cov_ad50 and _cov_ad50.get("cov_first_ally_death_return_hand_disc1") and u.card_id > 0 and not self.done:
            if p.cov_death_return_turn != self.turn and len(p.hand) < p.hand_limit():
                p.cov_death_return_turn = self.turn
                c_ret = self.db.get(u.card_id)
                p.add_to_hand(u.card_id, cost_mod=-1 if c_ret.mana > 1 else 0)
        if _cov_ad50 and int(_cov_ad50.get("cov_every_2_ally_deaths_recover_random_spell", 0)) > 0 and not self.done:
            p.cov_ally_deaths_acc += 1
            if p.cov_ally_deaths_acc >= int(_cov_ad50["cov_every_2_ally_deaths_recover_random_spell"]):
                p.cov_ally_deaths_acc = 0
                g_sp = [cid for cid in p.graveyard if 0 < cid < 9000 and self.db.get(cid).type == "spell"]
                if g_sp and len(p.hand) < p.hand_limit():
                    p.add_to_hand(self.rng.choice(g_sp))
        if _cov_ad50 and _cov_ad50.get("cov_first_ally_death_revive_50_once") and u.card_id > 0 and not self.done:
            if p.cov_first_death_revive_turn != self.turn and p.board_count() < p.board_limit():
                p.cov_first_death_revive_turn = self.turn
                tgt_sl = u.slot if (0 <= u.slot < BOARD_SLOTS and p.board[u.slot] is None) else (p.empty_slots()[0] if p.empty_slots() else -1)
                if tgt_sl >= 0:
                    nu_r1 = self._summon_monster(owner_side, self.db.get(u.card_id), tgt_sl, is_resurrected=True)
                    if nu_r1 is not None:
                        nu_r1.deff = min(nu_r1.deff, max(1, pct_of(nu_r1.base_def, 50)))
        if _cov_ad50 and _cov_ad50.get("cov_death_revive_strongest_grave_once") and not self.done:
            if p.cov_first_death_revive_turn != self.turn and p.empty_slots() and p.board_count() < p.board_limit():
                g_m2 = [cid for cid in p.graveyard if 0 < cid < 9000 and self.db.get(cid).type == "monster"]
                if g_m2:
                    p.cov_first_death_revive_turn = self.turn
                    best_cid = max(g_m2, key=lambda cid: (self.db.get(cid).mana, self.db.get(cid).atk + self.db.get(cid).deff))
                    self._summon_monster(owner_side, self.db.get(best_cid), p.empty_slots()[0], is_resurrected=True)
        if _cov_ad50 and int(_cov_ad50.get("cov_every_3_ally_deaths_spawn_t67", 0)) > 0 and not self.done:
            p.cov_ally_deaths_acc += 1
            if p.cov_ally_deaths_acc >= int(_cov_ad50["cov_every_3_ally_deaths_spawn_t67"]):
                p.cov_ally_deaths_acc = 0
                if p.empty_slots() and p.board_count() < p.board_limit():
                    t67_pool = [c for c in self.db.cards.values() if c.type == "monster" and not c.is_barrier and not c.is_evolving and c.tier in (6, 7)]
                    if t67_pool:
                        rc67 = self.rng.choice(t67_pool)
                        self._spawn_token(owner_side, rc67.atk, rc67.deff, name=rc67.name, slot=p.empty_slots()[0], tribe=rc67.tribe, spawn_id=rc67.id, use_card_stats=True)
        if _cov_ad50 and int(_cov_ad50.get("cov_ally_death_50pct_atk_face", 0)) > 0 and u.base_atk > 0 and not self.done:
            self._damage_commander(1 - owner_side, max(1, pct_of(u.base_atk, int(_cov_ad50["cov_ally_death_50pct_atk_face"]))), source_side=owner_side)
        if u.burn_turns > 0 and not self.done:
            _ocov_bs = self.players[1 - owner_side].active_covenant_ops()
            if _ocov_bs and int(_ocov_bs.get("cov_burn_death_spread_ping", 0)) > 0:
                others_b = [au for au in p.board_units() if au is not u and not au.is_spy and au.deff > 0]
                if others_b:
                    self._apply_status(owner_side, self.rng.choice(others_b), "burn", 2, source_side=1 - owner_side)
                self._damage_commander(owner_side, int(_ocov_bs["cov_burn_death_spread_ping"]), source_side=1 - owner_side)
        if (u.poison > 0 or u.bleed > 0 or u.contagion_turns > 0) and not self.done:
            _ocov_ds = self.players[1 - owner_side].active_covenant_ops()
            if _ocov_ds and _ocov_ds.get("cov_dot_death_spread_all"):
                others_d = [au for au in p.board_units() if au is not u and not au.is_spy and au.deff > 0]
                if others_d:
                    tgt_ds = self.rng.choice(others_d)
                    if u.poison > 0:
                        self._apply_status(owner_side, tgt_ds, "poison", 1, source_side=1 - owner_side)
                    if u.bleed > 0 and not tgt_ds.is_barrier:
                        self._apply_status(owner_side, tgt_ds, "bleed", 3, source_side=1 - owner_side)
                    if u.contagion_turns > 0 and not tgt_ds.is_barrier:
                        self._apply_status(owner_side, tgt_ds, "contagion", 4, source_side=1 - owner_side)
        if (
            killer_unit is not None
            and killer_side in (0, 1)
            and killer_side != owner_side
            and self._unit_matches_leader(killer_side, killer_unit)
            and self.players[killer_side].leader_ops
        ):
            kp = self.players[killer_side]
            klops = kp.leader_ops
            if killer_unit.deff > 0:
                kh = int(klops.get("aura_kill_heal", 0))
                if kh > 0:
                    kp.telemetry.def_healed += killer_unit.heal_def(kh)
            _tp_k = klops.get("tribe_passive") or {}
            _sp_k = klops.get("sf_passive") or {}
            if _tp_k.get("kind") == "kill_heal_self_and_leader":
                if killer_unit.deff > 0:
                    kp.telemetry.def_healed += killer_unit.heal_def(int(_tp_k.get("v1", 6)))
                self._heal_commander_with_hooks(killer_side, int(_tp_k.get("v2", 8)))
            if _sp_k.get("kind") == "sf_kill_allies_perm_atk" and self._unit_matches_leader_sf(killer_side, killer_unit):
                atk_g = int(_sp_k.get("v1", 1))
                for au in kp.board_units():
                    if au is not killer_unit:
                        au.apply_perm_buff(atk_g, 0)
            if _tp_k.get("kind") == "kill_ping_leader":
                self._damage_commander(owner_side, int(_tp_k.get("v1", 6)), source_side=killer_side)
            if _sp_k.get("kind") == "sf_kill_self_perm_atk" and killer_unit.deff > 0 and self._unit_matches_leader_sf(killer_side, killer_unit):
                killer_unit.apply_perm_buff(int(_sp_k.get("v1", 2)), 0)
            elif _sp_k.get("kind") == "sf_kill_gain_stealth_1t" and killer_unit.deff > 0 and not killer_unit.taunt and self._unit_matches_leader_sf(killer_side, killer_unit):
                killer_unit.stealth = True
            elif _sp_k.get("kind") == "sf_kill_spawn_sf_t1_vanilla_once" and kp.leader_sf_kill_spawn_turn != self.turn and self._unit_matches_leader_sf(killer_side, killer_unit):
                tok_k = self._spawn_vanilla_catalog_t1(killer_side, int(klops.get("tribe", 7)), int(klops.get("subfaction_id", 1) or 0))
                if tok_k is not None:
                    kp.leader_sf_kill_spawn_turn = self.turn
            elif _sp_k.get("kind") == "sf_kill_perm_def_and_3grave_draw" and self._unit_matches_leader_sf(killer_side, killer_unit):
                if killer_unit.deff > 0:
                    killer_unit.apply_perm_buff(0, int(_sp_k.get("v1", 3)))
                if kp.leader_sf_kill_g3_draw_turn != self.turn:
                    g_m_k = sum(1 for cid in kp.graveyard if 0 < cid <= self.db.num_cards and self.db.get(cid).type == "monster")
                    _cov_kg = kp.active_covenant_ops()
                    if g_m_k >= int(_sp_k.get("v2", 3)) and kp.no_draw_turns <= 0 and not (_cov_kg and _cov_kg.get("ban_self_extra_draw")):
                        kp.leader_sf_kill_g3_draw_turn = self.turn
                        self._draw_card(killer_side, check_deckout=False)
            if kp.leader_kill_trig_turn != self.turn:
                km = int(klops.get("aura_tribe_kill_mana", 0))
                kd = int(klops.get("aura_tribe_kill_draw", 0))
                _lock_m = int(_tp_k.get("v1", 1)) if _tp_k.get("kind") == "kill_lock_opp_mana_once" else 0
                _disc_min = int(_sp_k.get("v1", 4)) if (_sp_k.get("kind") == "sf_kill_discard_if_hand_4" and self._unit_matches_leader_sf(killer_side, killer_unit)) else 0
                if km > 0 or kd > 0 or _lock_m > 0 or _disc_min > 0:
                    kp.leader_kill_trig_turn = self.turn
                    if km > 0:
                        kp.temp_mana += km
                    if kd > 0:
                        _cov_kd = kp.active_covenant_ops()
                        if kp.no_draw_turns <= 0 and not (_cov_kd and _cov_kd.get("ban_self_extra_draw")):
                            self._draw_card(killer_side, check_deckout=False)
                    if _lock_m > 0:
                        p.locked_mana_next = min(3, p.locked_mana_next + _lock_m)
                    if _disc_min > 0 and len(p.hand) >= _disc_min:
                        p.graveyard.append(p.hand.pop(self.rng.randrange(len(p.hand))).card_id)
                        kp.telemetry.disruptions_applied += 1

        for s_idx in (0, 1):
            for au in list(self.players[s_idx].board_units()):
                if au.is_silenced():
                    continue
                if au.on_death_atk > 0 or au.on_death_def > 0:
                    au.apply_perm_buff(au.on_death_atk, au.on_death_def)
                if au.on_death_dmg > 0:
                    self._damage_commander(1 - s_idx, au.on_death_dmg, source_side=s_idx)
                if au.on_death_regen_def > 0:
                    self.players[s_idx].telemetry.def_healed += au.heal_def(au.on_death_regen_def)
                if au.on_death_regen_hp > 0:
                    self.players[s_idx].heal_hp(au.on_death_regen_hp)

        # V2.8 Evolving death triggers (#1474 ally_deaths, #1488 enemy_deaths)
        if not self.done and not u.is_spy:
            self._advance_board_evo(owner_side, "ally_deaths", 1, exclude=u)
            self._advance_board_evo(1 - owner_side, "enemy_deaths", 1)

    def _trigger_last_breath(self, side: int, u: MonsterUnit) -> None:
        p = self.players[side]
        opp = self.players[1 - side]
        for pa in u.passives:
            k = pa.get("kind", "")
            v1 = int(pa.get("v1", 0))
            v2 = int(pa.get("v2", 0))
            if k.startswith("lb_"):
                p.telemetry.mp_last_breaths += 1
                p.telemetry.mp_passive_triggers += 1
            if k == "lb_token":
                lb_sid = int(pa.get("spawn_id", 0))
                for _ in range(int(pa.get("count", 1))):
                    self._spawn_token(side, v1, v2, name="Brood Token", spawn_id=lb_sid)
            elif k == "lb_draw":
                self._draw_card(side, check_deckout=True)
                if v2 > 0:
                    p.heal_hp(v2)
            elif k == "lb_clone_hand":
                if u.card_id > 0:
                    p.add_to_hand(u.card_id, cost_mod=-max(1, v1))
                    p.telemetry.clones_made += 1
            elif k == "lb_freeze":
                t = self._best_enemy_unit(side)
                if t:
                    self._apply_status(1 - side, t, "freeze", int(pa.get("dur", 1)), source_side=side)
                    if v1 > 0:
                        self._damage_unit(1 - side, t, v1, source_side=side)
            elif k == "lb_grave_return":
                if v1 > 0:
                    self._damage_commander(1 - side, v1, source_side=side)
                self._grave_to_hand(side, count=1, disc=max(1, v2))
            elif k == "lb_burn_boom":
                for eu in list(opp.board_units()):
                    self._damage_unit(1 - side, eu, v1, source_side=side, is_aoe=True)
                    if eu.deff > 0:
                        self._apply_status(1 - side, eu, "burn", 2, source_side=side)
            elif k == "lb_poison":
                for eu in list(opp.board_units()):
                    self._apply_status(1 - side, eu, "poison", max(1, v1), source_side=side)
                    if v2 > 0:
                        self._damage_unit(1 - side, eu, v2, source_side=side, is_aoe=True)
            elif k == "lb_heal_leader":
                p.heal_hp(max(1, v1))
                if pa.get("cleanse"):
                    for au in p.board_units():
                        au.cleanse()
            elif k == "lb_mana":
                p.temp_mana += max(1, v1)
            elif k == "lb_copy_enemy":
                if opp.hand:
                    p.add_to_hand(self.rng.choice(opp.hand).card_id, cost_mod=-1)
                if v1 > 0:
                    p.heal_hp(v1)
            elif k == "lb_dmg_leader":
                self._damage_commander(1 - side, max(1, v1), source_side=side)
            elif k == "lb_dmg_opp":
                tgt_o = opp.board[u.slot] if (0 <= u.slot < BOARD_SLOTS and opp.board[u.slot] is not None) else self._best_enemy_unit(side)
                if tgt_o is not None:
                    self._damage_unit(1 - side, tgt_o, max(1, v1), source_side=side)
                else:
                    self._damage_commander(1 - side, max(1, v1 // 2), source_side=side)
            elif k == "lb_dmg_all_enemies":
                for eu in list(opp.board_units()):
                    if not eu.is_spy:
                        self._damage_unit(1 - side, eu, max(1, v1), source_side=side, is_aoe=True)
            elif k == "lb_dmg_both_leaders":
                d_both = max(1, v1)
                self._damage_commander(1 - side, d_both, source_side=side)
                if not self.done:
                    self._damage_commander(side, d_both, source_side=-1)
            elif k == "barrier_lb_discard_lock":
                lock_m = max(1, v1)
                disc_n = max(1, v2)
                opp.locked_mana_next += lock_m
                for _ in range(disc_n):
                    if opp.hand:
                        dc = opp.hand.pop(self.rng.randrange(len(opp.hand)))
                        opp.graveyard.append(dc.card_id)
            elif k == "barrier_lb_burn_leader":
                self._damage_commander(1 - side, max(1, v1), source_side=side)
                cand_b = [eu for eu in opp.board_units() if not eu.is_spy and eu.deff > 0]
                if cand_b:
                    top_b = max(cand_b, key=lambda x: (x.tier, x.atk, -x.slot))
                    self._apply_status(1 - side, top_b, "burn", max(1, int(pa.get("dur", 2))), source_side=side)
            elif k == "barrier_lb_summon_deck_t12":
                self._hs_summon_from_deck(side, 1, 2)
            elif k == "barrier_lb_recover_spell":
                self._hs_recover_from_grave(side, want_type="spell", latest=True, cost_mod=0)
            elif k == "barrier_pyro_lb_inferno":
                base_inf = max(1, v1)
                bon_inf = max(0, int(pa.get("v2", 4)))
                for eu in list(opp.board_units()):
                    if not eu.is_spy and eu.deff > 0:
                        self._damage_unit(1 - side, eu, base_inf + (bon_inf if eu.burn_turns > 0 else 0), source_side=side, is_aoe=True)
            elif k == "barrier_viper_lb_plague_wave":
                nb_top = sorted([eu for eu in opp.board_units() if not eu.is_spy and not eu.is_barrier and eu.deff > 0], key=lambda x: (x.tier, x.atk, -x.slot), reverse=True)[:2]
                cut_v = max(1, v1)
                for eu in nb_top:
                    self._apply_status(1 - side, eu, "contagion", 4, source_side=side)
                    eu.max_def = max(1, eu.max_def - cut_v)
                    eu.deff = min(eu.deff, eu.max_def)
            elif k == "barrier_reaper_lb_revive_t15":
                self._hs_revive_from_grave(side, side, 1, 5, latest=False, slot_pref=u.slot)
            elif k == "barrier_tactician_lb_tutor_skill_monster":
                if not self._hs_tutor_skill_monster(side, 1, 7, cost_mod=-2):
                    p.cov_mana_bank_next = min(7, p.cov_mana_bank_next + 1)
            elif k == "barrier_arcane_lb_echo_recover_spell":
                if not self._hs_recover_from_grave(side, 1, 7, "spell", latest=False, cost_mod=-1):
                    self._hs_tutor_spell(side, 1, 7, cheapest=False, cost_mod=-1)
                p.hs_next_echo_spell = True

    def _trigger_ascend(self, side: int, u: MonsterUnit, pa: Dict[str, Any]) -> None:
        u.ascended = True
        u.apply_perm_buff(int(pa.get("v1", 7)), int(pa.get("v2", 9)))
        u.grant_leech(25)
        self.players[side].telemetry.mp_ascends += 1
        self.players[side].telemetry.mp_passive_triggers += 1
        self._add_highlight(side, "Ascend_Evolution")

    # ------------------------------------------------------------------
    # V2.8 Evolving Trait Core (30 Evolving Monsters #1471 - #1500)
    # ------------------------------------------------------------------
    def _advance_evo(self, side: int, u: MonsterUnit, cond: str, amount: int = 1) -> None:
        if self.done or u is None or u.deff <= 0 or not u.is_evolving:
            return
        if u.evo_cond != cond or u.evo_stage >= 3 or u.evo_evolved_this_turn or u.silenced > 0:
            return
        amt = max(1, int(amount))
        u.evo_progress += amt
        target = u.evo_targets[0] if u.evo_stage == 1 else u.evo_targets[1]
        if target > 0 and u.evo_progress >= target:
            self._evolve_unit(side, u)

    def _advance_board_evo(self, side: int, cond: str, amount: int = 1, exclude: Optional[MonsterUnit] = None) -> None:
        if self.done:
            return
        for u in list(self.players[side].board_units()):
            if u is exclude or not u.is_evolving or u.evo_cond != cond:
                continue
            self._advance_evo(side, u, cond, amount)

    def _check_burst_evo(self, side: int, u: MonsterUnit, current_val: int) -> None:
        if self.done or u is None or u.deff <= 0 or not u.is_evolving:
            return
        if u.evo_stage >= 3 or u.evo_evolved_this_turn or u.silenced > 0:
            return
        u.evo_progress = max(u.evo_progress, int(current_val))
        target = u.evo_targets[0] if u.evo_stage == 1 else u.evo_targets[1]
        if target > 0 and u.evo_progress >= target:
            self._evolve_unit(side, u)

    def _evolve_unit(self, side: int, u: MonsterUnit) -> None:
        if not u.is_evolving or u.evo_stage >= 3 or u.evo_evolved_this_turn or u.deff <= 0:
            return
        idx = u.evo_stage - 1  # 0 -> Stage 2, 1 -> Stage 3
        if idx < 0 or idx >= len(u.evo_stages):
            return
        prev_card = self.db.get(u.card_id) if (0 < u.card_id <= self.db.num_cards) else None
        if u.evo_stage == 1:
            prev_atk = prev_card.atk if prev_card else u.base_atk
            prev_def = prev_card.deff if prev_card else u.base_def
        else:
            prev_stage = u.evo_stages[u.evo_stage - 2]
            prev_atk = int(prev_stage["atk"])
            prev_def = int(prev_stage["def"])

        stage_def = u.evo_stages[idx]
        new_atk = int(stage_def["atk"])
        new_def = int(stage_def["def"])
        d_atk = new_atk - prev_atk
        d_def = new_def - prev_def

        u.evo_stage += 1
        u.evo_progress = 0
        u.evo_evolved_this_turn = True
        u.name = str(stage_def.get("name", u.name))
        if d_atk != 0:
            u.base_atk = max(0, u.base_atk + d_atk)
            u.atk = max(0, u.atk + d_atk)
        if d_def != 0:
            u.base_def = max(1, u.base_def + d_def)
            u.max_def = max(1, u.max_def + d_def)
            # Immediate DEF heal equal to the gained max DEF
            if d_def > 0:
                u.deff = min(u.max_def, u.deff + d_def)
            else:
                u.deff = max(1, min(u.deff, u.max_def))

        old_p_kinds = {str(pa.get("kind", "")) for pa in u.passives}
        u.passives = list(stage_def.get("passives", []))
        u.actives = list(stage_def.get("actives", []))
        while len(u.skill_uses_this_turn) < max(2, len(u.actives)):
            u.skill_uses_this_turn.append(0)
        self._refresh_evolved_passives(side, u, old_p_kinds)

        self.players[side].telemetry.mp_ascends += 1
        self.players[side].telemetry.mp_passive_triggers += 1
        _tel_e = self.players[side].telemetry
        if u.evo_stage == 2:
            _tel_e.evo_s2_cids.append(int(u.card_id))
            if int(u.card_id) not in _tel_e.evo_s2_turns:
                _tel_e.evo_s2_turns[int(u.card_id)] = int(self.turn)
        elif u.evo_stage >= 3:
            _tel_e.evo_s3_cids.append(int(u.card_id))
            if int(u.card_id) not in _tel_e.evo_s3_turns:
                _tel_e.evo_s3_turns[int(u.card_id)] = int(self.turn)
        self._add_highlight(side, f"Evolve_S{u.evo_stage}")

    def _refresh_evolved_passives(self, side: int, u: MonsterUnit, old_p_kinds: set) -> None:
        p = self.players[side]
        opp = self.players[1 - side]
        cov = p.active_covenant_ops()
        # Reset passive-derived keyword/aura caches cleanly before re-evaluating stage passives
        u.is_all_attack = False
        u.strike_lane_and_commander = False
        u.all_board_and_commander = False
        u.atk_locked = bool(u.is_barrier or u.is_spy)
        u.taunt = bool(u.cov_taunt_applied)
        u.double_strike = False
        u.haste = bool(cov and cov.get("rew_haste"))
        u.cleave_pct = 0
        u.bypass_pct = 0
        u.evasion_pct = 0
        u.reflect_flat = 0
        u.reflect_pct = 0
        u.life_leech_pct = 25 if (cov and int(cov.get("rew_leech_pct", 0)) > 0) else 0
        u.blood_siphon_pct = 0
        u.on_hit_burn = int(cov.get("rew_burn", 0)) if cov else 0
        u.on_hit_poison = int(cov.get("rew_poison", 0)) if cov else 0
        u.on_hit_bleed = int(cov.get("rew_bleed", 0)) if cov else 0
        u.enrage_atk = 0
        u.enrage_reflect = 0
        u.spell_immune = False
        u.status_immune = False
        u.ability_immune = False
        u.spell_intercept_dmg = 0
        u.burn_enemy_aether_face = False
        u.steal_aether_face = False
        u.chameleon = False
        u.flank_atk = 0
        u.pack_atk = 0
        u.pack_def = 0
        u.skill_conduit = 0
        u.spell_power = 0
        u.spell_ping_dmg = 0
        u.grave_scale_atk = 0
        u.grave_scale_def = 0
        u.aura_weaken_opp = 0
        u.on_spell_atk = 0
        u.on_spell_def = 0
        u.on_skill_atk = 0
        u.on_skill_def = 0
        u.on_death_atk = 0
        u.on_death_def = 0
        u.on_death_dmg = 0
        u.on_death_regen_def = 0
        u.on_death_regen_hp = 0
        u.strip_buffs_bonus = 0
        u.turn_heal_def = 0
        u.turn_heal_hp = 0
        u.cleanse_aura_def = 0
        u.dmg_reduce_flat = 0
        u.on_summon_ping_leader = 0
        u.aura_tribe_atk_pct = 0
        u.aura_elem_atk_pct = 0
        u.aura_adj_atk = 0
        # Reset V4.2 Mythic Evolution Passives
        u.corrode_max_def = 0
        u.damage_cap_armor = 0
        u.overheal_shield_v1 = 0
        u.overheal_ping_v2 = 0
        u.savior_sacrifice_hp = 0
        u.unspent_mana_atk = 0
        u.unspent_mana_def = 0
        u.burn_escalate_v = 0
        u.kill_chain_dmg = 0
        u.full_def_double_atk = 0
        u.low_hand_frenzy_atk = 0
        u.low_hand_double = False
        u.copy_disc_atk = 0
        u.copy_disc_def = 0

        for pa in u.passives:
            k = str(pa.get("kind", ""))
            v1 = int(pa.get("v1", 0))
            v2 = int(pa.get("v2", 0))
            pct = int(pa.get("pct", 0))
            if k == "all_attack":
                u.is_all_attack = True
                u.atk_locked = True
            elif k == "strike_lane_and_commander":
                u.strike_lane_and_commander = True
                u.atk_locked = True
            elif k == "all_board_and_commander":
                u.all_board_and_commander = True
                u.atk_locked = True
            elif k == "taunt":
                u.taunt = True
            elif k == "taunt_reflect_pct":
                u.taunt = True
                u.reflect_pct = 50
                if v1 > 0:
                    u.reflect_flat += v1
            elif k == "reflect":
                u.reflect_flat += v1
            elif k == "double_strike":
                u.double_strike = True
            elif k == "haste":
                u.haste = True
                if u.can_ever_attack():
                    u.can_attack = True
            elif k == "cleave":
                u.cleave_pct += pct
            elif k in ("bypass", "pierce"):
                u.bypass_pct = max(u.bypass_pct, pct if pct > 0 else v1)
            elif k == "stealth":
                u.stealth = True
            elif k == "evasion":
                u.evasion_pct += pct
            elif k in ("bypass", "pierce", "enrage"):
                pass
            elif k == "spell_immune":
                u.spell_immune = True
            elif k == "status_immune":
                u.status_immune = True
            elif k == "ability_immune":
                u.ability_immune = True
            elif k == "undying_1def":
                if not u.undying_used:
                    u.undying_ready = True
            elif k == "on_hit_burn":
                u.on_hit_burn += v1
            elif k == "on_hit_poison":
                u.on_hit_poison += v1
            elif k == "on_hit_bleed":
                u.on_hit_bleed += v1
            elif k == "on_hit_contagion":
                u.on_hit_contagion += max(1, v1)
            elif k == "life_leech":
                u.grant_leech(25)
            elif k == "blood_siphon":
                u.grant_blood_siphon(50)
            elif k == "rooted_immune_regen":
                u.status_immune = True
                u.dmg_reduce_flat += v2
            elif k == "dmg_reduce":
                u.dmg_reduce_flat += max(1, v1)
            elif k == "strip_buffs_hit":
                u.strip_buffs_bonus += v1
            elif k == "aura_weaken_opp":
                u.aura_weaken_opp += v1
            elif k == "cleanse_heal_aura":
                u.cleanse_aura_def += v1
            elif k == "turn_heal_aura":
                u.turn_heal_def += v1
                u.turn_heal_hp += v2
            elif k == "skill_conduit":
                u.skill_conduit += max(1, v2)
            elif k == "spell_power_aura":
                u.spell_power += max(1, v1)
            elif k == "spell_ping":
                u.spell_ping_dmg += max(1, v1)
            elif k == "spell_intercept":
                u.spell_intercept_dmg = max(4, v1 if v1 > 0 else 10)
            elif k == "burn_enemy_aether_face":
                u.burn_enemy_aether_face = True
            elif k == "steal_aether_face":
                u.steal_aether_face = True
            elif k == "chameleon":
                u.chameleon = True
            elif k == "flank_bonus":
                u.flank_atk += v1
            elif k == "pack_aura":
                u.pack_atk += v1
                u.pack_def += v2
            elif k == "grave_scaling":
                u.grave_scale_atk += v1
                u.grave_scale_def += v2
            elif k == "on_spell_grow":
                u.on_spell_atk += v1
                u.on_spell_def += v2
            elif k == "on_skill_grow":
                u.on_skill_atk += v1
                u.on_skill_def += v2
            elif k == "on_death_grow":
                u.on_death_atk += v1
                u.on_death_def += v2
                u.on_death_dmg += int(pa.get("dmg", 0))
            elif k == "on_death_regen":
                u.on_death_regen_def += v1
                u.on_death_regen_hp += v2
            elif k == "on_summon_ping_leader":
                u.on_summon_ping_leader += max(1, v1)
            elif k == "aura_tribe_atk_pct":
                u.aura_tribe_atk_pct += max(10, pct if pct > 0 else v1)
            elif k == "aura_elem_atk_pct":
                u.aura_elem_atk_pct += max(10, pct if pct > 0 else v1)
            elif k == "aura_adj_atk":
                u.aura_adj_atk += max(1, v1)
            elif k == "summon_token" and "summon_token" not in old_p_kinds:
                sid = int(pa.get("spawn_id", 0))
                for _ in range(int(pa.get("count", 1))):
                    self._spawn_token(side, v1, v2, name="Hive Token", spawn_id=sid)
            elif k == "mana_lock_summon" and "mana_lock_summon" not in old_p_kinds:
                opp.locked_mana_next = min(4, opp.locked_mana_next + max(1, v1))
                p.telemetry.disruptions_applied += max(1, v1)
            # --- V4.2 10 Brand-New Mythic Evolution Passives ---
            elif k == "corrode_max_def":
                u.corrode_max_def += max(2, v1)
                dk = str(pa.get("dot_k", ""))
                dv = int(pa.get("dot_v", 0))
                if dk == "poison" and dv > 0:
                    u.on_hit_poison += dv
                elif dk == "burn" and dv > 0:
                    u.on_hit_burn += dv
                elif dk == "bleed" and dv > 0:
                    u.on_hit_bleed += dv
            elif k == "damage_cap_armor":
                u.damage_cap_armor = min(u.damage_cap_armor, v1) if u.damage_cap_armor > 0 else max(6, v1)
            elif k == "overheal_to_shield":
                u.overheal_shield_v1 += max(2, v1)
                u.overheal_ping_v2 += max(2, v2)
            elif k == "savior_sacrifice":
                u.savior_sacrifice_hp = max(u.savior_sacrifice_hp, max(20, v1))
            elif k == "unspent_mana_forge":
                u.unspent_mana_atk += max(1, v1)
                u.unspent_mana_def += max(1, v2)
            elif k == "burn_escalate_aura":
                u.burn_escalate_v += max(2, v1)
            elif k == "kill_chain_explode":
                u.kill_chain_dmg += max(4, v1)
            elif k == "full_def_double":
                u.full_def_double_atk += max(2, v1)
            elif k == "low_hand_frenzy":
                u.low_hand_frenzy_atk += max(2, v1)
                if v2 > 0:
                    u.low_hand_double = True
            elif k == "copy_discount_aura":
                u.copy_disc_atk += max(1, v1)
                u.copy_disc_def += max(1, v2)

    def _exec_warrior_call(self, side: int, op: Dict[str, Any]) -> None:
        p = self.players[side]
        cap = int(op.get("cap", 7))
        best_idx = -1
        best_mana = -1
        for i, cid in enumerate(p.deck):
            c = self.db.get(cid)
            if c.type == "monster" and c.tribe == 4 and not c.is_barrier and c.mana <= cap:
                if c.mana > best_mana:
                    best_mana = c.mana
                    best_idx = i
        if best_idx < 0:
            return
        cid = p.deck.pop(best_idx)
        c = self.db.get(cid)
        if op.get("to_board"):
            empties = p.empty_slots()
            if empties and p.board_count() < p.board_limit():
                nu = self._summon_monster(side, c, empties[0])
                b = int(op.get("buff", 0))
                if nu and b > 0:
                    nu.apply_perm_buff(b, b)
            else:
                p.add_to_hand(cid, cost_mod=-int(op.get("disc", 1)))
        else:
            p.add_to_hand(cid, cost_mod=-int(op.get("disc", 0)))

    def _exec_pull_hook(
        self, side: int, target_slot: int, dmg: int = 0, burn: int = 0, root: bool = False, victim_slot: int = -1, is_spell: bool = False
    ) -> None:
        opp = self.players[1 - side]
        victim = None
        if 0 <= victim_slot < BOARD_SLOTS:
            cand_v = opp.board[victim_slot]
            if cand_v is not None and (not is_spell or not cand_v.spell_immune) and not cand_v.is_spy and not cand_v.stealth:
                victim = cand_v
        if victim is None:
            flanks = [opp.board[s] for s in FLANK_SLOTS if opp.board[s] is not None and (not is_spell or not opp.board[s].spell_immune)]
            if not flanks:
                flanks = [eu for eu in opp.board_units() if (not is_spell or not eu.spell_immune) and not eu.is_spy and not eu.stealth]
            if not flanks:
                return
            victim = max(flanks, key=lambda u: u.atk + u.deff)
        old_s = victim.slot
        dest = target_slot if (0 <= target_slot < BOARD_SLOTS) else 2
        if old_s != dest:
            opp.board[old_s], opp.board[dest] = opp.board[dest], opp.board[old_s]
            if opp.board[old_s] is not None:
                opp.board[old_s].slot = old_s
            victim.slot = dest
            self.players[side].telemetry.mf_lane_moves += 1
        if dmg > 0:
            self._damage_unit(1 - side, victim, dmg, source_side=side)
        if burn > 0 and victim.deff > 0:
            self._apply_status(1 - side, victim, "burn", burn, source_side=side)
        if root and victim.deff > 0:
            self._apply_status(1 - side, victim, "root", 1, source_side=side)
        self.players[side].telemetry.disruptions_applied += 1

    def _plant_spy(self, side: int, deff: int, dmg: int, poison: bool = False, preferred_slot: int = -1, spawn_id: int = 0, fx: str = "") -> bool:
        opp = self.players[1 - side]
        empties = opp.empty_slots()
        if not empties:
            return False
        s = preferred_slot if preferred_slot in empties else empties[0]
        if spawn_id > 0 and spawn_id in self.db.cards:
            rc = self.db.get(spawn_id)
            cid, cname, celem, ctribe = rc.id, f"Shadow Spy ({rc.name})", rc.element, rc.tribe
        else:
            cid, cname, celem, ctribe = 0, "Spy Infiltrator", -1, -1
        resolved_fx = (fx or ("poison" if poison else "none")).strip().lower()
        spy = MonsterUnit(
            card_id=cid, name=cname, owner=1 - side, slot=s,
            element=celem, tribe=ctribe, playstyle=-1, role=5, tier=1, mana=1,
            atk=1, deff=max(5, int(deff)), is_barrier=False, is_spy=True, is_token=True, summoned_turn=self.turn,
        )
        spy.spy_dmg = max(2, int(dmg))
        spy.spy_poison = bool(poison or resolved_fx == "poison")
        spy.spy_fx = resolved_fx
        opp.board[s] = spy
        self.players[side].telemetry.disruptions_applied += 2
        return True

    def _on_grave_recover(self, side: int) -> None:
        """V4.5 Leader #29 SF: once per turn when a card is recovered/revived from graveyard while SF ally is on board, draw 1 card."""
        p = self.players[side]
        if not self._leader_aura_on(side) or not p.leader_ops or p.leader_sf_grave_rec_draw_turn == self.turn:
            return
        sp = p.leader_ops.get("sf_passive") or {}
        if sp.get("kind") == "sf_on_grave_recover_draw_once":
            if any(self._unit_matches_leader_sf(side, au) for au in p.board_units()):
                cov = p.active_covenant_ops()
                if p.no_draw_turns <= 0 and not (cov and cov.get("ban_self_extra_draw")):
                    p.leader_sf_grave_rec_draw_turn = self.turn
                    self._draw_card(side, check_deckout=False)

    def _spawn_vanilla_catalog_t1(self, side: int, tribe_id: int, sf_id: int = 0) -> Optional[MonsterUnit]:
        """Spawns a random real Tier 1-2 catalog monster from the given Tribe/Sub-Faction with its full real stats, passives, and active skills."""
        p = self.players[side]
        empties = p.empty_slots()
        if not empties or p.board_count() >= p.board_limit():
            return None
        pool = [
            c for c in self.db.cards.values()
            if c.type == "monster" and not c.is_barrier and not c.is_evolving
            and c.tier in (1, 2) and c.tribe == tribe_id
            and (sf_id <= 0 or int(c.visual_family_id) == sf_id)
        ]
        if not pool and sf_id > 0:
            pool = [c for c in self.db.cards.values() if c.type == "monster" and not c.is_barrier and not c.is_evolving and c.tier in (1, 2) and c.tribe == tribe_id]
        if not pool:
            return None
        rc = self.rng.choice(pool)
        tok = self._spawn_token(side, rc.atk, rc.deff, name=rc.name, haste=False, slot=empties[0], tribe=rc.tribe, spawn_id=rc.id, use_card_stats=True)
        if tok is not None:
            tok.visual_family_id = int(rc.visual_family_id)
            tok.is_token = True
        return tok

    def _spawn_token(
        self, side: int, atk: int, deff: int, name: str = "Token", haste: bool = False,
        slot: int = -1, tribe: int = 9, spawn_id: int = 0, use_card_stats: bool = True
    ) -> Optional[MonsterUnit]:
        p = self.players[side]
        empties = p.empty_slots()
        if not empties or p.board_count() >= p.board_limit():
            return None
        s = slot if slot in empties else empties[0]
        if spawn_id > 0 and spawn_id in self.db.cards:
            rc = self.db.get(spawn_id)
            if use_card_stats:
                u = self._summon_monster(side, rc, s, is_clone=True)
                if u is None:
                    return None
                u.is_token = True
                if haste and u.can_ever_attack():
                    u.haste = True
                    u.can_attack = True
                p.telemetry.tokens_spawned += 1
                return u
            else:
                u = MonsterUnit(
                    card_id=rc.id, name=rc.name, owner=side, slot=s,
                    element=rc.element, tribe=rc.tribe, playstyle=rc.playstyle,
                    role=rc.role, tier=rc.tier, mana=rc.mana,
                    atk=max(0, int(atk)), deff=max(1, int(deff)),
                    is_barrier=rc.is_barrier, is_token=True, is_clone=True, summoned_turn=self.turn,
                )
                if haste and u.can_ever_attack():
                    u.haste = True
                    u.can_attack = True
                p.board[s] = u
                p.telemetry.tokens_spawned += 1
                return u
        u = MonsterUnit(
            card_id=0, name=name, owner=side, slot=s,
            element=-1, tribe=tribe, playstyle=6, role=0, tier=1, mana=1,
            atk=max(0, int(atk)), deff=max(1, int(deff)), is_token=True, summoned_turn=self.turn,
        )
        if haste:
            u.haste = True
            u.can_attack = u.can_ever_attack()
        p.board[s] = u
        p.telemetry.tokens_spawned += 1
        self._advance_board_evo(side, "ally_summons", 1, exclude=u)
        return u

    def _rec_status(self, source_side: int, key: str, applied: int = 0, dmg: int = 0, kills: int = 0) -> None:
        if source_side not in (0, 1):
            return
        st = self.players[source_side].telemetry.status_stats
        arr = st.get(key)
        if arr is None:
            arr = [0, 0, 0]
            st[key] = arr
        arr[0] += int(applied)
        arr[1] += int(dmg)
        arr[2] += int(kills)

    def _on_enemy_poison_or_bleed_dmg(self, victim_side: int) -> None:
        att_side = 1 - victim_side
        att_p = self.players[att_side]
        if not self._leader_aura_on(att_side) or not att_p.leader_ops:
            return
        _sp_dh = att_p.leader_ops.get("sf_passive") or {}
        if _sp_dh.get("kind") == "sf_dot_tick_heal_weakest_once" and att_p.leader_dot_heal_turn != self.turn:
            if any(self._unit_matches_leader_sf(att_side, au) for au in att_p.board_units()):
                dmg_allies = [au for au in att_p.board_units() if au.deff < au.max_def]
                if dmg_allies:
                    weakest = min(dmg_allies, key=lambda x: x.deff)
                    att_p.telemetry.def_healed += weakest.heal_def(int(_sp_dh.get("v1", 3)))
                    att_p.leader_dot_heal_turn = self.turn

    def _apply_status(self, owner_side: int, u: MonsterUnit, fx: str, val: int, source_side: int) -> None:
        if u.deff <= 0 or ((u.status_immune or u.status_immune_turns > 0 or _bar.bar_has_adj_status_immune(self, owner_side, u) or _mon.mon_has_adj_status_immune(self, owner_side, u)) and not u.is_silenced()):
            return
        if fx == "silence" and u.is_barrier:
            _oc_bi = self.players[owner_side].active_covenant_ops()
            if _oc_bi and _oc_bi.get("cov_barriers_immune_silence_bounce"):
                return
        if self._dmg_cause == "active" and self._active_skill_caster is not None and source_side in (0, 1) and fx in ("freeze", "silence", "root", "blind", "sleep", "anti_heal", "burn", "bleed", "contagion"):
            src_p = self.players[source_side]
            if fx in ("freeze", "silence", "root", "blind", "sleep", "anti_heal") and self._leader_aura_on(source_side) and src_p.leader_ops and self._unit_matches_leader(source_side, self._active_skill_caster):
                _tp_cc = src_p.leader_ops.get("tribe_passive") or {}
                if _tp_cc.get("kind") == "tribe_skill_cc_dur_plus_1":
                    val += int(_tp_cc.get("v1", 1))
            _scov_cc = src_p.active_covenant_ops()
            if _scov_cc and _scov_cc.get("cov_skill_debuffs_plus1_round"):
                val += 1
        elif self._dmg_cause == "spell" and source_side in (0, 1) and fx in ("freeze", "silence", "root", "blind", "sleep", "anti_heal", "burn", "bleed", "contagion"):
            src_p = self.players[source_side]
            if fx in ("freeze", "silence", "root", "blind", "sleep", "anti_heal") and self._leader_aura_on(source_side) and src_p.leader_ops and self._has_matching_tribe_ally(source_side):
                _tp_scc = src_p.leader_ops.get("tribe_passive") or {}
                if _tp_scc.get("kind") == "tribe_spell_cc_dur_plus_1":
                    val += int(_tp_scc.get("v1", 1))
            _scov_spcc = src_p.active_covenant_ops()
            if _scov_spcc and _scov_spcc.get("cov_spell_debuffs_plus1_round"):
                val += 1
        if fx in ("poison", "bleed") and self._leader_aura_on(owner_side) and self.players[owner_side].leader_ops:
            _sp_im = self.players[owner_side].leader_ops.get("sf_passive") or {}
            if _sp_im.get("kind") == "sf_immune_poison_bleed" and self._unit_matches_leader_sf(owner_side, u):
                return
        if fx in ("burn", "freeze") and self._leader_aura_on(owner_side) and self.players[owner_side].leader_ops:
            _sp_bf = self.players[owner_side].leader_ops.get("sf_passive") or {}
            if _sp_bf.get("kind") == "sf_immune_burn_freeze" and self._unit_matches_leader_sf(owner_side, u):
                return
        if fx in ("burn", "freeze") and self._leader_aura_on(owner_side) and self.players[owner_side].leader_ops:
            _sp_ib = self.players[owner_side].leader_ops.get("sf_passive") or {}
            if _sp_ib.get("kind") == "sf_immune_burn_freeze" and self._unit_matches_leader_sf(owner_side, u):
                return
        _cov_si = self.players[owner_side].active_covenant_ops()
        if _cov_si and _cov_si.get("rew_status_immune"):
            return
        if source_side in (0, 1) and fx in ("burn", "poison", "bleed", "contagion"):
            _cov_bd = self.players[source_side].active_covenant_ops()
            if _cov_bd and _cov_bd.get("ban_self_dots"):
                return
        v = max(1, int(val))
        if fx == "burn":
            u.burn = 6
            u.burn_turns = max(u.burn_turns, v if v <= 4 else 2)
            self._rec_status(source_side, "burn", applied=1)
        elif fx == "poison":
            if not u.is_barrier:
                u.poison = 3
                self._rec_status(source_side, "poison", applied=1)
        elif fx == "bleed":
            if not u.is_barrier:
                u.bleed = 5
                u.bleed_turns = max(u.bleed_turns, v if v <= 5 else 3)
                self._rec_status(source_side, "bleed", applied=1)
        if fx in ("poison", "bleed") and u.poison > 0 and u.bleed > 0 and u.deff > 0 and not self.done:
            _ocov_pb = self.players[1 - owner_side].active_covenant_ops()
            if _ocov_pb and int(_ocov_pb.get("cov_poison_bleed_combo_exec_20", 0)) > 0:
                self._destroy_unit(owner_side, u, killer_side=1 - owner_side)
                self._damage_commander(owner_side, int(_ocov_pb["cov_poison_bleed_combo_exec_20"]), source_side=1 - owner_side)
        elif fx == "contagion":
            if not u.is_barrier and u.contagion_turns <= 0:
                u.contagion_turns = 4
                self._rec_status(source_side, "contagion", applied=1)
        elif fx == "freeze":
            u.frozen = max(u.frozen, v)
            u.can_attack = False
            self._rec_status(source_side, "freeze", applied=1)
            if source_side in (0, 1):
                self.players[source_side].telemetry.disruptions_applied += 1
        elif fx == "silence":
            u.silenced = max(u.silenced, v)
            self._rec_status(source_side, "silence", applied=1)
            if source_side in (0, 1):
                self.players[source_side].telemetry.disruptions_applied += 1
        elif fx == "root":
            u.rooted = max(u.rooted, v)
            self._rec_status(source_side, "root", applied=1)
            if source_side in (0, 1):
                self.players[source_side].telemetry.disruptions_applied += 1
        elif fx == "weaken":
            u.weakened = min(30, u.weakened + v)
            self._rec_status(source_side, "weaken", applied=1)
            if source_side in (0, 1):
                self.players[source_side].telemetry.disruptions_applied += 1
        elif fx == "sleep":
            u.sleep_turns = max(u.sleep_turns, v)
            u.can_attack = False
            self._rec_status(source_side, "sleep", applied=1)
            if source_side in (0, 1):
                self.players[source_side].telemetry.disruptions_applied += 1
        elif fx == "anti_heal":
            u.anti_heal_turns = max(u.anti_heal_turns, v)
            self._rec_status(source_side, "anti_heal", applied=1)
            if source_side in (0, 1):
                self.players[source_side].telemetry.disruptions_applied += 1
        elif fx == "blind":
            u.blind_turns = max(u.blind_turns, v)
            self._rec_status(source_side, "blind", applied=1)
            if source_side in (0, 1):
                self.players[source_side].telemetry.disruptions_applied += 1
        elif fx == "berserk":
            u.berserk_turns = max(u.berserk_turns, v)
            self._rec_status(source_side, "berserk", applied=1)
        elif fx == "disarm":
            u.disarm_turns = max(u.disarm_turns, v)
            u.can_attack = False
            self._rec_status(source_side, "disarm", applied=1)
            if source_side in (0, 1):
                self.players[source_side].telemetry.disruptions_applied += 1
        elif fx == "skill_lock":
            u.skill_locked_turns = max(u.skill_locked_turns, v)
            self._rec_status(source_side, "skill_lock", applied=1)
            if source_side in (0, 1):
                self.players[source_side].telemetry.disruptions_applied += 1
        # V5.0 Tactician #1339: notify hidden stances when opponent applies CC to an ally
        if fx in ("freeze", "silence", "root", "blind", "sleep") and source_side == 1 - owner_side and self.active == source_side and not self.done and u.deff > 0:
            self._trigger_hidden_stances(owner_side, "ally_cc", unit=u)
        # V4.3 World Covenant: Dual-Status Detonation (2+ distinct ailments -> burst dmg & consume)
        if not self.done and u.deff > 0:
            _boom = self._world_cov_sum("both_dual_status_boom")
            if _boom > 0:
                _ail_cnt = (
                    (1 if u.burn > 0 else 0) + (1 if u.poison > 0 else 0) + (1 if u.bleed > 0 else 0)
                    + (1 if u.frozen > 0 else 0) + (1 if u.silenced > 0 else 0)
                    + (1 if u.rooted > 0 else 0) + (1 if u.weakened > 0 else 0)
                )
                if _ail_cnt >= 2:
                    u.burn = 0; u.poison = 0; u.bleed = 0
                    u.frozen = 0; u.silenced = 0; u.rooted = 0; u.weakened = 0
                    self._damage_unit(owner_side, u, _boom, source_side=source_side, is_dot=True)

    def _recall_unit(self, owner_side: int, u: MonsterUnit, source_side: int) -> bool:
        if u.rooted > 0 or u.is_spy:
            return False
        if self._unit_matches_leader(owner_side, u) and self.players[owner_side].leader_ops:
            _tp_rc = self.players[owner_side].leader_ops.get("tribe_passive") or {}
            if _tp_rc.get("kind") in ("tribe_immune_bounce_reposition", "tribe_anchor_immune_bounce"):
                return False
        p = self.players[owner_side]
        p.board[u.slot] = None
        if not u.is_token and not u.is_spy:
            p.telemetry.exits_recalled += 1
        if not u.is_token and u.card_id > 0:
            p.add_to_hand(u.card_id, cost_mod=0)
        if source_side != owner_side and source_side in (0, 1):
            self.players[source_side].telemetry.disruptions_applied += 1
            _evo.evo_on_enemy_bounced(self, source_side)
            _bar.bar_on_enemy_bounce(self, source_side)
        _mon.mon_on_enemy_bounce(self, source_side)
        return True

    def _has_eligible_grave_card(self, graveyard: List[int], cap: int = 99, allow_spells: bool = False) -> bool:
        """Checks whether `graveyard` holds at least 1 eligible non-token card with mana <= cap."""
        cap_v = int(cap) if (cap is not None and int(cap) > 0) else 99
        for cid in graveyard:
            if cid <= 0 or cid >= 9000:
                continue
            c = self.db.get(cid)
            if c.mana > cap_v:
                continue
            if c.type == "monster" or (allow_spells and c.type == "spell"):
                return True
        return False

    def _revive_from_grave(
        self, side: int, cap: int = 99, count: int = 1, haste: bool = False,
        bonus_atk: int = 0, from_enemy: bool = False
    ) -> int:
        """
        Revives highest-mana Monster(s) <= cap using exact Unity V2 parity:
          - Reverse iteration (LIFO: most recent entry breaks mana ties)
          - When from_enemy=True, searches BOTH caster graveyard AND enemy graveyard
            (caster wins ties; enemy wins only on strictly higher mana)
        """
        p = self.players[side]
        opp = self.players[1 - side]
        cap_v = int(cap) if (cap is not None and int(cap) > 0) else 99
        revived = 0
        for _ in range(count):
            empties = p.empty_slots()
            if not empties or p.board_count() >= p.board_limit():
                break
            best_src = None
            best_i = -1
            best_m = -1
            # 1. Search caster graveyard in LIFO order (most recent wins ties)
            for i in range(len(p.graveyard) - 1, -1, -1):
                cid = p.graveyard[i]
                if cid <= 0 or cid >= 9000:
                    continue
                c = self.db.get(cid)
                if c.type == "monster" and c.mana <= cap_v and c.mana > best_m:
                    best_m = c.mana
                    best_i = i
                    best_src = p
            # 2. If from_enemy=True, also search enemy graveyard in LIFO order (strictly higher mana beats caster)
            if from_enemy:
                for i in range(len(opp.graveyard) - 1, -1, -1):
                    cid = opp.graveyard[i]
                    if cid <= 0 or cid >= 9000:
                        continue
                    c = self.db.get(cid)
                    if c.type == "monster" and c.mana <= cap_v and c.mana > best_m:
                        best_m = c.mana
                        best_i = i
                        best_src = opp
            if best_i < 0 or best_src is None:
                break
            cid = best_src.graveyard.pop(best_i)
            nu = self._summon_monster(side, self.db.get(cid), empties[0], is_resurrected=True)
            if nu:
                if haste and nu.can_ever_attack():
                    nu.haste = True
                    nu.can_attack = True
                if bonus_atk > 0:
                    nu.apply_perm_buff(bonus_atk, 0)
                p.telemetry.revives_done += 1
                revived += 1
        return revived

    def _grave_to_hand(self, side: int, count: int = 1, disc: int = 1, cap: int = 99) -> int:
        """
        Recovers highest-mana Monster or Spell <= cap to hand using exact Unity V2 parity:
          - Reverse iteration (LIFO: most recent entry breaks mana ties)
          - Allows Monster or Spell cards (excludes tokens id <= 0 or >= 9000)
        """
        p = self.players[side]
        got = 0
        cap_v = int(cap) if (cap is not None and int(cap) > 0) else 99
        cov_rev = p.active_covenant_ops()
        cov_disc = int(cov_rev.get("rew_revive_disc", 0)) if cov_rev else 0
        for _ in range(count):
            if len(p.hand) >= p.hand_limit():
                break
            best_i = -1
            best_m = -1
            for i in range(len(p.graveyard) - 1, -1, -1):
                cid = p.graveyard[i]
                if cid <= 0 or cid >= 9000:
                    continue
                c = self.db.get(cid)
                if c.type in ("monster", "spell") and c.mana <= cap_v and c.mana > best_m:
                    best_m = c.mana
                    best_i = i
            if best_i < 0:
                break
            cid = p.graveyard.pop(best_i)
            p.add_to_hand(cid, cost_mod=-(disc + cov_disc))
            p.telemetry.grave_returns += 1
            got += 1
        return got

    def _detonate_dots(self, side: int, mult: int = 1, extra_dmg: int = 0, leech: bool = False) -> None:
        """Option A Locked Detonate DoTs: Burn=12, Bleed=10, Poison=9, Contagion=6 (consumes detonated DoTs)."""
        p = self.players[side]
        opp = self.players[1 - side]
        total = 0
        for eu in list(opp.board_units()):
            burst = (
                (12 if eu.burn > 0 else 0)
                + (10 if eu.bleed > 0 else 0)
                + (9 if eu.poison > 0 else 0)
                + (6 if eu.contagion_turns > 0 else 0)
            )
            if burst > 0 or extra_dmg > 0:
                if burst > 0:
                    eu.burn = 0
                    eu.burn_turns = 0
                    eu.bleed = 0
                    eu.bleed_turns = 0
                    eu.poison = 0
                    eu.contagion_turns = 0
                dot = burst * max(1, mult) + extra_dmg
                total += self._damage_unit(1 - side, eu, dot, source_side=side, is_dot=True)
        if leech and total > 0:
            p.heal_hp(pct_of(total, 50))

    def _shuffle_cycle_deck(
        self,
        deck_ids: List[int],
        skip_leader: bool = False,
        skip_covenant: bool = False,
        min_covenant_tier: int = 0,
    ) -> List[int]:
        """
        Infinite Shuffle-Bag with Anti-Clump Golden-Ratio spacing:
        - Every card in the 40-card deck appears once per cycle before reshuffling (zero skipped monsters!)
        - Duplicate copies (x2) naturally appear 2x more often, spaced cleanly so copies don't clump
        - On Cycle 2+, already-active/destroyed 1-time Leaders & equal/lower-tier Covenants are omitted so they never clog hand
        """
        bag: List[int] = []
        for cid in deck_ids:
            c = self.db.get(cid)
            if skip_leader and c.type == "leader":
                continue
            if c.type == "covenant" and (skip_covenant or (min_covenant_tier > 0 and int(c.tier) < min_covenant_tier)):
                continue
            bag.append(cid)
        if not bag:
            bag = list(deck_ids)
        self.rng.shuffle(bag)
        # Anti-clump spacing pass: avoid adjacent identical copies inside a cycle
        n = len(bag)
        for i in range(1, n):
            if bag[i] == bag[i - 1]:
                # Pick a clean swap target that doesn't create a new adjacent pair
                for _ in range(6):
                    j = self.rng.randrange(n)
                    if bag[j] != bag[i] and (j == 0 or bag[j - 1] != bag[i]) and (j == n - 1 or bag[j + 1] != bag[i]):
                        bag[i], bag[j] = bag[j], bag[i]
                        break
        return bag

    def _hs_summon_from_deck(
        self,
        side: int,
        min_t: int,
        max_t: int,
        prefer_tribe: Optional[int] = None,
        slot_pref: Optional[int] = None,
        strict_slot: bool = False,
        haste: bool = False,
    ) -> Optional[MonsterUnit]:
        p = self.players[side]
        if p.board_count() >= p.board_limit():
            return None
        tgt_slot = None
        if slot_pref is not None and 0 <= slot_pref < BOARD_SLOTS and p.board[slot_pref] is None and p.lane_locked_turns[slot_pref] <= 0:
            tgt_slot = slot_pref
        elif not strict_slot:
            empties = p.empty_slots()
            if empties:
                tgt_slot = empties[0]
        if tgt_slot is None:
            return None
        cands = []
        for idx, cid in enumerate(p.deck):
            cd = self.db.get(cid)
            if cd.type == "monster" and min_t <= int(cd.tier) <= max_t:
                tr_match = 1 if (prefer_tribe is not None and int(cd.tribe) == prefer_tribe) else 0
                cands.append((tr_match, int(cd.tier), int(cd.atk), -int(cid), idx, cd))
        if not cands:
            return None
        cands.sort(reverse=True)
        _, _, _, _, pick_idx, pick_cd = cands[0]
        p.deck.pop(pick_idx)
        su = self._summon_monster(side, pick_cd, tgt_slot, is_clone=False)
        if su is not None:
            su.hidden_stance_mode = 0
            if haste and not su.is_barrier:
                su.haste = True
                su.can_attack = True
        return su

    def _hs_entomb_top_from_deck(self, side: int) -> int:
        p = self.players[side]
        cands = [(int(self.db.get(cid).tier), int(self.db.get(cid).atk), -int(cid), idx, cid) for idx, cid in enumerate(p.deck) if self.db.get(cid).type == "monster"]
        if not cands:
            return 0
        cands.sort(reverse=True)
        _, _, _, pick_idx, pick_cid = cands[0]
        p.deck.pop(pick_idx)
        p.graveyard.append(pick_cid)
        return int(pick_cid)

    def _hs_recover_from_grave(self, side: int, want_type: str = "monster", min_t: int = 1, max_t: int = 7, latest: bool = True, cost_mod: int = 0) -> bool:
        p = self.players[side]
        if len(p.hand) >= p.hand_limit():
            return False
        pick_idx = -1
        if latest:
            for idx in range(len(p.graveyard) - 1, -1, -1):
                cd = self.db.get(p.graveyard[idx])
                if cd.type == want_type and (want_type != "monster" or (min_t <= int(cd.tier) <= max_t)):
                    pick_idx = idx
                    break
        else:
            cands = []
            for idx, cid in enumerate(p.graveyard):
                cd = self.db.get(cid)
                if cd.type == want_type and (want_type != "monster" or (min_t <= int(cd.tier) <= max_t)):
                    cands.append((int(cd.tier), int(cd.atk), -int(cid), idx))
            if cands:
                cands.sort(reverse=True)
                pick_idx = cands[0][3]
        if pick_idx < 0:
            return False
        cid = p.graveyard.pop(pick_idx)
        p.add_to_hand(cid, cost_mod=cost_mod)
        return True

    def _hs_revive_from_grave(self, owner_side: int, grave_side: int, min_t: int, max_t: int, latest: bool = False, slot_pref: Optional[int] = None, haste: bool = False) -> Optional[MonsterUnit]:
        p = self.players[owner_side]
        gp = self.players[grave_side]
        if p.board_count() >= p.board_limit():
            return None
        tgt_slot = slot_pref if (slot_pref is not None and 0 <= slot_pref < BOARD_SLOTS and p.board[slot_pref] is None and p.lane_locked_turns[slot_pref] <= 0) else None
        if tgt_slot is None:
            empties = p.empty_slots()
            if not empties:
                return None
            tgt_slot = empties[0]
        pick_idx = -1
        if latest:
            for idx in range(len(gp.graveyard) - 1, -1, -1):
                cd = self.db.get(gp.graveyard[idx])
                if cd.type == "monster" and min_t <= int(cd.tier) <= max_t:
                    pick_idx = idx
                    break
        else:
            cands = []
            for idx, cid in enumerate(gp.graveyard):
                cd = self.db.get(cid)
                if cd.type == "monster" and min_t <= int(cd.tier) <= max_t:
                    cands.append((int(cd.tier), int(cd.atk), -int(cid), idx))
            if cands:
                cands.sort(reverse=True)
                pick_idx = cands[0][3]
        if pick_idx < 0:
            return None
        cid = gp.graveyard.pop(pick_idx)
        su = self._summon_monster(owner_side, self.db.get(cid), tgt_slot, is_resurrected=True)
        if su is not None:
            su.hidden_stance_mode = 0
            if haste and not su.is_barrier:
                su.haste = True
                su.can_attack = True
        return su

    def _hs_revive_specific_from_grave(self, owner_side: int, grave_side: int, target_cid: int) -> Optional[MonsterUnit]:
        p = self.players[owner_side]
        gp = self.players[grave_side]
        if p.board_count() >= p.board_limit():
            return None
        empties = p.empty_slots()
        if not empties:
            return None
        pick_idx = -1
        for idx in range(len(gp.graveyard) - 1, -1, -1):
            if int(gp.graveyard[idx]) == int(target_cid):
                pick_idx = idx
                break
        if pick_idx < 0:
            return None
        cid = gp.graveyard.pop(pick_idx)
        su = self._summon_monster(owner_side, self.db.get(cid), empties[0], is_resurrected=True)
        if su is not None:
            su.hidden_stance_mode = 0
        return su

    def _hs_spell_is_damage(self, kind: str) -> bool:
        k = (kind or "").lower()
        if not k:
            return False
        if any(x in k for x in ("half_dmg", "damage_cap", "aoe_ally", "aoe_burn_all", "aoe_bleed_all", "aoe_contagion_all", "swarm_spark", "summon_spark", "tactical_edge", "tempest_strike", "twin_battle_tempo")):
            return False
        return any(w in k for w in ("dmg", "aoe", "bolt", "cleave", "blast", "strike", "slam", "volley", "nova", "storm", "meteor", "firestorm", "inferno", "cataclysm", "apocalypse", "detonate", "pyroclasm", "scorch", "splash", "snipe", "cannon", "blaze", "spark", "exec", "kill", "punish", "retribution", "vengeful", "necro_siphon", "corpse_explosion", "divine_power_burst", "bounty_strike", "flank_crush", "final_stampede", "hp_lead_strike", "altar_of_souls"))

    def _hs_spell_is_aoe_or_face(self, kind: str) -> bool:
        k = (kind or "").lower()
        if not k or "aoe_ally" in k:
            return False
        return any(w in k for w in ("aoe", "face", "dmg_leader", "all_enemies", "firestorm", "tempest", "nova", "starstorm", "starfall", "starfire", "cataclysm", "apocalypse", "volley", "meteor", "mind_storm", "barrier_sum", "swarm_detonation", "total_board_def", "chain_spark", "arcane_bolt", "divine_power_burst", "random_bolts", "triple_blaze", "flank_crush", "dmg_enemy_center", "ember_splash", "arcane_cleave", "def_slam_cleave", "pyroclasm", "final_stampede", "hp_lead_strike_leader", "altar_of_souls"))

    def _hs_tutor_spell(self, side: int, min_t: int, max_t: int, cheapest: bool = False, cost_mod: int = 0) -> bool:
        p = self.players[side]
        if len(p.hand) >= p.hand_limit():
            return False
        cands = []
        for idx, cid in enumerate(p.deck):
            cd = self.db.get(cid)
            if cd is not None and cd.type == "spell" and min_t <= int(cd.tier) <= max_t:
                key = (-int(cd.mana), -int(cid)) if cheapest else (int(cd.mana), -int(cid))
                cands.append((key, idx, cid))
        if not cands:
            return False
        cands.sort(reverse=True)
        _, pick_idx, pick_cid = cands[0]
        p.deck.pop(pick_idx)
        p.add_to_hand(pick_cid, cost_mod=cost_mod)
        return True

    def _hs_unit_has_active_skill(self, u: MonsterUnit) -> bool:
        return bool(u is not None and any(not str(a.get("kind", "")).startswith("arm_stance_") for a in (u.actives or [])))

    def _hs_card_has_active_skill(self, cd: CardDef) -> bool:
        return bool(cd is not None and cd.type == "monster" and any(not str(a.get("kind", "")).startswith("arm_stance_") for a in (cd.actives or [])))

    def _hs_tutor_skill_monster(self, side: int, min_t: int, max_t: int, cost_mod: int = 0) -> bool:
        p = self.players[side]
        if len(p.hand) >= p.hand_limit():
            return False
        cands = []
        for idx, cid in enumerate(p.deck):
            cd = self.db.get(cid)
            if self._hs_card_has_active_skill(cd) and min_t <= int(cd.tier) <= max_t:
                cands.append((int(cd.tier), int(cd.atk), -int(cid), idx, cid))
        if not cands:
            return False
        cands.sort(reverse=True)
        _, _, _, pick_idx, pick_cid = cands[0]
        p.deck.pop(pick_idx)
        p.add_to_hand(pick_cid, cost_mod=cost_mod)
        return True

    def _hs_summon_skill_from_deck(self, side: int, min_t: int, max_t: int) -> Optional[MonsterUnit]:
        p = self.players[side]
        empties = p.empty_slots()
        if not empties or p.board_count() >= p.board_limit():
            return None
        cands = []
        for idx, cid in enumerate(p.deck):
            cd = self.db.get(cid)
            if self._hs_card_has_active_skill(cd) and min_t <= int(cd.tier) <= max_t:
                cands.append((int(cd.tier), int(cd.atk), -int(cid), idx, cd))
        if not cands:
            return None
        cands.sort(reverse=True)
        _, _, _, pick_idx, pick_cd = cands[0]
        p.deck.pop(pick_idx)
        su = self._summon_monster(side, pick_cd, empties[0], is_clone=False)
        if su is not None:
            su.hidden_stance_mode = 0
        return su

    def _hs_spell_is_damage(self, kind: str) -> bool:
        k = (kind or "").lower()
        if not k:
            return False
        if any(x in k for x in ("half_dmg", "damage_cap", "aoe_ally", "aoe_burn_all", "aoe_bleed_all", "aoe_contagion_all", "swarm_spark", "summon_spark", "tactical_edge", "tempest_strike", "twin_battle_tempo")):
            return False
        return any(w in k for w in ("dmg", "aoe", "bolt", "cleave", "blast", "strike", "slam", "volley", "nova", "storm", "meteor", "firestorm", "inferno", "cataclysm", "apocalypse", "detonate", "pyroclasm", "scorch", "splash", "snipe", "cannon", "blaze", "spark", "exec", "kill", "punish", "retribution", "vengeful", "necro_siphon", "corpse_explosion", "divine_power_burst", "bounty_strike", "flank_crush", "final_stampede", "hp_lead_strike", "altar_of_souls"))

    def _hs_spell_is_aoe_or_face(self, kind: str) -> bool:
        k = (kind or "").lower()
        if not k or "aoe_ally" in k:
            return False
        return any(w in k for w in ("aoe", "face", "dmg_leader", "all_enemies", "firestorm", "tempest", "nova", "starstorm", "starfall", "starfire", "cataclysm", "apocalypse", "volley", "meteor", "mind_storm", "barrier_sum", "swarm_detonation", "total_board_def", "chain_spark", "arcane_bolt", "divine_power_burst", "random_bolts", "triple_blaze", "flank_crush", "dmg_enemy_center", "ember_splash", "arcane_cleave", "def_slam_cleave", "pyroclasm", "final_stampede", "hp_lead_strike_leader", "altar_of_souls"))

    def _hs_tutor_spell(self, side: int, min_t: int, max_t: int, cheapest: bool = False, cost_mod: int = 0) -> bool:
        p = self.players[side]
        if len(p.hand) >= p.hand_limit():
            return False
        cands = []
        for idx, cid in enumerate(p.deck):
            cd = self.db.get(cid)
            if cd is not None and cd.type == "spell" and min_t <= int(cd.tier) <= max_t:
                key = (-int(cd.mana), -int(cid)) if cheapest else (int(cd.mana), -int(cid))
                cands.append((key, idx, cid))
        if not cands:
            return False
        cands.sort(reverse=True)
        _, pick_idx, pick_cid = cands[0]
        p.deck.pop(pick_idx)
        p.add_to_hand(pick_cid, cost_mod=cost_mod)
        return True

    def _draw_card(self, side: int, check_deckout: bool = True) -> None:
        p = self.players[side]
        if not p.deck:
            # Infinite Shuffle-Bag: NO Deck-Out loss! Refill a fresh shuffled cycle while keeping Graveyard intact!
            _min_cov_t = (int(self.db.get(p.covenant_card_id).tier) + 1) if (p.covenant_active and p.covenant_card_id > 0) else 0
            p.deck = self._shuffle_cycle_deck(
                p.base_deck,
                skip_leader=(p.leader_active or p.leader_exorcised),
                skip_covenant=p.covenant_destroyed,
                min_covenant_tier=_min_cov_t,
            )
            p.deck_cycles += 1
        _cov_drw = p.active_covenant_ops()
        if _cov_drw and _cov_drw.get("cov_draw_from_opp_deck"):
            opp_d = self.players[1 - side]
            if opp_d.deck:
                cid = opp_d.deck.pop()
                p.add_to_hand(cid, drawn_turn=(self.turn if check_deckout else 0), is_copied=True)
                p.telemetry.cards_drawn += 1
                p.telemetry.clones_made += 1
            return
        if _cov_drw and _cov_drw.get("ban_own_deck_draw"):
            return
        if not p.deck:
            return
        cid = p.deck.pop()
        p.add_to_hand(cid, drawn_turn=(self.turn if check_deckout else 0))
        p.telemetry.cards_drawn += 1
        if self.turn <= 3 and self.db.get(cid).type in ("leader", "covenant"):
            p.telemetry.cf_early_special = True
        # V4.5 Leader #43 SF & V5.0 Mirage #683: when opponent draws an extra card (not turn-start draw)
        if not check_deckout and self.turn >= 1:
            _mon.mon_on_extra_draw(self, side)
            if self.active == side:
                self._trigger_hidden_stances(1 - side, "extra_draw")
            opp_dr = self.players[1 - side]
            if self._leader_aura_on(1 - side) and opp_dr.leader_ops and opp_dr.leader_opp_xdraw_copy_turn != self.turn:
                _osp_dr = opp_dr.leader_ops.get("sf_passive") or {}
                if _osp_dr.get("kind") == "sf_opp_extra_draw_copy_once" and len(opp_dr.hand) < opp_dr.hand_limit():
                    if any(self._unit_matches_leader_sf(1 - side, eu) for eu in opp_dr.board_units()):
                        opp_dr.leader_opp_xdraw_copy_turn = self.turn
                        opp_dr.add_to_hand(cid, is_copied=True)
                        opp_dr.telemetry.clones_made += 1

    # ------------------------------------------------------------------
    # Smart Targeting Helpers
    # ------------------------------------------------------------------
    def _best_enemy_unit(self, side: int, max_mana: int = 99) -> Optional[MonsterUnit]:
        cands = [
            u for u in self.players[1 - side].board_units()
            if not u.stealth and not u.is_spy and u.mana <= max_mana
        ]
        if not cands:
            return None
        return max(cands, key=lambda u: u.atk * 2 + u.deff + (10 if u.taunt else 0))

    def _pick_enemy_target(self, side: int, slot: int, max_mana: int = 99) -> Optional[MonsterUnit]:
        opp = self.players[1 - side]
        if 0 <= slot < BOARD_SLOTS:
            u = opp.board[slot]
            if u is not None and not u.stealth and not u.is_spy and u.mana <= max_mana:
                return u
        return self._best_enemy_unit(side, max_mana=max_mana)

    def _pick_ability_enemy(
        self, side: int, slot: int, max_mana: int = 99, non_barrier: bool = False, non_locked: bool = False
    ) -> Optional[MonsterUnit]:
        """Picks an enemy monster valid for an Active Ability (strictly respects ability_immune & stealth)."""
        opp = self.players[1 - side]
        def _ok(eu: Optional[MonsterUnit]) -> bool:
            if eu is None or eu.stealth or eu.is_spy or eu.is_ability_immune() or eu.mana > max_mana:
                return False
            if non_barrier and eu.is_barrier:
                return False
            if non_locked and eu.atk_locked:
                return False
            return True
        if 0 <= slot < BOARD_SLOTS and _ok(opp.board[slot]):
            return opp.board[slot]
        cands = [eu for eu in opp.board_units() if _ok(eu)]
        if not cands:
            return None
        return max(cands, key=lambda eu: eu.atk * 2 + eu.deff)

    def _best_ally_unit(
        self, side: int, exclude: Optional[MonsterUnit] = None, non_barrier: bool = False, max_mana: int = 99
    ) -> Optional[MonsterUnit]:
        cands = [
            u for u in self.players[side].board_units()
            if u is not exclude and not u.is_spy and u.mana <= max_mana and (not non_barrier or not u.is_barrier)
        ]
        if not cands:
            return None
        return max(cands, key=lambda u: u.atk * 2 + u.deff)

    def _pick_ally_target(
        self,
        side: int,
        slot: int,
        exclude: Optional[MonsterUnit] = None,
        non_barrier: bool = False,
        max_mana: int = 99,
        caster: Optional[MonsterUnit] = None,
        prefer_lb: bool = False,
    ) -> Optional[MonsterUnit]:
        p = self.players[side]
        if 0 <= slot < BOARD_SLOTS:
            u = p.board[slot]
            if (
                u is not None
                and u is not exclude
                and not u.is_spy
                and u.mana <= max_mana
                and (not non_barrier or not u.is_barrier)
            ):
                return u
        if prefer_lb:
            lbs = [
                au for au in p.board_units()
                if au is not exclude and not au.is_spy and any(str(pa.get("kind", "")).startswith("lb_") for pa in au.passives)
            ]
            if lbs:
                return lbs[0]
        best = self._best_ally_unit(side, exclude=exclude, non_barrier=non_barrier, max_mana=max_mana)
        return best if best is not None else caster

    def _find_devour_target(
        self, side: int, caster: MonsterUnit, max_cost: int = 3, target_slot: int = -1
    ) -> Optional[Tuple[int, MonsterUnit]]:
        # Unity CombatSystem.cs:1185,2934 parity: SingleEnemy strictly (enemy monster with mana <= max_cost)
        opp = self.players[1 - side]
        if 0 <= target_slot < BOARD_SLOTS:
            eu = opp.board[target_slot]
            if eu is not None and eu.mana <= max_cost and not eu.stealth and not eu.is_spy:
                return (1 - side, eu)
        opp_cands = [
            u for u in opp.board_units()
            if u.mana <= max_cost and not u.stealth and not u.is_spy
        ]
        if opp_cands:
            best_e = max(opp_cands, key=lambda u: u.atk + u.deff)
            return (1 - side, best_e)
        return None

    def _record_turn_excitement(self, side: int) -> None:
        p = self.players[side]
        t = p.telemetry
        if self._turn_dmg > t.max_turn_dmg:
            t.max_turn_dmg = self._turn_dmg
            t.peak_turn_num = self.turn
        if self._turn_dmg >= 120:
            self._add_highlight(side, "Mega_Burst_Turn")
        if self._turn_kills >= 3:
            t.multi_kill_turns += 1
            self._add_highlight(side, "Multi_Kill_Sweep")

        for u in p.board_units():
            ea = self._effective_atk(side, u)
            if ea > t.max_unit_atk:
                t.max_unit_atk = ea
            if u.deff > t.max_unit_def:
                t.max_unit_def = u.deff

        # Check HP lead swing (when lead of >= 25 HP flips from one player to the other)
        hp_diff = self.players[0].hp - self.players[1].hp
        t.en_hp_turns += 1
        if abs(hp_diff) <= 100:
            t.en_close_hp_turns += 1
        new_leader = 0 if hp_diff >= 25 else (1 if hp_diff <= -25 else self._lead_side)
        lead_swing = 0
        if new_leader in (0, 1) and self._lead_side in (0, 1) and new_leader != self._lead_side:
            lead_swing = 1
            self.players[0].telemetry.lead_swings += 1
            self.players[1].telemetry.lead_swings += 1
        if new_leader in (0, 1):
            self._lead_side = new_leader

        end_hand = len(p.hand)
        board_cnt = p.board_count()
        t.hand_sum_end += end_hand
        t.board_units_turn_sum += board_cnt
        if board_cnt == 0:
            t.empty_board_turns += 1
        if end_hand == 0:
            t.empty_hand_turns += 1

        # Pillar #16: Master Fun per-turn ultra-lightweight counters (Lockout, Stalemate, 6-Lane Occupancy, Active Env, Peak Aether)
        if p.max_mana > t.mf_peak_aether:
            t.mf_peak_aether = p.max_mana
        for _sl_i in range(BOARD_SLOTS):
            _bu = p.board[_sl_i]
            if _bu is not None:
                t.mf_lane_occ[_sl_i] += 1
                if not _bu.is_barrier and not _bu.is_spy:
                    t.mf_active_unit_turns += 1
                    if _bu.frozen > 0 or _bu.silenced > 0 or _bu.rooted > 0:
                        t.mf_lockout_unit_turns += 1
        if self._turn_kills == 0 and self._turn_face_dmg <= 10 and (board_cnt + self.players[1 - side].board_count()) >= 2:
            t.mf_stalemate_turns += 1
        if 0 <= self.env_id < 10:
            self.players[0].telemetry.mf_env_active_turns[self.env_id] += 1
        self._mf_state_history.append((self.turn, self.players[0].hp, self.players[1].hp, self.players[0].board_count(), self.players[1].board_count()))

        # Pillar #1 Game Pace per-turn counters (distinguishing strategic setup vs true dead turns!)
        if p.cards_played_turn == 0:
            t.pace_zero_card_turns += 1
        # Pillar #5 Resource Economy exact turn mana conservation (available = spent + leftover)
        self._turn_recorded = True
        _m_spent = max(0, int(self._turn_mana_spent))
        self._turn_mana_spent = 0
        _m_left = max(0, int(p.mana) + int(p.temp_mana))
        _m_avail = _m_spent + _m_left
        t.re_mana_avail += _m_avail
        t.re_mana_spent += _m_spent
        t.re_mana_wasted += _m_left
        if _m_left > 0:
            t.re_turns_unspent += 1
        if self.turn <= 5:
            t.re_early_mana_avail += _m_avail
            t.re_early_mana_spent += _m_spent
        _tb = min(14, max(0, self.turn - 1))
        t.re_turn_mana_avail[_tb] += _m_avail
        t.re_turn_mana_spent[_tb] += _m_spent
        t.re_turn_mana_cnt[_tb] += 1
        # V4.5 Pillar #4: Full T1..T20 Mana, Wasted, Aether, and Hand curve
        _tb20 = min(19, max(0, self.turn - 1))
        t.dm_turn_mana_avail[_tb20] += _m_avail
        t.dm_turn_mana_spent[_tb20] += _m_spent
        t.dm_turn_aether_sum[_tb20] += int(p.max_mana)
        t.dm_turn_hand_sum[_tb20] += len(p.hand)
        t.dm_turn_cnt[_tb20] += 1
        turn_acts = (1 if p.sacrificed_this_turn else 0) + (1 if p.aether_drawn_this_turn else 0) + p.cards_played_turn + self._pace_turn_skills + self._pace_turn_attacks
        t.pace_total_actions += turn_acts
        if turn_acts == 0:
            t.pace_dead_turns += 1
        _dec_chain = (1 if p.sacrificed_this_turn else 0) + (1 if p.aether_drawn_this_turn else 0) + p.cards_played_turn + self._pace_turn_skills
        t.si_decision_chain_sum += _dec_chain
        if _dec_chain >= 2:
            t.si_multi_action_turns += 1
        is_impact = (self._turn_kills >= 1) or (self._turn_dmg >= 30) or (lead_swing > 0) or (self._turn_highlights > 0)
        if is_impact:
            if self._pace_last_impact_turn > 0:
                t.pace_impact_gaps_sum += max(0, self.turn - self._pace_last_impact_turn)
                t.pace_impact_gaps_cnt += 1
            self._pace_last_impact_turn = self.turn
        self._hp_history.append((self.turn, self.players[0].hp, self.players[1].hp))
        if self.turn <= 30:
            start_h = getattr(self, "_turn_start_hand", end_hand)
            # Per-turn Excitement Index (0..100) for real Turn 1 -> Endgame excitement curve!
            min_hp = min(self.players[0].hp, self.players[1].hp)
            hp_gap = abs(self.players[0].hp - self.players[1].hp)
            dmg_pts = min(38, int(round(self._turn_dmg * 0.45)))
            kill_pts = min(24, self._turn_kills * 9)
            swing_pts = 22 if lead_swing else 0
            hi_pts = min(16, self._turn_highlights * 7)
            if hp_gap <= 110:
                tension_pts = min(20, max(0, int((LEADER_HP - min_hp) // 24)))
            else:
                tension_pts = min(10, max(0, int((LEADER_HP - min_hp) // 55)))
            board_pts = min(8, (self.players[0].board_count() + self.players[1].board_count()))
            turn_exc = max(6, min(100, 6 + dmg_pts + kill_pts + swing_pts + hi_pts + tension_pts + board_pts))
            self._turn_events.append((self.turn, self._turn_dmg, self._turn_kills, lead_swing, self._turn_highlights, start_h, end_hand, turn_exc, board_cnt))

    def _finish(self, winner: int, reason: str) -> None:
        if not self.done and not self._turn_recorded:
            self._record_turn_excitement(self.active)
        self.done = True
        self.winner = int(winner)
        self.win_reason = reason

        # Compute Decisive Lead Turn & Garbage Time (turns spent past no-return >=220 HP + board lead)
        dec_turn = self.turn
        garbage_turns = 0
        if winner in (0, 1) and self._hp_history:
            w_idx = 1 if winner == 0 else 2
            l_idx = 2 if winner == 0 else 1
            last_contested = -1
            for i_h, h_row in enumerate(self._hp_history):
                if (h_row[w_idx] - h_row[l_idx]) < 60:
                    last_contested = i_h
            if last_contested + 1 < len(self._hp_history):
                dec_turn = self._hp_history[last_contested + 1][0]
            else:
                dec_turn = self.turn
        if winner in (0, 1) and self._mf_state_history:
            w_hp_i = 1 if winner == 0 else 2
            l_hp_i = 2 if winner == 0 else 1
            w_bd_i = 3 if winner == 0 else 4
            l_bd_i = 4 if winner == 0 else 3
            last_hope = -1
            for i_m, m_row in enumerate(self._mf_state_history):
                if (m_row[w_hp_i] - m_row[l_hp_i]) < 220 or m_row[w_bd_i] < m_row[l_bd_i]:
                    last_hope = i_m
            if last_hope + 1 < len(self._mf_state_history):
                no_return_turn = self._mf_state_history[last_hope + 1][0]
                garbage_turns = max(0, self.turn - no_return_turn)

        self.players[0].telemetry.mf_garbage_turns = garbage_turns
        if winner in (0, 1) and reason == "CommanderHP":
            wt_mf = self.players[winner].telemetry
            lt_mf = self.players[1 - winner].telemetry
            w_bd = self.players[winner].board_count()
            l_bd = self.players[1 - winner].board_count()
            tot_face = max(1, wt_mf.dmg_to_face)
            non_atk_face = wt_mf.vc_face_by_ch[1] + wt_mf.vc_face_by_ch[2] + wt_mf.vc_face_by_ch[3] + wt_mf.vc_face_by_ch[4]
            if l_bd > w_bd and (self._vc_kill_channel in (1, 2, 3, 4) or (non_atk_face * 100 >= tot_face * 55)):
                lt_mf.mf_solitaire_loss = 1

        for s in (0, 1):
            p = self.players[s]
            t = p.telemetry
            if p.max_mana > t.mf_peak_aether:
                t.mf_peak_aether = p.max_mana
            t.final_hp = p.hp
            t.max_hp_end = p.max_hp
            t.cu_hand_end_remaining = len(p.hand)
            t.cu_deck_cycles_done = max(0, p.deck_cycles - 1)
            t.vc_kill_channel = self._vc_kill_channel if reason == "CommanderHP" else 5
            t.vc_final_turn_face_dmg = self._turn_face_dmg
            t.vc_end_board_cnt = p.board_count()
            t.pace_first_summon = self._pace_first_summon
            t.pace_first_attack = self._pace_first_attack
            t.pace_first_death = self._pace_first_death
            t.pace_first_defense = self._pace_first_defense
            t.pace_decisive_turn = dec_turn
            for su in p.board_units():
                if not su.is_token and not su.is_spy:
                    t.units_survived_end += 1
                    t.units_survived_rounds_sum += su.own_turns_survived
            if winner == s:
                t.comeback_deficit = self._max_deficit[s]
                t.clutch_win = (0 < p.hp <= int(LEADER_HP * 0.15))
                if t.comeback_deficit >= 120:
                    t.highlight_tags["Comeback_120HP"] = t.highlight_tags.get("Comeback_120HP", 0) + 1
                if t.clutch_win:
                    t.highlight_tags["Clutch_Finish"] = t.highlight_tags.get("Clutch_Finish", 0) + 1
            # Compute Match Excitement Score (0..100 integer!)
            opp_t = self.players[1 - s].telemetry
            swings = t.lead_swings
            cb = max(self._max_deficit[0] if winner == 0 else 0, self._max_deficit[1] if winner == 1 else 0)
            clutch = 1 if (winner in (0, 1) and 0 < self.players[winner].hp <= int(LEADER_HP * 0.15)) else 0
            peak_b = max(t.max_turn_dmg, opp_t.max_turn_dmg)
            hi_tot = t.highlight_triggers + opp_t.highlight_triggers
            mk_tot = t.multi_kill_turns + opp_t.multi_kill_turns
            pace_b = 12 if (8 <= self.turn <= 22) else 4
            score = (
                pace_b
                + min(28, swings * 14)
                + min(22, int(cb // 8))
                + (16 if clutch else 0)
                + min(14, int(max(0, peak_b - 60) // 8))
                + min(12, mk_tot * 6)
                + min(16, hi_tot * 3)
            )
            t.excitement_score = min(100, max(5, int(score)))

    def get_result(self) -> MatchResult:
        return MatchResult(
            winner=self.winner,
            turns=self.turn,
            win_reason=self.win_reason or "Incomplete",
            telemetry=(self.players[0].telemetry, self.players[1].telemetry),
            final_hp=(self.players[0].hp, self.players[1].hp),
            decks=self._initial_decks,
            turn_events=self._turn_events,
        )

    # ------------------------------------------------------------------
    # Compact Normalized Observation Vector (OBS_DIM = 220)
    #   0..159  : Legacy core state (100% preserved for zero-forgetting upgrade)
    #   160..177: Ally board passive/trait lights (6 slots x 3 raw 0/1 flags)
    #   178..219: Enemy board passive/active/status lights (6 slots x 7 raw flags)
    # ------------------------------------------------------------------
    def get_obs(self, side: Optional[int] = None) -> np.ndarray:
        s = self.active if side is None else side
        p = self.players[s]
        opp = self.players[1 - s]
        obs = np.zeros(OBS_DIM, dtype=np.float32)

        # Global scalars (0..19)
        obs[0] = p.hp / 500.0
        obs[1] = opp.hp / 500.0
        obs[2] = min(5.0, (p.mana + p.temp_mana) / 10.0)
        obs[3] = min(5.0, p.max_mana / 10.0)
        obs[4] = min(5.0, opp.max_mana / 10.0)
        obs[5] = len(p.hand) / 7.0
        obs[6] = len(opp.hand) / 7.0
        obs[7] = len(p.deck) / float(DECK_SIZE)
        obs[8] = len(opp.deck) / float(DECK_SIZE)
        obs[9] = len(p.graveyard) / 30.0
        obs[10] = len(opp.graveyard) / 30.0
        obs[11] = min(1.0, self.turn / 40.0)
        obs[12] = 1.0 if p.sacrificed_this_turn else 0.0
        obs[13] = 1.0 if self._leader_aura_on(s) else 0.0
        obs[14] = 1.0 if p.covenant_active else 0.0
        obs[15] = 1.0 if self._leader_aura_on(1 - s) else 0.0
        obs[16] = 1.0 if opp.covenant_active else 0.0
        obs[17] = (self.env_id + 1) / 10.0 if self.env_id >= 0 else 0.0
        obs[18] = self.env_level / 3.0
        obs[19] = min(1.0, self.env_turns / 10.0)

        # Ally board: 6 slots x 9 features (20..73)
        idx = 20
        for sl in range(BOARD_SLOTS):
            u = p.board[sl]
            if u is not None:
                obs[idx] = 1.0
                obs[idx + 1] = self._effective_atk(s, u) / 35.0
                obs[idx + 2] = u.deff / 60.0
                obs[idx + 3] = 1.0 if u.can_attack and not u.attacked_this_turn else 0.0
                obs[idx + 4] = 1.0 if u.taunt else 0.0
                obs[idx + 5] = 1.0 if u.is_barrier else 0.0
                obs[idx + 6] = 1.0 if (u.frozen > 0 or u.silenced > 0) else 0.0
                obs[idx + 7] = (u.burn + u.poison + u.bleed) / 15.0
                obs[idx + 8] = len(u.actives) / 2.0
            idx += 9

        # Enemy board: 6 slots x 9 features (74..127)
        for sl in range(BOARD_SLOTS):
            u = opp.board[sl]
            if u is not None:
                obs[idx] = 1.0
                obs[idx + 1] = self._effective_atk(1 - s, u) / 35.0
                obs[idx + 2] = u.deff / 60.0
                obs[idx + 3] = 1.0 if u.taunt else 0.0
                obs[idx + 4] = 1.0 if u.stealth else 0.0
                obs[idx + 5] = 1.0 if u.is_barrier else 0.0
                obs[idx + 6] = 1.0 if u.is_spy else 0.0
                obs[idx + 7] = (u.burn + u.poison + u.bleed) / 15.0
                obs[idx + 8] = u.mana / 7.0
            idx += 9

        # Hand cards: up to 7 cards x 4 features (128..155) + 4 summary features (156..159)
        type_code = {"monster": 0.2, "spell": 0.4, "environment": 0.6, "leader": 0.8, "covenant": 1.0}
        avail = p.mana + p.temp_mana
        for h in range(MAX_HAND):
            if h < len(p.hand):
                hc = p.hand[h]
                c = self.db.get(hc.card_id)
                cost = self._effective_card_cost(s, hc)
                obs[idx] = type_code.get(c.type, 0.0)
                obs[idx + 1] = cost / 7.0
                obs[idx + 2] = 1.0 if cost <= avail else 0.0
                obs[idx + 3] = (c.atk + c.deff) / 70.0 if c.type == "monster" else (c.tier / 7.0)
            idx += 4

        obs[156] = p.board_count() / 6.0
        obs[157] = opp.board_count() / 6.0
        obs[158] = p.spell_power_temp / 10.0
        obs[159] = p.skill_bonus_temp / 10.0

        # Extended Pure-RL Passive/Active Indicator Lights (160..219, ZERO hardcoded biases)
        # Ally board passive lights: 6 slots x 3 features (160..177)
        idx = 160
        for sl in range(BOARD_SLOTS):
            u = p.board[sl]
            if u is not None:
                obs[idx] = 1.0 if (
                    u.double_strike or u.double_strike_temp or u.is_all_attack
                    or u.cleave_pct > 0 or u.bypass_pct > 0
                ) else 0.0
                obs[idx + 1] = 1.0 if (
                    u.turn_heal_def > 0 or u.turn_heal_hp > 0 or u.cleanse_aura_def > 0
                    or u.spell_power > 0 or u.spell_ping_dmg > 0 or u.skill_conduit > 0
                    or u.cost_discount_mode > 0 or u.on_spell_atk > 0 or u.on_spell_def > 0
                    or u.on_skill_atk > 0 or u.on_skill_def > 0 or u.on_death_atk > 0
                    or u.on_death_def > 0 or u.on_death_dmg > 0 or u.aura_weaken_opp > 0
                    or u.hydra_split_turn > 0 or u.ascend_turns > 0 or u.ascend_kills > 0
                    or u.grave_scale_atk > 0 or u.pack_atk > 0 or u.pack_def > 0
                ) else 0.0
                obs[idx + 2] = 1.0 if (
                    u.reflect_flat > 0 or u.reflect_pct > 0 or u.evasion_pct > 0
                    or u.spell_immune or u.status_immune or u.undying_ready
                    or u.life_leech_pct > 0 or u.dmg_reduce_flat > 0
                ) else 0.0
            idx += 3

        # Enemy board passive/active/status lights: 6 slots x 7 features (178..219)
        for sl in range(BOARD_SLOTS):
            u = opp.board[sl]
            if u is not None:
                obs[idx] = 1.0 if (u.double_strike or u.double_strike_temp or u.is_all_attack) else 0.0
                obs[idx + 1] = 1.0 if (
                    u.reflect_flat > 0 or u.reflect_pct > 0 or u.evasion_pct > 0
                    or u.spell_immune or u.status_immune or u.undying_ready or u.dmg_reduce_flat > 0
                ) else 0.0
                obs[idx + 2] = 1.0 if (
                    u.life_leech_pct > 0 or u.on_hit_burn > 0 or u.on_hit_poison > 0
                    or u.on_hit_bleed > 0 or u.enrage_atk > 0 or u.strip_buffs_bonus > 0
                ) else 0.0
                obs[idx + 3] = 1.0 if (
                    u.turn_heal_def > 0 or u.turn_heal_hp > 0 or u.cleanse_aura_def > 0
                    or u.spell_power > 0 or u.spell_ping_dmg > 0 or u.skill_conduit > 0
                    or u.cost_discount_mode > 0 or u.on_spell_atk > 0 or u.on_spell_def > 0
                    or u.on_skill_atk > 0 or u.on_skill_def > 0 or u.on_death_atk > 0
                    or u.on_death_def > 0 or u.on_death_dmg > 0 or u.aura_weaken_opp > 0
                    or u.hydra_split_turn > 0 or u.ascend_turns > 0 or u.ascend_kills > 0
                    or u.grave_scale_atk > 0 or u.pack_atk > 0 or u.pack_def > 0
                ) else 0.0
                obs[idx + 4] = 1.0 if (u.cleave_pct > 0 or u.bypass_pct > 0) else 0.0
                obs[idx + 5] = len(u.actives) / 2.0
                obs[idx + 6] = 1.0 if (u.frozen > 0 or u.silenced > 0 or u.rooted > 0) else 0.0
            idx += 7

        return obs
