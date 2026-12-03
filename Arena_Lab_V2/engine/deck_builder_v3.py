# -*- coding: utf-8 -*-
"""
Arena Lab V3 — Phase 3 (P3) Constrained & Free Deck Builder (`engine/deck_builder_v3.py`).

Key Anti-Oscillation & Design Principles:
  1. Strictly Frozen Pilot: evaluates ALL decks using the EXACT SAME Frozen MasterFighterV3
     on BOTH sides — zero neural combat skill drift!
  2. Full-Field Evaluation + Hall of Fame: every candidate swap is tested against a diverse
     fixed field (Canonical decks + Frozen current-generation opponents + Hall of Fame archive),
     preventing Rock-Paper-Scissors single-opponent chasing.
  3. Balanced Fitness Objective:
       fitness = 0.75 * mean_wr + 0.25 * worst_matchup_wr
     Penalizes brittle counter-decks and rewards genuinely well-rounded 40-card decks.
  4. Paired-Difference Bootstrap Acceptance Gate:
     Only accepts a deck mutation when paired difference `d_i = s_cand_i - s_curr_i` shows
     statistically valid gain (`mean_delta > min_delta` and 1-sided bootstrap lower bound > 0),
     automatically converging to a stable `SETTLED` deck.
"""

from __future__ import annotations

from collections import Counter
import json
import math
import os
import random
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

import numpy as np

from .battle_engine import BattleEngine
from .benchmark_ruler import deal_seed
from .card_model import DECK_SIZE, MAX_COPIES, CardDB, CardDef, get_card_db
from .deck_sampler_v3 import load_holdout_20_ids, paired_bootstrap_stats, play_single_game_v3
from .master_fighter_v3 import FrozenMasterPlayerV3
from .roster_40 import ModelSpec, build_legal_card_mask, compute_style_score


def validate_deck_40(
    deck_ids: Sequence[int],
    spec: ModelSpec,
    db: CardDB,
    forbidden_ids: Optional[Set[int]] = None,
    free_excluded_ids: Optional[Set[int]] = None,
) -> Tuple[bool, str]:
    """Strictly validates 40-card length, max-2-copies rule, roster legality mask, and forbidden IDs."""
    if len(deck_ids) != DECK_SIZE:
        return False, f"Deck length {len(deck_ids)} != {DECK_SIZE}"
    cnts = Counter(int(x) for x in deck_ids)
    for cid, c in cnts.items():
        if c > MAX_COPIES:
            return False, f"Card #{cid} has {c} copies (> {MAX_COPIES})"
    if forbidden_ids:
        leaked = set(cnts.keys()) & forbidden_ids
        if leaked:
            return False, f"Forbidden cards present: {sorted(leaked)}"
    mask = build_legal_card_mask(spec, db, free_excluded_ids=free_excluded_ids)
    id_to_pos = {cid: idx for idx, cid in enumerate(db.all_ids)}
    for cid in cnts:
        if cid not in id_to_pos or not mask[id_to_pos[cid]]:
            return False, f"Card #{cid} violates roster spec '{spec.model_id}'"
    return True, "OK"


