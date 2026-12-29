"""
Regular Barriers (120 Cards) — Dedicated Mechanics Module for Arena_Lab_V2.
100% 1-to-1 parity with UnityGame/Assets/Scripts/Core/BarrierMechanicsEngine.cs.
Covers all 112 `bar_*` passive ops across all 10 Elements (Fire, Water, Nature,
Electric, Ice, Earth, Dark, Light, Air, Sand) with deterministic tie-breaking,
once-per-turn caps, Silence checks, and Charter Laws #1-#47 compliance.
"""
from __future__ import annotations
from typing import Any, List, Optional
from engine.card_model import MonsterUnit, HandCard, BOARD_SLOTS


def _living(eng: Any, side: int) -> List[MonsterUnit]:
    return [u for u in eng.players[side].board_units() if u.deff > 0 and not u.is_spy]


def _strongest(units: List[MonsterUnit]) -> Optional[MonsterUnit]:
    if not units:
        return None
    return max(units, key=lambda x: (x.atk + x.deff, x.tier, -x.slot))


def _weakest(units: List[MonsterUnit]) -> Optional[MonsterUnit]:
    if not units:
        return None
    return min(units, key=lambda x: (x.deff, x.atk, x.slot))


def _adj_allies(eng: Any, side: int, slot: int) -> List[MonsterUnit]:
    p = eng.players[side]
    out = []
    for s in (slot - 1, slot + 1):
        if 0 <= s < BOARD_SLOTS and p.board[s] is not None and p.board[s].deff > 0 and not p.board[s].is_spy:
            out.append(p.board[s])
    return out


def _opp_unit(eng: Any, opp_side: int, slot: int) -> Optional[MonsterUnit]:
    if 0 <= slot < BOARD_SLOTS:
        eu = eng.players[opp_side].board[slot]
        if eu is not None and eu.deff > 0 and not eu.is_spy:
            return eu
    return None


def _has_dark_curse(u: MonsterUnit) -> bool:
    return (
        u.vulnerable_turns > 0
        or u.anti_heal_turns > 0
        or u.contagion_turns > 0
        or u.silenced > 0
        or u.atk < u.base_atk
    )


def _dark_curse_count(u: MonsterUnit) -> int:
    c = 0
    if u.vulnerable_turns > 0:
        c += 1
    if u.anti_heal_turns > 0:
        c += 1
    if u.contagion_turns > 0:
        c += 1
    if u.silenced > 0:
        c += 1
    if u.atk < u.base_atk:
        c += 1
    return c


def _has_any_negative(u: MonsterUnit) -> bool:
    return (
        u.burn_turns > 0
        or u.poison > 0
        or u.bleed_turns > 0
        or u.contagion_turns > 0
        or u.frozen > 0
        or u.sleep_turns > 0
        or u.silenced > 0
        or u.disarm_turns > 0
        or getattr(u, "skill_locked_turns", 0) > 0
        or u.rooted > 0
        or u.blind_turns > 0
        or u.vulnerable_turns > 0
        or u.anti_heal_turns > 0
    )


def _once_turn(u: MonsterUnit, tag: str, turn: int) -> bool:
    d = getattr(u, "_bar_once", None)
    if d is None:
        d = {}
        u._bar_once = d
    if d.get(tag) == turn:
        return False
    d[tag] = turn
    return True


def _apply_weaken(u: MonsterUnit, amt: int, min_atk: int = 0) -> None:
    if u.is_barrier or u.status_immune:
        return
    u.atk = max(min_atk, u.atk - max(1, amt))


