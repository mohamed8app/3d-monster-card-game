#!/usr/bin/env python3
"""
Engine-Level Duplicate Analyzer (Reads ONLY executable Engine Ops from cards_v2_2270.json — ZERO description parsing).
Produces two branches:
  1. exact  : Exact Match including every numeric value, status, duration, and mana cost.
  2. effect : Effect Family Match (same mechanical effect regardless of numeric values / mana).
"""
from __future__ import annotations

import json
import os
from collections import Counter, defaultdict
from typing import Any

CARDS_V2_JSON = os.path.join(r"d:\deck game", "Arena_Lab_V2", "data", "cards_v2_2270.json")

CAT_AR = {
    "active": "سكيل وحش",
    "passive": "باسف وحش",
    "spell": "سحر",
    "covenant": "عهد",
    "leader": "قائد",
    "ready_zero": "جاهز بالمحرك (0)",
}

# V4.4 Mechanics implemented in Python + Unity engines (0 cards assigned yet — ready to distribute!)
ENGINE_READY_MECHANICS = [
    ("sleep",     "السُّبات / النوم (Sleep +40% ضرر إيقاظ)",       "fx='sleep' | ينام الوحش (لا هجوم ولا مهارة) وأول ضربة توقظه بضرر +40%"),
    ("anti_heal", "الجرح الغائر / منع العلاج (Anti-Heal)",         "fx='anti_heal' | يمنع الوحش أو القائد من تلقي أي علاج لعدد أدوار"),
    ("blind",     "العمى (Blind — هجوم عشوائي)",                   "fx='blind' | يوجّه الهجوم العادي للوحش المصاب إلى هدف عدو عشوائي"),
    ("berserk",   "الهيجان الأعمى (Berserk +45% هجوم / ارتداد 3)", "fx='berserk' | يمنح +45% هجوم ويقفل المهارات النشطة مع ضرر ذاتي 3 عند الهجوم"),
]

OP_KIND_AR = {
    # Active / Spell core ops
    "dmg_single": "ضرر وحش فردي",
    "aoe_enemy": "ضرر جماعي للأعداء",
    "cleave_enemy": "ضرر كاسح للأعداء",
    "dmg_leader": "ضرر مباشر لقائد الخصم",
    "heal_leader": "شفاء القائد",
    "aoe_ally": "دعم/شفاء جماعي للحلفاء",
    "buff_ally": "تعزيز وحش حليف",
    "debuff_enemy": "إضعاف وحش عدو",
    "recall_enemy": "إرجاع وحش عدو لليد",
    "recall_ally": "إرجاع وحش حليف لليد",
    "recall_spell": "استرجاع بطاقة سحر",
    "spawn_token": "استدعاء توكن",
    "spawn_tokens": "استدعاء توكنات",
    "gain_temp_mana": "كسب مانا مؤقتة",
    "temp_mana": "كسب مانا مؤقتة",
    "perm_mana": "كسب مانا دائمة",
    "pure_draw": "سحب أوراق",
    "revive_board": "بعث وحش من المقبرة",
    "execute_enemy": "إعدام وحش عدو",
    "mind_control": "السيطرة على وحش عدو",
    "grant_double_strike": "منح ضربة مزدوجة",
    "mirror_aether_strike": "ضربة أثيرية منعكسة",
    "corpse_explosion": "انفجار الجثث (مقبرة)",
    "arm_stance_a": "وضعية A (تبديل A/B)",
    "arm_stance_b": "وضعية B (تبديل A/B)",
    "copy_card": "نسخ بطاقة",
    "copy_monster": "نسخ وحش",
    "clone_ally": "استنساخ وحش حليف",
    "clone_enemy": "استنساخ وحش عدو",
    "steal_card": "سرقة بطاقة من الخصم",
    "transform_enemy": "تحويل وحش عدو",
    "silence_enemy": "إسكات وحش عدو",
    "cleanse_ally": "تطهير وحش حليف",
    # Passive core ops
    "haste": "سرعة هجوم فوري (Haste)",
    "evasion": "مراوغة (Evasion)",
    "reflect": "عكس ضرر (Reflect)",
    "taunt": "استفزاز وحماية (Taunt)",
    "cleave": "هجوم كاسح (Cleave)",
    "cleanse_heal_aura": "هالة تطهير وشفاء",
    "rooted_immune_regen": "تجديد ومناعة التثبيت",
    "barrier_retaliate_dot": "ردّ ضرر مستمر عند ضرب الحاجز",
    "env_summon": "تفعيل/ترقية البيئة عند الاستدعاء",
    "turn_heal_aura": "هالة شفاء كل دور",
    "life_leech": "امتصاص حياة (Life Leech)",
    "on_hit_burn": "حرق عند الهجوم",
    "on_hit_poison": "سم عند الهجوم",
    "on_hit_bleed": "نزيف عند الهجوم",
    "on_hit_freeze": "تجميد عند الهجوم",
    "spell_immune": "حصانة من السحر",
    "stealth": "تخفي (Stealth)",
    "lb_heal_leader": "شفاء القائد عند الموت",
    "lb_dmg_leader": "ضرر لقائد الخصم عند الموت",
    "lb_draw": "سحب ورقة عند الموت",
    "lb_spawn": "استدعاء توكن عند الموت",
    "blood_siphon": "امتصاص دم (تطور)",
    "armor": "درع تقليل ضرر ثابت",
    "dmg_reduce": "تقليل الضرر المستلم",
    "thorns": "أشواك (ضرر للمهاجم)",
    "double_strike": "ضربة مزدوجة",
    "overkill": "ضرر فائض لقائد الخصم",
    "regen": "تجديد دفاع كل دور",
    "aura_cleave_pct": "أورا قائد: هجوم كاسح %",
    "aura_dmg_reduce": "أورا قائد: تقليل ضرر",
    "aura_heal_def": "أورا قائد: شفاء/دفاع",
    "aura_skill_power": "أورا قائد: قوة مهارات",
    "aura_tribe_summon_mana": "أورا قائد: تخفيض مانا الاستدعاء",
    "aura_burn": "أورا قائد: ضرر حرق",
    "aura_poison": "أورا قائد: ضرر سم/نزيف",
    "aura_spell_dmg": "أورا قائد: قوة السحر",
    "aura_revive": "أورا قائد: بعث ومقبرة",
    "aura_copy": "أورا قائد: نسخ وسرقة",
    "aura_swarm": "أورا قائد: قطيع وتكاثر",
}

