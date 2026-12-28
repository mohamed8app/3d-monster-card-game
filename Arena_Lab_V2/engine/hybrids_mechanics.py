# -*- coding: utf-8 -*-
"""
Dedicated Tribe-Path Hybrids Mechanics (`tr_hy_*` — 43 cards, 86 unique ops) for Arena_Lab_V2.
Mirrored 1-to-1 by Unity `TribeMechanicsEngine.Hybrids.cs`.
"""
from __future__ import annotations
from typing import Any, Dict, List, Optional
from .card_model import BOARD_SLOTS, MonsterUnit
from . import mon_mechanics as _m

TRIBE_HYBRIDS = 7


def _is_hybrid(u: Optional[MonsterUnit]) -> bool:
    return bool(u is not None and u.deff > 0 and u.tribe == TRIBE_HYBRIDS)


def _living_hybrids(eng: Any, side: int, exclude: Optional[MonsterUnit] = None) -> List[MonsterUnit]:
    return [u for u in _m._living(eng, side) if u.tribe == TRIBE_HYBRIDS and u is not exclude]


def _is_lone_hybrid(eng: Any, side: int, u: MonsterUnit) -> bool:
    return _is_hybrid(u) and len(_living_hybrids(eng, side, exclude=u)) == 0


def _eff_atk(u: Optional[MonsterUnit]) -> int:
    if u is None or u.deff <= 0:
        return 0
    return max(0, u.atk + u.temp_atk_buff - u.weakened)


def _has_any_debuff(u: Optional[MonsterUnit]) -> bool:
    if u is None or u.deff <= 0:
        return False
    return (
        u.burn > 0 or u.poison > 0 or u.bleed > 0 or u.contagion_turns > 0
        or u.frozen > 0 or u.silenced > 0 or u.rooted > 0 or u.weakened > 0
        or u.anti_heal_turns > 0 or u.blind_turns > 0 or u.vulnerable_turns > 0
        or u.disarm_turns > 0 or u.skill_locked_turns > 0 or u.shifting_curse_dmg > 0
        or u.sleep_turns > 0
    )


def _has_positive_buff(u: Optional[MonsterUnit]) -> bool:
    if u is None or u.deff <= 0:
        return False
    return (
        u.taunt or u.stealth or u.stealth_turns > 0 or u.temp_atk_buff > 0
        or u.temp_def_buff > 0 or u.status_immune_turns > 0 or u.double_strike
        or u.double_strike_temp or u.undying_turns > 0 or u.evasion_turns > 0
        or int(getattr(u, "_tr_hy_evade_charges", 0)) > 0
        or int(getattr(u, "_tr_hy_temp_dr", 0)) > 0
    )


def _has_any_dr(u: Optional[MonsterUnit]) -> bool:
    if u is None or u.deff <= 0:
        return False
    return (
        int(getattr(u, "_tr_hy_temp_dr", 0)) > 0
        or int(getattr(u, "_mon_temp_dr", 0)) > 0
        or any(pa.get("kind") in ("dmg_reduce", "tr_hy_1041_p1", "tr_hy_955_p1") for pa in u.passives)
    )


def _grant_evade_1(u: Optional[MonsterUnit]) -> bool:
    """Grant Evade 1 charge if unit currently has 0 evade charges (non-stacking). Does NOT trigger evade passives."""
    if u is None or u.deff <= 0 or u.is_barrier:
        return False
    if int(getattr(u, "_tr_hy_evade_charges", 0)) <= 0:
        u._tr_hy_evade_charges = 1
        return True
    return False


def _restore_missing_def(u: Optional[MonsterUnit], amt: int) -> int:
    if u is None or u.deff <= 0 or amt <= 0 or u.anti_heal_turns > 0:
        return 0
    missing = max(0, u.max_def - u.deff)
    healed = min(missing, amt)
    if healed > 0:
        u.deff += healed
    return healed


def _reduce_current_def(u: Optional[MonsterUnit], amt: int) -> int:
    """Reduce Current DEF only (min 1, MaxDEF unchanged)."""
    if u is None or u.deff <= 1 or amt <= 0:
        return 0
    new_def = max(1, u.deff - amt)
    diff = u.deff - new_def
    u.deff = new_def
    return diff


def _cleanse_one_debuff(u: Optional[MonsterUnit]) -> bool:
    if u is None or u.deff <= 0 or not _has_any_debuff(u):
        return False
    if u.frozen > 0:
        u.frozen = 0
        return True
    if u.disarm_turns > 0:
        u.disarm_turns = 0
        return True
    if u.skill_locked_turns > 0:
        u.skill_locked_turns = 0
        return True
    if u.blind_turns > 0:
        u.blind_turns = 0
        return True
    if u.rooted > 0:
        u.rooted = 0
        return True
    if u.weakened > 0:
        u.weakened = 0
        return True
    if u.burn > 0:
        u.burn = 0
        u.burn_turns = 0
        return True
    if u.poison > 0:
        u.poison = 0
        return True
    if u.bleed > 0:
        u.bleed = 0
        u.bleed_turns = 0
        return True
    if u.anti_heal_turns > 0:
        u.anti_heal_turns = 0
        return True
    if u.vulnerable_turns > 0:
        u.vulnerable_turns = 0
        return True
    if u.silenced > 0:
        u.silenced = 0
        return True
    return False


def _strip_one_buff(u: Optional[MonsterUnit]) -> bool:
    if u is None or u.deff <= 0:
        return False
    if int(getattr(u, "_tr_hy_evade_charges", 0)) > 0:
        u._tr_hy_evade_charges = 0
        return True
    if int(getattr(u, "_tr_hy_temp_dr", 0)) > 0:
        u._tr_hy_temp_dr = 0
        return True
    return _m._strip_one_positive_buff(u)


def _apply_weaken(u: Optional[MonsterUnit], amt: int) -> bool:
    if u is None or u.deff <= 0 or u.is_barrier or u.status_immune or u.status_immune_turns > 0:
        return False
    u.weakened = max(u.weakened, amt)
    return True


def _apply_root(u: Optional[MonsterUnit], dur: int) -> bool:
    if u is None or u.deff <= 0 or u.is_barrier or u.status_immune or u.status_immune_turns > 0:
        return False
    u.rooted = max(u.rooted, dur)
    return True


def _apply_disarm(u: Optional[MonsterUnit], dur: int) -> bool:
    if u is None or u.deff <= 0 or u.is_barrier or u.status_immune or u.status_immune_turns > 0:
        return False
    u.disarm_turns = max(u.disarm_turns, dur)
    return True


def _apply_skill_lock(u: Optional[MonsterUnit], dur: int) -> bool:
    if u is None or u.deff <= 0 or u.is_barrier or u.status_immune or u.status_immune_turns > 0:
        return False
    u.skill_locked_turns = max(u.skill_locked_turns, dur)
    return True


def _apply_blind(u: Optional[MonsterUnit], dur: int) -> bool:
    if u is None or u.deff <= 0 or u.is_barrier or u.status_immune or u.status_immune_turns > 0:
        return False
    u.blind_turns = max(u.blind_turns, dur)
    return True


def _apply_freeze(u: Optional[MonsterUnit], dur: int) -> bool:
    if u is None or u.deff <= 0 or u.is_barrier or u.status_immune or u.status_immune_turns > 0:
        return False
    u.frozen = max(u.frozen, dur)
    return True


def _apply_anti_heal(u: Optional[MonsterUnit], dur: int) -> bool:
    if u is None or u.deff <= 0 or u.is_barrier or u.status_immune or u.status_immune_turns > 0:
        return False
    u.anti_heal_turns = max(u.anti_heal_turns, dur)
    return True


def _apply_burn(u: Optional[MonsterUnit], val: int, dur: int) -> bool:
    if u is None or u.deff <= 0 or u.is_barrier or u.status_immune or u.status_immune_turns > 0:
        return False
    u.burn = max(u.burn, val)
    u.burn_turns = max(u.burn_turns, dur)
    return True


def _apply_poison(u: Optional[MonsterUnit], val: int, dur: int) -> bool:
    if u is None or u.deff <= 0 or u.is_barrier or u.status_immune or u.status_immune_turns > 0:
        return False
    u.poison = max(u.poison, val)
    return True


