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
import hashlib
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
from .deck_synergy_net import compute_deck_hash
from .master_fighter_v3 import FrozenMasterPlayerV3
from .roster_40 import ModelSpec, ROSTER_MAP, build_legal_card_mask, compute_style_score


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
    spec: Optional[ModelSpec],
    win_score: float,
    style_score: float,
    hp_diff_norm: float = 0.0,
) -> float:
    """
    Pure behavioral outcome objective (ZERO card forcing!):
      - Environment / Tribe / Free: Win Rate dominant + tiny +/-0.04 HP-margin gradient so
        struggling 0%-WR decks still receive smooth signal when getting closer to winning!
      - Blitz: win-only speed reward (`compute_style_score` is strictly 0.0 on loss).
      - Playstyle / Anomaly: winning is ALWAYS dominant (+0.72), plus live behavioral execution
        (+0.28 on win, +0.08 on loss), plus tiny +/-0.04 HP-margin tie-breaker.
      - Guarantee: even the worst WIN always strictly beats the best possible LOSS!
    """
    hp_margin = 0.04 * max(-1.0, min(1.0, float(hp_diff_norm)))
    if spec is None or spec.category not in ("Playstyle", "Anomaly", "Blitz"):
        base_obj = win_score
    elif spec.category == "Blitz":
        base_obj = 0.72 * win_score + (0.28 * style_score if win_score >= 0.99 else 0.0)
    else:
        style_w = 0.28 if win_score >= 0.99 else (0.14 if win_score >= 0.49 else 0.08)
        base_obj = 0.72 * win_score + style_w * style_score
    return float(max(0.0, min(1.0, 0.92 * base_obj + 0.04 + hp_margin)))


def _make_match_uid(
    phase: str,
    generation: int,
    round_idx: int,
    model_id: str,
    opp_name: str,
    deck_hash: str,
    opp_deck_hash: str,
    seat: int,
    d_seed: int,
) -> str:
    raw = f"{phase}|g{generation}|r{round_idx}|{model_id}|{opp_name}|{deck_hash}|{opp_deck_hash}|s{seat}|{d_seed}"
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:20]


def _resolve_opp_model_id(opp_name: str) -> str:
    """Extracts clean roster model_id from field opponent labels like 'gen2:env_fire' or 'hof_g1:style_alpha'."""
    s = str(opp_name or "")
    tail = s.split(":")[-1]
    if tail in ROSTER_MAP:
        return tail
    return s


def serialize_match_warehouse_record(
    res: Any,
    *,
    match_uid: str,
    tested_side: int,
    model_id: str,
    opp_name: str,
    deck_hash: str,
    opp_deck_hash: str,
    deal_seed_val: int,
    style_score: float,
    objective_score: float,
    phase: str,
    generation: int,
    round_idx: int,
    mutation_kind: str = "",
) -> Dict[str, Any]:
    """Builds a compact, lossless JSON record for every match stored in the Development Warehouse."""
    t_self = res.telemetry[tested_side]
    t_opp = res.telemetry[1 - tested_side]
    if res.winner == tested_side:
        outcome = "win"
    elif res.winner == (1 - tested_side):
        outcome = "loss"
    else:
        outcome = "draw"
    return {
        "match_uid": match_uid,
        "generation": int(generation),
        "round": int(round_idx),
        "phase": str(phase),
        "mutation_kind": str(mutation_kind or ""),
        "model_id": str(model_id),
        "opp_id": _resolve_opp_model_id(opp_name),
        "opp_label": str(opp_name),
        "seat": int(tested_side),
        "deal_seed": int(deal_seed_val),
        "deck_hash": str(deck_hash),
        "opp_deck_hash": str(opp_deck_hash),
        "outcome": outcome,
        "winner_side": int(res.winner),
        "win_reason": str(getattr(res, "win_reason", "")),
        "turns": int(res.turns),
        "hp_self": int(res.final_hp[tested_side]),
        "hp_opp": int(res.final_hp[1 - tested_side]),
        "style_score": round(float(style_score), 4),
        "objective_score": round(float(objective_score), 4),
        "telemetry": {
            "dmg_face": int(getattr(t_self, "dmg_to_commander", 0)),
            "dmg_monsters": int(getattr(t_self, "dmg_to_monsters", 0)),
            "dot_dmg": int(getattr(t_self, "dot_dmg_dealt", 0)),
            "healed": int(getattr(t_self, "hp_healed", 0)) + int(getattr(t_self, "def_healed", 0)),
            "reflect_dmg": int(getattr(t_self, "reflect_dmg_dealt", 0)),
            "kills": int(getattr(t_self, "monsters_killed", 0)),
            "spells_cast": int(getattr(t_self, "spells_cast", 0)),
            "actives_used": int(getattr(t_self, "actives_used", 0)),
            "sacrifices": int(getattr(t_self, "sacrifices_made", 0)),
            "cards_drawn": int(getattr(t_self, "cards_drawn", 0)),
            "tokens_spawned": int(getattr(t_self, "tokens_spawned", 0)),
            "revives_done": int(getattr(t_self, "revives_done", 0)),
            "disruptions": int(getattr(t_self, "disruptions_applied", 0)),
            "max_turn_dmg": int(getattr(t_self, "max_turn_dmg", 0)),
            "evo_s2": sorted(int(x) for x in (getattr(t_self, "evo_s2_cids", None) or [])),
            "evo_s3": sorted(int(x) for x in (getattr(t_self, "evo_s3_cids", None) or [])),
            "opp_kills": int(getattr(t_opp, "monsters_killed", 0)),
            "cards_drawn_ids": sorted(set(int(x) for x in (getattr(t_self, "cards_drawn_ids", None) or []) if int(x) > 0)),
            "cards_played_ids": sorted(set(int(x) for x in (getattr(t_self, "cards_played_ids", None) or []) if int(x) > 0)),
            "cards_sac_context": {
                str(k): [int(v) for v in val]
                for k, val in (getattr(t_self, "cards_sac_context", None) or {}).items()
            },
            "cards_unplayed_context": {
                str(k): [int(v) for v in val]
                for k, val in (getattr(t_self, "cards_unplayed_context", None) or {}).items()
            },
        },
    }


def _diff_deck_cards(base_deck: Sequence[int], cand_deck: Sequence[int]) -> Tuple[List[int], List[int]]:
    """Returns `(added_cids, removed_cids)` multiset difference between `base_deck` and `cand_deck`."""
    bc = Counter(int(x) for x in base_deck)
    cc = Counter(int(x) for x in cand_deck)
    added: List[int] = []
    removed: List[int] = []
    for k, v in cc.items():
        d = v - bc.get(k, 0)
        if d > 0:
            added.extend([int(k)] * d)
    for k, v in bc.items():
        d = v - cc.get(k, 0)
        if d > 0:
            removed.extend([int(k)] * d)
    return added, removed