# =====================================================================
# 1. ON SUMMON (Self, Ally Summon, Enemy Summon)
# =====================================================================
def bar_on_summon(eng: Any, side: int, u: MonsterUnit) -> None:
    p = eng.players[side]
    opp_side = 1 - side
    opp = eng.players[opp_side]

    # A. Self On-Summon passives
    if u.deff > 0 and not u.is_silenced():
        for pa in u.passives:
            k = str(pa.get("kind", ""))
            if not k.startswith("bar_summon_"):
                continue
            v1 = int(pa.get("v1", 0))
            dur = int(pa.get("dur", 1))
            cnt = int(pa.get("count", 1))

            if k == "bar_summon_adj_atk":
                for au in _adj_allies(eng, side, u.slot):
                    if not au.is_barrier:
                        au.apply_perm_buff(v1 or 3, 0)
            elif k == "bar_summon_adj_def":
                for au in _adj_allies(eng, side, u.slot):
                    au.apply_perm_buff(0, v1 or 3)
            elif k == "bar_summon_burn_opp":
                eu = _opp_unit(eng, opp_side, u.slot)
                if eu is not None:
                    eng._apply_status(opp_side, eu, "burn", 2, source_side=side)
            elif k == "bar_summon_burn_all_enemies":
                for eu in list(_living(eng, opp_side)):
                    eng._apply_status(opp_side, eu, "burn", 2, source_side=side)
            elif k == "bar_summon_bank_mana":
                p.cov_mana_bank_next += max(1, v1 or 1)
            elif k == "bar_summon_root_opp":
                eu = _opp_unit(eng, opp_side, u.slot)
                if eu is not None:
                    eng._apply_status(opp_side, eu, "root", dur or 2, source_side=side)
            elif k == "bar_summon_freeze_lane_1":
                for sl in range(BOARD_SLOTS):
                    if opp.board[sl] is None and opp.lane_locked_turns[sl] <= 0:
                        opp.lane_locked_turns[sl] = max(opp.lane_locked_turns[sl], dur or 2)
                        break
            elif k == "bar_summon_disarm_opp":
                eu = _opp_unit(eng, opp_side, u.slot)
                if eu is not None and not eu.is_barrier:
                    eng._apply_status(opp_side, eu, "disarm", dur or 1, source_side=side)
            elif k == "bar_summon_weaken_opp":
                eu = _opp_unit(eng, opp_side, u.slot)
                if eu is not None:
                    _apply_weaken(eu, v1 or 3, min_atk=0)
            elif k == "bar_summon_freeze_weakest":
                wk = _weakest(_living(eng, opp_side))
                if wk is not None:
                    eng._apply_status(opp_side, wk, "freeze", dur or 1, source_side=side)
            elif k == "bar_summon_skill_lock_opp":
                eu = _opp_unit(eng, opp_side, u.slot)
                if eu is not None:
                    eng._apply_status(opp_side, eu, "skill_lock", dur or 1, source_side=side)
            elif k == "bar_summon_vulnerable_opp":
                eu = _opp_unit(eng, opp_side, u.slot)
                if eu is not None and not eu.status_immune:
                    eu.vulnerable_turns = max(eu.vulnerable_turns, dur or 1)
            elif k == "bar_summon_deck_mill":
                for _ in range(max(1, v1 or 2)):
                    if opp.deck:
                        opp.graveyard.append(opp.deck.pop())
            elif k == "bar_summon_cleanse_heal_weakest":
                aff = [au for au in _living(eng, side) if _has_any_negative(au)]
                tgt = _weakest(aff)
                if tgt is not None:
                    if tgt.cleanse():
                        bar_on_cleanse(eng, side, tgt)
                    eng._heal_unit_with_hooks(side, tgt, v1 or 4)
            elif k == "bar_summon_heal_leader":
                eng._heal_commander_with_hooks(side, v1 or 6)
            elif k == "bar_summon_leader_sanctuary":
                p.leader_spell_skill_immune_turns = max(p.leader_spell_skill_immune_turns, dur or 1)
            elif k == "bar_summon_grant_undying_strongest":
                cands = [au for au in _living(eng, side) if not au.is_barrier and not au.undying_ready and not au.undying_used]
                st = _strongest(cands)
                if st is not None:
                    st.undying_ready = True
            elif k == "bar_summon_grant_haste_weakest":
                cands = [au for au in _living(eng, side) if au is not u and not au.is_barrier and au.summoned_turn == eng.turn and not au.can_attack and not au.hs_did_attack_turn]
                wk = _weakest(cands)
                if wk is not None:
                    wk.can_attack = wk.can_ever_attack()
            elif k == "bar_summon_push_opp":
                eu = _opp_unit(eng, opp_side, u.slot)
                if eu is not None:
                    pushed = False
                    if eu.rooted <= 0:
                        for dst in (eu.slot - 1, eu.slot + 1):
                            if 0 <= dst < BOARD_SLOTS and opp.board[dst] is None and opp.lane_locked_turns[dst] <= 0:
                                opp.board[eu.slot] = None
                                eu.slot = dst
                                opp.board[dst] = eu
                                bar_on_relocate(eng, opp_side, eu)
                                pushed = True
                                break
                    if not pushed:
                        eng._damage_unit(opp_side, eu, v1 or 4, source_side=side, killer_unit=u)
            elif k == "bar_summon_blind_opp":
                eu = _opp_unit(eng, opp_side, u.slot)
                if eu is not None and not eu.is_barrier:
                    eng._apply_status(opp_side, eu, "blind", dur or 1, source_side=side)
            elif k == "bar_summon_blind_dmg_top3":
                cands = [eu for eu in _living(eng, opp_side) if not eu.is_barrier]
                cands.sort(key=lambda x: (x.atk + x.deff, x.tier, -x.slot), reverse=True)
                for eu in cands[: (cnt or 3)]:
                    eng._apply_status(opp_side, eu, "blind", dur or 1, source_side=side)
                    eng._damage_unit(opp_side, eu, v1 or 4, source_side=side, killer_unit=u, is_aoe=True)

    # B. On Ally Summon (friendly barriers watching this summon)
    for b in list(_living(eng, side)):
        if b is u or b.is_silenced():
            continue
        for pa in b.passives:
            if pa.get("kind") == "bar_elem_ally_summon_zap_weakest" and u.element == b.element:
                wk = _weakest(_living(eng, opp_side))
                if wk is not None:
                    eng._damage_unit(opp_side, wk, int(pa.get("v1", 7)), source_side=side, killer_unit=b)

    # C. On Enemy Summon (opponent barriers watching this summon)
    if u.deff > 0 and not u.is_spy:
        for eb in list(_living(eng, opp_side)):
            if eb.is_silenced():
                continue
            for pa in eb.passives:
                if pa.get("kind") == "bar_enemy_summon_root_dmg_1x":
                    if _once_turn(eb, "en_sum", eng.turn):
                        eng._apply_status(side, u, "root", int(pa.get("dur", 1)), source_side=opp_side)
                        if u.deff > 0:
                            eng._damage_unit(side, u, int(pa.get("v1", 4)), source_side=opp_side, killer_unit=eb)


