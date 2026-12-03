# -*- coding: utf-8 -*-
"""
Arena Lab V3 — Phase 3 (P3) Single-Card Ablation & 2x2 Synergy Lab
(`engine/synergy_lab_v3.py`).

Implements:
  1. Single-Card Ablation (`evaluate_single_card_ablation`):
       Replaces card C in a settled 40-card deck with a mana-matched neutral baseline
       from the same legal pool and evaluates both under the EXACT SAME Frozen MasterFighterV3
       on matched duplicate-bridge paired seeds.
  2. 2x2 Factorial Synergy Interaction (`evaluate_pair_synergy_2x2`):
       Constructs D_11 (A+B), D_10 (A only), D_01 (B only), D_00 (neither) inside a host deck
       and computes the true interaction term:
         Delta_AB = W_11 - W_10 - W_01 + W_00
       with pair-level bootstrap 95% CI and two-sided bootstrap p-value.
  3. Hybrid Candidate Discovery (`select_synergy_candidate_pairs`):
       Combines top co-occurring winning pairs (~150) PLUS stratified exploratory random pairs
       (~50-100 across underrepresented mechanics/elements/tribes) so hidden combos are discovered!
  4. Multiple-Testing Control (`apply_bh_and_by_fdr`):
       Computes BOTH Benjamini-Hochberg (BH, exploratory screen) AND Benjamini-Yekutieli
       (BY, conservative dependence-robust confirmation scaling by H_m = sum(1/k))!
"""

from __future__ import annotations

from collections import Counter
import itertools
import math
import random
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

import numpy as np

from .battle_engine import BattleEngine
from .benchmark_ruler import deal_seed
from .card_model import DECK_SIZE, MAX_COPIES, CardDB, get_card_db
from .deck_sampler_v3 import play_single_game_v3
from .master_fighter_v3 import FrozenMasterPlayerV3


def _pick_neutral_baseline(
    target_cid: int,
    exclude_ids: Set[int],
    db: CardDB,
    legal_pool: Optional[Sequence[int]] = None,
) -> int:
    """
    Selects a deterministic, mana-matched neutral replacement card of the same type
    for fair Single-Card Ablation and 2x2 factorial contrasts.
    """
    tc = db.get(target_cid)
    pool = list(legal_pool) if legal_pool is not None else list(db.all_ids)
    same_type = [
        cid for cid in pool
        if cid != target_cid and cid not in exclude_ids and db.get(cid).type == tc.type
    ]
    if not same_type:
        same_type = [cid for cid in pool if cid != target_cid and cid not in exclude_ids]
    if not same_type:
        return target_cid

    # Closest mana cost, neutral/mid-tier stats, lowest mechanic complexity
    def _key(cid: int) -> Tuple[int, int, int]:
        c = db.get(cid)
        return (
            abs(c.mana - tc.mana),
            abs(c.tier - 3) + len(c.passives) + len(c.actives),
            cid,
        )

    same_type.sort(key=_key)
    return int(same_type[0])


def _replace_card_in_deck(deck: Sequence[int], target_cid: int, replacement_cid: int) -> List[int]:
    """Replaces all occurrences of `target_cid` (1 or 2 copies) with `replacement_cid`."""
    return [replacement_cid if int(x) == int(target_cid) else int(x) for x in deck]


def _eval_deck_matched_pairs(
    db: CardDB,
    frozen_pilot: FrozenMasterPlayerV3,
    deck: List[int],
    field_decks: List[Tuple[str, List[int]]],
    pairs_per_opp: int,
    base_seed: int,
    eng: BattleEngine,
) -> np.ndarray:
    scores: List[float] = []
    for opp_idx, (_, opp_dk) in enumerate(field_decks):
        for p_idx in range(max(1, int(pairs_per_opp))):
            d_seed = deal_seed(base_seed, 8800 + opp_idx * 131, p_idx)
            w_a = play_single_game_v3(eng, deck, opp_dk, frozen_pilot, frozen_pilot, d_seed)
            sc_a = 1.0 if w_a == 0 else (0.5 if w_a < 0 else 0.0)
            w_b = play_single_game_v3(eng, opp_dk, deck, frozen_pilot, frozen_pilot, d_seed)
            sc_b = 1.0 if w_b == 1 else (0.5 if w_b < 0 else 0.0)
            scores.append(0.5 * (sc_a + sc_b))
    return np.asarray(scores, dtype=np.float64)


