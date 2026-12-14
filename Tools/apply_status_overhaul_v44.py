# -*- coding: utf-8 -*-
"""
V4.4 Status & Mechanics Overhaul (Data Patcher)
- Removes 6 cancelled mechanics: bypass, pierce, enrage, guard_link_ally, halve_enemy_atk, delayed_vengeance.
- Replaces them with balanced alternatives + new Contagion (العدوى) mechanic.
- Normalizes fixed DoT values: Burn=6, Poison=3 (permanent), Bleed=5 (attackers only), Weaken=1t.
- Syncs cards_v2_2270.json, cards_10000.json (Arena_Lab_V2 & UnityGame), and cards_ar.json.
"""
import json
from pathlib import Path

ROOT = Path(r"d:\deck game")
PATHS_2270 = [
    ROOT / "Arena_Lab_V2" / "data" / "cards_v2_2270.json",
    ROOT / "UnityGame" / "Assets" / "Resources" / "Data" / "cards_v2_2270.json",
]
PATHS_10000 = [
    ROOT / "Arena_Lab_V2" / "data" / "cards_10000.json",
    ROOT / "UnityGame" / "Assets" / "Resources" / "cards_10000.json",
]
PATH_AR = ROOT / "UnityGame" / "Assets" / "Resources" / "Data" / "cards_ar.json"

CONTAGION_MONSTERS = {
    612, 613, 672, 752, 851, 852, 918, 1086, 1116, 1224, 1372, 1390, 1451, 1477
}

def pick_replacement_passive(c):
    cid = c["id"]
    style = (c.get("playstyle_name") or "").lower()
    role = (c.get("role_name") or "").lower()
    elem = (c.get("element_name") or "").lower()
    if cid in CONTAGION_MONSTERS:
        return {"kind": "on_hit_contagion", "v1": 2, "dur": 4}
    if role == "assassin":
        return {"kind": "stealth", "v1": 0, "v2": 0} if cid % 2 == 0 else {"kind": "evasion", "pct": 25, "v1": 0}
    if style == "pyro" or elem == "fire":
        return {"kind": "on_hit_burn", "v1": 6, "dur": 2}
    if style in ("viper", "reaper") or elem == "dark":
        return {"kind": "leech", "pct": 100}
    if style == "bastion" or role == "defender":
        return {"kind": "reflect", "v1": 4, "v2": 0}
    if style == "sparta":
        return {"kind": "cleave", "pct": 50, "v1": 0}
    if style == "arcane":
        return {"kind": "spell_ping", "v1": 4}
    return {"kind": "cleave", "pct": 50, "v1": 0}

def pick_replacement_active(c):
    cid = c["id"]
    style = (c.get("playstyle_name") or "").lower()
    role = (c.get("role_name") or "").lower()
    if role == "defender" or style == "bastion":
        return {"cost": 1, "kind": "taunt_shield", "v1": 8, "v2": 0}
    if style == "alpha":
        return {"cost": 1, "kind": "buff_ally", "v1": 4, "v2": 6}
    if cid in (916, 1256):
        return {"cost": 1, "kind": "contagion_shot", "v1": 2, "dur": 4}
    return {"cost": 1, "kind": "vuln_shot", "v1": 4, "dur": 2}

def normalize_ops_list(ops):
    for op in ops:
        k = op.get("kind", "")
        if "burn" in k:
            op["v1"] = 6
            if "dur" not in op:
                op["dur"] = 2
        if "poison" in k:
            op["v1"] = 3
        if "bleed" in k:
            op["v1"] = 5
            if "dur" not in op:
                op["dur"] = 3
        if k in ("weaken", "weaken_shot", "weaken_enemy"):
            op["dur"] = 1
        if op.get("fx") == "burn":
            op["v2"] = 6
            op["dur"] = max(2, int(op.get("dur", 2)))
        elif op.get("fx") == "poison":
            op["v2"] = 3
        elif op.get("fx") == "bleed":
            op["v2"] = 5
            op["dur"] = max(2, int(op.get("dur", 3)))
        elif op.get("fx") == "weaken":
            op["dur"] = 1

