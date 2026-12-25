# -*- coding: utf-8 -*-
"""
Dedicated Tribe-Path Giants Mechanics (`tr_gi_*` — 43 cards, 91 unique ops) for Arena_Lab_V2.
Mirrored 1-to-1 by Unity `TribeMechanicsEngine.Giants.cs`.
"""
from __future__ import annotations
from typing import Any, Dict, List, Optional
from .card_model import BOARD_SLOTS, MonsterUnit
from . import mon_mechanics as _m

TRIBE_GIANTS = 6


def _is_giant(u: Optional[MonsterUnit]) -> bool:
    return bool(u is not None and u.deff > 0 and u.tribe == TRIBE_GIANTS)


def _living_giants(eng: Any, side: int, exclude: Optional[MonsterUnit] = None) -> List[MonsterUnit]:
    return [u for u in _m._living(eng, side) if u.tribe == TRIBE_GIANTS and u is not exclude]


def _highest_def_giant(eng: Any, side: int, exclude: Optional[MonsterUnit] = None) -> Optional[MonsterUnit]:
    gs = _living_giants(eng, side, exclude=exclude)
    if not gs:
        return None
    return max(gs, key=lambda x: (x.deff, x.atk, -x.slot))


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
    if u is None or u.deff <= 0 or amt <= 0:
        return
    u.max_def += amt
    u.deff += amt
    u._tr_gi_temp_def_next = int(getattr(u, "_tr_gi_temp_def_next", 0)) + amt


def _add_perm_def_capped(u: MonsterUnit, attr: str, add: int, cap: int) -> None:
    gained = int(getattr(u, attr, 0))
    if gained < cap:
        d = min(add, cap - gained)
        u.max_def += d
        u.deff += d
        setattr(u, attr, gained + d)


def _add_perm_atk_capped(u: MonsterUnit, attr: str, add: int, cap: int) -> None:
    gained = int(getattr(u, attr, 0))
    if gained < cap:
        d = min(add, cap - gained)
        u.atk += d
        setattr(u, attr, gained + d)


def gi_on_summon(eng: Any, side: int, u: MonsterUnit) -> None:
    if u.is_silenced():
        return
    opp = 1 - side
    enemies = _m._living(eng, opp)
    for pa in u.passives:
        k = pa.get("kind")
        # Static traits
        if k in ("tr_gi_1448_sand_colossus_wall", "tr_gi_835_thunder_treant_bulwark",
                 "tr_gi_1095_siege_fortress_hull", "tr_gi_550_molten_bastion_hull",
                 "tr_gi_1241_dawn_titan_monolith", "tr_gi_854_storm_fortress_bulwark",
                 "tr_gi_751_world_root_titan"):
            u.taunt = True
        if k in ("tr_gi_827_rune_golem_capacitor", "tr_gi_698_rune_moss_carapace",
                 "tr_gi_898_crystal_golem_chill", "tr_gi_1166_primordial_dread_weight",
                 "tr_gi_751_world_root_titan"):
            u.spell_immune = True
        if k in ("tr_gi_1198_cyclops_gaze_pierce", "tr_gi_747_cyclops_canopy_trample",
                 "tr_gi_646_tidal_cyclops_breaker", "tr_gi_935_frost_armor_shatter",
                 "tr_gi_1057_fortress_breaker_cleave"):
            u.bypass_pct = max(u.bypass_pct, 100)
        if k in ("tr_gi_513_four_arm_magma_cleave", "tr_gi_1185_radiant_arms_cleave",
                 "tr_gi_1363_tempest_plate_colossus", "tr_gi_1057_fortress_breaker_cleave",
                 "tr_gi_1460_six_arm_dune_reaper"):
            u.cleave_pct = max(u.cleave_pct, 40)

        # On Summon triggers
        if k == "tr_gi_1174_dawn_troll_glare":
            nb = [e for e in _m._sort_strongest(enemies) if not e.is_barrier]
            if nb:
                _apply_blind(nb[0], 1)
            opp_u = _m._opp_unit(eng, opp, u.slot)
            if opp_u is not None and not opp_u.is_barrier:
                _apply_weaken(opp_u, 2)
            elif nb:
                _apply_weaken(nb[0], 2)
        elif k == "tr_gi_1198_cyclops_gaze_pierce":
            opp_u = _m._opp_unit(eng, opp, u.slot)
            if opp_u is not None and not opp_u.is_barrier:
                _m._apply_vulnerable(eng, opp, opp_u, 1)
            else:
                nb = [e for e in _m._sort_strongest(enemies) if not e.is_barrier]
                if nb:
                    _m._apply_vulnerable(eng, opp, nb[0], 1)
        elif k == "tr_gi_1317_gale_cyclops_shove":
            opp_u = _m._opp_unit(eng, opp, u.slot)
            tgt = opp_u if (opp_u is not None and not opp_u.is_barrier and opp_u.rooted <= 0) else None
            if tgt is None:
                mov = [e for e in _m._sort_strongest(enemies) if not e.is_barrier and e.rooted <= 0]
                tgt = mov[0] if mov else None
            if tgt is not None:
                _m._push_adj_left_first(eng, opp, tgt)
                eng._damage_unit(opp, tgt, 2, source_side=side)
        elif k == "tr_gi_577_tide_treant_undermine":
            nb = [e for e in _m._sort_strongest(enemies) if not e.is_barrier]
            if nb:
                _apply_weaken(nb[0], 2)
            _m._lock_leftmost_empty_lane(eng, opp, 1)
        elif k == "tr_gi_725_canopy_treant_ambush":
            u.stealth_turns = max(u.stealth_turns, 2)
        elif k == "tr_gi_944_frost_cyclops_sight":
            if any(e.frozen > 0 or _m._is_weakened(e) or e.vulnerable_turns > 0 for e in enemies):
                u.haste = True
                u.can_attack = True
        elif k == "tr_gi_511_ember_cyclops_ambush":
            if any(e.burn > 0 or _m._is_wounded(e) for e in enemies):
                u.haste = True
                u.can_attack = True
        elif k == "tr_gi_714_six_arm_stalker_ambush":
            u.stealth_turns = max(u.stealth_turns, 2)
        elif k == "tr_gi_954_frost_monolith_lockdown":
            _m._lock_leftmost_empty_lane(eng, opp, 2)
            for e in [x for x in _m._sort_strongest(enemies) if not x.is_barrier][:2]:
                _apply_weaken(e, 3)
        elif k == "tr_gi_1275_sky_ram_ambush":
            if _m._opp_lane_empty(eng, opp, u.slot) or any(e.is_barrier or e.taunt for e in enemies):
                u.haste = True
                u.can_attack = True
        elif k == "tr_gi_1070_tectonic_sovereign_aura":
            _m._lock_leftmost_empty_lane(eng, opp, 2)
            for g in _living_giants(eng, side, exclude=u):
                g.temp_atk_buff += 4
                g._tr_temp_pierce = True


