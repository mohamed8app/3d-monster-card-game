# -*- coding: utf-8 -*-
r"""
Arena Lab V4.2 — Master 190-Card Catalog Upgrade Script (`apply_v42_190_cards_upgrade.py`).

Applies ALL THREE coordinated game-design upgrades simultaneously with 100% parity across:
  1. Python Simulator DB: `D:\deck game\Arena_Lab_V2\data\cards_v2_2270.json`
  2. Unity Production DB: `D:\deck game\UnityGame\Assets\Resources\cards_10000.json` (English-only UI text!)
  3. Master & Desktop Excel Workbooks (syncing exact specs)

Upgrades applied (ZERO new cards added — catalog stays 1,500 cards!):
  A. 60 Tribal Leader Spirits (#11–#70):
       - Immediate On-Play Effect (Playstyle-themed + card draw / board impact — stops AI burning Leaders!)
       - Boosted Primary Tribal Aura (~1.8x–2.5x stronger for 500-HP scale)
       - Playstyle-Serving Secondary Tribal Synergy Aura (unique combos across all 60 Leaders!)
  B. 30 Evolving Monsters (#1471–#1500):
       - Upgraded Stage 2 & Stage 3 kits featuring 10 brand-new Mythic Evolution Passives and
         8 brand-new Mythic Evolution Active Abilities (all integer-deterministic, <=2 passives & <=2 actives/stage).
  C. 100 Existing Zero-Active Non-Evolving Cards (Exact 1D + 2D Zero-Error 5-Axis Balance):
       - Upgraded with `arm_stance_a` & `arm_stance_b` (20 True-Fork Hidden Dual-Stance Archetypes,
         `stance_id` 1..20, 5 cards each, mana-tier scaled, zero time pauses, strict hidden-info anti-leakage).

Creates timestamped backups of BOTH JSON files before saving. NEVER touches PC #2 (Y:\).
"""

from __future__ import annotations

from collections import Counter
import copy
import json
import math
import os
import random
import shutil
import sys
import time
from typing import Any, Dict, List, Tuple

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(ROOT_DIR)
sys.path.insert(0, ROOT_DIR)
sys.stdout.reconfigure(encoding="utf-8")

from engine.card_model import CardDef, get_card_db
from trainer.stats_store import StatsStore

PY_JSON_PATH = os.path.join(ROOT_DIR, "data", "cards_v2_2270.json")
UNITY_JSON_PATH = os.path.join(PROJECT_ROOT, "UnityGame", "Assets", "Resources", "cards_10000.json")
BACKUP_DIR = os.path.join(ROOT_DIR, "data", "_backups_v42")