def build_initial_legal_deck(
    spec: ModelSpec,
    db: CardDB,
    rng: random.Random,
    forbidden_ids: Optional[Set[int]] = None,
    free_excluded_ids: Optional[Set[int]] = None,
) -> List[int]:
    """Constructs a strong, mana-balanced initial 40-card legal deck for any of the 42 roster specs."""
    mask = build_legal_card_mask(spec, db, free_excluded_ids=free_excluded_ids)
    id_to_pos = {cid: idx for idx, cid in enumerate(db.all_ids)}
    forb = forbidden_ids or set()
    legal_ids = [cid for cid in db.all_ids if mask[id_to_pos[cid]] and cid not in forb]

    envs = [c for c in legal_ids if db.get(c).type == "environment"]
    leaders = [c for c in legal_ids if db.get(c).type == "leader"]
    covs = [c for c in legal_ids if db.get(c).type == "covenant"]
    spells = [c for c in legal_ids if db.get(c).type == "spell"]
    barriers = [c for c in legal_ids if db.get(c).type == "monster" and db.get(c).is_barrier]
    combat = [c for c in legal_ids if db.get(c).type == "monster" and not db.get(c).is_barrier]

    for lst in (envs, leaders, covs, spells, barriers, combat):
        rng.shuffle(lst)

    deck: List[int] = []
    counts: Dict[int, int] = {}

    def add(cid: int, n: int = 1) -> None:
        for _ in range(n):
            if len(deck) >= DECK_SIZE or counts.get(cid, 0) >= MAX_COPIES:
                return
            counts[cid] = counts.get(cid, 0) + 1
            deck.append(int(cid))

    if leaders:
        add(leaders[0], 1)
    if covs:
        add(covs[0], 1)
    for e in envs[:2]:
        add(e, 1)

    for sp in spells[:5]:
        add(sp, 2)
    for br in barriers[:2]:
        add(br, 2)

    # Mana-curve balanced combat monsters (low 1..2, mid 3..4, high 5..7)
    low = [c for c in combat if db.get(c).mana <= 2]
    mid = [c for c in combat if 3 <= db.get(c).mana <= 4]
    hi = [c for c in combat if db.get(c).mana >= 5]
    buckets = [low, mid, mid, hi]
    idx = 0
    guard = 0
    while len(deck) < DECK_SIZE and guard < 400:
        guard += 1
        bk = buckets[idx % len(buckets)]
        idx += 1
        if bk:
            cid = bk.pop(0)
            add(cid, min(2, DECK_SIZE - len(deck)))

    # Fallback fill from all legal cards
    for cid in legal_ids:
        if len(deck) >= DECK_SIZE:
            break
        add(cid, min(MAX_COPIES - counts.get(cid, 0), DECK_SIZE - len(deck)))

    return deck


def _game_objective_score(
    spec: Optional[ModelSpec], win_score: float, style_score: float
) -> float:
    """
    Pure behavioral outcome objective (ZERO card forcing!):
      - Environment / Tribe / Free: 100% pure Win Rate (`win_score`).
      - Blitz: win-only speed reward (`compute_style_score` is strictly 0.0 on loss).
      - Playstyle / Anomaly: winning is ALWAYS dominant (+0.72), plus behavioral execution
        from live battle telemetry (+0.28 on win, +0.08 on loss so losing never beats winning).
    """
    if spec is None or spec.category not in ("Playstyle", "Anomaly", "Blitz"):
        return win_score
    if spec.category == "Blitz":
        return 0.72 * win_score + 0.28 * style_score
    style_w = 0.28 if win_score >= 0.99 else (0.14 if win_score >= 0.49 else 0.08)
    return 0.72 * win_score + style_w * style_score


