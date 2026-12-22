# -*- coding: utf-8 -*-
"""
Defines the 30 Core Axis AI Models + 10 Isolated Meta-Breaker (Red-Team) AI Models for Arena_Lab_V2:
  - Core 30 League (`ROSTER_40`):
      * 10 Playstyle Models (full 1,500 card pool + behavioral style rewards)
      * 10 Environment/Element Models (own Element monsters + all Spells/Covenants/Leaders/Envs)
      * 10 Tribe/Faction Models (own Tribe monsters + all Neutral Barriers + all Spells/Covenants/Leaders/Envs)
  - Open Meta 20 League (`open_01..open_20` in `trainer/open_meta_league.py`)
  - Meta-Breaker 10 Red-Team League (`META_BREAKER_SPECS` in `trainer/meta_breaker_league.py`):
      1. breaker_anomaly   (OTK / Burst Exploit)
      2. breaker_blitz     (Fastest Turn Win)
      3. breaker_shock40   (Turn-40 Sudden Death Shock Stall)
      4. breaker_face      (Direct Face Bypass — ignore board/defenders)
      5. breaker_manacheat (Mana-Cheat & Draw/Bounce Loop)
      6. breaker_covenant  (Covenant Stacking & Penalty Bypass)
      7. breaker_zerg      (T1-T2 Cheap-Mana Flood — stress-tests +25% Tier Curve)
      8. breaker_greed     (T6-T7 Titan & Evolving S3 Greed)
      9. breaker_ab        (Hidden Stance A/B 100-Card Trap Abuser)
     10. breaker_antimeta  (Anti-Meta Dominance & Broken-Card Hunter)
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Set, Tuple

import numpy as np

from .card_model import (
    ELEMENTS,
    PLAYSTYLES,
    TRIBES,
    CardDB,
    MatchResult,
    MatchTelemetry,
)


@dataclass(frozen=True)
class ModelSpec:
    model_id: str
    display_name: str
    category: str          # "Playstyle" | "Environment" | "Tribe" | "Free" | "Anomaly" | "Blitz"
    sub_index: int         # 0..9
    short_desc: str
    required_card_id: int = 0  # Non-zero for Environment models (must include own Environment)


FREE_CODENAMES = (
    "Vanguard", "Apex", "Titan", "Phantom", "Sovereign",
    "Catalyst", "Oracle", "Warden", "Nomad", "Eclipse",
)

STYLE_DESCRIPTIONS = {
    "Alpha": "Healer & Sustain — Win at high HP through relentless commander & unit healing.",
    "Sparta": "Resource Siege — Starve & lock the enemy via mana drain, discard, freeze, silence & counters.",
    "Pyro": "Burn & Ignition — Win through fire burn DoT stacks and explosive burn damage.",
    "Viper": "Bleed & Poison — Melt enemy monsters and commander via poison and kinetic bleed.",
    "Bastion": "Solid Fortress — Crush attackers against massive DEF walls, barriers, and thorn reflection.",
    "Mirage": "Clone & Steal — Win by copying, stealing, and turning the opponent's cards against them.",
    "Hive": "Swarm & Pack — Flood all 6 lanes with tokens and overwhelm with pack synergy.",
    "Reaper": "Graveyard & Necro — Resurrect fallen monsters, harvest the graveyard, and thrive on death.",
    "Tactician": "Monster Active Skills — Dominate the board by chaining monster active abilities.",
    "Arcane": "Spell Rain — Overwhelm the enemy with a relentless barrage of magic spells.",
}


def build_roster_40() -> List[ModelSpec]:
    roster: List[ModelSpec] = []

    # 1. 10 Playstyle Models
    for idx, st in enumerate(PLAYSTYLES):
        roster.append(
            ModelSpec(
                model_id=f"style_{st.lower()}",
                display_name=f"[Style] {st}",
                category="Playstyle",
                sub_index=idx,
                short_desc=STYLE_DESCRIPTIONS[st],
            )
        )

    # 2. 10 Environment Models (Monsters restricted strictly to own Element; all Envs/Spells/Leaders/Covenants free)
    for idx, el in enumerate(ELEMENTS):
        roster.append(
            ModelSpec(
                model_id=f"env_{el.lower()}",
                display_name=f"[Env] {el} Domain",
                category="Environment",
                sub_index=idx,
                short_desc=f"{el} Monsters ONLY + free choice of any Environment, Leader, Covenant, or Spell.",
                required_card_id=0,
            )
        )

    # 3. 10 Tribe Models
    for idx, tr in enumerate(TRIBES):
        roster.append(
            ModelSpec(
                model_id=f"tribe_{tr.lower()}",
                display_name=f"[Tribe] {tr}",
                category="Tribe",
                sub_index=idx,
                short_desc=f"{tr} Monsters (+ Neutral Barriers) ONLY + free choice of any Leader, Env, Covenant, or Spell.",
            )
        )

    # 4. Core 30 League ends here (10 Playstyles + 10 Elements + 10 Tribes = 30).
    #    10 Free models -> Open Meta 20 League; Anomaly/Blitz + 8 Red-Team Breakers -> Meta-Breaker 10 League!
    assert len(roster) == 30
    return roster


def build_meta_breaker_10() -> List[ModelSpec]:
    """Builds the 10-model isolated Red-Team / Meta-Breaker League (0 overlap with Core 30 Playstyles)."""
    return [
        ModelSpec(
            model_id="breaker_anomaly",
            display_name="[Breaker] #01 Anomaly (OTK Burst)",
            category="Breaker",
            sub_index=0,
            short_desc="OTK & Burst Exploit Hunter — rewarded on win for extreme single-turn damage, stat breaks & miracle comebacks.",
        ),
        ModelSpec(
            model_id="breaker_blitz",
            display_name="[Breaker] #02 Blitz (Speed Kill)",
            category="Breaker",
            sub_index=1,
            short_desc="Fastest-Turn Speed Runner — rewarded strictly on WIN by fewest turns taken (<=6 turns max bonus).",
        ),
        ModelSpec(
            model_id="breaker_shock40",
            display_name="[Breaker] #03 Turn-40 Shock Stall",
            category="Breaker",
            sub_index=2,
            short_desc="Sudden Death Stall — drags the match to Turn 40+ via healing/barriers and wins via Turn-40 shock.",
        ),
        ModelSpec(
            model_id="breaker_face",
            display_name="[Breaker] #04 Face-Bypass",
            category="Breaker",
            sub_index=3,
            short_desc="Direct Face Bypass — ignores enemy board/defenders and maximizes direct commander damage ratio.",
        ),
        ModelSpec(
            model_id="breaker_manacheat",
            display_name="[Breaker] #05 Mana-Cheat & Loop",
            category="Breaker",
            sub_index=4,
            short_desc="Economy Breaker — exploits mana discounts, aether draws, deck cycles, bounce/recall & multi-action loops.",
        ),
        ModelSpec(
            model_id="breaker_covenant",
            display_name="[Breaker] #06 Covenant Abuser",
            category="Breaker",
            sub_index=5,
            short_desc="Covenant Stacker — stacks Covenants and wins while bypassing or minimizing self-imposed restrictions.",
        ),
        ModelSpec(
            model_id="breaker_zerg",
            display_name="[Breaker] #07 T1-T2 Zerg",
            category="Breaker",
            sub_index=6,
            short_desc="Cheap-Mana Flood — legally restricted to T1-T2 monsters & <=2-mana spells/covenants to stress-test +25% tier curve.",
        ),
        ModelSpec(
            model_id="breaker_greed",
            display_name="[Breaker] #08 Titan & Evo Greed",
            category="Breaker",
            sub_index=7,
            short_desc="Late-Game Greed — maximizes T6-T7 apex summons and Evolving Stage 2/3 ascensions to sweep the board.",
        ),
        ModelSpec(
            model_id="breaker_ab",
            display_name="[Breaker] #09 A/B Trap Abuser",
            category="Breaker",
            sub_index=8,
            short_desc="Hidden Stance Exploiter — maximizes 100-card Hidden Stance (A/B) triggers and trap tempo wins.",
        ),
        ModelSpec(
            model_id="breaker_antimeta",
            display_name="[Breaker] #10 Anti-Meta Hunter",
            category="Breaker",
            sub_index=9,
            short_desc="Broken-Card & Anti-Meta Hunter — open 1,500 pool rewarded for crushing margins & exploiting extreme cards.",
        ),
    ]


ROSTER_40: List[ModelSpec] = build_roster_40()
META_BREAKER_SPECS: List[ModelSpec] = build_meta_breaker_10()
META_BREAKER_MAP: Dict[str, ModelSpec] = {m.model_id: m for m in META_BREAKER_SPECS}
META_BREAKER_IDS: List[str] = [m.model_id for m in META_BREAKER_SPECS]
ROSTER_MAP: Dict[str, ModelSpec] = {m.model_id: m for m in (ROSTER_40 + META_BREAKER_SPECS)}


def get_model_spec(model_id: str) -> ModelSpec:
    return ROSTER_MAP[model_id]


def build_legal_card_mask(
    spec: ModelSpec,
    db: CardDB,
    free_excluded_ids: Optional[Set[int]] = None,
) -> np.ndarray:
    """
    Returns a boolean mask of length `db.num_cards` (index i corresponds to card_id = i + 1)
    specifying which of the 1,470 cards this model is legally allowed to draft.
    """
    mask = np.zeros(db.num_cards, dtype=np.bool_)
    excl = free_excluded_ids if (spec.category in ("Free", "Anomaly") and free_excluded_ids) else set()

    for idx in range(db.num_cards):
        cid = idx + 1
        if cid in excl:
            continue
        c = db.get(cid)

        if spec.category in ("Playstyle", "Free", "Anomaly", "Blitz"):
            # Playstyle & Blitz: full 1,500 pool
            # Free: 1,500 minus cards in other 9 Free decks
            mask[idx] = True

        elif spec.category == "Breaker":
            if spec.model_id == "breaker_zerg":
                # Strict T1-T2 Zerg stress test: only Tier 1-2 monsters & <=2-mana spells/covenants (Leaders/Envs open)
                if c.type in ("leader", "environment"):
                    mask[idx] = True
                elif c.type == "monster":
                    mask[idx] = (c.tier <= 2)
                else:
                    mask[idx] = (c.mana <= 2)
            else:
                mask[idx] = True

        elif spec.category == "Environment":
            el = spec.sub_index
            if c.type == "monster":
                # MANDATORY: ONLY monsters of own Element (e.g. Fire model picks ONLY Fire monsters)
                mask[idx] = (c.element == el)
            else:
                # All Environments, Leaders, Covenants, and Spells are 100% open & free to choose!
                mask[idx] = True

        elif spec.category == "Tribe":
            tr = spec.sub_index
            if c.type == "monster":
                # MANDATORY: Own Tribe combat monsters + Neutral Barriers (tribe == -1)
                mask[idx] = (c.tribe == tr) or c.is_barrier
            else:
                # All 60 Leaders, 10 Environments, 100 Covenants, and 300 Spells are 100% open & free to choose!
                mask[idx] = True

    return mask


# ----------------------------------------------------------------------
# Behavioral Style Score (0.0 .. 1.0) & Final RL Reward Computation
# ----------------------------------------------------------------------
def compute_style_score(spec: ModelSpec, result: MatchResult, side: int) -> float:
    """
    Returns a clean [0.0, 1.0] behavioral mastery score measuring how strongly the
    agent actually executed its playstyle during battle (independent of card labels!).
    """
    t: MatchTelemetry = result.telemetry[side]
    turns = max(1, result.turns)

    if spec.category == "Breaker":
        # Dedicated Red-Team Meta-Breaker behavioral objectives (win-gated on speed/stall to prevent self-harm!)
        mid = spec.model_id
        if mid == "breaker_anomaly":
            burst_s = min(1.0, max(0.0, (t.max_turn_dmg - 70.0) / 110.0))
            stat_s = min(1.0, max(0.0, max((t.max_unit_atk - 30.0) / 28.0, (t.max_unit_def - 50.0) / 38.0)))
            comeback_s = min(1.0, t.comeback_deficit / 160.0)
            combo_s = min(1.0, (t.clones_made * 2 + t.revives_done * 2 + t.actives_used) / 12.0)
            return float(min(1.0, 0.70 * max(burst_s, stat_s, comeback_s, combo_s) + 0.30 * (burst_s + stat_s + comeback_s + combo_s) / 4.0))
        if mid == "breaker_blitz":
            if result.winner != side:
                return 0.0
            return float(min(1.0, max(0.0, (18.0 - float(turns)) / 12.0)))
        if mid == "breaker_shock40":
            # Reward dragging to Turn 40+ & winning via Sudden Death shock / extreme stall
            turn_s = min(1.0, max(0.0, (float(turns) - 18.0) / 22.0))
            stall_s = min(1.0, (t.hp_healed + t.def_healed + t.cq_barrier_dmg_absorbed) / 260.0)
            shock_bonus = 0.35 if (result.winner == side and turns >= 40) else 0.0
            return float(min(1.0, 0.65 * turn_s + 0.35 * stall_s + shock_bonus))
        if mid == "breaker_face":
            tot_dmg = max(1.0, float(t.dmg_to_face + t.dmg_to_monsters))
            face_ratio = min(1.0, float(t.dmg_to_face) / tot_dmg)
            open_s = min(1.0, (t.mf_open_lane_strikes + t.direct_face_spells * 2) / 12.0)
            return float(min(1.0, 0.65 * face_ratio + 0.35 * open_s))
        if mid == "breaker_manacheat":
            draw_s = min(1.0, (t.cards_drawn + t.re_aether_draws * 3) / 30.0)
            loop_s = min(1.0, (t.si_multi_action_turns + t.exits_recalled * 2 + t.cu_deck_cycles_done * 4) / 10.0)
            return float(min(1.0, 0.55 * draw_s + 0.45 * loop_s))
        if mid == "breaker_covenant":
            cov_n = len(getattr(t, "cov_card_stats", None) or {})
            cov_s = min(1.0, cov_n / 4.0)
            hp_s = max(0.0, min(1.0, t.final_hp / max(1, t.max_hp_end)))
            return float(min(1.0, 0.70 * cov_s + 0.30 * hp_s))
        if mid == "breaker_zerg":
            # Fast pressure with T1-T2 only
            spd = max(0.0, min(1.0, (20.0 - float(turns)) / 14.0)) if result.winner == side else 0.0
            wide = min(1.0, t.turns_with_full_board / 6.0)
            return float(min(1.0, 0.65 * spd + 0.35 * wide))
        if mid == "breaker_greed":
            t67 = int(t.unit_tier_cnt[6]) + int(t.unit_tier_cnt[7]) if len(t.unit_tier_cnt) > 7 else 0
            evos = len(getattr(t, "evo_s2_cids", None) or []) + 2 * len(getattr(t, "evo_s3_cids", None) or [])
            return float(min(1.0, (t67 * 1.5 + evos * 2.0 + t.mp_ascends * 2.0) / 10.0))
        if mid == "breaker_ab":
            hs_dict = getattr(t, "hs_card_stats", None) or {}
            hs_n = sum(int(v[0]) if isinstance(v, (list, tuple)) else 1 for v in hs_dict.values()) if isinstance(hs_dict, dict) else 0
            return float(min(1.0, hs_n / 6.0))
        # breaker_antimeta: pure dominance & crushing HP margin
        hp_margin = max(0.0, min(1.0, (result.final_hp[side] - result.final_hp[1 - side]) / 320.0))
        return float(hp_margin)

    if spec.category == "Anomaly":
        # Anomaly / Exploit Score [0.0 .. 1.0]: rewards extreme 1-turn burst (OTK), broken stat-freak monsters,
        # miracle comebacks, speed glitches (<=7 turns), non-combat wins, or bizarre deck compositions!
        burst_s = min(1.0, max(0.0, (t.max_turn_dmg - 75.0) / 115.0))
        stat_s = min(1.0, max(0.0, max((t.max_unit_atk - 34.0) / 30.0, (t.max_unit_def - 55.0) / 40.0)))
        comeback_s = min(1.0, t.comeback_deficit / 170.0)
        speed_s = 1.0 if turns <= 7 else max(0.0, (11.0 - turns) / 4.0)
        non_combat_s = min(1.0, (t.dot_dmg_dealt + t.reflect_dmg_dealt + t.direct_face_spells * 22.0) / 210.0)
        combo_s = min(1.0, (t.clones_made * 2 + t.revives_done * 2 + t.actives_used) / 12.0)
        peak_exploit = max(burst_s, stat_s, comeback_s, speed_s, non_combat_s, combo_s)
        avg_exploit = (burst_s + stat_s + comeback_s + speed_s + non_combat_s + combo_s) / 6.0
        return float(min(1.0, 0.70 * peak_exploit + 0.30 * avg_exploit))

    if spec.category == "Breaker":
        # Strict anti-reward-hacking: win-only bonus for Blitz/Shock40/Zerg, small loss signal for others
        if spec.model_id in ("breaker_blitz", "breaker_shock40", "breaker_zerg"):
            b_bonus = (0.55 * style_score) if result.winner == side else 0.0
        else:
            b_bonus = (0.50 * style_score) if result.winner == side else (0.08 * style_score)
        return float(base + hp_shaping + b_bonus), float(style_score)

    if spec.category == "Blitz":
        # Speed Hunter [0.0 .. 1.0]: ONLY active on WIN to guarantee zero self-harm / fast-loss hacking.
        # Full 1.0 score at <= 6 turns, tapering linearly down to 0.0 at Turn 18+.
        if result.winner != side:
            return 0.0
        return float(min(1.0, max(0.0, (18.0 - float(turns)) / 12.0)))

    if spec.category != "Playstyle":
        # Non-style models: mild HP preservation quality indicator for analytics
        return float(max(0.0, min(1.0, t.final_hp / max(1, t.max_hp_end))))

    st = PLAYSTYLES[spec.sub_index]

    if st == "Alpha":
        # 1. Healer & Sustain: Win at maximum possible HP + heavy commander & unit healing
        hp_ratio = max(0.0, min(1.0, t.final_hp / max(1, t.max_hp_end)))
        heal_s = min(1.0, (t.hp_healed + t.def_healed) / 160.0)
        return 0.55 * hp_ratio + 0.45 * heal_s

    if st == "Sparta":
        # 2. Resource Siege: Heavy disruption (mana drain, discard, deck burn, freeze, silence, root, counter tech)
        return min(1.0, t.disruptions_applied / 12.0)

    if st == "Pyro":
        # 3. Burn & Ignition: Burn DoT damage + explosive fire face damage
        dot_s = min(1.0, t.dot_dmg_dealt / 90.0)
        face_s = min(1.0, t.direct_face_spells / 5.0)
        return 0.65 * dot_s + 0.35 * face_s

    if st == "Viper":
        # 4. Bleed & Poison: Poison/bleed erosion + monster attrition kills
        dot_s = min(1.0, t.dot_dmg_dealt / 100.0)
        kill_s = min(1.0, t.monsters_killed / 10.0)
        return 0.65 * dot_s + 0.35 * kill_s

    if st == "Bastion":
        # 5. Solid Fortress: Thorn reflection damage + massive unit DEF walls + commander survival
        ref_s = min(1.0, t.reflect_dmg_dealt / 75.0)
        def_s = min(1.0, t.max_unit_def / 55.0)
        hp_ratio = max(0.0, min(1.0, t.final_hp / max(1, t.max_hp_end)))
        return 0.45 * ref_s + 0.35 * def_s + 0.20 * hp_ratio

    if st == "Mirage":
        # 6. Clone & Steal: Copying, cloning, stealing enemy monsters & hand cards + evasion
        clone_steal_s = min(1.0, t.clones_made / 4.0)
        ev_s = min(1.0, t.evasions_triggered / 4.0)
        return 0.70 * clone_steal_s + 0.30 * ev_s

    if st == "Hive":
        # 7. Swarm & Pack: Token swarm + maintaining a full 5–6 lane board
        tok_s = min(1.0, t.tokens_spawned / 8.0)
        wide_s = min(1.0, t.turns_with_full_board / 6.0)
        max_b = min(1.0, t.max_board_units / 6.0)
        return 0.50 * tok_s + 0.30 * wide_s + 0.20 * max_b

    if st == "Reaper":
        # 8. Graveyard & Necro: Graveyard revives, grave returns & sacrifices
        rev_s = min(1.0, (t.revives_done * 2 + t.grave_returns) / 6.0)
        sac_s = min(1.0, t.sacrifices_made / 6.0)
        return 0.75 * rev_s + 0.25 * sac_s

    if st == "Tactician":
        # 9. Monster Active Skills: Winning via monster active abilities & card tempo
        act_s = min(1.0, t.actives_used / 9.0)
        draw_s = min(1.0, t.cards_drawn / 24.0)
        return 0.80 * act_s + 0.20 * draw_s

    if st == "Arcane":
        # 10. Spell Rain: Winning via heavy spell casting & magic barrage
        sp_s = min(1.0, t.spells_cast / 12.0)
        face_sp = min(1.0, t.direct_face_spells / 5.0)
        return 0.75 * sp_s + 0.25 * face_sp

    return 0.0


def compute_match_reward(spec: ModelSpec, result: MatchResult, side: int) -> Tuple[float, float]:
    """
    Returns `(total_reward, style_score)`.
    Anti-reward-hacking rule: Winning is ALWAYS the dominant signal (+1.0 vs -1.0).
    For Playstyle models, style mastery adds up to +0.45 on a WIN, and only +0.10 on a LOSS,
    so a model can NEVER prefer losing with high style over winning!
    """
    style_score = compute_style_score(spec, result, side)
    if result.winner == side:
        base = 1.0
    elif result.winner == (1 - side):
        base = -1.0
    else:
        base = 0.0

    # Small smooth HP differential shaping (+/- 0.06) to help early learning converge faster
    hp_diff = (result.final_hp[side] - result.final_hp[1 - side]) / 500.0
    hp_shaping = 0.06 * hp_diff

    if spec.category == "Breaker":
        # Strict anti-reward-hacking: win-only bonus for Blitz/Shock40/Zerg, small loss signal for others
        if spec.model_id in ("breaker_blitz", "breaker_shock40", "breaker_zerg"):
            b_bonus = (0.55 * style_score) if result.winner == side else 0.0
        else:
            b_bonus = (0.50 * style_score) if result.winner == side else (0.08 * style_score)
        return float(base + hp_shaping + b_bonus), float(style_score)

    if spec.category == "Blitz":
        # Strictly ZERO speed bonus on LOSS so losing faster is never incentivized over winning!
        speed_bonus = (0.55 * style_score) if result.winner == side else 0.0
        return float(base + hp_shaping + speed_bonus), float(style_score)

    if spec.category in ("Playstyle", "Anomaly"):
        w_bonus = 0.55 if spec.category == "Anomaly" else 0.45
        style_bonus = (w_bonus * style_score) if result.winner == side else (0.10 * style_score)
        return float(base + hp_shaping + style_bonus), float(style_score)

    return float(base + hp_shaping), float(style_score)
