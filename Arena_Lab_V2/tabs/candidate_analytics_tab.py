# -*- coding: utf-8 -*-
"""
Arena Lab V4 — Tab #22: Candidate Deck Evolution, Card Waste Autopsy & Final Audit CI
(`candidate_analytics_tab.py`).

Displays the 3-Layer Analytics Architecture cleanly in Arabic RTL:
  - Layer 2 (Candidate Deck Analytics): `logs_v3_candidates/candidate_summary.json`
      * Mutation Operator ROI (single_guided, combo_2_4, fw_solo, fw_joint, rescue, etc.)
      * Rejection Reasons Breakdown (Stage-1 screened out vs Stage-2 delta/CI)
      * Card Waste & Failure Autopsy (sac_playable, mana_locked, playable_skipped, blocked)
      * Per-Generation DeckSynergyNet Learning Curve (val_mae, waste_loss, write overhead)
      * Top Accepted Swaps vs Worst Rejected Failures
  - Layer 3 (Final Competitive Audit Confidence & External Anchor Gauntlet):
      * Exact 95% Wilson Confidence Interval margins (median & max — never claims 100%)
      * Card Sample Adequacy (>=20 / >=40 / >=100 plays)
      * External Anchor Gauntlet breakdown (4 Canonical + 4 Stratified Random decks)
"""

from __future__ import annotations

import json
import os
import time
import tkinter as tk
from tkinter import ttk
from typing import Any, Callable, Dict, List, Optional

from engine.card_model import CardDB
from trainer.stats_store import StatsStore
from pace_tab import rtl
from arabic_glossary import auto_expand_treeview_columns, enable_treeview_sorting

BG_DARK = "#0F131A"
BG_PANEL = "#171C26"
BG_CARD = "#1D2432"
BG_BORDER = "#2A3346"
BG_INPUT = "#121721"
FG_TEXT = "#EEF2F9"
FG_MUTED = "#94A6C0"

COL_BLUE = "#3B82F6"
COL_CYAN = "#06B6D4"
COL_GREEN = "#10B981"
COL_GOLD = "#F59E0B"
COL_ORANGE = "#F97316"
COL_RED = "#EF4444"
COL_PURPLE = "#A855F7"
FONT_UI = "Segoe UI"

MUTATION_AR: Dict[str, str] = {
    "single_guided": "تبديل ذكي فردي (SynergyNet)",
    "combo_2_4": "طفرة كومبو (2–4 بطاقات)",
    "fw_solo": "تعديل الهيكل (قائد/بيئة/عهد)",
    "fw_joint": "تآزر هيكلي مشترك (قائد+بيئة+وحوش)",
    "copy_consol": "تثبيت النسخ (2x للأقوى)",
    "rescue": "إنقاذ عميق (4–6 بطاقات)",
    "explore_free": "استكشاف حر (UCB)",
    "incumbent": "الديك الأساسي (Incumbent)",
}

REJECT_AR: Dict[str, str] = {
    "accepted": "مقبول ✓",
    "screened_out_stage1": "استُبعد في المرحلة 1 (فرز سريع)",
    "eliminated_stage1_screen": "استُبعد في المرحلة 1 (فرز سريع)",
    "below_min_fitness_delta": "مرفوض: فرق القوة أقل من الحد الأدنى",
    "ci_not_positive": "مرفوض: غير مؤكد إحصائياً (CI)",
    "outperformed_by_sibling": "مرفوض: مرشح آخر تفوق عليه",
}

CARD_TYPE_AR: Dict[str, str] = {
    "monster": "وحش",
    "spell": "سحر",
    "environment": "بيئة",
    "leader": "قائد",
    "covenant": "عهد",
}


def _read_json_safe(path: str) -> Optional[Dict[str, Any]]:
    if not path or not os.path.isfile(path):
        return None
    for _ in range(3):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return data if isinstance(data, dict) else None
        except Exception:
            time.sleep(0.03)
    return None


