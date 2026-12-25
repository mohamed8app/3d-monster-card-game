# -*- coding: utf-8 -*-
"""
Dedicated Tribe-Path Demons Mechanics (`tr_de_*` — 43 cards, 91 unique ops) for Arena_Lab_V2.
Mirrored 1-to-1 by Unity `TribeMechanicsEngine.cs` (Demons section).
"""
from __future__ import annotations
from typing import Any, Dict, List, Optional
from .card_model import BOARD_SLOTS, MonsterUnit
from . import mon_mechanics as _m

TRIBE_DEMONS = 1


def _is_demon(u: Optional[MonsterUnit]) -> bool:
    return bool(u is not None and u.deff > 0 and u.tribe == TRIBE_DEMONS)


def _living_demons(eng: Any, side: int, exclude: Optional[MonsterUnit] = None) -> List[MonsterUnit]:
    return [u for u in _m._living(eng, side) if u.tribe == TRIBE_DEMONS and u is not exclude]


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


def _apply_weaken(u: Optional[MonsterUnit], amt: int, dur: int) -> None:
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


def _apply_anti_heal(u: Optional[MonsterUnit], dur: int) -> None:
    if u is None or u.deff <= 0 or u.is_barrier or u.status_immune or u.status_immune_turns > 0:
        return
    u.anti_heal_turns = max(u.anti_heal_turns, dur)


def _notify_665_discard_or_bounce(eng: Any, side: int) -> None:
    """#665 P1: On Enemy Discard or Bounce (Shared 1/T): heal Commander +4 HP, strongest other Demon +3/+3 temp."""
    for ally in _m._living(eng, side):
        if ally.is_silenced():
            continue
        if any(pa.get("kind") == "tr_de_665_abyssal_tide_tithe" for pa in ally.passives):
            if _m._once_turn(ally, "tr_de_665_p1", eng.turn):
                eng._heal_commander_with_hooks(side, 4)
                other = _m._strongest(_living_demons(eng, side, exclude=ally))
                if other is not None:
                    other.temp_atk_buff += 3
                    _m._apply_temp_def(other, 3)


def _pay_blood_pact(eng: Any, side: int, amt: int) -> bool:
    """Unified Demon Blood Pact: deduct Commander HP (if HP > amt), mark turn flag, trigger #570 P1 (1/T)."""
    if not _m._pay_commander_hp(eng, side, amt):
        return False
    eng.players[side]._tr_de_blood_pact_turn = eng.turn
    opp = 1 - side
    for ally in _m._living(eng, side):
        if ally.is_silenced():
            continue
        if any(pa.get("kind") == "tr_de_570_blood_cinder_tithe" for pa in ally.passives):
            if _m._once_turn(ally, "tr_de_570_p1", eng.turn):
                targets = [e for e in _m._sort_strongest(_m._living(eng, opp)) if not e.is_barrier][:2]
                for t in targets:
                    _m._apply_burn(eng, opp, t, 4, 2, side)
                ally.temp_atk_buff += 3
        if any(pa.get("kind") == "tr_de_1165_blood_pact_siphon_aura" for pa in ally.passives):
            if _m._once_turn(ally, "tr_de_1165_p1", eng.turn):
                tgt = _m._strongest(_living_demons(eng, side, exclude=ally)) or ally
                tgt.temp_atk_buff += 2
                _m._apply_temp_def(tgt, 2)
    return True


def _force_discard_enemy(eng: Any, side: int, opp: int, highest: bool = True) -> bool:
    """Force opponent to discard 1 card from hand directly to graveyard (NO Last Breath). Notifies #665 P1."""
    op = eng.players[opp]
    if not op.hand:
        return False
    best_idx = 0
    best_key = None
    for idx, item in enumerate(op.hand):
        cid = int(item.card_id) if hasattr(item, "card_id") else int(item)
        c = eng.db.get(cid)
        cost = int(c.mana) if c is not None else 0
        key = (cost, cid)
        if best_key is None or (highest and key > best_key) or ((not highest) and key < best_key):
            best_key = key
            best_idx = idx
    popped = op.hand.pop(best_idx)
    cid = int(popped.card_id) if hasattr(popped, "card_id") else int(popped)
    op.graveyard.append(cid)
    _notify_665_discard_or_bounce(eng, side)
    return True


def _demon_bounce_enemy(eng: Any, side: int, opp: int, max_tier: int) -> bool:
    """Bounce weakest eligible T1..max_tier non-Barrier non-Rooted enemy (Lowest Tier -> ATK+DEF -> ID)."""
    cands = [
        e for e in _m._living(eng, opp)
        if not e.is_barrier and e.rooted <= 0 and e.tier <= max_tier
    ]
    if not cands:
        return False
    cands.sort(key=lambda x: (x.tier, x.atk + x.deff, x.card_id))
    tgt = cands[0]
    ok = _m._bounce_enemy(eng, side, opp, tgt)
    if ok:
        _notify_665_discard_or_bounce(eng, side)
    return ok


def _demon_on_enemy_action(eng: Any, enemy_side: int, caster: Optional[MonsterUnit], is_spell: bool) -> None:
    """Unified handler for #1086 P1 (enemy monster manual skill), #851 P1, #1298 P1 (first enemy spell or manual skill)."""
    def_side = 1 - enemy_side
    for u in list(_m._living(eng, def_side)):
        if eng.done or u.deff <= 0 or u.is_silenced():
            continue
        for pa in u.passives:
            k = pa.get("kind")
            if k == "tr_de_1086_hellhound_skill_tax" and (not is_spell) and caster is not None:
                if _m._once_turn(u, "tr_de_1086_p1", eng.turn):
                    if caster.deff > 0:
                        eng._damage_unit(enemy_side, caster, 4, source_side=def_side)
                        if caster.deff > 0:
                            _apply_anti_heal(caster, 2)
                    if not eng.done:
                        eng._damage_commander(enemy_side, 3, source_side=def_side)
            elif k == "tr_de_851_colossus_overload_punish":
                if _m._once_turn(u, "tr_de_851_p1", eng.turn):
                    u._tr_de_851_p1_turn = eng.turn
                    u.temp_atk_buff += 3
                    u._tr_de_851_atk_until = eng.turn + 1
                    wk = _m._weakest(_m._living(eng, enemy_side))
                    if wk is not None:
                        eng._damage_unit(enemy_side, wk, 4, source_side=def_side)
            elif k == "tr_de_1298_sovereign_pact_tax":
                if _m._once_turn(u, "tr_de_1298_p1", eng.turn):
                    _force_discard_enemy(eng, def_side, enemy_side, highest=False)
                    st = _m._strongest(_m._living(eng, enemy_side))
                    if st is not None:
                        eng._damage_unit(enemy_side, st, 5, source_side=def_side)
                    if not eng.done:
                        eng._damage_commander(enemy_side, 3, source_side=def_side)


