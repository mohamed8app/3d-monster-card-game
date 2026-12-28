# -*- coding: utf-8 -*-
"""
Arena_Lab_V2 — Open Meta 20-Model Free League (100% Isolated)
=============================================================
A completely independent, file- and data-isolated 20-model unrestricted league
(`open_01 .. open_20`) designed to measure true general competitive card power:

1. ZERO Restrictions & Full Overlap Allowed:
   - All 20 models (`open_01 .. open_20`) can freely pick ANY of the 1,500 cards
     (40-card deck, max 2 copies per card), with NO element, tribe, playstyle,
     or disjoint-exclusion locks.
2. Anti-Echo-Chamber Startup:
   - Each model starts from a distinct, diverse random 40-card deck generated
     with its own seed and randomized mana/type template so models do NOT begin
     with identical monsters.
   - Trains a brand-new `DeckSynergyNet` from scratch (ZERO inherited weights
     from the 42-model league's `synergy_net_v4.pt`).
3. Frozen Master Fighter V3:
   - All matches are piloted by the exact same frozen `MasterFighterV3` with
     SHA-256 weight-integrity verification.
4. Built-in Top-20 Staple Ablation / Swap Test:
   - After final generation (or via `--ablation-only`), swaps each of the Top-20
     most-picked cards with a median-strength replacement of the same type &
     mana cost across identical duplicate-bridge seeds to separate genuine
     broken carries from "passengers".
5. 100% Directory Isolation:
   - NEVER touches `logs_v3/`, `logs_v3_dev/`, `logs_v3_candidates/`,
     `logs/v3_deck_league/`, `saved_models_v3_decks/`, or `benchmarks/Gen20_Benchmark/`.
   - Writes ONLY to:
       * `saved_models_open_meta/`
       * `logs_open_meta/`
       * `logs_open_meta_league/`
"""

from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import math
import os
import random
import shutil
import sys
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

import numpy as np
import torch

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from engine.battle_engine import BattleEngine
from engine.card_model import DECK_SIZE, MAX_COPIES, CardDB, get_card_db
from engine.deck_builder_v3 import (
    DeckBuilderV3,
    append_deck_archive,
    compute_league_diversity_metrics,
    evaluate_deck_vs_field,
    play_single_game_v3,
)
from engine.deck_synergy_net import (
    DeckExperienceStore,
    DeckSynergyNet,
    compute_deck_hash,
    load_synergy_net_compat,
    train_synergy_net,
)
from engine.master_fighter_v3 import (
    CardCatalogEncoderV3,
    FrozenMasterPlayerV3,
    MasterFighterV3,
    compute_model_state_sha256,
)
from engine.roster_40 import ModelSpec, build_legal_card_mask, compute_style_score
from trainer.deck_league_v3 import load_frozen_master_v3
from trainer.stats_store import StatsStore, extract_settled_deck_ids


OPEN_META_COUNT = 20
OPEN_META_SPECS: List[ModelSpec] = [
    ModelSpec(
        model_id=f"open_{i:02d}",
        display_name=f"Open Meta #{i:02d} (Free)",
        category="Free",
        sub_index=(i - 1) % 10,
        short_desc="Unrestricted Open Meta 20-Model Free League — full 1,500-card pool, overlap allowed.",
        required_card_id=0,
    )
    for i in range(1, OPEN_META_COUNT + 1)
]
OPEN_META_MAP: Dict[str, ModelSpec] = {s.model_id: s for s in OPEN_META_SPECS}
OPEN_META_IDS: List[str] = [s.model_id for s in OPEN_META_SPECS]


def _disable_windows_console_quickedit() -> None:
    """Prevents Windows console QuickEdit clicks from freezing stdout."""
    if os.name != "nt":
        return
    try:
        kernel32 = ctypes.windll.kernel32
        h_in = kernel32.GetStdHandle(-10)  # STD_INPUT_HANDLE
        mode = ctypes.c_uint32()
        if kernel32.GetConsoleMode(h_in, ctypes.byref(mode)):
            # Clear ENABLE_QUICK_EDIT_MODE (0x0040), keep ENABLE_EXTENDED_FLAGS (0x0080)
            new_mode = (mode.value & ~0x0040) | 0x0080
            kernel32.SetConsoleMode(h_in, new_mode)
    except Exception:
        pass


def _atomic_write_json(path: str, data: Any, indent: int = 2) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=indent)
    for _ in range(8):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            time.sleep(0.05)
    shutil.copyfile(tmp, path)
    try:
        os.remove(tmp)
    except OSError:
        pass


def _wilson_ci95(wins_equiv: float, n: int) -> Tuple[float, float, float]:
    if n <= 0:
        return 0.0, 100.0, 50.0
    z = 1.959963984540054
    p = max(0.0, min(1.0, float(wins_equiv) / float(n)))
    z2 = z * z
    denom = 1.0 + z2 / float(n)
    center = (p + z2 / (2.0 * float(n))) / denom
    half = (z / denom) * math.sqrt((p * (1.0 - p)) / float(n) + z2 / (4.0 * float(n) * float(n)))
    lo = max(0.0, (center - half) * 100.0)
    hi = min(100.0, (center + half) * 100.0)
    return round(lo, 2), round(hi, 2), round(half * 100.0, 2)


def _deck_jaccard(d1: Sequence[int], d2: Sequence[int]) -> float:
    s1 = set(int(x) for x in d1)
    s2 = set(int(x) for x in d2)
    u = len(s1 | s2)
    return (len(s1 & s2) / float(u)) if u > 0 else 0.0