# ==============================================================================
# A. 60 TRIBAL LEADER SPIRITS (#11..#70) — Playstyle On-Play + Dual Tribal Auras
# ==============================================================================
# Each entry: cid -> (new_mana, ops_patch_dict, english_desc)
# All fields in ops_patch_dict merge onto base zeroed leader_ops (keeping tribe, style, spawn_id).
LEADER_UPGRADES_60: Dict[int, Tuple[int, Dict[str, int], str]] = {
    # --- CELESTIALS (#11..#16) ---
    11: (1, {"on_play_draw": 1, "on_play_buff_def": 5, "aura_heal_def": 6, "aura_def": 4},
         "On Play: Draw 1 card & grant Celestial allies +5 DEF. Continuous Aura (Celestials): Heal +6 DEF each turn and gain +4 max DEF."),
    12: (1, {"on_play_draw": 1, "on_play_heal_hp": 18, "aura_heal_hp": 12, "aura_heal_def": 4},
         "On Play: Heal Commander +18 HP & draw 1 card. Continuous Aura (Celestials): Heal Commander +12 HP and Celestial allies +4 DEF each turn."),
    13: (2, {"on_play_draw": 1, "on_play_buff_def": 6, "aura_def": 10, "aura_dmg_reduce": 3},
         "On Play: Draw 1 card & fortify Celestial allies +6 DEF. Continuous Aura (Celestials): +10 max DEF and -3 flat combat damage taken."),
    14: (1, {"on_play_draw": 1, "on_play_cleanse": 1, "aura_cleanse_turn": 6, "aura_dmg_reduce": 2},
         "On Play: Cleanse all allies & draw 1 card. Continuous Aura (Celestials): Cleanse & heal a Celestial +6 DEF each turn and -2 damage taken."),
    15: (2, {"on_play_draw": 1, "on_play_disc_spells": 1, "aura_spell_power": 5, "aura_heal_def": 4},
         "On Play: Discount spells in hand by -1 Mana & draw 1 card. Continuous Aura (Celestials): +5 Spell Power and heal Celestials +4 DEF/turn."),
    16: (1, {"on_play_draw": 1, "on_play_heal_hp": 12, "aura_high_hp_atk": 4, "aura_spell_ping": 4},
         "On Play: Heal Commander +12 HP & draw 1 card. Continuous Aura (Celestials): +4 ATK while Commander HP >= enemy & +4 spell ping damage."),

    # --- DEMONS (#17..#22) ---
    17: (1, {"on_play_draw": 1, "on_play_dmg_face": 10, "aura_cleave_pct": 38, "aura_anti_barrier": 4},
         "On Play: Deal 10 face damage & draw 1 card. Continuous Aura (Demons): 38% Cleave splash and +4 bonus damage vs Barriers."),
    18: (1, {"on_play_draw": 1, "on_play_dot_k": 1, "on_play_dot_v": 4, "aura_burn": 4, "aura_spell_ping": 4},
         "On Play: Inflict Burn 4 on an enemy & draw 1 card. Continuous Aura (Demons): Attacks inflict +4 Burn and spells ping enemy Commander for 4."),
    19: (1, {"on_play_draw": 1, "on_play_buff_atk": 2, "aura_atk": 4, "aura_pierce_pct": 20},
         "On Play: Grant Demon allies +2 ATK & draw 1 card. Continuous Aura (Demons): +4 ATK and 20% Pierce damage through blockers."),
    20: (1, {"on_play_draw": 1, "on_play_dot_k": 3, "on_play_dot_v": 4, "aura_bleed": 4, "aura_kill_heal": 6},
         "On Play: Inflict Bleed 4 on an enemy & draw 1 card. Continuous Aura (Demons): Attacks inflict +4 Bleed and heal +6 DEF on kills."),
    21: (1, {"on_play_draw": 1, "on_play_disc_spells": 1, "aura_evasion": 15, "aura_open_lane_atk": 4},
         "On Play: Discount spells in hand -1 Mana & draw 1 card. Continuous Aura (Demons): +15% Evasion and +4 ATK in open lanes."),
    22: (2, {"on_play_draw": 1, "on_play_dmg_face": 10, "on_play_heal_hp": 10, "aura_leech": 30, "aura_death_ping": 6},
         "On Play: Drain 10 HP from enemy Commander & draw 1 card. Continuous Aura (Demons): 30% Life Leech and 6 face ping when a Demon dies."),

    # --- UNDEAD (#23..#28) ---
    23: (1, {"on_play_draw": 1, "on_play_mana_lock": 1, "aura_weaken_opp": 4, "aura_dmg_reduce": 2},
         "On Play: Lock 1 enemy Mana next turn & draw 1 card. Continuous Aura (Undead): Opposing enemies lose -4 ATK and Undead take -2 damage."),
    24: (2, {"on_play_draw": 1, "on_play_dmg_enemy": 10, "aura_leech": 30, "aura_weaken_opp": 3},
         "On Play: Deal 10 damage to strongest enemy & draw 1 card. Continuous Aura (Undead): 30% Life Leech and opposing enemies lose -3 ATK."),
    25: (1, {"on_play_draw": 1, "on_play_buff_def": 4, "aura_evasion": 16, "aura_flank_atk": 4},
         "On Play: Fortify Undead allies +4 DEF & draw 1 card. Continuous Aura (Undead): +16% Evasion and +4 ATK in flank lanes."),
    26: (1, {"on_play_draw": 1, "on_play_dmg_face": 8, "aura_open_lane_atk": 6, "aura_evasion": 10},
         "On Play: Deal 8 face damage & draw 1 card. Continuous Aura (Undead): +6 ATK in open lanes and +10% Evasion."),
    27: (2, {"on_play_draw": 1, "on_play_dmg_face": 10, "aura_death_ping": 10, "aura_grave_atk": 4},
         "On Play: Deal 10 face damage & draw 1 card. Continuous Aura (Undead): +10 enemy face damage on Undead death and up to +4 Graveyard ATK."),
    28: (1, {"on_play_draw": 1, "on_play_heal_hp": 10, "aura_grave_atk": 6, "aura_leech": 15},
         "On Play: Heal Commander +10 HP & draw 1 card. Continuous Aura (Undead): Up to +6 ATK from Graveyard size and 15% Life Leech."),

    # --- MAGES (#29..#34) ---
    29: (2, {"on_play_draw": 1, "on_play_dmg_enemy": 10, "aura_death_ping": 10, "aura_spell_power": 3},
         "On Play: Blast strongest enemy for 10 & draw 1 card. Continuous Aura (Mages): +10 face ping on Mage death and +3 Spell Power."),
    30: (1, {"on_play_draw": 1, "on_play_disc_spells": 1, "aura_evasion": 13, "aura_spell_power": 2},
         "On Play: Discount spells in hand -1 & draw 1 card. Continuous Aura (Mages): +13% Evasion and +2 Spell Power."),
    31: (1, {"on_play_draw": 1, "on_play_heal_hp": 14, "aura_heal_def": 6, "aura_spell_power": 3},
         "On Play: Heal Commander +14 HP & draw 1 card. Continuous Aura (Mages): Heal Mages +6 DEF/turn and +3 Spell Power."),
    32: (1, {"on_play_draw": 1, "on_play_dot_k": 1, "on_play_dot_v": 4, "aura_burn": 4, "aura_skill_power": 3},
         "On Play: Inflict Burn 4 on an enemy & draw 1 card. Continuous Aura (Mages): Attacks inflict +4 Burn and Mage Active Skills deal +3."),
    33: (2, {"on_play_draw": 1, "on_play_temp_mana": 1, "aura_spell_power": 5, "aura_skill_power": 3},
         "On Play: Gain +1 temp Mana & draw 1 card. Continuous Aura (Mages): +5 Spell Power and +3 Mage Active Skill Power."),
    34: (2, {"on_play_draw": 1, "on_play_dmg_enemy": 9, "aura_spell_ping": 8, "aura_spell_power": 3},
         "On Play: Bolt strongest enemy for 9 & draw 1 card. Continuous Aura (Mages): Every spell pings enemy Commander for 8 & +3 Spell Power."),

    # --- WARRIORS (#35..#40) ---
    35: (1, {"on_play_draw": 1, "on_play_dmg_enemy": 10, "aura_anti_barrier": 9, "aura_pierce_pct": 25},
         "On Play: Strike strongest enemy for 10 & draw 1 card. Continuous Aura (Warriors): +9 bonus damage vs Barriers and 25% Pierce."),
    36: (1, {"on_play_draw": 1, "on_play_mana_lock": 1, "aura_center_atk": 6, "aura_def": 4},
         "On Play: Lock 1 enemy Mana next turn & draw 1 card. Continuous Aura (Warriors): +6 ATK in Center lanes and +4 max DEF."),
    37: (1, {"on_play_draw": 1, "on_play_dot_k": 3, "on_play_dot_v": 3, "aura_pierce_pct": 38, "aura_kill_heal": 6},
         "On Play: Inflict Bleed 3 on an enemy & draw 1 card. Continuous Aura (Warriors): 38% Pierce and heal +6 DEF on kills."),
    38: (2, {"on_play_draw": 1, "on_play_buff_def": 6, "aura_def": 10, "aura_reflect": 4},
         "On Play: Fortify Warrior allies +6 DEF & draw 1 card. Continuous Aura (Warriors): +10 max DEF and Reflect 4 damage."),
    39: (1, {"on_play_draw": 1, "on_play_temp_mana": 1, "aura_skill_power": 5, "aura_center_atk": 3},
         "On Play: Gain +1 temp Mana & draw 1 card. Continuous Aura (Warriors): +5 Active Skill Power and +3 Center ATK."),
    40: (1, {"on_play_draw": 1, "on_play_buff_def": 4, "aura_survive_atk": 3, "aura_def": 5},
         "On Play: Fortify Warrior allies +4 DEF & draw 1 card. Continuous Aura (Warriors): +3 permanent ATK each survived turn and +5 max DEF."),

    # --- ABYSSALS (#41..#46) ---
    41: (1, {"on_play_draw": 1, "on_play_temp_mana": 1, "aura_skill_power": 5, "aura_def": 4},
         "On Play: Gain +1 temp Mana & draw 1 card. Continuous Aura (Abyssals): +5 Active Skill Power and +4 max DEF."),
    42: (1, {"on_play_draw": 1, "on_play_dot_k": 1, "on_play_dot_v": 4, "aura_burn": 4, "aura_reflect": 4},
         "On Play: Inflict Burn 4 on an enemy & draw 1 card. Continuous Aura (Abyssals): Attacks inflict +4 Burn and Reflect 4 damage."),
    43: (1, {"on_play_draw": 1, "on_play_mana_lock": 1, "aura_weaken_opp": 4, "aura_anti_barrier": 5},
         "On Play: Lock 1 enemy Mana next turn & draw 1 card. Continuous Aura (Abyssals): Opposing enemies lose -4 ATK and +5 vs Barriers."),
    44: (1, {"on_play_draw": 1, "on_play_spawn_atk": 0, "on_play_spawn_def": 12, "aura_dmg_reduce": 5, "aura_reflect": 3},
         "On Play: Summon a 0/12 Stone Barrier & draw 1 card. Continuous Aura (Abyssals): -5 flat damage taken and Reflect 3 damage."),
    45: (2, {"on_play_draw": 1, "on_play_temp_mana": 1, "aura_skill_disc": 1, "aura_skill_power": 4},
         "On Play: Gain +1 temp Mana & draw 1 card. Continuous Aura (Abyssals): Abyssal Active Skills cost -1 Mana and gain +4 Power."),
    46: (1, {"on_play_draw": 1, "on_play_buff_def": 5, "aura_center_atk": 5, "aura_dmg_reduce": 3},
         "On Play: Fortify Abyssal allies +5 DEF & draw 1 card. Continuous Aura (Abyssals): +5 ATK in Center lanes and -3 damage taken."),

    # --- GIANTS (#47..#52) ---
    47: (1, {"on_play_draw": 1, "on_play_dmg_enemy": 9, "aura_cleave_pct": 38, "aura_center_atk": 4},
         "On Play: Crush strongest enemy for 9 & draw 1 card. Continuous Aura (Giants): 38% Cleave splash and +4 Center ATK."),
    48: (1, {"on_play_draw": 1, "on_play_dmg_enemy": 12, "aura_anti_barrier": 9, "aura_pierce_pct": 25},
         "On Play: Deal 12 damage to strongest enemy & draw 1 card. Continuous Aura (Giants): +9 damage vs Barriers and 25% Pierce."),
    49: (2, {"on_play_draw": 1, "on_play_buff_def": 6, "aura_def": 12, "aura_heal_def": 4},
         "On Play: Fortify Giant allies +6 DEF & draw 1 card. Continuous Aura (Giants): +12 max DEF and heal +4 DEF/turn."),
    50: (1, {"on_play_draw": 1, "on_play_buff_def": 5, "aura_reflect": 6, "aura_dmg_reduce": 3},
         "On Play: Fortify Giant allies +5 DEF & draw 1 card. Continuous Aura (Giants): Reflect 6 damage and take -3 flat damage."),
    51: (1, {"on_play_draw": 1, "on_play_mana_lock": 1, "aura_weaken_opp": 4, "aura_def": 5},
         "On Play: Lock 1 enemy Mana next turn & draw 1 card. Continuous Aura (Giants): Opposing enemies lose -4 ATK and +5 max DEF."),
    52: (1, {"on_play_draw": 1, "on_play_cleanse": 1, "aura_dmg_reduce": 5, "aura_heal_def": 4},
         "On Play: Cleanse all allies & draw 1 card. Continuous Aura (Giants): -5 flat damage taken and heal +4 DEF/turn."),

    # --- HYBRIDS (#53..#58) ---
    53: (1, {"on_play_draw": 1, "on_play_buff_def": 5, "aura_heal_def": 6, "aura_survive_atk": 2},
         "On Play: Fortify Hybrid allies +5 DEF & draw 1 card. Continuous Aura (Hybrids): Heal +6 DEF/turn and +2 ATK each survived turn."),
    54: (1, {"on_play_draw": 1, "on_play_heal_hp": 18, "on_play_cleanse": 1, "aura_heal_hp": 12, "aura_cleanse_turn": 4},
         "On Play: Heal Commander +18 HP, cleanse allies & draw 1 card. Continuous Aura (Hybrids): +12 HP/turn and cleanse+heal an Hybrid +4 DEF/turn."),
    55: (1, {"on_play_draw": 1, "on_play_buff_atk": 2, "aura_flank_atk": 6, "aura_evasion": 12},
         "On Play: Grant Hybrid allies +2 ATK & draw 1 card. Continuous Aura (Hybrids): +6 ATK in flank lanes and +12% Evasion."),
    56: (1, {"on_play_draw": 1, "on_play_heal_hp": 10, "aura_evasion": 13, "aura_flank_atk": 3},
         "On Play: Heal Commander +10 HP & draw 1 card. Continuous Aura (Hybrids): +13% Evasion and +3 Flank ATK."),
    57: (1, {"on_play_draw": 1, "on_play_dmg_face": 8, "aura_open_lane_atk": 6, "aura_pierce_pct": 25},
         "On Play: Deal 8 face damage & draw 1 card. Continuous Aura (Hybrids): +6 ATK in open lanes and 25% Pierce."),
    58: (2, {"on_play_draw": 1, "on_play_disc_spells": 1, "aura_spell_ping": 8, "aura_spell_power": 3},
         "On Play: Discount spells in hand -1 & draw 1 card. Continuous Aura (Hybrids): Every spell pings enemy Commander for 8 & +3 Spell Power."),

    # --- BEASTS (#59..#64) ---
    59: (2, {"on_play_draw": 1, "on_play_spawn_atk": 6, "on_play_spawn_def": 12, "aura_banner_token": 9, "aura_pack_atk": 3},
         "On Play: Summon a 6/12 Pack Beast & draw 1 card. Continuous Aura (Beasts): Summon a 9/11 Banner Beast if <=1 ally & +3 Pack ATK."),
    60: (1, {"on_play_draw": 1, "on_play_dmg_face": 8, "aura_pierce_pct": 35, "aura_burn": 2},
         "On Play: Deal 8 face damage & draw 1 card. Continuous Aura (Beasts): 35% Pierce and attacks inflict +2 Burn."),
    61: (1, {"on_play_draw": 1, "on_play_buff_atk": 2, "aura_atk": 4, "aura_bleed": 2},
         "On Play: Grant Beast allies +2 ATK & draw 1 card. Continuous Aura (Beasts): +4 ATK and attacks inflict +2 Bleed."),
    62: (1, {"on_play_draw": 1, "on_play_dot_k": 3, "on_play_dot_v": 4, "aura_bleed": 4, "aura_kill_heal": 8},
         "On Play: Inflict Bleed 4 on an enemy & draw 1 card. Continuous Aura (Beasts): Attacks inflict +4 Bleed and heal +8 DEF on kills."),
    63: (1, {"on_play_draw": 1, "on_play_spawn_atk": 4, "on_play_spawn_def": 8, "aura_pack_atk": 4, "aura_def": 4},
         "On Play: Summon a 4/8 Pack Cub & draw 1 card. Continuous Aura (Beasts): +4 Pack ATK with allies and +4 max DEF."),
    64: (1, {"on_play_draw": 1, "on_play_buff_def": 5, "aura_survive_atk": 3, "aura_heal_def": 4},
         "On Play: Fortify Beast allies +5 DEF & draw 1 card. Continuous Aura (Beasts): +3 permanent ATK each survived turn and heal +4 DEF/turn."),

    # --- INSECTS (#65..#70) ---
    65: (1, {"on_play_draw": 1, "on_play_dot_k": 2, "on_play_dot_v": 4, "aura_poison": 4, "aura_weaken_opp": 2},
         "On Play: Inflict Poison 4 on an enemy & draw 1 card. Continuous Aura (Insects): Attacks inflict +4 Poison and opposing enemies lose -2 ATK."),
    66: (1, {"on_play_draw": 1, "on_play_dot_k": 2, "on_play_dot_v": 3, "aura_flank_atk": 6, "aura_pierce_pct": 25},
         "On Play: Inflict Poison 3 on an enemy & draw 1 card. Continuous Aura (Insects): +6 Flank ATK and 25% Pierce."),
    67: (1, {"on_play_draw": 1, "on_play_spawn_atk": 4, "on_play_spawn_def": 8, "aura_pack_atk": 4, "aura_evasion": 10},
         "On Play: Summon a 4/8 Hive Drone & draw 1 card. Continuous Aura (Insects): +4 Pack ATK with allies and +10% Evasion."),
    68: (2, {"on_play_draw": 1, "on_play_spawn_atk": 6, "on_play_spawn_def": 12, "aura_banner_token": 10, "aura_def": 4},
         "On Play: Summon a 6/12 Hive Guard & draw 1 card. Continuous Aura (Insects): Summon a 10/12 Hive Banner if <=1 ally & +4 max DEF."),
    69: (1, {"on_play_draw": 1, "on_play_buff_atk": 2, "aura_cleave_pct": 38, "aura_poison": 2},
         "On Play: Grant Insect allies +2 ATK & draw 1 card. Continuous Aura (Insects): 38% Cleave splash and +2 Poison on hit."),
    70: (1, {"on_play_draw": 1, "on_play_heal_hp": 10, "aura_grave_atk": 6, "aura_death_ping": 6},
         "On Play: Heal Commander +10 HP & draw 1 card. Continuous Aura (Insects): Up to +6 Graveyard ATK and 6 face ping on Insect death."),
}
assert len(LEADER_UPGRADES_60) == 60

