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
import re
import sys
from collections import Counter, defaultdict
from typing import Any

_LAB_ROOT = os.path.join(r"d:\deck game", "Arena_Lab_V2")
_LAB_TABS = os.path.join(_LAB_ROOT, "tabs")
for _p in (_LAB_ROOT, _LAB_TABS):
    if _p not in sys.path:
        sys.path.insert(0, _p)

try:
    from arabic_glossary import PASSIVE_AR as _GL_PASSIVE, ACTIVE_AR as _GL_ACTIVE, SPELL_AR as _GL_SPELL
except Exception:
    _GL_PASSIVE, _GL_ACTIVE, _GL_SPELL = {}, {}, {}

CARDS_V2_JSON = os.path.join(_LAB_ROOT, "data", "cards_v2_2270.json")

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
    ("on_summon_bounce_opp", "الإبعاد عند النزول (إرجاع الوحش المقابل ليد الخصم)", "باسف عند النزول: لو نزل أمام وحش عدو (غير متجذّر) يرجعه فوراً ليد الخصم"),
    ("death_return_to_hand", "العودة الأبدية لليد (بدل المقبرة)", "باسف عند الموت: كلما يموت يعود إلى يد صاحبه بدلاً من المقبرة ليُستدعى مجدداً"),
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
    "disarm": "نزع السلاح",
    "sleep": "سُبات/نوم",
    "anti_heal": "منع العلاج",
    "berserk": "هيجان أعمى",
    "spell": "سحر",
    "top_monster": "أقوى وحش في المجموعة",
    "top3_pick2": "اختيار 2 من أعلى 3 بطاقات",
    "none": "",
}

COV_DEFAULTS = {
    "max_plays_turn": 99,
    "max_summons_turn": 99,
    "ban_hand_monster_ge": 99,
    "max_board_self": 6,
    "max_hand_self": 7,
}


def _strip_latin_parens(s: str) -> str:
    """Removes parenthetical English tags like (Haste) or (Evasion) so output is 100% pure Arabic."""
    s = re.sub(r"\s*\([A-Za-z0-9_\s/\-\+%:\.,']+\)", "", s)
    return re.sub(r"\s{2,}", " ", s).strip()


def _ar_for_kind(kind: str, fx: str = "", cat: str = "") -> str:
    # 1. Check live engine Arabic glossary first (direct from Arena_Lab_V2)
    gl_hit = None
    if cat == "passive" and kind in _GL_PASSIVE:
        gl_hit = _GL_PASSIVE[kind][0]
    elif cat == "active" and kind in _GL_ACTIVE:
        gl_hit = _GL_ACTIVE[kind][0]
    elif cat == "spell" and kind in _GL_SPELL:
        gl_hit = _GL_SPELL[kind][0]
    else:
        for gl in (_GL_ACTIVE, _GL_PASSIVE, _GL_SPELL):
            if kind in gl:
                gl_hit = gl[kind][0]
                break

    base = _strip_latin_parens(gl_hit) if gl_hit else _strip_latin_parens(OP_KIND_AR.get(kind, ""))
    if not base:
        kl = kind.lower()
        if "copy" in kl or "clone" in kl or "mirror" in kl:
            base = "نسخ ومحاكاة"
        elif "steal" in kl or "theft" in kl:
            base = "سرقة بطاقة"
        elif "aoe" in kl:
            base = "تأثير جماعي"
        elif "heal" in kl or "regen" in kl:
            base = "شفاء وتجديد"
        elif "dmg" in kl or "strike" in kl or "blast" in kl:
            base = "ضرر مباشر"
        elif "burn" in kl:
            base = "حرق"
        elif "poison" in kl or "venom" in kl:
            base = "سم"
        elif "bleed" in kl:
            base = "نزيف"
        elif "freeze" in kl or "chill" in kl:
            base = "تجميد"
        elif "revive" in kl or "grave" in kl or "corpse" in kl:
            base = "مقبرة وبعث"
        elif "spawn" in kl or "summon" in kl or "token" in kl:
            base = "استدعاء"
        elif "mana" in kl:
            base = "مانا"
        elif "draw" in kl:
            base = "سحب أوراق"
        elif "buff" in kl or "aura" in kl:
            base = "تعزيز وهالة"
        else:
            base = "قدرة خاصة"
    if fx:
        fx_lbl = FX_AR.get(str(fx).lower(), "حالة خاصة")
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


def analyze_engine_duplicates(cards_path: str = CARDS_V2_JSON, approved_ids: set[int] | None = None) -> dict[str, Any]:
    with open(cards_path, "r", encoding="utf-8") as f:
        cards = json.load(f).get("cards", [])
    if approved_ids is not None:
        cards = [c for c in cards if int(c.get("id", 0)) in approved_ids]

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
            slots = _iter_leader_slots(lo)
            if slots:
                for slot_lbl, lk, lp in slots:
                    ex_key = (lk, lp)
                    eff_key = lk
                    ar_lbl = _fmt_leader_slot_ar(lk, lp)
                    p_str = _fmt_params(lp)
                    c_rec = {**base_card, "op": {"kind": lk, **dict(lp)}, "slot_lbl": slot_lbl}
                    add_group(exact_groups, "leader", ex_key, ar_lbl, lk, p_str, c_rec)
                    add_group(effect_groups, "leader", eff_key, ar_lbl, lk, "", c_rec, exact_tag=p_str)
            else:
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


