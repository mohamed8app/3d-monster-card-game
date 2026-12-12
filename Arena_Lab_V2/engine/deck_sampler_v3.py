# -*- coding: utf-8 -*-
"""
Arena Lab V3 — Coverage-Balanced Deck Sampler, 123-Action Fixed Rulers,
Paired-Bootstrap Statistical Evaluator, and 6-Stage Card Mastery Funnel
(`engine/deck_sampler_v3.py`).
"""

from __future__ import annotations

import copy
import json
import math
import os
import random
from typing import Any, Callable, Dict, List, Optional, Sequence, Set, Tuple

import numpy as np

from .battle_engine import (
    ACTION_DIM_V3,
    AETHER_DRAW_ACTION_V3,
    BattleEngine,
    get_active_target_side,
)
from .benchmark_ruler import (
    deal_seed,
    ensure_canonical_decks,
    evaluate_board_position,
    opponent_rng,
)
from .card_model import BOARD_SLOTS, DECK_SIZE, MAX_COPIES, CardDB, CardDef, get_card_db
from .roster_40 import ROSTER_40, build_legal_card_mask

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
HOLDOUT_20_PATH = os.path.join(ROOT_DIR, "benchmarks", "holdout_cards_20.json")
RANDOM_200_PATH = os.path.join(ROOT_DIR, "benchmarks", "random_200_decks.json")


def load_holdout_20_ids(path: str = HOLDOUT_20_PATH) -> Set[int]:
    """Loads the immutable 20-card stratified holdout IDs excluded from all training."""
    if not os.path.isfile(path):
        return set()
    try:
        raw = json.load(open(path, "r", encoding="utf-8"))
        return {int(x) for x in raw.get("card_ids", [])}
    except Exception:
        return set()


# ======================================================================
# 1. Exact Paired-Bootstrap Statistics (One-Sided & Two-Sided 95% CI)
# ======================================================================
def paired_bootstrap_stats(
    pair_scores: Sequence[float],
    boot_b: int = 10000,
    seed: int = 20261202,
) -> Dict[str, Any]:
    """
    Computes exact pair-level bootstrap statistics on duplicate-bridge pair scores
    `s_i in {0.0, 0.25, 0.5, 0.75, 1.0}`:
      - mean_wr      : empirical win rate in [0, 1]
      - ci95_1s_lo   : One-sided 95% lower bound (q_0.05, exact alpha=0.05)
      - ci95_2s_lo/hi: Two-sided 95% CI ([q_0.025, q_0.975])
      - var_pair, sd_pair, se_mean, vr (Variance Ratio vs independent p(1-p)/2)
    """
    arr = np.asarray(pair_scores, dtype=np.float64)
    n = len(arr)
    if n == 0:
        return {
            "pairs": 0, "games": 0, "mean_wr": 0.5,
            "ci95_1s_lo": 0.0, "ci95_2s_lo": 0.0, "ci95_2s_hi": 1.0,
            "var_pair": 0.0, "sd_pair": 0.0, "se_mean": 0.0, "vr": 1.0, "dist": {},
        }

    mean_wr = float(arr.mean())
    var_pair = float(np.var(arr, ddof=1)) if n > 1 else 0.0
    sd_pair = math.sqrt(max(0.0, var_pair))
    se_mean = sd_pair / math.sqrt(n)
    indep_var = mean_wr * (1.0 - mean_wr) / 2.0
    vr = (var_pair / indep_var) if indep_var > 1e-12 else 0.0

    rng = np.random.default_rng(int(seed) & 0xFFFFFFFF)
    # Chunked resampling keeps peak RAM tiny even for boot_b=10,000 and n=500
    b_means = np.empty(boot_b, dtype=np.float64)
    chunk = 2000
    for start in range(0, boot_b, chunk):
        sz = min(chunk, boot_b - start)
        idx = rng.integers(0, n, size=(sz, n))
        b_means[start : start + sz] = arr[idx].mean(axis=1)

    q05 = float(np.quantile(b_means, 0.05))
    q025 = float(np.quantile(b_means, 0.025))
    q975 = float(np.quantile(b_means, 0.975))
    vals, cnts = np.unique(arr, return_counts=True)
    dist = {f"{float(v):.2f}": int(c) for v, c in zip(vals, cnts)}

    return {
        "pairs": n,
        "games": 2 * n,
        "mean_wr": mean_wr,
        "wr_pct": round(mean_wr * 100.0, 2),
        "ci95_1s_lo": q05,
        "ci95_1s_lo_pct": round(q05 * 100.0, 2),
        "ci95_2s_lo": q025,
        "ci95_2s_hi": q975,
        "ci95_2s_lo_pct": round(q025 * 100.0, 2),
        "ci95_2s_hi_pct": round(q975 * 100.0, 2),
        "var_pair": round(var_pair, 5),
        "sd_pair": round(sd_pair, 4),
        "se_mean_pct": round(se_mean * 100.0, 2),
        "vr": round(vr, 3),
        "dist": dist,
    }