FX_AR = {
    "burn": "حرق",
    "poison": "سم",
    "bleed": "نزيف",
    "freeze": "تجميد",
    "stun": "إغماء",
    "silence": "إسكات",
    "root": "تثبيت",
    "blind": "عمى",
    "weaken": "إضعاف",
    "shield": "درع",
    "regen": "تجديد",
}

COV_DEFAULTS = {
    "max_plays_turn": 99,
    "max_summons_turn": 99,
    "ban_hand_monster_ge": 99,
    "max_board_self": 6,
    "max_hand_self": 7,
}


def _ar_for_kind(kind: str, fx: str = "") -> str:
    base = OP_KIND_AR.get(kind)
    if not base:
        # Smart keyword fallback for readable Arabic hint
        kl = kind.lower()
        if "copy" in kl or "clone" in kl or "mirror" in kl:
            base = f"نسخ/محاكاة ({kind})"
        elif "steal" in kl or "theft" in kl:
            base = f"سرقة ({kind})"
        elif "aoe" in kl:
            base = f"تأثير جماعي ({kind})"
        elif "heal" in kl or "regen" in kl:
            base = f"شفاء/تجديد ({kind})"
        elif "dmg" in kl or "strike" in kl or "blast" in kl:
            base = f"ضرر ({kind})"
        elif "burn" in kl:
            base = f"حرق ({kind})"
        elif "poison" in kl or "venom" in kl:
            base = f"سم ({kind})"
        elif "bleed" in kl:
            base = f"نزيف ({kind})"
        elif "freeze" in kl or "chill" in kl:
            base = f"تجميد ({kind})"
        elif "revive" in kl or "grave" in kl or "corpse" in kl:
            base = f"مقبرة/بعث ({kind})"
        elif "spawn" in kl or "summon" in kl or "token" in kl:
            base = f"استدعاء ({kind})"
        elif "mana" in kl:
            base = f"مانا ({kind})"
        elif "draw" in kl:
            base = f"سحب أوراق ({kind})"
        elif "buff" in kl or "aura" in kl:
            base = f"تعزيز/أورا ({kind})"
        else:
            base = kind
    if fx:
        fx_lbl = FX_AR.get(str(fx).lower(), str(fx))
        return f"{base} + {fx_lbl}"
    return base


def _norm_dict_items(d: dict[str, Any], ignore_keys: set[str] | None = None, defaults: dict[str, Any] | None = None) -> tuple[tuple[str, Any], ...]:
    ign = ignore_keys or set()
    defs = defaults or {}
    items = []
    for k in sorted(d.keys()):
        if k in ign:
            continue
        v = d[k]
        if v is None or v == "" or v is False or v == 0:
            continue
        if k in defs and v == defs[k]:
            continue
        if isinstance(v, list):
            v = tuple(v)
        elif isinstance(v, dict):
            v = tuple(sorted(v.items()))
        items.append((k, v))
    return tuple(items)


def _fmt_params(items: tuple[tuple[str, Any], ...]) -> str:
    if not items:
        return "بدون قيم إضافية"
    return " | ".join(f"{k}={v}" for k, v in items)


