# -*- coding: utf-8 -*-
"""
Arena_Lab_V2 — Mandatory 42-Model Fair Round-Robin League Launcher (Tkinter Desktop App).
Zero live charts during training for maximum speed & CPU longevity.
All UI text is strictly English.
"""

from __future__ import annotations

import gc
import os
import subprocess
import sys
import threading
import time
import tkinter as tk
from tkinter import messagebox, ttk
from typing import Any, Dict, Optional

# Ensure Arena_Lab_V2 root is on sys.path and auto-relaunch inside local venv if double-clicked directly
ROOT_DIR = os.path.abspath(os.path.dirname(__file__))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from engine.venv_bootstrap import ensure_venv

ensure_venv(__file__, require_torch=True)

from engine.card_model import get_card_db
from engine.roster_40 import ROSTER_40, get_model_spec
from pc2_headless_worker import (
    perform_logs_only_reset_keep_brains,
    perform_smart_v22_reset,
    play_training_complete_sound_10s,
    resolve_pc2_remote_logs_dir,
)
from trainer.session_runner import (
    CPU_PRESETS,
    load_iq_league_state,
    load_league_state,
    run_iq_improvement_league,
    run_mandatory_fair_league,
)
from trainer.stats_store import StatsStore, _atomic_write_json, _read_json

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

PAIRS_PER_SEASON = (len(ROSTER_40) * (len(ROSTER_40) - 1)) // 2  # 861 for 42 models
ROUNDS_PER_SEASON = len(ROSTER_40) - 1 if len(ROSTER_40) % 2 == 0 else len(ROSTER_40)  # 41


class ArenaTrainerApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Arena Lab V2 — Mandatory 42-Model Fair League Launcher")
        self.root.geometry("1040x820")
        self.root.minsize(940, 720)
        self.root.configure(bg=BG_DARK)

        self.db = get_card_db()
        self.store = StatsStore()
        self.stop_event = threading.Event()
        self.worker_thread: Optional[threading.Thread] = None
        self.is_running = False

        # League configuration & target state
        self.league_block_var = tk.StringVar(value="32")
        self.league_target_var = tk.StringVar(value="500000")
        self.iq_target_var = tk.StringVar(value="Auto (Smart Top-25%)")
        self.cpu_var = tk.StringVar(value="Balanced (55% CPU)")
        rem_logs = os.path.abspath(resolve_pc2_remote_logs_dir(ROOT_DIR))
        loc_logs = os.path.abspath(self.store.logs_dir)
        default_exec = "pc2" if rem_logs.lower() != loc_logs.lower() else "local"
        self.exec_target_var = tk.StringVar(value=default_exec)

        self.pc2_badge_var = tk.StringVar(value="PC #2 Status: Checking...")
        self.season_hint_var = tk.StringVar(value="")
        self.checkpoint_var = tk.StringVar(value="Checking checkpoint...")
        self.parity_var = tk.StringVar(value="42 Models Parity: --")
        self.prog_title_var = tk.StringVar(value="Idle — Ready to start or resume the 42-Model Fair League.")
        self.prog_stats_var = tk.StringVar(value="Season --  |  Round --  |  Pair --  |  League 0 / 0  |  Speed: --")

        self._remote_monitoring = False
        self._seen_remote_logs: list[str] = []

        self.league_block_var.trace_add("write", lambda *_: self._update_season_hint())
        self.league_target_var.trace_add("write", lambda *_: self._update_season_hint())
        self.exec_target_var.trace_add("write", lambda *_: self._refresh_checkpoint_banner())

        self._setup_styles()
        self._build_ui()
        self._update_season_hint()
        self._refresh_checkpoint_banner()
        self._poll_pc2_heartbeat()
        self._log(
            f"Arena Lab V2 ready. Loaded {self.db.num_cards:,} cards and {len(ROSTER_40)} models (with Blitz #42)."
        )
        self._log(
            "Mandatory Fair League Active: Warm-Start=OFF, Single-Pair=OFF. "
            f"Berger Schedule = {ROUNDS_PER_SEASON} rounds x {len(ROSTER_40)//2} pairs = {PAIRS_PER_SEASON} equal pairs/season."
        )

    def _setup_styles(self) -> None:
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure(
            "TCombobox",
            fieldbackground=BG_INPUT,
            background=BG_INPUT,
            foreground=FG_TEXT,
            arrowcolor=FG_TEXT,
            borderwidth=0,
            padding=5,
        )
        style.map(
            "TCombobox",
            fieldbackground=[("readonly", BG_INPUT)],
            selectbackground=[("readonly", ACCENT_BLUE)],
            selectforeground=[("readonly", "#FFFFFF")],
        )
        style.configure(
            "Green.Horizontal.TProgressbar",
            troughcolor=BG_INPUT,
            background=ACCENT_GREEN,
            borderwidth=0,
            thickness=18,
        )

    def _build_ui(self) -> None:
        # --- Header ---
        hdr = tk.Frame(self.root, bg=BG_PANEL, padx=16, pady=12)
        hdr.pack(fill="x", padx=12, pady=(12, 6))

        left_h = tk.Frame(hdr, bg=BG_PANEL)
        left_h.pack(side="left", fill="x", expand=True)
        tk.Label(
            left_h,
            text="ARENA LAB V2 — MANDATORY 42-MODEL FAIR ROUND-ROBIN LEAGUE",
            bg=BG_PANEL, fg=FG_TEXT, font=("Segoe UI", 13, "bold"),
        ).pack(anchor="w")
        tk.Label(
            left_h,
            text=(
                f"Pure-Python CPU RL | {self.db.num_cards:,} Cards | {len(ROSTER_40)} Models (incl. Blitz_42) | "
                f"{PAIRS_PER_SEASON} Unique Pairs/Season | Crash-Proof Resume"
            ),
            bg=BG_PANEL, fg=FG_MUTED, font=("Segoe UI", 9),
        ).pack(anchor="w")

        right_h = tk.Frame(hdr, bg=BG_PANEL)
        right_h.pack(side="right")

        tk.Button(
            right_h, text="Open Analytics", command=self._open_analytics,
            bg=ACCENT_BLUE, fg="#FFFFFF", activebackground="#2563EB",
            font=("Segoe UI", 9, "bold"), relief="flat", padx=10, pady=6, cursor="hand2",
        ).pack(side="right", padx=(8, 0))

        tk.Label(
            right_h, text="Warm-Start: DISABLED (Equal Fresh Start)",
            bg=BG_INPUT, fg=ACCENT_GREEN, font=("Segoe UI", 9, "bold"), padx=10, pady=6,
        ).pack(side="right")

        # --- Remote PC #2 Headless Control & Clean Full Reset Bar ---
        rem_bar = tk.Frame(
            self.root, bg="#161D2B", highlightbackground="#2E3B52", highlightthickness=1, padx=14, pady=8
        )
        rem_bar.pack(fill="x", padx=12, pady=(0, 6))

        tk.Label(
            rem_bar, text="EXECUTION TARGET:", bg="#161D2B", fg=ACCENT_GOLD, font=("Segoe UI", 9, "bold"),
        ).pack(side="left", padx=(0, 8))

        tk.Radiobutton(
            rem_bar, text="Run on PC #2 (Headless Remote over Y:\\ — Screen OFF)",
            variable=self.exec_target_var, value="pc2",
            bg="#161D2B", fg="#38BDF8", selectcolor=BG_INPUT,
            activebackground="#161D2B", activeforeground="#38BDF8",
            font=("Segoe UI", 9, "bold"), cursor="hand2",
        ).pack(side="left", padx=(0, 12))

        tk.Radiobutton(
            rem_bar, text="Run on THIS PC (Local CPU)",
            variable=self.exec_target_var, value="local",
            bg="#161D2B", fg=FG_TEXT, selectcolor=BG_INPUT,
            activebackground="#161D2B", activeforeground=FG_TEXT,
            font=("Segoe UI", 9, "bold"), cursor="hand2",
        ).pack(side="left", padx=(0, 10))

        self.pc2_badge_lbl = tk.Label(
            rem_bar, textvariable=self.pc2_badge_var, bg=BG_INPUT, fg=ACCENT_GOLD,
            font=("Segoe UI", 8, "bold"), padx=10, pady=4,
        )
        self.pc2_badge_lbl.pack(side="left")

        self.btn_sync_pc2 = tk.Button(
            rem_bar, text="Sync Code -> PC #2",
            command=self._on_sync_code_to_pc2,
            bg="#065F46", fg="#A7F3D0", activebackground=ACCENT_GREEN, activeforeground="#FFFFFF",
            font=("Segoe UI", 8, "bold"), relief="flat", padx=9, pady=4, cursor="hand2",
        )
        self.btn_sync_pc2.pack(side="right", padx=(6, 0))

        self.btn_clean_reset = tk.Button(
            rem_bar, text="Clean Full Reset (42=0m)",
            command=self._on_clean_league_reset,
            bg="#7F1D1D", fg="#FCA5A5", activebackground=ACCENT_RED, activeforeground="#FFFFFF",
            font=("Segoe UI", 8, "bold"), relief="flat", padx=9, pady=4, cursor="hand2",
        )
        self.btn_clean_reset.pack(side="right")

        self.btn_logs_reset = tk.Button(
            rem_bar, text="Reset Logs Only (Keep Smart Brains)",
            command=self._on_reset_logs_keep_brains,
            bg="#1E3A5F", fg="#BAE6FD", activebackground=ACCENT_BLUE, activeforeground="#FFFFFF",
            font=("Segoe UI", 8, "bold"), relief="flat", padx=9, pady=4, cursor="hand2",
        )
        self.btn_logs_reset.pack(side="right", padx=(0, 6))

        # --- League Configuration Card ---
        cfg = tk.Frame(self.root, bg=BG_PANEL, padx=16, pady=12)
        cfg.pack(fill="x", padx=12, pady=4)

        r1 = tk.Frame(cfg, bg=BG_PANEL)
        r1.pack(fill="x", pady=(0, 8))

        tk.Label(
            r1, text="Target League Matches:", bg=BG_PANEL, fg=FG_TEXT, font=("Segoe UI", 10, "bold")
        ).pack(side="left")
        tk.Entry(
            r1, textvariable=self.league_target_var, width=10, bg=BG_INPUT, fg=FG_TEXT,
            insertbackground=FG_TEXT, font=("Segoe UI", 11, "bold"), relief="flat", justify="center",
        ).pack(side="left", padx=(8, 8))

        tk.Button(
            r1, text="1 Season", command=self._set_one_season_target,
            bg=ACCENT_CYAN, fg="#082F49", activebackground="#0891B2", relief="flat",
            font=("Segoe UI", 8, "bold"), padx=8, pady=3, cursor="hand2",
        ).pack(side="left", padx=2)

        for preset_n in (50000, 100000, 500000, 1000000, 2000000):
            lbl = f"{preset_n // 1000}K" if preset_n < 1000000 else f"{preset_n // 1000000}M"
            tk.Button(
                r1, text=lbl, command=lambda n=preset_n: self.league_target_var.set(str(n)),
                bg=BG_INPUT, fg=FG_TEXT, activebackground=ACCENT_BLUE, relief="flat",
                font=("Segoe UI", 8, "bold"), padx=8, pady=3, cursor="hand2",
            ).pack(side="left", padx=2)

        tk.Label(
            r1, text="CPU Safety Mode:", bg=BG_PANEL, fg=FG_TEXT, font=("Segoe UI", 10, "bold")
        ).pack(side="left", padx=(18, 8))
        ttk.Combobox(
            r1, textvariable=self.cpu_var, values=list(CPU_PRESETS.keys()),
            state="readonly", width=20, font=("Segoe UI", 9),
        ).pack(side="left")

        r2 = tk.Frame(cfg, bg=BG_PANEL)
        r2.pack(fill="x", pady=(0, 6))

        tk.Label(
            r2, text="Matches / Pair (block_n):", bg=BG_PANEL, fg=FG_TEXT, font=("Segoe UI", 10, "bold")
        ).pack(side="left")
        tk.Entry(
            r2, textvariable=self.league_block_var, width=7, bg=BG_INPUT, fg=FG_TEXT,
            insertbackground=FG_TEXT, font=("Segoe UI", 10, "bold"), relief="flat", justify="center",
        ).pack(side="left", padx=(8, 8))

        for b_n in (16, 32, 64, 128, 256):
            tk.Button(
                r2, text=str(b_n), command=lambda n=b_n: self.league_block_var.set(str(n)),
                bg=BG_INPUT, fg=FG_TEXT, activebackground=ACCENT_BLUE, relief="flat",
                font=("Segoe UI", 8), padx=7, pady=2, cursor="hand2",
            ).pack(side="left", padx=2)

        tk.Label(
            r2, textvariable=self.season_hint_var, bg=BG_PANEL, fg=ACCENT_GOLD,
            font=("Segoe UI", 9, "bold"),
        ).pack(side="left", padx=(14, 0))

        r3 = tk.Frame(cfg, bg="#172336", highlightbackground="#2A3E5C", highlightthickness=1, padx=10, pady=6)
        r3.pack(fill="x", pady=(4, 0))
        tk.Label(
            r3, text="IQ Improvement League Target:", bg="#172336", fg=ACCENT_GOLD, font=("Segoe UI", 9, "bold")
        ).pack(side="left")
        self.iq_target_combo = ttk.Combobox(
            r3, textvariable=self.iq_target_var,
            values=["Auto (Smart Top-25%)"] + [f"{pct}%" for pct in range(10, 101, 10)],
            state="readonly", width=22, font=("Segoe UI", 9),
        )
        self.iq_target_combo.pack(side="left", padx=(8, 12))
        tk.Label(
            r3,
            text="Reliable 60-game IQ audit finds weak models, trains 256-512m blocks with Best-Brain Rollback Protection (ZERO logs).",
            bg="#172336", fg="#CBD5E1", font=("Segoe UI", 8),
        ).pack(side="left")

        # --- Resume & Parity Status Strip ---
        chk_box = tk.Frame(
            self.root, bg="#172030", highlightbackground="#2A3A55", highlightthickness=1, padx=14, pady=9
        )
        chk_box.pack(fill="x", padx=12, pady=4)

        self.checkpoint_lbl = tk.Label(
            chk_box, textvariable=self.checkpoint_var,
            bg="#172030", fg="#38BDF8", font=("Segoe UI", 9, "bold"), anchor="w", justify="left",
        )
        self.checkpoint_lbl.pack(fill="x")

        tk.Label(
            chk_box, textvariable=self.parity_var,
            bg="#172030", fg=FG_MUTED, font=("Consolas", 9), anchor="w",
        ).pack(fill="x", pady=(3, 0))

        # --- Action Buttons ---
        btns = tk.Frame(self.root, bg=BG_DARK)
        btns.pack(fill="x", padx=12, pady=6)

        self.btn_start_iq_league = tk.Button(
            btns, text="START IQ IMPROVEMENT LEAGUE (AUTO — NO LOGS)", command=self._start_iq_league,
            bg=ACCENT_GOLD, fg="#111827", activebackground="#D97706",
            font=("Segoe UI", 9, "bold"), relief="flat", padx=14, pady=9, cursor="hand2",
        )
        self.btn_start_iq_league.pack(side="left", padx=(0, 8))

        self.btn_start_league = tk.Button(
            btns, text="START 42-MODEL FAIR LEAGUE", command=self._start_fair_league,
            bg=ACCENT_GREEN, fg="#0B1215", activebackground="#059669",
            font=("Segoe UI", 10, "bold"), relief="flat", padx=16, pady=9, cursor="hand2",
        )
        self.btn_start_league.pack(side="left", padx=(0, 8))

        self.btn_stop = tk.Button(
            btns, text="STOP & SAVE CHECKPOINT", command=self._stop_training,
            bg=ACCENT_RED, fg=FG_TEXT, activebackground="#DC2626",
            font=("Segoe UI", 10, "bold"), relief="flat", padx=16, pady=9, state="disabled", cursor="hand2",
        )
        self.btn_stop.pack(side="left", padx=(0, 12))

        self.btn_refresh_chk = tk.Button(
            btns, text="Refresh Status", command=self._refresh_checkpoint_banner,
            bg=BG_INPUT, fg=FG_TEXT, activebackground=ACCENT_BLUE,
            font=("Segoe UI", 9, "bold"), relief="flat", padx=12, pady=9, cursor="hand2",
        )
        self.btn_refresh_chk.pack(side="left", padx=(0, 8))

        self.btn_reset_free = tk.Button(
            btns, text="Reset Free-10 Locks", command=self._reset_free10,
            bg=BG_INPUT, fg=FG_MUTED, activebackground=ACCENT_RED,
            font=("Segoe UI", 8), relief="flat", padx=10, pady=9, cursor="hand2",
        )
        self.btn_reset_free.pack(side="right")

        # --- Progress Bar & Live Status ---
        prog_box = tk.Frame(self.root, bg=BG_PANEL, padx=16, pady=10)
        prog_box.pack(fill="x", padx=12, pady=4)

        tk.Label(
            prog_box, textvariable=self.prog_title_var,
            bg=BG_PANEL, fg=FG_TEXT, font=("Segoe UI", 10, "bold"),
        ).pack(anchor="w")

        self.progress = ttk.Progressbar(
            prog_box, style="Green.Horizontal.TProgressbar",
            orient="horizontal", mode="determinate", maximum=100,
        )
        self.progress.pack(fill="x", pady=(6, 6))

        tk.Label(
            prog_box, textvariable=self.prog_stats_var,
            bg=BG_PANEL, fg=FG_MUTED, font=("Consolas", 9),
        ).pack(anchor="w")

        # --- Activity Log ---
        log_frame = tk.Frame(self.root, bg=BG_PANEL, padx=12, pady=10)
        log_frame.pack(fill="both", expand=True, padx=12, pady=(4, 12))
        tk.Label(
            log_frame, text="LEAGUE SESSION LOG (Batch Checkpoints Saved Every 16 Matches)",
            bg=BG_PANEL, fg=FG_MUTED, font=("Segoe UI", 8, "bold"),
        ).pack(anchor="w", pady=(0, 4))

        self.log_text = tk.Text(
            log_frame, bg=BG_DARK, fg="#CBD5E1", font=("Consolas", 9),
            relief="flat", height=12, state="disabled", wrap="word",
        )
        sb = tk.Scrollbar(log_frame, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.log_text.pack(fill="both", expand=True)

    # ------------------------------------------------------------------
    # Config & Checkpoint Helpers
    # ------------------------------------------------------------------
    def _target_logs_dir(self) -> str:
        if self.exec_target_var.get() == "pc2":
            rem = resolve_pc2_remote_logs_dir(ROOT_DIR)
            if os.path.isdir(rem):
                return rem
        return self.store.logs_dir

    def _parse_int(self, var: tk.StringVar, min_val: int, max_val: int, name: str) -> Optional[int]:
        try:
            n = int(var.get().strip().replace(",", ""))
            if n < min_val or n > max_val:
                raise ValueError
            return n
        except ValueError:
            messagebox.showerror(
                "Invalid Setting",
                f"{name} must be a whole number between {min_val:,} and {max_val:,}.",
            )
            return None

    def _set_one_season_target(self) -> None:
        try:
            b = max(1, int(self.league_block_var.get().strip().replace(",", "")))
        except ValueError:
            b = 32
            self.league_block_var.set("32")
        st = load_league_state(self._target_logs_dir())
        done = int(st.get("league_matches_done", 0)) if isinstance(st, dict) else 0
        one_season = PAIRS_PER_SEASON * b
        self.league_target_var.set(str(done + one_season))

    def _update_season_hint(self) -> None:
        try:
            b = max(1, int(self.league_block_var.get().strip().replace(",", "")))
        except ValueError:
            b = 32
        try:
            t = max(0, int(self.league_target_var.get().strip().replace(",", "")))
        except ValueError:
            t = 0
        per_season = PAIRS_PER_SEASON * b
        per_model_season = ROUNDS_PER_SEASON * b
        seasons_f = (t / per_season) if per_season > 0 else 0.0
        self.season_hint_var.set(
            f"1 Season = {per_season:,}m ({per_model_season:,}m/model)  |  Target ≈ {seasons_f:.2f} Seasons"
        )

    def _refresh_checkpoint_banner(self) -> None:
        logs_dir = self._target_logs_dir()
        st = load_league_state(logs_dir)
        roster_data = _read_json(os.path.join(logs_dir, "roster_stats.json"), {})
        if isinstance(roster_data, dict) and roster_data:
            counts = [int(roster_data.get(m.model_id, {}).get("matches", 0)) for m in ROSTER_40]
            trained = sum(1 for c in counts if c > 0)
            min_m = min(counts) if counts else 0
            max_m = max(counts) if counts else 0
            total_logged = sum(counts) // 2
            self.parity_var.set(
                f"42-Model Parity ({'PC #2' if self.exec_target_var.get() == 'pc2' else 'Local'}): "
                f"Trained {trained}/{len(ROSTER_40)} | Total Logged: {total_logged:,}m | "
                f"Min/Model: {min_m:,} | Max/Model: {max_m:,} | Spread: {max_m - min_m:,}"
            )
        else:
            self.parity_var.set(
                f"42-Model Parity: Fresh Roster (0/{len(ROSTER_40)} trained, 0m logged — ready for Season 1)."
            )

        iq_st = load_iq_league_state(logs_dir)
        iq_note = ""
        if isinstance(iq_st, dict) and iq_st.get("mode") == "iq_improvement" and isinstance(iq_st.get("models"), dict):
            ms = iq_st["models"]
            rc = sum(1 for v in ms.values() if v.get("status") == "reached_target")
            sc = sum(1 for v in ms.values() if v.get("status") == "stabilized")
            tot_m = len(ms)
            t_iq = float(iq_st.get("target_iq", 68.0))
            iq_done = int(iq_st.get("league_matches_done", 0))
            iq_note = f"  ||  IQ League ({str(iq_st.get('status', 'idle')).upper()}): Ready {rc}/{tot_m} (+{sc} stab) @ Target {t_iq:.1f}% ({iq_done:,} no-log m)"

        if isinstance(st, dict) and st.get("mode") == "fair_round_robin" and st.get("total_models") == len(ROSTER_40):
            status = str(st.get("status", "paused"))
            season = int(st.get("season", 1))
            r_idx = int(st.get("round_idx", 0))
            p_idx = int(st.get("pair_index", 0))
            tot_p = int(st.get("total_pairs_in_season", PAIRS_PER_SEASON))
            p_done = int(st.get("pair_matches_done", 0))
            b_n = int(st.get("block_n", 32))
            l_done = int(st.get("league_matches_done", 0))
            t_n = int(st.get("target_matches", 0))
            cp = st.get("current_pair", ["?", "?"])
            pair_lbl = f"{cp[0]} vs {cp[1]}" if isinstance(cp, list) and len(cp) == 2 else "?"
            if status == "completed" and t_n > 0 and l_done >= t_n:
                self.checkpoint_var.set(
                    f"CHECKPOINT COMPLETE: {l_done:,}/{t_n:,} matches (Season {season}, Pair {p_idx + 1}/{tot_p}).{iq_note}"
                )
                self.checkpoint_lbl.configure(fg=ACCENT_GREEN)
                if not self.is_running:
                    self.btn_start_league.configure(text="CONTINUE FAIR LEAGUE (+MORE)")
            else:
                self.checkpoint_var.set(
                    f"RESUME CHECKPOINT READY ({status.upper()}): Season {season} | Round {r_idx + 1}/{ROUNDS_PER_SEASON} | "
                    f"Pair {p_idx + 1}/{tot_p} ({pair_lbl} @ {p_done:,}/{b_n:,}) | League: {l_done:,}/{t_n:,}{iq_note}"
                )
                self.checkpoint_lbl.configure(fg=ACCENT_GOLD)
                if not self.is_running:
                    self.btn_start_league.configure(text="RESUME 42-MODEL FAIR LEAGUE")
        else:
            self.checkpoint_var.set(
                f"FRESH FAIR LEAGUE READY: Starts Season 1, Round 1/{ROUNDS_PER_SEASON}, Pair 1/{PAIRS_PER_SEASON}.{iq_note}"
            )
            self.checkpoint_lbl.configure(fg="#38BDF8")
            if not self.is_running:
                self.btn_start_league.configure(text="START 42-MODEL FAIR LEAGUE")

    def _log(self, msg: str) -> None:
        ts = time.strftime("%H:%M:%S")
        self.log_text.configure(state="normal")
        self.log_text.insert("end", f"[{ts}] {msg}\n")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def _set_controls_state(self, running: bool) -> None:
        self.is_running = running
        st = "disabled" if running else "normal"
        for btn in (
            self.btn_start_iq_league,
            self.btn_start_league,
            self.btn_clean_reset,
            self.btn_logs_reset,
            self.btn_reset_free,
            self.btn_refresh_chk,
        ):
            btn.configure(state=st)
        self.btn_stop.configure(state="normal" if running else "disabled")

    def _parse_iq_target_override(self) -> Optional[float]:
        raw = self.iq_target_var.get().strip()
        if raw.lower().startswith("auto"):
            return None
        digits = "".join(ch for ch in raw.split("%")[0] if ch.isdigit() or ch == ".")
        try:
            return float(digits) if digits else None
        except ValueError:
            return None

    def _start_iq_league(self) -> None:
        if self.is_running:
            return
        t_iq = self._parse_iq_target_override()
        cpu_preset = self.cpu_var.get()
        t_lbl = f"{t_iq:.1f}%" if t_iq is not None else "Auto (Smart Top-25%)"

        if self.exec_target_var.get() == "pc2":
            self._send_remote_command(
                {
                    "action": "start_iq_league",
                    "target_iq": t_iq,
                    "cpu_preset": cpu_preset,
                },
                f"Dispatched IQ IMPROVEMENT LEAGUE to PC #2 (Target IQ={t_lbl}, ZERO match logs stored)...",
            )
            return

        self.stop_event.clear()
        self._set_controls_state(True)
        self._log(
            f"Started IQ IMPROVEMENT LEAGUE locally (Target IQ={t_lbl}, CPU={cpu_preset}, ZERO match logs recorded)."
        )

        def _worker() -> None:
            err_obj: Optional[Exception] = None
            summary: Optional[Dict[str, Any]] = None
            try:
                def _on_prog(snap: Dict[str, Any]) -> None:
                    phase = snap.get("phase", "training")
                    tot_m = max(1, int(snap.get("total_models", len(ROSTER_40))))
                    if phase == "scanning":
                        si = int(snap.get("scan_idx", 1))
                        st_tot = max(1, int(snap.get("scan_total", tot_m)))
                        gpm = int(snap.get("eval_games_per_mode", 20))
                        title_s = f"[IQ League: Reliable {gpm * 3}g Audit ({si}/{st_tot})] Measuring {snap.get('model_a_id', '')}..."
                        stat_s = f"Evaluating all 42 models reliably ({gpm}x3={gpm * 3} pure-mirror games/model) to find weak models..."
                        self.root.after(0, lambda ts=title_s, dv=si, mv=st_tot, ss=stat_s: self._apply_local_progress(ts, dv, mv, ss))
                    else:
                        ma = get_model_spec(snap["model_a_id"]).display_name
                        mb = get_model_spec(snap["model_b_id"]).display_name
                        info = snap["pair_info"]
                        mps = float(info.get("matches_per_sec", 0.0))
                        reached = int(snap["reached_count"])
                        stab = int(snap["stabilized_count"])
                        rem = int(snap["remaining_count"])
                        t_val = float(snap["target_iq"])
                        role_tag = "Frozen Teacher" if snap.get("freeze_b") else "Peer"
                        title_s = (
                            f"[IQ League | Smart Ready {reached + stab}/{tot_m} | Need IQ: {rem}]  "
                            f"{ma} ({snap.get('iq_a', 0.0):.1f}%) VS {mb} ({role_tag})"
                        )
                        stat_s = (
                            f"Target IQ:{t_val:.1f}% (Top25%:{snap.get('smart_benchmark_iq', t_val):.1f}%) | "
                            f"Graduated:{reached} Stabilized:{stab} Remaining:{rem} | "
                            f"Block {snap['pair_matches_done']}/{snap['block_n']} | "
                            f"Train Matches(No Logs):{snap['league_matches_done']:,} | {mps:.1f} m/s"
                        )
                        self.root.after(
                            0,
                            lambda ts=title_s, dv=reached + stab, mv=tot_m, ss=stat_s: self._apply_local_progress(ts, dv, mv, ss),
                        )

                def _on_step_done(ev: Dict[str, Any]) -> None:
                    st = ev["state"]
                    ma = ev["model_a_id"]
                    info_a = ev["eval_results"].get(ma, st["models"][ma])
                    rb_note = " [ROLLBACK->BEST]" if info_a.get("last_rolled_back") else ""
                    msg = (
                        f"[IQ League] {ma} -> IQ {info_a['iq']:.1f}%{rb_note} (vs Human {info_a['vs_heuristic_wr']:.0f}%, {info_a['status']}) | "
                        f"Graduated {ev['reached_count']}/{len(ROSTER_40)} (Target {st['target_iq']:.1f}%)"
                    )
                    self.root.after(0, lambda m=msg: (self._log(m), self._refresh_checkpoint_banner()))
                    gc.collect()

                summary = run_iq_improvement_league(
                    target_iq_override=t_iq,
                    cpu_preset=cpu_preset,
                    stop_event=self.stop_event,
                    progress_cb=_on_prog,
                    step_done_cb=_on_step_done,
                    db=self.db,
                    store=self.store,
                    resume_if_exists=True,
                )
            except Exception as exc:
                err_obj = exc
            self.root.after(0, lambda: self._on_local_iq_done(summary, err_obj))

        self.worker_thread = threading.Thread(target=_worker, daemon=True)
        self.worker_thread.start()

    def _on_local_iq_done(self, summary: Optional[Dict[str, Any]], err: Optional[Exception]) -> None:
        self._set_controls_state(False)
        self._refresh_checkpoint_banner()
        if err is not None:
            self.prog_title_var.set("IQ League Error — Check log below.")
            self._log(f"ERROR: {err}")
            messagebox.showerror("IQ League Error", str(err))
            return
        sm = summary or {}
        rc = int(sm.get("reached_count", 0))
        sc = int(sm.get("stabilized_count", 0))
        rem = int(sm.get("remaining_count", 0))
        t_iq = float(sm.get("target_iq", 0.0))
        if self.stop_event.is_set():
            self.prog_title_var.set(f"IQ League Paused ({rc} Reached / {rem} Left | Zero Match Logs Written).")
            self._log("IQ League paused cleanly — smart brains saved, zero match logs recorded.")
        else:
            self.prog_title_var.set(f"IQ LEAGUE COMPLETE — {rc} Reached {t_iq:.1f}% (+{sc} Stabilized) | Ready for Fair League!")
            self._log(
                f"IQ Improvement League finished! {rc} reached Target IQ {t_iq:.1f}% (+{sc} stabilized). "
                f"Zero match logs written — you can now run the 42-Model Fair League!"
            )
            if not sm.get("already_reached"):
                play_training_complete_sound_10s()

    # ------------------------------------------------------------------
    # Start / Resume / Stop Mandatory Fair League
    # ------------------------------------------------------------------
    def _start_fair_league(self) -> None:
        if self.is_running:
            return
        block_n = self._parse_int(self.league_block_var, 1, 50000, "Matches / Pair (block_n)")
        if block_n is None:
            return
        target_n = self._parse_int(self.league_target_var, 1, 20000000, "Target League Matches")
        if target_n is None:
            return

        logs_dir = self._target_logs_dir()
        existing = load_league_state(logs_dir)
        if isinstance(existing, dict) and existing.get("mode") == "fair_round_robin":
            done_n = int(existing.get("league_matches_done", 0))
            if target_n <= done_n:
                messagebox.showinfo(
                    "Target Already Reached",
                    f"Saved checkpoint already reached {done_n:,} league matches (Target={target_n:,}).\n\n"
                    f"Set Target League Matches above {done_n:,} (or click '1 Season' to add {PAIRS_PER_SEASON * block_n:,} matches),\n"
                    f"or click 'Clean Full League Reset' to begin a brand-new 0-match League.",
                )
                return

        cpu_preset = self.cpu_var.get()

        if self.exec_target_var.get() == "pc2":
            self._send_remote_command(
                {
                    "action": "start_fair_league",
                    "block_n": block_n,
                    "target_n": target_n,
                    "cpu_preset": cpu_preset,
                    "use_warm_start": False,
                },
                f"Dispatched MANDATORY 42-MODEL FAIR LEAGUE to PC #2 ({block_n:,}/pair, Target={target_n:,}, Warm-Start=OFF)...",
            )
            return

        self.stop_event.clear()
        self._set_controls_state(True)
        self._log(
            f"Started MANDATORY 42-MODEL FAIR LEAGUE locally ({block_n:,}/pair, Target={target_n:,}, CPU={cpu_preset}, Warm-Start=OFF)."
        )

        def _worker() -> None:
            last_log_m = [0]
            err_obj: Optional[Exception] = None
            summary: Optional[Dict[str, Any]] = None
            try:
                def _on_prog(snap: Dict[str, Any]) -> None:
                    info = snap["pair_info"]
                    ma = get_model_spec(snap["model_a_id"]).display_name
                    mb = get_model_spec(snap["model_b_id"]).display_name
                    done_p = int(snap["pair_matches_done"])
                    tot_p = max(1, int(snap["block_n"]))
                    done_l = int(snap["league_matches_done"])
                    tot_l = max(1, int(snap["target_matches"]))
                    mps = float(info.get("matches_per_sec", 0.0))
                    rem_p = max(0, tot_p - done_p) / max(0.01, mps)
                    eta_s = f"{int(rem_p // 60)}m {int(rem_p % 60):02d}s" if rem_p >= 60 else f"{int(rem_p)}s"

                    title_s = (
                        f"[Fair League S{snap['season']} R{snap['round_idx'] + 1}/{snap['total_rounds']} | "
                        f"Pair {snap['pair_index'] + 1}/{snap['total_pairs_in_season']}]  {ma}  VS  {mb}"
                    )
                    stat_s = (
                        f"Pair {done_p:,}/{tot_p:,}  |  League {done_l:,}/{tot_l:,}  |  "
                        f"A:{info['wins_a']}W B:{info['wins_b']}W D:{info['draws']}  |  "
                        f"{mps:.1f} m/s ({info['threads']}T)  |  Pair ETA:{eta_s}"
                    )
                    log_s = None
                    if done_l - last_log_m[0] >= 500:
                        last_log_m[0] = done_l
                        log_s = (
                            f"[S{snap['season']} P{snap['pair_index'] + 1}] League {done_l:,}/{tot_l:,} | "
                            f"{snap['model_a_id']} vs {snap['model_b_id']} ({mps:.1f} m/s)"
                        )
                    self.root.after(0, lambda: self._apply_local_progress(title_s, done_l, tot_l, stat_s, log_s))

                def _on_pair_done(state_snap: Dict[str, Any], res: Dict[str, Any]) -> None:
                    msg = (
                        f"Pair saved S{state_snap['season']} -> Next Pair #{int(state_snap['pair_index']) + 1}/"
                        f"{state_snap['total_pairs_in_season']} | League={state_snap['league_matches_done']:,} | "
                        f"{res['model_a_id']} {res['wins_a']}W vs {res['model_b_id']} {res['wins_b']}W"
                    )
                    self.root.after(0, lambda m=msg: (self._log(m), self._refresh_checkpoint_banner()))
                    gc.collect()

                summary = run_mandatory_fair_league(
                    target_matches=target_n,
                    block_n=block_n,
                    cpu_preset=cpu_preset,
                    stop_event=self.stop_event,
                    progress_cb=_on_prog,
                    pair_done_cb=_on_pair_done,
                    db=self.db,
                    store=self.store,
                    resume_if_exists=True,
                )
            except Exception as exc:
                err_obj = exc
            self.root.after(0, lambda: self._on_local_league_done(summary, err_obj))

        self.worker_thread = threading.Thread(target=_worker, daemon=True)
        self.worker_thread.start()

    def _apply_local_progress(
        self, title_s: str, done_l: int, tot_l: int, stat_s: str, log_s: Optional[str] = None
    ) -> None:
        self.prog_title_var.set(title_s)
        self.progress["maximum"] = max(1, tot_l)
        self.progress["value"] = min(done_l, max(1, tot_l))
        self.prog_stats_var.set(stat_s)
        if log_s:
            self._log(log_s)

    def _on_local_league_done(self, summary: Optional[Dict[str, Any]], err: Optional[Exception]) -> None:
        self._set_controls_state(False)
        self._refresh_checkpoint_banner()
        if err is not None:
            self.prog_title_var.set("Fair League Error — Check log below.")
            self._log(f"ERROR: {err}")
            messagebox.showerror("Fair League Error", str(err))
            return
        done_n = int((summary or {}).get("league_matches_done", 0))
        if self.stop_event.is_set():
            self.prog_title_var.set(f"Paused & Saved cleanly at {done_n:,} league matches (exact pair checkpoint stored).")
            self._log(f"Fair League paused & saved cleanly at {done_n:,} matches.")
        else:
            self.prog_title_var.set(f"FAIR LEAGUE COMPLETE — Reached {done_n:,} total matches across 42 models!")
            self._log(f"Fair League target reached: {done_n:,} matches!")
            play_training_complete_sound_10s()

    def _open_analytics(self) -> None:
        analytics_py = os.path.join(ROOT_DIR, "Arena_Analytics.py")
        subprocess.Popen([sys.executable, analytics_py])

    def _stop_training(self) -> None:
        if self._remote_monitoring:
            self._send_remote_command({"action": "stop"}, "Sent remote STOP & SAVE CHECKPOINT signal to PC #2...")
            self.prog_title_var.set("Sent STOP & SAVE to PC #2 — waiting for batch checkpoint flush...")
            return
        if self.is_running:
            self.stop_event.set()
            self.prog_title_var.set("Stopping cleanly after current match & flushing checkpoint...")
            self._log("Stop requested — finishing current match and flushing league_state.json...")

    # ------------------------------------------------------------------
    # Remote PC #2 Control & Heartbeat
    # ------------------------------------------------------------------
    def _send_remote_command(self, payload: Dict[str, Any], log_msg: str) -> None:
        rem_logs = resolve_pc2_remote_logs_dir(ROOT_DIR)
        cmd_file = os.path.join(rem_logs, "pc2_remote_cmd.json")
        cmd = dict(payload)
        cmd["cmd_id"] = f"cmd_{int(time.time() * 1000)}"
        cmd["status"] = "pending"
        cmd["sent_ts"] = time.strftime("%Y-%m-%d %H:%M:%S")
        _atomic_write_json(cmd_file, cmd)
        self._log(log_msg)
        if payload.get("action") in ("start_fair_league", "start_auto_league", "start_iq_league"):
            self._remote_monitoring = True
            self._set_controls_state(True)
            self.prog_title_var.set("Command sent to PC #2 — waiting for PC #2 worker to pick it up...")

    def _poll_pc2_heartbeat(self) -> None:
        try:
            rem_logs = resolve_pc2_remote_logs_dir(ROOT_DIR)
            status_file = os.path.join(rem_logs, "pc2_status.json")
            cmd_file = os.path.join(rem_logs, "pc2_remote_cmd.json")
            st = _read_json(status_file, {})
            if isinstance(st, dict) and st.get("hostname"):
                age = time.time() - float(st.get("epoch", 0.0))
                host = st.get("hostname", "PC2")
                ip_s = st.get("ip", "")
                r_state = str(st.get("state", "idle"))
                if age <= 8.0:
                    self.pc2_badge_var.set(f"PC #2 ONLINE ({host} {ip_s} — {r_state.upper()})")
                    self.pc2_badge_lbl.configure(fg=ACCENT_GREEN if r_state == "idle" else "#38BDF8")
                else:
                    self.pc2_badge_var.set(f"PC #2 Worker Offline ({host} last seen {int(age)}s ago)")
                    self.pc2_badge_lbl.configure(fg=ACCENT_GOLD)

                for line in st.get("recent_logs", []):
                    if line not in self._seen_remote_logs:
                        self._seen_remote_logs.append(line)
                        if len(self._seen_remote_logs) > 150:
                            self._seen_remote_logs = self._seen_remote_logs[-150:]
                        self.log_text.configure(state="normal")
                        self.log_text.insert("end", f"{line}\n")
                        self.log_text.see("end")
                        self.log_text.configure(state="disabled")

                if r_state in ("running", "stopping"):
                    if not self.is_running:
                        self._remote_monitoring = True
                        self._set_controls_state(True)
                    self.prog_title_var.set(str(st.get("prog_title", "PC #2 Running Fair League...")))
                    self.progress["maximum"] = max(1, int(st.get("prog_total", 100)))
                    self.progress["value"] = int(st.get("prog_done", 0))
                    self.prog_stats_var.set(str(st.get("prog_stats", "")))
                elif self._remote_monitoring and r_state == "idle":
                    cmd_now = _read_json(cmd_file, {})
                    if not isinstance(cmd_now, dict) or cmd_now.get("status") != "pending":
                        self._remote_monitoring = False
                        self._set_controls_state(False)
                        self.prog_title_var.set(str(st.get("prog_title", "PC #2 Idle.")))
                        self.prog_stats_var.set(str(st.get("prog_stats", "")))
                        self._refresh_checkpoint_banner()
                        play_training_complete_sound_10s()
            else:
                self.pc2_badge_var.set("PC #2 Worker: Waiting (Run Setup_And_Clean_PC2_Once.bat once on PC #2)")
                self.pc2_badge_lbl.configure(fg=ACCENT_GOLD)
        except Exception:
            pass
        self.root.after(1500, self._poll_pc2_heartbeat)

    # ------------------------------------------------------------------
    # Clean Full League Reset & Free-10 Lock Reset
    # ------------------------------------------------------------------
    def _on_sync_code_to_pc2(self) -> None:
        if self.is_running:
            messagebox.showwarning("League Active", "Please stop active training before syncing code to PC #2.")
            return
        sync_bat = os.path.join(ROOT_DIR, "LAN_Setup", "4_Sync_Code_To_PC2.bat")
        if not os.path.isfile(sync_bat):
            messagebox.showerror("Missing Script", f"Missing sync helper:\n{sync_bat}")
            return
        self.btn_sync_pc2.configure(state="disabled")
        self._log("Reconnecting Drive Y: and syncing latest code, 40-card rules, and cards to PC #2...")

        def _worker() -> None:
            try:
                proc = subprocess.run(
                    ["cmd", "/c", sync_bat],
                    cwd=ROOT_DIR,
                    capture_output=True,
                    text=True,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                rem_logs = os.path.abspath(resolve_pc2_remote_logs_dir(ROOT_DIR))
                loc_logs = os.path.abspath(self.store.logs_dir)
                remote_online = False
                if rem_logs.lower() != loc_logs.lower() and os.path.isdir(rem_logs):
                    st = _read_json(os.path.join(rem_logs, "pc2_status.json"), {})
                    if isinstance(st, dict) and (time.time() - float(st.get("epoch", 0.0))) <= 12.0:
                        remote_online = True
                self.root.after(0, lambda rc=proc.returncode, on=remote_online, out=(proc.stdout or "") + (proc.stderr or ""): self._on_sync_code_done(rc, on, out))
            except Exception as exc:
                self.root.after(0, lambda e=exc: self._on_sync_code_done(1, False, str(e)))

        threading.Thread(target=_worker, daemon=True).start()

    def _on_sync_code_done(self, rc: int, remote_online: bool, out_text: str) -> None:
        self.btn_sync_pc2.configure(state="normal")
        if rc != 0:
            self._log(f"PC #2 sync failed: {out_text.strip()}")
            messagebox.showerror(
                "PC #2 Unreachable",
                "Could not connect to PC #2 (Y:\\).\n"
                "Make sure PC #2 is powered on and Setup_And_Clean_PC2_Once.bat ran at least once on PC #2.",
            )
            return
        if remote_online:
            self._send_remote_command(
                {"action": "restart_worker"},
                "Code & 40-card rules synced to PC #2! Sent restart signal so PC #2 loads updated modules.",
            )
            messagebox.showinfo(
                "PC #2 Synced & Restarting",
                "Code, 40-card rules, and cards pushed cleanly to PC #2 (Y:\\)!\n"
                "PC #2 worker is restarting automatically to apply updates.",
            )
        else:
            self._log("Code & 40-card rules synced to PC #2 (Y:\\). PC #2 worker is currently stopped — run Start_PC2_Headless_Worker.bat on PC #2.")
            messagebox.showinfo(
                "Code Synced (PC #2 Worker Offline)",
                "Drive Y: is connected and all latest code & 40-card rules were copied to PC #2!\n\n"
                "However, PC #2's background worker is currently stopped.\n"
                "Run 'Start_PC2_Headless_Worker.bat' once on PC #2 to start accepting remote jobs.",
            )

    def _on_clean_league_reset(self) -> None:
        if self.is_running:
            messagebox.showwarning("League Active", "Please click STOP & SAVE CHECKPOINT before resetting.")
            return
        ok = messagebox.askyesno(
            "Clean Full League Reset (Both PCs — All 42 Models = 0m)",
            "Archive ALL current logs (including league_state.json), all 42 model brains/decks,\n"
            "AND the Warm-Start Base into Archive_Pre_V22_<timestamp>,\n"
            "so all 42 models start the Fair Round-Robin League cleanly at 0 matches / 1000 ELO?\n\n"
            "(Also sends clean_reset to PC #2 automatically.)",
        )
        if not ok:
            return
        res = perform_smart_v22_reset(ROOT_DIR, archive_warm_start=True)
        self.store.reload()
        self._send_remote_command(
            {"action": "clean_reset"},
            "Sent remote Clean Full League Reset command to PC #2's local D: drive!",
        )
        self._refresh_checkpoint_banner()
        self.progress["value"] = 0
        self.prog_title_var.set("Clean Full League Reset complete — Ready for Season 1, Round 1, Pair 1/861.")
        self._log(
            f"Clean Full League Reset complete! Archived {res['archived_logs']} logs & "
            f"{res['archived_models']} model folders -> {res['archive_dir']}"
        )
        messagebox.showinfo(
            "Clean Reset Complete",
            f"All {len(ROSTER_40)} models & Warm-Start Base reset cleanly to 0 matches / ELO 1000!\n"
            f"- Archived logs: {res['archived_logs']}\n"
            f"- Archived model folders: {res['archived_models']}",
        )

    def _on_reset_logs_keep_brains(self) -> None:
        if self.is_running:
            messagebox.showwarning("League Active", "Please click STOP & SAVE CHECKPOINT before resetting logs.")
            return
        ok = messagebox.askyesno(
            "Reset Match Logs Only (Keep All 42 Smart Brains)",
            "Archive ONLY old match/card/ELO logs (keeping 100% of all 42 trained neural brains & settled decks),\n"
            "so you can launch a brand-new, unpolluted 42-Model Fair Round-Robin League from 0 logged matches?\n\n"
            "(Also resets match logs safely on PC #2 without deleting PC #2's brains.)",
        )
        if not ok:
            return
        res = perform_logs_only_reset_keep_brains(ROOT_DIR)
        self.store.reload()
        self._send_remote_command(
            {"action": "reset_logs_keep_brains"},
            "Sent remote Reset Match Logs Only (Keep Smart Brains) command to PC #2!",
        )
        self._refresh_checkpoint_banner()
        self.progress["value"] = 0
        self.prog_title_var.set("Match logs reset cleanly (all 42 smart brains preserved) — Ready for Fair League!")
        self._log(
            f"Reset Match Logs Only complete! Archived {res['archived_logs']} logs while preserving {res['kept_brains']} brains."
        )
        messagebox.showinfo(
            "Match Logs Reset Complete",
            f"Match & card balance logs reset cleanly to 0m / ELO 1000!\n"
            f"- Smart brains preserved: {res['kept_brains']}\n"
            f"- Archived old logs: {res['archived_logs']}",
        )

    def _reset_free10(self) -> None:
        ok = messagebox.askyesno(
            "Reset Free-10 Deck Locks",
            "Clear all saved Free-10 latest decks so Free_01..Free_10 can draft fresh disjoint decks from scratch?\n"
            "(Neural network weights and league match stats will NOT be deleted.)",
        )
        if ok:
            self.store.reset_free10_locks()
            self._log("Reset Free-10 disjoint deck locks.")
            self._refresh_checkpoint_banner()

    def _on_close(self) -> None:
        if self.is_running and not self._remote_monitoring:
            if not messagebox.askyesno("League Running", "Stop Fair League cleanly (saving checkpoint) and exit?"):
                return
            self.stop_event.set()
            if self.worker_thread and self.worker_thread.is_alive():
                self.worker_thread.join(timeout=8.0)
        self.root.destroy()


def main() -> None:
    root = tk.Tk()
    ArenaTrainerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
