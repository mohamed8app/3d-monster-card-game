# -*- coding: utf-8 -*-
"""
Arena_Lab_V2 — Shared Headless Fixed-Ruler AI Benchmark (`engine/iq_evaluator.py`, V4).

Pure-Python / PyTorch / NumPy evaluation core (zero GUI dependencies) shared by:
  - Tab #18 (`ai_iq_tab.py`) in Arena Analytics
  - `run_iq_improvement_league(...)` in `trainer/session_runner.py`

V4 Fixed-Ruler Architecture (replaces noisy V3 20-game `vs_blunder` score):
  1. Decoupled Combat Skill vs Deck Power:
       - Combat Elo (`combat_elo +/- 95% CI`): Pure-Mirror Duplicate-Bridge Paired Deals on
         4 immutable Canonical Benchmark Decks (`benchmarks/canonical_decks.json`) against
         fixed non-training opponents:
           * Tier 0 (Elo 1000): Random Legal Bot (isolated RNG stream)
           * Tier 1 (Elo 1200): Deterministic SmartHeuristicPlayer (zero uniform noise)
           * Tier 2 (Elo 1600): Deterministic OnePlyTacticalPlayer (1-ply combat + lethal sim)
           * Tier 3 (Locked Calibrated Elo): Frozen `Anchor-Gen1` (strongest Free generalist)
       - Deck Power (`deck_power_wr +/- 95% CI`): Model's `settled_deck.json` vs Canonical Decks
         piloted by the SAME frozen brain (`Anchor-Gen1` or `SmartHeuristic` fallback) so deck
         strength is isolated from neural combat skill.
       - Zero-Variance Tactical Puzzles (`puzzle_acc_pct`, `lethal_acc_pct`, `entropy_pct`):
         Single batch forward pass over 120 fixed real-game tactical positions (< 0.05s, 0.0% noise).
  2. Strict Separation of RNG Streams & Duplicate-Bridge Seat Swaps:
       Every deal seed plays 2 mirrored games (Seat 0 & Seat 1 swapped) with identical shuffles
       and turn order; 95% CIs are computed on pair-level outcomes via deterministic bootstrap.
  3. Honest Card-Balance Qualification Gate:
       A model earns "Qualified for Card Balance" ONLY when its 95% Lower Bound vs 1-Ply >= 65%
       and vs Random >= 92% with reliable sample precision.
"""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
import json
import os
import random
import shutil
import tempfile
import time
from typing import Any, Callable, Dict, List, Optional, Tuple

import numpy as np

from engine.benchmark_ruler import (
    ANCHOR_GEN1_DIR,
    ELO_HEURISTIC,
    ELO_ONE_PLY,
    ELO_RANDOM,
    FrozenBrainPlayer,
    OnePlyTacticalPlayer,
    RandomLegalPlayer,
    SmartHeuristicPlayer,
    elo_to_display_iq,
    ensure_canonical_decks,
    ensure_tactical_puzzles,
    evaluate_head_to_head_paired,
    evaluate_tactical_puzzles,
    freeze_anchor_from_model,
    load_frozen_anchor,
    play_paired_deck_series,
    play_paired_mirror_series,
    solve_anchored_elo_with_ci,
)
from engine.card_model import CardDB, DECK_SIZE, extract_settled_deck_ids, get_card_db
from engine.roster_40 import ROSTER_40, ROSTER_MAP, build_legal_card_mask, get_model_spec

IQ_EVAL_VERSION = 4
DEFAULT_RELIABLE_EVAL_GAMES = 20  # Maintained for API/test compatibility; maps cleanly to paired V4 ruler counts

__all__ = [
    "IQ_EVAL_VERSION",
    "DEFAULT_RELIABLE_EVAL_GAMES",
    "ANCHOR_GEN1_DIR",
    "ELO_RANDOM",
    "ELO_HEURISTIC",
    "ELO_ONE_PLY",
    "SmartHeuristicPlayer",
    "OnePlyTacticalPlayer",
    "FrozenBrainPlayer",
    "model_files_signature",
    "load_iq_audit_cache_entry",
    "upsert_iq_audit_cache_models",
    "classify_human_tier",
    "classify_ruler_qualification",
    "compute_model_iq_score",
    "load_model_brain_and_deck",
    "load_frozen_anchor",
    "freeze_anchor_from_model",
    "ensure_canonical_decks",
    "ensure_tactical_puzzles",
    "evaluate_head_to_head_paired",
    "evaluate_single_model_iq",
    "run_roster_iq_benchmark",
]


