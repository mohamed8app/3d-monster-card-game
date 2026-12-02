# -*- coding: utf-8 -*-
"""
Arena_Lab_V2 — Tab #18: Simplified Model Intelligence & Card-Balance Readiness (`ai_iq_tab.py`, V4).

Clean, single-button interface backed by the full V4 Fixed-Ruler engine (`engine/iq_evaluator.py`):
  - ONE reliable measurement button (140 paired games/model across 4 CPU cores).
  - ONE clear 0-100% Final Score (`التقييم النهائي %`) mapped linearly from stable Anchored Combat Elo
    (`1000 Elo -> 25%`, `1200 -> 45%`, `1450 -> 70%`, `1600 -> 85%`, `1750+ -> 100%`) with 95% CI.
  - Separate independent `Deck Power %` column so Combat Skill and Deck Quality never get mixed.
  - Automatic silent use of immutable Canonical Decks + Frozen Anchor-Gen1 (`free_05`) + OnePly Bot.
"""

from __future__ import annotations

import json
import os
import threading
import time
import tkinter as tk
from tkinter import ttk
from typing import Any, Callable, Dict, List, Optional, Tuple

from engine.card_model import CardDB
from engine.iq_evaluator import (
    ANCHOR_GEN1_DIR,
    DEFAULT_RELIABLE_EVAL_GAMES,
    IQ_EVAL_VERSION,
    OnePlyTacticalPlayer,
    SmartHeuristicPlayer,
    classify_human_tier,
    classify_ruler_qualification,
    compute_model_iq_score,
    load_iq_audit_cache_entry,
    run_roster_iq_benchmark as _run_roster_iq_benchmark_core,
)
from engine.roster_40 import ROSTER_40, build_legal_card_mask
from trainer.stats_store import StatsStore
from pace_tab import rtl
from arabic_glossary import arabic_model_name, enable_treeview_sorting


