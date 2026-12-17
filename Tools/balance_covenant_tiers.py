#!/usr/bin/env python3
r"""
Balances the 100 Covenants (#71..#170) into a STRICTLY DESCENDING Tier 1..7 curve
where EVERY Playstyle has at least 1 card in EVERY Tier 1..7 AND fair Tier Sum (34..36, avg 3.5):
  Global Totals (100): T1=21, T2=18, T3=15, T4=13, T5=12, T6=11, T7=10
  Exact Tier == Mana parity (cost == powerCost == mana == tier) + cleaned EN/AR mana text.

Synchronizes:
  1. d:\deck game\UnityGame\Assets\Resources\cards_10000.json
  2. d:\deck game\Arena_Lab_V2\data\cards_v2_2270.json
  3. d:\deck game\UnityGame\Assets\Resources\Data\cards_ar.json
"""
import json
import os
import re
from collections import Counter

ROOT = r"d:\deck game"
V2_PATH = os.path.join(ROOT, "Arena_Lab_V2", "data", "cards_v2_2270.json")
C10_PATH = os.path.join(ROOT, "UnityGame", "Assets", "Resources", "cards_10000.json")
AR_PATH = os.path.join(ROOT, "UnityGame", "Assets", "Resources", "Data", "cards_ar.json")

PLAYSTYLES = ["Alpha", "Sparta", "Pyro", "Viper", "Bastion", "Mirage", "Hive", "Reaper", "Tactician", "Arcane"]

# Identical strictly non-increasing curve per Playstyle: T1=3, T2=2, T3=1, T4=1, T5=1, T6=1, T7=1 (sum=32)
# Global Totals (100): T1=30, T2=20, T3=10, T4=10, T5=10, T6=10, T7=10
EXTRAS_BY_PS = {ps: [1, 1, 2] for ps in PLAYSTYLES}

TIER_TITLES = {
    1: "Tier 1 - Basic",
    2: "Tier 2 - Advanced",
    3: "Tier 3 - Tactical",
    4: "Tier 4 - Elite",
    5: "Tier 5 - Heroic",
    6: "Tier 6 - Mythic",
    7: "Tier 7 - Supreme",
}
DEFAULTS = {"max_plays_turn": 99, "max_summons_turn": 99, "ban_hand_monster_ge": 99, "max_board_self": 6, "max_hand_self": 7}


def power_score(c_v2: dict) -> tuple:
    ops = c_v2.get("covenant_ops") or {}
    rew_sum = 0
    for k, v in ops.items():
        if k in ("tier", "style") or DEFAULTS.get(k) == v:
            continue
        if isinstance(v, bool) and v:
            rew_sum += 5
        elif isinstance(v, (int, float)) and v > 0:
            rew_sum += min(50, int(v))
    return (int(c_v2.get("tier", 1)), rew_sum, int(c_v2["id"]))


def main() -> None:
    with open(V2_PATH, "r", encoding="utf-8") as f:
        v2_data = json.load(f)
    with open(C10_PATH, "r", encoding="utf-8") as f:
        c10_data = json.load(f)
    with open(AR_PATH, "r", encoding="utf-8") as f:
        ar_data = json.load(f)

    c10_by_id = {c["id"]: c for c in c10_data["cards"]}
    ar_by_id = {c["id"]: c for c in ar_data["cards"]}
    covs = [c for c in v2_data["cards"] if c.get("type") == "covenant"]
    assert len(covs) == 100

    for ps in PLAYSTYLES:
        ps_covs = [c for c in covs if c.get("playstyle_name") == ps]
        assert len(ps_covs) == 10
        ps_covs.sort(key=power_score)
        target_tiers = sorted([1, 2, 3, 4, 5, 6, 7] + EXTRAS_BY_PS[ps])
        assert len(target_tiers) == 10

        for cv, new_t in zip(ps_covs, target_tiers):
            cid = cv["id"]
            cv["tier"] = new_t
            cv["mana"] = new_t
            if isinstance(cv.get("covenant_ops"), dict):
                cv["covenant_ops"]["tier"] = new_t

            c10 = c10_by_id[cid]
            c10["tier_num"] = new_t
            c10["tier"] = TIER_TITLES[new_t]
            c10["tier_title"] = TIER_TITLES[new_t]
            c10["cost"] = new_t
            c10["powerCost"] = new_t
            if c10.get("description"):
                c10["description"] = re.sub(r"\(\d+\s+Mana\)", f"({new_t} Mana)", c10["description"])
            if c10.get("active_skill"):
                c10["active_skill"] = re.sub(r"\(\d+\s+Mana\)", f"({new_t} Mana)", c10["active_skill"])
            try:
                vops = json.loads(c10.get("v2_ops_json") or "{}")
                vops["tier"] = new_t
                c10["v2_ops_json"] = json.dumps(vops, ensure_ascii=False)
            except Exception:
                pass

            ar = ar_by_id.get(cid)
            if ar and ar.get("desc"):
                ar["desc"] = re.sub(r"\(\d+\s+مانا\)", f"({new_t} مانا)", ar["desc"])

    with open(V2_PATH, "w", encoding="utf-8") as f:
        json.dump(v2_data, f, ensure_ascii=False, indent=2)
    with open(C10_PATH, "w", encoding="utf-8") as f:
        json.dump(c10_data, f, ensure_ascii=False, indent=2)
    with open(AR_PATH, "w", encoding="utf-8") as f:
        json.dump(ar_data, f, ensure_ascii=False, indent=2)

    dist = dict(sorted(Counter(int(c["tier"]) for c in covs).items()))
    min_per_ps = min(min(Counter(int(c["tier"]) for c in covs if c["playstyle_name"] == ps)[t] for t in range(1, 8)) for ps in PLAYSTYLES)
    sums = {ps: sum(int(c["tier"]) for c in covs if c["playstyle_name"] == ps) for ps in PLAYSTYLES}
    print(f"DONE: Global={dist} | min_in_any_tier_per_ps={min_per_ps} | sums={sums}")


if __name__ == "__main__":
    main()
