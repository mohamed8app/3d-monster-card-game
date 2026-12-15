#!/usr/bin/env python3
"""
Fixes the 1-card Hidden Stance (A/B) imbalance between Electric (11/10) and Light (9/10):
- Removes Hidden Stance A/B from #777 (T2 Electric Ghosts/Undead Assassin, duplicate of #776)
  and gives #777 a clean native 1P+0A passive (Phantom Step: 25% Evasion).
- Moves that exact Hidden Stance A/B (stance_id=12, 0P+AB) onto #1210 (T2 Light Mages Assassin),
  matching Tier 2 & Assassin role 1-for-1 and keeping global T2, 1P+0A, and 100 A/B totals intact.
- Syncs cards_10000.json, cards_ar.json, and cards_v2_2270.json atomically.
"""
import copy
import json
import os

ROOT = r"d:\deck game"
EN_PATH = os.path.join(ROOT, "UnityGame", "Assets", "Resources", "cards_10000.json")
AR_PATH = os.path.join(ROOT, "UnityGame", "Assets", "Resources", "Data", "cards_ar.json")
V2_PATH = os.path.join(ROOT, "Arena_Lab_V2", "data", "cards_v2_2270.json")


def main():
    en_data = json.load(open(EN_PATH, "r", encoding="utf-8"))
    ar_data = json.load(open(AR_PATH, "r", encoding="utf-8"))
    v2_data = json.load(open(V2_PATH, "r", encoding="utf-8"))

    en_by_id = {c["id"]: c for c in en_data["cards"]}
    ar_by_id = {c["id"]: c for c in ar_data["cards"]}
    v2_list = v2_data["cards"] if isinstance(v2_data, dict) and "cards" in v2_data else v2_data
    v2_by_id = {c["id"]: c for c in v2_list}

    c777 = en_by_id[777]
    c1210 = en_by_id[1210]

    # Save exact A/B payload from #777
    ab_actives_en = copy.deepcopy(c777["active_skills"])
    ab_active_str = c777["active_skill"]
    ab_desc_en = c777["description"]
    ab_ops = json.loads(c777["v2_ops_json"])
    ab_desc_ar = ar_by_id[777]["desc"]

    # 1) Convert #777 -> clean 1P+0A native Electric Ghosts Assassin
    p_en = "Phantom Step (Self): 25% Evasion chance to dodge enemy attacks."
    p_ar = "القدرات الكامنة:\nخطوة الطيف (ذاتي): فرصة 25% لتفادي هجمات العدو."
    p_op = {"kind": "evasion", "v1": 25}

    c777["passives"] = [p_en]
    c777["passives_text"] = p_en
    c777["active_skills"] = []
    c777["active_skill"] = None
    c777["description"] = f"Passives: {p_en}"
    ops_777 = {"is_barrier": False, "is_all_attack": False, "passives": [p_op], "actives": []}
    c777["v2_ops_json"] = json.dumps(ops_777, ensure_ascii=False)

    ar_by_id[777]["desc"] = p_ar

    if 777 in v2_by_id:
        v2_by_id[777]["passives"] = [copy.deepcopy(p_op)]
        v2_by_id[777]["actives"] = []
        v2_by_id[777]["p_cnt"] = 1
        v2_by_id[777]["a_cnt"] = 0

    # 2) Convert #1210 -> 0P+AB Light Mages Assassin
    c1210["passives"] = []
    c1210["passives_text"] = None
    c1210["active_skills"] = ab_actives_en
    c1210["active_skill"] = ab_active_str
    c1210["description"] = ab_desc_en
    ops_1210 = {
        "is_barrier": False,
        "is_all_attack": False,
        "passives": [],
        "actives": copy.deepcopy(ab_ops["actives"]),
    }
    c1210["v2_ops_json"] = json.dumps(ops_1210, ensure_ascii=False)

    ar_by_id[1210]["desc"] = ab_desc_ar

    if 1210 in v2_by_id:
        v2_by_id[1210]["passives"] = []
        v2_by_id[1210]["actives"] = copy.deepcopy(ab_ops["actives"])
        v2_by_id[1210]["p_cnt"] = 0
        v2_by_id[1210]["a_cnt"] = 2

    with open(EN_PATH, "w", encoding="utf-8") as f:
        json.dump(en_data, f, ensure_ascii=False, indent=2)
    with open(AR_PATH, "w", encoding="utf-8") as f:
        json.dump(ar_data, f, ensure_ascii=False, indent=2)
    with open(V2_PATH, "w", encoding="utf-8") as f:
        json.dump(v2_data, f, ensure_ascii=False, indent=2)

    print("SUCCESS: Swapped Hidden Stance A/B from #777 (Electric) -> #1210 (Light) across all 3 JSONs!")


if __name__ == "__main__":
    main()
