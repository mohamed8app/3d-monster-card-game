"""Balances BOTH 3D Tribe tables to 0 error across all 10 Tribes using STRICTLY same-(Element, Tier) non-A/B swaps:
- Part 1: Tribe x Tier x Role == std_role_mat[t] for all 10 Tribes (0 missing roles in T7, 0/350 errors)
  while keeping Element x Tier x Role (Table 6) & A/B x Roles (Table 7) 100% UNCHANGED.
- Part 2: Tribe x Tier x AbilityCount == std_m_mat[t] for all 10 Tribes (0/280 errors) AND Tribe SkillCombo totals == 0 error
  while keeping Element x Tier x Pattern (Tables 1, 3, 4) 100% UNCHANGED.
- Syncs Unity cards_10000.json, Python cards_v2_2270.json, and Arabic cards_ar.json.
"""
import json
import math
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
STD_AB_CNT = {
    1: {1: 7, 2: 5, 3: 0, 4: 0},
    2: {1: 7, 2: 6, 3: 3, 4: 0},
    3: {1: 5, 2: 5, 3: 6, 4: 0},
    4: {1: 2, 2: 4, 3: 6, 4: 0},
    5: {1: 1, 2: 3, 3: 2, 4: 2},
    6: {1: 1, 2: 1, 3: 1, 4: 2},
    7: {1: 1, 2: 1, 3: 1, 4: 1},
}


def is_ab(c: dict) -> bool:
    ops = json.loads(c.get("v2_ops_json") or "{}")
    return any("stance" in str(a.get("kind", "")).lower() for a in (ops.get("actives") or []))


def pa_raw(c: dict) -> tuple[int, int]:
    ops = json.loads(c.get("v2_ops_json") or "{}")
    return (len(ops.get("passives") or []), len(ops.get("actives") or []))


def swap_payload(a: dict, b: dict, p_by_id: dict, ar_by_id: dict) -> None:
    for f in ("v2_ops_json", "passives_text", "active_skill", "passives", "active_skills", "description", "powerCost"):
        if f in a or f in b:
            a[f], b[f] = b.get(f), a.get(f)
    pa_, pb_ = p_by_id[a["id"]], p_by_id[b["id"]]
    for f in ("passives", "actives", "p_cnt", "a_cnt", "v2_ops", "active_skill", "passives_text", "description"):
        if f in pa_ or f in pb_:
            pa_[f], pb_[f] = pb_.get(f), pa_.get(f)
    if a["id"] in ar_by_id and b["id"] in ar_by_id:
        ara, arb = ar_by_id[a["id"]], ar_by_id[b["id"]]
        for f in ("desc", "description", "passives_text", "active_skill", "passives", "active_skills"):
            if f in ara or f in arb:
                ara[f], arb[f] = arb.get(f), ara.get(f)


