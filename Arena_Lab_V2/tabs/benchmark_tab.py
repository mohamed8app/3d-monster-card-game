# -*- coding: utf-8 -*-
"""
Arena_Lab_V2 — Tab #20: Live Competitive Benchmark vs Big-4 CCGs (`benchmark_tab.py`).
Compares our game (Deck Game V4) against:
  1. Hearthstone (Blizzard)
  2. Magic: The Gathering / MTG Arena (Wizards of the Coast)
  3. Yu-Gi-Oh! / Master Duel (Konami)
  4. Legends of Runeterra (Riot Games)

Every axis score for our game (0.0 – 10.0) and every evidence metric is dynamically
computed from REAL live simulation telemetry (`StatsStore`, 42 settled decks, CardDB,
Frozen Master Fighter V3/V4 & 5-Tier Difficulty Ladder).
"""

from __future__ import annotations

from collections import Counter
import json
import math
import os
import time
import tkinter as tk
from tkinter import ttk
from typing import Any, Callable, Dict, List, Optional, Tuple

from arabic_glossary import enable_treeview_sorting
from engine.card_model import CardDB, DECK_SIZE, extract_settled_deck_ids
from engine.roster_40 import ROSTER_40
from pace_tab import rtl
from trainer.stats_store import StatsStore

BG_DARK = "#0F131A"
BG_PANEL = "#171C26"
BG_CARD = "#1D2432"
BG_BORDER = "#2A3346"
FG_TEXT = "#EEF2F9"
FG_MUTED = "#94A6C0"

COL_BLUE = "#3B82F6"
COL_CYAN = "#06B6D4"
COL_GREEN = "#10B981"
COL_GOLD = "#F59E0B"
COL_RED = "#EF4444"
COL_PURPLE = "#A855F7"
COL_PINK = "#EC4899"
FONT_UI = "Segoe UI"

# Fixed expert benchmark scores (0..10) for the 4 global competitors on Game Design & Mechanics only.
COMPETITOR_META = [
    ("ours", "لعبتنا (Deck Game V4)", COL_GOLD),
    ("lor", "Legends of Runeterra", COL_CYAN),
    ("mtg", "MTG Arena", COL_PURPLE),
    ("hs", "Hearthstone", COL_BLUE),
    ("ygo", "Yu-Gi-Oh! Master Duel", COL_PINK),
]

COMP_SCORES: Dict[str, Dict[str, float]] = {
    "economy":       {"hs": 8.2, "mtg": 6.5, "ygo": 5.5, "lor": 9.4},
    "board":         {"hs": 6.0, "mtg": 5.5, "ygo": 7.2, "lor": 7.8},
    "signature":     {"hs": 7.8, "mtg": 9.5, "ygo": 8.8, "lor": 8.7},
    "skill":         {"hs": 6.2, "mtg": 7.8, "ygo": 7.0, "lor": 9.0},
    "pacing":        {"hs": 8.0, "mtg": 8.2, "ygo": 4.8, "lor": 8.5},
    "opponent_turn": {"hs": 5.5, "mtg": 9.8, "ygo": 8.5, "lor": 9.5},
    "meta":          {"hs": 7.5, "mtg": 9.4, "ygo": 7.2, "lor": 8.5},
    "win_cons":      {"hs": 8.2, "mtg": 9.8, "ygo": 8.5, "lor": 8.8},
    "onboarding":    {"hs": 9.6, "mtg": 6.0, "ygo": 3.5, "lor": 7.6},
    "ai_lab":        {"hs": 6.8, "mtg": 5.5, "ygo": 5.8, "lor": 7.2},
}


def _clamp(v: float, lo: float = 0.0, hi: float = 10.0) -> float:
    return max(lo, min(hi, float(v)))


def _band_score(val: float, ideal_lo: float, ideal_hi: float, bad_lo: float, bad_hi: float) -> float:
    """Smooth 0..10 score: 10.0 inside [ideal_lo, ideal_hi], tapering smoothly down to 2.0 outside [bad_lo, bad_hi]."""
    if ideal_lo <= val <= ideal_hi:
        return 10.0
    if val < ideal_lo:
        span = max(1e-6, ideal_lo - bad_lo)
        return _clamp(10.0 - 7.5 * ((ideal_lo - val) / span), 1.5, 10.0)
    span = max(1e-6, bad_hi - ideal_hi)
    return _clamp(10.0 - 7.5 * ((val - ideal_hi) / span), 1.5, 10.0)


def _read_json_safe(path: str) -> Optional[Dict[str, Any]]:
    if not path or not os.path.isfile(path):
        return None
    for _ in range(3):
        try:
            with open(path, "r", encoding="utf-8") as f:
                d = json.load(f)
            return d if isinstance(d, dict) else None
        except Exception:
            time.sleep(0.02)
    return None


def _load_settled_decks_for_benchmark(store: StatsStore) -> Dict[str, List[int]]:
    saved_dir = getattr(
        store,
        "saved_models_dir",
        os.path.abspath(os.path.join(store.logs_dir, "..", "saved_models_v3_decks")),
    )
    local_saved = os.path.abspath(os.path.join(os.path.dirname(__file__), "saved_models_v3_decks"))
    decks: Dict[str, List[int]] = {}
    for spec in ROSTER_40:
        mid = spec.model_id
        cids: List[int] = []
        dp = os.path.join(saved_dir, mid, "settled_deck.json")
        if not os.path.isfile(dp):
            alt_dp = os.path.join(local_saved, mid, "settled_deck.json")
            if os.path.isfile(alt_dp):
                dp = alt_dp
        if os.path.isfile(dp):
            try:
                with open(dp, "r", encoding="utf-8") as f:
                    cids = extract_settled_deck_ids(json.load(f), expected_len=DECK_SIZE)
            except Exception:
                cids = []
        if len(cids) != DECK_SIZE:
            rd = store.roster.get(mid, {}).get("settled_deck") or []
            if len(rd) == DECK_SIZE:
                cids = [int(x) for x in rd]
        if len(cids) == DECK_SIZE:
            decks[mid] = cids
    return decks


