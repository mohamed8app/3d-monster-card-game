# -*- coding: utf-8 -*-
"""
Headless CPU-safe match runner & Smart Matchup Advisor for Arena_Lab_V2.
Runs exact N matches between any two selected models from the 40-model roster,
performing PPO & Neural Drafter updates automatically in the background.
"""

from __future__ import annotations

import ctypes
import os
import shutil
import sys
import threading
import time
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Tuple

import numpy as np
import torch

from engine.ai_brain import ModelBrain, StepBuffer
from engine.battle_engine import BattleEngine
from engine.card_model import CardDB, get_card_db
from engine.iq_evaluator import (
    DEFAULT_RELIABLE_EVAL_GAMES,
    IQ_EVAL_VERSION,
    SmartHeuristicPlayer,
    ensure_canonical_decks,
    evaluate_head_to_head_paired,
    evaluate_single_model_iq,
    load_iq_audit_cache_entry,
    load_model_brain_and_deck,
    model_files_signature,
    upsert_iq_audit_cache_models,
)
from engine.roster_40 import (
    ROSTER_40,
    build_legal_card_mask,
    compute_match_reward,
    get_model_spec,
)
from .stats_store import StatsStore, _atomic_write_json, _read_json

CPU_PRESETS: Dict[str, Dict[str, Any]] = {
    "Quiet (35% CPU)": {"threads": 1, "match_sleep": 0.006, "batch_sleep": 0.04},
    "Balanced (55% CPU)": {"threads": 1, "match_sleep": 0.0, "batch_sleep": 0.005},
    "Fast (75% CPU)": {"threads": 2, "match_sleep": 0.0, "batch_sleep": 0.0},
}


def apply_cpu_safety(preset_name: str = "Balanced (55% CPU)") -> Tuple[int, float, float]:
    """
    Configures PyTorch thread count (1-2 threads avoids OpenMP sync overhead on tiny 1x220 MLP,
    running +58% faster than 8 threads while keeping CPU cool!).
    """
    cfg = CPU_PRESETS.get(preset_name, CPU_PRESETS["Balanced (55% CPU)"])
    threads = int(cfg.get("threads", 1))
    torch.set_num_threads(threads)
    try:
        torch.set_num_interop_threads(1)
    except RuntimeError:
        pass

    # Lower process priority gently on Windows (BELOW_NORMAL_PRIORITY_CLASS = 0x00004000)
    if sys.platform.startswith("win"):
        try:
            handle = ctypes.windll.kernel32.GetCurrentProcess()
            ctypes.windll.kernel32.SetPriorityClass(handle, 0x00004000)
        except Exception:
            pass

    return threads, float(cfg["match_sleep"]), float(cfg["batch_sleep"])


@dataclass
class MatchupSuggestion:
    model_a_id: str
    model_b_id: str
    tag: str
    reason: str


def suggest_matchups(store: StatsStore, limit: int = 6) -> List[MatchupSuggestion]:
    """
    Inspects all 40 models and suggests high-value matchups (advice only — user decides!).
    Prioritizes:
      1. Warm-Start Foundation check (if no Free models trained yet)
      2. Untrained / low-experience models (< 50 matches) paired cleanly
      3. Struggling models (< 40% WR) paired against close-ELO peers
      4. Champion stress-tests (top ELO vs runner-up / counter)
    """
    store.reload()
    recs = list(store.roster.values())
    suggestions: List[MatchupSuggestion] = []
    used_pairs: set = set()

    def add_sug(a: str, b: str, tag: str, reason: str) -> None:
        if a == b:
            return
        pair = tuple(sorted((a, b)))
        if pair in used_pairs:
            return
        used_pairs.add(pair)
        suggestions.append(MatchupSuggestion(a, b, tag, reason))

    # 1. Check if Free_01 / Free_02 need initial Warm-Start foundation
    f1 = store.roster["free_01"]
    f2 = store.roster["free_02"]
    if f1["matches"] < 200 and f2["matches"] < 200:
        add_sug(
            "free_01", "free_02", "WARM-START SEED",
            f"Train Free_01 ({f1['matches']}m) vs Free_02 ({f2['matches']}m) for 500 matches, "
            f"then click 'Set as Warm-Start Base' so all 38 other models start smart!",
        )

    # 2. Untrained or very low-experience models (< 50 matches)
    low_exp = [r for r in recs if r["matches"] < 50]
    low_exp.sort(key=lambda r: (r["matches"], r["category"], r["model_id"]))
    for i in range(0, len(low_exp) - 1, 2):
        if len(suggestions) >= limit - 2:
            break
        a, b = low_exp[i], low_exp[i + 1]
        add_sug(
            a["model_id"], b["model_id"], "LOW EXPERIENCE",
            f"Both need early training: {a['display_name']} ({a['matches']}m) vs {b['display_name']} ({b['matches']}m).",
        )

    # 3. Struggling trained models (< 42% WR with >= 30 matches)
    weak = [
        r for r in recs
        if r["matches"] >= 30 and (r["wins"] / max(1, r["matches"])) < 0.42
    ]
    weak.sort(key=lambda r: (r["wins"] / max(1, r["matches"]), r["elo"]))
    trained = [r for r in recs if r["matches"] >= 30]
    for w in weak:
        if len(suggestions) >= limit - 1:
            break
        # Find closest ELO sparring partner slightly above them
        peers = [p for p in trained if p["model_id"] != w["model_id"]]
        if not peers:
            continue
        peers.sort(key=lambda p: abs(p["elo"] - (w["elo"] + 25.0)))
        partner = peers[0]
        wr = 100.0 * w["wins"] / max(1, w["matches"])
        add_sug(
            w["model_id"], partner["model_id"], "RECOVERY SPARRING",
            f"{w['display_name']} has low win rate ({wr:.1f}%, ELO {w['elo']:.0f}); "
            f"spar against {partner['display_name']} (ELO {partner['elo']:.0f}).",
        )

    # 4. Top-ELO Champion showdown
    if len(trained) >= 2:
        by_elo = sorted(trained, key=lambda r: r["elo"], reverse=True)
        c1, c2 = by_elo[0], by_elo[1]
        add_sug(
            c1["model_id"], c2["model_id"], "CHAMPION CLASH",
            f"Top ELO test: {c1['display_name']} ({c1['elo']:.0f}) vs {c2['display_name']} ({c2['elo']:.0f}).",
        )

    # 5. Cross-category balance check fallback if still under limit
    if len(suggestions) < limit:
        by_m = sorted(recs, key=lambda r: r["matches"])
        for i in range(0, len(by_m) - 1, 2):
            if len(suggestions) >= limit:
                break
            a, b = by_m[i], by_m[i + 1]
            add_sug(
                a["model_id"], b["model_id"], "EXPERIENCE BOOST",
                f"Least trained pair: {a['display_name']} ({a['matches']}m) vs {b['display_name']} ({b['matches']}m).",
            )

    return suggestions[:limit]


