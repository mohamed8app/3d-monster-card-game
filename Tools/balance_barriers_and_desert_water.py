#!/usr/bin/env python3
"""
Balances:
1. ALL 200 Barriers (10 elements x 20 barriers) to an EXACT uniform per-element template:
   - T1: 1 Vanilla (0P+0A) + 1 Hidden Stance (1P+AB) + 2 Single-Passive (1P+0A)
   - T2: 1 Hidden Stance (1P+AB) + 3 Single-Passive (1P+0A)
   - T3: 4 Single-Passive (1P+0A)  [ZERO vanilla in T3]
   - T4: 3 Single-Passive (1P+0A)
   - T5: 1 Hidden Stance (1P+AB) + 2 Single-Passive (1P+0A)
   - T6: 1 Double-Passive (2P+0A)
   - T7: 1 Double-Passive (2P+0A)
   -> Preserves ALL 30 Barrier Hidden Stance A/B cards (exact 100-card A/B parity untouched!)
   -> NEVER modifies Summon Mana Cost / Tier (locked rule).

2. Desert (80) & Water (80) Regular Monsters:
   - Fixes their low 0P+1A / 1P+1A and excess 2P+0A / 1P+0A counts by assigning
     100% engine-native, element-authentic active skills in T2-T4 (never touching
     Hidden Stance monsters or Summon Mana Cost / Tier).

3. Syncs ALL 3 data files atomically:
   - UnityGame/Assets/Resources/cards_10000.json
   - UnityGame/Assets/Resources/Data/cards_ar.json
   - Arena_Lab_V2/data/cards_v2_2270.json
"""
import copy
import json
import os
from collections import Counter

ROOT = r"d:\deck game"
EN_PATH = os.path.join(ROOT, "UnityGame", "Assets", "Resources", "cards_10000.json")
AR_PATH = os.path.join(ROOT, "UnityGame", "Assets", "Resources", "Data", "cards_ar.json")
V2_PATH = os.path.join(ROOT, "Arena_Lab_V2", "data", "cards_v2_2270.json")

