# -*- coding: utf-8 -*-
"""
Controlled A/B Proof Benchmark: DeckBuilder V4 vs Baseline (V3-style blind 3-cand)
on the EXACT SAME Frozen Master Fighter V4 pilot and identical initial decks & field.

Uses 50% CPU multi-core workers + live per-model progress output!
"""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor, as_completed
import ctypes
import json
import os
import random
import sys
import time
import traceback
from typing import Any, Dict, List, Tuple

import numpy as np
import torch

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from engine.battle_engine import BattleEngine
from engine.benchmark_ruler import deal_seed, ensure_canonical_decks
from engine.card_encoder_v3 import CardCatalogEncoderV3
from engine.card_model import get_card_db
from engine.deck_builder_v3 import (
    DeckBuilderV3,
    build_initial_legal_deck,
    evaluate_deck_vs_field,
)
from engine.deck_sampler_v3 import paired_bootstrap_stats, play_single_game_v3
from engine.deck_synergy_net import DeckExperienceStore, DeckSynergyNet, train_synergy_net
from engine.master_fighter_v3 import FrozenMasterPlayerV3, MasterFighterV3
from engine.roster_40 import ROSTER_MAP
from trainer.deck_league_v3 import load_frozen_master_v3

TEST_MODELS = ["env_fire", "env_water", "tribe_warriors", "style_pyro", "style_arcane", "anomaly_glitch"]

_PW: Dict[str, Any] = {}


def _proof_worker_init(pilot_sd: Dict[str, torch.Tensor], syn_sd: Dict[str, torch.Tensor]) -> None:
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
    m = MasterFighterV3(cat)
    m.load_state_dict(pilot_sd)
    pilot = FrozenMasterPlayerV3(m, db=db, deterministic=True)
    syn = DeckSynergyNet(cat)
    syn.load_state_dict(syn_sd)
    syn.eval()
    syn.refresh_card_cache()
    _PW.clear()
    _PW["db"] = db
    _PW["eng"] = BattleEngine(db)
    _PW["pilot"] = pilot
    _PW["syn"] = syn


def _proof_eval_task(payload: Dict[str, Any]) -> Dict[str, Any]:
    db = _PW["db"]
    eng = _PW["eng"]
    pilot = _PW["pilot"]
    mid = payload["mid"]
    ev = evaluate_deck_vs_field(
        db,
        pilot,
        payload["deck"],
        payload["field_decks"],
        pairs_per_opponent=int(payload["pairs"]),
        base_seed=int(payload["seed"]),
        eng=eng,
        spec=ROSTER_MAP[mid],
    )
    return {"mid": mid, "ev": ev}


def _proof_evolve_task(payload: Dict[str, Any]) -> Dict[str, Any]:
    db = _PW["db"]
    eng = _PW["eng"]
    pilot = _PW["pilot"]
    mid = payload["mid"]
    spec = ROSTER_MAP[mid]
    b = DeckBuilderV3(spec, db=db, initial_deck=list(payload["deck"]), seed=int(payload["builder_seed"]))
    b.stale_rounds = int(payload["stale_rounds"])
    b.settled = bool(payload["settled"])
    b.card_perf_scores = dict(payload["card_perf_scores"])
    use_syn = _PW["syn"] if payload.get("use_syn") else None
    rec = b.evolve_one_round(
        frozen_pilot=pilot,
        field_decks=payload["field_decks"],
        num_candidates=int(payload["num_candidates"]),
        pairs_per_opponent=int(payload["pairs_per_opponent"]),
        base_seed=int(payload["base_seed"]),
        eng=eng,
        synergy_net=use_syn,
        ucb_map=payload.get("ucb_map"),
        explore_rate=float(payload.get("explore_rate", 0.35)),
        screen_pairs_per_opponent=int(payload.get("screen_pairs", 1)),
        top_k_confirm=int(payload.get("top_k_confirm", 2)),
    )
    return {
        "mid": mid,
        "deck": list(b.deck),
        "stale_rounds": b.stale_rounds,
        "settled": b.settled,
        "card_perf_scores": dict(b.card_perf_scores),
        "rec": rec,
    }


