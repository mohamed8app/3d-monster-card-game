# -*- coding: utf-8 -*-
"""
Arena_Lab_V2 — Fixed-Ruler Benchmark & Anchored Elo Engine (`engine/benchmark_ruler.py`).

Implements a scientifically rigorous, low-variance evaluation ruler for the 42 AI models:
  1. Immutable Canonical Benchmark Decks (`benchmarks/canonical_decks.json`):
     4 fixed balanced 40-card decks (Aggro, Midrange, Control, Synergy) isolating pure
     neural combat skill (`FighterNet`) from deck mutation drift.
  2. Deterministic Fixed Ruler Opponents (never trained, never leaked into training):
     - Tier 0 (Elo 1000): `RandomLegalPlayer` (isolated per-game RNG stream)
     - Tier 1 (Elo 1200): `SmartHeuristicPlayer(deterministic=True)` (zero noise)
     - Tier 2 (Elo 1400): `OnePlyTacticalPlayer` (1-ply lookahead with combat & lethal sim)
     - Tier 3 (Calibrated Locked Elo): `Anchor-Gen1` (frozen strongest Free generalist)
  3. True Duplicate-Bridge Paired Deals + Separated RNG Streams:
     Every deal seed plays 2 games (Seat 0 & Seat 1 swapped) with identical shuffles and
     starting player; pair scores `s_i in {0, 0.25, 0.5, 0.75, 1}` cancel deal & P1 luck.
  4. Exact Anchored Bradley-Terry / Elo MLE + Pair-Level Bootstrap 95% Confidence Intervals.
  5. Independent Deck Power Benchmark:
     Measures each model's `settled_deck.json` piloted by the SAME frozen brain (`Anchor-Gen1`
     or `SmartHeuristic` fallback) against the Canonical Decks (Paired Deals).
  6. Direct Paired Head-to-Head Challenger Gate (`evaluate_head_to_head_paired`) for
     statistically sound rollback & promotion decisions in training leagues.
"""

from __future__ import annotations

import copy
import hashlib
import json
import math
import os
import random
import shutil
import time
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np

from engine.card_model import BOARD_SLOTS, CardDB, CardDef, DECK_SIZE, MAX_COPIES, extract_settled_deck_ids

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
BENCHMARKS_DIR = os.path.join(ROOT_DIR, "benchmarks")
CANONICAL_DECKS_PATH = os.path.join(BENCHMARKS_DIR, "canonical_decks.json")
ANCHORS_DIR = os.path.join(BENCHMARKS_DIR, "anchors")
ANCHOR_GEN1_DIR = os.path.join(ANCHORS_DIR, "anchor_gen1")
PUZZLES_PATH = os.path.join(BENCHMARKS_DIR, "tactical_puzzles.json")

RULER_VERSION = 4

# Fixed Anchor Elo constants (immutable reference points)
# Empirically calibrated: OnePlyTactical beat SmartHeuristic(1200) 48-0 (100% WR -> +400 Elo gap)
ELO_RANDOM = 1000.0
ELO_HEURISTIC = 1200.0
ELO_ONE_PLY = 1600.0


def _clone_engine_fast(eng: Any) -> Any:
    """Clones BattleEngine state without duplicating the read-only CardDB."""
    return copy.deepcopy(eng, {id(eng.db): eng.db})


def _splitmix64(x: int) -> int:
    x = (x + 0x9E3779B97F4A7C15) & 0xFFFFFFFFFFFFFFFF
    x = ((x ^ (x >> 30)) * 0xBF58476D1CE4E5B9) & 0xFFFFFFFFFFFFFFFF
    x = ((x ^ (x >> 27)) * 0x94D049BB133111EB) & 0xFFFFFFFFFFFFFFFF
    return (x ^ (x >> 31)) & 0xFFFFFFFFFFFFFFFF


def deal_seed(base_seed: int, opp_salt: int, pair_idx: int) -> int:
    """Isolated deterministic RNG seed strictly for deck shuffle & turn order."""
    return _splitmix64(int(base_seed) ^ (int(opp_salt) * 0x517CC1B727220A95) ^ (int(pair_idx) * 0x2545F4914F6CDD1D))


def opponent_rng(base_seed: int, opp_salt: int, pair_idx: int, seat: int) -> random.Random:
    """Isolated RNG stream strictly for opponent decisions (never touches deal RNG)."""
    s = _splitmix64(
        int(base_seed)
        ^ (int(opp_salt) * 0x9E3779B97F4A7C15)
        ^ (int(pair_idx) * 0xBF58476D1CE4E5B9)
        ^ ((int(seat) + 17) * 0x94D049BB133111EB)
    )
    return random.Random(s)


# ======================================================================
# 1. Fixed Deterministic Ruler Opponents
# ======================================================================
class RandomLegalPlayer:
    """Tier 0 (Elo 1000): Pure uniform random legal move selector with isolated RNG."""

    def __init__(self, rng: Optional[random.Random] = None) -> None:
        self.rng = rng if rng is not None else random.Random(0)

    def select_action(self, eng: Any, side: int, legal_mask: np.ndarray) -> int:
        leg = np.flatnonzero(legal_mask)
        if len(leg) == 0:
            return 0
        if len(leg) == 1:
            return int(leg[0])
        return int(self.rng.choice(leg))


class SmartHeuristicPlayer:
    """
    Tier 1 (Elo 1200): Competent rule-based Intermediate baseline.
    Defaults to 100% deterministic tie-breaking (`deterministic=True`) for zero ruler noise.
    """

    def __init__(
        self,
        db: CardDB,
        rng: Optional[random.Random] = None,
        deterministic: bool = True,
    ) -> None:
        self.db = db
        self.rng = rng if rng is not None else random.Random(0)
        self.deterministic = bool(deterministic)

    def select_action(self, eng: Any, side: int, legal_mask: np.ndarray) -> int:
        legal_ids = np.flatnonzero(legal_mask)
        if len(legal_ids) <= 1:
            return int(legal_ids[0]) if len(legal_ids) == 1 else 0

        p = eng.players[side]
        opp = eng.players[1 - side]
        best_act = int(legal_ids[0])
        best_score = -1e9

        for act in legal_ids:
            act_i = int(act)
            sc = self._score_action(eng, p, opp, act_i)
            if not self.deterministic:
                sc += self.rng.uniform(-0.15, 0.15)
            if sc > best_score:
                best_score = sc
                best_act = act_i
        return best_act

    def _score_action(self, eng: Any, p: Any, opp: Any, act: int) -> float:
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
                opp_cnt = opp.board_count()
                return 12.5 + (4.5 if opp_cnt >= 2 else 1.2)
            return 10.0

        if 50 <= act <= 61:
            return 14.5

        if act == 62:
            return 9.5 if (len(p.hand) <= 3 and (p.mana + p.temp_mana) >= 4) else 1.5

        return 3.0


