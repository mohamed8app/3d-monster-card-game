# Production Master Plan — Full Roadmap to Final Commercial Release (v1.0 → v2.0)

> **Status Snapshot Date:** `2026-12-10`  
> **Brand Title:** **`Deck of Veils` (`DoV`)** *(Mystery Theme + Keyhole Card Emblem — `deckofveils.com` verified available via Verisign RDAP on `2026-12-10`)*  
> **Target v1.0 Platform:** **Windows PC (Standalone Installer + Official Website + Auto-Updater Launcher)**  
> **Overall Weighted Completion Toward Full v1.0 Commercial Launch:** **~49%** *(Core gameplay, AI & ~78% card art are built; the remaining ~51% is the product wrapper, campaigns, localization, authoritative 1v1 server, website/launcher, encryption, and Beta QA).*

---

## 1. Locked Product Decisions (CEO Brief)

| Decision Area | Locked Direction |
|---|---|
| **v1.0 Platform** | **Windows PC First** via Official Website + Auto-Updater Launcher. **Android/Mobile** deferred to **v2.0** (dedicated touch-first UI + compressed/CDN assets). |
| **Single-Player Modes** | **60-Leader Adventure Campaigns** (Tribe Leader Campaigns + Elemental Campaigns) with escalating difficulty (`Tier 1 Novice` → `Tier 6 Apex`), progression story illustrations, **Commander Spirit Talisman** unlocks, and card rewards + **Random Deck / Draft Duel**. |
| **Multiplayer Modes** | **Online 1v1 PvP (Casual + Ranked Ladder)** via ultra-low-cost **Authoritative Turn-Based Server** (engineered for ~1,000 concurrent players at ~\$0–\$10/mo, zero client-side hand/stance cheating). **2v2 Online/Friends Tag-Team** deferred to **v1.5 Expansion** (dedicated 4-player board + co-op cards + 2v2 AI training). |
| **Economy & Monetization** | Deferred to a dedicated **Economy & Monetization Blueprint** deep-dive. Database/Profile schema (`Inventory`, `UnlockedCards`, `Talismans`, `Currencies`) will be built modularly so any monetization model plugs in cleanly. |
| **Audio Direction (STRICT)** | **ZERO Background Music (`0 BGM/OST`)!** 100% pure studio Foley SFX, Natural/Elemental Ambient Soundscapes, and Epic Voices/Callouts via **ElevenLabs + Gemini** (`SFX_STYLE_GUIDE.md`). |
| **Languages** | **Full Multi-Language Engine (`LocalizationManager`)**: English (`en.json`) master + **10–12 major world languages** (Arabic RTL, Spanish, French, German, Portuguese, Russian, Simplified Chinese, Japanese, Korean, Turkish). |
| **Accounts & Updates *(Recommended)*** | **Instant Guest Play** on first launch (zero friction) → 1-click upgrade to **Email / Google Sign-In** (Cloud Save + Ranked unlock) + **Lightweight Delta Auto-Updater Launcher** (avoids re-downloading 3 GB per patch). |
| **Launch Strategy *(Recommended)*** | **Staged Rollout:** Closed Alpha (`20–50` testers) → **Free Open Beta / Early Access** on Official Website (`500–1,000` players to stress-test server & meta) → **Official v1.0 Launch**. |

---

## 2. Honest Completion Scorecard (Measured From Disk)

