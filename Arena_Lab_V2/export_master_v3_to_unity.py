# -*- coding: utf-8 -*-
"""
Arena Lab V3 — Phase 4 (P4) Unity Binary Exporter & 600-State Stratified Golden Parity Generator
(`export_master_v3_to_unity.py`).

Exports:
  1. Compact zero-dependency `V3B1` binary weights for `UnityGame/Assets/Resources/V3Brains/`:
       - `master_fighter_v3.bytes`      (FP32 exact — Windows x64 & high-precision baseline)
       - `master_fighter_v3_fp16.bytes` (FP16 quantized — Android / mobile low-RAM footprint)
  2. All captured Single-Player Difficulty Ladder tiers (`tier1_novice` .. `tier5_grandmaster`)
     + `v3_ladder_manifest.json`
  3. Evolved V3 42-model settled decks (`v3_roster_42.json`) when available
  4. Stratified 600-State Golden Parity Fixture Bank (`benchmarks/v3_golden_parity_600.bin`)
     covering all action classes, all 38 active skills, LIFO graveyard & from_enemy,
     Covenant restrictions, and edge cases for exact Python-vs-C# verification.
"""

from __future__ import annotations

import json
import os
import random
import struct
import sys
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import torch

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from engine.battle_engine import ACTION_DIM_V3, ACTIVE_TARGET_SIDE, BattleEngine
from engine.benchmark_ruler import ensure_canonical_decks
from engine.card_encoder_v3 import (
    GLOBAL_FEAT_DIM_V3,
    LIVE_FEAT_DIM_V3,
    TOTAL_TOKENS_V3,
    CardCatalogEncoderV3,
    StateTokenizerV3,
)
from engine.card_model import BOARD_SLOTS, MAX_HAND, CardDB, MonsterUnit, get_card_db
from engine.master_fighter_v3 import (
    ARCH_VERSION_V3,
    MasterFighterV3,
    compute_file_sha256,
    compute_model_state_sha256,
    freeze_master_fighter,
)

UNITY_DIR = os.path.abspath(os.path.join(ROOT_DIR, "..", "UnityGame"))
UNITY_RESOURCES_DIR = os.path.join(UNITY_DIR, "Assets", "Resources")
UNITY_V3_BRAINS_DIR = os.path.join(UNITY_RESOURCES_DIR, "V3Brains")

FROZEN_MASTER_PT = os.path.join(ROOT_DIR, "benchmarks", "master_fighter_v3_frozen", "master_fighter_v3_frozen.pt")
CHAMPION_V3_PT = os.path.join(ROOT_DIR, "benchmarks", "master_fighter_v3", "champion.pt")
LADDER_DIR = os.path.join(ROOT_DIR, "benchmarks", "difficulty_ladder")
V3_DECKS_DIR = os.path.join(ROOT_DIR, "saved_models_v3_decks")
GOLDEN_PARITY_BIN = os.path.join(ROOT_DIR, "benchmarks", "v3_golden_parity_600.bin")


