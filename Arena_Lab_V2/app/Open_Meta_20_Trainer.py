# -*- coding: utf-8 -*-
"""
Arena Lab V2 — Open Meta 20-Model Free League Control Center (Tkinter Desktop App)
===================================================================================
100% Isolated GUI Launcher & Live Monitor for `trainer/open_meta_league.py`:
  - Launches and monitors `open_01 .. open_20` (unrestricted 1,500-card pool,
    full card overlap allowed, distinct random starting decks, fresh DeckSynergyNet,
    frozen MasterFighterV3, and automatic Top-20 Staple Ablation Test).
  - Streams live stdout/stderr, displays real-time KPIs, Pick Density Top-30 table,
    and Top-20 Ablation Carry-vs-Passenger verdicts.
  - 100% isolated folders (`logs_open_meta/`, `logs_open_meta_league/`,
    `saved_models_open_meta/`) — NEVER touches 42-model league files.
"""

from __future__ import annotations

import json
import os
import queue
import shutil
import subprocess
import sys
import threading
import time
import tkinter as tk
from tkinter import messagebox, ttk
from typing import Any, Dict, List, Optional

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for _p in (ROOT_DIR, os.path.join(ROOT_DIR, "app"), os.path.join(ROOT_DIR, "tabs")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

# === Dark Theme Palette (Matches Arena_Trainer.py) ===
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


def _resolve_python_exe() -> str:
    venv_py = os.path.join(ROOT_DIR, "venv", "Scripts", "python.exe")
    if os.path.isfile(venv_py):
        return venv_py
    return sys.executable


class OpenMeta20TrainerApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Arena Lab V2 — Open Meta 20-Model Free League Control Center")
        self.root.geometry("1120x820")
        self.root.minsize(980, 700)
        self.root.configure(bg=BG_DARK)

        self.logs_dir = os.path.join(ROOT_DIR, "logs_open_meta")
        self.league_logs_dir = os.path.join(ROOT_DIR, "logs_open_meta_league")
        self.saved_models_dir = os.path.join(ROOT_DIR, "saved_models_open_meta")
        self.live_progress_path = os.path.join(self.league_logs_dir, "live_progress.json")
        self.balance_report_path = os.path.join(self.league_logs_dir, "balance_report_open_meta.json")
        self.ablation_report_path = os.path.join(self.league_logs_dir, "ablation_top20_report.json")
        self.state_path = os.path.join(self.league_logs_dir, "open_meta_state.json")

        self.proc: Optional[subprocess.Popen] = None
        self.log_queue: "queue.Queue[str]" = queue.Queue()
        self.is_running = False

        # Configurable parameters
        self.gens_var = tk.StringVar(value="15")
        self.cands_var = tk.StringVar(value="10")
        self.opps_var = tk.StringVar(value="6")
        self.pairs_var = tk.StringVar(value="2")
        self.workers_var = tk.StringVar(value="0")
        self.ablation_k_var = tk.StringVar(value="20")
        self.fresh_start_var = tk.BooleanVar(value=False)
        self.run_ablation_var = tk.BooleanVar(value=True)

        # KPI StringVars
        self.kpi_status = tk.StringVar(value="IDLE")
        self.kpi_gen = tk.StringVar(value="0 / 15")
        self.kpi_overlap = tk.StringVar(value="--")
        self.kpi_unique = tk.StringVar(value="--")
        self.kpi_exp = tk.StringVar(value="0")
        self.kpi_msg = tk.StringVar(value="Ready to launch or resume Open Meta 20 League.")

        self._configure_ttk_styles()
        self._build_ui()
        self._refresh_tables_and_kpis()
        self._poll_loop()

        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _configure_ttk_styles(self) -> None:
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure("TNotebook", background=BG_DARK, borderwidth=0)
        style.configure("TNotebook.Tab", background=BG_PANEL, foreground=FG_MUTED, padding=(14, 6), font=("Segoe UI", 9, "bold"))
        style.map("TNotebook.Tab", background=[("selected", BG_INPUT)], foreground=[("selected", ACCENT_GOLD)])
        style.configure(
            "Dark.Treeview",
            background=BG_PANEL,
            foreground=FG_TEXT,
            fieldbackground=BG_PANEL,
            rowheight=24,
            font=("Segoe UI", 9),
            borderwidth=0,
        )
        style.configure(
            "Dark.Treeview.Heading",
            background=BG_INPUT,
            foreground=ACCENT_GOLD,
            font=("Segoe UI", 9, "bold"),
            relief="flat",
        )
        style.map("Dark.Treeview", background=[("selected", "#2E3A52")], foreground=[("selected", "#FFFFFF")])
        style.configure("Gold.Horizontal.TProgressbar", troughcolor=BG_INPUT, background=ACCENT_GOLD, thickness=12)

    def _build_ui(self) -> None:
        # 1. Header Banner
        hdr = tk.Frame(self.root, bg=BG_PANEL, padx=16, pady=12, highlightbackground="#2A3346", highlightthickness=1)
        hdr.pack(fill="x", padx=12, pady=(10, 6))

        top_row = tk.Frame(hdr, bg=BG_PANEL)
        top_row.pack(fill="x")
        tk.Label(
            top_row,
            text="OPEN META 20-MODEL FREE LEAGUE — CONTROL CENTER",
            bg=BG_PANEL,
            fg=ACCENT_GOLD,
            font=("Segoe UI", 14, "bold"),
        ).pack(side="left")

        tk.Label(
            top_row,
            text="100% ISOLATED FROM 42-MODEL LEAGUE",
            bg="#1E293B",
            fg="#38BDF8",
            font=("Segoe UI", 8, "bold"),
            padx=10,
            pady=3,
        ).pack(side="right")

        tk.Label(
            hdr,
            text=(
                "20 Unrestricted Models (open_01..open_20) | Full 1,500-Card Pool | Full Overlap Allowed | "
                "Diverse Random Starting Decks | Fresh DeckSynergyNet | Frozen MasterFighterV3 | Top-20 Ablation Test"
            ),
            bg=BG_PANEL,
            fg=FG_MUTED,
            font=("Segoe UI", 8),
            anchor="w",
        ).pack(fill="x", pady=(4, 0))

        # 2. Settings & Actions Panel
        ctrl = tk.Frame(self.root, bg=BG_PANEL, padx=14, pady=10, highlightbackground="#2A3346", highlightthickness=1)
        ctrl.pack(fill="x", padx=12, pady=4)

        params_row = tk.Frame(ctrl, bg=BG_PANEL)
        params_row.pack(fill="x")

        def _add_field(parent: tk.Frame, label: str, var: tk.StringVar, width: int = 6) -> None:
            box = tk.Frame(parent, bg=BG_PANEL)
            box.pack(side="left", padx=(0, 14))
            tk.Label(box, text=label, bg=BG_PANEL, fg=FG_MUTED, font=("Segoe UI", 8, "bold")).pack(anchor="w")
            tk.Entry(
                box,
                textvariable=var,
                width=width,
                bg=BG_INPUT,
                fg=FG_TEXT,
                insertbackground=FG_TEXT,
                relief="flat",
                font=("Consolas", 10, "bold"),
                justify="center",
            ).pack(pady=(2, 0), ipady=3)

        _add_field(params_row, "Generations", self.gens_var, 6)
        _add_field(params_row, "Candidates/Gen", self.cands_var, 6)
        _add_field(params_row, "Opponents/Eval", self.opps_var, 6)
        _add_field(params_row, "Pairs/Opp", self.pairs_var, 5)
        _add_field(params_row, "Workers (0=60%)", self.workers_var, 6)
        _add_field(params_row, "Ablation Top-K", self.ablation_k_var, 6)

        chk_box = tk.Frame(params_row, bg=BG_PANEL)
        chk_box.pack(side="left", padx=(10, 0))
        tk.Checkbutton(
            chk_box,
            text="Auto-Run Top-K Ablation at End",
            variable=self.run_ablation_var,
            bg=BG_PANEL,
            fg=FG_TEXT,
            selectcolor=BG_INPUT,
            activebackground=BG_PANEL,
            activeforeground=FG_TEXT,
            font=("Segoe UI", 8, "bold"),
        ).pack(anchor="w")
        tk.Checkbutton(
            chk_box,
            text="Fresh Random Start (Reset Open Meta Progress)",
            variable=self.fresh_start_var,
            bg=BG_PANEL,
            fg=ACCENT_GOLD,
            selectcolor=BG_INPUT,
            activebackground=BG_PANEL,
            activeforeground=ACCENT_GOLD,
            font=("Segoe UI", 8, "bold"),
        ).pack(anchor="w")

        # Action Buttons Row
        btn_row = tk.Frame(ctrl, bg=BG_PANEL)
        btn_row.pack(fill="x", pady=(10, 0))

        self.btn_start = tk.Button(
            btn_row,
            text="▶ Start / Resume Open Meta 20",
            command=self._on_start_league,
            bg=ACCENT_GREEN,
            fg="#FFFFFF",
            activebackground="#059669",
            activeforeground="#FFFFFF",
            relief="flat",
            font=("Segoe UI", 9, "bold"),
            padx=14,
            pady=6,
            cursor="hand2",
        )
        self.btn_start.pack(side="left", padx=(0, 8))

        self.btn_ablation = tk.Button(
            btn_row,
            text="🧪 Run Top-K Ablation Only",
            command=self._on_run_ablation_only,
            bg=ACCENT_PURPLE,
            fg="#FFFFFF",
            activebackground="#7C3AED",
            activeforeground="#FFFFFF",
            relief="flat",
            font=("Segoe UI", 9, "bold"),
            padx=12,
            pady=6,
            cursor="hand2",
        )
        self.btn_ablation.pack(side="left", padx=(0, 8))

        self.btn_stop = tk.Button(
            btn_row,
            text="⏹ Stop",
            command=self._on_stop,
            bg=ACCENT_RED,
            fg="#FFFFFF",
            activebackground="#DC2626",
            activeforeground="#FFFFFF",
            relief="flat",
            font=("Segoe UI", 9, "bold"),
            padx=12,
            pady=6,
            cursor="hand2",
            state="disabled",
        )
        self.btn_stop.pack(side="left", padx=(0, 8))

        tk.Button(
            btn_row,
            text="📊 Open Arena Analytics",
            command=self._on_open_analytics,
            bg=ACCENT_BLUE,
            fg="#FFFFFF",
            activebackground="#2563EB",
            activeforeground="#FFFFFF",
            relief="flat",
            font=("Segoe UI", 9, "bold"),
            padx=12,
            pady=6,
            cursor="hand2",
        ).pack(side="left", padx=(0, 8))

        tk.Button(
            btn_row,
            text="🔄 Refresh Data",
            command=self._refresh_tables_and_kpis,
            bg=BG_INPUT,
            fg=FG_TEXT,
            activebackground="#334155",
            activeforeground="#FFFFFF",
            relief="flat",
            font=("Segoe UI", 9, "bold"),
            padx=10,
            pady=6,
            cursor="hand2",
        ).pack(side="left", padx=(0, 8))

        self.btn_sync_pc2 = tk.Button(
            btn_row,
            text="📤 Sync Results → PC2 (Y:\\)",
            command=self._on_sync_to_pc2,
            bg=ACCENT_CYAN,
            fg="#06202B",
            activebackground="#0891B2",
            activeforeground="#FFFFFF",
            relief="flat",
            font=("Segoe UI", 9, "bold"),
            padx=12,
            pady=6,
            cursor="hand2",
        )
        self.btn_sync_pc2.pack(side="left", padx=(0, 8))

        self.btn_reset = tk.Button(
            btn_row,
            text="🗑 Wipe Open Meta Only",
            command=self._on_wipe_open_meta,
            bg="#3F1D24",
            fg="#FCA5A5",
            activebackground="#7F1D1D",
            activeforeground="#FFFFFF",
            relief="flat",
            font=("Segoe UI", 8, "bold"),
            padx=10,
            pady=6,
            cursor="hand2",
        )
        self.btn_reset.pack(side="right")

        # 3. Live KPI Strip + Progress Bar
        kpi_frame = tk.Frame(self.root, bg=BG_DARK)
        kpi_frame.pack(fill="x", padx=12, pady=4)

        def _kpi_card(title: str, var: tk.StringVar, accent: str) -> None:
            card = tk.Frame(kpi_frame, bg=BG_PANEL, padx=12, pady=6, highlightbackground="#2A3346", highlightthickness=1)
            card.pack(side="left", fill="x", expand=True, padx=3)
            tk.Label(card, text=title, bg=BG_PANEL, fg=FG_MUTED, font=("Segoe UI", 8, "bold")).pack(anchor="w")
            tk.Label(card, textvariable=var, bg=BG_PANEL, fg=accent, font=("Consolas", 13, "bold")).pack(anchor="w")

        _kpi_card("STATUS", self.kpi_status, ACCENT_GREEN)
        _kpi_card("GENERATION", self.kpi_gen, ACCENT_GOLD)
        _kpi_card("AVG DECK OVERLAP", self.kpi_overlap, ACCENT_CYAN)
        _kpi_card("UNIQUE CARDS USED", self.kpi_unique, ACCENT_BLUE)
        _kpi_card("SYNERGY EXP DECKS", self.kpi_exp, ACCENT_PURPLE)

        prog_wrap = tk.Frame(self.root, bg=BG_DARK, padx=14, pady=2)
        prog_wrap.pack(fill="x")
        self.progress_bar = ttk.Progressbar(prog_wrap, style="Gold.Horizontal.TProgressbar", mode="determinate", maximum=100)
        self.progress_bar.pack(fill="x")
        tk.Label(prog_wrap, textvariable=self.kpi_msg, bg=BG_DARK, fg=FG_MUTED, font=("Segoe UI", 8), anchor="w").pack(fill="x", pady=(2, 0))

        # 4. 3-Tab Live Inspector
        nb = ttk.Notebook(self.root)
        nb.pack(fill="both", expand=True, padx=12, pady=(4, 10))

        # Tab 1: Live Console Log
        tab_log = tk.Frame(nb, bg=BG_DARK)
        nb.add(tab_log, text="  Live Training Console  ")
        log_scroll = tk.Scrollbar(tab_log)
        log_scroll.pack(side="right", fill="y")
        self.log_text = tk.Text(
            tab_log,
            bg="#0C0F14",
            fg="#E2E8F0",
            font=("Consolas", 9),
            relief="flat",
            wrap="word",
            yscrollcommand=log_scroll.set,
            state="disabled",
            padx=10,
            pady=8,
        )
        self.log_text.pack(fill="both", expand=True)
        log_scroll.config(command=self.log_text.yview)

        # Tab 2: Top-30 Picked Staples (Pick Density)
        tab_staples = tk.Frame(nb, bg=BG_DARK)
        nb.add(tab_staples, text="  Top-30 Picked Staples (Pick Density)  ")
        st_cols = ("rank", "cid", "name", "type", "mana", "models", "pick_pct", "copies", "played", "wr", "lift")
        self.staples_tree = ttk.Treeview(tab_staples, columns=st_cols, show="headings", style="Dark.Treeview")
        headers_st = {
            "rank": ("#", 40),
            "cid": ("ID", 55),
            "name": ("Card Name", 230),
            "type": ("Type", 90),
            "mana": ("Mana", 55),
            "models": ("Models /20", 85),
            "pick_pct": ("Pick %", 70),
            "copies": ("Copies", 65),
            "played": ("Played", 70),
            "wr": ("Play WR%", 80),
            "lift": ("Deck Lift", 85),
        }
        for c, (txt, w) in headers_st.items():
            self.staples_tree.heading(c, text=txt)
            self.staples_tree.column(c, width=w, anchor="center" if c != "name" else "w")
        st_sb = ttk.Scrollbar(tab_staples, orient="vertical", command=self.staples_tree.yview)
        self.staples_tree.configure(yscrollcommand=st_sb.set)
        self.staples_tree.pack(side="left", fill="both", expand=True)
        st_sb.pack(side="right", fill="y")

        # Tab 3: Top-20 Ablation Verdict
        tab_abl = tk.Frame(nb, bg=BG_DARK)
        nb.add(tab_abl, text="  Top-20 Ablation Verdict (Carry vs Passenger)  ")
        ab_cols = ("cid", "name", "type", "mana", "picked", "rep", "wr_with", "wr_without", "delta", "games", "verdict")
        self.ablation_tree = ttk.Treeview(tab_abl, columns=ab_cols, show="headings", style="Dark.Treeview")
        headers_ab = {
            "cid": ("ID", 50),
            "name": ("Card Name", 200),
            "type": ("Type", 80),
            "mana": ("Mana", 50),
            "picked": ("Picked /20", 75),
            "rep": ("Replacement Card", 180),
            "wr_with": ("WR With%", 78),
            "wr_without": ("WR Without%", 85),
            "delta": ("Delta pp", 75),
            "games": ("Games", 60),
            "verdict": ("Verdict", 160),
        }
        for c, (txt, w) in headers_ab.items():
            self.ablation_tree.heading(c, text=txt)
            self.ablation_tree.column(c, width=w, anchor="center" if c not in ("name", "rep") else "w")
        self.ablation_tree.tag_configure("BROKEN_CARRY", foreground="#F87171")
        self.ablation_tree.tag_configure("STRONG_STAPLE", foreground="#FBBF24")
        self.ablation_tree.tag_configure("PASSENGER_OR_REPLACABLE", foreground="#4ADE80")
        ab_sb = ttk.Scrollbar(tab_abl, orient="vertical", command=self.ablation_tree.yview)
        self.ablation_tree.configure(yscrollcommand=ab_sb.set)
        self.ablation_tree.pack(side="left", fill="both", expand=True)
        ab_sb.pack(side="right", fill="y")

    def _append_log(self, line: str) -> None:
        self.log_text.configure(state="normal")
        self.log_text.insert("end", line)
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def _set_running_ui(self, running: bool) -> None:
        self.is_running = running
        self.btn_start.configure(state="disabled" if running else "normal")
        self.btn_ablation.configure(state="disabled" if running else "normal")
        self.btn_reset.configure(state="disabled" if running else "normal")
        self.btn_stop.configure(state="normal" if running else "disabled")
        if running:
            self.kpi_status.set("RUNNING")

    def _build_cmd(self, ablation_only: bool = False) -> Optional[List[str]]:
        try:
            gens = max(1, int(self.gens_var.get().strip()))
            cands = max(1, int(self.cands_var.get().strip()))
            opps = max(2, int(self.opps_var.get().strip()))
            pairs = max(1, int(self.pairs_var.get().strip()))
            workers = max(0, int(self.workers_var.get().strip()))
            abl_k = max(1, int(self.ablation_k_var.get().strip()))
        except ValueError:
            messagebox.showerror("Invalid Input", "All numeric fields must be valid integers.")
            return None

        py_exe = _resolve_python_exe()
        cmd = [
            py_exe, "-u", "-m", "trainer.open_meta_league",
            "--generations", str(gens),
            "--candidates", str(cands),
            "--opponents", str(opps),
            "--pairs-per-opp", str(pairs),
            "--workers", str(workers),
            "--ablation-top-k", str(abl_k),
        ]
        if ablation_only:
            cmd.append("--ablation-only")
        else:
            if not self.run_ablation_var.get():
                cmd.append("--skip-ablation")
            if self.fresh_start_var.get():
                cmd.append("--fresh-start")
        return cmd

    def _launch_subprocess(self, cmd: List[str]) -> None:
        self._set_running_ui(True)
        self._append_log(f"\n[{time.strftime('%H:%M:%S')}] Launching: {' '.join(cmd)}\n")

        def _runner() -> None:
            env = os.environ.copy()
            env["PYTHONUTF8"] = "1"
            env["PYTHONUNBUFFERED"] = "1"
            env["OMP_NUM_THREADS"] = "1"
            env["MKL_NUM_THREADS"] = "1"
            env["OPENBLAS_NUM_THREADS"] = "1"
            creationflags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
            try:
                self.proc = subprocess.Popen(
                    cmd,
                    cwd=ROOT_DIR,
                    env=env,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    bufsize=1,
                    creationflags=creationflags,
                )
                assert self.proc.stdout is not None
                for line in self.proc.stdout:
                    self.log_queue.put(line)
                rc = self.proc.wait()
                self.log_queue.put(f"\n[{time.strftime('%H:%M:%S')}] Process exited with code {rc}.\n")
            except Exception as exc:
                self.log_queue.put(f"\n[ERROR] {exc}\n")
            finally:
                self.proc = None
                self.root.after(0, lambda: self._on_process_finished())

        threading.Thread(target=_runner, daemon=True).start()

    def _on_process_finished(self) -> None:
        self._set_running_ui(False)
        self.fresh_start_var.set(False)
        self._refresh_tables_and_kpis()

    def _on_start_league(self) -> None:
        if self.is_running:
            return
        if self.fresh_start_var.get():
            ok = messagebox.askyesno(
                "Confirm Fresh Random Start",
                "Fresh Random Start will re-initialize all 20 Open Meta decks (`open_01..open_20`) from scratch.\n\n"
                "(Your 42-Model League data is 100% untouched.)\n\nContinue?",
            )
            if not ok:
                return
        cmd = self._build_cmd(ablation_only=False)
        if cmd:
            self._launch_subprocess(cmd)

    def _on_run_ablation_only(self) -> None:
        if self.is_running:
            return
        cmd = self._build_cmd(ablation_only=True)
        if cmd:
            self._launch_subprocess(cmd)

    def _on_stop(self) -> None:
        if self.proc is not None:
            try:
                self._append_log(f"\n[{time.strftime('%H:%M:%S')}] Stopping Open Meta 20 worker process...\n")
                self.proc.terminate()
            except Exception:
                pass

    def _on_open_analytics(self) -> None:
        py_w = os.path.join(ROOT_DIR, "venv", "Scripts", "pythonw.exe")
        py_exe = py_w if os.path.isfile(py_w) else _resolve_python_exe()
        script = os.path.join(ROOT_DIR, "app", "Arena_Analytics.py")
        if os.path.isfile(script):
            subprocess.Popen([py_exe, script], cwd=ROOT_DIR)

    def _on_sync_to_pc2(self) -> None:
        if self.is_running:
            messagebox.showwarning("Training Active", "Please stop Open Meta 20 training before syncing to PC2 (Y:\\).")
            return
        remote_root = "Y:\\"
        if not os.path.isdir(os.path.join(remote_root, "engine")):
            messagebox.showerror(
                "PC2 (Y:\\) Not Connected",
                "Drive Y:\\ is not reachable right now.\n\n"
                "Please run 'Reconnect PC2 (Drive Y)' on your Desktop, then try again.",
            )
            return

        folders = ("logs_open_meta", "logs_open_meta_league", "saved_models_open_meta")
        existing = [f for f in folders if os.path.isdir(os.path.join(ROOT_DIR, f))]
        if not existing:
            messagebox.showinfo("Nothing to Sync", "No Open Meta 20 results found locally yet.")
            return

        local_st = _read_json_safe(self.state_path)
        remote_st = _read_json_safe(os.path.join(remote_root, "logs_open_meta_league", "open_meta_state.json"))
        local_gen = int(local_st.get("completed_gen", 0))
        remote_gen = int(remote_st.get("completed_gen", 0))

        ok = messagebox.askyesno(
            "Sync Open Meta 20 → PC2 (Y:\\)",
            f"Copy all Open Meta 20 results, SynergyNet, state, and 20 settled decks to PC2 (Y:\\)?\n\n"
            f"  • Local (PC1):  Gen {local_gen}\n"
            f"  • Remote (PC2): Gen {remote_gen}\n\n"
            "Folders synced:\n"
            "  • logs_open_meta/ (Analytics)\n"
            "  • logs_open_meta_league/ (Resume State, Reports, SynergyNet)\n"
            "  • saved_models_open_meta/ (20 Settled Decks)\n\n"
            "(PC2 Core 30, Meta-Breaker 10, and Master Fighter files are 100% untouched.)",
        )
        if not ok:
            return

        self.btn_sync_pc2.configure(state="disabled", text="⏳ Syncing to PC2...")
        self._append_log(f"\n[{time.strftime('%H:%M:%S')}] Syncing Open Meta 20 (Gen {local_gen}) → PC2 (Y:\\)...\n")

        def _worker() -> None:
            copied_files = 0
            copied_bytes = 0
            err_msg: Optional[str] = None
            try:
                for folder in existing:
                    src_dir = os.path.join(ROOT_DIR, folder)
                    dst_dir = os.path.join(remote_root, folder)
                    for dirpath, _, filenames in os.walk(src_dir):
                        rel_dir = os.path.relpath(dirpath, src_dir)
                        target_dir = dst_dir if rel_dir == "." else os.path.join(dst_dir, rel_dir)
                        os.makedirs(target_dir, exist_ok=True)
                        for fn in filenames:
                            src_f = os.path.join(dirpath, fn)
                            dst_f = os.path.join(target_dir, fn)
                            shutil.copy2(src_f, dst_f)
                            copied_files += 1
                            copied_bytes += os.path.getsize(src_f)
            except Exception as exc:
                err_msg = str(exc)

            def _done() -> None:
                self.btn_sync_pc2.configure(state="normal", text="📤 Sync Results → PC2 (Y:\\)")
                if err_msg:
                    self._append_log(f"[{time.strftime('%H:%M:%S')}] [ERROR] Sync to PC2 failed: {err_msg}\n")
                    messagebox.showerror("Sync Failed", f"Error syncing to PC2 (Y:\\):\n{err_msg}")
                else:
                    mb = copied_bytes / (1024.0 * 1024.0)
                    self._append_log(
                        f"[{time.strftime('%H:%M:%S')}] [OK] Synced {copied_files} files ({mb:.2f} MB, Gen {local_gen}) → PC2 (Y:\\)!\n"
                    )
                    messagebox.showinfo(
                        "Sync Complete",
                        f"Successfully synced Open Meta 20 (Gen {local_gen}) to PC2 (Y:\\)!\n\n"
                        f"  • Files copied: {copied_files}\n"
                        f"  • Total size: {mb:.2f} MB\n\n"
                        "You can now view Open Meta 20 in Arena_Analytics_PC2_Live or resume training directly on PC2.",
                    )

            self.root.after(0, _done)

        threading.Thread(target=_worker, daemon=True).start()

    def _on_wipe_open_meta(self) -> None:
        if self.is_running:
            return
        ok = messagebox.askyesno(
            "Wipe Isolated Open Meta 20 Data",
            "This will DELETE ONLY the isolated Open Meta 20 folders:\n"
            "  • logs_open_meta/\n"
            "  • logs_open_meta_league/\n"
            "  • saved_models_open_meta/\n\n"
            "Your 42-Model League (`logs_v3`, `saved_models_v3_decks`, `Gen20_Benchmark`) will NOT be touched.\n\n"
            "Proceed?",
        )
        if not ok:
            return
        for d in (self.logs_dir, self.league_logs_dir, self.saved_models_dir):
            if os.path.isdir(d):
                shutil.rmtree(d, ignore_errors=True)
        self._append_log(f"\n[{time.strftime('%H:%M:%S')}] Isolated Open Meta 20 folders wiped cleanly.\n")
        self._refresh_tables_and_kpis()

    def _refresh_tables_and_kpis(self) -> None:
        prog = _read_json_safe(self.live_progress_path)
        st = _read_json_safe(self.state_path)
        bal = _read_json_safe(self.balance_report_path)
        abl = _read_json_safe(self.ablation_report_path)

        cur_gen = int(prog.get("generation", st.get("completed_gen", 0)))
        tgt_gen = int(prog.get("target_generations", int(self.gens_var.get() or 15)))
        status_str = str(prog.get("status", "idle")).upper()
        if self.is_running and status_str in ("IDLE", "DONE"):
            status_str = "RUNNING"
        self.kpi_status.set(status_str)
        self.kpi_gen.set(f"{cur_gen} / {tgt_gen}")
        pct = min(100.0, 100.0 * cur_gen / max(1, tgt_gen))
        self.progress_bar["value"] = pct

        ov = bal.get("avg_pairwise_jaccard_pct", prog.get("avg_pairwise_jaccard_pct"))
        self.kpi_overlap.set(f"{float(ov):.2f}%" if ov is not None else "--")
        uniq = bal.get("unique_cards_used")
        self.kpi_unique.set(str(uniq) if uniq is not None else "--")
        exp_n = prog.get("exp_decks", 0)
        self.kpi_exp.set(str(exp_n))
        msg = prog.get("message") or "Ready — select parameters and click Start / Resume."
        self.kpi_msg.set(str(msg))

        # Populate Top-30 Staples table
        for item in self.staples_tree.get_children():
            self.staples_tree.delete(item)
        for idx, r in enumerate(bal.get("top_30_staples") or [], start=1):
            self.staples_tree.insert(
                "",
                "end",
                values=(
                    idx,
                    r.get("card_id", ""),
                    r.get("name", ""),
                    r.get("type", ""),
                    r.get("mana", ""),
                    f"{r.get('models_picking', 0)}/20",
                    f"{r.get('pick_pct', 0.0):.1f}%",
                    r.get("total_copies", 0),
                    r.get("played", 0),
                    f"{r.get('play_wr_pct', 0.0):.1f}%",
                    f"{float(r.get('deck_adjusted_lift_pp', 0.0)):+.2f}",
                ),
            )

        # Populate Top-20 Ablation Verdict table
        for item in self.ablation_tree.get_children():
            self.ablation_tree.delete(item)
        for r in abl.get("cards") or []:
            verdict = str(r.get("verdict", ""))
            self.ablation_tree.insert(
                "",
                "end",
                values=(
                    r.get("card_id", ""),
                    r.get("card_name", ""),
                    r.get("card_type", ""),
                    r.get("mana", ""),
                    f"{r.get('models_picking', 0)}/20",
                    f"#{r.get('replacement_id', '')} {r.get('replacement_name', '')}",
                    f"{r.get('wr_with_pct', 0.0):.1f}%",
                    f"{r.get('wr_without_pct', 0.0):.1f}%",
                    f"{float(r.get('delta_pp', 0.0)):+.2f}",
                    r.get("matched_games_per_side", 0),
                    verdict,
                ),
                tags=(verdict,),
            )

    def _poll_loop(self) -> None:
        drained = 0
        while drained < 80:
            try:
                line = self.log_queue.get_nowait()
                self._append_log(line)
                drained += 1
            except queue.Empty:
                break
        if self.is_running or drained > 0:
            self._refresh_tables_and_kpis()
        self.root.after(1000, self._poll_loop)

    def _on_close(self) -> None:
        if self.is_running and self.proc is not None:
            if not messagebox.askyesno("Quit?", "Open Meta 20 training is still running. Stop it and close?"):
                return
            try:
                self.proc.terminate()
            except Exception:
                pass
        self.root.destroy()


def main() -> None:
    root = tk.Tk()
    OpenMeta20TrainerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
