#!/usr/bin/env python3
"""
Card Balance & Elemental Verdicts Studio
Location: d:\\deck game\\Docs\\Card_Balance_Studio.py
Independent DB: d:\\deck game\\Docs\\card_balance_studio_db.json
"""
import datetime
import json
import os
import py_compile
import subprocess
import sys
import tkinter as tk
from collections import Counter
from tkinter import ttk

ROOT = r"d:\deck game"
DOCS_DIR = os.path.join(ROOT, "Docs")
STUDIO_DB_JSON = os.path.join(DOCS_DIR, "card_balance_studio_db.json")
SEED_EN_JSON = os.path.join(ROOT, "UnityGame", "Assets", "Resources", "cards_10000.json")
SEED_AR_JSON = os.path.join(ROOT, "UnityGame", "Assets", "Resources", "Data", "cards_ar.json")

LOCKED_MONSTER_QUOTA = {1: 13, 2: 18, 3: 18, 4: 13, 5: 9, 6: 5, 7: 4}
LOCKED_BARRIER_QUOTA = {1: 4, 2: 4, 3: 4, 4: 3, 5: 3, 6: 1, 7: 1}
ELEMENTS_ORDER = ["Fire", "Water", "Earth", "Air", "Electric", "Ice", "Nature", "Light", "Dark", "Desert"]

ELEMENT_THEME = {
    "Fire":     {"icon": "🔥", "ar": "النار",    "accent": "#EF4444", "bg": "#2A1215", "fg": "#FCA5A5"},
    "Water":    {"icon": "💧", "ar": "المياه",   "accent": "#0EA5E9", "bg": "#0F2233", "fg": "#7DD3FC"},
    "Earth":    {"icon": "🪨", "ar": "الأرض",    "accent": "#D97706", "bg": "#261B0E", "fg": "#FCD34D"},
    "Air":      {"icon": "💨", "ar": "الهواء",   "accent": "#94A3B8", "bg": "#1A2332", "fg": "#E2E8F0"},
    "Electric": {"icon": "⚡", "ar": "الكهرباء", "accent": "#8B5CF6", "bg": "#1E1633", "fg": "#C4B5FD"},
    "Ice":      {"icon": "❄️", "ar": "الجليد",   "accent": "#06B6D4", "bg": "#0D242E", "fg": "#67E8F9"},
    "Nature":   {"icon": "🌿", "ar": "الطبيعة",  "accent": "#10B981", "bg": "#0E261E", "fg": "#6EE7B7"},
    "Light":    {"icon": "☀️", "ar": "النور",    "accent": "#EAB308", "bg": "#29220B", "fg": "#FEF08A"},
    "Dark":     {"icon": "🌑", "ar": "الظلام",   "accent": "#6366F1", "bg": "#16172B", "fg": "#A5B4FC"},
    "Desert":   {"icon": "🏜️", "ar": "الصحراء",  "accent": "#F97316", "bg": "#2B190D", "fg": "#FDBA74"},
}

BG_DARK = "#0B101B"
BG_PANEL = "#131B2E"
BORDER_SUBTLE = "#26334D"
GOLD = "#FBBF24"
OK_BG = "#064E3B"
OK_FG = "#34D399"
FAIL_BG = "#7F1D1D"
FAIL_FG = "#FCA5A5"


def classify_card(c: dict) -> str:
    ct = c.get("cardType", 0)
    if ct == 2:
        return "Environment"
    if ct == 3:
        return "Leader"
    if ct == 4:
        return "Covenant"
    if ct == 1:
        return "Spell"
    if c.get("is_barrier"):
        return "Barrier"
    if c.get("is_evolving") or int(c.get("id", 0)) >= 1471:
        return "Evolving"
    return "Regular Monster"


def get_pa_label(c: dict) -> str:
    if c.get("cardType", 0) != 0:
        return "-"
    p = len(c.get("passives") or [])
    a_list = c.get("active_skills") or []
    a = len(a_list)
    ops_raw = c.get("v2_ops_json") or "{}"
    is_ab = "arm_stance" in ops_raw or any("Hidden Stance" in str(x) for x in a_list)
    if is_ab:
        return f"{p}P+AB"
    return f"{p}P+{a}A"


