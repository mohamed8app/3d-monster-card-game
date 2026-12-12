# -*- coding: utf-8 -*-
"""
Arena Lab V4 — Independent Held-Out Unseen-Opponent Deck & Brain Benchmark
(`eval_unseen_deck_benchmark.py`).

Evaluates all 42 evolved decks AND `DeckSynergyNet` against 8 fixed External Anchor
opponents whose match results NEVER enter `DeckSynergyNet` / `DeckExperienceStore`.
Uses identical deterministic duplicate-bridge deal seeds for BEFORE vs AFTER runs so
improvements are measured via paired differences (not noisy training metrics like ValMAE).
"""

from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import math
import os
import sys
import time
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import torch

ROOT_DIR = os.path.abspath(os.path.dirname(__file__))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from engine.battle_engine import BattleEngine
from engine.benchmark_ruler import deal_seed
from engine.card_encoder_v3 import CardCatalogEncoderV3
from engine.card_model import DECK_SIZE, extract_settled_deck_ids, get_card_db
from engine.deck_sampler_v3 import play_single_game_v3
from engine.deck_synergy_net import (
    DeckSynergyNet,
    compute_deck_composition_vector,
    load_synergy_net_compat,
    pack_deck_tokens,
    resolve_model_context_indices,
)
from engine.master_fighter_v3 import FrozenMasterPlayerV3, MasterFighterV3
from engine.roster_40 import ROSTER_40, ROSTER_MAP
from trainer.deck_league_v3 import (
    _wilson_ci95,
    ensure_external_anchor_decks,
    load_frozen_master_v3,
)

_W_DB = None
_W_PILOT = None
_W_ENG = None


def _worker_init(state_dict_cpu: Dict[str, torch.Tensor]) -> None:
    global _W_DB, _W_PILOT, _W_ENG
    os.environ["OMP_NUM_THREADS"] = "1"
    os.environ["MKL_NUM_THREADS"] = "1"
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    try:
        torch.set_num_threads(1)
    except Exception:
        pass
    _W_DB = get_card_db()
    cat = CardCatalogEncoderV3(_W_DB)
    m = MasterFighterV3(cat)
    m.load_state_dict(state_dict_cpu)
    _W_PILOT = FrozenMasterPlayerV3(m, db=_W_DB, deterministic=True)
    _W_ENG = BattleEngine(_W_DB)


def _eval_model_chunk(
    tasks: List[Tuple[str, List[int], List[Tuple[str, List[int]]], int, int]]
) -> List[Dict[str, Any]]:
    assert _W_DB is not None and _W_PILOT is not None and _W_ENG is not None
    out: List[Dict[str, Any]] = []
    for mid, dk, anchors, pairs_per_anchor, base_seed in tasks:
        wins_eq = 0.0
        games = 0
        turns_sum = 0
        per_anc: Dict[str, float] = {}
        pair_scores: List[float] = []
        for a_i, (a_name, a_dk) in enumerate(anchors):
            a_w = 0.0
            a_g = 0
            for p_i in range(pairs_per_anchor):
                d_seed = deal_seed(base_seed, a_i * 131 + 17, p_i)
                w0 = play_single_game_v3(_W_ENG, dk, a_dk, _W_PILOT, _W_PILOT, d_seed)
                r0 = _W_ENG.get_result()
                s0 = 1.0 if w0 == 0 else (0.5 if w0 not in (0, 1) else 0.0)
                turns_sum += int(r0.turns)

                w1 = play_single_game_v3(_W_ENG, a_dk, dk, _W_PILOT, _W_PILOT, d_seed)
                r1 = _W_ENG.get_result()
                s1 = 1.0 if w1 == 1 else (0.5 if w1 not in (0, 1) else 0.0)
                turns_sum += int(r1.turns)

                a_w += s0 + s1
                a_g += 2
                pair_scores.append(0.5 * (s0 + s1))
            wins_eq += a_w
            games += a_g
            per_anc[a_name] = round(100.0 * a_w / max(1, a_g), 2)
        lo, hi, hw = _wilson_ci95(wins_eq, games)
        out.append({
            "model_id": mid,
            "category": ROSTER_MAP[mid].category,
            "games": games,
            "wins_equiv": wins_eq,
            "wr_pct": round(100.0 * wins_eq / max(1, games), 2),
            "ci95_low": lo,
            "ci95_high": hi,
            "ci95_halfwidth_pct": hw,
            "worst_anchor_pct": min(per_anc.values()) if per_anc else 0.0,
            "avg_turns": round(turns_sum / max(1, games), 2),
            "per_anchor": per_anc,
            "pair_scores": pair_scores,
        })
    return out


