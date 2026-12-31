# Spell Card VFX Architecture — Deck of Veils (2-Axis Modular System)

> **Purpose:** Quick reference while designing/refactoring the 300 Spell cards (`IDs 171–470`).  
> The graphics engine resolves **~95% of all spell animations automatically** from existing card fields (`playstyle`, `tier_num`, `v2_ops_json`, `spellTargetMode`) with **zero manual per-card wiring**.

---

## 1. The 2-Axis Architecture (`10 Playstyles` × `5 Action Routes` × `3 Tier Scales`)

Every Spell cast follows one unified, snappy 3-phase flow (**100% painted PNG graphics + particles, zero programmatic shapes**):

1. **Phase 1 — Fly to Center (`0.20s`):** The actual Spell card glides from the caster's side into the center of the battlefield.
2. **Phase 2 — Playstyle Card Dissolve (`0.42s–0.48s`):** The Spell card is consumed right at center using its **Playstyle's signature dissolve graphic** (e.g., burning parchment for `Pyro`, shattering mirror for `Mirage`, lightning vaporization for `Arcane`).
3. **Phase 3 — Battlefield Release (overlaps last `22%` of Phase 2):** Using the **same Playstyle's painted energy assets**, the engine launches the exact **Action Route** matching what the card actually does.

### Timing Budget (Snappy AAA Game Feel)
| Scale | Tiers / Scope | Total Duration | Visual Intensity |
| :--- | :--- | :---: | :--- |
| **Level 1 — Fast** | `T1–T3` Single / Buff / Resource / Draw | **`~0.92s`** | Compact focused bolt, orb stream, or single-unit aura |
| **Level 2 — Wide** | `T4–T5` or **AoE / Multi-Target** | **`~1.18s`** | Full-row sweeping wave spanning all 6 slots + staggered bursts |
| **Level 3 — Apex** | **`T6–T7`** Ultimate Spells | **`~1.38s`** | Multi-wave sky bombardment (e.g., 7 cascading meteors/bolts) + screen shake |

---

## 2. Axis A — The 10 Playstyle Themes (Card Dissolve + Energy Palette)

*(All colors strictly match `Docs/ART_STYLE_GUIDE.md` — **ZERO purple/violet** across all 10 Spell Playstyles.)*

| # | Playstyle (`playstyle`) | Signature 2-Color Glow | Phase 2: Card Dissolve | Phase 3: Energy Identity | Status |
| :-: | :--- | :--- | :--- | :--- | :-: |
| 1 | **`Pyro`** (الحرق المباشر) | Crimson Red + Ember Yellow | Burning charred-parchment edge (`vfx_pyro_card_burn_front.png`) | Fireball / Wide Flame Wave / 7-Meteor Rain | ✅ **Implemented & Approved (`30/30`)** |
| 2 | **`Arcane`** (مطر السحر) | Electric Sky-Blue + Frost Silver | Silky Aether-Mist Vaporization (`CardArcaneVaporizeUI.shader`) | Gossamer Mana Threads / Crystal Snowfall / Harmony Wave / Misty Echo Ripples / Branching Lightning / Starfall Comets / Polymorph Vortex (`ArcaneSpellVFX.cs`) | ✅ **Implemented & Approved (`30/30`)** |
| 3 | **`Alpha`** (الشفاء) | Emerald Green + Warm Gold | Rising Emerald-Gold Botanical Light Sublimation (`CardAlphaBloomUI.shader`) | Blooming Lotus / Floating Life Orbs / Rising Mending Scan / Reverse Golden Sands / Sacred Vapor Aura / Saint Wings / Healing Tide / Mercy Rain / Eden Balance / Cathedral Arch / Solar Smite (`AlphaSpellVFX.cs`) | ✅ **Implemented & Approved (`30/30`)** |
| 4 | **`Sparta`** (حصار الموارد) | Steel Blue + Cold Silver | Clamped & crushed by forged steel plates | Steel Pike / Iron Shockwave / Siege Barrage | ⏳ Planned |
| 5 | **`Viper`** (السم والنزيف) | Swamp Green + Blood Crimson | Slashed by crimson fangs & dissolving in venom | Venom Fang / Toxic Splash / Plague Rain | ⏳ Planned |
| 6 | **`Bastion`** (الدفاع والحصن) | Burnished Bronze + Sapphire Blue | Solidifies into a hexagonal bronze crest | Sapphire Shield Dome / Fortress Wall | ⏳ Planned |
| 7 | **`Mirage`** (النسخ والسرقة) | Moon Silver + Misty Pearl-White | Freezes into mirror & shatters into glass shards | Spectral Ribbon / Illusion Sweep / Mirror Clone | ⏳ Planned |
| 8 | **`Hive`** (القطيع والتكاثر) | Honey Amber + Warm Copper | Dissolves into a rushing swarm of glowing motes | Amber Dart / Swarm Surge / Hive Call | ⏳ Planned |
| 9 | **`Reaper`** (المقبرة والبعث) | Spectral Teal + Bone White | Sliced by a cold ghostly scythe into soul smoke | Soul Bolt / Scythe Sweep / Crypt Rising | ⏳ Planned |
| 10 | **`Tactician`** (دعم المهارات) | War Gold + Deep Navy | Draws rotating golden war-compass then snaps | Tactical Command Beam / War Banner Pulse | ⏳ Planned |

