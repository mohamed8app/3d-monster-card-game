#!/usr/bin/env python3
"""
Engine-Level Duplicate Analyzer (Reads ONLY executable Engine Ops from cards_v2_2270.json — ZERO description parsing).
Produces two branches:
  1. exact  : Exact Match including every numeric value, status, duration, and mana cost.
  2. effect : Effect Family Match (same mechanical effect regardless of numeric values / mana).
"""
from __future__ import annotations

import json
import os
import re
import sys
from collections import Counter, defaultdict
from typing import Any

_LAB_ROOT = os.path.join(r"d:\deck game", "Arena_Lab_V2")
_LAB_TABS = os.path.join(_LAB_ROOT, "tabs")
for _p in (_LAB_ROOT, _LAB_TABS):
    if _p not in sys.path:
        sys.path.insert(0, _p)

try:
    from arabic_glossary import PASSIVE_AR as _GL_PASSIVE, ACTIVE_AR as _GL_ACTIVE, SPELL_AR as _GL_SPELL
except Exception:
    _GL_PASSIVE, _GL_ACTIVE, _GL_SPELL = {}, {}, {}

CARDS_V2_JSON = os.path.join(_LAB_ROOT, "data", "cards_v2_2270.json")

CAT_AR = {
    "active": "سكيل وحش",
    "passive": "باسف وحش",
    "spell": "سحر",
    "covenant": "عهد",
    "leader": "قائد",
    "ready_zero": "جاهز بالمحرك (0)",
}

# V4.4 Mechanics implemented in Python + Unity engines (0 cards assigned yet — ready to distribute!)
ENGINE_READY_MECHANICS = [
    ("sleep",     "السُّبات / النوم (+40% ضرر إيقاظ)",             "ينام الوحش (لا هجوم ولا مهارة) وأول ضربة توقظه بضرر +40%"),
    ("anti_heal", "الجرح الغائر / منع العلاج",                     "يمنع الوحش أو القائد من تلقي أي علاج لعدد جولات"),
    ("blind",     "العمى (هجوم عشوائي)",                           "يوجّه الهجوم العادي للوحش المصاب إلى هدف عدو عشوائي"),
    ("berserk",   "الهيجان الأعمى (+45% هجوم / ارتداد 3)",         "يمنح +45% هجوم ويقفل المهارات النشطة مع ضرر ذاتي 3 عند الهجوم"),
    ("on_summon_bounce_opp", "الإبعاد عند النزول (إرجاع الوحش المقابل ليد الخصم)", "باسف عند النزول: لو نزل أمام وحش عدو (غير متجذّر) يرجعه فوراً ليد الخصم"),
    ("death_return_to_hand", "العودة الأبدية لليد (بدل المقبرة)", "باسف عند الموت: كلما يموت يعود إلى يد صاحبه بدلاً من المقبرة ليُستدعى مجدداً"),
]

OP_KIND_AR = {
    # Active / Spell core ops
    "dmg_single": "ضرر وحش فردي",
    "aoe_enemy": "ضرر جماعي للأعداء",
    "cleave_enemy": "ضرر كاسح للأعداء",
    "dmg_leader": "ضرر مباشر لقائد الخصم",
    "heal_leader": "شفاء القائد",
    "aoe_ally": "دعم/شفاء جماعي للحلفاء",
    "buff_ally": "تعزيز وحش حليف",
    "debuff_enemy": "إضعاف وحش عدو",
    "recall_enemy": "إرجاع وحش عدو لليد",
    "recall_ally": "إرجاع وحش حليف لليد",
    "recall_spell": "استرجاع بطاقة سحر",
    "spawn_token": "استدعاء توكن",
    "spawn_tokens": "استدعاء توكنات",
    "gain_temp_mana": "كسب مانا مؤقتة",
    "temp_mana": "كسب مانا مؤقتة",
    "perm_mana": "كسب مانا دائمة",
    "pure_draw": "سحب أوراق",
    "revive_board": "بعث وحش من المقبرة",
    "execute_enemy": "إعدام وحش عدو",
    "mind_control": "السيطرة على وحش عدو",
    "grant_double_strike": "منح ضربة مزدوجة",
    "mirror_aether_strike": "ضربة أثيرية منعكسة",
    "corpse_explosion": "انفجار الجثث (مقبرة)",
    "arm_stance_a": "وضعية A (تبديل A/B)",
    "arm_stance_b": "وضعية B (تبديل A/B)",
    "copy_card": "نسخ بطاقة",
    "copy_monster": "نسخ وحش",
    "clone_ally": "استنساخ وحش حليف",
    "clone_enemy": "استنساخ وحش عدو",
    "steal_card": "سرقة بطاقة من الخصم",
    "transform_enemy": "تحويل وحش عدو",
    "silence_enemy": "إسكات وحش عدو",
    "cleanse_ally": "تطهير وحش حليف",
    # Passive core ops
    "haste": "سرعة هجوم فوري (Haste)",
    "evasion": "مراوغة (Evasion)",
    "reflect": "عكس ضرر (Reflect)",
    "taunt": "استفزاز وحماية (Taunt)",
    "cleave": "هجوم كاسح (Cleave)",
    "cleanse_heal_aura": "هالة تطهير وشفاء",
    "rooted_immune_regen": "تجديد ومناعة التثبيت",
    "barrier_retaliate_dot": "ردّ ضرر مستمر عند ضرب الحاجز",
    "env_summon": "تفعيل/ترقية البيئة عند الاستدعاء",
    "turn_heal_aura": "هالة شفاء كل دور",
    "life_leech": "امتصاص حياة (Life Leech)",
    "on_hit_burn": "حرق عند الهجوم",
    "on_hit_poison": "سم عند الهجوم",
    "on_hit_bleed": "نزيف عند الهجوم",
    "on_hit_freeze": "تجميد عند الهجوم",
    "spell_immune": "حصانة من السحر",
    "stealth": "تخفي (Stealth)",
    "lb_heal_leader": "شفاء القائد عند الموت",
    "lb_dmg_leader": "ضرر لقائد الخصم عند الموت",
    "lb_draw": "سحب ورقة عند الموت",
    "lb_spawn": "استدعاء توكن عند الموت",
    "blood_siphon": "امتصاص دم (تطور)",
    "armor": "درع تقليل ضرر ثابت",
    "dmg_reduce": "تقليل الضرر المستلم",
    "thorns": "أشواك (ضرر للمهاجم)",
    "double_strike": "ضربة مزدوجة",
    "overkill": "ضرر فائض لقائد الخصم",
    "regen": "تجديد دفاع كل دور",
    "aura_cleave_pct": "أورا قائد: هجوم كاسح %",
    "aura_dmg_reduce": "أورا قائد: تقليل ضرر",
    "aura_heal_def": "أورا قائد: شفاء/دفاع",
    "aura_skill_power": "أورا قائد: قوة مهارات",
    "aura_tribe_summon_mana": "أورا قائد: تخفيض مانا الاستدعاء",
    "aura_burn": "أورا قائد: ضرر حرق",
    "aura_poison": "أورا قائد: ضرر سم/نزيف",
    "aura_spell_dmg": "أورا قائد: قوة السحر",
    "aura_revive": "أورا قائد: بعث ومقبرة",
    "aura_copy": "أورا قائد: نسخ وسرقة",
    "aura_swarm": "أورا قائد: قطيع وتكاثر",
}

FX_AR = {
    "burn": "حرق",
    "poison": "سم",
    "bleed": "نزيف",
    "freeze": "تجميد",
    "stun": "إغماء",
    "silence": "إسكات",
    "root": "تثبيت",
    "blind": "عمى",
    "weaken": "إضعاف",
    "shield": "درع",
    "regen": "تجديد",
    "disarm": "نزع السلاح",
    "sleep": "سُبات/نوم",
    "anti_heal": "منع العلاج",
    "berserk": "هيجان أعمى",
    "spell": "سحر",
    "top_monster": "أقوى وحش في المجموعة",
    "top3_pick2": "اختيار 2 من أعلى 3 بطاقات",
    "none": "",
}

COV_DEFAULTS = {
    "max_plays_turn": 99,
    "max_summons_turn": 99,
    "ban_hand_monster_ge": 99,
    "max_board_self": 6,
    "max_hand_self": 7,
}


def _strip_latin_parens(s: str) -> str:
    """Removes parenthetical English tags like (Haste) or (Evasion) so output is 100% pure Arabic."""
    s = re.sub(r"\s*\([A-Za-z0-9_\s/\-\+%:\.,']+\)", "", s)
    return re.sub(r"\s{2,}", " ", s).strip()


COV_KEY_AR = {
    # Restrictions (Alpha + Sparta + Pyro — 24 unique bindings)
    "spell_tax_all": "قيد: تزيد تكلفة كل بطاقات السحر لديك",
    "max_summons_turn": "قيد: أقصى عدد لاستدعاء الوحوش في الدور",
    "single_attacker_turn": "قيد: لا يمكنك الهجوم إلا بوحش واحد فقط في الدور",
    "ban_self_dots": "قيد: يُمنع استخدام السم والحرق والنزيف تماماً",
    "self_hp_turn": "قيد: بداية كل دور يفقد قائدك حياة",
    "ban_face_attack": "قيد: يُمنع مهاجمة قائد الخصم مباشرةً بوحوشك",
    "self_summon_def_pct_cut": "قيد: كل وحش تستدعيه ينزل بنقص من دفاعه الأساسي",
    "self_hp_init_loss": "قيد: تدفع فوراً من حياة قائدك عند التفعيل",
    "max_hand_self": "قيد: ينخفض سقف يدك إلى بطاقات فقط",
    "ban_self_extra_draw": "قيد: يُمنع أي سحب إضافي لك فوق سحب بداية الدور",
    "max_plays_turn": "قيد: لا يمكنك لعب أكثر من هذا العدد من البطاقات في الدور",
    "ban_self_spells": "قيد: يُمنع عليك لعب أي بطاقة سحر لبقية المعركة",
    "ban_summon_tier_le": "قيد: يُمنع استدعاء وحوش تاير 1 وتاير 2",
    "max_board_self": "قيد: ينخفض سقف ساحتك إلى وحوش فقط",
    "ban_self_heal": "قيد: يُمنع علاج قائدك نهائياً لبقية المعركة",
    "sac_every_2nd": "قيد: تُضحّي بأضعف وحش في ساحتك كل دورين",
    "ban_self_barriers": "قيد: يُمنع استخدام أي دروع أو حواجز في ساحتك",
    "ban_self_taunt_stealth": "قيد: وحوشك الجديدة لا تكسب الاستفزاز أو التخفي أبداً (قتال مكشوف)",
    "self_hp_on_attack": "قيد: مع كل هجوم يشنه أحد وحوشك يفقد قائدك حياة",
    "ally_dmg_eot": "قيد: نهاية كل دور لك تتلقى كل وحوشك في الساحة ضرراً ذاتياً",
    "discard_cheapest_eot": "قيد: نهاية كل دور لك تُلقي أرخص بطاقة من يدك إلى المقبرة",
    "ban_self_revive": "قيد: يُمنع البعث أو استرجاع أي بطاقة من المقبرة لبقية المعركة",
    "ban_self_active_skills": "قيد: يُمنع تفعيل أي مهارات نشطة لوحوشك لبقية المعركة",
    "turn_limit_lose": "قيد: قنبلة موقوتة — إذا لم تفز خلال هذه الجولات من التفعيل تخسر فوراً",
    "self_summon_atk_pct_cut": "قيد: كل وحش جديد تستدعيه ينزل بنقص من هجومه الأساسي",
    "monster_tax_high": "قيد: تزيد تكلفة استدعاء الوحوش الثقيلة (5+ مانا) لديك",
    "ban_hand_monster_ge": "قيد: يُمنع استدعاء الوحوش ذات التكلفة العالية",
    "ban_face_spell": "قيد: يُمنع لعب بطاقات سحر الضرر المباشر لبقية المعركة",
    "self_summon_poisoned": "قيد: كل وحش جديد تستدعيه ينزل مصاباً بالسم ذاتياً",
    "monster_tax_all": "قيد: تزيد تكلفة استدعاء كل وحوشك",
    "mute_own_leader": "قيد: تُكتم وتُعطَّل تميمة قائدك تماماً طالما هذا العهد مفعّل",
    "self_hp_on_spell_skill": "قيد: مع كل بطاقة سحر أو مهارة نشطة تستخدمها يفقد قائدك حياة",
    "ban_self_haste": "قيد: وحوشك لا تستطيع الهجوم في دور نزولها حتى لو امتلكت السرعة الفورية",
    "ban_self_environments": "قيد: يُمنع عليك لعب أي بطاقة بيئة لبقية المعركة",
    "ban_flank_1_6_summon": "قيد: يُمنع استدعاء وحوش في الخانتين الطرفيتين (الأجنحة: الخانة 1 و 6)",
    "ban_self_sacrifice": "قيد: يُمنع عليك التضحية بالبطاقات لرفع المانا لبقية المعركة",
    "self_skill_tax": "قيد: تزيد تكلفة تفعيل مهارات وحوشك النشطة",
    "ban_normal_attack": "قيد: يُمنع عليك الهجوم العادي تماماً بوحوشك (جيشك يدافع فقط ولا يهاجم أبداً!)",
    "freeze_self_base_atk": "قيد: يتجمّد هجوم كل وحوشك عند قيمته الأساسية (لا يقبل أي زيادة هجوم دائمة)",
    "self_hp_on_copied_play": "قيد: مع كل بطاقة منسوخة أو مسروقة تلعبها يفقد قائدك حياة",
    "self_hp_eot_if_no_copied_hand": "قيد: نهاية دورك إذا لم يكن بيدك أي بطاقة منسوخة أو مسروقة يفقد قائدك حياة",
    "ban_own_deck_draw": "قيد: لا تسحب من مجموعتك الأصلية أبداً لبقية المعركة",
    "ban_orig_monster_ge": "قيد: يُمنع استدعاء وحوشك الأصلية (غير المنسوخة) من التاير العالي",
    "orig_monster_tax": "قيد: تزيد تكلفة وحوشك الأصلية (غير المنسوخة)",
    "discard_hand_on_play": "قيد: تُلقي كل بطاقات يدك الحالية إلى المقبرة لحظة تفعيل هذا العهد",
    "ban_orig_spells": "قيد: يُمنع لعب بطاقات السحر من مجموعتك الأصلية (السحر المنسوخ/المسروق فقط مسموح)",
    "require_sac_3_allies_on_play": "قيد: شرط التفعيل — يجب وجود وحوش حية في ساحتك وتُضحّي بها جميعاً لحظة التفعيل!",
    "ban_face_attack_lt3_board": "قيد: لا يمكنك مهاجمة قائد الخصم مباشرةً إلا بوجود وحوش كافية في الساحة",
    "self_def_cap": "قيد: سقف دفاع كل وحوشك لا يتجاوز الحد المحدد",
    "self_hp_eot_lt3_board": "قيد: نهاية دورك إذا كان لديك أقل من 3 وحوش في الساحة يفقد قائدك حياة",
    "ban_spell_ge_3": "قيد: يُمنع لعب أي بطاقة سحر بتكلفة عالية لبقية المعركة",
    "self_vuln_50_le2_board": "قيد: إذا كان لديك وحشان أو أقل في الساحة تتلقى وحوشك ضرراً إضافياً",
    "skip_draw_if_hand_ge4": "قيد: بداية دورك إذا امتلأت يدك بالعدد المحدد تُلغى بطاقة السحب الطبيعية",
    "ban_summon_tier_ge4": "قيد: يُمنع استدعاء الوحوش الكبيرة من يدك (جيشك صغار فقط)",
    "self_hp_eot_not_full6": "قيد: نهاية دورك إذا لم تكن ساحتك ممتلئة بـ 6 وحوش يفقد قائدك حياة",
    # Alpha Covenants (8 unique laws)
    "cov_overheal_to_opp_leader": "عهد: أي فائض علاج لدفاع وحشك أو حياة قائدك يتحوّل مباشرةً إلى ضرر ضوئي بقائد الخصم",
    "cov_unit_heal_mirrors_leader": "عهد: كلما عُولج أي وحش لديك يُعالج قائدك بنفس القيمة (100%)",
    "cov_combat_survive_full_def": "عهد: كل وحش لديك ينجو من قتال يعود دفاعه فوراً إلى 100% بالكامل",
    "cov_first_lethal_survive_1def": "عهد: أول ضربة قاتلة يتلقاها كل وحش في ساحتك ينجو منها بـ 1 دفاع ولا يموت",
    "cov_double_all_healing": "عهد: كل شفاء يتلقاه قائدك أو وحوشك من أي مصدر يتضاعف مرتين (×2)",
    "cov_leader_heal_dmg_opp_100": "عهد: كل نقطة شفاء يتلقاها قائدك تُلحق نفس القيمة (100%) ضرراً مباشراً بقائد الخصم",
    "cov_turn_start_cleanse_heal75": "عهد: بداية دورك يُطهَّر كل وحش حي بساحتك ويستعيد 75% من دفاعه المفقود",
    "cov_uncap_hp_win_at_500": "عهد حاسم: يُزال سقف الـ 400 حياة، وإذا بدأت دورك بحياة 500+ تفوز بالمباراة فوراً",
    # Sparta Covenants (8 unique self-economy laws)
    "cov_mana_bank_cap": "عهد: بنك المانا — المانا المتبقية نهاية دورك تُخزَّن وتُضاف لمانتك في دورك القادم",
    "cov_topdeck_disc_1": "عهد: البطاقة التي تسحبها بداية دورك تنخفض تكلفتها بـ -1 مانا تلقائياً في نفس الدور",
    "cov_second_play_half_cost": "عهد: البطاقة الثانية التي تلعبها في دورك (وحشاً أو سحراً) تُدفع بنصف تكلفتها بالمانا فقط (50%)",
    "cov_opp_spell_bank_mana": "عهد: كلما لعب الخصم بطاقة سحر تُخزَّن لك مانا إضافية تبدأ بها دورك القادم",
    "cov_double_mana_ramp": "عهد: تسريع المانا المضاعف — مانتك القصوى تزيد +2 مانا كل دور بدلاً من +1",
    "cov_kill_grant_mana": "عهد: غنائم القتل — كل وحش للخصم تقتله يمنحك فوراً مانا إضافية في نفس الدور",
    "cov_blood_mana_hp_per_mana": "عهد: مانا الدم — بعد نفاد مانتك تلعب بطاقاتك بدفع حياة عن كل 1 مانا ناقصة",
    "cov_first_play_free_0m": "عهد حاسم: أول بطاقة تلعبها في كل دور (حتى لو تاير 7) مجانية تماماً (0 مانا)",
    # Pyro Covenants (8 unique direct-burn laws)
    "cov_overkill_to_opp_leader": "عهد: امتداد الضرر الزائد — أي ضرر قتالي زائد عن دفاع وحش الخصم عند قتله يمتد فوراً إلى قائد الخصم",
    "cov_burn_death_spread_ping": "عهد: انتشار النار — كلما مات عدو محترق ينتقل حرقه لعدو آخر ويُلحق ضرراً بقائد الخصم",
    "cov_pierce_reduce_evasion": "عهد: اختراق الحماية — كل ضربات وحوشك وسحرك ومهاراتك تتجاهل تقليل الضرر والمراوغة تماماً",
    "cov_ally_death_50pct_atk_face": "عهد: انفجار الموت — كلما مات أي وحش من وحوشك ينفجر ويُلحق نسبة من هجومه الأساسي بقائد الخصم",
    "cov_double_burn_dmg": "عهد: مضاعفة نار الحرق (×2) — كل ضرر حرق يتلقاه وحوش الخصم يتضاعف (12 بدل 6 كل دور)",
    "cov_play_cost_x2_face_dmg": "عهد: إحراق المانا إلى ضرر — كل بطاقة تلعبها تُلحق ضرراً بقائد الخصم يساوي ضعف تكلفتها بالمانا",
    "cov_dmg_spell_double_cast": "عهد: الصدى الناري (×2) — كل بطاقة سحر ضرر تلعبها تُنفَّذ مرتين تلقائياً",
    "cov_double_opp_leader_dmg": "عهد حاسم: مضاعفة كل ضرر على قائد الخصم (×2) — كل ضرر تُلحقه بقائد الخصم يتضاعف مرتين!",
    # Viper Covenants (8 unique poison/bleed laws)
    "cov_dot_blocks_enemy_heal": "عهد: جرح لا يلتئم — أي عدو مصاب بالسم أو النزيف يُمنع تماماً من تلقي أي علاج لدفاعه",
    "cov_dot_enemy_vuln_25": "عهد: ضعف المصابين — كل عدو مصاب بالسم أو النزيف يتلقى ضرراً إضافياً من هجمات وحوشك",
    "cov_combat_inflicts_poison": "عهد: النصل السام — أي وحش عدو يشتبك قتالياً مع أحد وحوشك (هجوماً أو دفاعاً) يُصاب بالسم تلقائياً",
    "cov_dot_50pct_to_opp_leader": "عهد: تسرّب السم للقائد — كلما تلقى عدو ضرراً من السم أو النزيف أو العدوى يتلقى قائد الخصم نصف نفس الضرر",
    "cov_dot_death_spread_all": "عهد: انتقال الأوبئة — عند موت عدو مصاب بالسم أو النزيف أو العدوى تنتقل كل أوبئته لعدو آخر تلقائياً",
    "cov_dot_uncleanse_double_tick": "عهد: الطاعون المزدوج — السم والنزيف على وحوش الخصم لا يُطهّران أبداً ويتفعّلان مرتين كل دور (×2)",
    "cov_dot_exec_below_35": "عهد: إعدام المصابين — أي عدو مصاب بالسم أو النزيف ينخفض دفاعه للحد المحدد يموت فوراً!",
    "cov_poison_bleed_combo_exec_20": "عهد حاسم: الكومبو القاتل — أي وحش عدو يجتمع عليه السم والنزيف معاً يموت فوراً ويُلحق ضرراً بقائد الخصم!",
    # Bastion Covenants (8 unique defense/fortress laws)
    "cov_barriers_immune_silence_bounce": "عهد: حصانة الدروع — كل دروعك وحواجزك محصّنة تماماً ضد الإسكات والإرجاع لليد والنقل القسري",
    "cov_split_dmg_with_barrier_50": "عهد: تقاسم الحماية — أي ضربة قتالية على أحد وحوشك تنقسم بالتساوي (50% / 50%) بينه وبين أقوى درع لديك",
    "cov_all_allies_taunt": "عهد: الحصن المنيع — كل وحوشك في الساحة (غير المتخفية) تكسب الاستفزاز تلقائياً لحماية قائدك",
    "cov_strike_with_def": "عهد: الهجوم بالدفاع — كل وحوشك (عدا الدروع ذات الهجوم 0) تضرب في القتال بقيمة دفاعها الحالي بدلاً من هجومها!",
    "cov_reflect_spell_skill_50_leader": "عهد: مرآة السحر — أي ضرر يتلقاه أحد وحوشك من سحر أو مهارات الخصم يُعكَس 50% منه فوراً إلى قائد الخصم",
    "cov_double_counter_and_barrier_ref50": "عهد: الردّ القتالي المضاعف (×2) — كل عدو يهاجم وحشاً لك يتلقى ضعف الردّ القتالي، ودروعك تعكس 50% للمهاجم وقائد الخصم",
    "cov_all_allies_spell_status_immune": "عهد: الحصانة المطلقة — جميع وحوشك ودروعك محصّنة تماماً ضد بطاقات سحر الخصم وضد جميع اللعنات والتعطيل",
    "cov_lone_colossus_taunt_2x_cap15_ref50": "عهد حاسم: العملاق الوحيد — وحشك أو درعك الوحيد يكسب الاستفزاز ويتضاعف دفاعه الأقصى (×2) ولا يتلقى أكثر من 15 ضرر بالضربة ويعكس 50% للمهاجم وقائد الخصم!",
    # Mirage Covenants (8 unique copy/steal laws)
    "cov_copied_cards_disc_2": "عهد: تخفيض المسروقات — كل بطاقة منسوخة أو مسروقة في يدك تنخفض تكلفتها بالمانا",
    "cov_kill_copy_victim_once": "عهد: غنائم الظل — كلما قتل أحد وحوشك وحشاً للخصم (مرة في دورك) تُنسَخ بطاقة القتيل إلى يدك",
    "cov_draw_from_opp_deck": "عهد: السحب من مجموعة الخصم — بداية كل دور لك تسحب بطاقتك الطبيعية مباشرةً من مجموعة الخصم بدلاً من مجموعتك!",
    "cov_first_copied_echo_plus1": "عهد: صدى المسروقات — أول بطاقة منسوخة أو مسروقة تلعبها كل دور تُعيد نسخ نفسها إلى يدك نهاية الدور بتكلفة +1 مانا",
    "cov_opp_first_summon_copy_disc2": "عهد: مرآة الوحوش — أول وحش يستدعيه الخصم كل دور تُنسَخ منه نسخة إلى يدك بتكلفة أقل بالمانا",
    "cov_copy_opp_hand_and_steal_3t": "عهد: السطو على اليد — فور التفعيل تنسخ يد الخصم بالكامل إلى يدك، وبداية كل 3 أدوار تسرق بطاقة عشوائية حقيقية من يد الخصم!",
    "cov_first_summon_phantom_twin_50": "عهد: التوأم الشبح — أول وحش تستدعيه من يدك كل دور يُستنسخ منه فوراً توأم شبح بـ 50% من هجومه ودفاعه وبقدراته الكاملة!",
    "cov_mirror_opp_board_and_2t_50def": "عهد حاسم: المرآة الحية للجيش — فور التفعيل تستنسخ جيش الخصم بالكامل إلى ساحتك، وبعدها كل دورين يُستنسخ أول وحش ينزله الخصم في ساحتك بـ 50% من دفاعه الأساسي!",
    # Hive Covenants (8 unique swarm/breeding laws)
    "cov_adj_pair_first_summon_haste": "عهد: اندفاع الخلية — طالما لديك خانتان متجاورتان ممتلئتان، أول وحش تستدعيه كل دور يكسب السرعة الفورية",
    "cov_t12_summon_spawn_t1_tribe_once": "عهد: التفقيس التلقائي — أول وحش تاير 1 أو 2 تستدعيه من يدك كل دور يستدعي معه وحش تاير 1 حقيقي من نفس عشيرته (بأرقامه وقدراته)",
    "cov_4plus_board_aoe_immune": "عهد: درع القطيع — طالما لديك 4+ وحوش في الساحة، جميع وحوشك محصّنة تماماً ضد الهجمات الجماعية",
    "cov_4plus_board_ignore_taunt": "عهد: الالتفاف حول الدروع — عندما يكون لديك 4+ وحوش في الساحة، جميع وحوشك تتجاهل الاستفزاز والدروع وتضرب قائد الخصم مباشرةً",
    "cov_first_t13_summon_clone_once": "عهد: التكاثر السريع — أول وحش تستدعيه كل دور بتكلفة 1–3 مانا يُستدعى منه نسخة ثانية مطابقة فوراً في خانة فارغة (بأرقامه وقدراته)",
    "cov_empty_hand_eot_draw3_t13_1m": "عهد: إمداد اليد الفارغة — نهاية دورك إذا أفرغت يدك (0 بطاقات) تسحب بطاقات فوراً وتنخفض تكلفة وحوش T1–T3 فيها إلى 1 مانا",
    "cov_every_3_ally_deaths_spawn_t67": "عهد: اندماج السرب في العملاق — كلما ماتت وحوش من جيشك يُستدعى فوراً في ساحتك وحش عملاق عشوائي من تاير 6 أو 7 (بأرقامه وقدراته)!",
    "cov_turn_start_fill_t12_and_5atk_2x": "عهد حاسم: السرب الأبدي — بداية كل دور تُملأ خاناتك الفارغة بوحوش تاير 1–2 حقيقية، وإذا هاجم 5+ وحوش بنفس الدور تضرب بضعف الضرر (×2)!",
    # Reaper Covenants (8 unique graveyard/revive laws)
    "self_hp_on_ally_death": "قيد: كلما مات أي وحش من وحوشك في الساحة يفقد قائدك حياة",
    "self_hp_eot_if_grave_lt3": "قيد: نهاية دورك إذا كان في مقبرتك أقل من 3 بطاقات يفقد قائدك حياة",
    "self_summon_skill_delay": "قيد: أي وحش تستدعيه من يدك لا يمكنه استخدام مهارته النشطة في دور نزوله",
    "discard_random_on_turn_start": "قيد: بداية كل دور لك تُلقي بطاقة عشوائية من يدك إلى المقبرة",
    "ban_summon_from_hand_if_board_ge3": "قيد: لا يمكنك استدعاء وحوش من يدك طالما لديك 3+ وحوش في الساحة (البعث فقط يكمل الساحة)",
    "self_hp_on_revive": "قيد: في كل مرة يُبعَث فيها وحش إلى ساحتك يفقد قائدك حياة",
    "self_sac_weakest_eot": "قيد: نهاية كل دور لك تُضحّي تلقائياً بأضعف وحش على ساحتك (يدخل المقبرة)",
    "self_hp_cap": "قيد: ينخفض الحد الأقصى لصحة قائدك لبقية المعركة",
    "cov_first_ally_death_return_hand_disc1": "عهد: تدوير العظام — أول وحش يموت من جيشك كل دور تعود نسخة منه من المقبرة إلى يدك بتكلفة أقل -1 مانا (بحد أدنى 1)",
    "cov_every_2_ally_deaths_recover_random_spell": "عهد: حصاد السحر من الموتى — كلما مات وحشان من جيشك تسترجع من مقبرتك إلى يدك بطاقة سحر عشوائية",
    "cov_revived_units_gain_haste": "عهد: صدى النهوض — كل وحش يُبعَث من المقبرة إلى ساحتك ينزل بخاصية السرعة الفورية ويهجم في نفس دوره فوراً!",
    "cov_turn_start_revive_random_50def": "عهد: رهان القبر — بداية كل دور لك يُبعَث تلقائياً وحش عشوائي من مقبرتك إلى الساحة بـ 50% من دفاعه الأساسي وبقدراته الكاملة!",
    "cov_first_ally_death_revive_50_once": "عهد: النهوض الأول — أول وحش حليف يموت في كل دور يعود للحياة فوراً في نفس خانته بـ 50% من دفاعه الأساسي!",
    "cov_first_enemy_death_revive_ally_50": "عهد: تجنيد موتى الخصم — أول وحش للخصم يموت كل دور يُبعَث فوراً في ساحتك أنت بـ 50% من دفاعه الأساسي ليقاتل في صفك!",
    "cov_death_revive_strongest_grave_once": "عهد: بوابة العالم السفلي — أول وحش يموت أو تُضحّي به من ساحتك كل دور يبعث مكانه تلقائياً أقوى وحش في مقبرتك بكامل أرقامه وقدراته!",
    "cov_lich_king_fill_revive_50pct_boost": "عهد حاسم: جيش ملك الموتى — فور التفعيل تُملأ خاناتك الفارغة بأقوى الوحوش في مقبرتك مع سرعة فورية، وكل وحش يُبعَث من مقبرتك يكسب +50% هجوم ودفاع دائمين!",
    # Tactician Covenants (8 unique active-skill mastery laws)
    "self_hp_eot_if_no_skill_turn": "قيد: نهاية دورك إذا لم تُفعّل أي مهارة نشطة خلال هذا الدور يفقد قائدك حياة",
    "self_hp_on_skill_use": "قيد: في كل مرة تُفعّل فيها مهارة نشطة يفقد قائدك حياة",
    "self_skill_user_skip_attack": "قيد: أي وحش يستخدم مهارته النشطة في هذا الدور لا يمكنه الهجوم القتالي العادي في نفس الدور",
    "ban_attack_if_no_skill_turn": "قيد: لا يمكن لأي وحش من وحوشك الهجوم في دورك إلا بعد تفعيل مهارة نشطة واحدة على الأقل في نفس الدور",
    "self_skill_costs_2_def": "قيد: في كل مرة يستخدم فيها وحش مهارته النشطة يفقد ذلك الوحش من دفاعه الحالي",
    "max_1_skill_per_turn": "قيد: لا يمكنك تفعيل أكثر من مهارة نشطة واحدة فقط في كل دور (على مستوى جيشك كله)",
    "self_2nd_skill_user_dies_eot": "قيد: أي وحش يستخدم مهارته النشطة مرتين في نفس الدور يحترق ويموت تلقائياً نهاية نفس الدور!",
    "self_combat_atk_halved": "قيد: ينخفض ضرر الهجمات القتالية العادية لجميع وحوشك إلى النصف لبقية المعركة",
    "cov_first_skill_turn_refund_1m": "عهد: شرارة البراعة — أول مهارة نشطة تُفعّلها في كل دور تسترجع لك فوراً مانا إضافية في نفس الدور",
    "cov_first_skill_silence_immune_1r": "عهد: حصن التكتيك — أول وحش يُفعّل مهارته النشطة في كل دور يكسب حصانة ضد الصمت لمدة جولة واحدة",
    "cov_skill_debuffs_plus1_round": "عهد: إطالة الزمن — كل تأثير مؤقت تُطبقه مهارات وحوشك النشطة تزيد مدته +1 جولة إضافية!",
    "cov_skill_power_plus_50pct": "عهد: تضخيم المهارات — كل أرقام مهارات وحوشك النشطة (الضرر والشفاء والزيادات) تزيد بنسبة إضافية!",
    "cov_every_2_skills_draw1_and_1m": "عهد: إيقاع الرمال — كلما فعّلت مهارتين نشطتين في نفس الدور تسحب فوراً بطاقة وتكسب +1 مانا!",
    "cov_single_skill_free_double_trigger": "عهد: ضربة الملك المنفرد — مهارتك النشطة الوحيدة في كل دور تكون مجانية (0 مانا) وتُنفَّذ مرتين متتاليتين (×2)!",
    "cov_all_skills_usable_twice_turn": "عهد: الإيقاع المزدوج — كل وحش في ساحتك يمكنه استخدام مهارته النشطة مرتين في نفس الدور (بدفع تكلفتها في كل مرة)!",
    "cov_all_skills_cost_1_and_12_face": "عهد حاسم: سيمفونية المايسترو — تنخفض تكلفة كل مهارات وحوشك النشطة إلى 1 مانا فقط، ومع كل مهارة تُفعّلها يتلقى قائد الخصم ضرراً مباشراً!",
    # Arcane Covenants (8 unique spellstorm laws, zero HP-loss bindings)
    "max_1_summon_on_spell_turn": "قيد: في أي دور تلعب فيه سحراً يُمنع استدعاء أكثر من وحش واحد فقط في نفس الدور",
    "self_spell_weakens_weakest_ally_1atk": "قيد: كلما لعبت بطاقة سحر يفقد أضعف وحش في ساحتك من هجومه الدائم",
    "lock_1_mana_next_if_no_spell_turn": "قيد: إذا أنهيت دورك دون أن تلعب أي بطاقة سحر تُجمَّد مانا من دورك القادم",
    "tax_summon_before_spell_turn": "قيد: إذا استدعيت وحشاً في دورك قبل أن تلعب بطاقة سحر تزيد تكلفته بالمانا",
    "tax_low_monsters_t13_plus1": "قيد: تزيد تكلفة استدعاء الوحوش الخفيفة (تاير 1–3) في يدك بالمانا",
    "eot_discard_monster_if_gt2_in_hand": "قيد: نهاية دورك إذا كان في يدك أكثر من بطاقتي وحوش تُلقي بطاقة وحش عشوائية إلى المقبرة",
    "self_board_2_dmg_on_spell": "قيد: كلما لعبت بطاقة سحر تتلقى جميع وحوشك في الساحة ضرراً سحرياً ذاتياً",
    "ban_all_hand_summons_forever": "قيد: يُمنع استدعاء أي وحش جديد من يدك لبقية المعركة (تعتمد على ساحتك الحالية + مطر السحر فقط!)",
    "freeze_max_mana_ramp": "قيد: يتجمد نمو الأثير الدائم وتُلغى مانا البداية (+1) كل دور لبقية المعركة (تعتمد على غنائم القتل!)",
    "cov_every_2_spells_ping_strongest_6": "عهد: شرارة السلسلة — كلما لعبت بطاقتي سحر في نفس الدور يتلقى أقوى وحش عدو ضرراً سحرياً تلقائياً!",
    "cov_first_spell_turn_disc_1": "عهد: مخزون المانا السحرية — أول بطاقة سحر تلعبها في كل دور تقل تكلفتها بالمانا (بحد أدنى 0)",
    "cov_spell_debuffs_plus1_round": "عهد: دقّات الساعة السحرية — كل تأثير مؤقت تُطبقه بطاقات السحر لديك تزيد مدته +1 جولة إضافية!",
    "cov_spells_pierce_spell_immune": "عهد: اختراق الحصانة السحرية — جميع بطاقات السحر لديك تخترق الحصانة السحرية وتُلحق ضررها وتأثيرها حتى بالوحوش المحصّنة!",
    "cov_spell_storm_chain_plus4": "عهد: شحن العاصفة — كل بطاقة سحر تلعبها تزيد قوة بطاقات السحر التالية في نفس الدور بشكل متراكم!",
    "cov_spell_play_draw1_cap2": "عهد: حبر لا ينفد — كلما لعبت بطاقة سحر تسحب فوراً بطاقة (بحد أقصى سحبتين في كل دور)!",
    "cov_spells_plus50pct_and_aoe4": "عهد: العاصفة الصاعدة — تزيد أرقام جميع بطاقات السحر لديك بنسبة +50%، ومع كل سحر تلعبه تتلقى جميع وحوش الخصم ضرراً جماعياً!",
    "cov_all_spells_double_cast_and_disc2": "عهد حاسم: الصدى السحري الأبدي — كل بطاقة سحر تلعبها تُنفَّذ مرتين متتاليتين (×2) وتنخفض تكلفة كل السحر في يدك بالمانا!",
}

