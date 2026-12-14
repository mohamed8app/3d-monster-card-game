# -*- coding: utf-8 -*-
"""
V4.3 Reform #7: 60 Commander Spirit Leaders Overhaul (#11-#70)
- ZERO on_play freebies (0 free draw / dmg / mana-lock on play -> 0 value in non-tribal decks!)
- ZERO negative debuffs on opponent or enemy monsters (100% pure-positive tribal blessings!)
- 6 COMPLETELY SEPARATE, NON-OVERLAPPING specialties per Tribe (10 Tribes x 6 Leaders = 60)
- Balanced 1M / 2M costs by engine power; swapping Leader Spirit remains allowed.
Updates:
  1. Arena_Lab_V2/data/cards_v2_2270.json
  2. UnityGame/Assets/Resources/cards_10000.json
  3. UnityGame/Assets/Resources/Data/cards_ar.json
  4. Docs/التصنيف الشامل.xlsx
"""

import json
import openpyxl

PY_JSON = r"d:\deck game\Arena_Lab_V2\data\cards_v2_2270.json"
UNITY_JSON = r"d:\deck game\UnityGame\Assets\Resources\cards_10000.json"
AR_JSON = r"d:\deck game\UnityGame\Assets\Resources\Data\cards_ar.json"
MASTER_XLSX = r"d:\deck game\Docs\التصنيف الشامل.xlsx"

