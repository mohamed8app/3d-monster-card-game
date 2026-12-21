# Deck of Veils — Official UI Style Guide (`Polished Black Marble & Matte Moon-Silver`)

> **LOCKED UI VISUAL IDENTITY (PC 16:9 + Mobile 20:9 + All Menus & Modals)**
> Any new UI asset, button, bar, icon, panel, modal, or screen added in the future MUST strictly follow this specification so the entire game remains 100% visually cohesive.

---

## 1. Core Material & Geometry DNA (STRICTLY NOT HEARTHSTONE)
* **Primary Surface:** Sleek **Polished Black Marble** (`#0F1217` – `#181C24`) with subtle, delicate **silver-grey mineral veins** (`#5A6370` at low contrast).
* **Metal Trim:** **Matte Moon-Silver** (`#9EA6B2` – `#C6CDD8`) flat-chamfered borders with crisp **45-degree chamfered geometric corners** (`Clean Chamfered Edges`).
* **Subtle Accent Metal:** Whisper-minimal **Pale Moonlit-Gold** (`#D8C28A`) reserved ONLY for tiny cardinal star pips, eclipse accents, End-Turn glow, and Aether crystals — NEVER chunky cartoon gold.
* **Silhouettes (ZERO Cutout Artifacts Rule):**
  * **ONLY smooth, closed geometric silhouettes** (octagons, chamfered rectangles, diamonds, clean pills).
  * **STRICTLY FORBIDDEN:** thin protruding spikes, dangling chains, intricate hollow filigree loops, chunky cartoon stone, Blizzard/Hearthstone thick round shields, sci-fi neon plastic, Pharaonic motifs, or any baked text/letters/numbers.

## 2. Semantic Glow Color Palette
* **Player Vitality (HP) & DEF:** Luminous **Emerald-Jade** (`#22D17A` / `#148A52`).
* **Enemy Vitality (HP), ATK & Sacrifice/Burn Altar:** Luminous **Crimson-Ruby / Molten Ember** (`#E03344` / `#9E1B28`).
* **Mana & Draw Card Sigil:** Luminous **Sapphire-Blue** (`#3B9EFF` / `#1D5FCC`).
* **Aether, End-Turn Eclipse & Active Covenant Rune:** Luminous **Pale Moonlit-Gold** (`#F0D384` / `#C49B42`).
* **Status Effects:** Burn (Ember-Orange), Freeze (Ice-Cyan), Poison (Toxic-Emerald), Shield (Moon-Silver), Stun/Bind (Violet-Silver), Buff (Pale-Gold).

## 3. Generation & Cutout Standard (ZERO White Halos / ZERO Procedural Shapes)
* **0% Procedural UI Shapes:** Every HUD widget, button, bar, icon, and panel MUST be a dedicated AI-generated artwork (NEVER code-drawn flat boxes).
* **Mandatory Background for ALL Isolated UI Pieces:** **PURE SOLID FLAT BLACK (`#000000`)** with generous black margin — **NEVER `#FFFFFF` white background** (black-matte extraction produces natural soft dark drop-shadows over the 30 dark-fantasy environments with zero white fringes).
* **Camera Angle:** Pure orthographic front-facing flat 2D (`ZERO 3D tilt`, `ZERO perspective`, `100% symmetrical`).
* **Matched-Set Rule:** Elements that must match pixel-for-pixel in width, thickness, and bevel (e.g., HP Frame + Green Fill + Red Fill; 4 Stat Badges; 4 Utility Seals; 6 Status Icons; Deck + Environment Sockets) MUST be generated **together in one single sheet** with wide `#000000` spacing.
* **Image Protection (AGENTS.md Rule 7):** All UI PNGs are imported as **Uncompressed 4K Sprites (`maxTextureSize = 4096`, `MipMaps = OFF`, `NPOTScale = None`, `Android Override = OFF`)** — NEVER compressed or downscaled in place.

