# MasterFighter V3 — Path to Unbeatable Apex AI Roadmap

> **Document Purpose:** Strategic engineering audit and phased roadmap capturing the current trajectory of `MasterFighterV3` and the exact remaining upgrades required to turn it from a strong champion into an Apex-tier opponent that feels virtually unbeatable against skilled human players.

---

## 1. Executive Assessment

- **Current Trajectory Score:** **~72% on the right track (70%–75%)**
- **Core Verdict:** The foundation (card catalog encoding, Transformer architecture, action-aligned policy heads, asymmetric privileged critic, PFSP opponent pool, and strict promotion gates) is **fundamentally sound and should NOT be rebuilt from scratch**.
- **Mathematical Reality of Card Games:** In a stochastic, imperfect-information card game (40-card shuffled decks, hidden hands, 1,500 unique cards, and hidden dual-stance `A/B` mind games), no mathematically optimal agent can win 100% of single games due to draw variance. Practically, an "unbeatable Lord of the Game" means **80%–90%+ win rate across a series against top human players**, near-zero tactical blunders, surgical lethal sequencing, and strong counter-play against every deck archetype.

---

## 2. Live Baseline Snapshot (PC #2 — Cycle 92)

Measured from `Y:\benchmarks\master_fighter_v3\trainer_state.json` & `champion.pt` (`2026-12-09`):

| Metric | Observed Value | Significance |
|---|---:|---|
| Architecture | `MasterFighterV3` (`2,838,439` params, 3-layer Pre-LN Transformer, `d_model=128`, 4 heads) | Clean, fast CPU & Unity inference footprint |
| Training Progress | Cycle `92`, `11,776` games, `17` promotions / `75` rejections, `14` Apex cycles | Still very early in total game volume |
| `vs_random` | **98.75%** (`79/80`) | Near-ceiling against random play |
| `vs_heuristic` (`SmartHeuristicV3`) | **100.0%** (`80/80`) | Complete mastery over heuristic baseline |
| **Unseen Holdout Cards (20 cards)** | **100.0%** (`60/60` vs `SmartHeuristicV3`) | Proves genuine mechanic comprehension, not memorization |
| `vs_oneply` (`OnePlyTacticalPlayerV3`) | **73.75%** (`59/80`, 1-sided 95% LB `66.25%`) | Strong, but exposes the 0-ply vs lookahead gap |
| Card Mastery Funnel (`1,480` trainable) | **100.0%** Stages 1–5 (`1,480/1,480`), **79.8%** Stage-6 Winning Mastery (`1,181/1,480`) | Full mechanic exposure; ~20% of cards still maturing |

---

## 3. The 5 Remaining Glass Ceilings (The Missing ~28%)

Closing these five gaps — in priority order — bridges the distance from "strong champion" to "Apex Lord of the Game":

### Gap 1 (~10%): Neural-Guided Runtime Search / Within-Turn Lookahead (0-Ply → Multi-Step Search)
- **Current Limitation:** In [`V3MasterFighterBrain.cs`](./UnityGame/Assets/Scripts/Core/V3MasterFighterBrain.cs), `MasterFighterV3` executes a single 0-ply forward pass (`SelectAction`) per decision — pure instant intuition with zero forward calculation. In complex multi-action turns (5–7 sequenced plays, sacrifice ordering, breaking Barriers before Covenant/Spell execution, or spotting exact multi-step Lethal), raw intuition can miss optimal lines. This is also why `OnePlyTacticalPlayerV3` (which evaluates 1 step ahead in an engine clone) still takes ~26% of games.
- **Engineering Principle:** No AI in strategic gaming history (AlphaZero, MuZero, Stockfish NNUE) reached unbeatable superhuman play on a policy network alone without **neural-guided tree search**.
- **Proposed Solution:**
  1. Keep Python self-play training fast (0-ply rollout speed).
  2. Implement a **Neural-Guided Within-Turn Beam Search / Determinized Rollout Engine (`V3LookaheadEngine`)** inside Unity (mirroring the design philosophy in [`AI_LOOKAHEAD_ROADMAP.md`](./AI_LOOKAHEAD_ROADMAP.md)):
     - Uses `MasterFighterV3` `policy_head` probabilities to prune down to top-`K` legal candidates per step.
     - Simulates full turn sequences (play, skill, sacrifice, combat resolution) strictly on **public battlefield state + AI's own hand** (100% fair play, zero hidden-hand peeking).
     - Evaluates leaf states with `MasterFighterV3`'s own trained `value_head` + `lethal_head` (plus terminal Win/Loss detection).
     - Optional determinized opponent-response ply (1–2 enemy counter-turn samples) for lethal/survival verification within a tight `15–50 ms` frame budget.
