import json
import os
import random
from collections import Counter, deque

U_PATH = r"d:\deck game\UnityGame\Assets\Resources\cards_10000.json"
P_PATH = r"d:\deck game\Arena_Lab_V2\data\cards_v2_2270.json"
AR_PATH = r"d:\deck game\UnityGame\Assets\Resources\Data\cards_ar.json"

TARGET_AB_TIER = {4: 3, 5: 2, 6: 2}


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
            va = a.get(f)
            vb = b.get(f)
            a[f], b[f] = vb, va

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


def solve_tier_assignment(elems: list[str], tribes: list[str], bucket: dict[tuple[str, str], list[dict]], k: int) -> dict[tuple[str, str], int]:
    """Max-flow assignment: each elem sends k, each tribe receives k, edge (e, tr) cap = len(bucket[(e, tr)])."""
    # Nodes: 0 = S, 1..E = elems, E+1..E+T = tribes, E+T+1 = T_sink
    E = len(elems)
    T = len(tribes)
    S = 0
    SINK = E + T + 1
    N = SINK + 1
    cap = [[0] * N for _ in range(N)]
    cost = [[0] * N for _ in range(N)]

    for i, e in enumerate(elems, 1):
        cap[S][i] = k
    for j, tr in enumerate(tribes, E + 1):
        cap[j][SINK] = k

    # Split each (e, tr) capacity into existing AB (cost 0), existing 0P+1A non-AB (cost 1), others (cost 5)
    # Using parallel edges via adjacency list for min-cost max-flow
    adj: list[list[list]] = [[] for _ in range(N)]

    def add_edge(u: int, v: int, c: int, w: int):
        adj[u].append([v, c, w, len(adj[v])])
        adj[v].append([u, 0, -w, len(adj[u]) - 1])

    for i in range(1, E + 1):
        add_edge(S, i, k, 0)
    for j in range(E + 1, E + T + 1):
        add_edge(j, SINK, k, 0)

    for i, e in enumerate(elems, 1):
        for j, tr in enumerate(tribes, E + 1):
            lst = bucket.get((e, tr), [])
            n_ab = sum(1 for c in lst if is_ab_card(c))
            n_01 = sum(1 for c in lst if not is_ab_card(c) and get_combo(c) == (0, 1))
            n_oth = len(lst) - n_ab - n_01
            if n_ab > 0:
                add_edge(i, j, n_ab, 0)
            if n_01 > 0:
                add_edge(i, j, n_01, 1)
            if n_oth > 0:
                add_edge(i, j, n_oth, 5)

    total_flow = 0
    INF = 10**9
    while total_flow < E * k:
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
        assert parent[SINK] is not None, f"Flow stuck at {total_flow}/{E*k}"
        # Augment 1 unit
        v = SINK
        while v != S:
            u, idx = parent[v]
            edge = adj[u][idx]
            edge[1] -= 1
            adj[v][edge[3]][1] += 1
            v = u
        total_flow += 1

    assign: dict[tuple[str, str], int] = {}
    for i, e in enumerate(elems, 1):
        for edge in adj[i]:
            v, c_rem, w, rev_idx = edge
            if E + 1 <= v <= E + T:
                used = adj[v][rev_idx][1]
                if used > 0:
                    tr = tribes[v - E - 1]
                    assign[(e, tr)] = assign.get((e, tr), 0) + used
    return assign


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
    elems = sorted({c["element"] for c in reg_mons})
    tribes = sorted({c["tribe"] for c in reg_mons})
    assert len(elems) == 10 and len(tribes) == 10

    # Record original target tribe skill-combo distribution (must stay identical!)
    target_tribe_combos = {tr: Counter(get_combo(c) for c in reg_mons if c["tribe"] == tr) for tr in tribes}
    target_elem_combos = {e: Counter(get_combo(c) for c in reg_mons if c["element"] == e) for e in elems}

    # Step 1: For each tier 4, 5, 6, assign exact k AB slots per Element and per Tribe
    step1_swaps = 0
    for t, k in TARGET_AB_TIER.items():
        bucket: dict[tuple[str, str], list[dict]] = {}
        for c in reg_mons:
            if int(c["tier_num"]) == t:
                bucket.setdefault((c["element"], c["tribe"]), []).append(c)

        assign = solve_tier_assignment(elems, tribes, bucket, k)

        # Within each Element at tier t, swap AB cards out of surplus tribes and into deficit tribes
        for e in elems:
            surplus_ab: list[dict] = []
            deficit_non_ab: list[dict] = []
            for tr in tribes:
                lst = bucket.get((e, tr), [])
                want = assign.get((e, tr), 0)
                cur_ab = [c for c in lst if is_ab_card(c)]
                cur_non = [c for c in lst if not is_ab_card(c)]
                # Prefer non-AB cards that already have (0,1) combo so zero skill-combo disturbance!
                cur_non.sort(key=lambda c: (0 if get_combo(c) == (0, 1) else 1, c["id"]))
                if len(cur_ab) > want:
                    surplus_ab.extend(cur_ab[want:])
                elif len(cur_ab) < want:
                    need = want - len(cur_ab)
                    deficit_non_ab.extend(cur_non[:need])
            assert len(surplus_ab) == len(deficit_non_ab), f"Elem {e} T{t} mismatch: {len(surplus_ab)} vs {len(deficit_non_ab)}"
            for ca, cb in zip(surplus_ab, deficit_non_ab):
                swap_ability_payload(ca, cb, p_by_id, ar_by_id)
                step1_swaps += 1

    print(f"Step 1 complete: {step1_swaps} same-(Element, Tier) A/B swaps.")

    # Step 2: Repair any Tribe skill-combo drift using strictly same-Element non-AB swaps!
    # Notice: swapping two non-AB cards in the SAME Element preserves:
    # - ALL Element skill-combo counts
    # - ALL Element & Tribe A/B counts and A/B Tier counts
    # - ALL Element & Tribe Tier counts, Roles, Visual Families, Mana!
    def tribe_combo_err() -> int:
        err = 0
        for tr in tribes:
            cur = Counter(get_combo(c) for c in reg_mons if c["tribe"] == tr)
            tgt = target_tribe_combos[tr]
            for k_c in set(cur.keys()) | set(tgt.keys()):
                err += abs(cur[k_c] - tgt[k_c])
        return err

    rng = random.Random(42)
    by_elem_non_ab = {e: [c for c in reg_mons if c["element"] == e and not is_ab_card(c)] for e in elems}
    cur_err = tribe_combo_err()
    print(f"Initial Tribe skill-combo L1 error after Step 1: {cur_err}")

    step2_swaps = 0
    for it in range(20000):
        if cur_err == 0:
            break
        # Find a tribe with a surplus combo
        tr_cur = {tr: Counter(get_combo(c) for c in reg_mons if c["tribe"] == tr) for tr in tribes}
        # Try greedy best swap inside a random element
        e = elems[it % len(elems)]
        pool = by_elem_non_ab[e]
        best_delta = 0
        best_pair = None
        for i in range(len(pool)):
            ca = pool[i]
            ta, ka = ca["tribe"], get_combo(ca)
            # Only consider if ta has surplus of ka OR we try all pairs in this element (pool size ~73 -> ~2600 pairs)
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
            # Random neutral same-element swap to escape plateau if needed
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

    print(f"Step 2 complete: {step2_swaps} same-Element non-AB swaps -> final Tribe skill-combo error = {cur_err}")
    assert cur_err == 0, f"Could not zero tribe combo error: {cur_err}"

    # Verify ALL invariants before saving!
    for e in elems:
        e_cards = [c for c in reg_mons if c["element"] == e]
        assert Counter(get_combo(c) for c in e_cards) == target_elem_combos[e]
        ab_t = Counter(int(c["tier_num"]) for c in e_cards if is_ab_card(c))
        assert dict(ab_t) == TARGET_AB_TIER, f"Elem {e} AB tiers: {ab_t}"
    for tr in tribes:
        tr_cards = [c for c in reg_mons if c["tribe"] == tr]
        assert Counter(get_combo(c) for c in tr_cards) == target_tribe_combos[tr]
        ab_t = Counter(int(c["tier_num"]) for c in tr_cards if is_ab_card(c))
        assert dict(ab_t) == TARGET_AB_TIER, f"Tribe {tr} AB tiers: {ab_t}"

    json.dump(u_data, open(U_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    json.dump(p_raw, open(P_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    json.dump(ar_raw, open(AR_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("ALL SAVED & VERIFIED 100% PERFECT!")


if __name__ == "__main__":
    main()
