# -*- coding: utf-8 -*-
"""
Dedicated Tribe-Path Celestials Mechanics (`tr_ce_*` — 43 cards, 90 unique ops) for Arena_Lab_V2.
Mirrored 1-to-1 by Unity `TribeMechanicsEngine.Celestials.cs`.
"""
from __future__ import annotations
from typing import Any, Dict, List, Optional
from .card_model import BOARD_SLOTS, MonsterUnit
from . import mon_mechanics as _m

TRIBE_CELESTIALS = 0


def _is_celestial(u: Optional[MonsterUnit]) -> bool:
    return bool(u is not None and u.deff > 0 and u.tribe == TRIBE_CELESTIALS)


def _living_celestials(eng: Any, side: int, exclude: Optional[MonsterUnit] = None) -> List[MonsterUnit]:
    return [u for u in _m._living(eng, side) if u.tribe == TRIBE_CELESTIALS and u is not exclude]


def _is_full_def(u: Optional[MonsterUnit]) -> bool:
    return bool(u is not None and u.deff > 0 and u.deff >= u.max_def)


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
        u.stealth_turns > 0 or u.temp_atk_buff > 0 or u.temp_def_buff > 0
        or u.status_immune_turns > 0 or u.double_strike or u.undying_turns > 0
        or int(getattr(u, "_mon_temp_ev", 0)) > 0
    )


def _apply_weaken(u: Optional[MonsterUnit], amt: int) -> None:
    if u is None or u.deff <= 0 or u.is_barrier or u.status_immune or u.status_immune_turns > 0:
        return
    u.weakened = max(u.weakened, amt)


def _apply_root(u: Optional[MonsterUnit], dur: int) -> None:
    if u is None or u.deff <= 0 or u.is_barrier or u.status_immune or u.status_immune_turns > 0:
        return
    u.rooted = max(u.rooted, dur)


def _apply_disarm(u: Optional[MonsterUnit], dur: int) -> None:
    if u is None or u.deff <= 0 or u.is_barrier or u.status_immune or u.status_immune_turns > 0:
        return
    u.disarm_turns = max(u.disarm_turns, dur)


def _apply_skill_lock(u: Optional[MonsterUnit], dur: int) -> None:
    if u is None or u.deff <= 0 or u.is_barrier or u.status_immune or u.status_immune_turns > 0:
        return
    u.skill_locked_turns = max(u.skill_locked_turns, dur)


def _apply_blind(u: Optional[MonsterUnit], dur: int) -> None:
    if u is None or u.deff <= 0 or u.is_barrier or u.status_immune or u.status_immune_turns > 0:
        return
    u.blind_turns = max(u.blind_turns, dur)


def _apply_freeze(u: Optional[MonsterUnit], dur: int) -> None:
    if u is None or u.deff <= 0 or u.is_barrier or u.status_immune or u.status_immune_turns > 0:
        return
    u.frozen = max(u.frozen, dur)


def _apply_anti_heal(u: Optional[MonsterUnit], dur: int) -> None:
    if u is None or u.deff <= 0 or u.is_barrier or u.status_immune or u.status_immune_turns > 0:
        return
    u.anti_heal_turns = max(u.anti_heal_turns, dur)


def _grant_temp_def_next(u: Optional[MonsterUnit], amt: int) -> None:
    """Grant temp DEF lasting until start of owner's next turn."""
    if u is None or u.deff <= 0 or amt <= 0:
        return
    u.max_def += amt
    u.deff += amt
    u._tr_ce_temp_def_next = int(getattr(u, "_tr_ce_temp_def_next", 0)) + amt


def _cel_notify_strip(eng: Any, side: int) -> None:
    """Unified Cosmic Verdict hook for #828 P2 and #1230 P1 on actual Strip Buff by an ally Celestial."""
    opp = 1 - side
    for ally in list(_m._living(eng, side)):
        if eng.done or ally.deff <= 0 or ally.is_silenced():
            continue
        for pa in ally.passives:
            k = pa.get("kind")
            if k == "tr_ce_828_verdict_overload_spark":
                if _m._once_turn(ally, "tr_ce_828_p2", eng.turn):
                    st = _m._strongest(_m._living(eng, opp))
                    if st is not None:
                        eng._damage_unit(opp, st, 4, source_side=side)
                    ally.temp_atk_buff += 3
            elif k == "tr_ce_1230_celestial_court_verdict":
                if _m._once_turn(ally, "tr_ce_1230_p1", eng.turn):
                    st = _m._strongest(_m._living(eng, opp))
                    if st is not None:
                        _m._apply_vulnerable(eng, opp, st, 2)
                    if not eng.done:
                        eng._damage_commander(opp, 3, source_side=side)


def _cel_strip_one_buff(eng: Any, side: int, target: Optional[MonsterUnit]) -> bool:
    if target is None or target.deff <= 0:
        return False
    ok = _m._strip_one_positive_buff(target)
    if ok:
        _cel_notify_strip(eng, side)
    return ok


def _cel_notify_ascension(eng: Any, side: int, kind: str, target_u: Optional[MonsterUnit] = None, amt: int = 0) -> None:
    """Unified Ascension hook for #1221 P1, #638 P2, and #758 P2."""
    opp = 1 - side
    for ally in list(_m._living(eng, side)):
        if eng.done or ally.deff <= 0 or ally.is_silenced():
            continue
        for pa in ally.passives:
            k = pa.get("kind")
            if k == "tr_ce_1221_ascension_beacon_smite":
                if _m._once_turn(ally, "tr_ce_1221_p1", eng.turn):
                    st = _m._strongest(_m._living(eng, opp))
                    if st is not None:
                        eng._damage_unit(opp, st, 3, source_side=side)
                    tgt = _m._strongest(_living_celestials(eng, side, exclude=ally)) or ally
                    tgt.temp_atk_buff += 2
            elif k == "tr_ce_638_tidal_purity_grace" and kind == "cleanse" and target_u is not None:
                if _m._once_turn(ally, "tr_ce_638_p2", eng.turn):
                    target_u.temp_atk_buff += 3
                    st = _m._strongest(_m._living(eng, opp))
                    if st is not None:
                        eng._damage_unit(opp, st, 3, source_side=side)
            elif k == "tr_ce_758_ascension_radiance_verdict" and (kind == "cleanse" or (kind == "heal" and amt >= 4)):
                if _m._once_turn(ally, "tr_ce_758_p2", eng.turn):
                    st = _m._strongest(_m._living(eng, opp))
                    if st is not None:
                        eng._damage_unit(opp, st, 5, source_side=side)
                    other = _m._strongest(_living_celestials(eng, side, exclude=ally))
                    if other is not None:
                        other.temp_atk_buff += 3


def _cel_restore_def(eng: Any, side: int, target: Optional[MonsterUnit], amt: int) -> int:
    if target is None or target.deff <= 0 or amt <= 0:
        return 0
    healed = _m._restore_def(eng, side, target, amt)
    if healed > 0 and _is_celestial(target):
        _cel_notify_ascension(eng, side, "restore", target, healed)
    return healed


def _cel_cleanse_one(eng: Any, side: int, target: Optional[MonsterUnit]) -> bool:
    if target is None or target.deff <= 0:
        return False
    ok = _m._cleanse_one_with_hooks(eng, side, target)
    if ok and _is_celestial(target):
        _cel_notify_ascension(eng, side, "cleanse", target, 1)
    return ok


