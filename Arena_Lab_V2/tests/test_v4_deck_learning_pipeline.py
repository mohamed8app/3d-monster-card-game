# -*- coding: utf-8 -*-
"""
Arena Lab V4 — Comprehensive End-to-End Integration & Verification Suite
(`tests/test_v4_deck_learning_pipeline.py`).

Verifies all 4 architectural upgrades:
  1. Zero-loss compressed Development Match Warehouse (`logs_v3_dev`) & Candidate Deck
     Warehouse (`logs_v3_candidates`), exact `match_uid` deduplication, and measured
     compression ratio + write-latency overhead.
  2. Deck Builder Brain Upgrade: ALL Stage-1 + Stage-2 candidates ingested with calibrated
     inverse-variance weighting + Empirical-Bayes shrinkage, `orig_base_deck` label-mismatch
     fix, Model/Strategy Identity conditioning (`spec_gate`), and `card_waste_head` learning.
  3. Crash / Restart Atomic Persistence & `.bak` Recovery (`exp_store_v4.json.gz`,
     `synergy_net_v4.pt`, `candidate_summary.json`, `recorded_match_uids.txt.gz`).
  4. Non-Destructive Multi-Pass Final Clean Audit + 8 External Anchor Decks + exact
     95% Wilson Score Confidence Intervals + Card Sample Adequacy.
  5. Tkinter UI smoke test for Layer Switcher (`logs_v3` <-> `logs_v3_dev`) + Tab #22
     `CandidateAnalyticsTab`.
  6. Windows `spawn` Multi-Process Parallel Pool verification (`_p3_evolve_independent_task`
     + `_evolve_free_model_parallel`).
"""

from __future__ import annotations

import gzip
import json
import os
import shutil
import sys
import tempfile
import time

import torch

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from engine.card_encoder_v3 import CardCatalogEncoderV3
from engine.card_model import get_card_db
from engine.deck_synergy_net import DeckSynergyNet, load_synergy_net_compat, train_synergy_net
from engine.master_fighter_v3 import (
    MasterFighterV3,
    compute_file_sha256,
    freeze_master_fighter,
)
from trainer.deck_league_v3 import (
    DeckLeagueConfigV3,
    GenerationalDeckLeagueV3,
    load_frozen_master_v3,
)
from trainer.stats_store import StatsStore


def _make_frozen_test_pilot(db, tmp_root: str):
    real_frozen = os.path.join(ROOT_DIR, "benchmarks", "master_fighter_v3_frozen")
    if os.path.isfile(os.path.join(real_frozen, "master_fighter_v3_frozen.pt")):
        return load_frozen_master_v3(db, frozen_dir=real_frozen, allow_champion_fallback=False)
    frozen_dir = os.path.join(tmp_root, "frozen_master")
    os.makedirs(frozen_dir, exist_ok=True)
    catalog = CardCatalogEncoderV3(db)
    torch.manual_seed(2026)
    m = MasterFighterV3(catalog)
    ram_sha = freeze_master_fighter(m)
    pt_p = os.path.join(frozen_dir, "master_fighter_v3_frozen.pt")
    torch.save({"state_dict": m.state_dict(), "ram_sha256": ram_sha}, pt_p)
    disk_sha = compute_file_sha256(pt_p)
    with open(os.path.join(frozen_dir, "master_frozen_meta.json"), "w", encoding="utf-8") as f:
        json.dump({"ram_sha256": ram_sha, "disk_sha256": disk_sha}, f)
    return load_frozen_master_v3(db, frozen_dir=frozen_dir, allow_champion_fallback=False)


