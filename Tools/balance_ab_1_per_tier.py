import json
import random
from collections import Counter, deque

U_PATH = r"d:\deck game\UnityGame\Assets\Resources\cards_10000.json"
P_PATH = r"d:\deck game\Arena_Lab_V2\data\cards_v2_2270.json"
AR_PATH = r"d:\deck game\UnityGame\Assets\Resources\Data\cards_ar.json"

TARGET_MON_AB_TIER = {1: 1, 2: 1, 3: 1, 4: 1, 5: 1, 6: 1, 7: 1}
TARGET_BAR_AB_TIERS = {3, 5, 7}


def is_ab_card(c: dict) -> bool:
    ops = json.loads(c.get("v2_ops_json") or "{}")
    acts = ops.get("actives") or []
    return any("stance" in str(a.get("kind", "")).lower() for a in acts)


def get_combo(c: dict) -> tuple[int, int]:
    ops = json.loads(c.get("v2_ops_json") or "{}")
    return (len(ops.get("passives") or []), len(ops.get("actives") or []))


def swap_ability_payload(a: dict, b: dict, p_by_id: dict, ar_by_id: dict) -> None:
    u_fields = [
        "v2_ops_json",
        "passives_text",
        "active_skill",
        "passives",
        "active_skills",
        "description",
        "powerCost",
    ]
    for f in u_fields:
        if f in a or f in b:
            a[f], b[f] = b.get(f), a.get(f)

    pa, pb = p_by_id[a["id"]], p_by_id[b["id"]]
    p_fields = ["v2_ops", "passives", "actives", "active_skill", "passives_text", "description"]
    for f in p_fields:
        if f in pa or f in pb:
            pa[f], pb[f] = pb.get(f), pa.get(f)

    if a["id"] in ar_by_id and b["id"] in ar_by_id:
        ara, arb = ar_by_id[a["id"]], ar_by_id[b["id"]]
        for f in ["desc", "description", "passives_text", "active_skill", "passives", "active_skills"]:
            if f in ara or f in arb:
                ara[f], arb[f] = arb.get(f), ara.get(f)


def solve_tier_matching_1(elems: list[str], tribes: list[str], bucket: dict[tuple[str, str], list[dict]]) -> dict[str, str]:
    """Min-cost perfect matching: each elem gets 1 tribe in this tier, preferring existing AB or (0,1)."""
    E = len(elems)
    T = len(tribes)
    S = 0
    SINK = E + T + 1
    N = SINK + 1
    adj: list[list[list]] = [[] for _ in range(N)]

    def add_edge(u: int, v: int, c: int, w: int):
        adj[u].append([v, c, w, len(adj[v])])
        adj[v].append([u, 0, -w, len(adj[u]) - 1])

    for i in range(1, E + 1):
        add_edge(S, i, 1, 0)
    for j in range(E + 1, E + T + 1):
        add_edge(j, SINK, 1, 0)

    for i, e in enumerate(elems, 1):
        for j, tr in enumerate(tribes, E + 1):
            lst = bucket.get((e, tr), [])
            if not lst:
                continue
            if any(is_ab_card(c) for c in lst):
                w = 0
            elif any(get_combo(c) == (0, 1) for c in lst):
                w = 1
            else:
                w = 5
            add_edge(i, j, 1, w)

    flow = 0
    INF = 10**9
    while flow < E:
        dist = [INF] * N
        in_q = [False] * N
        parent = [None] * N
        dist[S] = 0
        q = deque([S])
        in_q[S] = True
        while q:
            u = q.popleft()
            in_q[u] = False
            for idx, edge in enumerate(adj[u]):
                v, c, w, _ = edge
                if c > 0 and dist[u] + w < dist[v]:
                    dist[v] = dist[u] + w
                    parent[v] = (u, idx)
                    if not in_q[v]:
                        q.append(v)
                        in_q[v] = True
        assert parent[SINK] is not None, f"No perfect matching at flow {flow}/{E}"
        v = SINK
        while v != S:
            u, idx = parent[v]
            edge = adj[u][idx]
            edge[1] -= 1
            adj[v][edge[3]][1] += 1
            v = u
        flow += 1

    res: dict[str, str] = {}
    for i, e in enumerate(elems, 1):
        for edge in adj[i]:
            v, c_rem, w, rev_idx = edge
            if E + 1 <= v <= E + T and adj[v][rev_idx][1] == 1:
                res[e] = tribes[v - E - 1]
    assert len(res) == E and len(set(res.values())) == T
    return res