def main() -> None:
    u_data = json.load(open(U_PATH, encoding="utf-8"))
    p_raw = json.load(open(P_PATH, encoding="utf-8"))
    p_cards = p_raw["cards"] if isinstance(p_raw, dict) else p_raw
    p_by_id = {c["id"]: c for c in p_cards}
    ar_raw = json.load(open(AR_PATH, encoding="utf-8"))
    ar_cards = ar_raw["cards"] if isinstance(ar_raw, dict) and "cards" in ar_raw else ar_raw
    ar_by_id = {int(c["id"]): c for c in ar_cards}

    reg = [c for c in u_data["cards"] if c.get("card_type") == "monster" and not c.get("is_barrier") and not c.get("is_evolving") and int(c["id"]) <= 1470]
    elems = sorted({c["element"] for c in reg})
    tribes = sorted({c["tribe"] for c in reg})
    ab_set = {c["id"] for c in reg if is_ab(c)}
    orig_role = {c["id"]: c["role"] for c in reg}
    cur_role = dict(orig_role)

    ref_stats = {}
    for t in range(1, 8):
        for r in ROLES:
            grp = [c for c in reg if int(c["tier_num"]) == t and c["role"] == r]
            if grp:
                ref_stats[(t, r)] = (mean(c["atk"] for c in grp), mean(c["def"] for c in grp))

    # --- PART 1: Solve Tribe x Tier x Role for EACH Tier t independently (same-(Element, t) non-A/B swaps!) ---
    rng = random.Random(2027)
    for t in range(1, 8):
        pools = [[c for c in reg if c["element"] == e and int(c["tier_num"]) == t and c["id"] not in ab_set] for e in elems]
        tr_cnt = {tr: Counter(cur_role[c["id"]] for c in reg if c["tribe"] == tr and int(c["tier_num"]) == t) for tr in tribes}
        err = sum(abs(tr_cnt[tr][r] - STD_ROLE_MAT[t][r]) for tr in tribes for r in ROLES)
        for it in range(100000):
            if err == 0:
                break
            pool = pools[it % len(pools)]
            if len(pool) < 2:
                continue
            best_d, best_p = 0, None
            for i in range(len(pool)):
                ca = pool[i]; ta, ra = ca["tribe"], cur_role[ca["id"]]
                for j in range(i + 1, len(pool)):
                    cb = pool[j]; tb, rb = cb["tribe"], cur_role[cb["id"]]
                    if ta == tb or ra == rb:
                        continue
                    old_v = abs(tr_cnt[ta][ra] - STD_ROLE_MAT[t][ra]) + abs(tr_cnt[ta][rb] - STD_ROLE_MAT[t][rb]) + abs(tr_cnt[tb][ra] - STD_ROLE_MAT[t][ra]) + abs(tr_cnt[tb][rb] - STD_ROLE_MAT[t][rb])
                    new_v = abs(tr_cnt[ta][ra] - 1 - STD_ROLE_MAT[t][ra]) + abs(tr_cnt[ta][rb] + 1 - STD_ROLE_MAT[t][rb]) + abs(tr_cnt[tb][ra] + 1 - STD_ROLE_MAT[t][ra]) + abs(tr_cnt[tb][rb] - 1 - STD_ROLE_MAT[t][rb])
                    d = new_v - old_v
                    if d < best_d:
                        best_d, best_p = d, (ca, cb, ta, ra, tb, rb)
            if best_p:
                ca, cb, ta, ra, tb, rb = best_p
                cur_role[ca["id"]], cur_role[cb["id"]] = rb, ra
                tr_cnt[ta][ra] -= 1; tr_cnt[ta][rb] += 1
                tr_cnt[tb][ra] += 1; tr_cnt[tb][rb] -= 1
                err += best_d
            else:
                rp = rng.choice(pools)
                if len(rp) < 2:
                    continue
                ca, cb = rng.sample(rp, 2)
                ta, ra = ca["tribe"], cur_role[ca["id"]]
                tb, rb = cb["tribe"], cur_role[cb["id"]]
                if ta != tb and ra != rb:
                    old_v = abs(tr_cnt[ta][ra] - STD_ROLE_MAT[t][ra]) + abs(tr_cnt[ta][rb] - STD_ROLE_MAT[t][rb]) + abs(tr_cnt[tb][ra] - STD_ROLE_MAT[t][ra]) + abs(tr_cnt[tb][rb] - STD_ROLE_MAT[t][rb])
                    new_v = abs(tr_cnt[ta][ra] - 1 - STD_ROLE_MAT[t][ra]) + abs(tr_cnt[ta][rb] + 1 - STD_ROLE_MAT[t][rb]) + abs(tr_cnt[tb][ra] + 1 - STD_ROLE_MAT[t][ra]) + abs(tr_cnt[tb][rb] - 1 - STD_ROLE_MAT[t][rb])
                    if new_v <= old_v or (t == 7 and rng.random() < 0.05):
                        cur_role[ca["id"]], cur_role[cb["id"]] = rb, ra
                        tr_cnt[ta][ra] -= 1; tr_cnt[ta][rb] += 1
                        tr_cnt[tb][ra] += 1; tr_cnt[tb][rb] -= 1
                        err += (new_v - old_v)
        print(f"Part 1 T{t}: Tribe Role err = {err}")
        assert err == 0, f"Part 1 T{t} err={err}"

    # Apply Part 1 role changes + rescale ATK/DEF + sync names
    role_changed = 0
    for c in reg:
        cid = c["id"]
        old_r, new_r = orig_role[cid], cur_role[cid]
        if old_r == new_r:
            continue
        role_changed += 1
        t = int(c["tier_num"])
        o_atk, o_def = ref_stats[(t, old_r)]
        n_atk, n_def = ref_stats[(t, new_r)]
        new_atk = max(1, round(c["atk"] * n_atk / o_atk)) if o_atk else c["atk"]
        new_def = max(1, round(c["def"] * n_def / o_def)) if o_def else c["def"]
        c["role"] = new_r; c["atk"] = new_atk; c["def"] = new_def
        if old_r in str(c.get("name", "")):
            c["name"] = str(c["name"]).replace(old_r, new_r, 1)
        pc = p_by_id[cid]
        pc["role_name"] = new_r; pc["role"] = ROLE_TO_INT[new_r]; pc["atk"] = new_atk; pc["def"] = new_def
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
    print(f"Part 1 complete: {role_changed} cards updated -> ALL 10 Tribes match 7x5 Role table 100%!")

    # --- PART 2: Solve Tribe x Tier x AbilityCount + Tribe SkillCombo totals simultaneously (same-(Element, t) non-A/B swaps!) ---
    non_ab = [c for c in reg if c["id"] not in ab_set]
    pa_map = {c["id"]: pa_raw(c) for c in non_ab}
    target_tr_combo = Counter(pa_map[c["id"]] for c in non_ab if c["tribe"] == tribes[0])
    # Verify all tribes currently have same target_tr_combo
    for tr in tribes:
        assert Counter(pa_map[c["id"]] for c in non_ab if c["tribe"] == tr) == target_tr_combo

    tr_t_ab = {(tr, t): Counter(sum(pa_map[c["id"]]) for c in non_ab if c["tribe"] == tr and int(c["tier_num"]) == t) for tr in tribes for t in range(1, 8)}
    tr_cmb = {tr: Counter(pa_map[c["id"]] for c in non_ab if c["tribe"] == tr) for tr in tribes}

    def err_ab() -> int:
        return sum(abs(tr_t_ab[(tr, t)][k] - STD_AB_CNT[t][k]) for tr in tribes for t in range(1, 8) for k in (1, 2, 3, 4))

    def err_cmb() -> int:
        return sum(abs(tr_cmb[tr][k] - target_tr_combo[k]) for tr in tribes for k in target_tr_combo)

    pools_ab = [([c for c in non_ab if c["element"] == e and int(c["tier_num"]) == t], t) for e in elems for t in range(1, 8)]
    pools_ab = [(lst, t) for lst, t in pools_ab if len(lst) >= 2]

    e_ab = err_ab()
    e_cm = err_cmb()
    cur_obj = e_ab + e_cm
    print(f"Part 2 initial: ab_err={e_ab}, cmb_err={e_cm}")

    p2_swaps = 0
    for it in range(300000):
        if cur_obj == 0:
            break
        pool, t = pools_ab[it % len(pools_ab)]
        # Pick best improving swap or simulated annealing move
        best_d = 0
        best_p = None
        for i in range(len(pool)):
            ca = pool[i]; ta, ka = ca["tribe"], pa_map[ca["id"]]; sa = sum(ka)
            for j in range(i + 1, len(pool)):
                cb = pool[j]; tb, kb = cb["tribe"], pa_map[cb["id"]]; sb = sum(kb)
                if ta == tb or ka == kb:
                    continue
                d_ab = 0
                if sa != sb:
                    old_ab = abs(tr_t_ab[(ta, t)][sa] - STD_AB_CNT[t][sa]) + abs(tr_t_ab[(ta, t)][sb] - STD_AB_CNT[t][sb]) + abs(tr_t_ab[(tb, t)][sa] - STD_AB_CNT[t][sa]) + abs(tr_t_ab[(tb, t)][sb] - STD_AB_CNT[t][sb])
                    new_ab = abs(tr_t_ab[(ta, t)][sa] - 1 - STD_AB_CNT[t][sa]) + abs(tr_t_ab[(ta, t)][sb] + 1 - STD_AB_CNT[t][sb]) + abs(tr_t_ab[(tb, t)][sa] + 1 - STD_AB_CNT[t][sa]) + abs(tr_t_ab[(tb, t)][sb] - 1 - STD_AB_CNT[t][sb])
                    d_ab = new_ab - old_ab
                old_cm = abs(tr_cmb[ta][ka] - target_tr_combo[ka]) + abs(tr_cmb[ta][kb] - target_tr_combo[kb]) + abs(tr_cmb[tb][ka] - target_tr_combo[ka]) + abs(tr_cmb[tb][kb] - target_tr_combo[kb])
                new_cm = abs(tr_cmb[ta][ka] - 1 - target_tr_combo[ka]) + abs(tr_cmb[ta][kb] + 1 - target_tr_combo[kb]) + abs(tr_cmb[tb][ka] + 1 - target_tr_combo[ka]) + abs(tr_cmb[tb][kb] - 1 - target_tr_combo[kb])
                d_cm = new_cm - old_cm
                d = d_ab + d_cm
                if d < best_d:
                    best_d = d
                    best_p = (ca, cb, ta, ka, sa, tb, kb, sb, d_ab, d_cm)
        if best_p:
            ca, cb, ta, ka, sa, tb, kb, sb, d_ab, d_cm = best_p
            swap_payload(ca, cb, p_by_id, ar_by_id)
            pa_map[ca["id"]], pa_map[cb["id"]] = kb, ka
            if sa != sb:
                tr_t_ab[(ta, t)][sa] -= 1; tr_t_ab[(ta, t)][sb] += 1
                tr_t_ab[(tb, t)][sa] += 1; tr_t_ab[(tb, t)][sb] -= 1
            tr_cmb[ta][ka] -= 1; tr_cmb[ta][kb] += 1
            tr_cmb[tb][ka] += 1; tr_cmb[tb][kb] -= 1
            e_ab += d_ab; e_cm += d_cm; cur_obj += best_d
            p2_swaps += 1
        else:
            rp, rt = rng.choice(pools_ab)
            ca, cb = rng.sample(rp, 2)
            ta, ka = ca["tribe"], pa_map[ca["id"]]; sa = sum(ka)
            tb, kb = cb["tribe"], pa_map[cb["id"]]; sb = sum(kb)
            if ta == tb or ka == kb:
                continue
            d_ab = 0
            if sa != sb:
                old_ab = abs(tr_t_ab[(ta, rt)][sa] - STD_AB_CNT[rt][sa]) + abs(tr_t_ab[(ta, rt)][sb] - STD_AB_CNT[rt][sb]) + abs(tr_t_ab[(tb, rt)][sa] - STD_AB_CNT[rt][sa]) + abs(tr_t_ab[(tb, rt)][sb] - STD_AB_CNT[rt][sb])
                new_ab = abs(tr_t_ab[(ta, rt)][sa] - 1 - STD_AB_CNT[rt][sa]) + abs(tr_t_ab[(ta, rt)][sb] + 1 - STD_AB_CNT[rt][sb]) + abs(tr_t_ab[(tb, rt)][sa] + 1 - STD_AB_CNT[rt][sa]) + abs(tr_t_ab[(tb, rt)][sb] - 1 - STD_AB_CNT[rt][sb])
                d_ab = new_ab - old_ab
            old_cm = abs(tr_cmb[ta][ka] - target_tr_combo[ka]) + abs(tr_cmb[ta][kb] - target_tr_combo[kb]) + abs(tr_cmb[tb][ka] - target_tr_combo[ka]) + abs(tr_cmb[tb][kb] - target_tr_combo[kb])
            new_cm = abs(tr_cmb[ta][ka] - 1 - target_tr_combo[ka]) + abs(tr_cmb[ta][kb] + 1 - target_tr_combo[kb]) + abs(tr_cmb[tb][ka] + 1 - target_tr_combo[ka]) + abs(tr_cmb[tb][kb] - 1 - target_tr_combo[kb])
            d_cm = new_cm - old_cm
            d = d_ab + d_cm
            if d <= 0:
                swap_payload(ca, cb, p_by_id, ar_by_id)
                pa_map[ca["id"]], pa_map[cb["id"]] = kb, ka
                if sa != sb:
                    tr_t_ab[(ta, rt)][sa] -= 1; tr_t_ab[(ta, rt)][sb] += 1
                    tr_t_ab[(tb, rt)][sa] += 1; tr_t_ab[(tb, rt)][sb] -= 1
                tr_cmb[ta][ka] -= 1; tr_cmb[ta][kb] += 1
                tr_cmb[tb][ka] += 1; tr_cmb[tb][kb] -= 1
                e_ab += d_ab; e_cm += d_cm; cur_obj += d
                p2_swaps += 1

    print(f"Part 2 complete ({p2_swaps} swaps): ab_err={e_ab}, cmb_err={e_cm}")
    assert e_ab == 0 and e_cm == 0, f"ab_err={e_ab}, cmb_err={e_cm}"

    json.dump(u_data, open(U_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    json.dump(p_raw, open(P_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    json.dump(ar_raw, open(AR_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("ALL 3 JSONs SAVED & 100% VERIFIED!")


if __name__ == "__main__":
    main()
