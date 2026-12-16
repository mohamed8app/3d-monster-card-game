#!/usr/bin/env python3
r"""
Balances regular monster (p_cnt, a_cnt) skill/passive combinations across all 10 Elements
and eliminates all 0P+0A (vanilla) monsters, synchronizing:
  1. d:\deck game\Arena_Lab_V2\data\cards_v2_2270.json
  2. d:\deck game\UnityGame\Assets\Resources\cards_10000.json
  3. d:\deck game\UnityGame\Assets\Resources\Data\cards_ar.json

Rules strictly honored:
  - ZERO changes to Summon Mana Cost / Tier.
  - ZERO changes to A/B Stance monsters (7 per element stay intact in 0P+2A).
  - ZERO changes to Barriers (200) or Evolving Monsters (30).
  - ZERO changes to Roles, Tribes, or Visual Families.
  - Added passives/actives are sourced from the SAME Element (and closest Tier) to preserve element purity.
"""
import copy
import json
import os
from collections import Counter, defaultdict

ROOT = r"d:\deck game"
V2_PATH = os.path.join(ROOT, "Arena_Lab_V2", "data", "cards_v2_2270.json")
C10_PATH = os.path.join(ROOT, "UnityGame", "Assets", "Resources", "cards_10000.json")
AR_PATH = os.path.join(ROOT, "UnityGame", "Assets", "Resources", "Data", "cards_ar.json")

ELEMENTS_ORDER = ["Fire", "Water", "Earth", "Air", "Electric", "Ice", "Nature", "Light", "Dark", "Desert"]

# Exact target per Element (sum = 80, 0P+0A = 0):
TARGET_COMBOS = {
    (0, 0): 0,
    (1, 0): 20,
    (0, 1): 9,
    (2, 0): 9,
    (0, 2): 10,  # includes 7 A/B stance monsters + 3 regular 0P+2A
    (1, 1): 15,
    (2, 1): 9,
    (1, 2): 5,
    (2, 2): 3,
}
assert sum(TARGET_COMBOS.values()) == 80


def has_stance(card_v2: dict) -> bool:
    return any("stance" in str(a.get("kind", "")).lower() for a in card_v2.get("actives", []))


def parse_ar_sections(desc: str) -> tuple[list[str], list[str]]:
    """Splits a monster's Arabic desc into (passives_list, actives_list)."""
    p_list: list[str] = []
    a_list: list[str] = []
    if not desc:
        return p_list, a_list
    p_hdr = "القدرات الكامنة:"
    a_hdr = "المهارات النشطة:"
    p_part = ""
    a_part = ""
    if p_hdr in desc and a_hdr in desc:
        idx_p = desc.index(p_hdr) + len(p_hdr)
        idx_a = desc.index(a_hdr)
        p_part = desc[idx_p:idx_a].strip()
        a_part = desc[idx_a + len(a_hdr):].strip()
    elif p_hdr in desc:
        p_part = desc[desc.index(p_hdr) + len(p_hdr):].strip()
    elif a_hdr in desc:
        a_part = desc[desc.index(a_hdr) + len(a_hdr):].strip()
    else:
        return p_list, a_list

    if p_part:
        p_list = [s.strip().lstrip("•").strip() for s in p_part.split("\n•") if s.strip()]
    if a_part:
        a_list = [s.strip().lstrip("•").strip() for s in a_part.split("\n•") if s.strip()]
    return p_list, a_list


def format_ar_desc(p_list: list[str], a_list: list[str]) -> str:
    parts = []
    if p_list:
        parts.append("القدرات الكامنة:\n" + "\n• ".join(p_list))
    if a_list:
        parts.append("المهارات النشطة:\n" + "\n• ".join(a_list))
    return " ".join(parts)


def format_en_desc(p_list: list[str], a_list: list[str]) -> str:
    parts = []
    if p_list:
        parts.append("Passives: " + " | ".join(p_list))
    if a_list:
        parts.append("Actives: " + " | ".join(a_list))
    return " ".join(parts)