def _apply_bleed(u: Optional[MonsterUnit], val: int, dur: int) -> bool:
    if u is None or u.deff <= 0 or u.is_barrier or u.status_immune or u.status_immune_turns > 0:
        return False
    u.bleed = max(u.bleed, val)
    u.bleed_turns = max(u.bleed_turns, dur)
    return True


def _notify_hy_debuff_applied(eng: Any, side: int, target: Optional[MonsterUnit]) -> None:
    """#488 P2: Once per turn when an allied Hybrid inflicts Burn/Poison/Bleed/Weaken on an enemy, deal 2 Fire dmg to it."""
    if eng.done or target is None or target.deff <= 0:
        return
    opp_side = 1 - side
    for h in list(_living_hybrids(eng, side)):
        if h.deff <= 0 or h.is_silenced() or eng.done or target.deff <= 0:
            continue
        if any(pa.get("kind") == "tr_hy_488_p2" for pa in h.passives):
            if _m._once_turn(h, "tr_hy_488_p2", eng.turn):
                eng._damage_unit(opp_side, target, 2, source_side=side, killer_unit=h)


def _grant_temp_def_next(u: Optional[MonsterUnit], amt: int) -> None:
    if u is None or u.deff <= 0 or amt <= 0:
        return
    u.max_def += amt
    u.deff += amt
    u._tr_hy_temp_def_next = int(getattr(u, "_tr_hy_temp_def_next", 0)) + amt


def _grant_temp_atk_next(u: Optional[MonsterUnit], amt: int) -> None:
    if u is None or u.deff <= 0 or amt <= 0:
        return
    u.temp_atk_buff += amt
    u._tr_hy_temp_atk_next = int(getattr(u, "_tr_hy_temp_atk_next", 0)) + amt


def _strongest_non_barrier(units: List[MonsterUnit]) -> Optional[MonsterUnit]:
    cands = [u for u in units if u.deff > 0 and not u.is_barrier]
    return _m._strongest(cands) if cands else None


def _top_n_strongest(units: List[MonsterUnit], n: int) -> List[MonsterUnit]:
    alive = [u for u in units if u.deff > 0]
    alive.sort(key=lambda x: (_eff_atk(x), x.deff, -x.slot), reverse=True)
    return alive[:n]


def _draw_or_burn_leader(eng: Any, side: int, fallback_dmg: int, src: Optional[MonsterUnit]) -> None:
    p = eng.players[side]
    if len(p.hand) >= 7:
        if fallback_dmg > 0:
            eng._damage_commander(1 - side, fallback_dmg, source_side=side)
    else:
        eng._draw_card(side, check_deckout=False)


# =====================================================================
# 1. ON SUMMON
# =====================================================================
def hy_on_summon(eng: Any, side: int, u: MonsterUnit) -> None:
    if eng.done or u is None or u.deff <= 0 or u.is_silenced():
        return
    opp_side = 1 - side
    others = _living_hybrids(eng, side, exclude=u)
    for pa in u.passives:
        k = str(pa.get("kind", ""))
        if k in ("tr_hy_493_p1", "tr_hy_711_p1", "tr_hy_1257_p1", "tr_hy_760_p1", "tr_hy_960_p1", "tr_hy_955_p1"):
            u.taunt = True
        elif k == "tr_hy_1360_p1":
            u.taunt = True
            _grant_evade_1(u)
        elif k == "tr_hy_1277_p1":
            _grant_evade_1(u)
            if others and _m._once_turn(u, "tr_hy_1277_p1", eng.turn):
                tgt = _m._strongest(others)
                if tgt is not None:
                    gained = int(getattr(tgt, "_tr_hy_1277_gained", 0))
                    add = min(2, max(0, 6 - gained))
                    if add > 0:
                        tgt.atk += add
                        tgt.max_def += add
                        tgt.deff += add
                        tgt._tr_hy_1277_gained = gained + add
        elif k == "tr_hy_1344_p1":
            _grant_evade_1(u)
        elif k in ("tr_hy_1407_p1", "tr_hy_1136_p1", "tr_hy_662_p1"):
            u.haste = True
        elif k == "tr_hy_1172_p1":
            if others:
                u.haste = True
        elif k == "tr_hy_1022_p1":
            if others:
                u.stealth_turns = max(u.stealth_turns, 1)
        elif k == "tr_hy_1120_p1":
            if others or any(_has_any_debuff(e) for e in _m._living(eng, opp_side)):
                u.stealth_turns = max(u.stealth_turns, 1)
        elif k == "tr_hy_1321_p1":
            if others:
                wk = _m._weakest(others)
                if wk is not None:
                    _grant_evade_1(wk)
                    _restore_missing_def(wk, 3)


# =====================================================================
# 2. TURN START & TURN END
# =====================================================================
def hy_on_turn_start(eng: Any, side: int) -> None:
    p = eng.players[side]
    p._tr_hy_skills_turn = 0
    for u in _m._living(eng, side):
        # Expire until-your-next-turn temporary buffs
        td = int(getattr(u, "_tr_hy_temp_def_next", 0))
        if td > 0:
            u.max_def = max(1, u.max_def - td)
            u.deff = min(u.deff, u.max_def)
            u._tr_hy_temp_def_next = 0
        if int(getattr(u, "_tr_hy_temp_dr", 0)) > 0:
            u._tr_hy_temp_dr = 0
        if getattr(u, "_tr_hy_temp_taunt", False):
            u._tr_hy_temp_taunt = False
            if not any(pa.get("kind") in ("taunt", "tr_hy_493_p1", "tr_hy_711_p1", "tr_hy_1360_p1", "tr_hy_1257_p1", "tr_hy_760_p1", "tr_hy_960_p1", "tr_hy_955_p1") for pa in u.passives):
                u.taunt = False
        # Carry-over temp ATK until end of your next turn
        carry_atk = int(getattr(u, "_tr_hy_temp_atk_next", 0))
        if carry_atk > 0:
            u.temp_atk_buff += carry_atk
            u._tr_hy_temp_atk_next = 0
        # Carry-over #955 P2 Lone Hybrid Pierce for next turn
        if getattr(u, "_tr_hy_955_pierce_next", False):
            u._tr_hy_955_pierce_next = False
            u._tr_temp_pierce = True


def hy_on_turn_end_pre_burn(eng: Any, side: int) -> None:
    if eng.done:
        return
    p = eng.players[side]
    opp_side = 1 - side
    hy_skills = int(getattr(p, "_tr_hy_skills_turn", 0))
    for u in list(_living_hybrids(eng, side)):
        if u.deff <= 0 or u.is_silenced() or eng.done:
            continue
        for pa in u.passives:
            k = str(pa.get("kind", ""))
            if k == "tr_hy_1430_p1":
                wounded = [h for h in _living_hybrids(eng, side) if h.deff < h.max_def]
                if wounded:
                    wk = _m._weakest(wounded)
                    if wk is not None:
                        _restore_missing_def(wk, 4)
                        _cleanse_one_debuff(wk)
                else:
                    st = _strongest_non_barrier(_m._living(eng, opp_side))
                    if st is not None and _apply_bleed(st, 2, 2):
                        _notify_hy_debuff_applied(eng, side, st)
            elif k == "tr_hy_1240_p1":
                others = _living_hybrids(eng, side, exclude=u)
                if others:
                    if hy_skills >= 1:
                        st = _m._strongest(others)
                        if st is not None:
                            _grant_temp_atk_next(st, 3)
                            _grant_evade_1(st)
                    else:
                        wounded = [h for h in _living_hybrids(eng, side) if h.deff < h.max_def]
                        if wounded:
                            wk = _m._weakest(wounded)
                            if wk is not None:
                                _restore_missing_def(wk, 6)
                        else:
                            eng._heal_commander_with_hooks(side, 4)
                        debuffed = [h for h in _living_hybrids(eng, side) if _has_any_debuff(h)]
                        if debuffed:
                            wk_d = _m._weakest(debuffed)
                            if wk_d is not None:
                                _cleanse_one_debuff(wk_d)
            elif k == "tr_hy_760_p2":
                debuffed_enemies = [e for e in _m._living(eng, opp_side) if _has_any_debuff(e)]
                if len(debuffed_enemies) >= 2:
                    _restore_missing_def(u, 5)
                    _cleanse_one_debuff(u)
            elif k == "tr_hy_833_p2":
                if hy_skills == 0 and int(getattr(p, "_tr_hy_833_p2_turn", -1)) != eng.turn:
                    p._tr_hy_833_p2_turn = eng.turn
                    hybs = _living_hybrids(eng, side)
                    wk = _m._weakest(hybs)
                    if wk is not None:
                        _grant_evade_1(wk)
                    for h in hybs:
                        _cleanse_one_debuff(h)
            elif k == "tr_hy_955_p2":
                others = _living_hybrids(eng, side, exclude=u)
                if others:
                    st = _m._strongest(others)
                    if st is not None:
                        gained = int(getattr(st, "_tr_hy_955_atk_gained", 0))
                        add = min(3, max(0, 9 - gained))
                        if add > 0:
                            st.atk += add
                            st._tr_hy_955_atk_gained = gained + add
                        _cleanse_one_debuff(st)
                else:
                    gained = int(getattr(u, "_tr_hy_955_self_atk", 0))
                    add = min(4, max(0, 12 - gained))
                    if add > 0:
                        u.atk += add
                        u._tr_hy_955_self_atk = gained + add
                    u._tr_hy_955_pierce_next = True


