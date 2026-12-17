"""Applies the approved Add-Only Power Pyramid (Tables 1-5) to all 1,500 cards:
- Regular non-A/B Monsters (730): upgrades existing payloads by ADDING placeholder_passive / placeholder_skill (cost=99) ONLY (ZERO real abilities deleted!),
  assigns them inside each Element to hit the exact Tier x Pattern table (_final_table_v2.json),
  and uses strictly same-(Element, Tier) swaps to also equalize Tribe skill-combo totals across all 10 Tribes.
- Non-A/B Barriers (120): swaps ability payloads inside each Element so 2-passive barriers sit cleanly in T4 & T6 (1 each per Element).
- Syncs Unity cards_10000.json, Python cards_v2_2270.json, and Arabic cards_ar.json.
"""
import json
import math
import random
from collections import Counter, deque

U_PATH = r"d:\deck game\UnityGame\Assets\Resources\cards_10000.json"
P_PATH = r"d:\deck game\Arena_Lab_V2\data\cards_v2_2270.json"
AR_PATH = r"d:\deck game\UnityGame\Assets\Resources\Data\cards_ar.json"
TBL_PATH = r"d:\deck game\Tools\_final_table_v2.json"

NAMES = ["1P", "1A", "2P", "1P+1A", "2A", "2P+1A", "1P+2A", "2P+2A"]
PM = {"1P": (1, 0), "1A": (0, 1), "2P": (2, 0), "1P+1A": (1, 1), "2A": (0, 2), "2P+1A": (2, 1), "1P+2A": (1, 2), "2P+2A": (2, 2)}

PH_PASSIVE_OP = {"kind": "placeholder_passive", "v1": 0}
PH_PASSIVE_EN = "Placeholder Passive (Needs Design): No effect yet."
PH_PASSIVE_AR = "باسف نائب (يحتاج تصميم): بدون تأثير حالياً."

PH_SKILL_OP = {"kind": "placeholder_skill", "cost": 99, "v1": 0}
PH_SKILL_EN = "[99 Mana] Placeholder Skill (Needs Design): No effect yet."
PH_SKILL_AR = "[99 مانا] سكيل نائب (يحتاج تصميم): بدون تأثير حالياً."


def is_ab(c: dict) -> bool:
    ops = json.loads(c.get("v2_ops_json") or "{}")
    return any("stance" in str(a.get("kind", "")).lower() for a in (ops.get("actives") or []))


def get_pa(c: dict) -> tuple[int, int]:
    ops = json.loads(c.get("v2_ops_json") or "{}")
    return (len(ops.get("passives") or []), len(ops.get("actives") or []))


def pa_name(p: int, a: int) -> str:
    return (f"{p}P" if p else "") + ("+" if p and a else "") + (f"{a}A" if a else "")


def upgrade_card_with_placeholders(c: dict, pc: dict, arc: dict | None, add_p: int, add_a: int) -> None:
    if add_p == 0 and add_a == 0:
        return
    ops = json.loads(c.get("v2_ops_json") or "{}")
    ps = list(ops.get("passives") or [])
    acs = list(ops.get("actives") or [])
    u_ps = list(c.get("passives") or [])
    u_acs = list(c.get("active_skills") or [])

    for _ in range(add_p):
        ps.append(dict(PH_PASSIVE_OP))
        u_ps.append(PH_PASSIVE_EN)
    for _ in range(add_a):
        acs.append(dict(PH_SKILL_OP))
        u_acs.append(PH_SKILL_EN)

    ops["passives"] = ps
    ops["actives"] = acs
    c["v2_ops_json"] = json.dumps(ops, ensure_ascii=False)
    c["passives"] = u_ps
    c["active_skills"] = u_acs
    c["passives_text"] = " | ".join(u_ps) if u_ps else "None"
    c["active_skill"] = " | ".join(u_acs) if u_acs else "None"

    # Rebuild description cleanly
    desc_parts = []
    if u_ps:
        desc_parts.append("Passives: " + " | ".join(u_ps))
    if u_acs:
        desc_parts.append("Actives: " + " | ".join(u_acs))
    c["description"] = " ".join(desc_parts)

    # Python card
    pc["passives"] = [dict(x) for x in ps]
    pc["actives"] = [dict(x) for x in acs]
    pc["p_cnt"] = len(ps)
    pc["a_cnt"] = len(acs)
    if "v2_ops" in pc:
        pc["v2_ops"] = dict(ops)

    # Arabic card
    if arc is not None:
        ar_desc = str(arc.get("desc") or "")
        for _ in range(add_p):
            if "القدرات الكامنة:" in ar_desc:
                ar_desc = ar_desc.replace("القدرات الكامنة:\n", f"القدرات الكامنة:\n• {PH_PASSIVE_AR}\n", 1)
            else:
                ar_desc = f"القدرات الكامنة:\n{PH_PASSIVE_AR}\n" + ar_desc
        for _ in range(add_a):
            if "المهارات النشطة:" in ar_desc:
                ar_desc = ar_desc + f"\n• {PH_SKILL_AR}"
            else:
                ar_desc = (ar_desc + "\n" if ar_desc else "") + f"المهارات النشطة:\n{PH_SKILL_AR}"
        arc["desc"] = ar_desc.strip()