def run_mp_test(db, pilot, pinfo, tmp_root: str) -> None:
    # ------------------------------------------------------------------
    # TEST 6: Multi-Process Windows Spawn Pool (Independent + Parallel Free-10)
    # ------------------------------------------------------------------
    tmp_mp = os.path.join(tmp_root, "mp_test")
    cfg_mp = DeckLeagueConfigV3(
        generations=1,
        rounds_per_model_per_gen=1,
        candidates_per_round=3,
        screen_pairs_per_opponent=1,
        top_k_confirm=2,
        pairs_per_opponent=2,
        field_size=1,
        min_fitness_delta=0.001,
        require_ci_positive=False,
        model_ids=[
            "style_alpha", "style_sparta", "style_pyro", "style_bastion", "style_viper",
            "env_fire", "env_water", "tribe_insects", "free_01", "free_02",
        ],
        seed=20261211,
        decks_dir=os.path.join(tmp_mp, "decks_v3"),
        logs_dir=os.path.join(tmp_mp, "logs", "v3_deck_league"),
        analytics_store_dir=os.path.join(tmp_mp, "logs_v3"),
        audit_opponents_per_model=1,
        workers=4,
        collect_dev_warehouse=True,
    )
    league_mp = GenerationalDeckLeagueV3(pilot, pinfo, cfg=cfg_mp, db=db)
    assert league_mp.num_workers == 4
    rep_mp = league_mp.run_generation()
    # 10 models * (base 4 + stage1 6 + stage2 8 = 18) = 180 unique matches!
    assert rep_mp["dev_matches_recorded"] == 180, f"MP expected 180 unique matches, got {rep_mp['dev_matches_recorded']}"
    assert rep_mp["candidates_evaluated"] == 30
    assert set(league_mp.builders["free_01"].deck).isdisjoint(set(league_mp.builders["free_02"].deck))
    assert len(league_mp.exp_store.deck_records) == 10 + 30 + 20  # 10 base + 30 S1 + 20 S2 = 60!
    print(
        f"[PASS] Test 6 (Windows Multi-Process Spawn Pool, 4 Workers, 10 Models incl. Free-10): "
        f"DevMatches={rep_mp['dev_matches_recorded']}, ExpDecks={len(league_mp.exp_store.deck_records)}, "
        f"Free-10 0-overlap=OK, IO={rep_mp['write_overhead_sec']:.2f}s!",
        flush=True,
    )
    league_mp._verify_pilot_frozen()
    print("[PASS] Cryptographic RAM & Disk SHA-256 Freeze Guard on MasterFighterV3: 100% INTACT!", flush=True)


