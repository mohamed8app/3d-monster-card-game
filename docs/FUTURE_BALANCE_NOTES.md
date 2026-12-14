# Future Balance & Card Classification Notes

## 1. Spell Cards (`#171–#470`) — Mandatory Tier Classification (`T1–T7`) Pass
* **Status:** Deferred (Pending major Spell balance & effect redesign pass).
* **Requirement:** All **300 Spell cards** (`#171–#470`) MUST undergo a dedicated **Tier (`T1–T7`) classification and Mana Cost alignment pass** across all 4 sources of truth:
  * `UnityGame/Assets/Resources/cards_10000.json`
  * `Arena_Lab_V2/data/cards_v2_2270.json` (PC1 & PC2)
  * `Docs/التصنيف الشامل.xlsx`
* **Known Discrepancies Captured During Audit (`2026-12-15`):**
  * **76 out of 300 Spells** currently have `tier != mana` (e.g., `#199 Miracle of Eden` marked `T7` with `Mana=2`, `#198 Time Rewind` marked `T6` with `Mana=2`, `#212 Spartan Hook` marked `T2` with `Mana=5`, `#174 Minor Siphon` marked `T1` with `Mana=3`).
  * Actual Spell Mana distribution is heavily skewed toward low costs (`M1=49, M2=85, M3=81, M4=41, M5=31, M6=6, M7=7`) vs intended Tier counts (`T1=60, T2=58, T3=59, T4=43, T5=40, T6=20, T7=20`).
  * Tier counts `T2=58, T3=59, T4=43` are also off from clean `60 / 60 / 40` quotas.
* **Goal When Executing:** Align every Spell's `tier`, `mana`, and effect power budget cleanly across `T1–T7` (and per category: Attack / Curse / Buff / Utility) once Spell effect rewrites are finalized.

## 2. Covenant Cards (`#71–#170`) — Separate Non-Tiered System
* **Note:** Covenants are designed as a separate binding-contract mechanic (`Mana 1–3` + permanent self-restriction) and are NOT balanced on the standard `T1–T7` Monster/Spell tier ladder.
## 3. LOCKED Monster Summon Mana / Tier Quota Rule (Enforced `2026-12-15`)
* **Quota per Element (10) & per Tribe (10) for Regular Monsters (800):**
  `T1=13, T2=18, T3=18, T4=13, T5=9, T6=5, T7=4` (`80` each, `tier == mana` for 100% of all 1,030 Monsters).
* **Rule:** NEVER change a Monster/Barrier/Evolving card's **Summon Mana Cost / Tier** during balance tuning. Balance overpowered or weak monsters exclusively via **`ATK`, `DEF`, Passives, or Active Skill power / Active Skill activation mana (allowed up to 8 Mana)**.
* **Pending PC2 Sync:** Once the active Open Meta 20 league finishes on PC2 (`Y:`), sync `Arena_Lab_V2/data/cards_v2_2270.json` to `Y:\data\cards_v2_2270.json` before training the next Master Fighter.