# Proven engine-native Barrier passives per element: (en_text, ar_text, op_dict)
BARRIER_PASSIVE_POOL = {
    "Fire": [
        (
            "Blazing Rampart (Self): Any enemy monster that attacks this Barrier suffers 3 Burn.",
            "حصن اللهب (ذاتي): أي وحش عدو يهاجم هذا الحاجز يُصاب بـ 3 حرق.",
            {"kind": "barrier_retaliate_dot", "fx": "burn", "v1": 3, "v2": 3, "dur": 2},
        ),
        (
            "Explosive Ruin (Last Breath): When destroyed, explodes to deal 14 damage to all enemy monsters.",
            "خراب متفجر (نفس أخير): عند تدميره ينفجر مسبباً 14 ضرراً لكل وحوش العدو.",
            {"kind": "lb_dmg_all", "v1": 14},
        ),
        (
            "Armored Cap Wall (Self): Any single incoming hit against this Barrier is capped at 12 damage.",
            "جدار مصفّح (ذاتي): أي ضربة واحدة ضد هذا الحاجز لا تتجاوز 12 ضرراً.",
            {"kind": "damage_cap_armor", "v1": 12},
        ),
    ],
    "Water": [
        (
            "Purifying Shrine (Aura): Start of turn, cleanses negative statuses from adjacent allies (+5 DEF).",
            "مزار التطهير (هالة): بداية الدور يُطهّر الحلفاء المجاورين ويمنحهم +5 دفاع.",
            {"kind": "cleanse_heal_aura", "v1": 5},
        ),
        (
            "Sanctuary Ruin (Last Breath): When destroyed, restores +35 HP to your Commander.",
            "حطام الملاذ (نفس أخير): عند تدميره يستعيد +35 حياة لقائدك.",
            {"kind": "lb_heal_leader", "v1": 35},
        ),
        (
            "Spell Mirror Wall (Self): Once per turn, reflects the first enemy offensive Spell (+8 DEF).",
            "جدار المرآة السحرية (ذاتي): مرة كل دور يعكس أول تعويذة هجومية للعدو (+8 دفاع).",
            {"kind": "barrier_spell_mirror", "v1": 8},
        ),
    ],
    "Earth": [
        (
            "Fortified Bulwark (Self): Reduces every incoming hit by -4 damage.",
            "حصن صخري (ذاتي): يُقلّل كل ضربة واردة بمقدار -4 ضرر.",
            {"kind": "dmg_reduce", "v1": 4},
        ),
        (
            "Shielding Bastion (Aura): Start of turn, grants +8 DEF to adjacent allies.",
            "معقل التحصين (هالة): بداية الدور يمنح +8 دفاع للحلفاء المجاورين.",
            {"kind": "turn_heal_aura", "v1": 8},
        ),
        (
            "Armored Cap Wall (Self): Any single incoming hit against this Barrier is capped at 10 damage.",
            "جدار مصفّح (ذاتي): أي ضربة واحدة ضد هذا الحاجز لا تتجاوز 10 ضرر.",
            {"kind": "damage_cap_armor", "v1": 10},
        ),
    ],
    "Air": [
        (
            "Spell Intercept Wall (Self): Once per turn, intercepts and cancels an enemy Spell (+8 DEF).",
            "جدار اعتراض السحر (ذاتي): مرة كل دور يعترض ويُلغي تعويذة للعدو (+8 دفاع).",
            {"kind": "spell_intercept", "v1": 8},
        ),
        (
            "Disarming Rampart (Self): Any enemy monster that attacks this Barrier is Disarmed for 1 turn.",
            "متراس التجريد (ذاتي): أي وحش عدو يهاجم هذا الحاجز يُجرَّد من سلاحه لدور واحد.",
            {"kind": "barrier_retaliate_cc", "fx": "disarm", "dur": 1, "v1": 4},
        ),
        (
            "Archive Tower (Self): Whenever this Barrier absorbs 12+ cumulative damage, draw 1 card.",
            "برج الأرشيف (ذاتي): كلما امتص هذا الحاجز 12 ضرراً تراكمياً تسحب بطاقة.",
            {"kind": "barrier_survive_draw", "v1": 12},
        ),
    ],
    "Electric": [
        (
            "Static Rampart (Self): Any enemy monster that attacks this Barrier is Disarmed for 1 turn.",
            "متراس الصعق (ذاتي): أي وحش عدو يهاجم هذا الحاجز يُجرَّد من سلاحه لدور واحد.",
            {"kind": "barrier_retaliate_cc", "fx": "disarm", "dur": 1, "v1": 4},
        ),
        (
            "Spell Ward (Self): Immune to enemy targeted and AoE Spells (+8 DEF).",
            "درع السحر (ذاتي): مناعة ضد تعويذات العدو الفردية والجماعية (+8 دفاع).",
            {"kind": "spell_immune", "v1": 8, "v2": 8},
        ),
        (
            "Explosive Ruin (Last Breath): When destroyed, explodes to deal 16 damage to all enemy monsters.",
            "انفجار الصاعقة (نفس أخير): عند تدميره يُسبّب 16 ضرراً لكل وحوش العدو.",
            {"kind": "lb_dmg_all", "v1": 16},
        ),
    ],
    "Ice": [
        (
            "Glacial Bulwark (Self): Reduces every incoming hit by -4 damage.",
            "حصن جليدي (ذاتي): يُقلّل كل ضربة واردة بمقدار -4 ضرر.",
            {"kind": "dmg_reduce", "v1": 4},
        ),
        (
            "Frostbite Wall (Self): Any enemy monster that attacks this Barrier is Disarmed for 1 turn.",
            "جدار الصقيع (ذاتي): أي وحش عدو يهاجم هذا الحاجز يُجرَّد من سلاحه لدور واحد.",
            {"kind": "barrier_retaliate_cc", "fx": "disarm", "dur": 1, "v1": 4},
        ),
        (
            "Armored Cap Wall (Self): Any single incoming hit against this Barrier is capped at 10 damage.",
            "جدار مصفّح (ذاتي): أي ضربة واحدة ضد هذا الحاجز لا تتجاوز 10 ضرر.",
            {"kind": "damage_cap_armor", "v1": 10},
        ),
    ],
    "Nature": [
        (
            "Thorny Rampart (Self): Any enemy monster that attacks this Barrier suffers 3 Poison.",
            "متراس الأشواك (ذاتي): أي وحش عدو يهاجم هذا الحاجز يُصاب بـ 3 سم.",
            {"kind": "barrier_retaliate_dot", "fx": "poison", "v1": 3, "v2": 3, "dur": 2},
        ),
        (
            "Shielding Bastion (Aura): Start of turn, grants +8 DEF to adjacent allies.",
            "معقل الحياة (هالة): بداية الدور يمنح +8 دفاع للحلفاء المجاورين.",
            {"kind": "turn_heal_aura", "v1": 8},
        ),
        (
            "Sanctuary Ruin (Last Breath): When destroyed, restores +35 HP to your Commander.",
            "ملاذ الطبيعة (نفس أخير): عند تدميره يستعيد +35 حياة لقائدك.",
            {"kind": "lb_heal_leader", "v1": 35},
        ),
    ],
    "Light": [
        (
            "Purifying Shrine (Aura): Start of turn, cleanses negative statuses from adjacent allies (+5 DEF).",
            "مزار النور (هالة): بداية الدور يُطهّر الحلفاء المجاورين ويمنحهم +5 دفاع.",
            {"kind": "cleanse_heal_aura", "v1": 5},
        ),
        (
            "Spell Ward (Self): Immune to enemy targeted and AoE Spells (+8 DEF).",
            "درع النور السحري (ذاتي): مناعة ضد تعويذات العدو (+8 دفاع).",
            {"kind": "spell_immune", "v1": 8, "v2": 8},
        ),
        (
            "Sanctuary Ruin (Last Breath): When destroyed, restores +40 HP to your Commander.",
            "بركة الفجر (نفس أخير): عند تدميره يستعيد +40 حياة لقائدك.",
            {"kind": "lb_heal_leader", "v1": 40},
        ),
    ],
    "Dark": [
        (
            "Cursed Rampart (Self): Any enemy monster that attacks this Barrier suffers 3 Bleed.",
            "متراس اللعنة (ذاتي): أي وحش عدو يهاجم هذا الحاجز يُصاب بـ 3 نزيف.",
            {"kind": "barrier_retaliate_dot", "fx": "bleed", "v1": 3, "v2": 3, "dur": 2},
        ),
        (
            "Necro Gate (Last Breath): When destroyed, revives a monster (cost <= 3) from your Graveyard.",
            "بوابة المقبرة (نفس أخير): عند تدميره يُعيد وحشاً (تكلفة <= 3) من مقبرتك.",
            {"kind": "lb_revive", "cap": 3},
        ),
        (
            "Spell Mirror Wall (Self): Once per turn, reflects the first enemy offensive Spell (+8 DEF).",
            "جدار الظلام العاكس (ذاتي): مرة كل دور يعكس أول تعويذة هجومية للعدو (+8 دفاع).",
            {"kind": "barrier_spell_mirror", "v1": 8},
        ),
    ],
    "Desert": [
        (
            "Scorching Sandwall (Self): Any enemy monster that attacks this Barrier suffers 3 Burn.",
            "جدار الرمال الحارقة (ذاتي): أي وحش عدو يهاجم هذا الحاجز يُصاب بـ 3 حرق.",
            {"kind": "barrier_retaliate_dot", "fx": "burn", "v1": 3, "v2": 3, "dur": 2},
        ),
        (
            "Armored Cap Wall (Self): Any single incoming hit against this Barrier is capped at 10 damage.",
            "حصن الكثبان (ذاتي): أي ضربة واحدة ضد هذا الحاجز لا تتجاوز 10 ضرر.",
            {"kind": "damage_cap_armor", "v1": 10},
        ),
        (
            "Archive Tower (Self): Whenever this Barrier absorbs 12+ cumulative damage, draw 1 card.",
            "برج السراب (ذاتي): كلما امتص هذا الحاجز 12 ضرراً تراكمياً تسحب بطاقة.",
            {"kind": "barrier_survive_draw", "v1": 12},
        ),
    ],
}