def pick_next_auto_league_pair(
    store: StatsStore,
    scope: str = "All",
    last_pair: Optional[Tuple[str, str]] = None,
) -> Tuple[str, str]:
    """
    Selects the next optimal training pair for Perpetual Auto-League mode:
      1. Picks the least-experienced model (fewest matches) in the chosen pool as Model A.
      2. Picks Model B from the lowest-experience cohort (preferring close ELO + avoiding repeating `last_pair`)
         so all 40 models climb evenly together against diverse opponents up to 1,000,000+ matches!
    """
    store.reload()
    pool = [
        r for r in store.roster.values()
        if scope == "All" or r["category"] == scope
    ]
    if len(pool) < 2:
        pool = list(store.roster.values())

    # Sort primarily by fewest matches, with small tie-break noise so order rotates fairly
    rng = np.random.default_rng()
    pool.sort(key=lambda r: (r["matches"], float(rng.random())))
    rec_a = pool[0]

    # Candidate opponents: bottom 6 least-experienced peers (excluding A)
    others = [r for r in pool[1:]]
    candidates = others[: min(6, len(others))]

    # Prefer not repeating the exact same pair back-to-back, and favor close ELO for strongest RL gradient
    prev_set = set(last_pair) if last_pair else set()
    fresh_cands = [r for r in candidates if {rec_a["model_id"], r["model_id"]} != prev_set]
    pick_from = fresh_cands if fresh_cands else candidates
    pick_from.sort(key=lambda r: (r["matches"] - rec_a["matches"]) * 0.5 + abs(r["elo"] - rec_a["elo"]) * 0.05 + float(rng.random()) * 15.0)
    rec_b = pick_from[0]
    return rec_a["model_id"], rec_b["model_id"]


def run_match_session(
    model_a_id: str,
    model_b_id: str,
    num_matches: int,
    cpu_preset: str = "Balanced (55% CPU)",
    use_warm_start: bool = True,
    batch_size: int = 16,
    stop_event: Optional[threading.Event] = None,
    progress_cb: Optional[Callable[[int, int, Dict[str, Any]], None]] = None,
    batch_flush_cb: Optional[Callable[[int], None]] = None,
    db: Optional[CardDB] = None,
    store: Optional[StatsStore] = None,
    record_logs: bool = True,
    freeze_b: bool = False,
) -> Dict[str, Any]:
    """
    Runs `num_matches` between Model A and Model B with automatic background PPO + Drafter updates.
    Zero live charts or heavy I/O during play; saves checkpoints atomically per batch.
    When `record_logs=False` (IQ Catch-Up League), updates & saves ONLY neural weights/decks (`brain.pt`
    & `settled_deck.json`) without recording match history, roster W/L/ELO, or card balance stats!
    When `freeze_b=True`, Model B acts as a frozen Smart Teacher (only Model A updates & saves).
    """
    t0 = time.perf_counter()
    db = db if db is not None else get_card_db()
    store = store if store is not None else StatsStore()
    store.reload()

    from engine import ai_brain

    old_saved_dir = ai_brain.SAVED_MODELS_DIR
    ai_brain.SAVED_MODELS_DIR = store.saved_models_dir
    try:
        return _run_match_session_inner(
            model_a_id=model_a_id,
            model_b_id=model_b_id,
            num_matches=num_matches,
            cpu_preset=cpu_preset,
            use_warm_start=use_warm_start,
            batch_size=batch_size,
            stop_event=stop_event,
            progress_cb=progress_cb,
            batch_flush_cb=batch_flush_cb,
            db=db,
            store=store,
            record_logs=record_logs,
            freeze_b=freeze_b,
            t0=t0,
        )
    finally:
        ai_brain.SAVED_MODELS_DIR = old_saved_dir