---

## 3. Axis B — The 5 Universal Action Routes (Auto-Detected from Card Logic)

You do **NOT** need to manually tag spells during refactoring. The engine reads `v2_ops_json` + target info and picks the matching route automatically:

| Priority | Route Key | When Auto-Selected | Visual Trajectory |
| :-: | :--- | :--- | :--- |
| **1** | `enemy_apex` | `tier_num >= 6` offensive / disruptive spell | Center → Multi-wave sky bombardment across enemy board + screen shake |
| **2** | `enemy_aoe` | Hits all enemy monsters, adjacent enemies, or full board (`aoe_enemy`, `cleave`, `board`) | Center → Extra-wide sweeping wave spanning all 6 enemy slots + staggered bursts |
| **3** | `enemy_single` | Targets 1 enemy monster or Enemy Commander (`dmg_enemy`, `dmg_leader`, `curse`, `freeze`, `burn`, etc.) | Center → Fast focused projectile directly to target slot / Enemy Commander + impact burst |
| **4** | `ally_buff` | Targets 1 ally or all allied monsters (`buff_ally`, `heal_ally`, `aoe_ally`, `elixir`, `shield`, `revive`) | Center → Flows toward **your own board** as a rising luminous aura (non-aggressive) |
| **5** | `resource` | Grants Mana, Aether, or Commander HP (`gain_mana`, `gain_aether`, `heal_leader`, `mana_surge`) | Center → Glowing energy stream flies directly into **your Mana / Aether / Commander HP HUD** |
| **6** | `draw` | Draws, tutors, or copies cards (`draw`, `copy_enemy_hand`, `copy_enemy_grave`, `search`) | Center → Luminous trail sweeps into **your Deck Vault / Hand** with a draw shimmer |

> **Hybrid / Multi-Effect Spells:** If a card does two distinct things (e.g., *Deals damage to an enemy AND draws 1 card*), the engine follows the priority table above (primary offensive impact), and can optionally fire a light secondary trail (e.g., a quick draw shimmer) without cluttering the screen.

---

## 4. Optional Manual Override (`vfx_route`)

If you ever design a special/unique Spell during refactoring and want to force a specific route regardless of auto-detection, you can optionally include `"vfx_route"` inside `v2_ops_json` (leave omitted for 95%+ of cards):

* `"enemy_single"` | `"enemy_aoe"` | `"enemy_apex"` | `"ally_buff"` | `"resource"` | `"draw"`

---

## 5. Required Asset Pack per Playstyle (Only 4 Painted PNGs Each!)

Each of the 10 Playstyles requires only **4 lightweight painted PNGs** in `UnityGame/Assets/Resources/StatusVFX/` to power all 30 spells of that Playstyle across all 5 routes & 3 tier levels:
1. `vfx_{style}_card_burn_front.png` — Dedicated Phase 2 card dissolve/consumption edge or shatter graphic.
2. `vfx_spell_{style}_projectile.png` — Focused bolt/spear/orb for `enemy_single`, `resource`, `draw`, and `enemy_apex` rain.
3. `vfx_spell_{style}_impact_burst.png` — Radial burst / rising aura bloom for impacts and `ally_buff`.
4. `vfx_spell_{style}_wave.png` — Wide horizontal sweeping wave for `enemy_aoe`.