# Proven engine-native Active Skills for Desert & Water monsters (T2, T3, T4)
DESERT_ACTIVES_BY_TIER = {
    2: [
        (
            "[1 Mana] Sandstorm Scorch (Single Enemy): Deal 10 damage and inflict 3 Burn.",
            "[1 مانا] لفحة الرمال (عدو واحد): تُسبّب 10 ضرر و3 حرق.",
            {"cost": 1, "kind": "dmg_single", "v1": 10, "fx": "burn", "v2": 3, "dur": 2, "exec_below": 0, "leech": 0, "heal_hp": 0, "self_def": 0, "spawn_tok": None},
        ),
        (
            "[2 Mana] Scorpion Venom (Single Enemy): Spread 3 Poison stacks to target enemy and adjacent foes.",
            "[2 مانا] سم العقرب (عدو واحد): ينشر 3 سم على العدو المستهدف والمجاورين.",
            {"kind": "poison_spread", "cost": 2, "v1": 3, "fx": "poison", "v2": 3},
        ),
        (
            "[1 Mana] Sun-Bolt (Enemy Commander): Deal 9 direct damage to the enemy Commander.",
            "[1 مانا] رمح الشمس (قائد العدو): يُسبّب 9 ضرر مباشر لقائد العدو.",
            {"cost": 1, "kind": "dmg_leader", "v1": 9, "heal": 0, "double_burn": False},
        ),
        (
            "[1 Mana] Mirage Recall (Single Enemy): Deal 8 damage and return 1 enemy monster (cost <= 2) to hand.",
            "[1 مانا] سراب الإبعاد (عدو واحد): يُسبّب 8 ضرر ويُعيد وحشاً (تكلفة <= 2) ليد العدو.",
            {"cost": 1, "kind": "recall_enemy", "v1": 8, "cap": 2},
        ),
    ],
    3: [
        (
            "[2 Mana] Dune Cleave (Target Enemy + Adjacent): Deal 12 damage to target enemy and adjacent foes.",
            "[2 مانا] شق الكثبان (عدو + مجاورين): يُسبّب 12 ضرراً للهدف والمجاورين.",
            {"cost": 2, "kind": "cleave_enemy", "v1": 12, "fx": "", "v2": 3, "heal_hp": 0, "self_def": 0},
        ),
        (
            "[2 Mana] Desert Hex (Single Enemy): Transform 1 non-Barrier enemy monster (cost <= 3) into a weak 1/1 for 1 turn.",
            "[2 مانا] لعنة الصحراء (عدو واحد): تُحوّل وحشاً غير حاجز (تكلفة <= 3) لـ 1/1 لدور واحد.",
            {"kind": "polymorph_weak_1t", "cost": 2, "cap": 3},
        ),
        (
            "[2 Mana] Bleeding Sands (Single Enemy): Deal 14 damage and inflict 4 Bleed.",
            "[2 مانا] رمال نازفة (عدو واحد): تُسبّب 14 ضرر و4 نزيف.",
            {"cost": 2, "kind": "dmg_single", "v1": 14, "fx": "bleed", "v2": 4, "dur": 2, "exec_below": 0, "leech": 0, "heal_hp": 0, "self_def": 0, "spawn_tok": None},
        ),
    ],
    4: [
        (
            "[2 Mana] Blistering Tempest (Target Enemy + Adjacent): Deal 15 damage to target enemy and adjacent foes.",
            "[2 مانا] عاصفة الصحراء (عدو + مجاورين): تُسبّب 15 ضرراً للهدف والمجاورين.",
            {"cost": 2, "kind": "cleave_enemy", "v1": 15, "fx": "", "v2": 3, "heal_hp": 0, "self_def": 0},
        ),
        (
            "[2 Mana] Sunfire Execution (Single Enemy): Deal 18 damage and inflict 5 Burn.",
            "[2 مانا] إعدام الشمس (عدو واحد): يُسبّب 18 ضرر و5 حرق.",
            {"cost": 2, "kind": "dmg_single", "v1": 18, "fx": "burn", "v2": 5, "dur": 2, "exec_below": 0, "leech": 0, "heal_hp": 0, "self_def": 0, "spawn_tok": None},
        ),
        (
            "[2 Mana] Dune Banishment (Single Enemy): Deal 12 damage and return 1 enemy monster (cost <= 3) to hand.",
            "[2 مانا] نفي الكثبان (عدو واحد): يُسبّب 12 ضرر ويُعيد وحشاً (تكلفة <= 3) ليد العدو.",
            {"cost": 2, "kind": "recall_enemy", "v1": 12, "cap": 3},
        ),
    ],
}

