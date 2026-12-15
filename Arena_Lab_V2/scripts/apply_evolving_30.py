# -*- coding: utf-8 -*-
"""
Single-Source-of-Truth Builder for the 30 Evolving Monsters (#1471 - #1500).
Updates in 100% parity (after creating timestamped backups):
  1. Arena_Lab_V2/data/cards_v2_2270.json          (1,470 -> 1,500 cards)
  2. UnityGame/Assets/Resources/cards_10000.json   (1,470 -> 1,500 cards)
  3. التصنيف الشامل.xlsx                           (main sheet + inventory + formula ranges + Evolving sheet + Rules)
  4. Desktop/الوحوش_المتطورة_30.xlsx                (synced #1487 board-copy edit)

Does NOT touch PC #2 (Y:\). Idempotent — safe to re-run cleanly.
"""

from __future__ import annotations

import json
import os
import shutil
import time
from typing import Any, Dict, List, Tuple

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

ROOT = r"D:\deck game"
PY_JSON_PATH = os.path.join(ROOT, "Arena_Lab_V2", "data", "cards_v2_2270.json")
UNITY_JSON_PATH = os.path.join(ROOT, "UnityGame", "Assets", "Resources", "cards_10000.json")
MASTER_XLSX_PATH = os.path.join(ROOT, "Docs", "التصنيف الشامل.xlsx")
DESKTOP_XLSX_PATH = r"C:\Users\mohamed\Desktop\الوحوش_المتطورة_30.xlsx"
BACKUP_ROOT = os.path.join(ROOT, "Arena_Lab_V2", "_backups")

ELEMENTS = ("Fire", "Water", "Nature", "Electric", "Ice", "Earth", "Dark", "Light", "Air", "Desert")
TRIBES = ("Celestials", "Demons", "Undead", "Mages", "Warriors", "Abyssals", "Giants", "Hybrids", "Beasts", "Insects")
PLAYSTYLES = ("Alpha", "Sparta", "Pyro", "Viper", "Bastion", "Mirage", "Hive", "Reaper", "Tactician", "Arcane")
ROLES = ("Attacker", "Assassin", "Defender", "Barrier", "Support", "Disruptor")

ELEM_AR = {
    "Fire": "النار (Fire)", "Water": "الماء (Water)", "Nature": "الطبيعة (Nature)",
    "Electric": "الكهرباء (Electric)", "Ice": "الجليد (Ice)", "Earth": "الأرض (Earth)",
    "Dark": "الظلام (Dark)", "Light": "الضوء (Light)", "Air": "الهواء (Air)", "Desert": "الصحراء (Desert)",
}
TRIBE_AR = {
    "Celestials": "السماويين والملائكة (Celestials)", "Demons": "الشياطين (Demons)",
    "Undead": "الموتى الأحياء (Undead)", "Mages": "السحرة والحكماء (Mages)",
    "Warriors": "المحاربين والفرسان (Warriors)", "Abyssals": "كائنات الهاوية (Abyssals)",
    "Giants": "العمالقة (Giants)", "Hybrids": "الهجائن (Hybrids)",
    "Beasts": "الوحوش والكواسر (Beasts)", "Insects": "الحشرات والخلايا (Insects)",
}
STYLE_AR = {
    "Alpha": "1. الهيلر والشفاء (Alpha)", "Sparta": "2. حصار الموارد (Sparta)",
    "Pyro": "3. الحرق المباشر (Pyro)", "Viper": "4. النزيف والسم (Viper)",
    "Bastion": "5. الحصن الصلب (Bastion)", "Mirage": "6. النسخ والسرقة (Mirage)",
    "Hive": "7. القطيع والتكاثر (Hive)", "Reaper": "8. المقبرة والبعث (Reaper)",
    "Tactician": "9. مهارات الوحوش (Tactician)", "Arcane": "10. مطر التعاويذ (Arcane)",
}
ROLE_AR = {
    "Attacker": "مهاجم (Attacker)", "Assassin": "قنّاص / مُغتال (Assassin)",
    "Defender": "مدافع (Defender)", "Support": "دعم (Support)", "Disruptor": "مُعطّل (Disruptor)",
}
TIER_TITLES = {
    2: "Tier 2 - Advanced",
    3: "Tier 3 - Elite",
    4: "Tier 4 - Heroic",
}

TRIBE_ART_META = {
    "Hybrids": ("إلف وأمراء الغابة والسماء (Hybrid Nobles & Wardens)", "بشريون نبلاء بأقنعة أو أميرات بالغات", "بشريون رشيقون (إلف، سحرة، نبلاء)"),
    "Insects": ("حشرات وخلايا قتالية (Armored Insects & Swarms)", "حشرات مدرّعة داكنة الفانتازيا", "متعددو الأرجل ومجنّحات حشرية"),
    "Celestials": ("ملائكة ومجنيات السماء (Winged Celestials & Valkyries)", "ملائكة ومجنيات سماوية (بأجنحة ريشية)", "مجنّحون (ملائكة، شياطين مجنحة، تنانين، دبابير)"),
    "Giants": ("عمالقة وتيتانات بدائية (Ancient Giants & Colossi)", "عمالقة ضخام من الحجر أو الجليد أو الحمم", "عمالقة وجبابرة ثقيلي البنية"),
    "Beasts": ("كواسر ووحوش برية فانتازية (Dark-Fantasy Beasts)", "كواسر متحوّرة بملامح فانتازيا مظلمة", "ذوات الأربع وكواسر مفترسة"),
    "Mages": ("سحرة وحكماء الأركان (Arcane Mages & Sages)", "سحرة بعباءات وأقنعة وعصي سحرية", "بشريون رشيقون (إلف، سحرة، نبلاء)"),
    "Abyssals": ("أقزام الحصون والحدادة (Runesmith Abyssals)", "أقزام مدرّعون بخوذات ومطارق رونية", "مقاتلون قصار عريضو البنية (أقزام)"),
    "Warriors": ("محاربون وفرسان مدرّعون (Armored Knights & Warriors)", "فرسان بخوذات مغلقة وأسلحة قتالية", "فرسان ومحاربون مدرّعون"),
    "Demons": ("شياطين وكيانات الهاوية (Abyssal Demons)", "شياطين بقرون وجلد بركاني/ظلامي", "مجنّحون ومسوخ هاوية"),
    "Undead": ("أطياف وأرواح مقبرة (Spectral Wraiths & Phantoms)", "أشباح وأرواح طافية بأردية ممزقة", "كيانات طافية وأطياف بلا أقدام"),
}

# Canonical 30 Evolution Condition IDs (index 1..30)
EVO_COND_LIST = [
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
]

