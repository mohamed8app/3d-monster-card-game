# -*- coding: utf-8 -*-
"""
V4.3 Reform #13 (Final Innovative Overhaul):
- Option A Structural Law: Sacred Irreversible Oath (NO overwriting an active Covenant; Altar locks until shattered by Betrayal!).
- 55 Rare, Zero-Filler Covenant Laws (27 Cross-Axis Distortions + 28 Grounded Global Arena Laws):
  ZERO boring +ATK/+DEF/+Evasion filler, ZERO Haste, ZERO fun-breaking chaos!
Updates:
  1. Docs/خطة_إصلاحات_التوازن_الشاملة.xlsx (sheet 'العهود المتروكة والضعيفة')
  2. Arena_Lab_V2/data/cards_v2_2270.json
  3. UnityGame/Assets/Resources/cards_10000.json
  4. UnityGame/Assets/Resources/Data/cards_ar.json
  5. Docs/التصنيف الشامل.xlsx
"""

import json
import openpyxl

PLAN_XLSX = r"d:\deck game\Docs\خطة_إصلاحات_التوازن_الشاملة.xlsx"
MASTER_XLSX = r"d:\deck game\Docs\التصنيف الشامل.xlsx"
PY_JSON = r"d:\deck game\Arena_Lab_V2\data\cards_v2_2270.json"
UNITY_JSON = r"d:\deck game\UnityGame\Assets\Resources\cards_10000.json"
AR_JSON = r"d:\deck game\UnityGame\Assets\Resources\Data\cards_ar.json"

COVENANT_SAFE_DEFAULTS = {
    "max_plays_turn": 99,
    "max_summons_turn": 99,
    "ban_hand_monster_ge": 99,
    "max_board_self": 6,
    "max_hand_self": 7,
}