def model_files_signature(saved_models_dir: str, mid: str) -> str:
    """Returns an immutable signature of `(brain.pt, settled_deck.json)` mtimes & byte sizes."""
    pt_p = os.path.join(saved_models_dir, mid, "brain.pt")
    dk_p = os.path.join(saved_models_dir, mid, "settled_deck.json")
    parts = []
    for p in (pt_p, dk_p):
        try:
            st = os.stat(p)
            parts.append(f"{int(st.st_mtime_ns)}:{int(st.st_size)}")
        except OSError:
            parts.append("0:0")
    return "|".join(parts)


def load_iq_audit_cache_entry(
    cache_paths: List[str],
    source_dir: str,
    allow_any_source_from_external: bool = True,
) -> Optional[Dict[str, Any]]:
    """
    Loads the freshest AI Ruler Audit payload across `cache_paths` (local logs + remote PC #2 logs).
    Prefers higher `eval_version` (V4 over V3) and newest `audit_ts`.
    """
    src_key = os.path.abspath(source_dir).lower()
    best: Optional[Dict[str, Any]] = None
    best_key: Tuple[int, str] = (-1, "")

    for idx_p, cp in enumerate(cache_paths):
        if not cp or not os.path.isfile(cp):
            continue
        try:
            with open(cp, "r", encoding="utf-8") as f:
                raw = json.load(f)
        except Exception:
            continue
        by_src = raw.get("by_source") if isinstance(raw, dict) else None
        if not isinstance(by_src, dict):
            continue

        cand_list: List[Dict[str, Any]] = []
        if isinstance(by_src.get(src_key), dict):
            cand_list.append(by_src[src_key])
        elif idx_p > 0 and allow_any_source_from_external:
            for k, v in by_src.items():
                if isinstance(v, dict) and (k.endswith("\\saved_models") or k.endswith("/saved_models")):
                    cand_list.append(v)

        for entry in cand_list:
            ver = int(entry.get("eval_version", 1) or 1)
            ts = str(entry.get("audit_ts", "") or "")
            k_ord = (ver, ts)
            if best is None or k_ord > best_key:
                best = entry
                best_key = k_ord
    return best


def upsert_iq_audit_cache_models(
    cache_path: str,
    source_dir: str,
    updated_models: Dict[str, Dict[str, Any]],
    games_per_mode: int,
    eval_version: int = IQ_EVAL_VERSION,
) -> None:
    """Atomically updates per-model V4 Ruler results inside `ai_iq_audit_cache.json`."""
    if not updated_models:
        return
    os.makedirs(os.path.dirname(os.path.abspath(cache_path)), exist_ok=True)
    src_key = os.path.abspath(source_dir).lower()

    all_data: Dict[str, Any] = {"by_source": {}}
    if os.path.isfile(cache_path):
        try:
            with open(cache_path, "r", encoding="utf-8") as f:
                old = json.load(f)
            if isinstance(old, dict) and isinstance(old.get("by_source"), dict):
                all_data["by_source"] = old["by_source"]
        except Exception:
            pass

    entry = all_data["by_source"].get(src_key)
    if not isinstance(entry, dict) or int(entry.get("eval_version", 0) or 0) != int(eval_version):
        entry = {"models": {}}
    models_map = entry.get("models")
    if not isinstance(models_map, dict):
        models_map = {}

    for mid, mdata in updated_models.items():
        if isinstance(mdata, dict):
            models_map[mid] = dict(mdata)

    gpm = max(1, int(games_per_mode))
    tot_g = sum(int(m.get("total_games", gpm * 3)) for m in models_map.values() if isinstance(m, dict))
    entry["audit_ts"] = time.strftime("%Y-%m-%d %H:%M:%S")
    entry["eval_version"] = int(eval_version)
    entry["games_per_mode"] = gpm
    entry["total_games"] = int(tot_g)
    entry["models"] = models_map
    all_data["by_source"][src_key] = entry

    tmp = cache_path + f".{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(all_data, f, indent=2, ensure_ascii=False)
    for attempt in range(6):
        try:
            os.replace(tmp, cache_path)
            break
        except PermissionError:
            if attempt == 5:
                raise
            time.sleep(0.05)


