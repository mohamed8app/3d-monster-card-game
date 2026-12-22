# Deck of Veils — Locked Stat Budget Architecture (`Model B` — v1.0)

> **LOCKED ARCHITECTURAL STANDARD (NON-NEGOTIABLE):**  
> Just like `Tier == Mana`, all `1,030` combat cards (`880` ATK+DEF Monsters + `150` DEF-Only Barriers) have their `ATK / DEF` permanently governed by **Model B** below and monitored live in **`Card_Balance_Studio.py -> تقييم الدفاع والهجوم OK`** (`6` live `OK / FAIL` watchdogs). All future balance tuning from `Arena Lab` is performed exclusively on **Passives and Active Skills** without violating these locked stat tables.

---

## 1. Master Formula (Full Precision Until Final Integer Allocation)

$$B_i = (A_0 + D_0) \times M(T) \times F_{\text{slots}} \times F_{\text{AB}}$$

$$P_{\text{ATK}} = \frac{A_0}{A_0 + D_0} + E, \qquad \text{ATK}^* = B_i \times P_{\text{ATK}}, \qquad \text{DEF}^* = B_i - \text{ATK}^*$$

- **No intermediate rounding:** $B_i$, $\text{ATK}^*$, and $\text{DEF}^*$ remain floating-point until the final integer `(ATK, DEF)` assignment.
- **Tribe Modifier:** Strictly **`0%`** (neutral — Tribe identity belongs to synergy, cooperation, and Leader auras).

---

## 2. Locked Table 1 — Role Reference Values at `T1` (`A0 / D0`)

| Combat Class | `T1` Reference (`A0 / D0`) | Base Budget `B0` | Base `ATK%` | Scope |
|---|---:|---:|---:|---|
| **Assassin (`مغتال`)** | `10 / 10` | `20` | `50.00%` | Regular + A/B |
| **Attacker (`مهاجم`)** | `8 / 13` | `21` | `38.10%` | Regular + A/B |
| **Evolving (`متطور S1`)** | `6 / 12` | `18` | `33.33%` | `80` Evolving (`T1–T4` only) |
| **Disruptor (`معطّل`)** | `6 / 14` | `20` | `30.00%` | Regular + A/B |
| **Support (`داعم`)** | `5 / 15` | `20` | `25.00%` | Regular + A/B |
| **Defender (`مدافع`)** | `4 / 18` | `22` | `18.18%` | Regular + A/B |
| **Barrier (`درع`)** | `0 / 32` | `32` | `0.00%` | `150` Barriers (`ATK = 0` always) |

---

## 3. Locked Table 2 — Linear Tier Multiplier (`+25%` per Tier)

$$M(T) = 1 + 0.25 \times (T - 1)$$

| Tier (`Mana`) | `M(T)` | Barrier Base (`32 × M`) | Attacker Base (`21 × M`) | Defender Base (`22 × M`) |
|---|---:|---:|---:|---:|
| **`T1`** | `1.00×` (`100%`) | `32` | `21.0` | `22.0` |
| **`T2`** | `1.25×` (`125%`) | `40` | `26.25` | `27.5` |
| **`T3`** | `1.50×` (`150%`) | `48` | `31.5` | `33.0` |
| **`T4`** | `1.75×` (`175%`) | `56` | `36.75` | `38.5` |
| **`T5`** | `2.00×` (`200%`) | `64` | `42.0` | `44.0` |
| **`T6`** | `2.25×` (`225%`) | `72` (`68` at `2P`) | `47.25` | `49.5` |
| **`T7`** | `2.50×` (`250%`) | `80` (`76` at `AB`) | `52.5` | `55.0` |

---

## 4. Locked Table 3 — Zero-Sum Elemental Micro-Tilt (`E`, `±3.0%` Max)

> Transfers ratio percentage points between `ATK%` and `DEF%` only — **0.00% change to total budget $B_i$**!

