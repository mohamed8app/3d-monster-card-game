# -*- coding: utf-8 -*-
"""
Arena Lab V4 — Archetype-Conditioned Set-Transformer Deck Synergy Neural Network
(`engine/deck_synergy_net.py`).

Learns actual card relationships, synergies, card waste patterns, and contextual card value
from ALL Master Fighter V4 match outcomes (Base + ALL 10 Stage-1 candidates + Stage-2 finalists):
  - Set-Attention over the 40-card multiset (unique cards + copy count embedding)
  - Archetype & Strategy Conditioning (`model_id` + `category` residual gate, zero-init for
    seamless warm-start from legacy checkpoints!)
  - Explicitly decomposes Standalone Card Value vs Deck-Specific Synergy (bilinear interaction
    between strategy-conditioned Deck Context [CLS] and candidate card representation)
  - Auxiliary Card-Waste Head trained directly on `card_context` (`sac_playable`, `mana_locked`,
    `playable_skipped`, `blocked`) so DeckBuilder learns WHY cards fail in a deck!
  - Variance-Calibrated Inverse-Variance Sample Weighting + Empirical-Bayes Shrinkage so noisy
    12-game Stage-1 screens teach real failure signals without misleading the network!
  - Atomic Gzip-Compressed Experience Store Persistence (`exp_store_v4.json.gz`) with exact
    `eval_uid` deduplication so knowledge & UCB counts survive crashes and restarts 100%!
"""

from __future__ import annotations

from collections import Counter
import gzip
import hashlib
import json
import math
import os
import random
import shutil
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

from .card_encoder_v3 import CardCatalogEncoderV3
from .card_model import DECK_SIZE, ELEMENTS, PLAYSTYLES, TRIBES, CardDB
from .master_fighter_v3 import SharedCardEncoderV3, SimpleSelfAttentionBlock
from .roster_40 import ROSTER_40, ROSTER_MAP

COMP_FEAT_DIM = 36  # 6 type ratios + 10 element ratios + 10 tribe ratios + 6 mana curve + 4 stat/diversity
WASTE_FEAT_DIM = 3  # [sac_playable_rate, mana_locked_rate, skipped_or_blocked_rate]

CATEGORY_TO_IDX: Dict[str, int] = {
    "Playstyle": 1,
    "Environment": 2,
    "Tribe": 3,
    "Free": 4,
    "Anomaly": 5,
    "Blitz": 6,
    "Breaker": 7,
}
NUM_CATEGORIES = 8
# Preserve stable V4 checkpoint embedding indices (zero-drift compatible, NUM_SPECS = 46):
# style_* = 1..10, env_* = 11..20, tribe_* = 21..30, breaker_* = 31..42 (isolated in Meta-Breaker 10)!
_STABLE_LEGACY_IDX: Dict[str, int] = {
    **{f"style_{st.lower()}": i + 1 for i, st in enumerate(PLAYSTYLES)},
    **{f"env_{el.lower()}": 11 + i for i, el in enumerate(ELEMENTS)},
    **{f"tribe_{tr.lower()}": 21 + i for i, tr in enumerate(TRIBES)},
    **{f"free_{i + 1:02d}": 31 + i for i in range(10)},
    "anomaly_glitch": 41,
    "blitz_42": 42,
    "breaker_anomaly": 41,
    "breaker_blitz": 42,
    "breaker_shock40": 31,
    "breaker_face": 32,
    "breaker_manacheat": 33,
    "breaker_covenant": 34,
    "breaker_zerg": 35,
    "breaker_greed": 36,
    "breaker_ab": 37,
    "breaker_antimeta": 38,
    # Open Meta 20 independent per-model conditioning IDs (46..65) so each open_XX develops a distinct archetype
    **{f"open_{i + 1:02d}": 46 + i for i in range(20)},
}
SPEC_ID_TO_IDX: Dict[str, int] = {
    mid: idx for mid, idx in _STABLE_LEGACY_IDX.items()
}
NUM_SPECS = 68  # Expanded cleanly from 46 -> 68 with zero-loss row migration in load_synergy_net_compat()


def resolve_model_context_indices(model_id: Optional[str], category: Optional[str] = None) -> Tuple[int, int]:
    """Maps `(model_id, category)` into stable `(spec_idx, cat_idx)` embedding indices."""
    mid = str(model_id or "").strip()
    s_idx = SPEC_ID_TO_IDX.get(mid, 0)
    cat = str(category or "").strip()
    if not cat and mid in ROSTER_MAP:
        cat = ROSTER_MAP[mid].category
    c_idx = CATEGORY_TO_IDX.get(cat, 0)
    return s_idx, c_idx


def compute_deck_hash(deck_ids: Sequence[int]) -> str:
    """Order-invariant canonical short SHA-1 hash for a 40-card multiset."""
    key = ",".join(str(int(x)) for x in sorted(int(c) for c in deck_ids))
    return hashlib.sha1(key.encode("ascii")).hexdigest()[:16]