def build_duplicate_lookup(cards_path: str = CARDS_V2_JSON, approved_ids: set[int] | None = None) -> dict[str, Any]:
    """Builds O(1) exact & effect duplicate counts (filtered to approved_ids when provided)."""
    with open(cards_path, "r", encoding="utf-8") as f:
        cards = json.load(f).get("cards", [])
    if approved_ids is not None:
        cards = [c for c in cards if int(c.get("id", 0)) in approved_ids]

    exact_cnt: Counter = Counter()
    effect_cnt: Counter = Counter()
    stats_all_cnt: Counter = Counter()
    stats_tier_cnt: Counter = Counter()
    card_stats: dict[int, tuple[int, int, int]] = {}
    all_kinds: dict[str, set[str]] = {"active": set(), "passive": set(), "spell": set()}
    for fx_k, _, _ in ENGINE_READY_MECHANICS:
        all_kinds["active"].add(fx_k)
        all_kinds["passive"].add(fx_k)
        all_kinds["spell"].add(fx_k)

    for c in cards:
        tp = c.get("type", "")
        cid = int(c.get("id", 0))
        if tp == "monster":
            atk_v = int(c.get("atk", 0) or 0)
            def_v = int(c.get("def", c.get("deff", 0)) or 0)
            t_v = int(c.get("tier", 0) or 0)
            card_stats[cid] = (atk_v, def_v, t_v)
            stats_all_cnt[(atk_v, def_v)] += 1
            stats_tier_cnt[(t_v, atk_v, def_v)] += 1
            for a in c.get("actives", []):
                kind = str(a.get("kind") or "")
                if not kind:
                    continue
                all_kinds["active"].add(kind)
                fx = str(a.get("fx") or "")
                params = _norm_dict_items(a, ignore_keys={"kind"})
                exact_cnt[("active", kind, params)] += 1
                ek = (kind, fx, a.get("stance_id")) if kind in ("arm_stance_a", "arm_stance_b") else (kind, fx)
                effect_cnt[("active", ek)] += 1
            for ps in c.get("passives", []):
                kind = str(ps.get("kind") or "")
                if not kind:
                    continue
                all_kinds["passive"].add(kind)
                fx = str(ps.get("fx") or "")
                params = _norm_dict_items(ps, ignore_keys={"kind"})
                exact_cnt[("passive", kind, params)] += 1
                effect_cnt[("passive", (kind, fx))] += 1
        elif tp == "spell":
            so = c.get("spell_ops") or {}
            kind = str(so.get("kind") or "")
            if kind:
                all_kinds["spell"].add(kind)
                fx = str(so.get("fx") or "")
                mana = int(c.get("mana", 0) or 0)
                params = _norm_dict_items(so, ignore_keys={"kind"})
                exact_cnt[("spell", mana, kind, params)] += 1
                effect_cnt[("spell", (kind, fx))] += 1
        elif tp == "covenant":
            co = c.get("covenant_ops") or {}
            mana = int(c.get("mana", 0) or 0)
            params = _norm_dict_items(co, ignore_keys={"style", "tier"}, defaults=COV_DEFAULTS)
            exact_cnt[("covenant", mana, params)] += 1
            effect_cnt[("covenant", tuple(k for k, _ in params))] += 1
        elif tp == "leader":
            lo = c.get("leader_ops") or {}
            slots = _iter_leader_slots(lo)
            if slots:
                for _, lk, lp in slots:
                    exact_cnt[("leader", lk, lp)] += 1
                    effect_cnt[("leader", lk)] += 1
            else:
                params = _norm_dict_items(lo, ignore_keys={"tribe", "style", "subfaction_id", "subfaction_bonus_pct"})
                exact_cnt[("leader", params)] += 1
                effect_cnt[("leader", tuple(k for k, _ in params))] += 1

    return {
        "exact_cnt": exact_cnt,
        "effect_cnt": effect_cnt,
        "stats_all_cnt": stats_all_cnt,
        "stats_tier_cnt": stats_tier_cnt,
        "card_stats": card_stats,
        "all_kinds": {k: sorted(v) for k, v in all_kinds.items()},
    }


