"""Compute the ADD-ONLY-feasible ability table (pattern x tier) for regular non-A/B monsters, per Element.

Rules: no real ability is ever deleted. A payload (pattern) can only be upgraded by ADDING placeholder abilities
(pattern must be a superset). The table is chosen as close as possible to the designed table, then arranged over tiers
with simulated annealing (ability-count mean rising with tier, skill share rising 30%->~50%, no empty columns at T6/T7).
Writes Tools/_final_table_v2.json. Does NOT touch any card.
"""
import json
import math
import random
from collections import Counter, deque

U_PATH = r"d:\deck game\UnityGame\Assets\Resources\cards_10000.json"
OUT = r"d:\deck game\Tools\_final_table_v2.json"

NAMES = ["1P", "1A", "2P", "1P+1A", "2A", "2P+1A", "1P+2A", "2P+2A"]
PM = {"1P": (1, 0), "1A": (0, 1), "2P": (2, 0), "1P+1A": (1, 1), "2A": (0, 2), "2P+1A": (2, 1), "1P+2A": (1, 2), "2P+2A": (2, 2)}
NT = {1: 12, 2: 16, 3: 16, 4: 12, 5: 8, 6: 5, 7: 4}          # non-A/B regular monsters per element per tier
DESIRED = [14, 10, 14, 5, 6, 15, 4, 5]                          # designed pattern totals (sum 73)


def is_super(a, b):
    """pattern b can be obtained from payload a by only ADDING abilities."""
    return PM[b][0] >= PM[a][0] and PM[b][1] >= PM[a][1]


def feasible(cur, tgt):
    """max-flow: payload patterns -> target patterns through superset edges."""
    n = len(NAMES)
    S, T = 2 * n, 2 * n + 1
    cap = [[0] * (2 * n + 2) for _ in range(2 * n + 2)]
    for i, a in enumerate(NAMES):
        cap[S][i] = cur[i]
        for j, b in enumerate(NAMES):
            if is_super(a, b):
                cap[i][n + j] = 10 ** 6
    for j in range(n):
        cap[n + j][T] = tgt[j]
    flow = 0
    while True:
        par = {S: None}
        q = deque([S])
        while q and T not in par:
            u = q.popleft()
            for v in range(2 * n + 2):
                if cap[u][v] > 0 and v not in par:
                    par[v] = u
                    q.append(v)
        if T not in par:
            break
        v, f = T, 10 ** 9
        while par[v] is not None:
            f = min(f, cap[par[v]][v])
            v = par[v]
        v = T
        while par[v] is not None:
            cap[par[v]][v] -= f
            cap[v][par[v]] += f
            v = par[v]
        flow += f
    return flow == sum(tgt)


