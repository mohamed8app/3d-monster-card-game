#!/usr/bin/env python3
r"""
Balances the 170 non-A/B Barriers across all 10 Elements:
  - 0 Passives: 0 per Element (eliminates vanilla barriers)
  - 1 Passive:  14 per Element (140 total)
  - 2 Passives: 3 per Element (30 total, preferring higher tiers)

Rules strictly honored:
  - ZERO changes to the 30 A/B Barriers (T4/T5/T6, 1P + A/B).
  - ZERO changes to Barrier Tiers, Mana, ATK=0, or DEF.
  - ZERO changes to Regular or Evolving Monsters.
  - Added barrier passives are sourced strictly from existing barriers in the SAME Element (closest Tier).

Synchronizes:
  1. d:\deck game\Arena_Lab_V2\data\cards_v2_2270.json
  2. d:\deck game\UnityGame\Assets\Resources\cards_10000.json
  3. d:\deck game\UnityGame\Assets\Resources\Data\cards_ar.json
"""
import copy
import json
import os
from collections import defaultdict

ROOT = r"d:\deck game"
V2_PATH = os.path.join(ROOT, "Arena_Lab_V2", "data", "cards_v2_2270.json")
C10_PATH = os.path.join(ROOT, "UnityGame", "Assets", "Resources", "cards_10000.json")
AR_PATH = os.path.join(ROOT, "UnityGame", "Assets", "Resources", "Data", "cards_ar.json")

ELEMENTS_ORDER = ["Fire", "Water", "Earth", "Air", "Electric", "Ice", "Nature", "Light", "Dark", "Desert"]
TARGET_1P = 14
TARGET_2P = 3


def has_stance(card_v2: dict) -> bool:
    return any("stance" in str(a.get("kind", "")).lower() for a in card_v2.get("actives", []))


def parse_ar_passives(desc: str) -> list[str]:
    if not desc:
        return []
    p_hdr = "القدرات الكامنة:"
    a_hdr = "المهارات النشطة:"
    if p_hdr not in desc:
        return []
    start = desc.index(p_hdr) + len(p_hdr)
    end = desc.index(a_hdr) if a_hdr in desc else len(desc)
    part = desc[start:end].strip()
    return [s.strip().lstrip("•").strip() for s in part.split("\n•") if s.strip()]


def format_ar_passives(p_list: list[str]) -> str:
    if not p_list:
        return ""
    return "القدرات الكامنة:\n" + "\n• ".join(p_list)