def _proof_final_task(payload: Dict[str, Any]) -> Dict[str, Any]:
    db = _PW["db"]
    eng = _PW["eng"]
    pilot = _PW["pilot"]
    mid = payload["mid"]
    idx = int(payload["idx"])
    spec = ROSTER_MAP[mid]
    field_decks = payload["field_decks"]
    ev_base = evaluate_deck_vs_field(db, pilot, payload["base_deck"], field_decks, pairs_per_opponent=5, base_seed=88000 + idx * 19, eng=eng, spec=spec)
    ev_v4 = evaluate_deck_vs_field(db, pilot, payload["v4_deck"], field_decks, pairs_per_opponent=5, base_seed=88000 + idx * 19, eng=eng, spec=spec)

    h2h_pairs: List[float] = []
    for p_i in range(12):
        ds = deal_seed(99000, idx * 71, p_i)
        wa = play_single_game_v3(eng, payload["v4_deck"], payload["base_deck"], pilot, pilot, ds)
        wb = play_single_game_v3(eng, payload["base_deck"], payload["v4_deck"], pilot, pilot, ds)
        sa = 1.0 if wa == 0 else (0.5 if wa < 0 else 0.0)
        sb = 1.0 if wb == 1 else (0.5 if wb < 0 else 0.0)
        h2h_pairs.append(0.5 * (sa + sb))
    return {"mid": mid, "ev_base": ev_base, "ev_v4": ev_v4, "h2h_pairs": h2h_pairs}


def _deck_comp_summary(deck_ids: List[int], db: Any) -> Dict[str, Any]:
    counts = {"monster": 0, "spell": 0, "leader": 0, "covenant": 0, "environment": 0, "barrier": 0}
    for cid in deck_ids:
        c = db.get(int(cid))
        counts[c.type] = counts.get(c.type, 0) + 1
        if c.type == "monster" and c.is_barrier:
            counts["barrier"] += 1
    counts["unique_cards"] = len(set(int(x) for x in deck_ids))
    return counts