def de_on_summon(eng: Any, side: int, u: MonsterUnit) -> None:
    if u.is_silenced():
        return
    opp = 1 - side
    for pa in u.passives:
        k = pa.get("kind")
        # Static traits
        if k in ("tr_de_1372_hellhound_barbed_hide", "tr_de_632_abyss_hound_guard",
                 "tr_de_814_nightmare_volt_ward", "tr_de_673_briar_fiend_retort",
                 "tr_de_1450_dune_gargoyle_bulwark", "tr_de_707_blight_matriarch_ward",
                 "tr_de_505_cinder_overlord_bulwark", "tr_de_1417_obsidian_dune_fortress"):
            u.taunt = True
        if k == "tr_de_814_nightmare_volt_ward":
            u.spell_immune = True
        if k in ("tr_de_843_infernal_volt_queen", "tr_de_1087_chain_executioner_leech",
                 "tr_de_1060_rift_overlord_seal", "tr_de_1267_searing_halo_judgement"):
            u.bypass_pct = max(u.bypass_pct, 100)
        if k in ("tr_de_519_inferno_gargoyle_cleave", "tr_de_851_chain_lightning_breaker",
                 "tr_de_1249_penitent_colossus_wrath"):
            u.cleave_pct = max(u.cleave_pct, 40)

        # On Summon triggers
        if k == "tr_de_895_frost_imp_reckless":
            if _pay_blood_pact(eng, side, 2):
                u.haste = True
                u.can_attack = True
        elif k == "tr_de_1017_crag_imp_snare":
            tgt = _m._opp_unit(eng, opp, u.slot) or _m._strongest(_m._living(eng, opp))
            _apply_root(tgt, 2)
            if _living_demons(eng, side, exclude=u):
                u.temp_atk_buff += 2
        elif k == "tr_de_587_drowned_executioner":
            u.stealth_turns = max(u.stealth_turns, 2)
        elif k == "tr_de_635_tide_imp_ambush":
            if len(eng.players[opp].hand) >= 3:
                u.haste = True
                u.can_attack = True
        elif k == "tr_de_962_frost_dread_punisher":
            for e in _m._sort_strongest(_m._living(eng, opp))[:2]:
                _apply_weaken(e, 2, 2)
        elif k == "tr_de_1210_radiant_imp_trickster":
            st = _m._strongest(_m._living(eng, opp))
            if st is not None:
                _m._strip_one_positive_buff(st)
                _apply_blind(st, 1)
        elif k == "tr_de_1320_sky_gargoyle_ambush":
            if len(_m._living(eng, opp)) >= 3 or len(eng.players[opp].hand) >= 4:
                u.haste = True
                u.can_attack = True
        elif k == "tr_de_1060_rift_overlord_seal":
            _m._lock_leftmost_empty_lane(eng, opp, 2)
            tgt = _m._opp_unit(eng, opp, u.slot) or _m._strongest(_m._living(eng, opp))
            if tgt is not None:
                _m._apply_vulnerable(eng, opp, tgt, 2)
        elif k == "tr_de_643_abyssal_hand_stalker":
            if len(eng.players[opp].hand) >= 3:
                u.stealth_turns = max(u.stealth_turns, 2)


def de_on_turn_start(eng: Any, side: int) -> None:
    p = eng.players[side]
    opp = 1 - side
    for u in list(_m._living(eng, side)):
        if eng.done or u.deff <= 0:
            continue
        # Expire #1104 temp reflect on next turn start
        if int(getattr(u, "_tr_de_temp_reflect", 0)) > 0:
            u._tr_de_temp_reflect = 0
        # Carry #851 P1 temp ATK bonus through owner's next turn
        if int(getattr(u, "_tr_de_851_atk_until", -1)) == eng.turn:
            u.temp_atk_buff += 3
            u._tr_de_851_atk_until = -1
        if u.is_silenced():
            continue
        for pa in u.passives:
            k = pa.get("kind")
            if k == "tr_de_879_frost_gargoyle_pact":
                other = _m._strongest(_living_demons(eng, side, exclude=u))
                if other is not None and p.hp > 2 and _m._once_turn(u, "tr_de_879_p1", eng.turn):
                    if _pay_blood_pact(eng, side, 2):
                        other.temp_atk_buff += 3
                        st = _m._strongest(_m._living(eng, opp))
                        _apply_weaken(st, 2, 2)
            elif k == "tr_de_1173_penitent_hound_mend":
                if p.hp * 4 < p.max_hp * 3 and _m._once_turn(u, "tr_de_1173_p1", eng.turn):
                    eng._heal_commander_with_hooks(side, 4)
                    wounded = [d for d in _living_demons(eng, side) if _m._is_wounded(d)]
                    if wounded:
                        _m._restore_def(eng, side, _m._weakest(wounded), 3)
            elif k == "tr_de_1008_crag_queen_pact":
                if len(_m._living(eng, opp)) >= 3 and _m._once_turn(u, "tr_de_1008_p1", eng.turn):
                    for d in _m._sort_strongest(_living_demons(eng, side, exclude=u))[:2]:
                        d.temp_atk_buff += 3
                    _m._lock_leftmost_empty_lane(eng, opp, 1)
            elif k == "tr_de_1366_gale_torment_tithe":
                if _m._once_turn(u, "tr_de_1366_p1", eng.turn):
                    oh = len(eng.players[opp].hand)
                    if oh >= 4:
                        for e in _m._sort_strongest(_m._living(eng, opp))[:2]:
                            eng._damage_unit(opp, e, 3, source_side=side)
                        u._mon_temp_ev = max(int(getattr(u, "_mon_temp_ev", 0)), 20)
                    elif oh <= 2:
                        eng._damage_commander(opp, 4, source_side=side)
            elif k == "tr_de_1452_dune_blood_tax":
                if _m._once_turn(u, "tr_de_1452_p1", eng.turn):
                    bleeders = sum(1 for e in _m._living(eng, opp) if e.bleed > 0)
                    if bleeders > 0:
                        eng._damage_commander(opp, min(4, bleeders * 2), source_side=side)