# Full 30 Evolving Monster Specifications (100% verified 5-way Latin balanced!)
EVOLVING_30: List[Dict[str, Any]] = [
    # ==================== 1. EARTH (#1471 - #1473) ====================
    {
        "id": 1471, "element": "Earth", "tribe": "Hybrids", "playstyle": "Hive", "role": "Support", "mana": 2,
        "evo_cond": "ally_summons", "evo_targets": [3, 3],
        "evo_title_ar": "نداء الميدان (Field Summoner)",
        "evo_desc_en": "Evolve (S2: 3 | S3: +3): Summon allied monsters/tokens while alive.",
        "evo_desc_ar": "كل ما تستدعي 3 وحوش جديدة بملعبك (عادي أو Token) وهو حي يتطور لفل (3 ← S2 | +3 ← S3)",
        "s1": {
            "name": "Root-Grove Caller", "atk": 5, "def": 19,
            "passives": [{"kind": "pack_aura", "v1": 1, "v2": 2}],
            "actives": [],
            "p_txt": ["Pack Aura (Self): Gains +1 ATK and +2 DEF for each other allied monster on board."],
            "a_txt": [],
        },
        "s2": {
            "name": "Briar-Swarm Warden", "atk": 8, "def": 28,
            "passives": [
                {"kind": "pack_aura", "v1": 2, "v2": 3},
                {"kind": "summon_token", "v1": 7, "v2": 24, "count": 1, "spawn_id": 997},
            ],
            "actives": [],
            "p_txt": [
                "Pack Aura (Self): Gains +2 ATK and +3 DEF for each other allied monster on board.",
                "Briar Call (On Evolve/Summon): Summons an Earth Hybrids Defender (#997) into an empty slot.",
            ],
            "a_txt": [],
        },
        "s3": {
            "name": "Verdant Canopy Sovereign", "atk": 12, "def": 40,
            "passives": [{"kind": "pack_aura", "v1": 3, "v2": 4}],
            "actives": [
                {"cost": 2, "kind": "spawn_token", "v1": 7, "v2": 24, "count": 1, "haste": False, "spawn_id": 997},
                {"cost": 2, "kind": "tribe_rally_buff", "v1": 2, "v2": 3},
            ],
            "p_txt": ["Pack Aura (Self): Gains +3 ATK and +4 DEF for each other allied monster on board."],
            "a_txt": [
                "[2 Mana] Grove Summon (Board): Summon an Earth Hybrids Defender (#997).",
                "[2 Mana] Tribal Rally (Matching Tribe Allies): Permanently grant matching Tribe allies +2 ATK / +3 DEF.",
            ],
        },
    },
    {
        "id": 1472, "element": "Earth", "tribe": "Insects", "playstyle": "Viper", "role": "Attacker", "mana": 3,
        "evo_cond": "self_attacks_survive", "evo_targets": [2, 2],
        "evo_title_ar": "شراسة الاشتباك (Relentless Striker)",
        "evo_desc_en": "Evolve (S2: 2 | S3: +2): Attack and survive combat.",
        "evo_desc_ar": "كل ما يهاجم هذا الوحش مرتين (2 هجمات) ويعيش بعدهم يتطور لفل (2 ← S2 | +2 ← S3)",
        "s1": {
            "name": "Burrow-Sting Larva", "atk": 9, "def": 19,
            "passives": [{"kind": "on_hit_poison", "v1": 2}],
            "actives": [],
            "p_txt": ["Venom Bite (On Hit): Inflicts 2 Poison on struck enemies."],
            "a_txt": [],
        },
        "s2": {
            "name": "Acid-Jaw Beetle", "atk": 15, "def": 29,
            "passives": [{"kind": "on_hit_poison", "v1": 3}],
            "actives": [{"cost": 2, "kind": "poison_spread", "v1": 4, "fx": "poison"}],
            "p_txt": ["Venom Bite (On Hit): Inflicts 3 Poison on struck enemies."],
            "a_txt": ["[2 Mana] Acid Spray (Single Enemy): Inflicts 4 Poison and spreads Poison to adjacent enemies."],
        },
        "s3": {
            "name": "Tectonic Venom Ravager", "atk": 21, "def": 43,
            "passives": [
                {"kind": "on_hit_poison", "v1": 4},
                {"kind": "cleave", "pct": 40, "v1": 0},
            ],
            "actives": [{"cost": 2, "kind": "detonate_dots", "v1": 10}],
            "p_txt": [
                "Venom Bite (On Hit): Inflicts 4 Poison on struck enemies.",
                "Sweeping Cleave (Combat): Deals 40% splash damage to enemies adjacent to the target.",
            ],
            "a_txt": ["[2 Mana] Venom Detonation (All Enemies): Detonates active Burn/Poison/Bleed stacks for +10 bonus burst."],
        },
    },
    {
        "id": 1473, "element": "Earth", "tribe": "Celestials", "playstyle": "Bastion", "role": "Defender", "mana": 4,
        "evo_cond": "opp_lane_end_turn", "evo_targets": [1, 2],
        "evo_title_ar": "وقفة العملاق (Titan Stand)",
        "evo_desc_en": "Evolve (S2: 1 | S3: +2): End your turn alive facing an enemy in the opposite lane.",
        "evo_desc_ar": "كل ما تنتهي الجولة وفي الخانة المقابلة له مباشرة وحش عدو وهو لسه حي (1 ← S2 | +2 ← S3)",
        "s1": {
            "name": "Carved Pillar Seraph", "atk": 8, "def": 36,
            "passives": [
                {"kind": "taunt", "v1": 3},
                {"kind": "reflect", "v1": 3, "dot_k": "", "dot_v": 0},
            ],
            "actives": [],
            "p_txt": [
                "Taunt (Self): Forces opposing combat attacks to target this defender (+3 DEF bonus).",
                "Stone Reflect (Self): Reflects 3 damage back to attackers.",
            ],
            "a_txt": [],
        },
        "s2": {
            "name": "Granite Halo Aegis", "atk": 11, "def": 49,
            "passives": [{"kind": "taunt_reflect_pct", "pct": 30, "v1": 4}],
            "actives": [{"cost": 1, "kind": "fortress_heal_self", "v1": 8}],
            "p_txt": ["Bastion Taunt & Reflect (Self): Taunt + reflects 30% of incoming attack damage (+4 flat reflect)."],
            "a_txt": ["[1 Mana] Fortress Mend (Self): Restores +8 DEF to this defender."],
        },
        "s3": {
            "name": "Obsidian Bastion Archon", "atk": 15, "def": 65,
            "passives": [
                {"kind": "taunt_reflect_pct", "pct": 40, "v1": 5},
                {"kind": "status_immune", "v1": 5, "v2": 0},
            ],
            "actives": [{"cost": 2, "kind": "def_crush_strike", "pct": 50}],
            "p_txt": [
                "Bastion Taunt & Reflect (Self): Taunt + reflects 40% of incoming attack damage (+5 flat reflect).",
                "Unbreakable Ward (Self): Immune to Freeze, Silence, Burn, Poison, Bleed, and Root.",
            ],
            "a_txt": ["[2 Mana] Bulwark Slam (Single Enemy): Deals damage equal to 50% of this unit's current DEF."],
        },
    },

    # ==================== 2. ICE (#1474 - #1476) ====================
    {
        "id": 1474, "element": "Ice", "tribe": "Insects", "playstyle": "Reaper", "role": "Disruptor", "mana": 2,
        "evo_cond": "ally_deaths", "evo_targets": [2, 2],
        "evo_title_ar": "وليمة الحلفاء (Fallen Kin)",
        "evo_desc_en": "Evolve (S2: 2 | S3: +2): Allied monsters die while this unit is alive.",
        "evo_desc_ar": "كل ما يموت 2 حليف وهو حي يتطور لفل (2 ← S2 | +2 ← S3)",
        "s1": {
            "name": "Frost-Carrion Mite", "atk": 5, "def": 18,
            "passives": [{"kind": "on_death_grow", "v1": 1, "v2": 2, "dmg": 0}],
            "actives": [],
            "p_txt": ["Death Feast (Self): Whenever any monster dies, gains +1 ATK and +2 DEF."],
            "a_txt": [],
        },
        "s2": {
            "name": "Permafrost Locust", "atk": 8, "def": 29,
            "passives": [{"kind": "on_death_grow", "v1": 2, "v2": 2, "dmg": 3}],
            "actives": [{"cost": 2, "kind": "corpse_explosion", "v1": 7}],
            "p_txt": ["Death Feast (Self): Whenever any monster dies, gains +2 ATK/+2 DEF and pings Enemy Commander for 3."],
            "a_txt": ["[2 Mana] Corpse Detonation (Graveyard -> All Enemies): Consumes up to 2 graveyard cards to blast enemies for 7 each."],
        },
        "s3": {
            "name": "Rime-Tomb Swarm Hexer", "atk": 12, "def": 41,
            "passives": [
                {"kind": "on_death_grow", "v1": 2, "v2": 3, "dmg": 4},
                {"kind": "lb_freeze", "v1": 8, "dur": 1},
            ],
            "actives": [{"cost": 2, "kind": "freeze_lane_lock", "v1": 5}],
            "p_txt": [
                "Death Feast (Self): Whenever any monster dies, gains +2 ATK/+3 DEF and pings Enemy Commander for 4.",
                "Last Breath (Frost Burst): On death, deals 8 damage and Freezes enemies for 1 turn.",
            ],
            "a_txt": ["[2 Mana] Permafrost Lock (Single Enemy): Deals 5 damage, Freezes the target, and locks its lane."],
        },
    },
    {
        "id": 1475, "element": "Ice", "tribe": "Celestials", "playstyle": "Arcane", "role": "Support", "mana": 3,
        "evo_cond": "aether_well_actions", "evo_targets": [2, 2],
        "evo_title_ar": "خزان الأثير (Aether Reservoir)",
        "evo_desc_en": "Evolve (S2: 2 | S3: +2): Sacrifice a card for Aether or use Aether Well Draw.",
        "evo_desc_ar": "كل ما تضحي ببطاقة في بئر الأثير أو تسحب من بئر الأثير مرتين (2) وهو حي يتطور لفل (2 ← S2 | +2 ← S3)",
        "s1": {
            "name": "Frost-Chime Herald", "atk": 7, "def": 24,
            "passives": [{"kind": "spell_power_aura", "v1": 2}],
            "actives": [],
            "p_txt": ["Arcane Aura (Team): Increases all your Spells' damage/healing power by +2."],
            "a_txt": [],
        },
        "s2": {
            "name": "Boreal Star-Keeper", "atk": 10, "def": 35,
            "passives": [{"kind": "spell_power_aura", "v1": 3}],
            "actives": [{"cost": 1, "kind": "discount_hand_spells", "v1": 1, "v2": 5}],
            "p_txt": ["Arcane Aura (Team): Increases all your Spells' power by +3."],
            "a_txt": ["[1 Mana] Arcane Discount (Hand): Reduces the Mana cost of all Spells in your hand by 1."],
        },
        "s3": {
            "name": "Absolute Zero Seraph", "atk": 14, "def": 48,
            "passives": [
                {"kind": "spell_power_aura", "v1": 4},
                {"kind": "spell_ping", "v1": 5},
            ],
            "actives": [{"cost": 2, "kind": "echo_spell_ready", "v1": 6}],
            "p_txt": [
                "Arcane Aura (Team): Increases all your Spells' power by +4.",
                "Spell Echo Ping (Enemy Commander): Whenever you cast a Spell, deals 5 bonus damage to Enemy Commander.",
            ],
            "a_txt": ["[2 Mana] Spell Resonance (Self): Your next Spell cast this turn echoes twice (+6 power)."],
        },
    },
    {
        "id": 1476, "element": "Ice", "tribe": "Giants", "playstyle": "Sparta", "role": "Attacker", "mana": 4,
        "evo_cond": "unspent_mana_eot", "evo_targets": [1, 2],
        "evo_title_ar": "انضباط المانا (Mana Discipline)",
        "evo_desc_en": "Evolve (S2: 1 | S3: +2): End your turn with 2+ unspent Mana.",
        "evo_desc_ar": "كل ما تنهي دورك ومعاك 2 مانا أو أكتر غير مُنفقة (1 دور ← S2 | +2 أدوار ← S3)",
        "s1": {
            "name": "Glacier-Breaker Giant", "atk": 12, "def": 24,
            "passives": [{"kind": "hand_discard_summon", "v1": 1, "v2": 6}],
            "actives": [],
            "p_txt": ["Frost Tribute (On Summon): Forces opponent to discard 1 card (or take 6 face damage)."],
            "a_txt": [],
        },
        "s2": {
            "name": "Frost-Siege Juggernaut", "atk": 17, "def": 36,
            "passives": [
                {"kind": "cleave", "pct": 35, "v1": 0},
                {"kind": "mana_lock_summon", "v1": 1},
            ],
            "actives": [],
            "p_txt": [
                "Glacial Cleave (Combat): Deals 35% splash damage to adjacent enemies.",
                "Frost Lock (Aura): Locks 1 enemy Mana on trigger.",
            ],
            "a_txt": [],
        },
        "s3": {
            "name": "Winter Siege Colossus", "atk": 25, "def": 52,
            "passives": [{"kind": "all_attack", "v1": 0, "cleanse": False, "spell_imm": False}],
            "actives": [{"cost": 2, "kind": "tax_enemy_hand", "v1": 1, "v2": 6}],
            "p_txt": ["All-Attack Colossus (Combat): Strikes ALL opposing monsters simultaneously (ATK locked)."],
            "a_txt": ["[2 Mana] Winter Tithe (Enemy Hand): Taxes opponent's hand by +1 Mana and deals 6 Commander damage."],
        },
    },

    # ==================== 3. DESERT (#1477 - #1479) ====================
    {
        "id": 1477, "element": "Desert", "tribe": "Beasts", "playstyle": "Viper", "role": "Assassin", "mana": 2,
        "evo_cond": "attack_wounded_enemy", "evo_targets": [1, 2],
        "evo_title_ar": "رائحة الدم (Blood Scent)",
        "evo_desc_en": "Evolve (S2: 1 | S3: +2): Strike a wounded enemy monster (below max DEF).",
        "evo_desc_ar": "كل ما يهاجم هذا الوحش عدواً مجروحاً (دفاعه الحالي أقل من الأقصى) (1 ضربة ← S2 | +2 ضربات ← S3)",
        "s1": {
            "name": "Dune-Fang Jackal", "atk": 9, "def": 11,
            "passives": [{"kind": "on_hit_bleed", "v1": 2}],
            "actives": [],
            "p_txt": ["Serrated Fangs (On Hit): Inflicts 2 Bleed on struck enemies."],
            "a_txt": [],
        },
        "s2": {
            "name": "Sand-Razor Stalker", "atk": 15, "def": 17,
            "passives": [
                {"kind": "on_hit_bleed", "v1": 3},
                {"kind": "pierce", "v1": 35, "v2": 0},
            ],
            "actives": [{"cost": 2, "kind": "execute_wounded", "v1": 14, "v2": 9}],
            "p_txt": [
                "Serrated Fangs (On Hit): Inflicts 3 Bleed on struck enemies.",
                "Piercing Strike (Combat): 35% overkill damage pierces to Enemy Commander.",
            ],
            "a_txt": ["[2 Mana] Mercy Sever (Single Enemy): Deals 9 damage (14 if the target is wounded)."],
        },
        "s3": {
            "name": "Crimson Sirocco Predator", "atk": 21, "def": 23,
            "passives": [
                {"kind": "on_hit_bleed", "v1": 4},
                {"kind": "double_strike", "v1": 0, "v2": 0},
            ],
            "actives": [{"cost": 2, "kind": "execute_wounded", "v1": 18, "v2": 12}],
            "p_txt": [
                "Serrated Fangs (On Hit): Inflicts 4 Bleed on struck enemies.",
                "Double Strike (Combat): Attacks twice each turn.",
            ],
            "a_txt": ["[2 Mana] Apex Execution (Single Enemy): Deals 12 damage (18 if the target is wounded)."],
        },
    },
    {
        "id": 1478, "element": "Desert", "tribe": "Giants", "playstyle": "Bastion", "role": "Support", "mana": 3,
        "evo_cond": "turns_survived", "evo_targets": [2, 2],
        "evo_title_ar": "النمو الزمني (Ancient Growth)",
        "evo_desc_en": "Evolve (S2: 2 | S3: +2): Survive your own turns on the battlefield.",
        "evo_desc_ar": "كل جولتين صمود حياً في الملعب يترقى لفل (2 أدوار ← S2 | +2 أدوار ← S3)",
        "s1": {
            "name": "Sandstone Pillar-Bearer", "atk": 7, "def": 24,
            "passives": [{"kind": "rooted_immune_regen", "v1": 0, "v2": 3}],
            "actives": [],
            "p_txt": ["Steadfast Pillar (Self): Cannot be displaced and regenerates +3 DEF each turn."],
            "a_txt": [],
        },
        "s2": {
            "name": "Dune Monolith Guardian", "atk": 10, "def": 35,
            "passives": [{"kind": "rooted_immune_regen", "v1": 0, "v2": 5}],
            "actives": [{"cost": 2, "kind": "buff_center", "v1": 8, "v2": 10}],
            "p_txt": ["Steadfast Pillar (Self): Cannot be displaced and regenerates +5 DEF each turn."],
            "a_txt": ["[2 Mana] Vanguard Shield (Center Allies): Fortifies Center allies with +8 DEF and restores +10 Commander HP."],
        },
        "s3": {
            "name": "Ancient Canyon Atlas", "atk": 14, "def": 48,
            "passives": [{"kind": "rooted_immune_regen", "v1": 0, "v2": 7}],
            "actives": [
                {"cost": 2, "kind": "aoe_ally", "atk": 2, "deff": 8, "cleanse": True, "haste": False, "reflect": 4, "ev": 0, "leech": 0, "imm": False, "hp": 0},
                {"cost": 1, "kind": "guard_link_ally", "v1": 4},
            ],
            "p_txt": ["Steadfast Pillar (Self): Cannot be displaced and regenerates +7 DEF each turn."],
            "a_txt": [
                "[2 Mana] Canyon Aegis (All Allies): Grants all allies +2 ATK, +8 DEF, +4 Reflect, and Cleanse.",
                "[1 Mana] Guard Link (Single Ally): Intercepts incoming attacks on chosen ally (+4 DEF).",
            ],
        },
    },
    {
        "id": 1479, "element": "Desert", "tribe": "Mages", "playstyle": "Pyro", "role": "Attacker", "mana": 4,
        "evo_cond": "self_kills", "evo_targets": [2, 2],
        "evo_title_ar": "جلاد الميدان (Battlefield Executioner)",
        "evo_desc_en": "Evolve (S2: 2 | S3: +2): Kill enemy monsters with attacks or active skills.",
        "evo_desc_ar": "كل ما يقتل وحشين (بمهارة أو هجوم عادي) يترقى لفل (2 قتلات ← S2 | +2 قتلات ← S3)",
        "s1": {
            "name": "Sun-Scepter Acolyte", "atk": 12, "def": 24,
            "passives": [
                {"kind": "enrage", "v1": 4, "v2": 0},
                {"kind": "on_hit_burn", "v1": 2},
            ],
            "actives": [],
            "p_txt": [
                "Solar Enrage (Self): While below max DEF, gains +4 ATK.",
                "Scorch Staff (On Hit): Inflicts 2 Burn on struck enemies.",
            ],
            "a_txt": [],
        },
        "s2": {
            "name": "Solar-Flare Battlemage", "atk": 17, "def": 36,
            "passives": [
                {"kind": "enrage", "v1": 6, "v2": 0},
                {"kind": "on_hit_burn", "v1": 3},
            ],
            "actives": [{"cost": 2, "kind": "cleave_enemy", "v1": 10, "fx": "burn", "v2": 2, "heal_hp": 0, "self_def": 0}],
            "p_txt": [
                "Solar Enrage (Self): While below max DEF, gains +6 ATK.",
                "Scorch Staff (On Hit): Inflicts 3 Burn on struck enemies.",
            ],
            "a_txt": ["[2 Mana] Solar Sweep (Target Enemy + Adjacent): Deals 10 damage and applies 2 Burn."],
        },
        "s3": {
            "name": "Scorching Horizon Archmage", "atk": 25, "def": 52,
            "passives": [
                {"kind": "all_board_and_commander"},
                {"kind": "on_hit_burn", "v1": 4},
            ],
            "actives": [{"cost": 2, "kind": "cleave_enemy", "v1": 14, "fx": "burn", "v2": 3, "heal_hp": 0, "self_def": 0}],
            "p_txt": [
                "Total Sweep (Combat): Attacks strike EVERY enemy monster AND the Enemy Commander (ATK locked).",
                "Scorch Staff (On Hit): Inflicts 4 Burn on struck enemies.",
            ],
            "a_txt": ["[2 Mana] Supernova Sweep (Target Enemy + Adjacent): Deals 14 damage and applies 3 Burn."],
        },
    },

    # ==================== 4. LIGHT (#1480 - #1482) ====================
    {
        "id": 1480, "element": "Light", "tribe": "Mages", "playstyle": "Arcane", "role": "Disruptor", "mana": 2,
        "evo_cond": "any_spells_cast", "evo_targets": [3, 3],
        "evo_title_ar": "نسّاج التعاويذ (Spellweaver)",
        "evo_desc_en": "Evolve (S2: 3 | S3: +3): Any Spells are cast while this unit is alive.",
        "evo_desc_ar": "كل 3 تعاويذ سحرية تنضرب وهو حي يتطور لفل (3 ← S2 | +3 ← S3)",
        "s1": {
            "name": "Prism-Seal Initiate", "atk": 5, "def": 18,
            "passives": [{"kind": "on_spell_grow", "v1": 1, "v2": 2}],
            "actives": [],
            "p_txt": ["Spell Growth (Self): Whenever you cast a Spell, gains +1 ATK and +2 DEF."],
            "a_txt": [],
        },
        "s2": {
            "name": "Radiant Null-Magus", "atk": 8, "def": 29,
            "passives": [{"kind": "spell_intercept", "v1": 6}],
            "actives": [{"cost": 2, "kind": "strip_passives_1t", "dur": 2, "v1": 5}],
            "p_txt": ["Spell Intercept (Counter): Punishes opponent's first Spell each turn for 6 damage."],
            "a_txt": ["[2 Mana] Radiant Dispel (Single Enemy): Deals 5 damage and Silences target's passives for 2 turns."],
        },
        "s3": {
            "name": "Luminous Spell-Inquisitor", "atk": 12, "def": 41,
            "passives": [
                {"kind": "spell_intercept", "v1": 9},
                {"kind": "on_spell_grow", "v1": 2, "v2": 2},
            ],
            "actives": [{"cost": 2, "kind": "silence_all_enemies_1t", "v1": 5}],
            "p_txt": [
                "Spell Intercept (Counter): Punishes opponent's first Spell each turn for 9 damage.",
                "Spell Growth (Self): Whenever you cast a Spell, gains +2 ATK and +2 DEF.",
            ],
            "a_txt": ["[2 Mana] Grand Inquisitor's Seal (All Enemies): Deals 5 damage and Silences ALL enemy monsters for 1 turn."],
        },
    },
    {
        "id": 1481, "element": "Light", "tribe": "Hybrids", "playstyle": "Alpha", "role": "Defender", "mana": 3,
        "evo_cond": "lower_hp_eot", "evo_targets": [1, 2],
        "evo_title_ar": "فزعة الأميرة (Royal Last Stand)",
        "evo_desc_en": "Evolve (S2: 1 | S3: +2): End your turn while your Commander HP is lower than enemy HP.",
        "evo_desc_ar": "كل ما تنهي دورك وـ HP قائدك أقل من HP قائد الخصم (1 دور ← S2 | +2 أدوار ← S3)",
        "s1": {
            "name": "Dawn-Shield Maiden", "atk": 7, "def": 29,
            "passives": [
                {"kind": "taunt", "v1": 2},
                {"kind": "turn_heal_aura", "v1": 3, "v2": 4},
            ],
            "actives": [],
            "p_txt": [
                "Taunt (Self): Forces opposing combat attacks to target this defender.",
                "Dawn Aura (Team): Restores +3 DEF to allies and +4 Commander HP each turn.",
            ],
            "a_txt": [],
        },
        "s2": {
            "name": "Sunlit Sanctuary Princess", "atk": 10, "def": 41,
            "passives": [
                {"kind": "taunt", "v1": 3},
                {"kind": "cleanse_heal_aura", "v1": 4, "summon": False},
            ],
            "actives": [{"cost": 1, "kind": "buff_ally", "atk": 2, "deff": 6, "cleanse": True, "haste": False, "taunt": False, "stealth": False, "imm": False, "reflect": 0, "ev": 0, "leech": 0, "self_dmg": 0}],
            "p_txt": [
                "Taunt (Self): Forces opposing combat attacks to target this defender.",
                "Sanctuary Cleanse (Team): Cleanses debuffs and restores +4 DEF to allies each turn.",
            ],
            "a_txt": ["[1 Mana] Royal Blessing (Single Ally): Grants +2 ATK, +6 DEF, and Cleanse."],
        },
        "s3": {
            "name": "Radiant Aegis Empress", "atk": 13, "def": 56,
            "passives": [
                {"kind": "taunt", "v1": 4},
                {"kind": "ability_immune", "v1": 4},
            ],
            "actives": [
                {"cost": 1, "kind": "fortress_heal_self", "v1": 10},
                {"cost": 2, "kind": "aoe_ally", "atk": 2, "deff": 8, "cleanse": True, "haste": False, "reflect": 0, "ev": 0, "leech": 0, "imm": False, "hp": 12},
            ],
            "p_txt": [
                "Taunt (Self): Forces opposing combat attacks to target this defender.",
                "Ability Immunity (Self): Immune to enemy monster Active Abilities.",
            ],
            "a_txt": [
                "[1 Mana] Empress Renewal (Self): Restores +10 DEF to this defender.",
                "[2 Mana] Dawn Sanctuary (All Allies & Commander): Grants +2 ATK/+8 DEF, Cleanse, and +12 Commander HP.",
            ],
        },
    },
    {
        "id": 1482, "element": "Light", "tribe": "Abyssals", "playstyle": "Tactician", "role": "Support", "mana": 4,
        "evo_cond": "self_buff_skill_used", "evo_targets": [1, 2],
        "evo_title_ar": "حدّاد الرونات (Runesmith Forge)",
        "evo_desc_en": "Evolve (S2: 1 | S3: +2): Activate this unit's Rune Forge buff skill on allies.",
        "evo_desc_ar": "مهارة ذاتية (1 Mana) يقوّي بها حليفاً (+2/+4) — استخدامها 1 مرة ← S2 | +2 مرات ← S3",
        "s1": {
            "name": "Sun-Rune Apprentice", "atk": 8, "def": 29,
            "passives": [{"kind": "skill_conduit", "v1": 1, "v2": 3}],
            "actives": [{"cost": 1, "kind": "buff_ally", "atk": 2, "deff": 4, "cleanse": False, "haste": False, "taunt": False, "stealth": False, "imm": False, "reflect": 0, "ev": 0, "leech": 0, "self_dmg": 0}],
            "p_txt": ["Skill Conduit (Team): Reduces the Mana cost of adjacent allies' Active Skills by 1."],
            "a_txt": ["[1 Mana] Rune Forge (Single Ally): Grants +2 ATK and +4 DEF to an ally."],
        },
        "s2": {
            "name": "Gilded Anvil Runesmith", "atk": 11, "def": 39,
            "passives": [{"kind": "skill_conduit", "v1": 1, "v2": 5}],
            "actives": [
                {"cost": 1, "kind": "buff_ally", "atk": 3, "deff": 6, "cleanse": False, "haste": False, "taunt": False, "stealth": False, "imm": False, "reflect": 2, "ev": 0, "leech": 0, "self_dmg": 0},
                {"cost": 1, "kind": "double_skill_1t", "v1": 3},
            ],
            "p_txt": ["Skill Conduit (Team): Reduces the Mana cost of adjacent allies' Active Skills by 1."],
            "a_txt": [
                "[1 Mana] Master Forge (Single Ally): Grants +3 ATK, +6 DEF, and +2 Reflect.",
                "[1 Mana] Overclock Spark (Single Ally): Allows chosen ally to activate its skill twice this turn.",
            ],
        },
        "s3": {
            "name": "Radiant Forge Grandmaster", "atk": 16, "def": 54,
            "passives": [{"kind": "skill_conduit", "v1": 1, "v2": 7}],
            "actives": [
                {"cost": 1, "kind": "grant_ability_ward", "v1": 6},
                {"cost": 2, "kind": "elem_surge_buff", "v1": 3, "v2": 5},
            ],
            "p_txt": ["Skill Conduit (Team): Reduces the Mana cost of adjacent allies' Active Skills by 1."],
            "a_txt": [
                "[1 Mana] Aegis Rune Ward (Single Ally): Grants Ability Immunity for 2 turns and restores +6 DEF.",
                "[2 Mana] Light Surge (Matching Element Allies): Permanently grants Light allies +3 ATK and +5 DEF.",
            ],
        },
    },

    # ==================== 5. NATURE (#1483 - #1485) ====================
    {
        "id": 1483, "element": "Nature", "tribe": "Warriors", "playstyle": "Bastion", "role": "Attacker", "mana": 2,
        "evo_cond": "self_dmg_taken", "evo_targets": [2, 2],
        "evo_title_ar": "صلابة الدرع (Bulwark Endurance)",
        "evo_desc_en": "Evolve (S2: 2 | S3: +2): Take damage from any source and survive.",
        "evo_desc_ar": "كل ما يتلقى ضرر مرتين من أي حد (ويعيش) يتطور لفل (2 ← S2 | +2 ← S3)",
        "s1": {
            "name": "Ironbark Footman", "atk": 7, "def": 15,
            "passives": [
                {"kind": "enrage", "v1": 3, "v2": 0},
                {"kind": "reflect", "v1": 2, "dot_k": "", "dot_v": 0},
            ],
            "actives": [],
            "p_txt": [
                "Ironbark Enrage (Self): While below max DEF, gains +3 ATK.",
                "Briar Reflect (Self): Reflects 2 damage back to attackers.",
            ],
            "a_txt": [],
        },
        "s2": {
            "name": "Thorn-Plate Champion", "atk": 12, "def": 23,
            "passives": [
                {"kind": "enrage", "v1": 5, "v2": 3},
                {"kind": "reflect", "v1": 4, "dot_k": "", "dot_v": 0},
            ],
            "actives": [{"cost": 2, "kind": "def_crush_strike", "pct": 45}],
            "p_txt": [
                "Ironbark Enrage (Self): While below max DEF, gains +5 ATK and +3 Reflect.",
                "Briar Reflect (Self): Reflects 4 damage back to attackers.",
            ],
            "a_txt": ["[2 Mana] Thorn Slam (Single Enemy): Deals damage equal to 45% of this unit's current DEF."],
        },
        "s3": {
            "name": "Heartwood Juggernaut", "atk": 17, "def": 35,
            "passives": [
                {"kind": "undying_1def", "v1": 4},
                {"kind": "cleave", "pct": 45, "v1": 0},
            ],
            "actives": [{"cost": 2, "kind": "def_crush_strike", "pct": 60}],
            "p_txt": [
                "Undying Bark (Once): Survives lethal damage once at 1 DEF and gains +4 ATK.",
                "Heartwood Cleave (Combat): Deals 45% splash damage to adjacent enemies.",
            ],
            "a_txt": ["[2 Mana] Titan Slam (Single Enemy): Deals damage equal to 60% of this unit's current DEF."],
        },
    },
    {
        "id": 1484, "element": "Nature", "tribe": "Demons", "playstyle": "Reaper", "role": "Defender", "mana": 3,
        "evo_cond": "self_sac_ally_used", "evo_targets": [2, 2],
        "evo_title_ar": "قربان الحليف (Blood Offering)",
        "evo_desc_en": "Evolve (S2: 2 | S3: +2): Sacrifice an allied monster using this unit's offering skill.",
        "evo_desc_ar": "مهارة ذاتية (1 Mana) يضحي بوحش حليف (يقتله فيدي مكافأة طفيفة) — كل تضحيتين يترقى (2 ← S2 | +2 ← S3)",
        "s1": {
            "name": "Bramble-Crypt Fiend", "atk": 7, "def": 29,
            "passives": [{"kind": "taunt", "v1": 2}],
            "actives": [{"cost": 1, "kind": "sac_ally_aether", "v1": 1}],
            "p_txt": ["Taunt (Self): Forces opposing combat attacks to target this defender."],
            "a_txt": ["[1 Mana] Blood Offering (Single Ally): Sacrifices an allied monster to gain +1 permanent Aether."],
        },
        "s2": {
            "name": "Rotting-Vine Warden", "atk": 10, "def": 41,
            "passives": [
                {"kind": "taunt", "v1": 3},
                {"kind": "on_death_regen", "v1": 5, "v2": 4},
            ],
            "actives": [
                {"cost": 1, "kind": "sac_ally_aether", "v1": 1},
                {"cost": 1, "kind": "trigger_ally_lb", "v1": 4},
            ],
            "p_txt": [
                "Taunt (Self): Forces opposing combat attacks to target this defender.",
                "Death Siphon (Self): Restores +5 DEF and +4 Commander HP whenever any monster dies.",
            ],
            "a_txt": [
                "[1 Mana] Blood Offering (Single Ally): Sacrifices an allied monster to gain +1 permanent Aether.",
                "[1 Mana] Echo Last Breath (Single Ally): Triggers an ally's Last Breath without destroying it (+4 DEF).",
            ],
        },
        "s3": {
            "name": "Abyssal Undertow Dreadlord", "atk": 13, "def": 56,
            "passives": [
                {"kind": "taunt", "v1": 4},
                {"kind": "life_leech", "pct": 35, "v1": 0},
            ],
            "actives": [
                {"cost": 1, "kind": "sac_ally_draw2", "v1": 2},
                {"cost": 3, "kind": "devour_3", "pct": 60, "max_cost": 4},
            ],
            "p_txt": [
                "Taunt (Self): Forces opposing combat attacks to target this defender.",
                "Abyssal Leech (Combat): Heals for 35% of combat damage dealt.",
            ],
            "a_txt": [
                "[1 Mana] Grim Tribute (Single Ally): Sacrifices an ally to draw 2 cards.",
                "[3 Mana] Abyssal Devour (Single Enemy <=4 Mana): Destroys enemy and absorbs 60% of its stats.",
            ],
        },
    },
    {
        "id": 1485, "element": "Nature", "tribe": "Beasts", "playstyle": "Alpha", "role": "Support", "mana": 4,
        "evo_cond": "self_heal_skill_used", "evo_targets": [1, 2],
        "evo_title_ar": "نبض الحياة (Pulse of Life)",
        "evo_desc_en": "Evolve (S2: 1 | S3: +2): Activate this unit's healing skill.",
        "evo_desc_ar": "مهارة ذاتية (1 Mana) يشفي بها قائدك أو حليفاً (+10) — استخدامها 1 مرة ← S2 | +2 مرات ← S3",
        "s1": {
            "name": "Moss-Antler Stag", "atk": 8, "def": 29,
            "passives": [{"kind": "turn_heal_aura", "v1": 2, "v2": 4}],
            "actives": [{"cost": 1, "kind": "heal_leader", "v1": 10, "v2": 0, "cleanse": False}],
            "p_txt": ["Grove Aura (Team): Restores +2 DEF to allies and +4 Commander HP each turn."],
            "a_txt": ["[1 Mana] Pulse of Life (Commander): Restores +10 HP to your Commander."],
        },
        "s2": {
            "name": "Elder Grove Hart", "atk": 11, "def": 39,
            "passives": [{"kind": "cleanse_heal_aura", "v1": 4, "summon": False}],
            "actives": [{"cost": 1, "kind": "heal_leader", "v1": 16, "v2": 4, "cleanse": True}],
            "p_txt": ["Purifying Grove (Team): Cleanses debuffs and restores +4 DEF to allies each turn."],
            "a_txt": ["[1 Mana] Elder Renewal (Commander & Allies): Restores +16 Commander HP, +4 ally DEF, and Cleanses."],
        },
        "s3": {
            "name": "Primordial Spirit-Stag Sovereign", "atk": 16, "def": 54,
            "passives": [{"kind": "cleanse_heal_aura", "v1": 6, "summon": False}],
            "actives": [
                {"cost": 1, "kind": "heal_leader", "v1": 20, "v2": 6, "cleanse": True},
                {"cost": 2, "kind": "heal_to_damage", "v1": 14},
            ],
            "p_txt": ["Purifying Grove (Team): Cleanses debuffs and restores +6 DEF to allies each turn."],
            "a_txt": [
                "[1 Mana] Primordial Blessing (Commander & Allies): Restores +20 Commander HP, +6 ally DEF, and Cleanses.",
                "[2 Mana] Vitality Wrath (Single Ally): Restores +14 DEF to an ally and blasts opposite enemy for equal damage.",
            ],
        },
    },

    # ==================== 6. DARK (#1486 - #1488) ====================
    {
        "id": 1486, "element": "Dark", "tribe": "Abyssals", "playstyle": "Sparta", "role": "Defender", "mana": 2,
        "evo_cond": "self_mana_lock_used", "evo_targets": [1, 2],
        "evo_title_ar": "حارس الخزينة (Vault Lock)",
        "evo_desc_en": "Evolve (S2: 1 | S3: +2): Activate this unit's Mana Lock skill.",
        "evo_desc_ar": "مهارة ذاتية (1 Mana) تقفل 1 مانا على الخصم الدور القادم — استخدامها 1 مرة ← S2 | +2 مرات ← S3",
        "s1": {
            "name": "Vault-Chain Jailer", "atk": 5, "def": 22,
            "passives": [{"kind": "taunt", "v1": 2}],
            "actives": [{"cost": 1, "kind": "drain_enemy_mana", "v1": 1, "v2": 3}],
            "p_txt": ["Taunt (Self): Forces opposing combat attacks to target this defender."],
            "a_txt": ["[1 Mana] Vault Lock (Enemy Commander): Locks 1 enemy Mana next turn and deals 3 Commander damage."],
        },
        "s2": {
            "name": "Obsidian Toll-Warden", "atk": 7, "def": 33,
            "passives": [{"kind": "taunt", "v1": 3}],
            "actives": [{"cost": 1, "kind": "drain_enemy_mana", "v1": 2, "v2": 5}],
            "p_txt": ["Taunt (Self): Forces opposing combat attacks to target this defender."],
            "a_txt": ["[1 Mana] Obsidian Lock (Enemy Commander): Locks 2 enemy Mana next turn and deals 5 Commander damage."],
        },
        "s3": {
            "name": "Abyssal Tithe Bulwark", "atk": 11, "def": 48,
            "passives": [
                {"kind": "taunt", "v1": 4},
                {"kind": "aura_weaken_opp", "v1": 3},
            ],
            "actives": [
                {"cost": 1, "kind": "drain_enemy_mana", "v1": 2, "v2": 6},
                {"cost": 2, "kind": "tax_enemy_hand", "v1": 1, "v2": 6},
            ],
            "p_txt": [
                "Taunt (Self): Forces opposing combat attacks to target this defender.",
                "Oppressive Aura (All Enemies): Reduces all enemy monsters' ATK by -3.",
            ],
            "a_txt": [
                "[1 Mana] Obsidian Lock (Enemy Commander): Locks 2 enemy Mana next turn and deals 6 Commander damage.",
                "[2 Mana] Abyssal Tithe (Enemy Hand): Taxes opponent's hand by +1 Mana and deals 6 Commander damage.",
            ],
        },
    },
    {
        "id": 1487, "element": "Dark", "tribe": "Mages", "playstyle": "Mirage", "role": "Assassin", "mana": 3,
        "evo_cond": "copy_effects_used", "evo_targets": [1, 2],
        "evo_title_ar": "سراب المرايا (Mirror Mimicry)",
        "evo_desc_en": "Evolve (S2: 1 | S3: +2): Copy any monster on the battlefield (ally or enemy) or trigger a copy effect.",
        "evo_desc_ar": "مهارة نسخ مدمجة (تنسخ أي وحش حليف أو عدو في الميدان ليدك): ينسخ 1 مرة ← S2 | +2 مرات ← S3",
        "s1": {
            "name": "Umbra-Glass Trickster", "atk": 13, "def": 15,
            "passives": [{"kind": "stealth", "v1": 2}],
            "actives": [
                {"cost": 1, "kind": "copy_ally_to_hand", "disc": 0, "v1": 0},
                {"cost": 1, "kind": "copy_enemy_to_hand", "disc": 0, "v1": 0},
            ],
            "p_txt": ["Night Stealth (Self): Cannot be directly targeted by enemy spells/abilities until it strikes."],
            "a_txt": [
                "[1 Mana] Mirror Ally (Single Ally): Copies target allied monster on the board into your hand (Stage 1).",
                "[1 Mana] Mirror Foe (Single Enemy): Copies target enemy monster on the board into your hand (Stage 1).",
            ],
        },
        "s2": {
            "name": "Shadow-Mirror Arcanist", "atk": 18, "def": 20,
            "passives": [
                {"kind": "stealth", "v1": 3},
                {"kind": "evasion", "pct": 20, "v1": 0},
            ],
            "actives": [
                {"cost": 1, "kind": "copy_ally_to_hand", "disc": 1, "v1": 0},
                {"cost": 1, "kind": "copy_enemy_to_hand", "disc": 1, "v1": 0},
            ],
            "p_txt": [
                "Night Stealth (Self): Untargetable until it strikes.",
                "Mirage Evasion (Self): 20% chance to dodge incoming attacks.",
            ],
            "a_txt": [
                "[1 Mana] Discount Mirror Ally (Single Ally): Copies target ally into your hand with -1 Mana cost.",
                "[1 Mana] Discount Mirror Foe (Single Enemy): Copies target enemy into your hand with -1 Mana cost.",
            ],
        },
        "s3": {
            "name": "Eclipse Phantom Illusionist", "atk": 25, "def": 28,
            "passives": [
                {"kind": "bypass", "pct": 60, "v1": 0},
                {"kind": "evasion", "pct": 30, "v1": 0},
            ],
            "actives": [
                {"cost": 1, "kind": "copy_ally_to_hand", "disc": 2, "v1": 2},
                {"cost": 1, "kind": "copy_enemy_to_hand", "disc": 2, "v1": 2},
            ],
            "p_txt": [
                "Shadow Bypass (Combat): 60% of attack damage bypasses defenders directly to Enemy Commander.",
                "Mirage Evasion (Self): 30% chance to dodge incoming attacks.",
            ],
            "a_txt": [
                "[1 Mana] Apex Mirror Ally (Single Ally): Copies target ally into your hand at -2 Mana cost and grants +2 ATK.",
                "[1 Mana] Apex Mirror Foe (Single Enemy): Copies target enemy into your hand at -2 Mana cost and grants +2 ATK.",
            ],
        },
    },
    {
        "id": 1488, "element": "Dark", "tribe": "Warriors", "playstyle": "Viper", "role": "Disruptor", "mana": 4,
        "evo_cond": "enemy_deaths", "evo_targets": [2, 2],
        "evo_title_ar": "حاصد الأعداء (Foe Reaper)",
        "evo_desc_en": "Evolve (S2: 2 | S3: +2): Enemy monsters die by any cause while this unit is alive.",
        "evo_desc_ar": "كل ما يموت 2 وحش للخصم بأي طريقة (قتال أو مهارة أو سحر) وهو حي يتطور لفل (2 ← S2 | +2 ← S3)",
        "s1": {
            "name": "Blight-Blade Mercenary", "atk": 8, "def": 30,
            "passives": [
                {"kind": "on_hit_poison", "v1": 2},
                {"kind": "strip_buffs_hit", "v1": 4},
            ],
            "actives": [],
            "p_txt": [
                "Blight Edge (On Hit): Inflicts 2 Poison on struck enemies.",
                "Buff Strip (On Hit): Strips positive buffs from struck enemies (+4 bonus damage).",
            ],
            "a_txt": [],
        },
        "s2": {
            "name": "Venom-Hex Knight", "atk": 12, "def": 41,
            "passives": [
                {"kind": "on_hit_poison", "v1": 3},
                {"kind": "strip_buffs_hit", "v1": 6},
            ],
            "actives": [{"cost": 1, "kind": "curse_vulnerable", "v1": 4}],
            "p_txt": [
                "Blight Edge (On Hit): Inflicts 3 Poison on struck enemies.",
                "Buff Strip (On Hit): Strips positive buffs from struck enemies (+6 bonus damage).",
            ],
            "a_txt": ["[1 Mana] Mark of Ruin (Single Enemy): Deals 4 damage and curses target to take +50% damage."],
        },
        "s3": {
            "name": "Plague-Oath Ravager", "atk": 16, "def": 53,
            "passives": [
                {"kind": "aura_weaken_opp", "v1": 3},
                {"kind": "on_hit_poison", "v1": 4},
            ],
            "actives": [
                {"cost": 1, "kind": "curse_vulnerable", "v1": 6},
                {"cost": 1, "kind": "shifting_curse", "v1": 6, "enemy_only": True},
            ],
            "p_txt": [
                "Blight Aura (All Enemies): Reduces all enemy monsters' ATK by -3.",
                "Blight Edge (On Hit): Inflicts 4 Poison on struck enemies.",
            ],
            "a_txt": [
                "[1 Mana] Mark of Ruin (Single Enemy): Deals 6 damage and curses target to take +50% damage.",
                "[1 Mana] Shifting Plague (Single Enemy): Applies a bouncing 6-damage curse across enemy monsters.",
            ],
        },
    },

    # ==================== 7. ELECTRIC (#1489 - #1491) ====================
    {
        "id": 1489, "element": "Electric", "tribe": "Demons", "playstyle": "Pyro", "role": "Assassin", "mana": 2,
        "evo_cond": "self_hits_commander", "evo_targets": [1, 1],
        "evo_title_ar": "صاعقة القائد (Face Scorcher)",
        "evo_desc_en": "Evolve (S2: 1 | S3: +1): Deal direct damage to the Enemy Commander.",
        "evo_desc_ar": "كل ما يهاجم صحة قائد الخصم مباشرة يتطور لفل (1 ضربة ← S2 | +1 ضربة ← S3)",
        "s1": {
            "name": "Spark-Imp Raider", "atk": 9, "def": 11,
            "passives": [{"kind": "on_summon_ping_leader", "v1": 4}],
            "actives": [],
            "p_txt": ["Spark Echo (Team): Whenever you summon an ally monster, pings Enemy Commander for 4 damage."],
            "a_txt": [],
        },
        "s2": {
            "name": "Voltaic Arc-Fiend", "atk": 15, "def": 17,
            "passives": [{"kind": "on_summon_ping_leader", "v1": 6}],
            "actives": [{"cost": 2, "kind": "dmg_leader", "v1": 12, "heal": 0, "double_burn": False}],
            "p_txt": ["Spark Echo (Team): Whenever you summon an ally monster, pings Enemy Commander for 6 damage."],
            "a_txt": ["[2 Mana] Plasma Bolt (Enemy Commander): Deals 12 direct damage to Enemy Commander."],
        },
        "s3": {
            "name": "Cataclysm Plasma Assassin", "atk": 21, "def": 23,
            "passives": [
                {"kind": "strike_lane_and_commander"},
                {"kind": "burn_enemy_aether_face", "v1": 1},
            ],
            "actives": [{"cost": 2, "kind": "dmg_leader", "v1": 16, "heal": 0, "double_burn": False}],
            "p_txt": [
                "Dual Assault (Combat): Combat attacks hit BOTH the opposing monster and Enemy Commander (ATK locked).",
                "Aether Scorch (Face): Destroys 1 enemy Aether on direct Commander hit.",
            ],
            "a_txt": ["[2 Mana] Cataclysm Bolt (Enemy Commander): Deals 16 direct damage to Enemy Commander."],
        },
    },
    {
        "id": 1490, "element": "Electric", "tribe": "Undead", "playstyle": "Sparta", "role": "Disruptor", "mana": 3,
        "evo_cond": "opp_spells_cast", "evo_targets": [2, 2],
        "evo_title_ar": "عقاب التعاويذ (Spell Punisher)",
        "evo_desc_en": "Evolve (S2: 2 | S3: +2): Opponent casts Spells while this unit is alive.",
        "evo_desc_ar": "كل ما يستخدم الخصم 2 تعاويذ سحرية (Spells فقط) وهو حي يتطور لفل (2 ← S2 | +2 ← S3)",
        "s1": {
            "name": "Static-Veil Apparition", "atk": 6, "def": 23,
            "passives": [{"kind": "summon_silence", "dur": 1, "v1": 4}],
            "actives": [],
            "p_txt": ["Static Hush (On Summon): Silences opposing enemy for 1 turn and deals 4 damage."],
            "a_txt": [],
        },
        "s2": {
            "name": "Arc-Lock Phantom", "atk": 10, "def": 34,
            "passives": [{"kind": "spell_intercept", "v1": 6}],
            "actives": [{"cost": 2, "kind": "recall_enemy", "v1": 8, "cap": 4}],
            "p_txt": ["Spell Intercept (Counter): Deals 6 damage when opponent casts their first Spell each turn."],
            "a_txt": ["[2 Mana] Phase Banish (Single Enemy <=4 Mana): Recalls enemy monster to opponent's hand."],
        },
        "s3": {
            "name": "Tempest-Null Specter Lord", "atk": 14, "def": 47,
            "passives": [{"kind": "spell_intercept", "v1": 10}],
            "actives": [
                {"cost": 2, "kind": "polymorph_weak_1t", "cap": 5},
                {"cost": 2, "kind": "recall_enemy", "v1": 10, "cap": 5},
            ],
            "p_txt": ["Spell Intercept (Counter): Deals 10 damage when opponent casts their first Spell each turn."],
            "a_txt": [
                "[2 Mana] Static Hex (Single Enemy <=5 Mana): Weakens and transforms target into a fragile wisp for 1 turn.",
                "[2 Mana] Tempest Banish (Single Enemy <=5 Mana): Recalls enemy monster to opponent's hand.",
            ],
        },
    },
    {
        "id": 1491, "element": "Electric", "tribe": "Insects", "playstyle": "Hive", "role": "Defender", "mana": 4,
        "evo_cond": "wide_board_4_eot", "evo_targets": [1, 2],
        "evo_title_ar": "حائط السرب (Swarm Phalanx)",
        "evo_desc_en": "Evolve (S2: 1 | S3: +2): End your turn with 4+ allied monsters on board.",
        "evo_desc_ar": "كل ما تنهي دورك وفي ملعبك 4 وحوش حليفة أو أكتر (1 دور ← S2 | +2 أدوار ← S3)",
        "s1": {
            "name": "Volt-Carapace Drone", "atk": 8, "def": 36,
            "passives": [
                {"kind": "taunt", "v1": 3},
                {"kind": "aura_tribe_atk_pct", "pct": 15},
            ],
            "actives": [],
            "p_txt": [
                "Taunt (Self): Forces opposing combat attacks to target this defender.",
                "Swarm Charge (Insects Aura): Grants allied Insects +15% ATK.",
            ],
            "a_txt": [],
        },
        "s2": {
            "name": "Storm-Hive Sentinel", "atk": 11, "def": 49,
            "passives": [
                {"kind": "taunt_reflect_pct", "pct": 25, "v1": 3},
                {"kind": "summon_token", "v1": 5, "v2": 12, "count": 1, "spawn_id": 789},
            ],
            "actives": [],
            "p_txt": [
                "Volt Shell (Self): Taunt + reflects 25% incoming attack damage.",
                "Drone Reinforce (On Evolve/Summon): Summons an Electric Insects Disruptor (#789).",
            ],
            "a_txt": [],
        },
        "s3": {
            "name": "Dynamo Swarm Matriarch", "atk": 15, "def": 65,
            "passives": [
                {"kind": "taunt_reflect_pct", "pct": 35, "v1": 4},
                {"kind": "aura_tribe_atk_pct", "pct": 25},
            ],
            "actives": [
                {"cost": 1, "kind": "swarm_bite_strike", "v1": 3},
                {"cost": 1, "kind": "guard_link_ally", "v1": 5},
            ],
            "p_txt": [
                "Volt Shell (Self): Taunt + reflects 35% incoming attack damage.",
                "Dynamo Charge (Insects Aura): Grants allied Insects +25% ATK.",
            ],
            "a_txt": [
                "[1 Mana] Swarm Surge (Enemy): Deals 3 damage per allied monster on your board.",
                "[1 Mana] Hive Guard Link (Single Ally): Intercepts attacks on chosen ally (+5 DEF).",
            ],
        },
    },

    # ==================== 8. WATER (#1492 - #1494) ====================
    {
        "id": 1492, "element": "Water", "tribe": "Celestials", "playstyle": "Alpha", "role": "Attacker", "mana": 2,
        "evo_cond": "full_def_eot", "evo_targets": [2, 2],
        "evo_title_ar": "النقاء الكامل (Unscathed Duelist)",
        "evo_desc_en": "Evolve (S2: 2 | S3: +2): End your turn at 100% full DEF.",
        "evo_desc_ar": "كل جولتين تنهيهم وهذا الوحش على 100% كامل دفاعه (بمساعدة life_leech) يتطور لفل (2 ← S2 | +2 ← S3)",
        "s1": {
            "name": "Dew-Spear Acolyte", "atk": 7, "def": 15,
            "passives": [{"kind": "life_leech", "pct": 30, "v1": 0}],
            "actives": [],
            "p_txt": ["Tide Leech (Combat): Restores 30% of combat damage dealt as DEF/Commander HP."],
            "a_txt": [],
        },
        "s2": {
            "name": "Tide-Paladin Seraph", "atk": 12, "def": 23,
            "passives": [{"kind": "life_leech", "pct": 40, "v1": 0}],
            "actives": [{"cost": 1, "kind": "heal_leader", "v1": 10, "v2": 3, "cleanse": False}],
            "p_txt": ["Tide Leech (Combat): Restores 40% of combat damage dealt."],
            "a_txt": ["[1 Mana] Tidal Grace (Commander & Allies): Restores +10 Commander HP and +3 DEF to allies."],
        },
        "s3": {
            "name": "Abyssal Tide-Valkyrie", "atk": 17, "def": 35,
            "passives": [
                {"kind": "double_strike", "v1": 0, "v2": 0},
                {"kind": "turn_heal_aura", "v1": 4, "v2": 6},
            ],
            "actives": [{"cost": 1, "kind": "heal_leader", "v1": 14, "v2": 5, "cleanse": True}],
            "p_txt": [
                "Double Strike (Combat): Attacks twice each turn.",
                "Tidal Aura (Team): Restores +4 DEF to allies and +6 Commander HP each turn.",
            ],
            "a_txt": ["[1 Mana] Pure Tide (Commander & Allies): Restores +14 Commander HP, +5 ally DEF, and Cleanses."],
        },
    },
    {
        "id": 1493, "element": "Water", "tribe": "Warriors", "playstyle": "Tactician", "role": "Assassin", "mana": 3,
        "evo_cond": "self_relocate_used", "evo_targets": [1, 2],
        "evo_title_ar": "تكتيك التموضع (Shadow Step)",
        "evo_desc_en": "Evolve (S2: 1 | S3: +2): Relocate this unit to another lane.",
        "evo_desc_ar": "مهارة ذاتية (1 Mana) تغيّر مكانه: تغيّر مكانه 1 مرة ← S2 | تغيّر مكانه 2 مرات بعدها ← S3",
        "s1": {
            "name": "Riptide Skirmisher", "atk": 13, "def": 15,
            "passives": [{"kind": "flank_bonus", "v1": 3}],
            "actives": [{"cost": 1, "kind": "relocate_self"}],
            "p_txt": ["Flank Strike (Flank Slots): Gains +3 ATK while positioned on Flank lanes."],
            "a_txt": ["[1 Mana] Current Step (Self): Relocates this unit to an open allied lane."],
        },
        "s2": {
            "name": "Current-Step Duelist", "atk": 18, "def": 20,
            "passives": [
                {"kind": "flank_bonus", "v1": 4},
                {"kind": "pierce", "v1": 35, "v2": 0},
            ],
            "actives": [{"cost": 1, "kind": "relocate_self"}],
            "p_txt": [
                "Flank Strike (Flank Slots): Gains +4 ATK while positioned on Flank lanes.",
                "Riptide Pierce (Combat): 35% overkill damage pierces to Enemy Commander.",
            ],
            "a_txt": ["[1 Mana] Current Step (Self): Relocates this unit to an open allied lane."],
        },
        "s3": {
            "name": "Maelstrom Blade-Commander", "atk": 25, "def": 28,
            "passives": [
                {"kind": "pierce", "v1": 50, "v2": 0},
                {"kind": "flank_bonus", "v1": 5},
            ],
            "actives": [
                {"cost": 1, "kind": "relocate_self"},
                {"cost": 2, "kind": "pierce_column_shot", "v1": 14},
            ],
            "p_txt": [
                "Maelstrom Pierce (Combat): 50% overkill damage pierces to Enemy Commander.",
                "Flank Strike (Flank Slots): Gains +5 ATK while positioned on Flank lanes.",
            ],
            "a_txt": [
                "[1 Mana] Current Step (Self): Relocates this unit to an open allied lane.",
                "[2 Mana] Piercing Torrent (Single Enemy): Deals 14 damage and pierces excess directly to Enemy Commander.",
            ],
        },
    },
    {
        "id": 1494, "element": "Water", "tribe": "Demons", "playstyle": "Mirage", "role": "Disruptor", "mana": 4,
        "evo_cond": "opp_abilities_used", "evo_targets": [3, 3],
        "evo_title_ar": "عقاب المهارات (Ability Punisher)",
        "evo_desc_en": "Evolve (S2: 3 | S3: +3): Opponent activates monster Active Abilities while this unit is alive.",
        "evo_desc_ar": "كل ما يستخدم الخصم 3 مهارات وحوش (Abilities) وهو حي يتطور لفل (3 ← S2 | +3 ← S3)",
        "s1": {
            "name": "Trench-Mist Trickster", "atk": 8, "def": 30,
            "passives": [{"kind": "summon_draw", "v1": 1, "v2": 5}],
            "actives": [],
            "p_txt": ["Abyssal Draw (On Summon): Draws 1 card."],
            "a_txt": [],
        },
        "s2": {
            "name": "Abyssal Siphon Fiend", "atk": 12, "def": 41,
            "passives": [{"kind": "steal_aether_face", "v1": 1}],
            "actives": [{"cost": 1, "kind": "copy_enemy_hand", "v1": 2}],
            "p_txt": ["Aether Siphon (Face): Steals 1 Aether when striking Enemy Commander."],
            "a_txt": ["[1 Mana] Mind Siphon (Enemy Hand): Copies a card from opponent's hand into yours (-2 Mana discount)."],
        },
        "s3": {
            "name": "Sovereign of Sunken Echoes", "atk": 16, "def": 53,
            "passives": [{"kind": "steal_aether_face", "v1": 1}],
            "actives": [
                {"cost": 1, "kind": "copy_enemy_hand", "v1": 2},
                {"cost": 2, "kind": "mirror_aether_strike", "v1": 3},
            ],
            "p_txt": ["Aether Siphon (Face): Steals 1 Aether when striking Enemy Commander."],
            "a_txt": [
                "[1 Mana] Mind Siphon (Enemy Hand): Copies a card from opponent's hand into yours (-2 Mana discount).",
                "[2 Mana] Mirror Aether Strike (Single Enemy): Deals damage scaling with opponent's Aether (x3).",
            ],
        },
    },

    # ==================== 9. FIRE (#1495 - #1497) ====================
    {
        "id": 1495, "element": "Fire", "tribe": "Giants", "playstyle": "Tactician", "role": "Defender", "mana": 2,
        "evo_cond": "ally_abilities_used", "evo_targets": [3, 3],
        "evo_title_ar": "قائد المهارات (Forge Conductor)",
        "evo_desc_en": "Evolve (S2: 3 | S3: +3): Activate allied monster Active Skills while this unit is alive.",
        "evo_desc_ar": "كل 3 استخدامات مهارة (Active Skill لفريقك) وهو حي يتطور لفل (3 ← S2 | +3 ← S3)",
        "s1": {
            "name": "Cinder-Anvil Kin", "atk": 5, "def": 22,
            "passives": [
                {"kind": "taunt", "v1": 2},
                {"kind": "on_skill_grow", "v1": 1, "v2": 2},
            ],
            "actives": [],
            "p_txt": [
                "Taunt (Self): Forces opposing combat attacks to target this defender.",
                "Skill Temper (Self): Gains +1 ATK and +2 DEF whenever you activate a monster Active Skill.",
            ],
            "a_txt": [],
        },
        "s2": {
            "name": "Magma-Vein Juggernaut", "atk": 7, "def": 33,
            "passives": [
                {"kind": "taunt", "v1": 3},
                {"kind": "on_skill_grow", "v1": 2, "v2": 2},
            ],
            "actives": [{"cost": 2, "kind": "siphon_stat_strike", "v1": 2, "v2": 3}],
            "p_txt": [
                "Taunt (Self): Forces opposing combat attacks to target this defender.",
                "Skill Temper (Self): Gains +2 ATK and +2 DEF whenever you activate a monster Active Skill.",
            ],
            "a_txt": ["[2 Mana] Magma Siphon (Single Enemy): Steals 2 ATK and 3 DEF from target enemy."],
        },
        "s3": {
            "name": "Volcanic Forge Colossus", "atk": 11, "def": 48,
            "passives": [
                {"kind": "taunt_reflect_pct", "pct": 30, "v1": 4},
                {"kind": "on_skill_grow", "v1": 2, "v2": 3},
            ],
            "actives": [{"cost": 2, "kind": "grant_double_strike", "v1": 4}],
            "p_txt": [
                "Volcanic Bastion (Self): Taunt + reflects 30% of incoming attack damage.",
                "Skill Temper (Self): Gains +2 ATK and +3 DEF whenever you activate a monster Active Skill.",
            ],
            "a_txt": ["[2 Mana] Forge Fury (Single Ally): Grants an ally Double Strike this turn (+4 ATK)."],
        },
    },
    {
        "id": 1496, "element": "Fire", "tribe": "Abyssals", "playstyle": "Pyro", "role": "Disruptor", "mana": 3,
        "evo_cond": "self_burn_skill_used", "evo_targets": [1, 2],
        "evo_title_ar": "طرق السندان (Anvil Ignition)",
        "evo_desc_en": "Evolve (S2: 1 | S3: +2): Activate this unit's Anvil Ignition burn skill.",
        "evo_desc_ar": "مهارة ذاتية (1 Mana) تضرب عدواً بضرر ناري خفيف + Burn — استخدامها 1 مرة ← S2 | +2 مرات ← S3",
        "s1": {
            "name": "Ember-Bellows Smith", "atk": 6, "def": 23,
            "passives": [{"kind": "on_hit_burn", "v1": 2}],
            "actives": [{"cost": 1, "kind": "dmg_single", "v1": 5, "fx": "burn", "v2": 2, "dur": 2, "exec_below": 0, "leech": 0, "heal_hp": 0, "self_def": 0}],
            "p_txt": ["Ember Hammer (On Hit): Inflicts 2 Burn on struck enemies."],
            "a_txt": ["[1 Mana] Anvil Ignition (Single Enemy): Deals 5 fire damage and inflicts 2 Burn."],
        },
        "s2": {
            "name": "Crucible Cinder-Hexer", "atk": 10, "def": 34,
            "passives": [{"kind": "on_hit_burn", "v1": 3}],
            "actives": [
                {"cost": 1, "kind": "dmg_single", "v1": 8, "fx": "burn", "v2": 3, "dur": 2, "exec_below": 0, "leech": 0, "heal_hp": 0, "self_def": 0},
                {"cost": 1, "kind": "curse_vulnerable", "v1": 4},
            ],
            "p_txt": ["Ember Hammer (On Hit): Inflicts 3 Burn on struck enemies."],
            "a_txt": [
                "[1 Mana] Crucible Spark (Single Enemy): Deals 8 fire damage and inflicts 3 Burn.",
                "[1 Mana] Mark of Cinders (Single Enemy): Deals 4 damage and curses target to take +50% damage.",
            ],
        },
        "s3": {
            "name": "Molten Kiln War-Forger", "atk": 14, "def": 47,
            "passives": [
                {"kind": "on_hit_burn", "v1": 4},
                {"kind": "lb_burn_boom", "v1": 8},
            ],
            "actives": [
                {"cost": 1, "kind": "dmg_single", "v1": 10, "fx": "burn", "v2": 4, "dur": 2, "exec_below": 0, "leech": 0, "heal_hp": 0, "self_def": 0},
                {"cost": 2, "kind": "detonate_dots", "v1": 10},
            ],
            "p_txt": [
                "Ember Hammer (On Hit): Inflicts 4 Burn on struck enemies.",
                "Last Breath (Cinder Boom): On death, explodes for 8 Burn damage across enemies.",
            ],
            "a_txt": [
                "[1 Mana] Molten Blast (Single Enemy): Deals 10 fire damage and inflicts 4 Burn.",
                "[2 Mana] Kiln Detonation (All Enemies): Detonates all active Burn/DoT stacks (+10 bonus damage).",
            ],
        },
    },
    {
        "id": 1497, "element": "Fire", "tribe": "Undead", "playstyle": "Reaper", "role": "Assassin", "mana": 4,
        "evo_cond": "self_corpse_skill_used", "evo_targets": [1, 2],
        "evo_title_ar": "وقود الرماد (Ash Fuel)",
        "evo_desc_en": "Evolve (S2: 1 | S3: +2): Activate this unit's Ash Fuel graveyard skill.",
        "evo_desc_ar": "مهارة ذاتية (1 Mana) تستهلك 2 بطاقة من مقبرتك وتضرب عدواً — استخدامها 1 مرة ← S2 | +2 مرات ← S3",
        "s1": {
            "name": "Ash-Wisp Stalker", "atk": 15, "def": 17,
            "passives": [{"kind": "stealth", "v1": 2}],
            "actives": [{"cost": 1, "kind": "corpse_explosion", "v1": 6}],
            "p_txt": ["Ash Stealth (Self): Untargetable by enemy spells/abilities until it strikes."],
            "a_txt": ["[1 Mana] Ash Fuel (Graveyard -> Enemies): Consumes up to 2 graveyard cards to blast enemies for 6."],
        },
        "s2": {
            "name": "Cinder-Tomb Wraith", "atk": 21, "def": 23,
            "passives": [
                {"kind": "stealth", "v1": 3},
                {"kind": "grave_scaling", "v1": 1, "v2": 1},
            ],
            "actives": [
                {"cost": 1, "kind": "corpse_explosion", "v1": 9},
                {"cost": 2, "kind": "grave_empower_self", "v1": 3},
            ],
            "p_txt": [
                "Ash Stealth (Self): Untargetable until it strikes.",
                "Grave Scaling (Self): Gains +1 ATK and +1 DEF per 2 cards in your graveyard.",
            ],
            "a_txt": [
                "[1 Mana] Ash Fuel (Graveyard -> Enemies): Consumes up to 2 graveyard cards to blast enemies for 9.",
                "[2 Mana] Soul Empower (Self): Empowers self based on graveyard size (+3 per stack).",
            ],
        },
        "s3": {
            "name": "Infernal Soul-Reaper", "atk": 28, "def": 32,
            "passives": [
                {"kind": "bypass", "pct": 65, "v1": 0},
                {"kind": "grave_scaling", "v1": 1, "v2": 2},
            ],
            "actives": [
                {"cost": 1, "kind": "corpse_explosion", "v1": 12},
                {"cost": 2, "kind": "revive_board", "cap": 4, "v1": 4},
            ],
            "p_txt": [
                "Spectral Bypass (Combat): 65% of attack damage bypasses defenders directly to Enemy Commander.",
                "Grave Scaling (Self): Gains +1 ATK and +2 DEF per 2 cards in your graveyard.",
            ],
            "a_txt": [
                "[1 Mana] Inferno Detonation (Graveyard -> Enemies): Consumes up to 2 graveyard cards to blast enemies for 12.",
                "[2 Mana] Soul Resurrection (Graveyard -> Board): Revives a monster (<=4 Mana) from your graveyard.",
            ],
        },
    },

    # ==================== 10. AIR (#1498 - #1500) ====================
    {
        "id": 1498, "element": "Air", "tribe": "Undead", "playstyle": "Mirage", "role": "Support", "mana": 2,
        "evo_cond": "turn_summon_burst", "evo_targets": [2, 3],
        "evo_title_ar": "الإنزال السريع (Rapid Summon)",
        "evo_desc_en": "Evolve (S2: 2 monsters | S3: 3 monsters): Summon monsters in a single turn (monsters only).",
        "evo_desc_ar": "استدعاء وحشين (2 وحوش فقط) في دور واحد ← S2 | استدعاء 3 وحوش فقط في دور واحد ← S3",
        "s1": {
            "name": "Zephyr-Mist Wisp", "atk": 5, "def": 19,
            "passives": [{"kind": "evasion", "pct": 25, "v1": 0}],
            "actives": [],
            "p_txt": ["Zephyr Evasion (Self): 25% chance to dodge incoming attacks."],
            "a_txt": [],
        },
        "s2": {
            "name": "Gale-Veil Echo", "atk": 8, "def": 28,
            "passives": [{"kind": "evasion", "pct": 30, "v1": 0}],
            "actives": [
                {"cost": 1, "kind": "recycle_hand_draw", "v1": 2},
                {"cost": 1, "kind": "buff_ally", "atk": 2, "deff": 4, "cleanse": False, "haste": True, "taunt": False, "stealth": False, "imm": False, "reflect": 0, "ev": 10, "leech": 0, "self_dmg": 0},
            ],
            "p_txt": ["Zephyr Evasion (Self): 30% chance to dodge incoming attacks."],
            "a_txt": [
                "[1 Mana] Gale Cycle (Hand): Cycles a card to draw 2 fresh cards.",
                "[1 Mana] Tailwind Blessing (Single Ally): Grants +2 ATK, +4 DEF, Haste, and +10% Evasion.",
            ],
        },
        "s3": {
            "name": "Tempest Mirage Oracle", "atk": 12, "def": 40,
            "passives": [
                {"kind": "evasion", "pct": 35, "v1": 0},
                {"kind": "chameleon", "v1": 3},
            ],
            "actives": [
                {"cost": 1, "kind": "recycle_hand_draw", "v1": 2},
                {"cost": 1, "kind": "swap_ally_lanes", "v1": 4},
            ],
            "p_txt": [
                "Zephyr Evasion (Self): 35% chance to dodge incoming attacks.",
                "Chameleon Veil (Self): Adapts and mimics allied elemental/tribal synergies (+3 bonus).",
            ],
            "a_txt": [
                "[1 Mana] Gale Cycle (Hand): Cycles a card to draw 2 fresh cards.",
                "[1 Mana] Tempest Swap (Single Ally): Swaps lanes with an ally and grants +4 DEF.",
            ],
        },
    },
    {
        "id": 1499, "element": "Air", "tribe": "Beasts", "playstyle": "Hive", "role": "Attacker", "mana": 3,
        "evo_cond": "low_hand_3_eot", "evo_targets": [2, 2],
        "evo_title_ar": "سرعة اليد الفارغة (Low-Hand Tempo)",
        "evo_desc_en": "Evolve (S2: 2 | S3: +2): End your turn with 3 or fewer cards in hand.",
        "evo_desc_ar": "كل دورين تنهيهم وفي يدك 3 بطاقات أو أقل يتطور لفل (2 أدوار ← S2 | +2 أدوار ← S3)",
        "s1": {
            "name": "Wind-Talon Falconer", "atk": 9, "def": 19,
            "passives": [
                {"kind": "haste", "v1": 0, "v2": 0, "tok_atk": 0},
                {"kind": "pack_aura", "v1": 1, "v2": 1},
            ],
            "actives": [],
            "p_txt": [
                "Haste (Combat): Can attack immediately on the turn it is summoned.",
                "Flock Aura (Self): Gains +1 ATK and +1 DEF per other allied monster.",
            ],
            "a_txt": [],
        },
        "s2": {
            "name": "Sky-Gale Raptor", "atk": 15, "def": 29,
            "passives": [
                {"kind": "haste", "v1": 0, "v2": 0, "tok_atk": 0},
                {"kind": "pack_aura", "v1": 2, "v2": 2},
            ],
            "actives": [{"cost": 1, "kind": "warrior_call", "to_board": True, "disc": 0, "cap": 3, "buff": 2}],
            "p_txt": [
                "Haste (Combat): Attacks immediately.",
                "Flock Aura (Self): Gains +2 ATK and +2 DEF per other allied monster.",
            ],
            "a_txt": ["[1 Mana] Flock Call (Deck -> Board): Summons a <=3 Mana monster from your deck with +2 ATK."],
        },
        "s3": {
            "name": "Cyclone Roc Alpha", "atk": 21, "def": 43,
            "passives": [
                {"kind": "haste", "v1": 0, "v2": 0, "tok_atk": 0},
                {"kind": "aura_elem_atk_pct", "pct": 25},
            ],
            "actives": [{"cost": 2, "kind": "split_damage_enemies", "cnt": 4, "v1": 5}],
            "p_txt": [
                "Haste (Combat): Attacks immediately.",
                "Gale Sovereign (Air Aura): Grants all allied Air monsters +25% ATK.",
            ],
            "a_txt": ["[2 Mana] Cyclone Barrage (Random Enemies): Fires 4 wind bolts dealing 5 damage each across enemies."],
        },
    },
    {
        "id": 1500, "element": "Air", "tribe": "Hybrids", "playstyle": "Arcane", "role": "Assassin", "mana": 4,
        "evo_cond": "spend_10_mana_turn", "evo_targets": [1, 1],
        "evo_title_ar": "انفجار المانا (10-Mana Surge)",
        "evo_desc_en": "Evolve (S2: 1 | S3: +1): Spend 10+ Mana in a single turn while alive.",
        "evo_desc_ar": "كل إنفاق 10 مانا في جولة واحدة وهو حي يتطور لفل (1 مرة ← S2 | +1 مرة ← S3)",
        "s1": {
            "name": "Storm-Thread Blade", "atk": 15, "def": 17,
            "passives": [
                {"kind": "spell_ping", "v1": 4},
                {"kind": "evasion", "pct": 20, "v1": 0},
            ],
            "actives": [],
            "p_txt": [
                "Arcane Thread (Enemy Commander): Whenever you cast a Spell, pings Enemy Commander for 4 damage.",
                "Wind Evasion (Self): 20% chance to dodge incoming attacks.",
            ],
            "a_txt": [],
        },
        "s2": {
            "name": "Tempest-Spellblade Hybrid", "atk": 21, "def": 23,
            "passives": [
                {"kind": "spell_ping", "v1": 6},
                {"kind": "evasion", "pct": 25, "v1": 0},
            ],
            "actives": [{"cost": 2, "kind": "dmg_face_aether"}],
            "p_txt": [
                "Arcane Thread (Enemy Commander): Whenever you cast a Spell, pings Enemy Commander for 6 damage.",
                "Wind Evasion (Self): 25% chance to dodge incoming attacks.",
            ],
            "a_txt": ["[2 Mana] Aether Tempest (Enemy Commander): Blasts Enemy Commander for damage scaling with your Aether."],
        },
        "s3": {
            "name": "Aether-Crown Wind Empress", "atk": 28, "def": 32,
            "passives": [
                {"kind": "bypass", "pct": 65, "v1": 0},
                {"kind": "spell_ping", "v1": 8},
            ],
            "actives": [{"cost": 2, "kind": "aoe_enemy", "v1": 10, "fx": "", "v2": 0, "leech": 0, "cleanse": False}],
            "p_txt": [
                "Tempest Bypass (Combat): 65% of attack damage bypasses defenders directly to Enemy Commander.",
                "Arcane Thread (Enemy Commander): Whenever you cast a Spell, pings Enemy Commander for 8 damage.",
            ],
            "a_txt": ["[2 Mana] Aether Cataclysm (All Enemies): Strikes ALL enemy monsters for 10 arcane damage."],
        },
    },
]


