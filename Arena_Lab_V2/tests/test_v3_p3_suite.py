# -*- coding: utf-8 -*-
"""
Arena Lab V3 — Phase 3 (P3) Verification Suite (`tests/test_v3_p3_suite.py`).

Tests:
  1. All 42 Roster Models: initial legal 40-card deck + 20 consecutive mutations each (840 mutations, 0 violations)
  2. Generational Full-Field League (2 generations, Hall of Fame, Balance Report, Settled Decks)
     with hard RAM (parameters + buffers) & Disk SHA-256 Freeze Guard verification
  3. Single-Card Ablation + 2x2 Factorial Synergy + Hybrid Exploratory Pair Discovery +
     Benjamini-Hochberg (BH) & Benjamini-Yekutieli (BY) Multiple-Testing Control
"""

from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile

import torch

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from engine.benchmark_ruler import ensure_canonical_decks
from engine.card_encoder_v3 import CardCatalogEncoderV3
from engine.card_model import get_card_db
from engine.deck_builder_v3 import DeckBuilderV3, validate_deck_40
from engine.master_fighter_v3 import (
    FrozenMasterPlayerV3,
    MasterFighterV3,
    assert_frozen_unchanged,
    compute_file_sha256,
    freeze_master_fighter,
)
from engine.roster_40 import ROSTER_40
from engine.synergy_lab_v3 import (
    apply_bh_and_by_fdr,
    evaluate_single_card_ablation,
    run_synergy_batch_with_fdr,
    select_synergy_candidate_pairs,
)
from trainer.deck_league_v3 import (
    DeckLeagueConfigV3,
    GenerationalDeckLeagueV3,
    load_frozen_master_v3,
)


def test_1_all_42_roster_deck_legality_and_mutations(db) -> None:
    assert len(ROSTER_40) == 42
    for idx, spec in enumerate(ROSTER_40):
        b = DeckBuilderV3(spec, db=db, seed=100 + idx)
        ok, msg = validate_deck_40(b.deck, spec, db)
        assert ok, f"Initial deck failed for {spec.model_id}: {msg}"
        for m in range(20):
            cand = b.propose_mutation(num_swaps=(m % 3) + 1)
            ok2, msg2 = validate_deck_40(cand, spec, db)
            assert ok2, f"Mutation failed for {spec.model_id}: {msg2}"

    # Verify 70/30 Smart Weak-Card Eviction strongly prioritizes weak cards while keeping 100% legal pool
    b_ev = DeckBuilderV3(ROSTER_40[10], db=db, seed=555)  # env_fire
    weak_cid = b_ev.deck[0]
    strong_cid = next(c for c in b_ev.deck if c != weak_cid)
    b_ev.card_perf_scores = {c: (0.12 if c == weak_cid else (0.90 if c == strong_cid else 0.55)) for c in set(b_ev.deck)}
    evicted_weak = 0
    evicted_strong = 0
    for _ in range(400):
        idx_d = b_ev._pick_drop_index(b_ev.deck, smart_evict_prob=0.70)
        if b_ev.deck[idx_d] == weak_cid:
            evicted_weak += 1
        elif b_ev.deck[idx_d] == strong_cid:
            evicted_strong += 1
    assert evicted_weak > evicted_strong * 2.5, (
        f"Smart eviction must target weak cards much more often than strong cards ({evicted_weak} vs {evicted_strong})"
    )
    print(
        f"[PASS] Test 1: All 42 Roster models passed 840 constrained mutations (0 violations) "
        f"+ 70/30 Smart Eviction verified (weak={evicted_weak} vs strong={evicted_strong})!"
    )