LEADER_PASSIVE_AR_FMT = {
    "turn_grant_blood_siphon_one": lambda v1, v2: "بداية كل دور: يمنح وحشاً واحداً من العشيرة (غير درع وبدون ليتش) سحب دم ذاتي (50%)",
    "sf_summon_perm_def": lambda v1, v2: f"كل وحش جديد من الفصيلة ينزل المعركة بعد القائد يكسب +{v1} دفاع دائم مرة واحدة",
    "kill_heal_self_and_leader": lambda v1, v2: f"عند قتل وحش للخصم: يستعيد القاتل +{v1} دفاع ويعالج القائد +{v2} حياة",
    "sf_kill_allies_perm_atk": lambda v1, v2: f"إذا كان القاتل من الفصيلة: يمنح باقي حلفائك +{v1} هجوم دائم",
    "summon_heal_leader_and_weakest": lambda v1, v2: f"عند استدعاء وحش من العشيرة: يعالج القائد +{v1} حياة وأضعف حليف +{v2} دفاع",
    "sf_turn_start_heal_def": lambda v1, v2: f"بداية كل دور: وحوش الفصيلة تستعيد +{v1} دفاع",
    "spell_heal_weakest_and_leader": lambda v1, v2: f"مع كل بطاقة سحر تلعبها: يعالج أضعف وحش من العشيرة +{v1} دفاع والقائد +{v2} حياة",
    "sf_turn_cleanse_one": lambda v1, v2: "مرة كل دور: يطهّر حليفاً من الفصيلة من كل اللعنات والتعطيل",
    "turn_grant_leech_one": lambda v1, v2: "بداية كل دور: يمنح وحشاً واحداً من العشيرة (غير درع وبدون سحب دم ذاتي) ليتش (25%)",
    "sf_turn_grant_blood_siphon_rand": lambda v1, v2: "بداية كل دور: يمنح وحشاً عشوائياً من الفصيلة (غير درع وبدون ليتش) سحب دم ذاتي (50%)",
    "survive_hit_heal_def": lambda v1, v2: f"عند نجاة وحش من العشيرة من ضربة (مرة كل دور): يستعيد +{v1} دفاع فوراً",
    "sf_survive_hit_perm_def": lambda v1, v2: f"وحوش الفصيلة تكسب +{v1} دفاع دائم عند النجاة من ضربة (مرة كل دور)",
    "turn_start_heal_leader": lambda v1, v2: f"بداية دورك: يعالج القائد +{v1} حياة",
    "sf_presence_bonus_leader_heal": lambda v1, v2: f"بوجود وحش من الفصيلة في ساحتك: يزيد علاج القائد بداية الدور +{v1} حياة إضافية",
    "turn_end_heal_all_tribe_def": lambda v1, v2: f"نهاية دورك: يعالج كل وحوش العشيرة في ساحتك +{v1} دفاع",
    "sf_turn_end_full_def_perm_atk": lambda v1, v2: f"نهاية دورك: إذا كان وحش من الفصيلة مكتمل الدفاع يكسب +{v1} هجوم دائم",
    # Sparta Leaders (8 Leaders — 16 unique passives)
    "turn_start_temp_mana_if_tribe": lambda v1, v2: f"بداية دورك (بوجود وحش من العشيرة): تحصل على +{v1} مانا إضافية لهذا الدور",
    "sf_opp_first_spell_tax": lambda v1, v2: f"بوجود وحش من الفصيلة: تزيد تكلفة أول بطاقة سحر يلعبها الخصم في دوره بـ +{v1} مانا",
    "kill_lock_opp_mana_once": lambda v1, v2: f"عند قتل وحش للخصم (مرة كل دور): قفل {v1} مانا على الخصم في دوره القادم",
    "sf_kill_discard_if_hand_4": lambda v1, v2: f"إذا كان القاتل من الفصيلة ويد الخصم فيها {v1}+ بطاقات: يُلقي الخصم بطاقة عشوائية",
    "first_tribe_summon_disc": lambda v1, v2: f"أول وحش من العشيرة تستدعيه في دورك تكلفته أقل بـ {v1} مانا (بحد أدنى 1)",
    "sf_summon_lock_or_disarm_opp": lambda v1, v2: "عند استدعاء وحش من الفصيلة: تُغلق الخانة المقابلة الفارغة لدور واحد، أو يُنزَع سلاح الوحش المقابل لدور واحد",
    "first_face_hit_draw": lambda v1, v2: f"أول مرة في دورك يضرب فيها وحش من العشيرة قائد الخصم مباشرة: تسحب {v1} بطاقة فوراً",
    "sf_face_hit_bank_mana": lambda v1, v2: f"إذا كان المهاجم من الفصيلة: يُخزّن لك +{v1} مانا إضافية تبدأ بها دورك القادم",
    "aura_opp_skill_tax": lambda v1, v2: f"بوجود وحش من العشيرة في ساحتك: تزيد تكلفة مهارات وحوش الخصم بـ +{v1} مانا",
    "sf_on_opp_skill_ping_leader": lambda v1, v2: f"كلما فعّل الخصم مهارة وبساحتك وحش من الفصيلة: يُلحق القائد {v1} ضرر بقائد الخصم (مرة واحدة)",
    "first_heavy_tribe_refund_mana": lambda v1, v2: f"أول وحش من العشيرة بتكلفة {v2}+ مانا تستدعيه في دورك: يسترد لك {v1} مانا فوراً",
    "sf_summon_silence_strongest_opp": lambda v1, v2: "إذا كان الوحش من الفصيلة: يُسكت أقوى وحش لدى الخصم لمدة دور واحد عند الاستدعاء",
    "outnumber_opp_first_monster_tax": lambda v1, v2: f"طوال ما وحوشك أكثر من الخصم وبساحتك وحش من العشيرة: تزيد تكلفة أول وحش للخصم بـ +{v1} مانا",
    "sf_bonus_vs_barrier": lambda v1, v2: f"وحوش الفصيلة تُلحق +{v1} ضرر إضافي عند مهاجمة الدروع",
    "opp_turn_death_hand_disc": lambda v1, v2: f"عند موت وحش من العشيرة في دور الخصم (مرة/جولة): تنخفض تكلفة بطاقة عشوائية في يدك بـ {v1} مانا",
    "sf_summon_root_opp": lambda v1, v2: "عند استدعاء وحش من الفصيلة: يُثبّت الوحش المقابل للخصم لمدة دور واحد",
    # Pyro Leaders (8 Leaders — 16 unique passives)
    "spell_ping_leader_if_tribe": lambda v1, v2: f"مع كل بطاقة سحر تلعبها وبساحتك وحش من العشيرة: يُلحق القائد {v1} ضرر مباشر بقائد الخصم",
    "sf_combat_splash_leader": lambda v1, v2: f"عند هجوم وحش من الفصيلة على وحش للخصم: يمتد +{v1} ضرر مباشر لقائد الخصم",
    "tribe_death_ping_leader": lambda v1, v2: f"عند موت أي وحش من العشيرة: يُلحق القائد {v1} ضرر مباشر بقائد الخصم",
    "sf_death_aoe_enemies": lambda v1, v2: f"إذا كان الميت من الفصيلة: يُلحق أيضاً {v1} ضرر بكل وحوش الخصم",
    "kill_ping_leader": lambda v1, v2: f"عندما يقتل وحش من العشيرة وحشاً للخصم: يُلحق القائد {v1} ضرر مباشر بقائد الخصم",
    "sf_kill_self_perm_atk": lambda v1, v2: f"إذا كان القاتل من الفصيلة: يكسب القاتل +{v1} هجوم دائم",
    "summon_ping_opp_or_leader": lambda v1, v2: f"عند استدعاء وحش من العشيرة: يُلحق {v1} ضرر بالوحش المقابل للخصم (أو {v1} بقائد الخصم إن كانت فارغة)",
    "sf_skill_power_bonus": lambda v1, v2: f"وحوش الفصيلة تُزاد قوة مهاراتها النشطة بـ +{v1} ضرر",
    "turn_end_ping_leader_if_tribe": lambda v1, v2: f"نهاية دورك (بوجود وحش من العشيرة): يُلحق القائد {v1} ضرر بقائد الخصم",
    "sf_attack_cleave_flat_once": lambda v1, v2: f"عند هجوم وحش من الفصيلة (مرة كل دور): يضرب الوحشين المجاورين للهدف بـ {v1} ضرر",
    "survive_hit_ping_leader_once": lambda v1, v2: f"كلما نجا وحش من العشيرة من ضربة (مرة كل دور): يُلحق القائد {v1} ضرر مباشر بقائد الخصم",
    "sf_combat_25pct_leader_no_barrier": lambda v1, v2: f"عند هجوم وحش من الفصيلة على وحش (غير درع): يسبّب {v1}% من ضرره القتالي لقائد الخصم أيضاً (ولو درع لا)",
    "turn_start_aoe_enemies_if_tribe": lambda v1, v2: f"بداية دورك (بوجود وحش من العشيرة): يُلحق القائد {v1} ضرر بكل وحوش الخصم",
    "sf_bonus_burn_dmg": lambda v1, v2: f"بوجود وحش من الفصيلة: يتلقى كل عدو محترق +{v1} ضرر حرق إضافي كل دور",
    "first_tribe_summon_burn_opp": lambda v1, v2: f"أول وحش من العشيرة تستدعيه في دورك: يُصيب الوحش المقابل للخصم بالحرق ({v1} ضرر لمدة دورين)",
    "sf_summon_burn_other_or_burst": lambda v1, v2: f"إذا كان من الفصيلة: يُشعل أيضاً وحشاً عشوائياً آخر لدى الخصم بالحرق (أو +{v1} ضرر فوري إن كان محترقاً)",
    # Viper Leaders (8 Leaders — 16 unique passives)
    "tribe_attack_bleed": lambda v1, v2: f"عند هجوم وحش من العشيرة على وحش للخصم (غير درع): يُصيبه بالنزيف ({v1} أدوار)",
    "sf_bonus_vs_bleeding": lambda v1, v2: f"إذا هاجم وحش من الفصيلة عدواً نازفاً بالفعل: يُلحق به +{v1} ضرر قتالي إضافي",
    "first_tribe_summon_poison_opp": lambda v1, v2: "أول وحش من العشيرة تستدعيه في دورك: يُصيب الوحش المقابل للخصم بالسم",
    "sf_summon_weaken_opp_perm": lambda v1, v2: f"عند استدعاء وحش من الفصيلة: يُضعِف هجوم الوحش المقابل بـ -{v1} هجوم دائم (-{v2} إذا كان مسموماً أو نازفاً)",
    "tribe_attack_poison": lambda v1, v2: "عند هجوم وحش من العشيرة على وحش للخصم: يُصيبه بالسم",
    "sf_bonus_poison_dmg": lambda v1, v2: f"بوجود وحش من الفصيلة في ساحتك: يتلقى كل عدو مسموم +{v1} ضرر سم إضافي كل دور",
    "turn_start_poison_strongest_opp": lambda v1, v2: f"بداية دورك (بوجود وحش من العشيرة): يُصيب القائد أقوى وحش غير مسموم لدى الخصم بالسم (أو يضربه بـ {v1} إن كان الكل مسموماً)",
    "sf_immune_poison_bleed": lambda v1, v2: "وحوش الفصيلة محصّنة ضد السم والنزيف تماماً",
    "tribe_death_bleed_killer_or_strongest": lambda v1, v2: f"عند موت وحش من العشيرة: يُصيب القائد قاتله أو أقوى عدو (غير درع) بالنزيف ({v1} أدوار)",
    "sf_attack_dot_heal_self": lambda v1, v2: f"عند هجوم وحش من الفصيلة على عدو مسموم أو نازف: يستعيد المهاجم +{v1} دفاع",
    "turn_end_ping_poison_bleed_enemies": lambda v1, v2: f"نهاية دورك (بوجود وحش من العشيرة): يُلحق القائد {v1} ضرر بكل عدو مصاب بالسم أو النزيف",
    "sf_summon_corrode_opp_max_def": lambda v1, v2: f"عند استدعاء وحش من الفصيلة: يُنقص الحد الأقصى لدفاع الوحش المقابل بـ -{v1} (بحد أدنى 1)",
    "spell_poison_random_opp": lambda v1, v2: "مع كل بطاقة سحر تلعبها وبساحتك وحش من العشيرة: يُصيب القائد عدواً عشوائياً بالسم",
    "sf_dot_tick_heal_weakest_once": lambda v1, v2: f"بوجود وحش من الفصيلة (مرة كل دور): عند تضرر عدو من السم أو النزيف، يُعالج أضعف حليف لديك +{v1} دفاع",
    "survive_hit_contagion_attacker_once": lambda v1, v2: f"عند نجاة وحش من العشيرة من ضربة (مرة كل دور): يُصيب المهاجم (غير درع) بالعدوى ({v1} أدوار)",
    "sf_dot_enemy_death_ping_leader": lambda v1, v2: f"بوجود وحش من الفصيلة: عند موت أي عدو مسموم أو نازف أو مصاب بالعدوى، يُلحق القائد {v1} ضرر بقائد الخصم",
    # Bastion Leaders (8 Leaders — 16 unique passives)
    "aura_reduce_leader_dmg_if_tribe": lambda v1, v2: f"بوجود وحش من العشيرة في ساحتك: يتقلّص الضرر المباشر الموجّه لقائدك بـ -{v1} لكل ضربة (بحد أدنى 1)",
    "sf_dmg_reduce_flat": lambda v1, v2: f"وحوش الفصيلة تكسب تقليل ضرر قتالي -{v1} ضد كل ضربة تتلقاها",
    "tribe_reflect_flat": lambda v1, v2: f"بوجود وحش من العشيرة في ساحتك: وحوش العشيرة تعكس {v1} ضرر على كل مهاجم يضربها",
    "sf_on_attacked_weaken_attacker_perm": lambda v1, v2: f"إذا هاجم عدو وحشاً من الفصيلة: يتلقى المهاجم إضعافاً بـ -{v1} هجوم دائم",
    "tribe_summon_perm_def": lambda v1, v2: f"عند استدعاء وحش من العشيرة: يكسب +{v1} دفاع دائم",
    "sf_skill_dmg_cap": lambda v1, v2: f"وحوش الفصيلة لا تتلقى ضرراً من المهارات النشطة للخصم أكثر من {v1} نقاط في الضربة الواحدة",
    "aura_barrier_summon_perm_def": lambda v1, v2: f"بوجود وحش من العشيرة في ساحتك: دروعك وحواجزك تكسب +{v1} دفاع دائم عند نزولها",
    "sf_grant_taunt_if_no_stealth": lambda v1, v2: "وحوش الفصيلة تكسب الاستفزاز تلقائياً (ما لم تمتلك تخفياً)",
    "tribe_anchor_immune_bounce": lambda v1, v2: "كل وحش من العشيرة في ساحتك محصّن ضد الإرجاع لليد والنقل القسري",
    "sf_turn_end_weakest_ally_perm_def": lambda v1, v2: f"نهاية دورك (بوجود وحش من الفصيلة): يكسب أضعف حليف لديك +{v1} دفاع دائم",
    "aura_reduce_spell_skill_dmg_if_tribe": lambda v1, v2: f"بوجود وحش من العشيرة في ساحتك: يتقلّص ضرر السحر والمهارات الموجّه لوحوشك بـ -{v1} لكل ضربة (بحد أدنى 1)",
    "sf_immune_burn_freeze": lambda v1, v2: "وحوش الفصيلة محصّنة ضد الحرق والتجميد تماماً",
    "tribe_attack_survive_perm_def": lambda v1, v2: f"عندما يهاجم وحش من العشيرة ثم ينجو من القتال: يكسب +{v1} دفاع دائم",
    "sf_first_summon_ability_immune_1t": lambda v1, v2: "أول وحش من الفصيلة تستدعيه في دورك: يكسب حصانة ضد المهارات النشطة للخصم لمدة دور واحد",
    "turn_start_strongest_tribe_perm_def": lambda v1, v2: f"بداية دورك (بوجود وحش من العشيرة): يكسب أقوى وحش من العشيرة لديك +{v1} دفاع دائم",
    "sf_on_ally_skill_dmg_reflect_leader": lambda v1, v2: f"بوجود وحش من الفصيلة: كلما تلقى حليف لديك ضرراً من مهارة نشطة للخصم، يعكس القائد {v1} ضرر على الوحش الفاعل",
    # Mirage Leaders (8 Leaders — 16 unique passives)
    "face_hit_steal_opp_deck_every_2t": lambda v1, v2: "أول مرة كل دورين يضرب فيها وحش من العشيرة قائد الخصم مباشرة: يسرق بطاقة عشوائية حقيقية من مجموعة الخصم إلى يدك",
    "sf_death_plant_spy": lambda v1, v2: f"عند موت وحش من الفصيلة: يزرع جاسوساً ({v1} هجوم / {v2} دفاع) في خانة فارغة عند الخصم",
    "first_copied_play_refund_draw": lambda v1, v2: f"أول بطاقة منسوخة أو مسروقة تلعبها في دورك (بوجود وحش من العشيرة): تسترد {v1} مانا وتسحب 1 بطاقة",
    "sf_summon_copy_opp_deck_once": lambda v1, v2: "عند استدعاء وحش من الفصيلة (مرة/دور): ينسخ بطاقة عشوائية من مجموعة الخصم إلى يدك",
    "summon_steal_or_copy_opp_hand_2t": lambda v1, v2: f"عند استدعاء وحش من العشيرة (مرة كل دورين): يسرق بطاقة عشوائية من يد الخصم إذا كان لديه {v1}+ بطاقات (وإلا ينسخها فقط)",
    "sf_opp_extra_draw_copy_once": lambda v1, v2: "بوجود وحش من الفصيلة (مرة/دور): كلما سحب الخصم بطاقة إضافية (غير سحب بداية الدور)، تُنسَخ نفس البطاقة إلى يدك",
    "first_tribe_summon_stealth_1t": lambda v1, v2: "أول وحش من العشيرة تستدعيه في دورك: يكسب التخفي لمدة دور واحد (ما لم يمتلك استفزازاً)",
    "sf_attack_steal_perm_buffs": lambda v1, v2: "عند هجوم وحش من الفصيلة على وحش للخصم: يسرق منه كل بفات الهجوم والدفاع الإيجابية الدائمة وينقلها لنفسه",
    "tribe_evasion_pct": lambda v1, v2: f"بوجود وحش من العشيرة في ساحتك: وحوش العشيرة تكسب +{v1}% مراوغة",
    "sf_kill_gain_stealth_1t": lambda v1, v2: "عند قتل وحش من الفصيلة لوحش للخصم: يكسب القاتل التخفي لمدة دور واحد (ما لم يمتلك استفزازاً)",
    "opp_first_spell_mirror_to_hand": lambda v1, v2: f"أول مرة كل دور يلعب الخصم بطاقة سحر (بوجود وحش من العشيرة): تنعكس نفس التعويذة كنسخة في يدك بتكلفة أقل بـ {v1} مانا",
    "sf_survive_spawn_mirror_token_once": lambda v1, v2: f"عند نجاة وحش من الفصيلة من ضربة (مرة/دور): ينشطر ويستدعي توأماً وهمياً ({v1} هجوم / {v2} دفاع) في خانة فارغة",
    "turn_start_2t_copy_opp_grave": lambda v1, v2: "بداية دورك كل دورين (بوجود وحش من العشيرة): يضع نسخة طيف من آخر وحش مات في مقبرة الخصم بيدك",
    "sf_attack_blind_1t": lambda v1, v2: "عند هجوم وحش من الفصيلة على وحش للخصم (غير درع): يُلقي عليه العمى لمدة دور واحد",
    "survive_hit_adapt_atk_once": lambda v1, v2: f"عندما ينجو وحش من العشيرة من ضربة عدو (مرة/دور): يتكيّف ويكسب +{v1} هجوم دائم (بحد أقصى ما لدى المهاجم)",
    "sf_attack_steal_perm_def": lambda v1, v2: f"عند هجوم وحش من الفصيلة على وحش للخصم: يسرق {v1} دفاع دائم من الهدف ويعطيهما لنفسه",
}