WATER_ACTIVES_BY_TIER = {
    2: [
        (
            "[1 Mana] Tidal Mend (Your Commander): Restore +12 Commander HP.",
            "[1 مانا] مد الشفاء (قائدك): يستعيد +12 حياة لقائدك.",
            {"cost": 1, "kind": "heal_leader", "v1": 12, "v2": 0, "cleanse": False},
        ),
        (
            "[1 Mana] Undertow Siphon (Enemy Commander): Lock 1 enemy Mana next turn and deal 6 damage.",
            "[1 مانا] سحب التيار (قائد العدو): يُجمّد 1 مانا للعدو الدور القادم ويُسبّب 6 ضرر.",
            {"cost": 1, "kind": "drain_enemy_mana", "v1": 1, "v2": 6},
        ),
        (
            "[1 Mana] Aquatic Ward (Single Ally): Grant 1 allied monster +8 DEF and Cleanse negative effects.",
            "[1 مانا] درع الماء (حليف واحد): يمنح حليفاً +8 دفاع ويُطهّره من التأثيرات السلبية.",
            {"cost": 1, "kind": "buff_ally", "atk": 0, "deff": 8, "cleanse": True, "haste": False, "taunt": False, "stealth": False, "imm": False, "reflect": 0, "ev": 0, "leech": 0, "self_dmg": 0},
        ),
    ],
    3: [
        (
            "[2 Mana] Cryo-Tide Seal (Single Enemy): Freeze 1 enemy monster for 1 turn.",
            "[2 مانا] ختم الصقيع المائي (عدو واحد): يُجمّد وحشاً عدواً لدور واحد.",
            {"kind": "freeze_lane_lock", "cost": 2, "v1": 3},
        ),
        (
            "[2 Mana] Crashing Wave (Target Enemy + Adjacent): Deal 11 damage to target enemy and adjacent foes.",
            "[2 مانا] الموجة الساحقة (عدو + مجاورين): تُسبّب 11 ضرراً للهدف والمجاورين.",
            {"cost": 2, "kind": "cleave_enemy", "v1": 11, "fx": "", "v2": 6, "heal_hp": 0, "self_def": 0},
        ),
        (
            "[1 Mana] Ebb-Tide Recall (Single Ally): Return 1 allied monster to your hand and gain +1 Mana.",
            "[1 مانا] جزر الإنقاذ (حليف واحد): يُعيد حليفاً ليدك ويمنحك +1 مانا.",
            {"cost": 1, "kind": "recall_ally", "v1": 6, "mana": 1},
        ),
    ],
    4: [
        (
            "[2 Mana] Abyssal Surge Slam (Single Enemy): Deal damage equal to 50% of this monster's DEF to 1 enemy.",
            "[2 مانا] صدمة الأعماق (عدو واحد): تُسبّب ضرراً يساوي 50% من دفاع هذا الوحش.",
            {"kind": "def_crush_strike", "cost": 2, "pct": 50},
        ),
        (
            "[2 Mana] Tidal Cleave (Target Enemy + Adjacent): Deal 14 damage to target enemy and adjacent foes.",
            "[2 مانا] موجة جارفة (عدو + مجاورين): تُسبّب 14 ضرراً للهدف والمجاورين.",
            {"cost": 2, "kind": "cleave_enemy", "v1": 14, "fx": "", "v2": 6, "heal_hp": 0, "self_def": 0},
        ),
        (
            "[2 Mana] Sovereign Deluge (Your Commander): Restore +18 Commander HP.",
            "[2 مانا] فيض الحياة (قائدك): يستعيد +18 حياة لقائدك.",
            {"cost": 2, "kind": "heal_leader", "v1": 18, "v2": 0, "cleanse": False},
        ),
        (
            "[2 Mana] Deep Freeze Seal (Single Enemy): Freeze 1 enemy monster for 1 turn.",
            "[2 مانا] تجميد الأعماق (عدو واحد): يُجمّد وحشاً عدواً لدور واحد.",
            {"kind": "freeze_lane_lock", "cost": 2, "v1": 4},
        ),
    ],
}


