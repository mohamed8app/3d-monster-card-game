# -*- coding: utf-8 -*-
"""
Arena Lab V4.6 — Tab #24: Base Equation & Systemic Balance Audit (`equation_audit_tab.py`).

Implements the "Immutable Base Stats Policy" & "Exception #4" Radar:
  - Evaluates ALL 1,030 combat cards (800 Regular + 80 Evolving + 150 Barriers) aggregated across:
      1. 7 Combat Categories (Assassin, Attacker, Disruptor, Support, Defender, Barrier, Evolving)
      2. Tier Curve M(T) = 1 + 0.25*(T-1)  (T1 .. T7)
      3. Ability Slot Tax (c1 +6%, c2 0%, c3 -5%, c4 -10%, Hidden Stance A/B -5%)
      4. Element Fingerprint Model B (±3.0% zero-sum bias across all 10 Elements)
      5. 10 Tribes / Factions (0% neutral parity check)
      6. 80 Visual Families (Sub-Factions)
  - Reports Play-Weighted WR%, Deck-Weighted WR%, Card-Average WR%, Pick Share vs Expected,
    and automatically separates:
      * Individual Skill Outlier  -> Buff/Nerf Passives, Active Skills, or Active Mana Cost ONLY
      * Systemic Formula Flaw     -> Triggers Exception #4 (re-audit Base Equation as a new version)
"""

from __future__ import annotations

import tkinter as tk
from collections import defaultdict
from tkinter import ttk
from typing import Any, Callable, Dict, List, Optional, Tuple

from engine.card_model import CardDB, CardDef
from trainer.stats_store import StatsStore
from pace_tab import rtl
from arabic_glossary import (
    ELEM_AR,
    ROLE_AR,
    TRIBE_AR,
    auto_expand_treeview_columns,
    enable_treeview_sorting,
)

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

# Model B (±3.0% zero-sum Element ATK percentage-point shift)
ELEMENT_MODEL_B_BIAS: List[Tuple[str, float]] = [
    ("Fire", +3.0),
    ("Electric", +2.4),
    ("Dark", +1.6),
    ("Air", +0.8),
    ("Desert", +0.3),
    ("Light", -0.3),
    ("Nature", -0.8),
    ("Water", -1.6),
    ("Ice", -2.4),
    ("Earth", -3.0),
]

ROLE_CATEGORIES: List[Tuple[str, str, str]] = [
    ("Assassin", "🗡️ مغتال (Assassin)", "10 / 10 (T1)"),
    ("Attacker", "⚔️ مهاجم (Attacker)", "8 / 13 (T1)"),
    ("Disruptor", "🌀 معطّل (Disruptor)", "6 / 14 (T1)"),
    ("Support", "✨ داعم (Support)", "5 / 15 (T1)"),
    ("Defender", "🛡️ مدافع (Defender)", "4 / 18 (T1)"),
    ("Evolving", "🧬 متطور (Evolving)", "6 / 12 -> 150% / 200%"),
    ("Barrier", "🏰 درع (Barrier)", "0 / 32 (T1..T7: 32..80)"),
]

SLOT_BUCKETS: List[Tuple[str, str, str]] = [
    ("c1", "خانة قدرة 1 (c1)", "+6% جسم"),
    ("c2", "خانتا قدرة (c2)", "0% (المرجع)"),
    ("c3", "3 خانات قدرة (c3)", "-5% جسم"),
    ("c4", "4 خانات قدرة (c4)", "-10% جسم"),
    ("ab", "بطاقات الوضعية الخفية (A/B)", "-5% إضافي"),
]


def _is_hidden_stance_card(c: CardDef) -> bool:
    for a in (c.actives or []):
        if isinstance(a, dict) and str(a.get("kind", "")).startswith("arm_stance"):
            return True
    return False


def _combat_role_bucket(c: CardDef) -> str:
    if c.is_barrier:
        return "Barrier"
    if getattr(c, "is_evolving", False) or c.id > 1470:
        return "Evolving"
    return c.role_name or "Attacker"


def _slot_count_bucket(c: CardDef) -> str:
    if _is_hidden_stance_card(c):
        return "ab"
    n_slots = int(c.p_cnt) + int(c.a_cnt)
    if n_slots <= 1:
        return "c1"
    if n_slots == 2:
        return "c2"
    if n_slots == 3:
        return "c3"
    return "c4"