def _iter_leader_slots(lo: dict[str, Any]) -> list[tuple[str, str, tuple]]:
    """Returns [(slot_label, kind, norm_params), ...] for dual-passive Leaders (tribe_passive + sf_passive) or legacy aura."""
    out: list[tuple[str, str, tuple]] = []
    tp = lo.get("tribe_passive")
    sp = lo.get("sf_passive")
    if isinstance(tp, dict) and tp.get("kind"):
        k = str(tp["kind"])
        out.append(("ميزة العشيرة (75%)", k, _norm_dict_items(tp, ignore_keys={"kind"})))
    if isinstance(sp, dict) and sp.get("kind"):
        k = str(sp["kind"])
        out.append(("ميزة الفصيلة (25%)", k, _norm_dict_items(sp, ignore_keys={"kind"})))
    return out


def _fmt_leader_slot_ar(kind: str, params: tuple) -> str:
    d = dict(params)
    v1 = int(d.get("v1", 0) or 0)
    v2 = int(d.get("v2", 0) or 0)
    fn = LEADER_PASSIVE_AR_FMT.get(kind)
    if fn:
        return fn(v1, v2)
    return _ar_for_kind(kind)


ENV_AURA_AR = {
    "Fire":     "لوحوش النار فقط: +5 / +10 / +15 هجوم (Lv1/2/3)",
    "Water":    "لوحوش الماء فقط: تقليل الضرر المستلم -4 / -8 / -12 لكل ضربة (Lv1/2/3)",
    "Nature":   "لوحوش الطبيعة فقط: نمو +4 / +8 / +12 دفاع دائم بداية الدور (Lv1/2/3)",
    "Electric": "لوحوش الكهرباء فقط: تخفيض تكلفة المانا في اليد -1 / -2 / -3 (Lv1/2/3)",
    "Ice":      "لوحوش الجليد فقط: +3 / +6 / +10 هجوم و +4 / +8 / +12 عكس ضرر (Lv1/2/3)",
    "Earth":    "لوحوش الأرض فقط: +7 / +14 / +20 دفاع مستمر و +6 / +12 / +18 عكس ضرر (Lv1/2/3)",
    "Dark":     "لوحوش الظلام فقط: استعادة +5 / +10 / +15 دفاع عند الهجوم (Lv1/2/3)",
    "Light":    "لوحوش النور فقط: +2 / +4 / +6 هجوم و +3 / +6 / +9 دفاع مستمر (Lv1/2/3)",
    "Air":      "لوحوش الهواء فقط: +6% / +12% / +18% مراوغة (مستوى 1/2/3)",
    "Sand":     "لوحوش الرمال فقط: +5% / +10% / +15% مراوغة و +4 / +8 / +12 دفاع مستمر (مستوى 1/2/3)",
}