def _cel_heal_leader(eng: Any, side: int, amt: int) -> int:
    if amt <= 0:
        return 0
    p = eng.players[side]
    before = p.hp
    eng._heal_commander_with_hooks(side, amt)
    actual = max(0, p.hp - before)
    if actual > 0:
        _cel_notify_ascension(eng, side, "heal", None, actual)
    return actual


def _cel_on_enemy_action(eng: Any, enemy_side: int) -> None:
    """#817 P1: On opponent's first Spell or enemy monster's manual Active Skill this turn (Shared 1/T)."""
    def_side = 1 - enemy_side
    for u in list(_m._living(eng, def_side)):
        if eng.done or u.deff <= 0 or u.is_silenced():
            continue
        for pa in u.passives:
            if pa.get("kind") == "tr_ce_817_astral_law_interdict":
                if _m._once_turn(u, "tr_ce_817_p1", eng.turn):
                    st = _m._strongest(_m._living(eng, enemy_side))
                    if st is not None:
                        _cel_strip_one_buff(eng, def_side, st)
                        if st.deff > 0:
                            eng._damage_unit(enemy_side, st, 6, source_side=def_side)
                    living_e = _m._sort_strongest(_m._living(eng, enemy_side))
                    with_sk = [e for e in living_e if _m._has_active_skill(e) and not e.is_barrier]
                    if with_sk:
                        _apply_skill_lock(with_sk[0], 1)
                    else:
                        nb = [e for e in living_e if not e.is_barrier]
                        if nb:
                            _apply_disarm(nb[0], 1)


def ce_on_summon(eng: Any, side: int, u: MonsterUnit) -> None:
    if u.is_silenced():
        return
    p = eng.players[side]
    opp = 1 - side
    enemies = _m._living(eng, opp)
    for pa in u.passives:
        k = pa.get("kind")
        # Static traits
        if k in ("tr_ce_1283_zephyr_steed_vigil", "tr_ce_745_seraph_thorn_aegis",
                 "tr_ce_924_frost_gate_sentinel", "tr_ce_775_volt_vanguard_aegis",
                 "tr_ce_919_eclipse_glacier_bulwark", "tr_ce_1445_star_sand_bastion",
                 "tr_ce_934_glacial_archon_throne"):
            u.taunt = True
        if k in ("tr_ce_921_glacial_constellation_ward", "tr_ce_758_eternal_sanctum_aura",
                 "tr_ce_817_astral_law_interdict"):
            u.spell_immune = True
        if k in ("tr_ce_572_astral_tide_lancer", "tr_ce_609_astral_empress_lance",
                 "tr_ce_1399_dune_gate_executioner", "tr_ce_1230_radiant_lance_blind",
                 "tr_ce_757_verdant_warden_pierce", "tr_ce_1067_terran_archon_pierce"):
            u.bypass_pct = max(u.bypass_pct, 100)
        if k in ("tr_ce_507_eclipse_solar_cleave", "tr_ce_639_sovereign_tide_cleave",
                 "tr_ce_552_solar_seraph_cleave"):
            u.cleave_pct = max(u.cleave_pct, 40)

        # On Summon triggers
        if k == "tr_ce_530_solar_monolith_verdict":
            st = _m._strongest(enemies)
            if st is not None:
                if _cel_strip_one_buff(eng, side, st):
                    eng._damage_commander(opp, 2, source_side=side)
                if st.deff > 0 and not st.is_barrier:
                    _m._apply_burn(eng, opp, st, 3, 2, side)
        elif k == "tr_ce_1021_astral_steed_alignment":
            if _living_celestials(eng, side, exclude=u):
                u.haste = True
                u.can_attack = True
                _m._apply_temp_def(u, 2)
        elif k == "tr_ce_644_starlight_tide_draw":
            if _m._hp_ge_70(eng, side) or _living_celestials(eng, side, exclude=u):
                eng._draw_card(side, check_deckout=False)
                tgt = _m._strongest(_living_celestials(eng, side, exclude=u)) or u
                tgt.temp_atk_buff += 2
        elif k == "tr_ce_717_verdant_gate_ambush":
            u.stealth_turns = max(u.stealth_turns, 2)
        elif k == "tr_ce_606_sanctum_tide_strip":
            st = _m._strongest(enemies)
            if st is not None and _cel_strip_one_buff(eng, side, st):
                eng.players[opp].locked_mana_next = min(3, eng.players[opp].locked_mana_next + 1)
                last_d = int(getattr(u, "_tr_ce_606_last_draw_turn", -99))
                if eng.turn - last_d >= 2:
                    u._tr_ce_606_last_draw_turn = eng.turn
                    eng._draw_card(side, check_deckout=False)
        elif k == "tr_ce_638_seraph_constellation_draw":
            if sum(1 for a in _m._living(eng, side) if _is_full_def(a)) >= 2:
                eng._draw_card(side, check_deckout=False)
                for c in _living_celestials(eng, side, exclude=u):
                    _grant_temp_def_next(c, 2)
        elif k == "tr_ce_828_star_forged_interdict":
            living_e = _m._sort_strongest(enemies)
            with_sk = [e for e in living_e if _m._has_active_skill(e) and not e.is_barrier]
            if with_sk:
                _apply_skill_lock(with_sk[0], 1)
            else:
                nb = [e for e in living_e if not e.is_barrier]
                if nb:
                    _apply_disarm(nb[0], 1)
            st = _m._strongest(enemies)
            if st is not None:
                _cel_strip_one_buff(eng, side, st)
        elif k == "tr_ce_1111_eclipse_dragon_ambush":
            if any(_m._is_wounded(e) or _has_positive_buff(e) for e in enemies):
                u.haste = True
                u.can_attack = True
        elif k == "tr_ce_639_archon_astral_command":
            eng._draw_card(side, check_deckout=False)
            other = _m._strongest(_living_celestials(eng, side, exclude=u))
            if other is not None:
                other.temp_atk_buff += 3
                other._tr_temp_pierce = True
        elif k == "tr_ce_988_stellar_monolith_seal":
            _m._lock_leftmost_empty_lane(eng, opp, 2)
            opp_u = _m._opp_unit(eng, opp, u.slot)
            if opp_u is not None and not opp_u.is_barrier:
                _apply_root(opp_u, 2)
            else:
                nb = [e for e in _m._sort_strongest(enemies) if not e.is_barrier]
                if nb:
                    _apply_root(nb[0], 2)
        elif k == "tr_ce_1260_starlight_duelist_haste":
            if _m._hp_ge_70(eng, side) or _living_celestials(eng, side, exclude=u):
                u.haste = True
                u.can_attack = True
        elif k == "tr_ce_561_meteor_empress_haste":
            if any(e.burn > 0 or _m._is_wounded(e) for e in enemies):
                u.haste = True
                u.can_attack = True
        elif k == "tr_ce_1067_terran_archon_pierce":
            _m._lock_leftmost_empty_lane(eng, opp, 2)
            st = _m._strongest(enemies)
            if st is not None:
                eng._damage_unit(opp, st, 5, source_side=side)


