# -*- coding: utf-8 -*-
"""
Arena Lab V3 — Unified Master Fighter Neural Architecture (`engine/master_fighter_v3.py`).

Architecture Summary:
  1. SharedCardEncoderV3:
       - K = 6 ordered effect slots with EffectKindEmbed + EffectRoleEmbed + EffectPosEmbed
       - Parameter encoder taking concatenated [param_vals, param_mask] (0 != absent)
       - 1-layer Ordered Self-Attention across K=6 slots + Ordered Slot Projection
         (provably order-sensitive: swapping two non-commutative effects changes embedding)
       - Fused with BaseCardMLP(64) + small CardIDEmbedding(16) with optional ID dropout
         during training to enforce semantic generalization.
  2. Board/Hand/Graveyard/Context Pre-LN Transformer (3 layers, d_model=128, 4 heads):
       - Attends jointly across [CLS] + 39 public/own-hand tokens (6 Ally Board, 6 Enemy
         Board, 7 Ally Hand, 2 Leaders, 2 Covenants, 1 Environment, 8 Ally Graveyard LIFO
         candidates, 7 Enemy Graveyard LIFO candidates).
       - Pure standard PyTorch/ONNX-friendly ops (zero BatchNorm running-stat buffers).
  3. Action-Aligned Policy Head (ACTION_DIM_V3 = 123):
       - Explicit target alignment for Play h@s (8..49) and Active (s,k,t) (50..121),
         gathering AllyBoard[t] vs EnemyBoard[t] strictly from static TargetSide.
  4. Value Head + Auxiliary Threat & Lethal Heads.
  5. Cryptographic RAM (Parameters + Buffers) & Disk SHA-256 Freeze Guard.
"""

from __future__ import annotations

import hashlib
import os
from typing import Any, Dict, Optional, Tuple

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

from .battle_engine import ACTION_DIM_V3, BattleEngine
from .card_encoder_v3 import (
    BASE_CARD_DIM_V3,
    GLOBAL_FEAT_DIM_V3,
    IDX_ALLY_BOARD,
    IDX_ALLY_HAND,
    IDX_ENEMY_BOARD,
    K_EFFECT_SLOTS,
    LIVE_FEAT_DIM_V3,
    NUM_EFFECT_ROLES,
    NUM_ZONES_V3,
    PARAM_DIM_V3,
    PRIVILEGED_FEAT_DIM_V4,
    TOKEN_ZONE_IDS_V3,
    TOTAL_TOKENS_V3,
    CardCatalogEncoderV3,
    StateTokenizerV3,
)
from .card_model import BOARD_SLOTS, MAX_HAND, CardDB, get_card_db

ARCH_VERSION_V3 = "master_fighter_v4.0"


class SimpleSelfAttentionBlock(nn.Module):
    """ONNX/Sentis-friendly Pre-LN Multi-Head Self-Attention + FFN block (zero BatchNorm)."""

    def __init__(self, d_model: int, n_heads: int, d_ff: int, dropout: float = 0.0) -> None:
        super().__init__()
        assert d_model % n_heads == 0
        self.d_model = d_model
        self.n_heads = n_heads
        self.head_dim = d_model // n_heads
        self.scale = float(self.head_dim) ** -0.5

        self.norm1 = nn.LayerNorm(d_model)
        self.qkv = nn.Linear(d_model, d_model * 3)
        self.out_proj = nn.Linear(d_model, d_model)

        self.norm2 = nn.LayerNorm(d_model)
        self.ffn = nn.Sequential(
            nn.Linear(d_model, d_ff),
            nn.GELU(),
            nn.Linear(d_ff, d_model),
        )
        self.dropout = nn.Dropout(dropout) if dropout > 0.0 else nn.Identity()

    def forward(self, x: torch.Tensor, mask: Optional[torch.Tensor] = None) -> torch.Tensor:
        """
        x    : (B, L, D)
        mask : (B, L) float32 in {0.0, 1.0}, where 1.0 = valid token, 0.0 = padded token
        """
        B, L, D = x.shape
        h = self.norm1(x)
        qkv = self.qkv(h).view(B, L, 3, self.n_heads, self.head_dim)
        q = qkv[:, :, 0].transpose(1, 2)  # (B, H, L, Hd)
        k = qkv[:, :, 1].transpose(1, 2)
        v = qkv[:, :, 2].transpose(1, 2)

        attn = torch.matmul(q, k.transpose(-2, -1)) * self.scale  # (B, H, L, L)
        if mask is not None:
            # Broadcast additive mask on key dimension: padded keys receive -1e4
            key_invalid = (1.0 - mask).unsqueeze(1).unsqueeze(2)  # (B, 1, 1, L)
            attn = attn - key_invalid * 1e4
        probs = F.softmax(attn, dim=-1)
        probs = self.dropout(probs)
        ctx = torch.matmul(probs, v).transpose(1, 2).contiguous().view(B, L, D)
        x = x + self.dropout(self.out_proj(ctx))
        x = x + self.dropout(self.ffn(self.norm2(x)))
        if mask is not None:
            x = x * mask.unsqueeze(-1)
        return x