| Pillar | Weight | Done % | Weighted | Current Reality |
|---|---:|---:|---:|---|
| 1. Core Combat Engine & 1,500-Card Rules | 20% | 95% | 19.0% | 1,500 cards, 60 Leaders, 100 Covenants, 30 Evolving (`S1→S3`), 100 Pure `A/B` Stances, Python/Unity parity, working `.exe` |
| 2. AI Brain & 42-Model Balance Lab | 15% | 82% | 12.3% | `Tier 6 Apex Mythic` (`90.7%` vs 1-Ply), 6-tier ladder, 42-Model League running (`Gen 1/5` on PC #2) |
| 3. Card Art, Environments & VFX | 15% | 65% | 9.8% | `100%` Envs (`10` imgs + `31` videos), `100%` Leaders (`60/60`), `100%` Covenants (`100/100`), `100%` Evolving (`30/30`, 91 files); **missing `315` cards** (`138` Monsters, `32` Barriers, `145` Spells) + Covenant VFX (`2/100`) |
| 4. Audio (Zero-BGM SFX, Ambience & Voices) | 8% | 45% | 3.6% | `27` core SFX + `19` env wavs (`6/10` elements); **missing `12` env wavs** (`air, desert, earth, electric` × 3) + expanded spell/monster SFX & voices |
| 5. UX, Campaigns, Tutorial & Localization | 17% | 20% | 3.4% | Battle UI + Card Gallery/Deck Builder exist; **missing Main Menu, Interactive Tutorial, 60-Leader Campaigns, Settings, Profile/Save, Multi-Language Engine** |
| 6. Authoritative Online 1v1 PvP & Auth Server | 15% | 0% | 0.0% | Backend server, WebSocket match state, anti-cheat hidden-hand/stance masking, Ranked MMR, Friend Rooms |
| 7. Website, Launcher, IL2CPP Encryption & QA | 10% | 10% | 1.0% | `PRODUCTION_RELEASE_NOTES.md` drafted; **missing Landing Page, Auto-Updater, IL2CPP + Asset Encryption, Fuzzer, Open Beta** |
| **TOTAL (v1.0 Commercial Launch)** | **100%** | — | **~49.1%** | **Exact halfway mark — core heart is built; now building the commercial product around it.** |

---

## 3. Master Action Plan — Phase-by-Phase Task Checklist

### PHASE 1 — Balance Lock, QA Hardening & AI Polish *(Foundation Lock)*
- [ ] **1.1 Complete 42-Model Deck Evolution League (`Gen 1 → Gen 5`)** on PC #2 using frozen `Tier 6 Apex` (`90.7%`).
- [ ] **1.2 Run 2–3 Surgical Balance Passes** via `skill_pricing_tab.py` (target: `0` cards `>57%` or `<43%` with confirmed `ΔWR`, `90%+` green zone, preserving sharp card identities by adjusting cost/weakness rather than flattening fun).
- [ ] **1.3 Offline Exploit & Bug Sweep** (see [`MASTER_FIGHTER_ROADMAP.md`](./MASTER_FIGHTER_ROADMAP.md)):
  - [ ] Build **Static Combo & Loop Graph Scanner** (catch 3–4 card OTKs & infinite loops across all 1,500 cards).
  - [ ] Build **Engine Chaos Fuzzer** (stress-test extreme multi-mechanic collisions across Python & Unity parity).
- [ ] **1.4 Optional High-ROI AI Leap:** Implement `V3LookaheadEngine` (within-turn neural-guided search in Unity) + re-export final balanced `cards_10000.json` and `V3Brains/*.bytes`.

---

### PHASE 2 — Visuals, Art & Zero-Music Audio Pipeline *(Runs in Parallel)*
- [ ] **2.1 Complete Missing `315` Card Artworks** (strictly following [`ART_STYLE_GUIDE.md`](./ART_STYLE_GUIDE.md)):
  - [ ] `138` Combat Monsters (`3:4` portrait)
  - [ ] `32` Neutral Barriers (`3:4` portrait, 100% inanimate structures)
  - [ ] `145` Monochromatic Parchment Spells (`750x1068 RGBA`)
- [ ] **2.2 Covenant Cut-In VFX Videos** (currently `2/100` — [`COVENANT_VFX_GUIDE.md`](./COVENANT_VFX_GUIDE.md)):
  - [ ] Produce remaining Covenant VFX cut-ins incrementally inside the Visual/UI task queue (prioritizing meta/featured Covenants first, with smart category fallbacks until `100/100` complete).
- [ ] **2.3 Campaign Story & Progression Artwork:**
  - [ ] Create escalating mystery/adventure chapter illustrations for the **Tribe Leader Campaigns** and **Elemental Campaigns** + **Commander Spirit Talisman** reward icons.
- [ ] **2.4 Card Frames, Mystery Logo & Card Back:**
  - [ ] Finalize **`Deck of Veils` (`DoV`)** logo typography + Mystery Emblem (**The Keyhole Card**).
  - [ ] Design final Card Back, Rank Badges (Bronze → Apex Mythic), and Campaign Map visuals.
- [ ] **2.5 Zero-Music Audio Suite (ElevenLabs + Gemini — `SFX_STYLE_GUIDE.md`):**
  - [ ] Complete missing **`12` Elemental Environment Ambient Audio files** (`air`, `desert`, `earth`, `electric` × Levels 1–3).
  - [ ] Expand Spell & Monster Active Skill SFX variety (elemental impacts, heals, curses, barriers, evolutions, hidden-stance snares).
  - [ ] Record/generate **Epic Voices & Callouts** (Match Start, Victory/Defeat, Evolution Stage 2/3, Secret Trap Triggered, Leader deployment battle cries).

---

### PHASE 3 — Product Wrapper, UI Overhaul, Campaigns & Multi-Language Engine
- [ ] **3.1 Commercial Main Menu & Navigation Shell:**
  - [ ] Replace dev-style entry screen with dark-fantasy mystery Main Menu (`Play Campaign`, `Online PvP`, `Random Duel`, `Deck Builder`, `Collection`, `Settings`, `Profile`).
  - [ ] Strip/hide all dev-only tools (`Card Simulator`, debug buttons) in release builds (`#if UNITY_EDITOR || DEVELOPMENT_BUILD`).
- [ ] **3.2 Interactive Onboarding Tutorial (CRITICAL for Player Retention):**
  - [ ] Build a 3-minute guided playable first match teaching: Pure-Sacrifice Aether Mana, Summoning, Barriers vs Attackers, Active Skills, Evolving, Covenants, and Hidden Dual-Stance (`A/B`) mind games.
- [ ] **3.3 60-Leader Adventure Campaigns System:**
  - [ ] Build Campaign Map & Progression Manager: **6+ Tribe Campaigns** & **10 Elemental Campaigns** escalating from `Tier 1 Novice` to `Tier 6 Apex`.
  - [ ] Implement victory rewards: **Leader Spirit Talismans** + card unlocks + story milestone popups + replayable Heroic difficulty.
- [ ] **3.4 Player Profile, Settings & Polish:**
  - [ ] Full Settings Panel (Master / SFX / Ambience / Voice volume sliders — no BGM slider needed, Resolution, Fullscreen/Borderless, Graphics Quality, Language selector).
  - [ ] Polished Victory/Defeat screen (match stats, MVP card, rank points/campaign progress, instant Rematch).
- [ ] **3.5 Multi-Language Localization Engine (`10–12` World Languages):**
  - [ ] Build `LocalizationManager` + `en.json` master table for all UI strings and all `1,500` cards.
  - [ ] Integrate `TextMeshPro` multi-script fonts (`Latin + Cyrillic + Arabic RTL via RTLTMPro + CJK`).
  - [ ] Translate & glossary-lock `ar, es, fr, de, pt, ru, zh, ja, ko, tr` JSON packs.

---

### PHASE 4 — Authoritative Online 1v1 PvP & Ultra-Low-Cost Backend
- [ ] **4.1 Lean Backend Architecture (Target: `1,000` Concurrent Players at `~$0–$10/mo`):**
  - [ ] Select & deploy lightweight Turn-Based Authoritative Server (Recommended: **Cloudflare Workers + Durable Objects** — pays near-\$0 at idle/low traffic, scales globally, zero server maintenance — OR a single lean Go/Python WebSocket VPS with PostgreSQL/SQLite).
  - [ ] Port/host the deterministic battle rules on the server so **enemy hand IDs, deck order, and armed `A/B` hidden stances NEVER leave the server** (100% anti-cheat).
- [ ] **4.2 Accounts & Cloud Save:**
  - [ ] **Instant Guest Auth** on first launch + seamless account linking (**Email/Password + Google OAuth**).
  - [ ] Cloud-synced Player Profile, Campaign Progress, Custom Decks, Unlocked Talismans/Cards, and Modular Inventory/Currency tables (ready for Economy & Monetization Blueprint).
- [ ] **4.3 Matchmaking, Ranked & Social:**
  - [ ] **1v1 Casual Queue** + **1v1 Ranked Ladder** (Elo/MMR tiers, seasonal Leaderboard, disconnect reconnect grace timer of 60s, turn timer rope).
  - [ ] **Private Friend Challenge Room** (6-character Room Code).

---

### PHASE 5 — Economy & Monetization Deep-Dive *(Scheduled Discussion Module)*
- [ ] **5.1 Economy & Monetization Blueprint Session** (deferred per user request — Q3 & Q4):
  - [ ] Finalize Starter Deck vs Collection Unlock progression vs Drafting access.
  - [ ] Finalize Revenue Model (Cosmetics / Battle Pass / Packs / One-Time Purchase) and Payment Gateway (e.g., `Paddle` / `LemonSqueezy` for global web checkout + tax compliance).

---

### PHASE 6 — Official Website, Auto-Updater, Security & Staged Launch
- [ ] **6.1 Official Website, Domain & Brand Protection:**
  - [ ] Register **`deckofveils.com`** (e.g., Cloudflare Registrar at cost) + reserve free handles **`@deckofveils`** on YouTube, X, Instagram, TikTok, Discord, and Reddit.
  - [ ] Perform final official trademark verification in `USPTO` & `WIPO Global Brand Database` (`Class 9` & `Class 41`) prior to commercial launch.
  - [ ] Build high-converting Dark Fantasy Landing Page (gameplay trailer, mystery hook, card showcase, download button, Discord community, Privacy Policy & Terms of Service).
- [ ] **6.2 Lightweight Windows Auto-Updater Launcher:**
  - [ ] Build small launcher/patcher (`manifest.json` + SHA-256 delta downloads from Cloudflare R2 / CDN — free egress!) so players download small balance/art patches instead of full `3 GB` installers.
  - [ ] Optional: Windows Code Signing Certificate (prevents Windows SmartScreen "Unknown Publisher" scary popup on web downloads).
- [ ] **6.3 Production Security & Binary Hardening ([`PRODUCTION_RELEASE_NOTES.md`](./PRODUCTION_RELEASE_NOTES.md)):**
  - [ ] Switch Windows build backend from `Mono` → **`IL2CPP`** with code stripping.
  - [ ] Enable build-time **AES-256 / ChaCha20 encryption** for all card art, textures, and environment videos (in-memory decryption only — zero raw `.jpg/.png/.mp4` exposed in shipped build).
- [ ] **6.4 Staged Launch:**
  - [ ] **Closed Alpha (`20–50` players):** Crash telemetry, tutorial drop-off check, server stability, exploit hunting.
  - [ ] **Free Open Beta / Early Access (`500–1,000` players):** Live PvP Ranked stress-test, meta balance tuning, community growth.
  - [ ] **Official v1.0 Commercial Release!**

---

## 4. Post-Launch Roadmap (After v1.0 Stabilizes)
- **v1.5 Expansion — `2v2` Online & Friends Tag-Team Mode:** Dedicated 4-player battlefield UI, partner turn/synergy mechanics, new 2v2-specific card traits, and co-op AI training.
- **v2.0 Platform Expansion — Android & Mobile Edition:** Full touch-first responsive UI redesign (readable small-screen typography & drag gestures), H.264/VP9 video compression + on-demand CDN asset packs (`Addressables`), Google Play Games Services & Mobile Store publishing.
