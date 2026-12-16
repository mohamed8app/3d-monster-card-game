#!/usr/bin/env python3
"""
Balances the 5 Regular Monster Roles across ALL 10 Elements to the exact uniform quota:
  Attacker=22, Defender=20, Assassin=12, Support=13, Disruptor=13 (80 per Element)

Converts ONLY 10 monsters across 7 Elements (zero changes to Tier, Mana Cost, Element, or Tribe):
- Attacker -> Disruptor (role 0 -> 5): Water #645, Earth #990, Air #1352, Ice #966, Light #1204
- Assassin -> Support   (role 1 -> 4): Electric #868, Desert #1438, Air #1341, Ice #917, Light #1229

Updates all 3 game files atomically:
  1. UnityGame/Assets/Resources/cards_10000.json
  2. UnityGame/Assets/Resources/Data/cards_ar.json
  3. Arena_Lab_V2/data/cards_v2_2270.json
"""
import json
import os
from collections import Counter

ROOT = r"d:\deck game"
EN_PATH = os.path.join(ROOT, "UnityGame", "Assets", "Resources", "cards_10000.json")
AR_PATH = os.path.join(ROOT, "UnityGame", "Assets", "Resources", "Data", "cards_ar.json")
V2_PATH = os.path.join(ROOT, "Arena_Lab_V2", "data", "cards_v2_2270.json")

SWAPS = [
    # (id, old_role, new_role, new_role_int, old_ar_word, new_ar_word)
    (645,  "Attacker", "Disruptor", 5, "مهاجم", "معطّل"),
    (990,  "Attacker", "Disruptor", 5, "مهاجم", "معطّل"),
    (1352, "Attacker", "Disruptor", 5, "مهاجم", "معطّل"),
    (966,  "Attacker", "Disruptor", 5, "مهاجم", "معطّل"),
    (1204, "Attacker", "Disruptor", 5, "مهاجم", "معطّل"),

    (868,  "Assassin", "Support",   4, "قاتل",  "دعم"),
    (1438, "Assassin", "Support",   4, "قاتل",  "دعم"),
    (1341, "Assassin", "Support",   4, "قاتل",  "دعم"),
    (917,  "Assassin", "Support",   4, "قاتل",  "دعم"),
    (1229, "Assassin", "Support",   4, "قاتل",  "دعم"),
]


def main():
    en_data = json.load(open(EN_PATH, "r", encoding="utf-8"))
    ar_data = json.load(open(AR_PATH, "r", encoding="utf-8"))
    v2_data = json.load(open(V2_PATH, "r", encoding="utf-8"))

    en_by_id = {c["id"]: c for c in en_data["cards"]}
    ar_by_id = {c["id"]: c for c in ar_data["cards"]}
    v2_list = v2_data["cards"] if isinstance(v2_data, dict) and "cards" in v2_data else v2_data
    v2_by_id = {c["id"]: c for c in v2_list}

    for cid, old_r, new_r, new_r_int, old_ar, new_ar in SWAPS:
        ec = en_by_id[cid]
        assert ec.get("role") == old_r, f"#{cid} expected {old_r}, got {ec.get('role')}"
        ec["role"] = new_r
        if old_r in ec.get("name", ""):
            ec["name"] = ec["name"].replace(old_r, new_r)

        if cid in ar_by_id:
            ar_by_id[cid]["en"] = ec["name"]
            if old_ar in ar_by_id[cid].get("name", ""):
                ar_by_id[cid]["name"] = ar_by_id[cid]["name"].replace(old_ar, new_ar)
            elif "مغتال" in ar_by_id[cid].get("name", ""):
                ar_by_id[cid]["name"] = ar_by_id[cid]["name"].replace("مغتال", new_ar)

        vc = v2_by_id[cid]
        vc["role"] = new_r_int
        vc["role_name"] = new_r
        vc["name"] = ec["name"]
        print(f"  #{cid} ({vc['element_name']} T{vc['tier']}): {old_r} -> {new_r} | {ec['name']}")

    with open(EN_PATH, "w", encoding="utf-8") as f:
        json.dump(en_data, f, ensure_ascii=False, indent=2)
    with open(AR_PATH, "w", encoding="utf-8") as f:
        json.dump(ar_data, f, ensure_ascii=False, indent=2)
    with open(V2_PATH, "w", encoding="utf-8") as f:
        json.dump(v2_data, f, ensure_ascii=False, indent=2)

    # Audit
    for elem in sorted({c["element_name"] for c in v2_list if c.get("type") == "monster"}):
        rc = Counter(c["role_name"] for c in v2_list if c.get("type") == "monster" and not c.get("is_barrier") and int(c["id"]) <= 1470 and c["element_name"] == elem)
        assert dict(rc) == {"Attacker": 22, "Defender": 20, "Assassin": 12, "Support": 13, "Disruptor": 13}, f"{elem} mismatch: {rc}"
    print("\nALL 10 ELEMENTS ROLE-BALANCED 100% (22 / 20 / 12 / 13 / 13)!")


if __name__ == "__main__":
    main()