def _spearman_corr(x: List[float], y: List[float]) -> float:
    n = len(x)
    if n < 3:
        return 0.0
    rx = np.argsort(np.argsort(np.asarray(x, dtype=np.float64))).astype(np.float64)
    ry = np.argsort(np.argsort(np.asarray(y, dtype=np.float64))).astype(np.float64)
    rx -= rx.mean()
    ry -= ry.mean()
    den = float(np.sqrt((rx * rx).sum() * (ry * ry).sum()))
    return round(float((rx * ry).sum() / den), 4) if den > 1e-12 else 0.0


def _eval_h2h_chunk(
    tasks: List[Tuple[str, List[int], List[int], int, int]]
) -> List[Dict[str, Any]]:
    """Direct duplicate-bridge head-to-head: each model's Gen-N deck vs its own frozen Gen-3 baseline deck."""
    assert _W_DB is not None and _W_PILOT is not None and _W_ENG is not None
    out: List[Dict[str, Any]] = []
    for mid, dk_new, dk_old, pairs_cnt, base_seed in tasks:
        if dk_new == dk_old:
            out.append({
                "model_id": mid, "changed": False, "games": 0, "wins_equiv": 0.0,
                "wr_pct": 50.0, "pair_scores": [0.5] * pairs_cnt,
            })
            continue
        wins_eq = 0.0
        games = 0
        pair_scores: List[float] = []
        for p_i in range(pairs_cnt):
            d_seed = deal_seed(base_seed, 4242, p_i)
            w0 = play_single_game_v3(_W_ENG, dk_new, dk_old, _W_PILOT, _W_PILOT, d_seed)
            s0 = 1.0 if w0 == 0 else (0.5 if w0 not in (0, 1) else 0.0)
            w1 = play_single_game_v3(_W_ENG, dk_old, dk_new, _W_PILOT, _W_PILOT, d_seed)
            s1 = 1.0 if w1 == 1 else (0.5 if w1 not in (0, 1) else 0.0)
            wins_eq += s0 + s1
            games += 2
            pair_scores.append(0.5 * (s0 + s1))
        out.append({
            "model_id": mid,
            "changed": True,
            "games": games,
            "wins_equiv": wins_eq,
            "wr_pct": round(100.0 * wins_eq / max(1, games), 2),
            "pair_scores": pair_scores,
        })
    return out