# =====================================================================
# 3. MANUAL ACTIVE SKILL HOOK (BOTH ALLIED HYBRIDS & ENEMY MONSTERS)
# =====================================================================
def hy_on_manual_skill_pre(eng: Any, side: int, caster: Optional[MonsterUnit]) -> None:
    if eng.done or caster is None:
        return
    p = eng.players[side]
    opp_side = 1 - side

    # A) Enemy monster manual skill -> triggers opponent's #1310 P1 and #645 P1
    for h in list(_living_hybrids(eng, opp_side)):
        if h.deff <= 0 or h.is_silenced() or eng.done:
            continue
        for pa in h.passives:
            k = str(pa.get("kind", ""))
            if k == "tr_hy_1310_p1" and _m._once_turn(h, "tr_hy_1310_p1", eng.turn):
                if _apply_weaken(caster, 2):
                    _notify_hy_debuff_applied(eng, opp_side, caster)
                _grant_evade_1(h)
            elif k == "tr_hy_645_p1" and _m._once_turn(h, "tr_hy_645_p1", eng.turn):
                if _apply_weaken(caster, 2):
                    _notify_hy_debuff_applied(eng, opp_side, caster)
                opp_p = eng.players[opp_side]
                if len(opp_p.hand) >= 7:
                    _restore_missing_def(h, 4)
                else:
                    eng._draw_card(opp_side, check_deckout=False)

    # B) Allied Hybrid manual skill -> shared counter + #778, #845, #1242, #1342, #645 P2, #833 P1
    if caster.tribe != TRIBE_HYBRIDS:
        return
    prev_skills = int(getattr(p, "_tr_hy_skills_turn", 0))
    p._tr_hy_skills_turn = prev_skills + 1
    cur_skills = p._tr_hy_skills_turn
    # Store pre-skill count on caster so #964 A2 can check skills activated BEFORE A2!
    caster._tr_hy_skills_before_cast = prev_skills

    # #778 P1 (1/turn across all copies on 1st allied Hybrid manual skill)
    if cur_skills == 1 and int(getattr(p, "_tr_hy_778_used_turn", -1)) != eng.turn:
        has_778 = any(
            not h.is_silenced() and any(pa.get("kind") == "tr_hy_778_p1" for pa in h.passives)
            for h in _living_hybrids(eng, side)
        )
        if has_778:
            p._tr_hy_778_used_turn = eng.turn
            gained = int(getattr(caster, "_tr_hy_778_atk_gained", 0))
            add = min(2, max(0, 6 - gained))
            if add > 0:
                caster.atk += add
                caster._tr_hy_778_atk_gained = gained + add
            p.leader_sf_next_summon_disc = max(int(getattr(p, "leader_sf_next_summon_disc", 0)), 1)

    # #833 P1 (1/turn across all copies on 2nd allied Hybrid manual skill)
    if cur_skills == 2 and int(getattr(p, "_tr_hy_833_p1_turn", -1)) != eng.turn:
        has_833 = any(
            not h.is_silenced() and any(pa.get("kind") == "tr_hy_833_p1" for pa in h.passives)
            for h in _living_hybrids(eng, side)
        )
        if has_833:
            p._tr_hy_833_p1_turn = eng.turn
            p.mana = min(10, p.mana + 1)
            others = _living_hybrids(eng, side, exclude=caster)
            tgt = _m._strongest(others) if others else caster
            if tgt is not None:
                _grant_temp_atk_next(tgt, 3)
                _grant_temp_def_next(tgt, 3)

    for h in list(_living_hybrids(eng, side)):
        if h.deff <= 0 or h.is_silenced() or eng.done:
            continue
        for pa in h.passives:
            k = str(pa.get("kind", ""))
            if k == "tr_hy_845_p1" and _m._once_turn(h, "tr_hy_845_p1", eng.turn):
                others = _living_hybrids(eng, side, exclude=caster)
                benef = _m._strongest(others) if others else caster
                if benef is not None:
                    benef.temp_atk_buff += 3
                    benef._tr_temp_pierce = True
                if len(_living_hybrids(eng, side)) >= 3:
                    eng._damage_commander(opp_side, 3, source_side=side)
            elif k == "tr_hy_1242_p1" and h is not caster and _m._once_turn(h, "tr_hy_1242_p1", eng.turn):
                h.temp_atk_buff += 3
                _cleanse_one_debuff(h)
            elif k == "tr_hy_1342_p1":
                if not h.attacked_this_turn and not h.double_strike and not h.double_strike_temp:
                    h.double_strike_temp = True
            elif k == "tr_hy_645_p2" and _m._once_turn(h, "tr_hy_645_p2", eng.turn):
                st = _m._strongest(_m._living(eng, opp_side))
                if st is not None:
                    _reduce_current_def(st, 2)


