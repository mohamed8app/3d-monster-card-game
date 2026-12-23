# Post-Refactor Snowball & Board Control Study (`Deck of Veils`)

> **Status:** **Variant C (`Arrival Ward 30%` — Law #35) ADOPTED & IMPLEMENTED** in both Python (`battle_engine.py`) and Unity (`MonsterInstance.cs` / `V2CardMechanicsEngine.cs` / `CombatSystem.cs`) after 240-match A/B validation (`P1 63.7% -> 53.8%`, `T4 Lead 68.3% -> 60.5%`, `Comebacks 29.8% -> 32.7%`, `AvgTurns 18.4 -> 17.9`). Remaining variants (B/D) stay deferred until after the 120 Barriers + 730 Regular Monsters refactor.  
> **Recorded:** 2026-12-23  
> **Goal:** Evaluate and tune early board-control snowballing ("whoever controls the board first kills every newly summoned monster for free") using real post-refactor decks in `Arena_Lab_V2`.

---

## 1. Empirical Baseline (Pre-Barrier/Monster Refactor — 120 Games)

Measured in `Arena_Lab_V2` (60 Random Decks + 60 Structured Elemental Decks):

| Metric | Random Decks (`N=60`) | Structured Decks (`N=60`) | Healthy Target |
|---|---:|---:|---|
| **Player 1 (First-Mover) Win Rate** | `48.3%` | `46.7%` | `47% – 53%` (Healthy) |
| **Average Match Length** | `18.9 turns` | `17.2 turns` | `14 – 20 turns` (Healthy) |
| **Turn-4 Board Lead (+2 units) Win Rate** | `64.1%` (`25/39`) | **`76.1%`** (`35/46`) | **`58% – 65%`** (Too Snowbally) |
| **Turn-6 Overall Lead Win Rate** | `70.3%` (`26/37`) | **`75.0%`** (`30/40`) | **`60% – 68%`** (Elevated) |
| **Comeback Rate (from Turn-6 deficit)** | `29.7%` | **`25.0%`** | **`32% – 40%`** |

---

## 2. Root-Cause Diagnosis

Two compounding factors create the feeling that "the first player to establish board control kills every new monster immediately":

1. **Deck Composition Factor (Random vs Synergistic Decks):**
   - Random decks lack reliable board-swing tools (AoE spells, freeze/silence tempo breakers, Barriers, Hidden Stance `A/B` punishers, and on-summon impact units).
   - Once the **120 Regular Barriers** and **730 Regular Monsters** are refactored with element/tribe identities (including on-summon triggers, defensive retaliation, and disruption), natural comeback tools will increase.
2. **Core Combat Rule Factor (Free Trades):**
   - Newly summoned monsters suffer **Summoning Sickness** (cannot attack on the turn they enter).
   - When an established enemy monster attacks a defending monster, **the defender deals 0 counter-damage (`No Counter-Strike`)** unless it has a specific Reflect passive.
   - Result: the board leader repeatedly clears newly summoned units at **0 DEF cost (`100% Free Trade`)**, compounding tempo exponentially.

---

## 3. Post-Refactor A/B Testing Plan (In `Arena_Lab_V2`)

**Do NOT change core combat rules before finishing the 120 Barriers + 730 Regular Monsters refactor.**  
Once the full 1,500-card catalog refactor is complete and champion decks (Gora/Navi + Element/Tribe/Playstyle decks) are built, run a controlled 500-game A/B benchmark in `Arena_Lab_V2`:

| Variant | Rule Tested | Key Metrics to Watch |
|---|---|---|
| **A (Baseline)** | Current rules with fully refactored 1,500 cards + real decks | Check if refactored Barriers/Monsters already drop T4 lead win rate to `<= 65%`. |
| **B (Partial Defender Counter-Strike)** | Defending non-Barrier monster deals `30%` or `40%` of its `ATK` back to a melee attacker (strict integer rounding; `0` if Frozen/Disarmed/Sleeping). | Does T4/T6 snowball drop to `60%–65%` without making Aggro unplayable or matches too long? |
| **C (First-Turn Summon Ward)** | Newly summoned non-Barrier monsters take `-25%` combat damage until their owner's next turn (only while still summoning-sick). | Prevents instant 1-shot clears of newly played T3–T7 units while keeping combat clean & fast. |
| **D (Empty-Board Catch-Up)** | If a player starts their turn with `0` monsters while opponent has `>= 3`, grant `+1` temporary Mana that turn. | Rewards comeback turns without altering combat math. |

---

## 4. Decision Criteria for Adoption

Adopt a rule change **ONLY IF** Variant A (post-refactor baseline) still shows:
- `T4 Board Lead (+2) Win Rate > 68%`, **OR**
- `Comeback Rate < 28%` across real synergistic decks, **AND**
- The winning candidate brings snowball into `58%–65%` while keeping `P1 Win Rate` within `47%–53%` and `Avg Turns <= 20`.