def _paired_contrast_bootstrap(
    contrasts: np.ndarray,
    boot_b: int = 5000,
    seed: int = 2026,
) -> Dict[str, float]:
    """Computes mean, 95% two-sided CI, and two-sided bootstrap p-value for paired contrasts."""
    n = len(contrasts)
    if n == 0:
        return {"mean": 0.0, "ci95_lo": 0.0, "ci95_hi": 0.0, "p_value": 1.0}
    mean_v = float(contrasts.mean())
    rng = np.random.default_rng(int(seed) & 0xFFFFFFFF)
    idx = rng.integers(0, n, size=(boot_b, n))
    b_means = contrasts[idx].mean(axis=1)
    lo = float(np.quantile(b_means, 0.025))
    hi = float(np.quantile(b_means, 0.975))
    # Centered bootstrap null distribution for calibrated two-sided p-value
    centered = b_means - mean_v
    p_val = float((np.abs(centered) >= abs(mean_v) - 1e-12).mean())
    p_val = max(1.0 / (boot_b + 1.0), min(1.0, p_val))
    return {"mean": mean_v, "ci95_lo": lo, "ci95_hi": hi, "p_value": p_val}


def apply_bh_and_by_fdr(p_values: Sequence[float], alpha: float = 0.05) -> Dict[str, Any]:
    """
    Applies BOTH:
      - Benjamini-Hochberg (BH): exploratory FDR control under independence/PRDS
      - Benjamini-Yekutieli (BY): conservative FDR control valid under ARBITRARY dependence
        (important for overlapping card pairs sharing cards/host decks!), scaling by H_m = sum(1/k).
    """
    m = len(p_values)
    if m == 0:
        return {"m": 0, "alpha": alpha, "harmonic_c_m": 1.0, "q_bh": [], "q_by": [], "pass_bh": [], "pass_by": []}

    c_m = sum(1.0 / k for k in range(1, m + 1))
    order = np.argsort(np.asarray(p_values, dtype=np.float64))
    p_sorted = np.asarray(p_values, dtype=np.float64)[order]

    q_bh_sorted = np.empty(m, dtype=np.float64)
    q_by_sorted = np.empty(m, dtype=np.float64)
    min_bh = 1.0
    min_by = 1.0
    for rank_idx in range(m - 1, -1, -1):
        rank = rank_idx + 1
        val_bh = p_sorted[rank_idx] * m / rank
        val_by = p_sorted[rank_idx] * m * c_m / rank
        min_bh = min(min_bh, val_bh)
        min_by = min(min_by, val_by)
        q_bh_sorted[rank_idx] = min(1.0, min_bh)
        q_by_sorted[rank_idx] = min(1.0, min_by)

    q_bh = np.empty(m, dtype=np.float64)
    q_by = np.empty(m, dtype=np.float64)
    q_bh[order] = q_bh_sorted
    q_by[order] = q_by_sorted

    return {
        "m": m,
        "alpha": alpha,
        "harmonic_c_m": round(c_m, 4),
        "dependence_note": "Overlapping card pairs violate strict independence; BH serves as exploratory screen while BY provides dependence-valid confirmation.",
        "q_bh": [round(float(x), 5) for x in q_bh],
        "q_by": [round(float(x), 5) for x in q_by],
        "pass_bh": [bool(x <= alpha) for x in q_bh],
        "pass_by": [bool(x <= alpha) for x in q_by],
    }