# =====================================================================
# 4. COMBAT ATTACK BONUS & PRE-HIT SNAPSHOTS
# =====================================================================
def hy_attack_bonus_dmg(eng: Any, side: int, attacker: MonsterUnit, defender: MonsterUnit) -> int:
    if eng.done or attacker is None or defender is None or attacker.deff <= 0:
        return 0
    bonus = 0
    opp_side = 1 - side
    p = eng.players[side]
    hy_skills = int(getattr(p, "_tr_hy_skills_turn", 0))

    # #1321 P1 continuous non-stacking +2 ATK aura for OTHER allied Hybrids
    if _is_hybrid(attacker):
        all_allies = len(_m._living(eng, side))
        all_enemies = len(_m._living(eng, opp_side))
        if all_allies >= all_enemies:
            has_other_1321 = any(
                h is not attacker and not h.is_silenced() and any(pa.get("kind") == "tr_hy_1321_p1" for pa in h.passives)
                for h in _living_hybrids(eng, side)
            )
            if has_other_1321:
                bonus += 2

    # Pre-hit snapshots for allied Hybrid triggers
    attacker._tr_hy_pre_wounded = (defender.deff < defender.max_def)
    attacker._tr_hy_pre_debuffed = _has_any_debuff(defender)
    attacker._tr_hy_pre_pb = (defender.poison > 0 or defender.bleed > 0)
    attacker._tr_hy_pre_pbw = (defender.poison > 0 or defender.bleed > 0 or defender.weakened > 0)
    attacker._tr_hy_pre_burn = (defender.burn > 0)
    attacker._tr_hy_pre_frozen = (defender.frozen > 0)
    attacker._tr_hy_pre_weakened = (defender.weakened > 0)
    attacker._tr_hy_pre_stealth = (attacker.stealth or attacker.stealth_turns > 0)
    attacker._tr_hy_pre_buffed = _has_positive_buff(defender)
    attacker._tr_hy_pre_def_ge18 = (defender.deff >= 18 or defender.taunt or defender.is_barrier)
    attacker._tr_hy_pre_atk_ge_self = (_eff_atk(defender) >= _eff_atk(attacker))
    attacker._tr_hy_pre_enemies_cnt = len(_m._living(eng, opp_side))

    if attacker.is_silenced():
        return bonus

    for pa in attacker.passives:
        k = str(pa.get("kind", ""))
        if k == "tr_hy_1071_p1":
            if _m._once_turn(attacker, "tr_hy_1071_p1", eng.turn):
                pre_ok = attacker._tr_hy_pre_wounded or (defender.poison > 0 or defender.bleed > 0 or defender.burn > 0 or defender.weakened > 0)
                if defender.max_def > 1:
                    s_max = min(2, defender.max_def - 1)
                    defender.max_def -= s_max
                    defender.deff = max(1, min(defender.deff - s_max, defender.max_def))
                    gained = int(getattr(attacker, "_tr_hy_1071_def_gained", 0))
                    add = min(s_max, max(0, 6 - gained))
                    if add > 0:
                        attacker.max_def += add
                        attacker.deff += add
                        attacker._tr_hy_1071_def_gained = gained + add
                if pre_ok:
                    bonus += 3
                    eng._heal_commander_with_hooks(side, 2)
        elif k == "tr_hy_1407_p1":
            if attacker._tr_hy_pre_pb:
                bonus += 3
        elif k == "tr_hy_516_p1":
            if _living_hybrids(eng, side, exclude=attacker):
                attacker.temp_cleave_1t = True
            if attacker._tr_hy_pre_burn or attacker._tr_hy_pre_wounded:
                bonus += 3
                if _m._once_turn(attacker, "tr_hy_516_heal", eng.turn):
                    _restore_missing_def(attacker, 3)
        elif k == "tr_hy_1007_p1":
            # Lock form at attack start
            full_form = (attacker.deff >= attacker.max_def)
            attacker._tr_hy_1007_form = "full" if full_form else "wounded"
            if full_form and (defender.is_barrier or defender.taunt or _has_any_dr(defender)):
                bonus += 4
        elif k == "tr_hy_1022_p1":
            if attacker._tr_hy_pre_stealth or defender.rooted > 0:
                bonus += 4
                if _m._once_turn(attacker, "tr_hy_1022_dr", eng.turn):
                    attacker._tr_hy_temp_dr = max(int(getattr(attacker, "_tr_hy_temp_dr", 0)), 2)
        elif k == "tr_hy_891_p1":
            if attacker._tr_hy_pre_debuffed and _m._once_turn(attacker, "tr_hy_891_p1", eng.turn):
                bonus += 4
                attacker._tr_hy_891_p1_freeze_armed = True
        elif k == "tr_hy_1172_p1":
            if attacker._tr_hy_pre_buffed:
                _strip_one_buff(defender)
                bonus += 4
                attacker._tr_hy_1172_stripped = True
            else:
                attacker._tr_hy_1172_stripped = False
        elif k == "tr_hy_836_p1":
            if _m._once_turn(attacker, "tr_hy_836_p1", eng.turn):
                if hy_skills >= 1:
                    attacker._tr_temp_pierce = True
                    eng._damage_commander(opp_side, 3, source_side=side)
                else:
                    _grant_temp_atk_next(attacker, 3)
                    _grant_temp_def_next(attacker, 3)
                    _restore_missing_def(attacker, 4)
        elif k == "tr_hy_1120_p2":
            if (attacker._tr_hy_pre_stealth or attacker._tr_hy_pre_pbw) and _m._once_turn(attacker, "tr_hy_1120_p2", eng.turn):
                bonus += 5
                eng._heal_commander_with_hooks(side, 3)
        elif k == "tr_hy_1136_p1":
            if attacker._tr_hy_pre_wounded or attacker._tr_hy_pre_atk_ge_self:
                bonus += 5
                _strip_one_buff(defender)
        elif k == "tr_hy_1413_p1":
            if attacker._tr_hy_pre_enemies_cnt >= 3:
                attacker._tr_hy_1413_form = "cleave"
                attacker.temp_cleave_1t = True
            else:
                attacker._tr_hy_1413_form = "pierce"
                attacker._tr_temp_pierce = True
                bonus += 4
        elif k == "tr_hy_932_p1":
            if _is_lone_hybrid(eng, side, attacker):
                attacker._tr_hy_932_mode = "lone"
                attacker._tr_temp_pierce = True
                if _m._once_turn(attacker, "tr_hy_932_lone", eng.turn):
                    _restore_missing_def(attacker, 5)
            else:
                attacker._tr_hy_932_mode = "pack"
                if attacker._tr_hy_pre_debuffed and _m._once_turn(attacker, "tr_hy_932_pack", eng.turn):
                    bonus += 5
                    attacker._tr_hy_932_freeze_armed = True
        elif k == "tr_hy_662_p1":
            if attacker._tr_hy_pre_wounded or attacker._tr_hy_pre_debuffed:
                attacker._tr_temp_pierce = True
                bonus += 6
        elif k == "tr_hy_964_p1":
            # Lock Tri-Form mode before attack starts, independent 1/turn per mode
            if attacker._tr_hy_pre_wounded or attacker._tr_hy_pre_debuffed:
                attacker._tr_hy_964_mode = "exec"
                if _m._once_turn(attacker, "tr_hy_964_exec", eng.turn):
                    attacker._tr_temp_pierce = True
                    bonus += 6
                    eng._damage_commander(opp_side, 4, source_side=side)
            elif attacker._tr_hy_pre_enemies_cnt >= 3:
                attacker._tr_hy_964_mode = "sweep"
                if _m._once_turn(attacker, "tr_hy_964_sweep", eng.turn):
                    attacker.temp_cleave_1t = True
                    attacker._tr_hy_964_sweep_armed = True
            else:
                attacker._tr_hy_964_mode = "sov"
                if _m._once_turn(attacker, "tr_hy_964_sov", eng.turn):
                    _strip_one_buff(defender)
                    attacker._tr_hy_temp_dr = max(int(getattr(attacker, "_tr_hy_temp_dr", 0)), 3)

    return bonus