def evaluate_board_position(eng: Any, side: int) -> float:
    """
    Fast tactical board evaluator for `BattleEngine` from `side`'s perspective.
    Captures terminal win/loss, commander HP, Aether economy, lane control,
    monster combat value, active skills, DoTs, hand advantage, and persistent auras.
    """
    if eng.done:
        if eng.winner == side:
            return 100000.0 - eng.turn * 10.0
        if eng.winner == (1 - side):
            return -100000.0 + eng.turn * 10.0
        return 0.0

    p = eng.players[side]
    opp = eng.players[1 - side]

    # 1. Commander HP (with danger-zone scaling below 180 HP)
    score = (p.hp - opp.hp) * 1.45
    if p.hp < 180:
        score -= (180 - p.hp) * 0.9
    if opp.hp < 180:
        score += (180 - opp.hp) * 0.9

    # 2. Permanent Aether Economy (critical in pure-sacrifice mana rules)
    my_aether = min(p.max_mana, 10) * 24.0 + max(0, p.max_mana - 10) * 8.0
    op_aether = min(opp.max_mana, 10) * 24.0 + max(0, opp.max_mana - 10) * 8.0
    score += my_aether - op_aether

    # 3. Persistent Auras (Leader / Covenant / Environment alignment)
    if p.leader_active and p.leader_muted_turns <= 0:
        score += 26.0
    if opp.leader_active and opp.leader_muted_turns <= 0:
        score -= 26.0
    if p.covenant_active:
        score += 18.0
    if opp.covenant_active:
        score -= 18.0

    # 4. Hand card advantage (diminishing value beyond 5 cards)
    score += (min(len(p.hand), 6) - min(len(opp.hand), 6)) * 10.5

    # 5. Board presence & lane interaction
    for sl in range(BOARD_SLOTS):
        u_my = p.board[sl]
        u_op = opp.board[sl]
        if u_my is not None:
            e_atk = eng._effective_atk(side, u_my)
            val = (
                e_atk * 2.55
                + u_my.deff * 1.15
                + (13.0 if u_my.taunt else 0.0)
                + (8.0 if u_my.is_barrier else 0.0)
                + len(u_my.actives) * 6.5
                + (11.0 if (u_my.double_strike or u_my.double_strike_temp or u_my.is_all_attack) else 0.0)
                + (9.0 if u_my.undying_ready else 0.0)
                + (6.5 if (u_my.has_hidden_stance and u_my.hidden_stance_mode in (1, 2)) else 0.0)
                + u_my.reflect_flat * 1.4
                + (6.0 if u_my.life_leech_pct > 0 else 0.0)
                - (u_my.burn + u_my.poison + u_my.bleed) * 2.1
                - (9.0 if (u_my.frozen > 0 or u_my.silenced > 0) else 0.0)
            )
            if u_op is None and not u_my.is_barrier:
                val += e_atk * 0.55  # Open lane face threat
            elif u_op is not None and u_my.is_barrier:
                val += eng._effective_atk(1 - side, u_op) * 0.45  # Barrier blocking enemy threat
            score += val

        if u_op is not None:
            e_atk = eng._effective_atk(1 - side, u_op)
            val = (
                e_atk * 2.65
                + u_op.deff * 1.15
                + (13.0 if u_op.taunt else 0.0)
                + (8.0 if u_op.is_barrier else 0.0)
                + len(u_op.actives) * 6.5
                + (11.0 if (u_op.double_strike or u_op.double_strike_temp or u_op.is_all_attack) else 0.0)
                + (9.0 if u_op.undying_ready else 0.0)
                + (6.5 if (u_op.has_hidden_stance and u_op.hidden_stance_mode in (1, 2)) else 0.0)
                + u_op.reflect_flat * 1.4
                + (6.0 if u_op.life_leech_pct > 0 else 0.0)
                - (u_op.burn + u_op.poison + u_op.bleed) * 2.1
                - (9.0 if (u_op.frozen > 0 or u_op.silenced > 0) else 0.0)
            )
            if u_my is None and not u_op.is_barrier:
                val += e_atk * 0.65  # Unblocked enemy attacker threat
            score -= val

    return float(score)


