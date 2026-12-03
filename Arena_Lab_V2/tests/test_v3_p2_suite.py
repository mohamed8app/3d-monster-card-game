# -*- coding: utf-8 -*-
"""
Arena Lab V3 — Phase 2 (P2) Verification Suite (`tests/test_v3_p2_suite.py`).

Tests:
  1. CoverageDeckSamplerV3: 200 legal 40-card decks (max 2 copies), ZERO holdout-20 leakage
  2. SmoothedPFSPPool: Beta-Binomial prior prevents low-sample (3g) opponent hijacking
  3. Paired-Bootstrap Statistics: exact one-sided q_0.05 vs two-sided [q_0.025, q_0.975]
  4. Full End-to-End P2 Cycle: rollout + MaskablePPO + Aux Threat/Lethal + Promotion Gate +
     Fixed V3 Rulers + Holdout-20 Probe + 6-Stage Mastery Funnel + Difficulty Ladder +
     Graduation Freeze SHA-256 + Crash-Safe Resume!
"""

from __future__ import annotations

from collections import Counter
import os
import shutil
import sys
import tempfile

import numpy as np
import torch

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from engine.card_model import DECK_SIZE, MAX_COPIES, get_card_db
from engine.deck_sampler_v3 import (
    CoverageDeckSamplerV3,
    load_holdout_20_ids,
    paired_bootstrap_stats,
)
from engine.master_fighter_v3 import MasterFighterV3, assert_frozen_unchanged
from trainer.master_trainer_v3 import (
    MasterFighterTrainerV3,
    SmoothedPFSPPool,
    TrainerConfigV3,
)


def test_1_sampler_and_holdout_exclusion(db) -> None:
    ho = load_holdout_20_ids()
    assert len(ho) == 20
    sampler = CoverageDeckSamplerV3(db, holdout_ids=ho, seed=1234)
    seen = set()
    for _ in range(200):
        dk = sampler.sample_training_deck()
        assert len(dk) == DECK_SIZE
        cnts = Counter(dk)
        assert max(cnts.values()) <= MAX_COPIES
        assert ho.isdisjoint(dk), "Holdout leaked into training deck!"
        seen.update(dk)
    probe_decks = sampler.build_holdout_probe_decks(num_decks=10)
    probe_union = {cid for dk in probe_decks for cid in dk}
    assert len(probe_union & ho) == 20, "Holdout probe decks must cover all 20 holdout cards!"
    print(f"[PASS] Test 1: 200 training decks legal (0 holdout leaks, {len(seen)} unique cards exposed) + Holdout-20 probe covers 20/20")


def test_2_pfsp_smoothed_estimator() -> None:
    pool = SmoothedPFSPPool(alpha0=5.0, beta0=5.0, p_exp=2.0)
    e_small = {"id": "small_3g", "wins": 0.0, "games": 3}
    e_hard = {"id": "hard_100g", "wins": 10.0, "games": 100}
    e_easy = {"id": "easy_100g", "wins": 90.0, "games": 100}
    pool.entries = [e_small, e_hard, e_easy]
    w_small, w_hard, w_easy = pool.sampling_weights()
    assert w_hard > w_small > w_easy, f"Expected hard > small_3g > easy, got {(w_small, w_hard, w_easy)}"
    print(f"[PASS] Test 2: Smoothed PFSP weights verified (hard_100g={w_hard:.3f} > small_3g={w_small:.3f} > easy_100g={w_easy:.3f})")


def test_3_paired_bootstrap_math() -> None:
    # 400 pairs at 56% WR
    pairs = [1.0] * 140 + [0.5] * 168 + [0.0] * 92
    st = paired_bootstrap_stats(pairs, boot_b=5000, seed=7)
    assert abs(st["mean_wr"] - 0.56) < 1e-6
    assert st["ci95_1s_lo"] > st["ci95_2s_lo"] > 0.50
    assert st["ci95_2s_hi"] > st["mean_wr"]
    print(
        f"[PASS] Test 3: Paired-Bootstrap verified (mean={st['wr_pct']}%, "
        f"1s_LB={st['ci95_1s_lo_pct']}%, 2s_CI=[{st['ci95_2s_lo_pct']}%, {st['ci95_2s_hi_pct']}%])"
    )


