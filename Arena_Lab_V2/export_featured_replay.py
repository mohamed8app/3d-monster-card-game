# -*- coding: utf-8 -*-
"""
Arena Lab V3 — Featured AI Coach Replay Matchup Exporter
(`export_featured_replay.py`).

Scans all 42 settled decks in `saved_models_v3_decks/`, analyzes each deck's card
composition (win rate, spells, active-skill monsters, leaders, covenants), and exports
5 curated, high-drama MasterFighter V3 matchups into:
  - `UnityGame/Assets/StreamingAssets/Replays/featured_matches.json`
  - `Arena_Lab_V2/Replays/featured_matches.json`
  - (and if built) `Game_Windows_Exe/MonsterCardGame_Data/StreamingAssets/Replays/featured_matches.json`

Unity's AI Coach Replay Mode loads these presets automatically under the `⭐ FEATURED` button
so you can watch MasterFighter V3 vs MasterFighter V3 step-by-step with both hands open!
"""

from __future__ import annotations

import glob
import json
import os
import sys
import time
from typing import Any, Dict, List

ROOT_DIR = os.path.abspath(os.path.dirname(__file__))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from engine.card_model import get_card_db


def _pretty_name(model_id: str) -> str:
    parts = model_id.split("_")
    if len(parts) >= 2 and parts[0] in ("style", "env", "tribe", "free"):
        cat = {"style": "Style", "env": "Elem", "tribe": "Tribe", "free": "Free"}[parts[0]]
        rest = " ".join(p.capitalize() for p in parts[1:])
        return f"[{cat}] {rest}"
    return " ".join(p.capitalize() for p in parts)


def load_settled_decks(db) -> Dict[str, Dict[str, Any]]:
    decks: Dict[str, Dict[str, Any]] = {}
    pattern = os.path.join(ROOT_DIR, "saved_models_v3_decks", "*", "settled_deck.json")
    for path in sorted(glob.glob(pattern)):
        try:
            d = json.load(open(path, "r", encoding="utf-8"))
            mid = str(d.get("model_id") or os.path.basename(os.path.dirname(path)))
            cards = [int(x) for x in (d.get("cards") or [])]
            if len(cards) < 20:
                continue
            wr = float((d.get("metrics") or {}).get("mean_wr_pct", 50.0))
            n_spells = sum(1 for cid in cards if db.get(cid) and db.get(cid).type == "spell")
            n_skills = sum(len(db.get(cid).actives or []) for cid in cards if db.get(cid) and db.get(cid).type == "monster")
            n_barriers = sum(1 for cid in cards if db.get(cid) and db.get(cid).is_barrier)
            decks[mid] = {
                "model_id": mid,
                "name": _pretty_name(mid),
                "cards": cards,
                "wr": wr,
                "spells": n_spells,
                "skills": n_skills,
                "barriers": n_barriers,
            }
        except Exception:
            continue
    return decks