def test_2_generational_league_and_freeze_guard(db) -> None:
    tmp_root = tempfile.mkdtemp(prefix="v3_p3_test_")
    try:
        frozen_dir = os.path.join(tmp_root, "frozen_master")
        os.makedirs(frozen_dir, exist_ok=True)
        catalog = CardCatalogEncoderV3(db)
        torch.manual_seed(42)
        m = MasterFighterV3(catalog)
        ram_sha = freeze_master_fighter(m)
        pt_p = os.path.join(frozen_dir, "master_fighter_v3_frozen.pt")
        torch.save({"state_dict": m.state_dict(), "ram_sha256": ram_sha}, pt_p)
        disk_sha = compute_file_sha256(pt_p)
        with open(os.path.join(frozen_dir, "master_frozen_meta.json"), "w", encoding="utf-8") as f:
            json.dump({"ram_sha256": ram_sha, "disk_sha256": disk_sha}, f)

        pilot, pinfo = load_frozen_master_v3(db, frozen_dir=frozen_dir, allow_champion_fallback=False)
        assert pinfo["ram_sha256"] == ram_sha and pinfo["disk_sha256"] == disk_sha

        cfg = DeckLeagueConfigV3(
            generations=2,
            rounds_per_model_per_gen=1,
            candidates_per_round=2,
            pairs_per_opponent=1,
            field_size=4,
            require_ci_positive=False,
            patience_to_settle=2,
            model_ids=["free_01", "free_02", "env_fire", "tribe_insects", "style_pyro", "style_bastion"],
            seed=20261202,
            decks_dir=os.path.join(tmp_root, "decks_v3"),
            logs_dir=os.path.join(tmp_root, "logs_v3"),
            analytics_store_dir=os.path.join(tmp_root, "analytics_v3"),
            audit_opponents_per_model=1,
        )
        league = GenerationalDeckLeagueV3(pilot, pinfo, cfg=cfg, db=db)
        # Verify Playstyles keep 100% open 1,470-card pool (ZERO card forcing!)
        assert len(league.builders["style_pyro"].legal_pool) == 1470
        assert len(league.builders["style_bastion"].legal_pool) == 1470
        # Verify Free-10 mutual disjointness from initial decks
        assert set(league.builders["free_01"].deck).isdisjoint(set(league.builders["free_02"].deck))

        rep1 = league.run_generation()
        rep2 = league.run_generation()

        # Verify Free-10 mutual disjointness STILL holds strictly after 2 full generations
        assert set(league.builders["free_01"].deck).isdisjoint(set(league.builders["free_02"].deck))
        assert all("style_mastery_pct" in row for row in rep2["rankings"])
        assert len(league.builders["env_fire"].card_perf_scores) > 0, "Smart Eviction EMA card_perf_scores must be populated!"

        assert rep1["generation"] == 1 and rep2["generation"] == 2
        assert rep2["freeze_verified"] is True
        assert rep1["analytics_matches_recorded"] > 0 and rep2["analytics_matches_recorded"] > 0
        assert len(league.hall_of_fame) == 2
        assert os.path.isfile(os.path.join(cfg.logs_dir, "balance_report_v3.json"))
        assert os.path.isfile(os.path.join(cfg.analytics_store_dir, "roster_stats.json"))
        assert os.path.isfile(os.path.join(cfg.analytics_store_dir, "card_stats.json"))
        for mid in cfg.model_ids:
            assert os.path.isfile(os.path.join(cfg.decks_dir, mid, "settled_deck.json"))

        # Confirm cryptographic zero-drift AFTER 2 full generations
        assert_frozen_unchanged(
            pilot.model,
            expected_ram_sha256=ram_sha,
            checkpoint_path=pt_p,
            expected_disk_sha256=disk_sha,
        )
        print(
            f"[PASS] Test 2: 2-Gen Full-Field League (6 models, HOF={len(league.hall_of_fame)}) "
            f"+ RAM & Disk SHA-256 Freeze Guard 100% INTACT!"
        )
    finally:
        shutil.rmtree(tmp_root, ignore_errors=True)


def test_3_ablation_synergy_2x2_and_bh_by(db) -> None:
    # 3a. Mathematical BH vs BY check
    pvals = [0.001, 0.008, 0.015, 0.04, 0.20, 0.55, 0.80, 0.95]
    fdr = apply_bh_and_by_fdr(pvals, alpha=0.05)
    assert fdr["m"] == 8 and fdr["harmonic_c_m"] > 2.7
    for qb, qy in zip(fdr["q_bh"], fdr["q_by"]):
        assert qy >= qb - 1e-9, "BY q-value must be >= BH q-value!"
    assert fdr["pass_bh"][0] is True and fdr["pass_by"][0] is True
    assert sum(fdr["pass_by"]) <= sum(fdr["pass_bh"])

    # 3b. Hybrid candidate discovery (cooccurrence + exploratory)
    cd = ensure_canonical_decks(db)
    decks = [cd["decks"][n] for n in cd["deck_names"]]
    cands = select_synergy_candidate_pairs(decks, db, top_cooccur=10, exploratory_random=6, seed=77)
    n_co = sum(1 for c in cands if c["source"] == "cooccurrence")
    n_ex = sum(1 for c in cands if c["source"] == "exploratory")
    assert n_co == 10 and n_ex == 6

    # 3c. Live Single-Card Ablation + Live 2x2 Synergy Batch under Frozen MasterFighterV3
    catalog = CardCatalogEncoderV3(db)
    torch.manual_seed(99)
    pilot = FrozenMasterPlayerV3(MasterFighterV3(catalog), db=db, deterministic=True)
    host = list(decks[0])
    field = [(n, list(cd["decks"][n])) for n in cd["deck_names"][:2]]

    target_m = next(cid for cid in host if db.get(cid).type == "monster")
    abl = evaluate_single_card_ablation(db, pilot, host, target_m, field, pairs_per_opp=1, base_seed=3001)
    assert "ablation_delta_pct" in abl and abl["baseline_id"] != target_m

    syn = run_synergy_batch_with_fdr(db, pilot, host, cands[:3], field, pairs_per_opp=1, base_seed=4001)
    assert syn["total_pairs_tested"] == 3
    for row in syn["results"]:
        assert "q_bh" in row and "q_by" in row and row["q_by"] >= row["q_bh"] - 1e-9
    pilot.verify_integrity()
    print(
        f"[PASS] Test 3: Single-Card Ablation (delta={abl['ablation_delta_pct']:+.1f}%) + "
        f"2x2 Synergy (3 hybrid pairs) + BH/BY FDR (H_8={fdr['harmonic_c_m']}) + Freeze OK!"
    )


def main() -> None:
    db = get_card_db()
    print("=" * 78)
    print("ARENA LAB V3 — PHASE 3 (P3) VERIFICATION SUITE")
    print("=" * 78)
    test_1_all_42_roster_deck_legality_and_mutations(db)
    test_2_generational_league_and_freeze_guard(db)
    test_3_ablation_synergy_2x2_and_bh_by(db)
    print("=" * 78)
    print(">>> ALL 3 PHASE-3 (P3) GATES PASSED 100%! READY FOR UI/PC2 + P4! <<<")
    print("=" * 78)


if __name__ == "__main__":
    main()
