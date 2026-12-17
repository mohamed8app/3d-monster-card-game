"""Balances the 7 Tiers x 5 Roles matrix (Table 6) across all 800 regular monsters:
- Step 1: Inside each Element, reassigns roles across tiers (keeping exact Element role totals 22/20/13/12/13)
  to match std_role_mat[tier][role] 100% identically in EVERY Element.
- Step 2: Uses strictly same-(Element, Tier) role swaps to restore exact Tribe role totals (22/20/13/12/13)
  across all 10 Tribes with ZERO impact on Table 6.
- Rescales ATK/DEF for any card whose role changed using the average (Tier, Role) ratio, and syncs
  Unity cards_10000.json, Python cards_v2_2270.json, and Arabic cards_ar.json.
- ZERO changes to Tier, Mana, Element, Tribe, Visual Family, Passives, Actives, A/B, Barriers, or Evolving!
"""
import json
import random
from collections import Counter
from statistics import mean

U_PATH = r"d:\deck game\UnityGame\Assets\Resources\cards_10000.json"
P_PATH = r"d:\deck game\Arena_Lab_V2\data\cards_v2_2270.json"
AR_PATH = r"d:\deck game\UnityGame\Assets\Resources\Data\cards_ar.json"

ROLES = ["Attacker", "Defender", "Support", "Assassin", "Disruptor"]
ROLE_TO_INT = {"Attacker": 0, "Assassin": 1, "Defender": 2, "Support": 4, "Disruptor": 5}
ROLE_AR = {"Attacker": "مهاجم", "Defender": "مدافع", "Support": "دعم", "Assassin": "مغتال", "Disruptor": "معطّل"}
ROLE_AR_ALT = {"Support": "داعم", "Assassin": "سفاح"}

STD_ROLE_MAT = {
    1: {"Attacker": 4, "Defender": 3, "Support": 2, "Assassin": 2, "Disruptor": 2},
    2: {"Attacker": 4, "Defender": 4, "Support": 3, "Assassin": 3, "Disruptor": 3},
    3: {"Attacker": 5, "Defender": 4, "Support": 3, "Assassin": 2, "Disruptor": 3},
    4: {"Attacker": 4, "Defender": 3, "Support": 2, "Assassin": 2, "Disruptor": 2},
    5: {"Attacker": 3, "Defender": 3, "Support": 1, "Assassin": 1, "Disruptor": 1},
    6: {"Attacker": 1, "Defender": 2, "Support": 1, "Assassin": 1, "Disruptor": 1},
    7: {"Attacker": 1, "Defender": 1, "Support": 1, "Assassin": 1, "Disruptor": 1},
}
TARGET_ROLE_TOT = Counter({r: sum(STD_ROLE_MAT[t][r] for t in range(1, 8)) for r in ROLES})