def compute_live_benchmark(db: CardDB, store: StatsStore) -> Dict[str, Any]:
    """
    Computes live 0..10 scores for all 10 weighted design/gameplay axes from `store` + `db`
    and compares them against Hearthstone, MTG Arena, Yu-Gi-Oh!, and Legends of Runeterra.
    """
    ex = store.excitement or {}
    re_d = ex.get("resource_economy", {}) or {}
    mf = ex.get("master_fun", {}) or {}
    mp = ex.get("mechanics_perf", {}) or {}
    vc = ex.get("victory_cond", {}) or {}
    enj = ex.get("enjoyment", {}) or {}
    cf = ex.get("comp_fairness", {}) or {}
    si = ex.get("strategic_intel", {}) or {}
    gp = ex.get("game_pace", {}) or {}
    cu = ex.get("card_utilization", {}) or {}
    evo = ex.get("evo_stats", {}) or {}

    total_matches = int(ex.get("total_matches", 0))
    if total_matches <= 0:
        total_matches = max(
            int(vc.get("matches", 0)),
            int(mf.get("matches", 0)),
            int(mp.get("matches", 0)),
            sum(int(r.get("matches", 0)) for r in store.roster.values()) // 2,
        )
    has_data = total_matches > 0

    decks = _load_settled_decks_for_benchmark(store)
    n_decks = len(decks)

    # Resolve active lab root to read Frozen Master & Difficulty Ladder checkpoints
    logs_abs = os.path.abspath(store.logs_dir)
    local_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    lab_root = os.path.dirname(logs_abs) if os.path.basename(logs_abs).lower().startswith("logs") else local_root
    frozen_meta = _read_json_safe(os.path.join(lab_root, "benchmarks", "master_fighter_v3_frozen", "master_frozen_meta.json"))
    if frozen_meta is None:
        frozen_meta = _read_json_safe(os.path.join(local_root, "benchmarks", "master_fighter_v3_frozen", "master_frozen_meta.json"))
    ladder_meta = _read_json_safe(os.path.join(lab_root, "benchmarks", "difficulty_ladder", "ladder_manifest.json"))
    if ladder_meta is None:
        ladder_meta = _read_json_safe(os.path.join(local_root, "benchmarks", "difficulty_ladder", "ladder_manifest.json"))

    # ------------------------------------------------------------------
    # Extract shared live metrics safely
    # ------------------------------------------------------------------
    m_avail = max(1, int(re_d.get("mana_avail", 0)))
    m_spent = int(re_d.get("mana_spent", 0))
    eff_pct = (100.0 * m_spent / m_avail) if int(re_d.get("mana_avail", 0)) > 0 else 0.0

    e_avail = max(1, int(re_d.get("early_mana_avail", 0)))
    e_spent = int(re_d.get("early_mana_spent", 0))
    early_eff_pct = (100.0 * e_spent / e_avail) if int(re_d.get("early_mana_avail", 0)) > 0 else 0.0

    ccp = [int(x) for x in re_d.get("card_cost_played", [0] * 8)]
    ccw = [int(x) for x in re_d.get("card_cost_wins", [0] * 8)]
    low_cnt = ccp[0] + ccp[1] + ccp[2]
    high_cnt = ccp[5] + ccp[6] + ccp[7]
    low_wr = (100.0 * (ccw[0] + ccw[1] + ccw[2]) / low_cnt) if low_cnt > 0 else 50.0
    high_wr = (100.0 * (ccw[5] + ccw[6] + ccw[7]) / high_cnt) if high_cnt > 0 else 50.0
    cost_wr_gap = abs(high_wr - low_wr)
    c1_wr = (100.0 * ccw[1] / ccp[1]) if ccp[1] > 0 else 50.0
    c2_wr = (100.0 * ccw[2] / ccp[2]) if ccp[2] > 0 else 50.0
    c7_wr = (100.0 * ccw[7] / ccp[7]) if ccp[7] > 0 else 50.0

    re_sides = max(1, int(re_d.get("sides_count", 0)))
    aether_draws_ps = int(re_d.get("aether_draws_total", 0)) / float(re_sides) if int(re_d.get("sides_count", 0)) > 0 else 0.0
    sac_ps = int(re_d.get("sacrifices_total", 0)) / float(re_sides) if int(re_d.get("sides_count", 0)) > 0 else 0.0

    ok_s = int(cf.get("open_ok_sides", 0))
    bk_s = int(cf.get("open_brick_sides", 0))
    brick_pct = (100.0 * bk_s / (ok_s + bk_s)) if (ok_s + bk_s) > 0 else 0.0
    ok_wr = (100.0 * int(cf.get("open_ok_wins", 0)) / ok_s) if ok_s > 0 else 50.0
    bk_wr = (100.0 * int(cf.get("open_brick_wins", 0)) / bk_s) if bk_s > 0 else 50.0
    brick_wr_gap = abs(ok_wr - bk_wr) if (ok_s >= 20 and bk_s >= 10) else 4.0

    # Board / Spatial metrics
    mf_m = max(1, int(mf.get("matches", 0)))
    lane_occ = [int(x) for x in mf.get("lane_occ", [0] * 6)]
    lane_tot = sum(lane_occ)
    lane_ent_pct = 0.0
    if lane_tot > 0:
        ent_l = -sum((v / float(lane_tot)) * math.log2(v / float(lane_tot)) for v in lane_occ if v > 0)
        lane_ent_pct = 100.0 * ent_l / math.log2(6.0)
    lane_moves_pm = int(mf.get("lane_moves", 0)) / float(mf_m) if int(mf.get("matches", 0)) > 0 else 0.0
    open_s = int(mf.get("open_lane_strikes", 0))
    clash_s = int(mf.get("unit_clash_strikes", 0))
    open_ratio = (100.0 * open_s / (open_s + clash_s)) if (open_s + clash_s) > 0 else 40.0

    mp_m = max(1, int(mp.get("matches", 0)))
    mp_sides = max(1, int(mp.get("sides", 0)))
    su_s = [int(x) for x in mp.get("sys_used_sides", [0] * 9)]
    su_c = [int(x) for x in mp.get("sys_total_cnt", [0] * 9)]
    msp = [int(x) for x in mp.get("match_sys_present", [0] * 9)]
    actives_pm = su_c[0] / float(mp_m) if int(mp.get("matches", 0)) > 0 else 0.0
    spells_pm = su_c[1] / float(mp_m) if int(mp.get("matches", 0)) > 0 else 0.0
    barriers_pm = su_c[2] / float(mp_m) if int(mp.get("matches", 0)) > 0 else 0.0
    leader_pct = (100.0 * su_s[3] / mp_sides) if int(mp.get("sides", 0)) > 0 else 0.0
    cov_pct = (100.0 * su_s[4] / mp_sides) if int(mp.get("sides", 0)) > 0 else 0.0
    env_pct = (100.0 * msp[5] / mp_m) if int(mp.get("matches", 0)) > 0 else 0.0
    env_flips_pm = int(mf.get("env_flips", 0)) / float(mf_m) if int(mf.get("matches", 0)) > 0 else 0.0
    disrupt_pm = su_c[7] / float(mp_m) if int(mp.get("matches", 0)) > 0 else 0.0
    passive_pm = int(mp.get("passive_triggers", 0)) / float(mp_m) if int(mp.get("matches", 0)) > 0 else 0.0
    lb_pm = int(mp.get("last_breaths", 0)) / float(mp_m) if int(mp.get("matches", 0)) > 0 else 0.0
    evasions_pm = int(mp.get("evasions", 0)) / float(mp_m) if int(mp.get("matches", 0)) > 0 else 0.0
    reflect_pm = int(mp.get("reflect_dmg", 0)) / float(mp_m) if int(mp.get("matches", 0)) > 0 else 0.0

    # Evolving 30 telemetry
    evo_m = int(evo.get("matches", 0))
    evo_present_pct = (100.0 * int(evo.get("matches_with_evo", 0)) / evo_m) if evo_m > 0 else 0.0
    evo_s2 = int(evo.get("s2_total", 0))
    evo_s3 = int(evo.get("s3_total", 0))
    evo_cards_seen = sum(1 for cid in range(1471, 1501) if int(store.card_stats.get(str(cid), {}).get("played", 0)) > 0)

    # Victory channels & tempo
    vc_m = max(1, int(vc.get("matches", 0)))
    fbc = [int(x) for x in vc.get("face_by_ch", [0] * 6)]
    kbc = [int(x) for x in vc.get("kill_by_ch", [0] * 6)]
    f_tot = max(1, sum(fbc))
    k_tot = max(1, sum(kbc))
    atk_kill_pct = (100.0 * kbc[0] / k_tot) if sum(kbc) > 0 else 0.0
    act_kill_pct = (100.0 * kbc[1] / k_tot) if sum(kbc) > 0 else 0.0
    spl_kill_pct = (100.0 * kbc[2] / k_tot) if sum(kbc) > 0 else 0.0
    dot_kill_pct = (100.0 * kbc[3] / k_tot) if sum(kbc) > 0 else 0.0
    non_atk_ko_pct = (100.0 * (k_tot - kbc[0]) / k_tot) if sum(kbc) > 0 else 0.0

    ch5 = [fbc[0], fbc[1], fbc[2], fbc[3] + fbc[4], fbc[5]]
    c5_tot = sum(ch5)
    vc_div_ent = 0.0
    if c5_tot > 0:
        ent_v = -sum((v / float(c5_tot)) * math.log2(v / float(c5_tot)) for v in ch5 if v > 0)
        vc_div_ent = min(100.0, 100.0 * ent_v / math.log2(4.0))

    aggro_pct = (100.0 * int(vc.get("aggro_wins", 0)) / vc_m) if int(vc.get("matches", 0)) > 0 else 0.0
    mid_pct = (100.0 * int(vc.get("midrange_wins", 0)) / vc_m) if int(vc.get("matches", 0)) > 0 else 0.0
    ctrl_pct = (100.0 * int(vc.get("control_wins", 0)) / vc_m) if int(vc.get("matches", 0)) > 0 else 0.0
    sd_pct = (100.0 * (int(vc.get("sudden_death_wins", 0)) + int(vc.get("covenant_limit_wins", 0))) / vc_m) if int(vc.get("matches", 0)) > 0 else 0.0

    # Pacing, Enjoyment & Anti-Frustration
    avg_turns = (int(ex.get("total_turns_sum", 0)) / float(total_matches)) if total_matches > 0 else 0.0
    enj_m = int(enj.get("matches", 0))
    if enj_m > 0:
        avg_exc = int(enj.get("exc_sum", 0)) / float(enj_m)
        comeback_pct = 100.0 * int(enj.get("comeback_100", 0)) / float(enj_m)
        blowout_pct = 100.0 * int(enj.get("blowout_325", 0)) / float(enj_m)
        swings_pm = int(enj.get("swings_sum", 0)) / float(enj_m)
    else:
        avg_exc = float(ex.get("avg_excitement", 0.0))
        comeback_pct = (100.0 * int(ex.get("comeback_wins", 0)) / total_matches) if total_matches > 0 else 0.0
        blowout_pct = 15.0
        swings_pm = (int(ex.get("total_lead_swings", 0)) / float(total_matches)) if total_matches > 0 else 0.0

    t6_m = int(mf.get("t6_lead_matches", 0))
    t6_conv = (100.0 * int(mf.get("t6_lead_converted", 0)) / t6_m) if t6_m > 0 else 60.0
    act_ut = int(mf.get("active_unit_turns", 0))
    lockout_pct = (100.0 * int(mf.get("lockout_unit_turns", 0)) / act_ut) if act_ut > 0 else 0.0

    # Fairness & Strategic Depth
    p1_dec = int(cf.get("p1_decisive", 0))
    if p1_dec > 0:
        p1_wr = 100.0 * int(cf.get("p1_wins", 0)) / float(p1_dec)
    elif int(ex.get("p1_games", 0)) > 0:
        p1_wr = 100.0 * int(ex.get("p1_wins", 0)) / float(int(ex.get("p1_games", 0)))
    else:
        p1_wr = 50.0

    si_t = int(si.get("turns_total", 0))
    avg_choices = (int(si.get("distinct_choices_sum", 0)) / float(si_t)) if si_t > 0 else 0.0
    forced_pass_pct = (100.0 * int(si.get("forced_pass_turns", 0)) / float(si_t)) if si_t > 0 else 0.0
    multi_act_pct = (100.0 * int(si.get("multi_action_turns", 0)) / float(si_t)) if si_t > 0 else 0.0

    # Card Utilization / Friction
    hc_chk = int(cu.get("hand_checks_cards", 0))
    unplayable_pct = (100.0 * int(cu.get("hand_unplayable_cards", 0)) / hc_chk) if hc_chk > 0 else 0.0
    gp_pt = int(gp.get("total_player_turns", 0))
    dead_turn_pct = (100.0 * int(gp.get("dead_turns", 0)) / gp_pt) if gp_pt > 0 else 0.0

    # Meta Diversity from Settled Decks (exact parity with meta_tab.py!)
    entropy_pct = 0.0
    avg_jaccard = 0.0
    top_staple_pct = 0.0
    active_deck_cards = 0
    if n_decks >= 4:
        card_slot_freq: Counter = Counter()
        card_deck_cnt: Counter = Counter()
        deck_sets: List[set] = []
        for cids in decks.values():
            card_slot_freq.update(cids)
            s = set(cids)
            deck_sets.append(s)
            for cid in s:
                card_deck_cnt[cid] += 1
        active_deck_cards = len(card_slot_freq)
        tot_slots = sum(card_slot_freq.values())
        if tot_slots > 0:
            ent_m = -sum((v / float(tot_slots)) * math.log2(v / float(tot_slots)) for v in card_slot_freq.values())
            max_ent = math.log2(min(db.num_cards, max(2, (DECK_SIZE // 2) * n_decks)))
            entropy_pct = min(100.0, 100.0 * ent_m / max(1e-6, max_ent))
        top_staple_pct = (100.0 * max(card_deck_cnt.values()) / n_decks) if card_deck_cnt else 0.0
        j_sum = 0.0
        j_cnt = 0
        for i in range(len(deck_sets)):
            for j in range(i + 1, len(deck_sets)):
                u = len(deck_sets[i] | deck_sets[j])
                if u > 0:
                    j_sum += 100.0 * len(deck_sets[i] & deck_sets[j]) / u
                    j_cnt += 1
        avg_jaccard = (j_sum / j_cnt) if j_cnt > 0 else 0.0

    cards_played_any = sum(1 for v in store.card_stats.values() if int(v.get("played", 0)) > 0)
    catalog_usage_pct = 100.0 * max(active_deck_cards, cards_played_any) / max(1, db.num_cards)

    trained_models = [r for r in store.roster.values() if int(r.get("matches", 0)) >= 10]
    comp_models = sum(
        1 for r in trained_models
        if (100.0 * (int(r.get("wins", 0)) + 0.5 * int(r.get("draws", 0))) / max(1, int(r.get("matches", 0)))) >= 40.0
    )
    comp_model_pct = (100.0 * comp_models / len(trained_models)) if trained_models else 0.0

    # AI / Balance Pipeline metrics (supports both nested `graduation_metrics` and flat keys)
    gm = (frozen_meta or {}).get("graduation_metrics", {}) or {}
    mf_rand = float((gm.get("vs_random") or {}).get("wr_pct", (frozen_meta or {}).get("vs_random_wr", 0.0)))
    mf_heur = float((gm.get("vs_heuristic") or {}).get("wr_pct", (frozen_meta or {}).get("vs_heuristic_wr", 0.0)))
    mf_1ply = float((gm.get("vs_oneply") or {}).get("wr_pct", (frozen_meta or {}).get("vs_1ply_wr", 0.0)))
    if 0.0 < mf_rand <= 1.0:
        mf_rand *= 100.0
    if 0.0 < mf_heur <= 1.0:
        mf_heur *= 100.0
    if 0.0 < mf_1ply <= 1.0:
        mf_1ply *= 100.0
    ladder_tiers = len((ladder_meta or {}).get("tiers", {})) if isinstance((ladder_meta or {}).get("tiers"), dict) else (
        len(ladder_meta.get("tiers", [])) if isinstance((ladder_meta or {}).get("tiers"), list) else 0
    )

    # ------------------------------------------------------------------
    # Compute ALL 10 Weighted Axes (0.0 – 10.0) from Live Telemetry
    # ------------------------------------------------------------------
    axes: List[Dict[str, Any]] = []

    def _add_axis(
        num: int,
        key: str,
        title: str,
        weight: int,
        mtype: str,
        category: str,
        our_val: float,
        potential_val: float,
        evidence: str,
        diag: str,
        upgrade: str,
    ) -> None:
        our_r = round(_clamp(our_val, 0.0, 10.0), 2)
        cdict = COMP_SCORES[key]
        all_vals = [our_r, cdict["hs"], cdict["mtg"], cdict["ygo"], cdict["lor"]]
        rank = 1 + sum(1 for x in all_vals[1:] if x > our_r)
        best_comp_k = max(cdict.keys(), key=lambda k: cdict[k])
        best_names = {"hs": "Hearthstone", "mtg": "MTG Arena", "ygo": "Yu-Gi-Oh!", "lor": "LoR"}
        axes.append({
            "num": num,
            "key": key,
            "title": title,
            "weight": weight,
            "mtype": mtype,
            "category": category,
            "our": our_r,
            "potential": round(_clamp(potential_val, our_r, 10.0), 1),
            "hs": cdict["hs"],
            "mtg": cdict["mtg"],
            "ygo": cdict["ygo"],
            "lor": cdict["lor"],
            "rank": rank,
            "best_comp": f"{best_names[best_comp_k]} ({cdict[best_comp_k]:.1f})",
            "evidence": evidence,
            "diag": diag,
            "upgrade": upgrade,
        })

    # 1. Resource Economy & Fairness (12%) — 100% Live
    if has_data and int(re_d.get("mana_avail", 0)) > 0:
        s_early = _band_score(early_eff_pct, 80.0, 96.0, 50.0, 100.0)
        s_eff = _band_score(eff_pct, 75.0, 92.0, 50.0, 99.0)
        s_curve = _clamp(10.0 - max(0.0, cost_wr_gap - 2.0) * 0.42, 3.0, 10.0)
        s_brick = _clamp(10.0 - max(0.0, brick_pct - 2.0) * 0.30, 3.5, 10.0)
        sc_econ = 0.30 * s_early + 0.25 * s_eff + 0.25 * s_curve + 0.20 * s_brick
        ev_econ = f"T1-T4={early_eff_pct:.1f}% | عام={eff_pct:.1f}% | C2={c2_wr:.1f}% vs C7={c7_wr:.1f}% | Brick={brick_pct:.1f}%"
        dg_econ = (
            f"اقتصاد أثير عبقري يمنع الجفاف ({early_eff_pct:.1f}% مبكراً)، لكن فجوة Cost 1-2 ({c1_wr:.0f}%/{c2_wr:.0f}%) تخصم ~{max(0.0, 10.0 - s_curve) * 0.25:.1f} نقطة!"
            if cost_wr_gap > 4.5
            else f"اقتصاد أثير ممتاز ومتوازن عبر كل التكاليف (فجوة {cost_wr_gap:.1f}% فقط واستغلال مبكر {early_eff_pct:.1f}%)."
        )
    else:
        sc_econ = 0.0
        ev_econ = "بانتظار بيانات مباريات"
        dg_econ = "تظهر الدرجة الحية فور تشغيل المباريات."
    _add_axis(
        1, "economy", "عبقرية نظام الموارد وعدالته", 12, "حي 100%", "balance", sc_econ, 9.7, ev_econ, dg_econ,
        "نظام التضحية الحرة + بئر الأثير يتفوق هيكلياً على أراضي MTG وفوضى Yu-Gi-Oh!. لرفع الدرجة فوق LoR (9.4)، قوِّ بطاقات تكلفة 1–2 مانا من تبويب (17. تسعير المهارات) حتى تضيق فجوة الفوز تحت 3%."
    )

    # 2. Board Geometry & Spatial Tactics (10%) — 100% Live
    if has_data and lane_tot > 0:
        s_ent = _clamp((lane_ent_pct - 75.0) / 22.0 * 10.0, 2.0, 10.0)
        s_mov = _clamp(lane_moves_pm / 2.2 * 10.0, 2.5, 10.0)
        s_open = _band_score(open_ratio, 25.0, 55.0, 8.0, 80.0)
        s_tact = _clamp((min(barriers_pm, 2.5) / 2.5 * 5.0) + (min(actives_pm, 12.0) / 12.0 * 5.0), 2.0, 10.0)
        sc_board = 0.30 * s_ent + 0.25 * s_mov + 0.20 * s_open + 0.25 * s_tact
        ev_board = f"توزيع 6 مسارات={lane_ent_pct:.1f}% | تحريك={lane_moves_pm:.2f}/مباراة | حواجز={barriers_pm:.1f} | مهارات={actives_pm:.1f}"
        dg_board = (
            f"نقطة تفوّق ساحقة على كل المنافسين! كل المسارات الـ 6 نشطة ({lane_ent_pct:.1f}%) مع {lane_moves_pm:.2f} تبديل مسار و{actives_pm:.1f} مهارة نشطة/مباراة."
            if sc_board >= 8.2 else f"هندسة المسارات قوية لكن تحتاج تفعيل أكبر للحواجز ({barriers_pm:.1f}) أو التحريك ({lane_moves_pm:.2f})."
        )
    else:
        sc_board = 0.0
        ev_board = "بانتظار بيانات مباريات"
        dg_board = "تظهر الدرجة الحية فور تشغيل المباريات."
    _add_axis(
        2, "board", "التكتيك المكاني وهندسة اللوحة (6 مسارات)", 10, "حي 100%", "strength", sc_board, 9.6, ev_board, dg_board,
        "هذا أحد أقوى أسلحتنا أمام Hearthstone (6.0) وMTG (5.5). حافظ عليه وأضف في Unity معاينة بصرية لمسارات الهجوم (Combat Preview) ليشعر اللاعب البشري بعمق المسارات فوراً."
    )

    # 3. Signature Original Mechanics Activation (12%) — Live + Design
    if has_data and int(mp.get("matches", 0)) > 0:
        s_cov = _clamp(cov_pct / 45.0 * 10.0, 2.0, 10.0)
        s_ldr = _clamp(leader_pct / 50.0 * 10.0, 2.0, 10.0)
        s_env = _clamp(env_pct / 38.0 * 10.0, 1.5, 10.0)
        s_act = _clamp(actives_pm / 10.0 * 10.0, 2.0, 10.0)
        if evo_m > 0:
            s_evo = _clamp((evo_present_pct / 25.0) * 6.0 + (evo_cards_seen / 24.0) * 4.0, 3.0, 10.0)
            evo_txt = f" | تطور={evo_present_pct:.0f}% (S2:{evo_s2},S3:{evo_s3})"
        else:
            s_evo = 7.5  # Newly integrated 30 evolving cards awaiting first full Gen telemetry
            evo_txt = " | المتطورة(30)=بانتظار إحصاء الجيل"
        # 2.0 base design originality credit + 8.0 pure live activation across all 5 signature pillars
        sc_sig = 2.0 + 0.80 * (0.28 * s_cov + 0.22 * s_ldr + 0.22 * s_env + 0.16 * s_act + 0.12 * s_evo)
        ev_sig = f"عهود={cov_pct:.0f}% | قادة={leader_pct:.0f}% | بيئات={env_pct:.1f}% ({env_flips_pm:.2f} قلب){evo_txt}"
        dg_sig = (
            f"العهود ({cov_pct:.0f}%) والقادة ({leader_pct:.0f}%) رائعون، لكن ندرة البيئات المشتركة ({env_pct:.1f}% فقط!) تخفض الدرجة حالياً."
            if env_pct < 25.0 else f"كل الميكانيكات التوقيعية الـ 5 نشطة ومتكاملة فعلياً على أرض الملعب!"
        )
    else:
        sc_sig = 0.0
        ev_sig = "بانتظار بيانات مباريات"
        dg_sig = "تظهر الدرجة الحية فور تشغيل المباريات."
    _add_axis(
        3, "signature", "أصالة وتفعيل الميكانيكات التوقيعية", 12, "حي + هيكلي", "balance", sc_sig, 9.5, ev_sig, dg_sig,
        "العهود (100) والقادة (60) والمتطورة (30) أفكار أصيلة بحق. أكبر قفزة فورية هنا هي تقوية البيئات المشتركة الـ 10 ليرتفع حضورها من ~11% إلى 35–45% من المباريات!"
    )

    # 4. Skill Expression vs RNG & Fairness (10%) — 100% Live
    if has_data:
        s_p1 = _clamp(10.0 - max(0.0, abs(p1_wr - 50.0) - 1.5) * 1.0, 2.0, 10.0)
        s_t6 = _band_score(t6_conv, 55.0, 68.0, 40.0, 86.0)
        s_ch = _clamp(avg_choices / 5.5 * 10.0, 3.0, 10.0) if si_t > 0 else 8.0
        s_fp = _clamp(10.0 - forced_pass_pct * 0.55, 2.5, 10.0) if si_t > 0 else 8.5
        s_bk = _clamp(10.0 - max(0.0, brick_wr_gap - 3.0) * 0.35, 3.5, 10.0)
        sc_skill = 0.32 * s_p1 + 0.22 * s_t6 + 0.18 * s_ch + 0.14 * s_fp + 0.14 * s_bk
        ev_skill = f"عدالة P1={p1_wr:.1f}% | حسم T6={t6_conv:.1f}% | خيارات/دور={avg_choices:.1f} | تمرير قسري={forced_pass_pct:.1f}%"
        dg_skill = (
            f"عمق قرار رائع ({avg_choices:.1f} خيار/دور، T6={t6_conv:.1f}%) لكن أفضلية اللاعب الأول (P1={p1_wr:.1f}%) مرتفعة وتحتاج ضبطاً!"
            if abs(p1_wr - 50.0) > 4.0
            else f"مهارة عالية جداً وعشوائية منخفضة! تقدم الدور 6 يُحسم {t6_conv:.1f}% فقط مع عدالة بداية ممتازة ({p1_wr:.1f}%)."
        )
    else:
        sc_skill = 0.0
        ev_skill = "بانتظار بيانات مباريات"
        dg_skill = "تظهر الدرجة الحية فور تشغيل المباريات."
    _add_axis(
        4, "skill", "توازن المهارة مقابل الحظ والعدالة", 10, "حي 100%", "strength", sc_skill, 9.5, ev_skill, dg_skill,
        "لعبتنا تتفوق بوضوح على Hearthstone (6.2) وYu-Gi-Oh! (7.0) وتقترب من LoR (9.0) في نقاء المهارة. راقب فقط عدالة اللاعب الأول (P1 WR) لتبقى دائماً بين 47% و53%."
    )

    # 5. Match Pacing, Drama & Anti-Frustration (10%) — 100% Live
    if has_data:
        s_cb = _band_score(comeback_pct, 18.0, 36.0, 5.0, 55.0)
        s_exc = _clamp((avg_exc - 35.0) / 40.0 * 10.0, 2.0, 10.0)
        s_trn = _band_score(avg_turns, 12.0, 21.0, 6.0, 32.0)
        s_lck = _clamp(10.0 - max(0.0, lockout_pct - 2.5) * 0.65, 2.0, 10.0)
        s_sd = _clamp(10.0 - max(0.0, sd_pct - 3.0) * 0.55, 2.5, 10.0)
        sc_pace = 0.28 * s_cb + 0.24 * s_exc + 0.20 * s_trn + 0.16 * s_lck + 0.12 * s_sd
        ev_pace = f"عودة={comeback_pct:.1f}% | إثارة={avg_exc:.1f} | متوسط={avg_turns:.1f} دور | شلل={lockout_pct:.1f}% | SD={sd_pct:.1f}%"
        dg_pace = (
            f"دراما استثنائية! نسبة عودة {comeback_pct:.1f}% وشلل شبه معدوم ({lockout_pct:.1f}%) ومتوسط {avg_turns:.1f} دوراً."
            if sc_pace >= 8.0 else f"الإيقاع أو الإثارة ({avg_exc:.1f}) يحتاجان تسريعاً أو تقليل الجولات الباردة."
        )
    else:
        sc_pace = 0.0
        ev_pace = "بانتظار بيانات مباريات"
        dg_pace = "تظهر الدرجة الحية فور تشغيل المباريات."
    _add_axis(
        5, "pacing", "إيقاع المباراة ودراما العودة (Comebacks)", 10, "حي 100%", "strength", sc_pace, 9.4, ev_pace, dg_pace,
        "إحدى أجمل نتائج محركنا (عودة 26%+ ضد سحق الأدوار الـ 3 في Yu-Gi-Oh!). تحسين إيقاع Aggro ورفع الإثارة فوق 70 سيرفعها للمركز #1 عالمياً."
    )

    # 6. Opponent-Turn Psychological Interaction (10%) — Structural + Live Reactive
    if has_data:
        # Honest structural cap: pure active-turn game (no Stack / Instants / Hand Traps) starts at 3.5,
        # plus up to +2.0 from live reactive mechanics (Last Breath, Reflect, Evasion, Disruption, Passives)
        react_credit = _clamp(
            (min(lb_pm, 3.0) / 3.0 * 0.55)
            + (min(disrupt_pm, 3.0) / 3.0 * 0.55)
            + (min(evasions_pm, 3.0) / 3.0 * 0.45)
            + (min(reflect_pm, 35.0) / 35.0 * 0.45),
            0.0, 2.0,
        )
        sc_opp = 3.5 + react_credit
        ev_opp = f"لا يوجد Stack يدوي [هيكلي] | ردود تلقائية/مباراة: LB={lb_pm:.1f} | تعطيل={disrupt_pm:.1f} | تفادي={evasions_pm:.1f}"
        dg_opp = "أضعف محور هيكلي أمام MTG (9.8) وLoR (9.5): قرار تصميمي لسرعة اللعب (مثل Hearthstone)، بلا خداع أو مقاطعة في دور الخصم."
    else:
        sc_opp = 4.5
        ev_opp = "هيكلي: دور كامل نظيف بلا Stack أو مقاطعات يدوية"
        dg_opp = "قرار تصميمي (مثل Hearthstone): يرفع سرعة اللعب لكنه يقلل الخداع النفسي في دور الخصم."
    _add_axis(
        6, "opponent_turn", "التفاعل النفسي في دور الخصم (Bluffing)", 10, "هيكلي + حي", "design", sc_opp, 7.6, ev_opp, dg_opp,
        "قرار تصميمي بيدك: (أ) إبقاء اللعب سريعاً ونقياً بلا مقاطعات كالشطرنج المفتوح، أو (ب) إضافة طبقة «أختام/فخاخ مسار مخفية تلقائية» مستقبلاً (لا توقف الزمن مثل Secrets في Hearthstone) لرفعها من ~4.8 إلى 7.5+."
    )

    # 7. Deckbuilding Freedom & Meta Diversity (10%) — 100% Live
    if n_decks >= 4:
        s_entm = _clamp((entropy_pct - 60.0) / 36.0 * 10.0, 2.0, 10.0)
        s_jac = _clamp(10.0 - max(0.0, avg_jaccard - 5.0) * 0.40, 2.0, 10.0)
        s_stp = _clamp(10.0 - max(0.0, top_staple_pct - 30.0) * 0.25, 2.0, 10.0)
        s_cat = _clamp(catalog_usage_pct / 85.0 * 10.0, 2.0, 10.0)  # Honestly flags unused catalog half!
        s_par = _clamp(comp_model_pct / 85.0 * 10.0, 2.0, 10.0) if trained_models else 7.5
        sc_meta = 0.25 * s_entm + 0.18 * s_jac + 0.15 * s_stp + 0.24 * s_cat + 0.18 * s_par
        ev_meta = f"إنتروبيا={entropy_pct:.1f}% | تشابه={avg_jaccard:.1f}% | نشط={active_deck_cards}/{db.num_cards} ({catalog_usage_pct:.0f}%) | نماذج>=40%={comp_model_pct:.0f}%"
        dg_meta = (
            f"إنتروبيا مذهلة ({entropy_pct:.1f}%) وتشابه شبه معدوم ({avg_jaccard:.1f}%)، لكن ~{max(0, db.num_cards - max(active_deck_cards, cards_played_any))} بطاقة لم تُستغل بعد."
            if catalog_usage_pct < 68.0 else f"تنوع ميتا عالمي ({entropy_pct:.1f}%) مع استغلال ممتاز للكتالوج ({catalog_usage_pct:.0f}%)."
        )
    else:
        sc_meta = 0.0
        ev_meta = f"ديكات مستقرة: {n_decks}/{max(1, len(ROSTER_40))} (يلزم 4+)"
        dg_meta = "بانتظار حفظ 4 ديكات على الأقل لحساب الإنتروبيا والتشابه."
    _add_axis(
        7, "meta", "حرية وتنوع بناء الديكات والميتا", 10, "حي 100%", "balance", sc_meta, 9.5, ev_meta, dg_meta,
        "الإنتروبيا ممتازة، لكن إحياء النصف المهجور من الكتالوج (رفع الاستغلال من ~55% إلى 75%+) وتقوية مكافآت التآزر (القائد/البيئة) لمنع Good-Stuff Soup سيرفع الدرجة فوق 9.3."
    )

    # 8. Win-Condition & Archetype Diversity (10%) — 100% Live
    if has_data and int(vc.get("matches", 0)) > 0:
        s_div = _clamp(vc_div_ent / 80.0 * 10.0, 1.5, 10.0)
        s_nko = _band_score(non_atk_ko_pct, 25.0, 52.0, 5.0, 75.0)
        s_spl_dot = _clamp((spl_kill_pct + dot_kill_pct) / 14.0 * 10.0, 1.0, 10.0)
        # Ideal tempo balance: Aggro 20-35%, Mid 35-55%, Control 15-30%
        s_tmp = (
            _band_score(aggro_pct, 20.0, 35.0, 5.0, 55.0)
            + _band_score(mid_pct, 35.0, 55.0, 15.0, 80.0)
            + _band_score(ctrl_pct, 15.0, 30.0, 3.0, 50.0)
        ) / 3.0
        sc_win = 0.25 * s_div + 0.30 * s_nko + 0.20 * s_spl_dot + 0.25 * s_tmp
        ev_win = f"قتل هجوم={atk_kill_pct:.1f}% | سحر={spl_kill_pct:.1f}% | DoT={dot_kill_pct:.1f}% | Aggro={aggro_pct:.0f}% / Mid={mid_pct:.0f}% / Ctrl={ctrl_pct:.0f}%"
        dg_win = (
            f"أكبر فجوة توازن حالية! الهجوم يبتلع {atk_kill_pct:.1f}% من الحسم (السحر {spl_kill_pct:.1f}% والـ DoT {dot_kill_pct:.1f}% فقط) والـ Aggro {aggro_pct:.0f}%."
            if atk_kill_pct > 75.0 else f"تنوع ممتاز في قنوات الحسم والأنماط القتالية (غير-الهجوم {non_atk_ko_pct:.1f}%)."
        )
    else:
        sc_win = 0.0
        ev_win = "بانتظار بيانات مباريات"
        dg_win = "تظهر الدرجة الحية فور تشغيل المباريات."
    _add_axis(
        8, "win_cons", "تعدد طرق الفوز وتوازن الأنماط", 10, "حي 100%", "balance", sc_win, 9.0, ev_win, dg_win,
        "أسهل نقطة ضعف للقفز بها +3.5 نقطة كاملة بالأرقام فقط! قوِّ تعاويذ الحرق المباشر (Spell Burn) وتأثيرات السم/الحرق (DoT) وبطاقات 1–2 مانا الهجومية ليرتفع الحسم غير الهجومي لـ 25%+ والـ Aggro لـ 22%+."
    )

    # 9. Onboarding & Day-1 Cognitive Load (10%) — Structural Catalog + Live Friction
    # Day-1 complexity penalty: 1,500 cards + 90 passives + 70 actives + 100 covenants + 60 leaders + 30 evo + 500 HP
    # (Without Starter Pool Funnel or Combat Preview UI, structural onboarding starts ~4.6)
    n_cards = db.num_cards
    cat_complexity = 4.6 if n_cards >= 1000 else (6.5 if n_cards >= 500 else 8.2)
    if has_data and (hc_chk > 0 or gp_pt > 0):
        s_play = _clamp(10.0 - unplayable_pct * 0.14, 3.0, 10.0) if hc_chk > 0 else 7.0
        s_dead = _clamp(10.0 - dead_turn_pct * 0.45, 3.0, 10.0) if gp_pt > 0 else 7.5
        sc_onb = 0.68 * cat_complexity + 0.18 * s_play + 0.14 * s_dead
        ev_onb = f"اليوم 1: {n_cards:,} بطاقة (90 باسيف+70 مهارة+100 عهد+30 تطور) | غير قابل للعب باليد={unplayable_pct:.1f}% | أدوار ميتة={dead_turn_pct:.1f}%"
    else:
        sc_onb = cat_complexity + 0.4
        ev_onb = f"اليوم 1: {n_cards:,} بطاقة + 500 HP + 6 مسارات + أثير تضحية (بلا بوابة Starter بعد)"
    dg_onb = "أخطر فجوة تجارية أمام Hearthstone (9.6)! العمق عظيم للمحترفين لكنه مُرهق للاعب الجديد ما لم نُضف Starter Pool + معاينة القتال."
    _add_axis(
        9, "onboarding", "سهولة الدخول ومنحنى التعلم (اليوم 1)", 10, "هيكلي + حي", "ux", sc_onb, 8.6, ev_onb, dg_onb,
        "لا تحذف العمق أبداً — غلّفه فقط! (1) بوابة دخول تبدأ بـ 250 بطاقة + 6 ديكات جاهزة وتفتح العهود والمتطورة تدريجياً، (2) إضافة «عين معاينة القتال» (Oracle's Eye) فوق المسارات الـ 6 قبل الضغط على EndTurn."
    )

    # 10. AI Quality & Scientific Balance Lab (6%) — 100% Live
    s_mf = 0.0
    if mf_1ply > 0:
        s_mf = _clamp((mf_rand / 100.0 * 2.5) + (mf_heur / 100.0 * 2.5) + (min(mf_1ply, 75.0) / 75.0 * 5.0), 4.0, 10.0)
    else:
        s_mf = 7.0
    s_lad = _clamp((min(ladder_tiers, 5) / 5.0) * 10.0, 4.0, 10.0) if ladder_tiers > 0 else 7.0
    _exp_m = max(1, len(ROSTER_40))
    s_lg = _clamp((len(trained_models) / float(_exp_m)) * 6.0 + (min(total_matches, 1500) / 1500.0) * 4.0, 2.0, 10.0)
    sc_ai = 0.45 * s_mf + 0.25 * s_lad + 0.30 * s_lg
    ev_ai = (
        f"Master: Rand={mf_rand:.1f}% Heur={mf_heur:.1f}% 1-Ply={mf_1ply:.1f}% | سلم={ladder_tiers} مستويات | دوري={len(trained_models)}/{_exp_m} ({total_matches:,} مباراة)"
        if mf_1ply > 0
        else f"دوري={len(trained_models)}/{_exp_m} ({total_matches:,} مباراة) | سلم={ladder_tiers} مستويات | 22 تبويب تحليل علمي"
    )
    dg_ai = "ميزة تنافسية ساحقة لا يملكها أي منافس! ذكاء قتالي حقيقي متدرج + توازن علمي قبل الإطلاق."
    _add_axis(
        10, "ai_lab", "جودة الـ AI الفردي وبنية التوازن العلمي", 6, "حي 100%", "strength", sc_ai, 9.8, ev_ai, dg_ai,
        "استغل هذه الميزة تسويقياً! قدّم طور فردي (PvE / Skirmish / 5-Tier Ladder) ضد ذكاء اصطناعي لا يغش في السحب كأحد أكبر نقاط بيع اللعبة."
    )

    # Weighted totals for all 5 games
    def _wsum(field: str) -> float:
        return round(sum(a[field] * a["weight"] for a in axes) / 100.0, 2)

    totals = {
        "ours": _wsum("our"),
        "potential": _wsum("potential"),
        "lor": _wsum("lor"),
        "mtg": _wsum("mtg"),
        "hs": _wsum("hs"),
        "ygo": _wsum("ygo"),
    }
    ordered_games = sorted(
        [("ours", totals["ours"]), ("lor", totals["lor"]), ("mtg", totals["mtg"]), ("hs", totals["hs"]), ("ygo", totals["ygo"])],
        key=lambda x: x[1],
        reverse=True,
    )
    our_rank = 1 + next(i for i, (k, _) in enumerate(ordered_games) if k == "ours")

    # Dynamic 16-Row Mechanical Comparison Matrix (Our Game column updated live!)
    matrix_16: List[Tuple[int, str, str, str, str, str, str]] = [
        (
            1, "نظام الموارد (Economy)",
            f"تضحية حرة بلا سقف (+1 أثير دائم) + 1 مانا أساسية | حي: T1-T4={early_eff_pct:.1f}%، عام={eff_pct:.1f}%",
            "مانا تلقائية (1←10)، بسيطة وخطية",
            "أراضي Lands داخل الديك (عميقة لكن عشوائية)",
            "لا مانا! كومبوهات 0-Mana سريعة جداً",
            "مانا (1←10) + 3 Spell Mana للتعاويذ",
        ),
        (
            2, "علاج السحب السيئ (Screw/Flood)",
            f"مزدوج: أي بطاقة=أثير + بئر الأثير (2م=سحب) | حي: Brick={brick_pct:.1f}%، سحب={aether_draws_ps:.1f}/لاعب",
            "بلا Screw لكن جفاف اليد المتأخر قاتل",
            "أكبر عيب تاريخي (~15-20% مباريات أراضي)",
            "Bricking شائع بدون بطاقة Starter",
            "Spell Mana + Mulligan يقللان المشكلة",
        ),
        (
            3, "هندسة اللوحة (Board Geometry)",
            f"6 مسارات (وسط/أجنحة) + 200 حاجز + تحريك | حي: توازن={lane_ent_pct:.0f}%، تحريك={lane_moves_pm:.2f}/مباراة",
            "7 خانات مسطحة (تموضع محدود)",
            "لوحة مفتوحة بلا خانات مكانية",
            "5 وحوش + 5 سحر/فخ + 2 Extra Zones",
            "6 خانات + ترتيب مهاجمين وحاجبين",
        ),
        (
            4, "نظام القتال (Combat Model)",
            f"قتال مسارات تلقائي عند EndTurn (مواجهة/مفتوح) | حي: مسار مفتوح={open_ratio:.0f}%",
            "هجوم حر يدوياً على أي وحش أو الوجه",
            "هجوم على اللاعب والمدافع يختار الحاجبين",
            "هجوم حر موجّه في Battle Phase (ATK/DEF)",
            "هجوم جماعي متزامن + حجب يدوي + تعاويذ",
        ),
        (
            5, "المهارات النشطة على اللوحة",
            f"70 مهارة نشطة بالمانا فوق اللوحة بأهداف دقيقة | حي: {actives_pm:.1f} مهارة/مباراة",
            "نادرة (Hero Power أو بطاقات Titan محددة)",
            "قوية جداً (Tap / Activated / Planeswalkers)",
            "كثيفة جداً بنصوص طويلة ومعقدة",
            "محدودة (الاعتماد الأكبر على التعاويذ)",
        ),
        (
            6, "الميكانيك التوقيعي الفريد",
            f"100 عهد مخاطرة ومكافأة ({cov_pct:.0f}%) + 60 قائد ({leader_pct:.0f}%) + 10 بيئات ({env_pct:.1f}%)",
            "Hero Powers + Discover + Secrets",
            "The Stack + Color Pie (5 ألوان) + Exile",
            "Extra Deck (Fusion/Synchro/XYZ/Link)",
            "تبادل المبادرة + Spell Mana + Champions",
        ),
        (
            7, "التطور داخل المباراة (Evolution)",
            f"30 وحشاً بـ 30 شرطاً (S1→S2→S3) + ترقية بيئات | حي: S2={evo_s2}، S3={evo_s3}، شوهد={evo_cards_seen}/30",
            "مؤقت حسب المواسم (Quests / Forge)",
            "بطاقات محددة (Transform / Class)",
            "تصعيد Extra Deck فوري (غالباً في دور 1)",
            "أبطال Champions (Lv1→Lv2 وأحياناً Lv3)",
        ),
        (
            8, "التفاعل النفسي في دور الخصم",
            f"بلا Stack يدوي [سرعة] | ردود تلقائية/مباراة: LB={lb_pm:.1f}، تعطيل={disrupt_pm:.1f}",
            "شبه معدوم يدوياً (Secrets تلقائية فقط)",
            "الأعلى عالمياً (Instants / Counterspell / Stack)",
            "عالي جداً (Hand Traps / Quick Effects)",
            "ممتاز ومتوازن (Fast/Burst + تناوب دور)",
        ),
        (
            9, "قواعد وحرية بناء الديك",
            f"40 بطاقة (2×)، بلا قفل كلاس/لون | حي: {n_decks}/42 ديكاً، نشط={active_deck_cards}/{db.num_cards}",
            "30 بطاقة (2×)، قفل صارم على كلاس واحد",
            "60 بطاقة (4×)، حرية ألوان بضريبة الأراضي",
            "40-60 بطاقة (3×) + 15 Extra (تآزر Archetype)",
            "40 بطاقة (3×)، قفل ذكي على منطقتين",
        ),
        (
            10, "نقاط الحياة وإيقاع المباراة",
            f"500 HP | حي: متوسط {avg_turns:.1f} دوراً (Aggro {aggro_pct:.0f}% / Mid {mid_pct:.0f}% / Ctrl {ctrl_pct:.0f}%)",
            "30 HP، متوسط 7-10 أدوار (سريعة وممتعة)",
            "20 HP، متوسط 5-9 أدوار (كل نقطة حاسمة)",
            "8,000 LP لكن تحسم غالباً في 2-4 أدوار!",
            "20 HP، متوسط 7-10 أدوار (إيقاع ممتاز)",
        ),
        (
            11, "دراما العودة ومنع الإحباط",
            f"حي: عودة={comeback_pct:.1f}% | حسم T6={t6_conv:.1f}% | شلل={lockout_pct:.1f}% | إثارة={avg_exc:.1f}",
            "جيدة لكن مع تقلبات RNG وDiscover",
            "عالية تكتيكياً لكن Land Screw محبط",
            "ضعيفة: Negate Board في T1 يمنع اللعب",
            "عالية جداً بفضل التعاويذ والحجب التكتيكي",
        ),
        (
            12, "تنوع الميتا الفعلي (Entropy)",
            f"حي: إنتروبيا={entropy_pct:.1f}% | تشابه={avg_jaccard:.1f}% | أعلى Staple={top_staple_pct:.0f}%",
            "متوسط (6-10 ديكات مهيمنة + تدوير)",
            "ممتاز بفضل تعدد الصيغ (Commander/Draft)",
            "متذبذب (2-4 ديكات Tier-1 حتى Banlist)",
            "ممتاز تاريخياً في بطولات PvP",
        ),
        (
            13, "تعدد طرق الفوز (Win Channels)",
            f"حي: هجوم={atk_kill_pct:.1f}% | مهارة={act_kill_pct:.1f}% | سحر={spl_kill_pct:.1f}% | DoT={dot_kill_pct:.1f}%",
            "متنوع (Aggro/Control/OTK/Fatigue)",
            "المرجع الذهبي (Combat/Burn/Mill/Poison/Alt)",
            "متعدد لكن Combo OTK يهيمن بشدة",
            "قوي (Combat/Burn/Elusive/Deep/Landmarks)",
        ),
        (
            14, "العبء الذهني لليوم الأول",
            f"{db.num_cards:,} بطاقة + 90 باسيف + 70 مهارة + 100 عهد (يحتاج Starter Funnel + Preview)",
            "~380 بطاقة إطلاق، نصوص قصيرة (ملك السهولة)",
            "ضخمة لكن Standard/Draft يعزلان الجديد",
            "+12,000 بطاقة بنصوص مجهرية (أصعب دخول)",
            "تحديات تعليمية لكل Keyword + Oracle's Eye",
        ),
        (
            15, "نقاء الحسابات (Integer Purity)",
            "صفر أرقام عشرية + سقف بوفات (+10/+15) | حتمية 100% ومختبرة بالـ Fuzz",
            "أرقام صغيرة جداً وسريعة القراءة بالعين",
            "أرقام صغيرة واضحة مع كومبوهات مفتوحة",
            "أرقام بالآلاف (2500/4000) صعبة ذهنياً",
            "أرقام صغيرة + عين التنبؤ Oracle's Eye",
        ),
        (
            16, "الـ AI الفردي ومختبر التوازن",
            f"Master V4 (1-Ply={mf_1ply:.0f}%) + سلم {ladder_tiers} مستويات + دوري 42 ديك + 20 تبويب",
            "بوتات بسيطة وتوازن بعد الإطلاق",
            "Sparky بدائي وتجارب بشرية قبل الإطلاق",
            "Solo AI متوسط وتوازن بـ Banlist لاحقاً",
            "PvE ممتع (Path of Champions) بـ AI قواعدي",
        ),
    ]

    weakest = sorted(axes, key=lambda a: a["our"])[:4]
    strongest = sorted(axes, key=lambda a: a["our"], reverse=True)[:3]

    return {
        "has_data": has_data,
        "total_matches": total_matches,
        "n_decks": n_decks,
        "axes": axes,
        "totals": totals,
        "our_rank": our_rank,
        "ordered_games": ordered_games,
        "matrix_16": matrix_16,
        "weakest": weakest,
        "strongest": strongest,
    }


class CompetitiveBenchmarkTab:
    """Tab #20 in Arena_Analytics.py: Live Competitive Benchmark vs Hearthstone, MTG, Yu-Gi-Oh! & LoR."""

    def __init__(
        self,
        parent: tk.Frame,
        db: CardDB,
        store: StatsStore,
        on_probe_complete: Optional[Callable[[], None]] = None,
    ) -> None:
        self.parent = parent
        self.db = db
        self.store = store
        self.on_probe_complete = on_probe_complete
        self._last_data: Dict[str, Any] = {}
        self._axis_by_num: Dict[int, Dict[str, Any]] = {}

        self.kpi_vars: Dict[str, tk.StringVar] = {}
        self.kpi_sub_vars: Dict[str, tk.StringVar] = {}
        self.kpi_val_labels: Dict[str, tk.Label] = {}
        self.detail_title_var = tk.StringVar(value=rtl("اضغط على أي محور في الجدول لعرض المعادلة الحية وخطة الترقية"))
        self.detail_body_var = tk.StringVar(value="")
        self.weak_summary_var = tk.StringVar(value=rtl("بانتظار تحديث النتائج..."))

        self._build_layout()

    def _build_layout(self) -> None:
        outer = tk.Frame(self.parent, bg=BG_DARK)
        outer.pack(fill="both", expand=True, padx=8, pady=(2, 6))

        self.scroll_canvas = tk.Canvas(outer, bg=BG_DARK, highlightthickness=0)
        vsb = ttk.Scrollbar(outer, orient="vertical", command=self.scroll_canvas.yview)
        self.scroll_canvas.configure(yscrollcommand=vsb.set)
        vsb.pack(side="left", fill="y")
        self.scroll_canvas.pack(side="right", fill="both", expand=True)

        self.inner = tk.Frame(self.scroll_canvas, bg=BG_DARK)
        self._inner_win = self.scroll_canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.inner.bind("<Configure>", lambda _e: self.scroll_canvas.configure(scrollregion=self.scroll_canvas.bbox("all")))
        self.scroll_canvas.bind("<Configure>", lambda e: self.scroll_canvas.itemconfigure(self._inner_win, width=max(500, e.width)))

        # 1. Header Banner + Refresh Button
        hdr = tk.Frame(self.inner, bg=BG_PANEL, highlightbackground=COL_GOLD, highlightthickness=1, padx=14, pady=9)
        hdr.pack(fill="x", pady=(2, 6))
        top_r = tk.Frame(hdr, bg=BG_PANEL)
        top_r.pack(fill="x")
        tk.Label(
            top_r,
            text=rtl("🏆 المقارنة التنافسية الحية: لعبتنا (Deck Game V4) مقابل أشهر 4 منافسين عالميين"),
            bg=BG_PANEL, fg=COL_GOLD, font=(FONT_UI, 12, "bold"), anchor="e", justify="right",
        ).pack(side="right")
        tk.Button(
            top_r, text=rtl("تحديث المقارنة الحية"), command=self.refresh,
            bg=COL_BLUE, fg="#FFFFFF", relief="flat", font=(FONT_UI, 9, "bold"), padx=12, pady=3, cursor="hand2",
        ).pack(side="left")
        tk.Label(
            hdr,
            text=rtl(
                "درجات لعبتنا (من 10) تُحسب تلقائياً وفورياً من نتائج المحاكاة الحقيقية (StatsStore + الـ 42 ديكاً + Master Fighter V4) "
                "وتُقارن أمام: Hearthstone  |  Magic: The Gathering (MTG)  |  Yu-Gi-Oh! Master Duel  |  Legends of Runeterra (LoR)."
            ),
            bg=BG_PANEL, fg=FG_MUTED, font=(FONT_UI, 8), anchor="e", justify="right",
        ).pack(fill="x", pady=(3, 0))

        # 2. Hero Scoreboard Canvas (5-Game Live Bar Ranking)
        hero = tk.Frame(self.inner, bg=BG_CARD, highlightbackground=BG_BORDER, highlightthickness=1, padx=12, pady=8)
        hero.pack(fill="x", pady=(0, 6))
        self.cv_hero = tk.Canvas(hero, bg=BG_CARD, height=136, highlightthickness=0)
        self.cv_hero.pack(fill="x")
        self.cv_hero.bind("<Configure>", lambda _e: self._draw_hero_chart())

        # 3. 6 Live KPI Cards
        kpi_row = tk.Frame(self.inner, bg=BG_DARK)
        kpi_row.pack(fill="x", pady=(0, 6))
        specs = [
            ("score", "درجتنا الحية (من 10)", COL_GOLD),
            ("rank", "ترتيبنا بين الـ 5", COL_CYAN),
            ("potential", "السقف بعد التوازن/UX", COL_GREEN),
            ("leads", "محاور نتفوق فيها (Top-2)", COL_GREEN),
            ("weak", "محاور ضعيفة (< 6.5)", COL_RED),
            ("sample", "العينة الحية المقاسة", COL_BLUE),
        ]
        for key, title, col in specs:
            card = tk.Frame(kpi_row, bg=BG_CARD, highlightbackground=BG_BORDER, highlightthickness=1, padx=10, pady=7)
            card.pack(side="right", fill="both", expand=True, padx=3)
            tk.Label(card, text=rtl(title), bg=BG_CARD, fg=FG_MUTED, font=(FONT_UI, 8, "bold"), anchor="e").pack(anchor="e")
            vv = tk.StringVar(value="--")
            sv = tk.StringVar(value="")
            lbl = tk.Label(card, textvariable=vv, bg=BG_CARD, fg=col, font=(FONT_UI, 13, "bold"), anchor="e")
            lbl.pack(anchor="e", pady=(2, 0))
            tk.Label(card, textvariable=sv, bg=BG_CARD, fg=FG_MUTED, font=(FONT_UI, 8), anchor="e").pack(anchor="e")
            self.kpi_vars[key] = vv
            self.kpi_sub_vars[key] = sv
            self.kpi_val_labels[key] = lbl

        # 4. Weakest Axes Action Spotlight Banner
        weak_box = tk.Frame(self.inner, bg="#23171B", highlightbackground=COL_RED, highlightthickness=1, padx=12, pady=8)
        weak_box.pack(fill="x", pady=(0, 8))
        tk.Label(
            weak_box,
            text=rtl("🎯 أضعف التقييمات الحية حالياً (أولويات الترقية لقفز التقييم فوق 8.8 / 10):"),
            bg="#23171B", fg="#FCA5A5", font=(FONT_UI, 9, "bold"), anchor="e", justify="right",
        ).pack(fill="x")
        self.weak_lbl = tk.Label(
            weak_box, textvariable=self.weak_summary_var, bg="#23171B", fg=FG_TEXT,
            font=(FONT_UI, 9), anchor="e", justify="right", wraplength=1260,
        )
        self.weak_lbl.pack(fill="x", pady=(3, 0))
        self.weak_lbl.bind("<Configure>", lambda e: self.weak_lbl.configure(wraplength=max(420, e.width - 24)))

        # 5. Table 1 — Live Weighted Scorecard (10 Axes x 5 Games)
        p_t1 = self._make_panel(
            self.inner,
            "بطاقة التقييم الموزونة الحية (10 محاور تصميمية — اضغط على أي سطر لعرض التشخيص وخطة الترقية)",
            COL_GOLD,
        )
        p_t1.pack(fill="x", pady=(0, 6))

        t1_cols = [
            ("ev", "الأرقام الحية من محركنا والتشخيص", 360),
            ("rank", "ترتيبنا", 72),
            ("lor", "LoR", 64),
            ("ygo", "Yu-Gi-Oh!", 74),
            ("mtg", "MTG", 64),
            ("hs", "Hearthstone", 86),
            ("our", "لعبتنا (حي) ⭐", 96),
            ("mtype", "القياس", 84),
            ("wt", "الوزن", 56),
            ("axis", "المحور التصميمي", 220),
            ("num", "#", 32),
        ]
        self.bench_tree = ttk.Treeview(p_t1, columns=tuple(c for c, _, _ in t1_cols), show="headings", height=11)
        for c, txt, w in t1_cols:
            self.bench_tree.heading(c, text=rtl(txt))
            self.bench_tree.column(c, width=w, anchor="e" if c in ("axis", "ev") else "center")
        self.bench_tree.tag_configure("lead", foreground="#4ADE80", background="#142620")
        self.bench_tree.tag_configure("mid", foreground="#FACC15", background="#242116")
        self.bench_tree.tag_configure("weak", foreground="#F87171", background="#29181B")
        self.bench_tree.tag_configure("total", foreground="#FDE047", background="#1F293D", font=(FONT_UI, 9, "bold"))
        self.bench_tree.pack(fill="x", padx=8, pady=(2, 6))
        self.bench_tree.bind("<<TreeviewSelect>>", self._on_select_axis)
        enable_treeview_sorting(self.bench_tree)

        # Interactive Axis Deep-Dive Box
        det_box = tk.Frame(p_t1, bg=BG_CARD, highlightbackground=COL_BLUE, highlightthickness=1, padx=12, pady=8)
        det_box.pack(fill="x", padx=8, pady=(0, 8))
        tk.Label(
            det_box, textvariable=self.detail_title_var, bg=BG_CARD, fg=COL_CYAN,
            font=(FONT_UI, 10, "bold"), anchor="e", justify="right",
        ).pack(fill="x")
        self.detail_lbl = tk.Label(
            det_box, textvariable=self.detail_body_var, bg=BG_CARD, fg=FG_TEXT,
            font=(FONT_UI, 9), anchor="e", justify="right", wraplength=1240,
        )
        self.detail_lbl.pack(fill="x", pady=(3, 0))
        self.detail_lbl.bind("<Configure>", lambda e: self.detail_lbl.configure(wraplength=max(420, e.width - 24)))

        # 6. Visual Gap Chart Canvas (Our Game vs Best Competitor on all 10 Axes)
        p_gap = self._make_panel(
            self.inner,
            "مقارنة الفجوة البصرية عبر الـ 10 محاور (شريطنا الحي مقابل أعلى منافس في كل محور)",
            COL_CYAN,
        )
        p_gap.pack(fill="x", pady=(0, 8))
        self.cv_gap = tk.Canvas(p_gap, bg=BG_PANEL, height=295, highlightthickness=0)
        self.cv_gap.pack(fill="both", expand=True, padx=8, pady=(2, 8))
        self.cv_gap.bind("<Configure>", lambda _e: self._draw_gap_chart())

        # 7. Table 2 — Full 16-Axis Mechanical Comparison Matrix (Live-Injected)
        p_t2 = self._make_panel(
            self.inner,
            "الجدول المقارن التفصيلي للأفكار والميكانيزم (16 محوراً × 5 ألعاب — عمود لعبتنا محدّث حياً من المحرك)",
            COL_PURPLE,
        )
        p_t2.pack(fill="x", pady=(0, 8))

        t2_wrap = tk.Frame(p_t2, bg=BG_PANEL)
        t2_wrap.pack(fill="x", padx=8, pady=(2, 8))
        t2_cols = [
            ("lor", "Legends of Runeterra", 210),
            ("ygo", "Yu-Gi-Oh! Master Duel", 210),
            ("mtg", "MTG Arena", 210),
            ("hs", "Hearthstone", 205),
            ("our", "لعبتنا (Deck Game V4 — حي)", 285),
            ("axis", "محور المقارنة", 175),
            ("num", "#", 32),
        ]
        self.matrix_tree = ttk.Treeview(t2_wrap, columns=tuple(c for c, _, _ in t2_cols), show="headings", height=16)
        for c, txt, w in t2_cols:
            self.matrix_tree.heading(c, text=rtl(txt))
            self.matrix_tree.column(c, width=w, anchor="e" if c != "num" else "center")
        hsb = ttk.Scrollbar(t2_wrap, orient="horizontal", command=self.matrix_tree.xview)
        self.matrix_tree.configure(xscrollcommand=hsb.set)
        self.matrix_tree._has_hsb = True
        self.matrix_tree._hsb_widget = hsb
        self.matrix_tree.tag_configure("even", foreground=FG_TEXT, background="#181F2C")
        self.matrix_tree.tag_configure("odd", foreground=FG_TEXT, background="#131924")
        hsb.pack(side="bottom", fill="x")
        self.matrix_tree.pack(fill="x")
        enable_treeview_sorting(self.matrix_tree)

    def _make_panel(self, parent: tk.Widget, title: str, accent: str) -> tk.Frame:
        f = tk.Frame(parent, bg=BG_PANEL, highlightbackground=BG_BORDER, highlightthickness=1)
        hdr = tk.Frame(f, bg=BG_PANEL, padx=10, pady=7)
        hdr.pack(fill="x")
        tk.Frame(hdr, bg=accent, width=4, height=15).pack(side="right", padx=(7, 0))
        tk.Label(hdr, text=rtl(title), bg=BG_PANEL, fg=FG_TEXT, font=(FONT_UI, 9, "bold"), anchor="e", justify="right").pack(side="right")
        return f

    def refresh(self) -> None:
        data = compute_live_benchmark(self.db, self.store)
        self._last_data = data
        self._axis_by_num = {a["num"]: a for a in data["axes"]}

        tot = data["totals"]
        axes = data["axes"]
        n_leads = sum(1 for a in axes if a["rank"] <= 2 and a["our"] > 0)
        n_weak = sum(1 for a in axes if a["our"] < 6.5)

        # KPI Cards
        self.kpi_vars["score"].set(f"{tot['ours']:.2f} / 10" if data["has_data"] else "--")
        gap_top = tot["lor"] - tot["ours"]
        self.kpi_sub_vars["score"].set(
            rtl(f"الفارق عن #1 (LoR): {gap_top:+.2f}" if gap_top > 0 else f"متصدر بـ +{abs(gap_top):.2f}!")
            if data["has_data"] else rtl("بانتظار بيانات")
        )
        sc_col = COL_GREEN if tot["ours"] >= 8.2 else (COL_GOLD if tot["ours"] >= 7.2 else COL_RED)
        self.kpi_val_labels["score"].config(fg=sc_col)

        self.kpi_vars["rank"].set(f"#{data['our_rank']} / 5" if data["has_data"] else "--")
        self.kpi_sub_vars["rank"].set(rtl("ميكانيكياً أمام العمالقة الأربعة"))

        self.kpi_vars["potential"].set(f"{tot['potential']:.2f} / 10")
        self.kpi_sub_vars["potential"].set(rtl(f"قفزة متاحة: +{max(0.0, tot['potential'] - tot['ours']):.2f} نقطة"))

        self.kpi_vars["leads"].set(f"{n_leads} / 10")
        self.kpi_sub_vars["leads"].set(rtl("محاور ضمن أفضل 2 عالمياً"))

        self.kpi_vars["weak"].set(f"{n_weak} / 10")
        self.kpi_sub_vars["weak"].set(rtl("محاور تحتاج معالجة (< 6.5)"))
        self.kpi_val_labels["weak"].config(fg=COL_GREEN if n_weak == 0 else (COL_GOLD if n_weak <= 2 else COL_RED))

        self.kpi_vars["sample"].set(f"{data['total_matches']:,}")
        self.kpi_sub_vars["sample"].set(rtl(f"مباراة حية | {data['n_decks']}/42 ديكاً"))

        # Weakest axes banner
        cat_badges = {
            "balance": "🔧 توازن أرقام",
            "ux": "🎨 تجربة/واجهة Unity",
            "design": "⚖️ قرار تصميمي",
            "strength": "✨ تحسين إضافي",
        }
        w_lines = []
        for idx, wa in enumerate(data["weakest"], 1):
            badge = cat_badges.get(wa["category"], "🔧 تحسين")
            w_lines.append(
                f"{idx}) {wa['title']}: {wa['our']:.2f}/10 ({badge} — إمكانية القفز لـ {wa['potential']:.1f}) ← {wa['diag']}"
            )
        self.weak_summary_var.set(rtl("\n".join(w_lines)))

        # Populate Table 1
        self.bench_tree.delete(*self.bench_tree.get_children())
        for a in axes:
            if a["our"] >= 8.0 or a["rank"] <= 2:
                tg = "lead"
            elif a["our"] >= 6.5:
                tg = "mid"
            else:
                tg = "weak"
            r_lbl = f"#{a['rank']} 🏆" if a["rank"] == 1 else f"#{a['rank']}"
            self.bench_tree.insert(
                "", "end",
                iid=f"ax_{a['num']}",
                values=(
                    rtl(a["evidence"]),
                    r_lbl,
                    f"{a['lor']:.1f}",
                    f"{a['ygo']:.1f}",
                    f"{a['mtg']:.1f}",
                    f"{a['hs']:.1f}",
                    f"{a['our']:.2f}" if (data["has_data"] or a["our"] > 0) else "--",
                    rtl(a["mtype"]),
                    f"{a['weight']}%",
                    rtl(a["title"]),
                    a["num"],
                ),
                tags=(tg,),
            )

        # Summary weighted row
        self.bench_tree.insert(
            "", "end",
            iid="ax_total",
            values=(
                rtl(f"الترتيب الحي: #{data['our_rank']} من 5 | السقف المتاح بعد التوازن وUX: {tot['potential']:.2f}/10"),
                f"#{data['our_rank']}",
                f"{tot['lor']:.2f}",
                f"{tot['ygo']:.2f}",
                f"{tot['mtg']:.2f}",
                f"{tot['hs']:.2f}",
                f"{tot['ours']:.2f}" if data["has_data"] else "--",
                rtl("موزون"),
                "100%",
                rtl("★ المتوسط الموزون النهائي (من 10)"),
                "★",
            ),
            tags=("total",),
        )

        # Select weakest axis by default in Deep-Dive Box
        if data["weakest"]:
            self._show_axis_detail(data["weakest"][0])

        # Populate Table 2 (16-row mechanical comparison)
        self.matrix_tree.delete(*self.matrix_tree.get_children())
        for idx, row in enumerate(data["matrix_16"]):
            num, ax_nm, s_our, s_hs, s_mtg, s_ygo, s_lor = row
            self.matrix_tree.insert(
                "", "end",
                values=(rtl(s_lor), rtl(s_ygo), rtl(s_mtg), rtl(s_hs), rtl(s_our), rtl(ax_nm), num),
                tags=("even" if idx % 2 == 0 else "odd",),
            )

        self._draw_hero_chart()
        self._draw_gap_chart()

    def _on_select_axis(self, _e: Any = None) -> None:
        sel = self.bench_tree.selection()
        if not sel:
            return
        iid = str(sel[0])
        if iid.startswith("ax_") and iid != "ax_total":
            try:
                num = int(iid.split("_")[1])
                a = self._axis_by_num.get(num)
                if a:
                    self._show_axis_detail(a)
            except Exception:
                pass

    def _show_axis_detail(self, a: Dict[str, Any]) -> None:
        cat_map = {
            "balance": "🔧 قابل للإصلاح بتوازن الأرقام",
            "ux": "🎨 قابل للإصلاح بالواجهة والتجربة (Unity UX)",
            "design": "⚖️ قرار تصميمي مقصود",
            "strength": "🏆 نقطة قوة حالية",
        }
        self.detail_title_var.set(
            rtl(
                f"محور #{a['num']}: {a['title']} — درجتنا الحية: {a['our']:.2f}/10 (ترتيب #{a['rank']}/5 | الأعلى: {a['best_comp']}) | {cat_map.get(a['category'], '')}"
            )
        )
        self.detail_body_var.set(
            rtl(
                f"• الأرقام الحية: {a['evidence']}\n"
                f"• التشخيص: {a['diag']}\n"
                f"• خطة الترقية إلى {a['potential']:.1f}/10: {a['upgrade']}"
            )
        )

    def _draw_hero_chart(self) -> None:
        cv = self.cv_hero
        cv.delete("all")
        w = max(600, cv.winfo_width())
        h = max(120, cv.winfo_height())
        if not self._last_data:
            return

        tot = self._last_data["totals"]
        items = [
            ("Legends of Runeterra (LoR)", tot["lor"], COL_CYAN, False),
            ("MTG Arena (Magic)", tot["mtg"], COL_PURPLE, False),
            ("لعبتنا — Deck Game V4 (الحي الآن ⭐)", tot["ours"], COL_GOLD, True),
            ("Hearthstone (Blizzard)", tot["hs"], COL_BLUE, False),
            ("Yu-Gi-Oh! Master Duel", tot["ygo"], COL_PINK, False),
        ]
        items.sort(key=lambda x: x[1], reverse=True)

        pad_r = 250
        pad_l = 85
        bar_w_max = max(180, w - pad_r - pad_l)
        row_h = (h - 16) / 5.0

        for idx, (label, val, col, is_ours) in enumerate(items):
            y0 = 8 + idx * row_h + 3
            y1 = 8 + (idx + 1) * row_h - 3
            yc = (y0 + y1) / 2.0

            # Track background
            cv.create_rectangle(pad_l, y0, pad_l + bar_w_max, y1, fill="#121722", outline=COL_GOLD if is_ours else "#242D3E", width=2 if is_ours else 1)

            # Potential ghost bar for our game
            if is_ours and tot["potential"] > val:
                px = pad_l + (bar_w_max * min(10.0, tot["potential"]) / 10.0)
                cv.create_rectangle(pad_l, y0 + 2, px, y1 - 2, fill="#2A3422", outline="#4ADE80", dash=(3, 2))
                cv.create_text(
                    px - 6, yc, text=f"سقف {tot['potential']:.1f}", fill="#86EFAC",
                    font=(FONT_UI, 8, "bold"), anchor="e",
                )

            # Actual score bar
            bx = pad_l + (bar_w_max * min(10.0, max(0.0, val)) / 10.0)
            cv.create_rectangle(pad_l, y0 + 2, max(pad_l + 4, bx), y1 - 2, fill=col, outline="")

            # Score on left
            cv.create_text(
                pad_l - 10, yc, text=f"{val:.2f} / 10", fill="#FFFFFF" if is_ours else FG_TEXT,
                font=(FONT_UI, 9, "bold"), anchor="e",
            )
            # Name + Rank on right
            cv.create_text(
                w - 10, yc, text=rtl(f"#{idx + 1}  {label}"), fill=COL_GOLD if is_ours else FG_TEXT,
                font=(FONT_UI, 9, "bold" if is_ours else "normal"), anchor="e",
            )

    def _draw_gap_chart(self) -> None:
        cv = self.cv_gap
        cv.delete("all")
        w = max(620, cv.winfo_width())
        h = max(270, cv.winfo_height())
        axes = self._last_data.get("axes", [])
        if not axes:
            return

        pad_r = 250
        pad_l = 120
        bar_w_max = max(180, w - pad_r - pad_l)
        top_y = 24
        row_h = (h - top_y - 10) / max(1, len(axes))

        # Legend
        cv.create_text(
            w - 12, 11,
            text=rtl("■ شريط لعبتنا الحي (أخضر ≥8 | أصفر 6.5-8 | أحمر <6.5)    |    ◆ خط عمودي أبيض = أعلى منافس عالمي في المحور"),
            fill=FG_MUTED, font=(FONT_UI, 8, "bold"), anchor="e",
        )

        # Grid lines at 5.0 and 8.0
        for mark, mcol in ((5.0, "#334155"), (8.0, "#1E4635")):
            gx = pad_l + bar_w_max * (mark / 10.0)
            cv.create_line(gx, top_y, gx, h - 8, fill=mcol, dash=(2, 3))

        for i, a in enumerate(axes):
            y0 = top_y + i * row_h + 3
            y1 = top_y + (i + 1) * row_h - 3
            yc = (y0 + y1) / 2.0
            our_v = a["our"]
            best_v = max(a["hs"], a["mtg"], a["ygo"], a["lor"])

            col = COL_GREEN if our_v >= 8.0 else (COL_GOLD if our_v >= 6.5 else COL_RED)
            cv.create_rectangle(pad_l, y0, pad_l + bar_w_max, y1, fill="#111622", outline="#20293A")
            bx = pad_l + bar_w_max * (our_v / 10.0)
            cv.create_rectangle(pad_l, y0 + 2, max(pad_l + 3, bx), y1 - 2, fill=col, outline="")

            # Best competitor marker
            mx = pad_l + bar_w_max * (best_v / 10.0)
            cv.create_line(mx, y0 - 1, mx, y1 + 1, fill="#FFFFFF", width=2)
            cv.create_oval(mx - 3, yc - 3, mx + 3, yc + 3, fill="#FFFFFF", outline=BG_DARK)

            # Left label: our vs best
            diff = our_v - best_v
            d_col = "#4ADE80" if diff >= 0 else ("#FACC15" if diff >= -1.5 else "#F87171")
            cv.create_text(
                pad_l - 8, yc, text=f"{our_v:.1f} ({diff:+.1f})", fill=d_col,
                font=(FONT_UI, 8, "bold"), anchor="e",
            )
            # Right axis title
            cv.create_text(
                w - 10, yc, text=rtl(f"{a['num']}. {a['title']}"), fill=FG_TEXT,
                font=(FONT_UI, 8, "bold" if our_v < 6.5 else "normal"), anchor="e",
            )
