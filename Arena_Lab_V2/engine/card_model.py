# -*- coding: utf-8 -*-
"""
Core data structures and Constitution constants for Arena_Lab_V2.
All stats, percentages, and damage values are strictly rounded to integers.
"""

from __future__ import annotations

import json
import os
from typing import Any, Dict, List, Optional, Tuple

# === Constitution Constants ===
LEADER_HP = 400
DECK_SIZE = 40
MAX_COPIES = 2
MAX_HAND = 7
BOARD_SLOTS = 6
CENTER_SLOTS = (2, 3)
FLANK_SLOTS = (0, 1, 4, 5)
BUFF_CAP_ATK = 10
BUFF_CAP_DEF = 15
MAX_MANA_CAP = 999  # Unbounded Aether (unless restricted by an explicit Covenant cap)
MAX_TURNS = 60

ELEMENTS = ("Fire", "Water", "Nature", "Electric", "Ice", "Earth", "Dark", "Light", "Air", "Sand")
TRIBES = ("Celestials", "Demons", "Undead", "Mages", "Warriors", "Abyssals", "Giants", "Hybrids", "Beasts", "Insects")
FACTIONS = TRIBES
PLAYSTYLES = ("Alpha", "Sparta", "Pyro", "Viper", "Bastion", "Mirage", "Hive", "Reaper", "Tactician", "Arcane")
ROLES = ("Attacker", "Assassin", "Defender", "Barrier", "Support", "Disruptor")

# Canonical 30 Evolution Condition Keys (index 0 = none, 1..30 = #1471..#1500)
EVO_COND_ENUM = (
    "",
    "ally_summons",          # 1471
    "self_attacks_survive",  # 1472
    "opp_lane_end_turn",     # 1473
    "ally_deaths",           # 1474
    "aether_well_actions",   # 1475
    "unspent_mana_eot",      # 1476
    "attack_wounded_enemy",  # 1477
    "turns_survived",        # 1478
    "self_kills",            # 1479
    "any_spells_cast",       # 1480
    "lower_hp_eot",          # 1481
    "self_buff_skill_used",  # 1482
    "self_dmg_taken",        # 1483
    "self_sac_ally_used",    # 1484
    "self_heal_skill_used",  # 1485
    "self_mana_lock_used",   # 1486
    "copy_effects_used",     # 1487
    "enemy_deaths",          # 1488
    "self_hits_commander",   # 1489
    "opp_spells_cast",       # 1490
    "wide_board_4_eot",      # 1491
    "full_def_eot",          # 1492
    "self_relocate_used",    # 1493
    "opp_abilities_used",    # 1494
    "ally_abilities_used",   # 1495
    "self_burn_skill_used",  # 1496
    "self_corpse_skill_used",# 1497
    "turn_summon_burst",     # 1498
    "low_hand_3_eot",        # 1499
    "spend_10_mana_turn",    # 1500
)
EVO_COND_TO_ID: Dict[str, int] = {k: i for i, k in enumerate(EVO_COND_ENUM)}

DEFAULT_CARDS_JSON = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "data", "cards_v2_2270.json")
)


def ri(value: float) -> int:
    """Strictly round any calculated numeric game value to the nearest integer."""
    return int(round(value))


def pct_of(base: int, pct: int) -> int:
    """Strictly integer-rounded percentage of an integer base stat or damage."""
    return int(round(base * pct / 100.0))


def extract_settled_deck_ids(data: Any, expected_len: int = DECK_SIZE) -> List[int]:
    """Extracts settled deck card IDs from a settled_deck.json payload (supporting V3 'cards' & legacy keys)."""
    if not isinstance(data, dict):
        return []
    raw = (
        data.get("cards")
        or data.get("deck")
        or data.get("deck_40_ids")
        or data.get("deck_ids")
        or data.get("deck_50_ids")
        or []
    )
    if not isinstance(raw, list):
        return []
    if expected_len > 0 and len(raw) != expected_len:
        return []
    return [int(x) for x in raw]


class CardDef:
    __slots__ = (
        "id", "type", "name", "element", "element_name", "tribe", "tribe_name",
        "playstyle", "playstyle_name", "role", "role_name", "tier", "mana",
        "atk", "deff", "is_barrier", "is_all_attack", "p_cnt", "a_cnt",
        "env_id", "leader_ops", "covenant_ops", "spell_ops", "passives", "actives",
        "is_evolving", "evo_cond", "evo_targets", "evo_desc", "evo_stages",
        "visual_family_id",
    )

    def __init__(self, raw: Dict[str, Any]) -> None:
        self.id: int = int(raw["id"])
        self.type: str = str(raw["type"])
        self.name: str = str(raw["name"])
        self.element: int = int(raw["element"])
        self.element_name: str = str(raw["element_name"])
        self.tribe: int = int(raw["tribe"])
        self.tribe_name: str = str(raw["tribe_name"])
        self.playstyle: int = int(raw["playstyle"])
        self.playstyle_name: str = str(raw["playstyle_name"])
        self.role: int = int(raw["role"])
        self.role_name: str = str(raw["role_name"])
        self.tier: int = int(raw["tier"])
        self.mana: int = int(raw["mana"])
        self.is_barrier: bool = bool(raw.get("is_barrier", False))
        # Hard Constitution rule: Barriers ALWAYS have 0 ATK and Neutral tribe (-1)
        self.atk: int = 0 if self.is_barrier else int(raw["atk"])
        self.deff: int = int(raw["def"])
        self.p_cnt: int = int(raw.get("p_cnt", 0))
        raw_actives = raw.get("actives", [])
        if self.is_barrier:
            # Barriers cannot have standard attack/target actives, EXCEPT V4.2 Hidden Dual-Stance triggers (`arm_stance_a`/`arm_stance_b`)
            self.actives: List[Dict[str, Any]] = [
                a for a in raw_actives if str(a.get("kind", "")) in ("arm_stance_a", "arm_stance_b")
            ]
            self.a_cnt: int = len(self.actives)
        else:
            self.actives = raw_actives
            self.a_cnt = int(raw.get("a_cnt", len(raw_actives)))
        self.env_id: int = int(raw.get("env_id", -1))
        self.visual_family_id: int = int(raw.get("visual_family_id", 0) or 0)
        self.leader_ops: Optional[Dict[str, Any]] = raw.get("leader_ops")
        self.covenant_ops: Optional[Dict[str, Any]] = raw.get("covenant_ops")
        self.spell_ops: Optional[Dict[str, Any]] = raw.get("spell_ops")
        self.passives: List[Dict[str, Any]] = raw.get("passives", [])
        self.is_all_attack: bool = any(p.get("kind") == "all_attack" for p in self.passives)
        self.is_evolving: bool = bool(raw.get("is_evolving", False))
        self.evo_cond: str = str(raw.get("evo_cond", "") or "")
        raw_t = raw.get("evo_targets")
        self.evo_targets: Tuple[int, int] = (int(raw_t[0]), int(raw_t[1])) if (isinstance(raw_t, (list, tuple)) and len(raw_t) >= 2) else (0, 0)
        self.evo_desc: str = str(raw.get("evo_desc", "") or "")
        self.evo_stages: List[Dict[str, Any]] = list(raw.get("evo_stages", [])) if self.is_evolving else []


class CardDB:
    """Fast in-memory database of all 1,500 compiled cards (IDs 1..1500)."""

    def __init__(self, json_path: str = DEFAULT_CARDS_JSON) -> None:
        with open(json_path, "r", encoding="utf-8") as f:
            payload = json.load(f)
        self.version: str = payload.get("version", "2.0")
        self.cards: Dict[int, CardDef] = {}
        self.all_ids: List[int] = []
        self.envs: List[int] = []
        self.leaders: List[int] = []
        self.covenants: List[int] = []
        self.spells: List[int] = []
        self.monsters: List[int] = []
        self.barriers: List[int] = []
        self.combat_monsters: List[int] = []
        self.evolving_monsters: List[int] = []
        self.by_element: Dict[int, List[int]] = {i: [] for i in range(10)}
        self.by_tribe: Dict[int, List[int]] = {i: [] for i in range(10)}
        self.by_style: Dict[int, List[int]] = {i: [] for i in range(10)}
        self.leaders_by_tribe: Dict[int, List[int]] = {i: [] for i in range(10)}

        for raw in payload["cards"]:
            c = CardDef(raw)
            self.cards[c.id] = c
            self.all_ids.append(c.id)
            if c.type == "environment":
                self.envs.append(c.id)
            elif c.type == "leader":
                self.leaders.append(c.id)
                if 0 <= c.tribe < 10:
                    self.leaders_by_tribe[c.tribe].append(c.id)
            elif c.type == "covenant":
                self.covenants.append(c.id)
            elif c.type == "spell":
                self.spells.append(c.id)
            elif c.type == "monster":
                self.monsters.append(c.id)
                if c.is_barrier:
                    self.barriers.append(c.id)
                else:
                    self.combat_monsters.append(c.id)
                if c.is_evolving:
                    self.evolving_monsters.append(c.id)
                if 0 <= c.element < 10:
                    self.by_element[c.element].append(c.id)
                if 0 <= c.tribe < 10:
                    self.by_tribe[c.tribe].append(c.id)
            if 0 <= c.playstyle < 10:
                self.by_style[c.playstyle].append(c.id)

        self.all_ids.sort()
        self.num_cards: int = len(self.all_ids)
        assert self.num_cards == 1500, f"Expected 1500 cards, found {self.num_cards}"

    def get(self, card_id: int) -> CardDef:
        return self.cards[card_id]


_SINGLETON_DB: Optional[CardDB] = None


def get_card_db(json_path: str = DEFAULT_CARDS_JSON) -> CardDB:
    global _SINGLETON_DB
    if _SINGLETON_DB is None:
        _SINGLETON_DB = CardDB(json_path)
    return _SINGLETON_DB


class HandCard:
    __slots__ = ("card_id", "cost_mod", "drawn_turn", "is_copied", "_evo_tax_amt", "_evo_tax_turn")

    def __init__(self, card_id: int, cost_mod: int = 0, drawn_turn: int = 0, is_copied: bool = False) -> None:
        self.card_id: int = int(card_id)
        self.cost_mod: int = int(cost_mod)
        self.drawn_turn: int = int(drawn_turn)
        self.is_copied: bool = bool(is_copied)
        self._evo_tax_amt: int = 0
        self._evo_tax_turn: int = -1


