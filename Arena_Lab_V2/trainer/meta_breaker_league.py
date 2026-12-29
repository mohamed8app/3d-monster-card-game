# -*- coding: utf-8 -*-
"""
Arena_Lab_V2 — Meta-Breaker 10 Red-Team League (100% Isolated)
==============================================================
Dedicated 10-model adversarial Red-Team league (`breaker_anomaly` .. `breaker_antimeta`)
built to hunt balance exploits, OTKs, Turn-40 Shock stalls, face-bypass, mana-cheat loops,
covenant stacking, T1-T2 zerg, T6-T7/Evo greed, and Hidden Stance A/B abuse — strictly
within official game rules, with ZERO overlap with the Core 30 Archetype League.

100% Directory Isolation:
  - Writes ONLY to:
      * `saved_models_meta_breaker_10/`
      * `logs_meta_breaker_10/`
      * `logs_meta_breaker_league/`
  - NEVER touches Core 30 (`logs_v3/`, `logs_v3_dev/`, `saved_models_v3_decks/`)
    or Open Meta 20 (`logs_open_meta/`, `saved_models_open_meta/`).
"""

from __future__ import annotations

import argparse
import ctypes
import json
import os
import random
import shutil
import sys
import time
from collections import Counter
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

import torch

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from engine.battle_engine import BattleEngine
from engine.card_model import DECK_SIZE, MAX_COPIES, CardDB, get_card_db
from engine.deck_builder_v3 import (
    DeckBuilderV3,
    append_deck_archive,
    compute_league_diversity_metrics,
    evaluate_deck_vs_field,
    play_single_game_v3,
)
from engine.deck_synergy_net import (
    DeckExperienceStore,
    DeckSynergyNet,
    load_synergy_net_compat,
    train_synergy_net,
)
from engine.master_fighter_v3 import (
    CardCatalogEncoderV3,
    FrozenMasterPlayerV3,
    compute_model_state_sha256,
)
from engine.roster_40 import (
    META_BREAKER_IDS,
    META_BREAKER_MAP,
    META_BREAKER_SPECS,
    ModelSpec,
    build_legal_card_mask,
    compute_match_reward,
)
from trainer.deck_league_v3 import load_frozen_master_v3
from trainer.stats_store import StatsStore


def _disable_windows_console_quickedit() -> None:
    if os.name != "nt":
        return
    try:
        k32 = ctypes.windll.kernel32
        h = k32.GetStdHandle(-10)
        mode = ctypes.c_uint32()
        if k32.GetConsoleMode(h, ctypes.byref(mode)):
            k32.SetConsoleMode(h, (mode.value & ~0x0040) | 0x0080)
    except Exception:
        pass


def _atomic_write_json(path: str, data: Any, indent: int = 2) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=indent)
    for _ in range(8):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            time.sleep(0.05)
    shutil.copyfile(tmp, path)
    try:
        os.remove(tmp)
    except OSError:
        pass


def _build_initial_breaker_deck(spec: ModelSpec, db: CardDB, rng: random.Random) -> List[int]:
    """Generates a legal 40-card starting deck tailored to each Breaker's legal mask."""
    mask = build_legal_card_mask(spec, db)
    legal_ids = [i + 1 for i, ok in enumerate(mask) if ok]
    mons = [cid for cid in legal_ids if db.get(cid).type == "monster"]
    others = [cid for cid in legal_ids if db.get(cid).type != "monster"]

    deck: List[int] = []
    counts: Counter = Counter()

    def _add_from(pool: List[int], target: int) -> None:
        if not pool:
            return
        tries = 0
        while len(deck) < target and tries < 5000:
            tries += 1
            cid = pool[rng.randrange(len(pool))]
            if counts[cid] < MAX_COPIES:
                deck.append(cid)
                counts[cid] += 1

    # Mild archetype-friendly starter mix (evolution quickly adapts from here)
    n_mons = 26 if spec.model_id not in ("breaker_covenant", "breaker_manacheat") else 20
    _add_from(mons, min(DECK_SIZE, n_mons))
    _add_from(others, DECK_SIZE)
    _add_from(legal_ids, DECK_SIZE)
    deck.sort()
    assert len(deck) == DECK_SIZE, f"Starter deck for {spec.model_id} has {len(deck)} cards!"
    return deck


@dataclass
class MetaBreakerConfig:
    root_dir: str = ROOT_DIR
    generations: int = 15
    candidates_per_round: int = 10
    opponents_per_eval: int = 5
    pairs_per_opponent: int = 4          # Stage-2 Confirmation (40 games/finalist, up from 20 for higher statistical power)
    screen_pairs_per_opponent: int = 1   # Stage-1 Discovery fast screen
    top_k_confirm: int = 2
    exploit_confirm_pairs: int = 6       # Independent confirmation pairs for flagged exploit decks (WR >= 62%)
    audit_pairs_per_gen: int = 1
    final_audit_pairs: int = 3
    seed: int = 20261222
    fresh_start: bool = False
    master_ckpt: str = ""


