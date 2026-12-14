# -*- coding: utf-8 -*-
"""
V4.3 Barrier Overhaul Applier (Reforms #4 + #5: 154 Weak Barriers -> 26 Unique Identities, 154/154 Unique Values)
Reads `Docs/خطة_إصلاحات_التوازن_الشاملة.xlsx` -> sheet `الحواجز الضعيفة للتدعيم`
and updates:
  1. Arena_Lab_V2/data/cards_v2_2270.json
  2. UnityGame/Assets/Resources/cards_10000.json
  3. UnityGame/Assets/Resources/Data/cards_ar.json
  4. Docs/التصنيف الشامل.xlsx
"""

import json
import re
import openpyxl

PLAN_XLSX = r"d:\deck game\Docs\خطة_إصلاحات_التوازن_الشاملة.xlsx"
MASTER_XLSX = r"d:\deck game\Docs\التصنيف الشامل.xlsx"
PY_JSON = r"d:\deck game\Arena_Lab_V2\data\cards_v2_2270.json"
UNITY_JSON = r"d:\deck game\UnityGame\Assets\Resources\cards_10000.json"
AR_JSON = r"d:\deck game\UnityGame\Assets\Resources\Data\cards_ar.json"


def map_barrier_from_ar(ar_prop: str, new_def: int):
    """Deterministically map each of the 154 Barrier proposals to (en_passive_text, passives_list)."""
    t = ar_prop.strip()

    if "【حصن أسطوري خارق】" in t or "【قلعة مدرعة عملاقة】" in t:
        m = re.search(r"بمقدار -(\d+)", t)
        red = int(m.group(1)) if m else 4
        return (
            f"Colossal Citadel (Self): Mega-fortress wall ({new_def} DEF) that reduces every incoming hit by -{red} damage.",
            [{"kind": "dmg_reduce", "v1": red}],
        )
    if "【جدار جبلي عملاق】" in t:
        return (
            f"Mountain Bastion (Self): Immovable colossal stone wall ({new_def} DEF).",
            [],
        )
    if "【مرآة السحر】" in t:
        v = int(re.search(r"ويُلحق (\d+) ضرراً", t).group(1))
        return (
            f"Spell Mirror Wall (Self): Once per turn, reflects the first enemy offensive spell and deals {v} damage to the enemy Leader.",
            [{"kind": "barrier_spell_mirror", "v1": v}],
        )
    if "【برج الجاذبية】" in t:
        v = int(re.search(r"بنسبة (\d+)%", t).group(1)) if "بنسبة" in t else int(re.search(r"تلقائياً (\d+)%", t).group(1))
        return (
            f"Gravity Ward Tower (Self): Automatically absorbs {v}% of all non-DoT damage aimed at adjacent allied monsters.",
            [{"kind": "barrier_guard_adj", "v1": v}],
        )
    if "【ساعة التجميد】" in t:
        dur = int(re.search(r"يتجمد (\d+) جولة", t).group(1))
        m_ex = re.search(r"(\d+) ضرر صقيع", t)
        ex = int(m_ex.group(1)) if m_ex else 0
        ex_en = f" and deals {ex} frost damage" if ex > 0 else ""
        return (
            f"Stasis Hourglass Wall (Self): Any enemy monster that attacks this Barrier is Frozen for {dur} round(s){ex_en}.",
            [{"kind": "barrier_retaliate_cc", "fx": "freeze", "dur": dur, "v1": ex}],
        )
    if "【بوابة الخرس】" in t:
        dur = int(re.search(r"يُسكت (\d+) جولة", t).group(1))
        m_ex = re.search(r"ويفقد -(\d+) دفاع", t)
        ex = int(m_ex.group(1)) if m_ex else 0
        ex_en = f" and loses -{ex} DEF" if ex > 0 else ""
        return (
            f"Silencing Gate (Self): Any enemy monster that attacks this Barrier is Silenced for {dur} round(s){ex_en}.",
            [{"kind": "barrier_retaliate_cc", "fx": "silence", "dur": dur, "v1": ex}],
        )
    if "【نزع السلاح】" in t:
        dur = int(re.search(r"الهجوم العادي (\d+) جولة", t).group(1))
        m_ex = re.search(r"ويفقد -(\d+) هجوم", t)
        ex = int(m_ex.group(1)) if m_ex else 0
        ex_en = f" and loses -{ex} ATK" if ex > 0 else ""
        return (
            f"Disarming Rampart (Self): Any enemy monster that attacks this Barrier is Disarmed for {dur} round(s){ex_en}.",
            [{"kind": "barrier_retaliate_cc", "fx": "disarm", "dur": dur, "v1": ex}],
        )
    if "【امتصاص الروح】" in t:
        v = int(re.search(r"بنسبة (\d+)%", t).group(1))
        return (
            f"Vampiric Wall (Self): Whenever this Barrier absorbs damage, heal your Leader for {v}% of the damage taken.",
            [{"kind": "barrier_absorb_heal", "v1": v}],
        )
    if "【مولّد الأثير】" in t:
        mg = int(re.search(r"\+(\d+) مانا مؤقتة", t).group(1))
        m_hp = re.search(r"\+(\d+) HP", t)
        hp = int(m_hp.group(1)) if m_hp else 0
        ex_en = f" and heals your Leader +{hp} HP" if hp > 0 else ""
        return (
            f"Aether Generator Wall (Self): Once per turn when surviving damage, grants +{mg} temporary Mana{ex_en}.",
            [{"kind": "barrier_survive_mana", "v1": mg, "v2": hp}],
        )
    if "【برج المعرفة】" in t:
        th = int(re.search(r"تلقى (\d+)\+ ضرر", t).group(1))
        return (
            f"Archive Tower (Self): Whenever this Barrier absorbs {th}+ cumulative damage, draw 1 card.",
            [{"kind": "barrier_survive_draw", "v1": th}],
        )
    if "【سقف الضرر】" in t:
        cap = int(re.search(r"تتجاوز (\d+) ضرر", t).group(1))
        return (
            f"Armored Cap Wall (Self): Any single incoming hit against this Barrier is capped at {cap} maximum damage.",
            [{"kind": "damage_cap_armor", "v1": cap}],
        )
    if "【امتصاص السحر】" in t:
        ic = int(re.search(r"مقابل -(\d+) دفاع", t).group(1))
        return (
            f"Spell Intercept Wall (Self): Once per turn, intercepts and cancels an enemy offensive spell for -{ic} DEF.",
            [{"kind": "spell_intercept", "v1": ic}],
        )
    if "【جدار الحمم】" in t:
        sv = int(re.search(r"بـ (\d+) تراكمات حرق", t).group(1))
        return (
            f"Magma Retaliation Wall (Self): Any enemy monster that attacks this Barrier suffers {sv} Burn stacks.",
            [{"kind": "barrier_retaliate_dot", "fx": "burn", "v1": sv}],
        )
    if "【جدار السموم】" in t:
        sv = int(re.search(r"بـ (\d+) تراكمات سم", t).group(1))
        return (
            f"Venom Retaliation Wall (Self): Any enemy monster that attacks this Barrier suffers {sv} Poison stacks.",
            [{"kind": "barrier_retaliate_dot", "fx": "poison", "v1": sv}],
        )
    if "【جدار الأشواك】" in t:
        sv = int(re.search(r"بـ (\d+) تراكمات نزيف", t).group(1))
        return (
            f"Crimson Thorn Wall (Self): Any enemy monster that attacks this Barrier suffers {sv} Bleed stacks.",
            [{"kind": "barrier_retaliate_dot", "fx": "bleed", "v1": sv}],
        )
    if "【استنزاف القوة】" in t:
        wk = int(re.search(r"يفقد -(\d+) هجوم", t).group(1))
        return (
            f"Sapping Wall (Self): Any enemy monster that attacks this Barrier permanently loses -{wk} ATK.",
            [{"kind": "barrier_retaliate_dot", "fx": "weaken", "v1": wk}],
        )
    if "【انفجار الانهيار】" in t:
        bd = int(re.search(r"ويلحق (\d+) ضرراً", t).group(1))
        return (
            f"Explosive Ruin (Last Breath): When destroyed, explodes to deal {bd} damage to all enemy monsters.",
            [{"kind": "lb_dmg_all", "v1": bd}],
        )
    if "【ضريح الوصية】" in t:
        lh = int(re.search(r"\+(\d+) HP", t).group(1))
        return (
            f"Sanctuary Ruin (Last Breath): When destroyed, restores +{lh} HP to your Leader.",
            [{"kind": "lb_heal_leader", "v1": lh}],
        )
    if "【بوابة الأرواح】" in t:
        cap = int(re.search(r"≤ (\d+) مانا", t).group(1))
        return (
            f"Necro Gate (Last Breath): When destroyed, revives a monster (cost <= {cap} Mana) from your graveyard.",
            [{"kind": "lb_revive", "cap": cap}],
        )
    if "【الحصن المتشقق】" in t:
        wd = int(re.search(r"\(0/(\d+)\)", t).group(1))
        return (
            f"Fracturing Citadel (Self): On surviving its first hit, spawns a 0/{wd} Stone Wall token in an empty slot.",
            [{"kind": "barrier_wall_split", "v1": wd}],
        )
    if "【محراب التطهير】" in t:
        hd = int(re.search(r"\+(\d+) دفاع", t).group(1))
        return (
            f"Purifying Shrine (Aura): Start of turn, cleanses negative statuses from adjacent allies and heals them +{hd} DEF.",
            [{"kind": "cleanse_heal_aura", "v1": hd}],
        )
    if "【حصن الحماسة】" in t:
        av = int(re.search(r"\+(\d+) هجوم", t).group(1))
        return (
            f"War Banner Bastion (Aura): Adjacent allied monsters gain +{av} ATK while this Barrier stands.",
            [{"kind": "aura_adj_atk", "v1": av}],
        )
    if "【برج التدريع】" in t:
        dv = int(re.search(r"\+(\d+) دفاع", t).group(1))
        return (
            f"Shielding Bastion (Aura): Start of turn, grants +{dv} DEF to adjacent allied monsters.",
            [{"kind": "turn_heal_aura", "v1": dv}],
        )
    if "【حصن الضريبة】" in t:
        tx = int(re.search(r"\+(\d+) مانا إضافية", t).group(1))
        m_wk = re.search(r"المقابل -(\d+)", t)
        wk = int(m_wk.group(1)) if m_wk else 0
        ex_en = f" and weakens the opposing enemy by -{wk} ATK" if wk > 0 else ""
        return (
            f"Taxing Citadel (Aura): While standing, enemy active skills cost +{tx} extra Mana{ex_en}.",
            [{"kind": "barrier_skill_tax_aura", "v1": tx, "v2": wk}],
        )
    if "【درع الخلود】" in t:
        rv = int(re.search(r"ويتجدد \+(\d+) دفاع", t).group(1))
        return (
            f"Undying Bulwark (Self): Survives its first lethal blow at 1 DEF and regenerates +{rv} DEF each turn.",
            [{"kind": "undying"}, {"kind": "turn_heal_aura", "v1": rv}],
        )

    raise ValueError(f"Unmapped Barrier text: {t}")