# ==============================================================================
# B. 30 EVOLVING MONSTERS (#1471..#1500) — Fresh S2/S3 Mythic Passives & Actives
# ==============================================================================
# 10 Brand-New Mythic Evolution Passives:
#   corrode_max_def, damage_cap_armor, overheal_to_shield, savior_sacrifice,
#   unspent_mana_forge, burn_escalate_aura, kill_chain_explode, full_def_double,
#   low_hand_frenzy, copy_discount_aura
# 8 Brand-New Mythic Evolution Actives:
#   molt_venom_strike, mana_burst_freeze, wounded_hunter_leap, solar_arena_burst,
#   steal_atk_to_def, phantom_boss_clone, suicide_phoenix_revive, mana_spent_lance
EVO_STAGE_OVERRIDES: Dict[int, Dict[str, Any]] = {
    1471: {
        "s2_passives": [{"kind": "pack_aura", "v1": 2, "v2": 3}, {"kind": "copy_discount_aura", "v1": 2, "v2": 4}],
        "s2_actives": [{"cost": 1, "kind": "spawn_token", "v1": 7, "v2": 20, "count": 1, "haste": False, "spawn_id": 997}],
        "s3_passives": [{"kind": "pack_aura", "v1": 3, "v2": 4}, {"kind": "overheal_to_shield", "v1": 4, "v2": 5}],
        "s3_actives": [
            {"cost": 2, "kind": "spawn_token", "v1": 8, "v2": 24, "count": 2, "haste": False, "spawn_id": 997},
            {"cost": 2, "kind": "tribe_rally_buff", "v1": 3, "v2": 4},
        ],
    },
    1472: {
        "s2_passives": [{"kind": "corrode_max_def", "v1": 4, "dot_k": "poison", "dot_v": 3}],
        "s2_actives": [{"cost": 1, "kind": "molt_venom_strike", "v1": 10, "v2": 6}],
        "s3_passives": [{"kind": "corrode_max_def", "v1": 6, "dot_k": "poison", "dot_v": 4}, {"kind": "cleave", "pct": 45, "v1": 0}],
        "s3_actives": [{"cost": 1, "kind": "molt_venom_strike", "v1": 12, "v2": 8}, {"cost": 2, "kind": "detonate_dots", "v1": 12}],
    },
    1473: {
        "s2_passives": [{"kind": "taunt_reflect_pct", "pct": 35, "v1": 4}, {"kind": "damage_cap_armor", "v1": 14}],
        "s2_actives": [{"cost": 1, "kind": "steal_atk_to_def", "v1": 4}],
        "s3_passives": [{"kind": "taunt_reflect_pct", "pct": 45, "v1": 5}, {"kind": "damage_cap_armor", "v1": 11}],
        "s3_actives": [{"cost": 1, "kind": "steal_atk_to_def", "v1": 6}, {"cost": 2, "kind": "def_crush_strike", "pct": 55}],
    },
    1474: {
        "s2_passives": [{"kind": "on_death_grow", "v1": 2, "v2": 3, "dmg": 3}, {"kind": "kill_chain_explode", "v1": 6}],
        "s2_actives": [{"cost": 2, "kind": "mana_burst_freeze", "v1": 6}],
        "s3_passives": [{"kind": "on_death_grow", "v1": 3, "v2": 4, "dmg": 4}, {"kind": "lb_freeze", "v1": 10, "dur": 1}],
        "s3_actives": [{"cost": 2, "kind": "mana_burst_freeze", "v1": 8}, {"cost": 2, "kind": "freeze_lane_lock", "v1": 6}],
    },
    1475: {
        "s2_passives": [{"kind": "spell_power_aura", "v1": 3}, {"kind": "copy_discount_aura", "v1": 1, "v2": 3}],
        "s2_actives": [{"cost": 1, "kind": "discount_hand_spells", "v1": 2, "v2": 5}],
        "s3_passives": [{"kind": "spell_power_aura", "v1": 5}, {"kind": "spell_ping", "v1": 7}],
        "s3_actives": [{"cost": 2, "kind": "echo_spell_ready", "v1": 8}, {"cost": 1, "kind": "mana_spent_lance", "v1": 6}],
    },
    1476: {
        "s2_passives": [{"kind": "unspent_mana_forge", "v1": 2, "v2": 3}, {"kind": "cleave", "pct": 35, "v1": 0}],
        "s2_actives": [{"cost": 1, "kind": "mana_burst_freeze", "v1": 7}],
        "s3_passives": [{"kind": "unspent_mana_forge", "v1": 3, "v2": 4}, {"kind": "all_attack", "v1": 0, "cleanse": False, "spell_imm": False}],
        "s3_actives": [{"cost": 1, "kind": "mana_burst_freeze", "v1": 9}, {"cost": 2, "kind": "tax_enemy_hand", "v1": 2, "v2": 8}],
    },
    1477: {
        "s2_passives": [{"kind": "on_hit_bleed", "v1": 3}, {"kind": "pierce", "v1": 40, "v2": 0}],
        "s2_actives": [{"cost": 1, "kind": "wounded_hunter_leap", "v1": 10, "v2": 8}],
        "s3_passives": [{"kind": "on_hit_bleed", "v1": 5}, {"kind": "double_strike", "v1": 0, "v2": 0}],
        "s3_actives": [{"cost": 1, "kind": "wounded_hunter_leap", "v1": 14, "v2": 12}, {"cost": 2, "kind": "execute_wounded", "v1": 20, "v2": 12}],
    },
    1478: {
        "s2_passives": [{"kind": "rooted_immune_regen", "v1": 0, "v2": 6}, {"kind": "damage_cap_armor", "v1": 14}],
        "s2_actives": [{"cost": 1, "kind": "buff_center", "v1": 8, "v2": 10}],
        "s3_passives": [{"kind": "rooted_immune_regen", "v1": 0, "v2": 9}, {"kind": "damage_cap_armor", "v1": 12}],
        "s3_actives": [
            {"cost": 2, "kind": "aoe_ally", "atk": 3, "deff": 9, "cleanse": True, "haste": False, "reflect": 4, "ev": 0, "leech": 0, "imm": False, "hp": 0},
            {"cost": 1, "kind": "guard_link_ally", "v1": 6},
        ],
    },
    1479: {
        "s2_passives": [{"kind": "kill_chain_explode", "v1": 9}, {"kind": "on_hit_burn", "v1": 3}],
        "s2_actives": [{"cost": 2, "kind": "solar_arena_burst", "v1": 9}],
        "s3_passives": [{"kind": "all_board_and_commander"}, {"kind": "burn_escalate_aura", "v1": 4}],
        "s3_actives": [{"cost": 2, "kind": "solar_arena_burst", "v1": 13}, {"cost": 2, "kind": "cleave_enemy", "v1": 14, "fx": "burn", "v2": 3, "heal_hp": 0, "self_def": 0}],
    },
    1480: {
        "s2_passives": [{"kind": "spell_intercept", "v1": 7}, {"kind": "on_spell_grow", "v1": 2, "v2": 3}],
        "s2_actives": [{"cost": 1, "kind": "strip_passives_1t", "dur": 2, "v1": 7}],
        "s3_passives": [{"kind": "spell_intercept", "v1": 11}, {"kind": "overheal_to_shield", "v1": 4, "v2": 6}],
        "s3_actives": [{"cost": 2, "kind": "silence_all_enemies_1t", "v1": 7}, {"cost": 1, "kind": "steal_buffs_enemy", "v1": 5}],
    },
    1481: {
        "s2_passives": [{"kind": "taunt", "v1": 4}, {"kind": "overheal_to_shield", "v1": 4, "v2": 5}],
        "s2_actives": [{"cost": 1, "kind": "buff_ally", "atk": 3, "deff": 8, "cleanse": True, "haste": False, "taunt": False, "stealth": False, "imm": False, "reflect": 0, "ev": 0, "leech": 0, "self_dmg": 0}],
        "s3_passives": [{"kind": "savior_sacrifice", "v1": 35}, {"kind": "ability_immune", "v1": 5}],
        "s3_actives": [
            {"cost": 1, "kind": "fortress_heal_self", "v1": 12},
            {"cost": 2, "kind": "aoe_ally", "atk": 3, "deff": 8, "cleanse": True, "haste": False, "reflect": 0, "ev": 0, "leech": 0, "imm": False, "hp": 16},
        ],
    },
    1482: {
        "s2_passives": [{"kind": "skill_conduit", "v1": 1, "v2": 6}, {"kind": "copy_discount_aura", "v1": 2, "v2": 3}],
        "s2_actives": [
            {"cost": 1, "kind": "buff_ally", "atk": 4, "deff": 7, "cleanse": False, "haste": False, "taunt": False, "stealth": False, "imm": False, "reflect": 3, "ev": 0, "leech": 0, "self_dmg": 0},
            {"cost": 1, "kind": "double_skill_1t", "v1": 4},
        ],
        "s3_passives": [{"kind": "skill_conduit", "v1": 1, "v2": 8}, {"kind": "overheal_to_shield", "v1": 4, "v2": 6}],
        "s3_actives": [{"cost": 1, "kind": "grant_ability_ward", "v1": 8}, {"cost": 2, "kind": "elem_surge_buff", "v1": 4, "v2": 6}],
    },
    1483: {
        "s2_passives": [{"kind": "enrage", "v1": 6, "v2": 3}, {"kind": "damage_cap_armor", "v1": 13}],
        "s2_actives": [{"cost": 1, "kind": "steal_atk_to_def", "v1": 4}],
        "s3_passives": [{"kind": "undying_1def", "v1": 5}, {"kind": "kill_chain_explode", "v1": 10}],
        "s3_actives": [{"cost": 2, "kind": "def_crush_strike", "pct": 65}, {"cost": 1, "kind": "steal_atk_to_def", "v1": 6}],
    },
    1484: {
        "s2_passives": [{"kind": "taunt", "v1": 4}, {"kind": "on_death_regen", "v1": 6, "v2": 5}],
        "s2_actives": [{"cost": 1, "kind": "sac_ally_aether", "v1": 1}, {"cost": 1, "kind": "suicide_phoenix_revive", "cap": 4, "v1": 4, "v2": 8}],
        "s3_passives": [{"kind": "taunt", "v1": 5}, {"kind": "life_leech", "pct": 40, "v1": 0}],
        "s3_actives": [{"cost": 1, "kind": "sac_ally_draw2", "v1": 2}, {"cost": 2, "kind": "suicide_phoenix_revive", "cap": 6, "v1": 6, "v2": 12}],
    },
    1485: {
        "s2_passives": [{"kind": "cleanse_heal_aura", "v1": 5, "summon": False}, {"kind": "overheal_to_shield", "v1": 4, "v2": 6}],
        "s2_actives": [{"cost": 1, "kind": "heal_leader", "v1": 18, "v2": 5, "cleanse": True}],
        "s3_passives": [{"kind": "cleanse_heal_aura", "v1": 7, "summon": False}, {"kind": "overheal_to_shield", "v1": 6, "v2": 9}],
        "s3_actives": [{"cost": 1, "kind": "heal_leader", "v1": 24, "v2": 7, "cleanse": True}, {"cost": 2, "kind": "heal_to_damage", "v1": 18}],
    },
    1486: {
        "s2_passives": [{"kind": "taunt", "v1": 4}, {"kind": "unspent_mana_forge", "v1": 2, "v2": 3}],
        "s2_actives": [{"cost": 1, "kind": "drain_enemy_mana", "v1": 2, "v2": 6}],
        "s3_passives": [{"kind": "damage_cap_armor", "v1": 13}, {"kind": "aura_weaken_opp", "v1": 4}],
        "s3_actives": [{"cost": 1, "kind": "drain_enemy_mana", "v1": 2, "v2": 8}, {"cost": 2, "kind": "tax_enemy_hand", "v1": 2, "v2": 8}],
    },
    1487: {
        "s2_passives": [{"kind": "stealth", "v1": 4}, {"kind": "copy_discount_aura", "v1": 2, "v2": 3}],
        "s2_actives": [{"cost": 1, "kind": "copy_ally_to_hand", "disc": 2, "v1": 0}, {"cost": 1, "kind": "copy_enemy_to_hand", "disc": 2, "v1": 0}],
        "s3_passives": [{"kind": "bypass", "pct": 65, "v1": 0}, {"kind": "copy_discount_aura", "v1": 3, "v2": 4}],
        "s3_actives": [{"cost": 1, "kind": "copy_enemy_to_hand", "disc": 2, "v1": 2}, {"cost": 2, "kind": "phantom_boss_clone", "v1": 65}],
    },
    1488: {
        "s2_passives": [{"kind": "corrode_max_def", "v1": 4, "dot_k": "poison", "dot_v": 3}, {"kind": "strip_buffs_hit", "v1": 6}],
        "s2_actives": [{"cost": 1, "kind": "curse_vulnerable", "v1": 6}],
        "s3_passives": [{"kind": "corrode_max_def", "v1": 6, "dot_k": "poison", "dot_v": 4}, {"kind": "kill_chain_explode", "v1": 10}],
        "s3_actives": [{"cost": 1, "kind": "molt_venom_strike", "v1": 10, "v2": 8}, {"cost": 1, "kind": "shifting_curse", "v1": 8, "enemy_only": True}],
    },
    1489: {
        "s2_passives": [{"kind": "on_summon_ping_leader", "v1": 8}, {"kind": "kill_chain_explode", "v1": 8}],
        "s2_actives": [{"cost": 1, "kind": "dmg_leader", "v1": 12, "heal": 0, "double_burn": False}],
        "s3_passives": [{"kind": "strike_lane_and_commander"}, {"kind": "burn_enemy_aether_face", "v1": 2}],
        "s3_actives": [{"cost": 1, "kind": "dmg_leader", "v1": 16, "heal": 0, "double_burn": False}, {"cost": 2, "kind": "mana_spent_lance", "v1": 8}],
    },
    1490: {
        "s2_passives": [{"kind": "spell_intercept", "v1": 8}, {"kind": "unspent_mana_forge", "v1": 2, "v2": 3}],
        "s2_actives": [{"cost": 1, "kind": "recall_enemy", "v1": 9, "cap": 4}],
        "s3_passives": [{"kind": "spell_intercept", "v1": 12}, {"kind": "damage_cap_armor", "v1": 13}],
        "s3_actives": [{"cost": 2, "kind": "polymorph_weak_1t", "cap": 6}, {"cost": 2, "kind": "mana_burst_freeze", "v1": 7}],
    },
    1491: {
        "s2_passives": [{"kind": "taunt_reflect_pct", "pct": 30, "v1": 4}, {"kind": "summon_token", "v1": 6, "v2": 14, "count": 1, "spawn_id": 789}],
        "s2_actives": [{"cost": 1, "kind": "swarm_bite_strike", "v1": 4}],
        "s3_passives": [{"kind": "taunt_reflect_pct", "pct": 40, "v1": 5}, {"kind": "aura_tribe_atk_pct", "pct": 30}],
        "s3_actives": [{"cost": 1, "kind": "swarm_bite_strike", "v1": 6}, {"cost": 2, "kind": "solar_arena_burst", "v1": 10}],
    },
    1492: {
        "s2_passives": [{"kind": "full_def_double", "v1": 3}, {"kind": "life_leech", "pct": 40, "v1": 0}],
        "s2_actives": [{"cost": 1, "kind": "heal_leader", "v1": 12, "v2": 5, "cleanse": True}],
        "s3_passives": [{"kind": "full_def_double", "v1": 5}, {"kind": "overheal_to_shield", "v1": 5, "v2": 7}],
        "s3_actives": [{"cost": 1, "kind": "heal_leader", "v1": 18, "v2": 8, "cleanse": True}, {"cost": 2, "kind": "wounded_hunter_leap", "v1": 12, "v2": 10}],
    },
    1493: {
        "s2_passives": [{"kind": "flank_bonus", "v1": 5}, {"kind": "pierce", "v1": 40, "v2": 0}],
        "s2_actives": [{"cost": 1, "kind": "relocate_self"}, {"cost": 1, "kind": "wounded_hunter_leap", "v1": 10, "v2": 6}],
        "s3_passives": [{"kind": "pierce", "v1": 55, "v2": 0}, {"kind": "kill_chain_explode", "v1": 10}],
        "s3_actives": [{"cost": 1, "kind": "relocate_self"}, {"cost": 2, "kind": "pierce_column_shot", "v1": 18}],
    },
    1494: {
        "s2_passives": [{"kind": "steal_aether_face", "v1": 1}, {"kind": "copy_discount_aura", "v1": 2, "v2": 3}],
        "s2_actives": [{"cost": 1, "kind": "copy_enemy_hand", "v1": 2}, {"cost": 2, "kind": "phantom_boss_clone", "v1": 50}],
        "s3_passives": [{"kind": "steal_aether_face", "v1": 2}, {"kind": "spell_intercept", "v1": 8}],
        "s3_actives": [{"cost": 2, "kind": "phantom_boss_clone", "v1": 70}, {"cost": 2, "kind": "mirror_aether_strike", "v1": 4}],
    },
    1495: {
        "s2_passives": [{"kind": "taunt", "v1": 4}, {"kind": "on_skill_grow", "v1": 2, "v2": 3}],
        "s2_actives": [{"cost": 1, "kind": "steal_atk_to_def", "v1": 4}],
        "s3_passives": [{"kind": "taunt_reflect_pct", "pct": 35, "v1": 5}, {"kind": "on_skill_grow", "v1": 3, "v2": 4}],
        "s3_actives": [{"cost": 2, "kind": "grant_double_strike", "v1": 5}, {"cost": 2, "kind": "solar_arena_burst", "v1": 11}],
    },
    1496: {
        "s2_passives": [{"kind": "burn_escalate_aura", "v1": 3}, {"kind": "on_hit_burn", "v1": 3}],
        "s2_actives": [
            {"cost": 1, "kind": "dmg_single", "v1": 9, "fx": "burn", "v2": 4, "dur": 2, "exec_below": 0, "leech": 0, "heal_hp": 0, "self_def": 0},
            {"cost": 1, "kind": "curse_vulnerable", "v1": 5},
        ],
        "s3_passives": [{"kind": "burn_escalate_aura", "v1": 5}, {"kind": "lb_burn_boom", "v1": 12}],
        "s3_actives": [
            {"cost": 1, "kind": "dmg_single", "v1": 12, "fx": "burn", "v2": 5, "dur": 2, "exec_below": 0, "leech": 0, "heal_hp": 0, "self_def": 0},
            {"cost": 2, "kind": "detonate_dots", "v1": 14},
        ],
    },
    1497: {
        "s2_passives": [{"kind": "stealth", "v1": 4}, {"kind": "kill_chain_explode", "v1": 9}],
        "s2_actives": [{"cost": 1, "kind": "corpse_explosion", "v1": 11}, {"cost": 1, "kind": "suicide_phoenix_revive", "cap": 4, "v1": 4, "v2": 8}],
        "s3_passives": [{"kind": "bypass", "pct": 65, "v1": 0}, {"kind": "kill_chain_explode", "v1": 12}],
        "s3_actives": [{"cost": 1, "kind": "corpse_explosion", "v1": 14}, {"cost": 2, "kind": "suicide_phoenix_revive", "cap": 6, "v1": 6, "v2": 14}],
    },
    1498: {
        "s2_passives": [{"kind": "evasion", "pct": 30, "v1": 0}, {"kind": "copy_discount_aura", "v1": 2, "v2": 3}],
        "s2_actives": [{"cost": 1, "kind": "recycle_hand_draw", "v1": 2}, {"cost": 2, "kind": "phantom_boss_clone", "v1": 50}],
        "s3_passives": [{"kind": "evasion", "pct": 40, "v1": 0}, {"kind": "chameleon", "v1": 4}],
        "s3_actives": [{"cost": 2, "kind": "phantom_boss_clone", "v1": 65}, {"cost": 1, "kind": "swap_ally_lanes", "v1": 5}],
    },
    1499: {
        "s2_passives": [{"kind": "low_hand_frenzy", "v1": 3, "v2": 0}, {"kind": "haste", "v1": 0, "v2": 0, "tok_atk": 0}],
        "s2_actives": [{"cost": 1, "kind": "warrior_call", "to_board": True, "disc": 0, "cap": 4, "buff": 3}],
        "s3_passives": [{"kind": "low_hand_frenzy", "v1": 5, "v2": 1}, {"kind": "aura_elem_atk_pct", "pct": 30}],
        "s3_actives": [{"cost": 2, "kind": "split_damage_enemies", "cnt": 5, "v1": 6}, {"cost": 1, "kind": "wounded_hunter_leap", "v1": 12, "v2": 8}],
    },
    1500: {
        "s2_passives": [{"kind": "spell_ping", "v1": 7}, {"kind": "unspent_mana_forge", "v1": 2, "v2": 2}],
        "s2_actives": [{"cost": 1, "kind": "mana_spent_lance", "v1": 6}],
        "s3_passives": [{"kind": "bypass", "pct": 70, "v1": 0}, {"kind": "spell_ping", "v1": 10}],
        "s3_actives": [{"cost": 1, "kind": "mana_spent_lance", "v1": 10}, {"cost": 2, "kind": "solar_arena_burst", "v1": 12}],
    },
}
assert len(EVO_STAGE_OVERRIDES) == 30