class OnePlyTacticalPlayer:
    """
    Tier 2 (Elo 1600): 100% deterministic 1-Ply Lookahead Tactical Bot.
    Simulates each top candidate action + resulting combat phase (`step(act)` then `step(0)`)
    on a fast sandbox clone with a neutral deterministic RNG seed (zero future peeking!).
    Detects immediate Lethal, optimal trades, smart barrier blocking, spell timing, and ramp.
    """

    def __init__(self, db: CardDB, max_candidates: int = 7) -> None:
        self.db = db
        self.max_candidates = max(4, int(max_candidates))
        self._pre_scorer = SmartHeuristicPlayer(db, deterministic=True)

    def _select_candidates(self, eng: Any, side: int, legal_ids: np.ndarray) -> List[int]:
        if len(legal_ids) <= self.max_candidates:
            return [int(a) for a in legal_ids]

        p = eng.players[side]
        opp = eng.players[1 - side]
        scored: List[Tuple[float, int]] = []
        must_keep: List[int] = []
        best_sac: Optional[Tuple[float, int]] = None

        for act in legal_ids:
            a = int(act)
            if a == 0 or a == 62:
                must_keep.append(a)
                continue
            sc = self._pre_scorer._score_action(eng, p, opp, a)
            if 1 <= a <= 7:
                if best_sac is None or sc > best_sac[0]:
                    best_sac = (sc, a)
            else:
                scored.append((sc, a))

        if best_sac is not None:
            must_keep.append(best_sac[1])

        scored.sort(key=lambda t: (-t[0], t[1]))
        room = max(1, self.max_candidates - len(must_keep))
        out = list(must_keep) + [a for _, a in scored[:room]]
        return sorted(set(out))

    def select_action(self, eng: Any, side: int, legal_mask: np.ndarray) -> int:
        legal_ids = np.flatnonzero(legal_mask)
        if len(legal_ids) <= 1:
            return int(legal_ids[0]) if len(legal_ids) == 1 else 0

        candidates = self._select_candidates(eng, side, legal_ids)
        base_neutral_seed = 7919 + eng.turn * 131 + eng.actions_this_turn * 17 + side * 7

        best_act = candidates[0]
        best_val = -1e12

        for act in candidates:
            sim = _clone_engine_fast(eng)
            # Neutral RNG prevents peeking at the real match's future evasion/draw rolls!
            sim.rng.seed(base_neutral_seed + act * 31)
            sim.step(act)

            if sim.done:
                val = evaluate_board_position(sim, side)
            elif act == 0:
                # Action 0 already executed combat & ended our turn
                val = evaluate_board_position(sim, side)
            else:
                # Record remaining mana/action headroom before simulating end-of-turn combat
                p_after = sim.players[side]
                rem_mana = min(8, p_after.mana + p_after.temp_mana)
                has_followup = 1.0 if (rem_mana >= 1 and len(p_after.hand) > 0) else 0.0
                # Simulate combat right after this action so Lethal & buffs/removals get full credit
                sim.step(0)
                val = evaluate_board_position(sim, side) + rem_mana * 2.2 + has_followup * 4.0

            if val > best_val:
                best_val = val
                best_act = act

        return best_act


class FrozenBrainPlayer:
    """Read-only deterministic greedy wrapper around a frozen `ModelBrain`."""

    def __init__(self, brain: Any) -> None:
        self.brain = brain

    def select_action(self, eng: Any, side: int, legal_mask: np.ndarray) -> int:
        act, _, _ = self.brain.select_action(eng.get_obs(side), legal_mask, deterministic=True)
        return int(act)


# ======================================================================
# 2. Immutable Canonical 4-Deck Benchmark Suite
# ======================================================================
def _build_one_canonical_deck(
    db: CardDB,
    env_ids: Sequence[int],
    leader_id: int,
    covenant_id: int,
    target_mana_weights: Dict[int, float],
    prefer_barriers: int,
    prefer_spells: int,
    role_bonus: Dict[int, float],
) -> List[int]:
    """Deterministically constructs one legal 40-card Constitution deck (max 2 copies)."""
    deck: List[int] = []
    counts: Dict[int, int] = {}

    def add_card(cid: int, n: int = 1) -> None:
        for _ in range(n):
            if len(deck) >= DECK_SIZE:
                return
            if counts.get(cid, 0) >= MAX_COPIES:
                return
            counts[cid] = counts.get(cid, 0) + 1
            deck.append(int(cid))

    # 1. Core framework: 1 Leader, 1 Covenant, 2 Environments
    add_card(leader_id, 1)
    add_card(covenant_id, 1)
    for eid in env_ids[:2]:
        add_card(eid, 1)

    # 2. Spells
    spell_cands = []
    for cid in db.spells:
        c = db.get(cid)
        sc = target_mana_weights.get(c.mana, 0.5) * 10.0 + c.tier * 1.2 - c.mana * 0.4
        spell_cands.append((sc, cid))
    spell_cands.sort(key=lambda t: (-t[0], t[1]))
    for _, cid in spell_cands:
        if sum(1 for x in deck if db.get(x).type == "spell") >= prefer_spells:
            break
        add_card(cid, 2 if (prefer_spells - sum(1 for x in deck if db.get(x).type == "spell")) >= 2 else 1)

    # 3. Barriers
    if prefer_barriers > 0:
        bar_cands = []
        for cid in db.barriers:
            c = db.get(cid)
            eff = c.deff / max(1, c.mana)
            sc = eff * 2.0 + target_mana_weights.get(c.mana, 0.5) * 8.0 + len(c.passives) * 2.5
            bar_cands.append((sc, cid))
        bar_cands.sort(key=lambda t: (-t[0], t[1]))
        bar_added = 0
        for _, cid in bar_cands:
            if bar_added >= prefer_barriers:
                break
            take = min(2, prefer_barriers - bar_added)
            add_card(cid, take)
            bar_added += take

    # 4. Combat monsters filling the remainder to exact 40 cards with clean mana curve
    mon_cands = []
    for cid in db.combat_monsters:
        c = db.get(cid)
        stat_eff = (c.atk * 1.45 + c.deff * 0.55) / max(1.0, c.mana + 0.5)
        sc = (
            stat_eff * 3.0
            + target_mana_weights.get(c.mana, 0.4) * 14.0
            + role_bonus.get(c.role, 0.0)
            + len(c.actives) * 3.5
            + len(c.passives) * 2.0
        )
        mon_cands.append((sc, cid))
    mon_cands.sort(key=lambda t: (-t[0], t[1]))

    for _, cid in mon_cands:
        if len(deck) >= DECK_SIZE:
            break
        add_card(cid, min(2, DECK_SIZE - len(deck)))

    assert len(deck) == DECK_SIZE, f"Canonical deck build produced {len(deck)} cards!"
    return deck


