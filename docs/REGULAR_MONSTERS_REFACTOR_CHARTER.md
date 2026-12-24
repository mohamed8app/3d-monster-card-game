# Regular Monsters Refactor Charter (730 Cards — Locked Rules)

> **MANDATORY PRE-FLIGHT CHECK:** Read this file before designing or refactoring ANY stage of the **730 Regular Monsters** (`300` Element-Path + `430` Tribe-Path). Never deviate from these rules.

---

## 1. Locked Quotas & Constants
- **Fixed `(P, A)` Counts:** NEVER change any card's number of Passives (`P`) or Active Skills (`A`) during identity refactoring.
- **Fixed Stats & Cost:** NEVER change `Tier == Mana` or Model B `ATK / DEF` values during identity refactoring.
- **Structural Exception Rule:** If a structural mismatch is discovered in `(P, A)` or distribution quotas, log it for a separate dedicated review — NEVER silently alter it mid-refactor.

## 2. Monster vs. Barrier Functional Separation
- **Barriers** plant threats, hold territory, provide defensive layers, or enforce steady elemental pressure.
- **Monsters** **build on top of** those elemental threats: they exploit, amplify, spread, detonate, or convert them into tactical/offensive plays.
- Monsters are NOT forbidden from applying elemental statuses (e.g., `Burn` for Fire), provided their **tactical function** is distinct from Barriers and not a copy-paste of Barrier passives.

## 3. Role Discipline (`Attacker / Defender / Disruptor / Support / Assassin`)
- Every monster's abilities must serve its assigned **Combat Role** (`Attacker`, `Defender`, `Disruptor`, `Support`, `Assassin`).
- Roles define **combat function**, NOT rigid ability templates:
  - Not every `Defender` needs `Taunt`.
  - Not every `Assassin` needs `Execute`.
  - Not every `Support` needs `Mana` or `Draw`.

## 4. Dual Identity: Element × Tribe × Sub-Faction
- **Element-Path (`300` cards):** **Element defines the Win Condition**; **Tribe & Sub-Faction define the personality and execution style** (e.g., Fire Mage = wide fire pressure; Fire Giant = heavy cleave/burn; Fire Insect = spreading/swarming burn; Fire Undead = death/grave burn).
- **Tribe-Path (`430` cards):** **Tribe defines the Win Condition**; **Element & Sub-Faction color the execution**.
- Neither identity may erase the other, and Tribes must NOT be reduced to repetitive rigid stereotypes.

## 5. Active Skill Pricing & Anti-Abuse Limits
- **Active Skill Mana Cost** is priced by **actual gameplay value** — NOT Tier alone:
  - Actual effect power, activation timing, target count, repeatability, and value-per-mana.
- **Tailored Safeguards (Not Blanket Caps):** Every reactive/scaling/repeatable mechanic must have an explicit, fitting limit:
  - `1/Turn` where appropriate
  - Explicit stack / bonus cap (e.g., max stacks or `+100%` base ATK where appropriate — NOT blindly applied to every mechanic)
  - No self-retriggering loops or infinite chains
  - No unbounded exponential scaling

## 6. Strict Charter Compliance & Anti-Duplication
- Every passive and active skill MUST come strictly from the **Locked 7-Tab Effects Charter** (`Docs/effects_charter.json` & 47 Laws) — ZERO banned mechanics (`Chill`, `Hunter's Mark`, `Sunder`, `Shifting/Vengeful Curse`, `Corrode`, `Chameleon`, `Battle Legacy`, `Phalanx`, `Taunt Pierce`, `Thorns Aura`, `Spell Power`, `Skill Boost`, `Echo`, `Cost Tax`, `Face Recoil`, `Leader Anti-Heal`, `Idle Penalty`, `Sanctuary Guard`, `Overcharge`, `Memory Lock`, `Narrow Lanes`, `Lane Hazard`, `Slot Trap`).
- Respect Element exclusivity laws (e.g., `Freeze` = Ice only; `Burn` = Fire/Light/Electric only; `Poison` = Nature/Dark/Sand/Water only; `Cocoon` = Insect only).
- **Zero Functional Duplication:** No two cards in the same Element/Tribe should serve the exact same tactical job.

## 7. Three Core Design Principles
1. **No Ability Without Justification:** Never add filler text just to occupy a slot; every Passive and Active must serve a clear tactical purpose.
2. **No Cosmetic-Only Identity:** Element, Tribe, and Role must be felt in gameplay mechanics, not just in the card name or artwork.
3. **Never Sacrifice Diversity for Numeric Uniformity:** Cards should be balanced in value and viability while preserving distinct playstyles and personalities.

## 8. Execution Cadence & Parity Verification (Element-by-Element)
- **Stage Breakdown per Element (`30` cards):**
  1. Stage 1: `T1 + T2`
  2. Stage 2: `T3 + T4`
  3. Stage 3: `T5 + T6 + T7`
- **Mandatory Closing Checklist After Completing Each Element (`30` cards):**
  1. Implement all new ops cleanly in Python (`Arena_Lab_V2/engine/mon_mechanics.py` + engine hooks).
  2. Implement 1-to-1 mirror in Unity (`UnityGame/Assets/Scripts/Core/MonsterMechanicsEngine.cs` + engine hooks).
  3. Maintain a unified reference of ops & execution rules across both engines.
  4. Test interactions & edge cases in Python + verify Unity compilation (`DeckOfVeils.exe` build).
  5. Sync & verify `PARITY_DIFF == 0` across all 3 JSON files (`cards_10000.json`, `cards_v2_2270.json`, `cards_ar.json`).
  6. Officially close the Element before moving to the next Element (`Fire -> Water -> Nature -> Earth -> Ice -> Electric -> Dark -> Light -> Air -> Sand`).
