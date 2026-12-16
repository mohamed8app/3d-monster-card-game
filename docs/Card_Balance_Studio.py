#!/usr/bin/env python3
"""
Card Balance Studio — Direct Game Engine Reader (Read-Only)
Reads card stats & 10 Tribes x 8 Visual Sub-Factions directly from:
d:\\deck game\\Arena_Lab_V2\\data\\cards_v2_2270.json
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

TRIBES_ORDER = [
    ("Beasts",     "الوحوش",         "الوحوش (Beasts)"),
    ("Insects",    "الحشرات",        "الحشرات (Insects)"),
    ("Warriors",   "المحاربون",      "المحاربون (Warriors)"),
    ("Giants",     "العمالقة",       "العمالقة (Giants)"),
    ("Mages",      "السحرة",         "السحرة (Mages)"),
    ("Demons",     "الشياطين",       "الشياطين (Demons)"),
    ("Abyssals",   "كائنات الهاوية", "كائنات الهاوية (Abyssals)"),
    ("Undead",     "الموتى الأحياء", "الموتى الأحياء (Undead)"),
    ("Hybrids",    "الهجائن",        "الهجائن (Hybrids)"),
    ("Celestials", "السماويون",      "السماويون (Celestials)"),
]

PLAYSTYLES_ORDER = [
    ("Alpha",     "ألفا"),
    ("Sparta",    "سبارتا"),
    ("Pyro",      "بايرو"),
    ("Viper",     "فايبر"),
    ("Bastion",   "باستيون"),
    ("Mirage",    "ميراج"),
    ("Hive",      "هايف"),
    ("Reaper",    "ريبر"),
    ("Tactician", "تكتيكي"),
    ("Arcane",    "أركين"),
]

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


def load_tribe_subfactions() -> dict[str, list[tuple[str, str]]]:
    """Loads the 8 visual sub-factions per Tribe directly from cards_v2_2270.json."""
    res: dict[str, list[tuple[str, str]]] = {t[0]: [(f"فصيلة {i}", f"Sub {i}") for i in range(1, 9)] for t in TRIBES_ORDER}
    if not os.path.isfile(ENGINE_CARDS_JSON):
        return res
    try:
        with open(ENGINE_CARDS_JSON, "r", encoding="utf-8") as f:
            raw = json.load(f)
        cards = raw.get("cards", []) if isinstance(raw, dict) else raw
        by_tribe: dict[str, dict[str, tuple[int, str]]] = {t[0]: {} for t in TRIBES_ORDER}
        for c in cards:
            if c.get("type") != "monster" or c.get("is_barrier", False) or c.get("id", 0) > 1470:
                continue
            tr = c.get("tribe_name", "")
            vf_en = str(c.get("visual_family") or c.get("sub_faction") or "").strip()
            vf_ar = str(c.get("visual_family_ar") or vf_en).strip()
            vf_id = int(c.get("visual_family_id") or 0)
            if tr in by_tribe and vf_en and vf_en not in by_tribe[tr]:
                by_tribe[tr][vf_en] = (vf_id, vf_ar)
        for t_key, _t_ar, _sheet in TRIBES_ORDER:
            items = sorted(by_tribe[t_key].items(), key=lambda kv: (kv[1][0], kv[0]))
            subs = []
            for vf_en, (_vf_id, vf_ar) in items:
                short_ar = vf_ar.split(" و")[0].strip() if len(vf_ar) > 22 else vf_ar
                if len(short_ar) > 20:
                    short_ar = short_ar[:19] + "…"
                subs.append((short_ar or vf_en[:18], vf_en))
            if subs:
                res[t_key] = subs
    except Exception:
        pass
    return res


class CardBalanceStudioApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Deck of Veils — فحص توازن محرك اللعبة")
        self.root.geometry("1260x860")
        self.root.configure(bg=BG_DARK)

        self._code_path = os.path.abspath(__file__)
        self._code_mtime = os.path.getmtime(self._code_path) if os.path.isfile(self._code_path) else 0.0

        self.subfactions_map = load_tribe_subfactions()
        self.active_elem_idx: int = 0
        self.tab_buttons: list[tk.Button] = []
        self.elem_frames: dict[str, tk.Frame] = {}
        self.elem_ok_map: dict[str, bool] = {e: True for e in ELEMENTS_ORDER}
        self.elem_boxes: dict[str, dict] = {}
        self.barrier_boxes: dict[str, dict] = {}
        self.tier_boxes: dict[str, dict[int, dict]] = {}
        self.role_boxes: dict[str, dict[str, dict]] = {}
        self.ab_boxes: dict[str, dict] = {}
        self.playstyle_boxes: dict[str, dict[str, dict]] = {}
        self.tribe_boxes: dict[str, dict[str, dict]] = {}
        self.sub_boxes: dict[str, dict[str, list[dict]]] = {}

        self._build_ui()
        self.refresh_from_engine()
        self._restore_tab_from_args()
        self.select_tab(self.active_elem_idx)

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

        self.content_area = tk.Frame(self.root, bg=BG_DARK)
        self.content_area.pack(fill=tk.BOTH, expand=True, padx=12, pady=(4, 10))

        for elem in ELEMENTS_ORDER:
            outer = tk.Frame(self.content_area, bg=BG_DARK)

            # Scrollable canvas inside each Element tab so all 10 Tribe rows fit smoothly
            canvas = tk.Canvas(outer, bg=BG_DARK, highlightthickness=0, bd=0)
            vsb = tk.Scrollbar(outer, orient="vertical", command=canvas.yview)
            tab = tk.Frame(canvas, bg=BG_DARK)
            tab.bind("<Configure>", lambda _e, cv=canvas: cv.configure(scrollregion=cv.bbox("all")))
            win_id = canvas.create_window((0, 0), window=tab, anchor="ne")
            canvas.bind("<Configure>", lambda e, cv=canvas, wid=win_id: cv.coords(wid, e.width, 0))
            canvas.configure(yscrollcommand=vsb.set)
            canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
            vsb.pack(side=tk.RIGHT, fill=tk.Y)

            def on_mousewheel(evt, cv=canvas):
                cv.yview_scroll(int(-1 * (evt.delta / 120)), "units")
            canvas.bind("<MouseWheel>", on_mousewheel)

            def make_box(parent_row, title_txt: str, w: int = 108, h: int = 98, with_sub: bool = False, is_tribe: bool = False) -> dict:
                box = tk.Frame(
                    parent_row,
                    width=w,
                    height=h,
                    bg=OK_BG,
                    highlightbackground=GOLD if is_tribe else OK_FG,
                    highlightthickness=2 if is_tribe else 1,
                    padx=5,
                    pady=5,
                )
                box.pack(side=tk.RIGHT, padx=3)
                box.pack_propagate(False)

                lbl_std = tk.Label(box, text="0", bg=OK_BG, fg=GOLD, font=("Segoe UI", 8, "bold"))
                lbl_std.place(x=4, y=2)

                lbl_title = tk.Label(box, text=title_txt, bg=OK_BG, fg="#F8FAFC" if is_tribe else "#E2E8F0", font=("Segoe UI", 8, "bold"))
                lbl_title.pack(pady=(12, 1))
                lbl_std.lift()

                lbl_count = tk.Label(box, text="0", bg=OK_BG, fg=OK_FG, font=("Segoe UI", 12, "bold"))
                lbl_count.pack()

                lbl_sub = None
                if with_sub:
                    lbl_sub = tk.Label(box, text="منهم 0 درع", bg=OK_BG, fg="#CBD5E1", font=("Segoe UI", 8, "bold"))
                    lbl_sub.pack()

                lbl_badge = tk.Label(
                    box, text="OK", bg=BADGE_OK_BG, fg=OK_FG,
                    font=("Segoe UI", 7, "bold"), padx=6, pady=1,
                )
                lbl_badge.pack(side=tk.BOTTOM, pady=(1, 1))
                res = {"box": box, "std": lbl_std, "title": lbl_title, "count": lbl_count, "badge": lbl_badge, "is_tribe": is_tribe}
                if lbl_sub is not None:
                    res["sub"] = lbl_sub
                return res

            # Row 1: Monsters + Barriers + 7 Tiers
            row_all = tk.Frame(tab, bg=BG_DARK)
            row_all.pack(anchor="ne", padx=(0, 6), pady=(6, 6))
            self.elem_boxes[elem] = make_box(row_all, "عدد الوحوش")
            self.barrier_boxes[elem] = make_box(row_all, "عدد الحواجز")
            self.tier_boxes[elem] = {t: make_box(row_all, f"تاير {t}", with_sub=True) for t in range(1, 8)}

            # Row 2: 5 Roles
            row_roles = tk.Frame(tab, bg=BG_DARK)
            row_roles.pack(anchor="ne", padx=(0, 6), pady=(0, 10))
            role_defs = [
                ("Attacker", "مهاجم"),
                ("Defender", "مدافع"),
                ("Assassin", "مغتال"),
                ("Support", "دعم"),
                ("Disruptor", "معطّل"),
            ]
            self.role_boxes[elem] = {r_key: make_box(row_roles, r_ar) for r_key, r_ar in role_defs}
            self.ab_boxes[elem] = make_box(row_roles, "خيار A/B", with_sub=True)

            # Row 3: 10 Playstyles
            row_playstyles = tk.Frame(tab, bg=BG_DARK)
            row_playstyles.pack(anchor="ne", padx=(0, 6), pady=(0, 10))
            self.playstyle_boxes[elem] = {p_key: make_box(row_playstyles, p_ar, with_sub=True) for p_key, p_ar in PLAYSTYLES_ORDER}

            # Rows 4..13: 10 Tribes (each stacked vertically on the right, with its 8 Sub-Faction boxes to its left!)
            self.tribe_boxes[elem] = {}
            self.sub_boxes[elem] = {}
            for t_key, t_ar, _sheet in TRIBES_ORDER:
                t_row = tk.Frame(tab, bg=BG_DARK)
                t_row.pack(anchor="ne", padx=(0, 6), pady=3)
                self.tribe_boxes[elem][t_key] = make_box(t_row, t_ar, w=118, h=86, is_tribe=True)
                self.sub_boxes[elem][t_key] = [
                    make_box(t_row, sub_ar, w=114, h=86)
                    for sub_ar, _sub_en in self.subfactions_map[t_key]
                ]

            self.elem_frames[elem] = outer

    def select_tab(self, idx: int) -> None:
        if idx < 0 or idx >= len(ELEMENTS_ORDER):
            idx = 0
        self.active_elem_idx = idx
        for fr in self.elem_frames.values():
            fr.pack_forget()
        self.elem_frames[ELEMENTS_ORDER[idx]].pack(fill=tk.BOTH, expand=True)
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

        mon_counts = Counter()
        bar_counts = Counter()
        mon_tier_counts: dict[str, Counter] = {e: Counter() for e in ELEMENTS_ORDER}
        bar_tier_counts: dict[str, Counter] = {e: Counter() for e in ELEMENTS_ORDER}
        role_counts: dict[str, Counter] = {e: Counter() for e in ELEMENTS_ORDER}
        ab_tot_counts = Counter()
        ab_bar_counts = Counter()
        playstyle_counts: dict[str, Counter] = {e: Counter() for e in ELEMENTS_ORDER}
        global_playstyle_counts = Counter()
        tribe_counts: dict[str, Counter] = {e: Counter() for e in ELEMENTS_ORDER}
        sub_counts: dict[str, dict[str, Counter]] = {e: {t[0]: Counter() for t in TRIBES_ORDER} for e in ELEMENTS_ORDER}

        for c in cards:
            if c.get("type") != "monster" or int(c.get("id", 0)) > 1470:
                continue
            en = c.get("element_name", "")
            if en not in mon_tier_counts:
                continue
            t_num = int(c.get("tier", 0) or 0)
            has_ab = any("stance" in str(a.get("kind", "")).lower() for a in c.get("actives", []))
            if has_ab:
                ab_tot_counts[en] += 1
                if c.get("is_barrier"):
                    ab_bar_counts[en] += 1
            if c.get("is_barrier"):
                bar_counts[en] += 1
                bar_tier_counts[en][t_num] += 1
            else:
                mon_counts[en] += 1
                mon_tier_counts[en][t_num] += 1
                rn = c.get("role_name", "")
                if rn:
                    role_counts[en][rn] += 1
                pn = c.get("playstyle_name", "")
                if pn:
                    playstyle_counts[en][pn] += 1
                    global_playstyle_counts[pn] += 1
                tr = c.get("tribe_name", "")
                if tr in sub_counts[en]:
                    tribe_counts[en][tr] += 1
                    sf = c.get("visual_family") or c.get("sub_faction") or ""
                    if sf:
                        sub_counts[en][tr][str(sf).strip()] += 1

        def consensus(vals: list[int]) -> int:
            return Counter(vals).most_common(1)[0][0] if vals else 0

        std_mon = consensus([mon_counts[e] for e in ELEMENTS_ORDER])
        std_bar = consensus([bar_counts[e] for e in ELEMENTS_ORDER])
        std_tier_m = {t: consensus([mon_tier_counts[e][t] for e in ELEMENTS_ORDER]) for t in range(1, 8)}
        std_tier_b = {t: consensus([bar_tier_counts[e][t] for e in ELEMENTS_ORDER]) for t in range(1, 8)}

        role_keys = ("Attacker", "Defender", "Assassin", "Support", "Disruptor")
        std_role = {rk: consensus([role_counts[e][rk] for e in ELEMENTS_ORDER]) for rk in role_keys}
        std_ab_tot = consensus([ab_tot_counts[e] for e in ELEMENTS_ORDER])
        std_ab_bar = consensus([ab_bar_counts[e] for e in ELEMENTS_ORDER])
        std_global_style = consensus([global_playstyle_counts[pk] for pk, _ in PLAYSTYLES_ORDER])
        std_tribe = {t[0]: consensus([tribe_counts[e][t[0]] for e in ELEMENTS_ORDER]) for t in TRIBES_ORDER}

        def apply_box_state(w: dict, ok: bool, val_text: str, std_text: str, sub_text: str | None = None) -> None:
            bg = OK_BG if ok else FAIL_BG
            fg = OK_FG if ok else FAIL_FG
            bdg_bg = BADGE_OK_BG if ok else BADGE_FAIL_BG
            w["box"].config(bg=bg, highlightbackground=GOLD if (ok and w.get("is_tribe")) else fg)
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
                apply_box_state(self.tier_boxes[elem][t], t_ok, str(m_t + b_t), str(std_tot), f"منهم {b_t} درع")

            roles_ok = True
            for rk in role_keys:
                rv = role_counts[elem][rk]
                r_ok = (rv == std_role[rk]) and (std_role[rk] > 0)
                if not r_ok:
                    roles_ok = False
                apply_box_state(self.role_boxes[elem][rk], r_ok, str(rv), str(std_role[rk]))

            ab_t = ab_tot_counts[elem]
            ab_b = ab_bar_counts[elem]
            ab_ok = (ab_t == std_ab_tot) and (ab_b == std_ab_bar) and (std_ab_tot > 0)
            apply_box_state(self.ab_boxes[elem], ab_ok, str(ab_t), str(std_ab_tot), f"منهم {ab_b} درع")

            styles_ok = True
            for pk, _p_ar in PLAYSTYLES_ORDER:
                pv = playstyle_counts[elem][pk]
                gv = global_playstyle_counts[pk]
                p_ok = (gv == std_global_style) and (std_global_style > 0)
                if not p_ok:
                    styles_ok = False
                apply_box_state(self.playstyle_boxes[elem][pk], p_ok, str(pv), str(std_global_style), f"إجمالي {gv}")

            tribes_ok = True
            subs_ok = True
            for t_key, _t_ar, _sheet in TRIBES_ORDER:
                tv = tribe_counts[elem][t_key]
                tr_ok = (tv == std_tribe[t_key]) and (std_tribe[t_key] > 0)
                if not tr_ok:
                    tribes_ok = False
                apply_box_state(self.tribe_boxes[elem][t_key], tr_ok, str(tv), str(std_tribe[t_key]))

                for idx_s, (_sub_ar, sub_en) in enumerate(self.subfactions_map[t_key]):
                    sv = sub_counts[elem][t_key][sub_en]
                    s_ok = (sv == 1)
                    if not s_ok:
                        subs_ok = False
                    apply_box_state(self.sub_boxes[elem][t_key][idx_s], s_ok, str(sv), "1")

            self.elem_ok_map[elem] = m_ok and b_ok and tiers_ok and roles_ok and ab_ok and styles_ok and tribes_ok and subs_ok

        self._style_tab_buttons()


def main() -> None:
    root = tk.Tk()
    CardBalanceStudioApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