def de_on_turn_end_pre_burn(eng: Any, side: int) -> None:
    opp = 1 - side
    for u in list(_m._living(eng, side)):
        if eng.done or u.deff <= 0 or u.is_silenced():
            continue
        for pa in u.passives:
            k = pa.get("kind")
            if k == "tr_de_962_frost_dread_punisher":
                if _m._once_turn(u, "tr_de_962_eot", eng.turn):
                    wks = [e for e in _m._sort_strongest(_m._living(eng, opp)) if _m._is_weakened(e)][:2]
                    for e in wks:
                        eng._damage_unit(opp, e, 3, source_side=side)
                    if len(wks) >= 2 and not eng.done:
                        eng._damage_commander(opp, 3, source_side=side)
            elif k == "tr_de_712_cerberus_hide_aura":
                if _living_demons(eng, side, exclude=u) and _m._once_turn(u, "tr_de_712_eot", eng.turn):
                    wounded = [d for d in _living_demons(eng, side) if _m._is_wounded(d)]
                    if wounded:
                        _m._restore_def(eng, side, _m._weakest(wounded), 4)
            elif k == "tr_de_1450_wounded_torment_aura":
                if _m._once_turn(u, "tr_de_1450_eot", eng.turn):
                    snap = [e for e in _m._sort_strongest(_m._living(eng, opp)) if _m._is_wounded(e) or e.bleed > 0][:2]
                    for e in snap:
                        if e.deff > 0:
                            eng._damage_unit(opp, e, 3, source_side=side)
            elif k == "tr_de_707_parasitic_overgrowth":
                if _m._once_turn(u, "tr_de_707_eot", eng.turn):
                    snap = [e for e in _m._sort_strongest(_m._living(eng, opp)) if e.poison > 0 or e.rooted > 0][:2]
                    affected = 0
                    for e in snap:
                        if e.deff > 0:
                            eng._damage_unit(opp, e, 3, source_side=side)
                            affected += 1
                    if affected > 0 and u.deff > 0:
                        _m._restore_def(eng, side, u, min(6, affected * 3))
            elif k == "tr_de_665_drowned_court_aura":
                if _m._once_turn(u, "tr_de_665_eot", eng.turn):
                    oh = len(eng.players[opp].hand)
                    if oh <= 2:
                        last_d = int(getattr(u, "_tr_de_665_last_draw_turn", -99))
                        if eng.turn - last_d >= 2:
                            u._tr_de_665_last_draw_turn = eng.turn
                            eng._draw_card(side, check_deckout=False)
                    elif oh >= 4:
                        st = _m._strongest(_m._living(eng, opp))
                        if st is not None:
                            eng._damage_unit(opp, st, 4, source_side=side)
                            if st.deff > 0:
                                _apply_weaken(st, 2, 2)
            elif k == "tr_de_1417_overlord_blood_tithe":
                if _m._once_turn(u, "tr_de_1417_eot", eng.turn):
                    cnt = sum(1 for e in _m._living(eng, opp) if _m._is_wounded(e) or e.bleed > 0)
                    if cnt >= 2:
                        _m._restore_def(eng, side, u, 5)
                        eng._damage_commander(opp, 3, source_side=side)
            elif k == "tr_de_1165_crimson_chalice_vigil":
                p_cur = eng.players[side]
                if p_cur.hp * 4 < p_cur.max_hp * 3 and _m._once_turn(u, "tr_de_1165_p2", eng.turn):
                    eng._heal_commander_with_hooks(side, 3)
            elif k == "tr_de_1298_void_throne_dominion":
                if _m._once_turn(u, "tr_de_1298_eot", eng.turn):
                    for e in _m._sort_strongest(_m._living(eng, opp))[:2]:
                        eng._damage_unit(opp, e, 4, source_side=side)
                    op = eng.players[opp]
                    empty_or_locked = 0
                    for sl in range(BOARD_SLOTS):
                        is_emp = op.board[sl] is None or op.board[sl].deff <= 0
                        is_lck = op.lane_locked_turns[sl] > 0
                        if is_emp or is_lck:
                            empty_or_locked += 1
                    face = min(3, empty_or_locked)
                    if face > 0 and not eng.done:
                        eng._damage_commander(opp, face, source_side=side)
                    if sum(1 for e in _m._living(eng, opp) if _has_any_debuff(e)) >= 2 and not eng.done:
                        eng._heal_commander_with_hooks(side, 4)


def de_on_manual_skill_pre(eng: Any, side: int, caster: Optional[MonsterUnit]) -> None:
    if caster is None:
        return
    p = eng.players[side]
    opp = 1 - side
    # 1. Ally Demon skill chain triggers (#843 P1 & #849 P1)
    if _is_demon(caster):
        prev_turn = int(getattr(p, "_tr_de_first_demon_skill_turn", -99))
        prev_uid = int(getattr(p, "_tr_de_first_demon_skill_uid", -1))
        caster_uid = id(caster)
        is_second_distinct = (prev_turn == eng.turn and prev_uid != -1 and prev_uid != caster_uid)
        if prev_turn != eng.turn:
            p._tr_de_first_demon_skill_turn = eng.turn
            p._tr_de_first_demon_skill_uid = caster_uid

        for ally in list(_m._living(eng, side)):
            if eng.done or ally.deff <= 0 or ally.is_silenced():
                continue
            for pa in ally.passives:
                k = pa.get("kind")
                if k == "tr_de_843_infernal_volt_queen" and ally is not caster:
                    if _m._once_turn(ally, "tr_de_843_p1", eng.turn):
                        ally.temp_atk_buff += 3
                        st = _m._strongest(_m._living(eng, opp))
                        if st is not None:
                            eng._damage_unit(opp, st, 3, source_side=side)
                elif k == "tr_de_849_volt_chain_conduit" and is_second_distinct:
                    if _m._once_turn(ally, "tr_de_849_p1", eng.turn):
                        caster.temp_atk_buff += 3
                        _m._apply_temp_def(caster, 3)
                        enemies = _m._sort_strongest(_m._living(eng, opp))
                        if enemies:
                            st = enemies[0]
                            pre_imp = (st.disarm_turns > 0 or st.skill_locked_turns > 0)
                            eng._damage_unit(opp, st, 3, source_side=side)
                            if pre_imp and len(enemies) >= 2 and enemies[1].deff > 0:
                                eng._damage_unit(opp, enemies[1], 3, source_side=side)

    # 2. Enemy reactions to manual monster skill (#1086 P1, #851 P1, #1298 P1)
    _demon_on_enemy_action(eng, side, caster, is_spell=False)


def de_on_spell_cast(eng: Any, caster_side: int) -> None:
    _demon_on_enemy_action(eng, caster_side, None, is_spell=True)


def de_attack_bonus_dmg(eng: Any, side: int, attacker: MonsterUnit, defender: MonsterUnit) -> int:
    if attacker.is_silenced():
        return 0
    opp = 1 - side
    # Capture pre-hit target state snapshots for post-hit triggers
    attacker._tr_de_pre_bleed = bool(defender.bleed > 0)
    attacker._tr_de_pre_burn = bool(defender.burn > 0)
    attacker._tr_de_pre_debuffed = _has_any_debuff(defender)
    attacker._tr_de_pre_weakened = _m._is_weakened(defender)
    attacker._tr_de_pre_blind_wk_vuln = bool(defender.blind_turns > 0 or _m._is_weakened(defender) or defender.vulnerable_turns > 0)

    bonus = 0
    for pa in attacker.passives:
        k = pa.get("kind")
        if k == "tr_de_895_imp_chill_sting":
            if attacker._tr_de_pre_weakened and _m._once_turn(attacker, "tr_de_895_p2_b", eng.turn):
                bonus += 3
        elif k == "tr_de_1017_imp_armor_crack":
            if _m._once_turn(attacker, "tr_de_1017_p2", eng.turn):
                if defender.is_barrier or defender.taunt or defender.rooted > 0:
                    bonus += 4
                elif attacker.deff > 2:
                    eng._damage_unit(side, attacker, 2, source_side=-1, is_dot=True)
                    bonus += 3
        elif k == "tr_de_635_tide_imp_ambush":
            if len(eng.players[opp].hand) >= 4 and _m._once_turn(attacker, "tr_de_635_p1_b", eng.turn):
                bonus += 3
        elif k == "tr_de_1210_radiant_imp_trickster":
            if defender.deff > attacker.deff and _m._once_turn(attacker, "tr_de_1210_p1_b", eng.turn):
                bonus += 4
        elif k == "tr_de_1335_wind_torment_flank":
            if (_m._opp_lane_empty(eng, opp, attacker.slot) or attacker._tr_de_pre_debuffed) and _m._once_turn(attacker, "tr_de_1335_p2", eng.turn):
                bonus += 3
        elif k == "tr_de_519_inferno_gargoyle_cleave":
            if len(_m._living(eng, opp)) >= 3 and _m._once_turn(attacker, "tr_de_519_p1_b", eng.turn):
                bonus += 4
        elif k == "tr_de_1086_dread_hound_discard":
            if attacker._tr_de_pre_debuffed and _m._once_turn(attacker, "tr_de_1086_p2_b", eng.turn):
                bonus += 3
        elif k == "tr_de_1087_chain_executioner_leech":
            if attacker._tr_de_pre_debuffed and _m._once_turn(attacker, "tr_de_1087_p1_b", eng.turn):
                bonus += 4
        elif k == "tr_de_1320_sky_gargoyle_ambush":
            if _m._opp_lane_empty(eng, opp, attacker.slot) and _m._once_turn(attacker, "tr_de_1320_p1_b", eng.turn):
                bonus += 4
        elif k == "tr_de_1060_seismic_dominion":
            if _m._once_turn(attacker, "tr_de_1060_p2_b", eng.turn):
                c1 = any(t > 0 for t in eng.players[opp].lane_locked_turns)
                c2 = defender.is_barrier or defender.rooted > 0 or defender.vulnerable_turns > 0
                bonus += (3 if c1 else 0) + (3 if c2 else 0)
        elif k == "tr_de_643_abyssal_hand_stalker":
            if _m._once_turn(attacker, "tr_de_643_p1_b", eng.turn):
                bonus += min(5, len(eng.players[opp].hand))
        elif k == "tr_de_1267_searing_halo_judgement":
            if attacker._tr_de_pre_blind_wk_vuln and _m._once_turn(attacker, "tr_de_1267_p1_b", eng.turn):
                bonus += 5
        elif k == "tr_de_1249_penitent_colossus_wrath":
            p = eng.players[side]
            low_hp = (p.hp * 100 < p.max_hp * 65)
            paid_bp = (int(getattr(p, "_tr_de_blood_pact_turn", -99)) == eng.turn)
            if (low_hp or paid_bp) and _m._once_turn(attacker, "tr_de_1249_p1_b", eng.turn):
                bonus += 5
    return bonus


