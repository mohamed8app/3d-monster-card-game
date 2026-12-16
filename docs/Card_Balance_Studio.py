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
from collections import Counter

ROOT = r"d:\deck game"
DOCS_DIR = os.path.join(ROOT, "Docs")
ENGINE_CARDS_JSON = os.path.join(ROOT, "Arena_Lab_V2", "data", "cards_v2_2270.json")
CLAN_CATALOG_XLSX = os.path.join(DOCS_DIR, "كتالوج_هوية_العشائر.xlsx")

ELEMENTS_ORDER = ["Fire", "Water", "Earth", "Air", "Electric", "Ice", "Nature", "Light", "Dark", "Desert"]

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

MAIN_TABS = [
    ("elements", "العناصر"),
    ("tribes",   "العشائر"),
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


def load_tribe_subfactions() -> dict[str, list[tuple[str, str]]]:
    """Loads the 8 visual sub-factions per Tribe directly from cards_v2_2270.json."""
    res: dict[str, list[tuple[str, str]]] = {t[0]: [(f"فصيلة {i}", f"Sub {i}") for i in range(1, 9)] for t in TRIBES_ORDER}
    if not os.path.isfile(ENGINE_CARDS_JSON):
        return res
    try:
        with open(ENGINE_CARDS_JSON, "r", encoding="utf-8") as f:
            raw = json.load(f)
        cards = raw.get("cards", []) if isinstance(raw, dict) else raw
        by_tribe: dict[str, dict[str, tuple[int, str]]] = {t[0]: {} for t in TRIBES_ORDER}
        for c in cards:
            if c.get("type") != "monster" or c.get("is_barrier", False) or c.get("is_evolving", False) or int(c.get("id", 0)) > 1470:
                continue
            tr = c.get("tribe_name", "")
            vf_en = str(c.get("visual_family") or c.get("sub_faction") or "").strip()
            vf_ar = str(c.get("visual_family_ar") or vf_en).strip()
            vf_id = int(c.get("visual_family_id") or 0)
            if tr in by_tribe and vf_en and vf_en not in by_tribe[tr]:
                by_tribe[tr][vf_en] = (vf_id, vf_ar)
        for t_key, _t_ar in TRIBES_ORDER:
            items = sorted(by_tribe[t_key].items(), key=lambda kv: (kv[1][0], kv[0]))
            subs = []
            for vf_en, (_vf_id, vf_ar) in items:
                short_ar = vf_ar.split(" و")[0].strip() if len(vf_ar) > 22 else vf_ar
                if len(short_ar) > 20:
                    short_ar = short_ar[:19] + "…"
                subs.append((short_ar or vf_en[:18], vf_en))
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
    boxes["ab_bar_1p"] = draw_box(x, y, "دروع A/B + 1P", with_sub=True); x -= (w_box + gap)
    boxes["ab_t456"] = draw_box(x, y, "A/B في 4/5/6", with_sub=True)
    y += h_box + 12

    # Row 5: Non-A/B Barriers Passive Counts (3 boxes)
    x = right_edge
    for bp_k, bp_ar in ((0, "دروع 0 باسف"), (1, "دروع 1 باسف"), (2, "دروع 2 باسف")):
        boxes["bar_passives"][bp_k] = draw_box(x, y, bp_ar)
        x -= (w_box + gap)

    content_h = y + h_box + 20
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
        self.main_tab_buttons: dict[str, tk.Button] = {}
        self.main_tab_frames: dict[str, tk.Frame] = {}
        self.tab_buttons: list[tk.Button] = []
        self.tribe_tab_buttons: list[tk.Button] = []
        self.elem_ok_map: dict[str, bool] = {e: True for e in ELEMENTS_ORDER}
        self.tribe_ok_map: dict[str, bool] = {t[0]: True for t in TRIBES_ORDER}
        self.elem_snapshots: dict[str, dict] = {}
        self.tribe_snapshots: dict[str, dict] = {}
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

    def _build_ui(self) -> None:
        hdr = tk.Frame(self.root, bg=BG_PANEL, height=52, highlightbackground=BORDER_SUBTLE, highlightthickness=1)
        hdr.pack(fill=tk.X, padx=10, pady=(10, 6))
        hdr.pack_propagate(False)

        tk.Label(
            hdr, text="فحص محرك اللعبة (cards_v2_2270.json)",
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
                font=("Segoe UI", 11, "bold"),
                relief=tk.FLAT,
                bd=0,
                padx=26,
                pady=9,
                cursor="hand2",
            )
            btn.pack(side=tk.RIGHT, padx=4)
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
            title_id = t_cv.create_text(cx, y1 + 23, text=title_txt, fill="#E2E8F0", font=("Segoe UI", 8, "bold"), anchor="center", tags=("box_item",))
            count_id = t_cv.create_text(cx, y1 + (44 if with_sub else 48), text="0", fill=OK_FG, font=("Segoe UI", 12, "bold"), anchor="center", tags=("box_item",))
            sub_id = t_cv.create_text(cx, y1 + 63, text="", fill="#CBD5E1", font=("Segoe UI", 8, "bold"), anchor="center", tags=("box_item",)) if with_sub else None
            by2 = y2 - 6
            by1 = by2 - 16
            brect = t_cv.create_rectangle(cx - 18, by1, cx + 18, by2, fill=BADGE_OK_BG, outline="", tags=("box_item",))
            btxt = t_cv.create_text(cx, (by1 + by2) // 2, text="OK", fill=OK_FG, font=("Segoe UI", 7, "bold"), anchor="center", tags=("box_item",))
            return {"rect": rect, "std": std_id, "title": title_id, "count": count_id, "sub": sub_id, "badge_rect": brect, "badge_txt": btxt}

        # Row 1: Monsters + Evolving Monsters + Tribe A/B + Evolving Tiers (T1..T5) (8 boxes)
        tx = self._base_right
        self.tribe_mon_box = draw_t_box(tx, 10, "عدد الوحوش"); tx -= (w_box + gap)
        self.tribe_evo_box = draw_t_box(tx, 10, "الوحوش المتطورة", with_sub=True); tx -= (w_box + gap)
        self.tribe_ab_box = draw_t_box(tx, 10, "خيار A/B"); tx -= (w_box + gap)
        self.tribe_evo_tier_boxes: dict[int, dict] = {}
        for et in range(1, 6):
            self.tribe_evo_tier_boxes[et] = draw_t_box(tx, 10, f"متطور T{et}")
            tx -= (w_box + gap)

        # Row 2: 8 Visual Sub-Factions of the active Tribe (each showing +1 متطور + clickable 'أمثلة' button)
        tx = self._base_right
        sub_w = 132
        sub_y = 10 + h_box + 14
        btn_y1 = sub_y + 98 + 4
        btn_y2 = btn_y1 + 24
        self.tribe_sub_boxes: list[dict] = []
        for i in range(8):
            box_d = draw_t_box(tx, sub_y, f"فصيلة {i + 1}", w=sub_w, h=98, with_sub=True)
            self.tribe_sub_boxes.append(box_d)
            x1 = tx - sub_w
            cx = (x1 + tx) // 2
            tag = f"ex_btn_{i}"
            t_cv.create_rectangle(
                x1 + 8, btn_y1, tx - 8, btn_y2,
                fill="#1E293B", outline=GOLD, width=1, tags=("box_item", tag),
            )
            t_cv.create_text(
                cx, (btn_y1 + btn_y2) // 2,
                text="أمثلة الوحوش", fill=GOLD, font=("Segoe UI", 8, "bold"),
                anchor="center", tags=("box_item", tag),
            )
            t_cv.tag_bind(tag, "<Button-1>", lambda _e, idx=i: self._open_subfaction_examples(idx))
            t_cv.tag_bind(tag, "<Enter>", lambda _e: t_cv.configure(cursor="hand2"))
            t_cv.tag_bind(tag, "<Leave>", lambda _e: t_cv.configure(cursor=""))
            tx -= (sub_w + gap)

        # Row 3: 7 Tiers for the active Tribe
        y_t3 = btn_y2 + 12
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

        t_content_h = y_t5 + h_box + 20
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

        def on_mousewheel(evt) -> None:
            cv_map = {"elements": self.elem_canvas, "tribes": self.tribe_canvas}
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
        for m_key, m_ar in MAIN_TABS:
            is_sel = (m_key == self.active_main_tab)
            btn = self.main_tab_buttons[m_key]
            ok_flag = all_tribe_ok if m_key == "tribes" else all_elem_ok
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

    def _render_active_tribe(self) -> None:
        t_key = TRIBES_ORDER[self.active_tribe_idx][0]
        snap = self.tribe_snapshots.get(t_key)
        if not snap:
            return
        _apply_box_state(self.tribe_canvas, self.tribe_mon_box, *snap["mon"])
        _apply_box_state(self.tribe_canvas, self.tribe_evo_box, *snap["evo"])
        _apply_box_state(self.tribe_canvas, self.tribe_ab_box, *snap["ab"])
        for et in range(1, 6):
            _apply_box_state(self.tribe_canvas, self.tribe_evo_tier_boxes[et], *snap["evo_tiers"][et])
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
        with open(ENGINE_CARDS_JSON, "r", encoding="utf-8") as f:
            raw = json.load(f)
        cards = raw["cards"] if isinstance(raw, dict) and "cards" in raw else raw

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
        tribe_sub_counts: dict[str, Counter] = {t[0]: Counter() for t in TRIBES_ORDER}
        tribe_sub_evo_counts: dict[str, Counter] = {t[0]: Counter() for t in TRIBES_ORDER}
        tribe_tier_counts: dict[str, Counter] = {t[0]: Counter() for t in TRIBES_ORDER}
        tribe_role_counts: dict[str, Counter] = {t[0]: Counter() for t in TRIBES_ORDER}
        tribe_skill_counts: dict[str, Counter] = {t[0]: Counter() for t in TRIBES_ORDER}
        sub_tier_counts: dict[tuple[str, str], Counter] = {}
        sub_role_counts: dict[tuple[str, str], Counter] = {}
        sub_skill_counts: dict[tuple[str, str], Counter] = {}

        for c in cards:
            if c.get("type") != "monster":
                continue
            en = c.get("element_name", "")
            if en not in mon_tier_counts:
                continue
            t_num = int(c.get("tier", 0) or 0)
            if c.get("is_evolving") or int(c.get("id", 0)) > 1470:
                evo_counts[en] += 1
                if t_num > 0:
                    evo_tiers[en].add(t_num)
                tr_ev = c.get("tribe_name", "")
                if tr_ev in tribe_evo_tiers:
                    tribe_evo_counts[tr_ev] += 1
                    if t_num > 0:
                        tribe_evo_tiers[tr_ev].add(t_num)
                        tribe_evo_tier_counts[tr_ev][t_num] += 1
                    sf_ev = str(c.get("visual_family") or c.get("sub_faction") or "").strip()
                    if sf_ev:
                        tribe_sub_evo_counts[tr_ev][sf_ev] += 1
                continue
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
                    if has_ab:
                        tribe_ab_counts[tr_name] += 1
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
        std_tier_m = {t: consensus([mon_tier_counts[e][t] for e in ELEMENTS_ORDER]) for t in range(1, 8)}
        std_tier_b = {t: consensus([bar_tier_counts[e][t] for e in ELEMENTS_ORDER]) for t in range(1, 8)}

        role_keys = tuple(rk for rk, _ in ROLE_DEFS)
        std_role = {rk: consensus([role_counts[e][rk] for e in ELEMENTS_ORDER]) for rk in role_keys}
        std_ab_tot = consensus([ab_tot_counts[e] for e in ELEMENTS_ORDER])
        std_ab_bar = consensus([ab_bar_counts[e] for e in ELEMENTS_ORDER])
        std_ab_tier_m = {t: consensus([ab_mon_tier_counts[e][t] for e in ELEMENTS_ORDER]) for t in range(1, 8)}
        std_ab_tier_b = {t: consensus([ab_bar_tier_counts[e][t] for e in ELEMENTS_ORDER]) for t in range(1, 8)}
        std_ab_only = consensus([ab_only_counts[e] for e in ELEMENTS_ORDER])
        std_evo = consensus([evo_counts[e] for e in ELEMENTS_ORDER])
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
                t_ok = (m_t == std_tier_m[t]) and (b_t == std_tier_b[t]) and (std_tot > 0)
                if not t_ok:
                    tiers_ok = False
                tiers_snap[t] = (t_ok, str(m_t + b_t), str(std_tot), f"منهم {b_t} درع")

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
            evo_ok = (ev == std_evo) and (std_evo > 0)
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
            ab_only_sub = "0 مخالف" if ab_dirty == 0 else f"{ab_dirty} مخالف!"

            ab_tiers_snap: dict[int, tuple] = {}
            ab_tiers_ok = True
            for t in range(1, 8):
                am_t = ab_mon_tier_counts[elem][t]
                ab_t_b = ab_bar_tier_counts[elem][t]
                std_ab_t = std_ab_tier_m[t] + std_ab_tier_b[t]
                at_ok = (am_t == std_ab_tier_m[t]) and (ab_t_b == std_ab_tier_b[t])
                if not at_ok:
                    ab_tiers_ok = False
                ab_tiers_snap[t] = (at_ok, str(am_t + ab_t_b), str(std_ab_t), f"منهم {ab_t_b} درع")

            ab_bar_1p_v = ab_bar_1p_counts[elem]
            ab_bar_dirty = ab_b - ab_bar_1p_v
            ab_bar_1p_ok = (ab_bar_dirty == 0) and (ab_bar_1p_v == std_ab_bar) and (std_ab_bar > 0)
            ab_bar_1p_sub = "0 مخالف" if ab_bar_dirty == 0 else f"{ab_bar_dirty} مخالف!"

            ab_in_456 = sum(ab_mon_tier_counts[elem][t] + ab_bar_tier_counts[elem][t] for t in (4, 5, 6))
            ab_out_456 = ab_t - ab_in_456
            ab_t456_ok = (ab_out_456 == 0) and (ab_in_456 == ab_t) and (ab_t > 0)
            ab_t456_sub = "0 مخالف" if ab_out_456 == 0 else f"{ab_out_456} مخالف!"

            bar_p_snap: dict[int, tuple] = {}
            bar_p_ok = True
            for bp_k in (0, 1, 2):
                bpv = bar_passive_counts[elem][bp_k]
                bp_std = std_bar_p[bp_k]
                bpok = (bpv == bp_std) and (bp_std > 0 or bp_k == 0)
                if not bpok:
                    bar_p_ok = False
                bar_p_snap[bp_k] = (bpok, str(bpv), str(bp_std))

            self.elem_snapshots[elem] = {
                "mon": (m_ok, str(mn), str(std_mon)),
                "bar": (b_ok, str(bn), str(std_bar)),
                "tiers": tiers_snap,
                "roles": roles_snap,
                "ab": (ab_ok, str(ab_t), str(std_ab_tot), f"منهم {ab_b} درع"),
                "evo": (evo_ok, str(ev), str(std_evo), f"تاير {tiers_str}"),
                "skills": skills_snap,
                "ab_only": (ab_only_ok, str(ab_only_v), str(ab_mon_v), ab_only_sub),
                "ab_tiers": ab_tiers_snap,
                "ab_bar_1p": (ab_bar_1p_ok, str(ab_bar_1p_v), str(std_ab_bar), ab_bar_1p_sub),
                "ab_t456": (ab_t456_ok, str(ab_in_456), str(ab_t), ab_t456_sub),
                "bar_passives": bar_p_snap,
            }
            self.elem_ok_map[elem] = m_ok and b_ok and tiers_ok and roles_ok and ab_ok and ab_only_ok and ab_tiers_ok and ab_bar_1p_ok and ab_t456_ok and bar_p_ok and evo_ok and skills_ok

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
        self.subfactions_map = load_tribe_subfactions()
        std_tribe_mon = consensus([tribe_mon_counts[t[0]] for t in TRIBES_ORDER])
        std_tribe_evo = 8  # Expected 1 Evolving Monster per visual sub-faction
        std_tribe_ab = 7   # 70 regular A/B monsters / 10 Tribes = 7 per Tribe
        std_tribe_evo_tier = {1: 1, 2: 2, 3: 2, 4: 2, 5: 1}  # Matching Elements' 8 Evolving Monsters curve
        std_tribe_sub = (std_tribe_mon // 8) if std_tribe_mon > 0 else 10
        std_tribe_tier = {t: consensus([tribe_tier_counts[tr[0]][t] for tr in TRIBES_ORDER]) for t in range(1, 8)}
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
                subs_snap.append((sub_ar, (s_ok, str(sv), str(std_tribe_sub), f"+{ev_sv} متطور")))

                ksf = (t_key, sub_en)
                t_str = " | ".join(f"T{t}={sub_tier_counts[ksf][t]}" for t in range(1, 8) if sub_tier_counts.get(ksf, {}).get(t, 0) > 0)
                r_str = " | ".join(f"{role_ar_lookup.get(rk, rk)}={cnt}" for rk, cnt in sub_role_counts.get(ksf, Counter()).most_common())
                sk_str = " | ".join(f"{p}P+{a}A={cnt}" for (p, a), cnt in sub_skill_counts.get(ksf, Counter()).most_common())
                sub_stats_map[sub_en] = f"التايرات: {t_str}\nالأدوار: {r_str}\nالقدرات: {sk_str}"

            tr_tiers_snap: dict[int, tuple] = {}
            tr_tiers_ok = True
            for t in range(1, 8):
                tv = tribe_tier_counts[t_key][t]
                t_ok = (tv == std_tribe_tier[t]) and (std_tribe_tier[t] > 0)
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
            tr_ab_ok = (tr_ab_v == std_tribe_ab)

            tr_evo_tiers_snap: dict[int, tuple] = {}
            tr_evo_tiers_ok = True
            for et in range(1, 6):
                etv = tribe_evo_tier_counts[t_key][et]
                et_std = std_tribe_evo_tier[et]
                et_ok = (etv == et_std)
                if not et_ok:
                    tr_evo_tiers_ok = False
                tr_evo_tiers_snap[et] = (et_ok, str(etv), str(et_std))

            self.tribe_snapshots[t_key] = {
                "mon": (tm_ok, str(tm), str(std_tribe_mon)),
                "evo": (tev_ok, str(tev), str(std_tribe_evo), f"ناقص {std_tribe_evo - tev}" if tev < std_tribe_evo else f"تاير {tev_t_str}"),
                "ab": (tr_ab_ok, str(tr_ab_v), str(std_tribe_ab)),
                "evo_tiers": tr_evo_tiers_snap,
                "subs": subs_snap,
                "sub_stats": sub_stats_map,
                "tiers": tr_tiers_snap,
                "roles": tr_roles_snap,
                "skills": tr_skills_snap,
            }
            self.tribe_ok_map[t_key] = tm_ok and tev_ok and tr_ab_ok and tr_evo_tiers_ok and subs_ok and tr_tiers_ok and tr_roles_ok and tr_skills_ok

        self._render_active_tribe()

        self._style_elem_tab_buttons()
        self._style_tribe_tab_buttons()
        self._style_main_tab_buttons()


def main() -> None:
    root = tk.Tk()
    CardBalanceStudioApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