# =====================================================================
# 5. AFTER COMBAT ATTACK
# =====================================================================
def hy_on_attack_after(eng: Any, side: int, attacker: MonsterUnit, defender: Optional[MonsterUnit]) -> None:
    if eng.done or attacker is None:
        return
    opp_side = 1 - side

    # Allied Hybrid passive hooks (#1344 P2, #1422 P1)
    if _is_hybrid(attacker) and defender is not None:
        if getattr(attacker, "_tr_hy_pre_weakened", False):
            for h in list(_living_hybrids(eng, side)):
                if h.deff > 0 and not h.is_silenced() and any(pa.get("kind") == "tr_hy_1344_p2" for pa in h.passives):
                    if _m._once_turn(h, "tr_hy_1344_p2", eng.turn):
                        _draw_or_burn_leader(eng, side, 3, h)
        if getattr(attacker, "_tr_hy_pre_pb", False) and defender.deff > 0 and not defender.is_barrier:
            for h in list(_living_hybrids(eng, side)):
                if h.deff > 0 and not h.is_silenced() and any(pa.get("kind") == "tr_hy_1422_p1" for pa in h.passives):
                    if _m._once_turn(h, "tr_hy_1422_p1", eng.turn):
                        _apply_anti_heal(defender, 2)
                        _reduce_current_def(defender, 2)

    if attacker.is_silenced():
        return

    for pa in attacker.passives:
        k = str(pa.get("kind", ""))
        if k == "tr_hy_518_p1" and defender is not None:
            if getattr(attacker, "_tr_hy_pre_def_ge18", False):
                if defender.deff > 0:
                    if _apply_weaken(defender, 2):
                        _notify_hy_debuff_applied(eng, side, defender)
                    _strip_one_buff(defender)
            else:
                if defender.deff > 0 and _apply_burn(defender, 3, 2):
                    _notify_hy_debuff_applied(eng, side, defender)
                if _living_hybrids(eng, side, exclude=attacker) and _m._once_turn(attacker, "tr_hy_518_ldr", eng.turn):
                    eng._damage_commander(opp_side, 2, source_side=side)
        elif k == "tr_hy_1407_p1" and defender is not None and defender.deff > 0:
            if _apply_bleed(defender, 2, 2):
                _notify_hy_debuff_applied(eng, side, defender)
        elif k == "tr_hy_1407_p2":
            if attacker.deff > 0 and _m._once_turn(attacker, "tr_hy_1407_p2", eng.turn):
                gained = int(getattr(attacker, "_tr_hy_1407_gained", 0))
                add = min(2, max(0, 6 - gained))
                if add > 0:
                    attacker.atk += add
                    attacker.max_def += add
                    attacker.deff += add
                    attacker._tr_hy_1407_gained = gained + add
                if (not getattr(attacker, "_tr_hy_1407_stealth_used", False)
                        and _living_hybrids(eng, side, exclude=attacker)
                        and not attacker.stealth and attacker.stealth_turns <= 0):
                    attacker.stealth_turns = 1
                    attacker._tr_hy_1407_stealth_used = True
        elif k == "tr_hy_488_p1" and defender is not None:
            has_unlocked_active = (len(defender.actives) > 0 and defender.skill_locked_turns <= 0)
            if has_unlocked_active or _eff_atk(defender) >= 10:
                if defender.deff > 0:
                    _apply_skill_lock(defender, 1)
                if _m._once_turn(attacker, "tr_hy_488_p1_ldr", eng.turn):
                    eng._damage_commander(opp_side, 2, source_side=side)
            else:
                if defender.deff > 0 and _apply_burn(defender, 3, 2):
                    _notify_hy_debuff_applied(eng, side, defender)
                attacker.temp_atk_buff += 2
        elif k == "tr_hy_1007_p1":
            form = getattr(attacker, "_tr_hy_1007_form", "full")
            if form == "full":
                if defender is not None and defender.deff > 0:
                    _apply_root(defender, 1)
            else:
                if attacker.deff > 0 and _m._once_turn(attacker, "tr_hy_1007_heal", eng.turn):
                    _restore_missing_def(attacker, 3)
        elif k == "tr_hy_891_p1":
            if getattr(attacker, "_tr_hy_891_p1_freeze_armed", False):
                attacker._tr_hy_891_p1_freeze_armed = False
                if defender is not None and defender.deff > 0:
                    _apply_freeze(defender, 1)
        elif k == "tr_hy_891_p2":
            # Pre-frozen check ONLY (not Freeze applied by P1 in this same attack!)
            if attacker.deff > 0 and getattr(attacker, "_tr_hy_pre_frozen", False) and _m._once_turn(attacker, "tr_hy_891_p2", eng.turn):
                _restore_missing_def(attacker, 4)
                _grant_temp_atk_next(attacker, 2)
        elif k == "tr_hy_1172_p1":
            if not getattr(attacker, "_tr_hy_1172_stripped", False) and _m._once_turn(attacker, "tr_hy_1172_blind", eng.turn):
                if defender is not None and defender.deff > 0:
                    _apply_blind(defender, 1)
                eng._heal_commander_with_hooks(side, 3)
        elif k == "tr_hy_1242_p2" and defender is not None:
            if _m._once_turn(attacker, "tr_hy_1242_p2", eng.turn):
                if eng.players[side].hp <= eng.players[opp_side].hp:
                    eng._heal_commander_with_hooks(side, 4)
                else:
                    eng._damage_commander(opp_side, 3, source_side=side)
        elif k == "tr_hy_1342_p2":
            if defender is None or defender.deff <= 0:
                if _m._once_turn(attacker, "tr_hy_1342_p2", eng.turn):
                    _draw_or_burn_leader(eng, side, 2, attacker)
        elif k == "tr_hy_1120_p1" and defender is not None and defender.deff > 0:
            if _apply_poison(defender, 3, 2):
                _notify_hy_debuff_applied(eng, side, defender)
        elif k == "tr_hy_1136_p2":
            if attacker.deff > 0 and defender is not None and defender.deff <= 0 and _m._once_turn(attacker, "tr_hy_1136_p2", eng.turn):
                gained = int(getattr(attacker, "_tr_hy_1136_gained", 0))
                add = min(3, max(0, 6 - gained))
                if add > 0:
                    attacker.atk += add
                    attacker.max_def += add
                    attacker.deff += add
                    attacker._tr_hy_1136_gained = gained + add
                rem = _strongest_non_barrier(_m._living(eng, opp_side))
                if rem is not None and _apply_weaken(rem, 3):
                    _notify_hy_debuff_applied(eng, side, rem)
        elif k == "tr_hy_1413_p1":
            if getattr(attacker, "_tr_hy_1413_form", "") == "cleave" and defender is not None and defender.deff > 0:
                if _apply_bleed(defender, 2, 2):
                    _notify_hy_debuff_applied(eng, side, defender)
        elif k == "tr_hy_1413_p2" and attacker.deff > 0 and defender is not None:
            cond = getattr(attacker, "_tr_hy_pre_wounded", False) or getattr(attacker, "_tr_hy_pre_pb", False)
            if not cond and getattr(attacker, "_tr_hy_1413_form", "") == "cleave":
                for adj in _m._adj_units(eng, opp_side, defender.slot):
                    if adj.deff < adj.max_def or adj.poison > 0 or adj.bleed > 0:
                        cond = True
                        break
            if cond and _m._once_turn(attacker, "tr_hy_1413_p2", eng.turn):
                _restore_missing_def(attacker, 4)
                attacker._tr_hy_temp_dr = max(int(getattr(attacker, "_tr_hy_temp_dr", 0)), 2)
        elif k == "tr_hy_932_p1":
            if getattr(attacker, "_tr_hy_932_freeze_armed", False):
                attacker._tr_hy_932_freeze_armed = False
                if defender is not None and defender.deff > 0:
                    _apply_freeze(defender, 1)
        elif k == "tr_hy_662_p2":
            if attacker.deff > 0 and defender is not None and defender.deff <= 0 and _m._once_turn(attacker, "tr_hy_662_p2", eng.turn):
                attacker.stealth_turns = max(attacker.stealth_turns, 1)
                eng._draw_card(side, check_deckout=False)
                eng._damage_commander(opp_side, 4, source_side=side)
        elif k == "tr_hy_964_p1":
            if getattr(attacker, "_tr_hy_964_sweep_armed", False):
                attacker._tr_hy_964_sweep_armed = False
                if defender is not None and defender.deff > 0:
                    _apply_freeze(defender, 1)


def hy_on_hit_leader(eng: Any, side: int, attacker: Optional[MonsterUnit]) -> None:
    if eng.done or attacker is None or attacker.deff <= 0 or attacker.is_silenced():
        return
    if any(pa.get("kind") == "tr_hy_1342_p2" for pa in attacker.passives):
        if _m._once_turn(attacker, "tr_hy_1342_p2", eng.turn):
            _draw_or_burn_leader(eng, side, 2, attacker)


# =====================================================================
# 6. COMBAT DR, ON DEFENDED, EVASION & ON EVADE
# =====================================================================
def hy_get_combat_dmg_reduce(eng: Any, def_side: int, defender: MonsterUnit) -> int:
    if defender is None or defender.deff <= 0:
        return 0
    red = int(getattr(defender, "_tr_hy_temp_dr", 0))
    if not defender.is_silenced():
        for pa in defender.passives:
            k = str(pa.get("kind", ""))
            if k in ("tr_hy_1041_p1", "tr_hy_955_p1"):
                red += 2
            elif k == "tr_hy_1007_p1" and defender.deff < defender.max_def:
                red += 2
            elif k == "tr_hy_932_p1" and _is_lone_hybrid(eng, def_side, defender):
                red += 2
    # #1257 P1 non-stacking adjacent Hybrid DR 2 aura
    if _is_hybrid(defender):
        for adj in _m._adj_units(eng, def_side, defender.slot):
            if adj.deff > 0 and not adj.is_silenced() and any(pa.get("kind") == "tr_hy_1257_p1" for pa in adj.passives):
                red += 2
                break
    return red