def is_hidden_stance(c: dict) -> bool:
    if c.get("cardType", 0) != 0:
        return False
    ops_raw = c.get("v2_ops_json") or "{}"
    a_list = c.get("active_skills") or []
    return "arm_stance" in ops_raw or any("Hidden Stance" in str(x) for x in a_list)


def evaluate_element_verdicts(elem_cards: list[dict]) -> list[tuple[str, bool, str]]:
    reg = [c for c in elem_cards if classify_card(c) == "Regular Monster"]
    bar = [c for c in elem_cards if classify_card(c) == "Barrier"]
    evo = [c for c in elem_cards if classify_card(c) == "Evolving"]

    v1_ok = len(reg) == 80
    v1_det = f"{len(reg)} من 80"

    rt = Counter(int(c.get("tier_num", 0)) for c in reg)
    v2_ok = all(rt[t] == LOCKED_MONSTER_QUOTA[t] for t in range(1, 8))
    v2_det = "كل التايرات مطابقة" if v2_ok else "يوجد نقص أو زيادة"

    bt = Counter(int(c.get("tier_num", 0)) for c in bar)
    v3_ok = len(bar) == 20 and all(bt[t] == LOCKED_BARRIER_QUOTA[t] for t in range(1, 8))
    v3_det = f"{len(bar)} من 20"

    bp = Counter(get_pa_label(c) for c in bar)
    v4_ok = bp["0P+0A"] == 1 and bp["1P+0A"] == 14 and bp["2P+0A"] == 2 and bp["1P+AB"] == 3
    v4_det = "موزونة بالكامل" if v4_ok else "تحتاج مراجعة"

    ab_reg = sum(1 for c in reg if is_hidden_stance(c))
    ab_bar = sum(1 for c in bar if is_hidden_stance(c))
    v5_ok = (ab_reg + ab_bar) == 10 and ab_reg == 7 and ab_bar == 3
    v5_det = f"{ab_reg + ab_bar} من 10 ({ab_reg} وحش + {ab_bar} درع)"

    v6_ok = len(evo) == 3
    v6_det = f"{len(evo)} من 3"

    bad_bar = sum(1 for c in bar if int(c.get("atk", 0)) != 0)
    bad_reg = sum(1 for c in reg if int(c.get("atk", 0)) <= 0)
    v7_ok = bad_bar == 0 and bad_reg == 0
    v7_det = "سليم 100%" if v7_ok else f"أخطاء: {bad_bar + bad_reg}"

    tribes = Counter(c.get("tribe", "") for c in reg if c.get("tribe"))
    v8_ok = len(tribes) == 10 and min(tribes.values()) >= 1
    v8_det = f"{len(tribes)} من 10 عشائر"

    return [
        ("عدد الوحوش العادية (80)", v1_ok, v1_det),
        ("توزيع التايرات للوحوش", v2_ok, v2_det),
        ("عدد وتايرات الدروع (20)", v3_ok, v3_det),
        ("توازن قدرات الدروع", v4_ok, v4_det),
        ("الوضعية الخفية A/B (10)", v5_ok, v5_det),
        ("الوحوش المتطورة (3)", v6_ok, v6_det),
        ("نقاء الهجوم (دروع 0)", v7_ok, v7_det),
        ("تغطية العشائر الـ 10", v8_ok, v8_det),
    ]


def build_studio_db_from_seed() -> dict:
    en_cards = json.load(open(SEED_EN_JSON, "r", encoding="utf-8"))["cards"]
    ar_by_id = {}
    if os.path.isfile(SEED_AR_JSON):
        ar_by_id = {c["id"]: c for c in json.load(open(SEED_AR_JSON, "r", encoding="utf-8")).get("cards", [])}

    studio_cards = []
    for c in sorted(en_cards, key=lambda x: x["id"]):
        cid = c["id"]
        ar = ar_by_id.get(cid, {})
        ops_obj = {}
        try:
            ops_obj = json.loads(c.get("v2_ops_json") or "{}")
        except Exception:
            ops_obj = {}

        studio_cards.append({
            "id": cid,
            "cardType": c.get("cardType", 0),
            "category": classify_card(c),
            "name_en": c.get("name", ""),
            "name_ar": ar.get("name", ""),
            "element": c.get("element", ""),
            "tribe": c.get("tribe", ""),
            "playstyle": c.get("playstyle", ""),
            "tier_num": int(c.get("tier_num", 0) or 0),
            "cost": int(c.get("cost", 0) or 0),
            "atk": int(c.get("atk", 0) or 0),
            "def": int(c.get("def", 0) or 0),
            "is_barrier": bool(c.get("is_barrier", False)),
            "is_evolving": bool(c.get("is_evolving", False) or cid >= 1471),
            "passives": list(c.get("passives") or []),
            "active_skills": list(c.get("active_skills") or []),
            "description_en": c.get("description", "") or "",
            "description_ar": ar.get("desc", "") or "",
            "v2_ops": ops_obj,
            "v2_ops_json": json.dumps(ops_obj, ensure_ascii=False),
        })

    return {
        "schema": "card_balance_studio_db_v1",
        "updated_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "total_cards": len(studio_cards),
        "cards": studio_cards,
    }


class CardBalanceStudioApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Deck of Veils — أحكام العناصر والتايرات")
        self.root.geometry("1420x860")
        self.root.configure(bg=BG_DARK)

        self.db_data: dict = {}
        self.cards: list[dict] = []
        self.elem_views: dict[str, dict] = {}
        self._code_path = os.path.abspath(__file__)
        self._code_mtime = os.path.getmtime(self._code_path) if os.path.isfile(self._code_path) else 0.0

        self._setup_styles()
        self._build_ui()
        self.load_studio_db()
        self._restore_tab_from_args()
        self.root.after(900, self._watch_code_changes)

    def _setup_styles(self) -> None:
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TNotebook", background=BG_DARK, borderwidth=0, tabmargins=[4, 6, 4, 0])
        style.configure(
            "TNotebook.Tab",
            background="#162036",
            foreground="#94A3B8",
            padding=(12, 7),
            font=("Segoe UI", 9, "bold"),
            borderwidth=0,
        )
        style.map(
            "TNotebook.Tab",
            background=[("selected", "#2563EB"), ("active", "#1E293B")],
            foreground=[("selected", "#FFFFFF"), ("active", "#F8FAFC")],
        )
        style.configure(
            "Treeview",
            background="#0F172A",
            foreground="#F1F5F9",
            fieldbackground="#0F172A",
            rowheight=25,
            font=("Segoe UI", 9),
            borderwidth=0,
        )
        style.configure(
            "Treeview.Heading",
            background="#1E293B",
            foreground="#FDE68A",
            font=("Segoe UI", 9, "bold"),
            relief="flat",
        )
        style.map("Treeview", background=[("selected", "#1D4ED8")], foreground=[("selected", "#FFFFFF")])

    def _build_ui(self) -> None:
        hdr = tk.Frame(self.root, bg=BG_PANEL, height=56, highlightbackground=BORDER_SUBTLE, highlightthickness=1)
        hdr.pack(fill=tk.X, padx=10, pady=(10, 4))
        hdr.pack_propagate(False)

        tk.Label(
            hdr, text="⚔️ DECK OF VEILS — لوحة الأحكام والعناصر",
            bg=BG_PANEL, fg=GOLD, font=("Segoe UI", 13, "bold"),
        ).pack(side=tk.LEFT, padx=14)

        self.status_lbl = tk.Label(hdr, text="Ready", bg=BG_PANEL, fg="#38BDF8", font=("Segoe UI", 9, "bold"))
        self.status_lbl.pack(side=tk.LEFT, padx=10)

        self.refresh_btn = tk.Button(
            hdr, text="🔄 تحديث من اللعبة الآن", command=self.live_refresh_from_game,
            bg="#2563EB", fg="white", font=("Segoe UI", 10, "bold"), relief=tk.FLAT, padx=14, pady=6, cursor="hand2",
        )
        self.refresh_btn.pack(side=tk.RIGHT, padx=(4, 14))

        self.nb = ttk.Notebook(self.root)
        self.nb.pack(fill=tk.BOTH, expand=True, padx=10, pady=(2, 10))

        self.tab_overview = tk.Frame(self.nb, bg=BG_DARK)
        self.nb.add(self.tab_overview, text="🏛️ الملخص")
        self._build_overview_tab()

        for elem in ELEMENTS_ORDER:
            th = ELEMENT_THEME[elem]
            frame = tk.Frame(self.nb, bg=BG_DARK)
            self.nb.add(frame, text=f"{th['icon']} {elem}")
            self.elem_views[elem] = self._build_element_tab(frame, elem)

    def _build_overview_tab(self) -> None:
        grid_wrap = tk.Frame(self.tab_overview, bg=BG_PANEL, highlightbackground=BORDER_SUBTLE, highlightthickness=1)
        grid_wrap.pack(fill=tk.X, padx=12, pady=(10, 8))

        tk.Label(
            grid_wrap, text="حالة العناصر الـ 10 — اضغط على أي مربع للدخول إلى تاب العنصر",
            bg=BG_PANEL, fg=GOLD, font=("Segoe UI", 10, "bold"), anchor="e",
        ).pack(fill=tk.X, padx=12, pady=(8, 4))

        self.ov_elem_grid = tk.Frame(grid_wrap, bg=BG_PANEL)
        self.ov_elem_grid.pack(fill=tk.X, padx=10, pady=(0, 8))

        pa_wrap = tk.Frame(self.tab_overview, bg=BG_PANEL, highlightbackground=BORDER_SUBTLE, highlightthickness=1)
        pa_wrap.pack(fill=tk.X, padx=12, pady=(0, 10))

        tk.Label(
            pa_wrap, text="عدّاد قدرات الوحوش العادية (800 وحش) — من اليمين للشمال",
            bg=BG_PANEL, fg=GOLD, font=("Segoe UI", 10, "bold"), anchor="e",
        ).pack(fill=tk.X, padx=14, pady=(8, 4))

        self.ov_pa_boxes = tk.Frame(pa_wrap, bg=BG_PANEL)
        self.ov_pa_boxes.pack(fill=tk.X, padx=10, pady=(0, 10))

    def _build_element_tab(self, parent: tk.Frame, elem: str) -> dict:
        th = ELEMENT_THEME[elem]

        # 1. Element Banner (Green when balanced, Red when unbalanced)
        banner = tk.Frame(parent, bg=BG_PANEL, highlightbackground=OK_FG, highlightthickness=2, pady=8)
        banner.pack(fill=tk.X, padx=10, pady=(8, 6))

        banner_title = tk.Label(
            banner, text=f"{th['icon']}  {elem.upper()} ({th['ar']})",
            bg=BG_PANEL, fg="#F8FAFC", font=("Segoe UI", 13, "bold"),
        )
        banner_title.pack(side=tk.LEFT, padx=14)

        overall_badge = tk.Label(banner, text="...", bg=OK_BG, fg=OK_FG, font=("Segoe UI", 10, "bold"), padx=12, pady=4)
        overall_badge.pack(side=tk.RIGHT, padx=14)

        # 2. 8 Verdict Boxes
        verdicts_frame = tk.Frame(parent, bg=BG_DARK)
        verdicts_frame.pack(fill=tk.X, padx=10, pady=(0, 6))

        # 3. Tier Boxes + Barrier Boxes
        boxes_panel = tk.Frame(parent, bg=BG_PANEL, highlightbackground=BORDER_SUBTLE, highlightthickness=1, padx=8, pady=8)
        boxes_panel.pack(fill=tk.X, padx=10, pady=(0, 6))

        tk.Label(boxes_panel, text="📦 مربعات التايرات (الوحوش والدروع) + توزيع قدرات الدروع:", bg=BG_PANEL, fg=GOLD, font=("Segoe UI", 9, "bold"), anchor="e").pack(fill=tk.X, pady=(0, 6))
        tier_boxes_row = tk.Frame(boxes_panel, bg=BG_PANEL)
        tier_boxes_row.pack(fill=tk.X)

        # 4. Element Cards Table
        tree_wrap = tk.Frame(parent, bg=BG_DARK)
        tree_wrap.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

        cols = ("id", "name_en", "name_ar", "cat", "tribe", "tier", "desc")
        tree = ttk.Treeview(tree_wrap, columns=cols, show="headings")
        for c, w, lbl in (
            ("id", 55, "ID"), ("name_en", 180, "Name (EN)"), ("name_ar", 170, "Name (AR)"),
            ("cat", 120, "الفئة"), ("tribe", 100, "العشيرة"), ("tier", 60, "التاير"), ("desc", 580, "الوصف"),
        ):
            tree.heading(c, text=lbl)
            tree.column(c, width=w, anchor="center" if c in ("id", "tier") else "w")

        vsb = ttk.Scrollbar(tree_wrap, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=vsb.set)
        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)

        return {
            "elem": elem,
            "banner": banner,
            "banner_title": banner_title,
            "overall_badge": overall_badge,
            "verdicts_frame": verdicts_frame,
            "tier_boxes_row": tier_boxes_row,
            "tree": tree,
        }

    def _restore_tab_from_args(self) -> None:
        if "--tab" in sys.argv:
            try:
                idx = int(sys.argv[sys.argv.index("--tab") + 1])
                if 0 <= idx < self.nb.index("end"):
                    self.nb.select(idx)
            except Exception:
                pass

    def _watch_code_changes(self) -> None:
        """Auto-reloads the app seamlessly whenever Card_Balance_Studio.py is edited on disk."""
        try:
            if os.path.isfile(self._code_path):
                cur_mtime = os.path.getmtime(self._code_path)
                if cur_mtime > self._code_mtime + 0.05:
                    py_compile.compile(self._code_path, doraise=True)
                    cur_tab = self.nb.index(self.nb.select())
                    launcher = os.path.join(DOCS_DIR, "Card_Balance_Studio.pyw")
                    target = launcher if os.path.isfile(launcher) else self._code_path
                    subprocess.Popen([sys.executable, target, "--tab", str(cur_tab)])
                    self.root.destroy()
                    return
        except Exception:
            pass
        self.root.after(900, self._watch_code_changes)

    # ---------------- LOAD & INSTANT REFRESH ----------------
    def load_studio_db(self) -> None:
        if not os.path.isfile(STUDIO_DB_JSON):
            self.db_data = build_studio_db_from_seed()
            with open(STUDIO_DB_JSON, "w", encoding="utf-8") as f:
                json.dump(self.db_data, f, ensure_ascii=False, indent=2)
        else:
            self.db_data = json.load(open(STUDIO_DB_JSON, "r", encoding="utf-8"))

        self.cards = sorted(self.db_data["cards"], key=lambda x: x["id"])
        self._refresh_all_views()
        self.status_lbl.config(text=f"مربوط بملف: Docs/card_balance_studio_db.json ({len(self.cards)} بطاقة)")

    def live_refresh_from_game(self) -> None:
        self.db_data = build_studio_db_from_seed()
        with open(STUDIO_DB_JSON, "w", encoding="utf-8") as f:
            json.dump(self.db_data, f, ensure_ascii=False, indent=2)
        self.load_studio_db()
        now_s = datetime.datetime.now().strftime("%H:%M:%S")
        self.status_lbl.config(text=f"تم التحديث من اللعبة ({now_s}) — كل المربعات والأحكام محدثة!")
        self.refresh_btn.config(text="✅ تم التحديث!", bg="#16A34A")
        self.root.after(1500, lambda: self.refresh_btn.config(text="🔄 تحديث من اللعبة الآن", bg="#2563EB"))

    def _refresh_all_views(self) -> None:
        self._refresh_overview_tab()
        for elem in ELEMENTS_ORDER:
            self._refresh_element_tab(elem)

    def _refresh_overview_tab(self) -> None:
        for w in self.ov_elem_grid.winfo_children():
            w.destroy()

        for idx, elem in enumerate(ELEMENTS_ORDER):
            r, c = divmod(idx, 5)
            th = ELEMENT_THEME[elem]
            el_cards = [x for x in self.cards if x.get("element") == elem and x.get("cardType") == 0]
            verdicts = evaluate_element_verdicts(el_cards)
            passed = sum(1 for _, ok, _ in verdicts if ok)
            all_ok = passed == len(verdicts)

            tab_idx = idx + 1
            tile_bg = "#092E26" if all_ok else "#3B1014"
            tile_fg = OK_FG if all_ok else FAIL_FG
            tile = tk.Frame(self.ov_elem_grid, bg=tile_bg, highlightbackground=tile_fg, highlightthickness=2, padx=8, pady=6, cursor="hand2")
            tile.grid(row=r, column=c, sticky="nsew", padx=5, pady=4)
            self.ov_elem_grid.grid_columnconfigure(c, weight=1)

            top = tk.Frame(tile, bg=tile_bg)
            top.pack(fill=tk.X)
            lbl_t = tk.Label(top, text=f"{th['icon']} {elem} ({th['ar']})", bg=tile_bg, fg=tile_fg, font=("Segoe UI", 10, "bold"))
            lbl_t.pack(side=tk.LEFT)

            badge = tk.Label(
                top,
                text=f"✅ {passed}/{len(verdicts)}" if all_ok else f"❌ {passed}/{len(verdicts)}",
                bg=OK_BG if all_ok else FAIL_BG, fg=tile_fg,
                font=("Segoe UI", 8, "bold"), padx=6, pady=1,
            )
            badge.pack(side=tk.RIGHT)

            reg_n = sum(1 for x in el_cards if classify_card(x) == "Regular Monster")
            bar_n = sum(1 for x in el_cards if classify_card(x) == "Barrier")
            evo_n = sum(1 for x in el_cards if classify_card(x) == "Evolving")
            sub = tk.Label(tile, text=f"وحوش: {reg_n}/80  |  دروع: {bar_n}/20  |  متطور: {evo_n}/3", bg=tile_bg, fg="#E2E8F0", font=("Segoe UI", 8, "bold"), anchor="e")
            sub.pack(fill=tk.X, pady=(4, 0))

            for widget in (tile, top, lbl_t, badge, sub):
                widget.bind("<Button-1>", lambda _e, ti=tab_idx: self.nb.select(ti))

        for w in self.ov_pa_boxes.winfo_children():
            w.destroy()

        reg_all = [x for x in self.cards if classify_card(x) == "Regular Monster"]
        pa_all = Counter(get_pa_label(x) for x in reg_all)
        ordered_boxes = [
            ("0P+0A", "بدون قدرات"),
            ("1P+0A", "1 باسف"),
            ("0P+1A", "1 سكيل"),
            ("2P+0A", "2 باسف"),
            ("0P+2A", "2 سكيل"),
            ("1P+1A", "1 باسف 1 سكيل"),
            ("2P+2A", "2 باسيف 2 سكيل"),
        ]
        for combo, title_ar in ordered_boxes:
            cnt = pa_all[combo]
            pct = (cnt * 100.0 / len(reg_all)) if reg_all else 0.0
            box = tk.Frame(self.ov_pa_boxes, bg="#0F172A", highlightbackground=BORDER_SUBTLE, highlightthickness=1, padx=8, pady=8)
            box.pack(side=tk.RIGHT, fill=tk.X, expand=True, padx=4)
            tk.Label(box, text=title_ar, bg="#0F172A", fg="#CBD5E1", font=("Segoe UI", 9, "bold")).pack()
            tk.Label(box, text=str(cnt), bg="#0F172A", fg="#F8FAFC", font=("Segoe UI", 14, "bold")).pack(pady=(2, 0))
            tk.Label(box, text=f"{pct:.1f}%", bg="#0F172A", fg="#38BDF8", font=("Segoe UI", 8, "bold")).pack()

    def _refresh_element_tab(self, elem: str) -> None:
        v = self.elem_views[elem]
        el_cards = [c for c in self.cards if c.get("element") == elem and c.get("cardType") == 0]
        reg = [c for c in el_cards if classify_card(c) == "Regular Monster"]
        bar = [c for c in el_cards if classify_card(c) == "Barrier"]

        verdicts = evaluate_element_verdicts(el_cards)
        passed = sum(1 for _, ok, _ in verdicts if ok)
        all_ok = passed == len(verdicts)

        ban_bg = "#092E26" if all_ok else "#3B1014"
        ban_fg = OK_FG if all_ok else FAIL_FG
        v["banner"].config(bg=ban_bg, highlightbackground=ban_fg)
        v["banner_title"].config(bg=ban_bg, fg=ban_fg)
        v["overall_badge"].config(
            text=f"✅ OK ({passed}/{len(verdicts)})" if all_ok else f"❌ ({passed}/{len(verdicts)})",
            bg=OK_BG if all_ok else FAIL_BG,
            fg=OK_FG if all_ok else FAIL_FG,
        )

        # 8 Verdict Boxes
        vf = v["verdicts_frame"]
        for w in vf.winfo_children():
            w.destroy()
        for i, (title, ok, detail) in enumerate(verdicts):
            r, c = divmod(i, 4)
            bg_c = "#092E26" if ok else "#3B1014"
            bd_c = OK_FG if ok else FAIL_FG
            box = tk.Frame(vf, bg=bg_c, highlightbackground=bd_c, highlightthickness=1, padx=10, pady=6)
            box.grid(row=r, column=c, sticky="nsew", padx=3, pady=3)
            vf.grid_columnconfigure(c, weight=1)

            top = tk.Frame(box, bg=bg_c)
            top.pack(fill=tk.X)
            tk.Label(top, text="✅ OK" if ok else "❌ FAIL", bg=OK_BG if ok else FAIL_BG, fg=OK_FG if ok else FAIL_FG, font=("Segoe UI", 8, "bold"), padx=6, pady=1).pack(side=tk.LEFT)
            tk.Label(top, text=detail, bg=bg_c, fg="#F8FAFC", font=("Segoe UI", 9, "bold")).pack(side=tk.RIGHT)
            tk.Label(box, text=title, bg=bg_c, fg="#E2E8F0", font=("Segoe UI", 9, "bold"), anchor="e").pack(fill=tk.X, pady=(4, 0))

        # 7 Tier Boxes + 4 Barrier Boxes
        tr_row = v["tier_boxes_row"]
        for w in tr_row.winfo_children():
            w.destroy()

        rt = Counter(int(c.get("tier_num", 0)) for c in reg)
        bt = Counter(int(c.get("tier_num", 0)) for c in bar)
        for t in range(1, 8):
            m_ok = rt[t] == LOCKED_MONSTER_QUOTA[t]
            b_ok = bt[t] == LOCKED_BARRIER_QUOTA[t]
            both_ok = m_ok and b_ok
            bg_b = "#112826" if both_ok else "#361419"
            bd_b = OK_FG if both_ok else FAIL_FG
            tbox = tk.Frame(tr_row, bg=bg_b, highlightbackground=bd_b, highlightthickness=1, padx=6, pady=6)
            tbox.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=3)
            tk.Label(tbox, text=f"تاير {t}", bg=bg_b, fg=GOLD, font=("Segoe UI", 10, "bold")).pack()
            tk.Label(tbox, text=f"وحوش: {rt[t]}/{LOCKED_MONSTER_QUOTA[t]} {'✅' if m_ok else '❌'}", bg=bg_b, fg=OK_FG if m_ok else FAIL_FG, font=("Segoe UI", 8, "bold")).pack()
            tk.Label(tbox, text=f"دروع: {bt[t]}/{LOCKED_BARRIER_QUOTA[t]} {'✅' if b_ok else '❌'}", bg=bg_b, fg=OK_FG if b_ok else FAIL_FG, font=("Segoe UI", 8)).pack()

        bp = Counter(get_pa_label(c) for c in bar)
        for lbl_ar, actual, target in (
            ("درع صافي", bp["0P+0A"], 1),
            ("درع 1 باسف", bp["1P+0A"], 14),
            ("درع 2 باسف", bp["2P+0A"], 2),
            ("درع A/B", bp["1P+AB"], 3),
        ):
            ok = actual == target
            bg_b = "#092E26" if ok else "#3B1014"
            bd_b = OK_FG if ok else FAIL_FG
            bbox = tk.Frame(tr_row, bg=bg_b, highlightbackground=bd_b, highlightthickness=1, padx=6, pady=6)
            bbox.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=3)
            tk.Label(bbox, text=lbl_ar, bg=bg_b, fg="#CBD5E1", font=("Segoe UI", 8, "bold")).pack()
            tk.Label(bbox, text=f"{actual} / {target}", bg=bg_b, fg=OK_FG if ok else FAIL_FG, font=("Segoe UI", 10, "bold")).pack()
            tk.Label(bbox, text="✅" if ok else "❌", bg=bg_b, fg=OK_FG if ok else FAIL_FG, font=("Segoe UI", 8)).pack()

        # Tab badge
        tab_idx = ELEMENTS_ORDER.index(elem) + 1
        th = ELEMENT_THEME[elem]
        self.nb.tab(tab_idx, text=f"{th['icon']} {elem} {'✅' if all_ok else '❌'}")

        # Element Cards Table
        tree = v["tree"]
        tree.delete(*tree.get_children())
        for c in el_cards:
            desc_short = (c.get("description_en") or "").replace("\n", " ")[:130]
            tree.insert("", tk.END, values=(
                c["id"], c.get("name_en", ""), c.get("name_ar", ""),
                classify_card(c), c.get("tribe", ""), f"T{c.get('tier_num', 0)}", desc_short,
            ))


def main() -> None:
    root = tk.Tk()
    CardBalanceStudioApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
