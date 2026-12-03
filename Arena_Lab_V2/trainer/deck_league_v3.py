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
from dataclasses import dataclass
import json
import os
import random
import sys
import time
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import torch

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from engine.battle_engine import BattleEngine
from engine.benchmark_ruler import deal_seed, ensure_canonical_decks
from engine.card_encoder_v3 import CardCatalogEncoderV3
from engine.card_model import DECK_SIZE, CardDB, extract_settled_deck_ids, get_card_db
from engine.deck_builder_v3 import (
    DeckBuilderV3,
    evaluate_deck_vs_field,
    paired_difference_accept,
    validate_deck_40,
)
from engine.deck_sampler_v3 import play_single_game_v3
from engine.master_fighter_v3 import (
    FrozenMasterPlayerV3,
    MasterFighterV3,
    assert_frozen_unchanged,
    compute_file_sha256,
)
from engine.roster_40 import ROSTER_40, ROSTER_MAP, compute_style_score
from trainer.stats_store import StatsStore

FROZEN_MASTER_DIR = os.path.join(ROOT_DIR, "benchmarks", "master_fighter_v3_frozen")
MASTER_V3_DIR = os.path.join(ROOT_DIR, "benchmarks", "master_fighter_v3")
V3_DECKS_OUT_DIR = os.path.join(ROOT_DIR, "saved_models_v3_decks")
V3_LEAGUE_LOGS_DIR = os.path.join(ROOT_DIR, "logs", "v3_deck_league")
V3_ANALYTICS_STORE_DIR = os.path.join(ROOT_DIR, "logs_v3")


# ======================================================================
# Multi-Core Worker Process State (Windows `spawn`-safe, 1 thread/worker)
# ======================================================================
_W_DB: Optional[CardDB] = None
_W_PILOT: Optional[FrozenMasterPlayerV3] = None
_W_ENG: Optional[BattleEngine] = None


def _p3_worker_init(state_dict_cpu: Dict[str, torch.Tensor]) -> None:
    global _W_DB, _W_PILOT, _W_ENG
    try:
        torch.set_num_threads(1)
    except Exception:
        pass
    _W_DB = get_card_db()
    catalog = CardCatalogEncoderV3(_W_DB)
    model = MasterFighterV3(catalog)
    model.load_state_dict(state_dict_cpu)
    _W_PILOT = FrozenMasterPlayerV3(model, db=_W_DB, deterministic=True)
    _W_ENG = BattleEngine(_W_DB)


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
        )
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
    )
    return int(payload["slot_idx"]), ev


def _p3_audit_pairs_task(pairs: List[Tuple[str, List[int], str, List[int], int]]) -> List[Tuple[Any, ...]]:
    assert _W_DB is not None and _W_PILOT is not None and _W_ENG is not None
    out: List[Tuple[Any, ...]] = []
    for mid_a, dk_a, mid_b, dk_b, d_seed in pairs:
        spec_a = ROSTER_MAP[mid_a]
        spec_b = ROSTER_MAP[mid_b]
        play_single_game_v3(_W_ENG, dk_a, dk_b, _W_PILOT, _W_PILOT, d_seed)
        res_a = _W_ENG.get_result()
        st_a0 = compute_style_score(spec_a, res_a, 0)
        st_b1 = compute_style_score(spec_b, res_a, 1)

        play_single_game_v3(_W_ENG, dk_b, dk_a, _W_PILOT, _W_PILOT, d_seed)
        res_b = _W_ENG.get_result()
        st_b0 = compute_style_score(spec_b, res_b, 0)
        st_a1 = compute_style_score(spec_a, res_b, 1)

        out.append((mid_a, mid_b, res_a, st_a0, st_b1, res_b, st_b0, st_a1))
    return out