def _explain_op_human_ar(cat: str, op: dict[str, Any], mana_override: int = 0) -> str:
    """Translates any live engine op dict into 100% natural, zero-code Arabic."""
    kind = str(op.get("kind") or "").strip()
    cost = int(op.get("cost", mana_override) or mana_override or 0)
    v1 = int(op.get("v1", 0) or 0)
    v2 = int(op.get("v2", 0) or 0)
    pct = int(op.get("pct", 0) or 0)
    dur = int(op.get("dur", 0) or 0)
    atk = int(op.get("atk", 0) or 0)
    deff = int(op.get("deff", 0) or 0)
    cnt = int(op.get("cnt", op.get("count", 0)) or 0)
    ev = int(op.get("ev", 0) or 0)
    fx = str(op.get("fx") or "").strip()
    fx_ar = FX_AR.get(fx.lower(), fx) if fx else ""
    fx_tail = f" مع تطبيق {fx_ar}" + (f" لمدة {dur} دور" if dur > 0 else "") if fx_ar else ""
    cost_pre = f"[{cost} مانا] " if cat in ("active", "spell") else ""

    # --- Active Skills & Spells ---
    if kind == "cleave_enemy":
        return f"{cost_pre}يضرب وحشاً عدواً بـ {v1} ضرر ويمتد {v2} ضرر للمجاورين{fx_tail}"
    if kind == "dmg_single":
        if v1 > 0:
            return f"{cost_pre}يلحق {v1} ضرر بوحش عدو واحد{fx_tail}"
        return f"{cost_pre}يستهدف وحشاً عدواً واحداً{fx_tail}"
    if kind == "aoe_enemy":
        return f"{cost_pre}يلحق {v1} ضرر جماعي بكل وحوش الخصم{fx_tail}"
    if kind == "dmg_leader":
        return f"{cost_pre}يلحق {v1} ضرر مباشر بقائد الخصم{fx_tail}"
    if kind == "heal_leader":
        return f"{cost_pre}يعالج قائدك بـ {v1} نقطة حياة"
    if kind == "buff_ally":
        parts = []
        if atk > 0: parts.append(f"+{atk} هجوم")
        if deff > 0: parts.append(f"+{deff} دفاع")
        if ev > 0: parts.append(f"+{ev}% مراوغة")
        if v1 > 0 and not parts: parts.append(f"+{v1} تعزيز")
        tgt = f"لـ {cnt} وحش حليف" if cnt > 1 else "لوحش حليف"
        return f"{cost_pre}يمنح {' و '.join(parts) if parts else 'تعزيز'} {tgt}"
    if kind == "aoe_ally":
        parts = []
        if atk > 0: parts.append(f"+{atk} هجوم")
        if deff > 0: parts.append(f"+{deff} دفاع")
        if v1 > 0 and not parts: parts.append(f"+{v1} علاج/دعم")
        return f"{cost_pre}يمنح {' و '.join(parts) if parts else 'دعم جماعي'} لكل وحوشك"
    if kind == "recall_enemy":
        return f"{cost_pre}يرجّع وحشاً عدواً إلى يد الخصم" + (f" (بحد أقصى تكلفة {op.get('max_cost')})" if op.get("max_cost") else "")
    if kind == "recall_ally":
        return f"{cost_pre}يرجّع وحشاً حليفاً إلى يدك" + (f" ويعالج قائدك {v1}" if v1 > 0 else "")
    if kind == "recall_spell":
        return f"{cost_pre}يسترجع بطاقة سحر من المقبرة إلى يدك"
    if kind in ("spawn_token", "spawn_tokens"):
        n = cnt or v1 or 1
        return f"{cost_pre}يستدعي {n} وحش مساعد (توكن) إلى ساحتك"
    if kind in ("gain_temp_mana", "temp_mana"):
        return f"{cost_pre}يمنحك +{v1 or 1} مانا مؤقتة لهذا الدور"
    if kind == "perm_mana":
        return f"{cost_pre}يمنحك +{v1 or 1} مانا دائمة"
    if kind == "pure_draw":
        return f"{cost_pre}يسحب {v1 or cnt or 1} بطاقة من مجموعتك"
    if kind == "revive_board":
        return f"{cost_pre}يبعث وحشاً من مقبرتك إلى الساحة"
    if kind == "execute_enemy":
        return f"{cost_pre}يعدم وحشاً عدواً فوراً" + (f" (إذا دفاعه أقل من {op.get('exec_below')})" if op.get("exec_below") else "")
    if kind == "mind_control":
        return f"{cost_pre}يسيطر على وحش عدو وينقله لصفّك"
    if kind == "grant_double_strike":
        return f"{cost_pre}يمنح وحشاً حليفاً ضربة مزدوجة"
    if kind == "mirror_aether_strike":
        return f"{cost_pre}ضربة أثيرية تلحق ضرراً حسب مانا الخصم (معامل ×{v1 or 1})"
    if kind == "corpse_explosion":
        return f"{cost_pre}انفجار مقبرة يلحق ضرراً للأعداء حسب عدد موتى المقبرة (قيمة {v1})"
    if kind == "relocate_self":
        return f"{cost_pre}ينقل الوحش إلى خانة أخرى فارغة في ساحتك"
    if kind == "arm_stance_a":
        return f"خيار الموقف الخفي (A): يجهّز فخاً تكتيكياً (قيمة {v1}" + (f" / {v2})" if v2 > 0 else ")")
    if kind == "arm_stance_b":
        return f"خيار الموقف الخفي (B): يجهّز فخاً تكتيكياً بديلاً (قيمة {v1}" + (f" / {v2})" if v2 > 0 else ")")

    # --- Passives ---
    if kind == "haste":
        return "سرعة فورية: يهاجم في نفس دور استدعائه" + (f" مع +{v1} هجوم" if v1 > 0 else "")
    if kind == "evasion":
        return f"مراوغة: فرصة {pct or v1}% لتفادي الهجمات"
    if kind == "reflect":
        return f"عكس ضرر: يردّ {v1 or pct} ضرر لكل من يهاجمه"
    if kind == "taunt":
        return "استفزاز: يجبر الأعداء على مهاجمته أولاً" + (f" (تقليل ضرر {v1})" if v1 > 0 else "")
    if kind == "cleave":
        return f"هجوم كاسح: يمتد {pct or v1}% من ضرر هجومه للوحوش المجاورة"
    if kind == "life_leech":
        return f"امتصاص حياة: يعالج قائدك بمقدار {pct or v1 or 100}% من الضرر"
    if kind == "stealth":
        return "تخفي: لا يمكن استهدافه حتى يهاجم"
    if kind == "spell_immune":
        return "حصانة سحرية: لا يتأثر ببطاقات السحر"
    if kind == "on_hit_burn":
        return f"عند الهجوم: يحرق العدو بـ {v1 or 6} ضرر لمدة {dur or 2} دور"
    if kind == "on_hit_poison":
        return f"عند الهجوم: يسمّم العدو بـ {v1 or 3} ضرر كل دور"
    if kind == "on_hit_bleed":
        return f"عند الهجوم: يصيب العدو بنزيف {v1 or 5} ضرر لمدة {dur or 3} أدوار"
    if kind == "on_hit_contagion":
        return f"عند الهجوم: ينشر عدوى بـ {v1 or 2} ضرر لمدة {dur or 4} أدوار"
    if kind == "turn_heal_aura":
        return f"بداية كل دور: يعالج {v1} دفاع/حياة لحلفائك"
    if kind == "cleanse_heal_aura":
        return f"هالة تطهير وشفاء: يزيل اللعنات ويعالج {v1} دفاع"
    if kind == "rooted_immune_regen":
        return f"ثبات وتجديد: مناعة ضد النقل والتثبيت مع تجديد +{v1} دفاع كل دور"
    if kind == "env_summon":
        return "عند الاستدعاء: يفعّل أو يرقّي بيئة عنصره بمستوى إضافي"
    if kind == "on_summon_bounce_opp":
        return "عند النزول: إذا وُجد وحش عدو في الخانة المقابلة يرجعه فوراً إلى يد الخصم"
    if kind == "death_return_to_hand":
        return "عند الموت: يعود فوراً إلى يد صاحبه بدلاً من المقبرة ليمكن استدعاؤه من جديد"
    if kind == "barrier_retaliate_dot":
        return f"ردّ الحاجز: يصيب أي مهاجم بضرر مستمر ({v1} ضرر){fx_tail}"
    if kind == "blood_siphon":
        return f"امتصاص دم (متطور): يستعيد {pct or v1}% من ضرره كدفاع"
    if kind == "lb_heal_leader":
        return f"عند الموت: يعالج قائدك بـ {v1} نقطة حياة"
    if kind == "lb_burn_boom":
        return f"عند الموت: يحرق الأعداء بـ {v1 or 6} ضرر لمدة {dur or 2} دور"
    if kind == "pack_aura":
        return f"هالة القطيع: يمنح +{v1} هجوم و +{v2} دفاع لكل حليف مجاور"
    if kind == "spell_intercept":
        return f"اعتراض السحر: يلحق {v1} ضرر عند لعب الخصم لبطاقة سحر"

    # Generic 100% pure Arabic fallback using Arena_Lab_V2/tabs/arabic_glossary.py (ZERO English!)
    gl_map = _GL_PASSIVE if cat == "passive" else (_GL_SPELL if cat == "spell" else _GL_ACTIVE)
    gl_entry = gl_map.get(kind) or _GL_ACTIVE.get(kind) or _GL_PASSIVE.get(kind) or _GL_SPELL.get(kind)
    if gl_entry:
        title_ar = _strip_latin_parens(gl_entry[0])
        desc_ar = _strip_latin_parens(gl_entry[1]).rstrip(".")
        ar_core = f"{title_ar}: {desc_ar}"
    else:
        ar_core = _ar_for_kind(kind, fx, cat=cat)
    nums = []
    if v1 > 0: nums.append(f"قيمة {v1}")
    if v2 > 0: nums.append(f"ثانوي {v2}")
    if pct > 0: nums.append(f"نسبة {pct}%")
    if atk > 0: nums.append(f"+{atk} هجوم")
    if deff > 0: nums.append(f"+{deff} دفاع")
    if dur > 0: nums.append(f"لمدة {dur} دور")
    if cnt > 0: nums.append(f"العدد {cnt}")
    extra = f" ({'، '.join(nums)})" if nums else ""
    return f"{cost_pre}{ar_core}{extra}{fx_tail}"


