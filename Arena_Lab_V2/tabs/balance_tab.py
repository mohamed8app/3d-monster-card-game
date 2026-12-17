# -*- coding: utf-8 -*-
"""
Arena_Lab_V2 — Pillar #6: Archetype, Tribe, Element & Roster Balance Tab (Arabic RTL).
Evaluates balance across all 42 AI models (10 Tribes, 10 Elements, 10 Playstyles, 10 Free, Glitch_41, Blitz_42)
and all 1,470 cards with:
  - Overall 0-100% Balance Score (>=85% Ideal, >=70% Good, <70% Warning)
  - Self-Explanatory 14-Row Diagnostic Table (Actual | Ideal | Good | Status | Auto-Diagnosis)
  - Global WR (45-55%) vs Pairwise H2H Extremes Explorer (separates Global Balance flaws from Tech-Card Hard Counters)
  - Interactive Selected-Model Opponent Breakdown Chart (wins >50% vs losses <50%, highlighting >=75% / <=25%)
  - Head-to-Head Hard-Counter Watchlist Table (Top skewed pairs with automated Tech vs Tab-17 recommendation)
  - Interactive 6-Way Category Chart + Top 5 Strongest / Bottom 5 Weakest Summary
"""

from __future__ import annotations

import json
import math
import os
import random
import threading
import time
import tkinter as tk
from tkinter import ttk
from typing import Any, Callable, Dict, List, Optional, Tuple

from engine.card_model import CardDB, ELEMENTS, ROLES, TRIBES
from engine.roster_40 import ROSTER_40, ROSTER_MAP
from trainer.stats_store import StatsStore
from pace_tab import rtl
from arabic_glossary import arabic_model_name, enable_treeview_sorting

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
COL_PURPLE = "#A855F7"
COL_PINK = "#EC4899"

FONT_UI = "Segoe UI"

TRIBE_AR = {
    "Celestials": "السماويون", "Demons": "الشياطين", "Undead": "الموتى الأحياء",
    "Mages": "السحرة", "Warriors": "المحاربون", "Abyssals": "كائنات الهاوية",
    "Giants": "العمالقة", "Hybrids": "الهجائن", "Beasts": "الوحوش", "Insects": "الحشرات",
}
ELEM_AR = {
    "Fire": "النار", "Water": "الماء", "Nature": "الطبيعة", "Electric": "الكهرباء",
    "Ice": "الجليد", "Earth": "الأرض", "Dark": "الظلام", "Light": "النور",
    "Air": "الهواء", "Sand": "الرمال", "Desert": "الرمال",
}
ROLE_AR = {
    "Attacker": "مهاجم", "Assassin": "قاتل", "Defender": "مدافع",
    "Barrier": "حاجز", "Support": "داعم", "Disruptor": "معطّل",
}
CAT_AR = {
    "Tribe": "العشائر",
    "Environment": "العناصر",
    "Playstyle": "الأساليب",
    "Free": "الأحرار",
    "OpenMeta": "الدوري الحر (20)",
    "Anomaly": "صائد الثغرات",
    "Blitz": "الهجوم الخاطف",
}

TYPE_AR = {
    "monster": "وحوش",
    "spell": "سحر",
    "covenant": "عهود",
    "environment": "بيئات",
}


def _friendly_model_label(mid: str) -> str:
    if mid in ROSTER_MAP:
        return arabic_model_name(mid)
    if mid.startswith("open_"):
        suffix = mid.split("_", 1)[1]
        return f"نموذج حر مفتوح {suffix}"
    return arabic_model_name(mid)


def _resolve_active_specs(roster: Dict[str, Dict[str, Any]]) -> Tuple[List[Tuple[str, str]], bool]:
    """Returns list of (model_id, category) and is_open_meta flag."""
    has_r40 = any(
        int((roster or {}).get(s.model_id, {}).get("matches", 0)) > 0
        for s in ROSTER_40
    )
    if has_r40 or not roster:
        return ([(s.model_id, s.category) for s in ROSTER_40], False)
    specs: List[Tuple[str, str]] = []
    for mid in sorted(roster.keys()):
        if mid in ROSTER_MAP:
            specs.append((mid, ROSTER_MAP[mid].category))
        else:
            specs.append((mid, "OpenMeta"))
    return (specs, True)


def analyze_global_vs_h2h(
    roster: Dict[str, Dict[str, Any]],
    head_to_head: Dict[str, Dict[str, Any]],
    min_pair_matches: Optional[int] = None,
) -> Dict[str, Any]:
    """
    Separates Global Win Rate balance (Indicators #5/#6: 45-55% golden vs >60/<40 global outliers)
    from Pairwise Head-to-Head Extremes (Indicator #13: >=65% / >=75% hard counters vs 60/40 fun matchups).
    Supports both the 42-model directed roster (ROSTER_40) and the 20-model Open Meta league (open_01..open_20).
    """
    active_specs, _is_open = _resolve_active_specs(roster)
    valid_mids = {mid for mid, _ in active_specs}

    pair_list: List[Tuple[str, str, int, int, int, int]] = []
    for rec_h in (head_to_head or {}).values():
        a = str(rec_h.get("a", ""))
        b = str(rec_h.get("b", ""))
        if not a or not b or a == b or a not in valid_mids or b not in valid_mids:
            continue
        mh = int(rec_h.get("m", 0))
        if mh <= 0:
            continue
        wa = int(rec_h.get("wa", 0))
        wb = int(rec_h.get("wb", 0))
        d = max(0, int(rec_h.get("d", max(0, mh - wa - wb))))
        pair_list.append((a, b, mh, wa, wb, d))

    if min_pair_matches is None:
        m_counts = [p[2] for p in pair_list]
        if sum(1 for c in m_counts if c >= 20) >= 12:
            eff_min = 20
        elif sum(1 for c in m_counts if c >= 10) >= 8:
            eff_min = 10
        elif sum(1 for c in m_counts if c >= 4) >= 4:
            eff_min = 4
        else:
            eff_min = 1
    else:
        eff_min = max(1, int(min_pair_matches))

    valid_pairs = [p for p in pair_list if p[2] >= eff_min]

    # Precompute global win rate per model
    g_info: Dict[str, Dict[str, Any]] = {}
    for mid, cat in active_specs:
        r = (roster or {}).get(mid, {})
        m = int(r.get("matches", 0))
        w = int(r.get("wins", 0))
        d = int(r.get("draws", 0))
        elo = float(r.get("elo", 1000.0))
        wr = (100.0 * (w + 0.5 * d) / m) if m > 0 else 50.0
        g_info[mid] = {
            "model_id": mid,
            "label": _friendly_model_label(mid),
            "category": cat,
            "matches": m,
            "wins": w,
            "wr": wr,
            "elo": elo,
        }

    # Build per-model opponent lists
    opps_by_model: Dict[str, List[Dict[str, Any]]] = {mid: [] for mid, _ in active_specs}
    for a, b, mh, wa, wb, d in valid_pairs:
        wr_a = 100.0 * (wa + 0.5 * d) / mh
        wr_b = 100.0 * (wb + 0.5 * d) / mh
        opps_by_model[a].append({
            "opp_id": b,
            "opp_label": g_info[b]["label"],
            "opp_global_wr": g_info[b]["wr"],
            "matches": mh,
            "wins": wa,
            "losses": wb,
            "draws": d,
            "wr": wr_a,
        })
        opps_by_model[b].append({
            "opp_id": a,
            "opp_label": g_info[a]["label"],
            "opp_global_wr": g_info[a]["wr"],
            "matches": mh,
            "wins": wb,
            "losses": wa,
            "draws": d,
            "wr": wr_b,
        })

    model_rows: List[Dict[str, Any]] = []
    for mid, cat in active_specs:
        gi = g_info[mid]
        g_wr = float(gi["wr"])
        m = int(gi["matches"])
        opps = sorted(opps_by_model[mid], key=lambda o: (o["wr"], o["matches"]), reverse=True)

        best_mu = opps[0] if opps else None
        worst_mu = opps[-1] if opps else None
        h2h_spread = (best_mu["wr"] - worst_mu["wr"]) if (best_mu and worst_mu and len(opps) >= 2) else 0.0
        hard_wins_65 = sum(1 for o in opps if o["wr"] >= 65.0)
        hard_losses_65 = sum(1 for o in opps if o["wr"] <= 35.0)
        deadly_cnt_75 = sum(1 for o in opps if (o["wr"] >= 75.0 or o["wr"] <= 25.0))
        hard_65 = hard_wins_65 + hard_losses_65

        if m == 0:
            global_tag = "nodata"
            global_status = "⏳ بلا مباريات"
        elif g_wr > 60.0:
            global_tag = "op_global"
            global_status = "🔴 خارق (>60%)"
        elif g_wr < 40.0:
            global_tag = "weak_global"
            global_status = "🔵 ضعيف (<40%)"
        elif 45.0 <= g_wr <= 55.0:
            global_tag = "golden"
            global_status = "🟢 ذهبي (45–55%)"
        else:
            global_tag = "near"
            global_status = "🟡 قريب (40–60%)"

        if m == 0:
            diag_tag = "nodata"
            row_tag = "nodata"
            decision = "⏳ بانتظار بدء الدوري"
        elif g_wr > 60.0:
            diag_tag = "op_global"
            row_tag = "bad"
            decision = "🔴 خارق عالمياً (>60%): أضعِف أقوى بطاقاته من التاب 17"
        elif g_wr < 40.0:
            diag_tag = "weak_global"
            row_tag = "weak"
            decision = "🔵 ضعيف عالمياً (<40%): قوِّ أضعف بطاقاته من التاب 17"
        elif deadly_cnt_75 > 0:
            diag_tag = "deadly_h2h"
            row_tag = "tech"
            decision = "🟣 متوسط متزن + تضاد قاتل (75%+): عالجه ببطاقة Tech مضادة ولا تغيّر قوة النموذج كله!"
        elif hard_65 > 0:
            diag_tag = "mild_h2h"
            row_tag = "good"
            decision = "🟠 أفضلية ثنائية (65–74%): راقب المواجهات المباشرة دون تعديل عام"
        elif 45.0 <= g_wr <= 55.0:
            diag_tag = "balanced"
            row_tag = "ideal"
            decision = "🟢 توازن مثالي عاماً (45–55%) وثنائياً (حتى تفاعل 60/40 طبيعي وممتع)"
        else:
            diag_tag = "mild_h2h"
            row_tag = "good"
            decision = "🟡 خارج 45–55% بقليل دون تضاد قاتل — راجع التاب 17"

        model_rows.append({
            "model_id": mid,
            "label": gi["label"],
            "category": cat,
            "cat_ar": CAT_AR.get(cat, cat),
            "matches": m,
            "global_wr": g_wr,
            "elo": gi["elo"],
            "global_tag": global_tag,
            "global_status": global_status,
            "opponents": opps,
            "best_mu": best_mu,
            "worst_mu": worst_mu,
            "h2h_spread": h2h_spread,
            "hard_wins_65": hard_wins_65,
            "hard_losses_65": hard_losses_65,
            "hard_65": hard_65,
            "deadly_cnt_75": deadly_cnt_75,
            "diag_tag": diag_tag,
            "row_tag": row_tag,
            "decision": decision,
        })

    # Ranked pairwise H2H watchlist (most one-sided pairs first)
    pair_rows: List[Dict[str, Any]] = []
    for a, b, mh, wa, wb, d in valid_pairs:
        wr_a = 100.0 * (wa + 0.5 * d) / mh
        wr_b = 100.0 * (wb + 0.5 * d) / mh
        if wr_a >= wr_b:
            hi_id, lo_id, hi_wr, lo_wr, hi_w, lo_w = a, b, wr_a, wr_b, wa, wb
        else:
            hi_id, lo_id, hi_wr, lo_wr, hi_w, lo_w = b, a, wr_b, wr_a, wb, wa

        hi_g = g_info[hi_id]["wr"]
        lo_g = g_info[lo_id]["wr"]
        hi_lbl = g_info[hi_id]["label"]
        lo_lbl = g_info[lo_id]["label"]

        if hi_wr >= 75.0 or lo_wr <= 25.0:
            sev = "🔴 تضاد قاتل (75%+)"
            ptag = "bad"
            if hi_g > 60.0:
                advice = f"خلل قوة عام: أضعِف بطاقات ({hi_lbl}) من التاب 17 لأنه متفوق عالمياً ({hi_g:.0f}%)"
            elif lo_g < 40.0:
                advice = f"ضعف عام: قوِّ بطاقات ({lo_lbl}) من التاب 17 لأنه ضعيف عالمياً ({lo_g:.0f}%)"
            else:
                advice = f"بطاقة Tech مضادة لـ ({lo_lbl}) تكسر آلية ({hi_lbl}) — لا تضعف الفئة كلها!"
        elif hi_wr >= 65.0:
            sev = "🟠 أفضلية حادة (65–74%)"
            ptag = "tech"
            if hi_g > 60.0 or lo_g < 40.0:
                advice = "راجع المتوسط العام أولاً في التاب 17 ثم راقب التفاعل"
            else:
                advice = f"متوسط الطرفين متزن ({hi_g:.0f}%/{lo_g:.0f}%) — راقب التضاد أو أضف مرونة خفيفة"
        elif hi_wr >= 56.0:
            sev = "🟢 تفاعل صحي (56–64%)"
            ptag = "ideal"
            advice = "مواجهة تنافسية صحية وممتعة (نظام كاونتر متزن — لا تلمسه)"
        else:
            sev = "🟢 متكافئ (50/50)"
            ptag = "ideal"
            advice = "تكافؤ تام بين الطرفين"

        pair_rows.append({
            "hi_id": hi_id,
            "lo_id": lo_id,
            "hi_label": hi_lbl,
            "lo_label": lo_lbl,
            "hi_wr": hi_wr,
            "lo_wr": lo_wr,
            "hi_global": hi_g,
            "lo_global": lo_g,
            "matches": mh,
            "hi_w": hi_w,
            "lo_w": lo_w,
            "draws": d,
            "gap": hi_wr - lo_wr,
            "sev": sev,
            "tag": ptag,
            "advice": advice,
        })

    pair_rows.sort(key=lambda r: (r["hi_wr"], r["gap"], r["matches"]), reverse=True)
    return {
        "min_pair_matches": eff_min,
        "valid_pairs_count": len(valid_pairs),
        "model_rows": model_rows,
        "pair_rows": pair_rows,
    }