class MonsterUnit:
    __slots__ = (
        "card_id", "name", "owner", "slot", "element", "tribe", "playstyle", "role",
        "tier", "mana", "base_atk", "base_def", "atk", "deff", "max_def",
        "perm_atk_buff", "perm_def_buff", "temp_atk_buff", "temp_def_buff",
        "is_barrier", "atk_locked", "is_all_attack", "is_spy", "spy_dmg", "spy_poison", "spy_fx",
        "is_token", "is_clone", "is_resurrected", "summoned_turn",
        "can_attack", "attacked_this_turn", "skills_used_this_turn", "skill_uses_this_turn",
        "double_skill_1t", "double_strike_temp",
        "own_turns_survived", "last_own_turn", "attacks_made",
        "skills_used_total", "dmg_taken_total", "first_impact_turn", "had_impact",
        "dmg_dealt_total", "hits_taken_total",
        "burn", "burn_turns", "poison", "bleed", "bleed_turns", "contagion_turns", "frozen", "silenced", "rooted", "weakened",
        "stealth", "taunt", "haste", "double_strike", "evasion_pct", "life_leech_pct",
        "reflect_flat", "reflect_pct", "cleave_pct", "bypass_pct",
        "spell_immune", "spell_immune_temp_turns", "status_immune", "enrage_atk", "enrage_reflect", "enrage_active",
        "cov_first_lethal_used", "_on_heal_cb",
        "undying_ready", "undying_used", "ascend_turns", "ascend_kills", "ascended",
        "hydra_split_turn", "shifting_curse_dmg", "shifting_curse_enemy_only",
        "prev_turn_def", "temp_mc_orig_owner",
        "passives", "actives", "chameleon", "lone_wolf_atk", "lone_wolf_def",
        "open_lane_atk", "flank_atk", "pack_atk", "pack_def", "skill_conduit",
        "spell_power", "cost_discount_mode", "grave_scale_atk", "grave_scale_def",
        "aura_weaken_opp", "on_spell_atk", "on_spell_def", "on_skill_atk", "on_skill_def",
        "on_death_atk", "on_death_def", "on_death_dmg", "on_death_regen_def", "on_death_regen_hp",
        "on_hit_burn", "on_hit_poison", "on_hit_bleed", "on_hit_contagion", "strip_buffs_bonus",
        "turn_heal_def", "turn_heal_hp", "cleanse_aura_def", "dmg_reduce_flat",
        "spell_ping_dmg", "leader_def_applied", "steal_aether_face",
        "cov_def_applied", "cov_taunt_applied", "env_def_applied",
        # V2.6 new passive & active mechanics state
        "ability_immune", "ability_immune_turns",
        "spell_intercept_dmg", "spell_intercept_turn",
        "burn_enemy_aether_face",
        "strike_lane_and_commander", "all_board_and_commander",
        "on_summon_ping_leader", "on_elem_summon_ping_leader", "on_tribe_summon_ping_leader",
        "on_elem_summon_ping_opp", "on_tribe_summon_ping_opp",
        "on_elem_ability_ping_leader", "on_tribe_ability_ping_leader",
        "aura_tribe_atk_pct", "aura_elem_atk_pct", "aura_adj_atk",
        "vulnerable_turns", "guard_link_slot", "freeze_lock_slot",
        # V2.8 Evolving Trait state (Stage 1 -> Stage 2 -> Stage 3 cap)
        "is_evolving", "evo_cond", "evo_targets", "evo_stages",
        "evo_stage", "evo_progress", "evo_evolved_this_turn", "evo_mana10_done_turn",
        # V4.2 Hidden Dual-Stance (A/B) & Mythic Evolution Passive state
        "has_hidden_stance", "hidden_stance_mode", "hidden_stance_id",
        "hidden_stance_v1", "hidden_stance_v2", "hidden_stance_armed_once",
        "hidden_stance_last_mode", "hs_attacked_this_opp_turn", "hs_targeted_this_opp_turn", "hs_dmg_taken_opp_turn",
        "hs_combat_hits_opp_turn", "hs_direct_hits_opp_turn", "hs_did_attack_turn",
        "hs_temp_dmg_reduce_flat", "hs_temp_hit_cap", "hs_opp_stronger_atk_seen", "hive970_def_gained", "tact1251_def_gained", "hs_next_double_skill", "status_immune_turns", "hs_spell_dmg_opp_turn",
        "corrode_max_def", "damage_cap_armor", "overheal_shield_v1", "overheal_ping_v2",
        "savior_sacrifice_hp", "unspent_mana_atk", "unspent_mana_def",
        "burn_escalate_v", "kill_chain_dmg", "full_def_double_atk",
        "low_hand_frenzy_atk", "low_hand_double", "copy_disc_atk", "copy_disc_def",
        # V4.3 Single-Effect Spell Mechanics state
        "elixir_revive", "disarm_turns", "skill_locked_turns", "cocoon_turns",
        "undying_turns", "half_dmg_turns", "stealth_turns", "evasion_turns", "mana_siphon_spy", "ephemeral_die_eot", "temp_cleave_1t", "death_legacy_buff", "vengeful_curse_dmg", "full_rebirth_1x", "next_skill_cost1", "temp_bypass_1t", "death_prophecy_turns", "spell_reflect_shield",
        "vengeance_turns", "vengeance_stored", "legacy_transfer", "revenge_kill",
        "fate_link_slot", "shared_pain_turns", "atk_halved_turns", "atk_override_1t",
        "blood_siphon_pct",
        # V4.4 New Tactical Status Effects (Sleep, Anti-Heal, Blind, Berserk)
        "sleep_turns", "sleep_wake_bonus_pct", "anti_heal_turns", "blind_turns",
        "berserk_turns", "berserk_atk_pct", "berserk_recoil",
        "visual_family_id", "survive_heal_turn",
        # V5.2 Evolving Refactor runtime fields
        "_evo_atk_damp_1t", "_evo_burst_done_turn", "_evo_disc_turn", "_evo_dmg_immune_turns",
        "_evo_hp_freeze_turn", "_evo_lb_triggered_turn", "_evo_taunt_dur",
        "_evo_temp_dmg_red", "_evo_temp_dmg_red_dur", "_evo_temp_evasion", "_evo_undying_used",
        "_evo_first_armor_turn", "_evo_first_evade_turn", "gravity_pull_turn",
        "_bar_once", "_bar_frz_wk_done", "_bar_bounce_used",
        "_mon_once", "_mon_match", "_mon_total_buff", "_mon_temp_def_exp",
        "_mon_temp_taunt", "_mon_cocoon_pending", "_mon_stealth_ambush_ready",
        "_mon_541_apply_burn", "_mon_was_burning_death",
        "_mon_613_first_dr", "_mon_594_spell_turn", "_mon_637_cocoon_pending",
        "_mon_658_soul_used", "_mon_694_reflect_pct", "_mon_726_cocoon_pending",
        "_mon_719_bloom_used", "_mon_990_cocoon_pending", "_mon_temp_dr",
        "_mon_temp_cap", "_mon_survived_opp_turn", "_mon_1058_temp_def",
        "_mon_937_cocoon_pending", "_mon_was_impaired_death",
        "_mon_911_atk_drained", "_mon_911_locked",
        "_mon_946_atk_drained", "_mon_946_locked", "_mon_967_buffed",
        "_mon_798_cocoon_pending", "_mon_839_buffed", "_mon_860_buffed",
        "_mon_868_locked", "_mon_816_pierce_turn",
        "_mon_855_procs_turn", "_mon_855_proc_t",
        "_mon_870_procs_turn", "_mon_870_proc_t",
        "_mon_1130_cocoon_pending", "_mon_1099_buffed", "_mon_1137_buffed",
        "_mon_was_dark_cursed_death", "_mon_pre_vuln",
        "_mon_1224_cocoon_pending", "_mon_1266_buffed", "_mon_1263_buffed",
        "_mon_1369_cocoon_pending", "_mon_1299_buffed", "_mon_1313_buffed",
        "_mon_1333_buffed", "_mon_relocated_turn", "_mon_temp_ev",
        "_mon_1409_cocoon_pending", "_mon_1427_buffed", "_mon_was_wounded_bleed_death",
        "_tr_590_buffed", "_tr_1436_buffed", "_tr_732_buffed", "_tr_1255_buffed",
        "_tr_1281_last_draw_turn", "_tr_pre_stealth",
        "_tr_1075_buffed", "_tr_939_buffed", "_tr_1356_buffed", "_tr_1147_buffed",
        "_tr_temp_pierce",
        "_tr_in_cocoon_kind", "_tr_586_last_draw_turn", "_tr_656_last_draw_turn",
        "_tr_728_buffed", "_tr_1239_buffed", "_tr_764_buffed",
        "_tr_un_611_last_draw_turn", "_tr_un_1016_buffed", "_tr_un_1464_buffed",
        "_tr_un_pre_debuffed", "_tr_un_pre_wounded_bleed", "_tr_un_pre_pois_root",
        "_tr_ma_1063_buffed", "_tr_ma_1048_buffed",
        "_tr_ma_664_last_draw_turn", "_tr_ma_1308_last_draw_turn", "_tr_ma_661_last_draw_turn",
        "_tr_ma_pre_burning", "_tr_ma_pre_wk_frz", "_tr_ma_pre_root", "_tr_ma_pre_hand_ge4",
        "_tr_de_next_skill_disc", "_tr_de_587_last_draw_turn", "_tr_de_643_last_draw_turn",
        "_tr_de_665_last_draw_turn", "_tr_de_707_buffed", "_tr_de_1087_atk_gained",
        "_tr_de_1060_gained", "_tr_de_1397_atk_gained", "_tr_de_1267_atk_gained",
        "_tr_de_851_p1_turn", "_tr_de_851_atk_until", "_tr_de_temp_reflect",
        "_tr_de_pre_bleed", "_tr_de_pre_burn", "_tr_de_pre_debuffed", "_tr_de_pre_weakened",
        "_tr_de_pre_pois_root", "_tr_de_pre_blind_wk_vuln",
        "_tr_ce_temp_taunt", "_tr_ce_temp_def_next", "_tr_ce_temp_atk_next",
        "_tr_ce_572_last_draw_turn", "_tr_ce_606_last_draw_turn",
        "_tr_ce_1399_atk_gained", "_tr_ce_766_atk_gained",
        "_tr_ce_pre_full_def", "_tr_ce_pre_burn", "_tr_ce_pre_bleed",
        "_tr_ce_pre_pois_root", "_tr_ce_pre_blind_vuln", "_tr_ce_pre_wounded_deb",
        "_tr_ce_pre_stealth_or_buff",
        "_tr_gi_temp_taunt", "_tr_gi_temp_def_next", "_tr_gi_temp_atk_next",
        "_tr_gi_592_last_draw_turn", "_tr_gi_646_last_draw_turn", "_tr_gi_634_last_draw_turn",
        "_tr_gi_1135_def_gained", "_tr_gi_725_def_gained", "_tr_gi_991_def_gained",
        "_tr_gi_827_atk_gained", "_tr_gi_513_atk_gained", "_tr_gi_751_atk_gained", "_tr_gi_1070_atk_gained",
        "_tr_gi_pre_727", "_tr_gi_pre_1135", "_tr_gi_pre_725", "_tr_gi_pre_513",
        "_tr_gi_pre_1185", "_tr_gi_pre_714", "_tr_gi_pre_1363", "_tr_gi_pre_1166", "_tr_gi_pre_1460",
        "_tr_hy_evade_charges", "_tr_hy_temp_dr", "_tr_hy_temp_taunt",
        "_tr_hy_temp_def_next", "_tr_hy_temp_atk_next", "_tr_hy_955_pierce_next",
        "_tr_hy_skills_before_cast",
        "_tr_hy_493_gained", "_tr_hy_602_def_gained", "_tr_hy_778_atk_gained",
        "_tr_hy_1071_def_gained", "_tr_hy_1277_gained", "_tr_hy_1407_gained",
        "_tr_hy_1407_stealth_used", "_tr_hy_1389_atk_gained", "_tr_hy_1120_stealth_used",
        "_tr_hy_1136_gained", "_tr_hy_960_def_gained", "_tr_hy_955_atk_gained", "_tr_hy_955_self_atk",
        "_tr_hy_pre_wounded", "_tr_hy_pre_debuffed", "_tr_hy_pre_pb", "_tr_hy_pre_pbw",
        "_tr_hy_pre_burn", "_tr_hy_pre_frozen", "_tr_hy_pre_weakened", "_tr_hy_pre_stealth",
        "_tr_hy_pre_buffed", "_tr_hy_pre_def_ge18", "_tr_hy_pre_atk_ge_self", "_tr_hy_pre_enemies_cnt",
        "_tr_hy_1007_form", "_tr_hy_891_p1_freeze_armed", "_tr_hy_1172_stripped",
        "_tr_hy_1413_form", "_tr_hy_932_mode", "_tr_hy_932_freeze_armed",
        "_tr_hy_964_mode", "_tr_hy_964_sweep_armed",
        "_tr_ab_evade_charges", "_tr_ab_temp_dr", "_tr_ab_temp_taunt",
        "_tr_ab_temp_def_next", "_tr_ab_temp_atk_next",
        "_tr_ab_607_used", "_tr_ab_607_def_gained", "_tr_ab_657_shard_used",
        "_tr_ab_936_shard_used", "_tr_ab_1152_def_gained", "_tr_ab_1109_gained",
        "_tr_ab_1384_veil_used", "_tr_ab_1457_ooze_used", "_tr_ab_1227_shard_used",
        "_tr_ab_pre_mental", "_tr_ab_pre_sil_slp", "_tr_ab_pre_slp_v_b",
        "_tr_ab_pre_c_s_v", "_tr_ab_pre_f_s_s", "_tr_ab_pre_s_f_c",
        "_tr_ab_pre_c_p", "_tr_ab_pre_buffed", "_tr_ab_pre_atk_higher",
        "_tr_ab_pre_opp_grave", "_tr_ab_pre_opp_deck_empty",
        "_tr_ab_476_armed", "_tr_ab_687_armed", "_tr_ab_1197_armed", "_tr_ab_1384_armed",
        "_tr_ab_533_burn_armed", "_tr_ab_738_contagion_armed",
    )

    def __init__(
        self,
        card_id: int,
        name: str,
        owner: int,
        slot: int,
        element: int,
        tribe: int,
        playstyle: int,
        role: int,
        tier: int,
        mana: int,
        atk: int,
        deff: int,
        is_barrier: bool = False,
        is_all_attack: bool = False,
        is_token: bool = False,
        is_clone: bool = False,
        is_resurrected: bool = False,
        is_spy: bool = False,
        passives: Optional[List[Dict[str, Any]]] = None,
        actives: Optional[List[Dict[str, Any]]] = None,
        summoned_turn: int = 1,
    ) -> None:
        self.card_id: int = int(card_id)
        self.visual_family_id: int = 0
        self.survive_heal_turn: int = -1
        self.name: str = name
        self.owner: int = int(owner)
        self.slot: int = int(slot)
        self.element: int = int(element)
        self.tribe: int = -1 if is_barrier else int(tribe)
        self.playstyle: int = int(playstyle)
        self.role: int = int(role)
        self.tier: int = int(tier)
        self.mana: int = int(mana)

        self.is_barrier: bool = bool(is_barrier)
        self.is_all_attack: bool = bool(is_all_attack)
        self.atk_locked: bool = bool(is_barrier or is_all_attack or is_spy)
        self.is_spy: bool = bool(is_spy)
        self.spy_dmg: int = 0
        self.spy_poison: bool = False
        self.spy_fx: str = "none"
        self.is_token: bool = bool(is_token)
        self.is_clone: bool = bool(is_clone)
        self.is_resurrected: bool = bool(is_resurrected)

        base_a = 0 if (self.is_barrier or self.is_spy) else max(0, int(atk))
        base_d = max(1, int(deff))
        self.base_atk: int = base_a
        self.base_def: int = base_d
        self.atk: int = base_a
        self.deff: int = base_d
        self.max_def: int = base_d
        self.prev_turn_def: int = base_d

        self.perm_atk_buff: int = 0
        self.perm_def_buff: int = 0
        self.temp_atk_buff: int = 0
        self.temp_def_buff: int = 0
        self.leader_def_applied: int = 0
        self.cov_def_applied: int = 0
        self.cov_taunt_applied: bool = False
        self.env_def_applied: int = 0

        self.summoned_turn: int = int(summoned_turn)
        self.own_turns_survived: int = 0
        self.last_own_turn: int = int(summoned_turn)
        self.attacks_made: int = 0
        self.skills_used_total: int = 0
        self.dmg_taken_total: int = 0
        self.first_impact_turn: int = -1
        self.had_impact: bool = False
        self.dmg_dealt_total: int = 0
        self.hits_taken_total: int = 0
        self.can_attack: bool = False
        self.attacked_this_turn: bool = False
        self.skills_used_this_turn: int = 0
        self.skill_uses_this_turn: List[int] = [0, 0]
        self.double_skill_1t: bool = False
        self.double_strike_temp: bool = False

        # Status effects (all integers)
        self.burn: int = 0
        self.burn_turns: int = 0
        self.poison: int = 0
        self.bleed: int = 0
        self.bleed_turns: int = 0
        self.contagion_turns: int = 0
        self.frozen: int = 0
        self.silenced: int = 0
        self.rooted: int = 0
        self.weakened: int = 0

        # Keywords / passive caches (all integers / bools)
        self.stealth: bool = False
        self.taunt: bool = False
        self.haste: bool = False
        self.double_strike: bool = False
        self.evasion_pct: int = 0
        self.life_leech_pct: int = 0
        self.blood_siphon_pct: int = 0
        self.reflect_flat: int = 0
        self.reflect_pct: int = 0
        self.cleave_pct: int = 0
        self.bypass_pct: int = 0
        self.spell_immune: bool = False
        self.spell_immune_temp_turns: int = 0
        self.cov_first_lethal_used: bool = False
        self._on_heal_cb = None
        self.status_immune: bool = False
        self.enrage_atk: int = 0
        self.enrage_reflect: int = 0
        self.enrage_active: bool = False

        self.undying_ready: bool = False
        self.undying_used: bool = False
        # V4.3 Single-Effect Spell state
        self.elixir_revive: bool = False
        self.disarm_turns: int = 0
        self.skill_locked_turns: int = 0
        self.cocoon_turns: int = 0
        self.undying_turns: int = 0
        self.half_dmg_turns: int = 0
        self.stealth_turns: int = 0
        self.evasion_turns: int = 0
        self.mana_siphon_spy: bool = False
        self.ephemeral_die_eot: bool = False
        self.temp_cleave_1t: bool = False
        self.death_legacy_buff: int = 0
        self.vengeful_curse_dmg: int = 0
        self.full_rebirth_1x: bool = False
        self.next_skill_cost1: bool = False
        self.temp_bypass_1t: bool = False
        self.death_prophecy_turns: int = 0
        self.spell_reflect_shield: bool = False
        self.vengeance_turns: int = 0
        self.vengeance_stored: int = 0
        self.legacy_transfer: bool = False
        self.revenge_kill: bool = False
        self.fate_link_slot: int = -1
        self.shared_pain_turns: int = 0
        self.atk_halved_turns: int = 0
        self.atk_override_1t: int = -1
        self.ascend_turns: int = 0
        self.ascend_kills: int = 0
        self.ascended: bool = False
        self.hydra_split_turn: int = -1
        self.shifting_curse_dmg: int = 0
        self.shifting_curse_enemy_only: bool = False
        self.temp_mc_orig_owner: int = -1
        # V4.4 New Tactical Status Effects (Sleep, Anti-Heal, Blind, Berserk)
        self.sleep_turns: int = 0
        self.sleep_wake_bonus_pct: int = 40
        self.anti_heal_turns: int = 0
        self.blind_turns: int = 0
        self.berserk_turns: int = 0
        self.berserk_atk_pct: int = 45
        self.berserk_recoil: int = 3
        self._evo_atk_damp_1t: int = 0
        self._evo_burst_done_turn: int = -1
        self._evo_disc_turn: int = -1
        self._evo_dmg_immune_turns: int = 0
        self._evo_hp_freeze_turn: int = -1
        self._evo_lb_triggered_turn: int = -1
        self._evo_taunt_dur: int = 0
        self._evo_temp_dmg_red: int = 0
        self._evo_temp_dmg_red_dur: int = 0
        self._evo_temp_evasion: int = 0
        self._evo_undying_used: bool = False
        self._evo_first_armor_turn: int = -1
        self._evo_first_evade_turn: int = -1
        self.gravity_pull_turn: int = -1
        self._bar_once: Optional[Dict[str, int]] = None
        self._bar_frz_wk_done: bool = False
        self._bar_bounce_used: bool = False

        self.passives: List[Dict[str, Any]] = list(passives) if passives else []
        if self.is_spy:
            self.actives: List[Dict[str, Any]] = []
        elif self.is_barrier:
            self.actives = [a for a in (actives or []) if str(a.get("kind", "")) in ("arm_stance_a", "arm_stance_b")]
        else:
            self.actives = list(actives) if actives else []

        self.chameleon: bool = False
        self.lone_wolf_atk: int = 0
        self.lone_wolf_def: int = 0
        self.open_lane_atk: int = 0
        self.flank_atk: int = 0
        self.pack_atk: int = 0
        self.pack_def: int = 0
        self.skill_conduit: int = 0
        self.spell_power: int = 0
        self.cost_discount_mode: int = -1
        self.grave_scale_atk: int = 0
        self.grave_scale_def: int = 0
        self.aura_weaken_opp: int = 0
        self.on_spell_atk: int = 0
        self.on_spell_def: int = 0
        self.on_skill_atk: int = 0
        self.on_skill_def: int = 0
        self.on_death_atk: int = 0
        self.on_death_def: int = 0
        self.on_death_dmg: int = 0
        self.on_death_regen_def: int = 0
        self.on_death_regen_hp: int = 0
        self.on_hit_burn: int = 0
        self.on_hit_poison: int = 0
        self.on_hit_bleed: int = 0
        self.on_hit_contagion: int = 0
        self.strip_buffs_bonus: int = 0
        self.turn_heal_def: int = 0
        self.turn_heal_hp: int = 0
        self.cleanse_aura_def: int = 0
        self.dmg_reduce_flat: int = 0
        self.spell_ping_dmg: int = 0
        self.steal_aether_face: bool = False
        # V2.6 new passive & active state
        self.ability_immune: bool = False
        self.ability_immune_turns: int = 0
        self.spell_intercept_dmg: int = 0
        self.spell_intercept_turn: int = -1
        self.burn_enemy_aether_face: bool = False
        self.strike_lane_and_commander: bool = False
        self.all_board_and_commander: bool = False
        self.on_summon_ping_leader: int = 0
        self.on_elem_summon_ping_leader: int = 0
        self.on_tribe_summon_ping_leader: int = 0
        self.on_elem_summon_ping_opp: int = 0
        self.on_tribe_summon_ping_opp: int = 0
        self.on_elem_ability_ping_leader: int = 0
        self.on_tribe_ability_ping_leader: int = 0
        self.aura_tribe_atk_pct: int = 0
        self.aura_elem_atk_pct: int = 0
        self.aura_adj_atk: int = 0
        self.vulnerable_turns: int = 0
        self.guard_link_slot: int = -1
        self.freeze_lock_slot: bool = False
        # V2.8 Evolving Trait state
        self.is_evolving: bool = False
        self.evo_cond: str = ""
        self.evo_targets: Tuple[int, int] = (0, 0)
        self.evo_stages: List[Dict[str, Any]] = []
        self.evo_stage: int = 1
        self.evo_progress: int = 0
        self.evo_evolved_this_turn: bool = False
        self.evo_mana10_done_turn: int = -1
        # V4.2 Hidden Dual-Stance & Mythic Evolution Passive state
        self.has_hidden_stance: bool = any(
            str(a.get("kind", "")) in ("arm_stance_a", "arm_stance_b") for a in self.actives
        )
        self.hidden_stance_mode: int = 0  # 0=unarmed, 1=Stance A armed, 2=Stance B armed
        self.hidden_stance_id: int = int(self.actives[0].get("stance_id", 0)) if self.has_hidden_stance else 0
        self.hidden_stance_v1: int = int(self.actives[0].get("v1", 0)) if self.has_hidden_stance else 0
        self.hidden_stance_v2: int = int(self.actives[0].get("v2", 0)) if self.has_hidden_stance else 0
        self.hidden_stance_armed_once: bool = False
        self.hidden_stance_last_mode: int = 0
        self.hs_attacked_this_opp_turn: bool = False
        self.hs_targeted_this_opp_turn: bool = False
        self.hs_dmg_taken_opp_turn: int = 0
        self.hs_combat_hits_opp_turn: int = 0
        self.hs_direct_hits_opp_turn: int = 0
        self.hs_did_attack_turn: bool = False
        self.hs_temp_dmg_reduce_flat: int = 0
        self.hs_temp_hit_cap: int = 0
        self.hs_opp_stronger_atk_seen: bool = False
        self.hive970_def_gained: int = 0
        self.tact1251_def_gained: int = 0
        self.hs_next_double_skill: bool = False
        self.status_immune_turns: int = 0
        self.hs_spell_dmg_opp_turn: bool = False
        self.corrode_max_def: int = 0
        self.damage_cap_armor: int = 0
        self.overheal_shield_v1: int = 0
        self.overheal_ping_v2: int = 0
        self.savior_sacrifice_hp: int = 0
        self.unspent_mana_atk: int = 0
        self.unspent_mana_def: int = 0
        self.burn_escalate_v: int = 0
        self.kill_chain_dmg: int = 0
        self.full_def_double_atk: int = 0
        self.low_hand_frenzy_atk: int = 0
        self.low_hand_double: bool = False
        self.copy_disc_atk: int = 0
        self.copy_disc_def: int = 0

    def is_ability_immune(self) -> bool:
        return (self.ability_immune and self.silenced <= 0) or self.ability_immune_turns > 0

    def apply_perm_buff(self, d_atk: int = 0, d_def: int = 0) -> Tuple[int, int]:
        """Applies permanent buff respecting +100% (2x base) cap & Barrier/All-Attack ATK Lock."""
        d_atk = int(d_atk)
        d_def = int(d_def)
        if self.is_barrier or self.atk_locked or self.is_spy:
            d_atk = 0
        if d_atk > 0:
            cap_a = max(0, int(self.base_atk))
            allowed_a = max(0, cap_a - self.perm_atk_buff)
            d_atk = min(d_atk, allowed_a)
            self.perm_atk_buff += d_atk
            self.atk += d_atk
        if d_def > 0:
            cap_d = max(0, int(self.base_def))
            allowed_d = max(0, cap_d - self.perm_def_buff)
            d_def_add = min(d_def, allowed_d)
            if d_def_add > 0:
                self.perm_def_buff += d_def_add
                self.deff += d_def_add
                self.max_def += d_def_add
            d_def = d_def_add
        return d_atk, d_def

    def apply_temp_buff(self, d_atk: int = 0, d_def: int = 0) -> None:
        """Law #14: NO temporary ATK or DEF buffs exist in the game — all buffs are permanent (capped at +100%)."""
        self.apply_perm_buff(int(d_atk), int(d_def))

    # Law #15: Fixed Combat Ratios (50% Self Blood Siphon, 25% Commander Leech, 50% Percentage Reflect — non-stacking)
    FIXED_BLOOD_SIPHON_PCT: int = 50
    FIXED_LEECH_PCT: int = 25
    FIXED_REFLECT_PCT: int = 50

    def has_active_blood_siphon(self) -> bool:
        if self.is_barrier:
            return False
        return (not self.is_silenced()) and self.blood_siphon_pct > 0

    def has_active_leech(self, aura_leech: int = 0) -> bool:
        if self.is_barrier or self.has_active_blood_siphon():
            return False
        return ((not self.is_silenced()) and self.life_leech_pct > 0) or (int(aura_leech) > 0)

    def grant_leech(self, pct: int = 25) -> bool:
        if self.is_barrier or int(pct) <= 0 or self.blood_siphon_pct > 0:
            return False
        self.life_leech_pct = self.FIXED_LEECH_PCT
        return True

    def grant_blood_siphon(self, pct: int = 50) -> bool:
        if self.is_barrier or int(pct) <= 0 or self.life_leech_pct > 0:
            return False
        self.blood_siphon_pct = self.FIXED_BLOOD_SIPHON_PCT
        return True

    def heal_def(self, amount: int) -> int:
        if self.anti_heal_turns > 0:
            return 0
        amt = max(0, int(amount))
        if amt <= 0:
            return 0
        cb = self._on_heal_cb
        if cb is not None:
            amt = cb("pre", self, amt, 0)
            if amt <= 0:
                return 0
        missing = max(0, self.max_def - self.deff)
        healed = min(amt, missing)
        excess = max(0, amt - healed)
        if healed > 0:
            self.deff += healed
        if cb is not None and (healed > 0 or excess > 0):
            cb("post", self, healed, excess)
        return healed

    def cleanse(self) -> bool:
        had = (self.burn > 0 or self.poison > 0 or self.bleed > 0
               or self.contagion_turns > 0
               or self.frozen > 0 or self.silenced > 0 or self.rooted > 0
               or self.weakened > 0 or self.shifting_curse_dmg > 0
               or self.sleep_turns > 0 or self.anti_heal_turns > 0
               or self.blind_turns > 0 or self.berserk_turns > 0)
        self.burn = 0
        self.burn_turns = 0
        self.poison = 0
        self.bleed = 0
        self.bleed_turns = 0
        self.contagion_turns = 0
        self.frozen = 0
        self.silenced = 0
        self.rooted = 0
        self.weakened = 0
        self.shifting_curse_dmg = 0
        self.sleep_turns = 0
        self.anti_heal_turns = 0
        self.blind_turns = 0
        self.berserk_turns = 0
        return had

    def is_silenced(self) -> bool:
        return self.silenced > 0

    def can_ever_attack(self) -> bool:
        return not self.is_barrier