class CandidateAnalyticsTab:
    """Tab #22: Candidate Deck Analytics, Card Waste Autopsy & Statistical Confidence Dashboard."""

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
        self._is_dirty = False
        self._cached_summary: Dict[str, Any] = {}
        self.swap_filter_var = tk.StringVar(value="all")
        self._build_ui()

    def _active_root(self) -> str:
        logs_dir = os.path.abspath(getattr(self.store, "logs_dir", "") or "")
        if logs_dir:
            return os.path.dirname(logs_dir)
        return os.path.abspath(os.path.dirname(__file__))

    def _build_ui(self) -> None:
        self.scroll_canvas = tk.Canvas(self.parent, bg=BG_DARK, highlightthickness=0, bd=0)
        vsb = ttk.Scrollbar(self.parent, orient="vertical", command=self.scroll_canvas.yview)
        self.scroll_canvas.configure(yscrollcommand=vsb.set)
        vsb.pack(side="left", fill="y")
        self.scroll_canvas.pack(side="right", fill="both", expand=True)

        self.inner = tk.Frame(self.scroll_canvas, bg=BG_DARK, padx=12, pady=10)
        self._inner_win = self.scroll_canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.inner.bind(
            "<Configure>",
            lambda _e: self.scroll_canvas.configure(scrollregion=self.scroll_canvas.bbox("all")),
        )
        self.scroll_canvas.bind(
            "<Configure>",
            lambda e: self.scroll_canvas.itemconfigure(self._inner_win, width=max(900, e.width)),
        )

        # Header
        hdr = tk.Frame(self.inner, bg=BG_PANEL, highlightbackground=BG_BORDER, highlightthickness=1, padx=14, pady=10)
        hdr.pack(fill="x", pady=(0, 8))
        tk.Label(
            hdr,
            text=rtl("🧬 تحليلات المرشحين وتعلّم باني الديكات + موثوقية التدقيق النهائي (V4)"),
            bg=BG_PANEL, fg=FG_TEXT, font=(FONT_UI, 12, "bold"), anchor="e", justify="right",
        ).pack(fill="x")
        self.subtitle_var = tk.StringVar(
            value=rtl("تحليل شامل لكل ديك مرشح (المرحلة 1 و 2)، أسباب القبول والرفض، البطاقات المهدرة، ومنحنى تعلّم DeckSynergyNet.")
        )
        tk.Label(
            hdr,
            textvariable=self.subtitle_var,
            bg=BG_PANEL, fg=FG_MUTED, font=(FONT_UI, 9), anchor="e", justify="right",
        ).pack(fill="x", pady=(2, 0))

        # 6 KPI Cards
        kpi_row = tk.Frame(self.inner, bg=BG_DARK)
        kpi_row.pack(fill="x", pady=(0, 8))
        self._kpi_vars: Dict[str, Tuple[tk.StringVar, tk.StringVar]] = {}
        kpi_specs = [
            ("cands", "إجمالي المرشحين", COL_BLUE),
            ("accept", "نسبة القبول", COL_GREEN),
            ("dev_m", "مباريات التطوير", COL_CYAN),
            ("syn", "ذكاء DeckSynergyNet", COL_PURPLE),
            ("ci95", "هامش الثقة (95% CI)", COL_GOLD),
            ("anchors", "الخصوم الخارجيون", COL_ORANGE),
        ]
        for key, title, accent in kpi_specs:
            card = tk.Frame(kpi_row, bg=BG_CARD, highlightbackground=BG_BORDER, highlightthickness=1, padx=10, pady=8)
            card.pack(side="right", fill="x", expand=True, padx=4)
            tk.Label(card, text=rtl(title), bg=BG_CARD, fg=FG_MUTED, font=(FONT_UI, 8, "bold"), anchor="e").pack(fill="x")
            val_v = tk.StringVar(value="—")
            sub_v = tk.StringVar(value="—")
            tk.Label(card, textvariable=val_v, bg=BG_CARD, fg=accent, font=(FONT_UI, 13, "bold"), anchor="e").pack(fill="x", pady=(2, 0))
            tk.Label(card, textvariable=sub_v, bg=BG_CARD, fg=FG_MUTED, font=(FONT_UI, 8), anchor="e").pack(fill="x")
            self._kpi_vars[key] = (val_v, sub_v)

        # Statistical Confidence & Reject Autopsy Banner
        self.ci_banner_var = tk.StringVar(value=rtl("بانتظار بيانات التدقيق النهائي..."))
        self.ci_banner_lbl = tk.Label(
            self.inner, textvariable=self.ci_banner_var,
            bg="#1E293B", fg="#FDE68A", font=(FONT_UI, 9, "bold"),
            anchor="e", justify="right", padx=12, pady=7,
            highlightbackground="#334155", highlightthickness=1,
        )
        self.ci_banner_lbl.pack(fill="x", pady=(0, 8))

        # Section 1: Mutation Operator ROI Table + Reject Reasons Strip
        self._build_section_title("1. فعالية طفرات بناء الديك (Mutation Operator ROI & أسباب الرفض)")
        self.reject_bar_var = tk.StringVar(value=rtl("توزيع أسباب القرارات: —"))
        tk.Label(
            self.inner, textvariable=self.reject_bar_var,
            bg=BG_PANEL, fg="#CBD5E1", font=(FONT_UI, 9), anchor="e", justify="right", padx=10, pady=5,
        ).pack(fill="x", pady=(0, 4))
        self.mutation_tree = self._create_tree(
            columns=("worst", "best", "s2_delta", "s1_delta", "acc_pct", "acc", "s2", "tried", "mutation"),
            headings=("أسوأ هبوط", "أفضل قفزة", "متوسط Δ (S2)", "متوسط Δ (S1)", "القبول %", "المقبول", "تأهل S2", "المحاولة", "نوع الطفرة"),
            height=7,
        )

        # Section 2: Card Waste & Failure Autopsy Table
        self._build_section_title("2. تشريح البطاقات المهدرة والمحبوسة (Card Waste Autopsy — من card_context)")
        self.waste_tree = self._create_tree(
            columns=("waste_pct", "blocked", "skipped", "mlock", "sac_p", "played", "drawn", "mana", "ctype", "name", "cid"),
            headings=("نسبة الهدر %", "مُعطّلة", "تُركت بلا لعب", "محبوسة بالمانا", "تضحية وهي قابلة", "لُعبت", "سُحبت", "المانا", "النوع", "البطاقة", "#ID"),
            height=11,
        )

        # Section 3: Per-Generation DeckSynergyNet Learning Curve
        self._build_section_title("3. منحنى تعلّم الأجيال (DeckSynergyNet & ExperienceStore — مع تمييز الأجيال الجزئية)")
        self.gen_tree = self._create_tree(
            columns=("elapsed", "io_sec", "explore", "waste_loss", "val_mae", "swaps", "decks", "dev_m", "accepted", "cands", "models", "status", "gen"),
            headings=("المدة (ث)", "عبء الحفظ (ث)", "الاستكشاف %", "Waste Loss", "Val MAE", "الطفرات بالذاكرة", "الديكات (S1+S2)", "مباريات التطوير", "المقبول", "المرشحين", "النماذج", "الحالة / النوع", "الجيل"),
            height=7,
        )

        # Section 4: Top Accepted vs Worst Rejected Swaps Autopsy
        s4_hdr = tk.Frame(self.inner, bg=BG_DARK)
        s4_hdr.pack(fill="x", pady=(10, 4))
        tk.Label(
            s4_hdr, text=rtl("4. مقارنة أبرز الطفرات الناجحة والفاشلة (لماذا نجح ديك أو فشل؟)"),
            bg=BG_DARK, fg=COL_GOLD, font=(FONT_UI, 10, "bold"), anchor="e",
        ).pack(side="right")
        for val, lbl in (("all", "الكل"), ("accepted", "الناجحة فقط"), ("rejected", "الفاشلة فقط")):
            tk.Radiobutton(
                s4_hdr, text=rtl(lbl), variable=self.swap_filter_var, value=val,
                command=self._populate_swaps_tree,
                bg=BG_DARK, fg=FG_TEXT, selectcolor=BG_INPUT, activebackground=BG_DARK, activeforeground=FG_TEXT,
                font=(FONT_UI, 8, "bold"), cursor="hand2",
            ).pack(side="left", padx=6)

        self.swaps_tree = self._create_tree(
            columns=("reason", "delta", "after", "before", "removed", "added", "mut", "model", "gen"),
            headings=("السبب / القرار", "الفرق Δ%", "بعد %", "قبل %", "المحذوف", "المضاف", "الطفرة", "النموذج", "الجيل"),
            height=9,
        )

        # Section 5: External Anchor Gauntlet Breakdown
        self._build_section_title("5. تفصيل الخصوم المرجعيين الخارجيين (External Anchor Gauntlet)")
        self.anchors_tree = self._create_tree(
            columns=("anchor_wr", "roster_wr", "games", "anchor"),
            headings=("فوز الخصم المرجعي %", "فوز ديكات الدوري %", "عدد المباريات", "الخصم المرجعي الخارجي"),
            height=6,
        )

    def _build_section_title(self, title: str) -> None:
        tk.Label(
            self.inner, text=rtl(title),
            bg=BG_DARK, fg=COL_GOLD, font=(FONT_UI, 10, "bold"), anchor="e", justify="right",
        ).pack(fill="x", pady=(10, 4))

    def _create_tree(self, columns: tuple, headings: tuple, height: int = 8) -> ttk.Treeview:
        wrap = tk.Frame(self.inner, bg=BG_PANEL, highlightbackground=BG_BORDER, highlightthickness=1)
        wrap.pack(fill="x", pady=(0, 4))
        tree = ttk.Treeview(wrap, columns=columns, show="headings", height=height)
        vsb = ttk.Scrollbar(wrap, orient="vertical", command=tree.yview)
        hsb = ttk.Scrollbar(wrap, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        for col, head in zip(columns, headings):
            tree.heading(col, text=rtl(head), anchor="e")
            tree.column(col, anchor="e", width=100, minwidth=65, stretch=True)
        vsb.pack(side="left", fill="y")
        hsb.pack(side="bottom", fill="x")
        tree.pack(side="right", fill="both", expand=True)
        enable_treeview_sorting(tree)
        return tree

    def _fmt_cids(self, cids: List[int]) -> str:
        parts = []
        for cid in cids[:4]:
            c = self.db.cards.get(int(cid))
            if c is not None:
                parts.append(f"#{c.id} {c.name[:16]}")
            else:
                parts.append(f"#{cid}")
        if len(cids) > 4:
            parts.append(f"+{len(cids) - 4}")
        return ", ".join(parts) if parts else "—"

    def _populate_swaps_tree(self) -> None:
        for iid in self.swaps_tree.get_children():
            self.swaps_tree.delete(iid)
        csum = self._cached_summary or {}
        flt = self.swap_filter_var.get()
        rows: List[Dict[str, Any]] = []
        if flt in ("all", "accepted"):
            rows.extend(csum.get("top_accepted_swaps") or [])
        if flt in ("all", "rejected"):
            rows.extend(csum.get("top_rejected_swaps") or [])
        rows.sort(key=lambda r: abs(float(r.get("delta_pct", 0.0))), reverse=True)
        for r in rows[:60]:
            d_pct = float(r.get("delta_pct", 0.0))
            reason_k = str(r.get("reason", ""))
            mk = str(r.get("mutation_kind", ""))
            self.swaps_tree.insert(
                "", "end",
                values=(
                    rtl(REJECT_AR.get(reason_k, reason_k)),
                    f"{d_pct:+.2f}%",
                    f"{float(r.get('cand_pct', 0.0)):.1f}%",
                    f"{float(r.get('base_pct', 0.0)):.1f}%",
                    self._fmt_cids(r.get("removed") or []),
                    self._fmt_cids(r.get("added") or []),
                    rtl(MUTATION_AR.get(mk, mk)),
                    str(r.get("model_id", "")),
                    f"G{int(r.get('gen', 0))}",
                ),
            )
        auto_expand_treeview_columns(self.swaps_tree)

    def refresh(self) -> None:
        root_dir = self._active_root()
        cand_path = os.path.join(root_dir, "logs_v3_candidates", "candidate_summary.json")
        bal_path = os.path.join(root_dir, "logs", "v3_deck_league", "balance_report_v3.json")
        audit_path = os.path.join(root_dir, "logs_v3", "final_clean_audit_meta.json")
        if not os.path.isfile(audit_path):
            audit_path = os.path.join(root_dir, "logs", "v3_deck_league", "final_clean_audit_meta.json")

        csum = _read_json_safe(cand_path) or {}
        bal = _read_json_safe(bal_path) or {}
        audit = _read_json_safe(audit_path) or {}
        self._cached_summary = csum

        # Update KPI cards
        tot_c = int(csum.get("total_candidates", 0))
        s1_only = int(csum.get("stage1_only", 0))
        s2_c = int(csum.get("stage2_confirmed", 0))
        acc_c = int(csum.get("accepted_total", 0))
        dev_m = int(csum.get("dev_matches_saved", 0))
        self._kpi_vars["cands"][0].set(f"{tot_c:,}")
        self._kpi_vars["cands"][1].set(rtl(f"S1 فقط: {s1_only:,} | تأهل S2: {s2_c:,}"))

        acc_pct = (100.0 * acc_c / tot_c) if tot_c > 0 else 0.0
        s2_acc_pct = (100.0 * acc_c / s2_c) if s2_c > 0 else 0.0
        self._kpi_vars["accept"][0].set(f"{acc_pct:.1f}%")
        self._kpi_vars["accept"][1].set(rtl(f"مقبول: {acc_c:,} ({s2_acc_pct:.1f}% من S2)"))

        self._kpi_vars["dev_m"][0].set(f"{dev_m:,}")
        self._kpi_vars["dev_m"][1].set(rtl(f"مخزون logs_v3_dev (مضغوط .gz)"))

        syn = bal.get("synergy_net") if isinstance(bal.get("synergy_net"), dict) else {}
        v_mae = syn.get("val_mae")
        w_loss = syn.get("waste_loss")
        n_dk = int(syn.get("n_decks", 0))
        self._kpi_vars["syn"][0].set(f"MAE {v_mae:.4f}" if isinstance(v_mae, (int, float)) else "—")
        self._kpi_vars["syn"][1].set(
            rtl(f"ذاكرة: {n_dk:,} ديك | هدر: {w_loss:.4f}" if isinstance(w_loss, (int, float)) else f"ذاكرة: {n_dk:,} ديك")
        )

        sc = audit.get("statistical_confidence") if isinstance(audit.get("statistical_confidence"), dict) else {}
        med_hw = sc.get("median_model_ci95_halfwidth_pct")
        max_hw = sc.get("max_model_ci95_halfwidth_pct")
        if isinstance(med_hw, (int, float)):
            self._kpi_vars["ci95"][0].set(f"±{med_hw:.2f}%")
            self._kpi_vars["ci95"][1].set(rtl(f"أقصى هامش: ±{max_hw:.2f}% | بطاقات ≥40: {sc.get('cards_ge_40_plays', 0)}"))
        else:
            self._kpi_vars["ci95"][0].set("—")
            self._kpi_vars["ci95"][1].set(rtl("شغّل التدقيق النهائي لحساب 95% CI"))

        anc_wr = audit.get("roster_mean_wr_vs_anchors_pct")
        anc_m = int(audit.get("anchor_matches", 0))
        if isinstance(anc_wr, (int, float)):
            self._kpi_vars["anchors"][0].set(f"{anc_wr:.1f}%")
            self._kpi_vars["anchors"][1].set(rtl(f"مقابل {len(audit.get('anchor_decks_used') or [])} خصوم ({anc_m:,} مباراة)"))
        else:
            self._kpi_vars["anchors"][0].set("—")
            self._kpi_vars["anchors"][1].set(rtl("8 خصوم مرجعيين جاهزين للتدقيق"))

        # Honest Statistical Confidence Banner
        if sc:
            verdict = str(sc.get("verdict", ""))
            v_ar = {
                "strong_statistical_precision": "دقة إحصائية قوية",
                "moderate_statistical_precision": "دقة إحصائية متوسطة",
                "preliminary_increase_audit_passes": "تقييم أولي — يُنصح بزيادة جولات التدقيق",
            }.get(verdict, verdict)
            self.ci_banner_var.set(
                rtl(
                    f"📊 حالة التدقيق النهائي ({v_ar}): هامش ثقة 95% Wilson الوسيط ±{med_hw:.2f}% (الأقصى ±{max_hw:.2f}%) | "
                    f"مباريات الدوري: {audit.get('round_robin_matches', 0):,} + خصوم خارجيون: {anc_m:,} | "
                    f"بطاقات ≥20 لعب: {sc.get('cards_ge_20_plays', 0)} | ≥40: {sc.get('cards_ge_40_plays', 0)} | ≥100: {sc.get('cards_ge_100_plays', 0)} "
                    f"— ملاحظة: الخطأ الإحصائي يتناقص كـ 1/√N ولا يُدَّعى 100% أبداً."
                )
            )
        else:
            self.ci_banner_var.set(
                rtl("ℹ️ لم يُشغَّل التدقيق التنافسي النهائي (Final Clean Audit V4) بعد — البيانات الحالية من مستودع التطوير والمرشحين.")
            )

        # Section 1: Mutation ROI & Reject Reasons
        rej = csum.get("reject_reasons") or {}
        if rej:
            rej_parts = [f"{REJECT_AR.get(k, k)}: {int(v):,}" for k, v in sorted(rej.items(), key=lambda kv: -int(kv[1]))]
            self.reject_bar_var.set(rtl("توزيع قرارات المرشحين:  " + "  |  ".join(rej_parts)))
        else:
            self.reject_bar_var.set(rtl("توزيع قرارات المرشحين: لا توجد بيانات مرشحين بعد — ستظهر تلقائياً مع أول جيل V4."))

        for iid in self.mutation_tree.get_children():
            self.mutation_tree.delete(iid)
        for mk, mv in sorted((csum.get("mutation_roi") or {}).items(), key=lambda kv: -int(kv[1].get("tried", 0))):
            tr = max(1, int(mv.get("tried", 0)))
            s2 = int(mv.get("advanced_s2", 0))
            ac = int(mv.get("accepted", 0))
            avg_s1 = float(mv.get("sum_s1_delta_pct", 0.0)) / tr
            avg_s2 = (float(mv.get("sum_s2_delta_pct", 0.0)) / s2) if s2 > 0 else 0.0
            best_d = float(mv.get("best_delta_pct", 0.0))
            worst_d = float(mv.get("worst_delta_pct", 0.0))
            self.mutation_tree.insert(
                "", "end",
                values=(
                    f"{worst_d:+.2f}%" if worst_d < 900 else "—",
                    f"{best_d:+.2f}%" if best_d > -900 else "—",
                    f"{avg_s2:+.2f}%" if s2 > 0 else "—",
                    f"{avg_s1:+.2f}%",
                    f"{100.0 * ac / tr:.1f}%",
                    f"{ac:,}",
                    f"{s2:,}",
                    f"{tr:,}",
                    rtl(MUTATION_AR.get(mk, mk)),
                ),
            )
        auto_expand_treeview_columns(self.mutation_tree)

        # Section 2: Card Waste & Failure Autopsy
        for iid in self.waste_tree.get_children():
            self.waste_tree.delete(iid)
        waste_rows = []
        for cid_s, cw in (csum.get("card_waste") or {}).items():
            dr = int(cw.get("drawn", 0))
            pl = int(cw.get("played", 0))
            sp = int(cw.get("sac_playable", 0))
            ps = int(cw.get("playable_skipped", 0))
            ml = int(cw.get("mana_locked", 0))
            bl = int(cw.get("blocked", 0))
            if dr <= 0 and (sp + ps + ml + bl) <= 0:
                continue
            waste_score = sp * 4 + ps * 2 + ml + bl
            waste_pct = min(100.0, 100.0 * (sp + max(0, dr - pl)) / max(1, dr))
            waste_rows.append((waste_score, waste_pct, int(cid_s), dr, pl, sp, ml, ps, bl))
        waste_rows.sort(reverse=True)
        for _ws, wpct, cid_i, dr, pl, sp, ml, ps, bl in waste_rows[:120]:
            card = self.db.cards.get(cid_i)
            cname = card.name if card else f"Card #{cid_i}"
            ctype = CARD_TYPE_AR.get(card.type, card.type) if card else "?"
            cmana = str(card.mana) if card else "-"
            self.waste_tree.insert(
                "", "end",
                values=(
                    f"{wpct:.1f}%",
                    f"{bl:,}",
                    f"{ps:,}",
                    f"{ml:,}",
                    f"{sp:,}",
                    f"{pl:,}",
                    f"{dr:,}",
                    cmana,
                    rtl(ctype),
                    cname,
                    f"#{cid_i}",
                ),
            )
        auto_expand_treeview_columns(self.waste_tree)

        # Section 3: Generation Learning Curve (with explicit partial/test generation tagging!)
        tags_path = os.path.join(root_dir, "logs_v3_candidates", "generation_tags.json")
        gen_tags = _read_json_safe(tags_path) or {}
        for iid in self.gen_tree.get_children():
            self.gen_tree.delete(iid)
        for gr in reversed(csum.get("generation_curve") or []):
            vm = gr.get("val_mae")
            wl = gr.get("waste_loss")
            g_num = int(gr.get("generation", 0))
            m_eval = int(gr.get("models_evaluated", 0))
            c_eval = int(gr.get("candidates_evaluated", 0))
            t_info = gen_tags.get(str(g_num)) if isinstance(gen_tags, dict) else None
            if isinstance(t_info, dict) and t_info.get("label_ar"):
                st_lbl = str(t_info["label_ar"])
            elif gr.get("is_partial") or (0 < m_eval < 32):
                st_lbl = f"⚠️ جزئي ({m_eval}/32)"
            elif m_eval >= 32 and c_eval < 320:
                st_lbl = f"🧪 اختبار خفيف ({m_eval}/{m_eval})"
            else:
                st_lbl = f"✓ جيل كامل ({m_eval}/{m_eval})"
            self.gen_tree.insert(
                "", "end",
                values=(
                    f"{float(gr.get('elapsed_sec', 0.0)):.1f}s",
                    f"{float(gr.get('write_overhead_sec', 0.0)):.2f}s",
                    f"{float(gr.get('explore_rate', 0.0)) * 100.0:.1f}%",
                    f"{wl:.4f}" if isinstance(wl, (int, float)) else "—",
                    f"{vm:.4f}" if isinstance(vm, (int, float)) else "—",
                    f"{int(gr.get('exp_swaps', 0)):,}",
                    f"{int(gr.get('exp_decks', 0)):,} ({int(gr.get('exp_stage1_decks', 0))}+{int(gr.get('exp_stage2_decks', 0))})",
                    f"{int(gr.get('dev_matches_saved', 0)):,}",
                    f"{int(gr.get('accepted_swaps', 0)):,}",
                    f"{c_eval:,}",
                    f"{m_eval}",
                    rtl(st_lbl),
                    f"G{g_num}",
                ),
            )
        auto_expand_treeview_columns(self.gen_tree)

        # Section 4: Swaps Autopsy
        self._populate_swaps_tree()

        # Section 5: External Anchor Gauntlet Breakdown
        for iid in self.anchors_tree.get_children():
            self.anchors_tree.delete(iid)
        for a_name, a_st in (audit.get("anchor_breakdown") or {}).items():
            self.anchors_tree.insert(
                "", "end",
                values=(
                    f"{float(a_st.get('anchor_wr_pct', 0.0)):.1f}%",
                    f"{float(a_st.get('roster_wr_vs_anchor_pct', 0.0)):.1f}%",
                    f"{int(a_st.get('games', 0)):,}",
                    a_name,
                ),
            )
        auto_expand_treeview_columns(self.anchors_tree)