class ArchetypeBalanceTab:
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
        self.probe_path = os.path.join(self.store.logs_dir, "balance_probe_v22.json")
        self.probe_data: Optional[Dict[str, Any]] = self._load_probe_snapshot()
        self._probe_running = False

        self.source_var = tk.StringVar(value=rtl("سجلات التدريب الكاملة (كل الـ 32 نموذجاً)"))
        self.chart_mode_var = tk.StringVar(value="Tribe")
        self.probe_status_var = tk.StringVar(value="")
        self.h2h_filter_var = tk.StringVar(value="all")
        self.h2h_cat_var = tk.StringVar(value="All")
        self.h2h_summary_var = tk.StringVar(value=rtl("جاري تحليل الفجوات الثنائية..."))
        self.selected_model_var = tk.StringVar(value="")
        self.selected_verdict_var = tk.StringVar(value=rtl("اضغط على أي نموذج في الجدول لعرض مواجهاته وجهاً لوجه ضد كل الخصوم."))

        self._last_metrics: Dict[str, Any] = {}
        self._h2h_analysis: Dict[str, Any] = {}
        self._model_by_id: Dict[str, Dict[str, Any]] = {}
        self._combo_to_mid: Dict[str, str] = {}
        self._mid_to_combo: Dict[str, str] = {}
        self._selected_mid: str = ROSTER_40[0].model_id if ROSTER_40 else ""

        self._mode_buttons: Dict[str, tk.Button] = {}
        self._h2h_filter_btns: Dict[str, tk.Button] = {}
        self._build_layout()

    def _load_probe_snapshot(self) -> Optional[Dict[str, Any]]:
        if os.path.isfile(self.probe_path):
            try:
                with open(self.probe_path, "r", encoding="utf-8") as f:
                    d = json.load(f)
                if isinstance(d, dict) and d.get("total_matches", 0) > 0:
                    return d
            except Exception:
                pass
        return None

    def _build_layout(self) -> None:
        outer = tk.Frame(self.parent, bg=BG_DARK)
        outer.pack(fill="both", expand=True, padx=8, pady=(2, 6))

        self.scroll_canvas = tk.Canvas(outer, bg=BG_DARK, highlightthickness=0)
        vsb = ttk.Scrollbar(outer, orient="vertical", command=self.scroll_canvas.yview)
        self.scroll_canvas.configure(yscrollcommand=vsb.set)
        vsb.pack(side="left", fill="y")
        self.scroll_canvas.pack(side="right", fill="both", expand=True)

        self.inner = tk.Frame(self.scroll_canvas, bg=BG_DARK)
        self._inner_win = self.scroll_canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.inner.bind("<Configure>", lambda _e: self.scroll_canvas.configure(scrollregion=self.scroll_canvas.bbox("all")))
        self.scroll_canvas.bind("<Configure>", lambda e: self.scroll_canvas.itemconfigure(self._inner_win, width=max(400, e.width)))

        # 1. Hero Score Banner
        hero = tk.Frame(self.inner, bg=BG_CARD, highlightbackground=BG_BORDER, highlightthickness=1, padx=14, pady=10)
        hero.pack(fill="x", pady=(2, 8))
        self.cv_score = tk.Canvas(hero, bg=BG_CARD, height=82, highlightthickness=0)
        self.cv_score.pack(fill="x")
        self.cv_score.bind("<Configure>", lambda _e: self._draw_score_banner())

        # 2. Self-Explanatory 16-Indicator Diagnostic Table
        tbl_panel = self._make_panel(
            self.inner,
            "بطاقة التقييم التفصيلية لمعيار توازن العشائر والعناصر والنماذج (16 مؤشراً — النتيجة + الجيد + المثالي + التشخيص)",
            COL_BLUE,
        )
        tbl_panel.pack(fill="x", pady=(0, 8))

        headers = [
            ("diag", "ماذا يعني الرقم الآن؟ (تشخيص تلقائي)", 375),
            ("status", "التقييم", 96),
            ("good", "الجيد 🟡", 118),
            ("ideal", "المثالي 🟢", 118),
            ("actual", "نتيجتك الحالية", 140),
            ("metric", "المؤشر", 220),
            ("num", "#", 34),
        ]
        self.bal_tree = ttk.Treeview(tbl_panel, columns=tuple(c for c, _, _ in headers), show="headings", height=16)
        for c, txt, w in headers:
            self.bal_tree.heading(c, text=rtl(txt))
            self.bal_tree.column(c, width=w, anchor="e" if c in ("metric", "diag") else "center")

        self.bal_tree.tag_configure("ideal", foreground="#4ADE80", background="#142620")
        self.bal_tree.tag_configure("good", foreground="#FACC15", background="#242116")
        self.bal_tree.tag_configure("bad", foreground="#F87171", background="#29181B")
        self.bal_tree.tag_configure("nodata", foreground="#94A3B8", background=BG_PANEL)

        self.bal_tree.pack(fill="x", padx=8, pady=(2, 8))
        enable_treeview_sorting(self.bal_tree)

        # ==================================================================
        # 3. NEW: Global Average (45-55%) vs Pairwise H2H Extremes Matrix!
        # ==================================================================
        p_h2h_m = self._make_panel(
            self.inner,
            "كاشف الفارق بين المتوسط العام (45%–55%) والتضاد الثنائي (وجهاً لوجه H2H) — القاعدة الذهبية للتوازن",
            COL_PURPLE,
        )
        p_h2h_m.pack(fill="x", pady=(0, 8))

        # Rule callout banner + filter pills
        rule_bar = tk.Frame(p_h2h_m, bg=BG_CARD, padx=10, pady=7)
        rule_bar.pack(fill="x", padx=8, pady=(2, 4))
        tk.Label(
            rule_bar,
            text=rtl(
                "القاعدة: ① لو المتوسط العام خارج 45%–55% ← عدّل بطاقات النموذج من التاب 17  •  "
                "② لو المتوسط العام سليم ولكن توجد خسارة/فوز حاد وجهاً لوجه (75%+/25%−) ← عالجه ببطاقة مضادة (Tech) ولا تضعف الفئة كلها  •  "
                "③ فرق 60%/40% ممتع وصحي ولا تلمسه."
            ),
            bg=BG_CARD, fg=COL_GOLD, font=(FONT_UI, 8, "bold"), anchor="e", justify="right", wraplength=1080,
        ).pack(fill="x")

        fbar = tk.Frame(p_h2h_m, bg=BG_PANEL, padx=8, pady=4)
        fbar.pack(fill="x")

        tk.Label(fbar, text=rtl("تصفية الحالة:"), bg=BG_PANEL, fg=FG_TEXT, font=(FONT_UI, 8, "bold")).pack(side="right", padx=(4, 4))
        filter_defs = [
            ("all", "الكل (32)"),
            ("deadly_h2h", "تضاد قاتل + متوسط متزن 🟣"),
            ("global_out", "شاذ عالمياً >60/<40 🔴"),
            ("balanced", "متوازن مثالياً 🟢"),
        ]
        for fk, flbl in filter_defs:
            btn = tk.Button(
                fbar,
                text=rtl(flbl),
                command=lambda k=fk: self._set_h2h_filter(k),
                bg=COL_BLUE if fk == "all" else BG_CARD,
                fg="#FFFFFF" if fk == "all" else FG_MUTED,
                relief="flat",
                font=(FONT_UI, 8, "bold"),
                padx=8,
                pady=3,
                cursor="hand2",
            )
            btn.pack(side="right", padx=2)
            self._h2h_filter_btns[fk] = btn

        tk.Label(fbar, text=rtl("الفئة:"), bg=BG_PANEL, fg=FG_TEXT, font=(FONT_UI, 8, "bold")).pack(side="right", padx=(14, 4))
        self.h2h_cat_cb = ttk.Combobox(
            fbar,
            textvariable=self.h2h_cat_var,
            values=["All", "Environment", "Tribe", "Playstyle", "Free", "OpenMeta", "Anomaly", "Blitz"],
            state="readonly",
            width=13,
            font=(FONT_UI, 8),
        )
        self.h2h_cat_cb.pack(side="right", padx=4)
        self.h2h_cat_cb.bind("<<ComboboxSelected>>", lambda _e: self._populate_h2h_model_tree())

        tk.Label(
            fbar, textvariable=self.h2h_summary_var, bg=BG_PANEL, fg=COL_CYAN,
            font=(FONT_UI, 8, "bold"), anchor="w",
        ).pack(side="left", padx=4)

        m_fr = tk.Frame(p_h2h_m, bg=BG_PANEL)
        m_fr.pack(fill="both", expand=True, padx=8, pady=(2, 8))

        m_cols = [
            ("decision", "القرار والتشخيص العملي (تاب 17 أم بطاقة Tech؟)", 340),
            ("spread", "اتساع التضاد", 88),
            ("worst", "أضعف مواجهة (تضاد ضده)", 185),
            ("best", "أقوى مواجهة (يسحقها)", 185),
            ("hcnt", "تضادات >=65%", 95),
            ("gstatus", "حالة المتوسط", 112),
            ("gwr", "المتوسط العام", 84),
            ("elo", "ELO", 64),
            ("matches", "المباريات", 74),
            ("model", "النموذج (اضغط للتفاصيل ↓)", 175),
            ("num", "#", 34),
        ]
        self.model_h2h_tree = ttk.Treeview(m_fr, columns=tuple(c for c, _, _ in m_cols), show="headings", height=12)
        for cid, txt, w in m_cols:
            self.model_h2h_tree.heading(cid, text=rtl(txt))
            self.model_h2h_tree.column(
                cid, width=w, minwidth=w, stretch=False,
                anchor="e" if cid in ("decision", "worst", "best", "model") else "center",
            )

        self.model_h2h_tree.tag_configure("ideal", foreground="#4ADE80", background="#142620")
        self.model_h2h_tree.tag_configure("good", foreground="#FACC15", background="#242116")
        self.model_h2h_tree.tag_configure("tech", foreground="#E879F9", background="#271733")
        self.model_h2h_tree.tag_configure("bad", foreground="#F87171", background="#29181B")
        self.model_h2h_tree.tag_configure("weak", foreground="#38BDF8", background="#132332")
        self.model_h2h_tree.tag_configure("nodata", foreground="#94A3B8", background=BG_PANEL)

        vsb_m = ttk.Scrollbar(m_fr, orient="vertical", command=self.model_h2h_tree.yview)
        hsb_m = ttk.Scrollbar(m_fr, orient="horizontal", command=self.model_h2h_tree.xview)
        self.model_h2h_tree.configure(yscrollcommand=vsb_m.set, xscrollcommand=hsb_m.set)
        self.model_h2h_tree._has_hsb = True
        self.model_h2h_tree._hsb_widget = hsb_m
        hsb_m.pack(side="bottom", fill="x")
        vsb_m.pack(side="left", fill="y")
        self.model_h2h_tree.pack(side="right", fill="both", expand=True)
        self.model_h2h_tree.bind("<<TreeviewSelect>>", self._on_model_h2h_selected)
        enable_treeview_sorting(self.model_h2h_tree)

        # ==================================================================
        # 4. Selected Model Opponent Breakdown Chart (Diverging H2H Bars!)
        # ==================================================================
        p_prof = self._make_panel(
            self.inner,
            "مكبّر المواجهات وجهاً لوجه للنموذج المختار: أقوى الخصوم (>50% يميناً) مقابل أشد الخصوم مضادة (<50% يساراً)",
            COL_CYAN,
        )
        p_prof.pack(fill="x", pady=(0, 8))

        sel_bar = tk.Frame(p_prof, bg=BG_PANEL, padx=8, pady=4)
        sel_bar.pack(fill="x")
        tk.Label(sel_bar, text=rtl("اختر النموذج:"), bg=BG_PANEL, fg=COL_GOLD, font=(FONT_UI, 9, "bold")).pack(side="right", padx=(4, 6))
        self.h2h_model_cb = ttk.Combobox(
            sel_bar, textvariable=self.selected_model_var, state="readonly", width=34, font=(FONT_UI, 9),
        )
        self.h2h_model_cb.pack(side="right", padx=4)
        self.h2h_model_cb.bind("<<ComboboxSelected>>", self._on_profile_combo_changed)

        tk.Label(
            sel_bar, textvariable=self.selected_verdict_var, bg=BG_PANEL, fg=FG_TEXT,
            font=(FONT_UI, 8, "bold"), anchor="e", justify="right", wraplength=760,
        ).pack(side="left", fill="x", expand=True, padx=(8, 8))

        self.cv_h2h_profile = tk.Canvas(p_prof, bg=BG_PANEL, height=340, highlightthickness=0)
        self.cv_h2h_profile.pack(fill="both", expand=True, padx=8, pady=(2, 8))
        self.cv_h2h_profile.bind("<Configure>", lambda _e: self._draw_h2h_profile_chart())

        # ==================================================================
        # 5. Top Skewed Pairwise Matchups Watchlist (Head-to-Head Pairs Table)
        # ==================================================================
        p_pairs = self._make_panel(
            self.inner,
            "أخطر المواجهات المباشرة بين كل زوجين (أكثر 40 مواجهة تفاوتاً وجهاً لوجه + التوصية الجاهزة لكل زوج)",
            COL_RED,
        )
        p_pairs.pack(fill="x", pady=(0, 8))

        pr_fr = tk.Frame(p_pairs, bg=BG_PANEL)
        pr_fr.pack(fill="both", expand=True, padx=8, pady=(2, 8))

        pr_cols = [
            ("advice", "التوصية (بطاقة Tech أم تعديل التاب 17 أم لا تلمسه؟)", 340),
            ("sev", "شدة التضاد", 145),
            ("globals", "المتوسط العام للطرفين", 170),
            ("score", "النتيجة %", 110),
            ("matches", "المباريات", 74),
            ("loser", "الخاسر (WR%)", 155),
            ("winner", "المتفوق (WR%)", 155),
            ("num", "#", 34),
        ]
        self.h2h_pairs_tree = ttk.Treeview(pr_fr, columns=tuple(c for c, _, _ in pr_cols), show="headings", height=11)
        for cid, txt, w in pr_cols:
            self.h2h_pairs_tree.heading(cid, text=rtl(txt))
            self.h2h_pairs_tree.column(
                cid, width=w, minwidth=w, stretch=False,
                anchor="e" if cid in ("advice", "winner", "loser", "globals") else "center",
            )

        self.h2h_pairs_tree.tag_configure("bad", foreground="#F87171", background="#29181B")
        self.h2h_pairs_tree.tag_configure("tech", foreground="#FACC15", background="#242116")
        self.h2h_pairs_tree.tag_configure("ideal", foreground="#4ADE80", background="#142620")

        vsb_p = ttk.Scrollbar(pr_fr, orient="vertical", command=self.h2h_pairs_tree.yview)
        hsb_p = ttk.Scrollbar(pr_fr, orient="horizontal", command=self.h2h_pairs_tree.xview)
        self.h2h_pairs_tree.configure(yscrollcommand=vsb_p.set, xscrollcommand=hsb_p.set)
        self.h2h_pairs_tree._has_hsb = True
        self.h2h_pairs_tree._hsb_widget = hsb_p
        hsb_p.pack(side="bottom", fill="x")
        vsb_p.pack(side="left", fill="y")
        self.h2h_pairs_tree.pack(side="right", fill="both", expand=True)
        self.h2h_pairs_tree.bind("<<TreeviewSelect>>", self._on_pair_row_selected)
        enable_treeview_sorting(self.h2h_pairs_tree)

        # 6. Visual Category Charts Stacked Vertically at Full Screen Width
        p_grp = self._make_panel(self.inner, "نسبة الفوز التفصيلية حول خط التوازن 50% (اضغط للتبديل)", COL_GOLD)
        p_grp.pack(fill="x", pady=(0, 8))

        tbar = tk.Frame(p_grp, bg=BG_PANEL, padx=8, pady=2)
        tbar.pack(fill="x")
        modes = [
            ("Tribe", "العشائر (10)"),
            ("Environment", "العناصر (10)"),
            ("Playstyle", "الأساليب (10)"),
            ("Free", "الميتا الحرة (10)"),
            ("Special", "الخاصة (2)"),
            ("Roles", "الأدوار (6)"),
        ]
        for key, lbl in modes:
            btn = tk.Button(
                tbar,
                text=rtl(lbl),
                command=lambda k=key: self._set_chart_mode(k),
                bg=COL_BLUE if key == "Tribe" else BG_CARD,
                fg="#FFFFFF" if key == "Tribe" else FG_MUTED,
                relief="flat",
                font=(FONT_UI, 8, "bold"),
                padx=8,
                pady=2,
                cursor="hand2",
            )
            btn.pack(side="right", padx=2)
            self._mode_buttons[key] = btn

        self.cv_group = tk.Canvas(p_grp, bg=BG_PANEL, height=255, highlightthickness=0)
        self.cv_group.pack(fill="both", expand=True, padx=8, pady=(2, 8))
        self.cv_group.bind("<Configure>", lambda _e: self._draw_group_bars())

        p_ext = self._make_panel(self.inner, "الأقوى (مرشح إضعاف) مقابل الأضعف (مرشح تقوية) + المجموعات الأربع", COL_RED)
        p_ext.pack(fill="x", pady=(0, 8))
        self.cv_extremes = tk.Canvas(p_ext, bg=BG_PANEL, height=275, highlightthickness=0)
        self.cv_extremes.pack(fill="both", expand=True, padx=8, pady=(2, 8))
        self.cv_extremes.bind("<Configure>", lambda _e: self._draw_extremes())

    def _make_panel(self, parent: tk.Widget, title: str, accent: str) -> tk.Frame:
        f = tk.Frame(parent, bg=BG_PANEL, highlightbackground=BG_BORDER, highlightthickness=1)
        hdr = tk.Frame(f, bg=BG_PANEL, padx=10, pady=7)
        hdr.pack(fill="x")
        tk.Frame(hdr, bg=accent, width=4, height=15).pack(side="right", padx=(7, 0))
        tk.Label(hdr, text=rtl(title), bg=BG_PANEL, fg=FG_TEXT, font=(FONT_UI, 9, "bold"), anchor="e", justify="right").pack(side="right")
        return f

    def _set_chart_mode(self, mode: str) -> None:
        self.chart_mode_var.set(mode)
        for k, b in self._mode_buttons.items():
            b.config(bg=COL_BLUE if k == mode else BG_CARD, fg="#FFFFFF" if k == mode else FG_MUTED)
        self._draw_group_bars()

    def _set_h2h_filter(self, fkey: str) -> None:
        self.h2h_filter_var.set(fkey)
        for k, b in self._h2h_filter_btns.items():
            b.config(bg=COL_BLUE if k == fkey else BG_CARD, fg="#FFFFFF" if k == fkey else FG_MUTED)
        self._populate_h2h_model_tree()

    def _on_mousewheel(self, event: tk.Event) -> None:
        try:
            if str(self.parent.winfo_ismapped()) == "1":
                self.scroll_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        except Exception:
            pass

    def _is_probe(self) -> bool:
        return "بطولة" in self.source_var.get()

    def refresh(self) -> None:
        self._compute_and_populate()
        self._populate_h2h_explorers()
        self._draw_score_banner()
        self._draw_h2h_profile_chart()
        self._draw_group_bars()
        self._draw_extremes()

    @staticmethod
    def _grade_range(val: float, ideal_lo: float, ideal_hi: float, good_lo: float, good_hi: float) -> Tuple[str, str, int]:
        if ideal_lo <= val <= ideal_hi:
            return ("🟢 مثالي", "ideal", 100)
        if good_lo <= val <= good_hi:
            return ("🟡 جيد", "good", 72)
        return ("🔴 يحتاج تعديل", "bad", 28)

    @staticmethod
    def _short_model_label(mid: str) -> str:
        return _friendly_model_label(mid)

    def _active_datasets(self) -> Tuple[Dict[str, Dict[str, Any]], Dict[str, Dict[str, Any]], Dict[str, Dict[str, int]], Dict[str, Any], int]:
        """Reads directly from active training store (local or live remote PC #2)."""
        return (
            self.store.roster,
            self.store.head_to_head,
            self.store.card_stats,
            self.store.model_card_stats,
            10,
        )

    def _compute_and_populate(self) -> None:
        self.bal_tree.delete(*self.bal_tree.get_children())
        roster, h2h, cstats, mcs, min_m = self._active_datasets()
        active_specs, is_open_meta = _resolve_active_specs(roster)
        self._h2h_analysis = analyze_global_vs_h2h(roster, h2h)
        self._model_by_id = {r["model_id"]: r for r in self._h2h_analysis["model_rows"]}

        trained: List[Dict[str, Any]] = []
        by_cat: Dict[str, List[Dict[str, Any]]] = {
            "Tribe": [], "Environment": [], "Playstyle": [], "Free": [], "OpenMeta": [], "Anomaly": [], "Blitz": [],
        }
        for mid, cat in active_specs:
            r = roster.get(mid, {})
            m = int(r.get("matches", 0))
            w = int(r.get("wins", 0))
            d = int(r.get("draws", 0))
            elo = float(r.get("elo", 1000.0))
            if m >= min_m:
                item = {
                    "id": mid,
                    "label": self._short_model_label(mid),
                    "cat": cat,
                    "matches": m,
                    "wins": w,
                    "wr": 100.0 * (w + 0.5 * d) / m,
                    "elo": elo,
                }
                trained.append(item)
                by_cat.setdefault(cat, []).append(item)

        if len(trained) < 4:
            self._last_metrics = {"has_data": False, "score": 0, "ideal_cnt": 0, "good_cnt": 0, "bad_cnt": 0, "total_scored": 16}
            std_balance_indicators = [
                (1, "فجوة الفوز بين الـ 10 عشائر (أعلى − أدنى)", "12% فأقل", "12% – 20%"),
                (2, "فجوة الفوز بين الـ 10 عناصر / بيئات", "12% فأقل", "12% – 20%"),
                (3, "فجوة الفوز بين الـ 10 أساليب لعب", "12% فأقل", "12% – 20%"),
                (4, "فجوة الفوز بين النماذج الحرة", "12% فأقل", "12% – 18%"),
                (5, "نسبة النماذج داخل النطاق الصحي (45%–55%)", "70% فأعلى", "50% – 69%"),
                (6, "عدد النماذج المتطرفة (>60% خارق أو <40% ميت)", "0 – 2 نموذج", "3 – 6 نماذج"),
                (7, "الانحراف المعياري لفوز كل النماذج (WR σ)", "5.0% فأقل", "5.0% – 8.0%"),
                (8, "مدى الفارق التنافسي في تصنيف ELO", "220 فأقل", "220 – 380"),
                (9, "توازن الفئات الأربع (عشائر/عناصر/أساليب/حر)", "5.0% فأقل", "5.0% – 9.0%"),
                (10, "توازن قوة بطاقات العشائر الـ 10 (الكتالوج)", "4.0% فأقل", "4.0% – 7.5%"),
                (11, "توازن قوة بطاقات العناصر الـ 10 (الكتالوج)", "4.0% فأقل", "4.0% – 7.5%"),
                (12, "توازن الأدوار القتالية الـ 6 (مهاجم/مدافع/حاجز..)", "4.5% فأقل", "4.5% – 8.5%"),
                (13, "نسبة المواجهات القاتلة أحادية الطرف (>65%)", "15% فأقل", "15% – 30%"),
                (14, "الاعتماد على بطاقة واحدة خارقة (Carry Lift)", "+7.0% فأقل", "+7% – +12%"),
                (15, "عدالة دور البداية (اللاعب الأول P1 مقابل الثاني P2)", "48% – 52%", "46% – 54%"),
                (16, "توازن أنواع البطاقات (وحوش / سحر / عهود / بيئات)", "4.0% فأقل", "4.0% – 8.0%"),
            ]
            for num, m_name, ideal_s, good_s in std_balance_indicators:
                self.bal_tree.insert(
                    "", "end",
                    values=(
                        rtl("بانتظار بيانات تدريب 4+ نماذج لتفعيل قياس التوازن الرياضي."),
                        rtl("بانتظار بيانات"),
                        rtl(good_s),
                        rtl(ideal_s),
                        "--",
                        rtl(m_name),
                        num,
                    ),
                    tags=("nodata",),
                )
            return

        def _spread_info(items: List[Dict[str, Any]]) -> Tuple[float, str, str, float, float]:
            if len(items) < 2:
                return (0.0, "--", "--", 50.0, 50.0)
            hi = max(items, key=lambda x: x["wr"])
            lo = min(items, key=lambda x: x["wr"])
            return (hi["wr"] - lo["wr"], hi["label"], lo["label"], hi["wr"], lo["wr"])

        tr_sp, tr_hi, tr_lo, tr_hw, tr_lw = _spread_info(by_cat["Tribe"])
        el_sp, el_hi, el_lo, el_hw, el_lw = _spread_info(by_cat["Environment"])
        ps_sp, ps_hi, ps_lo, ps_hw, ps_lw = _spread_info(by_cat["Playstyle"])
        free_pool = by_cat["OpenMeta"] if is_open_meta else by_cat["Free"]
        fr_sp, fr_hi, fr_lo, fr_hw, fr_lw = _spread_info(free_pool)

        n_tr = len(trained)
        wrs_all = [x["wr"] for x in trained]
        healthy_cnt = sum(1 for w in wrs_all if 45.0 <= w <= 55.0)
        healthy_pct = 100.0 * healthy_cnt / n_tr
        op_models = [x for x in trained if x["wr"] > 60.0]
        weak_models = [x for x in trained if x["wr"] < 40.0]
        outlier_cnt = len(op_models) + len(weak_models)

        mean_wr = sum(wrs_all) / n_tr
        std_wr = math.sqrt(sum((w - mean_wr) ** 2 for w in wrs_all) / n_tr)

        elos = [x["elo"] for x in trained]
        elo_spread = max(elos) - min(elos)
        elo_top = max(trained, key=lambda x: x["elo"])
        elo_bot = min(trained, key=lambda x: x["elo"])

        cat_avgs: Dict[str, float] = {}
        for ck in ("Tribe", "Environment", "Playstyle", "Free"):
            arr = by_cat[ck]
            if arr:
                cat_avgs[ck] = sum(x["wr"] for x in arr) / len(arr)
        cat_spread = (max(cat_avgs.values()) - min(cat_avgs.values())) if len(cat_avgs) >= 2 else 0.0

        # Catalog-level Tribe / Element / Role / Card-Type Win-Rate balance from card_stats
        tr_c_p, tr_c_w = [0] * 10, [0.0] * 10
        el_c_p, el_c_w = [0] * 10, [0.0] * 10
        rl_c_p, rl_c_w = [0] * 6, [0.0] * 6
        tp_c_p: Dict[str, int] = {"monster": 0, "spell": 0, "covenant": 0, "environment": 0}
        tp_c_w: Dict[str, float] = {"monster": 0.0, "spell": 0.0, "covenant": 0.0, "environment": 0.0}
        for cid_s, st in cstats.items():
            pl = int(st.get("played", 0))
            if pl <= 0:
                continue
            pw = float(st.get("played_wins", 0)) + 0.5 * float(st.get("played_draws", 0))
            c = self.db.cards.get(int(cid_s))
            if not c:
                continue
            if c.type in tp_c_p:
                tp_c_p[c.type] += pl
                tp_c_w[c.type] += pw
            if c.type != "monster":
                continue
            if 0 <= c.tribe < 10:
                tr_c_p[c.tribe] += pl
                tr_c_w[c.tribe] += pw
            if 0 <= c.element < 10:
                el_c_p[c.element] += pl
                el_c_w[c.element] += pw
            if 0 <= c.role < 6:
                rl_c_p[c.role] += pl
                rl_c_w[c.role] += pw

        tr_c_wrs = [(100.0 * tr_c_w[i] / tr_c_p[i], TRIBE_AR.get(TRIBES[i], TRIBES[i]), tr_c_p[i]) for i in range(10) if tr_c_p[i] >= 20]
        el_c_wrs = [(100.0 * el_c_w[i] / el_c_p[i], ELEM_AR.get(ELEMENTS[i], ELEMENTS[i]), el_c_p[i]) for i in range(10) if el_c_p[i] >= 20]
        rl_c_wrs = [(100.0 * rl_c_w[i] / rl_c_p[i], ROLE_AR.get(ROLES[i], ROLES[i]), rl_c_p[i]) for i in range(6) if rl_c_p[i] >= 20]
        tp_c_wrs = [(100.0 * tp_c_w[k] / tp_c_p[k], TYPE_AR.get(k, k), tp_c_p[k]) for k in ("monster", "spell", "covenant", "environment") if tp_c_p[k] >= 20]

        cat_tr_sp = (max(x[0] for x in tr_c_wrs) - min(x[0] for x in tr_c_wrs)) if len(tr_c_wrs) >= 2 else 0.0
        cat_el_sp = (max(x[0] for x in el_c_wrs) - min(x[0] for x in el_c_wrs)) if len(el_c_wrs) >= 2 else 0.0
        cat_rl_sp = (max(x[0] for x in rl_c_wrs) - min(x[0] for x in rl_c_wrs)) if len(rl_c_wrs) >= 2 else 0.0
        cat_tp_sp = (max(x[0] for x in tp_c_wrs) - min(x[0] for x in tp_c_wrs)) if len(tp_c_wrs) >= 2 else 0.0

        # Hard-counter matchups (>65% one-sided) using adaptive H2H analysis (prefers >=20 games)
        h2h_valid = int(self._h2h_analysis.get("valid_pairs_count", 0))
        all_p_rows = self._h2h_analysis.get("pair_rows", [])
        h2h_hard = sum(1 for pr in all_p_rows if pr["hi_wr"] > 65.0)
        worst_h2h = ""
        if all_p_rows:
            top_pr = all_p_rows[0]
            worst_h2h = f"{top_pr['hi_label']} ضد {top_pr['lo_label']} ({top_pr['hi_wr']:.0f}%)"
        hard_cnt_pct = (100.0 * h2h_hard / h2h_valid) if h2h_valid > 0 else 0.0

        # Single-card carry dependency lift from model_card_stats (noise-filtered by proportional min plays)
        lifts: List[Tuple[float, str, str]] = []
        for item in trained:
            mc = mcs.get(item["id"], {})
            if not mc:
                continue
            min_card_plays = max(30, min(150, int(item["matches"] * 0.03)))
            best_lift = 0.0
            best_cid = 0
            for cid_s, arr in mc.items():
                if len(arr) >= 4 and int(arr[2]) >= min_card_plays:
                    c_wr = 100.0 * int(arr[3]) / int(arr[2])
                    lift = c_wr - item["wr"]
                    if lift > best_lift:
                        best_lift = lift
                        best_cid = int(cid_s)
            if best_cid > 0:
                cname = self.db.cards[best_cid].name if best_cid in self.db.cards else f"#{best_cid}"
                lifts.append((best_lift, item["label"], cname))
        avg_carry_lift = (sum(x[0] for x in lifts) / len(lifts)) if lifts else 0.0
        top_carry = max(lifts, key=lambda x: x[0]) if lifts else (0.0, "--", "--")

        # First-Player (P1) vs Second-Player (P2) Fairness from store.excitement
        ex = getattr(self.store, "excitement", {}) or {}
        p1_games = int(ex.get("p1_games", 0))
        p1_wins = int(ex.get("p1_wins", 0))
        p1_pct = (100.0 * p1_wins / p1_games) if p1_games >= 20 else 50.0
        p1_dev = abs(p1_pct - 50.0)

        rows: List[Tuple[int, str, str, str, str, str, str, str, Optional[int]]] = []

        # 1. Tribes Spread
        if is_open_meta:
            rows.append((1, "فجوة الفوز بين الـ 10 عشائر (أعلى − أدنى)", "موجّه 42", "12% فأقل", "12% – 20%", "ℹ️ دوري 42", "خاص بنماذج العشائر الـ 10 في دوري 42 — راجع صف #10 لبطاقات العشائر في الدوري الحر.", "nodata", None))
        else:
            st, tg, pts = self._grade_range(tr_sp, 0.0, 12.0, 0.0, 20.0)
            diag = f"أقوى عشيرة: {tr_hi} ({tr_hw:.1f}%) | أضعف عشيرة: {tr_lo} ({tr_lw:.1f}%)."
            rows.append((1, "فجوة الفوز بين الـ 10 عشائر (أعلى − أدنى)", f"{tr_sp:.1f}%", "12% فأقل", "12% – 20%", st, diag, tg, pts))

        # 2. Elements Spread
        if is_open_meta:
            rows.append((2, "فجوة الفوز بين الـ 10 عناصر / بيئات", "موجّه 42", "12% فأقل", "12% – 20%", "ℹ️ دوري 42", "خاص بنماذج العناصر الـ 10 في دوري 42 — راجع صف #11 لبطاقات العناصر في الدوري الحر.", "nodata", None))
        else:
            st, tg, pts = self._grade_range(el_sp, 0.0, 12.0, 0.0, 20.0)
            diag = f"أقوى عنصر: {el_hi} ({el_hw:.1f}%) | أضعف عنصر: {el_lo} ({el_lw:.1f}%)."
            rows.append((2, "فجوة الفوز بين الـ 10 عناصر / بيئات", f"{el_sp:.1f}%", "12% فأقل", "12% – 20%", st, diag, tg, pts))

        # 3. Playstyles Spread
        if is_open_meta:
            rows.append((3, "فجوة الفوز بين الـ 10 أساليب لعب", "موجّه 42", "12% فأقل", "12% – 20%", "ℹ️ دوري 42", "خاص بنماذج الأساليب الـ 10 في دوري 42 — الدوري الحر يسمح بأي أسلوب.", "nodata", None))
        else:
            st, tg, pts = self._grade_range(ps_sp, 0.0, 12.0, 0.0, 20.0)
            diag = f"أقوى أسلوب: {ps_hi} ({ps_hw:.1f}%) | أضعف أسلوب: {ps_lo} ({ps_lw:.1f}%)."
            rows.append((3, "فجوة الفوز بين الـ 10 أساليب لعب", f"{ps_sp:.1f}%", "12% فأقل", "12% – 20%", st, diag, tg, pts))

        # 4. Free Meta Spread (Free-10 or Open Meta 20)
        st, tg, pts = self._grade_range(fr_sp, 0.0, 12.0, 0.0, 18.0)
        if is_open_meta:
            diag = f"الدوري الحر المفتوح ({len(free_pool)} نموذجاً): أعلى {fr_hi} ({fr_hw:.1f}%) وأدنى {fr_lo} ({fr_lw:.1f}%)."
            m4_lbl = f"فجوة الفوز بين النماذج الحرة المفتوحة ({len(free_pool)} نموذجاً)"
        else:
            diag = f"النماذج الحرة المنفصلة (حر 1–10): أعلى {fr_hi} ({fr_hw:.1f}%) وأدنى {fr_lo} ({fr_lw:.1f}%)."
            m4_lbl = "فجوة الفوز بين النماذج الحرة (نموذج حر 1–10)"
        rows.append((4, m4_lbl, f"{fr_sp:.1f}%", "12% فأقل", "12% – 18%", st, diag, tg, pts))

        # 5. Healthy Band (45%-55%) %
        st, tg, pts = self._grade_range(healthy_pct, 70.0, 100.0, 50.0, 100.0)
        diag = (
            f"توازن ممتاز! {healthy_cnt} من {n_tr} نموذجاً داخل النطاق الصحي (45%–55%)." if tg == "ideal"
            else f"{healthy_cnt} فقط من {n_tr} نموذجاً داخل 45%–55% — الباقي متطرف للأعلى أو الأسفل!"
        )
        rows.append((5, "نسبة النماذج داخل النطاق الصحي (45%–55%)", f"{healthy_pct:.1f}% ({healthy_cnt}/{n_tr})", "70% فأعلى", "50% – 69%", st, diag, tg, pts))

        # 6. Outlier Models (>60% OP or <40% Dead)
        st, tg, pts = self._grade_range(float(outlier_cnt), 0.0, 2.0, 0.0, 6.0)
        diag = (
            f"انضباط ممتاز! لا توجد نماذج خارقة (>60%) أو ميتة (<40%) مزعجة." if outlier_cnt <= 2
            else f"تحذير! يوجد {len(op_models)} نموذج خارق (>60% فوز) و{len(weak_models)} نموذج ضعيف (<40% فوز)!"
        )
        rows.append((6, "عدد النماذج المتطرفة (>60% خارق أو <40% ميت)", f"{outlier_cnt} (OP:{len(op_models)} | ضعيف:{len(weak_models)})", "0 – 2 نموذج", "3 – 6 نماذج", st, diag, tg, pts))

        # 7. Global WR StdDev
        st, tg, pts = self._grade_range(std_wr, 0.0, 5.0, 0.0, 8.0)
        diag = (
            f"تشتت الفوز منخفض جداً (σ = {std_wr:.2f}%) — بيئة تنافسية عادلة جداً." if tg == "ideal"
            else f"تشتت مرتفع بين قوة النماذج (الانحراف المعياري σ = {std_wr:.2f}%)."
        )
        rows.append((7, "الانحراف المعياري لفوز كل النماذج (WR σ)", f"{std_wr:.2f}%", "5.0% فأقل", "5.0% – 8.0%", st, diag, tg, pts))

        # 8. ELO Spread
        st, tg, pts = self._grade_range(elo_spread, 0.0, 220.0, 0.0, 380.0)
        diag = f"أعلى ELO: {elo_top['label']} ({elo_top['elo']:.0f}) | أدنى: {elo_bot['label']} ({elo_bot['elo']:.0f})."
        rows.append((8, "مدى الفارق التنافسي في تصنيف ELO", f"{elo_spread:.0f} نقطة", "220 فأقل", "220 – 380", st, diag, tg, pts))

        # 9. Macro Category Balance (Tribe vs Element vs Playstyle vs Free)
        if is_open_meta:
            rows.append((9, "توازن الفئات الأربع (عشائر/عناصر/أساليب/حر)", "موجّه 42", "5.0% فأقل", "5.0% – 9.0%", "ℹ️ دوري 42", "خاص بمقارنة الفئات الأربع في دوري 42 نموذجاً.", "nodata", None))
        else:
            st, tg, pts = self._grade_range(cat_spread, 0.0, 5.0, 0.0, 9.0)
            c_hi = max(cat_avgs.items(), key=lambda x: x[1]) if cat_avgs else ("--", 50.0)
            c_lo = min(cat_avgs.items(), key=lambda x: x[1]) if cat_avgs else ("--", 50.0)
            cat_tr_ar = {"Tribe": "العشائر", "Environment": "العناصر", "Playstyle": "الأساليب", "Free": "الميتا الحرة"}
            diag = f"متوسط المجموعات: الأعلى {cat_tr_ar.get(c_hi[0], c_hi[0])} ({c_hi[1]:.1f}%) والأدنى {cat_tr_ar.get(c_lo[0], c_lo[0])} ({c_lo[1]:.1f}%)."
            rows.append((9, "توازن الفئات الأربع (عشائر/عناصر/أساليب/حر)", f"فرق {cat_spread:.1f}%", "5.0% فأقل", "5.0% – 9.0%", st, diag, tg, pts))

        # 10. Catalog Tribe Cards WR Spread
        st, tg, pts = self._grade_range(cat_tr_sp, 0.0, 4.0, 0.0, 7.5)
        if tr_c_wrs:
            t_hi = max(tr_c_wrs, key=lambda x: x[0])
            t_lo = min(tr_c_wrs, key=lambda x: x[0])
            diag = f"بطاقات الكتالوج: أعلى عشيرة {t_hi[1]} ({t_hi[0]:.1f}%) وأدنى {t_lo[1]} ({t_lo[0]:.1f}%)."
        else:
            diag = "لا توجد بيانات كروت كافية بعد."
        rows.append((10, "توازن قوة بطاقات العشائر الـ 10 (الكتالوج)", f"فرق {cat_tr_sp:.1f}%", "4.0% فأقل", "4.0% – 7.5%", st, diag, tg, pts))

        # 11. Catalog Element Cards WR Spread
        st, tg, pts = self._grade_range(cat_el_sp, 0.0, 4.0, 0.0, 7.5)
        if el_c_wrs:
            e_hi = max(el_c_wrs, key=lambda x: x[0])
            e_lo = min(el_c_wrs, key=lambda x: x[0])
            diag = f"بطاقات الكتالوج: أعلى عنصر {e_hi[1]} ({e_hi[0]:.1f}%) وأدنى {e_lo[1]} ({e_lo[0]:.1f}%)."
        else:
            diag = "لا توجد بيانات كروت كافية بعد."
        rows.append((11, "توازن قوة بطاقات العناصر الـ 10 (الكتالوج)", f"فرق {cat_el_sp:.1f}%", "4.0% فأقل", "4.0% – 7.5%", st, diag, tg, pts))

        # 12. 6 Combat Roles Card WR Spread
        st, tg, pts = self._grade_range(cat_rl_sp, 0.0, 4.5, 0.0, 8.5)
        if rl_c_wrs:
            r_hi = max(rl_c_wrs, key=lambda x: x[0])
            r_lo = min(rl_c_wrs, key=lambda x: x[0])
            diag = f"الأدوار الستة: الأعلى {r_hi[1]} ({r_hi[0]:.1f}%) والأدنى {r_lo[1]} ({r_lo[0]:.1f}%)."
        else:
            diag = "لا توجد بيانات أدوار كافية بعد."
        rows.append((12, "توازن الأدوار القتالية الـ 6 (مهاجم/مدافع/حاجز..)", f"فرق {cat_rl_sp:.1f}%", "4.5% فأقل", "4.5% – 8.5%", st, diag, tg, pts))

        # 13. Hard-Counter Matchups (>65% WR)
        st, tg, pts = self._grade_range(hard_cnt_pct, 0.0, 15.0, 0.0, 30.0)
        diag = (
            f"تفاعلات عادلة! {h2h_hard} فقط من {h2h_valid} مواجهة مباشرة تجاوزت 65% (أشدها: {worst_h2h})." if h2h_valid > 0 and tg != "bad"
            else (f"تحذير حجر-ورقة-مقص! {hard_cnt_pct:.0f}% من المواجهات أحادية الاتجاه (>65% — أشدها: {worst_h2h})." if h2h_valid > 0 else "لا توجد مواجهات مباشرة مسجلة بعد.")
        )
        rows.append((13, "نسبة المواجهات القاتلة أحادية الطرف (>65%)", f"{hard_cnt_pct:.1f}% ({h2h_hard}/{h2h_valid})", "15% فأقل", "15% – 30%", st, diag, tg, pts))

        # 14. Single-Card Dependency Lift
        st, tg, pts = self._grade_range(avg_carry_lift, 0.0, 7.0, 0.0, 12.0)
        diag = (
            f"فوز جماعي صحي! أقوى ورقة بكل نموذج ترفع فوزه بـ +{avg_carry_lift:.1f}% فقط بالمتوسط." if tg == "ideal"
            else f"اعتماد مرتفع على ورقة واحدة (+{avg_carry_lift:.1f}% بالمتوسط — الأعلى: {top_carry[2]} ترفع {top_carry[1]} بـ +{top_carry[0]:.1f}%!)."
        )
        rows.append((14, "الاعتماد على بطاقة واحدة خارقة (Carry Lift)", f"+{avg_carry_lift:.1f}%", "+7.0% فأقل", "+7% – +12%", st, diag, tg, pts))

        # 15. First-Player (P1) vs Second-Player (P2) Fairness
        if p1_games >= 20:
            st, tg, pts = self._grade_range(p1_dev, 0.0, 2.0, 0.0, 4.0)
            p2_pct = 100.0 - p1_pct
            diag = (
                f"عدالة ممتازة لدور البداية! اللاعب الأول {p1_pct:.1f}% مقابل الثاني {p2_pct:.1f}%." if tg == "ideal"
                else f"أفضلية واضحة للّاعب الأول ({p1_pct:.1f}% مقابل {p2_pct:.1f}% للثاني عبر {p1_games:,}م) — راجع تعويض اللاعب الثاني (بطاقة/مانا إضافية)!"
            )
            rows.append((15, "عدالة دور البداية (اللاعب الأول P1 مقابل الثاني P2)", f"P1: {p1_pct:.1f}%", "48% – 52%", "46% – 54%", st, diag, tg, pts))
        else:
            rows.append((15, "عدالة دور البداية (اللاعب الأول P1 مقابل الثاني P2)", "--", "48% – 52%", "46% – 54%", "بانتظار بيانات", "لا توجد بيانات كافية لقياس أفضلية اللاعب الأول.", "nodata", None))

        # 16. Card-Type Balance (Monster / Spell / Covenant / Environment)
        if len(tp_c_wrs) >= 2:
            st, tg, pts = self._grade_range(cat_tp_sp, 0.0, 4.0, 0.0, 8.0)
            tp_hi = max(tp_c_wrs, key=lambda x: x[0])
            tp_lo = min(tp_c_wrs, key=lambda x: x[0])
            tp_summary = " | ".join(f"{lbl}:{wr:.1f}%" for wr, lbl, _ in sorted(tp_c_wrs, key=lambda x: x[0], reverse=True))
            diag = f"الأنواع الأربعة: الأعلى {tp_hi[1]} ({tp_hi[0]:.1f}%) والأدنى {tp_lo[1]} ({tp_lo[0]:.1f}%) — [{tp_summary}]."
            rows.append((16, "توازن أنواع البطاقات (وحوش / سحر / عهود / بيئات)", f"فرق {cat_tp_sp:.1f}%", "4.0% فأقل", "4.0% – 8.0%", st, diag, tg, pts))
        else:
            rows.append((16, "توازن أنواع البطاقات (وحوش / سحر / عهود / بيئات)", "--", "4.0% فأقل", "4.0% – 8.0%", "بانتظار بيانات", "لا توجد بيانات أنواع بطاقات كافية بعد.", "nodata", None))

        scored_rows = [r for r in rows if r[8] is not None]
        avg_score = int(round(sum(int(r[8]) for r in scored_rows) / len(scored_rows))) if scored_rows else 0
        ideal_cnt = sum(1 for r in scored_rows if r[7] == "ideal")
        good_cnt = sum(1 for r in scored_rows if r[7] == "good")
        bad_cnt = sum(1 for r in scored_rows if r[7] == "bad")

        sorted_all = sorted(trained, key=lambda x: x["wr"], reverse=True)
        role_items = [
            {"label": r_lbl, "wr": r_wr, "matches": r_cnt, "elo": 0.0}
            for (r_wr, r_lbl, r_cnt) in sorted(rl_c_wrs, key=lambda x: x[0], reverse=True)
        ]

        if is_open_meta:
            by_cat["Free"] = list(by_cat["OpenMeta"])
            by_cat["Tribe"] = [
                {"label": t_lbl, "wr": t_wr, "matches": t_cnt, "elo": 0.0}
                for (t_wr, t_lbl, t_cnt) in sorted(tr_c_wrs, key=lambda x: x[0], reverse=True)
            ]
            by_cat["Environment"] = [
                {"label": e_lbl, "wr": e_wr, "matches": e_cnt, "elo": 0.0}
                for (e_wr, e_lbl, e_cnt) in sorted(el_c_wrs, key=lambda x: x[0], reverse=True)
            ]
            if tp_c_wrs:
                cat_avgs = {
                    "Environment": next((w for w, l, _ in tp_c_wrs if l == "بيئات"), 50.0),
                    "Tribe": next((w for w, l, _ in tp_c_wrs if l == "وحوش"), 50.0),
                    "Playstyle": next((w for w, l, _ in tp_c_wrs if l == "سحر"), 50.0),
                    "Free": next((w for w, l, _ in tp_c_wrs if l == "عهود"), 50.0),
                }

        by_cat["Special"] = sorted(by_cat.get("Anomaly", []) + by_cat.get("Blitz", []), key=lambda x: x["wr"], reverse=True)

        self._last_metrics = {
            "has_data": True,
            "is_open_meta": is_open_meta,
            "score": avg_score,
            "ideal_cnt": ideal_cnt,
            "good_cnt": good_cnt,
            "bad_cnt": bad_cnt,
            "total_scored": len(scored_rows),
            "n_models": n_tr,
            "n_roster": len(active_specs),
            "tot_matches": sum(x["matches"] for x in trained) // 2,
            "by_cat": {k: sorted(v, key=lambda x: x["wr"], reverse=True) for k, v in by_cat.items()},
            "roles": role_items,
            "top5": sorted_all[:5],
            "bot5": list(reversed(sorted_all[-5:])),
            "cat_avgs": cat_avgs,
        }

        for num, m_name, act_s, ideal_s, good_s, st_lbl, diag_s, tag, _ in rows:
            self.bal_tree.insert(
                "", "end",
                values=(rtl(diag_s), rtl(st_lbl), rtl(good_s), rtl(ideal_s), rtl(act_s), rtl(m_name), num),
                tags=(tag,),
            )

    # ------------------------------------------------------------------
    # Global vs H2H Explorers & Selection Handlers
    # ------------------------------------------------------------------
    def _populate_h2h_explorers(self) -> None:
        if not self._h2h_analysis:
            roster, h2h, _, _, _ = self._active_datasets()
            self._h2h_analysis = analyze_global_vs_h2h(roster, h2h)
            self._model_by_id = {r["model_id"]: r for r in self._h2h_analysis["model_rows"]}

        an = self._h2h_analysis
        mrows = an["model_rows"]
        deadly_models = sum(1 for r in mrows if r["diag_tag"] == "deadly_h2h")
        global_out = sum(1 for r in mrows if r["diag_tag"] in ("op_global", "weak_global"))
        min_pm = an["min_pair_matches"]
        vp_cnt = an["valid_pairs_count"]
        self.h2h_summary_var.set(
            rtl(f"أزواج فعّالة (>={min_pm}م/زوج): {vp_cnt} | تضاد قاتل بمتوسط سليم: {deadly_models} | شواذ عاماً (>60/<40): {global_out}")
        )

        # Populate Model Combobox
        combo_vals: List[str] = []
        self._combo_to_mid.clear()
        self._mid_to_combo.clear()
        for r in mrows:
            lbl = rtl(f"{r['label']}  ({r['global_wr']:.1f}% | تضاد {r['h2h_spread']:.0f}%)")
            combo_vals.append(lbl)
            self._combo_to_mid[lbl] = r["model_id"]
            self._mid_to_combo[r["model_id"]] = lbl
        self.h2h_model_cb["values"] = combo_vals

        # Pick default interesting model (highest H2H spread among active models if none chosen)
        active = [r for r in mrows if r["opponents"]]
        if self._selected_mid not in self._model_by_id or not self._model_by_id.get(self._selected_mid, {}).get("opponents"):
            if active:
                best_ex = max(active, key=lambda r: (r["deadly_cnt_75"], r["h2h_spread"], r["matches"]))
                self._selected_mid = best_ex["model_id"]
            elif mrows:
                self._selected_mid = mrows[0]["model_id"]

        if self._selected_mid in self._mid_to_combo:
            self.selected_model_var.set(self._mid_to_combo[self._selected_mid])
            self._update_selected_verdict()

        self._populate_h2h_model_tree()
        self._populate_h2h_pairs_tree()

    def _populate_h2h_model_tree(self) -> None:
        self.model_h2h_tree.delete(*self.model_h2h_tree.get_children())
        an = self._h2h_analysis or {}
        mrows = list(an.get("model_rows", []))
        fkey = self.h2h_filter_var.get()
        ckey = self.h2h_cat_var.get()

        filtered: List[Dict[str, Any]] = []
        for r in mrows:
            if ckey != "All" and r["category"] != ckey:
                continue
            if fkey == "deadly_h2h" and r["diag_tag"] != "deadly_h2h":
                continue
            if fkey == "global_out" and r["diag_tag"] not in ("op_global", "weak_global"):
                continue
            if fkey == "balanced" and r["diag_tag"] != "balanced":
                continue
            filtered.append(r)

        # Sort most informative at top: global outliers & deadly H2H first, then H2H spread
        filtered.sort(key=lambda r: (r["deadly_cnt_75"], r["h2h_spread"], abs(r["global_wr"] - 50.0)), reverse=True)

        for idx, r in enumerate(filtered, 1):
            bmu = r["best_mu"]
            wmu = r["worst_mu"]
            best_s = f"{bmu['wr']:.1f}% ضد {bmu['opp_label']} ({bmu['matches']}م)" if bmu else "--"
            worst_s = f"{wmu['wr']:.1f}% ضد {wmu['opp_label']} ({wmu['matches']}م)" if wmu else "--"
            sp_s = f"{r['h2h_spread']:.1f}%" if len(r["opponents"]) >= 2 else "--"
            hcnt_s = f"{r['hard_65']} ({r['deadly_cnt_75']} قاتل)" if r["opponents"] else "--"
            gwr_s = f"{r['global_wr']:.1f}%" if r["matches"] > 0 else "--"
            elo_s = f"{r['elo']:.0f}" if r["matches"] > 0 else "--"
            self.model_h2h_tree.insert(
                "", "end", iid=r["model_id"],
                values=(
                    rtl(r["decision"]),
                    sp_s,
                    rtl(worst_s),
                    rtl(best_s),
                    rtl(hcnt_s),
                    rtl(r["global_status"]),
                    gwr_s,
                    elo_s,
                    f"{r['matches']:,}",
                    rtl(r["label"]),
                    idx,
                ),
                tags=(r["row_tag"],),
            )

    def _populate_h2h_pairs_tree(self) -> None:
        self.h2h_pairs_tree.delete(*self.h2h_pairs_tree.get_children())
        prows = (self._h2h_analysis or {}).get("pair_rows", [])[:40]
        if not prows:
            self.h2h_pairs_tree.insert(
                "", "end",
                values=(
                    rtl("بانتظار لعب مواجهات وجهاً لوجه بين النماذج لعرض أزواج التضاد الثنائي."),
                    rtl("بانتظار بيانات"), "--", "--", "0", "--", "--", 1,
                ),
                tags=("tech",),
            )
            return

        for idx, pr in enumerate(prows, 1):
            iid = f"pair_{idx}_{pr['hi_id']}__{pr['lo_id']}"
            score_s = f"{pr['hi_wr']:.0f}% − {pr['lo_wr']:.0f}%"
            glob_s = f"{pr['hi_global']:.0f}% مقابل {pr['lo_global']:.0f}%"
            self.h2h_pairs_tree.insert(
                "", "end", iid=iid,
                values=(
                    rtl(pr["advice"]),
                    rtl(pr["sev"]),
                    rtl(glob_s),
                    score_s,
                    f"{pr['matches']:,}",
                    rtl(f"{pr['lo_label']} ({pr['lo_wr']:.1f}%)"),
                    rtl(f"{pr['hi_label']} ({pr['hi_wr']:.1f}%)"),
                    idx,
                ),
                tags=(pr["tag"],),
            )

    def _select_model_profile(self, mid: str) -> None:
        if mid not in self._model_by_id:
            return
        self._selected_mid = mid
        if mid in self._mid_to_combo:
            self.selected_model_var.set(self._mid_to_combo[mid])
        self._update_selected_verdict()
        self._draw_h2h_profile_chart()

    def _update_selected_verdict(self) -> None:
        r = self._model_by_id.get(self._selected_mid)
        if not r:
            return
        self.selected_verdict_var.set(
            rtl(f"{r['label']}  |  المتوسط العام: {r['global_wr']:.1f}% ({r['matches']:,}م)  |  {r['decision']}")
        )

    def _on_model_h2h_selected(self, _event: Any) -> None:
        sel = self.model_h2h_tree.selection()
        if sel:
            self._select_model_profile(sel[0])

    def _on_pair_row_selected(self, _event: Any) -> None:
        sel = self.h2h_pairs_tree.selection()
        if not sel:
            return
        iid = sel[0]
        if "__" in iid and iid.startswith("pair_"):
            hi_part = iid.split("__", 1)[0]
            parts = hi_part.split("_", 2)
            if len(parts) == 3:
                self._select_model_profile(parts[2])

    def _on_profile_combo_changed(self, _event: Any) -> None:
        mid = self._combo_to_mid.get(self.selected_model_var.get())
        if mid:
            self._select_model_profile(mid)

    # ------------------------------------------------------------------
    # Selected Model Two-Column Opponent Breakdown Canvas
    # ------------------------------------------------------------------
    def _draw_h2h_profile_chart(self) -> None:
        cv = self.cv_h2h_profile
        cv.delete("all")
        w = max(520, cv.winfo_width())
        h = max(300, cv.winfo_height())

        r = self._model_by_id.get(self._selected_mid)
        if not r or not r.get("opponents"):
            cv.create_text(
                w // 2, h // 2,
                text=rtl("لا توجد مواجهات وجهاً لوجه مسجلة لهذا النموذج بعد — ابدأ الدوري العادل لتظهر النتائج هنا فوراً."),
                fill=COL_GOLD, font=(FONT_UI, 9, "bold"),
            )
            return

        opps = r["opponents"]
        wins_side = [o for o in opps if o["wr"] >= 50.0][:10]  # highest WR first
        loss_side = sorted([o for o in opps if o["wr"] < 50.0], key=lambda o: o["wr"])[:10]  # lowest WR first

        # Top legend
        cv.create_text(
            w - 12, 12,
            text=rtl(f"خصوم يتفوق عليهم ({len([o for o in opps if o['wr'] >= 50.0])})  |  🔴 >=75% سحق  🟠 65–74% أفضلية  🟢 50–64% صحي"),
            anchor="e", fill=COL_GREEN, font=(FONT_UI, 8, "bold"),
        )
        cv.create_text(
            12, 12,
            text=rtl(f"خصوم يخسر أمامهم ({len([o for o in opps if o['wr'] < 50.0])})  |  🔴 <=25% تضاد قاتل  🟡 26–35% مضاد قوي  🔵 36–49% صحي"),
            anchor="w", fill=COL_CYAN, font=(FONT_UI, 8, "bold"),
        )

        mid_x = w // 2
        cv.create_line(mid_x, 26, mid_x, h - 24, fill=BG_BORDER, width=2)

        def _draw_col(items: List[Dict[str, Any]], x_start: int, x_end: int, is_win_side: bool) -> None:
            if not items:
                cx = (x_start + x_end) // 2
                txt = "لا توجد خسائر ثنائية (<50%)" if not is_win_side else "لا توجد انتصارات ثنائية (>=50%)"
                cv.create_text(cx, h // 2, text=rtl(txt), fill=FG_MUTED, font=(FONT_UI, 8))
                return
            lbl_x = x_end - 8
            bar_r = x_end - 132
            bar_l = x_start + 74
            bar_w = max(50, bar_r - bar_l)
            row_h = max(23, (h - 56) // max(1, min(10, len(items))))
            for i, o in enumerate(items[:10]):
                y = 30 + i * row_h
                wr = float(o["wr"])
                if is_win_side:
                    col = COL_RED if wr >= 75.0 else (COL_GOLD if wr >= 65.0 else COL_GREEN)
                    fill_frac = max(0.05, min(1.0, (wr - 50.0) / 50.0))
                else:
                    col = COL_RED if wr <= 25.0 else (COL_GOLD if wr <= 35.0 else COL_CYAN)
                    fill_frac = max(0.05, min(1.0, (50.0 - wr) / 50.0))

                cv.create_text(lbl_x, y + 8, text=rtl(str(o["opp_label"])[:18]), anchor="e", fill=FG_TEXT, font=(FONT_UI, 8, "bold"))
                cv.create_rectangle(bar_l, y + 2, bar_r, y + 14, fill="#1F2736", outline="")
                fw = max(4, int(bar_w * fill_frac))
                if is_win_side:
                    cv.create_rectangle(bar_l, y + 2, bar_l + fw, y + 14, fill=col, outline="")
                else:
                    cv.create_rectangle(bar_r - fw, y + 2, bar_r, y + 14, fill=col, outline="")
                cv.create_text(
                    bar_l - 6, y + 8, text=f"{wr:4.1f}% ({o['matches']}م)", anchor="e", fill=col, font=(FONT_UI, 8, "bold")
                )

        # Right side: favorable matchups; Left side: unfavorable matchups
        _draw_col(wins_side, mid_x + 6, w - 6, True)
        _draw_col(loss_side, 6, mid_x - 6, False)

        # Bottom distribution summary
        healthy_n = sum(1 for o in opps if 40.0 <= o["wr"] <= 60.0)
        adv_n = sum(1 for o in opps if (60.0 < o["wr"] < 75.0) or (25.0 < o["wr"] < 40.0))
        deadly_n = r["deadly_cnt_75"]
        cv.create_text(
            w // 2, h - 10,
            text=rtl(
                f"ملخص مواجهات {r['label']} ({len(opps)} خصم):  🟢 متكافئ/ممتع 40–60%: {healthy_n}  |  "
                f"🟡 أفضلية 61–74% / 26–39%: {adv_n}  |  🔴 تضاد قاتل (>=75% أو <=25%): {deadly_n}"
            ),
            fill=FG_TEXT, font=(FONT_UI, 8, "bold"),
        )

    # ------------------------------------------------------------------
    # Hero Score Banner
    # ------------------------------------------------------------------
    def _draw_score_banner(self) -> None:
        cv = self.cv_score
        cv.delete("all")
        w = max(700, cv.winfo_width())
        h = max(76, cv.winfo_height())

        d = self._last_metrics
        if not d.get("has_data"):
            cv.create_text(w // 2, h // 2, text=rtl("بانتظار بيانات التوازن من التدريب — ابدأ التدريب أو اتصل بالجهاز الثاني!"), fill=COL_GOLD, font=(FONT_UI, 11, "bold"))
            return

        sc = int(d["score"])
        if sc >= 85:
            col, badge = COL_GREEN, "🟢 توازن أسطوري! كل العشائر والعناصر وأساليب اللعب في منافسة شريفة متكافئة"
        elif sc >= 70:
            col, badge = COL_GOLD, "🟡 توازن جيد (يوجد بعض العشائر/العناصر تحتاج تعديلاً طفيفاً)"
        else:
            col, badge = COL_RED, "🔴 فجوة توازن واضحة بين النماذج (راجع قائمة الأقوى للإضعاف والأضعف للتقوية!)"

        cv.create_text(w - 12, 18, text=rtl(f"التقييم العام لمعيار توازن العشائر والعناصر والنماذج:  {sc} / 100%"), anchor="e", fill=FG_TEXT, font=(FONT_UI, 14, "bold"))
        cv.create_text(w - 12, 44, text=rtl(badge), anchor="e", fill=col, font=(FONT_UI, 10, "bold"))
        n_ros = int(d.get("n_roster", 42))
        tot_sc = int(d.get("total_scored", 16))
        cv.create_text(
            w - 12, 66,
            text=rtl(f"المعيار: 🟢 >=85% مثالي | 🟡 70–84% جيد | 🔴 <70% خطر  •  (النماذج المقاسة: {d['n_models']} / {n_ros} • إجمالي المباريات: {d['tot_matches']:,})"),
            anchor="e", fill=FG_MUTED, font=(FONT_UI, 8),
        )

        bar_l, bar_r = 16, min(370, int(w * 0.36))
        bar_w = max(140, bar_r - bar_l)
        cv.create_rectangle(bar_l, 16, bar_r, 34, fill="#242C3D", outline=BG_BORDER)
        fw = int(bar_w * min(100, sc) / 100.0)
        if fw > 0:
            cv.create_rectangle(bar_r - fw, 16, bar_r, 34, fill=col, outline="")
        x70 = bar_r - int(bar_w * 0.70)
        x85 = bar_r - int(bar_w * 0.85)
        cv.create_line(x70, 12, x70, 38, fill=COL_GOLD, width=2)
        cv.create_line(x85, 12, x85, 38, fill=COL_GREEN, width=2)
        cv.create_text(x70, 7, text="70%", fill=COL_GOLD, font=(FONT_UI, 7, "bold"))
        cv.create_text(x85, 7, text="85%", fill=COL_GREEN, font=(FONT_UI, 7, "bold"))

        cv.create_text(
            (bar_l + bar_r) / 2, 54,
            text=rtl(f"🟢 مثالي: {d['ideal_cnt']}/{tot_sc}   •   🟡 جيد: {d['good_cnt']}/{tot_sc}   •   🔴 تعديل: {d['bad_cnt']}/{tot_sc}"),
            fill=FG_TEXT, font=(FONT_UI, 8, "bold"),
        )

    # ------------------------------------------------------------------
    # Chart 1: Interactive 6-Way Breakdown Centered on 50% Balance Line
    # ------------------------------------------------------------------
    def _draw_group_bars(self) -> None:
        cv = self.cv_group
        cv.delete("all")
        w = max(380, cv.winfo_width())
        h = max(210, cv.winfo_height())

        d = self._last_metrics
        if not d.get("has_data"):
            cv.create_text(w // 2, h // 2, text=rtl("لا توجد بيانات بعد."), fill=FG_MUTED, font=(FONT_UI, 9))
            return

        mode = self.chart_mode_var.get()
        items = d["roles"] if mode == "Roles" else d["by_cat"].get(mode, [])
        if not items:
            cv.create_text(w // 2, h // 2, text=rtl("لا توجد بيانات لهذه المجموعة."), fill=FG_MUTED, font=(FONT_UI, 9))
            return

        lbl_x = w - 8
        bar_r = w - 138
        bar_l = 86
        bar_w = max(80, bar_r - bar_l)
        x50 = bar_l + bar_w * 0.50
        x45 = bar_l + bar_w * (45.0 - 20.0) / 60.0
        x55 = bar_l + bar_w * (55.0 - 20.0) / 60.0

        cv.create_rectangle(x45, 16, x55, h - 8, fill="#132620", outline="")
        cv.create_line(x50, 14, x50, h - 8, fill=COL_GOLD, width=1, dash=(3, 3))
        cv.create_text(x50, 7, text="50%", fill=COL_GOLD, font=(FONT_UI, 7, "bold"))
        cv.create_text(bar_l, 7, text="20%", fill=FG_MUTED, font=(FONT_UI, 7))
        cv.create_text(bar_r, 7, text="80%", fill=FG_MUTED, font=(FONT_UI, 7))

        row_h = max(20, (h - 24) // max(1, len(items)))
        for i, it in enumerate(items[:10]):
            y = 18 + i * row_h
            wr = float(it["wr"])
            if 45.0 <= wr <= 55.0:
                col = COL_GREEN
            elif 40.0 <= wr <= 60.0:
                col = COL_GOLD
            else:
                col = COL_RED

            cv.create_text(lbl_x, y + row_h * 0.42, text=rtl(str(it["label"])[:20]), anchor="e", fill=FG_TEXT, font=(FONT_UI, 8, "bold"))
            cv.create_rectangle(bar_l, y + 3, bar_r, y + row_h - 6, fill="#1F2736", outline="")

            clamped = max(20.0, min(80.0, wr))
            px = bar_l + bar_w * (clamped - 20.0) / 60.0
            bx0, bx1 = (min(x50, px), max(x50, px))
            if bx1 - bx0 < 3:
                bx0, bx1 = x50 - 2, x50 + 2
            cv.create_rectangle(bx0, y + 3, bx1, y + row_h - 6, fill=col, outline="")
            cv.create_text(bar_l - 6, y + row_h * 0.42, text=f"{wr:5.1f}%", anchor="e", fill=col, font=(FONT_UI, 8, "bold"))

    # ------------------------------------------------------------------
    # Chart 2: Top 5 Strongest (OP) vs Bottom 5 Weakest + 4-Category Bar
    # ------------------------------------------------------------------
    def _draw_extremes(self) -> None:
        cv = self.cv_extremes
        cv.delete("all")
        w = max(340, cv.winfo_width())
        h = max(230, cv.winfo_height())

        d = self._last_metrics
        if not d.get("has_data"):
            cv.create_text(w // 2, h // 2, text=rtl("لا توجد بيانات ترتيب بعد."), fill=FG_MUTED, font=(FONT_UI, 9))
            return

        mid_x = w // 2
        cv.create_text(w - 10, 12, text=rtl("أقوى 5 نماذج (مرشحة للإضعاف)"), anchor="e", fill=COL_RED, font=(FONT_UI, 8, "bold"))
        for i, it in enumerate(d["top5"]):
            y = 30 + i * 24
            wr = float(it["wr"])
            col = COL_RED if wr > 60.0 else (COL_GOLD if wr > 55.0 else COL_GREEN)
            cv.create_text(w - 10, y, text=rtl(f"{i+1}. {it['label'][:17]}"), anchor="e", fill=FG_TEXT, font=(FONT_UI, 8))
            cv.create_text(mid_x + 8, y, text=f"{wr:.1f}%", anchor="w", fill=col, font=(FONT_UI, 8, "bold"))

        cv.create_line(mid_x, 8, mid_x, 150, fill=BG_BORDER)

        cv.create_text(mid_x - 10, 12, text=rtl("أضعف 5 نماذج (مرشحة للتقوية)"), anchor="e", fill=COL_CYAN, font=(FONT_UI, 8, "bold"))
        for i, it in enumerate(d["bot5"]):
            y = 30 + i * 24
            wr = float(it["wr"])
            col = COL_RED if wr < 40.0 else (COL_GOLD if wr < 45.0 else COL_GREEN)
            cv.create_text(mid_x - 10, y, text=rtl(f"{i+1}. {it['label'][:17]}"), anchor="e", fill=FG_TEXT, font=(FONT_UI, 8))
            cv.create_text(8, y, text=f"{wr:.1f}%", anchor="w", fill=col, font=(FONT_UI, 8, "bold"))

        cv.create_line(10, 158, w - 10, 158, fill=BG_BORDER)
        if d.get("is_open_meta"):
            cv.create_text(w - 10, 171, text=rtl("متوسط فوز أنواع البطاقات الأربع في الدوري الحر (الهدف 50%):"), anchor="e", fill=FG_TEXT, font=(FONT_UI, 8, "bold"))
            cat_defs = [
                ("Tribe", "وحوش", COL_GOLD),
                ("Playstyle", "سحر", COL_PURPLE),
                ("Free", "عهود", COL_BLUE),
                ("Environment", "بيئات", COL_CYAN),
            ]
        else:
            cv.create_text(w - 10, 171, text=rtl("متوسط فوز المجموعات الأربع الكبرى (الهدف 50%):"), anchor="e", fill=FG_TEXT, font=(FONT_UI, 8, "bold"))
            cat_defs = [
                ("Environment", "العناصر (10)", COL_CYAN),
                ("Tribe", "العشائر (10)", COL_GOLD),
                ("Playstyle", "الأساليب (10)", COL_PURPLE),
                ("Free", "الميتا الحرة (10)", COL_BLUE),
            ]
        bar_r = w - 110
        bar_l = 64
        bar_w = max(80, bar_r - bar_l)
        x50 = bar_l + bar_w * 0.50
        cv.create_line(x50, 182, x50, h - 6, fill=COL_GOLD, dash=(2, 2))

        for i, (ck, lbl, col) in enumerate(cat_defs):
            y = 186 + i * 21
            val = float(d["cat_avgs"].get(ck, 50.0))
            cv.create_text(w - 10, y + 6, text=rtl(lbl), anchor="e", fill=FG_TEXT, font=(FONT_UI, 8))
            cv.create_rectangle(bar_l, y + 1, bar_r, y + 12, fill="#1F2736", outline="")
            px = bar_l + bar_w * (max(25.0, min(75.0, val)) - 25.0) / 50.0
            cv.create_rectangle(min(x50, px), y + 1, max(x50, px), y + 12, fill=col, outline="")
            cv.create_text(bar_l - 6, y + 6, text=f"{val:4.1f}%", anchor="e", fill=FG_TEXT, font=(FONT_UI, 8, "bold"))

    # ------------------------------------------------------------------
    # Live V2.2 42-Model Non-Destructive Balance Tournament
    # ------------------------------------------------------------------
    def _start_balance_probe(self) -> None:
        if self._probe_running:
            return
        self._probe_running = True
        self.probe_btn.config(state="disabled", text=rtl("جاري تشغيل بطولة 126 مباراة..."))
        self.probe_status_var.set(rtl("جاري اختبار كل الـ 42 نموذجاً على قوانين V2.2..."))
        threading.Thread(target=self._run_balance_probe_worker, daemon=True).start()

    def _run_balance_probe_worker(self) -> None:
        try:
            from engine.battle_engine import BattleEngine
            from engine.v3_probe_runner import load_v3_probe_decks, load_v3_probe_pilot, run_v3_probe_match

            fresh_db = CardDB()
            decks = load_v3_probe_decks(self.store)
            mids = list(decks.keys())
            if len(mids) < 2:
                raise RuntimeError("تحتاج نموذجين بملف settled_deck.json صالح على الأقل.")

            pilot, pilot_lbl = load_v3_probe_pilot(fresh_db, self.store, deterministic=False)
            rng = random.Random(int(time.time()) & 0xFFFF)
            eng = BattleEngine(fresh_db)

            # Balanced schedule: 3 pairings per model (126 matches across 42 models)
            pairs: List[Tuple[str, str]] = []
            for _ in range(3):
                for m0 in mids:
                    m1 = rng.choice([x for x in mids if x != m0])
                    pairs.append((m0, m1))

            roster_out = {
                m: {"matches": 0, "wins": 0, "losses": 0, "draws": 0, "elo": 1000.0}
                for m in mids
            }
            h2h_out: Dict[str, Dict[str, Any]] = {}
            cstats_out: Dict[str, Dict[str, int]] = {}

            tot_m = len(pairs)
            for idx_m, (m0, m1) in enumerate(pairs):
                res = run_v3_probe_match(eng, decks[m0], decks[m1], pilot, pilot, rng.randrange(1, 10_000_000))

                ra, rb = roster_out[m0], roster_out[m1]
                ra["matches"] += 1
                rb["matches"] += 1
                ea = 1.0 / (1.0 + 10.0 ** ((rb["elo"] - ra["elo"]) / 400.0))
                sa = 1.0 if res.winner == 0 else (0.0 if res.winner == 1 else 0.5)
                ra["elo"] = round(ra["elo"] + 24.0 * (sa - ea), 1)
                rb["elo"] = round(rb["elo"] + 24.0 * ((1.0 - sa) - (1.0 - ea)), 1)
                if res.winner == 0:
                    ra["wins"] += 1; rb["losses"] += 1
                elif res.winner == 1:
                    rb["wins"] += 1; ra["losses"] += 1
                else:
                    ra["draws"] += 1; rb["draws"] += 1

                a, b = (m0, m1) if m0 <= m1 else (m1, m0)
                hk = f"{a}|{b}"
                hr = h2h_out.setdefault(hk, {"a": a, "b": b, "m": 0, "wa": 0, "wb": 0, "d": 0})
                hr["m"] += 1
                if (res.winner == 0 and m0 == a) or (res.winner == 1 and m1 == a):
                    hr["wa"] += 1
                elif res.winner in (0, 1):
                    hr["wb"] += 1
                else:
                    hr["d"] += 1

                for s_i in (0, 1):
                    won_s = (res.winner == s_i)
                    draw_s = (res.winner not in (0, 1))
                    for cid in set(res.telemetry[s_i].cards_played_ids):
                        cs = cstats_out.setdefault(str(cid), {"played": 0, "played_wins": 0, "played_draws": 0})
                        cs["played"] += 1
                        if won_s:
                            cs["played_wins"] += 1
                        elif draw_s:
                            cs["played_draws"] += 1

                if (idx_m + 1) % 25 == 0:
                    self.parent.after(0, lambda k=idx_m + 1, t=tot_m: self.probe_status_var.set(rtl(f"بطولة التوازن V4 ({pilot_lbl}): {k}/{t} مباراة...")))

            payload = {
                "probe_ts": time.strftime("%Y-%m-%d %H:%M:%S"),
                "probe_version": fresh_db.version,
                "total_matches": tot_m,
                "roster": roster_out,
                "head_to_head": h2h_out,
                "card_stats": cstats_out,
            }
            tmp = self.probe_path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(payload, f, indent=2, ensure_ascii=False)
            os.replace(tmp, self.probe_path)

            def _done_ok() -> None:
                self._probe_running = False
                self.probe_btn.config(state="normal", text=rtl("فحص توازن V2.2 لكل الـ 42 نموذجاً (126 مباراة)"))
                self.source_var.set(rtl("بطولة الفحص المباشر V2.2 (كل الـ 42 نموذجاً)"))
                self.refresh()

            self.parent.after(0, _done_ok)
        except Exception as err:
            def _done_err(msg: str = str(err)) -> None:
                self._probe_running = False
                self.probe_btn.config(state="normal", text=rtl("فحص توازن V2.2 لكل الـ 42 نموذجاً (126 مباراة)"))
                self.probe_status_var.set(rtl(f"خطأ بالبطولة: {msg[:50]}"))
            self.parent.after(0, _done_err)