def inspect_single_card_duplicates(c: dict[str, Any], lookup: dict[str, Any]) -> dict[str, Any]:
    """Returns super-clear 100% Arabic per-passive, per-active, and ATK/DEF duplicate results for one chosen card."""
    ex_c = lookup["exact_cnt"]
    ef_c = lookup["effect_cnt"]
    cid = int(c.get("id", 0))
    tp = c.get("type", "")

    passive_lines: list[str] = []
    active_lines: list[str] = []

    if tp == "monster":
        for ps in c.get("passives", []):
            kind = str(ps.get("kind") or "")
            if not kind:
                continue
            fx = str(ps.get("fx") or "")
            params = _norm_dict_items(ps, ignore_keys={"kind"})
            ex_n = ex_c.get(("passive", kind, params), 0)
            ef_n = ef_c.get(("passive", (kind, fx)), 0)
            human_txt = _explain_op_human_ar("passive", ps)
            if ex_n <= 1 and ef_n <= 1:
                st = "🟢 فريد 100% ✓"
            elif ex_n <= 1:
                st = f"🟡 قيمة فريدة ✓ | نفس التأثير بقيم أخرى ×{ef_n}"
            else:
                st = f"🔴 متطابق بالملّي ×{ex_n} | نفس التأثير ×{ef_n}"
            passive_lines.append(f"• {human_txt}  ←  {st}")

        for a in c.get("actives", []):
            kind = str(a.get("kind") or "")
            if not kind:
                continue
            fx = str(a.get("fx") or "")
            params = _norm_dict_items(a, ignore_keys={"kind"})
            ek = (kind, fx, a.get("stance_id")) if kind in ("arm_stance_a", "arm_stance_b") else (kind, fx)
            ex_n = ex_c.get(("active", kind, params), 0)
            ef_n = ef_c.get(("active", ek), 0)
            human_txt = _explain_op_human_ar("active", a)
            if ex_n <= 1 and ef_n <= 1:
                st = "🟢 فريد 100% ✓"
            elif ex_n <= 1:
                st = f"🟡 قيمة فريدة ✓ | نفس التأثير بقيم أخرى ×{ef_n}"
            else:
                st = f"🔴 متطابق بالملّي ×{ex_n} | نفس التأثير ×{ef_n}"
            active_lines.append(f"• {human_txt}  ←  {st}")

        atk_v, def_v, t_v = lookup.get("card_stats", {}).get(cid, (int(c.get("atk", 0) or 0), int(c.get("def", c.get("deff", 0)) or 0), int(c.get("tier", 0) or 0)))
        s_all = lookup.get("stats_all_cnt", {}).get((atk_v, def_v), 0)
        s_tier = lookup.get("stats_tier_cnt", {}).get((t_v, atk_v, def_v), 0)
        if s_all <= 1:
            stats_line = f"الهجوم: {atk_v}   |   الدفاع: {def_v}  ←  🟢 فريد 100% بين المعتمد ✓"
        else:
            stats_line = f"الهجوم: {atk_v}   |   الدفاع: {def_v}  ←  🔴 متطابق في المعتمد ×{s_all} وحوش (منهم ×{s_tier} في تاير T{t_v})"
    elif tp == "spell":
        so = c.get("ops") or c.get("spell_ops") or {}
        kind = str(so.get("kind") or "")
        fx = str(so.get("fx") or "")
        mana = int(c.get("mana", 0) or 0)
        params = _norm_dict_items(so, ignore_keys={"kind"})
        ex_n = ex_c.get(("spell", mana, kind, params), 1)
        ef_n = ef_c.get(("spell", (kind, fx)), 1)
        st = "🟢 فريد 100% ✓" if (ex_n == 1 and ef_n == 1) else (f"🟡 قيمة فريدة ✓ | نفس التأثير ×{ef_n}" if ex_n == 1 else f"🔴 متطابق بالملّي ×{ex_n} | نفس التأثير ×{ef_n}")
        active_lines.append(f"• {_explain_op_human_ar('spell', so, mana_override=mana)}  ←  {st}")
        stats_line = f"بطاقة سحر (تكلفة {mana} مانا)"
    elif tp == "covenant":
        co = c.get("ops") or c.get("covenant_ops") or {}
        mana = int(c.get("mana", 0) or 0)
        params = _norm_dict_items(co, ignore_keys={"style", "tier"}, defaults=COV_DEFAULTS)
        ex_n = ex_c.get(("covenant", mana, params), 1)
        ef_n = ef_c.get(("covenant", tuple(k for k, _ in params)), 1)
        st = "🟢 فريد 100% ✓" if (ex_n == 1 and ef_n == 1) else (f"🟡 قيمة فريدة ✓ | نفس القالب ×{ef_n}" if ex_n == 1 else f"🔴 متطابق بالملّي ×{ex_n}")
        desc_ar = "، ".join(f"{_ar_for_kind(k)} ({v})" if not isinstance(v, bool) else _ar_for_kind(k) for k, v in params)
        passive_lines.append(f"• عهد ({mana} مانا): {desc_ar or 'قواعد العهد'}  ←  {st}")
        stats_line = f"بطاقة عهد (تكلفة {mana} مانا)"
    elif tp == "leader":
        lo = c.get("ops") or c.get("leader_ops") or {}
        slots = _iter_leader_slots(lo)
        if slots:
            for slot_lbl, lk, lp in slots:
                ex_n = ex_c.get(("leader", lk, lp), 1)
                ef_n = ef_c.get(("leader", lk), 1)
                if ex_n <= 1 and ef_n <= 1:
                    st = "🟢 فريد 100% ✓"
                elif ex_n <= 1:
                    st = f"🟡 قيمة فريدة ✓ | نفس الوظيفة ×{ef_n}"
                else:
                    st = f"🔴 متطابق بالملّي ×{ex_n} | نفس الوظيفة ×{ef_n}"
                desc_ar = _fmt_leader_slot_ar(lk, lp)
                passive_lines.append(f"• {slot_lbl}: {desc_ar}  ←  {st}")
        else:
            params = _norm_dict_items(lo, ignore_keys={"tribe", "style", "subfaction_id", "subfaction_bonus_pct"})
            ex_n = ex_c.get(("leader", params), 1)
            ef_n = ef_c.get(("leader", tuple(k for k, _ in params)), 1)
            st = "🟢 فريد 100% ✓" if (ex_n == 1 and ef_n == 1) else f"🔴 متطابق بالملّي ×{ex_n} | نفس الأورا ×{ef_n}"
            desc_ar = "، ".join(f"{_ar_for_kind(k)}: {v}" for k, v in params)
            passive_lines.append(f"• {desc_ar or 'أورا القائد'}  ←  {st}")
        stats_line = "بطاقة قائد (1 مانا | 75% عشيرة + 25% فصيلة)"
    else:
        el_k = c.get("element_name", "")
        env_txt = ENV_AURA_AR.get(el_k, "هالة بيئة دائمة")
        passive_lines.append(f"• هالة البيئة الدائمة: {env_txt}  ←  🟢 فريد 100% ✓")
        stats_line = "بطاقة بيئة دائمة (1 مانا | مستويات 1/2/3)  ←  🟢 فريد 100% ✓"

    return {
        "passives": passive_lines or ["• لا يوجد باسف"],
        "actives": active_lines or ["• لا يوجد سكيل نشط"],
        "stats": stats_line,
    }