# =====================================================================
# 2. TURN START
# =====================================================================
def bar_on_turn_start(eng: Any, side: int) -> None:
    p = eng.players[side]
    opp_side = 1 - side
    for b in list(_living(eng, side)):
        if b.is_silenced():
            continue
        for pa in b.passives:
            k = str(pa.get("kind", ""))
            if not k.startswith("bar_turn_start_"):
                continue
            v1 = int(pa.get("v1", 0))
            v2 = int(pa.get("v2", 0))
            dur = int(pa.get("dur", 1))
            cnt = int(pa.get("count", 3))

            if k == "bar_turn_start_burn_opp":
                eu = _opp_unit(eng, opp_side, b.slot)
                if eu is not None:
                    eng._apply_status(opp_side, eu, "burn", 2, source_side=side)
            elif k == "bar_turn_start_high_def_mana":
                pct = int(pa.get("pct", 50))
                if b.max_def > 0 and (b.deff * 100) >= (b.max_def * pct):
                    p.temp_mana += max(1, v1 or 1)
            elif k == "bar_turn_start_heal_self":
                eng._heal_unit_with_hooks(side, b, v1 or 6)
            elif k == "bar_turn_start_adj_def_heal":
                for au in _adj_allies(eng, side, b.slot):
                    au.apply_perm_buff(0, v1 or 3)
                    eng._heal_unit_with_hooks(side, au, v2 or 4)
            elif k == "bar_turn_start_heal_adj":
                for au in _adj_allies(eng, side, b.slot):
                    eng._heal_unit_with_hooks(side, au, v1 or 5)
            elif k == "bar_turn_start_frozen_dmg_top3":
                frz = [eu for eu in _living(eng, opp_side) if eu.frozen > 0]
                frz.sort(key=lambda x: (x.atk + x.deff, x.tier, -x.slot), reverse=True)
                for eu in frz[:cnt]:
                    eng._damage_unit(opp_side, eu, v1 or 4, source_side=side, killer_unit=b, is_aoe=True)
            elif k == "bar_turn_start_frozen_opp_weaken_once":
                eu = _opp_unit(eng, opp_side, b.slot)
                if eu is not None and eu.frozen > 0:
                    if not getattr(eu, "_bar_frz_wk_done", False):
                        eu._bar_frz_wk_done = True
                        _apply_weaken(eu, v1 or 3, min_atk=0)
            elif k == "bar_turn_start_weaken_strongest":
                st = _strongest([eu for eu in _living(eng, opp_side) if not eu.is_barrier])
                if st is not None:
                    _apply_weaken(st, v1 or 3, min_atk=int(pa.get("min_atk", 1)))
            elif k == "bar_turn_start_skill_lock_strongest":
                cands = [eu for eu in _living(eng, opp_side) if not eu.is_barrier and eu.actives]
                st = _strongest(cands)
                if st is not None:
                    eng._apply_status(opp_side, st, "skill_lock", dur or 1, source_side=side)
                    if st.deff > 0:
                        eng._damage_unit(opp_side, st, v1 or 4, source_side=side, killer_unit=b)
            elif k == "bar_turn_start_aoe_anti_heal":
                for eu in list(_living(eng, opp_side)):
                    eng._apply_status(opp_side, eu, "anti_heal", dur or 1, source_side=side)
            elif k == "bar_turn_start_cleanse_adj":
                for au in _adj_allies(eng, side, b.slot):
                    if au.cleanse():
                        bar_on_cleanse(eng, side, au)
            elif k == "bar_turn_start_heal_leader":
                eng._heal_commander_with_hooks(side, v1 or 4)
            elif k == "bar_turn_start_blind_top3_dmg":
                bl = [eu for eu in _living(eng, opp_side) if eu.blind_turns > 0]
                bl.sort(key=lambda x: (x.atk + x.deff, x.tier, -x.slot), reverse=True)
                for eu in bl[:cnt]:
                    eng._damage_unit(opp_side, eu, v1 or 4, source_side=side, killer_unit=b, is_aoe=True)