def _run_match_session_inner(
    *,
    model_a_id: str,
    model_b_id: str,
    num_matches: int,
    cpu_preset: str,
    use_warm_start: bool,
    batch_size: int,
    stop_event: Optional[threading.Event],
    progress_cb: Optional[Callable[[int, int, Dict[str, Any]], None]],
    batch_flush_cb: Optional[Callable[[int], None]],
    db: CardDB,
    store: StatsStore,
    record_logs: bool,
    freeze_b: bool,
    t0: float,
) -> Dict[str, Any]:

    threads, match_sleep, batch_sleep = apply_cpu_safety(cpu_preset)
    spec_a = get_model_spec(model_a_id)
    spec_b = get_model_spec(model_b_id)
    mirror = (model_a_id == model_b_id)

    brain_a = ModelBrain.load_or_create(model_a_id, db, use_warm_start=use_warm_start)
    brain_b = brain_a if mirror else ModelBrain.load_or_create(model_b_id, db, use_warm_start=use_warm_start)

    engine = BattleEngine(db=db)
    np_rng = np.random.default_rng()

    # Batch buffers (automatically updated every `batch_size` matches in the background)
    bufs_a: List[StepBuffer] = []
    bufs_b: List[StepBuffer] = []
    decks_a_batch: List[List[int]] = []
    decks_b_batch: List[List[int]] = []
    played_a_batch: List[List[int]] = []
    played_b_batch: List[List[int]] = []
    drawn_a_batch: List[List[int]] = []
    drawn_b_batch: List[List[int]] = []
    wasted_a_batch: List[Dict[int, int]] = []
    wasted_b_batch: List[Dict[int, int]] = []
    rews_a_batch: List[float] = []
    rews_b_batch: List[float] = []
    pending_history: List[str] = []

    wins_a = 0
    wins_b = 0
    draws = 0
    style_sum_a = 0.0
    style_sum_b = 0.0
    turns_sum = 0
    completed = 0

    def _calc_temp(matches_done: int) -> float:
        # Smooth exploration annealing across 0..5,000+ matches (1.15 -> 0.50)
        return float(max(0.50, 1.15 - min(0.65, matches_done / 4500.0)))

    temp_a = _calc_temp(brain_a.matches_trained)
    temp_b = _calc_temp(brain_b.matches_trained)
    last_vloss_a = 0.0
    last_vloss_b = 0.0
    last_focus_a = 0.0
    last_focus_b = 0.0

    def _get_excl(mid: str, cat: str) -> Optional[set]:
        if cat == "Free":
            return store.get_free10_excluded_ids(mid)
        return None

    def _refresh_masks() -> Tuple[np.ndarray, np.ndarray]:
        return (
            build_legal_card_mask(spec_a, db, free_excluded_ids=_get_excl(model_a_id, spec_a.category)),
            build_legal_card_mask(spec_b, db, free_excluded_ids=_get_excl(model_b_id, spec_b.category)),
        )

    mask_a, mask_b = _refresh_masks()
    last_focus_a = brain_a.drafter.focus_score(mask_a)
    last_focus_b = brain_b.drafter.focus_score(mask_b)

    batch_counter = 0

    def _flush_batch(force_heavy: bool = False) -> None:
        nonlocal mask_a, mask_b, temp_a, temp_b, last_vloss_a, last_vloss_b, last_focus_a, last_focus_b, batch_counter
        if not decks_a_batch:
            return
        batch_counter += 1
        # Update Model A Fighter & Drafter (with Played-Card Credit Weighting)
        if mirror:
            st_a = brain_a.ppo_update(bufs_a + bufs_b)
            brain_a.drafter.update(
                decks_a_batch + decks_b_batch,
                rews_a_batch + rews_b_batch,
                mask_a,
                batch_played_ids=played_a_batch + played_b_batch,
                batch_drawn_ids=drawn_a_batch + drawn_b_batch,
                batch_wasted_opps=wasted_a_batch + wasted_b_batch,
            )
            brain_a.matches_trained += len(decks_a_batch)
            last_vloss_a = last_vloss_b = st_a["value_loss"]
            last_focus_a = last_focus_b = brain_a.drafter.focus_score(mask_a)
            settled_a = brain_a.drafter.build_deck(mask_a, spec_a.required_card_id, deterministic=True)
            if record_logs:
                store.set_settled_deck(model_a_id, settled_a, warm_started=brain_a.warm_started)
            elif model_a_id.startswith("free_"):
                store.free10_decks[model_a_id] = [int(cid) for cid in settled_a]
            brain_a.save()
            brain_a.save_settled_deck_file(settled_a)
        else:
            st_a = brain_a.ppo_update(bufs_a)
            brain_a.drafter.update(
                decks_a_batch,
                rews_a_batch,
                mask_a,
                batch_played_ids=played_a_batch,
                batch_drawn_ids=drawn_a_batch,
                batch_wasted_opps=wasted_a_batch,
            )
            brain_a.matches_trained += len(decks_a_batch)
            last_vloss_a = st_a["value_loss"]
            last_focus_a = brain_a.drafter.focus_score(mask_a)
            # Export A's settled deck first so if both are Free-10, B excludes A's settled cards!
            settled_a = brain_a.drafter.build_deck(mask_a, spec_a.required_card_id, deterministic=True)
            if record_logs:
                store.set_settled_deck(model_a_id, settled_a, warm_started=brain_a.warm_started)
            elif model_a_id.startswith("free_"):
                store.free10_decks[model_a_id] = [int(cid) for cid in settled_a]
            brain_a.save()
            brain_a.save_settled_deck_file(settled_a)

            if not freeze_b:
                if spec_b.category == "Free":
                    mask_b = build_legal_card_mask(
                        spec_b, db, free_excluded_ids=store.get_free10_excluded_ids(model_b_id)
                    )
                st_b = brain_b.ppo_update(bufs_b)
                brain_b.drafter.update(
                    decks_b_batch,
                    rews_b_batch,
                    mask_b,
                    batch_played_ids=played_b_batch,
                    batch_drawn_ids=drawn_b_batch,
                    batch_wasted_opps=wasted_b_batch,
                )
                brain_b.matches_trained += len(decks_b_batch)
                last_vloss_b = st_b["value_loss"]
                last_focus_b = brain_b.drafter.focus_score(mask_b)
                settled_b = brain_b.drafter.build_deck(mask_b, spec_b.required_card_id, deterministic=True)
                if record_logs:
                    store.set_settled_deck(model_b_id, settled_b, warm_started=brain_b.warm_started)
                elif model_b_id.startswith("free_"):
                    store.free10_decks[model_b_id] = [int(cid) for cid in settled_b]
                brain_b.save()
                brain_b.save_settled_deck_file(settled_b)

        if record_logs:
            store.save_all(include_heavy=(force_heavy or (batch_counter % 4 == 0)))
            store.flush_history(pending_history)
        if batch_flush_cb is not None:
            batch_flush_cb(completed)

        bufs_a.clear()
        bufs_b.clear()
        decks_a_batch.clear()
        decks_b_batch.clear()
        played_a_batch.clear()
        played_b_batch.clear()
        drawn_a_batch.clear()
        drawn_b_batch.clear()
        wasted_a_batch.clear()
        wasted_b_batch.clear()
        rews_a_batch.clear()
        rews_b_batch.clear()
        mask_a, mask_b = _refresh_masks()
        temp_a = _calc_temp(brain_a.matches_trained)
        temp_b = _calc_temp(brain_b.matches_trained)

        if batch_sleep > 0.0:
            time.sleep(batch_sleep)

    for m_idx in range(1, num_matches + 1):
        if stop_event is not None and stop_event.is_set():
            break

        # Draft 40-card decks (guaranteeing zero overlap if both A and B are Free-10!)
        deck_a = brain_a.drafter.build_deck(
            mask_a, spec_a.required_card_id, deterministic=False, temperature=temp_a, rng=np_rng
        )
        if spec_a.category == "Free" and spec_b.category == "Free" and not mirror:
            # Also exclude deck_a's live cards during this match so A and B never share cards even on Match #1!
            live_ex_b = store.get_free10_excluded_ids(model_b_id) | set(deck_a)
            live_mask_b = build_legal_card_mask(spec_b, db, free_excluded_ids=live_ex_b)
        else:
            live_mask_b = mask_b

        deck_b = brain_b.drafter.build_deck(
            live_mask_b, spec_b.required_card_id, deterministic=False, temperature=temp_b, rng=np_rng
        )

        # Play 1 full battle with Dense Tactical Step Shaping (turn-by-turn error credit!)
        engine.reset(deck_a, deck_b)
        sb0 = StepBuffer()
        sb1 = StepBuffer()
        step_guard = 0

        while not engine.done and step_guard < 1600:
            side = engine.active
            opp_side = 1 - side
            obs = engine.get_obs(side)
            lmask = engine.get_legal_mask(side)
            brain = brain_a if side == 0 else brain_b
            act, lp, val = brain.select_action(obs, lmask, deterministic=False)

            pre_my_hp = engine.players[side].hp
            pre_op_hp = engine.players[opp_side].hp
            pre_kills = engine.players[side].telemetry.monsters_killed
            pre_my_b = engine.players[side].board_count()

            engine.step(act)

            # Small dense tactical shaping (always bounded well below +/-1.0 Win/Loss!)
            d_op_hp = pre_op_hp - engine.players[opp_side].hp
            d_my_hp = engine.players[side].hp - pre_my_hp
            d_kills = engine.players[side].telemetry.monsters_killed - pre_kills
            d_board = engine.players[side].board_count() - pre_my_b
            step_r = (0.0018 * d_op_hp) + (0.0012 * d_my_hp) + (0.012 * d_kills) + (0.004 * max(0, d_board))
            if step_r > 0.06:
                step_r = 0.06
            elif step_r < -0.06:
                step_r = -0.06

            (sb0 if side == 0 else sb1).add(obs, lmask, act, lp, val, step_reward=step_r)
            step_guard += 1

        if not engine.done:
            # Failsafe guard if ever reached
            w = 0 if engine.players[0].hp > engine.players[1].hp else (1 if engine.players[1].hp > engine.players[0].hp else -1)
            engine._finish(w, "StepGuard")

        res = engine.get_result()
        rew_a, st_a = compute_match_reward(spec_a, res, 0)
        rew_b, st_b = compute_match_reward(spec_b, res, 1)
        sb0.finalize_match(rew_a)
        sb1.finalize_match(rew_b)

        bufs_a.append(sb0)
        bufs_b.append(sb1)
        decks_a_batch.append(deck_a)
        decks_b_batch.append(deck_b)
        played_a_batch.append(list(res.telemetry[0].cards_played_ids))
        played_b_batch.append(list(res.telemetry[1].cards_played_ids))
        drawn_a_batch.append(list(res.telemetry[0].cards_drawn_ids))
        drawn_b_batch.append(list(res.telemetry[1].cards_drawn_ids))
        wasted_a_batch.append(dict(res.telemetry[0].cards_opp_wasted))
        wasted_b_batch.append(dict(res.telemetry[1].cards_opp_wasted))
        rews_a_batch.append(rew_a)
        rews_b_batch.append(rew_b)

        if record_logs:
            store.record_match(model_a_id, model_b_id, res, (st_a, st_b), pending_history)

        completed += 1
        turns_sum += res.turns
        style_sum_a += st_a
        style_sum_b += st_b
        if res.winner == 0:
            wins_a += 1
        elif res.winner == 1:
            wins_b += 1
        else:
            draws += 1

        if len(decks_a_batch) >= batch_size:
            _flush_batch()

        if progress_cb is not None and (completed % 2 == 0 or completed == num_matches):
            elapsed = max(0.01, time.perf_counter() - t0)
            progress_cb(
                completed,
                num_matches,
                {
                    "wins_a": wins_a,
                    "wins_b": wins_b,
                    "draws": draws,
                    "avg_turns": turns_sum / completed,
                    "avg_style_a": style_sum_a / completed,
                    "avg_style_b": style_sum_b / completed,
                    "matches_per_sec": completed / elapsed,
                    "elapsed_sec": elapsed,
                    "threads": threads,
                    "v_loss_a": last_vloss_a,
                    "v_loss_b": last_vloss_b,
                    "focus_a": last_focus_a,
                    "focus_b": last_focus_b,
                    "temp_a": temp_a,
                    "temp_b": temp_b,
                },
            )

        if match_sleep > 0.0:
            time.sleep(match_sleep)

    # Always flush any remaining partial batch + heavy card stats cleanly!
    _flush_batch(force_heavy=True)
    if record_logs:
        store.save_all(include_heavy=True)

    elapsed = max(0.01, time.perf_counter() - t0)
    return {
        "model_a_id": model_a_id,
        "model_b_id": model_b_id,
        "completed": completed,
        "requested": num_matches,
        "stopped_early": bool(stop_event is not None and stop_event.is_set() and completed < num_matches),
        "wins_a": wins_a,
        "wins_b": wins_b,
        "draws": draws,
        "win_rate_a": (100.0 * wins_a / max(1, completed)),
        "win_rate_b": (100.0 * wins_b / max(1, completed)),
        "avg_turns": turns_sum / max(1, completed),
        "avg_style_a": style_sum_a / max(1, completed),
        "avg_style_b": style_sum_b / max(1, completed),
        "elapsed_sec": elapsed,
        "matches_per_sec": completed / elapsed,
        "threads": threads,
        "warm_started_a": brain_a.warm_started,
        "warm_started_b": brain_b.warm_started,
    }