def swap_payload(a: dict, b: dict, p_by_id: dict, ar_by_id: dict) -> None:
    for f in ("v2_ops_json", "passives_text", "active_skill", "passives", "active_skills", "description", "powerCost"):
        if f in a or f in b:
            a[f], b[f] = b.get(f), a.get(f)
    pa, pb = p_by_id[a["id"]], p_by_id[b["id"]]
    for f in ("passives", "actives", "p_cnt", "a_cnt", "v2_ops", "active_skill", "passives_text", "description"):
        if f in pa or f in pb:
            pa[f], pb[f] = pb.get(f), pa.get(f)
    if a["id"] in ar_by_id and b["id"] in ar_by_id:
        ara, arb = ar_by_id[a["id"]], ar_by_id[b["id"]]
        for f in ("desc", "description", "passives_text", "active_skill", "passives", "active_skills"):
            if f in ara or f in arb:
                ara[f], arb[f] = arb.get(f), ara.get(f)


def match_upgrades(cards_e: list[dict], target_counts: dict[str, int]) -> list[tuple[dict, str]]:
    """Min-cost flow matching existing cards in an Element to target patterns (superset edges only; cost = placeholders added)."""
    n_c = len(cards_e)
    n_p = len(NAMES)
    S = 0
    P_OFF = 1 + n_c
    SINK = P_OFF + n_p
    N = SINK + 1
    adj: list[list[list]] = [[] for _ in range(N)]

    def add(u, v, cap, w):
        adj[u].append([v, cap, w, len(adj[v])])
        adj[v].append([u, 0, -w, len(adj[u]) - 1])

    for i, c in enumerate(cards_e, 1):
        add(S, i, 1, 0)
        cp, ca = get_pa(c)
        for j, pname in enumerate(NAMES):
            tp, ta = PM[pname]
            if tp >= cp and ta >= ca:
                w = (tp - cp) + (ta - ca)
                add(i, P_OFF + j, 1, w)
    for j, pname in enumerate(NAMES):
        if target_counts[pname] > 0:
            add(P_OFF + j, SINK, target_counts[pname], 0)

    flow = 0
    INF = 10**9
    while flow < n_c:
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
        assert par[SINK] is not None, f"Flow failed at {flow}/{n_c}"
        v = SINK
        while v != S:
            u, idx = par[v]
            e = adj[u][idx]
            e[1] -= 1
            adj[v][e[3]][1] += 1
            v = u
        flow += 1

    res = []
    for i, c in enumerate(cards_e, 1):
        for (v, cap, w, rev) in adj[i]:
            if P_OFF <= v < SINK and adj[v][rev][1] == 1:
                res.append((c, NAMES[v - P_OFF]))
                break
    assert len(res) == n_c
    return res


