# -*- coding: utf-8 -*-
"""
Arena Lab V3 — Phase 3 (P3) Multi-Core Generational 42-Model Deck Evolution League
(`trainer/deck_league_v3.py`).

Design Guarantees:
  1. Cryptographically Frozen Master Fighter:
       Loads the frozen `MasterFighterV3` with ZERO optimizer attached, enforces
       `eval() + requires_grad_(False) + torch.inference_mode()`, and asserts exact
       RAM (parameters + buffers) & Disk SHA-256 invariance BEFORE and AFTER EVERY generation!
  2. Multi-Core Parallel Acceleration (`ProcessPoolExecutor`, ~5-6x speedup):
       - All 32 independent models (10 Playstyles, 10 Environments, 10 Tribes, Anomaly, Blitz)
         evolve in parallel across CPU cores against the immutable generational field.
       - The 10 Free models evolve sequentially (preserving 100% strict 0-card overlap) while
         evaluating their base + candidate mutations in parallel across CPU cores!
       - The `logs_v3/` duplicate-bridge analytics audit runs in parallel across all workers!
  3. Instant Live Analytics + Generational Meta Freeze:
       - Seeds `logs_v3/` immediately on Generation 1 (~30s on multi-core) so all 18 Analytics
         tabs light up right away, then updates every generation with pure Frozen-Master data!
"""

from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import ctypes
from dataclasses import dataclass
import gzip
import json
import math
import os
import random
import shutil
import sys
import time
from typing import Any, Callable, Dict, List, Optional, Sequence, Set, Tuple

import numpy as np
import torch

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from engine.battle_engine import BattleEngine
from engine.benchmark_ruler import deal_seed, ensure_canonical_decks
from engine.card_encoder_v3 import CardCatalogEncoderV3
from engine.card_model import DECK_SIZE, MAX_COPIES, CardDB, extract_settled_deck_ids, get_card_db
from engine.deck_builder_v3 import (
    DeckBuilderV3,
    _diff_deck_cards,
    _make_match_uid,
    append_deck_archive,
    compute_league_diversity_metrics,
    evaluate_deck_vs_field,
    paired_difference_accept,
    validate_deck_40,
)
from engine.deck_synergy_net import (
    DeckExperienceStore,
    DeckSynergyNet,
    compute_deck_hash,
    load_synergy_net_compat,
    train_synergy_net,
)
from engine.deck_sampler_v3 import play_single_game_v3
from engine.master_fighter_v3 import (
    FrozenMasterPlayerV3,
    MasterFighterV3,
    assert_frozen_unchanged,
    compute_file_sha256,
    compute_model_state_sha256,
    load_master_state_dict_compat,
)
from engine.roster_40 import ROSTER_40, ROSTER_MAP, compute_style_score
from trainer.stats_store import StatsStore

FROZEN_MASTER_DIR = os.path.join(ROOT_DIR, "benchmarks", "master_fighter_v3_frozen")
MASTER_V3_DIR = os.path.join(ROOT_DIR, "benchmarks", "master_fighter_v3")
EXTERNAL_ANCHORS_PATH = os.path.join(ROOT_DIR, "benchmarks", "external_anchor_decks.json")
V3_DECKS_OUT_DIR = os.path.join(ROOT_DIR, "saved_models_v3_decks")
V3_LEAGUE_LOGS_DIR = os.path.join(ROOT_DIR, "logs", "v3_deck_league")
V3_ANALYTICS_STORE_DIR = os.path.join(ROOT_DIR, "logs_v3")
V3_DEV_STORE_DIR = os.path.join(ROOT_DIR, "logs_v3_dev")
V3_CANDIDATES_DIR = os.path.join(ROOT_DIR, "logs_v3_candidates")
V3_ANALYTICS_HISTORY_DIR = os.path.join(ROOT_DIR, "logs_v3_history")


# ======================================================================
# Multi-Core Worker Process State (Windows `spawn`-safe, 1 thread/worker)
# ======================================================================
_W_DB: Optional[CardDB] = None
_W_PILOT: Optional[FrozenMasterPlayerV3] = None
_W_ENG: Optional[BattleEngine] = None
_W_SYN: Optional[DeckSynergyNet] = None


def _p3_worker_init(
    state_dict_cpu: Dict[str, torch.Tensor],
    synergy_state_cpu: Optional[Dict[str, torch.Tensor]] = None,
) -> None:
    global _W_DB, _W_PILOT, _W_ENG, _W_SYN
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
            ctypes.windll.kernel32.SetPriorityClass(handle, 0x00004000)  # BELOW_NORMAL_PRIORITY_CLASS
        except Exception:
            pass
    _W_DB = get_card_db()
    catalog = CardCatalogEncoderV3(_W_DB)
    model = MasterFighterV3(catalog)
    model.load_state_dict(state_dict_cpu)
    _W_PILOT = FrozenMasterPlayerV3(model, db=_W_DB, deterministic=True)
    _W_ENG = BattleEngine(_W_DB)
    _W_SYN = DeckSynergyNet(catalog)
    if synergy_state_cpu is not None:
        try:
            _W_SYN.load_state_dict(synergy_state_cpu, strict=False)
        except Exception:
            pass
    _W_SYN.eval()
    _W_SYN.refresh_card_cache()


def _p3_evolve_independent_task(payload: Dict[str, Any]) -> Dict[str, Any]:
    assert _W_DB is not None and _W_PILOT is not None and _W_ENG is not None
    mid = str(payload["model_id"])
    spec = ROSTER_MAP[mid]
    builder = DeckBuilderV3(
        spec=spec,
        db=_W_DB,
        initial_deck=list(payload["deck"]),
        exclude_holdout=bool(payload["exclude_holdout"]),
        seed=int(payload["builder_seed"]),
    )
    builder.stale_rounds = int(payload["stale_rounds"])
    builder.settled = bool(payload["settled"])
    builder.card_perf_scores = dict(payload.get("card_perf_scores") or {})

    field_decks = payload["field_decks"]
    rounds = max(1, int(payload["rounds"]))
    gen = int(payload["generation"])
    m_idx = int(payload["m_idx"])
    base_cfg_seed = int(payload["cfg_seed"])

    accepted_cnt = 0
    last_rec: Dict[str, Any] = {}
    round_obs: List[Dict[str, Any]] = []
    all_candidates: List[Dict[str, Any]] = []
    all_dev_matches: List[Dict[str, Any]] = []
    all_dev_tuples: List[Tuple[Any, ...]] = []
    use_syn = _W_SYN if bool(payload.get("use_synergy_net", False)) else None
    ucb_map = payload.get("ucb_map")
    explore_rate = float(payload.get("explore_rate", 0.35))
    screen_pairs = int(payload.get("screen_pairs_per_opponent", 1))
    top_k_confirm = int(payload.get("top_k_confirm", 2))
    collect_dev = bool(payload.get("collect_dev_data", True))

    for r_i in range(rounds):
        if builder.settled and r_i > 0:
            break
        r_seed = base_cfg_seed + gen * 100003 + m_idx * 997 + r_i * 53
        last_rec = builder.evolve_one_round(
            frozen_pilot=_W_PILOT,
            field_decks=field_decks,
            num_candidates=int(payload["candidates_per_round"]),
            pairs_per_opponent=int(payload["pairs_per_opponent"]),
            base_seed=r_seed,
            min_fitness_delta=float(payload["min_fitness_delta"]),
            require_ci_positive=bool(payload["require_ci_positive"]),
            patience_to_settle=int(payload["patience_to_settle"]),
            eng=_W_ENG,
            synergy_net=use_syn,
            ucb_map=ucb_map,
            explore_rate=explore_rate,
            screen_pairs_per_opponent=screen_pairs,
            top_k_confirm=top_k_confirm,
            allow_settle=bool(payload.get("allow_settle", True)),
            generation=gen,
            round_idx=r_i,
            collect_dev_data=collect_dev,
        )
        # CRITICAL FIX: Always pair `orig_base_deck` (pre-mutation snapshot) with `base_fitness`!
        orig_dk = last_rec.pop("orig_base_deck", None) or list(builder.deck)
        round_obs.append({
            "deck": list(orig_dk),
            "model_id": mid,
            "category": spec.category,
            "generation": gen,
            "round": r_i,
            "base_fitness": last_rec.get("base_fitness", 0.5),
            "base_wr": last_rec.get("base_wr", 0.5),
            "base_card_perf": last_rec.pop("base_card_perf", {}),
            "base_card_context": last_rec.pop("base_card_context", {}),
            "base_games_count": int(last_rec.pop("base_games_count", 48)),
            "base_eval_uid": last_rec.pop("base_eval_uid", None),
            "stage1_observations": last_rec.pop("stage1_observations", []),
            "swap_observations": last_rec.pop("swap_observations", []),
        })
        all_candidates.extend(last_rec.pop("candidate_records", []))
        all_dev_matches.extend(last_rec.pop("dev_match_records", []))
        all_dev_tuples.extend(last_rec.pop("dev_stats_tuples", []))
        if last_rec["accepted"]:
            accepted_cnt += 1

    return {
        "model_id": mid,
        "deck": list(builder.deck),
        "last_rec": last_rec,
        "stale_rounds": builder.stale_rounds,
        "settled": builder.settled,
        "card_perf_scores": dict(builder.card_perf_scores),
        "accepted_cnt": accepted_cnt,
        "round_obs": round_obs,
        "candidate_records": all_candidates,
        "dev_match_records": all_dev_matches,
        "dev_stats_tuples": all_dev_tuples,
    }