def check_card_uniqueness(c: dict[str, Any], lookup: dict[str, Any]) -> tuple[str, str]:
    """Returns (tag: 'uniq'|'eff_dup'|'exact_dup', arabic_badge_text) for any card."""
    ex_c = lookup["exact_cnt"]
    ef_c = lookup["effect_cnt"]
    tp = c.get("type", "")
    max_ex = 1
    max_ef = 1

    if tp == "monster":
        for a in c.get("actives", []):
            kind = str(a.get("kind") or "")
            if not kind:
                continue
            fx = str(a.get("fx") or "")
            params = _norm_dict_items(a, ignore_keys={"kind"})
            ek = (kind, fx, a.get("stance_id")) if kind in ("arm_stance_a", "arm_stance_b") else (kind, fx)
            max_ex = max(max_ex, ex_c.get(("active", kind, params), 0))
            max_ef = max(max_ef, ef_c.get(("active", ek), 0))
        for ps in c.get("passives", []):
            kind = str(ps.get("kind") or "")
            if not kind:
                continue
            fx = str(ps.get("fx") or "")
            params = _norm_dict_items(ps, ignore_keys={"kind"})
            max_ex = max(max_ex, ex_c.get(("passive", kind, params), 0))
            max_ef = max(max_ef, ef_c.get(("passive", (kind, fx)), 0))
    elif tp == "spell":
        so = c.get("ops") or c.get("spell_ops") or {}
        kind = str(so.get("kind") or "")
        if kind:
            fx = str(so.get("fx") or "")
            mana = int(c.get("mana", 0) or 0)
            params = _norm_dict_items(so, ignore_keys={"kind"})
            max_ex = max(max_ex, ex_c.get(("spell", mana, kind, params), 0))
            max_ef = max(max_ef, ef_c.get(("spell", (kind, fx)), 0))
    elif tp == "covenant":
        co = c.get("ops") or c.get("covenant_ops") or {}
        mana = int(c.get("mana", 0) or 0)
        params = _norm_dict_items(co, ignore_keys={"style", "tier"}, defaults=COV_DEFAULTS)
        max_ex = max(max_ex, ex_c.get(("covenant", mana, params), 0))
        max_ef = max(max_ef, ef_c.get(("covenant", tuple(k for k, _ in params)), 0))
    elif tp == "leader":
        lo = c.get("ops") or c.get("leader_ops") or {}
        slots = _iter_leader_slots(lo)
        if slots:
            for _, lk, lp in slots:
                max_ex = max(max_ex, ex_c.get(("leader", lk, lp), 0))
                max_ef = max(max_ef, ef_c.get(("leader", lk), 0))
        else:
            params = _norm_dict_items(lo, ignore_keys={"tribe", "style", "subfaction_id", "subfaction_bonus_pct"})
            max_ex = max(max_ex, ex_c.get(("leader", params), 0))
            max_ef = max(max_ef, ef_c.get(("leader", tuple(k for k, _ in params)), 0))
    else:
        return ("uniq", "بيئة فريدة")

    if max_ex > 1:
        return ("exact_dup", f"مكررة بالملّي ×{max_ex} | نفس التأثير ×{max_ef}")
    if max_ef > 1:
        return ("eff_dup", f"قيمة فريدة ✓ | نفس التأثير ×{max_ef}")
    return ("uniq", "فريدة 100% ✓")


