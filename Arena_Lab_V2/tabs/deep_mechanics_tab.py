# -*- coding: utf-8 -*-
"""
Arena Lab V4.5 — Tab #23: Deep Mechanics & Meta Radar (`deep_mechanics_tab.py`).

Tracks and visualizes 5 deep gameplay balance & meta telemetry pillars collected
live by `BattleEngine` + `StatsStore` (`deep_mechanics_stats.json`):
  1. Hidden Stance A/B Balance (pick ratio A vs B, trigger rate, switch rate, WR delta)
  2. Covenant Reward vs Penalty Balance (free covenants vs suicidal covenants)
  3. Win-More vs Comeback + Opening Hand WR (ahead/even/behind HP state & Opening vs Late Draw)
  4. Per-Turn Mana & Aether Curve (T1..T20 available, spent, wasted, permanent aether, hand size)
  5. Same-Turn Co-Play Combo Radar (card pairs played in the same turn with >= +12% lift)
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Any, Callable, Dict, List, Optional, Tuple

from engine.card_model import CardDB
from trainer.stats_store import StatsStore
from pace_tab import rtl
from arabic_glossary import auto_expand_treeview_columns, enable_treeview_sorting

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
COL_ORANGE = "#F97316"
COL_RED = "#EF4444"
COL_PURPLE = "#A855F7"
FONT_UI = "Segoe UI"


class DeepMechanicsTab:
    """Tab #23: V4.5 Deep Mechanics Telemetry (5 Pillars)."""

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
        self.ctx_filter_var = tk.StringVar(value="all")
        self._build_ui()

    def _card_label(self, cid: int) -> str:
        c = self.db.cards.get(cid)
        if c is None:
            return f"#{cid}"
        return f"#{cid} {c.name}"

    def _make_kpi_card(self, parent: tk.Frame, title: str, accent: str) -> tk.StringVar:
        card = tk.Frame(parent, bg=BG_CARD, highlightbackground=BG_BORDER, highlightthickness=1)
        card.pack(side="right", fill="both", expand=True, padx=4, pady=4)
        tk.Frame(card, bg=accent, height=3).pack(fill="x", side="top")
        tk.Label(card, text=rtl(title), bg=BG_CARD, fg=FG_MUTED, font=(FONT_UI, 9, "bold")).pack(pady=(6, 2))
        var = tk.StringVar(value="—")
        tk.Label(card, textvariable=var, bg=BG_CARD, fg=FG_TEXT, font=(FONT_UI, 13, "bold")).pack(pady=(0, 8))
        return var

    def _make_tree(self, parent: tk.Frame, cols: List[Tuple[str, str, int]]) -> ttk.Treeview:
        wrap = tk.Frame(parent, bg=BG_PANEL)
        wrap.pack(fill="both", expand=True, padx=6, pady=6)
        tree = ttk.Treeview(wrap, columns=[c[0] for c in cols], show="headings", height=18)
        vsb = ttk.Scrollbar(wrap, orient="vertical", command=tree.yview)
        hsb = ttk.Scrollbar(wrap, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        vsb.pack(side="left", fill="y")
        hsb.pack(side="bottom", fill="x")
        tree.pack(side="right", fill="both", expand=True)
        for cid, heading, w in cols:
            tree.heading(cid, text=rtl(heading))
            tree.column(cid, width=w, anchor="center", minwidth=60)
        enable_treeview_sorting(tree)
        return tree

    def _build_ui(self) -> None:
        header = tk.Frame(self.parent, bg=BG_PANEL, highlightbackground=BG_BORDER, highlightthickness=1)
        header.pack(fill="x", padx=8, pady=(8, 4))
        tk.Label(
            header,
            text=rtl("🔬 رادار الميكانيكس العميقة V4.5 — Hidden Stance · العهود · Win-More/Comeback · منحنى المانا · الكومبوهات"),
            bg=BG_PANEL,
            fg=COL_CYAN,
            font=(FONT_UI, 11, "bold"),
        ).pack(side="right", padx=12, pady=8)
        self.status_var = tk.StringVar(value=rtl("المباريات المسجلة بـ V4.5: 0"))
        tk.Label(header, textvariable=self.status_var, bg=BG_PANEL, fg=FG_MUTED, font=(FONT_UI, 9)).pack(side="left", padx=12)

        kpi_row = tk.Frame(self.parent, bg=BG_DARK)
        kpi_row.pack(fill="x", padx=4, pady=2)
        self.kpi_matches = self._make_kpi_card(kpi_row, "مباريات مسجلة (V4.5)", COL_BLUE)
        self.kpi_hs_dead = self._make_kpi_card(kpi_row, "وحوش Stance غير متوازنة", COL_RED)
        self.kpi_cov_alerts = self._make_kpi_card(kpi_row, "عهود مجانية / انتحارية", COL_ORANGE)
        self.kpi_mana_peak_waste = self._make_kpi_card(kpi_row, "ذروة هدر المانا (دور)", COL_GOLD)
        self.kpi_combos = self._make_kpi_card(kpi_row, "كومبوهات ساخنة (+12% Lift)", COL_GREEN)

        self.sub_nb = ttk.Notebook(self.parent)
        self.sub_nb.pack(fill="both", expand=True, padx=8, pady=(4, 8))

        # Sub-tab 1: Hidden Stance A/B
        t1 = tk.Frame(self.sub_nb, bg=BG_DARK)
        self.sub_nb.add(t1, text=rtl("1. خيارات Hidden Stance A/B 🎭"))
        self.hs_tree = self._make_tree(
            t1,
            [
                ("diag", "التشخيص", 145),
                ("wr_diff", "فارق الفوز A-B", 100),
                ("wr_b", "فوز B%", 80),
                ("wr_a", "فوز A%", 80),
                ("sw_rate", "معدل التبديل%", 95),
                ("trig_b", "تفعيل B%", 85),
                ("trig_a", "تفعيل A%", 85),
                ("pick_b", "اختيار B%", 85),
                ("pick_a", "اختيار A%", 85),
                ("arms", "مرات التفعيل", 90),
                ("card", "الوحش (Hidden Stance)", 260),
            ],
        )

        # Sub-tab 2: Covenant Reward vs Penalty
        t2 = tk.Frame(self.sub_nb, bg=BG_DARK)
        self.sub_nb.add(t2, text=rtl("2. ميزان العهود (مكافأة مقابل قيد) ⚖️"))
        self.cov_tree = self._make_tree(
            t2,
            [
                ("diag", "التشخيص", 145),
                ("ratio", "نسبة المكافأة/القيد", 110),
                ("tax", "ضريبة/مباراة", 90),
                ("blocked", "بطاقات محجوبة/مب", 105),
                ("pen", "عقوبات/مباراة", 95),
                ("rew", "مكافآت/مباراة", 95),
                ("turns", "متوسط أدوار نشطة", 105),
                ("wr", "نسبة الفوز%", 85),
                ("games", "مباريات", 75),
                ("card", "بطاقة العهد (Covenant)", 270),
            ],
        )

        # Sub-tab 3: Win-More vs Comeback + Opening Hand
        t3 = tk.Frame(self.sub_nb, bg=BG_DARK)
        self.sub_nb.add(t3, text=rtl("3. Win-More / Comeback ويد البداية 🔄"))
        fbar = tk.Frame(t3, bg=BG_PANEL)
        fbar.pack(fill="x", padx=6, pady=(6, 0))
        for val, lbl in [
            ("all", "الكل"),
            ("comeback", "🔥 منقذ Comeback"),
            ("winmore", "⚠️ فخ Win-More"),
            ("opener", "⭐ نجوم يد البداية"),
        ]:
            tk.Radiobutton(
                fbar,
                text=rtl(lbl),
                variable=self.ctx_filter_var,
                value=val,
                command=self._refresh_card_context,
                bg=BG_PANEL,
                fg=FG_TEXT,
                selectcolor=BG_CARD,
                activebackground=BG_PANEL,
                activeforeground=COL_CYAN,
                font=(FONT_UI, 9, "bold"),
            ).pack(side="right", padx=10, pady=5)
        self.ctx_tree = self._make_tree(
            t3,
            [
                ("tag", "التصنيف", 145),
                ("avg_hp", "متوسط فرق الدم", 100),
                ("behind_wr", "فوز عند التأخر -50", 110),
                ("even_wr", "فوز متكافئ", 90),
                ("ahead_wr", "فوز عند التقدم +50", 110),
                ("open_delta", "أثر يد البداية Δ", 105),
                ("late_wr", "سحب متأخر%", 90),
                ("open_wr", "يد البداية%", 90),
                ("plays", "مرات اللعب", 80),
                ("card", "البطاقة", 260),
            ],
        )

        # Sub-tab 4: Per-Turn Mana & Aether T1..T20
        t4 = tk.Frame(self.sub_nb, bg=BG_DARK)
        self.sub_nb.add(t4, text=rtl("4. منحنى المانا والأثير (T1..T20) 💎"))
        self.mana_canvas = tk.Canvas(t4, bg=BG_PANEL, height=230, highlightthickness=1, highlightbackground=BG_BORDER)
        self.mana_canvas.pack(fill="x", padx=8, pady=(8, 4))
        self.mana_tree = self._make_tree(
            t4,
            [
                ("note", "الملاحظة", 160),
                ("hand", "متوسط اليد", 90),
                ("aether", "متوسط الأثير", 95),
                ("waste_pct", "نسبة الهدر%", 95),
                ("wasted", "مانا مهدرة", 95),
                ("spent", "مانا مصروفة", 95),
                ("avail", "مانا متاحة", 95),
                ("samples", "عينات", 80),
                ("turn", "الدور", 75),
            ],
        )

        # Sub-tab 5: Same-Turn Co-Play Combo Radar
        t5 = tk.Frame(self.sub_nb, bg=BG_DARK)
        self.sub_nb.add(t5, text=rtl("5. رادار الكومبوهات في نفس الدور 💥"))
        self.combo_tree = self._make_tree(
            t5,
            [
                ("alert", "التنبيه", 145),
                ("lift", "قفزة الفوز (Lift)", 110),
                ("exp_wr", "المتوقع منفرداً%", 105),
                ("pair_wr", "فوز الكومبو%", 95),
                ("games", "مرات الاجتماع", 95),
                ("card_b", "البطاقة B", 240),
                ("card_a", "البطاقة A", 240),
            ],
        )

    def refresh(self) -> None:
        dm = getattr(self.store, "deep_mechanics", None) or {}
        tracked = int(dm.get("matches_tracked", 0))
        self.kpi_matches.set(f"{tracked:,}")
        if tracked == 0:
            self.status_var.set(rtl("لا توجد بيانات V4.5 في هذه الطبقة بعد — ستظهر تلقائياً مع أول دورة تدريب أو Final Clean Audit"))
        else:
            self.status_var.set(rtl(f"بيانات V4.5 الحية مفعّلة | المباريات المحلّلة: {tracked:,}"))

        n_hs_dead = self._refresh_hidden_stance(dm)
        n_cov_alerts = self._refresh_covenants(dm)
        self._refresh_card_context(dm)
        peak_waste_lbl = self._refresh_mana_curve(dm)
        n_combos = self._refresh_combos(dm)

        self.kpi_hs_dead.set(str(n_hs_dead))
        self.kpi_cov_alerts.set(str(n_cov_alerts))
        self.kpi_mana_peak_waste.set(peak_waste_lbl)
        self.kpi_combos.set(str(n_combos))

    def _refresh_hidden_stance(self, dm: Dict[str, Any]) -> int:
        self.hs_tree.delete(*self.hs_tree.get_children())
        hs_map = dm.get("hidden_stance") or {}
        rows = []
        dead_cnt = 0
        for cid_s, arr in hs_map.items():
            if not isinstance(arr, list) or len(arr) < 9:
                continue
            cid = int(cid_s)
            arm_a, arm_b, trig_a, trig_b, sw, ga, wa, gb, wb = [int(x) for x in arr[:9]]
            total_arms = arm_a + arm_b
            if total_arms <= 0:
                continue
            pick_a = 100.0 * arm_a / total_arms
            pick_b = 100.0 * arm_b / total_arms
            tr_a = (100.0 * trig_a / arm_a) if arm_a > 0 else 0.0
            tr_b = (100.0 * trig_b / arm_b) if arm_b > 0 else 0.0
            sw_r = (100.0 * sw / max(1, total_arms - 1)) if total_arms > 1 else 0.0
            wr_a = (100.0 * wa / ga) if ga > 0 else 0.0
            wr_b = (100.0 * wb / gb) if gb > 0 else 0.0
            wr_diff = (wr_a - wr_b) if (ga > 0 and gb > 0) else 0.0

            if total_arms >= 10 and pick_a >= 88.0:
                diag = "⚠️ B ميت (يحتاج تقوية)"
                dead_cnt += 1
            elif total_arms >= 10 and pick_b >= 88.0:
                diag = "⚠️ A ميت (يحتاج تقوية)"
                dead_cnt += 1
            elif sw_r >= 25.0:
                diag = "🎯 خداع نشط ومتوازن"
            else:
                diag = "✅ متوازن"

            rows.append((
                total_arms,
                (
                    rtl(diag),
                    f"{wr_diff:+.1f}%",
                    f"{wr_b:.1f}%" if gb else "—",
                    f"{wr_a:.1f}%" if ga else "—",
                    f"{sw_r:.1f}%",
                    f"{tr_b:.1f}%",
                    f"{tr_a:.1f}%",
                    f"{pick_b:.1f}%",
                    f"{pick_a:.1f}%",
                    f"{total_arms:,}",
                    self._card_label(cid),
                ),
            ))
        rows.sort(key=lambda x: x[0], reverse=True)
        for _, vals in rows:
            self.hs_tree.insert("", "end", values=vals)
        auto_expand_treeview_columns(self.hs_tree)
        return dead_cnt

    def _refresh_covenants(self, dm: Dict[str, Any]) -> int:
        self.cov_tree.delete(*self.cov_tree.get_children())
        cov_map = dm.get("covenant_balance") or {}
        rows = []
        alerts = 0
        for cid_s, arr in cov_map.items():
            if not isinstance(arr, list) or len(arr) < 7:
                continue
            cid = int(cid_s)
            g, w, turns, rew, pen, blk, tax = [int(x) for x in arr[:7]]
            if g <= 0:
                continue
            wr = 100.0 * w / g
            avg_t = turns / g
            rew_g = rew / g
            pen_g = pen / g
            blk_g = blk / g
            tax_g = tax / g
            ratio = (rew + 0.5) / (pen + blk + 0.5)

            if g >= 8 and wr >= 60.0 and (pen_g + blk_g) < 0.6:
                diag = "🚨 عهد مجاني (قيد ضعيف)"
                alerts += 1
            elif g >= 8 and wr <= 38.0 and (pen_g + blk_g) >= 2.0:
                diag = "💀 عهد انتحاري (قيد قاتل)"
                alerts += 1
            else:
                diag = "⚖️ متوازن"

            rows.append((
                g,
                (
                    rtl(diag),
                    f"{ratio:.2f}x",
                    f"{tax_g:.1f}",
                    f"{blk_g:.2f}",
                    f"{pen_g:.2f}",
                    f"{rew_g:.2f}",
                    f"{avg_t:.1f}",
                    f"{wr:.1f}%",
                    f"{g:,}",
                    self._card_label(cid),
                ),
            ))
        rows.sort(key=lambda x: x[0], reverse=True)
        for _, vals in rows:
            self.cov_tree.insert("", "end", values=vals)
        auto_expand_treeview_columns(self.cov_tree)
        return alerts

    def _refresh_card_context(self, dm: Optional[Dict[str, Any]] = None) -> None:
        if dm is None:
            dm = getattr(self.store, "deep_mechanics", None) or {}
        self.ctx_tree.delete(*self.ctx_tree.get_children())
        ctx_map = dm.get("card_context") or {}
        flt = self.ctx_filter_var.get()
        rows = []
        for cid_s, arr in ctx_map.items():
            if not isinstance(arr, list) or len(arr) < 12:
                continue
            cid = int(cid_s)
            og, ow, lg, lw, ag, aw, eg, ew, bg, bw, hds, pcnt = [int(x) for x in arr[:12]]
            if pcnt < 3 and (og + lg) < 5:
                continue
            open_wr = (100.0 * ow / og) if og > 0 else 0.0
            late_wr = (100.0 * lw / lg) if lg > 0 else 0.0
            open_delta = (open_wr - late_wr) if (og >= 3 and lg >= 3) else 0.0
            ah_wr = (100.0 * aw / ag) if ag > 0 else 0.0
            ev_wr = (100.0 * ew / eg) if eg > 0 else 0.0
            bh_wr = (100.0 * bw / bg) if bg > 0 else 0.0
            avg_hp = (hds / pcnt) if pcnt > 0 else 0.0

            is_comeback = (bg >= 4 and bh_wr >= 45.0)
            is_winmore = (pcnt >= 5 and avg_hp >= 55.0 and ag > bg * 2 and (bg == 0 or bh_wr < 30.0))
            is_opener = (og >= 5 and open_delta >= 10.0)

            if is_comeback:
                tag = "🔥 منقذ Comeback"
            elif is_winmore:
                tag = "⚠️ فخ Win-More"
            elif is_opener:
                tag = "⭐ نجم يد البداية"
            else:
                tag = "متوازن"

            if flt == "comeback" and not is_comeback:
                continue
            if flt == "winmore" and not is_winmore:
                continue
            if flt == "opener" and not is_opener:
                continue

            rows.append((
                pcnt,
                (
                    rtl(tag),
                    f"{avg_hp:+.0f} HP",
                    f"{bh_wr:.1f}% ({bg})" if bg else "—",
                    f"{ev_wr:.1f}% ({eg})" if eg else "—",
                    f"{ah_wr:.1f}% ({ag})" if ag else "—",
                    f"{open_delta:+.1f}%" if (og >= 3 and lg >= 3) else "—",
                    f"{late_wr:.1f}%" if lg else "—",
                    f"{open_wr:.1f}%" if og else "—",
                    f"{pcnt:,}",
                    self._card_label(cid),
                ),
            ))
        rows.sort(key=lambda x: x[0], reverse=True)
        for _, vals in rows[:300]:
            self.ctx_tree.insert("", "end", values=vals)
        auto_expand_treeview_columns(self.ctx_tree)

    def _refresh_mana_curve(self, dm: Dict[str, Any]) -> str:
        self.mana_tree.delete(*self.mana_tree.get_children())
        self.mana_canvas.delete("all")
        tmc = dm.get("turn_mana_curve") or {}
        avail = tmc.get("avail") or [0] * 20
        spent = tmc.get("spent") or [0] * 20
        aether = tmc.get("aether") or [0] * 20
        hand = tmc.get("hand") or [0] * 20
        cnt = tmc.get("cnt") or [0] * 20

        peak_turn = "—"
        peak_waste = -1.0
        turn_pts: List[Tuple[int, float, float, float]] = []

        for i in range(20):
            c = int(cnt[i]) if i < len(cnt) else 0
            if c <= 0:
                continue
            av = avail[i] / c
            sp = spent[i] / c
            wa = max(0.0, av - sp)
            wpct = (100.0 * wa / av) if av > 0 else 0.0
            ae = aether[i] / c
            hd = hand[i] / c
            if wa > peak_waste:
                peak_waste = wa
                peak_turn = f"T{i+1} ({wa:.1f})"
            if wpct >= 35.0 and hd <= 1.8:
                note = "🔴 فيض مانا + فراغ يد"
            elif wpct >= 35.0:
                note = "🟡 هدر مانا مرتفع"
            elif wpct <= 12.0:
                note = "🟢 كفاءة مانا ممتازة"
            else:
                note = "طبيعي"

            turn_pts.append((i + 1, av, sp, wa))
            self.mana_tree.insert(
                "",
                "end",
                values=(
                    rtl(note),
                    f"{hd:.1f}",
                    f"{ae:.1f}",
                    f"{wpct:.1f}%",
                    f"{wa:.2f}",
                    f"{sp:.2f}",
                    f"{av:.2f}",
                    f"{c:,}",
                    f"T{i+1}",
                ),
            )
        auto_expand_treeview_columns(self.mana_tree)
        self._draw_mana_chart(turn_pts)
        return peak_turn

    def _draw_mana_chart(self, pts: List[Tuple[int, float, float, float]]) -> None:
        c = self.mana_canvas
        w = max(760, c.winfo_width() or 960)
        h = 225
        if not pts:
            c.create_text(w // 2, h // 2, text=rtl("لا توجد بيانات منحنى مانا T1..T20 بعد"), fill=FG_MUTED, font=(FONT_UI, 11))
            return
        max_v = max(1.0, max(p[1] for p in pts))
        pad_l, pad_r, pad_t, pad_b = 42, 24, 26, 30
        plot_w = max(200, w - pad_l - pad_r)
        plot_h = max(80, h - pad_t - pad_b)
        step = plot_w / max(1, len(pts))
        bar_w = max(8, min(28, step * 0.65))

        # Legend
        c.create_rectangle(pad_l, 8, pad_l + 12, 18, fill=COL_CYAN, outline="")
        c.create_text(pad_l + 18, 13, text=rtl("مانا مصروفة"), fill=FG_TEXT, anchor="w", font=(FONT_UI, 8))
        c.create_rectangle(pad_l + 110, 8, pad_l + 122, 18, fill=COL_RED, outline="")
        c.create_text(pad_l + 128, 13, text=rtl("مانا مهدرة"), fill=FG_TEXT, anchor="w", font=(FONT_UI, 8))

        for idx, (turn_num, av, sp, wa) in enumerate(pts):
            cx = pad_l + idx * step + step * 0.5
            x0 = cx - bar_w * 0.5
            x1 = cx + bar_w * 0.5
            y_base = pad_t + plot_h
            h_sp = (sp / max_v) * plot_h
            h_wa = (wa / max_v) * plot_h
            c.create_rectangle(x0, y_base - h_sp, x1, y_base, fill=COL_CYAN, outline="")
            c.create_rectangle(x0, y_base - h_sp - h_wa, x1, y_base - h_sp, fill=COL_RED, outline="")
            c.create_text(cx, y_base + 14, text=f"T{turn_num}", fill=FG_MUTED, font=(FONT_UI, 8))

    def _refresh_combos(self, dm: Dict[str, Any]) -> int:
        self.combo_tree.delete(*self.combo_tree.get_children())
        cp_map = dm.get("coplay_pairs") or {}
        cs_map = self.store.card_stats or {}

        def _solo_wr(cid: int) -> float:
            st = cs_map.get(str(cid))
            if not st:
                return 50.0
            pl = int(st.get("played", 0))
            if pl > 0:
                return 100.0 * int(st.get("played_wins", 0)) / pl
            dr = int(st.get("drafted", 0))
            if dr > 0:
                return 100.0 * int(st.get("wins", 0)) / dr
            return 50.0

        rows = []
        hot_cnt = 0
        for pk, arr in cp_map.items():
            if not isinstance(arr, list) or len(arr) < 2:
                continue
            g, w = int(arr[0]), int(arr[1])
            if g < 5:
                continue
            parts = pk.split("|")
            if len(parts) != 2:
                continue
            ca, cb = int(parts[0]), int(parts[1])
            pair_wr = 100.0 * w / g
            exp_wr = 0.5 * (_solo_wr(ca) + _solo_wr(cb))
            lift = pair_wr - exp_wr
            is_reliable = (g >= 15)
            if not is_reliable:
                alert = "⏳ عينة صغيرة (<15م)"
            elif lift >= 12.0:
                alert = "🚨 كومبو مكسور (+12%)"
                hot_cnt += 1
            elif lift >= 6.0:
                alert = "✨ تآزر قوي"
            elif lift <= -10.0:
                alert = "🔻 تعارض سلبي"
            else:
                alert = "عادي"
            rows.append((
                1 if is_reliable else 0,
                lift,
                g,
                (
                    rtl(alert),
                    f"{lift:+.1f}%",
                    f"{exp_wr:.1f}%",
                    f"{pair_wr:.1f}%",
                    f"{g:,}",
                    self._card_label(cb),
                    self._card_label(ca),
                ),
            ))
        rows.sort(key=lambda x: (x[0], x[1], x[2]), reverse=True)
        for _, _, _, vals in rows[:250]:
            self.combo_tree.insert("", "end", values=vals)
        auto_expand_treeview_columns(self.combo_tree)
        return hot_cnt