def evaluate_deck_vs_field(
    db: CardDB,
    frozen_pilot: FrozenMasterPlayerV3,
    tested_deck: List[int],
    field_decks: List[Tuple[str, List[int]]],
    pairs_per_opponent: int,
    base_seed: int,
    eng: Optional[BattleEngine] = None,
    spec: Optional[ModelSpec] = None,
) -> Dict[str, Any]:
    """
    Evaluates `tested_deck` piloted by the SAME Frozen MasterFighterV3 on BOTH sides
    against every opponent deck in `field_decks` using exact duplicate-bridge paired deals.

    Returns:
      - mean_wr           : 100% pure true mean win rate across the field (never skewed!)
      - worst_matchup_wr  : 100% pure true minimum win rate across individual field opponents
      - style_mastery     : mean behavioral execution score [0..1] from live battle telemetry
      - fitness           : 0.75 * mean_obj + 0.25 * worst_obj (equals pure WR for Env/Tribe/Free,
                            and pure WR + live behavioral execution for Playstyle/Anomaly/Blitz)
      - pair_scores       : flat list of paired objective scores (for paired-difference bootstrap!)
      - per_opponent      : dict[opp_name -> true wr %]
    """
    if eng is None:
        eng = BattleEngine(db)
    all_wr_scores: List[float] = []
    all_obj_scores: List[float] = []
    all_style_scores: List[float] = []
    per_opp_wr: Dict[str, float] = {}
    per_opp_obj: Dict[str, float] = {}

    # Per-card live telemetry for Smart Weak-Card Eviction (70% targeted / 30% legal exploration)
    card_drawn: Dict[int, int] = {}
    card_played: Dict[int, int] = {}
    card_obj_sum: Dict[int, float] = {}

    def _accum_card_telemetry(res_obj: Any, side_idx: int, game_obj: float) -> None:
        t = res_obj.telemetry[side_idx]
        drawn_set = set(int(c) for c in t.cards_drawn_ids if int(c) > 0)
        played_set = set(int(c) for c in t.cards_played_ids if int(c) > 0)
        for cid in drawn_set:
            card_drawn[cid] = card_drawn.get(cid, 0) + 1
            card_obj_sum[cid] = card_obj_sum.get(cid, 0.0) + game_obj
        for cid in played_set:
            card_played[cid] = card_played.get(cid, 0) + 1
            if cid not in drawn_set:
                card_drawn[cid] = card_drawn.get(cid, 0) + 1
                card_obj_sum[cid] = card_obj_sum.get(cid, 0.0) + game_obj

    for opp_idx, (opp_name, opp_deck) in enumerate(field_decks):
        opp_wr: List[float] = []
        opp_obj: List[float] = []
        for p_idx in range(max(1, int(pairs_per_opponent))):
            d_seed = deal_seed(base_seed, 5000 + opp_idx * 97, p_idx)
            # Seat 0: tested_deck vs opp_deck
            w_a = play_single_game_v3(eng, tested_deck, opp_deck, frozen_pilot, frozen_pilot, d_seed)
            res_a = eng.get_result()
            sc_a = 1.0 if w_a == 0 else (0.5 if w_a < 0 else 0.0)
            st_a = compute_style_score(spec, res_a, 0) if spec is not None else 0.0
            ob_a = _game_objective_score(spec, sc_a, st_a)
            _accum_card_telemetry(res_a, 0, ob_a)

            # Seat 1: opp_deck vs tested_deck (EXACT SAME deal_seed!)
            w_b = play_single_game_v3(eng, opp_deck, tested_deck, frozen_pilot, frozen_pilot, d_seed)
            res_b = eng.get_result()
            sc_b = 1.0 if w_b == 1 else (0.5 if w_b < 0 else 0.0)
            st_b = compute_style_score(spec, res_b, 1) if spec is not None else 0.0
            ob_b = _game_objective_score(spec, sc_b, st_b)
            _accum_card_telemetry(res_b, 1, ob_b)

            ps_wr = 0.5 * (sc_a + sc_b)
            ps_obj = 0.5 * (ob_a + ob_b)
            opp_wr.append(ps_wr)
            opp_obj.append(ps_obj)
            all_wr_scores.append(ps_wr)
            all_obj_scores.append(ps_obj)
            all_style_scores.append(0.5 * (st_a + st_b))
        per_opp_wr[opp_name] = float(np.mean(opp_wr))
        per_opp_obj[opp_name] = float(np.mean(opp_obj))

    # Empirical-Bayes smoothed per-card performance score [0..1] (penalizes drawn-but-bricked cards)
    card_perf: Dict[int, float] = {}
    for cid in set(int(x) for x in tested_deck):
        dr = card_drawn.get(cid, 0)
        pl = card_played.get(cid, 0)
        drawn_perf = (card_obj_sum.get(cid, 0.0) + 2.0 * 0.50) / (dr + 2.0)
        play_ratio = (pl + 1.0) / (dr + 2.0)
        card_perf[cid] = round(0.75 * drawn_perf + 0.25 * play_ratio, 4)

    mean_wr = float(np.mean(all_wr_scores)) if all_wr_scores else 0.5
    worst_wr = min(per_opp_wr.values()) if per_opp_wr else 0.5
    mean_obj = float(np.mean(all_obj_scores)) if all_obj_scores else 0.5
    worst_obj = min(per_opp_obj.values()) if per_opp_obj else 0.5
    style_mean = float(np.mean(all_style_scores)) if all_style_scores else 0.0
    fitness = 0.75 * mean_obj + 0.25 * worst_obj
    boot = paired_bootstrap_stats(all_wr_scores, boot_b=2000, seed=base_seed ^ 7711)
    return {
        "mean_wr": mean_wr,
        "mean_wr_pct": round(mean_wr * 100.0, 2),
        "worst_matchup_wr": worst_wr,
        "worst_matchup_pct": round(worst_wr * 100.0, 2),
        "style_mastery": style_mean,
        "style_mastery_pct": round(style_mean * 100.0, 2),
        "fitness": fitness,
        "fitness_pct": round(fitness * 100.0, 2),
        "ci95_1s_lo_pct": boot["ci95_1s_lo_pct"],
        "ci95_2s_pct": [boot["ci95_2s_lo_pct"], boot["ci95_2s_hi_pct"]],
        "pair_scores": all_obj_scores,
        "pair_wr_scores": all_wr_scores,
        "per_opponent": {k: round(v * 100.0, 2) for k, v in per_opp_wr.items()},
        "card_perf": card_perf,
    }


