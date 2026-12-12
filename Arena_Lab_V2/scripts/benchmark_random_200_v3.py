# -*- coding: utf-8 -*-
"""
Arena Lab V3 — Immutable 200 Random-Deck Neutral Benchmark (`benchmark_random_200_v3.py`).

Evaluates any MasterFighterV3 checkpoint (default: `benchmarks/master_fighter_v3_frozen/master_fighter_v3_frozen.pt`
or fallback `benchmarks/master_fighter_v3/champion.pt`) across ALL 200 immutable Random Decks:
  - 100 `pure_chaos` unrestricted random 40-card decks (broken curves, arbitrary elements)
  - 100 `semi_draft` 2-element random 40-card decks
Using Duplicate-Bridge Paired Mirrors (200 pairs = 400 games per opponent) at a strict 50% CPU thermal cap!

Usage (on PC #2 with PyTorch):
  python benchmark_random_200_v3.py
  python benchmark_random_200_v3.py --ckpt benchmarks/master_fighter_v3/champion.pt
  python benchmark_random_200_v3.py --compare-ckpt benchmarks/backup_.../champion.pt
"""

from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import ctypes
import json
import os
import sys
import time
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from engine.battle_engine import BattleEngine
from engine.benchmark_ruler import deal_seed, opponent_rng
from engine.card_encoder_v3 import CardCatalogEncoderV3
from engine.card_model import get_card_db
from engine.deck_sampler_v3 import (
    OnePlyTacticalPlayerV3,
    RandomLegalPlayerV3,
    SmartHeuristicPlayerV3,
    ensure_random_200_decks,
    paired_bootstrap_stats,
    play_single_game_v3,
)

_BW: Dict[str, Any] = {}


def _bench_worker_init(ckpt_a: str, ckpt_b: str) -> None:
    import torch
    from engine.master_fighter_v3 import FrozenMasterPlayerV3, MasterFighterV3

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
            ctypes.windll.kernel32.SetPriorityClass(handle, 0x00004000)
        except Exception:
            pass

    db = get_card_db()
    cat = CardCatalogEncoderV3(db)
    raw_a = torch.load(ckpt_a, map_location="cpu", weights_only=False)
    ma = MasterFighterV3(cat)
    ma.load_state_dict(raw_a["state_dict"])
    pa = FrozenMasterPlayerV3(ma, db=db, deterministic=True)

    pb = None
    if ckpt_b and os.path.isfile(ckpt_b):
        raw_b = torch.load(ckpt_b, map_location="cpu", weights_only=False)
        mb = MasterFighterV3(cat)
        mb.load_state_dict(raw_b["state_dict"])
        pb = FrozenMasterPlayerV3(mb, db=db, deterministic=True)

    _BW.clear()
    _BW["db"] = db
    _BW["eng"] = BattleEngine(db)
    _BW["pa"] = pa
    _BW["pb"] = pb
    _BW["oneply"] = OnePlyTacticalPlayerV3(db, max_candidates=20)


def _bench_chunk(args: Tuple[Any, ...]) -> List[Tuple[int, float, int, int, int]]:
    pair_indices, decks, opp_mode, base_seed, opp_salt = args
    db = _BW["db"]
    eng = _BW["eng"]
    p_a = _BW["pa"]

    out: List[Tuple[int, float, int, int, int]] = []
    for p_idx in pair_indices:
        dk = decks[p_idx]
        d_seed = deal_seed(base_seed, opp_salt, p_idx)

        def _make_opp(seat: int) -> Any:
            if opp_mode == "neural" and _BW["pb"] is not None:
                return _BW["pb"]
            if opp_mode == "oneply":
                return _BW["oneply"]
            r = opponent_rng(base_seed, opp_salt, p_idx, seat)
            if opp_mode == "heuristic":
                return SmartHeuristicPlayerV3(db, r, deterministic=True)
            return RandomLegalPlayerV3(r)

        w = l = d = 0
        wa = play_single_game_v3(eng, dk, dk, p_a, _make_opp(0), d_seed)
        sa = 1.0 if wa == 0 else (0.5 if wa < 0 else 0.0)
        if wa == 0:
            w += 1
        elif wa == 1:
            l += 1
        else:
            d += 1

        wb = play_single_game_v3(eng, dk, dk, _make_opp(1), p_a, d_seed)
        sb = 1.0 if wb == 1 else (0.5 if wb < 0 else 0.0)
        if wb == 1:
            w += 1
        elif wb == 0:
            l += 1
        else:
            d += 1

        out.append((p_idx, 0.5 * (sa + sb), w, l, d))
    return out


