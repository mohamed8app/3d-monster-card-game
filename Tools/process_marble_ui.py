import os
from collections import deque
import numpy as np
from PIL import Image, ImageFilter

DL_ROOT = r"C:\Users\mohamed\Downloads"
OUT_DIR = r"d:\deck game\UnityGame\Assets\Resources\UI\Marble"
os.makedirs(OUT_DIR, exist_ok=True)


def flood_fill_black_alpha(img_rgb: Image.Image, seed_center: bool = False,
                           black_thresh: int = 16, add_soft_shadow: bool = True) -> Image.Image:
    """
    Studio-grade pure-black (#000000) exterior flood-fill cutout for Polished Black Marble & Moon-Silver UI.
    - Preserves all dark marble interiors 100% opaque (only connected exterior #000000 becomes transparent).
    - Smooth 2px anti-aliased dark-matte edge transition (ZERO white halo, ZERO jagged edges!).
    - Optional subtle soft ambient drop-shadow so marble slabs ground naturally over bright & dark arenas.
    """
    arr = np.asarray(img_rgb, dtype=np.uint8)
    h, w, _ = arr.shape
    max_c = np.max(arr, axis=2)
    is_black = max_c <= black_thresh

    visited = np.zeros((h, w), dtype=np.bool_)
    q = deque()

    def try_seed(y, x):
        if 0 <= y < h and 0 <= x < w and not visited[y, x] and is_black[y, x]:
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
        for dy in range(-14, 15, 2):
            for dx in range(-14, 15, 2):
                try_seed(cy + dy, cx + dx)

    while q:
        y, x = q.popleft()
        if y > 0 and not visited[y - 1, x] and is_black[y - 1, x]:
            visited[y - 1, x] = True
            q.append((y - 1, x))
        if y + 1 < h and not visited[y + 1, x] and is_black[y + 1, x]:
            visited[y + 1, x] = True
            q.append((y + 1, x))
        if x > 0 and not visited[y, x - 1] and is_black[y, x - 1]:
            visited[y, x - 1] = True
            q.append((y, x - 1))
        if x + 1 < w and not visited[y, x + 1] and is_black[y, x + 1]:
            visited[y, x + 1] = True
            q.append((y, x + 1))

    bg_mask = visited

    # 2px boundary band for silky anti-aliasing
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

    # Smooth ramp on dark anti-aliased edge pixels
    m1 = edge1 & (max_c <= 52)
    if np.any(m1):
        alpha[m1] = np.clip((max_c[m1].astype(np.float32) - black_thresh) / (52.0 - black_thresh), 0.0, 1.0) * 255.0

    m2 = edge2 & (max_c <= 34)
    if np.any(m2):
        alpha[m2] = np.clip((max_c[m2].astype(np.float32) - black_thresh) / (34.0 - black_thresh), 0.0, 1.0) * 255.0

    # RGB edge bleed so bilinear sampling in Unity never picks up dead black inside silver bevels
    out_rgb = arr.copy()
    opaque = alpha >= 245.0
    if np.any(opaque) and np.any(~opaque):
        filled = opaque.copy()
        rgb_work = out_rgb.copy()
        for _ in range(2):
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
        out_rgb[alpha <= 0.5] = 0

    fg = Image.fromarray(np.dstack([out_rgb.astype(np.uint8), np.clip(alpha, 0, 255).astype(np.uint8)]), mode="RGBA")
    if not add_soft_shadow:
        return fg

    # Add subtle natural ambient drop-shadow behind the marble slab (never on hollow center!)
    shadow_alpha = fg.split()[3].filter(ImageFilter.GaussianBlur(radius=6))
    s_arr = (np.asarray(shadow_alpha, dtype=np.float32) * 0.42).astype(np.uint8)
    shadow_img = Image.fromarray(np.dstack([
        np.zeros((h, w), dtype=np.uint8),
        np.zeros((h, w), dtype=np.uint8),
        np.zeros((h, w), dtype=np.uint8),
        s_arr,
    ]), mode="RGBA")
    return Image.alpha_composite(shadow_img, fg)


def black_glow_to_rgba(img_rgb: Image.Image, floor: float = 10.0, gamma: float = 0.80) -> Image.Image:
    """Convert pure-black-background luminous glow asset (HP fills, floor rune circle) into clean glowing RGBA."""
    arr = np.asarray(img_rgb, dtype=np.float32)
    max_c = np.max(arr, axis=2)
    alpha = np.clip((max_c - floor) / (255.0 - floor), 0.0, 1.0)
    alpha = np.power(alpha, gamma)
    # Keep core crystal bars solidly opaque where bright
    safe_a = np.maximum(alpha, 0.03)[:, :, None]
    out_rgb = np.clip(arr / safe_a, 0.0, 255.0)
    out_rgb[alpha < 0.015] = 0.0
    rgba = np.dstack([out_rgb.astype(np.uint8), (alpha * 255.0).astype(np.uint8)])
    return Image.fromarray(rgba, mode="RGBA")