def compute_deck_composition_vector(deck_ids: Sequence[int], db: CardDB) -> np.ndarray:
    """Pure descriptive statistics of a 40-card deck (zero hardcoded synergy rules)."""
    v = np.zeros(COMP_FEAT_DIM, dtype=np.float32)
    n = max(1, len(deck_ids))
    n_mon = n_sp = n_ld = n_cov = n_env = n_bar = 0
    atk_sum = 0.0
    def_sum = 0.0
    elem_cnt = [0] * len(ELEMENTS)
    tribe_cnt = [0] * len(TRIBES)
    mana_bins = [0] * 6

    for raw_cid in deck_ids:
        c = db.get(int(raw_cid))
        if c.type == "monster":
            n_mon += 1
            if c.is_barrier:
                n_bar += 1
            else:
                atk_sum += float(c.atk)
                def_sum += float(c.deff)
                if 0 <= c.element < len(ELEMENTS):
                    elem_cnt[c.element] += 1
                if 0 <= c.tribe < len(TRIBES):
                    tribe_cnt[c.tribe] += 1
        elif c.type == "spell":
            n_sp += 1
        elif c.type == "leader":
            n_ld += 1
            if 0 <= c.tribe < len(TRIBES):
                tribe_cnt[c.tribe] += 1
        elif c.type == "covenant":
            n_cov += 1
        elif c.type == "environment":
            n_env += 1
            if 0 <= c.element < len(ELEMENTS):
                elem_cnt[c.element] += 1

        if c.type in ("monster", "spell"):
            m = int(c.mana)
            b = 0 if m <= 1 else (1 if m == 2 else (2 if m == 3 else (3 if m == 4 else (4 if m == 5 else 5))))
            mana_bins[b] += 1

    v[0] = n_mon / float(DECK_SIZE)
    v[1] = n_sp / float(DECK_SIZE)
    v[2] = n_ld / 4.0
    v[3] = n_cov / 4.0
    v[4] = n_env / 4.0
    v[5] = n_bar / float(DECK_SIZE)
    for i in range(10):
        v[6 + i] = elem_cnt[i] / float(max(1, n_mon + n_env))
        v[16 + i] = tribe_cnt[i] / float(max(1, n_mon + n_ld))
    msum = float(max(1, sum(mana_bins)))
    for i in range(6):
        v[26 + i] = mana_bins[i] / msum
    non_bar = max(1, n_mon - n_bar)
    v[32] = min(2.0, (atk_sum / non_bar) / 20.0)
    v[33] = min(2.0, (def_sum / non_bar) / 40.0)
    v[34] = len(set(int(x) for x in deck_ids)) / float(DECK_SIZE)
    v[35] = n / float(DECK_SIZE)
    return v