# ======================================================================
# 2. V3 123-Action Fixed Rulers (Random, SmartHeuristic, OnePly, V2 Adapter)
# ======================================================================
class RandomLegalPlayerV3:
    """Tier 0 Fixed Ruler in 123-action space."""

    def __init__(self, rng: Optional[random.Random] = None) -> None:
        self.rng = rng if rng is not None else random.Random(0)

    def select_action_v3(self, eng: BattleEngine, side: int, legal_mask_v3: np.ndarray) -> int:
        leg = np.flatnonzero(legal_mask_v3)
        if len(leg) == 0:
            return 0
        if len(leg) == 1:
            return int(leg[0])
        return int(self.rng.choice(leg))


class SmartHeuristicPlayerV3:
    """Tier 1 Deterministic Fixed Ruler in 123-action space (explicit active skill targeting)."""

    def __init__(self, db: CardDB, rng: Optional[random.Random] = None, deterministic: bool = True) -> None:
        self.db = db
        self.rng = rng if rng is not None else random.Random(0)
        self.deterministic = bool(deterministic)

    def select_action_v3(self, eng: BattleEngine, side: int, legal_mask_v3: np.ndarray) -> int:
        legal_ids = np.flatnonzero(legal_mask_v3)
        if len(legal_ids) <= 1:
            return int(legal_ids[0]) if len(legal_ids) == 1 else 0
        p = eng.players[side]
        opp = eng.players[1 - side]
        best_act = int(legal_ids[0])
        best_score = -1e9
        for act in legal_ids:
            act_i = int(act)
            sc = self._score_action(eng, p, opp, side, act_i)
            if not self.deterministic:
                sc += self.rng.uniform(-0.15, 0.15)
            if sc > best_score:
                best_score = sc
                best_act = act_i
        return best_act

    def _score_action(self, eng: BattleEngine, p: Any, opp: Any, side: int, act: int) -> float:
        if act == 0:
            return 2.5
        if 1 <= act <= 7:
            h_idx = act - 1
            if h_idx >= len(p.hand):
                return -10.0
            card: CardDef = self.db.get(p.hand[h_idx].card_id)
            if p.max_mana <= 7 and len(p.hand) >= 4:
                return 10.5 + min(4.0, card.mana * 0.4)
            return 3.5 if len(p.hand) >= 6 else -2.0
        if 8 <= act <= 49:
            rel = act - 8
            h_idx = rel // 6
            slot = rel % 6
            if h_idx >= len(p.hand):
                return -10.0
            card = self.db.get(p.hand[h_idx].card_id)
            if card.type == "environment":
                return 16.5 if eng.env_id != card.env_id else -2.0
            if card.type == "leader":
                return 16.0 if not p.leader_active else 2.0
            if card.type == "covenant":
                return 11.5 if not p.covenant_active else 1.0
            if card.type == "monster":
                stat_val = card.atk * 1.45 + card.deff * 0.45 + len(card.actives) * 4.0
                opp_here = opp.board[slot]
                if card.is_barrier:
                    lane_bonus = 6.5 if opp_here is not None else 0.5
                else:
                    lane_bonus = 2.5 if opp_here is None else (3.5 if card.atk >= opp_here.deff else 1.5)
                return 14.0 + stat_val * 0.25 + lane_bonus
            if card.type == "spell":
                opp_here = opp.board[slot]
                tgt_bonus = (opp_here.atk * 0.15 + opp_here.deff * 0.05) if opp_here is not None else 0.0
                return 12.5 + (4.5 if opp.board_count() >= 2 else 1.2) + tgt_bonus
            return 10.0
        if 50 <= act < AETHER_DRAW_ACTION_V3:
            rel = act - 50
            sk_flat = rel // 6
            t_slot = rel % 6
            c_slot = sk_flat // 2
            k = sk_flat % 2
            u = p.board[c_slot]
            if u is None or k >= len(u.actives):
                return -10.0
            ak = str(u.actives[k].get("kind", ""))
            if ak in ("arm_stance_a", "arm_stance_b"):
                # Arm an unarmed Hidden-Stance unit eagerly; NEVER blindly burn 1 Mana re-flipping an armed one!
                return 14.0 if u.hidden_stance_mode == 0 else 1.5
            t_side = get_active_target_side(ak)
            bonus = 0.0
            if t_side == "enemy" and opp.board[t_slot] is not None:
                eu = opp.board[t_slot]
                bonus = (eng._effective_atk(1 - side, eu) * 0.2 + eu.deff * 0.05 + len(eu.actives) * 0.8)
            elif t_side == "ally" and p.board[t_slot] is not None:
                au = p.board[t_slot]
                if ak in ("sac_ally_aether", "sac_ally_draw2"):
                    bonus = -0.15 * (au.atk + au.deff)  # prefer sacrificing weakest ally
                else:
                    bonus = 0.12 * (au.atk + au.deff)
            return 14.5 + bonus
        if act == AETHER_DRAW_ACTION_V3:
            return 9.5 if (len(p.hand) <= 3 and (p.mana + p.temp_mana) >= 4) else 1.5
        return 3.0


