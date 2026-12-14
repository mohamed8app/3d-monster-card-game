# -*- coding: utf-8 -*-
"""
Arena_Lab_V2 — Tab #17: Comprehensive 1,470-Card Surgical Pricing Advisor (`skill_pricing_tab.py`).

Evaluates EVERY single card across all 1,470 game cards (Monsters, Spells, Covenants, Leaders, Barriers)
AND every Active Skill tier using live telemetry from `BattleEngine`:
  - Surgical Diagnostic Differentiation:
      * Monsters: Diagnoses whether to adjust [Card Mana Cost] (body stats/passives over/under-performing)
        vs [Active Skill Mana Cost] (combat stats balanced/weak, but active skill over-delivering/cheap)
        vs [Passive Magnitude / Base Stats].
      * Spells: Diagnoses whether to adjust [Spell Mana Cost] vs [Spell Effect Magnitude] (e.g. keeping 2 Mana
        for curve consistency while reducing damage from 18 to 13).
      * Covenants & Leaders: Diagnoses [Activation Mana (1..3 / 1..2)] vs [Continuous Aura / Sacrifice Condition].
  - Live Drafter Duplicate vs Singleton Ratio Metric:
      * Measures across all 40 neural brains: % 1-of (Singles / Tech) vs % 2-of (Pairs / Staples).
      * Highlights top cards favored as 1-of singles vs top cards favored as 2-of pairs.
  - Interactive Filter & Mode Toolbar:
      * 🌐 كل البطاقات (1,470)
      * ⚔️ الوحوش والمصدات (1,000)
      * 📜 بطاقات السحر (300)
      * 📜 العهود والقادة (160)
      * ⚡ مهارات الوحوش × التكلفة
"""

from __future__ import annotations

import glob
import json
import math
import os
import statistics
import tkinter as tk
from collections import Counter, defaultdict
from tkinter import ttk
from typing import Any, Callable, Dict, List, Optional, Tuple

from engine.card_model import CardDB, CardDef, DECK_SIZE, extract_settled_deck_ids
from trainer.stats_store import StatsStore
from pace_tab import rtl
from arabic_glossary import (
    ACTIVE_AR,
    ELEM_AR,
    PASSIVE_AR,
    ROLE_AR,
    SPELL_AR,
    TRIBE_AR,
    enable_treeview_sorting,
    explain_card_arabic,
)

BG_DARK = "#0F131A"
BG_PANEL = "#171C26"
BG_CARD = "#1D2432"
BG_BORDER = "#2A3346"
BG_INPUT = "#121721"
FG_TEXT = "#EEF2F9"
FG_MUTED = "#94A6C0"

COL_BLUE = "#3B82F6"
COL_CYAN = "#06B6D4"
COL_GREEN = "#10B981"
COL_GOLD = "#F59E0B"
COL_RED = "#EF4444"
COL_ORANGE = "#F97316"
COL_PURPLE = "#A855F7"
COL_PINK = "#EC4899"

FONT_UI = "Segoe UI"


def compute_skill_impact_value(
    dmg_mon: float,
    dmg_face: float,
    heal_buff: float,
    kills: float,
    disrupt: float,
    util: float,
) -> float:
    """Weighted composite gameplay value produced per single activation of an Active Skill."""
    return (
        1.00 * dmg_mon
        + 1.35 * dmg_face
        + 0.75 * heal_buff
        + 18.0 * kills
        + 10.0 * disrupt
        + 14.0 * util
    )


def recommend_mana_pricing(
    *,
    is_spell: bool,
    cur_cost: int,
    wr: Optional[float],
    uses: int,
    tot_matches: int,
    uses_per_match: float,
    uses_per_card_pm: float,
    median_upcm: float,
    vpm: Optional[float],
    median_vpm: Optional[float],
    kills_pu: float,
    dmg_face_pu: float,
    heal_buff_pu: float,
    card_count: int,
    ar_name: str,
) -> Tuple[str, str, int, str]:
    """Active-skill aggregated pricing recommendation."""
    max_cap = 7 if is_spell else 6
    min_uses = 30 if not is_spell else 25

    if tot_matches < 50:
        return (
            "⚪ بانتظار بيانات",
            "nodata",
            cur_cost,
            f"عدد المباريات المسجلة حالياً ({tot_matches}) أقل من 50 — ابدأ التدريب لتظهر توصيات التسعير الدقيقة.",
        )

    if uses < min_uses or wr is None:
        if uses == 0 and card_count >= 3 and tot_matches >= 200:
            sug = max(1, cur_cost - 1) if cur_cost >= 2 else cur_cost
            if cur_cost >= 2:
                return (
                    "🔵 خفّض -1 مانا",
                    "drop",
                    sug,
                    f"مهارة مهجورة تماماً (0 تفعيل رغم وجودها على {card_count} بطاقات) — خفّض تكلفتها من {cur_cost} إلى {sug} مانا لتنشيطها.",
                )
            return (
                "🟣 قوّي الأثر",
                "buff",
                cur_cost,
                f"مهارة مهجورة (0 تفعيل) وسعرها بالفعل {cur_cost} مانا — قوِّ تأثيرها بـ +25% لجذب اللاعبين.",
            )
        return (
            "⚪ عيّنة صغيرة",
            "nodata",
            cur_cost,
            f"عدد التفعيلات قليل ({uses}) — بانتظار مزيد من المباريات لإصدار توصية تسعير دقيقة.",
        )

    score = 0
    reasons: List[str] = []

    if wr >= 57.0:
        score += 2
        reasons.append(f"فوز مرتفع جداً ({wr:.1f}%)")
    elif wr >= 53.5:
        score += 1
        reasons.append(f"فوز فوق المتوسط ({wr:.1f}%)")
    elif wr <= 43.5:
        score -= 2
        reasons.append(f"فوز منخفض جداً ({wr:.1f}%)")
    elif wr <= 46.5:
        score -= 1
        reasons.append(f"فوز أضعف من المتوسط ({wr:.1f}%)")

    if vpm is not None and median_vpm is not None and median_vpm > 0.1:
        vpm_ratio = vpm / median_vpm
        if vpm_ratio >= 1.90:
            score += 2
            reasons.append(f"عائد هائل لكل مانا ({vpm:.1f} = {vpm_ratio:.1f}× المتوسط)")
        elif vpm_ratio >= 1.35:
            score += 1
            reasons.append(f"عائد مرتفع لكل مانا ({vpm:.1f} = {vpm_ratio:.1f}× المتوسط)")
        elif vpm_ratio <= 0.50:
            score -= 2
            reasons.append(f"عائد ضعيف جداً لكل مانا ({vpm:.1f} = {vpm_ratio:.1f}× المتوسط)")
        elif vpm_ratio <= 0.72:
            score -= 1
            reasons.append(f"عائد أقل من المتوسط ({vpm:.1f} = {vpm_ratio:.1f}× المتوسط)")

    if median_upcm > 1e-6:
        spam_ratio = uses_per_card_pm / median_upcm
        if spam_ratio >= 2.2 and uses_per_match >= (1.2 if not is_spell else 0.12):
            score += 1
            reasons.append(f"تكرار مفرط ({uses_per_match:.2f}/مباراة = {spam_ratio:.1f}× المتوسط)")
        elif spam_ratio <= 0.25 and card_count >= 4 and uses_per_match < 0.25:
            score -= 1
            reasons.append(f"استخدام نادر ({uses_per_match:.2f}/مباراة)")

    if not is_spell:
        if kills_pu >= 0.40 and cur_cost <= 3:
            score += 1
            reasons.append(f"معدل قتل مباشر مرتفع ({kills_pu:.2f} قتلة/تفعيل)")
        if dmg_face_pu >= 18.0 and cur_cost <= 2:
            score += 1
            reasons.append(f"حرق مباشر مرتفع للقائد ({dmg_face_pu:.1f} ضرر/تفعيل)")
        if heal_buff_pu >= 36.0 and cur_cost <= 2:
            score += 1
            reasons.append(f"شفاء/تعزيز ضخم مقابل {cur_cost} مانا ({heal_buff_pu:.1f}/تفعيل)")

    if score >= 3 and cur_cost < max_cap:
        delta = min(2, max_cap - cur_cost)
        sug = cur_cost + delta
        badge = f"🔴 ارفع +{delta} مانا"
        tag = "raise2"
        why = " + ".join(reasons) if reasons else "أداء وتكرار مفرطان"
        return (badge, tag, sug, f"ارفع السعر من {cur_cost} ← {sug} مانا: {why}.")

    if (score >= 1 or (wr >= 55.0 and score >= 0)) and cur_cost < max_cap:
        sug = cur_cost + 1
        badge = "🟠 ارفع +1 مانا"
        tag = "raise1"
        why = " + ".join(reasons) if reasons else f"أداء فوق المتوسط ({wr:.1f}%)"
        return (badge, tag, sug, f"ارفع السعر من {cur_cost} ← {sug} مانا: {why}.")

    if score >= 1 and cur_cost >= max_cap:
        why = " + ".join(reasons) if reasons else f"فوز مرتفع ({wr:.1f}%)"
        return (
            "🔴 خفّض الضرر (سقف مانا)",
            "raise2",
            cur_cost,
            f"وصلت لسقف المانا ({cur_cost}) — اخفض قيمة التأثير بـ 15–20% بدل رفع المانا: {why}.",
        )

    if score <= -2 or (wr <= 44.5 and score <= -1):
        why = " + ".join(reasons) if reasons else f"أداء ضعيف ({wr:.1f}%)"
        if cur_cost >= 2:
            sug = cur_cost - 1
            return ("🔵 خفّض -1 مانا", "drop", sug, f"خفّض السعر من {cur_cost} ← {sug} مانا: {why}.")
        return (
            "🟣 قوّي الأثر (+20%)",
            "buff",
            cur_cost,
            f"سعرها بالفعل {cur_cost} مانا (الحد الأدنى) — قوِّ تأثير [{ar_name}] بـ +20–25%: {why}.",
        )

    why = " + ".join(reasons) if reasons else f"توازن صحي ({wr:.1f}%)"
    return ("🟢 تكلفة مثالية", "ideal", cur_cost, f"تسعير عادل عند {cur_cost} مانا — أبقِها كما هي ({why}).")


def _wilson_ci_95(wins_eff: float, n: int) -> Tuple[float, float]:
    """Computes the 95% Wilson score confidence interval (in %) for win rate."""
    if n <= 0:
        return (0.0, 100.0)
    z = 1.96
    p = max(0.0, min(1.0, wins_eff / float(n)))
    denom = 1.0 + (z * z) / n
    center = p + (z * z) / (2.0 * n)
    half = z * math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * n)) / n)
    lo = max(0.0, (center - half) / denom) * 100.0
    hi = min(1.0, (center + half) / denom) * 100.0
    return (lo, hi)


def build_balance_context(
    db: CardDB,
    card_stats: Dict[str, Dict[str, Any]],
    sp_map: Dict[str, List[int]],
) -> Dict[str, Any]:
    """
    Precomputes exact catalog baselines & live component Win Rates for 5-Lever Mathematical
    Blame Attribution (ATK vs DEF vs Active Skill vs Passive vs Summon Mana):
      1. role_baselines[(mana, role)] = (mean_atk, std_atk, mean_def, std_def)
      2. passive_wrs[kind]            = (wr_pct, total_plays)
      3. active_perf["kind|cost"]     = (wr_pct, vpm_ratio, uses)
    """
    grp: Dict[Tuple[int, str], List[Tuple[int, int]]] = defaultdict(list)
    pas_pl: Dict[str, int] = defaultdict(int)
    pas_wn: Dict[str, float] = defaultdict(float)

    for c in db.cards.values():
        if c.type == "monster":
            r_key = "Barrier" if c.is_barrier else c.role_name
            if not getattr(c, "is_evolving", False) and c.id < 1471:
                grp[(int(c.mana), r_key)].append((int(c.atk), int(c.deff)))
            st = card_stats.get(str(c.id), {})
            pl = int(st.get("played", 0))
            if pl > 0:
                pw = float(st.get("played_wins", 0)) + 0.5 * float(st.get("played_draws", 0))
                seen_p = set()
                for pa in (c.passives or []):
                    pk = str(pa.get("kind", ""))
                    if pk and pk not in seen_p:
                        seen_p.add(pk)
                        pas_pl[pk] += pl
                        pas_wn[pk] += pw

    role_baselines: Dict[Tuple[int, str], Tuple[float, float, float, float]] = {}
    for k, vals in grp.items():
        atks = [v[0] for v in vals]
        defs = [v[1] for v in vals]
        ma = statistics.mean(atks)
        md = statistics.mean(defs)
        sa = statistics.pstdev(atks) if len(atks) >= 2 else 2.5
        sd = statistics.pstdev(defs) if len(defs) >= 2 else 4.0
        role_baselines[k] = (ma, max(2.0, sa), md, max(3.0, sd))

    passive_wrs: Dict[str, Tuple[float, int]] = {}
    for pk, pl in pas_pl.items():
        if pl >= 20:
            passive_wrs[pk] = (100.0 * pas_wn[pk] / pl, pl)

    # Live active skill VPM & WR from sp_map
    raw_vpms: Dict[str, float] = {}
    raw_info: Dict[str, Tuple[Optional[float], int]] = {}
    for skey, acc in (sp_map or {}).items():
        if not isinstance(acc, list) or len(acc) < 10:
            continue
        uses = int(acc[0])
        if uses < 15:
            continue
        mana_s = max(1, int(acc[1]))
        imp = compute_skill_impact_value(
            acc[2] / uses, acc[3] / uses, acc[4] / uses,
            acc[5] / uses, acc[6] / uses, acc[7] / uses,
        )
        eff_c = max(0.5, mana_s / uses)
        raw_vpms[skey] = imp / eff_c
        sides = int(acc[8])
        wr_s = (100.0 * int(acc[9]) / sides) if sides >= 15 else None
        raw_info[skey] = (wr_s, uses)

    med_vpm = statistics.median(raw_vpms.values()) if raw_vpms else 10.0
    active_perf: Dict[str, Tuple[Optional[float], float, int]] = {}
    for skey, vpm_v in raw_vpms.items():
        wr_s, uses = raw_info[skey]
        active_perf[skey] = (wr_s, vpm_v / max(0.5, med_vpm), uses)

    return {
        "role_baselines": role_baselines,
        "passive_wrs": passive_wrs,
        "active_perf": active_perf,
    }