def pack_deck_tokens(deck_ids: Sequence[int], max_unique: int = 40) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Converts a 40-card deck into padded `(card_ids, copy_idx, valid_mask)` arrays."""
    cnts = Counter(int(x) for x in deck_ids if int(x) > 0)
    items = sorted(cnts.items())[:max_unique]
    cids = np.zeros(max_unique, dtype=np.int64)
    copies = np.zeros(max_unique, dtype=np.int64)
    mask = np.zeros(max_unique, dtype=np.float32)
    for idx, (cid, cnt) in enumerate(items):
        cids[idx] = cid
        copies[idx] = 1 if cnt >= 2 else 0
        mask[idx] = 1.0
    return cids, copies, mask


def extract_waste_targets(card_context: Optional[Dict[Any, Dict[str, int]]]) -> Dict[int, Tuple[float, float, float, float]]:
    """
    Converts raw `card_context` dict into per-card `(sac_playable_rate, mana_locked_rate,
    skipped_or_blocked_rate, sample_confidence)` in `[0, 1]`.
    """
    out: Dict[int, Tuple[float, float, float, float]] = {}
    if not card_context:
        return out
    for raw_cid, ctx in card_context.items():
        if not isinstance(ctx, dict):
            continue
        cid = int(raw_cid)
        dr = max(0, int(ctx.get("drawn", 0)))
        if dr <= 0:
            continue
        denom = float(dr + 2)  # Laplace smoothing prevents 1-draw noise from spiking to 1.0
        sac_pl = min(1.0, float(max(0, int(ctx.get("sac_playable", 0)))) / denom)
        mlk = min(1.0, float(max(0, int(ctx.get("mana_locked", 0)))) / denom)
        skp_blk = min(
            1.0,
            float(max(0, int(ctx.get("playable_skipped", 0)) + int(ctx.get("blocked", 0)))) / denom,
        )
        conf = min(1.0, float(dr) / 6.0)
        out[cid] = (sac_pl, mlk, skp_blk, conf)
    return out


class DeckSynergyNet(nn.Module):
    """
    Archetype-Conditioned Set-Transformer over 40-card decks that learns:
      1. Strategy-aware deck-level expected fitness / win rate
      2. Per-card in-context contribution inside the specific deck & strategy
      3. Per-card expected waste profile (`sac_playable`, `mana_locked`, `skipped/blocked`)
      4. Candidate replacement scoring = Standalone strength + Strategy/Deck Synergy
    """

    def __init__(self, catalog: CardCatalogEncoderV3, d_model: int = 64) -> None:
        super().__init__()
        self.catalog = catalog
        self.d_model = d_model

        self.card_encoder = SharedCardEncoderV3(
            num_cards=catalog.vocab_size_cards,
            num_effect_kinds=catalog.num_effect_kinds,
            d_model=d_model,
            d_eff=32,
            d_card_id=12,
            card_id_dropout=0.0,
        )
        self.register_buffer("base_table", torch.from_numpy(catalog.base_table))
        self.register_buffer("effect_ids_table", torch.from_numpy(catalog.effect_ids_table))
        self.register_buffer("effect_roles_table", torch.from_numpy(catalog.effect_roles_table))
        self.register_buffer("effect_mask_table", torch.from_numpy(catalog.effect_mask_table))
        self.register_buffer("param_vals_table", torch.from_numpy(catalog.param_vals_table))
        self.register_buffer("param_mask_table", torch.from_numpy(catalog.param_mask_table))
        self.register_buffer("cached_card_embs", torch.zeros(catalog.vocab_size_cards, d_model))
        self._cache_valid = False

        self.copy_emb = nn.Embedding(2, d_model)
        self.comp_mlp = nn.Sequential(
            nn.Linear(COMP_FEAT_DIM, d_model),
            nn.LayerNorm(d_model),
            nn.GELU(),
            nn.Linear(d_model, d_model),
        )
        # V4.3 Model & Strategy Identity Conditioning (zero-init residual gate for clean warm-start!)
        self.spec_emb = nn.Embedding(NUM_SPECS, d_model)
        self.cat_emb = nn.Embedding(NUM_CATEGORIES, d_model)
        self.spec_gate = nn.Linear(d_model, d_model)
        nn.init.zeros_(self.spec_gate.weight)
        nn.init.zeros_(self.spec_gate.bias)

        self.cls_token = nn.Parameter(torch.randn(1, 1, d_model) * 0.04)
        self.in_norm = nn.LayerNorm(d_model)

        self.blocks = nn.ModuleList([
            SimpleSelfAttentionBlock(d_model=d_model, n_heads=4, d_ff=d_model * 2, dropout=0.05),
            SimpleSelfAttentionBlock(d_model=d_model, n_heads=4, d_ff=d_model * 2, dropout=0.05),
        ])
        self.final_norm = nn.LayerNorm(d_model)

        # Heads
        self.deck_value_head = nn.Sequential(
            nn.Linear(d_model, d_model),
            nn.GELU(),
            nn.Linear(d_model, 1),
        )
        self.card_context_head = nn.Sequential(
            nn.Linear(d_model, d_model // 2),
            nn.GELU(),
            nn.Linear(d_model // 2, 1),
        )
        # Auxiliary Card-Waste Prediction Head (learns sac_playable / mana_locked / skipped from card_context!)
        self.card_waste_head = nn.Sequential(
            nn.Linear(d_model, d_model // 2),
            nn.GELU(),
            nn.Linear(d_model // 2, WASTE_FEAT_DIM),
        )
        # Decomposed Standalone vs Combo/Deck Synergy scoring
        self.standalone_head = nn.Sequential(
            nn.Linear(d_model, d_model // 2),
            nn.GELU(),
            nn.Linear(d_model // 2, 1),
        )
        self.synergy_ctx_proj = nn.Linear(d_model, d_model)
        self.synergy_cand_proj = nn.Linear(d_model, d_model)

    def encode_all_catalog(self) -> torch.Tensor:
        cids = torch.arange(self.catalog.vocab_size_cards, device=self.base_table.device, dtype=torch.long)
        embs = self.card_encoder.encode_structured(
            cids,
            self.base_table,
            self.effect_ids_table,
            self.effect_roles_table,
            self.effect_mask_table,
            self.param_vals_table,
            self.param_mask_table,
        )
        embs = embs.clone()
        embs[0].zero_()
        return embs

    @torch.no_grad()
    def refresh_card_cache(self) -> None:
        self.cached_card_embs.copy_(self.encode_all_catalog())
        self._cache_valid = True

    def forward_decks(
        self,
        card_ids: torch.Tensor,      # (B, L)
        copy_idx: torch.Tensor,      # (B, L)
        valid_mask: torch.Tensor,    # (B, L)
        comp_feats: torch.Tensor,    # (B, COMP_FEAT_DIM)
        all_embs: Optional[torch.Tensor] = None,
        spec_ids: Optional[torch.Tensor] = None,  # (B,) optional
        cat_ids: Optional[torch.Tensor] = None,   # (B,) optional
        return_waste: bool = False,
    ) -> Tuple[Any, ...]:
        if all_embs is None:
            all_embs = self.cached_card_embs if (not self.training and self._cache_valid) else self.encode_all_catalog()
        B, L = card_ids.shape
        tok = all_embs[card_ids] + self.copy_emb(copy_idx)
        tok = self.in_norm(tok) * valid_mask.unsqueeze(-1)

        cls_base = self.cls_token.expand(B, 1, -1) + self.comp_mlp(comp_feats).unsqueeze(1)
        if spec_ids is not None or cat_ids is not None:
            dev = card_ids.device
            s_t = spec_ids if spec_ids is not None else torch.zeros(B, dtype=torch.long, device=dev)
            c_t = cat_ids if cat_ids is not None else torch.zeros(B, dtype=torch.long, device=dev)
            cond = self.spec_gate(self.spec_emb(s_t) + self.cat_emb(c_t)).unsqueeze(1)
            cls_tok = cls_base + cond
        else:
            cls_tok = cls_base

        seq = torch.cat([cls_tok, tok], dim=1)  # (B, 1+L, D)
        cls_mask = torch.ones((B, 1), device=valid_mask.device, dtype=valid_mask.dtype)
        full_mask = torch.cat([cls_mask, valid_mask], dim=1)

        for blk in self.blocks:
            seq = blk(seq, full_mask)
        seq = self.final_norm(seq)

        cls_out = seq[:, 0, :]
        tok_out = seq[:, 1:, :]
        deck_val = torch.sigmoid(self.deck_value_head(cls_out)).squeeze(-1)
        card_ctx_val = torch.sigmoid(self.card_context_head(tok_out)).squeeze(-1)
        if return_waste:
            card_waste = torch.sigmoid(self.card_waste_head(tok_out))  # (B, L, 3)
            return deck_val, card_ctx_val, cls_out, card_waste
        return deck_val, card_ctx_val, cls_out

    @torch.no_grad()
    def score_candidates_for_deck(
        self,
        deck_ids: Sequence[int],
        candidate_cids: Sequence[int],
        db: CardDB,
        model_id: Optional[str] = None,
        category: Optional[str] = None,
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        Scores all `candidate_cids` for insertion into `deck_ids` conditioned on `(model_id, category)`.
        Returns `(total_scores, standalone_scores, synergy_scores)` as float32 arrays.
        """
        was_train = self.training
        self.eval()
        if not self._cache_valid:
            self.refresh_card_cache()
        cids, copies, mask = pack_deck_tokens(deck_ids)
        comp = compute_deck_composition_vector(deck_ids, db)
        s_idx, c_idx = resolve_model_context_indices(model_id, category)
        t_cids = torch.from_numpy(cids).unsqueeze(0)
        t_cop = torch.from_numpy(copies).unsqueeze(0)
        t_msk = torch.from_numpy(mask).unsqueeze(0)
        t_cmp = torch.from_numpy(comp).unsqueeze(0)
        t_sid = torch.tensor([s_idx], dtype=torch.long)
        t_cid = torch.tensor([c_idx], dtype=torch.long)
        _, _, cls_out = self.forward_decks(
            t_cids, t_cop, t_msk, t_cmp, all_embs=self.cached_card_embs, spec_ids=t_sid, cat_ids=t_cid
        )

        cand_t = torch.tensor(list(candidate_cids), dtype=torch.long)
        cand_embs = self.cached_card_embs[cand_t]  # (N, D)
        standalone = self.standalone_head(cand_embs).squeeze(-1)
        ctx_q = self.synergy_ctx_proj(cls_out)     # (1, D)
        cand_k = self.synergy_cand_proj(cand_embs) # (N, D)
        synergy = torch.matmul(cand_k, ctx_q.squeeze(0)) / math.sqrt(float(self.d_model))
        total = standalone + synergy
        if was_train:
            self.train(True)
        return (
            total.cpu().numpy(),
            standalone.cpu().numpy(),
            synergy.cpu().numpy(),
        )

    @torch.no_grad()
    def predict_in_deck_card_values(
        self,
        deck_ids: Sequence[int],
        db: CardDB,
        model_id: Optional[str] = None,
        category: Optional[str] = None,
    ) -> Dict[int, float]:
        """Predicts net contextual value per card inside `deck_ids` (combining contribution minus predicted waste)."""
        was_train = self.training
        self.eval()
        if not self._cache_valid:
            self.refresh_card_cache()
        cids, copies, mask = pack_deck_tokens(deck_ids)
        comp = compute_deck_composition_vector(deck_ids, db)
        s_idx, c_idx = resolve_model_context_indices(model_id, category)
        _, card_vals, _, card_waste = self.forward_decks(
            torch.from_numpy(cids).unsqueeze(0),
            torch.from_numpy(copies).unsqueeze(0),
            torch.from_numpy(mask).unsqueeze(0),
            torch.from_numpy(comp).unsqueeze(0),
            all_embs=self.cached_card_embs,
            spec_ids=torch.tensor([s_idx], dtype=torch.long),
            cat_ids=torch.tensor([c_idx], dtype=torch.long),
            return_waste=True,
        )
        arr = card_vals.squeeze(0).cpu().numpy()
        w_arr = card_waste.squeeze(0).cpu().numpy()  # (L, 3): sac_pl, mana_locked, skipped
        out: Dict[int, float] = {}
        for i in range(len(cids)):
            if mask[i] > 0.5:
                waste_pen = float(0.45 * w_arr[i, 0] + 0.35 * w_arr[i, 1] + 0.20 * w_arr[i, 2]) * 0.18
                out[int(cids[i])] = float(max(0.0, min(1.0, float(arr[i]) - waste_pen)))
        if was_train:
            self.train(True)
        return out