def de_on_attack_after(eng: Any, side: int, attacker: MonsterUnit, defender: MonsterUnit, dealt: int) -> None:
    if attacker.is_silenced():
        return
    opp = 1 - side
    pre_bleed = bool(getattr(attacker, "_tr_de_pre_bleed", False))
    pre_burn = bool(getattr(attacker, "_tr_de_pre_burn", False))
    pre_deb = bool(getattr(attacker, "_tr_de_pre_debuffed", False))
    pre_bwv = bool(getattr(attacker, "_tr_de_pre_blind_wk_vuln", False))

    for pa in attacker.passives:
        k = pa.get("kind")
        if k == "tr_de_895_imp_chill_sting":
            if defender.deff > 0 and _m._once_turn(attacker, "tr_de_895_p2_a", eng.turn):
                _apply_weaken(defender, 2, 2)
        elif k == "tr_de_1372_blood_sand_surge":
            if pre_bleed and _m._once_turn(attacker, "tr_de_1372_p2", eng.turn):
                eng._damage_commander(opp, 3, source_side=side)
                if attacker.deff > 0:
                    _m._restore_def(eng, side, attacker, 3)
        elif k == "tr_de_523_ember_imp_frenzy":
            if _m._once_turn(attacker, "tr_de_523_p1", eng.turn):
                if defender.deff > 0:
                    _m._apply_burn(eng, opp, defender, 3, 2, side)
                if pre_burn and not eng.done:
                    eng._damage_commander(opp, 3, source_side=side)
        elif k == "tr_de_1210_radiant_imp_trickster":
            if defender.deff > 0 and defender.deff > attacker.deff and _m._once_turn(attacker, "tr_de_1210_p1_a", eng.turn):
                _apply_blind(defender, 1)
        elif k == "tr_de_519_inferno_gargoyle_cleave":
            if defender.deff > 0 and len(_m._living(eng, opp)) >= 3 and _m._once_turn(attacker, "tr_de_519_p1_a", eng.turn):
                _m._apply_burn(eng, opp, defender, 4, 2, side)
        elif k == "tr_de_1087_chain_executioner_leech":
            if pre_deb and dealt > 0 and _m._once_turn(attacker, "tr_de_1087_p1_l", eng.turn):
                heal = max(1, int(round(dealt * 0.30)))
                eng._heal_commander_with_hooks(side, heal)
        elif k == "tr_de_570_pyre_harvest_strike":
            if pre_burn and _m._once_turn(attacker, "tr_de_570_p2", eng.turn):
                adjs = [a for a in _m._adj_units(eng, opp, defender.slot) if not a.is_barrier]
                if adjs:
                    _m._apply_burn(eng, opp, _m._strongest(adjs), 3, 2, side)
                eng._heal_commander_with_hooks(side, 4)
        elif k == "tr_de_851_chain_lightning_breaker":
            if defender.deff > 0 and _m._once_turn(attacker, "tr_de_851_p2_a", eng.turn):
                _apply_disarm(defender, 1)
        elif k == "tr_de_1267_searing_halo_judgement":
            if pre_bwv and _m._once_turn(attacker, "tr_de_1267_p1_h", eng.turn):
                eng._heal_commander_with_hooks(side, 4)
        elif k == "tr_de_1452_hemorrhage_warden":
            if defender.deff > 0 and _m._once_turn(attacker, "tr_de_1452_p2", eng.turn):
                if pre_bleed:
                    _apply_weaken(defender, 3, 2)
                _m._apply_bleed(eng, opp, defender, 3, side)
        elif k == "tr_de_1249_penitent_colossus_wrath":
            p = eng.players[side]
            low_hp = (p.hp * 100 < p.max_hp * 65)
            paid_bp = (int(getattr(p, "_tr_de_blood_pact_turn", -99)) == eng.turn)
            if (low_hp or paid_bp) and defender.deff > 0 and _m._once_turn(attacker, "tr_de_1249_p1_s", eng.turn):
                _m._strip_one_positive_buff(defender)


def de_get_combat_dmg_reduce(defender: MonsterUnit) -> int:
    if defender.is_silenced():
        return 0
    dr = 0
    for pa in defender.passives:
        k = pa.get("kind")
        if k in ("tr_de_632_abyss_hound_guard", "tr_de_712_cerberus_hide_aura",
                 "tr_de_1450_dune_gargoyle_bulwark", "tr_de_707_blight_matriarch_ward"):
            dr += 2
        elif k in ("tr_de_505_cinder_overlord_bulwark", "tr_de_1417_obsidian_dune_fortress"):
            dr += 3
    return dr


def de_get_aoe_dmg_reduce(eng: Any, def_side: int, defender: MonsterUnit) -> int:
    """#712 P1: Adjacent ally Demons gain non-stacking AoE DR 3 (adjacent Demons only, not self)."""
    if not _is_demon(defender):
        return 0
    for adj in _m._adj_units(eng, def_side, defender.slot):
        if adj.is_silenced():
            continue
        if any(pa.get("kind") == "tr_de_712_cerberus_hide_aura" for pa in adj.passives):
            return 3
    return 0