def gi_on_turn_start(eng: Any, side: int) -> None:
    opp = 1 - side
    for u in list(_m._living(eng, side)):
        if eng.done or u.deff <= 0:
            continue
        if bool(getattr(u, "_tr_gi_temp_taunt", False)):
            u._tr_gi_temp_taunt = False
            if not any(pa.get("kind") in (
                "tr_gi_1448_sand_colossus_wall", "tr_gi_835_thunder_treant_bulwark",
                "tr_gi_1095_siege_fortress_hull", "tr_gi_550_molten_bastion_hull",
                "tr_gi_1241_dawn_titan_monolith", "tr_gi_854_storm_fortress_bulwark",
                "tr_gi_751_world_root_titan"
            ) for pa in u.passives):
                u.taunt = False
        tdn = int(getattr(u, "_tr_gi_temp_def_next", 0))
        if tdn > 0:
            u._tr_gi_temp_def_next = 0
            u.max_def = max(1, u.max_def - tdn)
            u.deff = min(u.deff, u.max_def)
        tan = int(getattr(u, "_tr_gi_temp_atk_next", 0))
        if tan > 0:
            u._tr_gi_temp_atk_next = 0
            u.temp_atk_buff += tan

        if u.is_silenced():
            continue
        for pa in u.passives:
            k = pa.get("kind")
            if k == "tr_gi_1317_titan_path_beacon":
                if _m._once_turn(u, "tr_gi_1317_p2", eng.turn):
                    big = _highest_def_giant(eng, side, exclude=u)
                    if big is not None:
                        big.temp_atk_buff += 2
                        _grant_temp_def_next(big, 2)
                        if big.tier >= 4:
                            big._mon_temp_ev = max(int(getattr(big, "_mon_temp_ev", 0)), 15)
            elif k == "tr_gi_592_marsh_troll_tide_draw":
                others = _living_giants(eng, side, exclude=u)
                if any(g.deff >= 20 or g.tier >= 4 for g in others) and _m._once_turn(u, "tr_gi_592_p1", eng.turn):
                    wounded = [g for g in _living_giants(eng, side) if _m._is_wounded(g)]
                    if wounded:
                        _m._restore_def(eng, side, _m._weakest(wounded), 4)
                    eng._heal_commander_with_hooks(side, 3)
                    if len(_m._living(eng, side)) <= 3:
                        last_d = int(getattr(u, "_tr_gi_592_last_draw_turn", -99))
                        if eng.turn - last_d >= 2:
                            u._tr_gi_592_last_draw_turn = eng.turn
                            eng._draw_card(side, check_deckout=False)
            elif k == "tr_gi_991_crag_ogre_tremor":
                if any(t > 0 for t in eng.players[opp].lane_locked_turns) and _m._once_turn(u, "tr_gi_991_p1", eng.turn):
                    st = _m._strongest(_m._living(eng, opp))
                    if st is not None:
                        eng._damage_unit(opp, st, 3, source_side=side)
                    _add_perm_def_capped(u, "_tr_gi_991_def_gained", 2, 4)
            elif k == "tr_gi_898_crystal_golem_chill":
                if _m._once_turn(u, "tr_gi_898_p1", eng.turn):
                    enemies = _m._living(eng, opp)
                    nb = [e for e in _m._sort_strongest(enemies) if not e.is_barrier]
                    if nb and u.deff > nb[0].deff:
                        if nb[0].frozen <= 0:
                            _apply_freeze(nb[0], 1)
                        else:
                            _apply_weaken(nb[0], 3)
                        st = _m._strongest(enemies)
                        if st is not None:
                            eng._damage_unit(opp, st, 3, source_side=side)
            elif k == "tr_gi_1166_primordial_dread_weight":
                if _m._once_turn(u, "tr_gi_1166_p1", eng.turn):
                    enemies = _m._living(eng, opp)
                    nb = [e for e in _m._sort_strongest(enemies) if not e.is_barrier]
                    if nb:
                        _apply_weaken(nb[0], 3)
                        _apply_anti_heal(nb[0], 2)
                        if enemies and all(u.deff > e.deff for e in enemies):
                            _m._apply_vulnerable(eng, opp, nb[0], 2)
            elif k == "tr_gi_1031_mountain_plate_command":
                if len(_m._living(eng, side)) <= 3 and _m._once_turn(u, "tr_gi_1031_p1", eng.turn):
                    for g in _living_giants(eng, side):
                        g.temp_atk_buff += 3
                        _grant_temp_def_next(g, 4)


