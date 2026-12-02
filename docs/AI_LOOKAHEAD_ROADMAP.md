# AI Maturity & Runtime Lookahead Architecture Roadmap

## Core Design Decision: Keep Training Fast, Think Deeper at Runtime

1. **Training Phase (`Arena_Lab_V2` on CPU / PC #2 — Lookahead OFF):**
   - `FighterNet` (`220 -> 256 -> 128 -> 63` Policy + Value network) and `DeckDrafter` are trained in pure Python without tree search during training.
   - This keeps CPU self-play / IQ Improvement League fast (~20–100+ matches/sec) so the models can accumulate tens of thousands of matches to mature:
     - **Policy clarity** (avoiding novice blunders, learning tempo & legal combos)
     - **State Value accuracy (`value_head`)** (recognizing winning vs losing board states)
     - **Deck focus (`focus_pct` & `settled_deck.json`)** (refining 50-card synergy decks)
   - Note: Never discard prior training — weights saved in `brain.pt` / `brain_unity.bytes` automatically power runtime Lookahead once exported.

2. **Runtime Inference Phase (`UnityGame` Engine — Lookahead ON):**
   - Implemented in [`V2LookaheadEngine.cs`](./UnityGame/Assets/Scripts/Core/V2LookaheadEngine.cs), [`V2NeuralBrain.cs`](./UnityGame/Assets/Scripts/Core/V2NeuralBrain.cs), and [`AIOpponent.cs`](./UnityGame/Assets/Scripts/Core/AIOpponent.cs).
   - Instead of executing the single highest-logit impulsive action from `FighterNet`, the AI:
     1. Snapshots only **public battlefield state + AI's own hand** (never peeking at the human player's hidden hand or deck order).
     2. Evaluates top legal Depth-1 candidate actions (`End Turn`, `Sacrifice`, `Play Card`, `Monster Active Skill`, `Aether Draw`) inside a zero-UI shadow simulation.
     3. Tests both immediate post-action combat resolution and a Depth-2 follow-up action + combat resolution.
     4. Scores resulting post-combat boards using **the model's own trained `FighterNet.EvaluateStateValueOnly(...)` (`value_head`)**, plus terminal Lethal/Survival guards and a subtle `policy_head` prior tie-breaker.
   - Result: Mature brains achieve real forward tactical foresight (catching Lethal lines, avoiding suicidal trades, sequencing spells/buffs before combat) with **zero extra training time** and **~2–5 ms decision latency**.

## Testing & Verification Checklist

- **Verify Live Brains Linked:** Unity's `V2NeuralBrain.FindLiveArenaLabV2Directory()` automatically discovers local `Arena_Lab_V2/saved_models` OR PC #2 live share (`Y:\saved_models` / `\\192.168.1.6\Arena_Lab_V2`), loading the newest `brain_unity.bytes` & `settled_deck.json`.
- **Inspect In-Game Combat Log:** During AI turns, the Battle Log displays `Lookahead` evaluations (`Val +0.xx | Conf xx%`) whenever Lookahead selects or confirms an action.
- **Toggle Comparison:** `AIOpponent.enableLookahead` (default `true`) allows A/B comparison between raw reactive neural play (`false`) and Depth-2 shadow Lookahead (`true`).
