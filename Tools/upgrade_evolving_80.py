#!/usr/bin/env python3
r"""
Upgrades Evolving Monsters from 30 -> 80 (1 per Visual Sub-Faction, 8 per Element, 8 per Tribe)
by converting 50 non-A/B Barriers (5 per Element: T1, T2, T3, T4, T5) into 50 new Evolving Monsters.
Total card count stays strictly 1,500:
  - 800 Regular Monsters (100% UNTOUCHED)
  - 150 Barriers (15/element: T1=3, T2=3, T3=3, T4=2, T5=2, T6=1, T7=1; 3 A/B barriers in T4/T5/T6 UNTOUCHED; 12 non-A/B balanced 0P=0, 1P=10, 2P=2)
  - 80 Evolving Monsters (8/element: T1=1, T2=2, T3=2, T4=2, T5=1; 8/tribe; 1 per every single one of the 80 Visual Sub-Factions!)
  - 5 Evolving Monsters upgraded with the new 'blood_siphon' passive (heals monster's OWN DEF by % of combat damage dealt, instead of Leader HP).

Synchronizes:
  1. d:\deck game\Arena_Lab_V2\data\cards_v2_2270.json
  2. d:\deck game\UnityGame\Assets\Resources\cards_10000.json
  3. d:\deck game\UnityGame\Assets\Resources\Data\cards_ar.json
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
TRIBES_ORDER = ["Beasts", "Insects", "Warriors", "Giants", "Mages", "Demons", "Abyssals", "Undead", "Hybrids", "Celestials"]
TRIBE_ID_MAP = {
    "Celestials": 0, "Demons": 1, "Undead": 2, "Mages": 3, "Warriors": 4,
    "Abyssals": 5, "Giants": 6, "Hybrids": 7, "Beasts": 8, "Insects": 9,
}
TRIBE_AR_MAP = {
    "Beasts": "الوحوش", "Insects": "الحشرات", "Warriors": "المحاربون", "Giants": "العمالقة",
    "Mages": "السحرة", "Demons": "الشياطين", "Abyssals": "كائنات الهاوية",
    "Undead": "الموتى الأحياء", "Hybrids": "الهجائن", "Celestials": "السماويون",
}
ELEM_AR_MAP = {
    "Fire": "النار", "Water": "الماء", "Earth": "الأرض", "Air": "الهواء", "Electric": "الكهرباء",
    "Ice": "الجليد", "Nature": "الطبيعة", "Light": "النور", "Dark": "الظلام", "Desert": "الصحراء",
}
ROLE_ID_MAP = {"Attacker": 0, "Assassin": 1, "Defender": 2, "Barrier": 3, "Support": 4, "Disruptor": 5}
ROLE_AR_MAP = {"Attacker": "مهاجم", "Assassin": "مغتال", "Defender": "مدافع", "Support": "دعم", "Disruptor": "معطّل"}
TIER_TITLES = {
    1: "Tier 1 - Initiate",
    2: "Tier 2 - Advanced",
    3: "Tier 3 - Elite",
    4: "Tier 4 - Heroic",
    5: "Tier 5 - Mythic",
}

# Balanced Stage 1 / Stage 2 / Stage 3 (ATK, DEF) by Tier
EVO_STAT_CURVE = {
    1: ((4, 16),  (7, 22),  (10, 30)),
    2: ((6, 20),  (9, 27),  (13, 38)),
    3: ((9, 24),  (13, 32), (18, 44)),
    4: ((12, 28), (16, 38), (22, 52)),
    5: ((15, 32), (20, 42), (27, 58)),
}


def has_stance(card_v2: dict) -> bool:
    return any("stance" in str(a.get("kind", "")).lower() for a in card_v2.get("actives", []))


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

    # 1. Extract the 8 canonical visual sub-factions per Tribe from the 800 regular monsters
    subfactions: dict[str, list[tuple[int, str, str]]] = {}
    for tr in TRIBES_ORDER:
        seen: dict[str, tuple[int, str]] = {}
        for c in v2_data["cards"]:
            if c.get("type") == "monster" and not c.get("is_barrier") and not c.get("is_evolving") and c.get("tribe_name") == tr:
                vf_en = c.get("visual_family", "")
                if vf_en and vf_en not in seen:
                    seen[vf_en] = (int(c.get("visual_family_id", 0)), c.get("visual_family_ar", vf_en))
        items = sorted([(vid, vf_en, vf_ar) for vf_en, (vid, vf_ar) in seen.items()], key=lambda x: (x[0], x[1]))
        assert len(items) == 8, f"{tr} has {len(items)} subfactions"
        subfactions[tr] = items

    # 2. Assign visual_family to the existing 30 Evolving Monsters (first 3 sub-factions of each Tribe)
    existing_evos = [c for c in v2_data["cards"] if c.get("type") == "monster" and c.get("is_evolving")]
    assert len(existing_evos) == 30, f"Expected 30 existing evos, got {len(existing_evos)}"

    used_elem_tribes: dict[str, set[str]] = {e: set() for e in ELEMENTS_ORDER}
    tribe_next_sf_idx: dict[str, int] = {t: 0 for t in TRIBES_ORDER}

    for ev in existing_evos:
        tr = ev["tribe_name"]
        en = ev["element_name"]
        used_elem_tribes[en].add(tr)
        sf_idx = tribe_next_sf_idx[tr]
        tribe_next_sf_idx[tr] += 1
        vid, vf_en, vf_ar = subfactions[tr][sf_idx]
        ev["visual_family_id"] = vid
        ev["visual_family"] = vf_en
        ev["visual_family_ar"] = vf_ar
        c10 = c10_by_id[ev["id"]]
        c10["visualFamilyId"] = vid
        c10["visualFamily"] = vf_en

    # 3. Assign the 50 new (Element -> 5 distinct unused Tribes) pairs via exact max-flow (Edmonds-Karp)
    #    Graph: SRC -> 10 Elements (cap 5) -> unused Tribes (cap 1) -> SNK (cap 5)
    from collections import deque
    cap: dict[tuple[str, str], int] = defaultdict(int)
    adj: dict[str, list[str]] = defaultdict(list)

    def add_edge(u: str, v: str, c: int) -> None:
        cap[(u, v)] += c
        if v not in adj[u]:
            adj[u].append(v)
        if u not in adj[v]:
            adj[v].append(u)

    for e in ELEMENTS_ORDER:
        add_edge("SRC", f"E:{e}", 5)
        for t in TRIBES_ORDER:
            if t not in used_elem_tribes[e]:
                add_edge(f"E:{e}", f"T:{t}", 1)
    for t in TRIBES_ORDER:
        add_edge(f"T:{t}", "SNK", 5)

    flow = 0
    while True:
        parent: dict[str, str] = {}
        q = deque(["SRC"])
        parent["SRC"] = ""
        while q and "SNK" not in parent:
            u = q.popleft()
            for v in adj[u]:
                if v not in parent and cap[(u, v)] > 0:
                    parent[v] = u
                    q.append(v)
        if "SNK" not in parent:
            break
        v = "SNK"
        while v != "SRC":
            u = parent[v]
            cap[(u, v)] -= 1
            cap[(v, u)] += 1
            v = u
        flow += 1

    assert flow == 50, f"Max-flow found {flow}/50 edges"
    elem_new_tribes: dict[str, list[str]] = {
        e: [t for t in TRIBES_ORDER if t not in used_elem_tribes[e] and cap[(f"E:{e}", f"T:{t}")] == 0]
        for e in ELEMENTS_ORDER
    }
    assert all(len(v) == 5 for v in elem_new_tribes.values())

    # 4. Collect existing 30 evo templates (evo_cond, evo_targets, evo_desc, passives, actives, evo_stages, c10, ar)
    evo_templates = existing_evos[:]

    # 5. For each Element, pick 5 non-A/B Barriers (1 each from T1, T2, T3, T4, T5) to convert into 5 new Evolving Monsters
    converted_ids: list[int] = []
    new_evos: list[dict] = []
    tpl_idx = 0

    for e_idx, elem in enumerate(ELEMENTS_ORDER):
        # Find 1 non-A/B barrier in each of T1, T2, T3, T4, T5 (preferring 1P barriers so remaining 12 are easy to balance)
        chosen_bars: list[dict] = []
        for t_target in (1, 2, 3, 4, 5):
            cands = [
                c for c in v2_data["cards"]
                if c.get("type") == "monster" and c.get("is_barrier") and not has_stance(c)
                and c["element_name"] == elem and int(c["tier"]) == t_target
            ]
            # Prefer 1P barriers (avoid stripping too many 2P barriers)
            cands.sort(key=lambda c: (0 if len(c.get("passives", [])) == 1 else 1, c["id"]))
            assert cands, f"No non-A/B barrier in {elem} T{t_target}"
            chosen_bars.append(cands[0])

        for slot_i, bar in enumerate(chosen_bars):
            cid = bar["id"]
            tier = int(bar["tier"])
            tr = elem_new_tribes[elem][slot_i]
            sf_idx = tribe_next_sf_idx[tr]
            tribe_next_sf_idx[tr] += 1
            vid, vf_en, vf_ar = subfactions[tr][sf_idx]

            tpl = evo_templates[tpl_idx % len(evo_templates)]
            tpl_c10 = c10_by_id[tpl["id"]]
            tpl_ar = ar_by_id[tpl["id"]]
            tpl_idx += 1

            (a1, d1), (a2, d2), (a3, d3) = EVO_STAT_CURVE[tier]
            stages = copy.deepcopy(tpl["evo_stages"])
            stages[0]["atk"], stages[0]["def"] = a2, d2
            stages[1]["atk"], stages[1]["def"] = a3, d3

            short_vf = vf_en.split("&")[0].strip().split(",")[0].strip()
            new_name_en = f"{elem} {short_vf} Evolver #{cid}"
            stages[0]["name"] = f"Ascended {short_vf} #{cid}"
            stages[1]["name"] = f"Apex {short_vf} #{cid}"

            role_name = tpl["role_name"]
            role_id = ROLE_ID_MAP[role_name]
            ps_id = bar.get("playstyle", tpl["playstyle"])
            ps_name = bar.get("playstyle_name", tpl["playstyle_name"])

            # Update v2 card in place
            bar["name"] = new_name_en
            bar["tribe"] = TRIBE_ID_MAP[tr]
            bar["tribe_name"] = tr
            bar["playstyle"] = ps_id
            bar["playstyle_name"] = ps_name
            bar["role"] = role_id
            bar["role_name"] = role_name
            bar["atk"] = a1
            bar["def"] = d1
            bar["is_barrier"] = False
            bar["is_evolving"] = True
            bar["evo_cond"] = tpl["evo_cond"]
            bar["evo_targets"] = copy.deepcopy(tpl["evo_targets"])
            bar["evo_desc"] = tpl["evo_desc"]
            bar["passives"] = copy.deepcopy(tpl["passives"])
            bar["actives"] = copy.deepcopy(tpl["actives"])
            bar["p_cnt"] = len(bar["passives"])
            bar["a_cnt"] = len(bar["actives"])
            bar["evo_stages"] = stages
            bar["visual_family_id"] = vid
            bar["visual_family"] = vf_en
            bar["visual_family_ar"] = vf_ar

            # Update cards_10000 in place
            c10 = c10_by_id[cid]
            c10["name"] = new_name_en
            c10["tribe"] = tr
            c10["playstyle"] = ps_name
            c10["role"] = role_name
            c10["tier"] = TIER_TITLES[tier]
            c10["tier_title"] = TIER_TITLES[tier]
            c10["tier_num"] = tier
            c10["cost"] = tier
            c10["powerCost"] = tier
            c10["atk"] = a1
            c10["def"] = d1
            c10["is_barrier"] = False
            c10["is_evolving"] = True
            c10["evo_cond"] = tpl["evo_cond"]
            c10["evo_target_s2"] = int(tpl["evo_targets"][0])
            c10["evo_target_s3"] = int(tpl["evo_targets"][1])
            c10["evo_desc"] = tpl["evo_desc"]
            c10["evo_stages_json"] = json.dumps({"stages": stages}, ensure_ascii=False)
            c10["passives"] = copy.deepcopy(tpl_c10.get("passives", []))
            c10["active_skills"] = copy.deepcopy(tpl_c10.get("active_skills", []))
            c10["passives_text"] = tpl_c10.get("passives_text", "")
            c10["active_skill"] = tpl_c10.get("active_skill", "")
            c10["description"] = tpl_c10.get("description", "")
            c10["v2_ops_json"] = json.dumps({
                "is_barrier": False,
                "is_all_attack": False,
                "passives": bar["passives"],
                "actives": bar["actives"],
            }, ensure_ascii=False)
            c10["visualFamilyId"] = vid
            c10["visualFamily"] = vf_en

            # Update cards_ar in place
            ar = ar_by_id[cid]
            ar["en"] = new_name_en
            ar["name"] = f"متطور {TRIBE_AR_MAP[tr]} ({ELEM_AR_MAP[elem]}) #{cid}"
            ar["desc"] = tpl_ar.get("desc", "")

            converted_ids.append(cid)
            new_evos.append(bar)

    # 6. Upgrade 5 Evolving Monsters (across 5 distinct Elements & Tribes) with the new 'blood_siphon' passive!
    #    (Heals the monster's OWN DEF by pct% of combat damage dealt, instead of Leader HP)
    siphon_targets: list[dict] = []
    seen_e: set[str] = set()
    seen_t: set[str] = set()
    preferred_elems = ["Dark", "Fire", "Water", "Nature", "Desert"]
    for pe in preferred_elems:
        cand = next((ev for ev in new_evos if ev["element_name"] == pe and ev["tribe_name"] not in seen_t), None)
        if cand:
            siphon_targets.append(cand)
            seen_e.add(cand["element_name"])
            seen_t.add(cand["tribe_name"])
    assert len(siphon_targets) == 5, f"Expected 5 blood_siphon targets, got {len(siphon_targets)}"

    for ev in siphon_targets:
        cid = ev["id"]
        c10 = c10_by_id[cid]
        ar = ar_by_id[cid]

        s1_op = {"kind": "blood_siphon", "pct": 40, "v1": 0}
        s2_op = {"kind": "blood_siphon", "pct": 50, "v1": 0}
        s3_op = {"kind": "blood_siphon", "pct": 60, "v1": 0}

        if ev["passives"]:
            ev["passives"][0] = s1_op
        else:
            ev["passives"] = [s1_op]
        ev["p_cnt"] = len(ev["passives"])

        if ev["evo_stages"][0].get("passives"):
            ev["evo_stages"][0]["passives"][0] = s2_op
        else:
            ev["evo_stages"][0]["passives"] = [s2_op]
        if ev["evo_stages"][1].get("passives"):
            ev["evo_stages"][1]["passives"][0] = s3_op
        else:
            ev["evo_stages"][1]["passives"] = [s3_op]

        en_siphon = "Blood Siphon (Self): Restores 40% of combat damage dealt directly to this monster's own DEF (scales to 50% / 60% on Evolution)."
        ar_siphon = "امتصاص الدماء (ذاتي): يسحب 40% من ضرر القتال المُلحق ويعالجه مباشرة لدفاع هذا الوحش نفسه (يتصاعد إلى 50% ثم 60% مع التطور)."

        if c10["passives"]:
            c10["passives"][0] = en_siphon
        else:
            c10["passives"] = [en_siphon]
        c10["passives_text"] = " | ".join(c10["passives"])
        c10["description"] = f"{ev['evo_desc']} Passives: {c10['passives_text']}"
        c10["evo_stages_json"] = json.dumps({"stages": ev["evo_stages"]}, ensure_ascii=False)
        c10["v2_ops_json"] = json.dumps({
            "is_barrier": False,
            "is_all_attack": False,
            "passives": ev["passives"],
            "actives": ev["actives"],
        }, ensure_ascii=False)

        a2, d2 = ev["evo_stages"][0]["atk"], ev["evo_stages"][0]["def"]
        a3, d3 = ev["evo_stages"][1]["atk"], ev["evo_stages"][1]["def"]
        ar["desc"] = (
            f"[متطور] {ev['evo_desc']}\n"
            f"القدرات الكامنة:\n{ar_siphon}\n"
            f"• مرحلة 2 ({a2}/{d2}) -> مرحلة 3 ({a3}/{d3})."
        )

    # 7. Re-balance the remaining 12 non-A/B Barriers per Element to exact: 0P=0, 1P=10, 2P=2
    bar_pool: dict[str, list[tuple[dict, str, str]]] = defaultdict(list)
    for c in v2_data["cards"]:
        if c.get("type") == "monster" and c.get("is_barrier") and not has_stance(c):
            cid = c["id"]
            c10 = c10_by_id[cid]
            ar = ar_by_id[cid]
            ops_p = c.get("passives", [])
            en_p = c10.get("passives", [])
            desc_ar = ar.get("desc", "")
            p_hdr = "القدرات الكامنة:"
            ar_p = [s.strip().lstrip("•").strip() for s in desc_ar[desc_ar.index(p_hdr) + len(p_hdr):].strip().split("\n•") if s.strip()] if p_hdr in desc_ar else []
            if len(ops_p) == len(en_p) == len(ar_p) and len(ops_p) > 0:
                for op, et, at in zip(ops_p, en_p, ar_p):
                    bar_pool[c["element_name"]].append((copy.deepcopy(op), et, at))

    for elem in ELEMENTS_ORDER:
        rem_bars = [
            c for c in v2_data["cards"]
            if c.get("type") == "monster" and c.get("is_barrier") and not has_stance(c) and c["element_name"] == elem
        ]
        assert len(rem_bars) == 12, f"{elem} has {len(rem_bars)} non-A/B barriers"
        two_p = [b for b in rem_bars if len(b.get("passives", [])) >= 2]
        one_p = [b for b in rem_bars if len(b.get("passives", [])) == 1]

        # Target: 10 with 1P, 2 with 2P
        if len(two_p) > 2:
            two_p.sort(key=lambda b: (int(b["tier"]), b["id"]))
            for b in two_p[:len(two_p) - 2]:
                cid = b["id"]
                b["passives"] = b["passives"][:1]
                b["p_cnt"] = 1
                c10 = c10_by_id[cid]
                c10["passives"] = c10["passives"][:1]
                c10["passives_text"] = " | ".join(c10["passives"])
                c10["description"] = "Passives: " + c10["passives_text"]
                vops = json.loads(c10.get("v2_ops_json", "{}"))
                vops["passives"] = b["passives"]
                c10["v2_ops_json"] = json.dumps(vops, ensure_ascii=False)
                ar = ar_by_id[cid]
                p_hdr = "القدرات الكامنة:"
                if p_hdr in ar["desc"]:
                    ar_p = [s.strip().lstrip("•").strip() for s in ar["desc"][ar["desc"].index(p_hdr) + len(p_hdr):].strip().split("\n•") if s.strip()]
                    ar["desc"] = "القدرات الكامنة:\n" + ar_p[0]
        elif len(two_p) < 2:
            one_p.sort(key=lambda b: (-int(b["tier"]), b["id"]))
            for idx, b in enumerate(one_p[:2 - len(two_p)]):
                cid = b["id"]
                existing = {op.get("kind", "") for op in b["passives"]}
                cands = [x for x in bar_pool[elem] if x[0].get("kind") not in existing] or bar_pool[elem]
                op, et, at = cands[(idx + cid) % len(cands)]
                b["passives"].append(copy.deepcopy(op))
                b["p_cnt"] = len(b["passives"])
                c10 = c10_by_id[cid]
                c10["passives"].append(et)
                c10["passives_text"] = " | ".join(c10["passives"])
                c10["description"] = "Passives: " + c10["passives_text"]
                vops = json.loads(c10.get("v2_ops_json", "{}"))
                vops["passives"] = b["passives"]
                c10["v2_ops_json"] = json.dumps(vops, ensure_ascii=False)
                ar = ar_by_id[cid]
                ar["desc"] = ar["desc"].rstrip() + f"\n• {at}"

    # 8. Save all 3 files
    with open(V2_PATH, "w", encoding="utf-8") as f:
        json.dump(v2_data, f, ensure_ascii=False, indent=2)
    with open(C10_PATH, "w", encoding="utf-8") as f:
        json.dump(c10_data, f, ensure_ascii=False, indent=2)
    with open(AR_PATH, "w", encoding="utf-8") as f:
        json.dump(ar_data, f, ensure_ascii=False, indent=2)

    siphon_ids = [ev["id"] for ev in siphon_targets]
    print(f"DONE: Converted {len(converted_ids)} barriers -> 50 new Evolving Monsters (80 total, 150 barriers total).")
    print(f"blood_siphon assigned to 5 Evolving Monsters: {siphon_ids}")


if __name__ == "__main__":
    main()
