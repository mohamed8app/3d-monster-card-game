#!/usr/bin/env python3
"""
Card Balance Studio — Direct Game Engine Reader (Read-Only)
Reads directly from: d:\\deck game\\Arena_Lab_V2\\data\\cards_v2_2270.json
"""
import datetime
import json
import os
import py_compile
import subprocess
import sys
import tkinter as tk
from collections import Counter
from tkinter import ttk

ROOT = r"d:\deck game"
DOCS_DIR = os.path.join(ROOT, "Docs")
ENGINE_CARDS_JSON = os.path.join(ROOT, "Arena_Lab_V2", "data", "cards_v2_2270.json")

ELEMENTS_ORDER = ["Fire", "Water", "Earth", "Air", "Electric", "Ice", "Nature", "Light", "Dark", "Desert"]

BG_DARK = "#0B101B"
BG_PANEL = "#131B2E"
BORDER_SUBTLE = "#26334D"
GOLD = "#FBBF24"
OK_BG = "#092E26"
OK_FG = "#34D399"
BADGE_OK_BG = "#064E3B"
FAIL_BG = "#3B1014"
FAIL_FG = "#FCA5A5"
BADGE_FAIL_BG = "#7F1D1D"


class CardBalanceStudioApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Deck of Veils — فحص توازن محرك اللعبة")
        self.root.geometry("920x420")
        self.root.configure(bg=BG_DARK)

        self._code_path = os.path.abspath(__file__)
        self._code_mtime = os.path.getmtime(self._code_path) if os.path.isfile(self._code_path) else 0.0
        self.elem_boxes: dict[str, dict] = {}
        self.barrier_boxes: dict[str, dict] = {}

        self._setup_styles()
        self._build_ui()
        self.refresh_from_engine()
        self._restore_tab_from_args()

    def _setup_styles(self) -> None:
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TNotebook", background=BG_DARK, borderwidth=0, tabmargins=[4, 6, 4, 0])
        style.configure(
            "TNotebook.Tab",
            background="#162036",
            foreground="#94A3B8",
            padding=(12, 7),
            font=("Segoe UI", 9, "bold"),
            borderwidth=0,
        )
        style.map(
            "TNotebook.Tab",
            background=[("selected", "#2563EB"), ("active", "#1E293B")],
            foreground=[("selected", "#FFFFFF"), ("active", "#F8FAFC")],
        )

    def _build_ui(self) -> None:
        hdr = tk.Frame(self.root, bg=BG_PANEL, height=52, highlightbackground=BORDER_SUBTLE, highlightthickness=1)
        hdr.pack(fill=tk.X, padx=10, pady=(10, 6))
        hdr.pack_propagate(False)

        tk.Label(
            hdr, text="فحص محرك اللعبة (cards_v2_2270.json)",
            bg=BG_PANEL, fg=GOLD, font=("Segoe UI", 11, "bold"),
        ).pack(side=tk.LEFT, padx=14)

        self.status_lbl = tk.Label(hdr, text="", bg=BG_PANEL, fg="#94A3B8", font=("Segoe UI", 9))
        self.status_lbl.pack(side=tk.LEFT, padx=8)

        self.refresh_btn = tk.Button(
            hdr, text="🔄 تحديث", command=self.on_refresh_click,
            bg="#2563EB", fg="white", font=("Segoe UI", 10, "bold"), relief=tk.FLAT, padx=14, pady=5, cursor="hand2",
        )
        self.refresh_btn.pack(side=tk.RIGHT, padx=12)

        self.nb = ttk.Notebook(self.root)
        self.nb.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

        for elem in ELEMENTS_ORDER:
            tab = tk.Frame(self.nb, bg=BG_DARK)
            self.nb.add(tab, text=elem)

            boxes_row = tk.Frame(tab, bg=BG_DARK)
            boxes_row.pack(anchor="ne", padx=20, pady=20)

            def make_small_box(parent_row, title_txt):
                box = tk.Frame(parent_row, bg=OK_BG, highlightbackground=OK_FG, highlightthickness=2, padx=18, pady=14)
                box.pack(side=tk.RIGHT, padx=(12, 0))

                lbl_title = tk.Label(box, text=title_txt, bg=OK_BG, fg="#E2E8F0", font=("Segoe UI", 11, "bold"))
                lbl_title.pack(anchor="e")

                row = tk.Frame(box, bg=OK_BG)
                row.pack(fill=tk.X, pady=(8, 0))

                lbl_badge = tk.Label(row, text="OK", bg=BADGE_OK_BG, fg=OK_FG, font=("Segoe UI", 10, "bold"), padx=10, pady=3)
                lbl_badge.pack(side=tk.LEFT, padx=(0, 14))

                lbl_count = tk.Label(row, text="0 / 0", bg=OK_BG, fg=OK_FG, font=("Segoe UI", 13, "bold"))
                lbl_count.pack(side=tk.RIGHT)
                return {"box": box, "row": row, "title": lbl_title, "badge": lbl_badge, "count": lbl_count}

            self.elem_boxes[elem] = make_small_box(boxes_row, "عدد الوحوش")
            self.barrier_boxes[elem] = make_small_box(boxes_row, "عدد الحواجز")

    def _restore_tab_from_args(self) -> None:
        if "--tab" in sys.argv:
            try:
                idx = int(sys.argv[sys.argv.index("--tab") + 1])
                if 0 <= idx < self.nb.index("end"):
                    self.nb.select(idx)
            except Exception:
                pass

    def on_refresh_click(self) -> None:
        try:
            if os.path.isfile(self._code_path) and os.path.getmtime(self._code_path) > self._code_mtime + 0.05:
                py_compile.compile(self._code_path, doraise=True)
                cur_tab = self.nb.index(self.nb.select())
                launcher = os.path.join(DOCS_DIR, "Card_Balance_Studio.pyw")
                target = launcher if os.path.isfile(launcher) else self._code_path
                subprocess.Popen([sys.executable, target, "--tab", str(cur_tab)])
                self.root.destroy()
                return
        except Exception:
            pass

        self.refresh_from_engine()
        now_s = datetime.datetime.now().strftime("%H:%M:%S")
        self.status_lbl.config(text=f"آخر تحديث: {now_s}")
        self.refresh_btn.config(text="✅ تم", bg="#16A34A")
        self.root.after(1200, lambda: self.refresh_btn.config(text="🔄 تحديث", bg="#2563EB"))

    def refresh_from_engine(self) -> None:
        raw = json.load(open(ENGINE_CARDS_JSON, "r", encoding="utf-8"))
        cards = raw["cards"] if isinstance(raw, dict) and "cards" in raw else raw

        mon_counts = Counter(
            c.get("element_name", "")
            for c in cards
            if c.get("type") == "monster" and not c.get("is_barrier") and int(c.get("id", 0)) <= 1470
        )
        bar_counts = Counter(
            c.get("element_name", "")
            for c in cards
            if c.get("type") == "monster" and c.get("is_barrier")
        )
        mon_vals = {mon_counts[e] for e in ELEMENTS_ORDER}
        bar_vals = {bar_counts[e] for e in ELEMENTS_ORDER}
        all_mons_equal = (len(mon_vals) == 1) and (next(iter(mon_vals)) > 0)
        all_bars_equal = (len(bar_vals) == 1) and (next(iter(bar_vals)) > 0)

        def apply_box_state(w: dict, ok: bool, val_text: str) -> None:
            bg = OK_BG if ok else FAIL_BG
            fg = OK_FG if ok else FAIL_FG
            bdg_bg = BADGE_OK_BG if ok else BADGE_FAIL_BG
            w["box"].config(bg=bg, highlightbackground=fg)
            w["row"].config(bg=bg)
            w["title"].config(bg=bg)
            w["count"].config(bg=bg, fg=fg, text=val_text)
            w["badge"].config(bg=bdg_bg, fg=fg, text="OK" if ok else "FAIL")

        for idx, elem in enumerate(ELEMENTS_ORDER):
            mn = mon_counts[elem]
            bn = bar_counts[elem]

            apply_box_state(self.elem_boxes[elem], all_mons_equal, str(mn))
            apply_box_state(self.barrier_boxes[elem], all_bars_equal, str(bn))

            self.nb.tab(idx, text=f"{elem} {'✅' if (all_mons_equal and all_bars_equal) else '❌'}")


def main() -> None:
    root = tk.Tk()
    CardBalanceStudioApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