# =====================================================================
# 3. TURN END (Pre-status-tick so frozen/blind/burn checks work cleanly)
# =====================================================================
def bar_on_turn_end(eng: Any, side: int, unspent_mana: int) -> None:
    p = eng.players[side]
    opp_side = 1 - side
    for b in list(_living(eng, side)):
        if b.is_silenced():
            continue
        for pa in b.passives:
            k = str(pa.get("kind", ""))
            v1 = int(pa.get("v1", 0))
            v2 = int(pa.get("v2", 0))
            cnt = int(pa.get("count", 3))
            cap = int(pa.get("cap", 3))

            if k == "bar_eot_burn_leader_ping":
                living_e = _living(eng, opp_side)
                if any(eu.burn_turns > 0 for eu in living_e):
                    eng._damage_commander(opp_side, v1 or 8, source_side=side)
                elif living_e:
                    st_e = max(living_e, key=lambda x: (x.atk + x.deff, x.tier, -x.slot))
                    eng._apply_status(opp_side, st_e, "burn", 2, source_side=side)
            elif k == "bar_eot_burn_extra_dmg":
                brn = [eu for eu in _living(eng, opp_side) if eu.burn_turns > 0]
                brn.sort(key=lambda x: (x.atk + x.deff, x.tier, -x.slot), reverse=True)
                for eu in brn[:cap]:
                    eng._damage_unit(opp_side, eu, v1 or 4, source_side=side, killer_unit=b, is_aoe=True)
            elif k == "bar_unspent_mana_heal_self":
                if unspent_mana >= max(1, v2 or 1):
                    eng._heal_unit_with_hooks(side, b, v1 or 5)
            elif k == "bar_unspent_mana_draw":
                if unspent_mana >= max(1, v2 or 2) and len(p.hand) < p.hand_limit():
                    eng._draw_card(side, check_deckout=False)
            elif k == "bar_eot_heal_self":
                eng._heal_unit_with_hooks(side, b, v1 or 5)
            elif k == "bar_eot_heal_all_and_leader":
                for au in _living(eng, side):
                    if au.deff < au.max_def:
                        eng._heal_unit_with_hooks(side, au, v1 or 5)
                eng._heal_commander_with_hooks(side, v2 or 5)
            elif k == "bar_eot_frozen_leader_ping":
                if any(eu.frozen > 0 for eu in _living(eng, opp_side)):
                    eng._damage_commander(opp_side, v1 or 3, source_side=side)
            elif k == "bar_eot_heal_per_frozen":
                fc = sum(1 for eu in _living(eng, opp_side) if eu.frozen > 0)
                if fc > 0:
                    eng._heal_unit_with_hooks(side, b, min(cap or 8, fc * (v1 or 4)))
            elif k == "bar_eot_aoe_per_manual_skill":
                used = min(cap or 3, int(getattr(p, "_manual_skills_turn", 0)))
                if used > 0:
                    dmg = used * (v1 or 3)
                    for eu in list(_living(eng, opp_side)):
                        eng._damage_unit(opp_side, eu, dmg, source_side=side, killer_unit=b, is_aoe=True)
            elif k == "bar_eot_dark_cursed_top3_dmg":
                cursed = [eu for eu in _living(eng, opp_side) if _has_dark_curse(eu)]
                cursed.sort(key=lambda x: (x.atk + x.deff, x.tier, -x.slot), reverse=True)
                for eu in cursed[:cnt]:
                    eng._damage_unit(opp_side, eu, v1 or 3, source_side=side, killer_unit=b, is_aoe=True)
            elif k == "bar_eot_2dark_curses_leader_draw":
                if any(_dark_curse_count(eu) >= 2 for eu in _living(eng, opp_side)):
                    eng._damage_commander(opp_side, v1 or 6, source_side=side)
                    if len(p.hand) < p.hand_limit():
                        eng._draw_card(side, check_deckout=False)
            elif k == "bar_eot_high_hp_burn_strongest":
                pct = int(pa.get("pct", 70))
                if p.max_hp > 0 and (p.hp * 100) >= (p.max_hp * pct):
                    st = _strongest([eu for eu in _living(eng, opp_side) if eu.burn_turns <= 0])
                    if st is not None:
                        eng._apply_status(opp_side, st, "burn", 2, source_side=side)
            elif k == "bar_eot_pure_board_buff_top2":
                allies = _living(eng, side)
                if allies and all(not _has_any_negative(au) for au in allies):
                    nb = [au for au in allies if not au.is_barrier]
                    nb.sort(key=lambda x: (x.atk + x.deff, x.tier, -x.slot), reverse=True)
                    for au in nb[:2]:
                        au.apply_perm_buff(v1 or 2, v2 or 2)
            elif k == "bar_eot_wounded_opp_dmg":
                eu = _opp_unit(eng, opp_side, b.slot)
                if eu is not None and eu.deff < eu.max_def:
                    eng._damage_unit(opp_side, eu, v1 or 4, source_side=side, killer_unit=b)
            elif k == "bar_eot_wounded_top2_dmg":
                wnd = [eu for eu in _living(eng, opp_side) if eu.deff < eu.max_def]
                wnd.sort(key=lambda x: (x.atk + x.deff, x.tier, -x.slot), reverse=True)
                for eu in wnd[: (cnt or 2)]:
                    eng._damage_unit(opp_side, eu, v1 or 3, source_side=side, killer_unit=b, is_aoe=True)
            elif k == "bar_eot_blind_bleed_top3_and_buff":
                targs = [eu for eu in _living(eng, opp_side) if eu.blind_turns > 0 or eu.bleed_turns > 0]
                targs.sort(key=lambda x: (x.atk + x.deff, x.tier, -x.slot), reverse=True)
                hit_any = False
                for eu in targs[: (cnt or 3)]:
                    hit_any = True
                    eng._damage_unit(opp_side, eu, v1 or 4, source_side=side, killer_unit=b, is_aoe=True)
                if hit_any:
                    wk = _weakest([au for au in _living(eng, side) if not au.is_barrier and au.element == b.element])
                    if wk is not None:
                        wk.apply_perm_buff(v2 or 2, 0)