# 55 Innovative, Zero-Filler Covenant Designs (27 Cross-Axis + 28 Grounded Global Arena Laws)
# Each tuple: (mana, ar_desc, en_desc, ops_dict)
INNOVATIVE_55 = [
    # --- SCHOOL 1: 12 Cross-Axis Distortions (27 cards) ---
    # 1. Armor Fracture (User's signature idea!)
    (1,
     "【عهد كسر الدروع — 1 مانا】 قيدك: كل وحش تستدعيه يفقد 18% من هجومه (ATK) ⟷ المقابل: كل وحش يستدعيه الخصم يفقد 22% من دفاعه (DEF).",
     "Armor Fracture Oath (1 Mana): Your summoned monsters enter with -18% ATK || Law: Enemy summoned monsters enter with -22% DEF.",
     {"self_summon_atk_pct_cut": 18, "opp_summon_def_pct_cut": 22}),
    (2,
     "【عهد تفتيت الحصون — 2 مانا】 قيدك: كل وحش تستدعيه يفقد 20% من هجومه (ATK) ⟷ المقابل: كل وحش يستدعيه الخصم يفقد 28% من دفاعه (DEF).",
     "Citadel Ruin Oath (2 Mana): Your summoned monsters enter with -20% ATK || Law: Enemy summoned monsters enter with -28% DEF.",
     {"self_summon_atk_pct_cut": 20, "opp_summon_def_pct_cut": 28}),

    # 2. Fragile Mirror (Tactical inverse!)
    (1,
     "【عهد الهشاشة القاتلة — 1 مانا】 قيدك: كل وحش تستدعيه يفقد 22% من دفاعه (DEF) ⟷ المقابل: كل وحش يستدعيه الخصم يفقد 18% من هجومه (ATK).",
     "Fragile Mirror Oath (1 Mana): Your summoned monsters enter with -22% DEF || Law: Enemy summoned monsters enter with -18% ATK.",
     {"self_summon_def_pct_cut": 22, "opp_summon_atk_pct_cut": 18}),
    (2,
     "【عهد نزع الأنياب — 2 مانا】 قيدك: كل وحش تستدعيه يفقد 28% من دفاعه (DEF) ⟷ المقابل: كل وحش يستدعيه الخصم يفقد 24% من هجومه (ATK).",
     "Defang Mirror Oath (2 Mana): Your summoned monsters enter with -28% DEF || Law: Enemy summoned monsters enter with -24% ATK.",
     {"self_summon_def_pct_cut": 28, "opp_summon_atk_pct_cut": 24}),

    # 3. Spell Blood vs Summon Blood
    (1,
     "【عهد نزيف السحر والاستدعاء — 1 مانا】 قيدك: كل تعويذة تلقيها تخصم منك 14 HP ⟷ المقابل: كل وحش يستدعيه الخصم يخصم منه 10 HP.",
     "Spell vs Flesh Oath (1 Mana): Each Spell you cast costs you 14 HP || Law: Each monster opponent summons deals 10 HP damage to them.",
     {"self_hp_extra_spell_dmg": 14, "opp_summon_hp_dmg": 10}),
    (2,
     "【عهد ضريبة اللحم والسحر — 2 مانا】 قيدك: كل تعويذة تلقيها تخصم منك 18 HP ⟷ المقابل: كل وحش يستدعيه الخصم يخصم منه 15 HP.",
     "Blood Tithe Oath (2 Mana): Each Spell you cast costs you 18 HP || Law: Each monster opponent summons deals 15 HP damage to them.",
     {"self_hp_extra_spell_dmg": 18, "opp_summon_hp_dmg": 15}),

    # 4. Spell Tax vs Heavy Titan Weight
    (1,
     "【عهد ثقل العمالقة — 1 مانا】 قيدك: كل تعاويذك تكلّف +1 مانا إضافية ⟷ المقابل: وحوش الخصم (5+ مانا) تدخل الملعب بـ -20% DEF.",
     "Titan Gravity Oath (1 Mana): Your Spells cost +1 Mana || Law: Enemy monsters costing 5+ Mana enter with -20% DEF.",
     {"spell_tax_all": 1, "opp_heavy_cost_ge": 5, "opp_heavy_def_pct_cut": 20}),
    (2,
     "【عهد سحق الجبابرة — 2 مانا】 قيدك: كل تعاويذك تكلّف +1 مانا إضافية ⟷ المقابل: وحوش الخصم (4+ مانا) تدخل الملعب بـ -25% DEF.",
     "Colossus Crush Oath (2 Mana): Your Spells cost +1 Mana || Law: Enemy monsters costing 4+ Mana enter with -25% DEF.",
     {"spell_tax_all": 1, "opp_heavy_cost_ge": 4, "opp_heavy_def_pct_cut": 25}),

    # 5. Skill Mana Tax vs Enemy Skill Blood Tax
    (1,
     "【عهد كسر المهارات — 1 مانا】 قيدك: مهارات وحوشك النشطة تكلّف +1 مانا إضافية ⟷ المقابل: كل مهارة نشطة للخصم تخصم من قائده 14 HP.",
     "Skill Fracture Oath (1 Mana): Your monsters' Active Skills cost +1 Mana || Law: Each enemy Active Skill deals 14 damage to their Commander.",
     {"self_skill_tax": 1, "opp_skill_self_dmg": 14}),
    (2,
     "【عهد نزيف القدرات — 2 مانا】 قيدك: مهارات وحوشك النشطة تكلّف +1 مانا إضافية ⟷ المقابل: كل مهارة نشطة للخصم تخصم من قائده 20 HP.",
     "Power Bleed Oath (2 Mana): Your monsters' Active Skills cost +1 Mana || Law: Each enemy Active Skill deals 20 damage to their Commander.",
     {"self_skill_tax": 1, "opp_skill_self_dmg": 20}),

    # 6. Exposed Arcana (No Face Spells vs Strip Spell Immunity + Spell Vuln)
    (1,
     "【عهد السحر المكشوف — 1 مانا】 قيدك: تعاويذك لا تضرب قائد الخصم مباشرة ⟷ المقابل: وحوش الخصم تفقد المناعة ضد التعاويذ وتتلقى +25% ضرراً من التعاويذ.",
     "Exposed Arcana Oath (1 Mana): Your Spells cannot hit enemy Commander directly || Law: Enemy monsters lose Spell Immunity and take +25% Spell damage.",
     {"ban_face_spell": True, "opp_spell_vuln_pct": 25}),
    (2,
     "【عهد اختراق الحصن السحري — 2 مانا】 قيدك: تعاويذك لا تضرب قائد الخصم مباشرة ⟷ المقابل: وحوش الخصم تفقد المناعة ضد التعاويذ وتتلقى +35% ضرراً من التعاويذ.",
     "Arcane Pierce Oath (2 Mana): Your Spells cannot hit enemy Commander directly || Law: Enemy monsters lose Spell Immunity and take +35% Spell damage.",
     {"ban_face_spell": True, "opp_spell_vuln_pct": 35}),

    # 7. Wound Corrosion & Absolute Drought (3 cards)
    (1,
     "【عهد تآكل الجراح — 1 مانا】 قيدك: يُمنع الشفاء تماماً عن قائدك ⟷ المقابل: كل ضربة من وحوشك تقتطع -3 من الحد الأقصى لدفاع وحش الخصم للأبد.",
     "Wound Corrosion Oath (1 Mana): Your Commander cannot heal || Law: Your monsters' combat hits permanently corrode -3 Max DEF from enemies.",
     {"ban_self_heal": True, "rew_corrode_max_def": 3}),
    (2,
     "【عهد الندبة الأبدية — 2 مانا】 قيدك: يُمنع الشفاء تماماً عن قائدك ⟷ المقابل: كل ضربة من وحوشك تقتطع -5 من الحد الأقصى لدفاع وحش الخصم للأبد.",
     "Eternal Scar Oath (2 Mana): Your Commander cannot heal || Law: Your monsters' combat hits permanently corrode -5 Max DEF from enemies.",
     {"ban_self_heal": True, "rew_corrode_max_def": 5}),
    (1,
     "【عهد الجفاف المطلق — 1 مانا】 قانون عالمي عادل: يُمنع شفاء القائد تماماً على كلا اللاعبين بالتساوي طوال العهد.",
     "Absolute Drought Law (1 Mana): Commander healing is completely disabled for BOTH players equally.",
     {"both_no_heal": True}),

    # 8. Lane Restriction vs Strip Enemy Taunt & Evasion
    (1,
     "【عهد حراس القلب المكشوف — 1 مانا】 قيدك: لا تستدعي إلا في خانات الوسط (3 و 4) فقط ⟷ المقابل: تُلغى خاصيتا Taunt والتفادي (Evasion) عن وحوش الخصم.",
     "Center True-Sight Oath (1 Mana): You may only summon in Center slots (3 & 4) || Law: Enemy Taunt and Evasion are completely disabled.",
     {"center_only_summon": True, "opp_disable_taunt_evasion": True}),
    (2,
     "【عهد كماشة الكشف — 2 مانا】 قيدك: لا تستدعي إلا في الأطراف فقط (ممنوع الوسط) ⟷ المقابل: تُلغى خاصيتا Taunt والتفادي (Evasion) عن وحوش الخصم.",
     "Flank True-Sight Oath (2 Mana): You may only summon in Flank slots (no Center) || Law: Enemy Taunt and Evasion are completely disabled.",
     {"flanks_only_summon": True, "opp_disable_taunt_evasion": True}),

    # 9. Tactical Slowdown vs Disable Enemy Haste
    (1,
     "【عهد البطء التكتيكي — 1 مانا】 قيدك: وحوشك لا تفعّل مهاراتها النشطة في دور استدعائها ⟷ المقابل: تُلغى خاصية Haste عن وحوش الخصم (تدخل نائمة كالباقي).",
     "Tactical Stasis Oath (1 Mana): Your monsters cannot use Active Skills on the turn summoned || Law: Enemy Haste is disabled.",
     {"self_summon_skill_delay": True, "opp_disable_haste": True}),
    (2,
     "【عهد المبارزة الهادئة — 2 مانا】 قيدك: لا تستدعي إلا في خانة مقابلة لوحش للخصم (إن وُجدت) ⟷ المقابل: تُلغى خاصية Haste عن وحوش الخصم.",
     "Calm Duelist Oath (2 Mana): You must summon opposite an enemy monster when available || Law: Enemy Haste is disabled.",
     {"only_opposing_summon": True, "opp_disable_haste": True}),

    # 10. Hand Cap vs Enemy Summon Weaken
    (1,
     "【عهد اليد المشدودة — 1 مانا】 قيدك: حد يدك ينخفض إلى 5 بطاقات ⟷ المقابل: كل وحش يستدعيه الخصم يدخل بحالة إضعاف (-3 ATK).",
     "Tight Hand Oath (1 Mana): Your maximum hand size is reduced to 5 || Law: Enemy monsters enter Weakened (-3 ATK).",
     {"max_hand_self": 5, "opp_summon_weaken": 3}),
    (2,
     "【عهد الصوم الصارم — 2 مانا】 قيدك: حد يدك ينخفض إلى 4 بطاقات ⟷ المقابل: كل وحش يستدعيه الخصم يدخل بحالة إضعاف (-5 ATK).",
     "Ascetic Dread Oath (2 Mana): Your maximum hand size is reduced to 4 || Law: Enemy monsters enter Weakened (-5 ATK).",
     {"max_hand_self": 4, "opp_summon_weaken": 5}),

    # 11. Fragile Armor / Open Lane vs Overkill & Ignore Damage Reduce (3 cards)
    (1,
     "【عهد النصل القاطع — 1 مانا】 قيدك: كل وحش تستدعيه يدخل بـ -15% DEF ⟷ المقابل: وحوشك تتجاهل تقليص الضرر وتمرّر 35% من الضرر الفائض (Overkill) لقائد الخصم.",
     "Sunder Blade Oath (1 Mana): Your summoned monsters enter with -15% DEF || Law: Your attacks ignore Damage Reduction and deal 35% Overkill to enemy Commander.",
     {"self_summon_def_pct_cut": 15, "rew_overkill_pct": 35, "rew_ignore_dmg_reduce": True}),
    (2,
     "【عهد الرمح الخارق — 2 مانا】 قيدك: كل وحش تستدعيه يدخل بـ -20% DEF ⟷ المقابل: وحوشك تتجاهل تقليص الضرر وتمرّر 50% من الضرر الفائض (Overkill) لقائد الخصم.",
     "Piercing Lance Oath (2 Mana): Your summoned monsters enter with -20% DEF || Law: Your attacks ignore Damage Reduction and deal 50% Overkill to enemy Commander.",
     {"self_summon_def_pct_cut": 20, "rew_overkill_pct": 50, "rew_ignore_dmg_reduce": True}),
    (2,
     "【عهد الجناح الخارق — 2 مانا】 قيدك: لا تستدعي إلا في خانة مفتوحة (إن وُجدت) ⟷ المقابل: وحوشك تتجاهل تقليص الضرر وتمرّر 45% من الضرر الفائض لقائد الخصم.",
     "Open Lane Pierce Oath (2 Mana): You must summon in an open lane when available || Law: Your attacks ignore Damage Reduction and deal 45% Overkill to enemy Commander.",
     {"only_open_lane_summon": True, "rew_overkill_pct": 45, "rew_ignore_dmg_reduce": True}),

    # 12. Siege Breaker (No Barriers vs Barrier/Taunt Vuln) + Stat Inversion (3 cards)
    (1,
     "【عهد كسر الحواجز — 1 مانا】 قيدك: لا يمكنك استدعاء حواجز (Barriers) ⟷ المقابل: حواجز الخصم ووحوش الـ Taunt تتلقى +35% ضرراً إضافياً.",
     "Siege Breaker Oath (1 Mana): You cannot summon Barriers || Law: Enemy Barriers and Taunt monsters take +35% bonus damage.",
     {"ban_self_barriers": True, "opp_barrier_taunt_vuln_pct": 35}),
    (2,
     "【عهد هدم القلاع — 2 مانا】 قيدك: لا يمكنك استدعاء حواجز (Barriers) ⟷ المقابل: حواجز الخصم ووحوش الـ Taunt تتلقى +50% ضرراً إضافياً.",
     "Fortress Demolisher Oath (2 Mana): You cannot summon Barriers || Law: Enemy Barriers and Taunt monsters take +50% bonus damage.",
     {"ban_self_barriers": True, "opp_barrier_taunt_vuln_pct": 50}),
    (1,
     "【عهد المرآة المقلوبة — 1 مانا】 قانون شاذ: كل وحش (غير حاجز) تستدعيه يبدّل هجومه بدفاعه (ATK ⇄ DEF) تلقائياً فور النزول!",
     "Inverted Mirror Oath (1 Mana): Every non-Barrier monster you summon automatically swaps its ATK and DEF on entry!",
     {"swap_stats_on_summon": True}),

    # --- SCHOOL 2: 12 Grounded Global Arena Laws (28 cards) ---
    # 13. Mutual Blood Clock (3 cards - User's favorite!)
    (1,
     "【عهد النزيف المتبادل — 1 مانا】 قانون عالمي عادل: بداية دور كل لاعب، يخسر القائدان 16 HP بالتساوي.",
     "Mutual Blood Clock (1 Mana): At the start of each player's turn, both Commanders lose 16 HP equally.",
     {"both_hp_turn": 16}),
    (2,
     "【عهد سباق الدم القاتل — 2 مانا】 قانون عالمي عادل: بداية دور كل لاعب، يخسر القائدان 22 HP بالتساوي.",
     "Crimson Countdown Law (2 Mana): At the start of each player's turn, both Commanders lose 22 HP equally.",
     {"both_hp_turn": 22}),
    (2,
     "【عهد فارق الدم — 2 مانا】 قانون مقايضة صافية: تخسر 20 HP بداية دورك ويخسر الخصم 25 HP بداية دوره (فارق الـ 5 هو المكافأة الوحيدة).",
     "Blood Gap Pact (2 Mana): You lose 20 HP each turn; enemy Commander loses 25 HP each turn (5 HP edge is the sole reward).",
     {"self_hp_turn": 20, "opp_hp_turn": 25}),

    # 14. Escalating Blood Clock (2 cards)
    (1,
     "【عهد النزيف المتصاعد — 1 مانا】 قانون عالمي عادل: بداية دور كل لاعب يخسر القائد ضرراً يبدأ بـ 4 HP ويزيد +4 كل جولة (4 ← 8 ← 12...).",
     "Escalating Bleed Law (1 Mana): Each player loses Commander HP at turn start equal to 4 × current round (4, 8, 12...).",
     {"both_hp_escalate_step": 4}),
    (2,
     "【عهد ساعة الفناء المتصاعدة — 2 مانا】 قانون عالمي عادل: بداية دور كل لاعب يخسر القائد ضرراً يبدأ بـ 6 HP ويزيد +6 كل جولة (6 ← 12 ← 18...).",
     "Doom Clock Law (2 Mana): Each player loses Commander HP at turn start equal to 6 × current round (6, 12, 18...).",
     {"both_hp_escalate_step": 6}),

    # 15. Global Overkill (2 cards)
    (1,
     "【عهد الصدمة الفائضة — 1 مانا】 قانون عالمي عادل: للطرفين، 60% من أي ضرر فائض بعد قتل وحش ينتقل مباشرة لصحة قائده.",
     "Shockwave Overkill Law (1 Mana): For both sides, 60% of excess lethal combat damage carries over to the defeated monster's Commander.",
     {"both_overkill_pct": 60}),
    (2,
     "【عهد الضرر الفائض الكامل — 2 مانا】 قانون عالمي عادل: للطرفين، 100% من أي ضرر فائض بعد قتل وحش ينتقل مباشرة لصحة قائده!",
     "Total Overkill Law (2 Mana): For both sides, 100% of excess lethal combat damage carries over to the defeated monster's Commander.",
     {"both_overkill_pct": 100}),

    # 16. No Counter-Attack (2 cards)
    (1,
     "【عهد القتال بلا ردّ — 1 مانا】 قانون عالمي عادل: للطرفين، تُلغى الهجمات المرتدة (Counter-Attacks) تماماً في المعركة!",
     "First-Strike Arena Law (1 Mana): For both sides, defenders do not deal Combat Counter-Attack damage.",
     {"both_no_counter": True}),
    (2,
     "【عهد الساحة الصافية — 2 مانا】 قانون عالمي عادل: للطرفين، تُلغى الهجمات المرتدة وضرر الارتداد (Reflect) تماماً — المبادرة الهجومية تحسم!",
     "Pure Assault Arena Law (2 Mana): For both sides, Combat Counter-Attacks and Reflect damage are completely disabled.",
     {"both_no_counter": True, "both_no_reflect": True}),

    # 17. Mana Bank (2 cards)
    (1,
     "【عهد خزنة الأثير — 1 مانا】 قانون عالمي عادل: للطرفين، المانا غير المصروفة نهاية الدور تُحفظ كـ مانا مؤقتة للدور القادم (بحد أقصى +2).",
     "Aether Vault Law (1 Mana): For both sides, unspent Mana at end of turn carries over as temporary Mana next turn (max +2).",
     {"both_mana_bank_cap": 2}),
    (2,
     "【عهد الخزان الأعظم — 2 مانا】 قانون عالمي عادل: للطرفين، المانا غير المصروفة نهاية الدور تُحفظ كـ مانا مؤقتة للدور القادم (بحد أقصى +4).",
     "Grand Reservoir Law (2 Mana): For both sides, unspent Mana at end of turn carries over as temporary Mana next turn (max +4).",
     {"both_mana_bank_cap": 4}),

    # 18. Execution Threshold (2 cards)
    (1,
     "【عهد ساحة الإعدام — 1 مانا】 قانون عالمي عادل: للطرفين، أي وحش ينخفض دفاعه إلى 20% أو أقل من حده الأقصى يموت فوراً!",
     "Executioner's Line Law (1 Mana): For both sides, any monster dropping to 20% or less of its Max DEF is immediately executed.",
     {"both_execute_below_pct": 20}),
    (2,
     "【عهد المقصلة الحاسمة — 2 مانا】 قانون عالمي عادل: للطرفين، أي وحش ينخفض دفاعه إلى 30% أو أقل من حده الأقصى يموت فوراً!",
     "Guillotine Arena Law (2 Mana): For both sides, any monster dropping to 30% or less of its Max DEF is immediately executed.",
     {"both_execute_below_pct": 30}),

    # 19. Pain to Fury (2 cards)
    (1,
     "【عهد الغضب من الجراح — 1 مانا】 قانون عالمي عادل: للطرفين، أي وحش ينجو من ضربة يكتسب +20% من الضرر الذي تلقاه كـ +ATK دائم!",
     "Pain to Fury Law (1 Mana): For both sides, whenever a non-Barrier monster survives damage, it permanently gains +20% of damage taken as ATK.",
     {"both_pain_to_atk_pct": 20}),
    (2,
     "【عهد هيجان المعركة — 2 مانا】 قانون عالمي عادل: للطرفين، أي وحش ينجو من ضربة يكتسب +30% من الضرر الذي تلقاه كـ +ATK دائم!",
     "Blood Frenzy Arena Law (2 Mana): For both sides, whenever a non-Barrier monster survives damage, it permanently gains +30% of damage taken as ATK.",
     {"both_pain_to_atk_pct": 30}),

    # 20. Face Recoil (2 cards)
    (1,
     "【عهد ارتداد الطعنة المباشرة — 1 مانا】 قانون عالمي عادل: للطرفين، كل هجمة مباشرة على القائد ترتد بـ 25% من ضررها على الوحش المهاجم نفسه.",
     "Commander Recoil Law (1 Mana): For both sides, every direct monster attack on a Commander reflects 25% of its damage back onto the attacker.",
     {"both_face_recoil_pct": 25}),
    (2,
     "【عهد عرش الأشواك المتبادل — 2 مانا】 قانون عالمي عادل: للطرفين، كل هجمة مباشرة على القائد ترتد بـ 40% من ضررها على الوحش المهاجم نفسه.",
     "Thorned Throne Law (2 Mana): For both sides, every direct monster attack on a Commander reflects 40% of its damage back onto the attacker.",
     {"both_face_recoil_pct": 40}),

    # 21. Dual-Status Detonation (2 cards)
    (1,
     "【عهد تفجير الحالات المزدوجة — 1 مانا】 قانون عالمي عادل: للطرفين، أي وحش تتجمع عليه حالتان سلبيتان مختلفتان معاً ينفجر بـ 15 ضرراً وتُستهلك الحالتان.",
     "Status Detonation Law (1 Mana): For both sides, any monster afflicted by 2+ distinct ailments detonates for 15 damage and consumes them.",
     {"both_dual_status_boom": 15}),
    (2,
     "【عهد التفاعل الكيميائي القاتل — 2 مانا】 قانون عالمي عادل: للطرفين، أي وحش تتجمع عليه حالتان سلبيتان مختلفتان معاً ينفجر بـ 24 ضرراً وتُستهلك الحالتان.",
     "Volatile Reaction Law (2 Mana): For both sides, any monster afflicted by 2+ distinct ailments detonates for 24 damage and consumes them.",
     {"both_dual_status_boom": 24}),

    # 22. Sacrifice Blood Tax (2 cards)
    (1,
     "【عهد ضريبة التضحية بالدم — 1 مانا】 قانون عالمي عادل: للطرفين، كل تضحية ببطاقة لزيادة الأثير تكلّف القائد 12 HP.",
     "Aether Blood Tax (1 Mana): For both sides, sacrificing a hand card for permanent Aether also costs 12 Commander HP.",
     {"both_sac_hp_cost": 12}),
    (2,
     "【عهد مذبح الأثير الدامي — 2 مانا】 قانون عالمي عادل: للطرفين، كل تضحية ببطاقة لزيادة الأثير تكلّف القائد 20 HP.",
     "Crimson Aether Altar (2 Mana): For both sides, sacrificing a hand card for permanent Aether also costs 20 Commander HP.",
     {"both_sac_hp_cost": 20}),

    # 23. Death Mana (2 cards)
    (1,
     "【عهد القبر المُغذّي — 1 مانا】 قانون عالمي عادل: للطرفين، أول وحش يموت في ملعبك يمنحك +1 مانا مؤقتة في دورك القادم.",
     "Graveyard Spring Law (1 Mana): For both sides, the first ally monster that dies grants +1 temporary Mana on your next turn.",
     {"both_death_mana_cap": 1}),
    (2,
     "【عهد حصاد الأرواح للمانا — 2 مانا】 قانون عالمي عادل: للطرفين، كل وحش يموت في ملعبك يمنحك +1 مانا مؤقتة في دورك القادم (بحد أقصى +3).",
     "Soul Harvest Mana Law (2 Mana): For both sides, each ally monster that dies grants +1 temporary Mana on your next turn (max +3).",
     {"both_death_mana_cap": 3}),

    # 24. Narrow Bridge (2) + Tempo Rhythm (2) + Unspent Mana Burn (1) = 5 cards
    (1,
     "【عهد الجسر الضيق — 1 مانا】 قانون عالمي عادل: للطرفين، تُغلق الخانة 1 والخانة 6 — القتال ينحصر في 4 خانات فقط!",
     "Narrow Bridge Law (1 Mana): For both sides, outer lanes 1 and 6 are sealed — combat is restricted to 4 central lanes.",
     {"both_narrow_lanes": 4}),
    (2,
     "【عهد الممر الحرج — 2 مانا】 قانون عالمي عادل: للطرفين، تُغلق الخانات 1 و 2 و 6 — القتال ينحصر في 3 خانات فقط!",
     "Chokepoint Law (2 Mana): For both sides, lanes 1, 2, and 6 are sealed — combat is restricted to 3 lanes.",
     {"both_narrow_lanes": 3}),
    (1,
     "【عهد الجرأة والإيقاع — 1 مانا】 قانون عالمي عادل: للطرفين، من ينهي دوره دون لعب أي بطاقة يخسر 20 HP، ومن يلعب 3+ بطاقات يُشفى +15 HP.",
     "Bold Tempo Law (1 Mana): For both sides, ending a turn with 0 cards played deals 20 damage to you; playing 3+ cards heals +15 HP.",
     {"both_idle_dmg": 20, "both_active3_heal": 15}),
    (2,
     "【عهد الاندفاع أو العقاب — 2 مانا】 قانون عالمي عادل: للطرفين، من ينهي دوره دون لعب أي بطاقة يخسر 30 HP، ومن يلعب 3+ بطاقات يُشفى +22 HP.",
     "Relentless Tempo Law (2 Mana): For both sides, ending a turn with 0 cards played deals 30 damage to you; playing 3+ cards heals +22 HP.",
     {"both_idle_dmg": 30, "both_active3_heal": 22}),
    (1,
     "【عهد احتراق المانا المتبقية — 1 مانا】 قانون عالمي عادل: للطرفين، أي لاعب ينهي دوره ومعه مانا غير مصروفة يخسر 8 HP عن كل مانا متبقية.",
     "Unspent Mana Burn Law (1 Mana): For both sides, ending a turn with unspent Mana deals 8 Commander damage per unspent Mana.",
     {"both_unspent_mana_dmg": 8}),
]