def hy_on_combat_defended(eng: Any, def_side: int, defender: MonsterUnit, atk_side: int, attacker: MonsterUnit, actual_dealt: int) -> None:
    if eng.done or defender is None:
        return

    # #1310 P1: enemy attacked an adjacent allied Hybrid
    if _is_hybrid(defender) and attacker is not None and attacker.deff > 0:
        for adj in _m._adj_units(eng, def_side, defender.slot):
            if adj.deff > 0 and not adj.is_silenced() and any(pa.get("kind") == "tr_hy_1310_p1" for pa in adj.passives):
                if _m._once_turn(adj, "tr_hy_1310_p1", eng.turn):
                    if _apply_weaken(attacker, 2):
                        _notify_hy_debuff_applied(eng, def_side, attacker)
                    _grant_evade_1(adj)

    if defender.deff <= 0 or defender.is_silenced():
        return

    atk_eff = _eff_atk(attacker)
    for pa in defender.passives:
        k = str(pa.get("kind", ""))
        if k == "tr_hy_493_p1" and _m._once_turn(defender, "tr_hy_493_p1", eng.turn):
            gained = int(getattr(defender, "_tr_hy_493_gained", 0))
            add = min(2, max(0, 6 - gained))
            if add > 0:
                defender.atk += add
                defender.max_def += add
                defender.deff += add
                defender._tr_hy_493_gained = gained + add
            if attacker is not None and attacker.deff > 0:
                was_burning = (attacker.burn > 0)
                if _apply_burn(attacker, 2, 2):
                    _notify_hy_debuff_applied(eng, def_side, attacker)
                if was_burning and attacker.deff > 0:
                    eng._damage_unit(atk_side, attacker, 2, source_side=def_side, killer_unit=defender)
        elif k == "tr_hy_711_p1" and _m._once_turn(defender, "tr_hy_711_p1", eng.turn):
            if atk_eff >= 12:
                defender._tr_hy_temp_dr = max(int(getattr(defender, "_tr_hy_temp_dr", 0)), 2)
                if attacker is not None and attacker.deff > 0:
                    _apply_root(attacker, 1)
            else:
                if attacker is not None and attacker.deff > 0 and _apply_poison(attacker, 3, 2):
                    _notify_hy_debuff_applied(eng, def_side, attacker)
                _restore_missing_def(defender, 3)
        elif k == "tr_hy_891_p2" and _m._once_turn(defender, "tr_hy_891_p2", eng.turn):
            _restore_missing_def(defender, 4)
            _grant_temp_atk_next(defender, 2)
        elif k == "tr_hy_1360_p2" and _m._once_turn(defender, "tr_hy_1360_p2", eng.turn):
            others = _living_hybrids(eng, def_side, exclude=defender)
            if others:
                st = _m._strongest(others)
                if st is not None:
                    _grant_temp_atk_next(st, 3)
            if attacker is not None and attacker.deff > 0:
                eng._damage_unit(atk_side, attacker, 3, source_side=def_side, killer_unit=defender)
        elif k == "tr_hy_1257_p2" and _m._once_turn(defender, "tr_hy_1257_p2", eng.turn):
            if attacker is not None and attacker.deff > 0:
                _apply_blind(attacker, 1)
            if defender.deff < defender.max_def:
                _restore_missing_def(defender, 4)
                others = _living_hybrids(eng, def_side, exclude=defender)
                if others:
                    st = _m._strongest(others)
                    if st is not None:
                        _grant_temp_atk_next(st, 2)
        elif k == "tr_hy_760_p1" and actual_dealt > 0 and attacker is not None and attacker.deff > 0:
            # At most 1/turn per attacker
            key = f"tr_hy_760_p1_{id(attacker)}"
            if _m._once_turn(defender, key, eng.turn):
                if _apply_poison(attacker, 3, 2):
                    _notify_hy_debuff_applied(eng, def_side, attacker)
        elif k == "tr_hy_960_p1" and _m._once_turn(defender, "tr_hy_960_p1", eng.turn):
            if attacker is not None and attacker.deff > 0 and attacker.frozen <= 0:
                _apply_freeze(attacker, 1)
            others = _living_hybrids(eng, def_side, exclude=defender)
            if others:
                st = _m._strongest(others)
                if st is not None:
                    gained = int(getattr(st, "_tr_hy_960_def_gained", 0))
                    add = min(3, max(0, 6 - gained))
                    if add > 0:
                        st.max_def += add
                        st.deff += add
                        st._tr_hy_960_def_gained = gained + add
        elif k == "tr_hy_1041_p1" and _m._once_turn(defender, "tr_hy_1041_p1", eng.turn):
            if attacker is not None and attacker.deff > 0:
                eng._damage_unit(atk_side, attacker, 4, source_side=def_side, killer_unit=defender)
                if attacker.deff > 0:
                    _apply_root(attacker, 1)
        elif k == "tr_hy_955_p1" and _m._once_turn(defender, "tr_hy_955_p1", eng.turn):
            if atk_eff >= 15:
                if attacker is not None and attacker.deff > 0:
                    _apply_freeze(attacker, 1)
                    if _apply_weaken(attacker, 4):
                        _notify_hy_debuff_applied(eng, def_side, attacker)
            else:
                if attacker is not None and attacker.deff > 0:
                    eng._damage_unit(atk_side, attacker, 5, source_side=def_side, killer_unit=defender)
                _restore_missing_def(defender, 5)


def hy_get_evasion_bonus(u: MonsterUnit) -> int:
    if u is None or u.deff <= 0 or u.is_barrier:
        return 0
    if int(getattr(u, "_tr_hy_evade_charges", 0)) > 0:
        return 100
    return 0


def hy_on_evade(eng: Any, def_side: int, evader: MonsterUnit, atk_side: int, attacker: Optional[MonsterUnit]) -> None:
    if eng.done or evader is None or evader.deff <= 0:
        return
    if int(getattr(evader, "_tr_hy_evade_charges", 0)) > 0:
        evader._tr_hy_evade_charges = 0
    if evader.is_silenced():
        return
    for pa in evader.passives:
        k = str(pa.get("kind", ""))
        if k == "tr_hy_1277_p1" and _m._once_turn(evader, "tr_hy_1277_p1", eng.turn):
            others = _living_hybrids(eng, def_side, exclude=evader)
            if others:
                tgt = _m._strongest(others)
                if tgt is not None:
                    gained = int(getattr(tgt, "_tr_hy_1277_gained", 0))
                    add = min(2, max(0, 6 - gained))
                    if add > 0:
                        tgt.atk += add
                        tgt.max_def += add
                        tgt.deff += add
                        tgt._tr_hy_1277_gained = gained + add
        elif k == "tr_hy_1344_p1" and _m._once_turn(evader, "tr_hy_1344_p1", eng.turn):
            if attacker is not None and attacker.deff > 0:
                eng._damage_unit(atk_side, attacker, 3, source_side=def_side, killer_unit=evader)
                if attacker.deff > 0 and _apply_weaken(attacker, 2):
                    _notify_hy_debuff_applied(eng, def_side, attacker)
        elif k == "tr_hy_1360_p2" and _m._once_turn(evader, "tr_hy_1360_p2", eng.turn):
            others = _living_hybrids(eng, def_side, exclude=evader)
            if others:
                st = _m._strongest(others)
                if st is not None:
                    _grant_temp_atk_next(st, 3)
            if attacker is not None and attacker.deff > 0:
                eng._damage_unit(atk_side, attacker, 3, source_side=def_side, killer_unit=evader)