# =====================================================================
# 4. COMBAT RETALIATE & ON SURVIVE HIT
# =====================================================================
def bar_on_combat_retaliate(eng: Any, def_side: int, defender: MonsterUnit, att_side: int, attacker: MonsterUnit) -> None:
    if defender.is_silenced() or attacker is None or attacker.deff <= 0:
        return
    att_p = eng.players[att_side]
    for pa in defender.passives:
        k = str(pa.get("kind", ""))
        if not k.startswith("bar_retaliate_"):
            continue
        v1 = int(pa.get("v1", 0))
        dur = int(pa.get("dur", 1))

        if k == "bar_retaliate_burn":
            eng._apply_status(att_side, attacker, "burn", 2, source_side=def_side)
        elif k == "bar_retaliate_poison":
            if not attacker.is_barrier:
                eng._apply_status(att_side, attacker, "poison", 1, source_side=def_side)
        elif k == "bar_retaliate_root_thorns":
            if _once_turn(defender, "ret_rt", eng.turn):
                eng._apply_status(att_side, attacker, "root", dur or 1, source_side=def_side)
                if attacker.deff > 0:
                    eng._damage_unit(att_side, attacker, v1 or 4, source_side=def_side, killer_unit=defender)
        elif k == "bar_retaliate_weaken":
            _apply_weaken(attacker, v1 or 2, min_atk=0)
        elif k == "bar_retaliate_flat_dmg":
            eng._damage_unit(att_side, attacker, v1 or 5, source_side=def_side, killer_unit=defender)
        elif k == "bar_retaliate_freeze_1x":
            if _once_turn(defender, "ret_frz", eng.turn):
                eng._apply_status(att_side, attacker, "freeze", dur or 1, source_side=def_side)
        elif k == "bar_retaliate_silence_1x":
            if _once_turn(defender, "ret_sil", eng.turn):
                eng._apply_status(att_side, attacker, "silence", dur or 1, source_side=def_side)
        elif k == "bar_retaliate_chain_2":
            if _once_turn(defender, "ret_ch2", eng.turn):
                dmg = v1 or 4
                eng._damage_unit(att_side, attacker, dmg, source_side=def_side, killer_unit=defender, is_aoe=True)
                for adj_s in (attacker.slot - 1, attacker.slot + 1):
                    if 0 <= adj_s < BOARD_SLOTS and att_p.board[adj_s] is not None and att_p.board[adj_s].deff > 0 and not att_p.board[adj_s].is_spy:
                        eng._damage_unit(att_side, att_p.board[adj_s], dmg, source_side=def_side, killer_unit=defender, is_aoe=True)
                        break
        elif k == "bar_retaliate_anti_heal":
            eng._apply_status(att_side, attacker, "anti_heal", dur or 2, source_side=def_side)
        elif k == "bar_retaliate_contagion_1x":
            if not attacker.is_barrier and _once_turn(defender, "ret_cnt", eng.turn):
                eng._apply_status(att_side, attacker, "contagion", dur or 3, source_side=def_side)
        elif k == "bar_retaliate_vulnerable_1x":
            if not attacker.status_immune and _once_turn(defender, "ret_vul", eng.turn):
                attacker.vulnerable_turns = max(attacker.vulnerable_turns, dur or 1)
        elif k == "bar_retaliate_bounce_1x_match":
            if not getattr(defender, "_bar_bounce_used", False) and attacker.tier <= int(pa.get("cap", 5)) and attacker.rooted <= 0:
                defender._bar_bounce_used = True
                if 0 <= attacker.slot < BOARD_SLOTS and att_p.board[attacker.slot] is attacker:
                    att_p.board[attacker.slot] = None
                    if not attacker.is_token and attacker.card_id > 0 and len(att_p.hand) < att_p.hand_limit():
                        att_p.hand.append(HandCard(card_id=attacker.card_id, cost_mod=0))
                    bar_on_enemy_bounce(eng, def_side)
        elif k == "bar_retaliate_bleed_1x":
            if not attacker.is_barrier and _once_turn(defender, "ret_bld", eng.turn):
                eng._apply_status(att_side, attacker, "bleed", dur or 3, source_side=def_side)
        elif k == "bar_retaliate_blind_weaken_1x":
            if _once_turn(defender, "ret_blw", eng.turn):
                if not attacker.is_barrier:
                    eng._apply_status(att_side, attacker, "blind", dur or 1, source_side=def_side)
                _apply_weaken(attacker, v1 or 2, min_atk=int(pa.get("min_atk", 1)))


def bar_on_survive_hit(eng: Any, def_side: int, defender: MonsterUnit, dealt: int, is_combat: bool, att_side: int = -1, attacker: Optional[MonsterUnit] = None) -> None:
    if dealt <= 0 or defender.deff <= 0 or defender.is_silenced():
        return
    p = eng.players[def_side]
    opp_side = 1 - def_side
    for pa in defender.passives:
        k = str(pa.get("kind", ""))
        if not k.startswith("bar_survive_"):
            continue
        v1 = int(pa.get("v1", 0))
        dur = int(pa.get("dur", 1))

        if k == "bar_survive_hit_leader_ping":
            if _once_turn(defender, "surv_lp", eng.turn):
                eng._damage_commander(opp_side, v1 or 5, source_side=def_side)
        elif k == "bar_survive_hit_adj_perm_def":
            if _once_turn(defender, "surv_ad", eng.turn):
                for au in _adj_allies(eng, def_side, defender.slot):
                    au.apply_perm_buff(0, v1 or 3)
        elif is_combat and k == "bar_survive_combat_bank_mana":
            if _once_turn(defender, "surv_bm", eng.turn):
                p.cov_mana_bank_next += max(1, v1 or 1)
        elif is_combat and attacker is not None and attacker.deff > 0:
            if k == "bar_survive_combat_disarm":
                if not attacker.is_barrier and _once_turn(defender, "surv_dis", eng.turn):
                    eng._apply_status(att_side, attacker, "disarm", dur or 1, source_side=def_side)
            elif k == "bar_survive_combat_skill_lock_dmg":
                if _once_turn(defender, "surv_sl", eng.turn):
                    eng._apply_status(att_side, attacker, "skill_lock", dur or 1, source_side=def_side)
                    if attacker.deff > 0:
                        eng._damage_unit(att_side, attacker, v1 or 3, source_side=def_side, killer_unit=defender)
            elif k == "bar_survive_combat_blind_leader":
                if _once_turn(defender, "surv_bl", eng.turn):
                    if not attacker.is_barrier:
                        eng._apply_status(att_side, attacker, "blind", dur or 1, source_side=def_side)
                    eng._damage_commander(opp_side, v1 or 3, source_side=def_side)


