import os
import shutil
from collections import deque
import numpy as np
from PIL import Image, ImageFilter

DL_ROOT = r"C:\Users\mohamed\Downloads"
OUT_DIR = r"d:\deck game\UnityGame\Assets\Resources\UI\Astrolabe"
os.makedirs(OUT_DIR, exist_ok=True)


def flood_fill_white_alpha(img_rgb: Image.Image, seed_center: bool = False,
                           white_thresh: int = 208, sat_thresh: int = 18) -> Image.Image:
    """
    Ultra-clean flood-fill white & soft-gray-shadow background removal with:
    1. Exterior BFS removing both pure #FFFFFF and soft neutral gray AI drop-shadows (min_c>=208, sat<=18).
    2. Interior pure-white pocket removal (min_c>=242, sat<=12) for enclosed filigree loops/crescents/chains
       while preserving small specular highlights.
    3. Clean 1px edge trim + RGB edge-color bleeding (alpha padding) so ZERO black or gray fringe ever appears.
    """
    arr = np.asarray(img_rgb, dtype=np.uint8)
    h, w, _ = arr.shape
    r = arr[:, :, 0].astype(np.int16)
    g = arr[:, :, 1].astype(np.int16)
    b = arr[:, :, 2].astype(np.int16)

    min_c = np.minimum(np.minimum(r, g), b)
    max_c = np.maximum(np.maximum(r, g), b)
    sat = max_c - min_c
    # Exterior background includes pure white AND faint neutral gray drop-shadow haze on white
    is_ext_bg = (min_c >= white_thresh) & (sat <= sat_thresh)

    visited = np.zeros((h, w), dtype=np.bool_)
    q = deque()

    def try_seed(y, x):
        if 0 <= y < h and 0 <= x < w and not visited[y, x] and is_ext_bg[y, x]:
            visited[y, x] = True
            q.append((y, x))

    for x in range(w):
        try_seed(0, x)
        try_seed(h - 1, x)
    for y in range(h):
        try_seed(y, 0)
        try_seed(y, w - 1)

    if seed_center:
        cy, cx = h // 2, w // 2
        for dy in range(-12, 13, 2):
            for dx in range(-12, 13, 2):
                try_seed(cy + dy, cx + dx)

    while q:
        y, x = q.popleft()
        if y > 0 and not visited[y - 1, x] and is_ext_bg[y - 1, x]:
            visited[y - 1, x] = True
            q.append((y - 1, x))
        if y + 1 < h and not visited[y + 1, x] and is_ext_bg[y + 1, x]:
            visited[y + 1, x] = True
            q.append((y + 1, x))
        if x > 0 and not visited[y, x - 1] and is_ext_bg[y, x - 1]:
            visited[y, x - 1] = True
            q.append((y, x - 1))
        if x + 1 < w and not visited[y, x + 1] and is_ext_bg[y, x + 1]:
            visited[y, x + 1] = True
            q.append((y, x + 1))

    # Also remove enclosed pure-white filigree holes (e.g., inside crescents, chains, corner arcs)
    # Keep tiny bright specular glints (< 20px) intact by checking only pure-white pockets >= 20px
    pure_white_inside = (~visited) & (min_c >= 242) & (sat <= 12)
    if np.any(pure_white_inside):
        hole_checked = np.zeros((h, w), dtype=np.bool_)
        ys_w, xs_w = np.where(pure_white_inside)
        for sy, sx in zip(ys_w, xs_w):
            if hole_checked[sy, sx]:
                continue
            comp = [(int(sy), int(sx))]
            hole_checked[sy, sx] = True
            ci = 0
            while ci < len(comp):
                cy, cx = comp[ci]
                ci += 1
                for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
                    if 0 <= ny < h and 0 <= nx < w and not hole_checked[ny, nx] and pure_white_inside[ny, nx]:
                        hole_checked[ny, nx] = True
                        comp.append((ny, nx))
            if len(comp) >= 24:
                for cy, cx in comp:
                    visited[cy, cx] = True

    bg_mask = visited

    # 1px & 2px boundary band around removed background
    dil1 = bg_mask.copy()
    dil1[1:, :] |= bg_mask[:-1, :]
    dil1[:-1, :] |= bg_mask[1:, :]
    dil1[:, 1:] |= bg_mask[:, :-1]
    dil1[:, :-1] |= bg_mask[:, 1:]

    dil2 = dil1.copy()
    dil2[1:, :] |= dil1[:-1, :]
    dil2[:-1, :] |= dil1[1:, :]
    dil2[:, 1:] |= dil1[:, :-1]
    dil2[:, :-1] |= dil1[:, 1:]

    edge1 = dil1 & (~bg_mask)
    edge2 = dil2 & (~dil1)

    alpha = np.full((h, w), 255.0, dtype=np.float32)
    alpha[bg_mask] = 0.0

    luma = (0.299 * r + 0.587 * g + 0.114 * b).astype(np.float32)

    # Trim remaining light-gray shadow fringe on the 1px outer ring cleanly
    outer_fringe = edge1 & (min_c >= 160) & (sat <= 32)
    if np.any(outer_fringe):
        t = np.clip((212.0 - luma[outer_fringe]) / 52.0, 0.0, 1.0)
        alpha[outer_fringe] = t * 255.0

    # Gentle anti-aliasing on 2px ring only if very bright neutral
    inner_fringe = edge2 & (min_c >= 195) & (sat <= 24)
    if np.any(inner_fringe):
        t = np.clip((232.0 - luma[inner_fringe]) / 37.0, 0.0, 1.0)
        alpha[inner_fringe] = t * 255.0

    # Hard-zero wispy near-invisible shadow pixels so no smudge remains
    alpha[alpha < 40.0] = 0.0

    # RGB Edge Color Bleeding (Alpha Padding): copy nearest opaque RGB into semi-transparent/transparent border
    # This guarantees ZERO black halo AND ZERO white halo in Unity bilinear filtering!
    out_rgb = arr.copy()
    opaque = alpha >= 245.0
    need_bleed = (~opaque)
    if np.any(opaque) and np.any(need_bleed):
        filled = opaque.copy()
        rgb_work = out_rgb.copy()
        for _ in range(3):
            for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                src_y0 = max(0, -dy); src_y1 = h - max(0, dy)
                dst_y0 = max(0, dy);  dst_y1 = h - max(0, -dy)
                src_x0 = max(0, -dx); src_x1 = w - max(0, dx)
                dst_x0 = max(0, dx);  dst_x1 = w - max(0, -dx)
                can_fill = (~filled[dst_y0:dst_y1, dst_x0:dst_x1]) & filled[src_y0:src_y1, src_x0:src_x1]
                if np.any(can_fill):
                    rgb_work[dst_y0:dst_y1, dst_x0:dst_x1][can_fill] = rgb_work[src_y0:src_y1, src_x0:src_x1][can_fill]
                    filled[dst_y0:dst_y1, dst_x0:dst_x1][can_fill] = True
        semi = (alpha > 0.0) & (~opaque)
        out_rgb[semi] = rgb_work[semi]
        # Also bleed 1px outside alpha==0 for crisp bilinear filtering in Unity, rest clean 0
        out_rgb[alpha <= 0.5] = 0
        bleed_outer = dil1 & (alpha <= 0.5) & filled
        out_rgb[bleed_outer] = rgb_work[bleed_outer]

    rgba = np.dstack([
        out_rgb.astype(np.uint8),
        np.clip(alpha, 0, 255).astype(np.uint8),
    ])
    return Image.fromarray(rgba, mode="RGBA")


