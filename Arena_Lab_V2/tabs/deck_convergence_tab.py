# -*- coding: utf-8 -*-
"""
Arena Lab V3 — Tab #19: 42-Model Deck Convergence & Stability Tracker (`deck_convergence_tab.py`).
Arabic RTL Analytics Tab matching Tabs #1-#17 in Arena_Analytics.py.
"""

from __future__ import annotations

from collections import Counter
import json
import os
import time
import tkinter as tk
from tkinter import ttk
from typing import Any, Callable, Dict, List, Optional

from arabic_glossary import CATEGORY_AR, TYPE_AR, arabic_model_name
from engine.card_model import CardDB, extract_settled_deck_ids
from engine.roster_40 import ROSTER_40, ROSTER_MAP
from pace_tab import rtl
from trainer.stats_store import StatsStore

BG_DARK = "#0F131A"
BG_PANEL = "#171C26"
BG_CARD = "#1D2432"
BG_BORDER = "#2A3346"
FG_TEXT = "#EEF2F9"
FG_MUTED = "#94A6C0"

COL_BLUE = "#3B82F6"
COL_CYAN = "#06B6D4"
COL_GREEN = "#10B981"
COL_GOLD = "#F59E0B"
COL_RED = "#EF4444"
COL_PURPLE = "#8B5CF6"
FONT_UI = "Segoe UI"

PATIENCE_TARGET = 4


def _read_json_safe(path: str) -> Optional[Dict[str, Any]]:
    if not path or not os.path.isfile(path):
        return None
    for _ in range(3):
        try:
            with open(path, "r", encoding="utf-8") as f:
                d = json.load(f)
            return d if isinstance(d, dict) else None
        except Exception:
            time.sleep(0.03)
    return None