def evaluate_deck_vs_field(
    db: CardDB,
    frozen_pilot: FrozenMasterPlayerV3,
    tested_deck: List[int],
    field_decks: List[Tuple[str, List[int]]],
    pairs_per_opponent: int,
    base_seed: int,
    eng: Optional[BattleEngine] = None,
    spec: Optional[ModelSpec] = None,
    *,
    collect_matches: bool = False,
    collect_stats_tuples: bool = False,
    match_meta: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Evaluates `tested_deck` piloted by the SAME Frozen MasterFighterV3 on BOTH sides
    against every opponent deck in `field_decks` using exact duplicate-bridge paired deals.

    When `collect_matches=True`, retains EVERY single match record (win/loss/telemetry/card waste)
    so ZERO internal development matches are ever lost!
    """
    if eng is None:
        eng = BattleEngine(db)
    meta = match_meta or {}
    m_phase = str(meta.get("phase", "eval"))
    m_gen = int(meta.get("generation", 0))
    m_round = int(meta.get("round_idx", 0))
    m_mut = str(meta.get("mutation_kind", ""))
    m_mid = str(meta.get("model_id") or (spec.model_id if spec is not None else "unknown"))
    tested_hash = compute_deck_hash(tested_deck)

    all_wr_scores: List[float] = []
    all_obj_scores: List[float] = []
    all_style_scores: List[float] = []
    per_opp_wr: Dict[str, float] = {}
    per_opp_obj: Dict[str, float] = {}
    match_records: List[Dict[str, Any]] = []
    stats_tuples: List[Tuple[Any, ...]] = []

    # Per-card contextual live telemetry (win outcome + play/hold/sacrifice decision context)
    card_drawn: Dict[int, int] = {}
    card_played: Dict[int, int] = {}
    card_obj_sum: Dict[int, float] = {}
    card_sac_playable: Dict[int, int] = {}
    card_sac_early_ramp: Dict[int, int] = {}
    card_playable_skipped: Dict[int, int] = {}
    card_mana_locked: Dict[int, int] = {}
    card_blocked: Dict[int, int] = {}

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
        for cid, sctx in (getattr(t, "cards_sac_context", None) or {}).items():
            if len(sctx) >= 4:
                card_sac_playable[cid] = card_sac_playable.get(cid, 0) + int(sctx[1])
                if int(sctx[1]) == 0 and int(sctx[3]) > 0:
                    card_sac_early_ramp[cid] = card_sac_early_ramp.get(cid, 0) + int(sctx[3])
        for cid, uctx in (getattr(t, "cards_unplayed_context", None) or {}).items():
            if len(uctx) >= 3:
                card_playable_skipped[cid] = card_playable_skipped.get(cid, 0) + int(uctx[0])
                card_mana_locked[cid] = card_mana_locked.get(cid, 0) + int(uctx[1])
                card_blocked[cid] = card_blocked.get(cid, 0) + int(uctx[2])

    for opp_idx, (opp_name, opp_deck) in enumerate(field_decks):
        opp_wr: List[float] = []
        opp_obj: List[float] = []
        opp_hash = compute_deck_hash(opp_deck) if (collect_matches or collect_stats_tuples) else ""
        opp_mid = _resolve_opp_model_id(opp_name)
        opp_spec = ROSTER_MAP.get(opp_mid)
        for p_idx in range(max(1, int(pairs_per_opponent))):
            d_seed = deal_seed(base_seed, 5000 + opp_idx * 97, p_idx)
            # Seat 0: tested_deck vs opp_deck
            w_a = play_single_game_v3(eng, tested_deck, opp_deck, frozen_pilot, frozen_pilot, d_seed)
            res_a = eng.get_result()
            sc_a = 1.0 if w_a == 0 else (0.5 if w_a < 0 else 0.0)
            st_a = compute_style_score(spec, res_a, 0) if spec is not None else 0.0
            hp_a = (res_a.final_hp[0] - res_a.final_hp[1]) / 500.0
            ob_a = _game_objective_score(spec, sc_a, st_a, hp_diff_norm=hp_a)
            _accum_card_telemetry(res_a, 0, ob_a)

            if collect_matches or collect_stats_tuples:
                uid_a = _make_match_uid(m_phase, m_gen, m_round, m_mid, opp_name, tested_hash, opp_hash, 0, d_seed)
                if collect_matches:
                    match_records.append(serialize_match_warehouse_record(
                        res_a,
                        match_uid=uid_a, tested_side=0, model_id=m_mid, opp_name=opp_name,
                        deck_hash=tested_hash, opp_deck_hash=opp_hash, deal_seed_val=d_seed,
                        style_score=st_a, objective_score=ob_a, phase=m_phase,
                        generation=m_gen, round_idx=m_round, mutation_kind=m_mut,
                    ))
                if collect_stats_tuples:
                    st_a_opp = compute_style_score(opp_spec, res_a, 1) if opp_spec is not None else 0.0
                    stats_tuples.append((m_mid, opp_mid, res_a, (st_a, st_a_opp), uid_a))

            # Seat 1: opp_deck vs tested_deck (EXACT SAME deal_seed!)
            w_b = play_single_game_v3(eng, opp_deck, tested_deck, frozen_pilot, frozen_pilot, d_seed)
            res_b = eng.get_result()
            sc_b = 1.0 if w_b == 1 else (0.5 if w_b < 0 else 0.0)
            st_b = compute_style_score(spec, res_b, 1) if spec is not None else 0.0
            hp_b = (res_b.final_hp[1] - res_b.final_hp[0]) / 500.0
            ob_b = _game_objective_score(spec, sc_b, st_b, hp_diff_norm=hp_b)
            _accum_card_telemetry(res_b, 1, ob_b)

            if collect_matches or collect_stats_tuples:
                uid_b = _make_match_uid(m_phase, m_gen, m_round, m_mid, opp_name, tested_hash, opp_hash, 1, d_seed)
                if collect_matches:
                    match_records.append(serialize_match_warehouse_record(
                        res_b,
                        match_uid=uid_b, tested_side=1, model_id=m_mid, opp_name=opp_name,
                        deck_hash=tested_hash, opp_deck_hash=opp_hash, deal_seed_val=d_seed,
                        style_score=st_b, objective_score=ob_b, phase=m_phase,
                        generation=m_gen, round_idx=m_round, mutation_kind=m_mut,
                    ))
                if collect_stats_tuples:
                    st_b_opp = compute_style_score(opp_spec, res_b, 0) if opp_spec is not None else 0.0
                    stats_tuples.append((opp_mid, m_mid, res_b, (st_b_opp, st_b), uid_b))

            ps_wr = 0.5 * (sc_a + sc_b)
            ps_obj = 0.5 * (ob_a + ob_b)
            opp_wr.append(ps_wr)
            opp_obj.append(ps_obj)
            all_wr_scores.append(ps_wr)
            all_obj_scores.append(ps_obj)
            all_style_scores.append(0.5 * (st_a + st_b))
        per_opp_wr[opp_name] = float(np.mean(opp_wr))
        per_opp_obj[opp_name] = float(np.mean(opp_obj))

    # Empirical-Bayes contextual per-card performance score [0..1]
    # Distinguishes early ramp sacrifices (benign) from playable-but-sacrificed/skipped cards.
    card_perf: Dict[int, float] = {}
    card_context: Dict[int, Dict[str, int]] = {}
    for cid in set(int(x) for x in tested_deck):
        dr = card_drawn.get(cid, 0)
        pl = card_played.get(cid, 0)
        sac_pl = card_sac_playable.get(cid, 0)
        sac_ramp = card_sac_early_ramp.get(cid, 0)
        skp = card_playable_skipped.get(cid, 0)
        mlk = card_mana_locked.get(cid, 0)
        blk = card_blocked.get(cid, 0)
        drawn_perf = (card_obj_sum.get(cid, 0.0) + 2.0 * 0.50) / (dr + 2.0)
        play_ratio = (pl + 0.5 * sac_ramp + 1.0) / (dr + 2.0)
        waste_pen = min(0.18, (sac_pl * 0.04 + skp * 0.02 + blk * 0.02) / max(1, dr + 1))
        card_perf[cid] = round(max(0.0, min(1.0, 0.72 * drawn_perf + 0.28 * play_ratio - waste_pen)), 4)
        card_context[cid] = {
            "drawn": dr,
            "played": pl,
            "sac_playable": sac_pl,
            "sac_early_ramp": sac_ramp,
            "playable_skipped": skp,
            "mana_locked": mlk,
            "blocked": blk,
        }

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
        "card_context": card_context,
        "games_count": len(all_wr_scores) * 2,
        "deck_hash": tested_hash,
        "match_records": match_records,
        "stats_tuples": stats_tuples,
    }


def paired_difference_accept(
    cand_scores: Sequence[float],
    base_scores: Sequence[float],
    cand_fitness: float,
    base_fitness: float,
    min_fitness_delta: float = 0.005,
    require_ci_positive: bool = True,
    ci_quantile: float = 0.05,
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
    q_gate = float(np.quantile(b_means, max(0.01, min(0.49, float(ci_quantile)))))
    q05 = float(np.quantile(b_means, 0.05))
    q025 = float(np.quantile(b_means, 0.025))
    q975 = float(np.quantile(b_means, 0.975))

    accepted = (fit_delta >= min_fitness_delta) and ((q_gate > 0.0) if require_ci_positive else (mean_d > 0.0))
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
        self.settled_wr_pct: float = 0.0
        self.history: List[Dict[str, Any]] = []
        self.card_perf_scores: Dict[int, float] = {}  # EMA empirical performance per card ID in deck
        # 3-level per-card discovery tracking: seen_in_candidate / entered_match / impacted_match
        self.card_trial_count: Dict[int, Dict[str, int]] = {}

    def _record_card_trials(
        self,
        deck: Sequence[int],
        card_perf: Optional[Dict[Any, Any]] = None,
        card_context: Optional[Dict[Any, Any]] = None,
    ) -> None:
        """Tracks 3 distinct discovery levels per card: candidate appearance, match entry, and measurable impact."""
        uniq = set(int(c) for c in deck)
        perf_keys = {int(k) for k in (card_perf or {}).keys() if str(k).isdigit()}
        ctx_map = card_context or {}
        for cid in uniq:
            ent = self.card_trial_count.setdefault(
                cid, {"seen_in_candidate": 0, "entered_match": 0, "impacted_match": 0}
            )
            ent["seen_in_candidate"] += 1
            if cid in perf_keys or str(cid) in ctx_map or cid in ctx_map:
                ent["entered_match"] += 1
            cinfo = ctx_map.get(cid) or ctx_map.get(str(cid))
            pinfo = (card_perf or {}).get(cid) or (card_perf or {}).get(str(cid))
            has_impact = False
            if isinstance(pinfo, dict) and (int(pinfo.get("played", 0)) > 0 or int(pinfo.get("games", 0)) > 0):
                has_impact = True
            elif isinstance(pinfo, (int, float)) and abs(float(pinfo)) > 1e-6:
                has_impact = True
            elif isinstance(cinfo, dict) and int(cinfo.get("played", 0)) > 0:
                has_impact = True
            if has_impact:
                ent["impacted_match"] += 1

    def discovery_coverage_summary(self) -> Dict[str, Any]:
        """Returns independent 3-stage Card Discovery Coverage metrics across this model's legal pool."""
        tot = max(1, len(self.legal_pool))
        seen_c = sum(1 for cid in self.legal_pool if self.card_trial_count.get(cid, {}).get("seen_in_candidate", 0) > 0)
        entered_c = sum(1 for cid in self.legal_pool if self.card_trial_count.get(cid, {}).get("entered_match", 0) > 0)
        impacted_c = sum(1 for cid in self.legal_pool if self.card_trial_count.get(cid, {}).get("impacted_match", 0) > 0)
        return {
            "legal_pool_size": len(self.legal_pool),
            "seen_in_candidate_count": seen_c,
            "seen_in_candidate_pct": round(100.0 * seen_c / tot, 2),
            "entered_match_count": entered_c,
            "entered_match_pct": round(100.0 * entered_c / tot, 2),
            "impacted_match_count": impacted_c,
            "impacted_match_pct": round(100.0 * impacted_c / tot, 2),
        }

    def propose_package_swap(
        self,
        pkg_size: int = 3,
        ucb_map: Optional[Dict[int, float]] = None,
    ) -> List[int]:
        """
        Cohesive Package Swap (3-4 correlated cards sharing an element, tribe, or playstyle)
        to discover multi-card synergies that single-card swaps miss during cold start.
        Prioritizes under-trialed cards in `self.card_trial_count` while strictly preserving deck legality.
        """
        pkg_size = max(2, min(4, int(pkg_size)))
        cand = list(self.deck)
        cnts = Counter(cand)

        # Choose a synergy axis (element, tribe, or playstyle) that has >= pkg_size legal candidates not maxed out
        axis_choices = ["element", "tribe", "playstyle"]
        self.rng.shuffle(axis_choices)
        chosen_pkg: List[int] = []
        for axis in axis_choices:
            buckets: Dict[int, List[int]] = {}
            for cid in self.legal_pool:
                if cnts.get(cid, 0) >= MAX_COPIES:
                    continue
                cd = self.db.get(cid)
                if cd.type not in ("monster", "spell", "covenant"):
                    continue
                key_val = int(getattr(cd, axis, -1))
                if key_val < 0:
                    continue
                buckets.setdefault(key_val, []).append(cid)
            viable = [cards for cards in buckets.values() if len(cards) >= pkg_size]
            if not viable:
                continue
            pool_cards = self.rng.choice(viable)
            # Prioritize under-explored cards using card_trial_count + optional ucb_map
            pool_cards.sort(
                key=lambda cid: (
                    self.card_trial_count.get(cid, {}).get("seen_in_candidate", 0),
                    -(float(ucb_map.get(cid, 0.0)) if ucb_map else 0.0),
                    self.rng.random(),
                )
            )
            chosen_pkg = pool_cards[:pkg_size]
            break

        if not chosen_pkg:
            return self.propose_mutation(num_swaps=pkg_size, allow_free_ratios=True, ucb_map=ucb_map)

        # Evict lowest-performing replaceable non-leader/non-env slots first
        evict_idxs = [
            i for i, cid in enumerate(cand)
            if self.db.get(cid).type in ("monster", "spell", "covenant")
        ]
        if len(evict_idxs) < len(chosen_pkg):
            return self.propose_mutation(num_swaps=pkg_size, allow_free_ratios=True, ucb_map=ucb_map)
        evict_idxs.sort(key=lambda i: (self.card_perf_scores.get(cand[i], 0.5), self.rng.random()))
        for slot_i, new_cid in zip(evict_idxs[: len(chosen_pkg)], chosen_pkg):
            old_cid = cand[slot_i]
            if cnts.get(new_cid, 0) < MAX_COPIES:
                cnts[old_cid] -= 1
                cand[slot_i] = new_cid
                cnts[new_cid] = cnts.get(new_cid, 0) + 1

        ok, _ = validate_deck_40(cand, self.spec, self.db, self.forbidden_ids, self.free_excluded_ids)
        if ok:
            return cand
        return self.propose_mutation(num_swaps=pkg_size, allow_free_ratios=True, ucb_map=ucb_map)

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

    def _pick_drop_index(
        self,
        cand: List[int],
        smart_evict_prob: float = 0.70,
        synergy_net: Optional[Any] = None,
    ) -> int:
        """
        Targets weaker in-context cards using real match telemetry + optional DeckSynergyNet
        in-deck predictions, balanced with uniform exploration.
        """
        if self.rng.random() < smart_evict_prob and (self.card_perf_scores or synergy_net is not None):
            pred_map = {}
            if synergy_net is not None:
                try:
                    pred_map = synergy_net.predict_in_deck_card_values(
                        cand, self.db, model_id=self.spec.model_id, category=self.spec.category
                    )
                except TypeError:
                    pred_map = synergy_net.predict_in_deck_card_values(cand, self.db)
            weights = []
            for cid in cand:
                emp = self.card_perf_scores.get(cid)
                prd = pred_map.get(cid)
                if emp is not None and prd is not None:
                    score = 0.65 * float(emp) + 0.35 * float(prd)
                elif emp is not None:
                    score = float(emp)
                elif prd is not None:
                    score = float(prd)
                else:
                    score = 0.50
                weights.append(max(0.04, 1.0 - score) ** 2.5)
            return self.rng.choices(range(len(cand)), weights=weights, k=1)[0]
        return self.rng.randrange(len(cand))

    def _pick_replacement_cid(
        self,
        cand: List[int],
        eligible: List[int],
        drop_card: CardDef,
        synergy_net: Optional[Any] = None,
        ucb_map: Optional[Dict[int, float]] = None,
        explore_rate: float = 0.35,
    ) -> int:
        if not eligible:
            return drop_card.id
        # Adaptive exploration vs neural+UCB ranking
        if synergy_net is not None and self.rng.random() >= explore_rate:
            try:
                tot, _, _ = synergy_net.score_candidates_for_deck(
                    cand, eligible, self.db, model_id=self.spec.model_id, category=self.spec.category
                )
            except TypeError:
                tot, _, _ = synergy_net.score_candidates_for_deck(cand, eligible, self.db)
            if ucb_map:
                ucb_arr = np.array([float(ucb_map.get(int(c), 0.0)) for c in eligible], dtype=np.float32)
                combined = tot + 0.35 * ucb_arr
            else:
                combined = tot
            top_k = min(16, len(eligible))
            top_idx = np.argpartition(combined, -top_k)[-top_k:]
            top_scores = combined[top_idx]
            # Softmax sample from top-k so we don't deterministically repeat one card
            logits = (top_scores - float(np.max(top_scores))) * 3.0
            probs = np.exp(np.clip(logits, -20.0, 0.0))
            probs = probs / max(1e-8, float(probs.sum()))
            chosen_local = int(self.rng.choices(range(top_k), weights=probs.tolist(), k=1)[0])
            return int(eligible[int(top_idx[chosen_local])])

        # Pure / UCB-weighted exploration (with optional mana-neighbor variety)
        pool = eligible
        if drop_card.type in ("monster", "spell") and self.rng.random() < 0.40:
            near = [cid for cid in eligible if abs(self.db.get(cid).mana - drop_card.mana) <= 1]
            if near:
                pool = near
        if ucb_map and self.rng.random() < 0.65:
            wts = [max(0.1, 1.0 + float(ucb_map.get(int(c), 0.0))) for c in pool]
            return int(self.rng.choices(pool, weights=wts, k=1)[0])
        return int(self.rng.choice(pool))

    def _update_card_perf(self, perf_map: Optional[Dict[int, float]]) -> None:
        if not perf_map:
            return
        for cid, val in perf_map.items():
            prev = self.card_perf_scores.get(cid)
            self.card_perf_scores[cid] = float(val) if prev is None else (0.55 * float(val) + 0.45 * prev)

    def propose_mutation(
        self,
        num_swaps: int = 2,
        smart_evict_prob: float = 0.70,
        allow_free_ratios: bool = True,
        synergy_net: Optional[Any] = None,
        ucb_map: Optional[Dict[int, float]] = None,
        explore_rate: float = 0.35,
    ) -> List[int]:
        """
        Proposes a strictly legal 40-card neighbor deck:
          - Supports free category ratios within actual legal game rules (no hardcoded ratio cage!)
          - Correlated multi-card swaps re-score in updated deck context for combo discovery
          - Guided by DeckSynergyNet + UCB exploration with adaptive explore_rate
        """
        cand = list(self.deck)
        cnts = Counter(cand)
        smart_p = max(0.25, min(0.90, 1.0 - float(explore_rate)))

        for _ in range(max(1, num_swaps)):
            drop_idx = self._pick_drop_index(cand, smart_evict_prob=smart_p, synergy_net=synergy_net)
            drop_cid = cand[drop_idx]
            drop_card: CardDef = self.db.get(drop_cid)

            if allow_free_ratios and self.rng.random() < 0.45:
                pool = self.legal_pool
            elif self.rng.random() < 0.70:
                pool = self.legal_by_type.get(drop_card.type, self.legal_pool)
            else:
                pool = self.legal_pool

            eligible = [
                cid for cid in pool
                if cid != drop_cid and cnts.get(cid, 0) < MAX_COPIES
            ]
            if not eligible:
                continue

            add_cid = self._pick_replacement_cid(
                cand, eligible, drop_card, synergy_net=synergy_net, ucb_map=ucb_map, explore_rate=explore_rate
            )
            cnts[drop_cid] -= 1
            if cnts[drop_cid] <= 0:
                del cnts[drop_cid]
            cnts[add_cid] = cnts.get(add_cid, 0) + 1
            cand[drop_idx] = add_cid

        ok, msg = validate_deck_40(cand, self.spec, self.db, self.forbidden_ids, self.free_excluded_ids)
        if not ok:
            raise RuntimeError(f"Mutation produced illegal deck for {self.spec.model_id}: {msg}")
        return cand

    def propose_framework_mutation(
        self,
        joint: bool = True,
        synergy_net: Optional[Any] = None,
        ucb_map: Optional[Dict[int, float]] = None,
        explore_rate: float = 0.35,
    ) -> List[int]:
        """Tests Leader, Environment, or Covenant changes solo or paired with 1-2 correlated cards."""
        cand = list(self.deck)
        cnts = Counter(cand)
        fw_indices = [i for i, cid in enumerate(cand) if self.db.get(cid).type in ("leader", "environment", "covenant")]
        if fw_indices:
            drop_idx = self.rng.choice(fw_indices)
        else:
            drop_idx = self._pick_drop_index(cand, smart_evict_prob=0.75, synergy_net=synergy_net)
        drop_cid = cand[drop_idx]
        drop_card = self.db.get(drop_cid)
        target_type = drop_card.type if drop_card.type in ("leader", "environment", "covenant") else self.rng.choice(["leader", "environment", "covenant"])
        pool = self.legal_by_type.get(target_type, []) or self.legal_pool
        eligible = [cid for cid in pool if cid != drop_cid and cnts.get(cid, 0) < MAX_COPIES]
        if eligible:
            add_cid = self._pick_replacement_cid(
                cand, eligible, drop_card, synergy_net=synergy_net, ucb_map=ucb_map, explore_rate=explore_rate
            )
            cnts[drop_cid] -= 1
            if cnts[drop_cid] <= 0:
                del cnts[drop_cid]
            cnts[add_cid] = cnts.get(add_cid, 0) + 1
            cand[drop_idx] = add_cid

        if joint:
            # Follow up with 1-2 correlated card swaps in the NEW Leader/Env/Covenant context
            n_follow = self.rng.choice([1, 2])
            for _ in range(n_follow):
                d_idx = self._pick_drop_index(cand, smart_evict_prob=0.70, synergy_net=synergy_net)
                d_cid = cand[d_idx]
                d_card = self.db.get(d_cid)
                elig = [cid for cid in self.legal_pool if cid != d_cid and cnts.get(cid, 0) < MAX_COPIES]
                if not elig:
                    continue
                a_cid = self._pick_replacement_cid(
                    cand, elig, d_card, synergy_net=synergy_net, ucb_map=ucb_map, explore_rate=max(0.15, explore_rate * 0.7)
                )
                cnts[d_cid] -= 1
                if cnts[d_cid] <= 0:
                    del cnts[d_cid]
                cnts[a_cid] = cnts.get(a_cid, 0) + 1
                cand[d_idx] = a_cid

        ok, msg = validate_deck_40(cand, self.spec, self.db, self.forbidden_ids, self.free_excluded_ids)
        if not ok:
            raise RuntimeError(f"Framework mutation produced illegal deck for {self.spec.model_id}: {msg}")
        return cand

    def propose_copy_consolidation(self, synergy_net: Optional[Any] = None) -> List[int]:
        """Tests 1-copy vs 2-copy: doubles a strong 1x card (replacing weakest slot) or splits a weak 2x."""
        cand = list(self.deck)
        cnts = Counter(cand)
        singles = [cid for cid, c in cnts.items() if c == 1 and cid in set(self.legal_pool)]
        if singles:
            singles.sort(key=lambda c: float(self.card_perf_scores.get(c, 0.5)), reverse=True)
            top_pool = singles[: max(1, min(5, len(singles)))]
            boost_cid = self.rng.choice(top_pool)
            drop_idx = self._pick_drop_index(cand, smart_evict_prob=0.85, synergy_net=synergy_net)
            if cand[drop_idx] != boost_cid:
                cand[drop_idx] = boost_cid
        ok, msg = validate_deck_40(cand, self.spec, self.db, self.forbidden_ids, self.free_excluded_ids)
        if not ok:
            raise RuntimeError(f"Copy consolidation illegal deck for {self.spec.model_id}: {msg}")
        return cand

    def propose_redraft_rescue(self, num_weak_swaps: int = 5) -> List[int]:
        """
        Re-Draft Rescue candidate for struggling decks (`WR < 25%`):
        Re-rolls the Leader & Covenant PLUS swaps `num_weak_swaps` lowest-performing slots
        strictly inside `self.legal_pool`, letting weak decks escape bad initial drafts.
        """
        cand = list(self.deck)
        cnts = Counter(cand)

        for idx_s, cid in enumerate(cand):
            ct = self.db.get(cid).type
            if ct in ("leader", "covenant"):
                pool = [x for x in self.legal_by_type.get(ct, []) if x != cid and cnts.get(x, 0) < MAX_COPIES]
                if pool:
                    pick = self.rng.choice(pool)
                    cnts[cid] -= 1
                    if cnts[cid] <= 0:
                        del cnts[cid]
                    cnts[pick] = cnts.get(pick, 0) + 1
                    cand[idx_s] = pick

        for _ in range(max(2, int(num_weak_swaps))):
            drop_idx = self._pick_drop_index(cand, smart_evict_prob=0.85)
            drop_cid = cand[drop_idx]
            drop_card = self.db.get(drop_cid)
            pool = self.legal_pool if self.rng.random() < 0.50 else self.legal_by_type.get(drop_card.type, self.legal_pool)
            eligible = [cid for cid in pool if cid != drop_cid and cnts.get(cid, 0) < MAX_COPIES]
            if not eligible:
                continue
            add_cid = self.rng.choice(eligible)
            cnts[drop_cid] -= 1
            if cnts[drop_cid] <= 0:
                del cnts[drop_cid]
            cnts[add_cid] = cnts.get(add_cid, 0) + 1
            cand[drop_idx] = add_cid

        ok, msg = validate_deck_40(cand, self.spec, self.db, self.forbidden_ids, self.free_excluded_ids)
        if not ok:
            raise RuntimeError(f"Rescue mutation produced illegal deck for {self.spec.model_id}: {msg}")
        return cand

    def _generate_diverse_candidates_labeled(
        self,
        num_candidates: int,
        struggling: bool,
        synergy_net: Optional[Any] = None,
        ucb_map: Optional[Dict[int, float]] = None,
        explore_rate: float = 0.35,
    ) -> List[Tuple[str, List[int]]]:
        """Generates 10-12 diverse, deduplicated `(mutation_kind, deck)` candidates across all mutation families."""
        n_tgt = max(1, int(num_candidates))
        cands: List[Tuple[str, List[int]]] = []
        seen: Set[Tuple[int, ...]] = {tuple(sorted(self.deck))}

        def _try_add(m_kind: str, dk: List[int]) -> None:
            sig = tuple(sorted(dk))
            if sig not in seen:
                seen.add(sig)
                cands.append((m_kind, dk))

        # Portfolio of mutation operators: 1-swap, cohesive 3-4 card package swaps, 2-4 correlated combo swaps,
        # framework solo/joint (Leader/Env/Cov), 2-copy consolidation, and UCB exploration.
        plan = [
            ("single_guided", 1),
            ("single_guided", 1),
            ("package_swap", 3),
            ("combo_2_4", 2),
            ("package_swap", 4),
            ("fw_solo", 1),
            ("fw_joint", 1),
            ("copy_consol", 1),
            ("explore_free", 2),
            ("explore_free", 1),
            ("combo_2_4", 3),
            ("fw_joint", 1),
        ]
        if struggling:
            plan[0] = ("rescue", 5)
            plan[8] = ("explore_free", 4)

        guard = 0
        idx = 0
        while len(cands) < n_tgt and guard < n_tgt * 4:
            guard += 1
            kind, arg = plan[idx % len(plan)]
            idx += 1
            if kind == "rescue":
                dk = self.propose_redraft_rescue(num_weak_swaps=arg)
            elif kind == "package_swap":
                dk = self.propose_package_swap(pkg_size=arg, ucb_map=ucb_map)
            elif kind == "single_guided":
                dk = self.propose_mutation(
                    num_swaps=1, allow_free_ratios=True,
                    synergy_net=synergy_net, ucb_map=ucb_map, explore_rate=explore_rate * 0.65,
                )
            elif kind == "combo_2_4":
                dk = self.propose_mutation(
                    num_swaps=arg, allow_free_ratios=True,
                    synergy_net=synergy_net, ucb_map=ucb_map, explore_rate=explore_rate,
                )
            elif kind == "fw_solo":
                dk = self.propose_framework_mutation(
                    joint=False, synergy_net=synergy_net, ucb_map=ucb_map, explore_rate=explore_rate,
                )
            elif kind == "fw_joint":
                dk = self.propose_framework_mutation(
                    joint=True, synergy_net=synergy_net, ucb_map=ucb_map, explore_rate=explore_rate,
                )
            elif kind == "copy_consol":
                dk = self.propose_copy_consolidation(synergy_net=synergy_net)
            else:
                dk = self.propose_mutation(
                    num_swaps=arg, allow_free_ratios=True,
                    synergy_net=None, ucb_map=ucb_map, explore_rate=1.0,
                )
            _try_add(kind, dk)

        return cands

    def _generate_diverse_candidates(
        self,
        num_candidates: int,
        struggling: bool,
        synergy_net: Optional[Any] = None,
        ucb_map: Optional[Dict[int, float]] = None,
        explore_rate: float = 0.35,
    ) -> List[List[int]]:
        """Backward-compatible wrapper returning candidate deck lists."""
        return [
            dk for _, dk in self._generate_diverse_candidates_labeled(
                num_candidates=num_candidates,
                struggling=struggling,
                synergy_net=synergy_net,
                ucb_map=ucb_map,
                explore_rate=explore_rate,
            )
        ]

    def evolve_one_round(
        self,
        frozen_pilot: FrozenMasterPlayerV3,
        field_decks: List[Tuple[str, List[int]]],
        num_candidates: int = 10,
        pairs_per_opponent: int = 4,
        base_seed: int = 20261202,
        min_fitness_delta: float = 0.005,
        require_ci_positive: bool = True,
        patience_to_settle: int = 4,
        eng: Optional[BattleEngine] = None,
        synergy_net: Optional[Any] = None,
        ucb_map: Optional[Dict[int, float]] = None,
        explore_rate: float = 0.35,
        screen_pairs_per_opponent: int = 1,
        top_k_confirm: int = 2,
        allow_settle: bool = True,
        generation: int = 0,
        round_idx: int = 0,
        collect_dev_data: bool = False,
    ) -> Dict[str, Any]:
        """
        2-Stage Fair Candidate Evaluation with ZERO data loss:
          Stage 1 (Screening): Screens all 10-12 diverse candidates + logs EVERY candidate & match
                               into Stage-1 learning observations + Development Warehouse.
          Stage 2 (Confirm):   Advances Top-2 finalists to full `pairs_per_opponent` + Paired Bootstrap CI,
                               logging exact accept/reject reasons and card waste context.
        """
        if eng is None:
            eng = BattleEngine(self.db)

        # Snapshot original base deck BEFORE any mutation acceptance (prevents base/cand label mismatch!)
        orig_base_deck = list(self.deck)
        orig_base_hash = compute_deck_hash(orig_base_deck)

        base_eval = evaluate_deck_vs_field(
            self.db,
            frozen_pilot,
            orig_base_deck,
            field_decks,
            pairs_per_opponent,
            base_seed,
            eng=eng,
            spec=self.spec,
            collect_matches=collect_dev_data,
            collect_stats_tuples=collect_dev_data,
            match_meta={
                "phase": "base_eval",
                "generation": generation,
                "round_idx": round_idx,
                "model_id": self.spec.model_id,
                "mutation_kind": "incumbent",
            },
        )
        self._update_card_perf(base_eval.get("card_perf"))

        dev_match_records: List[Dict[str, Any]] = list(base_eval.get("match_records") or [])
        dev_stats_tuples: List[Tuple[Any, ...]] = list(base_eval.get("stats_tuples") or [])

        struggling = float(base_eval["mean_wr"]) < 0.40
        ci_q = 0.15 if struggling else 0.05
        eff_patience = max(int(patience_to_settle) * 2, 8) if struggling else int(patience_to_settle)

        labeled_cands = self._generate_diverse_candidates_labeled(
            num_candidates=num_candidates,
            struggling=struggling,
            synergy_net=synergy_net,
            ucb_map=ucb_map,
            explore_rate=explore_rate,
        )

        # Stage 1: Fair screening of ALL 10-12 candidates — retain ALL results for learning & Candidate Analytics!
        use_two_stage = (len(labeled_cands) > max(1, top_k_confirm)) and (pairs_per_opponent > screen_pairs_per_opponent)
        stage1_observations: List[Dict[str, Any]] = []
        stage1_by_ci: Dict[int, Dict[str, Any]] = {}
        finalist_indices: Set[int] = set()

        if use_two_stage:
            screen_seed = base_seed + 9101
            scr_results: List[Tuple[float, int, str, List[int], Dict[str, Any]]] = []
            for ci, (m_kind, dk) in enumerate(labeled_cands):
                s_ev = evaluate_deck_vs_field(
                    self.db,
                    frozen_pilot,
                    dk,
                    field_decks,
                    screen_pairs_per_opponent,
                    screen_seed,
                    eng=eng,
                    spec=self.spec,
                    collect_matches=collect_dev_data,
                    collect_stats_tuples=collect_dev_data,
                    match_meta={
                        "phase": "stage1_screen",
                        "generation": generation,
                        "round_idx": round_idx,
                        "model_id": self.spec.model_id,
                        "mutation_kind": m_kind,
                    },
                )
                dev_match_records.extend(s_ev.get("match_records") or [])
                dev_stats_tuples.extend(s_ev.get("stats_tuples") or [])
                self._record_card_trials(dk, s_ev.get("card_perf"), s_ev.get("card_context"))
                scr_results.append((float(s_ev["fitness"]), ci, m_kind, dk, s_ev))

            scr_results.sort(key=lambda x: -x[0])
            top_slice = scr_results[: max(1, top_k_confirm)]
            finalist_indices = {ci for _, ci, _, _, _ in top_slice}
            finalists: List[Tuple[int, str, List[int]]] = [(ci, mk, dk) for _, ci, mk, dk, _ in top_slice]

            for fit_v, ci, m_kind, dk, s_ev in scr_results:
                added, removed = _diff_deck_cards(orig_base_deck, dk)
                dk_hash = str(s_ev.get("deck_hash") or compute_deck_hash(dk))
                s1_uid = f"s1|g{generation}|r{round_idx}|{self.spec.model_id}|{dk_hash}|{screen_seed}"
                obs_item = {
                    "base": orig_base_deck,
                    "cand": list(dk),
                    "deck_hash": dk_hash,
                    "model_id": self.spec.model_id,
                    "category": self.spec.category,
                    "phase": "stage1_screen",
                    "games_count": int(s_ev.get("games_count", len(field_decks) * screen_pairs_per_opponent * 2)),
                    "generation": int(generation),
                    "mutation_kind": m_kind,
                    "delta_fitness": float(s_ev["fitness"] - base_eval["fitness"]),
                    "cand_fitness": float(s_ev["fitness"]),
                    "cand_wr": float(s_ev["mean_wr"]),
                    "cand_card_perf": dict(s_ev.get("card_perf") or {}),
                    "cand_card_context": dict(s_ev.get("card_context") or {}),
                    "added": added,
                    "removed": removed,
                    "advanced_to_stage2": (ci in finalist_indices),
                    "eval_uid": s1_uid,
                }
                stage1_observations.append(obs_item)
                stage1_by_ci[ci] = obs_item
        else:
            finalists = [(ci, mk, dk) for ci, (mk, dk) in enumerate(labeled_cands)]
            finalist_indices = {ci for ci, _, _ in finalists}

        # Stage 2: Full statistical confirmation on identical paired deals
        best_cand = None
        best_eval = None
        best_decision = None
        best_ci = -1
        swap_observations: List[Dict[str, Any]] = []
        stage2_by_ci: Dict[int, Dict[str, Any]] = {}

        for rank_i, (ci, m_kind, cand_deck) in enumerate(finalists):
            c_eval = evaluate_deck_vs_field(
                self.db,
                frozen_pilot,
                cand_deck,
                field_decks,
                pairs_per_opponent,
                base_seed,
                eng=eng,
                spec=self.spec,
                collect_matches=collect_dev_data,
                collect_stats_tuples=collect_dev_data,
                match_meta={
                    "phase": "stage2_confirm",
                    "generation": generation,
                    "round_idx": round_idx,
                    "model_id": self.spec.model_id,
                    "mutation_kind": m_kind,
                },
            )
            dev_match_records.extend(c_eval.get("match_records") or [])
            dev_stats_tuples.extend(c_eval.get("stats_tuples") or [])

            acc, dec = paired_difference_accept(
                c_eval["pair_scores"],
                base_eval["pair_scores"],
                c_eval["fitness"],
                base_eval["fitness"],
                min_fitness_delta=min_fitness_delta,
                require_ci_positive=require_ci_positive,
                ci_quantile=ci_q,
                seed=base_seed + rank_i * 31,
            )
            added, removed = _diff_deck_cards(orig_base_deck, cand_deck)
            dk_hash = str(c_eval.get("deck_hash") or compute_deck_hash(cand_deck))
            s2_uid = f"s2|g{generation}|r{round_idx}|{self.spec.model_id}|{dk_hash}|{base_seed}"
            fit_delta = float(c_eval["fitness"] - base_eval["fitness"])
            if acc:
                rej_reason = ""
            elif fit_delta < min_fitness_delta:
                rej_reason = "below_min_fitness_delta"
            else:
                rej_reason = "ci_not_positive"

            sw_rec = {
                "base": orig_base_deck,
                "cand": list(cand_deck),
                "deck_hash": dk_hash,
                "model_id": self.spec.model_id,
                "category": self.spec.category,
                "phase": "stage2_confirm",
                "games_count": int(c_eval.get("games_count", len(field_decks) * pairs_per_opponent * 2)),
                "generation": int(generation),
                "mutation_kind": m_kind,
                "delta_fitness": fit_delta,
                "cand_fitness": float(c_eval["fitness"]),
                "cand_wr": float(c_eval["mean_wr"]),
                "cand_card_perf": dict(c_eval.get("card_perf") or {}),
                "cand_card_context": dict(c_eval.get("card_context") or {}),
                "added": added,
                "removed": removed,
                "accepted": bool(acc),
                "reject_reason": rej_reason,
                "decision": dec,
                "eval_uid": s2_uid,
            }
            swap_observations.append(sw_rec)
            stage2_by_ci[ci] = sw_rec
            if acc and (best_eval is None or c_eval["fitness"] > best_eval["fitness"]):
                best_cand = cand_deck
                best_eval = c_eval
                best_decision = dec
                best_ci = ci

        # Mark only the actual winning candidate as final accepted (others in Stage 2 that passed CI were beaten by best)
        for ci, sw_rec in stage2_by_ci.items():
            if sw_rec["accepted"] and ci != best_ci:
                sw_rec["accepted"] = False
                sw_rec["reject_reason"] = "outperformed_by_better_finalist"

        # Assemble complete Candidate Deck Analytics records for ALL 10-12 tested candidates
        candidate_records: List[Dict[str, Any]] = []
        for ci, (m_kind, dk) in enumerate(labeled_cands):
            s1 = stage1_by_ci.get(ci)
            s2 = stage2_by_ci.get(ci)
            added, removed = _diff_deck_cards(orig_base_deck, dk)
            dk_hash = (s2 or s1 or {}).get("deck_hash") or compute_deck_hash(dk)
            cctx = (s2 or s1 or {}).get("cand_card_context") or {}
            # Summarize aggregate card waste across the candidate's games
            tot_sac_pl = sum(int(v.get("sac_playable", 0)) for v in cctx.values())
            tot_mlk = sum(int(v.get("mana_locked", 0)) for v in cctx.values())
            tot_skp = sum(int(v.get("playable_skipped", 0)) for v in cctx.values())
            tot_blk = sum(int(v.get("blocked", 0)) for v in cctx.values())
            if s2 is not None:
                is_acc = bool(s2["accepted"])
                reason = "accepted" if is_acc else str(s2["reject_reason"])
            else:
                is_acc = False
                reason = "eliminated_stage1_screen"
            candidate_records.append({
                "generation": int(generation),
                "round": int(round_idx),
                "model_id": self.spec.model_id,
                "category": self.spec.category,
                "parent_hash": orig_base_hash,
                "deck_hash": dk_hash,
                "mutation_kind": m_kind,
                "added_cards": added,
                "removed_cards": removed,
                "base_fitness_pct": round(float(base_eval["fitness"]) * 100.0, 2),
                "base_wr_pct": round(float(base_eval["mean_wr"]) * 100.0, 2),
                "stage1_fitness_pct": round(float(s1["cand_fitness"]) * 100.0, 2) if s1 else None,
                "stage1_wr_pct": round(float(s1["cand_wr"]) * 100.0, 2) if s1 else None,
                "advanced_to_stage2": (s2 is not None),
                "stage2_fitness_pct": round(float(s2["cand_fitness"]) * 100.0, 2) if s2 else None,
                "stage2_wr_pct": round(float(s2["cand_wr"]) * 100.0, 2) if s2 else None,
                "delta_fitness_pct": round(
                    float((s2["delta_fitness"] if s2 else (s1["delta_fitness"] if s1 else 0.0))) * 100.0, 2
                ),
                "accepted": is_acc,
                "reject_reason": reason,
                "waste_totals": {
                    "sac_playable": tot_sac_pl,
                    "mana_locked": tot_mlk,
                    "playable_skipped": tot_skp,
                    "blocked": tot_blk,
                },
                "card_context": cctx,
            })

        if best_cand is not None and best_eval is not None and best_decision is not None:
            self.deck = best_cand
            self.stale_rounds = 0
            self.settled = False
            final_eval = best_eval
            self._update_card_perf(best_eval.get("card_perf"))
            accepted = True
        else:
            self.stale_rounds += 1
            if allow_settle and self.stale_rounds >= eff_patience:
                self.settled = True
                self.settled_wr_pct = float(base_eval["mean_wr_pct"])
            final_eval = base_eval
            accepted = False
            best_decision = {"accepted": False, "fitness_delta_pct": 0.0, "wr_delta_pct": 0.0}

        settled_quality = (
            ("competitive" if float(final_eval["mean_wr_pct"]) >= 40.0 else "weak_ceiling")
            if self.settled else "evolving"
        )
        base_uid = f"base|g{generation}|r{round_idx}|{self.spec.model_id}|{orig_base_hash}|{base_seed}"
        rec = {
            "model_id": self.spec.model_id,
            "category": self.spec.category,
            "accepted": accepted,
            "settled": self.settled,
            "settled_quality": settled_quality,
            "stale_rounds": self.stale_rounds,
            "mean_wr_pct": final_eval["mean_wr_pct"],
            "worst_matchup_pct": final_eval["worst_matchup_pct"],
            "style_mastery_pct": final_eval.get("style_mastery_pct", 0.0),
            "fitness_pct": final_eval["fitness_pct"],
            "ci95_2s_pct": final_eval["ci95_2s_pct"],
            "decision": best_decision,
            "screened_count": len(labeled_cands),
            "confirmed_count": len(finalists),
            "orig_base_deck": orig_base_deck,
            "orig_base_hash": orig_base_hash,
            "base_eval_uid": base_uid,
            "base_games_count": int(base_eval.get("games_count", len(field_decks) * pairs_per_opponent * 2)),
            "base_fitness": float(base_eval["fitness"]),
            "base_wr": float(base_eval["mean_wr"]),
            "base_card_perf": dict(base_eval.get("card_perf") or {}),
            "base_card_context": dict(base_eval.get("card_context") or {}),
            "card_discovery_coverage": self.discovery_coverage_summary(),
            "stage1_observations": stage1_observations,
            "swap_observations": swap_observations,
            "candidate_records": candidate_records,
            "dev_match_records": dev_match_records,
            "dev_stats_tuples": dev_stats_tuples,
        }
        self.history.append(rec)
        return rec


# ======================================================================
# League Diversity Metrics & Historical Best-Deck Archive
# ======================================================================
def compute_league_diversity_metrics(
    decks_by_model: Dict[str, Sequence[int]],
    db: CardDB,
    similarity_cluster_threshold: float = 0.65,
) -> Dict[str, Any]:
    """
    Measures real diversity across evolved league models:
      - Deck Similarity (mean & max pairwise Jaccard over card multisets)
      - Card Diversity (unique cards used across all models)
      - Archetype Diversity (unique Leaders, Covenants, Environments, and distinct deck clusters)
    """
    mids = sorted(decks_by_model.keys())
    if not mids:
        return {
            "models_count": 0,
            "avg_deck_similarity_pct": 0.0,
            "max_deck_similarity_pct": 0.0,
            "unique_cards_used": 0,
            "card_diversity_pct": 0.0,
            "unique_leaders_used": 0,
            "unique_covenants_used": 0,
            "unique_environments_used": 0,
            "effective_distinct_archetypes": 0,
        }

    sets_by_m = {m: set(int(c) for c in decks_by_model[m]) for m in mids}
    all_used: Set[int] = set()
    leaders_u: Set[int] = set()
    covs_u: Set[int] = set()
    envs_u: Set[int] = set()
    for s in sets_by_m.values():
        all_used.update(s)
        for cid in s:
            if 0 < cid <= db.num_cards:
                ct = db.get(cid).type
                if ct == "leader":
                    leaders_u.add(cid)
                elif ct == "covenant":
                    covs_u.add(cid)
                elif ct == "environment":
                    envs_u.add(cid)

    jaccards: List[float] = []
    for i in range(len(mids)):
        si = sets_by_m[mids[i]]
        for j in range(i + 1, len(mids)):
            sj = sets_by_m[mids[j]]
            union = len(si | sj)
            jaccards.append((len(si & sj) / union) if union > 0 else 0.0)

    # Greedy distinct archetype clusters (decks with Jaccard >= threshold merge into same cluster)
    cluster_reps: List[Set[int]] = []
    for m in mids:
        sm = sets_by_m[m]
        merged = False
        for rep in cluster_reps:
            u_sz = len(sm | rep)
            if u_sz > 0 and (len(sm & rep) / u_sz) >= similarity_cluster_threshold:
                merged = True
                break
        if not merged:
            cluster_reps.append(sm)

    return {
        "models_count": len(mids),
        "avg_deck_similarity_pct": round(100.0 * float(np.mean(jaccards)), 2) if jaccards else 0.0,
        "max_deck_similarity_pct": round(100.0 * float(np.max(jaccards)), 2) if jaccards else 0.0,
        "unique_cards_used": len(all_used),
        "card_diversity_pct": round(100.0 * len(all_used) / max(1, db.num_cards), 2),
        "unique_leaders_used": len(leaders_u),
        "unique_covenants_used": len(covs_u),
        "unique_environments_used": len(envs_u),
        "effective_distinct_archetypes": len(cluster_reps),
    }


def append_deck_archive(
    archive_path: str,
    generation: int,
    decks_by_model: Dict[str, Sequence[int]],
    metrics_by_model: Optional[Dict[str, Dict[str, Any]]] = None,
    max_generations_kept: int = 50,
) -> None:
    """Persists a historical archive of each generation's best decks across models without overwriting prior gens."""
    import time as _t
    os.makedirs(os.path.dirname(os.path.abspath(archive_path)), exist_ok=True)
    history: List[Dict[str, Any]] = []
    if os.path.isfile(archive_path):
        try:
            with open(archive_path, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            if isinstance(loaded, list):
                history = loaded
        except Exception:
            history = []

    entry = {
        "generation": int(generation),
        "timestamp": _t.strftime("%Y-%m-%d %H:%M:%S"),
        "decks": {
            mid: {
                "deck": [int(c) for c in dk],
                "hash": compute_deck_hash(dk),
                "metrics": dict((metrics_by_model or {}).get(mid) or {}),
            }
            for mid, dk in sorted(decks_by_model.items())
        },
    }
    history = [h for h in history if int(h.get("generation", -1)) != int(generation)]
    history.append(entry)
    if len(history) > max_generations_kept:
        history = history[-max_generations_kept:]
    tmp = f"{archive_path}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=2)
    os.replace(tmp, archive_path)