def classify_ruler_qualification(
    combat_elo: Optional[float],
    elo_low: Optional[float],
    elo_ci_half: Optional[float],
    vs_random: Optional[float],
    vs_heuristic: Optional[float],
    vs_oneply: Optional[float],
    vs_oneply_low: Optional[float],
    total_games: int = 0,
) -> Tuple[str, str, str]:
    """
    Honest Card-Balance Qualification Classifier (V4 Fixed Ruler).
    Returns `(tier_key, arabic_label, tree_tag)`.
    """
    if combat_elo is None:
        return ("unaudited", "⏳ بانتظار فحص المسطرة", "nodata")

    elo = float(combat_elo)
    vr = float(vs_random if vs_random is not None else 0.0)
    vh = float(vs_heuristic if vs_heuristic is not None else 0.0)
    v1 = float(vs_oneply if vs_oneply is not None else 0.0)
    v1_lo = float(vs_oneply_low if vs_oneply_low is not None else 0.0)
    ci_h = float(elo_ci_half if elo_ci_half is not None else 999.0)

    # Qualified for Card Balance: 95% lower bound vs 1-Ply >= 65% & beats Random >= 92% with tight CI
    if v1_lo >= 65.0 and vr >= 92.0 and (ci_h <= 65.0 or total_games >= 120):
        return ("grandmaster", "🏆 مؤهّل لتقييم البطاقات (Qualified)", "grandmaster")

    # Strong Contender: competitive against 1-Ply / Anchor-Gen1 & decisively beats SmartHeuristic
    if elo >= 1400.0 and vh >= 80.0 and (v1 >= 25.0 or elo >= 1450.0):
        return ("pro", "💎 قوي — قريب من التأهيل (Strong)", "pro")

    # Tactical Intermediate: clearly beats deterministic SmartHeuristic & Random
    if elo >= 1220.0 and vh >= 60.0 and vr >= 85.0:
        return ("mid", "⚔️ متوسط تكتيكي (Tactical)", "mid")

    if vr >= 65.0:
        return ("novice", "🌱 قيد التعلّم (Learning)", "novice")

    return ("beginner", "🐣 مبتدئ عشوائي (Beginner)", "beginner")


def classify_human_tier(
    iq_score: Optional[float],
    vs_random: Optional[float],
    vs_heuristic: Optional[float],
) -> Tuple[str, str, str]:
    """Legacy-compatible tier classifier retained for unit tests & backward compatibility."""
    if iq_score is None:
        return ("unaudited", "⏳ بانتظار فحص المسطرة", "nodata")
    vr = float(vs_random if vs_random is not None else 0.0)
    vh = float(vs_heuristic if vs_heuristic is not None else 0.0)
    if iq_score >= 82.0 and vr >= 85.0 and vh >= 65.0:
        return ("grandmaster", "🏆 مؤهّل لتقييم البطاقات (Qualified)", "grandmaster")
    if iq_score >= 68.0 and vr >= 74.0 and vh >= 52.0:
        return ("pro", "💎 قوي — قريب من التأهيل (Strong)", "pro")
    if iq_score >= 54.0:
        return ("mid", "⚔️ متوسط تكتيكي (Tactical)", "mid")
    if iq_score >= 40.0:
        return ("novice", "🌱 قيد التعلّم (Learning)", "novice")
    return ("beginner", "🐣 مبتدئ عشوائي (Beginner)", "beginner")