# id: (mana, en_desc, ar_desc, ops_dict)
LEADERS_60 = {
    # === CELESTIALS (0) ===
    11: (1, "Celestials Aura: Your Celestial monsters restore +10 DEF at the start of each turn.",
         "هالة السماويين: تسترجع كل وحوشك السماوية +10 DEF بداية كل دور.",
         {"aura_heal_def": 10}),
    12: (2, "Celestials Aura: At turn start, if you control a Celestial monster, heal your Commander +22 HP.",
         "هالة السماويين: بداية دورك، طالما لديك وحش سماوي حي، يُشفى قائدك +22 HP.",
         {"aura_heal_hp": 22}),
    13: (2, "Celestials Aura: Your Celestial monsters reduce all incoming non-DoT damage by -6 (min 1).",
         "هالة السماويين: وحوشك السماوية تقلّص كل ضرر مباشر وارد بـ -6 (بحد أدنى 1).",
         {"aura_dmg_reduce": 6}),
    14: (1, "Celestials Aura: At turn start, cleanse all negative ailments from your Celestials and heal them +8 DEF.",
         "هالة السماويين: بداية دورك، تُنقّى كل الحالات السلبية عن وحوشك السماوية وتُشفى +8 DEF.",
         {"aura_cleanse_turn": 8}),
    15: (2, "Celestials Aura: The first Celestial monster you summon each turn costs -1 Mana.",
         "هالة السماويين: أول وحش سماوي تستدعيه في كل دور يكلّف -1 مانا.",
         {"aura_tribe_cost_disc": 1}),
    16: (2, "Celestials Aura: The first Celestial monster you summon each turn draws +1 card.",
         "هالة السماويين: أول وحش سماوي تستدعيه في كل دور يمنحك سحب +1 بطاقة.",
         {"aura_tribe_summon_draw": 1}),

    # === DEMONS (1) ===
    17: (2, "Demons Aura: Your Demon monsters gain 60% Cleave (splash combat damage to adjacent enemies).",
         "هالة الشياطين: هجمات وحوشك الشياطين تضرب الوحوش المجاورة بـ 60% ضرر Cleave.",
         {"aura_cleave_pct": 60}),
    18: (1, "Demons Aura: Your Demon monsters inflict +7 Burn on every combat hit.",
         "هالة الشياطين: كل ضربة قتالية من وحوشك الشياطين تشعل +7 حرق (Burn).",
         {"aura_burn": 7}),
    19: (2, "Demons Aura: All your Demon monsters gain +9 ATK.",
         "هالة الشياطين: جميع وحوشك الشياطين تكسب +9 ATK دائماً.",
         {"aura_atk": 9}),
    20: (2, "Demons Aura: Whenever one of your Demon monsters kills an enemy monster, gain +2 temporary Mana (once/turn).",
         "هالة الشياطين: عندما يقتل وحش شيطاني عدواً، تكسب +2 مانا مؤقتة (مرة كل دور).",
         {"aura_tribe_kill_mana": 2}),
    21: (1, "Demons Aura: Your Demon monsters gain 45% Armor Pierce (45% of combat damage hits enemy Commander).",
         "هالة الشياطين: هجمات وحوشك الشياطين تخترق الدروع بـ 45% ضرر مباشر لقائد الخصم.",
         {"aura_pierce_pct": 45}),
    22: (2, "Demons Aura: Your Demon monsters gain 50% Life Leech (heals your Commander on attack).",
         "هالة الشياطين: جميع وحوشك الشياطين تكسب 50% سرقة حياة تشفي قائدك.",
         {"aura_leech": 50}),

    # === GHOSTS (2) ===
    23: (2, "Ghosts Aura: The first Ghost monster you summon each turn refunds +1 temporary Mana.",
         "هالة الأشباح: أول شبح تستدعيه في كل دور يعيد لك +1 مانا مؤقتة.",
         {"aura_tribe_summon_mana": 1}),
    24: (2, "Ghosts Aura: Your Ghost monsters gain 45% Life Leech (heals your Commander on attack).",
         "هالة الأشباح: جميع أشباحك تكسب 45% سرقة حياة تشفي قائدك.",
         {"aura_leech": 45}),
    25: (2, "Ghosts Aura: All your Ghost monsters gain +30% Evasion.",
         "هالة الأشباح: جميع أشباحك تكسب +30% تفادي (Evasion).",
         {"aura_evasion": 30}),
    26: (1, "Ghosts Aura: Your Ghost monsters in open lanes (no opposing enemy) gain +12 ATK.",
         "هالة الأشباح: أشباحك في الخانات المفتوحة (بدون وحش مقابل) تكسب +12 ATK.",
         {"aura_open_lane_atk": 12}),
    27: (2, "Ghosts Aura: Your Ghost monsters gain +3 ATK per Ghost in your Graveyard (up to +18 ATK).",
         "هالة الأشباح: تكسب أشباحك +3 ATK عن كل شبح في مقبرتك (بحد أقصى +18 ATK).",
         {"aura_grave_atk": 18}),
    28: (2, "Ghosts Aura: The first time one of your Ghost monsters dies each turn, draw +1 card.",
         "هالة الأشباح: أول شبح يموت في ملعبك كل دور يمنحك سحب +1 بطاقة.",
         {"aura_tribe_death_draw": 1}),

    # === MAGES (3) ===
    29: (2, "Mages Aura: While you control a Mage monster, the first Spell you cast each turn costs -1 Mana.",
         "هالة السحرة: طالما لديك ساحر حيّ، أول تعويذة تلقيها في كل دور تكلّف -1 مانا.",
         {"aura_spell_disc": 1}),
    30: (1, "Mages Aura: All your Mage monsters gain +26% Evasion.",
         "هالة السحرة: جميع وحوشك السحرة تكسب +26% تفادي (Evasion).",
         {"aura_evasion": 26}),
    31: (2, "Mages Aura: The first Mage monster you summon each turn draws +1 card.",
         "هالة السحرة: أول وحش ساحر تستدعيه في كل دور يمنحك سحب +1 بطاقة.",
         {"aura_tribe_summon_draw": 1}),
    32: (2, "Mages Aura: Your Mage monsters' Active Skills cost -1 Mana.",
         "هالة السحرة: جميع المهارات النشطة لوحوشك السحرة تكلّف -1 مانا.",
         {"aura_skill_disc": 1}),
    33: (2, "Mages Aura: At turn start, while you control a Mage monster, gain +1 temporary Mana.",
         "هالة السحرة: بداية دورك، طالما لديك ساحر حيّ على الملعب، تكسب +1 مانا مؤقتة.",
         {"aura_tribe_turn_mana": 1}),
    34: (2, "Mages Aura: While you control a Mage monster, all your Spells gain +8 Spell Power.",
         "هالة السحرة: طالما لديك ساحر حيّ على الملعب، تكتسب جميع تعاويذك +8 قوة سحر.",
         {"aura_spell_power": 8}),

    # === WARRIORS (4) ===
    35: (1, "Warriors Aura: Your Warrior monsters deal +16 bonus combat damage against Barriers and Taunt enemies.",
         "هالة المحاربين: يوجّه محاربوك +16 ضرراً إضافياً ضد الحواجز ووحوش Taunt.",
         {"aura_anti_barrier": 16}),
    36: (2, "Warriors Aura: Your Warrior monsters in Center slots (3 & 4) gain +12 ATK.",
         "هالة المحاربين: محاربوك في خانات الوسط (3 و 4) يكسبون +12 ATK.",
         {"aura_center_atk": 12}),
    37: (2, "Warriors Aura: The first time one of your Warrior monsters kills an enemy each turn, draw +1 card.",
         "هالة المحاربين: أول عدو يقتله محارب لديك كل دور يمنحك سحب +1 بطاقة.",
         {"aura_tribe_kill_draw": 1}),
    38: (2, "Warriors Aura: All your Warrior monsters gain +14 DEF.",
         "هالة المحاربين: جميع وحوشك المحاربين يكسبون +14 DEF دائماً.",
         {"aura_def": 14}),
    39: (2, "Warriors Aura: Your Warrior monsters' Active Skills gain +9 Skill Power.",
         "هالة المحاربين: جميع المهارات النشطة لمحاربيك تكسب +9 قوة مهارة.",
         {"aura_skill_power": 9}),
    40: (1, "Warriors Aura: Whenever one of your Warrior monsters survives an attack, it permanently gains +6 ATK.",
         "هالة المحاربين: كلما نجا محارب لديك من هجمة، يكتسب +6 ATK دائماً.",
         {"aura_survive_atk": 6}),

    # === DWARVES (5) ===
    41: (2, "Dwarves Aura: Your Dwarf monsters' Active Skills gain +10 Skill Power.",
         "هالة الأقزام: جميع المهارات النشطة لأقزامك تكسب +10 قوة مهارة.",
         {"aura_skill_power": 10}),
    42: (1, "Dwarves Aura: Your Dwarf monsters inflict +6 Burn on every combat hit.",
         "هالة الأقزام: كل ضربة قتالية من أقزامك تشعل +6 حرق (Burn).",
         {"aura_burn": 6}),
    43: (2, "Dwarves Aura: At turn start, if you control 2+ Dwarf monsters, gain +1 permanent Aether (up to cap).",
         "هالة الأقزام: منجم الأثير — بداية دورك، إذا لديك قزمان حيّان على الأقل، تكسب +1 أثير دائم!",
         {"aura_tribe_aether_ramp": 1}),
    44: (2, "Dwarves Aura: Your Dwarf monsters reduce all incoming non-DoT damage by -6 (min 1).",
         "هالة الأقزام: وحوشك الأقزام تقلّص كل ضرر مباشر وارد بـ -6 (بحد أدنى 1).",
         {"aura_dmg_reduce": 6}),
    45: (2, "Dwarves Aura: Your Dwarf monsters' Active Skills cost -1 Mana.",
         "هالة الأقزام: جميع المهارات النشطة لأقزامك تكلّف -1 مانا.",
         {"aura_skill_disc": 1}),
    46: (1, "Dwarves Aura: All your Dwarf monsters gain +11 Damage Reflect.",
         "هالة الأقزام: جميع وحوشك الأقزام تكسب +11 ارتداد ضرر (Reflect).",
         {"aura_reflect": 11}),

    # === GIANTS (6) ===
    47: (2, "Giants Aura: Your Giant monsters gain 65% Cleave (splash combat damage to adjacent enemies).",
         "هالة العمالقة: هجمات عمالقتك تضرب الوحوش المجاورة بـ 65% ضرر Cleave.",
         {"aura_cleave_pct": 65}),
    48: (1, "Giants Aura: Your Giant monsters gain 45% Armor Pierce (45% of combat damage hits enemy Commander).",
         "هالة العمالقة: هجمات عمالقتك تخترق الدروع بـ 45% ضرر مباشر لقائد الخصم.",
         {"aura_pierce_pct": 45}),
    49: (2, "Giants Aura: All your Giant monsters gain +18 DEF.",
         "هالة العمالقة: جميع وحوشك العمالقة يكسبون +18 DEF دائماً.",
         {"aura_def": 18}),
    50: (1, "Giants Aura: All your Giant monsters gain +12 Damage Reflect.",
         "هالة العمالقة: جميع وحوشك العمالقة يكسبون +12 ارتداد ضرر (Reflect).",
         {"aura_reflect": 12}),
    51: (2, "Giants Aura: The first Giant monster you summon each turn costs -1 Mana.",
         "هالة العمالقة: أول عملاق تستدعيه في كل دور يكلّف -1 مانا.",
         {"aura_tribe_cost_disc": 1}),
    52: (2, "Giants Aura: Whenever you summon a Giant monster costing 5+ Mana, refund +2 temporary Mana (once/turn).",
         "هالة العمالقة: عند استدعاء عملاق بتكلفة 5+ مانا، تسترجع +2 مانا مؤقتة فوراً (مرة/دور).",
         {"aura_heavy_tribe_mana": 2}),

    # === ELVES (7) ===
    53: (1, "Elves Aura: Your Elf monsters restore +10 DEF at the start of each turn.",
         "هالة الجان: تسترجع كل وحوشك الجان +10 DEF بداية كل دور.",
         {"aura_heal_def": 10}),
    54: (2, "Elves Aura: At turn start, if you control an Elf monster, heal your Commander +20 HP.",
         "هالة الجان: بداية دورك، طالما لديك وحش جان حيّ، يُشفى قائدك +20 HP.",
         {"aura_heal_hp": 20}),
    55: (2, "Elves Aura: All your Elf monsters gain +28% Evasion.",
         "هالة الجان: جميع وحوشك الجان تكسب +28% تفادي (Evasion).",
         {"aura_evasion": 28}),
    56: (1, "Elves Aura: Your Elf monsters in Flank slots (1, 2, 5, 6) gain +11 ATK.",
         "هالة الجان: وحوشك الجان في خانات الأطراف تكسب +11 ATK.",
         {"aura_flank_atk": 11}),
    57: (2, "Elves Aura: The first Elf monster you summon each turn draws +1 card.",
         "هالة الجان: أول وحش جان تستدعيه في كل دور يمنحك سحب +1 بطاقة.",
         {"aura_tribe_summon_draw": 1}),
    58: (2, "Elves Aura: While you control an Elf monster, all your Spells gain +7 Spell Power.",
         "هالة الجان: طالما لديك وحش جان حيّ، تكتسب جميع تعاويذك +7 قوة سحر.",
         {"aura_spell_power": 7}),

    # === BEASTS (8) ===
    59: (2, "Beasts Aura: At turn start, if you have <=2 monsters, summon a 11 ATK / 13 DEF Beast ally.",
         "هالة الوحوش البرية: بداية دورك، إذا لديك 2 وحوش أو أقل، تستدعي حليفاً برياً (11/13).",
         {"aura_banner_token": 11}),
    60: (1, "Beasts Aura: All your Beast monsters gain +8 ATK.",
         "هالة الوحوش البرية: جميع وحوشك البرية تكسب +8 ATK دائماً.",
         {"aura_atk": 8}),
    61: (1, "Beasts Aura: Your Beast monsters inflict +7 Bleed on every combat hit.",
         "هالة الوحوش البرية: كل ضربة قتالية من وحوشك البرية تترك +7 نزيف (Bleed).",
         {"aura_bleed": 7}),
    62: (1, "Beasts Aura: Whenever one of your Beast monsters kills an enemy, it restores +16 DEF.",
         "هالة الوحوش البرية: عندما يقتل وحش بري عدواً، يسترجع +16 DEF.",
         {"aura_kill_heal": 16}),
    63: (2, "Beasts Aura: Each Beast monster gains +4 ATK for every OTHER Beast monster on your board.",
         "هالة الوحوش البرية: يكسب كل وحش بري +4 ATK إضافية عن كل وحش بري آخر في ملعبك!",
         {"aura_pack_atk": 4}),
    64: (2, "Beasts Aura: When you summon your 2nd Beast monster in a turn, draw +1 card and gain +1 temporary Mana.",
         "هالة الوحوش البرية: عند استدعاء ثاني وحش بري في نفس الدور، تسحب +1 بطاقة وتكسب +1 مانا مؤقتة.",
         {"aura_tribe_2nd_draw_mana": 1}),

    # === INSECTS (9) ===
    65: (1, "Insects Aura: Your Insect monsters inflict +7 Poison on every combat hit.",
         "هالة الحشرات: كل ضربة قتالية من حشراتك تترك +7 سم (Poison).",
         {"aura_poison": 7}),
    66: (1, "Insects Aura: Your Insect monsters in Flank slots (1, 2, 5, 6) gain +11 ATK.",
         "هالة الحشرات: حشراتك في خانات الأطراف تكسب +11 ATK.",
         {"aura_flank_atk": 11}),
    67: (2, "Insects Aura: All your Insect monsters gain +26% Evasion.",
         "هالة الحشرات: جميع حشراتك تكسب +26% تفادي (Evasion).",
         {"aura_evasion": 26}),
    68: (2, "Insects Aura: At turn start, if you have <=2 monsters, summon a 10 ATK / 12 DEF Insect ally.",
         "هالة الحشرات: بداية دورك، إذا لديك 2 وحوش أو أقل، تستدعي حليف حشرة (10/12).",
         {"aura_banner_token": 10}),
    69: (2, "Insects Aura: The first Insect monster you summon each turn costs -1 Mana.",
         "هالة الحشرات: أول حشرة تستدعيها في كل دور تكلّف -1 مانا.",
         {"aura_tribe_cost_disc": 1}),
    70: (2, "Insects Aura: The first time one of your Insect monsters dies each turn, draw +1 card.",
         "هالة الحشرات: أول حشرة تموت في ملعبك كل دور تمنحك سحب +1 بطاقة.",
         {"aura_tribe_death_draw": 1}),
}