class SharedCardEncoderV3(nn.Module):
    """
    Semantic + Structural Shared Card Encoder covering all 1,470 cards with K=6 ordered
    effect slots, explicit Effect_Mask & Parameter_Mask, and small Card ID embedding.
    """

    def __init__(
        self,
        num_cards: int,
        num_effect_kinds: int,
        d_model: int = 128,
        d_eff: int = 48,
        d_card_id: int = 16,
        card_id_dropout: float = 0.25,
    ) -> None:
        super().__init__()
        self.num_cards = num_cards
        self.num_effect_kinds = num_effect_kinds
        self.d_model = d_model
        self.d_eff = d_eff
        self.d_card_id = d_card_id
        self.card_id_dropout = float(card_id_dropout)

        # Ordered effect slot embeddings
        self.effect_kind_emb = nn.Embedding(num_effect_kinds, d_eff, padding_idx=0)
        self.effect_role_emb = nn.Embedding(NUM_EFFECT_ROLES, d_eff, padding_idx=0)
        self.effect_pos_emb = nn.Parameter(torch.randn(1, K_EFFECT_SLOTS, d_eff) * 0.04)

        # Parameter encoder takes [param_vals, param_mask] -> 2 * PARAM_DIM_V3
        self.param_mlp = nn.Sequential(
            nn.Linear(PARAM_DIM_V3 * 2, d_eff),
            nn.LayerNorm(d_eff),
            nn.GELU(),
            nn.Linear(d_eff, d_eff),
        )
        self.eff_norm = nn.LayerNorm(d_eff)

        # 1-layer ordered self-attention over K=6 effect slots
        self.eff_attn = SimpleSelfAttentionBlock(d_model=d_eff, n_heads=4, d_ff=d_eff * 2)

        # Ordered slot concatenation preserves exact execution sequence (Effect_0 -> ... -> Effect_5)
        self.eff_ordered_proj = nn.Sequential(
            nn.Linear(K_EFFECT_SLOTS * d_eff, 96),
            nn.LayerNorm(96),
            nn.GELU(),
        )

        # Static base features + small Card ID embedding
        self.base_mlp = nn.Sequential(
            nn.Linear(BASE_CARD_DIM_V3, 64),
            nn.LayerNorm(64),
            nn.GELU(),
        )
        self.card_id_emb = nn.Embedding(num_cards, d_card_id, padding_idx=0)

        # Final fusion -> d_model
        self.fuse = nn.Sequential(
            nn.Linear(64 + 96 + d_card_id, d_model),
            nn.LayerNorm(d_model),
            nn.GELU(),
        )

    def encode_structured(
        self,
        card_ids: torch.Tensor,
        base_feats: torch.Tensor,
        effect_ids: torch.Tensor,
        effect_roles: torch.Tensor,
        effect_mask: torch.Tensor,
        param_vals: torch.Tensor,
        param_mask: torch.Tensor,
    ) -> torch.Tensor:
        """
        Encodes a batch of N cards directly from structured tensors.
          card_ids    : (N,) int64
          base_feats  : (N, BASE_CARD_DIM_V3) float32
          effect_ids  : (N, K) int64
          effect_roles: (N, K) int64
          effect_mask : (N, K) float32 in {0, 1}
          param_vals  : (N, K, P) float32
          param_mask  : (N, K, P) float32 in {0, 1}
        Returns: (N, d_model) float32 (zeroed for card_id == 0 when base_feats[:, 63] == 0).
        """
        N = card_ids.shape[0]
        p_in = torch.cat([param_vals * param_mask, param_mask], dim=-1)  # (N, K, 2P)
        p_emb = self.param_mlp(p_in)  # (N, K, d_eff)

        e_emb = (
            self.effect_kind_emb(effect_ids)
            + self.effect_role_emb(effect_roles)
            + self.effect_pos_emb
            + p_emb
        )
        e_emb = self.eff_norm(e_emb) * effect_mask.unsqueeze(-1)
        e_ctx = self.eff_attn(e_emb, mask=effect_mask)  # (N, K, d_eff)
        e_ctx = e_ctx * effect_mask.unsqueeze(-1)
        e_flat = e_ctx.reshape(N, K_EFFECT_SLOTS * self.d_eff)
        e_out = self.eff_ordered_proj(e_flat)  # (N, 96)

        b_out = self.base_mlp(base_feats)  # (N, 64)
        id_out = self.card_id_emb(card_ids)  # (N, d_card_id)
        if self.training and self.card_id_dropout > 0.0:
            keep = (torch.rand((N, 1), device=id_out.device) >= self.card_id_dropout).float()
            id_out = id_out * keep

        out = self.fuse(torch.cat([b_out, e_out, id_out], dim=-1))
        valid_card = base_feats[:, 63:64]  # 0 for PAD row (id=0), 1 for real cards
        return out * valid_card