def black_glow_to_rgba(img_rgb: Image.Image) -> Image.Image:
    """Convert pure-black-background luminous glow asset into clean alpha RGBA."""
    arr = np.asarray(img_rgb, dtype=np.float32)
    max_c = np.max(arr, axis=2)
    # Floor dark noise below 14 -> 0
    alpha = np.clip((max_c - 14.0) / (255.0 - 14.0), 0.0, 1.0)
    # Boost alpha slightly so fine gold lines stay crisp
    alpha = np.power(alpha, 0.78)
    safe_a = np.maximum(alpha, 0.02)[:, :, None]
    out_rgb = np.clip(arr / safe_a, 0.0, 255.0)
    out_rgb[alpha < 0.01] = 0.0
    rgba = np.dstack([out_rgb.astype(np.uint8), (alpha * 255.0).astype(np.uint8)])
    return Image.fromarray(rgba, mode="RGBA")


def tight_crop_rgba(img: Image.Image, pad: int = 4) -> Image.Image:
    alpha = np.asarray(img)[:, :, 3]
    ys, xs = np.where(alpha > 12)
    if len(ys) == 0:
        return img
    h, w = alpha.shape
    y0 = max(0, int(ys.min()) - pad)
    y1 = min(h, int(ys.max()) + 1 + pad)
    x0 = max(0, int(xs.min()) - pad)
    x1 = min(w, int(xs.max()) + 1 + pad)
    return img.crop((x0, y0, x1, y1))