assert len(INNOVATIVE_55) == 55, f"Expected 55 designs, got {len(INNOVATIVE_55)}"


def main():
    # 1. Read the 55 target IDs from Excel and update the sheet directly
    wb_p = openpyxl.load_workbook(PLAN_XLSX)
    ws_p = wb_p["العهود المتروكة والضعيفة"]
    rows_55 = [r for r in ws_p.iter_rows(min_row=2) if r[0].value is not None]
    assert len(rows_55) == 55, f"Expected 55 rows in Excel, got {len(rows_55)}"

    updates = {}
    for idx, row in enumerate(rows_55):
        cid = int(row[0].value)
        mana, ar_desc, en_desc, raw_ops = INNOVATIVE_55[idx]
        assert "haste" not in ar_desc.lower() or "تُلغى خاصية haste" in ar_desc.lower(), f"Unexpected Haste grant on #{cid}"
        row[3].value = mana
        row[6].value = ar_desc
        updates[cid] = {"mana": mana, "ar_desc": ar_desc, "en_desc": en_desc, "ops": raw_ops}

    wb_p.save(PLAN_XLSX)
    print(f"[0/4] Updated 55 Innovative Zero-Filler Covenants in {PLAN_XLSX}")

    # 2. Update Python cards_v2_2270.json
    with open(PY_JSON, "r", encoding="utf-8") as f:
        py_data = json.load(f)
    for c in py_data["cards"]:
        cid = int(c["id"])
        if cid in updates:
            u = updates[cid]
            c["mana"] = u["mana"]
            old_style = (c.get("covenant_ops") or {}).get("style", c.get("playstyle", 0))
            old_tier = int(c.get("tier", u["mana"]))
            ops = dict(COVENANT_SAFE_DEFAULTS)
            ops.update(u["ops"])
            ops["style"] = old_style
            ops["tier"] = old_tier
            c["covenant_ops"] = ops
            updates[cid]["ops_full"] = ops
    with open(PY_JSON, "w", encoding="utf-8") as f:
        json.dump(py_data, f, ensure_ascii=False, indent=2)
    print(f"[1/4] Updated 55 Covenants in {PY_JSON}")

    # 3. Update Unity cards_10000.json
    with open(UNITY_JSON, "r", encoding="utf-8") as f:
        u_data = json.load(f)
    u_cards = u_data["cards"] if isinstance(u_data, dict) else u_data
    for c in u_cards:
        cid = int(c.get("id", 0))
        if cid in updates:
            u = updates[cid]
            c["cost"] = u["mana"]
            c["description"] = u["en_desc"]
            c["active_skill"] = u["en_desc"]
            c["v2_ops_json"] = json.dumps(u["ops_full"], ensure_ascii=False)
    with open(UNITY_JSON, "w", encoding="utf-8") as f:
        json.dump(u_data, f, ensure_ascii=False, indent=2)
    print(f"[2/4] Updated 55 Covenants in {UNITY_JSON}")

    # 4. Update Unity cards_ar.json
    with open(AR_JSON, "r", encoding="utf-8") as f:
        ar_data = json.load(f)
    ar_list = ar_data["cards"] if isinstance(ar_data, dict) else ar_data
    for c in ar_list:
        cid = int(c.get("id", 0))
        if cid in updates:
            c["desc"] = updates[cid]["ar_desc"]
    with open(AR_JSON, "w", encoding="utf-8") as f:
        json.dump(ar_data, f, ensure_ascii=False, indent=2)
    print(f"[3/4] Updated 55 Covenants in {AR_JSON}")

    # 5. Update Master Excel (التصنيف الشامل.xlsx)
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
        if cid in updates:
            u = updates[cid]
            row[10].value = u["mana"]
            row[13].value = u["ar_desc"]
            row[15].value = u["en_desc"]
            row[16].value = json.dumps(u["ops_full"], ensure_ascii=False)
            m_hit += 1
    wb_m.save(MASTER_XLSX)
    print(f"[4/4] Updated {m_hit} Covenants in {MASTER_XLSX}")


if __name__ == "__main__":
    main()