COV_KEY_FMT = {
    "spell_tax_all": lambda v: f"قيد: تزيد تكلفة كل بطاقات السحر لديك بـ +{v} مانا",
    "max_summons_turn": lambda v: f"قيد: لا يمكنك استدعاء أكثر من {v} وحش في كل دور",
    "self_hp_turn": lambda v: f"قيد: بداية كل دور يفقد قائدك -{v} حياة",
    "self_summon_def_pct_cut": lambda v: f"قيد: كل وحش جديد تستدعيه ينزل بنقص {v}% من دفاعه الأساسي",
    "self_hp_init_loss": lambda v: f"قيد: تدفع فوراً -{v} من حياة قائدك عند التفعيل",
    "max_hand_self": lambda v: f"قيد: ينخفض سقف يدك إلى {v} بطاقات فقط",
    "max_plays_turn": lambda v: f"قيد: لا يمكنك لعب أكثر من {v} بطاقات في دورك",
    "ban_summon_tier_le": lambda v: f"قيد: يُمنع استدعاء وحوش تاير 1 إلى تاير {v}",
    "max_board_self": lambda v: f"قيد: ينخفض سقف ساحتك إلى {v} وحوش فقط",
    "self_hp_on_attack": lambda v: f"قيد: مع كل هجوم يشنه أحد وحوشك يفقد قائدك -{v} حياة",
    "ally_dmg_eot": lambda v: f"قيد: نهاية كل دور لك تتلقى كل وحوشك في الساحة {v} ضرر ذاتي",
    "turn_limit_lose": lambda v: f"قيد: قنبلة موقوتة — إذا لم تفز خلال {v} جولات من التفعيل تخسر المباراة فوراً!",
    "cov_uncap_hp_win_at_500": lambda v: f"عهد حاسم: يُزال سقف الـ 400 حياة، وإذا بدأت دورك بحياة {v}+ تفوز بالمباراة فوراً!",
    "cov_mana_bank_cap": lambda v: f"عهد: بنك المانا — المانا المتبقية نهاية دورك تُخزَّن لدورك القادم (بحد أقصى +{v} مانا)",
    "cov_opp_spell_bank_mana": lambda v: f"عهد: كلما لعب الخصم بطاقة سحر تُخزَّن لك +{v} مانا إضافية تبدأ بها دورك القادم",
    "cov_kill_grant_mana": lambda v: f"عهد: غنائم القتل — كل وحش للخصم تقتله يمنحك فوراً +{v} مانا في نفس الدور",
    "cov_blood_mana_hp_per_mana": lambda v: f"عهد: مانا الدم — بعد نفاد مانتك تلعب بطاقاتك بدفع {v} حياة عن كل 1 مانا ناقصة",
    "cov_burn_death_spread_ping": lambda v: f"عهد: انتشار النار — كلما مات عدو محترق ينتقل حرقه لعدو آخر ويُلحق {v} ضرر بقائد الخصم",
    "cov_ally_death_50pct_atk_face": lambda v: f"عهد: انفجار الموت — كلما مات أي وحش من وحوشك ينفجر ويُلحق {v}% من هجومه الأساسي بقائد الخصم",
    "cov_play_cost_x2_face_dmg": lambda v: f"عهد: إحراق المانا إلى ضرر — كل بطاقة تلعبها تُلحق ضرراً بقائد الخصم يساوي {v}× تكلفتها بالمانا",
    "self_summon_atk_pct_cut": lambda v: f"قيد: كل وحش جديد تستدعيه ينزل بنقص -{v}% من هجومه الأساسي",
    "monster_tax_high": lambda v: f"قيد: تزيد تكلفة استدعاء الوحوش الثقيلة (5+ مانا) لديك بـ +{v} مانا",
    "ban_hand_monster_ge": lambda v: f"قيد: يُمنع استدعاء وحوش تاير {v} فأعلى",
    "monster_tax_all": lambda v: f"قيد: تزيد تكلفة استدعاء كل وحوشك بـ +{v} مانا",
    "self_hp_on_spell_skill": lambda v: f"قيد: مع كل بطاقة سحر أو مهارة نشطة تستخدمها يفقد قائدك -{v} حياة",
    "cov_dot_enemy_vuln_25": lambda v: f"عهد: ضعف المصابين — كل عدو مصاب بالسم أو النزيف يتلقى +{v}% ضرر إضافي من هجمات وحوشك",
    "cov_dot_50pct_to_opp_leader": lambda v: f"عهد: تسرّب السم للقائد — كلما تلقى عدو ضرراً من السم أو النزيف أو العدوى يتلقى قائد الخصم {v}% من نفس الضرر مباشرةً",
    "cov_dot_exec_below_35": lambda v: f"عهد: إعدام المصابين — أي عدو مصاب بالسم أو النزيف ينخفض دفاعه إلى {v}% أو أقل من دفاعه الأساسي يموت فوراً!",
    "cov_poison_bleed_combo_exec_20": lambda v: f"عهد حاسم: الكومبو القاتل — أي وحش عدو يجتمع عليه السم والنزيف معاً يموت فوراً ويُلحق موته {v} ضرر مباشر بقائد الخصم!",
    "self_skill_tax": lambda v: f"قيد: تزيد تكلفة تفعيل مهارات وحوشك النشطة بـ +{v} مانا",
    "self_hp_on_copied_play": lambda v: f"قيد: مع كل بطاقة منسوخة أو مسروقة تلعبها يفقد قائدك -{v} حياة",
    "self_hp_eot_if_no_copied_hand": lambda v: f"قيد: نهاية دورك إذا لم يكن بيدك أي بطاقة منسوخة أو مسروقة يفقد قائدك -{v} حياة",
    "ban_orig_monster_ge": lambda v: f"قيد: يُمنع استدعاء وحوشك الأصلية (غير المنسوخة) من تاير {v} فأعلى",
    "orig_monster_tax": lambda v: f"قيد: تزيد تكلفة وحوشك الأصلية (غير المنسوخة) بـ +{v} مانا",
    "require_sac_3_allies_on_play": lambda v: f"قيد: شرط التفعيل — يجب وجود {v}+ وحوش حية في ساحتك وتُضحّي بها جميعاً لحظة التفعيل!",
    "cov_copied_cards_disc_2": lambda v: f"عهد: تخفيض المسروقات — كل بطاقة منسوخة أو مسروقة في يدك تنخفض تكلفتها بـ -{v} مانا (بحد أدنى 1 للوحوش و 0 للسحر)",
    "cov_opp_first_summon_copy_disc2": lambda v: f"عهد: مرآة الوحوش — أول وحش يستدعيه الخصم كل دور تُنسَخ منه نسخة إلى يدك بتكلفة أقل بـ -{v} مانا (بحد أدنى 1)",
    "cov_copy_opp_hand_and_steal_3t": lambda v: f"عهد: السطو على اليد — فور التفعيل تنسخ يد الخصم بالكامل إلى يدك، وبداية كل {v} أدوار تسرق بطاقة عشوائية حقيقية من يد الخصم!",
    "ban_face_attack_lt3_board": lambda v: f"قيد: لا يمكنك مهاجمة قائد الخصم مباشرةً إلا إذا كان لديك {v}+ وحوش في الساحة",
    "self_def_cap": lambda v: f"قيد: سقف دفاع كل وحوشك لا يتجاوز {v} دفاع كحد أقصى",
    "self_hp_eot_lt3_board": lambda v: f"قيد: نهاية دورك إذا كان لديك أقل من 3 وحوش في الساحة يفقد قائدك -{v} حياة",
    "ban_spell_ge_3": lambda v: f"قيد: يُمنع لعب أي بطاقة سحر بتكلفة {v}+ مانا لبقية المعركة",
    "self_vuln_50_le2_board": lambda v: f"قيد: إذا كان لديك وحشان أو أقل في الساحة تتلقى وحوشك +{v}% ضرر إضافي",
    "skip_draw_if_hand_ge4": lambda v: f"قيد: بداية دورك إذا كان في يدك {v}+ بطاقات تُلغى بطاقة السحب الطبيعية لهذا الدور",
    "ban_summon_tier_ge4": lambda v: f"قيد: يُمنع استدعاء وحوش تاير {v} إلى تاير 7 من يدك (جيشك تاير 1–3 فقط!)",
    "self_hp_eot_not_full6": lambda v: f"قيد: نهاية دورك إذا لم تكن ساحتك ممتلئة بـ 6 وحوش يفقد قائدك -{v} حياة",
    "cov_empty_hand_eot_draw3_t13_1m": lambda v: f"عهد: إمداد اليد الفارغة — نهاية دورك إذا أفرغت يدك (0 بطاقات) تسحب فوراً {v} بطاقات وتنخفض تكلفة وحوش تاير 1–3 فيها إلى 1 مانا",
    "cov_every_3_ally_deaths_spawn_t67": lambda v: f"عهد: اندماج السرب في العملاق — كلما مات {v} وحوش من جيشك يُستدعى فوراً وحش عملاق عشوائي من تاير 6 أو 7 (بأرقامه وقدراته الكاملة)!",
    "self_hp_on_ally_death": lambda v: f"قيد: كلما مات أي وحش من وحوشك في الساحة يفقد قائدك -{v} حياة",
    "self_hp_eot_if_grave_lt3": lambda v: f"قيد: نهاية دورك إذا كان في مقبرتك أقل من 3 بطاقات يفقد قائدك -{v} حياة",
    "ban_summon_from_hand_if_board_ge3": lambda v: f"قيد: لا يمكنك استدعاء وحوش من يدك طالما لديك {v}+ وحوش في الساحة (البعث من المقبرة فقط يكمل ساحتك)",
    "self_hp_on_revive": lambda v: f"قيد: في كل مرة يُبعَث فيها وحش إلى ساحتك يفقد قائدك -{v} حياة",
    "self_hp_cap": lambda v: f"قيد: ينخفض الحد الأقصى لصحة قائدك إلى {v} حياة فقط لبقية المعركة",
    "cov_every_2_ally_deaths_recover_random_spell": lambda v: f"عهد: حصاد السحر من الموتى — كلما مات {v} وحوش من جيشك تسترجع من مقبرتك إلى يدك بطاقة سحر عشوائية",
    "self_hp_eot_if_no_skill_turn": lambda v: f"قيد: نهاية دورك إذا لم تُفعّل أي مهارة نشطة خلال هذا الدور يفقد قائدك -{v} حياة",
    "self_hp_on_skill_use": lambda v: f"قيد: في كل مرة تُفعّل فيها مهارة نشطة يفقد قائدك -{v} حياة",
    "self_skill_costs_2_def": lambda v: f"قيد: في كل مرة يستخدم فيها وحش مهارته النشطة يفقد ذلك الوحش -{v} من دفاعه الحالي",
    "max_1_skill_per_turn": lambda v: f"قيد: لا يمكنك تفعيل أكثر من {v} مهارة نشطة فقط في كل دور (على مستوى جيشك كله)",
    "self_combat_atk_halved": lambda v: f"قيد: ينخفض ضرر الهجمات القتالية العادية لجميع وحوشك بنسبة -{v}% لبقية المعركة",
    "cov_first_skill_turn_refund_1m": lambda v: f"عهد: شرارة البراعة — أول مهارة نشطة تُفعّلها في كل دور تسترجع لك فوراً +{v} مانا في نفس الدور",
    "cov_skill_power_plus_50pct": lambda v: f"عهد: تضخيم المهارات — كل أرقام مهارات وحوشك النشطة (الضرر، الشفاء، وزيادات الهجوم والدفاع) تزيد بنسبة +{v}%!",
    "cov_every_2_skills_draw1_and_1m": lambda v: f"عهد: إيقاع الرمال — كلما فعّلت {v} مهارات نشطة في نفس الدور تسحب فوراً بطاقة وتكسب +1 مانا!",
    "cov_all_skills_cost_1_and_12_face": lambda v: f"عهد حاسم: سيمفونية المايسترو — تنخفض تكلفة كل مهارات وحوشك النشطة إلى 1 مانا فقط، ومع كل مهارة تُفعّلها يتلقى قائد الخصم {v} ضرر مباشر!",
    "self_spell_weakens_weakest_ally_1atk": lambda v: f"قيد: كلما لعبت بطاقة سحر يفقد أضعف وحش في ساحتك -{v} هجوم دائم (بحد أدنى 1)",
    "lock_1_mana_next_if_no_spell_turn": lambda v: f"قيد: إذا أنهيت دورك دون أن تلعب أي بطاقة سحر تُجمَّد {v} مانا من مانتك في الدور القادم",
    "tax_summon_before_spell_turn": lambda v: f"قيد: إذا استدعيت وحشاً في دورك قبل أن تلعب بطاقة سحر تزيد تكلفته بـ +{v} مانا",
    "tax_low_monsters_t13_plus1": lambda v: f"قيد: تزيد تكلفة استدعاء الوحوش الخفيفة (تاير 1–3) في يدك بـ +{v} مانا",
    "eot_discard_monster_if_gt2_in_hand": lambda v: f"قيد: نهاية دورك إذا كان في يدك أكثر من {v} بطاقات وحوش تُلقي بطاقة وحش عشوائية من يدك إلى المقبرة",
    "self_board_2_dmg_on_spell": lambda v: f"قيد: كلما لعبت بطاقة سحر تتلقى جميع وحوشك في الساحة {v} ضرر سحري ذاتي",
    "cov_every_2_spells_ping_strongest_6": lambda v: f"عهد: شرارة السلسلة — كلما لعبت بطاقتي سحر في نفس الدور يتلقى أقوى وحش عدو {v} ضرر سحري تلقائياً!",
    "cov_first_spell_turn_disc_1": lambda v: f"عهد: مخزون المانا السحرية — أول بطاقة سحر تلعبها في كل دور تقل تكلفتها بـ -{v} مانا (بحد أدنى 0)",
    "cov_spell_storm_chain_plus4": lambda v: f"عهد: شحن العاصفة — كل بطاقة سحر تلعبها تزيد قوة بطاقات السحر التالية في نفس الدور بـ +{v} ضرر/تأثير متراكم!",
    "cov_spell_play_draw1_cap2": lambda v: f"عهد: حبر لا ينفد — كلما لعبت بطاقة سحر تسحب فوراً بطاقة (بحد أقصى {v} سحبة في كل دور)!",
    "cov_spells_plus50pct_and_aoe4": lambda v: f"عهد: العاصفة الصاعدة — تزيد أرقام جميع بطاقات السحر لديك بنسبة +50%، ومع كل سحر تلعبه تتلقى جميع وحوش الخصم {v} ضرر جماعي!",
    "cov_all_spells_double_cast_and_disc2": lambda v: f"عهد حاسم: الصدى السحري الأبدي — كل بطاقة سحر تلعبها تُنفَّذ مرتين متتاليتين (×2) وتنخفض تكلفة كل بطاقات السحر في يدك بـ -{v} مانا (بحد أدنى 1)!",
}


def _ar_for_kind(kind: str, fx: str = "", cat: str = "") -> str:
    if kind in COV_KEY_AR:
        return COV_KEY_AR[kind]
    # 1. Check live engine Arabic glossary first (direct from Arena_Lab_V2)
    gl_hit = None
    if cat == "passive" and kind in _GL_PASSIVE:
        gl_hit = _GL_PASSIVE[kind][0]
    elif cat == "active" and kind in _GL_ACTIVE:
        gl_hit = _GL_ACTIVE[kind][0]
    elif cat == "spell" and kind in _GL_SPELL:
        gl_hit = _GL_SPELL[kind][0]
    else:
        for gl in (_GL_ACTIVE, _GL_PASSIVE, _GL_SPELL):
            if kind in gl:
                gl_hit = gl[kind][0]
                break

    base = _strip_latin_parens(gl_hit) if gl_hit else _strip_latin_parens(OP_KIND_AR.get(kind, ""))
    if not base:
        kl = kind.lower()
        if "copy" in kl or "clone" in kl or "mirror" in kl:
            base = "نسخ ومحاكاة"
        elif "steal" in kl or "theft" in kl:
            base = "سرقة بطاقة"
        elif "aoe" in kl:
            base = "تأثير جماعي"
        elif "heal" in kl or "regen" in kl:
            base = "شفاء وتجديد"
        elif "dmg" in kl or "strike" in kl or "blast" in kl:
            base = "ضرر مباشر"
        elif "burn" in kl:
            base = "حرق"
        elif "poison" in kl or "venom" in kl:
            base = "سم"
        elif "bleed" in kl:
            base = "نزيف"
        elif "freeze" in kl or "chill" in kl:
            base = "تجميد"
        elif "revive" in kl or "grave" in kl or "corpse" in kl:
            base = "مقبرة وبعث"
        elif "spawn" in kl or "summon" in kl or "token" in kl:
            base = "استدعاء"
        elif "mana" in kl:
            base = "مانا"
        elif "draw" in kl:
            base = "سحب أوراق"
        elif "buff" in kl or "aura" in kl:
            base = "تعزيز وهالة"
        else:
            base = "قدرة خاصة"
    if fx:
        fx_lbl = FX_AR.get(str(fx).lower(), "حالة خاصة")
        return f"{base} + {fx_lbl}"
    return base


def _norm_dict_items(d: dict[str, Any], ignore_keys: set[str] | None = None, defaults: dict[str, Any] | None = None) -> tuple[tuple[str, Any], ...]:
    ign = ignore_keys or set()
    defs = defaults or {}
    items = []
    for k in sorted(d.keys()):
        if k in ign:
            continue
        v = d[k]
        if v is None or v == "" or v is False or v == 0:
            continue
        if k in defs and v == defs[k]:
            continue
        if isinstance(v, list):
            v = tuple(v)
        elif isinstance(v, dict):
            v = tuple(sorted(v.items()))
        items.append((k, v))
    return tuple(items)


_PARAM_KEY_AR = {
    "v1": "قيمة 1",
    "v2": "قيمة 2",
    "pct": "نسبة %",
    "dur": "المدة (جولات)",
    "cost": "التكلفة",
    "cap": "السقف",
    "max_cost": "أقصى تكلفة",
    "count": "العدد",
    "cnt": "العدد",
    "fx": "تأثير",
    "draw": "سحب",
    "dmg": "ضرر",
    "heal": "شفاء",
    "hp": "حياة",
    "atk": "هجوم",
    "deff": "دفاع",
    "mana": "مانا",
}


def _fmt_params(items: tuple[tuple[str, Any], ...]) -> str:
    if not items:
        return "بدون قيم إضافية"
    parts = []
    for k, v in items:
        k_ar = COV_KEY_AR.get(k) or _PARAM_KEY_AR.get(k) or _ar_for_kind(k)
        if isinstance(v, bool):
            parts.append(k_ar if v else f"بدون {k_ar}")
        else:
            parts.append(f"{k_ar}: {v}")
    return " | ".join(parts)


def _classify_mechanic_family(cat: str, key: str, fx: str = "") -> tuple[str, str]:
    """Maps any mechanic key across Leaders/Covenants/Spells/Actives/Passives to a unified Arabic family (id, label)."""
    k = (key or "").lower()
    f = (fx or "").lower()
    # 1. Covenant Bindings (Self-imposed penalties/restrictions)
    if cat == "covenant" and not k.startswith(("cov_", "rew_")):
        if "hp" in k:
            return ("bind_hp", "قيد: خصم أو تقييد حياة القائد")
        if "tax" in k or "mana" in k:
            return ("bind_mana", "قيد: ضريبة مانا أو تقييد المانا")
        if "board" in k or "flank" in k:
            return ("bind_board", "قيد: تقييد خانات أو سقف الساحة")
        if "hand" in k or "discard" in k or "draw" in k:
            return ("bind_hand_draw", "قيد: تقييد اليد أو السحب أو الإلقاء")
        if "sac" in k or "ally_dmg" in k or "dies_eot" in k or "costs_2_def" in k or "poisoned" in k or "vuln" in k or "def_cap" in k or "pct_cut" in k or "atk_halved" in k or "freeze_self" in k:
            return ("bind_ally_weaken", "قيد: إضعاف أو تضحية أو ضرر ذاتي لوحوشك")
        if "skill" in k:
            return ("bind_skill", "قيد: منع أو تقييد المهارات النشطة")
        if "spell" in k:
            return ("bind_spell", "قيد: منع أو تقييد بطاقات السحر")
        if "attack" in k or "attacker" in k or "skip_every" in k:
            return ("bind_attack", "قيد: منع أو تقييد الهجوم القتالي")
        if "summon" in k or "monster" in k or "barrier" in k or "revive" in k:
            return ("bind_summon", "قيد: منع أو تقييد استدعاء الوحوش أو البعث")
        if "heal" in k or "dots" in k or "taunt" in k or "haste" in k or "env" in k or "leader" in k or "turn_limit" in k or "plays" in k:
            return ("bind_other_rule", "قيد: منع خاصية أو حد لعب/جولات")
        return (f"bind_{k}", f"قيد: {_ar_for_kind(k)}")

    # 2. Cross-category combat & gameplay families (Leaders + Covenants + Spells + Actives + Passives)
    if "reflect" in k or "ref50" in k:
        return ("fam_reflect", "عكس الضرر (50%)")
    if "haste" in k:
        return ("fam_haste", "السرعة الفورية (هجوم نفس الدور)")
    if "taunt" in k:
        return ("fam_taunt", "الاستفزاز أو تجاهل الاستفزاز")
    if "stealth" in k:
        return ("fam_stealth", "التخفي")
    if "evasion" in k or "evade" in k:
        return ("fam_evasion", "المراوغة أو كسر المراوغة")
    if "immune" in k or "ward" in k or "cleanse" in k:
        return ("fam_immune_cleanse", "الحصانة والمناعة والتطهير")
    if "poison" in k or f == "poison":
        return ("fam_poison", "السم وتأثيرات السم")
    if "bleed" in k or f == "bleed":
        return ("fam_bleed", "النزيف وتأثيرات النزيف")
    if "burn" in k or f == "burn":
        return ("fam_burn", "الحرق وتأثيرات الحرق")
    if "contagion" in k or f == "contagion":
        return ("fam_contagion", "العدوى وانتشار الأوبئة")
    if "dot" in k:
        return ("fam_dot_synergy", "تآزر الضرر المستمر (سم/نزيف/حرق/عدوى)")
    if "freeze" in k or f == "freeze":
        return ("fam_freeze", "التجميد")
    if "silence" in k or f == "silence":
        return ("fam_silence", "الصمت (تعطيل القدرات)")
    if "sleep" in k or f == "sleep" or "blind" in k or f == "blind" or "root" in k or f == "root" or "cc_dur" in k or "debuffs_plus1" in k:
        return ("fam_cc", "التعطيل والسيطرة (نوم/عمى/تثبيت/إطالة لعنات)")
    if "anti_heal" in k or f == "anti_heal" or "blocks_enemy_heal" in k:
        return ("fam_anti_heal", "منع العلاج")
    if "revive" in k or "grave" in k or "lich" in k or "corpse" in k or "death_return" in k or "ally_death" in k:
        return ("fam_grave_revive", "المقبرة والبعث والاسترجاع من الموتى")
    if "copy" in k or "clone" in k or "mirror" in k or "steal" in k or "phantom" in k or "echo" in k or "opp_deck" in k or "doppelganger" in k or "mind_control" in k:
        return ("fam_copy_steal", "النسخ والاستنساخ والسرقة والسيطرة")
    if "spawn" in k or "token" in k or "fill_t12" in k or "warrior_call" in k:
        return ("fam_swarm_spawn", "الاستدعاء التلقائي والتكاثر والقطيع")
    if "leech" in k or "siphon" in k:
        return ("fam_leech_siphon", "امتصاص الحياة وسحب الدم")
    if "heal" in k or "overheal" in k or "regen" in k or "uncap_hp" in k or "survive" in k:
        return ("fam_heal", "الشفاء والنجاة وإعادة الحياة")
    if "mana" in k or "disc" in k or "free_0m" in k or "half_cost" in k or "refund" in k or "aether" in k or "ramp" in k:
        return ("fam_mana", "المانا والتخفيض وتوليد الأثير")
    if "draw" in k or "topdeck" in k or "recall" in k or "bounce" in k:
        return ("fam_draw_bounce", "سحب البطاقات والإرجاع لليد")
    if "double_skill" in k or "skill_power" in k or "skills_usable_twice" in k or "skill_cost" in k or "skill_use" in k or "skill_dmg" in k or "skill_buff" in k or "single_skill" in k:
        return ("fam_skill_amp", "دعم وتضخيم وتكرار المهارات النشطة")
    if "spell" in k:
        return ("fam_spell_amp", "دعم وتضخيم وتكرار بطاقات السحر")
    if "exec" in k or "destroy" in k or "kill" in k:
        return ("fam_execute", "الإعدام الفوري وتأثيرات القتل")
    if "face" in k or "opp_leader" in k or "dmg_leader" in k or "overkill" in k:
        return ("fam_face_dmg", "الضرر المباشر لقائد الخصم والاختراق")
    if "aoe" in k or "cleave" in k or "sweep" in k:
        return ("fam_aoe", "الضرر الجماعي والهجوم الكاسح")
    if "barrier" in k or "split_dmg" in k or "cap15" in k or "strike_with_def" in k or "dmg_reduce" in k:
        return ("fam_defense", "الدفاع والحصن وتقليص الضرر والدروع")
    if "double_strike" in k or "2x" in k or "atk" in k or "def" in k or "buff" in k or "pack_aura" in k:
        return ("fam_stats_strike", "تعزيز الهجوم والدفاع أو الضربة المزدوجة")
    if "stance" in k:
        return ("fam_stance", "المواقف الخفية (أ / ب)")
    return (f"fam_{k}", _ar_for_kind(k, fx, cat=cat))


def analyze_engine_duplicates(cards_path: str = CARDS_V2_JSON, approved_ids: set[int] | None = None) -> dict[str, Any]:
    with open(cards_path, "r", encoding="utf-8") as f:
        cards = json.load(f).get("cards", [])
    if approved_ids is not None:
        cards = [c for c in cards if int(c.get("id", 0)) in approved_ids]

    # Each entry: (cat, sig_key) -> {"ar": str, "op_str": str, "params_str": str, "cards": list[dict], "exact_variants": set}
    exact_groups: dict[tuple[str, Any], dict[str, Any]] = {}
    effect_groups: dict[tuple[str, Any], dict[str, Any]] = {}
    family_groups: dict[str, dict[str, Any]] = {}
    self_duplicates: list[dict[str, Any]] = []

    def add_family(cat: str, key: str, fx: str, card_info: dict, variant_lbl: str) -> None:
        fid, flbl = _classify_mechanic_family(cat, key, fx)
        if fid not in family_groups:
            family_groups[fid] = {
                "cat": "all",
                "cats_seen": Counter(),
                "ar": flbl,
                "op_str": fid,
                "cards": [],
                "card_ids": set(),
                "variants": Counter(),
            }
        fg = family_groups[fid]
        fg["cats_seen"][cat] += 1
        rec_key = (card_info["id"], cat)
        if rec_key not in fg["card_ids"]:
            fg["card_ids"].add(rec_key)
            fg["cards"].append({**card_info, "matched_cat": cat, "matched_cat_ar": CAT_AR.get(cat, cat)})
        fg["variants"][f"[{CAT_AR.get(cat, cat)}] {variant_lbl}"] += 1

    def add_group(store: dict, cat: str, key: Any, ar_lbl: str, op_str: str, params_str: str, card_info: dict, exact_tag: str = "") -> None:
        gk = (cat, key)
        if gk not in store:
            store[gk] = {
                "cat": cat,
                "cat_ar": CAT_AR[cat],
                "ar": ar_lbl,
                "op_str": op_str,
                "params_str": params_str,
                "cards": [],
                "card_ids": set(),
                "variants": Counter(),
            }
        g = store[gk]
        if card_info["id"] not in g["card_ids"]:
            g["card_ids"].add(card_info["id"])
            g["cards"].append(card_info)
        if exact_tag:
            g["variants"][exact_tag] += 1

    for c in cards:
        tp = c.get("type", "")
        cid = int(c.get("id", 0))
        base_card = {
            "id": cid,
            "name": c.get("name", f"#{cid}"),
            "type": tp,
            "element": c.get("element_name", ""),
            "tribe": c.get("tribe_name", ""),
            "playstyle": c.get("playstyle_name", ""),
            "tier": c.get("tier", 0),
            "mana": c.get("mana", 0),
            "is_barrier": bool(c.get("is_barrier")),
            "is_evolving": bool(c.get("is_evolving")),
        }

        if tp == "monster":
            # Self-duplicate check on same card
            pk_cnt = Counter(x.get("kind", "") for x in c.get("passives", []) if x.get("kind"))
            ak_cnt = Counter(x.get("kind", "") for x in c.get("actives", []) if x.get("kind"))
            for kind, cnt in pk_cnt.items():
                if cnt > 1:
                    self_duplicates.append({**base_card, "cat": "passive", "kind": kind, "ar": _ar_for_kind(kind), "repeat": cnt})
            for kind, cnt in ak_cnt.items():
                if cnt > 1:
                    self_duplicates.append({**base_card, "cat": "active", "kind": kind, "ar": _ar_for_kind(kind), "repeat": cnt})

            for a in c.get("actives", []):
                kind = str(a.get("kind") or "")
                if not kind:
                    continue
                fx = str(a.get("fx") or "")
                cost = int(a.get("cost", 0) or 0)
                params = _norm_dict_items(a, ignore_keys={"kind"})
                ex_key = (kind, params)
                eff_key = (kind, fx, a.get("stance_id")) if kind in ("arm_stance_a", "arm_stance_b") else (kind, fx)
                ar_lbl = _ar_for_kind(kind, fx)
                if kind in ("arm_stance_a", "arm_stance_b") and a.get("stance_id") is not None:
                    ar_lbl = f"{ar_lbl} [Stance #{a.get('stance_id')}]"
                p_str = _fmt_params(params)
                c_rec = {**base_card, "op": a}
                add_group(exact_groups, "active", ex_key, ar_lbl, kind, f"مانا {cost} | {p_str}", c_rec)
                add_group(effect_groups, "active", eff_key, ar_lbl, kind + (f" ({fx})" if fx else ""), "", c_rec, exact_tag=f"مانا {cost} ({p_str})")
                add_family("active", kind, fx, c_rec, ar_lbl)

            for ps in c.get("passives", []):
                kind = str(ps.get("kind") or "")
                if not kind:
                    continue
                fx = str(ps.get("fx") or "")
                params = _norm_dict_items(ps, ignore_keys={"kind"})
                ex_key = (kind, params)
                eff_key = (kind, fx)
                ar_lbl = _ar_for_kind(kind, fx)
                p_str = _fmt_params(params)
                c_rec = {**base_card, "op": ps}
                add_group(exact_groups, "passive", ex_key, ar_lbl, kind, p_str, c_rec)
                add_group(effect_groups, "passive", eff_key, ar_lbl, kind + (f" ({fx})" if fx else ""), "", c_rec, exact_tag=p_str)
                add_family("passive", kind, fx, c_rec, ar_lbl)

        elif tp == "spell":
            so = c.get("spell_ops") or {}
            kind = str(so.get("kind") or "")
            if not kind:
                continue
            fx = str(so.get("fx") or "")
            mana = int(c.get("mana", 0) or 0)
            params = _norm_dict_items(so, ignore_keys={"kind"})
            ex_key = (mana, kind, params)
            eff_key = (kind, fx)
            ar_lbl = _ar_for_kind(kind, fx)
            p_str = _fmt_params(params)
            c_rec = {**base_card, "op": so}
            add_group(exact_groups, "spell", ex_key, ar_lbl, kind, f"مانا {mana} | {p_str}", c_rec)
            add_group(effect_groups, "spell", eff_key, ar_lbl, kind + (f" ({fx})" if fx else ""), "", c_rec, exact_tag=f"مانا {mana} ({p_str})")
            add_family("spell", kind, fx, c_rec, ar_lbl)

        elif tp == "covenant":
            co = c.get("covenant_ops") or {}
            mana = int(c.get("mana", 0) or 0)
            params = _norm_dict_items(co, ignore_keys={"style", "tier"}, defaults=COV_DEFAULTS)
            for ck, cv in params:
                fn = COV_KEY_FMT.get(ck)
                ar_k = fn(cv) if (fn is not None and not isinstance(cv, bool)) else _ar_for_kind(ck)
                ex_key = (ck, cv)
                eff_key = ck
                c_rec = {**base_card, "op": {ck: cv}}
                add_group(exact_groups, "covenant", ex_key, ar_k, ck, f"مانا {mana}", c_rec)
                add_group(effect_groups, "covenant", eff_key, ar_k, ck, "", c_rec, exact_tag=f"{cv}")
                add_family("covenant", ck, "", c_rec, ar_k[:48])

        elif tp == "leader":
            lo = c.get("leader_ops") or {}
            slots = _iter_leader_slots(lo)
            if slots:
                for slot_lbl, lk, lp in slots:
                    ex_key = (lk, lp)
                    eff_key = lk
                    ar_lbl = _fmt_leader_slot_ar(lk, lp)
                    p_str = _fmt_params(lp)
                    c_rec = {**base_card, "op": {"kind": lk, **dict(lp)}, "slot_lbl": slot_lbl}
                    add_group(exact_groups, "leader", ex_key, ar_lbl, lk, p_str, c_rec)
                    add_group(effect_groups, "leader", eff_key, ar_lbl, lk, "", c_rec, exact_tag=p_str)
                    add_family("leader", lk, "", c_rec, ar_lbl[:48])
            else:
                params = _norm_dict_items(lo, ignore_keys={"tribe", "style", "subfaction_id", "subfaction_bonus_pct"})
                eff_keys = tuple(k for k, _ in params)
                ex_key = params
                eff_key = eff_keys
                op_name = " + ".join(eff_keys) if eff_keys else "empty_leader"
                ar_lbl = " + ".join(_ar_for_kind(k) for k in eff_keys) if eff_keys else "قائد بدون أورا"
                p_str = _fmt_params(params)
                c_rec = {**base_card, "op": lo}
                add_group(exact_groups, "leader", ex_key, ar_lbl, op_name, p_str, c_rec)
                add_group(effect_groups, "leader", eff_key, ar_lbl, op_name, "", c_rec, exact_tag=p_str)

    def finalize(store: dict, is_effect_branch: bool) -> list[dict[str, Any]]:
        rows = []
        for g in store.values():
            cnt = len(g["cards"])
            if is_effect_branch:
                v_cnt = len(g["variants"])
                top_v = ", ".join(f"{k} (×{n})" for k, n in g["variants"].most_common(3))
                detail = f"{v_cnt} صيغة/رقم مختلف — أمثلة: {top_v}"
            else:
                detail = g["params_str"]
            rows.append({
                "count": cnt,
                "cat": g["cat"],
                "cat_ar": g["cat_ar"],
                "ar": g["ar"],
                "op_str": g["op_str"],
                "detail": detail,
                "cards": sorted(g["cards"], key=lambda x: x["id"]),
            })
        rows.sort(key=lambda r: (-r["count"], r["cat"], r["op_str"]))
        return rows

    exact_rows = finalize(exact_groups, False)
    effect_rows = finalize(effect_groups, True)
    family_rows = []
    for fg in family_groups.values():
        cnt = len(fg["cards"])
        cats_summary = " + ".join(f"{CAT_AR.get(k, k)} ×{n}" for k, n in fg["cats_seen"].most_common())
        top_v = " | ".join(f"{k}" for k, _ in fg["variants"].most_common(2))
        family_rows.append({
            "count": cnt,
            "cat": "all" if len(fg["cats_seen"]) > 1 else next(iter(fg["cats_seen"])),
            "cats_set": set(fg["cats_seen"].keys()),
            "cat_ar": cats_summary,
            "ar": fg["ar"],
            "op_str": f"{len(fg['variants'])} صيغة",
            "detail": top_v,
            "cards": sorted(fg["cards"], key=lambda x: x["id"]),
        })
    family_rows.sort(key=lambda r: (-r["count"], r["ar"]))

    # Inject engine-implemented mechanics that currently have 0 cards using them
    used_fx = set()
    for c in cards:
        for lst_k in ("actives", "passives"):
            for op in c.get(lst_k, []):
                if op.get("fx"):
                    used_fx.add(str(op["fx"]).lower())
                if op.get("kind"):
                    used_fx.add(str(op["kind"]).lower())
        so = c.get("spell_ops") or {}
        if so.get("fx"):
            used_fx.add(str(so["fx"]).lower())
        if so.get("kind"):
            used_fx.add(str(so["kind"]).lower())

    for fx_key, ar_lbl, desc in ENGINE_READY_MECHANICS:
        if fx_key not in used_fx:
            zero_row = {
                "count": 0,
                "cat": "ready_zero",
                "cat_ar": CAT_AR["ready_zero"],
                "ar": ar_lbl,
                "op_str": fx_key,
                "detail": desc,
                "cards": [],
            }
            exact_rows.append(zero_row)
            effect_rows.append(zero_row)

    return {
        "exact": exact_rows,
        "effect": effect_rows,
        "family": family_rows,
        "self_dups": self_duplicates,
    }


