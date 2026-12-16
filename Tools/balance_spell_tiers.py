#!/usr/bin/env python3
r"""
Balances the 300 Spells (171..470) across Tiers 1..7 in a strict descending curve:
  - Per Playstyle (30 spells x 10 Playstyles): T1=8, T2=7, T3=5, T4=4, T5=3, T6=2, T7=1
  - Global Totals (300 spells):                T1=80, T2=70, T3=50, T4=40, T5=30, T6=20, T7=10

Method:
  - Within each Playstyle, sorts its 30 spells by (current_mana, current_tier, spellPower, id)
    so the lightest / lowest-mana spells naturally receive T1/T2 and the heaviest / highest-mana
    spells naturally receive T6/T7 — minimizing changes and keeping spell power aligned with tier.
  - Synchronizes tier, tier_num, and tier_title across:
      1. d:\deck game\Arena_Lab_V2\data\cards_v2_2270.json
      2. d:\deck game\UnityGame\Assets\Resources\cards_10000.json
"""
import json
import os
from collections import Counter

ROOT = r"d:\deck game"
V2_PATH = os.path.join(ROOT, "Arena_Lab_V2", "data", "cards_v2_2270.json")
C10_PATH = os.path.join(ROOT, "UnityGame", "Assets", "Resources", "cards_10000.json")

PLAYSTYLES = ["Alpha", "Sparta", "Pyro", "Viper", "Bastion", "Mirage", "Hive", "Reaper", "Tactician", "Arcane"]
PER_PS_CURVE = [1] * 8 + [2] * 7 + [3] * 5 + [4] * 4 + [5] * 3 + [6] * 2 + [7] * 1
assert len(PER_PS_CURVE) == 30

TIER_TITLES = {
    1: "Tier 1 - Basic",
    2: "Tier 2 - Advanced",
    3: "Tier 3 - Tactical",
    4: "Tier 4 - Heroic",
    5: "Tier 5 - Mythic",
    6: "Tier 6 - Legendary",
    7: "Tier 7 - Apex",
}


def main() -> None:
    with open(V2_PATH, "r", encoding="utf-8") as f:
        v2_data = json.load(f)
    with open(C10_PATH, "r", encoding="utf-8") as f:
        c10_data = json.load(f)

    c10_by_id = {c["id"]: c for c in c10_data["cards"]}
    spells = [c for c in v2_data["cards"] if c.get("type") == "spell"]
    assert len(spells) == 300

    changed = 0
    for ps in PLAYSTYLES:
        ps_spells = [c for c in spells if c.get("playstyle_name") == ps]
        assert len(ps_spells) == 30, f"{ps} has {len(ps_spells)} spells"
        # Sort by actual mana cost, then current tier, then spellPower in c10, then id
        ps_spells.sort(key=lambda c: (
            int(c.get("mana", 1)),
            int(c.get("tier", 1)),
            int(c10_by_id[c["id"]].get("spellPower", 0) or 0),
            c["id"],
        ))
        for sp, new_t in zip(ps_spells, PER_PS_CURVE):
            old_t = int(sp.get("tier", 1))
            if old_t != new_t:
                changed += 1
            sp["tier"] = new_t
            c10 = c10_by_id[sp["id"]]
            c10["tier_num"] = new_t
            c10["tier"] = TIER_TITLES[new_t]
            c10["tier_title"] = TIER_TITLES[new_t]

    with open(V2_PATH, "w", encoding="utf-8") as f:
        json.dump(v2_data, f, ensure_ascii=False, indent=2)
    with open(C10_PATH, "w", encoding="utf-8") as f:
        json.dump(c10_data, f, ensure_ascii=False, indent=2)

    final_dist = dict(sorted(Counter(int(c["tier"]) for c in spells).items()))
    print(f"DONE: Re-tiered {changed}/300 spells. Final distribution: {final_dist}")


if __name__ == "__main__":
    main()