def ce_on_turn_start(eng: Any, side: int) -> None:
    opp = 1 - side
    for u in list(_m._living(eng, side)):
        if eng.done or u.deff <= 0:
            continue
        # Expire temp Taunt / DEF / carry-over ATK from previous turn
        if bool(getattr(u, "_tr_ce_temp_taunt", False)):
            u._tr_ce_temp_taunt = False
            if not any(pa.get("kind") in (
                "tr_ce_1283_zephyr_steed_vigil", "tr_ce_745_seraph_thorn_aegis",
                "tr_ce_924_frost_gate_sentinel", "tr_ce_775_volt_vanguard_aegis",
                "tr_ce_919_eclipse_glacier_bulwark", "tr_ce_1445_star_sand_bastion",
                "tr_ce_934_glacial_archon_throne"
            ) for pa in u.passives):
                u.taunt = False
        tdn = int(getattr(u, "_tr_ce_temp_def_next", 0))
        if tdn > 0:
            u._tr_ce_temp_def_next = 0
            u.max_def = max(1, u.max_def - tdn)
            u.deff = min(u.deff, u.max_def)
        tan = int(getattr(u, "_tr_ce_temp_atk_next", 0))
        if tan > 0:
            u._tr_ce_temp_atk_next = 0
            u.temp_atk_buff += tan

        if u.is_silenced():
            continue
        for pa in u.passives:
            k = pa.get("kind")
            if k == "tr_ce_921_glacial_constellation_ward":
                if (_is_full_def(u) or _m._hp_ge_70(eng, side)) and _m._once_turn(u, "tr_ce_921_p1", eng.turn):
                    enemies = _m._living(eng, opp)
                    nb = [e for e in _m._sort_strongest(enemies) if not e.is_barrier]
                    if nb:
                        _apply_weaken(nb[0], 2)
                    st = _m._strongest(enemies)
                    if st is not None:
                        eng._damage_unit(opp, st, 3, source_side=side)
            elif k == "tr_ce_1034_sanctum_pillar_alignment":
                if _m._once_turn(u, "tr_ce_1034_p1", eng.turn):
                    if _is_full_def(u):
                        _m._lock_leftmost_empty_lane(eng, opp, 1)
                    for adj in _m._adj_units(eng, side, u.slot):
                        if _is_celestial(adj):
                            adj.temp_atk_buff += 2
                            _grant_temp_def_next(adj, 3)
            elif k == "tr_ce_1289_zephyr_monolith_aura":
                if _m._once_turn(u, "tr_ce_1289_p1", eng.turn):
                    others = _living_celestials(eng, side, exclude=u)
                    fulls = [c for c in others if _is_full_def(c)]
                    if fulls:
                        for c in fulls:
                            c.temp_atk_buff += 3
                    elif others:
                        _m._strongest(others).temp_atk_buff += 2
            elif k == "tr_ce_758_eternal_sanctum_aura":
                if _m._once_turn(u, "tr_ce_758_p1", eng.turn):
                    for c in _living_celestials(eng, side, exclude=u):
                        c.temp_atk_buff += 2
                        _grant_temp_def_next(c, 3)


def ce_on_turn_end_pre_burn(eng: Any, side: int) -> None:
    opp = 1 - side
    for u in list(_m._living(eng, side)):
        if eng.done or u.deff <= 0 or u.is_silenced():
            continue
        for pa in u.passives:
            k = pa.get("kind")
            if k == "tr_ce_644_celestial_current_mend":
                if _m._once_turn(u, "tr_ce_644_p2", eng.turn):
                    wounded = [c for c in _living_celestials(eng, side) if _m._is_wounded(c)]
                    if wounded and _cel_restore_def(eng, side, _m._weakest(wounded), 3) > 0:
                        _cel_heal_leader(eng, side, 2)
            elif k == "tr_ce_1221_sanctum_purity_shield":
                if (not _has_any_debuff(u)) and _m._once_turn(u, "tr_ce_1221_p2", eng.turn):
                    _cel_heal_leader(eng, side, 3)
            elif k == "tr_ce_606_ebb_disruption_aura":
                if _m._once_turn(u, "tr_ce_606_p2", eng.turn):
                    enemies = _m._living(eng, opp)
                    if len(eng.players[opp].hand) >= 4 or sum(1 for e in enemies if _has_any_debuff(e)) >= 2:
                        st = _m._strongest(enemies)
                        if st is not None:
                            eng._damage_unit(opp, st, 3, source_side=side)
                            if st.deff > 0:
                                _apply_weaken(st, 2)
            elif k == "tr_ce_988_sanctum_gravity_tax":
                if _m._once_turn(u, "tr_ce_988_p2", eng.turn):
                    locked_cnt = sum(1 for t in eng.players[opp].lane_locked_turns if t > 0)
                    rw_cnt = sum(1 for e in _m._living(eng, opp) if e.rooted > 0 or _m._is_weakened(e))
                    if locked_cnt >= 2 or rw_cnt >= 2:
                        st = _m._strongest(_m._living(eng, opp))
                        if st is not None:
                            eng._damage_unit(opp, st, 4, source_side=side)
                        _grant_temp_def_next(u, 3)
            elif k == "tr_ce_552_helios_pyre_detonation":
                if _m._once_turn(u, "tr_ce_552_p2", eng.turn):
                    snap = [e for e in _m._living(eng, opp) if e.burn > 0]
                    for e in snap:
                        if e.deff > 0:
                            eng._damage_unit(opp, e, 3, source_side=side, is_aoe=True)
                    if snap and not eng.done:
                        eng._damage_commander(opp, min(6, len(snap) * 2), source_side=side)
            elif k == "tr_ce_817_sovereign_verdict_arc":
                if _m._once_turn(u, "tr_ce_817_p2", eng.turn):
                    enemies = _m._living(eng, opp)
                    if sum(1 for e in enemies if _has_any_debuff(e)) >= 2 or _m._hp_ge_70(eng, side):
                        for e in _m._sort_strongest(enemies)[:2]:
                            eng._damage_unit(opp, e, 5, source_side=side)
                        if not eng.done:
                            eng._damage_commander(opp, 3, source_side=side)


def ce_on_manual_skill_pre(eng: Any, side: int, caster: Optional[MonsterUnit]) -> None:
    if caster is None:
        return
    opp = 1 - side
    if _is_celestial(caster):
        for ally in list(_m._living(eng, side)):
            if eng.done or ally.deff <= 0 or ally.is_silenced() or ally is caster:
                continue
            for pa in ally.passives:
                if pa.get("kind") == "tr_ce_775_astral_arc_conduit" and _m._once_turn(ally, "tr_ce_775_p2", eng.turn):
                    _cel_restore_def(eng, side, ally, 4)
                    st = _m._strongest(_m._living(eng, opp))
                    if st is not None:
                        eng._damage_unit(opp, st, 3, source_side=side)
    _cel_on_enemy_action(eng, side)


def ce_on_spell_cast(eng: Any, caster_side: int) -> None:
    _cel_on_enemy_action(eng, caster_side)


