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
        self.root.geometry("1120x340")
        self.root.configure(bg=BG_DARK)

        self._code_path = os.path.abspath(__file__)
        self._code_mtime = os.path.getmtime(self._code_path) if os.path.isfile(self._code_path) else 0.0

        self.active_elem_idx: int = 0
        self.tab_buttons: list[tk.Button] = []
        self.elem_frames: dict[str, tk.Frame] = {}
        self.elem_ok_map: dict[str, bool] = {e: True for e in ELEMENTS_ORDER}
        self.elem_boxes: dict[str, dict] = {}
        self.barrier_boxes: dict[str, dict] = {}
        self.tier_boxes: dict[str, dict[int, dict]] = {}
        self.role_boxes: dict[str, dict[str, dict]] = {}

        self._build_ui()
        self.refresh_from_engine()
        self._restore_tab_from_args()
        self.select_tab(self.active_elem_idx)

    def _build_ui(self) -> None:
        # Top Header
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

        # Custom Element Tab Bar (so each tab title turns Green + OK when balanced, Red + FAIL when unbalanced!)
        tab_bar = tk.Frame(self.root, bg=BG_DARK)
        tab_bar.pack(fill=tk.X, padx=12, pady=(2, 4))

        for idx, elem in enumerate(ELEMENTS_ORDER):
            btn = tk.Button(
                tab_bar,
                text=f"{elem} OK",
                command=lambda i=idx: self.select_tab(i),
                bg=OK_BG,
                fg=OK_FG,
                activebackground=BADGE_OK_BG,
                activeforeground="#FFFFFF",
                font=("Segoe UI", 9, "bold"),
                relief=tk.FLAT,
                bd=0,
                padx=8,
                pady=7,
                cursor="hand2",
            )
            btn.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=2)
            self.tab_buttons.append(btn)

        # Content Container
        self.content_area = tk.Frame(self.root, bg=BG_DARK)
        self.content_area.pack(fill=tk.BOTH, expand=True, padx=12, pady=(4, 12))

        for elem in ELEMENTS_ORDER:
            tab = tk.Frame(self.content_area, bg=BG_DARK)

            # Row 1: All 9 boxes with unified fixed compact size (108x102), snug to their content
            row_all = tk.Frame(tab, bg=BG_DARK)
            row_all.pack(anchor="ne", pady=(8, 8))

            def make_box(parent_row, title_txt: str, with_sub: bool = False) -> dict:
                box = tk.Frame(
                    parent_row,
                    width=108,
                    height=102,
                    bg=OK_BG,
                    highlightbackground=OK_FG,
                    highlightthickness=1,
                    padx=6,
                    pady=6,
                )
                box.pack(side=tk.RIGHT, padx=4)
                box.pack_propagate(False)

                lbl_std = tk.Label(box, text="0", bg=OK_BG, fg=GOLD, font=("Segoe UI", 8, "bold"))
                lbl_std.place(x=4, y=2)

                lbl_title = tk.Label(box, text=title_txt, bg=OK_BG, fg="#E2E8F0", font=("Segoe UI", 9, "bold"))
                lbl_title.pack(pady=(1, 2))

                lbl_count = tk.Label(box, text="0", bg=OK_BG, fg=OK_FG, font=("Segoe UI", 13, "bold"))
                lbl_count.pack()

                lbl_sub = None
                if with_sub:
                    lbl_sub = tk.Label(box, text="منهم 0 درع", bg=OK_BG, fg="#CBD5E1", font=("Segoe UI", 8, "bold"))
                    lbl_sub.pack()

                lbl_badge = tk.Label(
                    box, text="OK", bg=BADGE_OK_BG, fg=OK_FG,
                    font=("Segoe UI", 7, "bold"), padx=7, pady=1,
                )
                lbl_badge.pack(side=tk.BOTTOM, pady=(2, 1))
                res = {"box": box, "std": lbl_std, "title": lbl_title, "count": lbl_count, "badge": lbl_badge}
                if lbl_sub is not None:
                    res["sub"] = lbl_sub
                return res

            self.elem_boxes[elem] = make_box(row_all, "عدد الوحوش")
            self.barrier_boxes[elem] = make_box(row_all, "عدد الحواجز")
            self.tier_boxes[elem] = {t: make_box(row_all, f"تاير {t}", with_sub=True) for t in range(1, 8)}

            # Row 2: 5 Role boxes with the exact same unified size (108x102)
            row_roles = tk.Frame(tab, bg=BG_DARK)
            row_roles.pack(anchor="ne", pady=(0, 8))

            role_defs = [
                ("Attacker", "مهاجم"),
                ("Defender", "مدافع"),
                ("Assassin", "مغتال"),
                ("Support", "دعم"),
                ("Disruptor", "معطّل"),
            ]
            self.role_boxes[elem] = {r_key: make_box(row_roles, r_ar) for r_key, r_ar in role_defs}

            self.elem_frames[elem] = tab

    def select_tab(self, idx: int) -> None:
        if idx < 0 or idx >= len(ELEMENTS_ORDER):
            idx = 0
        self.active_elem_idx = idx
        for e, fr in self.elem_frames.items():
            fr.pack_forget()
        active_elem = ELEMENTS_ORDER[idx]
        self.elem_frames[active_elem].pack(fill=tk.BOTH, expand=True)
        self._style_tab_buttons()

    def _style_tab_buttons(self) -> None:
        for idx, elem in enumerate(ELEMENTS_ORDER):
            ok = self.elem_ok_map[elem]
            is_sel = (idx == self.active_elem_idx)
            btn = self.tab_buttons[idx]
            if ok:
                bg = "#0E4A3D" if is_sel else OK_BG
                fg = "#6EE7B7" if is_sel else OK_FG
                lbl = f"{elem} OK"
            else:
                bg = "#611920" if is_sel else FAIL_BG
                fg = "#FECACA" if is_sel else FAIL_FG
                lbl = f"{elem} FAIL"
            btn.config(
                text=lbl,
                bg=bg,
                fg=fg,
                highlightthickness=2 if is_sel else 1,
                highlightbackground=GOLD if is_sel else (OK_FG if ok else FAIL_FG),
            )

    def _restore_tab_from_args(self) -> None:
        if "--tab" in sys.argv:
            try:
                idx = int(sys.argv[sys.argv.index("--tab") + 1])
                if 0 <= idx < len(ELEMENTS_ORDER):
                    self.active_elem_idx = idx
            except Exception:
                pass

    def on_refresh_click(self) -> None:
        try:
            if os.path.isfile(self._code_path) and os.path.getmtime(self._code_path) > self._code_mtime + 0.05:
                py_compile.compile(self._code_path, doraise=True)
                launcher = os.path.join(DOCS_DIR, "Card_Balance_Studio.pyw")
                target = launcher if os.path.isfile(launcher) else self._code_path
                subprocess.Popen([sys.executable, target, "--tab", str(self.active_elem_idx)])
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
        mon_tier_counts: dict[str, Counter] = {e: Counter() for e in ELEMENTS_ORDER}
        bar_tier_counts: dict[str, Counter] = {e: Counter() for e in ELEMENTS_ORDER}
        role_counts: dict[str, Counter] = {e: Counter() for e in ELEMENTS_ORDER}
        for c in cards:
            if c.get("type") == "monster" and int(c.get("id", 0)) <= 1470:
                en = c.get("element_name", "")
                if en in mon_tier_counts:
                    t_num = int(c.get("tier", 0) or 0)
                    if c.get("is_barrier"):
                        bar_tier_counts[en][t_num] += 1
                    else:
                        mon_tier_counts[en][t_num] += 1
                        rn = c.get("role_name", "")
                        if rn:
                            role_counts[en][rn] += 1

        # Compute standard (consensus/mode) value across the 10 Elements for each metric
        def consensus(vals: list[int]) -> int:
            return Counter(vals).most_common(1)[0][0] if vals else 0

        std_mon = consensus([mon_counts[e] for e in ELEMENTS_ORDER])
        std_bar = consensus([bar_counts[e] for e in ELEMENTS_ORDER])
        std_tier_m = {t: consensus([mon_tier_counts[e][t] for e in ELEMENTS_ORDER]) for t in range(1, 8)}
        std_tier_b = {t: consensus([bar_tier_counts[e][t] for e in ELEMENTS_ORDER]) for t in range(1, 8)}

        role_keys = ("Attacker", "Defender", "Assassin", "Support", "Disruptor")
        std_role = {rk: consensus([role_counts[e][rk] for e in ELEMENTS_ORDER]) for rk in role_keys}

        def apply_box_state(w: dict, ok: bool, val_text: str, std_text: str, sub_text: str | None = None) -> None:
            bg = OK_BG if ok else FAIL_BG
            fg = OK_FG if ok else FAIL_FG
            bdg_bg = BADGE_OK_BG if ok else BADGE_FAIL_BG
            w["box"].config(bg=bg, highlightbackground=fg)
            w["std"].config(bg=bg, fg=GOLD if ok else FAIL_FG, text=std_text)
            w["title"].config(bg=bg)
            w["count"].config(bg=bg, fg=fg, text=val_text)
            if "sub" in w and sub_text is not None:
                w["sub"].config(bg=bg, text=sub_text)
            w["badge"].config(bg=bdg_bg, fg=fg, text="OK" if ok else "FAIL")

        for elem in ELEMENTS_ORDER:
            mn = mon_counts[elem]
            bn = bar_counts[elem]
            m_ok = (mn == std_mon) and (std_mon > 0)
            b_ok = (bn == std_bar) and (std_bar > 0)

            apply_box_state(self.elem_boxes[elem], m_ok, str(mn), str(std_mon))
            apply_box_state(self.barrier_boxes[elem], b_ok, str(bn), str(std_bar))

            tiers_ok = True
            for t in range(1, 8):
                m_t = mon_tier_counts[elem][t]
                b_t = bar_tier_counts[elem][t]
                std_tot = std_tier_m[t] + std_tier_b[t]
                t_ok = (m_t == std_tier_m[t]) and (b_t == std_tier_b[t]) and (std_tot > 0)
                if not t_ok:
                    tiers_ok = False
                apply_box_state(self.tier_boxes[elem][t], t_ok, str(m_t + b_t), f"{std_tot}", f"منهم {b_t} درع")

            roles_ok = True
            for rk in role_keys:
                rv = role_counts[elem][rk]
                r_ok = (rv == std_role[rk]) and (std_role[rk] > 0)
                if not r_ok:
                    roles_ok = False
                apply_box_state(self.role_boxes[elem][rk], r_ok, str(rv), str(std_role[rk]))

            self.elem_ok_map[elem] = m_ok and b_ok and tiers_ok and roles_ok

        self._style_tab_buttons()


def main() -> None:
    root = tk.Tk()
    CardBalanceStudioApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
