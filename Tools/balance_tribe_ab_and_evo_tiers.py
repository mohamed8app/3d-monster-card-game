#!/usr/bin/env python3
r"""
Balances BOTH remaining Tribe-level dimensions simultaneously while keeping 100% of Elements intact:
  1. Regular A/B Monsters per Tribe: exact 7 per Tribe (via same-Element, same-Tier swaps) + restores any skill combo delta via same-Element non-A/B swaps.
  2. Evolving Monsters' Tiers per Tribe: exact T1=1, T2=2, T3=2, T4=2, T5=1 per Tribe (by swapping Tribe+VisualFamily assignments between the 5 new Evolving Monsters within the SAME Element!).

Synchronizes:
  1. d:\deck game\Arena_Lab_V2\data\cards_v2_2270.json
  2. d:\deck game\UnityGame\Assets\Resources\cards_10000.json
  3. d:\deck game\UnityGame\Assets\Resources\Data\cards_ar.json
"""
import copy
import json
import os
from collections import Counter

ROOT = r"d:\deck game"
V2_PATH = os.path.join(ROOT, "Arena_Lab_V2", "data", "cards_v2_2270.json")
C10_PATH = os.path.join(ROOT, "UnityGame", "Assets", "Resources", "cards_10000.json")
AR_PATH = os.path.join(ROOT, "UnityGame", "Assets", "Resources", "Data", "cards_ar.json")

ELEMENTS_ORDER = ["Fire", "Water", "Earth", "Air", "Electric", "Ice", "Nature", "Light", "Dark", "Desert"]
TRIBES_ORDER = ["Beasts", "Insects", "Warriors", "Giants", "Mages", "Demons", "Abyssals", "Undead", "Hybrids", "Celestials"]
TRIBE_AR_MAP = {
    "Beasts": "الوحوش", "Insects": "الحشرات", "Warriors": "المحاربون", "Giants": "العمالقة",
    "Mages": "السحرة", "Demons": "الشياطين", "Abyssals": "كائنات الهاوية",
    "Undead": "الموتى الأحياء", "Hybrids": "الهجائن", "Celestials": "السماويون",
}
ELEM_AR_MAP = {
    "Fire": "النار", "Water": "الماء", "Earth": "الأرض", "Air": "الهواء", "Electric": "الكهرباء",
    "Ice": "الجليد", "Nature": "الطبيعة", "Light": "النور", "Dark": "الظلام", "Desert": "الصحراء",
}
TARGET_SKILLS = {
    (0, 0): 0, (1, 0): 20, (0, 1): 9, (2, 0): 9, (0, 2): 10,
    (1, 1): 15, (2, 1): 9, (1, 2): 5, (2, 2): 3,
}
TARGET_EVO_TIERS = {1: 1, 2: 2, 3: 2, 4: 2, 5: 1}


def has_stance(card_v2: dict) -> bool:
    return any("stance" in str(a.get("kind", "")).lower() for a in card_v2.get("actives", []))


def swap_abilities(c1_v2: dict, c2_v2: dict, c10_by_id: dict, ar_by_id: dict) -> None:
    for key in ("passives", "actives", "p_cnt", "a_cnt"):
        c1_v2[key], c2_v2[key] = copy.deepcopy(c2_v2[key]), copy.deepcopy(c1_v2[key])

    c1_10 = c10_by_id[c1_v2["id"]]
    c2_10 = c10_by_id[c2_v2["id"]]
    for key in ("passives", "active_skills", "passives_text", "active_skill", "description"):
        if key in c1_10 and key in c2_10:
            c1_10[key], c2_10[key] = copy.deepcopy(c2_10[key]), copy.deepcopy(c1_10[key])

    v1_ops = json.loads(c1_10.get("v2_ops_json", "{}"))
    v2_ops = json.loads(c2_10.get("v2_ops_json", "{}"))
    v1_ops["passives"], v2_ops["passives"] = copy.deepcopy(c1_v2["passives"]), copy.deepcopy(c2_v2["passives"])
    v1_ops["actives"], v2_ops["actives"] = copy.deepcopy(c1_v2["actives"]), copy.deepcopy(c2_v2["actives"])
    c1_10["v2_ops_json"] = json.dumps(v1_ops, ensure_ascii=False)
    c2_10["v2_ops_json"] = json.dumps(v2_ops, ensure_ascii=False)

    ar1 = ar_by_id[c1_v2["id"]]
    ar2 = ar_by_id[c2_v2["id"]]
    ar1["desc"], ar2["desc"] = ar2["desc"], ar1["desc"]