def check_proposed_ability(
    cat: str, kind: str, cost: int, v1: int, pct: int, dur: int, fx: str, lookup: dict[str, Any]
) -> tuple[str, str]:
    """Instant uniqueness check for a newly proposed ability before adding it to a card."""
    ex_c = lookup["exact_cnt"]
    ef_c = lookup["effect_cnt"]
    op: dict[str, Any] = {"kind": kind}
    if cat == "active" and cost > 0:
        op["cost"] = cost
    if v1 > 0:
        op["v1"] = v1
    if pct > 0:
        op["pct"] = pct
    if dur > 0:
        op["dur"] = dur
    if fx:
        op["fx"] = fx

    params = _norm_dict_items(op, ignore_keys={"kind"})
    if cat == "spell":
        ex_n = ex_c.get(("spell", cost, kind, params), 0)
        ef_n = ef_c.get(("spell", (kind, fx)), 0)
    elif cat == "passive":
        ex_n = ex_c.get(("passive", kind, params), 0)
        ef_n = ef_c.get(("passive", (kind, fx)), 0)
    else:
        ex_n = ex_c.get(("active", kind, params), 0)
        ef_n = ef_c.get(("active", (kind, fx)), 0)

    if ex_n == 0 and ef_n == 0:
        return ("uniq", f"فريدة من نوعها 100%! (0 بطاقات تستخدمها — أول بطاقة في اللعبة)")
    if ex_n == 0:
        return ("eff_dup", f"قيمة فريدة ✓ (0 تطابق بالملّي) — لكن نفس التأثير متكرر بقيم مختلفة ×{ef_n} مرة")
    return ("exact_dup", f"مكررة بالملّي ×{ex_n} مرة بنفس الأرقام! (ونفس التأثير إجمالاً ×{ef_n} مرة)")


if __name__ == "__main__":
    res = analyze_engine_duplicates()
    for br in ("exact", "effect"):
        rows = res[br]
        dups = [r for r in rows if r["count"] > 1]
        print(f"\n=== BRANCH: {br.upper()} (total groups={len(rows)}, duplicated>1={len(dups)}) ===")
        for r in dups[:12]:
            print(f"  x{r['count']:3d} | {r['cat_ar']:9s} | {r['ar'][:36]:36s} | {r['detail'][:70]}")
    print(f"\nSelf-duplicates on same card: {len(res['self_dups'])}")