def ensure_canonical_decks(db: CardDB, path: str = CANONICAL_DECKS_PATH) -> Dict[str, Any]:
    """Loads immutable Canonical Benchmark Decks from disk (generating once if missing)."""
    if os.path.isfile(path):
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if (
            isinstance(data, dict)
            and isinstance(data.get("decks"), dict)
            and len(data["decks"]) == 4
            and all(isinstance(v, list) and len(v) == DECK_SIZE for v in data["decks"].values())
        ):
            return data

    # Build 4 balanced archetypes covering Aggro / Midrange / Control / Synergy
    # ROLES: 0=Attacker, 1=Assassin, 2=Defender, 3=Barrier, 4=Support, 5=Disruptor
    decks = {
        "canon_aggro": _build_one_canonical_deck(
            db,
            env_ids=[db.envs[0], db.envs[3]],  # Fire + Electric
            leader_id=db.leaders[6] if len(db.leaders) > 6 else db.leaders[0],
            covenant_id=db.covenants[0],
            target_mana_weights={1: 1.8, 2: 2.0, 3: 1.5, 4: 0.7, 5: 0.2, 6: 0.0, 7: 0.0},
            prefer_barriers=2,
            prefer_spells=6,
            role_bonus={0: 7.0, 1: 6.5, 5: 2.0},
        ),
        "canon_midrange": _build_one_canonical_deck(
            db,
            env_ids=[db.envs[2], db.envs[5]],  # Nature + Earth
            leader_id=db.leaders[24] if len(db.leaders) > 24 else db.leaders[0],
            covenant_id=db.covenants[10] if len(db.covenants) > 10 else db.covenants[0],
            target_mana_weights={1: 0.9, 2: 1.5, 3: 1.8, 4: 1.6, 5: 1.0, 6: 0.4, 7: 0.1},
            prefer_barriers=3,
            prefer_spells=8,
            role_bonus={0: 4.0, 2: 4.0, 4: 4.5, 5: 3.0},
        ),
        "canon_control": _build_one_canonical_deck(
            db,
            env_ids=[db.envs[1], db.envs[7]],  # Water + Light
            leader_id=db.leaders[0],
            covenant_id=db.covenants[20] if len(db.covenants) > 20 else db.covenants[0],
            target_mana_weights={1: 0.6, 2: 1.1, 3: 1.5, 4: 1.6, 5: 1.5, 6: 1.2, 7: 0.8},
            prefer_barriers=6,
            prefer_spells=11,
            role_bonus={2: 7.5, 4: 6.5, 5: 4.5},
        ),
        "canon_synergy": _build_one_canonical_deck(
            db,
            env_ids=[db.envs[6], db.envs[8]],  # Dark + Air
            leader_id=db.leaders[18] if len(db.leaders) > 18 else db.leaders[0],
            covenant_id=db.covenants[30] if len(db.covenants) > 30 else db.covenants[0],
            target_mana_weights={1: 1.0, 2: 1.6, 3: 1.7, 4: 1.4, 5: 0.9, 6: 0.5, 7: 0.2},
            prefer_barriers=3,
            prefer_spells=11,
            role_bonus={4: 6.0, 5: 6.5, 1: 4.5},
        ),
    }

    digest = hashlib.sha256(json.dumps(decks, sort_keys=True).encode("utf-8")).hexdigest()[:16]
    payload = {
        "version": RULER_VERSION,
        "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "sha256_16": digest,
        "deck_names": ["canon_aggro", "canon_midrange", "canon_control", "canon_synergy"],
        "decks": decks,
    }
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + f".{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
    os.replace(tmp, path)
    return payload


# ======================================================================
# 3. Core Paired Match Runners (Duplicate Bridge + Separated RNG)
# ======================================================================
def _play_single_game(
    eng: Any,
    deck_seat0: List[int],
    deck_seat1: List[int],
    player_seat0: Any,
    player_seat1: Any,
    d_seed: int,
    max_steps: int = 750,
) -> int:
    """Plays 1 game with exact `d_seed`. Returns winner side (0, 1, or -1 for draw)."""
    eng.reset(deck_seat0, deck_seat1, seed=d_seed)
    steps = 0
    while not eng.done and steps < max_steps:
        s = eng.active
        lmask = eng.get_legal_mask(s)
        act = (player_seat0 if s == 0 else player_seat1).select_action(eng, s, lmask)
        eng.step(act)
        steps += 1
    if not eng.done:
        if eng.players[0].hp > eng.players[1].hp:
            return 0
        if eng.players[1].hp > eng.players[0].hp:
            return 1
        return -1
    return int(eng.winner)


def play_paired_mirror_series(
    db: CardDB,
    tested_player: Any,
    opp_factory: Callable[[random.Random], Any],
    decks: List[List[int]],
    num_pairs: int,
    base_seed: int,
    opp_salt: int,
    eng: Optional[Any] = None,
) -> Dict[str, Any]:
    """
    Runs `num_pairs` duplicate-bridge mirror pairs (`2 * num_pairs` games total):
      - Cycles deterministically across `decks` (exact same deck on Seat 0 & Seat 1).
      - Each pair plays Seat 0 & Seat 1 swapped on the EXACT SAME `deal_seed`.
      - Opponent decision RNG is strictly isolated from deal RNG.
    Returns pair-level scores and exact paired 95% confidence interval.
    """
    from engine.battle_engine import BattleEngine

    if eng is None:
        eng = BattleEngine(db)
    num_pairs = max(1, int(num_pairs))
    n_decks = len(decks)
    pair_scores: List[float] = []
    wins = 0
    losses = 0
    draws = 0

    for p_idx in range(num_pairs):
        dk = decks[p_idx % n_decks]
        d_seed = deal_seed(base_seed, opp_salt, p_idx)

        # Game A: Tested on Seat 0, Opp on Seat 1
        opp_a = opp_factory(opponent_rng(base_seed, opp_salt, p_idx, 0))
        w_a = _play_single_game(eng, dk, dk, tested_player, opp_a, d_seed)
        sc_a = 1.0 if w_a == 0 else (0.5 if w_a < 0 else 0.0)
        if w_a == 0:
            wins += 1
        elif w_a == 1:
            losses += 1
        else:
            draws += 1

        # Game B: Tested on Seat 1, Opp on Seat 0 (EXACT SAME deal_seed!)
        opp_b = opp_factory(opponent_rng(base_seed, opp_salt, p_idx, 1))
        w_b = _play_single_game(eng, dk, dk, opp_b, tested_player, d_seed)
        sc_b = 1.0 if w_b == 1 else (0.5 if w_b < 0 else 0.0)
        if w_b == 1:
            wins += 1
        elif w_b == 0:
            losses += 1
        else:
            draws += 1

        pair_scores.append(0.5 * (sc_a + sc_b))

    mean_wr, ci_lo, ci_hi = paired_winrate_ci95(pair_scores, seed=base_seed ^ opp_salt)
    return {
        "pairs": num_pairs,
        "games": num_pairs * 2,
        "wins": wins,
        "losses": losses,
        "draws": draws,
        "wr_pct": round(mean_wr * 100.0, 1),
        "ci_low_pct": round(ci_lo * 100.0, 1),
        "ci_high_pct": round(ci_hi * 100.0, 1),
        "ci_half_pct": round(0.5 * (ci_hi - ci_lo) * 100.0, 1),
        "pair_scores": pair_scores,
    }