def patch_cards(cards):
    stats = {"leaders": 0, "spells": 0, "monsters": 0, "covenants": 0}
    for c in cards:
        cid = c.get("id")
        ctype = c.get("type")

        # 1. Leaders
        if ctype == "leader":
            if cid == 21:
                c["leader_ops"] = {"tribe": 1, "style": 5, "aura_evasion": 10}
                c["desc"] = "Ancestral Blessing (Demons): Allied Demons gain +10% Evasion."
                stats["leaders"] += 1
            elif cid == 37:
                c["leader_ops"] = {"tribe": 4, "style": 3, "aura_tribe_kill_draw": 1}
                c["desc"] = "Ancestral Blessing (Warriors): Draw 1 card whenever an allied Warrior destroys an enemy."
                stats["leaders"] += 1
            elif cid == 48:
                c["leader_ops"] = {"tribe": 6, "style": 1, "aura_atk": 7}
                c["desc"] = "Ancestral Blessing (Giants): Allied Giants gain +7 ATK."
                stats["leaders"] += 1

        # 2. Spells
        elif ctype == "spell":
            so = c.get("spell_ops") or {}
            k = so.get("kind", "")
            if cid == 215 or k == "delayed_vengeance":
                c["spell_ops"] = {"kind": "apply_contagion", "v1": 2, "dur": 4}
                c["desc"] = "Inflict Contagion (2 DMG/turn for 4 turns) on an enemy attacker; spreads to adjacent attackers."
                stats["spells"] += 1
            elif cid == 393 or k == "halve_enemy_atk":
                c["spell_ops"] = {"kind": "apply_contagion", "v1": 2, "dur": 4, "weaken": 1}
                c["desc"] = "Inflict Contagion (2 DMG/turn for 4 turns) on an enemy attacker and weaken it for 1 turn."
                stats["spells"] += 1
            else:
                if "burn" in k:
                    so["v1"] = 6
                    so["dur"] = max(2, int(so.get("dur", 2)))
                if "poison" in k:
                    so["v1"] = 3
                if "bleed" in k:
                    so["v1"] = 5
                    so["dur"] = max(2, int(so.get("dur", 3)))
                if k in ("weaken", "weaken_enemy", "weaken_all"):
                    so["dur"] = 1
                if so.get("fx") == "burn":
                    so["v2"] = 6
                    so["dur"] = max(2, int(so.get("dur", 2)))
                elif so.get("fx") == "poison":
                    so["v2"] = 3
                elif so.get("fx") == "bleed":
                    so["v2"] = 5
                    so["dur"] = max(2, int(so.get("dur", 3)))
                elif so.get("fx") == "weaken":
                    so["dur"] = 1
                if "weaken" in so and isinstance(so["weaken"], int) and so["weaken"] > 0:
                    so["dur"] = 1

        # 3. Covenants
        elif ctype == "covenant":
            co = c.get("covenant_ops") or {}
            if co.get("rew_burn", 0) > 0:
                co["rew_burn"] = 6
                stats["covenants"] += 1
            if co.get("rew_bleed", 0) > 0:
                co["rew_bleed"] = 5
                stats["covenants"] += 1
            if co.get("rew_poison", 0) > 0:
                co["rew_poison"] = 3
                stats["covenants"] += 1

        # 4. Monsters (+ evo_stages)
        elif ctype == "monster":
            changed = False
            for lst_key in ("passives", "actives"):
                lst = c.get(lst_key) or []
                for idx, op in enumerate(lst):
                    if op.get("kind") in ("bypass", "pierce", "enrage"):
                        lst[idx] = pick_replacement_passive(c)
                        changed = True
                    elif op.get("kind") == "guard_link_ally":
                        lst[idx] = pick_replacement_active(c)
                        changed = True
                normalize_ops_list(lst)

            for st in c.get("evo_stages") or []:
                for lst_key in ("passives", "actives"):
                    lst = st.get(lst_key) or []
                    for idx, op in enumerate(lst):
                        if op.get("kind") in ("bypass", "pierce", "enrage"):
                            lst[idx] = pick_replacement_passive(c)
                            changed = True
                        elif op.get("kind") == "guard_link_ally":
                            lst[idx] = pick_replacement_active(c)
                            changed = True
                    normalize_ops_list(lst)

            if changed:
                stats["monsters"] += 1
    return stats