def main() -> None:
    u_data = json.load(open(U_PATH, encoding="utf-8"))
    p_raw = json.load(open(P_PATH, encoding="utf-8"))
    p_cards = p_raw["cards"] if isinstance(p_raw, dict) else p_raw
    p_by_id = {c["id"]: c for c in p_cards}

    ar_raw = json.load(open(AR_PATH, encoding="utf-8"))
    if isinstance(ar_raw, dict) and "cards" in ar_raw and isinstance(ar_raw["cards"], list):
        ar_by_id = {c["id"]: c for c in ar_raw["cards"] if isinstance(c, dict) and "id" in c}
    elif isinstance(ar_raw, dict):
        ar_by_id = {int(k): v for k, v in ar_raw.items() if str(k).isdigit() and isinstance(v, dict)}
    else:
        ar_by_id = {}

    reg_mons = [
        c for c in u_data["cards"]
        if c.get("card_type") == "monster" and not c.get("is_barrier") and not c.get("is_evolving") and int(c.get("id", 0)) <= 1470
    ]
    barriers = [
        c for c in u_data["cards"]
        if c.get("card_type") == "monster" and c.get("is_barrier")
    ]
    elems = sorted({c["element"] for c in reg_mons})
    tribes = sorted({c["tribe"] for c in reg_mons})

    # Snapshot exact target invariants BEFORE any change!
    target_elem_combos = {e: Counter(get_combo(c) for c in reg_mons if c["element"] == e) for e in elems}
    target_tribe_combos = {tr: Counter(get_combo(c) for c in reg_mons if c["tribe"] == tr) for tr in tribes}
    target_bar_passives = {e: Counter(get_combo(c)[0] for c in barriers if c["element"] == e and not is_ab_card(c)) for e in elems}

    # --- PART A: 30 A/B Barriers -> T3 / T5 / T7 (1 each per Element) ---
    bar_swaps = 0
    for e in elems:
        e_bars = [c for c in barriers if c["element"] == e]
        # Currently A/B barriers are in T4, T5, T6. T5 stays! Move T4->T3 and T6->T7 by swapping ability payload inside same Element.
        ab_t4 = [c for c in e_bars if int(c["tier_num"]) == 4 and is_ab_card(c)]
        ab_t6 = [c for c in e_bars if int(c["tier_num"]) == 6 and is_ab_card(c)]
        non_t3 = [c for c in e_bars if int(c["tier_num"]) == 3 and not is_ab_card(c)]
        non_t7 = [c for c in e_bars if int(c["tier_num"]) == 7 and not is_ab_card(c)]
        assert len(ab_t4) == 1 and len(ab_t6) == 1 and len(non_t3) >= 1 and len(non_t7) == 1
        swap_ability_payload(ab_t4[0], non_t3[0], p_by_id, ar_by_id)
        swap_ability_payload(ab_t6[0], non_t7[0], p_by_id, ar_by_id)
        bar_swaps += 2
    print(f"Barriers: {bar_swaps} same-Element swaps -> all 10 Elements now have A/B Barriers in T3/T5/T7.")

    # Verify barrier invariants
    for e in elems:
        e_bars = [c for c in barriers if c["element"] == e]
        ab_ts = sorted(int(c["tier_num"]) for c in e_bars if is_ab_card(c))
        assert ab_ts == [3, 5, 7], f"Elem {e} barrier AB tiers: {ab_ts}"
        for c in e_bars:
            if is_ab_card(c):
                ops = json.loads(c.get("v2_ops_json") or "{}")
                acts = ops.get("actives") or []
                assert len(ops.get("passives") or []) == 1 and len(acts) > 0 and all("stance" in str(a.get("kind", "")).lower() for a in acts), f"Dirty AB barrier {c['id']}"
        cur_bp = Counter(get_combo(c)[0] for c in e_bars if not is_ab_card(c))
        assert cur_bp == target_bar_passives[e], f"Elem {e} barrier passives drifted: {cur_bp} vs {target_bar_passives[e]}"

    # --- PART B: 70 A/B Regular Monsters -> 1 per Tier (T1..T7) per Element & per Tribe ---
    # For each Tier t in 1..7, find a 1-to-1 matching (elem -> tribe) using available regular monsters in (elem, tribe, t)
    chosen_ids_by_elem: dict[str, set[int]] = {e: set() for e in elems}
    for t in range(1, 8):
        bucket: dict[tuple[str, str], list[dict]] = {}
        for c in reg_mons:
            if int(c["tier_num"]) == t:
                bucket.setdefault((c["element"], c["tribe"]), []).append(c)
        match = solve_tier_matching_1(elems, tribes, bucket)
        for e, tr in match.items():
            lst = bucket[(e, tr)]
            # Prefer already AB, else already (0,1), else lowest id
            lst_sorted = sorted(lst, key=lambda c: (0 if is_ab_card(c) else (1 if get_combo(c) == (0, 1) else 2), c["id"]))
            chosen_ids_by_elem[e].add(lst_sorted[0]["id"])

    # Within each Element, swap ability payload between existing AB cards NOT in chosen_ids and chosen_ids NOT yet AB
    mon_ab_swaps = 0
    for e in elems:
        e_cards = [c for c in reg_mons if c["element"] == e]
        to_remove = [c for c in e_cards if is_ab_card(c) and c["id"] not in chosen_ids_by_elem[e]]
        to_add = [c for c in e_cards if (not is_ab_card(c)) and c["id"] in chosen_ids_by_elem[e]]
        assert len(to_remove) == len(to_add), f"Elem {e}: {len(to_remove)} vs {len(to_add)}"
        for ca, cb in zip(to_remove, to_add):
            swap_ability_payload(ca, cb, p_by_id, ar_by_id)
            mon_ab_swaps += 1
    print(f"Monsters Step 1: {mon_ab_swaps} same-Element A/B swaps -> all 10 Elements & 10 Tribes now have 1 A/B per Tier (T1..T7).")

    # --- PART C: Repair any Tribe skill-combo drift using strictly same-Element non-AB swaps ---
    def tribe_combo_err() -> int:
        err = 0
        for tr in tribes:
            cur = Counter(get_combo(c) for c in reg_mons if c["tribe"] == tr)
            tgt = target_tribe_combos[tr]
            for k_c in set(cur.keys()) | set(tgt.keys()):
                err += abs(cur[k_c] - tgt[k_c])
        return err

    rng = random.Random(123)
    by_elem_non_ab = {e: [c for c in reg_mons if c["element"] == e and not is_ab_card(c)] for e in elems}
    cur_err = tribe_combo_err()
    print(f"Tribe skill-combo L1 error before Step 2: {cur_err}")

    step2_swaps = 0
    for it in range(30000):
        if cur_err == 0:
            break
        tr_cur = {tr: Counter(get_combo(c) for c in reg_mons if c["tribe"] == tr) for tr in tribes}
        e = elems[it % len(elems)]
        pool = by_elem_non_ab[e]
        best_delta = 0
        best_pair = None
        for i in range(len(pool)):
            ca = pool[i]
            ta, ka = ca["tribe"], get_combo(ca)
            if tr_cur[ta][ka] <= target_tribe_combos[ta][ka] and best_delta < 0:
                continue
            for j in range(i + 1, len(pool)):
                cb = pool[j]
                tb, kb = cb["tribe"], get_combo(cb)
                if ta == tb or ka == kb:
                    continue
                old_e = (
                    abs(tr_cur[ta][ka] - target_tribe_combos[ta][ka])
                    + abs(tr_cur[ta][kb] - target_tribe_combos[ta][kb])
                    + abs(tr_cur[tb][ka] - target_tribe_combos[tb][ka])
                    + abs(tr_cur[tb][kb] - target_tribe_combos[tb][kb])
                )
                new_e = (
                    abs((tr_cur[ta][ka] - 1) - target_tribe_combos[ta][ka])
                    + abs((tr_cur[ta][kb] + 1) - target_tribe_combos[ta][kb])
                    + abs((tr_cur[tb][ka] + 1) - target_tribe_combos[tb][ka])
                    + abs((tr_cur[tb][kb] - 1) - target_tribe_combos[tb][kb])
                )
                d = new_e - old_e
                if d < best_delta:
                    best_delta = d
                    best_pair = (ca, cb)
                    if d <= -4:
                        break
            if best_delta <= -4:
                break
        if best_pair is not None:
            swap_ability_payload(best_pair[0], best_pair[1], p_by_id, ar_by_id)
            cur_err += best_delta
            step2_swaps += 1
        else:
            ca, cb = rng.sample(pool, 2)
            if ca["tribe"] != cb["tribe"] and get_combo(ca) != get_combo(cb):
                ta, ka = ca["tribe"], get_combo(ca)
                tb, kb = cb["tribe"], get_combo(cb)
                old_e = (
                    abs(tr_cur[ta][ka] - target_tribe_combos[ta][ka])
                    + abs(tr_cur[ta][kb] - target_tribe_combos[ta][kb])
                    + abs(tr_cur[tb][ka] - target_tribe_combos[tb][ka])
                    + abs(tr_cur[tb][kb] - target_tribe_combos[tb][kb])
                )
                new_e = (
                    abs((tr_cur[ta][ka] - 1) - target_tribe_combos[ta][ka])
                    + abs((tr_cur[ta][kb] + 1) - target_tribe_combos[ta][kb])
                    + abs((tr_cur[tb][ka] + 1) - target_tribe_combos[tb][ka])
                    + abs((tr_cur[tb][kb] - 1) - target_tribe_combos[tb][kb])
                )
                if new_e <= old_e:
                    swap_ability_payload(ca, cb, p_by_id, ar_by_id)
                    cur_err += (new_e - old_e)
                    step2_swaps += 1

    print(f"Monsters Step 2: {step2_swaps} same-Element non-AB swaps -> final Tribe skill-combo error = {cur_err}")
    assert cur_err == 0

    # --- FINAL STRICT VERIFICATION ---
    for e in elems:
        ec = [c for c in reg_mons if c["element"] == e]
        assert Counter(get_combo(c) for c in ec) == target_elem_combos[e]
        assert dict(Counter(int(c["tier_num"]) for c in ec if is_ab_card(c))) == TARGET_MON_AB_TIER
        for c in ec:
            if is_ab_card(c):
                ops = json.loads(c.get("v2_ops_json") or "{}")
                acts = ops.get("actives") or []
                assert len(ops.get("passives") or []) == 0 and len(acts) > 0 and all("stance" in str(a.get("kind", "")).lower() for a in acts)
    for tr in tribes:
        tc = [c for c in reg_mons if c["tribe"] == tr]
        assert Counter(get_combo(c) for c in tc) == target_tribe_combos[tr]
        assert dict(Counter(int(c["tier_num"]) for c in tc if is_ab_card(c))) == TARGET_MON_AB_TIER

    json.dump(u_data, open(U_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    json.dump(p_raw, open(P_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    json.dump(ar_raw, open(AR_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("ALL 1,500 CARDS SAVED & VERIFIED: ZERO PASSIVE/SKILL DRIFT!")


if __name__ == "__main__":
    main()
