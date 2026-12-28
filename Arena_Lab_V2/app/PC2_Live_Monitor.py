# -*- coding: utf-8 -*-
"""
Arena Lab — PC #2 Live Master Fighter Session Log & Progress Monitor (Read-Only).
Reads live status, progress bar, and cycle-by-cycle session log directly from Y:\
without ever writing to or locking any PC #2 training files.
"""

from __future__ import annotations

import glob
import json
import os
import sys
import time
import tkinter as tk
from tkinter import ttk

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

BG_DARK = "#0F131A"
BG_PANEL = "#181E29"
BG_INPUT = "#222A38"
FG_TEXT = "#EAEFF7"
FG_MUTED = "#94A3B8"
ACCENT_GREEN = "#10B981"
ACCENT_CYAN = "#06B6D4"
ACCENT_GOLD = "#F59E0B"
ACCENT_RED = "#EF4444"

PC2_ROOT = r"Y:\\"


def _read_json_safe(path: str) -> dict:
    try:
        if os.path.isfile(path):
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                return data
    except Exception:
        pass
    return {}


class PC2LiveMonitorApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Deck of Veils — PC #2 Master Fighter Live Monitor")
        self.root.geometry("1120x740")
        self.root.minsize(920, 600)
        self.root.configure(bg=BG_DARK)

        self._last_log_sig: tuple[str, int, int] = ("", 0, 0)

        self.conn_var = tk.StringVar(value="Connecting to PC #2 (Y:\\)...")
        self.summary_var = tk.StringVar(value="Waiting for trainer_state.json...")
        self.ruler_var = tk.StringVar(value="Benchmarks: --")
        self.prog_title_var = tk.StringVar(value="Idle / Waiting for live_progress.json...")
        self.prog_pct_var = tk.StringVar(value="0.0%")
        self.prog_stats_var = tk.StringVar(value="")
        self.updated_var = tk.StringVar(value="")

        self._setup_styles()
        self._build_ui()
        self._poll()

    def _setup_styles(self) -> None:
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure(
            "LiveGreen.Horizontal.TProgressbar",
            troughcolor=BG_INPUT,
            background=ACCENT_GREEN,
            borderwidth=0,
            thickness=20,
        )

    def _build_ui(self) -> None:
        # Header
        hdr = tk.Frame(self.root, bg=BG_PANEL, padx=16, pady=12)
        hdr.pack(fill="x", padx=12, pady=(12, 6))

        left = tk.Frame(hdr, bg=BG_PANEL)
        left.pack(side="left", fill="x", expand=True)
        tk.Label(
            left, text="PC #2 — MASTER FIGHTER LIVE MONITOR",
            bg=BG_PANEL, fg=FG_TEXT, font=("Segoe UI", 13, "bold"),
        ).pack(anchor="w")
        tk.Label(
            left, textvariable=self.summary_var,
            bg=BG_PANEL, fg="#4ADE80", font=("Consolas", 10, "bold"),
        ).pack(anchor="w", pady=(4, 0))
        tk.Label(
            left, textvariable=self.ruler_var,
            bg=BG_PANEL, fg="#38BDF8", font=("Consolas", 9, "bold"),
        ).pack(anchor="w", pady=(2, 0))

        right = tk.Frame(hdr, bg=BG_PANEL)
        right.pack(side="right")
        self.conn_lbl = tk.Label(
            right, textvariable=self.conn_var,
            bg=BG_INPUT, fg=ACCENT_GOLD, font=("Segoe UI", 9, "bold"), padx=10, pady=6,
        )
        self.conn_lbl.pack(anchor="e")
        tk.Label(
            right, textvariable=self.updated_var,
            bg=BG_PANEL, fg=FG_MUTED, font=("Consolas", 8),
        ).pack(anchor="e", pady=(4, 0))

        # Live Progress Bar
        pbox = tk.Frame(self.root, bg=BG_PANEL, padx=16, pady=10)
        pbox.pack(fill="x", padx=12, pady=(0, 6))
        prow = tk.Frame(pbox, bg=BG_PANEL)
        prow.pack(fill="x")
        tk.Label(
            prow, textvariable=self.prog_title_var,
            bg=BG_PANEL, fg=FG_TEXT, font=("Consolas", 10, "bold"), anchor="w",
        ).pack(side="left", fill="x", expand=True)
        tk.Label(
            prow, textvariable=self.prog_pct_var,
            bg=BG_PANEL, fg=ACCENT_GREEN, font=("Consolas", 11, "bold"), width=7, anchor="e",
        ).pack(side="right")
        self.progress = ttk.Progressbar(pbox, style="LiveGreen.Horizontal.TProgressbar", mode="determinate", maximum=100)
        self.progress.pack(fill="x", pady=(4, 4))
        tk.Label(
            pbox, textvariable=self.prog_stats_var,
            bg=BG_PANEL, fg=ACCENT_GOLD, font=("Consolas", 9), anchor="w",
        ).pack(fill="x")

        # Live Session Log Feed
        lbox = tk.Frame(self.root, bg=BG_PANEL, padx=12, pady=10)
        lbox.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        ltop = tk.Frame(lbox, bg=BG_PANEL)
        ltop.pack(fill="x", pady=(0, 6))
        tk.Label(
            ltop, text="LIVE CYCLE SESSION LOG (Auto-Refresh every 2s — Read-Only)",
            bg=BG_PANEL, fg=FG_MUTED, font=("Segoe UI", 9, "bold"),
        ).pack(side="left")
        tk.Button(
            ltop, text="Refresh Now", command=self._force_refresh,
            bg=BG_INPUT, fg=FG_TEXT, relief="flat", font=("Segoe UI", 8, "bold"), padx=10, pady=3, cursor="hand2",
        ).pack(side="right")

        self.log_text = tk.Text(
            lbox, bg="#0B0E14", fg="#D8E1EE", font=("Consolas", 9),
            relief="flat", state="disabled", wrap="none",
        )
        sb_y = ttk.Scrollbar(lbox, orient="vertical", command=self.log_text.yview)
        sb_x = ttk.Scrollbar(lbox, orient="horizontal", command=self.log_text.xview)
        self.log_text.configure(yscrollcommand=sb_y.set, xscrollcommand=sb_x.set)
        sb_y.pack(side="right", fill="y")
        sb_x.pack(side="bottom", fill="x")
        self.log_text.pack(side="left", fill="both", expand=True)

        self.log_text.tag_configure("promoted", foreground="#4ADE80", font=("Consolas", 9, "bold"))
        self.log_text.tag_configure("close", foreground="#FBBF24")
        self.log_text.tag_configure("rollback", foreground="#F87171")
        self.log_text.tag_configure("normal", foreground="#CBD5E1")
        self.log_text.tag_configure("header", foreground="#38BDF8", font=("Consolas", 9, "bold"))

    def _force_refresh(self) -> None:
        self._last_log_sig = ("", 0, 0)
        self._refresh_once()

    def _latest_cycles_file(self) -> str:
        runs_dir = os.path.join(PC2_ROOT, "logs", "v3_master", "runs")
        cands = glob.glob(os.path.join(runs_dir, "*", "cycles.jsonl"))
        if not cands:
            return ""
        cands.sort(key=lambda p: os.path.getmtime(p), reverse=True)
        return cands[0]

    def _refresh_once(self) -> None:
        if not os.path.isdir(os.path.join(PC2_ROOT, "engine")):
            self.conn_var.set("PC #2 (Y:\\): OFFLINE")
            self.conn_lbl.configure(fg=ACCENT_RED)
            self.updated_var.set(f"Checked: {time.strftime('%H:%M:%S')}")
            return

        self.conn_var.set("PC #2 (Y:\\): ONLINE")
        self.conn_lbl.configure(fg=ACCENT_GREEN)
        self.updated_var.set(f"Updated: {time.strftime('%H:%M:%S')}")

        # 1. Trainer state
        st = _read_json_safe(os.path.join(PC2_ROOT, "benchmarks", "master_fighter_v3", "trainer_state.json"))
        lad_dir = os.path.join(PC2_ROOT, "benchmarks", "difficulty_ladder")
        lad_cnt = sum(1 for fn in os.listdir(lad_dir) if fn.startswith("tier") and fn.endswith(".pt")) if os.path.isdir(lad_dir) else 0
        if st:
            cyc = int(st.get("cycle", 0))
            prom = int(st.get("promotions", 0))
            rej = int(st.get("rejections", 0))
            games = int(st.get("total_games", 0))
            camp = int(st.get("challenger_streak", 0))
            grad = "GRADUATED (APEX)" if st.get("graduated") else "TRAINING"
            self.summary_var.set(
                f"Cycle {cyc}  |  Promotions: {prom}  |  Rejections: {rej}  |  Camp: {camp}/15  |  Games: {games:,}  |  Ladder: {lad_cnt}/6  |  {grad}"
            )
            rm = st.get("last_ruler_metrics") or {}
            r_rand = (rm.get("vs_random") or {}).get("wr_pct", "--")
            r_heur = (rm.get("vs_heuristic") or {}).get("wr_pct", "--")
            r_1ply = (rm.get("vs_oneply") or {}).get("wr_pct", "--")
            r_1lb = (rm.get("vs_oneply") or {}).get("ci95_1s_lo_pct", "--")
            fn_s = (st.get("funnel_summary") or {}).get("stage6_pct", "--")
            self.ruler_var.set(
                f"vs Random: {r_rand}%  |  vs Heuristic: {r_heur}%  |  vs 1-Ply: {r_1ply}% (LB: {r_1lb}%)  |  Stage-6 Card Mastery: {fn_s}%"
            )

        # 2. Live progress
        lp = _read_json_safe(os.path.join(PC2_ROOT, "logs", "v3_master", "live_progress.json"))
        if lp:
            pct = float(lp.get("pct", 0.0))
            self.prog_title_var.set(str(lp.get("title", "Running...")))
            self.prog_pct_var.set(f"{pct:.1f}%")
            self.progress["value"] = max(0.0, min(100.0, pct))
            upd = str(lp.get("updated_at", ""))
            self.prog_stats_var.set(f"{lp.get('stats', '')}   |   PC2 Time: {upd}")

        # 3. Cycle Session Log
        cf = self._latest_cycles_file()
        if cf and os.path.isfile(cf):
            st_f = os.stat(cf)
            sig = (cf, int(st_f.st_size), int(st_f.st_mtime))
            if sig != self._last_log_sig:
                self._last_log_sig = sig
                run_name = os.path.basename(os.path.dirname(cf))
                rows = []
                with open(cf, "rb") as f:
                    for raw_b in f.read().splitlines():
                        try:
                            rows.append(json.loads(raw_b.decode("utf-8")))
                        except Exception:
                            pass
                self.log_text.configure(state="normal")
                self.log_text.delete("1.0", "end")
                self.log_text.insert("end", f"=== Active Run: {run_name} ({len(rows)} cycles) ===\n", "header")
                for s in rows[-120:]:
                    pr = s.get("promotion") or {}
                    camp_s = str(pr.get("camp_status", ""))
                    promoted = bool(pr.get("promoted", False))
                    p_wr = float(pr.get("wr_pct", 0.0))
                    p_lb = float(pr.get("ci95_1s_lo_pct", 0.0))
                    det = s.get("champion_deterministic_wr", 0.0)
                    sto = s.get("champion_stochastic_wr", 0.0)
                    pfsp = s.get("rollout_wr_pfsp", 0.0)
                    rul = s.get("rollout_wr_rulers", 0.0)
                    nh = s.get("normalized_entropy", 0.0)
                    clip = s.get("clip_fraction", 0.0)
                    ev = s.get("explained_variance", 0.0)
                    dt = s.get("elapsed_sec", 0.0)
                    line = (
                        f"Cycle {int(s.get('cycle', 0)):>3d} | {camp_s:<18s} | "
                        f"Promo={p_wr:5.2f}% (LB={p_lb:5.2f}%) | "
                        f"Det={det:5.1f}% Sto={sto:5.1f}% PFSP={pfsp:5.1f}% Rul={rul:5.1f}% | "
                        f"NormH={nh:.3f} Clip={clip:.3f} EV={ev:.2f} | {dt:.0f}s\n"
                    )
                    tag = "promoted" if promoted else ("rollback" if "ROLLBACK" in camp_s else ("close" if p_wr >= 50.0 else "normal"))
                    self.log_text.insert("end", line, tag)
                self.log_text.see("end")
                self.log_text.configure(state="disabled")

    def _poll(self) -> None:
        try:
            self._refresh_once()
        except Exception:
            pass
        self.root.after(2000, self._poll)


def main() -> None:
    root = tk.Tk()
    PC2LiveMonitorApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