class DeckConvergenceTab:
    """Tab #19 in Arena_Analytics.py: Dedicated Arabic RTL 42-Deck Stability & Convergence Monitor."""

    def __init__(
        self,
        parent: tk.Frame,
        db: CardDB,
        store: StatsStore,
        on_probe_complete: Optional[Callable[[], None]] = None,
    ) -> None:
        self.parent = parent
        self.db = db
        self.store = store
        self.on_probe_complete = on_probe_complete

        self.filter_var = tk.StringVar(value="All")
        self.source_var = tk.StringVar(value=rtl("المصدر: --"))
        self.live_var = tk.StringVar(value=rtl("بانتظار بيانات دوري الـ 42 ديك (المرحلة P3)..."))
        self.cat_strip_var = tk.StringVar(value=rtl("استقرار الفئات: --"))
        self.insp_title_var = tk.StringVar(value=rtl("اضغط على أي نموذج لعرض ديكه النهائي (40 بطاقة)"))
        self.insp_meta_var = tk.StringVar(value="")

        self.kpi_vars: Dict[str, tk.StringVar] = {}
        self.kpi_sub_vars: Dict[str, tk.StringVar] = {}
        self.kpi_val_labels: Dict[str, tk.Label] = {}

        self._rows_cache: List[Dict[str, Any]] = []
        self._deck_cards_cache: Dict[str, List[int]] = {}
        self._sort_col: str = "streak"
        self._sort_rev: bool = True

        self._build_layout()

    def _active_lab_root(self) -> str:
        logs_d = os.path.abspath(self.store.logs_dir)
        return os.path.dirname(logs_d)

    def _build_layout(self) -> None:
        self.scroll_canvas = tk.Canvas(self.parent, bg=BG_DARK, highlightthickness=0)
        vbar = ttk.Scrollbar(self.parent, orient="vertical", command=self.scroll_canvas.yview)
        self.scroll_canvas.configure(yscrollcommand=vbar.set)
        vbar.pack(side="left", fill="y")
        self.scroll_canvas.pack(side="right", fill="both", expand=True)

        body = tk.Frame(self.scroll_canvas, bg=BG_DARK)
        win_id = self.scroll_canvas.create_window((0, 0), window=body, anchor="nw")
        body.bind("<Configure>", lambda _e: self.scroll_canvas.configure(scrollregion=self.scroll_canvas.bbox("all")))
        self.scroll_canvas.bind("<Configure>", lambda e: self.scroll_canvas.itemconfigure(win_id, width=e.width))

        # 1. Header Banner (Arabic RTL)
        hdr = tk.Frame(body, bg=BG_PANEL, highlightbackground=BG_BORDER, highlightthickness=1, padx=14, pady=10)
        hdr.pack(fill="x", padx=10, pady=(8, 6))
        top_r = tk.Frame(hdr, bg=BG_PANEL)
        top_r.pack(fill="x")
        tk.Label(
            top_r,
            text=rtl("مراقبة استقرار ونضج ديكات النماذج الـ 42 (العقل المتجمّد V3)"),
            bg=BG_PANEL, fg=FG_TEXT, font=(FONT_UI, 12, "bold"), anchor="e", justify="right",
        ).pack(side="right")
        tk.Button(
            top_r, text=rtl("تحديث الآن"), command=self.refresh,
            bg=COL_BLUE, fg="#FFFFFF", relief="flat", font=(FONT_UI, 9, "bold"), padx=10, pady=3, cursor="hand2",
        ).pack(side="left")
        tk.Label(
            top_r, textvariable=self.source_var, bg=BG_PANEL, fg=COL_CYAN, font=(FONT_UI, 9, "bold"),
        ).pack(side="left", padx=12)

        tk.Label(
            hdr,
            text=rtl(
                "يصل الديك لحالة (مستقر نهائياً 🔒) عندما تمر 4 جولات متتالية بدون أي تبديل يتفوّق عليه بثقة 95% "
                "— بعدها يختصر وقته لفحص تأكيد واحد سريع لكل جيل جديد، ويستيقظ تلقائياً لو تغيّرت الميتا."
            ),
            bg=BG_PANEL, fg=FG_MUTED, font=(FONT_UI, 8), anchor="e", justify="right",
        ).pack(fill="x", pady=(3, 0))

        # 2. KPI Cards (6 — Right-to-Left order)
        kpi_row = tk.Frame(body, bg=BG_DARK)
        kpi_row.pack(fill="x", padx=10, pady=4)
        specs = [
            ("settled", "الديكات المستقرة 🔒", COL_GREEN),
            ("evolving", "قيد التطوير 🔄", COL_GOLD),
            ("gen", "الجيل الحالي", COL_BLUE),
            ("swaps", "تبديلات آخر جيل", COL_CYAN),
            ("streak", "متوسط الثبات", COL_PURPLE),
            ("verdict", "جاهزية الدوري", COL_GREEN),
        ]
        for key, title, col in specs:
            card = tk.Frame(kpi_row, bg=BG_CARD, highlightbackground=BG_BORDER, highlightthickness=1, padx=10, pady=8)
            card.pack(side="right", fill="both", expand=True, padx=3)
            tk.Label(card, text=rtl(title), bg=BG_CARD, fg=FG_MUTED, font=(FONT_UI, 8, "bold"), anchor="e").pack(anchor="e")
            vvar = tk.StringVar(value="--")
            svar = tk.StringVar(value="")
            lbl = tk.Label(card, textvariable=vvar, bg=BG_CARD, fg=col, font=(FONT_UI, 13, "bold"), anchor="e")
            lbl.pack(anchor="e", pady=(2, 0))
            tk.Label(card, textvariable=svar, bg=BG_CARD, fg=FG_MUTED, font=(FONT_UI, 8), anchor="e").pack(anchor="e")
            self.kpi_vars[key] = vvar
            self.kpi_sub_vars[key] = svar
            self.kpi_val_labels[key] = lbl

        # 3. Live Progress & Category Strip
        strip = tk.Frame(body, bg=BG_PANEL, highlightbackground=BG_BORDER, highlightthickness=1, padx=12, pady=8)
        strip.pack(fill="x", padx=10, pady=4)
        tk.Label(
            strip, textvariable=self.live_var, bg=BG_PANEL, fg=COL_CYAN,
            font=(FONT_UI, 9, "bold"), anchor="e", justify="right",
        ).pack(fill="x")
        tk.Label(
            strip, textvariable=self.cat_strip_var, bg=BG_PANEL, fg=FG_TEXT,
            font=(FONT_UI, 9), anchor="e", justify="right",
        ).pack(fill="x", pady=(3, 0))

        # 4. Filter Bar (RTL)
        fbar = tk.Frame(body, bg=BG_DARK)
        fbar.pack(fill="x", padx=10, pady=(4, 2))
        tk.Label(fbar, text=rtl("تصفية:"), bg=BG_DARK, fg=COL_GOLD, font=(FONT_UI, 9, "bold")).pack(side="right", padx=(6, 0))
        for key, label in (
            ("All", "الكل (42)"),
            ("Settled", "المستقرة فقط 🔒"),
            ("Evolving", "قيد التطوير 🔄"),
            ("Playstyle", "الأساليب (10)"),
            ("Environment", "العناصر (10)"),
            ("Tribe", "العشائر (10)"),
            ("Free", "الأحرار (10)"),
        ):
            tk.Button(
                fbar, text=rtl(label), command=lambda k=key: self._set_filter(k),
                bg=BG_CARD, fg=FG_TEXT, activebackground=COL_BLUE, relief="flat",
                font=(FONT_UI, 8, "bold"), padx=9, pady=4, cursor="hand2",
            ).pack(side="right", padx=2)

        # 5. Split Panel: Right 42-Model Stability Table | Left 40-Card Locked Deck Inspector
        split = tk.Frame(body, bg=BG_DARK)
        split.pack(fill="both", expand=True, padx=10, pady=(4, 12))

        right_tbl = tk.Frame(split, bg=BG_PANEL, highlightbackground=BG_BORDER, highlightthickness=1, padx=8, pady=8)
        right_tbl.pack(side="right", fill="both", expand=True, padx=(6, 0))
        tk.Label(
            right_tbl,
            text=rtl("حالة استقرار كل نموذج من الـ 42 (اضغط أي عمود للترتيب • اضغط أي صف لعرض الـ 40 بطاقة)"),
            bg=BG_PANEL, fg=COL_GOLD, font=(FONT_UI, 9, "bold"), anchor="e",
        ).pack(anchor="e", pady=(0, 6))

        # RTL column ordering (Model name on the far right)
        cols = ("swap", "delta", "style", "worst", "wr", "gen", "streak", "status", "cat", "model")
        self.tree = ttk.Treeview(right_tbl, columns=cols, show="headings", height=18)
        col_defs = (
            ("swap", "آخر قرار", 88),
            ("delta", "التحسّن", 62),
            ("style", "الأسلوب", 60),
            ("worst", "أسوأ خصم", 68),
            ("wr", "نسبة الفوز", 72),
            ("gen", "الجيل", 48),
            ("streak", "الثبات", 62),
            ("status", "حالة الاستقرار", 118),
            ("cat", "الفئة", 74),
            ("model", "النموذج", 175),
        )
        for c, h, w in col_defs:
            self.tree.heading(c, text=rtl(h), command=lambda col_k=c: self._sort_by(col_k))
            self.tree.column(c, width=w, anchor="e" if c in ("model", "status") else "center")
        self.tree.tag_configure("settled", foreground="#4ADE80")
        self.tree.tag_configure("weak_cap", foreground="#F87171")
        self.tree.tag_configure("near", foreground="#38BDF8")
        self.tree.tag_configure("evolving", foreground="#FBBF24")
        self.tree.tag_configure("pending", foreground="#94A6C0")
        self.tree.bind("<<TreeviewSelect>>", self._on_row_selected)

        ysb = ttk.Scrollbar(right_tbl, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=ysb.set)
        ysb.pack(side="left", fill="y")
        self.tree.pack(side="right", fill="both", expand=True)

        left_insp = tk.Frame(split, bg=BG_PANEL, highlightbackground=BG_BORDER, highlightthickness=1, padx=8, pady=8, width=370)
        left_insp.pack(side="left", fill="both")
        left_insp.pack_propagate(False)
        tk.Label(
            left_insp, textvariable=self.insp_title_var, bg=BG_PANEL, fg=COL_GREEN,
            font=(FONT_UI, 9, "bold"), anchor="e", justify="right",
        ).pack(fill="x")
        tk.Label(
            left_insp, textvariable=self.insp_meta_var, bg=BG_PANEL, fg=FG_MUTED,
            font=(FONT_UI, 8), anchor="e", justify="right",
        ).pack(fill="x", pady=(2, 6))

        ic_cols = ("stats", "mana", "type", "name", "copies")
        self.insp_tree = ttk.Treeview(left_insp, columns=ic_cols, show="headings", height=18)
        for c, h, w in (
            ("stats", "هـ/د", 58),
            ("mana", "مانا", 38),
            ("type", "النوع", 64),
            ("name", "البطاقة", 150),
            ("copies", "عدد", 38),
        ):
            self.insp_tree.heading(c, text=rtl(h))
            self.insp_tree.column(c, width=w, anchor="e" if c == "name" else "center")
        ysb2 = ttk.Scrollbar(left_insp, orient="vertical", command=self.insp_tree.yview)
        self.insp_tree.configure(yscrollcommand=ysb2.set)
        ysb2.pack(side="left", fill="y")
        self.insp_tree.pack(side="right", fill="both", expand=True)

    def _set_filter(self, key: str) -> None:
        self.filter_var.set(key)
        self._render_table()

    def _sort_by(self, col: str) -> None:
        if self._sort_col == col:
            self._sort_rev = not self._sort_rev
        else:
            self._sort_col = col
            self._sort_rev = col not in ("model", "cat")
        self._render_table()

    def refresh(self) -> None:
        lab_root = self._active_lab_root()
        self.source_var.set(rtl(f"المصدر: {lab_root}"))

        decks_dir = os.path.join(lab_root, "saved_models_v3_decks")
        live = _read_json_safe(os.path.join(lab_root, "logs", "v3_deck_league", "live_progress.json")) or {}
        rep = _read_json_safe(os.path.join(lab_root, "logs", "v3_deck_league", "balance_report_v3.json")) or {}
        frozen_meta = _read_json_safe(os.path.join(lab_root, "benchmarks", "master_fighter_v3_frozen", "master_frozen_meta.json")) or {}
        active_sha = str(rep.get("master_ram_sha256") or frozen_meta.get("ram_sha256") or "").strip()
        cur_gen = int(rep.get("generation", live.get("generation", 0)))

        rows: List[Dict[str, Any]] = []
        self._deck_cards_cache.clear()
        saved_count = 0
        settled_count = 0
        weak_cap_count = 0
        stale_old_run_count = 0
        streak_sum = 0

        cat_tot: Dict[str, int] = {}
        cat_set: Dict[str, int] = {}

        for spec in ROSTER_40:
            mid = spec.model_id
            cat = spec.category
            cat_ar = CATEGORY_AR.get(cat, cat)
            model_ar = arabic_model_name(mid)
            cat_tot[cat] = cat_tot.get(cat, 0) + 1
            dp = os.path.join(decks_dir, mid, "settled_deck.json")
            data = _read_json_safe(dp)
            if data:
                deck_sha = str(data.get("master_ram_sha256", "")).strip()
                gen = int(data.get("generation", 0))
                # Reject stale decks from a previous Frozen Master SHA or a future gen > current fresh run gen!
                is_stale_run = (
                    (bool(active_sha) and bool(deck_sha) and deck_sha != active_sha)
                    or (cur_gen > 0 and gen > cur_gen + 1)
                )
                if is_stale_run:
                    stale_old_run_count += 1
                    is_set = False
                    streak = 0
                    wr = 0.0
                    worst = 0.0
                    style = 0.0
                    delta = 0.0
                    status_txt = "⏳ من تشغيل قديم (ينتظر التحديث)"
                    swap_txt = "--"
                    tag = "pending"
                    gen = 0
                else:
                    saved_count += 1
                    met = data.get("metrics") or {}
                    dec = met.get("decision") or {}
                    raw_set = bool(data.get("settled", met.get("settled", False)))
                    streak = int(met.get("stale_rounds", PATIENCE_TARGET if raw_set else 0))
                    wr = float(met.get("mean_wr_pct", 0.0))
                    worst = float(met.get("worst_matchup_pct", 0.0))
                    style = float(met.get("style_mastery_pct", 0.0))
                    delta = float(dec.get("wr_delta_pct", 0.0))
                    acc = bool(met.get("accepted", False))
                    cards = extract_settled_deck_ids(data)
                    if cards:
                        self._deck_cards_cache[mid] = cards
                    pat_lim = 8 if wr < 40.0 else PATIENCE_TARGET
                    streak_sum += min(pat_lim, streak)
                    # Only genuinely competitive decks (WR >= 40% & Gen >= 3) count as true Ideal Settled!
                    if raw_set and wr < 40.0:
                        is_set = False
                        weak_cap_count += 1
                        status_txt = "⚠️ سقف ضعيف (<40% — يحتاج Buff)"
                        swap_txt = "حدّ الفئة"
                        tag = "weak_cap"
                    elif raw_set and gen < 3:
                        is_set = False
                        status_txt = f"⏳ ثبات مبكر (G{gen} < G3)"
                        swap_txt = "مرفوض"
                        tag = "near"
                    elif raw_set:
                        is_set = True
                        settled_count += 1
                        cat_set[cat] = cat_set.get(cat, 0) + 1
                        status_txt = "🔒 مستقر نهائياً"
                        swap_txt = "ثابت (تنافسي)"
                        tag = "settled"
                    elif streak >= 2:
                        is_set = False
                        status_txt = f"⏳ قريب ({streak}/{pat_lim})"
                        swap_txt = "تم التبديل (+)" if acc else "مرفوض"
                        tag = "near"
                    else:
                        is_set = False
                        status_txt = "🔄 قيد التطوير"
                        swap_txt = "تم التبديل (+)" if acc else "مرفوض"
                        tag = "evolving"
            else:
                is_set = False
                streak = 0
                gen = 0
                wr = 0.0
                worst = 0.0
                style = 0.0
                delta = 0.0
                status_txt = "بانتظار الجيل 1"
                swap_txt = "--"
                tag = "pending"

            rows.append({
                "model": mid,
                "model_ar": model_ar,
                "cat": cat,
                "cat_ar": cat_ar,
                "settled": is_set,
                "status": status_txt,
                "streak": streak,
                "gen": gen,
                "wr": wr,
                "worst": worst,
                "style": style,
                "delta": delta,
                "swap": swap_txt,
                "tag": tag,
            })

        self._rows_cache = rows
        total_m = len(ROSTER_40)
        evolving_cnt = total_m - settled_count - weak_cap_count
        conv_pct = 100.0 * settled_count / max(1, total_m)
        avg_streak = streak_sum / max(1, saved_count) if saved_count > 0 else 0.0
        last_swaps = int(rep.get("accepted_swaps", 0))

        self.kpi_vars["settled"].set(f"{settled_count} / {total_m}")
        sub_set = f"{conv_pct:.1f}% استقرار تنافسي (>=40%)"
        if weak_cap_count > 0:
            sub_set += f" | ⚠️ {weak_cap_count} سقف ضعيف"
        self.kpi_sub_vars["settled"].set(rtl(sub_set))
        self.kpi_vars["evolving"].set(f"{max(0, evolving_cnt)} / {total_m}")
        sub_ev = f"تم حفظ {saved_count} ديك حالي"
        if stale_old_run_count > 0:
            sub_ev += f" ({stale_old_run_count} قديم مستبعد)"
        self.kpi_sub_vars["evolving"].set(rtl(sub_ev))
        self.kpi_vars["gen"].set(rtl(f"الجيل {cur_gen}") if cur_gen > 0 else "--")
        self.kpi_sub_vars["gen"].set(rtl(f"الهدف: {live.get('generations_target', '--')} أجيال") if live else rtl("شغّل P3 من المدرّب"))
        self.kpi_vars["swaps"].set(str(last_swaps) if rep else "--")
        self.kpi_sub_vars["swaps"].set(rtl("ينزل نحو 0 عند اكتمال الاستقرار"))
        self.kpi_vars["streak"].set(f"{avg_streak:.1f} / {PATIENCE_TARGET}")
        self.kpi_sub_vars["streak"].set(rtl("جولات متتالية بدون تبديل"))

        if settled_count >= int(0.85 * total_m) and saved_count == total_m:
            self.kpi_vars["verdict"].set(rtl("✅ مستقر وجاهز!"))
            self.kpi_val_labels["verdict"].config(fg=COL_GREEN)
            self.kpi_sub_vars["verdict"].set(rtl("جاهز للتوازن والتصدير لـ Unity"))
        elif settled_count >= int(0.50 * total_m):
            self.kpi_vars["verdict"].set(rtl("⏳ اقترب الاستقرار"))
            self.kpi_val_labels["verdict"].config(fg=COL_CYAN)
            self.kpi_sub_vars["verdict"].set(rtl(f"باقي {evolving_cnt} ديك قيد التحسين"))
        elif saved_count > 0:
            self.kpi_vars["verdict"].set(rtl("🔄 قيد التطوير"))
            self.kpi_val_labels["verdict"].config(fg=COL_GOLD)
            self.kpi_sub_vars["verdict"].set(rtl("الديكات تكتشف أقوى التركيبات"))
        elif live:
            self.kpi_vars["verdict"].set(rtl("⏳ الجيل 1 شغّال..."))
            self.kpi_val_labels["verdict"].config(fg=COL_GOLD)
            self.kpi_sub_vars["verdict"].set(rtl("بانتظار حفظ أول دفعة نماذج (~10 د)"))
        else:
            self.kpi_vars["verdict"].set(rtl("لم يبدأ بعد"))
            self.kpi_val_labels["verdict"].config(fg=FG_MUTED)
            self.kpi_sub_vars["verdict"].set(rtl("شغّل دوري P3 أولاً"))

        if live:
            self.live_var.set(
                rtl(f"مباشر (P3): {live.get('title', '')}  |  {live.get('stats', '')}  ({live.get('updated_at', '')})")
            )
        elif rep:
            self.live_var.set(
                rtl(
                    f"آخر جيل مكتمل (الجيل {cur_gen}): التبديلات={last_swaps} | المستقرة={settled_count}/{total_m} "
                    f"| مباريات التحليلات={rep.get('analytics_matches_recorded', 0)} ({rep.get('updated_at', '--')})"
                )
            )
        else:
            self.live_var.set(rtl("لم يتم العثور على بيانات لدوري الـ 42 ديك (P3) بعد في هذا المجلد."))

        cat_labels = [
            ("Playstyle", "الأساليب"),
            ("Environment", "العناصر"),
            ("Tribe", "العشائر"),
            ("Free", "الأحرار"),
            ("Anomaly", "الشاذ"),
            ("Blitz", "بليتز"),
        ]
        parts = [f"{ar}: {cat_set.get(k, 0)}/{cat_tot.get(k, 0)}" for k, ar in cat_labels]
        self.cat_strip_var.set(rtl("توزيع الاستقرار حسب الفئة:   " + "   |   ".join(parts)))

        self._render_table()

    def _render_table(self) -> None:
        for item in self.tree.get_children():
            self.tree.delete(item)
        flt = self.filter_var.get()
        filtered = []
        for r in self._rows_cache:
            if flt == "Settled" and not r["settled"]:
                continue
            if flt == "Evolving" and r["settled"]:
                continue
            if flt in ("Playstyle", "Environment", "Tribe", "Free") and r["cat"] != flt:
                continue
            filtered.append(r)

        key_map = {
            "model": lambda x: x["model_ar"],
            "cat": lambda x: (x["cat"], x["model"]),
            "status": lambda x: (1 if x["settled"] else 0, x["streak"], x["wr"]),
            "streak": lambda x: (1 if x["settled"] else 0, x["streak"], x["wr"]),
            "gen": lambda x: x["gen"],
            "wr": lambda x: x["wr"],
            "worst": lambda x: x["worst"],
            "style": lambda x: x["style"],
            "delta": lambda x: x["delta"],
            "swap": lambda x: x["swap"],
        }
        filtered.sort(key=key_map.get(self._sort_col, key_map["streak"]), reverse=self._sort_rev)

        for r in filtered:
            self.tree.insert(
                "",
                "end",
                iid=r["model"],
                tags=(r["tag"],),
                values=(
                    rtl(r["swap"]),
                    f"{r['delta']:+.1f}%" if r["gen"] > 0 else "--",
                    f"{r['style']:.0f}%" if r["gen"] > 0 else "--",
                    f"{r['worst']:.1f}%" if r["gen"] > 0 else "--",
                    f"{r['wr']:.1f}%" if r["gen"] > 0 else "--",
                    f"G{r['gen']}" if r["gen"] > 0 else "--",
                    f"{min(8 if r['wr'] < 40.0 else PATIENCE_TARGET, r['streak'])}/{8 if r['wr'] < 40.0 else PATIENCE_TARGET}" if r["gen"] > 0 else "--",
                    rtl(r["status"]),
                    rtl(r["cat_ar"]),
                    rtl(r["model_ar"]),
                ),
            )

    def _on_row_selected(self, _event: Any = None) -> None:
        sel = self.tree.selection()
        if not sel:
            return
        mid = sel[0]
        row = next((r for r in self._rows_cache if r["model"] == mid), None)
        cards = self._deck_cards_cache.get(mid, [])
        m_name = arabic_model_name(mid)
        self.insp_title_var.set(rtl(f"ديك {m_name} ({len(cards)} بطاقة)"))
        if row and row["gen"] > 0:
            self.insp_meta_var.set(
                rtl(f"{row['status']} | الثبات {row['streak']}/{PATIENCE_TARGET} | فوز {row['wr']:.1f}% | أسلوب {row['style']:.0f}%")
            )
        else:
            self.insp_meta_var.set(rtl("لم يُحفظ الديك بعد (بانتظار انتهاء الجيل الأول)."))

        for item in self.insp_tree.get_children():
            self.insp_tree.delete(item)
        if not cards:
            return

        cnts = Counter(cards)
        ordered = sorted(
            cnts.items(),
            key=lambda kv: (
                {"leader": 0, "covenant": 1, "environment": 2, "monster": 3, "spell": 4}.get(self.db.get(kv[0]).type, 5),
                self.db.get(kv[0]).mana,
                kv[0],
            ),
        )
        for cid, qty in ordered:
            c = self.db.get(cid)
            t_ar = TYPE_AR.get(c.type, c.type)
            st_s = f"{c.atk}/{c.deff}" if c.type == "monster" else "--"
            self.insp_tree.insert(
                "",
                "end",
                values=(st_s, str(c.mana), rtl(t_ar), f"#{c.id} {c.name}", f"x{qty}"),
            )