def _fmt_op(op: Dict[str, Any]) -> str:
    k = op["kind"]
    kv = [f"{kk}={vv}" for kk, vv in op.items() if kk != "kind" and vv not in (None, "", False, 0)]
    return f"{k}({','.join(kv)})" if kv else k


def _build_py_card(spec: Dict[str, Any]) -> Dict[str, Any]:
    s1, s2, s3 = spec["s1"], spec["s2"], spec["s3"]
    el_i = ELEMENTS.index(spec["element"])
    tr_i = TRIBES.index(spec["tribe"])
    ps_i = PLAYSTYLES.index(spec["playstyle"])
    ro_i = ROLES.index(spec["role"])
    return {
        "id": spec["id"],
        "type": "monster",
        "name": s1["name"],
        "element": el_i,
        "element_name": spec["element"],
        "tribe": tr_i,
        "tribe_name": spec["tribe"],
        "playstyle": ps_i,
        "playstyle_name": spec["playstyle"],
        "role": ro_i,
        "role_name": spec["role"],
        "tier": spec["mana"],
        "mana": spec["mana"],
        "atk": s1["atk"],
        "def": s1["def"],
        "is_barrier": False,
        "is_evolving": True,
        "evo_cond": spec["evo_cond"],
        "evo_targets": list(spec["evo_targets"]),
        "evo_desc": spec["evo_desc_en"],
        "p_cnt": len(s1["passives"]),
        "a_cnt": len(s1["actives"]),
        "passives": s1["passives"],
        "actives": s1["actives"],
        "evo_stages": [
            {
                "stage": 2,
                "name": s2["name"],
                "atk": s2["atk"],
                "def": s2["def"],
                "passives": s2["passives"],
                "actives": s2["actives"],
            },
            {
                "stage": 3,
                "name": s3["name"],
                "atk": s3["atk"],
                "def": s3["def"],
                "passives": s3["passives"],
                "actives": s3["actives"],
            },
        ],
    }


