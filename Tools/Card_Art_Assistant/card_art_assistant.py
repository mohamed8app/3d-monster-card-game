# -*- coding: utf-8 -*-
r"""
Card Art Assistant — Deck Game (Unity-Synced Missing Scanner + Auto-Prompt + Auto-Install)

Features:
1. Scans Unity's StreamingAssets\CardsArt\{Monsters,Spells,Covenants,Leaders} directly
   to determine which cards in IDs 1..600 are genuinely missing right now.
2. Loads prompts from d:\deck game\docs\Master_Missing_Prompts_1_600.xlsx (or any selected .xlsx),
   automatically filters to missing cards in Unity, and copies the active prompt to clipboard automatically.
3. Watches Windows Downloads continuously in the background.
4. When any image finishes downloading in Downloads, it automatically:
   - Routes Monsters -> CardsArt\Monsters\{ID}.jpg
   - Routes Covenants -> CardsArt\Covenants\{ID}.jpg
   - Routes Leaders -> CardsArt\Leaders\{ID}.png
   - Routes Spells -> automatically converts into 750x1068 Parchment-Matched Feathered Alpha PNG
     and installs to CardsArt\Spells\{ID}.png
   - Writes to BOTH Unity (Assets\StreamingAssets\CardsArt) and Game_Windows_Exe!
   - Removes the processed download from Downloads, updates the live preview, advances to the next
     missing card, and copies its prompt straight into the clipboard!
"""

from __future__ import annotations

import glob
import io
import json
import os
import queue
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import webbrowser
import zipfile
from dataclasses import dataclass
from tkinter import filedialog, messagebox, scrolledtext
import tkinter as tk
from tkinter import ttk

try:
    import winsound
except ImportError:
    winsound = None

import numpy as np
import openpyxl
from PIL import Image, ImageTk


DEFAULT_DOCS_DIR = r"d:\deck game\Docs"
DEFAULT_FAMILY_SHEETS_DIR = r"d:\deck game\Docs\شيتات_الوحوش_حسب_الفصيلة"
DEFAULT_EVOLVING_SHEETS_DIR = r"d:\deck game\Docs\شيت_الوحوش_المتطورة_المستقل"
DEFAULT_MASTER_EXCEL = r"d:\deck game\All_Missing_Card_Prompts.xlsx"
DEFAULT_MONSTERS_DNA_EXCEL = os.path.join(os.path.expanduser("~"), "Desktop", "شيت_الوحوش_العادية_وAB_المجمع_800_Replace.xlsx")
DEFAULT_MONSTERS_PILOT_EXCEL = r"d:\deck game\Docs\شيت_الوحوش_المتطورة_المستقل\00_شيت_الوحوش_المتطورة_الكامل_240_Replace.xlsx"
DEFAULT_SPELL_REDESIGN_EXCEL = r"d:\deck game\Docs\Spell_Redesign_300_Prompts.xlsx"
DEFAULT_LEADER_REDESIGN_EXCEL = r"d:\deck game\Docs\Leaders_Redesign_80_Prompts.xlsx"
DEFAULT_BARRIER_REDESIGN_EXCEL = r"d:\deck game\Barrier_Redesign_200_Prompts.xlsx"
DEFAULT_UNITY_CARDS_ART = r"d:\deck game\UnityGame\Assets\StreamingAssets\CardsArt"
DEFAULT_UNITY_TOKENS_DIR = r"d:\deck game\UnityGame\Assets\Resources\Tokens"
DEFAULT_EXE_CARDS_ART = r"d:\deck game\Builds\Game_Windows_Exe\DeckOfVeils_Data\StreamingAssets\CardsArt"
CARDS_JSON_PATH = r"d:\deck game\UnityGame\Assets\Resources\cards_10000.json"
DEFAULT_DOWNLOADS_DIR = os.path.join(os.path.expanduser("~"), "Downloads")
GEMINI_URL = "https://gemini.google.com/app?hl=en"
BATCH_SIZE = 10
VALID_EXTS = (".png", ".jpg", ".jpeg", ".webp")
TEMP_EXTS = (".crdownload", ".tmp", ".part", ".opdownload")

SUBFOLDER_BY_TYPE = {
    "monster": "Monsters",
    "spell": "Spells",
    "covenant": "Covenants",
    "leader": "Leaders",
    "token": "Tokens",
}
EXT_BY_TYPE = {
    "monster": ".jpg",
    "spell": ".png",
    "covenant": ".jpg",
    "leader": ".png",
    "token": ".jpg",
}


@dataclass
class CardTask:
    card_id: int
    card_type: str
    subfolder: str
    filename: str
    card_name: str
    status_note: str
    prompt: str
    stage: int = 1
    monster_category: str = ""

    @property
    def stem(self) -> str:
        return os.path.splitext(self.filename)[0].lower()

    @property
    def task_key(self) -> tuple[str, str]:
        return (self.card_type, self.stem)

    @property
    def ref_filename(self) -> str | None:
        if self.stage == 2:
            return f"{self.card_id}{os.path.splitext(self.filename)[1]}"
        if self.stage == 3:
            return f"{self.card_id}_s2{os.path.splitext(self.filename)[1]}"
        return None