def _ordered_export_tensors(model: MasterFighterV3) -> List[Tuple[str, np.ndarray]]:
    """
    Returns the exact ordered list of float32 tensors baked into a `V3B1` binary asset.
    `SharedCardEncoderV3` is pre-evaluated into `cached_card_embs` for < 2ms Unity runtime!
    """
    model.eval()
    model.refresh_card_cache()
    sd = model.state_dict()

    keys: List[str] = [
        "cached_card_embs",
        "live_mlp.0.weight", "live_mlp.0.bias",
        "live_mlp.1.weight", "live_mlp.1.bias",
        "zone_emb.weight",
        "token_pos_emb",
        "global_mlp.0.weight", "global_mlp.0.bias",
        "global_mlp.1.weight", "global_mlp.1.bias",
        "global_mlp.3.weight", "global_mlp.3.bias",
        "global_mlp.4.weight", "global_mlp.4.bias",
        "cls_token",
        "token_in_norm.weight", "token_in_norm.bias",
    ]
    for l in range(model.n_layers):
        p = f"blocks.{l}"
        keys.extend([
            f"{p}.norm1.weight", f"{p}.norm1.bias",
            f"{p}.qkv.weight", f"{p}.qkv.bias",
            f"{p}.out_proj.weight", f"{p}.out_proj.bias",
            f"{p}.norm2.weight", f"{p}.norm2.bias",
            f"{p}.ffn.0.weight", f"{p}.ffn.0.bias",
            f"{p}.ffn.2.weight", f"{p}.ffn.2.bias",
        ])
    keys.extend([
        "final_norm.weight", "final_norm.bias",
        "target_side_emb.weight",
        "slot_coord_emb.weight",
        "skill_idx_emb.weight",
        "end_turn_head.0.weight", "end_turn_head.0.bias",
        "end_turn_head.2.weight", "end_turn_head.2.bias",
        "aether_draw_head.0.weight", "aether_draw_head.0.bias",
        "aether_draw_head.2.weight", "aether_draw_head.2.bias",
        "sac_head.0.weight", "sac_head.0.bias",
        "sac_head.2.weight", "sac_head.2.bias",
        "play_head.0.weight", "play_head.0.bias",
        "play_head.2.weight", "play_head.2.bias",
        "active_head.0.weight", "active_head.0.bias",
        "active_head.2.weight", "active_head.2.bias",
        "value_head.0.weight", "value_head.0.bias",
        "value_head.2.weight", "value_head.2.bias",
        "aux_threat_head.0.weight", "aux_threat_head.0.bias",
        "aux_threat_head.2.weight", "aux_threat_head.2.bias",
        "aux_lethal_head.0.weight", "aux_lethal_head.0.bias",
        "aux_lethal_head.2.weight", "aux_lethal_head.2.bias",
    ])
    return [(k, sd[k].detach().cpu().float().contiguous().numpy()) for k in keys]


def write_v3_binary_brain(model: MasterFighterV3, out_path: str, fp16: bool = False) -> Dict[str, Any]:
    """Writes `MasterFighterV3` into compact little-endian `V4B1` (or `V3B1`) binary format (FP32 or FP16).
    Training-only Asymmetric Privileged Critic (`priv_mlp`, `priv_value_head`) is NEVER exported!
    """
    from engine.card_encoder_v3 import GLOBAL_FEAT_DIM_V3, LIVE_FEAT_DIM_V3

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    tensors = _ordered_export_tensors(model)
    num_cards = int(model.cached_card_embs.shape[0])
    d_model = int(model.d_model)
    n_heads = int(model.n_heads)
    n_layers = int(model.n_layers)
    d_ff = int(model.blocks[0].ffn[0].out_features)
    live_dim = int(model.live_mlp[0].in_features)
    glob_dim = int(model.global_mlp[0].in_features)
    flags = 1 if fp16 else 0

    tmp = f"{out_path}.{os.getpid()}.tmp"
    with open(tmp, "wb") as f:
        if live_dim == 36 and glob_dim == 32:
            # Legacy V3B1 header: magic(4) + 7 int32
            f.write(b"V3B1")
            f.write(struct.pack("<7i", flags, num_cards, d_model, n_heads, n_layers, d_ff, ACTION_DIM_V3))
        else:
            # V4B1 header: magic(4) + 9 int32 (explicit live_dim & global_dim!)
            f.write(b"V4B1")
            f.write(struct.pack("<9i", flags, num_cards, d_model, n_heads, n_layers, d_ff, ACTION_DIM_V3, live_dim, glob_dim))
        for _, arr in tensors:
            flat = arr.reshape(-1)
            if fp16:
                f.write(flat.astype("<f2").tobytes())
            else:
                f.write(flat.astype("<f4").tobytes())
    os.replace(tmp, out_path)
    sz = os.path.getsize(out_path)
    return {
        "path": out_path,
        "fp16": fp16,
        "bytes": sz,
        "kb": round(sz / 1024.0, 2),
        "live_dim": live_dim,
        "global_dim": glob_dim,
        "sha256": compute_file_sha256(out_path),
    }