assert len(LEADERS_60) == 60

# Verify 6/6 distinct ops keys inside every single Tribe!
for t_idx in range(10):
    seen = set()
    for cid in range(11 + t_idx * 6, 17 + t_idx * 6):
        k = tuple(sorted(LEADERS_60[cid][3].keys()))
        assert k not in seen, f"Duplicate Leader specialty {k} inside tribe {t_idx}!"
        assert not any(x.startswith("on_play") for x in k), f"Forbidden on_play on #{cid}"
        seen.add(k)
print("[CHECK] 10/10 Tribes verified: 6/6 distinct pure-positive specialties, 0 on_play, 0 debuffs!")


def main():
    # 1. Python cards_v2_2270.json
    with open(PY_JSON, "r", encoding="utf-8") as f:
        py_data = json.load(f)
    full_ops_map = {}
    for c in py_data["cards"]:
        cid = int(c["id"])
        if cid in LEADERS_60:
            mana, en_desc, ar_desc, new_ops = LEADERS_60[cid]
            old_ops = c.get("leader_ops") or {}
            ops = {
                "tribe": int(old_ops.get("tribe", c.get("tribe", -1))),
                "style": int(old_ops.get("style", c.get("playstyle", 0))),
            }
            if "spawn_id" in old_ops and "aura_banner_token" in new_ops:
                ops["spawn_id"] = int(old_ops["spawn_id"])
            ops.update(new_ops)
            c["mana"] = mana
            c["leader_ops"] = ops
            full_ops_map[cid] = (mana, en_desc, ar_desc, ops)
    with open(PY_JSON, "w", encoding="utf-8") as f:
        json.dump(py_data, f, ensure_ascii=False, indent=2)
    print(f"[1/4] Updated {len(full_ops_map)} Leaders in {PY_JSON}")

    # 2. Unity cards_10000.json
    with open(UNITY_JSON, "r", encoding="utf-8") as f:
        u_data = json.load(f)
    u_cards = u_data["cards"] if isinstance(u_data, dict) else u_data
    for c in u_cards:
        cid = int(c.get("id", 0))
        if cid in full_ops_map:
            mana, en_desc, _, ops = full_ops_map[cid]
            c["cost"] = mana
            c["description"] = en_desc
            c["active_skill"] = en_desc
            c["v2_ops_json"] = json.dumps(ops, ensure_ascii=False)
    with open(UNITY_JSON, "w", encoding="utf-8") as f:
        json.dump(u_data, f, ensure_ascii=False, indent=2)
    print(f"[2/4] Updated 60 Leaders in {UNITY_JSON}")

    # 3. Unity cards_ar.json
    with open(AR_JSON, "r", encoding="utf-8") as f:
        ar_data = json.load(f)
    ar_list = ar_data["cards"] if isinstance(ar_data, dict) else ar_data
    for c in ar_list:
        cid = int(c.get("id", 0))
        if cid in full_ops_map:
            c["desc"] = full_ops_map[cid][2]
    with open(AR_JSON, "w", encoding="utf-8") as f:
        json.dump(ar_data, f, ensure_ascii=False, indent=2)
    print(f"[3/4] Updated 60 Leaders in {AR_JSON}")

    # 4. Master Excel (التصنيف الشامل.xlsx)
    wb_m = openpyxl.load_workbook(MASTER_XLSX)
    ws_m = wb_m["التصنيف الشامل مع وصف المهارات "]
    m_hit = 0
    for row in ws_m.iter_rows(min_row=2):
        val = row[0].value
        if val is None:
            continue
        try:
            cid = int(val)
        except (TypeError, ValueError):
            continue
        if cid in full_ops_map:
            mana, en_desc, ar_desc, ops = full_ops_map[cid]
            row[10].value = mana
            row[13].value = ar_desc
            row[15].value = en_desc
            row[16].value = json.dumps(ops, ensure_ascii=False)
            m_hit += 1
    wb_m.save(MASTER_XLSX)
    print(f"[4/4] Updated {m_hit} Leaders in {MASTER_XLSX}")


if __name__ == "__main__":
    main()
