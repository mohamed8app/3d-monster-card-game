# Guidelines & Rules for "Deck Game" Project

## 1. Official Language Rule (MULTI-LANGUAGE: ENGLISH DEFAULT + ARABIC TOGGLE)
* **Default Language:** **English** is the primary default language of the game across all platforms (`DeckOfVeils.exe` / `DeckOfVeils.apk`), with **full Arabic (`العربية`) localization** selectable from `SETTINGS -> LANGUAGE` via `LocalizationManager` (locked to `NotoNaskhArabic-Bold.ttf` @ `105%` with responsive BestFit + built-in Arabic RTL Shaper + `Resources/Data/cards_ar.json` for all 1,500 cards).
* **Code & Commits:** All code, logs, comments, and identifiers must be written in English.

## 2. Architecture & Systems
* **Game Engine:** Unity (C#) targeting Standalone Windows x64.
* **AI Training & Simulation Lab:** Python (Arena_Lab / Tools) with PyTorch and Stable-Baselines3 (MaskablePPO).
* **Champion Models:** Gora (Aggressive) & Navi (Tactical) trained via pure self-play.
* **Deck Rules:** 40 cards per deck, max 2 copies per card.

## 3. Art & Visual Identity (Art Style Guide)
* For any card artwork, monster concept, spell illustration, or image generation prompt, strictly adhere to the clean visual rules in [ART_STYLE_GUIDE.md](./Docs/ART_STYLE_GUIDE.md) (**HOW cards are painted**) and treat [بطاقات اللعبه.xlsx](./بطاقات%20اللعبه.xlsx) as the single source of truth for **visual type quotas, playstyle balances, and distributions** (**WHAT is painted & how many**).
* **Card Image Aspect Ratios & Sizes (MANDATORY):** Monsters & Covenants MUST be generated strictly as **Vertical 3:4 Portrait (`w < h`, `~896x1200` or `1792x2400`, NO horizontal `16:9` / `2752x1536` / `4:3` landscape)**; Spells MUST be generated Vertical 3:4 Portrait and auto-processed into **`750x1068 RGBA`** feathered-parchment PNGs; Leaders use **`1024x1024` (`1:1`) PNG**.
* **Age, Faces & Adult Princesses Rule (MANDATORY):** **STRICTLY NO children, kids, or young teens** anywhere in the game. For general humanoid tribes (`Mages/Warriors/Elves/Dwarves/Celestials`), use enclosed helmets, arcane masks, deep shadow-hoods with glowing pupil-less eyes, or uncanny inhuman elemental skin — **with an explicit exception for graceful Mature Adult Fantasy Princesses / Queens** painted in the same classic late-90s oil-painting style (NO anime, NO modern faces).
* **Monsters & Barriers:** Original, mysterious, fierce, game-ready dark-fantasy anatomy scaled in grandeur (`T1–T7`) with constant oil-painting quality; **Fantasy-Transformed Creature Anatomy** (inspiration from any animal, bird, reptile, amphibian, mollusk, insect, marine creature, or carnivorous plant/fungus is allowed ONLY when transformed into dark-fantasy anatomy — NO plain zoo/wildlife copies); **Class & Element Purity** (Mages wield staves/scepters/orbs in robes, NEVER axes/knight shields; Water never emits fire; Fire never has water/ice; strip negated passives like `Immune to Freeze`); **6-Layer Anti-Repetition** (rotate visual families, sub-archetypes, body silhouettes, 8–10+ camera angles/poses, and 8+ micro-biomes — kept in Excel/scripts, never printed as tags); **STRICTLY ZERO modernity or steampunk/industrial tech** (no railway rails, factories, steam pipes, gears, goggles, modern outfits); **NO Pharaonic or real-world symbols** (even mummified undead must be pure fantasy wrapped ancients with zero Egyptian motifs); ONLY 0-ATK `Barrier` cards are 100% inanimate structures without creatures; **Solo Focal Clarity** (75–80% single subject, any rare secondary lore element strictly <=15%).
* **Covenant Cards (`71–170`):** Diverse physical/magical binding motifs (chains, seal rings, locks, cages, thorns/roots, rune stones, crystals, scales, icy fetters, shadow bonds, sealed contracts) — **NEVER repeat red ropes/cords** and vary pedestal/framing.
* **Spell Cards (`171–470`):** Illuminated antique dip-pen grimoire illustrations matched to the 4 scroll frames (`card_scroll_spell_{attack,curse,buff,utility}.png`) with **category-locked paper** (`Attack`: `#E7CA97`, `Curse`: dark charcoal `#5C5756` with bright bone-ivory/silver etched ink, `Buff`: `#E0E3CD`, `Utility`: `#D4DDE4`), **theme-matched luminous magic glow** (do NOT force all Attack cards to red — Frost = glacial ice-blue, Poison/Acid = toxic acid-green, Earth = molten bronze/amber, Arcane Lightning = electric sapphire/starlight, Reaper = spectral teal, Pyro/Bleed = crimson-ember), **rich ancient runic letters, concentric geometric sigil rings & grimoire marginalia** framing one bold unique function-first central silhouette (`65–72%`), ZERO dark outer vignette, and ZERO readable letters or Pharaonic/real-world icons.

## 4. Sound Effects & Audio Generation (ElevenLabs SFX)
* For any sound effect (SFX) prompt generation targeting ElevenLabs or game audio, strictly follow [SFX_STYLE_GUIDE.md](./Docs/SFX_STYLE_GUIDE.md).
* **Mandatory Suffix:** Every sound prompt generated must include the exact phrase:  
  `Crisp studio foley recording, clean binaural 3D stereo, zero background noise`

## 5. Covenant Video VFX & Battlefield Cut-In Pipeline (LOCKED STANDARD)
* For any AI-generated Covenant VFX video prompt (`IDs 71–170`), strictly follow [COVENANT_VFX_GUIDE.md](./Docs/COVENANT_VFX_GUIDE.md).
* **Mandatory Dual Visual Rule (NON-NEGOTIABLE):** Every Covenant VFX video prompt MUST visibly depict **both** (1) the core visual relic/motif from the Covenant's card artwork **AND** (2) an explicit, varied visual representation of the card's **self-imposed binding condition / penalty** (`covenant_ops` restriction: e.g., clamping chains/locks, heavy tipping tax scales, sealed wax/iron stamps blocking an icon, cracked blood crystal, burning pact scroll, or fracturing hourglass) — front-loaded into `0.0s–2.50s` centered in the `65%` safe zone on a `#000000` background.
* **Official Delivery Format:** Trim to crisp `2.55s` Full-HD `1280x720 @ 24fps` `.mp4` preserving **100% original untouched colors + embedded stereo audio** via [`Tools/process_covenant_vfx.py`](./Tools/process_covenant_vfx.py) (for Unity's **Light Translucent Veil Cut-In**: `~22%` arena veil + `~26%` shader background veil + full `100%` HD lit VFX subjects + soft radial vignette above `BattleSlotsOverlay`). Do NOT use opaque `100%` black discs, aggressive shadow-eating black-keying, or green-screen cutouts.

## 6. Production Release Roadmap (Deferred Until Pre-Launch)
* **Binary & Asset Encryption (MANDATORY BEFORE PUBLIC RELEASE):** Before shipping production builds, switch scripting backend to **`IL2CPP`** and enable build-time encryption for all game images and environment videos (`.pak`/encrypted `AssetBundle` or in-memory stream — never leave raw `.jpg`/`.png`/`.mp4` exposed in final release builds). See [PRODUCTION_RELEASE_NOTES.md](./Docs/PRODUCTION_RELEASE_NOTES.md) for the exact implementation checklist.

## 7. ZERO IN-PLACE IMAGE COMPRESSION OR MODIFICATION (ABSOLUTE NON-NEGOTIABLE RULE)
* **STRICTLY FORBIDDEN UNDER ALL CIRCUMSTANCES:** NEVER compress, downscale, resize, re-encode, convert, overwrite, or apply lossy/low-resolution platform overrides (such as Android `maxTextureSize: 512/1024`, `ASTC_8x8`, or `compressionQuality: 35`) to ANY original image or its `.meta` file inside the project (`UnityGame/Assets/StreamingAssets/**`, `UnityGame/Assets/Resources/**`, or anywhere in the workspace root).
* **Mobile / Android Builds Must Be 100% Non-Destructive:** If a mobile/Android build ever requires compressed textures or smaller media, it MUST copy them into an isolated temporary staging folder (deleted after the build) and operate ONLY on those temporary copies — NEVER modify, overwrite, or mutate the master source images or their `.meta` files in place.
* **GitHub Repository Policy:** Follow [IMAGE_PROTECTION_AND_GIT_POLICY.md](./Docs/IMAGE_PROTECTION_AND_GIT_POLICY.md) for what is tracked on GitHub vs kept local-only in `.gitignore`.