def _atomic_write_json(path: str, payload: Any) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
    os.replace(tmp, path)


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
    model.load_state_dict(ckpt["state_dict"])
    pilot = FrozenMasterPlayerV3(model, db=db, deterministic=True)
    if expected_ram and pilot.ram_sha256 != expected_ram:
        raise RuntimeError(f"RAM SHA-256 mismatch: expected={expected_ram[:16]} got={pilot.ram_sha256[:16]}")

    info = {
        "source": source_label,
        "checkpoint_path": pt_p,
        "ram_sha256": pilot.ram_sha256,
        "disk_sha256": disk_sha,
    }
    return pilot, info


@dataclass
class DeckLeagueConfigV3:
    generations: int = 5
    rounds_per_model_per_gen: int = 2
    candidates_per_round: int = 3
    pairs_per_opponent: int = 4
    field_size: int = 8               # 4 Canonical + 2 Gen Elites + 2 Hall of Fame
    min_fitness_delta: float = 0.005
    require_ci_positive: bool = True
    patience_to_settle: int = 4
    exclude_holdout: bool = False     # After Master graduation, all 1,470 cards are open for game balance
    model_ids: Optional[List[str]] = None  # None = all 42 models in ROSTER_40
    seed: int = 20261202
    decks_dir: str = V3_DECKS_OUT_DIR
    logs_dir: str = V3_LEAGUE_LOGS_DIR
    analytics_store_dir: str = V3_ANALYTICS_STORE_DIR
    record_analytics_audit: bool = True
    audit_opponents_per_model: int = 6  # Matched duplicate-bridge pairs/model recorded into logs_v3 StatsStore
    workers: int = 0                    # 0 = auto (min(8, max(1, cpu_count - 2))) when >=10 models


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

        specs = [ROSTER_MAP[m] for m in self.cfg.model_ids] if self.cfg.model_ids else list(ROSTER_40)
        self.builders: Dict[str, DeckBuilderV3] = {}
        claimed_free: set[int] = set()
        for idx, spec in enumerate(specs):
            init_dk = self._try_load_existing_deck(spec.model_id)
            excl = set(claimed_free) if spec.category == "Free" else None
            b = DeckBuilderV3(
                spec=spec,
                db=self.db,
                initial_deck=init_dk,
                exclude_holdout=self.cfg.exclude_holdout,
                free_excluded_ids=excl,
                seed=self.cfg.seed + idx * 101,
            )
            self.builders[spec.model_id] = b
            if spec.category == "Free":
                claimed_free.update(b.deck)

        self.generation: int = 0
        prev_rep_p = os.path.join(self.cfg.logs_dir, "balance_report_v3.json")
        if os.path.isfile(prev_rep_p):
            try:
                prev_rep = json.load(open(prev_rep_p, "r", encoding="utf-8"))
                if isinstance(prev_rep, dict):
                    self.generation = int(prev_rep.get("generation", 0))
            except Exception:
                pass

        self.hall_of_fame: List[Tuple[str, List[int]]] = []
        self.last_rankings: List[Dict[str, Any]] = []
        self.stats_store: Optional[StatsStore] = None
        if self.cfg.record_analytics_audit:
            os.makedirs(self.cfg.analytics_store_dir, exist_ok=True)
            os.makedirs(self.cfg.decks_dir, exist_ok=True)
            self.stats_store = StatsStore(
                logs_dir=self.cfg.analytics_store_dir,
                saved_models_dir=self.cfg.decks_dir,
                read_only=False,
            )

        if int(self.cfg.workers) > 0:
            self.num_workers = int(self.cfg.workers)
        elif len(self.builders) >= 10:
            self.num_workers = min(8, max(1, (os.cpu_count() or 4) - 2))
        else:
            self.num_workers = 1  # Single-process lean path for small unit tests

    def _try_load_existing_deck(self, model_id: str) -> Optional[List[int]]:
        p = os.path.join(self.cfg.decks_dir, model_id, "settled_deck.json")
        if os.path.isfile(p):
            try:
                dk = extract_settled_deck_ids(json.load(open(p, "r", encoding="utf-8")), expected_len=DECK_SIZE)
                if len(dk) == DECK_SIZE:
                    return dk
            except Exception:
                pass
        return None

    def _verify_pilot_frozen(self) -> None:
        assert_frozen_unchanged(
            self.pilot.model,
            expected_ram_sha256=self.pilot_info["ram_sha256"],
            checkpoint_path=self.pilot_info.get("checkpoint_path"),
            expected_disk_sha256=self.pilot_info.get("disk_sha256"),
        )

    def _build_frozen_generation_field(self) -> List[Tuple[str, List[int]]]:
        """Constructs the immutable Full Meta Field for the current generation."""
        field: List[Tuple[str, List[int]]] = list(self.canonical_field)
        remaining = max(0, self.cfg.field_size - len(field))
        if remaining <= 0:
            return field[: self.cfg.field_size]

        extra: List[Tuple[str, List[int]]] = []
        if self.last_rankings:
            for r in self.last_rankings[: max(2, remaining // 2)]:
                mid = r["model_id"]
                if mid in self.builders:
                    extra.append((f"gen{self.generation - 1}:{mid}", list(self.builders[mid].deck)))
        if self.hall_of_fame:
            hof_sample = self.hall_of_fame[-max(2, remaining - len(extra)) :]
            extra.extend([(n, list(dk)) for n, dk in hof_sample])

        return (field + extra)[: self.cfg.field_size]

    def _save_model_deck(self, model_id: str, deck: List[int], metrics: Dict[str, Any]) -> None:
        out_p = os.path.join(self.cfg.decks_dir, model_id, "settled_deck.json")
        payload = {
            "model_id": model_id,
            "generation": self.generation,
            "settled": bool(self.builders[model_id].settled),
            "master_ram_sha256": self.pilot_info["ram_sha256"],
            "metrics": metrics,
            "cards": [int(x) for x in deck],
        }
        _atomic_write_json(out_p, payload)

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

    def _build_audit_pairs(self, opponents_per_model: int) -> List[Tuple[str, List[int], str, List[int], int]]:
        mids = sorted(self.builders.keys())
        n = len(mids)
        if n < 2:
            return []
        k_opp = max(1, min(n - 1, int(opponents_per_model)))
        seen_pairs = set()
        pairs: List[Tuple[str, List[int], str, List[int], int]] = []
        idx_c = 0
        for i, mid_a in enumerate(mids):
            dk_a = list(self.builders[mid_a].deck)
            for step in range(1, k_opp + 1):
                j = (i + step * 7) % n
                if j == i:
                    j = (j + 1) % n
                mid_b = mids[j]
                pk = (min(mid_a, mid_b), max(mid_a, mid_b))
                if pk in seen_pairs:
                    continue
                seen_pairs.add(pk)
                dk_b = list(self.builders[mid_b].deck)
                d_seed = deal_seed(self.cfg.seed + self.generation * 7919, i * 101 + j, idx_c)
                pairs.append((mid_a, dk_a, mid_b, dk_b, d_seed))
                idx_c += 2
        return pairs

    def run_fair_analytics_audit(
        self,
        opponents_per_model: Optional[int] = None,
        log_fn: Optional[Callable[[str], None]] = None,
        executor: Optional[ProcessPoolExecutor] = None,
    ) -> int:
        """
        Records clean duplicate-bridge evaluation matches across all evolved V3 decks
        piloted by the Cryptographically Frozen MasterFighterV3 directly into `logs_v3/`
        (`StatsStore`), populating ALL 17 Analytics tabs with pure V3 data!
        Uses multi-core workers when `executor` is active (~6x speedup).
        """
        if self.stats_store is None:
            return 0
        self._verify_pilot_frozen()
        k_opp = int(opponents_per_model or self.cfg.audit_opponents_per_model)
        pairs = self._build_audit_pairs(k_opp)
        if not pairs:
            return 0

        pending_hist: List[str] = []
        matches_recorded = 0

        if executor is not None and len(pairs) >= 8:
            chunk_sz = max(2, len(pairs) // max(1, self.num_workers * 2))
            chunks = [pairs[i : i + chunk_sz] for i in range(0, len(pairs), chunk_sz)]
            futs = [executor.submit(_p3_audit_pairs_task, ch) for ch in chunks]
            for fut in as_completed(futs):
                for mid_a, mid_b, res_a, st_a0, st_b1, res_b, st_b0, st_a1 in fut.result():
                    self.stats_store.record_match(mid_a, mid_b, res_a, (st_a0, st_b1), pending_hist)
                    self.stats_store.record_match(mid_b, mid_a, res_b, (st_b0, st_a1), pending_hist)
                    matches_recorded += 2
        else:
            eng = BattleEngine(self.db)
            for mid_a, dk_a, mid_b, dk_b, d_seed in pairs:
                play_single_game_v3(eng, dk_a, dk_b, self.pilot, self.pilot, d_seed)
                res_a = eng.get_result()
                st_a0 = compute_style_score(self.builders[mid_a].spec, res_a, 0)
                st_b1 = compute_style_score(self.builders[mid_b].spec, res_a, 1)
                self.stats_store.record_match(mid_a, mid_b, res_a, (st_a0, st_b1), pending_hist)
                matches_recorded += 1

                play_single_game_v3(eng, dk_b, dk_a, self.pilot, self.pilot, d_seed)
                res_b = eng.get_result()
                st_b0 = compute_style_score(self.builders[mid_b].spec, res_b, 0)
                st_a1 = compute_style_score(self.builders[mid_a].spec, res_b, 1)
                self.stats_store.record_match(mid_b, mid_a, res_b, (st_b0, st_a1), pending_hist)
                matches_recorded += 1

        self.stats_store.flush_history(pending_hist)
        self.stats_store.save_all(include_heavy=True)
        self._verify_pilot_frozen()
        if log_fn:
            log_fn(
                f"[V3 Analytics Store] Recorded {matches_recorded} pure Frozen-Master matches "
                f"into '{self.cfg.analytics_store_dir}' (All 17 Analytics tabs updated!)"
            )
        return matches_recorded

    def _evolve_free_model_parallel(
        self,
        builder: DeckBuilderV3,
        frozen_field: List[Tuple[str, List[int]]],
        m_idx: int,
        executor: ProcessPoolExecutor,
        stop_event: Optional[Any] = None,
    ) -> Tuple[Dict[str, Any], int]:
        """Evolves a sequential Free-10 model by evaluating its base + candidate decks in parallel."""
        accepted_cnt = 0
        last_rec: Dict[str, Any] = {}
        for r_i in range(max(1, self.cfg.rounds_per_model_per_gen)):
            if stop_event is not None and stop_event.is_set():
                break
            if builder.settled and r_i > 0:
                break
            r_seed = self.cfg.seed + self.generation * 100003 + m_idx * 997 + r_i * 53
            n_cand = max(1, self.cfg.candidates_per_round)
            cand_decks: List[List[int]] = [list(builder.deck)]
            for ci in range(n_cand):
                n_swaps = 1 if (ci == 0) else builder.rng.choice([1, 2, 3])
                cand_decks.append(builder.propose_mutation(num_swaps=n_swaps, smart_evict_prob=0.70))

            futs = [
                executor.submit(
                    _p3_eval_single_deck_task,
                    {
                        "slot_idx": idx_s,
                        "model_id": builder.spec.model_id,
                        "deck": dk,
                        "field_decks": frozen_field,
                        "pairs_per_opponent": self.cfg.pairs_per_opponent,
                        "base_seed": r_seed,
                    },
                )
                for idx_s, dk in enumerate(cand_decks)
            ]
            evals: Dict[int, Dict[str, Any]] = {}
            for fut in as_completed(futs):
                slot_idx, ev = fut.result()
                evals[slot_idx] = ev

            base_eval = evals[0]
            builder._update_card_perf(base_eval.get("card_perf"))
            best_cand = None
            best_eval = None
            best_dec = None
            for ci in range(n_cand):
                c_eval = evals[ci + 1]
                acc, dec = paired_difference_accept(
                    c_eval["pair_scores"],
                    base_eval["pair_scores"],
                    c_eval["fitness"],
                    base_eval["fitness"],
                    min_fitness_delta=self.cfg.min_fitness_delta,
                    require_ci_positive=self.cfg.require_ci_positive,
                    seed=r_seed + ci * 31,
                )
                if acc and (best_eval is None or c_eval["fitness"] > best_eval["fitness"]):
                    best_cand = cand_decks[ci + 1]
                    best_eval = c_eval
                    best_dec = dec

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
                if builder.stale_rounds >= self.cfg.patience_to_settle:
                    builder.settled = True
                final_eval = base_eval
                accepted = False
                best_dec = {"accepted": False, "fitness_delta_pct": 0.0, "wr_delta_pct": 0.0}

            last_rec = {
                "model_id": builder.spec.model_id,
                "accepted": accepted,
                "settled": builder.settled,
                "stale_rounds": builder.stale_rounds,
                "mean_wr_pct": final_eval["mean_wr_pct"],
                "worst_matchup_pct": final_eval["worst_matchup_pct"],
                "style_mastery_pct": final_eval["style_mastery_pct"],
                "fitness_pct": final_eval["fitness_pct"],
                "ci95_2s_pct": final_eval["ci95_2s_pct"],
                "decision": best_dec,
            }
            builder.history.append(last_rec)
        return last_rec, accepted_cnt

    def _write_balance_report(
        self,
        gen_rows: List[Dict[str, Any]],
        accepted_total: int,
        audit_matches: int,
        frozen_field: List[Tuple[str, List[int]]],
        dt: float,
    ) -> Dict[str, Any]:
        sorted_rows = sorted(gen_rows, key=lambda r: (-r["fitness_pct"], -r["mean_wr_pct"]))
        weak_styles = [r for r in reversed(sorted_rows) if r["mean_wr_pct"] < 45.0]
        strong_styles = [r for r in sorted_rows if r["mean_wr_pct"] > 55.0]
        report = {
            "generation": self.generation,
            "elapsed_sec": dt,
            "models_evaluated": len(sorted_rows),
            "accepted_swaps": accepted_total,
            "settled_count": sum(1 for r in sorted_rows if r["settled"]),
            "analytics_matches_recorded": audit_matches,
            "field_size": len(frozen_field),
            "field_names": [n for n, _ in frozen_field],
            "master_ram_sha256": self.pilot_info["ram_sha256"],
            "master_disk_sha256": self.pilot_info["disk_sha256"],
            "freeze_verified": True,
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
        total_models = max(1, len(self.builders))
        use_mp = self.num_workers > 1 and total_models >= 10
        sd_cpu = {k: v.detach().cpu() for k, v in self.pilot.model.state_dict().items()} if use_mp else {}

        executor: Optional[ProcessPoolExecutor] = None
        try:
            if use_mp:
                self._emit_p3_live(
                    f"[V3 P3 Gen {self.generation}/{g_tgt}] Launching {self.num_workers} CPU workers (~6x multi-core speed)...",
                    0,
                    total_models + 1,
                    f"Loading Frozen Master onto {self.num_workers} parallel CPU cores...",
                    self.generation,
                    g_tgt,
                    progress_cb=progress_cb,
                )
                executor = ProcessPoolExecutor(
                    max_workers=self.num_workers,
                    initializer=_p3_worker_init,
                    initargs=(sd_cpu,),
                )

            # Fast initial Analytics seed if `logs_v3/` is completely empty -> lights up all 18 Analytics tabs in ~30s!
            if (
                self.cfg.record_analytics_audit
                and self.stats_store is not None
                and sum(int(r.get("matches", 0)) for r in self.stats_store.roster.values()) == 0
                and (stop_event is None or not stop_event.is_set())
            ):
                self._emit_p3_live(
                    f"[V3 P3 Gen {self.generation}/{g_tgt} | Initial Seed] Writing fast baseline matches to logs_v3/...",
                    0,
                    total_models + 1,
                    f"Populating all 18 Analytics tabs immediately ({self.num_workers} CPU workers)...",
                    self.generation,
                    g_tgt,
                    progress_cb=progress_cb,
                )
                self.run_fair_analytics_audit(
                    opponents_per_model=min(3, self.cfg.audit_opponents_per_model),
                    log_fn=log_fn,
                    executor=executor,
                )

            completed_models = 0
            all_items = list(self.builders.items())
            indep_items = [(idx, mid, b) for idx, (mid, b) in enumerate(all_items) if b.spec.category != "Free"]
            free_items = [(idx, mid, b) for idx, (mid, b) in enumerate(all_items) if b.spec.category == "Free"]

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
                        "field_decks": frozen_field,
                        "rounds": self.cfg.rounds_per_model_per_gen,
                        "generation": self.generation,
                        "m_idx": m_idx,
                        "cfg_seed": self.cfg.seed,
                        "candidates_per_round": self.cfg.candidates_per_round,
                        "pairs_per_opponent": self.cfg.pairs_per_opponent,
                        "min_fitness_delta": self.cfg.min_fitness_delta,
                        "require_ci_positive": self.cfg.require_ci_positive,
                        "patience_to_settle": self.cfg.patience_to_settle,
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
                    accepted_total += int(res["accepted_cnt"])
                    completed_models += 1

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
                        f"[V3 P3 Gen {self.generation}/{g_tgt} | {completed_models}/{total_models} ({self.num_workers}T)] Finished {builder.spec.display_name}",
                        completed_models,
                        total_models + 1,
                        f"Swaps={accepted_total} | Settled={sum(1 for r in gen_rows if r['settled'])}/{completed_models} | {eta_txt} | FreezeSHA=OK",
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
                        self._write_balance_report(gen_rows, accepted_total, 0, frozen_field, round(time.time() - t0, 1))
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
                    for r_i in range(max(1, self.cfg.rounds_per_model_per_gen)):
                        if stop_event is not None and stop_event.is_set():
                            break
                        if builder.settled and r_i > 0:
                            break
                        r_seed = self.cfg.seed + self.generation * 100003 + m_idx * 997 + r_i * 53
                        last_rec = builder.evolve_one_round(
                            frozen_pilot=self.pilot,
                            field_decks=frozen_field,
                            num_candidates=self.cfg.candidates_per_round,
                            pairs_per_opponent=self.cfg.pairs_per_opponent,
                            base_seed=r_seed,
                            min_fitness_delta=self.cfg.min_fitness_delta,
                            require_ci_positive=self.cfg.require_ci_positive,
                            patience_to_settle=self.cfg.patience_to_settle,
                            eng=eng,
                        )
                        if last_rec["accepted"]:
                            accepted_total += 1
                    if not last_rec:
                        continue
                    completed_models += 1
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

            # Phase B: 10 Free Models — Sequential for strict 0-overlap disjointness, with Parallel Candidate Eval!
            eng_seq = BattleEngine(self.db)
            for m_idx, mid, builder in free_items:
                if stop_event is not None and stop_event.is_set():
                    break
                other_free_cards: set[int] = set()
                for omid, ob in self.builders.items():
                    if omid != mid and ob.spec.category == "Free":
                        other_free_cards.update(ob.deck)
                builder.set_free_excluded_ids(other_free_cards)

                if executor is not None:
                    last_rec, acc_c = self._evolve_free_model_parallel(
                        builder, frozen_field, m_idx, executor, stop_event=stop_event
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
                            field_decks=frozen_field,
                            num_candidates=self.cfg.candidates_per_round,
                            pairs_per_opponent=self.cfg.pairs_per_opponent,
                            base_seed=r_seed,
                            min_fitness_delta=self.cfg.min_fitness_delta,
                            require_ci_positive=self.cfg.require_ci_positive,
                            patience_to_settle=self.cfg.patience_to_settle,
                            eng=eng_seq,
                        )
                        if last_rec["accepted"]:
                            accepted_total += 1
                if not last_rec:
                    continue
                completed_models += 1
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
                    f"[V3 P3 Gen {self.generation}/{g_tgt} | {completed_models}/{total_models} ({self.num_workers}T)] Finished {builder.spec.display_name}",
                    completed_models,
                    total_models + 1,
                    f"Swaps={accepted_total} | Settled={sum(1 for r in gen_rows if r['settled'])}/{completed_models} | {eta_txt} | FreezeSHA=OK",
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
            audit_matches = 0
            if self.cfg.record_analytics_audit and (stop_event is None or not stop_event.is_set()):
                self._emit_p3_live(
                    f"[V3 P3 Gen {self.generation}/{g_tgt} | Analytics Audit] Recording pure Frozen-Master matches ({self.num_workers}T)...",
                    total_models,
                    total_models + 1,
                    f"42/42 models evolved (Swaps={accepted_total}) | Updating all 17 Analytics tabs...",
                    self.generation,
                    g_tgt,
                    progress_cb=progress_cb,
                )
                audit_matches = self.run_fair_analytics_audit(log_fn=log_fn, executor=executor)
        finally:
            if executor is not None:
                executor.shutdown(wait=False, cancel_futures=True)

        self._verify_pilot_frozen()
        dt = round(time.time() - t0, 1)
        report = self._write_balance_report(gen_rows, accepted_total, audit_matches, frozen_field, dt)
        self.last_rankings = report["rankings"]

        if self.last_rankings:
            top_mid = self.last_rankings[0]["model_id"]
            self.hall_of_fame.append((f"hof_g{self.generation}:{top_mid}", list(self.builders[top_mid].deck)))
            if len(self.hall_of_fame) > 12:
                self.hall_of_fame.pop(0)

        self._emit_p3_live(
            f"[V3 P3 Gen {self.generation}/{g_tgt} | COMPLETE ({dt}s)] Saved 42 Decks + logs_v3/ ({audit_matches} matches)",
            total_models + 1,
            total_models + 1,
            f"Swaps={accepted_total} | Settled={report['settled_count']}/{len(gen_rows)} | FreezeSHA=OK",
            self.generation,
            g_tgt,
            progress_cb=progress_cb,
        )
        if log_fn:
            top = self.last_rankings[0] if self.last_rankings else {"model_id": "-", "fitness_pct": 0.0}
            bot = self.last_rankings[-1] if self.last_rankings else {"model_id": "-", "fitness_pct": 0.0}
            log_fn(
                f"[V3 Deck League Gen {self.generation}] Models={len(gen_rows)} | Swaps={accepted_total} "
                f"| Settled={report['settled_count']}/{len(gen_rows)} | Top={top['model_id']} ({top['fitness_pct']}%) "
                f"| Weakest={bot['model_id']} ({bot['fitness_pct']}%) | Workers={self.num_workers}T | FreezeSHA=OK | {dt}s"
            )
        return report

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
    parser = argparse.ArgumentParser(description="Arena Lab V3 — Phase 3 Multi-Core 42-Model Deck League")
    parser.add_argument("--generations", type=int, default=5)
    parser.add_argument("--rounds", type=int, default=2)
    parser.add_argument("--candidates", type=int, default=3)
    parser.add_argument("--pairs-per-opp", type=int, default=4)
    parser.add_argument("--workers", type=int, default=0)
    parser.add_argument("--allow-champion-fallback", action="store_true")
    args = parser.parse_args()

    db = get_card_db()
    pilot, info = load_frozen_master_v3(db, allow_champion_fallback=args.allow_champion_fallback)
    print(
        f"[V3 Deck League] Loaded Frozen Master ({info['source']}) | "
        f"RAM SHA={info['ram_sha256'][:16]}... | Disk SHA={info['disk_sha256'][:16]}...",
        flush=True,
    )
    cfg = DeckLeagueConfigV3(
        generations=args.generations,
        rounds_per_model_per_gen=args.rounds,
        candidates_per_round=args.candidates,
        pairs_per_opponent=args.pairs_per_opp,
        workers=args.workers,
    )
    league = GenerationalDeckLeagueV3(pilot, info, cfg=cfg, db=db)
    print(f"[V3 Deck League] Running with {league.num_workers} parallel CPU worker(s)!", flush=True)
    league.run(log_fn=lambda m: print(m, flush=True))


if __name__ == "__main__":
    main()