def load_v3_binary_into_fp16_simulated_model(
    bin_path: str, catalog: CardCatalogEncoderV3
) -> MasterFighterV3:
    """
    Loads a `V3B1` (FP32 or FP16) binary file back into a PyTorch MasterFighterV3 instance
    so we can verify exact quantized integrity (top-1 agreement, KL, paired win rate)!
    """
    model = MasterFighterV3(catalog)
    model.eval()
    tensors = _ordered_export_tensors(model)
    sd = model.state_dict()
    with open(bin_path, "rb") as f:
        magic = f.read(4)
        assert magic == b"V3B1", f"Invalid magic {magic!r}"
        flags, num_cards, d_model, n_heads, n_layers, d_ff, act_dim = struct.unpack("<7i", f.read(28))
        dtype = np.dtype("<f2") if (flags & 1) else np.dtype("<f4")
        for key, ref_arr in tensors:
            n_el = int(ref_arr.size)
            raw = np.frombuffer(f.read(n_el * dtype.itemsize), dtype=dtype).astype(np.float32)
            sd[key].copy_(torch.from_numpy(raw.reshape(ref_arr.shape)))
    model._cache_valid = True
    return model


def _make_u(db: CardDB, cid: int, owner: int, slot: int) -> MonsterUnit:
    c = db.get(cid)
    return MonsterUnit(
        card_id=c.id, name=c.name, owner=owner, slot=slot,
        element=c.element, tribe=c.tribe, playstyle=c.playstyle,
        role=c.role, tier=c.tier, mana=c.mana, atk=c.atk, deff=c.deff,
        is_barrier=c.is_barrier, passives=[dict(p) for p in c.passives],
        actives=[dict(a) for a in c.actives], summoned_turn=1,
    )


