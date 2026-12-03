# -*- coding: utf-8 -*-
"""
Arena Lab V3 — Phase 3 (P3) Generational 42-Model Deck Evolution League
(`trainer/deck_league_v3.py`).

Design Guarantees:
  1. Cryptographically Frozen Master Fighter:
       Loads the frozen `MasterFighterV3` with ZERO optimizer attached, enforces
       `eval() + requires_grad_(False) + torch.inference_mode()`, and asserts exact
       RAM (parameters + buffers) & Disk SHA-256 invariance BEFORE and AFTER EVERY generation!
  2. Generational Meta Freeze (Zero Rock-Paper-Scissors Chaos):
       Within Generation g, the Opponent Field (Canonical Decks + Frozen Gen g-1 Elites +
       Hall of Fame Archive) is 100% immutable while all 42 Deck Builders evolve independently.
  3. Clean Game-Balance Diagnostics:
       Because every match on both sides is piloted by the exact same Frozen MasterFighterV3,
       any restricted archetype (Element / Tribe / Style) that finishes with low fitness & WR
       directly exposes genuinely weak or missing card support for game balance tuning!
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
import os
import random
import sys
import time
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import torch

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from engine.battle_engine import BattleEngine
from engine.benchmark_ruler import deal_seed, ensure_canonical_decks
from engine.card_encoder_v3 import CardCatalogEncoderV3
from engine.card_model import DECK_SIZE, CardDB, extract_settled_deck_ids, get_card_db
from engine.deck_builder_v3 import DeckBuilderV3, evaluate_deck_vs_field, validate_deck_40
from engine.deck_sampler_v3 import play_single_game_v3
from engine.master_fighter_v3 import (
    FrozenMasterPlayerV3,
    MasterFighterV3,
    assert_frozen_unchanged,
    compute_file_sha256,
)
from engine.roster_40 import ROSTER_40, ROSTER_MAP, compute_style_score
from trainer.stats_store import StatsStore

FROZEN_MASTER_DIR = os.path.join(ROOT_DIR, "benchmarks", "master_fighter_v3_frozen")
MASTER_V3_DIR = os.path.join(ROOT_DIR, "benchmarks", "master_fighter_v3")
V3_DECKS_OUT_DIR = os.path.join(ROOT_DIR, "saved_models_v3_decks")
V3_LEAGUE_LOGS_DIR = os.path.join(ROOT_DIR, "logs", "v3_deck_league")
V3_ANALYTICS_STORE_DIR = os.path.join(ROOT_DIR, "logs_v3")


def _atomic_write_json(path: str, payload: Any) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
    os.replace(tmp, path)


def load_frozen_master_v3(
    db: Optional[CardDB] = None,
    frozen_dir: str = FROZEN_MASTER_DIR,
    allow_champion_fallback: bool = True,
) -> Tuple[FrozenMasterPlayerV3, Dict[str, Any]]:
    """
    Loads the frozen MasterFighterV3 checkpoint and verifies cryptographic Disk + RAM SHA-256.
    """
    db = db if db is not None else get_card_db()
    catalog = CardCatalogEncoderV3(db)
    meta_p = os.path.join(frozen_dir, "master_frozen_meta.json")
    pt_p = os.path.join(frozen_dir, "master_fighter_v3_frozen.pt")

    expected_disk = None
    expected_ram = None
    source_label = "graduated_frozen"

    if os.path.isfile(pt_p):
        if os.path.isfile(meta_p):
            meta = json.load(open(meta_p, "r", encoding="utf-8"))
            expected_disk = meta.get("disk_sha256")
            expected_ram = meta.get("ram_sha256")
    elif allow_champion_fallback:
        pt_p = os.path.join(MASTER_V3_DIR, "champion.pt")
        source_label = "champion_checkpoint"
        if not os.path.isfile(pt_p):
            raise FileNotFoundError(
                f"No frozen MasterFighterV3 found at '{frozen_dir}' or '{pt_p}'. Complete P2 first!"
            )
    else:
        raise FileNotFoundError(f"Graduated MasterFighterV3 not found at '{pt_p}'.")

    disk_sha = compute_file_sha256(pt_p)
    if expected_disk and disk_sha != expected_disk:
        raise RuntimeError(f"Disk SHA-256 mismatch on '{pt_p}': expected={expected_disk[:16]} got={disk_sha[:16]}")

    ckpt = torch.load(pt_p, map_location="cpu", weights_only=False)
    model = MasterFighterV3(catalog)
    model.load_state_dict(ckpt["state_dict"])
    pilot = FrozenMasterPlayerV3(model, db=db, deterministic=True)
    if expected_ram and pilot.ram_sha256 != expected_ram:
        raise RuntimeError(f"RAM SHA-256 mismatch: expected={expected_ram[:16]} got={pilot.ram_sha256[:16]}")

    info = {
        "source": source_label,
        "checkpoint_path": pt_p,
        "ram_sha256": pilot.ram_sha256,
        "disk_sha256": disk_sha,
    }
    return pilot, info


@dataclass
class DeckLeagueConfigV3:
    generations: int = 5
    rounds_per_model_per_gen: int = 2
    candidates_per_round: int = 3
    pairs_per_opponent: int = 4
    field_size: int = 8               # 4 Canonical + 2 Gen Elites + 2 Hall of Fame
    min_fitness_delta: float = 0.005
    require_ci_positive: bool = True
    patience_to_settle: int = 4
    exclude_holdout: bool = False     # After Master graduation, all 1,470 cards are open for game balance
    model_ids: Optional[List[str]] = None  # None = all 42 models in ROSTER_40
    seed: int = 20261202
    decks_dir: str = V3_DECKS_OUT_DIR
    logs_dir: str = V3_LEAGUE_LOGS_DIR
    analytics_store_dir: str = V3_ANALYTICS_STORE_DIR
    record_analytics_audit: bool = True
    audit_opponents_per_model: int = 6  # Matched duplicate-bridge pairs/model recorded into logs_v3 StatsStore


class GenerationalDeckLeagueV3:
    """
    Runs Generational Full-Field Deck Evolution for all 42 Roster Models using an
    immutably frozen MasterFighterV3 (zero weight updates, cryptographic SHA-256 checks).
    """

    def __init__(
        self,
        frozen_pilot: FrozenMasterPlayerV3,
        pilot_info: Dict[str, Any],
        cfg: Optional[DeckLeagueConfigV3] = None,
        db: Optional[CardDB] = None,
    ) -> None:
        self.db = db if db is not None else get_card_db()
        self.cfg = cfg if cfg is not None else DeckLeagueConfigV3()
        self.pilot = frozen_pilot
        self.pilot_info = dict(pilot_info)
        self.rng = random.Random(self.cfg.seed)

        cd = ensure_canonical_decks(self.db)
        self.canonical_field: List[Tuple[str, List[int]]] = [
            (name, list(cd["decks"][name])) for name in cd["deck_names"]
        ]

        specs = [ROSTER_MAP[m] for m in self.cfg.model_ids] if self.cfg.model_ids else list(ROSTER_40)
        self.builders: Dict[str, DeckBuilderV3] = {}
        claimed_free: set[int] = set()
        for idx, spec in enumerate(specs):
            init_dk = self._try_load_existing_deck(spec.model_id)
            excl = set(claimed_free) if spec.category == "Free" else None
            b = DeckBuilderV3(
                spec=spec,
                db=self.db,
                initial_deck=init_dk,
                exclude_holdout=self.cfg.exclude_holdout,
                free_excluded_ids=excl,
                seed=self.cfg.seed + idx * 101,
            )
            self.builders[spec.model_id] = b
            if spec.category == "Free":
                claimed_free.update(b.deck)

        self.generation: int = 0
        self.hall_of_fame: List[Tuple[str, List[int]]] = []
        self.last_rankings: List[Dict[str, Any]] = []
        self.stats_store: Optional[StatsStore] = None
        if self.cfg.record_analytics_audit:
            os.makedirs(self.cfg.analytics_store_dir, exist_ok=True)
            os.makedirs(self.cfg.decks_dir, exist_ok=True)
            self.stats_store = StatsStore(
                logs_dir=self.cfg.analytics_store_dir,
                saved_models_dir=self.cfg.decks_dir,
                read_only=False,
            )

    def _try_load_existing_deck(self, model_id: str) -> Optional[List[int]]:
        p = os.path.join(self.cfg.decks_dir, model_id, "settled_deck.json")
        if os.path.isfile(p):
            try:
                dk = extract_settled_deck_ids(json.load(open(p, "r", encoding="utf-8")), expected_len=DECK_SIZE)
                if len(dk) == DECK_SIZE:
                    return dk
            except Exception:
                pass
        return None

    def _verify_pilot_frozen(self) -> None:
        assert_frozen_unchanged(
            self.pilot.model,
            expected_ram_sha256=self.pilot_info["ram_sha256"],
            checkpoint_path=self.pilot_info.get("checkpoint_path"),
            expected_disk_sha256=self.pilot_info.get("disk_sha256"),
        )

    def _build_frozen_generation_field(self) -> List[Tuple[str, List[int]]]:
        """Constructs the immutable Full Meta Field for the current generation."""
        field: List[Tuple[str, List[int]]] = list(self.canonical_field)
        remaining = max(0, self.cfg.field_size - len(field))
        if remaining <= 0:
            return field[: self.cfg.field_size]

        # Add top settled/leading decks from previous generation + Hall of Fame archive
        extra: List[Tuple[str, List[int]]] = []
        if self.last_rankings:
            for r in self.last_rankings[: max(2, remaining // 2)]:
                mid = r["model_id"]
                if mid in self.builders:
                    extra.append((f"gen{self.generation - 1}:{mid}", list(self.builders[mid].deck)))
        if self.hall_of_fame:
            hof_sample = self.hall_of_fame[-max(2, remaining - len(extra)) :]
            extra.extend([(n, list(dk)) for n, dk in hof_sample])

        return (field + extra)[: self.cfg.field_size]

    def _save_model_deck(self, model_id: str, deck: List[int], metrics: Dict[str, Any]) -> None:
        out_p = os.path.join(self.cfg.decks_dir, model_id, "settled_deck.json")
        payload = {
            "model_id": model_id,
            "generation": self.generation,
            "settled": bool(self.builders[model_id].settled),
            "master_ram_sha256": self.pilot_info["ram_sha256"],
            "metrics": metrics,
            "cards": [int(x) for x in deck],
        }
        _atomic_write_json(out_p, payload)

    def run_fair_analytics_audit(
        self,
        opponents_per_model: Optional[int] = None,
        log_fn: Optional[Callable[[str], None]] = None,
    ) -> int:
        """
        Records clean duplicate-bridge evaluation matches across all evolved V3 decks
        piloted by the Cryptographically Frozen MasterFighterV3 directly into `logs_v3/`
        (`StatsStore`), populating ALL 17 Analytics tabs (Balance, Cards, Combat, Meta,
        Abilities, Skill Pricing, Decks, Enjoyment, Pace, Survival, etc.) with pure V3 data!
        """
        if self.stats_store is None:
            return 0
        self._verify_pilot_frozen()
        mids = sorted(self.builders.keys())
        n = len(mids)
        if n < 2:
            return 0

        k_opp = max(1, min(n - 1, int(opponents_per_model or self.cfg.audit_opponents_per_model)))
        eng = BattleEngine(self.db)
        pending_hist: List[str] = []
        matches_recorded = 0
        seen_pairs = set()

        for i, mid_a in enumerate(mids):
            dk_a = self.builders[mid_a].deck
            for step in range(1, k_opp + 1):
                j = (i + step * 7) % n
                if j == i:
                    j = (j + 1) % n
                mid_b = mids[j]
                pk = (min(mid_a, mid_b), max(mid_a, mid_b))
                if pk in seen_pairs:
                    continue
                seen_pairs.add(pk)
                dk_b = self.builders[mid_b].deck
                d_seed = deal_seed(self.cfg.seed + self.generation * 7919, i * 101 + j, matches_recorded)

                # Game A: mid_a on Seat 0 vs mid_b on Seat 1
                play_single_game_v3(eng, dk_a, dk_b, self.pilot, self.pilot, d_seed)
                res_a = eng.get_result()
                st_a0 = compute_style_score(self.builders[mid_a].spec, res_a, 0)
                st_b1 = compute_style_score(self.builders[mid_b].spec, res_a, 1)
                self.stats_store.record_match(mid_a, mid_b, res_a, (st_a0, st_b1), pending_hist)
                matches_recorded += 1

                # Game B: mid_b on Seat 0 vs mid_a on Seat 1 (EXACT SAME deal_seed!)
                play_single_game_v3(eng, dk_b, dk_a, self.pilot, self.pilot, d_seed)
                res_b = eng.get_result()
                st_b0 = compute_style_score(self.builders[mid_b].spec, res_b, 0)
                st_a1 = compute_style_score(self.builders[mid_a].spec, res_b, 1)
                self.stats_store.record_match(mid_b, mid_a, res_b, (st_b0, st_a1), pending_hist)
                matches_recorded += 1

        self.stats_store.flush_history(pending_hist)
        self.stats_store.save_all(include_heavy=True)
        self._verify_pilot_frozen()
        if log_fn:
            log_fn(
                f"[V3 Analytics Store] Recorded {matches_recorded} pure Frozen-Master matches "
                f"into '{self.cfg.analytics_store_dir}' (All 17 Analytics tabs updated!)"
            )
        return matches_recorded

    def run_generation(self, log_fn: Optional[Callable[[str], None]] = None) -> Dict[str, Any]:
        """Executes one complete Generational Full-Field evolution cycle across all configured models."""
        self._verify_pilot_frozen()
        t0 = time.time()
        self.generation += 1
        frozen_field = self._build_frozen_generation_field()
        eng = BattleEngine(self.db)

        gen_rows: List[Dict[str, Any]] = []
        accepted_total = 0

        for m_idx, (mid, builder) in enumerate(self.builders.items()):
            # Enforce strict Free-10 mutual disjointness dynamically across every generation
            if builder.spec.category == "Free":
                other_free_cards: set[int] = set()
                for omid, ob in self.builders.items():
                    if omid != mid and ob.spec.category == "Free":
                        other_free_cards.update(ob.deck)
                builder.set_free_excluded_ids(other_free_cards)

            last_rec: Dict[str, Any] = {}
            for r_i in range(max(1, self.cfg.rounds_per_model_per_gen)):
                if builder.settled and r_i > 0:
                    break
                r_seed = self.cfg.seed + self.generation * 100003 + m_idx * 997 + r_i * 53
                last_rec = builder.evolve_one_round(
                    frozen_pilot=self.pilot,
                    field_decks=frozen_field,
                    num_candidates=self.cfg.candidates_per_round,
                    pairs_per_opponent=self.cfg.pairs_per_opponent,
                    base_seed=r_seed,
                    min_fitness_delta=self.cfg.min_fitness_delta,
                    require_ci_positive=self.cfg.require_ci_positive,
                    patience_to_settle=self.cfg.patience_to_settle,
                    eng=eng,
                )
                if last_rec["accepted"]:
                    accepted_total += 1

            self._save_model_deck(mid, builder.deck, last_rec)
            gen_rows.append({
                "model_id": mid,
                "category": builder.spec.category,
                "display_name": builder.spec.display_name,
                "mean_wr_pct": last_rec["mean_wr_pct"],
                "worst_matchup_pct": last_rec["worst_matchup_pct"],
                "style_mastery_pct": last_rec.get("style_mastery_pct", 0.0),
                "fitness_pct": last_rec["fitness_pct"],
                "settled": builder.settled,
                "accepted_in_gen": last_rec["accepted"],
            })

        # Record pure Frozen-Master evaluation matches into isolated V3 StatsStore (`logs_v3/`)
        audit_matches = self.run_fair_analytics_audit(log_fn=log_fn) if self.cfg.record_analytics_audit else 0

        # Verify cryptographic zero-drift AFTER full generation + analytics audit
        self._verify_pilot_frozen()

        gen_rows.sort(key=lambda r: (-r["fitness_pct"], -r["mean_wr_pct"]))
        self.last_rankings = gen_rows

        # Archive generation leader into Hall of Fame so future generations never forget old meta!
        if gen_rows:
            top_mid = gen_rows[0]["model_id"]
            self.hall_of_fame.append((f"hof_g{self.generation}:{top_mid}", list(self.builders[top_mid].deck)))
            if len(self.hall_of_fame) > 12:
                self.hall_of_fame.pop(0)

        # Build Game Balance Diagnostic Summary (flags weakest & strongest styles cleanly!)
        weak_styles = [r for r in reversed(gen_rows) if r["mean_wr_pct"] < 45.0]
        strong_styles = [r for r in gen_rows if r["mean_wr_pct"] > 55.0]
        dt = round(time.time() - t0, 1)

        report = {
            "generation": self.generation,
            "elapsed_sec": dt,
            "models_evaluated": len(gen_rows),
            "accepted_swaps": accepted_total,
            "settled_count": sum(1 for r in gen_rows if r["settled"]),
            "analytics_matches_recorded": audit_matches,
            "field_size": len(frozen_field),
            "field_names": [n for n, _ in frozen_field],
            "master_ram_sha256": self.pilot_info["ram_sha256"],
            "master_disk_sha256": self.pilot_info["disk_sha256"],
            "freeze_verified": True,
            "balance_flags": {
                "underpowered_styles_lt45": [r["model_id"] for r in weak_styles],
                "overpowered_styles_gt55": [r["model_id"] for r in strong_styles],
            },
            "rankings": gen_rows,
            "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        }
        _atomic_write_json(os.path.join(self.cfg.logs_dir, "balance_report_v3.json"), report)
        if log_fn:
            top = gen_rows[0] if gen_rows else {"model_id": "-", "fitness_pct": 0.0}
            bot = gen_rows[-1] if gen_rows else {"model_id": "-", "fitness_pct": 0.0}
            log_fn(
                f"[V3 Deck League Gen {self.generation}] Models={len(gen_rows)} | Swaps={accepted_total} "
                f"| Settled={report['settled_count']}/{len(gen_rows)} | Top={top['model_id']} ({top['fitness_pct']}%) "
                f"| Weakest={bot['model_id']} ({bot['fitness_pct']}%) | FreezeSHA=OK | {dt}s"
            )
        return report

    def run(
        self,
        stop_event: Optional[Any] = None,
        log_fn: Optional[Callable[[str], None]] = None,
    ) -> Dict[str, Any]:
        stop_flag = os.path.join(self.cfg.logs_dir, "stop.flag")
        last_rep: Dict[str, Any] = {}
        for _ in range(self.cfg.generations):
            if stop_event is not None and stop_event.is_set():
                break
            if os.path.isfile(stop_flag):
                try:
                    os.remove(stop_flag)
                except OSError:
                    pass
                break
            last_rep = self.run_generation(log_fn=log_fn)
        return last_rep


def main() -> None:
    parser = argparse.ArgumentParser(description="Arena Lab V3 — Phase 3 Generational 42-Model Deck League")
    parser.add_argument("--generations", type=int, default=5)
    parser.add_argument("--rounds", type=int, default=2)
    parser.add_argument("--candidates", type=int, default=3)
    parser.add_argument("--pairs-per-opp", type=int, default=4)
    parser.add_argument("--allow-champion-fallback", action="store_true")
    args = parser.parse_args()

    db = get_card_db()
    pilot, pinfo = load_frozen_master_v3(db, allow_champion_fallback=args.allow_champion_fallback)
    cfg = DeckLeagueConfigV3(
        generations=args.generations,
        rounds_per_model_per_gen=args.rounds,
        candidates_per_round=args.candidates,
        pairs_per_opponent=args.pairs_per_opp,
    )
    league = GenerationalDeckLeagueV3(pilot, pinfo, cfg=cfg, db=db)
    league.run(log_fn=print)


if __name__ == "__main__":
    main()