class MatchTelemetry:
    __slots__ = (
        "dmg_to_face", "dmg_to_monsters", "dot_dmg_dealt", "hp_healed", "def_healed",
        "reflect_dmg_dealt", "monsters_killed", "spells_cast", "actives_used",
        "tokens_spawned", "clones_made", "revives_done", "grave_returns",
        "disruptions_applied", "evasions_triggered", "cards_drawn", "cards_burned_hand7",
        "max_board_units", "cards_played_ids", "cards_drawn_ids", "cards_opp_wasted",
        "cards_sac_context", "cards_unplayed_context",
        "final_hp", "max_hp_end",
        "turns_with_full_board", "direct_face_spells", "sacrifices_made",
        "max_turn_dmg", "peak_turn_num", "max_unit_atk", "max_unit_def",
        "multi_kill_turns", "highlight_triggers", "comeback_deficit",
        "lead_swings", "clutch_win", "excitement_score", "highlight_tags",
        "hand_sum_start", "hand_sum_end", "hand_turns", "empty_hand_turns",
        "went_first",
        "units_died_count", "units_died_rounds_sum",
        "units_died_0rnd", "units_died_1rnd", "units_died_2rnd", "units_died_3p_rnd",
        "combat_died_count", "combat_died_0atk",
        "units_survived_end", "units_survived_rounds_sum", "board_units_turn_sum",
        "kills_by_active", "kills_by_attack", "kills_by_spell",
        "kills_by_counter", "kills_by_dot", "kills_by_passive",
        "dmg_m_by_active", "dmg_m_by_attack", "dmg_m_by_spell",
        "dmg_m_by_counter", "dmg_m_by_dot", "dmg_m_by_passive",
        "pace_first_summon", "pace_first_attack", "pace_first_death", "pace_first_defense",
        "pace_zero_card_turns", "pace_dead_turns", "pace_total_actions",
        "pace_impact_gaps_sum", "pace_impact_gaps_cnt", "pace_decisive_turn",
        "unit_life_hist", "unit_tier_sum", "unit_tier_cnt",
        "unit_role_sum", "unit_role_cnt", "unit_tribe_sum", "unit_tribe_cnt",
        "unit_elem_sum", "unit_elem_cnt",
        "unit_dmg_absorbed_sum", "unit_base_def_sum", "unit_zero_impact_died",
        "unit_attacks_died_sum", "unit_skill_holders_died", "unit_skills_died_sum",
        "unit_first_impact_wait_sum", "unit_first_impact_cnt",
        "empty_board_turns", "exits_sacrifice", "exits_recalled",
        "cq_unit_dmg_dealt_sum", "cq_hits_to_kill_sum",
        "cq_total_strikes", "cq_unit_clashes", "cq_face_strikes",
        "cq_lethal_strikes", "cq_whiff_strikes", "cq_intercepted_strikes",
        "cq_mutual_kills", "cq_fair_trades", "cq_clean_kills", "cq_swing_strikes",
        "cq_overkill_dmg", "cq_raw_unit_dmg", "cq_barrier_dmg_absorbed",
        "cq_near_death_hits", "cq_total_unit_hits", "cq_skill_dmg_total",
        "cu_played_count", "cu_played_on_draw_turn", "cu_play_turn_sum",
        "cu_played_by_type", "cu_cond_attempts", "cu_cond_success",
        "cu_hand_end_remaining", "cu_hand_checks_cards", "cu_hand_unplayable_cards",
        "cu_low_value_plays", "cu_deck_cycles_done",
        "re_mana_avail", "re_mana_spent", "re_mana_wasted", "re_turns_unspent",
        "re_early_mana_avail", "re_early_mana_spent",
        "re_mana_spent_cards", "re_mana_spent_monsters", "re_mana_spent_spells",
        "re_mana_spent_skills", "re_mana_spent_other", "re_aether_draws",
        "re_mana_offense", "re_mana_defense",
        "re_card_cost_played", "re_turn_mana_avail", "re_turn_mana_spent",
        "re_turn_mana_cnt", "re_reach_cap_turn",
        "mp_passive_triggers", "mp_env_upgrades", "mp_ascends", "mp_last_breaths",
        "vc_face_by_ch", "vc_kill_channel", "vc_final_turn_face_dmg", "vc_end_board_cnt",
        "si_legal_actions_sum", "si_distinct_choices_sum", "si_choice_hist",
        "si_forced_pass_turns", "si_multi_action_turns", "si_decision_chain_sum",
        "si_slot_summons", "si_sac_avail_turns", "si_restraint_passes",
        "si_reactive_decisions", "si_total_decisions",
        "en_close_hp_turns", "en_hp_turns",
        "cf_open_playable", "cf_early_special", "cf_t4_hp_diff", "cf_t4_recorded",
        "mf_t6_lead_side", "mf_garbage_turns",
        "mf_lockout_unit_turns", "mf_active_unit_turns",
        "mf_stalemate_turns", "mf_solitaire_loss",
        "mf_lane_occ", "mf_lane_moves", "mf_open_lane_strikes",
        "mf_env_flips", "mf_env_played_mask", "mf_env_active_turns",
        "mf_peak_aether", "mf_new15_uses",
        "skill_telemetry",
        "evo_s2_cids", "evo_s3_cids", "evo_s2_turns", "evo_s3_turns",
        # V4.5 Deep Mechanics Telemetry (5 Pillars)
        "hs_card_stats",
        "cov_card_stats",
        "opening_hand_ids",
        "card_play_state",
        "dm_turn_mana_avail", "dm_turn_mana_spent", "dm_turn_aether_sum",
        "dm_turn_hand_sum", "dm_turn_cnt",
        "same_turn_pairs",
        "status_stats",
    )

    def __init__(self) -> None:
        self.dmg_to_face: int = 0
        self.dmg_to_monsters: int = 0
        self.dot_dmg_dealt: int = 0
        self.hp_healed: int = 0
        self.def_healed: int = 0
        self.reflect_dmg_dealt: int = 0
        self.monsters_killed: int = 0
        self.spells_cast: int = 0
        self.actives_used: int = 0
        self.tokens_spawned: int = 0
        self.clones_made: int = 0
        self.revives_done: int = 0
        self.grave_returns: int = 0
        self.disruptions_applied: int = 0
        self.evasions_triggered: int = 0
        self.cards_drawn: int = 0
        self.cards_burned_hand7: int = 0
        self.max_board_units: int = 0
        self.cards_played_ids: List[int] = []
        self.cards_drawn_ids: List[int] = []
        self.cards_opp_wasted: Dict[int, int] = {}
        # Contextual decision telemetry:
        #   cards_sac_context[cid] = [total, sac_while_playable, sac_mana_locked, sac_early_t1_t4, sac_with_alt_opts]
        #   cards_unplayed_context[cid] = [playable_skipped, mana_locked, blocked_or_no_target]
        self.cards_sac_context: Dict[int, List[int]] = {}
        self.cards_unplayed_context: Dict[int, List[int]] = {}
        self.final_hp: int = LEADER_HP
        self.max_hp_end: int = LEADER_HP
        self.turns_with_full_board: int = 0
        self.direct_face_spells: int = 0
        self.sacrifices_made: int = 0
        # Excitement & Anomaly metrics (all integers / fast counters)
        self.max_turn_dmg: int = 0
        self.peak_turn_num: int = 1
        self.max_unit_atk: int = 0
        self.max_unit_def: int = 0
        self.multi_kill_turns: int = 0
        self.highlight_triggers: int = 0
        self.comeback_deficit: int = 0
        self.lead_swings: int = 0
        self.clutch_win: bool = False
        self.excitement_score: int = 0
        self.highlight_tags: Dict[str, int] = {}
        self.hand_sum_start: int = 0
        self.hand_sum_end: int = 0
        self.hand_turns: int = 0
        self.empty_hand_turns: int = 0
        self.went_first: bool = False
        # Monster board lifespan & survival telemetry
        self.units_died_count: int = 0
        self.units_died_rounds_sum: int = 0
        self.units_died_0rnd: int = 0
        self.units_died_1rnd: int = 0
        self.units_died_2rnd: int = 0
        self.units_died_3p_rnd: int = 0
        self.combat_died_count: int = 0
        self.combat_died_0atk: int = 0
        self.units_survived_end: int = 0
        self.units_survived_rounds_sum: int = 0
        self.board_units_turn_sum: int = 0
        # Kill & monster damage source telemetry
        self.kills_by_active: int = 0
        self.kills_by_attack: int = 0
        self.kills_by_spell: int = 0
        self.kills_by_counter: int = 0
        self.kills_by_dot: int = 0
        self.kills_by_passive: int = 0
        self.dmg_m_by_active: int = 0
        self.dmg_m_by_attack: int = 0
        self.dmg_m_by_spell: int = 0
        self.dmg_m_by_counter: int = 0
        self.dmg_m_by_dot: int = 0
        self.dmg_m_by_passive: int = 0
        # Pillar #1: Game Pace telemetry
        self.pace_first_summon: int = 0
        self.pace_first_attack: int = 0
        self.pace_first_death: int = 0
        self.pace_first_defense: int = 0
        self.pace_zero_card_turns: int = 0
        self.pace_dead_turns: int = 0
        self.pace_total_actions: int = 0
        self.pace_impact_gaps_sum: int = 0
        self.pace_impact_gaps_cnt: int = 0
        self.pace_decisive_turn: int = 0
        # Pillar #2: Detailed Monster Survival & Battlefield telemetry
        self.unit_life_hist: List[int] = [0, 0, 0, 0, 0, 0, 0]
        self.unit_tier_sum: List[int] = [0] * 8
        self.unit_tier_cnt: List[int] = [0] * 8
        self.unit_role_sum: List[int] = [0] * 6
        self.unit_role_cnt: List[int] = [0] * 6
        self.unit_tribe_sum: List[int] = [0] * 10
        self.unit_tribe_cnt: List[int] = [0] * 10
        self.unit_elem_sum: List[int] = [0] * 10
        self.unit_elem_cnt: List[int] = [0] * 10
        self.unit_dmg_absorbed_sum: int = 0
        self.unit_base_def_sum: int = 0
        self.unit_zero_impact_died: int = 0
        self.unit_attacks_died_sum: int = 0
        self.unit_skill_holders_died: int = 0
        self.unit_skills_died_sum: int = 0
        self.unit_first_impact_wait_sum: int = 0
        self.unit_first_impact_cnt: int = 0
        self.empty_board_turns: int = 0
        self.exits_sacrifice: int = 0
        self.exits_recalled: int = 0
        # Pillar #3: Combat Quality telemetry
        self.cq_unit_dmg_dealt_sum: int = 0
        self.cq_hits_to_kill_sum: int = 0
        self.cq_total_strikes: int = 0
        self.cq_unit_clashes: int = 0
        self.cq_face_strikes: int = 0
        self.cq_lethal_strikes: int = 0
        self.cq_whiff_strikes: int = 0
        self.cq_intercepted_strikes: int = 0
        self.cq_mutual_kills: int = 0
        self.cq_fair_trades: int = 0
        self.cq_clean_kills: int = 0
        self.cq_swing_strikes: int = 0
        self.cq_overkill_dmg: int = 0
        self.cq_raw_unit_dmg: int = 0
        self.cq_barrier_dmg_absorbed: int = 0
        self.cq_near_death_hits: int = 0
        self.cq_total_unit_hits: int = 0
        self.cq_skill_dmg_total: int = 0
        # Pillar #4: Card Utilization telemetry
        self.cu_played_count: int = 0
        self.cu_played_on_draw_turn: int = 0
        self.cu_play_turn_sum: int = 0
        self.cu_played_by_type: List[int] = [0, 0, 0, 0, 0, 0]  # [monster, barrier, spell, leader, covenant, env]
        self.cu_cond_attempts: int = 0
        self.cu_cond_success: int = 0
        self.cu_hand_end_remaining: int = 0
        self.cu_hand_checks_cards: int = 0
        self.cu_hand_unplayable_cards: int = 0
        self.cu_low_value_plays: int = 0
        self.cu_deck_cycles_done: int = 0
        # Pillar #5: Resource Economy telemetry
        self.re_mana_avail: int = 0
        self.re_mana_spent: int = 0
        self.re_mana_wasted: int = 0
        self.re_turns_unspent: int = 0
        self.re_early_mana_avail: int = 0
        self.re_early_mana_spent: int = 0
        self.re_mana_spent_cards: int = 0
        self.re_mana_spent_monsters: int = 0
        self.re_mana_spent_spells: int = 0
        self.re_mana_spent_skills: int = 0
        self.re_mana_spent_other: int = 0
        self.re_aether_draws: int = 0
        self.re_mana_offense: int = 0
        self.re_mana_defense: int = 0
        self.re_card_cost_played: List[int] = [0] * 8  # cost 0..7
        self.re_turn_mana_avail: List[int] = [0] * 15  # turns 1..15+
        self.re_turn_mana_spent: List[int] = [0] * 15
        self.re_turn_mana_cnt: List[int] = [0] * 15
        self.re_reach_cap_turn: int = 0
        # Pillar #7: Mechanics Performance telemetry
        self.mp_passive_triggers: int = 0
        self.mp_env_upgrades: int = 0
        self.mp_ascends: int = 0
        self.mp_last_breaths: int = 0
        # Pillar #8: Victory Conditions & Win Channels telemetry
        self.vc_face_by_ch: List[int] = [0, 0, 0, 0, 0, 0]  # [attack, active, spell, dot, passive, self/sd]
        self.vc_kill_channel: int = 5
        self.vc_final_turn_face_dmg: int = 0
        self.vc_end_board_cnt: int = 0
        # Pillar #9: Strategic Intelligence & Decision Depth telemetry
        self.si_legal_actions_sum: int = 0
        self.si_distinct_choices_sum: int = 0
        self.si_choice_hist: List[int] = [0, 0, 0, 0, 0, 0]  # [0, 1, 2-3, 4-5, 6-7, 8+]
        self.si_forced_pass_turns: int = 0
        self.si_multi_action_turns: int = 0
        self.si_decision_chain_sum: int = 0
        self.si_slot_summons: List[int] = [0, 0, 0, 0, 0, 0]
        self.si_sac_avail_turns: int = 0
        self.si_restraint_passes: int = 0
        self.si_reactive_decisions: int = 0
        self.si_total_decisions: int = 0
        # Pillar #10: Gameplay Enjoyment & Tension telemetry
        self.en_close_hp_turns: int = 0
        self.en_hp_turns: int = 0
        # Pillar #11: Competitive Fairness telemetry
        self.cf_open_playable: bool = False
        self.cf_early_special: bool = False
        self.cf_t4_hp_diff: int = 0
        self.cf_t4_recorded: bool = False
        # Pillar #16: Master Fun, Anti-Frustration, Spatial Lanes & 10-Environment Radar telemetry
        self.mf_t6_lead_side: int = -1
        self.mf_garbage_turns: int = 0
        self.mf_lockout_unit_turns: int = 0
        self.mf_active_unit_turns: int = 0
        self.mf_stalemate_turns: int = 0
        self.mf_solitaire_loss: int = 0
        self.mf_lane_occ: List[int] = [0, 0, 0, 0, 0, 0]
        self.mf_lane_moves: int = 0
        self.mf_open_lane_strikes: int = 0
        self.mf_env_flips: int = 0
        self.mf_env_played_mask: int = 0
        self.mf_env_active_turns: List[int] = [0] * 10
        self.mf_peak_aether: int = 0
        self.mf_new15_uses: int = 0
        # Pillar #17: Per-Active-Skill Mana Pricing & Impact Telemetry ("kind|base_cost" -> [uses, mana, dmg_mon, dmg_face, heal_buff, kills, disrupt, util])
        self.skill_telemetry: Dict[str, List[int]] = {}
        # V2.8 Evolving Monsters (#1471-#1500) Stage 2 / Stage 3 reach & turn telemetry
        self.evo_s2_cids: List[int] = []
        self.evo_s3_cids: List[int] = []
        self.evo_s2_turns: Dict[int, int] = {}
        self.evo_s3_turns: Dict[int, int] = {}
        # V4.5 Deep Mechanics Telemetry (5 Pillars)
        # 1. Hidden Stance A/B per monster cid: [arm_a, arm_b, trig_a, trig_b, switches]
        self.hs_card_stats: Dict[int, List[int]] = {}
        # 2. Covenant reward vs penalty per covenant cid: [active_turns, reward_triggers, penalty_triggers, blocked_plays, tax_paid]
        self.cov_card_stats: Dict[int, List[int]] = {}
        # 3. Opening hand & play HP-state per cid: [ahead_plays, even_plays, behind_plays, hp_diff_sum]
        self.opening_hand_ids: List[int] = []
        self.card_play_state: Dict[int, List[int]] = {}
        # 4. Per-turn T1..T20 Mana & Aether curve
        self.dm_turn_mana_avail: List[int] = [0] * 20
        self.dm_turn_mana_spent: List[int] = [0] * 20
        self.dm_turn_aether_sum: List[int] = [0] * 20
        self.dm_turn_hand_sum: List[int] = [0] * 20
        self.dm_turn_cnt: List[int] = [0] * 20
        # 5. Unique sorted (cid_a, cid_b) pairs co-played in the same turn
        self.same_turn_pairs: List[Tuple[int, int]] = []
        # 6. Tab #23: Per-status debuff telemetry (status_key -> [applied_cnt, dmg_dealt, kills])
        self.status_stats: Dict[str, List[int]] = {}


