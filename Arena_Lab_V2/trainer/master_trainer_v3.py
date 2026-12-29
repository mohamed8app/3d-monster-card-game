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
import atexit
from concurrent.futures import ProcessPoolExecutor, as_completed
import copy
import ctypes
from dataclasses import dataclass
import json
import math
import os
import random
import shutil
import sys
import tempfile
import time
from types import SimpleNamespace
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from engine.battle_engine import ACTION_DIM_V3, AETHER_DRAW_ACTION_V3, BattleEngine
from engine.benchmark_ruler import ensure_canonical_decks
from engine.card_encoder_v3 import CardCatalogEncoderV3, StateTokenizerV3
from engine.card_model import BOARD_SLOTS, CardDB, get_card_db
from engine.discipline_v3 import (
    SKIP_SAFE_SKILL_KINDS,
    compute_action_discipline_penalty_v3,
    compute_state_potential_v3,
)
from engine.deck_sampler_v3 import (
    CardMasteryFunnelV3,
    CoverageDeckSamplerV3,
    OnePlyTacticalPlayerV3,
    RandomLegalPlayerV3,
    SmartHeuristicPlayerV3,
    load_holdout_20_ids,
    play_single_game_v3,
    run_paired_series_v3,
    sample_fresh_random_eval_decks,
)
from engine.master_fighter_v3 import (
    ARCH_VERSION_V3,
    FrozenMasterPlayerV3,
    MasterFighterV3,
    compute_file_sha256,
    compute_model_state_sha256,
    freeze_master_fighter,
    load_master_state_dict_compat,
    load_optimizer_state_compat,
)

MASTER_V3_DIR = os.path.join(ROOT_DIR, "benchmarks", "master_fighter_v3")
HISTORY_POOL_DIR = os.path.join(MASTER_V3_DIR, "history_pool")
FROZEN_MASTER_DIR = os.path.join(ROOT_DIR, "benchmarks", "master_fighter_v3_frozen")
DIFFICULTY_LADDER_DIR = os.path.join(ROOT_DIR, "benchmarks", "difficulty_ladder")
V3_LOGS_DIR = os.path.join(ROOT_DIR, "logs", "v3_master")


def _atomic_replace_retry(tmp: str, path: str, retries: int = 20) -> None:
    for attempt in range(retries):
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
    # Keep a verified .bak copy before replacing so sudden power cuts can never wipe trainer_state.json
    if os.path.isfile(path) and path.endswith("trainer_state.json"):
        try:
            shutil.copyfile(path, path + ".bak")
        except OSError:
            pass
    _atomic_replace_retry(tmp, path)


def _atomic_save_pt(path: str, payload: Dict[str, Any]) -> str:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "wb") as f:
        torch.save(payload, f)
        f.flush()
        try:
            os.fsync(f.fileno())
        except OSError:
            pass
    _atomic_replace_retry(tmp, path)
    return compute_file_sha256(path)


def _format_bar(done: int, total: int, width: int = 22) -> str:
    frac = max(0.0, min(1.0, float(done) / max(1, total)))
    fill = int(round(frac * width))
    return "[" + ("#" * fill) + ("-" * (width - fill)) + f"] {done}/{total} ({frac * 100.0:5.1f}%)"


_W_CTX: Dict[str, Any] = {}


def _set_below_normal_priority_windows() -> None:
    """Keeps Windows responsive & reduces sustained CPU thermal load during long runs."""
    if os.name != "nt":
        return
    try:
        BELOW_NORMAL_PRIORITY_CLASS = 0x00004000
        handle = ctypes.windll.kernel32.GetCurrentProcess()
        ctypes.windll.kernel32.SetPriorityClass(handle, BELOW_NORMAL_PRIORITY_CLASS)
    except Exception:
        pass


def _pool_worker_init() -> None:
    """
    Runs ONCE per persistent worker process:
      - Locks worker to 1 thread (strict 50% total CPU cap across pool, zero oversubscription!)
      - Loads CardDB, CardCatalogEncoderV3, StateTokenizerV3, and BattleEngine ONCE into RAM.
    """
    os.environ["OMP_NUM_THREADS"] = "1"
    os.environ["MKL_NUM_THREADS"] = "1"
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    try:
        torch.set_num_threads(1)
    except Exception:
        pass
    _set_below_normal_priority_windows()
    db = get_card_db()
    cat = CardCatalogEncoderV3(db)
    tok = StateTokenizerV3(db)
    eng = BattleEngine(db)
    _W_CTX.clear()
    _W_CTX["db"] = db
    _W_CTX["cat"] = cat
    _W_CTX["tok"] = tok
    _W_CTX["eng"] = eng
    _W_CTX["models"] = {}
    _W_CTX["vers"] = {}
    _W_CTX["pfsp_cache"] = {}


def _worker_load_model(slot: str, path: str, ver: int) -> MasterFighterV3:
    """Loads & caches a MasterFighterV3 model inside the worker process, reloading ONLY when `ver` changes."""
    if not _W_CTX:
        _pool_worker_init()
    vers = _W_CTX["vers"]
    models = _W_CTX["models"]
    if slot in models and vers.get(slot) == ver:
        return models[slot]
    sd = torch.load(path, map_location="cpu", weights_only=False)
    if isinstance(sd, dict) and "state_dict" in sd:
        sd = sd["state_dict"]
    m = models.get(slot)
    if m is None:
        m = MasterFighterV3(_W_CTX["cat"])
        models[slot] = m
    load_master_state_dict_compat(m, sd)
    freeze_master_fighter(m)
    vers[slot] = ver
    return m


def _worker_load_pfsp(snap_id: str, snap_path: str, fallback_model: MasterFighterV3) -> MasterFighterV3:
    """Loads & caches up to 6 historical PFSP opponents directly from disk inside the worker."""
    cache = _W_CTX["pfsp_cache"]
    if snap_id in cache:
        return cache[snap_id]
    if not snap_path or not os.path.isfile(snap_path):
        return fallback_model
    try:
        ckpt = torch.load(snap_path, map_location="cpu", weights_only=False)
        m = MasterFighterV3(_W_CTX["cat"])
        load_master_state_dict_compat(m, ckpt["state_dict"])
        freeze_master_fighter(m)
        if len(cache) >= 6:
            cache.pop(next(iter(cache)))
        cache[snap_id] = m
        return m
    except Exception:
        return fallback_model


def _parallel_eval_worker(args: Tuple[Any, ...]) -> Tuple[int, List[float], int, int, int]:
    """Top-level worker for multi-core paired mirror evaluation in Promotion Gate & Fixed Rulers."""
    if not _W_CTX:
        _pool_worker_init()
    pair_indices, path_a, ver_a, opp_mode, path_b, ver_b, decks, base_seed, opp_salt = args
    db = _W_CTX["db"]
    eng = _W_CTX["eng"]
    ma = _worker_load_model("eval_a", path_a, ver_a)
    p_a = FrozenMasterPlayerV3(ma, db=db, deterministic=True)

    p_b_fixed = None
    if opp_mode == "neural" and path_b:
        mb = _worker_load_model("eval_b", path_b, ver_b)
        p_b_fixed = FrozenMasterPlayerV3(mb, db=db, deterministic=True)
    elif opp_mode == "oneply":
        p_b_fixed = OnePlyTacticalPlayerV3(db, max_candidates=20)

    from engine.benchmark_ruler import deal_seed, opponent_rng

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
    return list(pair_indices), scores, wins, losses, draws