def ce_attack_bonus_dmg(eng: Any, side: int, attacker: MonsterUnit, defender: MonsterUnit) -> int:
    if attacker.is_silenced():
        return 0
    p = eng.players[side]
    opp = 1 - side
    bonus = 0

    # #924 P2: First ally Celestial attack vs Frozen/Disarm/Weaken enemy (+3 combat dmg, 1/T on #924)
    if _is_celestial(attacker) and (defender.frozen > 0 or defender.disarm_turns > 0 or _m._is_weakened(defender)):
        for ally in _m._living(eng, side):
            if ally.is_silenced():
                continue
            if any(pa.get("kind") == "tr_ce_924_frozen_verdict_aura" for pa in ally.passives):
                if _m._once_turn(ally, "tr_ce_924_p2", eng.turn):
                    bonus += 3

    # Pre-hit snapshots
    attacker._tr_ce_pre_full_def = _is_full_def(attacker)
    attacker._tr_ce_pre_burn = bool(defender.burn > 0)
    attacker._tr_ce_pre_bleed = bool(defender.bleed > 0)
    attacker._tr_ce_pre_pois_root = bool(defender.poison > 0 or defender.rooted > 0)
    attacker._tr_ce_pre_blind_vuln = bool(defender.blind_turns > 0 or defender.vulnerable_turns > 0)
    attacker._tr_ce_pre_wounded_deb = bool(_m._is_wounded(defender) or _has_any_debuff(defender))
    attacker._tr_ce_pre_stealth_or_buff = bool(attacker.stealth_turns > 0 or _has_positive_buff(defender))

    other_cel_attacked = (
        int(getattr(p, "_tr_ce_attacked_turn", -99)) == eng.turn
        and int(getattr(p, "_tr_ce_first_attacker_uid", -1)) != -1
        and int(getattr(p, "_tr_ce_first_attacker_uid", -1)) != id(attacker)
    )

    for pa in attacker.passives:
        k = pa.get("kind")
        if k == "tr_ce_530_radiant_pyre_focus":
            if (attacker._tr_ce_pre_full_def or _living_celestials(eng, side, exclude=attacker)) and _m._once_turn(attacker, "tr_ce_530_p2_b", eng.turn):
                bonus += 3
        elif k == "tr_ce_1021_constellation_impact":
            if (attacker._tr_ce_pre_full_def or defender.is_barrier or defender.rooted > 0) and _m._once_turn(attacker, "tr_ce_1021_p2_b", eng.turn):
                bonus += 3
        elif k == "tr_ce_572_astral_tide_lancer":
            if attacker._tr_ce_pre_full_def and _m._once_turn(attacker, "tr_ce_572_p1_b", eng.turn):
                bonus += 3
        elif k == "tr_ce_717_verdant_gate_ambush":
            if attacker._tr_ce_pre_stealth_or_buff and _m._once_turn(attacker, "tr_ce_717_p1_b", eng.turn):
                _cel_strip_one_buff(eng, side, defender)
                bonus += 4
        elif k == "tr_ce_1345_gale_seraph_verdict":
            if (_m._opp_lane_empty(eng, opp, attacker.slot) or attacker._tr_ce_pre_full_def) and _m._once_turn(attacker, "tr_ce_1345_p1_b", eng.turn):
                bonus += 3
        elif k == "tr_ce_507_eclipse_solar_cleave":
            if (_m._is_wounded(defender) or attacker._tr_ce_pre_burn) and _m._once_turn(attacker, "tr_ce_507_p1_b", eng.turn):
                bonus += 4
        elif k == "tr_ce_609_astral_empress_lance":
            if (_m._hp_ge_70(eng, side) or len(p.hand) >= 4) and _m._once_turn(attacker, "tr_ce_609_p1_b", eng.turn):
                bonus += 4
        elif k == "tr_ce_1111_eclipse_dragon_ambush":
            if attacker._tr_ce_pre_wounded_deb and _m._once_turn(attacker, "tr_ce_1111_p1_b", eng.turn):
                bonus += 4
        elif k == "tr_ce_1399_dune_gate_executioner":
            if (attacker._tr_ce_pre_full_def or attacker._tr_ce_pre_bleed) and _m._once_turn(attacker, "tr_ce_1399_p1_b", eng.turn):
                bonus += 4
        elif k == "tr_ce_639_sovereign_tide_cleave":
            if other_cel_attacked and _m._once_turn(attacker, "tr_ce_639_p2_b", eng.turn):
                bonus += 5
        elif k == "tr_ce_1230_radiant_lance_blind":
            if attacker._tr_ce_pre_blind_vuln and _m._once_turn(attacker, "tr_ce_1230_p2_b", eng.turn):
                bonus += 4
        elif k == "tr_ce_1260_radiant_execution_edge":
            if attacker._tr_ce_pre_full_def and _m._once_turn(attacker, "tr_ce_1260_p2_b", eng.turn):
                bonus += 4
        elif k == "tr_ce_552_solar_seraph_cleave":
            if (attacker._tr_ce_pre_full_def or attacker._tr_ce_pre_burn) and _m._once_turn(attacker, "tr_ce_552_p1_b", eng.turn):
                bonus += 5
        elif k == "tr_ce_757_verdant_warden_pierce":
            if attacker._tr_ce_pre_pois_root and _m._once_turn(attacker, "tr_ce_757_p1_b", eng.turn):
                bonus += 5
        elif k == "tr_ce_766_empress_vitality_surge":
            if attacker._tr_ce_pre_full_def and _m._once_turn(attacker, "tr_ce_766_p1_b", eng.turn):
                bonus += 4
        elif k == "tr_ce_1067_tectonic_dominion_strike":
            if _m._once_turn(attacker, "tr_ce_1067_p2_b", eng.turn):
                locked = sum(1 for t in eng.players[opp].lane_locked_turns if t > 0)
                bonus += min(6, locked * 3)
    return bonus


def ce_on_attack_after(eng: Any, side: int, attacker: MonsterUnit, defender: MonsterUnit) -> None:
    p = eng.players[side]
    if _is_celestial(attacker) and int(getattr(p, "_tr_ce_attacked_turn", -99)) != eng.turn:
        p._tr_ce_attacked_turn = eng.turn
        p._tr_ce_first_attacker_uid = id(attacker)
    if attacker.is_silenced():
        return
    opp = 1 - side
    pre_full = bool(getattr(attacker, "_tr_ce_pre_full_def", False))
    pre_burn = bool(getattr(attacker, "_tr_ce_pre_burn", False))
    pre_bleed = bool(getattr(attacker, "_tr_ce_pre_bleed", False))
    pre_pr = bool(getattr(attacker, "_tr_ce_pre_pois_root", False))
    pre_wd = bool(getattr(attacker, "_tr_ce_pre_wounded_deb", False))
    pre_sb = bool(getattr(attacker, "_tr_ce_pre_stealth_or_buff", False))

    for pa in attacker.passives:
        k = pa.get("kind")
        if k == "tr_ce_530_radiant_pyre_focus":
            if defender.deff > 0 and (pre_full or _living_celestials(eng, side, exclude=attacker)) and _m._once_turn(attacker, "tr_ce_530_p2_a", eng.turn):
                _m._apply_burn(eng, opp, defender, 3, 2, side)
        elif k == "tr_ce_717_verdant_gate_ambush":
            if defender.deff > 0 and pre_sb and _m._once_turn(attacker, "tr_ce_717_p1_a", eng.turn):
                _m._apply_poison(eng, opp, defender, 3, side)
        elif k == "tr_ce_1345_gale_seraph_verdict":
            if defender.deff > 0 and (_m._opp_lane_empty(eng, opp, attacker.slot) or pre_full) and _m._once_turn(attacker, "tr_ce_1345_p1_a", eng.turn):
                _m._push_adj_left_first(eng, opp, defender)
        elif k == "tr_ce_507_eclipse_solar_cleave":
            if defender.deff > 0 and (_m._is_wounded(defender) or pre_burn) and _m._once_turn(attacker, "tr_ce_507_p1_a", eng.turn):
                _m._apply_burn(eng, opp, defender, 4, 2, side)
        elif k == "tr_ce_1111_eclipse_dragon_ambush":
            if defender.deff > 0 and pre_wd and _m._once_turn(attacker, "tr_ce_1111_p1_a", eng.turn):
                _apply_anti_heal(defender, 2)
        elif k == "tr_ce_1399_dune_gate_executioner":
            if defender.deff > 0 and (pre_full or pre_bleed) and _m._once_turn(attacker, "tr_ce_1399_p1_a", eng.turn):
                _m._apply_bleed(eng, opp, defender, 3, side)
        elif k == "tr_ce_639_sovereign_tide_cleave":
            if defender.deff > 0 and _m._once_turn(attacker, "tr_ce_639_p2_a", eng.turn):
                if int(getattr(p, "_tr_ce_first_attacker_uid", -1)) != id(attacker) and int(getattr(p, "_tr_ce_attacked_turn", -99)) == eng.turn:
                    _apply_weaken(defender, 3)
        elif k == "tr_ce_1230_radiant_lance_blind":
            if defender.deff > 0 and _m._once_turn(attacker, "tr_ce_1230_p2_a", eng.turn):
                _apply_blind(defender, 1)
        elif k == "tr_ce_552_solar_seraph_cleave":
            if defender.deff > 0 and (pre_full or pre_burn) and _m._once_turn(attacker, "tr_ce_552_p1_a", eng.turn):
                _m._apply_burn(eng, opp, defender, 4, 2, side)
        elif k == "tr_ce_757_verdant_warden_pierce":
            if pre_pr and attacker.deff > 0 and _m._once_turn(attacker, "tr_ce_757_p1_a", eng.turn):
                _cel_restore_def(eng, side, attacker, 4)
        elif k == "tr_ce_766_empress_vitality_surge":
            if defender.deff > 0 and pre_full and _m._once_turn(attacker, "tr_ce_766_p1_a", eng.turn):
                _m._apply_poison(eng, opp, defender, 4, side)