def play_paired_deck_series(
    db: CardDB,
    pilot_player: Any,
    tested_deck: List[int],
    ref_decks: List[List[int]],
    num_pairs: int,
    base_seed: int,
    salt: int = 9901,
    eng: Optional[Any] = None,
) -> Dict[str, Any]:
    """
    Measures PURE Deck Power: the EXACT SAME frozen `pilot_player` pilots BOTH sides!
      - Game A: `tested_deck` on Seat 0 vs `ref_deck` on Seat 1 (`deal_seed`)
      - Game B: `ref_deck` on Seat 0 vs `tested_deck` on Seat 1 (EXACT SAME `deal_seed`)
    Any win-rate deviation from 50% is caused purely by deck strength (zero skill confound).
    """
    from engine.battle_engine import BattleEngine

    if eng is None:
        eng = BattleEngine(db)
    num_pairs = max(1, int(num_pairs))
    n_ref = len(ref_decks)
    pair_scores: List[float] = []
    wins = 0
    losses = 0
    draws = 0

    for p_idx in range(num_pairs):
        rdk = ref_decks[p_idx % n_ref]
        d_seed = deal_seed(base_seed, salt, p_idx)

        w_a = _play_single_game(eng, tested_deck, rdk, pilot_player, pilot_player, d_seed)
        sc_a = 1.0 if w_a == 0 else (0.5 if w_a < 0 else 0.0)
        if w_a == 0:
            wins += 1
        elif w_a == 1:
            losses += 1
        else:
            draws += 1

        w_b = _play_single_game(eng, rdk, tested_deck, pilot_player, pilot_player, d_seed)
        sc_b = 1.0 if w_b == 1 else (0.5 if w_b < 0 else 0.0)
        if w_b == 1:
            wins += 1
        elif w_b == 0:
            losses += 1
        else:
            draws += 1

        pair_scores.append(0.5 * (sc_a + sc_b))

    mean_wr, ci_lo, ci_hi = paired_winrate_ci95(pair_scores, seed=base_seed ^ salt)
    return {
        "pairs": num_pairs,
        "games": num_pairs * 2,
        "wins": wins,
        "losses": losses,
        "draws": draws,
        "deck_wr_pct": round(mean_wr * 100.0, 1),
        "deck_ci_low_pct": round(ci_lo * 100.0, 1),
        "deck_ci_high_pct": round(ci_hi * 100.0, 1),
        "deck_ci_half_pct": round(0.5 * (ci_hi - ci_lo) * 100.0, 1),
    }


def evaluate_head_to_head_paired(
    db: CardDB,
    challenger_brain: Any,
    champion_brain: Any,
    decks: List[List[int]],
    num_pairs: int = 100,
    base_seed: int = 20261126,
    early_stop_sprt: bool = True,
    min_pairs: int = 32,
    eng: Optional[Any] = None,
) -> Dict[str, Any]:
    """
    Direct Paired Mirror Challenger vs Champion gate (AlphaGo Zero / Stockfish style).
    Uses optional paired-Wilson / SPRT early stopping so clear wins or clear regressions
    terminate rapidly while close battles run full `num_pairs` (e.g. 100 pairs = 200 games).
    """
    from engine.battle_engine import BattleEngine

    if eng is None:
        eng = BattleEngine(db)
    p_chal = FrozenBrainPlayer(challenger_brain)
    p_cham = FrozenBrainPlayer(champion_brain)

    num_pairs = max(2, int(num_pairs))
    min_pairs = min(num_pairs, max(8, int(min_pairs)))
    n_decks = len(decks)
    pair_scores: List[float] = []
    wins = losses = draws = 0
    decision = "inconclusive"

    for p_idx in range(num_pairs):
        dk = decks[p_idx % n_decks]
        d_seed = deal_seed(base_seed, 77711, p_idx)

        w_a = _play_single_game(eng, dk, dk, p_chal, p_cham, d_seed)
        sc_a = 1.0 if w_a == 0 else (0.5 if w_a < 0 else 0.0)
        wins += int(w_a == 0)
        losses += int(w_a == 1)
        draws += int(w_a < 0)

        w_b = _play_single_game(eng, dk, dk, p_cham, p_chal, d_seed)
        sc_b = 1.0 if w_b == 1 else (0.5 if w_b < 0 else 0.0)
        wins += int(w_b == 1)
        losses += int(w_b == 0)
        draws += int(w_b < 0)

        pair_scores.append(0.5 * (sc_a + sc_b))

        if early_stop_sprt and (p_idx + 1) >= min_pairs and ((p_idx + 1) % 16 == 0):
            mean_wr, lo, hi = paired_winrate_ci95(pair_scores, seed=base_seed + p_idx)
            if lo > 0.505:
                decision = "accept_strong"
                break
            if hi < 0.485:
                decision = "reject_regression"
                break

    mean_wr, lo, hi = paired_winrate_ci95(pair_scores, seed=base_seed ^ 77711)
    if decision == "inconclusive":
        if lo >= 0.50 or (mean_wr >= 0.54 and len(pair_scores) >= 40):
            decision = "accept_strong"
        elif hi < 0.50:
            decision = "reject_regression"
        else:
            decision = "neutral"

    return {
        "pairs": len(pair_scores),
        "games": len(pair_scores) * 2,
        "wins": wins,
        "losses": losses,
        "draws": draws,
        "wr_pct": round(mean_wr * 100.0, 1),
        "ci_low_pct": round(lo * 100.0, 1),
        "ci_high_pct": round(hi * 100.0, 1),
        "decision": decision,
        "accepted": decision == "accept_strong",
        "regressed": decision == "reject_regression",
    }