def compute_model_iq_score(
    vs_random: Optional[float],
    vs_heuristic: Optional[float],
    vs_blunder: Optional[float],
    entropy_pct: Optional[float],
    regret_pct: Optional[float],
    focus_pct: float,
    matches_trained: int,
) -> Tuple[Optional[float], str]:
    """Legacy-compatible IQ formula retained for backward compatibility & existing tests."""
    if vs_random is None or vs_heuristic is None:
        if matches_trained == 0:
            return None, "لم يُدرّب بعد (0 مباراة) — ابدأ الدوري أولاً."
        return None, f"متدرّب على {matches_trained:,}م (نضج الديك {focus_pct:.1f}%) — اضغط زر فحص المسطرة."

    s_rand = max(0.0, min(100.0, (vs_random - 50.0) / 42.0 * 100.0))
    s_heur = max(0.0, min(100.0, (vs_heuristic - 15.0) / 65.0 * 100.0))
    vb = float(vs_blunder if vs_blunder is not None else 55.0)
    s_blun = max(0.0, min(100.0, (vb - 45.0) / 40.0 * 100.0))
    ent = float(entropy_pct if entropy_pct is not None else 55.0)
    s_ent = 100.0 if 18.0 <= ent <= 48.0 else (max(15.0, 100.0 - (ent - 48.0) * 2.2) if ent > 48.0 else max(35.0, 100.0 - (18.0 - ent) * 3.0))
    reg = float(regret_pct if regret_pct is not None else 5.0)
    s_reg = 100.0 if 8.0 <= reg <= 32.0 else (max(25.0, reg / 8.0 * 100.0) if reg < 8.0 else max(35.0, 100.0 - (reg - 32.0) * 2.0))
    s_dec = 0.60 * s_ent + 0.40 * s_reg
    s_foc = min(100.0, (focus_pct / 45.0) * 70.0 + min(1.0, matches_trained / 40000.0) * 30.0)
    iq = round(0.25 * s_rand + 0.30 * s_heur + 0.20 * s_blun + 0.15 * s_dec + 0.10 * s_foc, 1)
    diag = f"فحص قديم (V3) — أعد القياس على المسطرة الثابتة (V4) لنتائج دقيقة مع هامش ثقة ±Elo."
    return iq, diag


def build_ruler_diagnosis(
    combat_elo: float,
    elo_ci_half: float,
    vs_random: float,
    vs_heuristic: float,
    vs_oneply: float,
    vs_oneply_low: float,
    vs_anchor: Optional[float],
    deck_power: Optional[float],
    puzzle_acc: float,
    focus_pct: float,
) -> str:
    """Produces a clear, actionable Arabic diagnosis separating Combat Skill vs Deck Quality."""
    if vs_oneply_low >= 65.0 and vs_random >= 92.0:
        dk_note = f" | قوة الديك {deck_power:.0f}%" if deck_power is not None else ""
        return f"مؤهّل لتقييم البطاقات! يغلب 1-Ply بحد ثقة {vs_oneply_low:.0f}% (Elo {combat_elo:.0f}±{elo_ci_half:.0f}){dk_note}."
    if vs_random < 75.0:
        return f"ضعف أساسي في القتال (ضد العشوائي {vs_random:.0f}%) — يحتاج تدريباً أساسياً."
    if vs_heuristic < 75.0:
        return f"دون البشري المتوسط ({vs_heuristic:.0f}% ضد SmartHeuristic) — أخطاء واضحة في التضحية والترتيب."
    if vs_oneply < 30.0:
        dk_s = f" | قوة ديكه {deck_power:.0f}%" if deck_power is not None else ""
        return f"يتفوّق على البشري ({vs_heuristic:.0f}%) لكنه يخسر أمام 1-Ply ({vs_oneply:.0f}% — ألغاز {puzzle_acc:.0f}%){dk_s}."
    if vs_oneply_low < 65.0:
        anc_s = f" | ضد المرجع {vs_anchor:.0f}%" if vs_anchor is not None else ""
        if deck_power is not None and deck_power < 42.0:
            return f"قتال قوي ({vs_oneply:.0f}% ضد 1-Ply{anc_s}) لكن ديكه ضعيف ({deck_power:.0f}% — نضج {focus_pct:.1f}%)."
        return f"قريب من التأهيل ({vs_oneply:.0f}% ضد 1-Ply، حد الثقة {vs_oneply_low:.0f}% < 65%{anc_s})."
    return f"مستوى مستقر (Elo {combat_elo:.0f}±{elo_ci_half:.0f})."


