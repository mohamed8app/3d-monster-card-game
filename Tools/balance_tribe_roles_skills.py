#!/usr/bin/env python3
r"""
Balances BOTH Roles (22/20/12/13/13) AND Skill/Passive combos (0/20/9/9/10/15/9/5/3)
across ALL 10 Tribes simultaneously while preserving 100% of ALL Element invariants!

Method:
  - Pure same-element swaps (and for A/B cards, strictly same-element AND same-tier swaps!).
  - Because every swap happens inside the SAME Element:
      * Element Roles stay 100% identical (22/20/12/13/13).
      * Element Skill/Passive combos stay 100% identical (0/20/9/9/10/15/9/5/3).
      * Element & Tribe Tiers stay 100% identical (13/18/18/13/9/5/4).
      * A/B Tiers (T4=3, T5=2, T6=2), A/B Only (7/7), Barriers (150), Evolving (80) stay 100% identical!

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
TRIBES_ORDER = ["Beasts", "Insects", "Warriors", "Giants", "Mages", "Demons", "Abyssals", "Undead", "Hybrids", "Celestials"]

TARGET_ROLES = {"Attacker": 22, "Defender": 20, "Assassin": 12, "Support": 13, "Disruptor": 13}
TARGET_SKILLS = {
    (0, 0): 0, (1, 0): 20, (0, 1): 9, (2, 0): 9, (0, 2): 10,
    (1, 1): 15, (2, 1): 9, (1, 2): 5, (2, 2): 3,
}


def has_stance(card_v2: dict) -> bool:
    return any("stance" in str(a.get("kind", "")).lower() for a in card_v2.get("actives", []))


def swap_roles(c1_v2: dict, c2_v2: dict, c10_by_id: dict) -> None:
    c1_v2["role"], c2_v2["role"] = c2_v2["role"], c1_v2["role"]
    c1_v2["role_name"], c2_v2["role_name"] = c2_v2["role_name"], c1_v2["role_name"]
    c1_10 = c10_by_id[c1_v2["id"]]
    c2_10 = c10_by_id[c2_v2["id"]]
    c1_10["role"], c2_10["role"] = c2_10["role"], c1_10["role"]


def swap_abilities(c1_v2: dict, c2_v2: dict, c10_by_id: dict, ar_by_id: dict) -> None:
    for key in ("passives", "actives", "p_cnt", "a_cnt"):
        c1_v2[key], c2_v2[key] = copy.deepcopy(c2_v2[key]), copy.deepcopy(c1_v2[key])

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

    ar1 = ar_by_id[c1_v2["id"]]
    ar2 = ar_by_id[c2_v2["id"]]
    ar1["desc"], ar2["desc"] = ar2["desc"], ar1["desc"]


def can_swap_abilities(c1: dict, c2: dict) -> bool:
    if c1["element_name"] != c2["element_name"]:
        return False
    # If either card is an A/B stance card, they MUST have the same Tier so A/B stays in T4/T5/T6!
    if (has_stance(c1) or has_stance(c2)) and int(c1["tier"]) != int(c2["tier"]):
        return False
    return True


def main() -> None:
    with open(V2_PATH, "r", encoding="utf-8") as f:
        v2_data = json.load(f)
    with open(C10_PATH, "r", encoding="utf-8") as f:
        c10_data = json.load(f)
    with open(AR_PATH, "r", encoding="utf-8") as f:
        ar_data = json.load(f)

    c10_by_id = {c["id"]: c for c in c10_data["cards"]}
    ar_by_id = {c["id"]: c for c in ar_data["cards"]}

    mons = [
        c for c in v2_data["cards"]
        if c.get("type") == "monster" and not c.get("is_barrier") and not c.get("is_evolving") and c["id"] <= 1470
    ]
    assert len(mons) == 800

    # --- PART 1: Balance Roles across all 10 Tribes via same-element swaps ---
    def role_err() -> int:
        tot = 0
        for tr in TRIBES_ORDER:
            cnt = Counter(c["role_name"] for c in mons if c["tribe_name"] == tr)
            tot += sum(abs(cnt[rk] - tv) for rk, tv in TARGET_ROLES.items())
        return tot

    role_swaps = 0
    for _ in range(500):
        cur_err = role_err()
        if cur_err == 0:
            break
        # Find best same-element swap that strictly decreases role_err
        best = None
        best_gain = 0
        by_tr_role = {tr: Counter(c["role_name"] for c in mons if c["tribe_name"] == tr) for tr in TRIBES_ORDER}
        for elem in ELEMENTS_ORDER:
            em = [c for c in mons if c["element_name"] == elem]
            for i in range(len(em)):
                c1 = em[i]
                t1, r1 = c1["tribe_name"], c1["role_name"]
                for j in range(i + 1, len(em)):
                    c2 = em[j]
                    t2, r2 = c2["tribe_name"], c2["role_name"]
                    if t1 == t2 or r1 == r2:
                        continue
                    old_d = (
                        abs(by_tr_role[t1][r1] - TARGET_ROLES[r1]) + abs(by_tr_role[t1][r2] - TARGET_ROLES[r2])
                        + abs(by_tr_role[t2][r1] - TARGET_ROLES[r1]) + abs(by_tr_role[t2][r2] - TARGET_ROLES[r2])
                    )
                    new_d = (
                        abs(by_tr_role[t1][r1] - 1 - TARGET_ROLES[r1]) + abs(by_tr_role[t1][r2] + 1 - TARGET_ROLES[r2])
                        + abs(by_tr_role[t2][r1] + 1 - TARGET_ROLES[r1]) + abs(by_tr_role[t2][r2] - 1 - TARGET_ROLES[r2])
                    )
                    gain = old_d - new_d
                    if gain > best_gain:
                        best_gain = gain
                        best = (c1, c2)
        assert best is not None, f"Stuck balancing roles at err={cur_err}"
        swap_roles(best[0], best[1], c10_by_id)
        role_swaps += 1

    assert role_err() == 0, f"Role err remaining: {role_err()}"

    # --- PART 2: Balance Skill/Passive combos across all 10 Tribes via same-element swaps ---
    def skill_err() -> int:
        tot = 0
        for tr in TRIBES_ORDER:
            cnt = Counter((int(c["p_cnt"]), int(c["a_cnt"])) for c in mons if c["tribe_name"] == tr)
            tot += sum(abs(cnt[sk] - tv) for sk, tv in TARGET_SKILLS.items())
        return tot

    skill_swaps = 0
    for _ in range(1000):
        cur_err = skill_err()
        if cur_err == 0:
            break
        best = None
        best_gain = 0
        by_tr_sk = {tr: Counter((int(c["p_cnt"]), int(c["a_cnt"])) for c in mons if c["tribe_name"] == tr) for tr in TRIBES_ORDER}
        for elem in ELEMENTS_ORDER:
            em = [c for c in mons if c["element_name"] == elem]
            for i in range(len(em)):
                c1 = em[i]
                t1, s1 = c1["tribe_name"], (int(c1["p_cnt"]), int(c1["a_cnt"]))
                for j in range(i + 1, len(em)):
                    c2 = em[j]
                    t2, s2 = c2["tribe_name"], (int(c2["p_cnt"]), int(c2["a_cnt"]))
                    if t1 == t2 or s1 == s2:
                        continue
                    if not can_swap_abilities(c1, c2):
                        continue
                    old_d = (
                        abs(by_tr_sk[t1][s1] - TARGET_SKILLS[s1]) + abs(by_tr_sk[t1][s2] - TARGET_SKILLS[s2])
                        + abs(by_tr_sk[t2][s1] - TARGET_SKILLS[s1]) + abs(by_tr_sk[t2][s2] - TARGET_SKILLS[s2])
                    )
                    new_d = (
                        abs(by_tr_sk[t1][s1] - 1 - TARGET_SKILLS[s1]) + abs(by_tr_sk[t1][s2] + 1 - TARGET_SKILLS[s2])
                        + abs(by_tr_sk[t2][s1] + 1 - TARGET_SKILLS[s1]) + abs(by_tr_sk[t2][s2] - 1 - TARGET_SKILLS[s2])
                    )
                    gain = old_d - new_d
                    if gain > best_gain:
                        best_gain = gain
                        best = (c1, c2)
        assert best is not None, f"Stuck balancing skills at err={cur_err}"
        swap_abilities(best[0], best[1], c10_by_id, ar_by_id)
        skill_swaps += 1

    assert skill_err() == 0, f"Skill err remaining: {skill_err()}"

    with open(V2_PATH, "w", encoding="utf-8") as f:
        json.dump(v2_data, f, ensure_ascii=False, indent=2)
    with open(C10_PATH, "w", encoding="utf-8") as f:
        json.dump(c10_data, f, ensure_ascii=False, indent=2)
    with open(AR_PATH, "w", encoding="utf-8") as f:
        json.dump(ar_data, f, ensure_ascii=False, indent=2)

    print(f"DONE: role_swaps={role_swaps}, skill_swaps={skill_swaps} — 0 role_err, 0 skill_err across ALL 10 Tribes & 10 Elements!")


if __name__ == "__main__":
    main()