def load_cards_metadata() -> dict[int, dict]:
    if not os.path.isfile(CARDS_JSON_PATH):
        return {}
    try:
        with open(CARDS_JSON_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        lst = data["cards"] if isinstance(data, dict) else data
        return {int(c["id"]): c for c in lst if "id" in c}
    except Exception:
        return {}


def infer_card_type(card_id: int, raw_type: str, cards_meta: dict[int, dict]) -> str:
    t = (raw_type or "").strip().lower()
    if t in SUBFOLDER_BY_TYPE:
        return t
    if card_id in cards_meta:
        mt = str(cards_meta[card_id].get("card_type", "")).strip().lower()
        if mt in SUBFOLDER_BY_TYPE:
            return mt
    if 11 <= card_id <= 70:
        return "leader"
    if 71 <= card_id <= 170:
        return "covenant"
    if 171 <= card_id <= 470:
        return "spell"
    return "monster"


def find_default_excel() -> str:
    if os.path.isdir(DEFAULT_FAMILY_SHEETS_DIR):
        fam_sheets = sorted(glob.glob(os.path.join(DEFAULT_FAMILY_SHEETS_DIR, "*", "*.xlsx")))
        if fam_sheets:
            return fam_sheets[0]
    for p in (
        DEFAULT_MONSTERS_DNA_EXCEL,
        DEFAULT_MONSTERS_PILOT_EXCEL,
        DEFAULT_SPELL_REDESIGN_EXCEL,
        DEFAULT_LEADER_REDESIGN_EXCEL,
        DEFAULT_MASTER_EXCEL,
        r"d:\deck game\docs\All_Missing_Card_Prompts.xlsx",
    ):
        if os.path.isfile(p):
            return p
    if os.path.isdir(DEFAULT_DOCS_DIR):
        xlsx_files = sorted(
            glob.glob(os.path.join(DEFAULT_DOCS_DIR, "*.xlsx")),
            key=os.path.getmtime,
            reverse=True,
        )
        for xf in xlsx_files:
            if "All_Missing_Card_Prompts" in os.path.basename(xf):
                return xf
    return ""


def _parse_int_id(val: object) -> int | None:
    if val is None or isinstance(val, bool):
        return None
    s = str(val).strip().lstrip("#")
    if s.isdigit():
        return int(s)
    return None


def scan_unity_installed_stems(unity_cards_art: str) -> dict[str, set[str]]:
    """Scans StreamingAssets/CardsArt/{Monsters,Spells,Covenants,Leaders} for base and _s2/_s3 stage stems."""
    installed: dict[str, set[str]] = {k: set() for k in SUBFOLDER_BY_TYPE}
    for ctype, sub in SUBFOLDER_BY_TYPE.items():
        folder = DEFAULT_UNITY_TOKENS_DIR if ctype == "token" else os.path.join(unity_cards_art, sub)
        if not os.path.isdir(folder):
            continue
        for fn in os.listdir(folder):
            ext = os.path.splitext(fn)[1].lower()
            if ext not in VALID_EXTS:
                continue
            stem = os.path.splitext(fn)[0].strip().lower()
            if ctype == "token" or re.fullmatch(r"\d+(_s[23])?", stem):
                fp = os.path.join(folder, fn)
                if os.path.getsize(fp) > 4096:
                    installed[ctype].add(stem)
    return installed


def scan_unity_installed_ids(unity_cards_art: str) -> dict[str, set[int]]:
    """Backward-compatible ID scanner (returns integer base IDs)."""
    stems = scan_unity_installed_stems(unity_cards_art)
    return {k: {int(s) for s in v if s.isdigit()} for k, v in stems.items()}


def load_excel_prompts(xlsx_path: str, cards_meta: dict[int, dict]) -> list[CardTask]:
    wb = openpyxl.load_workbook(xlsx_path, read_only=True, data_only=True)
    ws = wb.active
    all_rows = list(ws.iter_rows(values_only=True))
    wb.close()
    if not all_rows:
        return []

    first_row = all_rows[0]
    has_header = _parse_int_id(first_row[0] if first_row else None) is None

    if has_header:
        headers = [str(h or "").strip().lower() for h in first_row]
        data_rows = all_rows[1:]

        def find_col(candidates: tuple[str, ...], fallback: int) -> int:
            for idx, h in enumerate(headers):
                if len(h) <= 60 and any(c == h or re.search(rf"\b{re.escape(c)}\b", h) for c in candidates):
                    return idx
            return min(fallback, max(0, len(headers) - 1))

        id_col = find_col(("id",), 0)
        file_col = find_col(("filename", "file"), 1)
        type_col = find_col(("type", "card type"), -1) if any(h in ("type", "card type") for h in headers) else -1
        mcat_col = find_col(("monster category", "category"), -1) if any(h in ("monster category", "category") for h in headers) else -1
        status_col = find_col(("status", "role / playstyle / tier", "playstyle & tier", "metadata"), -1)
        name_col = find_col(("card name", "spell name", "name"), 2)
        prompt_col = find_col(("final art prompt", "art prompt", "prompt"), len(headers) - 1)
    else:
        data_rows = all_rows
        ncols = max((len(r) for r in data_rows[:10] if r), default=1)
        id_col = 0
        file_col = -1
        type_col = -1
        mcat_col = -1
        status_col = -1
        name_col = 1 if ncols >= 3 else -1
        prompt_col = ncols - 1

    tasks: list[CardTask] = []
    for row in data_rows:
        if not row or id_col >= len(row):
            continue
        cid = _parse_int_id(row[id_col])
        if cid is None:
            continue

        prompt = str(row[prompt_col] or "").strip() if 0 <= prompt_col < len(row) else ""
        if len(prompt) < 20:
            str_cells = [str(c).strip() for c in row if isinstance(c, str) and len(c.strip()) > 20]
            prompt = max(str_cells, key=len) if str_cells else ""
        if not prompt:
            continue

        raw_type = str(row[type_col] or "").strip() if 0 <= type_col < len(row) else ""
        ctype = infer_card_type(cid, raw_type, cards_meta)
        sub = SUBFOLDER_BY_TYPE.get(ctype, "Monsters")
        default_ext = EXT_BY_TYPE.get(ctype, ".jpg")

        raw_fname = str(row[file_col] or "").strip() if 0 <= file_col < len(row) else ""
        raw_stem = os.path.splitext(raw_fname)[0].strip().lower() if raw_fname else ""
        stage = 1
        m_stage = re.fullmatch(r"(\d+)_s([23])", raw_stem)
        if ctype == "token" and raw_stem:
            base_stem = raw_stem
        elif m_stage and int(m_stage.group(1)) == cid:
            stage = int(m_stage.group(2))
            base_stem = f"{cid}_s{stage}"
        else:
            base_stem = str(cid)

        fname = f"{base_stem}{default_ext}"
        if raw_fname.lower().endswith(VALID_EXTS):
            fname = f"{base_stem}{os.path.splitext(raw_fname)[1].lower()}"
        if ctype == "spell":
            fname = f"{base_stem}.png"

        status_note = str(row[status_col] or "").strip() if 0 <= status_col < len(row) else ""
        if stage == 1 and "_s2" in status_note.lower():
            stage = 2
            fname = f"{cid}_s2{os.path.splitext(fname)[1]}"
        elif stage == 1 and "_s3" in status_note.lower():
            stage = 3
            fname = f"{cid}_s3{os.path.splitext(fname)[1]}"

        cname = str(row[name_col] or "").strip() if 0 <= name_col < len(row) else ""
        if not cname or cname == prompt:
            cname = cards_meta.get(cid, {}).get("name", f"Card #{cid}")

        raw_mcat = str(row[mcat_col] or "").strip() if 0 <= mcat_col < len(row) else ""
        if not raw_mcat and ctype == "monster":
            meta_c = cards_meta.get(cid, {})
            if stage == 2:
                raw_mcat = "Evolving_S2"
            elif stage == 3:
                raw_mcat = "Evolving_S3"
            elif str(meta_c.get("role", "")).lower() == "evolving":
                raw_mcat = "Evolving_S1"
            elif str(meta_c.get("win_path", "")).lower() == "playstyle" and not meta_c.get("is_barrier"):
                raw_mcat = "AB_Stance"
            elif meta_c.get("is_barrier") or (meta_c.get("atk", 0) or 0) == 0:
                raw_mcat = "Barrier"
            else:
                raw_mcat = "Regular"

        tasks.append(
            CardTask(
                card_id=cid,
                card_type=ctype,
                subfolder=sub,
                filename=fname,
                card_name=cname,
                status_note=status_note,
                prompt=prompt,
                stage=stage,
                monster_category=raw_mcat,
            )
        )

    return tasks


_SPELL_ATTACK_KINDS = {
    "dmg_single", "aoe_enemy", "dmg_leader", "cleave_enemy", "execute_enemy",
    "def_slam", "detonate_dots", "random_bolts", "solar_sacrifice", "swarm_bite",
    "barrier_breaker", "board_wipe", "forced_duel", "giant_slayer", "grave_detonate",
    "hero_sacrifice", "mercy_execute", "self_oblivion", "shared_pain",
}
_SPELL_CURSE_KINDS = {
    "recall_spell", "mind_control", "melt_enemy_def", "pull_hook_spell", "drain_enemy_mana",
    "reduce_enemy_max_mana", "deck_burn_spell", "shifting_curse", "spy_plant_spell", "polymorph",
    "hand_discard_spell", "counter_betrayal", "counter_stand_alone", "counter_oblivion",
    "counter_exorcism", "swap_atk_enemy",
    "body_swap", "cursed_mirror", "death_prophecy", "delayed_vengeance", "disarm_enemy",
    "double_dot", "double_punish", "fate_link", "forbidden_slot", "gravity_shift",
    "halve_enemy_atk", "hand_tax_dmg", "mana_burn", "memory_lock", "plague_spread",
    "puppet_rebel", "purge_enemy_buffs", "reset_stats", "skill_tax", "slot_trap",
    "vengeful_curse",
}
_SPELL_BUFF_KINDS = {
    "buff_ally", "aoe_ally", "heal_leader", "double_skill_1t",
    "grant_double_strike", "boost_skills", "stat_flip", "time_rewind",
    "battle_legacy", "double_atk_1t", "elixir_immortality", "equalize_def",
    "glass_or_iron", "justice_mirror", "martyr_shield", "shadow_split",
    "spawn_tokens", "temp_evolve_hand",
}
SPELL_SCROLL_PAPER_RGB = {
    "alpha": (216.0, 211.0, 179.0),      # #D8D3B3
    "sparta": (190.0, 200.0, 202.0),     # #BEC8CA
    "pyro": (45.0, 44.0, 38.0),          # #2D2C26 (dark)
    "viper": (163.0, 149.0, 101.0),      # #A39565
    "bastion": (238.0, 222.0, 188.0),    # #EEDEBC
    "mirage": (216.0, 217.0, 211.0),     # #D8D9D3
    "hive": (232.0, 206.0, 154.0),       # #E8CE9A
    "reaper": (34.0, 39.0, 42.0),        # #22272A (dark)
    "tactician": (233.0, 211.0, 169.0),  # #E9D3A9
    "arcane": (194.0, 209.0, 214.0),     # #C2D1D6
}
_DARK_SPELL_CATS = {"pyro", "reaper", "curse"}


def get_spell_scroll_category(card_id: int) -> str:
    cid = int(card_id)
    if 171 <= cid <= 200:
        return "alpha"
    if 201 <= cid <= 230:
        return "sparta"
    if 231 <= cid <= 260:
        return "pyro"
    if 261 <= cid <= 290:
        return "viper"
    if 291 <= cid <= 320:
        return "bastion"
    if 321 <= cid <= 350:
        return "mirage"
    if 351 <= cid <= 380:
        return "hive"
    if 381 <= cid <= 410:
        return "reaper"
    if 411 <= cid <= 440:
        return "tactician"
    if 441 <= cid <= 470:
        return "arcane"
    return "alpha"


def process_spell_parchment_png(img: Image.Image, category: str = "alpha") -> Image.Image:
    """
    True Transparent Background Knockout for Unity's 10-Playstyle Spell Scrolls (750x1068 RGBA):
    - Samples the flat background color along the outer border of the generated image.
    - Converts all background pixels smoothly to alpha=0 so ONLY the illustration, runes, and glow
      remain visible directly on top of the real Unity scroll parchment (ZERO box / ZERO color mismatch!).
    - Preserves 100% original artwork colors with smooth anti-aliased glow blending and gentle margin feather.
    """
    target_w, target_h = 750, 1068
    rgb = img.convert("RGB")
    sw, sh = rgb.size

    # Center-crop to 750:1068 aspect ratio before high-quality resize
    target_ratio = target_w / target_h
    cur_ratio = sw / sh
    if cur_ratio > target_ratio:
        new_w = int(round(sh * target_ratio))
        left = (sw - new_w) // 2
        rgb = rgb.crop((left, 0, left + new_w, sh))
    elif cur_ratio < target_ratio:
        new_h = int(round(sw / target_ratio))
        top = (sh - new_h) // 2
        rgb = rgb.crop((0, top, sw, top + new_h))

    resized = rgb.resize((target_w, target_h), Image.Resampling.LANCZOS)
    arr = np.asarray(resized, dtype=np.float32)

    # Sample flat background color from the outer 20px border
    border = 20
    mask_border = np.zeros((target_h, target_w), dtype=bool)
    mask_border[:border, :] = True
    mask_border[-border:, :] = True
    mask_border[:, :border] = True
    mask_border[:, -border:] = True

    b_pixels = arr[mask_border]
    med_r, med_g, med_b = np.median(b_pixels, axis=0)

    r = arr[:, :, 0]
    g = arr[:, :, 1]
    b = arr[:, :, 2]

    # Euclidean RGB distance from the sampled flat background color
    dist = np.sqrt((r - med_r) ** 2 + (g - med_g) ** 2 + (b - med_b) ** 2)

    # Smooth alpha ramp: flat background -> alpha=0, soft glow/ink edges -> smoothstep, solid art -> alpha=255
    low_t = 14.0 if category in _DARK_SPELL_CATS else 16.0
    high_t = 44.0 if category in _DARK_SPELL_CATS else 50.0
    t = np.clip((dist - low_t) / (high_t - low_t), 0.0, 1.0)
    fg_alpha = t * t * (3.0 - 2.0 * t)

    # Gentle outer safety feather (36px H, 56px V) so no stray edge pixels touch the scroll rollers
    xs = np.arange(target_w, dtype=np.float32)[None, :]
    ys = np.arange(target_h, dtype=np.float32)[:, None]
    fx = np.minimum(np.clip(xs / 36.0, 0.0, 1.0), np.clip((target_w - 1.0 - xs) / 36.0, 0.0, 1.0))
    fy = np.minimum(np.clip(ys / 56.0, 0.0, 1.0), np.clip((target_h - 1.0 - ys) / 56.0, 0.0, 1.0))
    edge_mask = (fx * fx * (3.0 - 2.0 * fx)) * (fy * fy * (3.0 - 2.0 * fy))

    alpha = np.clip(255.0 * fg_alpha * edge_mask, 0, 255)
    rgba = np.stack([r, g, b, alpha], axis=-1).astype(np.uint8)
    out_img = Image.fromarray(rgba, mode="RGBA")

    # Auto-trim excess empty transparent margin & scale artwork cleanly to fill ~88% of the scroll
    # (strictly preserving aspect ratio — ZERO stretching — for crisp PC & Mobile readability!)
    ys_nz, xs_nz = np.where(alpha > 22.0)
    if len(xs_nz) > 200 and len(ys_nz) > 200:
        x0, x1 = int(xs_nz.min()), int(xs_nz.max()) + 1
        y0, y1 = int(ys_nz.min()), int(ys_nz.max()) + 1
        bw, bh = x1 - x0, y1 - y0
        if bw > 40 and bh > 40:
            cropped = out_img.crop((x0, y0, x1, y1))
            max_w = int(target_w * 0.90)
            max_h = int(target_h * 0.88)
            scale = min(max_w / float(bw), max_h / float(bh))
            # Only upscale/normalize if artwork was noticeably smaller than the scroll window
            if scale > 1.03 or scale < 0.97:
                nw = max(1, int(round(bw * scale)))
                nh = max(1, int(round(bh * scale)))
                scaled = cropped.resize((nw, nh), Image.Resampling.LANCZOS)
                canvas = Image.new("RGBA", (target_w, target_h), (0, 0, 0, 0))
                ox = (target_w - nw) // 2
                oy = (target_h - nh) // 2
                canvas.paste(scaled, (ox, oy), scaled)
                return canvas

    return out_img


def process_leader_medallion_png(img: Image.Image) -> Image.Image:
    """
    Normalizes Leader talisman medallions to 1024x1024 RGBA PNG with true transparent
    outer corners (matching existing 1024x1024 RGBA medallions on disk).
    - If corners are already transparent, preserves existing alpha cleanly.
    - If generated on a solid white/light outer background (e.g. from Gemini), uses
      border-connected flood-fill so ONLY the exterior outside the circular ring becomes
      transparent (white hair/robes/highlights INSIDE the ring stay 100% opaque!).
    """
    from collections import deque

    target_size = 1024
    rgba_img = img.convert("RGBA")
    sw, sh = rgba_img.size
    if sw != sh:
        side = min(sw, sh)
        left = (sw - side) // 2
        top = (sh - side) // 2
        rgba_img = rgba_img.crop((left, top, left + side, top + side))
    if rgba_img.size != (target_size, target_size):
        rgba_img = rgba_img.resize((target_size, target_size), Image.Resampling.LANCZOS)

    arr = np.asarray(rgba_img, dtype=np.uint8).copy()
    h, w, _ = arr.shape

    # Check if already transparent in corners
    corners = [arr[4, 4, 3], arr[4, w - 5, 3], arr[h - 5, 4, 3], arr[h - 5, w - 5, 3]]
    if float(np.mean(corners)) < 30.0:
        return Image.fromarray(arr, mode="RGBA")

    # Sample exterior background color from the 4 outer corner 12x12 patches
    c_patches = np.concatenate([
        arr[:12, :12, :3].reshape(-1, 3),
        arr[:12, -12:, :3].reshape(-1, 3),
        arr[-12:, :12, :3].reshape(-1, 3),
        arr[-12:, -12:, :3].reshape(-1, 3),
    ], axis=0)
    bg_rgb = np.median(c_patches, axis=0).astype(np.float32)

    # Detect whether the input is a FULL-BLEED 1:1 painting (no solid uniform exterior background)
    # vs a pre-framed circular medallion on solid black/white.
    corner_std = float(np.std(c_patches))
    mean_lum = float(bg_rgb.mean())
    is_solid_bg = (corner_std < 18.0) and (mean_lum <= 24.0 or mean_lum >= 220.0)

    if not is_solid_bg:
        # FULL-BLEED 1:1 WAR-SPIRIT PAINTING -> Auto-crop into pixel-exact 922x922 circular medallion
        # centered inside 1024x1024 RGBA PNG with a refined slender beveled antique bronze-silver ring!
        med_diam = 922
        cx = cy = target_size / 2.0
        outer_r = med_diam / 2.0        # 461.0px exact outer diameter = 922px
        ring_w = 15.0                   # slender refined sculpted metallic ring
        inner_r = outer_r - ring_w      # 446.0px inner artwork radius

        yy, xx = np.ogrid[:target_size, :target_size]
        rr = np.sqrt((xx - cx + 0.5) ** 2 + (yy - cy + 0.5) ** 2)

        # Fit full-bleed artwork cleanly inside the 922px diameter
        art_resized = img.convert("RGBA").resize((med_diam, med_diam), Image.Resampling.LANCZOS)
        art_canvas = np.zeros((target_size, target_size, 4), dtype=np.float32)
        off = (target_size - med_diam) // 2
        art_canvas[off : off + med_diam, off : off + med_diam, :] = np.array(art_resized, dtype=np.float32)

        # Subtle inner rim shadow just inside the ring for authentic oil-medallion depth
        inner_shadow = np.clip((inner_r - rr) / 14.0, 0.52, 1.0)
        art_canvas[:, :, :3] *= inner_shadow[:, :, None]

        # Build slender beveled antique tarnished-bronze/moon-silver metallic ring
        angle = np.arctan2(yy - cy, xx - cx)
        light_dir = 0.5 + 0.5 * np.cos(angle + 2.35)  # top-left studio rim-light
        ring_t = np.clip((rr - inner_r) / ring_w, 0.0, 1.0)
        bevel = np.sin(ring_t * np.pi) ** 0.72
        # Rich antique dark-bronze / tarnished-gold patina matching late-90s oil aesthetic
        base_col = np.array([154.0, 134.0, 96.0], dtype=np.float32)
        spec_col = np.array([232.0, 214.0, 174.0], dtype=np.float32)
        shade = 0.34 + 0.66 * (0.45 * bevel + 0.55 * light_dir * bevel)
        ring_rgb = base_col[None, None, :] * shade[:, :, None] + spec_col[None, None, :] * (0.28 * (bevel ** 2) * light_dir)[:, :, None]
        # Crisp dark engraved inner & outer hairline grooves on the ring
        groove = (np.abs(rr - (inner_r + 1.5)) < 1.3) | (np.abs(rr - (outer_r - 1.5)) < 1.3)
        ring_rgb = np.where(groove[:, :, None], ring_rgb * 0.42, ring_rgb)

        # Smooth anti-aliased blending between inner art, ring, and transparent exterior
        ring_mask = np.clip(rr - (inner_r - 1.0), 0.0, 1.0) * np.clip((outer_r + 1.0) - rr, 0.0, 1.0)
        out_alpha = np.clip((outer_r + 0.8) - rr, 0.0, 1.0) * 255.0

        final_rgb = art_canvas[:, :, :3] * (1.0 - ring_mask[:, :, None]) + ring_rgb * ring_mask[:, :, None]
        final_arr = np.zeros((target_size, target_size, 4), dtype=np.uint8)
        final_arr[:, :, :3] = np.clip(final_rgb, 0, 255).astype(np.uint8)
        final_arr[:, :, 3] = np.clip(out_alpha, 0, 255).astype(np.uint8)
        final_arr[final_arr[:, :, 3] == 0, :3] = 0
        return Image.fromarray(final_arr, mode="RGBA")

    # Only run flood-fill removal when exterior background is solid/uniform light (or pure black/white)
    rgb = arr[:, :, :3].astype(np.float32)
    dist = np.linalg.norm(rgb - bg_rgb[None, None, :], axis=-1)
    max_ch = rgb.max(axis=-1)
    min_ch = rgb.min(axis=-1)
    is_light_bg = float(bg_rgb.mean()) >= 195.0
    if is_light_bg:
        bg_candidate = (dist <= 52.0) | ((min_ch >= 210.0) & ((max_ch - min_ch) <= 38.0))
    else:
        bg_candidate = dist <= 32.0

    # Fast border-connected flood-fill (only exterior pixels connected to outer frame!)
    exterior = np.zeros((h, w), dtype=bool)
    q: deque[tuple[int, int]] = deque()
    for x in range(w):
        if bg_candidate[0, x]:
            exterior[0, x] = True
            q.append((0, x))
        if bg_candidate[h - 1, x]:
            exterior[h - 1, x] = True
            q.append((h - 1, x))
    for y in range(1, h - 1):
        if bg_candidate[y, 0]:
            exterior[y, 0] = True
            q.append((y, 0))
        if bg_candidate[y, w - 1]:
            exterior[y, w - 1] = True
            q.append((y, w - 1))

    while q:
        y, x = q.popleft()
        if y > 0 and not exterior[y - 1, x] and bg_candidate[y - 1, x]:
            exterior[y - 1, x] = True
            q.append((y - 1, x))
        if y + 1 < h and not exterior[y + 1, x] and bg_candidate[y + 1, x]:
            exterior[y + 1, x] = True
            q.append((y + 1, x))
        if x > 0 and not exterior[y, x - 1] and bg_candidate[y, x - 1]:
            exterior[y, x - 1] = True
            q.append((y, x - 1))
        if x + 1 < w and not exterior[y, x + 1] and bg_candidate[y, x + 1]:
            exterior[y, x + 1] = True
            q.append((y, x + 1))

    # Build smooth anti-aliased alpha mask along outer ring boundary (eliminates white fringe!)
    alpha = np.where(exterior, 0.0, 255.0).astype(np.float32)
    # 1px fringe softening on pixels immediately touching exterior
    touch_ext = (
        np.roll(exterior, 1, axis=0) | np.roll(exterior, -1, axis=0)
        | np.roll(exterior, 1, axis=1) | np.roll(exterior, -1, axis=1)
    ) & (~exterior)
    if is_light_bg:
        # Pixels on the 1px border that are semi-blended with white get proportional alpha
        fringe_alpha = np.clip((dist - 18.0) / 70.0, 0.0, 1.0) * 255.0
        alpha = np.where(touch_ext & (dist < 88.0), fringe_alpha, alpha)
        # Second 1px outer-edge cleanup for residual light-white halo
        touch_2 = (
            np.roll(touch_ext, 1, axis=0) | np.roll(touch_ext, -1, axis=0)
            | np.roll(touch_ext, 1, axis=1) | np.roll(touch_ext, -1, axis=1)
        ) & (~exterior) & (~touch_ext)
        alpha = np.where(touch_2 & (dist < 42.0), np.clip(dist / 42.0, 0.0, 1.0) * 255.0, alpha)
    else:
        # Smooth 1px anti-aliased transition on pure #000000 black outer background (eliminates jagged ring edge!)
        dark_fringe = np.clip((dist - 12.0) / 36.0, 0.0, 1.0) * 255.0
        alpha = np.where(touch_ext & (dist < 48.0), dark_fringe, alpha)

    arr[:, :, 3] = np.clip(alpha, 0, 255).astype(np.uint8)
    arr[arr[:, :, 3] == 0, :3] = 0
    out = Image.fromarray(arr, mode="RGBA")
    # Uniform Medallion Diameter Normalization: center-scale the circular medallion to EXACT 922x922 inside 1024x1024
    bbox = out.getbbox()
    if bbox:
        cropped = out.crop(bbox)
        cw, ch = cropped.size
        if cw > 64 and ch > 64:
            med_diam = 922
            scale = med_diam / float(max(cw, ch))
            nw = max(1, int(round(cw * scale)))
            nh = max(1, int(round(ch * scale)))
            resized = cropped.resize((nw, nh), Image.Resampling.LANCZOS)
            canvas = Image.new("RGBA", (target_size, target_size), (0, 0, 0, 0))
            ox = (target_size - nw) // 2
            oy = (target_size - nh) // 2
            canvas.paste(resized, (ox, oy), resized)
            return canvas
    return out


def copy_image_to_clipboard_win32(img_path: str) -> None:
    """Copies an image file to the Windows clipboard via .NET STA Clipboard so Ctrl+V attaches it directly."""
    if os.name != "nt":
        raise RuntimeError("Image clipboard copy is only supported on Windows.")
    safe_p = img_path.replace("'", "''")
    ps_cmd = (
        "Add-Type -AssemblyName System.Windows.Forms,System.Drawing; "
        f"$img=[System.Drawing.Image]::FromFile('{safe_p}'); "
        "[System.Windows.Forms.Clipboard]::SetImage($img); "
        "$img.Dispose()"
    )
    subprocess.run(
        ["powershell", "-NoProfile", "-STA", "-Command", ps_cmd],
        check=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )


def save_image_to_targets(src_path: str, task: CardTask, targets: list[str]) -> list[str]:
    raw = None
    last_err = None
    for _ in range(8):
        try:
            with open(src_path, "rb") as f:
                raw = f.read()
            break
        except PermissionError as exc:
            last_err = exc
            time.sleep(0.5)
    if raw is None:
        raise PermissionError(f"File remained locked: {last_err}")

    img = Image.open(io.BytesIO(raw))
    img.load()
    w, h = img.size
    if w < 256 or h < 256:
        raise ValueError(f"Ignored tiny image ({w}x{h}).")
    if task.card_type in ("monster", "covenant", "spell") and (w / float(h)) > 0.88:
        raise ValueError(f"REJECTED wide/landscape image ({w}x{h}) — must be vertical 3:4 portrait!")

    # Clean stem preserving _s2/_s3 evolution stage suffixes
    stem = task.stem
    saved_paths: list[str] = []

    if task.card_type == "spell":
        spell_cat = get_spell_scroll_category(task.card_id)
        processed_spell = process_spell_parchment_png(img, category=spell_cat)
        for root_dir in targets:
            dest_folder = os.path.join(root_dir, task.subfolder)
            os.makedirs(dest_folder, exist_ok=True)
            dest_path = os.path.join(dest_folder, f"{stem}.png")
            processed_spell.save(dest_path, format="PNG")
            saved_paths.append(dest_path)
        return saved_paths

    if task.card_type == "leader":
        processed_leader = process_leader_medallion_png(img)
        for root_dir in targets:
            dest_folder = os.path.join(root_dir, task.subfolder)
            os.makedirs(dest_folder, exist_ok=True)
            dest_path = os.path.join(dest_folder, f"{stem}.png")
            processed_leader.save(dest_path, format="PNG")
            saved_paths.append(dest_path)
        return saved_paths

    if task.card_type == "token":
        os.makedirs(DEFAULT_UNITY_TOKENS_DIR, exist_ok=True)
        dest_path = os.path.join(DEFAULT_UNITY_TOKENS_DIR, task.filename)
        dst_ext = os.path.splitext(task.filename)[1].lower()
        src_ext = os.path.splitext(src_path)[1].lower()
        if src_ext in (".jpg", ".jpeg") and dst_ext in (".jpg", ".jpeg"):
            shutil.copy2(src_path, dest_path)
        else:
            rgb = img.convert("RGB") if img.mode != "RGB" else img
            rgb.save(dest_path, format="JPEG", quality=95, subsampling=0)
        return [dest_path]

    dst_ext = os.path.splitext(task.filename)[1].lower()
    src_ext = os.path.splitext(src_path)[1].lower()
    for root_dir in targets:
        dest_folder = os.path.join(root_dir, task.subfolder)
        os.makedirs(dest_folder, exist_ok=True)
        dest_path = os.path.join(dest_folder, task.filename)
        if src_ext in (".jpg", ".jpeg") and dst_ext in (".jpg", ".jpeg"):
            shutil.copy2(src_path, dest_path)
        elif dst_ext in (".jpg", ".jpeg"):
            rgb = img.convert("RGB") if img.mode != "RGB" else img
            rgb.save(dest_path, format="JPEG", quality=95, subsampling=0)
        elif dst_ext == ".png":
            img.save(dest_path, format="PNG")
        else:
            img.save(dest_path)
        saved_paths.append(dest_path)

    # Extra Desktop reference copy + auto-cleanup for Evolving monsters (S1 / S2 / S3):
    # - Stage 1 saved -> copy {id}.jpg to Desktop reference folder (needed to generate S2)
    # - Stage 2 saved -> delete {id}.* (S1) from Desktop folder immediately, copy {id}_s2.jpg (needed for S3)
    # - Stage 3 saved -> delete {id}.*, {id}_s2.*, and {id}_s3.* from Desktop folder (evolution complete!)
    is_evolving_task = (
        task.card_type == "monster"
        and (
            (task.monster_category or "").strip().lower().startswith("evolving")
            or task.stage >= 2
            or task.stem.endswith(("_s2", "_s3"))
        )
    )
    if is_evolving_task and saved_paths:
        try:
            desktop_dir = os.path.join(os.path.expanduser("~"), "Desktop")
            try:
                import winreg
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as k:
                    desktop_dir = os.path.expandvars(winreg.QueryValueEx(k, "Desktop")[0])
            except Exception:
                pass
            evo_desk_dir = os.path.join(desktop_dir, "صور_الوحوش_المتطورة_للمرجع")

            effective_stage = task.stage
            if task.stem.endswith("_s3"):
                effective_stage = 3
            elif task.stem.endswith("_s2"):
                effective_stage = 2

            def _remove_desk_refs(stems_to_del: list[str]) -> None:
                if not os.path.isdir(evo_desk_dir):
                    return
                for st in stems_to_del:
                    for ext in VALID_EXTS:
                        ref_p = os.path.join(evo_desk_dir, f"{st}{ext}")
                        if os.path.isfile(ref_p):
                            try:
                                os.remove(ref_p)
                            except Exception:
                                pass

            cid_str = str(task.card_id)
            if effective_stage == 1:
                os.makedirs(evo_desk_dir, exist_ok=True)
                desk_copy = os.path.join(evo_desk_dir, task.filename)
                shutil.copy2(saved_paths[0], desk_copy)
                saved_paths.append(desk_copy)
            elif effective_stage == 2:
                _remove_desk_refs([cid_str])
                os.makedirs(evo_desk_dir, exist_ok=True)
                desk_copy = os.path.join(evo_desk_dir, task.filename)
                shutil.copy2(saved_paths[0], desk_copy)
                saved_paths.append(desk_copy)
            elif effective_stage >= 3:
                _remove_desk_refs([cid_str, f"{cid_str}_s2", f"{cid_str}_s3"])
        except Exception:
            pass

    return saved_paths


class CardArtAssistantApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Card Art Assistant — Unity Missing Scanner & Auto-Installer")
        self.root.geometry("1180x840")
        self.root.configure(bg="#0F172A")

        self.ui_queue: queue.Queue[tuple[str, object]] = queue.Queue()
        self.stop_event = threading.Event()
        self.watching = False
        self.watcher_thread: threading.Thread | None = None
        self.preview_photo: ImageTk.PhotoImage | None = None

        self.cards_meta = load_cards_metadata()
        self.all_tasks: list[CardTask] = []
        self.queue_tasks: list[CardTask] = []
        self.current_idx: int = 0
        self.saved_count: int = 0
        self.session_saved_keys: set[tuple[str, str]] = set()
        self.processed_file_keys: set[tuple[str, float, int]] = set()
        self.batch_export_time: float | None = None
        self.batch_expected_ids: list[str] = []

        default_xlsx = find_default_excel()
        self.xlsx_var = tk.StringVar(value=default_xlsx)
        self.unity_dir_var = tk.StringVar(value=DEFAULT_UNITY_CARDS_ART)
        self.exe_dir_var = tk.StringVar(value=DEFAULT_EXE_CARDS_ART)
        self.dl_var = tk.StringVar(value=DEFAULT_DOWNLOADS_DIR)

        self.category_var = tk.StringVar(value="All")
        self.start_id_var = tk.StringVar(value="")
        self.end_id_var = tk.StringVar(value="")

        self.skip_existing_var = tk.BooleanVar(value=True)
        self.monster_group_var = tk.StringVar(value="All")
        self.mirror_exe_var = tk.BooleanVar(value=True)
        self.auto_copy_next_var = tk.BooleanVar(value=True)
        self.remove_dl_var = tk.BooleanVar(value=True)

        self.active_card_var = tk.StringVar(value="Scanning Unity missing cards...")
        self.status_var = tk.StringVar(value="Ready — prompt copied automatically when queue loads; download in Chrome -> auto-installs to Unity!")
        self.progress_var = tk.StringVar(value="Saved: 0 | Missing: 0")

        self._build_ui()
        self._load_queue(silent=True, copy_first=True)
        self._poll_ui_queue()
        self.root.after(200, lambda: self._start_watching(auto_launch=True))

    def _build_ui(self) -> None:
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TFrame", background="#0F172A")
        style.configure("TLabel", background="#0F172A", foreground="#E2E8F0", font=("Segoe UI", 10))
        style.configure("Header.TLabel", background="#0F172A", foreground="#FDE68A", font=("Segoe UI", 14, "bold"))

        main = ttk.Frame(self.root, padding=14)
        main.pack(fill=tk.BOTH, expand=True)

        # Header
        top_bar = ttk.Frame(main)
        top_bar.pack(fill=tk.X, pady=(0, 8))
        ttk.Label(top_bar, text="Card Art Assistant — Live Unity Missing Scanner & Auto-Installer", style="Header.TLabel").pack(side=tk.LEFT)
        tk.Button(
            top_bar,
            text="Load 80 Evolving",
            command=self._load_evolving_dna_preset,
            bg="#7C3AED",
            fg="white",
            font=("Segoe UI", 9, "bold"),
            relief=tk.FLAT,
            padx=11,
            pady=6,
        ).pack(side=tk.RIGHT, padx=(6, 0))
        tk.Button(
            top_bar,
            text="Load Monsters Family (80)",
            command=self._load_monsters_dna_preset,
            bg="#059669",
            fg="white",
            font=("Segoe UI", 9, "bold"),
            relief=tk.FLAT,
            padx=12,
            pady=6,
        ).pack(side=tk.RIGHT)
        tk.Button(
            top_bar,
            text="Load 200 Barriers Redesign",
            command=lambda: self._switch_preset_excel(DEFAULT_BARRIER_REDESIGN_EXCEL, force_overwrite=False),
            bg="#475569",
            fg="white",
            font=("Segoe UI", 9, "bold"),
            relief=tk.FLAT,
            padx=11,
            pady=6,
        ).pack(side=tk.RIGHT, padx=(0, 8))
        tk.Button(
            top_bar,
            text="Load 80 Leaders Redesign",
            command=lambda: self._switch_preset_excel(DEFAULT_LEADER_REDESIGN_EXCEL, force_overwrite=False),
            bg="#0284C7",
            fg="white",
            font=("Segoe UI", 9, "bold"),
            relief=tk.FLAT,
            padx=11,
            pady=6,
        ).pack(side=tk.RIGHT, padx=(0, 8))
        tk.Button(
            top_bar,
            text="Load 300 Spells Redesign",
            command=lambda: self._switch_preset_excel(DEFAULT_SPELL_REDESIGN_EXCEL),
            bg="#B45309",
            fg="white",
            font=("Segoe UI", 9, "bold"),
            relief=tk.FLAT,
            padx=11,
            pady=6,
        ).pack(side=tk.RIGHT, padx=(0, 8))
        tk.Button(
            top_bar,
            text="Load Main Missing",
            command=lambda: self._switch_preset_excel(DEFAULT_MASTER_EXCEL),
            bg="#0F766E",
            fg="white",
            font=("Segoe UI", 9, "bold"),
            relief=tk.FLAT,
            padx=11,
            pady=6,
        ).pack(side=tk.RIGHT, padx=(0, 6))

        # Paths Box
        paths_frame = tk.Frame(main, bg="#1E293B", padx=12, pady=9, highlightthickness=1, highlightbackground="#334155")
        paths_frame.pack(fill=tk.X, pady=(0, 8))

        def add_path_row(r: int, label: str, var: tk.StringVar, cmd) -> None:
            tk.Label(paths_frame, text=label, bg="#1E293B", fg="#CBD5E1", font=("Segoe UI", 9, "bold")).grid(row=r, column=0, sticky="w", pady=2)
            tk.Entry(paths_frame, textvariable=var, bg="#0F172A", fg="#F8FAFC", insertbackground="white").grid(row=r, column=1, padx=8, pady=2, sticky="ew")
            tk.Button(paths_frame, text="Browse...", command=cmd, bg="#334155", fg="white", relief=tk.FLAT, padx=10).grid(row=r, column=2, pady=2)

        add_path_row(0, "Prompt Sheet (.xlsx):", self.xlsx_var, self._browse_excel)
        add_path_row(1, "Unity CardsArt Root:", self.unity_dir_var, self._browse_unity)
        add_path_row(2, "Exe Mirror Root:", self.exe_dir_var, self._browse_exe)
        add_path_row(3, "Watch Downloads:", self.dl_var, self._browse_dl)
        paths_frame.columnconfigure(1, weight=1)

        # Filters & Options Row
        opts = tk.Frame(main, bg="#1E293B", padx=12, pady=8, highlightthickness=1, highlightbackground="#334155")
        opts.pack(fill=tk.X, pady=(0, 8))

        tk.Label(opts, text="Category:", bg="#1E293B", fg="#CBD5E1", font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT)
        cat_combo = ttk.Combobox(opts, textvariable=self.category_var, values=("All", "Monster", "Token", "Covenant", "Spell", "Leader"), width=10, state="readonly")
        cat_combo.pack(side=tk.LEFT, padx=(4, 10))
        cat_combo.bind("<<ComboboxSelected>>", lambda _e: self._load_queue(True, copy_first=self.auto_copy_next_var.get()))

        tk.Label(opts, text="Monster Group:", bg="#1E293B", fg="#CBD5E1", font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT)
        mgrp_combo = ttk.Combobox(
            opts,
            textvariable=self.monster_group_var,
            values=("All", "Regular", "A/B Stance", "Evolving (All)", "Evolving S1", "Evolving S2", "Evolving S3"),
            width=14,
            state="readonly",
        )
        mgrp_combo.pack(side=tk.LEFT, padx=(4, 10))
        mgrp_combo.bind("<<ComboboxSelected>>", lambda _e: self._load_queue(True, copy_first=self.auto_copy_next_var.get()))

        tk.Label(opts, text="ID Range:", bg="#1E293B", fg="#CBD5E1").pack(side=tk.LEFT)
        tk.Entry(opts, textvariable=self.start_id_var, width=6, bg="#0F172A", fg="#F8FAFC").pack(side=tk.LEFT, padx=(4, 4))
        tk.Label(opts, text="to", bg="#1E293B", fg="#94A3B8").pack(side=tk.LEFT)
        tk.Entry(opts, textvariable=self.end_id_var, width=6, bg="#0F172A", fg="#F8FAFC").pack(side=tk.LEFT, padx=(4, 12))

        tk.Checkbutton(opts, text="Skip existing in Unity", variable=self.skip_existing_var, bg="#1E293B", fg="#E2E8F0", selectcolor="#0F172A", activebackground="#1E293B", command=lambda: self._load_queue(True)).pack(side=tk.LEFT, padx=(0, 8))
        tk.Checkbutton(opts, text="Mirror to Exe", variable=self.mirror_exe_var, bg="#1E293B", fg="#E2E8F0", selectcolor="#0F172A", activebackground="#1E293B").pack(side=tk.LEFT, padx=(0, 8))
        tk.Checkbutton(opts, text="Auto-copy prompts", variable=self.auto_copy_next_var, bg="#1E293B", fg="#E2E8F0", selectcolor="#0F172A", activebackground="#1E293B").pack(side=tk.LEFT, padx=(0, 8))
        tk.Checkbutton(opts, text="Clean Downloads", variable=self.remove_dl_var, bg="#1E293B", fg="#E2E8F0", selectcolor="#0F172A", activebackground="#1E293B").pack(side=tk.LEFT, padx=(0, 8))

        tk.Button(opts, text="Rescan Unity Missing", command=lambda: self._load_queue(False, copy_first=self.auto_copy_next_var.get()), bg="#0D9488", fg="white", font=("Segoe UI", 9, "bold"), relief=tk.FLAT, padx=10, pady=3).pack(side=tk.RIGHT)

        # Active Card Banner
        banner = tk.Frame(main, bg="#0B3B2E", padx=14, pady=10, highlightthickness=1, highlightbackground="#10B981")
        banner.pack(fill=tk.X, pady=(0, 8))
        tk.Label(banner, textvariable=self.active_card_var, bg="#0B3B2E", fg="#A7F3D0", font=("Segoe UI", 12, "bold"), anchor="w").pack(side=tk.LEFT, fill=tk.X, expand=True)
        tk.Label(banner, textvariable=self.progress_var, bg="#0B3B2E", fg="#FDE68A", font=("Segoe UI", 11, "bold")).pack(side=tk.RIGHT)

        # Primary Action Buttons
        btn_frame = ttk.Frame(main)
        btn_frame.pack(fill=tk.X, pady=(0, 8))

        self.copy_btn = tk.Button(
            btn_frame,
            text="Copy Current Prompt",
            command=self._copy_current_prompt,
            bg="#0284C7",
            fg="white",
            font=("Segoe UI", 11, "bold"),
            relief=tk.FLAT,
            padx=16,
            pady=9,
        )
        self.copy_btn.pack(side=tk.LEFT, padx=(0, 8))

        self.copy_next_btn = tk.Button(
            btn_frame,
            text="Copy Next Prompt",
            command=self._copy_next_prompt,
            bg="#0891B2",
            fg="white",
            font=("Segoe UI", 11, "bold"),
            relief=tk.FLAT,
            padx=14,
            pady=9,
        )
        self.copy_next_btn.pack(side=tk.LEFT, padx=(0, 10))

        self.watch_btn = tk.Button(
            btn_frame,
            text="Start Watching",
            command=self._start_watching,
            bg="#16A34A",
            fg="white",
            font=("Segoe UI", 10, "bold"),
            relief=tk.FLAT,
            padx=14,
            pady=9,
        )
        self.watch_btn.pack(side=tk.LEFT, padx=(0, 8))

        self.stop_btn = tk.Button(
            btn_frame,
            text="Stop Watch",
            command=self._stop_watching,
            bg="#DC2626",
            fg="white",
            font=("Segoe UI", 10, "bold"),
            relief=tk.FLAT,
            padx=12,
            pady=9,
            state=tk.DISABLED,
        )
        self.stop_btn.pack(side=tk.LEFT, padx=(0, 10))

        self.copy_ref_btn = tk.Button(btn_frame, text="Copy Ref Image", command=self._copy_ref_image_to_clipboard, bg="#4F46E5", fg="white", font=("Segoe UI", 10, "bold"), relief=tk.FLAT, padx=10, pady=9)
        self.copy_ref_btn.pack(side=tk.LEFT, padx=(0, 8))
        tk.Button(btn_frame, text="Install Latest in Downloads Now", command=self._grab_latest_in_downloads, bg="#7C3AED", fg="white", font=("Segoe UI", 10, "bold"), relief=tk.FLAT, padx=12, pady=9).pack(side=tk.LEFT, padx=(0, 8))
        tk.Button(btn_frame, text="<- Prev", command=self._prev_card, bg="#334155", fg="white", font=("Segoe UI", 10), relief=tk.FLAT, padx=10, pady=9).pack(side=tk.LEFT, padx=(0, 6))
        tk.Button(btn_frame, text="Skip -> Next", command=self._next_card, bg="#D97706", fg="white", font=("Segoe UI", 10, "bold"), relief=tk.FLAT, padx=12, pady=9).pack(side=tk.LEFT)

        # Batch-10 Gemini Markdown Workflow Row
        batch_frame = tk.Frame(main, bg="#172554", padx=10, pady=7, highlightthickness=1, highlightbackground="#3B82F6")
        batch_frame.pack(fill=tk.X, pady=(0, 8))
        tk.Label(batch_frame, text=f"Batch {BATCH_SIZE} MD Mode:", bg="#172554", fg="#BFDBFE", font=("Segoe UI", 10, "bold")).pack(side=tk.LEFT, padx=(0, 10))

        self.export_batch_btn = tk.Button(
            batch_frame,
            text=f"Export {BATCH_SIZE} (.md) + Copy Prompt",
            command=self._export_next_10_excel,
            bg="#2563EB",
            fg="white",
            font=("Segoe UI", 10, "bold"),
            relief=tk.FLAT,
            padx=12,
            pady=6,
        )
        self.export_batch_btn.pack(side=tk.LEFT, padx=(0, 8))

        self.next_10_btn = tk.Button(
            batch_frame,
            text=f"Next {BATCH_SIZE} ▶",
            command=self._advance_and_export_next_10,
            bg="#7C3AED",
            fg="white",
            font=("Segoe UI", 10, "bold"),
            relief=tk.FLAT,
            padx=12,
            pady=6,
        )
        self.next_10_btn.pack(side=tk.LEFT, padx=(0, 8))

        self.install_batch_btn = tk.Button(
            batch_frame,
            text=f"Install Batch ({BATCH_SIZE}) from Downloads",
            command=self._install_batch_from_downloads,
            bg="#059669",
            fg="white",
            font=("Segoe UI", 10, "bold"),
            relief=tk.FLAT,
            padx=12,
            pady=6,
        )
        self.install_batch_btn.pack(side=tk.LEFT, padx=(0, 10))

        self.batch_info_var = tk.StringVar(value=f"Export {BATCH_SIZE} (.md) -> paste in Gemini -> download {BATCH_SIZE} images -> click Next {BATCH_SIZE}!")
        tk.Label(batch_frame, textvariable=self.batch_info_var, bg="#172554", fg="#93C5FD", font=("Segoe UI", 9), anchor="w").pack(side=tk.LEFT, fill=tk.X, expand=True)

        tk.Label(main, textvariable=self.status_var, bg="#0F172A", fg="#38BDF8", font=("Segoe UI", 10), anchor="w").pack(fill=tk.X, pady=(0, 6))

        # Bottom Split
        bottom = ttk.Frame(main)
        bottom.pack(fill=tk.BOTH, expand=True)

        queue_panel = tk.Frame(bottom, width=285, bg="#1E293B", highlightthickness=1, highlightbackground="#334155")
        queue_panel.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))
        queue_panel.pack_propagate(False)
        tk.Label(queue_panel, text="Missing Queue (Click to Select)", bg="#1E293B", fg="#94A3B8", font=("Segoe UI", 9, "bold")).pack(pady=(8, 4))

        list_scroll = tk.Scrollbar(queue_panel)
        list_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.queue_listbox = tk.Listbox(
            queue_panel,
            bg="#0F172A",
            fg="#E2E8F0",
            selectbackground="#0284C7",
            font=("Consolas", 9),
            yscrollcommand=list_scroll.set,
            activestyle="none",
        )
        self.queue_listbox.pack(fill=tk.BOTH, expand=True, padx=6, pady=(0, 6))
        list_scroll.config(command=self.queue_listbox.yview)
        self.queue_listbox.bind("<<ListboxSelect>>", self._on_listbox_select)

        mid_col = ttk.Frame(bottom)
        mid_col.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))

        tk.Label(mid_col, text="Active Card Prompt (Auto-Copied to Clipboard):", bg="#0F172A", fg="#94A3B8", font=("Segoe UI", 9, "bold"), anchor="w").pack(fill=tk.X)
        self.prompt_box = scrolledtext.ScrolledText(mid_col, height=10, bg="#1E293B", fg="#F8FAFC", font=("Segoe UI", 9), wrap=tk.WORD)
        self.prompt_box.pack(fill=tk.X, pady=(2, 8))

        tk.Label(mid_col, text="Unity Sync & Auto-Install Log:", bg="#0F172A", fg="#94A3B8", font=("Segoe UI", 9, "bold"), anchor="w").pack(fill=tk.X)
        self.log_box = scrolledtext.ScrolledText(mid_col, bg="#020617", fg="#E2E8F0", font=("Consolas", 9), wrap=tk.WORD)
        self.log_box.pack(fill=tk.BOTH, expand=True)

        preview_panel = tk.Frame(bottom, width=250, bg="#1E293B", highlightthickness=1, highlightbackground="#334155")
        preview_panel.pack(side=tk.RIGHT, fill=tk.Y)
        preview_panel.pack_propagate(False)
        self.preview_hdr_var = tk.StringVar(value="Last Installed / Stage Ref")
        tk.Label(preview_panel, textvariable=self.preview_hdr_var, bg="#1E293B", fg="#94A3B8", font=("Segoe UI", 9, "bold")).pack(pady=(10, 6))
        self.preview_label = tk.Label(preview_panel, text="Waiting...", bg="#0F172A", fg="#64748B", width=28, height=22)
        self.preview_label.pack(padx=10, pady=6, fill=tk.BOTH, expand=True)

    def _load_evolving_dna_preset(self) -> None:
        if os.path.isdir(DEFAULT_EVOLVING_SHEETS_DIR):
            path = filedialog.askopenfilename(
                title="اختر شيت الوحوش المتطورة المستقل (S1 / S2 / S3)",
                initialdir=DEFAULT_EVOLVING_SHEETS_DIR,
                filetypes=[("Excel Files", "*.xlsx")],
            )
            if path:
                self._switch_preset_excel(path, force_overwrite=False)
            return
        messagebox.showwarning(
            "Sheet Not Found",
            f"Independent Evolving sheets folder not found yet:\n{DEFAULT_EVOLVING_SHEETS_DIR}",
        )

    def _load_monsters_dna_preset(self) -> None:
        if os.path.isdir(DEFAULT_FAMILY_SHEETS_DIR):
            path = filedialog.askopenfilename(
                title="اختر شيت الفصيلة المستقل (80 فصيلة)",
                initialdir=DEFAULT_FAMILY_SHEETS_DIR,
                filetypes=[("Excel Files", "*.xlsx")],
            )
            if path:
                self._switch_preset_excel(path, force_overwrite=False)
            return
        if os.path.isfile(DEFAULT_MONSTERS_DNA_EXCEL):
            self._switch_preset_excel(DEFAULT_MONSTERS_DNA_EXCEL, force_overwrite=False)
        elif os.path.isfile(DEFAULT_MONSTERS_PILOT_EXCEL):
            self._switch_preset_excel(DEFAULT_MONSTERS_PILOT_EXCEL, force_overwrite=False)
        else:
            messagebox.showwarning(
                "Sheet Not Found",
                f"Monsters per-family sheets folder not found yet:\n{DEFAULT_FAMILY_SHEETS_DIR}",
            )

    def _switch_preset_excel(self, path: str, force_overwrite: bool = False) -> None:
        if not os.path.isfile(path):
            messagebox.showwarning("Sheet Not Found", f"Prompt sheet does not exist yet:\n{path}")
            return
        self.xlsx_var.set(path)
        self.start_id_var.set("")
        self.end_id_var.set("")
        self.monster_group_var.set("All")
        if force_overwrite:
            self.skip_existing_var.set(False)
            self.category_var.set("All")
        else:
            self.skip_existing_var.set(True)
            self.category_var.set("All")
        self.session_saved_keys.clear()
        self._load_queue(silent=False, copy_first=self.auto_copy_next_var.get())

    def _browse_excel(self) -> None:
        path = filedialog.askopenfilename(
            initialdir=DEFAULT_DOCS_DIR if os.path.isdir(DEFAULT_DOCS_DIR) else r"d:\deck game",
            filetypes=[("Excel Files", "*.xlsx")],
        )
        if path:
            self.xlsx_var.set(path)
            self.start_id_var.set("")
            self.end_id_var.set("")
            self.monster_group_var.set("All")
            self.skip_existing_var.set(True)
            self.category_var.set("All")
            self.session_saved_keys.clear()
            self._load_queue(silent=False, copy_first=self.auto_copy_next_var.get())

    def _browse_unity(self) -> None:
        path = filedialog.askdirectory(initialdir=self.unity_dir_var.get() or r"d:\deck game")
        if path:
            self.unity_dir_var.set(path)
            self._load_queue(silent=False, copy_first=self.auto_copy_next_var.get())

    def _browse_exe(self) -> None:
        path = filedialog.askdirectory(initialdir=self.exe_dir_var.get() or r"d:\deck game")
        if path:
            self.exe_dir_var.set(path)

    def _browse_dl(self) -> None:
        path = filedialog.askdirectory(initialdir=self.dl_var.get() or DEFAULT_DOWNLOADS_DIR)
        if path:
            self.dl_var.set(path)
            if self.watching:
                self._stop_watching()
                self._start_watching(auto_launch=True)

    def _log(self, msg: str) -> None:
        stamp = time.strftime("%H:%M:%S")
        self.ui_queue.put(("log", f"[{stamp}] {msg}\n"))

    def _get_target_roots(self) -> list[str]:
        roots = []
        u = self.unity_dir_var.get().strip()
        if u:
            roots.append(u)
        e = self.exe_dir_var.get().strip()
        if self.mirror_exe_var.get() and e and os.path.normcase(e) != os.path.normcase(u):
            roots.append(e)
        return roots

    def _load_queue(self, silent: bool = False, copy_first: bool = False) -> None:
        xlsx = self.xlsx_var.get().strip()
        unity_dir = self.unity_dir_var.get().strip()
        if not xlsx or not os.path.isfile(xlsx):
            if not silent:
                messagebox.showerror("Invalid Excel", "Please select a valid .xlsx prompt sheet.")
            return

        try:
            self.all_tasks = load_excel_prompts(xlsx, self.cards_meta)
        except Exception as exc:
            if not silent:
                messagebox.showerror("Load Error", str(exc))
            return

        try:
            start_id = int(self.start_id_var.get().strip()) if self.start_id_var.get().strip() else None
            end_id = int(self.end_id_var.get().strip()) if self.end_id_var.get().strip() else None
        except ValueError:
            messagebox.showerror("Invalid Range", "Start ID and End ID must be integers.")
            return

        installed = scan_unity_installed_stems(unity_dir) if unity_dir else {k: set() for k in SUBFOLDER_BY_TYPE}
        cat_filter = self.category_var.get().strip().lower()
        mgrp_filter = self.monster_group_var.get().strip().lower()

        filtered: list[CardTask] = []
        for t in self.all_tasks:
            if start_id is not None and t.card_id < start_id:
                continue
            if end_id is not None and t.card_id > end_id:
                continue
            if cat_filter != "all" and t.card_type != cat_filter:
                continue
            if mgrp_filter != "all":
                mc = (t.monster_category or "").strip().lower()
                if mgrp_filter == "regular" and mc != "regular":
                    continue
                elif mgrp_filter == "a/b stance" and mc != "ab_stance":
                    continue
                elif mgrp_filter == "evolving (all)" and not mc.startswith("evolving"):
                    continue
                elif mgrp_filter == "evolving s1" and mc != "evolving_s1":
                    continue
                elif mgrp_filter == "evolving s2" and mc != "evolving_s2":
                    continue
                elif mgrp_filter == "evolving s3" and mc != "evolving_s3":
                    continue
            if t.task_key in self.session_saved_keys:
                continue
            if self.skip_existing_var.get() and t.stem in installed.get(t.card_type, set()):
                continue
            filtered.append(t)

        self.queue_tasks = filtered
        self.current_idx = 0
        self._rebuild_listbox()
        self._refresh_active_card(copy_clip=bool(copy_first and filtered))
        counts = ", ".join(f"{k.capitalize()}={sum(1 for x in filtered if x.card_type == k)}" for k in ("monster", "covenant", "spell", "leader"))
        mode_lbl = "skip-existing ON" if self.skip_existing_var.get() else "OVERWRITE ALL"
        self._log(f"Scanned Unity ({mode_lbl}) -> {len(filtered)} queued ({counts}).")

    def _rebuild_listbox(self) -> None:
        self.queue_listbox.delete(0, tk.END)
        tag_map = {"monster": "MON", "covenant": "COV", "spell": "SPL", "leader": "LDR"}
        for t in self.queue_tasks:
            is_fix = any(k in t.status_note.upper() for k in ("FIX", "REPLACE", "OVERWRITE"))
            if t.stage >= 2:
                tag = f"S{t.stage}"
            else:
                tag = "FIX" if is_fix else tag_map.get(t.card_type, "CRD")
            self.queue_listbox.insert(tk.END, f"#{t.card_id:<4} [{tag}] {t.card_name[:20]}")

    def _on_listbox_select(self, _event) -> None:
        sel = self.queue_listbox.curselection()
        if not sel:
            return
        idx = int(sel[0])
        if 0 <= idx < len(self.queue_tasks) and idx != self.current_idx:
            self.current_idx = idx
            self._refresh_active_card(copy_clip=self.auto_copy_next_var.get())

    def _set_clipboard(self, text: str) -> None:
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self.root.update_idletasks()

    def _refresh_active_card(self, copy_clip: bool) -> None:
        total = len(self.queue_tasks)
        if total == 0 or self.current_idx >= total:
            self.active_card_var.set("Queue Empty — All selected missing cards are installed in Unity!")
            self.progress_var.set(f"Saved: {self.saved_count} | Missing: 0")
            self.prompt_box.delete("1.0", tk.END)
            return

        task = self.queue_tasks[self.current_idx]
        target_rel = f"{task.subfolder}\\{task.filename}"
        stage_lbl = f" [STAGE {task.stage}]" if task.stage >= 2 else ""
        ref_path = self._resolve_ref_image_path(task)
        ref_hint = f"  |  REF: {os.path.basename(ref_path)}" if ref_path else (f"  |  NEED REF: {task.ref_filename}" if task.ref_filename else "")
        self.active_card_var.set(f"ACTIVE: #{task.card_id}{stage_lbl} — {task.card_name}  ->  Unity\\{target_rel}{ref_hint}")
        self.progress_var.set(f"Saved: {self.saved_count} | Missing {self.current_idx + 1} / {total}")

        if hasattr(self, "copy_ref_btn"):
            if ref_path:
                self.copy_ref_btn.config(state=tk.NORMAL, bg="#4F46E5", text=f"Copy Ref ({os.path.basename(ref_path)})")
                self.preview_hdr_var.set(f"Attach REF: {os.path.basename(ref_path)}")
                self._update_preview_widget(ref_path)
            else:
                self.copy_ref_btn.config(state=tk.DISABLED, bg="#4F46E5", text="Copy Ref Image")

        self.prompt_box.delete("1.0", tk.END)
        self.prompt_box.insert("1.0", task.prompt)

        self.queue_listbox.selection_clear(0, tk.END)
        self.queue_listbox.selection_set(self.current_idx)
        self.queue_listbox.see(self.current_idx)

        if copy_clip:
            self._set_clipboard(task.prompt)
            self._log(f"AUTO-COPIED #{task.card_id}{stage_lbl} ({target_rel}) to Clipboard!" + (f" [Attach REF: {os.path.basename(ref_path)}]" if ref_path else ""))

    def _resolve_ref_image_path(self, task: CardTask) -> str | None:
        if not task.ref_filename:
            return None
        unity_dir = self.unity_dir_var.get().strip()
        ref_stem = os.path.splitext(task.ref_filename)[0]
        for ext in VALID_EXTS:
            cand = os.path.join(unity_dir, task.subfolder, ref_stem + ext)
            if os.path.isfile(cand):
                return cand
        return None

    def _copy_ref_image_to_clipboard(self) -> None:
        if self.current_idx >= len(self.queue_tasks):
            return
        task = self.queue_tasks[self.current_idx]
        ref_path = self._resolve_ref_image_path(task)
        if not ref_path:
            messagebox.showinfo("Reference Missing", f"Generate and install Stage {task.stage - 1} ({task.ref_filename}) first!")
            return
        try:
            copy_image_to_clipboard_win32(ref_path)
            self.status_var.set(f"Copied image {os.path.basename(ref_path)} to Clipboard -> Ctrl+V directly into Gemini!")
            self._log(f"COPIED REF IMAGE: {ref_path} -> press Ctrl+V in Gemini to attach!")
            self.copy_ref_btn.config(text="Ref Copied!", bg="#16A34A")
            self.root.after(900, lambda: self._refresh_active_card(copy_clip=False))
        except Exception as exc:
            messagebox.showerror("Clipboard Error", f"Could not copy image to clipboard:\n{exc}")

    def _copy_current_prompt(self) -> None:
        if not self.watching and self.queue_tasks:
            self._start_watching(auto_launch=True)
        if self.current_idx < len(self.queue_tasks):
            task = self.queue_tasks[self.current_idx]
            self._set_clipboard(task.prompt)
            self.status_var.set(f"Copied #{task.card_id} ({task.card_name}) -> paste & download -> installs straight to Unity/{task.subfolder}/{task.filename}")
            self._log(f"COPIED #{task.card_id} ({task.subfolder}/{task.filename}).")
            self.copy_btn.config(text="Copied!", bg="#16A34A")
            self.root.after(800, lambda: self.copy_btn.config(text="Copy Current Prompt", bg="#0284C7"))

    def _copy_next_prompt(self) -> None:
        if not self.watching and self.queue_tasks:
            self._start_watching(auto_launch=True)
        next_idx = self.current_idx + 1
        if next_idx < len(self.queue_tasks):
            nxt = self.queue_tasks[next_idx]
            cur = self.queue_tasks[self.current_idx] if self.current_idx < len(self.queue_tasks) else None
            self._set_clipboard(nxt.prompt)
            cur_note = f" | Still watching saves for #{cur.card_id}" if cur else ""
            self.status_var.set(f"Copied NEXT #{nxt.card_id} ({nxt.card_name}){cur_note}")
            self._log(f"COPIED NEXT #{nxt.card_id} ({nxt.subfolder}/{nxt.filename}) to Clipboard{cur_note}.")
            self.copy_next_btn.config(text=f"Copied #{nxt.card_id}!", bg="#16A34A")
            self.root.after(900, lambda: self.copy_next_btn.config(text="Copy Next Prompt", bg="#0891B2"))
        else:
            self.status_var.set("No next card left in queue — current card is the last one.")
            self._log("Copy Next: already at the last card in queue.")

    def _grab_latest_in_downloads(self) -> None:
        if self.current_idx >= len(self.queue_tasks):
            messagebox.showinfo("Queue Empty", "No active missing card in queue.")
            return
        dl_dir = self.dl_var.get().strip()
        if not os.path.isdir(dl_dir):
            messagebox.showerror("Invalid Folder", f"Downloads folder not found: {dl_dir}")
            return
        candidates = []
        for fn in os.listdir(dl_dir):
            low = fn.lower()
            if low.endswith(TEMP_EXTS) or not low.endswith(VALID_EXTS):
                continue
            fp = os.path.join(dl_dir, fn)
            if os.path.isfile(fp) and os.path.getsize(fp) > 4096:
                candidates.append((os.path.getmtime(fp), fp))
        if not candidates:
            messagebox.showinfo("No Images Found", f"No image files found in:\n{dl_dir}")
            return
        candidates.sort(reverse=True)
        self._handle_downloaded_file(candidates[0][1], force_even_if_paused=True)

    def _advance_and_export_next_10(self) -> None:
        if not self.queue_tasks:
            messagebox.showinfo("Queue Empty", "No cards in queue.")
            return
        next_idx = self.current_idx + BATCH_SIZE
        if next_idx >= len(self.queue_tasks):
            messagebox.showinfo("End of Queue", f"You reached the end of the queue ({len(self.queue_tasks)} total).")
            return
        self.current_idx = next_idx
        self._refresh_active_card(copy_clip=False)
        self._export_next_10_excel()
        if hasattr(self, "next_10_btn"):
            end_i = min(len(self.queue_tasks), self.current_idx + BATCH_SIZE)
            self.next_10_btn.config(text=f"✓ {self.current_idx + 1}-{end_i} Ready!", bg="#16A34A")
            self.root.after(1200, lambda: self.next_10_btn.config(text=f"Next {BATCH_SIZE} ▶", bg="#7C3AED"))

    def _export_next_10_excel(self) -> None:
        if self.current_idx >= len(self.queue_tasks):
            messagebox.showinfo("Queue Empty", "No remaining cards left to export.")
            return

        batch = self.queue_tasks[self.current_idx : self.current_idx + BATCH_SIZE]
        desk_dir = os.path.join(os.path.expanduser("~"), "Desktop")
        os.makedirs(desk_dir, exist_ok=True)
        start_num = self.current_idx + 1
        end_num = self.current_idx + len(batch)
        out_path = os.path.join(desk_dir, f"Batch_{start_num}_to_{end_num}.md")

        is_leader_batch = all(t.card_type == "leader" for t in batch)
        filenames_csv = ", ".join(t.filename for t in batch)
        zip_name = f"Batch_{start_num}_to_{end_num}.zip"
        if is_leader_batch:
            md_lines = [
                f"# Deck of Veils — Batch {len(batch)} Leader War-Relic Prompts ({self.current_idx + 1}–{self.current_idx + len(batch)} of {len(self.queue_tasks)})",
                "",
                "> **MANDATORY INSTRUCTIONS FOR GEMINI (LEADER RELIC BLUEPRINT ALIGNMENT):**",
                f"> 1. Generate ALL {len(batch)} separate images in exact order (1 to {len(batch)}) as **strictly 1:1 Square (`1024x1024`) circular relic medallions** following the EXACT circle diameter (`922px`), center, and slender ring thickness of the attached **`LEADER_BLUEPRINT_1024x1024.png`** template.",
                "> 2. Each card has its own Tribe-matched slender circular medallion frame; 100% of every relic and glow MUST stay strictly INSIDE the ring (ZERO pop-out), with pure flat `#000000` pitch-black outside the circle.",
                f"> 3. Save each generated image using its EXACT filename: `{filenames_csv}` and **PACKAGE ALL {len(batch)} IMAGES INTO ONE DOWNLOADABLE ZIP FILE (`{zip_name}`) AND GIVE ME THE DOWNLOAD LINK**.",
                "",
            ]
        else:
            md_lines = [
                f"# Deck of Veils — Batch {len(batch)} Card Art Prompts ({self.current_idx + 1}–{self.current_idx + len(batch)} of {len(self.queue_tasks)})",
                "",
                "> **MANDATORY INSTRUCTIONS FOR GEMINI:**",
                f"> 1. Generate ALL {len(batch)} separate images in exact order (1 to {len(batch)}) as **independent Vertical 3:4 Portrait images** (DO NOT carry over colors, poses, or backgrounds between images).",
                f"> 2. Save each generated image using its EXACT filename: `{filenames_csv}`.",
                f"> 3. **PACKAGE ALL {len(batch)} IMAGES INTO ONE DOWNLOADABLE ZIP FILE (`{zip_name}`) AND GIVE ME THE DOWNLOAD LINK** so I can download all {len(batch)} images in a single click!",
                "",
            ]
        prompt_blocks = []
        for order_i, t in enumerate(batch, start=1):
            md_lines.append(f"## {order_i}. `{t.filename}` — {t.card_name} (#{t.card_id})")
            md_lines.append(t.prompt)
            md_lines.append("")
            prompt_blocks.append(f"### {order_i}. {t.filename}\n{t.prompt}")

        md_text = "\n".join(md_lines)
        try:
            with open(out_path, "w", encoding="utf-8") as mf:
                mf.write(md_text)
        except Exception as exc:
            messagebox.showerror("Export Failed", f"Could not save Markdown file to Desktop:\n{exc}")
            return

        self.batch_export_time = time.time()
        self.batch_expected_ids = [t.stem for t in batch]

        aspect_rule = (
            "strictly 1:1 Square aspect ratio (1024x1024) matching the exact circular diameter and slender ring thickness of the attached LEADER_BLUEPRINT_1024x1024.png"
            if is_leader_batch
            else "Vertical 3:4 Portrait aspect ratio"
        )
        blueprint_rule = (
            "5. BLUEPRINT ALIGNMENT (MANDATORY): Follow the attached `LEADER_BLUEPRINT_1024x1024.png` for the EXACT circular diameter (922px), center, and slender ring width on EVERY image — 100% of the relic and glow strictly INSIDE the ring (ZERO pop-out), pure flat #000000 pitch-black outside!\n"
            if is_leader_batch
            else ""
        )
        gemini_prompt = (
            f"Generate ALL {len(batch)} separate card artworks in exact order (1 to {len(batch)}) AND package all {len(batch)} images into ONE single downloadable ZIP file named `{zip_name}`!\n"
            "STRICT RULES:\n"
            f"1. Treat each card (1 to {len(batch)}) as a 100% isolated, independent image — DO NOT carry over colors, poses, or backgrounds from previous images.\n"
            f"2. Follow each prompt verbatim in {aspect_rule}.\n"
            f"3. Name every image inside the ZIP using its EXACT Filename: {filenames_csv}.\n"
            f"4. MANDATORY OUTPUT: Put all {len(batch)} generated images inside `{zip_name}` and give me the direct download link for `{zip_name}` so I can download them all at once!\n"
            f"{blueprint_rule}\n"
            + "\n\n".join(prompt_blocks)
        )
        self._set_clipboard(gemini_prompt)

        ids_label = ", ".join(f"#{t.card_id}" for t in batch)
        range_lbl = f"{self.current_idx + 1}-{self.current_idx + len(batch)}/{len(self.queue_tasks)}"
        self.batch_info_var.set(f"[{range_lbl}] {ids_label} -> {os.path.basename(out_path)} | Prompt copied!")
        self.status_var.set(f"Saved {os.path.basename(out_path)} ({len(batch)} prompts) & copied Gemini generation prompt to clipboard!")
        self._log(f"BATCH MD EXPORTED [{range_lbl}] ({len(batch)} cards): {ids_label} -> {out_path}")

        self.export_batch_btn.config(text=f"Exported {len(batch)} (.md)!", bg="#16A34A")
        self.root.after(1200, lambda: self.export_batch_btn.config(text=f"Export {BATCH_SIZE} (.md) + Copy Prompt", bg="#2563EB"))

    def _collect_batch_files(self, dl_dir: str, max_count: int) -> tuple[list[str], str | None]:
        """Collect either images inside a new ZIP or standalone image files (chronological oldest->newest)."""
        min_mtime = (self.batch_export_time - 2.0) if self.batch_export_time else 0.0

        zips = []
        imgs = []
        for fn in os.listdir(dl_dir):
            low = fn.lower()
            if low.endswith(TEMP_EXTS):
                continue
            fp = os.path.join(dl_dir, fn)
            if not os.path.isfile(fp) or os.path.getsize(fp) <= 1024:
                continue
            mt = os.path.getmtime(fp)
            if low.endswith(".zip") and mt >= min_mtime:
                zips.append((mt, fp))
            elif low.endswith(VALID_EXTS) and os.path.getsize(fp) > 4096:
                imgs.append((mt, fp))

        if zips and (not imgs or max(z[0] for z in zips) > max(i[0] for i in imgs)):
            zips.sort(reverse=True)
            zip_path = zips[0][1]
            tmp_dir = tempfile.mkdtemp(prefix="card_batch_")
            with zipfile.ZipFile(zip_path, "r") as zf:
                zf.extractall(tmp_dir)
            extracted = []
            for root_d, _, fns in os.walk(tmp_dir):
                for fn in fns:
                    if fn.lower().endswith(VALID_EXTS):
                        extracted.append(os.path.join(root_d, fn))
            # Natural sort so 1.png, 2.png, ..., 10.png stay in exact numeric order (not 1, 10, 2!)
            def _nat_key(p: str) -> list:
                return [int(tok) if tok.isdigit() else tok.lower() for tok in re.split(r"(\d+)", os.path.basename(p))]
            extracted.sort(key=_nat_key)
            return extracted[:max_count], zip_path

        if self.batch_export_time:
            recent = [(mt, fp) for mt, fp in imgs if mt >= min_mtime]
            if recent:
                recent.sort(key=lambda x: x[0])  # chronological oldest -> newest (1st downloaded -> last)
                return [fp for _, fp in recent[:max_count]], None

        # Fallback: take up to max_count newest files, ordered chronologically oldest -> newest
        imgs.sort(key=lambda x: x[0], reverse=True)
        picked = imgs[:max_count]
        picked.sort(key=lambda x: x[0])
        return [fp for _, fp in picked], None

    def _install_batch_from_downloads(self) -> None:
        if self.current_idx >= len(self.queue_tasks):
            messagebox.showinfo("Queue Empty", "No active missing cards left in queue.")
            return
        dl_dir = self.dl_var.get().strip()
        if not os.path.isdir(dl_dir):
            messagebox.showerror("Invalid Folder", f"Downloads folder not found: {dl_dir}")
            return
        targets = self._get_target_roots()
        if not targets:
            return

        remaining = self.queue_tasks[self.current_idx:]
        limit = min(BATCH_SIZE, len(remaining))
        files, zip_src = self._collect_batch_files(dl_dir, limit)
        if not files:
            messagebox.showinfo("No Batch Images Found", f"No matching images or ZIP found in:\n{dl_dir}")
            return

        # Smart matching: exact stem (1471 or 1471_s2) -> matching card in remaining; otherwise sequential order
        by_stem = {t.stem: t for t in remaining}
        used_keys: set[tuple[str, str]] = set()
        pairings: list[tuple[str, CardTask]] = []
        seq_ptr = 0

        for fp in files:
            stem = os.path.splitext(os.path.basename(fp))[0].strip().lower()
            matched_task: CardTask | None = None
            if re.fullmatch(r"\d+(_s[23])?", stem):
                if stem in by_stem and by_stem[stem].task_key not in used_keys:
                    matched_task = by_stem[stem]
            if matched_task is None:
                while seq_ptr < len(remaining) and remaining[seq_ptr].task_key in used_keys:
                    seq_ptr += 1
                if seq_ptr < len(remaining):
                    matched_task = remaining[seq_ptr]
                    seq_ptr += 1
            if matched_task is not None:
                used_keys.add(matched_task.task_key)
                pairings.append((fp, matched_task))

        if not pairings:
            messagebox.showinfo("No Matches", "Could not match downloaded files to queue.")
            return

        preview_lines = "\n".join(
            f"{i+1}. {os.path.basename(fp)}  ->  {t.subfolder}/{t.filename} ({t.card_name})"
            for i, (fp, t) in enumerate(pairings)
        )
        if not messagebox.askyesno("Confirm Batch Install", f"Install {len(pairings)} card images to Unity & Exe?\n\n{preview_lines}"):
            return

        installed_now = 0
        last_dest = ""
        for fp, task in pairings:
            key = (fp, os.path.getmtime(fp), os.path.getsize(fp))
            self.processed_file_keys.add(key)
            try:
                saved_paths = save_image_to_targets(fp, task, targets)
                last_dest = saved_paths[0]
                self.saved_count += 1
                self.session_saved_keys.add(task.task_key)
                installed_now += 1
                self._log(f"BATCH INSTALLED: {os.path.basename(fp)} -> {saved_paths[0]}" + (" (+ Exe)" if len(saved_paths) > 1 else ""))
                if self.remove_dl_var.get() and os.path.dirname(fp) == dl_dir:
                    try:
                        os.remove(fp)
                    except Exception:
                        pass
            except Exception as exc:
                self._log(f"Batch error on {os.path.basename(fp)}: {exc}")

        if zip_src and self.remove_dl_var.get():
            try:
                os.remove(zip_src)
            except Exception:
                pass

        if last_dest:
            self._update_preview_widget(last_dest)

        # Advance past all newly installed tasks cleanly
        while self.current_idx < len(self.queue_tasks) and self.queue_tasks[self.current_idx].task_key in self.session_saved_keys:
            self.current_idx += 1

        self.batch_export_time = None
        self.batch_expected_ids = []
        self._refresh_active_card(copy_clip=self.auto_copy_next_var.get())
        self.batch_info_var.set(f"Batch installed {installed_now} cards! Ready for next {BATCH_SIZE}.")
        self.status_var.set(f"Batch installed {installed_now} card images straight into Unity & Exe!")

    def _prev_card(self) -> None:
        if self.current_idx > 0:
            self.current_idx -= 1
            self._refresh_active_card(copy_clip=self.auto_copy_next_var.get())

    def _next_card(self) -> None:
        if self.current_idx + 1 < len(self.queue_tasks):
            self.current_idx += 1
            self._refresh_active_card(copy_clip=self.auto_copy_next_var.get())
        else:
            self._log("Reached end of missing queue.")

    def _start_watching(self, auto_launch: bool = False) -> None:
        if self.watching:
            return
        if not self.queue_tasks:
            self._load_queue(silent=auto_launch)
        if not self.queue_tasks:
            if not auto_launch:
                messagebox.showinfo("Queue Empty", "No missing cards left in Unity!")
            return

        dl_dir = self.dl_var.get().strip()
        if not os.path.isdir(dl_dir):
            if not auto_launch:
                messagebox.showerror("Invalid Downloads Folder", f"Folder not found: {dl_dir}")
            return

        self.watching = True
        self.stop_event.clear()
        self.watch_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)

        if not auto_launch and self.auto_copy_next_var.get():
            self._refresh_active_card(copy_clip=True)
        self.status_var.set("WATCHING Downloads -> new images auto-convert & install directly into Unity StreamingAssets + Exe!")
        self._log(f"Watcher ACTIVE: {dl_dir} -> {self.unity_dir_var.get()}")

        self.watcher_thread = threading.Thread(target=self._watch_downloads_loop, args=(dl_dir,), daemon=True)
        self.watcher_thread.start()

    def _stop_watching(self) -> None:
        self.watching = False
        self.stop_event.set()
        self.watch_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)
        self.status_var.set("Watcher paused.")
        self._log("Stopped watching Downloads.")

    def _watch_downloads_loop(self, dl_dir: str) -> None:
        baseline: set[tuple[str, float, int]] = set()
        try:
            for fn in os.listdir(dl_dir):
                fp = os.path.join(dl_dir, fn)
                if os.path.isfile(fp):
                    baseline.add((fp, os.path.getmtime(fp), os.path.getsize(fp)))
        except Exception:
            pass

        while not self.stop_event.is_set():
            try:
                entries = os.listdir(dl_dir)
            except Exception:
                time.sleep(0.5)
                continue

            for fn in sorted(entries):
                low = fn.lower()
                if low.endswith(TEMP_EXTS) or not (low.endswith(VALID_EXTS) or low.endswith(".zip")):
                    continue
                full_p = os.path.join(dl_dir, fn)
                if not os.path.isfile(full_p):
                    continue
                try:
                    mtime = os.path.getmtime(full_p)
                    s1 = os.path.getsize(full_p)
                    key = (full_p, mtime, s1)
                    if key in baseline or key in self.processed_file_keys:
                        continue
                    time.sleep(0.45)
                    if not os.path.isfile(full_p):
                        continue
                    s2 = os.path.getsize(full_p)
                    if s2 == 0 or s1 != s2:
                        continue
                except OSError:
                    continue

                self.ui_queue.put(("downloaded_file", (full_p, mtime, s2)))

            time.sleep(0.4)

    def _handle_downloaded_zip(self, zip_path: str, key: tuple[str, float, int] | None = None) -> None:
        """Automatically extracts a downloaded ZIP from Gemini and installs all images into Unity & Exe."""
        if key:
            self.processed_file_keys.add(key)
        targets = self._get_target_roots()
        if not targets:
            return
        tmp_dir = tempfile.mkdtemp(prefix="card_autozip_")
        try:
            with zipfile.ZipFile(zip_path, "r") as zf:
                zf.extractall(tmp_dir)
        except Exception as exc:
            self._log(f"ZIP read failed ({os.path.basename(zip_path)}): {exc}")
            shutil.rmtree(tmp_dir, ignore_errors=True)
            return

        extracted: list[str] = []
        for root_d, _, fns in os.walk(tmp_dir):
            for fn in fns:
                if fn.lower().endswith(VALID_EXTS):
                    extracted.append(os.path.join(root_d, fn))
        if not extracted:
            self._log(f"ZIP ignored (no card images inside): {os.path.basename(zip_path)}")
            shutil.rmtree(tmp_dir, ignore_errors=True)
            return

        def _nat_key(p: str) -> list:
            return [int(tok) if tok.isdigit() else tok.lower() for tok in re.split(r"(\d+)", os.path.basename(p))]
        extracted.sort(key=_nat_key)

        remaining = self.queue_tasks[self.current_idx:]
        by_stem = {t.stem: t for t in remaining}
        used_keys: set[tuple[str, str]] = set()
        installed_now = 0
        last_dest = ""
        seq_ptr = 0

        for fp in extracted:
            stem = os.path.splitext(os.path.basename(fp))[0].strip().lower()
            matched_task: CardTask | None = None
            if re.fullmatch(r"\d+(_s[23])?", stem) and stem in by_stem and by_stem[stem].task_key not in used_keys:
                matched_task = by_stem[stem]
            if matched_task is None:
                while seq_ptr < len(remaining) and remaining[seq_ptr].task_key in used_keys:
                    seq_ptr += 1
                if seq_ptr < len(remaining):
                    matched_task = remaining[seq_ptr]
                    seq_ptr += 1
            if matched_task is None:
                break
            used_keys.add(matched_task.task_key)
            try:
                saved_paths = save_image_to_targets(fp, matched_task, targets)
                last_dest = saved_paths[0]
                self.saved_count += 1
                self.session_saved_keys.add(matched_task.task_key)
                installed_now += 1
                self._log(f"AUTO-ZIP INSTALLED: {os.path.basename(fp)} -> {saved_paths[0]}")
            except Exception as exc:
                self._log(f"AUTO-ZIP error on {os.path.basename(fp)}: {exc}")

        shutil.rmtree(tmp_dir, ignore_errors=True)
        if installed_now > 0 and self.remove_dl_var.get():
            try:
                os.remove(zip_path)
            except Exception:
                pass
        if last_dest:
            self._update_preview_widget(last_dest)
        while self.current_idx < len(self.queue_tasks) and self.queue_tasks[self.current_idx].task_key in self.session_saved_keys:
            self.current_idx += 1
        self._refresh_active_card(copy_clip=self.auto_copy_next_var.get())
        self.status_var.set(f"Auto-extracted ZIP ({os.path.basename(zip_path)}): installed {installed_now} card images!")

    def _handle_downloaded_file(self, src_path: str, key: tuple[str, float, int] | None = None, force_even_if_paused: bool = False) -> None:
        if (not self.watching and not force_even_if_paused) or self.current_idx >= len(self.queue_tasks):
            return
        if key and key in self.processed_file_keys:
            return
        if not os.path.isfile(src_path):
            return
        if src_path.lower().endswith(".zip"):
            self._handle_downloaded_zip(src_path, key=key)
            return

        task = self.queue_tasks[self.current_idx]
        targets = self._get_target_roots()
        if not targets:
            return

        try:
            saved_paths = save_image_to_targets(src_path, task, targets)
        except PermissionError as exc:
            self._log(f"File still locked by browser ({os.path.basename(src_path)}), retrying: {exc}")
            return
        except Exception as exc:
            if key:
                self.processed_file_keys.add(key)
            self._log(f"Skipped {os.path.basename(src_path)}: {exc}")
            return

        if key:
            self.processed_file_keys.add(key)

        if self.remove_dl_var.get():
            for _ in range(5):
                try:
                    os.remove(src_path)
                    break
                except PermissionError:
                    time.sleep(0.35)
                except Exception:
                    break

        if winsound is not None:
            try:
                winsound.MessageBeep(winsound.MB_OK)
            except Exception:
                pass

        self.saved_count += 1
        self.session_saved_keys.add(task.task_key)
        primary_dest = saved_paths[0]
        self.preview_hdr_var.set(f"Installed: {task.filename}")
        self._update_preview_widget(primary_dest)
        spell_note = " [750x1068 Parchment Alpha PNG]" if task.card_type == "spell" else ""
        self._log(
            f"INSTALLED{spell_note}: {os.path.basename(src_path)} -> {primary_dest}"
            + (f" (+ mirrored to Exe)" if len(saved_paths) > 1 else "")
        )

        self.current_idx += 1
        if self.current_idx >= len(self.queue_tasks):
            self._refresh_active_card(copy_clip=False)
            self._stop_watching()
            messagebox.showinfo("Completed", f"All {self.saved_count} missing cards in queue are now installed in Unity & Exe!")
        else:
            self._refresh_active_card(copy_clip=self.auto_copy_next_var.get())
            nxt = self.queue_tasks[self.current_idx]
            if self.auto_copy_next_var.get():
                self.status_var.set(f"Installed {task.subfolder}/{task.filename}! NEXT COPIED: #{nxt.card_id} ({nxt.card_name})")
            else:
                self.status_var.set(f"Installed {task.subfolder}/{task.filename}! Ready for #{nxt.card_id}.")

    def _update_preview_widget(self, img_path: str) -> None:
        try:
            im = Image.open(img_path)
            im.thumbnail((224, 300), Image.Resampling.LANCZOS)
            self.preview_photo = ImageTk.PhotoImage(im)
            self.preview_label.config(image=self.preview_photo, text="")
        except Exception:
            pass

    def _poll_ui_queue(self) -> None:
        try:
            while True:
                kind, payload = self.ui_queue.get_nowait()
                if kind == "log":
                    self.log_box.insert(tk.END, str(payload))
                    self.log_box.see(tk.END)
                elif kind == "downloaded_file":
                    fp, mt, sz = payload
                    self._handle_downloaded_file(fp, (fp, mt, sz))
        except queue.Empty:
            pass
        self.root.after(150, self._poll_ui_queue)


def _hide_dedicated_console_window() -> None:
    """Hide popup DOS console when double-clicked via python.exe without affecting existing terminals."""
    if os.name != "nt":
        return
    try:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        user32 = ctypes.windll.user32
        hwnd = kernel32.GetConsoleWindow()
        if hwnd:
            pids = (ctypes.c_uint * 4)()
            count = kernel32.GetConsoleProcessList(pids, 4)
            if 0 < count <= 2:
                user32.ShowWindow(hwnd, 0)
    except Exception:
        pass


def main() -> None:
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w", encoding="utf-8")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w", encoding="utf-8")
    _hide_dedicated_console_window()
    root = tk.Tk()
    CardArtAssistantApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
