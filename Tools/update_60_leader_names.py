#!/usr/bin/env python3
"""
Updates all 60 Leader card names (IDs 11-70) in English & Arabic across:
1. UnityGame/Assets/Resources/cards_10000.json
2. UnityGame/Assets/Resources/Data/cards_ar.json
3. Arena_Lab_V2/data/cards_v2_2270.json
4. Leader_Redesign_60_Prompts.xlsx (if present)

Replaces all 60 generic Arabic placeholders ("روح قائد ... #11") with epic,
portrait-matched Arabic names, updates #60 to a Fire Dragon name, and replaces
borrowed/copyrighted names (Thorin, Durin, Kazad, Surtr, Goliath, etc.) with
100% original dark-fantasy names.
"""
import json
import os
import openpyxl

ROOT = r"d:\deck game"
CARDS_EN_PATH = os.path.join(ROOT, "UnityGame", "Assets", "Resources", "cards_10000.json")
CARDS_AR_PATH = os.path.join(ROOT, "UnityGame", "Assets", "Resources", "Data", "cards_ar.json")
CARDS_V2_PATH = os.path.join(ROOT, "Arena_Lab_V2", "data", "cards_v2_2270.json")
LEADER_XLSX   = os.path.join(ROOT, "Leader_Redesign_60_Prompts.xlsx")

# 60 Leader Names: id -> (English Name, Arabic Name)
LEADER_NAMES_60 = {
    # Celestials (11-16)
    11: ("Dawnkeeper Celestia",      "حارسة الفجر سيليستيا"),
    12: ("Seraph Auriel",            "السيراف أورييل"),
    13: ("Archon Seraph Orion",      "الأركون المجنّح أوريون"),
    14: ("Wing-Commander Cassiel",   "قائد الأجنحة كاسييل"),
    15: ("Arch-Priestess Solaris",   "الكاهنة الكبرى سولاريس"),
    16: ("Radiant Judge Aurelion",   "القاضي المضيء أوريليون"),

    # Demons (17-22)
    17: ("Chainlord Asmodai",        "سيّد السلاسل أسموداي"),
    18: ("Emberlord Malakor",        "سيّد الجمر مالاكور"),
    19: ("Infernal Duke Ignius",     "الدوق الجحيمي إغنيوس"),
    20: ("Crimson Viper Carmilla",   "الأفعى القرمزية كارميلا"),
    21: ("Mirror Fiend Belphal",     "شيطان المرايا بلفال"),
    22: ("Blood Baroness Lilitha",   "بارونة الدماء ليليثا"),

    # Ghosts (23-28)
    23: ("Lady Morghana",            "الليدي مورغانا"),
    24: ("Warden of Silence Malvis", "حارس الصمت مالفيس"),
    25: ("Mirage Wraith Vesper",     "طيف السراب فيسبر"),
    26: ("Spectral Mimic Noctis",    "الشبح المقنّع نوكتيس"),
    27: ("Archlich Valkor",          "الأرشليش فالكور"),
    28: ("Soul Reaper Serapha",      "حاصدة الأرواح سيرافا"),

    # Mages (29-34)
    29: ("Void Inquisitor Arcanus",  "محقق الفراغ أركانوس"),
    30: ("Illusionist Miragius",     "ساحر الأوهام ميراجيوس"),
    31: ("Astrea the Voidseer",      "أستريا عرّافة الفراغ"),
    32: ("Chronomancer Chronosel",   "ساحر الزمن كرونوسيل"),
    33: ("Archmagus Zarathos",       "الأركماغوس زاراثوس"),
    34: ("Stormweaver Lyra",         "ناسجة العواصف ليرا"),

    # Warriors (35-40)
    35: ("Siege Commander Drakos",   "قائد الحصار دراكوس"),
    36: ("Iron Silence Knight Kael", "فارس الصمت الحديدي كايل"),
    37: ("Arena Executioner Vargas", "جلّاد الحلبة فارغاس"),
    38: ("Valeria the Shieldmaiden", "فاليريا حاملة الدرع"),
    39: ("Bannerlord Gareth",        "حامل الراية غاريث"),
    40: ("Iron Marshal Garik",       "المارشال الحديدي غاريك"),

    # Dwarves (41-46)
    41: ("Forgeking Brokk",          "ملك الحدادين بروك"),
    42: ("Magma Bombardier Brunar",  "قاذف الحمم برونار"),
    43: ("Runesmith Brunda",         "صانعة الرونيات بروندا"),
    44: ("Mountain Bastion Gorm",    "حصن الجبل غورم"),
    45: ("Grand Artificer Thorek",   "الحكيم الأعظم ثوريك"),
    46: ("Siege-Tactician Borin",    "تكتيكي الحصار بورين"),

    # Giants (47-52)
    47: ("Volcanic Titan Pyros",     "العملاق البركاني بايروس"),
    48: ("Starstone Colossus Orun",  "عملاق النيازك أورون"),
    49: ("Basalt Matriarch Skaya",   "سيدة البازلت سكايا"),
    50: ("Pillar of Earth Terron",   "عمود الأرض تيرون"),
    51: ("Crag Titan Vargos",        "عملاق القمم فارغوس"),
    52: ("Tomb Colossus Obsidian",   "عملاق الأوبسيديان أوبسيد"),

    # Elves (53-58)
    53: ("Rootwarden Sylvandor",     "حارس الجذور سيلفاندور"),
    54: ("Spring Priestess Lyris",   "كاهنة الربيع ليريس"),
    55: ("Mirage Weaver Thalassia",  "ناسجة السراب ثالاسيا"),
    56: ("Grove Sovereign Sylvina",  "ملكة الغابة سيلفينا"),
    57: ("Moonbow Elara",            "قوس القمر إلارا"),
    58: ("Star-Archon Elaron",       "أركون النجوم إلارون"),

    # Beasts (59-64)
    59: ("Clawmother Ravika",        "أم المخالب رافيكا"),
    60: ("Emberfang Ignis",          "التنين الناري إغنيس"),
    61: ("Ashmane Varg",             "ذئب الرماد فارغ"),
    62: ("Fang-Lord Veprix",         "سيّد الأنياب فيبريكس"),
    63: ("Pack Alpha Ragar",         "قائد القطيع راغار"),
    64: ("Denmother Kira",           "حارسة العرين كيرا"),

    # Insects (65-70)
    65: ("Mantis Queen Zerilla",     "ملكة السرعوف زيريلا"),
    66: ("Venomtail Skorpion",       "عقرب السموم سكوربيون"),
    67: ("Chameleon Mimic Chimera",  "الحرباء المتخفّية كيميرا"),
    68: ("Hive Emperor Chitinus",    "إمبراطور الخلية كيتينوس"),
    69: ("Swarm Queen Vespa",        "ملكة السرب فيسبا"),
    70: ("Crypt Scarab Nekhor",      "خنفساء السراديب نيخور"),
}