# =====================================================================
# 5. LAST BREATH & ON UNIT DEATH
# =====================================================================
def bar_on_last_breath(eng: Any, owner_side: int, u: MonsterUnit) -> None:
    if u.is_silenced():
        return
    p = eng.players[owner_side]
    opp_side = 1 - owner_side
    for pa in u.passives:
        k = str(pa.get("kind", ""))
        if not k.startswith("bar_lb_"):
            continue
        v1 = int(pa.get("v1", 0))
        v2 = int(pa.get("v2", 0))
        dur = int(pa.get("dur", 1))

        if k == "bar_lb_dmg_opp_or_leader":
            eu = _opp_unit(eng, opp_side, u.slot)
            if eu is not None:
                eng._damage_unit(opp_side, eu, v1 or 8, source_side=owner_side, killer_unit=u)
            else:
                eng._damage_commander(opp_side, v2 or 5, source_side=owner_side)
        elif k == "bar_lb_draw":
            if len(p.hand) < p.hand_limit():
                eng._draw_card(owner_side, check_deckout=False)
        elif k == "bar_lb_spawn_sprout":
            if 0 <= u.slot < BOARD_SLOTS and p.board[u.slot] is None:
                tok = MonsterUnit(
                    card_id=0, name="Nature Sprout", owner=owner_side, slot=u.slot,
                    element=2, tribe=-1, playstyle=-1, role=0, tier=1, mana=1,
                    atk=int(pa.get("atk", 4)), deff=int(pa.get("def", 8)),
                    is_token=True, summoned_turn=eng.turn,
                )
                p.board[u.slot] = tok
        elif k == "bar_lb_poison_top2":
            cands = [eu for eu in _living(eng, opp_side) if not eu.is_barrier]
            cands.sort(key=lambda x: (x.atk + x.deff, x.tier, -x.slot), reverse=True)
            for eu in cands[:2]:
                eng._apply_status(opp_side, eu, "poison", 1, source_side=owner_side)
        elif k == "bar_lb_weakest_def_leader_hp":
            wk = _weakest(_living(eng, owner_side))
            if wk is not None:
                wk.apply_perm_buff(0, v1 or 6)
            eng._heal_commander_with_hooks(owner_side, v2 or 5)
        elif k == "bar_lb_freeze_strongest":
            st = _strongest(_living(eng, opp_side))
            if st is not None:
                eng._apply_status(opp_side, st, "freeze", dur or 1, source_side=owner_side)
        elif k == "bar_lb_chain_zap_2":
            cands = sorted(_living(eng, opp_side), key=lambda x: (x.deff, x.atk, x.slot))
            for eu in cands[:2]:
                eng._damage_unit(opp_side, eu, v1 or 5, source_side=owner_side, killer_unit=u, is_aoe=True)
        elif k == "bar_lb_vulnerable_dmg_strongest":
            st = _strongest(_living(eng, opp_side))
            if st is not None:
                if not st.status_immune:
                    st.vulnerable_turns = max(st.vulnerable_turns, dur or 1)
                eng._damage_unit(opp_side, st, v1 or 4, source_side=owner_side, killer_unit=u)
        elif k == "bar_lb_heal_leader":
            eng._heal_commander_with_hooks(owner_side, v1 or 10)
        elif k == "bar_lb_stealth_strongest":
            cands = [au for au in _living(eng, owner_side) if not au.is_barrier and not au.taunt]
            st = _strongest(cands)
            if st is not None:
                st.stealth = True
                st.stealth_turns = max(st.stealth_turns, dur or 1)
        elif k == "bar_lb_blind_dmg_strongest":
            cands = [eu for eu in _living(eng, opp_side) if not eu.is_barrier]
            st = _strongest(cands)
            if st is not None:
                eng._apply_status(opp_side, st, "blind", dur or 1, source_side=owner_side)
                if st.deff > 0:
                    eng._damage_unit(opp_side, st, v1 or 4, source_side=owner_side, killer_unit=u)


def bar_on_unit_death(eng: Any, dead_side: int, dead_u: MonsterUnit, killer_side: int) -> None:
    if dead_u.is_spy:
        return
    # A. Friendly barriers watching ally death
    for b in list(_living(eng, dead_side)):
        if b is dead_u or b.is_silenced():
            continue
        for pa in b.passives:
            if pa.get("kind") == "bar_ally_death_heal_self" and _once_turn(b, "ad_hs", eng.turn):
                eng._heal_unit_with_hooks(dead_side, b, int(pa.get("v1", 6)))

    # B. Opposing barriers watching enemy death
    opp_side = 1 - dead_side
    opp_p = eng.players[opp_side]
    for b in list(_living(eng, opp_side)):
        if b.is_silenced():
            continue
        for pa in b.passives:
            k = str(pa.get("kind", ""))
            v1 = int(pa.get("v1", 0))
            v2 = int(pa.get("v2", 0))
            if k == "bar_enemy_burn_death_leader" and dead_u.burn_turns > 0:
                if _once_turn(b, "eb_dl", eng.turn):
                    eng._damage_commander(dead_side, v1 or 5, source_side=opp_side)
            elif k == "bar_on_kill_leader_dmg" and killer_side == opp_side:
                if _once_turn(b, "kl_ld", eng.turn):
                    eng._damage_commander(dead_side, v1 or 3, source_side=opp_side)
            elif k == "bar_frozen_enemy_death_draw_heal" and dead_u.frozen > 0:
                if _once_turn(b, "frz_dh", eng.turn):
                    if len(opp_p.hand) < opp_p.hand_limit():
                        eng._draw_card(opp_side, check_deckout=False)
                    eng._heal_unit_with_hooks(opp_side, b, v1 or 6)
            elif k == "bar_dark_cursed_death_heal_buff" and _has_dark_curse(dead_u):
                if _once_turn(b, "dc_dh", eng.turn):
                    eng._heal_commander_with_hooks(opp_side, v1 or 5)
                    wk = _weakest([au for au in _living(eng, opp_side) if not au.is_barrier])
                    if wk is not None:
                        wk.apply_perm_buff(v2 or 2, 0)