def run_benchmark(
    target_root: str,
    out_path: str,
    pairs_per_anchor: int = 1,
    workers: int = 6,
    base_seed: int = 90001210,
    compare_before: Optional[str] = None,
    compare_h2h_decks: Optional[str] = None,
    h2h_pairs: int = 4,
) -> Dict[str, Any]:
    torch.set_num_threads(1)
    t0 = time.time()
    db = get_card_db()
    frozen_dir = os.path.join(target_root, "benchmarks", "master_fighter_v3_frozen")
    pilot, pinfo = load_frozen_master_v3(db, frozen_dir=frozen_dir, allow_champion_fallback=False)

    anchors = ensure_external_anchor_decks(
        db, cache_path=os.path.join(target_root, "benchmarks", "external_anchor_decks.json")
    )
    decks_dir = os.path.join(target_root, "saved_models_v3_decks")
    loaded_decks: Dict[str, List[int]] = {}
    deck_gens: Dict[str, int] = {}
    for spec in ROSTER_40:
        p = os.path.join(decks_dir, spec.model_id, "settled_deck.json")
        if os.path.isfile(p):
            raw = json.load(open(p, "r", encoding="utf-8"))
            dk = extract_settled_deck_ids(raw, expected_len=DECK_SIZE)
            if len(dk) == DECK_SIZE:
                loaded_decks[spec.model_id] = dk
                deck_gens[spec.model_id] = int(raw.get("generation", 0)) if isinstance(raw, dict) else 0

    if not loaded_decks:
        raise RuntimeError(f"No settled_deck.json decks found under '{decks_dir}'")

    sd_cpu = {k: v.detach().cpu() for k, v in pilot.model.state_dict().items()}
    tasks = [
        (mid, loaded_decks[mid], anchors, pairs_per_anchor, base_seed + idx * 1009)
        for idx, mid in enumerate(sorted(loaded_decks.keys()))
    ]
    n_workers = max(1, min(int(workers), len(tasks)))
    chunk_sz = max(1, (len(tasks) + n_workers - 1) // n_workers)
    chunks = [tasks[i : i + chunk_sz] for i in range(0, len(tasks), chunk_sz)]

    rows: List[Dict[str, Any]] = []
    h2h_summary: Optional[Dict[str, Any]] = None
    with ProcessPoolExecutor(max_workers=n_workers, initializer=_worker_init, initargs=(sd_cpu,)) as ex:
        futs = [ex.submit(_eval_model_chunk, ch) for ch in chunks]
        for fut in as_completed(futs):
            rows.extend(fut.result())

        # Optional Question #2: Direct Head-to-Head Gen-N decks vs frozen Gen-3 baseline decks!
        if compare_h2h_decks and os.path.isdir(compare_h2h_decks):
            h2h_tasks: List[Tuple[str, List[int], List[int], int, int]] = []
            for idx, mid in enumerate(sorted(loaded_decks.keys())):
                p_old = os.path.join(compare_h2h_decks, mid, "settled_deck.json")
                if os.path.isfile(p_old):
                    raw_old = json.load(open(p_old, "r", encoding="utf-8"))
                    dk_old = extract_settled_deck_ids(raw_old, expected_len=DECK_SIZE)
                    if len(dk_old) == DECK_SIZE:
                        h2h_tasks.append((mid, loaded_decks[mid], dk_old, max(1, int(h2h_pairs)), base_seed + 555000 + idx * 173))
            if h2h_tasks:
                h_chunk = max(1, (len(h2h_tasks) + n_workers - 1) // n_workers)
                h_futs = [ex.submit(_eval_h2h_chunk, h2h_tasks[i : i + h_chunk]) for i in range(0, len(h2h_tasks), h_chunk)]
                h_rows: List[Dict[str, Any]] = []
                for hf in as_completed(h_futs):
                    h_rows.extend(hf.result())
                changed_rows = [r for r in h_rows if r["changed"]]
                tot_hw = sum(float(r["wins_equiv"]) for r in changed_rows)
                tot_hg = sum(int(r["games"]) for r in changed_rows)
                h_lo, h_hi, h_half = _wilson_ci95(tot_hw, tot_hg) if tot_hg > 0 else (50.0, 50.0, 0.0)
                h2h_summary = {
                    "baseline_dir": compare_h2h_decks,
                    "models_compared": len(h_rows),
                    "models_changed_from_gen3": len(changed_rows),
                    "direct_h2h_games": tot_hg,
                    "gen_n_vs_gen3_wr_pct": round(100.0 * tot_hw / max(1, tot_hg), 2) if tot_hg > 0 else 50.0,
                    "ci95_low": h_lo,
                    "ci95_high": h_hi,
                    "ci95_halfwidth_pct": h_half,
                    "models_beating_gen3": sum(1 for r in changed_rows if float(r["wr_pct"]) > 50.0),
                    "models_losing_to_gen3": sum(1 for r in changed_rows if float(r["wr_pct"]) < 50.0),
                    "models_tied_with_gen3": sum(1 for r in changed_rows if abs(float(r["wr_pct"]) - 50.0) < 0.01),
                    "per_model": [{k: v for k, v in r.items() if k != "pair_scores"} for r in sorted(h_rows, key=lambda x: x["model_id"])],
                }

    rows.sort(key=lambda r: r["model_id"])
    tot_w = sum(float(r["wins_equiv"]) for r in rows)
    tot_g = sum(int(r["games"]) for r in rows)
    o_lo, o_hi, o_hw = _wilson_ci95(tot_w, tot_g)

    # Category breakdown
    by_cat: Dict[str, List[float]] = {}
    for r in rows:
        by_cat.setdefault(r["category"], []).append(float(r["wr_pct"]))
    cat_summary = {c: round(float(np.mean(v)), 2) for c, v in sorted(by_cat.items())}

    # Score all 42 decks with DeckSynergyNet & measure TRUE ranking accuracy vs unseen anchors
    cat_enc = CardCatalogEncoderV3(db)
    syn_net = DeckSynergyNet(cat_enc)
    syn_ckpt = os.path.join(target_root, "logs", "v3_deck_league", "synergy_net_v4.pt")
    syn_meta: Dict[str, Any] = {"loaded": False}
    if os.path.isfile(syn_ckpt):
        syn_meta = load_synergy_net_compat(syn_net, syn_ckpt)
    syn_net.eval()
    syn_net.refresh_card_cache()

    preds: List[float] = []
    actuals: List[float] = []
    with torch.no_grad():
        for r in rows:
            mid = r["model_id"]
            dk = loaded_decks[mid]
            c, cp, m = pack_deck_tokens(dk)
            cmp_v = compute_deck_composition_vector(dk, db)
            si, ci = resolve_model_context_indices(mid, r["category"])
            pv, _, _ = syn_net.forward_decks(
                torch.from_numpy(c).unsqueeze(0),
                torch.from_numpy(cp).unsqueeze(0),
                torch.from_numpy(m).unsqueeze(0),
                torch.from_numpy(cmp_v).unsqueeze(0),
                spec_ids=torch.tensor([si], dtype=torch.long),
                cat_ids=torch.tensor([ci], dtype=torch.long),
            )
            p_val = float(pv[0].item())
            r["synergy_pred_pct"] = round(p_val * 100.0, 2)
            r["deck_generation"] = deck_gens.get(mid, 0)
            preds.append(p_val)
            actuals.append(float(r["wr_pct"]) / 100.0)

    spearman = _spearman_corr(preds, actuals)
    ranked_by_pred = sorted(rows, key=lambda r: -float(r["synergy_pred_pct"]))
    top10_wr = round(float(np.mean([r["wr_pct"] for r in ranked_by_pred[:10]])), 2)
    bot10_wr = round(float(np.mean([r["wr_pct"] for r in ranked_by_pred[-10:]])), 2)
    sep_gap = round(top10_wr - bot10_wr, 2)

    bal_p = os.path.join(target_root, "logs", "v3_deck_league", "balance_report_v3.json")
    cur_gen = 0
    if os.path.isfile(bal_p):
        try:
            cur_gen = int(json.load(open(bal_p, "r", encoding="utf-8")).get("generation", 0))
        except Exception:
            pass

    report: Dict[str, Any] = {
        "target_root": target_root,
        "generation": cur_gen,
        "models_evaluated": len(rows),
        "anchors": [a[0] for a in anchors],
        "pairs_per_anchor": pairs_per_anchor,
        "total_games": tot_g,
        "overall_wr_pct": round(100.0 * tot_w / max(1, tot_g), 2),
        "overall_ci95_low": o_lo,
        "overall_ci95_high": o_hi,
        "overall_ci95_halfwidth_pct": o_hw,
        "mean_worst_anchor_pct": round(float(np.mean([r["worst_anchor_pct"] for r in rows])), 2),
        "models_above_50_pct": sum(1 for r in rows if float(r["wr_pct"]) >= 50.0),
        "models_below_40_pct": sum(1 for r in rows if float(r["wr_pct"]) < 40.0),
        "avg_turns": round(float(np.mean([r["avg_turns"] for r in rows])), 2),
        "category_wr_pct": cat_summary,
        "synergy_net_unseen_ranking": {
            "spearman_rho": spearman,
            "top10_pred_true_wr_pct": top10_wr,
            "bot10_pred_true_wr_pct": bot10_wr,
            "top10_minus_bot10_gap_pct": sep_gap,
            "ckpt_loaded": bool(syn_meta.get("loaded", False)),
            "ckpt_generation": syn_meta.get("generation"),
        },
        "direct_h2h_vs_gen3": h2h_summary,
        "master_disk_sha256": pinfo["disk_sha256"],
        "master_ckpt_ram_sha256": pinfo.get("checkpoint_ram_sha256", pinfo["ram_sha256"]),
        "elapsed_sec": round(time.time() - t0, 1),
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "per_model": [{k: v for k, v in r.items() if k != "pair_scores"} for r in rows],
        "_pair_scores": {r["model_id"]: r["pair_scores"] for r in rows},
    }

    if compare_before and os.path.isfile(compare_before):
        bef = json.load(open(compare_before, "r", encoding="utf-8"))
        b_map = {r["model_id"]: r for r in (bef.get("per_model") or [])}
        b_pairs = bef.get("_pair_scores") or {}
        deltas: List[float] = []
        pair_diffs: List[float] = []
        improved = 0
        regressed = 0
        changed_decks = 0
        for r in rows:
            mid = r["model_id"]
            if mid in b_map:
                d_wr = float(r["wr_pct"]) - float(b_map[mid]["wr_pct"])
                deltas.append(d_wr)
                if d_wr > 0.01:
                    improved += 1
                elif d_wr < -0.01:
                    regressed += 1
                if r.get("deck_generation", 0) != b_map[mid].get("deck_generation", 0):
                    changed_decks += 1
                bp = b_pairs.get(mid) or []
                ap = r["pair_scores"]
                if len(bp) == len(ap):
                    pair_diffs.extend([float(a) - float(b) for a, b in zip(ap, bp)])
        # Paired bootstrap 95% CI on mean pair difference across all unseen matches
        boot_lo, boot_hi = 0.0, 0.0
        if pair_diffs:
            arr = np.asarray(pair_diffs, dtype=np.float64)
            rng = np.random.default_rng(20261210)
            boots = rng.choice(arr, size=(2000, len(arr)), replace=True).mean(axis=1) * 100.0
            boot_lo = round(float(np.percentile(boots, 2.5)), 2)
            boot_hi = round(float(np.percentile(boots, 97.5)), 2)

        b_syn = bef.get("synergy_net_unseen_ranking") or {}
        report["comparison_vs_before"] = {
            "before_generation": bef.get("generation"),
            "after_generation": cur_gen,
            "before_wr_pct": bef.get("overall_wr_pct"),
            "after_wr_pct": report["overall_wr_pct"],
            "wr_delta_pct": round(float(report["overall_wr_pct"]) - float(bef.get("overall_wr_pct", 0.0)), 2),
            "paired_delta_ci95_pct": [boot_lo, boot_hi],
            "models_improved": improved,
            "models_regressed": regressed,
            "models_tied": len(deltas) - improved - regressed,
            "before_spearman_rho": b_syn.get("spearman_rho"),
            "after_spearman_rho": spearman,
            "spearman_delta": round(spearman - float(b_syn.get("spearman_rho", 0.0)), 4),
            "before_top10_bot10_gap_pct": b_syn.get("top10_minus_bot10_gap_pct"),
            "after_top10_bot10_gap_pct": sep_gap,
        }

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    print(
        f"[UNSEEN BENCHMARK Gen {cur_gen}] {len(rows)} decks x {len(anchors)} external anchors ({tot_g} games in {report['elapsed_sec']}s) | "
        f"WR={report['overall_wr_pct']:.2f}% (±{o_hw:.2f}% 95% CI) | >=50%: {report['models_above_50_pct']}/42 | "
        f"SynergyNet Spearman={spearman:+.4f} | Top10-Bot10 Gap={sep_gap:+.2f}%",
        flush=True,
    )
    if "comparison_vs_before" in report:
        cmp_d = report["comparison_vs_before"]
        print(
            f"[BEFORE vs AFTER] WR: {cmp_d['before_wr_pct']}% -> {cmp_d['after_wr_pct']}% "
            f"(Δ={cmp_d['wr_delta_pct']:+.2f}%, Paired 95% CI=[{cmp_d['paired_delta_ci95_pct'][0]:+.2f}%, {cmp_d['paired_delta_ci95_pct'][1]:+.2f}%]) | "
            f"Improved={cmp_d['models_improved']}, Regressed={cmp_d['models_regressed']} | "
            f"Spearman: {cmp_d['before_spearman_rho']} -> {cmp_d['after_spearman_rho']}",
            flush=True,
        )
    if h2h_summary is not None:
        print(
            f"[Q2 DIRECT H2H vs GEN 3] Changed={h2h_summary['models_changed_from_gen3']}/42 | "
            f"Gen {cur_gen} vs Gen 3 WR={h2h_summary['gen_n_vs_gen3_wr_pct']:.2f}% (±{h2h_summary['ci95_halfwidth_pct']:.2f}% 95% CI, {h2h_summary['direct_h2h_games']} games) | "
            f"Beat Gen3={h2h_summary['models_beating_gen3']}, Lost={h2h_summary['models_losing_to_gen3']}, Tied={h2h_summary['models_tied_with_gen3']}",
            flush=True,
        )
    return report


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--target-root", default=ROOT_DIR)
    ap.add_argument("--out", required=True)
    ap.add_argument("--pairs-per-anchor", type=int, default=1)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--compare-before", default=None)
    ap.add_argument("--compare-h2h-decks", default=None)
    ap.add_argument("--h2h-pairs", type=int, default=4)
    args = ap.parse_args()
    run_benchmark(
        target_root=args.target_root,
        out_path=args.out,
        pairs_per_anchor=args.pairs_per_anchor,
        workers=args.workers,
        compare_before=args.compare_before,
        compare_h2h_decks=args.compare_h2h_decks,
        h2h_pairs=args.h2h_pairs,
    )


if __name__ == "__main__":
    main()
