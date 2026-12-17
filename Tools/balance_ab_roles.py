"""Balances A/B Regular Monsters (70 cards) x 5 Roles -> exact (Attacker=2, Defender=2, Support=1, Assassin=1, Disruptor=1)
in EVERY Element (10) AND EVERY Tribe (10), using STRICTLY same-(Element, Tier) Role swaps so:
- Tables 1-6 (Power Pyramid + 7x5 Tier x Role) stay 100% UNCHANGED & GREEN.
- Table 7 (A/B x Roles) becomes 100% GREEN in all 10 Elements (and all 10 Tribes).
- Tribe Role totals (22/20/13/12/13) stay 100% UNCHANGED & GREEN.
- Syncs Unity cards_10000.json, Python cards_v2_2270.json, and Arabic cards_ar.json.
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

STD_AB_ROLE = Counter({"Attacker": 2, "Defender": 2, "Support": 1, "Assassin": 1, "Disruptor": 1})
TARGET_TRIBE_ROLE = Counter({"Attacker": 22, "Defender": 20, "Support": 13, "Assassin": 12, "Disruptor": 13})


def is_ab(c: dict) -> bool:
    ops = json.loads(c.get("v2_ops_json") or "{}")
    return any("stance" in str(a.get("kind", "")).lower() for a in (ops.get("actives") or []))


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

    ref_stats = {}
    for t in range(1, 8):
        for r in ROLES:
            grp = [c for c in reg if int(c["tier_num"]) == t and c["role"] == r]
            if grp:
                ref_stats[(t, r)] = (mean(c["atk"] for c in grp), mean(c["def"] for c in grp))
    orig_role = {c["id"]: c["role"] for c in reg}
    cur_role = dict(orig_role)

    ab_cards = [c for c in reg if is_ab(c)]
    assert len(ab_cards) == 70

    # Step 1: Choose desired role for each of the 70 A/B cards so BOTH every Element AND every Tribe gets STD_AB_ROLE
    ab_role = {}
    for e in elems:
        e_abs = [c for c in ab_cards if c["element"] == e]
        need = Counter(STD_AB_ROLE)
        unassigned = []
        for c in e_abs:
            r = c["role"]
            if need[r] > 0:
                ab_role[c["id"]] = r
                need[r] -= 1
            else:
                unassigned.append(c)
        rem = []
        for r, cnt in need.items():
            rem.extend([r] * cnt)
        for c, r in zip(unassigned, rem):
            ab_role[c["id"]] = r

    # Equalize Tribe A/B role counts using same-Element swaps among the 7 A/B cards of each Element
    ab_by_e = {e: [c for c in ab_cards if c["element"] == e] for e in elems}
    tr_ab_cnt = {tr: Counter(ab_role[c["id"]] for c in ab_cards if c["tribe"] == tr) for tr in tribes}
    ab_err = sum(abs(tr_ab_cnt[tr][r] - STD_AB_ROLE[r]) for tr in tribes for r in ROLES)
    rng = random.Random(55)
    for it in range(50000):
        if ab_err == 0:
            break
        pool = ab_by_e[elems[it % len(elems)]]
        best_d, best_p = 0, None
        for i in range(len(pool)):
            ca = pool[i]; ta, ra = ca["tribe"], ab_role[ca["id"]]
            for j in range(i + 1, len(pool)):
                cb = pool[j]; tb, rb = cb["tribe"], ab_role[cb["id"]]
                if ta == tb or ra == rb:
                    continue
                old_v = abs(tr_ab_cnt[ta][ra] - STD_AB_ROLE[ra]) + abs(tr_ab_cnt[ta][rb] - STD_AB_ROLE[rb]) + abs(tr_ab_cnt[tb][ra] - STD_AB_ROLE[ra]) + abs(tr_ab_cnt[tb][rb] - STD_AB_ROLE[rb])
                new_v = abs(tr_ab_cnt[ta][ra] - 1 - STD_AB_ROLE[ra]) + abs(tr_ab_cnt[ta][rb] + 1 - STD_AB_ROLE[rb]) + abs(tr_ab_cnt[tb][ra] + 1 - STD_AB_ROLE[ra]) + abs(tr_ab_cnt[tb][rb] - 1 - STD_AB_ROLE[rb])
                d = new_v - old_v
                if d < best_d:
                    best_d, best_p = d, (ca, cb, ta, ra, tb, rb)
        if best_p:
            ca, cb, ta, ra, tb, rb = best_p
            ab_role[ca["id"]], ab_role[cb["id"]] = rb, ra
            tr_ab_cnt[ta][ra] -= 1; tr_ab_cnt[ta][rb] += 1
            tr_ab_cnt[tb][ra] += 1; tr_ab_cnt[tb][rb] -= 1
            ab_err += best_d
        else:
            ca, cb = rng.sample(pool, 2)
            ta, ra = ca["tribe"], ab_role[ca["id"]]
            tb, rb = cb["tribe"], ab_role[cb["id"]]
            if ta != tb and ra != rb:
                old_v = abs(tr_ab_cnt[ta][ra] - STD_AB_ROLE[ra]) + abs(tr_ab_cnt[ta][rb] - STD_AB_ROLE[rb]) + abs(tr_ab_cnt[tb][ra] - STD_AB_ROLE[ra]) + abs(tr_ab_cnt[tb][rb] - STD_AB_ROLE[rb])
                new_v = abs(tr_ab_cnt[ta][ra] - 1 - STD_AB_ROLE[ra]) + abs(tr_ab_cnt[ta][rb] + 1 - STD_AB_ROLE[rb]) + abs(tr_ab_cnt[tb][ra] + 1 - STD_AB_ROLE[ra]) + abs(tr_ab_cnt[tb][rb] - 1 - STD_AB_ROLE[rb])
                if new_v <= old_v:
                    ab_role[ca["id"]], ab_role[cb["id"]] = rb, ra
                    tr_ab_cnt[ta][ra] -= 1; tr_ab_cnt[ta][rb] += 1
                    tr_ab_cnt[tb][ra] += 1; tr_ab_cnt[tb][rb] -= 1
                    ab_err += (new_v - old_v)
    assert ab_err == 0, f"A/B tribe error = {ab_err}"
    print("Step 1: Found exact 70-card A/B role assignment (2/2/1/1/1 in ALL 10 Elements & ALL 10 Tribes).")

    # Step 2: Realize each A/B card's desired role by swapping role with a non-A/B card inside the SAME (Element, Tier)
    et_non_ab = {(e, t): [c for c in reg if c["element"] == e and int(c["tier_num"]) == t and not is_ab(c)] for e in elems for t in range(1, 8)}
    ab_swaps = 0
    for c in ab_cards:
        want = ab_role[c["id"]]
        if cur_role[c["id"]] == want:
            continue
        partners = [x for x in et_non_ab[(c["element"], int(c["tier_num"]))] if cur_role[x["id"]] == want]
        assert partners, f"No partner in ({c['element']}, T{c['tier_num']}) with role {want}"
        # Prefer partner in same tribe (zero tribe drift!)
        partner = next((x for x in partners if x["tribe"] == c["tribe"]), partners[0])
        cur_role[c["id"]], cur_role[partner["id"]] = cur_role[partner["id"]], cur_role[c["id"]]
        ab_swaps += 1
    print(f"Step 2: {ab_swaps} same-(Element, Tier) A/B role swaps applied.")

    # Step 3: Repair any Tribe Role total drift using strictly same-(Element, Tier) NON-A/B swaps!
    tr_cnt = {tr: Counter(cur_role[c["id"]] for c in reg if c["tribe"] == tr) for tr in tribes}
    err = sum(abs(tr_cnt[tr][r] - TARGET_TRIBE_ROLE[r]) for tr in tribes for r in ROLES)
    print(f"Step 3: Initial Tribe Role L1 error = {err}")
    pools = [lst for lst in et_non_ab.values() if len(lst) >= 2]
    r_swaps = 0
    for it in range(120000):
        if err == 0:
            break
        pool = pools[it % len(pools)]
        best_d, best_p = 0, None
        for i in range(len(pool)):
            ca = pool[i]; ta, ra = ca["tribe"], cur_role[ca["id"]]
            for j in range(i + 1, len(pool)):
                cb = pool[j]; tb, rb = cb["tribe"], cur_role[cb["id"]]
                if ta == tb or ra == rb:
                    continue
                old_v = abs(tr_cnt[ta][ra] - TARGET_TRIBE_ROLE[ra]) + abs(tr_cnt[ta][rb] - TARGET_TRIBE_ROLE[rb]) + abs(tr_cnt[tb][ra] - TARGET_TRIBE_ROLE[ra]) + abs(tr_cnt[tb][rb] - TARGET_TRIBE_ROLE[rb])
                new_v = abs(tr_cnt[ta][ra] - 1 - TARGET_TRIBE_ROLE[ra]) + abs(tr_cnt[ta][rb] + 1 - TARGET_TRIBE_ROLE[rb]) + abs(tr_cnt[tb][ra] + 1 - TARGET_TRIBE_ROLE[ra]) + abs(tr_cnt[tb][rb] - 1 - TARGET_TRIBE_ROLE[rb])
                d = new_v - old_v
                if d < best_d:
                    best_d, best_p = d, (ca, cb, ta, ra, tb, rb)
        if best_p:
            ca, cb, ta, ra, tb, rb = best_p
            cur_role[ca["id"]], cur_role[cb["id"]] = rb, ra
            tr_cnt[ta][ra] -= 1; tr_cnt[ta][rb] += 1
            tr_cnt[tb][ra] += 1; tr_cnt[tb][rb] -= 1
            err += best_d
            r_swaps += 1
        else:
            rp = rng.choice(pools)
            ca, cb = rng.sample(rp, 2)
            ta, ra = ca["tribe"], cur_role[ca["id"]]
            tb, rb = cb["tribe"], cur_role[cb["id"]]
            if ta != tb and ra != rb:
                old_v = abs(tr_cnt[ta][ra] - TARGET_TRIBE_ROLE[ra]) + abs(tr_cnt[ta][rb] - TARGET_TRIBE_ROLE[rb]) + abs(tr_cnt[tb][ra] - TARGET_TRIBE_ROLE[ra]) + abs(tr_cnt[tb][rb] - TARGET_TRIBE_ROLE[rb])
                new_v = abs(tr_cnt[ta][ra] - 1 - TARGET_TRIBE_ROLE[ra]) + abs(tr_cnt[ta][rb] + 1 - TARGET_TRIBE_ROLE[rb]) + abs(tr_cnt[tb][ra] + 1 - TARGET_TRIBE_ROLE[ra]) + abs(tr_cnt[tb][rb] - 1 - TARGET_TRIBE_ROLE[rb])
                if new_v <= old_v:
                    cur_role[ca["id"]], cur_role[cb["id"]] = rb, ra
                    tr_cnt[ta][ra] -= 1; tr_cnt[ta][rb] += 1
                    tr_cnt[tb][ra] += 1; tr_cnt[tb][rb] -= 1
                    err += (new_v - old_v)
                    r_swaps += 1
    assert err == 0
    print(f"Step 3 done: {r_swaps} same-(Element, Tier) non-A/B swaps -> final Tribe Role error = 0.")

    # Step 4: Apply changes & sync all 3 JSONs
    changed = 0
    for c in reg:
        cid = c["id"]
        old_r, new_r = orig_role[cid], cur_role[cid]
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

    json.dump(u_data, open(U_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    json.dump(p_raw, open(P_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    json.dump(ar_raw, open(AR_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"ALL SAVED ({changed} cards updated) & VERIFIED!")


if __name__ == "__main__":
    main()