def _p3_eval_single_deck_task(payload: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    assert _W_DB is not None and _W_PILOT is not None and _W_ENG is not None
    spec = ROSTER_MAP[str(payload["model_id"])]
    ev = evaluate_deck_vs_field(
        _W_DB,
        _W_PILOT,
        list(payload["deck"]),
        payload["field_decks"],
        int(payload["pairs_per_opponent"]),
        int(payload["base_seed"]),
        eng=_W_ENG,
        spec=spec,
        collect_matches=bool(payload.get("collect_matches", False)),
        collect_stats_tuples=bool(payload.get("collect_stats_tuples", False)),
        match_meta=payload.get("match_meta"),
    )
    return int(payload["slot_idx"]), ev


def _p3_audit_pairs_task(pairs: List[Tuple[Any, ...]]) -> List[Tuple[Any, ...]]:
    assert _W_DB is not None and _W_PILOT is not None and _W_ENG is not None
    out: List[Tuple[Any, ...]] = []
    for item in pairs:
        if len(item) >= 7:
            mid_a, dk_a, mid_b, dk_b, d_seed, uid_a, uid_b = item[:7]
            phase_tag = str(item[7]) if len(item) >= 8 else "audit"
        else:
            mid_a, dk_a, mid_b, dk_b, d_seed = item[:5]
            uid_a, uid_b, phase_tag = None, None, "audit"
        spec_a = ROSTER_MAP.get(mid_a)
        spec_b = ROSTER_MAP.get(mid_b)
        play_single_game_v3(_W_ENG, dk_a, dk_b, _W_PILOT, _W_PILOT, d_seed)
        res_a = _W_ENG.get_result()
        st_a0 = compute_style_score(spec_a, res_a, 0) if spec_a is not None else 0.0
        st_b1 = compute_style_score(spec_b, res_a, 1) if spec_b is not None else 0.0

        play_single_game_v3(_W_ENG, dk_b, dk_a, _W_PILOT, _W_PILOT, d_seed)
        res_b = _W_ENG.get_result()
        st_b0 = compute_style_score(spec_b, res_b, 0) if spec_b is not None else 0.0
        st_a1 = compute_style_score(spec_a, res_b, 1) if spec_a is not None else 0.0

        out.append((mid_a, mid_b, res_a, st_a0, st_b1, res_b, st_b0, st_a1, uid_a, uid_b, phase_tag))
    return out


def _wilson_ci95(wins_equiv: float, n: int) -> Tuple[float, float, float]:
    """Exact 95% Wilson score confidence interval (low_pct, high_pct, half_width_pct)."""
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


def ensure_external_anchor_decks(
    db: CardDB,
    cache_path: str = EXTERNAL_ANCHORS_PATH,
) -> List[Tuple[str, List[int]]]:
    """
    Returns 8 fixed, diverse External Anchor decks for unbiased Final Competitive Audit:
      - 4 Canonical benchmark decks (`anchor_canon_*`)
      - 4 Deterministic Stratified Archetype decks (`anchor_strat_aggro`, `anchor_strat_midrange`,
        `anchor_strat_control`, `anchor_strat_combo`) sampled across the full 1,500-card catalog.
    Persisted once to `benchmarks/external_anchor_decks.json` for reproducibility across PCs.
    """
    cd = ensure_canonical_decks(db)
    anchors: List[Tuple[str, List[int]]] = [
        (f"anchor_canon_{name}", [int(x) for x in cd["decks"][name]])
        for name in cd["deck_names"]
    ]
    if os.path.isfile(cache_path):
        try:
            raw = json.load(open(cache_path, "r", encoding="utf-8"))
            if isinstance(raw, dict) and isinstance(raw.get("stratified_decks"), dict):
                loaded_ok = True
                strat_list: List[Tuple[str, List[int]]] = []
                for k, dk in raw["stratified_decks"].items():
                    if isinstance(dk, list) and len(dk) == DECK_SIZE and all(int(c) in db.cards for c in dk):
                        strat_list.append((str(k), [int(c) for c in dk]))
                    else:
                        loaded_ok = False
                        break
                if loaded_ok and len(strat_list) == 4:
                    return anchors + strat_list
        except Exception:
            pass

    all_cards = [db.cards[cid] for cid in sorted(db.cards.keys())]
    envs = [c.id for c in all_cards if c.type == "environment"]
    leaders = [c.id for c in all_cards if c.type == "leader"]
    covs = [c.id for c in all_cards if c.type == "covenant"]
    spells = [c.id for c in all_cards if c.type == "spell"]
    mons = [c for c in all_cards if c.type == "monster"]

    def _build_strat_deck(seed_val: int, profile: str) -> List[int]:
        rng = random.Random(seed_val)
        deck: List[int] = []
        counts: Dict[int, int] = {}

        def _add_from(pool: List[int], need: int, allow_dup: bool = True) -> None:
            if not pool or need <= 0:
                return
            shuffled = list(pool)
            rng.shuffle(shuffled)
            for cid in shuffled:
                if len(deck) >= DECK_SIZE or need <= 0:
                    break
                cur = counts.get(cid, 0)
                lim = MAX_COPIES if allow_dup else 1
                if cur < lim:
                    deck.append(int(cid))
                    counts[cid] = cur + 1
                    need -= 1
                    if allow_dup and need > 0 and len(deck) < DECK_SIZE and rng.random() < 0.45 and counts[cid] < MAX_COPIES:
                        deck.append(int(cid))
                        counts[cid] = counts[cid] + 1
                        need -= 1

        _add_from(envs, 2)
        _add_from(leaders, 2)
        _add_from(covs, 2 if profile in ("control", "combo") else 1)

        if profile == "aggro":
            low_m = [c.id for c in mons if c.mana <= 3 and not c.is_barrier]
            mid_m = [c.id for c in mons if 4 <= c.mana <= 5 and not c.is_barrier]
            _add_from(low_m, 16)
            _add_from(mid_m, 10)
            _add_from(spells, 9)
        elif profile == "midrange":
            low_m = [c.id for c in mons if c.mana <= 3]
            mid_m = [c.id for c in mons if 4 <= c.mana <= 6]
            hi_m = [c.id for c in mons if c.mana >= 7]
            _add_from(low_m, 9)
            _add_from(mid_m, 14)
            _add_from(hi_m, 4)
            _add_from(spells, 8)
        elif profile == "control":
            bar_m = [c.id for c in mons if c.is_barrier or c.deff >= 24]
            hi_m = [c.id for c in mons if c.mana >= 5]
            low_m = [c.id for c in mons if c.mana <= 4]
            _add_from(bar_m, 10)
            _add_from(hi_m, 9)
            _add_from(low_m, 6)
            _add_from(spells, 9)
        else:  # combo
            act_m = [c.id for c in mons if len(c.actives) > 0 or getattr(c, "has_hidden_stance", False)]
            mid_m = [c.id for c in mons if 2 <= c.mana <= 6]
            _add_from(act_m, 15)
            _add_from(mid_m, 10)
            _add_from(spells, 9)

        # Fill any shortfall cleanly from all monsters/spells
        if len(deck) < DECK_SIZE:
            fallback = [c.id for c in mons] + spells
            _add_from(fallback, DECK_SIZE - len(deck))
        return deck[:DECK_SIZE]

    strat_map = {
        "anchor_strat_aggro": _build_strat_deck(202612101, "aggro"),
        "anchor_strat_midrange": _build_strat_deck(202612102, "midrange"),
        "anchor_strat_control": _build_strat_deck(202612103, "control"),
        "anchor_strat_combo": _build_strat_deck(202612104, "combo"),
    }
    try:
        _atomic_write_json(cache_path, {
            "version": 1,
            "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "stratified_decks": strat_map,
        })
    except Exception:
        pass
    return anchors + [(k, v) for k, v in strat_map.items()]


def _atomic_write_json(path: str, payload: Any) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
        f.flush()
        try:
            os.fsync(f.fileno())
        except OSError:
            pass
    for attempt in range(20):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            time.sleep(0.05 + 0.02 * attempt)
    shutil.copyfile(tmp, path)
    try:
        os.remove(tmp)
    except OSError:
        pass


def load_frozen_master_v3(
    db: Optional[CardDB] = None,
    frozen_dir: str = FROZEN_MASTER_DIR,
    allow_champion_fallback: bool = True,
) -> Tuple[FrozenMasterPlayerV3, Dict[str, Any]]:
    """
    Loads the frozen MasterFighterV3 checkpoint and verifies cryptographic Disk + RAM SHA-256.
    """
    db = db if db is not None else get_card_db()
    catalog = CardCatalogEncoderV3(db)
    meta_p = os.path.join(frozen_dir, "master_frozen_meta.json")
    pt_p = os.path.join(frozen_dir, "master_fighter_v3_frozen.pt")

    expected_disk = None
    expected_ram = None
    source_label = "graduated_frozen"

    if os.path.isfile(pt_p):
        if os.path.isfile(meta_p):
            meta = json.load(open(meta_p, "r", encoding="utf-8"))
            expected_disk = meta.get("disk_sha256")
            expected_ram = meta.get("ram_sha256")
    elif allow_champion_fallback:
        pt_p = os.path.join(MASTER_V3_DIR, "champion.pt")
        source_label = "champion_checkpoint"
        if not os.path.isfile(pt_p):
            raise FileNotFoundError(
                f"No frozen MasterFighterV3 found at '{frozen_dir}' or '{pt_p}'. Complete P2 first!"
            )
    else:
        raise FileNotFoundError(f"Graduated MasterFighterV3 not found at '{pt_p}'.")

    disk_sha = compute_file_sha256(pt_p)
    if expected_disk and disk_sha != expected_disk:
        raise RuntimeError(f"Disk SHA-256 mismatch on '{pt_p}': expected={expected_disk[:16]} got={disk_sha[:16]}")

    ckpt = torch.load(pt_p, map_location="cpu", weights_only=False)
    model = MasterFighterV3(catalog)
    load_master_state_dict_compat(model, ckpt["state_dict"])
    loaded_ram = compute_model_state_sha256(model)
    if expected_ram and loaded_ram != expected_ram:
        raise RuntimeError(f"RAM SHA-256 mismatch: expected={expected_ram[:16]} got={loaded_ram[:16]}")
    pilot = FrozenMasterPlayerV3(model, db=db, deterministic=True)

    info = {
        "source": source_label,
        "checkpoint_path": pt_p,
        "ram_sha256": pilot.ram_sha256,
        "checkpoint_ram_sha256": loaded_ram,
        "disk_sha256": disk_sha,
    }
    return pilot, info


@dataclass
class DeckLeagueConfigV3:
    generations: int = 5
    rounds_per_model_per_gen: int = 2
    candidates_per_round: int = 10
    screen_pairs_per_opponent: int = 1
    top_k_confirm: int = 2
    pairs_per_opponent: int = 4
    field_size: int = 6               # 6 Full-Power Diverse Roster Elites + Hall of Fame (zero weak Tier-1 canonicals!)
    min_fitness_delta: float = 0.005
    require_ci_positive: bool = True
    patience_to_settle: int = 4
    min_gen_to_settle: int = 6        # Never lock settled=True before Gen 6 so meta & synergies mature properly
    auto_unsettle_wr_floor: float = 46.0   # Auto-Unsettle settled model if meta-audit WR drops below 46%
    auto_unsettle_drop_delta: float = 6.0  # Or drops >= 6% below its settled_wr_pct (with >= 12 games)
    auto_unsettle_min_games: int = 12
    exclude_holdout: bool = False     # After Master graduation, all 1,500 cards are open for game balance
    model_ids: Optional[List[str]] = None  # None = all 42 models in ROSTER_40
    seed: int = 20261202
    decks_dir: str = V3_DECKS_OUT_DIR
    logs_dir: str = V3_LEAGUE_LOGS_DIR
    analytics_store_dir: str = V3_ANALYTICS_STORE_DIR
    dev_store_dir: str = ""             # "" -> auto sibling `logs_v3_dev` next to analytics_store_dir
    candidates_dir: str = ""            # "" -> auto sibling `logs_v3_candidates` next to analytics_store_dir
    analytics_history_dir: str = ""     # "" -> auto sibling `logs_v3_history` next to analytics_store_dir
    collect_dev_warehouse: bool = True  # Persist 100% of internal matches + candidates into compressed warehouses
    enable_deep_mechanics: bool = True  # V4.5 Deep Mechanics Telemetry (Hidden Stance A/B, Covenants, Win-More/Comeback, T1..T20 Mana, Co-Play Lift)
    use_anchor_decks: bool = True       # Include 8 fixed External Anchor decks in Final Clean Audit
    record_analytics_audit: bool = True
    audit_opponents_per_model: int = 6  # Matched duplicate-bridge pairs/model recorded into logs_v3 StatsStore
    workers: int = 0                    # 0 = 60% CPU thermal cap
    fresh_start: bool = False           # True = archive old decks/logs cleanly and start Generation 0 fresh!


class GenerationalDeckLeagueV3:
    """
    Runs Multi-Core Generational Full-Field Deck Evolution for all 42 Roster Models using an
    immutably frozen MasterFighterV3 (zero weight updates, cryptographic SHA-256 checks).
    """

    def __init__(
        self,
        frozen_pilot: FrozenMasterPlayerV3,
        pilot_info: Dict[str, Any],
        cfg: Optional[DeckLeagueConfigV3] = None,
        db: Optional[CardDB] = None,
    ) -> None:
        self.db = db if db is not None else get_card_db()
        self.cfg = cfg if cfg is not None else DeckLeagueConfigV3()
        self.pilot = frozen_pilot
        self.pilot_info = dict(pilot_info)
        self.rng = random.Random(self.cfg.seed)

        cd = ensure_canonical_decks(self.db)
        self.canonical_field: List[Tuple[str, List[int]]] = [
            (name, list(cd["decks"][name])) for name in cd["deck_names"]
        ]

        self.generation: int = 0
        self.last_rankings: List[Dict[str, Any]] = []
        if self.cfg.fresh_start:
            self._archive_previous_run_artifacts()
        prev_had_real_meta_field = False
        prev_had_dup_boss_field = False
        prev_rep_p = os.path.join(self.cfg.logs_dir, "balance_report_v3.json")
        if (not self.cfg.fresh_start) and os.path.isfile(prev_rep_p):
            try:
                prev_rep = json.load(open(prev_rep_p, "r", encoding="utf-8"))
                if isinstance(prev_rep, dict):
                    self.generation = int(prev_rep.get("generation", 0))
                    prev_fnames = prev_rep.get("field_names") or []
                    prev_had_real_meta_field = bool(prev_fnames) and all(
                        not str(fn).startswith("canon_") for fn in prev_fnames
                    )
                    base_ids = [str(fn).split(":")[-1] for fn in prev_fnames]
                    prev_had_dup_boss_field = len(base_ids) != len(set(base_ids))
                    if isinstance(prev_rep.get("rankings"), list) and prev_had_real_meta_field:
                        self.last_rankings = list(prev_rep["rankings"])
            except Exception:
                pass

        specs = [ROSTER_MAP[m] for m in self.cfg.model_ids] if self.cfg.model_ids else list(ROSTER_40)
        self.builders: Dict[str, DeckBuilderV3] = {}
        claimed_free: set[int] = set()
        reloaded_rank_rows: List[Dict[str, Any]] = []
        for idx, spec in enumerate(specs):
            if self.cfg.fresh_start:
                init_dk, prev_stale, prev_settled, prev_wr, prev_fit = None, 0, False, 50.0, 50.0
            else:
                init_dk, prev_stale, prev_settled, prev_wr, prev_fit = self._try_load_existing_deck(spec.model_id)
            excl = set(claimed_free) if spec.category == "Free" else None
            b = DeckBuilderV3(
                spec=spec,
                db=self.db,
                initial_deck=init_dk,
                exclude_holdout=self.cfg.exclude_holdout,
                free_excluded_ids=excl,
                seed=self.cfg.seed + idx * 101,
            )
            b._last_wr = prev_wr / 100.0 if init_dk is not None else 0.5
            # Preserve settled streak ONLY for genuinely competitive decks (>=40% WR) evaluated on a real field.
            # Auto-unlock any struggling deck (<40% WR) unless it already hit its full extended weak-ceiling patience!
            if init_dk is not None and prev_had_real_meta_field:
                if prev_wr < 40.0 and prev_stale < max(self.cfg.patience_to_settle * 2, 8):
                    b.stale_rounds = 0
                    b.settled = False
                elif prev_had_dup_boss_field and prev_wr < 40.0:
                    b.stale_rounds = 0
                    b.settled = False
                else:
                    b.stale_rounds = prev_stale
                    b.settled = prev_settled
                reloaded_rank_rows.append({
                    "model_id": spec.model_id,
                    "mean_wr_pct": prev_wr,
                    "fitness_pct": prev_fit,
                })
            self.builders[spec.model_id] = b
            if spec.category == "Free":
                claimed_free.update(b.deck)

        # If previous balance_report_v3 was mid-generation (< half roster), rebuild full ranking from all saved decks
        if len(self.last_rankings) < max(6, len(self.builders) // 2) and len(reloaded_rank_rows) >= len(self.last_rankings):
            reloaded_rank_rows.sort(key=lambda r: (-r["fitness_pct"], -r["mean_wr_pct"]))
            self.last_rankings = reloaded_rank_rows

        self.hall_of_fame: List[Tuple[str, List[int]]] = []
        # Resolve 3 independent non-destructive analytics warehouse roots
        base_parent = os.path.dirname(os.path.abspath(self.cfg.analytics_store_dir))
        self.dev_store_dir = self.cfg.dev_store_dir or (
            V3_DEV_STORE_DIR
            if os.path.abspath(self.cfg.analytics_store_dir) == os.path.abspath(V3_ANALYTICS_STORE_DIR)
            else os.path.join(base_parent, "logs_v3_dev")
        )
        self.candidates_dir = self.cfg.candidates_dir or (
            V3_CANDIDATES_DIR
            if os.path.abspath(self.cfg.analytics_store_dir) == os.path.abspath(V3_ANALYTICS_STORE_DIR)
            else os.path.join(base_parent, "logs_v3_candidates")
        )
        self.analytics_history_dir = self.cfg.analytics_history_dir or (
            V3_ANALYTICS_HISTORY_DIR
            if os.path.abspath(self.cfg.analytics_store_dir) == os.path.abspath(V3_ANALYTICS_STORE_DIR)
            else os.path.join(base_parent, "logs_v3_history")
        )

        self.stats_store: Optional[StatsStore] = None
        if self.cfg.record_analytics_audit:
            os.makedirs(self.cfg.analytics_store_dir, exist_ok=True)
            os.makedirs(self.cfg.decks_dir, exist_ok=True)
            self.stats_store = StatsStore(
                logs_dir=self.cfg.analytics_store_dir,
                saved_models_dir=self.cfg.decks_dir,
                read_only=False,
                enable_deep_mechanics=self.cfg.enable_deep_mechanics,
            )

        # Layer 1: Independent Development Analytics Store (100% of internal dev matches, ZERO deletion)
        self.dev_stats_store: Optional[StatsStore] = None
        self._written_dev_uids: Set[str] = set()
        if self.cfg.collect_dev_warehouse:
            os.makedirs(self.dev_store_dir, exist_ok=True)
            os.makedirs(self.candidates_dir, exist_ok=True)
            self.dev_stats_store = StatsStore(
                logs_dir=self.dev_store_dir,
                saved_models_dir=self.cfg.decks_dir,
                read_only=False,
                enable_deep_mechanics=self.cfg.enable_deep_mechanics,
            )
            self._written_dev_uids = set(self.dev_stats_store.recorded_uids)

        # Layer 2: Candidate Deck Evolution Summary (loaded & accumulated across restarts)
        self.candidate_summary: Dict[str, Any] = self._load_candidate_summary()

        if int(self.cfg.workers) > 0:
            self.num_workers = int(self.cfg.workers)
        elif len(self.builders) >= 10:
            self.num_workers = max(1, int(round((os.cpu_count() or 4) * 0.60)))  # ~60% CPU thermal cap
        else:
            self.num_workers = 1  # Single-process lean path for small unit tests

        # V4 DeckSynergyNet + Persistent Experience Replay + Adaptive Exploration
        self.catalog = CardCatalogEncoderV3(self.db)
        self.synergy_net = DeckSynergyNet(self.catalog)
        self.synergy_net.eval()
        self.synergy_net.refresh_card_cache()
        self.exp_store = DeckExperienceStore()
        self.last_synergy_stats: Dict[str, Any] = {"trained": False, "explore_rate": self.exp_store.explore_rate}
        self.exp_store_path = os.path.join(self.cfg.logs_dir, "exp_store_v4.json.gz")
        self.synergy_ckpt_path = os.path.join(self.cfg.logs_dir, "synergy_net_v4.pt")

        if not self.cfg.fresh_start:
            if os.path.isfile(self.exp_store_path) or os.path.isfile(self.exp_store_path + ".bak"):
                try:
                    exp_info = self.exp_store.load_compressed(self.exp_store_path)
                    if exp_info.get("loaded"):
                        self.last_synergy_stats["exp_restored"] = exp_info
                except Exception:
                    pass
            if os.path.isfile(self.synergy_ckpt_path):
                try:
                    compat = load_synergy_net_compat(self.synergy_net, self.synergy_ckpt_path)
                    self.synergy_net.eval()
                    self.synergy_net.refresh_card_cache()
                    if "explore_rate" in compat and not self.exp_store.deck_records:
                        self.exp_store.explore_rate = float(compat["explore_rate"])
                    if isinstance(compat.get("stats"), dict):
                        self.last_synergy_stats.update(compat["stats"])
                    self.last_synergy_stats["warm_started_compat"] = bool(compat.get("loaded", False))
                except Exception:
                    pass

    @staticmethod
    def _default_candidate_summary() -> Dict[str, Any]:
        return {
            "schema_version": 4,
            "total_candidates": 0,
            "stage1_only": 0,
            "stage2_confirmed": 0,
            "accepted_total": 0,
            "dev_matches_saved": 0,
            "reject_reasons": {},
            "mutation_roi": {},
            "card_waste": {},
            "model_evolution": {},
            "top_accepted_swaps": [],
            "top_rejected_swaps": [],
            "generation_curve": [],
            "updated_at": "",
        }

    def _load_candidate_summary(self) -> Dict[str, Any]:
        base = self._default_candidate_summary()
        p = os.path.join(self.candidates_dir, "candidate_summary.json")
        if self.cfg.fresh_start or not os.path.isfile(p):
            return base
        try:
            raw = json.load(open(p, "r", encoding="utf-8"))
            if isinstance(raw, dict):
                base.update(raw)
        except Exception:
            pass
        return base

    def _save_candidate_summary(self) -> None:
        if not self.cfg.collect_dev_warehouse:
            return
        os.makedirs(self.candidates_dir, exist_ok=True)
        self.candidate_summary["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
        _atomic_write_json(os.path.join(self.candidates_dir, "candidate_summary.json"), self.candidate_summary)

    def _save_brain_and_experience(self, syn_stats: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Atomically saves BOTH `exp_store_v4.json.gz` AND `synergy_net_v4.pt` with `.bak` recovery."""
        os.makedirs(self.cfg.logs_dir, exist_ok=True)
        t0 = time.perf_counter()
        exp_info = self.exp_store.save_compressed(self.exp_store_path)

        ckpt_payload = {
            "schema_version": 4,
            "state_dict": {k: v.detach().cpu() for k, v in self.synergy_net.state_dict().items()},
            "generation": self.generation,
            "explore_rate": float(self.exp_store.explore_rate),
            "stats": dict(syn_stats or self.last_synergy_stats),
            "saved_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        }
        tmp_pt = f"{self.synergy_ckpt_path}.{os.getpid()}.tmp"
        torch.save(ckpt_payload, tmp_pt)
        if os.path.isfile(self.synergy_ckpt_path) and os.path.getsize(self.synergy_ckpt_path) > 1024:
            try:
                shutil.copy2(self.synergy_ckpt_path, self.synergy_ckpt_path + ".bak")
            except Exception:
                pass
        os.replace(tmp_pt, self.synergy_ckpt_path)
        return {
            "exp_bytes": int(exp_info.get("bytes", 0)),
            "exp_decks": int(exp_info.get("n_decks", len(self.exp_store.deck_records))),
            "exp_swaps": int(exp_info.get("n_swaps", len(self.exp_store.swap_records))),
            "save_sec": round(time.perf_counter() - t0, 4),
        }

    def _ingest_dev_warehouse(
        self,
        match_records: Sequence[Dict[str, Any]],
        stats_tuples: Sequence[Tuple[Any, ...]],
        candidate_records: Sequence[Dict[str, Any]],
        *,
        flush_stats: bool = False,
    ) -> Tuple[int, float]:
        """
        Batched, gzipped, deduplicated persistence of ALL internal matches & candidates:
          - Appends unique match records to `logs_v3_dev/dev_matches_genXX.jsonl.gz`
          - Feeds unique matches into independent `dev_stats_store` (`logs_v3_dev/`)
          - Appends ALL candidates (S1 + S2, accepted & rejected) to `logs_v3_candidates/candidates_genXX.jsonl.gz`
          - Updates `candidate_summary` (Mutation ROI, Reject Reasons, Card Waste Autopsy, Swap Autopsy)
        Returns `(new_unique_matches_written, elapsed_write_seconds)`.
        """
        if not self.cfg.collect_dev_warehouse:
            return 0, 0.0
        t0 = time.perf_counter()
        gen = max(1, int(self.generation))
        new_matches = 0

        # 1. Batched gzipped JSONL write for unique internal development matches
        if match_records:
            os.makedirs(self.dev_store_dir, exist_ok=True)
            gz_path = os.path.join(self.dev_store_dir, f"dev_matches_gen{gen:02d}.jsonl.gz")
            lines_to_write: List[str] = []
            for mrec in match_records:
                muid = str(mrec.get("match_uid") or "")
                if muid and muid in self._written_dev_uids:
                    continue
                if muid:
                    self._written_dev_uids.add(muid)
                lines_to_write.append(json.dumps(mrec, ensure_ascii=False, separators=(",", ":")))
            if lines_to_write:
                with gzip.open(gz_path, "at", encoding="utf-8", compresslevel=3) as gf:
                    gf.write("\n".join(lines_to_write) + "\n")
                new_matches = len(lines_to_write)
                self.candidate_summary["dev_matches_saved"] = int(
                    self.candidate_summary.get("dev_matches_saved", 0)
                ) + new_matches

        # 2. Independent Development Analytics StatsStore (deduplicated by match_uid!)
        if self.dev_stats_store is not None and stats_tuples:
            pending_hist: List[str] = []
            for tup in stats_tuples:
                # Tuple format from evaluate_deck_vs_field: (mid_a, mid_b, res, (st_a, st_b), match_uid)
                mid_a, mid_b, res_obj = tup[0], tup[1], tup[2]
                if len(tup) >= 5 and isinstance(tup[3], (tuple, list)):
                    st_pair = (float(tup[3][0]), float(tup[3][1]))
                    m_uid = str(tup[4]) if tup[4] else None
                    m_meta = tup[5] if len(tup) >= 6 and isinstance(tup[5], dict) else {"generation": gen, "phase": "dev"}
                else:
                    st_pair = (float(tup[3]), float(tup[4]))
                    m_uid = str(tup[5]) if len(tup) >= 6 and tup[5] else None
                    m_meta = tup[6] if len(tup) >= 7 and isinstance(tup[6], dict) else {"generation": gen, "phase": "dev"}
                self.dev_stats_store.record_match(
                    str(mid_a),
                    str(mid_b),
                    res_obj,
                    st_pair,
                    pending_hist,
                    match_uid=m_uid,
                    meta=m_meta,
                )
            if pending_hist:
                self.dev_stats_store.flush_history(pending_hist)
            if flush_stats:
                for mid_s, b_s in self.builders.items():
                    self.dev_stats_store.set_settled_deck(mid_s, b_s.deck)
                self.dev_stats_store.save_all(include_heavy=True)

        # 3. Candidate Deck Evolution Warehouse (JSONL.GZ + rolling `candidate_summary`)
        if candidate_records:
            os.makedirs(self.candidates_dir, exist_ok=True)
            cand_gz = os.path.join(self.candidates_dir, f"candidates_gen{gen:02d}.jsonl.gz")
            csum = self.candidate_summary
            rej_map = csum.setdefault("reject_reasons", {})
            mut_map = csum.setdefault("mutation_roi", {})
            cw_map = csum.setdefault("card_waste", {})
            mevo_map = csum.setdefault("model_evolution", {})
            top_acc = csum.setdefault("top_accepted_swaps", [])
            top_rej = csum.setdefault("top_rejected_swaps", [])

            cand_lines: List[str] = []
            for cre in candidate_records:
                csum["total_candidates"] = int(csum.get("total_candidates", 0)) + 1
                adv = bool(cre.get("advanced_to_stage2", False))
                acc = bool(cre.get("accepted", False))
                if adv:
                    csum["stage2_confirmed"] = int(csum.get("stage2_confirmed", 0)) + 1
                else:
                    csum["stage1_only"] = int(csum.get("stage1_only", 0)) + 1
                if acc:
                    csum["accepted_total"] = int(csum.get("accepted_total", 0)) + 1

                r_key = str(cre.get("reject_reason") or ("accepted" if acc else "unknown"))
                rej_map[r_key] = int(rej_map.get(r_key, 0)) + 1

                mk = str(cre.get("mutation_kind") or "unknown")
                mr = mut_map.get(mk)
                if mr is None:
                    mr = {
                        "tried": 0, "advanced_s2": 0, "accepted": 0,
                        "sum_s1_delta_pct": 0.0, "sum_s2_delta_pct": 0.0,
                        "best_delta_pct": -999.0, "worst_delta_pct": 999.0,
                    }
                    mut_map[mk] = mr
                mr["tried"] = int(mr["tried"]) + 1
                base_f = float(cre.get("base_fitness_pct") if cre.get("base_fitness_pct") is not None else 0.0)
                s2_raw = cre.get("stage2_fitness_pct")
                s1_raw = cre.get("stage1_fitness_pct")
                s1_f = float(s1_raw) if s1_raw is not None else (float(s2_raw) if s2_raw is not None else base_f)
                s2_f = float(s2_raw) if s2_raw is not None else s1_f
                s1_d = s1_f - base_f
                mr["sum_s1_delta_pct"] = round(float(mr["sum_s1_delta_pct"]) + s1_d, 3)
                d_raw = cre.get("delta_fitness_pct")
                d_pct = float(d_raw) if d_raw is not None else s1_d
                if adv:
                    mr["advanced_s2"] = int(mr["advanced_s2"]) + 1
                    mr["sum_s2_delta_pct"] = round(float(mr["sum_s2_delta_pct"]) + d_pct, 3)
                if acc:
                    mr["accepted"] = int(mr["accepted"]) + 1
                if d_pct > float(mr["best_delta_pct"]):
                    mr["best_delta_pct"] = round(d_pct, 3)
                if d_pct < float(mr["worst_delta_pct"]):
                    mr["worst_delta_pct"] = round(d_pct, 3)

                mid_c = str(cre.get("model_id") or "")
                cur_f = s2_f if adv else s1_f
                if mid_c:
                    me = mevo_map.get(mid_c)
                    if me is None:
                        me = {"candidates": 0, "accepted": 0, "best_fitness_pct": 0.0, "last_fitness_pct": 0.0}
                        mevo_map[mid_c] = me
                    me["candidates"] = int(me["candidates"]) + 1
                    if acc:
                        me["accepted"] = int(me["accepted"]) + 1
                    me["last_fitness_pct"] = round(cur_f, 2)
                    if cur_f > float(me["best_fitness_pct"]):
                        me["best_fitness_pct"] = round(cur_f, 2)

                # Aggregate full per-card waste telemetry into `card_waste` AND keep compact top-waste per line
                c_ctx = cre.get("card_context") or {}
                top_w_list: List[Tuple[int, int, int, int, int]] = []
                for cid_k, cval in c_ctx.items():
                    if not isinstance(cval, dict):
                        continue
                    cid_s = str(int(cid_k))
                    dr = int(cval.get("drawn", 0))
                    pl = int(cval.get("played", 0))
                    sp = int(cval.get("sac_playable", 0))
                    sr = int(cval.get("sac_early_ramp", 0))
                    ps = int(cval.get("playable_skipped", 0))
                    ml = int(cval.get("mana_locked", 0))
                    bl = int(cval.get("blocked", 0))
                    acc_cw = cw_map.get(cid_s)
                    if acc_cw is None:
                        acc_cw = {"drawn": 0, "played": 0, "sac_playable": 0, "sac_early_ramp": 0, "playable_skipped": 0, "mana_locked": 0, "blocked": 0}
                        cw_map[cid_s] = acc_cw
                    acc_cw["drawn"] += dr
                    acc_cw["played"] += pl
                    acc_cw["sac_playable"] += sp
                    acc_cw["sac_early_ramp"] += sr
                    acc_cw["playable_skipped"] += ps
                    acc_cw["mana_locked"] += ml
                    acc_cw["blocked"] += bl
                    w_score = sp * 4 + ps * 2 + ml + bl
                    if w_score > 0:
                        top_w_list.append((w_score, int(cid_k), sp, ps, ml))
                top_w_list.sort(reverse=True)

                # Track Top-60 Accepted & Worst-60 Rejected swaps for instant Candidate Analytics autopsy
                swap_snap = {
                    "gen": int(cre.get("generation", gen)),
                    "model_id": mid_c,
                    "mutation_kind": mk,
                    "added": list(cre.get("added_cards") or [])[:6],
                    "removed": list(cre.get("removed_cards") or [])[:6],
                    "delta_pct": round(d_pct, 2),
                    "base_pct": round(base_f, 2),
                    "cand_pct": round(cur_f, 2),
                    "reason": r_key,
                }
                if acc:
                    top_acc.append(swap_snap)
                elif d_pct <= -1.0:
                    top_rej.append(swap_snap)

                # Compact JSONL row (replace verbose full card_context with top_waste_cards to save 75% space!)
                compact_cre = {k: v for k, v in cre.items() if k != "card_context"}
                compact_cre["top_waste_cards"] = [
                    {"cid": cid_i, "sac_p": sp_i, "skip": ps_i, "mlock": ml_i}
                    for _, cid_i, sp_i, ps_i, ml_i in top_w_list[:8]
                ]
                cand_lines.append(json.dumps(compact_cre, ensure_ascii=False, separators=(",", ":")))

            if len(top_acc) > 80:
                top_acc.sort(key=lambda x: -float(x.get("delta_pct", 0.0)))
                csum["top_accepted_swaps"] = top_acc[:60]
            if len(top_rej) > 80:
                top_rej.sort(key=lambda x: float(x.get("delta_pct", 0.0)))
                csum["top_rejected_swaps"] = top_rej[:60]

            if cand_lines:
                with gzip.open(cand_gz, "at", encoding="utf-8", compresslevel=3) as cgf:
                    cgf.write("\n".join(cand_lines) + "\n")

        return new_matches, (time.perf_counter() - t0)

    def _archive_previous_run_artifacts(self) -> None:
        """
        Safely moves any stale decks, league reports, and logs_v3 from a previous run into
        `logs/_archived_runs/fresh_<timestamp>/` so `--fresh-start` NEVER leaks old settled=True
        decks or pre-1500 card stats into the new run!
        """
        ts = time.strftime("%Y%m%d_%H%M%S")
        arch_root = os.path.join(os.path.dirname(self.cfg.logs_dir), "_archived_runs", f"fresh_{ts}")
        moved_any = False
        for label, path in (
            ("saved_models_v3_decks", self.cfg.decks_dir),
            ("logs_v3", self.cfg.analytics_store_dir),
        ):
            if os.path.isdir(path) and os.listdir(path):
                os.makedirs(arch_root, exist_ok=True)
                try:
                    shutil.move(path, os.path.join(arch_root, label))
                    os.makedirs(path, exist_ok=True)
                    moved_any = True
                except Exception:
                    pass
        for fn in ("balance_report_v3.json", "live_progress.json", "synergy_net_v4.pt", "exp_store_v4.json.gz"):
            fp = os.path.join(self.cfg.logs_dir, fn)
            if os.path.isfile(fp):
                os.makedirs(arch_root, exist_ok=True)
                try:
                    shutil.move(fp, os.path.join(arch_root, fn))
                    moved_any = True
                except Exception:
                    pass
        if moved_any:
            print(f"[V4 Fresh Start] Archived previous run decks/logs safely to '{arch_root}'.", flush=True)

    def _try_load_existing_deck(self, model_id: str) -> Tuple[Optional[List[int]], int, bool, float, float]:
        p = os.path.join(self.cfg.decks_dir, model_id, "settled_deck.json")
        if os.path.isfile(p):
            try:
                raw = json.load(open(p, "r", encoding="utf-8"))
                dk = extract_settled_deck_ids(raw, expected_len=DECK_SIZE)
                if len(dk) == DECK_SIZE:
                    met = raw.get("metrics") if isinstance(raw, dict) else {}
                    met = met if isinstance(met, dict) else {}
                    st = int(met.get("stale_rounds", 0))
                    is_set = bool(raw.get("settled", met.get("settled", False))) if isinstance(raw, dict) else False
                    wr_pct = float(met.get("mean_wr_pct", 50.0))
                    fit_pct = float(met.get("fitness_pct", wr_pct))
                    return dk, st, is_set, wr_pct, fit_pct
            except Exception:
                pass
        return None, 0, False, 50.0, 50.0

    def _verify_pilot_frozen(self) -> None:
        assert_frozen_unchanged(
            self.pilot.model,
            expected_ram_sha256=self.pilot_info["ram_sha256"],
            checkpoint_path=self.pilot_info.get("checkpoint_path"),
            expected_disk_sha256=self.pilot_info.get("disk_sha256"),
        )

    def _build_frozen_generation_field(self) -> List[Tuple[str, List[int]]]:
        """
        Constructs a Stratified, ZERO-Duplicate, Full-League Meta Field (Swiss-style bracket):
          - Guarantees ZERO duplicate `model_id` entries across Hall-of-Fame + current gen!
          - Keeps `field_size + 1` unique entries so `_field_for_model()` excludes exact self-mirrors.
          - When full rankings exist (>= 10 models):
              * 2 Top-Tier Elites (incl. 1 unique Hall of Fame champion — forces top meta mastery)
              * 2 Upper-Mid Contenders (ranks ~25%-55% — sharp gradient for rising decks)
              * 2 Lower-Mid Peers (ranks ~55%-85% — eliminates the 0% Boss Wall for weak decks!)
              * + 1 Reserve diverse Upper-Mid/Elite for self-mirror substitution
          - On Gen 1 (before rankings): diverse round-robin across all 6 Roster categories!
        """
        pool_target = self.cfg.field_size + 1
        field: List[Tuple[str, List[int]]] = []
        used_mids: set[str] = set()

        def _base_mid(label: str) -> str:
            return str(label).split(":")[-1]

        def _try_add(label: str, dk: List[int]) -> bool:
            bm = _base_mid(label)
            if bm in used_mids or len(field) >= pool_target:
                return False
            used_mids.add(bm)
            field.append((label, list(dk)))
            return True

        # 1. At most 1 unique recent Hall of Fame champion (prevents cyclic regression without crowding/duplicating!)
        if self.hall_of_fame:
            for h_name, h_dk in reversed(self.hall_of_fame[-3:]):
                if _try_add(h_name, h_dk):
                    break

        gen_tag = f"gen{max(0, self.generation - 1)}"
        ranked_valid = [
            str(r["model_id"]) for r in self.last_rankings if str(r.get("model_id")) in self.builders
        ]

        # 2. Stratified Full-League Bracket (2 Top Elites + 2 Upper-Mid + 2 Lower-Mid + Reserve)
        if len(ranked_valid) >= 10:
            n = len(ranked_valid)
            top_slice = ranked_valid[: max(3, int(0.18 * n))]
            upper_mid = ranked_valid[max(3, int(0.22 * n)) : max(6, int(0.55 * n))]
            lower_mid = ranked_valid[max(6, int(0.55 * n)) : max(9, int(0.86 * n))]
            # Rotate deterministically by generation so different mid-tier peers rotate cleanly across gens!
            rot = max(0, self.generation)
            if upper_mid:
                r1 = rot % len(upper_mid)
                upper_mid = upper_mid[r1:] + upper_mid[:r1]
            if lower_mid:
                r2 = (rot * 2) % len(lower_mid)
                lower_mid = lower_mid[r2:] + lower_mid[:r2]

            def _add_from_band(band: List[str], quota: int) -> None:
                added = 0
                seen_cats = {self.builders[m].spec.category for m in used_mids if m in self.builders}
                # Prefer unseen category first for maximum archetype diversity
                for mid in band:
                    if added >= quota or len(field) >= pool_target:
                        return
                    if mid in used_mids:
                        continue
                    if self.builders[mid].spec.category not in seen_cats:
                        if _try_add(f"{gen_tag}:{mid}", self.builders[mid].deck):
                            seen_cats.add(self.builders[mid].spec.category)
                            added += 1
                for mid in band:
                    if added >= quota or len(field) >= pool_target:
                        return
                    if _try_add(f"{gen_tag}:{mid}", self.builders[mid].deck):
                        added += 1

            # Target mix for field_size=6 (pool_target=7): 2 Top (incl. 1 HoF) + 2 Upper-Mid + 2 Lower-Mid + 1 Reserve
            top_needed = max(1, 2 - len(field))
            _add_from_band(top_slice, top_needed)
            _add_from_band(upper_mid, 2)
            _add_from_band(lower_mid, 2)
            _add_from_band(upper_mid + top_slice + lower_mid, pool_target - len(field))
        else:
            # Gen 1 or small unit test: diverse round-robin across all Roster categories
            ordered_mids: List[str] = list(ranked_valid)
            by_cat: Dict[str, List[str]] = {}
            for mid, b in self.builders.items():
                if mid not in ordered_mids:
                    by_cat.setdefault(b.spec.category, []).append(mid)
            cat_order = ["Free", "Playstyle", "Environment", "Tribe", "Anomaly", "Blitz"]
            cat_ptrs = {c: 0 for c in cat_order}
            progressed = True
            while progressed and len(ordered_mids) < len(self.builders):
                progressed = False
                for c in cat_order:
                    lst = by_cat.get(c) or []
                    ptr = cat_ptrs[c]
                    if ptr < len(lst):
                        ordered_mids.append(lst[ptr])
                        cat_ptrs[c] = ptr + 1
                        progressed = True
            for mid in ordered_mids:
                if len(field) >= pool_target:
                    break
                _try_add(f"{gen_tag}:{mid}", self.builders[mid].deck)

        # 3. Canonical fallback ONLY if tiny test roster had fewer decks than pool_target
        if len(field) < pool_target:
            for c_name, c_dk in self.canonical_field:
                if len(field) >= pool_target:
                    break
                _try_add(c_name, c_dk)

        return field[:pool_target]

    def _field_for_model(
        self, frozen_pool: List[Tuple[str, List[int]]], model_id: str
    ) -> List[Tuple[str, List[int]]]:
        """Returns `field_size` frozen opponents for `model_id` while excluding exact self-mirrors."""
        filtered = [item for item in frozen_pool if not item[0].endswith(f":{model_id}")]
        if len(filtered) >= self.cfg.field_size:
            return filtered[: self.cfg.field_size]
        return frozen_pool[: self.cfg.field_size]

    def _save_model_deck(self, model_id: str, deck: List[int], metrics: Dict[str, Any]) -> None:
        out_p = os.path.join(self.cfg.decks_dir, model_id, "settled_deck.json")
        is_set = bool(self.builders[model_id].settled)
        wr_pct = float(metrics.get("mean_wr_pct", 0.0))
        settled_quality = (
            str(metrics.get("settled_quality") or ("competitive" if wr_pct >= 40.0 else "weak_ceiling"))
            if is_set else "evolving"
        )
        payload = {
            "model_id": model_id,
            "generation": self.generation,
            "settled": is_set,
            "settled_quality": settled_quality,
            "master_ram_sha256": self.pilot_info["ram_sha256"],
            "metrics": metrics,
            "cards": [int(x) for x in deck],
        }
        _atomic_write_json(out_p, payload)
        if self.stats_store is not None:
            self.stats_store.set_settled_deck(model_id, deck)

    def _emit_p3_live(
        self,
        title: str,
        done: int,
        total: int,
        stats: str,
        gen_now: int,
        gen_target: int,
        progress_cb: Optional[Callable[[Dict[str, Any]], None]] = None,
    ) -> None:
        payload = {
            "generation": int(gen_now),
            "generations_target": int(max(gen_now, gen_target)),
            "done": int(done),
            "total": int(max(1, total)),
            "pct": round(100.0 * done / max(1, total), 1),
            "title": title,
            "stats": stats,
            "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        }
        try:
            _atomic_write_json(os.path.join(self.cfg.logs_dir, "live_progress.json"), payload)
        except Exception:
            pass
        if progress_cb is not None:
            try:
                progress_cb(payload)
            except Exception:
                pass

    def _build_audit_pairs(
        self,
        opponents_per_model: int,
        round_offset: Optional[int] = None,
    ) -> List[Tuple[str, List[int], str, List[int], int]]:
        """
        True Berger Circle-Method Round-Robin scheduler (ZERO isolated cliques!).
        Fixes the old `step * 7 % 42` bug where gcd(7, 42) == 7 partitioned the 42 models into
        7 isolated 6-model cliques covering only 17.1% of H2H pairs across all generations.
          - When `opponents_per_model >= n - 1`: yields ALL `n * (n - 1) / 2` = 861 unique pairs!
          - Otherwise: selects `opponents_per_model` disjoint circle rounds rotated by `self.generation`
            so every model plays fresh cross-league opponents each generation until 100% H2H coverage!
        """
        mids = sorted(self.builders.keys())
        n = len(mids)
        if n < 2:
            return []
        k_opp = max(1, min(n - 1, int(opponents_per_model)))

        # Build Berger circle list (pad with None if odd n)
        ring: List[Optional[str]] = list(mids)
        if len(ring) % 2 == 1:
            ring.append(None)
        m = len(ring)
        total_rounds = m - 1  # 41 perfect 21-pair rounds for n=42

        # Deterministic interleaved round ordering so even 6 rounds mix across all 6 roster categories
        if round_offset is None:
            start_r = ((max(1, self.generation) - 1) * k_opp) % total_rounds
        else:
            start_r = int(round_offset) % total_rounds

        # Precompute all `total_rounds` Berger rounds
        fixed = ring[0]
        rot = ring[1:]
        all_rounds: List[List[Tuple[str, str]]] = []
        for r in range(total_rounds):
            cur = [fixed] + rot
            r_pairs: List[Tuple[str, str]] = []
            for idx_p in range(m // 2):
                a = cur[idx_p]
                b = cur[m - 1 - idx_p]
                if a is not None and b is not None:
                    r_pairs.append((a, b))
            all_rounds.append(r_pairs)
            rot = [rot[-1]] + rot[:-1]

        # Interleave rounds by coprime stride (13 is coprime with 41!) for instant cross-category variety
        stride = 13 if total_rounds > 13 and (total_rounds % 13 != 0) else 1
        ordered_rounds = [all_rounds[(i * stride) % total_rounds] for i in range(total_rounds)]

        seen_pairs: set[Tuple[str, str]] = set()
        pairs: List[Tuple[str, List[int], str, List[int], int]] = []
        idx_c = 0
        mid_to_idx = {mid: i for i, mid in enumerate(mids)}
        n_pick = total_rounds if k_opp >= (n - 1) else k_opp
        for step in range(n_pick):
            r_pairs = ordered_rounds[(start_r + step) % total_rounds]
            for mid_a, mid_b in r_pairs:
                pk = (min(mid_a, mid_b), max(mid_a, mid_b))
                if pk in seen_pairs:
                    continue
                seen_pairs.add(pk)
                dk_a = list(self.builders[mid_a].deck)
                dk_b = list(self.builders[mid_b].deck)
                i_a, i_b = mid_to_idx[mid_a], mid_to_idx[mid_b]
                d_seed = deal_seed(self.cfg.seed + self.generation * 7919 + step * 313, i_a * 101 + i_b, idx_c)
                pairs.append((mid_a, dk_a, mid_b, dk_b, d_seed))
                idx_c += 2
        return pairs

    def run_fair_analytics_audit(
        self,
        opponents_per_model: Optional[int] = None,
        log_fn: Optional[Callable[[str], None]] = None,
        executor: Optional[ProcessPoolExecutor] = None,
        phase_tag: str = "gen_audit",
        pass_idx: int = 0,
    ) -> int:
        """
        Records clean duplicate-bridge evaluation matches across all evolved V3 decks
        piloted by the Cryptographically Frozen MasterFighterV3 directly into `logs_v3/`
        (`StatsStore`), populating ALL Analytics tabs with pure V3/V4 data + `match_uid` dedup!
        Uses multi-core workers when `executor` is active (~6x speedup).
        """
        if self.stats_store is None:
            return 0
        self._verify_pilot_frozen()
        # Keep StatsStore settled_deck & free10_decks 100% synced with live evolved V3 decks!
        for mid_s, b_s in self.builders.items():
            self.stats_store.set_settled_deck(mid_s, b_s.deck)
        k_opp = int(opponents_per_model or self.cfg.audit_opponents_per_model)
        raw_pairs = self._build_audit_pairs(k_opp)
        if not raw_pairs:
            return 0

        # Attach deterministic match_uid for both duplicate-bridge seats (ZERO double-counting!)
        pairs: List[Tuple[Any, ...]] = []
        for mid_a, dk_a, mid_b, dk_b, d_seed in raw_pairs:
            ha = compute_deck_hash(dk_a)
            hb = compute_deck_hash(dk_b)
            uid_a = _make_match_uid(phase_tag, self.generation, pass_idx, mid_a, mid_b, ha, hb, 0, d_seed)
            uid_b = _make_match_uid(phase_tag, self.generation, pass_idx, mid_b, mid_a, hb, ha, 0, d_seed)
            pairs.append((mid_a, dk_a, mid_b, dk_b, d_seed, uid_a, uid_b, phase_tag))

        pending_hist: List[str] = []
        matches_recorded = 0
        meta_common = {"generation": self.generation, "phase": phase_tag}

        if executor is not None and len(pairs) >= 8:
            chunk_sz = max(2, len(pairs) // max(1, self.num_workers * 2))
            chunks = [pairs[i : i + chunk_sz] for i in range(0, len(pairs), chunk_sz)]
            futs = [executor.submit(_p3_audit_pairs_task, ch) for ch in chunks]
            for fut in as_completed(futs):
                for mid_a, mid_b, res_a, st_a0, st_b1, res_b, st_b0, st_a1, uid_a, uid_b, _pt in fut.result():
                    if self.stats_store.record_match(mid_a, mid_b, res_a, (st_a0, st_b1), pending_hist, match_uid=uid_a, meta=meta_common):
                        matches_recorded += 1
                    if self.stats_store.record_match(mid_b, mid_a, res_b, (st_b0, st_a1), pending_hist, match_uid=uid_b, meta=meta_common):
                        matches_recorded += 1
        else:
            eng = BattleEngine(self.db)
            for mid_a, dk_a, mid_b, dk_b, d_seed, uid_a, uid_b, _pt in pairs:
                play_single_game_v3(eng, dk_a, dk_b, self.pilot, self.pilot, d_seed)
                res_a = eng.get_result()
                st_a0 = compute_style_score(self.builders[mid_a].spec, res_a, 0)
                st_b1 = compute_style_score(self.builders[mid_b].spec, res_a, 1)
                if self.stats_store.record_match(mid_a, mid_b, res_a, (st_a0, st_b1), pending_hist, match_uid=uid_a, meta=meta_common):
                    matches_recorded += 1

                play_single_game_v3(eng, dk_b, dk_a, self.pilot, self.pilot, d_seed)
                res_b = eng.get_result()
                st_b0 = compute_style_score(self.builders[mid_b].spec, res_b, 0)
                st_a1 = compute_style_score(self.builders[mid_a].spec, res_b, 1)
                if self.stats_store.record_match(mid_b, mid_a, res_b, (st_b0, st_a1), pending_hist, match_uid=uid_b, meta=meta_common):
                    matches_recorded += 1

        self.stats_store.flush_history(pending_hist)
        self.stats_store.save_all(include_heavy=True)
        self._verify_pilot_frozen()
        if log_fn:
            log_fn(
                f"[V4 Analytics Store] Recorded {matches_recorded} pure Frozen-Master matches "
                f"into '{self.cfg.analytics_store_dir}' (All Analytics tabs updated!)"
            )
        return matches_recorded

    def _record_round_observations(self, obs_list: List[Dict[str, Any]]) -> None:
        """
        Feeds 100% of learning signals into `DeckExperienceStore` (deduplicated by `eval_uid`):
          - Incumbent `orig_base_deck` (`phase="base_eval"`, full weight + card_context waste)
          - ALL Stage-1 screened candidates (`phase="stage1_screen"`, inverse-variance weighted + EB shrinkage!)
          - ALL Stage-2 confirmed finalists (`phase="stage2_confirm"`, full weight + accepted/rejected contrast!)
        """
        for ob in obs_list:
            mid = str(ob.get("model_id") or "")
            cat = str(ob.get("category") or "")
            gen = int(ob.get("generation", self.generation))
            dk = ob.get("deck")
            if dk:
                self.exp_store.record_deck_eval(
                    dk,
                    float(ob.get("base_fitness", 0.5)),
                    float(ob.get("base_wr", 0.5)),
                    ob.get("base_card_perf"),
                    model_id=mid,
                    category=cat,
                    phase="base_eval",
                    games_count=int(ob.get("base_games_count", 48)),
                    generation=gen,
                    mutation_kind="incumbent",
                    card_context=ob.get("base_card_context"),
                    eval_uid=ob.get("base_eval_uid"),
                )
            for s1 in ob.get("stage1_observations") or []:
                s1_mid = str(s1.get("model_id") or mid)
                s1_cat = str(s1.get("category") or cat)
                s1_g = int(s1.get("games_count", 12))
                s1_mk = str(s1.get("mutation_kind") or "stage1")
                s1_uid = s1.get("eval_uid")
                self.exp_store.record_deck_eval(
                    s1["cand"],
                    float(s1["cand_fitness"]),
                    float(s1["cand_wr"]),
                    s1.get("cand_card_perf"),
                    model_id=s1_mid,
                    category=s1_cat,
                    phase="stage1_screen",
                    games_count=s1_g,
                    generation=int(s1.get("generation", gen)),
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
                    model_id=s1_mid,
                    category=s1_cat,
                    phase="stage1_screen",
                    games_count=s1_g,
                    mutation_kind=s1_mk,
                    accepted=False,
                    eval_uid=(f"sw_{s1_uid}" if s1_uid else None),
                )
            for sw in ob.get("swap_observations") or []:
                sw_mid = str(sw.get("model_id") or mid)
                sw_cat = str(sw.get("category") or cat)
                sw_g = int(sw.get("games_count", 48))
                sw_mk = str(sw.get("mutation_kind") or "stage2")
                sw_uid = sw.get("eval_uid")
                self.exp_store.record_deck_eval(
                    sw["cand"],
                    float(sw["cand_fitness"]),
                    float(sw["cand_wr"]),
                    sw.get("cand_card_perf"),
                    model_id=sw_mid,
                    category=sw_cat,
                    phase="stage2_confirm",
                    games_count=sw_g,
                    generation=int(sw.get("generation", gen)),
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
                    model_id=sw_mid,
                    category=sw_cat,
                    phase="stage2_confirm",
                    games_count=sw_g,
                    mutation_kind=sw_mk,
                    accepted=bool(sw.get("accepted", False)),
                    eval_uid=(f"sw_{sw_uid}" if sw_uid else None),
                )

    def _build_ucb_map_for_builder(self, builder: DeckBuilderV3) -> Dict[int, float]:
        if not builder.legal_pool:
            return {}
        arr = self.exp_store.ucb_bonus_for_candidates(builder.deck, builder.legal_pool)
        return {int(cid): float(arr[i]) for i, cid in enumerate(builder.legal_pool)}

    def _evolve_free_model_parallel(
        self,
        builder: DeckBuilderV3,
        frozen_field: List[Tuple[str, List[int]]],
        m_idx: int,
        executor: ProcessPoolExecutor,
        stop_event: Optional[Any] = None,
    ) -> Tuple[Dict[str, Any], int, List[Dict[str, Any]], List[Dict[str, Any]], List[Tuple[Any, ...]]]:
        """Evolves a sequential Free-10 model using 2-Stage Screening + DeckSynergyNet + Full Dev Capture."""
        accepted_cnt = 0
        last_rec: Dict[str, Any] = {}
        all_candidates: List[Dict[str, Any]] = []
        all_dev_matches: List[Dict[str, Any]] = []
        all_dev_tuples: List[Tuple[Any, ...]] = []
        use_syn = self.synergy_net if len(self.exp_store.deck_records) >= 24 else None
        ucb_map = self._build_ucb_map_for_builder(builder)
        exp_rate = float(self.exp_store.explore_rate)
        collect_dev = bool(self.cfg.collect_dev_warehouse)
        mid = builder.spec.model_id
        cat = builder.spec.category

        for r_i in range(max(1, self.cfg.rounds_per_model_per_gen)):
            if stop_event is not None and stop_event.is_set():
                break
            if builder.settled and r_i > 0:
                break
            r_seed = self.cfg.seed + self.generation * 100003 + m_idx * 997 + r_i * 53
            n_cand = max(1, self.cfg.candidates_per_round)
            prev_wr_est = float(getattr(builder, "_last_wr", 0.5))
            struggling_hint = prev_wr_est < 0.40

            orig_base_deck = list(builder.deck)
            orig_base_hash = compute_deck_hash(orig_base_deck)

            labeled_cands = builder._generate_diverse_candidates_labeled(
                num_candidates=n_cand,
                struggling=struggling_hint,
                synergy_net=use_syn,
                ucb_map=ucb_map,
                explore_rate=exp_rate,
            )

            # Stage 1: Fair parallel screening of ALL candidates (record ALL 10!)
            top_k = max(1, int(self.cfg.top_k_confirm))
            scr_pairs = int(self.cfg.screen_pairs_per_opponent)
            stage1_evals: Dict[int, Dict[str, Any]] = {}
            finalist_indices: List[int] = []
            if len(labeled_cands) > top_k and self.cfg.pairs_per_opponent > scr_pairs:
                scr_seed = r_seed + 9101
                s_futs = [
                    executor.submit(
                        _p3_eval_single_deck_task,
                        {
                            "slot_idx": idx_s,
                            "model_id": mid,
                            "deck": dk,
                            "field_decks": frozen_field,
                            "pairs_per_opponent": scr_pairs,
                            "base_seed": scr_seed,
                            "collect_matches": collect_dev,
                            "collect_stats_tuples": collect_dev,
                            "match_meta": {
                                "generation": self.generation,
                                "round": r_i,
                                "phase": "stage1_screen",
                                "mutation_kind": mk,
                            },
                        },
                    )
                    for idx_s, (mk, dk) in enumerate(labeled_cands)
                ]
                s_res = []
                for fut in as_completed(s_futs):
                    s_idx, s_ev = fut.result()
                    stage1_evals[s_idx] = s_ev
                    if collect_dev:
                        all_dev_matches.extend(s_ev.get("match_records") or [])
                        all_dev_tuples.extend(s_ev.get("stats_tuples") or [])
                    s_res.append((float(s_ev["fitness"]), s_idx))
                s_res.sort(key=lambda x: -x[0])
                finalist_indices = [idx_s for _, idx_s in s_res[:top_k]]
            else:
                finalist_indices = list(range(len(labeled_cands)))

            finalist_set = set(finalist_indices)

            # Stage 2: Full parallel statistical confirmation on orig_base + finalists
            stage2_payloads: List[Dict[str, Any]] = [
                {
                    "slot_idx": 0,
                    "model_id": mid,
                    "deck": orig_base_deck,
                    "field_decks": frozen_field,
                    "pairs_per_opponent": self.cfg.pairs_per_opponent,
                    "base_seed": r_seed,
                    "collect_matches": collect_dev,
                    "collect_stats_tuples": collect_dev,
                    "match_meta": {
                        "generation": self.generation,
                        "round": r_i,
                        "phase": "base_eval",
                        "mutation_kind": "incumbent",
                    },
                }
            ]
            for pos_f, orig_ci in enumerate(finalist_indices):
                mk_f, dk_f = labeled_cands[orig_ci]
                stage2_payloads.append({
                    "slot_idx": pos_f + 1,
                    "model_id": mid,
                    "deck": dk_f,
                    "field_decks": frozen_field,
                    "pairs_per_opponent": self.cfg.pairs_per_opponent,
                    "base_seed": r_seed,
                    "collect_matches": collect_dev,
                    "collect_stats_tuples": collect_dev,
                    "match_meta": {
                        "generation": self.generation,
                        "round": r_i,
                        "phase": "stage2_confirm",
                        "mutation_kind": mk_f,
                    },
                })
            futs = [executor.submit(_p3_eval_single_deck_task, pl) for pl in stage2_payloads]
            evals: Dict[int, Dict[str, Any]] = {}
            for fut in as_completed(futs):
                slot_idx, ev = fut.result()
                evals[slot_idx] = ev
                if collect_dev:
                    all_dev_matches.extend(ev.get("match_records") or [])
                    all_dev_tuples.extend(ev.get("stats_tuples") or [])

            base_eval = evals[0]
            builder._update_card_perf(base_eval.get("card_perf"))
            struggling = float(base_eval["mean_wr"]) < 0.40
            ci_q = 0.15 if struggling else 0.05
            eff_patience = max(int(self.cfg.patience_to_settle) * 2, 8) if struggling else int(self.cfg.patience_to_settle)
            allow_settle_now = self.generation >= int(self.cfg.min_gen_to_settle)

            # Build Stage-1 observations for ALL screened candidates
            stage1_obs: List[Dict[str, Any]] = []
            for idx_s, s_ev in stage1_evals.items():
                mk_s, dk_s = labeled_cands[idx_s]
                added_s, removed_s = _diff_deck_cards(orig_base_deck, dk_s)
                c_hash = str(s_ev.get("deck_hash") or compute_deck_hash(dk_s))
                stage1_obs.append({
                    "base": orig_base_deck,
                    "cand": list(dk_s),
                    "deck_hash": c_hash,
                    "added": added_s,
                    "removed": removed_s,
                    "cand_fitness": float(s_ev["fitness"]),
                    "cand_wr": float(s_ev["mean_wr"]),
                    "cand_card_perf": s_ev.get("card_perf"),
                    "cand_card_context": s_ev.get("card_context"),
                    "delta_fitness": float(s_ev["fitness"] - base_eval["fitness"]),
                    "games_count": int(s_ev.get("games_count", scr_pairs * 2 * len(frozen_field))),
                    "model_id": mid,
                    "category": cat,
                    "generation": self.generation,
                    "phase": "stage1_screen",
                    "mutation_kind": mk_s,
                    "advanced_to_stage2": idx_s in finalist_set,
                    "eval_uid": f"s1_g{self.generation}_r{r_i}_{mid}_{c_hash}_{idx_s}",
                })

            best_pos: Optional[int] = None
            best_cand = None
            best_eval = None
            best_dec = None
            stage2_decisions: Dict[int, Tuple[bool, Dict[str, Any], Dict[str, Any]]] = {}
            for pos_f, orig_ci in enumerate(finalist_indices):
                mk_f, f_dk = labeled_cands[orig_ci]
                c_eval = evals[pos_f + 1]
                acc, dec = paired_difference_accept(
                    c_eval["pair_scores"],
                    base_eval["pair_scores"],
                    c_eval["fitness"],
                    base_eval["fitness"],
                    min_fitness_delta=self.cfg.min_fitness_delta,
                    require_ci_positive=self.cfg.require_ci_positive,
                    ci_quantile=ci_q,
                    seed=r_seed + pos_f * 31,
                )
                stage2_decisions[orig_ci] = (acc, dec, c_eval)
                if acc and (best_eval is None or c_eval["fitness"] > best_eval["fitness"]):
                    best_pos = orig_ci
                    best_cand = f_dk
                    best_eval = c_eval
                    best_dec = dec

            swap_obs: List[Dict[str, Any]] = []
            for orig_ci, (mk_c, dk_c) in enumerate(labeled_cands):
                added_c, removed_c = _diff_deck_cards(orig_base_deck, dk_c)
                c_hash = compute_deck_hash(dk_c)
                s1_ev = stage1_evals.get(orig_ci)
                adv = orig_ci in stage2_decisions
                if adv:
                    acc_i, dec_i, s2_ev = stage2_decisions[orig_ci]
                    is_winner = (best_pos == orig_ci)
                    if is_winner:
                        rej_reason = "accepted"
                    elif acc_i:
                        rej_reason = "outperformed_by_sibling"
                    elif float(dec_i.get("fitness_delta_pct", 0.0)) < self.cfg.min_fitness_delta * 100.0:
                        rej_reason = "below_min_fitness_delta"
                    else:
                        rej_reason = "ci_not_positive"
                    s2_g = int(s2_ev.get("games_count", self.cfg.pairs_per_opponent * 2 * len(frozen_field)))
                    swap_obs.append({
                        "base": orig_base_deck,
                        "cand": list(dk_c),
                        "deck_hash": c_hash,
                        "added": added_c,
                        "removed": removed_c,
                        "cand_fitness": float(s2_ev["fitness"]),
                        "cand_wr": float(s2_ev["mean_wr"]),
                        "cand_card_perf": s2_ev.get("card_perf"),
                        "cand_card_context": s2_ev.get("card_context"),
                        "delta_fitness": float(s2_ev["fitness"] - base_eval["fitness"]),
                        "games_count": s2_g,
                        "model_id": mid,
                        "category": cat,
                        "generation": self.generation,
                        "phase": "stage2_confirm",
                        "mutation_kind": mk_c,
                        "accepted": is_winner,
                        "reject_reason": rej_reason,
                        "decision": dec_i,
                        "eval_uid": f"s2_g{self.generation}_r{r_i}_{mid}_{c_hash}_{orig_ci}",
                    })
                    ctx_src = s2_ev.get("card_context") or {}
                    s2_fit_pct = float(s2_ev["fitness_pct"])
                    s2_wr_pct = float(s2_ev["mean_wr_pct"])
                    delta_pct = round(float(s2_ev["fitness"] - base_eval["fitness"]) * 100.0, 2)
                else:
                    is_winner = False
                    rej_reason = "screened_out_stage1"
                    ctx_src = (s1_ev.get("card_context") if s1_ev else None) or {}
                    s2_fit_pct = None
                    s2_wr_pct = None
                    delta_pct = round(
                        (float(s1_ev["fitness"]) - float(base_eval["fitness"])) * 100.0, 2
                    ) if s1_ev else 0.0

                w_tot = {"sac_playable": 0, "mana_locked": 0, "playable_skipped": 0, "blocked": 0}
                for cv in ctx_src.values():
                    if isinstance(cv, dict):
                        w_tot["sac_playable"] += int(cv.get("sac_playable", 0))
                        w_tot["mana_locked"] += int(cv.get("mana_locked", 0))
                        w_tot["playable_skipped"] += int(cv.get("playable_skipped", 0))
                        w_tot["blocked"] += int(cv.get("blocked", 0))

                all_candidates.append({
                    "generation": self.generation,
                    "round": r_i,
                    "model_id": mid,
                    "category": cat,
                    "parent_hash": orig_base_hash,
                    "deck_hash": c_hash,
                    "mutation_kind": mk_c,
                    "added_cards": added_c,
                    "removed_cards": removed_c,
                    "base_fitness_pct": round(float(base_eval["fitness_pct"]), 2),
                    "base_wr_pct": round(float(base_eval["mean_wr_pct"]), 2),
                    "stage1_fitness_pct": round(float(s1_ev["fitness_pct"]), 2) if s1_ev else round(float(base_eval["fitness_pct"]), 2),
                    "stage1_wr_pct": round(float(s1_ev["mean_wr_pct"]), 2) if s1_ev else round(float(base_eval["mean_wr_pct"]), 2),
                    "advanced_to_stage2": adv,
                    "stage2_fitness_pct": round(s2_fit_pct, 2) if s2_fit_pct is not None else None,
                    "stage2_wr_pct": round(s2_wr_pct, 2) if s2_wr_pct is not None else None,
                    "delta_fitness_pct": delta_pct,
                    "accepted": is_winner,
                    "reject_reason": rej_reason,
                    "waste_totals": w_tot,
                    "card_context": ctx_src,
                })

            # Ingest ALL base + Stage-1 + Stage-2 observations with TRUE `orig_base_deck`!
            self._record_round_observations([{
                "deck": orig_base_deck,
                "model_id": mid,
                "category": cat,
                "generation": self.generation,
                "round": r_i,
                "base_fitness": float(base_eval["fitness"]),
                "base_wr": float(base_eval["mean_wr"]),
                "base_card_perf": base_eval.get("card_perf"),
                "base_card_context": base_eval.get("card_context"),
                "base_games_count": int(base_eval.get("games_count", self.cfg.pairs_per_opponent * 2 * len(frozen_field))),
                "base_eval_uid": f"base_g{self.generation}_r{r_i}_{mid}_{orig_base_hash}",
                "stage1_observations": stage1_obs,
                "swap_observations": swap_obs,
            }])

            if best_cand is not None and best_eval is not None and best_dec is not None:
                builder.deck = best_cand
                builder.stale_rounds = 0
                builder.settled = False
                final_eval = best_eval
                builder._update_card_perf(best_eval.get("card_perf"))
                accepted = True
                accepted_cnt += 1
            else:
                builder.stale_rounds += 1
                if allow_settle_now and builder.stale_rounds >= eff_patience:
                    builder.settled = True
                final_eval = base_eval
                accepted = False
                best_dec = {"accepted": False, "fitness_delta_pct": 0.0, "wr_delta_pct": 0.0}
            builder._last_wr = float(final_eval["mean_wr"])
            settled_quality = (
                ("competitive" if float(final_eval["mean_wr_pct"]) >= 40.0 else "weak_ceiling")
                if builder.settled else "evolving"
            )

            last_rec = {
                "model_id": mid,
                "accepted": accepted,
                "settled": builder.settled,
                "settled_quality": settled_quality,
                "stale_rounds": builder.stale_rounds,
                "mean_wr_pct": final_eval["mean_wr_pct"],
                "worst_matchup_pct": final_eval["worst_matchup_pct"],
                "style_mastery_pct": final_eval["style_mastery_pct"],
                "fitness_pct": final_eval["fitness_pct"],
                "ci95_2s_pct": final_eval["ci95_2s_pct"],
                "decision": best_dec,
            }
            builder.history.append(last_rec)
        return last_rec, accepted_cnt, all_candidates, all_dev_matches, all_dev_tuples

    def auto_unsettle_on_meta_shift(
        self,
        gen_rows: List[Dict[str, Any]],
    ) -> List[str]:
        """
        Re-opens previously settled models if their empirical win rate against the live meta
        declines significantly (with minimum sample size & hysteresis to prevent flip-flopping).
        """
        unsettled: List[str] = []
        min_g = max(1, int(self.cfg.auto_unsettle_min_games))
        wr_floor = float(self.cfg.auto_unsettle_wr_floor)
        drop_d = float(self.cfg.auto_unsettle_drop_delta)
        for row in gen_rows:
            mid = str(row.get("model_id", ""))
            b = self.builders.get(mid)
            if b is None or not b.settled:
                continue
            cur_wr = float(row.get("mean_wr_pct", 50.0))
            games_n = int(row.get("base_games_count", 0) or row.get("matches", min_g))
            if games_n < min_g:
                continue
            dropped_below_floor = cur_wr < wr_floor
            dropped_from_peak = (b.settled_wr_pct > 0.0) and ((b.settled_wr_pct - cur_wr) >= drop_d) and (cur_wr < 50.0)
            if dropped_below_floor or dropped_from_peak:
                b.settled = False
                b.stale_rounds = 0
                row["settled"] = False
                row["auto_unsettled"] = True
                unsettled.append(mid)
        return unsettled

    def _write_balance_report(
        self,
        gen_rows: List[Dict[str, Any]],
        accepted_total: int,
        audit_matches: int,
        frozen_field: List[Tuple[str, List[int]]],
        dt: float,
        dev_matches_in_gen: int = 0,
        candidates_in_gen: int = 0,
        write_overhead_sec: float = 0.0,
    ) -> Dict[str, Any]:
        unsettled_ids = self.auto_unsettle_on_meta_shift(gen_rows)
        decks_map = {mid: list(b.deck) for mid, b in self.builders.items()}
        diversity = compute_league_diversity_metrics(decks_map, self.db)
        try:
            append_deck_archive(
                os.path.join(self.cfg.logs_dir, "deck_archive_history.json"),
                self.generation,
                decks_map,
                {r["model_id"]: {"wr_pct": r.get("mean_wr_pct"), "fitness_pct": r.get("fitness_pct"), "settled": r.get("settled")} for r in gen_rows},
            )
        except Exception:
            pass
        sorted_rows = sorted(gen_rows, key=lambda r: (-r["fitness_pct"], -r["mean_wr_pct"]))
        weak_styles = [r for r in reversed(sorted_rows) if r["mean_wr_pct"] < 45.0]
        strong_styles = [r for r in sorted_rows if r["mean_wr_pct"] > 55.0]
        report = {
            "generation": self.generation,
            "elapsed_sec": dt,
            "models_evaluated": len(sorted_rows),
            "accepted_swaps": accepted_total,
            "settled_count": sum(1 for r in sorted_rows if r["settled"]),
            "auto_unsettled_models": unsettled_ids,
            "diversity": diversity,
            "analytics_matches_recorded": audit_matches,
            "dev_matches_recorded": int(dev_matches_in_gen),
            "dev_matches_total": int(self.candidate_summary.get("dev_matches_saved", 0)),
            "candidates_evaluated": int(candidates_in_gen),
            "candidates_total": int(self.candidate_summary.get("total_candidates", 0)),
            "write_overhead_sec": round(float(write_overhead_sec), 3),
            "field_size": len(frozen_field),
            "field_names": [n for n, _ in frozen_field],
            "master_ram_sha256": self.pilot_info["ram_sha256"],
            "master_disk_sha256": self.pilot_info["disk_sha256"],
            "freeze_verified": True,
            "synergy_net": dict(self.last_synergy_stats),
            "explore_rate": round(float(self.exp_store.explore_rate), 4),
            "balance_flags": {
                "underpowered_styles_lt45": [r["model_id"] for r in weak_styles],
                "overpowered_styles_gt55": [r["model_id"] for r in strong_styles],
            },
            "rankings": sorted_rows,
            "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        }
        _atomic_write_json(os.path.join(self.cfg.logs_dir, "balance_report_v3.json"), report)
        return report

    def run_generation(
        self,
        log_fn: Optional[Callable[[str], None]] = None,
        progress_cb: Optional[Callable[[Dict[str, Any]], None]] = None,
        stop_event: Optional[Any] = None,
        gen_target: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Executes one complete Multi-Core Generational Full-Field evolution cycle across all models."""
        self._verify_pilot_frozen()
        t0 = time.time()
        self.generation += 1
        g_tgt = int(gen_target) if gen_target is not None else max(self.generation, self.cfg.generations)
        frozen_field = self._build_frozen_generation_field()

        gen_rows: List[Dict[str, Any]] = []
        accepted_total = 0
        dev_matches_in_gen = 0
        candidates_in_gen = 0
        write_overhead_sec = 0.0
        total_models = max(1, len(self.builders))
        use_mp = self.num_workers > 1 and total_models >= 10
        sd_cpu = {k: v.detach().cpu() for k, v in self.pilot.model.state_dict().items()} if use_mp else {}
        syn_sd_cpu = {k: v.detach().cpu() for k, v in self.synergy_net.state_dict().items()} if use_mp else {}
        use_syn_now = len(self.exp_store.deck_records) >= 24

        executor: Optional[ProcessPoolExecutor] = None
        audit_matches = 0
        completed_models = 0
        try:
            if use_mp:
                self._emit_p3_live(
                    f"[V4 P3 Gen {self.generation}/{g_tgt}] Launching {self.num_workers} CPU workers (60% thermal cap)...",
                    0,
                    total_models + 1,
                    f"Loading Frozen Master V4 + SynergyNet onto {self.num_workers} CPU cores...",
                    self.generation,
                    g_tgt,
                    progress_cb=progress_cb,
                )
                executor = ProcessPoolExecutor(
                    max_workers=self.num_workers,
                    initializer=_p3_worker_init,
                    initargs=(sd_cpu, syn_sd_cpu),
                )

            # Fast initial Analytics seed if `logs_v3/` is completely empty -> lights up all Analytics tabs immediately!
            if (
                self.cfg.record_analytics_audit
                and self.stats_store is not None
                and sum(int(r.get("matches", 0)) for r in self.stats_store.roster.values()) == 0
                and (stop_event is None or not stop_event.is_set())
            ):
                self._emit_p3_live(
                    f"[V4 P3 Gen {self.generation}/{g_tgt} | Initial Seed] Writing fast baseline matches to logs_v3/...",
                    0,
                    total_models + 1,
                    f"Populating Analytics tabs immediately ({self.num_workers} CPU workers)...",
                    self.generation,
                    g_tgt,
                    progress_cb=progress_cb,
                )
                self.run_fair_analytics_audit(
                    opponents_per_model=min(3, self.cfg.audit_opponents_per_model),
                    log_fn=log_fn,
                    executor=executor,
                    phase_tag="initial_seed",
                )

            all_items = list(self.builders.items())
            indep_items = [(idx, mid, b) for idx, (mid, b) in enumerate(all_items) if b.spec.category != "Free"]
            free_items = [(idx, mid, b) for idx, (mid, b) in enumerate(all_items) if b.spec.category == "Free"]
            if len(free_items) > 1:
                shift = (self.generation - 1) % len(free_items)
                free_items = free_items[shift:] + free_items[:shift]

            weak_cap_lim = max(int(self.cfg.patience_to_settle) * 2, 8)
            for _, _, b in indep_items + free_items:
                if b.settled and float(getattr(b, "_last_wr", 0.5)) < 0.40 and b.stale_rounds < weak_cap_lim:
                    b.settled = False
                    b.stale_rounds = 0

            allow_settle_gen = self.generation >= int(self.cfg.min_gen_to_settle)

            # Phase A: Independent models (32 models) — FULL MULTI-CORE PARALLEL!
            if executor is not None and indep_items:
                futs = {}
                for m_idx, mid, builder in indep_items:
                    payload = {
                        "model_id": mid,
                        "deck": list(builder.deck),
                        "exclude_holdout": self.cfg.exclude_holdout,
                        "builder_seed": self.cfg.seed + self.generation * 1009 + m_idx * 131,
                        "stale_rounds": builder.stale_rounds,
                        "settled": builder.settled,
                        "card_perf_scores": dict(builder.card_perf_scores),
                        "field_decks": self._field_for_model(frozen_field, mid),
                        "rounds": self.cfg.rounds_per_model_per_gen,
                        "generation": self.generation,
                        "m_idx": m_idx,
                        "cfg_seed": self.cfg.seed,
                        "candidates_per_round": self.cfg.candidates_per_round,
                        "screen_pairs_per_opponent": self.cfg.screen_pairs_per_opponent,
                        "top_k_confirm": self.cfg.top_k_confirm,
                        "pairs_per_opponent": self.cfg.pairs_per_opponent,
                        "min_fitness_delta": self.cfg.min_fitness_delta,
                        "require_ci_positive": self.cfg.require_ci_positive,
                        "patience_to_settle": self.cfg.patience_to_settle,
                        "allow_settle": allow_settle_gen,
                        "use_synergy_net": use_syn_now,
                        "ucb_map": self._build_ucb_map_for_builder(builder),
                        "explore_rate": float(self.exp_store.explore_rate),
                        "collect_dev_data": bool(self.cfg.collect_dev_warehouse),
                    }
                    futs[executor.submit(_p3_evolve_independent_task, payload)] = mid

                for fut in as_completed(futs):
                    res = fut.result()
                    mid = res["model_id"]
                    builder = self.builders[mid]
                    builder.deck = res["deck"]
                    builder.stale_rounds = res["stale_rounds"]
                    builder.settled = res["settled"]
                    builder.card_perf_scores = res["card_perf_scores"]
                    last_rec = res["last_rec"]
                    builder._last_wr = float(last_rec.get("mean_wr_pct", 50.0)) / 100.0
                    self._record_round_observations(res.get("round_obs") or [])

                    c_recs = res.get("candidate_records") or []
                    d_matches = res.get("dev_match_records") or []
                    d_tuples = res.get("dev_stats_tuples") or []
                    candidates_in_gen += len(c_recs)
                    accepted_total += int(res["accepted_cnt"])
                    completed_models += 1

                    nm_w, dt_w = self._ingest_dev_warehouse(
                        d_matches, d_tuples, c_recs, flush_stats=(completed_models % 8 == 0)
                    )
                    dev_matches_in_gen += nm_w
                    write_overhead_sec += dt_w

                    self._save_model_deck(mid, builder.deck, last_rec)
                    gen_rows.append({
                        "model_id": mid,
                        "category": builder.spec.category,
                        "display_name": builder.spec.display_name,
                        "mean_wr_pct": last_rec["mean_wr_pct"],
                        "worst_matchup_pct": last_rec["worst_matchup_pct"],
                        "style_mastery_pct": last_rec.get("style_mastery_pct", 0.0),
                        "fitness_pct": last_rec["fitness_pct"],
                        "settled": builder.settled,
                        "accepted_in_gen": last_rec["accepted"],
                    })
                    el = max(0.1, time.time() - t0)
                    eta_s = (el / completed_models) * (total_models - completed_models)
                    eta_txt = f"ETA {int(eta_s // 60)}m {int(eta_s % 60):02d}s"
                    self._emit_p3_live(
                        f"[V4 P3 Gen {self.generation}/{g_tgt} | {completed_models}/{total_models} ({self.num_workers}T)] Finished {builder.spec.display_name}",
                        completed_models,
                        total_models + 1,
                        f"Swaps={accepted_total} | DevM={dev_matches_in_gen} | Settled={sum(1 for r in gen_rows if r['settled'])}/{completed_models} | {eta_txt} | FreezeSHA=OK",
                        self.generation,
                        g_tgt,
                        progress_cb=progress_cb,
                    )
                    if log_fn:
                        sw_tag = "IMPROVED" if last_rec["accepted"] else ("SETTLED" if builder.settled else "kept")
                        log_fn(
                            f"[P3 G{self.generation} | {completed_models}/{total_models}] {mid}: "
                            f"WR={last_rec['mean_wr_pct']:.1f}% | Worst={last_rec['worst_matchup_pct']:.1f}% "
                            f"| Style={last_rec.get('style_mastery_pct', 0.0):.0f}% | {sw_tag}"
                        )
                    if completed_models % 6 == 0:
                        self._write_balance_report(
                            gen_rows, accepted_total, 0, frozen_field[: self.cfg.field_size],
                            round(time.time() - t0, 1), dev_matches_in_gen, candidates_in_gen, write_overhead_sec,
                        )
                        self._save_candidate_summary()
                    if stop_event is not None and stop_event.is_set():
                        for rem_f in futs:
                            rem_f.cancel()
                        break
            else:
                eng = BattleEngine(self.db)
                for m_idx, mid, builder in indep_items:
                    if stop_event is not None and stop_event.is_set():
                        break
                    last_rec = {}
                    m_field = self._field_for_model(frozen_field, mid)
                    m_cands: List[Dict[str, Any]] = []
                    m_matches: List[Dict[str, Any]] = []
                    m_tuples: List[Tuple[Any, ...]] = []
                    for r_i in range(max(1, self.cfg.rounds_per_model_per_gen)):
                        if stop_event is not None and stop_event.is_set():
                            break
                        if builder.settled and r_i > 0:
                            break
                        r_seed = self.cfg.seed + self.generation * 100003 + m_idx * 997 + r_i * 53
                        last_rec = builder.evolve_one_round(
                            frozen_pilot=self.pilot,
                            field_decks=m_field,
                            num_candidates=self.cfg.candidates_per_round,
                            pairs_per_opponent=self.cfg.pairs_per_opponent,
                            base_seed=r_seed,
                            min_fitness_delta=self.cfg.min_fitness_delta,
                            require_ci_positive=self.cfg.require_ci_positive,
                            patience_to_settle=self.cfg.patience_to_settle,
                            eng=eng,
                            synergy_net=(self.synergy_net if use_syn_now else None),
                            ucb_map=self._build_ucb_map_for_builder(builder),
                            explore_rate=float(self.exp_store.explore_rate),
                            screen_pairs_per_opponent=self.cfg.screen_pairs_per_opponent,
                            top_k_confirm=self.cfg.top_k_confirm,
                            allow_settle=allow_settle_gen,
                            generation=self.generation,
                            round_idx=r_i,
                            collect_dev_data=bool(self.cfg.collect_dev_warehouse),
                        )
                        builder._last_wr = float(last_rec.get("mean_wr_pct", 50.0)) / 100.0
                        orig_dk = last_rec.pop("orig_base_deck", None) or list(builder.deck)
                        self._record_round_observations([{
                            "deck": list(orig_dk),
                            "model_id": mid,
                            "category": builder.spec.category,
                            "generation": self.generation,
                            "round": r_i,
                            "base_fitness": last_rec.get("base_fitness", 0.5),
                            "base_wr": last_rec.get("base_wr", 0.5),
                            "base_card_perf": last_rec.pop("base_card_perf", {}),
                            "base_card_context": last_rec.pop("base_card_context", {}),
                            "base_games_count": int(last_rec.pop("base_games_count", 48)),
                            "base_eval_uid": last_rec.pop("base_eval_uid", None),
                            "stage1_observations": last_rec.pop("stage1_observations", []),
                            "swap_observations": last_rec.pop("swap_observations", []),
                        }])
                        m_cands.extend(last_rec.pop("candidate_records", []))
                        m_matches.extend(last_rec.pop("dev_match_records", []))
                        m_tuples.extend(last_rec.pop("dev_stats_tuples", []))
                        if last_rec["accepted"]:
                            accepted_total += 1
                    if not last_rec:
                        continue
                    completed_models += 1
                    candidates_in_gen += len(m_cands)
                    nm_w, dt_w = self._ingest_dev_warehouse(
                        m_matches, m_tuples, m_cands, flush_stats=(completed_models % 8 == 0)
                    )
                    dev_matches_in_gen += nm_w
                    write_overhead_sec += dt_w
                    self._save_model_deck(mid, builder.deck, last_rec)
                    gen_rows.append({
                        "model_id": mid,
                        "category": builder.spec.category,
                        "display_name": builder.spec.display_name,
                        "mean_wr_pct": last_rec["mean_wr_pct"],
                        "worst_matchup_pct": last_rec["worst_matchup_pct"],
                        "style_mastery_pct": last_rec.get("style_mastery_pct", 0.0),
                        "fitness_pct": last_rec["fitness_pct"],
                        "settled": builder.settled,
                        "accepted_in_gen": last_rec["accepted"],
                    })

            # Phase B: 10 Free Models — Sequential for strict 0-overlap disjointness, with FULL Stage-1/2 + Dev Capture!
            eng_seq = BattleEngine(self.db)
            for m_idx, mid, builder in free_items:
                if stop_event is not None and stop_event.is_set():
                    break
                other_free_cards: set[int] = set()
                for omid, ob in self.builders.items():
                    if omid != mid and ob.spec.category == "Free":
                        other_free_cards.update(ob.deck)
                builder.set_free_excluded_ids(other_free_cards)

                m_field = self._field_for_model(frozen_field, mid)
                m_cands = []
                m_matches = []
                m_tuples = []
                if executor is not None:
                    last_rec, acc_c, m_cands, m_matches, m_tuples = self._evolve_free_model_parallel(
                        builder, m_field, m_idx, executor, stop_event=stop_event
                    )
                    accepted_total += acc_c
                else:
                    last_rec = {}
                    for r_i in range(max(1, self.cfg.rounds_per_model_per_gen)):
                        if stop_event is not None and stop_event.is_set():
                            break
                        if builder.settled and r_i > 0:
                            break
                        r_seed = self.cfg.seed + self.generation * 100003 + m_idx * 997 + r_i * 53
                        last_rec = builder.evolve_one_round(
                            frozen_pilot=self.pilot,
                            field_decks=m_field,
                            num_candidates=self.cfg.candidates_per_round,
                            pairs_per_opponent=self.cfg.pairs_per_opponent,
                            base_seed=r_seed,
                            min_fitness_delta=self.cfg.min_fitness_delta,
                            require_ci_positive=self.cfg.require_ci_positive,
                            patience_to_settle=self.cfg.patience_to_settle,
                            eng=eng_seq,
                            synergy_net=(self.synergy_net if use_syn_now else None),
                            ucb_map=self._build_ucb_map_for_builder(builder),
                            explore_rate=float(self.exp_store.explore_rate),
                            screen_pairs_per_opponent=self.cfg.screen_pairs_per_opponent,
                            top_k_confirm=self.cfg.top_k_confirm,
                            allow_settle=allow_settle_gen,
                            generation=self.generation,
                            round_idx=r_i,
                            collect_dev_data=bool(self.cfg.collect_dev_warehouse),
                        )
                        builder._last_wr = float(last_rec.get("mean_wr_pct", 50.0)) / 100.0
                        orig_dk = last_rec.pop("orig_base_deck", None) or list(builder.deck)
                        self._record_round_observations([{
                            "deck": list(orig_dk),
                            "model_id": mid,
                            "category": builder.spec.category,
                            "generation": self.generation,
                            "round": r_i,
                            "base_fitness": last_rec.get("base_fitness", 0.5),
                            "base_wr": last_rec.get("base_wr", 0.5),
                            "base_card_perf": last_rec.pop("base_card_perf", {}),
                            "base_card_context": last_rec.pop("base_card_context", {}),
                            "base_games_count": int(last_rec.pop("base_games_count", 48)),
                            "base_eval_uid": last_rec.pop("base_eval_uid", None),
                            "stage1_observations": last_rec.pop("stage1_observations", []),
                            "swap_observations": last_rec.pop("swap_observations", []),
                        }])
                        m_cands.extend(last_rec.pop("candidate_records", []))
                        m_matches.extend(last_rec.pop("dev_match_records", []))
                        m_tuples.extend(last_rec.pop("dev_stats_tuples", []))
                        if last_rec["accepted"]:
                            accepted_total += 1
                if not last_rec:
                    continue
                completed_models += 1
                candidates_in_gen += len(m_cands)
                nm_w, dt_w = self._ingest_dev_warehouse(
                    m_matches, m_tuples, m_cands, flush_stats=(completed_models % 8 == 0)
                )
                dev_matches_in_gen += nm_w
                write_overhead_sec += dt_w
                self._save_model_deck(mid, builder.deck, last_rec)
                gen_rows.append({
                    "model_id": mid,
                    "category": builder.spec.category,
                    "display_name": builder.spec.display_name,
                    "mean_wr_pct": last_rec["mean_wr_pct"],
                    "worst_matchup_pct": last_rec["worst_matchup_pct"],
                    "style_mastery_pct": last_rec.get("style_mastery_pct", 0.0),
                    "fitness_pct": last_rec["fitness_pct"],
                    "settled": builder.settled,
                    "accepted_in_gen": last_rec["accepted"],
                })
                el = max(0.1, time.time() - t0)
                eta_s = (el / max(1, completed_models)) * max(0, total_models - completed_models)
                eta_txt = f"ETA {int(eta_s // 60)}m {int(eta_s % 60):02d}s"
                self._emit_p3_live(
                    f"[V4 P3 Gen {self.generation}/{g_tgt} | {completed_models}/{total_models} ({self.num_workers}T)] Finished {builder.spec.display_name}",
                    completed_models,
                    total_models + 1,
                    f"Swaps={accepted_total} | DevM={dev_matches_in_gen} | Settled={sum(1 for r in gen_rows if r['settled'])}/{completed_models} | {eta_txt} | FreezeSHA=OK",
                    self.generation,
                    g_tgt,
                    progress_cb=progress_cb,
                )
                if log_fn:
                    sw_tag = "IMPROVED" if last_rec["accepted"] else ("SETTLED" if builder.settled else "kept")
                    log_fn(
                        f"[P3 G{self.generation} | {completed_models}/{total_models}] {mid}: "
                        f"WR={last_rec['mean_wr_pct']:.1f}% | Worst={last_rec['worst_matchup_pct']:.1f}% | {sw_tag}"
                    )

            # Phase C: Full Multi-Core Analytics Audit into `logs_v3/`
            if self.cfg.record_analytics_audit and (stop_event is None or not stop_event.is_set()):
                self._emit_p3_live(
                    f"[V4 P3 Gen {self.generation}/{g_tgt} | Analytics Audit] Recording pure Frozen-Master matches ({self.num_workers}T)...",
                    total_models,
                    total_models + 1,
                    f"{completed_models}/{total_models} models evolved (Swaps={accepted_total}) | Updating Analytics tabs...",
                    self.generation,
                    g_tgt,
                    progress_cb=progress_cb,
                )
                audit_matches = self.run_fair_analytics_audit(
                    log_fn=log_fn, executor=executor, phase_tag="gen_audit"
                )
        finally:
            if executor is not None:
                executor.shutdown(wait=False, cancel_futures=True)
            # Crash/Interrupt safety: ALWAYS flush dev_stats_store + candidate_summary + exp_store!
            if self.cfg.collect_dev_warehouse and completed_models > 0:
                t_fl = time.perf_counter()
                if self.dev_stats_store is not None:
                    for mid_s, b_s in self.builders.items():
                        self.dev_stats_store.set_settled_deck(mid_s, b_s.deck)
                    self.dev_stats_store.save_all(include_heavy=True)
                self._save_candidate_summary()
                write_overhead_sec += (time.perf_counter() - t_fl)

        self._verify_pilot_frozen()
        # Train DeckSynergyNet on ALL real match outcomes (Base + ALL 10 Stage-1 + Stage-2 + Card Waste!)
        syn_stats = train_synergy_net(
            self.synergy_net,
            self.exp_store,
            self.db,
            epochs=8,
            seed=self.cfg.seed + self.generation * 71,
        )
        acc_rate = float(accepted_total) / float(max(1, len(gen_rows) * max(1, self.cfg.rounds_per_model_per_gen)))
        new_exp = self.exp_store.update_adaptive_explore_rate(
            acc_rate, syn_stats.get("val_mae") if syn_stats.get("trained") else None
        )
        syn_stats["explore_rate"] = round(new_exp, 4)
        self.last_synergy_stats = syn_stats
        save_info = self._save_brain_and_experience(syn_stats)
        write_overhead_sec += float(save_info.get("save_sec", 0.0))

        dt = round(time.time() - t0, 1)
        # Append per-generation learning curve snapshot into `candidate_summary.json`
        if self.cfg.collect_dev_warehouse:
            curve = self.candidate_summary.setdefault("generation_curve", [])
            curve.append({
                "generation": self.generation,
                "models_evaluated": len(gen_rows),
                "candidates_evaluated": candidates_in_gen,
                "accepted_swaps": accepted_total,
                "dev_matches_saved": dev_matches_in_gen,
                "exp_decks": int(syn_stats.get("n_decks", len(self.exp_store.deck_records))),
                "exp_stage1_decks": int(syn_stats.get("n_stage1_decks", 0)),
                "exp_stage2_decks": int(syn_stats.get("n_stage2_decks", 0)),
                "exp_swaps": int(syn_stats.get("n_swaps", len(self.exp_store.swap_records))),
                "val_mae": syn_stats.get("val_mae"),
                "waste_loss": syn_stats.get("waste_loss"),
                "swap_loss": syn_stats.get("swap_loss"),
                "explore_rate": round(new_exp, 4),
                "elapsed_sec": dt,
                "write_overhead_sec": round(write_overhead_sec, 3),
                "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            })
            self._save_candidate_summary()

        report = self._write_balance_report(
            gen_rows, accepted_total, audit_matches, frozen_field[: self.cfg.field_size],
            dt, dev_matches_in_gen, candidates_in_gen, write_overhead_sec,
        )
        self.last_rankings = report["rankings"]

        if self.last_rankings:
            top_mid = self.last_rankings[0]["model_id"]
            self.hall_of_fame.append((f"hof_g{self.generation}:{top_mid}", list(self.builders[top_mid].deck)))
            if len(self.hall_of_fame) > 12:
                self.hall_of_fame.pop(0)

        self._emit_p3_live(
            f"[V4 P3 Gen {self.generation}/{g_tgt} | COMPLETE ({dt}s)] DevM={dev_matches_in_gen:,} | AuditM={audit_matches:,} | Exp={len(self.exp_store.deck_records):,}",
            total_models + 1,
            total_models + 1,
            f"Swaps={accepted_total} | Settled={report['settled_count']}/{len(gen_rows)} | ValMAE={syn_stats.get('val_mae', '-')} | FreezeSHA=OK",
            self.generation,
            g_tgt,
            progress_cb=progress_cb,
        )
        if log_fn:
            top = self.last_rankings[0] if self.last_rankings else {"model_id": "-", "fitness_pct": 0.0}
            bot = self.last_rankings[-1] if self.last_rankings else {"model_id": "-", "fitness_pct": 0.0}
            log_fn(
                f"[V4 Deck League Gen {self.generation}] Models={len(gen_rows)} | Swaps={accepted_total} "
                f"| DevMatches={dev_matches_in_gen:,} | Cands={candidates_in_gen:,} | IO={write_overhead_sec:.2f}s "
                f"| ExpDecks={len(self.exp_store.deck_records):,} | ValMAE={syn_stats.get('val_mae', '-')} "
                f"| Top={top['model_id']} ({top['fitness_pct']}%) | Weakest={bot['model_id']} ({bot['fitness_pct']}%) | {dt}s"
            )
        return report

    def run_final_clean_round_robin_audit(
        self,
        rounds_multiplier: int = 3,
        use_anchors: Optional[bool] = None,
        anchor_passes: Optional[int] = None,
        log_fn: Optional[Callable[[str], None]] = None,
    ) -> Dict[str, Any]:
        """
        Statistically Rigorous Final Competitive Audit (Layer 3 — Final Competitive Analytics):
          1. NEVER deletes or hides `logs_v3_dev/` (Development Analytics) or `logs_v3_candidates/`
             (Candidate Deck Analytics)!
          2. Snapshots any existing `logs_v3/` non-destructively into browsable `logs_v3_history/run_<ts>/`.
          3. Runs `rounds_multiplier` (default 3 = 5,166 matches for 42 models) independent-seed
             Full Berger Round-Robin passes with 2-seat duplicate-bridge swapping & `match_uid` dedup.
          4. Runs an External Anchor Gauntlet against 8 fixed external Anchor decks (4 Canonical +
             4 Stratified Random Archetype decks) × 2 duplicate-bridge seats × `anchor_passes` to
             detect closed-meta echo-chamber inflation!
          5. Computes exact 95% Wilson Confidence Intervals per model + per-card sample-adequacy
             metrics — NEVER claiming 100% certainty without statistical proof!
        """
        self._verify_pilot_frozen()
        t0 = time.time()
        ts = time.strftime("%Y%m%d_%H%M%S")
        passes = max(1, int(rounds_multiplier))
        do_anchors = self.cfg.use_anchor_decks if use_anchors is None else bool(use_anchors)
        a_passes = max(1, int(anchor_passes if anchor_passes is not None else passes))

        # Non-destructive snapshot of prior logs_v3 into browsable logs_v3_history/
        hist_snapshot_dir = os.path.join(self.analytics_history_dir, f"run_{ts}")
        if os.path.isdir(self.cfg.analytics_store_dir) and os.listdir(self.cfg.analytics_store_dir):
            os.makedirs(self.analytics_history_dir, exist_ok=True)
            shutil.move(self.cfg.analytics_store_dir, hist_snapshot_dir)
            if log_fn:
                log_fn(
                    f"[Final Clean Audit] Preserved prior logs_v3 -> '{hist_snapshot_dir}' "
                    f"(logs_v3_dev & logs_v3_candidates untouched!)"
                )

        os.makedirs(self.cfg.analytics_store_dir, exist_ok=True)
        self.stats_store = StatsStore(
            logs_dir=self.cfg.analytics_store_dir,
            saved_models_dir=self.cfg.decks_dir,
            read_only=False,
            enable_deep_mechanics=self.cfg.enable_deep_mechanics,
        )
        for mid_s, b_s in self.builders.items():
            self.stats_store.set_settled_deck(mid_s, b_s.deck)

        n_models = len(self.builders)
        use_mp = self.num_workers > 1 and n_models >= 10
        sd_cpu = {k: v.detach().cpu() for k, v in self.pilot.model.state_dict().items()} if use_mp else {}
        syn_sd_cpu = {k: v.detach().cpu() for k, v in self.synergy_net.state_dict().items()} if use_mp else {}

        rr_recorded = 0
        anchor_recorded = 0
        per_model_rr: Dict[str, List[float]] = {m: [0.0, 0.0] for m in self.builders}
        per_model_anc: Dict[str, List[float]] = {m: [0.0, 0.0] for m in self.builders}
        per_anchor_stats: Dict[str, List[float]] = {}
        anchor_names: List[str] = []

        executor: Optional[ProcessPoolExecutor] = None
        try:
            if use_mp:
                executor = ProcessPoolExecutor(
                    max_workers=self.num_workers,
                    initializer=_p3_worker_init,
                    initargs=(sd_cpu, syn_sd_cpu),
                )

            # Part A: Multi-Pass Independent-Seed Full Berger Round-Robin (2-seat duplicate-bridge)
            for pass_i in range(passes):
                self.generation += 1  # shifts deal_seed cleanly across independent passes
                if log_fn:
                    log_fn(
                        f"[Final Clean Audit] Round-Robin Pass {pass_i + 1}/{passes}: "
                        f"Evaluating {n_models * (n_models - 1) // 2} pairs x 2 seats = {n_models * (n_models - 1)} matches..."
                    )
                rr_recorded += self.run_fair_analytics_audit(
                    opponents_per_model=max(1, n_models - 1),
                    log_fn=log_fn,
                    executor=executor,
                    phase_tag="final_clean_rr",
                    pass_idx=pass_i + 1,
                )

            # Snapshot pure Round-Robin wins/games per model before Anchor Gauntlet
            for mid_m in self.builders:
                rec_m = self.stats_store.roster.get(mid_m, {})
                m_cnt = int(rec_m.get("matches", 0))
                w_eq = float(rec_m.get("wins", 0)) + 0.5 * float(rec_m.get("draws", 0))
                per_model_rr[mid_m] = [w_eq, float(m_cnt)]

            # Part B: External Anchor Gauntlet (8 fixed external Anchor decks x 2 seats x anchor_passes)
            if do_anchors:
                anchors = ensure_external_anchor_decks(self.db)
                anchor_names = [a_name for a_name, _ in anchors]
                for a_name in anchor_names:
                    per_anchor_stats[a_name] = [0.0, 0.0]  # [anchor_wins_equiv, games]

                mids_sorted = sorted(self.builders.keys())
                anc_pairs: List[Tuple[Any, ...]] = []
                for p_i in range(a_passes):
                    pass_seed_base = self.cfg.seed + 777001 + (p_i + 1) * 104729
                    for m_i, mid_m in enumerate(mids_sorted):
                        dk_m = list(self.builders[mid_m].deck)
                        hm = compute_deck_hash(dk_m)
                        for a_i, (a_name, a_dk) in enumerate(anchors):
                            ha = compute_deck_hash(a_dk)
                            d_seed = deal_seed(pass_seed_base, m_i * 97 + a_i * 13 + 7, p_i * 2 + a_i)
                            uid_a = _make_match_uid("final_anchor", self.generation, p_i + 1, mid_m, a_name, hm, ha, 0, d_seed)
                            uid_b = _make_match_uid("final_anchor", self.generation, p_i + 1, a_name, mid_m, ha, hm, 0, d_seed)
                            anc_pairs.append((mid_m, dk_m, a_name, list(a_dk), d_seed, uid_a, uid_b, "final_anchor"))

                if log_fn:
                    log_fn(
                        f"[Final Clean Audit] External Anchor Gauntlet ({len(anchors)} fixed anchors x {a_passes} pass(es) "
                        f"= {len(anc_pairs) * 2:,} matches across {n_models} models)..."
                    )

                pending_hist: List[str] = []
                anc_meta = {"generation": self.generation, "phase": "final_anchor"}

                def _tally_anchor_result(mid_x: str, mid_y: str, res_obj: Any, st_x: float, st_y: float, u_id: str) -> None:
                    nonlocal anchor_recorded
                    if self.stats_store.record_match(mid_x, mid_y, res_obj, (st_x, st_y), pending_hist, match_uid=u_id, meta=anc_meta):
                        anchor_recorded += 1
                        if mid_x in per_model_anc and mid_y in per_anchor_stats:
                            w_m = 1.0 if res_obj.winner == 0 else (0.5 if res_obj.winner not in (0, 1) else 0.0)
                            per_model_anc[mid_x][0] += w_m
                            per_model_anc[mid_x][1] += 1.0
                            per_anchor_stats[mid_y][0] += (1.0 - w_m)
                            per_anchor_stats[mid_y][1] += 1.0
                        elif mid_y in per_model_anc and mid_x in per_anchor_stats:
                            w_m = 1.0 if res_obj.winner == 1 else (0.5 if res_obj.winner not in (0, 1) else 0.0)
                            per_model_anc[mid_y][0] += w_m
                            per_model_anc[mid_y][1] += 1.0
                            per_anchor_stats[mid_x][0] += (1.0 - w_m)
                            per_anchor_stats[mid_x][1] += 1.0

                if executor is not None and len(anc_pairs) >= 8:
                    chunk_sz = max(4, len(anc_pairs) // max(1, self.num_workers * 2))
                    chunks = [anc_pairs[i : i + chunk_sz] for i in range(0, len(anc_pairs), chunk_sz)]
                    futs = [executor.submit(_p3_audit_pairs_task, ch) for ch in chunks]
                    for fut in as_completed(futs):
                        for mid_a, mid_b, res_a, st_a0, st_b1, res_b, st_b0, st_a1, uid_a, uid_b, _pt in fut.result():
                            _tally_anchor_result(mid_a, mid_b, res_a, st_a0, st_b1, uid_a)
                            _tally_anchor_result(mid_b, mid_a, res_b, st_b0, st_a1, uid_b)
                else:
                    eng = BattleEngine(self.db)
                    for mid_a, dk_a, mid_b, dk_b, d_seed, uid_a, uid_b, _pt in anc_pairs:
                        spec_a = ROSTER_MAP.get(mid_a)
                        spec_b = ROSTER_MAP.get(mid_b)
                        play_single_game_v3(eng, dk_a, dk_b, self.pilot, self.pilot, d_seed)
                        res_a = eng.get_result()
                        st_a0 = compute_style_score(spec_a, res_a, 0) if spec_a is not None else 0.0
                        st_b1 = compute_style_score(spec_b, res_a, 1) if spec_b is not None else 0.0
                        _tally_anchor_result(mid_a, mid_b, res_a, st_a0, st_b1, uid_a)

                        play_single_game_v3(eng, dk_b, dk_a, self.pilot, self.pilot, d_seed)
                        res_b = eng.get_result()
                        st_b0 = compute_style_score(spec_b, res_b, 0) if spec_b is not None else 0.0
                        st_a1 = compute_style_score(spec_a, res_b, 1) if spec_a is not None else 0.0
                        _tally_anchor_result(mid_b, mid_a, res_b, st_b0, st_a1, uid_b)

                self.stats_store.flush_history(pending_hist)
                self.stats_store.save_all(include_heavy=True)
        finally:
            if executor is not None:
                executor.shutdown(wait=False, cancel_futures=True)

        # Compute Real Statistical Confidence Intervals (95% Wilson CI) & Card Sample Adequacy
        model_ci_rows: Dict[str, Dict[str, Any]] = {}
        halfwidths_overall: List[float] = []
        halfwidths_rr: List[float] = []
        for mid_m in sorted(self.builders.keys()):
            rec_m = self.stats_store.roster.get(mid_m, {})
            tot_g = int(rec_m.get("matches", 0))
            tot_w = float(rec_m.get("wins", 0)) + 0.5 * float(rec_m.get("draws", 0))
            o_lo, o_hi, o_hw = _wilson_ci95(tot_w, tot_g)

            rr_w, rr_g = per_model_rr[mid_m]
            rr_lo, rr_hi, rr_hw = _wilson_ci95(rr_w, int(rr_g))

            an_w, an_g = per_model_anc[mid_m]
            an_lo, an_hi, an_hw = _wilson_ci95(an_w, int(an_g))

            halfwidths_overall.append(o_hw)
            halfwidths_rr.append(rr_hw)
            model_ci_rows[mid_m] = {
                "overall_games": tot_g,
                "overall_wr_pct": round(100.0 * tot_w / max(1, tot_g), 2),
                "overall_ci95_low": o_lo,
                "overall_ci95_high": o_hi,
                "overall_ci95_halfwidth_pct": o_hw,
                "rr_games": int(rr_g),
                "rr_wr_pct": round(100.0 * rr_w / max(1.0, rr_g), 2),
                "rr_ci95_halfwidth_pct": rr_hw,
                "anchor_games": int(an_g),
                "anchor_wr_pct": round(100.0 * an_w / max(1.0, an_g), 2) if an_g > 0 else None,
                "anchor_ci95_halfwidth_pct": an_hw if an_g > 0 else None,
            }

        # Card sample adequacy across all catalog cards
        cs_map = self.stats_store.card_stats or {}
        plays_list = [int(v.get("played", 0)) for v in cs_map.values()]
        cards_any = sum(1 for p in plays_list if p > 0)
        cards_20 = sum(1 for p in plays_list if p >= 20)
        cards_40 = sum(1 for p in plays_list if p >= 40)
        cards_100 = sum(1 for p in plays_list if p >= 100)

        max_hw = max(halfwidths_overall) if halfwidths_overall else 50.0
        med_hw = float(np.median(halfwidths_overall)) if halfwidths_overall else 50.0
        max_rr_hw = max(halfwidths_rr) if halfwidths_rr else 50.0
        if max_hw <= 4.5:
            verdict = "strong_statistical_precision"
        elif max_hw <= 7.5:
            verdict = "moderate_statistical_precision"
        else:
            verdict = "preliminary_increase_audit_passes"

        anchor_summary = {
            a_name: {
                "games": int(vals[1]),
                "anchor_wr_pct": round(100.0 * vals[0] / max(1.0, vals[1]), 2),
                "roster_wr_vs_anchor_pct": round(100.0 * (vals[1] - vals[0]) / max(1.0, vals[1]), 2),
            }
            for a_name, vals in per_anchor_stats.items()
        }
        roster_vs_anchors_w = sum(v[0] for v in per_model_anc.values())
        roster_vs_anchors_g = sum(v[1] for v in per_model_anc.values())

        total_recorded = rr_recorded + anchor_recorded
        dt = round(time.time() - t0, 1)
        meta = {
            "mode": "final_clean_competitive_audit_v4",
            "models": n_models,
            "unique_pairs": n_models * (n_models - 1) // 2,
            "rounds_multiplier": passes,
            "round_robin_matches": rr_recorded,
            "anchor_decks_used": anchor_names,
            "anchor_passes": a_passes if do_anchors else 0,
            "anchor_matches": anchor_recorded,
            "roster_mean_wr_vs_anchors_pct": round(100.0 * roster_vs_anchors_w / max(1.0, roster_vs_anchors_g), 2) if roster_vs_anchors_g > 0 else None,
            "anchor_breakdown": anchor_summary,
            "total_matches_recorded": total_recorded,
            "statistical_confidence": {
                "confidence_level": "95% Wilson Score CI",
                "verdict": verdict,
                "max_model_ci95_halfwidth_pct": round(max_hw, 2),
                "median_model_ci95_halfwidth_pct": round(med_hw, 2),
                "max_rr_ci95_halfwidth_pct": round(max_rr_hw, 2),
                "cards_played_any": cards_any,
                "cards_ge_20_plays": cards_20,
                "cards_ge_40_plays": cards_40,
                "cards_ge_100_plays": cards_100,
                "honest_notice": (
                    f"Model win rates carry a real ±{med_hw:.1f}% median (±{max_hw:.1f}% max) 95% Wilson CI. "
                    f"Statistical error scales as 1/sqrt(N) and is NEVER 100% certainty; "
                    f"increase --audit-passes (e.g. 5-8) for tighter single-card balance precision."
                ),
            },
            "model_ci95": model_ci_rows,
            "elapsed_sec": dt,
            "master_ram_sha256": self.pilot_info["ram_sha256"],
            "master_disk_sha256": self.pilot_info["disk_sha256"],
            "previous_logs_snapshot": hist_snapshot_dir if os.path.isdir(hist_snapshot_dir) else "",
            "dev_warehouse_preserved": os.path.isdir(self.dev_store_dir),
            "candidates_warehouse_preserved": os.path.isdir(self.candidates_dir),
            "completed_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        }
        _atomic_write_json(os.path.join(self.cfg.logs_dir, "final_clean_audit_meta.json"), meta)
        _atomic_write_json(os.path.join(self.cfg.analytics_store_dir, "final_clean_audit_meta.json"), meta)
        if log_fn:
            log_fn(
                f"[Final Clean Audit COMPLETE] {total_recorded:,} matches "
                f"(RR={rr_recorded:,} + Anchors={anchor_recorded:,}) in {dt}s | "
                f"95% CI median=±{med_hw:.2f}% (max=±{max_hw:.2f}%) | "
                f"Cards>=40 plays: {cards_40} | Verdict={verdict}"
            )
        return meta

    def run(
        self,
        stop_event: Optional[Any] = None,
        log_fn: Optional[Callable[[str], None]] = None,
    ) -> Dict[str, Any]:
        stop_flag = os.path.join(self.cfg.logs_dir, "stop.flag")
        last_rep: Dict[str, Any] = {}
        for _ in range(self.cfg.generations):
            if stop_event is not None and stop_event.is_set():
                break
            if os.path.isfile(stop_flag):
                try:
                    os.remove(stop_flag)
                except OSError:
                    pass
                break
            last_rep = self.run_generation(log_fn=log_fn, stop_event=stop_event)
        return last_rep


def main() -> None:
    parser = argparse.ArgumentParser(description="Arena Lab V4 — Phase 3 Multi-Core 42-Model Deck League")
    parser.add_argument("--generations", type=int, default=5)
    parser.add_argument("--rounds", type=int, default=2)
    parser.add_argument("--candidates", type=int, default=10)
    parser.add_argument("--screen-pairs", type=int, default=1)
    parser.add_argument("--top-k-confirm", type=int, default=2)
    parser.add_argument("--pairs-per-opp", type=int, default=4)
    parser.add_argument("--workers", type=int, default=0)
    parser.add_argument("--fresh-start", action="store_true")
    parser.add_argument(
        "--final-clean-audit",
        action="store_true",
        help="Snapshot prior logs_v3 into logs_v3_history/ (keeping dev & candidate warehouses intact) and run a multi-pass Round-Robin + External Anchor audit",
    )
    parser.add_argument(
        "--audit-passes",
        type=int,
        default=3,
        help="Number of independent full Round-Robin passes (default=3 -> 5,166 RR matches + External Anchors)",
    )
    parser.add_argument("--no-anchor-decks", action="store_true", help="Disable the 8 external Anchor decks during Final Clean Audit")
    parser.add_argument("--no-deep-mechanics", action="store_true", help="Disable V4.5 Deep Mechanics Telemetry (enabled by default for Tab 23)")
    parser.add_argument("--allow-champion-fallback", action="store_true")
    args = parser.parse_args()

    db = get_card_db()
    pilot, info = load_frozen_master_v3(db, allow_champion_fallback=args.allow_champion_fallback)
    print(
        f"[V4 Deck League] Loaded Frozen Master ({info['source']}) | "
        f"RAM SHA={info['ram_sha256'][:16]}... | Disk SHA={info['disk_sha256'][:16]}...",
        flush=True,
    )
    cfg = DeckLeagueConfigV3(
        generations=args.generations,
        rounds_per_model_per_gen=args.rounds,
        candidates_per_round=args.candidates,
        screen_pairs_per_opponent=args.screen_pairs,
        top_k_confirm=args.top_k_confirm,
        pairs_per_opponent=args.pairs_per_opp,
        workers=args.workers,
        enable_deep_mechanics=(not args.no_deep_mechanics),
        use_anchor_decks=(not args.no_anchor_decks),
        fresh_start=(False if args.final_clean_audit else args.fresh_start),
    )
    league = GenerationalDeckLeagueV3(pilot, info, cfg=cfg, db=db)
    print(
        f"[V4 Deck League] Running with {league.num_workers} parallel CPU worker(s) | "
        f"DeepMechanics={'ON' if cfg.enable_deep_mechanics else 'OFF'} | "
        f"ExpStore={len(league.exp_store.deck_records):,} decks, {len(league.exp_store.swap_records):,} swaps!",
        flush=True,
    )
    if args.final_clean_audit:
        league.run_final_clean_round_robin_audit(
            rounds_multiplier=args.audit_passes,
            use_anchors=(not args.no_anchor_decks),
            log_fn=lambda m: print(m, flush=True),
        )
    else:
        league.run(log_fn=lambda m: print(m, flush=True))


if __name__ == "__main__":
    main()
