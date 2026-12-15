#!/usr/bin/env python3
"""
Card Balance & Distribution Studio (Standalone Desktop App)
Location: d:\\deck game\\Docs\\Card_Balance_Studio.py

Uses its OWN independent JSON database in Docs:
  d:\\deck game\\Docs\\card_balance_studio_db.json

NEVER modifies UnityGame or Arena_Lab_V2 game files!
(Can optionally seed/refresh its independent DB by reading the game files read-only.)
"""
import datetime
import json
import os
import shutil
import tkinter as tk
from collections import Counter, defaultdict
from tkinter import filedialog, messagebox, scrolledtext, ttk

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill

ROOT = r"d:\deck game"
DOCS_DIR = os.path.join(ROOT, "Docs")
STUDIO_DB_JSON = os.path.join(DOCS_DIR, "card_balance_studio_db.json")
BACKUP_DIR = os.path.join(DOCS_DIR, "Card_Balance_Backups")

# Read-only seed sources (only read when initializing or explicitly importing into Studio DB)
SEED_EN_JSON = os.path.join(ROOT, "UnityGame", "Assets", "Resources", "cards_10000.json")
SEED_AR_JSON = os.path.join(ROOT, "UnityGame", "Assets", "Resources", "Data", "cards_ar.json")

LOCKED_MONSTER_QUOTA = {1: 13, 2: 18, 3: 18, 4: 13, 5: 9, 6: 5, 7: 4}
LOCKED_BARRIER_QUOTA = {1: 4, 2: 4, 3: 4, 4: 3, 5: 3, 6: 1, 7: 1}
PA_COMBOS = ["0P+0A", "0P+1A", "0P+2A", "1P+0A", "1P+1A", "1P+2A", "2P+0A", "2P+1A", "2P+2A", "1P+AB", "0P+AB"]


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


def build_studio_db_from_seed() -> dict:
    """Reads game JSONs strictly read-only to create the independent Studio JSON schema."""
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
            "role": c.get("role", ""),
            "tier_num": int(c.get("tier_num", 0) or 0),
            "cost": int(c.get("cost", 0) or 0),
            "atk": int(c.get("atk", 0) or 0),
            "def": int(c.get("def", 0) or 0),
            "is_barrier": bool(c.get("is_barrier", False)),
            "is_evolving": bool(c.get("is_evolving", False) or cid >= 1471),
            "evo_cond": c.get("evo_cond", "") or "",
            "passives": list(c.get("passives") or []),
            "active_skills": list(c.get("active_skills") or []),
            "description_en": c.get("description", "") or "",
            "description_ar": ar.get("desc", "") or "",
            "v2_ops": ops_obj,
            "v2_ops_json": json.dumps(ops_obj, ensure_ascii=False),
            "p_score": c.get("p_score"),
            "a_score": c.get("a_score"),
            "win_rate": c.get("win_rate"),
            "studio_notes": "",
        })

    return {
        "schema": "card_balance_studio_db_v1",
        "created_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "updated_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "total_cards": len(studio_cards),
        "cards": studio_cards,
    }


class CardBalanceStudioApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Card Balance & Distribution Studio — Independent Docs JSON")
        self.root.geometry("1420x880")
        self.root.configure(bg="#0F172A")

        self.db_data: dict = {}
        self.cards: list[dict] = []
        self.by_id: dict[int, dict] = {}
        self.dirty_ids: set[int] = set()
        self.selected_id: int | None = None

        self._setup_styles()
        self._build_ui()
        self.load_studio_db()

    def _setup_styles(self) -> None:
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TNotebook", background="#0F172A", borderwidth=0)
        style.configure("TNotebook.Tab", background="#1E293B", foreground="#CBD5E1", padding=(14, 7), font=("Segoe UI", 10, "bold"))
        style.map("TNotebook.Tab", background=[("selected", "#2563EB")], foreground=[("selected", "#FFFFFF")])
        style.configure("Treeview", background="#111827", foreground="#F1F5F9", fieldbackground="#111827", rowheight=24, font=("Segoe UI", 9))
        style.configure("Treeview.Heading", background="#1E293B", foreground="#FDE68A", font=("Segoe UI", 9, "bold"))
        style.map("Treeview", background=[("selected", "#1D4ED8")])

    def _build_ui(self) -> None:
        hdr = tk.Frame(self.root, bg="#1E293B", height=54)
        hdr.pack(fill=tk.X, padx=10, pady=(10, 6))
        hdr.pack_propagate(False)

        tk.Label(
            hdr, text="Card Balance Studio (Independent DB)", bg="#1E293B", fg="#FDE68A",
            font=("Segoe UI", 13, "bold"),
        ).pack(side=tk.LEFT, padx=14)

        self.status_lbl = tk.Label(hdr, text="Loading...", bg="#1E293B", fg="#38BDF8", font=("Segoe UI", 9, "bold"))
        self.status_lbl.pack(side=tk.LEFT, padx=12)

        tk.Button(
            hdr, text="Export Excel", command=self.export_excel_report,
            bg="#0F766E", fg="white", font=("Segoe UI", 9, "bold"), relief=tk.FLAT, padx=10, pady=6, cursor="hand2",
        ).pack(side=tk.RIGHT, padx=(4, 12))

        self.save_btn = tk.Button(
            hdr, text="Save Studio JSON (0)", command=self.save_studio_db,
            bg="#16A34A", fg="white", font=("Segoe UI", 9, "bold"), relief=tk.FLAT, padx=10, pady=6, cursor="hand2",
        )
        self.save_btn.pack(side=tk.RIGHT, padx=4)

        tk.Button(
            hdr, text="Re-Seed from Game (Read-Only)", command=self.reseed_from_game,
            bg="#B45309", fg="white", font=("Segoe UI", 9, "bold"), relief=tk.FLAT, padx=10, pady=6, cursor="hand2",
        ).pack(side=tk.RIGHT, padx=4)

        tk.Button(
            hdr, text="Reload Studio JSON", command=self.load_studio_db,
            bg="#334155", fg="white", font=("Segoe UI", 9, "bold"), relief=tk.FLAT, padx=10, pady=6, cursor="hand2",
        ).pack(side=tk.RIGHT, padx=4)

        self.nb = ttk.Notebook(self.root)
        self.nb.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

        self.tab_dash = tk.Frame(self.nb, bg="#0F172A")
        self.tab_pa = tk.Frame(self.nb, bg="#0F172A")
        self.tab_abilities = tk.Frame(self.nb, bg="#0F172A")
        self.tab_editor = tk.Frame(self.nb, bg="#0F172A")

        self.nb.add(self.tab_dash, text="1. Overview & Quota Audit")
        self.nb.add(self.tab_pa, text="2. P+A & Stat Distributions")
        self.nb.add(self.tab_abilities, text="3. Passives & Actives Frequency")
        self.nb.add(self.tab_editor, text="4. Card Explorer & Studio Editor")

        self._build_dash_tab()
        self._build_pa_tab()
        self._build_abilities_tab()
        self._build_editor_tab()

    # ---------------- TAB 1: OVERVIEW & QUOTA AUDIT ----------------
    def _build_dash_tab(self) -> None:
        self.dash_cards_frame = tk.Frame(self.tab_dash, bg="#0F172A")
        self.dash_cards_frame.pack(fill=tk.X, padx=10, pady=10)

        self.dash_text = scrolledtext.ScrolledText(
            self.tab_dash, bg="#111827", fg="#E2E8F0", font=("Consolas", 10),
            relief=tk.FLAT, padx=12, pady=10,
        )
        self.dash_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

    # ---------------- TAB 2: P+A & STAT DISTRIBUTIONS ----------------
    def _build_pa_tab(self) -> None:
        ctrl = tk.Frame(self.tab_pa, bg="#1E293B", pady=8)
        ctrl.pack(fill=tk.X, padx=10, pady=(10, 6))

        tk.Label(ctrl, text="Group By:", bg="#1E293B", fg="#F8FAFC", font=("Segoe UI", 10, "bold")).pack(side=tk.LEFT, padx=(12, 6))
        self.pa_group_var = tk.StringVar(value="Element (Regular 800)")
        cb = ttk.Combobox(
            ctrl, textvariable=self.pa_group_var, state="readonly", width=30,
            values=[
                "Element (Regular 800)",
                "Tribe (Regular 800)",
                "Tier (Regular 800)",
                "Playstyle (Regular 800)",
                "Element (Barriers 200)",
                "Tier (Barriers 200)",
                "Tier Stats & WinRate (Regular 800)",
            ],
        )
        cb.pack(side=tk.LEFT, padx=6)
        cb.bind("<<ComboboxSelected>>", lambda _e: self._refresh_pa_tab())

        self.pa_tree = ttk.Treeview(self.tab_pa, show="headings")
        vsb = ttk.Scrollbar(self.tab_pa, orient="vertical", command=self.pa_tree.yview)
        self.pa_tree.configure(yscrollcommand=vsb.set)
        self.pa_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(10, 0), pady=(0, 10))
        vsb.pack(side=tk.RIGHT, fill=tk.Y, padx=(0, 10), pady=(0, 10))

    # ---------------- TAB 3: PASSIVES & ACTIVES FREQUENCY ----------------
    def _build_abilities_tab(self) -> None:
        ctrl = tk.Frame(self.tab_abilities, bg="#1E293B", pady=8)
        ctrl.pack(fill=tk.X, padx=10, pady=(10, 6))

        tk.Label(ctrl, text="Scope:", bg="#1E293B", fg="#F8FAFC", font=("Segoe UI", 10, "bold")).pack(side=tk.LEFT, padx=(12, 6))
        self.ab_scope_var = tk.StringVar(value="Regular Monsters — Passives")
        cb = ttk.Combobox(
            ctrl, textvariable=self.ab_scope_var, state="readonly", width=34,
            values=[
                "Regular Monsters — Passives",
                "Regular Monsters — Actives",
                "Barriers — Passives",
                "Barriers — Stances (A/B)",
                "Spells — Kinds",
                "Evolving — Evo Conditions",
            ],
        )
        cb.pack(side=tk.LEFT, padx=6)
        cb.bind("<<ComboboxSelected>>", lambda _e: self._refresh_abilities_tab())

        tk.Label(ctrl, text="(Double-click any row to filter those cards in Editor)", bg="#1E293B", fg="#94A3B8", font=("Segoe UI", 9)).pack(side=tk.LEFT, padx=12)

        cols = ("kind", "count", "pct", "elements", "tiers", "sample_ids")
        self.ab_tree = ttk.Treeview(self.tab_abilities, columns=cols, show="headings")
        for c, w, lbl in (
            ("kind", 210, "Ability Kind"),
            ("count", 80, "Count"),
            ("pct", 80, "%"),
            ("elements", 340, "Elements Distribution"),
            ("tiers", 260, "Tiers Distribution"),
            ("sample_ids", 320, "Sample Card IDs"),
        ):
            self.ab_tree.heading(c, text=lbl)
            self.ab_tree.column(c, width=w, anchor="w" if c not in ("count", "pct") else "center")

        vsb = ttk.Scrollbar(self.tab_abilities, orient="vertical", command=self.ab_tree.yview)
        self.ab_tree.configure(yscrollcommand=vsb.set)
        self.ab_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(10, 0), pady=(0, 10))
        vsb.pack(side=tk.RIGHT, fill=tk.Y, padx=(0, 10), pady=(0, 10))
        self.ab_tree.bind("<Double-1>", self._on_ability_double_click)

    # ---------------- TAB 4: EXPLORER & STUDIO EDITOR ----------------
    def _build_editor_tab(self) -> None:
        flt = tk.Frame(self.tab_editor, bg="#1E293B", pady=8)
        flt.pack(fill=tk.X, padx=10, pady=(10, 6))

        self.f_type = tk.StringVar(value="All")
        self.f_elem = tk.StringVar(value="All")
        self.f_tribe = tk.StringVar(value="All")
        self.f_tier = tk.StringVar(value="All")
        self.f_pa = tk.StringVar(value="All")
        self.f_search = tk.StringVar(value="")

        def add_combo(label, var, width):
            tk.Label(flt, text=label, bg="#1E293B", fg="#CBD5E1", font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT, padx=(8, 3))
            c = ttk.Combobox(flt, textvariable=var, state="readonly", width=width)
            c.pack(side=tk.LEFT, padx=(0, 4))
            c.bind("<<ComboboxSelected>>", lambda _e: self._apply_editor_filters())
            return c

        self.cb_type = add_combo("Type:", self.f_type, 14)
        self.cb_elem = add_combo("Elem:", self.f_elem, 10)
        self.cb_tribe = add_combo("Tribe:", self.f_tribe, 11)
        self.cb_tier = add_combo("Tier:", self.f_tier, 6)
        self.cb_pa = add_combo("P+A:", self.f_pa, 9)

        tk.Label(flt, text="Search:", bg="#1E293B", fg="#CBD5E1", font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT, padx=(10, 4))
        ent = tk.Entry(flt, textvariable=self.f_search, bg="#0F172A", fg="#F8FAFC", insertbackground="white", width=24)
        ent.pack(side=tk.LEFT, padx=4)
        ent.bind("<KeyRelease>", lambda _e: self._apply_editor_filters())

        self.ed_count_lbl = tk.Label(flt, text="0 cards", bg="#1E293B", fg="#38BDF8", font=("Segoe UI", 9, "bold"))
        self.ed_count_lbl.pack(side=tk.RIGHT, padx=12)

        body = tk.Frame(self.tab_editor, bg="#0F172A")
        body.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

        left = tk.Frame(body, bg="#0F172A")
        left.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        cols = ("id", "name_en", "name_ar", "ctype", "elem", "tribe", "tier", "atk", "def", "pa", "wr")
        self.card_tree = ttk.Treeview(left, columns=cols, show="headings")
        col_defs = [
            ("id", 52, "ID"), ("name_en", 170, "Name (EN)"), ("name_ar", 155, "Name (AR)"),
            ("ctype", 105, "Type"), ("elem", 70, "Elem"), ("tribe", 82, "Tribe"),
            ("tier", 45, "Tier"), ("atk", 48, "ATK"), ("def", 48, "DEF"),
            ("pa", 65, "P+A"), ("wr", 56, "Win%"),
        ]
        for c, w, lbl in col_defs:
            self.card_tree.heading(c, text=lbl, command=lambda col=c: self._sort_tree(col, False))
            self.card_tree.column(c, width=w, anchor="center" if c in ("id", "tier", "atk", "def", "pa", "wr") else "w")

        vsb = ttk.Scrollbar(left, orient="vertical", command=self.card_tree.yview)
        self.card_tree.configure(yscrollcommand=vsb.set)
        self.card_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)
        self.card_tree.bind("<<TreeviewSelect>>", self._on_card_select)

        right = tk.Frame(body, width=440, bg="#1E293B", padx=12, pady=10)
        right.pack(side=tk.RIGHT, fill=tk.Y, padx=(10, 0))
        right.pack_propagate(False)

        self.ed_title_lbl = tk.Label(right, text="Select a card to inspect / edit", bg="#1E293B", fg="#FDE68A", font=("Segoe UI", 11, "bold"), anchor="w")
        self.ed_title_lbl.pack(fill=tk.X, pady=(0, 4))

        self.ed_lock_lbl = tk.Label(right, text="Studio DB: Docs/card_balance_studio_db.json", bg="#1E293B", fg="#94A3B8", font=("Segoe UI", 8), anchor="w")
        self.ed_lock_lbl.pack(fill=tk.X, pady=(0, 6))

        def row_entry(parent, label, var, readonly=False):
            f = tk.Frame(parent, bg="#1E293B")
            f.pack(fill=tk.X, pady=3)
            tk.Label(f, text=label, width=13, anchor="w", bg="#1E293B", fg="#CBD5E1", font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT)
            e = tk.Entry(f, textvariable=var, bg="#0F172A" if not readonly else "#334155", fg="#F8FAFC", insertbackground="white",
                         state="readonly" if readonly else "normal")
            e.pack(side=tk.LEFT, fill=tk.X, expand=True)
            return e

        self.v_name_en = tk.StringVar()
        self.v_name_ar = tk.StringVar()
        self.v_cost = tk.StringVar()
        self.v_atk = tk.StringVar()
        self.v_def = tk.StringVar()
        self.v_notes = tk.StringVar()

        row_entry(right, "Name (EN):", self.v_name_en)
        row_entry(right, "Name (AR):", self.v_name_ar)
        row_entry(right, "Studio Notes:", self.v_notes)

        num_row = tk.Frame(right, bg="#1E293B")
        num_row.pack(fill=tk.X, pady=4)
        for lbl, var, ro in (("Mana (Lock):", self.v_cost, True), ("ATK:", self.v_atk, False), ("DEF:", self.v_def, False)):
            tk.Label(num_row, text=lbl, bg="#1E293B", fg="#CBD5E1", font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT, padx=(0, 4))
            tk.Entry(num_row, textvariable=var, width=6, bg="#334155" if ro else "#0F172A", fg="#F8FAFC",
                     insertbackground="white", state="readonly" if ro else "normal").pack(side=tk.LEFT, padx=(0, 10))

        tk.Label(right, text="Description (EN):", bg="#1E293B", fg="#CBD5E1", font=("Segoe UI", 9, "bold"), anchor="w").pack(fill=tk.X, pady=(5, 2))
        self.ed_desc_en = scrolledtext.ScrolledText(right, height=4, bg="#0F172A", fg="#F8FAFC", insertbackground="white", font=("Segoe UI", 9))
        self.ed_desc_en.pack(fill=tk.X)

        tk.Label(right, text="Description (AR):", bg="#1E293B", fg="#CBD5E1", font=("Segoe UI", 9, "bold"), anchor="w").pack(fill=tk.X, pady=(5, 2))
        self.ed_desc_ar = scrolledtext.ScrolledText(right, height=4, bg="#0F172A", fg="#F8FAFC", insertbackground="white", font=("Segoe UI", 9))
        self.ed_desc_ar.pack(fill=tk.X)

        tk.Label(right, text="v2_ops (Studio JSON):", bg="#1E293B", fg="#38BDF8", font=("Segoe UI", 9, "bold"), anchor="w").pack(fill=tk.X, pady=(5, 2))
        self.ed_ops = scrolledtext.ScrolledText(right, height=6, bg="#0F172A", fg="#A5F3FC", insertbackground="white", font=("Consolas", 9))
        self.ed_ops.pack(fill=tk.BOTH, expand=True)

        tk.Button(
            right, text="Apply Edit to Memory", command=self.apply_card_edit,
            bg="#2563EB", fg="white", font=("Segoe UI", 10, "bold"), relief=tk.FLAT, pady=7, cursor="hand2",
        ).pack(fill=tk.X, pady=(8, 0))

    # ---------------- STUDIO DB LOAD / SEED / SAVE ----------------
    def load_studio_db(self) -> None:
        if not os.path.isfile(STUDIO_DB_JSON):
            self.db_data = build_studio_db_from_seed()
            with open(STUDIO_DB_JSON, "w", encoding="utf-8") as f:
                json.dump(self.db_data, f, ensure_ascii=False, indent=2)
        else:
            self.db_data = json.load(open(STUDIO_DB_JSON, "r", encoding="utf-8"))

        self.cards = sorted(self.db_data["cards"], key=lambda x: x["id"])
        self.by_id = {c["id"]: c for c in self.cards}
        self.dirty_ids.clear()
        self._update_save_btn()

        self._populate_filter_combos()
        self._refresh_dash_tab()
        self._refresh_pa_tab()
        self._refresh_abilities_tab()
        self._apply_editor_filters()
        self.status_lbl.config(text=f"Loaded {len(self.cards)} cards -> Docs/card_balance_studio_db.json (Game files untouched)")

    def reseed_from_game(self) -> None:
        if not messagebox.askyesno(
            "Re-Seed Studio DB?",
            "This reads the game files (read-only) and overwrites Docs/card_balance_studio_db.json.\nA backup will be saved first. Continue?",
        ):
            return
        if os.path.isfile(STUDIO_DB_JSON):
            os.makedirs(BACKUP_DIR, exist_ok=True)
            stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            shutil.copy2(STUDIO_DB_JSON, os.path.join(BACKUP_DIR, f"{stamp}_card_balance_studio_db.json"))
        self.db_data = build_studio_db_from_seed()
        with open(STUDIO_DB_JSON, "w", encoding="utf-8") as f:
            json.dump(self.db_data, f, ensure_ascii=False, indent=2)
        self.load_studio_db()

    def _update_save_btn(self) -> None:
        n = len(self.dirty_ids)
        self.save_btn.config(text=f"Save Studio JSON ({n})", bg="#DC2626" if n > 0 else "#16A34A")

    def save_studio_db(self) -> None:
        if not self.dirty_ids:
            messagebox.showinfo("No Changes", "No pending edits in memory.")
            return
        os.makedirs(BACKUP_DIR, exist_ok=True)
        stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        if os.path.isfile(STUDIO_DB_JSON):
            shutil.copy2(STUDIO_DB_JSON, os.path.join(BACKUP_DIR, f"{stamp}_card_balance_studio_db.json"))

        self.db_data["updated_at"] = datetime.datetime.now().isoformat(timespec="seconds")
        with open(STUDIO_DB_JSON, "w", encoding="utf-8") as f:
            json.dump(self.db_data, f, ensure_ascii=False, indent=2)

        saved_n = len(self.dirty_ids)
        self.dirty_ids.clear()
        self._update_save_btn()
        messagebox.showinfo("Saved!", f"Saved {saved_n} card(s) to:\n{STUDIO_DB_JSON}\n(Game files untouched!)")

    # ---------------- REFRESH VIEWS ----------------
    def _refresh_dash_tab(self) -> None:
        for w in self.dash_cards_frame.winfo_children():
            w.destroy()

        counts = Counter(classify_card(c) for c in self.cards)
        summary_items = [
            ("Total Cards", len(self.cards), "#1D4ED8"),
            ("Regular Monsters", counts["Regular Monster"], "#0F766E"),
            ("Barriers", counts["Barrier"], "#475569"),
            ("Evolving", counts["Evolving"], "#7C3AED"),
            ("Spells", counts["Spell"], "#B45309"),
            ("Covenants", counts["Covenant"], "#991B1B"),
            ("Leaders", counts["Leader"], "#0369A1"),
            ("Environments", counts["Environment"], "#15803D"),
        ]
        for lbl, val, col in summary_items:
            box = tk.Frame(self.dash_cards_frame, bg=col, padx=14, pady=8)
            box.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=4)
            tk.Label(box, text=str(val), bg=col, fg="#FFFFFF", font=("Segoe UI", 16, "bold")).pack()
            tk.Label(box, text=lbl, bg=col, fg="#E2E8F0", font=("Segoe UI", 8, "bold")).pack()

        lines = []
        reg = [c for c in self.cards if classify_card(c) == "Regular Monster"]
        bar = [c for c in self.cards if classify_card(c) == "Barrier"]
        ab_total = sum(1 for c in self.cards if c.get("cardType") == 0 and "arm_stance" in str(c.get("v2_ops_json") or ""))

        lines.append("=== 1. LOCKED MONSTER QUOTA AUDIT (800 Regular: T1=13, T2=18, T3=18, T4=13, T5=9, T6=5, T7=4) ===")
        quota_ok = True
        for dim_name, dim_key in (("ELEMENT", "element"), ("TRIBE", "tribe")):
            lines.append(f"\n[{dim_name} x TIER]")
            lines.append(f"{dim_name:12s} | Total |  T1  |  T2  |  T3  |  T4  |  T5  |  T6  |  T7  | Status")
            lines.append("-" * 78)
            for grp_val in sorted({c[dim_key] for c in reg}):
                grp = [c for c in reg if c[dim_key] == grp_val]
                tc = Counter(int(c.get("tier_num", 0)) for c in grp)
                ok = all(tc[t] == LOCKED_MONSTER_QUOTA[t] for t in range(1, 8))
                if not ok:
                    quota_ok = False
                row = f"{grp_val:12s} | {len(grp):5d} | " + " | ".join(f"{tc[t]:4d}" for t in range(1, 8)) + f" | {'OK' if ok else 'MISMATCH!'}"
                lines.append(row)

        lines.append("\n=== 2. BARRIER QUOTA AUDIT (200 Barriers: T1=4, T2=4, T3=4, T4=3, T5=3, T6=1, T7=1) ===")
        lines.append(f"{'ELEMENT':12s} | Total |  T1  |  T2  |  T3  |  T4  |  T5  |  T6  |  T7  | 0P+0A | 1P+0A | 2P+0A | 1P+AB | Status")
        lines.append("-" * 108)
        for elem in sorted({c["element"] for c in bar}):
            grp = [c for c in bar if c["element"] == elem]
            tc = Counter(int(c.get("tier_num", 0)) for c in grp)
            pc = Counter(get_pa_label(c) for c in grp)
            ok = all(tc[t] == LOCKED_BARRIER_QUOTA[t] for t in range(1, 8)) and pc["0P+0A"] == 1 and pc["1P+0A"] == 14 and pc["2P+0A"] == 2 and pc["1P+AB"] == 3
            lines.append(
                f"{elem:12s} | {len(grp):5d} | "
                + " | ".join(f"{tc[t]:4d}" for t in range(1, 8))
                + f" | {pc['0P+0A']:5d} | {pc['1P+0A']:5d} | {pc['2P+0A']:5d} | {pc['1P+AB']:5d} | {'OK' if ok else 'CHECK'}"
            )

        lines.append(f"\n=== 3. SPECIAL MECHANICS SUMMARY ===")
        lines.append(f"  * Hidden Stance (A/B) Total : {ab_total} / 100")
        lines.append(f"  * Evolving Monsters (S1-S3) : {counts['Evolving']} / 30")
        lines.append(f"  * Regular Monster Quotas    : {'100% LOCKED & VALID' if quota_ok else 'WARNING: QUOTA MISMATCH'}")

        self.dash_text.config(state="normal")
        self.dash_text.delete("1.0", tk.END)
        self.dash_text.insert("1.0", "\n".join(lines))
        self.dash_text.config(state="disabled")

    def _refresh_pa_tab(self) -> None:
        mode = self.pa_group_var.get()
        self.pa_tree.delete(*self.pa_tree.get_children())

        reg = [c for c in self.cards if classify_card(c) == "Regular Monster"]
        bar = [c for c in self.cards if classify_card(c) == "Barrier"]

        if mode == "Tier Stats & WinRate (Regular 800)":
            cols = ("tier", "count", "avg_atk", "min_atk", "max_atk", "avg_def", "min_def", "max_def", "avg_ps", "avg_as", "avg_wr")
            self.pa_tree["columns"] = cols
            for c, lbl, w in (
                ("tier", "Tier", 70), ("count", "Count", 70), ("avg_atk", "Avg ATK", 90), ("min_atk", "Min ATK", 80),
                ("max_atk", "Max ATK", 80), ("avg_def", "Avg DEF", 90), ("min_def", "Min DEF", 80), ("max_def", "Max DEF", 80),
                ("avg_ps", "Avg P-Score", 95), ("avg_as", "Avg A-Score", 95), ("avg_wr", "Avg Win%", 90),
            ):
                self.pa_tree.heading(c, text=lbl)
                self.pa_tree.column(c, width=w, anchor="center")

            for t in range(1, 8):
                grp = [c for c in reg if int(c.get("tier_num", 0)) == t]
                atks = [c["atk"] for c in grp]
                defs = [c["def"] for c in grp]
                ps = [c.get("p_score") or 0 for c in grp]
                asc = [c.get("a_score") or 0 for c in grp]
                wrs = [c.get("win_rate") for c in grp if c.get("win_rate") is not None]
                self.pa_tree.insert("", tk.END, values=(
                    f"T{t}", len(grp),
                    f"{sum(atks)/len(grp):.1f}", min(atks), max(atks),
                    f"{sum(defs)/len(grp):.1f}", min(defs), max(defs),
                    f"{sum(ps)/len(grp):.1f}", f"{sum(asc)/len(grp):.1f}",
                    f"{sum(wrs)/len(wrs):.1f}%" if wrs else "-",
                ))
            return

        if "Barriers" in mode:
            src = bar
            combos = ["0P+0A", "1P+0A", "2P+0A", "1P+AB", "0P+AB"]
            key_fn = (lambda c: c["element"]) if "Element" in mode else (lambda c: f"T{c['tier_num']}")
        else:
            src = reg
            combos = ["0P+0A", "0P+1A", "0P+2A", "1P+0A", "1P+1A", "1P+2A", "2P+0A", "2P+1A", "2P+2A"]
            if "Element" in mode:
                key_fn = lambda c: c["element"]
            elif "Tribe" in mode:
                key_fn = lambda c: c["tribe"]
            elif "Playstyle" in mode:
                key_fn = lambda c: c.get("playstyle", "")
            else:
                key_fn = lambda c: f"T{c['tier_num']}"

        cols = ["group", "total"] + combos + ["avg_atk", "avg_def"]
        self.pa_tree["columns"] = cols
        self.pa_tree.heading("group", text="Group")
        self.pa_tree.column("group", width=130, anchor="w")
        self.pa_tree.heading("total", text="Total")
        self.pa_tree.column("total", width=65, anchor="center")
        for cb in combos:
            self.pa_tree.heading(cb, text=cb)
            self.pa_tree.column(cb, width=72, anchor="center")
        self.pa_tree.heading("avg_atk", text="Avg ATK")
        self.pa_tree.column("avg_atk", width=80, anchor="center")
        self.pa_tree.heading("avg_def", text="Avg DEF")
        self.pa_tree.column("avg_def", width=80, anchor="center")

        groups = defaultdict(list)
        for c in src:
            groups[key_fn(c)].append(c)

        for gname in sorted(groups.keys()):
            grp = groups[gname]
            cnt = Counter(get_pa_label(c) for c in grp)
            avg_a = sum(c["atk"] for c in grp) / len(grp)
            avg_d = sum(c["def"] for c in grp) / len(grp)
            vals = [gname, len(grp)] + [cnt[cb] for cb in combos] + [f"{avg_a:.1f}", f"{avg_d:.1f}"]
            self.pa_tree.insert("", tk.END, values=vals)

    def _refresh_abilities_tab(self) -> None:
        self.ab_tree.delete(*self.ab_tree.get_children())
        scope = self.ab_scope_var.get()

        kind_cards = defaultdict(list)
        total_occ = 0

        if scope == "Regular Monsters — Passives":
            src = [c for c in self.cards if classify_card(c) == "Regular Monster"]
            for c in src:
                for p in c.get("v2_ops", {}).get("passives") or []:
                    kind_cards[p.get("kind", "?")].append(c)
                    total_occ += 1
        elif scope == "Regular Monsters — Actives":
            src = [c for c in self.cards if classify_card(c) == "Regular Monster"]
            for c in src:
                for a in c.get("v2_ops", {}).get("actives") or []:
                    kind_cards[a.get("kind", "?")].append(c)
                    total_occ += 1
        elif scope == "Barriers — Passives":
            src = [c for c in self.cards if classify_card(c) == "Barrier"]
            for c in src:
                for p in c.get("v2_ops", {}).get("passives") or []:
                    kind_cards[p.get("kind", "?")].append(c)
                    total_occ += 1
        elif scope == "Barriers — Stances (A/B)":
            src = [c for c in self.cards if classify_card(c) == "Barrier"]
            for c in src:
                for a in c.get("v2_ops", {}).get("actives") or []:
                    if "arm_stance" in str(a.get("kind", "")):
                        kind_cards[f"stance_{a.get('stance_id', '?')}"].append(c)
                        total_occ += 1
        elif scope == "Spells — Kinds":
            src = [c for c in self.cards if classify_card(c) == "Spell"]
            for c in src:
                k = c.get("v2_ops", {}).get("kind", "?")
                kind_cards[k].append(c)
                total_occ += 1
        elif scope == "Evolving — Evo Conditions":
            src = [c for c in self.cards if classify_card(c) == "Evolving"]
            for c in src:
                kind_cards[c.get("evo_cond", "?")].append(c)
                total_occ += 1

        for k, clist in sorted(kind_cards.items(), key=lambda kv: -len(kv[1])):
            el_cnt = Counter(c["element"] for c in clist)
            tr_cnt = Counter(f"T{c['tier_num']}" for c in clist)
            el_str = ", ".join(f"{e[:3]}:{n}" for e, n in el_cnt.most_common(5))
            tr_str = ", ".join(f"{t}:{n}" for t, n in sorted(tr_cnt.items()))
            ids_str = ", ".join(str(c["id"]) for c in clist[:10]) + ("..." if len(clist) > 10 else "")
            pct = (len(clist) * 100.0 / total_occ) if total_occ else 0.0
            self.ab_tree.insert("", tk.END, values=(k, len(clist), f"{pct:.1f}%", el_str, tr_str, ids_str))

    def _on_ability_double_click(self, _evt=None) -> None:
        sel = self.ab_tree.selection()
        if not sel:
            return
        kind = str(self.ab_tree.item(sel[0], "values")[0])
        self.f_type.set("All")
        self.f_elem.set("All")
        self.f_tribe.set("All")
        self.f_tier.set("All")
        self.f_pa.set("All")
        self.f_search.set(kind)
        self._apply_editor_filters()
        self.nb.select(self.tab_editor)

    # ---------------- TAB 4: EXPLORER & STUDIO EDITOR ----------------
    def _populate_filter_combos(self) -> None:
        self.cb_type["values"] = ["All", "Regular Monster", "Barrier", "Evolving", "Spell", "Covenant", "Leader", "Environment"]
        self.cb_elem["values"] = ["All"] + sorted({c.get("element", "") for c in self.cards if c.get("element")})
        self.cb_tribe["values"] = ["All"] + sorted({c.get("tribe", "") for c in self.cards if c.get("tribe")})
        self.cb_tier["values"] = ["All", "1", "2", "3", "4", "5", "6", "7"]
        self.cb_pa["values"] = ["All"] + PA_COMBOS

    def _apply_editor_filters(self) -> None:
        self.card_tree.delete(*self.card_tree.get_children())
        ft = self.f_type.get()
        fe = self.f_elem.get()
        ftr = self.f_tribe.get()
        fti = self.f_tier.get()
        fpa = self.f_pa.get()
        q = self.f_search.get().strip().lower()

        shown = 0
        for c in self.cards:
            ctype = classify_card(c)
            if ft != "All" and ctype != ft:
                continue
            if fe != "All" and c.get("element") != fe:
                continue
            if ftr != "All" and c.get("tribe") != ftr:
                continue
            if fti != "All" and str(c.get("tier_num", "")) != fti:
                continue
            pa = get_pa_label(c)
            if fpa != "All" and pa != fpa:
                continue

            if q:
                hay = f"{c['id']} {c.get('name_en','')} {c.get('name_ar','')} {c.get('description_en','')} {c.get('v2_ops_json','')} {c.get('evo_cond','')} {c.get('studio_notes','')}".lower()
                if q not in hay:
                    continue

            wr = c.get("win_rate")
            wr_s = f"{wr:.1f}%" if isinstance(wr, (int, float)) else "-"
            self.card_tree.insert("", tk.END, iid=str(c["id"]), values=(
                c["id"], c.get("name_en", ""), c.get("name_ar", ""), ctype, c.get("element", ""),
                c.get("tribe", ""), f"T{c.get('tier_num', 0)}", c.get("atk", 0), c.get("def", 0), pa, wr_s,
            ))
            shown += 1

        self.ed_count_lbl.config(text=f"{shown} / {len(self.cards)} cards")

    def _sort_tree(self, col: str, reverse: bool) -> None:
        items = [(self.card_tree.set(k, col), k) for k in self.card_tree.get_children("")]
        def parse_val(v):
            s = str(v).strip().lstrip("T").rstrip("%")
            try:
                return (0, float(s))
            except ValueError:
                return (1, str(v).lower())
        items.sort(key=lambda t: parse_val(t[0]), reverse=reverse)
        for idx, (_, k) in enumerate(items):
            self.card_tree.move(k, "", idx)
        self.card_tree.heading(col, command=lambda: self._sort_tree(col, not reverse))

    def _on_card_select(self, _evt=None) -> None:
        sel = self.card_tree.selection()
        if not sel:
            return
        cid = int(sel[0])
        self.selected_id = cid
        c = self.by_id[cid]
        ctype = classify_card(c)

        self.ed_title_lbl.config(text=f"#{cid} — {c.get('name_en', '')} [{ctype}]")
        self.ed_lock_lbl.config(
            text=f"LOCKED: Cost={c.get('cost',0)} Mana | Tier=T{c.get('tier_num',0)} ({c.get('element','')} / {c.get('tribe','')})"
        )
        self.v_name_en.set(c.get("name_en", ""))
        self.v_name_ar.set(c.get("name_ar", ""))
        self.v_notes.set(c.get("studio_notes", ""))
        self.v_cost.set(str(c.get("cost", 0)))
        self.v_atk.set(str(c.get("atk", 0)))
        self.v_def.set(str(c.get("def", 0)))

        self.ed_desc_en.delete("1.0", tk.END)
        self.ed_desc_en.insert("1.0", c.get("description_en", "") or "")

        self.ed_desc_ar.delete("1.0", tk.END)
        self.ed_desc_ar.insert("1.0", c.get("description_ar", "") or "")

        self.ed_ops.delete("1.0", tk.END)
        pretty_ops = json.dumps(c.get("v2_ops") or {}, ensure_ascii=False, indent=2)
        self.ed_ops.insert("1.0", pretty_ops)

    def apply_card_edit(self) -> None:
        if self.selected_id is None:
            return
        cid = self.selected_id
        c = self.by_id[cid]
        try:
            new_atk = int(self.v_atk.get().strip())
            new_def = int(self.v_def.get().strip())
        except ValueError:
            messagebox.showerror("Invalid Numbers", "ATK and DEF must be integers.")
            return

        if c.get("is_barrier") and new_atk != 0:
            messagebox.showerror("Barrier Rule", "Barriers must always keep ATK = 0.")
            return

        ops_raw = self.ed_ops.get("1.0", tk.END).strip()
        try:
            ops_obj = json.loads(ops_raw)
        except Exception as exc:
            messagebox.showerror("Invalid JSON", f"JSON syntax error:\n{exc}")
            return

        c["name_en"] = self.v_name_en.get().strip()
        c["name_ar"] = self.v_name_ar.get().strip()
        c["studio_notes"] = self.v_notes.get().strip()
        c["atk"] = new_atk
        c["def"] = new_def
        c["description_en"] = self.ed_desc_en.get("1.0", tk.END).strip()
        c["description_ar"] = self.ed_desc_ar.get("1.0", tk.END).strip()
        c["v2_ops"] = ops_obj
        c["v2_ops_json"] = json.dumps(ops_obj, ensure_ascii=False)

        self.dirty_ids.add(cid)
        self._update_save_btn()
        self._refresh_dash_tab()
        self._refresh_pa_tab()
        self._apply_editor_filters()
        if str(cid) in self.card_tree.get_children(""):
            self.card_tree.selection_set(str(cid))
            self.card_tree.see(str(cid))
        self.status_lbl.config(text=f"Staged edit for #{cid} ({c['name_en']}). Click 'Save Studio JSON' to write.")

    def export_excel_report(self) -> None:
        out_path = filedialog.asksaveasfilename(
            initialdir=DOCS_DIR,
            initialfile="Card_Balance_Report.xlsx",
            defaultextension=".xlsx",
            filetypes=[("Excel Workbook", "*.xlsx")],
        )
        if not out_path:
            return

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Studio Cards Snapshot"
        headers = ["ID", "Name (EN)", "Name (AR)", "Type", "Element", "Tribe", "Playstyle", "Tier", "Cost", "ATK", "DEF", "P+A", "WinRate%", "Description (EN)", "Description (AR)", "Studio Notes"]
        ws.append(headers)
        for col in range(1, len(headers) + 1):
            cell = ws.cell(row=1, column=col)
            cell.fill = PatternFill("solid", fgColor="1E293B")
            cell.font = Font(bold=True, color="FDE68A")
            cell.alignment = Alignment(horizontal="center")

        for c in self.cards:
            ws.append([
                c["id"], c.get("name_en", ""), c.get("name_ar", ""), classify_card(c),
                c.get("element", ""), c.get("tribe", ""), c.get("playstyle", ""),
                int(c.get("tier_num", 0)), c.get("cost", 0), c.get("atk", 0), c.get("def", 0),
                get_pa_label(c), c.get("win_rate", ""), c.get("description_en", ""), c.get("description_ar", ""),
                c.get("studio_notes", ""),
            ])

        ws.freeze_panes = "A2"
        wb.save(out_path)
        messagebox.showinfo("Exported", f"Exported {len(self.cards)} cards snapshot to:\n{out_path}")


def main() -> None:
    root = tk.Tk()
    CardBalanceStudioApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