def recommend_card_surgical_pricing(
    card: CardDef,
    st: Dict[str, Any],
    tot_matches: int,
    sp_map: Dict[str, List[int]],
    deck_lift: Optional[float] = None,
    balance_ctx: Optional[Dict[str, Any]] = None,
) -> Tuple[str, str, str, int, str]:
    """
    Surgical Diagnostic Evaluator for ANY card across all 1,500 cards (including Evolving 30).
    Uses Wilson 95% CI + Deck-Adjusted Win-Rate Lift (ΔWR) + Draw-aware WR so weak cards
    carried by strong decks (or strong cards inside weak decks) are NEVER misdiagnosed!
    Returns: (verdict_badge, tag, target_element, suggested_cost, surgical_reason)
    """
    cur_cost = int(card.mana)
    pl = int(st.get("played", 0))
    pw = float(st.get("played_wins", 0)) + 0.5 * float(st.get("played_draws", 0))
    wr = (100.0 * pw / pl) if pl >= 10 else None
    ci_lo, ci_hi = _wilson_ci_95(pw, pl) if pl >= 10 else (0.0, 100.0)
    lift_txt = f" | ΔWR={deck_lift:+.1f}%" if deck_lift is not None else ""

    if tot_matches < 40:
        return (
            "⚪ بانتظار بيانات",
            "nodata",
            "قيد الملاحظة",
            cur_cost,
            f"عدد المباريات المسجلة ({tot_matches}) أقل من 40 — ابدأ جولة تدريب لإصدار التشخيص الجراحي.",
        )

    dr = int(st.get("drafted", 0))
    if pl < 25 or wr is None:
        if pl == 0 and dr >= 20:
            # Genuinely drafted into decks >=20 times yet NEVER played once -> truly overpriced/unplayable!
            if cur_cost >= 2:
                return (
                    "🔵 خفّض -1 مانا (مهجورة باليد)",
                    "drop",
                    "مانا الاستدعاء",
                    cur_cost - 1,
                    f"بطاقة دخلت الديكات {dr:,} مرة لكن لم تُلعب ولا مرة (0 لعب) — خفّض تكلفتها من {cur_cost} ← {cur_cost - 1} مانا.",
                )
            return (
                "🟣 قوّي الأثر (مهجورة باليد)",
                "buff",
                "قوة الأثر",
                cur_cost,
                f"بطاقة دخلت الديكات {dr:,} مرة وسعرها {cur_cost} مانا ولم تُلعب أبداً — قوِّ تأثيرها بـ +25%.",
            )
        if pl >= 10 and wr is not None:
            hint_dir = "يميل للقوة" if wr >= 55.0 else ("يميل للضعف" if wr <= 45.0 else "قريب من التوازن")
            return (
                f"🟡 رصد أولي ({pl} لعب)",
                "nodata",
                "رصد أولي",
                cur_cost,
                f"مؤشر أولي مبكر: فوز {wr:.1f}%{lift_txt} عبر {pl} لعب ({hint_dir}) — يتأكد القرار الجراحي عند 25+ لعب.",
            )
        if pl == 0:
            return (
                "⚪ لم تُجرَّب بالديكات",
                "nodata",
                "غير مختبرة",
                cur_cost,
                f"لم تدخل أي ديك وتُلعب بعد (0 لعب من {tot_matches:,} مباراة) — بانتظار استكشافها في الأجيال القادمة.",
            )
        return (
            "⚪ عيّنة صغيرة",
            "nodata",
            "قيد الملاحظة",
            cur_cost,
            f"لُعبت {pl} مرة فقط (الحد الأدنى 10 للرصد الأولي و25 للقرار الجراحي المؤكد).",
        )

    # Statistical significance guard: require either n >= 40 OR 95% Wilson CI clearly away from 50%!
    stat_sig_high = (wr >= 54.0 and (pl >= 40 or ci_lo > 50.5))
    stat_sig_low = (wr <= 46.0 and (pl >= 40 or ci_hi < 49.5))

    # Deck-Strength Confounding Guard (prevents nerfing mediocre cards riding a 62% deck or buffing gems inside a 38% deck!)
    if stat_sig_high and deck_lift is not None and deck_lift <= -1.5:
        return (
            "🟢 راكبة موجة ديك قوي",
            "ideal",
            "متوازن (لا تضعف)",
            cur_cost,
            f"تحذير إحصائي: فوزها الخام {wr:.1f}% مرتفع، لكنها فعلياً تُنقص ديكها بـ ({deck_lift:+.1f}%)! قوتها ناتجة عن قوة الديك الحامل لها — أبقِها عند {cur_cost} مانا.",
        )
    if stat_sig_low and deck_lift is not None and deck_lift >= 2.5:
        return (
            "🟢 نجمة داخل ديك ضعيف",
            "ideal",
            "متوازن (قوِّ الفئة)",
            cur_cost,
            f"تحذير إحصائي: فوزها الخام {wr:.1f}% منخفض، لكنها ترفع ديكها بـ ({deck_lift:+.1f}%)! البطاقة قوية فعلاً والمشكلة ببقية بطاقات فئتها — لا تعدّلها.",
        )

    # 0. EVOLVING 30 MONSTERS (#1471-#1500) — Stage 1->2->3 Aware Surgical Evaluator!
    if getattr(card, "is_evolving", False) or card.id >= 1471:
        s2_c = int(st.get("evo_s2", 0))
        s3_c = int(st.get("evo_s3", 0))
        s2_pct = (100.0 * s2_c / pl) if pl > 0 else 0.0
        s3_pct = (100.0 * s3_c / pl) if pl > 0 else 0.0
        evo_info = f" | S2:{s2_pct:.0f}% / S3:{s3_pct:.0f}%" if (s2_c > 0 or s3_c > 0) else ""
        if stat_sig_high:
            if s2_c > 0 and s2_pct >= 65.0:
                return (
                    "🔴 صعّب شرط التطور / S2-S3",
                    "raise2" if wr >= 57.5 else "raise1",
                    "شرط التطور",
                    cur_cost,
                    f"وحش متطور مسيطر (فوز {wr:.1f}%{lift_txt}{evo_info}) ويتطور بسهولة مفرطة — صعّب شرط تطوره أو قلّص زيادة المرحلة 2/3 مع إبقاء مانا الاستدعاء ({cur_cost}).",
                )
            if cur_cost < 7:
                sug = cur_cost + 1
                return (
                    f"🟠 ارفع مانا المتطور ({cur_cost}←{sug})",
                    "raise2" if wr >= 57.5 else "raise1",
                    "مانا / سقف التطور",
                    sug,
                    f"وحش متطور فائق القوة (فوز {wr:.1f}%{lift_txt}{evo_info}) عبر {pl:,} لعب — ارفع تكلفة استدعائه لـ {sug} مانا أو قلّص إحصائيات S2/S3.",
                )
            return (
                "🔴 قلّص إحصائيات S2/S3 (سقف 7 مانا)",
                "raise2" if wr >= 57.5 else "raise1",
                "إحصائيات S2/S3",
                cur_cost,
                f"وحش متطور عند سقف المانا (7) وفوزه مفرط ({wr:.1f}%{lift_txt}{evo_info}) — لا ترفع المانا فوق 7؛ قلّص هجوم/دفاع المرحلتين 2 و3 بـ 15–20%.",
            )
        elif stat_sig_low:
            if pl >= 30 and s2_pct < 20.0:
                return (
                    "🟣 سهّل شرط التطور",
                    "buff",
                    "شرط التطور",
                    cur_cost,
                    f"وحش متطور ضعيف (فوز {wr:.1f}%{lift_txt}{evo_info}) ونادراً ما يصل للمرحلة 2 — سهّل شرط التطور أو زِد دفاع المرحلة 1 (+3) ليصمد حتى يتطور.",
                )
            sug = max(1, cur_cost - 1) if cur_cost >= 2 else cur_cost
            return (
                f"🔵 خفّض مانا المتطور ({cur_cost}←{sug})" if sug < cur_cost else "🟣 قوّ S1/S2 للمتطور",
                "drop" if sug < cur_cost else "buff",
                "مانا / المرحلة 1",
                sug,
                f"وحش متطور أضعف من المتوسط (فوز {wr:.1f}%{lift_txt}{evo_info}) — خفّض تكلفته أو ارفع دفاع المرحلة 1 ليكمل مسار تطوره.",
            )
        return (
            "🟢 متطور متوازن",
            "ideal",
            "متوازن",
            cur_cost,
            f"وحش متطور في نطاق متوازن (فوز {wr:.1f}% [CI {ci_lo:.0f}–{ci_hi:.0f}%]{lift_txt}{evo_info} عبر {pl:,} لعب) — أبقِه عند {cur_cost} مانا.",
        )

    # 1. MONSTERS & BARRIERS — 5-Lever Mathematical Blame-Attribution Engine!
    #    Decomposes power into: ATK Z-score | DEF Z-score | Live Active Score | Live Passive Score | Mana Cap (1..7)
    if card.type == "monster":
        role_key = "Barrier" if card.is_barrier else card.role_name
        rb = (balance_ctx or {}).get("role_baselines", {}).get((cur_cost, role_key))
        if rb is not None:
            mu_atk, sd_atk, mu_def, sd_def = rb
        else:
            # Sensible role-aware fallback if called standalone without balance_ctx
            mu_atk = 0.0 if card.is_barrier else (cur_cost * 2.5 + 5.0)
            mu_def = (cur_cost * 10.0 + 26.0) if card.is_barrier else (cur_cost * 5.2 + 12.0)
            sd_atk, sd_def = 2.5, 4.5

        atk_z = 0.0 if card.is_barrier else ((card.atk - mu_atk) / max(2.0, sd_atk))
        def_z = (card.deff - mu_def) / max(3.0, sd_def)

        # Active Skill live attribution score from sp_map
        has_active = bool(card.actives)
        best_act_hi = (-9.0, "", 1, 1.0, 50.0)   # (score, ar_name, cost, vpm_ratio, wr)
        best_act_lo = (+9.0, "", 1, 1.0, 50.0)
        act_perf_map = (balance_ctx or {}).get("active_perf", {})
        if has_active:
            for ac in card.actives:
                ak = str(ac.get("kind", ""))
                ac_cost = int(ac.get("cost", 1))
                ar_nm = ACTIVE_AR.get(ak, (ak, ""))[0]
                ap = act_perf_map.get(f"{ak}|{ac_cost}")
                if ap is not None:
                    a_wr, a_vpm_r, _ = ap
                    wr_term = ((a_wr - 50.0) / 5.0) if a_wr is not None else 0.0
                    vpm_term = (a_vpm_r - 1.0) / 0.45
                    a_sc = 0.55 * wr_term + 0.45 * vpm_term
                    if a_sc > best_act_hi[0]:
                        best_act_hi = (a_sc, ar_nm, ac_cost, a_vpm_r, a_wr if a_wr is not None else 50.0)
                    if a_sc < best_act_lo[0]:
                        best_act_lo = (a_sc, ar_nm, ac_cost, a_vpm_r, a_wr if a_wr is not None else 50.0)
                else:
                    # Fallback if active has <15 uses
                    if best_act_hi[0] < -5.0:
                        best_act_hi = (0.0, ar_nm, ac_cost, 1.0, 50.0)
                    if best_act_lo[0] > 5.0:
                        best_act_lo = (0.0, ar_nm, ac_cost, 1.0, 50.0)

        act_z_hi = best_act_hi[0] if best_act_hi[0] > -5.0 else 0.0
        act_z_lo = best_act_lo[0] if best_act_lo[0] < 5.0 else 0.0

        # Passive global attribution score across all monsters sharing the same passive
        pas_wrs = (balance_ctx or {}).get("passive_wrs", {})
        best_pas_hi = (-9.0, "", 50.0)
        best_pas_lo = (+9.0, "", 50.0)
        for pa in (card.passives or []):
            pk = str(pa.get("kind", ""))
            p_ar = PASSIVE_AR.get(pk, (pk, ""))[0]
            pw_info = pas_wrs.get(pk)
            if pw_info is not None:
                p_wr = pw_info[0]
                p_sc = (p_wr - 50.0) / 4.2
                if p_sc > best_pas_hi[0]:
                    best_pas_hi = (p_sc, p_ar, p_wr)
                if p_sc < best_pas_lo[0]:
                    best_pas_lo = (p_sc, p_ar, p_wr)
            else:
                if best_pas_hi[0] < -5.0:
                    best_pas_hi = (0.0, p_ar, 50.0)
                if best_pas_lo[0] > 5.0:
                    best_pas_lo = (0.0, p_ar, 50.0)

        pas_z_hi = best_pas_hi[0] if best_pas_hi[0] > -5.0 else 0.0
        pas_z_lo = best_pas_lo[0] if best_pas_lo[0] < 5.0 else 0.0

        # Case A: Overperforming Monster (statistically confirmed WR >= 54.0%)
        if stat_sig_high:
            diff_w = max(4.0, wr - 50.0)
            sev_tag = "raise2" if wr >= 57.5 else "raise1"
            diag_vec = f"[تشريح: هـ{atk_z:+.1f}σ | د{def_z:+.1f}σ | مهارة{act_z_hi:+.1f} | باسف{pas_z_hi:+.1f}]"

            # Lever 1: Raise Summon Mana (+1) ONLY if cur_cost < 7 AND overall package is a full tier above!
            multi_hi = sum(1 for v in (atk_z, def_z, act_z_hi, pas_z_hi) if v >= 0.75)
            if cur_cost < 7 and ((atk_z + def_z) >= 1.6 or multi_hi >= 2 or (wr >= 59.0 and atk_z >= 0.35 and def_z >= 0.35)):
                sug = cur_cost + 1
                return (
                    f"🔴 ارفع مانا الوحش ({cur_cost}←{sug})",
                    sev_tag,
                    "مانا الوحش",
                    sug,
                    f"مجموع حزمة الوحش (جسد {card.atk}/{card.deff} + قدرات) يفوق مستوى {cur_cost} مانا بالكامل (فوز {wr:.1f}%{lift_txt}) {diag_vec} — ارفع تكلفة استدعائه لـ {sug} مانا.",
                )

            # Lever 2: Active Skill is the primary driver
            if has_active and act_z_hi >= max(0.70, atk_z, def_z, pas_z_hi):
                _, a_nm, a_cost, a_vpm_r, a_wr = best_act_hi
                if a_cost <= 3:
                    sug_a = a_cost + 1
                    return (
                        f"🟠 ارفع مانا المهارة ({a_cost}←{sug_a})",
                        sev_tag,
                        "مانا المهارة",
                        sug_a,
                        f"المهارة [{a_nm}] هي السبب الأول لتفوق الوحش (عائد {a_vpm_r:.1f}× المتوسط، فوز مهارة {a_wr:.0f}% | وحش {wr:.1f}%{lift_txt}) {diag_vec} — ارفع تكلفتها لـ {sug_a} مانا وأبقِ مانا الوحش {cur_cost}.",
                    )
                pct_cut = min(25, max(15, int(round(diff_w * 2.2))))
                return (
                    f"🔴 قلّص قيمة المهارة (-{pct_cut}%)",
                    sev_tag,
                    "قيمة المهارة",
                    cur_cost,
                    f"المهارة [{a_nm}] مكلفة بالفعل ({a_cost}م) لكنها السبب الأول للتفوق (فوز {wr:.1f}%{lift_txt}) {diag_vec} — قلّص ضررها/أثرها بـ -{pct_cut}% وأبقِ المانا عند {cur_cost}.",
                )

            # Lever 3: Passive is the primary driver across catalog
            if card.passives and pas_z_hi >= max(0.65, atk_z, def_z):
                _, p_nm, p_wr = best_pas_hi
                pct_cut = min(25, max(15, int(round(diff_w * 2.0))))
                return (
                    f"🟣 قلّص أثر الباسف (-{pct_cut}%)",
                    sev_tag,
                    "أثر الباسف",
                    cur_cost,
                    f"الباسف [{p_nm}] متفوق عالمياً ({p_wr:.1f}% عبر بطاقاته) ويقود فوز هذا الوحش ({wr:.1f}%{lift_txt}) {diag_vec} — قلّص قيمة الباسف بـ -{pct_cut}% وأبقِ مانا الاستدعاء {cur_cost}.",
                )

            # Lever 4: ATK is specifically oversized vs (mana, role) baseline
            if (not card.is_barrier) and atk_z >= def_z + 0.35 and atk_z >= 0.25:
                cut_a = max(2, min(6, int(round(diff_w * 0.42 + max(0.0, atk_z) * 1.1))))
                new_a = max(1, card.atk - cut_a)
                return (
                    f"🔴 خفّض الهجوم ({card.atk}←{new_a})",
                    sev_tag,
                    "هجوم الوحش (ATK)",
                    cur_cost,
                    f"هجوم الوحش ({card.atk}) أعلى من متوسط دوره عند {cur_cost} مانا ({mu_atk:.0f}) بينما دفاعه طبيعي ({card.deff}/{mu_def:.0f}) (فوز {wr:.1f}%{lift_txt}) {diag_vec} — خفّض الهجوم فقط إلى {new_a}.",
                )

            # Lever 5: DEF is specifically oversized (or Barrier!)
            if card.is_barrier or (def_z >= atk_z + 0.35 and def_z >= 0.25):
                cut_d = max(3, min(14, int(round(diff_w * 0.80 + max(0.0, def_z) * 2.2))))
                new_d = max(4, card.deff - cut_d)
                return (
                    f"🔴 خفّض الدفاع ({card.deff}←{new_d})",
                    sev_tag,
                    "دفاع الوحش (DEF)",
                    cur_cost,
                    f"دفاع الوحش ({card.deff}) مرتفع جداً مقارنة بمتوسط دوره عند {cur_cost} مانا ({mu_def:.0f}) (فوز {wr:.1f}%{lift_txt}) {diag_vec} — خفّض الدفاع إلى {new_d} وأبقِ المانا عند {cur_cost}.",
                )

            # Lever 6: Mana-7 Boss Cap (NEVER suggest 7->7!) OR balanced body trim
            if cur_cost >= 7:
                if has_active and best_act_hi[2] <= 3:
                    sug_a = best_act_hi[2] + 1
                    return (
                        f"🟠 ارفع مانا المهارة ({best_act_hi[2]}←{sug_a}) [سقف 7م]",
                        sev_tag,
                        "مانا المهارة (سقف 7م)",
                        sug_a,
                        f"وصل الوحش لسقف المانا الأقصى (7) وفوزه مرتفع ({wr:.1f}%{lift_txt}) {diag_vec} — لا ترفع المانا فوق 7؛ ارفع تكلفة مهارته [{best_act_hi[1]}] إلى {sug_a} مانا.",
                    )
                cut_a = 0 if card.is_barrier else max(2, min(5, int(round(diff_w * 0.35))))
                cut_d = max(4, min(10, int(round(diff_w * 0.65))))
                return (
                    f"🔴 خفّض الجسد (-{cut_a} هـ / -{cut_d} د) [سقف 7م]",
                    sev_tag,
                    "هجوم/دفاع (سقف 7م)",
                    cur_cost,
                    f"وحش عند سقف المانا (7) وفوزه مفرط ({wr:.1f}%{lift_txt}) {diag_vec} — لا ترفع المانا فوق 7؛ خفّض إحصائياته إلى {max(0, card.atk - cut_a)}/{max(5, card.deff - cut_d)}.",
                )

            # Clean stat trim when cur_cost < 7 and body is balanced
            cut_a = 0 if card.is_barrier else max(1, min(4, int(round(diff_w * 0.30))))
            cut_d = max(2, min(8, int(round(diff_w * 0.55))))
            return (
                f"🟠 خفّض الجسد (-{cut_a} هـ / -{cut_d} د)",
                sev_tag,
                "هجوم/دفاع الوحش",
                cur_cost,
                f"الوحش متفوق قليلاً ككل ({wr:.1f}%{lift_txt}) دون تجاوز مانا كاملة {diag_vec} — خفّضه جراحياً إلى {max(0, card.atk - cut_a)}/{max(3, card.deff - cut_d)} وأبقِه عند {cur_cost} مانا.",
            )

        # Case B: Underperforming Monster (statistically confirmed WR <= 46.0%)
        elif stat_sig_low:
            diff_l = max(4.0, 50.0 - wr)
            diag_vec = f"[تشريح: هـ{atk_z:+.1f}σ | د{def_z:+.1f}σ | مهارة{act_z_lo:+.1f} | باسف{pas_z_lo:+.1f}]"

            # Lever 1: Drop Summon Mana (-1) ONLY if cur_cost >= 2 AND overall package belongs one tier lower!
            if cur_cost >= 2 and ((atk_z + def_z) <= -1.4 or (wr <= 42.0 and atk_z <= -0.30 and def_z <= -0.30)):
                sug = cur_cost - 1
                return (
                    f"🔵 خفّض مانا الوحش ({cur_cost}←{sug})",
                    "drop",
                    "مانا الوحش",
                    sug,
                    f"إحصائيات الوحش ({card.atk}/{card.deff}) أضعف بكثير من متوسط {cur_cost} مانا ({mu_atk:.0f}/{mu_def:.0f}) (فوز {wr:.1f}%{lift_txt}) {diag_vec} — خفّض تكلفة استدعائه لـ {sug} مانا.",
                )

            # Lever 2: Active Skill is overpriced or weak
            if has_active and (act_z_lo <= min(-0.70, atk_z, def_z, pas_z_lo) or best_act_lo[2] >= max(2, cur_cost)):
                _, a_nm, a_cost, a_vpm_r, _ = best_act_lo
                if a_cost >= 2:
                    sug_a = a_cost - 1
                    return (
                        f"🔵 خفّض مانا المهارة ({a_cost}←{sug_a})",
                        "drop",
                        "مانا المهارة",
                        sug_a,
                        f"مهارة الوحش [{a_nm}] مكلفة ({a_cost}م) وعائدها ضعيف ({a_vpm_r:.1f}×) (فوز {wr:.1f}%{lift_txt}) {diag_vec} — خفّض مانا المهارة إلى {sug_a} مانا.",
                    )
                return (
                    "🟣 قوّ أثر المهارة (+25%)",
                    "buff",
                    "قيمة المهارة",
                    cur_cost,
                    f"مهارة الوحش [{a_nm}] بالفعل 1 مانا لكن عائدها باهت (فوز {wr:.1f}%{lift_txt}) {diag_vec} — ارفع قيمة تأثيرها بـ +25%.",
                )

            # Lever 3: Passive is weak across catalog
            if card.passives and pas_z_lo <= min(-0.65, atk_z, def_z):
                _, p_nm, p_wr = best_pas_lo
                return (
                    "🟣 قوّ أثر الباسف (+25%)",
                    "buff",
                    "أثر الباسف",
                    cur_cost,
                    f"الباسف [{p_nm}] ضعيف عبر الكتالوج ({p_wr:.1f}%) ويُسقط فوز هذا الوحش ({wr:.1f}%{lift_txt}) {diag_vec} — قوِّ قيمة الباسف بـ +25%.",
                )

            # Lever 4: DEF is the weaker stat (or Barrier!)
            if card.is_barrier or def_z < atk_z - 0.35:
                add_d = max(3, min(10, int(round(diff_l * 0.65))))
                return (
                    f"🟣 ارفع الدفاع ({card.deff}←{card.deff + add_d})",
                    "buff",
                    "دفاع الوحش (DEF)",
                    cur_cost,
                    f"دفاع الوحش ({card.deff}) أقل من متوسط دوره عند {cur_cost} مانا ({mu_def:.0f}) ويموت قبل أن يؤثر (فوز {wr:.1f}%{lift_txt}) {diag_vec} — ارفع دفاعه +{add_d}.",
                )

            # Lever 5: ATK is the weaker stat
            if (not card.is_barrier) and (atk_z <= def_z - 0.35 or card.role_name in ("Attacker", "Assassin")):
                add_a = max(2, min(5, int(round(diff_l * 0.38))))
                return (
                    f"🟣 ارفع الهجوم ({card.atk}←{card.atk + add_a})",
                    "buff",
                    "هجوم الوحش (ATK)",
                    cur_cost,
                    f"هجوم الوحش ({card.atk}) أضعف من متوسط دوره عند {cur_cost} مانا ({mu_atk:.0f}) (فوز {wr:.1f}%{lift_txt}) {diag_vec} — ارفع هجومه +{add_a}.",
                )

            # Lever 6: Joint Stat Buff (keeps mana curve intact — ideal for Cost 1-2 under-statted cards!)
            add_a = 0 if card.is_barrier else max(2, min(4, int(round(diff_l * 0.30))))
            add_d = max(3, min(8, int(round(diff_l * 0.55))))
            return (
                f"🟣 قوّ الجسد (+{add_a} هـ / +{add_d} د)",
                "buff",
                "هجوم/دفاع الوحش",
                cur_cost,
                f"الوحش أضعف من مستوى {cur_cost} مانا (فوز {wr:.1f}%{lift_txt}) {diag_vec} — قوّ جسده إلى {card.atk + add_a}/{card.deff + add_d} مع إبقائه عند {cur_cost} مانا.",
            )

        # Case C: Balanced
        else:
            return (
                "🟢 تكلفة مثالية",
                "ideal",
                "متوازن",
                cur_cost,
                f"الوحش وإحصائياته ({card.atk} هـ / {card.deff} د مقابل متوسط دوره {mu_atk:.0f}/{mu_def:.0f}) ومهاراته في توازن ممتاز (فوز {wr:.1f}% [CI {ci_lo:.0f}–{ci_hi:.0f}%]{lift_txt} عبر {pl:,} لعب) — أبقِه عند {cur_cost} مانا.",
            )

    # 2. SPELL CARDS
    elif card.type == "spell":
        sk = str((card.spell_ops or {}).get("kind", ""))
        ar_k = SPELL_AR.get(sk, (sk, ""))[0]

        if stat_sig_high:
            if cur_cost >= 4:
                return (
                    "🔴 خفّض قوة الأثر (-15%)",
                    "raise2" if wr >= 58.0 else "raise1",
                    "أثر السحر",
                    cur_cost,
                    f"السحر مرتفع التكلفة بالفعل ({cur_cost} مانا) وفوزه كاسح ({wr:.1f}%{lift_txt}) — رفع المانا أكثر قد يعطله تماماً، الأفضل تقليص الضرر/الأثر بـ 15–20% مع إبقاء تكلفته.",
                )
            else:
                sug = cur_cost + 1
                return (
                    f"🟠 ارفع مانا السحر ({cur_cost}←{sug}) أو قلّص الأثر",
                    "raise1",
                    "مانا السحر / الأثر",
                    sug,
                    f"سحر قوي وتكراره مرتفع (فوز {wr:.1f}%{lift_txt}) — ارفع تكلفته من {cur_cost} إلى {sug} مانا، أو قلّص ضرره بـ 20% إن رغبت في الحفاظ على سرعة الكيرف.",
                )
        elif stat_sig_low:
            if cur_cost >= 2:
                sug = cur_cost - 1
                return (
                    f"🔵 خفّض مانا السحر ({cur_cost}←{sug})",
                    "drop",
                    "مانا السحر",
                    sug,
                    f"السحر ضعيف الجدوى مقارنة بتكلفته (فوز {wr:.1f}%{lift_txt}) — خفّض تكلفته من {cur_cost} إلى {sug} مانا لتشجيع اللعب به.",
                )
            else:
                return (
                    "🟣 قوّ أثر السحر (+25%)",
                    "buff",
                    "أثر السحر",
                    cur_cost,
                    f"السحر بالفعل عند الحد الأدنى (1 مانا) لكن تأثيره باهت (فوز {wr:.1f}%{lift_txt}) — قوِّ قيمة الضرر/الشفاء بـ +25% ليصبح مؤثراً.",
                )
        else:
            return (
                "🟢 تكلفة مثالية",
                "ideal",
                "متوازن",
                cur_cost,
                f"تسعير السحر عادل ومناسب للكيرف ({cur_cost} مانا، فوز {wr:.1f}%{lift_txt} عبر {pl:,} لعب) — أبقِه كما هو.",
            )

    # 3. COVENANTS & LEADERS
    elif card.type in ("covenant", "leader"):
        is_cov = (card.type == "covenant")
        max_cost = 3 if is_cov else 2
        name_t = "العهد" if is_cov else "القائد"

        if stat_sig_high:
            if cur_cost < max_cost:
                sug = cur_cost + 1
                return (
                    f"🟠 ارفع مانا {name_t} ({cur_cost}←{sug})",
                    "raise1",
                    f"مانا {name_t}",
                    sug,
                    f"هالة {name_t} تحقق فوزاً مرتفعاً ({wr:.1f}%{lift_txt}) مقابل تكلفة {cur_cost} مانا فقط — ارفع تكلفتها لـ {sug} مانا.",
                )
            else:
                return (
                    f"🔴 قلّص أثر هالة {name_t} (-20%)",
                    "raise2",
                    f"هالة {name_t}",
                    cur_cost,
                    f"وصلت للحد الأقصى للتكلفة ({cur_cost} مانا) وفوزها مرتفع ({wr:.1f}%{lift_txt}) — قلّص قوة الهالة بـ 20% أو زِد ضرر التضحية والشروط.",
                )
        elif stat_sig_low:
            if cur_cost >= 2:
                sug = cur_cost - 1
                return (
                    f"🔵 خفّض مانا {name_t} ({cur_cost}←{sug})",
                    "drop",
                    f"مانا {name_t}",
                    sug,
                    f"هالة {name_t} ضعيفة الفائدة مقابل تكلفتها (فوز {wr:.1f}%{lift_txt}) — خفّض تكلفتها من {cur_cost} إلى {sug} مانا.",
                )
            else:
                return (
                    f"🟣 قوّ هالة {name_t}",
                    "buff",
                    f"هالة {name_t}",
                    cur_cost,
                    f"التكلفة بالفعل 1 مانا (الحد الأدنى | فوز {wr:.1f}%{lift_txt}) — قوِّ الميزة التكتيكية أو خفّض الجزاء المفروض على اللاعب.",
                )
        else:
            return (
                "🟢 تكلفة مثالية",
                "ideal",
                "متوازن",
                cur_cost,
                f"تسعير هالة {name_t} متوازن ومقبول ({cur_cost} مانا، فوز {wr:.1f}%{lift_txt}) — أبقِها كما هي.",
            )

    # 4. ENVIRONMENTS
    else:
        return (
            "🟢 تكلفة مثالية",
            "ideal",
            "متوازن",
            cur_cost,
            f"تسعير بطاقة البيئة ({cur_cost} مانا) متوازن ويخدم ساحة القتال.",
        )