def current_pool():
    u = json.load(open(U_PATH, encoding="utf-8"))["cards"]
    pool = Counter()
    for c in u:
        if c.get("card_type") != "monster" or c.get("is_barrier") or c.get("is_evolving") or int(c["id"]) > 1470:
            continue
        o = json.loads(c.get("v2_ops_json") or "{}")
        acts = o.get("actives") or []
        if any("stance" in str(a.get("kind", "")).lower() for a in acts):
            continue
        p, a = len(o.get("passives") or []), len(acts)
        pool[(f"{p}P" if p else "") + ("+" if p and a else "") + (f"{a}A" if a else "")] += 1
    return [pool[n] // 10 for n in NAMES], pool


# Approved ability-count table (columns 1/2/3/4 abilities) per tier -- LOCKED by the user
CNT = {1: (7, 5, 0, 0), 2: (7, 6, 3, 0), 3: (5, 5, 6, 0), 4: (2, 4, 6, 0), 5: (1, 3, 2, 2), 6: (1, 1, 1, 2), 7: (1, 1, 1, 1)}
G = [sum(CNT[t][g] for t in CNT) for g in range(4)]          # 24, 25, 19, 5


def pick_totals(cur):
    """Pattern totals with group sizes fixed by CNT, skills total = 60 (60/40), add-only feasible, nearest to DESIRED."""
    cands = []
    for x in range(G[0] + 1):
        for y in range(G[1] + 1):
            for z in range(G[1] - y + 1):
                for w in range(G[2] + 1):
                    tg = [x, G[0] - x, y, z, G[1] - y - z, w, G[2] - w, G[3]]
                    sk = sum(tg[k] * PM[NAMES[k]][1] for k in range(8))
                    if sk != 60:
                        continue
                    d = sum(abs(a - b) for a, b in zip(tg, DESIRED))
                    cands.append((d, tg))
    cands.sort(key=lambda x: x[0])
    for d, tg in cands:
        if feasible(cur, tg):
            return tg
    raise RuntimeError("no feasible totals")


def arrange(tgt):
    """Per tier, group sizes are FIXED by CNT; choose the pattern inside each group (annealing) so that column totals = tgt."""
    groups = {0: [0, 1], 1: [2, 3, 4], 2: [5, 6], 3: [7]}
    fshare = {t: 0.30 + 0.035 * (t - 1) for t in NT}
    rng = random.Random(5)
    # initial: proportional fill
    R = {t: [0] * 8 for t in NT}
    rem = list(tgt)
    for g, ks in groups.items():
        for t in NT:
            for _ in range(CNT[t][g]):
                opts = [k for k in ks if rem[k] > 0]
                k = rng.choice(opts)
                R[t][k] += 1
                rem[k] -= 1
    assert all(r == 0 for r in rem), rem

    def cost(R):
        c = 0.0
        for t in NT:
            ab = sum(R[t][k] * sum(PM[NAMES[k]]) for k in range(8))
            sk = sum(R[t][k] * PM[NAMES[k]][1] for k in range(8))
            c += NT[t] * (sk / ab - fshare[t]) ** 2 * 8
            c += sum(max(0, R[t][k] - 0.45 * NT[t]) ** 2 for k in range(8)) * 0.6
            c += 0.3 * sum(1 for k in range(8) if R[t][k] == 0 and NT[t] >= 12 and k in (0, 1, 2, 3, 4))
        if R[1][0] > 3:
            c += 50 * (R[1][0] - 3)
        return c

    cur_c = cost(R)
    for it in range(150000):
        temp = 1.5 * (1 - it / 150000) + 0.01
        g = rng.choice([0, 1, 2])
        ks = groups[g]
        t1, t2 = rng.sample(list(NT), 2)
        k1, k2 = rng.sample(ks, 2)
        if R[t1][k1] == 0 or R[t2][k2] == 0:
            continue
        R[t1][k1] -= 1; R[t1][k2] += 1; R[t2][k2] -= 1; R[t2][k1] += 1
        nc = cost(R)
        if nc <= cur_c or rng.random() < math.exp((cur_c - nc) / temp):
            cur_c = nc
        else:
            R[t1][k1] += 1; R[t1][k2] -= 1; R[t2][k2] += 1; R[t2][k1] -= 1
    return R, cur_c


def main():
    cur, pool = current_pool()
    print("current pool per element :", dict(zip(NAMES, cur)))
    print("designed totals          :", dict(zip(NAMES, DESIRED)))
    tgt = pick_totals(cur)
    print("ADD-ONLY feasible totals :", dict(zip(NAMES, tgt)), " sum:", sum(tgt))
    R, c = arrange(tgt)
    print("\npattern  " + " ".join(f"T{t:<2}" for t in NT) + "  total")
    for k, n in enumerate(NAMES):
        print(f"{n:8s} " + " ".join(f"{R[t][k]:<3}" for t in NT) + f"  {sum(R[t][k] for t in NT)}")
    print("         " + " ".join(f"{NT[t]:<3}" for t in NT))
    pas, skl, abil = {}, {}, {}
    for t in NT:
        pas[t] = sum(R[t][k] * PM[NAMES[k]][0] for k in range(8))
        skl[t] = sum(R[t][k] * PM[NAMES[k]][1] for k in range(8))
        abil[t] = pas[t] + skl[t]
        cols = [sum(R[t][k] for k in range(8) if PM[NAMES[k]][0] + PM[NAMES[k]][1] == n_ab) for n_ab in (1, 2, 3, 4)]
        print(f"T{t}: n={NT[t]:2d} abilities={abil[t]:2d} (cols 1/2/3/4={cols}) P={pas[t]} S={skl[t]} {pas[t] / abil[t]:.0%}/{skl[t] / abil[t]:.0%}")
    TP, TS = sum(pas.values()), sum(skl.values())
    print(f"TOTAL abilities={TP + TS} P={TP} S={TS} -> {TP / (TP + TS):.1%}/{TS / (TP + TS):.1%}")
    added = (TP + TS) - sum(sum(PM[n]) * cur[i] for i, n in enumerate(NAMES))
    print("placeholders to add per element:", added, "-> whole game:", added * 10)
    json.dump({"tgt": tgt, "rows": {str(t): R[t] for t in NT}, "pas": [pas[t] for t in NT], "skl": [skl[t] for t in NT]},
              open(OUT, "w"), indent=1)


if __name__ == "__main__":
    main()