def tight_crop_rgba(img: Image.Image, pad: int = 8) -> Image.Image:
    alpha = np.asarray(img)[:, :, 3]
    ys, xs = np.where(alpha > 10)
    if len(ys) == 0:
        return img
    h, w = alpha.shape
    y0 = max(0, int(ys.min()) - pad)
    y1 = min(h, int(ys.max()) + 1 + pad)
    x0 = max(0, int(xs.min()) - pad)
    x1 = min(w, int(xs.max()) + 1 + pad)
    return img.crop((x0, y0, x1, y1))


def find_segments_1d(proj: np.ndarray, expected_n: int, min_size: int = 24):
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
    while len(segs) > expected_n:
        gaps = [(segs[i + 1][0] - segs[i][1], i) for i in range(len(segs) - 1)]
        _, idx = min(gaps)
        segs[idx] = (segs[idx][0], segs[idx + 1][1])
        segs.pop(idx + 1)
    if len(segs) < expected_n:
        step = n // expected_n
        segs = [(i * step, (i + 1) * step if i < expected_n - 1 else n) for i in range(expected_n)]
    return segs


def split_rgb_vertical(rgb: Image.Image, expected_n: int):
    arr = np.max(np.asarray(rgb), axis=2) > 18
    segs = find_segments_1d(arr.any(axis=1), expected_n)
    return [rgb.crop((0, max(0, y0 - 12), rgb.width, min(rgb.height, y1 + 12))) for (y0, y1) in segs]


def split_rgb_horizontal(rgb: Image.Image, expected_n: int):
    arr = np.max(np.asarray(rgb), axis=2) > 18
    segs = find_segments_1d(arr.any(axis=0), expected_n)
    return [rgb.crop((max(0, x0 - 12), 0, min(rgb.width, x1 + 12), rgb.height)) for (x0, x1) in segs]


def split_rgb_grid(rgb: Image.Image, rows: int, cols: int):
    arr = np.max(np.asarray(rgb), axis=2) > 18
    r_segs = find_segments_1d(arr.any(axis=1), rows)
    crops = []
    for (y0, y1) in r_segs:
        c_segs = find_segments_1d(arr[y0:y1, :].any(axis=0), cols)
        for (x0, x1) in c_segs:
            crops.append(rgb.crop((max(0, x0 - 12), max(0, y0 - 12), min(rgb.width, x1 + 12), min(rgb.height, y1 + 12))))
    return crops


def save_png(img: Image.Image, name: str):
    path = os.path.join(OUT_DIR, name)
    img.save(path, format="PNG", optimize=False)
    print(f"  [OK] {name:<38} {img.width}x{img.height} ({os.path.getsize(path)//1024} KB)")


def load_rgb(num: int) -> Image.Image:
    return Image.open(os.path.join(DL_ROOT, f"{num:02d}.jpeg")).convert("RGB")