def load_model_brain_and_deck(
    mid: str,
    db: CardDB,
    saved_models_dir: str,
    np_rng: Optional[np.random.Generator] = None,
) -> Tuple[Any, List[int], float]:
    """Loads one model's brain lock-safely (read-only) plus its active 40-card settled deck & focus."""
    import torch
    from engine.ai_brain import ModelBrain

    if np_rng is None:
        np_rng = np.random.default_rng(20261126)

    spec = get_model_spec(mid)
    lmask = build_legal_card_mask(spec, db)

    brain = ModelBrain(mid, db)
    pt_p = os.path.join(saved_models_dir, mid, "brain.pt")
    if os.path.isfile(pt_p):
        # Lock-safe copy to temp file when reading live PC #2 shares (prevents Sharing Violation)
        tmp_pt = os.path.join(tempfile.gettempdir(), f"iqread_{mid}_{os.getpid()}.pt")
        loaded = None
        for attempt in range(6):
            try:
                shutil.copy2(pt_p, tmp_pt)
                loaded = torch.load(tmp_pt, map_location="cpu", weights_only=False)
                break
            except (PermissionError, OSError):
                time.sleep(0.05)
            except Exception:
                break
            finally:
                if os.path.isfile(tmp_pt):
                    try:
                        os.remove(tmp_pt)
                    except OSError:
                        pass
        if isinstance(loaded, dict) and "fighter" in loaded:
            ModelBrain._load_fighter_weights_compat(brain.fighter, loaded["fighter"])
            if "drafter_logits" in loaded:
                sav_lg = loaded["drafter_logits"].float()
                if sav_lg.shape == brain.drafter.logits.shape:
                    brain.drafter.logits.copy_(sav_lg)
                elif sav_lg.ndim == 1 and sav_lg.numel() == brain.drafter.num_cards:
                    brain.drafter.logits[:, 0].copy_(sav_lg)
                    brain.drafter.logits[:, 1].copy_(sav_lg - 0.05)
            brain.matches_trained = int(loaded.get("matches_trained", 0))
            brain.warm_started = bool(loaded.get("warm_started", False))

    focus_pct = round(float(brain.drafter.focus_score(lmask)), 1)
    dp = os.path.join(saved_models_dir, mid, "settled_deck.json")
    deck_ids: List[int] = []
    if os.path.isfile(dp):
        for attempt in range(4):
            try:
                with open(dp, "r", encoding="utf-8") as f:
                    deck_ids = extract_settled_deck_ids(json.load(f), expected_len=DECK_SIZE)
                break
            except PermissionError:
                time.sleep(0.04)
            except Exception:
                break
    if len(deck_ids) != DECK_SIZE:
        deck_ids = brain.drafter.build_deck(lmask, spec.required_card_id, deterministic=True, rng=np_rng)
    return brain, deck_ids, focus_pct


def _pair_budget_from_games_per_mode(games_per_mode: int, has_anchor: bool) -> Tuple[int, int, int, int, int]:
    """
    Translates a single scalar `games_per_mode` preset into paired duplicate-bridge counts:
      `(pairs_random, pairs_heur, pairs_anchor, pairs_oneply, pairs_deck)`
    Note: each pair = 2 games (Seat 0 & Seat 1 swapped on the same deal_seed).
    """
    g = max(1, int(games_per_mode))
    if g <= 2:
        # Ultra-fast unit-test / smoke budget
        return (1, 1, 1 if has_anchor else 0, 1, 1)
    if g <= 10:
        # Fast ruler pass (~70-80 games/model)
        return (6, 10, 14 if has_anchor else 0, 8, 6)
    if g <= 24:
        # Standard reliable ruler (~140 games/model -> ~2.5 min for all 42 across 4 cores)
        return (10, 15, 22 if has_anchor else 0, 15, 10)
    if g <= 40:
        # Deep roster ruler (~220 games/model)
        return (12, 22, 36 if has_anchor else 0, 26, 14)
    # Single-Model Certification (400 paired games!)
    return (15, 30, 80 if has_anchor else 0, 45, 30)