def main() -> None:
    cpu_total = os.cpu_count() or 4
    workers = max(1, cpu_total // 2)
    db = get_card_db()
    pilot, info = load_frozen_master_v3(db, allow_champion_fallback=True)
    print(f"[Proof] Pilot: {info['source']} | Cycle={info.get('cycle')} | RAM_SHA={info['ram_sha256'][:12]} | Workers={workers}/{cpu_total} (50% CPU)", flush=True)

    # Diverse competitive 5-deck field (not weak canonicals that saturate at 100% WR!)
    field_specs = ["style_alpha", "style_bastion", "style_sparta", "free_02", "env_earth"]
    field_decks: List[Tuple[str, List[int]]] = [
        (f"field_{fid}", build_initial_legal_deck(ROSTER_MAP[fid], db, random.Random(9001 + fi * 53)))
        for fi, fid in enumerate(field_specs)
    ]

    init_decks: Dict[str, List[int]] = {}
    for idx, mid in enumerate(TEST_MODELS):
        init_decks[mid] = build_initial_legal_deck(ROSTER_MAP[mid], db, random.Random(20261206 + idx * 37))

    cat = CardCatalogEncoderV3(db)
    syn_net = DeckSynergyNet(cat)
    syn_net.eval()
    syn_net.refresh_card_cache()
    pilot_sd = {k: v.detach().cpu() for k, v in pilot.model.state_dict().items()}
    syn_sd = {k: v.detach().cpu() for k, v in syn_net.state_dict().items()}

    with ProcessPoolExecutor(max_workers=workers, initializer=_proof_worker_init, initargs=(pilot_sd, syn_sd)) as pool:
        # 1. Gen 0 Initial Baseline
        print("\n--- Evaluating Gen 0 Initial Decks (Parallel) ---", flush=True)
        init_evals: Dict[str, Dict[str, Any]] = {}
        futs = [pool.submit(_proof_eval_task, {"mid": mid, "deck": init_decks[mid], "field_decks": field_decks, "pairs": 3, "seed": 77001}) for mid in TEST_MODELS]
        for fut in as_completed(futs):
            r = fut.result()
            init_evals[r["mid"]] = r["ev"]
            print(f"  [Gen 0 Init] {r['mid']:16s} | WR={r['ev']['mean_wr_pct']:5.2f}% | Fit={r['ev']['fitness_pct']:5.2f}%", flush=True)

        # 2. Track A: Baseline (3 cands, No SynergyNet, Single-Stage, Fixed Ratios)
        print("\n--- Running Track A: Baseline (3 cands, No SynergyNet, Fixed Ratios) ---", flush=True)
        t0 = time.time()
        base_state = {
            mid: {"deck": list(init_decks[mid]), "stale_rounds": 0, "settled": False, "card_perf_scores": {}}
            for mid in TEST_MODELS
        }
        for rnd in range(3):
            futs = [
                pool.submit(
                    _proof_evolve_task,
                    {
                        "mid": mid,
                        "deck": base_state[mid]["deck"],
                        "builder_seed": 1000 + idx * 17 + rnd * 31,
                        "stale_rounds": base_state[mid]["stale_rounds"],
                        "settled": base_state[mid]["settled"],
                        "card_perf_scores": base_state[mid]["card_perf_scores"],
                        "field_decks": field_decks,
                        "num_candidates": 3,
                        "pairs_per_opponent": 3,
                        "base_seed": 50000 + rnd * 101 + idx * 13,
                        "use_syn": False,
                        "explore_rate": 1.0,
                        "screen_pairs": 3,
                        "top_k_confirm": 3,
                    },
                )
                for idx, mid in enumerate(TEST_MODELS)
            ]
            acc_a = 0
            for fut in as_completed(futs):
                res = fut.result()
                mid = res["mid"]
                base_state[mid] = res
                if res["rec"]["accepted"]:
                    acc_a += 1
                print(f"  [Base R{rnd+1}/3] {mid:16s} | WR={res['rec']['mean_wr_pct']:5.1f}% | {'IMPROVED' if res['rec']['accepted'] else 'kept'}", flush=True)
            print(f"  [Base R{rnd+1}/3 Complete] Accepted={acc_a}/{len(TEST_MODELS)} ({time.time()-t0:.0f}s)", flush=True)
        dt_base = round(time.time() - t0, 1)

        # 3. Track B: V4 (10 cands, 2-stage screening, Free ratios, Contextual Telemetry + DeckSynergyNet)
        print("\n--- Running Track B: V4 (10 cands, 2-Stage Screening, SynergyNet + Free Ratios) ---", flush=True)
        t1 = time.time()
        exp_store = DeckExperienceStore()
        for mid in TEST_MODELS:
            ev = init_evals[mid]
            exp_store.record_deck_eval(init_decks[mid], ev["fitness"], ev["mean_wr"], ev.get("card_perf"))

        v4_state = {
            mid: {"deck": list(init_decks[mid]), "stale_rounds": 0, "settled": False, "card_perf_scores": {}}
            for mid in TEST_MODELS
        }
        round_logs: List[Dict[str, Any]] = []
        for rnd in range(3):
            use_syn = len(exp_store.deck_records) >= 24
            futs = []
            for idx, mid in enumerate(TEST_MODELS):
                pool_ids = DeckBuilderV3(ROSTER_MAP[mid], db=db, initial_deck=v4_state[mid]["deck"]).legal_pool
                ucb_arr = exp_store.ucb_bonus_for_candidates(v4_state[mid]["deck"], pool_ids)
                ucb_map = {int(c): float(ucb_arr[i]) for i, c in enumerate(pool_ids)}
                futs.append(
                    pool.submit(
                        _proof_evolve_task,
                        {
                            "mid": mid,
                            "deck": v4_state[mid]["deck"],
                            "builder_seed": 1000 + idx * 17 + rnd * 31,
                            "stale_rounds": v4_state[mid]["stale_rounds"],
                            "settled": v4_state[mid]["settled"],
                            "card_perf_scores": v4_state[mid]["card_perf_scores"],
                            "field_decks": field_decks,
                            "num_candidates": 10,
                            "pairs_per_opponent": 3,
                            "base_seed": 50000 + rnd * 101 + idx * 13,
                            "use_syn": use_syn,
                            "ucb_map": ucb_map,
                            "explore_rate": exp_store.explore_rate,
                            "screen_pairs": 1,
                            "top_k_confirm": 2,
                        },
                    )
                )
            acc_cnt = 0
            rnd_deltas: List[float] = []
            for fut in as_completed(futs):
                res = fut.result()
                mid = res["mid"]
                v4_state[mid] = res
                rec = res["rec"]
                if rec["accepted"]:
                    acc_cnt += 1
                exp_store.record_deck_eval(res["deck"], rec["base_fitness"], rec["base_wr"], rec.get("base_card_perf"))
                for sw in rec.get("swap_observations") or []:
                    rnd_deltas.append(float(sw["delta_fitness"]))
                    exp_store.record_deck_eval(sw["cand"], sw["cand_fitness"], sw["cand_wr"], sw.get("cand_card_perf"))
                    exp_store.record_swap_delta(sw["base"], sw["cand"], sw["delta_fitness"], sw.get("added") or [])
                print(f"  [V4 R{rnd+1}/3] {mid:16s} | WR={rec['mean_wr_pct']:5.1f}% | {'IMPROVED' if rec['accepted'] else 'kept'}", flush=True)

            s_res = train_synergy_net(syn_net, exp_store, db, epochs=8, seed=2026 + rnd)
            exp_store.update_adaptive_explore_rate(acc_cnt / float(len(TEST_MODELS)), s_res.get("val_mae"))
            round_logs.append({
                "round": rnd + 1,
                "used_synergy_net": use_syn,
                "accepted": acc_cnt,
                "mean_finalist_delta_pct": round(100.0 * float(np.mean(rnd_deltas)), 2) if rnd_deltas else 0.0,
                "synergy_train": s_res,
                "explore_rate": round(exp_store.explore_rate, 4),
            })
            print(f"  [V4 R{rnd+1}/3 Summary] Accepted={acc_cnt}/{len(TEST_MODELS)} | Delta={round_logs[-1]['mean_finalist_delta_pct']:+.2f}% | SynergyNet={s_res} | explore={exp_store.explore_rate:.3f} ({time.time()-t1:.0f}s)", flush=True)
        dt_v4 = round(time.time() - t1, 1)

        # 4. Final Neutral Unseen-Seed Evaluation + Direct H2H (V4 vs Baseline)
        print("\n=== FINAL NEUTRAL COMPARISON (UNSEEN SEEDS) ===", flush=True)
        futs = [
            pool.submit(
                _proof_final_task,
                {
                    "mid": mid,
                    "idx": idx,
                    "base_deck": base_state[mid]["deck"],
                    "v4_deck": v4_state[mid]["deck"],
                    "field_decks": field_decks,
                },
            )
            for idx, mid in enumerate(TEST_MODELS)
        ]
        fin_map: Dict[str, Dict[str, Any]] = {}
        for fut in as_completed(futs):
            r = fut.result()
            fin_map[r["mid"]] = r

    rows = []
    h2h_all_scores: List[float] = []
    for mid in TEST_MODELS:
        ev_init = init_evals[mid]
        ev_base = fin_map[mid]["ev_base"]
        ev_v4 = fin_map[mid]["ev_v4"]
        h2h_pairs = fin_map[mid]["h2h_pairs"]
        h2h_all_scores.extend(h2h_pairs)
        h2h_wr = round(100.0 * float(np.mean(h2h_pairs)), 2)
        row = {
            "model_id": mid,
            "init_wr_pct": ev_init["mean_wr_pct"],
            "baseline_wr_pct": ev_base["mean_wr_pct"],
            "v4_wr_pct": ev_v4["mean_wr_pct"],
            "v4_vs_base_field_diff_pct": round(ev_v4["mean_wr_pct"] - ev_base["mean_wr_pct"], 2),
            "v4_vs_base_h2h_wr_pct": h2h_wr,
            "init_fit": ev_init["fitness_pct"],
            "baseline_fit": ev_base["fitness_pct"],
            "v4_fit": ev_v4["fitness_pct"],
            "init_style_pct": ev_init.get("style_mastery_pct", 0.0),
            "baseline_style_pct": ev_base.get("style_mastery_pct", 0.0),
            "v4_style_pct": ev_v4.get("style_mastery_pct", 0.0),
            "baseline_comp": _deck_comp_summary(base_state[mid]["deck"], db),
            "v4_comp": _deck_comp_summary(v4_state[mid]["deck"], db),
        }
        rows.append(row)
        print(
            f"  {mid:16s} | Init={row['init_wr_pct']:5.1f}% | Base={row['baseline_wr_pct']:5.1f}% "
            f"| V4={row['v4_wr_pct']:5.1f}% ({row['v4_vs_base_field_diff_pct']:+.1f}%) | H2H V4={h2h_wr:5.1f}% "
            f"| Style={row['v4_style_pct']:4.1f}% | Uniq={row['v4_comp']['unique_cards']}",
            flush=True,
        )

    h2h_stats = paired_bootstrap_stats(h2h_all_scores, boot_b=5000, seed=202612)
    summary = {
        "pilot": info,
        "models": TEST_MODELS,
        "baseline_elapsed_sec": dt_base,
        "v4_elapsed_sec": dt_v4,
        "mean_init_wr_pct": round(float(np.mean([r["init_wr_pct"] for r in rows])), 2),
        "mean_baseline_wr_pct": round(float(np.mean([r["baseline_wr_pct"] for r in rows])), 2),
        "mean_v4_wr_pct": round(float(np.mean([r["v4_wr_pct"] for r in rows])), 2),
        "overall_h2h_v4_vs_baseline": h2h_stats,
        "v4_round_logs": round_logs,
        "per_model": rows,
    }
    out_p = os.path.join(ROOT_DIR, "logs", "v3_deck_league", "v4_vs_baseline_proof.json")
    os.makedirs(os.path.dirname(out_p), exist_ok=True)
    with open(out_p, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
    print(f"\nOVERALL: Init={summary['mean_init_wr_pct']}% -> Baseline={summary['mean_baseline_wr_pct']}% -> V4={summary['mean_v4_wr_pct']}%", flush=True)
    print(f"Time: Baseline={dt_base}s | V4={dt_v4}s", flush=True)
    print(f"DIRECT H2H (V4 vs Baseline): {h2h_stats['wr_pct']}% (95% CI [{h2h_stats['ci95_2s_lo_pct']}%, {h2h_stats['ci95_2s_hi_pct']}%])", flush=True)
    print(f"Saved -> {out_p}", flush=True)


if __name__ == "__main__":
    _log_dir = os.path.join(ROOT_DIR, "logs", "v3_deck_league")
    os.makedirs(_log_dir, exist_ok=True)
    _log_file = open(os.path.join(_log_dir, "proof_console.log"), "w", encoding="utf-8", buffering=1)

    class _Tee:
        def __init__(self, a, b):
            self.a = a
            self.b = b
        def write(self, s):
            self.a.write(s)
            self.b.write(s)
        def flush(self):
            self.a.flush()
            self.b.flush()

    sys.stdout = _Tee(sys.__stdout__, _log_file)
    sys.stderr = _Tee(sys.__stderr__, _log_file)
    try:
        main()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
    finally:
        _log_file.close()