def build_duplicate_lookup(cards_path: str = CARDS_V2_JSON, approved_ids: set[int] | None = None) -> dict[str, Any]:
    """Builds O(1) exact & effect duplicate counts (filtered to approved_ids when provided)."""
    with open(cards_path, "r", encoding="utf-8") as f:
        cards = json.load(f).get("cards", [])
    if approved_ids is not None:
        cards = [c for c in cards if int(c.get("id", 0)) in approved_ids]

    exact_cnt: Counter = Counter()
    effect_cnt: Counter = Counter()
    stats_all_cnt: Counter = Counter()
    stats_tier_cnt: Counter = Counter()
    card_stats: dict[int, tuple[int, int, int]] = {}
    all_kinds: dict[str, set[str]] = {"active": set(), "passive": set(), "spell": set()}
    for fx_k, _, _ in ENGINE_READY_MECHANICS:
        all_kinds["active"].add(fx_k)
        all_kinds["passive"].add(fx_k)
        all_kinds["spell"].add(fx_k)

    for c in cards:
        tp = c.get("type", "")
        cid = int(c.get("id", 0))
        if tp == "monster":
            atk_v = int(c.get("atk", 0) or 0)
            def_v = int(c.get("def", c.get("deff", 0)) or 0)
            t_v = int(c.get("tier", 0) or 0)
            card_stats[cid] = (atk_v, def_v, t_v)
            stats_all_cnt[(atk_v, def_v)] += 1
            stats_tier_cnt[(t_v, atk_v, def_v)] += 1
            for a in c.get("actives", []):
                kind = str(a.get("kind") or "")
                if not kind:
                    continue
                all_kinds["active"].add(kind)
                fx = str(a.get("fx") or "")
                params = _norm_dict_items(a, ignore_keys={"kind"})
                exact_cnt[("active", kind, params)] += 1
                ek = (kind, fx, a.get("stance_id")) if kind in ("arm_stance_a", "arm_stance_b") else (kind, fx)
                effect_cnt[("active", ek)] += 1
            for ps in c.get("passives", []):
                kind = str(ps.get("kind") or "")
                if not kind:
                    continue
                all_kinds["passive"].add(kind)
                fx = str(ps.get("fx") or "")
                params = _norm_dict_items(ps, ignore_keys={"kind"})
                exact_cnt[("passive", kind, params)] += 1
                effect_cnt[("passive", (kind, fx))] += 1
        elif tp == "spell":
            so = c.get("spell_ops") or {}
            kind = str(so.get("kind") or "")
            if kind:
                all_kinds["spell"].add(kind)
                fx = str(so.get("fx") or "")
                mana = int(c.get("mana", 0) or 0)
                params = _norm_dict_items(so, ignore_keys={"kind"})
                exact_cnt[("spell", mana, kind, params)] += 1
                effect_cnt[("spell", (kind, fx))] += 1
        elif tp == "covenant":
            co = c.get("covenant_ops") or {}
            mana = int(c.get("mana", 0) or 0)
            params = _norm_dict_items(co, ignore_keys={"style", "tier"}, defaults=COV_DEFAULTS)
            for ck, cv in params:
                exact_cnt[("covenant", ck, cv)] += 1
                effect_cnt[("covenant", ck)] += 1
        elif tp == "leader":
            lo = c.get("leader_ops") or {}
            slots = _iter_leader_slots(lo)
            if slots:
                for _, lk, lp in slots:
                    exact_cnt[("leader", lk, lp)] += 1
                    effect_cnt[("leader", lk)] += 1
            else:
                params = _norm_dict_items(lo, ignore_keys={"tribe", "style", "subfaction_id", "subfaction_bonus_pct"})
                exact_cnt[("leader", params)] += 1
                effect_cnt[("leader", tuple(k for k, _ in params))] += 1

    return {
        "exact_cnt": exact_cnt,
        "effect_cnt": effect_cnt,
        "stats_all_cnt": stats_all_cnt,
        "stats_tier_cnt": stats_tier_cnt,
        "card_stats": card_stats,
        "all_kinds": {k: sorted(v) for k, v in all_kinds.items()},
    }


LEADER_PASSIVE_AR_FMT = {
    "turn_grant_blood_siphon_one": lambda v1, v2: "بداية كل دور: يمنح وحشاً واحداً من العشيرة (غير درع وبدون ليتش) سحب دم ذاتي (50%)",
    "sf_summon_perm_def": lambda v1, v2: f"كل وحش جديد من الفصيلة ينزل المعركة بعد القائد يكسب +{v1} دفاع دائم مرة واحدة",
    "kill_heal_self_and_leader": lambda v1, v2: f"عند قتل وحش للخصم: يستعيد القاتل +{v1} دفاع ويعالج القائد +{v2} حياة",
    "sf_kill_allies_perm_atk": lambda v1, v2: f"إذا كان القاتل من الفصيلة: يمنح باقي حلفائك +{v1} هجوم دائم",
    "summon_heal_leader_and_weakest": lambda v1, v2: f"عند استدعاء وحش من العشيرة: يعالج القائد +{v1} حياة وأضعف حليف +{v2} دفاع",
    "sf_turn_start_heal_def": lambda v1, v2: f"بداية كل دور: وحوش الفصيلة تستعيد +{v1} دفاع",
    "spell_heal_weakest_and_leader": lambda v1, v2: f"مع كل بطاقة سحر تلعبها: يعالج أضعف وحش من العشيرة +{v1} دفاع والقائد +{v2} حياة",
    "sf_turn_cleanse_one": lambda v1, v2: "مرة كل دور: يطهّر حليفاً من الفصيلة من كل اللعنات والتعطيل",
    "turn_grant_leech_one": lambda v1, v2: "بداية كل دور: يمنح وحشاً واحداً من العشيرة (غير درع وبدون سحب دم ذاتي) ليتش (25%)",
    "sf_turn_grant_blood_siphon_rand": lambda v1, v2: "بداية كل دور: يمنح وحشاً عشوائياً من الفصيلة (غير درع وبدون ليتش) سحب دم ذاتي (50%)",
    "survive_hit_heal_def": lambda v1, v2: f"عند نجاة وحش من العشيرة من ضربة (مرة كل دور): يستعيد +{v1} دفاع فوراً",
    "sf_survive_hit_perm_def": lambda v1, v2: f"وحوش الفصيلة تكسب +{v1} دفاع دائم عند النجاة من ضربة (مرة كل دور)",
    "turn_start_heal_leader": lambda v1, v2: f"بداية دورك: يعالج القائد +{v1} حياة",
    "sf_presence_bonus_leader_heal": lambda v1, v2: f"بوجود وحش من الفصيلة في ساحتك: يزيد علاج القائد بداية الدور +{v1} حياة إضافية",
    "turn_end_heal_all_tribe_def": lambda v1, v2: f"نهاية دورك: يعالج كل وحوش العشيرة في ساحتك +{v1} دفاع",
    "sf_turn_end_full_def_perm_atk": lambda v1, v2: f"نهاية دورك: إذا كان وحش من الفصيلة مكتمل الدفاع يكسب +{v1} هجوم دائم",
    # Sparta Leaders (8 Leaders — 16 unique passives)
    "turn_start_temp_mana_if_tribe": lambda v1, v2: f"بداية دورك (بوجود وحش من العشيرة): تحصل على +{v1} مانا إضافية لهذا الدور",
    "sf_opp_first_spell_tax": lambda v1, v2: f"بوجود وحش من الفصيلة: تزيد تكلفة أول بطاقة سحر يلعبها الخصم في دوره بـ +{v1} مانا",
    "kill_lock_opp_mana_once": lambda v1, v2: f"عند قتل وحش للخصم (مرة كل دور): قفل {v1} مانا على الخصم في دوره القادم",
    "sf_kill_discard_if_hand_4": lambda v1, v2: f"إذا كان القاتل من الفصيلة ويد الخصم فيها {v1}+ بطاقات: يُلقي الخصم بطاقة عشوائية",
    "first_tribe_summon_disc": lambda v1, v2: f"أول وحش من العشيرة تستدعيه في دورك تكلفته أقل بـ {v1} مانا (بحد أدنى 1)",
    "sf_summon_lock_or_disarm_opp": lambda v1, v2: "عند استدعاء وحش من الفصيلة: تُغلق الخانة المقابلة الفارغة لدور واحد، أو يُنزَع سلاح الوحش المقابل لدور واحد",
    "first_face_hit_draw": lambda v1, v2: f"أول مرة في دورك يضرب فيها وحش من العشيرة قائد الخصم مباشرة: تسحب {v1} بطاقة فوراً",
    "sf_face_hit_bank_mana": lambda v1, v2: f"إذا كان المهاجم من الفصيلة: يُخزّن لك +{v1} مانا إضافية تبدأ بها دورك القادم",
    "aura_opp_skill_tax": lambda v1, v2: f"بوجود وحش من العشيرة في ساحتك: تزيد تكلفة مهارات وحوش الخصم بـ +{v1} مانا",
    "sf_on_opp_skill_ping_leader": lambda v1, v2: f"كلما فعّل الخصم مهارة وبساحتك وحش من الفصيلة: يُلحق القائد {v1} ضرر بقائد الخصم (مرة واحدة)",
    "first_heavy_tribe_refund_mana": lambda v1, v2: f"أول وحش من العشيرة بتكلفة {v2}+ مانا تستدعيه في دورك: يسترد لك {v1} مانا فوراً",
    "sf_summon_silence_strongest_opp": lambda v1, v2: "إذا كان الوحش من الفصيلة: يُسكت أقوى وحش لدى الخصم لمدة دور واحد عند الاستدعاء",
    "outnumber_opp_first_monster_tax": lambda v1, v2: f"طوال ما وحوشك أكثر من الخصم وبساحتك وحش من العشيرة: تزيد تكلفة أول وحش للخصم بـ +{v1} مانا",
    "sf_bonus_vs_barrier": lambda v1, v2: f"وحوش الفصيلة تُلحق +{v1} ضرر إضافي عند مهاجمة الدروع",
    "opp_turn_death_hand_disc": lambda v1, v2: f"عند موت وحش من العشيرة في دور الخصم (مرة/جولة): تنخفض تكلفة بطاقة عشوائية في يدك بـ {v1} مانا",
    "sf_summon_root_opp": lambda v1, v2: "عند استدعاء وحش من الفصيلة: يُثبّت الوحش المقابل للخصم لمدة دور واحد",
    # Pyro Leaders (8 Leaders — 16 unique passives)
    "spell_ping_leader_if_tribe": lambda v1, v2: f"مع كل بطاقة سحر تلعبها وبساحتك وحش من العشيرة: يُلحق القائد {v1} ضرر مباشر بقائد الخصم",
    "sf_combat_splash_leader": lambda v1, v2: f"عند هجوم وحش من الفصيلة على وحش للخصم: يمتد +{v1} ضرر مباشر لقائد الخصم",
    "tribe_death_ping_leader": lambda v1, v2: f"عند موت أي وحش من العشيرة: يُلحق القائد {v1} ضرر مباشر بقائد الخصم",
    "sf_death_aoe_enemies": lambda v1, v2: f"إذا كان الميت من الفصيلة: يُلحق أيضاً {v1} ضرر بكل وحوش الخصم",
    "kill_ping_leader": lambda v1, v2: f"عندما يقتل وحش من العشيرة وحشاً للخصم: يُلحق القائد {v1} ضرر مباشر بقائد الخصم",
    "sf_kill_self_perm_atk": lambda v1, v2: f"إذا كان القاتل من الفصيلة: يكسب القاتل +{v1} هجوم دائم",
    "summon_ping_opp_or_leader": lambda v1, v2: f"عند استدعاء وحش من العشيرة: يُلحق {v1} ضرر بالوحش المقابل للخصم (أو {v1} بقائد الخصم إن كانت فارغة)",
    "sf_skill_power_bonus": lambda v1, v2: f"وحوش الفصيلة تُزاد قوة مهاراتها النشطة بـ +{v1} ضرر",
    "turn_end_ping_leader_if_tribe": lambda v1, v2: f"نهاية دورك (بوجود وحش من العشيرة): يُلحق القائد {v1} ضرر بقائد الخصم",
    "sf_attack_cleave_flat_once": lambda v1, v2: f"عند هجوم وحش من الفصيلة (مرة كل دور): يضرب الوحشين المجاورين للهدف بـ {v1} ضرر",
    "survive_hit_ping_leader_once": lambda v1, v2: f"كلما نجا وحش من العشيرة من ضربة (مرة كل دور): يُلحق القائد {v1} ضرر مباشر بقائد الخصم",
    "sf_combat_25pct_leader_no_barrier": lambda v1, v2: f"عند هجوم وحش من الفصيلة على وحش (غير درع): يسبّب {v1}% من ضرره القتالي لقائد الخصم أيضاً (ولو درع لا)",
    "turn_start_aoe_enemies_if_tribe": lambda v1, v2: f"بداية دورك (بوجود وحش من العشيرة): يُلحق القائد {v1} ضرر بكل وحوش الخصم",
    "sf_bonus_burn_dmg": lambda v1, v2: f"بوجود وحش من الفصيلة: يتلقى كل عدو محترق +{v1} ضرر حرق إضافي كل دور",
    "first_tribe_summon_burn_opp": lambda v1, v2: f"أول وحش من العشيرة تستدعيه في دورك: يُصيب الوحش المقابل للخصم بالحرق ({v1} ضرر لمدة دورين)",
    "sf_summon_burn_other_or_burst": lambda v1, v2: f"إذا كان من الفصيلة: يُشعل أيضاً وحشاً عشوائياً آخر لدى الخصم بالحرق (أو +{v1} ضرر فوري إن كان محترقاً)",
    # Viper Leaders (8 Leaders — 16 unique passives)
    "tribe_attack_bleed": lambda v1, v2: f"عند هجوم وحش من العشيرة على وحش للخصم (غير درع): يُصيبه بالنزيف ({v1} أدوار)",
    "sf_bonus_vs_bleeding": lambda v1, v2: f"إذا هاجم وحش من الفصيلة عدواً نازفاً بالفعل: يُلحق به +{v1} ضرر قتالي إضافي",
    "first_tribe_summon_poison_opp": lambda v1, v2: "أول وحش من العشيرة تستدعيه في دورك: يُصيب الوحش المقابل للخصم بالسم",
    "sf_summon_weaken_opp_perm": lambda v1, v2: f"عند استدعاء وحش من الفصيلة: يُضعِف هجوم الوحش المقابل بـ -{v1} هجوم دائم (-{v2} إذا كان مسموماً أو نازفاً)",
    "tribe_attack_poison": lambda v1, v2: "عند هجوم وحش من العشيرة على وحش للخصم: يُصيبه بالسم",
    "sf_bonus_poison_dmg": lambda v1, v2: f"بوجود وحش من الفصيلة في ساحتك: يتلقى كل عدو مسموم +{v1} ضرر سم إضافي كل دور",
    "turn_start_poison_strongest_opp": lambda v1, v2: f"بداية دورك (بوجود وحش من العشيرة): يُصيب القائد أقوى وحش غير مسموم لدى الخصم بالسم (أو يضربه بـ {v1} إن كان الكل مسموماً)",
    "sf_immune_poison_bleed": lambda v1, v2: "وحوش الفصيلة محصّنة ضد السم والنزيف تماماً",
    "tribe_death_bleed_killer_or_strongest": lambda v1, v2: f"عند موت وحش من العشيرة: يُصيب القائد قاتله أو أقوى عدو (غير درع) بالنزيف ({v1} أدوار)",
    "sf_attack_dot_heal_self": lambda v1, v2: f"عند هجوم وحش من الفصيلة على عدو مسموم أو نازف: يستعيد المهاجم +{v1} دفاع",
    "turn_end_ping_poison_bleed_enemies": lambda v1, v2: f"نهاية دورك (بوجود وحش من العشيرة): يُلحق القائد {v1} ضرر بكل عدو مصاب بالسم أو النزيف",
    "sf_summon_corrode_opp_max_def": lambda v1, v2: f"عند استدعاء وحش من الفصيلة: يُنقص الحد الأقصى لدفاع الوحش المقابل بـ -{v1} (بحد أدنى 1)",
    "spell_poison_random_opp": lambda v1, v2: "مع كل بطاقة سحر تلعبها وبساحتك وحش من العشيرة: يُصيب القائد عدواً عشوائياً بالسم",
    "sf_dot_tick_heal_weakest_once": lambda v1, v2: f"بوجود وحش من الفصيلة (مرة كل دور): عند تضرر عدو من السم أو النزيف، يُعالج أضعف حليف لديك +{v1} دفاع",
    "survive_hit_contagion_attacker_once": lambda v1, v2: f"عند نجاة وحش من العشيرة من ضربة (مرة كل دور): يُصيب المهاجم (غير درع) بالعدوى ({v1} أدوار)",
    "sf_dot_enemy_death_ping_leader": lambda v1, v2: f"بوجود وحش من الفصيلة: عند موت أي عدو مسموم أو نازف أو مصاب بالعدوى، يُلحق القائد {v1} ضرر بقائد الخصم",
    # Bastion Leaders (8 Leaders — 16 unique passives)
    "aura_reduce_leader_dmg_if_tribe": lambda v1, v2: f"بوجود وحش من العشيرة في ساحتك: يتقلّص الضرر المباشر الموجّه لقائدك بـ -{v1} لكل ضربة (بحد أدنى 1)",
    "sf_dmg_reduce_flat": lambda v1, v2: f"وحوش الفصيلة تكسب تقليل ضرر قتالي -{v1} ضد كل ضربة تتلقاها",
    "tribe_reflect_flat": lambda v1, v2: f"بوجود وحش من العشيرة في ساحتك: وحوش العشيرة تعكس {v1} ضرر على كل مهاجم يضربها",
    "sf_on_attacked_weaken_attacker_perm": lambda v1, v2: f"إذا هاجم عدو وحشاً من الفصيلة: يتلقى المهاجم إضعافاً بـ -{v1} هجوم دائم",
    "tribe_summon_perm_def": lambda v1, v2: f"عند استدعاء وحش من العشيرة: يكسب +{v1} دفاع دائم",
    "sf_skill_dmg_cap": lambda v1, v2: f"وحوش الفصيلة لا تتلقى ضرراً من المهارات النشطة للخصم أكثر من {v1} نقاط في الضربة الواحدة",
    "aura_barrier_summon_perm_def": lambda v1, v2: f"بوجود وحش من العشيرة في ساحتك: دروعك وحواجزك تكسب +{v1} دفاع دائم عند نزولها",
    "sf_grant_taunt_if_no_stealth": lambda v1, v2: "وحوش الفصيلة تكسب الاستفزاز تلقائياً (ما لم تمتلك تخفياً)",
    "tribe_anchor_immune_bounce": lambda v1, v2: "كل وحش من العشيرة في ساحتك محصّن ضد الإرجاع لليد والنقل القسري",
    "sf_turn_end_weakest_ally_perm_def": lambda v1, v2: f"نهاية دورك (بوجود وحش من الفصيلة): يكسب أضعف حليف لديك +{v1} دفاع دائم",
    "aura_reduce_spell_skill_dmg_if_tribe": lambda v1, v2: f"بوجود وحش من العشيرة في ساحتك: يتقلّص ضرر السحر والمهارات الموجّه لوحوشك بـ -{v1} لكل ضربة (بحد أدنى 1)",
    "sf_immune_burn_freeze": lambda v1, v2: "وحوش الفصيلة محصّنة ضد الحرق والتجميد تماماً",
    "tribe_attack_survive_perm_def": lambda v1, v2: f"عندما يهاجم وحش من العشيرة ثم ينجو من القتال: يكسب +{v1} دفاع دائم",
    "sf_first_summon_ability_immune_1t": lambda v1, v2: "أول وحش من الفصيلة تستدعيه في دورك: يكسب حصانة ضد المهارات النشطة للخصم لمدة دور واحد",
    "turn_start_strongest_tribe_perm_def": lambda v1, v2: f"بداية دورك (بوجود وحش من العشيرة): يكسب أقوى وحش من العشيرة لديك +{v1} دفاع دائم",
    "sf_on_ally_skill_dmg_reflect_leader": lambda v1, v2: f"بوجود وحش من الفصيلة: كلما تلقى حليف لديك ضرراً من مهارة نشطة للخصم، يعكس القائد {v1} ضرر على الوحش الفاعل",
    # Mirage Leaders (8 Leaders — 16 unique passives)
    "face_hit_steal_opp_deck_every_2t": lambda v1, v2: "أول مرة كل دورين يضرب فيها وحش من العشيرة قائد الخصم مباشرة: يسرق بطاقة عشوائية حقيقية من مجموعة الخصم إلى يدك",
    "sf_death_plant_spy": lambda v1, v2: f"عند موت وحش من الفصيلة: يزرع جاسوساً ({v1} هجوم / {v2} دفاع) في خانة فارغة عند الخصم",
    "first_copied_play_refund_draw": lambda v1, v2: f"أول بطاقة منسوخة أو مسروقة تلعبها في دورك (بوجود وحش من العشيرة): تسترد {v1} مانا وتسحب 1 بطاقة",
    "sf_summon_copy_opp_deck_once": lambda v1, v2: "عند استدعاء وحش من الفصيلة (مرة/دور): ينسخ بطاقة عشوائية من مجموعة الخصم إلى يدك",
    "summon_steal_or_copy_opp_hand_2t": lambda v1, v2: f"عند استدعاء وحش من العشيرة (مرة كل دورين): يسرق بطاقة عشوائية من يد الخصم إذا كان لديه {v1}+ بطاقات (وإلا ينسخها فقط)",
    "sf_opp_extra_draw_copy_once": lambda v1, v2: "بوجود وحش من الفصيلة (مرة/دور): كلما سحب الخصم بطاقة إضافية (غير سحب بداية الدور)، تُنسَخ نفس البطاقة إلى يدك",
    "first_tribe_summon_stealth_1t": lambda v1, v2: "أول وحش من العشيرة تستدعيه في دورك: يكسب التخفي لمدة دور واحد (ما لم يمتلك استفزازاً)",
    "sf_attack_steal_perm_buffs": lambda v1, v2: "عند هجوم وحش من الفصيلة على وحش للخصم: يسرق منه كل بفات الهجوم والدفاع الإيجابية الدائمة وينقلها لنفسه",
    "tribe_evasion_pct": lambda v1, v2: f"بوجود وحش من العشيرة في ساحتك: وحوش العشيرة تكسب +{v1}% مراوغة",
    "sf_kill_gain_stealth_1t": lambda v1, v2: "عند قتل وحش من الفصيلة لوحش للخصم: يكسب القاتل التخفي لمدة دور واحد (ما لم يمتلك استفزازاً)",
    "opp_first_spell_mirror_to_hand": lambda v1, v2: f"أول مرة كل دور يلعب الخصم بطاقة سحر (بوجود وحش من العشيرة): تنعكس نفس التعويذة كنسخة في يدك بتكلفة أقل بـ {v1} مانا",
    "sf_survive_spawn_mirror_token_once": lambda v1, v2: f"عند نجاة وحش من الفصيلة من ضربة (مرة/دور): ينشطر ويستدعي توأماً وهمياً ({v1} هجوم / {v2} دفاع) في خانة فارغة",
    "turn_start_2t_copy_opp_grave": lambda v1, v2: "بداية دورك كل دورين (بوجود وحش من العشيرة): يضع نسخة طيف من آخر وحش مات في مقبرة الخصم بيدك",
    "sf_attack_blind_1t": lambda v1, v2: "عند هجوم وحش من الفصيلة على وحش للخصم (غير درع): يُلقي عليه العمى لمدة دور واحد",
    "survive_hit_adapt_atk_once": lambda v1, v2: f"عندما ينجو وحش من العشيرة من ضربة عدو (مرة/دور): يتكيّف ويكسب +{v1} هجوم دائم (بحد أقصى ما لدى المهاجم)",
    "sf_attack_steal_perm_def": lambda v1, v2: f"عند هجوم وحش من الفصيلة على وحش للخصم: يسرق {v1} دفاع دائم من الهدف ويعطيهما لنفسه",
    # Hive Leaders (8 Leaders — 16 unique passives)
    "aura_3plus_board_tribe_atk": lambda v1, v2: f"طالما لديك 3+ وحوش في الساحة: تكسب وحوش العشيرة هالة +{v1} هجوم مستمرة",
    "sf_first_summon_haste": lambda v1, v2: "أول وحش من الفصيلة تستدعيه في دورك: يكسب سرعة فورية يهاجم بها في نفس دور نزوله",
    "spell_2t_spawn_sf_t1_vanilla": lambda v1, v2: "عند لعب بطاقة سحر وبساحتك وحش من العشيرة (مرة كل دورين): يستدعي وحش تاير 1 أو 2 عشوائياً من الفصيلة بأرقامه وقدراته الكاملة",
    "sf_on_ally_summon_buff_adj": lambda v1, v2: f"كلما نزل وحش جديد في ساحتك وبها وحش من الفصيلة: يكسب كل وحش مجاور له +{v1} هجوم و +{v2} دفاع دائم",
    "second_tribe_summon_allies_perm_atk": lambda v1, v2: f"عند استدعاء ثاني وحش من العشيرة في نفس الدور (مرة/دور): يكسب كل حلفائك في الساحة +{v1} هجوم دائم",
    "sf_death_draw_monster_once": lambda v1, v2: "عند موت وحش من الفصيلة (مرة/دور): تسحب بطاقة وحش من مجموعتك لإمداد الجيش",
    "aura_pack_atk_per_other_ally": lambda v1, v2: f"كل وحش من العشيرة يكسب هالة +{v1} هجوم مستمرة عن كل حليف آخر معه في الساحة",
    "sf_kill_spawn_sf_t1_vanilla_once": lambda v1, v2: "عند قتل وحش من الفصيلة لوحش للخصم (مرة/دور): يستدعي وحش تاير 1 أو 2 عشوائياً من الفصيلة بأرقامه وقدراته الكاملة",
    "aura_3plus_board_aoe_reduce_50": lambda v1, v2: f"طالما لديك 3+ وحوش في الساحة (منها وحش من العشيرة): يتقلّص ضرر الهجمات الجماعية على وحوشك بنسبة {v1}%",
    "sf_attack_swarm4_ping_per_ally_once": lambda v1, v2: f"عند هجوم وحش من الفصيلة وبساحتك 4+ وحوش (مرة/دور): يُلحق القائد {v1} ضرر بقائد الخصم عن كل حليف آخر لديك",
    "summon_adj_ally_perm_atk_def": lambda v1, v2: f"عند استدعاء وحش من العشيرة في خانة مجاورة لحليف آخر: يكسب الوحش المستدعى +{v1} هجوم و +{v2} دفاع دائم",
    "sf_t2_cost_1": lambda v1, v2: f"وحوش الفصيلة من تاير 2 (2 مانا): تُستدعى بتكلفة {v1} مانا فقط",
    "tribe_nontoken_death_split_50_once": lambda v1, v2: f"أول مرة كل دور يموت فيها وحش من العشيرة (غير تابع): يستدعي مكانه نسخة مقاتلة منه بـ {v1}% من هجومه ودفاعه الأساسي وبقدراته الكاملة",
    "sf_turn_end_swarm4_allies_perm_def": lambda v1, v2: f"نهاية دورك (بوجود وحش من الفصيلة وكان لديك 4+ وحوش): يكسب كل حلفائك +{v1} دفاع دائم",
    "turn_start_le2_spawn_tribe_t1_vanilla": lambda v1, v2: f"بداية دورك (بوجود وحش من العشيرة وكان لديك {v1} وحوش أو أقل): يستدعي وحش تاير 1 أو 2 عشوائياً من العشيرة بأرقامه وقدراته الكاملة",
    "sf_ally_death_strongest_perm_atk_def_once": lambda v1, v2: f"عند موت أي حليف في ساحتك وبها وحش من الفصيلة (مرة/دور): يكسب أقوى وحش من الفصيلة +{v1} هجوم و +{v2} دفاع دائم",
    # Reaper Leaders (8 Leaders — 16 unique passives)
    "tribe_death_return_rand_spell_once": lambda v1, v2: "عند موت وحش من العشيرة (مرة/دور): يُرجع سحراً عشوائياً من مقبرتك إلى يدك",
    "sf_spell_if_3grave_spells_refund_ping": lambda v1, v2: f"مع كل بطاقة سحر تلعبها وبساحتك وحش من الفصيلة (مرة/دور): إذا كان في مقبرتك 3+ بطاقات سحر، تسترد {v1} مانا ويُلحق القائد {v2} ضرر بقائد الخصم",
    "opp_death_revive_t12_if_tribe_once": lambda v1, v2: f"عند موت وحش للخصم وبساحتك وحش من العشيرة (مرة/دور): يُبعَث وحش عشوائي (تاير 1 أو {v1}) من مقبرتك للساحة بأرقامه وقدراته الكاملة",
    "sf_kill_perm_def_and_3grave_draw": lambda v1, v2: f"عند قتل وحش من الفصيلة لوحش للخصم: يكسب القاتل +{v1} دفاع دائم، وإذا كان في مقبرتك {v2}+ وحوش تسحب 1 بطاقة (مرة/دور)",
    "tribe_revived_perm_atk_def": lambda v1, v2: f"أي وحش من العشيرة يُبعَث من المقبرة إلى الساحة (بسحر أو مهارة أو قائد): يكسب +{v1} هجوم و +{v2} دفاع دائم فوراً",
    "sf_first_death_return_hand_disc": lambda v1, v2: f"أول مرة كل دور يموت فيها وحش من الفصيلة: يعود إلى يدك بتكلفة أقل بـ {v1} مانا",
    "turn_start_2t_return_best_tribe_grave": lambda v1, v2: f"بداية دورك كل دورين (بوجود وحش من العشيرة في ساحتك): يُرجع أميز وحش من العشيرة في مقبرتك إلى يدك بتكلفة أقل بـ {v1} مانا",
    "sf_on_grave_recover_draw_once": lambda v1, v2: "كلما أُعيدت بطاقة من مقبرتك لليد أو بُعث وحش من مقبرتك وبساحتك وحش من الفصيلة (مرة/دور): تسحب 1 بطاقة",
    "tribe_summon_entomb_perm_atk_def_once": lambda v1, v2: f"عند استدعاء وحش من العشيرة (مرة/دور): يدفن أعلى وحش من مجموعتك مباشرة إلى مقبرتك، ويكسب الوحش المستدعى +{v1} هجوم و +{v2} دفاع دائم",
    "sf_death_weaken_strongest_opp_grave5": lambda v1, v2: f"عند موت وحش من الفصيلة: يُضعِف هجوم أقوى عدو في ساحة الخصم بـ -{v1} هجوم دائم (وتصبح -{v2} إذا كان في مقبرتك 5+ وحوش)",
    "tribe_death_disc_priciest_hand_once": lambda v1, v2: f"عند موت وحش من العشيرة (مرة/دور): تنخفض تكلفة أغلى وحش من العشيرة في يدك بـ -{v1} مانا (بحد أدنى 1)",
    "sf_summon_scale_tribe_grave_perm": lambda v1, v2: f"عند استدعاء وحش من الفصيلة: يكسب +{v1} هجوم و +{v1} دفاع دائم عن كل 2 وحوش من العشيرة في مقبرتك (بحد أقصى +{v2}/+{v2})",
    "aura_tribe_grave_scale_atk_def": lambda v1, v2: f"كل وحش من العشيرة يكسب هالة +{v1} هجوم و +{v1} دفاع مستمرة عن كل 2 وحوش في مقبرتك (بحد أقصى +{v2}/+{v2})",
    "sf_death_weakest_ally_perm_atk": lambda v1, v2: f"عند موت وحش من الفصيلة: ينقل إرثه لأضعف حليف في ساحتك فيكسب +{v1} هجوم دائم",
    "tribe_death_2t_30pct_atk_strike_heal": lambda v1, v2: f"أول مرة كل دورين يموت فيها وحش من العشيرة: يُلحق القائد {v1}% من هجومه الأساسي بالوحش المقابل (أو بقائد الخصم إن كانت فارغة) ويعالج قائدك بنفس القيمة",
    "sf_turn_start_3grave_first_spell_disc": lambda v1, v2: f"بداية دورك (بوجود وحش من الفصيلة وكان في مقبرتك {v2}+ وحوش): تنخفض تكلفة أول بطاقة سحر تلعبها هذا الدور بـ -{v1} مانا",
    # Tactician Leaders (8 Leaders — 16 unique passives)
    "tribe_skill_buff_heal_amp": lambda v1, v2: f"تضخيم مهارات الدعم: أي مهارة نشطة لوحش من العشيرة تمنح هجوماً أو دفاعاً أو علاجاً تزيد قيمتها بـ +{v1} إضافية",
    "sf_skill_use_self_def_and_leader_heal_once": lambda v1, v2: f"عند تفعيل مهارة نشطة لوحش من الفصيلة (مرة في دورك): يكسب الفاعل +{v1} دفاع دائم ويُعالج القائد +{v2} حياة",
    "tribe_skill_use_draw_once": lambda v1, v2: f"عند تفعيل مهارة نشطة لوحش من العشيرة (مرة في دورك): تسحب {v1} بطاقة",
    "sf_first_skill_recast_once": lambda v1, v2: "أول مهارة نشطة يُفعّلها وحش من الفصيلة في دورك: يُسمح بإعادة تفعيل نفس المهارة مرة ثانية في نفس الدور (بدفع تكلفتها بالمانا)",
    "first_tribe_skill_cost_disc": lambda v1, v2: f"أول مهارة نشطة يُفعّلها وحش من العشيرة في دورك: تكلفتها أقل بـ -{v1} مانا (بحد أدنى 0)",
    "sf_flank_1_6_aura_atk": lambda v1, v2: f"وحوش الفصيلة في الخانتين الطرفيتين (الأجنحة: الخانة 1 و 6) تكسب هالة +{v1} هجوم مستمرة",
    "tribe_skill_cc_dur_plus_1": lambda v1, v2: f"إطالة مدة المهارات: أي مهارة نشطة لوحش من العشيرة تُلحق تجميداً أو إسكاتاً أو تثبيتاً أو عمى أو نوماً أو منع علاج تزيد مدتها بـ +{v1} جولة إضافية",
    "sf_skill_use_weaken_strongest_opp_once": lambda v1, v2: f"عند تفعيل مهارة نشطة لوحش من الفصيلة (مرة في دورك): يُضعِف هجوم أقوى عدو في ساحة الخصم بـ -{v1} هجوم دائم",
    "tribe_skill_dmg_bonus": lambda v1, v2: f"زيادة ضرر المهارات: كل مهارات الضرر النشطة لوحوش العشيرة يُزاد ضررها بـ +{v1} ضرر إضافي",
    "sf_skill_use_next_summon_disc_once": lambda v1, v2: f"عند تفعيل مهارة نشطة لوحش من الفصيلة (مرة في دورك): تنخفض تكلفة أول وحش تستدعيه هذا الدور بـ -{v1} مانا (بحد أدنى 1)",
    "tribe_post_skill_attack_bonus_once": lambda v1, v2: f"أول مرة في دورك يهاجم فيها وحش من العشيرة بعد أن فعّل مهارة نشطة في نفس الدور: يُلحق +{v1} ضرر قتالي إضافي",
    "sf_skill_use_self_perm_atk_def_once": lambda v1, v2: f"عند تفعيل مهارة نشطة لوحش من الفصيلة (مرة في دورك): يكسب الفاعل +{v1} هجوم دائم و +{v2} دفاع دائم",
    "tribe_skill_use_refund_mana_once": lambda v1, v2: f"عند تفعيل مهارة نشطة لوحش من العشيرة (مرة في دورك): تسترد {v1} مانا فوراً",
    "sf_center_3_4_aura_atk_def": lambda v1, v2: f"وحوش الفصيلة في خانتي القلب (الوسط: الخانة 3 و 4) تكسب هالة +{v1} هجوم و +{v2} دفاع مستمرة",
    "second_skill_turn_allies_perm_atk_def": lambda v1, v2: f"عند تفعيل ثاني مهارة نشطة في نفس الدور (بوجود وحش من العشيرة — مرة في دورك): يكسب كل حلفائك في الساحة +{v1} هجوم و +{v2} دفاع دائم",
    "sf_3plus_abilities_aura_atk_def": lambda v1, v2: f"وحوش الفصيلة التي تمتلك 3+ قدرات إجمالاً (باسف + سكيل) تكسب هالة +{v1} هجوم و +{v2} دفاع مستمرة",
    # Arcane Leaders (8 Leaders — 16 unique passives)
    "tribe_spell_buff_heal_amp": lambda v1, v2: f"تضخيم سحر الدعم: أي بطاقة سحر تلعبها وبساحتك وحش من العشيرة وتمنح هجوماً أو دفاعاً أو علاجاً تزيد قيمتها بـ +{v1} إضافية",
    "sf_first_summon_spell_immune_1t": lambda v1, v2: "أول وحش من الفصيلة تستدعيه في دورك: يكسب حصانة ضد بطاقات سحر الخصم لمدة جولة واحدة",
    "tribe_spell_cc_dur_plus_1": lambda v1, v2: f"إطالة مدة السحر: أي بطاقة سحر تلعبها وبساحتك وحش من العشيرة وتُلحق تجميداً أو إسكاتاً أو تثبيتاً أو عمى أو نوماً أو منع علاج تزيد مدتها بـ +{v1} جولة إضافية",
    "sf_spell_ping_debuffed_enemies_once": lambda v1, v2: f"مع كل بطاقة سحر تلعبها وبساحتك وحش من الفصيلة (مرة في دورك): يُلحق القائد {v1} ضرر بكل عدو مصاب بتعطيل أو لعنة",
    "aura_tribe_spell_power": lambda v1, v2: f"قوة السحر: طالما لديك وحش من العشيرة في الساحة، يُزاد ضرر كل بطاقات السحر لديك بـ +{v1} ضرر إضافي",
    "sf_hand_spells_aura_atk": lambda v1, v2: f"كل وحش من الفصيلة في ساحتك يكسب هالة +{v1} هجوم مستمرة عن كل بطاقة سحر في يدك (بحد أقصى +{v2} هجوم)",
    "first_spell_disc_if_tribe": lambda v1, v2: f"أول بطاقة سحر تلعبها في دورك (بوجود وحش من العشيرة): تكلفتها أقل بـ -{v1} مانا (بحد أدنى 0)",
    "sf_summon_draw_spell_once": lambda v1, v2: "عند استدعاء وحش من الفصيلة (مرة في دورك): تسحب بطاقة سحر عشوائية مباشرة من مجموعتك إلى يدك",
    "second_spell_aoe_enemies_once": lambda v1, v2: f"مطر السحر (كومبو): عند لعب ثاني بطاقة سحر في نفس الدور (بوجود وحش من العشيرة — مرة في دورك): يُلحق القائد {v1} ضرر جماعي بكل وحوش الخصم",
    "sf_spell_strongest_perm_atk_def_once": lambda v1, v2: f"عند لعب بطاقة سحر وبساحتك وحش من الفصيلة (مرة في دورك): يكسب أقوى وحش من الفصيلة لديك +{v1} هجوم و +{v2} دفاع دائم",
    "spell_all_tribe_perm_atk_def_once": lambda v1, v2: f"عند لعب بطاقة سحر وبساحتك وحش من العشيرة (مرة في دورك): يكسب كل وحوش العشيرة في ساحتك +{v1} هجوم و +{v2} دفاع دائم",
    "sf_second_spell_draw_once": lambda v1, v2: "عند لعب ثاني بطاقة سحر في نفس الدور وبساحتك وحش من الفصيلة (مرة في دورك): تسحب 1 بطاقة فوراً",
    "heavy_spell_3plus_refund_mana_once": lambda v1, v2: f"عند لعب بطاقة سحر بتكلفة {v2}+ مانا وبساحتك وحش من العشيرة (مرة في دورك): تسترد {v1} مانا فوراً",
    "sf_post_spell_first_attack_bonus_once": lambda v1, v2: f"بعد لعب بطاقة سحر في دورك (مرة في دورك): أول وحش من الفصيلة يهاجم هذا الدور يُلحق +{v1} ضرر قتالي إضافي",
    "heavy_spell_4plus_cost_disc": lambda v1, v2: f"كل بطاقات السحر الثقيلة (بتكلفة {v2}+ مانا) تنخفض تكلفتها بـ -{v1} مانا طالما لديك وحش من العشيرة في الساحة",
    "sf_turn_end_after_spell_perm_def": lambda v1, v2: f"نهاية دورك (إذا لعبت بطاقة سحر هذا الدور وبساحتك وحش من الفصيلة): تكسب كل وحوش الفصيلة في ساحتك +{v1} دفاع دائم",
}