def gi_on_turn_end_pre_burn(eng: Any, side: int) -> None:
    opp = 1 - side
    for u in list(_m._living(eng, side)):
        if eng.done or u.deff <= 0 or u.is_silenced():
            continue
        for pa in u.passives:
            k = pa.get("kind")
            if k == "tr_gi_1174_dawn_troll_glare":
                if _m._once_turn(u, "tr_gi_1174_eot", eng.turn):
                    st = _m._strongest(_m._living(eng, opp))
                    if st is not None and u.deff > st.deff:
                        eng._damage_unit(opp, st, 2, source_side=side)
            elif k == "tr_gi_698_golem_vital_pulse":
                if len(_m._living(eng, side)) <= 3 and _m._once_turn(u, "tr_gi_698_eot", eng.turn):
                    wounded = [g for g in _living_giants(eng, side) if _m._is_wounded(g)]
                    if wounded:
                        _m._restore_def(eng, side, _m._weakest(wounded), 4)
                    nb = [e for e in _m._sort_strongest(_m._living(eng, opp)) if not e.is_barrier]
                    if nb:
                        _m._apply_poison(eng, opp, nb[0], 3, side)
            elif k == "tr_gi_1095_battering_ram_toll":
                if u.deff * 2 > u.max_def and _m._once_turn(u, "tr_gi_1095_eot", eng.turn):
                    eng._damage_commander(opp, 3, source_side=side)
                    st = _m._strongest(_m._living(eng, opp))
                    if st is not None and not eng.done:
                        eng._damage_unit(opp, st, 3, source_side=side)
            elif k == "tr_gi_550_furnace_weight_surge":
                if len(_m._living(eng, side)) <= 3 and _m._once_turn(u, "tr_gi_550_eot", eng.turn):
                    _m._restore_def(eng, side, u, 4)
                    st = _m._strongest(_m._living(eng, opp))
                    if st is not None:
                        eng._damage_unit(opp, st, 3, source_side=side)
            elif k == "tr_gi_1241_dawn_titan_monolith":
                if u.deff * 2 > u.max_def and _m._once_turn(u, "tr_gi_1241_eot", eng.turn):
                    _m._restore_def(eng, side, u, 5)
                    nb = [e for e in _m._sort_strongest(_m._living(eng, opp)) if not e.is_barrier]
                    if nb:
                        _apply_blind(nb[0], 1)
                    others = _living_giants(eng, side, exclude=u)
                    targets = others if others else [u]
                    for g in targets:
                        g._tr_gi_temp_atk_next = int(getattr(g, "_tr_gi_temp_atk_next", 0)) + 3
            elif k == "tr_gi_1070_colossal_weight_law":
                locked = sum(1 for t in eng.players[opp].lane_locked_turns if t > 0)
                if locked >= 1 and _m._once_turn(u, "tr_gi_1070_eot", eng.turn):
                    big = _highest_def_giant(eng, side)
                    if big is not None:
                        _add_perm_atk_capped(big, "_tr_gi_1070_atk_gained", min(4, locked * 2), 6)
                    st = _m._strongest(_m._living(eng, opp))
                    if st is not None:
                        eng._damage_unit(opp, st, 4, source_side=side)


def gi_attack_bonus_dmg(eng: Any, side: int, attacker: MonsterUnit, defender: MonsterUnit) -> int:
    if attacker.is_silenced():
        return 0
    p = eng.players[side]
    opp = 1 - side
    bonus = 0

    # #1115 P1: First qualifying attack by another ally Giant vs Weaken/Vulnerable/Anti-Heal
    if _is_giant(attacker) and (_m._is_weakened(defender) or defender.vulnerable_turns > 0 or defender.anti_heal_turns > 0):
        for ally in _m._living(eng, side):
            if ally is attacker or ally.is_silenced():
                continue
            if any(pa.get("kind") == "tr_gi_1115_iron_dread_aura" for pa in ally.passives):
                if _m._once_turn(ally, "tr_gi_1115_p1", eng.turn):
                    bonus += 3
                    eng._heal_commander_with_hooks(side, 2)

    # Pre-hit snapshots
    attacker._tr_gi_pre_727 = bool(defender.is_barrier or defender.taunt or attacker.deff > defender.deff)
    attacker._tr_gi_pre_1135 = bool(defender.is_barrier or defender.taunt or _m._has_dr(eng, opp, defender))
    attacker._tr_gi_pre_725 = bool(defender.rooted > 0 or defender.deff > attacker.deff)
    attacker._tr_gi_pre_513 = bool(len(_m._living(eng, opp)) >= 3)
    attacker._tr_gi_pre_1185 = bool(attacker.deff > defender.deff or defender.blind_turns > 0 or defender.vulnerable_turns > 0)
    attacker._tr_gi_pre_714 = bool(attacker.stealth_turns > 0 or defender.poison > 0 or defender.rooted > 0)
    attacker._tr_gi_pre_1363 = bool(len(_m._living(eng, side)) <= 3 or attacker.deff > defender.deff)
    attacker._tr_gi_pre_1166 = bool(_m._is_weakened(defender) or defender.anti_heal_turns > 0 or defender.vulnerable_turns > 0)
    attacker._tr_gi_pre_1460 = bool(_m._is_wounded(defender) or defender.bleed > 0)

    for pa in attacker.passives:
        k = pa.get("kind")
        if k == "tr_gi_727_briar_ogre_trample":
            if attacker._tr_gi_pre_727 and _m._once_turn(attacker, "tr_gi_727_p1_b", eng.turn):
                bonus += 3
        elif k == "tr_gi_1135_dread_ogre_breaker":
            if attacker._tr_gi_pre_1135 and _m._once_turn(attacker, "tr_gi_1135_p1_b", eng.turn):
                bonus += 4
        elif k == "tr_gi_1198_colossus_focus_strike":
            if (defender.vulnerable_turns > 0 or defender.blind_turns > 0) and _m._once_turn(attacker, "tr_gi_1198_p2_b", eng.turn):
                bonus += 3
        elif k == "tr_gi_725_canopy_treant_ambush":
            if attacker._tr_gi_pre_725 and _m._once_turn(attacker, "tr_gi_725_p1_b", eng.turn):
                bonus += 4
        elif k == "tr_gi_747_cyclops_canopy_trample":
            if (attacker.deff > defender.deff or defender.is_barrier) and _m._once_turn(attacker, "tr_gi_747_p1_b", eng.turn):
                bonus += 3
        elif k == "tr_gi_944_shatter_eye_finisher":
            if (defender.frozen > 0 or _m._is_weakened(defender) or defender.vulnerable_turns > 0) and _m._once_turn(attacker, "tr_gi_944_p2_b", eng.turn):
                bonus += 4
        elif k == "tr_gi_511_ember_cyclops_ambush":
            if (defender.burn > 0 or _m._is_wounded(defender)) and _m._once_turn(attacker, "tr_gi_511_p1_b", eng.turn):
                bonus += 4
        elif k == "tr_gi_513_four_arm_magma_cleave":
            if attacker._tr_gi_pre_513 and _m._once_turn(attacker, "tr_gi_513_p1_b", eng.turn):
                bonus += 4
        elif k == "tr_gi_646_tidal_cyclops_breaker":
            if (len(p.hand) >= 4 or len(eng.players[opp].hand) <= 2) and _m._once_turn(attacker, "tr_gi_646_p1_b", eng.turn):
                bonus += 4
        elif k == "tr_gi_1185_radiant_arms_cleave":
            if attacker._tr_gi_pre_1185 and _m._once_turn(attacker, "tr_gi_1185_p1_b", eng.turn):
                bonus += 4
        elif k == "tr_gi_714_six_arm_stalker_ambush":
            if attacker._tr_gi_pre_714 and _m._once_turn(attacker, "tr_gi_714_p1_b", eng.turn):
                bonus += 5
        elif k == "tr_gi_935_frost_armor_shatter":
            if (defender.frozen > 0 or _m._is_weakened(defender) or defender.disarm_turns > 0) and _m._once_turn(attacker, "tr_gi_935_p1_b", eng.turn):
                bonus += 5
        elif k == "tr_gi_1275_gale_siege_breach":
            if (_m._opp_lane_empty(eng, opp, attacker.slot) or defender.is_barrier or defender.taunt) and _m._once_turn(attacker, "tr_gi_1275_p2_b", eng.turn):
                bonus += 5
        elif k == "tr_gi_1363_tempest_plate_colossus":
            if attacker._tr_gi_pre_1363 and _m._once_turn(attacker, "tr_gi_1363_p1_b", eng.turn):
                bonus += 5
        elif k == "tr_gi_1057_fortress_breaker_cleave":
            if (defender.is_barrier or defender.taunt or _m._has_dr(eng, opp, defender) or attacker.deff > defender.deff) and _m._once_turn(attacker, "tr_gi_1057_p1_b", eng.turn):
                bonus += 5
        elif k == "tr_gi_1166_titan_dominion_crush":
            if attacker._tr_gi_pre_1166 and _m._once_turn(attacker, "tr_gi_1166_p2_b", eng.turn):
                bonus += 5
        elif k == "tr_gi_1460_six_arm_dune_reaper":
            if attacker._tr_gi_pre_1460 and _m._once_turn(attacker, "tr_gi_1460_p1_b", eng.turn):
                bonus += 5
    return bonus


