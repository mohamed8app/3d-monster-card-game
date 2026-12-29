# -*- coding: utf-8 -*-
"""
Arena Lab V3 — Universal Master Fighter & Frozen-Master 42-Deck League Launcher (Tkinter Desktop App).
Clean Pure-V3 Control Center (100% English UI):
  - Phase 2 (P2): Universal Master Fighter V3 (123 explicit-target actions, Smoothed PFSP,
                  400-pair Promotion Gate, 6-Stage Card Mastery Funnel, 5-Tier Difficulty Ladder)
  - Phase 3 (P3): 42-Model Generational Deck League under Cryptographically Frozen Master Fighter
                  (RAM + Disk SHA-256 Guard) + Pure V3 `logs_v3/` Analytics Audit
  - Phase 4 (P4): Export V3 Master Fighter (FP32 + Android FP16), 5-Tier Ladder & 42 Decks to Unity
  - Full Remote PC #2 Control & Live Progress Monitoring (works with BOTH `pc2_headless_worker.py`
    and direct `Start_Master_Fighter_V3.bat` runs via `logs/v3_master/live_progress.json`)
"""

from __future__ import annotations

import gc
import json
import os
import subprocess
import sys
import threading
import time
import tkinter as tk
from tkinter import messagebox, ttk
from typing import Any, Dict, Optional

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for _p in (ROOT_DIR, os.path.join(ROOT_DIR, "app"), os.path.join(ROOT_DIR, "tabs")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from engine.venv_bootstrap import ensure_venv

ensure_venv(__file__, require_torch=True)

from engine.card_model import get_card_db
from engine.roster_40 import ROSTER_40
from pc2_headless_worker import (
    perform_v3_clean_reset,
    play_training_complete_sound_10s,
    resolve_pc2_remote_logs_dir,
    resolve_pc2_remote_root,
)
from trainer.stats_store import _atomic_write_json, _read_json

# === Dark Theme Palette ===
BG_DARK = "#12151C"
BG_PANEL = "#1B202B"
BG_INPUT = "#252C3A"
FG_TEXT = "#EAEFF7"
FG_MUTED = "#98A4B8"
ACCENT_BLUE = "#3B82F6"
ACCENT_GREEN = "#10B981"
ACCENT_RED = "#EF4444"
ACCENT_GOLD = "#F59E0B"
ACCENT_CYAN = "#06B6D4"
ACCENT_PURPLE = "#8B5CF6"


def _read_json_safe(path: str) -> Dict[str, Any]:
    try:
        if os.path.isfile(path):
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                return data
    except Exception:
        pass
    return {}


class ArenaTrainerApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Deck of Veils — Arena Trainer")
        self.root.geometry("1060x780")
        self.root.minsize(960, 720)
        self.root.configure(bg=BG_DARK)

        self.db = get_card_db()
        self.stop_event = threading.Event()
        self.worker_thread: Optional[threading.Thread] = None
        self.is_running = False
        self._remote_monitoring = False
        self._seen_remote_logs: list[str] = []

        # Always target THIS PC (Local) — no remote/local confusion
        self.exec_target_var = tk.StringVar(value="local")

        # Phase 2 (Master Fighter) parameters
        self.cycles_var = tk.StringVar(value="150")
        self.games_per_cycle_var = tk.StringVar(value="128")
        self.promo_pairs_var = tk.StringVar(value="400")
        self.camp_var = tk.StringVar(value="15")
        self.continue_grad_var = tk.BooleanVar(value=True)

        # Phase 3 (Core 30 / Meta-Breaker 10 League) parameters
        self.generations_var = tk.StringVar(value="5")
        self.rounds_var = tk.StringVar(value="2")
        self.allow_fallback_var = tk.BooleanVar(value=True)

        # Live status variables
        self.pc2_badge_var = tk.StringVar(value="PC #2 Status: Checking...")
        self.p2_banner_var = tk.StringVar(value="Master Fighter: Checking checkpoint...")
        self.p3_banner_var = tk.StringVar(value="Core 30 League: Checking checkpoint...")
        self.prog_title_var = tk.StringVar(value="Idle — Ready to start Master Fighter or any League (Core 30 / Open Meta 20 / Meta-Breaker 10).")
        self.prog_pct_var = tk.StringVar(value="0.0%")
        self.overall_title_var = tk.StringVar(value="Overall Session: Idle (0 / 0)")
        self.overall_pct_var = tk.StringVar(value="0.0%")
        self.prog_stats_var = tk.StringVar(value="Cycle --  |  Promotions --  |  Ladder Tiers --/6  |  Speed: --")

        self.exec_target_var.trace_add("write", lambda *_: self._refresh_checkpoint_banner())

        self._setup_styles()
        self._build_ui()
        self._refresh_checkpoint_banner()
        self._poll_live_status()

        self._log(
            f"Arena Lab V3 ready. Loaded {self.db.num_cards:,} cards (1,450 trainable + 20 holdout) "
            f"and {len(ROSTER_40)} deck archetypes."
        )
        self._log(
            "Pure V3 Workflow: [1] Train Master Fighter V3 (P2) -> [2] Evolve 42 Decks under Frozen Master (P3) "
            "-> [3] Inspect Balance in V3 Analytics -> [4] Export FP32/FP16 & Decks to Unity (P4)."
        )

    def _setup_styles(self) -> None:
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure(
            "Green.Horizontal.TProgressbar",
            troughcolor=BG_INPUT,
            background=ACCENT_GREEN,
            borderwidth=0,
            thickness=20,
        )
        style.configure(
            "Cyan.Horizontal.TProgressbar",
            troughcolor=BG_INPUT,
            background=ACCENT_CYAN,
            borderwidth=0,
            thickness=14,
        )

    def _build_ui(self) -> None:
        # --- Header ---
        hdr = tk.Frame(self.root, bg=BG_PANEL, padx=16, pady=12)
        hdr.pack(fill="x", padx=12, pady=(12, 6))

        left_h = tk.Frame(hdr, bg=BG_PANEL)
        left_h.pack(side="left", fill="x", expand=True)
        tk.Label(
            left_h,
            text="ARENA TRAINER",
            bg=BG_PANEL, fg=FG_TEXT, font=("Segoe UI", 14, "bold"),
        ).pack(anchor="w")
        tk.Label(
            left_h,
            text=f"Master Fighter  •  Core 30  •  Open Meta 20  •  Meta-Breaker 10  |  {self.db.num_cards:,} Cards",
            bg=BG_PANEL, fg=FG_MUTED, font=("Segoe UI", 9),
        ).pack(anchor="w")

        right_h = tk.Frame(hdr, bg=BG_PANEL)
        right_h.pack(side="right")
        tk.Label(
            right_h, text=f"LOCAL: {os.environ.get('COMPUTERNAME', 'THIS PC')}",
            bg=BG_INPUT, fg=ACCENT_GREEN, font=("Segoe UI", 9, "bold"), padx=10, pady=6,
        ).pack(side="right")

        # --- Live Checkpoint Banner ---
        ckpt = tk.Frame(self.root, bg=BG_PANEL, padx=16, pady=10)
        ckpt.pack(fill="x", padx=12, pady=4)
        tk.Label(
            ckpt, textvariable=self.p2_banner_var, bg=BG_PANEL, fg="#4ADE80",
            font=("Consolas", 9, "bold"), anchor="w",
        ).pack(fill="x")
        tk.Label(
            ckpt, textvariable=self.p3_banner_var, bg=BG_PANEL, fg="#38BDF8",
            font=("Consolas", 9, "bold"), anchor="w",
        ).pack(fill="x", pady=(4, 0))

        # --- V3 Configuration Panel ---
        cfg = tk.Frame(self.root, bg=BG_PANEL, padx=16, pady=12)
        cfg.pack(fill="x", padx=12, pady=4)

        # Row 1: Master Fighter
        r1 = tk.Frame(cfg, bg=BG_PANEL)
        r1.pack(fill="x", pady=(0, 8))
        tk.Label(
            r1, text="Master Fighter:", bg=BG_PANEL, fg=ACCENT_GREEN,
            font=("Segoe UI", 10, "bold"), width=18, anchor="w",
        ).pack(side="left")

        tk.Label(r1, text="Cycles:", bg=BG_PANEL, fg=FG_TEXT, font=("Segoe UI", 9, "bold")).pack(side="left")
        tk.Entry(
            r1, textvariable=self.cycles_var, width=5, bg=BG_INPUT, fg=FG_TEXT,
            insertbackground=FG_TEXT, font=("Segoe UI", 10, "bold"), relief="flat", justify="center",
        ).pack(side="left", padx=(4, 6))

        tk.Button(
            r1, text="Quick (50c/64g)",
            command=lambda: (self.cycles_var.set("50"), self.games_per_cycle_var.set("64"), self.promo_pairs_var.set("400")),
            bg=BG_INPUT, fg=FG_TEXT, activebackground=ACCENT_BLUE, relief="flat",
            font=("Segoe UI", 8, "bold"), padx=7, pady=2, cursor="hand2",
        ).pack(side="left", padx=2)
        tk.Button(
            r1, text="Apex Night (150c/128g)",
            command=lambda: (self.cycles_var.set("150"), self.games_per_cycle_var.set("128"), self.promo_pairs_var.set("400"), self.continue_grad_var.set(True)),
            bg="#78350F", fg="#FDE68A", activebackground=ACCENT_GOLD, activeforeground="#111827", relief="flat",
            font=("Segoe UI", 8, "bold"), padx=7, pady=2, cursor="hand2",
        ).pack(side="left", padx=2)
        tk.Button(
            r1, text="Deep (300c/128g)",
            command=lambda: (self.cycles_var.set("300"), self.games_per_cycle_var.set("128"), self.promo_pairs_var.set("400"), self.continue_grad_var.set(True)),
            bg=BG_INPUT, fg=FG_TEXT, activebackground=ACCENT_PURPLE, relief="flat",
            font=("Segoe UI", 8, "bold"), padx=7, pady=2, cursor="hand2",
        ).pack(side="left", padx=2)
        tk.Button(
            r1, text="∞ Forever",
            command=lambda: (self.cycles_var.set("999999"), self.games_per_cycle_var.set("128"), self.promo_pairs_var.set("400"), self.continue_grad_var.set(True)),
            bg="#065F46", fg="#A7F3D0", activebackground=ACCENT_GREEN, activeforeground="#FFFFFF", relief="flat",
            font=("Segoe UI", 8, "bold"), padx=7, pady=2, cursor="hand2",
        ).pack(side="left", padx=2)

        tk.Label(r1, text="  Games/Cyc:", bg=BG_PANEL, fg=FG_TEXT, font=("Segoe UI", 9, "bold")).pack(side="left", padx=(8, 3))
        tk.Entry(
            r1, textvariable=self.games_per_cycle_var, width=4, bg=BG_INPUT, fg=FG_TEXT,
            insertbackground=FG_TEXT, font=("Segoe UI", 10, "bold"), relief="flat", justify="center",
        ).pack(side="left")

        tk.Label(r1, text="  Promo:", bg=BG_PANEL, fg=FG_TEXT, font=("Segoe UI", 9, "bold")).pack(side="left", padx=(8, 3))
        tk.Entry(
            r1, textvariable=self.promo_pairs_var, width=4, bg=BG_INPUT, fg=FG_TEXT,
            insertbackground=FG_TEXT, font=("Segoe UI", 10, "bold"), relief="flat", justify="center",
        ).pack(side="left")

        tk.Label(r1, text="  Camp:", bg=BG_PANEL, fg=FG_TEXT, font=("Segoe UI", 9, "bold")).pack(side="left", padx=(8, 3))
        tk.Entry(
            r1, textvariable=self.camp_var, width=3, bg=BG_INPUT, fg=FG_TEXT,
            insertbackground=FG_TEXT, font=("Segoe UI", 10, "bold"), relief="flat", justify="center",
        ).pack(side="left")

        tk.Checkbutton(
            r1, text="Apex Mode (>85%)",
            variable=self.continue_grad_var, bg=BG_PANEL, fg=ACCENT_GOLD, selectcolor=BG_INPUT,
            activebackground=BG_PANEL, activeforeground=ACCENT_GOLD, font=("Segoe UI", 8, "bold"), cursor="hand2",
        ).pack(side="left", padx=(10, 0))

        # Row 2: Leagues
        r2 = tk.Frame(cfg, bg=BG_PANEL)
        r2.pack(fill="x")
        tk.Label(
            r2, text="Leagues (30 / 10):", bg=BG_PANEL, fg=ACCENT_CYAN,
            font=("Segoe UI", 10, "bold"), width=18, anchor="w",
        ).pack(side="left")

        tk.Label(r2, text="Generations:", bg=BG_PANEL, fg=FG_TEXT, font=("Segoe UI", 9, "bold")).pack(side="left")
        tk.Entry(
            r2, textvariable=self.generations_var, width=6, bg=BG_INPUT, fg=FG_TEXT,
            insertbackground=FG_TEXT, font=("Segoe UI", 10, "bold"), relief="flat", justify="center",
        ).pack(side="left", padx=(4, 6))
        for preset in (1, 5, 10, 20):
            tk.Button(
                r2, text=str(preset), command=lambda n=preset: self.generations_var.set(str(n)),
                bg=BG_INPUT, fg=FG_TEXT, activebackground=ACCENT_CYAN, relief="flat",
                font=("Segoe UI", 8, "bold"), padx=7, pady=2, cursor="hand2",
            ).pack(side="left", padx=2)

        tk.Label(r2, text="  Rounds/Model:", bg=BG_PANEL, fg=FG_TEXT, font=("Segoe UI", 9, "bold")).pack(side="left", padx=(10, 4))
        tk.Entry(
            r2, textvariable=self.rounds_var, width=5, bg=BG_INPUT, fg=FG_TEXT,
            insertbackground=FG_TEXT, font=("Segoe UI", 10, "bold"), relief="flat", justify="center",
        ).pack(side="left")

        tk.Checkbutton(
            r2, text="Allow Champion Fallback (before Graduation)",
            variable=self.allow_fallback_var, bg=BG_PANEL, fg=FG_MUTED, selectcolor=BG_INPUT,
            activebackground=BG_PANEL, activeforeground=FG_TEXT, font=("Segoe UI", 8, "bold"), cursor="hand2",
        ).pack(side="left", padx=(14, 0))

        # --- Primary Action Buttons (Row 1: Master Fighter + Export + Stop) ---
        act = tk.Frame(self.root, bg=BG_DARK)
        act.pack(fill="x", padx=12, pady=(6, 4))

        self.btn_start_p2 = tk.Button(
            act, text="1. START / RESUME MASTER FIGHTER", command=self._start_v3_master,
            bg=ACCENT_GREEN, fg="#06281E", activebackground="#059669", activeforeground="#FFFFFF",
            font=("Segoe UI", 10, "bold"), relief="flat", padx=14, pady=11, cursor="hand2",
        )
        self.btn_start_p2.pack(side="left", fill="x", expand=True, padx=(0, 6))

        self.btn_stop = tk.Button(
            act, text="STOP & SAVE", command=self._stop_training,
            bg=ACCENT_RED, fg="#FFFFFF", activebackground="#DC2626",
            font=("Segoe UI", 10, "bold"), relief="flat", padx=16, pady=11, cursor="hand2", state="disabled",
        )
        self.btn_stop.pack(side="left")

        # --- Leagues Row (Row 2: Core 30 + Open Meta 20 + Meta-Breaker 10) ---
        act_leagues = tk.Frame(self.root, bg=BG_DARK)
        act_leagues.pack(fill="x", padx=12, pady=(0, 6))

        self.btn_start_p3 = tk.Button(
            act_leagues, text="2. CORE 30 LEAGUE (30 Models)", command=self._start_v3_deck_league,
            bg=ACCENT_CYAN, fg="#082F49", activebackground="#0891B2", activeforeground="#FFFFFF",
            font=("Segoe UI", 10, "bold"), relief="flat", padx=12, pady=10, cursor="hand2",
        )
        self.btn_start_p3.pack(side="left", fill="x", expand=True, padx=(0, 6))

        self.btn_start_om20 = tk.Button(
            act_leagues, text="3. OPEN META 20 LEAGUE (Free Meta)", command=self._start_open_meta_20,
            bg=ACCENT_GOLD, fg="#111827", activebackground="#D97706", activeforeground="#111827",
            font=("Segoe UI", 10, "bold"), relief="flat", padx=12, pady=10, cursor="hand2",
        )
        self.btn_start_om20.pack(side="left", fill="x", expand=True, padx=(0, 6))

        self.btn_start_mb10 = tk.Button(
            act_leagues, text="4. META-BREAKER 10 (Red-Team)", command=self._start_meta_breaker_10,
            bg="#B91C1C", fg="#FFFFFF", activebackground="#991B1B", activeforeground="#FFFFFF",
            font=("Segoe UI", 10, "bold"), relief="flat", padx=12, pady=10, cursor="hand2",
        )
        self.btn_start_mb10.pack(side="left", fill="x", expand=True)

        # --- Live Dual Progress Panel (Current Phase + Overall Session) ---
        prog_box = tk.Frame(self.root, bg=BG_PANEL, padx=16, pady=10)
        prog_box.pack(fill="x", padx=12, pady=4)

        p_hdr1 = tk.Frame(prog_box, bg=BG_PANEL)
        p_hdr1.pack(fill="x")
        tk.Label(
            p_hdr1, textvariable=self.prog_title_var, bg=BG_PANEL, fg=FG_TEXT,
            font=("Consolas", 10, "bold"), anchor="w",
        ).pack(side="left", fill="x", expand=True)
        tk.Label(
            p_hdr1, textvariable=self.prog_pct_var, bg=BG_PANEL, fg=ACCENT_GREEN,
            font=("Consolas", 11, "bold"), anchor="e", width=7,
        ).pack(side="right")
        self.progress = ttk.Progressbar(prog_box, style="Green.Horizontal.TProgressbar", mode="determinate")
        self.progress.pack(fill="x", pady=(4, 6))

        p_hdr2 = tk.Frame(prog_box, bg=BG_PANEL)
        p_hdr2.pack(fill="x")
        tk.Label(
            p_hdr2, textvariable=self.overall_title_var, bg=BG_PANEL, fg="#38BDF8",
            font=("Consolas", 9, "bold"), anchor="w",
        ).pack(side="left", fill="x", expand=True)
        tk.Label(
            p_hdr2, textvariable=self.overall_pct_var, bg=BG_PANEL, fg="#38BDF8",
            font=("Consolas", 9, "bold"), anchor="e", width=7,
        ).pack(side="right")
        self.overall_progress = ttk.Progressbar(prog_box, style="Cyan.Horizontal.TProgressbar", mode="determinate")
        self.overall_progress.pack(fill="x", pady=(3, 5))

        tk.Label(
            prog_box, textvariable=self.prog_stats_var, bg=BG_PANEL, fg=ACCENT_GOLD,
            font=("Consolas", 9), anchor="w",
        ).pack(fill="x")

        # --- Session Log ---
        log_frame = tk.Frame(self.root, bg=BG_PANEL, padx=12, pady=8)
        log_frame.pack(fill="both", expand=True, padx=12, pady=(4, 12))
        tk.Label(
            log_frame, text="SESSION LOG", bg=BG_PANEL, fg=FG_MUTED,
            font=("Segoe UI", 8, "bold"), anchor="w",
        ).pack(fill="x", pady=(0, 4))
        self.log_text = tk.Text(
            log_frame, bg="#0E1117", fg="#D1D9E6", font=("Consolas", 9),
            relief="flat", state="disabled", wrap="word",
        )
        sb = ttk.Scrollbar(log_frame, orient="vertical", command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.log_text.pack(side="left", fill="both", expand=True)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _target_root(self) -> str:
        if self.exec_target_var.get() == "pc2":
            return resolve_pc2_remote_root(ROOT_DIR)
        return ROOT_DIR

    def _log(self, msg: str) -> None:
        ts = time.strftime("%H:%M:%S")
        self.log_text.configure(state="normal")
        self.log_text.insert("end", f"[{ts}] {msg}\n")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def _parse_int(self, var: tk.StringVar, lo: int, hi: int, label: str) -> Optional[int]:
        try:
            v = int(var.get().strip())
            if lo <= v <= hi:
                return v
        except Exception:
            pass
        messagebox.showerror("Invalid Parameter", f"{label} must be an integer between {lo} and {hi}.")
        return None

    def _set_controls_state(self, running: bool) -> None:
        self.is_running = running
        st = "disabled" if running else "normal"
        self.btn_start_p2.configure(state=st)
        self.btn_start_p3.configure(state=st)
        self.btn_start_mb10.configure(state=st)
        self.btn_stop.configure(state="normal" if running else "disabled")

    # ------------------------------------------------------------------
    # Checkpoint Status Banner & Live Polling
    # ------------------------------------------------------------------
    def _refresh_checkpoint_banner(self) -> None:
        root_dir = self._target_root()
        where = "PC #2" if self.exec_target_var.get() == "pc2" else "LOCAL"

        tstate = _read_json_safe(os.path.join(root_dir, "benchmarks", "master_fighter_v3", "trainer_state.json"))
        ladder_dir = os.path.join(root_dir, "benchmarks", "difficulty_ladder")
        ladder_cnt = 0
        if os.path.isdir(ladder_dir):
            ladder_cnt = sum(
                1 for fn in os.listdir(ladder_dir)
                if fn.startswith("tier") and fn.endswith(".pt")
            )

        if tstate:
            cyc = int(tstate.get("cycle", 0))
            prom = int(tstate.get("promotions", 0))
            rej = int(tstate.get("rejections", 0))
            tgames = int(tstate.get("total_games", 0))
            grad = bool(tstate.get("graduated", False))
            oneply = "--"
            heur = "--"
            rm = tstate.get("last_ruler_metrics") or {}
            if isinstance(rm, dict):
                r1 = rm.get("vs_oneply") or {}
                rh = rm.get("vs_heuristic") or {}
                if isinstance(r1, dict) and "wr_pct" in r1:
                    oneply = f"{float(r1.get('wr_pct', 0.0)):.1f}%"
                if isinstance(rh, dict) and "wr_pct" in rh:
                    heur = f"{float(rh.get('wr_pct', 0.0)):.1f}%"
            fn = tstate.get("funnel_summary") or {}
            s6_pct = f"{float(fn.get('stage6_pct', 0.0)):.1f}%" if isinstance(fn, dict) and "stage6_pct" in fn else "--"
            status_word = "GRADUATED (APEX READY)" if grad else "TRAINING"
            self.p2_banner_var.set(
                f"Master Fighter: Cycle {cyc} | Promo: {prom}/{prom + rej} | Games: {tgames:,} | "
                f"vs Heur: {heur} | vs 1-Ply: {oneply} | Stage6: {s6_pct} | Ladder: {ladder_cnt}/6 | {status_word}"
            )
        else:
            self.p2_banner_var.set(
                "Master Fighter: Not started yet (0 cycles) — click Button #1 to begin!"
            )

        bal = _read_json_safe(os.path.join(root_dir, "logs", "v3_deck_league", "balance_report_v3.json"))
        roster_v3 = _read_json_safe(os.path.join(root_dir, "logs_v3", "roster_stats.json"))
        v3_matches = sum(int(v.get("matches", 0)) for v in roster_v3.values() if isinstance(v, dict)) // 2
        if bal:
            gen = int(bal.get("generation", 0))
            settled = int(bal.get("settled_count", 0))
            total_m = int(bal.get("models_evaluated", len(ROSTER_40)))
            self.p3_banner_var.set(
                f"Core 30 League: Gen {gen} | Settled Decks: {settled}/{total_m} | Matches: {v3_matches:,}"
            )
        else:
            self.p3_banner_var.set(
                "Core 30 League: Not started yet — train Master Fighter first, then start any League!"
            )

    def _poll_live_status(self) -> None:
        try:
            self._refresh_checkpoint_banner()
        except Exception:
            pass
        self.root.after(3000, self._poll_live_status)

    def _poll_live_status_unused_remote(self) -> None:
        try:
            rem_logs = resolve_pc2_remote_logs_dir(ROOT_DIR)
            rem_root = os.path.dirname(os.path.abspath(rem_logs))
            is_remote_avail = rem_root.lower() != ROOT_DIR.lower() and os.path.isdir(rem_root)

            # 1. Check PC #2 Headless Worker heartbeat (`pc2_status.json`) + Live P2/P3 progress files
            st = _read_json_safe(os.path.join(rem_logs, "pc2_status.json")) if is_remote_avail else {}
            live_p2_p = os.path.join(rem_root, "logs", "v3_master", "live_progress.json")
            live_p3_p = os.path.join(rem_root, "logs", "v3_deck_league", "live_progress.json")
            p2_age = (time.time() - os.path.getmtime(live_p2_p)) if (is_remote_avail and os.path.isfile(live_p2_p)) else 999999.0
            p3_age = (time.time() - os.path.getmtime(live_p3_p)) if (is_remote_avail and os.path.isfile(live_p3_p)) else 999999.0
            live_is_p3 = (p3_age < p2_age) and (p3_age <= 300.0)
            live_v3 = _read_json_safe(live_p3_p if live_is_p3 else live_p2_p) if is_remote_avail else {}
            live_mtime = p3_age if live_is_p3 else p2_age

            worker_online = False
            worker_state = "offline"
            if st.get("hostname"):
                age = time.time() - float(st.get("epoch", 0.0))
                host = st.get("hostname", "PC2")
                ip_s = st.get("ip", "")
                worker_state = str(st.get("state", "idle"))
                if age <= 10.0:
                    worker_online = True
                    self.pc2_badge_var.set(f"PC #2 WORKER ONLINE ({host} {ip_s} — {worker_state.upper()})")
                    self.pc2_badge_lbl.configure(fg=ACCENT_GREEN if worker_state == "idle" else "#38BDF8")

                for line in st.get("recent_logs", []):
                    if line not in self._seen_remote_logs:
                        self._seen_remote_logs.append(line)
                        if len(self._seen_remote_logs) > 150:
                            self._seen_remote_logs = self._seen_remote_logs[-150:]
                        self.log_text.configure(state="normal")
                        self.log_text.insert("end", f"{line}\n")
                        self.log_text.see("end")
                        self.log_text.configure(state="disabled")

            # 2. Detect direct P2 or P3 run on PC #2 via `live_progress.json`!
            direct_v3_active = bool(live_v3) and live_mtime <= 300.0
            if not worker_online:
                if direct_v3_active and live_is_p3:
                    self.pc2_badge_var.set(
                        f"PC #2 LIVE P3 DECK LEAGUE (Gen {live_v3.get('generation', '?')} — {live_v3.get('pct', 0)}%)"
                    )
                    self.pc2_badge_lbl.configure(fg="#38BDF8")
                elif direct_v3_active:
                    self.pc2_badge_var.set(
                        f"PC #2 DIRECT V3 ACTIVE (Cycle {live_v3.get('cycle', '?')} — {live_v3.get('phase', 'Running')})"
                    )
                    self.pc2_badge_lbl.configure(fg="#38BDF8")
                elif is_remote_avail:
                    self.pc2_badge_var.set("PC #2 Share Online (Worker Idle/Off — run Start_PC2_Headless_Worker.bat)")
                    self.pc2_badge_lbl.configure(fg=ACCENT_GOLD)
                else:
                    self.pc2_badge_var.set("PC #2 Share Offline (Local Mode Available)")
                    self.pc2_badge_lbl.configure(fg=ACCENT_RED)

            # 3. Update Progress Bar from PC #2 Worker OR Direct V3 live_progress.json (when not running locally)
            if self.exec_target_var.get() == "pc2" and (not self.is_running or self._remote_monitoring):
                if worker_online and worker_state in ("running", "stopping"):
                    if not self.is_running:
                        self._remote_monitoring = True
                        self._set_controls_state(True)
                    p_tot = max(1, int(st.get("prog_total", 100)))
                    p_done = int(st.get("prog_done", 0))
                    self.prog_title_var.set(str(st.get("prog_title", "PC #2 Running V3...")))
                    self.progress["maximum"] = p_tot
                    self.progress["value"] = min(p_done, p_tot)
                    self.prog_pct_var.set(f"{100.0 * min(p_done, p_tot) / p_tot:.1f}%")
                    self.prog_stats_var.set(str(st.get("prog_stats", "")))
                elif direct_v3_active and live_is_p3:
                    p_tot = max(1, int(live_v3.get("total", 43)))
                    p_done = int(live_v3.get("done", 0))
                    g_now = int(live_v3.get("generation", 1))
                    g_tgt = max(g_now, int(live_v3.get("generations_target", 10)))
                    self.prog_title_var.set(f"[PC #2 LIVE P3] {live_v3.get('title', '42-Deck League Running...')}")
                    self.progress["maximum"] = p_tot
                    self.progress["value"] = min(p_done, p_tot)
                    self.prog_pct_var.set(f"{100.0 * min(p_done, p_tot) / p_tot:.1f}%")
                    self.overall_title_var.set(f"Overall PC #2 P3 League: Gen {g_now} / {g_tgt}")
                    self.overall_progress["maximum"] = max(1, g_tgt)
                    self.overall_progress["value"] = min(g_now, g_tgt)
                    self.overall_pct_var.set(f"{100.0 * min(g_now, g_tgt) / max(1, g_tgt):.1f}%")
                    self.prog_stats_var.set(str(live_v3.get("stats", "")))
                elif direct_v3_active:
                    p_tot = max(1, int(live_v3.get("total", 100)))
                    p_done = int(live_v3.get("done", 0))
                    c_now = int(live_v3.get("cycle", 0))
                    c_tgt = max(c_now, int(live_v3.get("cycles_target", 50)))
                    self.prog_title_var.set(f"[PC #2 LIVE] {live_v3.get('title', 'Master Fighter V3 Running...')}")
                    self.progress["maximum"] = p_tot
                    self.progress["value"] = min(p_done, p_tot)
                    self.prog_pct_var.set(f"{100.0 * min(p_done, p_tot) / p_tot:.1f}%")
                    self.overall_title_var.set(f"Overall PC #2 Run: Cycle {c_now} / {c_tgt}")
                    self.overall_progress["maximum"] = max(1, c_tgt)
                    self.overall_progress["value"] = min(c_now, c_tgt)
                    self.overall_pct_var.set(f"{100.0 * min(c_now, c_tgt) / max(1, c_tgt):.1f}%")
                    self.prog_stats_var.set(
                        f"{live_v3.get('stats', '')} | Promoted={live_v3.get('promotions', 0)} "
                        f"| Rejected={live_v3.get('rejections', 0)} | Total Games={int(live_v3.get('total_games', 0)):,}"
                    )
                elif self._remote_monitoring and worker_state == "idle":
                    cmd_now = _read_json_safe(os.path.join(rem_logs, "pc2_remote_cmd.json"))
                    if cmd_now.get("status") != "pending":
                        self._remote_monitoring = False
                        self._set_controls_state(False)
                        self.prog_title_var.set(str(st.get("prog_title", "PC #2 Idle.")))
                        self.prog_stats_var.set(str(st.get("prog_stats", "")))
                        self._refresh_checkpoint_banner()
                        play_training_complete_sound_10s()

            self._refresh_checkpoint_banner()
        except Exception:
            pass
        self.root.after(2000, self._poll_live_status)

    # ------------------------------------------------------------------
    # Remote Dispatch
    # ------------------------------------------------------------------
    def _send_remote_command(self, payload: Dict[str, Any], log_msg: str) -> None:
        rem_logs = resolve_pc2_remote_logs_dir(ROOT_DIR)
        if os.path.abspath(rem_logs).lower() == os.path.abspath(os.path.join(ROOT_DIR, "logs")).lower():
            messagebox.showwarning(
                "PC #2 Unreachable",
                "PC #2 LAN share (Y:\\) is not connected. Switch to 'THIS PC (Local CPU)' or reconnect Y:\\.",
            )
            return
        if payload.get("action") in ("start_v3_master", "start_v3_deck_league"):
            st = _read_json_safe(os.path.join(rem_logs, "pc2_status.json"))
            age = time.time() - float(st.get("epoch", 0.0)) if st else 9999.0
            if age > 15.0:
                messagebox.showwarning(
                    "PC #2 Headless Worker Not Running",
                    "PC #2's background worker is currently OFFLINE.\n\n"
                    "To train on PC #2, choose ONE of these:\n"
                    "  1) Double-click 'Start_Trainer.bat' directly on PC #2 (GUI with live progress bar!), OR\n"
                    "  2) Double-click 'Start_PC2_Headless_Worker.bat' on PC #2, then click Start here.",
                )
                return
        cmd_file = os.path.join(rem_logs, "pc2_remote_cmd.json")
        cmd = dict(payload)
        cmd["cmd_id"] = f"cmd_{int(time.time() * 1000)}"
        cmd["status"] = "pending"
        cmd["sent_ts"] = time.strftime("%Y-%m-%d %H:%M:%S")
        _atomic_write_json(cmd_file, cmd)
        self._log(log_msg)
        if payload.get("action") in ("start_v3_master", "start_v3_deck_league"):
            self._remote_monitoring = True
            self._set_controls_state(True)
            self.prog_title_var.set("Command dispatched to PC #2 — waiting for PC #2 worker pickup...")

    # ------------------------------------------------------------------
    # Button #1: Phase 2 — Universal Master Fighter V3
    # ------------------------------------------------------------------
    def _start_v3_master(self) -> None:
        if self.is_running:
            return
        cycles = self._parse_int(self.cycles_var, 0, 999999, "Cycles")
        if cycles == 0:
            cycles = 999999
        gpc = self._parse_int(self.games_per_cycle_var, 8, 512, "Games/Cycle")
        pp = self._parse_int(self.promo_pairs_var, 20, 2000, "Promo Pairs")
        camp_max = self._parse_int(self.camp_var, 1, 60, "Camp")
        if cycles is None or gpc is None or pp is None or camp_max is None:
            return

        cont_grad = bool(self.continue_grad_var.get())
        if self.exec_target_var.get() == "pc2":
            self._send_remote_command(
                {
                    "action": "start_v3_master",
                    "cycles": cycles,
                    "games_per_cycle": gpc,
                    "promo_pairs": pp,
                    "continue_after_graduation": cont_grad,
                },
                f"Dispatched Phase 2 V3 Master Fighter to PC #2 (cycles={cycles}, games/cycle={gpc}, promo={pp}p, apex={cont_grad})...",
            )
            return

        self.stop_event.clear()
        self._set_controls_state(True)
        self._log(f"Started Phase 2 V3 Master Fighter locally (cycles={cycles}, games/cycle={gpc}, promo={pp}p, apex={cont_grad}).")

        def _worker() -> None:
            err_obj: Optional[Exception] = None
            final_cycle = 0
            graduated = False
            trainer = None
            try:
                from trainer.master_trainer_v3 import MasterFighterTrainerV3, TrainerConfigV3

                cfg = TrainerConfigV3(
                    cycles=cycles,
                    games_per_cycle=gpc,
                    promo_pairs=pp,
                    challenger_patience_cycles=camp_max,
                    continue_after_graduation=cont_grad,
                    resume=True,
                )
                trainer = MasterFighterTrainerV3(cfg, db=self.db)

                start_c = trainer.cycle
                target_c = start_c + cycles

                def _on_prog(snap: Dict[str, Any]) -> None:
                    done_c = max(0, int(snap["cycle"]) - start_c - 1)
                    self.root.after(
                        0,
                        lambda s=snap, dc=done_c: self._apply_local_progress(
                            s["title"],
                            int(s["done"]),
                            max(1, int(s["total"])),
                            f"{s['stats']} | Promoted={s['promotions']} | Rejected={s['rejections']} | Games={s['total_games']:,}",
                            overall_title=f"Overall Session: Cycle {s['cycle']} / {target_c} ({dc}/{cycles} cycles completed)",
                            overall_done=dc,
                            overall_tot=cycles,
                        ),
                    )

                for ci in range(cycles):
                    if self.stop_event.is_set():
                        break
                    res = trainer.run_single_cycle(
                        log_fn=lambda m: self.root.after(0, lambda msg=m: self._log(msg)),
                        progress_cb=_on_prog,
                        console_progress=False,
                    )
                    final_cycle = int(res["cycle"])
                    graduated = bool(res["graduated"])
                    self.root.after(
                        0,
                        lambda c_now=final_cycle, done_k=ci + 1: (
                            self._apply_local_progress(
                                self.prog_title_var.get(),
                                100,
                                100,
                                self.prog_stats_var.get(),
                                overall_title=f"Overall Session: Cycle {c_now} / {target_c} ({done_k}/{cycles} cycles completed)",
                                overall_done=done_k,
                                overall_tot=cycles,
                            ),
                            self._refresh_checkpoint_banner(),
                        ),
                    )
                    gc.collect()
                    if graduated and not cont_grad:
                        break
                    # When Continue-After-Graduation is checked, keep training through all requested cycles!
            except Exception as exc:
                err_obj = exc
                try:
                    import traceback as _tb
                    _crash_dir = os.path.join(ROOT_DIR, "logs", "v3_master")
                    os.makedirs(_crash_dir, exist_ok=True)
                    with open(os.path.join(_crash_dir, "trainer_crash.log"), "a", encoding="utf-8") as _cf:
                        _cf.write(f"\n=== CRASH {time.strftime('%Y-%m-%d %H:%M:%S')} ===\n")
                        _cf.write(_tb.format_exc())
                except Exception:
                    pass
            finally:
                if trainer is not None:
                    try:
                        trainer.close()
                    except Exception:
                        pass
            self.root.after(0, lambda: self._on_local_done("Phase 2 Master Fighter", final_cycle, graduated, err_obj))

        self.worker_thread = threading.Thread(target=_worker, daemon=True)
        self.worker_thread.start()

    # ------------------------------------------------------------------
    # Button #2: Phase 3 — 42-Model Deck League (Frozen Master)
    # ------------------------------------------------------------------
    def _start_v3_deck_league(self) -> None:
        if self.is_running:
            return
        gens = self._parse_int(self.generations_var, 1, 200, "Generations")
        rounds = self._parse_int(self.rounds_var, 1, 20, "Rounds/Model")
        if gens is None or rounds is None:
            return
        allow_fb = bool(self.allow_fallback_var.get())

        if self.exec_target_var.get() == "pc2":
            self._send_remote_command(
                {
                    "action": "start_v3_deck_league",
                    "generations": gens,
                    "rounds": rounds,
                    "allow_champion_fallback": allow_fb,
                },
                f"Dispatched Phase 3 V3 42-Deck League to PC #2 (gens={gens}, rounds={rounds}, fallback={allow_fb})...",
            )
            return

        self.stop_event.clear()
        self._set_controls_state(True)
        self._log(f"Started Core 30 League locally (gens={gens}, rounds={rounds}, Frozen Master SHA Guard ON).")

        def _worker() -> None:
            err_obj: Optional[Exception] = None
            done_g = 0
            try:
                from trainer.deck_league_v3 import (
                    DeckLeagueConfigV3,
                    GenerationalDeckLeagueV3,
                    load_frozen_master_v3,
                )

                pilot, pinfo = load_frozen_master_v3(self.db, allow_champion_fallback=allow_fb)
                cfg = DeckLeagueConfigV3(generations=gens, rounds_per_model_per_gen=rounds)
                league = GenerationalDeckLeagueV3(pilot, pinfo, cfg=cfg, db=self.db)
                start_g = league.generation
                target_g = start_g + gens

                def _on_p3_prog(snap: Dict[str, Any]) -> None:
                    done_gens = max(0, int(snap["generation"]) - start_g - 1)
                    self.root.after(
                        0,
                        lambda s=snap, dg=done_gens: self._apply_local_progress(
                            s["title"],
                            int(s["done"]),
                            max(1, int(s["total"])),
                            s["stats"],
                            overall_title=f"Overall P3 League: Gen {s['generation']} / {target_g} ({dg}/{gens} generations completed)",
                            overall_done=dg,
                            overall_tot=gens,
                        ),
                    )

                for g in range(gens):
                    if self.stop_event.is_set():
                        break
                    rep = league.run_generation(
                        log_fn=lambda m: self.root.after(0, lambda msg=m: self._log(msg)),
                        progress_cb=_on_p3_prog,
                        stop_event=self.stop_event,
                        gen_target=target_g,
                    )
                    done_g = g + 1
                    self.root.after(
                        0,
                        lambda r=rep, dg=done_g: (
                            self._apply_local_progress(
                                f"[V3 42-Deck League (P3)] Completed Gen {r['generation']}/{target_g}",
                                100,
                                100,
                                f"Swaps={r['accepted_swaps']} | Settled={r['settled_count']}/{r['models_evaluated']} | "
                                f"Analytics Matches={r.get('analytics_matches_recorded', 0)} | FreezeSHA=OK",
                                overall_title=f"Overall P3 League: Gen {r['generation']} / {target_g} ({dg}/{gens} generations completed)",
                                overall_done=dg,
                                overall_tot=gens,
                            ),
                            self._refresh_checkpoint_banner(),
                        ),
                    )
                    gc.collect()
            except Exception as exc:
                err_obj = exc
                try:
                    import traceback as _tb
                    _crash_dir = os.path.join(ROOT_DIR, "logs", "v3_master")
                    os.makedirs(_crash_dir, exist_ok=True)
                    with open(os.path.join(_crash_dir, "trainer_crash.log"), "a", encoding="utf-8") as _cf:
                        _cf.write(f"\n=== CRASH {time.strftime('%Y-%m-%d %H:%M:%S')} ===\n")
                        _cf.write(_tb.format_exc())
                except Exception:
                    pass
            self.root.after(0, lambda: self._on_local_done("Core 30 League", done_g, False, err_obj))

        self.worker_thread = threading.Thread(target=_worker, daemon=True)
        self.worker_thread.start()

    # ------------------------------------------------------------------
    # Button #3: Open Meta 20 League (Free Meta Control Window)
    # ------------------------------------------------------------------
    def _start_open_meta_20(self) -> None:
        script = os.path.join(ROOT_DIR, "app", "Open_Meta_20_Trainer.py")
        if not os.path.isfile(script):
            messagebox.showerror("Missing App", f"Not found: {script}")
            return
        subprocess.Popen([sys.executable, script], cwd=ROOT_DIR)
        self._log("Opened Open Meta 20 League Trainer window.")

    # ------------------------------------------------------------------
    # Button #4: Meta-Breaker 10 League (Red-Team / Exploit Hunters)
    # ------------------------------------------------------------------
    def _start_meta_breaker_10(self) -> None:
        if self.is_running:
            return
        gens = self._parse_int(self.generations_var, 1, 200, "Generations")
        if gens is None:
            return
        self.stop_event.clear()
        self._set_controls_state(True)
        self._log(f"Started Meta-Breaker 10 Red-Team League locally (gens={gens}, isolated logs_meta_breaker_10).")

        def _worker() -> None:
            err_obj: Optional[Exception] = None
            done_g = 0
            try:
                script = os.path.join(ROOT_DIR, "trainer", "meta_breaker_league.py")
                py_exe = sys.executable
                if py_exe.lower().endswith("pythonw.exe"):
                    cand = py_exe[:-len("pythonw.exe")] + "python.exe"
                    if os.path.isfile(cand):
                        py_exe = cand
                proc = subprocess.Popen(
                    [py_exe, "-u", script, "--generations", str(gens)],
                    cwd=ROOT_DIR,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                assert proc.stdout is not None
                for raw_line in proc.stdout:
                    if self.stop_event.is_set():
                        proc.terminate()
                        break
                    line = raw_line.strip()
                    if not line:
                        continue
                    self.root.after(0, lambda m=line: self._log(m))
                    if "[META-BREAKER-10] Gen " in line:
                        try:
                            part = line.split("[META-BREAKER-10] Gen ", 1)[1].split("|")[0].strip()
                            g_cur, g_tot = [int(x.strip()) for x in part.split("/")]
                            done_g = g_cur
                            self.root.after(
                                0,
                                lambda gc=g_cur, gt=g_tot, st=line: self._apply_local_progress(
                                    f"[Meta-Breaker 10 Red-Team] Gen {gc}/{gt}",
                                    gc, max(1, gt), st,
                                    overall_title=f"Meta-Breaker 10 League: Gen {gc} / {gt}",
                                    overall_done=gc, overall_tot=max(1, gt),
                                ),
                            )
                        except Exception:
                            pass
                rc = proc.wait()
                if rc != 0 and not self.stop_event.is_set():
                    raise RuntimeError(f"Meta-Breaker 10 exited with code {rc}")
            except Exception as exc:
                err_obj = exc
                try:
                    import traceback as _tb
                    _crash_dir = os.path.join(ROOT_DIR, "logs", "v3_master")
                    os.makedirs(_crash_dir, exist_ok=True)
                    with open(os.path.join(_crash_dir, "trainer_crash.log"), "a", encoding="utf-8") as _cf:
                        _cf.write(f"\n=== CRASH {time.strftime('%Y-%m-%d %H:%M:%S')} ===\n")
                        _cf.write(_tb.format_exc())
                except Exception:
                    pass
            self.root.after(0, lambda: self._on_local_done("Meta-Breaker 10 Red-Team League", done_g, False, err_obj))

        self.worker_thread = threading.Thread(target=_worker, daemon=True)
        self.worker_thread.start()

    # ------------------------------------------------------------------
    # Button #3: Phase 4 — Export V3 Master & Decks to Unity
    # ------------------------------------------------------------------
    def _export_v3_to_unity(self) -> None:
        if self.is_running:
            return
        self._set_controls_state(True)
        self._log("Exporting V3 Master Fighter (FP32 + Android FP16), 5-Tier Ladder, and 42 V3 Decks to Unity...")

        def _worker() -> None:
            err_obj: Optional[Exception] = None
            out_msg = ""
            try:
                script = os.path.join(ROOT_DIR, "export_master_v3_to_unity.py")
                proc = subprocess.run(
                    [sys.executable, script],
                    cwd=ROOT_DIR,
                    capture_output=True,
                    text=True,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                if proc.returncode != 0:
                    raise RuntimeError(proc.stderr or proc.stdout or f"Exit code {proc.returncode}")
                out_msg = proc.stdout.strip()
            except Exception as exc:
                err_obj = exc
                try:
                    import traceback as _tb
                    _crash_dir = os.path.join(ROOT_DIR, "logs", "v3_master")
                    os.makedirs(_crash_dir, exist_ok=True)
                    with open(os.path.join(_crash_dir, "trainer_crash.log"), "a", encoding="utf-8") as _cf:
                        _cf.write(f"\n=== CRASH {time.strftime('%Y-%m-%d %H:%M:%S')} ===\n")
                        _cf.write(_tb.format_exc())
                except Exception:
                    pass

            def _done() -> None:
                self._set_controls_state(False)
                if err_obj is not None:
                    self._log(f"ERROR exporting V3 to Unity: {err_obj}")
                    messagebox.showerror("Unity V3 Export Error", str(err_obj))
                else:
                    for line in out_msg.splitlines()[-10:]:
                        self._log(f"[Export P4] {line}")
                    self.prog_title_var.set("Phase 4 Complete — Exported V3 Brains (FP32 + FP16), Ladder & Decks to Unity!")
                    messagebox.showinfo("Unity V3 Export Complete", "Successfully exported V3 Master Fighter, Difficulty Ladder, and V3 Decks to UnityGame/Assets/Resources/V3Brains/!")

            self.root.after(0, _done)

        threading.Thread(target=_worker, daemon=True).start()

    # ------------------------------------------------------------------
    # Stop, Sync, Pull, Reset, Analytics
    # ------------------------------------------------------------------
    def _apply_local_progress(
        self,
        title_s: str,
        done_n: int,
        tot_n: int,
        stat_s: str,
        overall_title: Optional[str] = None,
        overall_done: Optional[int] = None,
        overall_tot: Optional[int] = None,
    ) -> None:
        tot_safe = max(1, tot_n)
        done_safe = min(done_n, tot_safe)
        self.prog_title_var.set(title_s)
        self.progress["maximum"] = tot_safe
        self.progress["value"] = done_safe
        self.prog_pct_var.set(f"{100.0 * done_safe / tot_safe:.1f}%")
        self.prog_stats_var.set(stat_s)
        if overall_title is not None and overall_done is not None and overall_tot is not None:
            ot = max(1, overall_tot)
            od = min(overall_done, ot)
            self.overall_title_var.set(overall_title)
            self.overall_progress["maximum"] = ot
            self.overall_progress["value"] = od
            self.overall_pct_var.set(f"{100.0 * od / ot:.1f}%")

    def _on_local_done(self, label: str, count: int, graduated: bool, err: Optional[Exception]) -> None:
        self._set_controls_state(False)
        self._refresh_checkpoint_banner()
        if err is not None:
            self.prog_title_var.set(f"{label} Error — See Session Log.")
            self._log(f"ERROR ({label}): {err}")
            messagebox.showerror(f"{label} Error", str(err))
            return
        if self.stop_event.is_set():
            self.prog_title_var.set(f"{label} Paused & Checkpoint Saved cleanly.")
            self._log(f"{label} paused cleanly.")
        else:
            extra = " — MASTER FIGHTER GRADUATED & FROZEN!" if graduated else ""
            self.prog_title_var.set(f"{label} Complete ({count}){extra}")
            self._log(f"{label} finished cleanly ({count}){extra}")
            play_training_complete_sound_10s()

    def _stop_training(self) -> None:
        if self._remote_monitoring:
            self._send_remote_command({"action": "stop"}, "Sent remote STOP & SAVE signal to PC #2...")
            self.prog_title_var.set("Sent STOP & SAVE to PC #2 — waiting for cycle checkpoint flush...")
            return
        if self.is_running:
            self.stop_event.set()
            self.prog_title_var.set("Stopping cleanly after current step & flushing checkpoint...")
            self._log("Stop requested — finishing current step cleanly...")

    def _open_analytics(self) -> None:
        script = os.path.join(ROOT_DIR, "app", "Arena_Analytics.py")
        subprocess.Popen([sys.executable, script, "--local"], cwd=ROOT_DIR)

    def _on_sync_code_to_pc2(self) -> None:
        if self.is_running:
            messagebox.showwarning("Training Active", "Stop active training before syncing code to PC #2.")
            return
        sync_bat = os.path.join(ROOT_DIR, "LAN_Setup", "4_Sync_Code_To_PC2.bat")
        if not os.path.isfile(sync_bat):
            messagebox.showerror("Missing Script", f"Missing sync helper:\n{sync_bat}")
            return
        self.btn_sync_pc2.configure(state="disabled")
        self._log("Syncing latest V3 code, rules & cards to PC #2 (trained checkpoints are protected)...")

        def _worker() -> None:
            try:
                proc = subprocess.run(
                    ["cmd", "/c", sync_bat],
                    cwd=ROOT_DIR,
                    capture_output=True,
                    text=True,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                ok = proc.returncode == 0
                msg = proc.stdout.strip() or proc.stderr.strip()
            except Exception as exc:
                ok = False
                msg = str(exc)

            def _done() -> None:
                self.btn_sync_pc2.configure(state="normal")
                if ok:
                    self._log("[OK] Code synced safely to PC #2 (Y:\\).")
                    messagebox.showinfo("Sync Complete", "Latest Arena Lab V3 code synced to PC #2 (checkpoints preserved)!")
                else:
                    self._log(f"[ERROR] Sync failed: {msg}")
                    messagebox.showerror("Sync Failed", msg)

            self.root.after(0, _done)

        threading.Thread(target=_worker, daemon=True).start()

    def _on_pull_from_pc2(self) -> None:
        rem_root = resolve_pc2_remote_root(ROOT_DIR)
        if os.path.abspath(rem_root).lower() == ROOT_DIR.lower():
            messagebox.showwarning("PC #2 Unreachable", "Cannot reach PC #2 LAN share (Y:\\).")
            return
        self.btn_pull_pc2.configure(state="disabled")
        self._log(f"Pulling all V3 checkpoints, 5-Tier Ladder, logs_v3 & 42 Decks from {rem_root}...")

        def _worker() -> None:
            try:
                from Arena_Analytics import pull_training_results_from_remote

                res = pull_training_results_from_remote(
                    rem_root,
                    local_root=ROOT_DIR,
                    progress_cb=lambda m: self.root.after(0, lambda msg=m: self.prog_title_var.set(msg)),
                )
                ok = True
                summary = (
                    f"Pulled {res['logs_copied']} log files & {res['models_copied']} V3 model/ladder/deck files "
                    f"({res['model_dirs']} V3 deck folders) from PC #2!"
                )
            except Exception as exc:
                ok = False
                summary = str(exc)

            def _done() -> None:
                self.btn_pull_pc2.configure(state="normal")
                self._refresh_checkpoint_banner()
                if ok:
                    self._log(f"[OK] {summary}")
                    self.prog_title_var.set(summary)
                    messagebox.showinfo("V3 Pull Complete", summary)
                else:
                    self._log(f"[ERROR] Pull failed: {summary}")
                    messagebox.showerror("V3 Pull Error", summary)

            self.root.after(0, _done)

        threading.Thread(target=_worker, daemon=True).start()

    def _on_reset_v3(self) -> None:
        if self.is_running:
            messagebox.showwarning("Training Active", "Stop active training before archiving/resetting V3.")
            return
        where = "PC #2" if self.exec_target_var.get() == "pc2" else "THIS PC (Local)"
        if not messagebox.askyesno(
            "Archive & Reset Arena Lab V3?",
            f"This will archive ALL V3 Master Fighter checkpoints, 5-Tier Ladder, logs_v3, and 42 V3 Decks on {where} "
            f"into a timestamped Archive_V3_... folder and start fresh from Cycle 0.\n\nAre you sure?",
        ):
            return
        if self.exec_target_var.get() == "pc2":
            self._send_remote_command({"action": "reset_v3_all"}, "Dispatched Archive & Reset V3 to PC #2...")
            return
        res = perform_v3_clean_reset(ROOT_DIR)
        self._refresh_checkpoint_banner()
        self._log(f"Archived {res['archived_folders']} V3 folder(s) into {res['archive_dir'] or '(none)'}.")
        messagebox.showinfo("V3 Reset Complete", f"Archived {res['archived_folders']} V3 folder(s) safely.")


def main() -> None:
    root = tk.Tk()
    ArenaTrainerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