# ======================================================================
# Mandatory Fair Round-Robin League (Berger Schedule + Crash-Proof Resume)
# ======================================================================
def league_state_path(store_or_logs_dir: Any) -> str:
    logs_dir = (
        store_or_logs_dir.logs_dir
        if hasattr(store_or_logs_dir, "logs_dir")
        else str(store_or_logs_dir)
    )
    return os.path.join(logs_dir, "league_state.json")


def load_league_state(store_or_logs_dir: Any) -> Dict[str, Any]:
    path = league_state_path(store_or_logs_dir)
    data = _read_json(path, {})
    return data if isinstance(data, dict) else {}


def save_league_state(store_or_logs_dir: Any, state: Dict[str, Any]) -> None:
    path = league_state_path(store_or_logs_dir)
    _atomic_write_json(path, state, compact=False)


def clear_league_state(store_or_logs_dir: Any) -> None:
    for p in (league_state_path(store_or_logs_dir), league_state_path(store_or_logs_dir) + ".bak"):
        if os.path.isfile(p):
            try:
                os.remove(p)
            except Exception:
                pass


def build_berger_schedule(
    model_ids: Optional[List[str]] = None,
    season: int = 1,
) -> List[Tuple[int, str, str]]:
    """
    Generates an exact, deterministic Berger Circle Round-Robin schedule for `N` models.
    For N=42 (even):
      - 41 rounds x 21 pairs = 861 unique unordered pairs per full season (0 byes).
      - Every model meets every other model exact once per season.
      - Side 0 / Side 1 order alternates symmetrically so Free-10 live drafting & A/B order is fair.
      - Deterministic per-season seeded permutation ensures identical reconstruction after crashes.
    Returns list of `(round_idx_0based, model_a_id, model_b_id)`.
    """
    ids = list(model_ids) if model_ids is not None else [m.model_id for m in ROSTER_40]
    rng = np.random.default_rng(42000 + int(season))
    perm = rng.permutation(len(ids))
    ordered: List[Optional[str]] = [ids[int(i)] for i in perm]
    if len(ordered) % 2 == 1:
        ordered.append(None)

    n = len(ordered)
    num_rounds = n - 1
    half = n // 2
    fixed = ordered[0]
    ring = ordered[1:]
    schedule: List[Tuple[int, str, str]] = []

    for r in range(num_rounds):
        arr = [fixed] + ring
        for k in range(half):
            u = arr[k]
            v = arr[n - 1 - k]
            if u is not None and v is not None:
                if (r + k + season) % 2 == 0:
                    schedule.append((r, u, v))
                else:
                    schedule.append((r, v, u))
        ring = [ring[-1]] + ring[:-1]

    return schedule