def analyze_engine_duplicates(cards_path: str = CARDS_V2_JSON) -> dict[str, Any]:
    with open(cards_path, "r", encoding="utf-8") as f:
        cards = json.load(f).get("cards", [])

    # Each entry: (cat, sig_key) -> {"ar": str, "op_str": str, "params_str": str, "cards": list[dict], "exact_variants": set}
    exact_groups: dict[tuple[str, Any], dict[str, Any]] = {}
    effect_groups: dict[tuple[str, Any], dict[str, Any]] = {}
    self_duplicates: list[dict[str, Any]] = []

    def add_group(store: dict, cat: str, key: Any, ar_lbl: str, op_str: str, params_str: str, card_info: dict, exact_tag: str = "") -> None:
        gk = (cat, key)
        if gk not in store:
            store[gk] = {
                "cat": cat,
                "cat_ar": CAT_AR[cat],
                "ar": ar_lbl,
                "op_str": op_str,
                "params_str": params_str,
                "cards": [],
                "card_ids": set(),
                "variants": Counter(),
            }
        g = store[gk]
        if card_info["id"] not in g["card_ids"]:
            g["card_ids"].add(card_info["id"])
            g["cards"].append(card_info)
        if exact_tag:
            g["variants"][exact_tag] += 1

    for c in cards:
        tp = c.get("type", "")
        cid = int(c.get("id", 0))
        base_card = {
            "id": cid,
            "name": c.get("name", f"#{cid}"),
            "type": tp,
            "element": c.get("element_name", ""),
            "tribe": c.get("tribe_name", ""),
            "playstyle": c.get("playstyle_name", ""),
            "tier": c.get("tier", 0),
            "mana": c.get("mana", 0),
            "is_barrier": bool(c.get("is_barrier")),
            "is_evolving": bool(c.get("is_evolving")),
        }

        if tp == "monster":
            # Self-duplicate check on same card
            pk_cnt = Counter(x.get("kind", "") for x in c.get("passives", []) if x.get("kind"))
            ak_cnt = Counter(x.get("kind", "") for x in c.get("actives", []) if x.get("kind"))
            for kind, cnt in pk_cnt.items():
                if cnt > 1:
                    self_duplicates.append({**base_card, "cat": "passive", "kind": kind, "ar": _ar_for_kind(kind), "repeat": cnt})
            for kind, cnt in ak_cnt.items():
                if cnt > 1:
                    self_duplicates.append({**base_card, "cat": "active", "kind": kind, "ar": _ar_for_kind(kind), "repeat": cnt})

            for a in c.get("actives", []):
                kind = str(a.get("kind") or "")
                if not kind:
                    continue
                fx = str(a.get("fx") or "")
                cost = int(a.get("cost", 0) or 0)
                params = _norm_dict_items(a, ignore_keys={"kind"})
                ex_key = (kind, params)
                eff_key = (kind, fx, a.get("stance_id")) if kind in ("arm_stance_a", "arm_stance_b") else (kind, fx)
                ar_lbl = _ar_for_kind(kind, fx)
                if kind in ("arm_stance_a", "arm_stance_b") and a.get("stance_id") is not None:
                    ar_lbl = f"{ar_lbl} [Stance #{a.get('stance_id')}]"
                p_str = _fmt_params(params)
                c_rec = {**base_card, "op": a}
                add_group(exact_groups, "active", ex_key, ar_lbl, kind, f"مانا {cost} | {p_str}", c_rec)
                add_group(effect_groups, "active", eff_key, ar_lbl, kind + (f" ({fx})" if fx else ""), "", c_rec, exact_tag=f"مانا {cost} ({p_str})")

            for ps in c.get("passives", []):
                kind = str(ps.get("kind") or "")
                if not kind:
                    continue
                fx = str(ps.get("fx") or "")
                params = _norm_dict_items(ps, ignore_keys={"kind"})
                ex_key = (kind, params)
                eff_key = (kind, fx)
                ar_lbl = _ar_for_kind(kind, fx)
                p_str = _fmt_params(params)
                c_rec = {**base_card, "op": ps}
                add_group(exact_groups, "passive", ex_key, ar_lbl, kind, p_str, c_rec)
                add_group(effect_groups, "passive", eff_key, ar_lbl, kind + (f" ({fx})" if fx else ""), "", c_rec, exact_tag=p_str)

        elif tp == "spell":
            so = c.get("spell_ops") or {}
            kind = str(so.get("kind") or "")
            if not kind:
                continue
            fx = str(so.get("fx") or "")
            mana = int(c.get("mana", 0) or 0)
            params = _norm_dict_items(so, ignore_keys={"kind"})
            ex_key = (mana, kind, params)
            eff_key = (kind, fx)
            ar_lbl = _ar_for_kind(kind, fx)
            p_str = _fmt_params(params)
            c_rec = {**base_card, "op": so}
            add_group(exact_groups, "spell", ex_key, ar_lbl, kind, f"مانا {mana} | {p_str}", c_rec)
            add_group(effect_groups, "spell", eff_key, ar_lbl, kind + (f" ({fx})" if fx else ""), "", c_rec, exact_tag=f"مانا {mana} ({p_str})")

        elif tp == "covenant":
            co = c.get("covenant_ops") or {}
            mana = int(c.get("mana", 0) or 0)
            params = _norm_dict_items(co, ignore_keys={"style", "tier"}, defaults=COV_DEFAULTS)
            eff_keys = tuple(k for k, _ in params)
            ex_key = (mana, params)
            eff_key = eff_keys
            op_name = " + ".join(eff_keys) if eff_keys else "empty_covenant"
            ar_lbl = f"عهد: {' + '.join(eff_keys[:3])}" + ("..." if len(eff_keys) > 3 else "")
            p_str = _fmt_params(params)
            c_rec = {**base_card, "op": co}
            add_group(exact_groups, "covenant", ex_key, ar_lbl, op_name, f"مانا {mana} | {p_str}", c_rec)
            add_group(effect_groups, "covenant", eff_key, ar_lbl, op_name, "", c_rec, exact_tag=f"مانا {mana} ({p_str})")

        elif tp == "leader":
            lo = c.get("leader_ops") or {}
            params = _norm_dict_items(lo, ignore_keys={"tribe", "style", "subfaction_id", "subfaction_bonus_pct"})
            eff_keys = tuple(k for k, _ in params)
            ex_key = params
            eff_key = eff_keys
            op_name = " + ".join(eff_keys) if eff_keys else "empty_leader"
            ar_lbl = " + ".join(_ar_for_kind(k) for k in eff_keys) if eff_keys else "قائد بدون أورا"
            p_str = _fmt_params(params)
            c_rec = {**base_card, "op": lo}
            add_group(exact_groups, "leader", ex_key, ar_lbl, op_name, p_str, c_rec)
            add_group(effect_groups, "leader", eff_key, ar_lbl, op_name, "", c_rec, exact_tag=p_str)

    def finalize(store: dict, is_effect_branch: bool) -> list[dict[str, Any]]:
        rows = []
        for g in store.values():
            cnt = len(g["cards"])
            if is_effect_branch:
                v_cnt = len(g["variants"])
                top_v = ", ".join(f"{k} (×{n})" for k, n in g["variants"].most_common(3))
                detail = f"{v_cnt} صيغة/رقم مختلف — أمثلة: {top_v}"
            else:
                detail = g["params_str"]
            rows.append({
                "count": cnt,
                "cat": g["cat"],
                "cat_ar": g["cat_ar"],
                "ar": g["ar"],
                "op_str": g["op_str"],
                "detail": detail,
                "cards": sorted(g["cards"], key=lambda x: x["id"]),
            })
        rows.sort(key=lambda r: (-r["count"], r["cat"], r["op_str"]))
        return rows

    exact_rows = finalize(exact_groups, False)
    effect_rows = finalize(effect_groups, True)

    # Inject engine-implemented mechanics that currently have 0 cards using them
    used_fx = set()
    for c in cards:
        for lst_k in ("actives", "passives"):
            for op in c.get(lst_k, []):
                if op.get("fx"):
                    used_fx.add(str(op["fx"]).lower())
                if op.get("kind"):
                    used_fx.add(str(op["kind"]).lower())
        so = c.get("spell_ops") or {}
        if so.get("fx"):
            used_fx.add(str(so["fx"]).lower())
        if so.get("kind"):
            used_fx.add(str(so["kind"]).lower())

    for fx_key, ar_lbl, desc in ENGINE_READY_MECHANICS:
        if fx_key not in used_fx:
            zero_row = {
                "count": 0,
                "cat": "ready_zero",
                "cat_ar": CAT_AR["ready_zero"],
                "ar": ar_lbl,
                "op_str": fx_key,
                "detail": desc,
                "cards": [],
            }
            exact_rows.append(zero_row)
            effect_rows.append(zero_row)

    return {
        "exact": exact_rows,
        "effect": effect_rows,
        "self_dups": self_duplicates,
    }


if __name__ == "__main__":
    res = analyze_engine_duplicates()
    for br in ("exact", "effect"):
        rows = res[br]
        dups = [r for r in rows if r["count"] > 1]
        print(f"\n=== BRANCH: {br.upper()} (total groups={len(rows)}, duplicated>1={len(dups)}) ===")
        for r in dups[:12]:
            print(f"  x{r['count']:3d} | {r['cat_ar']:9s} | {r['ar'][:36]:36s} | {r['detail'][:70]}")
    print(f"\nSelf-duplicates on same card: {len(res['self_dups'])}")
