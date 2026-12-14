# -*- coding: utf-8 -*-
"""
Arena Lab V4.5 — Tab #23: Negative Status Effects & DoTs Audit (`status_effects_tab.py`).

Tracks and evaluates every individual negative status effect / debuff across matches:
  - DoTs: Burn, Poison, Bleed, Shifting Curse, Death Prophecy, Shared Pain
  - CC / Lockouts: Freeze, Silence, Root, Disarm, Skill Lock
  - Stat / Vulnerability Debuffs: Weaken, Vulnerable (+50%), ATK Halved, ATK Override 1T, Fate Link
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
FONT_UI = "Segoe UI"

# (key, arabic_name, category, single_role_desc)
STATUS_CATALOG: List[Tuple[str, str, str, str]] = [
    ("burn", "🔥 الحرق (Burn)", "ضرر مستمر (DoT)", "ثابت 6 نهاية الدور على الوحوش والحواجز دون انتقال للقائد"),
    ("poison", "☠️ السم (Poison)", "ضرر مستمر (DoT)", "ثابت 3 نهاية الدور (دائم كالعنة حتى التنقية أو الموت)"),
    ("bleed", "🩸 النزيف (Bleed)", "ضرر هجومي (DoT)", "ثابت 5 وقت الهجوم فقط للوحوش الهجومية (لا يصيب الحواجز)"),
    ("contagion", "🦠 العدوى (Contagion)", "عدوى (DoT)", "ثابت 2 لمدة 4 أدوار وينتقل لجار هجومي (لا يعبر الحواجز، حد 6)"),
    ("shifting_curse", "🕯️ اللعنة المتنقلة (Shifting Curse)", "لعنة (DoT)", "ضرر = سعر استدعاء الوحش وينتقل لوحش آخر بسعره عند الموت"),
    ("death_prophecy", "⏳ نبوءة الموت (Death Prophecy)", "لعنة قاتلة", "إعدام فوري للوحش بعد انتهاء عدّاد الأدوار"),
    ("shared_pain", "⛓️ الألم المشترك (Shared Pain)", "لعنة ربط", "نقل 50% من الضرر الفردي فقط بين وحشين متجاورين"),
    ("vulnerable", "💥 الهشاشة (Vulnerable)", "مضاعف ضرر", "زيادة كل ضرر مباشر وارد على الوحش +50%"),
    ("fate_link", "💀 ربط المصير (Fate Link)", "لعنة ربط", "موت الوحش الحليف يقتل الوحش المرتبط به فوراً"),
    ("freeze", "❄️ التجميد (Freeze)", "تعطيل شامل (CC)", "يمنع الهجوم العادي والمهارات (لا يمنع الارتداد)"),
    ("silence", "🤐 الإسكات (Silence)", "تعطيل قدرات (CC)", "يعطّل الباسيفات والمهارات النشطة (يسمح بالهجوم)"),
    ("disarm", "🛡️ نزع السلاح (Disarm)", "تعطيل هجوم (CC)", "يمنع الهجوم العادي فقط (يسمح بالمهارات)"),
    ("skill_lock", "🔒 قفل المهارات (Skill Lock)", "تعطيل مهارة (CC)", "يمنع المهارات النشطة فقط (لا يؤثر على الباسيف)"),
    ("root", "🌿 التجذير (Root)", "تثبيت خانة (CC)", "يمنع الوحش من تبديل الخانات أو التحرك"),
    ("weaken", "📉 الإضعاف (Weaken)", "تخفيض هجوم", "يخصم قيمة من ATK الوحش لجولة واحدة فقط"),
]


class StatusEffectsTab:
    """Tab #23: Per-Status Negative Effects & DoT Evaluation."""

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
        self._build_ui()

    def _make_kpi_card(self, parent: tk.Frame, title: str, accent: str) -> tk.StringVar:
        card = tk.Frame(parent, bg=BG_CARD, highlightbackground=BG_BORDER, highlightthickness=1)
        card.pack(side="right", fill="both", expand=True, padx=4, pady=4)
        tk.Frame(card, bg=accent, height=3).pack(fill="x", side="top")
        tk.Label(card, text=rtl(title), bg=BG_CARD, fg=FG_MUTED, font=(FONT_UI, 9, "bold")).pack(pady=(6, 2))
        var = tk.StringVar(value="—")
        tk.Label(card, textvariable=var, bg=BG_CARD, fg=FG_TEXT, font=(FONT_UI, 13, "bold")).pack(pady=(0, 8))
        return var

    def _build_ui(self) -> None:
        header = tk.Frame(self.parent, bg=BG_PANEL, highlightbackground=BG_BORDER, highlightthickness=1)
        header.pack(fill="x", padx=8, pady=(8, 4))
        tk.Label(
            header,
            text=rtl("⚠️ تقييم التأثيرات السلبية الـ 16 والـ DoTs — الضرر الفعلي · القتلات · معدل الفوز · التوازن"),
            bg=BG_PANEL,
            fg=COL_GOLD,
            font=(FONT_UI, 11, "bold"),
        ).pack(side="right", padx=12, pady=8)
        self.status_var = tk.StringVar(value=rtl("المباريات المسجلة: 0"))
        tk.Label(header, textvariable=self.status_var, bg=BG_PANEL, fg=FG_MUTED, font=(FONT_UI, 9)).pack(side="left", padx=12)

        kpi_row = tk.Frame(self.parent, bg=BG_DARK)
        kpi_row.pack(fill="x", padx=4, pady=2)
        self.kpi_applied = self._make_kpi_card(kpi_row, "إجمالي مرات التطبيق", COL_BLUE)
        self.kpi_dmg = self._make_kpi_card(kpi_row, "إجمالي ضرر التأثيرات", COL_RED)
        self.kpi_kills = self._make_kpi_card(kpi_row, "إجمالي قتلات التأثيرات", COL_ORANGE)
        self.kpi_top_dot = self._make_kpi_card(kpi_row, "أقوى DoT (ضرر/تطبيق)", COL_GREEN)
        self.kpi_weak_dot = self._make_kpi_card(kpi_row, "أضعف DoT (ضرر/تطبيق)", COL_CYAN)

        wrap = tk.Frame(self.parent, bg=BG_PANEL, highlightbackground=BG_BORDER, highlightthickness=1)
        wrap.pack(fill="both", expand=True, padx=8, pady=(4, 8))
        cols = [
            ("name", "التأثير السلبي", 210),
            ("cat", "التصنيف", 130),
            ("games", "مباريات التفعيل", 105),
            ("wr", "معدل الفوز %", 95),
            ("applied", "مرات التطبيق", 100),
            ("dmg", "إجمالي الضرر", 105),
            ("avg_dmg", "ضرر / تطبيق", 100),
            ("kills", "القتلات", 80),
            ("role", "الوظيفة الوحيدة المحددة", 290),
            ("verdict", "التقييم", 110),
        ]
        self.tree = ttk.Treeview(wrap, columns=[c[0] for c in cols], show="headings", height=19)
        vsb = ttk.Scrollbar(wrap, orient="vertical", command=self.tree.yview)
        hsb = ttk.Scrollbar(wrap, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        vsb.pack(side="left", fill="y")
        hsb.pack(side="bottom", fill="x")
        self.tree.pack(side="right", fill="both", expand=True)
        for cid, heading, w in cols:
            self.tree.heading(cid, text=rtl(heading))
            self.tree.column(cid, width=w, anchor="center", minwidth=60)
        enable_treeview_sorting(self.tree)

        self.tree.tag_configure("strong", foreground="#4ADE80")
        self.tree.tag_configure("balanced", foreground="#E2E8F0")
        self.tree.tag_configure("weak", foreground="#FBBF24")
        self.tree.tag_configure("unused", foreground="#94A3B8")

    def refresh(self) -> None:
        dm = getattr(self.store, "deep_mechanics", None) or {}
        se_map: Dict[str, List[int]] = dm.get("status_effects") or {}
        matches_n = int(dm.get("matches_tracked", 0))
        self.status_var.set(rtl(f"المباريات المسجلة: {matches_n:,}"))

        for iid in self.tree.get_children():
            self.tree.delete(iid)

        tot_app = 0
        tot_dmg = 0
        tot_kills = 0
        dot_scores: List[Tuple[float, str]] = []

        for key, ar_name, cat, role_desc in STATUS_CATALOG:
            arr = se_map.get(key) or [0, 0, 0, 0, 0]
            g, w, app, dmg, kills = (int(arr[0]), int(arr[1]), int(arr[2]), int(arr[3]), int(arr[4]))
            tot_app += app
            tot_dmg += dmg
            tot_kills += kills
            wr = (100.0 * w / g) if g > 0 else 0.0
            avg_d = (float(dmg) / app) if app > 0 else 0.0
            is_dot = "DoT" in cat or key in ("death_prophecy", "shared_pain", "vulnerable", "fate_link")
            if is_dot and app >= 10:
                dot_scores.append((avg_d, ar_name))

            if app == 0:
                verdict = "لم يُسجل بعد"
                tag = "unused"
            elif is_dot:
                if avg_d >= 12.0 or wr >= 54.0:
                    verdict = "🔥 قوي جداً"
                    tag = "strong"
                elif avg_d <= 4.0 and wr < 47.0:
                    verdict = "⚠️ ضعيف"
                    tag = "weak"
                else:
                    verdict = "✅ متوازن"
                    tag = "balanced"
            else:
                if wr >= 54.0:
                    verdict = "🔥 مؤثر جداً"
                    tag = "strong"
                elif wr <= 45.0:
                    verdict = "⚠️ ضعيف"
                    tag = "weak"
                else:
                    verdict = "✅ متوازن"
                    tag = "balanced"

            self.tree.insert(
                "",
                "end",
                values=(
                    rtl(ar_name),
                    rtl(cat),
                    f"{g:,}",
                    f"{wr:.1f}%" if g > 0 else "—",
                    f"{app:,}",
                    f"{dmg:,}" if dmg > 0 else "0",
                    f"{avg_d:.1f}" if (app > 0 and dmg > 0) else "—",
                    f"{kills:,}",
                    rtl(role_desc),
                    rtl(verdict),
                ),
                tags=(tag,),
            )

        self.kpi_applied.set(f"{tot_app:,}")
        self.kpi_dmg.set(f"{tot_dmg:,}")
        self.kpi_kills.set(f"{tot_kills:,}")
        if dot_scores:
            dot_scores.sort(key=lambda x: x[0], reverse=True)
            top_v, top_n = dot_scores[0]
            low_v, low_n = dot_scores[-1]
            self.kpi_top_dot.set(rtl(f"{top_n.split('(')[0].strip()} ({top_v:.1f})"))
            self.kpi_weak_dot.set(rtl(f"{low_n.split('(')[0].strip()} ({low_v:.1f})"))
        else:
            self.kpi_top_dot.set("—")
            self.kpi_weak_dot.set("—")
        auto_expand_treeview_columns(self.tree)
