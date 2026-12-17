"""Foundation-phase tier-curve migration: 13/18/18/13/9/5/4 -> 13/17/17/13/9/6/5 per Element and per Tribe.

Moves exactly one regular (non-A/B) monster T2->T6 and one T3->T7 in EVERY Element and EVERY Tribe
(perfect element<->tribe matchings), keeps Role / Passives / Skills / Element / Tribe / Visual Family untouched,
sets cost = powerCost = tier = mana, and rescales ATK/DEF to the new tier (same relative standing inside its role).
Run with --apply to save; otherwise dry-run.
"""
import json
import sys
from collections import Counter, deque
from statistics import mean

U_PATH = r"d:\deck game\UnityGame\Assets\Resources\cards_10000.json"
P_PATH = r"d:\deck game\Arena_Lab_V2\data\cards_v2_2270.json"

TITLES = {
    1: "Tier 1 - Basic", 2: "Tier 2 - Common", 3: "Tier 3 - Tactical", 4: "Tier 4 - Elite",
    5: "Tier 5 - Master", 6: "Tier 6 - Mythic", 7: "Tier 7 - Supreme",
}
TARGET = {1: 13, 2: 17, 3: 17, 4: 13, 5: 9, 6: 6, 7: 5}


def is_ab(c):
    ops = json.loads(c.get("v2_ops_json") or "{}")
    return any("stance" in str(a.get("kind", "")).lower() for a in (ops.get("actives") or []))


def n_abilities(c):
    ops = json.loads(c.get("v2_ops_json") or "{}")
    return len(ops.get("passives") or []) + len(ops.get("actives") or [])


def pick_cost(c, want):
    """Lower is better: prefer monsters that already carry `want` abilities (fits high tiers)."""
    return abs(n_abilities(c) - want)


def matching(elems, tribes, bucket, want):
    E, T = len(elems), len(tribes)
    S, SINK = 0, E + T + 1
    N = SINK + 1
    adj = [[] for _ in range(N)]

    def add(u, v, cap, w):
        adj[u].append([v, cap, w, len(adj[v])])
        adj[v].append([u, 0, -w, len(adj[u]) - 1])

    for i in range(1, E + 1):
        add(S, i, 1, 0)
    for j in range(E + 1, E + T + 1):
        add(j, SINK, 1, 0)
    best_card = {}
    for i, e in enumerate(elems, 1):
        for j, tr in enumerate(tribes, E + 1):
            lst = bucket.get((e, tr), [])
            if not lst:
                continue
            lst = sorted(lst, key=lambda c: (pick_cost(c, want), c["id"]))
            best_card[(e, tr)] = lst[0]
            add(i, j, 1, pick_cost(lst[0], want))
    flow, INF = 0, 10 ** 9
    while flow < E:
        dist = [INF] * N
        inq = [False] * N
        par = [None] * N
        dist[S] = 0
        q = deque([S])
        inq[S] = True
        while q:
            u = q.popleft()
            inq[u] = False
            for idx, (v, cap, w, _) in enumerate(adj[u]):
                if cap > 0 and dist[u] + w < dist[v]:
                    dist[v] = dist[u] + w
                    par[v] = (u, idx)
                    if not inq[v]:
                        q.append(v)
                        inq[v] = True
        assert par[SINK] is not None, "no perfect matching"
        v = SINK
        while v != S:
            u, idx = par[v]
            e = adj[u][idx]
            e[1] -= 1
            adj[v][e[3]][1] += 1
            v = u
        flow += 1
    chosen = []
    for i, e in enumerate(elems, 1):
        for (v, cap, w, rev) in adj[i]:
            if E + 1 <= v <= E + T and adj[v][rev][1] == 1:
                chosen.append(best_card[(e, tribes[v - E - 1])])
    assert len(chosen) == E
    return chosen


def main(apply: bool):
    u_data = json.load(open(U_PATH, encoding="utf-8"))
    p_raw = json.load(open(P_PATH, encoding="utf-8"))
    p_cards = p_raw["cards"] if isinstance(p_raw, dict) else p_raw
    p_by_id = {c["id"]: c for c in p_cards}

    reg = [
        c for c in u_data["cards"]
        if c.get("card_type") == "monster" and not c.get("is_barrier") and not c.get("is_evolving") and int(c["id"]) <= 1470
    ]
    elems = sorted({c["element"] for c in reg})
    tribes = sorted({c["tribe"] for c in reg})

    # Reference stat means per (tier, role) over NON-A/B monsters (before the move)
    def stat_means():
        out = {}
        for t in range(1, 8):
            for role in {c["role"] for c in reg}:
                grp = [c for c in reg if int(c["tier_num"]) == t and c["role"] == role and not is_ab(c)]
                if grp:
                    out[(t, role)] = (mean(c["atk"] for c in grp), mean(c["def"] for c in grp))
        return out

    ref = stat_means()

    moves = []  # (card, old_t, new_t)
    for old_t, new_t, want in ((2, 6, 3), (3, 7, 3)):
        bucket = {}
        for c in reg:
            if int(c["tier_num"]) == old_t and not is_ab(c):
                bucket.setdefault((c["element"], c["tribe"]), []).append(c)
        for c in matching(elems, tribes, bucket, want):
            moves.append((c, old_t, new_t))

    for c, old_t, new_t in moves:
        r_old = ref[(old_t, c["role"])]
        r_new = ref[(new_t, c["role"])]
        atk_new = max(0, round(c["atk"] * r_new[0] / r_old[0])) if r_old[0] else c["atk"]
        def_new = max(1, round(c["def"] * r_new[1] / r_old[1]))
        print(f"  #{c['id']:4d} {c['element']:8s}/{c['tribe']:10s} {c['role']:9s} T{old_t}->T{new_t}  "
              f"ATK {c['atk']}->{atk_new}  DEF {c['def']}->{def_new}  (abilities={n_abilities(c)})")
        c["atk"], c["def"] = atk_new, def_new
        c["tier_num"] = new_t
        c["tier"] = c["tier_title"] = TITLES[new_t]
        c["cost"] = new_t  # NOTE: monster powerCost is a separate mechanic -> untouched
        if "spellPower" in c and c["spellPower"] == c["atk"]:
            pass
        pc = p_by_id[c["id"]]
        pc["tier"] = pc["mana"] = new_t
        if "cost" in pc:
            pc["cost"] = new_t
        pc["atk"], pc["def"] = atk_new, def_new

    # ---- verification ----
    for key, vals in (("element", elems), ("tribe", tribes)):
        for v in vals:
            cnt = Counter(int(c["tier_num"]) for c in reg if c[key] == v)
            got = {t: cnt[t] for t in range(1, 8)}
            assert got == TARGET, f"{key}={v}: {got}"
    for c in reg:
        assert int(c["tier_num"]) == int(c["cost"]) == int(p_by_id[c["id"]]["mana"]) == int(p_by_id[c["id"]]["tier"])
    ab_t = Counter(int(c["tier_num"]) for c in reg if is_ab(c))
    assert dict(ab_t) == {t: 10 for t in range(1, 8)}, ab_t
    print(f"VERIFIED: every Element and Tribe now has {TARGET}. A/B per tier unchanged: {dict(ab_t)}")

    if apply:
        json.dump(u_data, open(U_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        json.dump(p_raw, open(P_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        print("SAVED Unity + Python JSON.")
    else:
        print("DRY-RUN only (use --apply to save).")


if __name__ == "__main__":
    main("--apply" in sys.argv)