def main():
    print("=== Extracting Polished Black Marble & Matte Moon-Silver UI (32 Sprites) ===")

    # 01: Commander Octagonal Portrait Frame (hollow center!)
    save_png(tight_crop_rgba(flood_fill_black_alpha(load_rgb(1), seed_center=True, add_soft_shadow=True)),
             "ui_commander_octagon_frame.png")

    # 02: HP Vitality Bars 3-pack (Frame solid marble; Green & Red fills luminous glow!)
    hp_crops = split_rgb_vertical(load_rgb(2), 3)
    save_png(tight_crop_rgba(flood_fill_black_alpha(hp_crops[0], add_soft_shadow=True)), "ui_hp_bar_frame.png")
    save_png(tight_crop_rgba(black_glow_to_rgba(hp_crops[1], floor=12.0, gamma=0.65), pad=6), "ui_hp_fill_player.png")
    save_png(tight_crop_rgba(black_glow_to_rgba(hp_crops[2], floor=12.0, gamma=0.65), pad=6), "ui_hp_fill_enemy.png")

    # 03: End Turn Eclipse Dial
    save_png(tight_crop_rgba(flood_fill_black_alpha(load_rgb(3), add_soft_shadow=True)),
             "ui_end_turn_eclipse_dial.png")

    # 04: Draw Card Button
    save_png(tight_crop_rgba(flood_fill_black_alpha(load_rgb(4), add_soft_shadow=True)),
             "ui_draw_card_button.png")

    # 05: Deck Pedestal & Environment Card Socket (side-by-side)
    p05 = split_rgb_horizontal(load_rgb(5), 2)
    save_png(tight_crop_rgba(flood_fill_black_alpha(p05[0], add_soft_shadow=True)), "ui_deck_pedestal.png")
    save_png(tight_crop_rgba(flood_fill_black_alpha(p05[1], add_soft_shadow=True)), "ui_env_card_socket.png")

    # 06: Sacrifice / Burn Altar
    save_png(tight_crop_rgba(flood_fill_black_alpha(load_rgb(6), add_soft_shadow=True)),
             "ui_sacrifice_burn_altar.png")

    # 07: Round Banner & Bottom Hand Dock Rail (stacked)
    p07 = split_rgb_vertical(load_rgb(7), 2)
    save_png(tight_crop_rgba(flood_fill_black_alpha(p07[0], add_soft_shadow=True)), "ui_round_banner.png")
    save_png(tight_crop_rgba(flood_fill_black_alpha(p07[1], add_soft_shadow=True)), "ui_hand_dock_rail.png")

    # 08: 4 Stat Gems (2x2: Mana, Aether, ATK, DEF)
    for crop, name in zip(split_rgb_grid(load_rgb(8), 2, 2), [
        "ui_badge_mana.png", "ui_badge_aether.png", "ui_badge_atk.png", "ui_badge_def.png"
    ]):
        save_png(tight_crop_rgba(flood_fill_black_alpha(crop, add_soft_shadow=True)), name)

    # 09: 4 Utility Seals (2x2: Chronicle, Settings, Audio, Close)
    for crop, name in zip(split_rgb_grid(load_rgb(9), 2, 2), [
        "ui_seal_chronicle.png", "ui_seal_settings.png", "ui_seal_audio.png", "ui_seal_close.png"
    ]):
        save_png(tight_crop_rgba(flood_fill_black_alpha(crop, add_soft_shadow=True)), name)

    # 10: 6 Status Effect Badges (2x3: Burn, Freeze, Poison, Shield, Stun, Buff)
    for crop, name in zip(split_rgb_grid(load_rgb(10), 2, 3), [
        "ui_status_burn.png", "ui_status_freeze.png", "ui_status_poison.png",
        "ui_status_shield.png", "ui_status_stun.png", "ui_status_buff.png"
    ]):
        save_png(tight_crop_rgba(flood_fill_black_alpha(crop, add_soft_shadow=True)), name)

    # 11: Summoning Floor Rune Ring (pure additive luminance glow)
    save_png(tight_crop_rgba(black_glow_to_rgba(load_rgb(11), floor=12.0, gamma=0.78), pad=6),
             "ui_summon_floor_ring.png")

    # 12: PC Card Inspector Tablet & PC Active Covenant Frame (side-by-side)
    p12 = split_rgb_horizontal(load_rgb(12), 2)
    save_png(tight_crop_rgba(flood_fill_black_alpha(p12[0], add_soft_shadow=True)), "pc_card_inspector_panel.png")
    save_png(tight_crop_rgba(flood_fill_black_alpha(p12[1], add_soft_shadow=True)), "pc_active_covenant_frame.png")

    # 13: Mobile Covenant Runic Stone (verified swap!)
    save_png(tight_crop_rgba(flood_fill_black_alpha(load_rgb(13), add_soft_shadow=True)),
             "mob_covenant_runic_stone.png")

    # 14: PC Wide Commander HUD Plate (verified swap!)
    save_png(tight_crop_rgba(flood_fill_black_alpha(load_rgb(14), add_soft_shadow=True)),
             "pc_commander_hud_plate.png")

    # 15: Mobile Left Slide-Out Condition Panel
    save_png(tight_crop_rgba(flood_fill_black_alpha(load_rgb(15), add_soft_shadow=True)),
             "mob_left_condition_panel.png")

    # 16: Mobile Compact Commander HUD Plate
    save_png(tight_crop_rgba(flood_fill_black_alpha(load_rgb(16), add_soft_shadow=True)),
             "mob_commander_hud_plate.png")

    total = len([f for f in os.listdir(OUT_DIR) if f.endswith(".png")])
    print(f"\nDONE! Extracted {total} razor-sharp Marble & Moon-Silver sprites to:\n  {OUT_DIR}")


if __name__ == "__main__":
    main()