def _iter_leader_slots(lo: dict[str, Any]) -> list[tuple[str, str, tuple]]:
    """Returns [(slot_label, kind, norm_params), ...] for dual-passive Leaders (tribe_passive + sf_passive) or legacy aura."""
    out: list[tuple[str, str, tuple]] = []
    tp = lo.get("tribe_passive")
    sp = lo.get("sf_passive")
    if isinstance(tp, dict) and tp.get("kind"):
        k = str(tp["kind"])
        out.append(("ميزة العشيرة (75%)", k, _norm_dict_items(tp, ignore_keys={"kind"})))
    if isinstance(sp, dict) and sp.get("kind"):
        k = str(sp["kind"])
        out.append(("ميزة الفصيلة (25%)", k, _norm_dict_items(sp, ignore_keys={"kind"})))
    return out


def _fmt_leader_slot_ar(kind: str, params: tuple) -> str:
    d = dict(params)
    v1 = int(d.get("v1", 0) or 0)
    v2 = int(d.get("v2", 0) or 0)
    fn = LEADER_PASSIVE_AR_FMT.get(kind)
    if fn:
        return fn(v1, v2)
    return _ar_for_kind(kind)


ENV_AURA_AR = {
    "Fire":     "لوحوش النار فقط: +5 / +10 / +15 هجوم (Lv1/2/3)",
    "Water":    "لوحوش الماء فقط: تقليل الضرر المستلم -4 / -8 / -12 لكل ضربة (Lv1/2/3)",
    "Nature":   "لوحوش الطبيعة فقط: نمو +4 / +8 / +12 دفاع دائم بداية الدور (Lv1/2/3)",
    "Electric": "لوحوش الكهرباء فقط: تخفيض تكلفة المانا في اليد -1 / -2 / -3 (Lv1/2/3)",
    "Ice":      "لوحوش الجليد فقط: +3 / +6 / +10 هجوم و +4 / +8 / +12 عكس ضرر (Lv1/2/3)",
    "Earth":    "لوحوش الأرض فقط: +7 / +14 / +20 دفاع مستمر و +6 / +12 / +18 عكس ضرر (Lv1/2/3)",
    "Dark":     "لوحوش الظلام فقط: استعادة +5 / +10 / +15 دفاع عند الهجوم (Lv1/2/3)",
    "Light":    "لوحوش النور فقط: +2 / +4 / +6 هجوم و +3 / +6 / +9 دفاع مستمر (Lv1/2/3)",
    "Air":      "لوحوش الهواء فقط: +6% / +12% / +18% مراوغة (مستوى 1/2/3)",
    "Sand":     "لوحوش الرمال فقط: +5% / +10% / +15% مراوغة و +4 / +8 / +12 دفاع مستمر (مستوى 1/2/3)",
}

