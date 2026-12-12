# -*- coding: utf-8 -*-
"""
Arena Lab V3/V4 — Shared Clean Live Probe Runner (`engine/v3_probe_runner.py`).

Replaces legacy V2 `ModelBrain` / `eng.step()` / `saved_models` probe loops across all
Analytics tabs with a unified V3/V4 123-action Frozen Master Fighter + `saved_models_v3_decks`
runner (supporting both local and remote PC #2 sources seamlessly).
"""

from __future__ import annotations

import json
import os
import random
from typing import Any, Dict, List, Optional, Tuple

from .battle_engine import BattleEngine
from .card_model import CardDB, DECK_SIZE, MatchResult, extract_settled_deck_ids
from .deck_sampler_v3 import play_single_game_v3
from .roster_40 import ROSTER_40


def load_v3_probe_decks(
    store: Any,
    candidate_ids: Optional[List[str]] = None,
) -> Dict[str, List[int]]:
    """Loads valid 40-card V3 decks from `store.saved_models_dir` (local or remote PC #2)."""
    saved_dir = getattr(
        store,
        "saved_models_dir",
        os.path.abspath(os.path.join(getattr(store, "logs_dir", "."), "..", "saved_models_v3_decks")),
    )
    mids = candidate_ids or [s.model_id for s in ROSTER_40]
    decks: Dict[str, List[int]] = {}
    for mid in mids:
        dp = os.path.join(saved_dir, mid, "settled_deck.json")
        cids: List[int] = []
        if os.path.isfile(dp):
            try:
                with open(dp, "r", encoding="utf-8") as f:
                    cids = extract_settled_deck_ids(json.load(f), expected_len=DECK_SIZE)
            except Exception:
                cids = []
        if len(cids) != DECK_SIZE:
            rd = (getattr(store, "roster", None) or {}).get(mid, {}).get("settled_deck") or []
            if len(rd) == DECK_SIZE:
                cids = [int(x) for x in rd]
        if len(cids) == DECK_SIZE:
            decks[mid] = cids
    return decks


def load_v3_probe_pilot(
    db: CardDB,
    store: Any,
    deterministic: bool = False,
) -> Tuple[Any, str]:
    """
    Loads the Frozen MasterFighterV3 from the active lab root (or local fallback).
    If PyTorch/checkpoint is unavailable, falls back gracefully to a fast V3 123-action heuristic pilot.
    """
    logs_dir = getattr(store, "logs_dir", "")
    lab_root = os.path.abspath(os.path.join(logs_dir, "..")) if logs_dir else os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    local_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

    search_roots = [lab_root]
    if local_root.lower() != lab_root.lower():
        search_roots.append(local_root)

    for root in search_roots:
        for rel in (
            os.path.join("benchmarks", "master_fighter_v3_frozen", "master_fighter_v3_frozen.pt"),
            os.path.join("benchmarks", "master_fighter_v3", "champion.pt"),
        ):
            pt_p = os.path.join(root, rel)
            if os.path.isfile(pt_p):
                try:
                    import torch
                    from .card_encoder_v3 import CardCatalogEncoderV3
                    from .master_fighter_v3 import FrozenMasterPlayerV3, MasterFighterV3

                    catalog = CardCatalogEncoderV3(db)
                    ckpt = torch.load(pt_p, map_location="cpu", weights_only=False)
                    model = MasterFighterV3(catalog)
                    model.load_state_dict(ckpt["state_dict"])
                    pilot = FrozenMasterPlayerV3(model, db=db, deterministic=deterministic)
                    return pilot, f"Frozen Master V4 ({os.path.basename(pt_p)})"
                except Exception:
                    continue

    # Zero-torch fast V3 123-action heuristic fallback
    from .deck_sampler_v3 import SmartHeuristicPlayerV3
    return SmartHeuristicPlayerV3(db, deterministic=deterministic), "SmartHeuristic V3 Fallback"


def run_v3_probe_match(
    eng: BattleEngine,
    deck_a: List[int],
    deck_b: List[int],
    pilot_a: Any,
    pilot_b: Any,
    seed: int,
) -> MatchResult:
    """Plays a single full V3/V4 123-action match and returns the complete `MatchResult`."""
    play_single_game_v3(eng, deck_a, deck_b, pilot_a, pilot_b, seed)
    return eng.get_result()