def rebuild_en_fields(card: dict, ops: dict) -> None:
    p_list = card.get("passives") or []
    a_list = card.get("active_skills") or []
    card["passives_text"] = " | ".join(p_list) if p_list else None
    card["active_skill"] = "  ||  ".join(a_list) if a_list else None
    card["v2_ops_json"] = json.dumps(ops, ensure_ascii=False)

    parts = []
    if p_list:
        parts.append("Passives: " + " | ".join(p_list))
    if a_list:
        if card.get("is_barrier"):
            parts.append(" | ".join(a_list))
        else:
            parts.append("Actives: " + " | ".join(a_list))
    if parts:
        card["description"] = " | ".join(parts)
    else:
        if card.get("is_barrier"):
            card["description"] = f"Pure {card['element']} Barrier ({card.get('playstyle','Bastion')} Style) with massive reinforced defensive wall."
        else:
            card["description"] = f"Pure {card['element']} {card.get('tribe','')} combatant."


def sync_v2_card(v2_card: dict, en_card: dict, ops: dict) -> None:
    v2_card["def"] = en_card["def"]
    v2_card["atk"] = en_card["atk"]
    v2_card["passives"] = copy.deepcopy(ops.get("passives") or [])
    v2_card["actives"] = copy.deepcopy(ops.get("actives") or [])
    v2_card["p_cnt"] = len(v2_card["passives"])
    v2_card["a_cnt"] = len(v2_card["actives"])


