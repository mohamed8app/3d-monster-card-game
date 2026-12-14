# Card Status VFX Guide — Real-Time Living Particle Standard (LOCKED)

> **Purpose:** Single source of truth for designing, implementing, and extending the **29 Card Status Visual Effects** in *Deck Game* (`UnityGame`).  
> **Rule:** Read this guide before adding or modifying any card status visual effect.

---

## 1. Core Visual & Technical Standard (NON-NEGOTIABLE)

- **ZERO PROGRAMMATIC SHAPES (100% REAL GRAPHIC ASSETS — NEVER BREAK THIS RULE):** Every status ring, frame, overlay, or particle texture MUST be a **real painted/generated graphic PNG asset** — NEVER draw procedural shapes in C# (`Texture2D.SetPixel` circles/rings) and NEVER recycle an unrelated texture (e.g., fog) for a different effect (e.g., wind).
- **APPROVAL-GATED TRACKER UPDATES (NEVER BREAK THIS RULE):** NEVER mark any status effect as `✅ Done` in `STATUS_VFX_GUIDE.md` or `التصنيف الشامل.xlsx` until the user has **tested it live in-game and explicitly approved it**.
- **NO Static / Wobbly GIF-Style Images:** Never warp a single static image with sine waves to fake animation, and never use flat programmatic colored orbs/circles.
- **Real-Time Living Particle Engine (`CardStatusParticleVFX.cs`):**
  - Every card status effect is rendered by a **zero-GC, single-draw-call `MaskableGraphic`** particle emitter ([CardStatusParticleVFX.cs](../UnityGame/Assets/Scripts/UI/VFX/CardStatusParticleVFX.cs)) running natively inside the Unity UI `Canvas` at 60 FPS (PC & Android).
  - Each particle has independent **real-time physics** (velocity, buoyancy/gravity, curl wind, orbital ellipses, spin, size-over-lifetime, and color-over-lifetime).
  - **Prewarm on Enable:** Every emitter calls `Prewarm(1.0f)` in `OnEnable()` so the effect is already alive and full-bodied the instant a status is applied.
  - **Unscaled Time:** Uses `Time.unscaledDeltaTime` (clamped to `0.05f`) so effects stay smooth during hit-stop or pause.
- **Unique Silhouette & Physics per Status:** Never reuse the same flame shape with different colors. Every status must have its own distinct physical behavior and particle silhouette (e.g., rising torch flame vs hollow popping bubbles vs gravity-falling blood teardrops vs orbiting viral spores).

---

## 2. Locked Layout, Scale & Placement (`SlotView.cs`)

To ensure multiple simultaneous statuses on a single card stay clean, readable, and never obstruct the monster artwork:

| Parameter | Locked Value | Notes |
| :--- | :--- | :--- |
| **Vertical Anchor (`y`)** | `103f` | Sits cleanly just above the top card border (`y = +92`) |
| **Particle Container Scale** | `0.84f` (`localScale`) | Approved compact scale (keeps card art clear & crisp) |
| **Particle Canvas Size** | `44 × 52` (inside `36 × 42` slot) | Compact footprint per emitter |
| **Horizontal Spacing** | `30f` (≤3 active) / `27f` (4+ active) | Centered side-by-side row with zero overlap |
| **Rim Glow** | `26 × 11` at `y = -10f` | Soft pulsing colored light hugging the card's upper rim |
| **Damage / Turn Label** | Font `8pt Bold`, `y = -11f` | High-contrast tinted text + dark `Outline` + drop shadow |

---

## 3. Master Particle Atlas (`vfx_status_particle_atlas.png`)

- **Path:** `UnityGame/Assets/Resources/StatusVFX/vfx_status_particle_atlas.png`
- **Current Layout:** `1024 × 768` RGBA PNG (`4 columns × 3 rows = 12 tiles` of `256 × 256` each).
  - **Tile 0, 1, 2 (Row 0, Cols 0–2):** Photorealistic organic flame / vapor wisps (white alpha mask tinted by particle color-over-lifetime).
  - **Tile 3 (Row 0, Col 3):** Crisp elongated glowing ember / spark streak.
  - **Tile 4 (Row 1, Col 0):** Glossy hollow liquid bubble (rim + dual specular highlights).
  - **Tile 5 (Row 1, Col 1):** Glossy 3D liquid blood teardrop (pointed top, heavy bottom bulb, specular glint).
  - **Tile 6 (Row 1, Col 2):** Bioluminescent spiky viral spore / fungal cell.
  - **Tile 7 (Row 1, Col 3):** Soft radial core glow.
  - **Tile 8 (Row 2, Col 0):** Crisp 6-point crystalline ice snowflake / sparkle (Freeze).
  - **Tile 9 (Row 2, Col 1):** Soft organic billowing mist / fog cloud (Freeze cold vapor & Stealth shadow fog).
  - **Tile 10 (Row 2, Col 2):** Faceted diamond frost shard (Freeze).
  - **Tile 11 (Row 2, Col 3):** Wispy horizontal shadow-fog ribbon (Stealth).