def ce_get_combat_dmg_reduce(defender: MonsterUnit) -> int:
    if defender.is_silenced():
        return 0
    dr = 0
    for pa in defender.passives:
        k = pa.get("kind")
        if k in ("tr_ce_921_glacial_constellation_ward", "tr_ce_1221_ascension_beacon_smite",
                 "tr_ce_775_volt_vanguard_aegis", "tr_ce_919_eclipse_glacier_bulwark",
                 "tr_ce_1445_star_sand_bastion", "tr_ce_758_eternal_sanctum_aura",
                 "tr_ce_817_astral_law_interdict"):
            dr += 2
        elif k == "tr_ce_934_glacial_archon_throne":
            dr += 3
    return dr


def ce_on_combat_defended(eng: Any, def_side: int, defender: MonsterUnit, atk_side: int, attacker: MonsterUnit, actual_dealt: int) -> None:
    if actual_dealt <= 0 or defender.deff <= 0 or defender.is_silenced():
        return
    pre_bleed = bool(attacker.bleed > 0)
    pre_wk_dis = bool(_m._is_weakened(attacker) or attacker.disarm_turns > 0)
    for pa in defender.passives:
        k = pa.get("kind")
        if k == "tr_ce_1283_zephyr_steed_vigil":
            if _m._once_turn(defender, "tr_ce_1283_p1", eng.turn):
                if attacker.deff > 0 and not attacker.is_barrier and attacker.rooted <= 0:
                    _m._push_adj_left_first(eng, atk_side, attacker)
                other = _m._strongest(_living_celestials(eng, def_side, exclude=defender))
                if other is not None:
                    other._tr_ce_temp_atk_next = int(getattr(other, "_tr_ce_temp_atk_next", 0)) + 3
        elif k == "tr_ce_745_seraph_thorn_aegis":
            if _m._once_turn(defender, "tr_ce_745_p1", eng.turn):
                if attacker.deff > 0:
                    _m._apply_poison(eng, atk_side, attacker, 3, def_side)
                if defender.deff * 2 > defender.max_def:
                    other = _m._strongest(_living_celestials(eng, def_side, exclude=defender))
                    if other is not None:
                        other._tr_ce_temp_atk_next = int(getattr(other, "_tr_ce_temp_atk_next", 0)) + 3
        elif k == "tr_ce_924_frost_gate_sentinel":
            if attacker.deff > 0 and _m._once_turn(defender, "tr_ce_924_p1", eng.turn):
                if attacker.atk >= 10:
                    _apply_disarm(attacker, 1)
                else:
                    _apply_weaken(attacker, 2)
        elif k == "tr_ce_775_volt_vanguard_aegis":
            if attacker.deff > 0 and _m._once_turn(defender, "tr_ce_775_p1", eng.turn):
                eng._damage_unit(atk_side, attacker, 4, source_side=def_side)
                if attacker.deff > 0:
                    if _m._has_active_skill(attacker):
                        _apply_skill_lock(attacker, 1)
                    else:
                        _apply_disarm(attacker, 1)
        elif k == "tr_ce_919_eclipse_glacier_bulwark":
            if _m._once_turn(defender, "tr_ce_919_p1", eng.turn):
                if attacker.deff > 0:
                    _apply_weaken(attacker, 3)
                if defender.deff * 5 > defender.max_def * 3:
                    enemies = _m._living(eng, atk_side)
                    st = _m._strongest(enemies)
                    if st is not None:
                        eng._damage_unit(atk_side, st, 4, source_side=def_side)
                    frz_cands = [e for e in _m._sort_strongest(_m._living(eng, atk_side)) if not e.is_barrier and e.frozen <= 0]
                    if frz_cands:
                        _apply_freeze(frz_cands[0], 1)
        elif k == "tr_ce_1445_star_sand_bastion":
            if _m._once_turn(defender, "tr_ce_1445_p1", eng.turn):
                if pre_bleed:
                    _cel_restore_def(eng, def_side, defender, 4)
                if attacker.deff > 0:
                    eng._damage_unit(atk_side, attacker, 4, source_side=def_side)
                    if attacker.deff > 0:
                        _m._apply_bleed(eng, atk_side, attacker, 3, def_side)
        elif k == "tr_ce_934_glacial_archon_throne":
            if attacker.deff > 0 and _m._once_turn(defender, "tr_ce_934_p1", eng.turn):
                if pre_wk_dis:
                    _apply_freeze(attacker, 1)
                _apply_weaken(attacker, 3)


def ce_get_evasion_bonus(u: MonsterUnit) -> int:
    if u.is_silenced():
        return 0
    ev = 0
    for pa in u.passives:
        k = pa.get("kind")
        if k in ("tr_ce_1283_zephyr_steed_vigil", "tr_ce_1345_gale_seraph_verdict"):
            ev += 15
        elif k == "tr_ce_1289_zephyr_monolith_aura":
            ev += 20
    return ev