## 4. Open-Arena Cross-Play Layout (PC 16:9 vs Mobile 20:9)
* **Shared Core:** `90%+ Open-Arena` directly over the 30 live environment videos (NO bulky full-screen board frame blocking the environment), driven by `UILayoutProfile.cs` + `SafeAreaFitter.cs`.
* **PC (`16:9`):** Tall left Card Inspector tablet (`3:4`) + Active Covenant full card frame (`3:4`) + Wide Commander HUD backing plate (`16:9`) + Hover preview.
* **Mobile (`20:9`):** Active Covenant shown as a compact octagonal **Runic Covenant Stone (`1:1`)** on the battlefield; tapping it slides open the wider **Left Condition Panel (`3:4`)** on the left edge; larger touch targets, `SafeArea` notch protection, and `+95px` finger drag offset.

## 5. Prompt Reference
* Battle Screen Prompts (`01` → `16`): [MARBLE_SILVER_UI_PROMPTS.md](./MARBLE_SILVER_UI_PROMPTS.md)
* Main Menu, Modals & Victory/Defeat Prompts (`18` → `31`): [MARBLE_SILVER_MENUS_PROMPTS.md](./MARBLE_SILVER_MENUS_PROMPTS.md)

---

## 7. Anti-Aliasing & Texture Filtering Standard (ZERO Shimmer / ZERO "نقرشة" — MANDATORY)
* **Technical Name of the Bug:** **Texture Aliasing / Downscaling Shimmer** (caused by rendering 1K–4K high-resolution UI or card sprites at small screen sizes with `mipmapEnabled = false` and `FilterMode.Bilinear`).
* **Permanent Import Rule (Unity `.meta` / `AssetPostprocessor`):** Every high-res UI sprite, card frame, emblem, badge, or icon (`>= 256px`) MUST be imported with:
  * `importer.mipmapEnabled = true;`
  * `importer.mipmapFilter = TextureImporterMipFilter.KaiserFilter;`
  * `importer.mipMapBias = -0.45f;`
  * `importer.filterMode = FilterMode.Trilinear;`
  * `importer.anisoLevel = 16;`
  * `importer.textureCompression = TextureImporterCompression.Uncompressed;` (never compress or mutate source files on disk).
* **Permanent Runtime Rule (`new Texture2D`):** Whenever loading high-res PNG/JPG textures from `StreamingAssets` at runtime (`MonsterArtLoader.cs`), ALWAYS create with `mipChain: true` and set `FilterMode.Trilinear`, `anisoLevel = 16`, and `mipMapBias = -0.45f` (NEVER override back to `FilterMode.Bilinear`).


## 8. STRICTLY ZERO STRETCHING RULE (ABSOLUTE NON-NEGOTIABLE)
* **NEVER stretch any UI image, logo, wordmark, button, panel, or icon horizontally OR vertically (`0%` distortion).**
* Every `Image` MUST use `preserveAspect = true` (or its `RectTransform` must mathematically match the exact native aspect ratio of the sprite), and every `RawImage` MUST attach an `AspectRatioFitter` (`FitInParent` for logos/icons/panels, `EnvelopeParent` for full-bleed backgrounds) set to `(float)tex.width / tex.height`.
* **If an existing asset's native aspect ratio does not match the target UI slot:** **STOP — DO NOT stretch it.** Always ask the user for a new standalone prompt generated at the exact target aspect ratio instead.

---