def _explain_op_human_ar(cat: str, op: dict[str, Any], mana_override: int = 0) -> str:
    """Translates any live engine op dict into 100% natural, zero-code Arabic."""
    kind = str(op.get("kind") or "").strip()
    cost = int(op.get("cost", mana_override) or mana_override or 0)
    v1 = int(op.get("v1", 0) or 0)
    v2 = int(op.get("v2", 0) or 0)
    pct = int(op.get("pct", 0) or 0)
    dur = int(op.get("dur", 0) or 0)
    atk = int(op.get("atk", 0) or 0)
    deff = int(op.get("deff", 0) or 0)
    cnt = int(op.get("cnt", op.get("count", 0)) or 0)
    ev = int(op.get("ev", 0) or 0)
    fx = str(op.get("fx") or "").strip()
    fx_ar = FX_AR.get(fx.lower(), fx) if fx else ""
    fx_tail = f" مع تطبيق {fx_ar}" + (f" لمدة {dur} دور" if dur > 0 else "") if fx_ar else ""
    cost_pre = f"[{cost} مانا] " if cat in ("active", "spell") else ""

    # --- Active Skills & Spells ---
    if kind == "cleave_enemy":
        return f"{cost_pre}يضرب وحشاً عدواً بـ {v1} ضرر ويمتد {v2} ضرر للمجاورين{fx_tail}"
    if kind == "dmg_single":
        if v1 > 0:
            return f"{cost_pre}يلحق {v1} ضرر بوحش عدو واحد{fx_tail}"
        return f"{cost_pre}يستهدف وحشاً عدواً واحداً{fx_tail}"
    if kind == "aoe_enemy":
        return f"{cost_pre}يلحق {v1} ضرر جماعي بكل وحوش الخصم{fx_tail}"
    if kind == "dmg_leader":
        return f"{cost_pre}يلحق {v1} ضرر مباشر بقائد الخصم{fx_tail}"
    if kind == "heal_leader":
        return f"{cost_pre}يعالج قائدك بـ {v1} نقطة حياة"
    if kind == "buff_ally":
        parts = []
        if atk > 0: parts.append(f"+{atk} هجوم")
        if deff > 0: parts.append(f"+{deff} دفاع")
        if ev > 0: parts.append(f"+{ev}% مراوغة")
        if v1 > 0 and not parts: parts.append(f"+{v1} تعزيز")
        tgt = f"لـ {cnt} وحش حليف" if cnt > 1 else "لوحش حليف"
        return f"{cost_pre}يمنح {' و '.join(parts) if parts else 'تعزيز'} {tgt}"
    if kind == "aoe_ally":
        parts = []
        if atk > 0: parts.append(f"+{atk} هجوم")
        if deff > 0: parts.append(f"+{deff} دفاع")
        if v1 > 0 and not parts: parts.append(f"+{v1} علاج/دعم")
        return f"{cost_pre}يمنح {' و '.join(parts) if parts else 'دعم جماعي'} لكل وحوشك"
    if kind == "recall_enemy":
        return f"{cost_pre}يرجّع وحشاً عدواً إلى يد الخصم" + (f" (بحد أقصى تكلفة {op.get('max_cost')})" if op.get("max_cost") else "")
    if kind == "recall_ally":
        return f"{cost_pre}يرجّع وحشاً حليفاً إلى يدك" + (f" ويعالج قائدك {v1}" if v1 > 0 else "")
    if kind == "recall_spell":
        if op.get("enemy"):
            return f"{cost_pre}يرجّع وحشاً عدواً إلى يد الخصم (فردي خصم)"
        return f"{cost_pre}يرجّع وحشاً حليفاً من ساحتك إلى يدك لإنقاذه (فردي حليف)"
    if kind == "heal_ally":
        return f"{cost_pre}يعالج وحشاً حليفاً بمقدار +{v1} دفاع (فردي حليف)"
    if kind == "blood_to_ally_def":
        return f"{cost_pre}سحب الزئبق: يدفع قائدك -{v1} حياة ليمنح وحشاً حليفاً +{deff} دفاع دائم (فردي حليف)"
    if kind == "heal_all_allies":
        return f"{cost_pre}يعالج جميع وحوشك المصابة في الساحة بمقدار +{v1} دفاع (جميع الحلفاء)"
    if kind == "cleanse_all":
        return f"{cost_pre}تطهير جماعي: يزيل كل اللعنات والضرر المستمر عن كل وحوشك (جميع الحلفاء)"
    if kind == "heal_most_injured_pct":
        return f"{cost_pre}يعالج أكثر وحش حليف متضرراً بنسبة {pct or 50}% من دفاعه الناقص (تلقائي)"
    if kind == "grant_ability_ward":
        return f"{cost_pre}يمنح وحشاً حليفاً حصانة ضد اللعنات والقدرات لمدة {dur or 1} جولة كاملة (فردي حليف)"
    if kind == "grant_leech_25":
        return f"{cost_pre}يمنح وحشاً حليفاً خاصية امتصاص الحياة الدائم 25% (فردي حليف)"
    if kind == "strip_buffs_heal_3x":
        return f"{cost_pre}مخلب الامتصاص: يمسح كل زيادات الهجوم والدفاع الدائمة عن وحش عدو ويعالج قائدك بـ {v1 or 3}× ما تم مسحه (فردي خصم)"
    if kind == "heal_leader_per_ally":
        return f"{cost_pre}يعالج قائدك بمقدار +{v1 or 10} حياة عن كل وحش حليف حي في ساحتك (فوري)"
    if kind == "leader_sanctuary_1r":
        return f"{cost_pre}ملاذ القائد: يمنح قائدك حصانة كاملة ضد ضرر السحر والمهارات النشطة لمدة {dur or 1} جولة كاملة (فوري)"
    if kind == "cleanse_antiheal_heal_leader":
        return f"{cost_pre}يزيل لعنة منع العلاج عن قائدك ويعالجه فوراً +{v1 or 25} حياة (فوري)"
    if kind == "time_rewind_single":
        return f"{cost_pre}يعيد وحشاً حليفاً بالزمن: يزيل لعناته ويعيد دفاعه كاملاً 100% (فردي حليف)"
    if kind == "equalize_allies_def":
        return f"{cost_pre}معجزة عدن: يجمع الدفاع الحالي لكل وحوشك ويوزعه بالتساوي بينهم دون توليد أي دفاع إضافي (جميع الحلفاء)"
    if kind == "heal_all_and_leader":
        return f"{cost_pre}يعالج جميع وحوشك المصابة +{v1 or 8} دفاع ويعالج قائدك +{int(op.get('hp', 15))} حياة (فوري)"
    if kind == "cleanse_all_heal_cleansed":
        return f"{cost_pre}يطهّر كل وحوشك من اللعنات والضرر المستمر ويعالج كل وحش مُطهَّر +{v1 or 12} دفاع (جميع الحلفاء)"
    if kind == "martyr_shield":
        return f"{cost_pre}رابط الحياة النقي: لمدة {dur or 1} جولة كاملة يتحول أي ضرر موجّه لقائدك إلى هذا الوحش المختار (فردي حليف)"
    if kind == "heal_leader_half_deficit":
        return f"{cost_pre}توازن الأرواح: إذا صحتك أقل من الخصم يعالج قائدك بـ {pct or 50}% من الفارق (بحد أدنى +{v1 or 15} حياة) (فوري)"
    if kind == "grant_blood_siphon_50":
        return f"{cost_pre}يمنح وحشاً حليفاً خاصية سحب الدم الذاتي الدائم 50% كدفاع (فردي حليف)"
    if kind == "elixir_immortality":
        return f"{cost_pre}إكسير الخلود: يمنح وحشاً حليفاً درع نجاة لمرة واحدة ينجو به من أول ضربة قاتلة عند 1 دفاع (فردي حليف)"
    if kind == "heal_ally_strike_strongest_2x":
        return f"{cost_pre}يعالج وحشاً حليفاً +{v1 or 12} دفاع ويضرب أقوى وحش عدو بـ {v2 or 2}× مقدار الشفاء الفعلي (فردي حليف)"
    if kind == "heal_all_allies_pct":
        return f"{cost_pre}يعالج جميع وحوشك المصابة بنسبة {pct or 50}% من دفاعها الناقص (جميع الحلفاء)"
    if kind == "full_heal_cleanse_all_allies":
        return f"{cost_pre}يطهّر جميع وحوشك من اللعنات ويعيد دفاع كل وحش منها كاملاً 100% (جميع الحلفاء)"
    if kind == "sanctuary_all_allies_1r":
        return f"{cost_pre}يمنح جميع وحوشك حصانة كاملة ضد السحر واللعنات والقدرات لمدة {dur or 1} جولة كاملة (جميع الحلفاء)"
    if kind == "heal_leader_top2_allies_def":
        return f"{cost_pre}يعالج قائدك بمقدار مجموع الدفاع الحالي لأقوى وحشين في ساحتك (فوري)"
    if kind == "hp_lead_strike_leader_50pct":
        return f"{cost_pre}إذا صحتك أعلى من الخصم يُلحق بقائد الخصم {pct or 50}% من الفارق ضرراً مباشراً بحد أقصى {int(op.get('cap', 60))} (فوري)"
    if kind == "sacred_balance_heal_75":
        return f"{cost_pre}التوازن المقدس: يزيل منع العلاج عن قائدك ويعالجه +{v1 or 75} حياة (حتى سقف 400) ويطهّر جميع وحوشك من اللعنات (فوري)"
    if kind == "heal_leader_missing_pct":
        return f"{cost_pre}يعالج قائدك بنسبة {pct or 25}% من حياته الناقصة بحد أدنى +{v1 or 25} حياة (فوري)"
    if kind == "eternal_radiance_t7":
        return f"{cost_pre}يزيل منع العلاج ويعالج قائدك +{v1 or 80} حياة، ويعيد دفاع كل وحوشك 100% مع درع النجاة لمرة واحدة (فوري)"
    if kind == "forbidden_slot":
        return f"{cost_pre}قيد الخانة: يُغلق خانة فارغة عند الخصم لمدة {dur or 1} جولة كاملة (فوري على خانة عدو فارغة)"
    if kind == "silence_enemy":
        return f"{cost_pre}يُصمِت وحشاً عدواً ويعطّل قدراته لمدة {dur or 1} جولة كاملة (فردي خصم)"
    if kind == "dispel_single_buffs":
        return f"{cost_pre}يمسح كل زيادات الهجوم والدفاع الدائمة عن وحش عدو ويعيده لأرقامه الأساسية (فردي خصم)"
    if kind == "weaken_single_perm":
        return f"{cost_pre}يُضعف هجوم وحش عدو بمقدار -{v1 or 4} هجوم دائم بحد أدنى 1 (فردي خصم)"
    if kind == "drain_enemy_mana":
        return f"{cost_pre}يُجمّد {v1 or 1} مانا من مانا الخصم في دوره القادم (فوري)"
    if kind == "freeze_enemy":
        cap_s = f" (حتى تاير {int(op.get('cap', 0))})" if int(op.get("cap", 0) or 0) > 0 and int(op.get("cap", 0) or 0) < 99 else ""
        return f"{cost_pre}يُجمّد وحشاً عدواً{cap_s} لمدة {dur or 1} جولة كاملة (فردي خصم)"
    if kind == "skill_tax":
        return f"{cost_pre}يفرض ضريبة +{v1 or 1} مانا على مهارات وحوش الخصم النشطة لمدة {dur or 1} جولة كاملة (فوري)"
    if kind == "hand_discard_spell":
        return f"{cost_pre}يُجبر الخصم على إلقاء {v1 or 1} بطاقة عشوائية من يده إلى مقبرته فوراً (فوري)"
    if kind == "memory_lock":
        return f"{cost_pre}قفل الذاكرة: يمنع وحشاً عدواً من استخدام مهاراته النشطة لمدة {dur or 2} جولة كاملة (فردي خصم)"
    if kind == "deny_enemy_draw_1t":
        return f"{cost_pre}منع السحب: يمنع الخصم من سحب بطاقته الطبيعية في بداية دوره القادم (فوري)"
    if kind == "recall_enemy_tax1":
        return f"{cost_pre}يُرجِع وحشاً عدواً (تاير 1–{int(op.get('cap', 3))}) إلى يده وتزيد تكلفته +{v1 or 1} مانا (فردي خصم)"
    if kind == "steal_enemy_mana_1":
        return f"{cost_pre}سرقة المانا: يُجمّد {v1 or 1} مانا من الخصم في دوره القادم ويمنحك +{v1 or 1} مانا فورية (فوري)"
    if kind == "spell_tax_enemy_1r":
        return f"{cost_pre}ضريبة السحر: يزيد تكلفة جميع بطاقات سحر الخصم بـ +{v1 or 2} مانا لمدة {dur or 1} جولة كاملة (فوري)"
    if kind == "disarm_enemy":
        return f"{cost_pre}نزع السلاح: يمنع وحشاً عدواً من أي تاير من الهجوم القتالي لمدة {dur or 2} جولة كاملة (فردي خصم)"
    if kind == "punish_enemy_hand_ge4":
        return f"{cost_pre}ضريبة تخزين اليد: إذا كان بيد الخصم {v2 or 4}+ بطاقات يتلقى قائده {v1 or 6} ضرر عن كل بطاقة في يده (فوري)"
    if kind == "counter_betrayal":
        return f"{cost_pre}الخيانة: يدفع قائدك -{int(op.get('self_dmg', 35))} حياة ويُحطّم عهد الخصم النشط فوراً (فوري)"
    if kind == "shatter_enemy_aether_1":
        return f"{cost_pre}كسر الأثير الدائم: يُنقص الأثير الدائم (المانا القصوى) للخصم بـ -{v1 or 1} مانا دائمة بحد أدنى 1 (فوري)"
    if kind == "freeze_enemy_center_1r":
        return f"{cost_pre}تجميد الطليعة: يُجمّد الوحشين في قلب ساحة الخصم (خانتي 3 و 4) لمدة {dur or 1} جولة كاملة (فوري)"
    if kind == "purge_enemy_buffs":
        return f"{cost_pre}تبديد جماعي: يمسح كل الزيادات الدائمة عن جميع وحوش الخصم دفعة واحدة (جميع الخصوم)"
    if kind == "phase_out_enemy_1r":
        return f"{cost_pre}سجن الشتاء: يُخرج وحشاً عدواً مؤقتاً من القتال والحماية والاستفزاز لمدة {dur or 1} جولة مع بقاء خانته محجوزة (فردي خصم)"
    if kind == "counter_stand_alone":
        return f"{cost_pre}عزل القائد والعهد: يُسكِت قائد الخصم وعهده النشط معاً لمدة {dur or 3} جولات كاملة (فوري)"
    if kind == "mana_burn":
        return f"{cost_pre}حرق المانا: لمدة {dur or 2} جولة، كل 1 مانا يتركها الخصم غير مستخدمة نهاية دوره تُلحق {v1 or 8} ضرر بقائد الخصم بحد أقصى 40 ضرر في الدور (فوري)"
    if kind == "monster_tax_enemy_1r":
        return f"{cost_pre}ضريبة الوحوش: يزيد تكلفة استدعاء جميع وحوش الخصم في يده بـ +{v1 or 2} مانا لمدة {dur or 1} جولة كاملة (فوري)"
    if kind == "silence_all_enemies_1r":
        return f"{cost_pre}الصمت المطلق: يُصمِت جميع وحوش الخصم في الساحة لمدة {dur or 1} جولة كاملة (جميع الخصوم)"
    if kind == "narrow_enemy_lanes_2r":
        return f"{cost_pre}تضييق الميدان: يُغلق خانتي الأجنحة (1 و 6) عند الخصم لمدة {dur or 2} جولة ويُجمّد أي وحش فيهما لجولة (فوري)"
    if kind == "equalize_mana_and_hand":
        return f"{cost_pre}التوازن الساحق: يخفض أثير الخصم ليتساوى معك (حتى -{v1 or 2}) ويُلقي فائض يده ليتساوى معك (حتى {v2 or 2} بطاقات) (فوري)"
    if kind == "lock_enemy_mana_3":
        return f"{cost_pre}ذبول المانا: يُجمّد {v1 or 3} مانا من مانا الخصم في دوره القادم ويمنعه من التضحية بالأثير (فوري)"
    if kind == "banish_top2_enemies_to_deck":
        return f"{cost_pre}إبعاد العمالقة: يُعيد أقوى {cnt or 2} وحوش في ساحة الخصم (من أي تاير) إلى مجموعة الخصم (فوري)"
    if kind == "counter_oblivion":
        return f"{cost_pre}النسيان: يُحطّم عهد الخصم النشط فوراً بدون أي ضريبة دم عليك (فوري)"
    if kind == "counter_exorcism":
        return f"{cost_pre}طرد الأرواح: يطرد بطاقة روح القائد (القائد القبلي) للخصم نهائياً لبقية المعركة فيوقف هالته القبلية وميزته الفرعية (فوري)"
    if kind == "piercing_bolt_overkill":
        return f"{cost_pre}صاعقة الاختراق: يُلحق {v1 or 7} ضرر بوحش عدو وأي ضرر فائض عن قتله ينتقل لقائد الخصم (فردي خصم)"
    if kind == "burn_single_2r":
        return f"{cost_pre}يُشعل وحشاً عدواً بحرق ثابت (6 ضرر/دور) لمدة {dur or 2} جولة كاملة (فردي خصم)"
    if kind == "grant_haste_1":
        return f"{cost_pre}يمنح وحشاً حليفاً السرعة الفورية ليهجم في نفس دور استدعائه فوراً (فردي حليف)"
    if kind == "pain_to_atk_buff_1":
        return f"{cost_pre}غضب الصهارة: يُلحق {v1 or 3} ضرر ذاتي بوحشك المختار ويمنحه +{atk or 5} هجوم دائم فوراً (فردي حليف)"
    if kind == "extend_all_burns_1r":
        return f"{cost_pre}تأجيج النيران: يزيد مدة الحرق على كل الأعداء المحترقين +{dur or 1} جولة ويُلحق بكل منهم {v1 or 3} ضرر ناري (فوري)"
    if kind == "dmg_enemy_center_6":
        return f"{cost_pre}فناء المركز: يُلحق {v1 or 6} ضرر ناري بالوحشين في قلب ساحة الخصم (خانتي 3 و 4) (فوري)"
    if kind == "bounty_strike_mana":
        return f"{cost_pre}ضربة الغنيمة: يُلحق {v1 or 11} ضرر بوحش عدو وإذا قتله تسترجع فوراً +{v2 or 2} مانا في نفس الدور (فردي خصم)"
    if kind == "exec_damaged_enemy_12":
        return f"{cost_pre}الإعدام السريع: يُلحق {v1 or 8} ضرر بوحش عدو، ويتضاعف إلى {(v1 or 8)*2} ضرر إذا كان متضرراً أو محترقاً (فردي خصم)"
    if kind == "dmg_leader_if_opp_below_200":
        return f"{cost_pre}المنهي بلا رحمة: يُلحق {v1 or 15} ضرر بقائد الخصم، ويرتفع إلى {v2 or 28} ضرر إذا صحته {int(op.get('cap', 200))} أو أقل (فوري)"
    if kind == "dmg_leader_per_enemy_5":
        return f"{cost_pre}ثاقب العرش: يُلحق بقائد الخصم {v1 or 6} ضرر مباشر عن كل وحش عدو موجود في ساحة الخصم (فوري)"
    if kind == "ember_splash_adj":
        return f"{cost_pre}رذاذ الجمر: يُلحق {v1 or 8} ضرر ناري بوحش عدو و {v2 or 4} ضرر بكل جار ملاصق له (فردي خصم)"
    if kind == "hero_sacrifice":
        return f"{cost_pre}التضحية الشمسية: تُضحّي بوحش حليف لتُلحق بجميع وحوش الخصم وقائد الخصم ضرراً يساوي {pct or 50}% من هجومه بحد أقصى {op.get('cap', 12)} لكل هدف (فردي حليف)"
    if kind == "titan_scorch_30pct":
        return f"{cost_pre}احتراق العملاق: يُلحق بوحش عدو ضرراً نارياً يساوي {pct or 35}% من دفاعه الأقصى بحد أدنى {v1 or 6} ضرر (فردي خصم)"
    if kind == "overkill_cannon_ally_atk":
        return f"{cost_pre}مدفع الاختراق الفائض: يُلحق بوحش عدو ضرراً يساوي هجوم أقوى وحش حليف لديك، والفائض ينتقل لقائد الخصم (فردي خصم)"
    if kind == "random_bolts_fire":
        return f"{cost_pre}سهم النار المتسلسل: يُطلق {cnt or 4} صواعق نارية عشوائية بقيمة {v1 or 6} ضرر لكل صاعقة على الأعداء أو قائد الخصم (فوري)"
    if kind == "aoe_burn_all_2r":
        return f"{cost_pre}موجة الجحيم: يُشعل جميع وحوش الخصم في الساحة بحرق ثابت (6 ضرر/دور) لمدة {dur or 2} جولة كاملة (جميع الخصوم)"
    if kind == "break_reflect_evasion_1t":
        return f"{cost_pre}إبطال عكس الضرر والمراوغة: يمحو نهائياً عكس الضرر والمراوغة عن جميع وحوش الخصم ويُلحق فوراً {v1 or 6} ضرر بكل وحش كان يمتلكهما (فوري)"
    if kind == "dmg_leader_per_own_hand_5":
        return f"{cost_pre}حرق اليد: يُلحق بقائد الخصم {v1 or 5} ضرر مباشر عن كل بطاقة في يدك لحظة التفعيل (فوري)"
    if kind == "solar_strike_blood":
        return f"{cost_pre}الضربة الشمسية: يدفع قائدك -{int(op.get('self_dmg', 15))} حياة ويُلحق {v1 or 34} ضرر مباشر بقائد الخصم (فوري)"
    if kind == "aoe_enemy_and_leader_10":
        return f"{cost_pre}ثوران البركان: يُلحق {v1 or 10} ضرر ناري بجميع وحوش الخصم و {v1 or 10} ضرر مباشر بقائد الخصم (فوري)"
    if kind == "detonate_burns_x2":
        return f"{cost_pre}تفجير الحرق: يُفجّر ويستهلك الحرق المشتعل على كل الأعداء المحترقين بـ {v1 or 2}× إجمالي ضرر الحرق المتبقي عليهم (فوري)"
    if kind == "meteor_shatter_barriers":
        return f"{cost_pre}مطر الشهب: يُلحق {v1 or 12} ضرر بجميع وحوش الخصم، ويتضاعف إلى {(v1 or 12)*2} ضد الدروع والمستفزين (جميع الخصوم)"
    if kind == "arena_firestorm_16_burn":
        return f"{cost_pre}عاصفة نار الساحة: يُلحق {v1 or 16} ضرر بجميع وحوش الخصم ويُشعل كل ناجٍ بحرق ثابت (6 ضرر/دور) لمدة {dur or 2} جولة (جميع الخصوم)"
    if kind == "triple_blaze_3x12":
        return f"{cost_pre}اللهب الثلاثي: يُلحق {v1 or 12} ضرر بـ {cnt or 3} وحوش عدو مختلفة، وأي ضربة فائضة تضرب قائد الخصم بـ {v1 or 12} ضرر (فوري)"
    if kind == "pyro_apocalypse_both_18":
        return f"{cost_pre}نهاية العالم النارية: يُلحق {v1 or 18} ضرر بجميع الوحوش في الساحتين وعن كل وحش عدو يقتله الانفجار يتلقى قائد الخصم {v2 or 8} ضرر مباشر (فوري)"
    if kind == "pyroclasm_20pct_leader":
        return f"{cost_pre}الانفجار البركاني: يُلحق بقائد الخصم {pct or 20}% من حياته الحالية ضرراً مباشراً (بحد أدنى {v1 or 25} وبحد أقصى {int(op.get('cap', 60))}) (فوري)"
    if kind == "supernova_allies_atk_haste":
        return f"{cost_pre}طفرة المستعر الأعظم: يمنح جميع وحوشك المهاجمة +{atk or 6} هجوم دائم والسرعة الفورية (جميع الحلفاء)"
    if kind == "starfire_cataclysm_t7":
        return f"{cost_pre}كارثة نار النجوم: يُلحق {v1 or 22} ضرر بكل وحوش الخصم و {v2 or 35} ضرر بقائد الخصم ويُشعل الناجين بحرق لمدة {dur or 3} جولات (فوري)"
    if kind == "poison_single_perm":
        return f"{cost_pre}سهم السم: يُسمّم وحشاً عدواً بسم دائم ثابت (3 ضرر/دور) لا ينتهي إلا بالتطهير (فردي خصم)"
    if kind == "bleed_single_3r":
        return f"{cost_pre}شق الشريان: يُصيب وحشاً عدواً (غير حاجز) بنزيف ثابت (5 ضرر/دور) لمدة {dur or 3} جولات كاملة (فردي خصم)"
    if kind == "grant_on_hit_poison":
        return f"{cost_pre}طلاء النصل: يمنح وحشاً حليفاً قدرة تسميم أي وحش عدو يهاجمه بسم دائم (3 ضرر/دور) (فردي حليف)"
    if kind == "corrode_enemy_max_def_6":
        return f"{cost_pre}شوكة التآكل: يُنقص الحد الأقصى لدفاع وحش عدو بمقدار -{v1 or 6} بشكل دائم لا يُعالج (فردي خصم)"
    if kind == "apply_vulnerable_1r":
        return f"{cost_pre}الهشاشة: يضع علامة الهشاشة على وحش عدو لمدة {dur or 1} جولة كاملة فيتلقى +50% ضرر إضافي (فردي خصم)"
    if kind == "apply_contagion_3r":
        return f"{cost_pre}سم العليق: يُصيب وحشاً عدواً بالعدوى الثابتة (2 ضرر/دور وتنتشر لجيرانه) لمدة {dur or 3} جولات (فردي خصم)"
    if kind == "shifting_curse":
        return f"{cost_pre}اللعنة المتنقلة: تضع لعنة ({v1 or 4} ضرر/دور) على وحش عدو وتنتقل تلقائياً لعدو آخر عند موته (فردي خصم)"
    if kind == "anti_heal_leader_1r":
        return f"{cost_pre}منع العلاج: يُصيب قائد الخصم بلعنة منع العلاج لمدة {dur or 1} جولة كاملة (فوري)"
    if kind == "blighted_fang_strike":
        return f"{cost_pre}ناب الوباء: يُلحق {v1 or 7} ضرر بوحش عدو، ويرتفع إلى {v2 or 15} ضرر إذا كان مصاباً بالسم أو النزيف أو العدوى (فردي خصم)"
    if kind == "bleed_two_random_3r":
        return f"{cost_pre}النزيف المزدوج: يُصيب {cnt or 2} وحوش عدو عشوائية (غير حواجز) بنزيف ثابت (5 ضرر/دور) لمدة {dur or 3} جولات (فوري)"
    if kind == "trigger_all_dots_now":
        return f"{cost_pre}تسريع السموم: يُفعّل فوراً ضربة دور إضافية لكل سم ونزيف وعدوى على وحوش الخصم دون إنقاص عدّادها (جميع الخصوم)"
    if kind == "shared_pain":
        return f"{cost_pre}الألم المشترك: يربط وحشين للخصم لمدة {dur or 2} جولة فينتقل 50% من الضرر الفردي بينهما (فردي خصم)"
    if kind == "sleep_enemy_2r":
        return f"{cost_pre}السُّبات / النوم: يُصيب وحشاً عدواً بالنوم لمدة {dur or 2} جولة كاملة (فردي خصم)"
    if kind == "blind_and_poison_enemy":
        return f"{cost_pre}سم العمى: يُصيب وحشاً عدواً بالعمى العشوائي الشامل لمدة {dur or 1} جولة + سم دائم (3 ضرر/دور) (فردي خصم)"
    if kind == "poison_target_and_adj":
        return f"{cost_pre}انفجار السم: يُسمّم وحشاً عدواً وجاريه الملاصقين (يمينه وشماله) بالسم الدائم (3 ضرر/دور) (فردي خصم)"
    if kind == "aoe_bleed_all_3r":
        return f"{cost_pre}هطول قرمزي: يُصيب جميع وحوش الخصم (غير الحواجز) بنزيف ثابت (5 ضرر/دور) لمدة {dur or 3} جولات (جميع الخصوم)"
    if kind == "acid_melt_halve_max_def":
        return f"{cost_pre}ذوبان الحمض: يُنقص الحد الأقصى لدفاع وحش عدو بنسبة -{pct or 40}% بشكل دائم لا يُعالج (فردي خصم)"
    if kind == "mercy_kill_dot_below_50":
        return f"{cost_pre}قتل الرحمة: يُعدِم فوراً وحشاً عدواً مصاباً بالسم أو النزيف أو العدوى إذا دفاعه {pct or 50}% أو أقل من الأقصى (فردي خصم)"
    if kind == "aoe_contagion_all_4r":
        return f"{cost_pre}انتشار العدوى: يُصيب جميع وحوش الخصم (غير الحواجز) بالعدوى الثابتة (2 ضرر/دور) لمدة {dur or 4} جولات (جميع الخصوم)"
    if kind == "grant_on_hit_bleed_double_strike":
        return f"{cost_pre}هياج الأفعى: يمنح وحشاً حليفاً طلاء النزيف الدائم (5 ضرر/3 جولات) + الضربة المزدوجة لهذا الدور (فردي حليف)"
    if kind == "hemorrhage_bleed_to_leader":
        return f"{cost_pre}النزف الحاد: عن كل عدو مصاب بالسم/النزيف/العدوى يتلقى ذلك العدو {v1 or 6} ضرر ويتلقى قائد الخصم {v2 or 8} ضرر مباشر (فوري)"
    if kind == "plague_spread_all":
        return f"{cost_pre}الدورة القاتلة: ينسخ كل السموم والنزيف والعدوى واللعنات عن وحش عدو إلى جميع وحوش الخصم الأخرى بالمدة المتبقية نفسها (فردي خصم)"
    if kind == "no_heal_all_2r":
        return f"{cost_pre}عاصفة الدم: يُصيب قائد الخصم وكل وحوشه بمنع العلاج لمدة {dur or 2} جولة ويُلحق بكل وحش عدو {v1 or 6} ضرر (فوري)"
    if kind == "shifting_curse_heavy_8":
        return f"{cost_pre}اللعنة المتنقلة المركّزة: تضع لعنة ({v1 or 8} ضرر/دور) على وحش عدو وتنتقل لعدو آخر عند موته (فردي خصم)"
    if kind == "plague_cloud_poison_vuln_all":
        return f"{cost_pre}سحابة الطاعون: يُسمّم جميع وحوش الخصم بالسم الدائم ويضع عليها الهشاشة (+50% ضرر) لمدة {dur or 1} جولة (جميع الخصوم)"
    if kind == "black_pestilence_triple_dot":
        return f"{cost_pre}الطاعون الأسود: يُصيب أقوى {cnt or 2} وحوش للخصم بالسم الدائم + النزيف (3 جولات) + العدوى (4 جولات) معاً (فوري)"
    if kind == "corrode_all_enemies_30pct":
        return f"{cost_pre}التآكل الشامل: يُنقص الحد الأقصى لدفاع جميع وحوش الخصم بنسبة -{pct or 30}% دائماً (مقرّباً لأقرب عدد صحيح وبحد أدنى 1 دفاع) (جميع الخصوم)"
    if kind == "mass_sleep_and_blind_2r":
        return f"{cost_pre}ضباب السُّبات والعمى: كل عدو مصاب بوباء ينام لمدة {dur or 2} جولة، وكل عدو سليم يُصاب بالعمى العشوائي الشامل لجولة (جميع الخصوم)"
    if kind == "plague_drain_exec_heal":
        return f"{cost_pre}مذبحة الأوبئة: يُعدِم فوراً جميع الأعداء المصابين بحالتين+ (سم/نزيف/عدوى) ويعالج قائدك +{v1 or 15} حياة عن كل قتيل (فوري)"
    if kind == "eternal_viper_doom_t7":
        return f"{cost_pre}هلاك الأفعى الأبدي: يُصيب كل وحوش الخصم بالسم والنزيف والعدوى ثم يُفجّر {v1 or 20} ضرر وبائي فوري عليها جميعاً (جميع الخصوم)"
    if kind == "buff_ally_def_7":
        return f"{cost_pre}تعزيز الحجر: يمنح وحشاً حليفاً +{deff or 7} دفاع دائم حتى سقف +100% (فردي حليف)"
    if kind == "grant_taunt_perm":
        return f"{cost_pre}نداء الاستفزاز: يمنح وحشاً حليفاً خاصية الاستفزاز الدائم لحماية قائدك (فردي حليف)"
    if kind == "grant_reflect_50_perm":
        return f"{cost_pre}معطف الأشواك: يمنح وحشاً حليفاً عكس الضرر الثابت الدائم 50% (فردي حليف)"
    if kind == "root_enemy_2r":
        return f"{cost_pre}جذور الإرساء: يُجذّر وحشاً عدواً لمدة {dur or 2} جولة كاملة فيمنعه من الهجوم والنقل والإرجاع (فردي خصم)"
    if kind == "fortify_barriers_taunts_5":
        return f"{cost_pre}متراس الصقيع: يمنح جميع دروعك وحواجزك ووحوشك المستفزة +{deff or 5} دفاع دائم (جميع الحلفاء)"
    if kind == "grant_armor_reduce_3_perm":
        return f"{cost_pre}الدرع المدرّع: يمنح وحشاً حليفاً تقليص ضرر دائم -{v1 or 3} من كل ضرر يتلقاه بحد أدنى 1 (فردي حليف)"
    if kind == "fortify_center_allies_4":
        return f"{cost_pre}رابطة الطليعة: يمنح الوحشين في قلب ساحتك (خانتي 3 و 4) +{deff or 4} دفاع دائم (فوري)"
    if kind == "leader_face_recoil_50_1r":
        return f"{cost_pre}ارتداد الحصن: لمدة {dur or 1} جولة كاملة، أي وحش عدو يضرب قائدك مباشرة يرتد عليه 50% من ضرره (فوري)"
    if kind == "cursed_mirror":
        return f"{cost_pre}مرآة البلور: يمنح وحشاً حليفاً درع انعكاس السحر فيعكس أول سحر يستهدفه على قائد الخصم (فردي حليف)"
    if kind == "summon_real_barrier_t2":
        return f"{cost_pre}جدار الجرانيت: يستدعي فوراً درعاً/حاجزاً حقيقياً عشوائياً من تاير {v1 or 2} بأرقامه وقدراته في خانة فارغة بساحتك (فوري)"
    if kind == "delayed_vengeance":
        return f"{cost_pre}شحن الانتقام: لمدة {dur or 1} جولة يُخزّن كل ضرر يتلقاه وحشك المختار ثم ينفجر بداية دورك القادم في العدو المقابل (فردي حليف)"
    if kind == "grant_spell_immune_perm":
        return f"{cost_pre}درع السحر: يمنح وحشاً حليفاً مناعة دائمة ضد بطاقات السحر لبقية المعركة (فردي حليف)"
    if kind == "def_slam_single_50":
        return f"{cost_pre}صدمة الحصن: يُلحق بوحش عدو ضرراً يساوي {pct or 50}% من دفاع أعلى وحش أو درع في ساحتك بحد أقصى {int(op.get('cap', 22))} (فردي خصم)"
    if kind == "stat_flip":
        return f"{cost_pre}قلب الإحصائيات: يبدّل هجوم وحش حليف (غير حاجز) مع دفاعه الحالي بشكل دائم (فردي حليف)"
    if kind == "grant_undying_1r":
        return f"{cost_pre}الخلود المؤقت: لمدة {dur or 1} جولة كاملة لا يمكن للوحش المختار أن يموت أبداً ولا يقل دفاعه عن 1 (فردي حليف)"
    if kind == "phalanx_def5_center_taunt":
        return f"{cost_pre}تشكيل الكتيبة: يمنح كل وحوشك +{deff or 5} دفاع دائم ويمنح الوحشين في قلب الساحة (3 و 4) الاستفزاز الدائم (جميع الحلفاء)"
    if kind == "grant_damage_cap_armor_8":
        return f"{cost_pre}سقف الضرر المدرّع: يمنح وحشاً حليفاً درعاً دائماً يمنع أي ضربة أو سحر فردي من إلحاق أكثر من {v1 or 8} ضرر به (فردي حليف)"
    if kind == "grant_spell_intercept_perm":
        return f"{cost_pre}اعتراض السحر: يمنح وحشاً حليفاً قدرة امتصاص أول سحر هجومي للخصم كل دور مقابل {v1 or 8} ضرر دفاع فقط (فردي حليف)"
    if kind == "retribution_seal_50_atk":
        return f"{cost_pre}ختم القصاص: يُلحق بأقوى وحش عدو ضرراً يساوي 50% من هجومه ويمنح كل دروعك عكس ضرر دائم 50% (فوري)"
    if kind == "def_slam_cleave_60":
        return f"{cost_pre}ضربة العملاق الكاسحة: يُلحق بوحش عدو {pct or 60}% من أعلى دفاع بساحتك (حتى {int(op.get('cap', 28))}) ونصفه لجاريه الملاصقين (فردي خصم)"
    if kind == "summon_real_barrier_t4":
        return f"{cost_pre}الطليعة الحديدية: يستدعي فوراً درعاً/حاجزاً حقيقياً عشوائياً من تاير {v1 or 4} بأرقامه وقدراته في خانة فارغة (فوري)"
    if kind == "copy_highest_def_to_ally":
        return f"{cost_pre}مرآة الجبل: يرفع دفاع وحش حليف ليتساوى مع أعلى دفاع موجود في الساحتين حتى سقف +100% (فردي حليف)"
    if kind == "justice_mirror":
        return f"{cost_pre}مرآة العدالة: لمدة {dur or 1} جولة كاملة أي ضرر قتالي يتلقاه وحشك المختار يُردّ بنسبة 100% مباشرةً إلى قائد الخصم (فردي حليف)"
    if kind == "all_allies_armor4_cleanse":
        return f"{cost_pre}المرآة الكبرى: يمنح جميع وحوشك تقليص ضرر دائم -{v1 or 4} ويُطهّرها جميعاً من كل اللعنات (جميع الحلفاء)"
    if kind == "barrier_sum_aoe_40":
        return f"{cost_pre}زلزال القلاع: يُلحق بجميع وحوش الخصم ضرراً يساوي {pct or 40}% من مجموع دفاع دروعك بساحتك (حتى {op.get('cap', 28)} أو {v1 or 6} أساسياً) (جماعي خصم)"
    if kind == "all_allies_half_dmg_1r":
        return f"{cost_pre}درع الجرانيت الجماعي: لمدة {dur or 1} جولة كاملة يخفض كل ضرر تتلقاه جميع وحوشك ودروعك بنسبة 50% (جميع الحلفاء)"
    if kind == "double_ally_def_taunt":
        return f"{cost_pre}العمود الخالد: يُضاعف دفاع وحش أو درع حليف بشكل دائم (حتى +{op.get('cap', 35)}) ويمنحه استفزازاً دائماً (فردي حليف)"
    if kind == "summon_two_real_barriers_t3":
        return f"{cost_pre}نداء القلاع: يستدعي فوراً درعين حقيقيين عشوائيين من تاير {v1 or 3} بأرقامهما وقدراتهما في خانتين فارغتين (فوري)"
    if kind == "siphon_enemy_atk_to_ally_def":
        return f"{cost_pre}حصن العرش: يُخفّض هجوم جميع وحوش الخصم بنسبة {pct or 50}% دائماً ويُضيف مجموع الهجوم المفقود كدفاع دائم لأعلى حليف دفاعاً (حتى +{op.get('cap', 45)}) (فوري)"
    if kind == "total_board_def_aoe_face_50":
        return f"{cost_pre}الجبل الساحق: يُلحق بجميع وحوش الخصم وقائد الخصم معاً ضرراً يساوي {pct or 50}% من مجموع دفاع ساحتك (حتى {op.get('cap', 50)}) (جماعي خصم + قائد)"
    if kind == "copy_enemy_deck_card":
        return f"{cost_pre}النشل: ينسخ بطاقة عشوائية من مجموعة الخصم إلى يدك بتكلفتها الأصلية (فوري)"
    if kind == "grant_stealth_1r":
        return f"{cost_pre}عباءة التخفّي: يمنح وحشاً حليفاً التخفّي لمدة {dur or 1} جولة كاملة حتى يهاجم (فردي حليف)"
    if kind == "grant_evasion_1r":
        return f"{cost_pre}ضباب السراب: يمنح وحشاً حليفاً المراوغة بنسبة 50% لمدة {dur or 1} جولة كاملة (فردي حليف)"
    if kind == "steal_atk_3_to_weakest_ally":
        return f"{cost_pre}سرقة القوة: يسرق {v1 or 3} هجوم دائم من وحش خصم ويمنحه لأضعف وحش هجومي بساحتك (فردي خصم)"
    if kind == "mirage_lane_swap_enemy":
        return f"{cost_pre}تبديل المسار: ينقل وحش خصم للخانة المقابلة لأقوى وحش بساحتك ويتبادل الخانة مع شاغلها (فردي خصم)"
    if kind == "thief_recall_ally_disc1":
        return f"{cost_pre}انسحاب اللص: يُعيد وحشاً حليفاً حقيقياً إلى يدك بتخفيض -{v1 or 1} مانا غير متراكم (بحد أدنى 1 مانا) (فردي حليف)"
    if kind == "copy_last_enemy_spell":
        return f"{cost_pre}محاكاة السحر: ينسخ آخر بطاقة سحر لعبها الخصم إلى يدك بتكلفتها الأصلية وشروطها الكاملة (فوري)"
    if kind == "phantom_copy_ally_50":
        return f"{cost_pre}النسخة الشبحية: يصنع نسخة شبحية (توكن لا يدخل المقبرة ولا يُعاد لليد) من حليف تاير 1–{op.get('cap', 3)} بنسبة {pct or 50}% هجوم ودفاع (فردي حليف)"
    if kind == "buff_heist_50":
        return f"{cost_pre}سرقة التعزيزات: يُزيل جميع الزيادات الإضافية عن وحش خصم وينقل 50% منها (حتى +{op.get('cap', 8)}/+{op.get('cap', 8)}) لأقوى حليف بساحتك (فردي خصم)"
    if kind == "plant_spy_mana_siphon":
        return f"{cost_pre}زرع الجاسوس: يزرع في ساحة الخصم جاسوساً (توكن 0/{deff or 4} قابل للاستهداف والتدمير) يسرق 1 مانا متاحة بداية دور الخصم لدورك القادم (فوري)"
    if kind == "flip_enemy_atk_def":
        return f"{cost_pre}قلب الخصم: يُبدّل هجوم وحش خصم (غير حاجز) مع دفاعه الحالي بشكل دائم (فردي خصم)"
    if kind == "copy_strongest_enemy_grave":
        return f"{cost_pre}نهب المقبرة: ينسخ أقوى وحش في مقبرة الخصم إلى يدك بتكلفته الأصلية دون حذفه من المقبرة (فوري)"
    if kind == "power_mirror_enemy_max_atk":
        return f"{cost_pre}مرآة القوة: يرفع هجوم وحش حليف (غير حاجز) ليطابق أعلى هجوم في ساحة الخصم حتى سقف +{op.get('cap', 10)} هجوم (فردي حليف)"
    if kind == "doppelganger_enemy_t3":
        return f"{cost_pre}الشبيه الأصغر: يستدعي نسخة شبحية (توكن بدون مهارات) من وحش خصم تاير 1–{op.get('cap', 3)} بأرقامه الأساسية الكاملة (فردي خصم)"
    if kind == "brief_hijack_t2_1t":
        return f"{cost_pre}الاختطاف الخاطف: يستولي مؤقتاً على وحش خصم تاير 1–{op.get('cap', 2)} ليهاجم لصالحك هذا الدور فقط ثم يعود لصاحبه نهاية الدور (فردي خصم)"
    if kind == "steal_highest_tier_enemy_deck":
        return f"{cost_pre}سطو المجموعة: يسرق أعلى بطاقة تاير من مجموعة الخصم (يحذفها من مجموعته) وينقلها إلى يدك بتكلفتها الأصلية (فوري)"
    if kind == "swap_ally_atk_with_strongest_enemy":
        return f"{cost_pre}تبادل الهوية: يُبدّل هجوم وحش حليف (غير حاجز) مع هجوم أقوى وحش خصم (غير حاجز) بشكل دائم (فردي حليف)"
    if kind == "twin_bounce_enemy_t4":
        return f"{cost_pre}ارتداد مزدوج: يُعيد أقوى وحشين في ساحة الخصم من تاير 1–{op.get('cap', 4)} (حسب التاير ثم الهجوم) إلى يد الخصم بقدر المساحة المتاحة في يده (فوري)"
    if kind == "polymorph_enemy_t5":
        return f"{cost_pre}التحويل المسخ: يحوّل وحش خصم تاير 1–{op.get('cap', 5)} إلى خروف وهمي (توكن 1/1 بدون مهارات أو باسفات) (فردي خصم)"
    if kind == "all_allies_stealth_evasion_1r":
        return f"{cost_pre}خزنة الأوهام: يمنح جميع وحوشك التخفّي والمراوغة 50% لمدة {dur or 1} جولة كاملة حتى يهاجم كل وحش (جميع الحلفاء)"
    if kind == "blood_mind_control_t3_perm":
        return f"{cost_pre}خيوط الدمى الدموية: مقابل ضريبة دم {op.get('hp_cost', 30)} من حياة قائدك يستولي بشكل دائم وكامل على وحش خصم تاير 1–{op.get('cap', 3)} (فردي خصم)"
    if kind == "steal_enemy_aura_keywords":
        return f"{cost_pre}سرقة الهالة: يسرق الاستفزاز وعكس الضرر 50% والمراوغة من أقوى وحش خصم ويزيلها عنه ويمنحها لأقوى حليف بساحتك (فوري)"
    if kind == "mirage_army_two_phantoms_t4":
        return f"{cost_pre}جيش السراب: يصنع في خانتين فارغتين نسختين شبحيتين (توكن بدون مهارات) من حليف تاير 1–{op.get('cap', 4)} بنسبة {pct or 50}% هجوم ودفاع (فردي حليف)"
    if kind == "copy_two_enemy_hand_spells":
        return f"{cost_pre}السطو السحري الكبير: ينسخ بطاقتين سحريتين عشوائيتين من يد الخصم الحقيقية إلى يدك بتكلفتهما الأصلية (فوري)"
    if kind == "clone_ally_full_token":
        return f"{cost_pre}الاستنساخ الأسطوري: يستدعي نسخة كاملة (100% أرقام ومهارات وباسفات — توكن لا يدخل المقبرة) من أي وحش حليف بدون سقف تاير (فردي حليف)"
    if kind == "perm_mind_control_t5":
        return f"{cost_pre}خيانة الطليعة: يستولي بشكل دائم وكامل على وحش خصم تاير 1–{op.get('cap', 5)} وينقله لخانة فارغة بساحتك (فردي خصم)"
    if kind == "doppelganger_enemy_t5_haste":
        return f"{cost_pre}الشبيه الأعلى: يستدعي نسخة كاملة (100% أرقام ومهارات وباسفات — توكن) من وحش خصم تاير 1–{op.get('cap', 5)} مع التسرّع للهجوم فوراً (فردي خصم)"
    if kind == "perm_mind_control_any":
        return f"{cost_pre}السيطرة المطلقة: يستولي بشكل دائم وكامل على أي وحش في ساحة الخصم بدون سقف تاير وينقله لساحتك (فردي خصم)"
    if kind == "destiny_theft_two_haste_dbl":
        return f"{cost_pre}سرقة القدر: يستولي مؤقتاً على أقوى وحشين في ساحة الخصم (حسب التاير ثم الهجوم) مع التسرّع والضربة المزدوجة لهذا الدور فقط ثم يعودان نهاية الدور (فوري)"
    if kind == "clone_ally_two_full_haste":
        return f"{cost_pre}الحفل التنكّري الأعلى: يصنع نسختين كاملتين (100% أرقام ومهارات وباسفات — توكن) من أي وحش حليف مع التسرّع للهجوم فوراً (فردي حليف)"
    if kind == "summon_deck_monster_t1":
        return f"{cost_pre}بيوض السرب: يستدعي مباشرةً من مجموعتك إلى خانة فارغة وحشاً عشوائياً من تاير {v1 or 1} غير حاجز (فوري)"
    if kind == "pack_howl_all_atk_2":
        return f"{cost_pre}عواء القطيع: يمنح جميع وحوشك المهاجمة (غير الحواجز) +{atk or 2} هجوم دائم فوراً (جميع الحلفاء)"
    if kind == "swift_deck_clone_t1_ephemeral":
        return f"{cost_pre}الهجمة الخاطفة: يستدعي نسخة (توكن) من وحش تاير {v1 or 1} عشوائي من مجموعتك مع التسرّع للهجوم فوراً ثم يموت نهاية الدور (فوري)"
    if kind == "pack_solidarity_per_ally":
        return f"{cost_pre}تضامن القطيع: يمنح وحشاً حليفاً +1/+1 دائم عن كل وحش حليف آخر بساحتك حتى سقف +{op.get('cap', 5)}/+{op.get('cap', 5)} (فردي حليف)"
    if kind == "swarm_spark_mana_2_if_3":
        return f"{cost_pre}شرارة السرب: إذا كان بساحتك {v2 or 3}+ وحوش حية يمنحك فوراً +{v1 or 2} مانا لهذا الدور فقط (فوري)"
    if kind == "tutor_deck_monster_t1":
        return f"{cost_pre}نداء السرب الصغير: يسحب مباشرةً من مجموعتك إلى يدك أول وحش تاير {v1 or 1} متاح (فوري)"
    if kind == "tactical_harvest_sac_draw_2":
        return f"{cost_pre}الحصاد التكتيكي: يُضحّي بوحش حليف لتسحب فوراً {op.get('draw', 2)} بطاقات من مجموعتك بقدر مساحة يدك (فردي حليف)"
    if kind == "burst_spawn_clone_ally_t2":
        return f"{cost_pre}فورة التكاثر: يُكاثر وحشاً حليفاً تاير 1–{op.get('cap', 2)} (غير حاجز) فيستدعي نسخة مطابقة له (توكن لا يدخل المقبرة) (فردي حليف)"
    if kind == "summon_deck_monster_t2":
        return f"{cost_pre}نداء السرب: يستدعي مباشرةً من مجموعتك إلى خانة فارغة وحشاً عشوائياً من تاير {v1 or 2} غير حاجز (فوري)"
    if kind == "stampede_all_haste_atk_1":
        return f"{cost_pre}اندفاع القطيع: يمنح جميع وحوشك المهاجمة (غير الحواجز) التسرّع لهذا الدور مع +{atk or 1} هجوم دائم (جميع الحلفاء)"
    if kind == "tutor_two_deck_monsters_t12":
        return f"{cost_pre}استكشاف السرب: يسحب مباشرةً من مجموعتك إلى يدك وحشين عشوائيين من تاير 1–{op.get('cap', 2)} بقدر مساحة يدك (فوري)"
    if kind == "fission_sac_summon_two_t1_deck":
        return f"{cost_pre}الانقسام الثنائي: يُضحّي بوحش حليف تاير 2+ (غير حاجز) ليستدعي وحشين عشوائيين من تاير 1 مباشرةً من مجموعتك (فردي حليف)"
    if kind == "flank_ambush_atk4_cleave_1t":
        return f"{cost_pre}كمين الأجنحة: يمنح الوحشين في خانتي الأجنحة (1 و 6) +{atk or 4} هجوم دائم والضربة الكاسحة 50% لهذا الدور (فوري)"
    if kind == "swarm_slot_trap_10":
        return f"{cost_pre}فخّ السرب: يزرع فخاً في خانة فارغة بساحة الخصم يُلحق {v1 or 10} ضرر بأول وحش ينزل فيها (فوري)"
    if kind == "locust_overrun_4_per_ally":
        return f"{cost_pre}اجتياح الجراد: يُلحق بأقوى وحش خصم (حسب التاير ثم الهجوم) {v1 or 4} ضرر عن كل وحش حليف حي بساحتك حتى سقف {op.get('cap', 24)} (فوري)"
    if kind == "summon_two_deck_monsters_t1":
        return f"{cost_pre}نداء الفيلق: يستدعي مباشرةً من مجموعتك إلى خانتين فارغتين وحشين عشوائيين من تاير 1 غير حواجز (فوري)"
    if kind == "pack_roar_all_3_3":
        return f"{cost_pre}زئير القطيع: يمنح جميع وحوشك الحالية +{atk or 3}/+{deff or 3} دائم (الدروع تكسب الدفاع فقط) (جميع الحلفاء)"
    if kind == "swarm_refill_draw_per_empty":
        return f"{cost_pre}إمداد السرب: يسحب من مجموعتك بطاقة عن كل خانة فارغة في ساحتك بحد أقصى {op.get('cap', 3)} (يشترط خانة فارغة واحدة على الأقل) (فوري)"
    if kind == "feed_the_queen_sac_transfer":
        return f"{cost_pre}إطعام الملكة: يُضحّي بوحش حليف لينقل 100% من هجومه ودفاعه الأساسيين (حتى +{op.get('cap', 12)}/+{op.get('cap', 12)}) لأقوى حليف آخر بساحتك (فردي حليف)"
    if kind == "hive_invasion_all_cleave_1t":
        return f"{cost_pre}غزو الخلية: يمنح جميع وحوشك المهاجمة (غير الحواجز) الضربة الكاسحة 50% للجارين لهذا الدور (جميع الحلفاء)"
    if kind == "alpha_rampage_atk5_dbl_1t":
        return f"{cost_pre}هياج الألفا: يمنح وحشاً حليفاً (غير حاجز) +{atk or 5} هجوم دائم والضربة المزدوجة لهذا الدور (فردي حليف)"
    if kind == "summon_two_deck_monsters_t2":
        return f"{cost_pre}المدّ الحيّ: يستدعي مباشرةً من مجموعتك إلى خانتين فارغتين وحشين عشوائيين من تاير 2 غير حواجز (فوري)"
    if kind == "swarm_detonation_aoe_face_4_per_ally":
        return f"{cost_pre}تفجير السرب: يُلحق بجميع وحوش الخصم وقائد الخصم معاً {v1 or 4} ضرر عن كل وحش حليف حي بساحتك حتى سقف {op.get('cap', 24)} لكل هدف (فوري)"
    if kind == "empire_swarm_all_plus_per_ally":
        return f"{cost_pre}إمبراطورية السرب: يمنح كل وحش حليف في ساحتك +1/+1 دائم عن كل وحش حليف حي بساحتك (جميع الحلفاء)"
    if kind == "summon_three_deck_monsters_t12":
        return f"{cost_pre}السرب اللانهائي: يستدعي مباشرةً من مجموعتك إلى ما يصل إلى {op.get('cnt', 3)} خانات فارغة وحوشاً عشوائية من تاير 1–{op.get('cap', 2)} غير حواجز (فوري)"
    if kind == "apex_stampede_all_5_3_haste":
        return f"{cost_pre}اندفاع القمة: يمنح جميع وحوشك المهاجمة (غير الحواجز) +{atk or 5}/+{deff or 3} دائم مع التسرّع لهذا الدور (جميع الحلفاء)"
    if kind == "hive_evolution_sac_weakest_summon_top_deck":
        return f"{cost_pre}تطور الخلية: يُضحّي بأضعف وحش بساحتك ليستدعي مكانه من مجموعتك أعلى وحش تاير متاح (1–{op.get('cap', 6)}) مع التسرّع للهجوم فوراً (فوري)"
    if kind == "omni_swarm_tutor_3_disc1":
        return f"{cost_pre}خزنة السرب الكبرى: يسحب أول {op.get('cnt', 3)} وحوش متاحة من مجموعتك ليدك بتخفيض -1 مانا غير متراكم (بحد أدنى 1 مانا) (فوري)"
    if kind == "overwhelming_numbers_all_atk3_dbl":
        return f"{cost_pre}التفوق العددي: يمنح جميع وحوشك المهاجمة (غير الحواجز) +{atk or 3} هجوم دائم والضربة المزدوجة لهذا الدور (جميع الحلفاء)"
    if kind == "final_stampede_board_atk_face":
        return f"{cost_pre}الاندفاع الأخير: يُلحق بقائد الخصم مباشرةً ضرراً يساوي مجموع هجوم جميع وحوشك الحية بساحتك حتى سقف {op.get('cap', 55)} دون استهلاك هجماتها (فوري)"
    if kind == "arcane_salvage_last_spell":
        return f"{cost_pre}انتشال السحر: يُعيد آخر بطاقة سحر في مقبرتك (باستثناء نفسها) إلى يدك بتكلفتها الأصلية (فوري)"
    if kind == "monster_extraction_grave_t3":
        return f"{cost_pre}انتشال الوحش: يُعيد آخر وحش تاير 1–{op.get('cap', 3)} مات في مقبرتك إلى يدك بتكلفته الأصلية (فوري)"
    if kind == "revive_grave_monster_t1":
        return f"{cost_pre}شرارة البعث: يبعث فوراً في خانة فارغة أول وحش تاير {v1 or 1} متاح في مقبرتك بأرقامه الأساسية الكاملة (فوري)"
    if kind == "soul_bargain_sac_mana_2":
        return f"{cost_pre}صفقة الأرواح: يُضحّي بوحش حليف ليمنحك فوراً +{v1 or 2} مانا مؤقتة لهذا الدور فقط (فردي حليف)"
    if kind == "entomb_top_deck_monster":
        return f"{cost_pre}الدفن المتعمّد: يُرسل أعلى وحش تاير متاح في مجموعتك مباشرةً إلى مقبرتك تجهيزاً لبعثه (فوري)"
    if kind == "grave_whisper_legacy_3_3":
        return f"{cost_pre}إرث القبر: يمنح وحشاً حليفاً إرث الموت (+{v1 or 3}/+{v1 or 3} دائم لأقوى حليف آخر عند موته) (فردي حليف)"
    if kind == "vengeful_curse_10_on_kill":
        return f"{cost_pre}لعنة الانتقام: إذا قتل وحش عدو وحشك المختار في القتال يتلقى القاتل فوراً {v1 or 10} ضرر انتقامي (فردي حليف)"
    if kind == "death_mana_aura_1t_cap3":
        return f"{cost_pre}حصد الأرواح: إذا كان في مقبرتك وحش واحد على الأقل يمنحك فوراً +{v1 or 2} مانا مؤقتة لهذا الدور فقط (فوري)"
    if kind == "revive_grave_best_t2":
        return f"{cost_pre}بعث العظام: يبعث فوراً في خانة فارغة أقوى وحش تاير 1–{op.get('cap', 2)} متاح في مقبرتك بأرقامه الأساسية الكاملة (فوري)"
    if kind == "bloodrush_pact_hp15_atk5_haste":
        return f"{cost_pre}عهد اندفاع الدم: مقابل ضريبة دم {op.get('hp_cost', 15)} من حياة قائدك يمنح وحشاً حليفاً (غير حاجز) +{atk or 5} هجوم دائم والتسرّع (فردي حليف)"
    if kind == "necro_siphon_dmg9_kill_heal15":
        return f"{cost_pre}امتصاص الأرواح: يُلحق بوحش عدو {v1 or 9} ضرر وإذا قتله يعالج قائدك +{op.get('hp', 15)} حياة حتى سقف 400 (فردي خصم)"
    if kind == "tomb_curse_sac_weakest_exec_t3":
        return f"{cost_pre}لعنة القبر: يُضحّي بأضعف وحش بساحتك ليُعدِم فوراً وحش خصم تاير 1–{op.get('cap', 3)} (فردي خصم)"
    if kind == "wraith_surge_temp_grave_t3":
        return f"{cost_pre}اندفاع الأشباح: يستدعي نسخة شبحية (توكن بدون مهارات ولا يستهلك الأصل) من آخر وحش تاير 1–{op.get('cap', 3)} بمقبرتك مع التسرّع وتموت نهاية الدور (فوري)"
    if kind == "call_fallen_top_grave_to_hand":
        return f"{cost_pre}نداء الساقطين: يُعيد أقوى وحش (أعلى تاير) في مقبرتك إلى يدك بتكلفته الأصلية (فوري)"
    if kind == "death_prophecy_t4_2r":
        return f"{cost_pre}نبوءة الموت: يضع نبوءة الموت على وحش خصم تاير 1–{op.get('cap', 4)} فيموت فوراً بعد {dur or 2} جولات ما لم يُطهَّر (فردي خصم)"
    if kind == "revive_grave_best_t3_buff2":
        return f"{cost_pre}بعث المقاتل: يبعث في خانة فارغة أقوى وحش تاير 1–{op.get('cap', 3)} من مقبرتك مع +{v1 or 2}/+{v1 or 2} دائم (فوري)"
    if kind == "grave_hoard_two_monsters_t4":
        return f"{cost_pre}خزينة المقبرة: يُعيد وحشين عشوائيين من تاير 1–{op.get('cap', 4)} من مقبرتك إلى يدك بتكلفتهما الأصلية (فوري)"
    if kind == "execute_damaged_enemy_t4":
        return f"{cost_pre}الإعدام القاتل: يُعدِم فوراً وحش خصم تاير 1–{op.get('cap', 4)} متضرراً دفاعه أقل من الأقصى (فردي خصم)"
    if kind == "fate_link_ally_opposing":
        return f"{cost_pre}ربط القدر: يربط وحشاً حليفاً بالوحش الخصم المقابل له (أو أقوى خصم) فيموت الخصم المرتبط فوراً عند موت حليفك (فردي حليف)"
    if kind == "return_two_grave_spells":
        return f"{cost_pre}عودة الأسياد: يُعيد آخر بطاقتين سحريتين في مقبرتك (باستثناء نفسها) إلى يدك بتكلفتهما الأصلية (فوري)"
    if kind == "demonic_pact_hp30_revive_t5_haste":
        return f"{cost_pre}الصفقة الشيطانية: مقابل ضريبة دم {op.get('hp_cost', 30)} يبعث أعلى وحش تاير 1–{op.get('cap', 5)} بمقبرتك مع التسرّع للهجوم فوراً (فوري)"
    if kind == "rebirth_scroll_self_revive_1x":
        return f"{cost_pre}لفافة الولادة الجديدة: يمنح وحشاً حليفاً حقيقياً ختم البعث التلقائي لمرة واحدة فيعود بأرقامه الأساسية 100% عند موته الأول (فردي حليف)"
    if kind == "altar_of_souls_sac_aoe_face_12":
        return f"{cost_pre}مذبح الأرواح: يُضحّي بأضعف وحش بساحتك ليُلحق بجميع وحوش الخصم وقائد الخصم معاً {v1 or 12} ضرر أرواح (فوري)"
    if kind == "revive_two_grave_monsters_t2":
        return f"{cost_pre}بعث الميدان: يبعث فوراً في خانتين فارغتين وحشين عشوائيين من تاير 1–{op.get('cap', 2)} من مقبرتك بأرقامهما الأساسية (فوري)"
    if kind == "corpse_theft_revive_enemy_t5":
        return f"{cost_pre}سرقة الجثة: يبعث في ساحتك أعلى وحش تاير 1–{op.get('cap', 5)} من مقبرة الخصم بأرقامه الأساسية الكاملة (فوري)"
    if kind == "titan_reanimation_any_grave":
        return f"{cost_pre}بعث العملاق: يبعث في خانة فارغة أعلى وحش تاير في مقبرتك بدون سقف تاير بأرقامه الأساسية الكاملة (فوري)"
    if kind == "corpse_explosion_sac_strongest_def":
        return f"{cost_pre}انفجار الجثث: يُضحّي بأقوى وحش بساحتك ليُلحق بجميع وحوش الخصم وقائد الخصم 100% من دفاعه الأقصى حتى سقف {op.get('cap', 32)} (فوري)"
    if kind == "mass_unearth_two_best_t4":
        return f"{cost_pre}البعث الجماعي: يبعث في خانتين فارغتين أقوى وحشين من تاير 1–{op.get('cap', 4)} في مقبرتك بأرقامهما الأساسية الكاملة (فوري)"
    if kind == "underworld_harvest_exec_strongest_heal":
        return f"{cost_pre}حصاد العالم السفلي: يُعدِم أقوى وحش في ساحة الخصم (بدون سقف تاير) ويعالج قائدك بـ 100% من دفاعه الأقصى حتى +{op.get('cap', 45)} حياة (فوري)"
    if kind == "soul_cataclysm_wipe_revive_2":
        return f"{cost_pre}كارثة الأرواح: يُدمّر جميع الوحوش (غير المنيعة للسحر) في الساحتين ثم يبعث إلى ساحتك أقوى وحشين من مقبرتك (فوري)"
    if kind == "tactical_shift_open_lane":
        return f"{cost_pre}التحول التكتيكي: ينقل وحشاً حليفاً لأقرب خانة مفتوحة (أمامها خانة عدو فارغة) ويتبادل مع شاغلها لفتح مسار هجوم مباشر (فردي حليف)"
    if kind == "quick_charge_next_skill_disc2":
        return f"{cost_pre}الشحن السريع: يُخفّض تكلفة أول مهارة نشطة لوحش تُفعّلها هذا الدور بـ -{v1 or 2} مانا بحد أدنى 1 مانا (فوري)"
    if kind == "clear_mind_unsilence_buff3":
        return f"{cost_pre}صفاء الذهن: يزيل الصمت وقفل المهارات والتجميد عن وحش حليف ويمنحه +{v1 or 3} هجوم دائم إن كان يمتلك مهارة نشطة (فردي حليف)"
    if kind == "tactical_edge_skill_ally_3_3":
        return f"{cost_pre}الأفضلية التكتيكية: يمنح وحشاً حليفاً يمتلك مهارة نشطة +{v1 or 3}/+{v1 or 3} دائم (الدروع دفاع فقط) (فردي حليف)"
    if kind == "pull_hook_center_vuln_1t":
        return f"{cost_pre}خطّاف السحب التكتيكي: يسحب وحش خصم إلى قلب ساحة الخصم (خانة 3 أو 4) ويُصيبه بالهشاشة +50% ضرر لهذا الدور (فردي خصم)"
    if kind == "double_skill_burst_1_ally":
        return f"{cost_pre}انفجار المهارة المزدوج: يسمح لوحش حليف يمتلك مهارة نشطة بتفعيل مهارته مرتين في هذا الدور (فردي حليف)"
    if kind == "tutor_active_skill_monster":
        return f"{cost_pre}بصيرة الميدان: يسحب مباشرةً من مجموعتك إلى يدك أول وحش يمتلك مهارة نشطة متاح (فوري)"
    if kind == "skill_power_aura_1t_4":
        return f"{cost_pre}مناورة التركيز: طوال دورك الحالي تزيد قوة ضرر وشفاء جميع مهارات وحوشك النشطة بـ +{v1 or 4} قوة إضافية (فوري)"
    if kind == "skill_spark_5_per_skill_ally":
        return f"{cost_pre}شرارة المهارة: يُلحق بأقوى وحش خصم (حسب التاير ثم الهجوم) {v1 or 5} ضرر عن كل وحش حليف يمتلك مهارة نشطة بساحتك حتى سقف {op.get('cap', 25)} (فوري)"
    if kind == "tempest_strike_skill_ally_atk2_dbl":
        return f"{cost_pre}ضربة العاصفة: يمنح وحشاً حليفاً يمتلك مهارة نشطة (غير حاجز) +{atk or 2} هجوم دائم والضربة المزدوجة لهذا الدور (فردي حليف)"
    if kind == "tutor_two_active_skill_monsters":
        return f"{cost_pre}نداء الخبير: يسحب مباشرةً من مجموعتك إلى يدك وحشين يمتلكان مهارة نشطة بقدر مساحة يدك (فوري)"
    if kind == "rank_synergy_if_skill_used_3_3":
        return f"{cost_pre}تآزر الرتب: إذا فعّلت مهارة نشطة لوحش هذا الدور يمنح جميع وحوشك الحالية +{v1 or 3}/+{v1 or 3} دائم (الدروع دفاع فقط) (جميع الحلفاء)"
    if kind == "skill_recharge_reset_and_cost1":
        return f"{cost_pre}إعادة الشحن: يُعيد تفعيل المهارة النشطة لوحش حليف ويُخفّض تكلفة مهارته النشطة التالية هذا الدور إلى 1 مانا (فردي حليف)"
    if kind == "field_conductor_two_double_skill":
        return f"{cost_pre}المايسترو الميداني: يسمح لأقوى وحشين حليفين يمتلكان مهارات نشطة بتفعيل مهاراتهما مرتين في هذا الدور (فوري)"
    if kind == "tactical_battery_skill_refund_cap4":
        return f"{cost_pre}البطارية التكتيكية: طوال دورك الحالي، كل مهارة نشطة لوحش حليف تُفعّلها تستردّ +1 مانا مؤقتة حتى سقف +{op.get('cap', 4)} مانا (فوري)"
    if kind == "twin_formation_skill_allies_4_2":
        return f"{cost_pre}تشكيل التوائم: يمنح جميع وحوشك التي تمتلك مهارة نشطة +{atk or 4}/+{deff or 2} دائم (الدروع دفاع فقط) (جميع الحلفاء)"
    if kind == "formation_bypass_atk3_1t":
        return f"{cost_pre}اختراق التشكيل: يمنح وحشاً حليفاً (غير حاجز) +{atk or 3} هجوم دائم وتجاوز الاستفزاز والدروع لضرب قائد الخصم مباشرةً لهذا الدور (فردي حليف)"
    if kind == "flank_crush_dmg12_freeze_1r":
        return f"{cost_pre}سحق الأجنحة: يُلحق {v1 or 12} ضرر بالوحشين في خانتي الأجنحة عند الخصم (1 و 6) ويُجمّدهما لمدة {dur or 1} جولة كاملة (فوري)"
    if kind == "tactical_draft_all_skills_disc2_1t":
        return f"{cost_pre}التخفيض التكتيكي: يُخفّض تكلفة جميع مهارات وحوشك النشطة طوال دورك الحالي بـ -{v1 or 2} مانا بحد أدنى 1 مانا (فوري)"
    if kind == "masters_aegis_skill_allies_ward_def4":
        return f"{cost_pre}درع المايسترو: يمنح جميع وحوشك التي تمتلك مهارة نشطة حصانة ضد اللعنات والصمت والقدرات لمدة {dur or 1} جولة مع +{deff or 4} دفاع دائم (جميع الحلفاء)"
    if kind == "grand_skill_surge_power_8_1t":
        return f"{cost_pre}موجة المهارات الكبرى: طوال دورك الحالي تزيد قوة ضرر وشفاء جميع مهارات وحوشك النشطة بـ +{v1 or 8} قوة إضافية (فوري)"
    if kind == "twin_battle_tempo_dbl_strike_skill":
        return f"{cost_pre}إيقاع المعركة المزدوج: يمنح وحشاً حليفاً يمتلك مهارة نشطة (غير حاجز) الضربة المزدوجة وتفعيل مهارته النشطة مرتين هذا الدور (فردي حليف)"
    if kind == "full_arsenal_free_skills_1t":
        return f"{cost_pre}الترسانة الكاملة: طوال دورك الحالي تصبح تكلفة تفعيل مهارات جميع وحوشك النشطة 0 مانا مجاناً (فوري)"
    if kind == "apex_maestro_summon_deck_skill_t3":
        return f"{cost_pre}استدعاء المايسترو: يستدعي مباشرةً من مجموعتك إلى خانة فارغة أقوى وحش يمتلك مهارة نشطة من تاير 1–{op.get('cap', 3)} (فوري)"
    if kind == "focus_maneuver_buff2_strike5":
        return f"{cost_pre}مناورة التركيز: يمنح وحشاً حليفاً يمتلك مهارة نشطة +{atk or 2} هجوم دائم ويُلحق فوراً {v1 or 5} ضرر بالمقابل أو قائد الخصم (فردي حليف)"
    if kind == "tactical_battery_instant_mana_per_skill_ally":
        return f"{cost_pre}البطارية التكتيكية: يمنحك فوراً +1 مانا مؤقتة عن كل وحش حليف يمتلك مهارة نشطة بساحتك حتى سقف +{op.get('cap', 4)} مانا (فوري)"
    if kind == "grand_skill_surge_buff3_aoe8":
        return f"{cost_pre}موجة المهارات الكبرى: يمنح جميع وحوشك التي تمتلك مهارة نشطة +{atk or 3} هجوم دائم ويُلحق فوراً {v1 or 8} ضرر بجميع وحوش الخصم (فوري)"
    if kind == "arena_symphony_reset_all_mana2":
        return f"{cost_pre}سيمفونية الساحة: يُعيد تعيين استخدام المهارة النشطة لجميع وحوشك التي تمتلك مهارات نشطة ويمنحك فوراً +{v1 or 2} مانا مؤقتة (فوري)"
    if kind == "unified_strike_6_per_skill_ally":
        return f"{cost_pre}الضربة الموحّدة: يُلحق بجميع وحوش الخصم وقائد الخصم معاً {v1 or 6} ضرر عن كل وحش حليف يمتلك مهارة نشطة حتى سقف {op.get('cap', 30)} (فوري)"
    if kind == "grand_double_tempo_all_skills":
        return f"{cost_pre}الإيقاع المزدوج الكبير: يسمح لجميع وحوشك الحالية التي تمتلك مهارات نشطة بتفعيل مهاراتها مرتين في هذا الدور (جميع الحلفاء)"
    if kind == "golden_formation_5_5_roles":
        return f"{cost_pre}التشكيل الذهبي: يمنح جميع وحوشك +{v1 or 5}/+{v1 or 5} دائم ويمنح القلب (3 و 4) الاستفزاز والأجنحة (1 و 6) التسرّع (جميع الحلفاء)"
    if kind == "mastery_of_war_summon_two_skill_t4":
        return f"{cost_pre}إتقان فن الحرب: يستدعي مباشرةً من مجموعتك إلى خانتين فارغتين أقوى وحشين يمتلكان مهارة نشطة من تاير 1–{op.get('cap', 4)} (فوري)"
    if kind == "arcane_skill_amp_t7_6_6_reset_mana4":
        return f"{cost_pre}مُضخّم المهارات الأعظم: يمنح جميع وحوشك التي تمتلك مهارة نشطة +{v1 or 6}/+{v1 or 6} دائم ويُعيد تفعيل مهاراتها ويمنحك +{v2 or 4} مانا فورية (فوري)"
    if kind == "aether_surge_mana2_if_spell":
        return f"{cost_pre}تدفّق الأثير: إذا كنت قد لعبت بطاقة سحر أخرى هذا الدور بالفعل يمنحك فوراً +{v1 or 2} مانا مؤقتة لهذا الدور (فوري)"
    if kind == "tutor_first_spell_deck":
        return f"{cost_pre}بصيرة الحكيم: يسحب مباشرةً من مجموعتك إلى يدك أول بطاقة سحر متاحة بقدر مساحة يدك (فوري)"
    if kind == "discount_one_hand_spell_1":
        return f"{cost_pre}ريح الإلهام: يُخفّض تكلفة بطاقة سحر عشوائية في يدك (تكلفتها أعلى من 1) بـ -1 مانا غير متراكم بحد أدنى 1 مانا (فوري)"
    if kind == "mana_overload_4_plus_4_per_spell":
        return f"{cost_pre}فرط المانا: يُلحق بوحش عدو {v1 or 4} ضرر + {v1 or 4} عن كل سحر آخر لعبته هذا الدور بالفعل حتى سقف {op.get('cap', 16)} (فردي خصم)"
    if kind == "chain_spark_aoe_3":
        return f"{cost_pre}الشرارة المتسلسلة: يُلحق فوراً {v1 or 3} ضرر سحري بجميع وحوش الخصم (جميع الخصوم)"
    if kind == "quick_conversion_discard_top_draw_2":
        return f"{cost_pre}التحويل السريع: يُلقي أعلى بطاقة تاير في يدك إلى مقبرتك ليسحب فوراً {op.get('draw', 2)} بطاقات من مجموعتك (فوري)"
    if kind == "mana_recycler_buff_1_per_spell":
        return f"{cost_pre}مُعيد تدوير المانا: يمنح وحشاً حليفاً +1/+1 دائم + +1/+1 عن كل سحر آخر لعبته هذا الدور بالفعل حتى +{op.get('cap', 5)}/+{op.get('cap', 5)} (فردي حليف)"
    if kind == "arcane_mulligan_hand":
        return f"{cost_pre}إعادة تشكيل اليد: يُعيد جميع بطاقات يدك الأخرى لمجموعتك ويخلطها ويسحب فوراً نفس العدد من جديد (فوري)"
    if kind == "tutor_two_spells_deck":
        return f"{cost_pre}البحث في كتاب السحر: يسحب مباشرةً من مجموعتك إلى يدك {op.get('cnt', 2)} بطاقات سحرية بقدر مساحة يدك (فوري)"
    if kind == "aether_spring_perm_mana_1":
        return f"{cost_pre}نبع الأثير: يزيد أثيرك الدائم (المانا القصوى) بـ +{v1 or 1} مانا دائمة فوراً بحد أقصى 7 (فوري)"
    if kind == "arcane_bolt_3x5_random":
        return f"{cost_pre}صاعقة الأركين: يُطلق فوراً {op.get('cnt', 3)} صواعق سحرية عشوائية بقيمة {v1 or 5} ضرر لكل صاعقة على الأعداء أو قائد الخصم (فوري)"
    if kind == "discount_all_hand_spells_1":
        return f"{cost_pre}الانسجام الأثيري: يُخفّض تكلفة جميع بطاقات السحر في يدك بـ -1 مانا غير متراكم بحد أدنى 1 مانا (فوري)"
    if kind == "copy_cheapest_hand_spell_t3":
        return f"{cost_pre}مرآة التعويذة: ينسخ أرخص بطاقة سحر أخرى في يدك (تاير 1–{op.get('cap', 3)}) ويضيف نسخة منها ليدك بتكلفتها الأصلية (فوري)"
    if kind == "melt_enemy_cur_def_50":
        return f"{cost_pre}إذابة الدرع السحري: يُنقص الدفاع الحالي لوحش خصم بنسبة -{pct or 50}% فوراً بحد أدنى 1 دفاع (فردي خصم)"
    if kind == "starstorm_aoe_3_plus_2_per_spell":
        return f"{cost_pre}شظايا النجوم: يُلحق بجميع وحوش الخصم {v1 or 3} ضرر + {v2 or 2} عن كل سحر آخر لعبته هذا الدور حتى سقف {op.get('cap', 11)} (جميع الخصوم)"
    if kind == "deep_insight_draw_3":
        return f"{cost_pre}البصيرة العميقة: يسحب فوراً {op.get('draw', 3)} بطاقات من مجموعتك إلى يدك بقدر مساحة يدك (فوري)"
    if kind == "mind_storm_6_per_hand_spell":
        return f"{cost_pre}عاصفة العقل: يُلحق بقائد الخصم مباشرةً {v1 or 6} ضرر عن كل بطاقة سحر في يدك حالياً حتى سقف {op.get('cap', 30)} (فوري)"
    if kind == "power_battery_perm1_temp2":
        return f"{cost_pre}بطارية الأثير: يزيد أثيرك الدائم +{v1 or 1} (حتى سقف 7) ويمنحك فوراً +{v2 or 2} مانا مؤقتة لهذا الدور (فوري)"
    if kind == "arcane_echo_copy_last_own_spell_1m":
        return f"{cost_pre}الصدى السحري الفوري: ينسخ آخر بطاقة سحر أخرى لعبتها في المعركة (تاير 1–{op.get('cap', 4)}) ويضيفها ليدك بتكلفة 1 مانا (فوري)"
    if kind == "arcane_cleave_11_adj_6":
        return f"{cost_pre}قاطع الأركين: يُلحق {v1 or 11} ضرر سحري بوحش عدو و {v2 or 6} ضرر بكل جار ملاصق له (فردي خصم)"
    if kind == "ancient_mana_flood_perm_2":
        return f"{cost_pre}فيضان المانا القديم: يزيد أثيرك الدائم (المانا القصوى) بـ +{v1 or 2} مانا دائمة فوراً بحد أقصى 7 (فوري)"
    if kind == "magic_torrent_discount_all_hand_2_draw1":
        return f"{cost_pre}سيل السحر: يُخفّض تكلفة جميع بطاقات يدك بـ -{v1 or 2} مانا غير متراكم بحد أدنى 1 ويسحب بطاقة واحدة من مجموعتك (فوري)"
    if kind == "archive_wisdom_bounce_deck_t5_tutor":
        return f"{cost_pre}أرشيف الحكمة: يُعيد أقوى وحش خصم تاير 1–{op.get('cap', 5)} إلى مجموعة الخصم ويسحب لك فوراً بطاقة سحر من مجموعتك (فوري)"
    if kind == "divine_power_burst_4x8_random":
        return f"{cost_pre}انفجار القوة السماوية: يُطلق فوراً {op.get('cnt', 4)} صواعق سحرية عشوائية بقيمة {v1 or 8} ضرر لكل صاعقة على الأعداء أو قائد الخصم (فوري)"
    if kind == "starfall_volley_6x7_random":
        return f"{cost_pre}مطر النجوم: يُطلق فوراً {op.get('cnt', 6)} صواعق نجمية عشوائية بقيمة {v1 or 7} ضرر لكل صاعقة على وحوش الخصم أو قائد الخصم (فوري)"
    if kind == "grand_echo_copy_2x_last_spell_minus2":
        return f"{cost_pre}الصدى العظيم: ينسخ آخر بطاقة سحر أخرى لعبتها (تاير 1–{op.get('cap', 5)}) مرتين ليدك بتكلفة مخفضة بمقدار -{v1 or 2} مانا بحد أدنى 1 (فوري)"
    if kind == "overwhelming_aether_max7_tutor2_temp2":
        return f"{cost_pre}الأثير الساحق: يرفع أثيرك الدائم فوراً إلى 7 ويسحب {op.get('cnt', 2)} بطاقة سحر من مجموعتك ويمنحك +{v1 or 2} مانا مؤقتة لهذا الدور (فوري)"
    if kind == "arcane_tempest_aoe14_draw_per_kill":
        return f"{cost_pre}عاصفة الأركين: يُلحق بجميع وحوش الخصم {v1 or 14} ضرر سحري ويسحب بطاقة عن كل وحش قُتل حتى سقف {op.get('cap', 3)} (فوري)"
    if kind == "grand_polymorph_all_enemies_sheep":
        return f"{cost_pre}التحويل الأعظم: يُحوّل جميع وحوش الخصم غير المنيعة للسحر (بلا سقف تاير) فوراً إلى خراف أثيرية (1 هجوم / 1 دفاع بلا قدرات) (فوري)"
    if kind == "spellbook_nova_16_plus_4_per_spell_cap36":
        return f"{cost_pre}مستعر كتاب السحر: يُلحق بجميع وحوش الخصم وبقائد الخصم {v1 or 16} ضرر + {v2 or 4} ضرر عن كل سحر آخر بيدك أو لعبته هذا الدور حتى سقف {op.get('cap', 36)} (فوري)"
    if kind in ("spawn_token", "spawn_tokens"):
        n = cnt or v1 or 1
        return f"{cost_pre}يستدعي {n} وحش مساعد (توكن) إلى ساحتك"
    if kind in ("gain_temp_mana", "temp_mana"):
        return f"{cost_pre}يمنحك +{v1 or 1} مانا مؤقتة لهذا الدور"
    if kind == "perm_mana":
        return f"{cost_pre}يمنحك +{v1 or 1} مانا دائمة"
    if kind == "pure_draw":
        return f"{cost_pre}يسحب {v1 or cnt or 1} بطاقة من مجموعتك"
    if kind == "revive_board":
        return f"{cost_pre}يبعث وحشاً من مقبرتك إلى الساحة"
    if kind == "execute_enemy":
        return f"{cost_pre}يعدم وحشاً عدواً فوراً" + (f" (إذا دفاعه أقل من {op.get('exec_below')})" if op.get("exec_below") else "")
    if kind == "mind_control":
        return f"{cost_pre}يسيطر على وحش عدو وينقله لصفّك"
    if kind == "grant_double_strike":
        return f"{cost_pre}يمنح وحشاً حليفاً ضربة مزدوجة"
    if kind == "mirror_aether_strike":
        return f"{cost_pre}ضربة أثيرية تلحق ضرراً حسب مانا الخصم (معامل ×{v1 or 1})"
    if kind == "corpse_explosion":
        return f"{cost_pre}انفجار مقبرة يلحق ضرراً للأعداء حسب عدد موتى المقبرة (قيمة {v1})"
    if kind == "relocate_self":
        return f"{cost_pre}ينقل الوحش إلى خانة أخرى فارغة في ساحتك"
    _STANCE_HUMAN_AR = {
        (101, "arm_stance_a"): "خيار الموقف الخفي (A) — صدمة الردع: عند هجوم خصم عليه قبل الضرر يُعالج قائدك +14 حياة ويُنقص هجوم المهاجم -2 دائم",
        (101, "arm_stance_b"): "خيار الموقف الخفي (B) — امتصاص التجاهل: نهاية دور الخصم بلا هجوم عليه يُعالج أضعف حليف آخر +8 دفاع ويُعالج قائدك +10 حياة",
        (102, "arm_stance_a"): "خيار الموقف الخفي (A) — درع الرمال الحي: عند هجوم خصم عليه يُخفّض الضربة -50% ويستعيد نفسه +8 دفاع",
        (102, "arm_stance_b"): "خيار الموقف الخفي (B) — واحة العاصفة: عند أول هجوم خصم على حليف آخر أو قائدك بلا استهدافه يُعالج قائدك +22 حياة ويُعمي المهاجم حتى نهاية دوره القادم (تتأثر أي هجمات إضافية في نفس الدور ولا يتغير هدف الهجمة الأولى)",
        (103, "arm_stance_a"): "خيار الموقف الخفي (A) — رحيق الانتقام: عند موته في دور الخصم يُعالج كل حلفائك الأحياء +10 دفاع ويُطهّرهم من اللعنات",
        (103, "arm_stance_b"): "خيار الموقف الخفي (B) — شوك التجدّد: نهاية دور الخصم إذا نجا يكسب +4 هجوم دائم ويستعيد +10 دفاع",
        (104, "arm_stance_a"): "خيار الموقف الخفي (A) — تيار الغسل: عند أول بطاقة سحر للخصم يُطهّر كل حلفائك ويُعالج قائدك +28 حياة",
        (104, "arm_stance_b"): "خيار الموقف الخفي (B) — دوّامة القتال: عند أول هجوم للخصم دون لعب سحر يُنقص هجوم المهاجم -4 دائم ويُعالج الهدف +12",
        (105, "arm_stance_a"): "خيار الموقف الخفي (A) — ميثاق الشهيد: عند أول هجوم أو استهداف عدائي عليه يُعالج قائدك بمقدار الدفاع المفقود فعلياً حتى سقف +35",
        (105, "arm_stance_b"): "خيار الموقف الخفي (B) — إشراقة الصمت: نهاية دور الخصم دون أي هجوم أو استهداف عليه يستعيد 100% دفاعه ويكسب ضربة مزدوجة لدورك القادم",
        (106, "arm_stance_a"): "خيار الموقف الخفي (A) — كمين الجبل المقدس: عند أول هجوم مباشر على قائدك يُعالج قائدك +40 حياة ويُلحق بالمهاجم 18 ضرر ردع",
        (106, "arm_stance_b"): "خيار الموقف الخفي (B) — نهضة المفترس: نهاية دور الخصم إذا هاجم وحوشك ولم يمس القائد يستعيد كل حلفائك 50% من دفاعهم المفقود ويكسب حصانة سحر 1 جولة",
        (107, "arm_stance_a"): "خيار الموقف الخفي (A) — ملاذ الجليد المطلق: عند أول سحر أو مهارة نشطة للخصم يُجمّد أقوى عدو 1 جولة ويُعالج قائدك +45 حياة ويُطهّر كل حلفائك",
        (107, "arm_stance_b"): "خيار الموقف الخفي (B) — عقوبة الجمود: نهاية دور الخصم دون أي سحر أو مهارة نشطة يستعيد كل حلفائك 100% دفاعهم ويكسبون درع نجاة لمرة واحدة",
        (108, "arm_stance_a"): "خيار الموقف الخفي (A) — نار الوصاية: عند هجوم خصم على حليف آخر (بشرط عدم ضرب الدرع) يمتص الدرع 50% من الضرر فعلياً ويُعالج الحليف +10 دفاع",
        (108, "arm_stance_b"): "خيار الموقف الخفي (B) — جمرة التطهير: عند استدعاء الخصم وحشاً في الخانة المقابلة أو المجاورة يُلحق به 8 ضرر ناري ويُعالج قائدك +18 حياة",
        (109, "arm_stance_a"): "خيار الموقف الخفي (A) — زوبعة الشفاء: عند أول هجوم للخصم على أحد جاري الدرع يُعالج الجار +18 دفاع ويُعمي ذلك المهاجم حتى نهاية دوره القادم (تتأثر أي هجمات إضافية في نفس الدور ولا يتغير هدف الهجمة الأولى)",
        (109, "arm_stance_b"): "خيار الموقف الخفي (B) — حصن السراب: عند قبول تفعيل أول مهارة نشطة للخصم يُعالج قائدك +30 حياة ويستعيد الدرع +20 دفاع",
        (110, "arm_stance_a"): "خيار الموقف الخفي (A) — إعصار القداسة: عند هجوم قتالي على الدرع قبل الضرر يُعالج قائدك +55 حياة ويُعيد المهاجم ليد الخصم ويلغي الهجوم",
        (110, "arm_stance_b"): "خيار الموقف الخفي (B) — رياح الحرمان: نهاية دور الخصم دون أي هجوم قتالي على الدرع يُزيل منع الشفاء ويُعالج قائدك +40 حياة وكل حلفائك +25 دفاع",
        (111, "arm_stance_a"): "خيار الموقف الخفي (A) — ضريبة التضحية: عند تضحية الخصم لرفع الأثير يُجمّد 1 مانا لدوره القادم ويُلحق بقائده 8 ضرر",
        (111, "arm_stance_b"): "خيار الموقف الخفي (B) — كمين السحب: عند استخدام الخصم سحب الأثير يُلقي 1 بطاقة عشوائية من يده ويكسب هذا الوحش +3 هجوم دائم",
        (112, "arm_stance_a"): "خيار الموقف الخفي (A) — حرق الفائض: نهاية دور الخصم إذا تبقّى معه 2+ مانا يُلحق بقائده 6 ضرر عن كل مانا متبقية حتى سقف 24",
        (112, "arm_stance_b"): "خيار الموقف الخفي (B) — ضريبة الإنفاق: نهاية دور الخصم إذا تبقّى معه 0 أو 1 مانا يُجمّد 1 مانا لدوره القادم ويُلحق بأقوى عدو 8 ضرر",
        (113, "arm_stance_a"): "خيار الموقف الخفي (A) — جمارك الثقيل: عند استدعاء وحش 4+ مانا يُعيده ليده بتكلفة +1، وعند لعب سحر 4+ مانا يُجمّد 2 مانا لدوره القادم",
        (113, "arm_stance_b"): "خيار الموقف الخفي (B) — حظر الإمداد: نهاية دور الخصم دون لعب وحش أو سحر بتكلفة 4+ مانا يمنعه من سحب بطاقته الطبيعية دوره القادم",
        (114, "arm_stance_a"): "خيار الموقف الخفي (A) — فخ التوسع: عند استدعاء الخصم وحشه الثاني في نفس الدور يُصمته ويُثبته حتى نهاية دوره القادم ويُجمّد 1 مانا",
        (114, "arm_stance_b"): "خيار الموقف الخفي (B) — خنق الساحة: نهاية دور الخصم إذا استدعى 0 أو 1 وحش فقط يُقفل أول خانة فارغة لديه دوره القادم ويُنقص هجوم أقوى عدو -4 دائم",
        (115, "arm_stance_a"): "خيار الموقف الخفي (A) — مصادرة التخزين: نهاية دور الخصم إذا بقي بيده 4+ بطاقات يُلقي 2 عشوائياً ويُلحق بقائده 12 ضرر",
        (115, "arm_stance_b"): "خيار الموقف الخفي (B) — جفاف اليد: نهاية دور الخصم إذا بقي بيده 3 بطاقات أو أقل يمنعه من السحب الطبيعي دوره القادم ويكسب +5 هجوم دائم",
        (116, "arm_stance_a"): "خيار الموقف الخفي (A) — نزف الأثير: عند لعب الخصم سحراً أو بيئة أو عهداً أو قائداً يُنقص أثيره الدائم -1 ويُجمّد 1 مانا لدوره القادم",
        (116, "arm_stance_b"): "خيار الموقف الخفي (B) — صقيع العمالقة: نهاية دور الخصم دون سحر أو بطاقة خاصة يُجمّد أقوى وحشين له دوره القادم ويُزيل زيادات الهجوم والدفاع الدائمة عنهما",
        (117, "arm_stance_a"): "خيار الموقف الخفي (A) — الإغلاق الكبير: عند لعب الخصم بطاقته الثانية في الدور يُجمّد 3 مانا لدوره القادم ويُصمت كل وحوشه ويمنعه من تضحية الأثير",
        (117, "arm_stance_b"): "خيار الموقف الخفي (B) — المجاعة الكبرى: نهاية دور الخصم إذا لعب 0 أو 1 بطاقة يُلقي 2 عشوائياً ويُنقص أثيره الدائم -1 ويُعيد أقوى عدو لمجموعته",
        (118, "arm_stance_a"): "خيار الموقف الخفي (A) — تجريد الجبابرة: عند أول هجوم خصم بهجوم فعّال 10+ (على وحدة أو القائد) يُنزع سلاحه طوال دوره القادم ويُجمّد 1 مانا",
        (118, "arm_stance_b"): "خيار الموقف الخفي (B) — حصار التردد: نهاية دور الخصم دون هجوم بـ 10+ هجوم يفرض ضريبة +1 مانا على مهاراته ويُقفل أول خانة فارغة لدوره القادم",
        (119, "arm_stance_a"): "خيار الموقف الخفي (A) — كتم القدرات: عند قبول أول مهارة نشطة للخصم يُقفل كل مهارات ذلك الوحش دوره القادم ويُلحق بقائده 15 ضرر ويُجمّد 2 مانا",
        (119, "arm_stance_b"): "خيار الموقف الخفي (B) — ضريبة المخطوطات: نهاية دور الخصم دون مهارة نشطة يفرض ضريبة +2 مانا على كل سحره دوره القادم ويُزيل زيادات الهجوم والدفاع الدائمة عن أقوى عدو",
        (120, "arm_stance_a"): "خيار الموقف الخفي (A) — طرد الغزاة: عند أول هجوم قتالي للخصم يُعيد المهاجم ليده ويُلغي الهجوم ويفرض ضريبة +2 مانا على استدعاء جميع وحوش يده دوره القادم",
        (120, "arm_stance_b"): "خيار الموقف الخفي (B) — الحصار المطلق: نهاية دور الخصم دون أي هجوم قتالي يُحطم عهده النشط (أو يُنقص أثيره الدائم -1) ويُجمّد 2 مانا ويمنع سحبه الطبيعي دوره القادم",
        (121, "arm_stance_a"): "خيار الموقف الخفي (A) — إشعال الموت: عند موت أول حليف آخر في دور الخصم يُشعل القاتل (أو أقوى عدو) بحرق 6 ضرر/دور لجولتين ويُلحق بقائد الخصم 6 ضرر",
        (121, "arm_stance_b"): "خيار الموقف الخفي (B) — لهب الجوار: نهاية دور الخصم بلا موت أي حليف يُلحق 4 ضرر بكل عدو في الخانات المقابلة والمجاورة ويكسب +2 هجوم دائم",
        (122, "arm_stance_a"): "خيار الموقف الخفي (A) — صدمة الصقيع الحراري: عند أول شفاء للخصم يُصيب قائده بمنع الشفاء لدوره القادم ويُلحق به 12 ضرر مباشر",
        (122, "arm_stance_b"): "خيار الموقف الخفي (B) — لسعة الجفاف: نهاية دور الخصم بلا شفاء يُلحق بأضعف عدو دفاعاً 9 ضرر ويُشعله بحرق 6 ضرر/دور لجولتين",
        (123, "arm_stance_a"): "خيار الموقف الخفي (A) — بركان القلب: نهاية دور الخصم بوجود عدو في خانتي القلب (3 أو 4) يُلحق بكل منهما 10 ضرر وحرق 6 ضرر/دور لجولتين",
        (123, "arm_stance_b"): "خيار الموقف الخفي (B) — حريق الأجنحة: نهاية دور الخصم بخلو القلب (3 و4) يُلحق 8 ضرر بكل عدو في الأجنحة (1، 2، 5، 6) و10 ضرر بقائده",
        (124, "arm_stance_a"): "خيار الموقف الخفي (A) — تفجير اللهب: نهاية دور الخصم إذا وُجد عدو محترق يستهلك الحرق ويُلحق 12 ضرر بكل محترق + 8 ضرر بقائده عن كل محترق حتى سقف 24",
        (124, "arm_stance_b"): "خيار الموقف الخفي (B) — الإشعال الشامل: نهاية دور الخصم دون أي عدو محترق يُشعل جميع الأعداء بحرق 6 ضرر/دور لجولتين ويكسب +4 هجوم دائم",
        (125, "arm_stance_a"): "خيار الموقف الخفي (A) — عاصفة الجمر: نهاية دور الخصم بـ 3+ وحوش أحياء يُلحق بجميعهم 10 ضرر ويُشعلهم بحرق 6 ضرر/دور لجولتين",
        (125, "arm_stance_b"): "خيار الموقف الخفي (B) — عرش مكشوف: نهاية دور الخصم بـ 2 وحش أو أقل يُلحق بقائده 22 ضرر ويُزيل عكس الضرر والمراوغة المكتسبة عن أعدائه",
        (126, "arm_stance_a"): "خيار الموقف الخفي (A) — محرقة الانتقام: عند تلقي قائدك أول ضرر من الخصم يُلحق بجميع وحوش الخصم 12 ضرر وبقائده 18 ضرر",
        (126, "arm_stance_b"): "خيار الموقف الخفي (B) — صواعق الأمان: نهاية دور الخصم دون أي ضرر لقائدك يكسب +9 هجوم دائم ويُطلق 3 صواعق نارية عشوائية بقيمة 8 ضرر على الأعداء أو القائد",
        (127, "arm_stance_a"): "خيار الموقف الخفي (A) — انفجار الضحية: عند موت أول وحش للخصم في دوره ينفجر بـ 14 ضرر لكل عدو آخر و20 ضرر بقائد الخصم",
        (127, "arm_stance_b"): "خيار الموقف الخفي (B) — غضب الشمس: نهاية دور الخصم بلا أي موت في جيشه يُلحق 14 ضرر بكل أعدائه و25 ضرر بقائده ويُشعل الناجين بحرق 6 ضرر/دور لجولتين",
        (128, "arm_stance_a"): "خيار الموقف الخفي (A) — شوك الجمر: عند هجوم قتالي على الدرع يُلحق بالمهاجم 8 ضرر وحرق 6 ضرر/دور لجولتين ويجعله هشاً (+50% ضرر متلقى في دورك القادم)",
        (128, "arm_stance_b"): "خيار الموقف الخفي (B) — صهر الحصون: نهاية دور الخصم بلا هجوم على الدرع يُلحق بأعلى عدو في الدفاع الأقصى 30% من دفاعه الأقصى (بين 8 و18 ضرر)",
        (129, "arm_stance_a"): "خيار الموقف الخفي (A) — فخ الأطراف: عند استدعاء الخصم في الخانتين الطرفيتين (1 أو 6) يُلحق بالمستدعى 14 ضرر وبقائد الخصم 12 ضرر",
        (129, "arm_stance_b"): "خيار الموقف الخفي (B) — فخ الداخل: عند استدعاء الخصم في الخانات الداخلية (2 إلى 5) يُلحق 10 ضرر بالمستدعى و8 بكل جار ويُشعلهم جميعاً بحرق 6 ضرر/دور لجولتين",
        (130, "arm_stance_a"): "خيار الموقف الخفي (A) — انفجار النواة: عند موت الدرع في دور الخصم (مع باسفه 18 جماعي) يُلحق بقائد الخصم 30 ضرر ويُشعل كل ناجٍ بحرق 6 ضرر/دور لـ 3 جولات",
        (130, "arm_stance_b"): "خيار الموقف الخفي (B) — نبض الجحيم: نهاية دور الخصم والدرع حي يُلحق 12 ضرر بكل عدو (وترتفع إلى 27 ضرر على كل عدو محترق) و24 ضرر بقائد الخصم",
        (131, "arm_stance_a"): "خيار الموقف الخفي (A) — نزيف التتابع: عند تنفيذ الخصم ثاني هجوم قتالي في نفس الدور يُصيب المهاجم الثاني بالنزيف لـ 3 أدوار فعلية ويُنقص دفاعه الأقصى -3 دائم",
        (131, "arm_stance_b"): "خيار الموقف الخفي (B) — سم السكون: نهاية دور الخصم بـ 0 أو 1 هجوم قتالي يُسمّم أقوى عدو بالسم الدائم ويُلحق به 3 ضرر فوري (أو 4 ضرر للقائد إن فرغت الساحة)",
        (132, "arm_stance_a"): "خيار الموقف الخفي (A) — بؤرة الوباء: نهاية دور الخصم بوجود وحشين متجاورين يُصيب أول زوج مؤهل بالعدوى لـ 4 جولات ويُلحق بكل منهما 3 ضرر",
        (132, "arm_stance_b"): "خيار الموقف الخفي (B) — سم العزلة: نهاية دور الخصم دون أي وحشين متجاورين يُنقص دفاع أقوى عدو الأقصى -6 دائم ويُسمّمه دائماً (أو 8 ضرر للقائد إن فرغت الساحة)",
        (133, "arm_stance_a"): "خيار الموقف الخفي (A) — عدوى الصف المتراص: عند استدعاء الخصم وحشاً بجوار وحش حي يُصيب المستدعى بالعدوى لـ 4 جولات و4 ضرر ويُسمّم جيرانه الملاصقين",
        (133, "arm_stance_b"): "خيار الموقف الخفي (B) — لعنة المنبوذ: عند استدعاء الخصم وحشاً في خانة معزولة يضع عليه اللعنة المتنقلة (5 ضرر/دور) ويُنقص دفاعه الأقصى -5 دائم",
        (134, "arm_stance_a"): "خيار الموقف الخفي (A) — جرح المفترس: عند أول هجوم قتالي على حليف متضرر يُصيب المهاجم بالنزيف لـ 3 أدوار والهشاشة (+50% دورك القادم) و6 ضرر",
        (134, "arm_stance_b"): "خيار الموقف الخفي (B) — سم الدرع السليم: عند أول هجوم قتالي على حليف بدفاعه الكامل يُسمّم المهاجم دائماً ويُنقص دفاعه الأقصى -8 دائم ويمنح الحليف +4 دفاع دائم",
        (135, "arm_stance_a"): "خيار الموقف الخفي (A) — تسريع الوباء: نهاية دور الخصم بوجود عدو حي مصاب يُفعّل نبضة دورية إضافية للسم والعدوى والحرق دون إنقاص عدادها، وبوجود مرضين مختلفين فأكثر يُلحق +8 ضرر وتآكل -6 دفاع أقصى",
        (135, "arm_stance_b"): "خيار الموقف الخفي (B) — نشر السلالة: نهاية دور الخصم دون أي عدو مصاب يُصيب أقوى عدو بالسم والعدوى ويُصيب ثاني أقوى عدو (أو نفسه إن كان وحيداً) بالنزيف لـ 3 أدوار (أو 16 ضرر للقائد إن فرغت الساحة)",
        (136, "arm_stance_a"): "خيار الموقف الخفي (A) — سم المخطوطات: عند لعب الخصم أول سحر يُسمّم جميع أعدائه دائماً ويُصيب قائده بمنع الشفاء لدوره القادم ويُنقص دفاع أقوى عدو الأقصى -12 دائم",
        (136, "arm_stance_b"): "خيار الموقف الخفي (B) — طاعون الاستدعاء: عند استدعاء الخصم أول وحش يُصيبه بالعدوى لـ 4 جولات والنوم لدوره القادم ويربطه بالألم المشترك مع أقوى عدو آخر (أو يُسمّمه إن كان وحيداً)",
        (137, "arm_stance_a"): "خيار الموقف الخفي (A) — ثأر السُّم المطلق: عند أول ضرر لأي حليف من الخصم يُصيب كل الأعداء بالسم والعدوى ويُنقص دفاعهم الأقصى -25% دائم ويُلحق 10 ضرر بكل عدو يحمل مرضين مختلفين فأكثر",
        (137, "arm_stance_b"): "خيار الموقف الخفي (B) — شلل الوباء الصامت: نهاية دور الخصم دون أي ضرر لحلفائك يُعدم أقوى عدو مصاب (موتاً طبيعياً) أو يُصيب أقوى وحشين بالسم والنزيف والنوم مع 18 ضرر للقائد ومنع الشفاء",
        (138, "arm_stance_a"): "خيار الموقف الخفي (A) — كمين أشواك القلب: عند أول هجوم قتالي على حليف في قلب ساحتك (3 أو 4) يُصيب المهاجم بالنزيف لـ 3 أدوار والسم الدائم و6 ضرر",
        (138, "arm_stance_b"): "خيار الموقف الخفي (B) — عدوى الأجنحة: عند أول هجوم قتالي على حليف في أجنحتك (1، 2، 5، 6) يُصيب المهاجم بالعدوى لـ 4 جولات وتآكل -6 دفاع أقصى و4 ضرر لجيرانه بساحة الخصم",
        (139, "arm_stance_a"): "خيار الموقف الخفي (A) — انفجار الغدد السامة: عند بلوغ الضرر الفعلي على الدرع 15+ ضرر أو موته في دور الخصم يُسمّم كل الأعداء ويُنقص دفاع أقوى وحشين -8 دائم و12 ضرر للقائد",
        (139, "arm_stance_b"): "خيار الموقف الخفي (B) — جذور النزيف والسبات: نهاية دور الخصم والدرع حي بضرر أقل من 15 يُصيب أقوى عدو بالنزيف لـ 3 أدوار والنوم ويضع اللعنة المتنقلة (6 ضرر/دور) على ثاني أقوى عدو",
        (140, "arm_stance_a"): "خيار الموقف الخفي (A) — سم المبادرة القتالية: إذا كان أول فعل من (قتال/سحر/مهارة) هو هجوم قتالي يُصيب كل الأعداء بالنزيف والهشاشة ويُنقص دفاع المهاجم الأقصى -40% و20 ضرر للقائد",
        (140, "arm_stance_b"): "خيار الموقف الخفي (B) — طاعون المبادرة السحرية: إذا كان أول فعل سحراً أو مهارة (أو 0 أفعال من الثلاثة) يُصيب كل الأعداء بالسم والعدوى مع نبضة دورية إضافية فورية و22 ضرر للقائد ومنع الشفاء",
        (141, "arm_stance_a"): "خيار الموقف الخفي (A) — درع الصمود ضد الأقوياء: عند أول هجوم قتالي بوحش هجومه الفعّال أعلى من هذا الوحش يكتسب تقليل ضرر -4 (يشمل الضربة) ويمنح أضعف حليف +5 دفاع دائم",
        (141, "arm_stance_b"): "خيار الموقف الخفي (B) — حصن الاستهتار: نهاية دور الخصم دون هجوم بوحش أقوى هجوماً يكسب +4 دفاع دائم واستفزاز ويُلحق 4 ضرر بأقوى عدو",
        (142, "arm_stance_a"): "خيار الموقف الخفي (A) — جدار الكثرة: نهاية دور الخصم بوجود عدد أعداء أكبر من حلفائك يكسب كل حلفائك +3 دفاع دائم ويكسب عكس ضرر 50% غير متراكم",
        (142, "arm_stance_b"): "خيار الموقف الخفي (B) — تعبئة الحصن: نهاية دور الخصم بتساوي أو تفوق ساحتك يكسب +6 دفاع دائم أولاً ثم يُلحق بأعلى عدو هجوماً 25% من دفاعه الحالي (4–12 ضرر)",
        (143, "arm_stance_a"): "خيار الموقف الخفي (A) — حراسة الثغرة: عند أول هجوم على حليف غير حاجز وغير مستفز يفرض سقف 8 ضرر على الضربة ويكسب +5 دفاع دائم ويُلحق 7 ضرر بالمهاجم",
        (143, "arm_stance_b"): "خيار الموقف الخفي (B) — تعزيز خط الدفاع: نهاية دور الخصم دون هجوم على حليف مكشوف يمنح الحواجز والمستفزين +6 دفاع دائم ثم يستدعي جداراً حجرياً (0/14 باستفزاز)",
        (144, "arm_stance_a"): "خيار الموقف الخفي (A) — درع المرتدّ الناري: عند أول هجوم على أعلى حليف لديك هجوماً يمنحه +8 دفاع دائم ويرتد على المهاجم 50% من هجومه الفعّال (يلغي الضربة إن مات المهاجم)",
        (144, "arm_stance_b"): "خيار الموقف الخفي (B) — تحصين القمة: نهاية دور الخصم دون هجوم على أعلى حليف هجوماً يكسب +10 دفاع دائم وحصانة سحر جولة ويُلحق 10 ضرر بالخانة المقابلة (أو القائد)",
        (145, "arm_stance_a"): "خيار الموقف الخفي (A) — حصن ضد التركيز: عند تعرض نفس الحليف لهجوم قتالي ثانٍ يمنحه +14 دفاع دائم ويُجمّد المهاجم الثاني لدوره القادم (تكتمل الضربة) مع 10 ضرر ردع",
        (145, "arm_stance_b"): "خيار الموقف الخفي (B) — جدار الصف الموحد: نهاية دور الخصم دون تركيز هجومين على نفس الحليف يكسب كل حلفائك +5 دفاع دائم وأضعف حليفين درع نجاة لمرة واحدة",
        (146, "arm_stance_a"): "خيار الموقف الخفي (A) — نداء القلعة المحاصَرة: عند أول ضرر يترك حليفاً تحت 50% من دفاعه الأقصى أو يقتله يكسب كل حلفائك +8 دفاع دائم وتقليل -5 ضرر ويُلحق بأقوى عدو 50% من دفاعه (سقف 22)",
        (146, "arm_stance_b"): "خيار الموقف الخفي (B) — هيبة السور السليم: نهاية دور الخصم دون كسر أي حليف تحت 50% أو موته يكسب +10 دفاع دائم وعكس ضرر 50% ويُلحق 16 ضرر بأقوى عدو و16 للقائد",
        (147, "arm_stance_a"): "خيار الموقف الخفي (A) — ارتداد الجبل الأعظم: عند بلوغ إجمالي الضرر الفعلي للخصم 25+ يكسب كل حلفائك +10 دفاع دائم وعكس ضرر 50% مع 20 ضرر جماعي لكل الأعداء و20 للقائد",
        (147, "arm_stance_b"): "خيار الموقف الخفي (B) — سحق التحصين الكامل: نهاية دور الخصم بضرر إجمالي أقل من 25 يُلحق بكل الأعداء 50% من دفاعه الأقصى (18–30 ضرر) ويكسب استفزاز وحصانة سحر ودرع نجاة",
        (148, "arm_stance_a"): "خيار الموقف الخفي (A) — حصن النصف الأيسر: عند أول هجوم على حليف في الخانات 1–3 يكسب حلفاء اليسار +6 دفاع دائم ويُجمّد المهاجم لدوره القادم مع 6 ضرر",
        (148, "arm_stance_b"): "خيار الموقف الخفي (B) — حصن النصف الأيمن: عند أول هجوم على حليف في الخانات 4–6 يكسب حلفاء اليمين +6 دفاع دائم ويُنزع سلاح المهاجم لدوره القادم مع 6 ضرر",
        (149, "arm_stance_a"): "خيار الموقف الخفي (A) — صدمة الحصار المتكرر: عند ثاني ضربة ضرر مباشر على الدرع أو موته في دور الخصم يستعيد +18 دفاع (إن نجا) ويُنقص هجوم كل غير الحواجز -4 دائم و8 ضرر جماعي",
        (149, "arm_stance_b"): "خيار الموقف الخفي (B) — درع البرق الاحتياطي: نهاية دور الخصم والدرع حي بـ 0–1 ضربة مباشرة يمنح أقوى حليفين +8 دفاع دائم وعكس ضرر 50% ويُلحق 12 ضرر بأقوى عدو",
        (150, "arm_stance_a"): "خيار الموقف الخفي (A) — كسر الهجمة الشاملة: عند جمع الخصم بين هجوم قتالي ولعب بطاقة في نفس الدور يكسب كل حلفائك +10 دفاع دائم ودرع نجاة و15 ضرر جماعي (25 على المهاجمين) ونزع سلاح أقوى غير حاجز",
        (150, "arm_stance_b"): "خيار الموقف الخفي (B) — قلعة الاستنزاف الحديدية: نهاية دور الخصم دون الجمع بين الهجوم ولعب بطاقة يستدعي جدارين حجريين (0/18 باستفزاز) ويمنح كل حلفائك عكس ضرر 50% وحصانة سحر و22 ضرر للقائد",
        (151, "arm_stance_a"): "خيار الموقف الخفي (A) — نسخ الإمداد: عند أول سحب إضافي للخصم ينسخ بطاقة عشوائية من مجموعة الخصم إلى يدك بتكلفة -1 مانا (دون حذفها من مجموعته)",
        (151, "arm_stance_b"): "خيار الموقف الخفي (B) — تخفي المراقب: نهاية دور الخصم دون سحب إضافي يكسب التخفي و+3 هجوم دائم وينسخ أرخص بطاقة في يد الخصم ليدك",
        (152, "arm_stance_a"): "خيار الموقف الخفي (A) — سرقة التعزيزات: نهاية دور الخصم بوجود عدو يحمل زيادات دائمة فوق إحصائياته الأساسية يسرقها منه إلى هذا الوحش (حتى +6/+6)",
        (152, "arm_stance_b"): "خيار الموقف الخفي (B) — سراب المراوغة: نهاية دور الخصم دون أي عدو معزّز دائماً يكسب التخفي و+25% مراوغة (سقف 50%) و+3 هجوم دائم",
        (153, "arm_stance_a"): "خيار الموقف الخفي (A) — مرآة الصغار: عند استدعاء الخصم وحشاً من تاير 1–3 يستدعي نسخة أصلية مطابقة بساحتك (أو ليدك بـ -1 مانا) ويكسب التخفي",
        (153, "arm_stance_b"): "خيار الموقف الخفي (B) — قلب العملاق: عند استدعاء الخصم وحشاً من تاير 4–7 يقلب هجومه ودفاعه (لغير الحواجز) وينسخ نسخة أصلية منه ليدك بـ -1 مانا",
        (154, "arm_stance_a"): "خيار الموقف الخفي (A) — تبديل المرايا: عند أول هجوم قتالي على الخانة المقابلة يُبدّل موقع هذا الوحش بالحليف المُهاجَم ويُبدّل هجوم المهاجم بهجومه ويكسب التخفي",
        (154, "arm_stance_b"): "خيار الموقف الخفي (B) — إرباك التشكيل: عند أول هجوم قتالي على خانة غير مقابلة يُبدّل موقع المهاجم بأضعف عدو آخر ويُعميه حتى نهاية دوره القادم وينسخه ليدك",
        (155, "arm_stance_a"): "خيار الموقف الخفي (A) — السطو على الفائض: نهاية دور الخصم بيد أكبر من يدك يسرق بطاقة حقيقية (-1 مانا، أولوية أولى) وينسخ بطاقة أخرى مختلفة ليدك",
        (155, "arm_stance_b"): "خيار الموقف الخفي (B) — تبديل السلاح: نهاية دور الخصم بيد مساوية أو أقل من يدك يُبدّل هجومه بهجوم أقوى عدو غير حاجز (أو +6 هجوم دائم) ويكسب التخفي",
        (156, "arm_stance_a"): "خيار الموقف الخفي (A) — استنساخ العملاق: عند أول هجوم بوحش تاير 4–7 يستدعي نسخة أصلية كاملة بساحتك (أو ليدك بـ -2 مانا؛ دون نسخ التوكنات) ويكسب التخفي",
        (156, "arm_stance_b"): "خيار الموقف الخفي (B) — اختطاف الخفيف: نهاية دور الخصم دون هجوم بوحش تاير 4–7 يسرق بطاقة حقيقية (-1 مانا) وينسخ بطاقة أخرى (-1 مانا) ويُخفي أقوى حليفين غير حاجزين",
        (157, "arm_stance_a"): "خيار الموقف الخفي (A) — خيانة المتفرّج: نهاية دور الخصم بوجود عدو غير حاجز لم يهاجم يستولي عليه بساحتك (أو يعيده للمجموعة ويسرق بطاقة إن امتلأت) وينسخ أعلى بطاقة بيده بـ 1 مانا",
        (157, "arm_stance_b"): "خيار الموقف الخفي (B) — مرآة الجيش المهاجم: نهاية دور الخصم بعد هجوم كل الأعداء غير الحواجز يمنح كل حلفائك غير الحواجز التخفي و+30% مراوغة ويستدعي نسختين مختلفتين لأقوى عدوين",
        (158, "arm_stance_a"): "خيار الموقف الخفي (A) — سراب الانعكاس القتالي: عند أول هجوم قتالي على الدرع ينسخ المهاجم ليدك (-1 مانا) ويُبدّل موقع الدرع بأقوى حليف غير حاجز ويُخفي ذلك الحليف",
        (158, "arm_stance_b"): "خيار الموقف الخفي (B) — سراب الامتناع: نهاية دور الخصم دون هجوم قتالي على الدرع يسرق بطاقة حقيقية من يد الخصم ويمنح جاري الدرع غير الحاجزين التخفي",
        (159, "arm_stance_a"): "خيار الموقف الخفي (A) — قناع الأشباح: عند أول موت لأي وحش على أي من الساحتين ينسخ الوحش الحقيقي الميت ليدك (-2 مانا) ويمنح أقوى حليفين غير حاجزين التخفي",
        (159, "arm_stance_b"): "خيار الموقف الخفي (B) — تبديل الموازين: نهاية دور الخصم بلا أي وفيات يُبدّل هجوم أضعف حليف غير حاجز بأقوى عدو غير حاجز ويسرق بطاقة حقيقية من يد الخصم",
        (160, "arm_stance_a"): "خيار الموقف الخفي (A) — سرقة الترسانة الكبرى: عند لعب سحر أو تفعيل مهارة بتكلفة 3+ مانا يسرق بطاقة حقيقية من يد الخصم وينسخ ذلك السحر أو الوحش مرتين ليدك بتكلفة 1 مانا",
        (160, "arm_stance_b"): "خيار الموقف الخفي (B) — المتاهة العظمى: نهاية دور الخصم دون سحر أو مهارة 3+ مانا يستولي على أقوى عدو غير حاجز بساحتك (أو يسرق بطاقتين بـ -2 مانا) ويمنح كل حلفائك غير الحواجز التخفي",
        (161, "arm_stance_a"): "خيار الموقف الخفي (A) — نجدة المعزول: عند أول هجوم على حليف معزول بلا جيران يستدعي من مجموعتك وحش تاير 1–2 بأقرب خانة مجاورة فارغة (أو سحب 1) ويمنح الحليف +3 دفاع دائم",
        (161, "arm_stance_b"): "خيار الموقف الخفي (B) — تكاتف الصف: عند أول هجوم على حليف له جار حي يمنح الحليف وجيرانه +2/+2 دائم (دفاع فقط للدروع) ويُلحق 4 ضرر بالمهاجم",
        (162, "arm_stance_a"): "خيار الموقف الخفي (A) — تكاثر بعد العاصفة: عند أول ضرر جماعي على ساحتك يستدعي من مجموعتك وحش تاير 1–2 (أو سحب 1) ويمنح كل حلفائك الناجين +3 دفاع دائم",
        (162, "arm_stance_b"): "خيار الموقف الخفي (B) — تمدد السرب الهادئ: نهاية دور الخصم دون أي ضرر جماعي يستدعي من مجموعتك وحش تاير 1 (أو +2/+1 لكل حلفائك) ويسحب 1 بطاقة",
        (163, "arm_stance_a"): "خيار الموقف الخفي (A) — ثأر الضعيف: عند موت أضعف حليف لديك (المُثبَّت بداية دور الخصم) يستدعي من مجموعتك وحش تاير 1–3 ويمنح كل حلفائك +2/+2 دائم",
        (163, "arm_stance_b"): "خيار الموقف الخفي (B) — تضحية السرب: نهاية دور الخصم ببقاء أضعف حليف حياً يُضحّي بأضعف حليف آخر ليستدعي من مجموعتك أعلى وحش تاير 2–4 بسرعة فورية",
        (164, "arm_stance_a"): "خيار الموقف الخفي (A) — انفجار السرب الممتلئ: نهاية دور الخصم بوجود 4+ حلفاء أحياء يمنح غير الحواجز +3 هجوم دائم ويُلحق بقائد الخصم 4 ضرر عن كل حليف (سقف 24)",
        (164, "arm_stance_b"): "خيار الموقف الخفي (B) — إعادة ملء الخلية: نهاية دور الخصم بـ 3 حلفاء أحياء أو أقل يستدعي من مجموعتك حتى وحشين تاير 1–3 (ويسحب بطاقة عن كل وحش لم يُستدعَ)",
        (165, "arm_stance_a"): "خيار الموقف الخفي (A) — نداء العشيرة الموحّدة: نهاية دور الخصم بوجود وحشين من نفس العشيرة يمنح كل حلفاء تلك العشيرة +4/+4 دائم ويستدعي وحش تاير 1–4 من مجموعتك",
        (165, "arm_stance_b"): "خيار الموقف الخفي (B) — إمداد الهجين: نهاية دور الخصم دون وحشين من نفس العشيرة يستدعي أعلى وحش تاير 1–4 أولاً ثم يسحب وحشين متبقيين من مجموعتك بـ -1 مانا",
        (166, "arm_stance_a"): "خيار الموقف الخفي (A) — غضب السرب المحاصَر: عند مهاجمة الخصم ثاني حليف مختلف يستدعي من مجموعتك وحش تاير 2–5 ويمنح كل حلفائك +3/+3 دائم و10 ضرر للمهاجم الثاني",
        (166, "arm_stance_b"): "خيار الموقف الخفي (B) — تضحية الملكة: نهاية دور الخصم بمهاجمة 0–1 حليف يُضحّي بأضعف حليف آخر ويمنح الباقين +5/+3 دائم والضربة المزدوجة لأقوى غير حاجز (بما فيهم هذا الوحش)",
        (167, "arm_stance_a"): "خيار الموقف الخفي (A) — ثورة الخلية الكبرى: عند موت ثاني حليف في دور الخصم يستدعي من مجموعتك أقوى وحشين تاير 1–6 مع 18 ضرر جماعي لكل الأعداء و18 للقائد",
        (167, "arm_stance_b"): "خيار الموقف الخفي (B) — إمبراطورية الازدحام: نهاية دور الخصم بموت 0–1 حليف يستدعي حتى وحشين تاير 1–5 ثم يمنح كل حلفائك +4/+4 دائم و5 ضرر للقائد عن كل حليف (سقف 30)",
        (168, "arm_stance_a"): "خيار الموقف الخفي (A) — تحصين الخلية الممتلئة: نهاية دور الخصم بامتلاء كل الخانات المجاورة للدرع يمنح جيرانه +4/+4 دائم و8 ضرر لأقوى عدو",
        (168, "arm_stance_b"): "خيار الموقف الخفي (B) — تفريخ الجوار: نهاية دور الخصم بوجود خانة مجاورة فارغة للدرع يستدعي من مجموعتك وحش تاير 1–3 في أول خانة مجاورة فارغة مع +3 دفاع دائم",
        (169, "arm_stance_a"): "خيار الموقف الخفي (A) — سباق الاستدعاء: عند أول استدعاء للخصم يستدعي من مجموعتك أقوى وحش تاير 1–4 (لا يتجاوز تاير المستدعى) ويمنح كل حلفائك +2/+2 دائم",
        (169, "arm_stance_b"): "خيار الموقف الخفي (B) — إغراق الساحة الفارغة: نهاية دور الخصم دون أي استدعاء للخصم يستدعي من مجموعتك حتى وحشين تاير 1–3 (وسحب بـ -1 مانا عن كل وحش لم يُستدعَ)",
        (170, "arm_stance_a"): "خيار الموقف الخفي (A) — انفجار السرب المضاد: عند لعب الخصم بطاقته الحقيقية الثالثة في نفس الدور يستدعي أقوى وحش تاير 1–6 من مجموعتك ويمنح كل حلفائك +4/+4 دائم و16 ضرر لأقوى عدو",
        (170, "arm_stance_b"): "خيار الموقف الخفي (B) — تعبئة الخلية الجليدية: نهاية دور الخصم بلعب 0–2 بطاقات يستدعي حتى وحشين تاير 1–4 ويُجمّد أقوى عدوين غير حاجزين ويسحب بطاقتين بـ -1 مانا",
        (171, "arm_stance_a"): "خيار الموقف الخفي (A) — إرث القبر: عند موت هذا الوحش في دور الخصم يسترجع أحدث وحش تاير 1–2 من مقبرتك بـ -1 مانا أولاً ثم يدفن أعلى وحش من مجموعتك",
        (171, "arm_stance_b"): "خيار الموقف الخفي (B) — نداء العظام: نهاية دور الخصم وهذا الوحش حي يبعث أحدث وحش تاير 1 من مقبرتك (أو يدفن أعلى وحش ويكسب +2 هجوم دائم)",
        (172, "arm_stance_a"): "خيار الموقف الخفي (A) — سرقة القبر المبكرة: نهاية دور الخصم بعد دخول بطاقة حقيقية لمقبرته يبعث أعلى وحش تاير 1–2 منها (أو يسترجع أحدث سحر من مقبرتك أو 8 ضرر للقائد)",
        (172, "arm_stance_b"): "خيار الموقف الخفي (B) — عهد الدم الخاطف: نهاية دور الخصم دون دخول بطاقة لمقبرته يدفع قائدك 8 حياة كاملة ليكسب +4 هجوم دائم وامتصاص حياة ويدفن أعلى وحش من مجموعتك",
        (173, "arm_stance_a"): "خيار الموقف الخفي (A) — مقايضة الروح: عند موت أول حليف آخر يبعث أعلى وحش تاير 1–3 من مقبرتك ويُلحق 8 ضرر بالقاتل أو أقوى عدو",
        (173, "arm_stance_b"): "خيار الموقف الخفي (B) — أضحية الصقيع: نهاية دور الخصم بلا موت حليف آخر يُضحّي بأضعف حليف آخر (أو يدفع 10 حياة كاملة) ليُجمّد أقوى عدو ويسترجع أعلى وحش من مقبرتك بـ -2 مانا",
        (174, "arm_stance_a"): "خيار الموقف الخفي (A) — انفجار الدم: عند بلوغ الضرر الفعلي على قائدك 12+ يبعث أعلى وحش تاير 1–4 بسرعة فورية ويُعالج قائدك +15 و12 ضرر لقائد الخصم",
        (174, "arm_stance_b"): "خيار الموقف الخفي (B) — مذبح العاصفة: نهاية دور الخصم بضرر 0–11 على قائدك يدفع قائدك 12 حياة كاملة ليكسب +6 هجوم دائم و14 ضرر لأقوى عدو ويبعثه لديك إن قتله",
        (175, "arm_stance_a"): "خيار الموقف الخفي (A) — استحضار الرماد: عند لعب الخصم أول سحر يسترجع أحدث سحر من مقبرتك بـ -2 مانا و8 ضرر جماعي ويدفن أعلى وحش من مجموعتك",
        (175, "arm_stance_b"): "خيار الموقف الخفي (B) — طقوس الفينيق: نهاية دور الخصم دون سحر وبوجود هدف تاير 1–5 بالمقبرة وخانة يُضحّي بأضعف حليف آخر (أو 15 حياة) ليبعث أعلى وحش مسبق بالمقبرة بـ +3/+3 دائم",
        (176, "arm_stance_a"): "خيار الموقف الخفي (A) — حصاد الجرحى: نهاية دور الخصم بوجود عدو متضرر يُعدم أضعف عدو متضرر (موتاً طبيعياً) وإن مات يُعالج قائدك +20 ويبعثه من مقبرة الخصم لديك",
        (176, "arm_stance_b"): "خيار الموقف الخفي (B) — صاعقة الدم: نهاية دور الخصم دون عدو متضرر يدفع قائدك 15 حياة كاملة ليبعث أعلى وحش تاير 1–6 من مقبرتك و16 ضرر لأقوى عدو",
        (177, "arm_stance_a"): "خيار الموقف الخفي (A) — عقد المصير الأسود: عند أول هجوم قتالي على هذا الوحش يُعدم المهاجم (موتاً طبيعياً) ويُعالج قائدك +30 ويبعث أعلى وحش تاير 1–6 من مقبرتك",
        (177, "arm_stance_b"): "خيار الموقف الخفي (B) — طوفان العالم السفلي: نهاية دور الخصم دون هجوم على هذا الوحش يدفع قائدك 20 حياة كاملة ليبعث أقوى وحشين من مقبرتك (تاير 1–7) و18 ضرر لقائد الخصم",
        (178, "arm_stance_a"): "خيار الموقف الخفي (A) — ضريح النور: عند موت هذا الدرع يبعث أعلى وحش تاير 1–4 من مقبرتك (مفضلاً نفس خانته) ويُعالج قائدك +15 حياة",
        (178, "arm_stance_b"): "خيار الموقف الخفي (B) — نذير القبر: نهاية دور الخصم والدرع حي يسترجع أحدث وحش مسبق من مقبرتك بـ -1 مانا أولاً ثم يدفن أعلى وحش من مجموعتك",
        (179, "arm_stance_a"): "خيار الموقف الخفي (A) — حصاد القربان: عند تضحية الخصم بالأثير يبعث أعلى وحش تاير 1–5 من مقبرة الخصم (أو 16 ضرر لقائده و+16 حياة لقائدك)",
        (179, "arm_stance_b"): "خيار الموقف الخفي (B) — ثمن الصمت: نهاية دور الخصم دون تضحية أثير يدفع قائدك 14 حياة كاملة ليبعث أعلى وحش تاير 1–5 من مقبرتك ثم يمنح كل حلفائك +3 دفاع دائم",
        (180, "arm_stance_a"): "خيار الموقف الخفي (A) — انتقام المظلوم: نهاية دور الخصم وصحة قائده أعلى منك يُلحق به 25 ضرر ويُعالج قائدك +25 ويبعث أقوى وحشين (تاير 1–7) من مقبرتك",
        (180, "arm_stance_b"): "خيار الموقف الخفي (B) — حصاد الهيمنة: نهاية دور الخصم وصحة قائده مساوية أو أقل منك يُعدم أقوى عدو (موتاً طبيعياً) ثم يبعث أعلى وحش (تاير 1–7) من مقبرة الخصم لديك",
        # V5.0 Tactician (181..190) — 10 globally unique Active-Skill & Tactical Command mind games
        (181, "arm_stance_a"): "خيار الموقف الخفي (A) — درع التكتيك: عند مهاجمة الخصم لحليف يمتلك مهارة نشطة يكسب الحليف +4 دفاع دائم وحصانة حالات حتى نهاية دورك القادم، ويُلحق 4 ضرر بالمهاجم",
        (181, "arm_stance_b"): "خيار الموقف الخفي (B) — القيادة المفتوحة: إذا لم يهاجم الخصم أي حليف بمهارة نشطة يكسب أقوى حليف بمهارة نشطة (أو هذا الوحش) +3 هجوم دائم وتنخفض تكلفة أول مهارة بدورك القادم -1 مانا",
        (182, "arm_stance_a"): "خيار الموقف الخفي (A) — كسر المهارة: عند تفعيل الخصم لأول مهارة نشطة يُقفل مهارات ذلك الوحش لدور الخصم القادم (بعد اكتمال المهارة)، ويُلحق به 6 ضرر ويمنحك +1 مانا مؤقتة بدورك القادم",
        (182, "arm_stance_b"): "خيار الموقف الخفي (B) — استدعاء القائد التكتيكي: إذا لم يُفعّل الخصم أي مهارة نشطة تسحب أعلى وحش بمهارة نشطة من مجموعتك (أو سحب عادي) ويكسب هذا الوحش +3/+3 دائم",
        (183, "arm_stance_a"): "خيار الموقف الخفي (A) — كمين المهارات: عند مهاجمة الخصم بوحش يمتلك مهارة نشطة يُصمت المهاجم لدوره القادم (بعد الضربة) ويُلحق به 8 ضرر ويمنح أقوى حليف بمهارة نشطة (أو هذا الوحش) +3/+3 دائم",
        (183, "arm_stance_b"): "خيار الموقف الخفي (B) — حشد التكتيكيين: إذا لم يهاجم الخصم بأي وحش بمهارة نشطة يكسب كل حلفائك أصحاب المهارات النشطة +2/+2 دائم (أو هذا الوحش +4/+2) و6 ضرر لأقوى عدو (أو القائد)",
        (184, "arm_stance_a"): "خيار الموقف الخفي (A) — إغلاق الأطراف: نهاية دور الخصم إذا وُجد عدو بالخانتين الطرفيتين (1 أو 6) يتلقى كل منهما 10 ضرر ويتجمد لدوره القادم ويكسب حلفاؤك بالمنتصف (3 و4) +3/+3 دائم",
        (184, "arm_stance_b"): "خيار الموقف الخفي (B) — حصار القلب: نهاية دور الخصم مع خلو الخانتين الطرفيتين يُقفل الخانة الطرفية الأولى لدور الخصم القادم ويُلحق 8 ضرر بكل عدو في الخانات الداخلية (2–5)",
        (185, "arm_stance_a"): "خيار الموقف الخفي (A) — رد الاستنزاف: عند إنفاق الخصم 4+ مانا في دوره تزداد قوة مهاراتك النشطة بدورك القادم +4 وتقل تكلفتها -1 (بحد أدنى 1 لمن تكلفته 2+) و10 ضرر لأقوى عدو",
        (185, "arm_stance_b"): "خيار الموقف الخفي (B) — التفعيل المزدوج: نهاية دور الخصم وقد أنفق 3 مانا أو أقل يكسب أقوى حليف بمهارة نشطة تفعيل مهارته مرتين بدورك القادم (سقف 2) ويكسب كل حلفائك أصحاب المهارات +4/+2 دائم",
        (186, "arm_stance_a"): "خيار الموقف الخفي (A) — كسر التقييد: عند إصابة أي حليف بأول حالة تعطيل من الخصم يُطهّر كل حلفائك ويكسبون +3/+3 دائم (دفاع فقط للدروع) ويُلحق 12 ضرر بأقوى عدو",
        (186, "arm_stance_b"): "خيار الموقف الخفي (B) — التركيز المطلق: إذا لم يُعطّل الخصم أي حليف طوال دوره يكسب كل حلفائك أصحاب المهارات النشطة +4/+4 دائم (أو هذا الوحش +4/+4) وتكسب +2 مانا مؤقتة بدورك القادم",
        (187, "arm_stance_a"): "خيار الموقف الخفي (A) — القمع الاستراتيجي: عند بلوغ هجمات الخصم ومهاراته النشطة 2+ في نفس الدور يُصمت أقوى عدوين غير حاجزين لدوره القادم ويُلحق 14 ضرر جماعي و+2 مانا مؤقتة بدورك القادم",
        (187, "arm_stance_b"): "خيار الموقف الخفي (B) — الأمر الأعلى: نهاية دور الخصم بإجراء قتالي أو مهاري واحد أو أقل يكسب كل حلفائك أصحاب المهارات +6/+6 دائم وتفعيل مهارة مزدوج بدورك القادم و18 ضرر لقائد الخصم",
        (188, "arm_stance_a"): "خيار الموقف الخفي (A) — ختم الوافد: عند استدعاء الخصم لوحش بمهارة نشطة يُقفل مهاراته لدور الخصم القادم ويُلحق به 8 ضرر وتسحب بطاقة",
        (188, "arm_stance_b"): "خيار الموقف الخفي (B) — تجنيد المهارات: إذا لم يستدعِ الخصم وحشاً بمهارة نشطة تسحب أعلى وحش بمهارة نشطة (تاير 1–4) من مجموعتك بخصم -1 مانا (أو سحب عادي)",
        (189, "arm_stance_a"): "خيار الموقف الخفي (A) — وابل التشكيل: نهاية دور الخصم وبوجود 2+ حلفاء أحياء بمهارة نشطة يُلحق 4 ضرر جماعي لكل منهم (سقف 20) ويكسب حلفاؤك أصحاب المهارات +3/+3 دائم",
        (189, "arm_stance_b"): "خيار الموقف الخفي (B) — تعزيز الفرقة: نهاية دور الخصم وبوجود حليف واحد أو أقل بمهارة نشطة يستدعي أعلى وحش بمهارة نشطة (تاير 1–4) من مجموعتك مباشرةً (أو سحبه بخصم -2 مانا أو سحب عادي)",
        (190, "arm_stance_a"): "خيار الموقف الخفي (A) — إغلاق التكتيك الأعلى: عند جمع الخصم بين سحر ومهارة نشطة في نفس الدور يُصمت كل الأعداء لدوره القادم وتُصبح تكلفة مهاراتك النشطة 1 مانا كحد أقصى بدورك القادم و18 ضرر لقائده",
        (190, "arm_stance_b"): "خيار الموقف الخفي (B) — النفير العام: نهاية دور الخصم دون جمع سحر ومهارة نشطة يستدعي حتى أقوى وحشين بمهارة نشطة (تاير 1–4) من مجموعتك (أو سحبهما بخصم -2 مانا) ويكسب كل حلفائك +4/+4 دائم",
        # V5.0 Arcane (191..200) — 10 globally unique Spell-Manipulation & Counterspell mind games
        (191, "arm_stance_a"): "خيار الموقف الخفي (A) — ارتداد الشعلة: عند إلقاء الخصم أول تعويذة ضرر في دوره (بعد اكتمالها) يتلقى قائد الخصم 5 ضرر مباشر وتكسب +2 قوة سحر مؤقتة بدورك القادم",
        (191, "arm_stance_b"): "خيار الموقف الخفي (B) — حصاد اللفائف: نهاية دور الخصم دون إلقاء أي تعويذة ضرر تسحب أرخص تعويذة من مجموعتك (أو سحب عادي) ويكسب هذا الوحش +2/+2 دائم",
        (192, "arm_stance_a"): "خيار الموقف الخفي (A) — إبطال الاستهداف: عند استهداف الخصم لأي حليف بتعويذة مفردة يُبطل التعويذة بالكامل (تُستهلك لمقبرته) ويكسب الحليف المستهدف +4 دفاع دائم",
        (192, "arm_stance_b"): "خيار الموقف الخفي (B) — قناة الأثير: نهاية دور الخصم دون استهداف أي حليف بتعويذة مفردة تكسب +3 قوة سحر مؤقتة بدورك القادم وتسحب أعلى تعويذة (تاير 1–3) من مجموعتك (أو سحب عادي)",
        (193, "arm_stance_a"): "خيار الموقف الخفي (A) — كسر الافتتاح السحري: عند إلقاء الخصم تعويذة قبل تنفيذ أي هجوم قتالي يُفرض عليه ضريبة سحر +1 مانا حتى نهاية دوره القادم ويتلقى أقوى عدو (أو القائد) 8 ضرر",
        (193, "arm_stance_b"): "خيار الموقف الخفي (B) — صدى التأخير: نهاية دور الخصم دون إلقاء تعويذة قبل الهجوم يسترجع أحدث تعويذة من مقبرتك بخصم -1 مانا (أو يسحب أعلى تعويذة بخصم -1 مانا) ويكسب هذا الوحش +3/+4 دائم",
        (194, "arm_stance_a"): "خيار الموقف الخفي (A) — كسر العاصفة: عند إلقاء الخصم التعويذة الثانية في نفس الدور يُبطلها بالكامل ويُلحق 10 ضرر جماعي بكل الأعداء ويُضيف نسخة منها ليدك بخصم -1 مانا (حد أدنى 0)",
        (194, "arm_stance_b"): "خيار الموقف الخفي (B) — احتكار المطر: نهاية دور الخصم وقد ألقى تعويذة واحدة أو أقل تكسب صدى التعويذة القادمة (تُنفّذ مرتين بلا تكديس) و+3 قوة سحر مؤقتة بدورك القادم",
        (195, "arm_stance_a"): "خيار الموقف الخفي (A) — قلب السحر الداعم: عند إلقاء الخصم أول تعويذة غير هجومية يُجمّد أقوى عدو غير حاجز لدوره القادم ويُلحق به 12 ضرر (أو القائد) ويكسب هذا الوحش وأقوى حليف آخر +4/+4 دائم",
        (195, "arm_stance_b"): "خيار الموقف الخفي (B) — درع الصقيع السحري: نهاية دور الخصم دون إلقاء أي تعويذة غير هجومية يكسب هذا الوحش وأقوى حليفين آخرين حصانة ضد السحر لدور الخصم القادم ويكسب هذا الوحش +4/+6 دائم",
        (196, "arm_stance_a"): "خيار الموقف الخفي (A) — عكس الطوفان: عند إلقاء الخصم تعويذة جماعية أو ضرر مباشر على قائدك يُبطلها بالكامل ويُعالج قائدك +15 ويُلحق 12 ضرر جماعي بالأعداء ويمنح هذا الوحش درع عكس السحر",
        (196, "arm_stance_b"): "خيار الموقف الخفي (B) — فيض المخطوطات: نهاية دور الخصم دون إلقاء تعويذة جماعية أو ضرر مباشر على قائدك تسحب أعلى تعويذتين بخصم -1 مانا (أو سحب عادي للناقص) وتكسب +4 قوة سحر مؤقتة بدورك القادم",
        (197, "arm_stance_a"): "خيار الموقف الخفي (A) — مصادرة المخطوطة: عند إلقاء الخصم أول تعويذة في دوره يُبطلها بالكامل ويُضيف نسخة مجانية منها ليدك بتكلفة 0 ويفرض ضريبة سحر +2 مانا لدوره القادم وحصانة سحر لأقوى 3 حلفاء",
        (197, "arm_stance_b"): "خيار الموقف الخفي (B) — سيادة الصدى الأعلى: نهاية دور الخصم دون إلقاء أي تعويذة تكسب صدى التعويذة القادمة (بلا تكديس) و+5 قوة سحر مؤقتة وتسترجع أعلى تعويذة من مقبرتك (أو تسحبها من مجموعتك)",
        (198, "arm_stance_a"): "خيار الموقف الخفي (A) — امتصاص الرون: عند تلقي هذا الدرع أو أحد جيرانه ضرراً مباشراً من تعويذة يستعيد الدرع +12 دفاع ويُعالج قائدك +10 وتسحب أعلى تعويذة من مجموعتك (أو سحب عادي)",
        (198, "arm_stance_b"): "خيار الموقف الخفي (B) — شحن البوابة: نهاية دور الخصم دون تعرض هذا الدرع أو جيرانه لضرر سحري مباشر يمنح أقوى حليف غير حاجز درع عكس السحر ويمنحك +2 قوة سحر مؤقتة بدورك القادم",
        (199, "arm_stance_a"): "خيار الموقف الخفي (A) — تفريغ الخزانة: نهاية دور الخصم وبيدك تعويذتان أو أكثر يُلحق 4 ضرر جماعي بكل الأعداء عن كل تعويذة بيدك (سقف 20) ويمنحك صدى التعويذة القادمة بدورك القادم",
        (199, "arm_stance_b"): "خيار الموقف الخفي (B) — استحضار المخطوطات: نهاية دور الخصم وبيدك تعويذة واحدة أو أقل تسحب حتى تعويذتين من مجموعتك (أو سحب عادي للناقص مع توفر مساحة) ويستعيد هذا الدرع +16 دفاع",
        (200, "arm_stance_a"): "خيار الموقف الخفي (A) — الختم الأعلى: عند إلقاء الخصم تعويذة بتكلفة 4+ مانا أو التعويذة الثانية يُبطلها ويُعيدها ليده بزيادة +2 مانا (أو نسخة لك بخصم -2 إذا امتلأت يده) و15 ضرر لقائده وتطهير كل حلفائك",
        (200, "arm_stance_b"): "خيار الموقف الخفي (B) — محراب الصدى: نهاية دور الخصم دون تعويذة 4+ ودون تعويذتين يمنح كل حلفائك حصانة سحر و+4 قوة سحر مؤقتة وصدى التعويذة القادمة (بلا تكديس) واسترجاع أعلى تعويذة بخصم -2 مانا",
    }
    if kind in ("arm_stance_a", "arm_stance_b"):
        sid_ar = int(op.get("stance_id", 0) or 0)
        if (sid_ar, kind) in _STANCE_HUMAN_AR:
            return _STANCE_HUMAN_AR[(sid_ar, kind)]
        lbl_ab = "A" if kind == "arm_stance_a" else "B"
        return f"خيار الموقف الخفي ({lbl_ab}): يجهّز فخاً تكتيكياً" + (f" (قيمة {v1} / {v2})" if v2 > 0 else f" (قيمة {v1})")

    # --- Passives ---
    if kind == "haste":
        return "سرعة فورية: يهاجم في نفس دور استدعائه" + (f" مع +{v1} هجوم" if v1 > 0 else "")
    if kind == "evasion":
        return f"مراوغة: فرصة {pct or v1}% لتفادي الهجمات"
    if kind == "reflect":
        return f"عكس ضرر: يردّ {v1 or pct} ضرر لكل من يهاجمه"
    if kind == "taunt":
        return "استفزاز: يجبر الأعداء على مهاجمته أولاً" + (f" (تقليل ضرر {v1})" if v1 > 0 else "")
    if kind == "cleave":
        return f"هجوم كاسح: يمتد {pct or v1}% من ضرر هجومه للوحوش المجاورة"
    if kind == "life_leech":
        return f"امتصاص حياة: يعالج قائدك بمقدار {pct or v1 or 100}% من الضرر"
    if kind == "stealth":
        return "تخفي: لا يمكن استهدافه حتى يهاجم"
    if kind == "spell_immune":
        return "حصانة سحرية: لا يتأثر ببطاقات السحر"
    if kind == "on_hit_burn":
        return f"عند الهجوم: يحرق العدو بـ {v1 or 6} ضرر لمدة {dur or 2} دور"
    if kind == "on_hit_poison":
        return f"عند الهجوم: يسمّم العدو بـ {v1 or 3} ضرر كل دور"
    if kind == "on_hit_bleed":
        return f"عند الهجوم: يصيب العدو بنزيف {v1 or 5} ضرر لمدة {dur or 3} أدوار"
    if kind == "on_hit_contagion":
        return f"عند الهجوم: ينشر عدوى بـ {v1 or 2} ضرر لمدة {dur or 4} أدوار"
    if kind == "turn_heal_aura":
        return f"بداية كل دور: يعالج {v1} دفاع/حياة لحلفائك"
    if kind == "cleanse_heal_aura":
        return f"هالة تطهير وشفاء: يزيل اللعنات ويعالج {v1} دفاع"
    if kind == "rooted_immune_regen":
        return f"ثبات وتجديد: مناعة ضد النقل والتثبيت مع تجديد +{v1} دفاع كل دور"
    if kind == "env_summon":
        return "عند الاستدعاء: يفعّل أو يرقّي بيئة عنصره بمستوى إضافي"
    if kind == "on_summon_bounce_opp":
        return "عند النزول: إذا وُجد وحش عدو في الخانة المقابلة يرجعه فوراً إلى يد الخصم"
    if kind == "death_return_to_hand":
        return "عند الموت: يعود فوراً إلى يد صاحبه بدلاً من المقبرة ليمكن استدعاؤه من جديد"
    if kind == "barrier_retaliate_dot":
        return f"ردّ الحاجز: يصيب أي مهاجم بضرر مستمر ({v1} ضرر){fx_tail}"
    if kind == "barrier_mana_tax_on_hit":
        return f"ضريبة اصطدام الحاجز: عند تعرض هذا الدرع لضرر من الخصم (مرة/دور) يُجمّد {v1 or 1} مانا من دوره القادم"
    if kind == "barrier_lb_discard_lock":
        return f"موت الحصار: عند موت هذا الدرع يُلقي الخصم {v2 or 1} بطاقة عشوائية من يده ويُجمّد {v1 or 2} مانا من دوره القادم"
    if kind == "barrier_lb_burn_leader":
        return f"انفجار الجمرة عند الموت: يُلحق {v1 or 14} ضرر مباشر بقائد الخصم ويُشعل أقوى عدو بحرق (6 ضرر/دور) لمدة {dur or 2} جولات"
    if kind == "barrier_aegis_turn_def":
        return f"درع الحراسة المتجدد: بداية دورك يمنح أضعف حليف آخر (حسب الدفاع الحالي) +{v1 or 5} دفاع دائم"
    if kind == "barrier_retaliate_copy_deck":
        return "مرآة الحاجز: مرة في الدور عند تلقي ضرر مباشر من الخصم ينسخ بطاقة عشوائية من مجموعة الخصم إلى يدك بتكلفتها الأصلية"
    if kind == "barrier_lb_summon_deck_t12":
        return "تفريخ عند الموت: عند موت هذا الدرع يستدعي مباشرةً من مجموعتك أقوى وحش متاح من تاير 1–2 إلى أول خانة فارغة"
    if kind == "barrier_lb_recover_spell":
        return "استرجاع سحر عند الموت: عند موت هذا الدرع يسترجع أحدث بطاقة سحر من مقبرتك إلى يدك بتكلفتها الأصلية"
    if kind == "barrier_alpha_turn_leader_heal":
        return f"شفاء الحاجز: بداية دورك يُعالج قائدك +{v1 or 8} حياة (ضمن سقف 400 ومع احترام منع الشفاء)"
    if kind == "barrier_alpha_adj_cleanse_heal":
        return f"تطهير الجوار: بداية دورك يُطهّر اللعنات عن جاري هذا الدرع الملاصقين ويستعيد لكل منهما +{v1 or 8} دفاع حالي"
    if kind == "barrier_alpha_hit_sustain":
        return f"صمود الشفاء: عند أول ضرر مباشر من الخصم (مرة/دور) يُعالج قائدك +{v1 or 12} حياة ويمنح أضعف حليف آخر +{v2 or 6} دفاع دائم"
    if kind == "barrier_sparta_hit_drain_mana":
        return f"استنزاف المانا: عند أول ضرر مباشر من الخصم (مرة/دور) يفقد الخصم -{v1 or 1} مانا متاحة فوراً (حد أدنى 0)"
    if kind == "barrier_pyro_turn_burn_pulse":
        return f"نبضة الجمر: بداية دورك إذا وُجد وحش خصم محترق يتلقى قائد الخصم {v1 or 4} ضرر ناري مباشر"
    if kind == "barrier_pyro_lb_inferno":
        return f"انفجار الجحيم عند الموت: يُلحق {v1 or 18} ضرر جماعي بكل وحوش الخصم (+{v2 or 4} إضافية لكل عدو محترق)"
    if kind == "barrier_viper_hit_poison":
        return "أشواك السم: عند أول هجوم قتالي على الدرع في دور الخصم يُصيب المهاجم بالسم الدائم (3 ضرر/دور)"
    if kind == "barrier_viper_turn_poison_weakest":
        return "نشر السم: بداية دورك يُسمّم أضعف عدو غير حاجز وغير مصاب بالسم مسبقاً بالسم الدائم (3 ضرر/دور)"
    if kind == "barrier_viper_lb_plague_wave":
        return f"موجة الطاعون عند الموت: يُصيب أقوى عدوين غير حاجزين بالعدوى (4 جولات) ويُنقص دفاعهما الأقصى -{v1 or 6} دائم"
    if kind == "barrier_bastion_hit_fortify":
        return f"تصلّب الحاجز: عند أول هجوم قتالي على الدرع في دور الخصم يكسب هذا الدرع +{v1 or 4} دفاع دائم"
    if kind == "barrier_bastion_guard_adj_first_hit":
        return f"حماية الجوار: يُقلّل ضرر أول هجوم قتالي يتعرض له أحد جاري هذا الدرع في دور الخصم بمقدار -{v1 or 4} (حد أدنى 0)"
    if kind == "barrier_mirage_turn_stealth_weakest":
        return "ستار الوهم: بداية دورك يمنح أضعف حليف غير حاجز (وغير متخفٍ بالفعل) التخفي"
    if kind == "barrier_hive_adj_death_buff":
        return f"فزعة القطيع: عند موت حليف ملاصق للدرع في دور الخصم يكسب الجيران الملاصقون الأحياء +{v1 or 2}/+{v1 or 2} دائم (دفاع فقط للدروع)"
    if kind == "barrier_hive_turn_swarm_def":
        return f"تكاثف السرب: بداية دورك بوجود 3+ حلفاء أحياء يمنح كل حليف +{v1 or 2} دفاع دائم (سقف +{int(op.get('cap', 10))} لكل حليف)"
    if kind == "barrier_reaper_turn_entomb":
        return f"تجهيز المقبرة: بداية كل دور زوجي لك يدفن أعلى وحش من مجموعتك لمقبرتك ويُعالج قائدك +{v1 or 8} حياة"
    if kind == "barrier_reaper_lb_revive_t15":
        return "بعث الحارس عند الموت: عند موت هذا الدرع يبعث أعلى وحش تاير 1–5 من مقبرتك لأول خانة فارغة"
    if kind == "barrier_tactician_turn_skill_disc":
        return f"تجهيز التكتيك: بداية دورك تقل تكلفة أول مهارة نشطة تُفعّلها بمقدار -{v1 or 1} مانا"
    if kind == "barrier_tactician_turn_skill_ally_def":
        return f"تحصين المهارات: بداية دورك يكسب أضعف حليف يمتلك مهارة نشطة +{v1 or 5} دفاع دائم (سقف +15 لكل حليف)"
    if kind == "barrier_tactician_lb_tutor_skill_monster":
        return "وصية القائد التكتيكي عند الموت: عند موت هذا الدرع تسحب أعلى وحش يمتلك مهارة نشطة من مجموعتك بخصم -2 مانا (أو +1 مانا مؤقتة بدورك القادم)"
    if kind == "barrier_arcane_turn_spell_power":
        return f"قناة السحر: بداية دورك تزداد قوة سحرك المؤقتة لهذا الدور بمقدار +{v1 or 2} (لا تتراكم عبر الأدوار)"
    if kind == "barrier_arcane_turn_spell_disc":
        return f"اختصار اللفائف: بداية دورك تقل تكلفة أول تعويذة تلعبها بمقدار -{v1 or 1} مانا (حد أدنى 0)"
    if kind == "barrier_arcane_lb_echo_recover_spell":
        return "وصية المخطوطة العظمى عند الموت: يسترجع أعلى تعويذة من مقبرتك بخصم -1 مانا (أو يسحب أعلى تعويذة بخصم -1 مانا) ويمنحك صدى التعويذة القادمة بدورك القادم"
    if kind == "blood_siphon":
        return f"امتصاص دم (متطور): يستعيد {pct or v1}% من ضرره كدفاع"
    if kind == "lb_heal_leader":
        return f"عند الموت: يعالج قائدك بـ {v1} نقطة حياة"
    if kind == "lb_burn_boom":
        return f"عند الموت: يحرق الأعداء بـ {v1 or 6} ضرر لمدة {dur or 2} دور"
    if kind == "pack_aura":
        return f"هالة القطيع: يمنح +{v1} هجوم و +{v2} دفاع لكل حليف مجاور"
    if kind == "spell_intercept":
        return f"اعتراض السحر: يلحق {v1} ضرر عند لعب الخصم لبطاقة سحر"

    # Generic 100% pure Arabic fallback using Arena_Lab_V2/tabs/arabic_glossary.py (ZERO English!)
    gl_map = _GL_PASSIVE if cat == "passive" else (_GL_SPELL if cat == "spell" else _GL_ACTIVE)
    gl_entry = gl_map.get(kind) or _GL_ACTIVE.get(kind) or _GL_PASSIVE.get(kind) or _GL_SPELL.get(kind)
    if gl_entry:
        title_ar = _strip_latin_parens(gl_entry[0])
        desc_ar = _strip_latin_parens(gl_entry[1]).rstrip(".")
        ar_core = f"{title_ar}: {desc_ar}"
    else:
        ar_core = _ar_for_kind(kind, fx, cat=cat)
    nums = []
    if v1 > 0: nums.append(f"قيمة {v1}")
    if v2 > 0: nums.append(f"ثانوي {v2}")
    if pct > 0: nums.append(f"نسبة {pct}%")
    if atk > 0: nums.append(f"+{atk} هجوم")
    if deff > 0: nums.append(f"+{deff} دفاع")
    if dur > 0: nums.append(f"لمدة {dur} دور")
    if cnt > 0: nums.append(f"العدد {cnt}")
    extra = f" ({'، '.join(nums)})" if nums else ""
    return f"{cost_pre}{ar_core}{extra}{fx_tail}"