# =====================================================================
# 6. EVENT HOOKS (Manual Skill, Spell, Bounce, Evade, Relocate, Cleanse, Heal, Hit Leader, HP Paid)
# =====================================================================
def bar_on_manual_skill(eng: Any, side: int, caster: MonsterUnit) -> None:
    p = eng.players[side]
    p._manual_skills_turn = int(getattr(p, "_manual_skills_turn", 0)) + 1
    opp_side = 1 - side
    for b in list(_living(eng, side)):
        if b.is_silenced():
            continue
        for pa in b.passives:
            k = str(pa.get("kind", ""))
            v1 = int(pa.get("v1", 0))
            if k == "bar_manual_skill_zap_weakest" and _once_turn(b, "ms_zw", eng.turn):
                wk = _weakest(_living(eng, opp_side))
                if wk is not None:
                    eng._damage_unit(opp_side, wk, v1 or 3, source_side=side, killer_unit=b)
            elif k == "bar_elem_manual_skill_leader_zap" and caster.element == b.element and _once_turn(b, "ems_lz", eng.turn):
                eng._damage_commander(opp_side, v1 or 3, source_side=side)
            elif k == "bar_first_manual_skill_temp_mana" and _once_turn(b, "fms_tm", eng.turn):
                p.temp_mana += max(1, v1 or 1)
            elif k == "bar_manual_skill_caster_atk" and not caster.is_barrier and _once_turn(b, "ms_ca", eng.turn):
                caster.apply_perm_buff(v1 or 2, 0)
            elif k == "bar_two_manual_skills_draw" and p._manual_skills_turn >= 2 and _once_turn(b, "tms_dr", eng.turn):
                if len(p.hand) < p.hand_limit():
                    eng._draw_card(side, check_deckout=False)


def bar_on_spell_cast(eng: Any, side: int) -> None:
    for b in list(_living(eng, side)):
        if b.is_silenced():
            continue
        for pa in b.passives:
            k = str(pa.get("kind", ""))
            v1 = int(pa.get("v1", 0))
            if k == "bar_on_spell_heal_self" and _once_turn(b, "sp_hs", eng.turn):
                eng._heal_unit_with_hooks(side, b, v1 or 5)
            elif k == "bar_on_spell_heal_leader" and _once_turn(b, "sp_hl", eng.turn):
                eng._heal_commander_with_hooks(side, v1 or 3)


def bar_on_enemy_bounce(eng: Any, side: int) -> None:
    opp_side = 1 - side
    opp = eng.players[opp_side]
    for b in list(_living(eng, side)):
        if b.is_silenced():
            continue
        for pa in b.passives:
            k = str(pa.get("kind", ""))
            v1 = int(pa.get("v1", 0))
            v2 = int(pa.get("v2", 0))
            if k == "bar_on_bounce_heal_leader_ally" and _once_turn(b, "bn_hl", eng.turn):
                eng._heal_commander_with_hooks(side, v1 or 5)
                inj = [au for au in _living(eng, side) if au.deff < au.max_def]
                wk = _weakest(inj)
                if wk is not None:
                    eng._heal_unit_with_hooks(side, wk, v2 or 4)
            elif k == "bar_on_bounce_mana_lock" and _once_turn(b, "bn_ml", eng.turn):
                opp.locked_mana_next = min(3, opp.locked_mana_next + max(1, v1 or 1))
            elif k == "bar_on_bounce_leader_dmg" and _once_turn(b, "bn_ld", eng.turn):
                eng._damage_commander(opp_side, v1 or 6, source_side=side)


def bar_on_evade(eng: Any, def_side: int, evader: MonsterUnit, att_side: int, attacker: Optional[MonsterUnit]) -> None:
    for b in list(_living(eng, def_side)):
        if b.is_silenced():
            continue
        for pa in b.passives:
            k = str(pa.get("kind", ""))
            v1 = int(pa.get("v1", 0))
            v2 = int(pa.get("v2", 0))
            if k == "bar_on_evade_dmg_attacker" and attacker is not None and attacker.deff > 0 and _once_turn(b, "ev_da", eng.turn):
                eng._damage_unit(att_side, attacker, v1 or 4, source_side=def_side, killer_unit=b)
            elif k == "bar_on_evade_buff_and_leader" and _once_turn(b, "ev_bl", eng.turn):
                if not evader.is_barrier:
                    evader.apply_perm_buff(v1 or 3, 0)
                eng._damage_commander(att_side, v2 or 4, source_side=def_side)