# ======================================================================
# 4. Statistical Confidence Intervals & Anchored Bradley-Terry Elo Solver
# ======================================================================
def _wilson_ci95(successes: float, n: int) -> Tuple[float, float]:
    if n <= 0:
        return 0.0, 1.0
    z = 1.96
    p = max(0.0, min(1.0, successes / float(n)))
    denom = 1.0 + (z * z) / n
    center = (p + (z * z) / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * n)) / n)) / denom
    return max(0.0, center - half), min(1.0, center + half)


def paired_winrate_ci95(pair_scores: Sequence[float], seed: int = 2026, n_boot: int = 500) -> Tuple[float, float, float]:
    """
    Computes `(mean_wr, ci_low, ci_high)` on pair-level duplicate-bridge scores.
    Uses deterministic pair-level bootstrap blended safely with Wilson bounds at 0%/100% extremes.
    """
    arr = np.asarray(pair_scores, dtype=np.float64)
    n_p = int(arr.size)
    if n_p == 0:
        return 0.5, 0.0, 1.0

    mean_wr = float(arr.mean())
    w_lo, w_hi = _wilson_ci95(mean_wr * (2 * n_p), 2 * n_p)
    if n_p < 4:
        return mean_wr, w_lo, w_hi

    rng = np.random.default_rng(int(seed) & 0xFFFFFFFF)
    idx = rng.integers(0, n_p, size=(n_boot, n_p))
    boot_means = arr[idx].mean(axis=1)
    b_lo = float(np.percentile(boot_means, 2.5))
    b_hi = float(np.percentile(boot_means, 97.5))

    # Guard degenerate zero-variance extremes (e.g. 100% or 0% across all pairs) using Wilson
    if float(arr.std()) < 1e-6:
        return mean_wr, w_lo, w_hi
    return mean_wr, max(0.0, min(b_lo, mean_wr)), min(1.0, max(b_hi, mean_wr))


def _solve_bt_elo_point(anchor_records: Sequence[Tuple[float, float, float]]) -> float:
    """
    Solves 1D Anchored Maximum Likelihood Elo (`anchor_records` = list of `(anchor_elo, wins_sum, n_games)`).
    Includes tiny Gaussian prior `N(1300, sigma=600)` so 0%/100% sweeps remain cleanly bounded.
    """
    prior_mu = 1300.0
    prior_prec = 1.0 / (600.0 * 600.0)
    ln10_400 = math.log(10.0) / 400.0

    def grad(r: float) -> float:
        g = -(r - prior_mu) * prior_prec
        for a_elo, w_sum, n_g in anchor_records:
            exp_p = 1.0 / (1.0 + 10.0 ** ((a_elo - r) / 400.0))
            g += (w_sum - n_g * exp_p) * ln10_400
        return g

    lo, hi = 400.0, 2600.0
    for _ in range(42):
        mid = 0.5 * (lo + hi)
        if grad(mid) > 0.0:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def solve_anchored_elo_with_ci(
    anchor_pair_results: Sequence[Tuple[float, Sequence[float]]],
    seed: int = 20261126,
    n_boot: int = 400,
) -> Dict[str, float]:
    """
    Computes Anchored Bradley-Terry Elo (`elo`, `elo_low`, `elo_high`, `elo_ci_half`)
    via pair-level bootstrap across all fixed ruler anchors simultaneously.
    """
    valid = [(float(a_elo), np.asarray(ps, dtype=np.float64)) for a_elo, ps in anchor_pair_results if len(ps) > 0]
    if not valid:
        return {"elo": 1000.0, "elo_low": 800.0, "elo_high": 1200.0, "elo_ci_half": 200.0}

    pt_recs = [(a_elo, float(arr.sum() * 2.0), float(arr.size * 2.0)) for a_elo, arr in valid]
    elo_point = _solve_bt_elo_point(pt_recs)

    rng = np.random.default_rng(int(seed) & 0xFFFFFFFF)
    boots = np.empty(n_boot, dtype=np.float64)
    for b in range(n_boot):
        b_recs = []
        for a_elo, arr in valid:
            n_p = int(arr.size)
            sample = arr[rng.integers(0, n_p, size=n_p)]
            b_recs.append((a_elo, float(sample.sum() * 2.0), float(n_p * 2.0)))
        boots[b] = _solve_bt_elo_point(b_recs)

    e_lo = float(np.percentile(boots, 2.5))
    e_hi = float(np.percentile(boots, 97.5))

    # Guard tiny/degenerate variance (e.g., all 100% wins across small sample)
    total_games = sum(int(arr.size) * 2 for _, arr in valid)
    min_half = max(12.0, 260.0 / math.sqrt(max(4, total_games)))
    if (e_hi - e_lo) * 0.5 < min_half:
        e_lo = elo_point - min_half
        e_hi = elo_point + min_half

    return {
        "elo": round(elo_point, 1),
        "elo_low": round(min(e_lo, elo_point), 1),
        "elo_high": round(max(e_hi, elo_point), 1),
        "elo_ci_half": round(0.5 * (max(e_hi, elo_point) - min(e_lo, elo_point)), 1),
    }


def elo_to_display_iq(elo: float) -> float:
    """Smooth monotonic 0..100 mapping from Combat Elo for backward-compatible progress bars."""
    # 1000 Elo -> 25%, 1200 -> 45%, 1400 -> 65%, 1550 -> 80%, 1750+ -> 100%
    return round(max(0.0, min(100.0, (float(elo) - 750.0) / 10.0)), 1)


