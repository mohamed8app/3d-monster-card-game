# Deck of Veils — Locked Main Menu & Sub-Menu Architecture (PC 16:9 & Mobile 20:9)

> **SINGLE SOURCE OF TRUTH (LOCKED):** Both **PC (`16:9`)** and **Mobile (`20:9`)** MUST follow this exact menu hierarchy and naming standard. Never add duplicate buttons, never re-introduce removed items (such as `Quests` or a separate `Deck Builder` top tab), and never stretch any UI asset (`0%` stretch rule in `UI_STYLE_GUIDE.md`).

---

## 1. Core Top-Level Navigation Pillars (`4` Tabs)

| Pillar | Status | Sub-Menus / Contents |
|---|---|---|
| **`HOME`** | Active (Default) | Main Sanctuary Hub: Logo/Wordmark, 3 Quick-Access Mode Spotlight Cards (PC), Active Deck Bar, and Primary **`PLAY`** Hero Button. |
| **`TOURNAMENTS`** | Planned (Disabled for now) | **Online Player-vs-Player Competitive Events & Prize Tournaments** *(replaces legacy `Quests`)*. |
| **`COLLECTION`** | Planned (Legacy code deleted) | **Unified Cards + Deck Builder** — browsing all 1,500 cards, filtering, and building/editing 40-card decks in ONE unified screen *(no separate `Deck Builder` tab)*. |
| **`STORE`** | Planned (Disabled for now) | **Official In-Game Store** *(strictly named `STORE`, not `SHOP`)* — card packs, cosmetics, arenas, and bundles. |

---

## 2. Utility Corner Icons (Top-Right)

| Icon | Platforms | Status | Sub-Menus / Contents |
|---|---|---|---|
| **Profile (`Diamond Avatar`)** | PC & Mobile | Planned (Dormant) | Player Profile, Rank & Stats, **`REPLAYS`** (Match History & AI Coach Replay), and **`LEADERBOARDS`**. |
| **`CODEX`** *(Book Seal)* | PC & Mobile | Planned (Dormant) | Game Rules, Mechanics Guide, Keywords, and Lore. |
| **`SETTINGS`** *(Gear Seal)* | PC & Mobile | Active | Audio Volume & Mute (`Music`, `SFX`, `Arena Ambience`), Language (`English` / `العربية`), Display Mode (`Fullscreen` / `Windowed` on PC). |
| **`QUIT`** *(Close Seal)* | **PC ONLY** | Active | Exits desktop application. **STRICTLY HIDDEN on Mobile (`20:9`).** |

---

## 3. Primary Play Action (`PLAY` Button & Structured Play Modes)

Clicking **`PLAY`** (bottom-right primary hero button) opens the **Play Mode Selector** (does NOT launch directly into battle) organized into **3 clear branches**:

1. **SOLO vs AI (PvE):**
   - **`RANDOM AI DUEL`** — ✅ **ACTIVE & PLAYABLE** (Random 40-card deck vs Champion AI; shows `RESUME AI DUEL` if a live match is in progress).
   - **`CAMPAIGN`** — ⏳ Disabled (Solo story mode vs AI Commanders).
   - **`BOT LEAGUE`** — ⏳ Disabled (Offline/PvE league & cup tournament against AI bots).
2. **CASUAL (Unranked PvP):**
   - **`CASUAL SOLO`** — ⏳ Disabled.
   - **`CASUAL MULTIPLAYER`** — ⏳ Disabled.
3. **RANKED (Competitive PvP):**
   - **`RANKED SOLO`** — ⏳ Disabled.
   - **`RANKED MULTIPLAYER`** — ⏳ Disabled.

---

## 4. Home Screen Quick-Access Elements (Zero Duplication with Top Bar)

- **3 Quick-Mode Spotlight Cards (PC Lower-Left):**
  1. **`AI DUEL`** — ✅ Active (direct launch / quick access to Random AI Duel).
  2. **`CAMPAIGN`** — ⏳ Disabled (PvE Commander Campaign).
  3. **`RANKED`** — ⏳ Disabled (Competitive Ranked Ladder).
- **Active Deck Selector Bar (Bottom-Right, beside `PLAY`):**
  - Displays small fanned-cards icon + currently equipped deck (`ACTIVE DECK: RANDOM DECK`).
- **Developer Lab (`DEV LAB` — Bottom-Left, Developer Only):**
  - Hidden/removed before public release. Contains `Card QA Simulator`, `AI Coach Replay`, and `Start Fresh Random Match`.

---

## 5. Permanently Removed / Consolidated Items (DO NOT Re-Add)
- ❌ **`QUESTS`** — Permanently removed and replaced by **`TOURNAMENTS`** (online player prize events).
- ❌ **Separate `DECK BUILDER` tab** — Consolidated into **`COLLECTION`**.
- ❌ **Standalone `REPLAYS` or `LEADERBOARDS` main-menu buttons** — Moved inside **`PROFILE`**.
- ❌ **`QUIT` button on Mobile** — PC only.
- ❌ **Legacy 12-button vertical menu list** — Replaced permanently by the modern AAA Hub layout.