def generate_stratified_golden_parity_600(
    model: MasterFighterV3,
    db: Optional[CardDB] = None,
    out_path: str = GOLDEN_PARITY_BIN,
    num_states: int = 600,
) -> Dict[str, Any]:
    """
    Generates a deterministic Stratified 600-State Golden Parity Fixture Bank covering:
      - ALL 38 active skill kinds across caster slots 0..5 and target slots 0..5
      - ALL spell classes (SingleEnemy, SingleAlly, Global, spy_plant_spell, stat_flip, revive_board from_enemy)
      - Graveyard LIFO multi-tier states (mana 1..7 + spell recovery)
      - Edge cases: stealth, spell_immune, taunt, frozen, silenced, double_skill_1t, full board,
        empty hand, empty graveyard, and active Covenants/Leaders/Environments
      - Plus diverse real mid-game battle states up to `num_states` total!
    """
    db = db if db is not None else get_card_db()
    tokenizer = StateTokenizerV3(db)
    model.eval()
    model.refresh_card_cache()

    cd = ensure_canonical_decks(db)
    decks = [cd["decks"][n] for n in cd["deck_names"]]
    eng = BattleEngine(db)
    rng = random.Random(20260404)

    captured: List[Tuple[Dict[str, np.ndarray], np.ndarray]] = []

    def snap(e: BattleEngine, side: int) -> None:
        o = tokenizer.extract(e, side)
        lm = e.get_legal_mask_v3(side)
        captured.append((o, lm))

    # 1. Explicit coverage of ALL active skill kinds present in the catalog
    for ak_idx, ak in enumerate(sorted(ACTIVE_TARGET_SIDE.keys())):
        cid = next((c for c in db.monsters if any(a.get("kind") == ak for a in db.get(c).actives)), None)
        if cid is None:
            continue
        eng.reset(decks[ak_idx % len(decks)], decks[(ak_idx + 1) % len(decks)], seed=10000 + ak_idx)
        eng.active = 0
        eng.players[0].mana = 10
        eng.players[0].max_mana = 10
        c_slot = ak_idx % BOARD_SLOTS
        eng.players[0].board[c_slot] = _make_u(db, cid, 0, c_slot)
        # Populate ally & enemy board + graveyards so every precondition can trigger
        ally_other = (c_slot + 2) % BOARD_SLOTS
        cheap_m = next(c for c in db.monsters if db.get(c).mana == 2 and not db.get(c).is_barrier)
        mid_m = next(c for c in db.monsters if db.get(c).mana == 4 and not db.get(c).is_barrier)
        eng.players[0].board[ally_other] = _make_u(db, mid_m, 0, ally_other)
        eng.players[1].board[1] = _make_u(db, cheap_m, 1, 1)
        eng.players[1].board[4] = _make_u(db, mid_m, 1, 4)
        eng.players[0].graveyard = [cheap_m, mid_m]
        eng.players[1].graveyard = [mid_m]
        if ak == "heal_leader":
            eng.players[0].hp = 350
        snap(eng, 0)

    # 2. Explicit edge cases (22 targeted states: stealth, spell_immune, frozen, silenced, double_skill,
    #    full board, empty hand, LIFO graveyard 1..7 + spell, from_enemy, spy_plant, Covenants, Leaders)
    m_by_mana = {m: [c for c in db.monsters if db.get(c).mana == m and not db.get(c).is_barrier][:2] for m in range(1, 8)}
    sp_sample = db.spells[:10]
    for ei in range(22):
        eng.reset(decks[ei % len(decks)], decks[(ei + 2) % len(decks)], seed=20000 + ei)
        eng.active = 0
        eng.players[0].mana = 9
        eng.players[0].max_mana = 9
        # Full multi-tier LIFO graveyard (2 monsters per tier 1..7 + 2 spells)
        gy0 = []
        for m in range(1, 8):
            gy0.extend(m_by_mana[m])
        gy0.extend(sp_sample[:2])
        eng.players[0].graveyard = gy0
        eng.players[1].graveyard = [m_by_mana[5][0], m_by_mana[7][0]]
        if ei % 4 == 0:
            # Full board 6/6 with mixed statuses
            for sl in range(6):
                u0 = _make_u(db, m_by_mana[(sl % 7) + 1][0], 0, sl)
                u1 = _make_u(db, m_by_mana[((sl + 2) % 7) + 1][0], 1, sl)
                if sl == 1:
                    u1.stealth = True
                if sl == 2:
                    u1.spell_immune = True
                if sl == 3:
                    u0.frozen = 1
                if sl == 4:
                    u0.silenced = 1
                if sl == 5:
                    u0.double_skill_1t = True
                eng.players[0].board[sl] = u0
                eng.players[1].board[sl] = u1
        elif ei % 4 == 1:
            eng.players[0].hand = []  # Empty hand edge case
        elif ei % 4 == 2:
            eng.players[0].graveyard = []  # Empty ally graveyard with from_enemy revive
            rev_fe = next(c for c in db.spells if (db.get(c).spell_ops or {}).get("kind") == "revive_board" and (db.get(c).spell_ops or {}).get("from_enemy"))
            eng.players[0].hand[0].card_id = rev_fe
        else:
            # spy_plant_spell + stat_flip + active covenant
            spy_sp = next(c for c in db.spells if (db.get(c).spell_ops or {}).get("kind") == "spy_plant_spell")
            eng.players[0].hand[0].card_id = spy_sp
            eng.players[0].hand[1].card_id = 312
            cov_c = db.get(db.covenants[ei % len(db.covenants)])
            eng.players[0].covenant_card_id = cov_c.id
            eng.players[0].covenant_active = True
            eng.players[0].covenant_ops = cov_c.covenant_ops
        snap(eng, 0)

    # 3. Diverse real mid-game battle states to reach `num_states` (600 total)
    m_idx = 0
    while len(captured) < num_states:
        eng.reset(decks[m_idx % len(decks)], decks[(m_idx + 1) % len(decks)], seed=30000 + m_idx)
        m_idx += 1
        steps = 0
        while not eng.done and steps < 90 and len(captured) < num_states:
            s = eng.active
            lm = eng.get_legal_mask_v3(s)
            if steps % 3 == 0:
                snap(eng, s)
            leg = np.flatnonzero(lm)
            eng.step_v3(int(rng.choice(leg)))
            steps += 1

    # Write binary Golden Parity Bank (`V3G1`): exact inputs + PyTorch FP32 reference outputs
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    tmp = f"{out_path}.{os.getpid()}.tmp"
    with open(tmp, "wb") as f:
        f.write(b"V3G1")
        f.write(struct.pack("<i", len(captured)))
        with torch.inference_mode():
            for o, lm in captured:
                out = model.forward(
                    torch.from_numpy(o["token_card_ids"]).unsqueeze(0),
                    torch.from_numpy(o["token_live_feats"]).unsqueeze(0),
                    torch.from_numpy(o["token_mask"]).unsqueeze(0),
                    torch.from_numpy(o["global_feats"]).unsqueeze(0),
                    torch.from_numpy(o["hand_target_side"]).unsqueeze(0),
                    torch.from_numpy(o["skill_target_side"]).unsqueeze(0),
                    torch.from_numpy(lm.astype(np.bool_)).unsqueeze(0),
                    use_cache=True,
                )
                logits = out["logits"][0].cpu().numpy().astype("<f4")
                raw_logits = out["raw_logits"][0].cpu().numpy().astype("<f4")
                val = float(out["value"][0].item())
                threat = out["enemy_threat"][0].cpu().numpy().astype("<f4")
                lethal = float(out["lethal_logit"][0].item())
                best_act = int(np.argmax(logits))

                f.write(o["token_card_ids"].astype("<i4").tobytes())      # 39 int32
                f.write(o["token_live_feats"].astype("<f4").tobytes())    # 39*36 float32
                f.write(o["token_mask"].astype("<f4").tobytes())          # 39 float32
                f.write(o["global_feats"].astype("<f4").tobytes())        # 32 float32
                f.write(o["hand_target_side"].astype("<i4").tobytes())    # 7 int32
                f.write(o["skill_target_side"].astype("<i4").tobytes())   # 12 int32
                f.write(lm.astype(np.uint8).tobytes())                    # 123 uint8
                f.write(raw_logits.tobytes())                             # 123 float32
                f.write(logits.tobytes())                                 # 123 float32
                f.write(struct.pack("<fi", val, best_act))                # 1 float32 + 1 int32
                f.write(threat.tobytes())                                 # 6 float32
                f.write(struct.pack("<f", lethal))                        # 1 float32
    os.replace(tmp, out_path)
    return {
        "path": out_path,
        "num_states": len(captured),
        "bytes": os.path.getsize(out_path),
        "sha256": compute_file_sha256(out_path),
    }