class MetaBreaker10League:
    """Isolated 10-Model Red-Team / Exploit-Hunter League."""

    def __init__(self, cfg: MetaBreakerConfig) -> None:
        self.cfg = cfg
        self.root = cfg.root_dir
        self.logs_dir = os.path.join(self.root, "logs_meta_breaker_10")
        self.league_logs_dir = os.path.join(self.root, "logs_meta_breaker_league")
        self.saved_models_dir = os.path.join(self.root, "saved_models_meta_breaker_10")

        if cfg.fresh_start:
            for d in (self.logs_dir, self.league_logs_dir, self.saved_models_dir):
                if os.path.isdir(d):
                    shutil.rmtree(d, ignore_errors=True)

        for d in (self.logs_dir, self.league_logs_dir, self.saved_models_dir):
            os.makedirs(d, exist_ok=True)

        self.state_path = os.path.join(self.league_logs_dir, "meta_breaker_state.json")
        self.report_path = os.path.join(self.league_logs_dir, "balance_report_meta_breaker.json")
        self.syn_ckpt_path = os.path.join(self.league_logs_dir, "synergy_net_breaker.pt")
        self.exp_path = os.path.join(self.league_logs_dir, "deck_experience_breaker.json")

        self.db: CardDB = get_card_db()
        self.eng = BattleEngine(self.db)
        self.store = StatsStore(logs_dir=self.logs_dir, saved_models_dir=self.saved_models_dir)
        self.store.reload()

        # Load frozen MasterFighterV3
        frozen_dir = cfg.master_ckpt
        if frozen_dir and os.path.isfile(frozen_dir):
            frozen_dir = os.path.dirname(frozen_dir)
        if not frozen_dir:
            frozen_dir = os.path.join(ROOT_DIR, "benchmarks", "master_fighter_v3_frozen")
        self.pilot, self.master_meta = load_frozen_master_v3(
            db=self.db,
            frozen_dir=frozen_dir,
        )
        self.master_model = self.pilot.model
        self.master_sha = compute_model_state_sha256(self.master_model)

        # Isolated DeckSynergyNet & experience store
        self.catalog_enc = CardCatalogEncoderV3(self.db)
        self.exp_store = DeckExperienceStore()
        if os.path.isfile(self.exp_path) and not cfg.fresh_start:
            try:
                self.exp_store.load_compressed(self.exp_path)
            except Exception:
                pass
        self.syn_net = DeckSynergyNet(self.catalog_enc)
        if os.path.isfile(self.syn_ckpt_path) and not cfg.fresh_start:
            load_synergy_net_compat(self.syn_net, self.syn_ckpt_path)

        self.completed_gen = 0
        self.builders: Dict[str, DeckBuilderV3] = {}
        self._init_or_resume_builders()

    def _init_or_resume_builders(self) -> None:
        saved_state: Dict[str, Any] = {}
        if os.path.isfile(self.state_path) and not self.cfg.fresh_start:
            try:
                with open(self.state_path, "r", encoding="utf-8") as f:
                    saved_state = json.load(f)
                self.completed_gen = int(saved_state.get("completed_gen", 0))
            except Exception:
                saved_state = {}

        saved_decks = saved_state.get("decks", {}) if isinstance(saved_state, dict) else {}
        for idx, spec in enumerate(META_BREAKER_SPECS):
            rng = random.Random(self.cfg.seed + idx * 1009)
            init_deck = saved_decks.get(spec.model_id)
            if not isinstance(init_deck, list) or len(init_deck) != DECK_SIZE:
                init_deck = _build_initial_breaker_deck(spec, self.db, rng)
            b = DeckBuilderV3(spec=spec, db=self.db, initial_deck=list(init_deck), seed=self.cfg.seed + idx * 131)
            self.builders[spec.model_id] = b
            self._persist_deck_file(spec.model_id, b.deck)

    def _persist_deck_file(self, model_id: str, deck: List[int]) -> None:
        mdir = os.path.join(self.saved_models_dir, model_id)
        os.makedirs(mdir, exist_ok=True)
        _atomic_write_json(os.path.join(mdir, "deck_v3.json"), {"model_id": model_id, "deck": list(deck)})
        self.store.set_settled_deck(model_id, list(deck))

    def _save_state(self) -> None:
        _atomic_write_json(
            self.state_path,
            {
                "completed_gen": self.completed_gen,
                "master_sha256": self.master_sha,
                "decks": {mid: list(b.deck) for mid, b in self.builders.items()},
                "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            },
        )

    def _run_round_robin_audit(self, gen: int, pairs: int) -> Tuple[int, Dict[str, Dict[str, float]]]:
        """Full 10x9 round-robin audit across all 10 Meta-Breakers, recording into isolated StatsStore."""
        stats: Dict[str, Dict[str, float]] = {
            mid: {"wins": 0.0, "matches": 0.0, "turns_sum": 0.0, "style_sum": 0.0, "turn40_wins": 0.0}
            for mid in META_BREAKER_IDS
        }
        matches_done = 0
        pending_hist: List[str] = []
        for i, m1 in enumerate(META_BREAKER_IDS):
            for j in range(i + 1, len(META_BREAKER_IDS)):
                m2 = META_BREAKER_IDS[j]
                d1 = self.builders[m1].deck
                d2 = self.builders[m2].deck
                s1, s2 = META_BREAKER_MAP[m1], META_BREAKER_MAP[m2]
                for p in range(pairs):
                    base_seed = self.cfg.seed + gen * 100000 + i * 1000 + j * 50 + p * 2
                    for swap in (0, 1):
                        a_id, b_id = (m1, m2) if swap == 0 else (m2, m1)
                        da, db_ = (d1, d2) if swap == 0 else (d2, d1)
                        sa, sb = (s1, s2) if swap == 0 else (s2, s1)
                        play_single_game_v3(
                            self.eng, da, db_, self.pilot, self.pilot, base_seed + swap
                        )
                        res = self.eng.get_result()
                        _, st_a = compute_match_reward(sa, res, 0)
                        _, st_b = compute_match_reward(sb, res, 1)
                        uid = f"mb10_g{gen:02d}_{a_id}_{b_id}_p{p}_s{swap}"
                        self.store.record_match(
                            a_id, b_id, res, (st_a, st_b), pending_hist,
                            match_uid=uid, meta={"league": "meta_breaker_10", "gen": gen},
                        )
                        matches_done += 1

                        for side_idx, mid_cur, st_val in ((0, a_id, st_a), (1, b_id, st_b)):
                            rec = stats[mid_cur]
                            rec["matches"] += 1.0
                            rec["turns_sum"] += float(res.turns)
                            rec["style_sum"] += float(st_val)
                            if res.winner == side_idx:
                                rec["wins"] += 1.0
                                if res.turns >= 40:
                                    rec["turn40_wins"] += 1.0

        if pending_hist:
            self.store.flush_history(pending_hist)
        self.store.save_all()
        return matches_done, stats

    def run(self) -> Dict[str, Any]:
        _disable_windows_console_quickedit()
        t0 = time.time()
        print(
            f"[META-BREAKER-10] Starting Red-Team League | Gens={self.cfg.generations} "
            f"| ResumeFrom={self.completed_gen} | MasterSHA={self.master_sha[:12]}",
            flush=True,
        )

        for gen in range(self.completed_gen + 1, self.cfg.generations + 1):
            g_t0 = time.time()
            rng = random.Random(self.cfg.seed + gen * 7919)
            swaps = 0

            for idx, spec in enumerate(META_BREAKER_SPECS):
                mid = spec.model_id
                opp_pool = [m for m in META_BREAKER_IDS if m != mid]
                rng.shuffle(opp_pool)
                chosen_opps = opp_pool[: min(self.cfg.opponents_per_eval, len(opp_pool))]
                field_decks = [(om, self.builders[om].deck) for om in chosen_opps]

                out = self.builders[mid].evolve_one_round(
                    frozen_pilot=self.pilot,
                    field_decks=field_decks,
                    num_candidates=self.cfg.candidates_per_round,
                    pairs_per_opponent=self.cfg.pairs_per_opponent,
                    base_seed=self.cfg.seed + gen * 50000 + idx * 997,
                    eng=self.eng,
                    synergy_net=self.syn_net if len(self.exp_store.deck_records) >= 40 else None,
                    screen_pairs_per_opponent=self.cfg.screen_pairs_per_opponent,
                    top_k_confirm=self.cfg.top_k_confirm,
                    generation=gen,
                    round_idx=idx,
                )
                if out.get("accepted"):
                    swaps += 1
                    self._persist_deck_file(mid, self.builders[mid].deck)

                # Record deck fitness in isolated experience store
                try:
                    self.exp_store.record_deck_eval(
                        deck_ids=self.builders[mid].deck,
                        fitness=float(out.get("best_fitness", 0.0)),
                        mean_wr=float(out.get("best_wr", 0.5)),
                        model_id=mid,
                        category=spec.category,
                        generation=gen,
                    )
                except Exception:
                    pass

            # Train isolated DeckSynergyNet if enough experience collected
            if len(self.exp_store.deck_records) >= 40:
                try:
                    train_synergy_net(self.syn_net, self.exp_store, self.db, epochs=6)
                    torch.save(self.syn_net.state_dict(), self.syn_ckpt_path)
                except Exception:
                    pass
            try:
                self.exp_store.save_compressed(self.exp_path)
            except Exception:
                pass

            is_final = (gen == self.cfg.generations)
            audit_pairs = self.cfg.final_audit_pairs if is_final else self.cfg.audit_pairs_per_gen
            rec_matches, audit_stats = self._run_round_robin_audit(gen, pairs=audit_pairs)

            # MasterFighterV3 strict freeze check
            assert compute_model_state_sha256(self.master_model) == self.master_sha, "MasterFighterV3 freeze SHA mismatch!"

            self.completed_gen = gen
            self._save_state()

            # Write summary report
            standings = []
            for mid in META_BREAKER_IDS:
                s = audit_stats[mid]
                m = max(1.0, s["matches"])
                standings.append({
                    "model_id": mid,
                    "display_name": META_BREAKER_MAP[mid].display_name,
                    "winrate_pct": round(100.0 * s["wins"] / m, 2),
                    "avg_turns": round(s["turns_sum"] / m, 2),
                    "avg_style": round(s["style_sum"] / m, 3),
                    "turn40_wins": int(s["turn40_wins"]),
                    "matches": int(s["matches"]),
                })
            standings.sort(key=lambda x: -x["winrate_pct"])
            cur_decks = {mid: list(b.deck) for mid, b in self.builders.items()}
            diversity = compute_league_diversity_metrics(cur_decks, self.db)
            try:
                append_deck_archive(
                    os.path.join(self.league_logs_dir, "deck_archive_history.json"),
                    gen,
                    cur_decks,
                    {s["model_id"]: {"wr_pct": s["winrate_pct"], "turn40_wins": s["turn40_wins"]} for s in standings},
                )
            except Exception:
                pass
            _atomic_write_json(
                self.report_path,
                {
                    "generation": gen,
                    "total_generations": self.cfg.generations,
                    "audit_matches": rec_matches,
                    "swaps_accepted": swaps,
                    "diversity": diversity,
                    "standings": standings,
                },
            )
            top = standings[0]
            print(
                f"[META-BREAKER-10] Gen {gen:2d}/{self.cfg.generations} | Swaps={swaps:2d}/10 "
                f"| AuditMatches={rec_matches:3d} | Top={top['model_id']} ({top['winrate_pct']:.1f}%) "
                f"| {time.time() - g_t0:.1f}s",
                flush=True,
            )

        elapsed = round(time.time() - t0, 1)
        print(f"\n[META-BREAKER-10] ALL DONE in {elapsed}s! Logs: {self.logs_dir}", flush=True)
        return {"status": "done", "completed_gen": self.completed_gen, "elapsed_sec": elapsed}


def parse_args() -> MetaBreakerConfig:
    p = argparse.ArgumentParser(description="Meta-Breaker 10 Red-Team Exploit League (100% Isolated)")
    p.add_argument("--root-dir", type=str, default=ROOT_DIR)
    p.add_argument("--generations", type=int, default=15)
    p.add_argument("--candidates", type=int, default=10)
    p.add_argument("--opponents", type=int, default=5)
    p.add_argument("--pairs-per-opp", type=int, default=2)
    p.add_argument("--screen-pairs", type=int, default=1)
    p.add_argument("--top-k-confirm", type=int, default=2)
    p.add_argument("--audit-pairs-per-gen", type=int, default=1)
    p.add_argument("--final-audit-pairs", type=int, default=2)
    p.add_argument("--seed", type=int, default=20261222)
    p.add_argument("--fresh-start", action="store_true")
    p.add_argument("--master-ckpt", type=str, default="")
    a = p.parse_args()
    return MetaBreakerConfig(
        root_dir=a.root_dir,
        generations=a.generations,
        candidates_per_round=a.candidates,
        opponents_per_eval=a.opponents,
        pairs_per_opponent=a.pairs_per_opp,
        screen_pairs_per_opponent=a.screen_pairs,
        top_k_confirm=a.top_k_confirm,
        audit_pairs_per_gen=a.audit_pairs_per_gen,
        final_audit_pairs=a.final_audit_pairs,
        seed=a.seed,
        fresh_start=a.fresh_start,
        master_ckpt=a.master_ckpt,
    )


if __name__ == "__main__":
    cfg = parse_args()
    MetaBreaker10League(cfg).run()