def gi_on_attack_after(eng: Any, side: int, attacker: MonsterUnit, defender: MonsterUnit) -> None:
    if attacker.is_silenced():
        return
    opp = 1 - side
    for pa in attacker.passives:
        k = pa.get("kind")
        if k == "tr_gi_727_briar_ogre_trample":
            if defender.deff > 0 and bool(getattr(attacker, "_tr_gi_pre_727", False)) and _m._once_turn(attacker, "tr_gi_727_p1_a", eng.turn):
                _m._apply_poison(eng, opp, defender, 3, side)
        elif k == "tr_gi_1135_dread_ogre_breaker":
            if defender.deff > 0 and bool(getattr(attacker, "_tr_gi_pre_1135", False)) and _m._once_turn(attacker, "tr_gi_1135_p1_a", eng.turn):
                _apply_anti_heal(defender, 2)
        elif k == "tr_gi_725_canopy_treant_ambush":
            if defender.deff > 0 and bool(getattr(attacker, "_tr_gi_pre_725", False)) and _m._once_turn(attacker, "tr_gi_725_p1_a", eng.turn):
                _apply_root(defender, 1)
        elif k == "tr_gi_513_four_arm_magma_cleave":
            if defender.deff > 0 and bool(getattr(attacker, "_tr_gi_pre_513", False)) and _m._once_turn(attacker, "tr_gi_513_p1_a", eng.turn):
                _m._apply_burn(eng, opp, defender, 4, 2, side)
        elif k == "tr_gi_1185_radiant_arms_cleave":
            if defender.deff > 0 and bool(getattr(attacker, "_tr_gi_pre_1185", False)) and _m._once_turn(attacker, "tr_gi_1185_p1_a", eng.turn):
                _apply_blind(defender, 1)
        elif k == "tr_gi_714_six_arm_stalker_ambush":
            if defender.deff > 0 and bool(getattr(attacker, "_tr_gi_pre_714", False)) and _m._once_turn(attacker, "tr_gi_714_p1_a", eng.turn):
                _m._apply_poison(eng, opp, defender, 4, side)
        elif k == "tr_gi_1363_tempest_plate_colossus":
            if defender.deff > 0 and bool(getattr(attacker, "_tr_gi_pre_1363", False)) and _m._once_turn(attacker, "tr_gi_1363_p1_a", eng.turn):
                _m._push_adj_left_first(eng, opp, defender)
        elif k == "tr_gi_1166_titan_dominion_crush":
            if bool(getattr(attacker, "_tr_gi_pre_1166", False)) and _m._once_turn(attacker, "tr_gi_1166_p2_h", eng.turn):
                eng._heal_commander_with_hooks(side, 4)
        elif k == "tr_gi_1460_six_arm_dune_reaper":
            if defender.deff > 0 and bool(getattr(attacker, "_tr_gi_pre_1460", False)) and _m._once_turn(attacker, "tr_gi_1460_p1_a", eng.turn):
                _m._apply_bleed(eng, opp, defender, 3, side)


def gi_get_combat_dmg_reduce(defender: MonsterUnit) -> int:
    if defender.is_silenced():
        return 0
    dr = 0
    for pa in defender.passives:
        k = pa.get("kind")
        if k in ("tr_gi_827_rune_golem_capacitor", "tr_gi_1115_iron_dread_aura",
                 "tr_gi_1448_sand_colossus_wall", "tr_gi_835_thunder_treant_bulwark",
                 "tr_gi_898_crystal_golem_chill", "tr_gi_1095_siege_fortress_hull",
                 "tr_gi_1282_gale_golem_bulwark", "tr_gi_935_glacial_plate_retort",
                 "tr_gi_1166_primordial_dread_weight", "tr_gi_1031_mountain_plate_command",
                 "tr_gi_1070_tectonic_sovereign_aura"):
            dr += 2
        elif k in ("tr_gi_550_molten_bastion_hull", "tr_gi_1241_dawn_titan_monolith",
                   "tr_gi_854_storm_fortress_bulwark", "tr_gi_751_world_root_titan"):
            dr += 3
    return dr


def gi_get_aoe_dmg_reduce(eng: Any, def_side: int, defender: MonsterUnit) -> int:
    if not _is_giant(defender):
        return 0
    for adj in _m._adj_units(eng, def_side, defender.slot):
        if adj.is_silenced():
            continue
        if any(pa.get("kind") in ("tr_gi_698_rune_moss_carapace", "tr_gi_854_lightning_siege_grid") for pa in adj.passives):
            return 3
    return 0