def build_featured_matches(decks: Dict[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
    if len(decks) < 2:
        return []

    by_wr = sorted(decks.values(), key=lambda x: x["wr"], reverse=True)
    by_skills = sorted(decks.values(), key=lambda x: (x["skills"], x["wr"]), reverse=True)
    by_spells = sorted(decks.values(), key=lambda x: (x["spells"], x["wr"]), reverse=True)

    def _pick(preferred: List[str], fallback_list: List[Dict[str, Any]], exclude_id: str = "") -> Dict[str, Any]:
        for pid in preferred:
            if pid in decks and pid != exclude_id:
                return decks[pid]
        for item in fallback_list:
            if item["model_id"] != exclude_id:
                return item
        return fallback_list[0]

    matches: List[Dict[str, Any]] = []

    # 1. Apex Heavyweight Clash (Top 2 WR Settled Decks)
    a1 = by_wr[0]
    b1 = by_wr[1]
    matches.append({
        "title": "Apex Heavyweight Clash",
        "subtitle": f"Top Settled Decks ({a1['wr']:.0f}% vs {b1['wr']:.0f}% WR)",
        "deck_a_name": a1["name"],
        "deck_b_name": b1["name"],
        "deck_a_ids": a1["cards"],
        "deck_b_ids": b1["cards"],
        "seed": 20261205,
        "python_turns": 0,
        "python_skills": a1["skills"] + b1["skills"],
        "python_winner": "Live Unity V3",
    })

    # 2. Spellweaver vs Pyro (Tests Spell play & Burn Tempo!)
    a2 = _pick(["style_spellweaver", "style_arcane", "style_control"], by_spells)
    b2 = _pick(["style_pyro", "env_fire", "blitz_42"], by_wr, exclude_id=a2["model_id"])
    matches.append({
        "title": "Spell Mastery vs Pyro Aggro",
        "subtitle": f"{a2['spells']} Spells vs High-Pressure Pyro",
        "deck_a_name": a2["name"],
        "deck_b_name": b2["name"],
        "deck_a_ids": a2["cards"],
        "deck_b_ids": b2["cards"],
        "seed": 20261211,
        "python_turns": 0,
        "python_skills": a2["skills"] + b2["skills"],
        "python_winner": "Live Unity V3",
    })

    # 3. Active-Skill Masterclass (Highest Active-Skill Monster Density!)
    a3 = by_skills[0]
    b3 = _pick([], by_skills, exclude_id=a3["model_id"])
    matches.append({
        "title": "Active-Skill Masterclass",
        "subtitle": f"{a3['skills']} vs {b3['skills']} Active Skills Loaded",
        "deck_a_name": a3["name"],
        "deck_b_name": b3["name"],
        "deck_a_ids": a3["cards"],
        "deck_b_ids": b3["cards"],
        "seed": 20261219,
        "python_turns": 0,
        "python_skills": a3["skills"] + b3["skills"],
        "python_winner": "Live Unity V3",
    })

    # 4. Elemental Arena War (Fire vs Ice/Water)
    a4 = _pick(["env_fire", "style_pyro"], by_wr)
    b4 = _pick(["env_ice", "env_water", "style_cryo"], by_wr, exclude_id=a4["model_id"])
    matches.append({
        "title": "Elemental Arena War",
        "subtitle": "Fire vs Frost/Tide Environment Duel",
        "deck_a_name": a4["name"],
        "deck_b_name": b4["name"],
        "deck_a_ids": a4["cards"],
        "deck_b_ids": b4["cards"],
        "seed": 20261227,
        "python_turns": 0,
        "python_skills": a4["skills"] + b4["skills"],
        "python_winner": "Live Unity V3",
    })

    # 5. Blitz Rush vs Fortress Defense
    a5 = _pick(["blitz_42", "style_aggro", "style_assassin"], by_wr)
    b5 = _pick(["style_fortress", "style_guardian", "env_earth"], sorted(decks.values(), key=lambda x: (x["barriers"], x["wr"]), reverse=True), exclude_id=a5["model_id"])
    matches.append({
        "title": "Blitz Rush vs Fortress Wall",
        "subtitle": "Early Tempo Test vs Late-Game Control",
        "deck_a_name": a5["name"],
        "deck_b_name": b5["name"],
        "deck_a_ids": a5["cards"],
        "deck_b_ids": b5["cards"],
        "seed": 20261233,
        "python_turns": 0,
        "python_skills": a5["skills"] + b5["skills"],
        "python_winner": "Live Unity V3",
    })

    return matches


def main() -> None:
    db = get_card_db()
    decks = load_settled_decks(db)
    matches = build_featured_matches(decks)
    payload = {
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "model_tier": "master_fighter_v3",
        "matches": matches,
    }

    project_root = os.path.abspath(os.path.join(ROOT_DIR, ".."))
    targets = [
        os.path.join(project_root, "UnityGame", "Assets", "StreamingAssets", "Replays", "featured_matches.json"),
        os.path.join(ROOT_DIR, "Replays", "featured_matches.json"),
    ]
    exe_sa = os.path.join(project_root, "Builds", "Game_Windows_Exe", "MonsterCardGame_Data", "StreamingAssets")
    if os.path.isdir(exe_sa):
        targets.append(os.path.join(exe_sa, "Replays", "featured_matches.json"))

    for out_path in targets:
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2, ensure_ascii=False)
        print(f"[OK] Exported {len(matches)} featured AI Coach Replay matchups -> {out_path}")

    for i, m in enumerate(matches, 1):
        print(f"  #{i}: {m['title']} | {m['deck_a_name']} vs {m['deck_b_name']} ({m['subtitle']})")


if __name__ == "__main__":
    main()