def find_segments_1d(proj: np.ndarray, expected_n: int, min_size: int = 20):
    """Find N foreground segments along a 1D boolean projection."""
    n = len(proj)
    segs = []
    in_seg = False
    start = 0
    for i, val in enumerate(proj):
        if val and not in_seg:
            in_seg = True
            start = i
        elif not val and in_seg:
            in_seg = False
            if i - start >= min_size:
                segs.append((start, i))
    if in_seg and n - start >= min_size:
        segs.append((start, n))

    # Merge tiny gaps if we found more segments than expected
    while len(segs) > expected_n:
        # Find smallest gap between adjacent segments and merge
        gaps = [(segs[i + 1][0] - segs[i][1], i) for i in range(len(segs) - 1)]
        _, idx = min(gaps)
        segs[idx] = (segs[idx][0], segs[idx + 1][1])
        segs.pop(idx + 1)

    # Fallback equal split if fewer than expected
    if len(segs) < expected_n:
        step = n // expected_n
        segs = [(i * step, (i + 1) * step if i < expected_n - 1 else n) for i in range(expected_n)]
    return segs


def split_vertical(rgba: Image.Image, names: list):
    arr = np.asarray(rgba)[:, :, 3] > 16
    row_proj = arr.any(axis=1)
    segs = find_segments_1d(row_proj, len(names))
    out = {}
    for (y0, y1), name in zip(segs, names):
        out[name] = tight_crop_rgba(rgba.crop((0, y0, rgba.width, y1)))
    return out


def split_horizontal(rgba: Image.Image, names: list):
    arr = np.asarray(rgba)[:, :, 3] > 16
    col_proj = arr.any(axis=0)
    segs = find_segments_1d(col_proj, len(names))
    out = {}
    for (x0, x1), name in zip(segs, names):
        out[name] = tight_crop_rgba(rgba.crop((x0, 0, x1, rgba.height)))
    return out


def split_grid(rgba: Image.Image, rows: int, cols: int, names: list):
    arr = np.asarray(rgba)[:, :, 3] > 16
    row_segs = find_segments_1d(arr.any(axis=1), rows)
    out = {}
    idx = 0
    for y0, y1 in row_segs:
        sub_mask = arr[y0:y1, :]
        col_segs = find_segments_1d(sub_mask.any(axis=0), cols)
        for x0, x1 in col_segs:
            if idx < len(names):
                out[names[idx]] = tight_crop_rgba(rgba.crop((x0, y0, x1, y1)))
                idx += 1
    return out


def save_png(img: Image.Image, name: str):
    path = os.path.join(OUT_DIR, name)
    img.save(path, format="PNG", optimize=False)
    print(f"  [OK] {name:<42} {img.width}x{img.height} ({os.path.getsize(path)//1024} KB)")


def load_rgb(batch_folder: str, filename: str) -> Image.Image:
    path = os.path.join(DL_ROOT, batch_folder, filename)
    return Image.open(path).convert("RGB")