# ======================================================================
# 5. Frozen Anchor Management (`benchmarks/anchors/anchor_gen1/`)
# ======================================================================
def load_frozen_anchor(db: CardDB, anchor_dir: str = ANCHOR_GEN1_DIR) -> Optional[Dict[str, Any]]:
    """Loads frozen Anchor metadata and read-only `ModelBrain` if frozen on disk."""
    meta_p = os.path.join(anchor_dir, "anchor_meta.json")
    pt_p = os.path.join(anchor_dir, "brain.pt")
    if not (os.path.isfile(meta_p) and os.path.isfile(pt_p)):
        return None
    try:
        with open(meta_p, "r", encoding="utf-8") as f:
            meta = json.load(f)
        import torch
        from engine.ai_brain import ModelBrain

        brain = ModelBrain(str(meta.get("source_model_id", "anchor_gen1")), db)
        ckpt = torch.load(pt_p, map_location="cpu", weights_only=False)
        ModelBrain._load_fighter_weights_compat(brain.fighter, ckpt["fighter"])
        brain.matches_trained = int(ckpt.get("matches_trained", meta.get("matches_trained", 0)))
        anc_deck: List[int] = []
        dk_p = os.path.join(anchor_dir, "settled_deck.json")
        if os.path.isfile(dk_p):
            try:
                with open(dk_p, "r", encoding="utf-8") as df:
                    anc_deck = extract_settled_deck_ids(json.load(df), expected_len=DECK_SIZE)
            except Exception:
                pass
        return {
            "meta": meta,
            "brain": brain,
            "player": FrozenBrainPlayer(brain),
            "deck": anc_deck,
            "elo": float(meta.get("anchored_elo", 1450.0)),
            "name": str(meta.get("anchor_name", "Anchor-Gen1")),
            "source_model_id": str(meta.get("source_model_id", "")),
        }
    except Exception:
        return None


