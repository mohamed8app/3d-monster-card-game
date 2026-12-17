"""Migrates 20 Covenants (1x T1 + 1x T2 per Playstyle) -> 20 new Leaders so:
- Total catalog stays 1,500 cards (all IDs preserved).
- Covenants = 80 (8 per Playstyle: T1=2, T2=1, T3=1, T4=1, T5=1, T6=1, T7=1; Global 20/10/10/10/10/10/10).
- Leaders   = 80 (1 per Visual Sub-Faction of the 80 sub-factions, 8 per Tribe, 8 per Playstyle,
                  100% matching the approved Option C 10x10 table, ALL unified to 1 Mana).
- Syncs Unity cards_10000.json, Python cards_v2_2270.json, and Arabic cards_ar.json.
"""
import json
from collections import Counter

U_PATH = r"d:\deck game\UnityGame\Assets\Resources\cards_10000.json"
P_PATH = r"d:\deck game\Arena_Lab_V2\data\cards_v2_2270.json"
AR_PATH = r"d:\deck game\UnityGame\Assets\Resources\Data\cards_ar.json"

STD_LD_C = {
    "Beasts":     {"Alpha": 1, "Sparta": 1, "Pyro": 1, "Viper": 1, "Bastion": 1, "Mirage": 0, "Hive": 2, "Reaper": 0, "Tactician": 1, "Arcane": 0},
    "Insects":    {"Alpha": 0, "Sparta": 1, "Pyro": 0, "Viper": 2, "Bastion": 0, "Mirage": 1, "Hive": 2, "Reaper": 1, "Tactician": 1, "Arcane": 0},
    "Warriors":   {"Alpha": 1, "Sparta": 2, "Pyro": 1, "Viper": 0, "Bastion": 2, "Mirage": 0, "Hive": 1, "Reaper": 0, "Tactician": 1, "Arcane": 0},
    "Giants":     {"Alpha": 1, "Sparta": 1, "Pyro": 1, "Viper": 0, "Bastion": 2, "Mirage": 0, "Hive": 0, "Reaper": 1, "Tactician": 1, "Arcane": 1},
    "Mages":      {"Alpha": 1, "Sparta": 0, "Pyro": 1, "Viper": 0, "Bastion": 0, "Mirage": 1, "Hive": 0, "Reaper": 1, "Tactician": 2, "Arcane": 2},
    "Demons":     {"Alpha": 0, "Sparta": 1, "Pyro": 2, "Viper": 2, "Bastion": 0, "Mirage": 1, "Hive": 0, "Reaper": 1, "Tactician": 0, "Arcane": 1},
    "Abyssals":   {"Alpha": 0, "Sparta": 0, "Pyro": 0, "Viper": 1, "Bastion": 1, "Mirage": 2, "Hive": 1, "Reaper": 2, "Tactician": 0, "Arcane": 1},
    "Undead":     {"Alpha": 0, "Sparta": 1, "Pyro": 1, "Viper": 1, "Bastion": 1, "Mirage": 1, "Hive": 0, "Reaper": 2, "Tactician": 0, "Arcane": 1},
    "Hybrids":    {"Alpha": 2, "Sparta": 0, "Pyro": 1, "Viper": 1, "Bastion": 0, "Mirage": 2, "Hive": 1, "Reaper": 0, "Tactician": 1, "Arcane": 0},
    "Celestials": {"Alpha": 2, "Sparta": 1, "Pyro": 0, "Viper": 0, "Bastion": 1, "Mirage": 0, "Hive": 1, "Reaper": 0, "Tactician": 1, "Arcane": 2},
}

PLAYSTYLE_AR = {
    "Alpha": "الشفاء", "Sparta": "حصار الموارد", "Pyro": "الحرق المباشر", "Viper": "السم والنزيف",
    "Bastion": "الدفاع والحصن", "Mirage": "النسخ والسرقة", "Hive": "القطيع والتكاثر",
    "Reaper": "المقبرة والبعث", "Tactician": "دعم المهارات", "Arcane": "مطر السحر",
}
TRIBE_AR = {
    "Beasts": "الوحوش", "Insects": "الحشرات", "Warriors": "المحاربون", "Giants": "العمالقة",
    "Mages": "السحرة", "Demons": "الشياطين", "Abyssals": "الأعماق", "Undead": "الموتى",
    "Hybrids": "الهجناء", "Celestials": "السماويون",
}


