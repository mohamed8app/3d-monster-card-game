# -*- coding: utf-8 -*-
"""
V4.3 Single-Effect Spell Refactor Applier (All 166 Multi-Effect Spells -> 1 Pure Effect)
Reads `Docs/خطة_إصلاحات_التوازن_الشاملة.xlsx` -> sheet `تصفية السحر لهوية واحدة (166)`
and applies 100% deterministic `spell_ops`, English text, Arabic text, and Mana cost to:
  1. Arena_Lab_V2/data/cards_v2_2270.json
  2. UnityGame/Assets/Resources/cards_10000.json
  3. UnityGame/Assets/Resources/Data/cards_ar.json
  4. Docs/التصنيف الشامل.xlsx (sheet `التصنيف الشامل مع وصف المهارات `)
"""

import json
import re
import openpyxl

PLAN_XLSX = r"d:\deck game\Docs\خطة_إصلاحات_التوازن_الشاملة.xlsx"
MASTER_XLSX = r"d:\deck game\Docs\التصنيف الشامل.xlsx"
PY_JSON = r"d:\deck game\Arena_Lab_V2\data\cards_v2_2270.json"
UNITY_JSON = r"d:\deck game\UnityGame\Assets\Resources\cards_10000.json"
AR_JSON = r"d:\deck game\UnityGame\Assets\Resources\Data\cards_ar.json"


