# -*- coding: utf-8 -*-
"""
Arena Lab V4.7 — Tab #23: Official Effects Charter & Status Audit (`status_effects_tab.py`).

Synced 100% with `Docs/effects_charter.json` and `battle_engine.py`:
  - View 1: All 17 Official Negative Statuses (Burn, Poison, Bleed, Contagion, Freeze, Sleep,
    Silence, Disarm, Skill Lock, Root, Blind, Weaken, Vulnerable, Anti-Heal, Death Prophecy,
    Shared Pain, Fate Link) + Sleep Wake (+40%) + Berserk / Berserk Recoil.
    (Deprecated `shifting_curse` removed!)
  - View 2: Live Card-Telemetry Audit of all 30 Positive Statuses & 5 Commander States directly
    from `Docs/effects_charter.json` (Card Count, Drafted, Played, Play WR%, Verdict).
"""

from __future__ import annotations

import json
import os
import tkinter as tk
from tkinter import ttk
from typing import Any, Callable, Dict, List, Optional, Tuple

from engine.card_model import CardDB, CardDef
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

CHARTER_JSON_PATH = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..", "Docs", "effects_charter.json")
)

# Official 17 Negative Statuses (from Docs/effects_charter.json) + Sleep Wake & Berserk telemetry
# (key, arabic_name, category, charter_rule_desc)
STATUS_CATALOG: List[Tuple[str, str, str, str]] = [
    ("burn", "🔥 الحرق (Burn)", "ضرر مستمر (DoT)", "ثابت 6 ضرر × 2 دور (نهاية الدور على الوحوش والحواجز)"),
    ("poison", "☠️ السم (Poison)", "ضرر مستمر (DoT)", "ثابت 3 ضرر دائم نهاية الدور حتى التنقية أو الموت"),
    ("bleed", "🩸 النزيف (Bleed)", "ضرر هجومي (DoT)", "ثابت 5 ضرر × 3 أدوار عند الهجوم فقط (لا يصيب الحواجز)"),
    ("contagion", "🦠 العدوى (Contagion)", "عدوى (DoT)", "ثابت 2 ضرر × 4 أدوار وينتقل للمجاورين (حد أقصى 6)"),
    ("freeze", "❄️ التجميد (Freeze)", "تعطيل شامل (CC)", "منع الهجوم والمهارات النشطة (1–2 دور) — عنصر الجليد فقط"),
    ("sleep", "😴 النوم (Sleep)", "تعطيل + استيقاظ (CC)", "نائم لا يهاجم ولا يفعّل مهارة — يستيقظ عند الضرب بـ +40% ضرر"),
    ("sleep_wake", "💥 استيقاظ النوم (+40%)", "ضرر استيقاظ", "الضرر الإضافي الفعلي الناتج عن كسر النوم (+40%)"),
    ("silence", "🤐 الإسكات (Silence)", "تعطيل قدرات (CC)", "تعطيل الباسف والمهارات والـ Last Breath (1–2 دور)"),
    ("disarm", "🛡️ نزع السلاح (Disarm)", "تعطيل هجوم (CC)", "منع الهجوم العادي فقط مع السماح بالمهارات (1–2 دور)"),
    ("skill_lock", "🔒 قفل المهارات (Skill Lock)", "تعطيل مهارة (CC)", "منع المهارات النشطة فقط مع بقاء الباسف والهجوم (1–2 دور)"),
    ("root", "🌿 التجذير (Root)", "تثبيت خانة (CC)", "منع الإرجاع لليد والتحريك وتبديل الخانات (1–2 دور)"),
    ("blind", "🕶️ العمى (Blind)", "تعطيل هدف (CC)", "يجبر الوحش على توجيه هجومه العادي لهدف عشوائي (1–2 دور)"),
    ("weaken", "📉 الإضعاف (Weaken)", "تخفيض هجوم", "يخفض هجوم الوحش بقيمة متحركة حسب البطاقة"),
    ("vulnerable", "🎯 الهشاشة (Vulnerable)", "مضاعف ضرر", "ثابت +50% ضرر مباشر مستلم"),
    ("anti_heal", "🚫 منع الشفاء (Anti-Heal)", "منع شفاء", "يمنع الشفاء عن الوحش أو القائد لمدة (1–2 دور)"),
    ("death_prophecy", "⏳ نبوءة الموت (Death Prophecy)", "لعنة قاتلة", "إعدام فوري للوحش بعد مرور دورين"),
    ("shared_pain", "⛓️ الألم المشترك (Shared Pain)", "لعنة ربط", "مشاركة 50% من الضرر الفردي بين وحشين متجاورين"),
    ("fate_link", "💀 ربط المصير (Fate Link)", "لعنة ربط", "موت متبادل فوري عند موت أحد الوحشين المرتبطين"),
    ("berserk", "💢 الهائج (Berserk)", "حالة قتالية خاصة", "مضاعفة الهجوم مع فقدان التحكم والارتداد الذاتي"),
    ("berserk_recoil", "💢 ارتداد الهائج", "ضرر ارتداد", "الضرر الذاتي الفعلي الناتج عن حالة الهائج"),
]