def main() -> None:
    with open(V2_PATH, "r", encoding="utf-8") as f:
        v2_data = json.load(f)
    with open(C10_PATH, "r", encoding="utf-8") as f:
        c10_data = json.load(f)
    with open(AR_PATH, "r", encoding="utf-8") as f:
        ar_data = json.load(f)

    v2_by_id = {c["id"]: c for c in v2_data["cards"]}
    c10_by_id = {c["id"]: c for c in c10_data["cards"]}
    ar_by_id = {c["id"]: c for c in ar_data["cards"]}

    # Build authentic per-(element, tier) pools of single (op_dict, en_text, ar_text)
    passive_pool: dict[tuple[str, int], list[tuple[dict, str, str]]] = defaultdict(list)
    active_pool: dict[tuple[str, int], list[tuple[dict, str, str]]] = defaultdict(list)
    elem_passive_pool: dict[str, list[tuple[int, dict, str, str]]] = defaultdict(list)
    elem_active_pool: dict[str, list[tuple[int, dict, str, str]]] = defaultdict(list)

    for cid, c in v2_by_id.items():
        if c.get("type") != "monster" or c.get("is_barrier") or cid > 1470 or has_stance(c):
            continue
        en = c["element_name"]
        tier = int(c["tier"])
        c10 = c10_by_id.get(cid)
        ar = ar_by_id.get(cid)
        if not c10 or not ar:
            continue
        ar_p, ar_a = parse_ar_sections(ar.get("desc", ""))
        en_p = list(c10.get("passives", []))
        en_a = list(c10.get("active_skills", []))
        ops_p = list(c.get("passives", []))
        ops_a = list(c.get("actives", []))

        if len(ops_p) == len(en_p) == len(ar_p):
            for op, et, at in zip(ops_p, en_p, ar_p):
                if et and at:
                    passive_pool[(en, tier)].append((copy.deepcopy(op), et, at))
                    elem_passive_pool[en].append((tier, copy.deepcopy(op), et, at))
        if len(ops_a) == len(en_a) == len(ar_a):
            for op, et, at in zip(ops_a, en_a, ar_a):
                if et and at and "stance" not in str(op.get("kind", "")).lower():
                    active_pool[(en, tier)].append((copy.deepcopy(op), et, at))
                    elem_active_pool[en].append((tier, copy.deepcopy(op), et, at))

    def pick_passive(elem: str, tier: int, existing_kinds: set[str], seed: int) -> tuple[dict, str, str]:
        cands = [x for x in passive_pool[(elem, tier)] if x[0].get("kind") not in existing_kinds]
        if not cands:
            sorted_all = sorted(elem_passive_pool[elem], key=lambda x: abs(x[0] - tier))
            cands = [(op, et, at) for _t, op, et, at in sorted_all if op.get("kind") not in existing_kinds]
        if not cands:
            cands = [(op, et, at) for _t, op, et, at in elem_passive_pool[elem]]
        op, et, at = cands[seed % len(cands)]
        return copy.deepcopy(op), et, at

    def pick_active(elem: str, tier: int, existing_kinds: set[str], seed: int) -> tuple[dict, str, str]:
        cands = [x for x in active_pool[(elem, tier)] if x[0].get("kind") not in existing_kinds]
        if not cands:
            sorted_all = sorted(elem_active_pool[elem], key=lambda x: abs(x[0] - tier))
            cands = [(op, et, at) for _t, op, et, at in sorted_all if op.get("kind") not in existing_kinds]
        if not cands:
            cands = [(op, et, at) for _t, op, et, at in elem_active_pool[elem]]
        op, et, at = cands[seed % len(cands)]
        return copy.deepcopy(op), et, at

    modified_count = 0

    for elem in ELEMENTS_ORDER:
        mons = [
            c for c in v2_data["cards"]
            if c.get("type") == "monster" and not c.get("is_barrier") and c["id"] <= 1470 and c["element_name"] == elem
        ]
        assert len(mons) == 80, f"{elem} has {len(mons)} monsters"
        for c in mons:
            c["p_cnt"] = len(c.get("passives", []))
            c["a_cnt"] = len(c.get("actives", []))

        def bucket_counts() -> Counter:
            return Counter((int(c["p_cnt"]), int(c["a_cnt"])) for c in mons)

        def transform_card(card: dict, target_p: int, target_a: int, seed: int) -> None:
            nonlocal modified_count
            cid = card["id"]
            c10 = c10_by_id[cid]
            ar = ar_by_id[cid]

            ops_p = list(card.get("passives", []))
            ops_a = list(card.get("actives", []))
            en_p = list(c10.get("passives", []))
            en_a = list(c10.get("active_skills", []))
            ar_p, ar_a = parse_ar_sections(ar.get("desc", ""))

            # Ensure parallel list lengths match before editing
            while len(en_p) < len(ops_p):
                en_p.append(str(ops_p[len(en_p)].get("kind", "Passive")))
            while len(ar_p) < len(ops_p):
                ar_p.append(en_p[len(ar_p)])
            while len(en_a) < len(ops_a):
                en_a.append(str(ops_a[len(en_a)].get("kind", "Active")))
            while len(ar_a) < len(ops_a):
                ar_a.append(en_a[len(ar_a)])

            # Adjust passives
            while len(ops_p) > target_p:
                ops_p.pop()
                en_p.pop()
                ar_p.pop()
            while len(ops_p) < target_p:
                existing = {op.get("kind", "") for op in ops_p}
                op, et, at = pick_passive(elem, int(card["tier"]), existing, seed + len(ops_p) * 7 + cid)
                ops_p.append(op)
                en_p.append(et)
                ar_p.append(at)

            # Adjust actives
            while len(ops_a) > target_a:
                ops_a.pop()
                en_a.pop()
                ar_a.pop()
            while len(ops_a) < target_a:
                existing = {op.get("kind", "") for op in ops_a}
                op, et, at = pick_active(elem, int(card["tier"]), existing, seed + len(ops_a) * 11 + cid)
                ops_a.append(op)
                en_a.append(et)
                ar_a.append(at)

            # Write back to v2
            card["passives"] = ops_p
            card["actives"] = ops_a
            card["p_cnt"] = len(ops_p)
            card["a_cnt"] = len(ops_a)

            # Write back to cards_10000
            c10["passives"] = en_p
            c10["active_skills"] = en_a
            c10["passives_text"] = " | ".join(en_p)
            c10["active_skill"] = " | ".join(en_a)
            c10["description"] = format_en_desc(en_p, en_a)
            v2_ops = json.loads(c10.get("v2_ops_json", "{}"))
            v2_ops["passives"] = ops_p
            v2_ops["actives"] = ops_a
            c10["v2_ops_json"] = json.dumps(v2_ops, ensure_ascii=False)

            # Write back to cards_ar
            ar["desc"] = format_ar_desc(ar_p, ar_a)
            modified_count += 1

        step = 0
        while True:
            cnts = bucket_counts()
            surplus = [k for k, target in TARGET_COMBOS.items() if cnts[k] > target]
            deficit = [k for k, target in TARGET_COMBOS.items() if cnts[k] < target]
            if not surplus and not deficit:
                break

            # Choose closest (surplus -> deficit) pair by Manhattan distance |dp| + |da|
            best_pair = None
            best_dist = 999
            for sk in surplus:
                # Must have at least one non-stance movable card in sk
                movable = [c for c in mons if (c["p_cnt"], c["a_cnt"]) == sk and not has_stance(c)]
                if not movable:
                    continue
                for dk in deficit:
                    dist = abs(sk[0] - dk[0]) + abs(sk[1] - dk[1])
                    if dist < best_dist:
                        best_dist = dist
                        best_pair = (sk, dk, movable)
            assert best_pair is not None, f"Could not balance {elem}: surplus={surplus}, deficit={deficit}"
            sk, dk, movable = best_pair
            # Pick a card whose tier fits destination complexity (higher tier for more skills, lower tier for fewer)
            dest_complexity = dk[0] + dk[1]
            movable.sort(key=lambda c: (abs(int(c["tier"]) - (dest_complexity + 1)), c["id"]))
            chosen = movable[0]
            transform_card(chosen, dk[0], dk[1], step)
            step += 1

    # Save all 3 files
    with open(V2_PATH, "w", encoding="utf-8") as f:
        json.dump(v2_data, f, ensure_ascii=False, indent=2)
    with open(C10_PATH, "w", encoding="utf-8") as f:
        json.dump(c10_data, f, ensure_ascii=False, indent=2)
    with open(AR_PATH, "w", encoding="utf-8") as f:
        json.dump(ar_data, f, ensure_ascii=False, indent=2)

    print(f"DONE: Balanced all 10 Elements! Modified {modified_count} monster cards across v2, cards_10000, and cards_ar.")


if __name__ == "__main__":
    main()
