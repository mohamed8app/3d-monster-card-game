import os
import sys
import shutil
sys.path.insert(0, r"d:\deck game\Tools")
from PIL import Image
from process_marble_ui import (
    DL_ROOT, OUT_DIR, load_rgb, save_png, tight_crop_rgba,
    flood_fill_black_alpha, black_glow_to_rgba,
    split_rgb_vertical, split_rgb_horizontal, split_rgb_grid
)


def main():
    print("=== Extracting Phase 3: Main Menu, Audio, Modals, Victory/Defeat & Vault ===")

    # 18: Main Menu 21:9 Wide Backdrop (raw lossless copy!)
    dst18 = os.path.join(OUT_DIR, "ui_main_menu_bg_wide.jpg")
    shutil.copy2(os.path.join(DL_ROOT, "18.jpeg"), dst18)
    print(f"  [OK] ui_main_menu_bg_wide.jpg               (raw 21:9 copy, {os.path.getsize(dst18)//1024} KB)")

    # 19: Title Crest Emblem
    save_png(tight_crop_rgba(flood_fill_black_alpha(load_rgb(19), add_soft_shadow=True)),
             "ui_title_crest_emblem.png")

    # 20: Menu Buttons 3-Pack (Hero, Normal, Hover)
    b20 = split_rgb_vertical(load_rgb(20), 3)
    save_png(tight_crop_rgba(flood_fill_black_alpha(b20[0], add_soft_shadow=True)), "ui_menu_btn_hero.png")
    save_png(tight_crop_rgba(flood_fill_black_alpha(b20[1], add_soft_shadow=True)), "ui_menu_btn_normal.png")
    save_png(tight_crop_rgba(flood_fill_black_alpha(b20[2], add_soft_shadow=True)), "ui_menu_btn_hover.png")

    # 21: Loading Bar Kit (Frame + Glowing Moon-Gold Fill)
    b21 = split_rgb_vertical(load_rgb(21), 2)
    save_png(tight_crop_rgba(flood_fill_black_alpha(b21[0], add_soft_shadow=True)), "ui_loading_bar_frame.png")
    save_png(tight_crop_rgba(black_glow_to_rgba(b21[1], floor=12.0, gamma=0.68), pad=6), "ui_loading_bar_fill.png")

    # 22: Audio Sliders & Toggles Kit (3 rows: Track, Sapphire Fill, Bottom row: Knob + Toggle ON + Toggle OFF)
    b22 = split_rgb_vertical(load_rgb(22), 3)
    save_png(tight_crop_rgba(flood_fill_black_alpha(b22[0], add_soft_shadow=True)), "ui_slider_track.png")
    save_png(tight_crop_rgba(black_glow_to_rgba(b22[1], floor=12.0, gamma=0.68), pad=6), "ui_slider_fill.png")
    b22_bot = split_rgb_horizontal(b22[2], 3)
    save_png(tight_crop_rgba(flood_fill_black_alpha(b22_bot[0], add_soft_shadow=True)), "ui_slider_knob.png")
    save_png(tight_crop_rgba(flood_fill_black_alpha(b22_bot[1], add_soft_shadow=True)), "ui_toggle_on.png")
    save_png(tight_crop_rgba(flood_fill_black_alpha(b22_bot[2], add_soft_shadow=True)), "ui_toggle_off.png")

    # 23: 4 Audio & Language Octagonal Seals (2x2: Master, SFX, Music, Language)
    for crop, name in zip(split_rgb_grid(load_rgb(23), 2, 2), [
        "ui_icon_audio_master.png", "ui_icon_audio_sfx.png",
        "ui_icon_audio_music.png", "ui_icon_language.png"
    ]):
        save_png(tight_crop_rgba(flood_fill_black_alpha(crop, add_soft_shadow=True)), name)

    # 25: Clean Empty Modal Window (9-Slice works for BOTH PC 4:3 & Mobile 16:9 with zero dummy drawings!)
    save_png(tight_crop_rgba(flood_fill_black_alpha(load_rgb(25), add_soft_shadow=True)),
             "ui_modal_window.png")

    # 26: Tabs & Wide Section Header Ribbon (Top: Active + Inactive; Bottom: Header Ribbon)
    b26 = split_rgb_vertical(load_rgb(26), 2)
    b26_tabs = split_rgb_horizontal(b26[0], 2)
    save_png(tight_crop_rgba(flood_fill_black_alpha(b26_tabs[0], add_soft_shadow=True)), "ui_tab_active.png")
    save_png(tight_crop_rgba(flood_fill_black_alpha(b26_tabs[1], add_soft_shadow=True)), "ui_tab_inactive.png")
    save_png(tight_crop_rgba(flood_fill_black_alpha(b26[1], add_soft_shadow=True)), "ui_header_ribbon.png")

    # 27: Victory & Defeat Heraldic Crests (side-by-side)
    b27 = split_rgb_horizontal(load_rgb(27), 2)
    save_png(tight_crop_rgba(flood_fill_black_alpha(b27[0], add_soft_shadow=True)), "ui_victory_crest.png")
    save_png(tight_crop_rgba(flood_fill_black_alpha(b27[1], add_soft_shadow=True)), "ui_defeat_crest.png")

    # 28 & 29: Victory & Defeat 21:9 Wide Backdrops (raw lossless copies!)
    for num, name in [(28, "ui_victory_bg_wide.jpg"), (29, "ui_defeat_bg_wide.jpg")]:
        dst = os.path.join(OUT_DIR, name)
        shutil.copy2(os.path.join(DL_ROOT, f"{num:02d}.jpeg"), dst)
        print(f"  [OK] {name:<38} (raw 21:9 copy, {os.path.getsize(dst)//1024} KB)")

    # 30: Deck Builder Row Plate
    save_png(tight_crop_rgba(flood_fill_black_alpha(load_rgb(30), add_soft_shadow=True)),
             "ui_deck_slot_row_plate.png")

    # 31: Collection Vault 21:9 Wide Backdrop (raw lossless copy!)
    dst31 = os.path.join(OUT_DIR, "ui_collection_vault_bg_wide.jpg")
    shutil.copy2(os.path.join(DL_ROOT, "31.jpeg"), dst31)
    print(f"  [OK] ui_collection_vault_bg_wide.jpg        (raw 21:9 copy, {os.path.getsize(dst31)//1024} KB)")

    # Visual QA contact sheet for all newly extracted Phase 3 transparent PNGs
    phase3_pngs = [
        "ui_title_crest_emblem.png", "ui_menu_btn_hero.png", "ui_menu_btn_normal.png", "ui_menu_btn_hover.png",
        "ui_loading_bar_frame.png", "ui_loading_bar_fill.png", "ui_slider_track.png", "ui_slider_fill.png",
        "ui_slider_knob.png", "ui_toggle_on.png", "ui_toggle_off.png", "ui_modal_window.png",
        "ui_icon_audio_master.png", "ui_icon_audio_sfx.png", "ui_icon_audio_music.png", "ui_icon_language.png",
        "ui_tab_active.png", "ui_tab_inactive.png", "ui_header_ribbon.png", "ui_deck_slot_row_plate.png",
        "ui_victory_crest.png", "ui_defeat_crest.png"
    ]
    cols, rows = 4, 6
    cw, ch = 360, 200
    canvas = Image.new("RGBA", (cols * cw, rows * ch), (66, 74, 86, 255))
    for i, fn in enumerate(phase3_pngs):
        im = Image.open(os.path.join(OUT_DIR, fn)).convert("RGBA")
        im.thumbnail((cw - 24, ch - 24))
        r, c = divmod(i, cols)
        canvas.alpha_composite(im, (c * cw + (cw - im.width) // 2, r * ch + (ch - im.height) // 2))
    qa_path = r"C:\Users\mohamed\.gemini\antigravity\brain\96a6c6f9-c03b-450c-97b2-b8dc39878220\scratch\qa_marble_phase3.jpg"
    canvas.convert("RGB").save(qa_path, quality=90)
    print(f"\nDONE! Saved Phase 3 QA sheet: {qa_path}")


if __name__ == "__main__":
    main()