class SkillPricingAdvisorTab:
    """Tab #17: Comprehensive 1,470-Card Surgical Pricing Advisor (Arabic RTL)."""

    def __init__(
        self,
        parent: tk.Frame,
        db: CardDB,
        store: StatsStore,
        on_probe_complete: Optional[Callable[[], None]] = None,
    ) -> None:
        self.parent = parent
        self.db = db
        self.store = store
        self.on_probe_complete = on_probe_complete
        # all_cards | monsters | spells | covenants | skill_tier
        self._mode_var = tk.StringVar(value="all_cards")
        self._filter_var = tk.StringVar(value="all")  # all | raise | drop | ideal
        self._search_var = tk.StringVar(value="")
        self._all_rows: List[Dict[str, Any]] = []
        self._filtered_rows: List[Dict[str, Any]] = []
        self._last_metrics: Dict[str, Any] = {}
        self._meta_stats: Dict[str, Any] = {}
        self._build_layout()

    def _build_layout(self) -> None:
        outer = tk.Frame(self.parent, bg=BG_DARK)
        outer.pack(fill="both", expand=True, padx=8, pady=(2, 6))

        self.scroll_canvas = tk.Canvas(outer, bg=BG_DARK, highlightthickness=0)
        vsb = ttk.Scrollbar(outer, orient="vertical", command=self.scroll_canvas.yview)
        self.scroll_canvas.configure(yscrollcommand=vsb.set)
        vsb.pack(side="left", fill="y")
        self.scroll_canvas.pack(side="right", fill="both", expand=True)

        self.inner = tk.Frame(self.scroll_canvas, bg=BG_DARK)
        self._inner_win = self.scroll_canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.inner.bind("<Configure>", lambda _e: self.scroll_canvas.configure(scrollregion=self.scroll_canvas.bbox("all")))
        self.scroll_canvas.bind("<Configure>", lambda e: self.scroll_canvas.itemconfigure(self._inner_win, width=max(400, e.width)))

        # 1. Hero Banner (Pricing Health Score + 5 Verdict KPIs + Live Telemetry Status)
        hero = tk.Frame(self.inner, bg=BG_CARD, highlightbackground=COL_GOLD, highlightthickness=1, padx=14, pady=8)
        hero.pack(fill="x", pady=(2, 6))
        self.cv_hero = tk.Canvas(hero, bg=BG_CARD, height=112, highlightthickness=0)
        self.cv_hero.pack(fill="x")
        self.cv_hero.bind("<Configure>", lambda _e: self._draw_hero_banner())

        # 1.5. Live Drafter Duplicate vs Singleton Meta Ratio Strip
        meta_panel = tk.Frame(self.inner, bg=BG_PANEL, highlightbackground=BG_BORDER, highlightthickness=1, padx=10, pady=6)
        meta_panel.pack(fill="x", pady=(0, 6))
        self.cv_meta = tk.Canvas(meta_panel, bg=BG_PANEL, height=44, highlightthickness=0)
        self.cv_meta.pack(fill="x")
        self.cv_meta.bind("<Configure>", lambda _e: self._draw_meta_strip())

        # 1.75. Live Mana Cost Curve (1..7 Mana) Plays, Share %, Win Rate % & Deck-Adjusted Lift Panel
        cost_panel = self._make_panel(
            self.inner,
            "أداء البطاقات حسب تكلفة المانا (1 ← 7 مانا): عدد مرات اللعب + الحصة % + نسبة الفوز + متوسط رفع الديك ΔWR",
            COL_CYAN,
        )
        cost_panel.pack(fill="x", pady=(0, 6))
        self.cv_cost_curve = tk.Canvas(cost_panel, bg=BG_PANEL, height=118, highlightthickness=0)
        self.cv_cost_curve.pack(fill="x", padx=8, pady=(0, 6))
        self.cv_cost_curve.bind("<Configure>", lambda _e: self._draw_cost_curve_panel())

        # 2. Mode & Filter Toolbar (2 Clean Non-Cramped Rows)
        ctrl = tk.Frame(self.inner, bg=BG_PANEL, highlightbackground=BG_BORDER, highlightthickness=1, padx=10, pady=6)
        ctrl.pack(fill="x", pady=(0, 8))

        # Row 1: Mode radios
        m_box = tk.Frame(ctrl, bg=BG_PANEL)
        m_box.pack(fill="x", pady=(0, 4))
        tk.Label(m_box, text=rtl("نطاق التقييم الجراحي:"), bg=BG_PANEL, fg=FG_MUTED, font=(FONT_UI, 8, "bold")).pack(side="right", padx=(6, 0))
        n_mon = sum(1 for c in self.db.cards.values() if c.type == "monster")
        n_evo = sum(1 for c in self.db.cards.values() if getattr(c, "is_evolving", False) or c.id >= 1471)
        n_sp = sum(1 for c in self.db.cards.values() if c.type == "spell")
        n_cl = sum(1 for c in self.db.cards.values() if c.type in ("covenant", "leader"))
        for val, lbl in (
            ("all_cards", f"🌐 كل البطاقات ({self.db.num_cards:,})"),
            ("monsters", f"⚔️ الوحوش والمصدات ({n_mon:,})"),
            ("evolving", f"🧬 المتطورة ({n_evo})"),
            ("spells", f"📜 السحر ({n_sp})"),
            ("covenants", f"📜 العهود والقادة ({n_cl})"),
            ("skill_tier", "⚡ مهارات × تكلفة"),
        ):
            tk.Radiobutton(
                m_box, text=rtl(lbl), variable=self._mode_var, value=val,
                command=self.refresh,
                bg=BG_PANEL, fg=FG_TEXT, selectcolor=BG_CARD,
                activebackground=BG_PANEL, activeforeground=COL_GOLD,
                font=(FONT_UI, 8, "bold"), cursor="hand2",
            ).pack(side="right", padx=4)

        # Row 2: Verdict Filter radios + Search box
        row2 = tk.Frame(ctrl, bg=BG_PANEL)
        row2.pack(fill="x")

        f_box = tk.Frame(row2, bg=BG_PANEL)
        f_box.pack(side="right")
        tk.Label(f_box, text=rtl("تصفية القرار:"), bg=BG_PANEL, fg=FG_MUTED, font=(FONT_UI, 8, "bold")).pack(side="right", padx=(6, 0))
        for val, lbl, fg in (
            ("all", "الكل", FG_TEXT),
            ("raise", "🔴 ارفع السعر", "#FCA5A5"),
            ("drop", "🔵 خفّض / قوّي", "#93C5FD"),
            ("ideal", "🟢 مثالي", "#86EFAC"),
            ("om_flag", "🌐 دوري 20 / Ablation", "#FBBF24"),
        ):
            tk.Radiobutton(
                f_box, text=rtl(lbl), variable=self._filter_var, value=val,
                command=self._apply_filter_and_fill,
                bg=BG_PANEL, fg=fg, selectcolor=BG_CARD,
                activebackground=BG_PANEL, activeforeground=fg,
                font=(FONT_UI, 8, "bold"), cursor="hand2",
            ).pack(side="right", padx=4)

        s_box = tk.Frame(row2, bg=BG_PANEL)
        s_box.pack(side="left")
        tk.Label(s_box, text=rtl("🔍 بحث سريع:"), bg=BG_PANEL, fg=FG_MUTED, font=(FONT_UI, 8, "bold")).pack(side="right", padx=(4, 0))
        ent = tk.Entry(
            s_box, textvariable=self._search_var, width=26,
            bg=BG_INPUT, fg=FG_TEXT, insertbackground=FG_TEXT, relief="flat",
            font=(FONT_UI, 9), justify="right",
        )
        ent.pack(side="right", ipady=2)
        self._search_var.trace_add("write", lambda *_: self._apply_filter_and_fill())

        # 3. Main Sortable Pricing Table (12 Surgical Columns — Full Width + VSB & HSB!)
        tbl_panel = self._make_panel(
            self.inner,
            "جدول التوصية الجراحية المباشرة لتسعير كل بطاقة ومهارة (يحدد هل التعديل لمانا البطاقة أم مانا المهارة أم قوة الأثر)",
            COL_GOLD,
        )
        tbl_panel.pack(fill="x", pady=(0, 8))

        sp_fr = tk.Frame(tbl_panel, bg=BG_PANEL)
        sp_fr.pack(fill="both", expand=True, padx=8, pady=(2, 8))

        headers = [
            ("reason", "التشخيص الجراحي والنصيحة والسبب الرياضي", 340),
            ("om_col", "الدمج الذكي (دوري 20 + Ablation)", 190),
            ("verdict", "قرار التسعير", 130),
            ("target", "عنصر التعديل", 96),
            ("vpm", "القيمة/مانا", 84),
            ("impact", "الأثر/المواصفات", 116),
            ("wr", "نسبة الفوز", 78),
            ("upm", "لعب/مباراة", 78),
            ("sug", "المقترح", 86),
            ("cur", "الحالي", 66),
            ("cards", "النوع", 70),
            ("skill", "البطاقة / المهارة", 205),
            ("num", "#", 34),
        ]
        self.sp_tree = ttk.Treeview(sp_fr, columns=tuple(c for c, _, _ in headers), show="headings", height=18)
        for c, txt, w in headers:
            self.sp_tree.heading(c, text=rtl(txt))
            self.sp_tree.column(c, width=w, anchor="e" if c in ("skill", "reason", "om_col") else "center")
        self.sp_tree.tag_configure("raise2", foreground="#FCA5A5", background="#2E1619")
        self.sp_tree.tag_configure("raise1", foreground="#FDBA74", background="#2B1F15")
        self.sp_tree.tag_configure("ideal", foreground="#4ADE80", background="#142620")
        self.sp_tree.tag_configure("drop", foreground="#93C5FD", background="#152033")
        self.sp_tree.tag_configure("buff", foreground="#D8B4FE", background="#221730")
        self.sp_tree.tag_configure("nodata", foreground="#94A3B8", background=BG_PANEL)

        sp_vsb = ttk.Scrollbar(sp_fr, orient="vertical", command=self.sp_tree.yview)
        sp_hsb = ttk.Scrollbar(sp_fr, orient="horizontal", command=self.sp_tree.xview)
        self.sp_tree.configure(yscrollcommand=sp_vsb.set, xscrollcommand=sp_hsb.set)
        self.sp_tree._has_hsb = True
        self.sp_tree._hsb_widget = sp_hsb
        sp_hsb.pack(side="bottom", fill="x")
        sp_vsb.pack(side="left", fill="y")
        self.sp_tree.pack(side="right", fill="both", expand=True)
        enable_treeview_sorting(self.sp_tree)
        self.sp_tree.bind("<<TreeviewSelect>>", self._on_row_selected)

        # 4. Drill-Down Inspector (Full Width + VSB & HSB!)
        drill_panel = self._make_panel(
            self.inner,
            "تفاصيل البطاقة أو البطاقات الحاملة للمهارة (اضغط على أي صف بالأعلى لمعرفة بطاقاته بالكامل)",
            COL_PURPLE,
        )
        drill_panel.pack(fill="x", pady=(0, 8))

        self.drill_lbl = tk.Label(
            drill_panel,
            text=rtl("اختر أي صف من الجدول بالأعلى لعرض تفاصيل البطاقة وقدراتها ونسبة فوزها بدقة."),
            bg=BG_PANEL, fg=FG_MUTED, font=(FONT_UI, 8), anchor="e", justify="right",
        )
        self.drill_lbl.pack(fill="x", padx=10, pady=(0, 4))

        dr_fr = tk.Frame(drill_panel, bg=BG_PANEL)
        dr_fr.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        d_headers = [
            ("desc", "تفاصيل القدرة والمهارات", 400),
            ("wr", "فوز البطاقة", 88),
            ("plays", "مرات اللعب", 84),
            ("stats", "الإحصائيات", 110),
            ("scost", "تكلفة المهارة", 90),
            ("mcost", "تكلفة الكارت", 86),
            ("name", "اسم البطاقة", 225),
            ("cid", "ID", 54),
        ]
        self.drill_tree = ttk.Treeview(dr_fr, columns=tuple(c for c, _, _ in d_headers), show="headings", height=9)
        for c, txt, w in d_headers:
            self.drill_tree.heading(c, text=rtl(txt))
            self.drill_tree.column(c, width=w, anchor="e" if c in ("name", "desc") else "center")

        dr_vsb = ttk.Scrollbar(dr_fr, orient="vertical", command=self.drill_tree.yview)
        dr_hsb = ttk.Scrollbar(dr_fr, orient="horizontal", command=self.drill_tree.xview)
        self.drill_tree.configure(yscrollcommand=dr_vsb.set, xscrollcommand=dr_hsb.set)
        self.drill_tree._has_hsb = True
        self.drill_tree._hsb_widget = dr_hsb
        dr_hsb.pack(side="bottom", fill="x")
        dr_vsb.pack(side="left", fill="y")
        self.drill_tree.pack(side="right", fill="both", expand=True)
        enable_treeview_sorting(self.drill_tree)

        # 5. Visual Charts Stacked Vertically at Full Screen Width
        p_right = self._make_panel(self.inner, "ترتيب البطاقات والمهارات حسب القيمة/الفوز (المرشحة لرفع السعر مقابل الخفض)", COL_CYAN)
        p_right.pack(fill="x", pady=(0, 8))
        self.cv_vpm = tk.Canvas(p_right, bg=BG_PANEL, height=235, highlightthickness=0)
        self.cv_vpm.pack(fill="both", expand=True, padx=8, pady=(2, 8))
        self.cv_vpm.bind("<Configure>", lambda _e: self._draw_vpm_chart())

        p_left = self._make_panel(self.inner, "أعلى البطاقات/المهارات تكراراً في المباراة مقابل نسبة الفوز (كاشف الإسبام)", COL_ORANGE)
        p_left.pack(fill="x", pady=(0, 8))
        self.cv_spam = tk.Canvas(p_left, bg=BG_PANEL, height=235, highlightthickness=0)
        self.cv_spam.pack(fill="both", expand=True, padx=8, pady=(2, 8))
        self.cv_spam.bind("<Configure>", lambda _e: self._draw_spam_chart())

    def _make_panel(self, parent: tk.Widget, title: str, accent: str) -> tk.Frame:
        f = tk.Frame(parent, bg=BG_PANEL, highlightbackground=BG_BORDER, highlightthickness=1)
        hdr = tk.Frame(f, bg=BG_PANEL, padx=10, pady=7)
        hdr.pack(fill="x")
        tk.Frame(hdr, bg=accent, width=4, height=15).pack(side="right", padx=(7, 0))
        tk.Label(hdr, text=rtl(title), bg=BG_PANEL, fg=FG_TEXT, font=(FONT_UI, 9, "bold"), anchor="e", justify="right").pack(side="right")
        return f

    def _compute_meta_duplicate_stats(self) -> Dict[str, Any]:
        """Scans active V3 saved_models_v3_decks/*/settled_deck.json (local or remote PC #2) for 1-of vs 2-of ratio."""
        models_dir = getattr(
            self.store,
            "saved_models_dir",
            os.path.abspath(os.path.join(self.store.logs_dir, "..", "saved_models_v3_decks")),
        )
        files = glob.glob(os.path.join(models_dir, "*", "settled_deck.json"))
        total_singles = 0
        total_pairs = 0
        valid_models = 0
        card_single_counts: Dict[int, int] = defaultdict(int)
        card_pair_counts: Dict[int, int] = defaultdict(int)

        for f in files:
            try:
                with open(f, "r", encoding="utf-8") as fp:
                    data = json.load(fp)
                cids = extract_settled_deck_ids(data, expected_len=DECK_SIZE)
                if len(cids) != DECK_SIZE:
                    continue
                valid_models += 1
                for cid, copies in Counter(cids).items():
                    if copies == 1:
                        total_singles += 1
                        card_single_counts[cid] += 1
                    elif copies >= 2:
                        total_pairs += 1
                        card_pair_counts[cid] += 1
            except Exception:
                pass

        tot = total_singles + total_pairs
        s_pct = (100.0 * total_singles / tot) if tot > 0 else 0.0
        p_pct = (100.0 * total_pairs / tot) if tot > 0 else 0.0

        top_singles = sorted(card_single_counts.items(), key=lambda kv: kv[1], reverse=True)[:4]
        top_pairs = sorted(card_pair_counts.items(), key=lambda kv: kv[1], reverse=True)[:4]

        return {
            "models_count": valid_models,
            "total_singles": total_singles,
            "total_pairs": total_pairs,
            "single_pct": s_pct,
            "pair_pct": p_pct,
            "top_singles": [(self.db.get(cid).name, cnt) for cid, cnt in top_singles if self.db.get(cid)],
            "top_pairs": [(self.db.get(cid).name, cnt) for cid, cnt in top_pairs if self.db.get(cid)],
        }

    def _compute_cost_curve_stats(self) -> List[Dict[str, Any]]:
        """Computes per-mana-cost (1..7) total plays, share %, play-weighted WR %, and average ΔWR lift."""
        ex = self.store.excitement or {}
        re_d = ex.get("resource_economy") or {}
        ccp = re_d.get("card_cost_played") or [0] * 8
        ccw = re_d.get("card_cost_wins") or [0] * 8
        tot_plays = max(1, sum(int(x) for x in ccp))

        lifts_map = self.store.compute_card_deck_adjusted_lifts() if hasattr(self.store, "compute_card_deck_adjusted_lifts") else {}
        lift_num: Dict[int, float] = defaultdict(float)
        lift_den: Dict[int, int] = defaultdict(int)
        for cid, (lv, pl_l, _) in lifts_map.items():
            c = self.db.cards.get(cid)
            if c is not None:
                bucket = max(0, min(7, int(c.mana)))
                lift_num[bucket] += lv * pl_l
                lift_den[bucket] += pl_l

        out: List[Dict[str, Any]] = []
        for cost in range(1, 8):
            pl = int(ccp[cost]) if cost < len(ccp) else 0
            wn = int(ccw[cost]) if cost < len(ccw) else 0
            share = (100.0 * pl / tot_plays) if sum(int(x) for x in ccp) > 0 else 0.0
            wr = (100.0 * wn / pl) if pl >= 10 else None
            avg_lift = (lift_num[cost] / lift_den[cost]) if lift_den[cost] >= 10 else None
            out.append({
                "cost": cost,
                "played": pl,
                "wins": wn,
                "share": share,
                "wr": wr,
                "avg_lift": avg_lift,
            })
        return out

    def _draw_cost_curve_panel(self) -> None:
        cv = getattr(self, "cv_cost_curve", None)
        if cv is None:
            return
        cv.delete("all")
        w = max(780, cv.winfo_width())
        h = max(112, cv.winfo_height())
        tiers = getattr(self, "_cost_curve_stats", None) or []
        if not tiers or sum(t["played"] for t in tiers) == 0:
            cv.create_text(
                w / 2, h / 2,
                text=rtl("بانتظار مباريات التدريب لعرض منحنى أداء تكلفة المانا (1 ← 7 مانا)..."),
                fill=FG_MUTED, font=(FONT_UI, 9),
            )
            return

        # Auto-diagnostic summary line on top
        valid_t = [t for t in tiers if t["wr"] is not None]
        if len(valid_t) >= 2:
            lo_t = min(valid_t, key=lambda x: x["wr"])
            hi_t = max(valid_t, key=lambda x: x["wr"])
            gap = hi_t["wr"] - lo_t["wr"]
            diag_col = COL_RED if gap >= 10.0 else (COL_GOLD if gap >= 6.0 else COL_GREEN)
            diag_txt = (
                f"أضعف فئة: [{lo_t['cost']} مانا] ({lo_t['wr']:.1f}% فوز | {lo_t['share']:.1f}% حصة)  •  "
                f"أقوى فئة: [{hi_t['cost']} مانا] ({hi_t['wr']:.1f}% فوز | {hi_t['share']:.1f}% حصة)  •  "
                f"الفجوة: {gap:.1f}%"
            )
            cv.create_text(w - 10, 12, text=rtl(diag_txt), fill=diag_col, font=(FONT_UI, 8, "bold"), anchor="e")

        # 7 RTL tier cards (Cost 1 on right -> Cost 7 on left)
        n_cards = len(tiers)
        pad_x = 8
        gap_x = 8
        card_w = (w - 2 * pad_x - gap_x * (n_cards - 1)) / n_cards
        y1, y2 = 24, h - 6

        for idx, t in enumerate(tiers):
            x2 = w - pad_x - idx * (card_w + gap_x)
            x1 = x2 - card_w
            cx = (x1 + x2) / 2.0
            wr = t["wr"]
            lv = t["avg_lift"]
            if wr is None:
                col = FG_MUTED
            elif wr >= 52.0:
                col = COL_ORANGE
            elif wr <= 42.0:
                col = COL_RED
            elif wr <= 46.0:
                col = COL_GOLD
            else:
                col = COL_GREEN

            cv.create_rectangle(x1, y1, x2, y2, fill=BG_CARD, outline=col, width=1)
            cv.create_text(cx, y1 + 13, text=rtl(f"{t['cost']} مانا"), fill=FG_TEXT, font=(FONT_UI, 9, "bold"))
            wr_s = f"{wr:.1f}%" if wr is not None else "--"
            cv.create_text(cx, y1 + 33, text=wr_s, fill=col, font=(FONT_UI, 13, "bold"))
            cv.create_text(
                cx, y1 + 52,
                text=rtl(f"{t['played']:,} لعب ({t['share']:.1f}%)"),
                fill=FG_MUTED, font=(FONT_UI, 7, "bold"),
            )
            lv_s = f"ΔWR {lv:+.1f}%" if lv is not None else "ΔWR --"
            lv_col = COL_GREEN if (lv is not None and lv >= 0.5) else (COL_RED if (lv is not None and lv <= -1.5) else FG_MUTED)
            cv.create_text(cx, y1 + 67, text=lv_s, fill=lv_col, font=(FONT_UI, 7, "bold"))

            # Mini visual WR bar along bottom edge (25%..65% scale, golden tick at 50%)
            bx1, bx2 = x1 + 8, x2 - 8
            by1, by2 = y2 - 10, y2 - 4
            cv.create_rectangle(bx1, by1, bx2, by2, fill="#141923", outline="")
            if wr is not None:
                frac = max(0.05, min(1.0, (wr - 25.0) / 40.0))
                cv.create_rectangle(bx1, by1, bx1 + (bx2 - bx1) * frac, by2, fill=col, outline="")
            x50 = bx1 + (bx2 - bx1) * ((50.0 - 25.0) / 40.0)
            cv.create_line(x50, by1 - 2, x50, by2 + 2, fill=COL_GOLD, width=1)

    def _load_open_meta_cross_intel(self) -> Dict[str, Any]:
        """
        Smart Cross-League Side-by-Side Loader (ZERO raw data mixing!):
        Reads sibling `logs_open_meta_league/balance_report_open_meta.json`,
        `ablation_top20_report.json`, and `saved_models_open_meta/*/settled_deck.json`
        relative to the active store root (works identically for Local AND Remote PC #2 Y:\\).
        """
        base_root = os.path.abspath(os.path.join(self.store.logs_dir, ".."))
        om_league_dir = os.path.join(base_root, "logs_open_meta_league")
        om_models_dir = os.path.join(base_root, "saved_models_open_meta")

        pick_map: Dict[int, Dict[str, Any]] = {}
        ablation_map: Dict[int, Dict[str, Any]] = {}
        om_gen = 0
        has_om = False

        # 1. Scan settled Open Meta 20 decks for live Pick Density across ALL picked cards
        deck_files = glob.glob(os.path.join(om_models_dir, "open_*", "settled_deck.json"))
        if deck_files:
            m_cnt: Counter = Counter()
            c_cnt: Counter = Counter()
            for df in deck_files:
                try:
                    with open(df, "r", encoding="utf-8") as fp:
                        raw = json.load(fp)
                    cids = extract_settled_deck_ids(raw, expected_len=DECK_SIZE)
                    if len(cids) == DECK_SIZE:
                        has_om = True
                        om_gen = max(om_gen, int(raw.get("generation", 0)))
                        for cid_i, copies in Counter(cids).items():
                            m_cnt[int(cid_i)] += 1
                            c_cnt[int(cid_i)] += int(copies)
                except Exception:
                    pass
            for cid_i, mc in m_cnt.items():
                pick_map[cid_i] = {"models_picking": int(mc), "total_copies": int(c_cnt[cid_i]), "play_wr_pct": None}

        # 2. Enrich with balance_report_open_meta.json (gen + WR + Lift for Top-30 staples)
        bal_p = os.path.join(om_league_dir, "balance_report_open_meta.json")
        if os.path.isfile(bal_p):
            try:
                with open(bal_p, "r", encoding="utf-8") as fp:
                    bal = json.load(fp)
                if isinstance(bal, dict):
                    has_om = True
                    om_gen = max(om_gen, int(bal.get("generation", 0)))
                    for row in (bal.get("top_30_staples") or []):
                        cid_i = int(row.get("card_id", 0))
                        if cid_i > 0:
                            cur = pick_map.setdefault(cid_i, {})
                            cur["models_picking"] = int(row.get("models_picking", cur.get("models_picking", 0)))
                            cur["total_copies"] = int(row.get("total_copies", cur.get("total_copies", 0)))
                            cur["play_wr_pct"] = row.get("play_wr_pct")
                            cur["lift_pp"] = row.get("deck_adjusted_lift_pp")
            except Exception:
                pass

        # 3. Load Top-20 Staple Ablation Verdict (`BROKEN_CARRY` / `STRONG_STAPLE` / `PASSENGER_OR_REPLACABLE`)
        abl_p = os.path.join(om_league_dir, "ablation_top20_report.json")
        if os.path.isfile(abl_p):
            try:
                with open(abl_p, "r", encoding="utf-8") as fp:
                    abl = json.load(fp)
                if isinstance(abl, dict):
                    has_om = True
                    for row in (abl.get("cards") or []):
                        cid_i = int(row.get("card_id", 0))
                        if cid_i > 0:
                            ablation_map[cid_i] = {
                                "verdict": str(row.get("verdict", "")),
                                "delta_pp": float(row.get("delta_pp", 0.0)),
                                "models_picking": int(row.get("models_picking", 0)),
                                "wr_with": float(row.get("wr_with_pct", 0.0)),
                                "wr_without": float(row.get("wr_without_pct", 0.0)),
                            }
            except Exception:
                pass

        return {
            "has_om": has_om,
            "generation": om_gen,
            "pick_map": pick_map,
            "ablation_map": ablation_map,
            "ablation_count": len(ablation_map),
            "broken_count": sum(1 for v in ablation_map.values() if v.get("verdict") == "BROKEN_CARRY"),
        }

    def _compute_cross_league_signal(self, row: Dict[str, Any], om_intel: Dict[str, Any]) -> Tuple[str, bool]:
        """Combines 42-Model Pricing Verdict + Open Meta 20 Pick Density + Ablation into one clear Smart Signal."""
        if not om_intel.get("has_om"):
            return ("⏳ بانتظار الدوري الحر (20)", False)

        cards: List[CardDef] = row.get("cards") or []
        if len(cards) != 1:
            return ("--", False)
        cid = int(cards[0].id)
        tag = str(row.get("tag", ""))
        pk = (om_intel.get("pick_map") or {}).get(cid)
        ab = (om_intel.get("ablation_map") or {}).get(cid)
        m_cnt = int(pk.get("models_picking", 0)) if pk else (int(ab.get("models_picking", 0)) if ab else 0)

        if ab is not None:
            v = ab["verdict"]
            dp = float(ab["delta_pp"])
            if v == "BROKEN_CARRY":
                if tag in ("raise2", "raise1"):
                    return (f"🔴 Nerf مؤكد 100% ({m_cnt}/20 | Δ{dp:+.1f}%)", True)
                return (f"🟠 كسر ميتا حر ({m_cnt}/20 | Δ{dp:+.1f}%)", True)
            if v == "STRONG_STAPLE":
                return (f"🟡 ركيزة حرة ({m_cnt}/20 | Δ{dp:+.1f}%)", True)
            return (f"🟢 راكبة موجة ({m_cnt}/20 | Δ{dp:+.1f}%)", True)

        if m_cnt >= 8:
            wr_om = pk.get("play_wr_pct") if pk else None
            wr_t = f" | {wr_om:.0f}%" if wr_om is not None else ""
            if tag in ("raise2", "raise1"):
                return (f"🔥 مرشحة Nerf ({m_cnt}/20{wr_t})", True)
            return (f"🔥 شائعة حراً ({m_cnt}/20{wr_t})", True)

        if m_cnt >= 3:
            return (f"🌐 حُر ({m_cnt}/20)", True)

        if tag in ("raise2", "raise1") and m_cnt <= 1:
            return (f"✅ تآزر فصيلي صحي ({m_cnt}/20 حُر)", False)

        if tag in ("drop", "buff") and m_cnt == 0:
            return ("🔵 Buff مؤكد (0/20 حُر)", False)

        if m_cnt > 0:
            return (f"🌐 حُر ({m_cnt}/20)", False)
        return ("0/20 حُر", False)

    def refresh(self) -> None:
        self._om_intel = self._load_open_meta_cross_intel()
        self._meta_stats = self._compute_meta_duplicate_stats()
        self._cost_curve_stats = self._compute_cost_curve_stats()
        self._compute_rows()
        self._apply_filter_and_fill()
        self._draw_hero_banner()
        self._draw_meta_strip()
        self._draw_cost_curve_panel()
        self._draw_spam_chart()
        self._draw_vpm_chart()

    def _diagnose_ablation_surgical_lever(
        self,
        c: CardDef,
        bal_ctx: Dict[str, Any],
        dp_ab: float,
    ) -> Tuple[str, str, int, str]:
        """
        Automatic 5-Lever Surgical Blame Advisor for Ablation-confirmed broken cards:
        Inspects (1) Active Skills, (2) Passives, (3) Body ATK/DEF vs mana/role baseline,
        and (4) Card Mana Cost, and returns exact (verdict, target_lever, suggested_cost, reason).
        """
        cur_cost = int(c.mana)
        # 1. Evolving monsters
        if getattr(c, "is_evolving", False) or c.id >= 1471:
            sug = min(7, cur_cost + 1) if cur_cost <= 4 else cur_cost
            return (
                f"🔴 خفّض S2/S3 أو ارفع المانا ({cur_cost}←{sug})" if sug > cur_cost else "🔴 خفّض أرقام المراحل S2-S3",
                "تطور + باسف/دفاع",
                sug,
                f"Ablation ({dp_ab:+.1f}%): متطور بـ {cur_cost} مانا يتصاعد بسرعة؛ خفّض DEF المراحل وقوة الباسف أو ارفع تكلفة مهارة S2.",
            )

        # 2. Leaders
        if c.type == "leader":
            sug = min(3, cur_cost + 1)
            return (
                f"🔴 ارفع مانا القائد ({cur_cost}←{sug})",
                "سعر البطاقة (المانا)",
                sug,
                f"Ablation ({dp_ab:+.1f}%): قائد بتكلفة {cur_cost} مانا يقدم قيمة عامة مفرطة؛ ارفع تكلفته أو خفّض الهالة السلبية للخصم.",
            )

        # 3. Covenants & Spells
        if c.type in ("covenant", "spell"):
            sug = min(7 if c.type == "spell" else 3, cur_cost + 1)
            if sug > cur_cost:
                return (
                    f"🔴 ارفع مانا البطاقة ({cur_cost}←{sug})",
                    "سعر البطاقة (المانا)",
                    sug,
                    f"Ablation ({dp_ab:+.1f}%): تأثير أقوى من تكلفته الحالية ({cur_cost} مانا) — ارفع المانا أو خفّض الأثر 20%.",
                )
            return (
                "🔴 خفّض قوة الأثر (-20%)",
                "قوة الأثر",
                cur_cost,
                f"Ablation ({dp_ab:+.1f}%): عند سقف المانا ({cur_cost}) — خفّض أرقام التأثير بـ 20%.",
            )

        # 4. Monsters: score all 4 levers (Active Skill, Passive, Body Stats, Card Mana)
        act_notes: List[str] = []
        act_score = 0.0
        for a in (c.actives or []):
            ak = str(a.get("kind", ""))
            ac = int(a.get("cost", 0))
            av1 = int(a.get("v1", 0))
            afx = str(a.get("fx", ""))
            if ak == "aoe_enemy" and afx in ("freeze", "stun", "paralyze") and ac <= 4:
                act_score += 5.0
                act_notes.append(f"مهارة AoE+{afx} بـ {ac}م (ارفعها إلى {min(6, ac+2)}م أو أزل التجميد وخفّض الضرر {av1}←{max(6, int(av1*0.6))})")
            elif ak in ("grave_to_hand", "double_skill_1t", "suicide_phoenix_revive") and ac <= 2:
                act_score += 4.5
                act_notes.append(f"مهارة {ak} بـ {ac}م رخيصة جداً (ارفعها إلى {min(5, ac+2)}م)")
            elif ak == "aoe_enemy" and av1 >= 12 and ac <= 3:
                act_score += 3.5
                act_notes.append(f"مهارة AoE بضرر {av1} وتكلفة {ac}م (ارفعها +1م أو خفّض الضرر)")

        pas_notes: List[str] = []
        pas_score = 0.0
        for p in (c.passives or []):
            pk = str(p.get("kind", ""))
            pv1 = int(p.get("v1", 0))
            pv2 = int(p.get("v2", 0))
            ppct = int(p.get("pct", 0))
            if pk == "skill_conduit" and pv2 >= 6:
                pas_score += 4.5
                pas_notes.append(f"باسف skill_conduit (+{pv2} قوة ← خفّضها إلى +{max(3, pv2//2)})")
            elif pk == "mana_lock_summon" and pv1 >= 2:
                pas_score += 3.5
                pas_notes.append(f"باسف mana_lock_summon ({pv1} ← خفّضها إلى 1)")
            elif pk == "turn_heal_aura" and pv1 >= 10:
                pas_score += 3.5
                pas_notes.append(f"باسف turn_heal_aura (+{pv1}/+{pv2} ← خفّضها بـ 35%)")
            elif pk in ("lb_grave_return", "lb_clone_hand"):
                pas_score += 3.0
                pas_notes.append(f"باسف {pk} يعطي قيمة مستمرة بعد الموت (خفّض البونص أو الجسد)")
            elif pk == "cleave" and ppct >= 50:
                pas_score += 2.5
                pas_notes.append(f"باسف cleave ({ppct}% ← خفّضها إلى 40%)")
            elif pk == "reflect" and pv1 >= 9:
                pas_score += 2.5
                pas_notes.append(f"باسف reflect ({pv1} ← خفّضها إلى {max(5, pv1-4)})")

        # Body comparison vs same (mana, role) catalog baseline
        r_key = "Barrier" if c.is_barrier else c.role_name
        rb = (bal_ctx.get("role_baselines") or {}).get((cur_cost, r_key))
        body_score = 0.0
        body_note = ""
        if rb is not None:
            ma, sa, md, sd = rb
            z_a = (c.atk - ma) / max(1.5, sa)
            z_d = (c.deff - md) / max(2.5, sd)
            if z_a >= 1.0 or z_d >= 1.0:
                body_score = max(z_a, z_d) * 2.2
                da = max(0, int(round((c.atk - ma) * 0.6))) if z_a >= 0.8 else 0
                dd = max(0, int(round((c.deff - md) * 0.6))) if z_d >= 0.8 else 0
                body_note = f"جسد أعلى من متوسط {cur_cost}م ({c.atk}/{c.deff} مقابل {ma:.0f}/{md:.0f} ← خفّض -{da} هـ / -{dd} د)"

        # Pick the dominant surgical lever automatically!
        if act_score >= pas_score and act_score >= body_score and act_score >= 3.0:
            extra = f" + {body_note}" if body_note else (f" + {pas_notes[0]}" if pas_notes else "")
            return (
                "🔴 ارفع مانا المهارة / خفّض أثرها",
                "مانا وأثر المهارة" + (" + الجسد" if body_note else ""),
                cur_cost,
                f"Ablation ({dp_ab:+.1f}%): السبب الأول في المهارة — {act_notes[0]}{extra}.",
            )
        if pas_score >= body_score and pas_score >= 2.5:
            extra = f" + {body_note}" if body_note else ""
            return (
                "🔴 خفّض قوة الباسف (-35%)",
                "قوة الباسف" + (" + الجسد" if body_note else ""),
                cur_cost,
                f"Ablation ({dp_ab:+.1f}%): السبب الأول في الباسف — {'; '.join(pas_notes[:2])}{extra}.",
            )
        if body_score >= 2.0:
            sug = min(7, cur_cost + 1) if (body_score >= 4.0 and cur_cost < 7) else cur_cost
            return (
                f"🔴 خفّض الجسد (ATK/DEF)" if sug == cur_cost else f"🔴 خفّض الجسد أو ارفع المانا ({cur_cost}←{sug})",
                "جسد البطاقة (ATK/DEF)",
                sug,
                f"Ablation ({dp_ab:+.1f}%): السبب الأول ضخامة الجسد — {body_note}.",
            )
        sug = min(7, cur_cost + 1)
        return (
            f"🔴 ارفع مانا البطاقة ({cur_cost}←{sug})" if sug > cur_cost else "🔴 خفّض الجسد (-2 هـ / -4 د)",
            "سعر البطاقة (المانا)" if sug > cur_cost else "جسد البطاقة",
            sug,
            f"Ablation ({dp_ab:+.1f}%): القيمة الإجمالية أعلى من تكلفة {cur_cost} مانا — ارفع سعر البطاقة +1 مانا.",
        )

    def _compute_rows(self) -> None:
        mode = self._mode_var.get()
        ex = self.store.excitement or {}
        sp_map: Dict[str, List[int]] = ex.get("skill_pricing") or {}
        raw_tot_matches = int(ex.get("total_matches", 0))
        tot_matches = max(1, raw_tot_matches)
        has_live_sp = any(int(v[0]) > 0 for v in sp_map.values() if isinstance(v, list) and len(v) >= 8)

        rows: List[Dict[str, Any]] = []
        bal_ctx: Dict[str, Any] = build_balance_context(self.db, self.store.card_stats, sp_map)

        type_map_ar = {
            "monster": "وحش",
            "spell": "سحر",
            "covenant": "عهد",
            "leader": "قائد",
            "environment": "بيئة",
        }

        # MODES 1..5: Individual Card Evaluation (Surgical Diagnostics with 5-Lever Attribution + Deck-Adjusted Lift!)
        if mode in ("all_cards", "monsters", "evolving", "spells", "covenants"):
            lifts_map = self.store.compute_card_deck_adjusted_lifts() if hasattr(self.store, "compute_card_deck_adjusted_lifts") else {}
            target_cards: List[CardDef] = []
            for c in self.db.cards.values():
                if mode == "all_cards":
                    target_cards.append(c)
                elif mode == "monsters" and c.type == "monster":
                    target_cards.append(c)
                elif mode == "evolving" and (getattr(c, "is_evolving", False) or c.id >= 1471):
                    target_cards.append(c)
                elif mode == "spells" and c.type == "spell":
                    target_cards.append(c)
                elif mode == "covenants" and c.type in ("covenant", "leader"):
                    target_cards.append(c)

            for c in target_cards:
                st = self.store.card_stats.get(str(c.id), {})
                pl = int(st.get("played", 0))
                pw = float(st.get("played_wins", 0)) + 0.5 * float(st.get("played_draws", 0))
                wr = (100.0 * pw / pl) if pl >= 10 else None
                upm = pl / tot_matches if raw_tot_matches > 0 else 0.0
                li = lifts_map.get(c.id)
                lift_v = li[0] if li else None
                vpm_str = f"Δ{lift_v:+.1f}%" if lift_v is not None else "--"

                verdict, tag, target_elem, sug_cost, reason = recommend_card_surgical_pricing(
                    card=c,
                    st=st,
                    tot_matches=raw_tot_matches,
                    sp_map=sp_map,
                    deck_lift=lift_v,
                    balance_ctx=bal_ctx,
                )

                if c.type == "monster":
                    is_ev = getattr(c, "is_evolving", False) or c.id >= 1471
                    t_badge = "متطور 🧬" if is_ev else ("مصدّة" if c.is_barrier else "وحش")
                    if is_ev and getattr(c, "evo_stages", None):
                        s3 = c.evo_stages[-1]
                        imp_str = f"{c.atk}/{c.deff}→{s3['atk']}/{s3['def']}"
                    else:
                        imp_str = f"{c.atk} هـ / {c.deff} د"
                elif c.type == "spell":
                    t_badge = "سحر"
                    sk = str((c.spell_ops or {}).get("kind", ""))
                    imp_str = SPELL_AR.get(sk, (sk, ""))[0][:22]
                elif c.type == "covenant":
                    t_badge = "عهد"
                    imp_str = "هالة مستمرة"
                elif c.type == "leader":
                    t_badge = "قائد"
                    imp_str = "هالة قائد"
                else:
                    t_badge = "بيئة"
                    imp_str = "تأثير ساحة"

                rows.append({
                    "key": f"{c.type}|{c.id}",
                    "skill_label": f"#{c.id} {c.name}",
                    "short_label": f"#{c.id} {c.name[:16]}",
                    "type_badge": t_badge,
                    "target": target_elem,
                    "cards": [c],
                    "card_count": 1,
                    "cur_cost": int(c.mana),
                    "sug_cost": sug_cost,
                    "uses": pl,
                    "upm": upm,
                    "wr": wr,
                    "impact_str": imp_str,
                    "vpm": lift_v,
                    "vpm_str": vpm_str,
                    "verdict": verdict,
                    "tag": tag,
                    "reason": reason,
                    "live_telemetry": True,
                })

        # MODE 5: Active Skills by Tier (Tactical Deep Dive)
        else:
            groups: Dict[str, List[Tuple[CardDef, Dict[str, Any]]]] = defaultdict(list)
            for c in self.db.cards.values():
                if c.type != "monster":
                    continue
                for a in (c.actives or []):
                    kind = str(a.get("kind", "dmg_single"))
                    bcost = int(a.get("cost", 1))
                    gkey = f"{kind}|{bcost}"
                    groups[gkey].append((c, a))

            pre_rows: List[Dict[str, Any]] = []
            vpm_pool: List[float] = []
            upcm_pool: List[float] = []

            for gkey, pairs in groups.items():
                kind, bcost_s = gkey.split("|", 1)
                cur_cost = int(bcost_s)
                matched_keys = [gkey]
                ar_nm, ar_desc = ACTIVE_AR.get(kind, (kind, ""))
                cards_unique = list({c.id: c for c, _ in pairs}.values())
                n_cards = len(cards_unique)

                if has_live_sp:
                    acc = [0] * 10
                    for mk in matched_keys:
                        v = sp_map.get(mk)
                        if isinstance(v, list):
                            for i in range(min(10, len(v))):
                                acc[i] += int(v[i])
                    uses, mana_sum, d_mon, d_face, d_hb, kills, disr, util, sides, wins = acc
                    avg_eff_cost = (mana_sum / uses) if uses > 0 else float(cur_cost)
                    wr = (100.0 * wins / sides) if sides >= 10 else None
                    upm = uses / tot_matches
                    upcm = upm / max(1, n_cards)
                    if uses > 0:
                        dm_pu = d_mon / uses
                        df_pu = d_face / uses
                        hb_pu = d_hb / uses
                        kl_pu = kills / uses
                        ds_pu = disr / uses
                        ut_pu = util / uses
                        imp = compute_skill_impact_value(dm_pu, df_pu, hb_pu, kl_pu, ds_pu, ut_pu)
                        vpm = imp / max(0.5, avg_eff_cost if avg_eff_cost > 0 else float(cur_cost))
                        parts = []
                        if dm_pu >= 0.5:
                            parts.append(f"وحش:{dm_pu:.1f}")
                        if df_pu >= 0.5:
                            parts.append(f"قائد:{df_pu:.1f}")
                        if hb_pu >= 0.5:
                            parts.append(f"شفاء:{hb_pu:.1f}")
                        if kl_pu >= 0.05:
                            parts.append(f"قتل:{kl_pu:.2f}")
                        imp_str = " | ".join(parts[:2]) if parts else f"قيمة {imp:.1f}"
                    else:
                        dm_pu = df_pu = hb_pu = kl_pu = ds_pu = ut_pu = 0.0
                        imp = 0.0
                        vpm = None
                        imp_str = "0 تفعيل"
                else:
                    tot_pl = tot_w = 0
                    for c in cards_unique:
                        st = self.store.card_stats.get(str(c.id), {})
                        tot_pl += int(st.get("played", 0))
                        tot_w += int(st.get("played_wins", 0))
                    uses = tot_pl
                    wr = (100.0 * tot_w / tot_pl) if tot_pl >= 15 else None
                    upm = tot_pl / tot_matches if int(ex.get("total_matches", 0)) > 0 else 0.0
                    upcm = upm / max(1, n_cards)
                    vpm = 12.0 / max(1, cur_cost)
                    imp_str = f"تقديري ({tot_pl:,} لعب)"
                    dm_pu = df_pu = hb_pu = kl_pu = ds_pu = ut_pu = 0.0

                if uses >= 30:
                    upcm_pool.append(upcm)
                    if vpm is not None and vpm > 0:
                        vpm_pool.append(vpm)

                pre_rows.append({
                    "key": gkey,
                    "kind": kind,
                    "cur_cost": cur_cost,
                    "skill_label": f"{ar_nm} [{cur_cost} مانا]",
                    "short_label": f"{ar_nm[:14]} [{cur_cost}م]",
                    "type_badge": "مهارة",
                    "target": "مانا المهارة",
                    "cards": cards_unique,
                    "card_count": n_cards,
                    "uses": uses,
                    "upm": upm,
                    "upcm": upcm,
                    "wr": wr,
                    "vpm": vpm,
                    "impact_str": imp_str,
                    "kills_pu": kl_pu,
                    "dmg_face_pu": df_pu,
                    "heal_buff_pu": hb_pu,
                    "ar_name": ar_nm,
                })

            med_vpm = statistics.median(vpm_pool) if vpm_pool else 10.0
            med_upcm = statistics.median(upcm_pool) if upcm_pool else 0.10

            for pr in pre_rows:
                verdict, tag, sug, reason = recommend_mana_pricing(
                    is_spell=False,
                    cur_cost=pr["cur_cost"],
                    wr=pr["wr"],
                    uses=pr["uses"],
                    tot_matches=raw_tot_matches,
                    uses_per_match=pr["upm"],
                    uses_per_card_pm=pr["upcm"],
                    median_upcm=med_upcm,
                    vpm=pr["vpm"],
                    median_vpm=med_vpm,
                    kills_pu=pr["kills_pu"],
                    dmg_face_pu=pr["dmg_face_pu"],
                    heal_buff_pu=pr["heal_buff_pu"],
                    card_count=pr["card_count"],
                    ar_name=pr["ar_name"],
                )
                vpm_v = pr["vpm"]
                if vpm_v is not None and med_vpm and med_vpm > 0.1:
                    vpm_str = f"{vpm_v:.1f} ({vpm_v / med_vpm:.1f}×)"
                elif vpm_v is not None:
                    vpm_str = f"{vpm_v:.1f}"
                else:
                    vpm_str = "--"
                pr["sug_cost"] = sug
                pr["verdict"] = verdict
                pr["tag"] = tag
                pr["reason"] = reason
                pr["vpm_str"] = vpm_str
                pr["live_telemetry"] = has_live_sp
                rows.append(pr)

        # Annotate every row with Smart Cross-League (Open Meta 20 + Ablation) signal
        om_intel = getattr(self, "_om_intel", None) or {"has_om": False}
        ab_map = om_intel.get("ablation_map") or {}
        for r in rows:
            sig, flagged = self._compute_cross_league_signal(r, om_intel)
            r["om_signal"] = sig
            r["om_flagged"] = flagged
            r["om_sort_prio"] = 9
            r["om_delta"] = 0.0
            cards_r = r.get("cards") or []
            if len(cards_r) == 1:
                ab_info = ab_map.get(int(cards_r[0].id))
                if ab_info is not None:
                    v_ab = ab_info.get("verdict", "")
                    dp_ab = float(ab_info.get("delta_pp", 0.0))
                    r["om_delta"] = dp_ab
                    if v_ab == "BROKEN_CARRY":
                        r["om_sort_prio"] = 0
                        # Always run the 5-Lever Surgical Blame Advisor when raw WR was masked
                        # by mirror matches (ideal/nodata) or contradicted Ablation (drop/buff)!
                        if r["tag"] in ("ideal", "nodata", "drop", "buff"):
                            s_verd, s_tgt, s_cost, s_why = self._diagnose_ablation_surgical_lever(cards_r[0], bal_ctx, dp_ab)
                            r["tag"] = "raise2"
                            r["verdict"] = s_verd
                            r["target"] = s_tgt
                            r["sug_cost"] = s_cost
                            r["reason"] = s_why
                    elif v_ab == "STRONG_STAPLE":
                        r["om_sort_prio"] = 1
                    else:
                        r["om_sort_prio"] = 2

        # Priority Sort: Ablation BROKEN_CARRY first (worst delta first), then raise2 -> raise1 -> drop -> buff -> ideal -> nodata
        prio = {"raise2": 0, "raise1": 1, "drop": 2, "buff": 3, "ideal": 4, "nodata": 5}
        rows.sort(key=lambda r: (0 if r["om_sort_prio"] == 0 else 1, r["om_delta"] if r["om_sort_prio"] == 0 else 0.0, prio.get(r["tag"], 9), -(r["wr"] or 0.0), -r["uses"]))
        self._all_rows = rows

        c_r2 = sum(1 for r in rows if r["tag"] == "raise2")
        c_r1 = sum(1 for r in rows if r["tag"] == "raise1")
        c_ok = sum(1 for r in rows if r["tag"] == "ideal")
        c_dr = sum(1 for r in rows if r["tag"] == "drop")
        c_bf = sum(1 for r in rows if r["tag"] == "buff")
        c_nd = sum(1 for r in rows if r["tag"] == "nodata")
        evaluated = max(0, len(rows) - c_nd)
        fair_score = int(round(100.0 * (c_ok * 1.0 + (c_r1 + c_dr + c_bf) * 0.45) / evaluated)) if evaluated > 0 else 0

        self._last_metrics = {
            "has_data": evaluated > 0,
            "score": fair_score,
            "ideal_cnt": c_ok,
            "good_cnt": c_r1 + c_dr + c_bf,
            "bad_cnt": c_r2,
            "raise2": c_r2,
            "raise1": c_r1,
            "drop": c_dr,
            "buff": c_bf,
            "nodata": c_nd,
            "total": len(rows),
            "evaluated": evaluated,
            "has_live_sp": has_live_sp,
            "mode": mode,
            "tot_matches": raw_tot_matches,
        }

    def _apply_filter_and_fill(self) -> None:
        flt = self._filter_var.get()
        q = self._search_var.get().strip().casefold()
        out = []
        for r in self._all_rows:
            if flt == "raise" and r["tag"] not in ("raise2", "raise1"):
                continue
            if flt == "drop" and r["tag"] not in ("drop", "buff"):
                continue
            if flt == "ideal" and r["tag"] != "ideal":
                continue
            if flt == "om_flag" and not r.get("om_flagged"):
                continue
            if q:
                hay = f"{r['skill_label']} {r['reason']} {r['key']} {r.get('target', '')} {r.get('om_signal', '')}".casefold()
                if q not in hay:
                    continue
            out.append(r)
        self._filtered_rows = out

        self.sp_tree.delete(*self.sp_tree.get_children())
        for idx, r in enumerate(out, 1):
            cur = r["cur_cost"]
            sug = r["sug_cost"]
            diff = sug - cur
            sug_str = f"{sug} مانا ({diff:+d})" if diff != 0 else f"{sug} مانا (=)"
            wr_s = f"{r['wr']:.1f}%" if r["wr"] is not None else "--"
            upm_s = f"{r['upm']:.2f}" if r["uses"] > 0 else "0.00"
            self.sp_tree.insert(
                "",
                "end",
                iid=str(idx - 1),
                values=(
                    rtl(r["reason"]),
                    rtl(r.get("om_signal", "--")),
                    rtl(r["verdict"]),
                    rtl(r.get("target", "متوازن")),
                    rtl(r["vpm_str"]),
                    rtl(r["impact_str"]),
                    wr_s,
                    upm_s,
                    rtl(sug_str),
                    rtl(f"{cur} مانا"),
                    rtl(r.get("type_badge", "بطاقة")),
                    rtl(r["skill_label"]),
                    str(idx),
                ),
                tags=(r["tag"],),
            )

    def _on_row_selected(self, _evt: Any = None) -> None:
        sel = self.sp_tree.selection()
        if not sel:
            return
        try:
            idx = int(sel[0])
            row = self._filtered_rows[idx]
        except Exception:
            return
        self.drill_tree.delete(*self.drill_tree.get_children())
        cards: List[CardDef] = row.get("cards") or []
        self.drill_lbl.config(
            text=rtl(
                f"العنصر المحدد: {row['skill_label']}  |  القرار: {row['verdict']}  |  عنصر التعديل المستهدف: [{row.get('target', 'متوازن')}]"
            ),
            fg=COL_GOLD,
        )
        items = []
        for c in cards:
            st = self.store.card_stats.get(str(c.id), {})
            pl = int(st.get("played", 0))
            wr = (100.0 * int(st.get("played_wins", 0)) / pl) if pl >= 10 else None
            scost_list = [int(a.get("cost", 0)) for a in (c.actives or [])] if c.type == "monster" else [int(c.mana)]
            scost_s = "/".join(str(x) for x in scost_list) + " م" if scost_list else "--"
            stats_s = f"{c.atk} هـ / {c.deff} د" if c.type == "monster" else (
                "سحر" if c.type == "spell" else ("عهد" if c.type == "covenant" else "قائد")
            )
            items.append((wr or -1.0, pl, c, scost_s, stats_s))
        items.sort(key=lambda x: (x[0], x[1]), reverse=True)
        for wr, pl, c, scost_s, stats_s in items:
            wr_s = f"{wr:.1f}%" if wr >= 0 else "--"
            self.drill_tree.insert(
                "",
                "end",
                values=(
                    rtl(explain_card_arabic(c)[:135]),
                    wr_s,
                    f"{pl:,}",
                    rtl(stats_s),
                    rtl(scost_s),
                    rtl(f"{c.mana} مانا"),
                    c.name,
                    str(c.id),
                ),
            )

    def _draw_hero_banner(self) -> None:
        cv = self.cv_hero
        cv.delete("all")
        w = max(780, cv.winfo_width())
        h = max(108, cv.winfo_height())
        m = self._last_metrics
        if not m:
            return

        sc = int(m.get("score", 0))
        has_data = bool(m.get("has_data"))
        sc_col = COL_GREEN if sc >= 78 else (COL_GOLD if sc >= 58 else COL_RED)
        if not has_data:
            sc_col = FG_MUTED

        bx2 = w - 8
        bx1 = w - 210
        cv.create_rectangle(bx1, 8, bx2, h - 8, fill="#141A24", outline=sc_col, width=2)
        cv.create_text((bx1 + bx2) / 2, 26, text=rtl("عدالة تسعير المانا"), fill=FG_MUTED, font=(FONT_UI, 9, "bold"))
        cv.create_text((bx1 + bx2) / 2, 62, text=f"{sc} / 100" if has_data else "--", fill=sc_col, font=(FONT_UI, 20, "bold"))
        n_mon = sum(1 for c in self.db.cards.values() if c.type == "monster")
        n_evo = sum(1 for c in self.db.cards.values() if getattr(c, "is_evolving", False) or c.id >= 1471)
        mode_lbl = {
            "all_cards": f"{self.db.num_cards:,} بطاقة شاملة",
            "monsters": f"{n_mon:,} وحش ومصدّة",
            "evolving": f"{n_evo} وحش متطور 🧬",
            "spells": f"{len(self.db.spells)} بطاقة سحر",
            "covenants": "160 عهد وقائد",
            "skill_tier": "مهارات الوحوش × التكلفة",
        }.get(m.get("mode", "all_cards"), "")
        cv.create_text((bx1 + bx2) / 2, h - 18, text=rtl(mode_lbl), fill=FG_TEXT, font=(FONT_UI, 8))

        if m.get("has_live_sp"):
            src_txt = f"🟢 قياس مباشر جراحي لكل بطاقة ومهارة (من {m.get('tot_matches', 0):,} مباراة)"
            src_col = "#4ADE80"
        else:
            src_txt = f"🟡 وضع التقدير الأولي من {m.get('tot_matches', 0):,} مباراة مسجلة"
            src_col = COL_GOLD
        om_i = getattr(self, "_om_intel", None) or {}
        if om_i.get("has_om"):
            om_txt = f"  •  🌐 دمج ذكي مع الدوري الحر (جيل {om_i.get('generation', 0)} | Ablation: {om_i.get('ablation_count', 0)} | مكسور مؤكد: {om_i.get('broken_count', 0)})"
        else:
            om_txt = "  •  ⏳ بانتظار بيانات الدوري الحر (20)"
        cv.create_text(bx1 - 14, 18, text=rtl(src_txt + om_txt), fill=src_col, font=(FONT_UI, 8, "bold"), anchor="e")

        kpis = [
            ("🔴 ارفع (+2 مانا)", m.get("raise2", 0), COL_RED),
            ("🟠 ارفع (+1 مانا)", m.get("raise1", 0), COL_ORANGE),
            ("🟢 تسعير مثالي", m.get("ideal_cnt", 0), COL_GREEN),
            ("🔵 خفّض (-1 مانا)", m.get("drop", 0), COL_BLUE),
            ("🟣 قوّي الأثر", m.get("buff", 0), COL_PURPLE),
        ]
        left_w = max(460, bx1 - 24)
        gap = 8
        cw = (left_w - gap * (len(kpis) - 1)) / len(kpis)
        for idx, (lbl, cnt, col) in enumerate(kpis):
            x2 = bx1 - 14 - idx * (cw + gap)
            x1 = x2 - cw
            cv.create_rectangle(x1, 34, x2, h - 10, fill=BG_PANEL, outline=col, width=1)
            cv.create_text((x1 + x2) / 2, 52, text=rtl(lbl), fill=FG_TEXT, font=(FONT_UI, 8, "bold"))
            cv.create_text((x1 + x2) / 2, 80, text=f"{cnt}", fill=col, font=(FONT_UI, 16, "bold"))

    def _draw_meta_strip(self) -> None:
        """Visual live banner showing the Duplicate vs Singleton Meta Ratio."""
        cv = self.cv_meta
        cv.delete("all")
        w = max(780, cv.winfo_width())
        h = max(40, cv.winfo_height())
        ms = self._meta_stats
        if not ms:
            return

        s_pct = ms.get("single_pct", 0.0)
        p_pct = ms.get("pair_pct", 100.0)
        n_mod = ms.get("models_count", 0)

        # Right label
        cv.create_text(
            w - 12, h / 2,
            text=rtl(f"📊 سلوك الدرافتر عبر {n_mod} نموذجاً:"),
            fill=FG_TEXT, font=(FONT_UI, 8, "bold"), anchor="e",
        )

        # Bar region
        bar_x1 = 280
        bar_x2 = w - 190
        bw = max(100, bar_x2 - bar_x1)
        by1 = 12
        by2 = h - 12

        # Split width
        sw = bw * (s_pct / 100.0)
        pw = bw - sw

        # Draw Single (Cyan) and Pair (Green/Gold) segments
        if sw > 0:
            cv.create_rectangle(bar_x1, by1, bar_x1 + sw, by2, fill=COL_CYAN, outline="")
        if pw > 0:
            cv.create_rectangle(bar_x1 + sw, by1, bar_x2, by2, fill=COL_GOLD, outline="")
        cv.create_rectangle(bar_x1, by1, bar_x2, by2, outline=BG_BORDER, width=1)

        # Text labels on bar
        cv.create_text(
            bar_x1 - 10, h / 2,
            text=f"1-of فريد: {s_pct:.1f}%",
            fill=COL_CYAN, font=(FONT_UI, 8, "bold"), anchor="e",
        )
        cv.create_text(
            bar_x2 + 10, h / 2,
            text=f"2-of مكرر: {p_pct:.1f}%",
            fill=COL_GOLD, font=(FONT_UI, 8, "bold"), anchor="w",
        )

        # Left status hint
        if s_pct > 1.0:
            hint = f"🟢 النماذج تختار بمرونة: {int(ms.get('total_singles',0))} تكتيكي فريد مقابل {int(ms.get('total_pairs',0))} مكرر"
            h_col = COL_GREEN
        else:
            hint = "🟡 بانتظار تشغيل جولة تدريب بالرأس المزدوج لتحديث التشكيلات ذات النسخة الفردية والمكررة"
            h_col = FG_MUTED
        cv.create_text(12, h / 2, text=rtl(hint), fill=h_col, font=(FONT_UI, 8), anchor="w")

    def _draw_vpm_chart(self) -> None:
        cv = self.cv_vpm
        cv.delete("all")
        w = max(420, cv.winfo_width())
        h = max(210, cv.winfo_height())
        valid_wr = [r for r in self._all_rows if r.get("wr") is not None and r["uses"] >= 15]
        if not valid_wr:
            valid_wr = [r for r in self._all_rows if r.get("wr") is not None and r["uses"] >= 10]
        if not valid_wr:
            cv.create_text(w / 2, h / 2, text=rtl("بانتظار وصول بطاقات لـ 10+ مرات لعب لرسم المنحنى..."), fill=FG_MUTED, font=(FONT_UI, 9))
            return

        valid_wr.sort(key=lambda r: r["wr"], reverse=True)
        pick = valid_wr[:5] + list(reversed(valid_wr[-4:]))
        row_h = (h - 28) / max(1, len(pick))
        mid_x = 125
        bar_w = max(60, w - 245)
        cv.create_line(mid_x + bar_w * 0.5, 10, mid_x + bar_w * 0.5, h - 16, fill="#475569", dash=(3, 3))

        for i, r in enumerate(pick):
            y = 12 + i * row_h
            wr = r["wr"]
            col = COL_RED if wr >= 55.0 else (COL_BLUE if wr <= 45.0 else COL_GREEN)
            x_end = mid_x + bar_w * max(0.05, min(1.0, (wr - 25.0) / 50.0))
            cv.create_rectangle(mid_x, y + 3, x_end, y + row_h - 4, fill=col, outline="")
            cv.create_text(w - 6, y + row_h / 2, text=rtl(r["short_label"]), fill=FG_TEXT, font=(FONT_UI, 8), anchor="e")
            tgt = r.get("target", "")[:8]
            cv.create_text(mid_x - 6, y + row_h / 2, text=f"{wr:.1f}% [{tgt}]", fill=col, font=(FONT_UI, 8, "bold"), anchor="e")

    def _draw_spam_chart(self) -> None:
        cv = self.cv_spam
        cv.delete("all")
        w = max(420, cv.winfo_width())
        h = max(210, cv.winfo_height())
        valid = [r for r in self._all_rows if r["uses"] > 0]
        if not valid:
            cv.create_text(w / 2, h / 2, text=rtl("بانتظار مباريات تدريب لعرض التكرار..."), fill=FG_MUTED, font=(FONT_UI, 9))
            return

        valid.sort(key=lambda r: r["upm"], reverse=True)
        top = valid[:9]
        max_u = max(r["upm"] for r in top) or 1.0
        row_h = (h - 24) / max(1, len(top))
        x_left = 110
        x_right = w - 160
        bw = max(80, x_right - x_left)
        tag_col = {
            "raise2": COL_RED, "raise1": COL_ORANGE, "ideal": COL_GREEN,
            "drop": COL_BLUE, "buff": COL_PURPLE, "nodata": FG_MUTED
        }

        for i, r in enumerate(top):
            y = 12 + i * row_h
            col = tag_col.get(r["tag"], COL_CYAN)
            bx = x_left + bw * min(1.0, r["upm"] / max_u)
            cv.create_rectangle(x_left, y + 3, max(x_left + 4, bx), y + row_h - 4, fill=col, outline="")
            cv.create_text(w - 6, y + row_h / 2, text=rtl(r["short_label"]), fill=FG_TEXT, font=(FONT_UI, 8), anchor="e")
            wr_s = f"{r['wr']:.0f}%" if r["wr"] is not None else "--"
            cv.create_text(x_left - 6, y + row_h / 2, text=f"{r['upm']:.2f}/م | {wr_s}", fill=col, font=(FONT_UI, 8, "bold"), anchor="e")