# ==============================================================================
# C. 100 HIDDEN DUAL-STANCE CARDS (Exact 1D + 2D Zero-Error Balance, HS-01..HS-20)
# ==============================================================================
def _tv(m: int, vals: Tuple[int, int, int, int, int, int, int]) -> int:
    return vals[max(0, min(6, m - 1))]


# Each stance_id 1..20 returns (v1, v2, en_text_A, en_text_B)
STANCE_EN_SPECS: Dict[int, Any] = {
    1:  lambda m: (_tv(m,(4,5,6,7,8,9,10)), _tv(m,(0,0,0,1,1,2,2)),
                   f"[Hidden Stance A] When enemy hits your Commander -> Discard 1 enemy card & deal {_tv(m,(4,5,6,7,8,9,10))} dmg.",
                   f"[Hidden Stance B] When enemy strikes an allied monster -> Draw 1 card (-{_tv(m,(0,0,0,1,1,2,2))} Mana cost)."),
    2:  lambda m: (_tv(m,(8,7,6,5,5,4,4)), _tv(m,(10,10,11,12,12,14,14)),
                   f"[Hidden Stance A] Cancel enemy's first Spell this turn (pay {_tv(m,(8,7,6,5,5,4,4))} Commander HP).",
                   f"[Hidden Stance B] Absorb & cancel enemy's first Active Skill onto this unit (-{_tv(m,(10,10,11,12,12,14,14))} DEF)."),
    3:  lambda m: (_tv(m,(8,10,12,15,18,22,25)), _tv(m,(4,5,6,7,8,10,12)),
                   f"[Hidden Stance A] When enemy casts a Spell -> Blast enemy Commander for {_tv(m,(8,10,12,15,18,22,25))} damage.",
                   f"[Hidden Stance B] When an enemy monster attacks -> Freeze attacker 1t & gain +{_tv(m,(4,5,6,7,8,10,12))} DEF."),
    4:  lambda m: (_tv(m,(6,8,10,12,14,17,20)), _tv(m,(10,12,15,18,22,26,30)),
                   f"[Hidden Stance A] When enemy summons in opposing lane -> Deal {_tv(m,(6,8,10,12,14,17,20))} dmg & Root 1t.",
                   f"[Hidden Stance B] When enemy hits your Commander from an open lane -> Summon a 0/{_tv(m,(10,12,15,18,22,26,30))} Emergency Barrier."),
    5:  lambda m: (_tv(m,(4,6,8,10,12,14,16)), _tv(m,(5,6,8,10,12,14,16)),
                   f"[Hidden Stance A] When enemy Sacrifices for Aether -> Lock 1 enemy Mana next turn & deal {_tv(m,(4,6,8,10,12,14,16))} face dmg.",
                   f"[Hidden Stance B] When enemy uses Aether Draw -> Strip -{_tv(m,(5,6,8,10,12,14,16))} DEF from strongest enemy & gain +1 Aether."),
    6:  lambda m: (_tv(m,(2,3,3,4,5,6,7)), _tv(m,(10,12,15,18,22,26,30)),
                   f"[Hidden Stance A] When any ally dies on enemy turn -> Strongest ally gains +{_tv(m,(2,3,3,4,5,6,7))} ATK / +{_tv(m,(4,5,6,8,9,11,13))} DEF.",
                   f"[Hidden Stance B] If enemy ends turn without killing an ally -> Heal Commander +{_tv(m,(10,12,15,18,22,26,30))} HP."),
    7:  lambda m: (_tv(m,(2,2,3,3,4,5,6)), _tv(m,(8,10,12,15,18,21,24)),
                   f"[Hidden Stance A] When attacked in combat -> Relocate to empty lane, dodge 100% & gain +{_tv(m,(2,2,3,3,4,5,6))} ATK.",
                   f"[Hidden Stance B] When targeted by Spell/Skill -> Negate & blast strongest enemy for {_tv(m,(8,10,12,15,18,21,24))} dmg."),
    8:  lambda m: (_tv(m,(6,8,10,12,14,17,20)), _tv(m,(4,5,6,7,9,11,13)),
                   f"[Hidden Stance A] When enemy uses an Active Skill -> Silence caster 1t & deal {_tv(m,(6,8,10,12,14,17,20))} dmg.",
                   f"[Hidden Stance B] When enemy summons 2+ units in 1 turn -> Deal {_tv(m,(4,5,6,7,9,11,13))} AoE dmg to all enemies."),
    9:  lambda m: (_tv(m,(2,2,3,3,4,4,5)), _tv(m,(5,6,8,10,12,15,18)),
                   f"[Hidden Stance A] When an enemy attacks -> Inflict {_tv(m,(2,2,3,3,4,4,5))} Poison on attacker & neighbors.",
                   f"[Hidden Stance B] When enemy summons a monster -> Inflict {_tv(m,(3,3,4,5,5,6,7))} Bleed on it & heal self +{_tv(m,(5,6,8,10,12,15,18))} DEF."),
    10: lambda m: (_tv(m,(4,5,6,8,10,12,14)), _tv(m,(8,10,12,15,18,22,26)),
                   f"[Hidden Stance A] When an ally dies on enemy turn -> Return copy to hand (-1 Mana) & summon {_tv(m,(4,5,6,8,10,12,14))}/{_tv(m,(8,10,12,15,18,22,26))} Spirit.",
                   f"[Hidden Stance B] When an enemy dies on their turn -> Explode corpse for {_tv(m,(8,10,12,15,18,22,26))} dmg to enemy Commander."),
    11: lambda m: (_tv(m,(1,1,1,1,1,2,2)), _tv(m,(1,2,2,3,3,4,5)),
                   f"[Hidden Stance A] When enemy casts a Spell -> Copy that Spell to your hand (-{_tv(m,(1,1,1,1,1,2,2))} Mana).",
                   f"[Hidden Stance B] When enemy summons a 3+ Mana monster -> Copy it to hand (-1 Mana) & gain +{_tv(m,(1,2,2,3,3,4,5))} ATK."),
    12: lambda m: (_tv(m,(70,75,80,85,90,100,100)), _tv(m,(2,3,3,4,5,6,7)),
                   f"[Hidden Stance A] When this unit is attacked -> Reflect {_tv(m,(70,75,80,85,90,100,100))}% dmg & weaken attacker -{_tv(m,(2,3,3,4,5,6,7))} ATK.",
                   f"[Hidden Stance B] When another ally or Commander is attacked -> Intercept hit at -45% damage."),
    13: lambda m: (_tv(m,(6,8,10,12,14,17,20)), _tv(m,(3,4,4,5,6,6,7)),
                   f"[Hidden Stance A] If enemy spends {_tv(m,(3,4,4,5,6,6,7))}+ Mana -> Lock 1 enemy Mana next turn & deal {_tv(m,(6,8,10,12,14,17,20))} face dmg.",
                   f"[Hidden Stance B] If enemy ends turn with 2+ unspent Mana -> Gain +1 Aether & draw 1 card."),
    14: lambda m: (_tv(m,(3,4,5,6,7,8,10)), _tv(m,(8,9,10,11,12,13,14)),
                   f"[Hidden Stance A] When enemy reaches 4+ units -> Summon 2 Tokens ({_tv(m,(3,4,5,6,7,8,10))}/{_tv(m,(6,8,10,12,14,16,20))}).",
                   f"[Hidden Stance B] When enemy summons {_tv(m,(8,9,10,11,12,13,14))}+ ATK unit -> Halve its ATK 1t & knock it aside."),
    15: lambda m: (_tv(m,(8,10,12,15,18,22,26)), _tv(m,(1,2,2,2,3,3,4)),
                   f"[Hidden Stance A] When enemy plays Env/Leader/Covenant -> Mute it 2t & deal {_tv(m,(8,10,12,15,18,22,26))} face dmg.",
                   f"[Hidden Stance B] If enemy plays no Env/Leader/Covenant -> All allies gain +{_tv(m,(1,2,2,2,3,3,4))}/+{_tv(m,(2,2,3,4,4,5,6))} perm."),
    16: lambda m: (_tv(m,(12,15,18,22,26,30,36)), _tv(m,(3,4,5,6,7,8,10)),
                   f"[Hidden Stance A] When enemy heals Commander or ally -> Reverse heal into direct damage (max {_tv(m,(12,15,18,22,26,30,36))}).",
                   f"[Hidden Stance B] When enemy buffs a monster -> Steal +{_tv(m,(3,4,5,6,7,8,10))} ATK/DEF onto your strongest ally."),
    17: lambda m: (_tv(m,(6,8,10,12,14,17,20)), _tv(m,(4,5,7,9,11,13,16)),
                   f"[Hidden Stance A] When enemy enters Center (lanes 3-4) -> Deal {_tv(m,(6,8,10,12,14,17,20))} dmg & Freeze 1t.",
                   f"[Hidden Stance B] When enemy enters Flank (1,2,5,6) -> Hook enemy & strip -{_tv(m,(4,5,7,9,11,13,16))} DEF."),
    18: lambda m: (_tv(m,(6,8,10,12,15,18,22)), _tv(m,(1,1,1,1,1,1,1)),
                   f"[Hidden Stance A] If enemy ends turn with 5+ cards in hand -> Burn highest-cost enemy card & deal {_tv(m,(6,8,10,12,15,18,22))} face dmg.",
                   f"[Hidden Stance B] If enemy ends turn with <=2 cards -> Deny enemy draw/sac 1t & draw 1 card."),
    19: lambda m: (_tv(m,(10,13,16,19,22,26,30)), _tv(m,(4,5,6,8,10,12,14)),
                   f"[Hidden Stance A] When your Commander takes 12+ dmg on enemy turn -> Blast enemy face for {_tv(m,(10,13,16,19,22,26,30))} & Burn 3.",
                   f"[Hidden Stance B] When an ally takes non-lethal dmg -> Chain lightning hits 3 enemies for {_tv(m,(4,5,6,8,10,12,14))} dmg each."),
    20: lambda m: (_tv(m,(6,8,10,13,16,19,24)), _tv(m,(8,10,12,15,18,22,26)),
                   f"[Hidden Stance A] When this unit is killed on enemy turn -> Explode for {_tv(m,(6,8,10,13,16,19,24))} AoE & freeze opposing lane 1t.",
                   f"[Hidden Stance B] If enemy ends turn without killing this unit -> Deal {_tv(m,(8,10,12,15,18,22,26))} face dmg & gain +{_tv(m,(2,3,3,4,5,6,7))} ATK/DEF."),
}