def inspect_single_card_duplicates(c: dict[str, Any], lookup: dict[str, Any]) -> dict[str, Any]:
    """Returns super-clear 100% Arabic per-passive, per-active, and ATK/DEF duplicate results for one chosen card."""
    ex_c = lookup["exact_cnt"]
    ef_c = lookup["effect_cnt"]
    cid = int(c.get("id", 0))
    tp = c.get("type", "")

    passive_lines: list[str] = []
    active_lines: list[str] = []

    if tp == "monster":
        for ps in c.get("passives", []):
            kind = str(ps.get("kind") or "")
            if not kind:
                continue
            fx = str(ps.get("fx") or "")
            params = _norm_dict_items(ps, ignore_keys={"kind"})
            ex_n = ex_c.get(("passive", kind, params), 0)
            ef_n = ef_c.get(("passive", (kind, fx)), 0)
            human_txt = _explain_op_human_ar("passive", ps)
            if ex_n <= 1 and ef_n <= 1:
                st = "🟢 فريد 100% ✓"
            elif ex_n <= 1:
                st = f"🟡 قيمة فريدة ✓ | نفس التأثير بقيم أخرى ×{ef_n}"
            else:
                st = f"🔴 متطابق بالملّي ×{ex_n} | نفس التأثير ×{ef_n}"
            passive_lines.append(f"• {human_txt}  ←  {st}")

        for a in c.get("actives", []):
            kind = str(a.get("kind") or "")
            if not kind:
                continue
            fx = str(a.get("fx") or "")
            params = _norm_dict_items(a, ignore_keys={"kind"})
            ek = (kind, fx, a.get("stance_id")) if kind in ("arm_stance_a", "arm_stance_b") else (kind, fx)
            ex_n = ex_c.get(("active", kind, params), 0)
            ef_n = ef_c.get(("active", ek), 0)
            human_txt = _explain_op_human_ar("active", a)
            if ex_n <= 1 and ef_n <= 1:
                st = "🟢 فريد 100% ✓"
            elif ex_n <= 1:
                st = f"🟡 قيمة فريدة ✓ | نفس التأثير بقيم أخرى ×{ef_n}"
            else:
                st = f"🔴 متطابق بالملّي ×{ex_n} | نفس التأثير ×{ef_n}"
            active_lines.append(f"• {human_txt}  ←  {st}")

        atk_v, def_v, t_v = lookup.get("card_stats", {}).get(cid, (int(c.get("atk", 0) or 0), int(c.get("def", c.get("deff", 0)) or 0), int(c.get("tier", 0) or 0)))
        s_all = lookup.get("stats_all_cnt", {}).get((atk_v, def_v), 0)
        s_tier = lookup.get("stats_tier_cnt", {}).get((t_v, atk_v, def_v), 0)
        if s_all <= 1:
            stats_line = f"الهجوم: {atk_v}   |   الدفاع: {def_v}  ←  🟢 فريد 100% بين المعتمد ✓"
        else:
            stats_line = f"الهجوم: {atk_v}   |   الدفاع: {def_v}  ←  🔴 متطابق في المعتمد ×{s_all} وحوش (منهم ×{s_tier} في تاير T{t_v})"
    elif tp == "spell":
        so = c.get("ops") or c.get("spell_ops") or {}
        if isinstance(so, dict) and isinstance(so.get("spell_ops"), dict):
            so = so["spell_ops"]
        kind = str(so.get("kind") or "")
        fx = str(so.get("fx") or "")
        mana = int(c.get("mana", 0) or 0)
        params = _norm_dict_items(so, ignore_keys={"kind"})
        ex_n = ex_c.get(("spell", mana, kind, params), 1)
        ef_n = ef_c.get(("spell", (kind, fx)), 1)
        st = "🟢 فريد 100% ✓" if (ex_n == 1 and ef_n == 1) else (f"🟡 قيمة فريدة ✓ | نفس التأثير ×{ef_n}" if ex_n == 1 else f"🔴 متطابق بالملّي ×{ex_n} | نفس التأثير ×{ef_n}")
        active_lines.append(f"• {_explain_op_human_ar('spell', so, mana_override=mana)}  ←  {st}")
        stats_line = f"بطاقة سحر (تكلفة {mana} مانا)"
    elif tp == "covenant":
        co = c.get("ops") or c.get("covenant_ops") or {}
        if isinstance(co, dict) and isinstance(co.get("covenant_ops"), dict):
            co = co["covenant_ops"]
        mana = int(c.get("mana", 0) or 0)
        params = _norm_dict_items(co, ignore_keys={"style", "tier"}, defaults=COV_DEFAULTS)
        q_lines = []
        r_lines = []
        for k, v in params:
            fn = COV_KEY_FMT.get(k)
            if fn is not None and not isinstance(v, bool):
                txt = fn(v)
            else:
                lbl = _ar_for_kind(k)
                txt = f"{lbl} ({v})" if not isinstance(v, bool) else lbl
            ex_n = ex_c.get(("covenant", k, v), 1)
            ef_n = ef_c.get(("covenant", k), 1)
            st = "🟢 فريد 100% ✓" if (ex_n <= 1 and ef_n <= 1) else (f"🟡 قيمة فريدة ✓ | نفس النوع ×{ef_n}" if ex_n <= 1 else f"🔴 متطابق بالملّي ×{ex_n}")
            line = f"• {txt}  ←  {st}"
            if txt.startswith("قيد:") or k.startswith(("ban_", "self_", "spell_tax", "monster_tax", "max_", "single_", "discard_", "sac_", "skip_", "delay_", "turn_limit", "ally_dmg_", "orig_", "require_", "freeze_", "mute_")):
                q_lines.append(line)
            else:
                r_lines.append(line)
        passive_lines.extend(q_lines + r_lines)
        if not passive_lines:
            passive_lines.append(f"• قواعد العهد ({mana} مانا)  ←  🟢 فريد 100% ✓")
        stats_line = f"بطاقة عهد (تكلفة {mana} مانا)"
    elif tp == "leader":
        lo = c.get("ops") or c.get("leader_ops") or {}
        if isinstance(lo, dict) and isinstance(lo.get("leader_ops"), dict):
            lo = lo["leader_ops"]
        slots = _iter_leader_slots(lo)
        if slots:
            for slot_lbl, lk, lp in slots:
                ex_n = ex_c.get(("leader", lk, lp), 1)
                ef_n = ef_c.get(("leader", lk), 1)
                if ex_n <= 1 and ef_n <= 1:
                    st = "🟢 فريد 100% ✓"
                elif ex_n <= 1:
                    st = f"🟡 قيمة فريدة ✓ | نفس الوظيفة ×{ef_n}"
                else:
                    st = f"🔴 متطابق بالملّي ×{ex_n} | نفس الوظيفة ×{ef_n}"
                desc_ar = _fmt_leader_slot_ar(lk, lp)
                passive_lines.append(f"• {slot_lbl}: {desc_ar}  ←  {st}")
        else:
            params = _norm_dict_items(lo, ignore_keys={"tribe", "style", "subfaction_id", "subfaction_bonus_pct"})
            ex_n = ex_c.get(("leader", params), 1)
            ef_n = ef_c.get(("leader", tuple(k for k, _ in params)), 1)
            st = "🟢 فريد 100% ✓" if (ex_n == 1 and ef_n == 1) else f"🔴 متطابق بالملّي ×{ex_n} | نفس الأورا ×{ef_n}"
            desc_ar = "، ".join(f"{_ar_for_kind(k)}: {v}" for k, v in params)
            passive_lines.append(f"• {desc_ar or 'أورا القائد'}  ←  {st}")
        stats_line = "بطاقة قائد (1 مانا | 75% عشيرة + 25% فصيلة)"
    else:
        el_k = c.get("element_name", "")
        env_txt = ENV_AURA_AR.get(el_k, "هالة بيئة دائمة")
        passive_lines.append(f"• هالة البيئة الدائمة: {env_txt}  ←  🟢 فريد 100% ✓")
        stats_line = "بطاقة بيئة دائمة (1 مانا | مستويات 1/2/3)  ←  🟢 فريد 100% ✓"

    return {
        "passives": passive_lines or ["• لا يوجد باسف"],
        "actives": active_lines or ["• لا يوجد سكيل نشط"],
        "stats": stats_line,
    }