def _evaluate_group(
    cards: List[CardDef],
    card_stats: Dict[str, Dict[str, int]],
    total_combat_drafted: int,
    total_combat_cards: int,
) -> Dict[str, Any]:
    """Compute weighted WR, card-avg WR, pick share, consistency, and systemic verdict."""
    n_cards = len(cards)
    drafted_sum = 0
    wins_sum = 0
    played_sum = 0
    pwins_sum = 0
    active_cards = 0
    card_wrs: List[float] = []
    above_50 = 0
    below_50 = 0

    for c in cards:
        st = card_stats.get(str(c.id))
        if not st:
            continue
        dr = int(st.get("drafted", 0))
        wi = int(st.get("wins", 0))
        pl = int(st.get("played", 0))
        pw = int(st.get("played_wins", 0))
        drafted_sum += dr
        wins_sum += wi
        played_sum += pl
        pwins_sum += pw
        if pl >= 10:
            active_cards += 1
            cwr = 100.0 * pw / pl
            card_wrs.append(cwr)
            if cwr >= 51.5:
                above_50 += 1
            elif cwr <= 48.5:
                below_50 += 1

    deck_wr = (100.0 * wins_sum / drafted_sum) if drafted_sum > 0 else 0.0
    play_wr = (100.0 * pwins_sum / played_sum) if played_sum > 0 else 0.0
    avg_cwr = (sum(card_wrs) / len(card_wrs)) if card_wrs else 0.0
    coverage_pct = (100.0 * active_cards / n_cards) if n_cards > 0 else 0.0

    # Relative Pick Index: 1.00x = exact fair share of deck slots
    actual_share = (drafted_sum / total_combat_drafted) if total_combat_drafted > 0 else 0.0
    expected_share = (n_cards / total_combat_cards) if total_combat_cards > 0 else 0.0
    pick_index = (actual_share / expected_share) if expected_share > 0 else 0.0

    # Verdict: Distinguish Individual Skill Outlier vs Systemic Equation Failure (Exception #4)
    tag = "muted"
    verdict = "⏳ عينة غير كافية"
    is_systemic = False

    if played_sum >= 60 and drafted_sum >= 80:
        dev = play_wr - 50.0
        n_eval = max(1, len(card_wrs))
        same_dir_ratio = (above_50 / n_eval) if dev > 0 else (below_50 / n_eval)

        if abs(dev) >= 4.0 and same_dir_ratio >= 0.60 and active_cards >= max(3, int(n_cards * 0.35)):
            is_systemic = True
            tag = "bad"
            direction = "مرتفع هيكلياً" if dev > 0 else "ضعيف هيكلياً"
            verdict = f"🔴 استثناء #4: {direction} — راجع المعادلة"
        elif abs(dev) >= 4.0:
            tag = "warn"
            verdict = "🟠 خلل مهارات فردية (عدّل الباسف/السكيل فقط)"
        elif pick_index < 0.45 and coverage_pct < 35.0:
            tag = "warn"
            verdict = "🟡 إهمال ديكات (Pick منخفض — افحص المهارات)"
        elif abs(dev) >= 2.5:
            tag = "info"
            verdict = "🔵 انحراف خفيف (مراقبة فقط)"
        else:
            tag = "ok"
            verdict = "✅ متوازن (المعادلة سليمة)"

    return {
        "n_cards": n_cards,
        "active_cards": active_cards,
        "coverage_pct": coverage_pct,
        "drafted": drafted_sum,
        "played": played_sum,
        "deck_wr": deck_wr,
        "play_wr": play_wr,
        "avg_cwr": avg_cwr,
        "pick_index": pick_index,
        "verdict": verdict,
        "tag": tag,
        "is_systemic": is_systemic,
    }