def _run_suite(
    pool: ProcessPoolExecutor,
    decks: List[List[int]],
    modes: List[str],
    opp_mode: str,
    opp_label: str,
    base_seed: int,
    opp_salt: int,
) -> Dict[str, Any]:
    n = len(decks)
    t0 = time.time()
    chunk_sz = 5
    chunks = [list(range(i, min(n, i + chunk_sz))) for i in range(0, n, chunk_sz)]
    futs = [pool.submit(_bench_chunk, (ch, decks, opp_mode, base_seed, opp_salt)) for ch in chunks]

    scores_by_idx: Dict[int, float] = {}
    wins = losses = draws = 0
    done = 0
    for fut in as_completed(futs):
        for p_idx, sc, w, l, d in fut.result():
            scores_by_idx[p_idx] = sc
            wins += w
            losses += l
            draws += d
            done += 1
        el = max(0.01, time.time() - t0)
        cur_wr = 100.0 * float(np.mean(list(scores_by_idx.values())))
        rate = done / el
        eta = (n - done) / max(1e-6, rate)
        print(
            f"  [{opp_label}] {done:3d}/{n} pairs ({2*done:3d}/{2*n} games) | WR={cur_wr:5.1f}% | {rate:.2f} p/s | ETA {eta:.0f}s",
            flush=True,
        )

    ordered = [scores_by_idx[i] for i in range(n)]
    chaos_scores = [scores_by_idx[i] for i in range(n) if modes[i] == "pure_chaos"]
    semi_scores = [scores_by_idx[i] for i in range(n) if modes[i] == "semi_draft"]

    st_all = paired_bootstrap_stats(ordered, boot_b=10000, seed=base_seed ^ opp_salt)
    st_all["wins"] = wins
    st_all["losses"] = losses
    st_all["draws"] = draws
    st_all["elapsed_sec"] = round(time.time() - t0, 1)
    st_all["pure_chaos_100"] = paired_bootstrap_stats(chaos_scores, boot_b=5000, seed=(base_seed ^ opp_salt) + 1)
    st_all["semi_draft_100"] = paired_bootstrap_stats(semi_scores, boot_b=5000, seed=(base_seed ^ opp_salt) + 2)
    return st_all


def main() -> None:
    parser = argparse.ArgumentParser(description="Immutable 200 Random-Deck Benchmark for MasterFighterV3")
    parser.add_argument("--ckpt", default="", help="Path to MasterFighterV3 .pt checkpoint")
    parser.add_argument("--compare-ckpt", default="", help="Optional second checkpoint for direct H2H on all 200 random decks")
    parser.add_argument("--workers", type=int, default=0, help="CPU workers (0 = 50% CPU thermal cap)")
    parser.add_argument("--skip-oneply", action="store_true", help="Skip 1-Ply suite (faster quick check)")
    parser.add_argument("--out", default="", help="Optional custom output JSON path")
    args = parser.parse_args()

    ckpt_a = args.ckpt
    if not ckpt_a:
        cands = [
            os.path.join(ROOT_DIR, "benchmarks", "master_fighter_v3_frozen", "master_fighter_v3_frozen.pt"),
            os.path.join(ROOT_DIR, "benchmarks", "master_fighter_v3", "champion.pt"),
        ]
        ckpt_a = next((c for c in cands if os.path.isfile(c)), "")
    if not ckpt_a or not os.path.isfile(ckpt_a):
        raise FileNotFoundError("No MasterFighterV3 checkpoint found! Pass --ckpt <path>.")

    import torch

    meta_a = torch.load(ckpt_a, map_location="cpu", weights_only=False)
    db = get_card_db()
    r200 = ensure_random_200_decks(db)
    decks = r200["decks"]
    modes = r200["modes"]

    cpu_total = os.cpu_count() or 4
    workers = args.workers if args.workers > 0 else max(1, cpu_total // 2)

    print("=" * 78)
    print("ARENA LAB V3 — IMMUTABLE 200 RANDOM-DECK BENCHMARK (100 PURE-CHAOS + 100 SEMI-DRAFT)")
    print("=" * 78)
    print(f"Checkpoint : {ckpt_a}")
    print(f"Cycle      : {meta_a.get('cycle', '?')} | Schema={meta_a.get('schema_hash', '?')} | RAM_SHA={str(meta_a.get('ram_sha256', ''))[:12]}")
    print(f"Workers    : {workers}/{cpu_total} CPU workers (~50% thermal cap)")
    print("-" * 78)

    report: Dict[str, Any] = {
        "benchmark": "random_200_v1",
        "checkpoint": ckpt_a,
        "cycle": meta_a.get("cycle"),
        "schema_hash": meta_a.get("schema_hash"),
        "ram_sha256": meta_a.get("ram_sha256"),
        "evaluated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "suites": {},
    }

    base_seed = 2026120599
    with ProcessPoolExecutor(
        max_workers=workers,
        initializer=_bench_worker_init,
        initargs=(ckpt_a, args.compare_ckpt),
    ) as pool:
        report["suites"]["vs_heuristic"] = _run_suite(pool, decks, modes, "heuristic", "Random-200 vs SmartHeuristic", base_seed, 202)
        if not args.skip_oneply:
            report["suites"]["vs_oneply"] = _run_suite(pool, decks, modes, "oneply", "Random-200 vs 1-Ply", base_seed, 303)
        if args.compare_ckpt and os.path.isfile(args.compare_ckpt):
            report["suites"]["vs_compare_ckpt"] = _run_suite(pool, decks, modes, "neural", "Random-200 H2H vs Compare", base_seed, 404)

    out_path = args.out.strip() if args.out else os.path.join(ROOT_DIR, "logs", "v3_master", "random_200_benchmark.json")
    if not os.path.isabs(out_path):
        out_path = os.path.join(ROOT_DIR, out_path)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    print("\n" + "=" * 78)
    print("FINAL RANDOM-200 BENCHMARK SUMMARY")
    print("=" * 78)
    for k, st in report["suites"].items():
        pc = st["pure_chaos_100"]
        sd = st["semi_draft_100"]
        print(
            f"  {k:18s} | ALL 200: {st['wr_pct']:5.2f}% (95% CI [{st['ci95_2s_lo_pct']:.1f}%, {st['ci95_2s_hi_pct']:.1f}%], W/L/D={st['wins']}/{st['losses']}/{st['draws']})"
        )
        print(
            f"  {'':18s} | Pure-Chaos 100: {pc['wr_pct']:5.2f}% | Semi-Draft 100: {sd['wr_pct']:5.2f}% | {st['elapsed_sec']}s"
        )
    print(f"\nSaved report -> {out_path}")
    print("=" * 78)


if __name__ == "__main__":
    main()