def de_on_combat_defended(eng: Any, def_side: int, defender: MonsterUnit, atk_side: int, attacker: MonsterUnit, actual_dealt: int) -> None:
    if actual_dealt <= 0 or defender.deff <= 0:
        return
    # #1104 A1 temp Reflect 3
    t_ref = int(getattr(defender, "_tr_de_temp_reflect", 0))
    if t_ref > 0 and attacker.deff > 0:
        eng._damage_unit(atk_side, attacker, t_ref, source_side=def_side, is_dot=True)
    if defender.is_silenced():
        return
    # Pre-check attacker statuses BEFORE P1 applies new statuses
    pre_bleed = bool(attacker.bleed > 0)
    pre_pois_root = bool(attacker.poison > 0 or attacker.rooted > 0)
    pre_burn = bool(attacker.burn > 0)

    # Check #1372 P2 BEFORE P1 applies Bleed
    for pa in defender.passives:
        if pa.get("kind") == "tr_de_1372_blood_sand_surge":
            if pre_bleed and _m._once_turn(defender, "tr_de_1372_p2", eng.turn):
                eng._damage_commander(atk_side, 3, source_side=def_side)
                _m._restore_def(eng, def_side, defender, 3)

    for pa in defender.passives:
        k = pa.get("kind")
        if k == "tr_de_1372_hellhound_barbed_hide":
            if _m._once_turn(defender, "tr_de_1372_p1", eng.turn):
                if attacker.deff > 0:
                    eng._damage_unit(atk_side, attacker, 3, source_side=def_side, is_dot=True)
                    if attacker.deff > 0:
                        _m._apply_bleed(eng, atk_side, attacker, 3, def_side)
        elif k == "tr_de_632_abyss_hound_guard":
            if attacker.atk > defender.atk and _m._once_turn(defender, "tr_de_632_p1", eng.turn):
                _m._restore_def(eng, def_side, defender, 4)
                if attacker.deff > 0:
                    _apply_weaken(attacker, 2, 2)
        elif k == "tr_de_814_nightmare_volt_ward":
            if attacker.deff > 0 and _m._once_turn(defender, "tr_de_814_p1", eng.turn):
                if _m._has_active_skill(attacker):
                    _apply_skill_lock(attacker, 1)
                else:
                    _apply_disarm(attacker, 1)
        elif k == "tr_de_673_briar_fiend_retort":
            if _m._once_turn(defender, "tr_de_673_p1", eng.turn):
                if pre_pois_root:
                    _m._restore_def(eng, def_side, defender, 5)
                if attacker.deff > 0:
                    _m._apply_poison(eng, atk_side, attacker, 3, def_side)
                    _apply_root(attacker, 1)
        elif k == "tr_de_1450_dune_gargoyle_bulwark":
            if attacker.deff > 0 and _m._once_turn(defender, "tr_de_1450_p1", eng.turn):
                _m._apply_bleed(eng, atk_side, attacker, 3, def_side)
                _apply_blind(attacker, 1)
        elif k == "tr_de_707_blight_matriarch_ward":
            if _m._once_turn(defender, "tr_de_707_p1", eng.turn):
                if attacker.deff > 0:
                    _m._apply_poison(eng, atk_side, attacker, 4, def_side)
                    _apply_anti_heal(attacker, 2)
                other = _m._weakest(_living_demons(eng, def_side, exclude=defender))
                if other is not None:
                    gained = int(getattr(other, "_tr_de_707_buffed", 0))
                    if gained < 6:
                        add = min(3, 6 - gained)
                        other.max_def += add
                        other.deff += add
                        other._tr_de_707_buffed = gained + add
        elif k == "tr_de_505_cinder_overlord_bulwark":
            if _m._once_turn(defender, "tr_de_505_p1", eng.turn):
                if pre_burn:
                    eng._damage_commander(atk_side, 3, source_side=def_side)
                if attacker.deff > 0:
                    _m._apply_burn(eng, atk_side, attacker, 4, 2, def_side)
        elif k == "tr_de_1417_obsidian_dune_fortress":
            if attacker.deff > 0 and _m._once_turn(defender, "tr_de_1417_p1", eng.turn):
                eng._damage_unit(atk_side, attacker, 4, source_side=def_side, is_dot=True)
                if attacker.deff > 0:
                    _m._apply_bleed(eng, atk_side, attacker, 3, def_side)


def de_get_evasion_bonus(u: MonsterUnit) -> int:
    if u.is_silenced():
        return 0
    ev = 0
    for pa in u.passives:
        k = pa.get("kind")
        if k == "tr_de_1335_gale_fiend_evasion":
            ev += 20
        elif k == "tr_de_1298_sovereign_pact_tax":
            ev += 25
    return ev


def de_on_evade(eng: Any, def_side: int, evader: MonsterUnit, atk_side: int, attacker: Optional[MonsterUnit]) -> None:
    if evader.is_silenced():
        return
    for pa in evader.passives:
        if pa.get("kind") == "tr_de_1335_gale_fiend_evasion":
            if _m._once_turn(evader, "tr_de_1335_ev", eng.turn):
                if attacker is not None and attacker.deff > 0:
                    eng._damage_unit(atk_side, attacker, 4, source_side=def_side, is_dot=True)
                if not eng.done:
                    eng._damage_commander(atk_side, 2, source_side=def_side)


def de_on_unit_death(eng: Any, owner_side: int, u: MonsterUnit, killer_side: int, killer_unit: Optional[MonsterUnit]) -> None:
    if killer_unit is None or killer_unit.deff <= 0 or killer_unit.is_silenced() or killer_side == owner_side:
        return
    for pa in killer_unit.passives:
        k = pa.get("kind")
        if k == "tr_de_587_drowned_executioner":
            if _m._once_turn(killer_unit, "tr_de_587_kill", eng.turn):
                _force_discard_enemy(eng, killer_side, owner_side, highest=True)
                last_d = int(getattr(killer_unit, "_tr_de_587_last_draw_turn", -99))
                if eng.turn - last_d >= 2:
                    killer_unit._tr_de_587_last_draw_turn = eng.turn
                    eng._draw_card(killer_side, check_deckout=False)
        elif k == "tr_de_1086_dread_hound_discard":
            if _m._once_turn(killer_unit, "tr_de_1086_kill", eng.turn):
                _force_discard_enemy(eng, killer_side, owner_side, highest=False)
        elif k == "tr_de_1087_chain_executioner_leech":
            gained = int(getattr(killer_unit, "_tr_de_1087_atk_gained", 0))
            if gained < 6:
                add = min(2, 6 - gained)
                killer_unit.atk += add
                killer_unit._tr_de_1087_atk_gained = gained + add
        elif k == "tr_de_851_chain_lightning_breaker":
            if _m._once_turn(killer_unit, "tr_de_851_kill", eng.turn):
                rem = [e for e in _m._living(eng, owner_side) if e is not u]
                st = _m._strongest(rem)
                if st is not None:
                    eng._damage_unit(owner_side, st, 5, source_side=killer_side)
                if not eng.done:
                    eng._damage_commander(owner_side, 3, source_side=killer_side)
        elif k == "tr_de_1060_seismic_dominion":
            if _m._once_turn(killer_unit, "tr_de_1060_kill", eng.turn):
                gained = int(getattr(killer_unit, "_tr_de_1060_gained", 0))
                if gained < 6:
                    add = min(2, 6 - gained)
                    killer_unit.atk += add
                    killer_unit.max_def += add
                    killer_unit.deff += add
                    killer_unit._tr_de_1060_gained = gained + add
                if 0 <= u.slot < BOARD_SLOTS:
                    op = eng.players[owner_side]
                    op.lane_locked_turns[u.slot] = max(op.lane_locked_turns[u.slot], 1)
        elif k == "tr_de_1267_radiant_chain_confiscate":
            if _m._once_turn(killer_unit, "tr_de_1267_kill", eng.turn):
                gained = int(getattr(killer_unit, "_tr_de_1267_atk_gained", 0))
                if gained < 6:
                    add = min(3, 6 - gained)
                    killer_unit.atk += add
                    killer_unit._tr_de_1267_atk_gained = gained + add
                rem = [e for e in _m._living(eng, owner_side) if e is not u and not e.is_barrier]
                st = _m._strongest(rem)
                if st is not None:
                    _apply_blind(st, 1)