def evaluate_single_model_iq(
    brain: Any,
    my_deck: List[int],
    focus_pct: float,
    db: CardDB,
    games_per_mode: int = DEFAULT_RELIABLE_EVAL_GAMES,
    seed: int = 20261126,
    eng: Optional[Any] = None,
    heur: Optional[SmartHeuristicPlayer] = None,
    rng: Optional[random.Random] = None,
    anchor: Optional[Dict[str, Any]] = None,
    canon: Optional[Dict[str, Any]] = None,
    puzzles: Optional[Dict[str, Any]] = None,
    pair_override: Optional[Tuple[int, int, int, int, int]] = None,
) -> Dict[str, Any]:
    """
    Runs the V4 Fixed-Ruler Benchmark for a SINGLE trained model (100% deterministic & non-destructive):
      1. Combat Skill (Canonical 4-Deck Duplicate-Bridge Paired Mirror):
           - vs Random Legal Bot (Elo 1000)
           - vs Deterministic SmartHeuristicPlayer (Elo 1200)
           - vs Deterministic OnePlyTacticalPlayer (Elo 1600)
           - vs Frozen Anchor-Gen1 (Locked Calibrated Elo, if present)
         -> Solves exact Anchored Bradley-Terry Elo + Pair-Level Bootstrap 95% CI.
      2. Deck Power (Independent of Combat Skill):
           - Model's `my_deck` (`settled_deck.json`) vs Canonical Decks, both sides piloted by
             Frozen Anchor-Gen1 (or Deterministic SmartHeuristic if no anchor frozen yet).
      3. Zero-Variance Tactical Puzzles:
           - 120 fixed mid/late-game tactical positions (< 0.05s, 0.0% variance).
    """
    from engine.battle_engine import BattleEngine

    if eng is None:
        eng = BattleEngine(db)
    if canon is None:
        canon = ensure_canonical_decks(db)
    canon_decks = [canon["decks"][k] for k in canon["deck_names"]]

    if puzzles is None:
        puzzles = ensure_tactical_puzzles(db)

    if anchor is None:
        anchor = load_frozen_anchor(db, ANCHOR_GEN1_DIR)

    has_anchor = anchor is not None
    if pair_override is not None:
        p_rand, p_heur, p_anc, p_1ply, p_deck = pair_override
    else:
        p_rand, p_heur, p_anc, p_1ply, p_deck = _pair_budget_from_games_per_mode(games_per_mode, has_anchor)

    tested_player = FrozenBrainPlayer(brain)
    heur_det = SmartHeuristicPlayer(db, deterministic=True)
    oneply = OnePlyTacticalPlayer(db)

    # 1. Combat Skill on Fixed Canonical Decks (Pure-Mirror Paired Deals, Isolated RNG)
    r_rand = play_paired_mirror_series(
        db, tested_player, lambda r: RandomLegalPlayer(r), canon_decks,
        num_pairs=p_rand, base_seed=seed, opp_salt=101, eng=eng,
    )
    r_heur = play_paired_mirror_series(
        db, tested_player, lambda _r: heur_det, canon_decks,
        num_pairs=p_heur, base_seed=seed, opp_salt=202, eng=eng,
    )
    r_1ply = play_paired_mirror_series(
        db, tested_player, lambda _r: oneply, canon_decks,
        num_pairs=p_1ply, base_seed=seed, opp_salt=303, eng=eng,
    )

    bt_inputs: List[Tuple[float, List[float]]] = [
        (ELO_RANDOM, r_rand["pair_scores"]),
        (ELO_HEURISTIC, r_heur["pair_scores"]),
        (ELO_ONE_PLY, r_1ply["pair_scores"]),
    ]

    r_anc: Optional[Dict[str, Any]] = None
    if has_anchor and p_anc > 0:
        anc_player = anchor["player"]
        r_anc = play_paired_mirror_series(
            db, tested_player, lambda _r: anc_player, canon_decks,
            num_pairs=p_anc, base_seed=seed, opp_salt=404, eng=eng,
        )
        bt_inputs.append((float(anchor["elo"]), r_anc["pair_scores"]))

    elo_res = solve_anchored_elo_with_ci(bt_inputs, seed=seed)

    # 2. Pure Deck Power (piloted by the SAME frozen pilot on both sides against Anchor-Gen1's frozen deck!)
    r_deck: Optional[Dict[str, Any]] = None
    if p_deck > 0 and len(my_deck) == DECK_SIZE:
        deck_pilot = anchor["player"] if has_anchor else heur_det
        anc_deck = (anchor.get("deck") or []) if has_anchor else []
        ref_decks_for_power = [anc_deck] if len(anc_deck) == DECK_SIZE else canon_decks
        r_deck = play_paired_deck_series(
            db, deck_pilot, my_deck, ref_decks_for_power,
            num_pairs=p_deck, base_seed=seed, salt=9901, eng=eng,
        )

    # 3. Zero-Variance Tactical Puzzles
    pz = evaluate_tactical_puzzles(brain, puzzles)

    total_games = int(
        r_rand["games"]
        + r_heur["games"]
        + r_1ply["games"]
        + (r_anc["games"] if r_anc else 0)
        + (r_deck["games"] if r_deck else 0)
    )
    combat_elo = float(elo_res["elo"])
    elo_low = float(elo_res["elo_low"])
    elo_high = float(elo_res["elo_high"])
    elo_ci_half = float(elo_res["elo_ci_half"])

    tier_key, tier_lbl, _ = classify_ruler_qualification(
        combat_elo=combat_elo,
        elo_low=elo_low,
        elo_ci_half=elo_ci_half,
        vs_random=r_rand["wr_pct"],
        vs_heuristic=r_heur["wr_pct"],
        vs_oneply=r_1ply["wr_pct"],
        vs_oneply_low=r_1ply["ci_low_pct"],
        total_games=total_games,
    )
    diag = build_ruler_diagnosis(
        combat_elo=combat_elo,
        elo_ci_half=elo_ci_half,
        vs_random=r_rand["wr_pct"],
        vs_heuristic=r_heur["wr_pct"],
        vs_oneply=r_1ply["wr_pct"],
        vs_oneply_low=r_1ply["ci_low_pct"],
        vs_anchor=(r_anc["wr_pct"] if r_anc else None),
        deck_power=(r_deck["deck_wr_pct"] if r_deck else None),
        puzzle_acc=pz["puzzle_acc_pct"],
        focus_pct=focus_pct,
    )

    iq_compat = elo_to_display_iq(combat_elo)
    iq_low_compat = elo_to_display_iq(elo_low)
    m_tr = int(brain.matches_trained)

    return {
        "eval_version": IQ_EVAL_VERSION,
        "games_per_mode": int(games_per_mode),
        "total_games": total_games,
        "combat_elo": combat_elo,
        "elo_low": elo_low,
        "elo_high": elo_high,
        "elo_ci_half": elo_ci_half,
        "iq_score": iq_compat,
        "iq_low": iq_low_compat,
        "vs_random_wr": r_rand["wr_pct"],
        "vs_random_lo": r_rand["ci_low_pct"],
        "vs_random_hi": r_rand["ci_high_pct"],
        "vs_heuristic_wr": r_heur["wr_pct"],
        "vs_heuristic_lo": r_heur["ci_low_pct"],
        "vs_heuristic_hi": r_heur["ci_high_pct"],
        "vs_oneply_wr": r_1ply["wr_pct"],
        "vs_oneply_lo": r_1ply["ci_low_pct"],
        "vs_oneply_hi": r_1ply["ci_high_pct"],
        "vs_anchor_wr": (r_anc["wr_pct"] if r_anc else None),
        "vs_anchor_lo": (r_anc["ci_low_pct"] if r_anc else None),
        "vs_anchor_hi": (r_anc["ci_high_pct"] if r_anc else None),
        "anchor_name": (anchor["name"] if has_anchor else ""),
        "anchor_source_id": (anchor["source_model_id"] if has_anchor else ""),
        "anchor_elo": (float(anchor["elo"]) if has_anchor else None),
        "deck_power_wr": (r_deck["deck_wr_pct"] if r_deck else None),
        "deck_power_lo": (r_deck["deck_ci_low_pct"] if r_deck else None),
        "deck_power_hi": (r_deck["deck_ci_high_pct"] if r_deck else None),
        "puzzle_acc_pct": pz["puzzle_acc_pct"],
        "lethal_acc_pct": pz["lethal_acc_pct"],
        "entropy_pct": pz["entropy_pct"],
        # Legacy compatibility fields
        "vs_blunder_wr": r_1ply["wr_pct"],
        "regret_pct": pz["puzzle_acc_pct"],
        "focus_pct": float(focus_pct),
        "matches_trained": m_tr,
        "tier_key": tier_key,
        "tier_label": tier_lbl,
        "diagnosis": diag,
        "canonical_sha": canon.get("sha256_16", ""),
    }