def gi_on_combat_defended(eng: Any, def_side: int, defender: MonsterUnit, atk_side: int, attacker: MonsterUnit, actual_dealt: int) -> None:
    if actual_dealt <= 0 or defender.deff <= 0 or defender.is_silenced():
        return
    for pa in defender.passives:
        k = pa.get("kind")
        if k == "tr_gi_827_rune_golem_capacitor":
            if _m._once_turn(defender, "tr_gi_827_p1", eng.turn):
                if attacker.deff > 0:
                    eng._damage_unit(atk_side, attacker, 4, source_side=def_side)
                _add_perm_atk_capped(defender, "_tr_gi_827_atk_gained", 2, 6)
        elif k == "tr_gi_1448_sand_colossus_wall":
            if attacker.deff > 0 and _m._once_turn(defender, "tr_gi_1448_p1", eng.turn):
                _m._apply_bleed(eng, atk_side, attacker, 3, def_side)
                if defender.deff > attacker.deff:
                    eng._damage_unit(atk_side, attacker, 3, source_side=def_side)
        elif k == "tr_gi_835_thunder_treant_bulwark":
            if _m._once_turn(defender, "tr_gi_835_p1", eng.turn):
                if attacker.deff > 0:
                    eng._damage_unit(atk_side, attacker, 4, source_side=def_side)
                    if attacker.deff > 0:
                        _apply_disarm(attacker, 1)
                others = [e for e in _m._living(eng, atk_side) if e is not attacker]
                if others:
                    eng._damage_unit(atk_side, _m._strongest(others), 3, source_side=def_side)
        elif k == "tr_gi_1095_siege_fortress_hull":
            if attacker.deff > 0 and _m._once_turn(defender, "tr_gi_1095_p1", eng.turn):
                _apply_anti_heal(attacker, 2)
                _apply_weaken(attacker, 2)
        elif k == "tr_gi_1282_wind_pillar_deflect":
            if _m._once_turn(defender, "tr_gi_1282_p2", eng.turn):
                if attacker.deff > 0:
                    eng._damage_unit(atk_side, attacker, 3, source_side=def_side, is_dot=True)
                big = _highest_def_giant(eng, def_side, exclude=defender)
                if big is not None:
                    big._mon_temp_ev = max(int(getattr(big, "_mon_temp_ev", 0)), 15)
        elif k == "tr_gi_935_glacial_plate_retort":
            if attacker.deff > 0 and _m._once_turn(defender, "tr_gi_935_p2", eng.turn):
                _apply_weaken(attacker, 3)
                eng._damage_unit(atk_side, attacker, 3, source_side=def_side)
        elif k == "tr_gi_550_molten_bastion_hull":
            if attacker.deff > 0 and _m._once_turn(defender, "tr_gi_550_p1", eng.turn):
                eng._damage_unit(atk_side, attacker, 3, source_side=def_side, is_dot=True)
                if attacker.deff > 0:
                    _m._apply_burn(eng, atk_side, attacker, 4, 2, def_side)
        elif k == "tr_gi_854_storm_fortress_bulwark":
            if attacker.deff > 0 and _m._once_turn(defender, "tr_gi_854_p1", eng.turn):
                eng._damage_unit(atk_side, attacker, 5, source_side=def_side)
                if attacker.deff > 0:
                    if _m._has_active_skill(attacker):
                        _apply_skill_lock(attacker, 1)
                    else:
                        _apply_disarm(attacker, 1)
        elif k == "tr_gi_751_world_root_titan":
            if _m._once_turn(defender, "tr_gi_751_p1", eng.turn):
                if attacker.deff > 0:
                    _apply_root(attacker, 1)
                    _m._apply_poison(eng, atk_side, attacker, 4, def_side)
                _add_perm_atk_capped(defender, "_tr_gi_751_atk_gained", 3, 9)


def gi_get_evasion_bonus(u: MonsterUnit) -> int:
    if u.is_silenced():
        return 0
    ev = 0
    for pa in u.passives:
        k = pa.get("kind")
        if k == "tr_gi_1282_gale_golem_bulwark":
            ev += 20
        elif k == "tr_gi_1363_tempest_plate_colossus":
            ev += 15
    return ev


def gi_on_evade(eng: Any, def_side: int, evader: MonsterUnit, atk_side: int, attacker: Optional[MonsterUnit]) -> None:
    if evader.is_silenced():
        return
    for pa in evader.passives:
        if pa.get("kind") == "tr_gi_1282_gale_golem_bulwark" and _m._once_turn(evader, "tr_gi_1282_p1", eng.turn):
            if attacker is not None and attacker.deff > 0:
                if not attacker.is_barrier and attacker.rooted <= 0:
                    _m._push_adj_left_first(eng, atk_side, attacker)
                eng._damage_unit(atk_side, attacker, 4, source_side=def_side)


def gi_on_unit_death(eng: Any, owner_side: int, u: MonsterUnit, killer_side: int, killer_unit: Optional[MonsterUnit]) -> None:
    if killer_unit is None or killer_unit.deff <= 0 or killer_unit.is_silenced() or killer_side == owner_side:
        return
    # Actual monster kill only (non-Barrier!) for all Giants combat-kill passives
    if u.is_barrier:
        return
    for pa in killer_unit.passives:
        k = pa.get("kind")
        if k == "tr_gi_1135_heavy_club_shockwave":
            if _m._once_turn(killer_unit, "tr_gi_1135_kill", eng.turn):
                rem = [e for e in _m._living(eng, owner_side) if e is not u]
                if rem:
                    eng._damage_unit(owner_side, _m._strongest(rem), 3, source_side=killer_side)
                _add_perm_def_capped(killer_unit, "_tr_gi_1135_def_gained", 2, 4)
        elif k == "tr_gi_1198_colossus_focus_strike":
            if _m._once_turn(killer_unit, "tr_gi_1198_kill", eng.turn):
                big = _highest_def_giant(eng, killer_side, exclude=killer_unit) or killer_unit
                big.temp_atk_buff += 2
        elif k == "tr_gi_747_boulder_eye_shockwave":
            if _m._once_turn(killer_unit, "tr_gi_747_kill", eng.turn):
                rem = [e for e in _m._sort_strongest(_m._living(eng, owner_side)) if e is not u and not e.is_barrier]
                if rem:
                    _m._apply_poison(eng, owner_side, rem[0], 3, killer_side)
                    _m._push_adj_left_first(eng, owner_side, rem[0])
        elif k == "tr_gi_944_shatter_eye_finisher":
            if _m._once_turn(killer_unit, "tr_gi_944_kill", eng.turn):
                eng._damage_commander(owner_side, 3, source_side=killer_side)
        elif k == "tr_gi_511_ember_cyclops_ambush":
            if _m._once_turn(killer_unit, "tr_gi_511_kill", eng.turn):
                rem = [e for e in _m._living(eng, owner_side) if e is not u]
                if rem:
                    st = _m._strongest(rem)
                    eng._damage_unit(owner_side, st, 4, source_side=killer_side)
                    if st.deff > 0:
                        _m._apply_burn(eng, owner_side, st, 3, 2, killer_side)
        elif k == "tr_gi_513_deep_forge_overwhelm":
            if _m._once_turn(killer_unit, "tr_gi_513_kill", eng.turn):
                _add_perm_atk_capped(killer_unit, "_tr_gi_513_atk_gained", 3, 6)
        elif k == "tr_gi_646_surge_gaze_draw":
            if _m._once_turn(killer_unit, "tr_gi_646_kill", eng.turn):
                last_d = int(getattr(killer_unit, "_tr_gi_646_last_draw_turn", -99))
                if eng.turn - last_d >= 2:
                    killer_unit._tr_gi_646_last_draw_turn = eng.turn
                    eng._draw_card(killer_side, check_deckout=False)
                _m._restore_def(eng, killer_side, killer_unit, 3)
        elif k == "tr_gi_935_frost_armor_shatter":
            if _m._once_turn(killer_unit, "tr_gi_935_kill", eng.turn):
                rem = [e for e in _m._sort_strongest(_m._living(eng, owner_side)) if e is not u and not e.is_barrier and e.frozen <= 0]
                if rem:
                    _apply_freeze(rem[0], 1)
        elif k == "tr_gi_1275_gale_siege_breach":
            if _m._once_turn(killer_unit, "tr_gi_1275_kill", eng.turn):
                eng._damage_commander(owner_side, 4, source_side=killer_side)