- **Full-Card Overlay Assets:**
  - `vfx_freeze_ice_overlay.png` — Sleek exact-fit static frosted glass glaze with delicate corner rime & hairline ice cracks (zero motion, zero bulky border spikes).
  - `vfx_reflect_thorns_frame.png` — Precision forged-iron & tarnished bronze thorny vine frame wrapping tightly around `fieldCardToken` (`-9,-10` to `+9,+10` outward overhang so vine body hugs card edge & spikes protrude cleanly).
  - `vfx_root_bottom_vines.png` — Horizontal gnarled ancient tree roots & glowing moss band gripping ONLY the bottom horizontal edge of `fieldCardToken` (zero clash with Reflect, smooth surge-up Enter / retract-down Exit).
  - `vfx_leech_crimson_ring.png` — Real painted fanged arterial-crimson blood ring rotating around the `ATK` socket (`17.5, 20.5`).
  - `vfx_evasion_white_wind.png` — Real painted pure white aerodynamic wind-streak sprite flowing calmly back-and-forth horizontally across top/mid/bottom of the card (`26–46 px/s`).
- **Expanding the Atlas:** When upcoming statuses (e.g., Freeze ice shards, Silence chains/seal, Root thorns, Curse runes, Lightning arcs) need new particle shapes, expand the atlas cleanly to `4 × 3` or `4 × 4` (keeping existing tiles `0–7` at the exact same indices so existing effects never break!).

### Blending Rule by Material Type
- **Luminous / Energy / Fire / Poison / Spores:** Uses shared `UI/SpellAdditive` (`Shaders/SpellAdditiveUI.shader`) so overlapping particles bloom naturally.
- **Dark Liquid / Solid Physical Particles (e.g. Blood, Thorns, Chains):** Uses standard UI alpha-blend (`material = null`) so deep arterial crimson or dark iron stays rich and solid instead of washing out to pastel/white.

### Mandatory Enter & Exit Transitions (Application / Removal Juice)
- **Rule:** NEVER snap/pop a status effect ON or OFF in 1 frame when applied or removed mid-match (spells, skills, expiry, cleanse, silence). Freshly summoned monsters with innate passives initialize cleanly without re-triggering spell transitions.
- **Reflect (`#19`):** Enter = `0.30s` metallic clamp-lock (`scale 1.15 → 1.00`, `alpha 0 → 1`, subtle bronze gleam); Exit = `0.22s` unclamp fade-out (`scale 1.00 → 1.07`, `alpha 1 → 0`).
- **Freeze (`#9`):** Enter = `0.34s` crystallize fade-in (`alpha 0 → 0.94`, `scale 1.045 → 1.00`, smooth `tokenArtImage` color lerp to icy blue); Exit = `0.24s` thaw fade-out back to normal color.
- **Stealth (`#16`):** Enter = `0.38s` shadow vanish (`tokenCanvasGroup.alpha 1 → 0.59`, shadow fog `0 → 1`, then seamless phantom breathing); Exit = `0.25s` reveal back to `1.0` + fog fade-out.
- **Top Living Particle Statuses (`Burn`, `Poison`, `Bleed`, `Contagion`, etc.):** Enter = `0.22s` smooth pop-in (`alpha 0 → 1`, `scale 0.30 → 0.84`); Exit = `0.22s` smooth fade-out (`alpha 1 → 0`, `scale 0.84 → 0.42`).

---

## 4. Fast In-Game QA Testing (Card Simulator)

1. Launch the game (`Play_Game.bat`) → open **Card Simulator**.
2. Click **`FILL 3v3`** to populate the enemy board immediately.
3. Click **`+ STATUS FX`** (defaults to **TARGET: ENEMY CARDS + ALL**).
4. Click any individual status button (or combo buttons like **`ALL 4 DoTs (1-4)`**) — the modal auto-closes so you immediately inspect all enemy cards live.
5. Click **`CLEAR ALL STATUSES`** to reset instantly.

---

## 5. Production Tracker (29 Approved V4.4 Effects)

