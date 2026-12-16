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

SKILL_COMBOS_ORDER = [
    ((0, 0), "بدون قدرات"),
    ((1, 0), "1 باسف"),
    ((0, 1), "1 سكيل"),
    ((2, 0), "2 باسف"),
    ((0, 2), "2 سكيل"),
    ((1, 1), "1 باسف 1 سكيل"),
    ((2, 1), "2 باسف 1 سكيل"),
    ((1, 2), "1 باسف 2 سكيل"),
    ((2, 2), "2 باسف 2 سكيل"),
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
        self.elem_ok_map: dict[str, bool] = {e: True for e in ELEMENTS_ORDER}
        self.elem_snapshots: dict[str, dict] = {}
        self._offset_x: int = 0
        self._base_right: int = 1154

        self.elem_box: dict = {}
        self.barrier_box: dict = {}
        self.tier_boxes: dict[int, dict] = {}
        self.role_boxes: dict[str, dict] = {}
        self.ab_box: dict = {}
        self.evo_box: dict = {}
        self.playstyle_boxes: dict[str, dict] = {}
        self.skill_boxes: dict[tuple[int, int], dict] = {}
        self.tribe_boxes: dict[str, dict] = {}
        self.sub_boxes: dict[str, list[dict]] = {}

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

        outer = tk.Frame(self.root, bg=BG_DARK)
        outer.pack(fill=tk.BOTH, expand=True, padx=12, pady=(4, 10))

        self.canvas = tk.Canvas(outer, bg=BG_DARK, highlightthickness=0, bd=0)
        vsb = tk.Scrollbar(outer, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=vsb.set)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)

        self.root.bind_all("<MouseWheel>", lambda evt: self.canvas.yview_scroll(int(-1 * (evt.delta / 120)), "units"))

        cv = self.canvas
        gap = 6
        right_edge = self._base_right

        def draw_box(x2: int, y1: int, title_txt: str, w: int = 108, h: int = 96, with_sub: bool = False, is_tribe: bool = False) -> dict:
            x1 = x2 - w
            y2 = y1 + h
            cx = (x1 + x2) // 2
            rect = cv.create_rectangle(
                x1, y1, x2, y2,
                fill=OK_BG,
                outline=GOLD if is_tribe else OK_FG,
                width=2 if is_tribe else 1,
                tags=("box_item",),
            )
            std_id = cv.create_text(
                x1 + 6, y1 + 4,
                text="0", fill=GOLD, font=("Segoe UI", 8, "bold"),
                anchor="nw", tags=("box_item",),
            )
            title_id = cv.create_text(
                cx, y1 + 23,
                text=title_txt, fill="#F8FAFC" if is_tribe else "#E2E8F0",
                font=("Segoe UI", 8, "bold"), anchor="center", tags=("box_item",),
            )
            count_y = y1 + (44 if with_sub else 48)
            count_id = cv.create_text(
                cx, count_y,
                text="0", fill=OK_FG, font=("Segoe UI", 12, "bold"),
                anchor="center", tags=("box_item",),
            )
            sub_id = None
            if with_sub:
                sub_id = cv.create_text(
                    cx, y1 + 63,
                    text="", fill="#CBD5E1", font=("Segoe UI", 8, "bold"),
                    anchor="center", tags=("box_item",),
                )
            bw, bh = 36, 16
            by2 = y2 - 6
            by1 = by2 - bh
            badge_rect = cv.create_rectangle(
                cx - bw // 2, by1, cx + bw // 2, by2,
                fill=BADGE_OK_BG, outline="", tags=("box_item",),
            )
            badge_txt = cv.create_text(
                cx, (by1 + by2) // 2,
                text="OK", fill=OK_FG, font=("Segoe UI", 7, "bold"),
                anchor="center", tags=("box_item",),
            )
            return {
                "rect": rect,
                "std": std_id,
                "title": title_id,
                "count": count_id,
                "sub": sub_id,
                "badge_rect": badge_rect,
                "badge_txt": badge_txt,
                "is_tribe": is_tribe,
            }

        y = 8
        # Row 1: Monsters + Barriers + 7 Tiers
        x = right_edge
        self.elem_box = draw_box(x, y, "عدد الوحوش"); x -= (108 + gap)
        self.barrier_box = draw_box(x, y, "عدد الحواجز"); x -= (108 + gap)
        for t in range(1, 8):
            self.tier_boxes[t] = draw_box(x, y, f"تاير {t}", with_sub=True)
            x -= (108 + gap)
        y += 96 + 8

        # Row 2: 5 Roles + A/B + Evolving
        x = right_edge
        role_defs = [
            ("Attacker", "مهاجم"),
            ("Defender", "مدافع"),
            ("Assassin", "مغتال"),
            ("Support", "دعم"),
            ("Disruptor", "معطّل"),
        ]
        for r_key, r_ar in role_defs:
            self.role_boxes[r_key] = draw_box(x, y, r_ar)
            x -= (108 + gap)
        self.ab_box = draw_box(x, y, "خيار A/B", with_sub=True); x -= (108 + gap)
        self.evo_box = draw_box(x, y, "الوحوش المتطورة", with_sub=True)
        y += 96 + 10

        # Row 3: 10 Playstyles
        x = right_edge
        for p_key, p_ar in PLAYSTYLES_ORDER:
            self.playstyle_boxes[p_key] = draw_box(x, y, p_ar, with_sub=True)
            x -= (108 + gap)
        y += 96 + 10

        # Row 4: 9 Skill / Passive Combos
        x = right_edge
        for sk_key, sk_ar in SKILL_COMBOS_ORDER:
            self.skill_boxes[sk_key] = draw_box(x, y, sk_ar)
            x -= (108 + gap)
        y += 96 + 12

        # Rows 5..14: 10 Tribes + 8 Sub-Factions each
        for t_key, t_ar, _sheet in TRIBES_ORDER:
            x = right_edge
            self.tribe_boxes[t_key] = draw_box(x, y, t_ar, w=118, h=84, is_tribe=True)
            x -= (118 + gap)
            self.sub_boxes[t_key] = []
            for sub_ar, _sub_en in self.subfactions_map[t_key]:
                self.sub_boxes[t_key].append(draw_box(x, y, sub_ar, w=114, h=84))
                x -= (114 + gap)
            y += 84 + 6

        self._content_height = y + 10
        cv.configure(scrollregion=(0, 0, self._base_right + 12, self._content_height))

        def on_canvas_resize(evt) -> None:
            new_off = max(0, evt.width - 10 - self._base_right)
            dx = new_off - self._offset_x
            if dx:
                cv.move("box_item", dx, 0)
                self._offset_x = new_off
                cv.configure(scrollregion=(0, 0, max(evt.width, self._base_right + 12), self._content_height))

        cv.bind("<Configure>", on_canvas_resize)

    def _apply_box_state(self, w: dict, ok: bool, val_text: str, std_text: str, sub_text: str | None = None) -> None:
        cv = self.canvas
        bg = OK_BG if ok else FAIL_BG
        fg = OK_FG if ok else FAIL_FG
        bdg_bg = BADGE_OK_BG if ok else BADGE_FAIL_BG
        cv.itemconfig(w["rect"], fill=bg, outline=GOLD if (ok and w.get("is_tribe")) else fg)
        cv.itemconfig(w["std"], text=std_text, fill=GOLD if ok else FAIL_FG)
        cv.itemconfig(w["count"], text=val_text, fill=fg)
        if w["sub"] is not None and sub_text is not None:
            cv.itemconfig(w["sub"], text=sub_text)
        cv.itemconfig(w["badge_rect"], fill=bdg_bg)
        cv.itemconfig(w["badge_txt"], text="OK" if ok else "FAIL", fill=fg)

    def _render_active_element(self) -> None:
        elem = ELEMENTS_ORDER[self.active_elem_idx]
        snap = self.elem_snapshots.get(elem)
        if not snap:
            return
        self._apply_box_state(self.elem_box, *snap["mon"])
        self._apply_box_state(self.barrier_box, *snap["bar"])
        for t in range(1, 8):
            self._apply_box_state(self.tier_boxes[t], *snap["tiers"][t])
        for rk, args in snap["roles"].items():
            self._apply_box_state(self.role_boxes[rk], *args)
        self._apply_box_state(self.ab_box, *snap["ab"])
        self._apply_box_state(self.evo_box, *snap["evo"])
        for pk, args in snap["styles"].items():
            self._apply_box_state(self.playstyle_boxes[pk], *args)
        for sk, args in snap["skills"].items():
            self._apply_box_state(self.skill_boxes[sk], *args)
        for t_key, _t_ar, _sheet in TRIBES_ORDER:
            self._apply_box_state(self.tribe_boxes[t_key], *snap["tribes"][t_key])
            for idx_s, args in enumerate(snap["subs"][t_key]):
                self._apply_box_state(self.sub_boxes[t_key][idx_s], *args)

    def select_tab(self, idx: int) -> None:
        if idx < 0 or idx >= len(ELEMENTS_ORDER):
            idx = 0
        self.active_elem_idx = idx
        self._render_active_element()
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
        evo_counts = Counter()
        evo_tiers: dict[str, set[int]] = {e: set() for e in ELEMENTS_ORDER}
        playstyle_counts: dict[str, Counter] = {e: Counter() for e in ELEMENTS_ORDER}
        global_playstyle_counts = Counter()
        skill_counts: dict[str, Counter] = {e: Counter() for e in ELEMENTS_ORDER}
        tribe_counts: dict[str, Counter] = {e: Counter() for e in ELEMENTS_ORDER}
        sub_counts: dict[str, dict[str, Counter]] = {e: {t[0]: Counter() for t in TRIBES_ORDER} for e in ELEMENTS_ORDER}

        for c in cards:
            if c.get("type") != "monster":
                continue
            en = c.get("element_name", "")
            if en not in mon_tier_counts:
                continue
            t_num = int(c.get("tier", 0) or 0)
            if c.get("is_evolving") or int(c.get("id", 0)) > 1470:
                evo_counts[en] += 1
                if t_num > 0:
                    evo_tiers[en].add(t_num)
                continue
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
                p_cnt = int(c.get("p_cnt", len(c.get("passives", []))) or 0)
                a_cnt = int(c.get("a_cnt", len(c.get("actives", []))) or 0)
                skill_counts[en][(p_cnt, a_cnt)] += 1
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
        std_evo = consensus([evo_counts[e] for e in ELEMENTS_ORDER])
        std_elem_style = (std_mon // len(PLAYSTYLES_ORDER)) if std_mon > 0 else 8
        std_skill = {sk_key: consensus([skill_counts[e][sk_key] for e in ELEMENTS_ORDER]) for sk_key, _ in SKILL_COMBOS_ORDER}
        std_tribe = {t[0]: consensus([tribe_counts[e][t[0]] for e in ELEMENTS_ORDER]) for t in TRIBES_ORDER}

        self.elem_snapshots.clear()

        for elem in ELEMENTS_ORDER:
            mn = mon_counts[elem]
            bn = bar_counts[elem]
            m_ok = (mn == std_mon) and (std_mon > 0)
            b_ok = (bn == std_bar) and (std_bar > 0)

            tiers_snap: dict[int, tuple] = {}
            tiers_ok = True
            for t in range(1, 8):
                m_t = mon_tier_counts[elem][t]
                b_t = bar_tier_counts[elem][t]
                std_tot = std_tier_m[t] + std_tier_b[t]
                t_ok = (m_t == std_tier_m[t]) and (b_t == std_tier_b[t]) and (std_tot > 0)
                if not t_ok:
                    tiers_ok = False
                tiers_snap[t] = (t_ok, str(m_t + b_t), str(std_tot), f"منهم {b_t} درع")

            roles_snap: dict[str, tuple] = {}
            roles_ok = True
            for rk in role_keys:
                rv = role_counts[elem][rk]
                r_ok = (rv == std_role[rk]) and (std_role[rk] > 0)
                if not r_ok:
                    roles_ok = False
                roles_snap[rk] = (r_ok, str(rv), str(std_role[rk]))

            ab_t = ab_tot_counts[elem]
            ab_b = ab_bar_counts[elem]
            ab_ok = (ab_t == std_ab_tot) and (ab_b == std_ab_bar) and (std_ab_tot > 0)

            ev = evo_counts[elem]
            evo_ok = (ev == std_evo) and (std_evo > 0)
            tiers_str = "/".join(str(t) for t in sorted(evo_tiers[elem])) if evo_tiers[elem] else "-"

            styles_snap: dict[str, tuple] = {}
            styles_ok = True
            for pk, _p_ar in PLAYSTYLES_ORDER:
                pv = playstyle_counts[elem][pk]
                gv = global_playstyle_counts[pk]
                p_ok = (pv == std_elem_style) and (std_elem_style > 0)
                if not p_ok:
                    styles_ok = False
                styles_snap[pk] = (p_ok, str(pv), str(std_elem_style), f"إجمالي {gv}")

            skills_snap: dict[tuple[int, int], tuple] = {}
            skills_ok = True
            for sk_key, _sk_ar in SKILL_COMBOS_ORDER:
                sv = skill_counts[elem][sk_key]
                s_std = std_skill[sk_key]
                sk_ok = (sv == s_std) and (s_std > 0)
                if not sk_ok:
                    skills_ok = False
                skills_snap[sk_key] = (sk_ok, str(sv), str(s_std))

            tribes_snap: dict[str, tuple] = {}
            subs_snap: dict[str, list[tuple]] = {}
            tribes_ok = True
            subs_ok = True
            for t_key, _t_ar, _sheet in TRIBES_ORDER:
                tv = tribe_counts[elem][t_key]
                tr_ok = (tv == std_tribe[t_key]) and (std_tribe[t_key] > 0)
                if not tr_ok:
                    tribes_ok = False
                tribes_snap[t_key] = (tr_ok, str(tv), str(std_tribe[t_key]))

                sub_list = []
                for _sub_ar, sub_en in self.subfactions_map[t_key]:
                    sv = sub_counts[elem][t_key][sub_en]
                    s_ok = (sv == 1)
                    if not s_ok:
                        subs_ok = False
                    sub_list.append((s_ok, str(sv), "1"))
                subs_snap[t_key] = sub_list

            self.elem_snapshots[elem] = {
                "mon": (m_ok, str(mn), str(std_mon)),
                "bar": (b_ok, str(bn), str(std_bar)),
                "tiers": tiers_snap,
                "roles": roles_snap,
                "ab": (ab_ok, str(ab_t), str(std_ab_tot), f"منهم {ab_b} درع"),
                "evo": (evo_ok, str(ev), str(std_evo), f"تاير {tiers_str}"),
                "styles": styles_snap,
                "skills": skills_snap,
                "tribes": tribes_snap,
                "subs": subs_snap,
            }
            self.elem_ok_map[elem] = m_ok and b_ok and tiers_ok and roles_ok and ab_ok and evo_ok and styles_ok and skills_ok and tribes_ok and subs_ok

        self._render_active_element()
        self._style_tab_buttons()


def main() -> None:
    root = tk.Tk()
    CardBalanceStudioApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