class EquationAuditTab:
    """Tab #24: Systemic Base-Equation Audit (Immutable Base Stats Policy + Exception #4)."""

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
        self._active_view = "roles"
        self._view_buttons: Dict[str, tk.Button] = {}
        self._combat_cards: List[CardDef] = [
            c for c in self.db.cards.values() if c.type == "monster"
        ]
        self._build_ui()

    def _make_kpi_card(self, parent: tk.Frame, title: str, accent: str) -> tk.StringVar:
        card = tk.Frame(parent, bg=BG_CARD, highlightbackground=BG_BORDER, highlightthickness=1)
        card.pack(side="right", fill="both", expand=True, padx=4, pady=4)
        tk.Frame(card, bg=accent, height=3).pack(fill="x", side="top")
        tk.Label(card, text=rtl(title), bg=BG_CARD, fg=FG_MUTED, font=(FONT_UI, 9, "bold")).pack(pady=(6, 2))
        var = tk.StringVar(value="—")
        tk.Label(card, textvariable=var, bg=BG_CARD, fg=FG_TEXT, font=(FONT_UI, 12, "bold")).pack(pady=(0, 8))
        return var

    def _build_ui(self) -> None:
        # Header banner
        header = tk.Frame(self.parent, bg=BG_PANEL, highlightbackground=BG_BORDER, highlightthickness=1)
        header.pack(fill="x", padx=8, pady=(8, 4))
        tk.Label(
            header,
            text=rtl("📐 تدقيق معادلة القاعدة (Model B ±3%) — سياسة ثبات الإحصائيات + رادار الاستثناء #4"),
            bg=BG_PANEL,
            fg=COL_GOLD,
            font=(FONT_UI, 11, "bold"),
        ).pack(side="right", padx=12, pady=8)
        self.status_var = tk.StringVar(value=rtl("بطاقات القتال: 1,030 | المباريات: 0"))
        tk.Label(header, textvariable=self.status_var, bg=BG_PANEL, fg=FG_MUTED, font=(FONT_UI, 9)).pack(side="left", padx=12)

        # Policy reminder strip
        policy = tk.Frame(self.parent, bg="#141C2B", highlightbackground=BG_BORDER, highlightthickness=1)
        policy.pack(fill="x", padx=8, pady=(0, 4))
        tk.Label(
            policy,
            text=rtl(
                "دستور التوازن: الهجوم والدفاع الأساسيان ومانا الاستدعاء ثابتون — التعديل الاعتيادي في الباسف/السكيل وتكلفة المهارة فقط. "
                "لا تُفتح المعادلة إلا عند ظهور إنذار أحمر (استثناء #4: خلل هيكلي شامل عبر الفئة كلها)."
            ),
            bg="#141C2B",
            fg=COL_CYAN,
            font=(FONT_UI, 9),
        ).pack(side="right", padx=10, pady=5)

        # Top KPIs
        kpi_row = tk.Frame(self.parent, bg=BG_DARK)
        kpi_row.pack(fill="x", padx=4, pady=2)
        self.kpi_verdict = self._make_kpi_card(kpi_row, "حكم المعادلة العام", COL_GREEN)
        self.kpi_roles = self._make_kpi_card(kpi_row, "مدى الأدوار الـ 7 (أعلى / أقل)", COL_BLUE)
        self.kpi_elem_bias = self._make_kpi_card(kpi_row, "بصمة العناصر (هجوم vs دفاع)", COL_ORANGE)
        self.kpi_tiers = self._make_kpi_card(kpi_row, "مدى التايرات T1–T7", COL_PURPLE)
        self.kpi_coverage = self._make_kpi_card(kpi_row, "تغطية بطاقات القتال المقاسة", COL_CYAN)

        # View selector toolbar
        bar = tk.Frame(self.parent, bg=BG_PANEL, highlightbackground=BG_BORDER, highlightthickness=1)
        bar.pack(fill="x", padx=8, pady=(4, 4))
        views = [
            ("roles", "🛡️ الأدوار الـ 7"),
            ("tiers", "📊 منحنى التاير T1–T7"),
            ("slots", "⚙️ ضريبة الخانات (c1..c4 / A-B)"),
            ("elements", "🔥 بصمة العناصر (±3%)"),
            ("tribes", "⚔️ العشائر الـ 10 (0%)"),
            ("vfs", "🎨 الطوائف البصرية (80)"),
        ]
        for key, label in views:
            btn = tk.Button(
                bar,
                text=rtl(label),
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
            btn.pack(side="right", padx=4, pady=5)
            self._view_buttons[key] = btn

        # Table container
        wrap = tk.Frame(self.parent, bg=BG_PANEL, highlightbackground=BG_BORDER, highlightthickness=1)
        wrap.pack(fill="both", expand=True, padx=8, pady=(2, 8))
        cols = [
            ("group", "الفئة / المعيار", 230),
            ("spec", "المرجع في المعادلة", 140),
            ("cards", "البطاقات", 80),
            ("cov", "تغطية اللعب %", 95),
            ("pick_idx", "مؤشر الاختيار", 95),
            ("drafted", "مرات الاختيار", 95),
            ("played", "مرات اللعب", 90),
            ("deck_wr", "فوز الديك %", 95),
            ("play_wr", "فوز اللعب %", 95),
            ("avg_cwr", "متوسط البطاقة %", 105),
            ("verdict", "الحكم (مهارة أم معادلة؟)", 250),
        ]
        self.tree = ttk.Treeview(wrap, columns=[c[0] for c in cols], show="headings", height=18)
        vsb = ttk.Scrollbar(wrap, orient="vertical", command=self.tree.yview)
        hsb = ttk.Scrollbar(wrap, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        for cid, title, w in cols:
            self.tree.heading(cid, text=rtl(title))
            self.tree.column(cid, width=w, anchor="center" if cid not in ("group", "verdict") else "e")
        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        hsb.pack(side="bottom", fill="x")

        self.tree.tag_configure("ok", foreground=COL_GREEN)
        self.tree.tag_configure("info", foreground=COL_CYAN)
        self.tree.tag_configure("warn", foreground=COL_GOLD)
        self.tree.tag_configure("bad", foreground=COL_RED)
        self.tree.tag_configure("muted", foreground=FG_MUTED)
        enable_treeview_sorting(self.tree)
        self._highlight_active_button()

    def _highlight_active_button(self) -> None:
        for k, b in self._view_buttons.items():
            if k == self._active_view:
                b.configure(bg=COL_BLUE, fg="#FFFFFF")
            else:
                b.configure(bg=BG_CARD, fg=FG_TEXT)

    def _switch_view(self, view_key: str) -> None:
        self._active_view = view_key
        self._highlight_active_button()
        self.refresh()

    def mark_dirty(self) -> None:
        self._is_dirty = True

    def refresh_if_dirty(self) -> None:
        if self._is_dirty:
            self.refresh()

    def _build_groups_for_view(self, view_key: str) -> List[Tuple[str, str, List[CardDef]]]:
        cards = self._combat_cards
        if view_key == "roles":
            buckets: Dict[str, List[CardDef]] = defaultdict(list)
            for c in cards:
                buckets[_combat_role_bucket(c)].append(c)
            return [(lbl, spec, buckets.get(k, [])) for k, lbl, spec in ROLE_CATEGORIES]

        if view_key == "tiers":
            buckets = defaultdict(list)
            for c in cards:
                buckets[f"T{c.tier}"].append(c)
            out = []
            for t in range(1, 8):
                mult = 100 + 25 * (t - 1)
                out.append((f"تاير T{t} ({t} مانا)", f"معامل {mult}%", buckets.get(f"T{t}", [])))
            return out

        if view_key == "slots":
            buckets = defaultdict(list)
            for c in cards:
                buckets[_slot_count_bucket(c)].append(c)
            return [(lbl, spec, buckets.get(k, [])) for k, lbl, spec in SLOT_BUCKETS]

        if view_key == "elements":
            buckets = defaultdict(list)
            for c in cards:
                buckets[c.element_name].append(c)
            out = []
            for el, bias in ELEMENT_MODEL_B_BIAS:
                ar = ELEM_AR.get(el, el)
                sign = "+" if bias > 0 else ""
                out.append((f"{ar} ({el})", f"{sign}{bias:.1f}% هجوم", buckets.get(el, [])))
            return out

        if view_key == "tribes":
            buckets = defaultdict(list)
            for c in cards:
                if not c.is_barrier and c.tribe_name:
                    buckets[c.tribe_name].append(c)
            out = []
            for tr in sorted(buckets.keys()):
                ar = TRIBE_AR.get(tr, tr)
                out.append((f"{ar} ({tr})", "0% (حياد تام)", buckets[tr]))
            return out

        # vfs: 80 Visual Families
        buckets = defaultdict(list)
        for c in cards:
            if not c.is_barrier and c.tribe_name and getattr(c, "visual_family_id", 0):
                buckets[(c.tribe_name, int(c.visual_family_id))].append(c)
        out = []
        for (tr, vfid), grp in sorted(buckets.items()):
            ar = TRIBE_AR.get(tr, tr)
            out.append((f"{ar} — طائفة #{vfid}", f"{tr} VF-{vfid}", grp))
        return out

    def refresh(self) -> None:
        self._is_dirty = False
        card_stats = self.store.card_stats or {}
        total_matches = int(self.store.excitement.get("total_matches", 0)) or (
            sum(int(r.get("matches", 0)) for r in (self.store.roster or {}).values()) // 2
        )
        total_combat_cards = len(self._combat_cards)
        total_combat_drafted = sum(int(card_stats.get(str(c.id), {}).get("drafted", 0)) for c in self._combat_cards)
        measured_cards = sum(1 for c in self._combat_cards if int(card_stats.get(str(c.id), {}).get("played", 0)) >= 10)

        self.status_var.set(
            rtl(f"بطاقات القتال: {total_combat_cards:,} | المقاسة (≥10 لعب): {measured_cards:,} | المباريات: {total_matches:,}")
        )
        self.kpi_coverage.set(f"{measured_cards}/{total_combat_cards} ({100.0*measured_cards/max(1,total_combat_cards):.0f}%)")

        # Cross-view systemic check for top KPIs
        systemic_flags = 0
        role_wrs: List[Tuple[float, str]] = []
        for k, lbl, _ in ROLE_CATEGORIES:
            grp = [c for c in self._combat_cards if _combat_role_bucket(c) == k]
            ev = _evaluate_group(grp, card_stats, total_combat_drafted, total_combat_cards)
            if ev["played"] >= 60:
                role_wrs.append((ev["play_wr"], k))
            if ev["is_systemic"]:
                systemic_flags += 1

        if role_wrs:
            role_wrs.sort()
            self.kpi_roles.set(f"{role_wrs[-1][1]} {role_wrs[-1][0]:.1f}% | {role_wrs[0][1]} {role_wrs[0][0]:.1f}%")
        else:
            self.kpi_roles.set("—")

        # Offense elements (Fire/Electric/Dark) vs Defense elements (Earth/Ice/Water)
        off_cards = [c for c in self._combat_cards if c.element_name in ("Fire", "Electric", "Dark")]
        def_cards = [c for c in self._combat_cards if c.element_name in ("Earth", "Ice", "Water")]
        ev_off = _evaluate_group(off_cards, card_stats, total_combat_drafted, total_combat_cards)
        ev_def = _evaluate_group(def_cards, card_stats, total_combat_drafted, total_combat_cards)
        if ev_off["played"] >= 60 and ev_def["played"] >= 60:
            diff_ed = ev_off["play_wr"] - ev_def["play_wr"]
            self.kpi_elem_bias.set(f"هجوم {ev_off['play_wr']:.1f}% vs دفاع {ev_def['play_wr']:.1f}% ({diff_ed:+.1f}%)")
        else:
            self.kpi_elem_bias.set("—")

        # Tier spread T1..T7
        tier_wrs = []
        for t in range(1, 8):
            grp = [c for c in self._combat_cards if c.tier == t]
            ev = _evaluate_group(grp, card_stats, total_combat_drafted, total_combat_cards)
            if ev["played"] >= 60:
                tier_wrs.append((ev["play_wr"], f"T{t}"))
            if ev["is_systemic"]:
                systemic_flags += 1
        if tier_wrs:
            tier_wrs.sort()
            self.kpi_tiers.set(f"{tier_wrs[-1][1]} {tier_wrs[-1][0]:.1f}% | {tier_wrs[0][1]} {tier_wrs[0][0]:.1f}%")
        else:
            self.kpi_tiers.set("—")

        if total_combat_drafted < 100:
            self.kpi_verdict.set(rtl("⏳ بانتظار بيانات دوري"))
        elif systemic_flags > 0:
            self.kpi_verdict.set(rtl(f"🔴 {systemic_flags} إنذار (استثناء #4)"))
        else:
            self.kpi_verdict.set(rtl("✅ سليمة — عدّل المهارات فقط"))

        # Populate active view table
        for item in self.tree.get_children():
            self.tree.delete(item)

        groups = self._build_groups_for_view(self._active_view)
        for g_label, g_spec, g_cards in groups:
            ev = _evaluate_group(g_cards, card_stats, total_combat_drafted, total_combat_cards)
            self.tree.insert(
                "",
                "end",
                values=(
                    rtl(g_label),
                    rtl(g_spec),
                    f"{ev['n_cards']}",
                    f"{ev['coverage_pct']:.0f}% ({ev['active_cards']})",
                    f"{ev['pick_index']:.2f}x",
                    f"{ev['drafted']:,}",
                    f"{ev['played']:,}",
                    f"{ev['deck_wr']:.1f}%" if ev["drafted"] > 0 else "—",
                    f"{ev['play_wr']:.1f}%" if ev["played"] > 0 else "—",
                    f"{ev['avg_cwr']:.1f}%" if ev["active_cards"] > 0 else "—",
                    rtl(ev["verdict"]),
                ),
                tags=(ev["tag"],),
            )
        auto_expand_treeview_columns(self.tree)