def _fmt_passive_en(op: dict) -> str:
    k = op.get("kind", "")
    v1, v2, pct = op.get("v1", 0), op.get("v2", 0), op.get("pct", 0)
    if k == "on_hit_contagion":
        return "Contagion Strike (On Attack): Infect attacking enemy with Contagion (2 DMG/turn for 4 turns; spreads to adjacent attackers, max 6)."
    if k == "on_hit_burn":
        return f"Flame Strike (On Attack): Inflict Burn (6 DMG/turn for {op.get('dur', 2)} turns)."
    if k == "on_hit_poison":
        return "Venom Strike (On Attack): Inflict Poison (3 DMG/turn permanently until cleansed)."
    if k == "on_hit_bleed":
        return f"Rending Strike (On Attack): Inflict Bleed (5 DMG when attacking for {op.get('dur', 3)} turns)."
    if k == "stealth":
        return "Permanent Stealth: Cannot be targeted by single-target attacks or skills; normal lane attacks pass to Commander."
    if k == "evasion":
        return f"Evasion ({pct or 25}%): Chance to dodge incoming combat strikes."
    if k == "life_leech":
        return "Life Leech (100%): Heal your Commander HP for 100% of combat damage dealt."
    if k == "reflect":
        return f"Reflect ({v1 or 4}): Deals {v1 or 4} retaliatory damage back to combat attackers."
    if k == "cleave":
        return "Cleave (50%): Normal attacks splash 50% damage to left and right adjacent enemy slots."
    if k == "spell_ping":
        return f"Spell Resonance ({v1 or 4}): Deals {v1 or 4} damage whenever spells/skills are triggered."
    return k.replace("_", " ").title()


def _fmt_active_en(op: dict) -> str:
    k, cost = op.get("kind", ""), int(op.get("cost", 1))
    v1, dur = op.get("v1", 0), op.get("dur", 1)
    if k == "contagion_shot":
        return f"[{cost} Mana] Contagion Shot (Target Enemy): Inflict Contagion (2 DMG/turn for 4 turns; spreads to adjacent attackers)."
    if k == "vuln_shot":
        return f"[{cost} Mana] Vulnerable Strike (Target Enemy): Deal {v1} damage & inflict Vulnerable (+50% incoming damage for {dur} turns)."
    if k == "taunt_shield":
        return f"[{cost} Mana] Bastion Taunt: Gain +{v1} DEF and Taunt."
    if k == "buff_ally":
        return f"[{cost} Mana] Empower Ally: Grant target ally +{v1} ATK and +{op.get('v2', 0)} DEF."
    return f"[{cost} Mana] {k.replace('_', ' ').title()}"