def load_synergy_net_compat(net: DeckSynergyNet, ckpt_path: str) -> Dict[str, Any]:
    """
    Loads BOTH upgraded V4.3 checkpoints and legacy V4.0 checkpoints (`strict=False`)
    without discarding any previously trained encoder/transformer weights!
    """
    if not ckpt_path or not os.path.isfile(ckpt_path):
        return {"loaded": False}
    raw = torch.load(ckpt_path, map_location="cpu", weights_only=False)
    sd = raw.get("state_dict") if isinstance(raw, dict) else None
    if not isinstance(sd, dict):
        return {"loaded": False}
    # Zero-loss embedding row migration when loading legacy checkpoints (e.g. NUM_SPECS 44/46 -> 68)
    sd = dict(sd)
    migrated_keys: List[str] = []
    if "spec_emb.weight" in sd and hasattr(net, "spec_emb"):
        old_w = sd["spec_emb.weight"]
        cur_w = net.spec_emb.weight
        if isinstance(old_w, torch.Tensor) and old_w.ndim == 2 and old_w.shape[1] == cur_w.shape[1] and old_w.shape[0] < cur_w.shape[0]:
            new_w = cur_w.detach().clone()
            new_w[: old_w.shape[0]].copy_(old_w)
            sd["spec_emb.weight"] = new_w
            migrated_keys.append(f"spec_emb.weight:{old_w.shape[0]}->{cur_w.shape[0]}")
    missing, unexpected = net.load_state_dict(sd, strict=False)
    net.eval()
    net.refresh_card_cache()
    return {
        "loaded": True,
        "generation": int(raw.get("generation", 0)),
        "explore_rate": float(raw.get("explore_rate", 0.35)),
        "stats": dict(raw.get("stats") or {}),
        "warm_started_new_keys": list(missing),
        "migrated_keys": migrated_keys,
        "unexpected_keys": list(unexpected),
    }