def map_spell_from_ar(ar_text: str, new_mana: int):
    """Map every single Arabic proposal in sheet `تصفية السحر لهوية واحدة (166)` to (en_desc, spell_ops)."""
    t = ar_text.strip()

    # --- 1. 4 Custom User Spells ---
    if "إكسير الخلود" in t:
        return (
            "[Single Ally] Elixir of Immortality: Place on an allied non-Barrier monster; when it dies, it immediately revives at half ATK and DEF.",
            {"kind": "elixir_immortality"},
        )
    if "العدالة —" in t:
        return (
            "[Single Ally] Justice: Target ally's ATK and DEF become equal to the opposing enemy monster (Barriers copy DEF only).",
            {"kind": "justice_mirror"},
        )
    if "نزع السلاح —" in t:
        return (
            "[Single Enemy] Disarm: Prevent target enemy monster from making normal attacks for 2 full rounds.",
            {"kind": "disarm_enemy", "dur": 2},
        )
    if "إعدام الرحمة —" in t:
        return (
            "[Single Enemy] Mercy Execution: Destroy target enemy monster immediately; opponent draws 1 card.",
            {"kind": "mercy_execute", "draw": 1},
        )

    # --- 2. 4 Full-Board Wipes ---
    if "طوفان الفناء —" in t:
        return (
            "[All Monsters] Cataclysmic Flood: Destroy ALL monsters on the battlefield (both allies and enemies).",
            {"kind": "board_wipe", "v1": 0, "cap": 0},
        )
    if "زلزال الانهيار —" in t:
        return (
            "[All Monsters] Collapse Quake: Deal 25 damage to ALL monsters on the battlefield (both allies and enemies).",
            {"kind": "board_wipe", "v1": 25, "cap": 0},
        )
    if "موجة الحصاد —" in t:
        return (
            "[All Monsters] Harvest Wave: Destroy all monsters on the battlefield with DEF <= 25.",
            {"kind": "board_wipe", "v1": 0, "cap": 25},
        )
    if "عاصفة النيازك —" in t:
        return (
            "[All Enemy Monsters] Meteor Storm: Deal 30 magic damage to all enemy monsters.",
            {"kind": "aoe_enemy", "v1": 30},
        )

    # --- 3. 32 Inventive Spells (from Deck_of_Veils_Monster_Effects_and_Mechanics) ---
    if "كسر العهد —" in t:
        return (
            "[Enemy Covenant] Oathbreaker: Shatter the opponent's active Covenant immediately and remove its reward.",
            {"kind": "counter_oblivion"},
        )
    if "النسيان —" in t:
        return (
            "[Your Covenant] Oblivion: Discard your own active Covenant immediately by paying 30 Leader HP.",
            {"kind": "self_oblivion", "self_dmg": 30},
        )
    if "آكل الحواجز —" in t:
        return (
            "[Enemy Barrier] Barrier Devourer: Immediately destroy target enemy Barrier.",
            {"kind": "barrier_breaker"},
        )
    if "صائد القادة —" in t:
        return (
            "[Single Ally] Leader Hunter: Grant an allied monster direct-hit bypass this turn to strike the enemy Leader directly.",
            {"kind": "buff_ally", "cnt": 1, "bypass": True},
        )
    if "الارتباط المشترك —" in t:
        return (
            "[Enemy Monsters] Shared Pain: Link two enemy monsters this turn; 50% of damage dealt to one is also dealt to the other.",
            {"kind": "shared_pain", "dur": 1},
        )
    if "المنطقة المحرمة —" in t:
        return (
            "[Empty Enemy Slot] Forbidden Zone: Seal an empty enemy board slot for 2 rounds (no monsters can be summoned there).",
            {"kind": "forbidden_slot", "dur": 2},
        )
    if "المرآة الملعونة —" in t:
        return (
            "[Single Ally] Cursed Mirror: Grant an allied monster a mirror ward that reflects the next enemy spell targeting it.",
            {"kind": "cursed_mirror"},
        )
    if "نبوءة الموت —" in t:
        return (
            "[Single Enemy] Death Prophecy: Place a 2-round countdown on target enemy monster; it dies automatically when the timer ends.",
            {"kind": "death_prophecy", "dur": 2},
        )
    if "تبادل الأجساد —" in t:
        return (
            "[Single Ally] Body Swap: Swap ATK and DEF stats between target allied monster and the opposing/strongest enemy.",
            {"kind": "body_swap"},
        )
    if "الانتقام المؤجل —" in t:
        return (
            "[Single Ally] Delayed Vengeance: Record all damage target ally takes this round and deal it back to the enemy Leader.",
            {"kind": "delayed_vengeance", "dur": 1},
        )
    if "الاسترجاع الزمني —" in t:
        return (
            "[Single Ally] Time Rewind: Restore target ally to full max DEF and cleanse all negative statuses.",
            {"kind": "buff_ally", "cnt": 1, "full_heal": True, "cleanse": True},
        )
    if "الاختباء الشبحي —" in t:
        return (
            "[Single Ally] Spectral Phase: Phase target ally out of harm's way (immune to all damage and unable to attack) for 1 round.",
            {"kind": "phase_out", "dur": 1},
        )
    if "النسخة الوهمية —" in t:
        return (
            "[Your Board] Shadow Decoy: Summon a 0 ATK / 1 DEF decoy with Taunt to absorb the next strike against your row.",
            {"kind": "spawn_tokens", "v1": 0, "v2": 1, "cnt": 1, "taunt": True},
        )
    if "العدوى المنتشرة —" in t:
        return (
            "[Single Enemy] Plague Spread: Spread all Burn, Poison, and Bleed stacks from target enemy to adjacent enemies.",
            {"kind": "plague_spread"},
        )
    if "المبارزة المعزولة —" in t:
        return (
            "[Single Ally] Forced Duel: Force target ally and the opposing/strongest enemy monster to immediately strike each other.",
            {"kind": "forced_duel"},
        )
    if "سحب الجاذبية —" in t:
        return (
            "[All Enemy Monsters] Gravity Shift: Pull all enemy monsters 1 slot toward the center lane to disrupt positioning.",
            {"kind": "gravity_shift"},
        )
    if "التوازن القسري —" in t:
        return (
            "[All Monsters] Forced Equalizer: Set the DEF of every monster on the battlefield to 20.",
            {"kind": "equalize_def", "v1": 20},
        )
    if "ضريبة المهارات —" in t:
        return (
            "[Enemy Leader] Skill Tax: For 1 full round, every enemy active skill costs +2 extra Mana.",
            {"kind": "skill_tax", "v1": 2, "dur": 1},
        )
    if "استدعاء الأشباح —" in t:
        return (
            "[Graveyard -> Board] Spectral Echo: Summon a temporary ghostly copy of the strongest monster in your graveyard with Haste.",
            {"kind": "revive_board", "cnt": 1, "cap": 99, "haste": True},
        )
    if "المقايضة الأخيرة —" in t:
        return (
            "[Single Ally] Martyr's Shield: Target ally cannot drop below 1 DEF for 1 round.",
            {"kind": "martyr_shield", "dur": 1},
        )
    if "الاستحواذ المؤقت —" in t:
        return (
            "[Single Enemy] Mind Control: Take control of an enemy monster for 1 turn so it attacks its own row, then return it.",
            {"kind": "mind_control", "cnt": 1, "perm": False, "cap": 99},
        )
    if "الميراث القتالي —" in t:
        return (
            "[Single Ally] Battle Legacy: Mark an allied monster; when it dies, half its ATK transfers permanently to the nearest ally.",
            {"kind": "battle_legacy"},
        )
    if "قفل الذاكرة —" in t:
        return (
            "[Single Enemy] Memory Lock: Lock target enemy monster's active skill for 2 full rounds.",
            {"kind": "memory_lock", "dur": 2},
        )
    if "محرك الدمى (التمرد)" in t:
        return (
            "[Single Enemy] Puppet Master: Force target enemy monster to attack an adjacent enemy monster in its own row.",
            {"kind": "puppet_rebel"},
        )
    if "بوابة الصدى —" in t:
        return (
            "[Your Leader] Spell Echo: Echo your next spell cast this turn so it triggers twice.",
            {"kind": "echo_next_spell"},
        )
    if "المحو التحويلي —" in t:
        return (
            "[Single Ally] Purge to Mana: Cleanse all negative statuses from target ally and gain +1 temporary Mana per status removed.",
            {"kind": "purge_to_mana"},
        )
    if "اللعنة الانتقامية —" in t:
        return (
            "[Single Ally] Vengeful Curse: Mark target ally; any enemy monster that kills it dies immediately too.",
            {"kind": "vengeful_curse"},
        )
    if "تبديل المسارات —" in t:
        return (
            "[Ally Board] Lane Swap: Swap the board positions of two allied monsters.",
            {"kind": "swap_lanes", "atk": 0, "deff": 0},
        )
    if "مصيدة الخانة —" in t:
        return (
            "[Empty Enemy Slot] Slot Trap: Place a trap on an empty enemy slot; the first enemy summoned there takes 25 damage.",
            {"kind": "slot_trap", "v1": 25},
        )
    if "العقاب المزدوج —" in t:
        return (
            "[Enemy Leader] Overplay Punish: If the opponent plays more than 2 cards on their next turn, their Leader takes 25 damage.",
            {"kind": "double_punish", "v1": 25},
        )
    if "التقسيم الظلي —" in t:
        return (
            "[Single Ally] Shadow Split: Split target allied monster into two copies at 50% ATK and 50% DEF.",
            {"kind": "shadow_split"},
        )
    if "تطور مؤقت —" in t:
        return (
            "[Single Ally] Temporary Evolution: Transform target ally into a copy of the strongest monster in your hand for 1 turn.",
            {"kind": "temp_evolve_hand"},
        )

    # --- 4. 28 Global TCG Inventive Spells ---
    if "مرآة الأرواح —" in t:
        return (
            "[Single Enemy] Soul Mirror: Summon an exact clone of any enemy monster onto your side of the board.",
            {"kind": "clone_board", "cnt": 1, "pct": 100, "cap": 99, "from_enemy": True},
        )
    if "قلب الموازين —" in t:
        return (
            "[Single Ally] Stat Flip: Swap a monster's ATK and DEF values permanently.",
            {"kind": "stat_flip", "twin": False, "bonus_def": 0, "hp": 0},
        )
    if "رابط القدر —" in t:
        return (
            "[Single Ally] Fate Link: Bind target ally to an enemy monster; if either dies, the other dies immediately.",
            {"kind": "fate_link"},
        )
    if "شرنقة السكون —" in t:
        return (
            "[Single Ally] Stasis Cocoon: Grant an allied monster total damage immunity for 1 round (cannot attack during stasis).",
            {"kind": "phase_out", "dur": 1},
        )
    if "قيد الجاذبية —" in t:
        return (
            "[All Enemy Monsters] Gravity Bind: Halve the ATK of all enemy monsters for 1 full round.",
            {"kind": "halve_enemy_atk", "dur": 1},
        )
    if "ساعة الرمل —" in t:
        return (
            "[Single Ally] Hourglass Refresh: Refresh an allied monster so it can attack or use its active skill again this turn.",
            {"kind": "refresh_ally"},
        )
    if "تطهير شامل —" in t:
        return (
            "[All Enemy Monsters] Mass Dispel: Strip all positive buffs and enhancements from all enemy monsters.",
            {"kind": "purge_enemy_buffs"},
        )
    if "ضريبة الطمع —" in t:
        return (
            "[Enemy Leader] Greed Tax: Deal direct damage to the enemy Leader equal to 8 x the number of cards in their hand.",
            {"kind": "hand_tax_dmg", "v1": 8},
        )
    if "تضخيم العملاق —" in t:
        return (
            "[Single Ally] Titan Surge: Double an allied monster's ATK for 1 turn only.",
            {"kind": "double_atk_1t"},
        )
    if "إعادة التدوير —" in t:
        return (
            "[Your Hand] Hand Mulligan: Shuffle your hand back into your deck and draw the same number of fresh cards.",
            {"kind": "mulligan_hand"},
        )
    if "غضب المقبرة —" in t:
        return (
            "[Enemy Leader] Graveyard Wrath: Deal direct damage to the enemy Leader equal to 4 x the number of monsters in your graveyard.",
            {"kind": "dmg_leader", "v1": 0, "grave_mult": 4},
        )
    if "تضحية البطل —" in t:
        return (
            "[Single Ally] Hero's Sacrifice: Sacrifice an allied monster to deal its full ATK as damage to the strongest enemy (or enemy Leader).",
            {"kind": "hero_sacrifice"},
        )
    if "سرقة الفكرة —" in t:
        return (
            "[Enemy Hand -> Hand] Thoughtsteal: Copy 1 random card from the opponent's hand into your hand.",
            {"kind": "copy_enemy_hand", "cnt": 1, "disc": 0, "draw": 0},
        )
    if "درع الانعكاس —" in t:
        return (
            "[Single Ally] Reflection Shield: Grant an allied monster 50% damage Reflect.",
            {"kind": "buff_ally", "cnt": 1, "reflect_pct": 50},
        )
    if "تخفيض اليد —" in t:
        return (
            "[Your Hand] Arcane Discount: Reduce the Mana cost of all cards in your hand by 1 this turn.",
            {"kind": "discount_hand", "v1": 1},
        )
    if "تصفير القوة —" in t:
        return (
            "[Single Enemy] Mandragora Reset: Reset target enemy monster to its original base ATK/DEF and strip all buffs.",
            {"kind": "reset_stats"},
        )
    if "قاتل العمالقة —" in t:
        return (
            "[Single Enemy] Giant Slayer: Destroy any enemy monster with ATK >= 30 immediately.",
            {"kind": "giant_slayer", "cap": 30},
        )
    if "قناص الضعفاء —" in t:
        return (
            "[Single Enemy] Cull the Weak: Destroy any enemy monster with DEF <= 15 immediately.",
            {"kind": "execute_enemy", "cap": 15, "fallback": 10},
        )
    if "تفجير المقبرة —" in t:
        return (
            "[Enemy Graveyard] Graveyard Detonation: Banish the opponent's graveyard and deal 3 damage to their Leader per monster banished.",
            {"kind": "grave_detonate", "v1": 3},
        )
    if "المدفع الزجاجي —" in t:
        return (
            "[Single Ally] Glass Cannon: Grant target ally +18 ATK permanently, but set its DEF to 5.",
            {"kind": "glass_or_iron", "atk": 18, "v1": 5},
        )
    if "الدرع الحديدي —" in t:
        return (
            "[Single Ally] Iron Shell: Grant target ally +25 DEF permanently, but set its ATK to 0 for 1 turn.",
            {"kind": "glass_or_iron", "deff": 25},
        )
    if "حرق المانا —" in t:
        return (
            "[Enemy Leader] Mana Burn: Deal direct damage to the enemy Leader equal to 10 x their unused Mana.",
            {"kind": "mana_burn", "v1": 10},
        )
    if "صاعقة عشوائية —" in t:
        return (
            "[Random Enemies] Chain Lightning: Fire 4 random lightning bolts dealing 10 damage each to enemy targets.",
            {"kind": "random_bolts", "cnt": 4, "dmg": 10},
        )
    if "عاصفة النجوم —" in t:
        return (
            "[Random Enemies] Starstorm: Fire 6 random arcane bolts dealing 12 damage each to enemy targets.",
            {"kind": "random_bolts", "cnt": 6, "dmg": 12},
        )
    if "قفل مانا الخصم —" in t:
        return (
            "[Enemy Leader] Mana Lock: Lock 2 of the opponent's Mana on their next turn.",
            {"kind": "drain_enemy_mana", "v1": 2, "gain": 0, "freeze": False},
        )
    if "ضربة مزدوجة —" in t:
        return (
            "[Single Ally] Double Strike: Grant an allied monster Double Strike (attacks twice this turn).",
            {"kind": "grant_double_strike", "cnt": 1, "atk": 0, "mana": 0},
        )
    if "إعادة شحن المهارة —" in t:
        return (
            "[Single Ally] Skill Recharge: Allow an allied monster to use its active skill twice this turn.",
            {"kind": "double_skill_1t", "cnt": 1, "mana": 0, "dbl_atk": False, "free": False},
        )
    if "نسخ مقبرة الخصم —" in t:
        return (
            "[Enemy Graveyard -> Hand] Grave Echo: Add a copy of the last monster that died in the opponent's graveyard to your hand.",
            {"kind": "copy_enemy_grave"},
        )

    # --- 5. Pure Aether & Temporary Mana ---
    m = re.search(r"ارفع أثيرك الدائم بمقدار \+(\d+)", t)
    if m:
        v = int(m.group(1))
        return (f"[Your Leader] Permanently increase your max Aether/Mana by +{v}.", {"kind": "perm_mana", "v1": v})
    m = re.search(r"اكسب \+(\d+) مانا مؤقتة", t)
    if m:
        v = int(m.group(1))
        return (f"[Your Leader] Gain +{v} temporary Mana for this turn only.", {"kind": "temp_mana", "v1": v})

    # --- 6. Pure Damage (Single / Leader / AoE / Cleave) ---
    m = re.search(r"ألحق (\d+) ضرراً سحرياً بوحش معادٍ واحد", t)
    if m:
        v = int(m.group(1))
        return (f"[Single Enemy] Deal {v} magic damage to 1 enemy monster.", {"kind": "dmg_single", "v1": v})
    m = re.search(r"ألحق (\d+) ضرراً مباشراً بصحة قائد الخصم", t)
    if m:
        v = int(m.group(1))
        return (f"[Enemy Leader] Deal {v} direct damage to the enemy Leader.", {"kind": "dmg_leader", "v1": v})
    m = re.search(r"ألحق (\d+) ضرراً سحرياً بجميع وحوش الخصم", t)
    if m:
        v = int(m.group(1))
        return (f"[All Enemy Monsters] Deal {v} magic damage to all enemy monsters.", {"kind": "aoe_enemy", "v1": v})
    m = re.search(r"ألحق (\d+) ضرراً بوحش معادٍ والوحشين المجاورين له", t)
    if m:
        v = int(m.group(1))
        return (f"[Cleave Enemy] Deal {v} magic damage to target enemy monster and adjacent enemies.", {"kind": "cleave_enemy", "v1": v})

    # --- 7. Pure Heal (Leader / Ally / All Allies) ---
    m = re.search(r"اشفِ صحة قائدك بمقدار \+(\d+) HP", t)
    if m:
        v = int(m.group(1))
        return (f"[Your Leader] Restore +{v} Leader HP.", {"kind": "heal_leader", "v1": v})
    m = re.search(r"استعد \+(\d+) دفاعاً لوحش حليف واحد", t)
    if m:
        v = int(m.group(1))
        return (f"[Single Ally] Restore +{v} DEF to 1 allied monster.", {"kind": "buff_ally", "cnt": 1, "heal": v})
    if "استعد كامل الدفاع المفقود لوحش حليف واحد" in t:
        return ("[Single Ally] Fully restore all missing DEF on 1 allied monster.", {"kind": "buff_ally", "cnt": 1, "full_heal": True})
    m = re.search(r"استعد \+(\d+) دفاعاً لجميع وحوشك الحليفة", t)
    if m:
        v = int(m.group(1))
        return (f"[All Allies] Restore +{v} DEF to all allied monsters.", {"kind": "aoe_ally", "heal": v})
    if "استعد كامل الدفاع المفقود لجميع وحوشك الحليفة" in t:
        return ("[All Allies] Fully restore all missing DEF on all allied monsters.", {"kind": "aoe_ally", "full_heal": True})

    # --- 8. Pure Statuses (Burn / Poison / Bleed) ---
    for ar_st, en_st, fx_k in [("حرق", "Burn", "burn"), ("سم", "Poison", "poison"), ("نزيف", "Bleed", "bleed")]:
        m = re.search(rf"أصب وحشاً معادياً بـ (\d+) تراكمات {ar_st}", t)
        if m:
            v = int(m.group(1))
            return (f"[Single Enemy] Inflict {v} {en_st} stacks on 1 enemy monster.", {"kind": "dmg_single", "v1": 0, "fx": fx_k, "v2": v})
        m = re.search(rf"أصب جميع وحوش الخصم بـ (\d+) تراكمات {ar_st}", t)
        if m:
            v = int(m.group(1))
            return (f"[All Enemy Monsters] Inflict {v} {en_st} stacks on all enemy monsters.", {"kind": "aoe_enemy", "v1": 0, "fx": fx_k, "v2": v})
    if "فجّر جميع تراكمات الحرق" in t:
        return ("[All Enemy Monsters] Immediately detonate all Burn/DoT stacks on enemy monsters for 2x damage.", {"kind": "detonate_dots", "mult": 2, "draw": 0, "leech": False, "dmg": 0})
    if "ضاعف جميع تراكمات السم" in t:
        return ("[All Enemy Monsters] Double all current Poison stacks on all enemy monsters.", {"kind": "double_dot", "fx": "poison"})
    if "ضاعف جميع تراكمات النزيف" in t:
        return ("[All Enemy Monsters] Double all current Bleed stacks on all enemy monsters.", {"kind": "double_dot", "fx": "bleed"})

    # --- 9. Pure CC (Freeze / Silence / Root / Pull) ---
    if "جمّد وحشاً معادياً (تكلفته ≤ 3 مانا)" in t:
        return ("[Single Enemy] Freeze an enemy monster (cost <= 3 Mana) for 1 full round.", {"kind": "dmg_single", "v1": 0, "fx": "freeze", "dur": 1, "cap": 3})
    if "جمّد أي وحش معادٍ لجولة كاملة" in t:
        return ("[Single Enemy] Freeze target enemy monster for 1 full round.", {"kind": "dmg_single", "v1": 0, "fx": "freeze", "dur": 1})
    if "جمّد وحشين معاديين لجولة كاملة" in t:
        return ("[Enemy Monsters] Freeze up to 2 enemy monsters for 1 full round.", {"kind": "aoe_enemy", "v1": 0, "fx": "freeze", "dur": 1, "cnt": 2})
    if "جمّد جميع وحوش الخصم لجولة كاملة" in t:
        return ("[All Enemy Monsters] Freeze all enemy monsters for 1 full round.", {"kind": "aoe_enemy", "v1": 0, "fx": "freeze", "dur": 1})
    if "أسكت وحشاً معادياً (تعطيل مهارته وباسفه) لجولة كاملة" in t:
        return ("[Single Enemy] Silence target enemy monster for 1 full round.", {"kind": "dmg_single", "v1": 0, "fx": "silence", "dur": 1})
    if "أسكت وحشاً معادياً لمدة جولتين كاملتين" in t:
        return ("[Single Enemy] Silence target enemy monster for 2 full rounds.", {"kind": "dmg_single", "v1": 0, "fx": "silence", "dur": 2})
    if "أسكت جميع وحوش الخصم لجولة كاملة" in t:
        return ("[All Enemy Monsters] Silence all enemy monsters for 1 full round.", {"kind": "aoe_enemy", "v1": 0, "fx": "silence", "dur": 1})
    if "أسكت جميع وحوش الخصم لمدة جولتين كاملتين" in t:
        return ("[All Enemy Monsters] Silence all enemy monsters for 2 full rounds.", {"kind": "aoe_enemy", "v1": 0, "fx": "silence", "dur": 2})
    if "قيّد وحشاً معادياً" in t:
        return ("[Single Enemy] Root target enemy monster for 2 full rounds.", {"kind": "dmg_single", "v1": 0, "fx": "root", "dur": 2})
    if "قيّد جميع وحوش الخصم" in t:
        return ("[All Enemy Monsters] Root all enemy monsters for 2 full rounds.", {"kind": "aoe_enemy", "v1": 0, "fx": "root", "dur": 2})
    if "اسحب وحشاً معادياً من الجناح إلى مسار الوسط" in t:
        return ("[Single Enemy] Pull a flank enemy monster into the center lane.", {"kind": "pull_hook_spell", "burn": 0, "root": False, "draw": 0})

    # --- 10. Pure Buffs (ATK / DEF / Taunt / Immunity) ---
    m = re.search(r"امنح وحشاً حليفاً \+(\d+) هجوم دائم", t)
    if m:
        v = int(m.group(1))
        return (f"[Single Ally] Grant +{v} permanent ATK to 1 allied monster.", {"kind": "buff_ally", "cnt": 1, "atk": v})
    m = re.search(r"امنح جميع وحوشك الحليفة \+(\d+) هجوم دائم", t)
    if m:
        v = int(m.group(1))
        return (f"[All Allies] Grant +{v} permanent ATK to all allied monsters.", {"kind": "aoe_ally", "atk": v})
    m = re.search(r"امنح وحشاً حليفاً \+(\d+) هجوم لهذا الدور فقط", t)
    if m:
        v = int(m.group(1))
        return (f"[Single Ally] Grant +{v} temporary ATK to 1 allied monster this turn.", {"kind": "buff_ally", "cnt": 1, "temp": v})
    m = re.search(r"امنح وحشاً حليفاً \+(\d+) دفاع دائم", t)
    if m:
        v = int(m.group(1))
        return (f"[Single Ally] Grant +{v} permanent DEF to 1 allied monster.", {"kind": "buff_ally", "cnt": 1, "deff": v})
    m = re.search(r"امنح جميع وحوشك الحليفة \+(\d+) دفاع دائم", t)
    if m:
        v = int(m.group(1))
        return (f"[All Allies] Grant +{v} permanent DEF to all allied monsters.", {"kind": "aoe_ally", "deff": v})
    m = re.search(r"امنح حاجزاً حليفاً \+(\d+) دفاع دائم", t)
    if m:
        v = int(m.group(1))
        return (f"[Ally Barrier] Grant +{v} permanent DEF to an allied Barrier.", {"kind": "buff_ally", "cnt": 1, "deff": v})
    if "خاصية الاستفزاز (Taunt) دائماً" in t:
        return ("[Single Ally] Grant permanent Taunt to 1 allied monster.", {"kind": "buff_ally", "cnt": 1, "taunt": True})
    if "وحشين حليفين خاصية الاستفزاز" in t:
        return ("[Allies] Grant Taunt to up to 2 allied monsters.", {"kind": "buff_ally", "cnt": 2, "taunt": True})
    if "مناعة كاملة من الحالات السلبية لجولة كاملة" in t:
        return ("[Single Ally] Grant status immunity to 1 allied monster.", {"kind": "buff_ally", "cnt": 1, "imm": True})
    if "مناعة كاملة من الحالات السلبية لجولتين" in t:
        return ("[Single Ally] Grant status immunity to 1 allied monster.", {"kind": "buff_ally", "cnt": 1, "imm": True})
    if "مناعة من الحالات السلبية لجولة كاملة" in t and "جميع وحوشك" in t:
        return ("[All Allies] Grant status immunity to all allied monsters.", {"kind": "aoe_ally", "imm": True})
    if "مناعة ضد التعاويذ السحرية لجولتين" in t:
        return ("[Single Ally] Grant Spell Immunity to 1 allied monster.", {"kind": "buff_ally", "cnt": 1, "spell_imm": True})

    # --- 11. Pure Destroy / Polymorph / Bounce ---
    if "دمّر وحشاً معادياً واحداً بالكامل" in t:
        return ("[Single Enemy] Destroy 1 enemy monster completely.", {"kind": "execute_enemy", "cap": 999, "fallback": 999})
    if "حوّل وحشاً معادياً إلى دمية ضعيفة" in t:
        return ("[Single Enemy] Transform target enemy monster into a 1 ATK / 1 DEF Sheep token.", {"kind": "polymorph", "cap": 99})
    if "دمّر أضعف وحشين لدى الخصم" in t:
        return ("[Enemy Monsters] Destroy the 2 weakest enemy monsters immediately.", {"kind": "execute_enemy", "cap": 999, "cnt": 2, "weakest": True})
    if "دمّر أقوى وحش لدى الخصم وتجاهل مناعته" in t:
        return ("[Enemy Board] Destroy the strongest enemy monster, ignoring Spell Immunity.", {"kind": "execute_enemy", "cap": 999, "ignore_imm": True, "strongest": True})
    if "أعد وحشاً معادياً إلى يد الخصم" in t:
        return ("[Single Enemy] Return 1 enemy monster to the opponent's hand.", {"kind": "recall_spell", "enemy": True, "cnt": 1, "cap": 99})
    if "أعد وحشاً معادياً إلى أعلى ديك الخصم" in t:
        return ("[Single Enemy] Return 1 enemy monster to the top of the opponent's deck.", {"kind": "recall_spell", "enemy": True, "cnt": 1, "cap": 99, "to_deck": True})
    if "أعد وحشين معاديين إلى يد الخصم" in t:
        return ("[Enemy Monsters] Return up to 2 enemy monsters to the opponent's hand.", {"kind": "recall_spell", "enemy": True, "cnt": 2, "cap": 99})
    if "أعد وحشاً حليفاً إلى يدك" in t:
        return ("[Single Ally] Return 1 allied monster to your hand.", {"kind": "recall_spell", "enemy": False, "cnt": 1, "cap": 99})

    # --- 12. Pure Revive / Summon ---
    if "أحيِ عشوائياً وحشاً من مقبرتك" in t:
        return ("[Graveyard -> Board] Revive 1 monster from your graveyard to the battlefield.", {"kind": "revive_board", "cnt": 1, "cap": 99})
    if "أحيِ أقوى وحش من مقبرتك" in t:
        return ("[Graveyard -> Board] Revive the strongest monster from your graveyard to the battlefield.", {"kind": "revive_board", "cnt": 1, "cap": 99})
    if "أعد وحشاً من مقبرتك إلى يدك" in t:
        return ("[Graveyard -> Hand] Return 1 monster from your graveyard to your hand.", {"kind": "grave_to_hand", "cnt": 1, "disc": 0})
    if "أعد تعويذة سحرية من مقبرتك إلى يدك" in t:
        return ("[Graveyard -> Hand] Return 1 spell from your graveyard to your hand.", {"kind": "grave_to_hand", "cnt": 1, "disc": 0, "fx": "spell"})
    if "استدعِ وحشين حليفين (6 هجوم / 8 دفاع)" in t:
        return ("[Your Board] Summon two 6 ATK / 8 DEF allied tokens in empty slots.", {"kind": "spawn_tokens", "v1": 6, "v2": 8, "cnt": 2})
    if "استدعِ 3 وحوش حليفة (8 هجوم / 8 دفاع)" in t:
        return ("[Your Board] Summon three 8 ATK / 8 DEF allied tokens in empty slots.", {"kind": "spawn_tokens", "v1": 8, "v2": 8, "cnt": 3})
    if "ازرع طفيلياً جاسوساً" in t:
        return ("[Empty Enemy Slot] Plant a 1 ATK / 12 DEF Parasite Spy in an empty enemy slot.", {"kind": "spy_plant_spell", "v1": 12, "v2": 3, "poison": True, "fallback_dmg": 12})

    # --- 13. Pure Draw / Tutor ---
    if "اسحب بطاقة واحدة من ديكك" in t:
        return ("[Your Deck -> Hand] Draw 1 card.", {"kind": "pure_draw", "draw": 1})
    if "اسحب بطاقتين من ديكك" in t:
        return ("[Your Deck -> Hand] Draw 2 cards.", {"kind": "pure_draw", "draw": 2})
    if "اسحب 3 بطاقات من ديكك" in t:
        return ("[Your Deck -> Hand] Draw 3 cards.", {"kind": "pure_draw", "draw": 3})
    if "اسحب أعلى وحش تكلفة من ديكك" in t:
        return ("[Your Deck -> Hand] Tutor the highest-cost monster from your deck directly into your hand.", {"kind": "tutor_card", "fx": "top_monster"})
    if "اسحب تعويذة سحرية عشوائية من ديكك" in t:
        return ("[Your Deck -> Hand] Tutor a random spell from your deck directly into your hand.", {"kind": "tutor_card", "fx": "spell"})
    if "اكشف أعلى 3 بطاقات في ديكك واختر 2" in t:
        return ("[Your Deck -> Hand] Scry top 3 cards of your deck and add the 2 best to your hand.", {"kind": "tutor_card", "fx": "top3_pick2"})

    # --- 14. Pure Debuffs ---
    m = re.search(r"اخفض هجوم وحش معادٍ بمقدار -(\d+) دائماً", t)
    if m:
        v = int(m.group(1))
        return (f"[Single Enemy] Permanently reduce target enemy monster's ATK by -{v}.", {"kind": "dmg_single", "v1": 0, "fx": "weaken", "v2": v})
    if "اخفض دفاع وحش معادٍ إلى النصف" in t:
        return ("[Single Enemy] Cut target enemy monster's DEF in half.", {"kind": "melt_enemy_def", "pct": 50, "aoe": False})
    m = re.search(r"اخفض هجوم جميع وحوش الخصم بمقدار -(\d+) دائماً", t)
    if m:
        v = int(m.group(1))
        return (f"[All Enemy Monsters] Permanently reduce all enemy monsters' ATK by -{v}.", {"kind": "aoe_enemy", "v1": 0, "weaken": v})
    m = re.search(r"اخفض دفاع جميع وحوش الخصم بمقدار -(\d+) دائماً", t)
    if m:
        v = int(m.group(1))
        return (f"[All Enemy Monsters] Permanently reduce all enemy monsters' DEF by -{v}.", {"kind": "weaken_all_def", "v1": v})
    if "اجعل هجوم وحش معادٍ يساوي 1 لجولة كاملة" in t:
        return ("[Single Enemy] Set target enemy monster's ATK to 1 for 1 full round.", {"kind": "halve_enemy_atk_single", "v1": 1, "dur": 1})
    if "اخفض دفاع جميع وحوش الخصم إلى النصف" in t:
        return ("[All Enemy Monsters] Cut all enemy monsters' DEF in half.", {"kind": "melt_enemy_def", "pct": 50, "aoe": True})

    raise ValueError(f"Unmapped spell text: {t}")