def freeze_anchor_from_model(
    db: CardDB,
    saved_models_dir: str,
    model_id: str,
    anchor_dir: str = ANCHOR_GEN1_DIR,
    anchor_name: str = "Anchor-Gen1",
    calib_pairs_per_bot: int = 100,
    seed: int = 20261126,
    progress_cb: Optional[Callable[[str], None]] = None,
) -> Dict[str, Any]:
    """
    Atomically copies a model's `brain.pt` & `settled_deck.json` into `benchmarks/anchors/<name>/`,
    calibrates its locked Elo ONCE against Random (1000), SmartHeuristic (1200), and OnePly (1400)
    over `calib_pairs_per_bot` paired canonical mirror deals per bot, and locks `anchor_meta.json`.
    NEVER modifies `saved_models_dir` (100% read-only safe even on live PC #2 `Y:\\`).
    """
    import torch
    from engine.ai_brain import ModelBrain

    src_pt = os.path.join(saved_models_dir, model_id, "brain.pt")
    src_dk = os.path.join(saved_models_dir, model_id, "settled_deck.json")
    if not os.path.isfile(src_pt):
        raise FileNotFoundError(f"Cannot freeze anchor: missing {src_pt}")

    os.makedirs(anchor_dir, exist_ok=True)
    dst_pt = os.path.join(anchor_dir, "brain.pt")
    dst_dk = os.path.join(anchor_dir, "settled_deck.json")

    # Lock-safe atomic read copy (handles live PC #2 writes gracefully)
    for src, dst in ((src_pt, dst_pt), (src_dk, dst_dk)):
        if not os.path.isfile(src):
            continue
        tmp = dst + f".{os.getpid()}.tmp"
        for attempt in range(8):
            try:
                shutil.copy2(src, tmp)
                os.replace(tmp, dst)
                break
            except PermissionError:
                if attempt == 7:
                    raise
                time.sleep(0.08)

    # Load from the FROZEN local copy so calibration matches frozen bytes bit-for-bit!
    ckpt = torch.load(dst_pt, map_location="cpu", weights_only=False)
    brain = ModelBrain(model_id, db)
    ModelBrain._load_fighter_weights_compat(brain.fighter, ckpt["fighter"])
    brain.matches_trained = int(ckpt.get("matches_trained", 0))
    player = FrozenBrainPlayer(brain)

    canon = ensure_canonical_decks(db)
    canon_decks = [canon["decks"][k] for k in canon["deck_names"]]

    if progress_cb:
        progress_cb(f"معايرة {anchor_name} ({model_id}) ضد العشوائي...")
    r_rand = play_paired_mirror_series(
        db, player, lambda r: RandomLegalPlayer(r), canon_decks,
        num_pairs=max(20, calib_pairs_per_bot // 2), base_seed=seed, opp_salt=101,
    )
    if progress_cb:
        progress_cb(f"معايرة {anchor_name} ({model_id}) ضد SmartHeuristic الحتمي...")
    r_heur = play_paired_mirror_series(
        db, player, lambda _r: SmartHeuristicPlayer(db, deterministic=True), canon_decks,
        num_pairs=calib_pairs_per_bot, base_seed=seed, opp_salt=202,
    )
    if progress_cb:
        progress_cb(f"معايرة {anchor_name} ({model_id}) ضد OnePly Tactical Bot...")
    r_1ply = play_paired_mirror_series(
        db, player, lambda _r: OnePlyTacticalPlayer(db), canon_decks,
        num_pairs=calib_pairs_per_bot, base_seed=seed, opp_salt=303,
    )

    elo_res = solve_anchored_elo_with_ci(
        [
            (ELO_RANDOM, r_rand["pair_scores"]),
            (ELO_HEURISTIC, r_heur["pair_scores"]),
            (ELO_ONE_PLY, r_1ply["pair_scores"]),
        ],
        seed=seed,
    )

    sha = hashlib.sha256(open(dst_pt, "rb").read()).hexdigest()[:16]
    meta = {
        "version": RULER_VERSION,
        "anchor_name": anchor_name,
        "source_model_id": model_id,
        "source_dir": os.path.abspath(saved_models_dir),
        "matches_trained": int(brain.matches_trained),
        "frozen_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "brain_sha256_16": sha,
        "canonical_sha256_16": canon["sha256_16"],
        "anchored_elo": float(elo_res["elo"]),
        "elo_low": float(elo_res["elo_low"]),
        "elo_high": float(elo_res["elo_high"]),
        "elo_ci_half": float(elo_res["elo_ci_half"]),
        "calib_vs_random_wr": r_rand["wr_pct"],
        "calib_vs_heuristic_wr": r_heur["wr_pct"],
        "calib_vs_oneply_wr": r_1ply["wr_pct"],
        "calib_games_total": int(r_rand["games"] + r_heur["games"] + r_1ply["games"]),
    }
    meta_p = os.path.join(anchor_dir, "anchor_meta.json")
    tmp_m = meta_p + f".{os.getpid()}.tmp"
    with open(tmp_m, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)
    os.replace(tmp_m, meta_p)
    return meta


# ======================================================================
# 6. Zero-Variance Tactical Puzzle Suite (0.0% Eval Noise Diagnostic)
# ======================================================================
def ensure_tactical_puzzles(
    db: CardDB,
    path: str = PUZZLES_PATH,
    num_puzzles: int = 120,
    seed: int = 20261126,
) -> Dict[str, Any]:
    """
    Builds (once) a fixed library of `num_puzzles` real mid/late-game tactical positions
    labeled by `OnePlyTacticalPlayer` where the optimal move clearly beats the median move.
    Evaluating any FighterNet across all puzzles takes <0.05s with 0.0% variance!
    """
    if os.path.isfile(path):
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict) and isinstance(data.get("puzzles"), list) and len(data["puzzles"]) >= 40:
            return data

    from engine.battle_engine import BattleEngine

    canon = ensure_canonical_decks(db)
    canon_decks = [canon["decks"][k] for k in canon["deck_names"]]
    heur = SmartHeuristicPlayer(db, deterministic=True)
    oneply = OnePlyTacticalPlayer(db, max_candidates=14)
    eng = BattleEngine(db)
    puzzles: List[Dict[str, Any]] = []

    game_idx = 0
    while len(puzzles) < num_puzzles and game_idx < 80:
        dk = canon_decks[game_idx % len(canon_decks)]
        d_seed = deal_seed(seed, 55501, game_idx)
        eng.reset(dk, dk, seed=d_seed)
        steps = 0
        captured_this_game = 0
        while not eng.done and steps < 280 and len(puzzles) < num_puzzles:
            s = eng.active
            lmask = eng.get_legal_mask(s)
            leg = np.flatnonzero(lmask)
            if captured_this_game < 3 and eng.turn >= 3 and len(leg) >= 4 and (steps % 5 == 2):
                # Evaluate all candidates with 1-Ply to see if there is a clear tactical best move
                cands = oneply._select_candidates(eng, s, leg)
                base_ns = 7919 + eng.turn * 131 + eng.actions_this_turn * 17 + s * 7
                vals: List[Tuple[float, int]] = []
                for a in cands:
                    sim = _clone_engine_fast(eng)
                    sim.rng.seed(base_ns + a * 31)
                    sim.step(a)
                    if sim.done or a == 0:
                        v = evaluate_board_position(sim, s)
                    else:
                        p_af = sim.players[s]
                        rm = min(8, p_af.mana + p_af.temp_mana)
                        hf = 1.0 if (rm >= 1 and len(p_af.hand) > 0) else 0.0
                        sim.step(0)
                        v = evaluate_board_position(sim, s) + rm * 2.2 + hf * 4.0
                    vals.append((v, a))
                vals.sort(key=lambda t: (-t[0], t[1]))
                if len(vals) >= 3:
                    best_v, best_a = vals[0]
                    med_v = vals[len(vals) // 2][0]
                    if (best_v - med_v) >= 24.0:
                        # Record all near-optimal actions (within 6 pts of best) as acceptable answers!
                        good_acts = [int(a) for v, a in vals if (best_v - v) <= 6.0]
                        puzzles.append({
                            "obs": [round(float(x), 4) for x in eng.get_obs(s).tolist()],
                            "legal": [int(a) for a in leg.tolist()],
                            "best_act": int(best_a),
                            "good_acts": good_acts,
                            "is_lethal": bool(best_v >= 50000.0),
                            "margin": round(float(best_v - med_v), 1),
                        })
                        captured_this_game += 1
            act = heur.select_action(eng, s, lmask)
            eng.step(act)
            steps += 1
        game_idx += 1

    payload = {
        "version": RULER_VERSION,
        "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "count": len(puzzles),
        "puzzles": puzzles,
    }
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + f".{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(payload, f, separators=(",", ":"))
    os.replace(tmp, path)
    return payload


def evaluate_tactical_puzzles(brain: Any, puzzle_suite: Dict[str, Any]) -> Dict[str, float]:
    """
    Zero-variance single-batch forward pass over fixed tactical puzzles (< 20ms on CPU!).
    Returns `puzzle_acc_pct`, `lethal_acc_pct`, and deterministic `entropy_pct`.
    """
    import torch

    puzzles = puzzle_suite.get("puzzles") or []
    if not puzzles:
        return {"puzzle_acc_pct": 0.0, "lethal_acc_pct": 0.0, "entropy_pct": 50.0}

    obs_mat = np.asarray([p["obs"] for p in puzzles], dtype=np.float32)
    with torch.no_grad():
        logits_all, _ = brain.fighter(torch.from_numpy(obs_mat))
        logits_np = logits_all.cpu().numpy()

    hits = 0
    lethal_tot = 0
    lethal_hits = 0
    ent_list: List[float] = []

    for i, pz in enumerate(puzzles):
        leg = pz["legal"]
        sub = logits_np[i, leg]
        sub_s = sub - np.max(sub)
        probs = np.exp(sub_s)
        probs /= max(1e-12, float(probs.sum()))
        chosen = int(leg[int(np.argmax(probs))])
        if chosen in pz["good_acts"]:
            hits += 1
        if pz.get("is_lethal"):
            lethal_tot += 1
            if chosen in pz["good_acts"]:
                lethal_hits += 1
        if len(leg) >= 3:
            ent = float(-np.sum(probs * np.log(np.clip(probs, 1e-9, 1.0))))
            ent_list.append(100.0 * ent / math.log(len(leg)))

    return {
        "puzzle_acc_pct": round(100.0 * hits / len(puzzles), 1),
        "lethal_acc_pct": round(100.0 * lethal_hits / lethal_tot, 1) if lethal_tot > 0 else 0.0,
        "entropy_pct": round(sum(ent_list) / len(ent_list), 1) if ent_list else 50.0,
    }