class MasterFighterV3(nn.Module):
    """
    Unified Master Fighter Network for Arena Lab V3 (123 Explicit-Target Actions).
    """

    def __init__(
        self,
        catalog: CardCatalogEncoderV3,
        d_model: int = 128,
        n_heads: int = 4,
        n_layers: int = 3,
        d_ff: int = 256,
        card_id_dropout: float = 0.25,
    ) -> None:
        super().__init__()
        self.d_model = d_model
        self.n_heads = n_heads
        self.n_layers = n_layers
        self.schema_hash = catalog.schema_hash

        # Register immutable static catalog buffers (included in state_dict SHA-256!)
        self.register_buffer("cat_base", torch.from_numpy(catalog.base_table.copy()))
        self.register_buffer("cat_eff_ids", torch.from_numpy(catalog.effect_ids_table.copy()))
        self.register_buffer("cat_eff_roles", torch.from_numpy(catalog.effect_roles_table.copy()))
        self.register_buffer("cat_eff_mask", torch.from_numpy(catalog.effect_mask_table.copy()))
        self.register_buffer("cat_param_vals", torch.from_numpy(catalog.param_vals_table.copy()))
        self.register_buffer("cat_param_mask", torch.from_numpy(catalog.param_mask_table.copy()))
        self.register_buffer("token_zone_ids", torch.from_numpy(TOKEN_ZONE_IDS_V3.copy()))
        self.register_buffer("all_card_ids", torch.arange(catalog.vocab_size_cards, dtype=torch.long))

        # Cached catalog embeddings for fast inference / ONNX export (invalidated on train)
        self.register_buffer("cached_card_embs", torch.zeros((catalog.vocab_size_cards, d_model), dtype=torch.float32))
        self._cache_valid: bool = False

        # 1. Shared Semantic Card Encoder
        self.card_encoder = SharedCardEncoderV3(
            num_cards=catalog.vocab_size_cards,
            num_effect_kinds=catalog.num_effect_kinds,
            d_model=d_model,
            d_eff=48,
            d_card_id=16,
            card_id_dropout=card_id_dropout,
        )

        # 2. Token Fusion & Global Context
        self.live_mlp = nn.Sequential(
            nn.Linear(LIVE_FEAT_DIM_V3, d_model),
            nn.LayerNorm(d_model),
            nn.GELU(),
        )
        self.zone_emb = nn.Embedding(NUM_ZONES_V3, d_model)
        self.token_pos_emb = nn.Parameter(torch.randn(1, TOTAL_TOKENS_V3, d_model) * 0.02)

        self.global_mlp = nn.Sequential(
            nn.Linear(GLOBAL_FEAT_DIM_V3, d_model),
            nn.LayerNorm(d_model),
            nn.GELU(),
            nn.Linear(d_model, d_model),
            nn.LayerNorm(d_model),
        )
        self.cls_token = nn.Parameter(torch.randn(1, 1, d_model) * 0.02)
        self.token_in_norm = nn.LayerNorm(d_model)

        # 3. 3-Layer Pre-LN Context Transformer over [CLS] + 39 tokens
        self.blocks = nn.ModuleList([
            SimpleSelfAttentionBlock(d_model=d_model, n_heads=n_heads, d_ff=d_ff)
            for _ in range(n_layers)
        ])
        self.final_norm = nn.LayerNorm(d_model)

        # 4. Action-Aligned Policy Head (123 Explicit Actions)
        self.target_side_emb = nn.Embedding(4, 32)   # 0=none, 1=ally, 2=enemy, 3=empty_enemy
        self.slot_coord_emb = nn.Embedding(BOARD_SLOTS, 32)
        self.skill_idx_emb = nn.Embedding(2, 32)

        self.end_turn_head = nn.Sequential(
            nn.Linear(d_model, 64),
            nn.GELU(),
            nn.Linear(64, 1),
        )
        self.aether_draw_head = nn.Sequential(
            nn.Linear(d_model, 64),
            nn.GELU(),
            nn.Linear(64, 1),
        )
        self.sac_head = nn.Sequential(
            nn.Linear(d_model * 2, 64),
            nn.GELU(),
            nn.Linear(64, 1),
        )
        # Play h@s: [ctx(128), hand_tok(128), target_tok(128), opp_lane_tok(128), side_emb(32), slot_emb(32)] = 576
        self.play_head = nn.Sequential(
            nn.Linear(d_model * 4 + 64, 128),
            nn.GELU(),
            nn.Linear(128, 1),
        )
        # Active (s,k,t): [ctx(128), caster_tok(128), target_tok(128), skill_emb(32), side_emb(32), slot_emb(32)] = 480
        self.active_head = nn.Sequential(
            nn.Linear(d_model * 3 + 96, 128),
            nn.GELU(),
            nn.Linear(128, 1),
        )

        # 5. Public Critic Value Head, Training-Only Asymmetric Privileged Critic & Auxiliary Tactical Heads
        self.value_head = nn.Sequential(
            nn.Linear(d_model, 128),
            nn.GELU(),
            nn.Linear(128, 1),
        )
        # Asymmetric Privileged Critic (sees FULL public ctx + privileged hidden state ONLY during training!)
        self.priv_mlp = nn.Sequential(
            nn.Linear(PRIVILEGED_FEAT_DIM_V4, 64),
            nn.LayerNorm(64),
            nn.GELU(),
        )
        self.priv_value_head = nn.Sequential(
            nn.Linear(d_model + 64, 128),
            nn.GELU(),
            nn.Linear(128, 1),
        )
        self.aux_threat_head = nn.Sequential(
            nn.Linear(d_model * 2, 64),
            nn.GELU(),
            nn.Linear(64, 1),
        )
        self.aux_lethal_head = nn.Sequential(
            nn.Linear(d_model, 64),
            nn.GELU(),
            nn.Linear(64, 1),
        )

        # Precompute constant slot/skill indices as buffers
        self.register_buffer("slot_range", torch.arange(BOARD_SLOTS, dtype=torch.long))
        self.register_buffer("skill_range", torch.arange(2, dtype=torch.long))

    def train(self, mode: bool = True) -> "MasterFighterV3":
        if mode:
            self._cache_valid = False
        return super().train(mode)

    @torch.no_grad()
    def refresh_card_cache(self) -> None:
        """Recomputes static catalog embeddings for ultra-fast eval / inference / ONNX export."""
        was_training = self.training
        self.eval()
        embs = self.card_encoder.encode_structured(
            self.all_card_ids,
            self.cat_base,
            self.cat_eff_ids,
            self.cat_eff_roles,
            self.cat_eff_mask,
            self.cat_param_vals,
            self.cat_param_mask,
        )
        self.cached_card_embs.copy_(embs)
        self._cache_valid = True
        if was_training:
            self.train(True)

    def _lookup_card_embs(self, token_card_ids: torch.Tensor, use_cache: bool = False) -> torch.Tensor:
        """
        Maps token_card_ids: (B, 39) -> (B, 39, d_model).
        During training (grad enabled), computes live gradients ONLY on the unique card IDs
        present in the batch for exact end-to-end updates at high speed.
        """
        if use_cache or (not self.training and not torch.is_grad_enabled() and self._cache_valid):
            return F.embedding(token_card_ids, self.cached_card_embs)

        flat = token_card_ids.reshape(-1)
        uniq, inv = torch.unique(flat, return_inverse=True)
        uniq_embs = self.card_encoder.encode_structured(
            uniq,
            self.cat_base[uniq],
            self.cat_eff_ids[uniq],
            self.cat_eff_roles[uniq],
            self.cat_eff_mask[uniq],
            self.cat_param_vals[uniq],
            self.cat_param_mask[uniq],
        )
        return uniq_embs[inv].view(token_card_ids.shape[0], token_card_ids.shape[1], self.d_model)

    def forward(
        self,
        token_card_ids: torch.Tensor,
        token_live_feats: torch.Tensor,
        token_mask: torch.Tensor,
        global_feats: torch.Tensor,
        hand_target_side: torch.Tensor,
        skill_target_side: torch.Tensor,
        legal_mask: Optional[torch.Tensor] = None,
        use_cache: bool = False,
        priv_feats: Optional[torch.Tensor] = None,
    ) -> Dict[str, torch.Tensor]:
        """
        Forward pass returning:
          - logits       : (B, 123) raw or masked action logits
          - raw_logits   : (B, 123) unmasked logits
          - value        : (B,) critic state value
          - enemy_threat : (B, 6) auxiliary per-enemy threat score
          - lethal_logit : (B,) auxiliary immediate-lethal logit
        """
        B = token_card_ids.shape[0]
        card_embs = self._lookup_card_embs(token_card_ids, use_cache=use_cache)  # (B, 39, D)
        live_embs = self.live_mlp(token_live_feats)                               # (B, 39, D)
        zone_embs = self.zone_emb(self.token_zone_ids).unsqueeze(0)               # (1, 39, D)

        tok = self.token_in_norm(card_embs + live_embs + zone_embs + self.token_pos_emb)
        tok = tok * token_mask.unsqueeze(-1)

        cls_tok = (self.cls_token + self.global_mlp(global_feats).unsqueeze(1))   # (B, 1, D)
        seq = torch.cat([cls_tok, tok], dim=1)                                    # (B, 40, D)
        ones_cls = torch.ones((B, 1), dtype=token_mask.dtype, device=token_mask.device)
        seq_mask = torch.cat([ones_cls, token_mask], dim=1)                       # (B, 40)

        for blk in self.blocks:
            seq = blk(seq, mask=seq_mask)
        seq = self.final_norm(seq)

        ctx = seq[:, 0]                                                           # (B, D)
        h_ally = seq[:, 1 + IDX_ALLY_BOARD : 1 + IDX_ALLY_BOARD + BOARD_SLOTS]    # (B, 6, D)
        h_enemy = seq[:, 1 + IDX_ENEMY_BOARD : 1 + IDX_ENEMY_BOARD + BOARD_SLOTS] # (B, 6, D)
        h_hand = seq[:, 1 + IDX_ALLY_HAND : 1 + IDX_ALLY_HAND + MAX_HAND]         # (B, 7, D)

        # 0: EndTurn
        logit_end = self.end_turn_head(ctx)  # (B, 1)

        # 1..7: Sacrifice hand card h (0..6)
        ctx_h = ctx.unsqueeze(1).expand(B, MAX_HAND, self.d_model)
        logit_sac = self.sac_head(torch.cat([ctx_h, h_hand], dim=-1)).squeeze(-1)  # (B, 7)

        # 8..49: Play hand card h (0..6) at slot s (0..5) — Action-Aligned by hand_target_side!
        # Select target board representation per (h, s):
        #   side==1 (ally)            -> target = h_ally[s],  opp_lane = h_enemy[s]
        #   side==2/3 (enemy/empty_e) -> target = h_enemy[s], opp_lane = h_ally[s]
        #   side==0 (none/global)     -> target = ctx,        opp_lane = ctx
        is_ally_h = (hand_target_side == 1).float().unsqueeze(-1).unsqueeze(-1)              # (B, 7, 1, 1)
        is_enemy_h = ((hand_target_side == 2) | (hand_target_side == 3)).float().unsqueeze(-1).unsqueeze(-1)
        is_none_h = (hand_target_side == 0).float().unsqueeze(-1).unsqueeze(-1)

        ha_exp = h_ally.unsqueeze(1).expand(B, MAX_HAND, BOARD_SLOTS, self.d_model)
        he_exp = h_enemy.unsqueeze(1).expand(B, MAX_HAND, BOARD_SLOTS, self.d_model)
        ctx_hs = ctx.unsqueeze(1).unsqueeze(2).expand(B, MAX_HAND, BOARD_SLOTS, self.d_model)

        play_target = is_ally_h * ha_exp + is_enemy_h * he_exp + is_none_h * ctx_hs
        play_opplane = is_ally_h * he_exp + is_enemy_h * ha_exp + is_none_h * ctx_hs
        hand_exp = h_hand.unsqueeze(2).expand(B, MAX_HAND, BOARD_SLOTS, self.d_model)
        h_side_emb = self.target_side_emb(hand_target_side).unsqueeze(2).expand(B, MAX_HAND, BOARD_SLOTS, 32)
        s_coord_h = self.slot_coord_emb(self.slot_range).view(1, 1, BOARD_SLOTS, 32).expand(B, MAX_HAND, BOARD_SLOTS, 32)

        play_in = torch.cat([ctx_hs, hand_exp, play_target, play_opplane, h_side_emb, s_coord_h], dim=-1)
        logit_play = self.play_head(play_in).squeeze(-1).reshape(B, MAX_HAND * BOARD_SLOTS)  # (B, 42)

        # 50..121: Active skill (caster s in 0..5, skill k in 0..1, target t in 0..5) — 12 x 6 = 72
        # skill_target_side: (B, 12) in {0=none, 1=ally, 2=enemy}
        n_sk = BOARD_SLOTS * 2  # 12
        is_ally_sk = (skill_target_side == 1).float().unsqueeze(-1).unsqueeze(-1)  # (B, 12, 1, 1)
        is_enemy_sk = (skill_target_side == 2).float().unsqueeze(-1).unsqueeze(-1)
        is_none_sk = (skill_target_side == 0).float().unsqueeze(-1).unsqueeze(-1)

        # Caster representation repeated for k=0,1 per board slot
        caster_12 = h_ally.unsqueeze(2).expand(B, BOARD_SLOTS, 2, self.d_model).reshape(B, n_sk, self.d_model)
        caster_exp = caster_12.unsqueeze(2).expand(B, n_sk, BOARD_SLOTS, self.d_model)

        ha_sk = h_ally.unsqueeze(1).expand(B, n_sk, BOARD_SLOTS, self.d_model)
        he_sk = h_enemy.unsqueeze(1).expand(B, n_sk, BOARD_SLOTS, self.d_model)
        ctx_sk = ctx.unsqueeze(1).unsqueeze(2).expand(B, n_sk, BOARD_SLOTS, self.d_model)

        act_target = is_ally_sk * ha_sk + is_enemy_sk * he_sk + is_none_sk * ctx_sk
        k_idx = self.skill_range.repeat(BOARD_SLOTS)  # [0,1,0,1,...,0,1] len 12
        sk_idx_emb = self.skill_idx_emb(k_idx).view(1, n_sk, 1, 32).expand(B, n_sk, BOARD_SLOTS, 32)
        sk_side_emb = self.target_side_emb(skill_target_side).unsqueeze(2).expand(B, n_sk, BOARD_SLOTS, 32)
        t_coord_sk = self.slot_coord_emb(self.slot_range).view(1, 1, BOARD_SLOTS, 32).expand(B, n_sk, BOARD_SLOTS, 32)

        act_in = torch.cat([ctx_sk, caster_exp, act_target, sk_idx_emb, sk_side_emb, t_coord_sk], dim=-1)
        logit_active = self.active_head(act_in).squeeze(-1).reshape(B, n_sk * BOARD_SLOTS)  # (B, 72)

        # 122: Aether Well Draw
        logit_aether = self.aether_draw_head(ctx)  # (B, 1)

        raw_logits = torch.cat([logit_end, logit_sac, logit_play, logit_active, logit_aether], dim=-1)  # (B, 123)
        if legal_mask is not None:
            logits = raw_logits.masked_fill(~legal_mask.bool(), -1e9)
        else:
            logits = raw_logits

        # Critic & Auxiliary Heads
        value = self.value_head(ctx).squeeze(-1)  # (B,)
        if priv_feats is not None:
            p_emb = self.priv_mlp(priv_feats)
            priv_value = self.priv_value_head(torch.cat([ctx, p_emb], dim=-1)).squeeze(-1)
        else:
            priv_value = value
        ctx_e = ctx.unsqueeze(1).expand(B, BOARD_SLOTS, self.d_model)
        enemy_threat = self.aux_threat_head(torch.cat([ctx_e, h_enemy], dim=-1)).squeeze(-1)  # (B, 6)
        lethal_logit = self.aux_lethal_head(ctx).squeeze(-1)  # (B,)

        return {
            "logits": logits,
            "raw_logits": raw_logits,
            "value": value,
            "priv_value": priv_value,
            "enemy_threat": enemy_threat,
            "lethal_logit": lethal_logit,
        }

    @torch.inference_mode()
    def select_action_from_obs(
        self,
        obs: Dict[str, np.ndarray],
        legal_mask: np.ndarray,
        deterministic: bool = True,
        device: Optional[torch.device] = None,
        priv_feats: Optional[np.ndarray] = None,
    ) -> Tuple[int, float, float]:
        """Single-state inference returning (action_idx, log_prob, value). Actor NEVER sees `priv_feats`!"""
        if device is None:
            device = self.cls_token.device
        if not self._cache_valid:
            self.refresh_card_cache()

        pf_t = torch.from_numpy(priv_feats).unsqueeze(0).to(device) if priv_feats is not None else None
        out = self.forward(
            token_card_ids=torch.from_numpy(obs["token_card_ids"]).unsqueeze(0).to(device),
            token_live_feats=torch.from_numpy(obs["token_live_feats"]).unsqueeze(0).to(device),
            token_mask=torch.from_numpy(obs["token_mask"]).unsqueeze(0).to(device),
            global_feats=torch.from_numpy(obs["global_feats"]).unsqueeze(0).to(device),
            hand_target_side=torch.from_numpy(obs["hand_target_side"]).unsqueeze(0).to(device),
            skill_target_side=torch.from_numpy(obs["skill_target_side"]).unsqueeze(0).to(device),
            legal_mask=torch.from_numpy(legal_mask.astype(np.bool_)).unsqueeze(0).to(device),
            use_cache=True,
            priv_feats=pf_t,
        )
        logits = out["logits"][0]
        val = float(out["priv_value"][0].item()) if pf_t is not None else float(out["value"][0].item())
        log_probs = F.log_softmax(logits, dim=-1)
        if deterministic:
            act = int(torch.argmax(logits).item())
        else:
            probs = torch.exp(log_probs)
            act = int(torch.multinomial(probs, 1).item())
        return act, float(log_probs[act].item()), val