def sync_unity_10000_schema(p10: Path, by_id: dict) -> None:
    d10 = json.loads(p10.read_text(encoding="utf-8"))
    lst10 = d10 if isinstance(d10, list) else d10.get("cards", [])
    synced = 0
    for c in lst10:
        cid = c.get("id")
        pc = by_id.get(cid)
        if not pc:
            continue
        c["name"] = pc["name"]
        c["cost"] = pc["mana"]
        c["atk"] = pc["atk"]
        c["def"] = pc["def"]
        c["is_barrier"] = bool(pc.get("is_barrier", False))
        c["is_all_attack"] = bool(pc.get("is_all_attack", False))

        ctype = pc.get("type")
        if ctype == "leader":
            ops = pc.get("leader_ops") or {}
            c["v2_ops_json"] = json.dumps(ops, ensure_ascii=False)
            if pc.get("desc"):
                c["description"] = pc["desc"]
                c["active_skill"] = pc["desc"]
        elif ctype == "covenant":
            ops = pc.get("covenant_ops") or {}
            c["v2_ops_json"] = json.dumps(ops, ensure_ascii=False)
        elif ctype == "spell":
            ops = pc.get("spell_ops") or {}
            c["v2_ops_json"] = json.dumps(ops, ensure_ascii=False)
            if cid in (215, 393) and pc.get("desc"):
                c["description"] = pc["desc"]
                c["active_skill"] = pc["desc"]
                c["spellTargetMode"] = 1
        elif ctype == "monster":
            old_v2 = {}
            try:
                old_v2 = json.loads(c.get("v2_ops_json") or "{}")
            except Exception:
                pass
            new_v2 = {
                "is_barrier": bool(pc.get("is_barrier", False)),
                "is_all_attack": bool(pc.get("is_all_attack", False)),
                "passives": pc.get("passives", []),
                "actives": pc.get("actives", []),
            }
            if old_v2.get("passives") != new_v2["passives"]:
                c["passives"] = [_fmt_passive_en(op) for op in new_v2["passives"]]
                c["passives_text"] = " | ".join(c["passives"])
            if old_v2.get("actives") != new_v2["actives"]:
                # Preserve existing Hidden Stance descriptions if still arm_stance_*
                old_as = c.get("active_skills") or []
                new_as = []
                for idx, op in enumerate(new_v2["actives"]):
                    if str(op.get("kind", "")).startswith("arm_stance") and idx < len(old_as):
                        new_as.append(old_as[idx])
                    else:
                        new_as.append(_fmt_active_en(op))
                c["active_skills"] = new_as
                c["active_skill"] = new_as[0] if new_as else ""
            c["v2_ops_json"] = json.dumps(new_v2, ensure_ascii=False)
            if pc.get("evo_stages"):
                c["evo_stages_json"] = json.dumps({"stages": pc["evo_stages"]}, ensure_ascii=False)
        synced += 1
    p10.write_text(json.dumps(d10, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Synced {synced} Unity cards in {p10.name} (preserving Unity schema!)")


def main():
    for p in PATHS_2270:
        if not p.exists():
            continue
        data = json.loads(p.read_text(encoding="utf-8"))
        cards = data if isinstance(data, list) else data.get("cards", [])
        st = patch_cards(cards)
        p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Patched {p.name} -> {st}")

    # Sync Unity cards_10000.json preserving Unity schema (v2_ops_json, active_skills, evo_stages_json, cardType)
    src_2270 = json.loads(PATHS_2270[0].read_text(encoding="utf-8"))
    by_id = {c["id"]: c for c in (src_2270 if isinstance(src_2270, list) else src_2270["cards"])}
    for p10 in PATHS_10000:
        if p10.exists():
            sync_unity_10000_schema(p10, by_id)

    # Update Arabic localization for modified leaders/spells
    if PATH_AR.exists():
        ar = json.loads(PATH_AR.read_text(encoding="utf-8"))
        ar_map = ar if isinstance(ar, dict) else {}
        updates_ar = {
            "21": {"desc": "بركة الأجداد (الشياطين): تمنح شياطينك +10% تفادي."},
            "37": {"desc": "بركة الأجداد (المحاربون): اسحب بطاقة عند قتل محاربك لخصم."},
            "48": {"desc": "بركة الأجداد (العمالقة): تمنح عمالقتك +7 هجوم."},
            "215": {"desc": "تصيب وحشاً هجومياً للخصم بالعدوى (ضرر 2 لمدة 4 جولات) وتنتقل للمجاورين."},
            "393": {"desc": "تصيب وحشاً هجومياً بالعدوى (ضرر 2 لمدة 4 جولات) وتُضعفه لجولة واحدة."},
        }
        for k, v in updates_ar.items():
            if k in ar_map and isinstance(ar_map[k], dict):
                ar_map[k].update(v)
        PATH_AR.write_text(json.dumps(ar, ensure_ascii=False, indent=2), encoding="utf-8")
        print("Updated cards_ar.json")

if __name__ == "__main__":
    main()