def ce_on_evade(eng: Any, def_side: int, evader: MonsterUnit, atk_side: int, attacker: Optional[MonsterUnit]) -> None:
    if evader.is_silenced():
        return
    for pa in evader.passives:
        k = pa.get("kind")
        if k == "tr_ce_1283_zephyr_steed_vigil":
            if _m._once_turn(evader, "tr_ce_1283_p1", eng.turn):
                if attacker is not None and attacker.deff > 0 and not attacker.is_barrier and attacker.rooted <= 0:
                    _m._push_adj_left_first(eng, atk_side, attacker)
                other = _m._strongest(_living_celestials(eng, def_side, exclude=evader))
                if other is not None:
                    other._tr_ce_temp_atk_next = int(getattr(other, "_tr_ce_temp_atk_next", 0)) + 3
        elif k == "tr_ce_1289_astral_gale_reposition":
            if _m._once_turn(evader, "tr_ce_1289_p2", eng.turn):
                if attacker is not None and attacker.deff > 0:
                    if not attacker.is_barrier and attacker.rooted <= 0:
                        _m._push_adj_left_first(eng, atk_side, attacker)
                    eng._damage_unit(atk_side, attacker, 4, source_side=def_side)
                wounded = [c for c in _living_celestials(eng, def_side) if _m._is_wounded(c)]
                if wounded:
                    _cel_restore_def(eng, def_side, _m._weakest(wounded), 4)


def ce_on_unit_death(eng: Any, owner_side: int, u: MonsterUnit, killer_side: int, killer_unit: Optional[MonsterUnit]) -> None:
    if killer_unit is None or killer_unit.deff <= 0 or killer_unit.is_silenced() or killer_side == owner_side:
        return
    for pa in killer_unit.passives:
        k = pa.get("kind")
        if k == "tr_ce_1021_constellation_impact":
            _cel_restore_def(eng, killer_side, killer_unit, 3)
        elif k == "tr_ce_572_astral_tide_lancer":
            last_d = int(getattr(killer_unit, "_tr_ce_572_last_draw_turn", -99))
            if eng.turn - last_d >= 2:
                killer_unit._tr_ce_572_last_draw_turn = eng.turn
                eng._draw_card(killer_side, check_deckout=False)
        elif k == "tr_ce_609_astral_empress_lance":
            _cel_restore_def(eng, killer_side, killer_unit, 4)
            other = _m._strongest(_living_celestials(eng, killer_side, exclude=killer_unit))
            if other is not None:
                other.temp_atk_buff += 2
        elif k == "tr_ce_1111_eclipse_dragon_ambush":
            killer_unit.stealth_turns = max(killer_unit.stealth_turns, 2)
            _cel_heal_leader(eng, killer_side, 4)
        elif k == "tr_ce_1399_dune_gate_executioner":
            if _m._once_turn(killer_unit, "tr_ce_1399_kill", eng.turn):
                gained = int(getattr(killer_unit, "_tr_ce_1399_atk_gained", 0))
                if gained < 6:
                    add = min(2, 6 - gained)
                    killer_unit.atk += add
                    killer_unit._tr_ce_1399_atk_gained = gained + add
        elif k == "tr_ce_1260_radiant_execution_edge":
            killer_unit.stealth_turns = max(killer_unit.stealth_turns, 2)
            _cel_restore_def(eng, killer_side, killer_unit, 4)
        elif k == "tr_ce_561_cinder_crown_execution":
            if _m._once_turn(killer_unit, "tr_ce_561_kill", eng.turn):
                killer_unit.stealth_turns = max(killer_unit.stealth_turns, 2)
                eng._damage_commander(owner_side, 4, source_side=killer_side)
        elif k == "tr_ce_766_astral_overgrowth_crown":
            if _m._once_turn(killer_unit, "tr_ce_766_kill", eng.turn):
                gained = int(getattr(killer_unit, "_tr_ce_766_atk_gained", 0))
                if gained < 6:
                    add = min(3, 6 - gained)
                    killer_unit.atk += add
                    killer_unit._tr_ce_766_atk_gained = gained + add
                _cel_heal_leader(eng, killer_side, 4)
        elif k == "tr_ce_1067_tectonic_dominion_strike":
            if 0 <= u.slot < BOARD_SLOTS:
                op = eng.players[owner_side]
                op.lane_locked_turns[u.slot] = max(op.lane_locked_turns[u.slot], 1)