def main():
    print("=== Processing Batch 1 (PC & Mobile Battlefield HUD Core) ===")
    # 1. Outer arena border (hollow center cutout)
    im = flood_fill_white_alpha(load_rgb("اول دفعه", "01.jpeg"), seed_center=True)
    save_png(tight_crop_rgba(im, pad=2), "ui_arena_astrolabe_border.png")

    # 2. Commander diamond portrait frame (hollow center cutout)
    im = flood_fill_white_alpha(load_rgb("اول دفعه", "02.jpeg"), seed_center=True)
    save_png(tight_crop_rgba(im, pad=4), "ui_commander_diamond_frame.png")

    # 3. HP vitality bars kit (3 stacked horizontal bars)
    im = flood_fill_white_alpha(load_rgb("اول دفعه", "03.jpeg"))
    for name, piece in split_vertical(im, [
        "ui_hp_bar_frame.png",
        "ui_hp_fill_player.png",
        "ui_hp_fill_enemy.png",
    ]).items():
        save_png(piece, name)

    # 4. Astrolabe End Turn Dial
    im = flood_fill_white_alpha(load_rgb("اول دفعه", "04.jpeg"))
    save_png(tight_crop_rgba(im, pad=4), "ui_astrolabe_end_turn_dial.png")

    # 5. Inspector & Active Covenant vertical frames (side-by-side)
    im = flood_fill_white_alpha(load_rgb("اول دفعه", "05.jpeg"))
    for name, piece in split_horizontal(im, [
        "ui_card_inspector_panel.png",
        "ui_active_covenant_frame.png",
    ]).items():
        save_png(piece, name)

    # 6. Deck pedestal & Sacrifice seal (side-by-side)
    im = flood_fill_white_alpha(load_rgb("اول دفعه", "06.jpeg"))
    for name, piece in split_horizontal(im, [
        "ui_deck_pedestal_frame.png",
        "ui_sacrifice_seal.png",
    ]).items():
        save_png(piece, name)

    # 7. Round banner & Bottom hand rail (stacked vertically)
    im = flood_fill_white_alpha(load_rgb("اول دفعه", "07.jpeg"))
    for name, piece in split_vertical(im, [
        "ui_round_banner.png",
        "ui_hand_dock_rail.png",
    ]).items():
        save_png(piece, name)

    print("\n=== Processing Batch 2 (All Indicators, Stat Badges & Status Icons) ===")
    # 1. 4 diamond stat badges (2x2)
    im = flood_fill_white_alpha(load_rgb("تاني دفعه", "01.jpeg"))
    for name, piece in split_grid(im, 2, 2, [
        "ui_badge_mana.png",
        "ui_badge_aether.png",
        "ui_badge_atk.png",
        "ui_badge_def.png",
    ]).items():
        save_png(piece, name)

    # 2. 4 top utility seals (2x2)
    im = flood_fill_white_alpha(load_rgb("تاني دفعه", "02.jpeg"))
    for name, piece in split_grid(im, 2, 2, [
        "ui_seal_chronicle.png",
        "ui_seal_settings.png",
        "ui_seal_audio.png",
        "ui_seal_close.png",
    ]).items():
        save_png(piece, name)

    # 3. 6 status effect icons (2x3)
    im = flood_fill_white_alpha(load_rgb("تاني دفعه", "03.jpeg"))
    for name, piece in split_grid(im, 2, 3, [
        "ui_status_burn.png",
        "ui_status_freeze.png",
        "ui_status_poison.png",
        "ui_status_shield.png",
        "ui_status_stun.png",
        "ui_status_buff.png",
    ]).items():
        save_png(piece, name)

    # 4. 4 card cost & rarity gems (1x4 horizontal)
    im = flood_fill_white_alpha(load_rgb("تاني دفعه", "04.jpeg"))
    for name, piece in split_horizontal(im, [
        "ui_gem_mana_cost.png",
        "ui_gem_common.png",
        "ui_gem_rare.png",
        "ui_gem_mythic.png",
    ]).items():
        save_png(piece, name)

    # 5. Summon Astrolabe Circle (black background -> additive glow RGBA)
    im = black_glow_to_rgba(load_rgb("تاني دفعه", "05.jpeg"))
    save_png(tight_crop_rgba(im, pad=4), "ui_summon_astrolabe_circle.png")

    print("\n=== Processing Batch 3 (Main Menu, Modals, Buttons, Tabs, Sliders, Victory/Defeat) ===")
    # 1. Main menu 21:9 wide background (raw copy — ZERO re-encoding!)
    dst_bg = os.path.join(OUT_DIR, "ui_main_menu_eclipse_sanctuary_wide.jpg")
    shutil.copy2(os.path.join(DL_ROOT, "تالت دفع", "01.jpeg"), dst_bg)
    print(f"  [OK] ui_main_menu_eclipse_sanctuary_wide.jpg (raw 21:9 copy, {os.path.getsize(dst_bg)//1024} KB)")

    # 2. Title crest emblem
    im = flood_fill_white_alpha(load_rgb("تالت دفع", "02.jpeg"))
    save_png(tight_crop_rgba(im, pad=4), "ui_title_crest_emblem.png")

    # 3. Menu buttons 3-pack (vertical)
    im = flood_fill_white_alpha(load_rgb("تالت دفع", "03.jpeg"))
    for name, piece in split_vertical(im, [
        "ui_menu_btn_hero.png",
        "ui_menu_btn_normal.png",
        "ui_menu_btn_hover.png",
    ]).items():
        save_png(piece, name)

    # 4. Modal Astrolabe window
    im = flood_fill_white_alpha(load_rgb("تالت دفع", "04.jpeg"))
    save_png(tight_crop_rgba(im, pad=4), "ui_modal_astrolabe_window.png")

    # 5. Tabs & header ribbon (top row: 2 tabs; bottom row: header ribbon)
    im = flood_fill_white_alpha(load_rgb("تالت دفع", "05.jpeg"))
    rows = split_vertical(im, ["_top_tabs", "ui_header_ribbon.png"])
    save_png(rows["ui_header_ribbon.png"], "ui_header_ribbon.png")
    for name, piece in split_horizontal(rows["_top_tabs"], [
        "ui_tab_active.png",
        "ui_tab_inactive.png",
    ]).items():
        save_png(piece, name)

    # 6. Slider & toggle kit (3 rows: track, fill, bottom row: knob + toggle)
    im = flood_fill_white_alpha(load_rgb("تالت دفع", "06.jpeg"))
    s_rows = split_vertical(im, [
        "ui_slider_track.png",
        "ui_slider_fill.png",
        "_knob_and_toggle",
    ])
    save_png(s_rows["ui_slider_track.png"], "ui_slider_track.png")
    save_png(s_rows["ui_slider_fill.png"], "ui_slider_fill.png")
    for name, piece in split_horizontal(s_rows["_knob_and_toggle"], [
        "ui_slider_knob.png",
        "ui_toggle_on.png",
    ]).items():
        save_png(piece, name)

    # 7. Victory & Defeat crests (side-by-side)
    im = flood_fill_white_alpha(load_rgb("تالت دفع", "07.jpeg"))
    for name, piece in split_horizontal(im, [
        "ui_victory_crest.png",
        "ui_defeat_crest.png",
    ]).items():
        save_png(piece, name)

    print("\n=== Processing Batch 4 (Loading Bar, Deck Row, Collection Vault BG) ===")
    # 1. Loading bar kit (2 stacked bars)
    im = flood_fill_white_alpha(load_rgb("رابع دفعه", "01.jpeg"))
    for name, piece in split_vertical(im, [
        "ui_loading_bar_frame.png",
        "ui_loading_bar_fill.png",
    ]).items():
        save_png(piece, name)

    # 2. Deck slot row plate
    im = flood_fill_white_alpha(load_rgb("رابع دفعه", "02.jpeg"))
    save_png(tight_crop_rgba(im, pad=4), "ui_deck_slot_row_plate.png")

    # 3. Collection Vault 21:9 wide background (raw copy)
    dst_vault = os.path.join(OUT_DIR, "ui_collection_vault_bg_wide.jpg")
    shutil.copy2(os.path.join(DL_ROOT, "رابع دفعه", "03.jpeg"), dst_vault)
    print(f"  [OK] ui_collection_vault_bg_wide.jpg (raw 21:9 copy, {os.path.getsize(dst_vault)//1024} KB)")

    print("\n=== Processing Batch 5 (Mobile Covenant Runic Stone & Left Condition Panel) ===")
    # 1. Mobile Covenant Runic Stone
    im = flood_fill_white_alpha(load_rgb("خامس دفعه", "01.png"))
    save_png(tight_crop_rgba(im, pad=4), "ui_mob_covenant_runic_stone.png")

    # 2. Mobile Left Condition Panel
    im = flood_fill_white_alpha(load_rgb("خامس دفعه", "02.png"))
    save_png(tight_crop_rgba(im, pad=4), "ui_mob_left_condition_panel.png")

    total = len([f for f in os.listdir(OUT_DIR) if not f.endswith(".meta")])
    print(f"\nDONE! Extracted {total} razor-sharp Astrolabe UI assets to:\n  {OUT_DIR}")


if __name__ == "__main__":
    main()