def main() -> None:
    u_data = json.load(open(U_PATH, encoding="utf-8"))
    p_raw = json.load(open(P_PATH, encoding="utf-8"))
    p_cards = p_raw["cards"] if isinstance(p_raw, dict) else p_raw
    p_by_id = {c["id"]: c for c in p_cards}

    ar_raw = json.load(open(AR_PATH, encoding="utf-8"))
    ar_cards = ar_raw["cards"] if isinstance(ar_raw, dict) and "cards" in ar_raw else ar_raw
    ar_by_id = {int(c["id"]): c for c in ar_cards}

    reg = [
        c for c in u_data["cards"]
        if c.get("card_type") == "monster" and not c.get("is_barrier") and not c.get("is_evolving") and int(c["id"]) <= 1470
    ]
    elems = sorted({c["element"] for c in reg})
    tribes = sorted({c["tribe"] for c in reg})

    # Snapshot original (tier, role) stat averages BEFORE modifying roles
    ref_stats = {}
    for t in range(1, 8):
        for r in ROLES:
            grp = [c for c in reg if int(c["tier_num"]) == t and c["role"] == r]
            if grp:
                ref_stats[(t, r)] = (mean(c["atk"] for c in grp), mean(c["def"] for c in grp))
    orig_role = {c["id"]: c["role"] for c in reg}

    # --- STEP 1: Assign exact STD_ROLE_MAT[t][r] inside each Element ---
    assigned_role: dict[int, str] = {}
    for e in elems:
        ec = [c for c in reg if c["element"] == e]
        for t in range(1, 8):
            tc = [c for c in ec if int(c["tier_num"]) == t]
            need = Counter(STD_ROLE_MAT[t])
            unassigned = []
            # Keep cards already holding a needed role in this tier!
            for c in tc:
                r = c["role"]
                if need[r] > 0:
                    assigned_role[c["id"]] = r
                    need[r] -= 1
                else:
                    unassigned.append(c)
            rem_roles = []
            for r, cnt in need.items():
                rem_roles.extend([r] * cnt)
            assert len(unassigned) == len(rem_roles)
            for c, r in zip(unassigned, rem_roles):
                assigned_role[c["id"]] = r

    # --- STEP 2: Restore exact Tribe role totals using strictly same-(Element, Tier) role swaps ---
    tr_counts = {tr: Counter(assigned_role[c["id"]] for c in reg if c["tribe"] == tr) for tr in tribes}

    def tr_err() -> int:
        return sum(abs(tr_counts[tr][r] - TARGET_ROLE_TOT[r]) for tr in tribes for r in ROLES)

    buckets = [[c for c in reg if c["element"] == e and int(c["tier_num"]) == t] for e in elems for t in range(1, 8)]
    cur_e = tr_err()
    print(f"Step 1 done. Initial Tribe Role L1 error = {cur_e}")
    rng = random.Random(99)
    swaps = 0
    for it in range(150000):
        if cur_e == 0:
            break
        pool = buckets[it % len(buckets)]
        best_d = 0
        best_pair = None
        for i in range(len(pool)):
            ca = pool[i]
            ta, ra = ca["tribe"], assigned_role[ca["id"]]
            for j in range(i + 1, len(pool)):
                cb = pool[j]
                tb, rb = cb["tribe"], assigned_role[cb["id"]]
                if ta == tb or ra == rb:
                    continue
                old_v = (
                    abs(tr_counts[ta][ra] - TARGET_ROLE_TOT[ra])
                    + abs(tr_counts[ta][rb] - TARGET_ROLE_TOT[rb])
                    + abs(tr_counts[tb][ra] - TARGET_ROLE_TOT[ra])
                    + abs(tr_counts[tb][rb] - TARGET_ROLE_TOT[rb])
                )
                new_v = (
                    abs((tr_counts[ta][ra] - 1) - TARGET_ROLE_TOT[ra])
                    + abs((tr_counts[ta][rb] + 1) - TARGET_ROLE_TOT[rb])
                    + abs((tr_counts[tb][ra] + 1) - TARGET_ROLE_TOT[ra])
                    + abs((tr_counts[tb][rb] - 1) - TARGET_ROLE_TOT[rb])
                )
                d = new_v - old_v
                if d < best_d:
                    best_d = d
                    best_pair = (ca, cb, ta, ra, tb, rb)
        if best_pair is not None:
            ca, cb, ta, ra, tb, rb = best_pair
            assigned_role[ca["id"]], assigned_role[cb["id"]] = rb, ra
            tr_counts[ta][ra] -= 1; tr_counts[ta][rb] += 1
            tr_counts[tb][ra] += 1; tr_counts[tb][rb] -= 1
            cur_e += best_d
            swaps += 1
        else:
            rp = rng.choice(buckets)
            if len(rp) < 2:
                continue
            ca, cb = rng.sample(rp, 2)
            ta, ra = ca["tribe"], assigned_role[ca["id"]]
            tb, rb = cb["tribe"], assigned_role[cb["id"]]
            if ta != tb and ra != rb:
                old_v = (
                    abs(tr_counts[ta][ra] - TARGET_ROLE_TOT[ra])
                    + abs(tr_counts[ta][rb] - TARGET_ROLE_TOT[rb])
                    + abs(tr_counts[tb][ra] - TARGET_ROLE_TOT[ra])
                    + abs(tr_counts[tb][rb] - TARGET_ROLE_TOT[rb])
                )
                new_v = (
                    abs((tr_counts[ta][ra] - 1) - TARGET_ROLE_TOT[ra])
                    + abs((tr_counts[ta][rb] + 1) - TARGET_ROLE_TOT[rb])
                    + abs((tr_counts[tb][ra] + 1) - TARGET_ROLE_TOT[ra])
                    + abs((tr_counts[tb][rb] - 1) - TARGET_ROLE_TOT[rb])
                )
                if new_v <= old_v:
                    assigned_role[ca["id"]], assigned_role[cb["id"]] = rb, ra
                    tr_counts[ta][ra] -= 1; tr_counts[ta][rb] += 1
                    tr_counts[tb][ra] += 1; tr_counts[tb][rb] -= 1
                    cur_e += (new_v - old_v)
                    swaps += 1

    print(f"Step 2 done: {swaps} same-(Element, Tier) swaps -> final Tribe Role L1 error = {cur_e}")
    assert cur_e == 0

    # --- STEP 3: Apply role changes + rescale ATK/DEF + sync names across all 3 JSONs ---
    changed = 0
    for c in reg:
        cid = c["id"]
        old_r = orig_role[cid]
        new_r = assigned_role[cid]
        if old_r == new_r:
            continue
        changed += 1
        t = int(c["tier_num"])
        o_atk, o_def = ref_stats[(t, old_r)]
        n_atk, n_def = ref_stats[(t, new_r)]
        new_atk = max(1, round(c["atk"] * n_atk / o_atk)) if o_atk else c["atk"]
        new_def = max(1, round(c["def"] * n_def / o_def)) if o_def else c["def"]

        c["role"] = new_r
        c["atk"] = new_atk
        c["def"] = new_def
        if old_r in str(c.get("name", "")):
            c["name"] = str(c["name"]).replace(old_r, new_r, 1)

        pc = p_by_id[cid]
        pc["role_name"] = new_r
        pc["role"] = ROLE_TO_INT[new_r]
        pc["atk"] = new_atk
        pc["def"] = new_def
        if old_r in str(pc.get("name", "")):
            pc["name"] = str(pc["name"]).replace(old_r, new_r, 1)

        arc = ar_by_id.get(cid)
        if arc is not None:
            if old_r in str(arc.get("en", "")):
                arc["en"] = str(arc["en"]).replace(old_r, new_r, 1)
            ar_nm = str(arc.get("name", ""))
            for old_ar in [ROLE_AR[old_r]] + ([ROLE_AR_ALT[old_r]] if old_r in ROLE_AR_ALT else []):
                if old_ar in ar_nm:
                    arc["name"] = ar_nm.replace(old_ar, ROLE_AR[new_r], 1)
                    break

    # Verify ALL invariants before saving!
    for e in elems:
        for t in range(1, 8):
            got = Counter(c["role"] for c in reg if c["element"] == e and int(c["tier_num"]) == t)
            for r in ROLES:
                assert got[r] == STD_ROLE_MAT[t][r], f"{e} T{t} {r}: {got[r]} vs {STD_ROLE_MAT[t][r]}"
    for tr in tribes:
        got = Counter(c["role"] for c in reg if c["tribe"] == tr)
        assert got == TARGET_ROLE_TOT, f"Tribe {tr}: {got}"

    json.dump(u_data, open(U_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    json.dump(p_raw, open(P_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    json.dump(ar_raw, open(AR_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"SUCCESS: {changed} cards updated & synced across Unity + Python + Arabic JSONs!")


if __name__ == "__main__":
    main()