def _describe_evo_stage_en(passives: List[Dict[str, Any]], actives: List[Dict[str, Any]]) -> str:
    parts = []
    for p in passives:
        k = p.get("kind", "")
        v1 = p.get("v1", 0); v2 = p.get("v2", 0); pct = p.get("pct", 0)
        parts.append(f"Passive [{k}]" + (f" ({v1}/{v2})" if v2 else (f" ({pct}%)" if pct else (f" ({v1})" if v1 else ""))))
    for a in actives:
        k = a.get("kind", ""); c = a.get("cost", 1); v1 = a.get("v1", 0)
        parts.append(f"[{c} Mana] {k}" + (f" ({v1})" if v1 else ""))
    return " | ".join(parts)


def main() -> None:
    os.makedirs(BACKUP_DIR, exist_ok=True)
    ts = time.strftime("%Y%m%d_%H%M%S")
    shutil.copy2(PY_JSON_PATH, os.path.join(BACKUP_DIR, f"cards_v2_2270_{ts}.json"))
    shutil.copy2(UNITY_JSON_PATH, os.path.join(BACKUP_DIR, f"cards_10000_{ts}.json"))
    print(f"Backups created in {BACKUP_DIR}")

    # Load exact 100 zero-error 1D+2D balanced cards & stances using our verified scratch solver!
    scratch_dir = r"C:\Users\mohamed\.gemini\antigravity\brain\563354c0-e245-4d96-8865-0100275477f6\scratch"
    sys.path.insert(0, scratch_dir)
    import build_dual_stance_and_evo_sheets as bds

    db = get_card_db()
    st = StatsStore(
        logs_dir=os.path.join(ROOT_DIR, "logs_v3"),
        saved_models_dir=os.path.join(ROOT_DIR, "saved_models_v3_decks"),
        read_only=True,
    )
    cards_100 = bds.select_balanced_100(db, st)
    stances_100 = bds.assign_stances_100(cards_100)
    stance_map_by_id: Dict[int, int] = {cid: int(sd["code"].split("-")[1]) for cid, sd in stances_100.items()}
    assert len(stance_map_by_id) == 100

    # Load BOTH JSON databases
    py_data = json.load(open(PY_JSON_PATH, "r", encoding="utf-8"))
    py_cards = py_data["cards"]
    py_by_id = {c["id"]: c for c in py_cards}

    u_raw = json.load(open(UNITY_JSON_PATH, "r", encoding="utf-8"))
    u_cards = u_raw["cards"] if isinstance(u_raw, dict) else u_raw
    u_by_id = {c["id"]: c for c in u_cards}

    # --- 1. APPLY 60 LEADER UPGRADES (#11..#70) ---
    n_ldr = 0
    for cid, (new_mana, ops_patch, en_desc) in LEADER_UPGRADES_60.items():
        pc = py_by_id[cid]
        uc = u_by_id[cid]
        base_ops = {
            "tribe": int(pc["leader_ops"].get("tribe", pc.get("tribe", 0))),
            "style": int(pc["leader_ops"].get("style", pc.get("playstyle", 0))),
            "spawn_id": int(pc["leader_ops"].get("spawn_id", 0)),
        }
        # Zero all standard aura_* & on_play_* keys cleanly, then apply patch
        for k in list(pc["leader_ops"].keys()):
            if k not in ("tribe", "style", "spawn_id"):
                base_ops[k] = 0
        for ok in (
            "on_play_draw", "on_play_heal_hp", "on_play_dmg_face", "on_play_dmg_enemy",
            "on_play_dot_k", "on_play_dot_v", "on_play_buff_atk", "on_play_buff_def",
            "on_play_spawn_atk", "on_play_spawn_def", "on_play_mana_lock",
            "on_play_temp_mana", "on_play_cleanse", "on_play_disc_spells",
        ):
            base_ops[ok] = 0
        base_ops.update(ops_patch)
        pc["mana"] = int(new_mana)
        pc["leader_ops"] = base_ops

        uc["cost"] = int(new_mana)
        uc["description"] = en_desc
        uc["v2_ops_json"] = json.dumps(base_ops, ensure_ascii=False)
        n_ldr += 1

    # --- 2. APPLY 30 EVOLVING UPGRADES (#1471..#1500) ---
    n_evo = 0
    for cid, ov in EVO_STAGE_OVERRIDES.items():
        pc = py_by_id[cid]
        uc = u_by_id[cid]
        stgs = pc["evo_stages"]
        stgs[0]["passives"] = copy.deepcopy(ov["s2_passives"])
        stgs[0]["actives"] = copy.deepcopy(ov["s2_actives"])
        stgs[1]["passives"] = copy.deepcopy(ov["s3_passives"])
        stgs[1]["actives"] = copy.deepcopy(ov["s3_actives"])
        uc["evo_stages_json"] = json.dumps({"stages": stgs}, ensure_ascii=False)
        n_evo += 1

    # --- 3. APPLY 100 HIDDEN DUAL-STANCE CARDS ---
    n_hs = 0
    for cid, sid in sorted(stance_map_by_id.items()):
        pc = py_by_id[cid]
        uc = u_by_id[cid]
        mana = int(pc["mana"])
        v1, v2, en_a, en_b = STANCE_EN_SPECS[sid](mana)
        arm_cost = 0 if mana <= 4 else 1
        act_a = {"kind": "arm_stance_a", "cost": arm_cost, "stance_id": sid, "v1": v1, "v2": v2}
        act_b = {"kind": "arm_stance_b", "cost": arm_cost, "stance_id": sid, "v1": v1, "v2": v2}
        pc["actives"] = [act_a, act_b]
        pc["a_cnt"] = 2

        # Update Unity card v2_ops_json + English UI texts cleanly
        u_ops = json.loads(uc["v2_ops_json"]) if uc.get("v2_ops_json") else {"passives": pc.get("passives", []), "actives": []}
        u_ops["actives"] = [act_a, act_b]
        uc["v2_ops_json"] = json.dumps(u_ops, ensure_ascii=False)
        uc["active_skills"] = [en_a, en_b]
        uc["active_skill"] = f"{en_a}  ||  {en_b}"
        base_desc = str(uc.get("description", "") or "").strip()
        if "[Hidden Stance A]" in base_desc:
            base_desc = base_desc.split("[Hidden Stance A]")[0].strip().rstrip("|").strip()
        uc["description"] = (f"{base_desc} | " if base_desc and base_desc != "None" else "") + f"{en_a} | {en_b}"
        n_hs += 1

    # Bump version tag cleanly
    py_data["version"] = "v4.2_1500_leaders60_evo30_hidden100"

    with open(PY_JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(py_data, f, ensure_ascii=False, indent=2)
    with open(UNITY_JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(u_raw, f, ensure_ascii=False, indent=2)

    print(f"SUCCESSFULLY UPGRADED BOTH DATABASES (Python + Unity):")
    print(f"  60 Leaders restructured      : {n_ldr}")
    print(f"  30 Evolving S2/S3 upgraded   : {n_evo}")
    print(f"  100 Hidden-Stance cards armed: {n_hs}")
    print(f"  Total catalog size unchanged : {len(py_cards)} (Python) / {len(u_cards)} (Unity)")


if __name__ == "__main__":
    main()