def de_execute_active(eng: Any, side: int, u: MonsterUnit, op: Dict[str, Any], target_slot: int = -1) -> bool:
    k = str(op.get("kind", ""))
    if not k.startswith("tr_de_"):
        return False
    p = eng.players[side]
    opp = 1 - side
    enemies = _m._living(eng, opp)

    def _pick_enemy() -> Optional[MonsterUnit]:
        if 0 <= target_slot < BOARD_SLOTS:
            t = eng.players[opp].board[target_slot]
            if t is not None and t.deff > 0:
                return t
        return _m._strongest(enemies)

    # === T1 Actives ===
    if k == "tr_de_889_frost_chain_punish":
        u.taunt = True
        _m._apply_temp_def(u, 4)
        if len(enemies) > len(_m._living(eng, side)) or _m._is_wounded(u):
            st = _m._strongest(enemies)
            _apply_weaken(st, 3, 2)
            _m._lock_leftmost_empty_lane(eng, opp, 1)
    elif k == "tr_de_1104_gargoyle_spite_ward":
        u.taunt = True
        u._tr_de_temp_reflect = max(int(getattr(u, "_tr_de_temp_reflect", 0)), 3)
        _m._apply_temp_def(u, 3)
        if len(eng.players[opp].hand) >= 4:
            st = _m._strongest(enemies)
            if st is not None:
                _m._apply_vulnerable(eng, opp, st, 1)

    # === T2 Actives ===
    elif k == "tr_de_523_infernal_pact_blast":
        if p.hp > 3 and _pay_blood_pact(eng, side, 3):
            for e in _m._sort_strongest(_m._living(eng, opp))[:2]:
                eng._damage_unit(opp, e, 6, source_side=side)
                if e.deff > 0:
                    _m._apply_burn(eng, opp, e, 3, 2, side)
        else:
            st = _m._strongest(enemies)
            if st is not None:
                eng._damage_unit(opp, st, 4, source_side=side)
    elif k == "tr_de_632_tidal_hound_snarl":
        if not _demon_bounce_enemy(eng, side, opp, max_tier=2):
            st = _m._strongest(enemies)
            if st is not None:
                eng._damage_unit(opp, st, 5, source_side=side)
            eng._heal_commander_with_hooks(side, 3)
    elif k == "tr_de_635_reckless_surge_bite":
        tgt = _pick_enemy()
        if tgt is not None:
            dmg = 5
            if u.deff > 3:
                eng._damage_unit(side, u, 3, source_side=-1, is_dot=True)
                dmg = 9
            eng._damage_unit(opp, tgt, dmg, source_side=side)
            if tgt.deff <= 0:
                eng._draw_card(side, check_deckout=False)
    elif k == "tr_de_814_static_dread_jolt":
        tgt = _pick_enemy()
        if tgt is not None:
            eng._damage_unit(opp, tgt, 5, source_side=side)
            if tgt.deff > 0:
                _apply_disarm(tgt, 1)
        if p.hp < eng.players[opp].hp and u.deff > 0:
            _m._restore_def(eng, side, u, 5)
    elif k == "tr_de_1173_radiant_chain_cleanse":
        debs = [d for d in _living_demons(eng, side) if _has_any_debuff(d)]
        if debs:
            _m._cleanse_one_with_hooks(eng, side, _m._strongest(debs))
        nb = [e for e in enemies if not e.is_barrier]
        if nb:
            _apply_blind(_m._strongest(nb), 1)
        ally = _m._strongest(_living_demons(eng, side, exclude=u)) or u
        ally.temp_atk_buff += 3
    elif k == "tr_de_1335_tempest_blood_rush":
        tgt = _pick_enemy()
        if p.hp > 3 and _pay_blood_pact(eng, side, 3):
            if tgt is not None:
                eng._damage_unit(opp, tgt, 6, source_side=side)
                if tgt.deff > 0:
                    _m._push_adj_left_first(eng, opp, tgt)
            u._mon_temp_ev = max(int(getattr(u, "_mon_temp_ev", 0)), 20)
        else:
            if tgt is not None:
                eng._damage_unit(opp, tgt, 4, source_side=side)

    # === T3 Actives ===
    elif k == "tr_de_673_venom_dread_pulse":
        top2 = _m._sort_strongest(enemies)[:2]
        pre_cnt = sum(1 for e in top2 if e.poison > 0 or e.rooted > 0)
        for e in top2:
            eng._damage_unit(opp, e, 5, source_side=side)
        if pre_cnt > 0:
            eng._heal_commander_with_hooks(side, min(6, pre_cnt * 3))
    elif k == "tr_de_1008_obsidian_chain_bind":
        elig = [e for e in _m._sort_strongest(enemies) if not e.is_barrier][:2]
        for e in elig:
            _apply_root(e, 1)
        wk_d = _m._weakest(_living_demons(eng, side)) or u
        _m._apply_temp_def(wk_d, 5)
        if len(_m._living(eng, opp)) >= 3:
            for e in list(_m._living(eng, opp)):
                eng._damage_unit(opp, e, 4, source_side=side, is_aoe=True)
    elif k == "tr_de_1196_penitent_fiend_salve":
        pre_lower = p.hp < eng.players[opp].hp
        eng._heal_commander_with_hooks(side, 6)
        debs = [d for d in _living_demons(eng, side) if _has_any_debuff(d)]
        if debs:
            _m._cleanse_one_with_hooks(eng, side, _m._strongest(debs))
        if pre_lower:
            ally = _m._strongest(_living_demons(eng, side, exclude=u)) or u
            _m._apply_temp_def(ally, 4)
    elif k == "tr_de_1196_blinding_torment_ray":
        tgt = _pick_enemy()
        if tgt is not None:
            eng._damage_unit(opp, tgt, 6, source_side=side)
            if tgt.deff > 0:
                _m._strip_one_positive_buff(tgt)
                _apply_blind(tgt, 1)
    elif k == "tr_de_1320_gale_talon_snatch":
        tgt = _pick_enemy()
        if tgt is not None:
            eng._damage_unit(opp, tgt, 7, source_side=side)
            if tgt.deff > 0:
                _m._push_adj_left_first(eng, opp, tgt)
            else:
                u.stealth_turns = max(u.stealth_turns, 2)
                eng._damage_commander(opp, 4, source_side=side)
    elif k == "tr_de_1450_scouring_sand_pact":
        pre_ge2 = sum(1 for e in enemies if _m._is_wounded(e) or e.bleed > 0) >= 2
        _m._restore_def(eng, side, u, 6)
        nb = [e for e in enemies if not e.is_barrier]
        if nb:
            _m._apply_bleed(eng, opp, _m._strongest(nb), 3, side)
        if pre_ge2:
            eng._damage_commander(opp, 4, source_side=side)

    # === T4 Actives ===
    elif k == "tr_de_570_crown_of_cinders":
        if p.hp > 4:
            pre_burn_cnt = sum(1 for e in enemies if e.burn > 0)
            if _pay_blood_pact(eng, side, 4):
                for e in list(_m._living(eng, opp)):
                    eng._damage_unit(opp, e, 6, source_side=side, is_aoe=True)
                if pre_burn_cnt > 0 and not eng.done:
                    eng._damage_commander(opp, min(9, pre_burn_cnt * 3), source_side=side)
        else:
            st = _m._strongest(enemies)
            if st is not None:
                eng._damage_unit(opp, st, 7, source_side=side)
                if st.deff > 0:
                    _m._apply_burn(eng, opp, st, 4, 2, side)
    elif k == "tr_de_707_thorn_covenant_snare":
        pre_deb2 = sum(1 for e in enemies if _has_any_debuff(e)) >= 2
        elig = [e for e in _m._sort_strongest(enemies) if not e.is_barrier][:2]
        for e in elig:
            _apply_root(e, 2)
        if elig:
            eng._damage_unit(opp, elig[0], 6, source_side=side)
        if pre_deb2:
            eng._heal_commander_with_hooks(side, 6)
            for d in _living_demons(eng, side, exclude=u):
                _m._apply_temp_def(d, 2)
    elif k == "tr_de_849_surge_shackle_order":
        with_sk = [e for e in _m._sort_strongest(enemies) if _m._has_active_skill(e)]
        if with_sk:
            _apply_skill_lock(with_sk[0], 1)
        elif enemies:
            _apply_disarm(_m._strongest(enemies), 1)
        ally = _m._strongest(_living_demons(eng, side, exclude=u))
        if ally is not None:
            ally.temp_atk_buff += 4
            ally._tr_temp_pierce = True
    elif k == "tr_de_849_blood_arc_overcharge":
        if p.hp > 4 and _pay_blood_pact(eng, side, 4):
            for e in _m._sort_strongest(_m._living(eng, opp))[:2]:
                eng._damage_unit(opp, e, 7, source_side=side)
            ally = _m._strongest(_living_demons(eng, side, exclude=u))
            if ally is not None:
                ally._tr_de_next_skill_disc = max(int(getattr(ally, "_tr_de_next_skill_disc", 0)), 1)
        else:
            st = _m._strongest(enemies)
            if st is not None:
                eng._damage_unit(opp, st, 5, source_side=side)
    elif k == "tr_de_851_tempest_pit_slam":
        st = _m._strongest(enemies)
        cond = (int(getattr(u, "_tr_de_851_p1_turn", -99)) >= eng.turn - 1) or (len(enemies) >= 3)
        if st is not None:
            eng._damage_unit(opp, st, 9, source_side=side)
            if cond:
                if st.deff > 0:
                    _m._strip_one_positive_buff(st)
                for e in list(_m._living(eng, opp)):
                    if e is not st:
                        eng._damage_unit(opp, e, 4, source_side=side, is_aoe=True)
    elif k == "tr_de_1364_gale_chain_abduct":
        cands = [e for e in _m._sort_strongest(enemies) if e.slot != u.slot and not e.is_barrier and e.rooted <= 0]
        tgt = cands[0] if cands else _m._strongest(enemies)
        if tgt is not None:
            if tgt.slot != u.slot and not tgt.is_barrier and tgt.rooted <= 0 and _m._is_empty_lane(eng, opp, u.slot):
                _m._relocate_unit_to(eng, opp, tgt, u.slot)
            eng._damage_unit(opp, tgt, 6, source_side=side)
            if tgt.deff > 0:
                _m._apply_vulnerable(eng, opp, tgt, 1)
        u._mon_temp_ev = max(int(getattr(u, "_mon_temp_ev", 0)), 25)
    elif k == "tr_de_1364_blood_gale_guillotine":
        wounded = [e for e in enemies if _m._is_wounded(e)]
        tgt = _m._weakest(wounded) if wounded else _m._weakest(enemies)
        if p.hp > 4 and _pay_blood_pact(eng, side, 4):
            if tgt is not None:
                pre_bonus = (_m._opp_lane_empty(eng, opp, u.slot) or _has_any_debuff(tgt))
                dmg = 15 if pre_bonus else 11
                eng._damage_unit(opp, tgt, dmg, source_side=side)
                if tgt.deff <= 0:
                    u.stealth_turns = max(u.stealth_turns, 2)
                    _force_discard_enemy(eng, side, opp, highest=True)
        else:
            if tgt is not None:
                eng._damage_unit(opp, tgt, 7, source_side=side)
    elif k == "tr_de_1366_cyclone_scatter_roar":
        movables = [e for e in _m._sort_strongest(enemies) if not e.is_barrier and e.rooted <= 0][:2]
        moved_any = False
        for e in movables:
            if e.deff <= 0:
                continue
            old_slot = e.slot
            if _m._push_adj_left_first(eng, opp, e) and e.slot != old_slot:
                moved_any = True
                eng._damage_unit(opp, e, 5, source_side=side)
                if e.deff > 0:
                    _apply_disarm(e, 1)
        if not moved_any:
            st = _m._strongest(_m._living(eng, opp))
            if st is not None:
                eng._damage_unit(opp, st, 5, source_side=side)
    elif k == "tr_de_1366_hollow_wind_extortion":
        disc_ok = _force_discard_enemy(eng, side, opp, highest=True)
        for e in _m._sort_strongest(_m._living(eng, opp))[:2]:
            _apply_weaken(e, 3, 2)
        if disc_ok:
            eng._heal_commander_with_hooks(side, 4)
            _m._apply_temp_def(u, 4)
    elif k == "tr_de_1397_razor_sand_shackles":
        for e in _m._sort_strongest(enemies)[:2]:
            eng._damage_unit(opp, e, 5, source_side=side)
            if e.deff > 0:
                _m._apply_bleed(eng, opp, e, 3, side)
                _apply_anti_heal(e, 2)
        _m._apply_temp_def(u, 3)
    elif k == "tr_de_1397_execution_sandstorm":
        snap = [e for e in _m._sort_strongest(enemies) if _m._is_wounded(e) or e.bleed > 0]
        killed_any = False
        if snap:
            survivors = []
            for e in snap:
                if e.deff <= 0:
                    continue
                eng._damage_unit(opp, e, 6, source_side=side, is_aoe=True)
                if e.deff <= 0:
                    killed_any = True
                else:
                    survivors.append(e)
            if survivors:
                _apply_blind(_m._strongest(survivors), 1)
        else:
            st = _m._strongest(enemies)
            if st is not None:
                eng._damage_unit(opp, st, 6, source_side=side)
                if st.deff <= 0:
                    killed_any = True
                else:
                    _m._apply_bleed(eng, opp, st, 3, side)
        if killed_any:
            eng._heal_commander_with_hooks(side, 5)
            ally = _m._strongest(_living_demons(eng, side, exclude=u))
            if ally is not None:
                gained = int(getattr(ally, "_tr_de_1397_atk_gained", 0))
                if gained < 6:
                    add = min(3, 6 - gained)
                    ally.atk += add
                    ally._tr_de_1397_atk_gained = gained + add

    # === T5 Actives ===
    elif k == "tr_de_505_hellfire_tithe_nova":
        if p.hp > 4:
            pre_burning = {id(e) for e in enemies if e.burn > 0}
            if _pay_blood_pact(eng, side, 4):
                _m._restore_def(eng, side, u, 8)
                for e in list(_m._living(eng, opp)):
                    dmg = 8 if id(e) in pre_burning else 6
                    eng._damage_unit(opp, e, dmg, source_side=side, is_aoe=True)
        else:
            _m._restore_def(eng, side, u, 6)
            st = _m._strongest(enemies)
            if st is not None:
                _m._apply_burn(eng, opp, st, 4, 2, side)
    elif k == "tr_de_643_undertow_banish":
        if not _demon_bounce_enemy(eng, side, opp, max_tier=3):
            st = _m._strongest(enemies)
            if st is not None:
                eng._damage_unit(opp, st, 8, source_side=side)
    elif k == "tr_de_643_drowned_extortion_strike":
        wk = _m._weakest(enemies)
        if wk is not None:
            eng._damage_unit(opp, wk, 10, source_side=side)
            if wk.deff <= 0:
                _force_discard_enemy(eng, side, opp, highest=True)
                last_d = int(getattr(u, "_tr_de_643_last_draw_turn", -99))
                if eng.turn - last_d >= 2:
                    u._tr_de_643_last_draw_turn = eng.turn
                    eng._draw_card(side, check_deckout=False)
    elif k == "tr_de_1165_blood_chalice_tithe":
        pre_deb2 = sum(1 for e in enemies if _has_any_debuff(e)) >= 2
        st = _m._strongest(enemies)
        if st is not None:
            eng._damage_unit(opp, st, 6, source_side=side)
            if st.deff > 0:
                _apply_anti_heal(st, 2)
        eng._heal_commander_with_hooks(side, 9 if pre_deb2 else 5)
        debs = [d for d in _living_demons(eng, side) if _has_any_debuff(d)]
        if debs:
            _m._cleanse_one_with_hooks(eng, side, _m._strongest(debs))
    elif k == "tr_de_1165_infernal_blood_coronation":
        if p.hp > 5 and _pay_blood_pact(eng, side, 5):
            for d in _living_demons(eng, side, exclude=u):
                d.temp_atk_buff += 4
                d._tr_temp_pierce = True
            for e in _m._sort_strongest(_m._living(eng, opp))[:2]:
                _m._apply_vulnerable(eng, opp, e, 2)
        else:
            ally = _m._strongest(_living_demons(eng, side, exclude=u)) or u
            ally.temp_atk_buff += 4
    elif k == "tr_de_1267_penance_beam_execution":
        st = _m._strongest(enemies)
        if st is not None:
            stripped = _m._strip_one_positive_buff(st)
            eng._damage_unit(opp, st, 14 if stripped else 10, source_side=side)
            if st.deff > 0:
                _apply_blind(st, 1)
    elif k == "tr_de_1452_sand_shackle_silence":
        with_sk = [e for e in _m._sort_strongest(enemies) if _m._has_active_skill(e)]
        tgt = with_sk[0] if with_sk else _m._strongest(enemies)
        if tgt is not None:
            if with_sk:
                _apply_skill_lock(tgt, 1)
            else:
                _apply_disarm(tgt, 1)
            eng._damage_unit(opp, tgt, 6, source_side=side)
            if tgt.deff > 0:
                _m._apply_bleed(eng, opp, tgt, 3, side)
    elif k == "tr_de_1452_crimson_dune_collapse":
        snap = [e for e in _m._sort_strongest(enemies) if _m._is_wounded(e) or e.bleed > 0][:2]
        if snap:
            for e in snap:
                if e.deff > 0:
                    eng._damage_unit(opp, e, 8, source_side=side)
        else:
            st = _m._strongest(enemies)
            if st is not None:
                eng._damage_unit(opp, st, 8, source_side=side)
                if st.deff > 0:
                    _apply_anti_heal(st, 2)

    # === T6 Actives ===
    elif k == "tr_de_665_tidal_pact_extortion":
        disc_ok = _force_discard_enemy(eng, side, opp, highest=True)
        st = _m._strongest(_m._living(eng, opp))
        if st is not None:
            eng._damage_unit(opp, st, 6, source_side=side)
        if disc_ok:
            _m._lock_leftmost_empty_lane(eng, opp, 1)
    elif k == "tr_de_665_siren_queen_mana_lock":
        eng.players[opp].locked_mana_next = min(3, eng.players[opp].locked_mana_next + 1)
        wounded = [d for d in _living_demons(eng, side) if _m._is_wounded(d)]
        if wounded:
            _m._restore_def(eng, side, _m._weakest(wounded), 6)
        for d in _living_demons(eng, side, exclude=u):
            d.temp_atk_buff += 2
    elif k == "tr_de_1249_blinding_judgment_slam":
        st = _m._strongest(enemies)
        if st is not None:
            eng._damage_unit(opp, st, 9, source_side=side)
            if st.deff > 0:
                _apply_blind(st, 1)
                _m._apply_vulnerable(eng, opp, st, 1)
        eng._heal_commander_with_hooks(side, 5)
    elif k == "tr_de_1249_solar_blood_cataclysm":
        if p.hp > 5 and _pay_blood_pact(eng, side, 5):
            kills = 0
            surv = []
            for e in list(_m._living(eng, opp)):
                eng._damage_unit(opp, e, 8, source_side=side, is_aoe=True)
                if e.deff <= 0:
                    kills += 1
                elif not e.is_barrier:
                    surv.append(e)
            if surv:
                _apply_blind(_m._strongest(surv), 1)
            if kills > 0:
                eng._heal_commander_with_hooks(side, min(8, kills * 4))
        else:
            st = _m._strongest(enemies)
            if st is not None:
                eng._damage_unit(opp, st, 9, source_side=side)
                if st.deff > 0:
                    _apply_blind(st, 1)
            eng._heal_commander_with_hooks(side, 5)
    elif k == "tr_de_1417_scouring_chain_bastion":
        _m._apply_temp_def(u, 6)
        for e in _m._sort_strongest(enemies)[:2]:
            _apply_weaken(e, 3, 2)
    elif k == "tr_de_1417_desert_verdict_collapse":
        snap = [e for e in _m._sort_strongest(enemies) if _m._is_wounded(e) or e.bleed > 0]
        if snap:
            for e in snap:
                if e.deff > 0:
                    eng._damage_unit(opp, e, 7, source_side=side, is_aoe=True)
                    if e.deff > 0:
                        _apply_anti_heal(e, 2)
        else:
            top2 = _m._sort_strongest(enemies)[:2]
            surv = []
            for e in top2:
                eng._damage_unit(opp, e, 7, source_side=side, is_aoe=True)
                if e.deff > 0:
                    surv.append(e)
            if surv:
                _m._apply_bleed(eng, opp, _m._strongest(surv), 3, side)

    # === T7 Actives ===
    elif k == "tr_de_1361_archdemon_sky_guillotine":
        debs = [e for e in _m._sort_strongest(enemies) if _has_any_debuff(e)]
        tgt = debs[0] if debs else _m._strongest(enemies)
        if tgt is not None:
            pre_cond = _has_any_debuff(tgt) or _m._opp_lane_empty(eng, opp, u.slot)
            eng._damage_unit(opp, tgt, 19 if pre_cond else 14, source_side=side)
            if tgt.deff <= 0:
                eng._damage_commander(opp, 8, source_side=side)
                _force_discard_enemy(eng, side, opp, highest=True)
                u.stealth_turns = max(u.stealth_turns, 2)
            else:
                _apply_disarm(tgt, 1)
                _m._apply_vulnerable(eng, opp, tgt, 2)
                if not tgt.is_barrier and tgt.rooted <= 0:
                    _m._push_adj_left_first(eng, opp, tgt)
    else:
        return False
    return True
