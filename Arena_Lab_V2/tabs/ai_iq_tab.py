# -*- coding: utf-8 -*-
"""
Arena Lab V3 — Tab #18: Master Fighter V3 Intelligence, Difficulty Ladder &
Frozen-Master 42-Deck Balance Dashboard (`ai_iq_tab.py`).

Pure V3 Read-Only Dashboard (English UI per project standard):
  1. Live Master Fighter V3 Training & Graduation KPIs (`logs/v3_master/live_progress.json`,
     `benchmarks/master_fighter_v3/trainer_state.json`, `benchmarks/master_fighter_v3_frozen/master_frozen_meta.json`).
  2. 6-Stage Card Mastery Funnel across all 1,450 trainable cards (`logs/v3_master/card_mastery_funnel.json`).
  3. 5-Tier Single-Player Difficulty Ladder (`benchmarks/difficulty_ladder/ladder_manifest.json`).
  4. 42-Model V3 Frozen-Master Deck Power & Balance Ranking (`logs/v3_deck_league/balance_report_v3.json`)
     with cryptographic RAM + Disk SHA-256 Freeze Guard badge.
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

LADDER_TIER_ORDER = [
    ("tier1_novice", "Tier 1 - Novice", 1150, "Random>=78%, Heur>=45%"),
    ("tier2_apprentice", "Tier 2 - Apprentice", 1300, "Heur>=72%"),
    ("tier3_tactician", "Tier 3 - Tactician", 1500, "1-Ply>=45%"),
    ("tier4_veteran", "Tier 4 - Veteran", 1650, "1-Ply>=58%"),
    ("tier5_grandmaster", "Tier 5 - Grandmaster", 1760, "Graduated (1sLB>=68%)"),
    ("tier6_apex", "Tier 6 - Apex Mythic", 1920, "Apex (1sLB>=85% vs 1-Ply)"),
]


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


class ModelIntelligenceTab:
    """Tab #18: Arena Lab V3 Master Fighter, Difficulty Ladder & 42-Deck Balance Dashboard."""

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
        self._is_dirty = True

        self.source_var = tk.StringVar(value="Source: Local Arena Lab V3")
        self.live_var = tk.StringVar(value="Waiting for Master Fighter V3 training data...")
        self.funnel_var = tk.StringVar(value="6-Stage Mastery Funnel (1,450 trainable cards): No games recorded yet.")

        self.kpi_vars: Dict[str, tk.StringVar] = {}
        self.kpi_sub_vars: Dict[str, tk.StringVar] = {}
        self.kpi_val_labels: Dict[str, tk.Label] = {}

        self._build_layout()

    def _active_lab_root(self) -> str:
        """Resolves the active Arena_Lab root directory (Local OR PC #2 Y:\\) from `self.store.logs_dir`."""
        logs_abs = os.path.abspath(self.store.logs_dir)
        base = os.path.basename(logs_abs).lower()
        if base.startswith("logs"):
            return os.path.dirname(logs_abs)
        return os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

    def _build_layout(self) -> None:
        root = tk.Frame(self.parent, bg=BG_DARK)
        root.pack(fill="both", expand=True, padx=10, pady=8)

        # --- Top Header Bar ---
        hdr = tk.Frame(root, bg=BG_PANEL, highlightbackground=BG_BORDER, highlightthickness=1, padx=12, pady=8)
        hdr.pack(fill="x", pady=(0, 8))
        tk.Label(
            hdr,
            text="ARENA LAB V3 — MASTER FIGHTER INTELLIGENCE, DIFFICULTY LADDER & FROZEN-MASTER 42-DECK BALANCE",
            bg=BG_PANEL, fg=FG_TEXT, font=(FONT_UI, 11, "bold"),
        ).pack(side="left")
        tk.Button(
            hdr, text="Refresh V3 Dashboard", command=self.refresh,
            bg=COL_BLUE, fg="#FFFFFF", activebackground="#1D4ED8",
            font=(FONT_UI, 9, "bold"), relief="flat", padx=12, pady=4, cursor="hand2",
        ).pack(side="right")
        tk.Label(
            hdr, textvariable=self.source_var, bg=BG_PANEL, fg=COL_CYAN, font=("Consolas", 9, "bold")
        ).pack(side="right", padx=(0, 14))

        # --- 6 KPI Cards ---
        kpi_row = tk.Frame(root, bg=BG_DARK)
        kpi_row.pack(fill="x", pady=(0, 8))
        specs = [
            ("status", "Master Fighter Status", COL_BLUE),
            ("promo", "400-Pair Promotion Gate", COL_GREEN),
            ("oneply", "vs 1-Ply Fixed Ruler", COL_GOLD),
            ("heur", "vs Heuristic & Random", COL_CYAN),
            ("holdout", "Holdout-20 Unseen Probe", COL_PURPLE),
            ("freeze", "Freeze Guard (SHA-256)", COL_GREEN),
        ]
        for key, title, accent in specs:
            card = tk.Frame(kpi_row, bg=BG_CARD, highlightbackground=BG_BORDER, highlightthickness=1, padx=10, pady=8)
            card.pack(side="left", fill="both", expand=True, padx=3)
            tk.Label(card, text=title, bg=BG_CARD, fg=FG_MUTED, font=(FONT_UI, 8, "bold")).pack(anchor="w")
            v = tk.StringVar(value="--")
            sv = tk.StringVar(value="")
            lbl = tk.Label(card, textvariable=v, bg=BG_CARD, fg=accent, font=(FONT_UI, 12, "bold"))
            lbl.pack(anchor="w", pady=(2, 1))
            tk.Label(card, textvariable=sv, bg=BG_CARD, fg=FG_MUTED, font=("Consolas", 8)).pack(anchor="w")
            self.kpi_vars[key] = v
            self.kpi_sub_vars[key] = sv
            self.kpi_val_labels[key] = lbl

        # --- Live Training Strip & 6-Stage Mastery Funnel ---
        strip = tk.Frame(root, bg=BG_PANEL, highlightbackground=BG_BORDER, highlightthickness=1, padx=12, pady=7)
        strip.pack(fill="x", pady=(0, 8))
        tk.Label(
            strip, textvariable=self.live_var, bg=BG_PANEL, fg="#38BDF8",
            font=("Consolas", 9, "bold"), anchor="w", justify="left",
        ).pack(fill="x")
        tk.Label(
            strip, textvariable=self.funnel_var, bg=BG_PANEL, fg=FG_TEXT,
            font=("Consolas", 9), anchor="w", justify="left",
        ).pack(fill="x", pady=(3, 0))

        # --- Split Tables: Difficulty Ladder (Left) + 42-Deck Balance (Right) ---
        mid = tk.Frame(root, bg=BG_DARK)
        mid.pack(fill="both", expand=True)

        # Left Panel: 5-Tier Single-Player Difficulty Ladder
        left = tk.Frame(mid, bg=BG_PANEL, highlightbackground=BG_BORDER, highlightthickness=1, padx=8, pady=8)
        left.pack(side="left", fill="both", expand=False, padx=(0, 6))
        left.configure(width=470)
        tk.Label(
            left, text="5-Tier Single-Player Difficulty Ladder (Auto-Captured)",
            bg=BG_PANEL, fg=COL_GOLD, font=(FONT_UI, 10, "bold"),
        ).pack(anchor="w", pady=(0, 6))

        l_cols = ("tier", "status", "cycle", "rand", "heur", "oneply")
        self.ladder_tree = ttk.Treeview(left, columns=l_cols, show="headings", height=12)
        for c, h, w in (
            ("tier", "Difficulty Tier", 145),
            ("status", "Status", 75),
            ("cycle", "Cycle", 52),
            ("rand", "vs Rand", 62),
            ("heur", "vs Heur", 62),
            ("oneply", "vs 1-Ply", 64),
        ):
            self.ladder_tree.heading(c, text=h)
            self.ladder_tree.column(c, width=w, anchor="center" if c != "tier" else "w")
        self.ladder_tree.pack(fill="both", expand=True)

        # Right Panel: 42-Model V3 Frozen-Master Deck Power & Balance
        right = tk.Frame(mid, bg=BG_PANEL, highlightbackground=BG_BORDER, highlightthickness=1, padx=8, pady=8)
        right.pack(side="left", fill="both", expand=True)
        tk.Label(
            right, text="42-Model V3 Deck Power & Style Balance (Piloted by Cryptographically Frozen Master)",
            bg=BG_PANEL, fg=COL_GREEN, font=(FONT_UI, 10, "bold"),
        ).pack(anchor="w", pady=(0, 6))

        r_cols = ("model", "cat", "wr", "worst", "style", "fit", "settled", "diag")
        self.deck_tree = ttk.Treeview(right, columns=r_cols, show="headings", height=16)
        for c, h, w in (
            ("model", "Model ID", 125),
            ("cat", "Category", 82),
            ("wr", "Mean WR %", 78),
            ("worst", "Worst %", 72),
            ("style", "Style %", 70),
            ("fit", "Fitness %", 74),
            ("settled", "Settled", 64),
            ("diag", "Balance Diagnosis", 140),
        ):
            self.deck_tree.heading(c, text=h)
            self.deck_tree.column(c, width=w, anchor="center" if c not in ("model", "diag") else "w")
        ysb = ttk.Scrollbar(right, orient="vertical", command=self.deck_tree.yview)
        self.deck_tree.configure(yscrollcommand=ysb.set)
        self.deck_tree.pack(side="left", fill="both", expand=True)
        ysb.pack(side="right", fill="y")

    def refresh(self) -> None:
        lab_root = self._active_lab_root()
        self.source_var.set(f"Source: {lab_root}")

        state = _read_json_safe(os.path.join(lab_root, "benchmarks", "master_fighter_v3", "trainer_state.json")) or {}
        live = _read_json_safe(os.path.join(lab_root, "logs", "v3_master", "live_progress.json")) or {}
        status = _read_json_safe(os.path.join(lab_root, "logs", "v3_master", "status.json")) or {}
        frozen_meta = _read_json_safe(os.path.join(lab_root, "benchmarks", "master_fighter_v3_frozen", "master_frozen_meta.json"))
        funnel_raw = _read_json_safe(os.path.join(lab_root, "logs", "v3_master", "card_mastery_funnel.json")) or {}
        ladder = _read_json_safe(os.path.join(lab_root, "benchmarks", "difficulty_ladder", "ladder_manifest.json")) or {}
        league = _read_json_safe(os.path.join(lab_root, "logs", "v3_deck_league", "balance_report_v3.json")) or {}

        # 1. KPI Cards
        cyc = int(state.get("cycle", 0))
        tot_g = int(state.get("total_games", 0))
        grad = bool(state.get("graduated", False)) or (frozen_meta is not None)
        self.kpi_vars["status"].set("GRADUATED" if grad else f"Cycle {cyc}")
        self.kpi_val_labels["status"].config(fg=COL_GREEN if grad else COL_BLUE)
        self.kpi_sub_vars["status"].set(f"Train Games: {tot_g:,} | 123 Actions")

        promos = int(state.get("promotions", 0))
        rejs = int(state.get("rejections", 0))
        self.kpi_vars["promo"].set(f"{promos} / {promos + rejs}")
        last_p = status.get("promotion") or {}
        if last_p:
            self.kpi_sub_vars["promo"].set(
                f"Last WR={last_p.get('wr_pct', 0):.1f}% (1sLB={last_p.get('ci95_1s_lo_pct', 0):.1f}%)"
            )
        else:
            self.kpi_sub_vars["promo"].set("Gate: 400p (1s 95% LB > 50%)")

        rm = state.get("last_ruler_metrics") or {}
        r1 = rm.get("vs_oneply") or {}
        rh = rm.get("vs_heuristic") or {}
        rr = rm.get("vs_random") or {}
        if r1:
            self.kpi_vars["oneply"].set(f"{r1.get('wr_pct', 0):.1f}%")
            self.kpi_sub_vars["oneply"].set(
                f"1sLB={r1.get('ci95_1s_lo_pct', 0):.1f}% (Target >=68%)"
            )
        else:
            self.kpi_vars["oneply"].set("--")
            self.kpi_sub_vars["oneply"].set("Evaluates every 2 cycles")

        if rh or rr:
            self.kpi_vars["heur"].set(f"{rh.get('wr_pct', 0):.1f}% / {rr.get('wr_pct', 0):.1f}%")
            self.kpi_sub_vars["heur"].set("SmartHeuristic / Random")
        else:
            self.kpi_vars["heur"].set("--")
            self.kpi_sub_vars["heur"].set("Target: >=90% / >=96%")

        ho = state.get("last_holdout_metrics") or {}
        if ho:
            self.kpi_vars["holdout"].set(f"{ho.get('wr_pct', 0):.1f}%")
            self.kpi_sub_vars["holdout"].set(f"20 Unseen Cards ({ho.get('pairs', 0)}p)")
        else:
            self.kpi_vars["holdout"].set("--")
            self.kpi_sub_vars["holdout"].set("20 Stratified Unseen Cards")

        if frozen_meta:
            sha = str(frozen_meta.get("ram_sha256", ""))[:12]
            self.kpi_vars["freeze"].set("LOCKED OK")
            self.kpi_val_labels["freeze"].config(fg=COL_GREEN)
            self.kpi_sub_vars["freeze"].set(f"SHA256: {sha}...")
        elif league.get("freeze_verified"):
            sha = str(league.get("master_ram_sha256", ""))[:12]
            self.kpi_vars["freeze"].set("P3 VERIFIED")
            self.kpi_val_labels["freeze"].config(fg=COL_GREEN)
            self.kpi_sub_vars["freeze"].set(f"SHA256: {sha}...")
        else:
            sha = str(state.get("champion_ram_sha256", ""))[:12]
            self.kpi_vars["freeze"].set("TRAINING")
            self.kpi_val_labels["freeze"].config(fg=COL_GOLD)
            self.kpi_sub_vars["freeze"].set(f"Champ SHA: {sha or '--'}")

        # 2. Live Strip & 6-Stage Mastery Funnel
        if live:
            self.live_var.set(f"LIVE: {live.get('title', '')} | {live.get('stats', '')}  ({live.get('updated_at', '')})")
        elif state:
            self.live_var.set(f"Master Fighter V3 ready at Cycle {cyc} (Last saved: {state.get('updated_at', '--')})")
        else:
            self.live_var.set("No Master Fighter V3 run found in this folder yet. Launch P2 from Arena Trainer!")

        fs = funnel_raw.get("summary") or state.get("funnel_summary") or {}
        if fs:
            self.funnel_var.set(
                f"6-Stage Card Mastery Funnel ({fs.get('trainable_total', max(1, self.db.num_cards - 20))} Trainable Cards):  "
                f"S1 Seen {fs.get('stage1_pct', 0)}% ({fs.get('stage1_seen_in_deck', 0)})  ->  "
                f"S2 Drawn {fs.get('stage2_pct', 0)}%  ->  "
                f"S3 Playable {fs.get('stage3_pct', 0)}%  ->  "
                f"S4 Played {fs.get('stage4_pct', 0)}%  ->  "
                f"S5 Impact {fs.get('stage5_pct', 0)}%  ->  "
                f"S6 Mastery {fs.get('stage6_pct', 0)}% ({fs.get('stage6_winning_mastery', 0)})"
            )
        else:
            self.funnel_var.set("6-Stage Card Mastery Funnel: Waiting for first completed rollout cycle...")

        # 3. Difficulty Ladder Table
        for item in self.ladder_tree.get_children():
            self.ladder_tree.delete(item)
        tiers_map = ladder.get("tiers") or {}
        for tkey, label, _elo, req in LADDER_TIER_ORDER:
            if tkey in tiers_map:
                ti = tiers_map[tkey]
                self.ladder_tree.insert(
                    "", "end",
                    values=(
                        label, "CAPTURED", f"C{ti.get('cycle', 0)}",
                        f"{ti.get('wr_random_pct', 0):.1f}%",
                        f"{ti.get('wr_heuristic_pct', 0):.1f}%",
                        f"{ti.get('wr_oneply_pct', 0):.1f}%",
                    ),
                )
            else:
                self.ladder_tree.insert("", "end", values=(label, "Pending", "-", req, "-", "-"))

        # 4. 42-Model V3 Frozen-Master Deck Power & Balance Table
        for item in self.deck_tree.get_children():
            self.deck_tree.delete(item)
        rankings = league.get("rankings") or []
        for r in rankings:
            wr = float(r.get("mean_wr_pct", 50.0))
            if wr < 45.0:
                diag = "UNDERPOWERED (<45%)"
            elif wr > 55.0:
                diag = "OVERPOWERED (>55%)"
            else:
                diag = "BALANCED (45-55%)"
            self.deck_tree.insert(
                "", "end",
                values=(
                    r.get("model_id", ""),
                    r.get("category", ""),
                    f"{wr:.1f}%",
                    f"{float(r.get('worst_matchup_pct', 0.0)):.1f}%",
                    f"{float(r.get('style_mastery_pct', 0.0)):.1f}%",
                    f"{float(r.get('fitness_pct', 0.0)):.1f}%",
                    "YES" if r.get("settled") else "Evolving",
                    diag,
                ),
            )