def main() -> None:
    u_data = json.load(open(U_PATH, encoding="utf-8"))
    p_raw = json.load(open(P_PATH, encoding="utf-8"))
    p_cards = p_raw["cards"] if isinstance(p_raw, dict) else p_raw
    p_by_id = {c["id"]: c for c in p_cards}

    ar_raw = json.load(open(AR_PATH, encoding="utf-8"))
    ar_cards = ar_raw["cards"] if isinstance(ar_raw, dict) and "cards" in ar_raw else ar_raw
    ar_by_id = {int(c["id"]): c for c in ar_cards}

    # Build Python tribe/playstyle int maps + collect the 8 visual sub-factions per Tribe
    tribe_to_int = {}
    ps_to_int = {}
    subfactions_by_tribe: dict[str, list[tuple[int, str, str]]] = {}
    for c in p_cards:
        if c.get("type") == "monster" and not c.get("is_barrier") and not c.get("is_evolving"):
            tribe_to_int[c["tribe_name"]] = int(c["tribe"])
            ps_to_int[c["playstyle_name"]] = int(c["playstyle"])
    for c in u_data["cards"]:
        if c.get("card_type") == "monster" and not c.get("is_barrier") and not c.get("is_evolving") and int(c["id"]) <= 1470:
            tr = c["tribe"]
            vf = (int(c.get("visualFamilyId", 0) or 0), str(c.get("visualFamily") or ""), str(c.get("visualFamilyAr") or ""))
            lst = subfactions_by_tribe.setdefault(tr, [])
            if vf not in lst:
                lst.append(vf)
    for tr, lst in subfactions_by_tribe.items():
        lst.sort(key=lambda x: (x[0], x[1]))
        assert len(lst) == 8, f"{tr} has {len(lst)} subfactions!"

    # Capture a real leader_ops template per Playstyle from existing Leaders
    leader_ops_by_ps: dict[str, tuple[dict, str]] = {}
    for c in u_data["cards"]:
        if c.get("card_type") == "leader":
            ps = c["playstyle"]
            if ps not in leader_ops_by_ps:
                ops = json.loads(c.get("v2_ops_json") or "{}")
                leader_ops_by_ps[ps] = (ops, str(c.get("description") or ""))

    # --- STEP 1: Select 20 Covenants (1x T1 + 1x T2 per Playstyle) to convert into Leaders ---
    covs = [c for c in u_data["cards"] if c.get("card_type") == "covenant"]
    assert len(covs) == 100
    to_convert: list[dict] = []
    for ps in sorted(PLAYSTYLE_AR.keys()):
        ps_t1 = [c for c in covs if c["playstyle"] == ps and int(c["tier_num"]) == 1]
        ps_t2 = [c for c in covs if c["playstyle"] == ps and int(c["tier_num"]) == 2]
        assert len(ps_t1) == 3 and len(ps_t2) == 2, f"{ps}: T1={len(ps_t1)}, T2={len(ps_t2)}"
        to_convert.append(ps_t1[-1])
        to_convert.append(ps_t2[-1])
    assert len(to_convert) == 20
    convert_ids = {c["id"] for c in to_convert}

    # --- STEP 2: Build the 80 target Leader slots (tribe, playstyle, subfaction) ---
    target_slots: list[tuple[str, str, tuple[int, str, str]]] = []
    for tr, ps_map in STD_LD_C.items():
        ps_list = []
        for ps, cnt in ps_map.items():
            ps_list.extend([ps] * cnt)
        assert len(ps_list) == 8
        for ps, sf in zip(ps_list, subfactions_by_tribe[tr]):
            target_slots.append((tr, ps, sf))
    assert len(target_slots) == 80

    # Gather all 80 leader cards (60 existing + 20 converted from Covenants)
    all_80 = [c for c in u_data["cards"] if c.get("card_type") == "leader" or c["id"] in convert_ids]
    assert len(all_80) == 80

    # Match existing 60 leaders to target slots with matching (tribe, playstyle) first to minimize disruption!
    remaining_slots = list(target_slots)
    assigned: list[tuple[dict, tuple[str, str, tuple[int, str, str]]]] = []
    unassigned_cards = []
    for c in all_80:
        if c["id"] not in convert_ids:
            idx = next((i for i, sl in enumerate(remaining_slots) if sl[0] == c["tribe"] and sl[1] == c["playstyle"]), None)
            if idx is not None:
                assigned.append((c, remaining_slots.pop(idx)))
                continue
        unassigned_cards.append(c)
    # Second pass: match by tribe
    still_un = []
    for c in unassigned_cards:
        if c["id"] not in convert_ids:
            idx = next((i for i, sl in enumerate(remaining_slots) if sl[0] == c["tribe"]), None)
            if idx is not None:
                assigned.append((c, remaining_slots.pop(idx)))
                continue
        still_un.append(c)
    assert len(still_un) == len(remaining_slots)
    for c, sl in zip(still_un, remaining_slots):
        assigned.append((c, sl))

    # --- STEP 3: Apply all 80 Leaders (1 Mana, Tribe, Playstyle, Sub-Faction, valid leader_ops) ---
    for c, (tr, ps, (sf_id, sf_en, sf_ar)) in assigned:
        cid = c["id"]
        is_new = cid in convert_ids
        tpl_ops, tpl_desc = leader_ops_by_ps[ps]
        ops = dict(tpl_ops) if (is_new or c.get("playstyle") != ps) else json.loads(c.get("v2_ops_json") or "{}")
        ops["tribe"] = tribe_to_int[tr]
        ops["style"] = ps_to_int[ps]
        ops["subfaction_id"] = sf_id

        c["cardType"] = 3
        c["card_type"] = "leader"
        c["element"] = "Arcane"
        c["group"] = "Arcane"
        c["group_en"] = "Arcane"
        c["tribe"] = tr
        c["playstyle"] = ps
        c["role"] = "Leader"
        c["tier"] = "Tier 0 - Relic"
        c["tier_title"] = "Tier 0 - Relic"
        c["tier_num"] = 0
        c["cost"] = 1
        c["powerCost"] = 0
        c["atk"] = 0
        c["def"] = 0
        c["is_barrier"] = False
        c["is_all_attack"] = False
        c["visualFamilyId"] = sf_id
        c["visualFamily"] = sf_en
        c["visualFamilyAr"] = sf_ar
        c["v2_ops_json"] = json.dumps(ops, ensure_ascii=False)
        if is_new:
            c["name"] = f"Commander of {sf_en} #{cid}"
            desc = f"Commander Aura ({tr} / {sf_en} — {ps}): Empowers allied {tr} (75% Tribe aura + 25% {sf_en} bonus)."
            c["description"] = desc
            c["active_skill"] = desc
            c["passives_text"] = "None"
            c["passives"] = []
            c["active_skills"] = []

        pc = p_by_id[cid]
        pc["type"] = "leader"
        pc["name"] = c["name"]
        pc["element"] = -1
        pc["element_name"] = "Arcane"
        pc["tribe"] = tribe_to_int[tr]
        pc["tribe_name"] = tr
        pc["playstyle"] = ps_to_int[ps]
        pc["playstyle_name"] = ps
        pc["role"] = -1
        pc["role_name"] = "None"
        pc["tier"] = 0
        pc["mana"] = 1
        if "cost" in pc:
            pc["cost"] = 1
        pc["atk"] = 0
        pc["def"] = 0
        pc["is_barrier"] = False
        pc["p_cnt"] = 0
        pc["a_cnt"] = 0
        pc["visual_family_id"] = sf_id
        pc["visual_family"] = sf_en
        pc["visual_family_ar"] = sf_ar
        pc["leader_ops"] = dict(ops)
        pc.pop("covenant_ops", None)
        pc["desc"] = c["description"]

        arc = ar_by_id.get(cid)
        if arc is not None and is_new:
            arc["en"] = c["name"]
            arc["name"] = f"قائد {sf_ar} #{cid}"
            arc["desc"] = f"هالة القائد ({TRIBE_AR[tr]} / {sf_ar} — {PLAYSTYLE_AR[ps]}): يدعم عشيرة {TRIBE_AR[tr]} بالكامل + بونص إضافي لفصيلة {sf_ar}."

    # --- FINAL VERIFICATION ---
    rem_covs = [c for c in u_data["cards"] if c.get("card_type") == "covenant"]
    new_lds = [c for c in u_data["cards"] if c.get("card_type") == "leader"]
    assert len(rem_covs) == 80, len(rem_covs)
    assert len(new_lds) == 80, len(new_lds)
    for ps in PLAYSTYLE_AR:
        tc = Counter(int(c["tier_num"]) for c in rem_covs if c["playstyle"] == ps)
        assert dict(tc) == {1: 2, 2: 1, 3: 1, 4: 1, 5: 1, 6: 1, 7: 1}, f"Cov {ps}: {tc}"
    for tr, ps_map in STD_LD_C.items():
        for ps, sv in ps_map.items():
            got = sum(1 for c in new_lds if c["tribe"] == tr and c["playstyle"] == ps)
            assert got == sv, f"Leader {tr}x{ps}: {got} vs {sv}"
    assert all(int(c["cost"]) == 1 for c in new_lds)
    assert len({(c["tribe"], c["visualFamily"]) for c in new_lds}) == 80

    json.dump(u_data, open(U_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    json.dump(p_raw, open(P_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    json.dump(ar_raw, open(AR_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("SUCCESS: 80 Covenants (2/1/1/1/1/1/1) + 80 Leaders (1 Mana, 1/subfaction, Option C 10x10) SAVED & VERIFIED!")


if __name__ == "__main__":
    main()