class DeckExperienceStore:
    """
    Persistent, deduplicated experience memory for DeckSynergyNet & UCB exploration.
    Stores BOTH high-confidence Stage-2 evaluations AND variance-weighted Stage-1 screens
    (eliminating survivorship bias!) + card_context waste telemetry + mutation ROI stats.
    """

    def __init__(self, max_decks: int = 25000, max_pairs: int = 40000) -> None:
        self.max_decks = max_decks
        self.max_pairs = max_pairs
        self.deck_records: List[Dict[str, Any]] = []
        self.swap_records: List[Dict[str, Any]] = []
        self.card_eval_counts: Dict[int, int] = {}
        self.pair_eval_counts: Dict[Tuple[int, int], int] = {}
        self.model_fitness_ema: Dict[str, float] = {}
        self.mutation_stats: Dict[str, Dict[str, float]] = {}
        self.seen_eval_uids: Set[str] = set()
        self.calibration_mae: float = 0.08
        self.explore_rate: float = 0.35

    @staticmethod
    def _compute_sample_weight(games_count: int, phase: str) -> float:
        """Inverse-variance sample weight calibrated to Stage-2 (48 games = 1.0)."""
        g = max(1, int(games_count))
        w = min(1.0, float(g) / 48.0)
        if phase == "stage1_screen":
            w = min(w, 0.30)  # Cap 12-game screening influence so noisy draws never dominate
        return round(max(0.10, w), 4)

    def _shrink_noisy_target(self, raw_val: float, games_count: int, model_id: str, phase: str) -> float:
        """
        Empirical-Bayes shrinkage for low-sample Stage-1 evaluations (`games_count < 24`):
        pulls noisy extremes gently toward the model's empirical baseline while keeping
        genuine catastrophic failures clearly negative!
        """
        if phase != "stage1_screen" or games_count >= 24:
            return float(raw_val)
        prior = float(self.model_fitness_ema.get(model_id, 0.50))
        alpha = float(games_count) / float(games_count + 10.0)
        return float(alpha * float(raw_val) + (1.0 - alpha) * prior)

    def record_deck_eval(
        self,
        deck_ids: Sequence[int],
        fitness: float,
        mean_wr: float,
        card_perf: Optional[Dict[int, float]] = None,
        *,
        model_id: str = "",
        category: str = "",
        phase: str = "stage2_confirm",
        games_count: int = 48,
        generation: int = 0,
        mutation_kind: str = "",
        card_context: Optional[Dict[Any, Dict[str, int]]] = None,
        eval_uid: Optional[str] = None,
    ) -> bool:
        if eval_uid:
            if eval_uid in self.seen_eval_uids:
                return False
            self.seen_eval_uids.add(eval_uid)

        mid = str(model_id or "")
        if not category and mid in ROSTER_MAP:
            category = ROSTER_MAP[mid].category

        # Update running model prior ONLY from full high-sample evaluations
        if mid and games_count >= 24:
            prev = self.model_fitness_ema.get(mid)
            self.model_fitness_ema[mid] = float(fitness) if prev is None else (0.30 * float(fitness) + 0.70 * prev)

        uniq = sorted(set(int(x) for x in deck_ids if int(x) > 0))
        weight = self._compute_sample_weight(games_count, phase)
        # Count card/pair exposure scaled cleanly (Stage 1 still counts as 1 observation!)
        for cid in uniq:
            self.card_eval_counts[cid] = self.card_eval_counts.get(cid, 0) + 1
        if len(uniq) >= 2:
            rng_local = random.Random(hash(tuple(uniq)) & 0xFFFFFFFF)
            for _ in range(min(36, len(uniq) * (len(uniq) - 1) // 2)):
                a, b = rng_local.sample(uniq, 2)
                key = (a, b) if a < b else (b, a)
                self.pair_eval_counts[key] = self.pair_eval_counts.get(key, 0) + 1

        eff_fit = self._shrink_noisy_target(float(fitness), int(games_count), mid, phase)
        waste_compact = extract_waste_targets(card_context)
        self.deck_records.append({
            "deck": [int(x) for x in deck_ids],
            "deck_hash": compute_deck_hash(deck_ids),
            "model_id": mid,
            "category": str(category or ""),
            "phase": str(phase or "stage2_confirm"),
            "games_count": int(games_count),
            "sample_weight": float(weight),
            "generation": int(generation),
            "mutation_kind": str(mutation_kind or ""),
            "fitness": round(eff_fit, 5),
            "raw_fitness": round(float(fitness), 5),
            "mean_wr": round(float(mean_wr), 5),
            "card_perf": {int(k): round(float(v), 4) for k, v in (card_perf or {}).items()},
            "card_waste": {int(k): [round(x, 4) for x in vals] for k, vals in waste_compact.items()},
        })
        if len(self.deck_records) > self.max_decks:
            self.deck_records = self.deck_records[-self.max_decks:]
        return True

    def record_swap_delta(
        self,
        base_deck: Sequence[int],
        cand_deck: Sequence[int],
        delta_fitness: float,
        added_cids: Sequence[int],
        *,
        removed_cids: Optional[Sequence[int]] = None,
        model_id: str = "",
        category: str = "",
        phase: str = "stage2_confirm",
        games_count: int = 48,
        mutation_kind: str = "",
        accepted: bool = False,
        eval_uid: Optional[str] = None,
    ) -> bool:
        if eval_uid:
            s_uid = f"sw:{eval_uid}"
            if s_uid in self.seen_eval_uids:
                return False
            self.seen_eval_uids.add(s_uid)

        mid = str(model_id or "")
        if not category and mid in ROSTER_MAP:
            category = ROSTER_MAP[mid].category

        weight = self._compute_sample_weight(games_count, phase)
        # Shrink noisy 12-game Stage-1 swap deltas mildly (0.65x) so fluke spikes don't mislead ranking
        eff_delta = float(delta_fitness) * (0.65 if (phase == "stage1_screen" and games_count < 24) else 1.0)
        eff_delta = max(-0.50, min(0.50, eff_delta))

        self.swap_records.append({
            "base": [int(x) for x in base_deck],
            "cand": [int(x) for x in cand_deck],
            "delta": round(eff_delta, 5),
            "raw_delta": round(float(delta_fitness), 5),
            "added": [int(x) for x in added_cids],
            "removed": [int(x) for x in (removed_cids or [])],
            "model_id": mid,
            "category": str(category or ""),
            "phase": str(phase or "stage2_confirm"),
            "games_count": int(games_count),
            "sample_weight": float(weight),
            "mutation_kind": str(mutation_kind or ""),
            "accepted": bool(accepted),
        })
        if len(self.swap_records) > self.max_pairs:
            self.swap_records = self.swap_records[-self.max_pairs:]

        if mutation_kind:
            ms = self.mutation_stats.setdefault(
                str(mutation_kind),
                {"tried": 0.0, "stage2": 0.0, "accepted": 0.0, "sum_delta": 0.0},
            )
            ms["tried"] += 1.0
            if phase != "stage1_screen":
                ms["stage2"] += 1.0
            if accepted:
                ms["accepted"] += 1.0
            ms["sum_delta"] += float(delta_fitness)
        return True

    def update_adaptive_explore_rate(self, acceptance_rate: float, val_mae: Optional[float] = None) -> float:
        """Dynamically adjusts prediction-vs-exploration rate based on acceptance & calibration error."""
        if val_mae is not None:
            self.calibration_mae = 0.6 * float(val_mae) + 0.4 * self.calibration_mae
        err_push = min(0.25, max(0.0, (self.calibration_mae - 0.03) * 2.0))
        acc_pull = min(0.18, max(0.0, acceptance_rate * 0.40))
        target = 0.32 + err_push - acc_pull
        self.explore_rate = float(max(0.18, min(0.62, 0.5 * self.explore_rate + 0.5 * target)))
        return self.explore_rate

    def ucb_bonus_for_candidates(self, deck_ids: Sequence[int], candidate_cids: Sequence[int]) -> np.ndarray:
        """Computes uncertainty / exploration bonus for untested cards & untested deck pairs."""
        uniq_deck = [int(x) for x in set(deck_ids) if int(x) > 0]
        total_decks = max(10, len(self.deck_records))
        log_t = math.log(float(total_decks) + 1.0)
        bonuses = np.zeros(len(candidate_cids), dtype=np.float32)
        for i, raw_c in enumerate(candidate_cids):
            c = int(raw_c)
            n_c = self.card_eval_counts.get(c, 0)
            card_ucb = math.sqrt(log_t / (n_c + 1.0))
            pair_n = 0.0
            if uniq_deck:
                sample_d = uniq_deck[:12]
                for d_c in sample_d:
                    key = (c, d_c) if c < d_c else (d_c, c)
                    pair_n += self.pair_eval_counts.get(key, 0)
                pair_n /= float(len(sample_d))
            pair_ucb = math.sqrt(log_t / (pair_n + 1.0))
            bonuses[i] = float(0.60 * card_ucb + 0.40 * pair_ucb)
        return bonuses

    def save_compressed(self, path: str) -> Dict[str, Any]:
        """Atomically persists full experience replay + UCB counts + dedup UIDs in gzipped JSON."""
        os.makedirs(os.path.dirname(path), exist_ok=True)
        # Keep seen_eval_uids bounded to the most recent 150k UIDs to keep file lean
        uids_list = list(self.seen_eval_uids)
        if len(uids_list) > 150000:
            uids_list = uids_list[-150000:]
            self.seen_eval_uids = set(uids_list)

        payload = {
            "version": "exp_store_v4.3",
            "max_decks": self.max_decks,
            "max_pairs": self.max_pairs,
            "calibration_mae": float(self.calibration_mae),
            "explore_rate": float(self.explore_rate),
            "model_fitness_ema": dict(self.model_fitness_ema),
            "mutation_stats": dict(self.mutation_stats),
            "card_eval_counts": {str(k): int(v) for k, v in self.card_eval_counts.items()},
            "pair_eval_counts": {f"{a}|{b}": int(v) for (a, b), v in self.pair_eval_counts.items()},
            "seen_eval_uids": uids_list,
            "deck_records": self.deck_records,
            "swap_records": self.swap_records,
        }
        tmp = f"{path}.{os.getpid()}.tmp"
        with gzip.open(tmp, "wt", encoding="utf-8", compresslevel=5) as gz:
            json.dump(payload, gz, separators=(",", ":"))
        if os.path.isfile(path):
            try:
                shutil.copy2(path, path + ".bak")
            except OSError:
                pass
        os.replace(tmp, path)
        return {
            "path": path,
            "bytes": os.path.getsize(path),
            "n_decks": len(self.deck_records),
            "n_swaps": len(self.swap_records),
            "n_cards": len(self.card_eval_counts),
            "n_pairs": len(self.pair_eval_counts),
        }

    def load_compressed(self, path: str) -> Dict[str, Any]:
        """Restores full experience replay & UCB counts safely (with automatic `.bak` recovery)."""
        candidates = [path, path + ".bak"]
        for cand in candidates:
            if not cand or not os.path.isfile(cand):
                continue
            try:
                with gzip.open(cand, "rt", encoding="utf-8") as gz:
                    raw = json.load(gz)
                if not isinstance(raw, dict):
                    continue
                self.calibration_mae = float(raw.get("calibration_mae", 0.08))
                self.explore_rate = float(raw.get("explore_rate", 0.35))
                self.model_fitness_ema = {
                    str(k): float(v) for k, v in (raw.get("model_fitness_ema") or {}).items()
                }
                self.mutation_stats = {
                    str(k): dict(v) for k, v in (raw.get("mutation_stats") or {}).items() if isinstance(v, dict)
                }
                self.card_eval_counts = {
                    int(k): int(v) for k, v in (raw.get("card_eval_counts") or {}).items()
                }
                self.pair_eval_counts = {}
                for pk, pv in (raw.get("pair_eval_counts") or {}).items():
                    parts = str(pk).split("|")
                    if len(parts) == 2:
                        self.pair_eval_counts[(int(parts[0]), int(parts[1]))] = int(pv)
                self.seen_eval_uids = set(str(x) for x in (raw.get("seen_eval_uids") or []))
                self.deck_records = list(raw.get("deck_records") or [])[-self.max_decks:]
                self.swap_records = list(raw.get("swap_records") or [])[-self.max_pairs:]
                return {
                    "loaded": True,
                    "source": cand,
                    "n_decks": len(self.deck_records),
                    "n_swaps": len(self.swap_records),
                    "n_cards": len(self.card_eval_counts),
                    "n_pairs": len(self.pair_eval_counts),
                }
            except Exception:
                continue
        return {"loaded": False, "n_decks": 0, "n_swaps": 0}


def train_synergy_net(
    net: DeckSynergyNet,
    store: DeckExperienceStore,
    db: CardDB,
    epochs: int = 8,
    batch_size: int = 64,
    lr: float = 1.5e-3,
    seed: int = 2026,
) -> Dict[str, Any]:
    """
    Trains Archetype-Conditioned DeckSynergyNet from ALL evaluations (Base + Stage 1 + Stage 2)
    using inverse-variance sample weights, card_context waste supervision, and paired swap deltas!
    """
    if len(store.deck_records) < 24:
        return {"trained": False, "reason": "insufficient_records", "n_decks": len(store.deck_records)}

    rng = random.Random(seed)
    optimizer = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=1e-4)
    net.train(True)

    # Stratified validation split: evaluate clean calibration on high-confidence Stage-2 records first!
    all_recs = list(store.deck_records)
    rng.shuffle(all_recs)
    s2_recs = [r for r in all_recs if r.get("phase") != "stage1_screen"]
    s1_recs = [r for r in all_recs if r.get("phase") == "stage1_screen"]

    if len(s2_recs) >= 20:
        val_n = max(8, len(s2_recs) // 10)
        val_s2 = s2_recs[:val_n]
        tr_recs = s2_recs[val_n:] + s1_recs
    else:
        val_n = max(8, len(all_recs) // 10)
        val_s2 = all_recs[:val_n]
        tr_recs = all_recs[val_n:] or all_recs

    def _collate_decks(recs: List[Dict[str, Any]]):
        cids_l, cop_l, msk_l, cmp_l = [], [], [], []
        sid_l, cat_l, y_fit, y_wt = [], [], [], []
        y_cperf, y_cmsk, y_waste, y_wmsk = [], [], [], []
        for r in recs:
            c, cp, m = pack_deck_tokens(r["deck"])
            cids_l.append(c)
            cop_l.append(cp)
            msk_l.append(m)
            cmp_l.append(compute_deck_composition_vector(r["deck"], db))
            si, ci = resolve_model_context_indices(r.get("model_id"), r.get("category"))
            sid_l.append(si)
            cat_l.append(ci)
            y_fit.append(float(r["fitness"]))
            y_wt.append(float(r.get("sample_weight", 1.0)))

            cp_map = r.get("card_perf") or {}
            cw_map = r.get("card_waste") or {}
            pv = np.zeros(40, dtype=np.float32)
            pm = np.zeros(40, dtype=np.float32)
            wv = np.zeros((40, WASTE_FEAT_DIM), dtype=np.float32)
            wm = np.zeros(40, dtype=np.float32)
            for idx in range(40):
                if m[idx] > 0.5:
                    cid_int = int(c[idx])
                    val_p = cp_map.get(cid_int, cp_map.get(str(cid_int)))
                    if val_p is not None:
                        pv[idx] = float(val_p)
                        pm[idx] = 1.0
                    val_w = cw_map.get(cid_int, cw_map.get(str(cid_int)))
                    if isinstance(val_w, (list, tuple)) and len(val_w) >= 4:
                        wv[idx, 0] = float(val_w[0])
                        wv[idx, 1] = float(val_w[1])
                        wv[idx, 2] = float(val_w[2])
                        wm[idx] = float(val_w[3])
            y_cperf.append(pv)
            y_cmsk.append(pm)
            y_waste.append(wv)
            y_wmsk.append(wm)
        return (
            torch.from_numpy(np.stack(cids_l)),
            torch.from_numpy(np.stack(cop_l)),
            torch.from_numpy(np.stack(msk_l)),
            torch.from_numpy(np.stack(cmp_l)),
            torch.tensor(sid_l, dtype=torch.long),
            torch.tensor(cat_l, dtype=torch.long),
            torch.tensor(y_fit, dtype=torch.float32),
            torch.tensor(y_wt, dtype=torch.float32),
            torch.from_numpy(np.stack(y_cperf)),
            torch.from_numpy(np.stack(y_cmsk)),
            torch.from_numpy(np.stack(y_waste)),
            torch.from_numpy(np.stack(y_wmsk)),
        )

    last_loss = 0.0
    last_waste_loss = 0.0
    last_swap_loss = 0.0
    swap_pool = list(store.swap_records)

    for _ep in range(max(1, epochs)):
        rng.shuffle(tr_recs)
        for start in range(0, len(tr_recs), batch_size):
            batch = tr_recs[start : start + batch_size]
            if len(batch) < 4:
                continue
            (
                b_cids, b_cop, b_msk, b_cmp, b_sid, b_cat,
                b_fit, b_wt, b_cpv, b_cpm, b_wv, b_wm,
            ) = _collate_decks(batch)

            all_embs = net.encode_all_catalog()
            pred_val, pred_card_val, _cls_out, pred_waste = net.forward_decks(
                b_cids, b_cop, b_msk, b_cmp,
                all_embs=all_embs, spec_ids=b_sid, cat_ids=b_cat, return_waste=True,
            )
            wt_sum = b_wt.sum().clamp(min=1e-6)
            loss_fit = (F.smooth_l1_loss(pred_val, b_fit, reduction="none") * b_wt).sum() / wt_sum

            c_wt = b_cpm * b_wt.unsqueeze(1)
            c_den = c_wt.sum().clamp(min=1e-6)
            loss_card = (((pred_card_val - b_cpv) ** 2) * c_wt).sum() / c_den

            w_wt = b_wm * b_wt.unsqueeze(1)
            w_den = w_wt.sum().clamp(min=1e-6)
            waste_elem = F.smooth_l1_loss(pred_waste, b_wv, reduction="none").mean(dim=-1)
            loss_waste = (waste_elem * w_wt).sum() / w_den
            last_waste_loss = float(loss_waste.item())

            loss = loss_fit + 0.65 * loss_card + 0.40 * loss_waste

            # Paired swap delta ranking loss (includes BOTH Stage-1 rejected failures & Stage-2 swaps!)
            if len(swap_pool) >= 16:
                s_batch = rng.sample(swap_pool, min(32, len(swap_pool)))
                base_c, base_cp, base_m, base_cmp = [], [], [], []
                cand_c, cand_cp, cand_m, cand_cmp = [], [], [], []
                s_sids, s_cats, deltas, s_wts = [], [], [], []
                for sb in s_batch:
                    c0, cp0, m0 = pack_deck_tokens(sb["base"])
                    c1, cp1, m1 = pack_deck_tokens(sb["cand"])
                    base_c.append(c0); base_cp.append(cp0); base_m.append(m0)
                    base_cmp.append(compute_deck_composition_vector(sb["base"], db))
                    cand_c.append(c1); cand_cp.append(cp1); cand_m.append(m1)
                    cand_cmp.append(compute_deck_composition_vector(sb["cand"], db))
                    si, ci = resolve_model_context_indices(sb.get("model_id"), sb.get("category"))
                    s_sids.append(si); s_cats.append(ci)
                    deltas.append(float(sb["delta"]))
                    s_wts.append(float(sb.get("sample_weight", 1.0)))

                t_ssid = torch.tensor(s_sids, dtype=torch.long)
                t_scat = torch.tensor(s_cats, dtype=torch.long)
                pv0, _, cls0 = net.forward_decks(
                    torch.from_numpy(np.stack(base_c)),
                    torch.from_numpy(np.stack(base_cp)),
                    torch.from_numpy(np.stack(base_m)),
                    torch.from_numpy(np.stack(base_cmp)),
                    all_embs=all_embs, spec_ids=t_ssid, cat_ids=t_scat,
                )
                pv1, _, _ = net.forward_decks(
                    torch.from_numpy(np.stack(cand_c)),
                    torch.from_numpy(np.stack(cand_cp)),
                    torch.from_numpy(np.stack(cand_m)),
                    torch.from_numpy(np.stack(cand_cmp)),
                    all_embs=all_embs, spec_ids=t_ssid, cat_ids=t_scat,
                )
                t_del = torch.tensor(deltas, dtype=torch.float32)
                t_swt = torch.tensor(s_wts, dtype=torch.float32)
                swt_sum = t_swt.sum().clamp(min=1e-6)
                loss_delta = (F.smooth_l1_loss(pv1 - pv0, t_del, reduction="none") * t_swt).sum() / swt_sum

                # Train fast candidate-scoring heads (added minus removed contrast!)
                add_preds = []
                ctx_q = net.synergy_ctx_proj(cls0)  # (S, D)
                for si_i, sb in enumerate(s_batch):
                    added = sb.get("added") or []
                    removed = sb.get("removed") or []
                    score_a = torch.tensor(0.0)
                    if added:
                        a_t = torch.tensor(added, dtype=torch.long)
                        a_embs = all_embs[a_t]
                        s_val = net.standalone_head(a_embs).squeeze(-1)
                        k_val = net.synergy_cand_proj(a_embs)
                        syn_val = torch.matmul(k_val, ctx_q[si_i]) / math.sqrt(float(net.d_model))
                        score_a = (s_val + syn_val).mean()
                    if removed:
                        r_t = torch.tensor(removed, dtype=torch.long)
                        r_embs = all_embs[r_t]
                        rs_val = net.standalone_head(r_embs).squeeze(-1)
                        rk_val = net.synergy_cand_proj(r_embs)
                        rsyn_val = torch.matmul(rk_val, ctx_q[si_i]) / math.sqrt(float(net.d_model))
                        score_a = score_a - 0.5 * (rs_val + rsyn_val).mean()
                    add_preds.append(score_a)
                t_add_pred = torch.stack(add_preds)
                loss_cand = (F.smooth_l1_loss(t_add_pred, t_del * 10.0, reduction="none") * t_swt).sum() / swt_sum
                last_swap_loss = float(loss_delta.item())
                loss = loss + 1.50 * loss_delta + 0.50 * loss_cand

            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0)
            optimizer.step()
            last_loss = float(loss.item())

    net.eval()
    net.refresh_card_cache()

    with torch.no_grad():
        v_cids, v_cop, v_msk, v_cmp, v_sid, v_cat, v_fit, _, _, _, _, _ = _collate_decks(val_s2)
        v_pred, _, _ = net.forward_decks(v_cids, v_cop, v_msk, v_cmp, spec_ids=v_sid, cat_ids=v_cat)
        val_mae = float(torch.abs(v_pred - v_fit).mean().item())

    return {
        "trained": True,
        "n_decks": len(store.deck_records),
        "n_stage1_decks": len(s1_recs),
        "n_stage2_decks": len(s2_recs),
        "n_swaps": len(store.swap_records),
        "n_unique_cards": len(store.card_eval_counts),
        "n_unique_pairs": len(store.pair_eval_counts),
        "last_loss": round(last_loss, 5),
        "waste_loss": round(last_waste_loss, 5),
        "swap_loss": round(last_swap_loss, 5),
        "val_mae": round(val_mae, 4),
    }