def check_card_uniqueness(c: dict[str, Any], lookup: dict[str, Any]) -> tuple[str, str]:
    """Returns (tag: 'uniq'|'eff_dup'|'exact_dup', arabic_badge_text) for any card."""
    ex_c = lookup["exact_cnt"]
    ef_c = lookup["effect_cnt"]
    tp = c.get("type", "")
    max_ex = 1
    max_ef = 1

    if tp == "monster":
        for a in c.get("actives", []):
            kind = str(a.get("kind") or "")
            if not kind:
                continue
            fx = str(a.get("fx") or "")
            params = _norm_dict_items(a, ignore_keys={"kind"})
            ek = (kind, fx, a.get("stance_id")) if kind in ("arm_stance_a", "arm_stance_b") else (kind, fx)
            max_ex = max(max_ex, ex_c.get(("active", kind, params), 0))
            max_ef = max(max_ef, ef_c.get(("active", ek), 0))
        for ps in c.get("passives", []):
            kind = str(ps.get("kind") or "")
            if not kind:
                continue
            fx = str(ps.get("fx") or "")
            params = _norm_dict_items(ps, ignore_keys={"kind"})
            max_ex = max(max_ex, ex_c.get(("passive", kind, params), 0))
            max_ef = max(max_ef, ef_c.get(("passive", (kind, fx)), 0))
    elif tp == "spell":
        so = c.get("ops") or c.get("spell_ops") or {}
        if isinstance(so, dict) and isinstance(so.get("spell_ops"), dict):
            so = so["spell_ops"]
        kind = str(so.get("kind") or "")
        if kind:
            fx = str(so.get("fx") or "")
            mana = int(c.get("mana", 0) or 0)
            params = _norm_dict_items(so, ignore_keys={"kind"})
            max_ex = max(max_ex, ex_c.get(("spell", mana, kind, params), 0))
            max_ef = max(max_ef, ef_c.get(("spell", (kind, fx)), 0))
    elif tp == "covenant":
        co = c.get("ops") or c.get("covenant_ops") or {}
        if isinstance(co, dict) and isinstance(co.get("covenant_ops"), dict):
            co = co["covenant_ops"]
        params = _norm_dict_items(co, ignore_keys={"style", "tier"}, defaults=COV_DEFAULTS)
        for ck, cv in params:
            max_ex = max(max_ex, ex_c.get(("covenant", ck, cv), 0))
            max_ef = max(max_ef, ef_c.get(("covenant", ck), 0))
    elif tp == "leader":
        lo = c.get("ops") or c.get("leader_ops") or {}
        if isinstance(lo, dict) and isinstance(lo.get("leader_ops"), dict):
            lo = lo["leader_ops"]
        slots = _iter_leader_slots(lo)
        if slots:
            for _, lk, lp in slots:
                max_ex = max(max_ex, ex_c.get(("leader", lk, lp), 0))
                max_ef = max(max_ef, ef_c.get(("leader", lk), 0))
        else:
            params = _norm_dict_items(lo, ignore_keys={"tribe", "style", "subfaction_id", "subfaction_bonus_pct"})
            max_ex = max(max_ex, ex_c.get(("leader", params), 0))
            max_ef = max(max_ef, ef_c.get(("leader", tuple(k for k, _ in params)), 0))
    else:
        return ("uniq", "بيئة فريدة")

    if max_ex > 1:
        return ("exact_dup", f"مكررة بالملّي ×{max_ex} | نفس التأثير ×{max_ef}")
    if max_ef > 1:
        return ("eff_dup", f"قيمة فريدة ✓ | نفس التأثير ×{max_ef}")
    return ("uniq", "فريدة 100% ✓")


