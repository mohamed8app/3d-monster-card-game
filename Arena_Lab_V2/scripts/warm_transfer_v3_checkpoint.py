# -*- coding: utf-8 -*-
"""
Arena Lab V3 -> V4 — Lossless Zero-Drift Warm-Transfer Upgrade Utility
(`warm_transfer_v3_checkpoint.py`).

Upgrades existing MasterFighterV3 checkpoints from:
  - V3.0 (`schema_hash = e1bd24f2f700914c`, 260 effect tokens, 36 live, 32 global)
  - V3.1 (`schema_hash = aba996d01b8370ef`, 261 effect tokens, 36 live, 32 global — e.g. Champion #15!)
to V4.0 (261 effect tokens, 48 live tactical feats, 80 global deck-radar/opponent-profile/combat-math feats,
and Training-Only Asymmetric Privileged Critic) with ZERO loss of trained weights and EXACT 0-drift on Step 0!

How zero-drift works:
  - `live_mlp.0.weight`   (128, 36) -> (128, 48): copies [:, :36] exact, zeros [:, 36:48]
  - `global_mlp.0.weight` (128, 32) -> (128, 80): copies [:, :32] exact, zeros [:, 32:80]
  - `priv_value_head`     initialized from trained `value_head` with zeros on the privileged slice
    so `priv_value == pub_value` on Step 0 (zero shock to GAE!).
  - `card_encoder.effect_kind_emb.weight`: direct copy if 261 rows, or exact token-name-aligned copy if 260 rows.
  - Creates a complete timestamped backup before modifying any file.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import time
from typing import Any, Dict, List, Tuple

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

ACCEPTED_OLD_HASHES = {
    "e1bd24f2f700914c",
    "aba996d01b8370ef",
    "8e54488e42df1e98",
    "e8adc8b6d5f90b0d",
    "36b879b6dc07f85c",
    "1f1a769823c9e63a",  # V4.2 (345 tokens, 95 params, Hidden Dual-Stance + Evolving 30)
    "9a57c44a2b5b761a",  # V4.3 (Covenants + Leaders overhaul)
}
ADDED_TOKENS_V30 = ("passive:env_summon",)
V41_VOCAB_SNAPSHOT_PATH = os.path.join(ROOT_DIR, "benchmarks", "v41_effect_vocab_snapshot.json")
V42_VOCAB_SNAPSHOT_PATH = os.path.join(ROOT_DIR, "benchmarks", "v42_effect_vocab_snapshot.json")

STATIC_CATALOG_BUFFERS = {
    "cat_base",
    "cat_eff_ids",
    "cat_eff_roles",
    "cat_eff_mask",
    "cat_param_vals",
    "cat_param_mask",
    "token_zone_ids",
    "all_card_ids",
    "cached_card_embs",
}

NEW_PRIVILEGED_PREFIXES = ("priv_mlp.", "priv_value_head.")


def _file_sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(1 << 20)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def _atomic_write_json(path: str, payload: Any) -> None:
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
    os.replace(tmp, path)


def _load_v41_vocab_snapshot() -> List[str]:
    if os.path.isfile(V41_VOCAB_SNAPSHOT_PATH):
        try:
            data = json.load(open(V41_VOCAB_SNAPSHOT_PATH, "r", encoding="utf-8"))
            toks = data.get("effect_vocab")
            if isinstance(toks, list) and len(toks) >= 260:
                return [str(t) for t in toks]
        except Exception:
            pass
    return []


def _load_v42_vocab_snapshot() -> List[str]:
    if os.path.isfile(V42_VOCAB_SNAPSHOT_PATH):
        try:
            data = json.load(open(V42_VOCAB_SNAPSHOT_PATH, "r", encoding="utf-8"))
            toks = data.get("effect_vocab")
            if isinstance(toks, list) and len(toks) >= 340:
                return [str(t) for t in toks]
        except Exception:
            pass
    return []


def _migrate_state_dict(
    old_sd: Dict[str, Any],
    old_vocab_260: List[str],
    new_catalog: Any,
    model_cls: Any,
    torch_mod: Any,
    compute_ram_sha_fn: Any,
    src_hash: str = "",
) -> Tuple[Dict[str, Any], str]:
    """
    Zero-drift migration of a V3.0 / V3.1 / V4.0 / V4.1 `state_dict` into V4.2 `MasterFighterV3`.
    """
    fresh_model = model_cls(new_catalog)
    fresh_sd = fresh_model.state_dict()
    new_sd: Dict[str, Any] = {}

    old_tok_to_idx = {tok: i for i, tok in enumerate(old_vocab_260)}
    v41_vocab = _load_v41_vocab_snapshot()
    v42_vocab = _load_v42_vocab_snapshot()
    new_vocab = list(new_catalog.effect_vocab)

    for key, fresh_tensor in fresh_sd.items():
        if key in STATIC_CATALOG_BUFFERS:
            new_sd[key] = fresh_tensor.clone()
            continue

        # 1. Asymmetric Privileged Critic layers (training-only, supports exact zero-pad expansion!)
        if key.startswith(NEW_PRIVILEGED_PREFIXES):
            if key in old_sd and tuple(old_sd[key].shape) == tuple(fresh_tensor.shape):
                new_sd[key] = old_sd[key].detach().cpu().clone()
            elif key == "priv_mlp.0.weight" and key in old_sd:
                pw = old_sd[key].detach().cpu()
                if pw.shape[0] == fresh_tensor.shape[0] and fresh_tensor.shape[1] >= pw.shape[1]:
                    migrated = torch_mod.zeros_like(fresh_tensor)
                    migrated[:, : pw.shape[1]].copy_(pw)
                    new_sd[key] = migrated
                else:
                    new_sd[key] = fresh_tensor.clone()
            elif key == "priv_value_head.0.weight" and "value_head.0.weight" in old_sd:
                vw = old_sd["value_head.0.weight"].detach().cpu()
                migrated = torch_mod.zeros_like(fresh_tensor)
                migrated[:, : vw.shape[1]].copy_(vw)
                new_sd[key] = migrated
            elif key == "priv_value_head.0.bias" and "value_head.0.bias" in old_sd:
                new_sd[key] = old_sd["value_head.0.bias"].detach().cpu().clone()
            elif key == "priv_value_head.2.weight" and "value_head.2.weight" in old_sd:
                new_sd[key] = old_sd["value_head.2.weight"].detach().cpu().clone()
            elif key == "priv_value_head.2.bias" and "value_head.2.bias" in old_sd:
                new_sd[key] = old_sd["value_head.2.bias"].detach().cpu().clone()
            else:
                new_sd[key] = fresh_tensor.clone()
            continue

        if key not in old_sd:
            raise KeyError(f"Missing parameter '{key}' in source checkpoint state_dict!")

        src_tensor = old_sd[key].detach().cpu()

        # 2. Split-half zero-drift expansion for `card_encoder.param_mlp.0.weight` ([param_vals, param_mask] = 2*P!)
        if key == "card_encoder.param_mlp.0.weight" and tuple(src_tensor.shape) != tuple(fresh_tensor.shape):
            out_d, old_2p = src_tensor.shape
            new_out, new_2p = fresh_tensor.shape
            if out_d != new_out or new_2p < old_2p or (old_2p % 2 != 0) or (new_2p % 2 != 0):
                raise ValueError(f"Incompatible param_mlp expansion for '{key}': {src_tensor.shape} -> {fresh_tensor.shape}")
            old_p = old_2p // 2
            new_p = new_2p // 2
            migrated = torch_mod.zeros_like(fresh_tensor)
            migrated[:, :old_p].copy_(src_tensor[:, :old_p])
            migrated[:, new_p : new_p + old_p].copy_(src_tensor[:, old_p : 2 * old_p])
            new_sd[key] = migrated
            continue

        # 2a. Input projection expansion with EXACT zero-drift on new feature columns!
        if key in ("live_mlp.0.weight", "global_mlp.0.weight", "card_encoder.base_mlp.0.weight") and tuple(src_tensor.shape) != tuple(fresh_tensor.shape):
            out_d, old_in = src_tensor.shape
            new_out, new_in = fresh_tensor.shape
            if out_d != new_out or new_in < old_in:
                raise ValueError(f"Incompatible expansion for '{key}': {src_tensor.shape} -> {fresh_tensor.shape}")
            migrated = torch_mod.zeros_like(fresh_tensor)
            migrated[:, :old_in].copy_(src_tensor)
            new_sd[key] = migrated
            continue

        # 2b. Card ID embedding table expansion (e.g. 1471 -> 1501 for 30 Evolving Monsters):
        # Exact copy for existing IDs [0..old_rows-1], zero-init for newly added IDs (exact 0-drift!).
        if key == "card_encoder.card_id_emb.weight" and tuple(src_tensor.shape) != tuple(fresh_tensor.shape):
            old_rows, old_d = src_tensor.shape
            new_rows, new_d = fresh_tensor.shape
            if old_d != new_d or new_rows < old_rows:
                raise ValueError(f"Incompatible expansion for '{key}': {src_tensor.shape} -> {fresh_tensor.shape}")
            migrated = torch_mod.zeros_like(fresh_tensor)
            migrated[:old_rows].copy_(src_tensor)
            new_sd[key] = migrated
            continue

        # 3. Effect vocabulary expansion (exact token-name-aligned copy!)
        if key == "card_encoder.effect_kind_emb.weight" and tuple(src_tensor.shape) != tuple(fresh_tensor.shape):
            old_rows, d_eff = src_tensor.shape
            new_rows, new_d_eff = fresh_tensor.shape
            if d_eff != new_d_eff:
                raise ValueError(f"Unexpected effect_kind_emb dim: {src_tensor.shape} -> {fresh_tensor.shape}")
            migrated = fresh_tensor.clone()
            gen = torch_mod.Generator().manual_seed(20261205)
            donor_idx = old_tok_to_idx.get("passive:arena_upgrade_once")
            added_48 = {
                "passive:ability_immune", "passive:all_board_and_commander", "passive:aura_adj_atk",
                "passive:aura_elem_atk_pct", "passive:aura_tribe_atk_pct", "passive:burn_enemy_aether_face",
                "passive:lb_dmg_all_enemies", "passive:lb_dmg_both_leaders", "passive:lb_dmg_opp",
                "passive:on_elem_ability_ping_leader", "passive:on_elem_summon_ping_leader",
                "passive:on_elem_summon_ping_opp", "passive:on_summon_ping_leader",
                "passive:on_tribe_ability_ping_leader", "passive:on_tribe_summon_ping_leader",
                "passive:on_tribe_summon_ping_opp", "passive:spell_intercept", "passive:strike_lane_and_commander",
                "active:blood_pact_strike", "active:corpse_explosion", "active:curse_vulnerable",
                "active:def_crush_strike", "active:echo_spell_ready", "active:elem_surge_buff",
                "active:execute_wounded", "active:fortress_heal_self", "active:freeze_lane_lock",
                "active:grant_ability_ward", "active:grave_empower_self", "active:guard_link_ally",
                "active:heal_to_damage", "active:mirror_aether_strike", "active:pierce_column_shot",
                "active:poison_spread", "active:polymorph_weak_1t", "active:push_swap_enemies",
                "active:recycle_hand_draw", "active:silence_all_enemies_1t", "active:siphon_stat_strike",
                "active:split_damage_enemies", "active:steal_buffs_enemy", "active:strip_passives_1t",
                "active:swap_ally_lanes", "active:swap_atk_with_enemy", "active:swarm_bite_strike",
                "active:tax_enemy_hand", "active:tribe_rally_buff", "active:trigger_ally_lb",
            }
            added_2_evo = {"active:copy_ally_to_hand", "active:copy_enemy_to_hand"}
            if v42_vocab and old_rows == len(v42_vocab):
                src_tok_to_idx = {t: i for i, t in enumerate(v42_vocab)}
            elif v41_vocab and old_rows == len(v41_vocab):
                src_tok_to_idx = {t: i for i, t in enumerate(v41_vocab)}
            elif v41_vocab and old_rows == len(v41_vocab) - len(added_2_evo):
                base_toks = [t for t in v41_vocab if t not in added_2_evo]
                src_tok_to_idx = {t: i for i, t in enumerate(base_toks[:old_rows])}
            elif old_rows == len(old_vocab_260):
                src_tok_to_idx = old_tok_to_idx
            else:
                src_base = v41_vocab if v41_vocab else new_vocab
                base_toks = [t for t in src_base if t not in added_48 and t not in added_2_evo]
                src_tok_to_idx = {t: i for i, t in enumerate(base_toks[:old_rows])}
            copy_donor_idx = src_tok_to_idx.get("active:copy_enemy_hand")
            for new_idx, tok in enumerate(new_vocab):
                if tok in src_tok_to_idx and src_tok_to_idx[tok] < old_rows:
                    migrated[new_idx].copy_(src_tensor[src_tok_to_idx[tok]])
                elif tok == "passive:env_summon" and donor_idx is not None and donor_idx < old_rows:
                    jitter = torch_mod.randn((d_eff,), generator=gen, dtype=src_tensor.dtype) * 1e-3
                    migrated[new_idx].copy_(src_tensor[donor_idx] + jitter)
                elif tok in added_2_evo and copy_donor_idx is not None and copy_donor_idx < old_rows:
                    jitter = torch_mod.randn((d_eff,), generator=gen, dtype=src_tensor.dtype) * 1e-3
                    migrated[new_idx].copy_(src_tensor[copy_donor_idx] + jitter)
                else:
                    migrated[new_idx].copy_(
                        torch_mod.randn((d_eff,), generator=gen, dtype=src_tensor.dtype) * 0.02
                    )
            new_sd[key] = migrated
            continue

        if tuple(src_tensor.shape) != tuple(fresh_tensor.shape):
            raise ValueError(
                f"Shape mismatch for '{key}': old={tuple(src_tensor.shape)} vs new={tuple(fresh_tensor.shape)}"
            )
        new_sd[key] = src_tensor.clone()

    fresh_model.load_state_dict(new_sd, strict=True)
    fresh_model.eval()
    fresh_model.refresh_card_cache()
    ram_sha = compute_ram_sha_fn(fresh_model)
    final_sd = {k: v.detach().cpu() for k, v in fresh_model.state_dict().items()}
    return final_sd, ram_sha


def _migrate_pt_file(
    pt_path: str,
    old_vocab_260: List[str],
    new_catalog: Any,
    model_cls: Any,
    torch_mod: Any,
    compute_ram_sha_fn: Any,
    dry_run: bool = False,
) -> Tuple[str, str, str]:
    ckpt = torch_mod.load(pt_path, map_location="cpu", weights_only=False)
    if not isinstance(ckpt, dict) or "state_dict" not in ckpt:
        return ("skipped", "", "")

    src_hash = ckpt.get("schema_hash", "")
    if src_hash == new_catalog.schema_hash:
        return ("already_current", str(ckpt.get("ram_sha256", "")), _file_sha256(pt_path))

    if src_hash and src_hash not in ACCEPTED_OLD_HASHES:
        raise ValueError(
            f"Checkpoint {pt_path} has unexpected schema_hash={src_hash} "
            f"(expected one of {sorted(ACCEPTED_OLD_HASHES)} or {new_catalog.schema_hash})"
        )

    new_sd, ram_sha = _migrate_state_dict(
        ckpt["state_dict"],
        old_vocab_260=old_vocab_260,
        new_catalog=new_catalog,
        model_cls=model_cls,
        torch_mod=torch_mod,
        compute_ram_sha_fn=compute_ram_sha_fn,
        src_hash=src_hash,
    )

    if dry_run:
        return ("migrated_dry_run", ram_sha, "<dry-run>")

    ckpt["state_dict"] = new_sd
    ckpt["arch_version"] = "master_fighter_v4.0"
    ckpt["schema_hash"] = new_catalog.schema_hash
    ckpt["ram_sha256"] = ram_sha
    ckpt["warm_transferred_from"] = src_hash or "v3"
    ckpt["warm_transferred_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    # Drop stale Adam moments (input layer shapes changed + new Privileged Critic params)
    ckpt.pop("optimizer_state", None)

    tmp_path = f"{pt_path}.{os.getpid()}.tmp"
    torch_mod.save(ckpt, tmp_path)
    os.replace(tmp_path, pt_path)
    disk_sha = _file_sha256(pt_path)
    return ("migrated", ram_sha, disk_sha)


def run_warm_transfer(root_dir: str, dry_run: bool = False, export_unity_path: str = "") -> None:
    import torch

    from engine.card_encoder_v3 import CardCatalogEncoderV3
    from engine.card_model import get_card_db
    from engine.master_fighter_v3 import MasterFighterV3, compute_model_state_sha256

    db = get_card_db()
    new_catalog = CardCatalogEncoderV3(db)
    old_vocab_260 = [tok for tok in new_catalog.effect_vocab if tok not in ADDED_TOKENS_V30]

    print("=" * 78)
    print("ARENA LAB V4 — ZERO-DRIFT WARM-TRANSFER UPGRADE (V3.0/V3.1 -> V4.0)")
    print("=" * 78)
    print(f"Root Dir        : {root_dir}")
    print(f"Target Schema   : {new_catalog.schema_hash} ({len(new_catalog.effect_vocab)} tokens, 68 base, 56 live, 80 global, 1500 cards, +PrivCritic36)")
    print(f"Mode            : {'DRY RUN (read-only)' if dry_run else 'LIVE UPGRADE (with full backup)'}")
    print("-" * 78)

    bench_dir = os.path.join(root_dir, "benchmarks")
    master_dir = os.path.join(bench_dir, "master_fighter_v3")
    pool_dir = os.path.join(master_dir, "history_pool")
    frozen_dir = os.path.join(bench_dir, "master_fighter_v3_frozen")
    ladder_dir = os.path.join(bench_dir, "difficulty_ladder")

    # 1. Create complete timestamped backup before modifying any file
    if not dry_run:
        ts = time.strftime("%Y%m%d_%H%M%S")
        backup_dir = os.path.join(bench_dir, f"backup_pre_v4_upgrade_{ts}")
        os.makedirs(backup_dir, exist_ok=True)
        for sub_name, sub_path in (
            ("master_fighter_v3", master_dir),
            ("master_fighter_v3_frozen", frozen_dir),
            ("difficulty_ladder", ladder_dir),
        ):
            if os.path.isdir(sub_path):
                shutil.copytree(sub_path, os.path.join(backup_dir, sub_name))
        print(f"[BACKUP] Saved full pre-V4 snapshot to: {backup_dir}")

    # 2. Migrate PFSP history_pool/*.pt FIRST so trainer_state.json can refresh PFSP hashes
    pfsp_hashes: Dict[str, Tuple[str, str]] = {}
    if os.path.isdir(pool_dir):
        pool_pts = sorted(f for f in os.listdir(pool_dir) if f.endswith(".pt"))
        migrated_n = 0
        for fname in pool_pts:
            p = os.path.join(pool_dir, fname)
            status, r_sha, d_sha = _migrate_pt_file(
                p, old_vocab_260, new_catalog, MasterFighterV3, torch, compute_model_state_sha256, dry_run=dry_run
            )
            if status.startswith("migrated"):
                migrated_n += 1
                pfsp_hashes[os.path.splitext(fname)[0]] = (r_sha, d_sha)
        print(f"[PFSP]     Processed {len(pool_pts)} snapshots in history_pool/ ({migrated_n} upgraded)")

    # 3. Migrate champion.pt + trainer_state.json + clear mid-camp challenger_camp.pt
    champ_pt = os.path.join(master_dir, "champion.pt")
    if os.path.isfile(champ_pt):
        status, ram_sha, disk_sha = _migrate_pt_file(
            champ_pt, old_vocab_260, new_catalog, MasterFighterV3, torch, compute_model_state_sha256, dry_run=dry_run
        )
        print(f"[CHAMPION] {champ_pt} -> {status} (ram={ram_sha[:12]}..)")

        trainer_state_path = os.path.join(master_dir, "trainer_state.json")
        if not dry_run and status == "migrated" and os.path.isfile(trainer_state_path):
            st = json.load(open(trainer_state_path, "r", encoding="utf-8"))
            st["champion_ram_sha256"] = ram_sha
            st["champion_disk_sha256"] = disk_sha
            st["challenger_streak"] = 0
            st["warm_transferred_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
            if isinstance(st.get("pfsp_entries"), list):
                for entry in st["pfsp_entries"]:
                    if isinstance(entry, dict) and entry.get("id") in pfsp_hashes:
                        pr, pd = pfsp_hashes[entry["id"]]
                        entry["ram_sha256"] = pr
                        entry["disk_sha256"] = pd
            _atomic_write_json(trainer_state_path, st)
            print(f"[STATE]    Updated trainer_state.json (+ {len(pfsp_hashes)} PFSP entries) & reset challenger_streak=0")

        chal_pt = os.path.join(master_dir, "challenger_camp.pt")
        if not dry_run and status == "migrated" and os.path.isfile(chal_pt):
            os.remove(chal_pt)
            print(f"[CLEANUP]  Removed stale pre-V4 challenger_camp.pt (backed up safely)")

    # 4. Migrate frozen master + master_frozen_meta.json
    frozen_pt = os.path.join(frozen_dir, "master_fighter_v3_frozen.pt")
    if os.path.isfile(frozen_pt):
        status, ram_sha, disk_sha = _migrate_pt_file(
            frozen_pt, old_vocab_260, new_catalog, MasterFighterV3, torch, compute_model_state_sha256, dry_run=dry_run
        )
        print(f"[FROZEN]   {frozen_pt} -> {status} (ram={ram_sha[:12]}..)")
        meta_path = os.path.join(frozen_dir, "master_frozen_meta.json")
        if not dry_run and status == "migrated" and os.path.isfile(meta_path):
            meta = json.load(open(meta_path, "r", encoding="utf-8"))
            meta["arch_version"] = "master_fighter_v4.0"
            meta["schema_hash"] = new_catalog.schema_hash
            meta["ram_sha256"] = ram_sha
            meta["disk_sha256"] = disk_sha
            meta["warm_transferred_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
            _atomic_write_json(meta_path, meta)
            print(f"[META]     Updated master_frozen_meta.json -> schema_hash={new_catalog.schema_hash}")

    # 5. Migrate difficulty_ladder/*.pt + ladder_manifest.json
    if os.path.isdir(ladder_dir):
        ladder_pts = sorted(f for f in os.listdir(ladder_dir) if f.endswith(".pt"))
        updated_hashes: Dict[str, Tuple[str, str]] = {}
        for fname in ladder_pts:
            p = os.path.join(ladder_dir, fname)
            status, ram_sha, disk_sha = _migrate_pt_file(
                p, old_vocab_260, new_catalog, MasterFighterV3, torch, compute_model_state_sha256, dry_run=dry_run
            )
            if status.startswith("migrated"):
                updated_hashes[fname] = (ram_sha, disk_sha)
        print(f"[LADDER]   Processed {len(ladder_pts)} tier models ({len(updated_hashes)} upgraded)")

        manifest_path = os.path.join(ladder_dir, "ladder_manifest.json")
        if not dry_run and updated_hashes and os.path.isfile(manifest_path):
            man = json.load(open(manifest_path, "r", encoding="utf-8"))
            tiers = man.get("tiers", man) if isinstance(man, dict) else {}
            if isinstance(tiers, dict):
                for entry in tiers.values():
                    if isinstance(entry, dict) and entry.get("file") in updated_hashes:
                        r_sha, d_sha = updated_hashes[entry["file"]]
                        entry["schema_hash"] = new_catalog.schema_hash
                        entry["ram_sha256"] = r_sha
                        entry["disk_sha256"] = d_sha
            _atomic_write_json(manifest_path, man)
            print(f"[LADDER]   Updated ladder_manifest.json hashes")

    # 6. Optional Unity export immediately after upgrade
    if export_unity_path and not dry_run and os.path.isfile(champ_pt):
        from export_master_v3_to_unity import write_v3_binary_brain

        champ_ckpt = torch.load(champ_pt, map_location="cpu", weights_only=False)
        exp_model = MasterFighterV3(new_catalog)
        exp_model.load_state_dict(champ_ckpt["state_dict"], strict=True)
        exp_model.eval()
        exp_model.refresh_card_cache()
        write_v3_binary_brain(exp_model, export_unity_path)
        print(f"[UNITY]    Exported upgraded V4 brain to: {export_unity_path}")

    print("=" * 78)
    print(">>> V4 ZERO-DRIFT WARM TRANSFER COMPLETED! Ready to resume seamlessly! <<<")
    print("=" * 78)


def main() -> None:
    parser = argparse.ArgumentParser(description="Zero-drift Warm Transfer MasterFighterV3 -> V4.0")
    parser.add_argument("--root", default=ROOT_DIR, help="Path to Arena_Lab_V2 root directory")
    parser.add_argument("--dry-run", action="store_true", help="Verify migration without writing files")
    parser.add_argument("--export-unity", default="", help="Optional output path for master_fighter_v3.bytes")
    args = parser.parse_args()
    run_warm_transfer(os.path.abspath(args.root), dry_run=args.dry_run, export_unity_path=args.export_unity)


if __name__ == "__main__":
    main()