def swap_evo_identity(c1_v2: dict, c2_v2: dict, c10_by_id: dict, ar_by_id: dict) -> None:
    """Swaps (tribe, visual_family, names) between two new Evolving Monsters in the SAME Element."""
    for key in ("tribe", "tribe_name", "visual_family_id", "visual_family", "visual_family_ar"):
        c1_v2[key], c2_v2[key] = c2_v2[key], c1_v2[key]

    for card in (c1_v2, c2_v2):
        cid = card["id"]
        elem = card["element_name"]
        tr = card["tribe_name"]
        vf_en = card["visual_family"]
        short_vf = vf_en.split("&")[0].strip().split(",")[0].strip()
        new_en = f"{elem} {short_vf} Evolver #{cid}"
        card["name"] = new_en
        card["evo_stages"][0]["name"] = f"Ascended {short_vf} #{cid}"
        card["evo_stages"][1]["name"] = f"Apex {short_vf} #{cid}"

        c10 = c10_by_id[cid]
        c10["name"] = new_en
        c10["tribe"] = tr
        c10["visualFamilyId"] = card["visual_family_id"]
        c10["visualFamily"] = vf_en
        c10["evo_stages_json"] = json.dumps({"stages": card["evo_stages"]}, ensure_ascii=False)

        ar = ar_by_id[cid]
        ar["en"] = new_en
        ar["name"] = f"متطور {TRIBE_AR_MAP[tr]} ({ELEM_AR_MAP[elem]}) #{cid}"