def check_proposed_ability(
    cat: str, kind: str, cost: int, v1: int, pct: int, dur: int, fx: str, lookup: dict[str, Any]
) -> tuple[str, str]:
    """Instant uniqueness check for a newly proposed ability before adding it to a card."""
    ex_c = lookup["exact_cnt"]
    ef_c = lookup["effect_cnt"]
    op: dict[str, Any] = {"kind": kind}
    if cat == "active" and cost > 0:
        op["cost"] = cost
    if v1 > 0:
        op["v1"] = v1
    if pct > 0:
        op["pct"] = pct
    if dur > 0:
        op["dur"] = dur
    if fx:
        op["fx"] = fx

    params = _norm_dict_items(op, ignore_keys={"kind"})
    if cat == "spell":
        ex_n = ex_c.get(("spell", cost, kind, params), 0)
        ef_n = ef_c.get(("spell", (kind, fx)), 0)
    elif cat == "passive":
        ex_n = ex_c.get(("passive", kind, params), 0)
        ef_n = ef_c.get(("passive", (kind, fx)), 0)
    else:
        ex_n = ex_c.get(("active", kind, params), 0)
        ef_n = ef_c.get(("active", (kind, fx)), 0)

    if ex_n == 0 and ef_n == 0:
        return ("uniq", f"فريدة من نوعها 100%! (0 بطاقات تستخدمها — أول بطاقة في اللعبة)")
    if ex_n == 0:
        return ("eff_dup", f"قيمة فريدة ✓ (0 تطابق بالملّي) — لكن نفس التأثير متكرر بقيم مختلفة ×{ef_n} مرة")
    return ("exact_dup", f"مكررة بالملّي ×{ex_n} مرة بنفس الأرقام! (ونفس التأثير إجمالاً ×{ef_n} مرة)")


if __name__ == "__main__":
    res = analyze_engine_duplicates()
    for br in ("exact", "effect"):
        rows = res[br]
        dups = [r for r in rows if r["count"] > 1]
        print(f"\n=== BRANCH: {br.upper()} (total groups={len(rows)}, duplicated>1={len(dups)}) ===")
        for r in dups[:12]:
            print(f"  x{r['count']:3d} | {r['cat_ar']:9s} | {r['ar'][:36]:36s} | {r['detail'][:70]}")
    print(f"\nSelf-duplicates on same card: {len(res['self_dups'])}")