def _worker_eval_model(task_args: Tuple[str, str, int, int, Optional[Tuple[int, int, int, int, int]]]) -> Tuple[str, Dict[str, Any]]:
    """Top-level multiprocessing worker for fast parallel 42-model evaluation on CPU."""
    mid, saved_models_dir, games_per_mode, seed, pair_override = task_args
    import torch

    try:
        torch.set_num_threads(1)
    except Exception:
        pass

    db = get_card_db()
    canon = ensure_canonical_decks(db)
    puzzles = ensure_tactical_puzzles(db)
    anchor = load_frozen_anchor(db, ANCHOR_GEN1_DIR)
    brain, my_deck, foc = load_model_brain_and_deck(mid, db, saved_models_dir)
    res_m = evaluate_single_model_iq(
        brain=brain,
        my_deck=my_deck,
        focus_pct=foc,
        db=db,
        games_per_mode=games_per_mode,
        seed=seed,
        anchor=anchor,
        canon=canon,
        puzzles=puzzles,
        pair_override=pair_override,
    )
    res_m["file_sig"] = model_files_signature(saved_models_dir, mid)
    return mid, res_m


def run_roster_iq_benchmark(
    db: CardDB,
    saved_models_dir: str,
    games_per_model_mode: int = DEFAULT_RELIABLE_EVAL_GAMES,
    seed: int = 20261126,
    progress_cb: Optional[Callable[[int, int, str], None]] = None,
    name_formatter: Optional[Callable[[str], str]] = None,
    max_workers: Optional[int] = None,
    model_ids: Optional[List[str]] = None,
    pair_override: Optional[Tuple[int, int, int, int, int]] = None,
) -> Dict[str, Any]:
    """
    Non-destructive read-only V4 Fixed-Ruler evaluation across all 42 models (or a subset).
    Uses up to 4 CPU workers automatically for multi-game audits, and runs in-process for
    tiny `games_per_model_mode <= 2` unit-test runs.
    """
    import torch

    try:
        torch.set_num_threads(1)
    except Exception:
        pass

    canon = ensure_canonical_decks(db)
    puzzles = ensure_tactical_puzzles(db)
    anchor = load_frozen_anchor(db, ANCHOR_GEN1_DIR)

    all_mids = list(model_ids) if model_ids is not None else [s.model_id for s in ROSTER_40]
    tot_models = len(all_mids)
    results_by_model: Dict[str, Dict[str, Any]] = {}

    use_mp = (
        tot_models >= 4
        and games_per_model_mode > 2
        and (max_workers is None or max_workers > 1)
    )
    if use_mp:
        n_workers = max(1, min(4, int(max_workers or (os.cpu_count() or 2)), tot_models))
        tasks = [(mid, saved_models_dir, games_per_model_mode, seed, pair_override) for mid in all_mids]
        done_c = 0
        with ProcessPoolExecutor(max_workers=n_workers) as ex:
            for mid, res_m in ex.map(_worker_eval_model, tasks):
                done_c += 1
                results_by_model[mid] = res_m
                if progress_cb is not None:
                    disp = name_formatter(mid) if name_formatter is not None else ROSTER_MAP[mid].display_name
                    progress_cb(done_c, tot_models, disp)
    else:
        from engine.battle_engine import BattleEngine

        eng = BattleEngine(db)
        np_rng = np.random.default_rng(seed)
        for idx_m, mid in enumerate(all_mids, 1):
            if progress_cb is not None:
                disp = name_formatter(mid) if name_formatter is not None else ROSTER_MAP[mid].display_name
                progress_cb(idx_m, tot_models, disp)
            brain, my_deck, foc = load_model_brain_and_deck(mid, db, saved_models_dir, np_rng=np_rng)
            res_m = evaluate_single_model_iq(
                brain=brain,
                my_deck=my_deck,
                focus_pct=foc,
                db=db,
                games_per_mode=games_per_model_mode,
                seed=seed,
                eng=eng,
                anchor=anchor,
                canon=canon,
                puzzles=puzzles,
                pair_override=pair_override,
            )
            res_m["file_sig"] = model_files_signature(saved_models_dir, mid)
            results_by_model[mid] = res_m

    total_games = sum(int(m.get("total_games", 0)) for m in results_by_model.values())
    return {
        "audit_ts": time.strftime("%Y-%m-%d %H:%M:%S"),
        "eval_version": IQ_EVAL_VERSION,
        "games_per_mode": int(games_per_model_mode),
        "total_games": int(total_games),
        "canonical_sha": canon.get("sha256_16", ""),
        "anchor_meta": (anchor["meta"] if anchor is not None else None),
        "models": results_by_model,
    }