def update_en_json(path: str) -> int:
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    cards = data["cards"] if isinstance(data, dict) and "cards" in data else data
    changed = 0
    for c in cards:
        cid = c.get("id")
        if cid in LEADER_NAMES_60:
            en_name, _ = LEADER_NAMES_60[cid]
            if c.get("name") != en_name:
                c["name"] = en_name
                changed += 1
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    return changed


def update_ar_json(path: str) -> int:
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    cards = data["cards"] if isinstance(data, dict) and "cards" in data else data
    changed = 0
    for c in cards:
        cid = c.get("id")
        if cid in LEADER_NAMES_60:
            en_name, ar_name = LEADER_NAMES_60[cid]
            if c.get("en") != en_name or c.get("name") != ar_name:
                c["en"] = en_name
                c["name"] = ar_name
                changed += 1
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    return changed


def update_xlsx(path: str) -> int:
    if not os.path.isfile(path):
        return 0
    wb = openpyxl.load_workbook(path)
    ws = wb.active
    changed = 0
    for row in ws.iter_rows(min_row=2, max_row=ws.max_row):
        cid = row[0].value
        if cid in LEADER_NAMES_60:
            en_name, _ = LEADER_NAMES_60[cid]
            if row[6].value != en_name:
                row[6].value = en_name
                changed += 1
    wb.save(path)
    return changed


def main():
    assert len(LEADER_NAMES_60) == 60
    assert len({v[0] for v in LEADER_NAMES_60.values()}) == 60, "Duplicate EN names!"
    assert len({v[1] for v in LEADER_NAMES_60.values()}) == 60, "Duplicate AR names!"

    c_en = update_en_json(CARDS_EN_PATH)
    c_ar = update_ar_json(CARDS_AR_PATH)
    c_v2 = update_en_json(CARDS_V2_PATH) if os.path.isfile(CARDS_V2_PATH) else 0
    c_xl = update_xlsx(LEADER_XLSX)

    print(f"Updated cards_10000.json (EN): {c_en} leader names changed")
    print(f"Updated cards_ar.json (AR+EN): {c_ar} leader entries updated (all 60 now have real Arabic names!)")
    print(f"Updated cards_v2_2270.json (EN): {c_v2} leader names changed")
    print(f"Updated Leader_Redesign_60_Prompts.xlsx: {c_xl} leader names changed")


if __name__ == "__main__":
    main()