class StatusEffectsTab:
    """Tab #23: Official 17 Negative Statuses + Positive/Commander Charter Live Audit."""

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
        self._active_view = "negative"
        self._view_btns: Dict[str, tk.Button] = {}
        self._charter_cache: Optional[Dict[str, Any]] = None
        self._card_blobs: Dict[int, str] = self._build_card_blobs()
        self._build_ui()

    def _build_card_blobs(self) -> Dict[int, str]:
        blobs: Dict[int, str] = {}
        for cid, c in self.db.cards.items():
            parts = [
                str(c.passives or ""),
                str(c.actives or ""),
                str(c.spell_ops or ""),
                str(c.covenant_ops or ""),
                str(c.leader_ops or ""),
                str(getattr(c, "evo_cond", "") or ""),
            ]
            blobs[cid] = " ".join(parts).lower()
        return blobs

    def _load_charter(self) -> Dict[str, Any]:
        if self._charter_cache is None:
            try:
                if os.path.isfile(CHARTER_JSON_PATH):
                    with open(CHARTER_JSON_PATH, "r", encoding="utf-8") as f:
                        self._charter_cache = json.load(f)
                else:
                    self._charter_cache = {}
            except Exception:
                self._charter_cache = {}
        return self._charter_cache

    def _make_kpi_card(self, parent: tk.Frame, title: str, accent: str) -> tk.StringVar:
        card = tk.Frame(parent, bg=BG_CARD, highlightbackground=BG_BORDER, highlightthickness=1)
        card.pack(side="right", fill="both", expand=True, padx=4, pady=4)
        tk.Frame(card, bg=accent, height=3).pack(fill="x", side="top")
        tk.Label(card, text=rtl(title), bg=BG_CARD, fg=FG_MUTED, font=(FONT_UI, 9, "bold")).pack(pady=(6, 2))
        var = tk.StringVar(value="—")
        tk.Label(card, textvariable=var, bg=BG_CARD, fg=FG_TEXT, font=(FONT_UI, 12, "bold")).pack(pady=(0, 8))
        return var

    def _build_ui(self) -> None:
        header = tk.Frame(self.parent, bg=BG_PANEL, highlightbackground=BG_BORDER, highlightthickness=1)
        header.pack(fill="x", padx=8, pady=(8, 4))
        tk.Label(
            header,
            text=rtl("⚠️ ميثاق التأثيرات الرسمي — الحالات السلبية الـ 17 + الإيجابية (30) + القائد (5)"),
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

        # View switcher bar
        bar = tk.Frame(self.parent, bg=BG_PANEL, highlightbackground=BG_BORDER, highlightthickness=1)
        bar.pack(fill="x", padx=8, pady=(4, 4))
        for key, lbl in [
            ("negative", "🔥 الحالات السلبية الـ 17 + الهائج (Telemetry حي)"),
            ("positive", "🛡️ الحالات الإيجابية (30) — أداء البطاقات"),
            ("commander", "👑 حالات القائد (5) — أداء البطاقات"),
        ]:
            b = tk.Button(
                bar,
                text=rtl(lbl),
                bg=BG_CARD,
                fg=FG_TEXT,
                activebackground=COL_BLUE,
                activeforeground="#FFFFFF",
                relief="flat",
                padx=10,
                pady=5,
                font=(FONT_UI, 9, "bold"),
                cursor="hand2",
                command=lambda k=key: self._switch_view(k),
            )
            b.pack(side="right", padx=4, pady=5)
            self._view_btns[key] = b

        wrap = tk.Frame(self.parent, bg=BG_PANEL, highlightbackground=BG_BORDER, highlightthickness=1)
        wrap.pack(fill="both", expand=True, padx=8, pady=(2, 8))
        cols = [
            ("name", "التأثير / الحالة", 215),
            ("cat", "التصنيف / القيمة", 150),
            ("games", "مباريات / بطاقات", 105),
            ("wr", "معدل الفوز %", 95),
            ("applied", "تطبيق / اختيار", 100),
            ("dmg", "ضرر / لعب", 100),
            ("avg_dmg", "ضرر / تطبيق", 95),
            ("kills", "القتلات", 75),
            ("role", "القانون الرسمي (ميثاق التأثيرات)", 310),
            ("verdict", "التقييم", 115),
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
        self._highlight_btns()

    def _highlight_btns(self) -> None:
        for k, b in self._view_btns.items():
            b.configure(bg=COL_BLUE if k == self._active_view else BG_CARD, fg="#FFFFFF" if k == self._active_view else FG_TEXT)

    def _switch_view(self, key: str) -> None:
        self._active_view = key
        self._highlight_btns()
        self.refresh()

    def mark_dirty(self) -> None:
        self._is_dirty = True

    def refresh_if_dirty(self) -> None:
        if self._is_dirty:
            self.refresh()

    def _match_cards_for_keys(self, match_keys: List[str]) -> List[int]:
        if not match_keys or "__ZERO__" in match_keys:
            return []
        if "__ALL_NEW_MON__" in match_keys:
            return [cid for cid, c in self.db.cards.items() if c.type == "monster" and not c.is_barrier]
        out: List[int] = []
        for cid, c in self.db.cards.items():
            blob = self._card_blobs.get(cid, "")
            for mk in match_keys:
                if mk == "__ALL_ATTACK__":
                    if getattr(c, "is_all_attack", False):
                        out.append(cid)
                        break
                elif mk == "__EVO_80__":
                    if getattr(c, "is_evolving", False):
                        out.append(cid)
                        break
                elif mk == "__ENV_10__":
                    if c.type == "environment":
                        out.append(cid)
                        break
                else:
                    clean_mk = mk.replace('"', "").lower()
                    if clean_mk and clean_mk in blob:
                        out.append(cid)
                        break
        return out

    def refresh(self) -> None:
        self._is_dirty = False
        dm = getattr(self.store, "deep_mechanics", None) or {}
        se_map: Dict[str, List[int]] = dm.get("status_effects") or {}
        matches_n = int(dm.get("matches_tracked", 0))
        self.status_var.set(rtl(f"المباريات المسجلة: {matches_n:,} | ميثاق التأثيرات: 17 سلبية / 30 إيجابية / 5 قائد"))

        for iid in self.tree.get_children():
            self.tree.delete(iid)

        # Always compute top KPIs from live negative status telemetry
        tot_app = 0
        tot_dmg = 0
        tot_kills = 0
        dot_scores: List[Tuple[float, str]] = []
        for key, ar_name, cat, _ in STATUS_CATALOG:
            arr = se_map.get(key) or [0, 0, 0, 0, 0]
            app, dmg, kills = int(arr[2]), int(arr[3]), int(arr[4])
            tot_app += app
            tot_dmg += dmg
            tot_kills += kills
            is_dot = "DoT" in cat or key in ("death_prophecy", "shared_pain", "vulnerable", "fate_link", "sleep_wake")
            if is_dot and app >= 10:
                dot_scores.append((float(dmg) / app, ar_name))

        self.kpi_applied.set(f"{tot_app:,}")
        self.kpi_dmg.set(f"{tot_dmg:,}")
        self.kpi_kills.set(f"{tot_kills:,}")
        if dot_scores:
            dot_scores.sort(key=lambda x: x[0], reverse=True)
            self.kpi_top_dot.set(rtl(f"{dot_scores[0][1].split('(')[0].strip()} ({dot_scores[0][0]:.1f})"))
            self.kpi_weak_dot.set(rtl(f"{dot_scores[-1][1].split('(')[0].strip()} ({dot_scores[-1][0]:.1f})"))
        else:
            self.kpi_top_dot.set("—")
            self.kpi_weak_dot.set("—")

        if self._active_view == "negative":
            for key, ar_name, cat, role_desc in STATUS_CATALOG:
                arr = se_map.get(key) or [0, 0, 0, 0, 0]
                g, w, app, dmg, kills = (int(arr[0]), int(arr[1]), int(arr[2]), int(arr[3]), int(arr[4]))
                wr = (100.0 * w / g) if g > 0 else 0.0
                avg_d = (float(dmg) / app) if app > 0 else 0.0
                is_dot = "DoT" in cat or key in ("death_prophecy", "shared_pain", "vulnerable", "fate_link", "sleep_wake")

                if app == 0:
                    verdict, tag = "لم يُسجل بعد", "unused"
                elif is_dot:
                    if avg_d >= 12.0 or wr >= 54.0:
                        verdict, tag = "🔥 قوي جداً", "strong"
                    elif avg_d <= 4.0 and wr < 47.0:
                        verdict, tag = "⚠️ ضعيف", "weak"
                    else:
                        verdict, tag = "✅ متوازن", "balanced"
                else:
                    if wr >= 54.0:
                        verdict, tag = "🔥 مؤثر جداً", "strong"
                    elif wr <= 45.0:
                        verdict, tag = "⚠️ ضعيف", "weak"
                    else:
                        verdict, tag = "✅ متوازن", "balanced"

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
        else:
            # Charter-driven card-level telemetry for Positive (30) or Commander (5)
            charter = self._load_charter()
            sec = next((s for s in charter.get("sections", []) if s.get("key") == self._active_view), None)
            card_stats = self.store.card_stats or {}
            if sec:
                for it in sec.get("items", []):
                    if it.get("is_group"):
                        continue
                    term = str(it.get("term", ""))
                    val = str(it.get("value", ""))
                    desc = str(it.get("desc", ""))[:110]
                    cids = self._match_cards_for_keys(it.get("match_keys") or [])
                    dr_sum = sum(int(card_stats.get(str(cid), {}).get("drafted", 0)) for cid in cids)
                    pl_sum = sum(int(card_stats.get(str(cid), {}).get("played", 0)) for cid in cids)
                    pw_sum = sum(int(card_stats.get(str(cid), {}).get("played_wins", 0)) for cid in cids)
                    wr = (100.0 * pw_sum / pl_sum) if pl_sum > 0 else 0.0
                    if pl_sum < 30:
                        verdict, tag = "⏳ عينة قليلة", "unused"
                    elif wr >= 54.0:
                        verdict, tag = "🔥 مرتفع", "strong"
                    elif wr <= 46.0:
                        verdict, tag = "⚠️ ضعيف", "weak"
                    else:
                        verdict, tag = "✅ متوازن", "balanced"
                    self.tree.insert(
                        "",
                        "end",
                        values=(
                            rtl(f"#{it.get('num', '')} {term}"),
                            rtl(val),
                            f"{len(cids)} بطاقة",
                            f"{wr:.1f}%" if pl_sum > 0 else "—",
                            f"{dr_sum:,}",
                            f"{pl_sum:,}",
                            "—",
                            "—",
                            rtl(desc),
                            rtl(verdict),
                        ),
                        tags=(tag,),
                    )

        auto_expand_treeview_columns(self.tree)