class PlayerState:
    __slots__ = (
        "side", "hp", "max_hp", "mana", "max_mana", "temp_mana", "locked_mana_next",
        "sacrificed_this_turn", "aether_drawn_this_turn", "base_deck", "deck", "deck_cycles", "hand", "graveyard", "board",
        "leader_card_id", "leader_active", "leader_muted_turns", "leader_exorcised",
        "leader_ops", "covenant_card_id", "covenant_active", "covenant_muted_turns", "covenant_destroyed",
        "covenant_ops", "echo_next_spell", "spell_power_temp", "next_spell_power_bonus", "skill_bonus_temp",
        "skill_discount_temp", "no_draw_turns", "deck_out_lost", "cards_played_turn",
        "summons_turn", "mana_spent_this_turn", "telemetry", "cov_perm_hp_lost", "lane_locked_turns",
        "_mon_658_soul_done", "_mon_739_grave_done",
        "_mon_manual_skills_turn", "_mon_774_disc_used",
        "_mon_relocates_turn",
        "_tr_last_turn_manual_skills", "_tr_beast_skills_turn",
        "_tr_war_summons_turn", "_tr_war_attackers_turn", "_tr_war_skills_turn",
        "_tr_hy_skills_turn", "_tr_hy_778_used_turn", "_tr_hy_833_p1_turn", "_tr_hy_833_p2_turn",
        "_tr_ab_1152_p1_turn", "_tr_ab_1152_p2_turn", "_tr_ab_819_p2_turn", "_tr_ab_557_p1_turn",
        "_tr_un_board_death_turn", "_tr_un_rebirth_used_ids", "_tr_un_once_match_ids",
        "_tr_ma_last_turn_spells",
        "_tr_de_blood_pact_turn", "_tr_de_first_demon_skill_uid", "_tr_de_first_demon_skill_turn",
        "_tr_ce_attacked_turn", "_tr_ce_first_attacker_uid",
        "savior_used_match", "hs_ally_died_opp_turn", "hs_special_played_turn", "hs_face_dmg_taken_turn",
        "hs_opp_attacked_unit_turn", "hs_opp_attacked_face_turn", "hs_opp_used_skill_turn",
        "hs_opp_played_4plus_ms_turn", "hs_opp_heavy_atk10_turn", "hs_opp_any_attack_turn",
        "hs_opp_healed_turn", "hs_opp_enemy_died_turn",
        "hs_opp_attacks_turn", "hs_opp_first_init", "hs_ally_dmg_taken_opp_turn",
        "hs_opp_attacked_unprotected_turn", "hs_opp_attacked_top_atk_turn",
        "hs_opp_focus_fired_turn", "hs_opp_broke_50pct_turn",
        "hs_total_opp_dmg_turn", "hs_opp_played_card_turn",
        "hs_opp_extra_draw_turn", "hs_opp_heavy_tier_atk_turn", "hs_any_death_opp_turn", "hs_opp_3plus_ss_turn",
        "hs_opp_aoe_dmg_turn", "hs_weakest_ally_start_ref", "hs_weakest_ally_died_turn",
        "hs_attacked_allies_set", "hs_ally_deaths_opp_turn", "hs_opp_summoned_turn", "hs_opp_cards_played_turn",
        "hs_opp_grave_start_len", "hs_opp_sac_or_discard_turn",
        "hs_opp_skills_turn", "hs_opp_cc_ally_turn", "hs_opp_attacked_skill_ally_turn",
        "hs_opp_skill_attacker_turn", "hs_opp_summoned_skill_turn",
        "hs_next_skill_bonus", "hs_next_skill_disc", "hs_next_skill_cap1",
        "hs_opp_dmg_spell_turn", "hs_opp_non_dmg_spell_turn", "hs_opp_single_ally_spell_turn",
        "hs_opp_pre_atk_spell_turn", "hs_opp_aoe_or_face_spell_turn", "hs_opp_heavy_spell_turn",
        "hs_next_spell_power", "hs_next_echo_spell", "first_spell_disc_1t",
        "copy_disc_used_turn",
        # V4.3 Single-Effect Spell PlayerState & World Covenant / Tribal Leader state
        "slot_traps", "skill_tax_turns", "skill_tax_amt", "spell_tax_turns", "spell_tax_amt", "monster_tax_turns", "monster_tax_amt", "mana_burn_turns", "mana_burn_dmg", "death_mana_turn_rem", "next_skill_disc_1t", "turn_skill_disc_1t", "free_skills_1t", "skill_mana_refund_rem", "no_sac_turns", "ignore_opp_ref_ev_turn", "overplay_punish_dmg", "opp_ref", "last_spell_played_id", "recalled_discounted_ids",
        "cov_mana_bank_next", "cov_death_mana_next",
        "leader_tribe_summons_turn", "leader_spell_disc_used_turn",
        "leader_kill_trig_turn", "leader_death_draw_turn", "leader_heavy_mana_turn",
        "anti_heal_turns", "leader_cleanse_turn",
        "leader_mana_bank_next", "leader_face_hit_turn", "leader_opp_death_disc_round",
        "spells_played_turn", "monsters_summoned_turn",
        "leader_sf_cleave_turn", "leader_survive_ping_turn",
        "leader_dot_heal_turn", "leader_survive_contagion_turn",
        "leader_sf_ab_imm_turn",
        "leader_face_steal_turn", "leader_copied_play_turn", "leader_sf_copy_deck_turn",
        "leader_hand_steal_turn", "leader_opp_xdraw_copy_turn", "leader_opp_spell_mirror_turn",
        "leader_sf_mirror_tok_turn", "leader_grave_copy_turn", "leader_adapt_atk_turn",
        "leader_sf_haste_turn", "leader_spell_spawn_turn", "leader_sf_death_draw_turn",
        "leader_sf_kill_spawn_turn", "leader_swarm4_ping_turn", "leader_split50_turn",
        "leader_sf_ally_death_buff_turn",
        "leader_death_spell_ret_turn", "leader_sf_3spell_refund_turn", "leader_opp_death_rev_turn",
        "leader_sf_kill_g3_draw_turn", "leader_sf_death_hand_turn", "leader_best_grave_turn",
        "leader_sf_grave_rec_draw_turn", "leader_entomb_turn", "leader_death_disc_hand_turn",
        "leader_eclipse_death_turn",
        "leader_tribe_skills_turn", "leader_all_skills_turn", "leader_sf_skill_def_heal_turn",
        "leader_skill_draw_turn", "leader_sf_recast_turn", "leader_sf_skill_weaken_turn",
        "leader_sf_next_summon_disc", "leader_sf_next_summon_disc_turn", "leader_post_skill_atk_turn",
        "leader_sf_skill_self_buff_turn", "leader_skill_mana_ref_turn", "leader_2nd_skill_buff_turn",
        "leader_sf_spell_imm_turn", "leader_sf_spell_ping_deb_turn", "leader_sf_sum_draw_spell_turn",
        "leader_2nd_spell_aoe_turn", "leader_sf_spell_strong_turn", "leader_spell_all_tribe_turn",
        "leader_sf_2nd_spell_draw_turn", "leader_heavy_spell_ref_turn", "leader_sf_post_spell_atk_turn",
        "last_overheal", "covenant_played_turn",
        "cov_kill_copy_turn", "cov_echo_card_id", "cov_echo_turn", "cov_opp_sum_copy_turn",
        "cov_twin_turn", "cov_mirror_2t_turn",
        "cov_haste_turn", "cov_t12_spawn_turn", "cov_t13_clone_turn", "cov_ally_deaths_acc",
        "cov_death_return_turn", "cov_first_death_revive_turn", "cov_enemy_death_revive_turn",
        "leader_spell_skill_immune_turns", "leader_face_recoil_turns",
        "attacks_made_turn",
        # V5.2 Evolving Refactor PlayerState fields
        "_evo_echo_tribe_primed", "_evo_first_mage_disc", "_evo_next_skill_disc",
        "_evo_next_tribe_skill_disc", "_evo_next_turn_mana", "_evo_phased_out",
        "_evo_skills_executed_turn", "_evo_tribe_summons_turn", "_manual_skills_turn",
    )

    def __init__(self, side: int, deck_ids: List[int]) -> None:
        self.side: int = int(side)
        self.hp: int = LEADER_HP
        self.max_hp: int = LEADER_HP
        self.mana: int = 0
        self.max_mana: int = 0
        self.temp_mana: int = 0
        self.locked_mana_next: int = 0
        self.sacrificed_this_turn: bool = False
        self.aether_drawn_this_turn: bool = False
        self.base_deck: List[int] = list(deck_ids)
        self.deck: List[int] = list(deck_ids)
        self.deck_cycles: int = 1
        self.hand: List[HandCard] = []
        self.graveyard: List[int] = []
        self.board: List[Optional[MonsterUnit]] = [None] * BOARD_SLOTS

        self.leader_card_id: int = 0
        self.leader_active: bool = False
        self.leader_muted_turns: int = 0
        self._evo_echo_tribe_primed: bool = False
        self._evo_first_mage_disc: int = 0
        self._evo_next_skill_disc: int = 0
        self._evo_next_tribe_skill_disc: Dict[int, int] = {}
        self._evo_next_turn_mana: int = 0
        self._evo_phased_out: List[Tuple[Any, int, int]] = []
        self._evo_skills_executed_turn: int = 0
        self._evo_tribe_summons_turn: Dict[int, int] = {}
        self._manual_skills_turn: int = 0
        self.leader_exorcised: bool = False
        self.leader_ops: Optional[Dict[str, Any]] = None
        self.anti_heal_turns: int = 0
        self.leader_cleanse_turn: int = -1
        self.leader_mana_bank_next: int = 0
        self.leader_face_hit_turn: int = -1
        self.leader_opp_death_disc_round: int = -1
        self.spells_played_turn: int = 0
        self.monsters_summoned_turn: int = 0
        self.leader_sf_cleave_turn: int = -1
        self.leader_survive_ping_turn: int = -1
        self.leader_dot_heal_turn: int = -1
        self.leader_survive_contagion_turn: int = -1
        self.leader_sf_ab_imm_turn: int = -1
        self.leader_face_steal_turn: int = -99
        self.leader_copied_play_turn: int = -1
        self.leader_sf_copy_deck_turn: int = -1
        self.leader_hand_steal_turn: int = -99
        self.leader_opp_xdraw_copy_turn: int = -1
        self.leader_opp_spell_mirror_turn: int = -1
        self.leader_sf_mirror_tok_turn: int = -1
        self.leader_grave_copy_turn: int = -99
        self.leader_adapt_atk_turn: int = -1
        self.leader_sf_haste_turn: int = -1
        self.leader_spell_spawn_turn: int = -99
        self.leader_sf_death_draw_turn: int = -1
        self.leader_sf_kill_spawn_turn: int = -1
        self.leader_swarm4_ping_turn: int = -1
        self.leader_split50_turn: int = -1
        self.leader_sf_ally_death_buff_turn: int = -1
        self.leader_death_spell_ret_turn: int = -1
        self.leader_sf_3spell_refund_turn: int = -1
        self.leader_opp_death_rev_turn: int = -1
        self.leader_sf_kill_g3_draw_turn: int = -1
        self.leader_sf_death_hand_turn: int = -1
        self.leader_best_grave_turn: int = -99
        self.leader_sf_grave_rec_draw_turn: int = -1
        self.leader_entomb_turn: int = -1
        self.leader_death_disc_hand_turn: int = -1
        self.leader_eclipse_death_turn: int = -99
        self.leader_tribe_skills_turn: int = 0
        self.leader_all_skills_turn: int = 0
        self.leader_sf_skill_def_heal_turn: int = -1
        self.leader_skill_draw_turn: int = -1
        self.leader_sf_recast_turn: int = -1
        self.leader_sf_skill_weaken_turn: int = -1
        self.leader_sf_next_summon_disc: int = 0
        self.leader_sf_next_summon_disc_turn: int = -1
        self.leader_post_skill_atk_turn: int = -1
        self.leader_sf_skill_self_buff_turn: int = -1
        self.leader_skill_mana_ref_turn: int = -1
        self.leader_2nd_skill_buff_turn: int = -1
        self.leader_sf_spell_imm_turn: int = -1
        self.leader_sf_spell_ping_deb_turn: int = -1
        self.leader_sf_sum_draw_spell_turn: int = -1
        self.leader_2nd_spell_aoe_turn: int = -1
        self.leader_sf_spell_strong_turn: int = -1
        self.leader_spell_all_tribe_turn: int = -1
        self.leader_sf_2nd_spell_draw_turn: int = -1
        self.leader_heavy_spell_ref_turn: int = -1
        self.leader_sf_post_spell_atk_turn: int = -1
        self.last_overheal: int = 0
        self.covenant_played_turn: int = 0
        self.cov_kill_copy_turn: int = -1
        self.cov_echo_card_id: int = 0
        self.cov_echo_turn: int = -1
        self.cov_opp_sum_copy_turn: int = -1
        self.cov_twin_turn: int = -1
        self.cov_mirror_2t_turn: int = -99
        self.cov_haste_turn: int = -1
        self.cov_t12_spawn_turn: int = -1
        self.cov_t13_clone_turn: int = -1
        self.cov_ally_deaths_acc: int = 0
        self.cov_death_return_turn: int = -1
        self.cov_first_death_revive_turn: int = -1
        self.cov_enemy_death_revive_turn: int = -1
        self.leader_spell_skill_immune_turns: int = 0
        self.leader_face_recoil_turns: int = 0
        self.attacks_made_turn: int = 0

        self.covenant_card_id: int = 0
        self.covenant_active: bool = False
        self.covenant_muted_turns: int = 0
        self.covenant_destroyed: bool = False
        self.covenant_ops: Optional[Dict[str, Any]] = None

        self.echo_next_spell: bool = False
        self.spell_power_temp: int = 0
        self.next_spell_power_bonus: int = 0
        self.skill_bonus_temp: int = 0
        self.skill_discount_temp: int = 0
        self.no_draw_turns: int = 0
        self.deck_out_lost: bool = False
        self.cards_played_turn: int = 0
        self.summons_turn: int = 0
        self.mana_spent_this_turn: int = 0
        self.cov_perm_hp_lost: int = 0
        self.lane_locked_turns: List[int] = [0] * BOARD_SLOTS
        self.savior_used_match: bool = False
        self.hs_ally_died_opp_turn: bool = False
        self.hs_special_played_turn: bool = False
        self.hs_face_dmg_taken_turn: int = 0
        self.hs_opp_attacked_unit_turn: bool = False
        self.hs_opp_attacked_face_turn: bool = False
        self.hs_opp_used_skill_turn: bool = False
        self.hs_opp_played_4plus_ms_turn: bool = False
        self.hs_opp_heavy_atk10_turn: bool = False
        self.hs_opp_any_attack_turn: bool = False
        self.hs_opp_healed_turn: bool = False
        self.hs_opp_enemy_died_turn: bool = False
        self.hs_opp_attacks_turn: int = 0
        self.hs_opp_first_init: int = 0
        self.hs_ally_dmg_taken_opp_turn: bool = False
        self.hs_opp_attacked_unprotected_turn: bool = False
        self.hs_opp_attacked_top_atk_turn: bool = False
        self.hs_opp_focus_fired_turn: bool = False
        self.hs_opp_broke_50pct_turn: bool = False
        self.hs_total_opp_dmg_turn: int = 0
        self.hs_opp_played_card_turn: bool = False
        self.hs_opp_extra_draw_turn: bool = False
        self.hs_opp_heavy_tier_atk_turn: bool = False
        self.hs_any_death_opp_turn: bool = False
        self.hs_opp_3plus_ss_turn: bool = False
        self.hs_opp_aoe_dmg_turn: bool = False
        self.hs_weakest_ally_start_ref: Any = None
        self.hs_weakest_ally_died_turn: bool = False
        self.hs_attacked_allies_set: set = set()
        self.hs_ally_deaths_opp_turn: int = 0
        self.hs_opp_summoned_turn: bool = False
        self.hs_opp_cards_played_turn: int = 0
        self.hs_opp_grave_start_len: int = 0
        self.hs_opp_sac_or_discard_turn: bool = False
        self.hs_opp_skills_turn: int = 0
        self.hs_opp_cc_ally_turn: bool = False
        self.hs_opp_attacked_skill_ally_turn: bool = False
        self.hs_opp_skill_attacker_turn: bool = False
        self.hs_opp_summoned_skill_turn: bool = False
        self.hs_next_skill_bonus: int = 0
        self.hs_next_skill_disc: int = 0
        self.hs_next_skill_cap1: bool = False
        self.hs_opp_dmg_spell_turn: bool = False
        self.hs_opp_non_dmg_spell_turn: bool = False
        self.hs_opp_single_ally_spell_turn: bool = False
        self.hs_opp_pre_atk_spell_turn: bool = False
        self.hs_opp_aoe_or_face_spell_turn: bool = False
        self.hs_opp_heavy_spell_turn: bool = False
        self.hs_next_spell_power: int = 0
        self.hs_next_echo_spell: bool = False
        self.first_spell_disc_1t: int = 0
        self.copy_disc_used_turn: bool = False
        self.slot_traps: List[int] = [0] * BOARD_SLOTS
        self.skill_tax_turns: int = 0
        self.skill_tax_amt: int = 0
        self.spell_tax_turns: int = 0
        self.spell_tax_amt: int = 0
        self.monster_tax_turns: int = 0
        self.monster_tax_amt: int = 0
        self.mana_burn_turns: int = 0
        self.mana_burn_dmg: int = 0
        self.death_mana_turn_rem: int = 0
        self.next_skill_disc_1t: int = 0
        self.turn_skill_disc_1t: int = 0
        self.free_skills_1t: bool = False
        self.skill_mana_refund_rem: int = 0
        self.last_spell_played_id: int = 0
        self.recalled_discounted_ids: set = set()
        self.no_sac_turns: int = 0
        self.ignore_opp_ref_ev_turn: int = -1
        self.overplay_punish_dmg: int = 0
        self.opp_ref: Optional["PlayerState"] = None
        self.cov_mana_bank_next: int = 0
        self.cov_death_mana_next: int = 0
        self.leader_tribe_summons_turn: int = 0
        self.leader_spell_disc_used_turn: bool = False
        self.leader_kill_trig_turn: int = -1
        self.leader_death_draw_turn: int = -1
        self.leader_heavy_mana_turn: bool = False
        self.telemetry: MatchTelemetry = MatchTelemetry()

    def active_covenant_ops(self) -> Optional[Dict[str, Any]]:
        if self.covenant_active and self.covenant_ops and self.covenant_muted_turns <= 0:
            return self.covenant_ops
        return None

    def hand_limit(self) -> int:
        cov = self.active_covenant_ops()
        if cov:
            return min(MAX_HAND, int(cov.get("max_hand_self", MAX_HAND)))
        return MAX_HAND

    def board_limit(self) -> int:
        cov = self.active_covenant_ops()
        if cov:
            return min(BOARD_SLOTS, int(cov.get("max_board_self", BOARD_SLOTS)))
        return BOARD_SLOTS

    def mana_cap(self) -> int:
        cov = self.active_covenant_ops()
        if cov:
            cm = int(cov.get("max_mana_self", 0))
            if 0 < cm < 10:
                return cm
        return MAX_MANA_CAP

    def add_to_hand(self, card_id: int, cost_mod: int = 0, drawn_turn: int = 0, is_copied: bool = False) -> Optional[int]:
        """Adds card to hand. If hand is already at limit (Max 7), burns OLDEST card to graveyard."""
        if not card_id or int(card_id) <= 0 or int(card_id) >= 9000:
            return None
        burned: Optional[int] = None
        cap = self.hand_limit()
        while len(self.hand) >= cap and self.hand:
            oldest = self.hand.pop(0)
            self.graveyard.append(oldest.card_id)
            self.telemetry.cards_burned_hand7 += 1
            burned = oldest.card_id
        self.hand.append(HandCard(card_id, cost_mod, drawn_turn, is_copied=is_copied))
        self.telemetry.cards_drawn_ids.append(int(card_id))
        return burned

    def board_units(self) -> List[MonsterUnit]:
        return [u for u in self.board if u is not None]

    def board_count(self) -> int:
        return sum(1 for u in self.board if u is not None)

    def empty_slots(self) -> List[int]:
        return [i for i in range(BOARD_SLOTS) if self.board[i] is None and self.lane_locked_turns[i] <= 0]

    def heal_hp(self, amount: int) -> int:
        if self.anti_heal_turns > 0:
            return 0
        cov = self.active_covenant_ops()
        if cov and (cov.get("ban_self_heal") or cov.get("both_no_heal")):
            return 0
        if self.opp_ref is not None:
            ocov = self.opp_ref.active_covenant_ops()
            if ocov and ocov.get("both_no_heal"):
                return 0
        amt = max(0, int(amount))
        if amt <= 0 or self.hp <= 0:
            self.last_overheal = 0
            return 0
        if cov and cov.get("cov_double_all_healing"):
            amt *= 2
        eff_max = 9999 if (cov and int(cov.get("cov_uncap_hp_win_at_500", 0)) > 0) else self.max_hp
        healed = min(amt, max(0, eff_max - self.hp))
        self.last_overheal = max(0, amt - healed)
        if healed > 0:
            self.hp += healed
            self.telemetry.hp_healed += healed
        return healed


class MatchResult:
    __slots__ = ("winner", "turns", "win_reason", "telemetry", "final_hp", "decks", "turn_events")

    def __init__(
        self,
        winner: int,
        turns: int,
        win_reason: str,
        telemetry: Tuple[MatchTelemetry, MatchTelemetry],
        final_hp: Tuple[int, int],
        decks: Tuple[List[int], List[int]],
        turn_events: Optional[List[Tuple[int, int, int, int, int]]] = None,
    ) -> None:
        self.winner: int = int(winner)  # 0 or 1 (-1 draw)
        self.turns: int = int(turns)
        self.win_reason: str = win_reason
        self.telemetry: Tuple[MatchTelemetry, MatchTelemetry] = telemetry
        self.final_hp: Tuple[int, int] = final_hp
        self.decks: Tuple[List[int], List[int]] = decks
        # Per-turn tuple: (turn_num, dmg_dealt, kills, lead_swing, highlights)
        self.turn_events: List[Tuple[int, int, int, int, int]] = turn_events or []