def main() -> None:
    with open(V2_PATH, "r", encoding="utf-8") as f:
        v2_data = json.load(f)
    with open(C10_PATH, "r", encoding="utf-8") as f:
        c10_data = json.load(f)
    with open(AR_PATH, "r", encoding="utf-8") as f:
        ar_data = json.load(f)

    c10_by_id = {c["id"]: c for c in c10_data["cards"]}
    ar_by_id = {c["id"]: c for c in ar_data["cards"]}

    # Build authentic barrier passive pool per (element, tier)
    bar_pool: dict[tuple[str, int], list[tuple[dict, str, str]]] = defaultdict(list)
    elem_bar_pool: dict[str, list[tuple[int, dict, str, str]]] = defaultdict(list)

    for c in v2_data["cards"]:
        if c.get("type") != "monster" or not c.get("is_barrier") or c["id"] > 1470 or has_stance(c):
            continue
        cid = c["id"]
        en = c["element_name"]
        tier = int(c["tier"])
        c10 = c10_by_id.get(cid)
        ar = ar_by_id.get(cid)
        if not c10 or not ar:
            continue
        ops_p = list(c.get("passives", []))
        en_p = list(c10.get("passives", []))
        ar_p = parse_ar_passives(ar.get("desc", ""))
        if len(ops_p) == len(en_p) == len(ar_p) and len(ops_p) > 0:
            for op, et, at in zip(ops_p, en_p, ar_p):
                if et and at:
                    bar_pool[(en, tier)].append((copy.deepcopy(op), et, at))
                    elem_bar_pool[en].append((tier, copy.deepcopy(op), et, at))

    def pick_bar_passive(elem: str, tier: int, existing_kinds: set[str], seed: int) -> tuple[dict, str, str]:
        cands = [x for x in bar_pool[(elem, tier)] if x[0].get("kind") not in existing_kinds]
        if not cands:
            sorted_all = sorted(elem_bar_pool[elem], key=lambda x: abs(x[0] - tier))
            cands = [(op, et, at) for _t, op, et, at in sorted_all if op.get("kind") not in existing_kinds]
        if not cands:
            cands = [(op, et, at) for _t, op, et, at in elem_bar_pool[elem]]
        op, et, at = cands[seed % len(cands)]
        return copy.deepcopy(op), et, at

    modified = 0

    def set_barrier_passives(card: dict, target_p: int, seed: int) -> None:
        nonlocal modified
        cid = card["id"]
        elem = card["element_name"]
        tier = int(card["tier"])
        c10 = c10_by_id[cid]
        ar = ar_by_id[cid]

        ops_p = list(card.get("passives", []))
        en_p = list(c10.get("passives", []))
        ar_p = parse_ar_passives(ar.get("desc", ""))

        while len(en_p) < len(ops_p):
            en_p.append(str(ops_p[len(en_p)].get("kind", "Passive")))
        while len(ar_p) < len(ops_p):
            ar_p.append(en_p[len(ar_p)])

        while len(ops_p) > target_p:
            ops_p.pop()
            en_p.pop()
            ar_p.pop()
        while len(ops_p) < target_p:
            existing = {op.get("kind", "") for op in ops_p}
            op, et, at = pick_bar_passive(elem, tier, existing, seed + len(ops_p) * 5 + cid)
            ops_p.append(op)
            en_p.append(et)
            ar_p.append(at)

        card["passives"] = ops_p
        card["p_cnt"] = len(ops_p)

        c10["passives"] = en_p
        c10["passives_text"] = " | ".join(en_p)
        c10["description"] = "Passives: " + " | ".join(en_p) if en_p else ""
        v2_ops = json.loads(c10.get("v2_ops_json", "{}"))
        v2_ops["passives"] = ops_p
        c10["v2_ops_json"] = json.dumps(v2_ops, ensure_ascii=False)

        ar["desc"] = format_ar_passives(ar_p)
        modified += 1

    for elem in ELEMENTS_ORDER:
        bars = [
            c for c in v2_data["cards"]
            if c.get("type") == "monster" and c.get("is_barrier") and c["id"] <= 1470
            and c["element_name"] == elem and not has_stance(c)
        ]
        assert len(bars) == 17, f"{elem} has {len(bars)} non-A/B barriers"

        # 1. Eliminate all 0-passive barriers -> give them 1 passive
        for idx, b in enumerate(bars):
            if len(b.get("passives", [])) == 0:
                set_barrier_passives(b, 1, idx)

        # 2. Adjust 2-passive barriers to exact TARGET_2P (3)
        two_p = [b for b in bars if len(b.get("passives", [])) >= 2]
        one_p = [b for b in bars if len(b.get("passives", [])) == 1]

        # If > 3, demote lowest-tier 2P barriers to 1P
        if len(two_p) > TARGET_2P:
            two_p.sort(key=lambda b: (int(b["tier"]), b["id"]))
            for idx, b in enumerate(two_p[:len(two_p) - TARGET_2P]):
                set_barrier_passives(b, 1, idx + 100)

        # If < 3, promote highest-tier 1P barriers to 2P
        elif len(two_p) < TARGET_2P:
            one_p.sort(key=lambda b: (-int(b["tier"]), b["id"]))
            for idx, b in enumerate(one_p[:TARGET_2P - len(two_p)]):
                set_barrier_passives(b, 2, idx + 200)

    with open(V2_PATH, "w", encoding="utf-8") as f:
        json.dump(v2_data, f, ensure_ascii=False, indent=2)
    with open(C10_PATH, "w", encoding="utf-8") as f:
        json.dump(c10_data, f, ensure_ascii=False, indent=2)
    with open(AR_PATH, "w", encoding="utf-8") as f:
        json.dump(ar_data, f, ensure_ascii=False, indent=2)

    print(f"DONE: Balanced non-A/B barriers across all 10 Elements! Modified {modified} barriers.")


if __name__ == "__main__":
    main()