def paired_difference_accept(
    cand_scores: Sequence[float],
    base_scores: Sequence[float],
    cand_fitness: float,
    base_fitness: float,
    min_fitness_delta: float = 0.005,
    require_ci_positive: bool = True,
    boot_b: int = 3000,
    seed: int = 2026,
) -> Tuple[bool, Dict[str, Any]]:
    """
    Tests whether `candidate_deck` genuinely improves over `incumbent_deck` on the EXACT
    same paired deals against the same field (`d_i = s_cand_i - s_base_i`).
    """
    c_arr = np.asarray(cand_scores, dtype=np.float64)
    b_arr = np.asarray(base_scores, dtype=np.float64)
    diff = c_arr - b_arr
    n = len(diff)
    mean_d = float(diff.mean()) if n > 0 else 0.0
    fit_delta = float(cand_fitness - base_fitness)

    rng = np.random.default_rng(int(seed) & 0xFFFFFFFF)
    idx = rng.integers(0, max(1, n), size=(boot_b, max(1, n)))
    b_means = diff[idx].mean(axis=1) if n > 0 else np.zeros(boot_b)
    q05 = float(np.quantile(b_means, 0.05))
    q025 = float(np.quantile(b_means, 0.025))
    q975 = float(np.quantile(b_means, 0.975))

    accepted = (fit_delta >= min_fitness_delta) and ((q05 > 0.0) if require_ci_positive else (mean_d > 0.0))
    return accepted, {
        "accepted": accepted,
        "fitness_delta_pct": round(fit_delta * 100.0, 2),
        "wr_delta_pct": round(mean_d * 100.0, 2),
        "delta_1s_95lb_pct": round(q05 * 100.0, 2),
        "delta_2s_95ci_pct": [round(q025 * 100.0, 2), round(q975 * 100.0, 2)],
    }