def export_all_v3_to_unity(allow_untrained_smoke: bool = False) -> Dict[str, Any]:
    """Exports MasterFighterV3 (FP32 + FP16), Difficulty Ladder tiers, V3 decks, and Golden Parity bank."""
    db = get_card_db()
    catalog = CardCatalogEncoderV3(db)
    model = MasterFighterV3(catalog)

    source = "untrained_architecture_smoke"
    if os.path.isfile(FROZEN_MASTER_PT):
        ckpt = torch.load(FROZEN_MASTER_PT, map_location="cpu", weights_only=False)
        model.load_state_dict(ckpt["state_dict"])
        source = "graduated_frozen_master"
    elif os.path.isfile(CHAMPION_V3_PT):
        ckpt = torch.load(CHAMPION_V3_PT, map_location="cpu", weights_only=False)
        model.load_state_dict(ckpt["state_dict"])
        source = "active_champion_v3"
    elif not allow_untrained_smoke:
        raise FileNotFoundError("No trained V3 Master Fighter checkpoint found. Run P2 training first!")

    freeze_master_fighter(model)
    os.makedirs(UNITY_V3_BRAINS_DIR, exist_ok=True)
    fp32_path = os.path.join(UNITY_V3_BRAINS_DIR, "master_fighter_v3.bytes")
    fp16_path = os.path.join(UNITY_V3_BRAINS_DIR, "master_fighter_v3_fp16.bytes")
    r32 = write_v3_binary_brain(model, fp32_path, fp16=False)
    r16 = write_v3_binary_brain(model, fp16_path, fp16=True)

    # Export any captured Single-Player Difficulty Ladder tiers
    ladder_exported = 0
    ladder_manifest_src = os.path.join(LADDER_DIR, "ladder_manifest.json")
    unity_ladder_meta: Dict[str, Any] = {"arch_version": ARCH_VERSION_V3, "source": source, "tiers": {}}
    if os.path.isfile(ladder_manifest_src):
        lm = json.load(open(ladder_manifest_src, "r", encoding="utf-8"))
        for tkey, tinfo in (lm.get("tiers") or {}).items():
            t_pt = os.path.join(LADDER_DIR, tinfo["file"])
            if not os.path.isfile(t_pt):
                continue
            t_ckpt = torch.load(t_pt, map_location="cpu", weights_only=False)
            tm = MasterFighterV3(catalog)
            tm.load_state_dict(t_ckpt["state_dict"])
            t32 = write_v3_binary_brain(tm, os.path.join(UNITY_V3_BRAINS_DIR, f"{tkey}.bytes"), fp16=False)
            t16 = write_v3_binary_brain(tm, os.path.join(UNITY_V3_BRAINS_DIR, f"{tkey}_fp16.bytes"), fp16=True)
            unity_ladder_meta["tiers"][tkey] = {
                **tinfo,
                "fp32_resource": f"V3Brains/{tkey}",
                "fp16_resource": f"V3Brains/{tkey}_fp16",
                "fp32_sha256": t32["sha256"],
                "fp16_sha256": t16["sha256"],
            }
            ladder_exported += 1
    with open(os.path.join(UNITY_V3_BRAINS_DIR, "v3_ladder_manifest.json"), "w", encoding="utf-8") as f:
        json.dump(unity_ladder_meta, f, indent=2, ensure_ascii=False)

    # Export any evolved V3 42-model settled decks
    decks_exported = 0
    v3_decks_payload: Dict[str, Any] = {"arch_version": ARCH_VERSION_V3, "decks": {}}
    if os.path.isdir(V3_DECKS_DIR):
        for mid in sorted(os.listdir(V3_DECKS_DIR)):
            sp = os.path.join(V3_DECKS_DIR, mid, "settled_deck.json")
            if os.path.isfile(sp):
                try:
                    d_raw = json.load(open(sp, "r", encoding="utf-8"))
                    v3_decks_payload["decks"][mid] = d_raw
                    decks_exported += 1
                except Exception:
                    pass
    if decks_exported > 0:
        with open(os.path.join(UNITY_RESOURCES_DIR, "v3_roster_42.json"), "w", encoding="utf-8") as f:
            json.dump(v3_decks_payload, f, indent=2, ensure_ascii=False)

    # Generate Stratified 600-State Golden Parity Fixture Bank matching this exact exported model
    golden = generate_stratified_golden_parity_600(model, db=db, out_path=GOLDEN_PARITY_BIN, num_states=600)

    return {
        "source": source,
        "fp32_path": fp32_path,
        "fp32_kb": r32["kb"],
        "fp32_sha256": r32["sha256"],
        "fp16_path": fp16_path,
        "fp16_kb": r16["kb"],
        "fp16_sha256": r16["sha256"],
        "ladder_exported": ladder_exported,
        "decks_exported": decks_exported,
        "golden_parity": golden,
    }


if __name__ == "__main__":
    res = export_all_v3_to_unity(allow_untrained_smoke=True)
    print(json.dumps(res, indent=2))