def main() -> None:
    tbl = json.load(open(TBL_PATH, encoding="utf-8"))
    std_combo_mat = {int(t): {NAMES[i]: int(tbl["rows"][t][i]) for i in range(8)} for t in tbl["rows"]}
    target_elem_totals = {NAMES[i]: int(tbl["tgt"][i]) for i in range(8)}

    u_data = json.load(open(U_PATH, encoding="utf-8"))
    p_raw = json.load(open(P_PATH, encoding="utf-8"))
    p_cards = p_raw["cards"] if isinstance(p_raw, dict) else p_raw
    p_by_id = {c["id"]: c for c in p_cards}

    ar_raw = json.load(open(AR_PATH, encoding="utf-8"))
    ar_cards = ar_raw["cards"] if isinstance(ar_raw, dict) and "cards" in ar_raw else ar_raw
    ar_by_id = {int(c["id"]): c for c in ar_cards}

    reg_non_ab = [
        c for c in u_data["cards"]
        if c.get("card_type") == "monster" and not c.get("is_barrier") and not c.get("is_evolving") and int(c["id"]) <= 1470 and not is_ab(c)
    ]
    bars_non_ab = [
        c for c in u_data["cards"]
        if c.get("card_type") == "monster" and c.get("is_barrier") and not is_ab(c)
    ]
    elems = sorted({c["element"] for c in reg_non_ab})
    tribes = sorted({c["tribe"] for c in reg_non_ab})

    # --- PART A: Barriers (move 2-passive barriers to T4 & T6 via same-Element swaps) ---
    bar_swaps = 0
    for e in elems:
        eb = [c for c in bars_non_ab if c["element"] == e]
        want_2p_tiers = [4, 6]
        cur_2p = [c for c in eb if get_pa(c)[0] >= 2]
        assert len(cur_2p) == 2
        # Place one 2P in T4 and one 2P in T6
        for tgt_t in want_2p_tiers:
            if any(int(c["tier_num"]) == tgt_t and get_pa(c)[0] >= 2 for c in eb):
                continue
            donor = next(c for c in eb if get_pa(c)[0] >= 2 and int(c["tier_num"]) not in want_2p_tiers)
            recv = next(c for c in eb if int(c["tier_num"]) == tgt_t and get_pa(c)[0] == 1)
            swap_payload(donor, recv, p_by_id, ar_by_id)
            bar_swaps += 1
    print(f"PART A (Barriers): {bar_swaps} same-Element swaps -> all 10 Elements now have 2P Barriers at T4 & T6.")

    # --- PART B: Regular Non-A/B Monsters — Add-Only Placeholders per Element ---
    tot_add_p = tot_add_a = 0
    for e in elems:
        ec = [c for c in reg_non_ab if c["element"] == e]
        assignments = match_upgrades(ec, target_elem_totals)
        for c, tgt_pat in assignments:
            cp, ca = get_pa(c)
            tp, ta = PM[tgt_pat]
            dp, da = tp - cp, ta - ca
            assert dp >= 0 and da >= 0
            if dp > 0 or da > 0:
                upgrade_card_with_placeholders(c, p_by_id[c["id"]], ar_by_id.get(c["id"]), dp, da)
                tot_add_p += dp
                tot_add_a += da
    print(f"PART B (Placeholders added): +{tot_add_p} placeholder_passive, +{tot_add_a} placeholder_skill (total={tot_add_p + tot_add_a}, ZERO deleted).")

    # --- PART C: Rearrange payloads INSIDE each Element to match std_combo_mat[tier][pat] exactly ---
    tier_swaps = 0
    for e in elems:
        ec = [c for c in reg_non_ab if c["element"] == e]
        # Build desired multiset of patterns per tier for this element
        # For each tier, identify surplus cards (pattern not needed in this tier) and deficit slots
        # Simple exact swap: assign a target pattern to each card in tier t according to std_combo_mat[t]
        by_t = {t: [c for c in ec if int(c["tier_num"]) == t] for t in range(1, 8)}
        desired_pat: dict[int, str] = {}
        for t in range(1, 8):
            need = Counter(std_combo_mat[t])
            unassigned = []
            # Keep cards already matching a needed pattern in tier t!
            for c in by_t[t]:
                pn = pa_name(*get_pa(c))
                if need[pn] > 0:
                    desired_pat[c["id"]] = pn
                    need[pn] -= 1
                else:
                    unassigned.append(c)
            rem_pats = []
            for pn, cnt in need.items():
                rem_pats.extend([pn] * cnt)
            assert len(unassigned) == len(rem_pats)
            for c, pn in zip(unassigned, rem_pats):
                desired_pat[c["id"]] = pn

        # Resolve permutation via swaps inside Element e
        while True:
            wrong = [c for c in ec if pa_name(*get_pa(c)) != desired_pat[c["id"]]]
            if not wrong:
                break
            ca = wrong[0]
            want_p = desired_pat[ca["id"]]
            # Find another wrong card currently holding want_p (prefer one that wants ca's current pattern!)
            ca_cur = pa_name(*get_pa(ca))
            cb = next((x for x in wrong[1:] if pa_name(*get_pa(x)) == want_p and desired_pat[x["id"]] == ca_cur), None)
            if cb is None:
                cb = next(x for x in wrong[1:] if pa_name(*get_pa(x)) == want_p)
            swap_payload(ca, cb, p_by_id, ar_by_id)
            tier_swaps += 1
    print(f"PART C (Element Tier x Pattern alignment): {tier_swaps} same-Element swaps -> ALL 10 Elements match std_combo_mat 100%.")

    # --- PART D: Equalize Tribe skill-combo totals using STRICTLY same-(Element, Tier) swaps ---
    # Swapping two cards in the SAME Element AND SAME Tier keeps std_combo_mat 100% UNCHANGED!
    target_tribe = Counter(target_elem_totals)

    def tribe_err() -> int:
        err = 0
        for tr in tribes:
            cur = Counter(pa_name(*get_pa(c)) for c in reg_non_ab if c["tribe"] == tr)
            for pn in NAMES:
                err += abs(cur[pn] - target_tribe[pn])
        return err

    buckets = []
    for e in elems:
        for t in range(1, 8):
            lst = [c for c in reg_non_ab if c["element"] == e and int(c["tier_num"]) == t]
            if len(lst) >= 2:
                buckets.append(lst)

    cur_e = tribe_err()
    print(f"PART D: Initial Tribe skill-combo L1 error = {cur_e}")
    rng = random.Random(77)
    tr_counts = {tr: Counter(pa_name(*get_pa(c)) for c in reg_non_ab if c["tribe"] == tr) for tr in tribes}
    d_swaps = 0
    for it in range(120000):
        if cur_e == 0:
            break
        pool = buckets[it % len(buckets)]
        # Try best swap in this (Element, Tier) bucket
        best_d = 0
        best_pair = None
        for i in range(len(pool)):
            ca = pool[i]
            ta, ka = ca["tribe"], pa_name(*get_pa(ca))
            for j in range(i + 1, len(pool)):
                cb = pool[j]
                tb, kb = cb["tribe"], pa_name(*get_pa(cb))
                if ta == tb or ka == kb:
                    continue
                old_v = (
                    abs(tr_counts[ta][ka] - target_tribe[ka])
                    + abs(tr_counts[ta][kb] - target_tribe[kb])
                    + abs(tr_counts[tb][ka] - target_tribe[ka])
                    + abs(tr_counts[tb][kb] - target_tribe[kb])
                )
                new_v = (
                    abs((tr_counts[ta][ka] - 1) - target_tribe[ka])
                    + abs((tr_counts[ta][kb] + 1) - target_tribe[kb])
                    + abs((tr_counts[tb][ka] + 1) - target_tribe[ka])
                    + abs((tr_counts[tb][kb] - 1) - target_tribe[kb])
                )
                d = new_v - old_v
                if d < best_d:
                    best_d = d
                    best_pair = (ca, cb, ta, ka, tb, kb)
        if best_pair is not None:
            ca, cb, ta, ka, tb, kb = best_pair
            swap_payload(ca, cb, p_by_id, ar_by_id)
            tr_counts[ta][ka] -= 1; tr_counts[ta][kb] += 1
            tr_counts[tb][ka] += 1; tr_counts[tb][kb] -= 1
            cur_e += best_d
            d_swaps += 1
        else:
            # Neutral random escape move inside a random bucket
            rp = rng.choice(buckets)
            ca, cb = rng.sample(rp, 2)
            ta, ka = ca["tribe"], pa_name(*get_pa(ca))
            tb, kb = cb["tribe"], pa_name(*get_pa(cb))
            if ta != tb and ka != kb:
                old_v = (
                    abs(tr_counts[ta][ka] - target_tribe[ka])
                    + abs(tr_counts[ta][kb] - target_tribe[kb])
                    + abs(tr_counts[tb][ka] - target_tribe[ka])
                    + abs(tr_counts[tb][kb] - target_tribe[kb])
                )
                new_v = (
                    abs((tr_counts[ta][ka] - 1) - target_tribe[ka])
                    + abs((tr_counts[ta][kb] + 1) - target_tribe[kb])
                    + abs((tr_counts[tb][ka] + 1) - target_tribe[ka])
                    + abs((tr_counts[tb][kb] - 1) - target_tribe[kb])
                )
                if new_v <= old_v:
                    swap_payload(ca, cb, p_by_id, ar_by_id)
                    tr_counts[ta][ka] -= 1; tr_counts[ta][kb] += 1
                    tr_counts[tb][ka] += 1; tr_counts[tb][kb] -= 1
                    cur_e += (new_v - old_v)
                    d_swaps += 1
    print(f"PART D complete: {d_swaps} same-(Element, Tier) swaps -> final Tribe skill-combo error = {cur_e}")
    assert cur_e == 0, f"Tribe error did not reach 0: {cur_e}"

    # --- FINAL VERIFICATION ---
    for e in elems:
        for t in range(1, 8):
            got = Counter(pa_name(*get_pa(c)) for c in reg_non_ab if c["element"] == e and int(c["tier_num"]) == t)
            for pn in NAMES:
                assert got[pn] == std_combo_mat[t][pn], f"Elem {e} T{t} {pn}: {got[pn]} vs {std_combo_mat[t][pn]}"
    for tr in tribes:
        got = Counter(pa_name(*get_pa(c)) for c in reg_non_ab if c["tribe"] == tr)
        assert got == target_tribe, f"Tribe {tr}: {got}"

    json.dump(u_data, open(U_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    json.dump(p_raw, open(P_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    json.dump(ar_raw, open(AR_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("ALL 3 JSON FILES SAVED & 100% VERIFIED!")


if __name__ == "__main__":
    main()