- **Expected Impact:** Largest single ELO jump without discarding any existing trained weights.

---

### Gap 2 (~6%): Apex Shaping Annealing (`Phi` + `Discipline` → Pure `0%` Terminal Outcome)
- **Current Limitation:** In [`master_trainer_v3.py`](./Arena_Lab_V2/trainer/master_trainer_v3.py), `enable_discipline_shaping = True` remains active indefinitely during Apex cycles (`Phi` board potential + discipline penalties + `aux_threat` / `aux_lethal`).
- **Why It Creates a Ceiling:** Dense shaping accelerates early/mid learning dramatically, but at Grandmaster/Apex level it imposes a **human designer's bias ceiling**. If a superhuman line requires a temporary material sacrifice or leaving Mana unspent to bait a trap and win 2 turns later, heuristic `Phi` penalties can discourage the network from discovering it.
- **Proposed Solution:**
  1. Keep shaping ON until `MasterFighterV3` crosses a high stability threshold (e.g., `vs_oneply` 1-sided 95% LB `>= 80.0%`).
  2. Introduce an automatic **Apex Shaping Annealing Schedule**: decay `Phi` and discipline penalty weights smoothly from `1.0 → 0.5 → 0.2 → 0.0` across promotions while retaining PFSP self-play and strict promotion gates.
  3. Final Apex phase optimizes **pure game victory (`+1.0 / -1.0`)** so the model can surpass human heuristic assumptions.

---

### Gap 3 (~5%): Sequential Match Memory & Opponent Belief / Mind-Game Reading
- **Current Limitation:** `StateTokenizerV3` provides an `Observed Opponent Profile` (global summary of opp board + graveyard), but has **no true sequential turn history**. It cannot track:
  - How many turns the opponent has been holding a specific card slot (telltale sign of a reactive board-wipe or finisher).
  - Exact history of opponent's **Hidden Dual-Stance (`A/B`)** switches, bluffs, and triggered traps across turns.
  - Exact count of key spells/covenants already spent from the opponent's 40-card deck (max 2 copies rule).
- **Why It Matters:** Against strong human players who bluff Hidden Dual-Stances and bait removal spells, a stateless snapshot agent can be out-maneuvered psychologically.
- **Proposed Solution:**
  1. Add a compact **Public Event History Token Window** (e.g., last 8–12 public opponent actions: played cards, stance arm/refresh events, trap triggers, sacrificed cards) + opponent hand-slot **hold-duration features** (strictly public observations).
  2. Feed these tokens into the existing Transformer (or a lightweight recurrent belief summary) — keeping exact Python/Unity parity.
  3. *Note:* This changes the input schema (`schema_hash`), so schedule it cleanly as a **V5 Architecture Milestone** (using weight transfer / warm-start for existing layers).

---

### Gap 4 (~4%): Adversarial Meta Deck Archetype Gauntlet (Beyond Random + 4 Canonical Decks)
- **Current Limitation:** Promotion gates currently test `50%` random decks + `50%` the 4 canonical decks in `canonical_decks.json`.
- **Why It Matters:** Competitive human players build ruthless, high-synergy **Meta decks** (Freeze-Lock, Burn-OTK, Barrier-Stall, Graveyard-Revive Loops, Evolving-Ramp, Covenant-Tax Lock, Hidden-Stance Trap Control). If `MasterFighterV3` rarely faces brutal synergy decks in training/gating, a human with a tuned combo deck can exploit blind spots.
- **Proposed Solution:**
  1. Curate and maintain a **20–30 Meta Archetype Deck Library** covering every degenerate and competitive synergy across all 1,500 cards.
  2. Gradually add an **Adversarial Deck Evolution / Exploiter Pool** that searches for decks capable of beating the current Champion and feeds those exact decks back into `MasterFighterV3`'s training distribution and Promotion Gate.

---

### Gap 5 (~3%): Training Scale, Card Mastery Completion & Capacity Audit
- **Current Limitation:** At `11,776` games (`Cycle 92`), `MasterFighterV3` is still in the earliest phase of its lifecycle for a 1,500-card game (~20.2% of cards have not yet reached Stage-6 winning mastery).
- **Proposed Solution:**
  1. Run continuous uninterrupted Apex self-play toward **100,000–500,000+ high-intensity matches** until:
     - Stage-6 Winning Mastery reaches **95%+** across all trainable cards.
     - `vs_oneply` 1-sided 95% LB clears **85.0%+** (Tier 6 Apex Mythic target).
  2. Monitor promotion acceptance rate and value-head calibration; only consider scaling network width/depth (`d_model: 128 → 192/256`, `n_layers: 3 → 4`) if clear capacity saturation is observed after >100k games.