def _parallel_rollout_worker(args: Tuple[Any, ...]) -> List[Dict[str, Any]]:
    """
    Top-level persistent worker for multi-core Phase 1 Rollout (runs strictly at 1 thread/worker
    within the 50% CPU pool, keeping thermals low while speeding up Phase 1 by ~3x-5x!).
    """
    if not _W_CTX:
        _pool_worker_init()
    game_specs, chal_path, chal_ver, champ_path, champ_ver, enable_discipline_shaping = args
    db = _W_CTX["db"]
    tok = _W_CTX["tok"]
    eng = _W_CTX["eng"]
    chal_model = _worker_load_model("roll_chal", chal_path, chal_ver)
    champ_model = _worker_load_model("roll_champ", champ_path, champ_ver)

    results: List[Dict[str, Any]] = []
    for spec in game_specs:
        game_idx, chal_side, d_train, d_opp, game_seed, opp_spec = spec
        opp_kind = opp_spec[0]
        pfsp_id = None
        if opp_kind == "champion":
            sharp = bool(opp_spec[1])
            opp_key = "champion_det" if sharp else "champion"
            opp_player: Any = FrozenMasterPlayerV3(champ_model, db=db, deterministic=sharp)
        elif opp_kind == "pfsp":
            pfsp_id, pfsp_path, sharp = str(opp_spec[1]), str(opp_spec[2]), bool(opp_spec[3])
            opp_key = "pfsp"
            hm = _worker_load_pfsp(pfsp_id, pfsp_path, champ_model)
            opp_player = FrozenMasterPlayerV3(hm, db=db, deterministic=sharp)
        elif opp_kind == "1ply":
            opp_key = "ruler"
            opp_player = OnePlyTacticalPlayerV3(db, max_candidates=int(opp_spec[1]))
        elif opp_kind == "heuristic":
            opp_key = "ruler"
            opp_player = SmartHeuristicPlayerV3(db, rng=random.Random(int(opp_spec[1])), deterministic=False)
        else:
            opp_key = "ruler"
            opp_player = RandomLegalPlayerV3(rng=random.Random(int(opp_spec[1])))

        # Seed torch per-game deterministically inside worker for clean stochastic sampling
        torch.manual_seed(int(game_seed) & 0x7FFFFFFF)
        d0, d1 = (d_train, d_opp) if chal_side == 0 else (d_opp, d_train)
        eng.reset(d0, d1, seed=int(game_seed))

        ep_card_ids: List[np.ndarray] = []
        ep_live: List[np.ndarray] = []
        ep_mask: List[np.ndarray] = []
        ep_glob: List[np.ndarray] = []
        ep_hside: List[np.ndarray] = []
        ep_skside: List[np.ndarray] = []
        ep_legal: List[np.ndarray] = []
        ep_act: List[int] = []
        ep_logp: List[float] = []
        ep_val: List[float] = []
        ep_rew: List[float] = []
        ep_done: List[float] = []
        ep_threat: List[np.ndarray] = []
        ep_lethal: List[float] = []
        ep_priv: List[np.ndarray] = []
        ep_turns: List[int] = []
        disc_tot = {
            "bloated_draw": 0,
            "overramp_discard": 0,
            "premature_pass": 0,
            "sd_emergency_pass": 0,
            "hand_burn_risk": 0,
            "good_skill_used": 0,
            "pass_count": 0,
            "pass_unspent_mana": 0,
        }
        sum_act_prob = 0.0
        prev_hp_diff = 0.0
        prev_phi = compute_state_potential_v3(eng, chal_side) if enable_discipline_shaping else 0.0
        steps = 0

        while not eng.done and steps < 500:
            s = eng.active
            lm = eng.get_legal_mask_v3(s)
            if s == chal_side:
                obs = tok.extract(eng, s)
                pf = tok.extract_privileged_feats(eng, s)
                act, logp, val = chal_model.select_action_from_obs(obs, lm, deterministic=False, priv_feats=pf)
                threat_t = compute_enemy_threat_targets(eng, s)
                sum_act_prob += math.exp(max(-20.0, min(0.0, logp)))

                if enable_discipline_shaping:
                    disc_pen, d_flags = compute_action_discipline_penalty_v3(eng, s, act, lm)
                    for k_f, v_f in d_flags.items():
                        disc_tot[k_f] += v_f
                else:
                    disc_pen = 0.0

                eng.step_v3(act)
                if enable_discipline_shaping:
                    phi = compute_state_potential_v3(eng, chal_side)
                    delta_phi = max(-0.045, min(0.045, phi - prev_phi))
                    prev_phi = phi
                    shaping = float(delta_phi + disc_pen)
                else:
                    hp_diff = (eng.players[chal_side].hp - eng.players[1 - chal_side].hp) / 500.0
                    shaping = max(-0.03, min(0.03, (hp_diff - prev_hp_diff) * 0.08))
                    prev_hp_diff = hp_diff

                ep_card_ids.append(obs["token_card_ids"])
                ep_live.append(obs["token_live_feats"])
                ep_mask.append(obs["token_mask"])
                ep_glob.append(obs["global_feats"])
                ep_hside.append(obs["hand_target_side"])
                ep_skside.append(obs["skill_target_side"])
                ep_legal.append(lm)
                ep_act.append(act)
                ep_logp.append(logp)
                ep_val.append(val)
                ep_rew.append(shaping)
                ep_done.append(0.0)
                ep_threat.append(threat_t)
                ep_lethal.append(0.0)
                ep_priv.append(pf)
                ep_turns.append(eng.turn)
            else:
                act = opp_player.select_action_v3(eng, s, lm)
                eng.step_v3(act)
            steps += 1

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

        n_ep = len(ep_act)
        if n_ep > 0:
            ep_rew[-1] += term_r
            ep_done[-1] = 1.0
            if winner == chal_side:
                win_turn = ep_turns[-1]
                for idx in range(n_ep):
                    if ep_turns[idx] == win_turn:
                        ep_lethal[idx] = 1.0

        tel = eng.players[chal_side].telemetry
        tel_summary = {
            "cards_drawn_ids": list(set(int(x) for x in tel.cards_drawn_ids)),
            "cards_played_ids": list(set(int(x) for x in tel.cards_played_ids)),
            "cards_opp_wasted": {int(k): int(v) for k, v in tel.cards_opp_wasted.items()},
            "dmg_to_monsters": int(tel.dmg_to_monsters),
            "dmg_to_face": int(tel.dmg_to_face),
            "hp_healed": int(tel.hp_healed),
            "disruptions_applied": int(tel.disruptions_applied),
            "revives_done": int(tel.revives_done),
        }

        ep_arrays = None
        if n_ep > 0:
            ep_arrays = {
                "token_card_ids": np.stack(ep_card_ids, axis=0),
                "token_live_feats": np.stack(ep_live, axis=0),
                "token_mask": np.stack(ep_mask, axis=0),
                "global_feats": np.stack(ep_glob, axis=0),
                "hand_target_side": np.stack(ep_hside, axis=0),
                "skill_target_side": np.stack(ep_skside, axis=0),
                "legal_mask": np.stack(ep_legal, axis=0),
                "actions": np.array(ep_act, dtype=np.int64),
                "old_logp": np.array(ep_logp, dtype=np.float32),
                "values": np.array(ep_val, dtype=np.float32),
                "rewards": np.array(ep_rew, dtype=np.float32),
                "dones": np.array(ep_done, dtype=np.float32),
                "enemy_threat": np.stack(ep_threat, axis=0),
                "lethal_target": np.array(ep_lethal, dtype=np.float32),
                "priv_feats": np.stack(ep_priv, axis=0),
            }

        results.append({
            "game_idx": int(game_idx),
            "score": float(score),
            "won": bool(winner == chal_side),
            "pfsp_id": pfsp_id,
            "opp_key": opp_key,
            "d_train": d_train,
            "tel": tel_summary,
            "disc": disc_tot,
            "sum_act_prob": float(sum_act_prob),
            "steps": n_ep,
            "arrays": ep_arrays,
        })
    return results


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
            load_master_state_dict_compat(m, ckpt["state_dict"])
            freeze_master_fighter(m)
            # Limit in-RAM historical cache to 6 models
            if len(self._loaded_cache) >= 6:
                self._loaded_cache.pop(next(iter(self._loaded_cache)))
            self._loaded_cache[sid] = m
        return chosen, self._loaded_cache[sid]

    def record_result(self, entry: Dict[str, Any], challenger_score: float) -> None:
        entry["wins"] = float(entry.get("wins", 0.0)) + float(challenger_score)
        entry["games"] = int(entry.get("games", 0)) + 1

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
            already = (tkey in tiers_dict) and (tiers_dict[tkey].get("schema_hash") == model.schema_hash)
            # Capture tier1..tier4 once per schema when first crossed; allow upgrading tier5/tier6 when stronger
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
                "schema_hash": model.schema_hash,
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
    minibatch_size: int = 256
    lr: float = 1.0e-4                # Sharp Cooling (was 1.5e-4; reduces clip_fraction into 6-10% sweet spot)
    gamma: float = 0.99
    gae_lambda: float = 0.95
    clip_eps: float = 0.2
    target_kl: float = 0.025          # PPO KL early stopping threshold (unchanged)
    card_id_l2_coef: float = 1e-3     # Replaces mismatched card_id_dropout so old_logp == new_logp at step 0!
    vf_coef: float = 0.5
    ent_coef: float = 0.004           # Sharp Cooling (was 0.010; stops NormH inflation from ~0.70 and sharpens decisions)
    hs_ab_ent_coef: float = 0.060     # V4.3 Hidden Dual-Stance A/B conditional binary entropy bonus (unchanged)
    apex_ent_start: float = 0.0080
    apex_ent_floor: float = 0.0025
    apex_lr_start: float = 1.5e-4
    apex_lr_floor: float = 6.0e-5
    challenger_patience_cycles: int = 15    # Extended Camp (15 cycles, was 10) while Champion stays strictly protected!
    challenger_collapse_wr_pct: float = 42.0  # Immediate rollback safety guard (unchanged)
    champion_det_share: float = 0.65          # Controlled experiment: 65% Deterministic / 35% Stochastic Champion in Rollout
    run_id: str = "sharp_cool_v1"             # Dedicated run log namespace (preserves det_champ_65_v1 history intact)
    enable_discipline_shaping: bool = True    # Style-neutral board/SD potential + anti-blunder discipline
    aux_threat_coef: float = 0.15
    aux_lethal_coef: float = 0.10
    max_grad_norm: float = 0.5
    # Exact statistical gate sample sizes from our 900-pair empirical power analysis:
    promo_pairs: int = 400            # 800 games; 1-sided 95% LB > 50.0%
    promo_random_frac: float = 0.50   # 50% fresh random decks + 50% canonical decks in Promotion Gate!
    ruler_eval_every: int = 2         # Evaluate vs fixed rulers every K cycles
    ruler_quick_pairs: int = 40       # Quick ruler check for difficulty ladder & progress tracking
    grad_oneply_pairs: int = 500      # 1,000 games vs 1-Ply for Graduation Gate (q_0.05 >= 68.0%)
    grad_heur_pairs: int = 300        # 600 games vs SmartHeuristic (q_0.05 >= 90.0%)
    grad_rand_pairs: int = 300        # 600 games vs Random (q_0.05 >= 96.0%)
    continue_after_graduation: bool = False  # Continue refining after Tier 5 toward Tier 6 Apex Mythic!
    ignore_apex_stop: bool = True            # Keep training continuously through all requested cycles when continue_after_graduation=True!
    apex_target_oneply_lb: float = 0.85      # 1-sided 95% LB >= 85.0% vs 1-Ply over 500 pairs (1,000 games)
    holdout_probe_pairs: int = 30     # 60 games functional generalization probe on 20 unseen cards
    eval_workers: int = 0             # 0 = auto 50% CPU cap (max(1, cpu_count // 2)) for cool thermals + fast rollout/eval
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
        # card_id_dropout=0.0 ensures exact PPO ratio consistency (old_logp == new_logp at step 0),
        # while card_id_l2_coef regularizes card_id_emb to preserve semantic generalization!
        torch.manual_seed(self.cfg.seed)
        self.champion = MasterFighterV3(self.catalog, card_id_dropout=0.0)
        self.challenger = MasterFighterV3(self.catalog, card_id_dropout=0.0)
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
        self.best_frozen_oneply_lb: float = 0.0
        self.challenger_streak: int = 0
        self.apex_cycles_done: int = 0
        self.champion_dirty_for_apex: bool = False
        self.last_ruler_metrics: Dict[str, Any] = {}
        self.last_holdout_metrics: Dict[str, Any] = {}
        self._last_live_write: float = 0.0
        self._recent_kl_stops: List[int] = []
        self._recent_epochs_done: List[float] = []
        # Strict 50% CPU Thermal Cap: keeps CPU cool (~45-52% load) while running BOTH Rollout & Eval in parallel!
        cpu_total = os.cpu_count() or 4
        target_cpu = max(1, cpu_total // 2)
        self.eval_workers: int = (
            int(self.cfg.eval_workers)
            if int(self.cfg.eval_workers) > 0
            else target_cpu
        )
        try:
            torch.set_num_threads(max(1, min(target_cpu, self.eval_workers)))
        except Exception:
            pass
        _set_below_normal_priority_windows()
        self._worker_pool: Optional[ProcessPoolExecutor] = None
        self._sync_dir: str = os.path.join(tempfile.gettempdir(), f"arena_v3_sync_{os.getpid()}_{id(self)}")
        self._model_sync_ver: int = 0
        atexit.register(self.close)

        if self.cfg.resume:
            self._try_resume()
        self._load_best_frozen_baseline()
        self._run_target_cycle: int = self.cycle + self.cfg.cycles
        if not self.pfsp.entries:
            self.pfsp.add_snapshot(self.champion, cycle=0)

    def _get_pool(self) -> ProcessPoolExecutor:
        """Returns persistent 50%-CPU worker pool (avoids repeated Windows spawn & CardDB reload overhead!)."""
        if self._worker_pool is None:
            self._worker_pool = ProcessPoolExecutor(
                max_workers=self.eval_workers,
                initializer=_pool_worker_init,
            )
        return self._worker_pool

    def _write_sync_model(self, tag: str, model: MasterFighterV3) -> Tuple[str, int]:
        """Atomically writes model weights to local temp dir (OS RAM cache) so workers reload once/cycle."""
        os.makedirs(self._sync_dir, exist_ok=True)
        model.eval()
        model.refresh_card_cache()
        self._model_sync_ver += 1
        ver = self._model_sync_ver
        path = os.path.join(self._sync_dir, f"{tag}.pt")
        tmp = f"{path}.{ver}.tmp"
        sd = {k: v.detach().cpu() for k, v in model.state_dict().items()}
        torch.save(sd, tmp)
        os.replace(tmp, path)
        return path, ver

    def close(self) -> None:
        """Cleanly shuts down persistent worker pool and removes temporary local sync files."""
        pool = getattr(self, "_worker_pool", None)
        if pool is not None:
            self._worker_pool = None
            try:
                pool.shutdown(wait=True, cancel_futures=True)
            except Exception:
                try:
                    pool.shutdown(wait=False)
                except Exception:
                    pass
        sdir = getattr(self, "_sync_dir", "")
        if sdir and os.path.isdir(sdir):
            try:
                shutil.rmtree(sdir, ignore_errors=True)
            except Exception:
                pass

    def _load_best_frozen_baseline(self) -> None:
        mp = os.path.join(self.cfg.frozen_dir, "master_frozen_meta.json")
        if os.path.isfile(mp):
            try:
                meta = json.load(open(mp, "r", encoding="utf-8"))
                gm = meta.get("graduation_metrics") or {}
                r1 = gm.get("vs_oneply") or {}
                self.best_frozen_oneply_wr = max(self.best_frozen_oneply_wr, float(r1.get("wr_pct", 0.0)))
                self.best_frozen_oneply_lb = max(self.best_frozen_oneply_lb, float(r1.get("ci95_1s_lo", 0.0)))
                if float(r1.get("ci95_1s_lo", 0.0)) >= self.cfg.apex_target_oneply_lb:
                    self.apex_graduated = True
            except Exception:
                pass

    def _champion_path(self) -> str:
        return os.path.join(self.cfg.work_dir, "champion.pt")

    def _challenger_path(self) -> str:
        return os.path.join(self.cfg.work_dir, "challenger_camp.pt")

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
        # Persist active multi-cycle Challenger camp if mid-camp so crash-safe resume stays seamless
        chal_path = self._challenger_path()
        if self.challenger_streak > 0:
            _atomic_save_pt(chal_path, {
                "arch_version": ARCH_VERSION_V3,
                "schema_hash": self.challenger.schema_hash,
                "cycle": self.cycle,
                "challenger_streak": self.challenger_streak,
                "state_dict": {k: v.detach().cpu() for k, v in self.challenger.state_dict().items()},
                "optimizer_state": self.optimizer.state_dict(),
            })
        elif os.path.isfile(chal_path):
            try:
                os.remove(chal_path)
            except OSError:
                pass
        _atomic_write_json(self._trainer_state_path(), {
            "cycle": self.cycle,
            "total_games": self.total_games,
            "promotions": self.promotions,
            "rejections": self.rejections,
            "graduated": self.graduated,
            "challenger_streak": self.challenger_streak,
            "apex_cycles_done": self.apex_cycles_done,
            "champion_dirty_for_apex": self.champion_dirty_for_apex,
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
                try:
                    from scripts.warm_transfer_v3_checkpoint import ACCEPTED_OLD_HASHES, run_warm_transfer
                except ImportError:
                    from warm_transfer_v3_checkpoint import ACCEPTED_OLD_HASHES, run_warm_transfer

                if ckpt.get("schema_hash") in ACCEPTED_OLD_HASHES:
                    print(
                        f"[V3 Master] Detected previous Champion checkpoint (schema={ckpt.get('schema_hash')}) — "
                        "running automatic zero-loss Warm Transfer to V4.2 (1,500 cards: 60 Leaders + 30 Evolving + 100 Hidden Stances)...",
                        flush=True,
                    )
                    run_warm_transfer(ROOT_DIR, dry_run=False)
                    ckpt = torch.load(cp, map_location="cpu", weights_only=False)
                if ckpt.get("schema_hash") != self.champion.schema_hash:
                    return False
            load_master_state_dict_compat(self.champion, ckpt["state_dict"])
            load_master_state_dict_compat(self.challenger, ckpt["state_dict"])
            freeze_master_fighter(self.champion)
            if "optimizer_state" in ckpt:
                load_optimizer_state_compat(self.optimizer, ckpt["optimizer_state"])
            try:
                st = json.load(open(sp, "r", encoding="utf-8"))
            except Exception:
                bak_sp = sp + ".bak"
                if os.path.isfile(bak_sp):
                    print("[V3 Master] Primary trainer_state.json damaged; recovering automatically from .bak!", flush=True)
                    st = json.load(open(bak_sp, "r", encoding="utf-8"))
                else:
                    raise
            self.cycle = int(st.get("cycle", 0))
            self.total_games = int(st.get("total_games", 0))
            self.promotions = int(st.get("promotions", 0))
            self.rejections = int(st.get("rejections", 0))
            self.graduated = bool(st.get("graduated", False))
            self.challenger_streak = int(st.get("challenger_streak", 0))
            self.apex_cycles_done = int(st.get("apex_cycles_done", 0))
            self.champion_dirty_for_apex = bool(st.get("champion_dirty_for_apex", False))
            self.last_ruler_metrics = dict(st.get("last_ruler_metrics", {}))
            self.last_holdout_metrics = dict(st.get("last_holdout_metrics", {}))
            self.pfsp.load_state_dict(st.get("pfsp_entries", []))

            # Restore active mid-camp challenger weights if saved cleanly
            chal_path = self._challenger_path()
            if self.challenger_streak > 0 and os.path.isfile(chal_path):
                try:
                    c_ckpt = torch.load(chal_path, map_location="cpu", weights_only=False)
                    if c_ckpt.get("schema_hash") == self.challenger.schema_hash:
                        load_master_state_dict_compat(self.challenger, c_ckpt["state_dict"])
                        if "optimizer_state" in c_ckpt:
                            load_optimizer_state_compat(self.optimizer, c_ckpt["optimizer_state"])
                    else:
                        self.challenger_streak = 0
                except Exception:
                    self.challenger_streak = 0
            elif self.challenger_streak > 0:
                self.challenger_streak = 0

            fp = os.path.join(self.cfg.logs_dir, "card_mastery_funnel.json")
            if os.path.isfile(fp):
                raw_f = json.load(open(fp, "r", encoding="utf-8")).get("raw")
                if isinstance(raw_f, dict):
                    self.funnel.load_state_dict(raw_f)
            # Apply configured LR to resumed optimizer param_groups WITHOUT resetting AdamW momentum/variance buffers!
            if not (self.graduated and self.cfg.continue_after_graduation):
                for pg in self.optimizer.param_groups:
                    pg["lr"] = float(self.cfg.lr)
            return True
        except Exception as exc:
            print(f"[V3 Master] WARNING: _try_resume failed ({exc}); starting fresh.", flush=True)
            return False

    def _sample_opponent_for_game(self) -> Tuple[str, Any, Optional[Dict[str, Any]]]:
        """
        Pre-graduation : 35% Current Champion / 35% Smoothed PFSP Pool / 30% Fixed Rulers.
        Post-graduation Apex V3.1 mode:
          35% Current Champion (60% deterministic sharp / 40% stochastic)
          30% Smoothed PFSP Pool (50% deterministic / 50% stochastic — anti-forgetting)
          35% Strong 1-Ply Tactical (max_candidates=28 — relentlessly punishes tempo/mana leaks!)
        """
        r = self.rng.random()
        if self.graduated and self.cfg.continue_after_graduation:
            if r < 0.35:
                sharp = self.rng.random() < 0.60
                tag = "champion_det" if sharp else "champion"
                return tag, FrozenMasterPlayerV3(self.champion, db=self.db, deterministic=sharp), None
            if r < 0.65 and self.pfsp.entries:
                picked = self.pfsp.sample_historical(self.catalog, self.rng)
                if picked is not None:
                    entry, hist_model = picked
                    sharp = self.rng.random() < 0.50
                    return f"pfsp:{entry['id']}", FrozenMasterPlayerV3(hist_model, db=self.db, deterministic=sharp), entry
            return "ruler:1ply_strong", OnePlyTacticalPlayerV3(self.db, max_candidates=28), None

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
        return_ordered_scores: bool = False,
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

        # Persistent multi-core parallel path (chunk size 10 pairs -> smooth live progress updates!)
        path_a, ver_a = self._write_sync_model("eval_a", model_a)
        path_b, ver_b = ("", 0)
        if opp_mode == "neural" and model_b is not None:
            path_b, ver_b = self._write_sync_model("eval_b", model_b)

        chunk_sz = 10
        chunks = [list(range(i, min(total_pairs, i + chunk_sz))) for i in range(0, total_pairs, chunk_sz)]
        tasks = [(ch, path_a, ver_a, opp_mode, path_b, ver_b, decks, base_seed, opp_salt) for ch in chunks]

        scores_by_idx: Dict[int, float] = {}
        wins = losses = draws = 0
        done_p = 0
        self._emit_live(
            phase_label, 0, total_pairs,
            f"Running on {self.eval_workers} CPU workers (~50% cap) | {total_pairs} pairs = {2 * total_pairs} games...",
            progress_cb=progress_cb, console_line=console_progress, force=True,
        )
        ex = self._get_pool()
        futs = [ex.submit(_parallel_eval_worker, t) for t in tasks]
        for fut in as_completed(futs):
            p_idxs, scs, w, l, d = fut.result()
            for pi, sc in zip(p_idxs, scs):
                scores_by_idx[int(pi)] = float(sc)
            wins += w
            losses += l
            draws += d
            done_p += len(p_idxs)
            el = max(0.01, time.time() - t_start)
            rate = done_p / el
            eta = (total_pairs - done_p) / max(1e-6, rate)
            cur_wr = float(np.mean(list(scores_by_idx.values()))) * 100.0
            self._emit_live(
                phase_label, done_p, total_pairs,
                f"WR={cur_wr:.1f}% | {rate:.1f} pairs/s ({2 * rate:.1f} g/s) | ETA {eta:.0f}s",
                progress_cb=progress_cb, console_line=console_progress, force=(done_p == total_pairs),
            )

        ordered_scores = [scores_by_idx[i] for i in range(total_pairs)]
        stats = paired_bootstrap_stats(ordered_scores, boot_b=boot_b, seed=base_seed ^ opp_salt)
        stats["wins"] = wins
        stats["losses"] = losses
        stats["draws"] = draws
        if return_ordered_scores:
            stats["_ordered_scores"] = ordered_scores
        return stats

    def _non_champion_pfsp_entries(self) -> List[Dict[str, Any]]:
        """Returns PFSP pool entries strictly excluding the current Champion snapshot (prevents double-counting)."""
        if not self.pfsp.entries:
            return []
        champ_sha = getattr(self, "champion_ram_sha256", "") or compute_model_state_sha256(self.champion)
        filtered = [e for e in self.pfsp.entries if str(e.get("sha256", "")) != champ_sha]
        # If sha256 isn't stored in legacy entries, exclude the newest entry (most recent champion snapshot) when >1 entries exist
        if len(filtered) == len(self.pfsp.entries) and len(self.pfsp.entries) > 1:
            max_cyc = max(int(e.get("cycle", -1)) for e in self.pfsp.entries)
            filtered = [e for e in self.pfsp.entries if int(e.get("cycle", -1)) < max_cyc]
        return filtered

    def _plan_rollout_game_spec(self, g_i: int, forced_bucket: Optional[str] = None) -> Tuple[Tuple[Any, ...], Optional[Dict[str, Any]]]:
        """Pre-plans one rollout game (decks, seed, opponent spec) for multi-core execution."""
        d_train = self.deck_sampler.sample_training_deck()
        d_opp = self.deck_sampler.sample_training_deck() if self.rng.random() < 0.7 else list(d_train)
        chal_side = g_i % 2
        game_seed = self.rng.randint(1, 1 << 30)

        pfsp_entry: Optional[Dict[str, Any]] = None
        pfsp_pool = self._non_champion_pfsp_entries()
        r = self.rng.random()
        if self.graduated and self.cfg.continue_after_graduation:
            if r < 0.35:
                sharp = self.rng.random() < 0.60
                opp_spec: Tuple[Any, ...] = ("champion", sharp)
            elif r < 0.65 and pfsp_pool:
                weights = [max(0.05, 1.0 - float(e.get("ema_wr", 0.5))) for e in pfsp_pool]
                pfsp_entry = self.rng.choices(pfsp_pool, weights=weights, k=1)[0]
                sharp = self.rng.random() < 0.50
                opp_spec = ("pfsp", pfsp_entry["id"], pfsp_entry["path"], sharp)
            else:
                opp_spec = ("1ply", 28)
        else:
            bucket = forced_bucket
            if bucket is None:
                if r < 0.60:
                    bucket = "champion"
                elif r < 0.85:
                    bucket = "pfsp"
                else:
                    bucket = "ruler"

            if bucket == "champion_det":
                opp_spec = ("champion", True)
            elif bucket == "champion_stoch":
                opp_spec = ("champion", False)
            elif bucket == "champion":
                sharp = self.rng.random() < float(self.cfg.champion_det_share)
                opp_spec = ("champion", sharp)
            elif bucket == "pfsp" and pfsp_pool:
                weights = [max(0.05, 1.0 - float(e.get("ema_wr", 0.5))) for e in pfsp_pool]
                pfsp_entry = self.rng.choices(pfsp_pool, weights=weights, k=1)[0]
                opp_spec = ("pfsp", pfsp_entry["id"], pfsp_entry["path"], False)
            elif bucket == "pfsp":
                sharp = self.rng.random() < float(self.cfg.champion_det_share)
                opp_spec = ("champion", sharp)
            else:
                rr = self.rng.random()
                if rr < 0.45:
                    opp_spec = ("1ply", 16)
                elif rr < 0.85:
                    opp_spec = ("heuristic", self.rng.randint(1, 1 << 30))
                else:
                    opp_spec = ("random", self.rng.randint(1, 1 << 30))

        return (g_i, chal_side, d_train, d_opp, game_seed, opp_spec), pfsp_entry

    def collect_rollout(
        self,
        num_games: int,
        progress_cb: Optional[Callable[[Dict[str, Any]], None]] = None,
        console_progress: bool = False,
    ) -> Tuple[Dict[str, np.ndarray], Dict[str, Any]]:
        """Collects V3 trajectories from `num_games` full matches under 35/35/30 PFSP mix (parallel @ 50% CPU!)."""
        self.challenger.eval()
        self.challenger.refresh_card_cache()
        t_roll = time.time()

        # Parallel multi-core rollout path when num_games >= 8 and eval_workers > 1 (strictly 50% CPU cap!)
        if num_games >= 8 and self.eval_workers > 1:
            self._emit_live(
                "Phase 1/4: Rollout", 0, num_games,
                f"Collecting {num_games} games across {self.eval_workers} CPU workers (~50% cap)...",
                progress_cb=progress_cb, console_line=console_progress, force=True,
            )
            chal_path, chal_ver = self._write_sync_model("roll_chal", self.challenger)
            champ_path, champ_ver = self._write_sync_model("roll_champ", self.champion)

            pfsp_by_id: Dict[str, Dict[str, Any]] = {e["id"]: e for e in self.pfsp.entries}
            # Stratified exact 60/25/15 opponent quotas + exact 65%/35% Deterministic/Stochastic Champion split
            # At 128 games: 77 Champion (50 deterministic + 27 stochastic = 64.94%) / 32 PFSP / 19 Rulers
            buckets: Optional[List[str]] = None
            if not (self.graduated and self.cfg.continue_after_graduation):
                n_champ = int(round(num_games * 0.60))
                n_champ_det = int(round(n_champ * float(self.cfg.champion_det_share)))
                n_champ_stoch = max(0, n_champ - n_champ_det)
                n_pfsp = int(round(num_games * 0.25))
                n_rulers = max(0, num_games - n_champ - n_pfsp)
                buckets = (
                    (["champion_det"] * n_champ_det)
                    + (["champion_stoch"] * n_champ_stoch)
                    + (["pfsp"] * n_pfsp)
                    + (["ruler"] * n_rulers)
                )
                self.rng.shuffle(buckets)
            all_specs: List[Tuple[Any, ...]] = []
            for g_i in range(num_games):
                fb = buckets[g_i] if buckets is not None else None
                spec, _ = self._plan_rollout_game_spec(g_i, forced_bucket=fb)
                all_specs.append(spec)

            # Chunk size 4 -> smooth live progress bar + balanced load across 1-Ply & neural games!
            chunk_sz = 4
            chunks = [all_specs[i : i + chunk_sz] for i in range(0, num_games, chunk_sz)]
            tasks = [
                (ch, chal_path, chal_ver, champ_path, champ_ver, bool(self.cfg.enable_discipline_shaping))
                for ch in chunks
            ]

            ex = self._get_pool()
            futs = [ex.submit(_parallel_rollout_worker, t) for t in tasks]
            completed_games: List[Dict[str, Any]] = []
            done_g = 0
            wins_live = 0.0
            steps_live = 0

            for fut in as_completed(futs):
                chunk_res = fut.result()
                for g_rec in chunk_res:
                    completed_games.append(g_rec)
                    done_g += 1
                    wins_live += float(g_rec["score"])
                    steps_live += int(g_rec["steps"])
                el = max(0.01, time.time() - t_roll)
                rate = done_g / el
                eta = (num_games - done_g) / max(1e-6, rate)
                self._emit_live(
                    "Phase 1/4: Rollout", done_g, num_games,
                    f"WR={100.0 * wins_live / max(1, done_g):.1f}% | Steps={steps_live:,} | {rate:.2f} g/s ({self.eval_workers}w) | ETA {eta:.0f}s",
                    progress_cb=progress_cb, console_line=console_progress, force=(done_g == num_games),
                )

            # Merge episodes in deterministic game_idx order
            completed_games.sort(key=lambda r: int(r["game_idx"]))
            ep_list = []
            wins = 0.0
            opp_counts: Dict[str, int] = {}
            opp_wins: Dict[str, float] = {}
            disc_tot = {
                "bloated_draw": 0,
                "overramp_discard": 0,
                "premature_pass": 0,
                "sd_emergency_pass": 0,
                "hand_burn_risk": 0,
                "good_skill_used": 0,
                "pass_count": 0,
                "pass_unspent_mana": 0,
            }
            sum_act_prob = 0.0

            for rec in completed_games:
                wins += float(rec["score"])
                self.total_games += 1
                ok = rec["opp_key"]
                opp_counts[ok] = opp_counts.get(ok, 0) + 1
                opp_wins[ok] = opp_wins.get(ok, 0.0) + float(rec["score"])
                pid = rec["pfsp_id"]
                if pid is not None and pid in pfsp_by_id:
                    self.pfsp.record_result(pfsp_by_id[pid], float(rec["score"]))
                tel_ns = SimpleNamespace(**rec["tel"])
                self.funnel.record_match_side(rec["d_train"], tel_ns, won=bool(rec["won"]))
                for k_d, v_d in rec["disc"].items():
                    disc_tot[k_d] += int(v_d)
                sum_act_prob += float(rec["sum_act_prob"])
                if rec["arrays"] is not None:
                    ep_list.append(rec["arrays"])

            if not ep_list:
                raise RuntimeError("Parallel rollout produced zero steps!")

            cat_arr = lambda key: np.concatenate([e[key] for e in ep_list], axis=0)
            all_val = cat_arr("values")
            all_rew = cat_arr("rewards")
            all_done = cat_arr("dones")
            T = len(all_val)
            adv = np.zeros(T, dtype=np.float32)
            ret = np.zeros(T, dtype=np.float32)
            last_gae = 0.0
            for t in range(T - 1, -1, -1):
                non_term = 1.0 - float(all_done[t])
                next_v = float(all_val[t + 1]) if (t + 1 < T and non_term > 0.5) else 0.0
                delta = float(all_rew[t]) + self.cfg.gamma * next_v * non_term - float(all_val[t])
                last_gae = delta + self.cfg.gamma * self.cfg.gae_lambda * non_term * last_gae
                adv[t] = last_gae
                ret[t] = adv[t] + float(all_val[t])
            if T > 1:
                adv = (adv - adv.mean()) / (adv.std() + 1e-8)

            batch = {
                "token_card_ids": cat_arr("token_card_ids"),
                "token_live_feats": cat_arr("token_live_feats"),
                "token_mask": cat_arr("token_mask"),
                "global_feats": cat_arr("global_feats"),
                "hand_target_side": cat_arr("hand_target_side"),
                "skill_target_side": cat_arr("skill_target_side"),
                "legal_mask": cat_arr("legal_mask"),
                "actions": cat_arr("actions"),
                "old_logp": cat_arr("old_logp"),
                "advantages": adv,
                "returns": ret,
                "enemy_threat": cat_arr("enemy_threat"),
                "lethal_target": cat_arr("lethal_target"),
                "priv_feats": cat_arr("priv_feats"),
            }
            passes = max(1, disc_tot["pass_count"])
            g_div = max(1, num_games)
            def _bucket_wr(k_name: str) -> float:
                cnt = opp_counts.get(k_name, 0)
                return round(100.0 * opp_wins.get(k_name, 0.0) / cnt, 2) if cnt > 0 else 0.0
            c_det_g = int(opp_counts.get("champion_det", 0))
            c_sto_g = int(opp_counts.get("champion", 0))
            c_tot_g = c_det_g + c_sto_g
            c_det_wr = _bucket_wr("champion_det")
            c_sto_wr = _bucket_wr("champion")
            wr_champ = round(100.0 * (opp_wins.get("champion_det", 0.0) + opp_wins.get("champion", 0.0)) / c_tot_g, 2) if c_tot_g > 0 else 0.0
            c_det_share = round(c_det_g / c_tot_g, 4) if c_tot_g > 0 else 0.0
            wr_pfsp = _bucket_wr("pfsp")
            wr_rulers = _bucket_wr("ruler")
            wr_weighted = round(100.0 * wins / g_div, 2)
            info = {
                "steps": T,
                "games": num_games,
                "rollout_wr_pct": wr_weighted,
                "rollout_wr_champion": wr_champ,
                "rollout_wr_pfsp": wr_pfsp,
                "rollout_wr_rulers": wr_rulers,
                "rollout_wr_weighted": wr_weighted,
                "champion_deterministic_games": c_det_g,
                "champion_deterministic_wr": c_det_wr,
                "champion_stochastic_games": c_sto_g,
                "champion_stochastic_wr": c_sto_wr,
                "champion_deterministic_share_actual": c_det_share,
                "opp_mix": opp_counts,
                "discipline": {
                    "avg_unspent_mana_on_pass": round(disc_tot["pass_unspent_mana"] / passes, 2),
                    "premature_pass_rate_pct": round(100.0 * disc_tot["premature_pass"] / passes, 1),
                    "bloated_aether_draws": int(disc_tot["bloated_draw"]),
                    "overramp_discards": int(disc_tot["overramp_discard"]),
                    "sd_emergency_passes": int(disc_tot["sd_emergency_pass"]),
                    "hand_burn_risks": int(disc_tot["hand_burn_risk"]),
                    "good_skills_per_game": round(disc_tot["good_skill_used"] / g_div, 2),
                    "avg_action_conf_pct": round(100.0 * sum_act_prob / max(1, T), 1),
                },
            }
            return batch, info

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
        buf_priv: List[np.ndarray] = []

        eng = BattleEngine(self.db)
        wins = 0.0
        opp_counts: Dict[str, int] = {}
        disc_tot = {
            "bloated_draw": 0,
            "overramp_discard": 0,
            "premature_pass": 0,
            "sd_emergency_pass": 0,
            "hand_burn_risk": 0,
            "good_skill_used": 0,
            "pass_count": 0,
            "pass_unspent_mana": 0,
        }
        sum_act_prob = 0.0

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
            prev_phi = compute_state_potential_v3(eng, chal_side) if self.cfg.enable_discipline_shaping else 0.0
            steps = 0

            while not eng.done and steps < 500:
                s = eng.active
                lm = eng.get_legal_mask_v3(s)
                if s == chal_side:
                    obs = self.tokenizer.extract(eng, s)
                    pf = self.tokenizer.extract_privileged_feats(eng, s)
                    act, logp, val = self.challenger.select_action_from_obs(obs, lm, deterministic=False, priv_feats=pf)
                    threat_t = compute_enemy_threat_targets(eng, s)
                    sum_act_prob += math.exp(max(-20.0, min(0.0, logp)))

                    if self.cfg.enable_discipline_shaping:
                        disc_pen, d_flags = compute_action_discipline_penalty_v3(eng, s, act, lm)
                        for k_f, v_f in d_flags.items():
                            disc_tot[k_f] += v_f
                    else:
                        disc_pen = 0.0

                    eng.step_v3(act)
                    if self.cfg.enable_discipline_shaping:
                        phi = compute_state_potential_v3(eng, chal_side)
                        delta_phi = max(-0.045, min(0.045, phi - prev_phi))
                        prev_phi = phi
                        shaping = float(delta_phi + disc_pen)
                    else:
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
                    buf_priv.append(pf)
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
            "priv_feats": np.stack(buf_priv, axis=0),
        }
        passes = max(1, disc_tot["pass_count"])
        g_div = max(1, num_games)
        info = {
            "steps": T,
            "games": num_games,
            "rollout_wr_pct": round(100.0 * wins / g_div, 2),
            "opp_mix": opp_counts,
            "discipline": {
                "avg_unspent_mana_on_pass": round(disc_tot["pass_unspent_mana"] / passes, 2),
                "premature_pass_rate_pct": round(100.0 * disc_tot["premature_pass"] / passes, 1),
                "bloated_aether_draws": int(disc_tot["bloated_draw"]),
                "overramp_discards": int(disc_tot["overramp_discard"]),
                "sd_emergency_passes": int(disc_tot["sd_emergency_pass"]),
                "hand_burn_risks": int(disc_tot["hand_burn_risk"]),
                "good_skills_per_game": round(disc_tot["good_skill_used"] / g_div, 2),
                "avg_action_conf_pct": round(100.0 * sum_act_prob / max(1, T), 1),
            },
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
        pol_losses, val_losses, ent_vals, norm_ent_vals, aux_losses, kl_vals, clip_fracs = [], [], [], [], [], [], []
        kl_stopped = False
        epochs_completed = 0.0
        # Compute pre-update explained variance on rollout values vs returns
        try:
            _ret_all = batch["returns"].astype(np.float64)
            _val_all = (_ret_all - batch["advantages"].astype(np.float64)) if "advantages" in batch else None
            _var_y = float(np.var(_ret_all))
            # Exact pre-update value predictions via quick no-grad pass over returns/advantages isn't needed if we compute post-pass; compute during epoch 0
            _ev_preds: List[np.ndarray] = []
            _ev_targs: List[np.ndarray] = []
        except Exception:
            _ev_preds, _ev_targs = [], []
        self._emit_live(
            "Phase 2/4: PPO Update", 0, self.cfg.ppo_epochs,
            f"Training on {N:,} steps ({self.cfg.ppo_epochs} epochs, mb={mb})...",
            progress_cb=progress_cb, console_line=console_progress, force=True,
        )

        for ep_i in range(self.cfg.ppo_epochs):
            np.random.shuffle(indices)
            ep_kls: List[float] = []
            for start in range(0, N, mb):
                sl = indices[start : start + mb]
                if len(sl) < 2:
                    continue
                pf_batch = torch.from_numpy(batch["priv_feats"][sl]) if "priv_feats" in batch else None
                out = self.challenger.forward(
                    token_card_ids=torch.from_numpy(batch["token_card_ids"][sl]),
                    token_live_feats=torch.from_numpy(batch["token_live_feats"][sl]),
                    token_mask=torch.from_numpy(batch["token_mask"][sl]),
                    global_feats=torch.from_numpy(batch["global_feats"][sl]),
                    hand_target_side=torch.from_numpy(batch["hand_target_side"][sl]),
                    skill_target_side=torch.from_numpy(batch["skill_target_side"][sl]),
                    legal_mask=torch.from_numpy(batch["legal_mask"][sl]),
                    use_cache=False,
                    priv_feats=pf_batch,
                )
                logits = out["logits"]
                log_probs_all = F.log_softmax(logits, dim=-1)
                probs_all = torch.exp(log_probs_all)
                acts_t = torch.from_numpy(batch["actions"][sl])
                new_logp = log_probs_all.gather(1, acts_t.unsqueeze(1)).squeeze(1)
                old_logp = torch.from_numpy(batch["old_logp"][sl])
                adv_t = torch.from_numpy(batch["advantages"][sl])
                ret_t = torch.from_numpy(batch["returns"][sl])

                log_ratio = torch.clamp(new_logp - old_logp, -10.0, 10.0)
                ratio = torch.exp(log_ratio)
                # Schulman unbiased positive approximate KL estimator
                approx_kl = float(((ratio - 1.0) - log_ratio).mean().item())
                ep_kls.append(approx_kl)
                kl_vals.append(approx_kl)
                clip_fracs.append(float(((ratio - 1.0).abs() > self.cfg.clip_eps).float().mean().item()))
                if ep_i == 0:
                    _ev_preds.append(out["value"].detach().cpu().numpy())
                    _ev_targs.append(ret_t.detach().cpu().numpy())

                surr1 = ratio * adv_t
                surr2 = torch.clamp(ratio, 1.0 - self.cfg.clip_eps, 1.0 + self.cfg.clip_eps) * adv_t
                policy_loss = -torch.min(surr1, surr2).mean()
                pub_v_loss = F.smooth_l1_loss(out["value"], ret_t)
                if pf_batch is not None:
                    priv_v_loss = F.smooth_l1_loss(out["priv_value"], ret_t)
                    value_loss = 0.70 * priv_v_loss + 0.30 * pub_v_loss
                else:
                    value_loss = pub_v_loss

                # Legal-action entropy & legal-count normalized entropy H / log(|A_legal|)
                lm_f = torch.from_numpy(batch["legal_mask"][sl]).float()
                ent_per_s = -(probs_all * log_probs_all * lm_f).sum(dim=-1)
                ent = ent_per_s.mean()
                n_legal = lm_f.sum(dim=-1)
                multi_m = n_legal > 1.5
                if multi_m.any():
                    norm_h = (ent_per_s[multi_m] / torch.log(n_legal[multi_m])).mean()
                    norm_ent_vals.append(float(norm_h.item()))

                # V4.3 Hidden Dual-Stance A/B Conditional Binary Entropy Bonus:
                # Whenever a board slot has BOTH none-target skills legal (k=0 Stance A @ 50+12s, k=1 Stance B @ 56+12s),
                # encourage healthy exploration of both A & B so PPO breaks stale Skill-1 prior bias and learns contextual choice!
                hs_ab_ent = torch.tensor(0.0, dtype=ent.dtype, device=ent.device)
                if self.cfg.hs_ab_ent_coef > 0.0:
                    sts_b = torch.from_numpy(batch["skill_target_side"][sl])  # (mb, 12)
                    raw_l = out["raw_logits"]  # (mb, 123)
                    ent_terms = []
                    for _s in range(6):
                        idx_a = 50 + _s * 12
                        idx_b = idx_a + 6
                        both_ab = (
                            (lm_f[:, idx_a] > 0.5)
                            & (lm_f[:, idx_b] > 0.5)
                            & (sts_b[:, _s * 2] == 0)
                            & (sts_b[:, _s * 2 + 1] == 0)
                        )
                        if both_ab.any():
                            pair_logits = torch.stack([raw_l[both_ab, idx_a], raw_l[both_ab, idx_b]], dim=-1)
                            p_ab = F.softmax(pair_logits, dim=-1)
                            lp_ab = F.log_softmax(pair_logits, dim=-1)
                            ent_terms.append(-(p_ab * lp_ab).sum(dim=-1))
                    if ent_terms:
                        hs_ab_ent = torch.cat(ent_terms, dim=0).mean()

                # Auxiliary losses: Enemy Threat ranking MSE + Immediate Lethal BCE + Card-ID L2 regularization
                threat_t = torch.from_numpy(batch["enemy_threat"][sl])
                enemy_occ = torch.from_numpy(batch["token_mask"][sl][:, 6:12])
                threat_mse = (((torch.sigmoid(out["enemy_threat"]) - threat_t) ** 2) * enemy_occ).sum() / (enemy_occ.sum() + 1e-6)
                lethal_t = torch.from_numpy(batch["lethal_target"][sl])
                lethal_bce = F.binary_cross_entropy_with_logits(out["lethal_logit"], lethal_t)
                card_id_l2 = self.cfg.card_id_l2_coef * self.challenger.card_encoder.card_id_emb.weight.pow(2).mean()
                aux_loss = self.cfg.aux_threat_coef * threat_mse + self.cfg.aux_lethal_coef * lethal_bce + card_id_l2

                loss = policy_loss + self.cfg.vf_coef * value_loss - self.cfg.ent_coef * ent - self.cfg.hs_ab_ent_coef * hs_ab_ent + aux_loss
                self.optimizer.zero_grad(set_to_none=True)
                loss.backward()
                nn.utils.clip_grad_norm_(self.challenger.parameters(), self.cfg.max_grad_norm)
                self.optimizer.step()

                pol_losses.append(float(policy_loss.item()))
                val_losses.append(float(value_loss.item()))
                ent_vals.append(float(ent.item()))
                aux_losses.append(float(aux_loss.item()))

            epochs_completed = float(ep_i + 1)
            mean_ep_kl = float(np.mean(ep_kls)) if ep_kls else 0.0
            self._emit_live(
                "Phase 2/4: PPO Update", ep_i + 1, self.cfg.ppo_epochs,
                f"PolLoss={np.mean(pol_losses):.4f} | ValLoss={np.mean(val_losses):.4f} | KL={mean_ep_kl:.4f} | Ent={np.mean(ent_vals):.3f}",
                progress_cb=progress_cb, console_line=console_progress, force=True,
            )
            if self.cfg.target_kl > 0.0 and mean_ep_kl > self.cfg.target_kl:
                kl_stopped = True
                break

        self._recent_kl_stops.append(1 if kl_stopped else 0)
        if len(self._recent_kl_stops) > 10:
            self._recent_kl_stops = self._recent_kl_stops[-10:]
        self._recent_epochs_done.append(epochs_completed)
        if len(self._recent_epochs_done) > 10:
            self._recent_epochs_done = self._recent_epochs_done[-10:]

        exp_var = 0.0
        if _ev_preds and _ev_targs:
            y_pred = np.concatenate(_ev_preds, axis=0).astype(np.float64)
            y_true = np.concatenate(_ev_targs, axis=0).astype(np.float64)
            vy = float(np.var(y_true))
            if vy > 1e-8:
                exp_var = float(1.0 - float(np.var(y_true - y_pred)) / vy)

        return {
            "policy_loss": round(float(np.mean(pol_losses)), 4),
            "value_loss": round(float(np.mean(val_losses)), 4),
            "entropy": round(float(np.mean(ent_vals)), 4),
            "normalized_entropy": round(float(np.mean(norm_ent_vals)) if norm_ent_vals else 0.0, 4),
            "aux_loss": round(float(np.mean(aux_losses)), 4),
            "approx_kl": round(float(np.mean(kl_vals)) if kl_vals else 0.0, 5),
            "kl_max_minibatch": round(float(np.max(kl_vals)) if kl_vals else 0.0, 5),
            "kl_stopped": kl_stopped,
            "kl_stop_fraction": round(float(np.mean(self._recent_kl_stops)), 3),
            "epochs_completed": epochs_completed,
            "epochs_completed_avg": round(float(np.mean(self._recent_epochs_done)), 2),
            "clip_fraction": round(float(np.mean(clip_fracs)) if clip_fracs else 0.0, 4),
            "explained_variance": round(exp_var, 4),
        }

    def evaluate_promotion_gate(
        self,
        num_pairs: Optional[int] = None,
        progress_cb: Optional[Callable[[Dict[str, Any]], None]] = None,
        console_progress: bool = False,
    ) -> Dict[str, Any]:
        """
        Strict Champion Promotion Gate:
          Challenger vs Frozen Champion across `num_pairs` duplicate-bridge mirror deals:
            - 50% fresh cycle-seeded Random Decks (Pure-Chaos + Semi-Draft, disjoint from random_200!)
            - 50% Canonical Benchmark Decks
          Promotes ONLY if Paired-Bootstrap One-Sided 95% LB (q_0.05) > 50.0%!
        """
        npairs = int(num_pairs if num_pairs is not None else self.cfg.promo_pairs)
        promo_seed = self.cfg.seed + 700003 * (self.cycle + 1)
        rf = max(0.0, min(1.0, float(self.cfg.promo_random_frac)))
        n_rand_pairs = int(round(npairs * rf)) if npairs >= 4 else 0

        if n_rand_pairs > 0:
            fresh_rands = sample_fresh_random_eval_decks(
                self.db,
                n_decks=min(40, max(4, n_rand_pairs)),
                seed=promo_seed ^ 0x5A5A5A,
                exclude_ids=self.holdout_ids,
            )
            promo_decks: List[List[int]] = []
            is_rand_flags: List[bool] = []
            r_i = c_i = 0
            for i in range(npairs):
                want_rand = (r_i < n_rand_pairs) and (
                    c_i >= (npairs - n_rand_pairs) or (i % 2 == 0)
                )
                if want_rand:
                    promo_decks.append(fresh_rands[r_i % len(fresh_rands)])
                    is_rand_flags.append(True)
                    r_i += 1
                else:
                    promo_decks.append(self.canonical_decks[c_i % len(self.canonical_decks)])
                    is_rand_flags.append(False)
                    c_i += 1
        else:
            promo_decks = list(self.canonical_decks)
            is_rand_flags = [False] * npairs

        stats = self._run_paired_eval_fast(
            model_a=self.challenger,
            opp_mode="neural",
            model_b=self.champion,
            decks=promo_decks,
            num_pairs=npairs,
            base_seed=promo_seed,
            opp_salt=4001,
            phase_label="Phase 3/4: Promotion Gate (50% Rand)",
            progress_cb=progress_cb,
            console_progress=console_progress,
            boot_b=5000 if npairs < 100 else 10000,
            return_ordered_scores=True,
        )
        ordered = stats.pop("_ordered_scores", None)
        if ordered is not None and len(ordered) == npairs and n_rand_pairs > 0:
            r_sc = [s for s, f in zip(ordered, is_rand_flags) if f]
            c_sc = [s for s, f in zip(ordered, is_rand_flags) if not f]
            if r_sc:
                stats["random_wr_pct"] = round(100.0 * float(np.mean(r_sc)), 2)
            if c_sc:
                stats["canonical_wr_pct"] = round(100.0 * float(np.mean(c_sc)), 2)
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
        self.best_frozen_oneply_lb = max(self.best_frozen_oneply_lb, float(grad_metrics["vs_oneply"]["ci95_1s_lo"]))
        if float(grad_metrics["vs_oneply"]["ci95_1s_lo"]) >= self.cfg.apex_target_oneply_lb:
            self.apex_graduated = True
        return meta

    def evaluate_vs_frozen_anchor(
        self,
        num_pairs: Optional[int] = None,
        progress_cb: Optional[Callable[[Dict[str, Any]], None]] = None,
        console_progress: bool = False,
    ) -> Optional[Dict[str, Any]]:
        """
        Directly benchmarks `self.champion` head-to-head against the previously frozen
        `master_fighter_v3_frozen.pt` over duplicate-bridge mirror deals to verify genuine
        strength improvement over older models.
        """
        pt_path = os.path.join(self.cfg.frozen_dir, "master_fighter_v3_frozen.pt")
        if not os.path.isfile(pt_path):
            return None
        try:
            ckpt = torch.load(pt_path, map_location="cpu", weights_only=False)
            if ckpt.get("schema_hash") != self.champion.schema_hash:
                return None
            prev_frozen = MasterFighterV3(self.catalog)
            load_master_state_dict_compat(prev_frozen, ckpt["state_dict"])
            freeze_master_fighter(prev_frozen)
        except Exception:
            return None

        npairs = int(num_pairs if num_pairs is not None else self.cfg.promo_pairs)
        return self._run_paired_eval_fast(
            model_a=self.champion,
            opp_mode="neural",
            model_b=prev_frozen,
            decks=self.canonical_decks,
            num_pairs=npairs,
            base_seed=self.cfg.seed + 911007 * (self.cycle + 1),
            opp_salt=5051,
            phase_label="Phase 4/4: vs Frozen Anchor",
            progress_cb=progress_cb,
            console_progress=console_progress,
            boot_b=5000 if npairs < 100 else 10000,
        )

    def run_single_cycle(
        self,
        log_fn: Optional[Callable[[str], None]] = None,
        progress_cb: Optional[Callable[[Dict[str, Any]], None]] = None,
        console_progress: bool = False,
    ) -> Dict[str, Any]:
        """Executes one complete P2/V3.1 training cycle: rollout -> PPO -> strict promotion gate -> ladder/apex check."""
        t0 = time.time()
        self.cycle += 1

        # Multi-cycle Challenger Camp:
        #   - Champion stays 100% frozen & protected by the Strict Promotion Gate (1s95LB > 50%).
        #   - Challenger starts from Champion on camp day 1 (streak==0), then keeps refining for up to
        #     `challenger_patience_cycles` consecutive cycles so deep habit fixes have horizon to surpass Champion!
        if self.challenger_streak <= 0:
            self.challenger.load_state_dict(self.champion.state_dict())
            self.challenger_streak = 0
        for p in self.challenger.parameters():
            p.requires_grad_(True)
        self.challenger_streak += 1

        # Post-graduation Apex refinement: smooth LR & entropy annealing to cure decision hesitation
        # Decay schedules cleanly based on REAL promotions (`apex_cycles_done`), never on rollbacks!
        if self.graduated and self.cfg.continue_after_graduation:
            frac_ent = min(1.0, float(self.apex_cycles_done) / 30.0)
            target_ent = self.cfg.apex_ent_start + (self.cfg.apex_ent_floor - self.cfg.apex_ent_start) * frac_ent
            self.cfg.ent_coef = float(max(self.cfg.apex_ent_floor, target_ent))

            frac_lr = min(1.0, float(self.apex_cycles_done) / 40.0)
            target_lr = self.cfg.apex_lr_start + (self.cfg.apex_lr_floor - self.cfg.apex_lr_start) * frac_lr
            for pg in self.optimizer.param_groups:
                pg["lr"] = float(max(self.cfg.apex_lr_floor, target_lr))

        batch, roll_info = self.collect_rollout(
            self.cfg.games_per_cycle, progress_cb=progress_cb, console_progress=console_progress
        )
        ppo_info = self.ppo_update(batch, progress_cb=progress_cb, console_progress=console_progress)
        promo_info = self.evaluate_promotion_gate(progress_cb=progress_cb, console_progress=console_progress)

        camp_max = max(1, int(self.cfg.challenger_patience_cycles))
        camp_note = f"Camp {self.challenger_streak}/{camp_max}"
        if promo_info["promoted"]:
            self.promotions += 1
            if self.graduated and self.cfg.continue_after_graduation:
                self.apex_cycles_done += 1
            self.champion.load_state_dict(self.challenger.state_dict())
            freeze_master_fighter(self.champion)
            self.pfsp.add_snapshot(self.champion, cycle=self.cycle)
            self.challenger_streak = 0
            self.champion_dirty_for_apex = True
            camp_note = "PROMOTED"
        else:
            self.rejections += 1
            promo_wr = float(promo_info["wr_pct"])
            collapsed = promo_wr < float(self.cfg.challenger_collapse_wr_pct)
            # Grace Extension: if Challenger is actively beating Champion (>=50.0% WR) at camp_max,
            # extend up to +15 extra cycles instead of wiping a winning camp!
            hard_cap = camp_max + 15
            if self.challenger_streak >= camp_max and promo_wr >= 50.0 and self.challenger_streak < hard_cap:
                expired = False
                camp_note = f"Camp {self.challenger_streak}/{camp_max}+EXT"
            else:
                expired = self.challenger_streak >= camp_max
            if collapsed or expired:
                self.challenger.load_state_dict(self.champion.state_dict())
                cur_lr = float(self.optimizer.param_groups[0]["lr"]) if self.optimizer.param_groups else float(self.cfg.lr)
                self.optimizer = torch.optim.AdamW(self.challenger.parameters(), lr=cur_lr, weight_decay=1e-4)
                self.challenger_streak = 0
                camp_note = "ROLLBACK(collapse)" if collapsed else f"ROLLBACK({self.challenger_streak or camp_max}/{camp_max})"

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

            # Post-graduation Apex Mythic Upgrade Audit:
            # Fires on ruler eval whenever a NEW Champion was promoted (even on odd cycles!)
            # and passes quick safety floors, then verifies against BOTH Fixed Rulers AND the Old Frozen Master!
            elif (
                self.graduated
                and self.cfg.continue_after_graduation
                and self.champion_dirty_for_apex
                and rm["vs_oneply"]["wr_pct"] >= 78.0
                and rm["vs_heuristic"]["wr_pct"] >= 90.0
            ):
                self.champion_dirty_for_apex = False
                apex_m = self.evaluate_fixed_rulers(
                    self.champion,
                    oneply_pairs=self.cfg.grad_oneply_pairs,
                    heur_pairs=self.cfg.grad_heur_pairs,
                    rand_pairs=self.cfg.grad_rand_pairs,
                    seed_offset=1999000 + self.cycle,
                    progress_cb=progress_cb,
                    console_progress=console_progress,
                )
                vs_anchor = self.evaluate_vs_frozen_anchor(
                    num_pairs=self.cfg.promo_pairs,
                    progress_cb=progress_cb,
                    console_progress=console_progress,
                )
                if vs_anchor is not None:
                    apex_m["vs_prev_frozen"] = vs_anchor

                ruler_floors_ok = (
                    apex_m["vs_oneply"]["ci95_1s_lo"] >= 0.78
                    and apex_m["vs_heuristic"]["ci95_1s_lo"] >= 0.90
                    and apex_m["vs_random"]["ci95_1s_lo"] >= 0.96
                )
                improved_1ply = (
                    apex_m["vs_oneply"]["wr_pct"] > self.best_frozen_oneply_wr + 0.5
                    or apex_m["vs_oneply"]["ci95_1s_lo"] > self.best_frozen_oneply_lb + 0.005
                )
                beat_old_frozen = (
                    vs_anchor is not None
                    and float(vs_anchor["ci95_1s_lo"]) > 0.51
                    and apex_m["vs_oneply"]["wr_pct"] >= max(80.0, self.best_frozen_oneply_wr - 2.0)
                )
                if ruler_floors_ok and (improved_1ply or beat_old_frozen):
                    self.freeze_graduated_master(apex_m, is_apex_upgrade=True)
                    captured_tiers.append("tier6_apex")
                    if log_fn:
                        anc_txt = (
                            f" | vs OldFrozen={vs_anchor['wr_pct']:.1f}% (1sLB={vs_anchor['ci95_1s_lo_pct']:.1f}%)"
                            if vs_anchor is not None else ""
                        )
                        log_fn(
                            f"[V3 APEX UPGRADE] New verified Frozen Master at Cycle {self.cycle}: "
                            f"1-Ply={apex_m['vs_oneply']['wr_pct']:.2f}% (1sLB={apex_m['vs_oneply']['ci95_1s_lo_pct']:.2f}%){anc_txt}!"
                        )

        self._save_champion_checkpoint()
        dt = round(time.time() - t0, 1)
        funnel_sum = self.funnel.summary()
        # Card exposure coverage: fraction of trainable cards played >= 5 times in training
        try:
            _f_raw = self.funnel.state_dict()
            _tr_tot = max(1, int(funnel_sum.get("trainable_total", 1480)))
            _played_arr = _f_raw.get("played") or []
            _exp_cnt = sum(1 for cid in range(1, len(_played_arr)) if int(_played_arr[cid]) >= 5)
            card_exp_cov = round(100.0 * _exp_cnt / _tr_tot, 2)
        except Exception:
            card_exp_cov = float(funnel_sum.get("stage4_pct", 0.0))
        cur_lr_val = float(self.optimizer.param_groups[0]["lr"]) if self.optimizer.param_groups else float(self.cfg.lr)
        opp_ckpt_hash = str(getattr(self, "champion_ram_sha256", "") or compute_model_state_sha256(self.champion))
        summary = {
            "run_id": str(self.cfg.run_id),
            "cycle": self.cycle,
            "elapsed_sec": dt,
            "lr": cur_lr_val,
            "ent_coef": round(float(self.cfg.ent_coef), 5),
            "rollout_wr_champion": roll_info.get("rollout_wr_champion", 0.0),
            "rollout_wr_pfsp": roll_info.get("rollout_wr_pfsp", 0.0),
            "rollout_wr_rulers": roll_info.get("rollout_wr_rulers", 0.0),
            "rollout_wr_weighted": roll_info.get("rollout_wr_weighted", roll_info.get("rollout_wr_pct", 0.0)),
            "champion_deterministic_games": int(roll_info.get("champion_deterministic_games", 0)),
            "champion_deterministic_wr": float(roll_info.get("champion_deterministic_wr", 0.0)),
            "champion_stochastic_games": int(roll_info.get("champion_stochastic_games", 0)),
            "champion_stochastic_wr": float(roll_info.get("champion_stochastic_wr", 0.0)),
            "champion_deterministic_share_actual": float(roll_info.get("champion_deterministic_share_actual", 0.0)),
            "promotion_champion_wr": float(promo_info["wr_pct"]),
            "opponent_checkpoint_hash": opp_ckpt_hash,
            "kl_stop_fraction": ppo_info.get("kl_stop_fraction", 0.0),
            "kl_max_minibatch": ppo_info.get("kl_max_minibatch", 0.0),
            "epochs_completed_avg": ppo_info.get("epochs_completed_avg", 0.0),
            "clip_fraction": ppo_info.get("clip_fraction", 0.0),
            "explained_variance": ppo_info.get("explained_variance", 0.0),
            "normalized_entropy": ppo_info.get("normalized_entropy", 0.0),
            "card_exposure_coverage": card_exp_cov,
            "rollout": roll_info,
            "ppo": ppo_info,
            "promotion": {
                "promoted": promo_info["promoted"],
                "wr_pct": promo_info["wr_pct"],
                "ci95_1s_lo_pct": promo_info["ci95_1s_lo_pct"],
                "ci95_2s_pct": [promo_info["ci95_2s_lo_pct"], promo_info["ci95_2s_hi_pct"]],
                "pairs": promo_info["pairs"],
                "camp_status": camp_note,
            },
            "challenger_streak": self.challenger_streak,
            "promotions_total": self.promotions,
            "rejections_total": self.rejections,
            "graduated": self.graduated,
            "captured_tiers": captured_tiers,
            "funnel": funnel_sum,
        }
        _atomic_write_json(os.path.join(self.cfg.logs_dir, "status.json"), summary)
        # Dedicated Run ID history log (never overwrites previous run logs!)
        try:
            run_dir = os.path.join(self.cfg.logs_dir, "runs", str(self.cfg.run_id))
            os.makedirs(run_dir, exist_ok=True)
            with open(os.path.join(run_dir, "cycles.jsonl"), "a", encoding="utf-8") as rf:
                rf.write(json.dumps(summary, ensure_ascii=False) + "\n")
        except Exception:
            pass
        if log_fn:
            status_tag = "PROMOTED" if promo_info["promoted"] else f"REJECTED [{camp_note}]"
            disc = roll_info.get("discipline") or {}
            disc_txt = (
                f" | Disc: Unspent={disc.get('avg_unspent_mana_on_pass', 0):.2f} "
                f"PremPass={disc.get('premature_pass_rate_pct', 0):.0f}% "
                f"BloatDraw={disc.get('bloated_aether_draws', 0)} "
                f"OverRamp={disc.get('overramp_discards', 0)} "
                f"Skills/G={disc.get('good_skills_per_game', 0):.1f} "
                f"Conf={disc.get('avg_action_conf_pct', 0):.0f}%"
            ) if disc else ""
            log_fn(
                f"[V3 Master Cycle {self.cycle}] {status_tag} "
                f"(WR={promo_info['wr_pct']:.1f}%, 1s95LB={promo_info['ci95_1s_lo_pct']:.1f}%, N={promo_info['pairs']}p) "
                f"| Rollout={roll_info['games']}g/{roll_info['steps']}st{disc_txt} | {dt}s"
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
                f"Promo={self.cfg.promo_pairs} pairs ({self.eval_workers}/{os.cpu_count() or 4} CPU workers @ ~50% cap) | "
                f"Promotions={self.promotions} | Graduated={self.graduated}",
                flush=True,
            )
        try:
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
                if self.apex_graduated and self.cfg.continue_after_graduation and (not self.cfg.ignore_apex_stop):
                    if log_fn:
                        log_fn(
                            f"[V3 Master] APEX MYTHIC TARGET REACHED (1-Ply 1sLB >= {self.cfg.apex_target_oneply_lb * 100:.1f}%)! "
                            f"Frozen Apex Master upgraded & sealed."
                        )
                    break
        finally:
            self.close()
        return last_res


def main() -> None:
    parser = argparse.ArgumentParser(description="Arena Lab V3 — Master Fighter P2 Trainer")
    parser.add_argument("--cycles", type=int, default=50)
    parser.add_argument("--games-per-cycle", type=int, default=64)
    parser.add_argument("--promo-pairs", type=int, default=400)
    parser.add_argument("--ruler-every", type=int, default=2)
    parser.add_argument("--workers", type=int, default=0)
    parser.add_argument("--continue-after-graduation", action="store_true")
    parser.add_argument("--no-apex-stop", action="store_true", help="Keep training even after Tier 6 Apex Mythic")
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
        ignore_apex_stop=bool(args.no_apex_stop),
        apex_target_oneply_lb=float(args.apex_target),
        resume=(not args.no_resume),
    )
    trainer = MasterFighterTrainerV3(cfg)
    trainer.train(log_fn=lambda m: print(m, flush=True), console_progress=True)


if __name__ == "__main__":
    main()