def ce_execute_active(eng: Any, side: int, u: MonsterUnit, op: Dict[str, Any], target_slot: int = -1) -> bool:
    k = str(op.get("kind", ""))
    if not k.startswith("tr_ce_"):
        return False
    opp = 1 - side
    enemies = _m._living(eng, opp)

    def _pick_enemy() -> Optional[MonsterUnit]:
        if 0 <= target_slot < BOARD_SLOTS:
            t = eng.players[opp].board[target_slot]
            if t is not None and t.deff > 0:
                return t
        return _m._strongest(enemies)

    # === T1 Actives ===
    if k == "tr_ce_1009_eclipse_sanctum_bolster":
        wounded = [c for c in _living_celestials(eng, side) if _m._is_wounded(c)]
        restored = 0
        if wounded:
            restored = _cel_restore_def(eng, side, _m._weakest(wounded), 4)
        else:
            ally = _m._strongest(_living_celestials(eng, side, exclude=u)) or u
            _m._apply_temp_def(ally, 3)
        nb = [e for e in _m._sort_strongest(enemies) if not e.is_barrier]
        if nb:
            _apply_root(nb[0], 1)
        if restored > 0:
            ally = _m._strongest(_living_celestials(eng, side, exclude=u)) or u
            ally.temp_atk_buff += 3
    elif k == "tr_ce_1207_starlight_aegis_pulse":
        u.taunt = True
        u._tr_ce_temp_taunt = True
        _grant_temp_def_next(u, 4)
        nb = [e for e in _m._sort_strongest(enemies) if not e.is_barrier]
        if nb:
            _apply_blind(nb[0], 1)
        if _m._hp_ge_70(eng, side):
            st = _m._strongest(enemies)
            if st is not None:
                eng._damage_unit(opp, st, 3, source_side=side)
            other = _m._strongest(_living_celestials(eng, side, exclude=u))
            if other is not None:
                other.temp_atk_buff += 2
    elif k == "tr_ce_1385_eclipse_sand_verdict":
        st = _m._strongest(enemies)
        if st is not None:
            pre = _m._is_wounded(st) or _has_positive_buff(st)
            eng._damage_unit(opp, st, 7 if pre else 4, source_side=side)
            if st.deff > 0:
                _m._apply_bleed(eng, opp, st, 3, side)
            else:
                _cel_heal_leader(eng, side, 3)
                u.temp_atk_buff += 2

    # === T2 Actives ===
    elif k == "tr_ce_644_astral_ebb_banish":
        cands = [e for e in enemies if not e.is_barrier and e.rooted <= 0 and e.tier <= 2]
        bounced = False
        if cands:
            cands.sort(key=lambda x: (x.tier, x.atk + x.deff, x.card_id))
            bounced = _m._bounce_enemy(eng, side, opp, cands[0])
        if not bounced:
            st = _m._strongest(enemies)
            if st is not None:
                eng._damage_unit(opp, st, 5, source_side=side)
            _cel_restore_def(eng, side, u, 3)
    elif k == "tr_ce_745_blossom_ascension_mend":
        restored = _cel_restore_def(eng, side, u, 6)
        cleansed = _cel_cleanse_one(eng, side, u)
        if restored > 0 or cleansed:
            st = _m._strongest(enemies)
            if st is not None:
                eng._damage_unit(opp, st, 4, source_side=side)
                if st.deff > 0:
                    _apply_root(st, 1)
    elif k == "tr_ce_792_astral_bolt_snipe":
        pre_full = _is_full_def(u)
        wk = _m._weakest(enemies)
        if wk is not None:
            eng._damage_unit(opp, wk, 8 if pre_full else 5, source_side=side)
            if wk.deff > 0:
                _apply_disarm(wk, 1)
    elif k == "tr_ce_792_gate_verdict_surge":
        tgt = _pick_enemy()
        if tgt is not None:
            stripped = _cel_strip_one_buff(eng, side, tgt)
            eng._damage_unit(opp, tgt, 10 if stripped else 7, source_side=side)
            if tgt.deff <= 0:
                u.stealth_turns = max(u.stealth_turns, 2)
    elif k == "tr_ce_924_glacier_seal_decree":
        frz_cands = [e for e in _m._sort_strongest(enemies) if not e.is_barrier and e.frozen <= 0]
        if frz_cands:
            _apply_freeze(frz_cands[0], 1)
        else:
            st = _m._strongest(enemies)
            if st is not None:
                eng._damage_unit(opp, st, 5, source_side=side)
        _grant_temp_def_next(u, 4)
    elif k == "tr_ce_1221_radiant_purge_beam":
        debs = [c for c in _living_celestials(eng, side) if _has_any_debuff(c)]
        if debs:
            _cel_cleanse_one(eng, side, _m._strongest(debs))
        else:
            wounded = [c for c in _living_celestials(eng, side) if _m._is_wounded(c)]
            if wounded:
                _cel_restore_def(eng, side, _m._weakest(wounded), 4)
        st = _m._strongest(_m._living(eng, opp))
        if st is not None:
            eng._damage_unit(opp, st, 5, source_side=side)
        nb = [e for e in _m._sort_strongest(_m._living(eng, opp)) if not e.is_barrier]
        if nb:
            _apply_blind(nb[0], 1)
    elif k == "tr_ce_1345_tempest_verdict_sweep":
        st = _m._strongest(enemies)
        stripped = _cel_strip_one_buff(eng, side, st) if st is not None else False
        top2 = _m._sort_strongest(_m._living(eng, opp))[:2]
        for e in top2:
            if e.deff > 0:
                eng._damage_unit(opp, e, 4, source_side=side)
        if stripped:
            u._mon_temp_ev = max(int(getattr(u, "_mon_temp_ev", 0)), 20)
            if not eng.done:
                eng._damage_commander(opp, 3, source_side=side)

    # === T3 Actives ===
    elif k == "tr_ce_507_corona_verdict_burst":
        top2 = _m._sort_strongest(enemies)[:2]
        killed_any = False
        surv = []
        for e in top2:
            eng._damage_unit(opp, e, 5, source_side=side)
            if e.deff <= 0:
                killed_any = True
            elif not e.is_barrier:
                surv.append(e)
        if killed_any:
            u.temp_atk_buff += 3
            if not eng.done:
                eng._damage_commander(opp, 4, source_side=side)
        elif surv:
            _m._apply_burn(eng, opp, _m._strongest(surv), 3, 2, side)
    elif k == "tr_ce_606_constellation_undertow":
        cands = [e for e in enemies if not e.is_barrier and e.rooted <= 0 and e.tier <= 3]
        bounced = False
        if cands:
            cands.sort(key=lambda x: (x.tier, x.atk + x.deff, x.card_id))
            bounced = _m._bounce_enemy(eng, side, opp, cands[0])
        if not bounced:
            st = _m._strongest(enemies)
            if st is not None:
                eng._damage_unit(opp, st, 6, source_side=side)
                if st.deff > 0:
                    _apply_weaken(st, 2)
    elif k == "tr_ce_638_celestial_spring_decree":
        debs = [c for c in _living_celestials(eng, side) if _has_any_debuff(c)]
        if debs:
            _cel_cleanse_one(eng, side, _m._strongest(debs))
        wounded = [c for c in _living_celestials(eng, side) if _m._is_wounded(c)]
        if wounded:
            _cel_restore_def(eng, side, _m._weakest(wounded), 5)
        _cel_heal_leader(eng, side, 4)
    elif k == "tr_ce_828_astral_circuit_jolt":
        st = _m._strongest(enemies)
        if st is not None:
            pre = st.disarm_turns > 0 or st.skill_locked_turns > 0 or st.blind_turns > 0
            eng._damage_unit(opp, st, 9 if pre else 6, source_side=side)
            if st.deff > 0:
                _apply_disarm(st, 1)

    # === T4 Actives ===
    elif k == "tr_ce_886_empress_glacial_corona":
        top2 = _m._sort_strongest(enemies)[:2]
        pre_imp = sum(1 for e in top2 if e.frozen > 0 or _m._is_weakened(e) or e.disarm_turns > 0)
        surv = []
        for e in top2:
            eng._damage_unit(opp, e, 7, source_side=side)
            if e.deff > 0 and not e.is_barrier and e.frozen <= 0:
                surv.append(e)
        if pre_imp > 0 and not eng.done:
            eng._damage_commander(opp, min(6, pre_imp * 3), source_side=side)
        if surv:
            _apply_freeze(_m._strongest(surv), 1)
        u.temp_atk_buff += 3
    elif k == "tr_ce_988_constellation_quake_bind":
        st = _m._strongest(enemies)
        if st is not None:
            _cel_strip_one_buff(eng, side, st)
        top2 = _m._sort_strongest(_m._living(eng, opp))[:2]
        surv = []
        for e in top2:
            eng._damage_unit(opp, e, 6, source_side=side)
            if e.deff > 0:
                surv.append(e)
        if surv and any(t > 0 for t in eng.players[opp].lane_locked_turns):
            _m._apply_vulnerable(eng, opp, _m._strongest(surv), 2)
    elif k == "tr_ce_1146_eclipse_siphon_decree":
        wounded = [e for e in enemies if _m._is_wounded(e)]
        tgt = _m._weakest(wounded) if wounded else _m._strongest(enemies)
        if tgt is not None:
            pre = _m._is_wounded(tgt) or _has_any_debuff(tgt)
            eng._damage_unit(opp, tgt, 12 if pre else 8, source_side=side)
            if tgt.deff <= 0:
                _cel_heal_leader(eng, side, 5)
                u.temp_atk_buff += 3
    elif k == "tr_ce_1146_umbral_verdict_collapse":
        pre_wa = sum(1 for e in enemies if _m._is_wounded(e) or e.anti_heal_turns > 0)
        pre_ah = sum(1 for e in enemies if e.anti_heal_turns > 0)
        for e in enemies:
            if not e.is_barrier:
                _apply_anti_heal(e, 2)
        st = _m._strongest(enemies)
        if st is not None:
            eng._damage_unit(opp, st, 10 if pre_wa >= 2 else 6, source_side=side)
        if pre_ah > 0:
            _cel_heal_leader(eng, side, min(6, pre_ah * 3))
    elif k == "tr_ce_1230_judgment_halo_purge":
        top2 = _m._sort_strongest(enemies)[:2]
        for e in top2:
            _cel_strip_one_buff(eng, side, e)
        for e in top2:
            if e.deff > 0:
                eng._damage_unit(opp, e, 5, source_side=side)
        debs = [c for c in _living_celestials(eng, side) if _has_any_debuff(c)]
        if debs:
            _cel_cleanse_one(eng, side, _m._strongest(debs))
    elif k == "tr_ce_1260_celestial_blink_strike":
        pre = u.stealth_turns > 0 or _is_full_def(u)
        wk = _m._weakest(enemies)
        if wk is not None:
            eng._damage_unit(opp, wk, 14 if pre else 10, source_side=side)
            if wk.deff <= 0 and not eng.done:
                eng._damage_commander(opp, 4, source_side=side)
    elif k == "tr_ce_1289_constellation_wind_lift":
        mov = [e for e in _m._sort_strongest(enemies) if not e.is_barrier and e.rooted <= 0]
        tgt = mov[0] if mov else _m._strongest(enemies)
        if tgt is not None:
            if not tgt.is_barrier and tgt.rooted <= 0:
                _m._push_adj_left_first(eng, opp, tgt)
            eng._damage_unit(opp, tgt, 5, source_side=side)
        other = _m._strongest(_living_celestials(eng, side, exclude=u))
        if other is not None:
            other._mon_temp_ev = max(int(getattr(other, "_mon_temp_ev", 0)), 20)
            other.temp_atk_buff += 3
    elif k == "tr_ce_1445_celestial_dune_verdict":
        snap = [e for e in _m._sort_strongest(enemies) if _m._is_wounded(e) or e.bleed > 0][:3]
        if snap:
            for e in snap:
                if e.deff > 0:
                    eng._damage_unit(opp, e, 5, source_side=side, is_aoe=True)
        else:
            st = _m._strongest(enemies)
            if st is not None:
                eng._damage_unit(opp, st, 6, source_side=side)
                if st.deff > 0:
                    _m._apply_bleed(eng, opp, st, 3, side)
        _grant_temp_def_next(u, 5)

    # === T5 Actives ===
    elif k == "tr_ce_561_starfire_assassinate":
        wk = _m._weakest(enemies)
        if wk is not None:
            pre = _m._is_wounded(wk) or wk.burn > 0
            eng._damage_unit(opp, wk, 14 if pre else 10, source_side=side)
    elif k == "tr_ce_561_solar_veil_blaze":
        for e in [x for x in _m._sort_strongest(enemies) if not x.is_barrier][:2]:
            _m._apply_burn(eng, opp, e, 4, 2, side)
        st = _m._strongest(enemies)
        if st is not None:
            eng._damage_unit(opp, st, 5, source_side=side)
        _cel_restore_def(eng, side, u, 4)
    elif k == "tr_ce_757_astral_briar_lock":
        nb2 = [e for e in _m._sort_strongest(enemies) if not e.is_barrier][:2]
        for e in nb2:
            _apply_root(e, 2)
            _m._apply_poison(eng, opp, e, 4, side)
        st = _m._strongest(enemies)
        if st is not None:
            eng._damage_unit(opp, st, 5, source_side=side)
    elif k == "tr_ce_757_canopy_star_bloom":
        snap = [e for e in _m._sort_strongest(enemies) if e.poison > 0 or e.rooted > 0]
        if snap:
            for e in snap:
                if e.deff > 0:
                    eng._damage_unit(opp, e, 8, source_side=side, is_aoe=True)
        else:
            st = _m._strongest(enemies)
            if st is not None:
                eng._damage_unit(opp, st, 9, source_side=side)
                if st.deff > 0:
                    _m._apply_poison(eng, opp, st, 4, side)
    elif k == "tr_ce_766_emerald_purge_lance":
        if _has_any_debuff(u):
            _cel_cleanse_one(eng, side, u)
        else:
            debs = [c for c in _living_celestials(eng, side) if _has_any_debuff(c)]
            if debs:
                _cel_cleanse_one(eng, side, _m._strongest(debs))
        st = _m._strongest(_m._living(eng, opp))
        if st is not None:
            eng._damage_unit(opp, st, 9, source_side=side)
    elif k == "tr_ce_766_starlight_pollen_wave":
        for e in list(enemies):
            eng._damage_unit(opp, e, 6, source_side=side, is_aoe=True)
        for c in [x for x in _living_celestials(eng, side) if _m._is_wounded(x)]:
            _cel_restore_def(eng, side, c, 4)
    elif k == "tr_ce_934_absolute_zero_decree":
        _grant_temp_def_next(u, 6)
        for e in _m._sort_strongest(enemies)[:2]:
            eng._damage_unit(opp, e, 6, source_side=side)
        frz = [e for e in _m._sort_strongest(_m._living(eng, opp)) if not e.is_barrier and e.frozen <= 0]
        if frz:
            _apply_freeze(frz[0], 1)

    # === T6 Actives ===
    elif k == "tr_ce_758_sanctum_mass_cleanse":
        for c in [x for x in _living_celestials(eng, side) if _has_any_debuff(x)]:
            _cel_cleanse_one(eng, side, c)
        _cel_heal_leader(eng, side, 6)
    elif k == "tr_ce_758_constellation_renewal_pulse":
        wounded = [c for c in _living_celestials(eng, side) if _m._is_wounded(c)]
        if wounded:
            _cel_restore_def(eng, side, _m._weakest(wounded), 8)
        for e in [x for x in _m._sort_strongest(enemies) if not x.is_barrier][:2]:
            _apply_root(e, 2)
        st = _m._strongest(enemies)
        if st is not None:
            eng._damage_unit(opp, st, 6, source_side=side)
    elif k == "tr_ce_1067_monolith_breaker_slam":
        st = _m._strongest(enemies)
        if st is not None:
            pre = st.is_barrier or st.taunt or st.rooted > 0
            eng._damage_unit(opp, st, 15 if pre else 11, source_side=side)
    elif k == "tr_ce_1067_astral_cataclysm_seal":
        for e in list(enemies):
            eng._damage_unit(opp, e, 7, source_side=side, is_aoe=True)
        _m._lock_leftmost_empty_lane(eng, opp, 1)
    elif k == "tr_ce_1459_hourglass_verdict_storm":
        u.taunt = True
        u._tr_ce_temp_taunt = True
        _grant_temp_def_next(u, 8)
        snap = [e for e in _m._sort_strongest(enemies) if _m._is_wounded(e) or e.bleed > 0]
        if snap:
            for e in snap:
                if e.deff > 0:
                    eng._damage_unit(opp, e, 7, source_side=side, is_aoe=True)
        else:
            st = _m._strongest(enemies)
            if st is not None:
                eng._damage_unit(opp, st, 8, source_side=side)
            for e in [x for x in _m._sort_strongest(_m._living(eng, opp)) if not x.is_barrier][:2]:
                _m._apply_bleed(eng, opp, e, 3, side)
                _apply_blind(e, 1)
        _cel_restore_def(eng, side, u, 6)

    # === T7 Actives ===
    elif k == "tr_ce_551_solar_archon_coronation":
        full_others = sum(1 for c in _living_celestials(eng, side, exclude=u) if _is_full_def(c))
        for c in _living_celestials(eng, side):
            c.temp_atk_buff += 4
            c._tr_temp_pierce = True
        _cel_heal_leader(eng, side, 6)
        for e in list(_m._living(eng, opp)):
            eng._damage_unit(opp, e, 8, source_side=side, is_aoe=True)
            if e.deff > 0 and not e.is_barrier:
                _m._apply_burn(eng, opp, e, 4, 2, side)
        if full_others > 0 and not eng.done:
            eng._damage_commander(opp, min(6, full_others * 2), source_side=side)
    else:
        return False
    return True
