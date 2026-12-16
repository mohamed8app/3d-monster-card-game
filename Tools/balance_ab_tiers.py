#!/usr/bin/env python3
r"""
Moves ALL 100 A/B stance cards (70 regular monsters + 30 barriers) exclusively into Tiers 4, 5, 6:
  - Regular A/B Monsters (7 per Element): T4=3, T5=2, T6=2 (0 in T1, T2, T3, T7) -> strictly A/B ONLY (0 passives, 0 extra actives)
  - A/B Barriers (3 per Element):         T4=1, T5=1, T6=1 (0 in T1, T2, T3, T7) -> strictly 1 passive + A/B ONLY
  - Combined A/B totals per Element:      T4=4 (1B), T5=3 (1B), T6=3 (1B), others 0 (Total = 10/element)

Method: Pure 1-to-1 full ability swap within the SAME Element (regular <-> regular, barrier <-> barrier).
Preserves 100% of Element-level invariants (Tiers, Mana, Roles, Skill/Passive combos, Tribes, Evolving).

Synchronizes:
  1. d:\deck game\Arena_Lab_V2\data\cards_v2_2270.json
  2. d:\deck game\UnityGame\Assets\Resources\cards_10000.json
  3. d:\deck game\UnityGame\Assets\Resources\Data\cards_ar.json
"""
import copy
import json
import os
from collections import Counter

ROOT = r"d:\deck game"
V2_PATH = os.path.join(ROOT, "Arena_Lab_V2", "data", "cards_v2_2270.json")
C10_PATH = os.path.join(ROOT, "UnityGame", "Assets", "Resources", "cards_10000.json")
AR_PATH = os.path.join(ROOT, "UnityGame", "Assets", "Resources", "Data", "cards_ar.json")

ELEMENTS_ORDER = ["Fire", "Water", "Earth", "Air", "Electric", "Ice", "Nature", "Light", "Dark", "Desert"]

TARGET_AB_MON_BY_TIER = {1: 0, 2: 0, 3: 0, 4: 3, 5: 2, 6: 2, 7: 0}
TARGET_AB_BAR_BY_TIER = {1: 0, 2: 0, 3: 0, 4: 1, 5: 1, 6: 1, 7: 0}


def has_stance(card_v2: dict) -> bool:
    return any("stance" in str(a.get("kind", "")).lower() for a in card_v2.get("actives", []))


def swap_abilities(c1_v2: dict, c2_v2: dict, c10_by_id: dict, ar_by_id: dict) -> None:
    # 1. Swap v2 abilities
    for key in ("passives", "actives", "p_cnt", "a_cnt"):
        c1_v2[key], c2_v2[key] = copy.deepcopy(c2_v2[key]), copy.deepcopy(c1_v2[key])

    # 2. Swap cards_10000 ability fields + v2_ops_json passives/actives
    c1_10 = c10_by_id[c1_v2["id"]]
    c2_10 = c10_by_id[c2_v2["id"]]
    for key in ("passives", "active_skills", "passives_text", "active_skill", "description"):
        if key in c1_10 and key in c2_10:
            c1_10[key], c2_10[key] = copy.deepcopy(c2_10[key]), copy.deepcopy(c1_10[key])

    v1_ops = json.loads(c1_10.get("v2_ops_json", "{}"))
    v2_ops = json.loads(c2_10.get("v2_ops_json", "{}"))
    v1_ops["passives"], v2_ops["passives"] = copy.deepcopy(c1_v2["passives"]), copy.deepcopy(c2_v2["passives"])
    v1_ops["actives"], v2_ops["actives"] = copy.deepcopy(c1_v2["actives"]), copy.deepcopy(c2_v2["actives"])
    c1_10["v2_ops_json"] = json.dumps(v1_ops, ensure_ascii=False)
    c2_10["v2_ops_json"] = json.dumps(v2_ops, ensure_ascii=False)

    # 3. Swap cards_ar desc
    ar1 = ar_by_id[c1_v2["id"]]
    ar2 = ar_by_id[c2_v2["id"]]
    ar1["desc"], ar2["desc"] = ar2["desc"], ar1["desc"]


def balance_group(cards_group: list[dict], target_by_tier: dict[int, int], c10_by_id: dict, ar_by_id: dict, label: str) -> int:
    swaps = 0
    while True:
        ab_by_tier = Counter(int(c["tier"]) for c in cards_group if has_stance(c))
        surplus_tiers = [t for t in range(1, 8) if ab_by_tier[t] > target_by_tier[t]]
        deficit_tiers = [t for t in range(1, 8) if ab_by_tier[t] < target_by_tier[t]]
        if not surplus_tiers and not deficit_tiers:
            break

        s_tier = surplus_tiers[0]
        d_tier = deficit_tiers[0]

        s_cands = [c for c in cards_group if int(c["tier"]) == s_tier and has_stance(c)]
        d_cands = [c for c in cards_group if int(c["tier"]) == d_tier and not has_stance(c)]
        # Prefer simplest non-A/B partner in d_tier (e.g., fewer passives/actives)
        d_cands.sort(key=lambda c: (len(c.get("passives", [])) + len(c.get("actives", [])), c["id"]))
        assert s_cands and d_cands, f"Cannot swap {label}: {s_tier} -> {d_tier}"

        swap_abilities(s_cands[0], d_cands[0], c10_by_id, ar_by_id)
        swaps += 1
    return swaps


def main() -> None:
    with open(V2_PATH, "r", encoding="utf-8") as f:
        v2_data = json.load(f)
    with open(C10_PATH, "r", encoding="utf-8") as f:
        c10_data = json.load(f)
    with open(AR_PATH, "r", encoding="utf-8") as f:
        ar_data = json.load(f)

    c10_by_id = {c["id"]: c for c in c10_data["cards"]}
    ar_by_id = {c["id"]: c for c in ar_data["cards"]}

    mon_swaps = 0
    bar_swaps = 0
    for elem in ELEMENTS_ORDER:
        mons = [
            c for c in v2_data["cards"]
            if c.get("type") == "monster" and not c.get("is_barrier") and c["id"] <= 1470 and c["element_name"] == elem
        ]
        bars = [
            c for c in v2_data["cards"]
            if c.get("type") == "monster" and c.get("is_barrier") and c["id"] <= 1470 and c["element_name"] == elem
        ]
        mon_swaps += balance_group(mons, TARGET_AB_MON_BY_TIER, c10_by_id, ar_by_id, f"{elem} mons")
        bar_swaps += balance_group(bars, TARGET_AB_BAR_BY_TIER, c10_by_id, ar_by_id, f"{elem} bars")

    with open(V2_PATH, "w", encoding="utf-8") as f:
        json.dump(v2_data, f, ensure_ascii=False, indent=2)
    with open(C10_PATH, "w", encoding="utf-8") as f:
        json.dump(c10_data, f, ensure_ascii=False, indent=2)
    with open(AR_PATH, "w", encoding="utf-8") as f:
        json.dump(ar_data, f, ensure_ascii=False, indent=2)

    print(f"DONE: mon_swaps={mon_swaps}, bar_swaps={bar_swaps} across all 10 Elements (T4/T5/T6 only).")


if __name__ == "__main__":
    main()