def build_diverse_random_open_deck(
    db: CardDB,
    model_index: int,
    seed: int,
) -> List[int]:
    """
    Generates a valid, distinct random 40-card deck (max 2 copies/card) for
    `open_01 .. open_20` using 20 varied randomized templates (aggro curve,
    midrange, heavy control, spell-focused, high-DEF fortress, random element
    tilt, random tribe tilt, pure uniform random) so NO two models start with
    the same monsters or fall into an early echo chamber.
    """
    rng = random.Random(int(seed) + model_index * 7919)
    all_cids = sorted(db.cards.keys())

    monsters_low = [cid for cid in all_cids if db.cards[cid].type == "monster" and not db.cards[cid].is_barrier and db.cards[cid].mana <= 2]
    monsters_mid = [cid for cid in all_cids if db.cards[cid].type == "monster" and not db.cards[cid].is_barrier and 3 <= db.cards[cid].mana <= 4]
    monsters_high = [cid for cid in all_cids if db.cards[cid].type == "monster" and not db.cards[cid].is_barrier and db.cards[cid].mana >= 5]
    barriers = [cid for cid in all_cids if db.cards[cid].type == "monster" and db.cards[cid].is_barrier]
    spells = [cid for cid in all_cids if db.cards[cid].type == "spell"]
    leaders = [cid for cid in all_cids if db.cards[cid].type == "leader"]
    covenants = [cid for cid in all_cids if db.cards[cid].type == "covenant"]
    envs = [cid for cid in all_cids if db.cards[cid].type == "environment"]

    # 5 diverse macro-archetype templates rotated across the 20 models
    archetype_idx = model_index % 5
    # Optional soft element/tribe flavor on half the models for maximum initial spread
    elem_bias = (model_index % 10) if (model_index % 2 == 0) else -1
    tribe_bias = ((model_index // 2) % 10) if (model_index % 2 == 1) else -1

    if archetype_idx == 0:
        # Fast Aggro / Tempo random
        quotas = (13, 9, 3, 1, 10, 1, 2, 1)
    elif archetype_idx == 1:
        # Balanced Midrange random
        quotas = (9, 10, 6, 2, 9, 1, 2, 1)
    elif archetype_idx == 2:
        # Heavy Control / Fortress random
        quotas = (6, 8, 9, 4, 9, 1, 2, 1)
    elif archetype_idx == 3:
        # Spell & Trickster heavy random
        quotas = (8, 7, 4, 2, 15, 1, 2, 1)
    else:
        # Pure Uniform Wildcard random
        quotas = (9, 9, 7, 2, 9, 1, 2, 1)

    q_low, q_mid, q_high, q_bar, q_sp, q_ld, q_cov, q_env = quotas
    deck: List[int] = []
    counts: Dict[int, int] = {}

    def _pick_from(pool: List[int], k: int, allow_bias: bool = False) -> None:
        if not pool or k <= 0:
            return
        candidates = list(pool)
        if allow_bias and (elem_bias >= 0 or tribe_bias >= 0):
            fav = [
                cid for cid in candidates
                if (elem_bias >= 0 and db.cards[cid].element == elem_bias)
                or (tribe_bias >= 0 and db.cards[cid].tribe == tribe_bias)
            ]
            # 60% from flavor pool, 40% from global pool to avoid narrow monocultures
            n_fav = int(round(k * 0.6))
            for sub_pool, sub_k in ((fav, n_fav), (candidates, k - n_fav)):
                if not sub_pool or sub_k <= 0:
                    continue
                rng.shuffle(sub_pool)
                added = 0
                for cid in sub_pool:
                    if added >= sub_k or len(deck) >= DECK_SIZE:
                        break
                    if counts.get(cid, 0) < MAX_COPIES:
                        # Randomly take 1 or 2 copies (35% chance of 2x)
                        take = 2 if (rng.random() < 0.35 and counts.get(cid, 0) == 0 and added + 2 <= sub_k and len(deck) + 2 <= DECK_SIZE) else 1
                        for _ in range(take):
                            deck.append(cid)
                            counts[cid] = counts.get(cid, 0) + 1
                            added += 1
            return

        rng.shuffle(candidates)
        added = 0
        for cid in candidates:
            if added >= k or len(deck) >= DECK_SIZE:
                break
            if counts.get(cid, 0) < MAX_COPIES:
                take = 2 if (rng.random() < 0.30 and counts.get(cid, 0) == 0 and added + 2 <= k and len(deck) + 2 <= DECK_SIZE) else 1
                for _ in range(take):
                    deck.append(cid)
                    counts[cid] = counts.get(cid, 0) + 1
                    added += 1

    _pick_from(monsters_low, q_low, allow_bias=True)
    _pick_from(monsters_mid, q_mid, allow_bias=True)
    _pick_from(monsters_high, q_high, allow_bias=True)
    _pick_from(barriers, q_bar, allow_bias=False)
    _pick_from(spells, q_sp, allow_bias=False)
    _pick_from(leaders, q_ld, allow_bias=False)
    _pick_from(covenants, q_cov, allow_bias=False)
    _pick_from(envs, q_env, allow_bias=False)

    # Top up to exact DECK_SIZE if short
    if len(deck) < DECK_SIZE:
        rem = list(all_cids)
        rng.shuffle(rem)
        for cid in rem:
            if len(deck) >= DECK_SIZE:
                break
            if counts.get(cid, 0) < MAX_COPIES:
                deck.append(cid)
                counts[cid] = counts.get(cid, 0) + 1

    deck = deck[:DECK_SIZE]
    deck.sort()
    return deck


# =============================================================================
# Multiprocessing Worker Globals & Tasks (Isolated for Open Meta 20)
# =============================================================================
_OM_DB: Optional[CardDB] = None
_OM_PILOT: Optional[FrozenMasterPlayerV3] = None
_OM_ENG: Optional[BattleEngine] = None
_OM_SYN: Optional[DeckSynergyNet] = None


def _om_worker_init(
    state_dict_cpu: Dict[str, torch.Tensor],
    synergy_state_cpu: Optional[Dict[str, torch.Tensor]] = None,
) -> None:
    global _OM_DB, _OM_PILOT, _OM_ENG, _OM_SYN
    os.environ["OMP_NUM_THREADS"] = "1"
    os.environ["MKL_NUM_THREADS"] = "1"
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    try:
        torch.set_num_threads(1)
    except Exception:
        pass
    if os.name == "nt":
        try:
            handle = ctypes.windll.kernel32.GetCurrentProcess()
            ctypes.windll.kernel32.SetPriorityClass(handle, 0x00004000)  # BELOW_NORMAL
        except Exception:
            pass
    _OM_DB = get_card_db()
    catalog = CardCatalogEncoderV3(_OM_DB)
    model = MasterFighterV3(catalog)
    model.load_state_dict(state_dict_cpu)
    _OM_PILOT = FrozenMasterPlayerV3(model, db=_OM_DB, deterministic=True)
    _OM_ENG = BattleEngine(_OM_DB)
    _OM_SYN = DeckSynergyNet(catalog)
    if synergy_state_cpu is not None:
        try:
            _OM_SYN.load_state_dict(synergy_state_cpu, strict=False)
        except Exception:
            pass
    _OM_SYN.eval()
    _OM_SYN.refresh_card_cache()


def _om_evolve_model_task(payload: Dict[str, Any]) -> Dict[str, Any]:
    assert _OM_DB is not None and _OM_PILOT is not None and _OM_ENG is not None
    mid = str(payload["model_id"])
    spec = OPEN_META_MAP[mid]
    builder = DeckBuilderV3(
        spec=spec,
        db=_OM_DB,
        initial_deck=list(payload["deck"]),
        free_excluded_ids=None,  # FULL OVERLAP ALLOWED — ZERO DISJOINT LOCKS!
        exclude_holdout=False,
        seed=int(payload["builder_seed"]),
    )
    builder.stale_rounds = int(payload["stale_rounds"])
    builder.settled = bool(payload["settled"])
    builder.card_perf_scores = dict(payload.get("card_perf_scores") or {})

    field_decks = payload["field_decks"]
    gen = int(payload["generation"])
    m_idx = int(payload["m_idx"])
    base_cfg_seed = int(payload["cfg_seed"])
    use_syn = _OM_SYN if bool(payload.get("use_synergy_net", False)) else None
    ucb_map = payload.get("ucb_map")
    explore_rate = float(payload.get("explore_rate", 0.35))

    r_seed = base_cfg_seed + gen * 100003 + m_idx * 997
    last_rec = builder.evolve_one_round(
        frozen_pilot=_OM_PILOT,
        field_decks=field_decks,
        num_candidates=int(payload["candidates_per_round"]),
        pairs_per_opponent=int(payload["pairs_per_opponent"]),
        base_seed=r_seed,
        min_fitness_delta=float(payload["min_fitness_delta"]),
        require_ci_positive=bool(payload["require_ci_positive"]),
        patience_to_settle=int(payload["patience_to_settle"]),
        eng=_OM_ENG,
        synergy_net=use_syn,
        ucb_map=ucb_map,
        explore_rate=explore_rate,
        screen_pairs_per_opponent=int(payload.get("screen_pairs_per_opponent", 1)),
        top_k_confirm=int(payload.get("top_k_confirm", 2)),
        allow_settle=bool(payload.get("allow_settle", False)),
        generation=gen,
        round_idx=0,
        collect_dev_data=False,
    )

    orig_dk = last_rec.pop("orig_base_deck", None) or list(builder.deck)
    round_obs = {
        "deck": list(orig_dk),
        "model_id": mid,
        "category": spec.category,
        "generation": gen,
        "round": 0,
        "base_fitness": last_rec.get("base_fitness", 0.5),
        "base_wr": last_rec.get("base_wr", 0.5),
        "base_card_perf": last_rec.pop("base_card_perf", {}),
        "base_card_context": last_rec.pop("base_card_context", {}),
        "base_games_count": int(last_rec.pop("base_games_count", 16)),
        "base_eval_uid": last_rec.pop("base_eval_uid", None),
        "stage1_observations": last_rec.pop("stage1_observations", []),
        "swap_observations": last_rec.pop("swap_observations", []),
    }
    # Strip heavy unused lists from worker return
    last_rec.pop("candidate_records", None)
    last_rec.pop("dev_match_records", None)
    last_rec.pop("dev_stats_tuples", None)

    return {
        "model_id": mid,
        "deck": list(builder.deck),
        "last_rec": last_rec,
        "stale_rounds": builder.stale_rounds,
        "settled": builder.settled,
        "card_perf_scores": dict(builder.card_perf_scores),
        "accepted": bool(last_rec.get("accepted", False)),
        "round_obs": round_obs,
    }


def _om_play_pairs_task(pairs: List[Tuple[str, List[int], str, List[int], int, str, str]]) -> List[Tuple[Any, ...]]:
    assert _OM_DB is not None and _OM_PILOT is not None and _OM_ENG is not None
    out: List[Tuple[Any, ...]] = []
    for mid_a, dk_a, mid_b, dk_b, d_seed, uid_a, uid_b in pairs:
        spec_a = OPEN_META_MAP.get(mid_a)
        spec_b = OPEN_META_MAP.get(mid_b)
        play_single_game_v3(_OM_ENG, dk_a, dk_b, _OM_PILOT, _OM_PILOT, d_seed)
        res_a = _OM_ENG.get_result()
        st_a0 = compute_style_score(spec_a, res_a, 0) if spec_a else 0.5
        st_b1 = compute_style_score(spec_b, res_a, 1) if spec_b else 0.5

        play_single_game_v3(_OM_ENG, dk_b, dk_a, _OM_PILOT, _OM_PILOT, d_seed)
        res_b = _OM_ENG.get_result()
        st_b0 = compute_style_score(spec_b, res_b, 0) if spec_b else 0.5
        st_a1 = compute_style_score(spec_a, res_b, 1) if spec_a else 0.5

        out.append((mid_a, mid_b, res_a, st_a0, st_b1, res_b, st_b0, st_a1, uid_a, uid_b))
    return out


def _om_ablation_card_task(payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Evaluates one Top-K staple card by removing all copies of `card_id` from
    each selected deck, replacing them with `replacement_id` (same type & closest
    mana cost), and playing matched-seed duplicate-bridge games against the exact
    same opponents.
    """
    assert _OM_DB is not None and _OM_PILOT is not None and _OM_ENG is not None
    cid = int(payload["card_id"])
    rep_cid = int(payload["replacement_id"])
    test_cases: List[Tuple[str, List[int], List[int], List[Tuple[str, List[int]]], int]] = payload["cases"]
    pairs_per_opp = int(payload["pairs_per_opp"])

    w_orig = 0.0
    w_abl = 0.0
    n_games = 0
    per_deck_deltas: List[float] = []

    for mid, orig_deck, abl_deck, opps, base_seed in test_cases:
        d_wo = 0.0
        d_wa = 0.0
        d_n = 0
        for oi, (_opp_id, opp_deck) in enumerate(opps):
            for pi in range(pairs_per_opp):
                s = base_seed + oi * 1009 + pi * 97
                # Original deck (seat 0 & seat 1)
                play_single_game_v3(_OM_ENG, orig_deck, opp_deck, _OM_PILOT, _OM_PILOT, s)
                r0 = _OM_ENG.get_result()
                d_wo += 1.0 if r0.winner == 0 else (0.5 if r0.winner not in (0, 1) else 0.0)
                play_single_game_v3(_OM_ENG, opp_deck, orig_deck, _OM_PILOT, _OM_PILOT, s)
                r1 = _OM_ENG.get_result()
                d_wo += 1.0 if r1.winner == 1 else (0.5 if r1.winner not in (0, 1) else 0.0)

                # Ablated deck (exact same seed & seats!)
                play_single_game_v3(_OM_ENG, abl_deck, opp_deck, _OM_PILOT, _OM_PILOT, s)
                a0 = _OM_ENG.get_result()
                d_wa += 1.0 if a0.winner == 0 else (0.5 if a0.winner not in (0, 1) else 0.0)
                play_single_game_v3(_OM_ENG, opp_deck, abl_deck, _OM_PILOT, _OM_PILOT, s)
                a1 = _OM_ENG.get_result()
                d_wa += 1.0 if a1.winner == 1 else (0.5 if a1.winner not in (0, 1) else 0.0)

                d_n += 2
        w_orig += d_wo
        w_abl += d_wa
        n_games += d_n
        if d_n > 0:
            per_deck_deltas.append(100.0 * (d_wa - d_wo) / float(d_n))

    wr_with = round(100.0 * w_orig / max(1, n_games), 2)
    wr_without = round(100.0 * w_abl / max(1, n_games), 2)
    delta_pp = round(wr_without - wr_with, 2)
    if delta_pp <= -5.0:
        verdict = "BROKEN_CARRY"
    elif delta_pp <= -2.0:
        verdict = "STRONG_STAPLE"
    else:
        verdict = "PASSENGER_OR_REPLACABLE"

    card = _OM_DB.get(cid)
    rep_card = _OM_DB.get(rep_cid)
    return {
        "card_id": cid,
        "card_name": card.name,
        "card_type": card.type,
        "mana": int(card.mana),
        "replacement_id": rep_cid,
        "replacement_name": rep_card.name,
        "models_picking": int(payload["models_picking"]),
        "total_copies": int(payload["total_copies"]),
        "decks_tested": len(test_cases),
        "matched_games_per_side": n_games,
        "wr_with_pct": wr_with,
        "wr_without_pct": wr_without,
        "delta_pp": delta_pp,
        "verdict": verdict,
        "per_deck_deltas": [round(x, 2) for x in per_deck_deltas],
    }


@dataclass
class OpenMetaConfig:
    root_dir: str = ROOT_DIR
    generations: int = 15
    candidates_per_round: int = 10
    opponents_per_eval: int = 6
    pairs_per_opponent: int = 2
    screen_pairs_per_opponent: int = 1
    top_k_confirm: int = 2
    min_fitness_delta: float = 0.008
    require_ci_positive: bool = False
    patience_to_settle: int = 6
    audit_pairs_per_gen: int = 1
    final_audit_pairs: int = 2
    workers: int = 0
    seed: int = 20261212
    ablation_top_k: int = 20
    ablation_decks_per_card: int = 5
    ablation_opps_per_deck: int = 4
    ablation_pairs_per_opp: int = 2
    ablation_only: bool = False
    skip_ablation: bool = False
    fresh_start: bool = False
    master_ckpt: str = ""


class OpenMeta20League:
    def __init__(self, cfg: OpenMetaConfig) -> None:
        self.cfg = cfg
        self.root_dir = os.path.abspath(cfg.root_dir)
        # 100% ISOLATED DIRECTORIES — NEVER touches 42-model league!
        self.saved_models_dir = os.path.join(self.root_dir, "saved_models_open_meta")
        self.logs_dir = os.path.join(self.root_dir, "logs_open_meta")
        self.league_logs_dir = os.path.join(self.root_dir, "logs_open_meta_league")
        os.makedirs(self.saved_models_dir, exist_ok=True)
        os.makedirs(self.logs_dir, exist_ok=True)
        os.makedirs(self.league_logs_dir, exist_ok=True)

        self.syn_ckpt_path = os.path.join(self.league_logs_dir, "synergy_net_open_meta.pt")
        self.exp_store_path = os.path.join(self.league_logs_dir, "exp_store_open_meta.json.gz")
        self.state_path = os.path.join(self.league_logs_dir, "open_meta_state.json")
        self.balance_report_path = os.path.join(self.league_logs_dir, "balance_report_open_meta.json")
        self.ablation_report_path = os.path.join(self.league_logs_dir, "ablation_top20_report.json")
        self.live_progress_path = os.path.join(self.league_logs_dir, "live_progress.json")

        self.db = get_card_db()
        self.catalog = CardCatalogEncoderV3(self.db)

        # Load frozen MasterFighterV3 (NEVER modified!)
        frozen_dir = cfg.master_ckpt
        if frozen_dir and os.path.isfile(frozen_dir):
            frozen_dir = os.path.dirname(frozen_dir)
        if not frozen_dir:
            frozen_dir = os.path.join(self.root_dir, "benchmarks", "master_fighter_v3_frozen")
            if not os.path.isdir(frozen_dir):
                frozen_dir = os.path.join(ROOT_DIR, "benchmarks", "master_fighter_v3_frozen")
        self.master_frozen_dir = frozen_dir
        self.master_pilot, self.master_meta = load_frozen_master_v3(db=self.db, frozen_dir=frozen_dir)
        self.master_model = self.master_pilot.model
        self.master_sha = compute_model_state_sha256(self.master_model)
        self.master_state_cpu = {k: v.detach().cpu() for k, v in self.master_model.state_dict().items()}

        # Fresh DeckSynergyNet & ExperienceStore (100% isolated from synergy_net_v4.pt!)
        self.synergy_net = DeckSynergyNet(self.catalog)
        self.exp_store = DeckExperienceStore(max_decks=20000, max_pairs=15000)
        self.stats = StatsStore(
            logs_dir=self.logs_dir,
            saved_models_dir=self.saved_models_dir,
            read_only=False,
            enable_deep_mechanics=True,
            roster_ids=OPEN_META_IDS,
        )

        self.decks: Dict[str, List[int]] = {}
        self.stale_rounds: Dict[str, int] = {m: 0 for m in OPEN_META_IDS}
        self.settled: Dict[str, bool] = {m: False for m in OPEN_META_IDS}
        self.card_perf_scores: Dict[str, Dict[int, float]] = {m: {} for m in OPEN_META_IDS}
        self.completed_gen: int = 0
        self.synergy_trained: bool = False

        if cfg.fresh_start:
            self._init_fresh_random_decks()
        else:
            self._load_or_init_state()

    def _resolve_workers(self) -> int:
        if self.cfg.workers > 0:
            return max(1, min(self.cfg.workers, os.cpu_count() or 4))
        ncpu = os.cpu_count() or 4
        return max(1, int(math.floor(ncpu * 0.60)))

    def _init_fresh_random_decks(self) -> None:
        self.decks = {}
        for idx, mid in enumerate(OPEN_META_IDS):
            dk = build_diverse_random_open_deck(self.db, idx, self.cfg.seed)
            self.decks[mid] = dk
            self._save_model_deck(mid, dk, gen=0)
            self.stats.set_settled_deck(mid, dk)
        self.stats.save_all()
        self.completed_gen = 0
        self._save_state()

    def _load_or_init_state(self) -> None:
        loaded_any = False
        if os.path.isfile(self.state_path):
            try:
                st = json.load(open(self.state_path, "r", encoding="utf-8"))
                self.completed_gen = int(st.get("completed_gen", 0))
                self.synergy_trained = bool(st.get("synergy_trained", False))
                for m in OPEN_META_IDS:
                    self.stale_rounds[m] = int((st.get("stale_rounds") or {}).get(m, 0))
                    self.settled[m] = bool((st.get("settled") or {}).get(m, False))
                    raw_cp = (st.get("card_perf_scores") or {}).get(m) or {}
                    self.card_perf_scores[m] = {int(k): float(v) for k, v in raw_cp.items()}
                loaded_any = True
            except Exception:
                pass

        for idx, mid in enumerate(OPEN_META_IDS):
            p = os.path.join(self.saved_models_dir, mid, "settled_deck.json")
            dk: List[int] = []
            if os.path.isfile(p):
                try:
                    raw = json.load(open(p, "r", encoding="utf-8"))
                    dk = extract_settled_deck_ids(raw, expected_len=DECK_SIZE)
                except Exception:
                    dk = []
            if len(dk) != DECK_SIZE:
                dk = build_diverse_random_open_deck(self.db, idx, self.cfg.seed)
                self._save_model_deck(mid, dk, gen=self.completed_gen)
            self.decks[mid] = dk
            self.stats.set_settled_deck(mid, dk)

        if os.path.isfile(self.syn_ckpt_path):
            try:
                load_synergy_net_compat(self.synergy_net, self.syn_ckpt_path)
                self.synergy_trained = True
            except Exception:
                pass
        if os.path.isfile(self.exp_store_path):
            try:
                self.exp_store.load_compressed(self.exp_store_path)
            except Exception:
                pass

        if not loaded_any:
            self.stats.save_all()
            self._save_state()

    def _save_model_deck(self, mid: str, deck: List[int], gen: int) -> None:
        dpath = os.path.join(self.saved_models_dir, mid, "settled_deck.json")
        payload = {
            "model_id": mid,
            "display_name": OPEN_META_MAP[mid].display_name,
            "league": "open_meta_20",
            "generation": int(gen),
            "deck": [int(x) for x in deck],
            "deck_hash": compute_deck_hash(deck),
            "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        }
        _atomic_write_json(dpath, payload)

    def _save_state(self) -> None:
        st = {
            "league": "open_meta_20",
            "completed_gen": self.completed_gen,
            "synergy_trained": self.synergy_trained,
            "master_sha256": self.master_sha,
            "stale_rounds": self.stale_rounds,
            "settled": self.settled,
            "card_perf_scores": {m: {str(k): v for k, v in d.items()} for m, d in self.card_perf_scores.items()},
            "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        }
        _atomic_write_json(self.state_path, st)

    def _compute_avg_pairwise_jaccard(self) -> float:
        vals: List[float] = []
        for i in range(len(OPEN_META_IDS)):
            for j in range(i + 1, len(OPEN_META_IDS)):
                vals.append(_deck_jaccard(self.decks[OPEN_META_IDS[i]], self.decks[OPEN_META_IDS[j]]))
        return round(float(np.mean(vals)) * 100.0, 2) if vals else 0.0

    def _compute_pick_density(self) -> List[Dict[str, Any]]:
        models_cnt: Counter = Counter()
        copies_cnt: Counter = Counter()
        for mid in OPEN_META_IDS:
            dk = self.decks.get(mid) or []
            seen_in_model: Set[int] = set()
            for cid in dk:
                c_int = int(cid)
                copies_cnt[c_int] += 1
                if c_int not in seen_in_model:
                    models_cnt[c_int] += 1
                    seen_in_model.add(c_int)

        lifts = self.stats.compute_card_deck_adjusted_lifts()
        rows: List[Dict[str, Any]] = []
        for cid, m_cnt in models_cnt.most_common():
            card = self.db.get(cid)
            cs = self.stats.card_stats.get(str(cid), {})
            pl = int(cs.get("played", 0))
            pw = int(cs.get("played_wins", 0))
            wr = round(100.0 * pw / pl, 2) if pl > 0 else 0.0
            lift_val, lift_pl, _ = lifts.get(cid, (0.0, 0, 50.0))
            rows.append({
                "card_id": cid,
                "name": card.name,
                "type": card.type,
                "mana": int(card.mana),
                "models_picking": int(m_cnt),
                "pick_pct": round(100.0 * m_cnt / float(OPEN_META_COUNT), 1),
                "total_copies": int(copies_cnt[cid]),
                "played": pl,
                "play_wr_pct": wr,
                "deck_adjusted_lift_pp": float(lift_val),
                "lift_plays": int(lift_pl),
            })
        rows.sort(key=lambda r: (-r["models_picking"], -r["total_copies"], -r["play_wr_pct"]))
        return rows

    def _write_balance_report(self, gen: int, extra: Optional[Dict[str, Any]] = None) -> None:
        density = self._compute_pick_density()
        decks_map = {mid: list(self.decks[mid]) for mid in OPEN_META_IDS if mid in self.decks}
        diversity = compute_league_diversity_metrics(decks_map, self.db)
        try:
            append_deck_archive(
                os.path.join(self.league_logs_dir, "deck_archive_history.json"),
                int(gen),
                decks_map,
                {mid: {"elo": round(float(self.stats.roster.get(mid, {}).get("elo", 1000.0)), 1)} for mid in decks_map},
            )
        except Exception:
            pass
        report = {
            "league": "open_meta_20",
            "generation": int(gen),
            "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "master_sha256": self.master_sha,
            "avg_pairwise_jaccard_pct": self._compute_avg_pairwise_jaccard(),
            "diversity": diversity,
            "unique_cards_used": len(density),
            "top_30_staples": density[:30],
            "all_picked_cards_count": len(density),
            "model_standings": sorted(
                [
                    {
                        "model_id": mid,
                        "elo": round(float(self.stats.roster[mid].get("elo", 1000.0)), 1),
                        "matches": int(self.stats.roster[mid].get("matches", 0)),
                        "wins": int(self.stats.roster[mid].get("wins", 0)),
                        "wr_pct": round(
                            100.0 * (self.stats.roster[mid].get("wins", 0) + 0.5 * self.stats.roster[mid].get("draws", 0))
                            / max(1, self.stats.roster[mid].get("matches", 0)),
                            2,
                        ),
                    }
                    for mid in OPEN_META_IDS
                    if mid in self.stats.roster
                ],
                key=lambda x: (-x["elo"], -x["wr_pct"]),
            ),
        }
        if extra:
            report.update(extra)
        _atomic_write_json(self.balance_report_path, report)

    def _write_live_progress(self, status: str, gen: int, msg: str, extra: Optional[Dict[str, Any]] = None) -> None:
        data = {
            "league": "open_meta_20",
            "status": status,
            "generation": int(gen),
            "target_generations": int(self.cfg.generations),
            "message": msg,
            "avg_pairwise_jaccard_pct": self._compute_avg_pairwise_jaccard(),
            "exp_decks": len(self.exp_store.deck_records),
            "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        }
        if extra:
            data.update(extra)
        _atomic_write_json(self.live_progress_path, data)

    def _run_league_audit_pass(
        self,
        pool: ProcessPoolExecutor,
        gen: int,
        pairs_per_matchup: int,
        full_round_robin: bool,
    ) -> int:
        """Plays duplicate-bridge matches across Open Meta models and records into `logs_open_meta`."""
        rng = random.Random(self.cfg.seed + gen * 5557 + (999 if full_round_robin else 17))
        matchups: List[Tuple[str, str]] = []
        if full_round_robin:
            for i in range(OPEN_META_COUNT):
                for j in range(i + 1, OPEN_META_COUNT):
                    matchups.append((OPEN_META_IDS[i], OPEN_META_IDS[j]))
        else:
            # Each model plays 4 rotating opponents per generation (40 matchups × 2 seats = 80 games/gen)
            order = list(OPEN_META_IDS)
            rng.shuffle(order)
            seen_p: Set[Tuple[str, str]] = set()
            for idx, m_a in enumerate(order):
                for step in (1, 2, 5, 9):
                    m_b = order[(idx + step) % OPEN_META_COUNT]
                    key = (m_a, m_b) if m_a < m_b else (m_b, m_a)
                    if key not in seen_p:
                        seen_p.add(key)
                        matchups.append(key)

        tasks_flat: List[Tuple[str, List[int], str, List[int], int, str, str]] = []
        tag = "final_rr" if full_round_robin else f"gen{gen:02d}_rr"
        for m_idx, (ma, mb) in enumerate(matchups):
            for pi in range(pairs_per_matchup):
                s = self.cfg.seed + gen * 30011 + m_idx * 131 + pi * 17
                uid_a = f"om20_{tag}_{ma}_{mb}_p{pi}_s0"
                uid_b = f"om20_{tag}_{ma}_{mb}_p{pi}_s1"
                tasks_flat.append((ma, list(self.decks[ma]), mb, list(self.decks[mb]), s, uid_a, uid_b))

        chunk_size = max(1, math.ceil(len(tasks_flat) / max(1, self._resolve_workers() * 2)))
        chunks = [tasks_flat[i:i + chunk_size] for i in range(0, len(tasks_flat), chunk_size)]
        pending_hist: List[str] = []
        recorded = 0
        futs = [pool.submit(_om_play_pairs_task, ch) for ch in chunks]
        for f in as_completed(futs):
            for (ma, mb, res_a, st_a0, st_b1, res_b, st_b0, st_a1, uid_a, uid_b) in f.result():
                if self.stats.record_match(ma, mb, res_a, (st_a0, st_b1), pending_hist, match_uid=uid_a, meta={"league": "open_meta_20", "gen": gen, "phase": tag}):
                    recorded += 1
                if self.stats.record_match(mb, ma, res_b, (st_b0, st_a1), pending_hist, match_uid=uid_b, meta={"league": "open_meta_20", "gen": gen, "phase": tag}):
                    recorded += 1

        if pending_hist:
            self.stats.flush_history(pending_hist)
        self.stats.save_all()
        return recorded

    def _choose_median_replacement(self, target_cid: int, exclude_cids: Set[int]) -> int:
        """
        Picks a fair median-strength replacement card of the EXACT same card type
        and closest mana cost (excluding cards already at max copies or in Top-20).
        """
        target = self.db.get(target_cid)
        candidates: List[Tuple[int, float, int]] = []
        for cid, c in self.db.cards.items():
            if cid == target_cid or cid in exclude_cids:
                continue
            if c.type != target.type:
                continue
            if c.type == "monster" and bool(c.is_barrier) != bool(target.is_barrier):
                continue
            mana_diff = abs(int(c.mana) - int(target.mana))
            cs = self.stats.card_stats.get(str(cid), {})
            pl = int(cs.get("played", 0))
            pw = int(cs.get("played_wins", 0))
            wr = (100.0 * pw / pl) if pl >= 10 else 50.0
            # Prefer closest mana cost & closest to 50.0% WR (median neutral replacement)
            candidates.append((mana_diff, abs(wr - 50.0), cid))
        if not candidates:
            # Fallback: any card of same type
            for cid, c in self.db.cards.items():
                if cid != target_cid and cid not in exclude_cids and c.type == target.type:
                    return cid
            return target_cid
        candidates.sort()
        return candidates[0][2]

    def run_top20_ablation_test(self, pool: Optional[ProcessPoolExecutor] = None) -> Dict[str, Any]:
        """
        Runs the Top-K (default 20) Staple Ablation / Swap Test across matched
        duplicate-bridge seeds to distinguish true OP carries from passengers.
        """
        t0 = time.time()
        density = self._compute_pick_density()
        top_k = min(int(self.cfg.ablation_top_k), len(density))
        top_cards = density[:top_k]
        top_id_set = {int(r["card_id"]) for r in top_cards}

        print(f"\n[OPEN-META-20] Starting Top-{top_k} Staple Ablation Test (Matched-Seed Duplicate Bridge)...", flush=True)
        self._write_live_progress("ablation", self.completed_gen, f"Running Top-{top_k} Staple Ablation Test...")

        payloads: List[Dict[str, Any]] = []
        rng = random.Random(self.cfg.seed + 777777)

        for rank_idx, row in enumerate(top_cards):
            cid = int(row["card_id"])
            # Find all models using this card
            holders = [m for m in OPEN_META_IDS if cid in self.decks[m]]
            rng.shuffle(holders)
            chosen_holders = holders[: max(1, int(self.cfg.ablation_decks_per_card))]

            # Pick a fair median replacement card
            rep_cid = self._choose_median_replacement(cid, exclude_cids=top_id_set)

            cases = []
            for h_idx, mid in enumerate(chosen_holders):
                orig_dk = list(self.decks[mid])
                # Ensure replacement doesn't exceed MAX_COPIES in this deck
                local_rep = rep_cid
                if orig_dk.count(local_rep) + orig_dk.count(cid) > MAX_COPIES:
                    local_rep = self._choose_median_replacement(cid, exclude_cids=top_id_set | set(orig_dk))
                abl_dk = [local_rep if x == cid else x for x in orig_dk]

                other_models = [m for m in OPEN_META_IDS if m != mid]
                rng.shuffle(other_models)
                opps = [(om, list(self.decks[om])) for om in other_models[: max(1, int(self.cfg.ablation_opps_per_deck))]]
                base_seed = self.cfg.seed + 900000 + rank_idx * 4001 + h_idx * 251
                cases.append((mid, orig_dk, abl_dk, opps, base_seed))

            payloads.append({
                "card_id": cid,
                "replacement_id": rep_cid,
                "models_picking": row["models_picking"],
                "total_copies": row["total_copies"],
                "cases": cases,
                "pairs_per_opp": int(self.cfg.ablation_pairs_per_opp),
            })

        own_pool = pool is None
        if own_pool:
            n_w = self._resolve_workers()
            pool = ProcessPoolExecutor(
                max_workers=n_w,
                initializer=_om_worker_init,
                initargs=(self.master_state_cpu, None),
            )

        results: List[Dict[str, Any]] = []
        try:
            futs = [pool.submit(_om_ablation_card_task, p) for p in payloads]
            for f in as_completed(futs):
                results.append(f.result())
        finally:
            if own_pool and pool is not None:
                pool.shutdown(wait=True)

        # Sort by most negative delta_pp (strongest true carries first!)
        results.sort(key=lambda r: (r["delta_pp"], -r["models_picking"]))
        elapsed = round(time.time() - t0, 1)

        report = {
            "league": "open_meta_20",
            "generation": int(self.completed_gen),
            "master_sha256": self.master_sha,
            "elapsed_sec": elapsed,
            "top_k_tested": len(results),
            "summary": {
                "broken_carries": sum(1 for r in results if r["verdict"] == "BROKEN_CARRY"),
                "strong_staples": sum(1 for r in results if r["verdict"] == "STRONG_STAPLE"),
                "passengers": sum(1 for r in results if r["verdict"] == "PASSENGER_OR_REPLACABLE"),
            },
            "cards": results,
            "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        }
        _atomic_write_json(self.ablation_report_path, report)

        print(f"[OPEN-META-20] Top-{len(results)} Ablation Complete in {elapsed}s:", flush=True)
        for r in results[:10]:
            print(
                f"   #{r['card_id']:4d} {r['card_name'][:24]:24s} | Picked {r['models_picking']:2d}/20 "
                f"| WR {r['wr_with_pct']:5.1f}% -> {r['wr_without_pct']:5.1f}% (Delta {r['delta_pp']:+5.2f} pp) | {r['verdict']}",
                flush=True,
            )
        return report

    def run(self) -> Dict[str, Any]:
        _disable_windows_console_quickedit()
        n_workers = self._resolve_workers()

        print("=" * 78, flush=True)
        print("  ARENA LAB V2 — OPEN META 20-MODEL FREE LEAGUE (100% ISOLATED)", flush=True)
        print(f"  Models: open_01..open_20 | Full 1,500-card pool | Overlap: ALLOWED", flush=True)
        print(f"  Saved Decks : {self.saved_models_dir}", flush=True)
        print(f"  Stats Logs  : {self.logs_dir}", flush=True)
        print(f"  League Logs : {self.league_logs_dir}", flush=True)
        print(f"  Master SHA  : {self.master_sha[:16]}... (FROZEN)", flush=True)
        print(f"  Workers     : {n_workers} | Target Gens: {self.cfg.generations} | Current Gen: {self.completed_gen}", flush=True)
        print(f"  Initial Avg Pairwise Deck Overlap (Jaccard): {self._compute_avg_pairwise_jaccard():.2f}%", flush=True)
        print("=" * 78, flush=True)

        if self.cfg.ablation_only:
            ab = self.run_top20_ablation_test()
            self._write_live_progress("done", self.completed_gen, "Ablation test complete.")
            return {"status": "ablation_done", "ablation": ab}

        start_gen = self.completed_gen + 1
        t_start = time.time()

        for gen in range(start_gen, self.cfg.generations + 1):
            g_t0 = time.time()
            self._write_live_progress("running", gen, f"Evolving 20 Open Meta models (Gen {gen}/{self.cfg.generations})...")

            syn_state_cpu = (
                {k: v.detach().cpu() for k, v in self.synergy_net.state_dict().items()}
                if self.synergy_trained else None
            )
            if self.exp_store.card_eval_counts:
                all_cids = list(self.db.cards.keys())
                bonuses = self.exp_store.ucb_bonus_for_candidates([], all_cids)
                ucb_map = {int(c): float(b) for c, b in zip(all_cids, bonuses)}
            else:
                ucb_map = None
            explore_rate = max(0.15, 0.40 - 0.015 * (gen - 1))

            with ProcessPoolExecutor(
                max_workers=n_workers,
                initializer=_om_worker_init,
                initargs=(self.master_state_cpu, syn_state_cpu),
            ) as pool:
                rng = random.Random(self.cfg.seed + gen * 4219)
                tasks: List[Dict[str, Any]] = []
                for m_idx, mid in enumerate(OPEN_META_IDS):
                    others = [m for m in OPEN_META_IDS if m != mid]
                    rng.shuffle(others)
                    chosen_opps = others[: max(2, min(self.cfg.opponents_per_eval, len(others)))]
                    field_decks = [(om, list(self.decks[om])) for om in chosen_opps]
                    tasks.append({
                        "model_id": mid,
                        "deck": list(self.decks[mid]),
                        "stale_rounds": self.stale_rounds[mid],
                        "settled": self.settled[mid],
                        "card_perf_scores": dict(self.card_perf_scores[mid]),
                        "field_decks": field_decks,
                        "generation": gen,
                        "m_idx": m_idx,
                        "cfg_seed": self.cfg.seed,
                        "builder_seed": self.cfg.seed + gen * 131 + m_idx * 37,
                        "candidates_per_round": self.cfg.candidates_per_round,
                        "pairs_per_opponent": self.cfg.pairs_per_opponent,
                        "screen_pairs_per_opponent": self.cfg.screen_pairs_per_opponent,
                        "top_k_confirm": self.cfg.top_k_confirm,
                        "min_fitness_delta": self.cfg.min_fitness_delta,
                        "require_ci_positive": self.cfg.require_ci_positive,
                        "patience_to_settle": self.cfg.patience_to_settle,
                        "use_synergy_net": self.synergy_trained,
                        "ucb_map": ucb_map,
                        "explore_rate": explore_rate,
                        "allow_settle": False,
                    })

                accepted_total = 0
                futs = [pool.submit(_om_evolve_model_task, t) for t in tasks]
                for f in as_completed(futs):
                    res = f.result()
                    mid = res["model_id"]
                    self.decks[mid] = list(res["deck"])
                    self.stale_rounds[mid] = int(res["stale_rounds"])
                    self.settled[mid] = bool(res["settled"])
                    self.card_perf_scores[mid] = dict(res["card_perf_scores"])
                    if res["accepted"]:
                        accepted_total += 1
                    self._save_model_deck(mid, self.decks[mid], gen=gen)
                    self.stats.set_settled_deck(mid, self.decks[mid])

                    # Feed ALL observations (Base + Stage 1 + Stage 2) into isolated ExperienceStore
                    obs = res["round_obs"]
                    self.exp_store.record_deck_eval(
                        deck_ids=obs["deck"],
                        fitness=float(obs["base_fitness"]),
                        mean_wr=float(obs["base_wr"]),
                        card_perf=obs.get("base_card_perf") or {},
                        model_id=mid,
                        category=obs["category"],
                        generation=gen,
                        phase="base",
                        games_count=int(obs.get("base_games_count", 16)),
                        card_context=obs.get("base_card_context") or {},
                        eval_uid=obs.get("base_eval_uid"),
                    )
                    for s1 in obs.get("stage1_observations") or []:
                        s1_g = int(s1.get("games_count", 8))
                        s1_mk = str(s1.get("mutation_kind") or "stage1")
                        s1_uid = s1.get("eval_uid")
                        self.exp_store.record_deck_eval(
                            s1["cand"],
                            float(s1["cand_fitness"]),
                            float(s1["cand_wr"]),
                            s1.get("cand_card_perf"),
                            model_id=mid,
                            category=obs["category"],
                            phase="stage1_screen",
                            games_count=s1_g,
                            generation=gen,
                            mutation_kind=s1_mk,
                            card_context=s1.get("cand_card_context"),
                            eval_uid=s1_uid,
                        )
                        self.exp_store.record_swap_delta(
                            s1["base"],
                            s1["cand"],
                            float(s1["delta_fitness"]),
                            s1.get("added") or [],
                            removed_cids=s1.get("removed") or [],
                            model_id=mid,
                            category=obs["category"],
                            phase="stage1_screen",
                            games_count=s1_g,
                            mutation_kind=s1_mk,
                            accepted=False,
                            eval_uid=(f"sw_{s1_uid}" if s1_uid else None),
                        )
                    for sw in obs.get("swap_observations") or []:
                        sw_g = int(sw.get("games_count", 16))
                        sw_mk = str(sw.get("mutation_kind") or "stage2")
                        sw_uid = sw.get("eval_uid")
                        self.exp_store.record_deck_eval(
                            sw["cand"],
                            float(sw["cand_fitness"]),
                            float(sw["cand_wr"]),
                            sw.get("cand_card_perf"),
                            model_id=mid,
                            category=obs["category"],
                            phase="stage2_confirm",
                            games_count=sw_g,
                            generation=gen,
                            mutation_kind=sw_mk,
                            card_context=sw.get("cand_card_context"),
                            eval_uid=sw_uid,
                        )
                        self.exp_store.record_swap_delta(
                            sw["base"],
                            sw["cand"],
                            float(sw["delta_fitness"]),
                            sw.get("added") or [],
                            removed_cids=sw.get("removed") or [],
                            model_id=mid,
                            category=obs["category"],
                            phase="stage2_confirm",
                            games_count=sw_g,
                            mutation_kind=sw_mk,
                            accepted=bool(sw.get("accepted", False)),
                            eval_uid=(f"sw_{sw_uid}" if sw_uid else None),
                        )

                # Retrain isolated DeckSynergyNet from scratch data
                syn_metrics = train_synergy_net(
                    self.synergy_net,
                    self.exp_store,
                    self.db,
                    epochs=6,
                    batch_size=64,
                    lr=1.5e-3,
                    seed=self.cfg.seed + gen * 19,
                )
                if syn_metrics.get("trained"):
                    self.synergy_trained = True
                    torch.save(self.synergy_net.state_dict(), self.syn_ckpt_path)
                self.exp_store.save_compressed(self.exp_store_path)

                # League audit matches recorded into isolated `logs_open_meta`
                is_final = (gen == self.cfg.generations)
                rec_matches = self._run_league_audit_pass(
                    pool=pool,
                    gen=gen,
                    pairs_per_matchup=self.cfg.final_audit_pairs if is_final else self.cfg.audit_pairs_per_gen,
                    full_round_robin=is_final,
                )

                # Verify MasterFighterV3 stayed 100% frozen
                cur_sha = compute_model_state_sha256(self.master_model)
                assert cur_sha == self.master_sha, "MasterFighterV3 freeze SHA mismatch!"

                self.completed_gen = gen
                self._save_state()
                self._write_balance_report(gen, extra={"synergy_metrics": syn_metrics, "accepted_swaps": accepted_total})

                g_sec = round(time.time() - g_t0, 1)
                jacc = self._compute_avg_pairwise_jaccard()
                val_mae = syn_metrics.get("val_mae", "-")
                print(
                    f"[OPEN-META-20] Gen {gen:2d}/{self.cfg.generations} | Swaps={accepted_total:2d}/20 "
                    f"| AuditMatches={rec_matches:3d} | Overlap={jacc:5.2f}% | ExpDecks={len(self.exp_store.deck_records)} "
                    f"| ValMAE={val_mae} | {g_sec}s",
                    flush=True,
                )

                # Run Top-20 Staple Ablation Test automatically after final generation
                if is_final and not self.cfg.skip_ablation:
                    self.run_top20_ablation_test(pool=pool)

        total_sec = round(time.time() - t_start, 1)
        self._write_live_progress("done", self.completed_gen, f"Completed {self.completed_gen} generations in {total_sec}s.")
        print(f"\n[OPEN-META-20] ALL DONE in {total_sec}s! Reports saved in: {self.league_logs_dir}", flush=True)
        return {
            "status": "done",
            "completed_gen": self.completed_gen,
            "avg_pairwise_jaccard_pct": self._compute_avg_pairwise_jaccard(),
            "elapsed_sec": total_sec,
        }


def parse_args() -> OpenMetaConfig:
    p = argparse.ArgumentParser(description="Open Meta 20-Model Free League (100% Isolated)")
    p.add_argument("--root-dir", type=str, default=ROOT_DIR)
    p.add_argument("--generations", type=int, default=15)
    p.add_argument("--candidates", type=int, default=10)
    p.add_argument("--opponents", type=int, default=6)
    p.add_argument("--pairs-per-opp", type=int, default=2)
    p.add_argument("--screen-pairs", type=int, default=1)
    p.add_argument("--top-k-confirm", type=int, default=2)
    p.add_argument("--audit-pairs-per-gen", type=int, default=1)
    p.add_argument("--final-audit-pairs", type=int, default=2)
    p.add_argument("--workers", type=int, default=0)
    p.add_argument("--seed", type=int, default=20261212)
    p.add_argument("--ablation-top-k", type=int, default=20)
    p.add_argument("--ablation-decks", type=int, default=5)
    p.add_argument("--ablation-opps", type=int, default=4)
    p.add_argument("--ablation-pairs", type=int, default=2)
    p.add_argument("--ablation-only", action="store_true")
    p.add_argument("--skip-ablation", action="store_true")
    p.add_argument("--fresh-start", action="store_true")
    p.add_argument("--master-ckpt", type=str, default="")
    a = p.parse_args()
    return OpenMetaConfig(
        root_dir=a.root_dir,
        generations=a.generations,
        candidates_per_round=a.candidates,
        opponents_per_eval=a.opponents,
        pairs_per_opponent=a.pairs_per_opp,
        screen_pairs_per_opponent=a.screen_pairs,
        top_k_confirm=a.top_k_confirm,
        audit_pairs_per_gen=a.audit_pairs_per_gen,
        final_audit_pairs=a.final_audit_pairs,
        workers=a.workers,
        seed=a.seed,
        ablation_top_k=a.ablation_top_k,
        ablation_decks_per_card=a.ablation_decks,
        ablation_opps_per_deck=a.ablation_opps,
        ablation_pairs_per_opp=a.ablation_pairs,
        ablation_only=a.ablation_only,
        skip_ablation=a.skip_ablation,
        fresh_start=a.fresh_start,
        master_ckpt=a.master_ckpt,
    )


if __name__ == "__main__":
    cfg = parse_args()
    league = OpenMeta20League(cfg)
    league.run()
