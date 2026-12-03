# -*- coding: utf-8 -*-
"""
Windowless launcher for Arena Lab V3 Live PC #2 Analytics Viewer.
Auto-heals Drive Y: silently if needed, then opens Arena_Analytics.py
directly on Tab #18 (V3 Master & Ladder) connected read-only to PC #2 (Y:\).
"""

from __future__ import annotations

import os
import subprocess
import sys
import tkinter as tk
from tkinter import messagebox

ROOT_DIR = os.path.abspath(os.path.dirname(__file__))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)


def _ensure_y_drive() -> None:
    if os.path.isdir(r"Y:\benchmarks") or os.path.isdir(r"Y:\logs"):
        return
    heal_bat = os.path.join(ROOT_DIR, "LAN_Setup", "3_Connect_MainPC_To_PC2.bat")
    if os.path.isfile(heal_bat):
        try:
            subprocess.run(
                ["cmd", "/c", heal_bat, "--silent"],
                cwd=ROOT_DIR,
                timeout=12,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except Exception:
            pass


def main() -> None:
    try:
        _ensure_y_drive()
        import Arena_Analytics

        remote_arg = r"Y:\\" if (os.path.isdir(r"Y:\benchmarks") or os.path.isdir(r"Y:\logs")) else None
        root = tk.Tk()
        Arena_Analytics.ArenaAnalyticsApp(
            root,
            cli_remote=remote_arg,
            cli_auto_refresh=True,
            cli_tab="v3",
        )
        root.mainloop()
    except Exception as exc:
        try:
            r = tk.Tk()
            r.withdraw()
            messagebox.showerror("Arena Lab V3 PC #2 Analytics Error", f"{type(exc).__name__}: {exc}")
            r.destroy()
        except Exception:
            pass
        raise


if __name__ == "__main__":
    main()