def evaluate_single_card_ablation(
    db: CardDB,
    frozen_pilot: FrozenMasterPlayerV3,
    host_deck: List[int],
    target_cid: int,
    field_decks: List[Tuple[str, List[int]]],
    pairs_per_opp: int = 8,
    base_seed: int = 20261202,
    legal_pool: Optional[Sequence[int]] = None,
    eng: Optional[BattleEngine] = None,
) -> Dict[str, Any]:
    """Measures true causal marginal value of card `target_cid` via matched-seed ablation."""
    if eng is None:
        eng = BattleEngine(db)
    frozen_pilot.verify_integrity()
    host_set = set(int(x) for x in host_deck)
    repl = _pick_neutral_baseline(target_cid, host_set, db, legal_pool=legal_pool)
    ablated_deck = _replace_card_in_deck(host_deck, target_cid, repl)

    s_full = _eval_deck_matched_pairs(db, frozen_pilot, host_deck, field_decks, pairs_per_opp, base_seed, eng)
    s_abl = _eval_deck_matched_pairs(db, frozen_pilot, ablated_deck, field_decks, pairs_per_opp, base_seed, eng)
    diff = s_full - s_abl
    stats = _paired_contrast_bootstrap(diff, seed=base_seed ^ target_cid)
    frozen_pilot.verify_integrity()

    return {
        "card_id": int(target_cid),
        "card_name": db.get(target_cid).name,
        "baseline_id": int(repl),
        "baseline_name": db.get(repl).name,
        "wr_with_pct": round(float(s_full.mean()) * 100.0, 2),
        "wr_without_pct": round(float(s_abl.mean()) * 100.0, 2),
        "ablation_delta_pct": round(stats["mean"] * 100.0, 2),
        "ci95_pct": [round(stats["ci95_lo"] * 100.0, 2), round(stats["ci95_hi"] * 100.0, 2)],
        "p_value": round(stats["p_value"], 5),
    }


def evaluate_pair_synergy_2x2(
    db: CardDB,
    frozen_pilot: FrozenMasterPlayerV3,
    host_deck: List[int],
    card_a: int,
    card_b: int,
    field_decks: List[Tuple[str, List[int]]],
    pairs_per_opp: int = 8,
    base_seed: int = 20261202,
    legal_pool: Optional[Sequence[int]] = None,
    eng: Optional[BattleEngine] = None,
) -> Dict[str, Any]:
    """
    2x2 Factorial Synergy Design under Frozen MasterFighterV3:
      Delta_AB = W_11 - W_10 - W_01 + W_00
    """
    if eng is None:
        eng = BattleEngine(db)
    frozen_pilot.verify_integrity()

    # Ensure host deck contains both A and B (injecting if exploratory pair wasn't already inside)
    d11 = list(host_deck)
    if card_a not in d11:
        # Swap a non-framework card of same type
        for i in range(len(d11) - 1, -1, -1):
            if db.get(d11[i]).type == db.get(card_a).type and d11[i] != card_b:
                d11[i] = int(card_a)
                break
    if card_b not in d11:
        for i in range(len(d11) - 1, -1, -1):
            if db.get(d11[i]).type == db.get(card_b).type and d11[i] != card_a:
                d11[i] = int(card_b)
                break

    used = set(d11)
    base_a = _pick_neutral_baseline(card_a, used, db, legal_pool=legal_pool)
    used.add(base_a)
    base_b = _pick_neutral_baseline(card_b, used, db, legal_pool=legal_pool)

    d10 = _replace_card_in_deck(d11, card_b, base_b)
    d01 = _replace_card_in_deck(d11, card_a, base_a)
    d00 = _replace_card_in_deck(d10, card_a, base_a)

    s11 = _eval_deck_matched_pairs(db, frozen_pilot, d11, field_decks, pairs_per_opp, base_seed, eng)
    s10 = _eval_deck_matched_pairs(db, frozen_pilot, d10, field_decks, pairs_per_opp, base_seed, eng)
    s01 = _eval_deck_matched_pairs(db, frozen_pilot, d01, field_decks, pairs_per_opp, base_seed, eng)
    s00 = _eval_deck_matched_pairs(db, frozen_pilot, d00, field_decks, pairs_per_opp, base_seed, eng)

    interaction = s11 - s10 - s01 + s00
    stats = _paired_contrast_bootstrap(interaction, seed=base_seed ^ (card_a * 1009 + card_b))
    frozen_pilot.verify_integrity()

    return {
        "card_a": int(card_a),
        "card_a_name": db.get(card_a).name,
        "card_b": int(card_b),
        "card_b_name": db.get(card_b).name,
        "w11_pct": round(float(s11.mean()) * 100.0, 2),
        "w10_pct": round(float(s10.mean()) * 100.0, 2),
        "w01_pct": round(float(s01.mean()) * 100.0, 2),
        "w00_pct": round(float(s00.mean()) * 100.0, 2),
        "synergy_delta_pct": round(stats["mean"] * 100.0, 2),
        "ci95_pct": [round(stats["ci95_lo"] * 100.0, 2), round(stats["ci95_hi"] * 100.0, 2)],
        "p_value": round(stats["p_value"], 5),
    }