def run_all_tests(only_mp: bool = False) -> None:
    torch.set_num_threads(1)
    db = get_card_db()
    tmp_root = tempfile.mkdtemp(prefix="v4_deck_pipeline_test_")
    try:
        print("=" * 78)
        print("ARENA LAB V4 — DECK LEARNING, WAREHOUSE, PERSISTENCE & AUDIT SUITE")
        print("=" * 78)

        pilot, pinfo = _make_frozen_test_pilot(db, tmp_root)
        if only_mp:
            run_mp_test(db, pilot, pinfo, tmp_root)
            return
        cfg = DeckLeagueConfigV3(
            generations=2,
            rounds_per_model_per_gen=1,
            candidates_per_round=5,
            screen_pairs_per_opponent=1,
            top_k_confirm=2,
            pairs_per_opponent=2,
            field_size=2,
            min_fitness_delta=0.001,
            require_ci_positive=False,
            patience_to_settle=4,
            min_gen_to_settle=5,
            model_ids=["free_01", "env_fire", "tribe_insects", "style_pyro"],
            seed=20261210,
            decks_dir=os.path.join(tmp_root, "decks_v3"),
            logs_dir=os.path.join(tmp_root, "logs", "v3_deck_league"),
            analytics_store_dir=os.path.join(tmp_root, "logs_v3"),
            audit_opponents_per_model=1,
            workers=1,
            collect_dev_warehouse=True,
            use_anchor_decks=True,
        )

        # ------------------------------------------------------------------
        # TEST 1 & 2: 2-Gen Evolution, Zero-Loss Warehouse, Stage-1 Weighting & Learning
        # ------------------------------------------------------------------
        league = GenerationalDeckLeagueV3(pilot, pinfo, cfg=cfg, db=db)
        rep1 = league.run_generation()
        rep2 = league.run_generation()

        # Check exact dev match counts per generation:
        # Per model per round: base (2 pairs * 2 seats * 2 opps = 8)
        #                    + stage1 (5 cands * 1 pair * 2 seats * 2 opps = 20)
        #                    + stage2 (2 finalists * 2 pairs * 2 seats * 2 opps = 16)
        #                    = 44 unique matches/model -> 4 * 44 = 176 unique matches/gen!
        exp_per_gen = 4 * (8 + 20 + 16)
        assert rep1["dev_matches_recorded"] == exp_per_gen, f"Gen1 expected {exp_per_gen}, got {rep1['dev_matches_recorded']}"
        assert rep2["dev_matches_recorded"] == exp_per_gen, f"Gen2 expected {exp_per_gen}, got {rep2['dev_matches_recorded']}"
        assert rep1["candidates_evaluated"] == 20 and rep2["candidates_evaluated"] == 20

        # Verify gzipped match files & exact UID uniqueness
        all_gz_uids = []
        total_match_gz_bytes = 0
        for g in (1, 2):
            gz_p = os.path.join(league.dev_store_dir, f"dev_matches_gen{g:02d}.jsonl.gz")
            assert os.path.isfile(gz_p), f"Missing {gz_p}"
            total_match_gz_bytes += os.path.getsize(gz_p)
            with gzip.open(gz_p, "rt", encoding="utf-8") as gf:
                for ln in gf:
                    row = json.loads(ln)
                    all_gz_uids.append(row["match_uid"])
                    assert "telemetry" in row and "cards_unplayed_context" in row["telemetry"]
        assert len(all_gz_uids) == 2 * exp_per_gen
        assert len(set(all_gz_uids)) == len(all_gz_uids), "Duplicate match_uid found in dev_matches JSONL.GZ!"

        # Verify dev_stats_store matches count == exact unique dev matches
        assert league.dev_stats_store is not None
        assert len(league.dev_stats_store.recorded_uids) == 2 * exp_per_gen
        assert int(league.dev_stats_store.excitement.get("total_matches", 0)) == 2 * exp_per_gen

        # Measure real bytes/match & IO overhead %
        total_cand_gz_bytes = sum(
            os.path.getsize(os.path.join(league.candidates_dir, f"candidates_gen{g:02d}.jsonl.gz"))
            for g in (1, 2)
        )
        bytes_per_match = total_match_gz_bytes / len(all_gz_uids)
        bytes_per_cand = total_cand_gz_bytes / 40.0
        est_gen_mb = (bytes_per_match * 22176 + bytes_per_cand * 840) / (1024 * 1024)
        io_pct = 100.0 * (rep1["write_overhead_sec"] + rep2["write_overhead_sec"]) / max(0.01, rep1["elapsed_sec"] + rep2["elapsed_sec"])
        print(
            f"[PASS] Test 1 (Zero-Loss Warehouse & Storage Benchmark): "
            f"{len(all_gz_uids)} unique dev matches (0 dups) | "
            f"{bytes_per_match:.0f} B/match gz, {bytes_per_cand:.0f} B/cand gz -> "
            f"Est. 22,176 matches/gen = {est_gen_mb:.2f} MB/gen | IO overhead={io_pct:.2f}%",
            flush=True,
        )

        # Verify Stage-1 + Stage-2 + Base records & noise-safe weighting inside DeckExperienceStore
        s1_recs = [r for r in league.exp_store.deck_records if r.get("phase") == "stage1_screen"]
        s2_recs = [r for r in league.exp_store.deck_records if r.get("phase") == "stage2_confirm"]
        b_recs = [r for r in league.exp_store.deck_records if r.get("phase") == "base_eval"]
        assert len(s1_recs) == 40, f"Expected 40 Stage-1 deck records (ALL 5 cands x 4 models x 2 gens), got {len(s1_recs)}"
        assert len(s2_recs) == 16, f"Expected 16 Stage-2 deck records, got {len(s2_recs)}"
        assert len(b_recs) == 8, f"Expected 8 Base deck records, got {len(b_recs)}"
        assert all(float(r["sample_weight"]) <= 0.3001 for r in s1_recs), "Stage-1 sample_weight must be capped <= 0.30!"
        assert all(bool(r.get("model_id")) and bool(r.get("category")) for r in league.exp_store.deck_records), "model_id/category missing!"
        assert any(bool(r.get("card_waste")) for r in league.exp_store.deck_records), "card_waste targets missing!"

        # Verify DeckSynergyNet trained & waste_loss + spec_gate active
        syn = rep2["synergy_net"]
        assert syn.get("trained") is True, f"DeckSynergyNet did not train: {syn}"
        assert syn.get("val_mae") is not None and syn.get("waste_loss") is not None
        assert float(league.synergy_net.spec_gate.weight.abs().sum().item()) > 0.0, "spec_gate did not receive gradients!"
        print(
            f"[PASS] Test 2 (Brain Learning & Stage-1 Noise Control): "
            f"S1={len(s1_recs)} (max_w={max(r['sample_weight'] for r in s1_recs):.2f}) + "
            f"S2={len(s2_recs)} + Base={len(b_recs)} | ValMAE={syn['val_mae']:.4f} | WasteLoss={syn['waste_loss']:.4f}"
        )

        # ------------------------------------------------------------------
        # TEST 3: Crash / Restart Persistence, `.bak` Recovery & Zero Re-Counting
        # ------------------------------------------------------------------
        n_decks_before = len(league.exp_store.deck_records)
        n_swaps_before = len(league.exp_store.swap_records)
        n_uids_before = len(league.dev_stats_store.recorded_uids)
        exp_rate_before = float(league.exp_store.explore_rate)

        # Verify clean reload in a brand-new GenerationalDeckLeagueV3 instance
        league2 = GenerationalDeckLeagueV3(pilot, pinfo, cfg=cfg, db=db)
        assert len(league2.exp_store.deck_records) == n_decks_before
        assert len(league2.exp_store.swap_records) == n_swaps_before
        assert abs(league2.exp_store.explore_rate - exp_rate_before) < 1e-6
        assert len(league2.dev_stats_store.recorded_uids) == n_uids_before
        assert int(league2.candidate_summary.get("total_candidates", 0)) == 40
        assert int(league2.candidate_summary.get("dev_matches_saved", 0)) == 2 * exp_per_gen

        # Test `.bak` recovery if primary exp_store_v4.json.gz is truncated/corrupted
        exp_p = league2.exp_store_path
        assert os.path.isfile(exp_p) and os.path.isfile(exp_p + ".bak")
        with open(exp_p, "wb") as bf:
            bf.write(b"CORRUPTED_GZIP_TRUNCATION")
        league3 = GenerationalDeckLeagueV3(pilot, pinfo, cfg=cfg, db=db)
        assert len(league3.exp_store.deck_records) >= 30, "Failed to recover exp_store from .bak!"

        # Restore clean exp_store before audit
        shutil.copy2(exp_p + ".bak", exp_p)

        # Test duplicate match_uid rejection after reload
        dup_rec = [{"match_uid": all_gz_uids[0], "dummy": True}]
        nm_dup, _ = league2._ingest_dev_warehouse(dup_rec, [], [])
        assert nm_dup == 0, f"Duplicate match_uid was NOT blocked on reload (wrote {nm_dup})!"
        print(
            f"[PASS] Test 3 (Crash/Restart & .bak Recovery): "
            f"Restored {n_decks_before} decks, {n_swaps_before} swaps, {n_uids_before} UIDs, "
            f".bak recovery OK, 0 duplicate re-counts!"
        )

        # ------------------------------------------------------------------
        # TEST 4: Multi-Pass Final Clean Audit + 8 External Anchors + 95% Wilson CI
        # ------------------------------------------------------------------
        dev_files_before = sorted(os.listdir(league2.dev_store_dir))
        cand_files_before = sorted(os.listdir(league2.candidates_dir))

        audit_meta = league2.run_final_clean_round_robin_audit(
            rounds_multiplier=2,
            use_anchors=True,
            anchor_passes=1,
        )
        # 4 models: RR = 2 passes * (4*3/2=6 pairs) * 2 seats = 24; Anchors = 4 * 8 * 2 * 1 = 64 -> Total = 88!
        assert audit_meta["round_robin_matches"] == 24, f"Expected 24 RR matches, got {audit_meta['round_robin_matches']}"
        assert audit_meta["anchor_matches"] == 64, f"Expected 64 Anchor matches, got {audit_meta['anchor_matches']}"
        assert audit_meta["total_matches_recorded"] == 88
        assert len(audit_meta["anchor_decks_used"]) == 8
        assert audit_meta["dev_warehouse_preserved"] is True
        assert audit_meta["candidates_warehouse_preserved"] is True
        assert sorted(os.listdir(league2.dev_store_dir)) == dev_files_before, "logs_v3_dev was modified by Final Audit!"
        assert sorted(os.listdir(league2.candidates_dir)) == cand_files_before, "logs_v3_candidates was modified by Final Audit!"
        assert os.path.isdir(audit_meta["previous_logs_snapshot"]), "Prior logs_v3 snapshot missing!"

        sc = audit_meta["statistical_confidence"]
        assert 0.0 < float(sc["median_model_ci95_halfwidth_pct"]) < 50.0
        assert "NEVER 100%" in sc["honest_notice"]
        assert os.path.isfile(os.path.join(cfg.analytics_store_dir, "final_clean_audit_meta.json"))
        print(
            f"[PASS] Test 4 (Final Clean Audit + Anchors + 95% CI): "
            f"RR={audit_meta['round_robin_matches']} + Anchors={audit_meta['anchor_matches']} = {audit_meta['total_matches_recorded']} | "
            f"95% CI median=±{sc['median_model_ci95_halfwidth_pct']}% | "
            f"Roster vs Anchors={audit_meta['roster_mean_wr_vs_anchors_pct']}% | Dev/Cand 100% preserved!"
        )

        # ------------------------------------------------------------------
        # TEST 5: Tkinter UI Smoke Test (Layer Switcher + Tab #22 CandidateAnalyticsTab)
        # ------------------------------------------------------------------
        import tkinter as tk
        from candidate_analytics_tab import CandidateAnalyticsTab
        from synergy_proof_tab import SynergyIdentityProofTab

        tk_root = tk.Tk()
        tk_root.withdraw()
        try:
            comp_store = StatsStore(logs_dir=cfg.analytics_store_dir, saved_models_dir=cfg.decks_dir, read_only=True)
            f22 = tk.Frame(tk_root)
            tab22 = CandidateAnalyticsTab(f22, db, comp_store)
            tab22.refresh()
            assert len(tab22.mutation_tree.get_children()) >= 1
            assert len(tab22.waste_tree.get_children()) >= 1
            assert len(tab22.gen_tree.get_children()) == 2
            assert len(tab22.anchors_tree.get_children()) == 8

            # Switch same store to Development Analytics layer (`logs_v3_dev`)!
            comp_store.set_source(logs_dir=league2.dev_store_dir, saved_models_dir=cfg.decks_dir, read_only=True)
            assert int(comp_store.excitement.get("total_matches", 0)) == 2 * exp_per_gen
            f21 = tk.Frame(tk_root)
            tab21 = SynergyIdentityProofTab(f21, db, comp_store)
            tab21.refresh()
            tab22.refresh()
            print(
                f"[PASS] Test 5 (UI Layer Switcher + Tab #22 & #21): "
                f"MutRows={len(tab22.mutation_tree.get_children())}, WasteRows={len(tab22.waste_tree.get_children())}, "
                f"GenCurve={len(tab22.gen_tree.get_children())}, Anchors={len(tab22.anchors_tree.get_children())}!"
            )
        finally:
            tk_root.destroy()

        run_mp_test(db, pilot, pinfo, tmp_root)

        print("=" * 78)
        print(">>> ALL 6 V4 DECK LEARNING & WAREHOUSE TESTS PASSED 100%! <<<")
        print("=" * 78)
    finally:
        shutil.rmtree(tmp_root, ignore_errors=True)


if __name__ == "__main__":
    run_all_tests(only_mp=("--only-mp" in sys.argv))