def run_roster_iq_benchmark(
    db: CardDB,
    saved_models_dir: str,
    games_per_model_mode: int = DEFAULT_RELIABLE_EVAL_GAMES,
    seed: int = 20261126,
    progress_cb: Optional[Callable[[int, int, str], None]] = None,
) -> Dict[str, Any]:
    """Delegates to `engine.iq_evaluator.run_roster_iq_benchmark` with Arabic model display names."""
    return _run_roster_iq_benchmark_core(
        db=db,
        saved_models_dir=saved_models_dir,
        games_per_model_mode=games_per_model_mode,
        seed=seed,
        progress_cb=progress_cb,
        name_formatter=arabic_model_name,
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
COL_RED = "#EF4444"

FONT_UI = "Segoe UI"


class ModelIntelligenceTab:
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

        local_logs = os.path.abspath(os.path.join(os.path.dirname(__file__), "logs"))
        os.makedirs(local_logs, exist_ok=True)
        self.cache_path = os.path.join(local_logs, "ai_iq_audit_cache.json")
        self.audit_data: Optional[Dict[str, Any]] = self._load_cache()
        self._audit_running = False

        self.filter_var = tk.StringVar(value="all")
        self.cat_var = tk.StringVar(value="All")
        self.status_var = tk.StringVar(value=rtl("اضغط الزر لقياس التقييم النهائي (من 100%) لكل الـ 42 نموذجاً بدقة ثابتة."))
        self.roster_iq_rows: List[Dict[str, Any]] = []
        self._summary: Dict[str, Any] = {}
        self._filter_btns: Dict[str, tk.Button] = {}
        self._last_brain_scan: Dict[str, Tuple[int, float]] = {}
        self._last_scan_dir: str = ""
        self._last_scan_ts: float = 0.0

        self._build_layout()

    def _source_key(self) -> str:
        return os.path.abspath(self.store.saved_models_dir).lower()

    def _target_cache_path(self) -> str:
        saved_abs = os.path.abspath(self.store.saved_models_dir)
        base_dir = os.path.dirname(saved_abs)
        return os.path.join(base_dir, "logs", "ai_iq_audit_cache.json")

    def _load_cache(self) -> Optional[Dict[str, Any]]:
        paths = [self.cache_path]
        target_cp = self._target_cache_path()
        if os.path.abspath(target_cp).lower() != os.path.abspath(self.cache_path).lower():
            paths.append(target_cp)
        return load_iq_audit_cache_entry(
            paths,
            self.store.saved_models_dir,
            allow_any_source_from_external=True,
        )

    def _save_cache(self, payload: Dict[str, Any]) -> None:
        all_data: Dict[str, Any] = {"by_source": {}}
        if os.path.isfile(self.cache_path):
            try:
                with open(self.cache_path, "r", encoding="utf-8") as f:
                    old = json.load(f)
                if isinstance(old, dict) and isinstance(old.get("by_source"), dict):
                    all_data["by_source"] = old["by_source"]
            except Exception:
                pass
        all_data["by_source"][self._source_key()] = payload
        tmp = self.cache_path + f".{os.getpid()}.tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(all_data, f, indent=2, ensure_ascii=False)
        os.replace(tmp, self.cache_path)

    def _build_layout(self) -> None:
        # Top Strip: ONE Single Reliable Measurement Button + Status
        ctrl = tk.Frame(self.parent, bg=BG_PANEL, padx=12, pady=8)
        ctrl.pack(fill="x", padx=8, pady=(6, 3))

        self.btn_quick = tk.Button(
            ctrl,
            text=rtl("قياس التقييم النهائي الموثوق (42 نموذجاً)"),
            command=lambda: self._start_audit(games_per_mode=DEFAULT_RELIABLE_EVAL_GAMES),
            bg=COL_GREEN, fg="#FFFFFF", activebackground="#059669",
            relief="flat", font=(FONT_UI, 10, "bold"), padx=16, pady=6, cursor="hand2",
        )
        self.btn_quick.pack(side="right", padx=(6, 4))

        tk.Label(
            ctrl, textvariable=self.status_var, bg=BG_PANEL, fg=COL_CYAN,
            font=(FONT_UI, 9, "bold"), anchor="w", justify="left",
        ).pack(side="left", fill="x", expand=True, padx=(8, 8))

        # Main Scrollable Body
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

        # 1. Hero Score & Card-Balance Readiness Banner
        hero = tk.Frame(self.inner, bg=BG_CARD, highlightbackground=BG_BORDER, highlightthickness=1, padx=14, pady=10)
        hero.pack(fill="x", pady=(2, 8))
        self.cv_hero = tk.Canvas(hero, bg=BG_CARD, height=96, highlightthickness=0)
        self.cv_hero.pack(fill="x")
        self.cv_hero.bind("<Configure>", lambda _e: self._draw_hero_banner())

        # 2. Chart 1: Clean 0% - 100% Skill Ladder with 95% Confidence Error Bars
        p_lad = self._make_panel(
            self.inner,
            "أين تقف نماذجك على مقياس الذكاء النهائي (0% ← 100%) مع هامش الثقة الحقيقي؟",
            COL_GOLD,
        )
        p_lad.pack(fill="x", pady=(0, 8))
        self.cv_ladder = tk.Canvas(p_lad, bg=BG_PANEL, height=225, highlightthickness=0)
        self.cv_ladder.pack(fill="both", expand=True, padx=8, pady=(2, 8))
        self.cv_ladder.bind("<Configure>", lambda _e: self._draw_ladder_chart())

        # 3. Clean 42-Model Table focused on ONE Final 0-100% Score + Deck Power
        p_tbl = self._make_panel(
            self.inner,
            "التقييم النهائي لكل الـ 42 نموذجاً (من 100%) — المعيار: وصول 8 نماذج إلى «مؤهّل للبطاقات» لبدء تعديل البطاقات بأمان",
            COL_BLUE,
        )
        p_tbl.pack(fill="x", pady=(0, 8))

        fbar = tk.Frame(p_tbl, bg=BG_PANEL, padx=8, pady=4)
        fbar.pack(fill="x")
        tk.Label(fbar, text=rtl("تصفية:"), bg=BG_PANEL, fg=FG_TEXT, font=(FONT_UI, 8, "bold")).pack(side="right", padx=(4, 4))
        for fk, flbl in (
            ("all", "الكل (42)"),
            ("top", "مؤهّل وقوي 🏆💎"),
            ("mid", "متوسط ويتعلّم 🌱"),
            ("free", "النماذج الحرة (10)"),
        ):
            btn = tk.Button(
                fbar, text=rtl(flbl), command=lambda k=fk: self._set_filter(k),
                bg=COL_BLUE if fk == "all" else BG_CARD, fg="#FFFFFF" if fk == "all" else FG_MUTED,
                relief="flat", font=(FONT_UI, 8, "bold"), padx=8, pady=3, cursor="hand2",
            )
            btn.pack(side="right", padx=2)
            self._filter_btns[fk] = btn

        tk.Label(fbar, text=rtl("الفئة:"), bg=BG_PANEL, fg=FG_TEXT, font=(FONT_UI, 8, "bold")).pack(side="right", padx=(14, 4))
        cat_cb = ttk.Combobox(
            fbar, textvariable=self.cat_var,
            values=["All", "Playstyle", "Environment", "Tribe", "Free", "Anomaly", "Blitz"],
            state="readonly", width=13, font=(FONT_UI, 8),
        )
        cat_cb.pack(side="right", padx=4)
        cat_cb.bind("<<ComboboxSelected>>", lambda _e: self._populate_iq_tree())

        t_fr = tk.Frame(p_tbl, bg=BG_PANEL)
        t_fr.pack(fill="both", expand=True, padx=8, pady=(2, 8))

        cols = [
            ("diag", "الخلاصة والتشخيص (القتال مقابل الديك)", 330),
            ("tier", "المستوى والتأهيل للبطاقات", 195),
            ("matches", "مباريات التدريب", 88),
            ("deck", "قوة الديك %", 86),
            ("heur", "ضد بشري %", 82),
            ("oneply", "ضد القوي 1-Ply %", 104),
            ("ci", "هامش الدقة", 82),
            ("final_pct", "التقييم النهائي %", 112),
            ("model", "النموذج", 175),
            ("num", "#", 34),
        ]
        self.iq_tree = ttk.Treeview(t_fr, columns=tuple(c for c, _, _ in cols), show="headings", height=16)
        for cid, txt, w in cols:
            self.iq_tree.heading(cid, text=rtl(txt))
            self.iq_tree.column(
                cid, width=w, minwidth=w, stretch=False,
                anchor="e" if cid in ("diag", "tier", "model") else "center",
            )

        self.iq_tree.tag_configure("grandmaster", foreground="#34D399", background="#102E24")
        self.iq_tree.tag_configure("pro", foreground="#38BDF8", background="#12263A")
        self.iq_tree.tag_configure("mid", foreground="#FACC15", background="#242116")
        self.iq_tree.tag_configure("novice", foreground="#FB923C", background="#2B1C14")
        self.iq_tree.tag_configure("beginner", foreground="#F87171", background="#29181B")
        self.iq_tree.tag_configure("nodata", foreground="#94A3B8", background=BG_PANEL)

        vsb_t = ttk.Scrollbar(t_fr, orient="vertical", command=self.iq_tree.yview)
        hsb_t = ttk.Scrollbar(t_fr, orient="horizontal", command=self.iq_tree.xview)
        self.iq_tree.configure(yscrollcommand=vsb_t.set, xscrollcommand=hsb_t.set)
        self.iq_tree._has_hsb = True
        self.iq_tree._hsb_widget = hsb_t
        hsb_t.pack(side="bottom", fill="x")
        vsb_t.pack(side="left", fill="y")
        self.iq_tree.pack(side="right", fill="both", expand=True)
        enable_treeview_sorting(self.iq_tree)

        # 4. Chart 2: Top 6 Final Scores (%) vs Top 6 Independent Decks (%)
        p_ext = self._make_panel(
            self.inner,
            "أعلى 6 نماذج في التقييم النهائي (%) مقابل أقوى 6 ديكات منفصلة (%) + متوسط كل قسم",
            COL_CYAN,
        )
        p_ext.pack(fill="x", pady=(0, 8))
        self.cv_ext = tk.Canvas(p_ext, bg=BG_PANEL, height=255, highlightthickness=0)
        self.cv_ext.pack(fill="both", expand=True, padx=8, pady=(2, 8))
        self.cv_ext.bind("<Configure>", lambda _e: self._draw_extremes_chart())

    def _make_panel(self, parent: tk.Widget, title: str, accent: str) -> tk.Frame:
        f = tk.Frame(parent, bg=BG_PANEL, highlightbackground=BG_BORDER, highlightthickness=1)
        hdr = tk.Frame(f, bg=BG_PANEL, padx=10, pady=7)
        hdr.pack(fill="x")
        tk.Frame(hdr, bg=accent, width=4, height=15).pack(side="right", padx=(7, 0))
        tk.Label(hdr, text=rtl(title), bg=BG_PANEL, fg=FG_TEXT, font=(FONT_UI, 9, "bold"), anchor="e", justify="right").pack(side="right")
        return f

    def _set_filter(self, fkey: str) -> None:
        self.filter_var.set(fkey)
        for k, b in self._filter_btns.items():
            b.config(bg=COL_BLUE if k == fkey else BG_CARD, fg="#FFFFFF" if k == fkey else FG_MUTED)
        self._populate_iq_tree()

    def _scan_brain_focus_and_matches(self) -> Dict[str, Tuple[int, float]]:
        saved_dir = os.path.abspath(self.store.saved_models_dir)
        now = time.time()
        if (
            self._last_scan_dir == saved_dir
            and self._last_brain_scan
            and (self._audit_running or (now - self._last_scan_ts) < 25.0)
        ):
            return self._last_brain_scan

        out: Dict[str, Tuple[int, float]] = {}
        try:
            import torch
            from engine.ai_brain import DeckDrafter

            dr = DeckDrafter(self.db)
            for spec in ROSTER_40:
                mid = spec.model_id
                rec = self.store.roster.get(mid, {})
                m_stat = int(rec.get("matches", 0))
                pt_p = os.path.join(saved_dir, mid, "brain.pt")
                focus_v = 0.0
                if os.path.isfile(pt_p):
                    try:
                        ckpt = torch.load(pt_p, map_location="cpu", weights_only=False)
                        m_stat = max(m_stat, int(ckpt.get("matches_trained", 0)))
                        if "drafter_logits" in ckpt and ckpt["drafter_logits"].shape == dr.logits.shape:
                            dr.logits = ckpt["drafter_logits"]
                            lmask = build_legal_card_mask(spec, self.db)
                            focus_v = round(float(dr.focus_score(lmask)), 1)
                    except Exception:
                        pass
                out[mid] = (m_stat, focus_v)
        except Exception:
            for spec in ROSTER_40:
                mid = spec.model_id
                out[mid] = (int(self.store.roster.get(mid, {}).get("matches", 0)), 0.0)

        self._last_scan_dir = saved_dir
        self._last_scan_ts = now
        self._last_brain_scan = out
        return out

    def refresh(self) -> None:
        self.audit_data = self._load_cache()
        self._compute_rows()
        self._populate_iq_tree()
        self._draw_hero_banner()
        self._draw_ladder_chart()
        self._draw_extremes_chart()

    def _compute_rows(self) -> None:
        brain_scan = self._scan_brain_focus_and_matches()
        audited_models = (self.audit_data or {}).get("models", {})

        rows: List[Dict[str, Any]] = []
        tier_counts = {"grandmaster": 0, "pro": 0, "mid": 0, "novice": 0, "beginner": 0, "unaudited": 0}
        cat_scores: Dict[str, List[float]] = {}

        for spec in ROSTER_40:
            mid = spec.model_id
            m_tr, foc = brain_scan.get(mid, (0, 0.0))
            am = audited_models.get(mid)
            is_v4 = isinstance(am, dict) and int(am.get("eval_version", 0) or 0) >= IQ_EVAL_VERSION

            if is_v4:
                combat_elo = float(am["combat_elo"])
                elo_low = float(am.get("elo_low", combat_elo))
                elo_high = float(am.get("elo_high", combat_elo))
                elo_ci = float(am.get("elo_ci_half", 0.0))
                final_pct = float(am.get("iq_score", max(0.0, min(100.0, (combat_elo - 750.0) / 10.0))))
                pct_ci = round(elo_ci / 10.0, 1)
                pct_low = max(0.0, round(final_pct - pct_ci, 1))
                pct_high = min(100.0, round(final_pct + pct_ci, 1))
                vr = am.get("vs_random_wr")
                vh = am.get("vs_heuristic_wr")
                v1 = am.get("vs_oneply_wr")
                v1_lo = am.get("vs_oneply_lo")
                dk_wr = am.get("deck_power_wr")
                tot_g = int(am.get("total_games", 0))
                foc = float(am.get("focus_pct", foc))
                m_tr = max(m_tr, int(am.get("matches_trained", 0)))
                tkey, tlbl, ttag = classify_ruler_qualification(
                    combat_elo, elo_low, elo_ci, vr, vh, v1, v1_lo, total_games=tot_g,
                )
                diag = str(am.get("diagnosis", ""))
            elif isinstance(am, dict):
                vr = am.get("vs_random_wr")
                vh = am.get("vs_heuristic_wr")
                vb = am.get("vs_blunder_wr")
                ent = am.get("entropy_pct")
                reg = am.get("regret_pct")
                foc = float(am.get("focus_pct", foc))
                m_tr = max(m_tr, int(am.get("matches_trained", 0)))
                final_pct, diag = compute_model_iq_score(vr, vh, vb, ent, reg, foc, m_tr)
                pct_ci = 8.0 if final_pct is not None else None
                pct_low = max(0.0, final_pct - 8.0) if final_pct is not None else None
                pct_high = min(100.0, final_pct + 8.0) if final_pct is not None else None
                v1 = dk_wr = None
                combat_elo = round(750.0 + final_pct * 10.0, 1) if final_pct is not None else None
                tkey, tlbl, ttag = classify_human_tier(final_pct, vr, vh)
            else:
                final_pct = pct_ci = pct_low = pct_high = combat_elo = None
                vr = vh = v1 = dk_wr = None
                tkey, tlbl, ttag = ("unaudited", "⏳ بانتظار القياس", "nodata")
                diag = "لم يُدرّب بعد (0 مباراة)." if m_tr == 0 else f"متدرّب على {m_tr:,}م — اضغط زر القياس بالأعلى."

            tier_counts[tkey] = tier_counts.get(tkey, 0) + 1
            if final_pct is not None:
                cat_scores.setdefault(spec.category, []).append(final_pct)

            rows.append({
                "model_id": mid,
                "label": arabic_model_name(mid),
                "category": spec.category,
                "is_v4": is_v4,
                "matches": m_tr,
                "focus": foc,
                "iq": final_pct,
                "pct_ci": pct_ci,
                "pct_low": pct_low,
                "pct_high": pct_high,
                "combat_elo": combat_elo,
                "vs_random": vr,
                "vs_heuristic": vh,
                "vs_oneply": v1,
                "deck_power": dk_wr,
                "tier_key": tkey,
                "tier_lbl": tlbl,
                "row_tag": ttag,
                "diag": diag,
            })

        scored = [r for r in rows if r["iq"] is not None]
        v4_scored = [r for r in rows if r["is_v4"]]
        avg_pct = (sum(r["iq"] for r in scored) / len(scored)) if scored else None
        avg_ci = (sum(r["pct_ci"] for r in scored if r["pct_ci"] is not None) / max(1, len(scored))) if scored else None
        avg_elo = (sum(r["combat_elo"] for r in scored if r["combat_elo"] is not None) / max(1, len(scored))) if scored else None
        avg_1ply = (sum(r["vs_oneply"] for r in v4_scored if r["vs_oneply"] is not None) / len(v4_scored)) if v4_scored else None
        avg_heur = (sum(r["vs_heuristic"] for r in scored if r["vs_heuristic"] is not None) / len(scored)) if scored else None
        deck_vals = [r["deck_power"] for r in v4_scored if r["deck_power"] is not None]
        avg_deck = (sum(deck_vals) / len(deck_vals)) if deck_vals else None
        avg_m = sum(r["matches"] for r in rows) / max(1, len(rows))

        self.roster_iq_rows = rows
        self._summary = {
            "has_audit": bool(scored),
            "is_v4": bool(v4_scored),
            "audit_ts": (self.audit_data or {}).get("audit_ts", ""),
            "total_games": int((self.audit_data or {}).get("total_games", 0)),
            "avg_pct": avg_pct,
            "avg_ci": avg_ci,
            "avg_elo": avg_elo,
            "avg_oneply": avg_1ply,
            "avg_heur": avg_heur,
            "avg_deck": avg_deck,
            "avg_matches": avg_m,
            "qualified_count": tier_counts["grandmaster"],
            "tier_counts": tier_counts,
            "cat_scores": {k: sum(v) / len(v) for k, v in cat_scores.items() if v},
            "top_model": max(scored, key=lambda r: r["iq"]) if scored else None,
            "bot_model": min(scored, key=lambda r: r["iq"]) if scored else None,
        }

        if v4_scored:
            self.status_var.set(
                rtl(f"آخر قياس موثوق: {self._summary['audit_ts']} — متوسط التقييم النهائي: {avg_pct:.1f}% (±{avg_ci:.1f}%) | المؤهّلون للبطاقات: {tier_counts['grandmaster']}/8")
            )
        elif scored:
            self.status_var.set(rtl("توجد بيانات قياس قديمة — اضغط «قياس التقييم النهائي الموثوق» للتحديث."))
        else:
            self.status_var.set(rtl(f"جاهز للقياس ({len(rows)} نموذجاً • متوسط التدريب {avg_m:,.0f}م) — اضغط زر القياس بالأعلى."))

    def _populate_iq_tree(self) -> None:
        self.iq_tree.delete(*self.iq_tree.get_children())
        fk = self.filter_var.get()
        ck = self.cat_var.get()

        filtered: List[Dict[str, Any]] = []
        for r in self.roster_iq_rows:
            if ck != "All" and r["category"] != ck:
                continue
            if fk == "top" and r["tier_key"] not in ("grandmaster", "pro"):
                continue
            if fk == "mid" and r["tier_key"] not in ("mid", "novice", "beginner"):
                continue
            if fk == "free" and r["category"] != "Free":
                continue
            filtered.append(r)

        filtered.sort(
            key=lambda r: (
                r["iq"] if r["iq"] is not None else -1.0,
                r["matches"],
            ),
            reverse=True,
        )

        for idx, r in enumerate(filtered, 1):
            pct_s = f"{r['iq']:.1f}%" if r["iq"] is not None else "--"
            ci_s = f"±{r['pct_ci']:.1f}%" if r["pct_ci"] is not None else "--"
            op_s = f"{r['vs_oneply']:.0f}%" if r["vs_oneply"] is not None else "--"
            hr_s = f"{r['vs_heuristic']:.0f}%" if r["vs_heuristic"] is not None else "--"
            dk_s = f"{r['deck_power']:.0f}%" if r["deck_power"] is not None else "--"
            self.iq_tree.insert(
                "", "end", iid=r["model_id"],
                values=(
                    rtl(r["diag"]),
                    rtl(r["tier_lbl"]),
                    f"{r['matches']:,}",
                    dk_s,
                    hr_s,
                    op_s,
                    ci_s,
                    pct_s,
                    rtl(r["label"]),
                    idx,
                ),
                tags=(r["row_tag"],),
            )

    # ------------------------------------------------------------------
    # Canvases: Clean 0-100% Hero Banner, 0-100% Ladder, Combat vs Deck
    # ------------------------------------------------------------------
    def _draw_hero_banner(self) -> None:
        cv = self.cv_hero
        cv.delete("all")
        w = max(700, cv.winfo_width())
        sm = self._summary

        if not sm.get("has_audit"):
            cv.create_text(
                w - 14, 24,
                text=rtl("التقييم النهائي الموثوق لذكاء النماذج (0% — 100%) جاهز للعمل"),
                anchor="e", fill=COL_GOLD, font=(FONT_UI, 13, "bold"),
            )
            cv.create_text(
                w - 14, 56,
                text=rtl("اضغط زر «قياس التقييم النهائي الموثوق» بالأعلى لحساب نسبة ذكاء كل نموذج بدقة ثابتة وفصل القتال عن الديك."),
                anchor="e", fill=FG_MUTED, font=(FONT_UI, 9),
            )
            return

        sc = float(sm["avg_pct"])
        ci = float(sm.get("avg_ci") or 0.0)
        tc = sm["tier_counts"]
        q_cnt = int(sm["qualified_count"])
        col = COL_GREEN if q_cnt >= 8 else (COL_CYAN if sc >= 70.0 else (COL_GOLD if sc >= 55.0 else COL_RED))

        cv.create_text(
            w - 14, 20,
            text=rtl(f"متوسط التقييم النهائي للـ 42 نموذجاً:  {sc:.1f}% (±{ci:.1f}%)   |   المؤهّلون لتقييم البطاقات:  {q_cnt} / 8"),
            anchor="e", fill=FG_TEXT, font=(FONT_UI, 12, "bold"),
        )
        op_s = f"{sm['avg_oneply']:.1f}%" if sm.get("avg_oneply") is not None else "--"
        hr_s = f"{sm['avg_heur']:.1f}%" if sm.get("avg_heur") is not None else "--"
        dk_s = f"{sm['avg_deck']:.1f}%" if sm.get("avg_deck") is not None else "--"
        cv.create_text(
            w - 14, 48,
            text=rtl(f"ضد القوي (1-Ply): {op_s}  •  ضد البشري: {hr_s}  •  متوسط قوة الديك: {dk_s}  •  متوسط التدريب: {sm['avg_matches']:,.0f}م"),
            anchor="e", fill=col, font=(FONT_UI, 9, "bold"),
        )
        cv.create_text(
            w - 14, 74,
            text=rtl(
                f"🏆 مؤهّل للبطاقات: {tc['grandmaster']}  |  💎 قوي: {tc['pro']}  |  "
                f"⚔️ متوسط: {tc['mid']}  |  🌱 يتعلّم/مبتدئ: {tc['novice'] + tc['beginner']}"
            ),
            anchor="e", fill=FG_TEXT, font=(FONT_UI, 9, "bold"),
        )

        # Clean 0-100% progress bar on left side
        bar_l, bar_r = 16, min(320, int(w * 0.29))
        bar_w = max(120, bar_r - bar_l)
        cv.create_rectangle(bar_l, 26, bar_r, 46, fill="#242C3D", outline=BG_BORDER)
        fw = int(bar_w * max(0.0, min(100.0, sc)) / 100.0)
        if fw > 0:
            cv.create_rectangle(bar_l, 26, bar_l + fw, 46, fill=col, outline="")
        for pct_mark, mlbl, mcol in ((70.0, "قوي 70%", COL_GOLD), (85.0, "تأهيل 85%", COL_GREEN)):
            mx = bar_l + bar_w * (pct_mark / 100.0)
            cv.create_line(mx, 20, mx, 52, fill=mcol, width=2)
            cv.create_text(mx, 11, text=rtl(mlbl), fill=mcol, font=(FONT_UI, 7, "bold"))

    def _draw_ladder_chart(self) -> None:
        cv = self.cv_ladder
        cv.delete("all")
        w = max(560, cv.winfo_width())
        sm = self._summary

        bar_l = 48
        bar_r = w - 48
        bar_w = max(200, bar_r - bar_l)
        y_top = 42
        y_bot = 88

        def _x(pct: float) -> float:
            return bar_l + bar_w * max(0.0, min(100.0, pct)) / 100.0

        zones = [
            (0.0, 40.0, "مبتدئ\n(0–39%)", "#3B1D22", "#F87171"),
            (40.0, 55.0, "يتعلّم\n(40–54%)", "#3D2616", "#FB923C"),
            (55.0, 70.0, "متوسط تكتيكي\n(55–69%)", "#373018", "#FACC15"),
            (70.0, 85.0, "قوي (قريب)\n(70–84%)", "#14314A", "#38BDF8"),
            (85.0, 100.0, "مؤهّل للبطاقات\n(85–100%)", "#113A2A", "#34D399"),
        ]
        for lo, hi, lbl, fill_c, txt_c in zones:
            x0, x1 = _x(lo), _x(hi)
            cv.create_rectangle(x0, y_top, x1, y_bot, fill=fill_c, outline=BG_BORDER)
            cv.create_text((x0 + x1) / 2, (y_top + y_bot) / 2, text=rtl(lbl), fill=txt_c, font=(FONT_UI, 8, "bold"), justify="center")

        if not sm.get("has_audit"):
            cv.create_text(w // 2, 145, text=rtl("اضغط زر القياس لإظهار موقع نماذجك على مقياس 0% — 100%."), fill=FG_MUTED, font=(FONT_UI, 9))
            return

        avg_p = float(sm["avg_pct"])
        avg_ci = float(sm.get("avg_ci") or 4.0)
        top_r = sm["top_model"]
        bot_r = sm["bot_model"]

        markers = [
            (bot_r["iq"], bot_r["pct_low"], bot_r["pct_high"], f"الأقل: {bot_r['label']} ({bot_r['iq']:.1f}% ±{bot_r['pct_ci']:.1f}%)", COL_RED, 122),
            (avg_p, max(0.0, avg_p - avg_ci), min(100.0, avg_p + avg_ci), f"★ متوسط الـ 42 نموذجاً ({avg_p:.1f}% ±{avg_ci:.1f}%)", COL_GOLD, 156),
            (top_r["iq"], top_r["pct_low"], top_r["pct_high"], f"الأعلى: {top_r['label']} ({top_r['iq']:.1f}% ±{top_r['pct_ci']:.1f}%)", COL_GREEN, 190),
        ]
        for val, lo, hi, lbl, mcol, my in markers:
            px = _x(float(val))
            x_lo = _x(float(lo if lo is not None else val))
            x_hi = _x(float(hi if hi is not None else val))
            cv.create_line(x_lo, my - 11, x_hi, my - 11, fill=mcol, width=3)
            cv.create_line(x_lo, my - 16, x_lo, my - 6, fill=mcol, width=2)
            cv.create_line(x_hi, my - 16, x_hi, my - 6, fill=mcol, width=2)
            cv.create_oval(px - 5, my - 16, px + 5, my - 6, fill=mcol, outline="#FFFFFF")
            tx = max(150, min(w - 150, px))
            cv.create_text(tx, my + 4, text=rtl(lbl), fill=mcol, font=(FONT_UI, 8, "bold"))

    def _draw_extremes_chart(self) -> None:
        cv = self.cv_ext
        cv.delete("all")
        w = max(500, cv.winfo_width())
        h = max(220, cv.winfo_height())

        sm = self._summary
        if not sm.get("has_audit"):
            cv.create_text(w // 2, h // 2, text=rtl("بانتظار القياس لرسم أعلى 6 نماذج وأقوى 6 ديكات."), fill=FG_MUTED, font=(FONT_UI, 9))
            return

        scored = sorted([r for r in self.roster_iq_rows if r["iq"] is not None], key=lambda r: r["iq"], reverse=True)
        top6 = scored[:6]
        scored_deck = sorted([r for r in self.roster_iq_rows if r["deck_power"] is not None], key=lambda r: r["deck_power"], reverse=True)
        top6_deck = scored_deck[:6] if scored_deck else list(reversed(scored[-6:]))
        mid_x = w // 2

        cv.create_text(w - 12, 14, text=rtl("أعلى 6 نماذج في التقييم النهائي (ذكاء القتال %)"), anchor="e", fill=COL_GREEN, font=(FONT_UI, 8, "bold"))
        for i, r in enumerate(top6):
            y = 36 + i * 26
            col = COL_GREEN if r["tier_key"] == "grandmaster" else (COL_CYAN if r["iq"] >= 70.0 else COL_GOLD)
            op_s = f"  (1-Ply: {r['vs_oneply']:.0f}%)" if r["vs_oneply"] is not None else ""
            cv.create_text(w - 12, y, text=rtl(f"{i+1}. {r['label']}{op_s}"), anchor="e", fill=FG_TEXT, font=(FONT_UI, 8, "bold"))
            cv.create_text(mid_x + 12, y, text=f"{r['iq']:.1f}%", anchor="w", fill=col, font=(FONT_UI, 9, "bold"))

        cv.create_line(mid_x, 8, mid_x, 190, fill=BG_BORDER)

        if scored_deck:
            cv.create_text(mid_x - 12, 14, text=rtl("أقوى 6 ديكات منفصلة (قوة الديك %)"), anchor="e", fill=COL_GOLD, font=(FONT_UI, 8, "bold"))
            for i, r in enumerate(top6_deck):
                y = 36 + i * 26
                d_wr = float(r["deck_power"])
                col = COL_GREEN if d_wr >= 60.0 else (COL_CYAN if d_wr >= 45.0 else COL_RED)
                cv.create_text(mid_x - 12, y, text=rtl(f"{i+1}. {r['label']}  (قتال {r['iq']:.0f}%)"), anchor="e", fill=FG_TEXT, font=(FONT_UI, 8))
                cv.create_text(12, y, text=f"{d_wr:.0f}%", anchor="w", fill=col, font=(FONT_UI, 9, "bold"))
        else:
            cv.create_text(mid_x - 12, 14, text=rtl("أقل 6 نماذج حالياً"), anchor="e", fill=COL_RED, font=(FONT_UI, 8, "bold"))
            for i, r in enumerate(top6_deck):
                y = 36 + i * 26
                cv.create_text(mid_x - 12, y, text=rtl(f"{i+1}. {r['label']}"), anchor="e", fill=FG_TEXT, font=(FONT_UI, 8))
                cv.create_text(12, y, text=f"{r['iq']:.1f}%", anchor="w", fill=COL_RED, font=(FONT_UI, 9, "bold"))

        cv.create_line(10, 196, w - 10, 196, fill=BG_BORDER)
        cat_lbls = [("Playstyle", "الأساليب"), ("Environment", "العناصر"), ("Tribe", "العشائر"), ("Free", "الأحرار"), ("Anomaly", "Glitch_41"), ("Blitz", "Blitz_42")]
        parts = []
        for ck, clbl in cat_lbls:
            v = sm["cat_scores"].get(ck)
            if v is not None:
                parts.append(f"{clbl}: {v:.1f}%")
        cv.create_text(w // 2, 222, text=rtl("متوسط التقييم النهائي (%) حسب القسم:  " + "   |   ".join(parts)), fill=COL_CYAN, font=(FONT_UI, 9, "bold"))

    # ------------------------------------------------------------------
    # Single Reliable Background Runner
    # ------------------------------------------------------------------
    def _start_audit(self, games_per_mode: int = DEFAULT_RELIABLE_EVAL_GAMES) -> None:
        if self._audit_running:
            return
        self._audit_running = True
        self.btn_quick.config(state="disabled")
        self.status_var.set(rtl("جاري قياس التقييم النهائي الموثوق لكل الـ 42 نموذجاً (عبر 4 أنوية)..."))
        saved_dir = self.store.saved_models_dir

        def _worker() -> None:
            try:
                def _on_prog(cur: int, tot: int, nm: str) -> None:
                    self.parent.after(
                        0,
                        lambda c=cur, t=tot, n=nm: self.status_var.set(rtl(f"جاري القياس الموثوق ({c}/{t}): {n}...")),
                    )

                res = run_roster_iq_benchmark(
                    self.db,
                    saved_models_dir=saved_dir,
                    games_per_model_mode=games_per_mode,
                    progress_cb=_on_prog,
                )
                self._save_cache(res)

                def _done_ok() -> None:
                    self._audit_running = False
                    self.btn_quick.config(state="normal")
                    self.refresh()

                self.parent.after(0, _done_ok)
            except Exception as err:
                def _done_err(msg: str = str(err)) -> None:
                    self._audit_running = False
                    self.btn_quick.config(state="normal")
                    self.status_var.set(rtl(f"تعذر إكمال القياس: {msg[:80]}"))

                self.parent.after(0, _done_err)

        threading.Thread(target=_worker, daemon=True).start()