class DeckBuilderV3:
    """
    Evolves a single Roster-42 model's 40-card deck against a Frozen Full Meta Field
    while strictly respecting its constraints and converging to a `SETTLED` deck.
    """

    def __init__(
        self,
        spec: ModelSpec,
        db: Optional[CardDB] = None,
        initial_deck: Optional[List[int]] = None,
        exclude_holdout: bool = False,
        free_excluded_ids: Optional[Set[int]] = None,
        seed: int = 20261202,
    ) -> None:
        self.spec = spec
        self.db = db if db is not None else get_card_db()
        self.rng = random.Random(seed)
        self.forbidden_ids: Set[int] = load_holdout_20_ids() if exclude_holdout else set()
        self.free_excluded_ids: Set[int] = set(free_excluded_ids) if free_excluded_ids else set()
        self.legal_pool: List[int] = []
        self.legal_by_type: Dict[str, List[int]] = {}
        self._rebuild_legal_pool()

        if initial_deck is not None:
            ok, _ = validate_deck_40(initial_deck, spec, self.db, self.forbidden_ids, self.free_excluded_ids)
            self.deck: List[int] = (
                list(initial_deck)
                if ok
                else build_initial_legal_deck(spec, self.db, self.rng, self.forbidden_ids, self.free_excluded_ids)
            )
        else:
            self.deck = build_initial_legal_deck(spec, self.db, self.rng, self.forbidden_ids, self.free_excluded_ids)

        self.stale_rounds: int = 0
        self.settled: bool = False
        self.history: List[Dict[str, Any]] = []
        self.card_perf_scores: Dict[int, float] = {}  # EMA empirical performance per card ID in deck

    def _rebuild_legal_pool(self) -> None:
        mask = build_legal_card_mask(self.spec, self.db, free_excluded_ids=self.free_excluded_ids)
        id_to_pos = {cid: idx for idx, cid in enumerate(self.db.all_ids)}
        self.legal_pool = [
            cid for cid in self.db.all_ids if mask[id_to_pos[cid]] and cid not in self.forbidden_ids
        ]
        self.legal_by_type = {}
        for cid in self.legal_pool:
            self.legal_by_type.setdefault(self.db.get(cid).type, []).append(cid)

    def set_free_excluded_ids(self, excluded_ids: Set[int]) -> None:
        """Dynamically updates mutually disjoint card exclusions for Free-10 models."""
        self.free_excluded_ids = set(excluded_ids)
        self._rebuild_legal_pool()
        ok, _ = validate_deck_40(self.deck, self.spec, self.db, self.forbidden_ids, self.free_excluded_ids)
        if not ok:
            # Repair only the colliding slots while keeping every valid card intact
            cnts = Counter(self.deck)
            legal_set = set(self.legal_pool)
            repaired = list(self.deck)
            for i, cid in enumerate(repaired):
                if cid not in legal_set:
                    ctype = self.db.get(cid).type
                    pool = self.legal_by_type.get(ctype, self.legal_pool)
                    cands = [x for x in pool if cnts.get(x, 0) < MAX_COPIES]
                    if not cands:
                        cands = [x for x in self.legal_pool if cnts.get(x, 0) < MAX_COPIES]
                    pick = self.rng.choice(cands)
                    cnts[cid] -= 1
                    cnts[pick] = cnts.get(pick, 0) + 1
                    repaired[i] = pick
            self.deck = repaired

    def _pick_drop_index(self, cand: List[int], smart_evict_prob: float = 0.70) -> int:
        """
        Smart Weak-Card Eviction:
          - 70% of mutations target lower-performing / bricked cards (weighted by `(1 - perf)^2.5`).
          - 30% of mutations explore uniformly across all 40 slots (strictly within the model's legal pool).
        """
        if self.card_perf_scores and self.rng.random() < smart_evict_prob:
            weights = [
                max(0.04, 1.0 - float(self.card_perf_scores.get(cid, 0.50))) ** 2.5
                for cid in cand
            ]
            return self.rng.choices(range(len(cand)), weights=weights, k=1)[0]
        return self.rng.randrange(len(cand))

    def _update_card_perf(self, perf_map: Optional[Dict[int, float]]) -> None:
        if not perf_map:
            return
        for cid, val in perf_map.items():
            prev = self.card_perf_scores.get(cid)
            self.card_perf_scores[cid] = float(val) if prev is None else (0.55 * float(val) + 0.45 * prev)

    def propose_mutation(self, num_swaps: int = 2, smart_evict_prob: float = 0.70) -> List[int]:
        """
        Proposes a strictly legal 40-card neighbor deck by mutating `num_swaps` card slots:
          - 70% Smart Weak-Card Eviction targeting weakest/bricked cards in the current deck.
          - 30% Uniform Free Exploration across all 40 slots.
          - 100% of replacement candidates strictly obey this model's legal pool (Element / Tribe / Free-10 / Open Playstyle).
        """
        cand = list(self.deck)
        cnts = Counter(cand)

        for _ in range(max(1, num_swaps)):
            drop_idx = self._pick_drop_index(cand, smart_evict_prob=smart_evict_prob)
            drop_cid = cand[drop_idx]
            drop_card: CardDef = self.db.get(drop_cid)

            # 75% same-type replacement (keeps mana/spell/leader structure coherent), 25% cross-type non-framework
            if self.rng.random() < 0.75 or drop_card.type in ("leader", "covenant", "environment"):
                pool = self.legal_by_type.get(drop_card.type, self.legal_pool)
            else:
                pool = self.legal_by_type.get("monster", []) + self.legal_by_type.get("spell", [])
                if not pool:
                    pool = self.legal_pool

            # Filter to cards that won't exceed MAX_COPIES and aren't identical to drop_cid
            eligible = [
                cid for cid in pool
                if cid != drop_cid and cnts.get(cid, 0) < MAX_COPIES
            ]
            if not eligible:
                continue

            # Prefer mana-neighbor cards 60% of the time for smooth curve exploration
            if drop_card.type in ("monster", "spell") and self.rng.random() < 0.60:
                near = [cid for cid in eligible if abs(self.db.get(cid).mana - drop_card.mana) <= 1]
                if near:
                    eligible = near

            add_cid = self.rng.choice(eligible)
            cnts[drop_cid] -= 1
            if cnts[drop_cid] <= 0:
                del cnts[drop_cid]
            cnts[add_cid] = cnts.get(add_cid, 0) + 1
            cand[drop_idx] = add_cid

        ok, msg = validate_deck_40(cand, self.spec, self.db, self.forbidden_ids, self.free_excluded_ids)
        if not ok:
            raise RuntimeError(f"Mutation produced illegal deck for {self.spec.model_id}: {msg}")
        return cand

    def evolve_one_round(
        self,
        frozen_pilot: FrozenMasterPlayerV3,
        field_decks: List[Tuple[str, List[int]]],
        num_candidates: int = 3,
        pairs_per_opponent: int = 4,
        base_seed: int = 20261202,
        min_fitness_delta: float = 0.005,
        require_ci_positive: bool = True,
        patience_to_settle: int = 4,
        eng: Optional[BattleEngine] = None,
    ) -> Dict[str, Any]:
        """Evaluates incumbent + `num_candidates` mutations on matched paired seeds vs the Full Field."""
        if eng is None:
            eng = BattleEngine(self.db)
        base_eval = evaluate_deck_vs_field(
            self.db, frozen_pilot, self.deck, field_decks, pairs_per_opponent, base_seed, eng=eng, spec=self.spec
        )
        self._update_card_perf(base_eval.get("card_perf"))

        best_cand = None
        best_eval = None
        best_decision = None

        for ci in range(max(1, num_candidates)):
            n_swaps = 1 if (ci == 0) else self.rng.choice([1, 2, 3])
            cand_deck = self.propose_mutation(num_swaps=n_swaps, smart_evict_prob=0.70)
            c_eval = evaluate_deck_vs_field(
                self.db, frozen_pilot, cand_deck, field_decks, pairs_per_opponent, base_seed, eng=eng, spec=self.spec
            )
            acc, dec = paired_difference_accept(
                c_eval["pair_scores"],
                base_eval["pair_scores"],
                c_eval["fitness"],
                base_eval["fitness"],
                min_fitness_delta=min_fitness_delta,
                require_ci_positive=require_ci_positive,
                seed=base_seed + ci * 31,
            )
            if acc and (best_eval is None or c_eval["fitness"] > best_eval["fitness"]):
                best_cand = cand_deck
                best_eval = c_eval
                best_decision = dec

        if best_cand is not None and best_eval is not None and best_decision is not None:
            self.deck = best_cand
            self.stale_rounds = 0
            self.settled = False
            final_eval = best_eval
            self._update_card_perf(best_eval.get("card_perf"))
            accepted = True
        else:
            self.stale_rounds += 1
            if self.stale_rounds >= patience_to_settle:
                self.settled = True
            final_eval = base_eval
            accepted = False
            best_decision = {"accepted": False, "fitness_delta_pct": 0.0, "wr_delta_pct": 0.0}

        rec = {
            "model_id": self.spec.model_id,
            "accepted": accepted,
            "settled": self.settled,
            "stale_rounds": self.stale_rounds,
            "mean_wr_pct": final_eval["mean_wr_pct"],
            "worst_matchup_pct": final_eval["worst_matchup_pct"],
            "style_mastery_pct": final_eval["style_mastery_pct"],
            "fitness_pct": final_eval["fitness_pct"],
            "ci95_2s_pct": final_eval["ci95_2s_pct"],
            "decision": best_decision,
        }
        self.history.append(rec)
        return rec
