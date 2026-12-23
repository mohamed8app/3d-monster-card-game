#!/usr/bin/env python3
"""
Card Balance Studio — Direct Game Engine Reader (Read-Only)
Main Tabs:
  1. الملخص  (Global Summary across all 10 Elements)
  2. العناصر (10 Element sub-tabs — Layer 1 Gameplay Balance)
  3. العشائر (Placeholder — empty for now)
Reads directly from: d:\\deck game\\Arena_Lab_V2\\data\\cards_v2_2270.json
"""
import datetime
import json
import os
import py_compile
import subprocess
import sys
import tkinter as tk
from tkinter import ttk, font as tkfont
from collections import Counter, defaultdict
from engine_duplicates_analyzer import (
    ENV_AURA_AR,
    analyze_engine_duplicates,
    build_duplicate_lookup,
    check_card_uniqueness,
    inspect_single_card_duplicates,
)

ROOT = r"d:\deck game"
DOCS_DIR = os.path.join(ROOT, "Docs")
UNITY_CARDS_JSON = os.path.join(ROOT, "UnityGame", "Assets", "Resources", "cards_10000.json")
UNITY_GAME_MANAGER_CS = os.path.join(ROOT, "UnityGame", "Assets", "Scripts", "Core", "GameManager.cs")
UNITY_PLAYER_STATE_CS = os.path.join(ROOT, "UnityGame", "Assets", "Scripts", "Core", "PlayerState.cs")
CLAN_CATALOG_XLSX = os.path.join(DOCS_DIR, "كتالوج_هوية_العشائر.xlsx")
TUNING_PROGRESS_JSON = os.path.join(DOCS_DIR, "tuning_progress.json")
CARD_PROPOSALS_JSON = os.path.join(DOCS_DIR, "card_proposals.json")

ELEMENTS_ORDER = ["Fire", "Water", "Earth", "Air", "Electric", "Ice", "Nature", "Light", "Dark", "Sand"]

ELEMENT_IDENTITY_RULES = [
    ("التجميد", ("تجميد", "يجمد", "تجمّد", "جمّد", "freeze", "frozen"), {"Ice"}),
    ("الحرق", ("حرق", "يحرق", "احتراق", "burn"), {"Fire", "Light", "Electric"}),
    ("السم", ("تسميم", "السم", "سم ", "سُم", "poison"), {"Nature", "Dark", "Sand", "Water"}),
    ("التثبيت", ("تثبيت", "يثبت", "مثبت", "root"), {"Earth", "Nature", "Sand", "Ice"}),
    ("العمى", ("عمى", "أعمى", "إعماء", "blind"), {"Sand", "Light", "Dark", "Air"}),
    ("النوم", ("نوم", "ينيم", "تنويم", "نائم", "sleep"), {"Nature", "Dark", "Water"}),
    ("منع العلاج", ("منع العلاج", "منع الشفاء", "anti_heal", "anti-heal"), {"Dark", "Fire", "Sand"}),
    ("الهيجان الأعمى", ("هيجان", "berserk"), {"Fire", "Electric", "Dark"}),
    ("التخفي", ("تخفي", "مختفي", "stealth"), {"Dark", "Air", "Sand", "Water"}),
    ("المراوغة", ("مراوغة", "يراوغ", "تفادي", "evasion"), {"Air", "Sand", "Electric", "Dark"}),
    ("عكس الضرر", ("عكس ضرر", "عكس الضرر", "يعكس", "شوك", "reflect"), {"Earth", "Ice", "Electric", "Nature", "Light"}),
]


def check_element_identity_conflicts(element_en: str, text: str) -> list[str]:
    if not element_en or element_en not in ELEM_AR_MAP or not text:
        return []
    low = " " + text.lower() + " "
    el_ar = ELEM_AR_MAP[element_en]
    warns: list[str] = []
    for eff_ar, kws, allowed in ELEMENT_IDENTITY_RULES:
        if element_en in allowed:
            continue
        if any(kw in low for kw in kws):
            allowed_ar = " / ".join(ELEM_AR_MAP[e] for e in ELEMENTS_ORDER if e in allowed)
            warns.append(f"• «{eff_ar}» مخصص لعناصر [{allowed_ar}] فقط، ويتعارض مع عنصر هذا الوحش [{el_ar}]!")
    return warns


ELEM_AR_MAP = {
    "Fire": "النار", "Water": "الماء", "Earth": "الأرض", "Air": "الهواء", "Electric": "الكهرباء",
    "Ice": "الجليد", "Nature": "الطبيعة", "Light": "النور", "Dark": "الظلام", "Sand": "الرمال",
}

TRIBES_ORDER = [
    ("Beasts",     "الوحوش"),
    ("Insects",    "الحشرات"),
    ("Warriors",   "المحاربون"),
    ("Giants",     "العمالقة"),
    ("Mages",      "السحرة"),
    ("Demons",     "الشياطين"),
    ("Abyssals",   "كائنات الهاوية"),
    ("Undead",     "الموتى الأحياء"),
    ("Hybrids",    "الهجائن"),
    ("Celestials", "السماويون"),
]

PLAYSTYLES_ORDER = [
    ("Alpha",     "الشفاء"),
    ("Sparta",    "حصار الموارد"),
    ("Pyro",      "الحرق المباشر"),
    ("Viper",     "السم والنزيف"),
    ("Bastion",   "الدفاع والحصن"),
    ("Mirage",    "النسخ والسرقة"),
    ("Hive",      "القطيع والتكاثر"),
    ("Reaper",    "المقبرة والبعث"),
    ("Tactician", "دعم المهارات"),
    ("Arcane",    "مطر السحر"),
]

MAIN_TABS = [
    ("overview",       "الكتالوج"),
    ("elements",       "العناصر"),
    ("tribes",         "العشائر"),
    ("spells",         "السحر"),
    ("covenants",      "العهود"),
    ("leaders",        "القادة"),
    ("environments",   "البيئات"),
    ("el_vs_tr",       "التوزيع"),
    ("rules",          "القوانين"),
    ("win_paths",      "الفوز"),
    ("stats_eval",     "تقييم الدفاع والهجوم"),
    ("evolving",       "المتطورة"),
    ("effects_charter","التأثيرات"),
    ("duplicates",     "التكرار"),
    ("ability_tuning", "القدرات"),
]

ROLE_DEFS = [
    ("Attacker",  "مهاجم"),
    ("Defender",  "مدافع"),
    ("Assassin",  "مغتال"),
    ("Support",   "دعم"),
    ("Disruptor", "معطّل"),
]

SKILL_COMBOS_ORDER = [
    ((0, 0), "بدون قدرات"),
    ((1, 0), "\u200f1 باسف"),
    ((0, 1), "\u200f1 سكيل"),
    ((2, 0), "\u200f2 باسف"),
    ((0, 2), "\u200f2 سكيل"),
    ((1, 1), "\u200f1 باسف 1 سكيل"),
    ((2, 1), "\u200f2 باسف 1 سكيل"),
    ((1, 2), "\u200f1 باسف 2 سكيل"),
    ((2, 2), "\u200f2 باسف 2 سكيل"),
]

BG_DARK = "#0B101B"
BG_PANEL = "#131B2E"
BORDER_SUBTLE = "#26334D"
GOLD = "#FBBF24"
OK_BG = "#092E26"
OK_FG = "#34D399"
BADGE_OK_BG = "#064E3B"
FAIL_BG = "#3B1014"
FAIL_FG = "#FCA5A5"
BADGE_FAIL_BG = "#7F1D1D"


def load_unity_cards() -> list[dict]:
    """Reads all 1,500 cards directly from UnityGame/Assets/Resources/cards_10000.json."""
    with open(UNITY_CARDS_JSON, "r", encoding="utf-8") as f:
        raw = json.load(f)
    src_cards = raw["cards"] if isinstance(raw, dict) and "cards" in raw else raw
    out: list[dict] = []
    for c in src_cards:
        ops_raw = c.get("v2_ops_json") or "{}"
        try:
            ops = json.loads(ops_raw) if isinstance(ops_raw, str) else (ops_raw or {})
        except Exception:
            ops = {}
        passives = ops.get("passives") if isinstance(ops.get("passives"), list) else []
        actives = ops.get("actives") if isinstance(ops.get("actives"), list) else []
        vf_en = str(c.get("visualFamily") or c.get("visual_family") or "").strip()
        vf_ar = str(c.get("visualFamilyAr") or c.get("visual_family_ar") or vf_en).strip()
        evo_raw = c.get("evo_stages_json") or '{"stages": []}'
        try:
            evo_obj = json.loads(evo_raw) if isinstance(evo_raw, str) else (evo_raw or {})
            evo_stages = evo_obj.get("stages", []) if isinstance(evo_obj, dict) else (evo_obj if isinstance(evo_obj, list) else [])
        except Exception:
            evo_stages = []
        out.append({
            "id": int(c.get("id", 0)),
            "name": str(c.get("name") or "").strip(),
            "type": str(c.get("card_type") or "").strip().lower(),
            "element_name": str(c.get("element") or "").strip(),
            "tribe_name": str(c.get("tribe") or "").strip(),
            "playstyle_name": str(c.get("playstyle") or "").strip(),
            "role_name": str(c.get("role") or "").strip(),
            "tier": int(c.get("tier_num", 0) or 0),
            "mana": int(c.get("cost", 0) or 0),
            "atk": int(c.get("atk", 0) or 0),
            "def": int(c.get("def", 0) or 0),
            "is_barrier": bool(c.get("is_barrier", False)),
            "is_evolving": bool(c.get("is_evolving", False)),
            "evo_cond": str(c.get("evo_cond") or "").strip(),
            "evo_target_s2": int(c.get("evo_target_s2", 0) or 0),
            "evo_target_s3": int(c.get("evo_target_s3", 0) or 0),
            "evo_desc": str(c.get("evo_desc") or "").strip(),
            "desc": str(c.get("desc") or c.get("description") or "").strip(),
            "evo_stages": evo_stages,
            "passives": passives,
            "actives": actives,
            "p_cnt": len(passives),
            "a_cnt": len(actives),
            "visual_family_id": int(c.get("visualFamilyId", 0) or 0),
            "visual_family": vf_en,
            "visual_family_ar": vf_ar,
            "win_path": str(c.get("win_path") or "").strip(),
            "ops": ops,
        })
    return out


def load_unity_engine_rules_text(cards: list[dict]) -> list[tuple[str, str]]:
    """Parses live gameplay constants directly from Unity C# (GameManager.cs, PlayerState.cs) & cards_10000.json."""
    import re

    def grab_int(path: str, pattern: str, default: int) -> int:
        if not os.path.isfile(path):
            return default
        try:
            txt = open(path, "r", encoding="utf-8", errors="ignore").read()
            m = re.search(pattern, txt)
            return int(m.group(1)) if m else default
        except Exception:
            return default

    max_hp = grab_int(UNITY_PLAYER_STATE_CS, r"public\s+int\s+maxHp\s*=\s*(\d+)", 400)
    aether_draw_cost = grab_int(UNITY_PLAYER_STATE_CS, r"AetherDrawCost\s*=\s*(\d+)", 2)
    max_hand = grab_int(UNITY_PLAYER_STATE_CS, r"DefaultMaxHandSize\s*=\s*(\d+)", 7)
    max_copies = grab_int(UNITY_PLAYER_STATE_CS, r"MaxCopiesPerCard\s*=\s*(\d+)", 2)
    board_slots = grab_int(UNITY_PLAYER_STATE_CS, r"laneLockedTurns\s*=\s*new\s+int\[(\d+)\]", 6)

    deck_size = grab_int(UNITY_GAME_MANAGER_CS, r"defaultDeckSize\s*=\s*(\d+)", 40)
    p1_hand = grab_int(UNITY_GAME_MANAGER_CS, r"firstPlayerOpeningHand\s*=\s*(\d+)", 5)
    p2_hand = grab_int(UNITY_GAME_MANAGER_CS, r"secondPlayerOpeningHand\s*=\s*(\d+)", 6)

    tot_cards = len(cards)
    reg_mons = [c for c in cards if c["type"] == "monster" and not c["is_barrier"] and not c["is_evolving"]]
    bars = [c for c in cards if c["type"] == "monster" and c["is_barrier"]]
    evos = [c for c in cards if c["type"] == "monster" and c["is_evolving"]]
    spells = [c for c in cards if c["type"] == "spell"]
    covs = [c for c in cards if c["type"] == "covenant"]
    leaders = [c for c in cards if c["type"] == "leader"]
    envs = [c for c in cards if c["type"] == "environment"]

    ab_mons = [c for c in reg_mons if any("stance" in str(a.get("kind", "")).lower() for a in c.get("actives", []))]
    ab_bars = [c for c in bars if any("stance" in str(a.get("kind", "")).lower() for a in c.get("actives", []))]
    siphon_evos = [c for c in evos if any(p.get("kind") == "blood_siphon" for p in c.get("passives", []))]

    sections: list[tuple[str, str]] = [
        ("1. أساسيات المباراة", "\n".join([
            f"1- دم القائد: {max_hp} نقطة.",
            f"2- حجم المجموعة: {deck_size} بطاقة لكل لاعب.",
            f"3- الحد الأقصى لتكرار نفس البطاقة في المجموعة: {max_copies} نسخة.",
            f"4- يد البداية: اللاعب الأول {p1_hand} بطاقات، والثاني {p2_hand} بطاقات.",
            f"5- الحد الأقصى لبطاقات اليد: {max_hand} بطاقات.",
            f"6- خانات ساحة المعركة: {board_slots} خانات لكل لاعب.",
            "7- المانا الأساسية: تزيد +1 كل دور بحد أقصى 10 مانا دائمة.",
            "8- التضحية والسحب الإضافي: تضحية واحدة في الدور لبناء مانا دائمة، وسحب إضافي واحد في الدور بتكلفة 2 مانا.",
            "9- دوار الاستدعاء: الوحش لا يهاجم في نفس دور نزوله إلا إذا امتلك سرعة فورية.",
            "10- خانات القائد والعهد والبيئة: لكل لاعب قائد واحد وعهد واحد نشط، وبيئة واحدة مشتركة بين اللاعبين (حتى مستوى 3).",
            "11- الموت المفاجئ: بدءاً من الجولة 41 يخسر كل قائد 100 نقطة حياة كل جولة لإنهاء المباراة.",
        ])),
        ("2. أعداد البطاقات (1,500 بطاقة)", "\n".join([
            f"1- وحوش عادية: {len(reg_mons)} بطاقة.",
            f"2- دروع وحواجز: {len(bars)} بطاقة.",
            f"3- وحوش متطورة: {len(evos)} بطاقة (تاير 1 إلى 4 فقط، تطور واحد كحد أقصى في الدور).",
            f"4- بطاقات السحر: {len(spells)} بطاقة.",
            f"5- بطاقات العهود: {len(covs)} بطاقة.",
            f"6- بطاقات القادة: {len(leaders)} بطاقة (تكلفة 1 مانا).",
            f"7- بطاقات البيئات: {len(envs)} بطاقات (تكلفة 1 مانا).",
            f"8- الموقف المخفي: {len(ab_mons)} وحش عادي (1 لكل تاير) و {len(ab_bars)} درع (تاير 3 و 5 و 7).",
            "9- القاعدة المقفولة: التاير يساوي سعر المانا دائماً (ممنوع تغيير المانا عند التوازن).",
        ])),
        ("3. القوانين العامة للعب والمجموعة والقادة والعهود والمقبرة", "\n".join([
            "1- ألوان الأرقام على البطاقة: أبيض (طبيعي مساوي للأساسي)، أحمر (متضرر أو مضَعَّف)، أخضر (واخد تقوية فوق الطبيعي وقابل للزيادة)، أزرق (وصل للحد الأقصى +100%).",
            "2- منع الإهدار الذكي: تُقفل المهارة تلقائياً لحماية اللاعب إذا لم تُحدث أي أثر (مثل: زيادة لوحش وصل +100%، شفاء مكتمل، استدعاء والساحة ممتلئة، تطهير بلا لعنات، سحب واليد ممتلئة).",
            "3- قانون الوسط الذهبي للقادة: القائد يدعم جيشك ومواردك (75% عشيرة + 25% فصيلة)، وأي تأثير عقابي على الخصم يرتبط بوجود وحوش عشيرتك في الساحة ولا يعمل بدونها.",
            "4- قاعدة عدم تضاعف ميزة القائد: التأثير التفاعلي أو العقابي ينفّذه القائد نفسه مرة واحدة عند تحقق الشرط، ولا يتضاعف بعدد وحوش الفصيلة.",
            "5- الحد الأقصى لقدرات الوحش (4 قدرات): مجموع الباسف والسكيل النشط لأي وحش لا يتجاوز 4 قدرات في كل المراحل، وممنوع تكرار نفس القدرة مرتين على نفس الوحش.",
            "6- قواعد الموقف المخفي (A/B): يُسلَّح أحد الخيارين سراً في دورك ويُقفل الزران لبقية نفس الدور؛ لو لم يتحقق الشرط يظل متسلّحاً للجولات القادمة مجاناً، ويمكن تبديله في جولة جديدة؛ وعند تحقق الشرط في دور الخصم ينكشف ويتفعّل مرة واحدة ثم يُستهلك.",
            "7- قانون منع نفي بطاقات المقبرة: ممنوع تماماً نفي أو حذف أي بطاقة من المقبرة؛ المقبرة سجل دائم طول المعركة.",
            "8- قانون شروط الاستدعاء والاسترجاع من المقبرة: أي بعث أو استرجاع من المقبرة يكون عبر الأنماط المعتمدة فقط (عشوائي، نوع محدد، أقوى وحش، أقوى وحش من العشيرة، أو من الفصيلة).",
            "9- قانون تكرار بعث الوحش من المقبرة: يجوز بعث نفس الوحش أكثر من مرة بشكل طبيعي طالما عاد للمقبرة مجدداً.",
            "10- قانون الدور والجولة: «الدور» هو دور لاعب واحد، أما «الجولة» فهي دورك + دور الخصم معاً (دوران).",
            "11- قانون العهد والقيد (1 قيد × 1 قانون): كل بطاقة عهد تفرض قيداً صريحاً مقابل قانون يكسر قواعد اللعبة لصالح أسلوبها، وتتدرج من تاير 1 حتى تاير 7 الحاسم.",
            "12- قانون ترقية العهد (بدون ضريبة دم): لا يمكنك استبدال عهدك النشط بعهد من نفس التاير أو أقل، لكن يمكنك دائماً ترقيته بوضع عهد من تاير أعلى فيدخل القديم المقبرة بدون ضريبة دم.",
            "13- قانون تقريب النسب المئوية: أي عملية حسابية تعتمد على نسبة مئوية (%) تُقرَّب دائماً إلى أقرب رقم صحيح (لا توجد كسور أبداً).",
            "14- قانون تطور الوحوش المتطورة (الاحتفاظ بالجروح والإضعافات): عند تطور الوحش من S1 إلى S2 (+50%) أو من S2 إلى S3 (+100%) يحتفظ بجروحه وإضعافاته كما هي ويكسب زيادة الهجوم والدفاع الجديدة فقط.",
            "15- ملاحظة: جميع القوانين الخاصة بالتأثيرات والحالات والنسب القتالية وترتيب حساب الضرر وحصانات الدروع وخريطة العناصر نُقلت بالكامل إلى تاب (التأثيرات ← ⚖️ 7. قوانين التأثيرات).",
        ])),
        ("4. البيئات العشر (1 مانا — مستويات 1 و 2 و 3)", "\n".join(
            f"{i}- {ELEM_AR_MAP[el]}: {ENV_AURA_AR[el].replace(' (Lv1/2/3)', '').replace(' (مستوى 1/2/3)', '')}" for i, el in enumerate(ELEMENTS_ORDER, 1)
        )),
    ]
    return sections


def load_tribe_subfactions(cards: list[dict] | None = None) -> dict[str, list[tuple[str, str]]]:
    """Loads the 8 visual sub-factions per Tribe directly from Unity's cards_10000.json."""
    res: dict[str, list[tuple[str, str]]] = {t[0]: [(f"فصيلة {i}", f"Sub {i}") for i in range(1, 9)] for t in TRIBES_ORDER}
    if not os.path.isfile(UNITY_CARDS_JSON):
        return res
    try:
        if cards is None:
            cards = load_unity_cards()
        by_tribe: dict[str, dict[str, tuple[int, str]]] = {t[0]: {} for t in TRIBES_ORDER}
        for c in cards:
            if c.get("type") != "monster" or c.get("is_barrier", False) or c.get("is_evolving", False) or int(c.get("id", 0)) > 1470:
                continue
            tr = c.get("tribe_name", "")
            vf_en = str(c.get("visual_family") or "").strip()
            vf_ar = str(c.get("visual_family_ar") or vf_en).strip()
            vf_id = int(c.get("visual_family_id") or 0)
            if tr in by_tribe and vf_en and vf_en not in by_tribe[tr]:
                by_tribe[tr][vf_en] = (vf_id, vf_ar)
        for t_key, _t_ar in TRIBES_ORDER:
            items = sorted(by_tribe[t_key].items(), key=lambda kv: (kv[1][0], kv[0]))
            subs = []
            for vf_en, (_vf_id, vf_ar) in items:
                subs.append((vf_ar or vf_en, vf_en))
            if subs:
                res[t_key] = subs
    except Exception:
        pass
    return res


def load_subfaction_examples() -> dict[str, dict[str, str]]:
    """Loads comprehensive monster examples & design notes per visual_family (EN) from كتالوج_هوية_العشائر.xlsx."""
    res: dict[str, dict[str, str]] = {}
    if not os.path.isfile(CLAN_CATALOG_XLSX):
        return res
    try:
        import openpyxl
        wb = openpyxl.load_workbook(CLAN_CATALOG_XLSX, read_only=True, data_only=True)
        for sheet_name in wb.sheetnames[1:]:
            ws = wb[sheet_name]
            for row in list(ws.iter_rows(values_only=True))[2:12]:
                if not row or len(row) < 4:
                    continue
                vf_en = str(row[2] or "").strip()
                if not vf_en:
                    continue
                res[vf_en] = {
                    "ar_full": str(row[1] or "").strip(),
                    "en_full": vf_en,
                    "examples": str(row[3] or "").strip(),
                    "roles": str(row[5] or "").strip() if len(row) > 5 else "",
                    "notes": str(row[6] or "").strip() if len(row) > 6 else "",
                }
        wb.close()
    except Exception:
        pass
    return res


def _create_balance_canvas(parent: tk.Widget, base_right: int, include_elem_status: bool = False) -> tuple[tk.Canvas, dict]:
    """Creates a lightweight right-aligned pure-Canvas 5-row grid of balance boxes with vertical scrollbar."""
    wrap = tk.Frame(parent, bg=BG_DARK)
    wrap.pack(fill=tk.BOTH, expand=True, padx=12, pady=(6, 10))
    cv = tk.Canvas(wrap, bg=BG_DARK, highlightthickness=0, bd=0)
    vsb = tk.Scrollbar(wrap, orient="vertical", command=cv.yview)
    cv.configure(yscrollcommand=vsb.set)
    cv.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    vsb.pack(side=tk.RIGHT, fill=tk.Y)

    gap = 6
    w_box, h_box = 108, 98
    right_edge = base_right
    state = {"offset_x": 0}

    def draw_box(x2: int, y1: int, title_txt: str, with_sub: bool = False) -> dict:
        x1 = x2 - w_box
        y2 = y1 + h_box
        cx = (x1 + x2) // 2
        rect = cv.create_rectangle(
            x1, y1, x2, y2,
            fill=OK_BG, outline=OK_FG, width=1, tags=("box_item",),
        )
        std_id = cv.create_text(
            x1 + 6, y1 + 4,
            text="0", fill=GOLD, font=("Segoe UI", 8, "bold"),
            anchor="nw", tags=("box_item",),
        )
        title_id = cv.create_text(
            cx, y1 + 23,
            text=title_txt, fill="#E2E8F0",
            font=("Segoe UI", 8, "bold"), anchor="center", tags=("box_item",),
        )
        count_y = y1 + (44 if with_sub else 48)
        count_id = cv.create_text(
            cx, count_y,
            text="0", fill=OK_FG, font=("Segoe UI", 12, "bold"),
            anchor="center", tags=("box_item",),
        )
        sub_id = None
        if with_sub:
            sub_id = cv.create_text(
                cx, y1 + 63,
                text="", fill="#CBD5E1", font=("Segoe UI", 8, "bold"),
                anchor="center", tags=("box_item",),
            )
        bw, bh = 36, 16
        by2 = y2 - 6
        by1 = by2 - bh
        badge_rect = cv.create_rectangle(
            cx - bw // 2, by1, cx + bw // 2, by2,
            fill=BADGE_OK_BG, outline="", tags=("box_item",),
        )
        badge_txt = cv.create_text(
            cx, (by1 + by2) // 2,
            text="OK", fill=OK_FG, font=("Segoe UI", 7, "bold"),
            anchor="center", tags=("box_item",),
        )
        return {
            "rect": rect,
            "std": std_id,
            "title": title_id,
            "count": count_id,
            "sub": sub_id,
            "badge_rect": badge_rect,
            "badge_txt": badge_txt,
        }

    boxes: dict = {
        "tiers": {},
        "roles": {},
        "skills": {},
        "ab_tiers": {},
        "bar_passives": {},
        "evo_tiers": {},
    }

    y = 10
    # Row 1: Monsters + Barriers + 7 Tiers (9 boxes)
    x = right_edge
    boxes["mon"] = draw_box(x, y, "إجمالي الوحوش" if include_elem_status else "عدد الوحوش"); x -= (w_box + gap)
    boxes["bar"] = draw_box(x, y, "إجمالي الحواجز" if include_elem_status else "عدد الحواجز"); x -= (w_box + gap)
    for t in range(1, 8):
        boxes["tiers"][t] = draw_box(x, y, f"تاير {t}", with_sub=True)
        x -= (w_box + gap)
    y += h_box + 12

    # Row 2: 5 Roles + A/B + Evolving (+ Elements Status on Summary)
    x = right_edge
    for r_key, r_ar in ROLE_DEFS:
        boxes["roles"][r_key] = draw_box(x, y, r_ar)
        x -= (w_box + gap)
    boxes["ab"] = draw_box(x, y, "خيار A/B", with_sub=True); x -= (w_box + gap)
    boxes["evo"] = draw_box(x, y, "الوحوش المتطورة", with_sub=True); x -= (w_box + gap)
    if include_elem_status:
        boxes["elem_status"] = draw_box(x, y, "توازن العناصر", with_sub=True)
    y += h_box + 12

    # Row 3: 9 Skill / Passive Combos + A/B Only (10 boxes)
    x = right_edge
    for sk_key, sk_ar in SKILL_COMBOS_ORDER:
        boxes["skills"][sk_key] = draw_box(x, y, sk_ar)
        x -= (w_box + gap)
    boxes["ab_only"] = draw_box(x, y, "A/B فقط", with_sub=True)
    y += h_box + 12

    # Row 4: A/B Breakdown by Tier (7 boxes) + Barriers 1P + A/B + A/B in T4/5/6 (9 boxes)
    x = right_edge
    for t in range(1, 8):
        boxes["ab_tiers"][t] = draw_box(x, y, f"A/B تاير {t}", with_sub=True)
        x -= (w_box + gap)
    boxes["ab_bar_1p"] = draw_box(x, y, "\u200f1 باسف + A/B درع", with_sub=True); x -= (w_box + gap)
    boxes["ab_t456"] = draw_box(x, y, "دروع A/B تاير 3/5/7", with_sub=True)
    y += h_box + 12

    # Row 5: Non-A/B Barriers Passive Counts (3 boxes)
    x = right_edge
    for bp_k, bp_ar in ((0, "\u200f0 باسف دروع"), (1, "\u200f1 باسف دروع"), (2, "\u200f2 باسف دروع")):
        boxes["bar_passives"][bp_k] = draw_box(x, y, bp_ar)
        x -= (w_box + gap)
    y += h_box + 12

    # Row 6: Evolving Monsters Breakdown by Tier (T1..T4)
    x = right_edge
    for et in range(1, 5):
        boxes["evo_tiers"][et] = draw_box(x, y, f"متطور تاير {et}")
        x -= (w_box + gap)

    # Tables 1-9 (Power Pyramid, Barriers, Combos, P/S %, Roles, A/B x Roles, Evolving, Role Fairness)
    boxes["mat"] = {}
    mw, mh, mg, tier_col_w = 114, 54, 6, 78
    def draw_m_cell(x2: int, y1: int, title_txt: str = "", w: int = mw, h: int = mh) -> dict:
        x1, y2 = x2 - w, y1 + h
        cx = (x1 + x2) // 2
        rect = cv.create_rectangle(x1, y1, x2, y2, fill=OK_BG, outline=OK_FG, width=1, tags=("box_item",))
        std_id = cv.create_text(x1 + 5, y1 + 3, text="0", fill=GOLD, font=("Segoe UI", 8, "bold"), anchor="nw", tags=("box_item",))
        count_id = cv.create_text(cx, y1 + 21, text="0", fill=OK_FG, font=("Segoe UI", 12, "bold"), anchor="center", tags=("box_item",))
        by2 = y2 - 4
        by1 = by2 - 14
        brect = cv.create_rectangle(cx - 17, by1, cx + 17, by2, fill=BADGE_OK_BG, outline="", tags=("box_item",))
        btxt = cv.create_text(cx, (by1 + by2) // 2, text="OK", fill=OK_FG, font=("Segoe UI", 7, "bold"), anchor="center", tags=("box_item",))
        return {"rect": rect, "std": std_id, "title": None, "count": count_id, "sub": None, "badge_rect": brect, "badge_txt": btxt}
    # Table 1 Header: Regular Monsters (73 abilities + 7 A/B = 80 per Element)
    my = y + h_box + 20
    cv.create_text(right_edge, my, text="\u200fجدول 1: هرم قدرات الوحوش العادية (73 بقدرات + 7 A/B لكل عنصر)", fill=GOLD, font=("Segoe UI", 10, "bold"), anchor="ne", tags=("box_item",))
    my += 24
    t1_cols = [
        ("c1", "1 قدرة (1P/1A)"),
        ("c2", "2 قدرة"),
        ("c3", "3 قدرات"),
        ("c4", "4 قدرات (القمة)"),
        ("ab", "وحش A/B"),
    ]
    rx = right_edge
    cv.create_text(rx - tier_col_w // 2, my + 10, text="التاير", fill="#94A3B8", font=("Segoe UI", 9, "bold"), anchor="center", tags=("box_item",))
    rx -= (tier_col_w + mg)
    for _ck, c_lbl in t1_cols:
        cv.create_text(rx - mw // 2, my + 10, text=c_lbl, fill="#E2E8F0", font=("Segoe UI", 8, "bold"), anchor="center", tags=("box_item",))
        rx -= (mw + mg)
    my += 24

    for t in range(1, 8):
        rx = right_edge
        cv.create_rectangle(rx - tier_col_w, my, rx, my + mh, fill=BG_PANEL, outline=BORDER_SUBTLE, width=1, tags=("box_item",))
        cv.create_text(rx - tier_col_w // 2, my + mh // 2, text=f"تاير {t}", fill=GOLD, font=("Segoe UI", 9, "bold"), anchor="center", tags=("box_item",))
        rx -= (tier_col_w + mg)
        for ck, _ in t1_cols:
            boxes["mat"][f"m_{t}_{ck}"] = draw_m_cell(rx, my)
            rx -= (mw + mg)
        my += mh + mg

    # Table 2 Header: Barriers (15) + Evolving (8) per Element
    my += 16
    cv.create_text(right_edge, my, text="\u200fجدول 2: توزيع الدروع (10 بـ 1 باسف + 2 بـ 2 باسف + 3 A/B) والوحوش المتطورة (8) لكل عنصر", fill=GOLD, font=("Segoe UI", 10, "bold"), anchor="ne", tags=("box_item",))
    my += 24
    t2_cols = [
        ("b1", "درع 1 باسف"),
        ("b2", "درع 2 باسف"),
        ("bab", "درع A/B"),
        ("evo", "وحش متطور"),
    ]
    rx = right_edge
    cv.create_text(rx - tier_col_w // 2, my + 10, text="التاير", fill="#94A3B8", font=("Segoe UI", 9, "bold"), anchor="center", tags=("box_item",))
    rx -= (tier_col_w + mg)
    for _ck, c_lbl in t2_cols:
        cv.create_text(rx - mw // 2, my + 10, text=c_lbl, fill="#E2E8F0", font=("Segoe UI", 8, "bold"), anchor="center", tags=("box_item",))
        rx -= (mw + mg)
    my += 24

    for t in range(1, 8):
        rx = right_edge
        cv.create_rectangle(rx - tier_col_w, my, rx, my + mh, fill=BG_PANEL, outline=BORDER_SUBTLE, width=1, tags=("box_item",))
        cv.create_text(rx - tier_col_w // 2, my + mh // 2, text=f"تاير {t}", fill=GOLD, font=("Segoe UI", 9, "bold"), anchor="center", tags=("box_item",))
        rx -= (tier_col_w + mg)
        for ck, _ in t2_cols:
            boxes["mat"][f"b_{t}_{ck}"] = draw_m_cell(rx, my)
            rx -= (mw + mg)
        my += mh + mg

    # Table 3: Passive/Skill combos per Tier (8 combos)
    my += 16
    cv.create_text(right_edge, my, text="\u200fجدول 3: توزيع الباسف والسكيل لكل نمط في كل تاير (73 وحش لكل عنصر)", fill=GOLD, font=("Segoe UI", 10, "bold"), anchor="ne", tags=("box_item",))
    my += 24
    t3_cols = [("1P", "1 باسف"), ("1A", "1 سكيل"), ("2P", "2 باسف"), ("1P+1A", "باسف + سكيل"), ("2A", "2 سكيل"), ("2P+1A", "2 باسف + سكيل"), ("1P+2A", "باسف + 2 سكيل"), ("2P+2A", "2 باسف + 2 سكيل")]
    rx = right_edge
    cv.create_text(rx - tier_col_w // 2, my + 10, text="التاير", fill="#94A3B8", font=("Segoe UI", 9, "bold"), anchor="center", tags=("box_item",))
    rx -= (tier_col_w + mg)
    for _ck, c_lbl in t3_cols:
        cv.create_text(rx - mw // 2, my + 10, text=c_lbl, fill="#E2E8F0", font=("Segoe UI", 8, "bold"), anchor="center", tags=("box_item",))
        rx -= (mw + mg)
    my += 24
    for t in range(1, 8):
        rx = right_edge
        cv.create_rectangle(rx - tier_col_w, my, rx, my + mh, fill=BG_PANEL, outline=BORDER_SUBTLE, width=1, tags=("box_item",))
        cv.create_text(rx - tier_col_w // 2, my + mh // 2, text=f"تاير {t}", fill=GOLD, font=("Segoe UI", 9, "bold"), anchor="center", tags=("box_item",))
        rx -= (tier_col_w + mg)
        for ck, _ in t3_cols:
            boxes["mat"][f"c_{t}_{ck}"] = draw_m_cell(rx, my)
            rx -= (mw + mg)
        my += mh + mg

    # Table 4: Passive vs Skill totals and shares per Tier (+ overall row)
    my += 16
    cv.create_text(right_edge, my, text="\u200fجدول 4: إجمالي القدرات ونسبة الباسف والسكيل (المجموع = 100%)", fill=GOLD, font=("Segoe UI", 10, "bold"), anchor="ne", tags=("box_item",))
    my += 24
    t4_cols = [("abil", "إجمالي القدرات"), ("pas", "عدد الباسف"), ("skl", "عدد السكيل"), ("ppct", "نسبة الباسف"), ("spct", "نسبة السكيل"), ("sumpct", "مجموع النسبتين")]
    rx = right_edge
    cv.create_text(rx - tier_col_w // 2, my + 10, text="التاير", fill="#94A3B8", font=("Segoe UI", 9, "bold"), anchor="center", tags=("box_item",))
    rx -= (tier_col_w + mg)
    for _ck, c_lbl in t4_cols:
        cv.create_text(rx - mw // 2, my + 10, text=c_lbl, fill="#E2E8F0", font=("Segoe UI", 8, "bold"), anchor="center", tags=("box_item",))
        rx -= (mw + mg)
    my += 24
    for t in list(range(1, 8)) + [0]:
        rx = right_edge
        cv.create_rectangle(rx - tier_col_w, my, rx, my + mh, fill=BG_PANEL, outline=BORDER_SUBTLE, width=1, tags=("box_item",))
        cv.create_text(rx - tier_col_w // 2, my + mh // 2, text=(f"تاير {t}" if t else "الإجمالي"), fill=GOLD, font=("Segoe UI", 9, "bold"), anchor="center", tags=("box_item",))
        rx -= (tier_col_w + mg)
        for ck, _ in t4_cols:
            boxes["mat"][f"q_{t}_{ck}"] = draw_m_cell(rx, my)
            rx -= (mw + mg)
        my += mh + mg

    # Table 5: Barriers - Passives vs A/B Stance totals and shares per Tier (+ overall row)
    my += 16
    cv.create_text(right_edge, my, text="\u200fجدول 5: الدروع — إجمالي القدرات ونسبة الباسف ونسبة A/B (15 درع لكل عنصر، المجموع = 100%)", fill=GOLD, font=("Segoe UI", 10, "bold"), anchor="ne", tags=("box_item",))
    my += 24
    t5_cols = [("abil", "إجمالي القدرات"), ("pas", "عدد الباسف"), ("ab", "عدد A/B"), ("ppct", "نسبة الباسف"), ("apct", "نسبة A/B"), ("sumpct", "مجموع النسبتين")]
    rx = right_edge
    cv.create_text(rx - tier_col_w // 2, my + 10, text="التاير", fill="#94A3B8", font=("Segoe UI", 9, "bold"), anchor="center", tags=("box_item",))
    rx -= (tier_col_w + mg)
    for _ck, c_lbl in t5_cols:
        cv.create_text(rx - mw // 2, my + 10, text=c_lbl, fill="#E2E8F0", font=("Segoe UI", 8, "bold"), anchor="center", tags=("box_item",))
        rx -= (mw + mg)
    my += 24
    for t in list(range(1, 8)) + [0]:
        rx = right_edge
        cv.create_rectangle(rx - tier_col_w, my, rx, my + mh, fill=BG_PANEL, outline=BORDER_SUBTLE, width=1, tags=("box_item",))
        cv.create_text(rx - tier_col_w // 2, my + mh // 2, text=(f"تاير {t}" if t else "الإجمالي"), fill=GOLD, font=("Segoe UI", 9, "bold"), anchor="center", tags=("box_item",))
        rx -= (tier_col_w + mg)
        for ck, _ in t5_cols:
            boxes["mat"][f"r_{t}_{ck}"] = draw_m_cell(rx, my)
            rx -= (mw + mg)
        my += mh + mg

    # Table 6: Tier (1..7 + Total) x Roles (5 Roles) — Count, Percentage, and Exact Standard
    my += 16
    cv.create_text(right_edge, my, text="\u200fجدول 6: تقاطع التايرات مع الأدوار (7 تايرات × 5 أدوار — العدد والمعيار لكل عنصر)", fill=GOLD, font=("Segoe UI", 10, "bold"), anchor="ne", tags=("box_item",))
    my += 24
    rx = right_edge
    cv.create_text(rx - tier_col_w // 2, my + 10, text="التاير", fill="#94A3B8", font=("Segoe UI", 9, "bold"), anchor="center", tags=("box_item",))
    rx -= (tier_col_w + mg)
    for _rk, r_ar in ROLE_DEFS:
        cv.create_text(rx - mw // 2, my + 10, text=r_ar, fill="#E2E8F0", font=("Segoe UI", 8, "bold"), anchor="center", tags=("box_item",))
        rx -= (mw + mg)
    my += 24
    for t in list(range(1, 8)) + [0]:
        rx = right_edge
        cv.create_rectangle(rx - tier_col_w, my, rx, my + mh, fill=BG_PANEL, outline=BORDER_SUBTLE, width=1, tags=("box_item",))
        cv.create_text(rx - tier_col_w // 2, my + mh // 2, text=(f"تاير {t}" if t else "الإجمالي"), fill=GOLD, font=("Segoe UI", 9, "bold"), anchor="center", tags=("box_item",))
        rx -= (tier_col_w + mg)
        for rk, _ in ROLE_DEFS:
            boxes["mat"][f"rl_{t}_{rk}"] = draw_m_cell(rx, my)
            rx -= (mw + mg)
        my += mh + mg

    # Table 7: A/B Regular Monsters (7 per Element) x 5 Roles
    my += 16
    cv.create_text(right_edge, my, text="\u200fجدول 7: تقاطع وحوش A/B مع الأدوار (7 وحوش A/B لكل عنصر: 2 مهاجم / 2 مدافع / 1 دعم / 1 مغتال / 1 معطّل)", fill=GOLD, font=("Segoe UI", 10, "bold"), anchor="ne", tags=("box_item",))
    my += 24
    rx = right_edge
    cv.create_text(rx - tier_col_w // 2, my + 10, text="الفئة", fill="#94A3B8", font=("Segoe UI", 9, "bold"), anchor="center", tags=("box_item",))
    rx -= (tier_col_w + mg)
    for _rk, r_ar in ROLE_DEFS:
        cv.create_text(rx - mw // 2, my + 10, text=r_ar, fill="#E2E8F0", font=("Segoe UI", 8, "bold"), anchor="center", tags=("box_item",))
        rx -= (mw + mg)
    my += 24
    rx = right_edge
    cv.create_rectangle(rx - tier_col_w, my, rx, my + mh, fill=BG_PANEL, outline=BORDER_SUBTLE, width=1, tags=("box_item",))
    cv.create_text(rx - tier_col_w // 2, my + mh // 2, text="وحوش A/B", fill=GOLD, font=("Segoe UI", 9, "bold"), anchor="center", tags=("box_item",))
    rx -= (tier_col_w + mg)
    for rk, _ in ROLE_DEFS:
        boxes["mat"][f"abr_{rk}"] = draw_m_cell(rx, my)
        rx -= (mw + mg)
    my += mh + mg

    # Table 8: Evolving Monsters (8 per Element) Tier (T1..T4 + Total) x 6 Patterns + Avg Abilities + Passive/Skill %
    my += 16
    cv.create_text(right_edge, my, text="\u200fجدول 8: قدرات الوحوش المتطورة (8 لكل عنصر — 60% باسف / 40% سكيل — تاير 1..4 × 6 أنماط + النسب)", fill=GOLD, font=("Segoe UI", 10, "bold"), anchor="ne", tags=("box_item",))
    my += 24
    evo_cols = [
        ("1P", "1 باسف"),
        ("1A", "1 سكيل"),
        ("2P", "2 باسف"),
        ("1P+1A", "باسف + سكيل"),
        ("2P+1A", "2 باسف + سكيل"),
        ("1P+2A", "باسف + 2 سكيل"),
        ("avg", "متوسط القدرات"),
        ("pct", "باسف / سكيل"),
    ]
    rx = right_edge
    cv.create_text(rx - tier_col_w // 2, my + 10, text="التاير", fill="#94A3B8", font=("Segoe UI", 9, "bold"), anchor="center", tags=("box_item",))
    rx -= (tier_col_w + mg)
    for _ek, e_lbl in evo_cols:
        cv.create_text(rx - mw // 2, my + 10, text=e_lbl, fill="#E2E8F0", font=("Segoe UI", 8, "bold"), anchor="center", tags=("box_item",))
        rx -= (mw + mg)
    my += 24
    for et in [1, 2, 3, 4, 0]:
        rx = right_edge
        cv.create_rectangle(rx - tier_col_w, my, rx, my + mh, fill=BG_PANEL, outline=BORDER_SUBTLE, width=1, tags=("box_item",))
        cv.create_text(rx - tier_col_w // 2, my + mh // 2, text=(f"تاير {et}" if et else "الإجمالي"), fill=GOLD, font=("Segoe UI", 9, "bold"), anchor="center", tags=("box_item",))
        rx -= (tier_col_w + mg)
        for ek, _ in evo_cols:
            boxes["mat"][f"ev_{et}_{ek}"] = draw_m_cell(rx, my)
            rx -= (mw + mg)
        my += mh + mg

    # Table 9: Role (5 Roles) x Ability Counts (1..4) + Avg Abilities + Passive/Skill %
    my += 16
    cv.create_text(right_edge, my, text="\u200fجدول 9: عدالة القدرات بين الأدوار (5 أدوار × عدد القدرات + المتوسط + نسبة باسف/سكيل)", fill=GOLD, font=("Segoe UI", 10, "bold"), anchor="ne", tags=("box_item",))
    my += 24
    t9_cols = [
        ("c1", "1 قدرة"),
        ("c2", "2 قدرة"),
        ("c3", "3 قدرات"),
        ("c4", "4 قدرات"),
        ("avg", "متوسط القدرات"),
        ("pct", "باسف / سكيل"),
    ]
    rx = right_edge
    cv.create_text(rx - tier_col_w // 2, my + 10, text="الدور", fill="#94A3B8", font=("Segoe UI", 9, "bold"), anchor="center", tags=("box_item",))
    rx -= (tier_col_w + mg)
    for _ck, c_lbl in t9_cols:
        cv.create_text(rx - mw // 2, my + 10, text=c_lbl, fill="#E2E8F0", font=("Segoe UI", 8, "bold"), anchor="center", tags=("box_item",))
        rx -= (mw + mg)
    my += 24
    for rk, r_ar in ROLE_DEFS:
        rx = right_edge
        cv.create_rectangle(rx - tier_col_w, my, rx, my + mh, fill=BG_PANEL, outline=BORDER_SUBTLE, width=1, tags=("box_item",))
        cv.create_text(rx - tier_col_w // 2, my + mh // 2, text=r_ar, fill=GOLD, font=("Segoe UI", 9, "bold"), anchor="center", tags=("box_item",))
        rx -= (tier_col_w + mg)
        for ck, _ in t9_cols:
            boxes["mat"][f"ra_{rk}_{ck}"] = draw_m_cell(rx, my)
            rx -= (mw + mg)
        my += mh + mg

    # Table 10: Regular A/B Monsters (70 total / 7 per Element) x 10 Playstyles
    my += 18
    cv.create_text(right_edge, my, text="\u200fجدول 10: تقاطع وحوش A/B القتالية (70 بطاقة / 7 لكل عنصر) مع الأساليب الـ 10", fill=GOLD, font=("Segoe UI", 10, "bold"), anchor="ne", tags=("box_item",))
    my += 24
    pw10 = 96
    rx = right_edge
    cv.create_text(rx - tier_col_w // 2, my + 10, text="الفئة", fill="#94A3B8", font=("Segoe UI", 9, "bold"), anchor="center", tags=("box_item",))
    rx -= (tier_col_w + mg)
    for _pk, p_ar in PLAYSTYLES_ORDER:
        cv.create_text(rx - pw10 // 2, my + 10, text=p_ar, fill="#E2E8F0", font=("Segoe UI", 7, "bold"), anchor="center", tags=("box_item",))
        rx -= (pw10 + mg)
    my += 24
    rx = right_edge
    cv.create_rectangle(rx - tier_col_w, my, rx, my + mh, fill=BG_PANEL, outline=BORDER_SUBTLE, width=1, tags=("box_item",))
    cv.create_text(rx - tier_col_w // 2, my + mh // 2, text="وحوش A/B", fill=GOLD, font=("Segoe UI", 8, "bold"), anchor="center", tags=("box_item",))
    rx -= (tier_col_w + mg)
    for pk, _ in PLAYSTYLES_ORDER:
        boxes["mat"][f"abps_reg_{pk}"] = draw_m_cell(rx, my, w=pw10)
        rx -= (pw10 + mg)
    my += mh + mg

    # Table 11: Barrier A/B Cards (30 total / 3 per Element) x 10 Playstyles
    my += 18
    cv.create_text(right_edge, my, text="\u200fجدول 11: تقاطع دروع/حواجز A/B (30 بطاقة / 3 لكل عنصر) مع الأساليب الـ 10", fill=GOLD, font=("Segoe UI", 10, "bold"), anchor="ne", tags=("box_item",))
    my += 24
    rx = right_edge
    cv.create_text(rx - tier_col_w // 2, my + 10, text="الفئة", fill="#94A3B8", font=("Segoe UI", 9, "bold"), anchor="center", tags=("box_item",))
    rx -= (tier_col_w + mg)
    for _pk, p_ar in PLAYSTYLES_ORDER:
        cv.create_text(rx - pw10 // 2, my + 10, text=p_ar, fill="#E2E8F0", font=("Segoe UI", 7, "bold"), anchor="center", tags=("box_item",))
        rx -= (pw10 + mg)
    my += 24
    rx = right_edge
    cv.create_rectangle(rx - tier_col_w, my, rx, my + mh, fill=BG_PANEL, outline=BORDER_SUBTLE, width=1, tags=("box_item",))
    cv.create_text(rx - tier_col_w // 2, my + mh // 2, text="دروع A/B", fill=GOLD, font=("Segoe UI", 8, "bold"), anchor="center", tags=("box_item",))
    rx -= (tier_col_w + mg)
    for pk, _ in PLAYSTYLES_ORDER:
        boxes["mat"][f"abps_bar_{pk}"] = draw_m_cell(rx, my, w=pw10)
        rx -= (pw10 + mg)
    my += mh + mg

    # Table 12: Evolving Monsters (80 total / 8 per Element) x 10 Playstyles
    my += 18
    cv.create_text(right_edge, my, text="\u200fجدول 12: تقاطع الوحوش المتطورة (80 بطاقة / 8 لكل عنصر) مع الأساليب الـ 10", fill=GOLD, font=("Segoe UI", 10, "bold"), anchor="ne", tags=("box_item",))
    my += 24
    rx = right_edge
    cv.create_text(rx - tier_col_w // 2, my + 10, text="الفئة", fill="#94A3B8", font=("Segoe UI", 9, "bold"), anchor="center", tags=("box_item",))
    rx -= (tier_col_w + mg)
    for _pk, p_ar in PLAYSTYLES_ORDER:
        cv.create_text(rx - pw10 // 2, my + 10, text=p_ar, fill="#E2E8F0", font=("Segoe UI", 7, "bold"), anchor="center", tags=("box_item",))
        rx -= (pw10 + mg)
    my += 24
    rx = right_edge
    cv.create_rectangle(rx - tier_col_w, my, rx, my + mh, fill=BG_PANEL, outline=BORDER_SUBTLE, width=1, tags=("box_item",))
    cv.create_text(rx - tier_col_w // 2, my + mh // 2, text="متطورة", fill=GOLD, font=("Segoe UI", 9, "bold"), anchor="center", tags=("box_item",))
    rx -= (tier_col_w + mg)
    for pk, _ in PLAYSTYLES_ORDER:
        boxes["mat"][f"evps_{pk}"] = draw_m_cell(rx, my, w=pw10)
        rx -= (pw10 + mg)
    my += mh + mg

    content_h = my + 20
    cv.configure(scrollregion=(0, 0, base_right + 12, content_h))

    def on_resize(evt) -> None:
        new_off = max(0, evt.width - 10 - base_right)
        dx = new_off - state["offset_x"]
        if dx:
            cv.move("box_item", dx, 0)
            state["offset_x"] = new_off
            cv.configure(scrollregion=(0, 0, max(evt.width, base_right + 12), content_h))

    cv.bind("<Configure>", on_resize)
    return cv, boxes


def _apply_box_state(cv: tk.Canvas, w: dict, ok: bool, val_text: str, std_text: str, sub_text: str | None = None) -> None:
    bg = OK_BG if ok else FAIL_BG
    fg = OK_FG if ok else FAIL_FG
    bdg_bg = BADGE_OK_BG if ok else BADGE_FAIL_BG
    cv.itemconfig(w["rect"], fill=bg, outline=fg)
    cv.itemconfig(w["std"], text=std_text, fill=GOLD if ok else FAIL_FG)
    cv.itemconfig(w["count"], text=val_text, fill=fg)
    if w["sub"] is not None and sub_text is not None:
        cv.itemconfig(w["sub"], text=sub_text)
    cv.itemconfig(w["badge_rect"], fill=bdg_bg)
    cv.itemconfig(w["badge_txt"], text="OK" if ok else "FAIL", fill=fg)


def _render_snapshot(cv: tk.Canvas, boxes: dict, snap: dict) -> None:
    _apply_box_state(cv, boxes["mon"], *snap["mon"])
    _apply_box_state(cv, boxes["bar"], *snap["bar"])
    for t in range(1, 8):
        _apply_box_state(cv, boxes["tiers"][t], *snap["tiers"][t])
    for rk, args in snap["roles"].items():
        _apply_box_state(cv, boxes["roles"][rk], *args)
    _apply_box_state(cv, boxes["ab"], *snap["ab"])
    _apply_box_state(cv, boxes["evo"], *snap["evo"])
    if "elem_status" in boxes and "elem_status" in snap:
        _apply_box_state(cv, boxes["elem_status"], *snap["elem_status"])
    for sk, args in snap["skills"].items():
        _apply_box_state(cv, boxes["skills"][sk], *args)
    _apply_box_state(cv, boxes["ab_only"], *snap["ab_only"])
    for t in range(1, 8):
        _apply_box_state(cv, boxes["ab_tiers"][t], *snap["ab_tiers"][t])
    _apply_box_state(cv, boxes["ab_bar_1p"], *snap["ab_bar_1p"])
    _apply_box_state(cv, boxes["ab_t456"], *snap["ab_t456"])
    for bp_k, args in snap["bar_passives"].items():
        _apply_box_state(cv, boxes["bar_passives"][bp_k], *args)
    if "evo_tiers" in boxes and "evo_tiers" in snap:
        for et in range(1, 5):
            _apply_box_state(cv, boxes["evo_tiers"][et], *snap["evo_tiers"][et])
    if "mat" in boxes and "mat" in snap:
        for bk, args in snap["mat"].items():
            if bk in boxes["mat"]:
                _apply_box_state(cv, boxes["mat"][bk], *args)


class CardBalanceStudioApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Deck of Veils — فحص توازن محرك اللعبة")
        self.root.geometry("1200x790")
        try:
            self.root.state("zoomed")
        except Exception:
            pass
        self.root.configure(bg=BG_DARK)

        self._code_path = os.path.abspath(__file__)
        self._code_mtime = os.path.getmtime(self._code_path) if os.path.isfile(self._code_path) else 0.0
        self._watch_files = [
            self._code_path,
            os.path.join(DOCS_DIR, "engine_duplicates_analyzer.py"),
            os.path.join(os.path.dirname(DOCS_DIR), "Arena_Lab_V2", "tabs", "arabic_glossary.py"),
        ]
        self._watch_mtimes = {
            p: (os.path.getmtime(p) if os.path.isfile(p) else 0.0) for p in self._watch_files
        }

        self.active_main_tab: str = "elements"
        self.active_elem_idx: int = 0
        self.active_tribe_idx: int = 0
        self.active_spell_ps_idx: int = 0
        self.active_cov_ps_idx: int = 0
        self.main_tab_buttons: dict[str, tk.Button] = {}
        self.main_tab_frames: dict[str, tk.Frame] = {}
        self.tab_buttons: list[tk.Button] = []
        self.tribe_tab_buttons: list[tk.Button] = []
        self.spell_ps_buttons: list[tk.Button] = []
        self.cov_ps_buttons: list[tk.Button] = []
        self.elem_ok_map: dict[str, bool] = {e: True for e in ELEMENTS_ORDER}
        self.tribe_ok_map: dict[str, bool] = {t[0]: True for t in TRIBES_ORDER}
        self.spell_ps_ok_map: dict[str, bool] = {p[0]: True for p in PLAYSTYLES_ORDER}
        self.cov_ps_ok_map: dict[str, bool] = {p[0]: True for p in PLAYSTYLES_ORDER}
        self.other_ok_map: dict[str, bool] = {"overview": True, "spells": True, "covenants": True, "leaders": True, "environments": True, "win_paths": True, "stats_eval": True, "evolving": True}
        self.matrix_ok_map: dict[str, bool] = {e: True for e in ELEMENTS_ORDER}
        self.matrix_snapshots: dict[str, dict] = {}
        self.elem_snapshots: dict[str, dict] = {}
        self.tribe_snapshots: dict[str, dict] = {}
        self.spell_ps_snapshots: dict[str, dict] = {}
        self.cov_ps_snapshots: dict[str, dict] = {}
        self.subfactions_map: dict[str, list[tuple[str, str]]] = load_tribe_subfactions()
        self._examples_cache: dict[str, dict[str, str]] | None = None
        self._examples_popup: tk.Toplevel | None = None
        self.summary_snapshot: dict = {}
        self._base_right: int = 1154

        self._build_ui()
        self.refresh_from_engine()
        self._restore_tab_from_args()
        if getattr(self, "_saved_last_tab", None) == "ability_tuning" and "--tab" not in sys.argv:
            self.active_main_tab = "ability_tuning"
        self._tuning_loading_state = False
        self.select_main_tab(self.active_main_tab)
        self.select_elem_tab(self.active_elem_idx)
        self.select_tribe_tab(self.active_tribe_idx)
        self.select_spell_ps_tab(self.active_spell_ps_idx)
        self.select_cov_ps_tab(self.active_cov_ps_idx)

    def _build_ui(self) -> None:
        hdr = tk.Frame(self.root, bg=BG_PANEL, height=52, highlightbackground=BORDER_SUBTLE, highlightthickness=1)
        hdr.pack(fill=tk.X, padx=10, pady=(10, 6))
        hdr.pack_propagate(False)

        tk.Label(
            hdr, text="فحص محرك Unity (cards_10000.json)",
            bg=BG_PANEL, fg=GOLD, font=("Segoe UI", 11, "bold"),
        ).pack(side=tk.LEFT, padx=14)

        self.status_lbl = tk.Label(hdr, text="", bg=BG_PANEL, fg="#94A3B8", font=("Segoe UI", 9))
        self.status_lbl.pack(side=tk.LEFT, padx=8)

        self.refresh_btn = tk.Button(
            hdr, text="🔄 تحديث", command=self.on_refresh_click,
            bg="#2563EB", fg="white", font=("Segoe UI", 10, "bold"), relief=tk.FLAT, padx=14, pady=5, cursor="hand2",
        )
        self.refresh_btn.pack(side=tk.RIGHT, padx=12)

        # Big Top-Level Main Tab Bar (RTL: الملخص | العناصر | العشائر)
        main_bar = tk.Frame(self.root, bg=BG_DARK)
        main_bar.pack(fill=tk.X, padx=12, pady=(2, 6))

        for m_key, m_ar in MAIN_TABS:
            btn = tk.Button(
                main_bar,
                text=m_ar,
                command=lambda k=m_key: self.select_main_tab(k),
                bg=BG_PANEL,
                fg="#E2E8F0",
                activebackground="#1E293B",
                activeforeground="#FFFFFF",
                font=("Segoe UI", 9, "bold"),
                relief=tk.FLAT,
                bd=0,
                padx=7,
                pady=7,
                cursor="hand2",
            )
            btn.pack(side=tk.RIGHT, padx=2)
            self.main_tab_buttons[m_key] = btn

        self.body_container = tk.Frame(self.root, bg=BG_DARK)
        self.body_container.pack(fill=tk.BOTH, expand=True)

        # 1. Elements Main Tab (contains the 10 Element sub-tabs + Element Canvas)
        fr_elements = tk.Frame(self.body_container, bg=BG_DARK)
        elem_tab_bar = tk.Frame(fr_elements, bg=BG_DARK)
        elem_tab_bar.pack(fill=tk.X, padx=12, pady=(2, 4))

        for idx, elem in enumerate(ELEMENTS_ORDER):
            btn = tk.Button(
                elem_tab_bar,
                text=f"{elem} OK",
                command=lambda i=idx: self.select_elem_tab(i),
                bg=OK_BG,
                fg=OK_FG,
                activebackground=BADGE_OK_BG,
                activeforeground="#FFFFFF",
                font=("Segoe UI", 9, "bold"),
                relief=tk.FLAT,
                bd=0,
                padx=8,
                pady=7,
                cursor="hand2",
            )
            btn.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=2)
            self.tab_buttons.append(btn)

        self.elem_canvas, self.elem_boxes = _create_balance_canvas(fr_elements, self._base_right, include_elem_status=False)
        self.main_tab_frames["elements"] = fr_elements

        # 3. Tribes Main Tab (10 Tribe sub-tabs + Tribe Canvas)
        fr_tribes = tk.Frame(self.body_container, bg=BG_DARK)
        tribe_tab_bar = tk.Frame(fr_tribes, bg=BG_DARK)
        tribe_tab_bar.pack(fill=tk.X, padx=12, pady=(2, 4))

        for idx, (_t_key, t_ar) in enumerate(TRIBES_ORDER):
            btn = tk.Button(
                tribe_tab_bar,
                text=f"{t_ar} OK",
                command=lambda i=idx: self.select_tribe_tab(i),
                bg=OK_BG,
                fg=OK_FG,
                activebackground=BADGE_OK_BG,
                activeforeground="#FFFFFF",
                font=("Segoe UI", 9, "bold"),
                relief=tk.FLAT,
                bd=0,
                padx=6,
                pady=7,
                cursor="hand2",
            )
            btn.pack(side=tk.RIGHT, fill=tk.X, expand=True, padx=2)
            self.tribe_tab_buttons.append(btn)

        t_wrap = tk.Frame(fr_tribes, bg=BG_DARK)
        t_wrap.pack(fill=tk.BOTH, expand=True, padx=12, pady=(6, 10))
        self.tribe_canvas = tk.Canvas(t_wrap, bg=BG_DARK, highlightthickness=0, bd=0)
        t_vsb = tk.Scrollbar(t_wrap, orient="vertical", command=self.tribe_canvas.yview)
        self.tribe_canvas.configure(yscrollcommand=t_vsb.set)
        self.tribe_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        t_vsb.pack(side=tk.RIGHT, fill=tk.Y)
        t_cv = self.tribe_canvas
        t_state = {"offset_x": 0}
        w_box, h_box, gap = 108, 98, 6

        def draw_t_box(x2: int, y1: int, title_txt: str, w: int = 108, h: int = 98, with_sub: bool = False) -> dict:
            x1, y2 = x2 - w, y1 + h
            cx = (x1 + x2) // 2
            rect = t_cv.create_rectangle(x1, y1, x2, y2, fill=OK_BG, outline=OK_FG, width=1, tags=("box_item",))
            std_id = t_cv.create_text(x1 + 6, y1 + 4, text="0", fill=GOLD, font=("Segoe UI", 8, "bold"), anchor="nw", tags=("box_item",))
            t_pad = 28 if h >= 110 else 23
            c_pad = (60 if with_sub else 56) if h >= 110 else (44 if with_sub else 48)
            s_pad = 80 if h >= 110 else 63
            title_id = t_cv.create_text(cx, y1 + t_pad, text=title_txt, fill="#E2E8F0", font=("Segoe UI", 7 if h >= 110 else 8, "bold"), anchor="center", width=w - 10, justify=tk.CENTER, tags=("box_item",))
            count_id = t_cv.create_text(cx, y1 + c_pad, text="0", fill=OK_FG, font=("Segoe UI", 12, "bold"), anchor="center", tags=("box_item",))
            sub_id = t_cv.create_text(cx, y1 + s_pad, text="", fill="#CBD5E1", font=("Segoe UI", 8, "bold"), anchor="center", tags=("box_item",)) if with_sub else None
            by2 = y2 - 6
            by1 = by2 - 16
            brect = t_cv.create_rectangle(cx - 18, by1, cx + 18, by2, fill=BADGE_OK_BG, outline="", tags=("box_item",))
            btxt = t_cv.create_text(cx, (by1 + by2) // 2, text="OK", fill=OK_FG, font=("Segoe UI", 7, "bold"), anchor="center", tags=("box_item",))
            return {"rect": rect, "std": std_id, "title": title_id, "count": count_id, "sub": sub_id, "badge_rect": brect, "badge_txt": btxt}

        # Row 1: Monsters + Evolving Monsters + Tribe A/B + Evolving Tiers (T1..T4) (7 boxes)
        tx = self._base_right
        self.tribe_mon_box = draw_t_box(tx, 10, "عدد الوحوش"); tx -= (w_box + gap)
        self.tribe_evo_box = draw_t_box(tx, 10, "الوحوش المتطورة", with_sub=True); tx -= (w_box + gap)
        self.tribe_ab_box = draw_t_box(tx, 10, "خيار A/B", with_sub=True); tx -= (w_box + gap)
        self.tribe_evo_tier_boxes: dict[int, dict] = {}
        for et in range(1, 5):
            self.tribe_evo_tier_boxes[et] = draw_t_box(tx, 10, f"متطور تاير {et}")
            tx -= (w_box + gap)

        # Row 2: 8 Visual Sub-Factions of the active Tribe (full untruncated names)
        tx = self._base_right
        sub_w = 132
        sub_h = 118
        sub_y = 10 + h_box + 12
        self.tribe_sub_boxes: list[dict] = []
        for i in range(8):
            self.tribe_sub_boxes.append(draw_t_box(tx, sub_y, f"فصيلة {i + 1}", w=sub_w, h=sub_h, with_sub=True))
            tx -= (sub_w + gap)

        # Row 3: 7 Tiers for the active Tribe
        y_t3 = sub_y + sub_h + 12
        tx = self._base_right
        self.tribe_tier_boxes: dict[int, dict] = {}
        for t in range(1, 8):
            self.tribe_tier_boxes[t] = draw_t_box(tx, y_t3, f"تاير {t}")
            tx -= (w_box + gap)

        # Row 4: 5 Roles for the active Tribe
        y_t4 = y_t3 + h_box + 10
        tx = self._base_right
        self.tribe_role_boxes: dict[str, dict] = {}
        for r_key, r_ar in ROLE_DEFS:
            self.tribe_role_boxes[r_key] = draw_t_box(tx, y_t4, r_ar)
            tx -= (w_box + gap)

        # Row 5: 9 Skill / Passive Combos for the active Tribe
        y_t5 = y_t4 + h_box + 10
        tx = self._base_right
        self.tribe_skill_boxes: dict[tuple[int, int], dict] = {}
        for sk_key, sk_ar in SKILL_COMBOS_ORDER:
            self.tribe_skill_boxes[sk_key] = draw_t_box(tx, y_t5, sk_ar)
            tx -= (w_box + gap)

        # Row 6: A/B Breakdown by Tier (T1..T7 — 1 per Tier)
        y_t6 = y_t5 + h_box + 10
        tx = self._base_right
        self.tribe_ab_tier_boxes: dict[int, dict] = {}
        for abt in range(1, 8):
            self.tribe_ab_tier_boxes[abt] = draw_t_box(tx, y_t6, f"A/B تاير {abt}")
            tx -= (w_box + gap)

        # Tribe Cross-Tables (Table A: Tier x Role + Table B: Tier x Ability Counts)
        self.tribe_mat_boxes: dict[str, dict] = {}
        tmw, tmh, tmg, ttw = 114, 54, 6, 78

        def draw_tm_cell(x2: int, y1: int) -> dict:
            x1, y2 = x2 - tmw, y1 + tmh
            cx = (x1 + x2) // 2
            rect = t_cv.create_rectangle(x1, y1, x2, y2, fill=OK_BG, outline=OK_FG, width=1, tags=("box_item",))
            std_id = t_cv.create_text(x1 + 5, y1 + 3, text="0", fill=GOLD, font=("Segoe UI", 8, "bold"), anchor="nw", tags=("box_item",))
            cnt_id = t_cv.create_text(cx, y1 + 21, text="0", fill=OK_FG, font=("Segoe UI", 12, "bold"), anchor="center", tags=("box_item",))
            by2 = y2 - 4; by1 = by2 - 14
            brect = t_cv.create_rectangle(cx - 17, by1, cx + 17, by2, fill=BADGE_OK_BG, outline="", tags=("box_item",))
            btxt = t_cv.create_text(cx, (by1 + by2) // 2, text="OK", fill=OK_FG, font=("Segoe UI", 7, "bold"), anchor="center", tags=("box_item",))
            return {"rect": rect, "std": std_id, "title": None, "count": cnt_id, "sub": None, "badge_rect": brect, "badge_txt": btxt}

        ty_m = y_t6 + h_box + 18
        t_cv.create_text(self._base_right, ty_m, text="\u200fجدول 1: تقاطع العشيرة × التاير × الدور (7 تايرات × 5 أدوار)", fill=GOLD, font=("Segoe UI", 10, "bold"), anchor="ne", tags=("box_item",))
        ty_m += 24
        rx = self._base_right
        t_cv.create_text(rx - ttw // 2, ty_m + 10, text="التاير", fill="#94A3B8", font=("Segoe UI", 9, "bold"), anchor="center", tags=("box_item",))
        rx -= (ttw + tmg)
        for _rk, r_ar in ROLE_DEFS:
            t_cv.create_text(rx - tmw // 2, ty_m + 10, text=r_ar, fill="#E2E8F0", font=("Segoe UI", 8, "bold"), anchor="center", tags=("box_item",))
            rx -= (tmw + tmg)
        ty_m += 24
        for t in list(range(1, 8)) + [0]:
            rx = self._base_right
            t_cv.create_rectangle(rx - ttw, ty_m, rx, ty_m + tmh, fill=BG_PANEL, outline=BORDER_SUBTLE, width=1, tags=("box_item",))
            t_cv.create_text(rx - ttw // 2, ty_m + tmh // 2, text=(f"تاير {t}" if t else "الإجمالي"), fill=GOLD, font=("Segoe UI", 9, "bold"), anchor="center", tags=("box_item",))
            rx -= (ttw + tmg)
            for rk, _ in ROLE_DEFS:
                self.tribe_mat_boxes[f"dr_{t}_{rk}"] = draw_tm_cell(rx, ty_m)
                rx -= (tmw + tmg)
            ty_m += tmh + tmg

        ty_m += 16
        t_cv.create_text(self._base_right, ty_m, text="\u200fجدول 2: تقاطع العشيرة × التاير × هرم القدرات (73 بقدرات + 7 A/B)", fill=GOLD, font=("Segoe UI", 10, "bold"), anchor="ne", tags=("box_item",))
        ty_m += 24
        dt2_cols = [("c1", "1 قدرة"), ("c2", "2 قدرة"), ("c3", "3 قدرات"), ("c4", "4 قدرات"), ("ab", "وحش A/B")]
        rx = self._base_right
        t_cv.create_text(rx - ttw // 2, ty_m + 10, text="التاير", fill="#94A3B8", font=("Segoe UI", 9, "bold"), anchor="center", tags=("box_item",))
        rx -= (ttw + tmg)
        for _ck, c_lbl in dt2_cols:
            t_cv.create_text(rx - tmw // 2, ty_m + 10, text=c_lbl, fill="#E2E8F0", font=("Segoe UI", 8, "bold"), anchor="center", tags=("box_item",))
            rx -= (tmw + tmg)
        ty_m += 24
        for t in list(range(1, 8)) + [0]:
            rx = self._base_right
            t_cv.create_rectangle(rx - ttw, ty_m, rx, ty_m + tmh, fill=BG_PANEL, outline=BORDER_SUBTLE, width=1, tags=("box_item",))
            t_cv.create_text(rx - ttw // 2, ty_m + tmh // 2, text=(f"تاير {t}" if t else "الإجمالي"), fill=GOLD, font=("Segoe UI", 9, "bold"), anchor="center", tags=("box_item",))
            rx -= (ttw + tmg)
            for ck, _ in dt2_cols:
                self.tribe_mat_boxes[f"da_{t}_{ck}"] = draw_tm_cell(rx, ty_m)
                rx -= (tmw + tmg)
            ty_m += tmh + tmg

        t_content_h = ty_m + 20
        t_cv.configure(scrollregion=(0, 0, self._base_right + 12, t_content_h))

        def on_tribe_resize(evt) -> None:
            new_off = max(0, evt.width - 10 - self._base_right)
            dx = new_off - t_state["offset_x"]
            if dx:
                t_cv.move("box_item", dx, 0)
                t_state["offset_x"] = new_off
                t_cv.configure(scrollregion=(0, 0, max(evt.width, self._base_right + 12), t_content_h))

        t_cv.bind("<Configure>", on_tribe_resize)
        self.main_tab_frames["tribes"] = fr_tribes

        def build_rows_tab(tab_key: str, rows_spec: list[list[tuple[str, str, bool]]]) -> tuple[tk.Canvas, dict[str, dict]]:
            fr = tk.Frame(self.body_container, bg=BG_DARK)
            wrap = tk.Frame(fr, bg=BG_DARK)
            wrap.pack(fill=tk.BOTH, expand=True, padx=12, pady=(6, 10))
            cv = tk.Canvas(wrap, bg=BG_DARK, highlightthickness=0, bd=0)
            vsb = tk.Scrollbar(wrap, orient="vertical", command=cv.yview)
            cv.configure(yscrollcommand=vsb.set)
            cv.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
            vsb.pack(side=tk.RIGHT, fill=tk.Y)

            st = {"offset_x": 0}
            wb, hb, gp = 108, 98, 6
            box_map: dict[str, dict] = {}
            yy = 10
            for row_items in rows_spec:
                xx = self._base_right
                for b_key, b_title, with_sub in row_items:
                    x1, y2 = xx - wb, yy + hb
                    cx = (x1 + xx) // 2
                    rect = cv.create_rectangle(x1, yy, xx, y2, fill=OK_BG, outline=OK_FG, width=1, tags=("box_item",))
                    std_id = cv.create_text(x1 + 6, yy + 4, text="0", fill=GOLD, font=("Segoe UI", 8, "bold"), anchor="nw", tags=("box_item",))
                    title_id = cv.create_text(cx, yy + 23, text=b_title, fill="#E2E8F0", font=("Segoe UI", 8, "bold"), anchor="center", tags=("box_item",))
                    count_id = cv.create_text(cx, yy + (44 if with_sub else 48), text="0", fill=OK_FG, font=("Segoe UI", 12, "bold"), anchor="center", tags=("box_item",))
                    sub_id = cv.create_text(cx, yy + 63, text="", fill="#CBD5E1", font=("Segoe UI", 8, "bold"), anchor="center", tags=("box_item",)) if with_sub else None
                    by2 = y2 - 6
                    by1 = by2 - 16
                    brect = cv.create_rectangle(cx - 18, by1, cx + 18, by2, fill=BADGE_OK_BG, outline="", tags=("box_item",))
                    btxt = cv.create_text(cx, (by1 + by2) // 2, text="OK", fill=OK_FG, font=("Segoe UI", 7, "bold"), anchor="center", tags=("box_item",))
                    box_map[b_key] = {
                        "rect": rect, "std": std_id, "title": title_id, "count": count_id,
                        "sub": sub_id, "badge_rect": brect, "badge_txt": btxt,
                    }
                    xx -= (wb + gp)
                yy += hb + 12

            ch = yy + 10
            cv.configure(scrollregion=(0, 0, self._base_right + 12, ch))

            def on_r(evt, c_ref=cv, s_ref=st, h_ref=ch) -> None:
                new_off = max(0, evt.width - 10 - self._base_right)
                dx = new_off - s_ref["offset_x"]
                if dx:
                    c_ref.move("box_item", dx, 0)
                    s_ref["offset_x"] = new_off
                    c_ref.configure(scrollregion=(0, 0, max(evt.width, self._base_right + 12), h_ref))

            cv.bind("<Configure>", on_r)
            self.main_tab_frames[tab_key] = fr
            return cv, box_map

        # 3. Spells Main Tab (10 Playstyle sub-tabs + Per-Playstyle Tiers Row + Global Tiers Row)
        fr_spells = tk.Frame(self.body_container, bg=BG_DARK)
        sp_bar = tk.Frame(fr_spells, bg=BG_DARK)
        sp_bar.pack(fill=tk.X, padx=12, pady=(2, 4))
        for idx, (_pk, p_ar) in enumerate(PLAYSTYLES_ORDER):
            btn = tk.Button(
                sp_bar,
                text=f"{p_ar} OK",
                command=lambda i=idx: self.select_spell_ps_tab(i),
                bg=OK_BG, fg=OK_FG, activebackground=BADGE_OK_BG, activeforeground="#FFFFFF",
                font=("Segoe UI", 9, "bold"), relief=tk.FLAT, bd=0, padx=6, pady=7, cursor="hand2",
            )
            btn.pack(side=tk.RIGHT, fill=tk.X, expand=True, padx=2)
            self.spell_ps_buttons.append(btn)

        sp_wrap = tk.Frame(fr_spells, bg=BG_DARK)
        sp_wrap.pack(fill=tk.BOTH, expand=True, padx=12, pady=(6, 10))
        self.spells_canvas = tk.Canvas(sp_wrap, bg=BG_DARK, highlightthickness=0, bd=0)
        sp_vsb = tk.Scrollbar(sp_wrap, orient="vertical", command=self.spells_canvas.yview)
        self.spells_canvas.configure(yscrollcommand=sp_vsb.set)
        self.spells_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sp_vsb.pack(side=tk.RIGHT, fill=tk.Y)

        sp_cv = self.spells_canvas
        sp_st = {"offset_x": 0}
        self.spells_boxes: dict[str, dict] = {}
        sp_rows_spec = [
            [("ps_total", "عدد بطاقات الأسلوب", False)] + [(f"ps_t_{t}", f"تاير {t}", False) for t in range(1, 8)],
            [(f"g_t_{t}", f"إجمالي تاير {t}", False) for t in range(1, 8)],
            [(f"pst_{pk}", f"تايرات {p_ar}", True) for pk, p_ar in PLAYSTYLES_ORDER],
        ]
        yy = 10
        for r_idx, r_items in enumerate(sp_rows_spec):
            cur_h = 114 if r_idx == 2 else h_box
            xx = self._base_right
            for b_key, b_title, with_sub in r_items:
                x1, y2 = xx - w_box, yy + cur_h
                cx = (x1 + xx) // 2
                rect = sp_cv.create_rectangle(x1, yy, xx, y2, fill=OK_BG, outline=OK_FG, width=1, tags=("box_item",))
                std_id = sp_cv.create_text(x1 + 6, yy + 4, text="0", fill=GOLD, font=("Segoe UI", 8, "bold"), anchor="nw", tags=("box_item",))
                title_id = sp_cv.create_text(cx, yy + 22, text=b_title, fill="#E2E8F0", font=("Segoe UI", 8, "bold"), anchor="center", tags=("box_item",))
                count_id = sp_cv.create_text(cx, yy + (42 if with_sub else 48), text="0", fill=OK_FG, font=("Segoe UI", 12, "bold"), anchor="center", tags=("box_item",))
                sub_y = yy + (70 if r_idx == 2 else 63)
                sub_font = ("Segoe UI", 7, "bold") if r_idx == 2 else ("Segoe UI", 8, "bold")
                sub_id = sp_cv.create_text(cx, sub_y, text="", fill="#CBD5E1", font=sub_font, anchor="center", justify=tk.CENTER, tags=("box_item",)) if with_sub else None
                by2 = y2 - 6
                by1 = by2 - 16
                brect = sp_cv.create_rectangle(cx - 18, by1, cx + 18, by2, fill=BADGE_OK_BG, outline="", tags=("box_item",))
                btxt = sp_cv.create_text(cx, (by1 + by2) // 2, text="OK", fill=OK_FG, font=("Segoe UI", 7, "bold"), anchor="center", tags=("box_item",))
                self.spells_boxes[b_key] = {
                    "rect": rect, "std": std_id, "title": title_id, "count": count_id,
                    "sub": sub_id, "badge_rect": brect, "badge_txt": btxt,
                }
                xx -= (w_box + gap)
            yy += cur_h + 14

        sp_ch = yy + 10
        sp_cv.configure(scrollregion=(0, 0, self._base_right + 12, sp_ch))

        def on_sp_resize(evt) -> None:
            new_off = max(0, evt.width - 10 - self._base_right)
            dx = new_off - sp_st["offset_x"]
            if dx:
                sp_cv.move("box_item", dx, 0)
                sp_st["offset_x"] = new_off
                sp_cv.configure(scrollregion=(0, 0, max(evt.width, self._base_right + 12), sp_ch))

        sp_cv.bind("<Configure>", on_sp_resize)
        self.main_tab_frames["spells"] = fr_spells

        # 4. Covenants Main Tab (10 Playstyle sub-tabs + Mana/Tier parity + Forensic Audit)
        fr_covs = tk.Frame(self.body_container, bg=BG_DARK)
        cv_bar = tk.Frame(fr_covs, bg=BG_DARK)
        cv_bar.pack(fill=tk.X, padx=12, pady=(2, 4))
        for idx, (_pk, p_ar) in enumerate(PLAYSTYLES_ORDER):
            btn = tk.Button(
                cv_bar,
                text=f"{p_ar} OK",
                command=lambda i=idx: self.select_cov_ps_tab(i),
                bg=OK_BG, fg=OK_FG, activebackground=BADGE_OK_BG, activeforeground="#FFFFFF",
                font=("Segoe UI", 9, "bold"), relief=tk.FLAT, bd=0, padx=6, pady=7, cursor="hand2",
            )
            btn.pack(side=tk.RIGHT, fill=tk.X, expand=True, padx=2)
            self.cov_ps_buttons.append(btn)

        cv_wrap = tk.Frame(fr_covs, bg=BG_DARK)
        cv_wrap.pack(fill=tk.BOTH, expand=True, padx=12, pady=(6, 10))
        self.covenants_canvas = tk.Canvas(cv_wrap, bg=BG_DARK, highlightthickness=0, bd=0)
        cv_vsb = tk.Scrollbar(cv_wrap, orient="vertical", command=self.covenants_canvas.yview)
        self.covenants_canvas.configure(yscrollcommand=cv_vsb.set)
        self.covenants_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        cv_vsb.pack(side=tk.RIGHT, fill=tk.Y)

        c_cv = self.covenants_canvas
        c_st = {"offset_x": 0}
        self.covenants_boxes: dict[str, dict] = {}
        cov_rows_spec = [
            [(f"g_t_{t}", f"إجمالي تاير {t}", True) for t in range(1, 8)],
            [(f"ps_{pk}", p_ar, False) for pk, p_ar in PLAYSTYLES_ORDER],
            [(f"pst_{pk}", f"تايرات {p_ar}", True) for pk, p_ar in PLAYSTYLES_ORDER],
        ]
        yy = 10
        for r_idx, r_items in enumerate(cov_rows_spec):
            cur_h = 114 if r_idx == 2 else h_box
            xx = self._base_right
            for b_key, b_title, with_sub in r_items:
                x1, y2 = xx - w_box, yy + cur_h
                cx = (x1 + xx) // 2
                rect = c_cv.create_rectangle(x1, yy, xx, y2, fill=OK_BG, outline=OK_FG, width=1, tags=("box_item",))
                std_id = c_cv.create_text(x1 + 6, yy + 4, text="0", fill=GOLD, font=("Segoe UI", 8, "bold"), anchor="nw", tags=("box_item",))
                title_id = c_cv.create_text(cx, yy + 22, text=b_title, fill="#E2E8F0", font=("Segoe UI", 8, "bold"), anchor="center", tags=("box_item",))
                count_id = c_cv.create_text(cx, yy + (42 if with_sub else 48), text="0", fill=OK_FG, font=("Segoe UI", 12, "bold"), anchor="center", tags=("box_item",))
                sub_y = yy + (70 if r_idx == 2 else 63)
                sub_font = ("Segoe UI", 7, "bold") if r_idx == 2 else ("Segoe UI", 8, "bold")
                sub_id = c_cv.create_text(cx, sub_y, text="", fill="#CBD5E1", font=sub_font, anchor="center", justify=tk.CENTER, tags=("box_item",)) if with_sub else None
                by2 = y2 - 6
                by1 = by2 - 16
                brect = c_cv.create_rectangle(cx - 18, by1, cx + 18, by2, fill=BADGE_OK_BG, outline="", tags=("box_item",))
                btxt = c_cv.create_text(cx, (by1 + by2) // 2, text="OK", fill=OK_FG, font=("Segoe UI", 7, "bold"), anchor="center", tags=("box_item",))
                self.covenants_boxes[b_key] = {
                    "rect": rect, "std": std_id, "title": title_id, "count": count_id,
                    "sub": sub_id, "badge_rect": brect, "badge_txt": btxt,
                }
                xx -= (w_box + gap)
            yy += cur_h + 14

        cv_ch = yy + 10
        c_cv.configure(scrollregion=(0, 0, self._base_right + 12, cv_ch))

        def on_cv_resize(evt) -> None:
            new_off = max(0, evt.width - 10 - self._base_right)
            dx = new_off - c_st["offset_x"]
            if dx:
                c_cv.move("box_item", dx, 0)
                c_st["offset_x"] = new_off
                c_cv.configure(scrollregion=(0, 0, max(evt.width, self._base_right + 12), cv_ch))

        c_cv.bind("<Configure>", on_cv_resize)
        self.main_tab_frames["covenants"] = fr_covs

        # 5. Leaders Main Tab (60 cards)
        self.leaders_canvas, self.leaders_boxes = build_rows_tab("leaders", [
            [
                ("total", "إجمالي القادة", False),
                ("ld_m1", "مانا القادة 1", False),
                ("ld_m2", "مانا القادة 2", True),
                ("ld_dup", "فصائل القادة (80)", True),
            ],
            [(f"tr_{tk_}", t_ar, False) for tk_, t_ar in TRIBES_ORDER],
            [(f"ps_{pk}", p_ar, False) for pk, p_ar in PLAYSTYLES_ORDER],
        ])

        # 6. Environments Main Tab (10 cards — total lives in Catalog Overview)
        self.envs_canvas, self.envs_boxes = build_rows_tab("environments", [
            [(f"el_{el}", ELEM_AR_MAP[el], True) for el in ELEMENTS_ORDER],
        ])

        # 6c. Element vs Tribe (10 x 10 = 100 Intersections) Discussion Matrix Tab
        fr_evt = tk.Frame(self.body_container, bg=BG_DARK)
        evt_wrap = tk.Frame(fr_evt, bg=BG_DARK)
        evt_wrap.pack(fill=tk.BOTH, expand=True, padx=12, pady=(6, 10))
        self.evt_canvas = tk.Canvas(evt_wrap, bg=BG_DARK, highlightthickness=0, bd=0)
        evt_vsb = tk.Scrollbar(evt_wrap, orient="vertical", command=self.evt_canvas.yview)
        self.evt_canvas.configure(yscrollcommand=evt_vsb.set)
        self.evt_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        evt_vsb.pack(side=tk.RIGHT, fill=tk.Y)

        e_cv = self.evt_canvas
        e_st = {"offset_x": 0}
        self.evt_boxes: dict[tuple[str, str], dict] = {}
        ew, eh, eg, erw = 96, 54, 5, 90
        ey = 10
        e_cv.create_text(self._base_right, ey, text="\u200fجدول العنصر ضد العشيرة (10 عناصر × 10 عشائر = 100 تقاطع — اضغط على أي مربع لعرض التسليكة البصرية المعتمدة)", fill=GOLD, font=("Segoe UI", 10, "bold"), anchor="ne", tags=("box_item",))
        ey += 26
        rx = self._base_right
        e_cv.create_text(rx - erw // 2, ey + 10, text="العشيرة \\ العنصر", fill="#94A3B8", font=("Segoe UI", 8, "bold"), anchor="center", tags=("box_item",))
        rx -= (erw + eg)
        for el in ELEMENTS_ORDER:
            e_cv.create_text(rx - ew // 2, ey + 10, text=ELEM_AR_MAP[el], fill="#E2E8F0", font=("Segoe UI", 8, "bold"), anchor="center", tags=("box_item",))
            rx -= (ew + eg)
        ey += 24
        for tk_, t_ar in TRIBES_ORDER:
            rx = self._base_right
            e_cv.create_rectangle(rx - erw, ey, rx, ey + eh, fill=BG_PANEL, outline=BORDER_SUBTLE, width=1, tags=("box_item",))
            e_cv.create_text(rx - erw // 2, ey + eh // 2, text=t_ar, fill=GOLD, font=("Segoe UI", 9, "bold"), anchor="center", tags=("box_item",))
            rx -= (erw + eg)
            for el in ELEMENTS_ORDER:
                x1, y2 = rx - ew, ey + eh
                cx = (x1 + rx) // 2
                evt_tag = f"evtcell_{tk_}_{el}"
                rect = e_cv.create_rectangle(x1, ey, rx, y2, fill=OK_BG, outline=OK_FG, width=1, tags=("box_item", evt_tag))
                std_id = e_cv.create_text(x1 + 5, ey + 3, text="8", fill=GOLD, font=("Segoe UI", 7, "bold"), anchor="nw", tags=("box_item", evt_tag))
                cnt_id = e_cv.create_text(cx, ey + 20, text="0", fill=OK_FG, font=("Segoe UI", 11, "bold"), anchor="center", tags=("box_item", evt_tag))
                sub_id = e_cv.create_text(cx, ey + 39, text="", fill="#CBD5E1", font=("Segoe UI", 7, "bold"), anchor="center", tags=("box_item", evt_tag))
                e_cv.tag_bind(evt_tag, "<Button-1>", lambda _e, t_k=tk_, el_k=el: self._open_evt_cell_popup(t_k, el_k))
                self.evt_boxes[(tk_, el)] = {"rect": rect, "std": std_id, "title": None, "count": cnt_id, "sub": sub_id, "badge_rect": None, "badge_txt": None}
                rx -= (ew + eg)
            ey += eh + eg
        # Table 2 on Main Distribution Tab: 80 Leaders (10 Tribes x 10 Playstyles — 7-to-3 Sub-Faction First)
        ey += 20
        e_cv.create_text(self._base_right, ey, text="\u200fجدول 2: توزيع الـ 80 قائد (7 أساليب/عشيرة + استبعاد 3 + توقيع ×2 واحد — اضغط على أي مربع لعرض أمثلة الفصيلة الكاملة من الإكسل)", fill=GOLD, font=("Segoe UI", 10, "bold"), anchor="ne", tags=("box_item",))
        ey += 26
        rx = self._base_right
        e_cv.create_text(rx - erw // 2, ey + 10, text="العشيرة \\ الأسلوب", fill="#94A3B8", font=("Segoe UI", 8, "bold"), anchor="center", tags=("box_item",))
        rx -= (erw + eg)
        for _pk, p_ar in PLAYSTYLES_ORDER:
            e_cv.create_text(rx - ew // 2, ey + 10, text=p_ar, fill="#E2E8F0", font=("Segoe UI", 7, "bold"), anchor="center", tags=("box_item",))
            rx -= (ew + eg)
        ey += 24
        self.ld_mat_boxes: dict[tuple[str, str], dict] = {}
        self._ld_cell_details: dict[tuple[str, str], list[tuple[str, str]]] = {}
        eh_ld = 102
        for tk_, t_ar in TRIBES_ORDER:
            rx = self._base_right
            e_cv.create_rectangle(rx - erw, ey, rx, ey + eh_ld, fill=BG_PANEL, outline=BORDER_SUBTLE, width=1, tags=("box_item",))
            e_cv.create_text(rx - erw // 2, ey + eh_ld // 2, text=t_ar, fill=GOLD, font=("Segoe UI", 9, "bold"), anchor="center", tags=("box_item",))
            rx -= (erw + eg)
            for pk, _ in PLAYSTYLES_ORDER:
                x1, y2 = rx - ew, ey + eh_ld
                cx = (x1 + rx) // 2
                cell_tag = f"ldcell_{tk_}_{pk}"
                rect = e_cv.create_rectangle(x1, ey, rx, y2, fill=OK_BG, outline=OK_FG, width=1, tags=("box_item", cell_tag))
                std_id = e_cv.create_text(x1 + 5, ey + 3, text="0", fill=GOLD, font=("Segoe UI", 7, "bold"), anchor="nw", tags=("box_item", cell_tag))
                cnt_id = e_cv.create_text(cx, ey + 15, text="0", fill=OK_FG, font=("Segoe UI", 11, "bold"), anchor="center", tags=("box_item", cell_tag))
                sub_id = e_cv.create_text(cx, ey + 55, text="", fill="#E2E8F0", font=("Segoe UI", 6, "bold"), anchor="center", width=ew - 6, justify=tk.CENTER, tags=("box_item", cell_tag))
                by2 = y2 - 3; by1 = by2 - 12
                brect = e_cv.create_rectangle(cx - 16, by1, cx + 16, by2, fill=BADGE_OK_BG, outline="", tags=("box_item", cell_tag))
                btxt = e_cv.create_text(cx, (by1 + by2) // 2, text="OK", fill=OK_FG, font=("Segoe UI", 6, "bold"), anchor="center", tags=("box_item", cell_tag))
                e_cv.tag_bind(cell_tag, "<Button-1>", lambda _e, t_k=tk_, p_k=pk: self._open_leader_cell_popup(t_k, p_k))
                self.ld_mat_boxes[(tk_, pk)] = {"rect": rect, "std": std_id, "title": None, "count": cnt_id, "sub": sub_id, "badge_rect": brect, "badge_txt": btxt}
                rx -= (ew + eg)
            ey += eh_ld + eg
        e_ch = ey + 20
        e_cv.configure(scrollregion=(0, 0, self._base_right + 12, e_ch))

        def on_evt_resize(evt) -> None:
            new_off = max(0, evt.width - 10 - self._base_right)
            dx_off = new_off - e_st["offset_x"]
            if dx_off:
                e_cv.move("box_item", dx_off, 0)
                e_st["offset_x"] = new_off
                e_cv.configure(scrollregion=(0, 0, max(evt.width, self._base_right + 12), e_ch))

        e_cv.bind("<Configure>", on_evt_resize)
        self.main_tab_frames["el_vs_tr"] = fr_evt

        # 6d. Catalog Overview Main Tab (All Global Totals + Structural Integrity)
        self.overview_canvas, self.overview_boxes = build_rows_tab("overview", [
            [
                ("tot_all", "إجمالي البطاقات", False),
                ("tot_reg", "الوحوش العادية", False),
                ("tot_bar", "الحواجز والدروع", False),
                ("tot_evo", "الوحوش المتطورة", False),
                ("tot_sp", "بطاقات السحر", False),
                ("tot_cov", "بطاقات العهود", False),
                ("tot_ld", "القادة", False),
                ("tot_env", "البيئات", False),
            ],
            [
                ("tot_ab", "إجمالي A/B", True),
                ("tm_all", "تطابق تاير=مانا", True),
                ("el_tr", "عنصر × عشيرة", True),
                ("sf_el", "فصيلة × عنصر", True),
                ("evo_et", "متطور عنصر×عشيرة", True),
                ("mon_ps", "أساليب الوحوش", True),
            ],
        ])

        # 7. Game Rules Main Tab (Two Side-by-Side Columns — 1 Rule Per Line)
        fr_rules = tk.Frame(self.body_container, bg=BG_DARK)
        r_grid = tk.Frame(fr_rules, bg=BG_DARK)
        r_grid.pack(fill=tk.BOTH, expand=True, padx=14, pady=(8, 12))
        r_grid.columnconfigure(0, weight=1)
        r_grid.columnconfigure(1, weight=1)
        r_grid.rowconfigure(0, weight=1)

        def _mk_rules_col(col_idx: int) -> tk.Text:
            col_fr = tk.Frame(r_grid, bg=BG_DARK)
            col_fr.grid(row=0, column=col_idx, sticky="nsew", padx=6)
            txt = tk.Text(
                col_fr, bg=BG_PANEL, fg="#F1F5F9", font=("Segoe UI", 10),
                wrap=tk.WORD, relief=tk.FLAT, padx=16, pady=12,
                highlightbackground=BORDER_SUBTLE, highlightthickness=1,
                spacing1=3, spacing3=5,
            )
            vsb = tk.Scrollbar(col_fr, orient="vertical", command=txt.yview)
            txt.configure(yscrollcommand=vsb.set)
            txt.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
            vsb.pack(side=tk.RIGHT, fill=tk.Y)
            txt.tag_configure("hdr", foreground=GOLD, font=("Segoe UI", 11, "bold"), justify="right", spacing1=8, spacing3=4)
            txt.tag_configure("body", foreground="#E2E8F0", font=("Segoe UI", 10), justify="right", lmargin1=8, rmargin=8)
            return txt

        self.rules_text_left  = _mk_rules_col(0)
        self.rules_text_right = _mk_rules_col(1)
        self.rules_text = self.rules_text_right  # backward-compat alias
        self.main_tab_frames["rules"] = fr_rules

        # 8. Duplicates Audit Main Tab (Engine-Op Two-Branch Analyzer)
        fr_dups = tk.Frame(self.body_container, bg=BG_DARK)
        self._dup_data: dict = {"exact": [], "effect": [], "family": [], "self_dups": []}
        self._dup_branch = "exact"
        self._dup_cat = "all"
        self._dup_only_dups = tk.BooleanVar(value=True)
        self._dup_approved_only = tk.BooleanVar(value=True)
        self._dup_search_var = tk.StringVar(value="")
        self._dup_displayed_rows: list[dict] = []

        # Branch Switcher Row (Branch 1: Exact vs Branch 2: Same Key vs Branch 3: Cross-Category Family)
        dup_top = tk.Frame(fr_dups, bg=BG_DARK)
        dup_top.pack(fill=tk.X, padx=14, pady=(8, 4))
        self.dup_branch_btns: dict[str, tk.Button] = {}
        for b_key, b_lbl in [
            ("exact",  "الفرع 1: تطابق بالملّي حتى الرقم"),
            ("effect", "الفرع 2: نفس الميكانيك بأرقام مختلفة"),
            ("family", "الفرع 3: تكرار العائلة الشامل (قادة + عهود + سحر + وحوش)"),
        ]:
            btn = tk.Button(
                dup_top, text=f"\u200f{b_lbl}",
                command=lambda k=b_key: self._set_dup_branch(k),
                font=("Segoe UI", 9, "bold"), relief=tk.FLAT, cursor="hand2",
                padx=14, pady=6, bd=1, highlightthickness=1,
            )
            btn.pack(side=tk.RIGHT, padx=(6, 0))
            self.dup_branch_btns[b_key] = btn

        # Category Filter + Search Row
        dup_flt = tk.Frame(fr_dups, bg=BG_DARK)
        dup_flt.pack(fill=tk.X, padx=14, pady=(2, 6))
        self.dup_cat_btns: dict[str, tk.Button] = {}
        for c_key, c_lbl in [
            ("all", "الكل"),
            ("active", "سكيلات الوحوش"),
            ("passive", "باسف الوحوش"),
            ("spell", "السحر"),
            ("covenant", "العهود"),
            ("leader", "القادة"),
            ("ready_zero", "جاهز بالمحرك (0)"),
        ]:
            cbtn = tk.Button(
                dup_flt, text=c_lbl,
                command=lambda k=c_key: self._set_dup_cat(k),
                font=("Segoe UI", 8, "bold"), relief=tk.FLAT, cursor="hand2",
                padx=10, pady=4, bd=1, highlightthickness=1,
            )
            cbtn.pack(side=tk.RIGHT, padx=(4, 0))
            self.dup_cat_btns[c_key] = cbtn

        tk.Checkbutton(
            dup_flt, text="\u200fالمكرر فقط (>1)", variable=self._dup_only_dups,
            command=self._render_duplicates_table,
            bg=BG_DARK, fg="#E2E8F0", selectcolor=BG_PANEL, activebackground=BG_DARK,
            activeforeground=GOLD, font=("Segoe UI", 8, "bold"),
        ).pack(side=tk.RIGHT, padx=(10, 4))

        tk.Checkbutton(
            dup_flt, text="\u200f✅ المعتمدة فقط (موافق)", variable=self._dup_approved_only,
            command=self._refresh_approved_duplicates,
            bg=BG_DARK, fg=OK_FG, selectcolor=BG_PANEL, activebackground=BG_DARK,
            activeforeground=GOLD, font=("Segoe UI", 8, "bold"),
        ).pack(side=tk.RIGHT, padx=(6, 4))

        tk.Label(dup_flt, text="بحث:", bg=BG_DARK, fg="#94A3B8", font=("Segoe UI", 8, "bold")).pack(side=tk.LEFT, padx=(0, 4))
        dup_ent = tk.Entry(
            dup_flt, textvariable=self._dup_search_var, width=26,
            bg=BG_PANEL, fg="#F8FAFC", insertbackground=GOLD,
            relief=tk.FLAT, highlightbackground=BORDER_SUBTLE, highlightthickness=1,
            font=("Segoe UI", 9),
        )
        dup_ent.pack(side=tk.LEFT)
        self._dup_search_var.trace_add("write", lambda *_: self._render_duplicates_table())

        # KPI Summary Strip
        self.dup_kpi_lbl = tk.Label(
            fr_dups, text="", bg=BG_PANEL, fg=GOLD,
            font=("Segoe UI", 9, "bold"), anchor="e", justify=tk.RIGHT, padx=14, pady=6,
            highlightbackground=BORDER_SUBTLE, highlightthickness=1,
        )
        self.dup_kpi_lbl.pack(fill=tk.X, padx=14, pady=(0, 6))

        # Treeview Table (Dark theme)
        dup_tbl_wrap = tk.Frame(fr_dups, bg=BG_DARK)
        dup_tbl_wrap.pack(fill=tk.BOTH, expand=True, padx=14, pady=(0, 10))
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure(
            "Dup.Treeview",
            background=BG_PANEL, foreground="#F1F5F9", fieldbackground=BG_PANEL,
            rowheight=26, font=("Segoe UI", 9), bordercolor=BORDER_SUBTLE,
        )
        style.configure(
            "Dup.Treeview.Heading",
            background="#1E293B", foreground=GOLD, font=("Segoe UI", 9, "bold"), relief="flat",
        )
        style.map("Dup.Treeview", background=[("selected", "#2563EB")], foreground=[("selected", "#FFFFFF")])

        cols = ("detail", "op", "ar", "cat", "count")
        self.dup_tree = ttk.Treeview(dup_tbl_wrap, columns=cols, show="headings", style="Dup.Treeview")
        self.dup_tree.heading("count",  text="التكرار")
        self.dup_tree.heading("cat",    text="الفئة")
        self.dup_tree.heading("ar",     text="التأثير (عربي)")
        self.dup_tree.heading("op",     text="كود المحرك (Engine Op)")
        self.dup_tree.heading("detail", text="التفاصيل / الأرقام والصيغ (اضغط مرتين لعرض البطاقات)")
        self.dup_tree.column("count",  width=72,  anchor=tk.CENTER, stretch=False)
        self.dup_tree.column("cat",    width=95,  anchor=tk.CENTER, stretch=False)
        self.dup_tree.column("ar",     width=250, anchor=tk.E,      stretch=False)
        self.dup_tree.column("op",     width=200, anchor=tk.CENTER, stretch=False)
        self.dup_tree.column("detail", width=460, anchor=tk.E,      stretch=True)

        self.dup_tree.tag_configure("high", background="#451A1A", foreground="#FCA5A5")
        self.dup_tree.tag_configure("med",  background="#3B2809", foreground="#FDE68A")
        self.dup_tree.tag_configure("low",  background="#0F2942", foreground="#BAE6FD")
        self.dup_tree.tag_configure("uniq", background="#0B2E22", foreground="#6EE7B7")
        self.dup_tree.tag_configure("zero", background="#2E1065", foreground="#E9D5FF")

        dup_vsb = tk.Scrollbar(dup_tbl_wrap, orient="vertical", command=self.dup_tree.yview)
        self.dup_tree.configure(yscrollcommand=dup_vsb.set)
        self.dup_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        dup_vsb.pack(side=tk.RIGHT, fill=tk.Y)
        self.dup_tree.bind("<Double-1>", self._open_dup_cards_popup)

        self.main_tab_frames["duplicates"] = fr_dups

        # 9. Ability Tuning Main Tab (ورشة ريفاكتور وضبط القدرات — 7 فلاتر + فحص التكرار + نظام الموافقة المستقل)
        fr_tuning = tk.Frame(self.body_container, bg=BG_DARK)
        self._tuning_approved_ids: set[int] = set()
        self._tuning_proposals: dict[int, dict] = {}
        self._tuning_last_card_id: int = 0
        self._tuning_type = "monster"
        self._tuning_playstyle = "all"
        self._tuning_tribe = "all"
        self._tuning_element = "all"
        self._tuning_role = "all"
        self._tuning_tier = "all"
        self._tuning_win_path = "all"
        self._tuning_search_var = tk.StringVar(value="")
        self._tuning_sf_var = tk.StringVar(value="الكل")
        self._tuning_displayed_cards: list[dict] = []
        self.raw_cards_cache: list[dict] = []
        self._tuning_loading_state = True
        self._load_tuning_progress()
        self._dup_lookup: dict = build_duplicate_lookup(approved_ids=self._tuning_approved_ids)

        def _mk_flt_row(parent, title_lbl: str) -> tk.Frame:
            row = tk.Frame(parent, bg=BG_DARK)
            row.pack(fill=tk.X, padx=12, pady=(2, 2))
            tk.Label(row, text=f"\u200f{title_lbl}:", bg=BG_DARK, fg=GOLD, font=("Segoe UI", 8, "bold"), width=8, anchor="e").pack(side=tk.RIGHT, padx=(4, 0))
            return row

        def _mk_framed_btn(parent, text: str, cmd, padx: int = 6, pady: int = 2) -> tuple[tk.Frame, tk.Button]:
            frm = tk.Frame(parent, bg="#EF4444", padx=2, pady=2)
            frm.pack(side=tk.RIGHT, padx=(3, 0))
            btn = tk.Button(frm, text=text, command=cmd, bg=BG_PANEL, fg="#CBD5E1",
                            font=("Segoe UI", 8, "bold"), relief=tk.FLAT, cursor="hand2", padx=padx, pady=pady, bd=0)
            btn.pack()
            return frm, btn

        # Row 1: نوع البطاقة + زر تصفير الفلاتر + بحث
        r_tp = _mk_flt_row(fr_tuning, "النوع")
        self.tuning_type_btns: dict[str, tuple[tk.Frame, tk.Button]] = {}
        for tp_key, tp_lbl in [
            ("all",         "الكل"),
            ("monster",     "وحوش عادية"),
            ("barrier",     "دروع/حواجز"),
            ("evolving",    "متطورة"),
            ("ab_monster",  "بطاقات A/B"),
            ("spell",       "سحر"),
            ("covenant",    "عهود"),
            ("leader",      "قادة"),
            ("environment", "بيئات"),
        ]:
            self.tuning_type_btns[tp_key] = _mk_framed_btn(r_tp, tp_lbl, lambda k=tp_key: self._set_tuning_filter("type", k), padx=7, pady=2)

        self._tuning_hide_approved_var = tk.BooleanVar(value=False)
        tk.Checkbutton(
            r_tp, text="إخفاء الموافق عليه", variable=self._tuning_hide_approved_var,
            command=self._render_tuning_table,
            bg=BG_DARK, fg="#FDE68A", selectcolor="#1E293B",
            activebackground=BG_DARK, activeforeground="#FDE68A",
            font=("Segoe UI", 8, "bold"), cursor="hand2",
        ).pack(side=tk.LEFT, padx=(0, 8))

        tk.Button(
            r_tp, text="↺ تصفير الفلاتر", command=self._reset_tuning_filters,
            bg="#7F1D1D", fg="#FECACA", font=("Segoe UI", 8, "bold"), relief=tk.FLAT, cursor="hand2", padx=10, pady=3,
        ).pack(side=tk.LEFT, padx=(0, 8))

        t_ent = tk.Entry(r_tp, textvariable=self._tuning_search_var, width=22, bg=BG_PANEL, fg="#F8FAFC",
                         insertbackground=GOLD, relief=tk.FLAT, highlightbackground=BORDER_SUBTLE, highlightthickness=1, font=("Segoe UI", 9))
        t_ent.pack(side=tk.LEFT, padx=(0, 4))
        tk.Label(r_tp, text="بحث:", bg=BG_DARK, fg="#94A3B8", font=("Segoe UI", 8, "bold")).pack(side=tk.LEFT, padx=(0, 4))
        self._tuning_search_var.trace_add("write", lambda *_: self._render_tuning_table())

        # Row 2: الأسلوب (Playstyle)
        r_ps = _mk_flt_row(fr_tuning, "الأسلوب")
        self.tuning_ps_btns: dict[str, tuple[tk.Frame, tk.Button]] = {}
        for pk, p_lbl in [("all", "الكل")] + list(PLAYSTYLES_ORDER):
            self.tuning_ps_btns[pk] = _mk_framed_btn(r_ps, p_lbl, lambda k=pk: self._set_tuning_filter("playstyle", k), padx=5, pady=1)

        # Row 3: العشيرة (Tribe) + قائمة الطائفة (Sub-Faction) قصادها مباشرة
        r_tr = _mk_flt_row(fr_tuning, "العشيرة")
        self.tuning_tr_btns: dict[str, tuple[tk.Frame, tk.Button]] = {}
        for tk_, t_lbl in [("all", "الكل")] + list(TRIBES_ORDER):
            self.tuning_tr_btns[tk_] = _mk_framed_btn(r_tr, t_lbl, lambda k=tk_: self._set_tuning_filter("tribe", k), padx=5, pady=1)

        self.tuning_sf_frame = tk.Frame(r_tr, bg="#EF4444", padx=2, pady=2)
        self.tuning_sf_frame.pack(side=tk.LEFT, padx=(0, 4))
        self.tuning_sf_combo = ttk.Combobox(self.tuning_sf_frame, textvariable=self._tuning_sf_var, state="readonly", width=34, font=("Segoe UI", 8))
        self.tuning_sf_combo.pack()
        tk.Label(r_tr, text="الطائفة:", bg=BG_DARK, fg=GOLD, font=("Segoe UI", 8, "bold")).pack(side=tk.LEFT, padx=(0, 4))
        self.tuning_sf_combo.bind("<<ComboboxSelected>>", lambda _e: (self._save_tuning_progress(), self._render_tuning_table()))

        # Row 4: العنصر (Element)
        r_el = _mk_flt_row(fr_tuning, "العنصر")
        self.tuning_elem_btns: dict[str, tuple[tk.Frame, tk.Button]] = {}
        for el_key, el_lbl in [("all", "الكل")] + [(e, ELEM_AR_MAP[e]) for e in ELEMENTS_ORDER]:
            self.tuning_elem_btns[el_key] = _mk_framed_btn(r_el, el_lbl, lambda k=el_key: self._set_tuning_filter("element", k), padx=6, pady=1)

        # Row 5: الدور (Role) + التاير (Tier)
        r_dt = _mk_flt_row(fr_tuning, "الدور/تاير")
        self.tuning_role_btns: dict[str, tuple[tk.Frame, tk.Button]] = {}
        for rk, r_lbl in [("all", "كل الأدوار")] + list(ROLE_DEFS):
            self.tuning_role_btns[rk] = _mk_framed_btn(r_dt, r_lbl, lambda k=rk: self._set_tuning_filter("role", k), padx=5, pady=1)

        tk.Label(r_dt, text="|", bg=BG_DARK, fg=BORDER_SUBTLE).pack(side=tk.RIGHT, padx=5)
        self.tuning_tier_btns: dict[str, tuple[tk.Frame, tk.Button]] = {}
        for t_key, t_lbl in [("all", "كل التاير")] + [(str(t), f"T{t}") for t in range(1, 8)]:
            self.tuning_tier_btns[t_key] = _mk_framed_btn(r_dt, t_lbl, lambda k=t_key: self._set_tuning_filter("tier", k), padx=4, pady=1)

        # Row 6: مسار الفوز (Win Path — dedicated visible row!)
        r_wp = _mk_flt_row(fr_tuning, "مسار الفوز")
        self.tuning_wp_btns: dict[str, tuple[tk.Frame, tk.Button]] = {}
        for wp_k, wp_lbl in [("all", "كل المسارات"), ("Playstyle", "أسلوب (560)"), ("Element", "عنصر (470)"), ("Tribe", "عشيرة (470)")]:
            self.tuning_wp_btns[wp_k] = _mk_framed_btn(r_wp, wp_lbl, lambda k=wp_k: self._set_tuning_filter("win_path", k), padx=10, pady=2)

        # KPI Summary Strip
        self.tuning_kpi_lbl = tk.Label(
            fr_tuning, text="", bg=BG_PANEL, fg=GOLD,
            font=("Segoe UI", 9, "bold"), anchor="e", justify=tk.RIGHT, padx=12, pady=5,
            highlightbackground=BORDER_SUBTLE, highlightthickness=1,
        )
        self.tuning_kpi_lbl.pack(fill=tk.X, padx=12, pady=(2, 4))

        # Treeview Table (مع عمود فحص التكرار المباشر بجانب كل وحش — ارتفاع مضبوط ليترك مساحة واسعة للوحة الفحص بالأسفل)
        t_tbl_wrap = tk.Frame(fr_tuning, bg=BG_DARK)
        t_tbl_wrap.pack(fill=tk.X, expand=False, padx=12, pady=(0, 6))

        style.configure(
            "Tuning.Treeview",
            background=BG_PANEL, foreground="#F1F5F9", fieldbackground=BG_PANEL,
            rowheight=24, font=("Segoe UI", 9), bordercolor=BORDER_SUBTLE,
        )
        style.configure(
            "Tuning.Treeview.Heading",
            background="#1E293B", foreground=GOLD, font=("Segoe UI", 9, "bold"), relief="flat",
        )
        style.map("Tuning.Treeview", background=[("selected", "#2563EB")], foreground=[("selected", "#FFFFFF")])

        cols_t = ("dup_chk", "quota", "tier", "role", "win_path", "playstyle", "subfaction", "tribe", "elem", "id", "approved")
        self.tuning_tree = ttk.Treeview(t_tbl_wrap, columns=cols_t, show="headings", style="Tuning.Treeview", height=4)
        self.tuning_tree.heading("approved",   text="موافق؟")
        self.tuning_tree.heading("id",         text="#ID")
        self.tuning_tree.heading("elem",       text="العنصر")
        self.tuning_tree.heading("tribe",      text="العشيرة")
        self.tuning_tree.heading("subfaction", text="الطائفة / الفصيلة")
        self.tuning_tree.heading("playstyle",  text="الأسلوب")
        self.tuning_tree.heading("win_path",   text="مسار الفوز")
        self.tuning_tree.heading("role",       text="الدور")
        self.tuning_tree.heading("tier",       text="التاير")
        self.tuning_tree.heading("quota",      text="المفترض (باسف/سكيل)")
        self.tuning_tree.heading("dup_chk",    text="فحص التكرار")

        self.tuning_tree.column("approved",   width=74,  anchor=tk.CENTER, stretch=False)
        self.tuning_tree.column("id",         width=54,  anchor=tk.CENTER, stretch=False)
        self.tuning_tree.column("elem",       width=74,  anchor=tk.CENTER, stretch=False)
        self.tuning_tree.column("tribe",      width=92,  anchor=tk.CENTER, stretch=False)
        self.tuning_tree.column("subfaction", width=200, anchor=tk.E,      stretch=False)
        self.tuning_tree.column("playstyle",  width=105, anchor=tk.CENTER, stretch=False)
        self.tuning_tree.column("win_path",   width=76,  anchor=tk.CENTER, stretch=False)
        self.tuning_tree.column("role",       width=72,  anchor=tk.CENTER, stretch=False)
        self.tuning_tree.column("tier",       width=52,  anchor=tk.CENTER, stretch=False)
        self.tuning_tree.column("quota",      width=150, anchor=tk.CENTER, stretch=False)
        self.tuning_tree.column("dup_chk",    width=210, anchor=tk.E,      stretch=True)

        self.tuning_tree.tag_configure("approved_row", background="#064E3B", foreground="#6EE7B7")
        self.tuning_tree.tag_configure("uniq",         background="#0B2E22", foreground="#6EE7B7")
        self.tuning_tree.tag_configure("eff_dup",      background="#3B2809", foreground="#FDE68A")
        self.tuning_tree.tag_configure("exact_dup",    background="#451A1A", foreground="#FCA5A5")

        t_vsb = tk.Scrollbar(t_tbl_wrap, orient="vertical", command=self.tuning_tree.yview)
        t_hsb = tk.Scrollbar(t_tbl_wrap, orient="horizontal", command=self.tuning_tree.xview)
        self.tuning_tree.configure(yscrollcommand=t_vsb.set, xscrollcommand=t_hsb.set)
        t_hsb.pack(side=tk.BOTTOM, fill=tk.X)
        self.tuning_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        t_vsb.pack(side=tk.RIGHT, fill=tk.Y)
        self.tuning_tree.bind("<Button-1>", self._on_tuning_tree_click)
        self.tuning_tree.bind("<<TreeviewSelect>>", self._on_tuning_card_select)
        self.tuning_tree.bind("<Double-1>", self._open_tuning_proposal_popup)
        self.tuning_tree.bind("<Configure>", lambda _e: self._fit_tuning_tree_right())

        # Spacious Horizontal Read-Only Inspector below table (3 roomy side-by-side panels + 1-click Approve button)
        insp_fr = tk.Frame(fr_tuning, bg=BG_PANEL, highlightbackground=GOLD, highlightthickness=1)
        insp_fr.pack(fill=tk.BOTH, expand=True, padx=12, pady=(2, 10))

        insp_hdr_bar = tk.Frame(insp_fr, bg=BG_DARK)
        insp_hdr_bar.pack(fill=tk.X)
        self.tuning_insp_hdr = tk.Label(
            insp_hdr_bar, text="\u200fاضغط على أي بطاقة من الجدول أعلاه لعرض فحص التكرار الفوري (الهجوم/الدفاع  |  الباسفات  |  السكيلز)",
            bg=BG_DARK, fg=GOLD, font=("Segoe UI", 10, "bold"), anchor="e", justify=tk.RIGHT, padx=14, pady=6,
        )
        self.tuning_insp_hdr.pack(side=tk.RIGHT, fill=tk.X, expand=True)
        self.tuning_approve_btn = tk.Button(
            insp_hdr_bar, text="✅ موافق على البطاقة", command=self._toggle_selected_card_approved,
            bg="#166534", fg="#DCFCE7", font=("Segoe UI", 9, "bold"), relief=tk.FLAT, cursor="hand2", padx=14, pady=4,
        )
        self.tuning_approve_btn.pack(side=tk.LEFT, padx=10, pady=3)

        insp_row = tk.Frame(insp_fr, bg=BG_PANEL)
        insp_row.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)
        insp_row.columnconfigure(0, weight=2)
        insp_row.columnconfigure(1, weight=2)
        insp_row.columnconfigure(2, weight=1)
        insp_row.rowconfigure(0, weight=1)

        def _mk_insp_col(parent, col_idx: int, title: str) -> tuple[tk.Text, tk.Label]:
            box = tk.Frame(parent, bg=BG_DARK, highlightbackground=BORDER_SUBTLE, highlightthickness=1)
            box.grid(row=0, column=col_idx, sticky="nsew", padx=5, pady=2)
            hdr_bar = tk.Frame(box, bg="#1E293B")
            hdr_bar.pack(fill=tk.X)
            tk.Label(hdr_bar, text=f"\u200f{title}", bg="#1E293B", fg=GOLD, font=("Segoe UI", 9, "bold"), anchor="e", padx=10, pady=5).pack(side=tk.RIGHT)
            badge = tk.Label(hdr_bar, text="", bg="#1E293B", fg="#94A3B8", font=("Segoe UI", 8, "bold"), anchor="w", padx=10, pady=5)
            badge.pack(side=tk.LEFT)
            txt_wrap = tk.Frame(box, bg=BG_DARK)
            txt_wrap.pack(fill=tk.BOTH, expand=True)
            txt = tk.Text(
                txt_wrap, bg=BG_DARK, fg="#F8FAFC", font=("Segoe UI", 11, "bold"),
                wrap=tk.WORD, relief=tk.FLAT, padx=14, pady=12, bd=0, highlightthickness=0,
                spacing1=3, spacing3=6, state=tk.DISABLED,
            )
            vsb = tk.Scrollbar(txt_wrap, orient="vertical", command=txt.yview)
            txt.configure(yscrollcommand=vsb.set)
            vsb.pack(side=tk.LEFT, fill=tk.Y)
            txt.tag_configure("rtl_align", justify="right")
            txt.tag_configure("rtl", justify="right", foreground="#F8FAFC")
            txt.tag_configure("p1",  justify="right", foreground="#34D399", font=("Segoe UI", 11, "bold"))
            txt.tag_configure("p2",  justify="right", foreground="#38BDF8", font=("Segoe UI", 11, "bold"))
            txt.tag_configure("s1",  justify="right", foreground="#FBBF24", font=("Segoe UI", 11, "bold"))
            txt.tag_configure("s2",  justify="right", foreground="#FB7185", font=("Segoe UI", 11, "bold"))
            txt.tag_configure("st",  justify="right", foreground="#FDE68A", font=("Segoe UI", 12, "bold"))
            txt.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
            return txt, badge

        self.tuning_insp_act,   self.tuning_insp_act_badge   = _mk_insp_col(insp_row, 0, "⚡ السكيلز النشطة")
        self.tuning_insp_pass,  self.tuning_insp_pass_badge  = _mk_insp_col(insp_row, 1, "🛡️ الباسفات")
        self.tuning_insp_stats, self.tuning_insp_stats_badge = _mk_insp_col(insp_row, 2, "⚔️ الهجوم والدفاع")

        self.main_tab_frames["ability_tuning"] = fr_tuning

        # Win Paths Tab — Clean scrollable container + Table 1: Card Types per Playstyle (10 Playstyles)
        fr_win_paths = tk.Frame(self.body_container, bg=BG_DARK)
        wp_wrap = tk.Frame(fr_win_paths, bg=BG_DARK)
        wp_wrap.pack(fill=tk.BOTH, expand=True, padx=14, pady=(8, 12))
        self.win_paths_canvas = tk.Canvas(wp_wrap, bg=BG_DARK, highlightthickness=0, bd=0)
        wp_vsb = ttk.Scrollbar(wp_wrap, orient="vertical", command=self.win_paths_canvas.yview)
        self.win_paths_canvas.configure(yscrollcommand=wp_vsb.set)
        wp_vsb.pack(side=tk.RIGHT, fill=tk.Y)
        self.win_paths_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.win_paths_inner = tk.Frame(self.win_paths_canvas, bg=BG_DARK)
        self._wp_canvas_win = self.win_paths_canvas.create_window((0, 0), window=self.win_paths_inner, anchor="nw")
        self.win_paths_inner.bind(
            "<Configure>",
            lambda _e: self.win_paths_canvas.configure(scrollregion=self.win_paths_canvas.bbox("all")),
        )
        self.win_paths_canvas.bind(
            "<Configure>",
            lambda e: self.win_paths_canvas.itemconfig(self._wp_canvas_win, width=e.width),
        )

        # Top Summary KPI Strip across the 3 Win Paths (560 + 470 + 470 = 1,500)
        self.wp_summary_lbl = tk.Label(
            self.win_paths_inner, text="",
            bg="#0B3B2E", fg="#FDE68A", font=("Segoe UI", 11, "bold"),
            anchor="center", padx=14, pady=8,
            highlightbackground=BORDER_SUBTLE, highlightthickness=1,
        )
        self.wp_summary_lbl.pack(fill=tk.X, padx=4, pady=(2, 10))

        # Helper: build a bordered panel box with a live OK/FAIL badge in its title bar
        self.wp_table_hdrs: dict[str, tuple[tk.Frame, tk.Frame, tk.Label, tk.Label]] = {}

        def _make_wp_box(key: str, title_text: str, pady_bottom: int = 12, is_watchdog: bool = True) -> tk.Frame:
            box = tk.Frame(self.win_paths_inner, bg=BG_PANEL, highlightbackground=BORDER_SUBTLE, highlightthickness=1)
            box.pack(fill=tk.X, padx=4, pady=(2, pady_bottom))
            hdr = tk.Frame(box, bg="#1E293B")
            hdr.pack(fill=tk.X)
            badge = None
            if is_watchdog:
                badge = tk.Label(
                    hdr, text="OK",
                    bg=BADGE_OK_BG, fg=OK_FG, font=("Segoe UI", 10, "bold"),
                    padx=12, pady=4,
                )
                badge.pack(side=tk.LEFT, padx=(10, 6), pady=5)
            title_lbl = tk.Label(
                hdr, text=f"\u200f{title_text}",
                bg="#1E293B", fg=GOLD, font=("Segoe UI", 11, "bold"), anchor="e", padx=14, pady=8,
            )
            title_lbl.pack(side=tk.RIGHT, fill=tk.X, expand=True)
            if is_watchdog and badge is not None:
                self.wp_table_hdrs[key] = (box, hdr, badge, title_lbl)
            return box

        def _style_wp_tree(tree: ttk.Treeview) -> None:
            tree.tag_configure("even", background="#0F172A", foreground="#F1F5F9")
            tree.tag_configure("odd",  background="#142033", foreground="#F1F5F9")
            tree.tag_configure("total", background="#0B3B2E", foreground="#FDE68A")
            tree.tag_configure("fail", background="#450A0A", foreground="#FCA5A5")
            tree.tag_configure("total_fail", background="#7F1D1D", foreground="#FECACA")

        wp_style = ttk.Style()
        try:
            wp_style.theme_use("clam")
        except Exception:
            pass
        wp_style.configure(
            "WinPath.Treeview",
            background="#0F172A", foreground="#F1F5F9", fieldbackground="#0F172A",
            rowheight=30, font=("Segoe UI", 9, "bold"), bordercolor=BORDER_SUBTLE,
        )
        wp_style.configure(
            "WinPath.Treeview.Heading",
            background="#1E293B", foreground=GOLD, font=("Segoe UI", 9, "bold"), relief="flat", padding=(4, 6),
        )
        wp_style.map("WinPath.Treeview", background=[("selected", "#1D4ED8")], foreground=[("selected", "#FFFFFF")])

        # Watchdog Table 1: Playstyles (560)
        wp_t1_box = _make_wp_box("ps", "1. أسلوب الفوز بالأساليب الـ 10 (560 بطاقة = 56/أسلوب: 30 سحر + 8 عهود + 8 قادة + 7 وحوش A/B + 3 دروع A/B)")
        wp_cols = [
            ("st",     "الحالة",       64),
            ("tot",    "الإجمالي",     85),
            ("ab_bar", "دروع A/B",     85),
            ("ab_mon", "وحوش A/B",     85),
            ("ldr",    "القادة",       85),
            ("cov",    "العهود",       85),
            ("spell",  "السحر",        85),
            ("ps",     "الأسلوب",     160),
        ]
        self.wp_ps_tree = ttk.Treeview(
            wp_t1_box, columns=[c[0] for c in wp_cols], show="headings", style="WinPath.Treeview", height=11,
        )
        for cid, htxt, cw in wp_cols:
            self.wp_ps_tree.heading(cid, text=f"\u200f{htxt}")
            self.wp_ps_tree.column(cid, width=cw, minwidth=44, anchor=tk.CENTER, stretch=True)
        _style_wp_tree(self.wp_ps_tree)
        self.wp_ps_tree.pack(fill=tk.X, padx=10, pady=8)

        # Watchdog Table 2: Element Win Path (470) — including P, A, c1..c4!
        wp_t2_box = _make_wp_box("el", "2. أسلوب الفوز بالعناصر (470 = 47/عنصر) — التايرات + الأدوار + الباسف (35–40) + السكيلات (22–27) + هرم القدرات c1..c4")
        wp_el_cols = [
            ("st",    "الحالة", 48),
            ("c4",    "c4",     32),
            ("c3",    "c3",     32),
            ("c2",    "c2",     34),
            ("c1",    "c1",     34),
            ("ac",    "نشط",    38),
            ("pc",    "باسف",   40),
            ("r_dis", "معطّل",  44),
            ("r_sup", "دعم",    38),
            ("r_ass", "مغتال",  44),
            ("r_def", "مدافع",  44),
            ("r_att", "مهاجم",  44),
            ("t7",    "T7",     30),
            ("t6",    "T6",     30),
            ("t5",    "T5",     30),
            ("t4",    "T4",     30),
            ("t3",    "T3",     30),
            ("t2",    "T2",     30),
            ("t1",    "T1",     30),
            ("env",   "بيئة",   36),
            ("bar",   "دروع",   38),
            ("evo",   "متطور",  42),
            ("mon",   "عادي",   42),
            ("tot",   "الكل",   42),
            ("el",    "العنصر", 74),
        ]
        self.wp_el_tree = ttk.Treeview(
            wp_t2_box, columns=[c[0] for c in wp_el_cols], show="headings", style="WinPath.Treeview", height=11,
        )
        for cid, htxt, cw in wp_el_cols:
            self.wp_el_tree.heading(cid, text=f"\u200f{htxt}")
            self.wp_el_tree.column(cid, width=cw, minwidth=26, anchor=tk.CENTER, stretch=True)
        _style_wp_tree(self.wp_el_tree)
        self.wp_el_tree.pack(fill=tk.X, padx=10, pady=8)

        # Watchdog Table 3: Tribe Win Path (470) — including P, A, c1..c4!
        wp_t3_box = _make_wp_box("tr", "3. أسلوب الفوز بالعشيرة (470 = 47/عشيرة) — التايرات + الأدوار + الباسف (51–56) + السكيلات (33–38) + هرم القدرات c1..c4")
        wp_tr_cols = [
            ("st",    "الحالة", 48),
            ("c4",    "c4",     32),
            ("c3",    "c3",     34),
            ("c2",    "c2",     34),
            ("c1",    "c1",     34),
            ("ac",    "نشط",    38),
            ("pc",    "باسف",   40),
            ("r_dis", "معطّل",  44),
            ("r_sup", "دعم",    38),
            ("r_ass", "مغتال",  44),
            ("r_def", "مدافع",  44),
            ("r_att", "مهاجم",  44),
            ("t7",    "T7",     30),
            ("t6",    "T6",     30),
            ("t5",    "T5",     30),
            ("t4",    "T4",     30),
            ("t3",    "T3",     30),
            ("t2",    "T2",     30),
            ("t1",    "T1",     30),
            ("bar",   "دروع",   36),
            ("evo",   "متطور",  42),
            ("mon",   "عادي",   42),
            ("tot",   "الكل",   42),
            ("tr",    "العشيرة", 92),
        ]
        self.wp_tr_tree = ttk.Treeview(
            wp_t3_box, columns=[c[0] for c in wp_tr_cols], show="headings", style="WinPath.Treeview", height=11,
        )
        for cid, htxt, cw in wp_tr_cols:
            self.wp_tr_tree.heading(cid, text=f"\u200f{htxt}")
            self.wp_tr_tree.column(cid, width=cw, minwidth=26, anchor=tk.CENTER, stretch=True)
        _style_wp_tree(self.wp_tr_tree)
        self.wp_tr_tree.pack(fill=tk.X, padx=10, pady=8)

        # Watchdog Table 4: 10x10 Element x Tribe Cross-Matrix (Regular 730: Element / Tribe)
        wp_t6_box = _make_wp_box("10x10", "4. مصفوفة تقاطع العناصر × العشائر (10×10 — الوحوش العادية الـ 730: عنصر [2–4] / عشيرة [>=2])")
        self.wp_10x10_sub_lbl = tk.Label(
            wp_t6_box, text="",
            bg="#0F172A", fg="#6EE7B7", font=("Segoe UI", 9, "bold"), anchor="e", padx=14, pady=5,
        )
        self.wp_10x10_sub_lbl.pack(fill=tk.X)

        wp_10x10_cols = [("st", "الحالة", 56), ("tot", "الإجمالي", 72)] + [
            (f"tr_{tk_}", t_ar, 72) for tk_, t_ar in reversed(TRIBES_ORDER)
        ] + [("el", "العنصر", 86)]
        self.wp_10x10_tree = ttk.Treeview(
            wp_t6_box, columns=[c[0] for c in wp_10x10_cols], show="headings", style="WinPath.Treeview", height=11,
        )
        for cid, htxt, cw in wp_10x10_cols:
            self.wp_10x10_tree.heading(cid, text=f"\u200f{htxt}")
            self.wp_10x10_tree.column(cid, width=cw, minwidth=46, anchor=tk.CENTER, stretch=True)
        _style_wp_tree(self.wp_10x10_tree)
        self.wp_10x10_tree.pack(fill=tk.X, padx=10, pady=8)

        # Watchdog Table 5: Combat Role x Tier — Element Win Path (300 Regular + 40 Evolving)
        wp_t7_box = _make_wp_box("el_rt", "5. المصفوفة المشتركة: الدور القتالي × التاير — مسار العنصر (300 عادي + 40 متطورة — صفر خلايا فارغة)")
        self.wp_el_rt_sub_lbl = tk.Label(
            wp_t7_box, text="",
            bg="#0F172A", fg="#93C5FD", font=("Segoe UI", 9, "bold"), anchor="e", padx=14, pady=5,
        )
        self.wp_el_rt_sub_lbl.pack(fill=tk.X)

        wp_rt_cols = [
            ("st",   "الحالة", 62),
            ("tot",  "الإجمالي", 76),
            ("t7",   "T7",       90),
            ("t6",   "T6",       90),
            ("t5",   "T5",       90),
            ("t4",   "T4",       90),
            ("t3",   "T3",       90),
            ("t2",   "T2",       90),
            ("t1",   "T1",       90),
            ("role", "الدور القتالي", 122),
        ]
        self.wp_el_rt_tree = ttk.Treeview(
            wp_t7_box, columns=[c[0] for c in wp_rt_cols], show="headings", style="WinPath.Treeview", height=6,
        )
        for cid, htxt, cw in wp_rt_cols:
            self.wp_el_rt_tree.heading(cid, text=f"\u200f{htxt}")
            self.wp_el_rt_tree.column(cid, width=cw, minwidth=56, anchor=tk.CENTER, stretch=True)
        _style_wp_tree(self.wp_el_rt_tree)
        self.wp_el_rt_tree.pack(fill=tk.X, padx=10, pady=8)

        # Watchdog Table 6: Combat Role x Tier — Tribe Win Path (430 Regular + 40 Evolving)
        wp_t8_box = _make_wp_box("tr_rt", "6. المصفوفة المشتركة: الدور القتالي × التاير — مسار العشيرة (430 عادي + 40 متطورة — صفر خلايا فارغة)")
        self.wp_tr_rt_sub_lbl = tk.Label(
            wp_t8_box, text="",
            bg="#0F172A", fg="#93C5FD", font=("Segoe UI", 9, "bold"), anchor="e", padx=14, pady=5,
        )
        self.wp_tr_rt_sub_lbl.pack(fill=tk.X)

        self.wp_tr_rt_tree = ttk.Treeview(
            wp_t8_box, columns=[c[0] for c in wp_rt_cols], show="headings", style="WinPath.Treeview", height=6,
        )
        for cid, htxt, cw in wp_rt_cols:
            self.wp_tr_rt_tree.heading(cid, text=f"\u200f{htxt}")
            self.wp_tr_rt_tree.column(cid, width=cw, minwidth=56, anchor=tk.CENTER, stretch=True)
        _style_wp_tree(self.wp_tr_rt_tree)
        self.wp_tr_rt_tree.pack(fill=tk.X, padx=10, pady=8)

        # Watchdog Table 7: 80 Sub-Factions Coverage (10 Tribes x 8 Sub-Factions — Element [2-5], Tribe [4-7])
        wp_vf_box = _make_wp_box("vf", "7. مراقبة عدالة الفصائل الفرعية الـ 80 (كل فصيلة: عشيرة [4–7] • عنصر [2–5] • تغطية 8/8 بكل عشيرة)")
        self.wp_vf_sub_lbl = tk.Label(
            wp_vf_box, text="",
            bg="#0F172A", fg="#6EE7B7", font=("Segoe UI", 9, "bold"), anchor="e", padx=14, pady=5,
        )
        self.wp_vf_sub_lbl.pack(fill=tk.X)

        wp_vf_cols = [
            ("st",      "الحالة",                      62),
            ("e_rng",   "نطاق العنصر (2–5)",          120),
            ("t_rng",   "نطاق العشيرة (4–7)",         120),
            ("detail",  "توزيع الفصائل الـ8 (عنصر/عشيرة)", 520),
            ("cov",     "المغطّاة",                    72),
            ("tr",      "العشيرة",                    115),
        ]
        self.wp_vf_tree = ttk.Treeview(
            wp_vf_box, columns=[c[0] for c in wp_vf_cols], show="headings", style="WinPath.Treeview", height=11,
        )
        for cid, htxt, cw in wp_vf_cols:
            self.wp_vf_tree.heading(cid, text=f"\u200f{htxt}")
            self.wp_vf_tree.column(cid, width=cw, minwidth=56, anchor=tk.CENTER, stretch=True)
        _style_wp_tree(self.wp_vf_tree)
        self.wp_vf_tree.pack(fill=tk.X, padx=10, pady=8)

        # Reference Table 8: How Each of the 10 Elements Wins (V3 Doctrine)
        wp_t4_box = _make_wp_box("el_doc", "عقيدة الفوز لكل عنصر (الـ 10 عناصر — المرجع التصميمي V3)", is_watchdog=False)
        wp_el_doc_cols = [
            ("counter", "نقطة الضعف / المواجهة",             215, tk.E),
            ("forbid",  "ممنوع التداخل مع",                  215, tk.E),
            ("mech",    "الآليات الأساسية التي يعتمد عليها",  350, tk.E),
            ("win",     "طريقة الفوز",                        170, tk.CENTER),
            ("el",      "العنصر",                              85, tk.CENTER),
        ]
        self.wp_el_doc_tree = ttk.Treeview(
            wp_t4_box, columns=[c[0] for c in wp_el_doc_cols], show="headings", style="WinPath.Treeview", height=10,
        )
        for cid, htxt, cw, anch in wp_el_doc_cols:
            self.wp_el_doc_tree.heading(cid, text=f"\u200f{htxt}")
            self.wp_el_doc_tree.column(cid, width=cw, anchor=anch, stretch=True)
        _style_wp_tree(self.wp_el_doc_tree)

        el_win_rows = [
            ("النار",    "التدمير والتصعيد",          "تحطيم الحواجز والدفاعات • انفجار الاشتباك/الموت • تصعيد الضغط والحرق الموضعي",  "صفقات الشياطين / استنساخ Pyro",      "التجميد، الشفاء المستمر، كسر الزخم المبكر"),
            ("الماء",    "التكيّف وامتصاص الصدمات",    "إعادة الوحدات لليد (Bounce) • تخفيف الصدمات • استعادة الموارد والتوازن",        "ابتلاع الأعماق / ثبات الأرض",         "الضرر الدوري (DoT) والضربة الضخمة الواحدة"),
            ("الأرض",    "التحصين والثبات المكاني",    "حماية الجيران والدروع • الاستفزاز • عكس الضرر الموضعي • تحويل الدفاع لضرر",    "مرونة الماء / كتلة العمالقة المنفردة", "تآكل الدفاع، تجاوز الحواجز، الصمت"),
            ("الهواء",   "الحركة والمبادرة",           "تبديل الخانات والتنقل • المبادرة والهجوم السريع • تجاوز الحواجز • مراوغة بسقف",  "تآكل الرمل / مراوغة بلا سقف",        "السحر والمهارات المباشرة، AoE، التقييد"),
            ("الكهرباء", "الشحن والانفجار المتسلسل",   "تراكم الشحنات • سلاسل الضرر المتشعبة • الضربات المتتابعة وتفريغ الطاقة",         "استدعاءات مجانية 0 مانا بلا سقف",     "تقليل الضرر المسطح، ضرائب اللعب، نفاد اليد"),
            ("الجليد",   "السيطرة وتجميد الإيقاع",     "التجميد (Freeze) • خفض الهجوم • تعطيل المبادرة وعقاب هجوم الخصم",               "عكس الضرر (للأرض) / جذور الطبيعة",   "التطهير، الحصانة، السحر المباشر"),
            ("الطبيعة",  "النمو والتجدد المشروط",      "نمو الوحدات بشروط وسقف واضح • التجدد المستمر • جذور حامية للنمو الطويل",        "احتكار السموم (Viper) / نمو بلا سقف", "الإعدام، إزالة التعزيزات، الضغط المبكر"),
            ("الضوء",    "الحماية والتطهير والإنقاذ",   "التطهير (Cleanse) • الحماية من الموت (Undying) • إنقاذ الوحدات قبل السقوط",     "إحياء الموتى بعد الموت / ATK-DEF خام","منع الشفاء، الصمت قبل الإنقاذ، التفكيك"),
            ("الظلام",   "الامتصاص واللعنات والألم",   "امتصاص الدفاع والحياة • اللعنات والإضعاف • تحويل خسائر الألم لمكاسب فورية",      "بعث الموتى / صفقات الشياطين الإرادية","التطهير ضد اللعنات، الحواجز، التجميد"),
            ("الرمل",    "التآكل التدريجي والحرمان",   "تآكل الدفاع الأقصى (Corrode) • إفساد الدقة (Blind) • قفل الخانات وحرمان المزايا","مراوغة الهواء / دفاع الأرض الخام",   "التطهير، الضغط السريع على القائد"),
        ]
        for idx, (el_ar, win_t, mech_t, forb_t, cnt_t) in enumerate(el_win_rows):
            self.wp_el_doc_tree.insert("", tk.END, values=(cnt_t, forb_t, mech_t, win_t, el_ar), tags=("even" if idx % 2 == 0 else "odd",))
        self.wp_el_doc_tree.pack(fill=tk.X, padx=10, pady=8)

        # Reference Table 9: How Each of the 10 Tribes Wins & Cooperates (V3 Doctrine)
        wp_t5_box = _make_wp_box("tr_doc", "عقيدة الفوز والتعاون لكل عشيرة (الـ 10 عشائر — المرجع التصميمي V3)", pady_bottom=18, is_watchdog=False)
        wp_tr_doc_cols = [
            ("counter", "نقطة الضعف / المواجهة",             215, tk.E),
            ("forbid",  "ممنوع التداخل مع",                  215, tk.E),
            ("mech",    "آليات التعاون التي تعتمد عليها",     350, tk.E),
            ("win",     "طريقة الفوز والترابط",               170, tk.CENTER),
            ("tr",      "العشيرة",                            105, tk.CENTER),
        ]
        self.wp_tr_doc_tree = ttk.Treeview(
            wp_t5_box, columns=[c[0] for c in wp_tr_doc_cols], show="headings", style="WinPath.Treeview", height=10,
        )
        for cid, htxt, cw, anch in wp_tr_doc_cols:
            self.wp_tr_doc_tree.heading(cid, text=f"\u200f{htxt}")
            self.wp_tr_doc_tree.column(cid, width=cw, anchor=anch, stretch=True)
        _style_wp_tree(self.wp_tr_doc_tree)

        tr_win_rows = [
            ("المحاربون",     "التشكيل والانضباط القتالي",  "الهجمات المنسّقة • الحماية المتبادلة • مكافآت التشكيل والردود المضادة المنظمة",   "التكاثر (حشرات) / تعقب الفريسة (وحوش)", "تفكيك التشكيل، الإبعاد، تعطيل الرابط"),
            ("السحرة",        "التفاعل المتسلسل للقدرات",   "تهيئة الأهداف بوسم/شحنة يستغلها ساحر آخر • تضخيم وتحويل أثر المهارات المتتابعة",  "حصرهم بالمانا (Arcane) / ضعف بدني إجباري","الصمت، قفل المهارات، قتل الساحر المهيّئ"),
            ("الشياطين",      "الصفقات والثمن الإرادي",     "دفع صحة القائد أو التضحية بحليف عن قصد • قبول قيد مؤقت مقابل قوة فوق التاير",     "لعنات الظلام / تدمير النار بلا ثمن",     "استغلال هبوط صحة القائد وإنهاؤه بمرتدة"),
            ("الموتى الأحياء", "الاستمرار بعد السقوط",       "تأثيرات اللحظات الأخيرة (Last Breath) • بعث مشروط/مؤقت • قوة متزايدة من المقبرة", "امتصاص الظلام / إنقاذ الضوء قبل الموت", "الإبعاد (Bounce/Banish)، الصمت قبل الموت"),
            ("السماويون",     "التناغم الجماعي والارتقاء",  "هالات مترابطة بين السماويين • فتح طور ارتقاء أعلى عند وجود 2+/3+ سماويين أحياء",  "اختزالها في الشفاء والتطهير (الضوء)",   "إسقاط حلقة التناغم بالإزالة السريعة"),
            ("العمالقة",      "الكتلة والهيمنة الساحقة",    "الثبات ضد الإزاحة (Anchor) • سحق الحواجز • تحويل الكتلة/الدفاع لدعم العمالقة",    "الدفاع السلبي فقط / منع عملاق سريع",    "الانتشار المبكر، الإعدام، تآكل الدفاع"),
            ("الحشرات",       "تكامل وظائف المستعمرة",      "توزيع أدوار (كشّاف/جندي/ملكة) بين الجيران • استدعاء محكوم بسقف الخانات الست",     "التشكيل المنظم (محاربون) / كسر الخانات","الضرر الجماعي (AoE)، قفل الخانات"),
            ("الوحوش البرية", "الغريزة والافتراس",          "تعقّب الأهداف المصابة والمكشوفة • التركيز لإنهاء فريسة واحدة • انتقام عند الموت", "التشكيل القتالي المنظم (محاربون)",      "الحواجز والاستفزاز، شفاء المصاب، التجميد"),
            ("كائنات الأعماق", "التشويه والابتلاع المحدد",   "ابتلاع مؤقت (إخراج لدور واحد وعودة مشروطة) • تشويه وقلب خصائص/حالات الوحدات",    "صندوق لكل غريب / Bounce الماء / Mirage","الحصانة من الحالات، إنهاء مصدر الابتلاع"),
            ("الهجناء",       "التآزر المُشغَّل بالتنوّع",   "تآزر داخلي بين الهجناء يُفعَّل بوجود 2+ عناصر أو أدوار مختلفة • تبديل وضع قتالي", "تفوّق على المتخصص / خليط بلا تآزر",    "إسقاط وحدة التنوّع، فرض إيقاع أحادي"),
        ]
        for idx, (tr_ar, win_t, mech_t, forb_t, cnt_t) in enumerate(tr_win_rows):
            self.wp_tr_doc_tree.insert("", tk.END, values=(cnt_t, forb_t, mech_t, win_t, tr_ar), tags=("even" if idx % 2 == 0 else "odd",))
        self.wp_tr_doc_tree.pack(fill=tk.X, padx=10, pady=8)

        self.main_tab_frames["win_paths"] = fr_win_paths

        # Stats Evaluation Tab ("تقييم" — تقييم نقاط الهجوم والدفاع)
        fr_stats_eval = tk.Frame(self.body_container, bg=BG_DARK)
        se_wrap = tk.Frame(fr_stats_eval, bg=BG_DARK)
        se_wrap.pack(fill=tk.BOTH, expand=True, padx=14, pady=(8, 12))
        self.stats_eval_canvas = tk.Canvas(se_wrap, bg=BG_DARK, highlightthickness=0, bd=0)
        se_vsb = ttk.Scrollbar(se_wrap, orient="vertical", command=self.stats_eval_canvas.yview)
        self.stats_eval_canvas.configure(yscrollcommand=se_vsb.set)
        se_vsb.pack(side=tk.RIGHT, fill=tk.Y)
        self.stats_eval_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.stats_eval_inner = tk.Frame(self.stats_eval_canvas, bg=BG_DARK)
        self._se_canvas_win = self.stats_eval_canvas.create_window((0, 0), window=self.stats_eval_inner, anchor="nw")
        self.stats_eval_inner.bind(
            "<Configure>",
            lambda _e: self.stats_eval_canvas.configure(scrollregion=self.stats_eval_canvas.bbox("all")),
        )
        self.stats_eval_canvas.bind(
            "<Configure>",
            lambda e: self.stats_eval_canvas.itemconfig(self._se_canvas_win, width=e.width),
        )

        # Master Status Banner (Model B Locked Stat Architecture — 6 Live OK/FAIL Watchdogs)
        self.se_summary_lbl = tk.Label(
            self.stats_eval_inner, text="",
            bg="#0B3B2E", fg="#FDE68A", font=("Segoe UI", 11, "bold"),
            anchor="center", padx=14, pady=8,
            highlightbackground="#065F46", highlightthickness=1,
        )
        self.se_summary_lbl.pack(fill=tk.X, padx=4, pady=(2, 8))

        # Row 1: 3 KPI Cards (RTL: Total Combat Stats | Both ATK+DEF | DEF Only)
        se_kpi_row = tk.Frame(self.stats_eval_inner, bg=BG_DARK)
        se_kpi_row.pack(fill=tk.X, padx=4, pady=(2, 10))
        self.se_kpi_cards: dict[str, dict[str, tk.Widget]] = {}

        def _make_se_kpi(key: str, title_txt: str, std_txt: str) -> None:
            card = tk.Frame(se_kpi_row, bg=OK_BG, highlightbackground=OK_FG, highlightthickness=1, width=280, height=118)
            card.pack(side=tk.RIGHT, padx=(8, 0), pady=4)
            card.pack_propagate(False)
            top = tk.Frame(card, bg=OK_BG)
            top.pack(fill=tk.X, padx=10, pady=(6, 0))
            std_l = tk.Label(top, text=std_txt, bg=OK_BG, fg=GOLD, font=("Segoe UI", 8, "bold"))
            std_l.pack(side=tk.LEFT)
            bdg = tk.Label(top, text="OK", bg=BADGE_OK_BG, fg=OK_FG, font=("Segoe UI", 8, "bold"), padx=8, pady=1)
            bdg.pack(side=tk.RIGHT)
            ttl = tk.Label(card, text=f"\u200f{title_txt}", bg=OK_BG, fg="#E2E8F0", font=("Segoe UI", 10, "bold"))
            ttl.pack(pady=(4, 0))
            cnt = tk.Label(card, text="0", bg=OK_BG, fg=OK_FG, font=("Segoe UI", 20, "bold"))
            cnt.pack(pady=(0, 0))
            sub = tk.Label(card, text="", bg=OK_BG, fg="#CBD5E1", font=("Segoe UI", 8, "bold"))
            sub.pack(pady=(0, 6))
            self.se_kpi_cards[key] = {"card": card, "top": top, "std": std_l, "bdg": bdg, "ttl": ttl, "cnt": cnt, "sub": sub}

        _make_se_kpi("total_stats", "إجمالي بطاقات القتال (هجوم / دفاع)", "1030")
        _make_se_kpi("atk_and_def", "بطاقات لها هجوم ودفاع (ATK + DEF)", "880")
        _make_se_kpi("def_only",    "بطاقات لها دفاع فقط (DEF فقط)", "150")

        # Locked Formula Reference Banner
        tk.Label(
            self.stats_eval_inner,
            text="\u200f★ المعادلة المقفولة (Model B):  B = B0(Role) × [1 + 0.25(T−1)] × F_slots × F_AB   |   P_ATK = (A0/B0) + E(±3.0%)   |   العشيرة = 0%   |   التكرار: 0 في (عنصر×تاير) و(عشيرة×تاير) وسقف عالمي ≤ 4   |   انحراف الميزانية ≤ ±1",
            bg="#0F172A", fg="#93C5FD", font=("Segoe UI", 9, "bold"), anchor="e", padx=14, pady=7,
            highlightbackground=BORDER_SUBTLE, highlightthickness=1,
        ).pack(fill=tk.X, padx=4, pady=(0, 10))

        self.se_table_hdrs: dict[str, tuple[tk.Frame, tk.Frame, tk.Label, tk.Label]] = {}

        def _make_se_box(key: str, title_text: str) -> tk.Frame:
            box = tk.Frame(self.stats_eval_inner, bg=BG_PANEL, highlightbackground="#065F46", highlightthickness=1)
            box.pack(fill=tk.X, padx=4, pady=(2, 12))
            hdr = tk.Frame(box, bg="#1E293B")
            hdr.pack(fill=tk.X)
            badge = tk.Label(hdr, text="OK", bg=BADGE_OK_BG, fg=OK_FG, font=("Segoe UI", 10, "bold"), padx=12, pady=4)
            badge.pack(side=tk.LEFT, padx=(10, 6), pady=5)
            title_lbl = tk.Label(
                hdr, text=f"\u200f{title_text}",
                bg="#1E293B", fg=GOLD, font=("Segoe UI", 11, "bold"), anchor="e", padx=14, pady=8,
            )
            title_lbl.pack(side=tk.RIGHT, fill=tk.X, expand=True)
            self.se_table_hdrs[key] = (box, hdr, badge, title_lbl)
            return box

        # Watchdog 1: Roles + Evolving (Live ATK% Identity + T1..T7 averages)
        se_b1 = _make_se_box("roles", "1. مراقبة هوية الأدوار الـ 5 + المتطور (المستهدف مقابل الفعلي + متوسطات T1..T7)")
        se_c1 = [
            ("st",   "الحالة",        54),
            ("mxd",  "أكبر انحراف",   76),
            ("mnd",  "متوسط انحراف",  80),
            ("t7",   "T7",            76),
            ("t6",   "T6",            76),
            ("t5",   "T5",            76),
            ("t4",   "T4",            76),
            ("t3",   "T3",            76),
            ("t2",   "T2",            76),
            ("t1",   "T1",            76),
            ("act",  "الفعلي%",       72),
            ("trg",  "المستهدف%",     76),
            ("b0",   "مرجع T1",       72),
            ("role", "الدور",        100),
        ]
        self.se_role_tree = ttk.Treeview(se_b1, columns=[c[0] for c in se_c1], show="headings", style="WinPath.Treeview", height=7)
        for cid, htxt, cw in se_c1:
            self.se_role_tree.heading(cid, text=f"\u200f{htxt}")
            self.se_role_tree.column(cid, width=cw, minwidth=46, anchor=tk.CENTER, stretch=True)
        _style_wp_tree(self.se_role_tree)
        self.se_role_tree.pack(fill=tk.X, padx=10, pady=8)

        # Watchdog 2: 10 Elements Fairness + ±3.0% Zero-Sum Tilt + 0 Duplicates in (Element x Tier)
        se_b2 = _make_se_box("elems", "2. مراقبة عدالة العناصر الـ 10 وبصمة ±3.0% الصفرية (0% فرق ميزانية + 0 تكرار في العنصر×التاير)")
        se_c2 = [
            ("st",   "الحالة",         58),
            ("dups", "تكرار عنصر×تاير", 104),
            ("mxd",  "أكبر انحراف",    86),
            ("mnd",  "متوسط انحراف",   88),
            ("tot",  "متوسط المجموع",  96),
            ("df",   "متوسط الدفاع",   92),
            ("atk",  "متوسط الهجوم",   92),
            ("tilt", "بصمة العنصر E",  96),
            ("el",   "العنصر",        104),
        ]
        self.se_elem_tree = ttk.Treeview(se_b2, columns=[c[0] for c in se_c2], show="headings", style="WinPath.Treeview", height=11)
        for cid, htxt, cw in se_c2:
            self.se_elem_tree.heading(cid, text=f"\u200f{htxt}")
            self.se_elem_tree.column(cid, width=cw, minwidth=50, anchor=tk.CENTER, stretch=True)
        _style_wp_tree(self.se_elem_tree)
        self.se_elem_tree.pack(fill=tk.X, padx=10, pady=8)

        # Watchdog 3: 10 Tribes Fairness (0% Neutrality + 0 Duplicates in Tribe x Tier)
        se_b3 = _make_se_box("tribes", "3. مراقبة عدالة العشائر الـ 10 (حياد 0% تام + 0 تكرار في العشيرة×التاير)")
        se_c3 = [
            ("st",   "الحالة",          58),
            ("dups", "تكرار عشيرة×تاير", 110),
            ("mxd",  "أكبر انحراف",     88),
            ("mnd",  "متوسط انحراف",    90),
            ("tot",  "متوسط المجموع",   98),
            ("df",   "متوسط الدفاع",    94),
            ("atk",  "متوسط الهجوم",    94),
            ("tr",   "العشيرة",        120),
        ]
        self.se_tribe_tree = ttk.Treeview(se_b3, columns=[c[0] for c in se_c3], show="headings", style="WinPath.Treeview", height=11)
        for cid, htxt, cw in se_c3:
            self.se_tribe_tree.heading(cid, text=f"\u200f{htxt}")
            self.se_tribe_tree.column(cid, width=cw, minwidth=50, anchor=tk.CENTER, stretch=True)
        _style_wp_tree(self.se_tribe_tree)
        self.se_tribe_tree.pack(fill=tk.X, padx=10, pady=8)

        # Watchdog 4: 150 Barriers (T1..T7, ATK=0, +25% Linear Scaling, 0 Element x Tier Dups)
        se_b4 = _make_se_box("bars", "4. مراقبة الدروع الـ 150 (ATK=0 + تصاعد +25% خطي 32..80 + صفر تكرار داخل العنصر×التاير)")
        se_c4 = [
            ("st",     "الحالة",         58),
            ("dups",   "تكرار عنصر×تاير", 104),
            ("ab_def", "دفاع A/B",       96),
            ("rg_def", "دفاع عادي",     110),
            ("avg_d",  "متوسط الدفاع",   92),
            ("base_d", "الأساس النظري",  96),
            ("atk0",   "هجوم=0؟",        72),
            ("cnt",    "العدد",          64),
            ("tier",   "التاير",         84),
        ]
        self.se_bar_tree = ttk.Treeview(se_b4, columns=[c[0] for c in se_c4], show="headings", style="WinPath.Treeview", height=8)
        for cid, htxt, cw in se_c4:
            self.se_bar_tree.heading(cid, text=f"\u200f{htxt}")
            self.se_bar_tree.column(cid, width=cw, minwidth=48, anchor=tk.CENTER, stretch=True)
        _style_wp_tree(self.se_bar_tree)
        self.se_bar_tree.pack(fill=tk.X, padx=10, pady=8)

        # Watchdog 5: 80 Evolving Monsters (S1 100% / S2 150% / S3 200% across T1..T4)
        se_b5 = _make_se_box("evos", "5. مراقبة الوحوش المتطورة الـ 80 (S1=100%  •  S2=150%  •  S3=200% — تصاعد صارم T1 < T2 < T3 < T4)")
        se_c5 = [
            ("st",   "الحالة",               62),
            ("mono", "تصاعد S1<S2<S3",      116),
            ("s3",   "S3 النهائي (200%)",   155),
            ("s2",   "S2 التطور 1 (150%)",  155),
            ("s1",   "S1 الأساس (100%)",    155),
            ("cnt",  "العدد",                70),
            ("tier", "التاير",               90),
        ]
        self.se_evo_tree = ttk.Treeview(se_b5, columns=[c[0] for c in se_c5], show="headings", style="WinPath.Treeview", height=5)
        for cid, htxt, cw in se_c5:
            self.se_evo_tree.heading(cid, text=f"\u200f{htxt}")
            self.se_evo_tree.column(cid, width=cw, minwidth=50, anchor=tk.CENTER, stretch=True)
        _style_wp_tree(self.se_evo_tree)
        self.se_evo_tree.pack(fill=tk.X, padx=10, pady=8)

        # Watchdog 6: Hard Laws & Global Repeat Cap (<= 4) + Budget Accuracy (<= ±1)
        se_b6 = _make_se_box("laws", "6. مراقبة القوانين الرياضية الحاكمة للمعادلة (سقف التكرار ≤ 4 • دقة الميزانية ≤ ±1 • دقة الهوية)")
        se_c6 = [
            ("st",   "الحالة",         70),
            ("std",  "المعيار المقفول", 180),
            ("act",  "القيمة الفعلية",  280),
            ("law",  "القانون المعماري", 360),
        ]
        self.se_laws_tree = ttk.Treeview(se_b6, columns=[c[0] for c in se_c6], show="headings", style="WinPath.Treeview", height=6)
        for cid, htxt, cw in se_c6:
            self.se_laws_tree.heading(cid, text=f"\u200f{htxt}")
            self.se_laws_tree.column(cid, width=cw, minwidth=60, anchor=tk.CENTER, stretch=True)
        _style_wp_tree(self.se_laws_tree)
        self.se_laws_tree.pack(fill=tk.X, padx=10, pady=8)

        self.main_tab_frames["stats_eval"] = fr_stats_eval

        # 12. Evolving Monsters Full Inspector Tab (80/80 — S1 / S2 / S3)
        self._build_evolving_tab()

        # 13. Effects Charter 5-Section Tab (Docs/effects_charter.json)
        self._build_effects_charter_tab()

        def on_mousewheel(evt) -> None:
            cv_map = {
                "overview": self.overview_canvas,
                "elements": self.elem_canvas,
                "tribes": self.tribe_canvas,
                "spells": self.spells_canvas,
                "covenants": self.covenants_canvas,
                "leaders": self.leaders_canvas,
                "environments": self.envs_canvas,
                "el_vs_tr": self.evt_canvas,
                "win_paths": self.win_paths_canvas,
                "stats_eval": self.stats_eval_canvas,
            }
            active_cv = cv_map.get(self.active_main_tab)
            if active_cv is not None:
                active_cv.yview_scroll(int(-1 * (evt.delta / 120)), "units")

        self.root.bind_all("<MouseWheel>", on_mousewheel)

    def select_main_tab(self, key: str) -> None:
        if key not in self.main_tab_frames:
            key = "elements"
        self.active_main_tab = key
        for fr in self.main_tab_frames.values():
            fr.pack_forget()
        self.main_tab_frames[key].pack(fill=tk.BOTH, expand=True)
        self._style_main_tab_buttons()
        if key == "ability_tuning":
            self._render_tuning_table()
        self._save_tuning_progress()

    def _style_main_tab_buttons(self) -> None:
        all_elem_ok = all(self.elem_ok_map.values())
        all_tribe_ok = all(self.tribe_ok_map.values())
        ok_lookup = {
            "overview": self.other_ok_map["overview"],
            "elements": all_elem_ok,
            "tribes": all_tribe_ok,
            "spells": self.other_ok_map["spells"],
            "covenants": self.other_ok_map["covenants"],
            "leaders": self.other_ok_map["leaders"],
            "environments": self.other_ok_map["environments"],
            "win_paths": self.other_ok_map.get("win_paths", True),
            "stats_eval": self.other_ok_map.get("stats_eval", True),
            "evolving": self.other_ok_map.get("evolving", True),
        }
        for m_key, m_ar in MAIN_TABS:
            is_sel = (m_key == self.active_main_tab)
            btn = self.main_tab_buttons[m_key]
            if m_key in ("rules", "duplicates", "el_vs_tr", "ability_tuning", "effects_charter"):
                bg = "#1E293B" if is_sel else BG_PANEL
                fg = GOLD if is_sel else "#CBD5E1"
                lbl = m_ar
            else:
                ok_flag = ok_lookup.get(m_key, True)
                ok_bg = "#0E4A3D" if is_sel else OK_BG
                ok_fg = "#6EE7B7" if is_sel else OK_FG
                bad_bg = "#611920" if is_sel else FAIL_BG
                bad_fg = "#FECACA" if is_sel else FAIL_FG
                bg = ok_bg if ok_flag else bad_bg
                fg = ok_fg if ok_flag else bad_fg
                lbl = f"{m_ar} {'OK' if ok_flag else 'FAIL'}"
            btn.config(
                text=lbl,
                bg=bg,
                fg=fg,
                highlightthickness=2 if is_sel else 1,
                highlightbackground=GOLD if is_sel else BORDER_SUBTLE,
            )

    # --- Ability Tuning Progress Persistence (Docs\tuning_progress.json — 100% separate from engine JSONs) ---
    def _load_tuning_progress(self) -> None:
        self._saved_last_tab = None
        if os.path.exists(CARD_PROPOSALS_JSON):
            try:
                with open(CARD_PROPOSALS_JSON, "r", encoding="utf-8") as f:
                    pdata = json.load(f)
                self._tuning_proposals = {int(k): v for k, v in pdata.get("proposals", {}).items()}
            except Exception:
                self._tuning_proposals = {}
        if not os.path.exists(TUNING_PROGRESS_JSON):
            return
        try:
            with open(TUNING_PROGRESS_JSON, "r", encoding="utf-8") as f:
                data = json.load(f)
            self._tuning_approved_ids = {int(x) for x in data.get("approved_ids", [])}
            self._tuning_last_card_id = int(data.get("last_card_id", 0) or 0)
            self._saved_last_tab = data.get("last_tab")
            fl = data.get("last_filters") or {}
            self._tuning_type = fl.get("type", "monster")
            self._tuning_playstyle = fl.get("playstyle", "all")
            self._tuning_tribe = fl.get("tribe", "all")
            self._tuning_element = fl.get("element", "all")
            self._tuning_role = fl.get("role", "all")
            self._tuning_tier = fl.get("tier", "all")
            self._tuning_sf_var.set(fl.get("subfaction", "الكل"))
            self._tuning_search_var.set(fl.get("search", ""))
        except Exception:
            pass

    def _save_tuning_progress(self) -> None:
        if getattr(self, "_tuning_loading_state", False):
            return
        try:
            payload = {
                "approved_ids": sorted(self._tuning_approved_ids),
                "last_tab": self.active_main_tab,
                "last_card_id": int(self._tuning_last_card_id or 0),
                "last_filters": {
                    "type": self._tuning_type,
                    "playstyle": self._tuning_playstyle,
                    "tribe": self._tuning_tribe,
                    "element": self._tuning_element,
                    "role": self._tuning_role,
                    "tier": self._tuning_tier,
                    "subfaction": self._tuning_sf_var.get().lstrip("✅🔴 ").strip() or "الكل",
                    "search": self._tuning_search_var.get(),
                },
            }
            with open(TUNING_PROGRESS_JSON, "w", encoding="utf-8") as f:
                json.dump(payload, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def _refresh_approved_duplicates(self) -> None:
        app_set = self._tuning_approved_ids if self._dup_approved_only.get() else None
        self._dup_data = analyze_engine_duplicates(approved_ids=app_set)
        self._dup_lookup = build_duplicate_lookup(approved_ids=self._tuning_approved_ids)
        self._render_duplicates_table()

    def _toggle_card_approved_by_id(self, cid: int) -> None:
        if cid in self._tuning_approved_ids:
            self._tuning_approved_ids.remove(cid)
        else:
            self._tuning_approved_ids.add(cid)
        self._tuning_last_card_id = cid
        self._save_tuning_progress()
        self._refresh_approved_duplicates()
        self._render_tuning_table()

    def _toggle_selected_card_approved(self) -> None:
        sel = self.tuning_tree.selection()
        if not sel:
            return
        idx = int(sel[0])
        if 0 <= idx < len(self._tuning_displayed_cards):
            self._toggle_card_approved_by_id(int(self._tuning_displayed_cards[idx]["id"]))

    def _on_tuning_tree_click(self, evt) -> None:
        region = self.tuning_tree.identify_region(evt.x, evt.y)
        if region != "cell":
            return
        col = self.tuning_tree.identify_column(evt.x)
        # 'approved' is the 11th column (#11) in cols_t
        if col == "#11":
            row_id = self.tuning_tree.identify_row(evt.y)
            if row_id != "":
                idx = int(row_id)
                if 0 <= idx < len(self._tuning_displayed_cards):
                    self._toggle_card_approved_by_id(int(self._tuning_displayed_cards[idx]["id"]))
                    return "break"

    # --- Ability Tuning Tab Handlers & Renderers ---
    def _set_tuning_filter(self, axis: str, val: str) -> None:
        if axis == "type":
            self._tuning_type = val
        elif axis == "playstyle":
            self._tuning_playstyle = val
        elif axis == "tribe":
            self._tuning_tribe = val
            self._tuning_sf_var.set("الكل")
        elif axis == "element":
            self._tuning_element = val
        elif axis == "role":
            self._tuning_role = val
        elif axis == "tier":
            self._tuning_tier = val
        elif axis == "win_path":
            self._tuning_win_path = val
        self._save_tuning_progress()
        self._render_tuning_table()

    def _reset_tuning_filters(self) -> None:
        self._tuning_type = "monster"
        self._tuning_playstyle = "all"
        self._tuning_tribe = "all"
        self._tuning_element = "all"
        self._tuning_role = "all"
        self._tuning_tier = "all"
        self._tuning_win_path = "all"
        self._tuning_sf_var.set("الكل")
        self._tuning_search_var.set("")
        self._save_tuning_progress()
        self._render_tuning_table()

    def _on_tuning_card_select(self, _evt=None) -> None:
        sel = self.tuning_tree.selection()
        if not sel:
            return
        idx = int(sel[0])
        if idx < 0 or idx >= len(self._tuning_displayed_cards):
            return
        c = self._tuning_displayed_cards[idx]
        cid = int(c["id"])
        self._tuning_last_card_id = cid
        self._save_tuning_progress()
        is_app = cid in self._tuning_approved_ids
        self.tuning_approve_btn.config(
            text=("✅ تمت الموافقة (اضغط للإلغاء)" if is_app else "⬜ موافق على البطاقة"),
            bg=("#166534" if is_app else "#334155"),
            fg=("#DCFCE7" if is_app else "#F8FAFC"),
        )
        res = inspect_single_card_duplicates(c, self._dup_lookup)
        el_ar = ELEM_AR_MAP.get(c.get("element_name", ""), "")
        tr_ar = dict(TRIBES_ORDER).get(c.get("tribe_name", ""), "")
        sf_ar = str(c.get("visual_family_ar") or "")
        meta_parts = [x for x in (el_ar, tr_ar, sf_ar) if x]
        meta_s = " • ".join(meta_parts) if meta_parts else "—"
        t_val = int(c.get("tier", 0) or 0)
        m_val = int(c.get("mana", 0) or 0)
        hdr = f"\u200f#{c['id']}   |   {meta_s}   |   " + (f"تاير {t_val} / " if t_val > 0 else "") + f"{m_val} مانا"
        self.tuning_insp_hdr.config(text=hdr)

        def _fill_insp_box(txt_w: tk.Text, badge_w: tk.Label, lines: list[str], label_prefix: str = "", badge_prefix: str = "", is_stats: bool = False) -> None:
            statuses = []
            txt_w.configure(state=tk.NORMAL)
            txt_w.delete("1.0", tk.END)
            for i, ln in enumerate(lines, 1):
                clean = ln.lstrip("• ").strip()
                if "  ←  " in clean:
                    b, s = clean.split("  ←  ", 1)
                    b, s = b.strip(), s.strip()
                else:
                    b, s = clean, ""
                if i > 1:
                    txt_w.insert(tk.END, "\n\n", "rtl")
                if is_stats:
                    txt_w.insert(tk.END, f"\u200f{b}", "st")
                elif label_prefix and "لا يوجد" not in b:
                    tag_k = ("p1" if i == 1 else "p2") if label_prefix == "باسف" else ("s1" if i == 1 else "s2")
                    hdr_lbl = ("خيار A" if i == 1 else "خيار B") if label_prefix == "خيار" else f"{label_prefix} {i}"
                    txt_w.insert(tk.END, f"\u200f▪ {hdr_lbl}\n", tag_k)
                    txt_w.insert(tk.END, f"\u200f{b}", "rtl")
                else:
                    txt_w.insert(tk.END, f"\u200f{b}", "rtl")
                if s:
                    if badge_prefix and len(lines) > 1:
                        s = f"({badge_prefix}{i}) {s}"
                    statuses.append(s)
            txt_w.tag_add("rtl_align", "1.0", tk.END)
            txt_w.configure(state=tk.DISABLED)
            stat_txt = "   |   ".join(statuses) if statuses else "—"
            fg = FAIL_FG if any("🔴" in s for s in statuses) else ("#FDE68A" if any("🟡" in s for s in statuses) else (OK_FG if any("🟢" in s for s in statuses) else "#94A3B8"))
            badge_w.config(text=f"\u200f{stat_txt}", fg=fg)

        is_ab_card = any(str(a.get("kind", "")).startswith("arm_stance_") for a in c.get("actives", []))
        _fill_insp_box(self.tuning_insp_stats, self.tuning_insp_stats_badge, [res["stats"]], is_stats=True)
        _fill_insp_box(self.tuning_insp_pass,  self.tuning_insp_pass_badge,  res["passives"], label_prefix="باسف", badge_prefix="ب")
        _fill_insp_box(self.tuning_insp_act,   self.tuning_insp_act_badge,   res["actives"],  label_prefix=("خيار" if is_ab_card else "سكيل"), badge_prefix=("خ" if is_ab_card else "س"))

    def _format_passives_str(self, passives: list) -> str:
        if not passives:
            return "—"
        items = []
        for p in passives:
            k = str(p.get("kind", ""))
            v1 = p.get("v1", "")
            pct = p.get("pct", "")
            if pct != "" and pct is not None:
                items.append(f"{k}({pct}%)")
            elif v1 != "" and v1 is not None and v1 != 0:
                items.append(f"{k}({v1})")
            else:
                items.append(f"{k}")
        return " + ".join(items)

    def _format_actives_str(self, actives: list) -> str:
        if not actives:
            return "—"
        items = []
        for a in actives:
            k = str(a.get("kind", ""))
            cost = a.get("cost", 0)
            v1 = a.get("v1", "")
            if v1 != "" and v1 is not None and v1 != 0:
                items.append(f"[{cost}M] {k}({v1})")
            else:
                items.append(f"[{cost}M] {k}")
        return " + ".join(items)

    def _format_ops_summary(self, c: dict) -> str:
        ops = c.get("ops", {})
        if c.get("is_barrier"):
            return "درع استفزاز (هجوم: 0) + موقف مخفي"
        if c.get("is_evolving"):
            cond = ops.get("evo_cond", "")
            return f"متطور [3 مراحل] | شرط: {cond}"
        p_cnt = c.get("p_cnt", 0)
        a_cnt = c.get("a_cnt", 0)
        if p_cnt == 0 and a_cnt == 0:
            return "موقف مخفي فقط (بدون قدرات)"
        ps_name = dict(PLAYSTYLES_ORDER).get(c.get("playstyle_name", ""), "")
        return f"{p_cnt} باسف + {a_cnt} سكيل نشط" + (f" ({ps_name})" if ps_name else "")

    def _render_tuning_table(self) -> None:
        if not hasattr(self, "raw_cards_cache") or not self.raw_cards_cache:
            self.raw_cards_cache = load_unity_cards()
        cards = self.raw_cards_cache
        app_ids = self._tuning_approved_ids

        def _match_type(c: dict, tp: str) -> bool:
            ct, ib, ie = c["type"], c["is_barrier"], c["is_evolving"]
            if tp == "all": return True
            if tp == "monster": return ct == "monster" and not ib and not ie
            if tp == "barrier": return ib
            if tp == "evolving": return ie
            if tp == "ab_monster":
                return ct == "monster" and any(str(a.get("kind", "")).startswith("arm_stance_") for a in c.get("actives", []))
            return ct == tp

        def _frame_color(subset: list[dict]) -> str:
            if not subset:
                return "#334155"  # Neutral gray if 0 cards in this branch
            return "#22C55E" if all(int(x["id"]) in app_ids for x in subset) else "#EF4444"

        def _style_framed_group(btns: dict, cur: str, sel_bg: str, sel_fg: str, subset_fn) -> None:
            for k, (frm, b) in btns.items():
                sel = (k == cur)
                frm.config(bg=_frame_color(subset_fn(k)))
                b.config(bg="#2563EB" if sel else BG_PANEL, fg="#FFFFFF" if sel else "#CBD5E1")

        # Cascading branch pools: Type -> Playstyle -> Tribe -> Element -> Role / Tier -> Sub-Faction
        _style_framed_group(self.tuning_type_btns, self._tuning_type, "#1E3A5F", GOLD,
                            lambda k: [c for c in cards if _match_type(c, k)])
        pool_tp = [c for c in cards if _match_type(c, self._tuning_type)]

        # When viewing a category that doesn't use an axis (e.g. Environments), check full game cards so all unfinished axes stay RED (only finished branches turn GREEN!)
        is_env_view = (self._tuning_type == "environment")

        base_frame_pool = cards
        _style_framed_group(self.tuning_ps_btns, self._tuning_playstyle, "#2E1065", "#E9D5FF",
                            lambda k: base_frame_pool if k == "all" else ([c for c in base_frame_pool if c.get("playstyle_name") == k] or [c for c in cards if c.get("playstyle_name") == k]))
        pool_ps = pool_tp if self._tuning_playstyle == "all" else [c for c in pool_tp if c.get("playstyle_name") == self._tuning_playstyle]

        _style_framed_group(self.tuning_tr_btns, self._tuning_tribe, "#0F3A2E", OK_FG,
                            lambda k: base_frame_pool if k == "all" else ([c for c in base_frame_pool if c.get("tribe_name") == k] or [c for c in cards if c.get("tribe_name") == k]))
        pool_tr = pool_ps if self._tuning_tribe == "all" else [c for c in pool_ps if c.get("tribe_name") == self._tuning_tribe]

        _style_framed_group(self.tuning_elem_btns, self._tuning_element, "#3B2809", GOLD,
                            lambda k: base_frame_pool if k == "all" else ([c for c in base_frame_pool if c.get("element_name") == k] or [c for c in cards if c.get("element_name") == k]))
        pool_el = pool_tr if self._tuning_element == "all" else [c for c in pool_tr if c.get("element_name") == self._tuning_element]

        _style_framed_group(self.tuning_role_btns, self._tuning_role, "#0F2942", "#38BDF8",
                            lambda k: base_frame_pool if k == "all" else ([c for c in base_frame_pool if c.get("role_name") == k] or [c for c in cards if c.get("role_name") == k]))
        pool_rl = pool_el if self._tuning_role == "all" else [c for c in pool_el if c.get("role_name") == self._tuning_role]

        _style_framed_group(self.tuning_tier_btns, self._tuning_tier, "#3B2809", GOLD,
                            lambda k: base_frame_pool if k == "all" else ([c for c in base_frame_pool if str(c.get("tier", "")) == k] or [c for c in cards if str(c.get("tier", "")) == k]))
        pool_ti_raw = pool_rl if self._tuning_tier == "all" else [c for c in pool_rl if str(c.get("tier", "")) == self._tuning_tier]

        _style_framed_group(self.tuning_wp_btns, self._tuning_win_path, "#0E4A3D", "#6EE7B7",
                            lambda k: base_frame_pool if k == "all" else ([c for c in base_frame_pool if c.get("win_path") == k] or [c for c in cards if c.get("win_path") == k]))
        pool_ti = pool_ti_raw if self._tuning_win_path == "all" else [c for c in pool_ti_raw if c.get("win_path") == self._tuning_win_path]

        # Populate Sub-Faction Combobox with ✅ / 🔴 status prefixes + green/red outer frame
        if self._tuning_tribe != "all" and self._tuning_tribe in self.subfactions_map:
            raw_sfs = [ar for ar, _ in self.subfactions_map[self._tuning_tribe]]
        else:
            raw_sfs = [ar for subs in self.subfactions_map.values() for ar, _ in subs]
        sf_opts = ["الكل"]
        for sf_name in raw_sfs:
            sf_sub = [c for c in pool_ti if str(c.get("visual_family_ar") or "") == sf_name]
            if not sf_sub:
                sf_opts.append(sf_name)
            elif all(int(x["id"]) in app_ids for x in sf_sub):
                sf_opts.append(f"✅ {sf_name}")
            else:
                sf_opts.append(f"🔴 {sf_name}")
        self.tuning_sf_combo["values"] = sf_opts
        cur_sf_clean = self._tuning_sf_var.get().lstrip("✅🔴 ").strip() or "الكل"
        matched_sf_disp = next((opt for opt in sf_opts if opt.lstrip("✅🔴 ").strip() == cur_sf_clean), "الكل")
        self._tuning_sf_var.set(matched_sf_disp)
        cur_sf = matched_sf_disp.lstrip("✅🔴 ").strip()

        pool_sf = pool_ti if cur_sf == "الكل" else [c for c in pool_ti if str(c.get("visual_family_ar") or "") == cur_sf]
        self.tuning_sf_frame.config(bg=_frame_color(cards if is_env_view else (pool_sf or cards)))

        q = self._tuning_search_var.get().strip().lower()
        filtered = []
        uniq_cnt = eff_cnt = exact_cnt = app_shown = 0
        ps_ar_map = dict(PLAYSTYLES_ORDER)
        tr_ar_map = dict(TRIBES_ORDER)
        rl_ar_map = dict(ROLE_DEFS)

        hide_approved = bool(getattr(self, "_tuning_hide_approved_var", None) and self._tuning_hide_approved_var.get())
        for c in pool_sf:
            if hide_approved and int(c["id"]) in app_ids:
                continue
            passives_str = self._format_passives_str(c.get("passives", []))
            actives_str = self._format_actives_str(c.get("actives", []))
            if q:
                st = f"{c['id']} {c.get('name','')} {c.get('element_name','')} {c.get('tribe_name','')} {c.get('visual_family_ar','')} {passives_str} {actives_str}".lower()
                if q not in st:
                    continue
            filtered.append(c)

        self._tuning_displayed_cards = filtered
        for item in self.tuning_tree.get_children():
            self.tuning_tree.delete(item)

        restore_iid = None
        for idx, c in enumerate(filtered):
            cid = int(c["id"])
            if cid == self._tuning_last_card_id:
                restore_iid = str(idx)
            is_app = cid in app_ids
            if is_app:
                app_shown += 1

            el_ar = ELEM_AR_MAP.get(c.get("element_name", ""), "") or "—"
            tr_ar = tr_ar_map.get(c.get("tribe_name", ""), "") or "—"
            sf_ar = str(c.get("visual_family_ar") or "—")
            ps_ar = ps_ar_map.get(c.get("playstyle_name", ""), "") or "—"
            rl_ar = rl_ar_map.get(c.get("role_name", ""), "") or ("متطور" if c.get("is_evolving") else ("درع" if c.get("is_barrier") else "—"))
            t_lbl = f"T{c.get('tier', 0)}" if int(c.get("tier", 0) or 0) > 0 else "—"

            # Exact locked ability quota for this card
            has_ab = any(str(a.get("kind", "")).startswith("arm_stance_") for a in c.get("actives", []))
            if c.get("type") == "environment":
                quota_s = "هالة بيئة دائمة (1M)"
            elif c.get("type") == "spell":
                quota_s = f"سحر ({c.get('mana', 0)}M)"
            elif c.get("type") == "covenant":
                quota_s = f"عهد ({c.get('mana', 0)}M)"
            elif c.get("type") == "leader":
                quota_s = "قائد (75% عشيرة + 25% فصيلة)"
            elif c.get("is_barrier"):
                quota_s = f"درع: {c.get('p_cnt', 0)} باسف" + (" + A/B" if has_ab else "")
            elif has_ab:
                quota_s = "خيار A/B فقط"
            else:
                quota_s = f"{c.get('p_cnt', 0)} باسف + {c.get('a_cnt', 0)} سكيل"

            d_tag, d_txt = check_card_uniqueness(c, self._dup_lookup)
            if d_tag == "uniq":
                uniq_cnt += 1
            elif d_tag == "eff_dup":
                eff_cnt += 1
            else:
                exact_cnt += 1

            row_tag = "approved_row" if is_app else d_tag
            has_prop = cid in self._tuning_proposals
            app_lbl = "✅ موافق" if is_app else ("📝 مقترح" if has_prop else "⬜ باقي")
            wp_ar_map = {"Playstyle": "أسلوب", "Element": "عنصر", "Tribe": "عشيرة"}
            wp_ar = wp_ar_map.get(str(c.get("win_path") or ""), "—")
            self.tuning_tree.insert(
                "", tk.END, iid=str(idx),
                values=(f"\u200f{d_txt}", f"\u200f{quota_s}", t_lbl, rl_ar, wp_ar, ps_ar, f"\u200f{sf_ar}", tr_ar, el_ar, f"#{cid}", app_lbl),
                tags=(row_tag,),
            )

        # Auto-fit every column width and pin all columns flush to the RIGHT wall (extra space on the LEFT)
        self._tuning_col_widths = None
        try:
            f_cell = tkfont.Font(family="Segoe UI", size=9)
            f_hdr  = tkfont.Font(family="Segoe UI", size=9, weight="bold")
            cols_order = self.tuning_tree["columns"]
            max_w = [f_hdr.measure(self.tuning_tree.heading(col, "text")) + 24 for col in cols_order]
            for iid in self.tuning_tree.get_children()[:150]:
                vals = self.tuning_tree.item(iid, "values")
                for ci, v in enumerate(vals):
                    w = f_cell.measure(str(v)) + 24
                    if w > max_w[ci]:
                        max_w[ci] = w
            self._tuning_col_widths = [min(340, max(54, w)) for w in max_w]
            self._fit_tuning_tree_right()
        except Exception:
            pass

        if restore_iid is not None:
            self.tuning_tree.selection_set(restore_iid)
            self.tuning_tree.see(restore_iid)
            self._on_tuning_card_select()

        self.tuning_kpi_lbl.config(
            text=f"\u200fالتقدم الكلي: ✅ {len(app_ids)} / {len(cards)}   |   📝 اقتراحات محفوظة: {len(self._tuning_proposals)}   |   النتائج: {len(filtered)} (موافق: {app_shown})   |   🟢 فريد: {uniq_cnt}   |   🟡 تأثير مكرر: {eff_cnt}   |   🔴 مكرر بالملّي: {exact_cnt}   (اضغط مرتين لكتابة اقتراح)"
        )

    def _save_card_proposals(self) -> None:
        try:
            payload = {
                "updated_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "count": len(self._tuning_proposals),
                "proposals": {str(k): v for k, v in sorted(self._tuning_proposals.items())},
            }
            with open(CARD_PROPOSALS_JSON, "w", encoding="utf-8") as f:
                json.dump(payload, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def _open_tuning_proposal_popup(self, _evt=None) -> None:
        sel = self.tuning_tree.selection()
        if not sel:
            return
        idx = int(sel[0])
        if idx < 0 or idx >= len(self._tuning_displayed_cards):
            return
        c = self._tuning_displayed_cards[idx]
        cid = int(c["id"])
        tp = c.get("type", "monster")
        el_ar = ELEM_AR_MAP.get(c.get("element_name", ""), "")
        tr_ar = dict(TRIBES_ORDER).get(c.get("tribe_name", ""), "")
        sf_ar = str(c.get("visual_family_ar") or "")
        ps_ar = dict(PLAYSTYLES_ORDER).get(c.get("playstyle_name", ""), "")
        rl_ar = dict(ROLE_DEFS).get(c.get("role_name", ""), "")
        atk_v, def_v, t_v = self._dup_lookup.get("card_stats", {}).get(cid, (0, 0, int(c.get("tier", 0) or 0)))

        existing = self._tuning_proposals.get(cid, {})
        if self._examples_popup is not None and self._examples_popup.winfo_exists():
            self._examples_popup.destroy()

        pop = tk.Toplevel(self.root)
        self._examples_popup = pop
        pop.title(f"اقتراح تعديل البطاقة #{cid}")
        pop.geometry("700x560")
        pop.configure(bg=BG_PANEL)
        pop.transient(self.root)

        hdr_meta = " • ".join(x for x in [f"#{cid}", el_ar, tr_ar, sf_ar, ps_ar, rl_ar, (f"T{t_v}" if t_v else "")] if x)
        tk.Label(pop, text=f"\u200f📝 اقتراح تعديل:  {hdr_meta}", bg=BG_DARK, fg=GOLD, font=("Segoe UI", 10, "bold"), pady=10, padx=12).pack(fill=tk.X)

        body = tk.Frame(pop, bg=BG_PANEL)
        body.pack(fill=tk.BOTH, expand=True, padx=16, pady=10)

        p_entries: list[tk.Text] = []
        a_entries: list[tk.Text] = []
        single_entry: tk.Text | None = None
        atk_var = tk.StringVar(value=str(existing.get("proposed_atk", atk_v)))
        def_var = tk.StringVar(value=str(existing.get("proposed_def", def_v)))

        def _mk_box(label_txt: str, fg_col: str, init_val: str = "", h: int = 3) -> tk.Text:
            tk.Label(body, text=f"\u200f{label_txt}:", bg=BG_PANEL, fg=fg_col, font=("Segoe UI", 9, "bold"), anchor="e").pack(fill=tk.X, pady=(6, 2))
            t = tk.Text(body, height=h, bg=BG_DARK, fg="#F8FAFC", insertbackground=GOLD, font=("Segoe UI", 10),
                        wrap=tk.WORD, relief=tk.FLAT, padx=10, pady=6, highlightbackground=BORDER_SUBTLE, highlightthickness=1)
            t.tag_configure("r", justify="right")
            if init_val:
                t.insert("1.0", init_val, "r")
            t.pack(fill=tk.X)
            return t

        if tp == "monster":
            # Stats row (ATK / DEF)
            st_row = tk.Frame(body, bg=BG_PANEL)
            st_row.pack(fill=tk.X, pady=(0, 6))
            tk.Label(st_row, text=f"\u200fالهجوم (الحالي {atk_v}):", bg=BG_PANEL, fg=GOLD, font=("Segoe UI", 9, "bold")).pack(side=tk.RIGHT, padx=(0, 4))
            tk.Entry(st_row, textvariable=atk_var, width=8, bg=BG_DARK, fg="#F8FAFC", insertbackground=GOLD, justify=tk.CENTER, font=("Segoe UI", 10, "bold"), relief=tk.FLAT, highlightbackground=BORDER_SUBTLE, highlightthickness=1).pack(side=tk.RIGHT, padx=(0, 18))
            tk.Label(st_row, text=f"\u200fالدفاع (الحالي {def_v}):", bg=BG_PANEL, fg=GOLD, font=("Segoe UI", 9, "bold")).pack(side=tk.RIGHT, padx=(0, 4))
            tk.Entry(st_row, textvariable=def_var, width=8, bg=BG_DARK, fg="#F8FAFC", insertbackground=GOLD, justify=tk.CENTER, font=("Segoe UI", 10, "bold"), relief=tk.FLAT, highlightbackground=BORDER_SUBTLE, highlightthickness=1).pack(side=tk.RIGHT)

            has_ab = any(str(a.get("kind", "")).startswith("arm_stance_") for a in c.get("actives", []))
            p_n = int(c.get("p_cnt", 0) or 0)
            a_n = int(c.get("a_cnt", 0) or 0)
            prev_ps = existing.get("proposed_passives", [])
            prev_as = existing.get("proposed_actives", [])

            for i in range(p_n):
                p_entries.append(_mk_box(f"باسف {i + 1} المقترح", "#34D399" if i == 0 else "#38BDF8", prev_ps[i] if i < len(prev_ps) else "", h=2))
            if has_ab:
                a_entries.append(_mk_box("خيار A المقترح", "#FBBF24", prev_as[0] if len(prev_as) > 0 else "", h=2))
                a_entries.append(_mk_box("خيار B المقترح", "#FB7185", prev_as[1] if len(prev_as) > 1 else "", h=2))
            else:
                for i in range(a_n):
                    a_entries.append(_mk_box(f"سكيل {i + 1} المقترح (اكتب المانا والتأثير)", "#FBBF24" if i == 0 else "#FB7185", prev_as[i] if i < len(prev_as) else "", h=2))
        else:
            lbl_map = {"spell": "اقتراح تعديل بطاقة السحر", "covenant": "اقتراح تعديل العهد (الميزة والقيد)", "leader": "اقتراح تعديل القائد (75% عشيرة + 25% فصيلة)", "environment": "اقتراح تعديل البيئة"}
            single_entry = _mk_box(lbl_map.get(tp, "اقتراح التعديل"), "#38BDF8", existing.get("proposed_text", ""), h=6)

        notes_entry = _mk_box("ملاحظات إضافية للمناقشة (اختياري)", "#94A3B8", existing.get("notes", ""), h=2)

        btn_row = tk.Frame(pop, bg=BG_PANEL)
        btn_row.pack(fill=tk.X, padx=16, pady=(4, 12))

        def _do_save() -> None:
            rec = {
                "card_id": cid,
                "type": tp,
                "element": c.get("element_name", ""),
                "tribe": c.get("tribe_name", ""),
                "subfaction_ar": sf_ar,
                "playstyle": c.get("playstyle_name", ""),
                "role": c.get("role_name", ""),
                "tier": t_v,
                "mana": int(c.get("mana", 0) or 0),
                "current_atk": atk_v,
                "current_def": def_v,
                "notes": notes_entry.get("1.0", tk.END).strip(),
                "status": "pending",
                "updated_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            }
            if tp == "monster":
                rec["proposed_atk"] = atk_var.get().strip()
                rec["proposed_def"] = def_var.get().strip()
                rec["proposed_passives"] = [e.get("1.0", tk.END).strip() for e in p_entries]
                rec["proposed_actives"] = [e.get("1.0", tk.END).strip() for e in a_entries]
                combined_txt = " ".join(rec["proposed_passives"] + rec["proposed_actives"])
                el_warns = check_element_identity_conflicts(c.get("element_name", ""), combined_txt)
                if el_warns:
                    msg = "⚠️ تنبيه تعارض مع هوية العنصر:\n\n" + "\n".join(el_warns) + "\n\nهل تريد حفظ الاقتراح رغم التعارض؟"
                    if not messagebox.askyesno("تعارض هوية العنصر", msg, parent=pop):
                        return
            else:
                rec["proposed_text"] = single_entry.get("1.0", tk.END).strip() if single_entry else ""
            self._tuning_proposals[cid] = rec
            self._save_card_proposals()
            self._render_tuning_table()
            pop.destroy()

        def _do_delete() -> None:
            if cid in self._tuning_proposals:
                del self._tuning_proposals[cid]
                self._save_card_proposals()
                self._render_tuning_table()
            pop.destroy()

        tk.Button(btn_row, text="💾 حفظ الاقتراح", command=_do_save, bg="#166534", fg="#DCFCE7", font=("Segoe UI", 9, "bold"), relief=tk.FLAT, cursor="hand2", padx=18, pady=6).pack(side=tk.RIGHT, padx=(6, 0))
        if cid in self._tuning_proposals:
            tk.Button(btn_row, text="🗑️ مسح الاقتراح", command=_do_delete, bg="#7F1D1D", fg="#FECACA", font=("Segoe UI", 9, "bold"), relief=tk.FLAT, cursor="hand2", padx=14, pady=6).pack(side=tk.RIGHT, padx=(6, 0))
        tk.Button(btn_row, text="إلغاء", command=pop.destroy, bg="#334155", fg="#F8FAFC", font=("Segoe UI", 9, "bold"), relief=tk.FLAT, cursor="hand2", padx=14, pady=6).pack(side=tk.LEFT)

    def _fit_tuning_tree_right(self) -> None:
        widths = getattr(self, "_tuning_col_widths", None)
        if not widths:
            return
        cols_order = self.tuning_tree["columns"]
        avail = max(self.tuning_tree.winfo_width(), self.root.winfo_width() - 60)
        fixed_right = sum(widths[1:])
        left_w = max(widths[0], avail - fixed_right - 6)
        self.tuning_tree.column(cols_order[0], width=left_w, minwidth=widths[0], stretch=True)
        for ci in range(1, len(cols_order)):
            self.tuning_tree.column(cols_order[ci], width=widths[ci], minwidth=widths[ci], stretch=False)
        self.tuning_tree.xview_moveto(1.0)

    def _open_tuning_card_popup(self, _evt=None) -> None:
        sel = self.tuning_tree.selection()
        if not sel:
            return
        idx = int(sel[0])
        if idx < 0 or idx >= len(self._tuning_displayed_cards):
            return
        c = self._tuning_displayed_cards[idx]
        if self._examples_popup is not None and self._examples_popup.winfo_exists():
            self._examples_popup.destroy()

        pop = tk.Toplevel(self.root)
        self._examples_popup = pop
        pop.title(f"هيكلة وفحص الكارت #{c['id']} — {c.get('name', '')}")
        pop.geometry("760x560")
        pop.configure(bg=BG_PANEL)
        pop.transient(self.root)

        el_ar = ELEM_AR_MAP.get(c["element_name"], "") or "—"
        tr_ar = dict(TRIBES_ORDER).get(c["tribe_name"], c["tribe_name"]) if c["tribe_name"] else ""
        meta_str = f"#{c['id']}  |  {c.get('name', '')}  |  {el_ar}  |  {tr_ar}  |  T{c['tier']}  |  {c['mana']}M"

        tk.Label(
            pop, text=f"\u200f{meta_str}",
            bg=BG_DARK, fg=GOLD, font=("Segoe UI", 11, "bold"), pady=10,
        ).pack(fill=tk.X)

        txt_wrap = tk.Frame(pop, bg=BG_PANEL)
        txt_wrap.pack(fill=tk.BOTH, expand=True, padx=12, pady=8)

        txt = tk.Text(
            txt_wrap, bg=BG_DARK, fg="#F1F5F9", font=("Consolas", 10),
            wrap=tk.WORD, relief=tk.FLAT, padx=12, pady=10,
            highlightbackground=BORDER_SUBTLE, highlightthickness=1,
        )
        vsb = tk.Scrollbar(txt_wrap, orient="vertical", command=txt.yview)
        txt.configure(yscrollcommand=vsb.set)
        txt.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)

        txt.insert(tk.END, f"Card ID: #{c['id']}\n")
        txt.insert(tk.END, f"Name: {c.get('name', '')}\n")
        txt.insert(tk.END, f"Type: {c.get('type', '')} (is_barrier: {c['is_barrier']}, is_evolving: {c['is_evolving']})\n")
        txt.insert(tk.END, f"Element: {c.get('element_name', '')} | Tribe: {c.get('tribe_name', '')} | Playstyle: {c.get('playstyle_name', '')}\n")
        txt.insert(tk.END, f"Tier: {c['tier']} | Mana Cost: {c['mana']}\n")
        txt.insert(tk.END, f"Visual Family: {c.get('visual_family', '')} ({c.get('visual_family_ar', '')})\n\n")

        txt.insert(tk.END, "--- PASSIVES ---\n")
        if c.get("passives"):
            for i, p in enumerate(c["passives"], 1):
                txt.insert(tk.END, f"  {i}. {json.dumps(p, ensure_ascii=False, indent=2)}\n")
        else:
            txt.insert(tk.END, "  (None)\n")

        txt.insert(tk.END, "\n--- ACTIVES / SKILLS ---\n")
        if c.get("actives"):
            for i, a in enumerate(c["actives"], 1):
                txt.insert(tk.END, f"  {i}. {json.dumps(a, ensure_ascii=False, indent=2)}\n")
        else:
            txt.insert(tk.END, "  (None)\n")

        txt.insert(tk.END, "\n--- ENGINE OPS PAYLOAD ---\n")
        txt.insert(tk.END, json.dumps(c.get("ops", {}), ensure_ascii=False, indent=2))

        txt.configure(state=tk.DISABLED)

        tk.Button(
            pop, text="إغلاق", command=pop.destroy,
            bg="#2563EB", fg="white", font=("Segoe UI", 9, "bold"),
            relief=tk.FLAT, padx=20, pady=5, cursor="hand2",
        ).pack(pady=(0, 10))

    def _set_dup_branch(self, branch: str) -> None:
        self._dup_branch = branch
        self._render_duplicates_table()

    def _set_dup_cat(self, cat: str) -> None:
        self._dup_cat = cat
        self._render_duplicates_table()

    def _render_duplicates_table(self) -> None:
        for bk, btn in self.dup_branch_btns.items():
            sel = (bk == self._dup_branch)
            btn.config(
                bg="#1E3A5F" if sel else BG_PANEL,
                fg=GOLD if sel else "#CBD5E1",
                highlightbackground=GOLD if sel else BORDER_SUBTLE,
            )
        for ck, btn in self.dup_cat_btns.items():
            sel = (ck == self._dup_cat)
            btn.config(
                bg="#0F3A2E" if sel else BG_PANEL,
                fg=OK_FG if sel else "#CBD5E1",
                highlightbackground=OK_FG if sel else BORDER_SUBTLE,
            )

        rows = self._dup_data.get(self._dup_branch, [])
        q = self._dup_search_var.get().strip().lower()
        only_d = self._dup_only_dups.get()
        filtered = []
        for r in rows:
            if self._dup_branch == "family" and self._dup_cat != "all":
                if self._dup_cat not in r.get("cats_set", {r["cat"]}):
                    continue
                sub_cards = [cd for cd in r["cards"] if cd.get("matched_cat") == self._dup_cat]
                if not sub_cards:
                    continue
                r = {**r, "count": len(sub_cards), "cards": sub_cards}
            elif self._dup_cat != "all" and r["cat"] != self._dup_cat:
                continue
            if self._dup_cat == "all" and r["cat"] == "ready_zero":
                continue
            if only_d and r["count"] <= 1 and self._dup_cat != "ready_zero":
                continue
            if q and not (
                q in r["ar"].lower()
                or q in r["op_str"].lower()
                or q in r["detail"].lower()
                or q in r["cat_ar"].lower()
            ):
                continue
            filtered.append(r)
        if self._dup_branch == "family":
            filtered.sort(key=lambda x: (-x["count"], x["ar"]))

        self._dup_displayed_rows = filtered
        for item in self.dup_tree.get_children():
            self.dup_tree.delete(item)
        for idx, r in enumerate(filtered):
            c = r["count"]
            tag = "zero" if c == 0 else ("high" if c >= 10 else ("med" if c >= 4 else ("low" if c >= 2 else "uniq")))
            self.dup_tree.insert(
                "", tk.END, iid=str(idx),
                values=(f"\u200f{r['detail']}", r["op_str"], f"\u200f{r['ar']}", r["cat_ar"], f"×{c}"),
                tags=(tag,),
            )

        all_cat = [r for r in rows if self._dup_cat == "all" or r["cat"] == self._dup_cat]
        dup_cnt = sum(1 for r in all_cat if r["count"] > 1)
        max_c = max((r["count"] for r in all_cat), default=0)
        self_d = len(self._dup_data.get("self_dups", []))
        br_lbl = (
            "تطابق بالملّي حتى الرقم" if self._dup_branch == "exact"
            else ("نفس الميكانيك بأرقام مختلفة" if self._dup_branch == "effect" else "تكرار العائلة الشامل عبر كل البطاقات")
        )
        self.dup_kpi_lbl.config(
            text=f"\u200f[{br_lbl}]   |   إجمالي المجموعات: {len(all_cat)}   |   مكرر (>1 بطاقة): {dup_cnt}   |   أعلى تكرار: ×{max_c}   |   تكرار داخل نفس البطاقة: {self_d}   (اضغط مرتين على أي صف لعرض البطاقات)"
        )

    def _open_dup_cards_popup(self, _evt=None) -> None:
        sel = self.dup_tree.selection()
        if not sel:
            return
        idx = int(sel[0])
        if idx < 0 or idx >= len(self._dup_displayed_rows):
            return
        row = self._dup_displayed_rows[idx]
        if self._examples_popup is not None and self._examples_popup.winfo_exists():
            self._examples_popup.destroy()
        pop = tk.Toplevel(self.root)
        self._examples_popup = pop
        pop.title(f"البطاقات المتطابقة (×{row['count']}) — {row['ar']}")
        pop.geometry("820x520")
        pop.configure(bg=BG_PANEL)
        pop.transient(self.root)
        tk.Label(
            pop, text=f"\u200f{row['cat_ar']}  |  {row['ar']}  |  [{row['op_str']}]  —  عدد البطاقات: {row['count']}",
            bg=BG_DARK, fg=GOLD, font=("Segoe UI", 10, "bold"), pady=10,
        ).pack(fill=tk.X)
        tk.Label(
            pop, text=f"\u200f{row['detail']}", bg=BG_PANEL, fg="#CBD5E1",
            font=("Segoe UI", 8), wraplength=780, pady=4,
        ).pack(fill=tk.X, padx=10)

        txt_wrap = tk.Frame(pop, bg=BG_PANEL)
        txt_wrap.pack(fill=tk.BOTH, expand=True, padx=12, pady=6)
        txt = tk.Text(
            txt_wrap, bg=BG_DARK, fg="#F1F5F9", font=("Consolas", 9),
            wrap=tk.WORD, relief=tk.FLAT, padx=10, pady=8,
            highlightbackground=BORDER_SUBTLE, highlightthickness=1,
        )
        vsb = tk.Scrollbar(txt_wrap, orient="vertical", command=txt.yview)
        txt.configure(yscrollcommand=vsb.set)
        txt.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)

        for i, c in enumerate(row["cards"], 1):
            el = ELEM_AR_MAP.get(c["element"], c["element"]) if c["element"] else ""
            tr = dict(TRIBES_ORDER).get(c["tribe"], c["tribe"]) if c["tribe"] else ""
            meta = " | ".join(x for x in [el, tr, c["playstyle"], f"T{c['tier']}", f"{c['mana']}M"] if x)
            txt.insert(tk.END, f"{i:2d}. #{c['id']:<4d}  {c['name']}   [{meta}]\n    op: {c['op']}\n\n")
        txt.configure(state=tk.DISABLED)
        tk.Button(pop, text="إغلاق", command=pop.destroy, bg="#2563EB", fg="white", font=("Segoe UI", 9, "bold"), relief=tk.FLAT, padx=20, pady=5, cursor="hand2").pack(pady=(0, 10))

    def _open_evt_cell_popup(self, t_key: str, el_key: str) -> None:
        if self._examples_popup is not None and self._examples_popup.winfo_exists():
            self._examples_popup.destroy()
        tr_ar = dict(TRIBES_ORDER).get(t_key, t_key)
        el_ar = ELEM_AR_MAP.get(el_key, el_key)
        info = self._evt_guidance.get((t_key, el_key))
        grade = info[0] if info else "طبيعي جداً"
        note = info[2] if info else "توافق طبيعي ومباشر لكل الفصائل الثمانية دون الحاجة لتبرير بصري خاص — التزم بقواعد الفصيلة البصرية والعنصر في ART_STYLE_GUIDE.md."
        pop = tk.Toplevel(self.root)
        self._examples_popup = pop
        pop.title(f"تقاطع {tr_ar} × {el_ar}")
        pop.geometry("640x430")
        pop.configure(bg=BG_PANEL)
        pop.transient(self.root)
        g_col = "#F59E0B" if "صعب" in grade else ("#38BDF8" if "مقنع" in grade else OK_FG)
        tk.Label(pop, text=f"\u200f{tr_ar} × {el_ar}  —  التقييم: {grade}", bg=BG_DARK, fg=g_col, font=("Segoe UI", 11, "bold"), pady=10).pack(fill=tk.X)
        body = tk.Frame(pop, bg=BG_PANEL)
        body.pack(fill=tk.BOTH, expand=True, padx=14, pady=10)
        tk.Label(body, text="\u200fالتسليكة البصرية المعتمدة (ممنوع التلوين الرخيص):", bg=BG_PANEL, fg=GOLD, font=("Segoe UI", 10, "bold"), anchor="e", justify=tk.RIGHT).pack(fill=tk.X, pady=(2, 4))
        tk.Label(body, text=f"\u200f{note}", bg=BG_DARK, fg="#F1F5F9", font=("Segoe UI", 9), wraplength=580, anchor="e", justify=tk.RIGHT, padx=12, pady=10, highlightbackground=g_col, highlightthickness=1).pack(fill=tk.X, pady=(0, 10))
        subs = self.subfactions_map.get(t_key, [])
        if subs:
            sf_list = "  •  ".join(ar for ar, _ in subs)
            tk.Label(body, text="\u200fالفصائل الثمانية المشمولة في هذا التقاطع (1 وحش لكل فصيلة):", bg=BG_PANEL, fg="#94A3B8", font=("Segoe UI", 9, "bold"), anchor="e", justify=tk.RIGHT).pack(fill=tk.X, pady=(2, 3))
            tk.Label(body, text=f"\u200f{sf_list}", bg=BG_DARK, fg="#CBD5E1", font=("Segoe UI", 8), wraplength=580, anchor="e", justify=tk.RIGHT, padx=10, pady=8, highlightbackground=BORDER_SUBTLE, highlightthickness=1).pack(fill=tk.X, pady=(0, 6))
        tk.Button(pop, text="إغلاق", command=pop.destroy, bg="#2563EB", fg="white", font=("Segoe UI", 9, "bold"), relief=tk.FLAT, padx=20, pady=5, cursor="hand2").pack(pady=(0, 10))

    def _open_leader_cell_popup(self, t_key: str, p_key: str) -> None:
        items = self._ld_cell_details.get((t_key, p_key), [])
        if not items:
            return
        if self._examples_cache is None:
            self._examples_cache = load_subfaction_examples()
        if self._examples_popup is not None and self._examples_popup.winfo_exists():
            self._examples_popup.destroy()
        tr_ar = dict(TRIBES_ORDER).get(t_key, t_key)
        ps_ar = dict(PLAYSTYLES_ORDER).get(p_key, p_key)
        pop = tk.Toplevel(self.root)
        self._examples_popup = pop
        pop.title(f"قادة {tr_ar} × {ps_ar}")
        pop.geometry("600x400")
        pop.configure(bg=BG_PANEL)
        pop.transient(self.root)
        tk.Label(pop, text=f"\u200f{tr_ar} × {ps_ar} ({len(items)} قائد)", bg=BG_DARK, fg=GOLD, font=("Segoe UI", 11, "bold"), pady=10).pack(fill=tk.X)
        body = tk.Frame(pop, bg=BG_PANEL)
        body.pack(fill=tk.BOTH, expand=True, padx=14, pady=10)
        for sf_ar, sf_en in items:
            info = self._examples_cache.get(sf_en, {})
            ex_txt = info.get("examples", sf_en)
            tk.Label(body, text=f"\u200f★ {sf_ar} ({sf_en})", bg=BG_PANEL, fg=OK_FG, font=("Segoe UI", 10, "bold"), anchor="e", justify=tk.RIGHT).pack(fill=tk.X, pady=(6, 2))
            tk.Label(body, text=f"\u200f{ex_txt}", bg=BG_DARK, fg="#F1F5F9", font=("Segoe UI", 9), wraplength=540, anchor="e", justify=tk.RIGHT, padx=10, pady=8, highlightbackground=BORDER_SUBTLE, highlightthickness=1).pack(fill=tk.X, pady=(0, 6))
        tk.Button(pop, text="إغلاق", command=pop.destroy, bg="#2563EB", fg="white", font=("Segoe UI", 9, "bold"), relief=tk.FLAT, padx=20, pady=5, cursor="hand2").pack(pady=(0, 10))

    def _open_subfaction_examples(self, sub_idx: int) -> None:
        t_key, t_ar = TRIBES_ORDER[self.active_tribe_idx]
        subs = self.subfactions_map.get(t_key, [])
        if sub_idx < 0 or sub_idx >= len(subs):
            return
        sub_ar_short, sub_en = subs[sub_idx]

        if self._examples_cache is None:
            self._examples_cache = load_subfaction_examples()

        info = self._examples_cache.get(sub_en, {})
        ar_full = info.get("ar_full") or sub_ar_short
        examples = info.get("examples") or "لا توجد أمثلة مسجلة في الكتالوج لهذه الفصيلة."
        roles = info.get("roles") or ""
        notes = info.get("notes") or ""

        if self._examples_popup is not None and self._examples_popup.winfo_exists():
            self._examples_popup.destroy()

        pop = tk.Toplevel(self.root)
        self._examples_popup = pop
        pop.title(f"أمثلة الفصيلة — {t_ar}")
        pop.configure(bg=BG_PANEL)
        pop.geometry("560x390")
        pop.resizable(True, True)
        pop.transient(self.root)
        pop.bind("<Escape>", lambda _e: pop.destroy())

        hdr_f = tk.Frame(pop, bg=BG_DARK, pady=10, padx=14)
        hdr_f.pack(fill=tk.X)
        tk.Label(
            hdr_f, text=f"{t_ar} — {ar_full}",
            bg=BG_DARK, fg=GOLD, font=("Segoe UI", 11, "bold"), anchor="e", justify=tk.RIGHT,
        ).pack(fill=tk.X)
        tk.Label(
            hdr_f, text=sub_en,
            bg=BG_DARK, fg="#94A3B8", font=("Segoe UI", 9), anchor="e", justify=tk.RIGHT,
        ).pack(fill=tk.X)

        body = tk.Frame(pop, bg=BG_PANEL, padx=16, pady=12)
        body.pack(fill=tk.BOTH, expand=True)

        tk.Label(
            body, text="الأمثلة الشاملة المسموحة:",
            bg=BG_PANEL, fg=OK_FG, font=("Segoe UI", 10, "bold"), anchor="e", justify=tk.RIGHT,
        ).pack(fill=tk.X, pady=(0, 4))

        tk.Label(
            body, text=examples,
            bg=BG_DARK, fg="#F8FAFC", font=("Segoe UI", 10),
            wraplength=490, anchor="e", justify=tk.RIGHT, padx=12, pady=10,
            highlightbackground=BORDER_SUBTLE, highlightthickness=1,
        ).pack(fill=tk.X, pady=(0, 10))

        if roles:
            tk.Label(
                body, text=f"أنسب الأدوار:  {roles}",
                bg=BG_PANEL, fg=GOLD, font=("Segoe UI", 9, "bold"), anchor="e", justify=tk.RIGHT,
            ).pack(fill=tk.X, pady=(0, 4))

        if notes:
            tk.Label(
                body, text=f"ملاحظات التصميم:  {notes}",
                bg=BG_PANEL, fg="#CBD5E1", font=("Segoe UI", 9),
                wraplength=490, anchor="e", justify=tk.RIGHT,
            ).pack(fill=tk.X, pady=(0, 8))

        sf_stat = self.tribe_snapshots.get(t_key, {}).get("sub_stats", {}).get(sub_en, "")
        if sf_stat:
            tk.Label(
                body, text=sf_stat,
                bg=BG_DARK, fg=OK_FG, font=("Segoe UI", 8, "bold"),
                wraplength=500, anchor="e", justify=tk.RIGHT, padx=10, pady=6,
                highlightbackground=OK_FG, highlightthickness=1,
            ).pack(fill=tk.X, pady=(2, 6))

        tk.Button(
            pop, text="إغلاق", command=pop.destroy,
            bg="#2563EB", fg="white", font=("Segoe UI", 9, "bold"),
            relief=tk.FLAT, padx=20, pady=5, cursor="hand2",
        ).pack(pady=(0, 10))

    def _render_active_spell_ps(self) -> None:
        pk = PLAYSTYLES_ORDER[self.active_spell_ps_idx][0]
        snap = self.spell_ps_snapshots.get(pk)
        if not snap:
            return
        _apply_box_state(self.spells_canvas, self.spells_boxes["ps_total"], *snap["total"])
        for t in range(1, 8):
            _apply_box_state(self.spells_canvas, self.spells_boxes[f"ps_t_{t}"], *snap["tiers"][t])

    def select_spell_ps_tab(self, idx: int) -> None:
        if idx < 0 or idx >= len(PLAYSTYLES_ORDER):
            idx = 0
        self.active_spell_ps_idx = idx
        self._render_active_spell_ps()
        self._style_spell_ps_buttons()

    def _style_spell_ps_buttons(self) -> None:
        for idx, (pk, p_ar) in enumerate(PLAYSTYLES_ORDER):
            ok = self.spell_ps_ok_map[pk]
            is_sel = (idx == self.active_spell_ps_idx)
            btn = self.spell_ps_buttons[idx]
            if ok:
                bg = "#0E4A3D" if is_sel else OK_BG
                fg = "#6EE7B7" if is_sel else OK_FG
                lbl = f"{p_ar} OK"
            else:
                bg = "#611920" if is_sel else FAIL_BG
                fg = "#FECACA" if is_sel else FAIL_FG
                lbl = f"{p_ar} FAIL"
            btn.config(
                text=lbl, bg=bg, fg=fg,
                highlightthickness=2 if is_sel else 1,
                highlightbackground=GOLD if is_sel else (OK_FG if ok else FAIL_FG),
            )

    def _render_active_cov_ps(self) -> None:
        pk = PLAYSTYLES_ORDER[self.active_cov_ps_idx][0]
        snap = self.cov_ps_snapshots.get(pk)
        if not snap:
            return
        for b_key, args in snap.items():
            if b_key in self.covenants_boxes:
                _apply_box_state(self.covenants_canvas, self.covenants_boxes[b_key], *args)

    def select_cov_ps_tab(self, idx: int) -> None:
        if idx < 0 or idx >= len(PLAYSTYLES_ORDER):
            idx = 0
        self.active_cov_ps_idx = idx
        self._render_active_cov_ps()
        self._style_cov_ps_buttons()

    def _style_cov_ps_buttons(self) -> None:
        for idx, (pk, p_ar) in enumerate(PLAYSTYLES_ORDER):
            ok = self.cov_ps_ok_map[pk]
            is_sel = (idx == self.active_cov_ps_idx)
            btn = self.cov_ps_buttons[idx]
            if ok:
                bg = "#0E4A3D" if is_sel else OK_BG
                fg = "#6EE7B7" if is_sel else OK_FG
                lbl = f"{p_ar} OK"
            else:
                bg = "#611920" if is_sel else FAIL_BG
                fg = "#FECACA" if is_sel else FAIL_FG
                lbl = f"{p_ar} FAIL"
            btn.config(
                text=lbl, bg=bg, fg=fg,
                highlightthickness=2 if is_sel else 1,
                highlightbackground=GOLD if is_sel else (OK_FG if ok else FAIL_FG),
            )

    def _render_active_tribe(self) -> None:
        t_key = TRIBES_ORDER[self.active_tribe_idx][0]
        snap = self.tribe_snapshots.get(t_key)
        if not snap:
            return
        _apply_box_state(self.tribe_canvas, self.tribe_mon_box, *snap["mon"])
        _apply_box_state(self.tribe_canvas, self.tribe_evo_box, *snap["evo"])
        _apply_box_state(self.tribe_canvas, self.tribe_ab_box, *snap["ab"])
        for et in range(1, 5):
            _apply_box_state(self.tribe_canvas, self.tribe_evo_tier_boxes[et], *snap["evo_tiers"][et])
        for abt in range(1, 8):
            _apply_box_state(self.tribe_canvas, self.tribe_ab_tier_boxes[abt], *snap["ab_tiers"][abt])
        for idx_s, (title_ar, args) in enumerate(snap["subs"]):
            if idx_s < len(self.tribe_sub_boxes):
                self.tribe_canvas.itemconfig(self.tribe_sub_boxes[idx_s]["title"], text=title_ar)
                _apply_box_state(self.tribe_canvas, self.tribe_sub_boxes[idx_s], *args)
        for t in range(1, 8):
            _apply_box_state(self.tribe_canvas, self.tribe_tier_boxes[t], *snap["tiers"][t])
        for rk, args in snap["roles"].items():
            _apply_box_state(self.tribe_canvas, self.tribe_role_boxes[rk], *args)
        for sk, args in snap["skills"].items():
            _apply_box_state(self.tribe_canvas, self.tribe_skill_boxes[sk], *args)
        for bk, args in snap.get("mat", {}).items():
            if bk in self.tribe_mat_boxes:
                _apply_box_state(self.tribe_canvas, self.tribe_mat_boxes[bk], *args)

    def select_tribe_tab(self, idx: int) -> None:
        if idx < 0 or idx >= len(TRIBES_ORDER):
            idx = 0
        self.active_tribe_idx = idx
        self._render_active_tribe()
        self._style_tribe_tab_buttons()

    def _style_tribe_tab_buttons(self) -> None:
        for idx, (t_key, t_ar) in enumerate(TRIBES_ORDER):
            ok = self.tribe_ok_map[t_key]
            is_sel = (idx == self.active_tribe_idx)
            btn = self.tribe_tab_buttons[idx]
            if ok:
                bg = "#0E4A3D" if is_sel else OK_BG
                fg = "#6EE7B7" if is_sel else OK_FG
                lbl = f"{t_ar} OK"
            else:
                bg = "#611920" if is_sel else FAIL_BG
                fg = "#FECACA" if is_sel else FAIL_FG
                lbl = f"{t_ar} FAIL"
            btn.config(
                text=lbl,
                bg=bg,
                fg=fg,
                highlightthickness=2 if is_sel else 1,
                highlightbackground=GOLD if is_sel else (OK_FG if ok else FAIL_FG),
            )

    def select_elem_tab(self, idx: int) -> None:
        if idx < 0 or idx >= len(ELEMENTS_ORDER):
            idx = 0
        self.active_elem_idx = idx
        elem = ELEMENTS_ORDER[idx]
        if elem in self.elem_snapshots:
            _render_snapshot(self.elem_canvas, self.elem_boxes, self.elem_snapshots[elem])
        # --- Duplicates Audit (Live Engine Ops — Approved Cards Only by default!) ---
        self._refresh_approved_duplicates()

        self._style_elem_tab_buttons()

    def _style_elem_tab_buttons(self) -> None:
        for idx, elem in enumerate(ELEMENTS_ORDER):
            ok = self.elem_ok_map[elem]
            is_sel = (idx == self.active_elem_idx)
            btn = self.tab_buttons[idx]
            if ok:
                bg = "#0E4A3D" if is_sel else OK_BG
                fg = "#6EE7B7" if is_sel else OK_FG
                lbl = f"{elem} OK"
            else:
                bg = "#611920" if is_sel else FAIL_BG
                fg = "#FECACA" if is_sel else FAIL_FG
                lbl = f"{elem} FAIL"
            btn.config(
                text=lbl,
                bg=bg,
                fg=fg,
                highlightthickness=2 if is_sel else 1,
                highlightbackground=GOLD if is_sel else (OK_FG if ok else FAIL_FG),
            )

    def _restore_tab_from_args(self) -> None:
        if "--main" in sys.argv:
            try:
                mk = sys.argv[sys.argv.index("--main") + 1]
                if mk in self.main_tab_frames:
                    self.active_main_tab = mk
            except Exception:
                pass
        if "--tab" in sys.argv:
            try:
                idx = int(sys.argv[sys.argv.index("--tab") + 1])
                if 0 <= idx < len(ELEMENTS_ORDER):
                    self.active_elem_idx = idx
            except Exception:
                pass
        if "--tribe" in sys.argv:
            try:
                idx = int(sys.argv[sys.argv.index("--tribe") + 1])
                if 0 <= idx < len(TRIBES_ORDER):
                    self.active_tribe_idx = idx
            except Exception:
                pass

    def on_refresh_click(self) -> None:
        try:
            changed_files = [
                p for p in getattr(self, "_watch_files", [self._code_path])
                if os.path.isfile(p) and os.path.getmtime(p) > self._watch_mtimes.get(p, 0.0) + 0.05
            ]
            if changed_files:
                for p in changed_files:
                    py_compile.compile(p, doraise=True)
                launcher = os.path.join(os.path.dirname(self._code_path), "Card_Balance_Studio.pyw")
                target = launcher if os.path.isfile(launcher) else self._code_path
                subprocess.Popen([
                    sys.executable, target,
                    "--main", self.active_main_tab,
                    "--tab", str(self.active_elem_idx),
                    "--tribe", str(self.active_tribe_idx),
                ])
                self.root.destroy()
                return
        except Exception:
            pass

        self.refresh_from_engine()
        now_s = datetime.datetime.now().strftime("%H:%M:%S")
        self.status_lbl.config(text=f"آخر تحديث: {now_s}")
        self.refresh_btn.config(text="✅ تم", bg="#16A34A")
        self.root.after(1200, lambda: self.refresh_btn.config(text="🔄 تحديث", bg="#2563EB"))

    def refresh_from_engine(self) -> None:
        cards = load_unity_cards()
        self.subfactions_map = load_tribe_subfactions(cards)

        mon_counts = Counter()
        bar_counts = Counter()
        mon_tier_counts: dict[str, Counter] = {e: Counter() for e in ELEMENTS_ORDER}
        bar_tier_counts: dict[str, Counter] = {e: Counter() for e in ELEMENTS_ORDER}
        role_counts: dict[str, Counter] = {e: Counter() for e in ELEMENTS_ORDER}
        ab_tot_counts = Counter()
        ab_bar_counts = Counter()
        ab_mon_tier_counts: dict[str, Counter] = {e: Counter() for e in ELEMENTS_ORDER}
        ab_bar_tier_counts: dict[str, Counter] = {e: Counter() for e in ELEMENTS_ORDER}
        ab_only_counts = Counter()
        ab_mon_counts = Counter()
        ab_bar_1p_counts = Counter()
        bar_passive_counts: dict[str, Counter] = {e: Counter() for e in ELEMENTS_ORDER}
        evo_counts = Counter()
        evo_tiers: dict[str, set[int]] = {e: set() for e in ELEMENTS_ORDER}
        skill_counts: dict[str, Counter] = {e: Counter() for e in ELEMENTS_ORDER}
        tribe_mon_counts = Counter()
        tribe_evo_counts = Counter()
        tribe_evo_tiers: dict[str, set[int]] = {t[0]: set() for t in TRIBES_ORDER}
        tribe_evo_tier_counts: dict[str, Counter] = {t[0]: Counter() for t in TRIBES_ORDER}
        tribe_ab_counts = Counter()
        tribe_ab_clean_counts = Counter()
        tribe_ab_tier_counts: dict[str, Counter] = {t[0]: Counter() for t in TRIBES_ORDER}
        tribe_sub_counts: dict[str, Counter] = {t[0]: Counter() for t in TRIBES_ORDER}
        tribe_sub_evo_counts: dict[str, Counter] = {t[0]: Counter() for t in TRIBES_ORDER}
        tribe_tier_counts: dict[str, Counter] = {t[0]: Counter() for t in TRIBES_ORDER}
        tribe_role_counts: dict[str, Counter] = {t[0]: Counter() for t in TRIBES_ORDER}
        tribe_skill_counts: dict[str, Counter] = {t[0]: Counter() for t in TRIBES_ORDER}
        sub_tier_counts: dict[tuple[str, str], Counter] = {}
        sub_role_counts: dict[tuple[str, str], Counter] = {}
        sub_skill_counts: dict[tuple[str, str], Counter] = {}
        elem_tier_mana_bad: dict[str, Counter] = {e: Counter() for e in ELEMENTS_ORDER}
        elem_evo_mana_bad: Counter = Counter()
        elem_evo_tier_counts: dict[str, Counter] = {e: Counter() for e in ELEMENTS_ORDER}
        elem_evo_tier_mana_bad: dict[str, Counter] = {e: Counter() for e in ELEMENTS_ORDER}
        tribe_tier_mana_bad: dict[str, Counter] = {t[0]: Counter() for t in TRIBES_ORDER}
        tribe_evo_mana_bad: dict[str, Counter] = {t[0]: Counter() for t in TRIBES_ORDER}

        for c in cards:
            if c.get("type") != "monster":
                continue
            en = c.get("element_name", "")
            if en not in mon_tier_counts:
                continue
            t_num = int(c.get("tier", 0) or 0)
            m_num = int(c.get("mana", 0) or 0)
            tm_mismatch = (t_num != m_num)
            if c.get("is_evolving") or int(c.get("id", 0)) > 1470:
                evo_counts[en] += 1
                if tm_mismatch:
                    elem_evo_mana_bad[en] += 1
                if t_num > 0:
                    evo_tiers[en].add(t_num)
                    elem_evo_tier_counts[en][t_num] += 1
                    if tm_mismatch:
                        elem_evo_tier_mana_bad[en][t_num] += 1
                tr_ev = c.get("tribe_name", "")
                if tr_ev in tribe_evo_tiers:
                    tribe_evo_counts[tr_ev] += 1
                    if t_num > 0:
                        tribe_evo_tiers[tr_ev].add(t_num)
                        tribe_evo_tier_counts[tr_ev][t_num] += 1
                        if tm_mismatch:
                            tribe_evo_mana_bad[tr_ev][t_num] += 1
                    sf_ev = str(c.get("visual_family") or c.get("sub_faction") or "").strip()
                    if sf_ev:
                        tribe_sub_evo_counts[tr_ev][sf_ev] += 1
                continue
            if tm_mismatch:
                elem_tier_mana_bad[en][t_num] += 1
            has_ab = any("stance" in str(a.get("kind", "")).lower() for a in c.get("actives", []))
            if has_ab:
                ab_tot_counts[en] += 1
                if c.get("is_barrier"):
                    ab_bar_counts[en] += 1
                    ab_bar_tier_counts[en][t_num] += 1
                    acts = c.get("actives", [])
                    if len(c.get("passives", [])) == 1 and len(acts) > 0 and all("stance" in str(a.get("kind", "")).lower() for a in acts):
                        ab_bar_1p_counts[en] += 1
                else:
                    ab_mon_tier_counts[en][t_num] += 1
            if c.get("is_barrier"):
                bar_counts[en] += 1
                bar_tier_counts[en][t_num] += 1
                if not has_ab:
                    bp = min(2, len(c.get("passives", [])))
                    bar_passive_counts[en][bp] += 1
            else:
                mon_counts[en] += 1
                mon_tier_counts[en][t_num] += 1
                tr_name = c.get("tribe_name", "")
                if tr_name in self.tribe_ok_map:
                    tribe_mon_counts[tr_name] += 1
                    tribe_tier_counts[tr_name][t_num] += 1
                    if tm_mismatch:
                        tribe_tier_mana_bad[tr_name][t_num] += 1
                    if has_ab:
                        tribe_ab_counts[tr_name] += 1
                        tribe_ab_tier_counts[tr_name][t_num] += 1
                        tr_acts = c.get("actives", [])
                        if len(c.get("passives", [])) == 0 and len(tr_acts) > 0 and all("stance" in str(a.get("kind", "")).lower() for a in tr_acts):
                            tribe_ab_clean_counts[tr_name] += 1
                    rn_tr = c.get("role_name", "")
                    if rn_tr:
                        tribe_role_counts[tr_name][rn_tr] += 1
                    p_tr = int(c.get("p_cnt", len(c.get("passives", []))) or 0)
                    a_tr = int(c.get("a_cnt", len(c.get("actives", []))) or 0)
                    tribe_skill_counts[tr_name][(p_tr, a_tr)] += 1
                    sf = str(c.get("visual_family") or c.get("sub_faction") or "").strip()
                    if sf:
                        tribe_sub_counts[tr_name][sf] += 1
                        key_sf = (tr_name, sf)
                        if key_sf not in sub_tier_counts:
                            sub_tier_counts[key_sf] = Counter()
                            sub_role_counts[key_sf] = Counter()
                            sub_skill_counts[key_sf] = Counter()
                        sub_tier_counts[key_sf][t_num] += 1
                        if rn_tr:
                            sub_role_counts[key_sf][rn_tr] += 1
                        sub_skill_counts[key_sf][(p_tr, a_tr)] += 1
                rn = c.get("role_name", "")
                if rn:
                    role_counts[en][rn] += 1
                p_cnt = int(c.get("p_cnt", len(c.get("passives", []))) or 0)
                a_cnt = int(c.get("a_cnt", len(c.get("actives", []))) or 0)
                skill_counts[en][(p_cnt, a_cnt)] += 1
                if has_ab:
                    ab_mon_counts[en] += 1
                acts = c.get("actives", [])
                if len(c.get("passives", [])) == 0 and len(acts) > 0 and all("stance" in str(a.get("kind", "")).lower() for a in acts):
                    ab_only_counts[en] += 1

        def consensus(vals: list[int]) -> int:
            return Counter(vals).most_common(1)[0][0] if vals else 0

        std_mon = consensus([mon_counts[e] for e in ELEMENTS_ORDER])
        std_bar = consensus([bar_counts[e] for e in ELEMENTS_ORDER])
        std_tier_m = {1: 13, 2: 17, 3: 17, 4: 13, 5: 9, 6: 6, 7: 5}  # LOCKED foundation curve (regular monsters per Element)
        std_tier_b = {1: 3, 2: 3, 3: 3, 4: 2, 5: 2, 6: 1, 7: 1}  # LOCKED barrier curve per Element

        role_keys = tuple(rk for rk, _ in ROLE_DEFS)
        std_role = {rk: consensus([role_counts[e][rk] for e in ELEMENTS_ORDER]) for rk in role_keys}
        std_ab_tot = consensus([ab_tot_counts[e] for e in ELEMENTS_ORDER])
        std_ab_bar = consensus([ab_bar_counts[e] for e in ELEMENTS_ORDER])
        std_ab_tier_m = {t: consensus([ab_mon_tier_counts[e][t] for e in ELEMENTS_ORDER]) for t in range(1, 8)}
        std_ab_tier_b = {t: consensus([ab_bar_tier_counts[e][t] for e in ELEMENTS_ORDER]) for t in range(1, 8)}
        std_ab_only = consensus([ab_only_counts[e] for e in ELEMENTS_ORDER])
        std_evo = consensus([evo_counts[e] for e in ELEMENTS_ORDER])
        std_evo_tier = {1: 3, 2: 2, 3: 2, 4: 1}
        std_skill = {sk_key: consensus([skill_counts[e][sk_key] for e in ELEMENTS_ORDER]) for sk_key, _ in SKILL_COMBOS_ORDER}
        std_bar_p = {bp_k: consensus([bar_passive_counts[e][bp_k] for e in ELEMENTS_ORDER]) for bp_k in (0, 1, 2)}

        self.elem_snapshots.clear()

        for elem in ELEMENTS_ORDER:
            mn = mon_counts[elem]
            bn = bar_counts[elem]
            m_ok = (mn == std_mon) and (std_mon > 0)
            b_ok = (bn == std_bar) and (std_bar > 0)

            tiers_snap: dict[int, tuple] = {}
            tiers_ok = True
            for t in range(1, 8):
                m_t = mon_tier_counts[elem][t]
                b_t = bar_tier_counts[elem][t]
                std_tot = std_tier_m[t] + std_tier_b[t]
                t_ok = (m_t == std_tier_m[t]) and (b_t == std_tier_b[t]) and (std_tot > 0) and (elem_tier_mana_bad[elem][t] == 0)
                if not t_ok:
                    tiers_ok = False
                tiers_snap[t] = (t_ok, str(m_t + b_t), str(std_tot), f"\u200f{b_t} درع منهم")

            roles_snap: dict[str, tuple] = {}
            roles_ok = True
            for rk in role_keys:
                rv = role_counts[elem][rk]
                r_ok = (rv == std_role[rk]) and (std_role[rk] > 0)
                if not r_ok:
                    roles_ok = False
                roles_snap[rk] = (r_ok, str(rv), str(std_role[rk]))

            ab_t = ab_tot_counts[elem]
            ab_b = ab_bar_counts[elem]
            ab_ok = (ab_t == std_ab_tot) and (ab_b == std_ab_bar) and (std_ab_tot > 0)

            ev = evo_counts[elem]
            evo_ok = (ev == std_evo) and (std_evo > 0) and (elem_evo_mana_bad[elem] == 0) and all(t <= 4 for t in evo_tiers[elem])
            tiers_str = "/".join(str(t) for t in sorted(evo_tiers[elem])) if evo_tiers[elem] else "-"

            skills_snap: dict[tuple[int, int], tuple] = {}
            skills_ok = True
            for sk_key, _sk_ar in SKILL_COMBOS_ORDER:
                sv = skill_counts[elem][sk_key]
                s_std = std_skill[sk_key]
                sk_ok = (sv == s_std) and (s_std > 0 or sk_key == (0, 0))
                if not sk_ok:
                    skills_ok = False
                skills_snap[sk_key] = (sk_ok, str(sv), str(s_std))

            ab_only_v = ab_only_counts[elem]
            ab_mon_v = ab_mon_counts[elem]
            ab_dirty = ab_mon_v - ab_only_v
            ab_only_ok = (ab_dirty == 0) and (ab_only_v == std_ab_only) and (ab_mon_v > 0)
            ab_only_sub = "\u200f0 مخالف" if ab_dirty == 0 else f"\u200f{ab_dirty} مخالف!"

            ab_tiers_snap: dict[int, tuple] = {}
            ab_tiers_ok = True
            for t in range(1, 8):
                am_t = ab_mon_tier_counts[elem][t]
                ab_t_b = ab_bar_tier_counts[elem][t]
                std_ab_t = std_ab_tier_m[t] + std_ab_tier_b[t]
                at_ok = (am_t == std_ab_tier_m[t]) and (ab_t_b == std_ab_tier_b[t])
                if not at_ok:
                    ab_tiers_ok = False
                ab_tiers_snap[t] = (at_ok, str(am_t + ab_t_b), str(std_ab_t), f"\u200f{ab_t_b} درع منهم")

            ab_bar_1p_v = ab_bar_1p_counts[elem]
            ab_bar_dirty = ab_b - ab_bar_1p_v
            ab_bar_1p_ok = (ab_bar_dirty == 0) and (ab_bar_1p_v == std_ab_bar) and (std_ab_bar > 0)
            ab_bar_1p_sub = "\u200f0 مخالف" if ab_bar_dirty == 0 else f"\u200f{ab_bar_dirty} مخالف!"

            ab_bar_in_357 = sum(ab_bar_tier_counts[elem][t] for t in (3, 5, 7))
            ab_bar_out_357 = ab_b - ab_bar_in_357
            ab_t456_ok = (ab_bar_out_357 == 0) and (ab_bar_in_357 == 3) and all(ab_bar_tier_counts[elem][t] == 1 for t in (3, 5, 7))
            ab_t456_sub = "\u200f0 مخالف" if ab_bar_out_357 == 0 else f"\u200f{ab_bar_out_357} مخالف!"

            bar_p_snap: dict[int, tuple] = {}
            bar_p_ok = True
            for bp_k in (0, 1, 2):
                bpv = bar_passive_counts[elem][bp_k]
                bp_std = std_bar_p[bp_k]
                bpok = (bpv == bp_std) and (bp_std > 0 or bp_k == 0)
                if not bpok:
                    bar_p_ok = False
                bar_p_snap[bp_k] = (bpok, str(bpv), str(bp_std))

            evo_tiers_snap: dict[int, tuple] = {}
            evo_tiers_ok = True
            for et in range(1, 5):
                etv = elem_evo_tier_counts[elem][et]
                et_std = std_evo_tier[et]
                et_ok = (etv == et_std) and (et_std > 0) and (elem_evo_tier_mana_bad[elem][et] == 0)
                if not et_ok:
                    evo_tiers_ok = False
                evo_tiers_snap[et] = (et_ok, str(etv), str(et_std))

            self.elem_snapshots[elem] = {
                "mon": (m_ok, str(mn), str(std_mon)),
                "bar": (b_ok, str(bn), str(std_bar)),
                "tiers": tiers_snap,
                "roles": roles_snap,
                "ab": (ab_ok, str(ab_t), str(std_ab_tot), f"\u200f{ab_b} درع منهم"),
                "evo": (evo_ok, str(ev), str(std_evo), f"تاير {tiers_str}"),
                "skills": skills_snap,
                "ab_only": (ab_only_ok, str(ab_only_v), str(ab_mon_v), ab_only_sub),
                "ab_tiers": ab_tiers_snap,
                "ab_bar_1p": (ab_bar_1p_ok, str(ab_bar_1p_v), str(std_ab_bar), ab_bar_1p_sub),
                "ab_t456": (ab_t456_ok, str(ab_bar_in_357), "3", ab_t456_sub),
                "bar_passives": bar_p_snap,
                "evo_tiers": evo_tiers_snap,
            }
            self.elem_ok_map[elem] = m_ok and b_ok and tiers_ok and roles_ok and ab_ok and ab_only_ok and ab_tiers_ok and ab_bar_1p_ok and ab_t456_ok and bar_p_ok and evo_ok and evo_tiers_ok and skills_ok

        # Build Global Summary Snapshot (all 10 Elements aggregated)
        n_el = len(ELEMENTS_ORDER)
        ok_el_cnt = sum(1 for e in ELEMENTS_ORDER if self.elem_ok_map[e])
        tot_mon = sum(mon_counts[e] for e in ELEMENTS_ORDER)
        tot_bar = sum(bar_counts[e] for e in ELEMENTS_ORDER)
        tot_ab = sum(ab_tot_counts[e] for e in ELEMENTS_ORDER)
        tot_ab_bar = sum(ab_bar_counts[e] for e in ELEMENTS_ORDER)
        tot_evo = sum(evo_counts[e] for e in ELEMENTS_ORDER)
        tot_ab_only = sum(ab_only_counts[e] for e in ELEMENTS_ORDER)
        tot_ab_mon = sum(ab_mon_counts[e] for e in ELEMENTS_ORDER)
        tot_ab_dirty = tot_ab_mon - tot_ab_only
        tot_ab_bar_1p = sum(ab_bar_1p_counts[e] for e in ELEMENTS_ORDER)
        tot_ab_bar_dirty = tot_ab_bar - tot_ab_bar_1p
        tot_ab_456 = sum(ab_mon_tier_counts[e][t] + ab_bar_tier_counts[e][t] for e in ELEMENTS_ORDER for t in (4, 5, 6))
        tot_ab_out_456 = tot_ab - tot_ab_456

        g_tiers = {}
        for t in range(1, 8):
            gm = sum(mon_tier_counts[e][t] for e in ELEMENTS_ORDER)
            gb = sum(bar_tier_counts[e][t] for e in ELEMENTS_ORDER)
            g_ok = all(self.elem_snapshots[e]["tiers"][t][0] for e in ELEMENTS_ORDER)
            g_tiers[t] = (g_ok, str(gm + gb), str((std_tier_m[t] + std_tier_b[t]) * n_el), f"منهم {gb} درع")

        g_roles = {}
        for rk in role_keys:
            gr = sum(role_counts[e][rk] for e in ELEMENTS_ORDER)
            g_ok = all(self.elem_snapshots[e]["roles"][rk][0] for e in ELEMENTS_ORDER)
            g_roles[rk] = (g_ok, str(gr), str(std_role[rk] * n_el))

        g_skills = {}
        for sk_key, _ in SKILL_COMBOS_ORDER:
            gs = sum(skill_counts[e][sk_key] for e in ELEMENTS_ORDER)
            g_ok = all(self.elem_snapshots[e]["skills"][sk_key][0] for e in ELEMENTS_ORDER)
            g_skills[sk_key] = (g_ok, str(gs), str(std_skill[sk_key] * n_el))

        g_ab_tiers = {}
        for t in range(1, 8):
            gam = sum(ab_mon_tier_counts[e][t] for e in ELEMENTS_ORDER)
            gab = sum(ab_bar_tier_counts[e][t] for e in ELEMENTS_ORDER)
            g_ok = all(self.elem_snapshots[e]["ab_tiers"][t][0] for e in ELEMENTS_ORDER)
            g_ab_tiers[t] = (g_ok, str(gam + gab), str((std_ab_tier_m[t] + std_ab_tier_b[t]) * n_el), f"منهم {gab} درع")

        g_bar_p = {}
        for bp_k in (0, 1, 2):
            gbp = sum(bar_passive_counts[e][bp_k] for e in ELEMENTS_ORDER)
            g_ok = all(self.elem_snapshots[e]["bar_passives"][bp_k][0] for e in ELEMENTS_ORDER)
            g_bar_p[bp_k] = (g_ok, str(gbp), str(std_bar_p[bp_k] * n_el))

        all_evo_tiers = sorted({t for e in ELEMENTS_ORDER for t in evo_tiers[e]})
        evo_t_str = "/".join(str(t) for t in all_evo_tiers) if all_evo_tiers else "-"

        self.summary_snapshot = {
            "mon": (all(self.elem_snapshots[e]["mon"][0] for e in ELEMENTS_ORDER), str(tot_mon), str(std_mon * n_el)),
            "bar": (all(self.elem_snapshots[e]["bar"][0] for e in ELEMENTS_ORDER), str(tot_bar), str(std_bar * n_el)),
            "tiers": g_tiers,
            "roles": g_roles,
            "ab": (all(self.elem_snapshots[e]["ab"][0] for e in ELEMENTS_ORDER), str(tot_ab), str(std_ab_tot * n_el), f"منهم {tot_ab_bar} درع"),
            "evo": (all(self.elem_snapshots[e]["evo"][0] for e in ELEMENTS_ORDER), str(tot_evo), str(std_evo * n_el), f"تاير {evo_t_str}"),
            "elem_status": (ok_el_cnt == n_el, f"{ok_el_cnt}/{n_el}", str(n_el), "كل العناصر OK" if ok_el_cnt == n_el else f"{n_el - ok_el_cnt} غير متوازن"),
            "skills": g_skills,
            "ab_only": (tot_ab_dirty == 0 and all(self.elem_snapshots[e]["ab_only"][0] for e in ELEMENTS_ORDER), str(tot_ab_only), str(tot_ab_mon), "0 مخالف" if tot_ab_dirty == 0 else f"{tot_ab_dirty} مخالف!"),
            "ab_tiers": g_ab_tiers,
            "ab_bar_1p": (tot_ab_bar_dirty == 0 and all(self.elem_snapshots[e]["ab_bar_1p"][0] for e in ELEMENTS_ORDER), str(tot_ab_bar_1p), str(std_ab_bar * n_el), "0 مخالف" if tot_ab_bar_dirty == 0 else f"{tot_ab_bar_dirty} مخالف!"),
            "ab_t456": (tot_ab_out_456 == 0 and tot_ab > 0, str(tot_ab_456), str(tot_ab), "0 مخالف" if tot_ab_out_456 == 0 else f"{tot_ab_out_456} مخالف!"),
            "bar_passives": g_bar_p,
        }

        elem = ELEMENTS_ORDER[self.active_elem_idx]
        if elem in self.elem_snapshots:
            _render_snapshot(self.elem_canvas, self.elem_boxes, self.elem_snapshots[elem])

        # Build Tribe Snapshots (10 Tribes)
        self.subfactions_map = load_tribe_subfactions(cards)
        std_tribe_mon = consensus([tribe_mon_counts[t[0]] for t in TRIBES_ORDER])
        std_tribe_evo = 8  # Expected 1 Evolving Monster per visual sub-faction
        std_tribe_ab = 7   # 70 regular A/B monsters / 10 Tribes = 7 per Tribe
        std_tribe_evo_tier = {1: 3, 2: 2, 3: 2, 4: 1}  # Locked descending Evolving curve (T1..T4 only)
        std_tribe_sub = (std_tribe_mon // 8) if std_tribe_mon > 0 else 10
        std_tribe_tier = {1: 13, 2: 17, 3: 17, 4: 13, 5: 9, 6: 6, 7: 5}  # LOCKED foundation curve (regular monsters per Tribe)
        std_tribe_role = {rk: consensus([tribe_role_counts[tr[0]][rk] for tr in TRIBES_ORDER]) for rk in role_keys}
        std_tribe_skill = {sk_key: consensus([tribe_skill_counts[tr[0]][sk_key] for tr in TRIBES_ORDER]) for sk_key, _ in SKILL_COMBOS_ORDER}
        role_ar_lookup = dict(ROLE_DEFS)

        self.tribe_snapshots.clear()
        for t_key, _t_ar in TRIBES_ORDER:
            tm = tribe_mon_counts[t_key]
            tm_ok = (tm == std_tribe_mon) and (std_tribe_mon > 0)
            tev = tribe_evo_counts[t_key]
            tev_ok = (tev == std_tribe_evo)
            tev_t_str = "/".join(str(x) for x in sorted(tribe_evo_tiers[t_key])) if tribe_evo_tiers[t_key] else "-"

            subs_snap = []
            sub_stats_map: dict[str, str] = {}
            subs_ok = True
            for sub_ar, sub_en in self.subfactions_map[t_key]:
                sv = tribe_sub_counts[t_key][sub_en]
                ev_sv = tribe_sub_evo_counts[t_key][sub_en]
                s_ok = (sv == std_tribe_sub) and (std_tribe_sub > 0) and (ev_sv == 1)
                if not s_ok:
                    subs_ok = False
                subs_snap.append((sub_ar, (s_ok, str(sv), str(std_tribe_sub), f"\u200f{ev_sv} متطور")))

                ksf = (t_key, sub_en)
                t_str = " | ".join(f"T{t}={sub_tier_counts[ksf][t]}" for t in range(1, 8) if sub_tier_counts.get(ksf, {}).get(t, 0) > 0)
                r_str = " | ".join(f"{role_ar_lookup.get(rk, rk)}={cnt}" for rk, cnt in sub_role_counts.get(ksf, Counter()).most_common())
                sk_str = " | ".join(f"{p}P+{a}A={cnt}" for (p, a), cnt in sub_skill_counts.get(ksf, Counter()).most_common())
                sub_stats_map[sub_en] = f"التايرات: {t_str}\nالأدوار: {r_str}\nالقدرات: {sk_str}"

            tr_tiers_snap: dict[int, tuple] = {}
            tr_tiers_ok = True
            for t in range(1, 8):
                tv = tribe_tier_counts[t_key][t]
                t_ok = (tv == std_tribe_tier[t]) and (std_tribe_tier[t] > 0) and (tribe_tier_mana_bad[t_key][t] == 0)
                if not t_ok:
                    tr_tiers_ok = False
                tr_tiers_snap[t] = (t_ok, str(tv), str(std_tribe_tier[t]))

            tr_roles_snap: dict[str, tuple] = {}
            tr_roles_ok = True
            for rk in role_keys:
                rv = tribe_role_counts[t_key][rk]
                r_ok = (rv == std_tribe_role[rk]) and (std_tribe_role[rk] > 0)
                if not r_ok:
                    tr_roles_ok = False
                tr_roles_snap[rk] = (r_ok, str(rv), str(std_tribe_role[rk]))

            tr_skills_snap: dict[tuple[int, int], tuple] = {}
            tr_skills_ok = True
            for sk_key, _sk_ar in SKILL_COMBOS_ORDER:
                sv = tribe_skill_counts[t_key][sk_key]
                s_std = std_tribe_skill[sk_key]
                sk_ok = (sv == s_std) and (s_std > 0 or sk_key == (0, 0))
                if not sk_ok:
                    tr_skills_ok = False
                tr_skills_snap[sk_key] = (sk_ok, str(sv), str(s_std))

            tr_ab_v = tribe_ab_counts[t_key]
            tr_ab_dirty = tr_ab_v - tribe_ab_clean_counts[t_key]
            tr_ab_ok = (tr_ab_v == std_tribe_ab) and (tr_ab_dirty == 0)
            tr_ab_sub = "\u200f0 مخالف" if tr_ab_dirty == 0 else f"\u200f{tr_ab_dirty} مخالف!"

            tr_ab_tiers_snap: dict[int, tuple] = {}
            tr_ab_tiers_ok = True
            for abt in range(1, 8):
                abtv = tribe_ab_tier_counts[t_key][abt]
                abt_ok = (abtv == 1)
                if not abt_ok:
                    tr_ab_tiers_ok = False
                tr_ab_tiers_snap[abt] = (abt_ok, str(abtv), "1")

            tr_evo_tiers_snap: dict[int, tuple] = {}
            tr_evo_tiers_ok = True
            for et in range(1, 5):
                etv = tribe_evo_tier_counts[t_key][et]
                et_std = std_tribe_evo_tier[et]
                et_ok = (etv == et_std) and (et_std > 0) and (tribe_evo_mana_bad[t_key][et] == 0)
                if not et_ok:
                    tr_evo_tiers_ok = False
                tr_evo_tiers_snap[et] = (et_ok, str(etv), str(et_std))
            if any(t > 4 for t in tribe_evo_tiers[t_key]):
                tr_evo_tiers_ok = False

            self.tribe_snapshots[t_key] = {
                "mon": (tm_ok, str(tm), str(std_tribe_mon)),
                "evo": (tev_ok, str(tev), str(std_tribe_evo), f"\u200f{std_tribe_evo - tev} ناقص" if tev < std_tribe_evo else f"تاير {tev_t_str}"),
                "ab": (tr_ab_ok, str(tr_ab_v), str(std_tribe_ab), tr_ab_sub),
                "evo_tiers": tr_evo_tiers_snap,
                "ab_tiers": tr_ab_tiers_snap,
                "subs": subs_snap,
                "sub_stats": sub_stats_map,
                "tiers": tr_tiers_snap,
                "roles": tr_roles_snap,
                "skills": tr_skills_snap,
            }
            self.tribe_ok_map[t_key] = tm_ok and tev_ok and tr_ab_ok and tr_ab_tiers_ok and tr_evo_tiers_ok and subs_ok and tr_tiers_ok and tr_roles_ok and tr_skills_ok

        self._render_active_tribe()

        # --- Spells (300) ---
        spells = [c for c in cards if c.get("type") == "spell"]
        sp_tier = Counter()
        sp_tier_bad = Counter()
        sp_ps_tier: dict[str, Counter] = {pk: Counter() for pk, _ in PLAYSTYLES_ORDER}
        sp_ps_tier_bad: dict[str, Counter] = {pk: Counter() for pk, _ in PLAYSTYLES_ORDER}
        sp_ps_tot = Counter()
        for sp in spells:
            pk = sp.get("playstyle_name", "")
            t_v = int(sp.get("tier", 0) or 0)
            m_v = int(sp.get("mana", 0) or 0)
            sp_tier[t_v] += 1
            if t_v != m_v:
                sp_tier_bad[t_v] += 1
            if pk in sp_ps_tier:
                sp_ps_tot[pk] += 1
                sp_ps_tier[pk][t_v] += 1
                if t_v != m_v:
                    sp_ps_tier_bad[pk][t_v] += 1

        std_sp_tier_g = {1: 80, 2: 70, 3: 50, 4: 40, 5: 30, 6: 20, 7: 10}
        std_sp_tier_ps = {1: 8, 2: 7, 3: 5, 4: 4, 5: 3, 6: 2, 7: 1}

        sp_g_ok = (len(spells) == 300)
        for t in range(1, 8):
            tv = sp_tier[t]
            tok = (tv == std_sp_tier_g[t]) and (sp_tier_bad[t] == 0)
            if not tok:
                sp_g_ok = False
            _apply_box_state(self.spells_canvas, self.spells_boxes[f"g_t_{t}"], tok, str(tv), str(std_sp_tier_g[t]))

        self.spell_ps_snapshots.clear()
        for pk, _ in PLAYSTYLES_ORDER:
            ptot = sp_ps_tot[pk]
            ptot_ok = (ptot == 30)
            t_snap = {}
            t_all_ok = True
            for t in range(1, 8):
                ptv = sp_ps_tier[pk][t]
                ptok = (ptv == std_sp_tier_ps[t]) and (sp_ps_tier_bad[pk][t] == 0)
                if not ptok:
                    t_all_ok = False
                t_snap[t] = (ptok, str(ptv), str(std_sp_tier_ps[t]))
            self.spell_ps_snapshots[pk] = {
                "total": (ptot_ok, str(ptot), "30"),
                "tiers": t_snap,
            }
            self.spell_ps_ok_map[pk] = ptot_ok and t_all_ok

            tc = sp_ps_tier[pk]
            tsum = sum(t * tc[t] for t in range(1, 8))
            ideal_sp_sum = sum(t * c for t, c in std_sp_tier_ps.items())
            line1 = " ".join(f"T{t}:{tc[t]}" for t in (1, 2, 3))
            line2 = " ".join(f"T{t}:{tc[t]}" for t in (4, 5, 6, 7))
            _apply_box_state(self.spells_canvas, self.spells_boxes[f"pst_{pk}"], ptot_ok and t_all_ok, str(tsum), str(ideal_sp_sum), f"{line1}\n{line2}")

        self._render_active_spell_ps()
        self._style_spell_ps_buttons()
        self.other_ok_map["spells"] = sp_g_ok and all(self.spell_ps_ok_map.values())

        # --- Covenants (100 — Global Descending Tiers 1..7 + Playstyles + Fair Tier Share) ---
        covs = [c for c in cards if c.get("type") == "covenant"]
        cv_ps_tot = Counter()
        cv_ps_tier_sum = Counter()
        cv_ps_tiers: dict[str, Counter] = {pk: Counter() for pk, _ in PLAYSTYLES_ORDER}
        cv_ps_tier_bad: dict[str, Counter] = {pk: Counter() for pk, _ in PLAYSTYLES_ORDER}
        g_cv_t = Counter()
        g_cv_t_bad = Counter()

        for cv in covs:
            pk = cv.get("playstyle_name", "")
            t_val = int(cv.get("tier", 0) or 0)
            m_val = int(cv.get("mana", 0) or 0)
            g_cv_t[t_val] += 1
            if t_val != m_val:
                g_cv_t_bad[t_val] += 1
            if pk in self.cov_ps_ok_map:
                cv_ps_tot[pk] += 1
                cv_ps_tier_sum[pk] += t_val
                cv_ps_tiers[pk][t_val] += 1
                if t_val != m_val:
                    cv_ps_tier_bad[pk][t_val] += 1

        std_cv_global = {1: 20, 2: 10, 3: 10, 4: 10, 5: 10, 6: 10, 7: 10}
        std_cv_per_ps = {1: 2, 2: 1, 3: 1, 4: 1, 5: 1, 6: 1, 7: 1}
        g_tot_c = len(covs)
        g_tiers_all_ok = True
        for t in range(1, 8):
            gtv = g_cv_t[t]
            g_ok = (gtv == std_cv_global[t]) and (g_cv_t_bad[t] == 0)
            if not g_ok:
                g_tiers_all_ok = False
            gpct_s = f"{(gtv * 100.0 / g_tot_c):.0f}%" if g_tot_c > 0 else "0%"
            _apply_box_state(self.covenants_canvas, self.covenants_boxes[f"g_t_{t}"], g_ok, str(gtv), str(std_cv_global[t]), gpct_s)

        # Row 2: 10 Playstyles count boxes + Row 3: Exact Descending Per-Playstyle Tiers (3/2/1/1/1/1/1, sum=32)
        std_cv_ps = consensus([cv_ps_tot[pk] for pk, _ in PLAYSTYLES_ORDER])
        ps_all_ok = True
        for pk, _ in PLAYSTYLES_ORDER:
            pv = cv_ps_tot[pk]
            tsum = cv_ps_tier_sum[pk]
            tc = cv_ps_tiers[pk]
            pok = (pv == std_cv_ps) and (std_cv_ps > 0)
            ts_ok = all(tc[t] == std_cv_per_ps[t] and cv_ps_tier_bad[pk][t] == 0 for t in range(1, 8))
            if not (pok and ts_ok):
                ps_all_ok = False
            self.cov_ps_ok_map[pk] = pok and ts_ok
            _apply_box_state(self.covenants_canvas, self.covenants_boxes[f"ps_{pk}"], pok, str(pv), str(std_cv_ps))
            line1 = " ".join(f"T{t}:{tc[t]}" for t in (1, 2, 3))
            line2 = " ".join(f"T{t}:{tc[t]}" for t in (4, 5, 6, 7))
            _apply_box_state(self.covenants_canvas, self.covenants_boxes[f"pst_{pk}"], ts_ok, str(tsum), "29", f"{line1}\n{line2}")

        self._style_cov_ps_buttons()
        self.other_ok_map["covenants"] = (g_tot_c == 80) and g_tiers_all_ok and ps_all_ok

        # --- Leaders (80 — 1 per Sub-Faction, 8 per Tribe, 8 per Playstyle, unified 1 Mana, Option C) ---
        leaders = [c for c in cards if c.get("type") == "leader"]
        ld_tr = Counter(c.get("tribe_name", "") for c in leaders)
        ld_ps = Counter(c.get("playstyle_name", "") for c in leaders)
        ld_tot_ok = (len(leaders) == 80)
        _apply_box_state(self.leaders_canvas, self.leaders_boxes["total"], ld_tot_ok, str(len(leaders)), "80")
        ld_tr_ok = True
        for tk_, _ in TRIBES_ORDER:
            tv = ld_tr[tk_]
            tok = (tv == 8)
            if not tok:
                ld_tr_ok = False
            _apply_box_state(self.leaders_canvas, self.leaders_boxes[f"tr_{tk_}"], tok, str(tv), "8")
        ld_ps_ok = True
        for pk, _ in PLAYSTYLES_ORDER:
            pv = ld_ps[pk]
            pok = (pv == 8)
            if not pok:
                ld_ps_ok = False
            _apply_box_state(self.leaders_canvas, self.leaders_boxes[f"ps_{pk}"], pok, str(pv), "8")
        ld_m_cnt = Counter(int(c.get("mana", 0) or 0) for c in leaders)
        ld_m1, ld_m2 = ld_m_cnt[1], ld_m_cnt[2]
        ld_m_ok = (ld_m1 == 80 and ld_m2 == 0)
        _apply_box_state(self.leaders_canvas, self.leaders_boxes["ld_m1"], ld_m_ok, str(ld_m1), "80")
        _apply_box_state(self.leaders_canvas, self.leaders_boxes["ld_m2"], ld_m_ok, str(ld_m2), "0", "موحّد 1 مانا" if ld_m_ok else "غير موحّد!")

        ld_sf_uniq = len({(c.get("tribe_name", ""), str(c.get("visual_family") or "")) for c in leaders if c.get("visual_family")})
        ld_tp_cnt = Counter((c.get("tribe_name", ""), c.get("playstyle_name", "")) for c in leaders)
        ld_max_dup = max(ld_tp_cnt.values()) if ld_tp_cnt else 0
        ld_sf_ok = (ld_sf_uniq == 80) and (ld_max_dup <= 2)
        _apply_box_state(self.leaders_canvas, self.leaders_boxes["ld_dup"], ld_sf_ok, str(ld_sf_uniq), "80", "خيار C مضبوط" if ld_sf_ok else "خلل فصائل!")

        self.other_ok_map["leaders"] = ld_tot_ok and ld_tr_ok and ld_ps_ok and ld_m_ok and ld_sf_ok

        # --- Environments (10) ---
        envs = [c for c in cards if c.get("type") == "environment"]
        ev_el = Counter(c.get("element_name", "") for c in envs)
        ev_mana_bad = sum(1 for c in envs if int(c.get("mana", 0) or 0) != 1 or int(c.get("tier", 0) or 0) != 1)
        ev_tot_ok = (len(envs) == 10) and (ev_mana_bad == 0)
        ev_el_ok = True
        for el in ELEMENTS_ORDER:
            evv = ev_el[el]
            el_bad = sum(1 for c in envs if c.get("element_name") == el and (int(c.get("mana", 0) or 0) != 1 or int(c.get("tier", 0) or 0) != 1))
            eok = (evv == 1) and (el_bad == 0)
            if not eok:
                ev_el_ok = False
            _apply_box_state(self.envs_canvas, self.envs_boxes[f"el_{el}"], eok, str(evv), "1", "\u200f1 مانا")
        self.other_ok_map["environments"] = ev_tot_ok and ev_el_ok

        # --- Power Pyramid Matrix (Table 1: Regular Monsters + Table 2: Barriers & Evolving) ---
        reg_mons_c = [c for c in cards if c.get("type") == "monster" and not c.get("is_barrier") and not c.get("is_evolving") and int(c.get("id", 0)) <= 1470]
        bars_c = [c for c in cards if c.get("type") == "monster" and c.get("is_barrier")]
        evos_c = [c for c in cards if c.get("type") == "monster" and (c.get("is_evolving") or int(c.get("id", 0)) > 1470)]

        def _is_ab_c(c: dict) -> bool:
            return any("stance" in str(a.get("kind", "")).lower() for a in c.get("actives", []))
        std_m_mat = {
            1: {"c1": 7, "c2": 5, "c3": 0, "c4": 0, "ab": 1},
            2: {"c1": 7, "c2": 6, "c3": 3, "c4": 0, "ab": 1},
            3: {"c1": 5, "c2": 5, "c3": 6, "c4": 0, "ab": 1},
            4: {"c1": 2, "c2": 4, "c3": 6, "c4": 0, "ab": 1},
            5: {"c1": 1, "c2": 3, "c3": 2, "c4": 2, "ab": 1},
            6: {"c1": 1, "c2": 1, "c3": 1, "c4": 2, "ab": 1},
            7: {"c1": 1, "c2": 1, "c3": 1, "c4": 1, "ab": 1},
        }
        std_combo_mat = {
            1: {"1P": 3, "1A": 4, "2P": 4, "1P+1A": 1, "2A": 0, "2P+1A": 0, "1P+2A": 0, "2P+2A": 0},
            2: {"1P": 6, "1A": 1, "2P": 1, "1P+1A": 4, "2A": 1, "2P+1A": 3, "1P+2A": 0, "2P+2A": 0},
            3: {"1P": 4, "1A": 1, "2P": 1, "1P+1A": 3, "2A": 1, "2P+1A": 6, "1P+2A": 0, "2P+2A": 0},
            4: {"1P": 1, "1A": 1, "2P": 2, "1P+1A": 1, "2A": 1, "2P+1A": 4, "1P+2A": 2, "2P+2A": 0},
            5: {"1P": 1, "1A": 0, "2P": 1, "1P+1A": 2, "2A": 0, "2P+1A": 1, "1P+2A": 1, "2P+2A": 2},
            6: {"1P": 0, "1A": 1, "2P": 0, "1P+1A": 1, "2A": 0, "2P+1A": 1, "1P+2A": 0, "2P+2A": 2},
            7: {"1P": 0, "1A": 1, "2P": 1, "1P+1A": 0, "2A": 0, "2P+1A": 0, "1P+2A": 1, "2P+2A": 1},
        }
        std_pas_t = {1: 12, 2: 18, 3: 21, 4: 16, 5: 12, 6: 7, 7: 5}
        std_skl_t = {1: 5, 2: 10, 3: 12, 4: 12, 5: 9, 6: 7, 7: 5}
        std_b_mat = {
            1: {"b1": 3, "b2": 0, "bab": 0, "evo": 3},
            2: {"b1": 3, "b2": 0, "bab": 0, "evo": 2},
            3: {"b1": 2, "b2": 0, "bab": 1, "evo": 2},
            4: {"b1": 1, "b2": 1, "bab": 0, "evo": 1},
            5: {"b1": 1, "b2": 0, "bab": 1, "evo": 0},
            6: {"b1": 0, "b2": 1, "bab": 0, "evo": 0},
            7: {"b1": 0, "b2": 0, "bab": 1, "evo": 0},
        }
        m_counts: dict[str, Counter] = {e: Counter() for e in ELEMENTS_ORDER}
        b_counts: dict[str, Counter] = {e: Counter() for e in ELEMENTS_ORDER}
        for c in reg_mons_c:
            el = c.get("element_name", "")
            t = int(c.get("tier", 0) or 0)
            if el not in m_counts or not (1 <= t <= 7):
                continue
            if _is_ab_c(c):
                m_counts[el][(t, "ab")] += 1
            else:
                tot_ab = int(c.get("p_cnt", 0)) + int(c.get("a_cnt", 0))
                ck = f"c{min(4, max(1, tot_ab))}"
                m_counts[el][(t, ck)] += 1
        for c in bars_c:
            el = c.get("element_name", "")
            t = int(c.get("tier", 0) or 0)
            if el not in b_counts or not (1 <= t <= 7):
                continue
            if _is_ab_c(c):
                b_counts[el][(t, "bab")] += 1
            else:
                pc = int(c.get("p_cnt", 0))
                b_counts[el][(t, "b2" if pc >= 2 else "b1")] += 1
        for c in evos_c:
            el = c.get("element_name", "")
            t = int(c.get("tier", 0) or 0)
            if el in b_counts and 1 <= t <= 7:
                b_counts[el][(t, "evo")] += 1

        combo_counts: dict[str, Counter] = {e: Counter() for e in ELEMENTS_ORDER}
        pas_counts: dict[str, Counter] = {e: Counter() for e in ELEMENTS_ORDER}
        skl_counts: dict[str, Counter] = {e: Counter() for e in ELEMENTS_ORDER}
        for c in reg_mons_c:
            el = c.get("element_name", "")
            t = int(c.get("tier", 0) or 0)
            if el not in combo_counts or not (1 <= t <= 7) or _is_ab_c(c):
                continue
            p_n = int(c.get("p_cnt", 0))
            a_n = int(c.get("a_cnt", 0))
            ck_name = (f"{p_n}P" if p_n else "") + ("+" if p_n and a_n else "") + (f"{a_n}A" if a_n else "")
            combo_counts[el][(t, ck_name)] += 1
            pas_counts[el][t] += p_n
            skl_counts[el][t] += a_n

        std_bar_pas_t = {1: 3, 2: 3, 3: 3, 4: 3, 5: 2, 6: 2, 7: 1}
        std_bar_ab_t = {1: 0, 2: 0, 3: 1, 4: 0, 5: 1, 6: 0, 7: 1}
        bar_pas_counts: dict[str, Counter] = {e: Counter() for e in ELEMENTS_ORDER}
        bar_ab_counts: dict[str, Counter] = {e: Counter() for e in ELEMENTS_ORDER}
        for c in bars_c:
            el = c.get("element_name", "")
            t = int(c.get("tier", 0) or 0)
            if el not in bar_pas_counts or not (1 <= t <= 7):
                continue
            bar_pas_counts[el][t] += int(c.get("p_cnt", 0))
            if _is_ab_c(c):
                bar_ab_counts[el][t] += 1

        def _r_cells(pas_by_t: dict, ab_by_t: dict, mult: int) -> dict[str, tuple]:
            out: dict[str, tuple] = {}
            tot_p = tot_a = 0
            for t in range(1, 8):
                p_v, a_v0 = pas_by_t[t], ab_by_t[t]
                tot_p += p_v
                tot_a += a_v0
                a_v = p_v + a_v0
                sp, sa0 = std_bar_pas_t[t] * mult, std_bar_ab_t[t] * mult
                std_tot = std_bar_pas_t[t] + std_bar_ab_t[t]
                pp = int(round(p_v * 100 / a_v)) if a_v else 0
                ap = 100 - pp if a_v else 0
                std_pp = int(round(std_bar_pas_t[t] * 100 / std_tot))
                out[f"r_{t}_abil"] = (a_v == (sp + sa0), str(a_v), str(sp + sa0))
                out[f"r_{t}_pas"] = (p_v == sp, str(p_v), str(sp))
                out[f"r_{t}_ab"] = (a_v0 == sa0, str(a_v0), str(sa0))
                out[f"r_{t}_ppct"] = (pp == std_pp, f"{pp}%", f"{std_pp}%")
                out[f"r_{t}_apct"] = (ap == 100 - std_pp, f"{ap}%", f"{100 - std_pp}%")
                out[f"r_{t}_sumpct"] = (pp + ap == 100, f"{pp + ap}%", "100%")
            a_t = tot_p + tot_a
            sum_p = sum(std_bar_pas_t.values()) * mult
            sum_a = sum(std_bar_ab_t.values()) * mult
            pp_t = int(round(tot_p * 100 / a_t)) if a_t else 0
            std_pp_t = int(round(sum(std_bar_pas_t.values()) * 100 / (sum(std_bar_pas_t.values()) + sum(std_bar_ab_t.values()))))
            out["r_0_abil"] = (a_t == sum_p + sum_a, str(a_t), str(sum_p + sum_a))
            out["r_0_pas"] = (tot_p == sum_p, str(tot_p), str(sum_p))
            out["r_0_ab"] = (tot_a == sum_a, str(tot_a), str(sum_a))
            out["r_0_ppct"] = (pp_t == std_pp_t, f"{pp_t}%", f"{std_pp_t}%")
            out["r_0_apct"] = ((100 - pp_t) == 100 - std_pp_t, f"{100 - pp_t}%", f"{100 - std_pp_t}%")
            out["r_0_sumpct"] = (True, "100%", "100%")
            return out

        def _q_cells(pas_by_t: dict, skl_by_t: dict, mult: int) -> dict[str, tuple]:
            out: dict[str, tuple] = {}
            tot_p = tot_s = 0
            for t in range(1, 8):
                p_v, s_v = pas_by_t[t], skl_by_t[t]
                tot_p += p_v
                tot_s += s_v
                a_v = p_v + s_v
                sp, ss = std_pas_t[t] * mult, std_skl_t[t] * mult
                sa = sp + ss
                pp = int(round(p_v * 100 / a_v)) if a_v else 0
                sp_pct = int(round(s_v * 100 / a_v)) if a_v else 0
                std_pp = int(round(std_pas_t[t] * 100 / (std_pas_t[t] + std_skl_t[t])))
                std_sp = 100 - std_pp
                out[f"q_{t}_abil"] = (a_v == sa, str(a_v), str(sa))
                out[f"q_{t}_pas"] = (p_v == sp, str(p_v), str(sp))
                out[f"q_{t}_skl"] = (s_v == ss, str(s_v), str(ss))
                out[f"q_{t}_ppct"] = (pp == std_pp, f"{pp}%", f"{std_pp}%")
                out[f"q_{t}_spct"] = (sp_pct == std_sp, f"{sp_pct}%", f"{std_sp}%")
                out[f"q_{t}_sumpct"] = (pp + sp_pct == 100, f"{pp + sp_pct}%", "100%")
            a_t = tot_p + tot_s
            sum_p = sum(std_pas_t.values()) * mult
            sum_s = sum(std_skl_t.values()) * mult
            pp_t = int(round(tot_p * 100 / a_t)) if a_t else 0
            sp_t = 100 - pp_t if a_t else 0
            std_pp_t = int(round(sum(std_pas_t.values()) * 100 / (sum(std_pas_t.values()) + sum(std_skl_t.values()))))
            out["q_0_abil"] = (a_t == sum_p + sum_s, str(a_t), str(sum_p + sum_s))
            out["q_0_pas"] = (tot_p == sum_p, str(tot_p), str(sum_p))
            out["q_0_skl"] = (tot_s == sum_s, str(tot_s), str(sum_s))
            out["q_0_ppct"] = (pp_t == std_pp_t, f"{pp_t}%", f"{std_pp_t}%")
            out["q_0_spct"] = (sp_t == 100 - std_pp_t, f"{sp_t}%", f"{100 - std_pp_t}%")
            out["q_0_sumpct"] = (pp_t + sp_t == 100, f"{pp_t + sp_t}%", "100%")
            return out

        std_role_mat = {
            1: {"Attacker": 4, "Defender": 3, "Support": 2, "Assassin": 2, "Disruptor": 2},
            2: {"Attacker": 4, "Defender": 4, "Support": 3, "Assassin": 3, "Disruptor": 3},
            3: {"Attacker": 5, "Defender": 4, "Support": 3, "Assassin": 2, "Disruptor": 3},
            4: {"Attacker": 4, "Defender": 3, "Support": 2, "Assassin": 2, "Disruptor": 2},
            5: {"Attacker": 3, "Defender": 3, "Support": 1, "Assassin": 1, "Disruptor": 1},
            6: {"Attacker": 1, "Defender": 2, "Support": 1, "Assassin": 1, "Disruptor": 1},
            7: {"Attacker": 1, "Defender": 1, "Support": 1, "Assassin": 1, "Disruptor": 1},
        }
        std_ab_role = {"Attacker": 2, "Defender": 2, "Support": 1, "Assassin": 1, "Disruptor": 1}
        std_evo_mat_el = {
            1: {"1P": 1, "1A": 1, "2P": 1, "1P+1A": 0, "2P+1A": 0, "1P+2A": 0},
            2: {"1P": 1, "1A": 0, "2P": 0, "1P+1A": 1, "2P+1A": 0, "1P+2A": 0},
            3: {"1P": 0, "1A": 0, "2P": 0, "1P+1A": 1, "2P+1A": 1, "1P+2A": 0},
            4: {"1P": 0, "1A": 0, "2P": 0, "1P+1A": 0, "2P+1A": 0, "1P+2A": 1},
        }
        evo_pat_keys = ("1P", "1A", "2P", "1P+1A", "2P+1A", "1P+2A")
        rl_counts: dict[str, Counter] = {e: Counter() for e in ELEMENTS_ORDER}
        abr_counts: dict[str, Counter] = {e: Counter() for e in ELEMENTS_ORDER}
        evo_pat_el: dict[str, Counter] = {e: Counter() for e in ELEMENTS_ORDER}
        evo_pas_el: dict[str, Counter] = {e: Counter() for e in ELEMENTS_ORDER}
        evo_skl_el: dict[str, Counter] = {e: Counter() for e in ELEMENTS_ORDER}
        evo_cnt_el: dict[str, Counter] = {e: Counter() for e in ELEMENTS_ORDER}
        ab_reg_ps_el: dict[str, Counter] = {e: Counter() for e in ELEMENTS_ORDER}
        ab_bar_ps_el: dict[str, Counter] = {e: Counter() for e in ELEMENTS_ORDER}
        evo_ps_el: dict[str, Counter] = {e: Counter() for e in ELEMENTS_ORDER}
        std_evo_pas = {1: 3, 2: 2, 3: 3, 4: 1}
        std_evo_skl = {1: 1, 2: 1, 3: 2, 4: 2}
        std_evo_n = {1: 3, 2: 2, 3: 2, 4: 1}
        for c in evos_c:
            el = c.get("element_name", "")
            et = int(c.get("tier", 0) or 0)
            ps_k = c.get("playstyle_name", "")
            if el in evo_ps_el and ps_k:
                evo_ps_el[el][ps_k] += 1
            if el in evo_pat_el and 1 <= et <= 4:
                pn = int(c.get("p_cnt", 0))
                an = int(c.get("a_cnt", 0))
                pk_ev = (f"{pn}P" if pn else "") + ("+" if pn and an else "") + (f"{an}A" if an else "")
                evo_pat_el[el][(et, pk_ev)] += 1
                evo_pas_el[el][et] += pn
                evo_skl_el[el][et] += an
                evo_cnt_el[el][et] += 1
        for c in reg_mons_c:
            el = c.get("element_name", "")
            t = int(c.get("tier", 0) or 0)
            rk = c.get("role_name", "")
            ps_k = c.get("playstyle_name", "")
            if el in rl_counts and 1 <= t <= 7 and rk:
                rl_counts[el][(t, rk)] += 1
                if _is_ab_c(c):
                    abr_counts[el][rk] += 1
                    if ps_k:
                        ab_reg_ps_el[el][ps_k] += 1
        for c in bars_c:
            el = c.get("element_name", "")
            ps_k = c.get("playstyle_name", "")
            if el in ab_bar_ps_el and ps_k and _is_ab_c(c):
                ab_bar_ps_el[el][ps_k] += 1

        self.matrix_snapshots.clear()
        for el in ELEMENTS_ORDER:
            snap_e: dict[str, tuple] = {}
            e_all_ok = True
            for t in range(1, 8):
                for ck, std_v in std_combo_mat[t].items():
                    v = combo_counts[el][(t, ck)]
                    ok_c = (v == std_v)
                    if not ok_c:
                        e_all_ok = False
                    snap_e[f"c_{t}_{ck}"] = (ok_c, str(v), str(std_v))
            q_e = _q_cells({t: pas_counts[el][t] for t in range(1, 8)}, {t: skl_counts[el][t] for t in range(1, 8)}, 1)
            snap_e.update(q_e)
            r_e = _r_cells({t: bar_pas_counts[el][t] for t in range(1, 8)}, {t: bar_ab_counts[el][t] for t in range(1, 8)}, 1)
            snap_e.update(r_e)
            if not all(v[0] for v in r_e.values()):
                e_all_ok = False
            for t in range(1, 8):
                for rk, _ in ROLE_DEFS:
                    rv = rl_counts[el][(t, rk)]
                    sv = std_role_mat[t][rk]
                    ok_r = (rv == sv)
                    if not ok_r:
                        e_all_ok = False
                    snap_e[f"rl_{t}_{rk}"] = (ok_r, str(rv), str(sv))
            for rk, _ in ROLE_DEFS:
                rv_tot = sum(rl_counts[el][(t, rk)] for t in range(1, 8))
                sv_tot = sum(std_role_mat[t][rk] for t in range(1, 8))
                ok_rt = (rv_tot == sv_tot)
                if not ok_rt:
                    e_all_ok = False
                snap_e[f"rl_0_{rk}"] = (ok_rt, str(rv_tot), str(sv_tot))
            for rk, _ in ROLE_DEFS:
                abv = abr_counts[el][rk]
                abs_v = std_ab_role[rk]
                ok_ab = (abv == abs_v)
                if not ok_ab:
                    e_all_ok = False
                snap_e[f"abr_{rk}"] = (ok_ab, str(abv), str(abs_v))
            for et in range(1, 5):
                for ek, sv in std_evo_mat_el[et].items():
                    v = evo_pat_el[el][(et, ek)]
                    ok_ev = (v == sv)
                    if not ok_ev:
                        e_all_ok = False
                    snap_e[f"ev_{et}_{ek}"] = (ok_ev, str(v), str(sv))
                ep, es, en = evo_pas_el[el][et], evo_skl_el[el][et], evo_cnt_el[el][et]
                sp, ss, sn = std_evo_pas[et], std_evo_skl[et], std_evo_n[et]
                avg_v = (ep + es) / en if en else 0.0
                avg_s = (sp + ss) / sn
                pp_v = int(round(ep * 100 / (ep + es))) if (ep + es) else 0
                pp_s = int(round(sp * 100 / (sp + ss)))
                ok_avg = (ep + es == sp + ss)
                ok_pct = (pp_v == pp_s)
                if not (ok_avg and ok_pct):
                    e_all_ok = False
                snap_e[f"ev_{et}_avg"] = (ok_avg, f"{avg_v:.2f}", f"{avg_s:.2f}")
                snap_e[f"ev_{et}_pct"] = (ok_pct, f"{pp_v}%/{100 - pp_v}%", f"{pp_s}%/{100 - pp_s}%")
            for ek in evo_pat_keys:
                vt = sum(evo_pat_el[el][(et, ek)] for et in range(1, 5))
                st = sum(std_evo_mat_el[et][ek] for et in range(1, 5))
                ok_et = (vt == st)
                if not ok_et:
                    e_all_ok = False
                snap_e[f"ev_0_{ek}"] = (ok_et, str(vt), str(st))
            ep0 = sum(evo_pas_el[el][et] for et in range(1, 5))
            es0 = sum(evo_skl_el[el][et] for et in range(1, 5))
            en0 = sum(evo_cnt_el[el][et] for et in range(1, 5))
            pp0 = int(round(ep0 * 100 / (ep0 + es0))) if (ep0 + es0) else 0
            snap_e["ev_0_avg"] = (ep0 + es0 == 15, f"{(ep0 + es0) / en0:.2f}" if en0 else "0.00", "1.88")
            snap_e["ev_0_pct"] = (pp0 == 60, f"{pp0}%/{100 - pp0}%", "60%/40%")
            std_ra_c = {
                "Attacker":  {1: 6, 2: 7, 3: 6, 4: 1},
                "Defender":  {1: 6, 2: 6, 3: 5, 4: 1},
                "Disruptor": {1: 4, 2: 4, 3: 3, 4: 1},
                "Support":   {1: 4, 2: 4, 3: 3, 4: 1},
                "Assassin":  {1: 4, 2: 4, 3: 2, 4: 1},
            }
            for rk, _ in ROLE_DEFS:
                grp_re = [c for c in reg_mons_c if c.get("element_name") == el and c.get("role_name") == rk and not _is_ab_c(c)]
                cc_re = Counter(int(c.get("p_cnt", 0)) + int(c.get("a_cnt", 0)) for c in grp_re)
                tp_re = sum(int(c.get("p_cnt", 0)) for c in grp_re)
                ta_re = sum(int(c.get("a_cnt", 0)) for c in grp_re)
                avg_re = (tp_re + ta_re) / len(grp_re) if grp_re else 0.0
                pp_re = int(round(tp_re * 100 / (tp_re + ta_re))) if (tp_re + ta_re) else 0
                st_c = std_ra_c[rk]
                st_tot_n = sum(st_c.values())
                st_avg = sum(k * v for k, v in st_c.items()) / st_tot_n if st_tot_n else 0.0
                for k_n in range(1, 5):
                    ok_kn = (cc_re[k_n] == st_c[k_n])
                    if not ok_kn:
                        e_all_ok = False
                    snap_e[f"ra_{rk}_c{k_n}"] = (ok_kn, str(cc_re[k_n]), str(st_c[k_n]))
                ok_avg_re = (abs(avg_re - st_avg) < 0.005)
                ok_pct_re = (52 <= pp_re <= 68)
                if not (ok_avg_re and ok_pct_re):
                    e_all_ok = False
                snap_e[f"ra_{rk}_avg"] = (ok_avg_re, f"{avg_re:.2f}", f"{st_avg:.2f}")
                snap_e[f"ra_{rk}_pct"] = (ok_pct_re, f"{pp_re}%/{100 - pp_re}%", "60%/40%")
            if not all(v[0] for v in q_e.values()):
                e_all_ok = False
            for t in range(1, 8):
                for ck, std_v in std_m_mat[t].items():
                    v = m_counts[el][(t, ck)]
                    ok_c = (v == std_v)
                    if not ok_c:
                        e_all_ok = False
                    snap_e[f"m_{t}_{ck}"] = (ok_c, str(v), str(std_v))
                for ck, std_v in std_b_mat[t].items():
                    v = b_counts[el][(t, ck)]
                    ok_c = (v == std_v)
                    if not ok_c:
                        e_all_ok = False
                    snap_e[f"b_{t}_{ck}"] = (ok_c, str(v), str(std_v))
            for pk, _ in PLAYSTYLES_ORDER:
                vr = ab_reg_ps_el[el][pk]
                vb = ab_bar_ps_el[el][pk]
                vt_ab = vr + vb
                ok_abr = (vr <= 1)
                ok_abb = (vb <= 1)
                ok_evp = (evo_ps_el[el][pk] <= 1)
                if not (ok_abr and ok_abb and ok_evp):
                    e_all_ok = False
                snap_e[f"abps_reg_{pk}"] = (ok_abr, str(vr), "0-1")
                snap_e[f"abps_bar_{pk}"] = (ok_abb, str(vb), "0-1")
                snap_e[f"abps_tot_{pk}"] = (vt_ab == 1, str(vt_ab), "1")
                vev = evo_ps_el[el][pk]
                snap_e[f"evps_{pk}"] = (ok_evp, str(vev), "0-1")
            self.matrix_snapshots[el] = snap_e
            self.matrix_ok_map[el] = e_all_ok

        snap_all: dict[str, tuple] = {}
        for t in range(1, 8):
            for ck, std_v in std_combo_mat[t].items():
                v = sum(combo_counts[e][(t, ck)] for e in ELEMENTS_ORDER)
                ok_c = all(self.matrix_snapshots[e][f"c_{t}_{ck}"][0] for e in ELEMENTS_ORDER)
                snap_all[f"c_{t}_{ck}"] = (ok_c, str(v), str(std_v * len(ELEMENTS_ORDER)))
            for ck, std_v in std_m_mat[t].items():
                v = sum(m_counts[e][(t, ck)] for e in ELEMENTS_ORDER)
                ok_c = all(self.matrix_snapshots[e][f"m_{t}_{ck}"][0] for e in ELEMENTS_ORDER)
                snap_all[f"m_{t}_{ck}"] = (ok_c, str(v), str(std_v * len(ELEMENTS_ORDER)))
            for ck, std_v in std_b_mat[t].items():
                v = sum(b_counts[e][(t, ck)] for e in ELEMENTS_ORDER)
                ok_c = all(self.matrix_snapshots[e][f"b_{t}_{ck}"][0] for e in ELEMENTS_ORDER)
                snap_all[f"b_{t}_{ck}"] = (ok_c, str(v), str(std_v * len(ELEMENTS_ORDER)))
        snap_all.update(_q_cells(
            {t: sum(pas_counts[e][t] for e in ELEMENTS_ORDER) for t in range(1, 8)},
            {t: sum(skl_counts[e][t] for e in ELEMENTS_ORDER) for t in range(1, 8)},
            len(ELEMENTS_ORDER),
        ))
        snap_all.update(_r_cells(
            {t: sum(bar_pas_counts[e][t] for e in ELEMENTS_ORDER) for t in range(1, 8)},
            {t: sum(bar_ab_counts[e][t] for e in ELEMENTS_ORDER) for t in range(1, 8)},
            len(ELEMENTS_ORDER),
        ))
        for t in range(1, 8):
            for rk, _ in ROLE_DEFS:
                rv = sum(rl_counts[e][(t, rk)] for e in ELEMENTS_ORDER)
                sv = std_role_mat[t][rk] * len(ELEMENTS_ORDER)
                ok_r = all(self.matrix_snapshots[e][f"rl_{t}_{rk}"][0] for e in ELEMENTS_ORDER)
                snap_all[f"rl_{t}_{rk}"] = (ok_r, str(rv), str(sv))
        for rk, _ in ROLE_DEFS:
            rv_tot = sum(rl_counts[e][(t, rk)] for e in ELEMENTS_ORDER for t in range(1, 8))
            sv_tot = sum(std_role_mat[t][rk] for t in range(1, 8)) * len(ELEMENTS_ORDER)
            ok_rt = all(self.matrix_snapshots[e][f"rl_0_{rk}"][0] for e in ELEMENTS_ORDER)
            snap_all[f"rl_0_{rk}"] = (ok_rt, str(rv_tot), str(sv_tot))
        for rk, _ in ROLE_DEFS:
            abv = sum(abr_counts[e][rk] for e in ELEMENTS_ORDER)
            abs_v = std_ab_role[rk] * len(ELEMENTS_ORDER)
            ok_ab = all(self.matrix_snapshots[e][f"abr_{rk}"][0] for e in ELEMENTS_ORDER)
            snap_all[f"abr_{rk}"] = (ok_ab, str(abv), str(abs_v))
        for et in range(1, 5):
            for ek, sv in std_evo_mat_el[et].items():
                v = sum(evo_pat_el[e][(et, ek)] for e in ELEMENTS_ORDER)
                ok_ev = all(self.matrix_snapshots[e][f"ev_{et}_{ek}"][0] for e in ELEMENTS_ORDER)
                snap_all[f"ev_{et}_{ek}"] = (ok_ev, str(v), str(sv * len(ELEMENTS_ORDER)))
            ep = sum(evo_pas_el[e][et] for e in ELEMENTS_ORDER)
            es = sum(evo_skl_el[e][et] for e in ELEMENTS_ORDER)
            en = sum(evo_cnt_el[e][et] for e in ELEMENTS_ORDER)
            sp, ss, sn = std_evo_pas[et], std_evo_skl[et], std_evo_n[et]
            avg_v = (ep + es) / en if en else 0.0
            avg_s = (sp + ss) / sn
            pp_v = int(round(ep * 100 / (ep + es))) if (ep + es) else 0
            pp_s = int(round(sp * 100 / (sp + ss)))
            ok_avg_a = all(self.matrix_snapshots[e][f"ev_{et}_avg"][0] for e in ELEMENTS_ORDER)
            ok_pct_a = all(self.matrix_snapshots[e][f"ev_{et}_pct"][0] for e in ELEMENTS_ORDER)
            snap_all[f"ev_{et}_avg"] = (ok_avg_a, f"{avg_v:.2f}", f"{avg_s:.2f}")
            snap_all[f"ev_{et}_pct"] = (ok_pct_a, f"{pp_v}%/{100 - pp_v}%", f"{pp_s}%/{100 - pp_s}%")
        for ek in evo_pat_keys:
            vt = sum(evo_pat_el[e][(et, ek)] for e in ELEMENTS_ORDER for et in range(1, 5))
            st = sum(std_evo_mat_el[et][ek] for et in range(1, 5)) * len(ELEMENTS_ORDER)
            ok_et = all(self.matrix_snapshots[e][f"ev_0_{ek}"][0] for e in ELEMENTS_ORDER)
            snap_all[f"ev_0_{ek}"] = (ok_et, str(vt), str(st))
        ep0 = sum(evo_pas_el[e][et] for e in ELEMENTS_ORDER for et in range(1, 5))
        es0 = sum(evo_skl_el[e][et] for e in ELEMENTS_ORDER for et in range(1, 5))
        en0 = sum(evo_cnt_el[e][et] for e in ELEMENTS_ORDER for et in range(1, 5))
        pp0 = int(round(ep0 * 100 / (ep0 + es0))) if (ep0 + es0) else 0
        snap_all["ev_0_avg"] = (all(self.matrix_snapshots[e]["ev_0_avg"][0] for e in ELEMENTS_ORDER), f"{(ep0 + es0) / en0:.2f}" if en0 else "0.00", "1.88")
        snap_all["ev_0_pct"] = (all(self.matrix_snapshots[e]["ev_0_pct"][0] for e in ELEMENTS_ORDER), f"{pp0}%/{100 - pp0}%", "60%/40%")
        for rk, _ in ROLE_DEFS:
            grp_ra = [c for c in reg_mons_c if c.get("role_name") == rk and not _is_ab_c(c)]
            cc_ra = Counter(int(c.get("p_cnt", 0)) + int(c.get("a_cnt", 0)) for c in grp_ra)
            tp_ra = sum(int(c.get("p_cnt", 0)) for c in grp_ra)
            ta_ra = sum(int(c.get("a_cnt", 0)) for c in grp_ra)
            avg_ra = (tp_ra + ta_ra) / len(grp_ra) if grp_ra else 0.0
            pp_ra = int(round(tp_ra * 100 / (tp_ra + ta_ra))) if (tp_ra + ta_ra) else 0
            st_c_g = {
                "Attacker":  {1: 60, 2: 70, 3: 60, 4: 10},
                "Defender":  {1: 60, 2: 60, 3: 50, 4: 10},
                "Disruptor": {1: 40, 2: 40, 3: 30, 4: 10},
                "Support":   {1: 40, 2: 40, 3: 30, 4: 10},
                "Assassin":  {1: 40, 2: 40, 3: 20, 4: 10},
            }[rk]
            st_avg_g = sum(k * v for k, v in st_c_g.items()) / sum(st_c_g.values())
            ok_avg_g = (abs(avg_ra - st_avg_g) < 0.005)
            ok_pct_g = (55 <= pp_ra <= 65)
            for k_n in range(1, 5):
                snap_all[f"ra_{rk}_c{k_n}"] = (cc_ra[k_n] == st_c_g[k_n], str(cc_ra[k_n]), str(st_c_g[k_n]))
            snap_all[f"ra_{rk}_avg"] = (ok_avg_g, f"{avg_ra:.2f}", f"{st_avg_g:.2f}")
            snap_all[f"ra_{rk}_pct"] = (ok_pct_g, f"{pp_ra}%/{100 - pp_ra}%", "60%/40%")
        for pk, _ in PLAYSTYLES_ORDER:
            vr_all = sum(ab_reg_ps_el[e][pk] for e in ELEMENTS_ORDER)
            vb_all = sum(ab_bar_ps_el[e][pk] for e in ELEMENTS_ORDER)
            vt_all = vr_all + vb_all
            snap_all[f"abps_reg_{pk}"] = (vr_all == 7, str(vr_all), "7")
            snap_all[f"abps_bar_{pk}"] = (vb_all == 3, str(vb_all), "3")
            snap_all[f"abps_tot_{pk}"] = (vt_all == 10, str(vt_all), "10")
            vev_all = sum(evo_ps_el[e][pk] for e in ELEMENTS_ORDER)
            snap_all[f"evps_{pk}"] = (vev_all == 8, str(vev_all), "8")
        self.matrix_snapshots["ALL"] = snap_all
        for el in ELEMENTS_ORDER:
            if el in self.elem_snapshots and el in self.matrix_snapshots:
                self.elem_snapshots[el]["mat"] = self.matrix_snapshots[el]
                self.elem_ok_map[el] = self.elem_ok_map[el] and self.matrix_ok_map[el]
        self.select_elem_tab(self.active_elem_idx)

        # --- Catalog Overview (Global Totals + Structural Integrity) ---
        ov_tot_ok = (len(cards) == 1500)
        ov_reg_ok = (len(reg_mons_c) == 800)
        ov_bar_ok = (len(bars_c) == 150)
        ov_evo_ok = (len(evos_c) == 80)
        ov_sp_ok = (len(spells) == 300)
        ov_cov_ok = (len(covs) == 80)
        ov_ld_ok = (len(leaders) == 80)
        ov_env_ok = (len(envs) == 10)
        _apply_box_state(self.overview_canvas, self.overview_boxes["tot_all"], ov_tot_ok, str(len(cards)), "1500")
        _apply_box_state(self.overview_canvas, self.overview_boxes["tot_reg"], ov_reg_ok, str(len(reg_mons_c)), "800")
        _apply_box_state(self.overview_canvas, self.overview_boxes["tot_bar"], ov_bar_ok, str(len(bars_c)), "150")
        _apply_box_state(self.overview_canvas, self.overview_boxes["tot_evo"], ov_evo_ok, str(len(evos_c)), "80")
        _apply_box_state(self.overview_canvas, self.overview_boxes["tot_sp"], ov_sp_ok, str(len(spells)), "300")
        _apply_box_state(self.overview_canvas, self.overview_boxes["tot_cov"], ov_cov_ok, str(len(covs)), "80")
        _apply_box_state(self.overview_canvas, self.overview_boxes["tot_ld"], ov_ld_ok, str(len(leaders)), "80")
        _apply_box_state(self.overview_canvas, self.overview_boxes["tot_env"], ov_env_ok, str(len(envs)), "10")

        ab_m_tot = sum(1 for c in reg_mons_c if _is_ab_c(c))
        ab_b_tot = sum(1 for c in bars_c if _is_ab_c(c))
        ov_ab_ok = (ab_m_tot == 70) and (ab_b_tot == 30)
        _apply_box_state(self.overview_canvas, self.overview_boxes["tot_ab"], ov_ab_ok, str(ab_m_tot + ab_b_tot), "100", f"\u200f{ab_m_tot} وحش + {ab_b_tot} درع")

        playable_c = [c for c in cards if c.get("type") not in ("leader", "environment")]
        tm_bad_all = sum(1 for c in playable_c if int(c.get("tier", 0) or 0) != int(c.get("mana", 0) or 0))
        ov_tm_ok = (tm_bad_all == 0)
        _apply_box_state(self.overview_canvas, self.overview_boxes["tm_all"], ov_tm_ok, str(len(playable_c) - tm_bad_all), str(len(playable_c)), f"\u200f{tm_bad_all} مخالف")

        et_cnt = Counter((c.get("element_name", ""), c.get("tribe_name", "")) for c in reg_mons_c)
        et_bad = sum(1 for v in et_cnt.values() if v != 8) + max(0, 100 - len(et_cnt))
        _apply_box_state(self.overview_canvas, self.overview_boxes["el_tr"], et_bad == 0, str(100 - et_bad), "100", f"\u200f{et_bad} مخالف")

        sf_el_map: dict[tuple[str, str], Counter] = {}
        for c in reg_mons_c:
            sf_el_map.setdefault((c.get("tribe_name", ""), str(c.get("visual_family") or "")), Counter())[c.get("element_name", "")] += 1
        sf_bad = sum(1 for cnt in sf_el_map.values() if len(cnt) != 10 or any(v != 1 for v in cnt.values()))
        _apply_box_state(self.overview_canvas, self.overview_boxes["sf_el"], len(sf_el_map) == 80 and sf_bad == 0, str(len(sf_el_map) - sf_bad), "80", f"\u200f{sf_bad} مخالف")

        ev_et_dup = sum(1 for v in Counter((c.get("element_name", ""), c.get("tribe_name", "")) for c in evos_c).values() if v > 1)
        _apply_box_state(self.overview_canvas, self.overview_boxes["evo_et"], ev_et_dup == 0, str(ev_et_dup), "0", "\u200f0 مكرر" if ev_et_dup == 0 else f"\u200f{ev_et_dup} مكرر!")

        mon_ps_cnt = Counter(c.get("playstyle_name", "") for c in reg_mons_c)
        mon_ps_bad = sum(1 for pk, _ in PLAYSTYLES_ORDER if mon_ps_cnt[pk] != 80)
        _apply_box_state(self.overview_canvas, self.overview_boxes["mon_ps"], mon_ps_bad == 0, str(10 - mon_ps_bad), "10", f"\u200f{mon_ps_bad} مخالف")

        self.other_ok_map["overview"] = (
            ov_tot_ok and ov_reg_ok and ov_bar_ok and ov_evo_ok and ov_sp_ok and ov_cov_ok and ov_ld_ok and ov_env_ok
            and ov_ab_ok and ov_tm_ok and (et_bad == 0) and (len(sf_el_map) == 80 and sf_bad == 0) and (ev_et_dup == 0) and (mon_ps_bad == 0)
        )

        # --- Populate Element vs Tribe (10 x 10 = 100 cells) Discussion Matrix with Approved Visual Guidance ---
        evt_reg = Counter((c.get("tribe_name", ""), c.get("element_name", "")) for c in reg_mons_c)
        evt_evo = Counter((c.get("tribe_name", ""), c.get("element_name", "")) for c in evos_c)
        self._evt_guidance = {
            ("Undead", "Light"): (
                "صعب — تم الحل البصري", "توجيه بصري",
                "• أصعب بطاقة في الـ 800 وحش: #7 (مصاصو الدماء) = «مصاص دماء منبوذ محترق بشمس بيضاء» (Sun-Seared Ashen Vampire) يتقشر جلده رماداً ويمتص ضوء الأرواح بأنياب وأجنحة خفاشية قاتمة.\n"
                "• باقي الفصائل: هياكل مذهّبة من معابد قديمة بنار روحية بيضاء، دروع مقدسة مفرّغة، وأكفان بيضاء برونات ضوئية."
            ),
            ("Demons", "Water"): (
                "صعب — تم الحل البصري", "توجيه بصري",
                "• ركّز على «جحيم البخار المغلي والأعماق الكبريتية الغارقة» (Scalding Steam & Drowned Chains) مع الحفاظ على القرون والسلاسل الحديدية الصدئة.\n"
                "• خاصة #5 (جبابرة الجحيم) و#7 (الكلاب الشيطانية): أجساد متفحمة يتصاعد منها بخار مغلي، ممنوع المجسّات البحرية (لتجنب التداخل مع الهاوية) وممنوع التلوين الأزرق."
            ),
            ("Demons", "Light"): (
                "صعب — تم الحل البصري", "توجيه بصري",
                "• الهوية: «النور الكاذب والإشعاع الجحيمي الأعمى» (Fallen Radiance) وليس نوراً ملائكياً.\n"
                "• خاصة #1 (العفاريت) و#7 (الكلاب الشيطانية): أجساد سوداء متفحمة مشققة بوميض أبيض حارق وقرون محترقة — ممنوع التوهج الأصفر الرخيص."
            ),
            ("Demons", "Nature"): (
                "صعب — تم الحل البصري", "توجيه بصري",
                "• الهوية: «أشواك دموية سوداء ولحاء متفحم ونباتات لاحمة».\n"
                "• خاصة #3 (فرسان الجحيم) و#5 (جبابرة الجحيم): أبقِ الدروع المعدنية الشيطانية والقرون والسلاسل بارزة وتخترقها الأشواك حتى لا تتشابه مع عمالقة الأشجار (Giants #4)."
            ),
            ("Abyssals", "Nature"): (
                "صعب — تم الحل البصري", "توجيه بصري",
                "• الهوية: «أبواغ كونية طفيلية وجذور أبعاد شاذة».\n"
                "• خاصة #3 (العيون الطافية) = حلقات جذور وأبواغ شاذة حول كرة العيون، و#8 (المرايا المكسورة) = شقوق مرايا تنمو منها جذور بلورية مستحيلة الهندسة."
            ),
            ("Abyssals", "Sand"): (
                "صعب — تم الحل البصري", "توجيه بصري",
                "• ممتازة لـ #8 (مرايا سراب) و#5 (رمال متحركة حية Living Quicksand Ooze).\n"
                "• خاصة #2 (الأخطبوطات الكونية) = مجسّات رملية متماسكة تخرج من دوامة كثبان (Sand-Vortex Kraken) بلا رطوبة، و#7 (الطفيليات) = جراد فراغ جاف بأجنحة غشائية متشققة."
            ),
            ("Beasts", "Sand"): (
                "مقنع — ملاحظة فصيلة", "ملاحظة #5",
                "• فصيلة #5 (وحوش البحار العضوية): «قرش رمال يسبح تحت الكثبان» (Sand-Swimming Dune-Shark) وسلطعونات رملية صخرية بلا مياه.\n"
                "• باقي الفصائل طبيعية جداً (ديدان رمل، ضباع، سحالي شوكية، تنانين رمال)."
            ),
            ("Beasts", "Fire"): (
                "طبيعي جداً — ملاحظة فصيلة", "ملاحظة #5",
                "• فصيلة #5 (وحوش البحار العضوية): «قرش فوهات بركانية بحرية» (Hydrothermal Magma-Shark) بقشور بازلتية مشققة بحمم وبخار مغلي، لا سمكة حمراء."
            ),
            ("Hybrids", "Sand"): (
                "مقنع — ملاحظة فصيلة", "ملاحظة #6",
                "• فصيلة #6 (هجائن البحار): «رجال قرش رمال وسلطعون صحراوي» بقشور رملية متماسكة وأسلحة عظمية/حجرية."
            ),
            ("Hybrids", "Fire"): (
                "طبيعي جداً — ملاحظة فصيلة", "ملاحظة #6",
                "• فصيلة #6 (هجائن البحار): «هجائن فوهات بركانية بحرية» بجلد بازلتي متشقق بالحمم وبخار متصاعد."
            ),
            ("Undead", "Nature"): (
                "مقنع — ملاحظة فصيلة", "توجيه بصري",
                "• الهوية: جثث وهياكل تخترقها الجذور والطحالب والأشواك (Overgrown Undead).\n"
                "• #2 (البانشي) = أوراق ذابلة وضباب، و#7 (مصاصو الدماء) = مصاصو عصارة وأشواك سوداء."
            ),
            ("Celestials", "Dark"): (
                "مقنع — ملاحظة فصيلة", "توجيه بصري",
                "• الهوية: «الكسوف والنجوم الميتة وسماء الليل» — خاصة #5 (ملكات السماء) تتحول لملكات كسوف بأجنحة رماد وحلقات كسوف أسود بحافة ذهبية شاحبة."
            ),
            ("Abyssals", "Fire"): (
                "مقنع — ملاحظة فصيلة", "توجيه بصري",
                "• الهوية: صدوع نجمية محترقة وهلاميات لافا حية — خاصة #2 (الأخطبوطات) و#7 (الطفيليات) بمجسّات بلازما وحمم لا تلوين أحمر."
            ),
            ("Insects", "Ice"): (
                "مقنع — ملاحظة فصيلة", "توجيه بصري",
                "• الهوية: «قشور بلورية صقيعية شفافة» (Cryo-Carapace) كالزجاج الجليدي مع صقيع حاد على المفاصل (خاصة #4 الدبابير و#7 النمل) — ممنوع التلوين الأزرق."
            ),
            ("Giants", "Air"): (
                "مقنع — ملاحظة فصيلة", "توجيه بصري",
                "• الهوية: عمالقة عواصف وسحاب — خاصة #3 (الغولم) = صخور طافية تربطها دوامات ريح مرئية، و#4 (الأشجار) = أشجار قمم جبال عاصفة."
            ),
        }
        for tk_, _ in TRIBES_ORDER:
            for el in ELEMENTS_ORDER:
                w_e = self.evt_boxes[(tk_, el)]
                rv = evt_reg[(tk_, el)]
                g_info = self._evt_guidance.get((tk_, el))
                is_hard = g_info is not None and "صعب" in g_info[0]
                is_note = g_info is not None and not is_hard
                if is_hard:
                    bg, fg = "#3B2809", "#FBBF24"
                elif is_note:
                    bg, fg = "#0F2942", "#38BDF8"
                else:
                    bg, fg = OK_BG, OK_FG
                self.evt_canvas.itemconfig(w_e["rect"], fill=bg, outline=fg)
                self.evt_canvas.itemconfig(w_e["count"], text=str(rv), fill=fg)
                sub_s = f"\u200f{g_info[1]}" if g_info else ""
                self.evt_canvas.itemconfig(w_e["sub"], text=sub_s)

        # --- Populate Table 2: Leaders 10 Tribes x 10 Playstyles (7-to-3 Sub-Faction First = 80 Leaders) ---
        std_ld_c = {
            "Beasts":     {"Alpha": 1, "Sparta": 1, "Pyro": 0, "Viper": 1, "Bastion": 1, "Mirage": 0, "Hive": 2, "Reaper": 0, "Tactician": 1, "Arcane": 1},
            "Insects":    {"Alpha": 0, "Sparta": 0, "Pyro": 1, "Viper": 2, "Bastion": 0, "Mirage": 1, "Hive": 1, "Reaper": 1, "Tactician": 1, "Arcane": 1},
            "Warriors":   {"Alpha": 1, "Sparta": 2, "Pyro": 1, "Viper": 0, "Bastion": 1, "Mirage": 1, "Hive": 1, "Reaper": 0, "Tactician": 1, "Arcane": 0},
            "Giants":     {"Alpha": 1, "Sparta": 1, "Pyro": 1, "Viper": 1, "Bastion": 2, "Mirage": 0, "Hive": 0, "Reaper": 1, "Tactician": 0, "Arcane": 1},
            "Mages":      {"Alpha": 1, "Sparta": 0, "Pyro": 0, "Viper": 1, "Bastion": 0, "Mirage": 1, "Hive": 1, "Reaper": 1, "Tactician": 1, "Arcane": 2},
            "Demons":     {"Alpha": 0, "Sparta": 1, "Pyro": 2, "Viper": 1, "Bastion": 1, "Mirage": 1, "Hive": 1, "Reaper": 1, "Tactician": 0, "Arcane": 0},
            "Abyssals":   {"Alpha": 1, "Sparta": 1, "Pyro": 0, "Viper": 1, "Bastion": 0, "Mirage": 2, "Hive": 0, "Reaper": 1, "Tactician": 1, "Arcane": 1},
            "Undead":     {"Alpha": 1, "Sparta": 0, "Pyro": 1, "Viper": 0, "Bastion": 1, "Mirage": 1, "Hive": 1, "Reaper": 2, "Tactician": 0, "Arcane": 1},
            "Hybrids":    {"Alpha": 0, "Sparta": 1, "Pyro": 1, "Viper": 1, "Bastion": 1, "Mirage": 1, "Hive": 1, "Reaper": 0, "Tactician": 2, "Arcane": 0},
            "Celestials": {"Alpha": 2, "Sparta": 1, "Pyro": 1, "Viper": 0, "Bastion": 1, "Mirage": 0, "Hive": 0, "Reaper": 1, "Tactician": 1, "Arcane": 1},
        }
        cur_ld_tp = Counter((c.get("tribe_name", ""), c.get("playstyle_name", "")) for c in leaders)
        self._ld_cell_details.clear()
        for c in leaders:
            k_tp = (c.get("tribe_name", ""), c.get("playstyle_name", ""))
            sf_ar = str(c.get("visual_family_ar") or c.get("visual_family") or "").strip()
            sf_en = str(c.get("visual_family") or "").strip()
            self._ld_cell_details.setdefault(k_tp, []).append((sf_ar, sf_en))
        for tk_, _ in TRIBES_ORDER:
            for pk, _ in PLAYSTYLES_ORDER:
                rv = cur_ld_tp[(tk_, pk)]
                sv = std_ld_c[tk_][pk]
                sfs = self._ld_cell_details.get((tk_, pk), [])
                short_lbl = " +\n".join(x[0] for x in sfs) if sfs else "—"
                _apply_box_state(self.evt_canvas, self.ld_mat_boxes[(tk_, pk)], rv == sv, str(rv), str(sv), short_lbl)

        # --- Populate Tribe 3D Cross-Tables inside Tribes tab ---
        tr_rl_map: dict[str, Counter] = {tk_: Counter() for tk_, _ in TRIBES_ORDER}
        tr_ab_map: dict[str, Counter] = {tk_: Counter() for tk_, _ in TRIBES_ORDER}
        for c in reg_mons_c:
            tk_ = c.get("tribe_name", "")
            t = int(c.get("tier", 0) or 0)
            if tk_ not in tr_rl_map or not (1 <= t <= 7):
                continue
            rk = c.get("role_name", "")
            if rk:
                tr_rl_map[tk_][(t, rk)] += 1
            if _is_ab_c(c):
                tr_ab_map[tk_][(t, "ab")] += 1
            else:
                kn = min(4, max(1, int(c.get("p_cnt", 0)) + int(c.get("a_cnt", 0))))
                tr_ab_map[tk_][(t, f"c{kn}")] += 1

        for tk_, _ in TRIBES_ORDER:
            mat_t: dict[str, tuple] = {}
            t_mat_ok = True
            for t in range(1, 8):
                for rk, sv in std_role_mat[t].items():
                    v = tr_rl_map[tk_][(t, rk)]
                    ok_r = (v == sv)
                    if not ok_r:
                        t_mat_ok = False
                    mat_t[f"dr_{t}_{rk}"] = (ok_r, str(v), str(sv))
                for ck, sv in std_m_mat[t].items():
                    v = tr_ab_map[tk_][(t, ck)]
                    ok_a = (v == sv)
                    if not ok_a:
                        t_mat_ok = False
                    mat_t[f"da_{t}_{ck}"] = (ok_a, str(v), str(sv))
            for rk, _ in ROLE_DEFS:
                vt = sum(tr_rl_map[tk_][(t, rk)] for t in range(1, 8))
                st = sum(std_role_mat[t][rk] for t in range(1, 8))
                mat_t[f"dr_0_{rk}"] = (vt == st, str(vt), str(st))
            for ck in ("c1", "c2", "c3", "c4", "ab"):
                vt = sum(tr_ab_map[tk_][(t, ck)] for t in range(1, 8))
                st = sum(std_m_mat[t][ck] for t in range(1, 8))
                mat_t[f"da_0_{ck}"] = (vt == st, str(vt), str(st))
            if tk_ in self.tribe_snapshots:
                self.tribe_snapshots[tk_]["mat"] = mat_t
                self.tribe_ok_map[tk_] = self.tribe_ok_map[tk_] and t_mat_ok
        self._render_active_tribe()

        # --- Game Rules Text (2 Balanced Columns: Right = 1, 2, 4, 6 | Left = 3, 5) ---
        rules_sections = load_unity_engine_rules_text(cards)
        right_idxs = {0, 1, 3, 5}
        for txt_w in (self.rules_text_right, self.rules_text_left):
            txt_w.configure(state=tk.NORMAL)
            txt_w.delete("1.0", tk.END)
        for i_sec, (sec_hdr, sec_body) in enumerate(rules_sections):
            target_w = self.rules_text_right if i_sec in right_idxs else self.rules_text_left
            target_w.insert(tk.END, f"\u200f{sec_hdr}\n", "hdr")
            for ln in sec_body.splitlines():
                target_w.insert(tk.END, f"\u200f{ln}\n", "body")
            target_w.insert(tk.END, "\n", "body")
        for txt_w in (self.rules_text_right, self.rules_text_left):
            txt_w.configure(state=tk.DISABLED)

        # --- Duplicates Audit (Live Engine Ops — Approved Cards Only by default!) ---
        self._refresh_approved_duplicates()

        self._style_elem_tab_buttons()
        self._style_tribe_tab_buttons()
        self._refresh_win_paths_tables(cards)
        self._refresh_stats_eval_tab(cards)
        self._refresh_evolving_tab(cards)
        self._refresh_effects_charter_tab()
        self._style_main_tab_buttons()

    def _refresh_stats_eval_tab(self, cards: list[dict]) -> None:
        if not hasattr(self, "se_kpi_cards"):
            return

        role_t1 = {
            "Assassin":  (10, 10),
            "Attacker":  (8,  13),
            "Evolving":  (6,  12),
            "Disruptor": (6,  14),
            "Support":   (5,  15),
            "Defender":  (4,  18),
        }
        role_ar_map = {
            "Assassin":  "مغتال",
            "Attacker":  "مهاجم",
            "Evolving":  "متطور (S1)",
            "Disruptor": "معطّل",
            "Support":   "داعم",
            "Defender":  "مدافع",
        }
        f_slots_mon = {0: 1.00, 1: 1.06, 2: 1.00, 3: 0.95, 4: 0.90}
        f_slots_bar = {1: 1.00, 2: 0.95}
        elem_tilt = {
            "Fire": +0.030, "Electric": +0.024, "Dark": +0.016, "Air": +0.008, "Sand": +0.003,
            "Light": -0.003, "Nature": -0.008, "Water": -0.016, "Ice": -0.024, "Earth": -0.030,
        }

        def _set_se_box_status(key: str, ok_flag: bool) -> None:
            if key not in self.se_table_hdrs:
                return
            box, hdr, badge, title_lbl = self.se_table_hdrs[key]
            if ok_flag:
                box.config(highlightbackground="#065F46", highlightthickness=1)
                hdr.config(bg="#1E293B")
                title_lbl.config(bg="#1E293B", fg=GOLD)
                badge.config(text="OK", bg=BADGE_OK_BG, fg=OK_FG)
            else:
                box.config(highlightbackground="#EF4444", highlightthickness=2)
                hdr.config(bg="#450A0A")
                title_lbl.config(bg="#450A0A", fg="#FECACA")
                badge.config(text="FAIL", bg=BADGE_FAIL_BG, fg="#FECACA")

        atk_def_cnt = def_only_cnt = reg_cnt = evo_cnt = ab_mon_cnt = bar_reg_cnt = bar_ab_cnt = 0
        bar_bad_atk = 0
        evo_bad_tier = 0

        mons_eval: list[dict] = []
        bars_eval: list[dict] = []
        evos_eval: list[dict] = []
        et_pairs: dict[tuple[str, int], Counter] = defaultdict(Counter)
        trt_pairs: dict[tuple[str, int], Counter] = defaultdict(Counter)
        g_pairs: Counter = Counter()
        bar_et_defs: dict[tuple[str, int], Counter] = defaultdict(Counter)

        for c in cards:
            ct = str(c.get("type") or "").lower()
            if ct != "monster":
                continue
            atk_v = int(c.get("atk", 0) or 0)
            def_v = int(c.get("def", 0) or 0)
            t_num = int(c.get("tier", 0) or 0)
            el = str(c.get("element_name") or "")
            tr = str(c.get("tribe_name") or "")
            is_bar = bool(c.get("is_barrier")) or str(c.get("role_name") or "") == "Barrier"
            is_evo = bool(c.get("is_evolving"))
            ps = c.get("passives") or []
            acts = c.get("actives") or []
            ab_acts = [a for a in acts if isinstance(a, dict) and str(a.get("kind", "")).startswith("arm_stance_")]
            non_ab = [a for a in acts if not (isinstance(a, dict) and str(a.get("kind", "")).startswith("arm_stance_"))]
            is_ab = len(ab_acts) > 0
            n_slots = len(ps) + len(non_ab)
            m_mult = 1.0 + 0.25 * (t_num - 1)
            f_ab = 0.95 if is_ab else 1.00

            if is_bar:
                if atk_v != 0:
                    bar_bad_atk += 1
                if def_v > 0 and atk_v == 0:
                    def_only_cnt += 1
                    if is_ab: bar_ab_cnt += 1
                    else: bar_reg_cnt += 1
                b_ex = 32.0 * m_mult * f_slots_bar.get(n_slots, 1.00) * f_ab
                bars_eval.append({"el": el, "t": t_num, "is_ab": is_ab, "atk": atk_v, "def": def_v, "b_ex": b_ex})
                bar_et_defs[(el, t_num)][def_v] += 1
            else:
                if atk_v > 0 and def_v > 0:
                    atk_def_cnt += 1
                    if is_evo: evo_cnt += 1
                    elif is_ab: ab_mon_cnt += 1
                    else: reg_cnt += 1
                role = "Evolving" if is_evo else str(c.get("role_name") or "Attacker")
                a0, d0 = role_t1.get(role, (8, 13))
                b0 = a0 + d0
                b_ex = b0 * m_mult * f_slots_mon.get(n_slots, 1.00) * f_ab
                r_trg = (a0 / b0) + elem_tilt.get(el, 0.0)
                tot_v = atk_v + def_v
                r_act = (atk_v / tot_v) if tot_v > 0 else 0.0
                r_dev = abs(r_act - r_trg) * 100.0
                b_dev = abs(tot_v - round(b_ex))
                rec = {
                    "id": c.get("id", 0), "el": el, "tr": tr, "role": role, "t": t_num,
                    "is_evo": is_evo, "is_ab": is_ab, "atk": atk_v, "def": def_v, "tot": tot_v,
                    "b_ex": b_ex, "b_dev": b_dev, "r_trg": r_trg * 100.0, "r_act": r_act * 100.0, "r_dev": r_dev,
                }
                mons_eval.append(rec)
                et_pairs[(el, t_num)][(atk_v, def_v)] += 1
                trt_pairs[(tr, t_num)][(atk_v, def_v)] += 1
                g_pairs[(atk_v, def_v)] += 1
                if is_evo:
                    if not (1 <= t_num <= 4):
                        evo_bad_tier += 1
                    st_map = {int(s.get("stage", 0)): (int(s.get("atk", 0) or 0), int(s.get("def", 0) or 0)) for s in (c.get("evo_stages") or []) if isinstance(s, dict)}
                    s2 = st_map.get(2, (0, 0))
                    s3 = st_map.get(3, (0, 0))
                    evos_eval.append({"t": t_num, "s1": (atk_v, def_v), "s2": s2, "s3": s3})

        tot_stats_cnt = atk_def_cnt + def_only_cnt

        def _set_kpi(key: str, ok_flag: bool, val: int, sub_txt: str) -> None:
            w = self.se_kpi_cards[key]
            bg = OK_BG if ok_flag else FAIL_BG
            fg = OK_FG if ok_flag else FAIL_FG
            bdg_bg = BADGE_OK_BG if ok_flag else BADGE_FAIL_BG
            w["card"].config(bg=bg, highlightbackground=fg)
            w["top"].config(bg=bg)
            w["std"].config(bg=bg, fg=GOLD if ok_flag else FAIL_FG)
            w["bdg"].config(bg=bdg_bg, fg=fg, text="OK" if ok_flag else "FAIL")
            w["ttl"].config(bg=bg)
            w["cnt"].config(bg=bg, fg=fg, text=f"{val:,}")
            w["sub"].config(bg=bg, text=f"\u200f{sub_txt}")

        ok_tot = (tot_stats_cnt == 1030)
        ok_ad = (atk_def_cnt == 880)
        ok_do = (def_only_cnt == 150)
        _set_kpi("total_stats", ok_tot, tot_stats_cnt, f"{atk_def_cnt} وحش  +  {def_only_cnt} درع")
        _set_kpi("atk_and_def", ok_ad,  atk_def_cnt,   f"{reg_cnt} عادي  +  {ab_mon_cnt} A/B  +  {evo_cnt} متطور")
        _set_kpi("def_only",    ok_do,  def_only_cnt,  f"{bar_reg_cnt} درع عادي  +  {bar_ab_cnt} درع A/B")

        # --- Watchdog 1: Roles + Evolving ---
        self.se_role_tree.delete(*self.se_role_tree.get_children())
        role_order = ["Assassin", "Attacker", "Evolving", "Disruptor", "Support", "Defender"]
        w1_ok = True
        prev_act = 999.0
        for idx, rk in enumerate(role_order):
            sub = [m for m in mons_eval if m["role"] == rk]
            a0, d0 = role_t1[rk]
            trg_p = a0 / (a0 + d0) * 100.0
            act_p = (sum(m["r_act"] for m in sub) / len(sub)) if sub else 0.0
            mn_d = (sum(m["r_dev"] for m in sub) / len(sub)) if sub else 99.0
            mx_d = max((m["r_dev"] for m in sub), default=99.0)
            t_cells = []
            for t in range(7, 0, -1):
                tsub = [m for m in sub if m["t"] == t]
                if tsub:
                    t_cells.append(f"{sum(m['atk'] for m in tsub)/len(tsub):.1f}/{sum(m['def'] for m in tsub)/len(tsub):.1f}")
                else:
                    t_cells.append("—")
            r_ok = (len(sub) > 0 and act_p < prev_act and mn_d <= 2.5 and mx_d <= 8.5)
            prev_act = act_p
            if not r_ok:
                w1_ok = False
            tag = ("even" if idx % 2 == 0 else "odd") if r_ok else "fail"
            self.se_role_tree.insert("", tk.END, values=(
                "OK" if r_ok else "FAIL", f"{mx_d:.2f}%", f"{mn_d:.2f}%",
                *t_cells, f"{act_p:.1f}%", f"{trg_p:.1f}%", f"{a0}/{d0}", role_ar_map[rk],
            ), tags=(tag,))
        _set_se_box_status("roles", w1_ok)

        # --- Watchdog 2: 10 Elements Fairness + ±3.0% Tilt ---
        self.se_elem_tree.delete(*self.se_elem_tree.get_children())
        el_reg_tots: list[float] = []
        el_rows_tmp = []
        w2_ok = True
        tot_et_dups = 0
        for el in sorted(elem_tilt.keys(), key=lambda x: -elem_tilt[x]):
            sub_all = [m for m in mons_eval if m["el"] == el]
            sub_reg = [m for m in sub_all if not m["is_evo"] and not m["is_ab"]]
            dups = sum(max(0, cnt - 1) for t in range(1, 8) for cnt in et_pairs[(el, t)].values())
            tot_et_dups += dups
            avg_a = sum(m["atk"] for m in sub_reg) / len(sub_reg) if sub_reg else 0.0
            avg_d = sum(m["def"] for m in sub_reg) / len(sub_reg) if sub_reg else 0.0
            avg_t = avg_a + avg_d
            el_reg_tots.append(avg_t)
            mn_d = sum(m["r_dev"] for m in sub_all) / len(sub_all) if sub_all else 99.0
            mx_d = max((m["r_dev"] for m in sub_all), default=99.0)
            el_rows_tmp.append((el, dups, avg_a, avg_d, avg_t, mn_d, mx_d))
        el_spread = (max(el_reg_tots) - min(el_reg_tots)) if el_reg_tots else 99.0
        for idx, (el, dups, avg_a, avg_d, avg_t, mn_d, mx_d) in enumerate(el_rows_tmp):
            r_ok = (dups == 0 and mn_d <= 2.0 and mx_d <= 8.5 and el_spread <= 0.60)
            if not r_ok:
                w2_ok = False
            tag = ("even" if idx % 2 == 0 else "odd") if r_ok else "fail"
            self.se_elem_tree.insert("", tk.END, values=(
                "OK" if r_ok else "FAIL", dups, f"{mx_d:.2f}%", f"{mn_d:.2f}%",
                f"{avg_t:.2f}", f"{avg_d:.2f}", f"{avg_a:.2f}", f"{elem_tilt[el]*100:+.1f}%", ELEM_AR_MAP.get(el, el),
            ), tags=(tag,))
        self.se_elem_tree.insert("", tk.END, values=(
            "OK" if w2_ok else "FAIL", tot_et_dups, f"فرق={el_spread:.2f}", "≤ 2.0%",
            f"{sum(el_reg_tots)/len(el_reg_tots):.2f}" if el_reg_tots else "0", "متوازن", "متوازن", "صفر (0.0%)", "الإجمالي",
        ), tags=("total" if w2_ok else "total_fail",))
        _set_se_box_status("elems", w2_ok)

        # --- Watchdog 3: 10 Tribes Fairness (0% Neutrality) ---
        self.se_tribe_tree.delete(*self.se_tribe_tree.get_children())
        tr_reg_tots: list[float] = []
        tr_rows_tmp = []
        w3_ok = True
        tot_trt_dups = 0
        for tk_, t_ar in TRIBES_ORDER:
            sub_all = [m for m in mons_eval if m["tr"] == tk_]
            sub_reg = [m for m in sub_all if not m["is_evo"] and not m["is_ab"]]
            dups = sum(max(0, cnt - 1) for t in range(1, 8) for cnt in trt_pairs[(tk_, t)].values())
            tot_trt_dups += dups
            avg_a = sum(m["atk"] for m in sub_reg) / len(sub_reg) if sub_reg else 0.0
            avg_d = sum(m["def"] for m in sub_reg) / len(sub_reg) if sub_reg else 0.0
            avg_t = avg_a + avg_d
            tr_reg_tots.append(avg_t)
            mn_d = sum(m["r_dev"] for m in sub_all) / len(sub_all) if sub_all else 99.0
            mx_d = max((m["r_dev"] for m in sub_all), default=99.0)
            tr_rows_tmp.append((t_ar, dups, avg_a, avg_d, avg_t, mn_d, mx_d))
        tr_spread = (max(tr_reg_tots) - min(tr_reg_tots)) if tr_reg_tots else 99.0
        for idx, (t_ar, dups, avg_a, avg_d, avg_t, mn_d, mx_d) in enumerate(tr_rows_tmp):
            r_ok = (dups == 0 and mn_d <= 2.0 and mx_d <= 8.5 and tr_spread <= 0.60)
            if not r_ok:
                w3_ok = False
            tag = ("even" if idx % 2 == 0 else "odd") if r_ok else "fail"
            self.se_tribe_tree.insert("", tk.END, values=(
                "OK" if r_ok else "FAIL", dups, f"{mx_d:.2f}%", f"{mn_d:.2f}%",
                f"{avg_t:.2f}", f"{avg_d:.2f}", f"{avg_a:.2f}", t_ar,
            ), tags=(tag,))
        self.se_tribe_tree.insert("", tk.END, values=(
            "OK" if w3_ok else "FAIL", tot_trt_dups, f"فرق={tr_spread:.2f}", "≤ 2.0%",
            f"{sum(tr_reg_tots)/len(tr_reg_tots):.2f}" if tr_reg_tots else "0", "حياد 0%", "حياد 0%", "الإجمالي",
        ), tags=("total" if w3_ok else "total_fail",))
        _set_se_box_status("tribes", w3_ok)

        # --- Watchdog 4: 150 Barriers ---
        self.se_bar_tree.delete(*self.se_bar_tree.get_children())
        w4_ok = (len(bars_eval) == 150 and bar_bad_atk == 0)
        prev_bar_avg = -1.0
        tot_bar_dups = 0
        for idx, t in enumerate(range(1, 8)):
            sub = [b for b in bars_eval if b["t"] == t]
            rg = [b["def"] for b in sub if not b["is_ab"]]
            ab = [b["def"] for b in sub if b["is_ab"]]
            avg_d = sum(b["def"] for b in sub) / len(sub) if sub else 0.0
            base_d = int(round(32 * (1.0 + 0.25 * (t - 1))))
            dups = sum(max(0, cnt - 1) for el in ELEMENTS_ORDER for cnt in bar_et_defs[(el, t)].values())
            tot_bar_dups += dups
            atk0_ok = all(b["atk"] == 0 for b in sub)
            r_ok = (len(sub) > 0 and atk0_ok and dups == 0 and avg_d > prev_bar_avg)
            prev_bar_avg = avg_d
            if not r_ok:
                w4_ok = False
            rg_s = f"{min(rg)}–{max(rg)}" if rg else "—"
            ab_s = f"{min(ab)}–{max(ab)}" if (ab and min(ab) != max(ab)) else (str(ab[0]) if ab else "—")
            tag = ("even" if idx % 2 == 0 else "odd") if r_ok else "fail"
            self.se_bar_tree.insert("", tk.END, values=(
                "OK" if r_ok else "FAIL", dups, ab_s, rg_s, f"{avg_d:.1f}", str(base_d), "نعم" if atk0_ok else "لا", len(sub), f"T{t}",
            ), tags=(tag,))
        self.se_bar_tree.insert("", tk.END, values=(
            "OK" if w4_ok else "FAIL", tot_bar_dups, "30 A/B", "120 عادي", "تصاعد صارم", "32 → 80", "نعم" if bar_bad_atk == 0 else "لا", len(bars_eval), "الإجمالي",
        ), tags=("total" if w4_ok else "total_fail",))
        _set_se_box_status("bars", w4_ok)

        # --- Watchdog 5: 80 Evolving Monsters (S1 / S2 / S3) ---
        self.se_evo_tree.delete(*self.se_evo_tree.get_children())
        w5_ok = (len(evos_eval) == 80 and evo_bad_tier == 0)
        prev_s = [0.0, 0.0, 0.0]
        for idx, t in enumerate(range(1, 5)):
            sub = [e for e in evos_eval if e["t"] == t]
            s1_a = sum(e["s1"][0] for e in sub) / len(sub) if sub else 0.0
            s1_d = sum(e["s1"][1] for e in sub) / len(sub) if sub else 0.0
            s2_a = sum(e["s2"][0] for e in sub) / len(sub) if sub else 0.0
            s2_d = sum(e["s2"][1] for e in sub) / len(sub) if sub else 0.0
            s3_a = sum(e["s3"][0] for e in sub) / len(sub) if sub else 0.0
            s3_d = sum(e["s3"][1] for e in sub) / len(sub) if sub else 0.0
            t1, t2, t3 = s1_a + s1_d, s2_a + s2_d, s3_a + s3_d
            mono_ok = (t1 < t2 < t3) and (t1 > prev_s[0] and t2 > prev_s[1] and t3 > prev_s[2])
            prev_s = [t1, t2, t3]
            r_ok = (len(sub) > 0 and mono_ok)
            if not r_ok:
                w5_ok = False
            tag = ("even" if idx % 2 == 0 else "odd") if r_ok else "fail"
            self.se_evo_tree.insert("", tk.END, values=(
                "OK" if r_ok else "FAIL", "نعم" if mono_ok else "لا",
                f"{s3_a:.1f}/{s3_d:.1f} ({t3:.1f})",
                f"{s2_a:.1f}/{s2_d:.1f} ({t2:.1f})",
                f"{s1_a:.1f}/{s1_d:.1f} ({t1:.1f})",
                len(sub), f"T{t}",
            ), tags=(tag,))
        self.se_evo_tree.insert("", tk.END, values=(
            "OK" if w5_ok else "FAIL", "T1 < T2 < T3 < T4", "200% من الأساس", "150% من الأساس", "100% الأساس", len(evos_eval), "الإجمالي",
        ), tags=("total" if w5_ok else "total_fail",))
        _set_se_box_status("evos", w5_ok)

        # --- Watchdog 6: Hard Laws Summary ---
        self.se_laws_tree.delete(*self.se_laws_tree.get_children())
        over4_cnt = sum(max(0, c - 4) for c in g_pairs.values())
        max_rep = max(g_pairs.values(), default=0)
        bdev_over1 = sum(1 for m in mons_eval if m["b_dev"] > 1)
        bdev_zero = sum(1 for m in mons_eval if m["b_dev"] == 0)
        mean_rdev = sum(m["r_dev"] for m in mons_eval) / len(mons_eval) if mons_eval else 99.0
        max_rdev = max((m["r_dev"] for m in mons_eval), default=99.0)
        laws_rows = [
            ("1. صفر تكرار داخل (العنصر × التاير)",        f"{tot_et_dups} مخالفة",                                      "0",          tot_et_dups == 0),
            ("2. صفر تكرار داخل (العشيرة × التاير)",       f"{tot_trt_dups} مخالفة",                                     "0",          tot_trt_dups == 0),
            ("3. سقف التكرار العالمي (≤ 4 مرات)",          f"أعلى تكرار={max_rep}  •  أزواج فريدة={len(g_pairs)}",       "≤ 4 (0 فوق)", over4_cnt == 0 and max_rep <= 4),
            ("4. دقة الميزانية المستهدفة (≤ ±1 نقطة)",     f"0-انحراف={bdev_zero}  •  فوق ±1={bdev_over1}",              "0 فوق ±1",   bdev_over1 == 0),
            ("5. دقة هوية الدور (Role Ratio Deviation)",   f"المتوسط={mean_rdev:.2f}%  •  الأقصى={max_rdev:.2f}%",       "متوسط ≤ 2%", mean_rdev <= 2.0 and max_rdev <= 8.5),
            ("6. سلامة الدروع (ATK=0) والمتطورة (T1–T4)",  f"دروع مخالفة={bar_bad_atk}  •  متطورة مخالفة={evo_bad_tier}", "0",         bar_bad_atk == 0 and evo_bad_tier == 0),
        ]
        w6_ok = all(r[3] for r in laws_rows)
        for idx, (lw, act_s, std_s, ok_f) in enumerate(laws_rows):
            tag = ("even" if idx % 2 == 0 else "odd") if ok_f else "fail"
            self.se_laws_tree.insert("", tk.END, values=("OK" if ok_f else "FAIL", std_s, act_s, lw), tags=(tag,))
        _set_se_box_status("laws", w6_ok)

        all_se_ok = all([ok_tot, ok_ad, ok_do, w1_ok, w2_ok, w3_ok, w4_ok, w5_ok, w6_ok])
        self.other_ok_map["stats_eval"] = all_se_ok
        fail_cnt = sum(1 for x in (w1_ok, w2_ok, w3_ok, w4_ok, w5_ok, w6_ok) if not x)
        if all_se_ok:
            self.se_summary_lbl.config(
                bg="#0B3B2E", fg="#FDE68A", highlightbackground="#065F46",
                text=f"\u200f✅ OK (6/6 جداول معمارية سليمة)  |  Model B (±3.0%)  |  {len(g_pairs)} زوج فريد (≤4)  |  متوسط انحراف الهوية {mean_rdev:.2f}%  |  0 مخالفات ميزانية",
            )
        else:
            self.se_summary_lbl.config(
                bg="#7F1D1D", fg="#FECACA", highlightbackground="#EF4444",
                text=f"\u200f❌ FAIL ({fail_cnt}/6 جداول بها مخالفة — راجع الصفوف الحمراء بالأسفل)  |  تقييم الدفاع والهجوم",
            )
        self.stats_eval_inner.update_idletasks()
        self.stats_eval_canvas.configure(scrollregion=self.stats_eval_canvas.bbox("all"))

    def _refresh_win_paths_tables(self, cards: list[dict]) -> None:
        if not hasattr(self, "wp_ps_tree"):
            return

        def _set_wp_box_status(key: str, ok_flag: bool) -> None:
            if key not in self.wp_table_hdrs:
                return
            box, hdr, badge, title_lbl = self.wp_table_hdrs[key]
            if ok_flag:
                box.config(highlightbackground="#065F46", highlightthickness=1)
                hdr.config(bg="#1E293B")
                title_lbl.config(bg="#1E293B", fg=GOLD)
                badge.config(text="OK", bg=BADGE_OK_BG, fg=OK_FG)
            else:
                box.config(highlightbackground="#EF4444", highlightthickness=2)
                hdr.config(bg="#450A0A")
                title_lbl.config(bg="#450A0A", fg="#FECACA")
                badge.config(text="FAIL", bg=BADGE_FAIL_BG, fg="#FECACA")

        ps_cnt: dict[str, Counter] = {pk: Counter() for pk, _ in PLAYSTYLES_ORDER}
        el_cnt: dict[str, Counter] = {el: Counter() for el in ELEMENTS_ORDER}
        tr_cnt: dict[str, Counter] = {tk_: Counter() for tk_, _ in TRIBES_ORDER}
        cell_e: dict[tuple[str, str], int] = Counter()
        cell_t: dict[tuple[str, str], int] = Counter()
        el_rt: dict[tuple[str, str, int], int] = Counter()
        tr_rt: dict[tuple[str, str, int], int] = Counter()
        evo_e_t: dict[str, Counter] = {el: Counter() for el in ELEMENTS_ORDER}
        evo_t_t: dict[str, Counter] = {tk_: Counter() for tk_, _ in TRIBES_ORDER}
        vf_e_by_tr: dict[str, Counter] = {tk_: Counter() for tk_, _ in TRIBES_ORDER}
        vf_t_by_tr: dict[str, Counter] = {tk_: Counter() for tk_, _ in TRIBES_ORDER}
        vf_all_by_tr: dict[str, set[str]] = {tk_: set() for tk_, _ in TRIBES_ORDER}

        for c in cards:
            ct = str(c.get("type") or c.get("card_type") or "").lower()
            wp = str(c.get("win_path") or "")
            pk = str(c.get("playstyle_name") or c.get("playstyle") or "")
            el = str(c.get("element_name") or c.get("element") or "")
            tr = str(c.get("tribe_name") or c.get("tribe") or "")
            t_num = int(c.get("tier") or 0)
            role = str(c.get("role_name") or c.get("role") or "")
            is_bar = bool(c.get("is_barrier")) or role == "Barrier"
            is_evo = bool(c.get("is_evolving"))
            acts = c.get("actives") or []
            p_cnt = int(c.get("p_cnt", len(c.get("passives") or [])))
            a_cnt = int(c.get("a_cnt", len(acts)))
            cap_k = min(4, max(1, p_cnt + a_cnt))
            vf_en = str(c.get("visual_family") or "").strip()
            is_ab = any(isinstance(a, dict) and str(a.get("kind", "")).startswith("arm_stance_") for a in acts)

            if wp == "Playstyle" and pk in ps_cnt:
                if ct == "spell": ps_cnt[pk]["spell"] += 1
                elif ct == "covenant": ps_cnt[pk]["cov"] += 1
                elif ct == "leader": ps_cnt[pk]["ldr"] += 1
                elif ct == "monster" and is_ab:
                    ps_cnt[pk]["ab_bar" if is_bar else "ab_mon"] += 1
            elif wp == "Element" and el in el_cnt:
                el_cnt[el]["tot"] += 1
                if ct == "environment":
                    el_cnt[el]["env"] += 1
                elif ct == "monster":
                    if is_bar: el_cnt[el]["bar"] += 1
                    elif is_evo:
                        el_cnt[el]["evo"] += 1
                        if 1 <= t_num <= 4: evo_e_t[el][t_num] += 1
                    else:
                        el_cnt[el]["mon"] += 1
                        el_cnt[el]["pc"] += p_cnt
                        el_cnt[el]["ac"] += a_cnt
                        el_cnt[el][f"c{cap_k}"] += 1
                        cell_e[(el, tr)] += 1
                        if 1 <= t_num <= 7: el_rt[(el, role, t_num)] += 1
                        if tr in vf_all_by_tr and vf_en:
                            vf_all_by_tr[tr].add(vf_en)
                            vf_e_by_tr[tr][vf_en] += 1
                    if 1 <= t_num <= 7: el_cnt[el][f"t{t_num}"] += 1
                    if not is_bar and not is_evo:
                        if role == "Attacker": el_cnt[el]["r_att"] += 1
                        elif role == "Defender": el_cnt[el]["r_def"] += 1
                        elif role == "Assassin": el_cnt[el]["r_ass"] += 1
                        elif role == "Support": el_cnt[el]["r_sup"] += 1
                        elif role == "Disruptor": el_cnt[el]["r_dis"] += 1
            elif wp == "Tribe" and tr in tr_cnt:
                tr_cnt[tr]["tot"] += 1
                if ct == "monster":
                    if is_bar: tr_cnt[tr]["bar"] += 1
                    elif is_evo:
                        tr_cnt[tr]["evo"] += 1
                        if 1 <= t_num <= 4: evo_t_t[tr][t_num] += 1
                    else:
                        tr_cnt[tr]["mon"] += 1
                        tr_cnt[tr]["pc"] += p_cnt
                        tr_cnt[tr]["ac"] += a_cnt
                        tr_cnt[tr][f"c{cap_k}"] += 1
                        cell_t[(el, tr)] += 1
                        if 1 <= t_num <= 7: tr_rt[(tr, role, t_num)] += 1
                        if tr in vf_all_by_tr and vf_en:
                            vf_all_by_tr[tr].add(vf_en)
                            vf_t_by_tr[tr][vf_en] += 1
                    if 1 <= t_num <= 7: tr_cnt[tr][f"t{t_num}"] += 1
                    if not is_bar and not is_evo:
                        if role == "Attacker": tr_cnt[tr]["r_att"] += 1
                        elif role == "Defender": tr_cnt[tr]["r_def"] += 1
                        elif role == "Assassin": tr_cnt[tr]["r_ass"] += 1
                        elif role == "Support": tr_cnt[tr]["r_sup"] += 1
                        elif role == "Disruptor": tr_cnt[tr]["r_dis"] += 1

        # --- Watchdog 1: Playstyles (560) ---
        self.wp_ps_tree.delete(*self.wp_ps_tree.get_children())
        totals = Counter()
        ps_ok_all = True
        for idx, (pk, p_ar) in enumerate(PLAYSTYLES_ORDER):
            d = ps_cnt[pk]
            row_tot = sum(d.values())
            for k, v in d.items(): totals[k] += v
            totals["tot"] += row_tot
            row_ok = (d["spell"] == 30 and d["cov"] == 8 and d["ldr"] == 8 and d["ab_mon"] == 7 and d["ab_bar"] == 3 and row_tot == 56)
            if not row_ok: ps_ok_all = False
            tag = ("even" if idx % 2 == 0 else "odd") if row_ok else "fail"
            self.wp_ps_tree.insert("", tk.END, values=("OK" if row_ok else "FAIL", row_tot, d["ab_bar"], d["ab_mon"], d["ldr"], d["cov"], d["spell"], p_ar), tags=(tag,))
        ps_tot_ok = ps_ok_all and (totals["tot"] == 560)
        self.wp_ps_tree.insert("", tk.END, values=("OK" if ps_tot_ok else "FAIL", totals["tot"], totals["ab_bar"], totals["ab_mon"], totals["ldr"], totals["cov"], totals["spell"], "الإجمالي"), tags=("total" if ps_tot_ok else "total_fail",))
        _set_wp_box_status("ps", ps_tot_ok)

        # --- Watchdog 2: Elements (470) ---
        self.wp_el_tree.delete(*self.wp_el_tree.get_children())
        el_tot = Counter()
        el_ok_all = True
        std_el_t = (10, 10, 10, 7, 4, 3, 2)
        for idx, el in enumerate(ELEMENTS_ORDER):
            d = el_cnt[el]
            for k, v in d.items(): el_tot[k] += v
            row_ok = (
                d["tot"] == 47 and d["mon"] == 30 and d["evo"] == 4 and d["bar"] == 12 and d["env"] == 1
                and tuple(d[f"t{t}"] for t in range(1, 8)) == std_el_t
                and (d["r_att"], d["r_def"], d["r_ass"], d["r_sup"], d["r_dis"]) == (8, 7, 5, 5, 5)
                and 35 <= d["pc"] <= 40 and 22 <= d["ac"] <= 27
                and 8 <= d["c1"] <= 12 and 8 <= d["c2"] <= 12 and 6 <= d["c3"] <= 10 and 1 <= d["c4"] <= 3
            )
            if not row_ok: el_ok_all = False
            tag = ("even" if idx % 2 == 0 else "odd") if row_ok else "fail"
            self.wp_el_tree.insert("", tk.END, values=(
                "OK" if row_ok else "FAIL",
                d["c4"], d["c3"], d["c2"], d["c1"], d["ac"], d["pc"],
                d["r_dis"], d["r_sup"], d["r_ass"], d["r_def"], d["r_att"],
                d["t7"], d["t6"], d["t5"], d["t4"], d["t3"], d["t2"], d["t1"],
                d["env"], d["bar"], d["evo"], d["mon"], d["tot"], ELEM_AR_MAP.get(el, el),
            ), tags=(tag,))
        el_tot_ok = el_ok_all and (el_tot["tot"] == 470)
        self.wp_el_tree.insert("", tk.END, values=(
            "OK" if el_tot_ok else "FAIL",
            el_tot["c4"], el_tot["c3"], el_tot["c2"], el_tot["c1"], el_tot["ac"], el_tot["pc"],
            el_tot["r_dis"], el_tot["r_sup"], el_tot["r_ass"], el_tot["r_def"], el_tot["r_att"],
            el_tot["t7"], el_tot["t6"], el_tot["t5"], el_tot["t4"], el_tot["t3"], el_tot["t2"], el_tot["t1"],
            el_tot["env"], el_tot["bar"], el_tot["evo"], el_tot["mon"], el_tot["tot"], "الإجمالي",
        ), tags=("total" if el_tot_ok else "total_fail",))
        _set_wp_box_status("el", el_tot_ok)

        # --- Watchdog 3: Tribes (470) ---
        self.wp_tr_tree.delete(*self.wp_tr_tree.get_children())
        tr_tot = Counter()
        tr_ok_all = True
        std_tr_t = (8, 11, 10, 8, 5, 3, 2)
        for idx, (tk_, t_ar) in enumerate(TRIBES_ORDER):
            d = tr_cnt[tk_]
            for k, v in d.items(): tr_tot[k] += v
            row_ok = (
                d["tot"] == 47 and d["mon"] == 43 and d["evo"] == 4 and d["bar"] == 0
                and tuple(d[f"t{t}"] for t in range(1, 8)) == std_tr_t
                and (d["r_att"], d["r_def"], d["r_ass"], d["r_sup"], d["r_dis"]) == (12, 11, 6, 7, 7)
                and 51 <= d["pc"] <= 56 and 33 <= d["ac"] <= 38
                and 12 <= d["c1"] <= 16 and 13 <= d["c2"] <= 17 and 9 <= d["c3"] <= 13 and 2 <= d["c4"] <= 4
            )
            if not row_ok: tr_ok_all = False
            tag = ("even" if idx % 2 == 0 else "odd") if row_ok else "fail"
            self.wp_tr_tree.insert("", tk.END, values=(
                "OK" if row_ok else "FAIL",
                d["c4"], d["c3"], d["c2"], d["c1"], d["ac"], d["pc"],
                d["r_dis"], d["r_sup"], d["r_ass"], d["r_def"], d["r_att"],
                d["t7"], d["t6"], d["t5"], d["t4"], d["t3"], d["t2"], d["t1"],
                d["bar"], d["evo"], d["mon"], d["tot"], t_ar,
            ), tags=(tag,))
        tr_tot_ok = tr_ok_all and (tr_tot["tot"] == 470)
        self.wp_tr_tree.insert("", tk.END, values=(
            "OK" if tr_tot_ok else "FAIL",
            tr_tot["c4"], tr_tot["c3"], tr_tot["c2"], tr_tot["c1"], tr_tot["ac"], tr_tot["pc"],
            tr_tot["r_dis"], tr_tot["r_sup"], tr_tot["r_ass"], tr_tot["r_def"], tr_tot["r_att"],
            tr_tot["t7"], tr_tot["t6"], tr_tot["t5"], tr_tot["t4"], tr_tot["t3"], tr_tot["t2"], tr_tot["t1"],
            tr_tot["bar"], tr_tot["evo"], tr_tot["mon"], tr_tot["tot"], "الإجمالي",
        ), tags=("total" if tr_tot_ok else "total_fail",))
        _set_wp_box_status("tr", tr_tot_ok)

        # --- Watchdog 4: 10x10 Cross-Matrix (Regular 730) ---
        self.wp_10x10_tree.delete(*self.wp_10x10_tree.get_children())
        e_dist = Counter()
        t_dist = Counter()
        ok_10x10_all = True
        for idx, el in enumerate(ELEMENTS_ORDER):
            row_e = 0
            row_t = 0
            row_ok = True
            tr_cells = []
            for tk_, _ in reversed(TRIBES_ORDER):
                ev = cell_e[(el, tk_)]
                tv = cell_t[(el, tk_)]
                row_e += ev
                row_t += tv
                e_dist[ev] += 1
                t_dist[tv] += 1
                if not (2 <= ev <= 4 and tv >= 2):
                    row_ok = False
                tr_cells.append(f"{ev}/{tv}")
            if row_e != 30 or row_t != 43:
                row_ok = False
            if not row_ok: ok_10x10_all = False
            tag = ("even" if idx % 2 == 0 else "odd") if row_ok else "fail"
            self.wp_10x10_tree.insert("", tk.END, values=("OK" if row_ok else "FAIL", f"{row_e}/{row_t}", *tr_cells, ELEM_AR_MAP.get(el, el)), tags=(tag,))

        col_tots = []
        grand_e = 0
        grand_t = 0
        for tk_, _ in reversed(TRIBES_ORDER):
            ce_c = sum(cell_e[(el, tk_)] for el in ELEMENTS_ORDER)
            ct_c = sum(cell_t[(el, tk_)] for el in ELEMENTS_ORDER)
            grand_e += ce_c
            grand_t += ct_c
            if ce_c != 30 or ct_c != 43:
                ok_10x10_all = False
            col_tots.append(f"{ce_c}/{ct_c}")
        ok_10x10_all = ok_10x10_all and (grand_e == 300 and grand_t == 430)
        self.wp_10x10_tree.insert("", tk.END, values=("OK" if ok_10x10_all else "FAIL", f"{grand_e}/{grand_t}", *col_tots, "الإجمالي"), tags=("total" if ok_10x10_all else "total_fail",))
        e_dist_s = "  •  ".join(f"{cnt} خلية ({val})" for val, cnt in sorted(e_dist.items()))
        t_dist_s = "  •  ".join(f"{cnt} خلية ({val})" for val, cnt in sorted(t_dist.items()))
        self.wp_10x10_sub_lbl.config(
            text=f"\u200f{'✅' if ok_10x10_all else '❌'} مسار العنصر: {e_dist_s}   |   مسار العشيرة: {t_dist_s}",
            fg="#6EE7B7" if ok_10x10_all else "#FCA5A5",
        )
        _set_wp_box_status("10x10", ok_10x10_all)

        # --- Watchdog 5: Element Role x Tier (300 + Evo40) ---
        self.wp_el_rt_tree.delete(*self.wp_el_rt_tree.get_children())
        el_col_tot = Counter()
        std_el_r = {"Attacker": 80, "Defender": 70, "Assassin": 50, "Support": 50, "Disruptor": 50}
        el_rt_ok = True
        for idx, (rk, r_ar) in enumerate(ROLE_DEFS):
            cells_t = []
            r_sum = 0
            row_ok = True
            for t in range(7, 0, -1):
                vals = [el_rt[(el, rk, t)] for el in ELEMENTS_ORDER]
                s_v = sum(vals)
                r_sum += s_v
                el_col_tot[t] += s_v
                if s_v < 1: row_ok = False
                cells_t.append(f"{s_v} ({min(vals)}–{max(vals)})")
            if r_sum != std_el_r[rk]: row_ok = False
            if not row_ok: el_rt_ok = False
            tag = ("even" if idx % 2 == 0 else "odd") if row_ok else "fail"
            self.wp_el_rt_tree.insert("", tk.END, values=("OK" if row_ok else "FAIL", r_sum, *cells_t, r_ar), tags=(tag,))
        evo_e_pat = Counter(tuple(evo_e_t[el][t] for t in range(1, 5)) for el in ELEMENTS_ORDER)
        evo_e_ok = (evo_e_pat == Counter({(2, 1, 1, 0): 5, (1, 1, 1, 1): 5}))
        el_rt_ok = el_rt_ok and evo_e_ok and (sum(el_col_tot.values()) == 300)
        self.wp_el_rt_tree.insert(
            "", tk.END,
            values=("OK" if el_rt_ok else "FAIL", sum(el_col_tot.values()), *[el_col_tot[t] for t in range(7, 0, -1)], "الإجمالي"),
            tags=("total" if el_rt_ok else "total_fail",),
        )
        evo_e_s = "  +  ".join(f"{cnt} عناصر ({'/'.join(str(x) for x in pat)})" for pat, cnt in sorted(evo_e_pat.items(), reverse=True))
        self.wp_el_rt_sub_lbl.config(
            text=f"\u200f{'✅' if evo_e_ok else '❌'} الوحوش المتطورة (40 عنصر — T1/T2/T3/T4):   {evo_e_s}",
            fg="#93C5FD" if evo_e_ok else "#FCA5A5",
        )
        _set_wp_box_status("el_rt", el_rt_ok)

        # --- Watchdog 6: Tribe Role x Tier (430 + Evo40) ---
        self.wp_tr_rt_tree.delete(*self.wp_tr_rt_tree.get_children())
        tr_col_tot = Counter()
        std_tr_r = {"Attacker": 120, "Defender": 110, "Assassin": 60, "Support": 70, "Disruptor": 70}
        tr_rt_ok = True
        for idx, (rk, r_ar) in enumerate(ROLE_DEFS):
            cells_t = []
            r_sum = 0
            row_ok = True
            for t in range(7, 0, -1):
                vals = [tr_rt[(tk_, rk, t)] for tk_, _ in TRIBES_ORDER]
                s_v = sum(vals)
                r_sum += s_v
                tr_col_tot[t] += s_v
                if s_v < 1: row_ok = False
                cells_t.append(f"{s_v} ({min(vals)}–{max(vals)})")
            if r_sum != std_tr_r[rk]: row_ok = False
            if not row_ok: tr_rt_ok = False
            tag = ("even" if idx % 2 == 0 else "odd") if row_ok else "fail"
            self.wp_tr_rt_tree.insert("", tk.END, values=("OK" if row_ok else "FAIL", r_sum, *cells_t, r_ar), tags=(tag,))
        evo_t_pat = Counter(tuple(evo_t_t[tk_][t] for t in range(1, 5)) for tk_, _ in TRIBES_ORDER)
        evo_t_ok = (evo_t_pat == Counter({(2, 1, 1, 0): 5, (1, 1, 1, 1): 5}))
        tr_rt_ok = tr_rt_ok and evo_t_ok and (sum(tr_col_tot.values()) == 430)
        self.wp_tr_rt_tree.insert(
            "", tk.END,
            values=("OK" if tr_rt_ok else "FAIL", sum(tr_col_tot.values()), *[tr_col_tot[t] for t in range(7, 0, -1)], "الإجمالي"),
            tags=("total" if tr_rt_ok else "total_fail",),
        )
        evo_t_s = "  +  ".join(f"{cnt} عشائر ({'/'.join(str(x) for x in pat)})" for pat, cnt in sorted(evo_t_pat.items(), reverse=True))
        self.wp_tr_rt_sub_lbl.config(
            text=f"\u200f{'✅' if evo_t_ok else '❌'} الوحوش المتطورة (40 عشيرة — T1/T2/T3/T4):   {evo_t_s}",
            fg="#93C5FD" if evo_t_ok else "#FCA5A5",
        )
        _set_wp_box_status("tr_rt", tr_rt_ok)

        # --- Watchdog 7: 80 Sub-Factions Coverage (10 Tribes x 8 Sub-Factions) ---
        self.wp_vf_tree.delete(*self.wp_vf_tree.get_children())
        vf_ok_all = True
        all_e_vals: list[int] = []
        all_t_vals: list[int] = []
        tot_vfs = 0
        for idx, (tk_, t_ar) in enumerate(TRIBES_ORDER):
            vfs = sorted(vf_all_by_tr[tk_])
            tot_vfs += len(vfs)
            e_vs = [vf_e_by_tr[tk_][v] for v in vfs]
            t_vs = [vf_t_by_tr[tk_][v] for v in vfs]
            all_e_vals.extend(e_vs)
            all_t_vals.extend(t_vs)
            e_mn, e_mx = (min(e_vs), max(e_vs)) if e_vs else (0, 0)
            t_mn, t_mx = (min(t_vs), max(t_vs)) if t_vs else (0, 0)
            row_ok = (len(vfs) == 8 and e_mn >= 2 and e_mx <= 5 and t_mn >= 4 and t_mx <= 7)
            if not row_ok: vf_ok_all = False
            det_s = "  |  ".join(f"{vf_e_by_tr[tk_][v]}/{vf_t_by_tr[tk_][v]}" for v in vfs)
            tag = ("even" if idx % 2 == 0 else "odd") if row_ok else "fail"
            self.wp_vf_tree.insert("", tk.END, values=(
                "OK" if row_ok else "FAIL", f"{e_mn}–{e_mx}", f"{t_mn}–{t_mx}", det_s, f"{len(vfs)}/8", t_ar,
            ), tags=(tag,))
        vf_ok_all = vf_ok_all and (tot_vfs == 80)
        ge_mn, ge_mx = (min(all_e_vals), max(all_e_vals)) if all_e_vals else (0, 0)
        gt_mn, gt_mx = (min(all_t_vals), max(all_t_vals)) if all_t_vals else (0, 0)
        self.wp_vf_tree.insert("", tk.END, values=(
            "OK" if vf_ok_all else "FAIL", f"{ge_mn}–{ge_mx}", f"{gt_mn}–{gt_mx}",
            "كل الـ 80 فصيلة فرعية ضمن النطاق المعتمد" if vf_ok_all else "توجد فصيلة فرعية خارج النطاق المعتمد!",
            f"{tot_vfs}/80", "الإجمالي",
        ), tags=("total" if vf_ok_all else "total_fail",))
        self.wp_vf_sub_lbl.config(
            text=f"\u200f{'✅' if vf_ok_all else '❌'} إجمالي الفصائل المغطّاة: {tot_vfs}/80   |   مدى مسار العنصر: {ge_mn}–{ge_mx} (المعيار 2–5)   |   مدى مسار العشيرة: {gt_mn}–{gt_mx} (المعيار 4–7)",
            fg="#6EE7B7" if vf_ok_all else "#FCA5A5",
        )
        _set_wp_box_status("vf", vf_ok_all)

        # --- Master Win-Paths Tab OK / FAIL Rollup ---
        grand = totals["tot"] + el_tot["tot"] + tr_tot["tot"]
        watchdogs = [ps_tot_ok, el_tot_ok, tr_tot_ok, ok_10x10_all, el_rt_ok, tr_rt_ok, vf_ok_all]
        all_wp_ok = all(watchdogs) and (grand == 1500)
        self.other_ok_map["win_paths"] = all_wp_ok
        fail_cnt = sum(1 for w in watchdogs if not w)
        if all_wp_ok:
            self.wp_summary_lbl.config(
                bg="#0B3B2E", fg="#FDE68A", highlightbackground="#065F46",
                text=f"\u200f✅ OK (7/7 جداول مراقبة سليمة)  |  الأساليب = {totals['tot']} (37.33%)  |  العناصر = {el_tot['tot']} (31.33%)  |  العشائر = {tr_tot['tot']} (31.33%)  |  الإجمالي = {grand}",
            )
        else:
            self.wp_summary_lbl.config(
                bg="#7F1D1D", fg="#FECACA", highlightbackground="#EF4444",
                text=f"\u200f❌ FAIL ({fail_cnt}/7 جداول بها مخالفة — راجع الصفوف الحمراء بالأسفل)  |  الأساليب = {totals['tot']}  |  العناصر = {el_tot['tot']}  |  العشائر = {tr_tot['tot']}  |  الإجمالي = {grand}",
            )
        self.win_paths_inner.update_idletasks()
        self.win_paths_canvas.configure(scrollregion=self.win_paths_canvas.bbox("all"))

    # =========================================================================
    # DEDICATED 80 EVOLVING MONSTERS INSPECTOR TAB (S1 -> S2 -> S3)
    # =========================================================================
    _EVO_COND_AR = {
        "self_attacks_survive": "الهجوم والنجاة",
        "self_dmg_taken": "تلقّي الضرر والصمود",
        "self_kills": "قتل أعداء في القتال",
        "self_hits_commander": "ضرب قائد الخصم",
        "attack_wounded_enemy": "مهاجمة عدو مصاب",
        "ally_summons": "استدعاء حلفاء",
        "ally_abilities_used": "تفعيل مهارات حلفاء",
        "ally_spells_cast": "لعب تعويذات سحرية",
        "ally_deaths": "موت حلفاء",
        "enemy_deaths": "موت أعداء",
        "self_ability_used": "تفعيل مهارة هذا الوحش",
        "self_relocate_used": "الانتقال بين الخانات",
        "commander_hp_lost": "دفع/خسارة دم القائد",
        "tribe_ally_summons": "استدعاء حلفاء من نفس العشيرة",
        "tribe_turn_summon_burst": "استدعاء 2+ من العشيرة في دور واحد",
        "tribe_abilities_used": "تفعيل مهارات حلفاء من نفس العشيرة",
        "tribe_attacks": "هجوم حلفاء من نفس العشيرة",
        "tribe_attack_wounded": "هجوم العشيرة على أعداء مصابين",
        "tribe_kills": "قتل أعداء بواسطة حلفاء العشيرة",
        "tribe_ally_deaths": "موت حلفاء من نفس العشيرة",
        "tribe_wide_board_4_eot": "إنهاء الدور بـ 4+ حلفاء من العشيرة",
        "tribe_wide_board_3_eot": "إنهاء الدور بـ 3+ حلفاء من العشيرة",
        "tribe_pair_eot": "إنهاء الدور بـ 2+ حلفاء من العشيرة",
        "tribe_adj_eot": "إنهاء الدور بجوار حليف من العشيرة",
        "tribe_hybrid_2elems_eot": "إنهاء الدور بـ 2+ عناصر مختلفة بالملعب",
        "tribe_hybrid_3elems_eot": "إنهاء الدور بـ 3+ عناصر مختلفة بالملعب",
    }

    def _build_evolving_tab(self) -> None:
        fr = tk.Frame(self.body_container, bg=BG_DARK)
        self.main_tab_frames["evolving"] = fr
        self._evo_all_cards: list[dict] = []
        self._evo_filtered_cards: list[dict] = []
        self._evo_card_by_id: dict[int, dict] = {}
        self._evo_sort_state: dict[str, bool] = {}

        # 1. Top Watchdog Banner
        self.evo_summary_lbl = tk.Label(
            fr, text="", bg="#0B3B2E", fg="#FDE68A",
            font=("Segoe UI", 10, "bold"), anchor="e", padx=12, pady=7,
            highlightbackground="#065F46", highlightthickness=1,
        )
        self.evo_summary_lbl.pack(fill=tk.X, padx=12, pady=(4, 6))

        # 2. Interactive Filter Bar
        fbar = tk.Frame(fr, bg=BG_PANEL, highlightbackground=BORDER_SUBTLE, highlightthickness=1)
        fbar.pack(fill=tk.X, padx=12, pady=(0, 6))

        self.evo_f_wp = tk.StringVar(value="الكل")
        self.evo_f_tier = tk.StringVar(value="الكل")
        self.evo_f_elem = tk.StringVar(value="الكل")
        self.evo_f_tribe = tk.StringVar(value="الكل")
        self.evo_f_slots = tk.StringVar(value="الكل")
        self.evo_f_search = tk.StringVar(value="")

        def _add_combo(parent, lbl_txt, var, vals, w=11):
            box = tk.Frame(parent, bg=BG_PANEL)
            box.pack(side=tk.RIGHT, padx=5, pady=5)
            tk.Label(box, text=lbl_txt, bg=BG_PANEL, fg="#94A3B8", font=("Segoe UI", 8, "bold")).pack(side=tk.RIGHT, padx=(0, 4))
            cb = ttk.Combobox(box, textvariable=var, values=vals, width=w, state="readonly", justify="right")
            cb.pack(side=tk.RIGHT)
            cb.bind("<<ComboboxSelected>>", lambda _e: self._apply_evolving_filters())
            return cb

        _add_combo(fbar, "المسار:", self.evo_f_wp, ["الكل", "عنصر (Element)", "عشيرة (Tribe)"], w=14)
        _add_combo(fbar, "التاير:", self.evo_f_tier, ["الكل", "T1", "T2", "T3", "T4"], w=6)
        _add_combo(fbar, "العنصر:", self.evo_f_elem, ["الكل"] + [ELEM_AR_MAP[e] for e in ELEMENTS_ORDER], w=10)
        _add_combo(fbar, "العشيرة:", self.evo_f_tribe, ["الكل"] + [t_ar for _, t_ar in TRIBES_ORDER], w=12)
        _add_combo(fbar, "الخانات:", self.evo_f_slots, ["الكل", "P1 / A0", "P2 / A0", "P1 / A1", "P2 / A1", "P2 / A2", "P1 / A2"], w=8)

        sbox = tk.Frame(fbar, bg=BG_PANEL)
        sbox.pack(side=tk.RIGHT, padx=6, pady=5)
        tk.Label(sbox, text="بحث:", bg=BG_PANEL, fg="#94A3B8", font=("Segoe UI", 8, "bold")).pack(side=tk.RIGHT, padx=(0, 4))
        se = tk.Entry(sbox, textvariable=self.evo_f_search, bg="#0F172A", fg="#F8FAFC", insertbackground="white",
                      relief=tk.FLAT, font=("Segoe UI", 9), width=18, justify="right")
        se.pack(side=tk.RIGHT, ipady=2)
        self.evo_f_search.trace_add("write", lambda *_: self._apply_evolving_filters())

        def _reset_evo_filters():
            self.evo_f_wp.set("الكل")
            self.evo_f_tier.set("الكل")
            self.evo_f_elem.set("الكل")
            self.evo_f_tribe.set("الكل")
            self.evo_f_slots.set("الكل")
            self.evo_f_search.set("")
            self._apply_evolving_filters()

        tk.Button(
            fbar, text="إعادة ضبط", command=_reset_evo_filters,
            bg="#334155", fg="#F8FAFC", font=("Segoe UI", 8, "bold"), relief=tk.FLAT, padx=10, pady=4, cursor="hand2",
        ).pack(side=tk.LEFT, padx=8, pady=5)

        self.evo_count_lbl = tk.Label(fbar, text="", bg=BG_PANEL, fg=GOLD, font=("Segoe UI", 9, "bold"))
        self.evo_count_lbl.pack(side=tk.LEFT, padx=8)

        # 3. Vertical PanedWindow: Top = 80 Monsters Table | Bottom = Full 3-Stage Inspector
        pw = tk.PanedWindow(fr, orient=tk.VERTICAL, bg=BG_DARK, sashwidth=6, sashrelief=tk.FLAT)
        pw.pack(fill=tk.BOTH, expand=True, padx=12, pady=(0, 10))

        # --- Top Pane: Sortable Treeview ---
        top_fr = tk.Frame(pw, bg=BG_DARK)
        pw.add(top_fr, minsize=220, height=330)

        cols = [
            ("desc",   "ملخص القدرات (S1→S2→S3)", 310, tk.E),
            ("cond",   "شرط التطور (S2/S3)",      175, tk.E),
            ("s3",     "S3",                       68, tk.CENTER),
            ("s2",     "S2",                       68, tk.CENTER),
            ("s1",     "S1",                       68, tk.CENTER),
            ("slots",  "خانات",                    58, tk.CENTER),
            ("vf",     "الفصيلة الفرعية",         150, tk.E),
            ("tribe",  "العشيرة",                  90, tk.CENTER),
            ("elem",   "العنصر",                   75, tk.CENTER),
            ("tier",   "تاير",                     46, tk.CENTER),
            ("wp",     "المسار",                   64, tk.CENTER),
            ("name",   "الاسم",                   160, tk.E),
            ("id",     "#ID",                      52, tk.CENTER),
        ]
        self.evo_tree = ttk.Treeview(top_fr, columns=[c[0] for c in cols], show="headings", style="WinPath.Treeview")
        for cid, htxt, cw, anc in cols:
            self.evo_tree.heading(cid, text=f"\u200f{htxt}", command=lambda k=cid: self._sort_evolving_tree(k))
            self.evo_tree.column(cid, width=cw, minwidth=40, anchor=anc, stretch=(cid in ("desc", "name", "vf")))
        self.evo_tree.tag_configure("even", background="#111827", foreground="#E2E8F0")
        self.evo_tree.tag_configure("odd", background="#0F172A", foreground="#E2E8F0")
        self.evo_tree.tag_configure("fail", background="#450A0A", foreground="#FCA5A5")
        vsb = ttk.Scrollbar(top_fr, orient="vertical", command=self.evo_tree.yview)
        self.evo_tree.configure(yscrollcommand=vsb.set)
        self.evo_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)
        self.evo_tree.bind("<<TreeviewSelect>>", self._on_evo_tree_select)

        # --- Bottom Pane: Full 3-Stage Inspector (S1 | S2 | S3 side-by-side) ---
        bot_fr = tk.Frame(pw, bg=BG_PANEL, highlightbackground=BORDER_SUBTLE, highlightthickness=1)
        pw.add(bot_fr, minsize=230)

        self.evo_det_hdr = tk.Label(
            bot_fr, text="\u200fاختر أي وحش متطور من الجدول بالأعلى لعرض كافة تفاصيله ومراحل تطوره (S1 → S2 → S3)",
            bg="#1E293B", fg=GOLD, font=("Segoe UI", 10, "bold"), anchor="e", padx=12, pady=6,
        )
        self.evo_det_hdr.pack(fill=tk.X)

        self.evo_det_meta = tk.Label(
            bot_fr, text="", bg="#0F172A", fg="#93C5FD",
            font=("Segoe UI", 9, "bold"), anchor="e", justify="right", padx=12, pady=5, wraplength=1250,
        )
        self.evo_det_meta.pack(fill=tk.X)

        stages_row = tk.Frame(bot_fr, bg=BG_PANEL)
        stages_row.pack(fill=tk.BOTH, expand=True, padx=8, pady=6)

        self.evo_stage_boxes: dict[int, tuple[tk.Label, tk.Text]] = {}
        stage_styles = [
            (3, "★ المرحلة 3 — الذروة (200%)",   "#422006", "#FDE047", "#B45309"),
            (2, "⚡ المرحلة 2 — المتطور (150%)", "#1E1B4B", "#C4B5FD", "#6366F1"),
            (1, "● المرحلة 1 — الأساسي (100%)",  "#0F172A", "#7DD3FC", "#334155"),
        ]
        for st_num, st_title, h_bg, h_fg, bd_col in stage_styles:
            card = tk.Frame(stages_row, bg="#0B1120", highlightbackground=bd_col, highlightthickness=2)
            card.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=4)
            hlbl = tk.Label(card, text=f"\u200f{st_title}", bg=h_bg, fg=h_fg, font=("Segoe UI", 9, "bold"), anchor="e", padx=8, pady=5)
            hlbl.pack(fill=tk.X)
            txt = tk.Text(
                card, bg="#0B1120", fg="#E2E8F0", font=("Consolas", 9),
                relief=tk.FLAT, wrap=tk.WORD, padx=8, pady=6, state=tk.DISABLED,
            )
            txt.tag_configure("stat", foreground="#FDE047", font=("Segoe UI", 10, "bold"))
            txt.tag_configure("sec_p", foreground="#34D399", font=("Segoe UI", 9, "bold"))
            txt.tag_configure("sec_a", foreground="#38BDF8", font=("Segoe UI", 9, "bold"))
            txt.tag_configure("code", foreground="#F8FAFC", font=("Consolas", 9))
            txt.tag_configure("dim", foreground="#94A3B8", font=("Segoe UI", 8))
            txt.pack(fill=tk.BOTH, expand=True)
            self.evo_stage_boxes[st_num] = (hlbl, txt)

    def _format_evo_op(self, op: dict, is_active: bool) -> str:
        k = str(op.get("kind", "") or "")
        cost_s = f"[{op.get('cost', 1)} Mana] " if is_active else ""
        params = [f"{pk}={pv}" for pk, pv in op.items() if pk not in ("kind", "cost")]
        p_str = f"  ({', '.join(params)})" if params else ""
        return f"{cost_s}{k}{p_str}"

    def _refresh_evolving_tab(self, cards: list[dict]) -> None:
        evos = [c for c in cards if c.get("type") == "monster" and c.get("is_evolving")]
        evos.sort(key=lambda c: (c.get("win_path", ""), c.get("tier", 0), c.get("element_name", ""), c.get("id", 0)))
        self._evo_all_cards = evos
        self._evo_card_by_id = {int(c["id"]): c for c in evos}

        el_cnt = sum(1 for c in evos if c.get("win_path") == "Element")
        tr_cnt = sum(1 for c in evos if c.get("win_path") == "Tribe")
        t_cnts = Counter(c.get("tier", 0) for c in evos)
        slot_mismatches = 0
        for c in evos:
            p1, a1 = len(c.get("passives", [])), len(c.get("actives", []))
            for st in c.get("evo_stages", []):
                if len(st.get("passives", [])) != p1 or len(st.get("actives", [])) != a1:
                    slot_mismatches += 1
                    break

        ok_all = (
            len(evos) == 80 and el_cnt == 40 and tr_cnt == 40
            and slot_mismatches == 0
            and t_cnts[1] == 30 and t_cnts[2] == 20 and t_cnts[3] == 20 and t_cnts[4] == 10
        )
        self.other_ok_map["evolving"] = ok_all
        if ok_all:
            self.evo_summary_lbl.config(
                bg="#0B3B2E", fg="#FDE68A", highlightbackground="#065F46",
                text=f"\u200f✅ OK  |  إجمالي المتطورة: {len(evos)}/80  |  عنصر: {el_cnt}/40  •  عشيرة: {tr_cnt}/40  |  التايرات: T1={t_cnts[1]}  T2={t_cnts[2]}  T3={t_cnts[3]}  T4={t_cnts[4]}  |  ثبات الخانات (S1=S2=S3): OK (0 مخالفات)",
            )
        else:
            self.evo_summary_lbl.config(
                bg="#7F1D1D", fg="#FECACA", highlightbackground="#EF4444",
                text=f"\u200f❌ FAIL  |  إجمالي: {len(evos)}/80  |  عنصر: {el_cnt}/40  •  عشيرة: {tr_cnt}/40  |  مخالفات ثبات الخانات: {slot_mismatches}",
            )
        self._apply_evolving_filters()

    def _apply_evolving_filters(self) -> None:
        wp_f = self.evo_f_wp.get()
        t_f = self.evo_f_tier.get()
        el_f = self.evo_f_elem.get()
        tr_f = self.evo_f_tribe.get()
        sl_f = self.evo_f_slots.get()
        q = self.evo_f_search.get().strip().lower()

        tribe_ar_map = {k: ar for k, ar in TRIBES_ORDER}
        filtered: list[dict] = []
        for c in self._evo_all_cards:
            wp = c.get("win_path", "")
            if wp_f.startswith("عنصر") and wp != "Element":
                continue
            if wp_f.startswith("عشيرة") and wp != "Tribe":
                continue
            if t_f != "الكل" and f"T{c.get('tier', 0)}" != t_f:
                continue
            el_ar = ELEM_AR_MAP.get(c.get("element_name", ""), c.get("element_name", ""))
            if el_f != "الكل" and el_ar != el_f:
                continue
            tr_ar = tribe_ar_map.get(c.get("tribe_name", ""), c.get("tribe_name", ""))
            if tr_f != "الكل" and tr_ar != tr_f:
                continue
            sl_str = f"P{c.get('p_cnt', 0)} / A{c.get('a_cnt', 0)}"
            if sl_f != "الكل" and sl_str != sl_f:
                continue
            if q:
                blob = " ".join([
                    str(c.get("id", "")),
                    c.get("name", ""),
                    c.get("element_name", ""), el_ar,
                    c.get("tribe_name", ""), tr_ar,
                    c.get("visual_family", ""), c.get("visual_family_ar", ""),
                    c.get("evo_cond", ""), c.get("evo_desc", ""), c.get("desc", ""),
                    " ".join(str(p.get("kind", "")) for p in c.get("passives", [])),
                    " ".join(str(a.get("kind", "")) for a in c.get("actives", [])),
                ]).lower()
                if q not in blob:
                    continue
            filtered.append(c)

        self._evo_filtered_cards = filtered
        self.evo_count_lbl.config(text=f"\u200fالمعروض: {len(filtered)} / {len(self._evo_all_cards)}")
        self._render_evolving_tree(filtered)

    def _render_evolving_tree(self, rows: list[dict]) -> None:
        self.evo_tree.delete(*self.evo_tree.get_children())
        tribe_ar_map = {k: ar for k, ar in TRIBES_ORDER}
        first_iid = None
        for idx, c in enumerate(rows):
            cid = int(c["id"])
            st_map = {int(s.get("stage", 0)): s for s in c.get("evo_stages", [])}
            s2 = st_map.get(2, {})
            s3 = st_map.get(3, {})
            s1_s = f"{c['atk']}/{c['def']}"
            s2_s = f"{s2.get('atk', '?')}/{s2.get('def', '?')}"
            s3_s = f"{s3.get('atk', '?')}/{s3.get('def', '?')}"
            p1, a1 = c.get("p_cnt", 0), c.get("a_cnt", 0)
            ok_sl = (len(s2.get("passives", [])) == p1 and len(s2.get("actives", [])) == a1
                     and len(s3.get("passives", [])) == p1 and len(s3.get("actives", [])) == a1)
            cond_ar = self._EVO_COND_AR.get(c.get("evo_cond", ""), c.get("evo_cond", ""))
            cond_s = f"{cond_ar} ({c.get('evo_target_s2', 0)}/{c.get('evo_target_s3', 0)})"
            wp_ar = "عنصر" if c.get("win_path") == "Element" else "عشيرة"
            el_ar = ELEM_AR_MAP.get(c.get("element_name", ""), c.get("element_name", ""))
            tr_ar = tribe_ar_map.get(c.get("tribe_name", ""), c.get("tribe_name", ""))
            desc_short = c.get("desc", "").replace("\n", " ")
            if len(desc_short) > 72:
                desc_short = desc_short[:70] + "…"
            tag = ("even" if idx % 2 == 0 else "odd") if ok_sl else "fail"
            iid = str(cid)
            self.evo_tree.insert("", tk.END, iid=iid, values=(
                desc_short, cond_s, s3_s, s2_s, s1_s, f"P{p1}/A{a1}",
                c.get("visual_family_ar") or c.get("visual_family", ""),
                tr_ar, el_ar, f"T{c.get('tier', 0)}", wp_ar, c.get("name", ""), f"#{cid}",
            ), tags=(tag,))
            if first_iid is None:
                first_iid = iid
        if first_iid is not None:
            self.evo_tree.selection_set(first_iid)
            self._show_evolving_detail(int(first_iid))

    def _sort_evolving_tree(self, col_key: str) -> None:
        rev = not self._evo_sort_state.get(col_key, False)
        self._evo_sort_state[col_key] = rev
        key_fn_map = {
            "id": lambda c: int(c["id"]),
            "name": lambda c: c.get("name", ""),
            "wp": lambda c: c.get("win_path", ""),
            "tier": lambda c: int(c.get("tier", 0)),
            "elem": lambda c: c.get("element_name", ""),
            "tribe": lambda c: c.get("tribe_name", ""),
            "vf": lambda c: c.get("visual_family_ar", ""),
            "slots": lambda c: (c.get("p_cnt", 0) + c.get("a_cnt", 0), c.get("a_cnt", 0)),
            "s1": lambda c: (c.get("atk", 0) + c.get("def", 0)),
            "s2": lambda c: (c.get("atk", 0) + c.get("def", 0)),
            "s3": lambda c: (c.get("atk", 0) + c.get("def", 0)),
            "cond": lambda c: c.get("evo_cond", ""),
            "desc": lambda c: c.get("desc", ""),
        }
        fn = key_fn_map.get(col_key, lambda c: int(c["id"]))
        self._evo_filtered_cards.sort(key=fn, reverse=rev)
        self._render_evolving_tree(self._evo_filtered_cards)

    def _on_evo_tree_select(self, _evt=None) -> None:
        sel = self.evo_tree.selection()
        if not sel:
            return
        try:
            self._show_evolving_detail(int(sel[0]))
        except Exception:
            pass

    def _show_evolving_detail(self, card_id: int) -> None:
        c = self._evo_card_by_id.get(card_id)
        if not c:
            return
        tribe_ar_map = {k: ar for k, ar in TRIBES_ORDER}
        el_ar = ELEM_AR_MAP.get(c.get("element_name", ""), c.get("element_name", ""))
        tr_ar = tribe_ar_map.get(c.get("tribe_name", ""), c.get("tribe_name", ""))
        wp_ar = "مسار العنصر (Element)" if c.get("win_path") == "Element" else "مسار العشيرة (Tribe)"
        vf_s = c.get("visual_family_ar") or c.get("visual_family", "")
        cond_ar = self._EVO_COND_AR.get(c.get("evo_cond", ""), c.get("evo_cond", ""))

        self.evo_det_hdr.config(
            text=f"\u200f#{c['id']} — {c.get('name', '')}   |   {wp_ar}   |   T{c['tier']} ({c['mana']} Mana)   |   {el_ar} • {tr_ar} • {vf_s}",
        )
        self.evo_det_meta.config(
            text=f"\u200fشرط التطور: {cond_ar}  [{c.get('evo_cond', '')}]  (هدف S2: {c.get('evo_target_s2', 0)}  ←  هدف S3: +{c.get('evo_target_s3', 0)})\n"
                 f"الوصف الكامل: {c.get('desc', '')}",
        )

        st_map = {int(s.get("stage", 0)): s for s in c.get("evo_stages", [])}
        stages_data = {
            1: {"name": c.get("name", ""), "atk": c["atk"], "def": c["def"], "passives": c.get("passives", []), "actives": c.get("actives", [])},
            2: st_map.get(2, {}),
            3: st_map.get(3, {}),
        }
        titles = {1: "● المرحلة 1 — الأساسي (100%)", 2: "⚡ المرحلة 2 — المتطور (150%)", 3: "★ المرحلة 3 — الذروة (200%)"}
        for st_num in (1, 2, 3):
            sd = stages_data[st_num]
            hlbl, txt = self.evo_stage_boxes[st_num]
            hlbl.config(text=f"\u200f{titles[st_num]}  —  {sd.get('name', '')}")
            txt.config(state=tk.NORMAL)
            txt.delete("1.0", tk.END)
            atk_v, def_v = sd.get("atk", 0), sd.get("def", 0)
            txt.insert(tk.END, f"ATK: {atk_v}   |   DEF: {def_v}   (Total: {atk_v + def_v})\n", "stat")
            ps = sd.get("passives", [])
            acs = sd.get("actives", [])
            txt.insert(tk.END, f"\n◆ الباسفز ({len(ps)}):\n", "sec_p")
            if ps:
                for i, p in enumerate(ps, 1):
                    txt.insert(tk.END, f"  {i}. {self._format_evo_op(p, False)}\n", "code")
            else:
                txt.insert(tk.END, "  (لا يوجد)\n", "dim")
            txt.insert(tk.END, f"\n◆ المهارات النشطة ({len(acs)}):\n", "sec_a")
            if acs:
                for i, a in enumerate(acs, 1):
                    txt.insert(tk.END, f"  {i}. {self._format_evo_op(a, True)}\n", "code")
            else:
                txt.insert(tk.END, "  (لا يوجد)\n", "dim")
            txt.config(state=tk.DISABLED)

    # =========================================================================
    # DEDICATED 5-SECTION EFFECTS CHARTER TAB (Docs/effects_charter.json)
    # =========================================================================
    def _build_effects_charter_tab(self) -> None:
        fr = tk.Frame(self.body_container, bg=BG_DARK)
        self.main_tab_frames["effects_charter"] = fr
        self._eff_sections: list[dict] = []
        self._eff_sec_by_key: dict[str, dict] = {}
        self._eff_active_key: str = "instant"
        self._eff_sub_btns: dict[str, tk.Button] = {}
        self._eff_current_rows: list[list[str]] = []

        # 1. Top 5-Section Sub-Tab Bar
        sub_bar = tk.Frame(fr, bg=BG_DARK)
        sub_bar.pack(fill=tk.X, padx=12, pady=(4, 5))
        for skey, slbl in [
            ("instant",   "⚡ 1. الأفعال اللحظية"),
            ("negative",  "🔥 2. الحالات السلبية"),
            ("positive",  "🛡️ 3. الحالات الإيجابية"),
            ("board",     "🌍 4. تأثيرات الملعب"),
            ("commander", "👑 5. حالات القائد"),
            ("triggers",  "🎯 6. محفّزات الباسفز"),
            ("rules",     "⚖️ 7. قوانين التأثيرات"),
        ]:
            b = tk.Button(
                sub_bar, text=slbl,
                command=lambda k=skey: self._select_effects_section(k),
                bg=BG_PANEL, fg="#E2E8F0", activebackground="#1E293B", activeforeground="#FFFFFF",
                font=("Segoe UI", 9, "bold"), relief=tk.FLAT, bd=0, padx=10, pady=7, cursor="hand2",
            )
            b.pack(side=tk.RIGHT, fill=tk.X, expand=True, padx=2)
            self._eff_sub_btns[skey] = b

        # 2. Section Title & Subtitle Banner
        self.eff_banner_lbl = tk.Label(
            fr, text="", bg="#0F172A", fg=GOLD, font=("Segoe UI", 10, "bold"),
            anchor="e", padx=12, pady=6, highlightbackground=BORDER_SUBTLE, highlightthickness=1,
        )
        self.eff_banner_lbl.pack(fill=tk.X, padx=12, pady=(0, 5))

        # 3. Filter Bar (Decision Filter + Search + Count)
        fbar = tk.Frame(fr, bg=BG_PANEL, highlightbackground=BORDER_SUBTLE, highlightthickness=1)
        fbar.pack(fill=tk.X, padx=12, pady=(0, 6))

        self.eff_f_dec = tk.StringVar(value="الكل")
        self.eff_f_search = tk.StringVar(value="")

        dbox = tk.Frame(fbar, bg=BG_PANEL)
        dbox.pack(side=tk.RIGHT, padx=6, pady=5)
        tk.Label(dbox, text="القرار:", bg=BG_PANEL, fg="#94A3B8", font=("Segoe UI", 8, "bold")).pack(side=tk.RIGHT, padx=(0, 4))
        dcb = ttk.Combobox(
            dbox, textvariable=self.eff_f_dec,
            values=["الكل", "✅ مُنجز / معتمد", "⏳ ناقص / جاهز", "🆕 مقترح جديد", "❌ مقترح حذفه"],
            width=18, state="readonly", justify="right",
        )
        dcb.pack(side=tk.RIGHT)
        dcb.bind("<<ComboboxSelected>>", lambda _e: self._render_effects_section())

        sbox = tk.Frame(fbar, bg=BG_PANEL)
        sbox.pack(side=tk.RIGHT, padx=6, pady=5)
        tk.Label(sbox, text="بحث:", bg=BG_PANEL, fg="#94A3B8", font=("Segoe UI", 8, "bold")).pack(side=tk.RIGHT, padx=(0, 4))
        se = tk.Entry(
            sbox, textvariable=self.eff_f_search, bg="#0F172A", fg="#F8FAFC",
            insertbackground="white", relief=tk.FLAT, font=("Segoe UI", 9), width=24, justify="right",
        )
        se.pack(side=tk.RIGHT, ipady=2)
        self.eff_f_search.trace_add("write", lambda *_: self._render_effects_section())

        def _reset_eff():
            self.eff_f_dec.set("الكل")
            self.eff_f_search.set("")
            self._render_effects_section()

        tk.Button(
            fbar, text="إعادة ضبط", command=_reset_eff,
            bg="#334155", fg="#F8FAFC", font=("Segoe UI", 8, "bold"), relief=tk.FLAT, padx=10, pady=4, cursor="hand2",
        ).pack(side=tk.LEFT, padx=8, pady=5)

        self.eff_count_lbl = tk.Label(fbar, text="", bg=BG_PANEL, fg=GOLD, font=("Segoe UI", 9, "bold"))
        self.eff_count_lbl.pack(side=tk.LEFT, padx=8)

        # 4. Table Container (rebuilt cleanly per section since Tab 5 has 9 cols and Tabs 1-4 have 8 cols)
        self.eff_table_host = tk.Frame(fr, bg=BG_DARK)
        self.eff_table_host.pack(fill=tk.BOTH, expand=True, padx=12, pady=(0, 6))
        self.eff_tree: ttk.Treeview | None = None

        # 5. Bottom Full-Text Detail Strip for Selected Row
        det_box = tk.Frame(fr, bg="#0F172A", highlightbackground=BORDER_SUBTLE, highlightthickness=1)
        det_box.pack(fill=tk.X, padx=12, pady=(0, 10))
        self.eff_det_lbl = tk.Label(
            det_box, text="\u200fاضغط على أي صف في الجدول لعرض كامل التفاصيل هنا بوضوح",
            bg="#0F172A", fg="#E2E8F0", font=("Segoe UI", 9), anchor="e", justify="right",
            padx=12, pady=8, wraplength=1280,
        )
        self.eff_det_lbl.pack(fill=tk.X)

    def _count_cards_for_match_keys(self, raw_cards: list[dict], match_keys: list[str]) -> str:
        if not match_keys:
            return "0"
        if "__ZERO__" in match_keys:
            return "0"
        if "__ALL_NEW_MON__" in match_keys:
            cnt = sum(1 for c in raw_cards if (c.get("card_type") or "").lower() == "monster" and not c.get("is_barrier"))
            return f"{cnt} (تلقائي)"
        matched = 0
        for c in raw_cards:
            hit = False
            ct = (c.get("card_type") or "").lower()
            blob = (str(c.get("v2_ops_json") or "") + " " + str(c.get("evo_stages_json") or "") + " " + str(c.get("evo_cond") or "")).lower()
            for mk in match_keys:
                if mk == "__EVO_80__":
                    if c.get("is_evolving"):
                        hit = True; break
                elif mk == "__AB_100__":
                    if "arm_stance_a" in blob:
                        hit = True; break
                elif mk == "__ENV_10__":
                    if ct == "environment":
                        hit = True; break
                elif mk == "__ALL_ATTACK__":
                    if c.get("is_all_attack"):
                        hit = True; break
                else:
                    if mk.lower() in blob:
                        hit = True; break
            if hit:
                matched += 1
        return str(matched)

    def _refresh_effects_charter_tab(self) -> None:
        json_path = os.path.join(DOCS_DIR, "effects_charter.json")
        if not os.path.isfile(json_path):
            self._eff_sections = []
            self._eff_sec_by_key = {}
            self.eff_banner_lbl.config(text="\u200fملف التوثيق غير موجود")
            return
        try:
            with open(json_path, "r", encoding="utf-8") as f:
                obj = json.load(f)
            with open(UNITY_CARDS_JSON, "r", encoding="utf-8") as cf:
                raw_obj = json.load(cf)
            raw_cards = raw_obj["cards"] if isinstance(raw_obj, dict) and "cards" in raw_obj else raw_obj
            self._eff_sections = obj.get("sections", [])
            for s in self._eff_sections:
                items = s.get("items", [])
                is_rules_sec = (s.get("key") == "rules")
                for it in items:
                    it["live_count"] = "—" if is_rules_sec else self._count_cards_for_match_keys(raw_cards, it.get("match_keys", []))
            self._eff_sec_by_key = {s["key"]: s for s in self._eff_sections}
        except Exception as ex:
            self.eff_banner_lbl.config(text=f"خطأ في قراءة ملف التأثيرات: {ex}")
            return
        for s in self._eff_sections:
            btn = self._eff_sub_btns.get(s["key"])
            if btn is not None:
                real_cnt = sum(1 for x in s.get("items", []) if not x.get("is_group"))
                btn.config(text=f"{s['label']} ({real_cnt})")
        self._select_effects_section(self._eff_active_key)

    def _select_effects_section(self, key: str) -> None:
        if key not in self._eff_sec_by_key and self._eff_sections:
            key = self._eff_sections[0]["key"]
        self._eff_active_key = key
        for k, btn in self._eff_sub_btns.items():
            is_sel = (k == key)
            btn.config(
                bg="#1E293B" if is_sel else BG_PANEL,
                fg=GOLD if is_sel else "#CBD5E1",
                highlightthickness=2 if is_sel else 1,
                highlightbackground=GOLD if is_sel else BORDER_SUBTLE,
            )
        self._render_effects_section()

    def _render_effects_section(self) -> None:
        sec = self._eff_sec_by_key.get(self._eff_active_key)
        if not sec:
            return
        self.eff_banner_lbl.config(text=f"\u200f{sec.get('title', '')}   —   {sec.get('subtitle', '')}")

        headers = sec.get("headers", ["#", "المسمّى", "التأثير والشرح المختصر", "القيمة", "أين يعمل؟", "حالة الجرافيك", "عدد البطاقات"])
        all_items = sec.get("items", [])
        dec_f = self.eff_f_dec.get()
        q = self.eff_f_search.get().strip().lower()

        filtered: list[dict] = []
        for it in all_items:
            if it.get("is_group"):
                if dec_f == "الكل" and not q:
                    filtered.append(it)
                continue
            dec = str(it.get("decision", "ok"))
            vfx = str(it.get("vfx", ""))
            if dec_f == "✅ مُنجز / معتمد" and (dec != "ok" or "❌" in vfx or "🆕" in vfx):
                continue
            elif dec_f == "⏳ ناقص / جاهز" and ("⏳" not in vfx and dec != "warn"):
                continue
            elif dec_f == "🆕 مقترح جديد" and dec != "new":
                continue
            elif dec_f == "❌ مقترح حذفه" and dec != "del":
                continue
            if q:
                visible_blob = " ".join([
                    str(it.get("num", "")), str(it.get("term", "")), str(it.get("desc", "")), str(it.get("value", "")),
                    str(it.get("where", "")), str(it.get("vfx", "")), str(it.get("live_count", "")),
                ]).lower()
                if q not in visible_blob:
                    continue
            filtered.append(it)

        self._eff_current_rows = filtered
        real_f = sum(1 for x in filtered if not x.get("is_group"))
        real_a = sum(1 for x in all_items if not x.get("is_group"))
        self.eff_count_lbl.config(text=f"\u200fالمعروض: {real_f} / {real_a}")

        for w in self.eff_table_host.winfo_children():
            w.destroy()

        # RTL display order: far-right is '#' (0), then 'المسمّى' (1), 'التأثير والشرح المختصر' (2), ..., far-left is 'عدد البطاقات' (6)
        ncols = len(headers)
        rev_indices = list(range(ncols - 1, -1, -1))
        col_ids = [f"c{i}" for i in rev_indices]
        tree = ttk.Treeview(self.eff_table_host, columns=col_ids, show="headings", style="WinPath.Treeview")
        col_widths = [40, 145, 410, 185, 180, 165, 95]
        for cid, orig_i in zip(col_ids, rev_indices):
            h_txt = headers[orig_i]
            cw = col_widths[orig_i] if orig_i < len(col_widths) else 140
            anc = tk.CENTER if orig_i in (0, 1, 6) else tk.E
            st = (orig_i in (2, 3, 4))
            tree.heading(cid, text=f"\u200f{h_txt}")
            tree.column(cid, width=cw, minwidth=40, anchor=anc, stretch=st)

        tree.tag_configure("group_row", background="#1E3A8A", foreground="#FDE047", font=("Segoe UI", 10, "bold"))
        tree.tag_configure("ok_even",   background="#0F172A", foreground="#E2E8F0")
        tree.tag_configure("ok_odd",    background="#131D33", foreground="#E2E8F0")
        tree.tag_configure("new_row",   background="#172554", foreground="#BFDBFE")
        tree.tag_configure("del_row",   background="#450A0A", foreground="#FECACA")

        for idx, it in enumerate(filtered):
            dec = str(it.get("decision", "ok"))
            if it.get("is_group") or dec == "group":
                tag = "group_row"
            elif dec == "del":
                tag = "del_row"
            elif dec == "new":
                tag = "new_row"
            else:
                tag = "ok_even" if idx % 2 == 0 else "ok_odd"
            row_vals = [
                it.get("num", ""),
                it.get("term", ""),
                it.get("desc", ""),
                it.get("value", ""),
                it.get("where", ""),
                it.get("vfx", ""),
                it.get("live_count", "0"),
            ]
            vals = [row_vals[i] for i in rev_indices]
            tree.insert("", tk.END, iid=str(idx), values=vals, tags=(tag,))

        vsb = ttk.Scrollbar(self.eff_table_host, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=vsb.set)
        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)
        self.eff_tree = tree

        def _on_sel(_evt=None):
            sel = tree.selection()
            if not sel:
                return
            try:
                it = self._eff_current_rows[int(sel[0])]
                self.eff_det_lbl.config(
                    text=f"\u200f#{it.get('num','')}  [{it.get('term','')}]  |  {it.get('desc','')}   |   القيمة: {it.get('value','')}   |   أين يعمل: {it.get('where','')}   |   الجرافيك: {it.get('vfx','')}   |   عدد البطاقات: {it.get('live_count','0')}",
                )
            except Exception:
                pass

        tree.bind("<<TreeviewSelect>>", _on_sel)
        if filtered:
            tree.selection_set("0")
            _on_sel()


def main() -> None:
    root = tk.Tk()
    CardBalanceStudioApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
