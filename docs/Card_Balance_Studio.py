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
from tkinter import ttk
from collections import Counter
from engine_duplicates_analyzer import analyze_engine_duplicates

ROOT = r"d:\deck game"
DOCS_DIR = os.path.join(ROOT, "Docs")
UNITY_CARDS_JSON = os.path.join(ROOT, "UnityGame", "Assets", "Resources", "cards_10000.json")
UNITY_GAME_MANAGER_CS = os.path.join(ROOT, "UnityGame", "Assets", "Scripts", "Core", "GameManager.cs")
UNITY_PLAYER_STATE_CS = os.path.join(ROOT, "UnityGame", "Assets", "Scripts", "Core", "PlayerState.cs")
CLAN_CATALOG_XLSX = os.path.join(DOCS_DIR, "كتالوج_هوية_العشائر.xlsx")

ELEMENTS_ORDER = ["Fire", "Water", "Earth", "Air", "Electric", "Ice", "Nature", "Light", "Dark", "Sand"]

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
    ("overview",     "الكتالوج العام"),
    ("elements",     "العناصر"),
    ("tribes",       "العشائر"),
    ("spells",       "السحر"),
    ("covenants",    "العهود"),
    ("leaders",      "القادة"),
    ("environments", "البيئات"),
    ("el_vs_tr",     "ميكانزم التوزيع الرئيسي"),
    ("rules",        "قوانين اللعبة"),
    ("duplicates",   "تكرار المهارات والباسف والسحر"),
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
        out.append({
            "id": int(c.get("id", 0)),
            "type": str(c.get("card_type") or "").strip().lower(),
            "element_name": str(c.get("element") or "").strip(),
            "tribe_name": str(c.get("tribe") or "").strip(),
            "playstyle_name": str(c.get("playstyle") or "").strip(),
            "role_name": str(c.get("role") or "").strip(),
            "tier": int(c.get("tier_num", 0) or 0),
            "mana": int(c.get("cost", 0) or 0),
            "is_barrier": bool(c.get("is_barrier", False)),
            "is_evolving": bool(c.get("is_evolving", False)),
            "passives": passives,
            "actives": actives,
            "p_cnt": len(passives),
            "a_cnt": len(actives),
            "visual_family_id": int(c.get("visualFamilyId", 0) or 0),
            "visual_family": vf_en,
            "visual_family_ar": vf_ar,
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
        ("1. قوانين المباراة الأساسية (مقروءة مباشرة من PlayerState.cs و GameManager.cs)", "\n".join([
            f"• نقاط حياة القائد (Leader HP): {max_hp} نقطة.",
            f"• حجم المجموعة (Deck Size): {deck_size} بطاقة لكل لاعب، بحد أقصى {max_copies} نسخة من نفس البطاقة.",
            f"• بطاقات البداية (Opening Hand): اللاعب الأول يبدأ بـ {p1_hand} بطاقات، واللاعب الثاني بـ {p2_hand} بطاقات.",
            f"• الحد الأقصى لليد (Max Hand Size): {max_hand} بطاقات.",
            f"• خانات ساحة المعركة (Board Slots): {board_slots} خانات لكل لاعب.",
            f"• اقتصاد الأثير والسحب (Aether Economy): +1 مانا أساسية كل دور + تضحية لبناء الأثير الدائم + سحب بطاقة إضافية بتكلفة {aether_draw_cost} مانا.",
        ])),
        ("2. هيكل كتالوج البطاقات الفعلي (مقروء مباشرة من cards_10000.json)", "\n".join([
            f"• إجمالي بطاقات اللعبة: {tot_cards} بطاقة موزعة على 5 أنواع:",
            f"   - وحوش عادية: {len(reg_mons)} بطاقة (80 لكل عنصر / 80 لكل عشيرة / 10 لكل فصيلة بصرية من الـ 80).",
            f"   - حواجز ودروع (Barriers): {len(bars)} بطاقة (15 لكل عنصر — هجوم 0 دائماً وممنوع أي سكيل نشط عادي).",
            f"   - وحوش متطورة (Evolving): {len(evos)} بطاقة (8 لكل عنصر / 8 لكل عشيرة / 1 لكل فصيلة بصرية — تتطور من مرحلة 1 → 2 → 3).",
            f"   - بطاقات سحر (Spells): {len(spells)} بطاقة (30 لكل أسلوب من الـ 10 أساليب، بتدرج تنازلي 80 / 70 / 50 / 40 / 30 / 20 / 10).",
            f"   - عهود (Covenants): {len(covs)} بطاقة (8 لكل أسلوب، بتدرج تنازلي T1=2 و T2..T7=1، تفرض قيداً ذاتياً مقابل ميزة دائمة).",
            f"   - قادة (Leaders): {len(leaders)} بطاقة (1 لكل فصيلة بصرية / 8 لكل عشيرة / 8 لكل أسلوب — بتكلفة موحّدة 1 مانا، 75% للعشيرة + 25% بونص للفصيلة).",
            f"   - بيئات (Environments): {len(envs)} بطاقات (1 لكل عنصر بتكلفة 1 مانا).",
        ])),
        ("3. قوانين التايرات والقدرات وخيارات A/B", "\n".join([
            "• قانون التوحيد الصارم (التاير = سعر المانا — ممنوع التعديل نهائياً): في جميع بطاقات اللعب (الوحوش العادية، الدروع، الوحوش المتطورة، السحر، العهود) التاير هو نفسه سعر المانا بالضبط (Tier == Mana). يُمنع منعاً باتاً رفع أو خفض سعر المانا أو التاير لأي بطاقة أثناء التوازن حتى لا ينكسر توازن حصص التايرات؛ أي موازنة تتم حصرياً بتعديل الهجوم (ATK) أو الدفاع (DEF) أو الباسف أو قوة المهارة أو تأثير السحر/العهد فقط.",
            "• قاعدة التاير والمانا للوحوش (ثابتة وغير قابلة للتغيير): T1=13, T2=17, T3=17, T4=13, T5=9, T6=6, T7=5 لكل عنصر وكل عشيرة (منحنى التأسيس الجديد — يقفل نهائياً بعد اعتماده).",
            "• توزيع الدروع على التايرات: T1=3, T2=3, T3=3, T4=2, T5=2, T6=1, T7=1 لكل عنصر (12 درع عادي: 10 بـ 1 باسف + 2 بـ 2 باسف، بدون دروع فاضية).",
            "• توزيع السحر على التايرات: T1=8, T2=7, T3=5, T4=4, T5=3, T6=2, T7=1 لكل أسلوب (إجمالي 80 / 70 / 50 / 40 / 30 / 20 / 10).",
            "• توزيع العهود على التايرات: T1=2, T2=1, T3=1, T4=1, T5=1, T6=1, T7=1 لكل أسلوب (إجمالي 20 / 10 / 10 / 10 / 10 / 10 / 10 = 80).",
            f"• خيارات الموقف المخفي (A/B): إجمالي {len(ab_mons) + len(ab_bars)} بطاقة:",
            f"   - {len(ab_mons)} وحش عادي (7 لكل عنصر / 7 لكل عشيرة — 1 في كل تاير من 1 إلى 7) بـ A/B فقط بدون أي باسف أو سكيل إضافي.",
            f"   - {len(ab_bars)} درع (3 لكل عنصر — حصرياً في تاير 3 / 5 / 7) بـ 1 باسف + A/B فقط.",
            "• لا توجد وحوش عادية أو دروع بدون قدرات (0 باسف + 0 سكيل = 0).",
            f"• الوحوش المتطورة دورها مستقل (Evolving) وتتوزع في تاير 1..4 بنسبة (3 / 2 / 2 / 1) لكل عنصر وعشيرة (ممنوع تاير 5/6/7)، ومنها {len(siphon_evos)} وحوش بقدرة امتصاص الدماء (Blood Siphon) التي تعالج دفاع الوحش نفسه.",
        ])),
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
        self.root.configure(bg=BG_DARK)

        self._code_path = os.path.abspath(__file__)
        self._code_mtime = os.path.getmtime(self._code_path) if os.path.isfile(self._code_path) else 0.0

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
        self.other_ok_map: dict[str, bool] = {"overview": True, "spells": True, "covenants": True, "leaders": True, "environments": True}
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
                font=("Segoe UI", 10, "bold"),
                relief=tk.FLAT,
                bd=0,
                padx=12,
                pady=8,
                cursor="hand2",
            )
            btn.pack(side=tk.RIGHT, padx=3)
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

        # 7. Game Rules Main Tab (Live readable text parsed from Unity C# & cards_10000.json)
        fr_rules = tk.Frame(self.body_container, bg=BG_DARK)
        r_wrap = tk.Frame(fr_rules, bg=BG_DARK)
        r_wrap.pack(fill=tk.BOTH, expand=True, padx=16, pady=(8, 12))
        self.rules_text = tk.Text(
            r_wrap, bg=BG_PANEL, fg="#F1F5F9", font=("Segoe UI", 11),
            wrap=tk.WORD, relief=tk.FLAT, padx=18, pady=14,
            highlightbackground=BORDER_SUBTLE, highlightthickness=1,
            spacing1=4, spacing3=6,
        )
        r_vsb = tk.Scrollbar(r_wrap, orient="vertical", command=self.rules_text.yview)
        self.rules_text.configure(yscrollcommand=r_vsb.set)
        self.rules_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        r_vsb.pack(side=tk.RIGHT, fill=tk.Y)
        self.rules_text.tag_configure("hdr", foreground=GOLD, font=("Segoe UI", 12, "bold"), justify="right", spacing1=10, spacing3=4)
        self.rules_text.tag_configure("body", foreground="#E2E8F0", font=("Segoe UI", 10), justify="right", lmargin1=10, rmargin=10)
        self.main_tab_frames["rules"] = fr_rules

        # 8. Duplicates Audit Main Tab (Engine-Op Two-Branch Analyzer)
        fr_dups = tk.Frame(self.body_container, bg=BG_DARK)
        self._dup_data: dict = {"exact": [], "effect": [], "self_dups": []}
        self._dup_branch = "exact"
        self._dup_cat = "all"
        self._dup_only_dups = tk.BooleanVar(value=True)
        self._dup_search_var = tk.StringVar(value="")
        self._dup_displayed_rows: list[dict] = []

        # Branch Switcher Row (Branch 1: Exact vs Branch 2: Effect Family)
        dup_top = tk.Frame(fr_dups, bg=BG_DARK)
        dup_top.pack(fill=tk.X, padx=14, pady=(8, 4))
        self.dup_branch_btns: dict[str, tk.Button] = {}
        for b_key, b_lbl in [
            ("exact",  "الفرع 1: تطابق بالملّي حتى الرقم (Exact Match)"),
            ("effect", "الفرع 2: تطابق من حيث التأثير فقط (نفس النوع بأرقام مختلفة)"),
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
        ).pack(side=tk.RIGHT, padx=(12, 6))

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
        }
        for m_key, m_ar in MAIN_TABS:
            is_sel = (m_key == self.active_main_tab)
            btn = self.main_tab_buttons[m_key]
            if m_key in ("rules", "duplicates", "el_vs_tr"):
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
            if self._dup_cat != "all" and r["cat"] != self._dup_cat:
                continue
            if only_d and r["count"] <= 1 and r["cat"] != "ready_zero":
                continue
            if q and not (
                q in r["ar"].lower()
                or q in r["op_str"].lower()
                or q in r["detail"].lower()
                or q in r["cat_ar"].lower()
            ):
                continue
            filtered.append(r)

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
        br_lbl = "تطابق بالملّي حتى الرقم" if self._dup_branch == "exact" else "تطابق من حيث التأثير فقط"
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
        # --- Duplicates Audit (Live Engine Ops — Exact + Effect Family) ---
        self._dup_data = analyze_engine_duplicates()
        self._render_duplicates_table()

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
            if os.path.isfile(self._code_path) and os.path.getmtime(self._code_path) > self._code_mtime + 0.05:
                py_compile.compile(self._code_path, doraise=True)
                launcher = os.path.join(DOCS_DIR, "Card_Balance_Studio.pyw")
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
        std_evo_pas = {1: 3, 2: 2, 3: 3, 4: 1}
        std_evo_skl = {1: 1, 2: 1, 3: 2, 4: 2}
        std_evo_n = {1: 3, 2: 2, 3: 2, 4: 1}
        for c in evos_c:
            el = c.get("element_name", "")
            et = int(c.get("tier", 0) or 0)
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
            if el in rl_counts and 1 <= t <= 7 and rk:
                rl_counts[el][(t, rk)] += 1
                if _is_ab_c(c):
                    abr_counts[el][rk] += 1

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
            for rk, _ in ROLE_DEFS:
                grp_re = [c for c in reg_mons_c if c.get("element_name") == el and c.get("role_name") == rk and not _is_ab_c(c)]
                cc_re = Counter(int(c.get("p_cnt", 0)) + int(c.get("a_cnt", 0)) for c in grp_re)
                tp_re = sum(int(c.get("p_cnt", 0)) for c in grp_re)
                ta_re = sum(int(c.get("a_cnt", 0)) for c in grp_re)
                avg_re = (tp_re + ta_re) / len(grp_re) if grp_re else 0.0
                pp_re = int(round(tp_re * 100 / (tp_re + ta_re))) if (tp_re + ta_re) else 0
                for k_n in range(1, 5):
                    snap_e[f"ra_{rk}_c{k_n}"] = (True, str(cc_re[k_n]), "-")
                snap_e[f"ra_{rk}_avg"] = (True, f"{avg_re:.2f}", "~2.07")
                snap_e[f"ra_{rk}_pct"] = (True, f"{pp_re}%/{100 - pp_re}%", "60%/40%")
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
            ok_ra_g = (1.85 <= avg_ra <= 2.30) and (50 <= pp_ra <= 68)
            for k_n in range(1, 5):
                snap_all[f"ra_{rk}_c{k_n}"] = (True, str(cc_ra[k_n]), "-")
            snap_all[f"ra_{rk}_avg"] = (ok_ra_g, f"{avg_ra:.2f}", "~2.07")
            snap_all[f"ra_{rk}_pct"] = (ok_ra_g, f"{pp_ra}%/{100 - pp_ra}%", "60%/40%")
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

        # --- Game Rules Text (Live from Unity C# & cards_10000.json) ---
        rules_sections = load_unity_engine_rules_text(cards)
        self.rules_text.configure(state=tk.NORMAL)
        self.rules_text.delete("1.0", tk.END)
        for sec_hdr, sec_body in rules_sections:
            self.rules_text.insert(tk.END, f"\u200f{sec_hdr}\n", "hdr")
            self.rules_text.insert(tk.END, f"\u200f{sec_body}\n\n", "body")
        self.rules_text.configure(state=tk.DISABLED)

        # --- Duplicates Audit (Live Engine Ops — Exact + Effect Family) ---
        self._dup_data = analyze_engine_duplicates()
        self._render_duplicates_table()

        self._style_elem_tab_buttons()
        self._style_tribe_tab_buttons()
        self._style_main_tab_buttons()


def main() -> None:
    root = tk.Tk()
    CardBalanceStudioApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