# =====================================================================
# 7. ACTIVE SKILLS (33 UNIQUE tr_hy_*_a* OPS)
# =====================================================================
def hy_execute_active(eng: Any, side: int, u: MonsterUnit, op: Dict[str, Any], target_slot: int = -1) -> bool:
    k = str(op.get("kind", ""))
    if not k.startswith("tr_hy_"):
        return False
    opp_side = 1 - side
    p = eng.players[side]
    enemies = _m._living(eng, opp_side)
    allies = _m._living(eng, side)
    hybs = _living_hybrids(eng, side)
    other_hybs = _living_hybrids(eng, side, exclude=u)
    hy_skills = int(getattr(p, "_tr_hy_skills_turn", 0))

    if k == "tr_hy_602_a1":
        _restore_missing_def(u, 4)
        if len(enemies) > len(allies):
            eng._draw_card(side, check_deckout=False)
            wk = _m._weakest(other_hybs)
            if wk is not None:
                gained = int(getattr(wk, "_tr_hy_602_def_gained", 0))
                add = min(2, max(0, 6 - gained))
                if add > 0:
                    wk.max_def += add
                    wk.deff += add
                    wk._tr_hy_602_def_gained = gained + add
        else:
            st = _m._strongest(enemies)
            if st is not None:
                eng._damage_unit(opp_side, st, 4, source_side=side, killer_unit=u)
                if st.deff > 0 and _apply_weaken(st, 2):
                    _notify_hy_debuff_applied(eng, side, st)
        return True

    if k == "tr_hy_778_a1":
        wk = _m._weakest(enemies)
        if wk is not None:
            eng._damage_unit(opp_side, wk, 3, source_side=side, killer_unit=u)
        st_h = _m._strongest(other_hybs)
        if st_h is not None:
            st_h.temp_atk_buff += 2
            _m._apply_temp_def(st_h, 2)
        return True

    if k == "tr_hy_1277_a1":
        st = _m._strongest(enemies)
        if st is not None:
            eng._damage_unit(opp_side, st, 4, source_side=side, killer_unit=u)
            if st.deff > 0 and _apply_weaken(st, 2):
                _notify_hy_debuff_applied(eng, side, st)
        if len(_m._living(eng, side)) > len(_m._living(eng, opp_side)):
            _grant_evade_1(u)
        return True

    if k == "tr_hy_488_a1":
        for t in _top_n_strongest(enemies, 2):
            if t.deff > 0:
                eng._damage_unit(opp_side, t, 4, source_side=side, killer_unit=u)
                if t.deff > 0 and _has_positive_buff(t):
                    _strip_one_buff(t)
        return True

    if k == "tr_hy_1022_a1":
        was_stealth = (u.stealth or u.stealth_turns > 0)
        st = _strongest_non_barrier(enemies)
        if st is not None:
            _apply_root(st, 1)
            if _apply_weaken(st, 2):
                _notify_hy_debuff_applied(eng, side, st)
            if was_stealth and st.deff > 0:
                eng._damage_unit(opp_side, st, 4, source_side=side, killer_unit=u)
        return True

    if k == "tr_hy_1310_a1":
        st = _m._strongest(enemies)
        if st is not None:
            eng._damage_unit(opp_side, st, 4, source_side=side, killer_unit=u)
            if st.deff > 0:
                _strip_one_buff(st)
                if len(_m._living(eng, side)) > len(_m._living(eng, opp_side)):
                    _apply_disarm(st, 1)
        return True

    if k == "tr_hy_1344_a1":
        weakened_e = [e for e in enemies if e.weakened > 0]
        tgt = _m._strongest(weakened_e) if weakened_e else _m._strongest(enemies)
        if tgt is not None:
            pre_wk = (tgt.weakened > 0)
            dmg = 7 if pre_wk else 4
            eng._damage_unit(opp_side, tgt, dmg, source_side=side, killer_unit=u)
            if pre_wk:
                if tgt.deff > 0:
                    _strip_one_buff(tgt)
                _grant_evade_1(u)
        return True

    if k == "tr_hy_496_a1":
        st = _m._strongest(enemies)
        if st is not None:
            eng._damage_unit(opp_side, st, 5, source_side=side, killer_unit=u)
            if st.deff > 0:
                if _apply_burn(st, 3, 2):
                    _notify_hy_debuff_applied(eng, side, st)
                if other_hybs:
                    _strip_one_buff(st)
        return True

    if k == "tr_hy_496_a2":
        snap = [(e, (e.burn > 0 or e.weakened > 0)) for e in enemies]
        for e, boosted in snap:
            if e.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, e, 6 if boosted else 4, source_side=side, killer_unit=u, is_aoe=True)
        if hy_skills >= 2:
            st = _m._strongest(_m._living(eng, opp_side))
            if st is not None:
                _apply_skill_lock(st, 1)
        return True

    if k == "tr_hy_984_a1":
        wounded = (u.deff < u.max_def)
        u.taunt = True
        u._tr_hy_temp_taunt = True
        u._tr_hy_temp_dr = max(int(getattr(u, "_tr_hy_temp_dr", 0)), 3)
        if wounded:
            _restore_missing_def(u, 5)
        return True

    if k == "tr_hy_984_a2":
        for t in _top_n_strongest(enemies, 2):
            if t.deff > 0:
                eng._damage_unit(opp_side, t, 5, source_side=side, killer_unit=u)
                if t.deff > 0:
                    _apply_root(t, 1)
        if len(other_hybs) >= 2:
            wk = _m._weakest(other_hybs)
            if wk is not None:
                wk._tr_hy_temp_dr = max(int(getattr(wk, "_tr_hy_temp_dr", 0)), 2)
        return True

    if k == "tr_hy_1242_a1":
        has_full_other = any(h.deff >= h.max_def for h in other_hybs)
        st = _m._strongest(enemies)
        if st is not None:
            eng._damage_unit(opp_side, st, 6, source_side=side, killer_unit=u)
            if has_full_other and st.deff > 0:
                _apply_blind(st, 1)
        if has_full_other:
            _restore_missing_def(u, 3)
        return True

    if k == "tr_hy_1342_a1":
        st = _m._strongest(enemies)
        if st is not None:
            eng._damage_unit(opp_side, st, 4, source_side=side, killer_unit=u)
        u._tr_temp_pierce = True
        return True

    if k == "tr_hy_1360_a1":
        _restore_missing_def(u, 5)
        _grant_evade_1(u)
        if len(other_hybs) >= 2:
            wk = _m._weakest(other_hybs)
            if wk is not None:
                _grant_evade_1(wk)
        return True

    if k == "tr_hy_1389_a1":
        st = _m._strongest(enemies)
        if st is not None:
            pre_cond = (st.deff < st.max_def or st.bleed > 0 or st.poison > 0)
            eng._damage_unit(opp_side, st, 10 if pre_cond else 6, source_side=side, killer_unit=u)
            if st.deff <= 0:
                _restore_missing_def(u, 4)
                gained = int(getattr(u, "_tr_hy_1389_atk_gained", 0))
                add = min(3, max(0, 6 - gained))
                if add > 0:
                    u.atk += add
                    u._tr_hy_1389_atk_gained = gained + add
        return True

    if k == "tr_hy_1422_a1":
        non_b = [e for e in enemies if not e.is_barrier]
        targets = _top_n_strongest(non_b, 2)
        snap = [(t, (t.bleed > 0 or t.poison > 0)) for t in targets]
        for t, pre_pb in snap:
            if t.deff > 0:
                if _apply_bleed(t, 3, 2):
                    _notify_hy_debuff_applied(eng, side, t)
                eng._damage_unit(opp_side, t, 3, source_side=side, killer_unit=u)
                if pre_pb and t.deff > 0 and _apply_weaken(t, 2):
                    _notify_hy_debuff_applied(eng, side, t)
        return True

    if k == "tr_hy_836_a1":
        st = _m._strongest(enemies)
        if st is not None:
            pre_deb = _has_any_debuff(st)
            eng._damage_unit(opp_side, st, 6, source_side=side, killer_unit=u)
            if st.deff > 0:
                _strip_one_buff(st)
            if pre_deb:
                others_e = [e for e in _m._living(eng, opp_side) if e is not st]
                wk_o = _m._weakest(others_e)
                if wk_o is not None:
                    eng._damage_unit(opp_side, wk_o, 3, source_side=side, killer_unit=u)
        return True

    if k == "tr_hy_836_a2":
        for t in _top_n_strongest(enemies, 2):
            if t.deff > 0:
                eng._damage_unit(opp_side, t, 5, source_side=side, killer_unit=u)
        if hy_skills >= 2:
            st_h = _m._strongest(other_hybs)
            if st_h is not None:
                _grant_evade_1(st_h)
                st_h.temp_atk_buff += 3
        return True

    if k == "tr_hy_1120_a1":
        st = _strongest_non_barrier(enemies)
        if st is not None:
            if _apply_poison(st, 3, 2):
                _notify_hy_debuff_applied(eng, side, st)
            if _apply_weaken(st, 2):
                _notify_hy_debuff_applied(eng, side, st)
        if (u.deff < u.max_def
                and not getattr(u, "_tr_hy_1120_stealth_used", False)
                and not u.stealth and u.stealth_turns <= 0):
            u.stealth_turns = 1
            u._tr_hy_1120_stealth_used = True
        return True

    if k == "tr_hy_1134_a1":
        # Strict order: 1) check non-barrier enemies + wounded -> 2) Taunt+DR3 -> 3) Current DEF -2 -> 4) restore -> 5) Poison
        non_b_enemies = [e for e in enemies if not e.is_barrier]
        branch_drain = (len(non_b_enemies) >= 2 or u.deff < u.max_def)
        u.taunt = True
        u._tr_hy_temp_taunt = True
        u._tr_hy_temp_dr = max(int(getattr(u, "_tr_hy_temp_dr", 0)), 3)
        if branch_drain:
            for t in _top_n_strongest(enemies, 2):
                _reduce_current_def(t, 2)
            _restore_missing_def(u, 5)
            st_nb = _strongest_non_barrier(_m._living(eng, opp_side))
            if st_nb is not None and _apply_poison(st_nb, 3, 2):
                _notify_hy_debuff_applied(eng, side, st_nb)
        else:
            st = _m._strongest(enemies)
            if st is not None:
                eng._damage_unit(opp_side, st, 7, source_side=side, killer_unit=u)
                if st.deff > 0:
                    _apply_anti_heal(st, 2)
        return True

    if k == "tr_hy_645_a1":
        st = _m._strongest(enemies)
        if st is not None:
            eng._damage_unit(opp_side, st, 6, source_side=side, killer_unit=u)
            if st.deff > 0:
                _strip_one_buff(st)
                if len(p.hand) >= 5:
                    _apply_skill_lock(st, 1)
        return True

    if k == "tr_hy_645_a2":
        valid_bounce = [
            e for e in enemies
            if not e.is_barrier and e.tier <= 4 and not getattr(e, "unshakeable", False)
            and not any(pa.get("kind") in ("unshakeable", "bounce_immune") for pa in e.passives)
        ]
        if valid_bounce:
            wk = _m._weakest(valid_bounce)
            if wk is not None:
                opp_p = eng.players[opp_side]
                if 0 <= wk.slot < BOARD_SLOTS and opp_p.board[wk.slot] is wk:
                    opp_p.board[wk.slot] = None
                if wk.card_id > 0 and not wk.is_token and len(opp_p.hand) < 10:
                    opp_p.add_to_hand(wk.card_id, drawn_turn=eng.turn)
        else:
            for t in _top_n_strongest(enemies, 2):
                if t.deff > 0:
                    eng._damage_unit(opp_side, t, 6, source_side=side, killer_unit=u)
                    if t.deff > 0 and _apply_weaken(t, 2):
                        _notify_hy_debuff_applied(eng, side, t)
        return True

    if k == "tr_hy_760_a1":
        non_b = [e for e in enemies if not e.is_barrier]
        for t in _top_n_strongest(non_b, 2):
            _apply_root(t, 1)
            if _apply_poison(t, 3, 2):
                _notify_hy_debuff_applied(eng, side, t)
        wounded_h = [h for h in hybs if h.deff < h.max_def]
        if wounded_h:
            wk = _m._weakest(wounded_h)
            if wk is not None:
                _restore_missing_def(wk, 4)
        return True

    if k == "tr_hy_760_a2":
        u._tr_hy_temp_dr = max(int(getattr(u, "_tr_hy_temp_dr", 0)), 3)
        snap = [(e, (e.poison > 0 or e.rooted > 0)) for e in enemies]
        for e, boosted in snap:
            if e.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, e, 7 if boosted else 4, source_side=side, killer_unit=u, is_aoe=True)
        return True

    if k == "tr_hy_960_a1":
        _restore_missing_def(u, 6)
        u._tr_hy_temp_dr = max(int(getattr(u, "_tr_hy_temp_dr", 0)), 3)
        frozen_e = [e for e in enemies if e.frozen > 0]
        if frozen_e:
            for e in frozen_e:
                if e.deff > 0 and not eng.done:
                    eng._damage_unit(opp_side, e, 6, source_side=side, killer_unit=u)
            eng._draw_card(side, check_deckout=False)
        return True

    if k == "tr_hy_1041_a1":
        u.taunt = True
        u._tr_hy_temp_taunt = True
        for h in other_hybs:
            _grant_temp_def_next(h, 3)
        deb_h = [h for h in hybs if _has_any_debuff(h)]
        if deb_h:
            wk = _m._weakest(deb_h)
            if wk is not None:
                _cleanse_one_debuff(wk)
        return True

    if k == "tr_hy_1041_a2":
        snap = [(e, (e.is_barrier or e.taunt or e.rooted > 0)) for e in enemies]
        for e, boosted in snap:
            if e.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, e, 8 if boosted else 5, source_side=side, killer_unit=u, is_aoe=True)
        return True

    if k == "tr_hy_662_a1":
        st = _m._strongest(enemies)
        if st is not None:
            eng._damage_unit(opp_side, st, 7, source_side=side, killer_unit=u)
            if st.deff > 0:
                _reduce_current_def(st, 3)
        return True

    if k == "tr_hy_662_a2":
        qual = [e for e in enemies if e.deff < e.max_def or _has_any_debuff(e)]
        if len(qual) >= 2:
            for t in _top_n_strongest(enemies, 2):
                if t.deff > 0:
                    eng._damage_unit(opp_side, t, 8, source_side=side, killer_unit=u)
                    if t.deff > 0:
                        _strip_one_buff(t)
        else:
            st = _m._strongest(enemies)
            if st is not None:
                eng._damage_unit(opp_side, st, 6, source_side=side, killer_unit=u)
        return True

    if k == "tr_hy_709_a1":
        if len(allies) > len(enemies) or len(hybs) >= 3:
            for h in hybs:
                h.temp_atk_buff += 3
                h._tr_temp_pierce = True
            for t in _top_n_strongest(enemies, 2):
                if t.deff > 0:
                    eng._damage_unit(opp_side, t, 6, source_side=side, killer_unit=u)
        else:
            _restore_missing_def(u, 10)
            u.temp_cleave_1t = True
            u._tr_hy_temp_dr = max(int(getattr(u, "_tr_hy_temp_dr", 0)), 3)
            non_b = [e for e in enemies if not e.is_barrier]
            for t in _top_n_strongest(non_b, 2):
                if _apply_poison(t, 4, 2):
                    _notify_hy_debuff_applied(eng, side, t)
                _apply_root(t, 1)
        return True

    if k == "tr_hy_833_a1":
        st = _m._strongest(enemies)
        if st is not None:
            eng._damage_unit(opp_side, st, 6, source_side=side, killer_unit=u)
            if st.deff > 0:
                _apply_skill_lock(st, 1)
        if len(other_hybs) >= 2:
            for h in other_hybs:
                h.temp_atk_buff += 2
            eng._draw_card(side, check_deckout=False)
        return True

    if k == "tr_hy_964_a1":
        pre_has_frozen = any(e.frozen > 0 for e in enemies)
        for t in _top_n_strongest(enemies, 2):
            if t.deff > 0:
                eng._damage_unit(opp_side, t, 7, source_side=side, killer_unit=u)
                if t.deff > 0 and _apply_weaken(t, 3):
                    _notify_hy_debuff_applied(eng, side, t)
        if pre_has_frozen:
            non_frz = [e for e in _m._living(eng, opp_side) if not e.is_barrier and e.frozen <= 0 and not e.status_immune and e.status_immune_turns <= 0]
            tgt_f = _m._strongest(non_frz)
            if tgt_f is not None and _apply_freeze(tgt_f, 1):
                u.temp_atk_buff += 4
        return True

    if k == "tr_hy_964_a2":
        skills_before = int(getattr(u, "_tr_hy_skills_before_cast", max(0, hy_skills - 1)))
        snap = [(e, _has_any_debuff(e)) for e in enemies]
        for e, boosted in snap:
            if e.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, e, 9 if boosted else 6, source_side=side, killer_unit=u, is_aoe=True)
        if skills_before >= 1 or len(_living_hybrids(eng, side)) >= 3:
            for h in _living_hybrids(eng, side):
                h.temp_atk_buff += 3
                _grant_evade_1(h)
        else:
            _restore_missing_def(u, 8)
            if not u.attacked_this_turn and not u.double_strike and not u.double_strike_temp:
                u.double_strike_temp = True
        return True

    return False
