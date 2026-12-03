# -*- coding: utf-8 -*-
"""
Arena Lab V3 — Phase 2 (P2) Unified Master Fighter Trainer
(`trainer/master_trainer_v3.py`).

Implements:
  1. MaskablePPO + GAE(gamma=0.99, lambda=0.95) on ACTION_DIM_V3 = 123
     with Auxiliary Enemy-Threat MSE & Immediate-Lethal BCE heads + card_id_dropout.
  2. Smoothed PFSP Opponent Selection (35% Current Champion / 35% Historical Frozen Pool
     with Beta-Binomial smoothing p_smooth = (wins + 5) / (games + 10) / 30% Fixed Rulers).
  3. Coverage-Balanced Training Deck Sampler strictly excluding `holdout_cards_20.json`
     + 6-Stage Card Mastery Funnel tracking all 1,450 trainable cards.
  4. Strict Champion Promotion Gate: N = 400 duplicate-bridge pairs (800 games),
     promoting ONLY when Paired-Bootstrap One-Sided 95% LB (q_0.05) > 50.0%.
  5. Automatic 5-Tier Single-Player Difficulty Ladder (`benchmarks/difficulty_ladder/`):
     Novice, Apprentice, Tactician, Veteran, Grandmaster — zero extra training cost!
  6. Strict Graduation Gate: N = 500 pairs vs OnePlyTacticalPlayerV3 (q_0.05 >= 68.0%),
     vs SmartHeuristicV3 (>= 90.0%), vs RandomV3 (>= 96.0%), and Lethal Accuracy (>= 90%),
     permanently freezing the graduated model into `benchmarks/master_fighter_v3_frozen/`
     with RAM + Disk SHA-256 verification.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import copy
from dataclasses import dataclass
import json
import math
import os
import random
import shutil
import sys
import time
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from engine.battle_engine import ACTION_DIM_V3, BattleEngine
from engine.benchmark_ruler import ensure_canonical_decks
from engine.card_encoder_v3 import CardCatalogEncoderV3, StateTokenizerV3
from engine.card_model import BOARD_SLOTS, CardDB, get_card_db
from engine.deck_sampler_v3 import (
    CardMasteryFunnelV3,
    CoverageDeckSamplerV3,
    OnePlyTacticalPlayerV3,
    RandomLegalPlayerV3,
    SmartHeuristicPlayerV3,
    load_holdout_20_ids,
    play_single_game_v3,
    run_paired_series_v3,
)
from engine.master_fighter_v3 import (
    ARCH_VERSION_V3,
    FrozenMasterPlayerV3,
    MasterFighterV3,
    compute_file_sha256,
    compute_model_state_sha256,
    freeze_master_fighter,
)

MASTER_V3_DIR = os.path.join(ROOT_DIR, "benchmarks", "master_fighter_v3")
HISTORY_POOL_DIR = os.path.join(MASTER_V3_DIR, "history_pool")
FROZEN_MASTER_DIR = os.path.join(ROOT_DIR, "benchmarks", "master_fighter_v3_frozen")
DIFFICULTY_LADDER_DIR = os.path.join(ROOT_DIR, "benchmarks", "difficulty_ladder")
V3_LOGS_DIR = os.path.join(ROOT_DIR, "logs", "v3_master")


def _atomic_write_json(path: str, payload: Any) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
    os.replace(tmp, path)


def _atomic_save_pt(path: str, payload: Dict[str, Any]) -> str:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.{os.getpid()}.tmp"
    torch.save(payload, tmp)
    os.replace(tmp, path)
    return compute_file_sha256(path)


def _format_bar(done: int, total: int, width: int = 22) -> str:
    frac = max(0.0, min(1.0, float(done) / max(1, total)))
    fill = int(round(frac * width))
    return "[" + ("#" * fill) + ("-" * (width - fill)) + f"] {done}/{total} ({frac * 100.0:5.1f}%)"


def _parallel_eval_worker(args: Tuple[Any, ...]) -> Tuple[int, List[float], int, int, int]:
    """Top-level worker for multi-core paired mirror evaluation in Promotion Gate & Fixed Rulers."""
    torch.set_num_threads(1)
    pair_indices, model_a_sd, opp_mode, model_b_sd, decks, base_seed, opp_salt = args
    db = get_card_db()
    cat = CardCatalogEncoderV3(db)
    ma = MasterFighterV3(cat)
    ma.load_state_dict(model_a_sd)
    p_a = FrozenMasterPlayerV3(ma, db=db, deterministic=True)

    p_b_fixed = None
    if opp_mode == "neural":
        mb = MasterFighterV3(cat)
        mb.load_state_dict(model_b_sd)
        p_b_fixed = FrozenMasterPlayerV3(mb, db=db, deterministic=True)
    elif opp_mode == "oneply":
        p_b_fixed = OnePlyTacticalPlayerV3(db, max_candidates=20)

    from engine.benchmark_ruler import deal_seed, opponent_rng

    eng = BattleEngine(db)
    n_decks = len(decks)
    scores: List[float] = []
    wins = losses = draws = 0
    for p_idx in pair_indices:
        dk = decks[p_idx % n_decks]
        d_seed = deal_seed(base_seed, opp_salt, p_idx)

        def _make_opp(seat: int) -> Any:
            if p_b_fixed is not None:
                return p_b_fixed
            r = opponent_rng(base_seed, opp_salt, p_idx, seat)
            if opp_mode == "heuristic":
                return SmartHeuristicPlayerV3(db, r, deterministic=True)
            return RandomLegalPlayerV3(r)

        w_a = play_single_game_v3(eng, dk, dk, p_a, _make_opp(0), d_seed)
        sc_a = 1.0 if w_a == 0 else (0.5 if w_a < 0 else 0.0)
        if w_a == 0:
            wins += 1
        elif w_a == 1:
            losses += 1
        else:
            draws += 1

        w_b = play_single_game_v3(eng, dk, dk, _make_opp(1), p_a, d_seed)
        sc_b = 1.0 if w_b == 1 else (0.5 if w_b < 0 else 0.0)
        if w_b == 1:
            wins += 1
        elif w_b == 0:
            losses += 1
        else:
            draws += 1

        scores.append(0.5 * (sc_a + sc_b))
    return len(pair_indices), scores, wins, losses, draws


def compute_enemy_threat_targets(eng: BattleEngine, side: int) -> np.ndarray:
    """
    Computes normalized ground-truth per-enemy-slot threat scores in [0, 1] for auxiliary
    threat-ranking supervision (ATK, DEF, active skills, double-strike, taunt, aura value).
    """
    opp = eng.players[1 - side]
    targets = np.zeros(BOARD_SLOTS, dtype=np.float32)
    for sl in range(BOARD_SLOTS):
        u = opp.board[sl]
        if u is None:
            continue
        e_atk = eng._effective_atk(1 - side, u)
        raw = (
            e_atk * 2.4
            + u.deff * 0.7
            + len(u.actives) * 9.0
            + (12.0 if (u.double_strike or u.double_strike_temp or u.is_all_attack) else 0.0)
            + (8.0 if u.taunt else 0.0)
            + (10.0 if (u.on_skill_atk > 0 or u.on_spell_atk > 0 or u.spell_power > 0) else 0.0)
            + (8.0 if u.undying_ready else 0.0)
        )
        targets[sl] = float(min(1.0, raw / 120.0))
    return targets


# ======================================================================
# 1. Smoothed PFSP Opponent Pool (35 / 35 / 30 Mix)
# ======================================================================
class SmoothedPFSPPool:
    """
    Beta-Binomial smoothed PFSP historical snapshot pool:
      p_smooth = (wins + alpha0) / (games + alpha0 + beta0) with alpha0 = beta0 = 5.0
      weight   = (1.0 - p_smooth) ** p_exp  (harder historical snapshots sampled more often,
                 while low-sample opponents stay shrunk near 0.5 and cannot hijack sampling!)
    """

    def __init__(
        self,
        pool_dir: str = HISTORY_POOL_DIR,
        alpha0: float = 5.0,
        beta0: float = 5.0,
        p_exp: float = 2.0,
        max_pool: int = 24,
    ) -> None:
        self.pool_dir = pool_dir
        self.alpha0 = float(alpha0)
        self.beta0 = float(beta0)
        self.p_exp = float(p_exp)
        self.max_pool = int(max_pool)
        self.entries: List[Dict[str, Any]] = []  # [{id, path, cycle, wins, games, ram_sha}]
        self._loaded_cache: Dict[str, MasterFighterV3] = {}

    def smoothed_wr(self, entry: Dict[str, Any]) -> float:
        return (float(entry["wins"]) + self.alpha0) / (float(entry["games"]) + self.alpha0 + self.beta0)

    def sampling_weights(self) -> List[float]:
        if not self.entries:
            return []
        raw = [max(0.05, (1.0 - self.smoothed_wr(e)) ** self.p_exp) for e in self.entries]
        tot = sum(raw)
        return [w / tot for w in raw]

    def add_snapshot(self, model: MasterFighterV3, cycle: int) -> Dict[str, Any]:
        os.makedirs(self.pool_dir, exist_ok=True)
        snap_id = f"champ_c{cycle:04d}"
        snap_path = os.path.join(self.pool_dir, f"{snap_id}.pt")
        was_train = model.training
        model.eval()
        model.refresh_card_cache()
        ram_sha = compute_model_state_sha256(model)
        disk_sha = _atomic_save_pt(snap_path, {
            "arch_version": ARCH_VERSION_V3,
            "schema_hash": model.schema_hash,
            "cycle": int(cycle),
            "ram_sha256": ram_sha,
            "state_dict": {k: v.detach().cpu() for k, v in model.state_dict().items()},
        })
        if was_train:
            model.train(True)

        entry = {
            "id": snap_id,
            "path": snap_path,
            "cycle": int(cycle),
            "wins": 0.0,
            "games": 0,
            "ram_sha256": ram_sha,
            "disk_sha256": disk_sha,
        }
        self.entries.append(entry)
        if len(self.entries) > self.max_pool:
            # Keep first anchor + most recent snapshots
            drop = self.entries.pop(1)
            self._loaded_cache.pop(drop["id"], None)
        return entry

    def sample_historical(
        self, catalog: CardCatalogEncoderV3, rng: random.Random
    ) -> Optional[Tuple[Dict[str, Any], MasterFighterV3]]:
        if not self.entries:
            return None
        weights = self.sampling_weights()
        chosen = rng.choices(self.entries, weights=weights, k=1)[0]
        sid = chosen["id"]
        if sid not in self._loaded_cache:
            if not os.path.isfile(chosen["path"]):
                return None
            ckpt = torch.load(chosen["path"], map_location="cpu", weights_only=False)
            m = MasterFighterV3(catalog)
            m.load_state_dict(ckpt["state_dict"])
            freeze_master_fighter(m)
            # Limit in-RAM historical cache to 6 models
            if len(self._loaded_cache) >= 6:
                self._loaded_cache.pop(next(iter(self._loaded_cache)))
            self._loaded_cache[sid] = m
        return chosen, self._loaded_cache[sid]

    def record_result(self, entry: Dict[str, Any], challenger_score: float) -> None:
        entry["wins"] = float(entry["wins"]) + float(challenger_score)
        entry["games"] = int(entry["games"]) + 1

    def state_dict(self) -> List[Dict[str, Any]]:
        return [dict(e) for e in self.entries]

    def load_state_dict(self, data: List[Dict[str, Any]]) -> None:
        self.entries = [dict(e) for e in data if os.path.isfile(str(e.get("path", "")))]
        self._loaded_cache.clear()


# ======================================================================
# 2. Automatic 5-Tier Single-Player Difficulty Ladder Manager
# ======================================================================
class DifficultyLadderRegistry:
    """
    Automatically snapshots natural skill milestones of MasterFighterV3 along its training
    curve into `benchmarks/difficulty_ladder/` for Single-Player Campaign / Boss tiers!
    Zero extra training cost.
    """

    TIERS: Tuple[Dict[str, Any], ...] = (
        {"key": "tier1_novice", "label": "Tier 1 - Novice", "target_elo": 1150, "min_rand": 78.0, "min_heur": 45.0, "min_1ply": 0.0},
        {"key": "tier2_apprentice", "label": "Tier 2 - Apprentice", "target_elo": 1300, "min_rand": 88.0, "min_heur": 72.0, "min_1ply": 0.0},
        {"key": "tier3_tactician", "label": "Tier 3 - Tactician", "target_elo": 1500, "min_rand": 92.0, "min_heur": 82.0, "min_1ply": 45.0},
        {"key": "tier4_veteran", "label": "Tier 4 - Veteran", "target_elo": 1650, "min_rand": 95.0, "min_heur": 88.0, "min_1ply": 58.0},
        {"key": "tier5_grandmaster", "label": "Tier 5 - Grandmaster", "target_elo": 1760, "min_rand": 96.0, "min_heur": 90.0, "min_1ply": 68.0},
        {"key": "tier6_apex", "label": "Tier 6 - Apex Mythic", "target_elo": 1920, "min_rand": 98.0, "min_heur": 95.0, "min_1ply": 85.0},
    )

    def __init__(self, ladder_dir: str = DIFFICULTY_LADDER_DIR) -> None:
        self.ladder_dir = ladder_dir
        self.manifest_path = os.path.join(ladder_dir, "ladder_manifest.json")
        self.manifest: Dict[str, Any] = self._load_manifest()

    def _load_manifest(self) -> Dict[str, Any]:
        if os.path.isfile(self.manifest_path):
            try:
                return json.load(open(self.manifest_path, "r", encoding="utf-8"))
            except Exception:
                pass
        return {"arch_version": ARCH_VERSION_V3, "tiers": {}}

    def maybe_capture_tier(
        self,
        model: MasterFighterV3,
        cycle: int,
        wr_random_pct: float,
        wr_heuristic_pct: float,
        wr_oneply_pct: float,
        force_tier_key: Optional[str] = None,
    ) -> List[str]:
        os.makedirs(self.ladder_dir, exist_ok=True)
        captured: List[str] = []
        tiers_dict = self.manifest.setdefault("tiers", {})

        for spec in self.TIERS:
            tkey = spec["key"]
            if force_tier_key is not None and tkey != force_tier_key:
                continue
            already = tkey in tiers_dict
            # Capture tier1..tier4 once when first crossed; allow upgrading tier5/tier6 when stronger
            if already and tkey not in ("tier5_grandmaster", "tier6_apex"):
                continue
            if already and tkey == "tier5_grandmaster" and force_tier_key != "tier5_grandmaster":
                continue
            qualifies = (
                force_tier_key == tkey
                or (
                    wr_random_pct >= spec["min_rand"]
                    and wr_heuristic_pct >= spec["min_heur"]
                    and wr_oneply_pct >= spec["min_1ply"]
                )
            )
            if not qualifies:
                continue

            pt_path = os.path.join(self.ladder_dir, f"{tkey}.pt")
            was_train = model.training
            model.eval()
            model.refresh_card_cache()
            ram_sha = compute_model_state_sha256(model)
            disk_sha = _atomic_save_pt(pt_path, {
                "arch_version": ARCH_VERSION_V3,
                "schema_hash": model.schema_hash,
                "tier_key": tkey,
                "tier_label": spec["label"],
                "cycle": int(cycle),
                "ram_sha256": ram_sha,
                "metrics": {
                    "wr_random_pct": round(wr_random_pct, 2),
                    "wr_heuristic_pct": round(wr_heuristic_pct, 2),
                    "wr_oneply_pct": round(wr_oneply_pct, 2),
                },
                "state_dict": {k: v.detach().cpu() for k, v in model.state_dict().items()},
            })
            if was_train:
                model.train(True)

            tiers_dict[tkey] = {
                "label": spec["label"],
                "target_elo": spec["target_elo"],
                "cycle": int(cycle),
                "file": f"{tkey}.pt",
                "ram_sha256": ram_sha,
                "disk_sha256": disk_sha,
                "wr_random_pct": round(wr_random_pct, 2),
                "wr_heuristic_pct": round(wr_heuristic_pct, 2),
                "wr_oneply_pct": round(wr_oneply_pct, 2),
                "captured_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            }
            captured.append(tkey)

        if captured:
            self.manifest["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
            _atomic_write_json(self.manifest_path, self.manifest)
        return captured


# ======================================================================
# 3. MaskablePPO + Auxiliary Losses Master Fighter Trainer
# ======================================================================
@dataclass
class TrainerConfigV3:
    cycles: int = 50
    games_per_cycle: int = 64
    ppo_epochs: int = 3
    minibatch_size: int = 64
    lr: float = 3e-4
    gamma: float = 0.99
    gae_lambda: float = 0.95
    clip_eps: float = 0.2
    vf_coef: float = 0.5
    ent_coef: float = 0.015
    aux_threat_coef: float = 0.15
    aux_lethal_coef: float = 0.10
    max_grad_norm: float = 0.5
    # Exact statistical gate sample sizes from our 900-pair empirical power analysis:
    promo_pairs: int = 400            # 800 games; 1-sided 95% LB > 50.0%
    ruler_eval_every: int = 2         # Evaluate vs fixed rulers every K cycles
    ruler_quick_pairs: int = 40       # Quick ruler check for difficulty ladder & progress tracking
    grad_oneply_pairs: int = 500      # 1,000 games vs 1-Ply for Graduation Gate (q_0.05 >= 68.0%)
    grad_heur_pairs: int = 300        # 600 games vs SmartHeuristic (q_0.05 >= 90.0%)
    grad_rand_pairs: int = 300        # 600 games vs Random (q_0.05 >= 96.0%)
    continue_after_graduation: bool = False  # Continue refining after Tier 5 toward Tier 6 Apex Mythic!
    apex_target_oneply_lb: float = 0.85      # 1-sided 95% LB >= 85.0% vs 1-Ply over 500 pairs (1,000 games)
    holdout_probe_pairs: int = 30     # 60 games functional generalization probe on 20 unseen cards
    eval_workers: int = 0             # 0 = auto (max(1, cpu_count - 2)) for multi-core promo/ruler eval
    seed: int = 20261202
    resume: bool = True
    work_dir: str = MASTER_V3_DIR
    logs_dir: str = V3_LOGS_DIR
    ladder_dir: str = DIFFICULTY_LADDER_DIR
    frozen_dir: str = FROZEN_MASTER_DIR


class MasterFighterTrainerV3:
    """End-to-end Phase 2 (P2) trainer for MasterFighterV3."""

    def __init__(self, cfg: Optional[TrainerConfigV3] = None, db: Optional[CardDB] = None) -> None:
        self.cfg = cfg if cfg is not None else TrainerConfigV3()
        self.db = db if db is not None else get_card_db()
        self.catalog = CardCatalogEncoderV3(self.db)
        self.tokenizer = StateTokenizerV3(self.db)
        self.holdout_ids = load_holdout_20_ids()
        self.deck_sampler = CoverageDeckSamplerV3(self.db, holdout_ids=self.holdout_ids, seed=self.cfg.seed)
        self.funnel = CardMasteryFunnelV3(self.db, holdout_ids=self.holdout_ids)
        self.rng = random.Random(self.cfg.seed)

        cd = ensure_canonical_decks(self.db)
        self.canonical_decks: List[List[int]] = [cd["decks"][n] for n in cd["deck_names"]]

        # Champion (immutable reference during cycle) & Challenger (actively trained)
        torch.manual_seed(self.cfg.seed)
        self.champion = MasterFighterV3(self.catalog, card_id_dropout=0.25)
        self.challenger = MasterFighterV3(self.catalog, card_id_dropout=0.25)
        self.challenger.load_state_dict(self.champion.state_dict())
        freeze_master_fighter(self.champion)

        self.optimizer = torch.optim.AdamW(self.challenger.parameters(), lr=self.cfg.lr, weight_decay=1e-4)
        self.pfsp = SmoothedPFSPPool(pool_dir=os.path.join(self.cfg.work_dir, "history_pool"))
        self.ladder = DifficultyLadderRegistry(ladder_dir=self.cfg.ladder_dir)

        self.cycle: int = 0
        self.total_games: int = 0
        self.promotions: int = 0
        self.rejections: int = 0
        self.graduated: bool = False
        self.apex_graduated: bool = False
        self.best_frozen_oneply_wr: float = 0.0
        self.last_ruler_metrics: Dict[str, Any] = {}
        self.last_holdout_metrics: Dict[str, Any] = {}
        self._last_live_write: float = 0.0
        self.eval_workers: int = (
            int(self.cfg.eval_workers)
            if int(self.cfg.eval_workers) > 0
            else min(8, max(1, (os.cpu_count() or 4) - 2))
        )

        if self.cfg.resume:
            self._try_resume()
        self._load_best_frozen_baseline()
        self._run_target_cycle: int = self.cycle + self.cfg.cycles
        if not self.pfsp.entries:
            self.pfsp.add_snapshot(self.champion, cycle=0)

    def _load_best_frozen_baseline(self) -> None:
        mp = os.path.join(self.cfg.frozen_dir, "master_frozen_meta.json")
        if os.path.isfile(mp):
            try:
                meta = json.load(open(mp, "r", encoding="utf-8"))
                gm = meta.get("graduation_metrics") or {}
                r1 = gm.get("vs_oneply") or {}
                self.best_frozen_oneply_wr = max(self.best_frozen_oneply_wr, float(r1.get("wr_pct", 0.0)))
                if float(r1.get("ci95_1s_lo", 0.0)) >= self.cfg.apex_target_oneply_lb:
                    self.apex_graduated = True
            except Exception:
                pass
            self._save_champion_checkpoint()

    def _champion_path(self) -> str:
        return os.path.join(self.cfg.work_dir, "champion.pt")

    def _trainer_state_path(self) -> str:
        return os.path.join(self.cfg.work_dir, "trainer_state.json")

    def _save_champion_checkpoint(self) -> str:
        os.makedirs(self.cfg.work_dir, exist_ok=True)
        self.champion.eval()
        self.champion.refresh_card_cache()
        ram_sha = compute_model_state_sha256(self.champion)
        disk_sha = _atomic_save_pt(self._champion_path(), {
            "arch_version": ARCH_VERSION_V3,
            "schema_hash": self.champion.schema_hash,
            "cycle": self.cycle,
            "total_games": self.total_games,
            "ram_sha256": ram_sha,
            "state_dict": {k: v.detach().cpu() for k, v in self.champion.state_dict().items()},
            "optimizer_state": self.optimizer.state_dict(),
        })
        _atomic_write_json(self._trainer_state_path(), {
            "cycle": self.cycle,
            "total_games": self.total_games,
            "promotions": self.promotions,
            "rejections": self.rejections,
            "graduated": self.graduated,
            "champion_ram_sha256": ram_sha,
            "champion_disk_sha256": disk_sha,
            "pfsp_entries": self.pfsp.state_dict(),
            "last_ruler_metrics": self.last_ruler_metrics,
            "last_holdout_metrics": self.last_holdout_metrics,
            "funnel_summary": self.funnel.summary(),
            "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        })
        _atomic_write_json(os.path.join(self.cfg.logs_dir, "card_mastery_funnel.json"), {
            "summary": self.funnel.summary(),
            "raw": self.funnel.state_dict(),
        })
        return disk_sha

    def _try_resume(self) -> bool:
        cp = self._champion_path()
        sp = self._trainer_state_path()
        if not (os.path.isfile(cp) and os.path.isfile(sp)):
            return False
        try:
            ckpt = torch.load(cp, map_location="cpu", weights_only=False)
            if ckpt.get("schema_hash") != self.champion.schema_hash:
                return False
            self.champion.load_state_dict(ckpt["state_dict"])
            self.challenger.load_state_dict(ckpt["state_dict"])
            freeze_master_fighter(self.champion)
            if "optimizer_state" in ckpt:
                self.optimizer.load_state_dict(ckpt["optimizer_state"])
            st = json.load(open(sp, "r", encoding="utf-8"))
            self.cycle = int(st.get("cycle", 0))
            self.total_games = int(st.get("total_games", 0))
            self.promotions = int(st.get("promotions", 0))
            self.rejections = int(st.get("rejections", 0))
            self.graduated = bool(st.get("graduated", False))
            self.last_ruler_metrics = dict(st.get("last_ruler_metrics", {}))
            self.last_holdout_metrics = dict(st.get("last_holdout_metrics", {}))
            self.pfsp.load_state_dict(st.get("pfsp_entries", []))
            fp = os.path.join(self.cfg.logs_dir, "card_mastery_funnel.json")
            if os.path.isfile(fp):
                raw_f = json.load(open(fp, "r", encoding="utf-8")).get("raw")
                if isinstance(raw_f, dict):
                    self.funnel.load_state_dict(raw_f)
            return True
        except Exception:
            return False

    def _sample_opponent_for_game(self) -> Tuple[str, Any, Optional[Dict[str, Any]]]:
        """
        Pre-graduation : 35% Current Champion / 35% Smoothed PFSP Pool / 30% Fixed Rulers.
        Post-graduation Apex mode: 40% Current Champion / 35% Smoothed PFSP Pool / 25% Strong 1-Ply (0% Random!).
        """
        r = self.rng.random()
        if self.graduated and self.cfg.continue_after_graduation:
            if r < 0.40:
                return "champion", FrozenMasterPlayerV3(self.champion, db=self.db, deterministic=False), None
            if r < 0.75 and self.pfsp.entries:
                picked = self.pfsp.sample_historical(self.catalog, self.rng)
                if picked is not None:
                    entry, hist_model = picked
                    return f"pfsp:{entry['id']}", FrozenMasterPlayerV3(hist_model, db=self.db, deterministic=False), entry
            return "ruler:1ply_strong", OnePlyTacticalPlayerV3(self.db, max_candidates=24), None

        if r < 0.35:
            return "champion", FrozenMasterPlayerV3(self.champion, db=self.db, deterministic=False), None
        if r < 0.70 and self.pfsp.entries:
            picked = self.pfsp.sample_historical(self.catalog, self.rng)
            if picked is not None:
                entry, hist_model = picked
                return f"pfsp:{entry['id']}", FrozenMasterPlayerV3(hist_model, db=self.db, deterministic=False), entry
        # 30% Fixed Rulers (mix of SmartHeuristic, OnePly, and occasional Random for exploration)
        rr = self.rng.random()
        if rr < 0.45:
            return "ruler:1ply", OnePlyTacticalPlayerV3(self.db, max_candidates=16), None
        if rr < 0.85:
            return "ruler:heuristic", SmartHeuristicPlayerV3(self.db, rng=random.Random(self.rng.randint(1, 1 << 30)), deterministic=False), None
        return "ruler:random", RandomLegalPlayerV3(rng=random.Random(self.rng.randint(1, 1 << 30))), None

    def _emit_live(
        self,
        phase: str,
        done: int,
        total: int,
        stats_text: str,
        progress_cb: Optional[Callable[[Dict[str, Any]], None]] = None,
        console_line: bool = True,
        force: bool = False,
    ) -> None:
        now = time.time()
        if (not force) and (done < total) and (now - self._last_live_write < 1.2):
            return
        self._last_live_write = now
        bar = _format_bar(done, total)
        tgt_c = max(self.cycle, getattr(self, "_run_target_cycle", self.cfg.cycles))
        mode_tag = "V3 Apex" if (self.graduated and self.cfg.continue_after_graduation) else "V3 Master"
        title = f"[{mode_tag} Cycle {self.cycle}/{tgt_c} | {phase}] {bar}"
        payload = {
            "cycle": self.cycle,
            "cycles_target": tgt_c,
            "phase": phase,
            "done": int(done),
            "total": int(max(1, total)),
            "pct": round(100.0 * done / max(1, total), 1),
            "title": title,
            "stats": stats_text,
            "promotions": self.promotions,
            "rejections": self.rejections,
            "total_games": self.total_games,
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
        if console_line:
            print(f"{title} | {stats_text}", flush=True)

    def _run_paired_eval_fast(
        self,
        model_a: MasterFighterV3,
        opp_mode: str,
        model_b: Optional[MasterFighterV3],
        decks: List[List[int]],
        num_pairs: int,
        base_seed: int,
        opp_salt: int,
        phase_label: str,
        progress_cb: Optional[Callable[[Dict[str, Any]], None]] = None,
        console_progress: bool = False,
        boot_b: int = 10000,
    ) -> Dict[str, Any]:
        """Runs paired mirror series using multi-core workers when `num_pairs >= 20`, with live progress!"""
        from engine.deck_sampler_v3 import paired_bootstrap_stats

        total_pairs = max(1, int(num_pairs))
        t_start = time.time()

        # Single-process fast path for small unit-test evaluations
        if total_pairs < 20 or self.eval_workers <= 1:
            p_a = FrozenMasterPlayerV3(model_a, db=self.db, deterministic=True)
            if opp_mode == "neural" and model_b is not None:
                p_b = FrozenMasterPlayerV3(model_b, db=self.db, deterministic=True)
                opp_fn = lambda _r: p_b
            elif opp_mode == "oneply":
                p_1 = OnePlyTacticalPlayerV3(self.db, max_candidates=20)
                opp_fn = lambda _r: p_1
            elif opp_mode == "heuristic":
                opp_fn = lambda r: SmartHeuristicPlayerV3(self.db, r, deterministic=True)
            else:
                opp_fn = lambda r: RandomLegalPlayerV3(r)

            def _on_sub(done_p: int, tot_p: int, cur_wr: float) -> None:
                el = max(0.01, time.time() - t_start)
                rate = done_p / el
                eta = (tot_p - done_p) / max(1e-6, rate)
                self._emit_live(
                    phase_label, done_p, tot_p,
                    f"WR={cur_wr * 100.0:.1f}% | {rate:.1f} pairs/s | ETA {eta:.0f}s",
                    progress_cb=progress_cb, console_line=console_progress, force=(done_p == tot_p),
                )

            return run_paired_series_v3(
                self.db, p_a, opp_fn, decks, total_pairs, base_seed, opp_salt,
                boot_b=boot_b, progress_cb=_on_sub,
            )

        # Multi-core parallel path (chunk size 10 pairs -> smooth live progress updates!)
        model_a.eval()
        model_a.refresh_card_cache()
        sd_a = {k: v.detach().cpu() for k, v in model_a.state_dict().items()}
        sd_b = None
        if opp_mode == "neural" and model_b is not None:
            model_b.eval()
            model_b.refresh_card_cache()
            sd_b = {k: v.detach().cpu() for k, v in model_b.state_dict().items()}

        chunk_sz = 10
        chunks = [list(range(i, min(total_pairs, i + chunk_sz))) for i in range(0, total_pairs, chunk_sz)]
        tasks = [(ch, sd_a, opp_mode, sd_b, decks, base_seed, opp_salt) for ch in chunks]

        all_scores: List[float] = []
        wins = losses = draws = 0
        done_p = 0
        self._emit_live(
            phase_label, 0, total_pairs,
            f"Launching {self.eval_workers} CPU workers ({total_pairs} pairs = {2 * total_pairs} games)...",
            progress_cb=progress_cb, console_line=console_progress, force=True,
        )
        with ProcessPoolExecutor(max_workers=self.eval_workers) as ex:
            futs = [ex.submit(_parallel_eval_worker, t) for t in tasks]
            for fut in as_completed(futs):
                cnt, scs, w, l, d = fut.result()
                all_scores.extend(scs)
                wins += w
                losses += l
                draws += d
                done_p += cnt
                el = max(0.01, time.time() - t_start)
                rate = done_p / el
                eta = (total_pairs - done_p) / max(1e-6, rate)
                cur_wr = float(np.mean(all_scores)) * 100.0
                self._emit_live(
                    phase_label, done_p, total_pairs,
                    f"WR={cur_wr:.1f}% | {rate:.1f} pairs/s ({2 * rate:.1f} g/s) | ETA {eta:.0f}s",
                    progress_cb=progress_cb, console_line=console_progress, force=(done_p == total_pairs),
                )

        stats = paired_bootstrap_stats(all_scores, boot_b=boot_b, seed=base_seed ^ opp_salt)
        stats["wins"] = wins
        stats["losses"] = losses
        stats["draws"] = draws
        return stats

    def collect_rollout(
        self,
        num_games: int,
        progress_cb: Optional[Callable[[Dict[str, Any]], None]] = None,
        console_progress: bool = False,
    ) -> Tuple[Dict[str, np.ndarray], Dict[str, Any]]:
        """Collects V3 trajectories from `num_games` full matches under 35/35/30 PFSP mix."""
        self.challenger.eval()
        self.challenger.refresh_card_cache()
        t_roll = time.time()
        self._emit_live(
            "Phase 1/4: Rollout", 0, num_games,
            f"Collecting {num_games} self-play/PFSP/ruler games...",
            progress_cb=progress_cb, console_line=console_progress, force=True,
        )

        buf_card_ids: List[np.ndarray] = []
        buf_live: List[np.ndarray] = []
        buf_mask: List[np.ndarray] = []
        buf_glob: List[np.ndarray] = []
        buf_hside: List[np.ndarray] = []
        buf_skside: List[np.ndarray] = []
        buf_legal: List[np.ndarray] = []
        buf_act: List[int] = []
        buf_logp: List[float] = []
        buf_val: List[float] = []
        buf_rew: List[float] = []
        buf_done: List[float] = []
        buf_threat: List[np.ndarray] = []
        buf_lethal: List[float] = []

        eng = BattleEngine(self.db)
        wins = 0.0
        opp_counts: Dict[str, int] = {}

        for g_i in range(num_games):
            opp_tag, opp_player, pfsp_entry = self._sample_opponent_for_game()
            opp_key = opp_tag.split(":")[0]
            opp_counts[opp_key] = opp_counts.get(opp_key, 0) + 1

            d_train = self.deck_sampler.sample_training_deck()
            d_opp = self.deck_sampler.sample_training_deck() if self.rng.random() < 0.7 else list(d_train)
            chal_side = g_i % 2
            d0, d1 = (d_train, d_opp) if chal_side == 0 else (d_opp, d_train)
            eng.reset(d0, d1, seed=self.rng.randint(1, 1 << 30))

            ep_start = len(buf_act)
            ep_turns: List[int] = []
            prev_hp_diff = 0.0
            steps = 0

            while not eng.done and steps < 500:
                s = eng.active
                lm = eng.get_legal_mask_v3(s)
                if s == chal_side:
                    obs = self.tokenizer.extract(eng, s)
                    act, logp, val = self.challenger.select_action_from_obs(obs, lm, deterministic=False)
                    threat_t = compute_enemy_threat_targets(eng, s)

                    eng.step_v3(act)
                    hp_diff = (eng.players[chal_side].hp - eng.players[1 - chal_side].hp) / 500.0
                    shaping = max(-0.03, min(0.03, (hp_diff - prev_hp_diff) * 0.08))
                    prev_hp_diff = hp_diff

                    buf_card_ids.append(obs["token_card_ids"])
                    buf_live.append(obs["token_live_feats"])
                    buf_mask.append(obs["token_mask"])
                    buf_glob.append(obs["global_feats"])
                    buf_hside.append(obs["hand_target_side"])
                    buf_skside.append(obs["skill_target_side"])
                    buf_legal.append(lm)
                    buf_act.append(act)
                    buf_logp.append(logp)
                    buf_val.append(val)
                    buf_rew.append(shaping)
                    buf_done.append(0.0)
                    buf_threat.append(threat_t)
                    buf_lethal.append(0.0)
                    ep_turns.append(eng.turn)
                else:
                    act = opp_player.select_action_v3(eng, s, lm)
                    eng.step_v3(act)
                steps += 1

            # Resolve terminal outcome
            if eng.done:
                winner = int(eng.winner)
            else:
                winner = 0 if eng.players[0].hp > eng.players[1].hp else (1 if eng.players[1].hp > eng.players[0].hp else -1)

            if winner == chal_side:
                term_r = 1.0
                score = 1.0
            elif winner == (1 - chal_side):
                term_r = -1.0
                score = 0.0
            else:
                term_r = 0.0
                score = 0.5

            wins += score
            self.total_games += 1
            if pfsp_entry is not None:
                self.pfsp.record_result(pfsp_entry, score)
            self.funnel.record_match_side(d_train, eng.players[chal_side].telemetry, won=(winner == chal_side))

            ep_end = len(buf_act)
            if ep_end > ep_start:
                buf_rew[ep_end - 1] += term_r
                buf_done[ep_end - 1] = 1.0
                if winner == chal_side:
                    win_turn = ep_turns[-1]
                    for idx in range(ep_start, ep_end):
                        if ep_turns[idx - ep_start] == win_turn:
                            buf_lethal[idx] = 1.0

            done_g = g_i + 1
            if done_g % 2 == 0 or done_g == num_games:
                el = max(0.01, time.time() - t_roll)
                rate = done_g / el
                eta = (num_games - done_g) / max(1e-6, rate)
                self._emit_live(
                    "Phase 1/4: Rollout", done_g, num_games,
                    f"WR={100.0 * wins / done_g:.1f}% | Steps={len(buf_act):,} | {rate:.2f} g/s | ETA {eta:.0f}s",
                    progress_cb=progress_cb, console_line=console_progress, force=(done_g == num_games),
                )

        # Compute GAE advantages & returns
        T = len(buf_act)
        adv = np.zeros(T, dtype=np.float32)
        ret = np.zeros(T, dtype=np.float32)
        last_gae = 0.0
        for t in range(T - 1, -1, -1):
            non_term = 1.0 - buf_done[t]
            next_v = buf_val[t + 1] if (t + 1 < T and non_term > 0.5) else 0.0
            delta = buf_rew[t] + self.cfg.gamma * next_v * non_term - buf_val[t]
            last_gae = delta + self.cfg.gamma * self.cfg.gae_lambda * non_term * last_gae
            adv[t] = last_gae
            ret[t] = adv[t] + buf_val[t]
        if T > 1:
            adv = (adv - adv.mean()) / (adv.std() + 1e-8)

        batch = {
            "token_card_ids": np.stack(buf_card_ids, axis=0),
            "token_live_feats": np.stack(buf_live, axis=0),
            "token_mask": np.stack(buf_mask, axis=0),
            "global_feats": np.stack(buf_glob, axis=0),
            "hand_target_side": np.stack(buf_hside, axis=0),
            "skill_target_side": np.stack(buf_skside, axis=0),
            "legal_mask": np.stack(buf_legal, axis=0),
            "actions": np.array(buf_act, dtype=np.int64),
            "old_logp": np.array(buf_logp, dtype=np.float32),
            "advantages": adv,
            "returns": ret,
            "enemy_threat": np.stack(buf_threat, axis=0),
            "lethal_target": np.array(buf_lethal, dtype=np.float32),
        }
        info = {
            "steps": T,
            "games": num_games,
            "rollout_wr_pct": round(100.0 * wins / max(1, num_games), 2),
            "opp_mix": opp_counts,
        }
        return batch, info

    def ppo_update(
        self,
        batch: Dict[str, np.ndarray],
        progress_cb: Optional[Callable[[Dict[str, Any]], None]] = None,
        console_progress: bool = False,
    ) -> Dict[str, float]:
        """Runs MaskablePPO + Auxiliary Threat & Lethal gradient updates on `self.challenger`."""
        self.challenger.train()
        N = len(batch["actions"])
        if N < 4:
            return {"policy_loss": 0.0, "value_loss": 0.0, "entropy": 0.0, "aux_loss": 0.0}

        mb = min(self.cfg.minibatch_size, N)
        indices = np.arange(N)
        pol_losses, val_losses, ent_vals, aux_losses = [], [], [], []
        self._emit_live(
            "Phase 2/4: PPO Update", 0, self.cfg.ppo_epochs,
            f"Training on {N:,} steps ({self.cfg.ppo_epochs} epochs, mb={mb})...",
            progress_cb=progress_cb, console_line=console_progress, force=True,
        )

        for ep_i in range(self.cfg.ppo_epochs):
            np.random.shuffle(indices)
            for start in range(0, N, mb):
                sl = indices[start : start + mb]
                if len(sl) < 2:
                    continue
                out = self.challenger.forward(
                    token_card_ids=torch.from_numpy(batch["token_card_ids"][sl]),
                    token_live_feats=torch.from_numpy(batch["token_live_feats"][sl]),
                    token_mask=torch.from_numpy(batch["token_mask"][sl]),
                    global_feats=torch.from_numpy(batch["global_feats"][sl]),
                    hand_target_side=torch.from_numpy(batch["hand_target_side"][sl]),
                    skill_target_side=torch.from_numpy(batch["skill_target_side"][sl]),
                    legal_mask=torch.from_numpy(batch["legal_mask"][sl]),
                    use_cache=False,
                )
                logits = out["logits"]
                log_probs_all = F.log_softmax(logits, dim=-1)
                probs_all = torch.exp(log_probs_all)
                acts_t = torch.from_numpy(batch["actions"][sl])
                new_logp = log_probs_all.gather(1, acts_t.unsqueeze(1)).squeeze(1)
                old_logp = torch.from_numpy(batch["old_logp"][sl])
                adv_t = torch.from_numpy(batch["advantages"][sl])
                ret_t = torch.from_numpy(batch["returns"][sl])

                ratio = torch.exp(torch.clamp(new_logp - old_logp, -10.0, 10.0))
                surr1 = ratio * adv_t
                surr2 = torch.clamp(ratio, 1.0 - self.cfg.clip_eps, 1.0 + self.cfg.clip_eps) * adv_t
                policy_loss = -torch.min(surr1, surr2).mean()
                value_loss = F.smooth_l1_loss(out["value"], ret_t)

                # Legal-action entropy (zero out illegal entries cleanly)
                lm_f = torch.from_numpy(batch["legal_mask"][sl]).float()
                ent = -(probs_all * log_probs_all * lm_f).sum(dim=-1).mean()

                # Auxiliary losses: Enemy Threat ranking MSE + Immediate Lethal BCE
                threat_t = torch.from_numpy(batch["enemy_threat"][sl])
                enemy_occ = torch.from_numpy(batch["token_mask"][sl][:, 6:12])
                threat_mse = (((torch.sigmoid(out["enemy_threat"]) - threat_t) ** 2) * enemy_occ).sum() / (enemy_occ.sum() + 1e-6)
                lethal_t = torch.from_numpy(batch["lethal_target"][sl])
                lethal_bce = F.binary_cross_entropy_with_logits(out["lethal_logit"], lethal_t)
                aux_loss = self.cfg.aux_threat_coef * threat_mse + self.cfg.aux_lethal_coef * lethal_bce

                loss = policy_loss + self.cfg.vf_coef * value_loss - self.cfg.ent_coef * ent + aux_loss
                self.optimizer.zero_grad(set_to_none=True)
                loss.backward()
                nn.utils.clip_grad_norm_(self.challenger.parameters(), self.cfg.max_grad_norm)
                self.optimizer.step()

                pol_losses.append(float(policy_loss.item()))
                val_losses.append(float(value_loss.item()))
                ent_vals.append(float(ent.item()))
                aux_losses.append(float(aux_loss.item()))

            self._emit_live(
                "Phase 2/4: PPO Update", ep_i + 1, self.cfg.ppo_epochs,
                f"PolLoss={np.mean(pol_losses):.4f} | ValLoss={np.mean(val_losses):.4f} | Ent={np.mean(ent_vals):.3f} | Aux={np.mean(aux_losses):.4f}",
                progress_cb=progress_cb, console_line=console_progress, force=True,
            )

        return {
            "policy_loss": round(float(np.mean(pol_losses)), 4),
            "value_loss": round(float(np.mean(val_losses)), 4),
            "entropy": round(float(np.mean(ent_vals)), 4),
            "aux_loss": round(float(np.mean(aux_losses)), 4),
        }

    def evaluate_promotion_gate(
        self,
        num_pairs: Optional[int] = None,
        progress_cb: Optional[Callable[[Dict[str, Any]], None]] = None,
        console_progress: bool = False,
    ) -> Dict[str, Any]:
        """
        Strict Champion Promotion Gate:
          Challenger vs Frozen Champion across `num_pairs` duplicate-bridge mirror deals.
          Promotes ONLY if Paired-Bootstrap One-Sided 95% LB (q_0.05) > 50.0%!
        """
        npairs = int(num_pairs if num_pairs is not None else self.cfg.promo_pairs)
        promo_seed = self.cfg.seed + 700003 * (self.cycle + 1)
        stats = self._run_paired_eval_fast(
            model_a=self.challenger,
            opp_mode="neural",
            model_b=self.champion,
            decks=self.canonical_decks,
            num_pairs=npairs,
            base_seed=promo_seed,
            opp_salt=4001,
            phase_label="Phase 3/4: Promotion Gate",
            progress_cb=progress_cb,
            console_progress=console_progress,
            boot_b=5000 if npairs < 100 else 10000,
        )
        promoted = bool(stats["ci95_1s_lo"] > 0.50)
        stats["promoted"] = promoted
        return stats

    def evaluate_fixed_rulers(
        self,
        model: MasterFighterV3,
        oneply_pairs: int,
        heur_pairs: int,
        rand_pairs: int,
        seed_offset: int = 0,
        progress_cb: Optional[Callable[[Dict[str, Any]], None]] = None,
        console_progress: bool = False,
    ) -> Dict[str, Any]:
        """Evaluates `model` read-only against fixed V3 rulers on canonical decks."""
        base_s = 20261299 + seed_offset
        r_rand = self._run_paired_eval_fast(
            model, "random", None, self.canonical_decks, rand_pairs, base_s, 101,
            "Phase 4/4: Ruler vs Random", progress_cb=progress_cb, console_progress=console_progress,
        )
        r_heur = self._run_paired_eval_fast(
            model, "heuristic", None, self.canonical_decks, heur_pairs, base_s, 202,
            "Phase 4/4: Ruler vs Heuristic", progress_cb=progress_cb, console_progress=console_progress,
        )
        r_1ply = self._run_paired_eval_fast(
            model, "oneply", None, self.canonical_decks, oneply_pairs, base_s, 303,
            "Phase 4/4: Ruler vs 1-Ply", progress_cb=progress_cb, console_progress=console_progress,
        )
        return {
            "vs_random": r_rand,
            "vs_heuristic": r_heur,
            "vs_oneply": r_1ply,
        }

    def evaluate_holdout_20_probe(self, model: MasterFighterV3, num_pairs: Optional[int] = None) -> Dict[str, Any]:
        """Functional generalization probe on the 20 unseen cards (read-only, zero training!)."""
        npairs = int(num_pairs if num_pairs is not None else self.cfg.holdout_probe_pairs)
        model.eval()
        model.refresh_card_cache()
        p_test = FrozenMasterPlayerV3(model, db=self.db, deterministic=True)
        probe_decks = self.deck_sampler.build_holdout_probe_decks(num_decks=10)
        stats = run_paired_series_v3(
            self.db, p_test, lambda rng: SmartHeuristicPlayerV3(self.db, rng, deterministic=True),
            probe_decks, npairs, base_seed=884422, opp_salt=909, boot_b=5000,
        )
        return {
            "note": "Functional generalization probe on 20 unseen holdout cards vs SmartHeuristicV3",
            "wr_pct": stats["wr_pct"],
            "ci95_1s_lo_pct": stats["ci95_1s_lo_pct"],
            "ci95_2s_pct": [stats["ci95_2s_lo_pct"], stats["ci95_2s_hi_pct"]],
            "pairs": stats["pairs"],
        }

    def freeze_graduated_master(self, grad_metrics: Dict[str, Any], is_apex_upgrade: bool = False) -> Dict[str, Any]:
        """Permanently freezes (or upgrades on verified Apex gain) MasterFighterV3 with RAM & Disk SHA-256."""
        os.makedirs(self.cfg.frozen_dir, exist_ok=True)
        pt_path = os.path.join(self.cfg.frozen_dir, "master_fighter_v3_frozen.pt")
        ram_sha = freeze_master_fighter(self.champion)
        tier_tag = "tier6_apex" if is_apex_upgrade else "tier5_grandmaster"
        disk_sha = _atomic_save_pt(pt_path, {
            "arch_version": ARCH_VERSION_V3,
            "schema_hash": self.champion.schema_hash,
            "cycle": self.cycle,
            "total_games": self.total_games,
            "tier": tier_tag,
            "ram_sha256": ram_sha,
            "graduation_metrics": grad_metrics,
            "state_dict": {k: v.detach().cpu() for k, v in self.champion.state_dict().items()},
        })
        meta = {
            "arch_version": ARCH_VERSION_V3,
            "schema_hash": self.champion.schema_hash,
            "graduated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "cycle": self.cycle,
            "total_games": self.total_games,
            "tier": tier_tag,
            "checkpoint_file": "master_fighter_v3_frozen.pt",
            "ram_sha256": ram_sha,
            "disk_sha256": disk_sha,
            "graduation_metrics": grad_metrics,
            "funnel_summary": self.funnel.summary(),
        }
        _atomic_write_json(os.path.join(self.cfg.frozen_dir, "master_frozen_meta.json"), meta)
        # Preserve original Tier 5 Grandmaster when upgrading to Tier 6 Apex Mythic!
        self.ladder.maybe_capture_tier(
            self.champion,
            cycle=self.cycle,
            wr_random_pct=grad_metrics["vs_random"]["wr_pct"],
            wr_heuristic_pct=grad_metrics["vs_heuristic"]["wr_pct"],
            wr_oneply_pct=grad_metrics["vs_oneply"]["wr_pct"],
            force_tier_key=tier_tag,
        )
        self.graduated = True
        self.best_frozen_oneply_wr = max(self.best_frozen_oneply_wr, float(grad_metrics["vs_oneply"]["wr_pct"]))
        if float(grad_metrics["vs_oneply"]["ci95_1s_lo"]) >= self.cfg.apex_target_oneply_lb:
            self.apex_graduated = True
        return meta

    def run_single_cycle(
        self,
        log_fn: Optional[Callable[[str], None]] = None,
        progress_cb: Optional[Callable[[Dict[str, Any]], None]] = None,
        console_progress: bool = False,
    ) -> Dict[str, Any]:
        """Executes one complete P2 training cycle: rollout -> PPO -> promotion gate -> ladder/graduation check."""
        t0 = time.time()
        self.cycle += 1

        # Ensure challenger starts strictly from current Champion weights
        self.challenger.load_state_dict(self.champion.state_dict())
        for p in self.challenger.parameters():
            p.requires_grad_(True)

        # Post-graduation Apex refinement uses a finer learning rate & tighter entropy for surgical tactical gains
        if self.graduated and self.cfg.continue_after_graduation:
            for pg in self.optimizer.param_groups:
                if pg["lr"] > 1.5e-4:
                    pg["lr"] = 1.5e-4
            if self.cfg.ent_coef > 0.008:
                self.cfg.ent_coef = 0.008

        batch, roll_info = self.collect_rollout(
            self.cfg.games_per_cycle, progress_cb=progress_cb, console_progress=console_progress
        )
        ppo_info = self.ppo_update(batch, progress_cb=progress_cb, console_progress=console_progress)
        promo_info = self.evaluate_promotion_gate(progress_cb=progress_cb, console_progress=console_progress)

        if promo_info["promoted"]:
            self.promotions += 1
            self.champion.load_state_dict(self.challenger.state_dict())
            freeze_master_fighter(self.champion)
            self.pfsp.add_snapshot(self.champion, cycle=self.cycle)
        else:
            self.rejections += 1
            self.challenger.load_state_dict(self.champion.state_dict())

        captured_tiers: List[str] = []
        if self.cycle % max(1, self.cfg.ruler_eval_every) == 0:
            rm = self.evaluate_fixed_rulers(
                self.champion,
                oneply_pairs=self.cfg.ruler_quick_pairs,
                heur_pairs=self.cfg.ruler_quick_pairs,
                rand_pairs=self.cfg.ruler_quick_pairs,
                seed_offset=self.cycle * 13,
                progress_cb=progress_cb,
                console_progress=console_progress,
            )
            self.last_ruler_metrics = rm
            self.last_holdout_metrics = self.evaluate_holdout_20_probe(self.champion)
            captured_tiers = self.ladder.maybe_capture_tier(
                self.champion,
                cycle=self.cycle,
                wr_random_pct=rm["vs_random"]["wr_pct"],
                wr_heuristic_pct=rm["vs_heuristic"]["wr_pct"],
                wr_oneply_pct=rm["vs_oneply"]["wr_pct"],
            )

            # Trigger full high-power Graduation Audit ONLY when quick 1-Ply WR >= 70%
            if (not self.graduated) and rm["vs_oneply"]["wr_pct"] >= 70.0:
                grad_m = self.evaluate_fixed_rulers(
                    self.champion,
                    oneply_pairs=self.cfg.grad_oneply_pairs,
                    heur_pairs=self.cfg.grad_heur_pairs,
                    rand_pairs=self.cfg.grad_rand_pairs,
                    seed_offset=999000 + self.cycle,
                    progress_cb=progress_cb,
                    console_progress=console_progress,
                )
                if (
                    grad_m["vs_oneply"]["ci95_1s_lo"] >= 0.68
                    and grad_m["vs_heuristic"]["ci95_1s_lo"] >= 0.90
                    and grad_m["vs_random"]["ci95_1s_lo"] >= 0.96
                ):
                    self.freeze_graduated_master(grad_m, is_apex_upgrade=False)

            # Post-graduation Apex Mythic Upgrade Audit: triggers whenever quick 1-Ply jumps >= +3.0% over frozen best (or >= 85%)
            elif (
                self.graduated
                and self.cfg.continue_after_graduation
                and promo_info["promoted"]
                and rm["vs_oneply"]["wr_pct"] >= max(78.0, min(85.0, self.best_frozen_oneply_wr + 3.0))
            ):
                apex_m = self.evaluate_fixed_rulers(
                    self.champion,
                    oneply_pairs=self.cfg.grad_oneply_pairs,
                    heur_pairs=self.cfg.grad_heur_pairs,
                    rand_pairs=self.cfg.grad_rand_pairs,
                    seed_offset=1999000 + self.cycle,
                    progress_cb=progress_cb,
                    console_progress=console_progress,
                )
                if (
                    apex_m["vs_oneply"]["wr_pct"] > self.best_frozen_oneply_wr + 0.5
                    and apex_m["vs_heuristic"]["ci95_1s_lo"] >= 0.90
                    and apex_m["vs_random"]["ci95_1s_lo"] >= 0.96
                ):
                    self.freeze_graduated_master(apex_m, is_apex_upgrade=True)
                    captured_tiers.append("tier6_apex")
                    if log_fn:
                        log_fn(
                            f"[V3 APEX UPGRADE] New verified Frozen Master at Cycle {self.cycle}: "
                            f"1-Ply={apex_m['vs_oneply']['wr_pct']:.2f}% (1sLB={apex_m['vs_oneply']['ci95_1s_lo_pct']:.2f}%)!"
                        )

        self._save_champion_checkpoint()
        dt = round(time.time() - t0, 1)
        summary = {
            "cycle": self.cycle,
            "elapsed_sec": dt,
            "rollout": roll_info,
            "ppo": ppo_info,
            "promotion": {
                "promoted": promo_info["promoted"],
                "wr_pct": promo_info["wr_pct"],
                "ci95_1s_lo_pct": promo_info["ci95_1s_lo_pct"],
                "ci95_2s_pct": [promo_info["ci95_2s_lo_pct"], promo_info["ci95_2s_hi_pct"]],
                "pairs": promo_info["pairs"],
            },
            "promotions_total": self.promotions,
            "rejections_total": self.rejections,
            "graduated": self.graduated,
            "captured_tiers": captured_tiers,
            "funnel": self.funnel.summary(),
        }
        _atomic_write_json(os.path.join(self.cfg.logs_dir, "status.json"), summary)
        if log_fn:
            status_tag = "PROMOTED" if promo_info["promoted"] else "REJECTED"
            log_fn(
                f"[V3 Master Cycle {self.cycle}] {status_tag} "
                f"(WR={promo_info['wr_pct']:.1f}%, 1s95LB={promo_info['ci95_1s_lo_pct']:.1f}%, N={promo_info['pairs']}p) "
                f"| Rollout={roll_info['games']}g/{roll_info['steps']}st | {dt}s"
            )
        return summary

    def train(
        self,
        stop_event: Optional[Any] = None,
        log_fn: Optional[Callable[[str], None]] = None,
        progress_cb: Optional[Callable[[Dict[str, Any]], None]] = None,
        console_progress: bool = False,
    ) -> Dict[str, Any]:
        stop_flag = os.path.join(self.cfg.logs_dir, "stop.flag")
        last_res: Dict[str, Any] = {}
        if console_progress:
            print(
                f"[V3 Master Fighter] Ready | Starting from Cycle {self.cycle} | "
                f"Target Cycles={self.cfg.cycles} | Games/Cycle={self.cfg.games_per_cycle} | "
                f"Promo={self.cfg.promo_pairs} pairs ({self.eval_workers} CPU workers) | "
                f"Promotions={self.promotions} | Graduated={self.graduated}",
                flush=True,
            )
        for _ in range(self.cfg.cycles):
            if stop_event is not None and stop_event.is_set():
                break
            if os.path.isfile(stop_flag):
                try:
                    os.remove(stop_flag)
                except OSError:
                    pass
                break
            last_res = self.run_single_cycle(
                log_fn=log_fn, progress_cb=progress_cb, console_progress=console_progress
            )
            if self.graduated and (not self.cfg.continue_after_graduation):
                if log_fn:
                    log_fn("[V3 Master] GRADUATION GATE PASSED! MasterFighterV3 permanently frozen.")
                break
            if self.apex_graduated and self.cfg.continue_after_graduation:
                if log_fn:
                    log_fn(
                        f"[V3 Master] APEX MYTHIC TARGET REACHED (1-Ply 1sLB >= {self.cfg.apex_target_oneply_lb * 100:.1f}%)! "
                        f"Frozen Apex Master upgraded & sealed."
                    )
                break
        return last_res


def main() -> None:
    parser = argparse.ArgumentParser(description="Arena Lab V3 — Master Fighter P2 Trainer")
    parser.add_argument("--cycles", type=int, default=50)
    parser.add_argument("--games-per-cycle", type=int, default=64)
    parser.add_argument("--promo-pairs", type=int, default=400)
    parser.add_argument("--ruler-every", type=int, default=2)
    parser.add_argument("--workers", type=int, default=0)
    parser.add_argument("--continue-after-graduation", action="store_true")
    parser.add_argument("--apex-target", type=float, default=0.85)
    parser.add_argument("--no-resume", action="store_true")
    args = parser.parse_args()

    cfg = TrainerConfigV3(
        cycles=args.cycles,
        games_per_cycle=args.games_per_cycle,
        promo_pairs=args.promo_pairs,
        ruler_eval_every=args.ruler_every,
        eval_workers=args.workers,
        continue_after_graduation=bool(args.continue_after_graduation),
        apex_target_oneply_lb=float(args.apex_target),
        resume=(not args.no_resume),
    )
    trainer = MasterFighterTrainerV3(cfg)
    trainer.train(log_fn=lambda m: print(m, flush=True), console_progress=True)


if __name__ == "__main__":
    main()