| # | Effect (Arabic / English) | Visual Design & Physics Concept | Status |
| :-: | :--- | :--- | :---: |
| 1 | **الحرق (Burn `-6`)** | Compact roaring torch flame pulling inward to a sharp tip + fluttering rising golden sparks (Additive) | ✅ **Done** |
| 2 | **التسمم (Poison `-3`)** | Rising hollow glossy acid-green bubbles growing & popping + curling emerald toxic fumes (Additive) | ✅ **Done** |
| 3 | **النزيف (Bleed `-5`)** | Pulsing arterial crimson wound + glossy 3D blood teardrops accelerating downward with real gravity (Alpha-Blend) | ✅ **Done** |
| 4 | **العدوى (Contagion `C:4T`)** | Breathing bioluminescent nucleus + orbiting fungal spores in tilted 3D-feel rings + outward-shedding motes (Additive) | ✅ **Done** |
| 5 | **اللعنة المتنقلة (Shifting Curse)** | Violet shadow vortex pulling arcane sparks inward | ⏳ Pending |
| 6 | **نبوءة الموت (Death Prophecy)** | Dark crimson-violet omen seal pulsing with rising ghostly wisps | ⏳ Pending |
| 7 | **الألم المشترك (Shared Pain)** | Crimson-red jagged pain arcs / pulsing link sparks | ⏳ Pending |
| 8 | **ربط المصير (Fate Link)** | Twin intertwining magenta-gold destiny rings / threads | ⏳ Pending |
| 9 | **التجميد (Freeze)** | Static exact-fit frosted-glass sheet with delicate corner rime & hairline cracks (`vfx_freeze_ice_overlay.png`) stretched inside `fieldCardToken` + subtle icy blue tint (zero motion/particles, no top orb) | ✅ **Done** |
| 10 | **الإسكات (Silence)** | Violet arcane suppression seal + downward-dampening mute ripples | ⏳ Pending |
| 11 | **نزع السلاح (Disarm)** | Shattering metallic blade sparks / dull steel lock pulse | ⏳ Pending |
| 12 | **قفل المهارات (Skill Lock)** | Dark indigo runic padlock pulse + blocked arcane sparks | ⏳ Pending |
| 13 | **التجذير والقفل (Root / Lock)** | Horizontal gnarled dark-wood roots & emerald moss (`vfx_root_bottom_vines.png`) gripping ONLY the bottom horizontal edge of `fieldCardToken` with surge-up Enter & retract-down Exit transitions (no top orb) | ✅ **Done** |
| 14 | **الإضعاف (Weaken)** | Downward-draining rose-magenta fatigue streaks | ⏳ Pending |
| 15 | **الهشاشة (Vulnerable)** | Fracturing amber-red armor crack shards pulsing outward | ⏳ Pending |
| 16 | **التخفّي (Stealth)** | Smooth phantom opacity breathing (`0.40 ↔ 0.78`) + living dark obsidian-indigo shadow fog ribbons & subtle moonlit phantom motes drifting across the card (no text pill) | ✅ **Done** |
| 17 | **مناعة السحر (Spell Immune)** | Golden-ivory ward dome shimmer + deflecting sparkles | ⏳ Pending |
| 18 | **الاستدراج (Taunt)** | Heavy golden guardian shield crest pulse + warm aura | ⏳ Pending |
| 19 | **عكس الضرر (Reflect)** | Precision forged-iron & bronze thorny vine card frame (`vfx_reflect_thorns_frame.png`) locked tightly to `fieldCardToken` border with outward-pointing spikes (no `REFLECT` text pill) | ✅ **Done** |
| 20 | **درع انعكاس السحر (Spell Reflect)** | Sapphire-cyan crystalline mirror prism glint | ⏳ Pending |
| 21 | **التفادي (Evasion)** | Real painted pure white horizontal wind streaks (`vfx_evasion_white_wind.png`) gliding calmly back-and-forth at top/mid/bottom in varied sizes (`26–46 px/s`) + rapid sidestep & vanish feedback (`PlayDodgeVanishFeedback`) on dodge (no `EVADE` pill) | ✅ **Done** |
| 22 | **السرقة (Leech)** | Real painted glowing crimson blood-siphon ring (`vfx_leech_crimson_ring.png`) rotating around the `ATK` socket + crimson siphon sparks (smooth Enter/Exit fades, no `LEECH` pill) | ✅ **Done** |
| 23 | **الضربة الكاسحة (Cleave)** | Sweeping amber-gold crescent slash arc shimmer | ⏳ Pending |
| 24 | **الضربة / المهارة المزدوجة (Double / 2x Skill)** | Twin orbiting cyan (Double) / violet (2x Skill) sparks | ⏳ Pending |
| 25 | **الهجوم الشامل (All-Attack)** | Radiating crimson-orange shockwave pulse | ⏳ Pending |
| 26 | **المشي والتسرع (Marching / Haste)** | Marching footsteps / golden speed-streak wind | ⏳ Pending |
| 27 | **الوضعية الخفية المزدوجة (Hidden Stance A/B)** | Twin arcane sigil shimmer (`A/B` for owner, `❓` mystery swirl for enemy) | ⏳ Pending |
| 28 | **إكسير الخلود والشرنقة (Elixir / Cocoon)** | Golden phoenix feathers (Immortal) / luminous jade silk threads (Cocoon) | ⏳ Pending |
| 29 | **الوصية والنسخة والتوكن والبعث (Last Breath / Clone / Token / Rebirth)** | Spectral violet soul wisps (Last Breath) + distinct Clone/Token frame shimmer | ⏳ Pending |

---

## 6. Future / Backlog Mechanics Ideas (Post-29)
- **Omnivamp / Unit Drain (سرقة دفاع للوحش نفسه):** Future separate mechanic distinct from Leader `Life Leech (#22)` — converts attack damage into healing the **monster's own DEF** rather than the Leader's HP. To be designed & added after the 29 V4.4 effects are complete.