## 9. Mobile Covenant Runic Stone Inlay Standard (LOCKED — Sheet `68` Style)
* **Host Frame (`67`):** `mob_covenant_stone_frame.png` (`1:1`, balanced `11–12%` beveled moon-silver octagon bezel with faint etched arcane rings inside dark obsidian marble).
* **Inner Carved Stone Inlays (`80` total = `10` Playstyles × `8` Covenants per `2:1` `4×2` sprite sheet):**
  * **Storage & Naming:** `UnityGame/Assets/Resources/UI/Marble/CovenantRunes/mob_cov_rune_<card_id>.png` (`1:1` transparent RGBA, zero silver border).
  * **Locked Visual DNA (MANDATORY for all 10 Playstyles):**
    * **Stone Material:** Very dark near-black **antique obsidian marble (`#0E1012` – `#181B1F`)** matching the bezel `67` — **matte**, **NOT** shiny new plastic, **NOT** light grey slate.
    * **Cracks:** ONLY **ultra-fine spiderweb hairline micro-cracks** clustering gently around the carved glyph edges (**NO** large broken splits or wide gaps).
    * **Engraving Style:** **Deep sunken intaglio chiseled groove** carved DOWN INTO the black marble (NOT raised badges or pasted stickers), rendered with **rich ornate dark-fantasy filigree detail** depicting each Covenant's **exact effect meaning** so players memorize it over time.
    * **Illumination:** Playstyle's signature luminous color + bright pale core glowing **from deep inside the recessed carved grooves** and faintly kissing nearby micro-cracks.
    * **Sheet Format:** `2:1` horizontal (`2816×1408` style), **EXACTLY `4×2`** evenly spaced octagons on pure flat solid **`#000000`** black background, ZERO metal frames, ZERO grid lines, ZERO text/letters/numbers.
* **Approved Playstyle Sheet Tracker (`10/10` COMPLETED — All 80 Runic Stones Sliced & Wired, ZERO Purple):**
  1. **`Alpha` (الشفاء — IDs `71, 72, 74, 75, 76, 77, 78, 79`):** Emerald-Jade `#38F296` + Pale Mint `#E8FFDA` — ✅ **Done (`68.jpeg`)**
  2. **`Sparta` (حصار الموارد — IDs `81, 82, 83, 84, 85, 88, 89, 90`):** Steel-Blue `#5CA8E6` + Cold Silver `#E2F0FA` — ✅ **Done (`69.jpeg`)**
  3. **`Pyro` (الحرق المباشر — IDs `91, 92, 93, 96, 97, 98, 99, 100`):** Crimson-Red `#F03838` + Ember-Yellow `#FFCC5C` — ✅ **Done (`70.jpeg`)**
  4. **`Viper` (السم والنزيف — IDs `101, 102, 104, 105, 106, 107, 108, 110`):** Venom-Green `#6BD43A` + Blood-Crimson `#C92A3E` — ✅ **Done (`71.jpeg`)**
  5. **`Bastion` (الدفاع والحصن — IDs `111, 112, 113, 114, 115, 117, 118, 120`):** Bronze-Gold `#E0AE56` + Sapphire-Blue `#4E9CFF` — ✅ **Done (`72.jpeg`)**
  6. **`Mirage` (النسخ والسرقة — IDs `121, 122, 123, 125, 126, 128, 129, 130`):** Moon-Silver `#C8D4E3` + Pearl-White `#F4F8FF` — ✅ **Done (`73.jpeg`)**
  7. **`Hive` (القطيع والتكاثر — IDs `131, 132, 133, 134, 135, 136, 137, 140`):** Honey-Amber `#F2B43A` + Warm Copper `#D9783E` — ✅ **Done (`74.jpeg`)**
  8. **`Reaper` (المقبرة والبعث — IDs `141, 142, 144, 145, 146, 147, 149, 150`):** Spectral-Teal `#3AD8C8` + Bone-White `#EEF5F2` — ✅ **Done (`75.jpeg`)**
  9. **`Tactician` (دعم المهارات — IDs `151, 152, 153, 155, 156, 157, 159, 160`):** War-Gold `#F0C446` + Deep Royal-Blue `#3D6EC9` — ✅ **Done (`76.jpeg`)**
  10. **`Arcane` (مطر السحر — IDs `161, 162, 163, 164, 166, 167, 168, 170`):** Electric Sky-Blue `#4AC8FF` + Frost-Silver `#E8F7FF` — ✅ **Done (`77.jpeg`)**