def _init_fresh_league_state(
    target_matches: int,
    block_n: int,
    cpu_preset: str,
    season: int = 1,
) -> Dict[str, Any]:
    sched = build_berger_schedule(season=season)
    round_idx, ma, mb = sched[0]
    return {
        "mode": "fair_round_robin",
        "version": 1,
        "status": "running",
        "use_warm_start": False,
        "target_matches": int(target_matches),
        "block_n": int(max(1, block_n)),
        "cpu_preset": str(cpu_preset),
        "season": int(season),
        "round_idx": int(round_idx),
        "pair_index": 0,
        "total_pairs_in_season": len(sched),
        "total_rounds_in_season": max((r for r, _, _ in sched), default=0) + 1,
        "pair_matches_done": 0,
        "league_matches_done": 0,
        "current_pair": [ma, mb],
        "total_models": len(ROSTER_40),
        "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    }


def run_mandatory_fair_league(
    target_matches: int = 500_000,
    block_n: int = 32,
    cpu_preset: str = "Balanced (55% CPU)",
    stop_event: Optional[threading.Event] = None,
    progress_cb: Optional[Callable[[Dict[str, Any]], None]] = None,
    pair_done_cb: Optional[Callable[[Dict[str, Any], Dict[str, Any]], None]] = None,
    batch_size: int = 16,
    db: Optional[CardDB] = None,
    store: Optional[StatsStore] = None,
    resume_if_exists: bool = True,
) -> Dict[str, Any]:
    """
    Runs the Mandatory Fair Round-Robin League across all 42 models with:
      - `use_warm_start=False` strictly enforced (equal fresh-start fairness)
      - Deterministic Berger Circle schedule (41 rounds x 21 pairs = 861 pairs/season)
      - Atomic `logs/league_state.json` checkpointing on every 16-match batch flush
      - Automatic exact mid-pair resume after crashes, power loss, or user pause.
    """
    db = db if db is not None else get_card_db()
    store = store if store is not None else StatsStore()
    store.reload()

    block_n = max(1, int(block_n))
    target_matches = max(0, int(target_matches))

    existing = load_league_state(store) if resume_if_exists else {}
    resumed = False
    if existing and existing.get("mode") == "fair_round_robin" and existing.get("total_models") == len(ROSTER_40):
        state = dict(existing)
        state["block_n"] = block_n
        state["target_matches"] = target_matches
        state["cpu_preset"] = str(cpu_preset)
        state["use_warm_start"] = False
        resumed = True
    else:
        state = _init_fresh_league_state(target_matches, block_n, cpu_preset, season=1)

    if target_matches > 0 and int(state.get("league_matches_done", 0)) >= target_matches:
        state["status"] = "completed"
        state["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
        save_league_state(store, state)
        return {
            "status": "completed",
            "already_reached": True,
            "resumed": resumed,
            "league_matches_done": int(state["league_matches_done"]),
            "target_matches": target_matches,
            "season": int(state["season"]),
            "pair_index": int(state["pair_index"]),
            "pair_matches_done": int(state["pair_matches_done"]),
            "pairs_finished_in_run": 0,
            "matches_run_this_call": 0,
        }

    state["status"] = "running"
    state["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    save_league_state(store, state)

    pairs_finished_in_run = 0
    matches_run_this_call = 0

    while True:
        if stop_event is not None and stop_event.is_set():
            state["status"] = "paused"
            state["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
            save_league_state(store, state)
            break

        if target_matches > 0 and int(state["league_matches_done"]) >= target_matches:
            state["status"] = "completed"
            state["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
            save_league_state(store, state)
            break

        season = max(1, int(state.get("season", 1)))
        sched = build_berger_schedule(season=season)
        pair_index = int(state.get("pair_index", 0))
        if pair_index >= len(sched):
            season += 1
            pair_index = 0
            sched = build_berger_schedule(season=season)
            state["season"] = season
            state["pair_index"] = 0
            state["pair_matches_done"] = 0

        round_idx, ma, mb = sched[pair_index]
        total_rounds = max((r for r, _, _ in sched), default=0) + 1
        base_pair_done = max(0, int(state.get("pair_matches_done", 0)))
        if base_pair_done >= block_n:
            # Saved right at pair boundary -> advance cleanly before next run
            pair_index += 1
            base_pair_done = 0
            if pair_index >= len(sched):
                season += 1
                pair_index = 0
                sched = build_berger_schedule(season=season)
            round_idx, ma, mb = sched[pair_index]
            state["season"] = season
            state["round_idx"] = round_idx
            state["pair_index"] = pair_index
            state["pair_matches_done"] = 0

        remaining_in_pair = block_n - base_pair_done
        if target_matches > 0:
            remaining_to_target = target_matches - int(state["league_matches_done"])
            req = min(remaining_in_pair, max(0, remaining_to_target))
        else:
            req = remaining_in_pair

        if req <= 0:
            state["status"] = "completed"
            state["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
            save_league_state(store, state)
            break

        base_league_done = int(state["league_matches_done"])
        state["round_idx"] = int(round_idx)
        state["total_pairs_in_season"] = len(sched)
        state["total_rounds_in_season"] = total_rounds
        state["current_pair"] = [ma, mb]
        state["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
        save_league_state(store, state)

        def _on_batch_flush(pair_completed_now: int) -> None:
            state["pair_matches_done"] = base_pair_done + int(pair_completed_now)
            state["league_matches_done"] = base_league_done + int(pair_completed_now)
            state["status"] = "running"
            state["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
            save_league_state(store, state)

        def _on_pair_progress(done_now: int, _req_n: int, pair_info: Dict[str, Any]) -> None:
            if progress_cb is None:
                return
            progress_cb(
                {
                    "season": season,
                    "round_idx": round_idx,
                    "total_rounds": total_rounds,
                    "pair_index": pair_index,
                    "total_pairs_in_season": len(sched),
                    "model_a_id": ma,
                    "model_b_id": mb,
                    "pair_matches_done": base_pair_done + int(done_now),
                    "block_n": block_n,
                    "league_matches_done": base_league_done + int(done_now),
                    "target_matches": target_matches,
                    "pair_info": pair_info,
                }
            )

        res = run_match_session(
            model_a_id=ma,
            model_b_id=mb,
            num_matches=req,
            cpu_preset=cpu_preset,
            use_warm_start=False,
            batch_size=batch_size,
            stop_event=stop_event,
            progress_cb=_on_pair_progress if progress_cb is not None else None,
            batch_flush_cb=_on_batch_flush,
            db=db,
            store=store,
        )

        done_this_pair = int(res.get("completed", 0))
        matches_run_this_call += done_this_pair
        final_pair_done = base_pair_done + done_this_pair
        final_league_done = base_league_done + done_this_pair
        state["league_matches_done"] = final_league_done

        if final_pair_done >= block_n:
            pairs_finished_in_run += 1
            next_pair = pair_index + 1
            if next_pair >= len(sched):
                state["season"] = season + 1
                state["pair_index"] = 0
                next_sched = build_berger_schedule(season=season + 1)
                state["round_idx"] = int(next_sched[0][0])
                state["current_pair"] = [next_sched[0][1], next_sched[0][2]]
            else:
                state["season"] = season
                state["pair_index"] = next_pair
                state["round_idx"] = int(sched[next_pair][0])
                state["current_pair"] = [sched[next_pair][1], sched[next_pair][2]]
            state["pair_matches_done"] = 0
        else:
            state["pair_matches_done"] = final_pair_done
            state["current_pair"] = [ma, mb]

        if stop_event is not None and stop_event.is_set():
            state["status"] = "paused"
        elif target_matches > 0 and final_league_done >= target_matches:
            state["status"] = "completed"
        else:
            state["status"] = "running"

        state["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
        save_league_state(store, state)

        if pair_done_cb is not None:
            pair_done_cb(dict(state), res)

        if state["status"] in ("paused", "completed"):
            break

    return {
        "status": state["status"],
        "already_reached": False,
        "resumed": resumed,
        "league_matches_done": int(state["league_matches_done"]),
        "target_matches": target_matches,
        "season": int(state["season"]),
        "pair_index": int(state["pair_index"]),
        "pair_matches_done": int(state["pair_matches_done"]),
        "pairs_finished_in_run": pairs_finished_in_run,
        "matches_run_this_call": matches_run_this_call,
    }


# ======================================================================
# Automatic IQ Improvement League (Zero Match Logs — Pure Brain Catch-Up)
# ======================================================================
def iq_league_state_path(store_or_logs_dir: Any) -> str:
    logs_dir = (
        store_or_logs_dir.logs_dir
        if hasattr(store_or_logs_dir, "logs_dir")
        else str(store_or_logs_dir)
    )
    return os.path.join(logs_dir, "iq_league_state.json")


def load_iq_league_state(store_or_logs_dir: Any) -> Dict[str, Any]:
    path = iq_league_state_path(store_or_logs_dir)
    data = _read_json(path, {})
    return data if isinstance(data, dict) else {}


def save_iq_league_state(store_or_logs_dir: Any, state: Dict[str, Any]) -> None:
    path = iq_league_state_path(store_or_logs_dir)
    _atomic_write_json(path, state, compact=False)


def clear_iq_league_state(store_or_logs_dir: Any) -> None:
    for p in (iq_league_state_path(store_or_logs_dir), iq_league_state_path(store_or_logs_dir) + ".bak"):
        if os.path.isfile(p):
            try:
                os.remove(p)
            except Exception:
                pass


_BEST_BRAIN_PAIRS = (
    ("brain.pt", "brain_best.pt"),
    ("brain_unity.bytes", "brain_best_unity.bytes"),
    ("settled_deck.json", "settled_deck_best.json"),
)


def _snapshot_best_brain(saved_models_dir: str, mid: str, overwrite: bool = True) -> None:
    """Saves an atomic best-IQ backup of `(brain.pt, brain_unity.bytes, settled_deck.json)` for rollback guard."""
    m_dir = os.path.join(saved_models_dir, mid)
    for src_name, dst_name in _BEST_BRAIN_PAIRS:
        src = os.path.join(m_dir, src_name)
        dst = os.path.join(m_dir, dst_name)
        if not os.path.isfile(src):
            continue
        if (not overwrite) and os.path.isfile(dst):
            continue
        tmp = dst + f".{os.getpid()}.tmp"
        shutil.copy2(src, tmp)
        os.replace(tmp, dst)


def _restore_best_brain(saved_models_dir: str, mid: str) -> bool:
    """Restores the saved best-IQ brain & settled deck if a noisy PPO block caused IQ regression."""
    m_dir = os.path.join(saved_models_dir, mid)
    best_pt = os.path.join(m_dir, "brain_best.pt")
    if not os.path.isfile(best_pt):
        return False
    for dst_name, src_name in _BEST_BRAIN_PAIRS:
        src = os.path.join(m_dir, src_name)
        dst = os.path.join(m_dir, dst_name)
        if not os.path.isfile(src):
            continue
        tmp = dst + f".{os.getpid()}.tmp"
        shutil.copy2(src, tmp)
        os.replace(tmp, dst)
    return True


def _sync_iq_statuses(
    models_state: Dict[str, Dict[str, Any]],
    target_iq: float,
    max_stagnant_blocks: int,
    min_train_before_grad: int = 0,
) -> None:
    for info in models_state.values():
        iq_v = float(info.get("iq", 0.0))
        iq_check = float(info.get("iq_low", iq_v)) if ("iq_low" in info and target_iq > 0.0) else iq_v
        done_m = int(info.get("iq_matches_done", 0))
        stag = int(info.get("stagnant_blocks", 0))
        if iq_check >= target_iq and (done_m == 0 or done_m >= min_train_before_grad):
            info["status"] = "reached_target"
        elif stag >= max_stagnant_blocks:
            info["status"] = "stabilized"
        else:
            info["status"] = "training"


def _compute_auto_target_iq(models_state: Dict[str, Dict[str, Any]]) -> Tuple[float, float]:
    """
    Derives a realistic, high-competence target IQ directly from the smartest top quartile of models:
      - `smart_benchmark_iq`: mean IQ of the top 25% smartest models (`top 10` for 42 models)
      - `target_iq`: `clamp(smart_benchmark_iq - 2.0, min=68.0, max=82.0)` so lagging models catch up
        to Veteran/Pro intelligence (~68%+) and track the smart leaders cleanly without impossible loops.
    """
    iqs = sorted((float(v.get("iq", 0.0)) for v in models_state.values()), reverse=True)
    if not iqs:
        return 68.0, 68.0
    top_k = max(4, len(iqs) // 4)
    smart_benchmark = round(sum(iqs[:top_k]) / top_k, 1)
    auto_target = round(max(68.0, min(82.0, smart_benchmark - 2.0)), 1)
    return auto_target, smart_benchmark


def run_iq_improvement_league(
    target_iq_override: Optional[float] = None,
    cpu_preset: str = "Balanced (55% CPU)",
    eval_games_per_mode: int = DEFAULT_RELIABLE_EVAL_GAMES,
    max_total_matches: int = 250_000,
    max_stagnant_blocks: int = 12,
    max_block_n: Optional[int] = None,
    stop_event: Optional[threading.Event] = None,
    progress_cb: Optional[Callable[[Dict[str, Any]], None]] = None,
    step_done_cb: Optional[Callable[[Dict[str, Any]], None]] = None,
    batch_size: int = 32,
    db: Optional[CardDB] = None,
    store: Optional[StatsStore] = None,
    resume_if_exists: bool = True,
) -> Dict[str, Any]:
    """
    Runs the Automatic IQ Improvement League ("دوري تحسّن الذكاء"):
      1. Reliably evaluates all 42 models' Pure-Mirror IQ (`12x3 = 36` deterministic games/model) without touching match/card logs.
      2. Automatically computes a reasonable Target IQ from the Top smartest models (unless overridden).
      3. Automatically schedules lagging models (`iq < target_iq`) against Smart Teachers (`freeze_b=True`)
         and close lagging peers (`freeze_b=False`) in substantive blocks (`256`..`512` matches).
      4. Enforces minimum real training (`>= 512` matches) & double-verified re-eval before graduating any weak model.
      5. STRICTLY ZERO match logs / card stats / ELO history written (`record_logs=False`) — only `brain.pt`,
         `brain_unity.bytes`, `settled_deck.json`, and synced `ai_iq_audit_cache.json`.
    """
    import random as _rnd

    db = db if db is not None else get_card_db()
    store = store if store is not None else StatsStore()
    store.reload()

    apply_cpu_safety(cpu_preset)
    eval_games_per_mode = max(1, int(eval_games_per_mode))
    max_total_matches = max(1, int(max_total_matches))
    max_stagnant_blocks = max(2, int(max_stagnant_blocks))
    min_train_before_grad = 512 if (max_block_n is None and max_total_matches >= 512) else 0

    np_eval_rng = np.random.default_rng(20261126)
    eval_eng = BattleEngine(db)
    heur = SmartHeuristicPlayer(db, _rnd.Random(20261126), deterministic=True)
    cache_path = os.path.join(store.logs_dir, "ai_iq_audit_cache.json")

    def _measure_model(mid: str, games_mode: int, eval_seed: int = 20261126) -> Dict[str, Any]:
        brain, deck_ids, foc = load_model_brain_and_deck(
            mid, db, store.saved_models_dir, np_rng=np_eval_rng
        )
        res_m = evaluate_single_model_iq(
            brain=brain,
            my_deck=deck_ids,
            focus_pct=foc,
            db=db,
            games_per_mode=games_mode,
            seed=eval_seed,
            eng=eval_eng,
            heur=heur,
        )
        res_m["file_sig"] = model_files_signature(store.saved_models_dir, mid)
        return res_m

    existing = load_iq_league_state(store) if resume_if_exists else {}
    resumed = False
    if (
        existing
        and existing.get("mode") == "iq_improvement"
        and existing.get("status") in ("running", "paused")
        and int(existing.get("eval_version", 1) or 1) >= IQ_EVAL_VERSION
        and int(existing.get("eval_games_per_mode", 0) or 0) >= eval_games_per_mode
        and isinstance(existing.get("models"), dict)
        and len(existing.get("models", {})) == len(ROSTER_40)
    ):
        state = dict(existing)
        state["cpu_preset"] = str(cpu_preset)
        if target_iq_override is not None:
            state["target_iq"] = round(float(target_iq_override), 1)
            state["target_mode"] = "manual"
        _sync_iq_statuses(state["models"], float(state["target_iq"]), max_stagnant_blocks, min_train_before_grad)
        resumed = True
    else:
        cached_entry = load_iq_audit_cache_entry(
            [cache_path], store.saved_models_dir, allow_any_source_from_external=False
        )
        cached_models = cached_entry.get("models", {}) if isinstance(cached_entry, dict) else {}
        cache_updates: Dict[str, Dict[str, Any]] = {}

        models_state: Dict[str, Dict[str, Any]] = {}
        tot_r = len(ROSTER_40)
        for idx_r, spec in enumerate(ROSTER_40, 1):
            if stop_event is not None and stop_event.is_set():
                break
            mid = spec.model_id
            if progress_cb is not None:
                progress_cb(
                    {
                        "phase": "scanning",
                        "scan_idx": idx_r,
                        "scan_total": tot_r,
                        "eval_games_per_mode": eval_games_per_mode,
                        "model_a_id": mid,
                        "model_b_id": "",
                        "target_iq": float(target_iq_override or 0.0),
                        "smart_benchmark_iq": 0.0,
                        "reached_count": 0,
                        "stabilized_count": 0,
                        "remaining_count": tot_r,
                        "total_models": tot_r,
                        "league_matches_done": 0,
                        "max_total_matches": max_total_matches,
                        "pair_matches_done": 0,
                        "block_n": 1,
                        "pair_info": {"wins_a": 0, "wins_b": 0, "draws": 0, "matches_per_sec": 0.0, "threads": 1},
                    }
                )
            cm = cached_models.get(mid)
            cur_sig = model_files_signature(store.saved_models_dir, mid)
            if (
                isinstance(cm, dict)
                and int(cm.get("eval_version", 0) or 0) >= IQ_EVAL_VERSION
                and int(cm.get("games_per_mode", 0) or 0) >= eval_games_per_mode
                and cm.get("file_sig") == cur_sig
            ):
                m_eval = dict(cm)
            else:
                m_eval = _measure_model(mid, eval_games_per_mode, eval_seed=20261126)
                cache_updates[mid] = dict(m_eval)

            iq_val = float(m_eval["iq_score"])
            models_state[mid] = {
                "iq": iq_val,
                "iq_low": float(m_eval.get("iq_low", iq_val)),
                "best_iq": iq_val,
                "combat_elo": float(m_eval.get("combat_elo", 1000.0)),
                "elo_ci_half": float(m_eval.get("elo_ci_half", 0.0)),
                "vs_heuristic_wr": float(m_eval["vs_heuristic_wr"]),
                "vs_random_wr": float(m_eval["vs_random_wr"]),
                "vs_oneply_wr": float(m_eval.get("vs_oneply_wr", 0.0)),
                "vs_blunder_wr": float(m_eval.get("vs_blunder_wr", 50.0)),
                "focus_pct": float(m_eval["focus_pct"]),
                "matches_trained": int(m_eval["matches_trained"]),
                "tier_label": str(m_eval["tier_label"]),
                "iq_matches_done": 0,
                "blocks_trained": 0,
                "stagnant_blocks": 0,
                "status": "training",
            }
            _snapshot_best_brain(store.saved_models_dir, mid, overwrite=True)

        if cache_updates:
            upsert_iq_audit_cache_models(
                cache_path,
                store.saved_models_dir,
                cache_updates,
                games_per_mode=eval_games_per_mode,
                eval_version=IQ_EVAL_VERSION,
            )

        if stop_event is not None and stop_event.is_set() and len(models_state) < len(ROSTER_40):
            return {
                "status": "paused",
                "already_reached": False,
                "resumed": False,
                "target_iq": float(target_iq_override or 68.0),
                "smart_benchmark_iq": 0.0,
                "reached_count": 0,
                "stabilized_count": 0,
                "remaining_count": len(ROSTER_40),
                "league_matches_done": 0,
                "matches_run_this_call": 0,
                "models": models_state,
            }

        auto_target, smart_bm = _compute_auto_target_iq(models_state)
        target_iq = round(float(target_iq_override), 1) if target_iq_override is not None else auto_target
        _sync_iq_statuses(models_state, target_iq, max_stagnant_blocks)
        state = {
            "mode": "iq_improvement",
            "version": 2,
            "eval_version": IQ_EVAL_VERSION,
            "status": "running",
            "record_logs": False,
            "target_iq": target_iq,
            "target_mode": "manual" if target_iq_override is not None else "auto",
            "smart_benchmark_iq": smart_bm,
            "cpu_preset": str(cpu_preset),
            "eval_games_per_mode": eval_games_per_mode,
            "min_train_per_lagging": min_train_before_grad,
            "max_total_matches": max_total_matches,
            "max_stagnant_blocks": max_stagnant_blocks,
            "league_matches_done": 0,
            "step_index": 0,
            "total_models": len(ROSTER_40),
            "current_pair": ["", ""],
            "models": models_state,
            "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        }
        save_iq_league_state(store, state)

    target_iq = float(state["target_iq"])
    smart_bm = float(state.get("smart_benchmark_iq", target_iq))
    models_state = state["models"]

    def _counts() -> Tuple[int, int, List[str]]:
        reached = sum(1 for v in models_state.values() if v.get("status") == "reached_target")
        stab = sum(1 for v in models_state.values() if v.get("status") == "stabilized")
        lag = [
            mid for mid, v in models_state.items()
            if v.get("status") == "training"
        ]
        lag.sort(key=lambda m: (float(models_state[m]["iq"]), int(models_state[m]["iq_matches_done"]), m))
        return reached, stab, lag

    reached_c, stab_c, lagging = _counts()
    if not lagging:
        state["status"] = "completed"
        state["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
        save_iq_league_state(store, state)
        return {
            "status": "completed",
            "already_reached": True,
            "resumed": resumed,
            "target_iq": target_iq,
            "smart_benchmark_iq": smart_bm,
            "reached_count": reached_c,
            "stabilized_count": stab_c,
            "remaining_count": 0,
            "league_matches_done": int(state.get("league_matches_done", 0)),
            "matches_run_this_call": 0,
            "models": models_state,
        }

    state["status"] = "running"
    state["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    save_iq_league_state(store, state)

    matches_run_this_call = 0
    step_idx = int(state.get("step_index", 0))
    rng_pair = _rnd.Random(4200 + step_idx)

    while True:
        if stop_event is not None and stop_event.is_set():
            state["status"] = "paused"
            state["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
            save_iq_league_state(store, state)
            break

        reached_c, stab_c, lagging = _counts()
        done_total = int(state.get("league_matches_done", 0))
        if not lagging or done_total >= max_total_matches:
            state["status"] = "completed"
            state["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
            save_iq_league_state(store, state)
            break

        # Pick from the lowest-IQ cohort cleanly (rotating top 3 lagging so none get starved)
        cohort_sz = min(3, len(lagging))
        model_a = lagging[step_idx % cohort_sz]
        iq_a = float(models_state[model_a]["iq"])

        smart_pool = [
            mid for mid, v in models_state.items()
            if mid != model_a and float(v.get("iq", 0.0)) >= target_iq
        ]
        if not smart_pool:
            smart_pool = [
                mid for mid, _ in sorted(models_state.items(), key=lambda kv: float(kv[1]["iq"]), reverse=True)[:8]
                if mid != model_a
            ]
        peer_pool = [m for m in lagging if m != model_a]

        if (step_idx % 3 == 2) and peer_pool:
            # 33% Peer sparring at similar skill level (both models train!)
            peer_pool.sort(key=lambda m: abs(float(models_state[m]["iq"]) - iq_a))
            model_b = peer_pool[rng_pair.randrange(min(3, len(peer_pool)))]
            freeze_b = False
        elif smart_pool:
            # 67% Smart-Teacher curriculum: prefer teachers within a reachable skill band first so students learn progressively
            band_limit = max(iq_a + 18.0, target_iq + 8.0)
            band_pool = [m for m in smart_pool if float(models_state[m]["iq"]) <= band_limit]
            cand = band_pool if band_pool else sorted(smart_pool, key=lambda m: float(models_state[m]["iq"]))[:min(10, len(smart_pool))]
            model_b = rng_pair.choice(cand)
            freeze_b = float(models_state[model_b]["iq"]) >= target_iq
        else:
            model_b = model_a
            freeze_b = False

        gap = max(0.0, target_iq - iq_a)
        if max_block_n is not None:
            req = 128 if gap >= 18.0 else (96 if gap >= 8.0 else 64)
            req = max(1, min(req, int(max_block_n)))
        else:
            req = 512 if gap >= 18.0 else (384 if gap >= 8.0 else 256)
        req = min(req, max(1, max_total_matches - done_total))

        base_done = done_total
        state["current_pair"] = [model_a, model_b]
        state["step_index"] = step_idx
        state["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
        save_iq_league_state(store, state)

        def _on_batch(comp_now: int) -> None:
            state["league_matches_done"] = base_done + int(comp_now)
            state["status"] = "running"
            state["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
            save_iq_league_state(store, state)

        def _on_prog(comp_now: int, tot_now: int, p_info: Dict[str, Any]) -> None:
            if progress_cb is None:
                return
            progress_cb(
                {
                    "phase": "training",
                    "step_index": step_idx,
                    "model_a_id": model_a,
                    "model_b_id": model_b,
                    "freeze_b": freeze_b,
                    "iq_a": iq_a,
                    "iq_b": float(models_state[model_b]["iq"]),
                    "target_iq": target_iq,
                    "smart_benchmark_iq": smart_bm,
                    "reached_count": reached_c,
                    "stabilized_count": stab_c,
                    "remaining_count": len(lagging),
                    "total_models": len(ROSTER_40),
                    "pair_matches_done": int(comp_now),
                    "block_n": int(tot_now),
                    "league_matches_done": base_done + int(comp_now),
                    "max_total_matches": max_total_matches,
                    "pair_info": p_info,
                }
            )

        # Ensure best-IQ snapshots exist for active trainee(s) before running a training block
        _snapshot_best_brain(store.saved_models_dir, model_a, overwrite=False)
        if (not freeze_b) and model_b != model_a:
            _snapshot_best_brain(store.saved_models_dir, model_b, overwrite=False)

        res = run_match_session(
            model_a_id=model_a,
            model_b_id=model_b,
            num_matches=req,
            cpu_preset=cpu_preset,
            use_warm_start=False,
            batch_size=min(batch_size, req),
            stop_event=stop_event,
            progress_cb=_on_prog if progress_cb is not None else None,
            batch_flush_cb=_on_batch,
            db=db,
            store=store,
            record_logs=False,
            freeze_b=freeze_b,
        )

        comp = int(res.get("completed", 0))
        matches_run_this_call += comp
        state["league_matches_done"] = base_done + comp

        # Re-evaluate trained model(s) immediately
        to_eval = [model_a]
        if (not freeze_b) and model_b != model_a and models_state[model_b]["status"] == "training":
            to_eval.append(model_b)

        eval_results: Dict[str, Dict[str, Any]] = {}
        cache_updates_step: Dict[str, Dict[str, Any]] = {}
        canon_suite = ensure_canonical_decks(db)
        canon_decks_h2h = [canon_suite["decks"][k] for k in canon_suite["deck_names"]]

        for mid_upd in to_eval:
            prev_info = models_state[mid_upd]
            prev_best = float(prev_info.get("best_iq", prev_info.get("iq", 0.0)))
            m_eval = _measure_model(mid_upd, eval_games_per_mode, eval_seed=20261126)
            new_iq = float(m_eval["iq_score"])
            new_iq_low = float(m_eval.get("iq_low", new_iq))
            done_for_model = int(prev_info.get("iq_matches_done", 0)) + comp
            rolled_back = False
            h2h_accepted = False

            # Direct Paired Head-to-Head Rollback Guard (AlphaGo Zero / Stockfish style):
            # Compare challenger brain.pt directly against saved brain_best.pt on paired canonical mirrors!
            best_pt_path = os.path.join(store.saved_models_dir, mid_upd, "brain_best.pt")
            if max_block_n is None and os.path.isfile(best_pt_path):
                try:
                    from engine.ai_brain import ModelBrain

                    chal_brain, _, _ = load_model_brain_and_deck(mid_upd, db, store.saved_models_dir)
                    champ_brain = ModelBrain(mid_upd, db)
                    best_ckpt = torch.load(best_pt_path, map_location="cpu", weights_only=False)
                    if isinstance(best_ckpt, dict) and "fighter" in best_ckpt:
                        ModelBrain._load_fighter_weights_compat(champ_brain.fighter, best_ckpt["fighter"])
                        h2h = evaluate_head_to_head_paired(
                            db=db,
                            challenger_brain=chal_brain,
                            champion_brain=champ_brain,
                            decks=canon_decks_h2h,
                            num_pairs=max(32, min(100, eval_games_per_mode * 4)),
                            base_seed=20261126 + step_idx * 97,
                            early_stop_sprt=True,
                            min_pairs=24,
                            eng=eval_eng,
                        )
                        h2h_accepted = bool(h2h.get("accepted", False))
                        if h2h.get("regressed", False) and _restore_best_brain(store.saved_models_dir, mid_upd):
                            m_eval = _measure_model(mid_upd, eval_games_per_mode, eval_seed=20261126)
                            new_iq = float(m_eval["iq_score"])
                            new_iq_low = float(m_eval.get("iq_low", new_iq))
                            rolled_back = True
                except Exception:
                    pass

            # Lower-Bound Confidence Graduation Gate: require 95% lower bound (not lucky single point!) to pass target
            passed_target = False
            if (not rolled_back) and done_for_model >= min_train_before_grad:
                if max_block_n is None and eval_games_per_mode >= 8:
                    passed_target = (new_iq_low >= target_iq) or (
                        new_iq >= (target_iq + 3.0) and float(m_eval.get("vs_oneply_lo", 0.0)) >= 65.0
                    )
                else:
                    passed_target = new_iq >= target_iq

            improved = (not rolled_back) and (h2h_accepted or new_iq >= (prev_best + 0.5))
            if (not rolled_back) and (h2h_accepted or new_iq >= prev_best):
                _snapshot_best_brain(store.saved_models_dir, mid_upd, overwrite=True)

            prev_info["iq"] = new_iq
            prev_info["iq_low"] = new_iq_low
            prev_info["best_iq"] = max(prev_best, new_iq)
            prev_info["combat_elo"] = float(m_eval.get("combat_elo", 1000.0))
            prev_info["elo_ci_half"] = float(m_eval.get("elo_ci_half", 0.0))
            prev_info["vs_heuristic_wr"] = float(m_eval["vs_heuristic_wr"])
            prev_info["vs_random_wr"] = float(m_eval["vs_random_wr"])
            prev_info["vs_oneply_wr"] = float(m_eval.get("vs_oneply_wr", 0.0))
            prev_info["vs_blunder_wr"] = float(m_eval.get("vs_blunder_wr", 50.0))
            prev_info["focus_pct"] = float(m_eval["focus_pct"])
            prev_info["matches_trained"] = int(m_eval["matches_trained"])
            prev_info["tier_label"] = str(m_eval["tier_label"])
            prev_info["iq_matches_done"] = done_for_model
            prev_info["blocks_trained"] = int(prev_info.get("blocks_trained", 0)) + 1
            prev_info["stagnant_blocks"] = 0 if improved else (int(prev_info.get("stagnant_blocks", 0)) + 1)
            prev_info["last_rolled_back"] = rolled_back

            if passed_target:
                prev_info["status"] = "reached_target"
            elif prev_info["stagnant_blocks"] >= max_stagnant_blocks:
                prev_info["status"] = "stabilized"
            else:
                prev_info["status"] = "training"
            eval_results[mid_upd] = dict(prev_info)
            cache_updates_step[mid_upd] = dict(m_eval)

        if cache_updates_step:
            upsert_iq_audit_cache_models(
                cache_path,
                store.saved_models_dir,
                cache_updates_step,
                games_per_mode=eval_games_per_mode,
                eval_version=IQ_EVAL_VERSION,
            )

        step_idx += 1
        state["step_index"] = step_idx
        reached_c, stab_c, lagging = _counts()

        if stop_event is not None and stop_event.is_set():
            state["status"] = "paused"
        elif not lagging or int(state["league_matches_done"]) >= max_total_matches:
            state["status"] = "completed"
        else:
            state["status"] = "running"

        state["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
        save_iq_league_state(store, state)

        if step_done_cb is not None:
            step_done_cb(
                {
                    "state": dict(state),
                    "model_a_id": model_a,
                    "model_b_id": model_b,
                    "freeze_b": freeze_b,
                    "matches_completed": comp,
                    "reached_count": reached_c,
                    "stabilized_count": stab_c,
                    "remaining_count": len(lagging),
                    "eval_results": eval_results,
                }
            )

        if state["status"] in ("paused", "completed"):
            break

    reached_c, stab_c, lagging = _counts()
    return {
        "status": state["status"],
        "already_reached": False,
        "resumed": resumed,
        "target_iq": target_iq,
        "smart_benchmark_iq": smart_bm,
        "reached_count": reached_c,
        "stabilized_count": stab_c,
        "remaining_count": len(lagging),
        "league_matches_done": int(state.get("league_matches_done", 0)),
        "matches_run_this_call": matches_run_this_call,
        "models": models_state,
    }