def test_4_end_to_end_p2_cycle_ladder_and_resume(db) -> None:
    tmp_root = tempfile.mkdtemp(prefix="v3_p2_test_")
    try:
        cfg = TrainerConfigV3(
            cycles=2,
            games_per_cycle=6,
            ppo_epochs=2,
            minibatch_size=32,
            promo_pairs=4,
            ruler_eval_every=1,
            ruler_quick_pairs=2,
            holdout_probe_pairs=2,
            seed=20261202,
            resume=False,
            work_dir=os.path.join(tmp_root, "master_v3"),
            logs_dir=os.path.join(tmp_root, "logs_v3"),
            ladder_dir=os.path.join(tmp_root, "ladder_v3"),
            frozen_dir=os.path.join(tmp_root, "frozen_v3"),
        )
        trainer = MasterFighterTrainerV3(cfg, db=db)
        res = trainer.run_single_cycle()
        assert res["cycle"] == 1
        assert res["rollout"]["games"] == 6 and res["rollout"]["steps"] > 0
        assert res["funnel"]["stage1_seen_in_deck"] > 0 and res["funnel"]["stage4_played"] > 0
        assert "vs_oneply" in trainer.last_ruler_metrics
        assert "wr_pct" in trainer.last_holdout_metrics

        # Verify Difficulty Ladder capture + Graduation Freeze SHA-256 verification
        captured = trainer.ladder.maybe_capture_tier(
            trainer.champion, cycle=1, wr_random_pct=82.0, wr_heuristic_pct=50.0, wr_oneply_pct=20.0
        )
        assert "tier1_novice" in captured
        assert os.path.isfile(os.path.join(cfg.ladder_dir, "tier1_novice.pt"))

        grad_meta = trainer.freeze_graduated_master(trainer.last_ruler_metrics)
        frozen_pt = os.path.join(cfg.frozen_dir, grad_meta["checkpoint_file"])
        assert os.path.isfile(frozen_pt)
        ckpt = torch.load(frozen_pt, map_location="cpu", weights_only=False)
        reloaded = MasterFighterV3(trainer.catalog)
        reloaded.load_state_dict(ckpt["state_dict"])
        reloaded.eval()
        for p in reloaded.parameters():
            p.requires_grad_(False)
        assert_frozen_unchanged(
            reloaded,
            expected_ram_sha256=grad_meta["ram_sha256"],
            checkpoint_path=frozen_pt,
            expected_disk_sha256=grad_meta["disk_sha256"],
        )
        assert "tier5_grandmaster" in trainer.ladder.manifest["tiers"]

        # Verify crash-safe resume restores cycle, total_games, PFSP pool, and funnel
        cfg2 = TrainerConfigV3(
            cycles=2,
            games_per_cycle=4,
            promo_pairs=4,
            ruler_eval_every=1,
            ruler_quick_pairs=2,
            holdout_probe_pairs=2,
            seed=20261202,
            resume=True,
            work_dir=cfg.work_dir,
            logs_dir=cfg.logs_dir,
            ladder_dir=cfg.ladder_dir,
            frozen_dir=cfg.frozen_dir,
        )
        trainer2 = MasterFighterTrainerV3(cfg2, db=db)
        assert trainer2.cycle == 1 and trainer2.total_games == trainer.total_games
        assert len(trainer2.pfsp.entries) >= 1
        assert trainer2.funnel.summary()["stage4_played"] == trainer.funnel.summary()["stage4_played"]
        print(
            f"[PASS] Test 4: Full P2 Cycle + PPO/Aux + Gate + Funnel (stage4={res['funnel']['stage4_played']}) "
            f"+ Difficulty Ladder (Novice+Grandmaster) + Frozen SHA-256 + Resume PASSED!"
        )
    finally:
        shutil.rmtree(tmp_root, ignore_errors=True)


def main() -> None:
    db = get_card_db()
    print("=" * 78)
    print("ARENA LAB V3 — PHASE 2 (P2) VERIFICATION SUITE")
    print("=" * 78)
    test_1_sampler_and_holdout_exclusion(db)
    test_2_pfsp_smoothed_estimator()
    test_3_paired_bootstrap_math()
    test_4_end_to_end_p2_cycle_ladder_and_resume(db)
    print("=" * 78)
    print(">>> ALL 4 PHASE-2 (P2) GATES PASSED 100%! READY FOR P3! <<<")
    print("=" * 78)


if __name__ == "__main__":
    main()
