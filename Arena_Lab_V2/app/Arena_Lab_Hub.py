# -*- coding: utf-8 -*-
"""
Arena Lab V3 — Unified Direct Python Launcher Hub (Tkinter GUI, 100% English).
Double-click this .py file directly in Windows File Explorer:
  - Launches Arena_Trainer.py (V3 Master Fighter + Frozen-Master 42-Deck League)
  - Launches Arena_Analytics.py (V3 13-Pillar Analytics + Master/Ladder Dashboard)
  - Syncs latest V3 code to PC #2 over LAN safely (never overwrites PC #2 checkpoints)
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import messagebox

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for _p in (ROOT_DIR, os.path.join(ROOT_DIR, "app"), os.path.join(ROOT_DIR, "tabs")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from engine.venv_bootstrap import ensure_venv, find_venv_python

ensure_venv(__file__, require_torch=False)

BG_DARK = "#12151C"
BG_PANEL = "#1B202B"
BG_INPUT = "#252C3A"
FG_TEXT = "#EAEFF7"
FG_MUTED = "#98A4B8"
ACCENT_BLUE = "#3B82F6"
ACCENT_GREEN = "#10B981"
ACCENT_GOLD = "#F59E0B"
ACCENT_PURPLE = "#8B5CF6"
ACCENT_RED = "#EF4444"
ACCENT_TEAL = "#14B8A6"


def _read_json(path: str) -> dict:
    try:
        if os.path.isfile(path):
            with open(path, "r", encoding="utf-8") as f:
                d = json.load(f)
            if isinstance(d, dict):
                return d
    except Exception:
        pass
    return {}


class ArenaLabHubApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Arena Lab V3 — Main Control Hub")
        self.root.geometry("660x545")
        self.root.resizable(False, False)
        self.root.configure(bg=BG_DARK)

        self.status_var = tk.StringVar(value="Loading Arena Lab V3 status...")
        self.pc2_var = tk.StringVar(value="PC #2 Share: Checking...")
        self.sync_var = tk.StringVar(value="Ready.")

        self._build_ui()
        self._refresh_status()

    def _build_ui(self) -> None:
        hdr = tk.Frame(self.root, bg=BG_PANEL, padx=20, pady=16)
        hdr.pack(fill="x", padx=14, pady=(14, 8))
        tk.Label(
            hdr, text="ARENA LAB V3 — CONTROL HUB",
            bg=BG_PANEL, fg=FG_TEXT, font=("Segoe UI", 16, "bold"),
        ).pack(anchor="w")
        tk.Label(
            hdr, text="Master Fighter V3 (123 Actions) | Core 30 | Open Meta 20 | Meta-Breaker 10",
            bg=BG_PANEL, fg=FG_MUTED, font=("Segoe UI", 9),
        ).pack(anchor="w", pady=(2, 8))
        tk.Label(
            hdr, textvariable=self.status_var,
            bg=BG_INPUT, fg=FG_TEXT, font=("Consolas", 9), padx=10, pady=5, anchor="w",
        ).pack(fill="x")
        tk.Label(
            hdr, textvariable=self.pc2_var,
            bg=BG_PANEL, fg=ACCENT_GOLD, font=("Segoe UI", 9, "bold"), anchor="w",
        ).pack(fill="x", pady=(6, 0))

        body = tk.Frame(self.root, bg=BG_DARK, padx=14, pady=6)
        body.pack(fill="x")

        tk.Button(
            body,
            text="OPEN V3 TRAINER  (Master Fighter V3 • Core 30 League • Unity Export)",
            command=self._launch_trainer,
            bg=ACCENT_GREEN, fg="#0B1215", activebackground="#059669",
            font=("Segoe UI", 10, "bold"), relief="flat", pady=12, cursor="hand2",
        ).pack(fill="x", pady=(4, 7))

        league_row = tk.Frame(body, bg=BG_DARK)
        league_row.pack(fill="x", pady=(0, 7))
        tk.Button(
            league_row,
            text="OPEN META 20 LEAGUE",
            command=self._launch_open_meta,
            bg=ACCENT_TEAL, fg="#0B1215", activebackground="#0D9488",
            font=("Segoe UI", 10, "bold"), relief="flat", pady=11, cursor="hand2",
        ).pack(side="left", fill="x", expand=True, padx=(0, 4))
        tk.Button(
            league_row,
            text="META-BREAKER 10 LEAGUE (Red-Team)",
            command=self._launch_meta_breaker,
            bg=ACCENT_RED, fg="#FFFFFF", activebackground="#DC2626",
            font=("Segoe UI", 10, "bold"), relief="flat", pady=11, cursor="hand2",
        ).pack(side="right", fill="x", expand=True, padx=(4, 0))

        tk.Button(
            body,
            text="OPEN V3 ANALYTICS & BALANCE VIEWER  (24 Tabs • All 3 Leagues • Equation Audit)",
            command=self._launch_analytics,
            bg=ACCENT_BLUE, fg="#FFFFFF", activebackground="#2563EB",
            font=("Segoe UI", 10, "bold"), relief="flat", pady=12, cursor="hand2",
        ).pack(fill="x", pady=(0, 8))

        sync_box = tk.Frame(self.root, bg=BG_PANEL, padx=16, pady=12)
        sync_box.pack(fill="x", padx=14, pady=6)
        row1 = tk.Frame(sync_box, bg=BG_PANEL)
        row1.pack(fill="x")
        tk.Label(
            row1, text="Dual-PC LAN Sync (Safe — Protects Checkpoints):",
            bg=BG_PANEL, fg=FG_TEXT, font=("Segoe UI", 9, "bold"),
        ).pack(side="left")
        self.btn_sync = tk.Button(
            row1, text="Sync Code -> PC #2 (Y:\\)", command=self._sync_lan,
            bg=ACCENT_PURPLE, fg="#FFFFFF", activebackground="#7C3AED",
            font=("Segoe UI", 9, "bold"), relief="flat", padx=12, pady=5, cursor="hand2",
        )
        self.btn_sync.pack(side="right")
        tk.Label(
            sync_box, textvariable=self.sync_var, bg=BG_PANEL, fg=FG_MUTED,
            font=("Segoe UI", 8), anchor="w",
        ).pack(fill="x", pady=(6, 0))

        foot = tk.Frame(self.root, bg=BG_DARK, padx=14, pady=4)
        foot.pack(fill="x")
        tk.Button(
            foot, text="Refresh Status", command=self._refresh_status,
            bg=BG_INPUT, fg=FG_TEXT, relief="flat", font=("Segoe UI", 9), padx=10, pady=4, cursor="hand2",
        ).pack(side="left")
        tk.Label(
            foot, text=f"Python: {os.path.basename(sys.executable)}",
            bg=BG_DARK, fg=FG_MUTED, font=("Consolas", 8),
        ).pack(side="right")

    def _python_exe(self) -> str:
        return find_venv_python(ROOT_DIR, prefer_windowless=True) or sys.executable

    def _launch_trainer(self) -> None:
        subprocess.Popen([self._python_exe(), os.path.join(ROOT_DIR, "app", "Arena_Trainer.py")], cwd=ROOT_DIR)
        self.sync_var.set("Launched Arena_Trainer (Master Fighter V3 + Core 30)")

    def _launch_open_meta(self) -> None:
        subprocess.Popen([self._python_exe(), os.path.join(ROOT_DIR, "app", "Open_Meta_20_Trainer.py")], cwd=ROOT_DIR)
        self.sync_var.set("Launched Open_Meta_20_Trainer (Open Meta 20 League)")

    def _launch_meta_breaker(self) -> None:
        bat = os.path.join(ROOT_DIR, "scripts", "batch", "Start_Meta_Breaker_10_League.bat")
        if os.path.isfile(bat):
            subprocess.Popen(["cmd", "/c", "start", "", bat], cwd=ROOT_DIR)
            self.sync_var.set("Launched Meta-Breaker 10 Red-Team League")
        else:
            messagebox.showerror("Missing Launcher", f"Not found: {bat}")

    def _launch_analytics(self) -> None:
        args = [self._python_exe(), os.path.join(ROOT_DIR, "app", "Arena_Analytics.py")]
        if os.path.isdir(r"Y:\engine") or os.path.isdir(r"Y:\benchmarks"):
            args.extend(["--remote", r"Y:\\", "--auto-refresh"])
        subprocess.Popen(args, cwd=ROOT_DIR)
        self.sync_var.set("Launched Arena_Analytics (24 Tabs)")

    def _refresh_status(self) -> None:
        pc2_ok = os.path.isdir(r"Y:\engine") or os.path.isdir(r"Y:\benchmarks")
        base = r"Y:\\" if pc2_ok else ROOT_DIR
        tstate = _read_json(os.path.join(base, "benchmarks", "master_fighter_v3", "trainer_state.json"))
        bal = _read_json(os.path.join(base, "logs", "v3_deck_league", "balance_report_v3.json"))
        cyc = int(tstate.get("cycle", 0))
        prom = int(tstate.get("promotions", 0))
        gen = int(bal.get("generation", 0))
        settled = int(bal.get("settled_count", 0))
        where = "PC #2 (Y:\\)" if pc2_ok else "Local"
        self.status_var.set(f"[{where}] Master V3: Cycle {cyc} (Promoted {prom}) | Core 30: Gen {gen} ({settled}/30 Settled)")
        self.pc2_var.set("PC #2 LAN Share (Y:\\): CONNECTED" if pc2_ok else "PC #2 LAN Share (Y:\\): Not Connected (Local Mode)")

    def _sync_lan(self) -> None:
        sync_bat = os.path.join(ROOT_DIR, "LAN_Setup", "4_Sync_Code_To_PC2.bat")
        if not os.path.isfile(sync_bat):
            messagebox.showerror("Missing Script", f"Not found: {sync_bat}")
            return
        self.btn_sync.configure(state="disabled")
        self.sync_var.set("Syncing latest V3 code to PC #2...")

        def _worker() -> None:
            proc = subprocess.run(
                ["cmd", "/c", sync_bat],
                cwd=ROOT_DIR,
                capture_output=True,
                text=True,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            ok = proc.returncode == 0
            msg = "Code synced safely to PC #2 (checkpoints preserved)." if ok else (proc.stderr or proc.stdout)
            self.root.after(0, lambda: (self.btn_sync.configure(state="normal"), self.sync_var.set(msg), self._refresh_status()))

        threading.Thread(target=_worker, daemon=True).start()


def main() -> None:
    root = tk.Tk()
    ArenaLabHubApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
