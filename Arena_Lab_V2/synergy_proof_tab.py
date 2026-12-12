# -*- coding: utf-8 -*-
"""
Arena Lab V3 — Tab #21: Synergy & Identity Proof Dashboard (`synergy_proof_tab.py`).

Directly answers whether each of the 42 league models genuinely discovered and relied upon
its intended archetype synergy rather than winning with generic cards:
  1. 10 Environment Models: Did the model adopt its OWN Element Environment card? How often
     is it played per match, and what is the Win-Rate Lift (ΔWR) when played?
  2. 10 Tribe Models: Did the model adopt a Leader Spirit Talisman of its OWN Tribe? How
     pure is its Tribe roster, and what is the Leader's play rate & Win-Rate Lift (ΔWR)?
  3. 10 Playstyle Models: How saturated is the 40-card deck with style-matching cards, what
     is its live Style Mastery %, and is it winning THROUGH its style or via generic bodies?
  4. Anomaly (#41), Blitz (#42) & 10 Free Models: Speed/curve commitment, exploit score,
     and framework synergy telemetry.
"""

from __future__ import annotations

import json
import os
import time
import tkinter as tk
from tkinter import ttk
from typing import Any, Callable, Dict, List, Optional, Tuple

from engine.card_model import (
    DECK_SIZE,
    ELEMENTS,
    PLAYSTYLES,
    TRIBES,
    CardDB,
    CardDef,
    extract_settled_deck_ids,
)
from engine.roster_40 import ROSTER_40, ModelSpec
from trainer.stats_store import StatsStore
from pace_tab import rtl
from arabic_glossary import (
    ELEM_AR,
    TRIBE_AR,
    auto_expand_treeview_columns,
    enable_treeview_sorting,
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
COL_ORANGE = "#F97316"
COL_RED = "#EF4444"
COL_PURPLE = "#A855F7"
FONT_UI = "Segoe UI"


def _read_json_safe(path: str) -> Optional[Dict[str, Any]]:
    if not path or not os.path.isfile(path):
        return None
    for _ in range(3):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return data if isinstance(data, dict) else None
        except Exception:
            time.sleep(0.03)
    return None


def _card_effect_blobs(c: CardDef) -> str:
    """Flattens passive/active/spell/covenant/leader op kinds into a lowercase searchable blob."""
    parts: List[str] = []
    for pa in (getattr(c, "passives", None) or []):
        if isinstance(pa, dict):
            parts.append(str(pa.get("kind", "")))
            parts.append(str(pa.get("fx", "")))
    for ac in (getattr(c, "actives", None) or []):
        if isinstance(ac, dict):
            parts.append(str(ac.get("kind", "")))
            parts.append(str(ac.get("fx", "")))
    for op in (getattr(c, "spell_ops", None) or []):
        if isinstance(op, dict):
            parts.append(str(op.get("kind", "")))
            parts.append(str(op.get("fx", "")))
    if getattr(c, "covenant_ops", None):
        parts.append(str(c.covenant_ops))
    if getattr(c, "leader_ops", None):
        parts.append(str(c.leader_ops))
    if getattr(c, "effect_text", None):
        parts.append(str(c.effect_text))
    return " ".join(parts).lower()


def _is_card_style_aligned(c: CardDef, style_name: str) -> bool:
    """Determines whether a card mechanically serves one of the 10 Playstyle identities."""
    blob = _card_effect_blobs(c)
    st = style_name

    if st == "Arcane":
        return (
            c.type == "spell"
            or "spell" in blob
            or "arcane" in blob
            or "repeat" in blob
            or "mana" in blob and c.type in ("leader", "covenant")
        )
    if st == "Alpha":
        return any(k in blob for k in ("heal", "regen", "lifesteal", "mend", "sustain", "max_hp", "cleanse"))
    if st == "Sparta":
        return any(k in blob for k in ("freeze", "silence", "root", "drain", "discard", "lock", "ban", "tax", "counter", "deny", "burn_deck", "mill"))
    if st == "Pyro":
        return any(k in blob for k in ("burn", "ignite", "direct_face", "face_dmg", "aoe_dmg", "splash")) or (
            c.type == "monster" and c.element == 0 and c.atk >= 7
        )
    if st == "Viper":
        return any(k in blob for k in ("poison", "bleed", "venom", "toxic", "wither", "weaken", "corrode"))
    if st == "Bastion":
        return (
            getattr(c, "is_barrier", False)
            or any(k in blob for k in ("thorn", "reflect", "taunt", "shield", "fortify", "armor", "def_buff", "def_slam"))
            or (c.type == "monster" and c.deff >= 22)
        )
    if st == "Mirage":
        return any(k in blob for k in ("clone", "copy", "steal", "mimic", "evade", "stealth", "illusion", "swap", "spy"))
    if st == "Hive":
        return any(k in blob for k in ("token", "spawn", "swarm", "pack", "summon", "ally_count", "wide"))
    if st == "Reaper":
        return any(k in blob for k in ("revive", "grave", "necro", "sacrifice", "on_death", "death_", "corpse", "undead", "resurrect"))
    if st == "Tactician":
        return (c.type == "monster" and bool(getattr(c, "actives", None))) or any(
            k in blob for k in ("skill", "double_skill", "draw", "active", "discount")
        )
    return False


STYLE_METRIC_LABELS_AR = {
    "Alpha": ("بطاقات شفاء وصمود", "متوسط الشفاء/مباراة"),
    "Sparta": ("بطاقات تعطيل وحصار", "تعطيل/مباراة"),
    "Pyro": ("بطاقات حرق وضرر مباشر", "ضرر DoT/مباراة"),
    "Viper": ("بطاقات سم ونزيف", "ضرر DoT وقتل/مباراة"),
    "Bastion": ("دروع وحصون وشوك", "ضرر ارتداد/مباراة"),
    "Mirage": ("بطاقات استنساخ وسرقة", "إتقان النسخ والسرقة"),
    "Hive": ("بطاقات حشد وتوكنز", "توكنز/مباراة"),
    "Reaper": ("بطاقات مقبرة وإحياء", "إحياء وتضحية"),
    "Tactician": ("وحوش بمهارات نشطة", "مهارات نشطة/مباراة"),
    "Arcane": ("بطاقات سحر ودعم سحر", "تعاويذ ملعوبة/مباراة"),
}


def compute_synergy_proof_rows(
    db: CardDB,
    store: StatsStore,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """
    Computes live Synergy & Identity Proof metrics across all 42 roster models using:
      - Current settled/active 40-card decks (`saved_models_v3_decks/<mid>/settled_deck.json`)
      - Latest League Balance Report (`logs/v3_deck_league/balance_report_v3.json`)
      - Live Analytics StatsStore (`roster_stats.json` & `model_card_stats.json`)
    """
    saved_dir = getattr(store, "saved_models_dir", "") or ""
    logs_dir = getattr(store, "logs_dir", "") or ""
    root_dir = os.path.abspath(os.path.join(logs_dir, "..")) if logs_dir else ""
    league_report_path = os.path.join(root_dir, "logs", "v3_deck_league", "balance_report_v3.json")
    league_progress_path = os.path.join(root_dir, "logs", "v3_deck_league", "live_progress.json")

    br = _read_json_safe(league_report_path) or {}
    lp = _read_json_safe(league_progress_path) or {}
    rank_map: Dict[str, Dict[str, Any]] = {
        str(r.get("model_id", "")): r for r in (br.get("rankings") or []) if isinstance(r, dict)
    }

    rows: List[Dict[str, Any]] = []
    env_matched = 0
    env_total = 0
    tribe_matched = 0
    tribe_total = 0
    style_saturated = 0
    style_false_wins = 0
    style_total = 0
    proof_scores: List[float] = []

    for spec in ROSTER_40:
        mid = spec.model_id
        rec = store.roster.get(mid, {}) or {}
        rk = rank_map.get(mid, {}) or {}
        m_cstats = (store.model_card_stats or {}).get(mid, {}) or {}

        # Load deck IDs (prefer live settled_deck.json from active source)
        deck_ids: List[int] = []
        dp = os.path.join(saved_dir, mid, "settled_deck.json") if saved_dir else ""
        if dp and os.path.isfile(dp):
            raw_d = _read_json_safe(dp)
            if raw_d:
                deck_ids = extract_settled_deck_ids(raw_d, expected_len=DECK_SIZE)
        if not deck_ids:
            rd = rec.get("settled_deck") or rec.get("latest_deck") or []
            if isinstance(rd, list):
                deck_ids = [int(x) for x in rd if isinstance(x, (int, float)) and int(x) > 0]

        deck_cards = [db.get(cid) for cid in deck_ids if cid in db.cards]
        deck_n = len(deck_cards)

        # Match & Win Rate stats (prefer League ranking WR when available, else StatsStore)
        matches = int(rec.get("matches", 0))
        if matches > 0:
            store_wr = 100.0 * (float(rec.get("wins", 0)) + 0.5 * float(rec.get("draws", 0))) / matches
        else:
            store_wr = None

        league_wr = float(rk["mean_wr_pct"]) if "mean_wr_pct" in rk else None
        display_wr = league_wr if league_wr is not None else store_wr

        league_style = float(rk["style_mastery_pct"]) if "style_mastery_pct" in rk else None
        store_style = (float(rec.get("avg_style_score", 0.0)) * 100.0) if matches > 0 else None
        live_style_pct = league_style if league_style is not None else store_style

        # Helper to aggregate play rate & WR lift for a subset of card IDs inside this model
        def _subset_play_stats(target_cids: List[int]) -> Tuple[int, int, Optional[float], Optional[float], Optional[float]]:
            uniq = set(target_cids)
            tot_pl = 0
            tot_pw = 0
            tot_dr = 0
            for cid in uniq:
                arr = m_cstats.get(str(cid))
                if isinstance(arr, (list, tuple)) and len(arr) >= 4:
                    tot_dr += int(arr[0])
                    tot_pl += int(arr[2])
                    tot_pw += int(arr[3])
            play_rate = (100.0 * tot_pl / max(1, matches)) if matches > 0 else None
            sub_wr = (100.0 * tot_pw / tot_pl) if tot_pl >= 3 else None
            lift = (sub_wr - store_wr) if (sub_wr is not None and store_wr is not None) else None
            return tot_dr, tot_pl, play_rate, sub_wr, lift

        # Extract framework cards in deck
        envs_in_deck = [c for c in deck_cards if c.type == "environment"]
        leaders_in_deck = [c for c in deck_cards if c.type == "leader"]
        covs_in_deck = [c for c in deck_cards if c.type == "covenant"]
        spells_in_deck = [c for c in deck_cards if c.type == "spell"]
        barriers_in_deck = [c for c in deck_cards if c.type == "monster" and getattr(c, "is_barrier", False)]
        combat_in_deck = [c for c in deck_cards if c.type == "monster" and not getattr(c, "is_barrier", False)]

        target_label = "—"
        adoption_txt = "—"
        reliance_pct: Optional[float] = None
        synergy_wr: Optional[float] = None
        synergy_lift: Optional[float] = None
        proof_score = 0.0
        verdict = "⚪ بانتظار بيانات"
        tag = "nodata"
        detail_lines: List[str] = []

        # ------------------------------------------------------------------
        # 1. ENVIRONMENT MODELS (Own Element Monsters <-> Own Element Env)
        # ------------------------------------------------------------------
        if spec.category == "Environment":
            env_total += 1
            el_idx = spec.sub_index
            el_en = ELEMENTS[el_idx]
            el_ar = ELEM_AR.get(el_en, el_en)
            own_envs = [c for c in envs_in_deck if c.element == el_idx]
            other_envs = [c for c in envs_in_deck if c.element != el_idx]
            own_mon_cnt = sum(1 for c in combat_in_deck if c.element == el_idx)

            target_label = f"بيئة {el_ar} + وحوش {el_ar}"
            own_env_ids = [c.id for c in db.cards.values() if c.type == "environment" and c.element == el_idx]
            _, pl_cnt, pl_rate, s_wr, s_lift = _subset_play_stats(own_env_ids)
            reliance_pct = pl_rate
            synergy_wr = s_wr
            synergy_lift = s_lift

            if deck_n == 0:
                adoption_txt = "لا يوجد ديك بعد"
            elif len(own_envs) > 0:
                env_matched += 1
                adoption_txt = f"✅ {len(own_envs)}× {own_envs[0].name}"
                # Proof score combines deck adoption (60%) + live play/WR confirmation (40%)
                proof_score = 60.0 + (20.0 if len(own_envs) >= 2 else 10.0)
                if pl_rate is not None:
                    proof_score += min(20.0, pl_rate * 0.45)
                if s_lift is not None and s_lift > 0:
                    proof_score = min(100.0, proof_score + min(15.0, s_lift * 1.2))
                if (display_wr or 0.0) >= 50.0 and (pl_cnt == 0 or (s_wr or 50.0) >= 50.0):
                    verdict = "🟢 اكتشف بيئته ويفوز بها"
                    tag = "strong"
                else:
                    verdict = "🟡 اختار بيئته (يحتاج تقوية)"
                    tag = "mid"
            else:
                other_names = ", ".join(sorted(set(c.name for c in other_envs))) if other_envs else "بدون أي بيئة"
                adoption_txt = f"❌ 0× بيئته ({other_names})"
                proof_score = 15.0 if other_envs else 0.0
                if (display_wr or 0.0) >= 55.0:
                    verdict = "🟠 يفوز بدون بيئته! (البيئة ضعيفة)"
                    tag = "warn"
                else:
                    verdict = "🔴 لم يكتشف بيئته بعد"
                    tag = "weak"

            detail_lines.append(f"• الفئة: نموذج عنصر وبيئة [{el_ar} / {el_en}] — وحوش العنصر بالديك: {own_mon_cnt}")
            detail_lines.append(f"• بطاقات البيئة في الديك الحالي: {[c.name for c in envs_in_deck] or ['لا يوجد']}")
            if pl_cnt > 0 and s_wr is not None:
                detail_lines.append(
                    f"• الأداء الحي لبيئة {el_ar}: لُعبت {pl_cnt} مرة ({pl_rate:.1f}% من المباريات) | فوز عند لعبها: {s_wr:.1f}% (ΔWR={s_lift:+.1f}%)"
                )
            else:
                detail_lines.append(f"• الأداء الحي لبيئة {el_ar}: لم تُلعب في سجل التحليلات بعد ({pl_cnt} لعب من {matches} مباراة).")
            if len(own_envs) == 0:
                detail_lines.append(
                    f"• التشخيص الجراحي: النموذج لا يحمل بطاقة بيئة {el_ar} حالياً. إذا استمر هذا حتى الجيل 5–6 فهذا دليل مباشر أن مكافأة بيئة {el_ar} أضعف من أن تجبر وحوش {el_ar} على الاعتماد عليها!"
                )
            else:
                detail_lines.append(
                    f"• التشخيص الجراحي: ✅ التآزر شغّال — النموذج وضع {len(own_envs)} نسخة من بيئة {el_ar} لدعم وحوشه ({own_mon_cnt} وحش)."
                )

        # ------------------------------------------------------------------
        # 2. TRIBE MODELS (Own Tribe Monsters <-> Own Tribe Leader Spirit)
        # ------------------------------------------------------------------
        elif spec.category == "Tribe":
            tribe_total += 1
            tr_idx = spec.sub_index
            tr_en = TRIBES[tr_idx]
            tr_ar = TRIBE_AR.get(tr_en, tr_en)
            own_ldrs = [c for c in leaders_in_deck if c.tribe == tr_idx]
            other_ldrs = [c for c in leaders_in_deck if c.tribe != tr_idx]
            own_mon_cnt = sum(1 for c in combat_in_deck if c.tribe == tr_idx)
            tribe_purity = (100.0 * own_mon_cnt / max(1, len(combat_in_deck) + len(barriers_in_deck))) if deck_n > 0 else 0.0

            target_label = f"تميمة قائد {tr_ar} + وحوش {tr_ar}"
            own_ldr_ids = [c.id for c in db.cards.values() if c.type == "leader" and c.tribe == tr_idx]
            _, pl_cnt, pl_rate, s_wr, s_lift = _subset_play_stats(own_ldr_ids)
            reliance_pct = pl_rate
            synergy_wr = s_wr
            synergy_lift = s_lift

            if deck_n == 0:
                adoption_txt = "لا يوجد ديك بعد"
            elif len(own_ldrs) > 0:
                tribe_matched += 1
                ldr_names = ", ".join(sorted(set(c.name for c in own_ldrs)))
                adoption_txt = f"✅ {len(own_ldrs)}× {ldr_names}"
                proof_score = 65.0 + min(15.0, tribe_purity * 0.15)
                if pl_rate is not None:
                    proof_score += min(20.0, pl_rate * 0.5)
                if s_lift is not None and s_lift > 0:
                    proof_score = min(100.0, proof_score + min(15.0, s_lift * 1.2))
                if (display_wr or 0.0) >= 50.0:
                    verdict = "🟢 اكتشف قائد عشيرته ويفوز به"
                    tag = "strong"
                else:
                    verdict = "🟡 اختار قائد عشيرته (العشيرة ضعيفة)"
                    tag = "mid"
            else:
                if other_ldrs:
                    oth_txt = ", ".join(
                        f"{c.name} ({TRIBE_AR.get(TRIBES[c.tribe], TRIBES[c.tribe]) if 0 <= c.tribe < len(TRIBES) else '?'})"
                        for c in other_ldrs
                    )
                    adoption_txt = f"❌ قائد عشيرة أخرى: {oth_txt}"
                else:
                    adoption_txt = "❌ بدون أي قائد في الديك!"
                proof_score = 20.0 if other_ldrs else 5.0
                if (display_wr or 0.0) >= 55.0:
                    verdict = "🟠 يفوز بقائد عشيرة أخرى! (قادة عشيرته أضعف)"
                    tag = "warn"
                else:
                    verdict = "🔴 لم يكتشف قائد عشيرته بعد"
                    tag = "weak"

            detail_lines.append(
                f"• الفئة: عشيرة [{tr_ar} / {tr_en}] — وحوش العشيرة: {own_mon_cnt} | الدروع المحايدة: {len(barriers_in_deck)} (نقاء العشيرة: {tribe_purity:.0f}%)"
            )
            detail_lines.append(
                f"• القائد المختار حالياً: {[(c.name, TRIBES[c.tribe] if 0 <= c.tribe < len(TRIBES) else c.tribe) for c in leaders_in_deck] or ['لا يوجد قائد']}"
            )
            if pl_cnt > 0 and s_wr is not None:
                detail_lines.append(
                    f"• الأداء الحي لقادة {tr_ar}: نزل القائد {pl_cnt} مرة ({pl_rate:.1f}% من المباريات) | فوز معه: {s_wr:.1f}% (ΔWR={s_lift:+.1f}%)"
                )
            else:
                detail_lines.append(f"• الأداء الحي لقادة {tr_ar}: {pl_cnt} تفعيل مسجّل من {matches} مباراة حتى الآن.")
            if len(own_ldrs) == 0:
                detail_lines.append(
                    f"• التشخيص الجراحي: عشيرة {tr_ar} لم تختَر أي قائد من قادة {tr_ar} الستة بعد! لو استمر ذلك للجيل 5–6 فمعناه أن هالة قادة {tr_ar} تحتاج تقوية أو أن العشيرة تفتقد أوراق تآزر."
                )
            else:
                detail_lines.append(
                    f"• التشخيص الجراحي: ✅ العشيرة وجدت تميمة قائدها [{own_ldrs[0].name}] وتربطه بـ {own_mon_cnt} وحش من {tr_ar}."
                )

        # ------------------------------------------------------------------
        # 3. PLAYSTYLE MODELS (Deck Saturation + Live Execution + Win-by-Style)
        # ------------------------------------------------------------------
        elif spec.category == "Playstyle":
            style_total += 1
            st_en = PLAYSTYLES[spec.sub_index]
            lbl_deck, lbl_live = STYLE_METRIC_LABELS_AR.get(st_en, ("بطاقات الأسلوب", "تنفيذ الأسلوب"))
            aligned_cards = [c for c in deck_cards if _is_card_style_aligned(c, st_en)]
            sat_pct = (100.0 * len(aligned_cards) / max(1, deck_n)) if deck_n > 0 else 0.0

            target_label = f"{lbl_deck} ({st_en})"
            if st_en == "Arcane":
                adoption_txt = f"{len(spells_in_deck)} تعويذة ({len(aligned_cards)}/40 متطابق = {sat_pct:.0f}%)"
            else:
                adoption_txt = f"{len(aligned_cards)}/40 بطاقة ({sat_pct:.0f}% تشبّع)"

            reliance_pct = live_style_pct
            _, pl_cnt, _, s_wr, s_lift = _subset_play_stats([c.id for c in aligned_cards])
            synergy_wr = s_wr
            synergy_lift = s_lift

            lm = live_style_pct if live_style_pct is not None else 0.0
            proof_score = min(100.0, 0.65 * lm + 0.35 * min(100.0, sat_pct * 1.8))

            if lm >= 55.0:
                style_saturated += 1

            wr_v = display_wr if display_wr is not None else 0.0
            if deck_n == 0 and live_style_pct is None:
                verdict = "⚪ بانتظار بيانات"
                tag = "nodata"
            elif lm >= 55.0 and wr_v >= 50.0:
                verdict = "🟢 متشبّع ويفوز بأسلوبه فعلاً"
                tag = "strong"
            elif wr_v >= 55.0 and lm < 35.0:
                style_false_wins += 1
                verdict = "🟠 يفوز بالوحوش لا بالأسلوب!"
                tag = "warn"
            elif lm >= 55.0 and wr_v < 50.0:
                verdict = "🔵 يطبّق الأسلوب لكنه ضعيف (يحتاج Buff)"
                tag = "mid"
            elif lm >= 35.0:
                verdict = "🟡 تشبّع متوسط (يتطوّر)"
                tag = "mid"
            else:
                verdict = "🔴 تشبّع ضعيف جداً بالأسلوب"
                tag = "weak"

            detail_lines.append(
                f"• أسلوب اللعب: [{st_en}] — تشبّع الديك: {len(aligned_cards)}/{deck_n} بطاقة ({sat_pct:.1f}%) | إتقان التنفيذ الفعلي (Style Mastery): {lm:.1f}%"
            )
            detail_lines.append(
                f"• تركيبة الديك: {len(combat_in_deck)} وحش قتالي | {len(barriers_in_deck)} درع | {len(spells_in_deck)} تعويذة | {len(leaders_in_deck)} قائد | {len(covs_in_deck)} عهد | {len(envs_in_deck)} بيئة"
            )
            if matches > 0:
                detail_lines.append(
                    f"• مؤشرات حية ({matches} مباراة): تعاويذ={rec.get('avg_spells', 0):.1f} | مهارات={rec.get('avg_actives', 0):.1f} | شفاء={rec.get('avg_healed', 0):.1f} | DoT={rec.get('avg_dot_dmg', 0):.1f} | ارتداد={rec.get('avg_reflect', 0):.1f} | توكنز={rec.get('avg_tokens', 0):.1f}"
                )
            if wr_v >= 55.0 and lm < 35.0:
                detail_lines.append(
                    f"• ⚠️ إنذار كاذب (False Win): النموذج يفوز بنسبة {wr_v:.1f}% لكنه يطبّق أسلوب [{st_en}] بنسبة {lm:.1f}% فقط! هذا يعني أنه اعتمد على وحوش قوية عامة بدل بطاقات أسلوبه — راجع بطاقات هذا الأسلوب أو انتظر تطوره بالأجيال القادمة."
                )
            elif lm >= 55.0 and wr_v >= 50.0:
                detail_lines.append(f"• التشخيص الجراحي: ✅ نجاح كامل — الأسلوب متشبع ومثمر فعلاً ويحقق الفوز ({wr_v:.1f}%).")

        # ------------------------------------------------------------------
        # 4. BLITZ (#42), ANOMALY (#41) & FREE-10 MODELS
        # ------------------------------------------------------------------
        elif spec.category == "Blitz":
            low_cost = sum(1 for c in deck_cards if c.mana <= 3)
            low_pct = (100.0 * low_cost / max(1, deck_n)) if deck_n > 0 else 0.0
            avg_t = float(rec.get("avg_turns", 0.0)) if matches > 0 else 0.0
            target_label = "سرعة الحسم (<=6 أدوار) + مانا منخفضة"
            adoption_txt = f"{low_cost}/40 مانا<=3 ({low_pct:.0f}%)" + (f" | {avg_t:.1f} دور" if avg_t > 0 else "")
            reliance_pct = live_style_pct
            lm = live_style_pct if live_style_pct is not None else 0.0
            proof_score = min(100.0, 0.70 * lm + 0.30 * low_pct)
            if lm >= 55.0 and (display_wr or 0.0) >= 50.0:
                verdict = "🟢 ديك خاطف وسريع فعلاً"
                tag = "strong"
            elif (display_wr or 0.0) >= 50.0:
                verdict = "🟡 يفوز لكن إيقاعه ليس سريعاً كفاية"
                tag = "mid"
            else:
                verdict = "🔴 لم يجد توليفة السرعة بعد"
                tag = "weak"
            detail_lines.append(f"• نموذج السرعة (#42 Blitz): بطاقات مانا <=3 = {low_cost}/{deck_n} ({low_pct:.0f}%) | سرعة الأسلوب: {lm:.1f}% | متوسط الأدوار: {avg_t:.1f}")

        elif spec.category == "Anomaly":
            target_label = "كومبوهات متفجرة وثغرات (Exploit Score)"
            adoption_txt = f"تنوع: {len(set(deck_ids))} بطاقة فريدة"
            reliance_pct = live_style_pct
            lm = live_style_pct if live_style_pct is not None else 0.0
            proof_score = lm
            verdict = "🟢 يكتشف انفجارات/ثغرات" if lm >= 55.0 else ("🟡 استكشاف متوسط" if lm >= 30.0 else "🔵 طبيعي (لا ثغرات صارخة)")
            tag = "strong" if lm >= 55.0 else ("mid" if lm >= 30.0 else "nodata")
            detail_lines.append(f"• صيّاد الثغرات (#41 Glitch): درجة الشذوذ/الانفجار = {lm:.1f}% | فوز = {(display_wr or 0.0):.1f}%")

        else:  # Free-10
            fw_cnt = len(leaders_in_deck) + len(covs_in_deck) + len(envs_in_deck)
            target_label = "ديك حر مستقل (0 تقاطع مع الـ 9)"
            adoption_txt = f"قائد:{len(leaders_in_deck)} عهد:{len(covs_in_deck)} بيئة:{len(envs_in_deck)} سحر:{len(spells_in_deck)}"
            reliance_pct = (100.0 * len(set(deck_ids)) / max(1, deck_n)) if deck_n > 0 else None
            proof_score = min(100.0, (display_wr or 0.0) * 0.7 + min(30.0, fw_cnt * 7.5))
            verdict = "🟢 ديك حر قوي ومستقل" if (display_wr or 0.0) >= 52.0 else ("🟡 متوازن" if (display_wr or 0.0) >= 45.0 else "🔴 أضعف من المتوسط")
            tag = "strong" if (display_wr or 0.0) >= 52.0 else ("mid" if (display_wr or 0.0) >= 45.0 else "weak")
            detail_lines.append(
                f"• نموذج حر ({spec.display_name}): فوز={(display_wr or 0.0):.1f}% | قائد={[c.name for c in leaders_in_deck]} | عهد={[c.name for c in covs_in_deck]} | بيئة={[c.name for c in envs_in_deck]}"
            )

        if spec.category in ("Environment", "Tribe", "Playstyle"):
            proof_scores.append(proof_score)

        rows.append({
            "model_id": mid,
            "display_name": spec.display_name,
            "category": spec.category,
            "target_label": target_label,
            "adoption_txt": adoption_txt,
            "reliance_pct": reliance_pct,
            "wr_pct": display_wr,
            "synergy_wr": synergy_wr,
            "synergy_lift": synergy_lift,
            "proof_score": proof_score,
            "verdict": verdict,
            "tag": tag,
            "matches": matches,
            "settled": bool(rk.get("settled", False)),
            "detail_lines": detail_lines,
            "deck_ids": deck_ids,
        })

    summary = {
        "generation": br.get("generation", lp.get("generation", 0)),
        "gen_target": lp.get("generations_target", 0),
        "progress_pct": lp.get("pct", 0.0),
        "progress_title": lp.get("title", ""),
        "env_matched": env_matched,
        "env_total": env_total,
        "tribe_matched": tribe_matched,
        "tribe_total": tribe_total,
        "style_saturated": style_saturated,
        "style_false_wins": style_false_wins,
        "style_total": style_total,
        "avg_proof_score": (sum(proof_scores) / len(proof_scores)) if proof_scores else 0.0,
    }
    return rows, summary


class SynergyIdentityProofTab:
    """Tab #21: Synergy & Identity Proof Dashboard across all 42 League Models."""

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
        self._is_dirty = True

        self._rows_cache: List[Dict[str, Any]] = []
        self._row_by_mid: Dict[str, Dict[str, Any]] = {}
        self.filter_var = tk.StringVar(value="ALL")
        self.banner_var = tk.StringVar(value=rtl("جاري قراءة ديكات الدوري وبيانات التآزر..."))

        self.kpi_vars: Dict[str, tk.StringVar] = {}
        self.kpi_sub_vars: Dict[str, tk.StringVar] = {}
        self.kpi_lbls: Dict[str, tk.Label] = {}

        self._build_ui()

    def _build_ui(self) -> None:
        # Scrollable container matching Arena_Analytics global mousewheel architecture
        outer = tk.Frame(self.parent, bg=BG_DARK)
        outer.pack(fill="both", expand=True)

        self.scroll_canvas = tk.Canvas(outer, bg=BG_DARK, highlightthickness=0, bd=0)
        vbar = ttk.Scrollbar(outer, orient="vertical", command=self.scroll_canvas.yview)
        self.scroll_canvas.configure(yscrollcommand=vbar.set)
        vbar.pack(side="left", fill="y")
        self.scroll_canvas.pack(side="right", fill="both", expand=True)

        self.inner = tk.Frame(self.scroll_canvas, bg=BG_DARK)
        self._inner_win = self.scroll_canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.inner.bind(
            "<Configure>",
            lambda _e: self.scroll_canvas.configure(scrollregion=self.scroll_canvas.bbox("all")),
        )
        self.scroll_canvas.bind(
            "<Configure>",
            lambda e: self.scroll_canvas.itemconfigure(self._inner_win, width=max(900, e.width)),
        )

        # 1. Header Banner
        hdr = tk.Frame(self.inner, bg=BG_PANEL, highlightbackground=BG_BORDER, highlightthickness=1)
        hdr.pack(fill="x", padx=12, pady=(10, 6))
        tk.Label(
            hdr,
            text=rtl("🔗 لوحة إثبات التآزر والهوية — هل فعلاً النماذج اكتشفت علاقات البيئات والقادة والأساليب؟"),
            bg=BG_PANEL, fg=COL_CYAN, font=(FONT_UI, 12, "bold"), anchor="e", justify="right",
        ).pack(fill="x", padx=14, pady=(8, 2))
        tk.Label(
            hdr,
            textvariable=self.banner_var,
            bg=BG_PANEL, fg=FG_MUTED, font=(FONT_UI, 9), anchor="e", justify="right",
        ).pack(fill="x", padx=14, pady=(0, 8))

        # 2. Five Executive KPI Cards
        kpi_row = tk.Frame(self.inner, bg=BG_DARK)
        kpi_row.pack(fill="x", padx=12, pady=(2, 8))
        kpi_specs = [
            ("env_match", "🌍 تطابق بيئة العنصر", COL_CYAN),
            ("tribe_match", "👑 تطابق قائد العشيرة", COL_GOLD),
            ("style_sat", "✨ تشبّع أساليب اللعب", COL_GREEN),
            ("false_wins", "⚠️ فوز بدون أسلوب", COL_ORANGE),
            ("overall", "🎯 مؤشر التآزر الكلي", COL_PURPLE),
        ]
        for idx, (kkey, ktitle, kcol) in enumerate(kpi_specs):
            card = tk.Frame(kpi_row, bg=BG_CARD, highlightbackground=BG_BORDER, highlightthickness=1)
            card.pack(side="right", fill="x", expand=True, padx=(0 if idx == 0 else 6, 0))
            tk.Label(
                card, text=rtl(ktitle), bg=BG_CARD, fg=FG_MUTED,
                font=(FONT_UI, 9, "bold"), anchor="e", justify="right",
            ).pack(fill="x", padx=10, pady=(8, 2))
            v_var = tk.StringVar(value="—")
            s_var = tk.StringVar(value="—")
            self.kpi_vars[kkey] = v_var
            self.kpi_sub_vars[kkey] = s_var
            vl = tk.Label(
                card, textvariable=v_var, bg=BG_CARD, fg=kcol,
                font=(FONT_UI, 16, "bold"), anchor="e", justify="right",
            )
            vl.pack(fill="x", padx=10)
            self.kpi_lbls[kkey] = vl
            tk.Label(
                card, textvariable=s_var, bg=BG_CARD, fg=FG_MUTED,
                font=(FONT_UI, 8), anchor="e", justify="right",
            ).pack(fill="x", padx=10, pady=(0, 8))

        # 3. Filter Toolbar
        bar = tk.Frame(self.inner, bg=BG_PANEL, highlightbackground=BG_BORDER, highlightthickness=1)
        bar.pack(fill="x", padx=12, pady=(0, 6))
        tk.Label(
            bar, text=rtl("تصفية الفئة:"), bg=BG_PANEL, fg=FG_TEXT, font=(FONT_UI, 9, "bold"),
        ).pack(side="right", padx=(10, 8), pady=6)

        filters = [
            ("ALL", "🌐 الكل (42)"),
            ("Environment", "🌍 البيئات (10)"),
            ("Tribe", "👑 العشائر (10)"),
            ("Playstyle", "✨ الأساليب (10)"),
            ("Special", "⚡ السرعة والشذوذ والحر (12)"),
            ("ALERT", "🚨 الإنذارات فقط"),
        ]
        for fval, flbl in filters:
            tk.Radiobutton(
                bar,
                text=rtl(flbl),
                variable=self.filter_var,
                value=fval,
                command=self._render_table,
                bg=BG_PANEL, fg=FG_TEXT, selectcolor=BG_INPUT,
                activebackground=BG_PANEL, activeforeground=COL_CYAN,
                font=(FONT_UI, 9), indicatoron=False, padx=10, pady=4, relief="flat", cursor="hand2",
            ).pack(side="right", padx=3, pady=5)

        tk.Button(
            bar, text=rtl("🔄 تحديث الآن"), command=self.refresh,
            bg=COL_BLUE, fg="#FFFFFF", relief="flat", font=(FONT_UI, 9, "bold"),
            padx=12, pady=4, cursor="hand2",
        ).pack(side="left", padx=10, pady=5)

        # 4. Main Treeview (42 Models Synergy Proof Table)
        tbl_wrap = tk.Frame(self.inner, bg=BG_PANEL, highlightbackground=BG_BORDER, highlightthickness=1)
        tbl_wrap.pack(fill="both", expand=True, padx=12, pady=(0, 8))

        cols = ("verdict", "proof", "lift", "wr", "reliance", "adoption", "target", "cat", "model")
        self.synergy_tree = ttk.Treeview(tbl_wrap, columns=cols, show="headings", height=18)
        headers = {
            "model": rtl("النموذج"),
            "cat": rtl("الفئة"),
            "target": rtl("علاقة التآزر المطلوبة"),
            "adoption": rtl("الموجود فعلياً في الديك الحالي"),
            "reliance": rtl("اعتماد / تنفيذ %"),
            "wr": rtl("فوز النموذج %"),
            "lift": rtl("أثر التآزر (ΔWR)"),
            "proof": rtl("درجة الإثبات"),
            "verdict": rtl("الحكم الجراحي"),
        }
        widths = {
            "model": 200,
            "cat": 90,
            "target": 185,
            "adoption": 235,
            "reliance": 105,
            "wr": 95,
            "lift": 110,
            "proof": 85,
            "verdict": 215,
        }
        for c in cols:
            self.synergy_tree.heading(c, text=headers[c])
            self.synergy_tree.column(c, width=widths[c], anchor="center" if c in ("cat", "reliance", "wr", "lift", "proof") else "e")

        self.synergy_tree.tag_configure("strong", foreground="#34D399")
        self.synergy_tree.tag_configure("mid", foreground="#FBBF24")
        self.synergy_tree.tag_configure("warn", foreground="#FB923C")
        self.synergy_tree.tag_configure("weak", foreground="#F87171")
        self.synergy_tree.tag_configure("nodata", foreground="#94A6C0")

        yscroll = ttk.Scrollbar(tbl_wrap, orient="vertical", command=self.synergy_tree.yview)
        xscroll = ttk.Scrollbar(tbl_wrap, orient="horizontal", command=self.synergy_tree.xview)
        self.synergy_tree.configure(yscrollcommand=yscroll.set, xscrollcommand=xscroll.set)
        yscroll.pack(side="left", fill="y")
        self.synergy_tree.pack(fill="both", expand=True)
        xscroll.pack(fill="x")

        enable_treeview_sorting(self.synergy_tree)
        self.synergy_tree.bind("<<TreeviewSelect>>", self._on_select_row)

        # 5. Drill-Down Surgical Inspector Box
        det_wrap = tk.Frame(self.inner, bg=BG_PANEL, highlightbackground=BG_BORDER, highlightthickness=1)
        det_wrap.pack(fill="x", padx=12, pady=(0, 12))
        tk.Label(
            det_wrap,
            text=rtl("🔎 التشخيص التفصيلي للنموذج المحدد (اضغط على أي صف في الجدول أعلاه)"),
            bg=BG_PANEL, fg=COL_GOLD, font=(FONT_UI, 10, "bold"), anchor="e", justify="right",
        ).pack(fill="x", padx=12, pady=(8, 4))

        self.detail_box = tk.Text(
            det_wrap, height=7, bg=BG_INPUT, fg=FG_TEXT,
            font=(FONT_UI, 9), relief="flat", wrap="word", padx=12, pady=8,
        )
        self.detail_box.pack(fill="x", padx=12, pady=(0, 10))
        self.detail_box.tag_configure("rtl_align", justify="right")
        self.detail_box.config(state="disabled")

    def refresh(self) -> None:
        self._is_dirty = False
        rows, summary = compute_synergy_proof_rows(self.db, self.store)
        self._rows_cache = rows
        self._row_by_mid = {r["model_id"]: r for r in rows}

        gen = summary.get("generation", 0)
        gt = summary.get("gen_target", 0)
        pct = summary.get("progress_pct", 0.0)
        self.banner_var.set(
            rtl(
                f"الحالة الحالية للدوري: جيل {gen}/{gt or '?'} ({pct:.1f}%) — "
                f"تقيس هذه اللوحة هل اكتشفت النماذج بطاقات بيئتها وقاداتها وأساليبها فعلاً من اللعب الحقيقي دون إجبار."
            )
        )

        # Update KPI Cards
        em, et = summary["env_matched"], summary["env_total"]
        tm, tt = summary["tribe_matched"], summary["tribe_total"]
        ss, st = summary["style_saturated"], summary["style_total"]
        fw = summary["style_false_wins"]
        avg_p = summary["avg_proof_score"]

        self.kpi_vars["env_match"].set(f"{em} / {et}")
        self.kpi_sub_vars["env_match"].set(rtl(f"{100.0 * em / max(1, et):.0f}% اختاروا بيئة عنصرهم"))
        self.kpi_lbls["env_match"].config(fg=COL_GREEN if em >= 7 else (COL_GOLD if em >= 4 else COL_RED))

        self.kpi_vars["tribe_match"].set(f"{tm} / {tt}")
        self.kpi_sub_vars["tribe_match"].set(rtl(f"{100.0 * tm / max(1, tt):.0f}% اختاروا قائد عشيرتهم"))
        self.kpi_lbls["tribe_match"].config(fg=COL_GREEN if tm >= 7 else (COL_GOLD if tm >= 4 else COL_RED))

        self.kpi_vars["style_sat"].set(f"{ss} / {st}")
        self.kpi_sub_vars["style_sat"].set(rtl(f"أساليب بإتقان >= 55%"))
        self.kpi_lbls["style_sat"].config(fg=COL_GREEN if ss >= 7 else (COL_GOLD if ss >= 4 else COL_RED))

        self.kpi_vars["false_wins"].set(str(fw))
        self.kpi_sub_vars["false_wins"].set(rtl("فوز >=55% لكن إتقان أسلوب <35%"))
        self.kpi_lbls["false_wins"].config(fg=COL_GREEN if fw == 0 else (COL_GOLD if fw <= 2 else COL_RED))

        self.kpi_vars["overall"].set(f"{avg_p:.1f}%")
        self.kpi_sub_vars["overall"].set(rtl("متوسط إثبات التآزر للـ 30 نموذجاً"))
        self.kpi_lbls["overall"].config(fg=COL_GREEN if avg_p >= 65.0 else (COL_GOLD if avg_p >= 40.0 else COL_RED))

        self._render_table()

    def _render_table(self) -> None:
        self.synergy_tree.delete(*self.synergy_tree.get_children())
        flt = self.filter_var.get()

        cat_ar_map = {
            "Environment": "بيئة",
            "Tribe": "عشيرة",
            "Playstyle": "أسلوب",
            "Free": "حر",
            "Blitz": "سرعة",
            "Anomaly": "شذوذ",
        }

        shown: List[Dict[str, Any]] = []
        for r in self._rows_cache:
            cat = r["category"]
            if flt == "Environment" and cat != "Environment":
                continue
            elif flt == "Tribe" and cat != "Tribe":
                continue
            elif flt == "Playstyle" and cat != "Playstyle":
                continue
            elif flt == "Special" and cat not in ("Free", "Blitz", "Anomaly"):
                continue
            elif flt == "ALERT" and r["tag"] not in ("warn", "weak"):
                continue
            shown.append(r)

        for r in shown:
            rel_s = f"{r['reliance_pct']:.1f}%" if r["reliance_pct"] is not None else "—"
            wr_s = f"{r['wr_pct']:.1f}%" if r["wr_pct"] is not None else "—"
            if r["synergy_wr"] is not None and r["synergy_lift"] is not None:
                lift_s = f"{r['synergy_wr']:.0f}% ({r['synergy_lift']:+.1f}%)"
            elif r["synergy_wr"] is not None:
                lift_s = f"{r['synergy_wr']:.0f}%"
            else:
                lift_s = "—"
            proof_s = f"{r['proof_score']:.0f}%"
            vals = (
                rtl(r["verdict"]),
                proof_s,
                lift_s,
                wr_s,
                rel_s,
                rtl(r["adoption_txt"]),
                rtl(r["target_label"]),
                rtl(cat_ar_map.get(r["category"], r["category"])),
                r["display_name"],
            )
            self.synergy_tree.insert("", "end", iid=r["model_id"], values=vals, tags=(r["tag"],))

        try:
            auto_expand_treeview_columns(self.synergy_tree)
        except Exception:
            pass

        if shown:
            first_id = shown[0]["model_id"]
            self.synergy_tree.selection_set(first_id)
            self._show_detail(first_id)
        else:
            self._set_detail_text("لا توجد نماذج مطابقة لهذا الفلتر حالياً.")

    def _on_select_row(self, _event: Optional[tk.Event] = None) -> None:
        sel = self.synergy_tree.selection()
        if sel:
            self._show_detail(sel[0])

    def _show_detail(self, mid: str) -> None:
        r = self._row_by_mid.get(mid)
        if not r:
            return
        lines = [
            f"📌 {r['display_name']}  |  الحكم: {r['verdict']}  |  درجة إثبات التآزر: {r['proof_score']:.1f}%",
            "─" * 78,
        ]
        lines.extend(r.get("detail_lines") or [])
        self._set_detail_text("\n".join(lines))

    def _set_detail_text(self, txt: str) -> None:
        self.detail_box.config(state="normal")
        self.detail_box.delete("1.0", "end")
        self.detail_box.insert("1.0", rtl(txt), "rtl_align")
        self.detail_box.config(state="disabled")