def gi_execute_active(eng: Any, side: int, u: MonsterUnit, op: Dict[str, Any], target_slot: int = -1) -> bool:
    k = str(op.get("kind", ""))
    if not k.startswith("tr_gi_"):
        return False
    opp = 1 - side
    enemies = _m._living(eng, opp)

    # === T1 Actives ===
    if k == "tr_gi_490_ogre_hearth_stoke":
        ally = _highest_def_giant(eng, side, exclude=u) or u
        pre_ally_def = ally.deff
        st = _m._strongest(enemies)
        pre_cond = (ally.tier >= 4) or (st is not None and pre_ally_def > st.deff)
        ally.temp_atk_buff += 3
        _m._apply_temp_def(ally, 3)
        if st is not None:
            eng._damage_unit(opp, st, 3, source_side=side)
            if pre_cond and st.deff > 0 and not st.is_barrier:
                _m._apply_burn(eng, opp, st, 3, 2, side)
    elif k == "tr_gi_727_troll_club_smash":
        st = _m._strongest(enemies)
        if st is not None:
            pre = st.is_barrier or st.taunt or st.rooted > 0
            eng._damage_unit(opp, st, 6 if pre else 4, source_side=side)
            if st.deff > 0:
                _apply_root(st, 1)
    elif k == "tr_gi_1184_living_monolith_stand":
        u.taunt = True
        u._tr_gi_temp_taunt = True
        _grant_temp_def_next(u, 5)
        if len(_m._living(eng, side)) <= 3:
            _m._restore_def(eng, side, u, 3)
            nb = [e for e in _m._sort_strongest(enemies) if not e.is_barrier]
            if nb:
                _apply_weaken(nb[0], 2)

    # === T2 Actives ===
    elif k == "tr_gi_577_monolith_undertow_heave":
        cands = [e for e in enemies if not e.is_barrier and e.rooted <= 0 and e.tier <= 2]
        bounced = False
        if cands:
            cands.sort(key=lambda x: (x.tier, x.atk + x.deff, x.card_id))
            bounced = _m._bounce_enemy(eng, side, opp, cands[0])
        if not bounced:
            st = _m._strongest(enemies)
            if st is not None:
                eng._damage_unit(opp, st, 5, source_side=side)
            eng.players[opp].locked_mana_next = min(3, eng.players[opp].locked_mana_next + 1)
    elif k == "tr_gi_725_strangler_root_snap":
        wk = _m._weakest(enemies)
        if wk is not None:
            pre = wk.rooted > 0 or wk.poison > 0
            eng._damage_unit(opp, wk, 9 if pre else 6, source_side=side)
            if wk.deff <= 0:
                _add_perm_def_capped(u, "_tr_gi_725_def_gained", 2, 4)
    elif k == "tr_gi_747_timber_boulder_hurl":
        st = _m._strongest(enemies)
        if st is not None:
            pre = st.is_barrier or st.taunt
            eng._damage_unit(opp, st, 9 if pre else 6, source_side=side)
            if st.deff > 0:
                _apply_weaken(st, 2)
    elif k == "tr_gi_791_storm_giant_thunderclap":
        pre_ge3 = len(enemies) >= 3
        top2 = _m._sort_strongest(enemies)[:2]
        surv = []
        for e in top2:
            eng._damage_unit(opp, e, 4, source_side=side)
            if e.deff > 0 and not e.is_barrier:
                surv.append(e)
        with_sk = [e for e in _m._sort_strongest(surv) if _m._has_active_skill(e)]
        if with_sk:
            _apply_skill_lock(with_sk[0], 1)
        elif surv:
            _apply_disarm(_m._strongest(surv), 1)
        if pre_ge3 and not eng.done:
            eng._damage_commander(opp, 3, source_side=side)
    elif k == "tr_gi_944_glacial_spear_toss":
        wk = _m._weakest(enemies)
        if wk is not None:
            eng._damage_unit(opp, wk, 6, source_side=side)
            if wk.deff > 0:
                _apply_weaken(wk, 2)
            else:
                frz = [e for e in _m._sort_strongest(_m._living(eng, opp)) if not e.is_barrier and e.frozen <= 0]
                if frz:
                    _apply_freeze(frz[0], 1)
    elif k == "tr_gi_991_fissure_stomp_lock":
        _m._lock_leftmost_empty_lane(eng, opp, 2)
        st = _m._strongest(enemies)
        if st is not None:
            eng._damage_unit(opp, st, 5, source_side=side)
            if st.deff > 0:
                _apply_root(st, 1)
    elif k == "tr_gi_1115_armored_dread_mark":
        nb = [e for e in _m._sort_strongest(enemies) if not e.is_barrier]
        if nb:
            _m._apply_vulnerable(eng, opp, nb[0], 2)
            _apply_anti_heal(nb[0], 2)
        st = _m._strongest(enemies)
        if st is not None:
            eng._damage_unit(opp, st, 4, source_side=side)
        _grant_temp_def_next(u, 4)
    elif k == "tr_gi_1448_dune_quake_slam":
        top2 = _m._sort_strongest(enemies)[:2]
        for e in top2:
            pre = _m._is_wounded(e) or e.bleed > 0
            eng._damage_unit(opp, e, 7 if pre else 5, source_side=side)
        _grant_temp_def_next(u, 4)

    # === T3 Actives ===
    elif k == "tr_gi_513_multi_arm_cinder_sweep":
        top2 = _m._sort_strongest(enemies)[:2]
        surv = []
        for e in top2:
            eng._damage_unit(opp, e, 5, source_side=side)
            if e.deff > 0 and not e.is_barrier and e.rooted <= 0:
                surv.append(e)
        if surv:
            _m._push_adj_left_first(eng, opp, _m._strongest(surv))
    elif k == "tr_gi_646_abyssal_boulder_wave":
        st = _m._strongest(enemies)
        if st is not None:
            eng._damage_unit(opp, st, 6, source_side=side)
            if st.deff > 0:
                _m._strip_one_positive_buff(st)
        opp_u = _m._opp_unit(eng, opp, u.slot)
        if opp_u is not None and not opp_u.is_barrier and opp_u.rooted <= 0:
            _m._push_adj_left_first(eng, opp, opp_u)
    elif k == "tr_gi_698_rune_bark_fortify":
        deb_others = [g for g in _living_giants(eng, side, exclude=u) if _has_any_debuff(g)]
        if deb_others:
            tgt_c = max(deb_others, key=lambda x: (x.deff, x.atk, -x.slot))
            _m._cleanse_one_with_hooks(eng, side, tgt_c)
        elif _has_any_debuff(u):
            _m._cleanse_one_with_hooks(eng, side, u)
        big = _highest_def_giant(eng, side) or u
        _grant_temp_def_next(big, 5)
        big._tr_temp_pierce = True
    elif k == "tr_gi_1095_dread_siege_barrage":
        st = _m._strongest(enemies)
        if st is not None:
            pre = st.is_barrier or st.taunt or st.anti_heal_turns > 0
            eng._damage_unit(opp, st, 9 if pre else 6, source_side=side)
        _grant_temp_def_next(u, 5)
    elif k == "tr_gi_1185_six_arm_halo_slam":
        top2 = _m._sort_strongest(enemies)[:2]
        surv = []
        for e in top2:
            eng._damage_unit(opp, e, 5, source_side=side)
            if e.deff > 0:
                surv.append(e)
        if surv:
            _m._apply_vulnerable(eng, opp, _m._strongest(surv), 1)
        eng._heal_commander_with_hooks(side, 4)

    # === T4 Actives ===
    elif k == "tr_gi_634_deep_tide_bulwark":
        u.taunt = True
        u._tr_gi_temp_taunt = True
        _grant_temp_def_next(u, 6)
        _m._restore_def(eng, side, u, 5)
        for e in [x for x in _m._sort_strongest(enemies) if not x.is_barrier][:2]:
            _apply_weaken(e, 3)
    elif k == "tr_gi_634_abyssal_undertow_crush":
        cands = [e for e in enemies if not e.is_barrier and e.rooted <= 0 and e.tier <= 3]
        bounced = False
        if cands:
            cands.sort(key=lambda x: (x.tier, x.atk + x.deff, x.card_id))
            bounced = _m._bounce_enemy(eng, side, opp, cands[0])
        if bounced:
            st = _m._strongest(_m._living(eng, opp))
            if st is not None:
                eng._damage_unit(opp, st, 6, source_side=side)
        else:
            for e in _m._sort_strongest(enemies)[:2]:
                eng._damage_unit(opp, e, 6, source_side=side)
            last_d = int(getattr(u, "_tr_gi_634_last_draw_turn", -99))
            if eng.turn - last_d >= 2:
                u._tr_gi_634_last_draw_turn = eng.turn
                eng._draw_card(side, check_deckout=False)
    elif k == "tr_gi_714_entangling_arms_snare":
        nb = [e for e in _m._sort_strongest(enemies) if not e.is_barrier]
        if nb:
            _apply_root(nb[0], 2)
            _m._apply_poison(eng, opp, nb[0], 4, side)
        st = _m._strongest(enemies)
        if st is not None:
            eng._damage_unit(opp, st, 6, source_side=side)
    elif k == "tr_gi_714_canopy_colossus_execute":
        wk = _m._weakest(enemies)
        if wk is not None:
            pre = wk.poison > 0 or wk.rooted > 0 or _m._is_wounded(wk)
            eng._damage_unit(opp, wk, 14 if pre else 10, source_side=side)
            if wk.deff <= 0:
                u.stealth_turns = max(u.stealth_turns, 2)
                eng._heal_commander_with_hooks(side, 4)
    elif k == "tr_gi_935_blizzard_colossus_cleave":
        top2 = _m._sort_strongest(enemies)[:2]
        pre_fw = sum(1 for e in top2 if e.frozen > 0 or _m._is_weakened(e))
        for e in top2:
            eng._damage_unit(opp, e, 6, source_side=side)
        if pre_fw > 0 and not eng.done:
            eng._damage_commander(opp, min(6, pre_fw * 3), source_side=side)
    elif k == "tr_gi_954_permafrost_root_seal":
        frz = [e for e in _m._sort_strongest(enemies) if not e.is_barrier and e.frozen <= 0]
        if frz:
            _apply_freeze(frz[0], 1)
        else:
            st = _m._strongest(enemies)
            if st is not None:
                eng._damage_unit(opp, st, 6, source_side=side)
        _m._lock_leftmost_empty_lane(eng, opp, 1)
    elif k == "tr_gi_954_winter_bough_shatter":
        snap = [e for e in _m._sort_strongest(enemies) if e.frozen > 0 or _m._is_weakened(e) or e.rooted > 0][:3]
        if snap:
            for e in snap:
                if e.deff > 0:
                    eng._damage_unit(opp, e, 6, source_side=side, is_aoe=True)
        else:
            st = _m._strongest(enemies)
            if st is not None:
                eng._damage_unit(opp, st, 7, source_side=side)
                if st.deff > 0:
                    _apply_disarm(st, 1)
    elif k == "tr_gi_995_rune_colossus_demolish":
        st = _m._strongest(enemies)
        if st is not None:
            pre = st.is_barrier or st.taunt or _m._has_dr(eng, opp, st) or u.deff > st.deff
            v_slot = st.slot
            eng._damage_unit(opp, st, 15 if pre else 10, source_side=side)
            if st.deff > 0:
                _m._strip_one_positive_buff(st)
            else:
                if 0 <= v_slot < BOARD_SLOTS:
                    op = eng.players[opp]
                    op.lane_locked_turns[v_slot] = max(op.lane_locked_turns[v_slot], 1)
                _grant_temp_def_next(u, 4)
    elif k == "tr_gi_1275_wind_battering_ram":
        st = _m._strongest(enemies)
        if st is not None:
            eng._damage_unit(opp, st, 9, source_side=side)
            if st.deff > 0 and not st.is_barrier and st.rooted <= 0:
                old_slot = st.slot
                if _m._push_adj_left_first(eng, opp, st) and st.slot != old_slot:
                    _m._apply_vulnerable(eng, opp, st, 2)
                    u._mon_temp_ev = max(int(getattr(u, "_mon_temp_ev", 0)), 20)

    # === T5 Actives ===
    elif k == "tr_gi_550_siege_mortar_salvo":
        st = _m._strongest(enemies)
        if st is not None:
            pre = st.is_barrier or st.taunt or st.burn > 0
            eng._damage_unit(opp, st, 11 if pre else 7, source_side=side)
    elif k == "tr_gi_550_iron_caldera_fortify":
        _grant_temp_def_next(u, 6)
        for e in [x for x in _m._sort_strongest(enemies) if not x.is_barrier][:2]:
            _m._apply_burn(eng, opp, e, 4, 2, side)
    elif k == "tr_gi_1057_tectonic_ram_breach":
        st = _m._strongest(enemies)
        if st is not None:
            _m._strip_one_positive_buff(st)
            v_slot = st.slot
            eng._damage_unit(opp, st, 10, source_side=side)
            if st.deff <= 0:
                if 0 <= v_slot < BOARD_SLOTS:
                    op = eng.players[opp]
                    op.lane_locked_turns[v_slot] = max(op.lane_locked_turns[v_slot], 2)
                for e in list(_m._living(eng, opp)):
                    eng._damage_unit(opp, e, 4, source_side=side, is_aoe=True)
    elif k == "tr_gi_1460_sand_flurry_sweep":
        for e in _m._sort_strongest(enemies)[:2]:
            eng._damage_unit(opp, e, 6, source_side=side)
            if e.deff > 0:
                _m._apply_bleed(eng, opp, e, 3, side)
    elif k == "tr_gi_1460_colossus_burial_crush":
        snap = [e for e in _m._sort_strongest(enemies) if _m._is_wounded(e) or e.bleed > 0][:3]
        if snap:
            for e in snap:
                if e.deff > 0:
                    eng._damage_unit(opp, e, 8, source_side=side, is_aoe=True)
        else:
            st = _m._strongest(enemies)
            if st is not None:
                eng._damage_unit(opp, st, 10, source_side=side)
                if st.deff > 0:
                    _apply_blind(st, 1)

    # === T6 Actives ===
    elif k == "tr_gi_566_caldera_titan_obliterate":
        st = _m._strongest(enemies)
        if st is not None:
            pre = (u.deff > st.deff) or _m._is_wounded(st) or st.is_barrier or (len(_m._living(eng, side)) <= 2)
            eng._damage_unit(opp, st, 19 if pre else 13, source_side=side)
            if st.deff <= 0:
                for e in list(_m._living(eng, opp)):
                    eng._damage_unit(opp, e, 6, source_side=side, is_aoe=True)
                    if e.deff > 0 and not e.is_barrier:
                        _m._apply_burn(eng, opp, e, 4, 2, side)
            elif not st.is_barrier:
                _m._apply_vulnerable(eng, opp, st, 2)
                if st.rooted <= 0:
                    _m._push_adj_left_first(eng, opp, st)
    elif k == "tr_gi_854_thunder_rampart_charge":
        _grant_temp_def_next(u, 6)
        for e in _m._sort_strongest(enemies)[:2]:
            eng._damage_unit(opp, e, 6, source_side=side)
    elif k == "tr_gi_854_colossal_arc_discharge":
        snap = [e for e in _m._sort_strongest(enemies) if e.disarm_turns > 0 or e.skill_locked_turns > 0 or _m._is_weakened(e)]
        if snap:
            for e in snap:
                if e.deff > 0:
                    eng._damage_unit(opp, e, 8, source_side=side, is_aoe=True)
        else:
            st = _m._strongest(enemies)
            if st is not None:
                eng._damage_unit(opp, st, 9, source_side=side)
                if st.deff > 0:
                    _apply_disarm(st, 1)
    elif k == "tr_gi_1031_seismic_bastion_surge":
        wounded = [g for g in _living_giants(eng, side) if _m._is_wounded(g)]
        if wounded:
            _m._restore_def(eng, side, _m._weakest(wounded), 8)
        _m._lock_leftmost_empty_lane(eng, opp, 2)
        st = _m._strongest(enemies)
        if st is not None:
            eng._damage_unit(opp, st, 7, source_side=side)

    # === T7 Actives ===
    elif k == "tr_gi_751_primordial_canopy_mend":
        _m._restore_def(eng, side, u, 10)
        _m._cleanse_one_with_hooks(eng, side, u)
        eng._heal_commander_with_hooks(side, 6)
    elif k == "tr_gi_751_world_tree_cataclysm":
        aoe = max(6, min(12, (u.deff * 25) // 100))
        surv = []
        for e in list(enemies):
            eng._damage_unit(opp, e, aoe, source_side=side, is_aoe=True)
            if e.deff > 0 and not e.is_barrier:
                surv.append(e)
        if surv:
            _apply_root(_m._strongest(surv), 1)
    elif k == "tr_gi_1070_deep_earth_upheaval":
        top2 = _m._sort_strongest(enemies)[:2]
        surv = []
        for e in top2:
            eng._damage_unit(opp, e, 8, source_side=side)
            if e.deff > 0 and not e.is_barrier and e.rooted <= 0:
                surv.append(e)
        if surv:
            _m._push_adj_left_first(eng, opp, _m._strongest(surv))
    elif k == "tr_gi_1070_continental_lockdown":
        _m._lock_leftmost_empty_lane(eng, opp, 2)
        _m._lock_leftmost_empty_lane(eng, opp, 2)
        for e in [x for x in _m._sort_strongest(enemies) if not x.is_barrier][:2]:
            _apply_root(e, 2)
        for g in [x for x in _living_giants(eng, side) if _m._is_wounded(x)]:
            _m._restore_def(eng, side, g, 6)
    else:
        return False
    return True