def select_synergy_candidate_pairs(
    winning_decks: Sequence[Sequence[int]],
    db: CardDB,
    top_cooccur: int = 150,
    exploratory_random: int = 60,
    seed: int = 20261202,
) -> List[Dict[str, Any]]:
    """
    Hybrid Synergy Candidate Discovery:
      1. Top `top_cooccur` co-occurring pairs in winning decks (`source='cooccurrence'`)
      2. Plus `exploratory_random` stratified random pairs across distinct elements/mechanics
         (`source='exploratory'`) so hidden non-obvious combos are never blinded!
    """
    cooccur: Counter = Counter()
    for dk in winning_decks:
        uniq = sorted(set(int(x) for x in dk if db.get(int(x)).type in ("monster", "spell", "covenant", "leader")))
        for a, b in itertools.combinations(uniq, 2):
            cooccur[(a, b)] += 1

    out: List[Dict[str, Any]] = []
    seen: Set[Tuple[int, int]] = set()
    for (a, b), cnt in cooccur.most_common(top_cooccur):
        seen.add((a, b))
        out.append({"card_a": a, "card_b": b, "source": "cooccurrence", "cooccur_count": int(cnt)})

    # Stratified exploratory pairs across elements & card types
    rng = random.Random(seed)
    by_elem: Dict[int, List[int]] = {}
    for cid in db.all_ids:
        c = db.get(cid)
        if c.type in ("monster", "spell"):
            by_elem.setdefault(c.element, []).append(cid)
    elems = sorted(by_elem.keys())
    attempts = 0
    added_exp = 0
    while added_exp < exploratory_random and attempts < exploratory_random * 15:
        attempts += 1
        e1 = rng.choice(elems)
        e2 = rng.choice(elems)
        a = rng.choice(by_elem[e1])
        b = rng.choice(by_elem[e2])
        if a == b:
            continue
        pair = (min(a, b), max(a, b))
        if pair in seen:
            continue
        seen.add(pair)
        out.append({"card_a": pair[0], "card_b": pair[1], "source": "exploratory", "cooccur_count": 0})
        added_exp += 1

    return out


def run_synergy_batch_with_fdr(
    db: CardDB,
    frozen_pilot: FrozenMasterPlayerV3,
    host_deck: List[int],
    candidate_pairs: Sequence[Dict[str, Any]],
    field_decks: List[Tuple[str, List[int]]],
    pairs_per_opp: int = 8,
    base_seed: int = 20261202,
    alpha: float = 0.05,
) -> Dict[str, Any]:
    """Runs 2x2 Synergy tests on all `candidate_pairs` and annotates with BOTH BH and BY FDR."""
    eng = BattleEngine(db)
    rows: List[Dict[str, Any]] = []
    for idx, cand in enumerate(candidate_pairs):
        r = evaluate_pair_synergy_2x2(
            db, frozen_pilot, host_deck,
            int(cand["card_a"]), int(cand["card_b"]),
            field_decks, pairs_per_opp=pairs_per_opp,
            base_seed=base_seed + idx * 1013, eng=eng,
        )
        r["source"] = cand.get("source", "unknown")
        rows.append(r)

    fdr = apply_bh_and_by_fdr([r["p_value"] for r in rows], alpha=alpha)
    for idx, r in enumerate(rows):
        r["q_bh"] = fdr["q_bh"][idx]
        r["q_by"] = fdr["q_by"][idx]
        r["significant_bh"] = fdr["pass_bh"][idx]
        r["significant_by"] = fdr["pass_by"][idx]

    rows.sort(key=lambda r: (-r["synergy_delta_pct"], r["p_value"]))
    return {
        "total_pairs_tested": len(rows),
        "bh_significant_count": sum(1 for r in rows if r["significant_bh"]),
        "by_confirmed_count": sum(1 for r in rows if r["significant_by"]),
        "fdr_meta": {
            "alpha": fdr["alpha"],
            "harmonic_c_m": fdr["harmonic_c_m"],
            "dependence_note": fdr["dependence_note"],
        },
        "results": rows,
    }