def main():
    wb_p = openpyxl.load_workbook(PLAN_XLSX, data_only=True)
    ws_p = wb_p["الحواجز الضعيفة للتدعيم"]

    updates = {}
    for r in ws_p.iter_rows(min_row=2, values_only=True):
        if not r[0]:
            continue
        cid = int(r[0])
        new_def = int(r[5])
        ar_prop = str(r[8]).strip()
        en_txt, p_ops = map_barrier_from_ar(ar_prop, new_def)
        updates[cid] = {
            "def": new_def,
            "ar_desc": ar_prop,
            "en_txt": en_txt,
            "passives": p_ops,
        }

    print(f"Mapped {len(updates)} / 154 Barriers cleanly!")

    # 1. Update Python cards_v2_2270.json
    with open(PY_JSON, "r", encoding="utf-8") as f:
        py_data = json.load(f)
    py_hit = 0
    for c in py_data["cards"]:
        cid = int(c.get("id", 0))
        if cid in updates:
            u = updates[cid]
            c["def"] = u["def"]
            c["passives"] = u["passives"]
            c["p_cnt"] = len(u["passives"])
            py_hit += 1
    with open(PY_JSON, "w", encoding="utf-8") as f:
        json.dump(py_data, f, ensure_ascii=False, indent=2)
    print(f"[1/4] Updated {py_hit} Barriers in {PY_JSON}")

    # 2. Update Unity cards_10000.json (preserve any Hidden Stance actives!)
    with open(UNITY_JSON, "r", encoding="utf-8") as f:
        u_data = json.load(f)
    u_cards = u_data["cards"] if isinstance(u_data, dict) else u_data
    u_hit = 0
    for c in u_cards:
        cid = int(c.get("id", 0))
        if cid in updates:
            u = updates[cid]
            c["def"] = u["def"]
            c["passives_text"] = u["en_txt"]
            c["passives"] = [u["en_txt"]]
            try:
                v2 = json.loads(c.get("v2_ops_json") or "{}")
            except Exception:
                v2 = {}
            v2["is_barrier"] = True
            v2["is_all_attack"] = False
            v2["passives"] = u["passives"]
            v2.setdefault("actives", [])
            c["v2_ops_json"] = json.dumps(v2, ensure_ascii=False)
            u_hit += 1
    with open(UNITY_JSON, "w", encoding="utf-8") as f:
        json.dump(u_data, f, ensure_ascii=False, indent=2)
    print(f"[2/4] Updated {u_hit} Barriers in {UNITY_JSON}")

    # 3. Update Unity cards_ar.json
    with open(AR_JSON, "r", encoding="utf-8") as f:
        ar_data = json.load(f)
    ar_list = ar_data["cards"] if isinstance(ar_data, dict) else ar_data
    ar_hit = 0
    for c in ar_list:
        cid = int(c.get("id", 0))
        if cid in updates:
            c["desc"] = updates[cid]["ar_desc"]
            ar_hit += 1
    with open(AR_JSON, "w", encoding="utf-8") as f:
        json.dump(ar_data, f, ensure_ascii=False, indent=2)
    print(f"[3/4] Updated {ar_hit} Barriers in {AR_JSON}")

    # 4. Update Master Excel (التصنيف الشامل.xlsx)
    wb_m = openpyxl.load_workbook(MASTER_XLSX)
    ws_m = wb_m["التصنيف الشامل مع وصف المهارات "]
    m_hit = 0
    for row in ws_m.iter_rows(min_row=2):
        val = row[0].value
        if val is None:
            continue
        try:
            cid = int(val)
        except (TypeError, ValueError):
            continue
        if cid in updates:
            u = updates[cid]
            row[8].value = len(u["passives"])    # Col 9: P count
            row[12].value = u["def"]             # Col 13: DEF
            row[13].value = u["ar_desc"]         # Col 14: Arabic desc
            row[15].value = u["en_txt"]          # Col 16: Live Engine Skills (EN)
            row[16].value = json.dumps({"is_barrier": True, "passives": u["passives"]}, ensure_ascii=False)
            m_hit += 1
    wb_m.save(MASTER_XLSX)
    print(f"[4/4] Updated {m_hit} Barriers in {MASTER_XLSX}")

    kinds = sorted({p["kind"] for u in updates.values() for p in u["passives"]})
    print("Passive kinds used across 154 Barriers:", kinds)


if __name__ == "__main__":
    main()
