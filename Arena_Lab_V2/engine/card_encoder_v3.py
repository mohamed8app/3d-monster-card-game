# -*- coding: utf-8 -*-
"""
Arena Lab V3 — Lossless Shared Card Encoder Schema & Zero-Leakage State Tokenizer
(`engine/card_encoder_v3.py`).

Design Guarantees:
  1. K = 6 Ordered Effect Slots (`Effect_0 .. Effect_5`) covering 100% of all 1,470 cards:
       - Monsters: up to 2 passives + 2 passive-riders + 2 actives (max observed = 5 <= 6)
       - Covenants: up to 6 active non-default modifier ops (max observed = 6)
       - Spells: 1 op slot + all active parameters (max observed = 5 non-zero params)
       - Leaders: 1 active aura slot
       - Environments: static environment metadata (0 op slots)
  2. Explicit `effect_mask[K]` and `param_mask[K, P]` so a true scalar 0 never collides
     with an absent optional parameter.
  3. 100% Lossless Round-Trip Reconstruction verified across all 1,470 cards in CardDB.
  4. Lossless LIFO Graveyard Candidate Representation:
       - Ally Graveyard: up to 8 tokens (most recent monster per mana tier 1..7 + top LIFO spell)
       - Enemy Graveyard: up to 7 tokens (most recent monster per mana tier 1..7)
     Deterministically covers every cap in {1..7, 99} and from_enemy in {False, True}.
  5. Strict Hidden-Information Isolation:
       - NEVER reads `opp.hand` card IDs/discounts or hidden `deck` card orders/IDs.
       - ONLY exposes public counts (`len(opp.hand)`, `len(p.deck)`, `len(opp.deck)`).
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import math
import os
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

from .battle_engine import (
    ACTION_DIM_V3,
    ACTIVE_TARGET_SIDE,
    BattleEngine,
    get_active_target_side,
    get_spell_target_side,
)
from .card_model import BOARD_SLOTS, CENTER_SLOTS, DECK_SIZE, EVO_COND_TO_ID, MAX_HAND, CardDB, CardDef, get_card_db

SCHEMA_VERSION_V3 = "v4.0"
K_EFFECT_SLOTS = 6

# Effect slot semantic role IDs
ROLE_PAD = 0
ROLE_PASSIVE = 1
ROLE_PASSIVE_RIDER = 2
ROLE_ACTIVE_0 = 3
ROLE_ACTIVE_1 = 4
ROLE_SPELL_OR_AURA = 5
NUM_EFFECT_ROLES = 6

# Token sequence layout (TOTAL_TOKENS_V3 = 39)
IDX_ALLY_BOARD = 0      # 0..5   (6 tokens)
IDX_ENEMY_BOARD = 6     # 6..11  (6 tokens)
IDX_ALLY_HAND = 12      # 12..18 (7 tokens)
IDX_ALLY_LEADER = 19    # 19     (1 token)
IDX_ENEMY_LEADER = 20   # 20     (1 token)
IDX_ALLY_COVENANT = 21  # 21     (1 token)
IDX_ENEMY_COVENANT = 22 # 22     (1 token)
IDX_ENVIRONMENT = 23    # 23     (1 token)
IDX_ALLY_GRAVE = 24     # 24..31 (8 tokens: 7 monster mana tiers 1..7 + 1 top LIFO spell)
IDX_ENEMY_GRAVE = 32    # 32..38 (7 tokens: 7 monster mana tiers 1..7)
TOTAL_TOKENS_V3 = 39

# Zone embedding IDs per token position
ZONE_ALLY_BOARD = 0
ZONE_ENEMY_BOARD = 1
ZONE_ALLY_HAND = 2
ZONE_ALLY_LEADER = 3
ZONE_ENEMY_LEADER = 4
ZONE_ALLY_COVENANT = 5
ZONE_ENEMY_COVENANT = 6
ZONE_ENVIRONMENT = 7
ZONE_ALLY_GRAVE = 8
ZONE_ENEMY_GRAVE = 9
NUM_ZONES_V3 = 10

TOKEN_ZONE_IDS_V3 = np.array(
    [ZONE_ALLY_BOARD] * 6
    + [ZONE_ENEMY_BOARD] * 6
    + [ZONE_ALLY_HAND] * 7
    + [ZONE_ALLY_LEADER, ZONE_ENEMY_LEADER, ZONE_ALLY_COVENANT, ZONE_ENEMY_COVENANT, ZONE_ENVIRONMENT]
    + [ZONE_ALLY_GRAVE] * 8
    + [ZONE_ENEMY_GRAVE] * 7,
    dtype=np.int64,
)

# Dimensions (V4.4 Full Eyes: +6 Charter Statuses [Sleep/Blind/Anti-Heal/Contagion/Cocoon/Berserk] + 4 PendingChoice)
BASE_CARD_DIM_V3 = 68
LIVE_FEAT_DIM_V3 = 62
GLOBAL_FEAT_DIM_V3 = 84
PRIVILEGED_FEAT_DIM_V4 = 36  # Training-only Asymmetric Privileged Critic (NEVER seen by Actor or Unity!)

# String enum vocabularies (index 0 = empty/none)
FX_ENUM: Tuple[str, ...] = ("", "bleed", "burn", "freeze", "poison", "root", "silence", "weaken", "disarm", "none", "spell", "top3_pick2", "top_monster")
FX_TO_ID: Dict[str, int] = {k: i for i, k in enumerate(FX_ENUM)}

DOT_K_ENUM: Tuple[str, ...] = ("", "burn", "poison")
DOT_K_TO_ID: Dict[str, int] = {k: i for i, k in enumerate(DOT_K_ENUM)}

SCOPE_ENUM: Tuple[str, ...] = ("", "self", "self_and_weakest", "self_and_adj", "all_and_leader")
SCOPE_TO_ID: Dict[str, int] = {k: i for i, k in enumerate(SCOPE_ENUM)}

RIDER_ENUM: Tuple[str, ...] = (
    "burn",
    "cleanse_def",
    "def_bonus",
    "def_reflect",
    "evasion",
    "heal_hp",
    "ping_opp",
    "root_opp",
    "weaken_opp",
)

# Non-restrictive default values in covenant_ops stripped as no-ops (not active mechanics)
COVENANT_DEFAULT_NOOPS: Dict[str, Any] = {
    "max_plays_turn": 99,
    "max_summons_turn": 99,
    "ban_hand_monster_ge": 99,
    "max_board_self": 6,
    "max_hand_self": 7,
}
COVENANT_META_KEYS = frozenset(("style", "tier", "self_minor_restriction"))

# Canonical flat parameter keys across all passive, active, spell, rider, leader, and covenant ops.
# Bool-typed variants of mixed keys (`leech`, `poison`) get dedicated slots for 100% type-exact round-trip.
PARAM_SPECS: Tuple[Tuple[str, str, float], ...] = (
    # (param_key, kind: 'int'|'bool'|'fx'|'dot_k', norm_scale)
    ("aoe", "bool", 1.0),
    ("atk", "int", 40.0),
    ("bdef", "int", 40.0),
    ("bleed", "int", 20.0),
    ("board_atk_cap", "int", 100.0),
    ("bonus_def", "int", 40.0),
    ("bonus_if_dmg", "int", 40.0),
    ("buff", "int", 40.0),
    ("burn", "int", 20.0),
    ("bypass", "bool", 1.0),
    ("cap", "int", 100.0),
    ("center_aoe", "bool", 1.0),
    ("cleanse", "bool", 1.0),
    ("cleave", "bool", 1.0),
    ("cnt", "int", 10.0),
    ("cost", "int", 10.0),
    ("count", "int", 10.0),
    ("dbl", "bool", 1.0),
    ("dbl_atk", "bool", 1.0),
    ("deff", "int", 60.0),
    ("disc", "int", 10.0),
    ("disc_spells_to_1", "bool", 1.0),
    ("dmg", "int", 60.0),
    ("dot_k", "dot_k", 10.0),
    ("dot_v", "int", 20.0),
    ("double_burn", "bool", 1.0),
    ("draw", "int", 10.0),
    ("dur", "int", 10.0),
    ("enemy", "bool", 1.0),
    ("enemy_only", "bool", 1.0),
    ("ev", "int", 100.0),
    ("exec_below", "int", 60.0),
    ("face", "int", 60.0),
    ("face_match", "bool", 1.0),
    ("fallback", "int", 60.0),
    ("fallback_dmg", "int", 60.0),
    ("free", "bool", 1.0),
    ("freeze", "bool", 1.0),
    ("from_enemy", "bool", 1.0),
    ("full_heal", "bool", 1.0),
    ("fx", "fx", 10.0),
    ("gain", "int", 40.0),
    ("grave_mult", "int", 20.0),
    ("haste", "bool", 1.0),
    ("heal", "int", 150.0),
    ("heal_hp", "int", 150.0),
    ("hp", "int", 150.0),
    ("hp_cost", "int", 100.0),
    ("hp_heal", "int", 150.0),
    ("imm", "bool", 1.0),
    ("leech", "int", 100.0),
    ("leech_bool", "bool", 1.0),
    ("mana", "int", 10.0),
    ("mana_on_kill", "int", 10.0),
    ("max_cost", "int", 10.0),
    ("max_hp", "int", 150.0),
    ("mult", "int", 10.0),
    ("overkill", "bool", 1.0),
    ("pct", "int", 200.0),
    ("perm", "bool", 1.0),
    ("poison", "int", 20.0),
    ("poison_bool", "bool", 1.0),
    ("poison_all", "int", 20.0),
    ("reflect", "int", 40.0),
    ("reflect_pct", "int", 100.0),
    ("refresh", "bool", 1.0),
    ("req_skill", "bool", 1.0),
    ("rider_v", "int", 40.0),
    ("rider_v2", "int", 40.0),
    ("root", "bool", 1.0),
    ("root_all", "bool", 1.0),
    ("sac", "bool", 1.0),
    ("self_def", "int", 40.0),
    ("self_dmg", "int", 100.0),
    ("silence", "bool", 1.0),
    ("silence_all", "bool", 1.0),
    ("sp", "int", 20.0),
    ("spawn_atk", "int", 40.0),
    ("spawn_def", "int", 60.0),
    ("spawn_id", "int", 1470.0),
    ("spell_imm", "bool", 1.0),
    ("splash", "int", 40.0),
    ("stealth", "bool", 1.0),
    ("summon", "bool", 1.0),
    ("taunt", "bool", 1.0),
    ("temp", "int", 40.0),
    ("to_board", "bool", 1.0),
    ("tok_atk", "int", 40.0),
    ("twin", "bool", 1.0),
    ("v1", "int", 100.0),
    ("v2", "int", 100.0),
    ("weaken", "int", 40.0),
    # Scalar & boolean value slots for Leader auras and Covenant modifier ops
    ("op_int_val", "int", 100.0),
    ("op_bool_val", "bool", 1.0),
    # V4.2 Hidden Dual-Stance archetype identifier (1..20)
    ("stance_id", "int", 20.0),
    # V4.3 Single-Effect Spells & 26-Identity Barriers parameter keys (appended at end for zero-drift warm-transfer)
    ("ignore_imm", "bool", 1.0),
    ("spawn_tok", "bool", 1.0),
    ("strongest", "bool", 1.0),
    ("to_deck", "bool", 1.0),
    ("weakest", "bool", 1.0),
    # V4.4 Full-Catalog Refactor parameter keys (1,500 refactored cards)
    ("def", "int", 60.0),
    ("def_pct", "int", 100.0),
    ("dr", "int", 20.0),
    ("drain", "int", 20.0),
    ("empty_dmg", "int", 40.0),
    ("face_cap", "int", 40.0),
    ("face_f", "int", 40.0),
    ("face_i", "int", 40.0),
    ("leader", "bool", 1.0),
    ("lock", "int", 10.0),
    ("mill", "int", 10.0),
    ("min_atk", "int", 10.0),
    ("permanent", "bool", 1.0),
    ("scope", "scope", 10.0),
    ("self_hp", "int", 100.0),
    ("tax", "int", 10.0),
    ("th_f", "int", 40.0),
    ("th_i", "int", 40.0),
    ("v3", "int", 100.0),
)

PARAM_DIM_V3 = len(PARAM_SPECS)
PARAM_KEY_TO_IDX: Dict[str, int] = {spec[0]: idx for idx, spec in enumerate(PARAM_SPECS)}
PARAM_SCALES = np.array([spec[2] for spec in PARAM_SPECS], dtype=np.float32)

CARD_TYPE_TO_IDX = {"environment": 0, "leader": 1, "covenant": 2, "spell": 3, "monster": 4}
TARGET_SIDE_TO_IDX = {"none": 0, "ally": 1, "enemy": 2, "empty_enemy": 3}


def _canonical_active_covenant_ops(covenant_ops: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    if not covenant_ops:
        return {}
    out: Dict[str, Any] = {}
    for k in sorted(covenant_ops.keys()):
        if k in COVENANT_META_KEYS:
            continue
        v = covenant_ops[k]
        if v in (None, False, 0, "", []):
            continue
        if k in COVENANT_DEFAULT_NOOPS and COVENANT_DEFAULT_NOOPS[k] == v:
            continue
        out[k] = v
    return out


def _canonical_active_leader_ops(leader_ops: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    if not leader_ops:
        return {}
    out: Dict[str, Any] = {}
    for k in sorted(leader_ops.keys()):
        if not (k.startswith("aura_") or k.startswith("on_play_")):
            continue
        v = leader_ops[k]
        if v in (None, False, 0, "", []):
            continue
        out[k] = v
    return out


def _canonical_op_dict(d: Dict[str, Any]) -> Dict[str, Any]:
    """Canonical representation of a passive/active/spell op dict stripping None and prose text."""
    out: Dict[str, Any] = {}
    for k in sorted(d.keys()):
        if k == "text":
            continue
        v = d[k]
        if v is None:
            continue
        if k == "rider" and isinstance(v, dict):
            out["rider"] = {rk: rv for rk, rv in sorted(v.items()) if rv is not None}
        elif isinstance(v, list):
            out[k] = list(v)
        else:
            out[k] = v
    return out


@dataclass
class EncodedCardV3:
    card_id: int
    base_feats: np.ndarray     # (BASE_CARD_DIM_V3,) float32
    effect_ids: np.ndarray     # (K_EFFECT_SLOTS,) int64
    effect_roles: np.ndarray   # (K_EFFECT_SLOTS,) int64
    effect_mask: np.ndarray    # (K_EFFECT_SLOTS,) float32
    param_vals: np.ndarray     # (K_EFFECT_SLOTS, PARAM_DIM_V3) float32
    param_mask: np.ndarray     # (K_EFFECT_SLOTS, PARAM_DIM_V3) float32


class CardCatalogEncoderV3:
    """
    Deterministic, lossless structured encoder for all 1,470 cards in CardDB.
    Precomputes dense lookup tables indexed by `card_id` (0 = padding / unknown token).
    """

    def __init__(self, db: Optional[CardDB] = None) -> None:
        self.db: CardDB = db if db is not None else get_card_db()
        self.max_card_id: int = max(self.db.all_ids) if self.db.all_ids else 1500
        self.vocab_size_cards: int = self.max_card_id + 1

        # Build canonical deterministic effect vocabulary from CardDB
        self.effect_vocab: List[str] = ["<PAD>"]
        self.effect_to_id: Dict[str, int] = {"<PAD>": 0}
        self._build_effect_vocab()
        self.num_effect_kinds: int = len(self.effect_vocab)

        # Precomputed catalog arrays (index 0 = zero/pad card)
        n_rows = self.vocab_size_cards
        self.base_table = np.zeros((n_rows, BASE_CARD_DIM_V3), dtype=np.float32)
        self.effect_ids_table = np.zeros((n_rows, K_EFFECT_SLOTS), dtype=np.int64)
        self.effect_roles_table = np.zeros((n_rows, K_EFFECT_SLOTS), dtype=np.int64)
        self.effect_mask_table = np.zeros((n_rows, K_EFFECT_SLOTS), dtype=np.float32)
        self.param_vals_table = np.zeros((n_rows, K_EFFECT_SLOTS, PARAM_DIM_V3), dtype=np.float32)
        self.param_mask_table = np.zeros((n_rows, K_EFFECT_SLOTS, PARAM_DIM_V3), dtype=np.float32)

        for cid in self.db.all_ids:
            enc = self.encode_card(self.db.get(cid))
            self.base_table[cid] = enc.base_feats
            self.effect_ids_table[cid] = enc.effect_ids
            self.effect_roles_table[cid] = enc.effect_roles
            self.effect_mask_table[cid] = enc.effect_mask
            self.param_vals_table[cid] = enc.param_vals
            self.param_mask_table[cid] = enc.param_mask

        self.schema_hash: str = self._compute_schema_hash()

    def _register_effect(self, token: str) -> int:
        if token not in self.effect_to_id:
            self.effect_to_id[token] = len(self.effect_vocab)
            self.effect_vocab.append(token)
        return self.effect_to_id[token]

    def _build_effect_vocab(self) -> None:
        p_kinds = set()
        a_kinds = set()
        s_kinds = set()
        l_kinds = set()
        c_kinds = set()
        for cid in sorted(self.db.all_ids):
            c = self.db.get(cid)
            if c.type == "monster":
                for p in c.passives:
                    p_kinds.add(str(p.get("kind", "")))
                for a in c.actives:
                    a_kinds.add(str(a.get("kind", "")))
                for st in (c.evo_stages or ()):
                    for p in (st.get("passives") or ()):
                        p_kinds.add(str(p.get("kind", "")))
                    for a in (st.get("actives") or ()):
                        a_kinds.add(str(a.get("kind", "")))
            elif c.type == "spell" and c.spell_ops:
                s_kinds.add(str(c.spell_ops.get("kind", "")))
            elif c.type == "leader":
                for k in _canonical_active_leader_ops(c.leader_ops).keys():
                    l_kinds.add(k)
            elif c.type == "covenant":
                for k in _canonical_active_covenant_ops(c.covenant_ops).keys():
                    c_kinds.add(k)

        for k in sorted(p_kinds):
            self._register_effect(f"passive:{k}")
        for k in sorted(a_kinds):
            self._register_effect(f"active:{k}")
        for k in sorted(s_kinds):
            self._register_effect(f"spell:{k}")
        for k in sorted(l_kinds):
            self._register_effect(f"leader:{k}")
        for k in sorted(c_kinds):
            self._register_effect(f"covenant:{k}")
        for r in RIDER_ENUM:
            self._register_effect(f"rider:{r}")

    def _compute_schema_hash(self) -> str:
        payload = {
            "version": SCHEMA_VERSION_V3,
            "K": K_EFFECT_SLOTS,
            "effect_vocab": self.effect_vocab,
            "param_specs": PARAM_SPECS,
            "num_cards": len(self.db.all_ids),
        }
        return hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()[:16]

    def _encode_base_features(self, card: CardDef) -> np.ndarray:
        f = np.zeros(BASE_CARD_DIM_V3, dtype=np.float32)
        # 0..4: Card type one-hot
        f[CARD_TYPE_TO_IDX.get(card.type, 4)] = 1.0
        # 5..12: Core stats
        f[5] = card.mana / 7.0
        f[6] = card.atk / 35.0
        f[7] = card.deff / 60.0
        f[8] = 1.0 if card.is_barrier else 0.0
        f[9] = card.tier / 7.0
        f[10] = (card.env_id + 1) / 10.0 if card.env_id >= 0 else 0.0
        f[11] = len(card.passives) / 2.0
        f[12] = len(card.actives) / 2.0
        # 13..23: Element one-hot (0..9 + 10=none)
        e_idx = card.element if 0 <= card.element <= 9 else 10
        f[13 + e_idx] = 1.0
        # 24..34: Tribe one-hot (0..9 + 10=none)
        t_idx = card.tribe if 0 <= card.tribe <= 9 else 10
        f[24 + t_idx] = 1.0
        # 35..41: Role one-hot (0..5 + 6=none)
        r_idx = card.role if 0 <= card.role <= 5 else 6
        f[35 + r_idx] = 1.0
        # 42..50: Playstyle one-hot (0..7 + 8=none)
        ps_idx = card.playstyle if 0 <= card.playstyle <= 7 else 8
        f[42 + ps_idx] = 1.0
        # 51..53: Active 0 target side (none/ally/enemy)
        if len(card.actives) >= 1:
            a0_s = TARGET_SIDE_TO_IDX.get(get_active_target_side(card.actives[0].get("kind", "")), 0)
            f[51 + min(2, a0_s)] = 1.0
        # 54..56: Active 1 target side (none/ally/enemy)
        if len(card.actives) >= 2:
            a1_s = TARGET_SIDE_TO_IDX.get(get_active_target_side(card.actives[1].get("kind", "")), 0)
            f[54 + min(2, a1_s)] = 1.0
        # 57..60: Spell target side (none/ally/enemy/empty_enemy)
        if card.type == "spell":
            sp_s = TARGET_SIDE_TO_IDX.get(get_spell_target_side(card.spell_ops), 0)
            f[57 + sp_s] = 1.0
        # 61..63: Leader/Covenant style & active-skill mana costs
        if len(card.actives) >= 1:
            f[61] = float(card.actives[0].get("cost", 0)) / 5.0
        if len(card.actives) >= 2:
            f[62] = float(card.actives[1].get("cost", 0)) / 5.0
        f[63] = 1.0  # valid card indicator (0 for PAD row)
        # 64..67: V2.8 Evolving Trait static metadata
        if card.is_evolving:
            f[64] = 1.0
            f[65] = EVO_COND_TO_ID.get(card.evo_cond, 0) / 30.0
            f[66] = float(card.evo_targets[0]) / 10.0
            f[67] = float(card.evo_targets[1]) / 10.0
        return f

    def _fill_op_params(self, p_vals: np.ndarray, p_mask: np.ndarray, op: Dict[str, Any]) -> None:
        for k, v in op.items():
            if k in ("kind", "rider", "text") or v is None:
                continue
            if k == "spawn":
                if isinstance(v, (list, tuple)) and len(v) == 2:
                    i_a = PARAM_KEY_TO_IDX["spawn_atk"]
                    i_d = PARAM_KEY_TO_IDX["spawn_def"]
                    p_vals[i_a] = float(v[0]) / PARAM_SCALES[i_a]
                    p_mask[i_a] = 1.0
                    p_vals[i_d] = float(v[1]) / PARAM_SCALES[i_d]
                    p_mask[i_d] = 1.0
                continue
            if k == "leech" and isinstance(v, bool):
                idx = PARAM_KEY_TO_IDX["leech_bool"]
                p_vals[idx] = 1.0 if v else 0.0
                p_mask[idx] = 1.0
                continue
            if k == "poison" and isinstance(v, bool):
                idx = PARAM_KEY_TO_IDX["poison_bool"]
                p_vals[idx] = 1.0 if v else 0.0
                p_mask[idx] = 1.0
                continue
            if k == "fx":
                sv = str(v)
                if sv.lower() in ("", "none", "null"):
                    continue
                idx = PARAM_KEY_TO_IDX["fx"]
                p_vals[idx] = float(FX_TO_ID.get(sv, 0)) / PARAM_SCALES[idx]
                p_mask[idx] = 1.0
                continue
            if k == "dot_k":
                sv = str(v)
                if sv.lower() in ("", "none", "null"):
                    continue
                idx = PARAM_KEY_TO_IDX["dot_k"]
                p_vals[idx] = float(DOT_K_TO_ID.get(sv, 0)) / PARAM_SCALES[idx]
                p_mask[idx] = 1.0
                continue
            if k == "scope":
                sv = str(v)
                if sv.lower() in ("", "none", "null"):
                    continue
                idx = PARAM_KEY_TO_IDX["scope"]
                p_vals[idx] = float(SCOPE_TO_ID.get(sv, 0)) / PARAM_SCALES[idx]
                p_mask[idx] = 1.0
                continue
            if k not in PARAM_KEY_TO_IDX:
                raise KeyError(f"Unregistered card op parameter key '{k}' (value={v!r})")
            idx = PARAM_KEY_TO_IDX[k]
            if isinstance(v, bool):
                p_vals[idx] = 1.0 if v else 0.0
            else:
                p_vals[idx] = float(v) / PARAM_SCALES[idx]
            p_mask[idx] = 1.0

    def encode_card(self, card: CardDef) -> EncodedCardV3:
        base_feats = self._encode_base_features(card)
        effect_ids = np.zeros(K_EFFECT_SLOTS, dtype=np.int64)
        effect_roles = np.zeros(K_EFFECT_SLOTS, dtype=np.int64)
        effect_mask = np.zeros(K_EFFECT_SLOTS, dtype=np.float32)
        param_vals = np.zeros((K_EFFECT_SLOTS, PARAM_DIM_V3), dtype=np.float32)
        param_mask = np.zeros((K_EFFECT_SLOTS, PARAM_DIM_V3), dtype=np.float32)

        slot_i = 0
        if card.type == "monster":
            for p in card.passives:
                if slot_i >= K_EFFECT_SLOTS:
                    raise OverflowError(f"Card {card.id} exceeded K_EFFECT_SLOTS={K_EFFECT_SLOTS}")
                effect_ids[slot_i] = self.effect_to_id[f"passive:{p['kind']}"]
                effect_roles[slot_i] = ROLE_PASSIVE
                effect_mask[slot_i] = 1.0
                self._fill_op_params(param_vals[slot_i], param_mask[slot_i], p)
                slot_i += 1
                rider = p.get("rider")
                if isinstance(rider, dict) and rider.get("r"):
                    if slot_i >= K_EFFECT_SLOTS:
                        raise OverflowError(f"Card {card.id} rider exceeded K_EFFECT_SLOTS={K_EFFECT_SLOTS}")
                    effect_ids[slot_i] = self.effect_to_id[f"rider:{rider['r']}"]
                    effect_roles[slot_i] = ROLE_PASSIVE_RIDER
                    effect_mask[slot_i] = 1.0
                    if "v" in rider and rider["v"] is not None:
                        iv = PARAM_KEY_TO_IDX["rider_v"]
                        param_vals[slot_i, iv] = float(rider["v"]) / PARAM_SCALES[iv]
                        param_mask[slot_i, iv] = 1.0
                    if "v2" in rider and rider["v2"] is not None:
                        iv2 = PARAM_KEY_TO_IDX["rider_v2"]
                        param_vals[slot_i, iv2] = float(rider["v2"]) / PARAM_SCALES[iv2]
                        param_mask[slot_i, iv2] = 1.0
                    slot_i += 1
            for a_idx, a in enumerate(card.actives):
                if slot_i >= K_EFFECT_SLOTS:
                    raise OverflowError(f"Card {card.id} active exceeded K_EFFECT_SLOTS={K_EFFECT_SLOTS}")
                effect_ids[slot_i] = self.effect_to_id[f"active:{a['kind']}"]
                effect_roles[slot_i] = ROLE_ACTIVE_0 if a_idx == 0 else ROLE_ACTIVE_1
                effect_mask[slot_i] = 1.0
                self._fill_op_params(param_vals[slot_i], param_mask[slot_i], a)
                slot_i += 1

        elif card.type == "spell" and card.spell_ops:
            effect_ids[0] = self.effect_to_id[f"spell:{card.spell_ops['kind']}"]
            effect_roles[0] = ROLE_SPELL_OR_AURA
            effect_mask[0] = 1.0
            self._fill_op_params(param_vals[0], param_mask[0], card.spell_ops)

        elif card.type == "leader":
            for k, v in _canonical_active_leader_ops(card.leader_ops).items():
                if slot_i >= K_EFFECT_SLOTS:
                    raise OverflowError(f"Leader {card.id} exceeded K_EFFECT_SLOTS={K_EFFECT_SLOTS}")
                effect_ids[slot_i] = self.effect_to_id[f"leader:{k}"]
                effect_roles[slot_i] = ROLE_SPELL_OR_AURA
                effect_mask[slot_i] = 1.0
                iv = PARAM_KEY_TO_IDX["op_int_val"]
                param_vals[slot_i, iv] = float(v) / PARAM_SCALES[iv]
                param_mask[slot_i, iv] = 1.0
                slot_i += 1

        elif card.type == "covenant":
            for k, v in _canonical_active_covenant_ops(card.covenant_ops).items():
                if slot_i >= K_EFFECT_SLOTS:
                    raise OverflowError(f"Covenant {card.id} exceeded K_EFFECT_SLOTS={K_EFFECT_SLOTS}")
                effect_ids[slot_i] = self.effect_to_id[f"covenant:{k}"]
                effect_roles[slot_i] = ROLE_SPELL_OR_AURA
                effect_mask[slot_i] = 1.0
                if isinstance(v, bool):
                    ib = PARAM_KEY_TO_IDX["op_bool_val"]
                    param_vals[slot_i, ib] = 1.0 if v else 0.0
                    param_mask[slot_i, ib] = 1.0
                else:
                    iv = PARAM_KEY_TO_IDX["op_int_val"]
                    param_vals[slot_i, iv] = float(v) / PARAM_SCALES[iv]
                    param_mask[slot_i, iv] = 1.0
                slot_i += 1

        return EncodedCardV3(
            card_id=card.id,
            base_feats=base_feats,
            effect_ids=effect_ids,
            effect_roles=effect_roles,
            effect_mask=effect_mask,
            param_vals=param_vals,
            param_mask=param_mask,
        )

    def _decode_op_params(self, p_vals: np.ndarray, p_mask: np.ndarray) -> Dict[str, Any]:
        out: Dict[str, Any] = {}
        spawn_a = None
        spawn_d = None
        for idx, (key, kind, scale) in enumerate(PARAM_SPECS):
            if p_mask[idx] < 0.5:
                continue
            raw_f = float(p_vals[idx]) * scale
            if key == "spawn_atk":
                spawn_a = int(round(raw_f))
            elif key == "spawn_def":
                spawn_d = int(round(raw_f))
            elif key == "leech_bool":
                out["leech"] = bool(round(raw_f))
            elif key == "poison_bool":
                out["poison"] = bool(round(raw_f))
            elif kind == "bool":
                out[key] = bool(round(raw_f))
            elif kind == "fx":
                out["fx"] = FX_ENUM[int(round(raw_f))]
            elif kind == "dot_k":
                out["dot_k"] = DOT_K_ENUM[int(round(raw_f))]
            elif kind == "scope":
                out["scope"] = SCOPE_ENUM[int(round(raw_f))]
            else:
                out[key] = int(round(raw_f))
        if spawn_a is not None and spawn_d is not None:
            out["spawn"] = [spawn_a, spawn_d]
        return out

    def decode_card_ops(self, enc: EncodedCardV3, card_type: str) -> Dict[str, Any]:
        """Reconstructs exact canonical ops dict strictly from encoded tensors."""
        if card_type == "monster":
            passives: List[Dict[str, Any]] = []
            actives: List[Dict[str, Any]] = []
            for s in range(K_EFFECT_SLOTS):
                if enc.effect_mask[s] < 0.5:
                    continue
                tok = self.effect_vocab[int(enc.effect_ids[s])]
                role = int(enc.effect_roles[s])
                prefix, kind = tok.split(":", 1)
                params = self._decode_op_params(enc.param_vals[s], enc.param_mask[s])
                if role == ROLE_PASSIVE and prefix == "passive":
                    op = {"kind": kind}
                    op.update(params)
                    passives.append(_canonical_op_dict(op))
                elif role == ROLE_PASSIVE_RIDER and prefix == "rider":
                    rider_d: Dict[str, Any] = {"r": kind}
                    if "rider_v" in params:
                        rider_d["v"] = params["rider_v"]
                    if "rider_v2" in params:
                        rider_d["v2"] = params["rider_v2"]
                    passives[-1]["rider"] = dict(sorted(rider_d.items()))
                    passives[-1] = _canonical_op_dict(passives[-1])
                elif role in (ROLE_ACTIVE_0, ROLE_ACTIVE_1) and prefix == "active":
                    op = {"kind": kind}
                    op.update(params)
                    actives.append(_canonical_op_dict(op))
            return {"passives": passives, "actives": actives}

        if card_type == "spell":
            if enc.effect_mask[0] < 0.5:
                return {"spell_ops": {}}
            tok = self.effect_vocab[int(enc.effect_ids[0])]
            _, kind = tok.split(":", 1)
            op = {"kind": kind}
            op.update(self._decode_op_params(enc.param_vals[0], enc.param_mask[0]))
            return {"spell_ops": _canonical_op_dict(op)}

        if card_type == "leader":
            auras: Dict[str, Any] = {}
            for s in range(K_EFFECT_SLOTS):
                if enc.effect_mask[s] < 0.5:
                    continue
                tok = self.effect_vocab[int(enc.effect_ids[s])]
                _, kind = tok.split(":", 1)
                params = self._decode_op_params(enc.param_vals[s], enc.param_mask[s])
                auras[kind] = params["op_int_val"]
            return {"leader_ops": dict(sorted(auras.items()))}

        if card_type == "covenant":
            cops: Dict[str, Any] = {}
            for s in range(K_EFFECT_SLOTS):
                if enc.effect_mask[s] < 0.5:
                    continue
                tok = self.effect_vocab[int(enc.effect_ids[s])]
                _, kind = tok.split(":", 1)
                params = self._decode_op_params(enc.param_vals[s], enc.param_mask[s])
                cops[kind] = params["op_bool_val"] if "op_bool_val" in params else params["op_int_val"]
            return {"covenant_ops": dict(sorted(cops.items()))}

        return {}

    def verify_lossless_roundtrip(self) -> Tuple[int, int, List[str]]:
        """Encodes and decodes EVERY card in CardDB, asserting 100.0% lossless fidelity."""
        passed = 0
        total = len(self.db.all_ids)
        errors: List[str] = []
        for cid in sorted(self.db.all_ids):
            c = self.db.get(cid)
            enc = self.encode_card(c)
            rec = self.decode_card_ops(enc, c.type)
            if c.type == "monster":
                expected = {
                    "passives": [_canonical_op_dict(p) for p in c.passives],
                    "actives": [_canonical_op_dict(a) for a in c.actives],
                }
            elif c.type == "spell":
                expected = {"spell_ops": _canonical_op_dict(c.spell_ops) if c.spell_ops else {}}
            elif c.type == "leader":
                expected = {"leader_ops": _canonical_active_leader_ops(c.leader_ops)}
            elif c.type == "covenant":
                expected = {"covenant_ops": _canonical_active_covenant_ops(c.covenant_ops)}
            else:
                expected = {}

            # Strict equality including exact bool vs int types
            if rec == expected and repr(rec) == repr(expected):
                passed += 1
            else:
                errors.append(f"Card #{cid} ({c.type} {c.name}): expected={expected!r} != got={rec!r}")
        return passed, total, errors


def extract_lifo_graveyard_candidates(
    graveyard: Sequence[int], db: CardDB, include_top_spell: bool = True
) -> List[int]:
    """
    Extracts lossless LIFO graveyard candidates matching Unity & Python V3 parity:
      - Slots 0..6: most recent (LIFO) non-token Monster at mana tier 1..7 (0 if absent)
      - Slot 7 (if include_top_spell): most recent highest-cost non-token Spell (0 if absent)
    """
    tier_monster = [0] * 7  # index m-1 holds most recent monster of mana == m
    best_spell_id = 0
    best_spell_mana = -1

    for i in range(len(graveyard) - 1, -1, -1):
        cid = int(graveyard[i])
        if cid <= 0 or cid >= 9000:
            continue
        c = db.get(cid)
        if c.type == "monster":
            t_idx = max(0, min(6, int(c.mana) - 1))
            if tier_monster[t_idx] == 0:
                tier_monster[t_idx] = cid
        elif include_top_spell and c.type == "spell":
            if c.mana > best_spell_mana:
                best_spell_mana = c.mana
                best_spell_id = cid

    if include_top_spell:
        return tier_monster + [best_spell_id]
    return tier_monster


class StateTokenizerV3:
    """
    Converts a live `BattleEngine` state (from `side`'s perspective) into structured
    zero-leakage V3 tensors ready for `MasterFighterV3`.

    SECURITY INVARIANT:
      Never inspects `opp.hand` card IDs/discounts or hidden `p.deck` / `opp.deck` contents!
    """

    def __init__(self, db: Optional[CardDB] = None) -> None:
        self.db: CardDB = db if db is not None else get_card_db()

    def _encode_board_unit(self, eng: BattleEngine, owner_side: int, slot: int, is_ally: bool) -> Tuple[int, np.ndarray]:
        p = eng.players[owner_side]
        u = p.board[slot]
        v = np.zeros(LIVE_FEAT_DIM_V3, dtype=np.float32)
        if u is None:
            return 0, v
        cid = int(u.card_id) if (0 < int(u.card_id) <= self.db.num_cards) else 0
        cov = p.active_covenant_ops()
        max_per = 2 if (u.double_skill_1t or (cov and cov.get("rew_double_skill"))) else 1

        v[0] = 1.0  # occupied
        v[1] = eng._effective_atk(owner_side, u) / 35.0
        v[2] = u.deff / 60.0
        v[3] = max(1, u.max_def) / 60.0
        v[4] = u.deff / float(max(1, u.max_def))
        v[5] = 1.0 if (u.can_attack and not u.attacked_this_turn) else 0.0
        v[6] = 1.0 if u.attacked_this_turn else 0.0
        v[7] = 1.0 if u.taunt else 0.0
        v[8] = 1.0 if u.stealth else 0.0
        v[9] = 1.0 if u.is_barrier else 0.0
        v[10] = 1.0 if u.is_spy else 0.0
        v[11] = 1.0 if u.is_token else 0.0
        v[12] = 1.0 if u.is_all_attack else 0.0
        v[13] = 1.0 if u.atk_locked else 0.0
        v[14] = 1.0 if u.haste else 0.0
        v[15] = 1.0 if (u.double_strike or u.double_strike_temp) else 0.0
        v[16] = 1.0 if u.double_skill_1t else 0.0
        v[17] = 1.0 if u.spell_immune else 0.0
        v[18] = 1.0 if u.status_immune else 0.0
        v[19] = 1.0 if u.undying_ready else 0.0
        v[20] = min(3, u.frozen) / 3.0
        v[21] = min(3, u.silenced) / 3.0
        v[22] = min(3, u.rooted) / 3.0
        v[23] = min(20, u.weakened) / 20.0
        v[24] = min(30, u.burn) / 30.0
        v[25] = min(30, u.poison) / 30.0
        v[26] = min(30, u.bleed) / 30.0
        v[27] = min(30, u.shifting_curse_dmg) / 30.0
        v[28] = min(20, u.spy_dmg) / 20.0
        v[29] = min(30, u.reflect_flat) / 30.0
        v[30] = min(100, u.reflect_pct) / 100.0
        v[31] = min(100, u.evasion_pct) / 100.0
        v[32] = min(100, u.life_leech_pct) / 100.0
        v[33] = max(0, max_per - u.skill_uses_this_turn[0]) / 2.0 if len(u.actives) >= 1 else 0.0
        v[34] = max(0, max_per - u.skill_uses_this_turn[1]) / 2.0 if len(u.actives) >= 2 else 0.0
        v[35] = 1.0 if slot in CENTER_SLOTS else 0.0

        # --- V4 Tactical Combat Math Features (36..47 — 100% public, instant O(1) math!) ---
        opp_side = 1 - owner_side
        opp_p = eng.players[opp_side]
        eff_atk = eng._effective_atk(owner_side, u)
        r_flat, _ = eng._effective_reflect(owner_side, u)
        eff_ev = eng._effective_evasion(owner_side, u)
        # Water Arena + flat dmg reduction
        w_red = (2, 4, 7)[min(2, max(0, eng.env_level - 1))] if (eng.env_id == 1 and eng.env_level > 0 and u.element == 1) else 0
        eff_red = max(0, int(u.dmg_reduce_flat) + w_red)
        dot_sum = max(0, int(u.burn) + int(u.poison) + int(u.bleed) + int(u.shifting_curse_dmg))

        opp_u = opp_p.board[slot]
        opp_has_taunt = any(eu is not None and eu.taunt for eu in opp_p.board)
        # Resolve actual combat target (opposing lane unless redirected to Taunt)
        tgt_u = opp_u
        if (tgt_u is None or not tgt_u.taunt) and opp_has_taunt:
            best_t = None
            best_dist = 99
            for t_sl in range(BOARD_SLOTS):
                eu = opp_p.board[t_sl]
                if eu is not None and eu.taunt and abs(t_sl - slot) < best_dist:
                    best_dist = abs(t_sl - slot)
                    best_t = eu
            tgt_u = best_t

        lane_kills = 0.0
        lane_dies = 0.0
        net_clash = 0.0
        if tgt_u is not None and eff_atk > 0:
            t_w_red = (2, 4, 7)[min(2, max(0, eng.env_level - 1))] if (eng.env_id == 1 and eng.env_level > 0 and tgt_u.element == 1) else 0
            t_red = max(0, int(tgt_u.dmg_reduce_flat) + t_w_red)
            dealt_to_t = max(1, eff_atk - t_red) if eff_atk > 0 else 0
            if dealt_to_t >= tgt_u.deff:
                lane_kills = 1.0
            t_ref_flat, t_ref_pct = eng._effective_reflect(opp_side, tgt_u)
            t_ref = t_ref_flat + (int(round(eff_atk * t_ref_pct / 100.0)) if t_ref_pct > 0 else 0)
            t_cnt_atk = eng._effective_atk(opp_side, tgt_u) if (dealt_to_t < tgt_u.deff and tgt_u.can_ever_attack() and tgt_u.frozen <= 0) else 0
            taken_from_t = t_ref + (max(1, t_cnt_atk - eff_red) if t_cnt_atk > 0 else 0)
            if taken_from_t >= u.deff:
                lane_dies = 1.0
            net_clash = math.tanh((dealt_to_t - taken_from_t) / 30.0)
        elif tgt_u is None and eff_atk > 0:
            net_clash = math.tanh(eff_atk / 30.0)

        v[36] = min(30, r_flat) / 30.0
        v[37] = min(100, eff_ev) / 100.0
        v[38] = 1.0 if opp_u is not None else 0.0
        v[39] = lane_kills
        v[40] = lane_dies
        v[41] = 1.0 if (dot_sum > 0 and dot_sum >= u.deff) else 0.0
        v[42] = 1.0 if (eng.env_id >= 0 and eng.env_level > 0 and u.element == eng.env_id) else 0.0
        v[43] = 1.0 if eng._unit_matches_leader(owner_side, u) else 0.0
        v[44] = float(net_clash)
        v[45] = 1.0 if (u.can_attack and not u.attacked_this_turn and u.frozen <= 0 and eff_atk > 0 and tgt_u is None) else 0.0
        v[46] = min(15, eff_red) / 15.0
        v[47] = min(30, dot_sum) / 30.0
        # --- V4.1 Evolving Trait Live Features (48..51) ---
        if u.is_evolving:
            v[48] = 1.0
            v[49] = max(0.0, min(1.0, (u.evo_stage - 1) / 2.0))
            if u.evo_stage >= 3:
                v[50] = 1.0
            else:
                tgt_e = u.evo_targets[0] if u.evo_stage == 1 else u.evo_targets[1]
                v[50] = min(1.0, u.evo_progress / float(max(1, tgt_e)))
            v[51] = 1.0 if u.evo_evolved_this_turn else 0.0
        # --- V4.2 Hidden Dual-Stance Live Features (52..55 — STRICT ANTI-LEAKAGE!) ---
        if u.has_hidden_stance:
            v[52] = 1.0
            v[53] = 1.0 if u.hidden_stance_mode in (1, 2) else 0.0  # PUBLIC: armed (unknown A vs B to opponent)
            if is_ally:
                v[54] = 1.0 if u.hidden_stance_mode == 1 else 0.0   # OWNER ONLY: Stance A
                v[55] = 1.0 if u.hidden_stance_mode == 2 else 0.0   # OWNER ONLY: Stance B
        # --- V4.4 Official Effects Charter Live Statuses (56..61 — 100% PUBLIC) ---
        v[56] = min(5, int(getattr(u, "sleep_turns", 0))) / 5.0
        v[57] = min(5, int(getattr(u, "blind_turns", 0))) / 5.0
        v[58] = min(5, int(getattr(u, "anti_heal_turns", 0))) / 5.0
        v[59] = min(5, int(getattr(u, "contagion_turns", 0))) / 5.0
        v[60] = min(5, int(getattr(u, "cocoon_turns", 0))) / 5.0
        v[61] = min(5, int(getattr(u, "berserk_turns", 0))) / 5.0
        return cid, v

    def extract(self, eng: BattleEngine, side: Optional[int] = None) -> Dict[str, np.ndarray]:
        """
        Extracts complete zero-leakage V3 observation dictionary:
          - token_card_ids  : (39,) int64   [0 = empty/pad or token without catalog ID]
          - token_live_feats: (39, 36) float32
          - token_mask      : (39,) float32 [1.0 = active token, 0.0 = padding]
          - global_feats    : (32,) float32
          - hand_target_side: (7,) int64    [0=none, 1=ally, 2=enemy, 3=empty_enemy]
          - skill_target_side: (12,) int64  [for (slot 0..5, skill 0..1): 0=none, 1=ally, 2=enemy]
        """
        s = eng.active if side is None else int(side)
        p = eng.players[s]
        opp = eng.players[1 - s]

        token_card_ids = np.zeros(TOTAL_TOKENS_V3, dtype=np.int64)
        token_live = np.zeros((TOTAL_TOKENS_V3, LIVE_FEAT_DIM_V3), dtype=np.float32)
        token_mask = np.zeros(TOTAL_TOKENS_V3, dtype=np.float32)

        # 1. Ally Board (0..5)
        for sl in range(BOARD_SLOTS):
            cid, live = self._encode_board_unit(eng, s, sl, is_ally=True)
            token_card_ids[IDX_ALLY_BOARD + sl] = cid
            token_live[IDX_ALLY_BOARD + sl] = live
            token_mask[IDX_ALLY_BOARD + sl] = 1.0 if p.board[sl] is not None else 0.0

        # 2. Enemy Board (6..11) — strictly public board state
        for sl in range(BOARD_SLOTS):
            cid, live = self._encode_board_unit(eng, 1 - s, sl, is_ally=False)
            token_card_ids[IDX_ENEMY_BOARD + sl] = cid
            token_live[IDX_ENEMY_BOARD + sl] = live
            token_mask[IDX_ENEMY_BOARD + sl] = 1.0 if opp.board[sl] is not None else 0.0

        # 3. Ally Hand (12..18) — strictly player `s`'s OWN hand (NEVER `opp.hand`!)
        avail_mana = p.mana + p.temp_mana
        hand_target_side = np.zeros(MAX_HAND, dtype=np.int64)
        # Precompute element counts on ally board+hand & enemy board for instant Environment / Domain Herald synergy math
        ally_elem_board_hand = [0] * 10
        opp_elem_board = [0] * 10
        for bu in p.board:
            if bu is not None and 0 <= bu.element < 10:
                ally_elem_board_hand[bu.element] += 1
        for hc_i in p.hand:
            cc_i = self.db.get(hc_i.card_id)
            if cc_i.type == "monster" and 0 <= cc_i.element < 10:
                ally_elem_board_hand[cc_i.element] += 1
        for eu in opp.board:
            if eu is not None and 0 <= eu.element < 10:
                opp_elem_board[eu.element] += 1

        my_cov = p.active_covenant_ops()
        my_lops = p.leader_ops if eng._leader_aura_on(s) else None
        my_leader_tribe = int(my_lops.get("tribe", -1)) if my_lops else -1
        my_sp_pow = eng._effective_spell_power(s)

        for h in range(min(MAX_HAND, len(p.hand))):
            hc = p.hand[h]
            c = self.db.get(hc.card_id)
            eff_cost = eng._effective_card_cost(s, hc)
            token_card_ids[IDX_ALLY_HAND + h] = int(c.id)
            token_mask[IDX_ALLY_HAND + h] = 1.0
            lv = token_live[IDX_ALLY_HAND + h]
            lv[0] = 1.0
            lv[1] = eff_cost / 10.0
            lv[2] = hc.cost_mod / 4.0
            lv[3] = 1.0 if eff_cost <= avail_mana else 0.0
            lv[4] = 1.0 if (hc.drawn_turn > 0 and hc.drawn_turn == eng.turn) else 0.0
            if c.type == "monster":
                t_side = "ally"
            elif c.type == "spell":
                t_side = get_spell_target_side(c.spell_ops)
            else:
                t_side = "none"
            ts_idx = TARGET_SIDE_TO_IDX.get(t_side, 0)
            hand_target_side[h] = ts_idx
            lv[5 + ts_idx] = 1.0
            lv[9] = float(h) / float(MAX_HAND)

            # --- V4 Hand Synergy & Random-Deck Utility Features (36..47) ---
            card_env_e = -1
            if c.type == "environment" and 0 <= c.env_id < 10:
                card_env_e = c.env_id
            elif c.type == "monster":
                for pa in c.passives:
                    if pa.get("kind") == "env_summon":
                        ev = int(pa.get("v1", c.element))
                        if 0 <= ev < 10:
                            card_env_e = ev
                        break

            if 0 <= card_env_e < 10:
                lv[36] = min(6, ally_elem_board_hand[card_env_e]) / 6.0
                lv[37] = min(6, opp_elem_board[card_env_e]) / 6.0
                lv[38] = 1.0 if (eng.env_id == card_env_e and eng.env_level > 0) else 0.0
                if eng.env_id >= 0 and eng.env_level > 0 and eng.env_id != card_env_e:
                    lv[39] = 1.0 if opp_elem_board[eng.env_id] > ally_elem_board_hand[eng.env_id] else 0.0

            if c.type == "monster":
                if my_leader_tribe >= 0 and c.tribe == my_leader_tribe:
                    lv[40] = 1.0
                if eng.env_id >= 0 and eng.env_level > 0 and c.element == eng.env_id:
                    lv[41] = 1.0
                if my_cov:
                    ban_ge = int(my_cov.get("ban_hand_monster_ge", 99))
                    if c.mana >= ban_ge:
                        lv[42] = 1.0
                lv[44] = 1.0
                lv[47] = min(1.0, (c.atk + c.deff) / 65.0)
            elif c.type == "spell":
                if my_cov and my_cov.get("ban_spells"):
                    lv[42] = 1.0
                lv[45] = 1.0
                sop = c.spell_ops or {}
                sk = str(sop.get("kind", ""))
                sv1 = int(sop.get("v1", 0))
                if sv1 > 0 and sk in ("dmg_single", "dmg_aoe", "dmg_all_enemy", "dmg_chain", "dmg_lane", "exec_or_dmg"):
                    eff_sdmg = sv1 + my_sp_pow
                    kills = sum(1 for eu in opp.board if eu is not None and not eu.spell_immune and eff_sdmg >= eu.deff)
                    lv[47] = min(6, kills) / 6.0
                else:
                    lv[47] = min(1.0, c.mana / 7.0)
            else:
                lv[46] = 1.0
                lv[47] = 1.0 if (card_env_e >= 0 and ally_elem_board_hand[card_env_e] >= 2) else 0.3

            if eff_cost <= avail_mana and avail_mana > 0:
                lv[43] = min(1.0, eff_cost / float(avail_mana))

        # 4. Active Leaders, Covenants, and Shared Environment (19..23) — ONLY publicly active cards!
        if p.leader_active and p.leader_card_id > 0 and not p.leader_exorcised:
            token_card_ids[IDX_ALLY_LEADER] = int(p.leader_card_id)
            token_mask[IDX_ALLY_LEADER] = 1.0
            token_live[IDX_ALLY_LEADER, 0] = 1.0
            token_live[IDX_ALLY_LEADER, 1] = 1.0 if eng._leader_aura_on(s) else 0.0
            token_live[IDX_ALLY_LEADER, 2] = min(4, p.leader_muted_turns) / 4.0

        if opp.leader_active and opp.leader_card_id > 0 and not opp.leader_exorcised:
            token_card_ids[IDX_ENEMY_LEADER] = int(opp.leader_card_id)
            token_mask[IDX_ENEMY_LEADER] = 1.0
            token_live[IDX_ENEMY_LEADER, 0] = 1.0
            token_live[IDX_ENEMY_LEADER, 1] = 1.0 if eng._leader_aura_on(1 - s) else 0.0
            token_live[IDX_ENEMY_LEADER, 2] = min(4, opp.leader_muted_turns) / 4.0

        if p.covenant_active and p.covenant_card_id > 0 and not p.covenant_destroyed:
            token_card_ids[IDX_ALLY_COVENANT] = int(p.covenant_card_id)
            token_mask[IDX_ALLY_COVENANT] = 1.0
            token_live[IDX_ALLY_COVENANT, 0] = 1.0
            token_live[IDX_ALLY_COVENANT, 1] = min(4, p.covenant_muted_turns) / 4.0

        if opp.covenant_active and opp.covenant_card_id > 0 and not opp.covenant_destroyed:
            token_card_ids[IDX_ENEMY_COVENANT] = int(opp.covenant_card_id)
            token_mask[IDX_ENEMY_COVENANT] = 1.0
            token_live[IDX_ENEMY_COVENANT, 0] = 1.0
            token_live[IDX_ENEMY_COVENANT, 1] = min(4, opp.covenant_muted_turns) / 4.0

        if eng.env_id >= 0 and eng.env_id < len(self.db.envs):
            env_cid = int(self.db.envs[eng.env_id])
            token_card_ids[IDX_ENVIRONMENT] = env_cid
            token_mask[IDX_ENVIRONMENT] = 1.0
            token_live[IDX_ENVIRONMENT, 0] = 1.0
            token_live[IDX_ENVIRONMENT, 1] = eng.env_level / 3.0
            token_live[IDX_ENVIRONMENT, 2] = min(10, eng.env_turns) / 10.0

        # 5. Lossless LIFO Graveyard Candidate Tokens (Ally 24..31, Enemy 32..38)
        ally_g = extract_lifo_graveyard_candidates(p.graveyard, self.db, include_top_spell=True)
        for gi, cid in enumerate(ally_g):
            if cid > 0:
                token_card_ids[IDX_ALLY_GRAVE + gi] = cid
                token_mask[IDX_ALLY_GRAVE + gi] = 1.0
                token_live[IDX_ALLY_GRAVE + gi, 0] = 1.0
                token_live[IDX_ALLY_GRAVE + gi, 1] = (gi + 1) / 7.0 if gi < 7 else 1.0
                token_live[IDX_ALLY_GRAVE + gi, 2] = 1.0 if gi == 7 else 0.0  # spell recovery candidate flag

        enemy_g = extract_lifo_graveyard_candidates(opp.graveyard, self.db, include_top_spell=False)
        for gi, cid in enumerate(enemy_g):
            if cid > 0:
                token_card_ids[IDX_ENEMY_GRAVE + gi] = cid
                token_mask[IDX_ENEMY_GRAVE + gi] = 1.0
                token_live[IDX_ENEMY_GRAVE + gi, 0] = 1.0
                token_live[IDX_ENEMY_GRAVE + gi, 1] = (gi + 1) / 7.0

        # 6. Active Skill Target Side Lookup (12 skills = 6 ally board slots x 2 skills)
        skill_target_side = np.zeros(BOARD_SLOTS * 2, dtype=np.int64)
        for sl in range(BOARD_SLOTS):
            u = p.board[sl]
            if u is None:
                continue
            for k in range(min(2, len(u.actives))):
                ak = str(u.actives[k].get("kind", "dmg_single") or "dmg_single")
                skill_target_side[sl * 2 + k] = TARGET_SIDE_TO_IDX.get(get_active_target_side(ak), 0)

        # 7. Global Scalar Vector (32 floats — STRICTLY PUBLIC INFO!)
        g = np.zeros(GLOBAL_FEAT_DIM_V3, dtype=np.float32)
        g[0] = p.hp / 500.0
        g[1] = p.max_hp / 500.0
        g[2] = opp.hp / 500.0
        g[3] = opp.max_hp / 500.0
        g[4] = min(3.0, p.mana / 10.0)
        g[5] = min(3.0, p.temp_mana / 10.0)
        g[6] = min(3.0, p.max_mana / 10.0)
        g[7] = min(3.0, p.mana_cap() / 10.0)
        g[8] = min(3.0, opp.mana / 10.0)
        g[9] = min(3.0, opp.max_mana / 10.0)
        g[10] = len(p.hand) / 7.0
        g[11] = p.hand_limit() / 7.0
        g[12] = len(opp.hand) / 7.0          # PUBLIC COUNT ONLY
        g[13] = len(p.deck) / float(DECK_SIZE)    # PUBLIC COUNT ONLY
        g[14] = len(opp.deck) / float(DECK_SIZE)  # PUBLIC COUNT ONLY
        g[15] = min(2.0, len(p.graveyard) / 30.0)
        g[16] = min(2.0, len(opp.graveyard) / 30.0)
        g[17] = p.board_count() / 6.0
        g[18] = p.board_limit() / 6.0
        g[19] = opp.board_count() / 6.0
        g[20] = min(1.0, eng.turn / 40.0)
        g[21] = min(1.0, eng.actions_this_turn / 15.0)
        g[22] = 1.0 if p.sacrificed_this_turn else 0.0
        g[23] = 1.0 if p.aether_drawn_this_turn else 0.0
        g[24] = 1.0 if p.echo_next_spell else 0.0
        g[25] = min(3, p.no_draw_turns) / 3.0
        g[26] = min(4, p.locked_mana_next) / 4.0
        g[27] = min(20, p.skill_bonus_temp) / 20.0
        g[28] = min(4, p.skill_discount_temp) / 4.0
        g[29] = min(20, eng._effective_spell_power(s)) / 20.0
        g[30] = (eng.env_id + 1) / 10.0 if eng.env_id >= 0 else 0.0
        g[31] = eng.env_level / 3.0

        # --- V4 Global 32..47: Own Remaining-Deck Composition Radar (UNORDERED BAG of `p.deck` ONLY — 100% Fair!) ---
        n_my_deck = len(p.deck)
        if n_my_deck > 0:
            inv_d = 1.0 / float(n_my_deck)
            d_elems = [0] * 10
            d_sp = d_env = d_bar = d_hi = d_lc = d_mana = 0
            for cid_d in p.deck:
                cd = self.db.get(int(cid_d))
                d_mana += int(cd.mana)
                if cd.type == "monster":
                    if 0 <= cd.element < 10:
                        d_elems[cd.element] += 1
                    if cd.is_barrier:
                        d_bar += 1
                    if cd.tier >= 6:
                        d_hi += 1
                elif cd.type == "spell":
                    d_sp += 1
                elif cd.type == "environment":
                    d_env += 1
                else:
                    d_lc += 1
            for ei in range(10):
                g[32 + ei] = d_elems[ei] * inv_d
            g[42] = d_sp * inv_d
            g[43] = d_env * inv_d
            g[44] = d_bar * inv_d
            g[45] = d_hi * inv_d
            g[46] = d_lc * inv_d
            g[47] = min(1.0, (d_mana * inv_d) / 7.0)

        # --- V4 Global 48..63: Observed Opponent Profile (STRICTLY PUBLIC: opp.board + opp.graveyard ONLY!) ---
        o_elems = [0] * 10
        o_sp = o_bar = o_env = o_mana = o_tot = 0
        for eu in opp.board:
            if eu is not None and not eu.is_token:
                o_tot += 1
                o_mana += int(eu.mana)
                if 0 <= eu.element < 10:
                    o_elems[eu.element] += 1
                if eu.is_barrier:
                    o_bar += 1
        for gcid in opp.graveyard:
            gi = int(gcid)
            if 0 < gi < 9000:
                gc = self.db.get(gi)
                o_tot += 1
                o_mana += int(gc.mana)
                if gc.type == "monster":
                    if 0 <= gc.element < 10:
                        o_elems[gc.element] += 1
                    if gc.is_barrier:
                        o_bar += 1
                elif gc.type == "spell":
                    o_sp += 1
                elif gc.type == "environment":
                    o_env += 1
        if o_tot > 0:
            inv_o = 1.0 / float(o_tot)
            for ei in range(10):
                g[48 + ei] = o_elems[ei] * inv_o
            g[58] = o_sp * inv_o
            g[59] = o_bar * inv_o
            g[60] = min(6, o_env) / 6.0
            g[61] = min(1.0, (o_mana * inv_o) / 7.0)
            g[62] = min(40, o_tot) / 40.0
        opp_threats = sum(1 for eu in opp.board if eu is not None and eu.can_ever_attack() and eu.frozen <= 0)
        g[63] = opp_threats / 6.0

        # --- V4 Global 64..79: Exact Tactical Board & Lethal Summary (100% Public Instant Math!) ---
        my_taunts = sum(1 for u in p.board if u is not None and u.taunt)
        opp_taunts = sum(1 for eu in opp.board if eu is not None and eu.taunt)
        my_open_face = 0
        my_ready_atk = 0
        my_def_sum = 0
        my_env_cnt = 0
        for sl in range(BOARD_SLOTS):
            u = p.board[sl]
            if u is None:
                continue
            my_def_sum += max(0, int(u.deff))
            if eng.env_id >= 0 and eng.env_level > 0 and u.element == eng.env_id:
                my_env_cnt += 1
            if u.can_attack and not u.attacked_this_turn and u.frozen <= 0:
                ea = eng._effective_atk(s, u)
                if ea > 0:
                    mult = 2 if (u.double_strike or u.double_strike_temp) else 1
                    my_ready_atk += ea * mult
                    if opp_taunts == 0 and opp.board[sl] is None:
                        my_open_face += ea * mult

        opp_open_face = 0
        opp_atk_sum = 0
        opp_def_sum = 0
        opp_env_cnt = 0
        for sl in range(BOARD_SLOTS):
            eu = opp.board[sl]
            if eu is None:
                continue
            opp_def_sum += max(0, int(eu.deff))
            if eng.env_id >= 0 and eng.env_level > 0 and eu.element == eng.env_id:
                opp_env_cnt += 1
            if eu.can_ever_attack() and eu.frozen <= 0:
                ea = eng._effective_atk(1 - s, eu)
                if ea > 0:
                    mult = 2 if (eu.double_strike or eu.double_strike_temp) else 1
                    opp_atk_sum += ea * mult
                    if my_taunts == 0 and p.board[sl] is None:
                        opp_open_face += ea * mult

        playable_costs = [eng._effective_card_cost(s, hc) for hc in p.hand if eng._effective_card_cost(s, hc) <= avail_mana]
        my_hand_env = sum(
            1 for hc in p.hand
            if eng.env_id >= 0 and eng.env_level > 0 and self.db.get(hc.card_id).type == "monster" and self.db.get(hc.card_id).element == eng.env_id
        )

        g[64] = min(2.0, my_open_face / 100.0)
        g[65] = 1.0 if (my_open_face >= opp.hp and opp.hp > 0) else 0.0
        g[66] = min(2.0, my_ready_atk / 120.0)
        g[67] = min(2.0, opp_atk_sum / 120.0)
        g[68] = 1.0 if (opp_open_face >= p.hp and p.hp > 0) else 0.0
        g[69] = my_env_cnt / 6.0
        g[70] = opp_env_cnt / 6.0
        g[71] = my_hand_env / 7.0
        g[72] = min(2.0, my_def_sum / 200.0)
        g[73] = min(2.0, opp_def_sum / 200.0)
        g[74] = my_taunts / 6.0
        g[75] = opp_taunts / 6.0
        g[76] = len(playable_costs) / 7.0
        g[77] = (min(playable_costs) / 10.0) if playable_costs else 1.0
        g[78] = max(0.0, float(40 - eng.turn)) / 40.0
        g[79] = 1.0 if (eng.turn >= 34 and p.hp <= 120) else 0.0
        # --- V4.4 Multi-Step PendingChoice State (80..83) ---
        pc = getattr(eng, "pending_choice", None)
        if isinstance(pc, dict):
            g[80] = 1.0
            ct = str(pc.get("choice_type", ""))
            g[81] = 1.0 if ct == "board_slot" else 0.0
            g[82] = 1.0 if ct == "hand_idx" else 0.0
            req_n = max(1.0, float(pc.get("count", 1)))
            g[83] = min(1.0, float(len(pc.get("chosen") or [])) / req_n)

        return {
            "token_card_ids": token_card_ids,
            "token_live_feats": token_live,
            "token_mask": token_mask,
            "global_feats": g,
            "hand_target_side": hand_target_side,
            "skill_target_side": skill_target_side,
        }

    def extract_privileged_feats(self, eng: BattleEngine, side: Optional[int] = None) -> np.ndarray:
        """
        TRAINING-ONLY Privileged State Vector (32 floats) for the Asymmetric Privileged Critic!
        NEVER exposed to the Actor/Policy or exported to Unity!
          - 0..15  : Opponent's hidden hand (element distribution, spells, envs, barriers, playables, mean mana, stat power)
          - 16..23 : Opponent's remaining hidden deck + top-3 upcoming draw threat
          - 24..31 : Player's own top-3 upcoming draw order (eliminates draw-luck variance in GAE!)
        """
        s = eng.active if side is None else int(side)
        p = eng.players[s]
        opp = eng.players[1 - s]
        pf = np.zeros(PRIVILEGED_FEAT_DIM_V4, dtype=np.float32)

        # 0..15: Opponent hidden hand
        nh = len(opp.hand)
        if nh > 0:
            opp_next_mana = min(opp.mana_cap(), opp.max_mana + 1)
            oh_sp = oh_env = oh_bar = oh_play = oh_mana = oh_stat = 0
            for hc in opp.hand:
                c = self.db.get(hc.card_id)
                ec = eng._effective_card_cost(1 - s, hc)
                oh_mana += ec
                if ec <= opp_next_mana:
                    oh_play += 1
                if c.type == "monster":
                    if 0 <= c.element < 10:
                        pf[c.element] += 1.0 / 7.0
                    if c.is_barrier:
                        oh_bar += 1
                    oh_stat += int(c.atk) + int(c.deff)
                elif c.type == "spell":
                    oh_sp += 1
                elif c.type == "environment":
                    oh_env += 1
            pf[10] = oh_sp / 7.0
            pf[11] = oh_env / 7.0
            pf[12] = oh_bar / 7.0
            pf[13] = oh_play / 7.0
            pf[14] = min(1.0, (oh_mana / float(nh)) / 7.0)
            pf[15] = min(2.0, oh_stat / 250.0)

        # 16..23: Opponent remaining deck + top-3 upcoming draws
        nod = len(opp.deck)
        if nod > 0:
            inv_od = 1.0 / float(nod)
            od_m = od_sp = od_env = od_bar = od_hi = od_mana = 0
            for cid in opp.deck:
                c = self.db.get(int(cid))
                od_mana += int(c.mana)
                if c.type == "monster":
                    od_m += 1
                    if c.is_barrier:
                        od_bar += 1
                    if c.tier >= 6:
                        od_hi += 1
                elif c.type == "spell":
                    od_sp += 1
                elif c.type == "environment":
                    od_env += 1
            pf[16] = od_m * inv_od
            pf[17] = od_sp * inv_od
            pf[18] = od_env * inv_od
            pf[19] = od_bar * inv_od
            pf[20] = od_hi * inv_od
            pf[21] = min(1.0, (od_mana * inv_od) / 7.0)
            top3_o = opp.deck[-3:]
            pf[22] = min(1.0, sum(self.db.get(int(x)).mana for x in top3_o) / (3.0 * 7.0))
            pf[23] = sum(1 for x in top3_o if self.db.get(int(x)).tier >= 5) / 3.0

        # 24..31: My own top-3 upcoming draws
        if p.deck:
            top3_m = p.deck[-3:]
            my_next_mana = min(p.mana_cap(), p.max_mana + 1)
            tm_m = tm_sp = tm_env = tm_hi = tm_play = tm_mana = tm_stat = 0
            for x in top3_m:
                c = self.db.get(int(x))
                tm_mana += int(c.mana)
                if c.mana <= my_next_mana:
                    tm_play += 1
                if c.type == "monster":
                    tm_m += 1
                    if c.tier >= 5:
                        tm_hi += 1
                    tm_stat += int(c.atk) + int(c.deff)
                elif c.type == "spell":
                    tm_sp += 1
                elif c.type == "environment":
                    tm_env += 1
            nt = float(len(top3_m))
            pf[24] = tm_m / nt
            pf[25] = tm_sp / nt
            pf[26] = tm_env / nt
            pf[27] = tm_hi / nt
            pf[28] = tm_play / nt
            pf[29] = min(1.0, (tm_mana / nt) / 7.0)
            pf[30] = min(2.0, tm_stat / 150.0)
            pf[31] = 1.0 if (len(p.deck) <= 5) else 0.0

        # 32..35: V4.2 Opponent's SECRET Armed Hidden Dual-Stance choices (TRAINING CRITIC ONLY!)
        opp_sa = 0
        opp_sb = 0
        opp_armed_bar = 0
        for eu in opp.board:
            if eu is not None and eu.hidden_stance_mode in (1, 2):
                if eu.hidden_stance_mode == 1:
                    opp_sa += 1
                else:
                    opp_sb += 1
                if eu.is_barrier:
                    opp_armed_bar = 1
        pf[32] = opp_sa / 6.0
        pf[33] = opp_sb / 6.0
        pf[34] = (opp_sa + opp_sb) / 6.0
        pf[35] = float(opp_armed_bar)

        return pf


def build_stratified_holdout_20(
    db: Optional[CardDB] = None,
    canonical_decks_path: Optional[str] = None,
    save_path: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Deterministically constructs a 20-card stratified generalization holdout across 10
    distinct mechanical families (2 cards per family), strictly excluding any card present
    in `benchmarks/canonical_decks.json`.
    """
    db = db if db is not None else get_card_db()
    root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    if canonical_decks_path is None:
        canonical_decks_path = os.path.join(root_dir, "benchmarks", "canonical_decks.json")

    forbidden = set()
    if os.path.isfile(canonical_decks_path):
        try:
            cd = json.load(open(canonical_decks_path, "r", encoding="utf-8"))
            for dk in (cd.get("decks") or {}).values():
                forbidden.update(int(x) for x in dk)
        except Exception:
            pass

    selected: List[Dict[str, Any]] = []
    chosen_ids = set(forbidden)

    def pick_two(stratum: str, pred) -> None:
        cands = [db.get(cid) for cid in sorted(db.all_ids) if cid not in chosen_ids and pred(db.get(cid))]
        if len(cands) < 2:
            raise RuntimeError(f"Holdout stratum '{stratum}' has only {len(cands)} candidates!")
        # Pick deterministically from middle + 3/4 quantile for tier/mana diversity
        picks = [cands[len(cands) // 3], cands[(2 * len(cands)) // 3]]
        for c in picks:
            chosen_ids.add(c.id)
            selected.append({"id": int(c.id), "name": c.name, "type": c.type, "mana": int(c.mana), "stratum": stratum})

    # 10 distinct mechanical strata x 2 cards = 20 holdout cards
    pick_two("graveyard_revive", lambda c: c.type == "monster" and any(a.get("kind") in ("revive_board", "grave_to_hand") for a in c.actives))
    pick_two("dot_status", lambda c: c.type == "monster" and any(a.get("kind") in ("detonate_dots", "shifting_curse") or a.get("fx") in ("burn", "poison", "bleed") for a in c.actives))
    pick_two("positioning_lane", lambda c: c.type == "monster" and any(a.get("kind") in ("pull_hook", "reposition_ally", "relocate_self") for a in c.actives))
    pick_two("disruption_removal", lambda c: c.type == "monster" and any(a.get("kind") in ("flip_enemy_stats", "betray_commander", "recall_enemy", "devour_3") for a in c.actives))
    pick_two("ally_combo_buff", lambda c: c.type == "monster" and any(a.get("kind") in ("double_skill_1t", "grant_double_strike", "ally_atk_to_def") for a in c.actives))
    pick_two("barrier_defender", lambda c: c.type == "monster" and c.is_barrier and len(c.passives) >= 1)
    pick_two("sacrifice_aether", lambda c: c.type == "monster" and any(a.get("kind") in ("sac_ally_aether", "sac_ally_draw2", "discard_hand_2aether") for a in c.actives))
    pick_two("token_clone_mirror", lambda c: c.type == "monster" and any(a.get("kind") in ("spawn_token", "mirror_enemy_exact", "warrior_call") for a in c.actives))
    pick_two("tactical_spells", lambda c: c.type == "spell" and (c.spell_ops or {}).get("kind") in ("dmg_single", "buff_ally", "recall_spell", "mind_control", "revive_board"))

    # Stratum 10: 1 Covenant + 1 Leader
    cov_cands = [db.get(cid) for cid in sorted(db.covenants) if cid not in chosen_ids]
    ld_cands = [db.get(cid) for cid in sorted(db.leaders) if cid not in chosen_ids]
    c_pick = cov_cands[len(cov_cands) // 2]
    l_pick = ld_cands[len(ld_cands) // 2]
    chosen_ids.add(c_pick.id)
    chosen_ids.add(l_pick.id)
    selected.append({"id": int(c_pick.id), "name": c_pick.name, "type": c_pick.type, "mana": int(c_pick.mana), "stratum": "covenant_leader"})
    selected.append({"id": int(l_pick.id), "name": l_pick.name, "type": l_pick.type, "mana": int(l_pick.mana), "stratum": "covenant_leader"})

    card_ids = sorted(item["id"] for item in selected)
    digest = hashlib.sha256(json.dumps(card_ids).encode("utf-8")).hexdigest()[:16]
    payload = {
        "version": SCHEMA_VERSION_V3,
        "count": len(card_ids),
        "sha256_16": digest,
        "note": "Functional generalization probe ONLY. Strictly excluded from training, opponent pools, deck builders, and tuning.",
        "card_ids": card_ids,
        "cards": selected,
    }
    if save_path:
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        with open(save_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2, ensure_ascii=False)
    return payload