def pick_new_barrier_passive(elem: str, existing_kinds: set[str], idx_offset: int = 0):
    pool = BARRIER_PASSIVE_POOL[elem]
    for i in range(len(pool)):
        cand = pool[(i + idx_offset) % len(pool)]
        if cand[2]["kind"] not in existing_kinds:
            return cand
    return pool[idx_offset % len(pool)]


def main():
    en_data = json.load(open(EN_PATH, "r", encoding="utf-8"))
    ar_data = json.load(open(AR_PATH, "r", encoding="utf-8"))
    v2_data = json.load(open(V2_PATH, "r", encoding="utf-8"))

    en_cards = en_data["cards"]
    ar_by_id = {c["id"]: c for c in ar_data["cards"]}
    v2_list = v2_data["cards"] if isinstance(v2_data, dict) and "cards" in v2_data else v2_data
    v2_by_id = {c["id"]: c for c in v2_list}

    modified_barriers = []
    modified_monsters = []

    # ============================================================
    # PART 1: BALANCE ALL 200 BARRIERS UNIFORMLY BY ELEMENT & TIER
    # ============================================================
    barriers_by_elem = {}
    for c in en_cards:
        if c.get("cardType") == 0 and c.get("is_barrier"):
            barriers_by_elem.setdefault(c["element"], []).append(c)

    for elem, blist in sorted(barriers_by_elem.items()):
        blist.sort(key=lambda x: (int(x["tier_num"]), x["id"]))
        by_tier = {}
        for b in blist:
            by_tier.setdefault(int(b["tier_num"]), []).append(b)

        # 1a) T1: ensure EXACTLY 1 vanilla (0P+0A), 1 Hidden Stance (1P+AB), 2 Single-Passive (1P+0A)
        t1_non_ab = [b for b in by_tier[1] if len(b.get("active_skills") or []) == 0]
        t1_ab = [b for b in by_tier[1] if len(b.get("active_skills") or []) == 2]
        assert len(t1_ab) == 1 and len(t1_non_ab) == 3, f"{elem} T1 unexpected split"

        # Ensure T1 AB has 1 passive
        for b in t1_ab:
            ops = json.loads(b["v2_ops_json"])
            if len(b.get("passives") or []) == 0:
                p_en, p_ar, p_op = pick_new_barrier_passive(elem, set(), 0)
                b["passives"] = [p_en]
                ops["passives"] = [p_op]
                rebuild_en_fields(b, ops)
                sync_v2_card(v2_by_id[b["id"]], b, ops)
                if b["id"] in ar_by_id:
                    ar_by_id[b["id"]]["desc"] = p_ar + " | " + ar_by_id[b["id"]].get("desc", "")
                modified_barriers.append((b["id"], elem, "T1 AB: 0P->1P"))

        # Pick which T1 non-AB is the 1 Vanilla (prefer existing 0P, else highest-DEF one)
        existing_t1_van = [b for b in t1_non_ab if len(b.get("passives") or []) == 0]
        vanilla_pick = existing_t1_van[0] if existing_t1_van else max(t1_non_ab, key=lambda x: x["def"])

        for idx, b in enumerate(t1_non_ab):
            ops = json.loads(b["v2_ops_json"])
            p_cnt = len(b.get("passives") or [])
            if b["id"] == vanilla_pick["id"]:
                if p_cnt != 0:
                    b["passives"] = []
                    ops["passives"] = []
                    b["def"] = int(b["def"]) + 5
                    rebuild_en_fields(b, ops)
                    sync_v2_card(v2_by_id[b["id"]], b, ops)
                    if b["id"] in ar_by_id:
                        ar_by_id[b["id"]]["desc"] = f"حاجز {elem} دفاعي صلب بدون قدرات إضافية."
                    modified_barriers.append((b["id"], elem, f"T1: {p_cnt}P->0P (Vanilla +5 DEF)"))
            else:
                if p_cnt == 0:
                    p_en, p_ar, p_op = pick_new_barrier_passive(elem, set(), idx)
                    b["passives"] = [p_en]
                    ops["passives"] = [p_op]
                    rebuild_en_fields(b, ops)
                    sync_v2_card(v2_by_id[b["id"]], b, ops)
                    if b["id"] in ar_by_id:
                        ar_by_id[b["id"]]["desc"] = p_ar
                    modified_barriers.append((b["id"], elem, "T1: 0P->1P"))
                elif p_cnt > 1:
                    b["passives"] = b["passives"][:1]
                    ops["passives"] = ops["passives"][:1]
                    rebuild_en_fields(b, ops)
                    sync_v2_card(v2_by_id[b["id"]], b, ops)
                    modified_barriers.append((b["id"], elem, f"T1: {p_cnt}P->1P"))

        # 1b) T2..T5: every barrier has EXACTLY 1 passive (whether AB or non-AB)
        for t in (2, 3, 4, 5):
            for idx, b in enumerate(by_tier[t]):
                ops = json.loads(b["v2_ops_json"])
                p_cnt = len(b.get("passives") or [])
                is_ab = len(b.get("active_skills") or []) == 2
                if p_cnt == 0:
                    p_en, p_ar, p_op = pick_new_barrier_passive(elem, set(), t + idx)
                    b["passives"] = [p_en]
                    ops["passives"] = [p_op]
                    rebuild_en_fields(b, ops)
                    sync_v2_card(v2_by_id[b["id"]], b, ops)
                    if b["id"] in ar_by_id:
                        if is_ab:
                            ar_by_id[b["id"]]["desc"] = p_ar + " | " + ar_by_id[b["id"]].get("desc", "")
                        else:
                            ar_by_id[b["id"]]["desc"] = p_ar
                    modified_barriers.append((b["id"], elem, f"T{t}{' AB' if is_ab else ''}: 0P->1P"))
                elif p_cnt > 1:
                    b["passives"] = b["passives"][:1]
                    ops["passives"] = ops["passives"][:1]
                    b["def"] = int(b["def"]) + 4
                    rebuild_en_fields(b, ops)
                    sync_v2_card(v2_by_id[b["id"]], b, ops)
                    if b["id"] in ar_by_id:
                        ar_desc = ar_by_id[b["id"]].get("desc", "")
                        if "|" in ar_desc:
                            ar_by_id[b["id"]]["desc"] = ar_desc.split("|")[0].strip()
                    modified_barriers.append((b["id"], elem, f"T{t}: {p_cnt}P->1P (+4 DEF)"))

        # 1c) T6 & T7: every barrier has EXACTLY 2 passives (2P+0A)
        for t in (6, 7):
            for b in by_tier[t]:
                ops = json.loads(b["v2_ops_json"])
                p_cnt = len(b.get("passives") or [])
                if p_cnt < 2:
                    existing_kinds = {op["kind"] for op in ops.get("passives") or []}
                    while len(ops["passives"]) < 2:
                        p_en, p_ar, p_op = pick_new_barrier_passive(elem, existing_kinds, t + len(ops["passives"]))
                        existing_kinds.add(p_op["kind"])
                        b["passives"].append(p_en)
                        ops["passives"].append(p_op)
                        if b["id"] in ar_by_id:
                            old_ar = ar_by_id[b["id"]].get("desc", "").strip()
                            ar_by_id[b["id"]]["desc"] = (old_ar + " | " + p_ar) if old_ar else p_ar
                    rebuild_en_fields(b, ops)
                    sync_v2_card(v2_by_id[b["id"]], b, ops)
                    modified_barriers.append((b["id"], elem, f"T{t}: {p_cnt}P->2P"))

    # ============================================================
    # PART 2: BALANCE DESERT & WATER REGULAR MONSTERS (T2-T4)
    # ============================================================
    reg_monsters = [c for c in en_cards if c.get("cardType") == 0 and not c.get("is_barrier") and c["id"] <= 1470]

    # Plan per element:
    # - Desert: convert 6 excess 1P+0A (2 T2, 2 T3, 2 T4) -> 0P+1A, and 4 excess 2P+0A (2 T2, 1 T3, 1 T4) -> 1P+1A
    # - Water:  convert 6 excess 1P+0A (2 T2, 2 T3, 2 T4) -> 0P+1A, and 4 excess 2P+0A (1 T2, 1 T3, 2 T4) -> 1P+1A
    # Note: Water T4 only has 2 of 1P+0A, so for Water we take (2 T2, 2 T3, 1 T4 of 1P+0A + 1 T4 of 2P+0A -> 0P+1A)
    plans = {
        "Desert": {
            "to_0p1a": [(2, 1, 2), (3, 1, 2), (4, 1, 2)],  # (tier, from_p, count)
            "to_1p1a": [(2, 2, 2), (3, 2, 1), (4, 2, 1)],
            "pool": DESERT_ACTIVES_BY_TIER,
        },
        "Water": {
            "to_0p1a": [(2, 1, 2), (3, 1, 2), (4, 1, 1), (4, 2, 1)],
            "to_1p1a": [(2, 2, 1), (3, 2, 1), (4, 2, 2)],
            "pool": WATER_ACTIVES_BY_TIER,
        },
    }

    for elem, cfg in plans.items():
        pool_by_tier = cfg["pool"]
        used_ids = set()
        skill_cursor = {2: 0, 3: 0, 4: 0}

        for mode_key, target_p in (("to_0p1a", 0), ("to_1p1a", 1)):
            for tier, from_p, count in cfg[mode_key]:
                cands = [
                    m for m in reg_monsters
                    if m["element"] == elem
                    and int(m["tier_num"]) == tier
                    and len(m.get("passives") or []) == from_p
                    and len(m.get("active_skills") or []) == 0
                    and m["id"] not in used_ids
                ]
                assert len(cands) >= count, f"Not enough candidates for {elem} T{tier} {from_p}P+0A (need {count}, have {len(cands)})"
                for m in cands[:count]:
                    used_ids.add(m["id"])
                    ops = json.loads(m["v2_ops_json"])
                    t_pool = pool_by_tier[tier]
                    a_en, a_ar, a_op = t_pool[skill_cursor[tier] % len(t_pool)]
                    skill_cursor[tier] += 1

                    if target_p == 0:
                        m["passives"] = []
                        ops["passives"] = []
                    else:
                        m["passives"] = m["passives"][:1]
                        ops["passives"] = ops["passives"][:1]

                    m["active_skills"] = [a_en]
                    ops["actives"] = [copy.deepcopy(a_op)]
                    rebuild_en_fields(m, ops)
                    sync_v2_card(v2_by_id[m["id"]], m, ops)

                    if m["id"] in ar_by_id:
                        if target_p == 0:
                            ar_by_id[m["id"]]["desc"] = f"مهارة نشطة: {a_ar}"
                        else:
                            old_ar = ar_by_id[m["id"]].get("desc", "").split("|")[0].strip()
                            ar_by_id[m["id"]]["desc"] = f"{old_ar} | مهارة نشطة: {a_ar}" if old_ar else f"مهارة نشطة: {a_ar}"

                    modified_monsters.append((m["id"], elem, f"T{tier}: {from_p}P+0A -> {target_p}P+1A ({a_op['kind']})"))

    # Save all 3 files atomically
    with open(EN_PATH, "w", encoding="utf-8") as f:
        json.dump(en_data, f, ensure_ascii=False, indent=2)
    with open(AR_PATH, "w", encoding="utf-8") as f:
        json.dump(ar_data, f, ensure_ascii=False, indent=2)
    with open(V2_PATH, "w", encoding="utf-8") as f:
        json.dump(v2_data, f, ensure_ascii=False, indent=2)

    print(f"Modified Barriers: {len(modified_barriers)}")
    print(f"Modified Desert/Water Monsters: {len(modified_monsters)}")
    for m in modified_monsters:
        print("  MON:", m)

    # Final Verification Audit
    print("\n=== POST-BALANCE AUDIT: BARRIERS BY ELEMENT ===")
    for elem in sorted(barriers_by_elem.keys()):
        cnt = Counter((len(b.get("passives") or []), len(b.get("active_skills") or [])) for b in barriers_by_elem[elem])
        assert cnt == {(0, 0): 1, (1, 0): 14, (2, 0): 2, (1, 2): 3}, f"{elem} barrier mismatch: {cnt}"
        print(f"  {elem:8s}: 0P+0A={cnt[(0,0)]}, 1P+0A={cnt[(1,0)]}, 2P+0A={cnt[(2,0)]}, 1P+AB={cnt[(1,2)]} [EXACT!]")

    print("\n=== POST-BALANCE AUDIT: DESERT & WATER MONSTERS ===")
    for elem in ("Desert", "Water"):
        grp = [m for m in reg_monsters if m["element"] == elem]
        cnt = Counter((len(m.get("passives") or []), len(m.get("active_skills") or [])) for m in grp)
        print(f"  {elem:8s} (80): " + ", ".join(f"{p}P+{a}A:{v}" for (p, a), v in sorted(cnt.items())))

    # Verify Hidden Stance total == 100 exact
    ab_total = sum(1 for c in en_cards if c.get("cardType") == 0 and any("arm_stance" in str(op.get("kind", "")) for op in json.loads(c.get("v2_ops_json") or "{}").get("actives") or []))
    print(f"\nTotal Hidden Stance A/B cards in game: {ab_total} (must be 100)")
    assert ab_total == 100, f"Hidden stance count drifted to {ab_total}!"
    print("ALL AUDITS PASSED 100%!")


if __name__ == "__main__":
    main()