def main():
    wb_plan = openpyxl.load_workbook(PLAN_XLSX, data_only=True)
    ws_plan = wb_plan["تصفية السحر لهوية واحدة (166)"]

    updates = {}
    for r in ws_plan.iter_rows(min_row=2, values_only=True):
        if not r[0]:
            continue
        cid = int(r[0])
        new_mana = int(r[4])
        ar_desc = str(r[7]).strip()
        en_desc, ops = map_spell_from_ar(ar_desc, new_mana)
        updates[cid] = {
            "mana": new_mana,
            "ar_desc": ar_desc,
            "en_desc": en_desc,
            "ops": ops,
        }

    print(f"Mapped {len(updates)} / 166 spells cleanly! Unique kinds used: {len({u['ops']['kind'] for u in updates.values()})}")

    # 1. Update Python cards_v2_2270.json
    with open(PY_JSON, "r", encoding="utf-8") as f:
        py_data = json.load(f)
    py_cards = py_data["cards"] if isinstance(py_data, dict) and "cards" in py_data else py_data
    py_hit = 0
    for c in py_cards:
        cid = int(c.get("id", 0))
        if cid in updates:
            u = updates[cid]
            c["mana"] = u["mana"]
            c["spell_ops"] = u["ops"]
            py_hit += 1
    with open(PY_JSON, "w", encoding="utf-8") as f:
        json.dump(py_data, f, ensure_ascii=False, indent=2)
    print(f"[1/4] Updated {py_hit} spells in {PY_JSON}")

    # 2. Update Unity cards_10000.json
    with open(UNITY_JSON, "r", encoding="utf-8") as f:
        u_data = json.load(f)
    u_cards = u_data["cards"] if isinstance(u_data, dict) and "cards" in u_data else u_data
    u_hit = 0
    for c in u_cards:
        cid = int(c.get("id", 0))
        if cid in updates:
            u = updates[cid]
            c["cost"] = u["mana"]
            c["active_skill"] = u["en_desc"]
            c["description"] = u["en_desc"]
            c["v2_ops_json"] = json.dumps(u["ops"], ensure_ascii=False)
            u_hit += 1
    with open(UNITY_JSON, "w", encoding="utf-8") as f:
        json.dump(u_data, f, ensure_ascii=False, indent=2)
    print(f"[2/4] Updated {u_hit} spells in {UNITY_JSON}")

    # 3. Update Unity cards_ar.json
    with open(AR_JSON, "r", encoding="utf-8") as f:
        ar_data = json.load(f)
    ar_list = ar_data["cards"] if isinstance(ar_data, dict) and "cards" in ar_data else ar_data
    ar_hit = 0
    for c in ar_list:
        cid = int(c.get("id", 0))
        if cid in updates:
            c["desc"] = updates[cid]["ar_desc"]
            ar_hit += 1
    with open(AR_JSON, "w", encoding="utf-8") as f:
        json.dump(ar_data, f, ensure_ascii=False, indent=2)
    print(f"[3/4] Updated {ar_hit} spells in {AR_JSON}")

    # 4. Update Master Excel (التصنيف الشامل.xlsx)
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
            row[10].value = u["mana"]       # Col 11: Mana
            row[13].value = u["ar_desc"]    # Col 14: Arabic Description
            row[15].value = u["en_desc"]    # Col 16: Live Engine Skills (EN)
            row[16].value = json.dumps(u["ops"], ensure_ascii=False)  # Col 17: Engine V2 Ops
            m_hit += 1
    wb_m.save(MASTER_XLSX)
    print(f"[4/4] Updated {m_hit} spells in {MASTER_XLSX}")

    # Print all new kinds that need engine implementation
    kinds = sorted({u["ops"]["kind"] for u in updates.values()})
    print("All kinds used across 166 spells:", kinds)


if __name__ == "__main__":
    main()