class OnePlyTacticalPlayerV3:
    """
    Tier 2 Deterministic 1-Ply Fixed Ruler natively operating in the V3 123-action space.
    Clones BattleEngine, evaluates top legal candidates + combat outcome with neutral RNG.
    """

    def __init__(self, db: CardDB, max_candidates: int = 24) -> None:
        self.db = db
        self.max_candidates = max(6, int(max_candidates))
        self._pre_scorer = SmartHeuristicPlayerV3(db, deterministic=True)

    def _select_candidates(self, eng: BattleEngine, side: int, legal_ids: np.ndarray) -> List[int]:
        if len(legal_ids) <= self.max_candidates:
            return [int(a) for a in legal_ids]
        p = eng.players[side]
        opp = eng.players[1 - side]
        scored = [(self._pre_scorer._score_action(eng, p, opp, side, int(a)), int(a)) for a in legal_ids]
        must_keep: List[int] = [0]
        if AETHER_DRAW_ACTION_V3 in legal_ids:
            must_keep.append(AETHER_DRAW_ACTION_V3)
        sac_cands = [t for t in scored if 1 <= t[1] <= 7]
        if sac_cands:
            must_keep.append(max(sac_cands)[1])
        scored.sort(key=lambda t: (-t[0], t[1]))
        room = max(1, self.max_candidates - len(must_keep))
        out = list(must_keep) + [a for _, a in scored[:room]]
        return sorted(set(out))

    def select_action_v3(self, eng: BattleEngine, side: int, legal_mask_v3: np.ndarray) -> int:
        legal_ids = np.flatnonzero(legal_mask_v3)
        if len(legal_ids) <= 1:
            return int(legal_ids[0]) if len(legal_ids) == 1 else 0
        candidates = self._select_candidates(eng, side, legal_ids)
        base_neutral_seed = 7919 + eng.turn * 131 + eng.actions_this_turn * 17 + side * 7
        best_act = candidates[0]
        best_val = -1e12

        for act in candidates:
            # Check if `act` is a 1-mana re-switch on an ALREADY-ARMED Hidden-Stance unit
            is_armed_stance_flip = False
            if 50 <= act < AETHER_DRAW_ACTION_V3:
                _rel = act - 50
                _sl = (_rel // 6) // 2
                _k = (_rel // 6) % 2
                _u = eng.players[side].board[_sl]
                if _u is not None and _k < len(_u.actives):
                    _ak = str(_u.actives[_k].get("kind", ""))
                    if _ak in ("arm_stance_a", "arm_stance_b") and _u.hidden_stance_mode in (1, 2):
                        is_armed_stance_flip = True

            sim = copy.deepcopy(eng, {id(eng.db): eng.db})
            # Common Random Numbers across all candidates removes RNG-seed bias between Pass & zero-gain flips!
            sim.rng.seed(base_neutral_seed)
            sim.step_v3(act)
            if sim.done or act == 0:
                val = evaluate_board_position(sim, side)
            elif is_armed_stance_flip:
                # Never grant fake continuation bonus to a paid stance flip over passing (act==0)!
                sim.step_v3(0)
                val = evaluate_board_position(sim, side) - 2.5
            else:
                p_after = sim.players[side]
                raw_rem = p_after.mana + p_after.temp_mana
                rem_bonus = min(8, raw_rem) * 2.2 + max(0, raw_rem - 8) * 1.2
                has_followup = 1.0 if (raw_rem >= 1 and len(p_after.hand) > 0) else 0.0
                sim.step_v3(0)
                val = evaluate_board_position(sim, side) + rem_bonus + has_followup * 4.0
            if val > best_val:
                best_val = val
                best_act = act
        return best_act


def play_single_game_v3(
    eng: BattleEngine,
    deck_seat0: List[int],
    deck_seat1: List[int],
    player_seat0: Any,
    player_seat1: Any,
    d_seed: int,
    max_steps: int = 750,
) -> int:
    """Plays 1 game in V3 123-action space. Returns winner side (0, 1, or -1 for draw)."""
    eng.reset(deck_seat0, deck_seat1, seed=d_seed)
    steps = 0
    while not eng.done and steps < max_steps:
        s = eng.active
        lm = eng.get_legal_mask_v3(s)
        act = (player_seat0 if s == 0 else player_seat1).select_action_v3(eng, s, lm)
        eng.step_v3(act)
        steps += 1
    if not eng.done:
        if eng.players[0].hp > eng.players[1].hp:
            return 0
        if eng.players[1].hp > eng.players[0].hp:
            return 1
        return -1
    return int(eng.winner)


def run_paired_series_v3(
    db: CardDB,
    tested_player: Any,
    opp_factory: Callable[[random.Random], Any],
    decks: List[List[int]],
    num_pairs: int,
    base_seed: int,
    opp_salt: int,
    boot_b: int = 10000,
    eng: Optional[BattleEngine] = None,
    progress_cb: Optional[Callable[[int, int, float], None]] = None,
) -> Dict[str, Any]:
    """
    Duplicate-Bridge Paired-Seed mirror series in V3 123-action space.
    Each pair plays Seat 0 & Seat 1 swapped on the EXACT same `deal_seed` and same mirror deck.
    Optional `progress_cb(done_pairs, total_pairs, current_wr)` fires periodically for live UI/console updates.
    """
    if eng is None:
        eng = BattleEngine(db)
    total_pairs = max(1, int(num_pairs))
    n_decks = len(decks)
    pair_scores: List[float] = []
    wins = 0
    losses = 0
    draws = 0
    for p_idx in range(total_pairs):
        dk = decks[p_idx % n_decks]
        d_seed = deal_seed(base_seed, opp_salt, p_idx)

        opp_a = opp_factory(opponent_rng(base_seed, opp_salt, p_idx, 0))
        w_a = play_single_game_v3(eng, dk, dk, tested_player, opp_a, d_seed)
        sc_a = 1.0 if w_a == 0 else (0.5 if w_a < 0 else 0.0)
        if w_a == 0:
            wins += 1
        elif w_a == 1:
            losses += 1
        else:
            draws += 1

        opp_b = opp_factory(opponent_rng(base_seed, opp_salt, p_idx, 1))
        w_b = play_single_game_v3(eng, dk, dk, opp_b, tested_player, d_seed)
        sc_b = 1.0 if w_b == 1 else (0.5 if w_b < 0 else 0.0)
        if w_b == 1:
            wins += 1
        elif w_b == 0:
            losses += 1
        else:
            draws += 1

        pair_scores.append(0.5 * (sc_a + sc_b))
        if progress_cb is not None and ((p_idx + 1) % 5 == 0 or (p_idx + 1) == total_pairs):
            progress_cb(p_idx + 1, total_pairs, float(np.mean(pair_scores)))

    stats = paired_bootstrap_stats(pair_scores, boot_b=boot_b, seed=base_seed ^ opp_salt)
    stats["wins"] = wins
    stats["losses"] = losses
    stats["draws"] = draws
    return stats


# ======================================================================
# 3. Coverage-Balanced Training Deck Sampler (Excludes Holdout-20!)
# ======================================================================
class CoverageDeckSamplerV3:
    """
    Generates legal 40-card Constitution decks (max 2 copies) for Master Fighter training,
    strictly excluding all 20 holdout cards while actively balancing exposure across all
    1,450 trainable cards and all 42 roster archetypes.
    """

    def __init__(
        self,
        db: Optional[CardDB] = None,
        holdout_ids: Optional[Set[int]] = None,
        seed: int = 20261202,
    ) -> None:
        self.db = db if db is not None else get_card_db()
        self.holdout_ids: Set[int] = set(holdout_ids) if holdout_ids is not None else load_holdout_20_ids()
        self.rng = random.Random(seed)

        # Partition trainable catalog strictly excluding holdout_ids
        self.train_envs = [cid for cid in self.db.envs if cid not in self.holdout_ids]
        self.train_leaders = [cid for cid in self.db.leaders if cid not in self.holdout_ids]
        self.train_covenants = [cid for cid in self.db.covenants if cid not in self.holdout_ids]
        self.train_spells = [cid for cid in self.db.spells if cid not in self.holdout_ids]
        self.train_barriers = [cid for cid in self.db.barriers if cid not in self.holdout_ids]
        self.train_combat = [cid for cid in self.db.combat_monsters if cid not in self.holdout_ids]
        self.all_trainable = set(
            self.train_envs + self.train_leaders + self.train_covenants
            + self.train_spells + self.train_barriers + self.train_combat
        )

        # Exposure counter for coverage-boost sampling
        self.exposure: Dict[int, int] = {cid: 0 for cid in self.all_trainable}

        # Precompute legal trainable pools for all 42 roster specs (excluding holdout!)
        id_to_pos = {cid: idx for idx, cid in enumerate(self.db.all_ids)}
        self.roster_pools: List[Set[int]] = []
        for spec in ROSTER_40:
            mask = build_legal_card_mask(spec, self.db)
            pool = {cid for cid in self.all_trainable if mask[id_to_pos[cid]]}
            if len(pool) >= 25:
                self.roster_pools.append(pool)

        cd = ensure_canonical_decks(self.db)
        self.canonical_decks: List[List[int]] = [cd["decks"][n] for n in cd["deck_names"]]

    def _build_deck_from_pool(
        self,
        pool: Set[int],
        prefer_low_exposure: bool = False,
        target_spells: Optional[int] = None,
        target_barriers: Optional[int] = None,
    ) -> List[int]:
        deck: List[int] = []
        counts: Dict[int, int] = {}

        def add_card(cid: int, copies: int = 1) -> None:
            for _ in range(copies):
                if len(deck) >= DECK_SIZE:
                    return
                if counts.get(cid, 0) >= MAX_COPIES:
                    return
                counts[cid] = counts.get(cid, 0) + 1
                deck.append(int(cid))
                if cid in self.exposure:
                    self.exposure[cid] += 1

        def weighted_order(cands: List[int]) -> List[int]:
            if not cands:
                return []
            if prefer_low_exposure:
                # Inverse exposure priority + mild jitter so rare cards get strong coverage
                scored = [(1.0 / (1.0 + self.exposure.get(cid, 0)) + self.rng.random() * 0.25, cid) for cid in cands]
                scored.sort(key=lambda t: -t[0])
                return [cid for _, cid in scored]
            out = list(cands)
            self.rng.shuffle(out)
            return out

        envs = weighted_order([c for c in self.train_envs if c in pool]) or weighted_order(self.train_envs)
        leaders = weighted_order([c for c in self.train_leaders if c in pool]) or weighted_order(self.train_leaders)
        covs = weighted_order([c for c in self.train_covenants if c in pool]) or weighted_order(self.train_covenants)
        spells = weighted_order([c for c in self.train_spells if c in pool])
        barriers = weighted_order([c for c in self.train_barriers if c in pool])
        combat = weighted_order([c for c in self.train_combat if c in pool])

        # Core framework: 1 Leader, 1 Covenant, 1-2 Environments
        if leaders:
            add_card(leaders[0], 1)
        if covs and self.rng.random() < 0.85:
            add_card(covs[0], 1)
        for e in envs[:2]:
            add_card(e, 1)

        n_spells = target_spells if target_spells is not None else self.rng.randint(6, 12)
        n_barriers = target_barriers if target_barriers is not None else self.rng.randint(2, 6)

        sp_added = 0
        for cid in spells:
            if sp_added >= n_spells:
                break
            cp = 2 if (n_spells - sp_added >= 2 and self.rng.random() < 0.55) else 1
            add_card(cid, cp)
            sp_added += cp

        br_added = 0
        for cid in barriers:
            if br_added >= n_barriers:
                break
            cp = 2 if (n_barriers - br_added >= 2 and self.rng.random() < 0.5) else 1
            add_card(cid, cp)
            br_added += cp

        # Fill remaining slots with mana-balanced combat monsters
        # Bucket by mana curve (low 1..2, mid 3..4, high 5..7)
        low_m = [c for c in combat if self.db.get(c).mana <= 2]
        mid_m = [c for c in combat if 3 <= self.db.get(c).mana <= 4]
        hi_m = [c for c in combat if self.db.get(c).mana >= 5]
        buckets = [low_m, mid_m, mid_m, hi_m]
        b_idx = 0
        safety = 0
        while len(deck) < DECK_SIZE and safety < 400:
            safety += 1
            bk = buckets[b_idx % len(buckets)]
            b_idx += 1
            if not bk:
                continue
            cid = bk.pop(0)
            cp = 2 if (DECK_SIZE - len(deck) >= 2 and self.rng.random() < 0.55) else 1
            add_card(cid, cp)

        # Fallback fill from all trainable combat monsters if a small restricted pool ran low
        if len(deck) < DECK_SIZE:
            for cid in weighted_order(self.train_combat):
                if len(deck) >= DECK_SIZE:
                    break
                add_card(cid, min(MAX_COPIES - counts.get(cid, 0), DECK_SIZE - len(deck)))

        assert len(deck) == DECK_SIZE, f"Deck length {len(deck)} != {DECK_SIZE}"
        assert self.holdout_ids.isdisjoint(deck), "CRITICAL: holdout card leaked into training deck!"
        return deck

    def sample_training_deck(self) -> List[int]:
        """Samples a legal 40-card training deck rotating across 5 diversity modes (incl. Pure-Chaos Draft)."""
        r = self.rng.random()
        if r < 0.25:
            # Mode 1: Coverage-Boost across all 1,450 trainable cards
            return self._build_deck_from_pool(self.all_trainable, prefer_low_exposure=True)
        if r < 0.45:
            # Mode 2: Pure-Chaos Random Draft (tests true random-deck improvisation & sacrifice discipline!)
            dk = generate_random_40_deck(self.db, self.rng, mode="pure_chaos", exclude_ids=self.holdout_ids)
            for cid in dk:
                if cid in self.exposure:
                    self.exposure[cid] += 1
            return dk
        if r < 0.75 and self.roster_pools:
            # Mode 3: Roster-42 Archetype Deck (teaches Master Fighter all 42 styles!)
            pool = self.rng.choice(self.roster_pools)
            return self._build_deck_from_pool(pool, prefer_low_exposure=(self.rng.random() < 0.5))
        if r < 0.90:
            # Mode 4: Random Element/Tribe Pair Synergy Deck
            elem = self.rng.randint(0, 9)
            pool = {
                cid for cid in self.all_trainable
                if self.db.get(cid).element in (elem, -1) or self.db.get(cid).type in ("spell", "covenant")
            }
            return self._build_deck_from_pool(pool, prefer_low_exposure=False)
        # Mode 5: Canonical Benchmark Deck (10% stabilizer; verified 0 holdout overlap)
        dk = list(self.rng.choice(self.canonical_decks))
        for cid in dk:
            if cid in self.exposure:
                self.exposure[cid] += 1
        return dk

    def build_holdout_probe_decks(self, num_decks: int = 10) -> List[List[int]]:
        """
        Builds read-only evaluation decks injecting the 20 unseen holdout cards
        (ONLY used in no-grad evaluation probes — NEVER during training!).
        """
        ho_list = sorted(self.holdout_ids)
        if not ho_list:
            return list(self.canonical_decks)
        decks: List[List[int]] = []
        base_dk = list(self.canonical_decks[0])
        for i in range(num_decks):
            dk = list(self.canonical_decks[i % len(self.canonical_decks)])
            # Inject 2 holdout cards (x2 copies each where appropriate, or x1 for leader/covenant)
            pair_h = [ho_list[(2 * i) % len(ho_list)], ho_list[(2 * i + 1) % len(ho_list)]]
            for hc in pair_h:
                cdef = self.db.get(hc)
                if cdef.type == "leader":
                    for idx, x in enumerate(dk):
                        if self.db.get(x).type == "leader":
                            dk[idx] = hc
                            break
                elif cdef.type == "covenant":
                    for idx, x in enumerate(dk):
                        if self.db.get(x).type == "covenant":
                            dk[idx] = hc
                            break
                else:
                    # Replace 2 non-framework slots of matching type if possible
                    replaced = 0
                    for idx in range(len(dk) - 1, -1, -1):
                        if replaced >= 2:
                            break
                        if self.db.get(dk[idx]).type == cdef.type and dk[idx] not in self.holdout_ids:
                            dk[idx] = hc
                            replaced += 1
            decks.append(dk)
        return decks


# ======================================================================
# 4. 6-Stage Card Mastery Funnel Tracker
# ======================================================================
class CardMasteryFunnelV3:
    """
    Tracks all 1,470 cards through the 6-stage Mastery Funnel:
      1. seen_in_deck
      2. drawn_to_hand
      3. legally_playable
      4. played_or_used
      5. effective_impact
      6. winning_mastery (played >= 20 times with WR >= 50%)
    """

    def __init__(self, db: Optional[CardDB] = None, holdout_ids: Optional[Set[int]] = None) -> None:
        self.db = db if db is not None else get_card_db()
        self.holdout_ids = set(holdout_ids) if holdout_ids is not None else load_holdout_20_ids()
        self.trainable_ids = sorted(cid for cid in self.db.all_ids if cid not in self.holdout_ids)
        n = max(self.db.all_ids) + 1
        self.seen_in_deck = np.zeros(n, dtype=np.int64)
        self.drawn = np.zeros(n, dtype=np.int64)
        self.playable = np.zeros(n, dtype=np.int64)
        self.played = np.zeros(n, dtype=np.int64)
        self.impactful = np.zeros(n, dtype=np.int64)
        self.played_wins = np.zeros(n, dtype=np.int64)
        self.played_games = np.zeros(n, dtype=np.int64)

    def record_match_side(self, deck_ids: Sequence[int], telemetry: Any, won: bool) -> None:
        for cid in set(int(x) for x in deck_ids):
            if 0 < cid < len(self.seen_in_deck):
                self.seen_in_deck[cid] += 1
        for cid in set(int(x) for x in telemetry.cards_drawn_ids):
            if 0 < cid < len(self.drawn):
                self.drawn[cid] += 1
        played_set = set(int(x) for x in telemetry.cards_played_ids)
        wasted_set = set(int(x) for x in telemetry.cards_opp_wasted.keys())
        for cid in played_set | wasted_set:
            if 0 < cid < len(self.playable):
                self.playable[cid] += 1
        had_match_impact = (
            telemetry.dmg_to_monsters > 0
            or telemetry.dmg_to_face > 0
            or telemetry.hp_healed > 0
            or telemetry.disruptions_applied > 0
            or telemetry.revives_done > 0
        )
        for cid in played_set:
            if 0 < cid < len(self.played):
                self.played[cid] += 1
                self.played_games[cid] += 1
                if won:
                    self.played_wins[cid] += 1
                if had_match_impact:
                    self.impactful[cid] += 1

    def summary(self) -> Dict[str, Any]:
        ids = np.array(self.trainable_ids, dtype=np.int64)
        tot = len(ids)
        s1 = int((self.seen_in_deck[ids] > 0).sum())
        s2 = int((self.drawn[ids] > 0).sum())
        s3 = int((self.playable[ids] > 0).sum())
        s4 = int((self.played[ids] > 0).sum())
        s5 = int((self.impactful[ids] > 0).sum())
        g = self.played_games[ids]
        w = self.played_wins[ids]
        s6 = int(((g >= 20) & (w >= 0.5 * g)).sum())
        return {
            "trainable_total": tot,
            "stage1_seen_in_deck": s1,
            "stage1_pct": round(100.0 * s1 / max(1, tot), 1),
            "stage2_drawn": s2,
            "stage2_pct": round(100.0 * s2 / max(1, tot), 1),
            "stage3_playable": s3,
            "stage3_pct": round(100.0 * s3 / max(1, tot), 1),
            "stage4_played": s4,
            "stage4_pct": round(100.0 * s4 / max(1, tot), 1),
            "stage5_effective_impact": s5,
            "stage5_pct": round(100.0 * s5 / max(1, tot), 1),
            "stage6_winning_mastery": s6,
            "stage6_pct": round(100.0 * s6 / max(1, tot), 1),
        }

    def state_dict(self) -> Dict[str, Any]:
        return {
            "seen_in_deck": self.seen_in_deck.tolist(),
            "drawn": self.drawn.tolist(),
            "playable": self.playable.tolist(),
            "played": self.played.tolist(),
            "impactful": self.impactful.tolist(),
            "played_wins": self.played_wins.tolist(),
            "played_games": self.played_games.tolist(),
        }

    def load_state_dict(self, d: Dict[str, Any]) -> None:
        for k in ("seen_in_deck", "drawn", "playable", "played", "impactful", "played_wins", "played_games"):
            if k in d:
                arr = np.asarray(d[k], dtype=np.int64)
                if arr.shape == getattr(self, k).shape:
                    setattr(self, k, arr)


# ======================================================================
# 5. Pure-Random / Draft Deck Generator & Immutable 200-Deck Random Ruler
# ======================================================================
def generate_random_40_deck(
    db: CardDB,
    rng: random.Random,
    mode: str = "pure_chaos",
    exclude_ids: Optional[Set[int]] = None,
) -> List[int]:
    """
    Generates a strictly legal 40-card random deck (max 2 copies/card, <=1 Leader, <=1 Covenant).
      - mode='pure_chaos': Truly arbitrary/unstructured random draft across all eligible cards
                           (unforced mana curve, arbitrary elements — tests pure improvisation!).
      - mode='semi_draft': 2-element random draft with natural spell/monster/env mix.
    """
    excl = exclude_ids if exclude_ids is not None else set()
    leaders = [int(c) for c in db.leaders if int(c) not in excl]
    covs = [int(c) for c in db.covenants if int(c) not in excl]
    envs = [int(c) for c in db.envs if int(c) not in excl]
    spells = [int(c) for c in db.spells if int(c) not in excl]
    monsters = [int(c) for c in db.monsters if int(c) not in excl]

    deck: List[int] = []
    counts: Dict[int, int] = {}

    def _add(cid: int, copies: int = 1) -> None:
        for _ in range(copies):
            if len(deck) >= DECK_SIZE:
                return
            if counts.get(cid, 0) >= MAX_COPIES:
                return
            counts[cid] = counts.get(cid, 0) + 1
            deck.append(int(cid))

    if mode == "semi_draft":
        e1, e2 = rng.sample(range(10), 2)
        allowed_elems = {e1, e2}
        if leaders and rng.random() < 0.85:
            _add(rng.choice(leaders), 1)
        if covs and rng.random() < 0.70:
            _add(rng.choice(covs), 1)
        match_envs = [c for c in envs if db.get(c).env_id in allowed_elems]
        rng.shuffle(match_envs)
        for ec in match_envs[: rng.randint(1, 2)]:
            _add(ec, 1)

        sp_pool = list(spells)
        rng.shuffle(sp_pool)
        n_sp = rng.randint(6, 12)
        sp_added = 0
        for cid in sp_pool:
            if sp_added >= n_sp:
                break
            cp = 2 if (n_sp - sp_added >= 2 and rng.random() < 0.45) else 1
            _add(cid, cp)
            sp_added += cp

        m_pool = [c for c in monsters if db.get(c).element in allowed_elems]
        rng.shuffle(m_pool)
        for cid in m_pool:
            if len(deck) >= DECK_SIZE:
                break
            cp = 2 if (DECK_SIZE - len(deck) >= 2 and rng.random() < 0.45) else 1
            _add(cid, cp)
        if len(deck) < DECK_SIZE:
            rem = list(monsters)
            rng.shuffle(rem)
            for cid in rem:
                if len(deck) >= DECK_SIZE:
                    break
                _add(cid, 1)
    else:
        # Pure-Chaos unrestricted random draft
        if leaders and rng.random() < 0.60:
            _add(rng.choice(leaders), 1)
        if covs and rng.random() < 0.50:
            _add(rng.choice(covs), 1)
        if envs:
            n_env = rng.randint(0, 3)
            for ec in rng.sample(envs, min(n_env, len(envs))):
                _add(ec, 1)

        # Draw remaining cards uniformly at random from ALL spells + monsters (no forced mana curve!)
        body_pool = spells + monsters
        rng.shuffle(body_pool)
        for cid in body_pool:
            if len(deck) >= DECK_SIZE:
                break
            cp = 2 if (DECK_SIZE - len(deck) >= 2 and rng.random() < 0.30) else 1
            _add(cid, cp)

    assert len(deck) == DECK_SIZE, f"Random deck length {len(deck)} != {DECK_SIZE}"
    return deck


def sample_fresh_random_eval_decks(
    db: CardDB,
    n_decks: int = 40,
    seed: int = 0,
    exclude_ids: Optional[Set[int]] = None,
) -> List[List[int]]:
    """
    Samples `n_decks` fresh random 40-card decks (50% pure_chaos + 50% semi_draft)
    for per-cycle Promotion Gate evaluation (disjoint from `random_200_decks.json`).
    """
    rng = random.Random(int(seed) & 0xFFFFFFFF)
    decks: List[List[int]] = []
    for i in range(max(1, int(n_decks))):
        mode = "pure_chaos" if (i % 2 == 0) else "semi_draft"
        decks.append(generate_random_40_deck(db, rng, mode=mode, exclude_ids=exclude_ids))
    return decks


def ensure_random_200_decks(
    db: Optional[CardDB] = None,
    path: str = RANDOM_200_PATH,
    seed: int = 2026120501,
) -> Dict[str, Any]:
    """
    Creates (once) and loads the immutable 200-deck Random-Deck Benchmark Ruler:
      - 100 `pure_chaos` unrestricted random 40-card decks
      - 100 `semi_draft` 2-element random 40-card decks
    Strictly excludes `holdout_cards_20.json` and NEVER enters training or promotion!
    """
    if os.path.isfile(path):
        try:
            data = json.load(open(path, "r", encoding="utf-8"))
            if isinstance(data, dict) and len(data.get("decks", [])) == 200:
                return data
        except Exception:
            pass

    db = db if db is not None else get_card_db()
    holdout = load_holdout_20_ids()
    rng = random.Random(seed)

    decks: List[List[int]] = []
    modes: List[str] = []
    for i in range(200):
        mode = "pure_chaos" if i < 100 else "semi_draft"
        dk = generate_random_40_deck(db, rng, mode=mode, exclude_ids=holdout)
        assert len(dk) == DECK_SIZE and holdout.isdisjoint(dk)
        decks.append(dk)
        modes.append(mode)

    payload = {
        "version": "random_200_v1",
        "seed": seed,
        "num_decks": 200,
        "pure_chaos_count": 100,
        "semi_draft_count": 100,
        "note": "Immutable neutral Random-Deck Benchmark Ruler (100 Pure-Chaos + 100 Semi-Draft). Never used in training or promotion.",
        "modes": modes,
        "decks": decks,
    }
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    os.replace(tmp, path)
    return payload