def _build_unity_card(spec: Dict[str, Any]) -> Dict[str, Any]:
    s1, s2, s3 = spec["s1"], spec["s2"], spec["s3"]
    p_txt = " | ".join(s1["p_txt"]) if s1["p_txt"] else "None"
    a_txt = " | ".join(s1["a_txt"]) if s1["a_txt"] else "None"
    desc = f"[Evolving] {spec['evo_desc_en']} Passives: {p_txt}"
    if s1["a_txt"]:
        desc += f" Actives: {a_txt}"
    desc += f" | Stage 2 ({s2['name']} {s2['atk']}/{s2['def']}) -> Stage 3 ({s3['name']} {s3['atk']}/{s3['def']})."

    v2_ops = {
        "is_barrier": False,
        "is_all_attack": any(p.get("kind") == "all_attack" for p in s1["passives"]),
        "passives": s1["passives"],
        "actives": s1["actives"],
    }
    evo_stages_payload = {
        "stages": [
            {
                "stage": 2,
                "name": s2["name"],
                "atk": s2["atk"],
                "def": s2["def"],
                "passives": s2["passives"],
                "actives": s2["actives"],
                "passives_text": s2["p_txt"],
                "active_skills_text": s2["a_txt"],
            },
            {
                "stage": 3,
                "name": s3["name"],
                "atk": s3["atk"],
                "def": s3["def"],
                "passives": s3["passives"],
                "actives": s3["actives"],
                "passives_text": s3["p_txt"],
                "active_skills_text": s3["a_txt"],
            },
        ]
    }
    return {
        "id": spec["id"],
        "name": s1["name"],
        "cardType": 0,
        "card_type": "monster",
        "element": spec["element"],
        "tribe": spec["tribe"],
        "playstyle": spec["playstyle"],
        "group": spec["element"],
        "group_en": spec["element"],
        "role": spec["role"],
        "tier": TIER_TITLES[spec["mana"]],
        "tier_title": TIER_TITLES[spec["mana"]],
        "tier_num": spec["mana"],
        "cost": spec["mana"],
        "powerCost": 0,
        "atk": s1["atk"],
        "def": s1["def"],
        "is_barrier": False,
        "is_all_attack": False,
        "is_evolving": True,
        "evo_cond": spec["evo_cond"],
        "evo_target_s2": int(spec["evo_targets"][0]),
        "evo_target_s3": int(spec["evo_targets"][1]),
        "evo_desc": spec["evo_desc_en"],
        "evo_stages_json": json.dumps(evo_stages_payload, ensure_ascii=False),
        "passives_text": p_txt,
        "active_skill": a_txt,
        "passives": list(s1["p_txt"]),
        "active_skills": list(s1["a_txt"]),
        "description": desc,
        "spellType": 0,
        "spellTargetMode": 0,
        "spellPower": s1["atk"],
        "v2_ops_json": json.dumps(v2_ops, ensure_ascii=False),
        "p_score": 3.0,
        "a_score": 4.0,
        "win_rate": 50.0,
    }