---

## 4. Recommended Phased Execution Order (Highest ROI First)

| Phase | Upgrade | Requires Retraining From Scratch? | Expected Strength Gain |
|---|---|---|---|
| **Phase A (Now)** | Continue uninterrupted `MasterFighterV3` Apex training on PC #2 + expand Meta Deck Library (`Gap 4 + Gap 5`) | **No** (same checkpoint) | High — closes remaining 20% card mastery & hits Tier 6 (`>=85%` vs 1-Ply) |
| **Phase B (Next)** | Anneal `Phi` + `Discipline` shaping down to `0%` once `vs_oneply` LB `>= 80%` (`Gap 2`) | **No** (fine-tune same checkpoint) | Medium-High — removes human heuristic ceiling |
| **Phase C (Biggest Leap)** | Add **Neural-Guided Within-Turn Search (`V3LookaheadEngine`)** in Unity using `MasterFighterV3`'s `policy + value + lethal` heads (`Gap 1`) | **No** (zero retraining; amplifies existing brain) | **Massive** — transforms instant intuition into true multi-step tactical calculation |
| **Phase D (V5 Milestone)** | Add **Public Turn-History & Opponent Hold-Age / Bluff Belief Tokens** (`Gap 3`) + optional capacity scale-up | Warm-start transfer to V5 schema | High vs elite human bluffers & mind games |

---

## 5. Future QA & Exploit-Discovery Notes (Beyond the 42-Model League)

> **Context:** The 42-model Deck Evolution League (`deck_league_v3.py`, including `#41 Glitch_41` and `#42 Blitz_42`) plus `synergy_lab_v3.py` catches an estimated **~65%–75%** of balance issues (overpowered individual cards, 2-card synergies, framework combos, and hyper-aggro rush shells). The remaining **~25%–35%** (3–4 card "all-or-nothing" OTK combos, counter-intuitive self-harm/delay exploits that a frozen sane `MasterFighterV3` won't attempt, and rare multi-mechanic engine bugs) should be covered before launch via two lightweight offline QA tools:

1. **Static Mechanic & Combo Graph Scanner (`Static Combo Scanner`):**
   - A fast offline Python analyzer over the full 1,500-card JSON (`cards_v2_2270.json`) that builds a directed resource/trigger graph linking:
     - Mana generation / cost reduction / free-play triggers
     - Card draw / tutor / deck-cycling engines
     - Clone / revive / death-trigger / active-skill refresh loops
     - Uncapped stat-scaling, direct commander burn, and condition-bypass synergies
   - Surfaces high-risk **3–4 card OTK shells and potential infinite-loop candidates** in seconds — catching combos that incremental 1–2 card hill-climbing (`DeckBuilderV3`) rejects before all pieces assemble.
2. **Engine Chaos Fuzzer & Edge-Case Stress Tester:**
   - Automated high-volume fuzzing harness intentionally colliding extreme multi-mechanic states (Freeze + Thorns + Clone + Hidden Dual-Stance `A/B` + Evolving Stages + Covenants + Graveyard Revive chains) inside `battle_engine.py` (with Unity parity checks).
   - Flags crashes, infinite trigger loops, stat/damage overflows, impossible turn-1/turn-2 kills, or rule-invariant violations that rational win-seeking AI agents rarely trigger.

---

## 6. Open Discussion Checklist (For Future Sessions)
- [ ] **Phase A:** Should we build the 20–30 Meta Archetype Deck Pack before pushing `MasterFighterV3` past 50k games?
- [ ] **Phase B:** Exact trigger threshold for Apex Shaping Annealing (`80%` vs `85%` `vs_oneply` LB) and decay curve.
- [ ] **Phase C:** Target frame-time budget in Unity for `V3LookaheadEngine` (`20 ms` / `50 ms` / async coroutine over `150 ms` during AI turn animation).
- [ ] **Phase D:** Exact public history events to encode for Hidden Dual-Stance (`A/B`) bluff detection.
- [ ] **Future QA Tools:** Build the offline **Static Combo Graph Scanner** + **Engine Chaos Fuzzer** ahead of pre-launch balance lock.
