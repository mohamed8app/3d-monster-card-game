# Arena Lab — Clean Directory & Results Map

## 1. Direct Apps (Double-Click — ZERO DOS Console Window)
Only 4 windowless `.pyw` apps live in the root folder:
- `Arena_Analytics.pyw` — Full Analytics Dashboard (switches between 42-Model League, Development Warehouse & Open Meta 20 League)
- `Arena_Trainer.pyw` — Master Fighter V3 + 42-Model League Control Center
- `Open_Meta_20_Trainer.pyw` — Isolated 20-Model Open Meta Free League + Top-20 Ablation Control Center
- `Arena_Lab_Hub.pyw` — Unified Quick-Launch Hub

---

## 2. Clean Code Organization
- `app/` — Core Tkinter desktop apps (`Arena_Analytics.py`, `Arena_Trainer.py`, `Open_Meta_20_Trainer.py`, `Arena_Lab_Hub.py`, `pc2_headless_worker.py`)
- `tabs/` — All 24 Analytics tab modules + `arabic_glossary.py`
- `engine/` — Battle simulator, card database model, `MasterFighterV3`, `DeckBuilderV3`, `DeckSynergyNet`
- `trainer/` — Training pipelines (`master_trainer_v3.py`, `deck_league_v3.py`, `open_meta_league.py`, `stats_store.py`)
- `scripts/` — Utility, benchmark, export & migration scripts (`scripts/batch/` holds legacy `.bat` launchers)
- `data/` — Live card database (`cards_v2_2270.json`)
- `tests/` — Automated unit & parity test suites
- `docs/` — Internal guides & notes

---

## 3. Where Models & Training Results Live (Local-Only 🔒)

### A. Trained AI Models (Neural Weights & Settled Decks)
- `benchmarks/master_fighter_v3_frozen/` — Official Graduated **Frozen MasterFighterV3** (`master_fighter_v3_frozen.pt` + SHA-256 manifest)
- `benchmarks/difficulty_ladder/` — 5-Tier Single-Player Difficulty Ladder checkpoints
- `saved_models_v3_decks/` — **42-Model League** settled 40-card decks (`42 folders`)
- `saved_models_open_meta/` — **Open Meta 20 League** settled 40-card decks (`open_01..open_20`)

### B. 42-Model League Training Results
- `logs_v3/` — Final Competitive Analytics (`roster_stats.json`, `card_stats.json`, `head_to_head.json`, `deep_mechanics_stats.json`)
- `logs_v3_dev/` — Full Development Match Warehouse (all internal candidate matches)
- `logs_v3_candidates/` — Per-candidate mutation logs
- `logs/v3_deck_league/` — `synergy_net_v4.pt`, `experience_store_v4.json.gz`, generation balance reports
- `benchmarks/Gen20_Benchmark/` — Immutable frozen Gen 20 official benchmark snapshot

### C. Open Meta 20-Model Free League Results (100% Isolated)
- `logs_open_meta/` — Open Meta 20 match & card statistics (read by `Arena_Analytics` -> `🌐 الحر (20)`)
- `logs_open_meta_league/` — `synergy_net_open_meta.pt`, `exp_store_open_meta.json.gz`, `balance_report_open_meta.json`, and **`ablation_top20_report.json`**

### D. Meta-Breaker 10 Red-Team Results (100% Isolated)
- `logs_meta_breaker_10/` — Meta-Breaker 10 match & card statistics (read by `Arena_Analytics` -> `🔴 كاسرو الميتا (10)`)
- `logs_meta_breaker_league/` — `meta_breaker_state.json`, `balance_report_meta_breaker.json`, `deck_archive_history.json`
- `saved_models_meta_breaker_10/` — 10 Red-Team exploit-hunter decks

---

## 4. Official 3-League Balance Charter & PC1/PC2 Division (LOCKED RULE)

| League / Layer | Primary Mission & Balance Role |
|---|---|
| **⚔️ `Core 30` (`logs_v3`)** | Discover **30 distinct Playstyle / Element / Tribe decks** and balance all 30 archetypes fairly against each other. |
| **🧪 `Core 30 Dev` (`logs_v3_dev`)** | Full 1,500-card coverage across all candidate matches — catches **weak, dead, unused, or over-sacrificed cards** (especially Tribe/Element Leaders & Environments). |
| **🌐 `Open Meta 20` (`logs_open_meta`)** | Unrestricted 1,500-card pool + **Top-20 Ablation Test** — primary detector for **overpowered (`OP` / `BROKEN_CARRY`) standalone cards** and weak picked cards. |
| **🔴 `Meta-Breaker 10` (`logs_meta_breaker_10`)** | Red-Team exploit hunters — primary detector for **broken strategies, degenerate combos, Zerg aggro, Shock40 stalls, Face-Bypass, Mana-Cheat, and Hidden Stance traps**. |
| **⭐ `All Combined` (`⭐ الكل مجمّع`)** | Read-only in-memory merge of `logs_v3` + `logs_open_meta` + `logs_meta_breaker_10` in `Arena_Analytics` for global pacing, tempo, excitement, and overall balance health. |

### Dedicated Machine Roles (`PC1` ↔ `PC2`)
- **`PC1` (Main Dev PC):** Dedicated to **`Open Meta 20`** (`Open_Meta_20_Trainer.lnk`) + syncing results to `PC2 (Y:\)` via the built-in **`📤 Sync Results → PC2 (Y:\)`** button.
- **`PC2` (Training PC / `Y:\`):** Master hub running **`MasterFighterV3`**, **`Core 30`**, **`Meta-Breaker 10`**, and (when desired) resuming **`Open Meta 20`** from synced state, so **`Arena_Analytics_PC2_Live`** displays all 3 leagues in one place.