def bar_on_relocate(eng: Any, side: int, moved_unit: MonsterUnit) -> None:
    if moved_unit is None or moved_unit.deff <= 0:
        return
    for b in list(_living(eng, side)):
        if b.is_silenced():
            continue
        for pa in b.passives:
            if pa.get("kind") == "bar_on_relocate_atk_buff" and not moved_unit.is_barrier and _once_turn(b, "rel_ab", eng.turn):
                moved_unit.apply_perm_buff(int(pa.get("v1", 3)), 0)


def bar_on_cleanse(eng: Any, side: int, cleansed_unit: MonsterUnit) -> None:
    opp_side = 1 - side
    for b in list(_living(eng, side)):
        if b.is_silenced():
            continue
        for pa in b.passives:
            if pa.get("kind") == "bar_on_cleanse_dmg_strongest" and _once_turn(b, "cln_ds", eng.turn):
                st = _strongest(_living(eng, opp_side))
                if st is not None:
                    eng._damage_unit(opp_side, st, int(pa.get("v1", 4)), source_side=side, killer_unit=b)


def bar_on_actual_heal(eng: Any, side: int, healed_amt: int) -> None:
    if healed_amt <= 0:
        return
    for b in list(_living(eng, side)):
        if b.is_silenced():
            continue
        for pa in b.passives:
            if pa.get("kind") == "bar_on_heal_weakest_atk" and _once_turn(b, "hl_wa", eng.turn):
                wk = _weakest([au for au in _living(eng, side) if not au.is_barrier])
                if wk is not None:
                    wk.apply_perm_buff(int(pa.get("v1", 2)), 0)


def bar_on_hit_leader(eng: Any, side: int) -> None:
    p = eng.players[side]
    for b in list(_living(eng, side)):
        if b.is_silenced():
            continue
        for pa in b.passives:
            if pa.get("kind") == "bar_on_hit_leader_draw" and _once_turn(b, "hl_dr", eng.turn):
                if len(p.hand) < p.hand_limit():
                    eng._draw_card(side, check_deckout=False)


def bar_on_hp_paid(eng: Any, side: int, amt: int) -> None:
    if amt <= 0:
        return
    opp_side = 1 - side
    for b in list(_living(eng, side)):
        if b.is_silenced():
            continue
        for pa in b.passives:
            if pa.get("kind") == "bar_on_hp_paid_dmg_strongest" and _once_turn(b, "hp_ds", eng.turn):
                st = _strongest(_living(eng, opp_side))
                if st is not None:
                    eng._damage_unit(opp_side, st, int(pa.get("v1", 4)), source_side=side, killer_unit=b)


# =====================================================================
# 7. CONTINUOUS AURAS & ADJACENT GUARD
# =====================================================================
def bar_get_atk_mod(eng: Any, side: int, u: MonsterUnit) -> int:
    mod = 0
    if not u.is_barrier:
        for au in _adj_allies(eng, side, u.slot):
            if not au.is_silenced():
                for pa in au.passives:
                    if pa.get("kind") == "bar_adj_atk_aura":
                        mod += int(pa.get("v1", 4))
    eu = _opp_unit(eng, 1 - side, u.slot)
    if eu is not None and not eu.is_silenced():
        for pa in eu.passives:
            if pa.get("kind") == "bar_opp_weaken_aura":
                mod -= int(pa.get("v1", 4))
    return mod


def bar_get_dmg_reduce(eng: Any, side: int, u: MonsterUnit) -> int:
    red = 0
    for au in _adj_allies(eng, side, u.slot):
        if not au.is_silenced():
            for pa in au.passives:
                if pa.get("kind") == "bar_adj_dmg_reduce_aura":
                    red += int(pa.get("v1", 2))
    return red


def bar_get_evasion_bonus(eng: Any, side: int, u: MonsterUnit) -> int:
    if u is None or u.is_barrier:
        return 0
    ev = 0
    for au in _adj_allies(eng, side, u.slot):
        if not au.is_silenced():
            for pa in au.passives:
                if pa.get("kind") == "bar_adj_evasion_aura":
                    ev += int(pa.get("pct", 15))
    return ev


def bar_get_bypass_pct(eng: Any, side: int, u: MonsterUnit) -> int:
    if u.is_barrier:
        return 0
    bp = 0
    for au in _adj_allies(eng, side, u.slot):
        if not au.is_silenced():
            for pa in au.passives:
                if pa.get("kind") == "bar_adj_bypass_aura":
                    bp = max(bp, int(pa.get("pct", 35)))
    return bp


def bar_has_adj_status_immune(eng: Any, side: int, u: MonsterUnit) -> bool:
    for au in _adj_allies(eng, side, u.slot):
        if not au.is_silenced():
            for pa in au.passives:
                if pa.get("kind") == "bar_adj_status_immune_aura":
                    return True
    return False


def bar_try_adj_guard_50(eng: Any, side: int, victim: MonsterUnit, amt: int) -> int:
    """Light #1217: first combat hit vs adjacent ally transfers 50% damage to this Barrier (no double trigger)."""
    if amt < 2 or victim.is_barrier:
        return amt
    for au in _adj_allies(eng, side, victim.slot):
        if not au.is_silenced():
            for pa in au.passives:
                if pa.get("kind") == "bar_adj_guard_50_1x" and _once_turn(au, "adj_g50", eng.turn):
                    half = amt // 2
                    au.deff = max(0, au.deff - half)
                    if au.deff <= 0:
                        eng._destroy_unit(side, au, killer_side=1 - side)
                    return amt - half
    return amt