def make_backups() -> str:
    ts = time.strftime("%Y%m%d_%H%M%S")
    bdir = os.path.join(BACKUP_ROOT, f"backup_pre_evolving_30_{ts}")
    os.makedirs(bdir, exist_ok=True)
    for src in (PY_JSON_PATH, UNITY_JSON_PATH, MASTER_XLSX_PATH):
        if os.path.exists(src):
            shutil.copy2(src, os.path.join(bdir, os.path.basename(src)))
    return bdir


def update_jsons() -> None:
    # 1. Python cards_v2_2270.json
    with open(PY_JSON_PATH, "r", encoding="utf-8") as f:
        py_db = json.load(f)
    base_py = [c for c in py_db["cards"] if int(c["id"]) <= 1470]
    assert len(base_py) == 1470, f"Expected 1470 base py cards, got {len(base_py)}"
    for spec in EVOLVING_30:
        base_py.append(_build_py_card(spec))
    base_py.sort(key=lambda c: int(c["id"]))
    py_db["cards"] = base_py
    py_db["total_cards"] = len(base_py)
    py_db["version"] = "2.8-evolving-1500"
    with open(PY_JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(py_db, f, ensure_ascii=False, indent=2)
    print(f"[OK] Updated {PY_JSON_PATH}: {len(base_py)} cards")

    # 2. Unity cards_10000.json
    with open(UNITY_JSON_PATH, "r", encoding="utf-8") as f:
        u_db = json.load(f)
    base_u = [c for c in u_db["cards"] if int(c["id"]) <= 1470]
    assert len(base_u) == 1470, f"Expected 1470 base unity cards, got {len(base_u)}"
    for spec in EVOLVING_30:
        base_u.append(_build_unity_card(spec))
    base_u.sort(key=lambda c: int(c["id"]))
    u_db["cards"] = base_u
    with open(UNITY_JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(u_db, f, ensure_ascii=False, indent=2)
    print(f"[OK] Updated {UNITY_JSON_PATH}: {len(base_u)} cards")


def update_master_excel() -> None:
    wb = openpyxl.load_workbook(MASTER_XLSX_PATH)

    # 1. Main card sheet: 'التصنيف الشامل مع وصف المهارات '
    ws = wb["التصنيف الشامل مع وصف المهارات "]
    # Remove any previously appended rows >= 1471 for idempotency
    while ws.max_row > 1471:
        ws.delete_rows(ws.max_row, 1)
    assert ws.cell(1471, 1).value == 1470, f"Row 1471 expected ID 1470, got {ws.cell(1471, 1).value}"

    for spec in EVOLVING_30:
        s1, s2, s3 = spec["s1"], spec["s2"], spec["s3"]
        pc, ac = len(s1["passives"]), len(s1["actives"])
        tmpl = f"{pc}P + {ac}A"
        ar_desc = (
            f"[وحش متطور Evolving — {spec['evo_title_ar']}] {spec['evo_desc_ar']} | "
            f"S1 ({s1['name']} {s1['atk']}/{s1['def']}) → "
            f"S2 ({s2['name']} {s2['atk']}/{s2['def']}) → "
            f"S3 ({s3['name']} {s3['atk']}/{s3['def']})"
        )
        eng_skills_lines = [f"[EVO] {spec['evo_desc_en']}"]
        for i, txt in enumerate(s1["p_txt"], 1):
            eng_skills_lines.append(f"[P{i}] {txt}")
        for i, txt in enumerate(s1["a_txt"], 1):
            eng_skills_lines.append(f"[A{i}] {txt}")
        eng_skills_lines.append(f"[S2] {s2['name']} ({s2['atk']}/{s2['def']}): " + " ; ".join(s2["p_txt"] + s2["a_txt"]))
        eng_skills_lines.append(f"[S3] {s3['name']} ({s3['atk']}/{s3['def']}): " + " ; ".join(s3["p_txt"] + s3["a_txt"]))

        p_ops_str = "; ".join(_fmt_op(p) for p in s1["passives"]) if s1["passives"] else "none"
        a_ops_str = "; ".join(_fmt_op(a) for a in s1["actives"]) if s1["actives"] else "none"
        ops_code = f"EVO: {spec['evo_cond']}[{spec['evo_targets'][0]},{spec['evo_targets'][1]}] | P: {p_ops_str} | A: {a_ops_str}"

        row = [
            spec["id"],
            "وحش",
            ELEM_AR[spec["element"]],
            TRIBE_AR[spec["tribe"]],
            STYLE_AR[spec["playstyle"]],
            ROLE_AR[spec["role"]],
            f"Tier {spec['mana']}",
            tmpl,
            pc,
            ac,
            spec["mana"],
            s1["atk"],
            s1["def"],
            ar_desc,
            s1["name"],
            "\n".join(eng_skills_lines),
            ops_code,
        ]
        ws.append(row)

    # 2. Inventory sheet: 'جرد وتصنيف الـ 1470'
    ws_inv = wb["جرد وتصنيف الـ 1470"]
    while ws_inv.max_row > 1471:
        ws_inv.delete_rows(ws_inv.max_row, 1)
    for spec in EVOLVING_30:
        s1, s2, s3 = spec["s1"], spec["s2"], spec["s3"]
        arch, shape, sil = TRIBE_ART_META[spec["tribe"]]
        ws_inv.append([
            spec["id"],
            "وحش",
            ELEM_AR[spec["element"]],
            TRIBE_AR[spec["tribe"]],
            ROLE_AR[spec["role"]],
            f"Tier {spec['mana']}",
            f"{s1['name']} -> {s2['name']} -> {s3['name']} (Evolving 3 Stages)",
            "ناقص ❌",
            f"CardsArt/Monsters/{spec['id']}.jpg (+ _s2, _s3)",
            arch,
            "وحش متطور جديد (يحتاج 3 صور: Stage 1 / Stage 2 / Stage 3 وفق ART_STYLE_GUIDE)",
            shape,
            sil,
        ])

    # 3. Expand all formula ranges $1471 -> $1501 across summary & audit sheets!
    formula_sheets = [
        "الإحصائيات",
        "جرد وتنوع الرسومات",
        "أشكال وأنواع الرسومات",
        "ملخص فئات البطاقات",
        "مصفوفات التدقيق الحية",
    ]
    replaced_formulas = 0
    for sname in formula_sheets:
        if sname not in wb.sheetnames:
            continue
        sh = wb[sname]
        for r in range(1, sh.max_row + 1):
            for c in range(1, sh.max_column + 1):
                val = sh.cell(r, c).value
                if isinstance(val, str) and val.startswith("=") and "$1471" in val:
                    sh.cell(r, c).value = val.replace("$1471", "$1501")
                    replaced_formulas += 1

    # 4. Dedicated 'الوحوش المتطورة (Evolving)' sheet inside master workbook
    evo_sheet_name = "الوحوش المتطورة (Evolving)"
    if evo_sheet_name in wb.sheetnames:
        del wb[evo_sheet_name]
    wse = wb.create_sheet(evo_sheet_name)
    wse.views.sheetView[0].rightToLeft = True
    hdr_fill = PatternFill("solid", fgColor="1E293B")
    hdr_font = Font(name="Segoe UI", size=11, bold=True, color="FFFFFF")
    body_font = Font(name="Segoe UI", size=10, color="0F172A")
    bold_font = Font(name="Segoe UI", size=10, bold=True, color="0F172A")
    thin = Side(style="thin", color="CBD5E1")
    bdr = Border(left=thin, right=thin, top=thin, bottom=thin)

    ehdrs = [
        "ID", "Element", "Tribe", "Playstyle", "Role", "Mana",
        "Condition Key", "Targets (S2/S3)", "شرط التطور المعتمد",
        "S1 Name", "S1 ATK/DEF", "S1 Skills",
        "S2 Name", "S2 ATK/DEF", "S2 Skills",
        "S3 Name", "S3 ATK/DEF", "S3 Skills",
    ]
    wse.append(ehdrs)
    wse.row_dimensions[1].height = 30
    for ci in range(1, len(ehdrs) + 1):
        cell = wse.cell(1, ci)
        cell.fill = hdr_fill
        cell.font = hdr_font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = bdr

    for r_i, spec in enumerate(EVOLVING_30, start=2):
        s1, s2, s3 = spec["s1"], spec["s2"], spec["s3"]
        vals = [
            spec["id"], ELEM_AR[spec["element"]], TRIBE_AR[spec["tribe"]], STYLE_AR[spec["playstyle"]],
            ROLE_AR[spec["role"]], spec["mana"],
            spec["evo_cond"], f"{spec['evo_targets'][0]} / +{spec['evo_targets'][1]}", spec["evo_desc_ar"],
            s1["name"], f"{s1['atk']}/{s1['def']}", " | ".join(s1["p_txt"] + s1["a_txt"]),
            s2["name"], f"{s2['atk']}/{s2['def']}", " | ".join(s2["p_txt"] + s2["a_txt"]),
            s3["name"], f"{s3['atk']}/{s3['def']}", " | ".join(s3["p_txt"] + s3["a_txt"]),
        ]
        wse.append(vals)
        wse.row_dimensions[r_i].height = 42
        for ci in range(1, len(ehdrs) + 1):
            cell = wse.cell(r_i, ci)
            cell.font = bold_font if ci in (1, 6, 7, 11, 14, 17) else body_font
            cell.border = bdr
            cell.alignment = Alignment(horizontal="center" if ci in (1, 6, 7, 8, 11, 14, 17) else "right", vertical="center", wrap_text=True)
    for ci, w in {1: 8, 2: 18, 3: 24, 4: 24, 5: 20, 6: 8, 7: 22, 8: 12, 9: 42, 10: 22, 11: 11, 12: 36, 13: 24, 14: 11, 15: 38, 16: 26, 17: 11, 18: 42}.items():
        wse.column_dimensions[get_column_letter(ci)].width = w
    wse.freeze_panes = "G2"

    # 5. Add Evolution Rule to 'القوانين' if not already present
    ws_rules = wb["القوانين"]
    existing_rules = {str(ws_rules.cell(r, 1).value or "").strip() for r in range(1, ws_rules.max_row + 1)}
    if "نظام الوحوش المتطورة (Evolving Trait — 30 بطاقة #1471–#1500)" not in existing_rules:
        ws_rules.append([
            "نظام الوحوش المتطورة (Evolving Trait — 30 بطاقة #1471–#1500)",
            "سمة قتالية خاصة (وليست دوراً مستقلاً) موزعة بالتساوي التام على الأدوار الخمسة الحية (6×5=30) والعناصر الـ 10 (3×10) والعشائر الـ 10 (3×10) والأساليب الـ 10 (3×10) وفئات المانا 2/3/4 (10 لكل فئة). سقف التطور 3 مراحل ثابتة (Stage 1 → Stage 2 → Stage 3)، حد أقصى مرحلة واحدة بالدور، يزيد DEF الحالي بنفس مقدار زيادة Max DEF عند التطور، الصمت Silence يجمّد العدّاد مؤقتاً، والإرجاع لليد/البعث/النسخ يعيد الوحش إلى Stage 1.",
        ])

    wb.save(MASTER_XLSX_PATH)
    print(f"[OK] Updated {MASTER_XLSX_PATH}: 1,500 cards, {replaced_formulas} formulas expanded ($1471->$1501), Evolving sheet added")


def update_desktop_sheet_1487() -> None:
    if not os.path.exists(DESKTOP_XLSX_PATH):
        return
    try:
        wb = openpyxl.load_workbook(DESKTOP_XLSX_PATH)
        ws = wb["الـ 30 وحش متطور"]
        for r in range(2, ws.max_row + 1):
            if ws.cell(r, 1).value == 1487:
                ws.cell(r, 14).value = "مهارة نسخ مدمجة (تنسخ أي وحش حليف أو عدو في الميدان ليدك): ينسخ 1 مرة ← S2 | +2 مرات ← S3"
                ws.cell(r, 17).value = "stealth + Active (1M): copy_ally_to_hand | Active (1M): copy_enemy_to_hand"
                ws.cell(r, 20).value = "stealth + evasion 20% + copy_ally/enemy (-1 Mana)"
                ws.cell(r, 23).value = "bypass 60% + evasion 30% + copy_ally/enemy (-2 Mana, +2 ATK)"
                break
        wb.save(DESKTOP_XLSX_PATH)
        print(f"[OK] Synced #1487 board-copy edit to {DESKTOP_XLSX_PATH}")
    except PermissionError:
        print(f"[WARN] Desktop sheet locked in Excel (skipped sync; master files updated cleanly)")


def verify_all() -> None:
    assert len(EVOLVING_30) == 30
    assert len(EVO_COND_LIST) == 30
    assert [c["evo_cond"] for c in EVOLVING_30] == EVO_COND_LIST
    from collections import Counter
    for field, target in [("element", 3), ("tribe", 3), ("playstyle", 3), ("role", 6), ("mana", 10)]:
        cnt = Counter(c[field] for c in EVOLVING_30)
        assert all(v == target for v in cnt.values()), f"Balance failed for {field}: {cnt}"
    print("[VERIFIED] 5-way mathematical symmetry & 30/30 unique conditions passed 100%!")


if __name__ == "__main__":
    verify_all()
    bdir = make_backups()
    print(f"[BACKUP] Created clean backup at: {bdir}")
    update_jsons()
    update_master_excel()
    update_desktop_sheet_1487()
    print("[DONE] All master Excel + Python JSON + Unity JSON updated to 1,500 cards!")