def main() -> None:
    with open(V2_PATH, "r", encoding="utf-8") as f:
        v2_data = json.load(f)
    with open(C10_PATH, "r", encoding="utf-8") as f:
        c10_data = json.load(f)
    with open(AR_PATH, "r", encoding="utf-8") as f:
        ar_data = json.load(f)

    c10_by_id = {c["id"]: c for c in c10_data["cards"]}
    ar_by_id = {c["id"]: c for c in ar_data["cards"]}

    mons = [
        c for c in v2_data["cards"]
        if c.get("type") == "monster" and not c.get("is_barrier") and not c.get("is_evolving") and c["id"] <= 1470
    ]
    new_evos = [c for c in v2_data["cards"] if c.get("type") == "monster" and c.get("is_evolving") and c["id"] <= 1470]
    all_evos = [c for c in v2_data["cards"] if c.get("type") == "monster" and c.get("is_evolving")]

    # --- PART 1A: Balance Regular A/B Monsters per Tribe (7 each) via same-Element, same-Tier swaps ---
    def ab_err() -> int:
        cnt = Counter(c["tribe_name"] for c in mons if has_stance(c))
        return sum(abs(cnt[tr] - 7) for tr in TRIBES_ORDER)

    ab_swaps = 0
    for _ in range(300):
        if ab_err() == 0:
            break
        cnt = Counter(c["tribe_name"] for c in mons if has_stance(c))
        best = None
        best_score = (-1, -1)
        for elem in ELEMENTS_ORDER:
            em = [c for c in mons if c["element_name"] == elem]
            ab_cards = [c for c in em if has_stance(c)]
            non_ab_cards = [c for c in em if not has_stance(c)]
            for c1 in ab_cards:
                t1 = c1["tribe_name"]
                for c2 in non_ab_cards:
                    t2 = c2["tribe_name"]
                    if t1 == t2 or int(c1["tier"]) != int(c2["tier"]):
                        continue
                    old_d = abs(cnt[t1] - 7) + abs(cnt[t2] - 7)
                    new_d = abs(cnt[t1] - 1 - 7) + abs(cnt[t2] + 1 - 7)
                    gain = old_d - new_d
                    if gain > 0:
                        # Prefer swapping with a (0,2) partner so skill combos don't even shift
                        same_sk = 1 if (int(c2["p_cnt"]), int(c2["a_cnt"])) == (0, 2) else 0
                        score = (gain, same_sk)
                        if score > best_score:
                            best_score = score
                            best = (c1, c2)
        assert best is not None, f"Stuck balancing Tribe A/B at err={ab_err()}"
        swap_abilities(best[0], best[1], c10_by_id, ar_by_id)
        ab_swaps += 1

    assert ab_err() == 0, f"A/B err remaining: {ab_err()}"

    # --- PART 1B: Restore any Tribe Skill/Passive combo deltas using strictly non-A/B same-Element swaps ---
    def skill_err() -> int:
        tot = 0
        for tr in TRIBES_ORDER:
            cnt = Counter((int(c["p_cnt"]), int(c["a_cnt"])) for c in mons if c["tribe_name"] == tr)
            tot += sum(abs(cnt[sk] - tv) for sk, tv in TARGET_SKILLS.items())
        return tot

    sk_swaps = 0
    for _ in range(500):
        if skill_err() == 0:
            break
        by_tr_sk = {tr: Counter((int(c["p_cnt"]), int(c["a_cnt"])) for c in mons if c["tribe_name"] == tr) for tr in TRIBES_ORDER}
        best = None
        best_gain = 0
        for elem in ELEMENTS_ORDER:
            em = [c for c in mons if c["element_name"] == elem and not has_stance(c)]
            for i in range(len(em)):
                c1 = em[i]
                t1, s1 = c1["tribe_name"], (int(c1["p_cnt"]), int(c1["a_cnt"]))
                for j in range(i + 1, len(em)):
                    c2 = em[j]
                    t2, s2 = c2["tribe_name"], (int(c2["p_cnt"]), int(c2["a_cnt"]))
                    if t1 == t2 or s1 == s2:
                        continue
                    old_d = (
                        abs(by_tr_sk[t1][s1] - TARGET_SKILLS[s1]) + abs(by_tr_sk[t1][s2] - TARGET_SKILLS[s2])
                        + abs(by_tr_sk[t2][s1] - TARGET_SKILLS[s1]) + abs(by_tr_sk[t2][s2] - TARGET_SKILLS[s2])
                    )
                    new_d = (
                        abs(by_tr_sk[t1][s1] - 1 - TARGET_SKILLS[s1]) + abs(by_tr_sk[t1][s2] + 1 - TARGET_SKILLS[s2])
                        + abs(by_tr_sk[t2][s1] + 1 - TARGET_SKILLS[s1]) + abs(by_tr_sk[t2][s2] - 1 - TARGET_SKILLS[s2])
                    )
                    gain = old_d - new_d
                    if gain > best_gain:
                        best_gain = gain
                        best = (c1, c2)
        assert best is not None, f"Stuck restoring Tribe skills at err={skill_err()}"
        swap_abilities(best[0], best[1], c10_by_id, ar_by_id)
        sk_swaps += 1

    assert skill_err() == 0, f"Skill err remaining: {skill_err()}"

    # --- PART 2: Balance Evolving Monsters' Tiers per Tribe (T1=1, T2=2, T3=2, T4=2, T5=1) ---
    # By Konig's Theorem, the 5-regular bipartite graph (10 Elements x 10 Tribes, 50 new evos)
    # decomposes into 5 disjoint perfect matchings — one exact matching for each Tier 1..5!
    edges_by_elem: dict[str, list[str]] = {
        e: [c["tribe_name"] for c in new_evos if c["element_name"] == e]
        for e in ELEMENTS_ORDER
    }
    remaining = {e: set(trs) for e, trs in edges_by_elem.items()}
    assigned_tier: dict[tuple[str, str], int] = {}

    for tier_val in (1, 2, 3, 4, 5):
        match_tr: dict[str, str] = {}

        def dfs(e: str, vis: set[str]) -> bool:
            for tr in sorted(remaining[e]):
                if tr in vis:
                    continue
                vis.add(tr)
                if tr not in match_tr or dfs(match_tr[tr], vis):
                    match_tr[tr] = e
                    return True
            return False

        for e in ELEMENTS_ORDER:
            assert dfs(e, set()), f"Perfect matching failed for Tier {tier_val}"
        for tr, e in match_tr.items():
            assigned_tier[(e, tr)] = tier_val
            remaining[e].remove(tr)

    # Now permute (tribe, visual_family) among the 5 new evos inside each Element to match assigned_tier!
    evo_swaps = 0
    for elem in ELEMENTS_ORDER:
        ee = [c for c in new_evos if c["element_name"] == elem]
        # Map current tribe -> target tier, and swap until every card has assigned_tier[(elem, card.tribe)] == card.tier
        for _ in range(10):
            wrong = [c for c in ee if assigned_tier[(elem, c["tribe_name"])] != int(c["tier"])]
            if not wrong:
                break
            c1 = wrong[0]
            want_t = assigned_tier[(elem, c1["tribe_name"])]
            c2 = next(c for c in ee if int(c["tier"]) == want_t)
            swap_evo_identity(c1, c2, c10_by_id, ar_by_id)
            evo_swaps += 1

    for tr in TRIBES_ORDER:
        cnt = Counter(int(c["tier"]) for c in all_evos if c["tribe_name"] == tr)
        assert all(cnt[t] == TARGET_EVO_TIERS[t] for t in range(1, 6)), f"{tr} evo tiers: {cnt}"

    with open(V2_PATH, "w", encoding="utf-8") as f:
        json.dump(v2_data, f, ensure_ascii=False, indent=2)
    with open(C10_PATH, "w", encoding="utf-8") as f:
        json.dump(c10_data, f, ensure_ascii=False, indent=2)
    with open(AR_PATH, "w", encoding="utf-8") as f:
        json.dump(ar_data, f, ensure_ascii=False, indent=2)

    print(f"DONE: ab_swaps={ab_swaps}, sk_swaps={sk_swaps}, evo_swaps={evo_swaps} — 0 ERRORS ACROSS ALL 10 TRIBES & 10 ELEMENTS!")


if __name__ == "__main__":
    main()