| Element | `E` (ATK% shift) | Counterpart Element | `E` (ATK% shift) |
|---|---:|---|---:|
| **Fire (`النار`)** | `+3.0%` | **Earth (`الأرض`)** | `-3.0%` |
| **Electric (`الكهرباء`)** | `+2.4%` | **Ice (`الجليد`)** | `-2.4%` |
| **Dark (`الظلام`)** | `+1.6%` | **Water (`الماء`)** | `-1.6%` |
| **Air (`الهواء`)** | `+0.8%` | **Nature (`الطبيعة`)** | `-0.8%` |
| **Sand (`الرمل`)** | `+0.3%` | **Light (`الضوء`)** | `-0.3%` |
| **Sum (10 Elements)** | **`0.0%`** | — | **`0.0%`** |

---

## 5. Locked Table 4 — Ability Slot & `A/B` Multipliers

- **Monsters (`880`):** `1` slot = `1.06` (`+6%`), `2` slots = `1.00` (`0%`), `3` slots = `0.95` (`-5%`), `4` slots = `0.90` (`-10%`), `0` slots = `1.00` (allowed **exclusively** for `70` `A/B` Monsters).
- **Barriers (`150`):** `1P` (standard baseline) = `1.00`, `2P` = `0.95` (`-5%`).
- **Hidden Stance (`A/B`):** `F_AB = 0.95` (`-5%`) for all `100` `A/B` cards (`70` Monsters + `30` Barriers), `1.00` otherwise.

---

## 6. Locked Rules — Evolving (`80`), Barriers (`150`), & Uniqueness Allocator

1. **Evolving Monsters (`80` — `T1–T4`):**
   - `S1 = 100%`, `S2 = 150%`, `S3 = 200%` — computed from **unrounded `B_i`** (`tot_s = round(B_i × mult)`, `atk_s = round(tot_s × P_ATK)`, `def_s = tot_s - atk_s`) so rounding error never compounds.
   - **In-Battle Evolution Rule:** Evolving increases max ATK/DEF to the new stage while **preserving prior damage taken and active debuffs** (no free full heal/cleanse).
2. **Barriers (`150` — `ATK = 0`):**
   - Identical `(Element, Tier, is_ab, n_slots)` groups receive zero-sum micro-spread (`-1, 0, +1` for size 3; `-1, +1` for size 2) so there are **0 duplicate Barrier DEF values within any `(Element × Tier)`** while keeping every Element's average Barrier DEF identical.
3. **Uniqueness & Accuracy Hard Laws (880 Monsters):**
   - **Priority 1:** `0` duplicate `(ATK, DEF)` inside every `(Element × Tier)` AND every `(Tribe × Tier)`.
   - **Priority 2:** `|ATK + DEF - round(B_i)| <= 1` (`0` cards deviating by `> 1` point).
   - **Priority 3:** Global repeat cap `<= 4` (`0` pairs above `4`, targeting `<= 3` wherever possible).
   - **Priority 4:** Minimize Role Ratio Deviation `|actual_ATK% - P_ATK|` (`mean <= 2.0%`, `max <= 8.5%`).

---

## 7. Live Watchdog Verification (`Card_Balance_Studio.py -> تقييم الدفاع والهجوم OK`)
All 6 architectural watchdogs run live on `cards_10000.json` on every launch/refresh:
1. **Roles + Evolving (`roles`):** Strict descending `ATK%` order, `mean_dev <= 2.5%`, `max_dev <= 8.5%`.
2. **10 Elements (`elems`):** `0` `(Element × Tier)` duplicates, `mean_dev <= 2.0%`, Reg total budget spread `<= 0.60`.
3. **10 Tribes (`tribes`):** `0` `(Tribe × Tier)` duplicates, `mean_dev <= 2.0%`, Reg total budget spread `<= 0.60`.
4. **150 Barriers (`bars`):** `ATK == 0`, `0` `(Element × Tier)` duplicates, strict `T1 < ... < T7` scaling.
5. **80 Evolving (`evos`):** Strict `S1 < S2 < S3` AND `T1 < T2 < T3 < T4` monotonicity across all 3 stages.
6. **Hard Laws (`laws`):** `et_dups = 0`, `trt_dups = 0`, `over_4 = 0`, `budget_dev > 1 = 0`, `mean_ratio_dev <= 2.0%`.