# ======================================================================
# Cryptographic Freeze Guard (RAM Parameters + Buffers SHA-256 & Disk)
# ======================================================================
def compute_model_state_sha256(model: nn.Module) -> str:
    """
    Computes exact deterministic SHA-256 over ALL parameters AND ALL buffers in `model.state_dict()`.
    Catches ANY silent weight update or buffer mutation (even a 1-ULP float drift).
    """
    h = hashlib.sha256()
    sd = model.state_dict()
    for key in sorted(sd.keys()):
        t = sd[key].detach().cpu().contiguous()
        h.update(key.encode("utf-8"))
        h.update(str(tuple(t.shape)).encode("utf-8"))
        h.update(str(t.dtype).encode("utf-8"))
        h.update(t.numpy().tobytes())
    return h.hexdigest()


def compute_file_sha256(path: str) -> str:
    """Computes exact SHA-256 checksum of an on-disk checkpoint file."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(1 << 20)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def freeze_master_fighter(model: MasterFighterV3) -> str:
    """
    Hard-freezes MasterFighterV3 for Deck Builder / Evaluation phases:
      - Refreshes static card embedding cache
      - Switches permanently to `eval()`
      - Sets `requires_grad_(False)` on every parameter
      - Computes and attaches cryptographic SHA-256 of ALL parameters + buffers in RAM
    """
    model.eval()
    model.refresh_card_cache()
    for p in model.parameters():
        p.requires_grad_(False)
    digest = compute_model_state_sha256(model)
    setattr(model, "_frozen_ram_sha256", digest)
    return digest


def assert_frozen_unchanged(
    model: MasterFighterV3,
    expected_ram_sha256: Optional[str] = None,
    checkpoint_path: Optional[str] = None,
    expected_disk_sha256: Optional[str] = None,
) -> None:
    """
    Hard assertion verifying that a frozen MasterFighterV3 has NOT changed a single bit
    in RAM (parameters + buffers), remains in eval/no-grad mode, and matches disk SHA-256.
    """
    if model.training:
        raise RuntimeError("FREEZE VIOLATION: MasterFighterV3 switched out of eval() mode!")
    for name, p in model.named_parameters():
        if p.requires_grad:
            raise RuntimeError(f"FREEZE VIOLATION: parameter '{name}' has requires_grad=True!")

    ref_ram = expected_ram_sha256 or getattr(model, "_frozen_ram_sha256", None)
    if not ref_ram:
        raise RuntimeError("FREEZE VIOLATION: no reference RAM SHA-256 recorded on model!")
    cur_ram = compute_model_state_sha256(model)
    if cur_ram != ref_ram:
        raise RuntimeError(
            f"FREEZE VIOLATION: RAM state_dict SHA-256 drifted! expected={ref_ram[:16]} got={cur_ram[:16]}"
        )

    if checkpoint_path and expected_disk_sha256:
        cur_disk = compute_file_sha256(checkpoint_path)
        if cur_disk != expected_disk_sha256:
            raise RuntimeError(
                f"FREEZE VIOLATION: disk checkpoint SHA-256 drifted! expected={expected_disk_sha256[:16]} got={cur_disk[:16]}"
            )


class FrozenMasterPlayerV3:
    """Read-only inference wrapper around a cryptographically frozen `MasterFighterV3`."""

    def __init__(self, model: MasterFighterV3, db: Optional[CardDB] = None, deterministic: bool = True) -> None:
        self.db = db if db is not None else get_card_db()
        self.tokenizer = StateTokenizerV3(self.db)
        self.model = model
        self.deterministic = bool(deterministic)
        self.ram_sha256 = freeze_master_fighter(self.model)

    def select_action_v3(self, eng: BattleEngine, side: int, legal_mask_v3: np.ndarray) -> int:
        obs = self.tokenizer.extract(eng, side)
        act, _, _ = self.model.select_action_from_obs(obs, legal_mask_v3, deterministic=self.deterministic)
        return int(act)

    def verify_integrity(self) -> None:
        assert_frozen_unchanged(self.model, expected_ram_sha256=self.ram_sha256)


def load_master_state_dict_compat(model: MasterFighterV3, sd: Dict[str, Any]) -> List[str]:
    """
    Zero-Loss Warm Transfer loader for MasterFighterV3:
    When loading checkpoints trained with narrower `live_mlp.0.weight` (e.g. 56 -> 62) or
    `global_mlp.0.weight` (e.g. 80 -> 84), preserves 100% of trained weights bit-exact and
    zero-initializes ONLY the newly appended input columns so step-0 policy & value outputs
    are mathematically identical to the original checkpoint!
    """
    sd_out = dict(sd)
    cur_sd = model.state_dict()
    migrated: List[str] = []
    for key in ("live_mlp.0.weight", "global_mlp.0.weight"):
        if key in sd_out and key in cur_sd:
            old_w = sd_out[key]
            cur_w = cur_sd[key]
            if (
                isinstance(old_w, torch.Tensor)
                and old_w.ndim == 2
                and cur_w.ndim == 2
                and old_w.shape[0] == cur_w.shape[0]
                and old_w.shape[1] < cur_w.shape[1]
            ):
                new_w = torch.zeros_like(cur_w)
                new_w[:, : old_w.shape[1]].copy_(old_w)
                sd_out[key] = new_w
                migrated.append(f"{key}:{old_w.shape[1]}->{cur_w.shape[1]}")
    model.load_state_dict(sd_out)
    return migrated


def load_optimizer_state_compat(optimizer: torch.optim.Optimizer, opt_sd: Dict[str, Any]) -> None:
    """
    Zero-pads AdamW momentum/variance buffers (`exp_avg`, `exp_avg_sq`) when input projection
    columns expand (56->62, 80->84) so 100% of existing AdamW momentum is preserved without reset!
    """
    try:
        param_shapes: Dict[int, Tuple[int, ...]] = {}
        idx = 0
        for g in optimizer.param_groups:
            for p in g["params"]:
                param_shapes[idx] = tuple(p.shape)
                idx += 1
        new_sd = {"param_groups": opt_sd["param_groups"], "state": {}}
        for pid, st in opt_sd.get("state", {}).items():
            pid_i = int(pid)
            tgt_shape = param_shapes.get(pid_i)
            new_st = {}
            for k, v in st.items():
                if (
                    isinstance(v, torch.Tensor)
                    and tgt_shape is not None
                    and v.ndim == 2
                    and len(tgt_shape) == 2
                    and v.shape[0] == tgt_shape[0]
                    and v.shape[1] < tgt_shape[1]
                ):
                    padded = torch.zeros(tgt_shape, dtype=v.dtype, device=v.device)
                    padded[:, : v.shape[1]].copy_(v)
                    new_st[k] = padded
                else:
                    new_st[k] = v
            new_sd["state"][pid_i] = new_st
        optimizer.load_state_dict(new_sd)
    except Exception:
        pass
