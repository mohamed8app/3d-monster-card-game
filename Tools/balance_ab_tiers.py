#!/usr/bin/env python3
r"""
Balances the 70 regular A/B stance monsters so every Element has exactly:
  T1=1, T2=1, T3=1, T4=1, T5=1, T6=1, T7=1 (7 regular monsters)
while keeping the 30 A/B Barriers untouched (T1=1, T2=1, T5=1 -> totals 2,2,1,1,2,1,1 = 10/element).

Method: Pure 1-to-1 ability swap between a surplus-tier A/B monster and a deficit-tier
non-A/B monster in the SAME Element (preferring a 0P+2A partner, falling back to any non-A/B).
Because both cards are in the same Element and swap their complete (passives, actives, p_cnt, a_cnt,
English texts, Arabic desc), EVERY Element-level invariant (Tiers, Roles, Skill/Passive combos,
Tribes, Barriers, Evolving) remains 100% preserved!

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
TARGET_AB_MON_BY_TIER = {t: 1 for t in range(1, 8)}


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


def main() -> None:
    with open(V2_PATH, "r", encoding="utf-8") as f:
        v2_data = json.load(f)
    with open(C10_PATH, "r", encoding="utf-8") as f:
        c10_data = json.load(f)
    with open(AR_PATH, "r", encoding="utf-8") as f:
        ar_data = json.load(f)

    c10_by_id = {c["id"]: c for c in c10_data["cards"]}
    ar_by_id = {c["id"]: c for c in ar_data["cards"]}

    swaps = 0
    for elem in ELEMENTS_ORDER:
        mons = [
            c for c in v2_data["cards"]
            if c.get("type") == "monster" and not c.get("is_barrier") and c["id"] <= 1470 and c["element_name"] == elem
        ]

        while True:
            ab_by_tier = Counter(int(c["tier"]) for c in mons if has_stance(c))
            surplus_tiers = [t for t in range(1, 8) if ab_by_tier[t] > TARGET_AB_MON_BY_TIER[t]]
            deficit_tiers = [t for t in range(1, 8) if ab_by_tier[t] < TARGET_AB_MON_BY_TIER[t]]
            if not surplus_tiers and not deficit_tiers:
                break

            s_tier = surplus_tiers[0]
            d_tier = deficit_tiers[0]

            s_cands = [c for c in mons if int(c["tier"]) == s_tier and has_stance(c)]
            d_cands = [c for c in mons if int(c["tier"]) == d_tier and not has_stance(c)]
            # Prefer a 0P+2A partner in d_tier so even tier-level skill density stays extra smooth
            d_cands.sort(key=lambda c: (0 if (c["p_cnt"], c["a_cnt"]) == (0, 2) else 1, c["id"]))
            assert s_cands and d_cands, f"Cannot swap in {elem}: {s_tier} -> {d_tier}"

            swap_abilities(s_cands[0], d_cands[0], c10_by_id, ar_by_id)
            swaps += 1

    with open(V2_PATH, "w", encoding="utf-8") as f:
        json.dump(v2_data, f, ensure_ascii=False, indent=2)
    with open(C10_PATH, "w", encoding="utf-8") as f:
        json.dump(c10_data, f, ensure_ascii=False, indent=2)
    with open(AR_PATH, "w", encoding="utf-8") as f:
        json.dump(ar_data, f, ensure_ascii=False, indent=2)

    print(f"DONE: Performed {swaps} clean ability swaps across all 10 Elements.")


if __name__ == "__main__":
    main()
