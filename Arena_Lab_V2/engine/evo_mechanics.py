# -*- coding: utf-8 -*-
"""
Modular V5.1 Evolving Monsters (80/80) Mechanics Engine for Python Arena Lab.
100% 1-to-1 structural mirror of Unity's EvoMechanicsEngine.cs.
Handles all 72 evo_* passives, 54 evo_* actives, and 15 new tribe/evo conditions.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple
from .card_model import BOARD_SLOTS, HandCard, MonsterUnit, pct_of

# Target side mapping for all 54 new evo_* Active Skills
EVO_ACTIVE_TARGET_SIDE: Dict[str, str] = {
    # SingleEnemy (target = enemy slot 0..5)
    "evo_weaken_atk": "enemy",
    "evo_corrode_strongest": "none",
    "evo_sand_blast_strongest_antiheal": "none",
    "evo_def_crush_electric": "none",
    "evo_def_crush_earth": "none",
    "evo_swarm_count_strike": "enemy",
    "evo_swallow_corrode": "enemy",
    "evo_swallow_crush": "enemy",
    "evo_abyssal_crush_weaken": "enemy",
    "evo_blood_pact_ice_enemy": "enemy",
    "evo_wounded_exec_electric": "enemy",
    "evo_swap_atk_def_multi": "enemy",
    "evo_steal_buffs_multi": "enemy",
    "evo_execute_pct": "enemy",
    "evo_bounce_enemy_tax_1t": "enemy",
    # SingleAlly (target = ally slot 0..5)
    "evo_swap_ally_gust_opp": "ally",
    "evo_grant_damage_immune_1t": "ally",
    "evo_copy_tribe_hand_disc": "ally",
    "evo_grant_tribe_haste_ds": "ally",
    "evo_trigger_tribe_lb_multi": "ally",
    # Global / Multi / Self (target = none)
    "evo_burn_multi": "none",
    "evo_heal_allies": "none",
    "evo_blood_pact_leader": "none",
    "evo_tribe_all_def": "none",
    "evo_adj_tribe_dmg_red": "none",
    "evo_fragile_multi": "none",
    "evo_chain_lightning_2": "none",
    "evo_freeze_multi": "none",
    "evo_cleanse_multi": "none",
    "evo_blind_multi": "none",
    "evo_silence_multi": "none",
    "evo_self_and_adj_def": "none",
    "evo_skill_lock_multi": "none",
    "evo_beam_opp_and_leader": "none",
    "evo_disarm_multi": "none",
    "evo_status_immune_multi": "none",
    "evo_root_multi": "none",
    "evo_lane_lock_multi": "none",
    "evo_recall_ally_disc": "none",
    "evo_heal_all_tribe": "none",
    "evo_hybrid_elems_corrode_2": "none",
    "evo_hybrid_elems_sand_burst_2": "none",
    "evo_tribe_next_skill_disc": "none",
    "evo_revive_strongest_tribe": "none",
    "evo_tribe_count_fire_opp": "none",
    "evo_self_taunt_dur": "none",
    "evo_transfer_def_to_adj": "none",
    "evo_aoe_skills_used_electric": "none",
    "evo_equalize_weakest_def": "none",
    "evo_all_enemies_atk_damp_1t": "none",
    "evo_tribe_evasion_1t": "none",
    "evo_grave_tribe_fire_strongest": "none",
    "evo_each_tribe_freeze_opp": "none",
    "evo_max_tribe_def_ice_aoe": "none",
    "evo_pull_weakest_to_strongest_tribe": "none",
    "evo_poison_multi": "none",
    "evo_prime_tribe_skill_echo": "none",
    "evo_corrode_all_enemies": "none",
    "evo_sandstorm_aoe_blind": "none",
    "evo_light_tribe_cleanse_shield": "none",
}


def _adj_allies(eng: Any, side: int, slot: int) -> List[MonsterUnit]:
    p = eng.players[side]
    out: List[MonsterUnit] = []
    for s in (slot - 1, slot + 1):
        if 0 <= s < BOARD_SLOTS and p.board[s] is not None and p.board[s].deff > 0:
            out.append(p.board[s])
    return out


def _adj_enemies_of_slot(eng: Any, enemy_side: int, slot: int) -> List[MonsterUnit]:
    ep = eng.players[enemy_side]
    out: List[MonsterUnit] = []
    for s in (slot - 1, slot + 1):
        if 0 <= s < BOARD_SLOTS and ep.board[s] is not None and ep.board[s].deff > 0:
            out.append(ep.board[s])
    return out


def _living_enemies(eng: Any, enemy_side: int, include_stealth: bool = True) -> List[MonsterUnit]:
    return [
        u for u in eng.players[enemy_side].board_units()
        if u.deff > 0 and not u.is_spy and (include_stealth or not u.stealth)
    ]


def _strongest_unit(units: List[MonsterUnit]) -> Optional[MonsterUnit]:
    if not units:
        return None
    return max(units, key=lambda x: (x.tier, x.base_atk + x.base_def, x.atk + x.deff, x.card_id))


def _weakest_unit(units: List[MonsterUnit]) -> Optional[MonsterUnit]:
    if not units:
        return None
    return min(units, key=lambda x: (x.deff, x.slot))


def _corrode_unit(u: MonsterUnit, amount: int) -> None:
    if u is None or u.deff <= 0 or amount <= 0:
        return
    u.max_def = max(1, u.max_def - amount)
    u.deff = min(u.deff, u.max_def)


def _weaken_unit_atk(u: MonsterUnit, amount: int) -> None:
    if u is None or u.deff <= 0 or u.is_barrier or amount <= 0:
        return
    u.atk = max(1, u.atk - amount)
    u.weakened += amount


def _is_cursed_or_weakened(u: MonsterUnit) -> bool:
    return bool(
        u.weakened > 0 or u.burn > 0 or u.poison > 0 or u.bleed > 0
        or u.contagion_turns > 0 or u.frozen > 0 or u.silenced > 0
        or u.rooted > 0 or u.vulnerable_turns > 0 or u.blind_turns > 0
        or u.disarm_turns > 0 or u.skill_locked_turns > 0 or u.sleep_turns > 0
    )


def _hybrid_distinct_elems(eng: Any, side: int, tribe_id: int) -> int:
    elems = {
        u.element for u in eng.players[side].board_units()
        if u.deff > 0 and u.tribe == tribe_id
    }
    return len(elems)


def _cleanse_unit(u: MonsterUnit) -> None:
    u.burn = 0
    u.poison = 0
    u.bleed = 0
    u.contagion_turns = 0
    u.frozen = 0
    u.silenced = 0
    u.rooted = 0
    u.vulnerable_turns = 0
    u.blind_turns = 0
    u.disarm_turns = 0
    u.skill_locked_turns = 0
    u.sleep_turns = 0
    u.berserk_turns = 0
    u.anti_heal_turns = 0
    u.weakened = 0


def _check_phase_out_returns(eng: Any, side: int) -> None:
    """Return any swallowed/phased-out units belonging to `side` whose timer expired."""
    p = eng.players[side]
    pending = getattr(p, "_evo_phased_out", None)
    if not pending:
        return
    still: List[Dict[str, Any]] = []
    for rec in pending:
        if eng.turn >= rec["return_turn"]:
            cid = rec["card_id"]
            corrode_amt = rec.get("corrode", 0)
            crush_amt = rec.get("crush_dmg", 0)
            empties = p.empty_slots()
            if empties and p.board_count() < p.board_limit():
                cd = eng.db.get(cid)
                if cd is not None:
                    nu = eng._summon_monster(side, cd, empties[0])
                    if nu is not None and corrode_amt > 0:
                        _corrode_unit(nu, corrode_amt)
                    if nu is not None and crush_amt > 0:
                        eng._damage_unit(side, nu, crush_amt, source_side=1 - side)
            elif len(p.hand) < p.hand_limit():
                p.hand.append(HandCard(card_id=cid))
        else:
            still.append(rec)
    p._evo_phased_out = still


# =====================================================================
# 1. TURN START & TURN END HOOKS
# =====================================================================
def evo_on_turn_start(eng: Any, side: int) -> None:
    p = eng.players[side]
    opp_side = 1 - side
    opp = eng.players[opp_side]

    # Reset per-turn evo counters
    p._evo_skills_executed_turn = 0
    p._evo_tribe_summons_turn = {}
    p._evo_echo_tribe_primed = False
    p._evo_next_skill_disc = 0
    p._evo_next_tribe_skill_disc = {}
    p._evo_first_mage_disc = 0

    # Apply queued temp mana / tax from prior turn
    queued_mana = int(getattr(p, "_evo_next_turn_mana", 0))
    if queued_mana != 0:
        if queued_mana > 0:
            p.temp_mana += queued_mana
        else:
            p.mana = max(0, p.mana + queued_mana)
        p._evo_next_turn_mana = 0

    # Clear 1-turn hand bounce taxes from prior opponent turn
    for hc in p.hand:
        if getattr(hc, "_evo_tax_turn", -1) >= 0 and eng.turn > getattr(hc, "_evo_tax_turn", -1):
            hc.cost_mod = max(0, hc.cost_mod - getattr(hc, "_evo_tax_amt", 0))
            hc._evo_tax_turn = -1
            hc._evo_tax_amt = 0

    # Return phased-out units (#653 Abyssal Trench)
    _check_phase_out_returns(eng, side)

    # Decay per-unit 1-turn evo buffs
    for u in list(p.board_units()):
        u._evo_dmg_immune_turns = max(0, int(getattr(u, "_evo_dmg_immune_turns", 0)) - 1)
        u._evo_temp_evasion = 0
        u._evo_temp_dmg_red = max(0, int(getattr(u, "_evo_temp_dmg_red", 0)) - 1) if getattr(u, "_evo_temp_dmg_red_dur", 0) <= 1 else int(getattr(u, "_evo_temp_dmg_red", 0))
        u._evo_temp_dmg_red_dur = max(0, int(getattr(u, "_evo_temp_dmg_red_dur", 0)) - 1)
        if u._evo_temp_dmg_red_dur == 0:
            u._evo_temp_dmg_red = 0
        u._evo_atk_damp_1t = 0
        u._evo_lb_triggered_turn = -1
        if getattr(u, "_evo_taunt_dur", 0) > 0:
            u._evo_taunt_dur -= 1
            if u._evo_taunt_dur == 0 and not any(pa.get("kind") in ("taunt", "taunt_evasion", "taunt_reflect_pct") for pa in u.passives):
                u.taunt = bool(u.cov_taunt_applied)

    # Trigger turn-start evo_* passives
    for u in list(p.board_units()):
        if u.deff <= 0 or u.is_silenced():
            continue
        for pa in list(u.passives):
            pk = pa.get("kind", "")
            v1 = int(pa.get("v1", 0))
            if pk == "evo_turn_self_def":
                u.apply_perm_buff(0, v1)
            elif pk == "evo_turn_self_both":
                u.apply_perm_buff(v1, v1)
            elif pk == "evo_turn_tribe_atk":
                for au in p.board_units():
                    if au.deff > 0 and au.tribe == u.tribe and not au.is_barrier:
                        au.apply_perm_buff(v1, 0)
            elif pk == "evo_turn_tribe_def":
                for au in p.board_units():
                    if au.deff > 0 and au.tribe == u.tribe:
                        au.apply_perm_buff(0, v1)
            elif pk == "evo_turn_adj_tribe_atk":
                for au in _adj_allies(eng, side, u.slot):
                    if au.tribe == u.tribe and not au.is_barrier:
                        au.apply_perm_buff(v1, 0)
            elif pk == "evo_turn_blood_tribe_atk":
                hp_cost = int(pa.get("self_hp", 8))
                if p.hp > hp_cost:
                    p.hp -= hp_cost
                    evo_on_hp_paid(eng, side, hp_cost)
                    for au in p.board_units():
                        if au.deff > 0 and au.tribe == u.tribe and not au.is_barrier:
                            au.apply_perm_buff(v1, 0)
            elif pk == "evo_turn_hybrid_2elem_heal":
                if _hybrid_distinct_elems(eng, side, u.tribe) >= 2:
                    for au in list(p.board_units()):
                        if au.deff > 0 and au.tribe == u.tribe:
                            eng._heal_unit_with_hooks(side, au, v1)
            elif pk == "evo_turn_hybrid_2elem_atk":
                if _hybrid_distinct_elems(eng, side, u.tribe) >= 2:
                    for au in p.board_units():
                        if au.deff > 0 and au.tribe == u.tribe and not au.is_barrier:
                            au.apply_perm_buff(v1, 0)
            elif pk == "evo_turn_start_swamp_mend":
                u.poison = 0
                u.bleed = 0
                u.bleed_turns = 0
                eng._heal_unit_with_hooks(side, u, v1)
            elif pk == "evo_turn_weaken_opp":
                eu = opp.board[u.slot] if 0 <= u.slot < BOARD_SLOTS else None
                if eu is not None and eu.deff > 0:
                    _weaken_unit_atk(eu, v1)
            elif pk == "evo_turn_corrode_opp":
                eu = opp.board[u.slot] if 0 <= u.slot < BOARD_SLOTS else None
                if eu is not None and eu.deff > 0:
                    _corrode_unit(eu, v1)
            elif pk == "evo_turn_sand_scour_opp":
                eu = opp.board[u.slot] if 0 <= u.slot < BOARD_SLOTS else None
                if eu is not None and eu.deff > 0:
                    eng._damage_unit(opp_side, eu, v1, source_side=side, killer_unit=u)
            elif pk == "evo_turn_cleanse_scope":
                sc = str(pa.get("scope", "self"))
                if sc == "self":
                    _cleanse_unit(u)
                elif sc == "self_and_adj":
                    _cleanse_unit(u)
                    for au in _adj_allies(eng, side, u.slot):
                        _cleanse_unit(au)
                else:
                    for au in p.board_units():
                        if au.deff > 0:
                            _cleanse_unit(au)
                    p.anti_heal_turns = 0
            elif pk == "evo_turn_first_mage_disc":
                disc = int(pa.get("disc", 1))
                p._evo_first_mage_disc = max(int(getattr(p, "_evo_first_mage_disc", 0)), disc)


def evo_on_turn_end(eng: Any, side: int) -> None:
    p = eng.players[side]
    opp_side = 1 - side
    opp = eng.players[opp_side]

    for u in list(p.board_units()):
        if u.deff <= 0:
            continue
        if not u.is_silenced():
            for pa in list(u.passives):
                pk = pa.get("kind", "")
                v1 = int(pa.get("v1", 0))
                if pk == "evo_eot_regen":
                    eng._heal_unit_with_hooks(side, u, v1)
                elif pk == "evo_eot_fire_opp":
                    eu = opp.board[u.slot] if 0 <= u.slot < BOARD_SLOTS else None
                    if eu is not None and eu.deff > 0:
                        eng._damage_unit(opp_side, eu, v1, source_side=side, killer_unit=u)
                elif pk == "evo_eot_dmg_cursed_all":
                    for eu in _living_enemies(eng, opp_side):
                        if _is_cursed_or_weakened(eu):
                            eng._damage_unit(opp_side, eu, v1, source_side=side, killer_unit=u, is_aoe=True)
                elif pk == "evo_eot_tribe_corrode_strongest":
                    t_cnt = sum(1 for au in p.board_units() if au.deff > 0 and au.tribe == u.tribe)
                    st_e = _strongest_unit(_living_enemies(eng, opp_side))
                    if st_e is not None and t_cnt > 0:
                        _corrode_unit(st_e, t_cnt * v1)
                elif pk == "evo_eot_tribe_sand_strike_strongest":
                    t_cnt = sum(1 for au in p.board_units() if au.deff > 0 and au.tribe == u.tribe)
                    st_e = _strongest_unit(_living_enemies(eng, opp_side))
                    if st_e is not None and t_cnt > 0:
                        eng._damage_unit(opp_side, st_e, t_cnt * v1, source_side=side, killer_unit=u)
                elif pk == "evo_eot_parasite_steal_def":
                    eu = opp.board[u.slot] if 0 <= u.slot < BOARD_SLOTS else None
                    if eu is not None and eu.deff > 0:
                        steal = min(v1, max(0, eu.max_def - 1))
                        if steal > 0:
                            _corrode_unit(eu, steal)
                            u.apply_perm_buff(0, steal)
                elif pk == "evo_unspent_mana_ward":
                    if (p.mana + p.temp_mana) > 0:
                        u.apply_perm_buff(0, v1)

        # End-of-turn Tribe evolution conditions
        if u.is_evolving and u.evo_stage < 3 and not u.evo_evolved_this_turn and not u.is_silenced():
            ec = u.evo_cond
            if ec == "tribe_wide_board_4_eot":
                if sum(1 for au in p.board_units() if au.deff > 0 and au.tribe == u.tribe) >= 4:
                    eng._advance_evo(side, u, ec, 1)
            elif ec == "tribe_wide_board_3_eot":
                if sum(1 for au in p.board_units() if au.deff > 0 and au.tribe == u.tribe) >= 3:
                    eng._advance_evo(side, u, ec, 1)
            elif ec == "tribe_pair_eot":
                if sum(1 for au in p.board_units() if au.deff > 0 and au.tribe == u.tribe) >= 2:
                    eng._advance_evo(side, u, ec, 1)
            elif ec == "tribe_adj_eot":
                if any(au.tribe == u.tribe for au in _adj_allies(eng, side, u.slot)):
                    eng._advance_evo(side, u, ec, 1)
            elif ec == "tribe_hybrid_2elems_eot":
                if _hybrid_distinct_elems(eng, side, u.tribe) >= 2:
                    eng._advance_evo(side, u, ec, 1)
            elif ec == "tribe_hybrid_3elems_eot":
                if _hybrid_distinct_elems(eng, side, u.tribe) >= 3:
                    eng._advance_evo(side, u, ec, 1)


# =====================================================================
# 2. SUMMON, SPELL, HP-PAID, BOUNCE, HEAL, RELOCATE, EVADE HOOKS
# =====================================================================
def evo_on_summon(eng: Any, side: int, summoned: MonsterUnit) -> None:
    p = eng.players[side]
    opp_side = 1 - side
    if summoned is None or summoned.deff <= 0:
        return
    tr = summoned.tribe
    ts_map = getattr(p, "_evo_tribe_summons_turn", None)
    if ts_map is None:
        ts_map = {}
        p._evo_tribe_summons_turn = ts_map
    ts_map[tr] = ts_map.get(tr, 0) + 1

    for u in list(p.board_units()):
        if u.deff <= 0:
            continue
        # Tribe summon evolution conditions
        if u is not summoned and u.is_evolving and u.tribe == tr:
            if u.evo_cond == "tribe_ally_summons":
                eng._advance_evo(side, u, "tribe_ally_summons", 1)
            elif u.evo_cond == "tribe_turn_summon_burst" and ts_map[tr] >= 2:
                if getattr(u, "_evo_burst_done_turn", -1) != eng.turn:
                    u._evo_burst_done_turn = eng.turn
                    eng._advance_evo(side, u, "tribe_turn_summon_burst", 1)
        if u.is_silenced():
            continue
        for pa in list(u.passives):
            pk = pa.get("kind", "")
            v1 = int(pa.get("v1", 0))
            if pk == "evo_adj_tribe_summon_atk" and u is not summoned and summoned.tribe == u.tribe and abs(summoned.slot - u.slot) == 1:
                if not summoned.is_barrier:
                    summoned.apply_perm_buff(v1, 0)
            elif pk == "evo_tribe_summon_blood_fire_strongest" and u is not summoned and summoned.tribe == u.tribe:
                hp_cost = int(pa.get("self_hp", 6))
                if p.hp > hp_cost:
                    p.hp -= hp_cost
                    evo_on_hp_paid(eng, side, hp_cost)
                    st_e = _strongest_unit(_living_enemies(eng, opp_side))
                    if st_e is not None:
                        eng._damage_unit(opp_side, st_e, v1, source_side=side, killer_unit=u)
            elif pk == "evo_tribe_summon_dark_leader" and u is not summoned and summoned.tribe == u.tribe:
                eng._damage_commander(opp_side, v1, source_side=side)
            elif pk == "evo_tribe_summon_cleanse_weakest_def" and u is not summoned and summoned.tribe == u.tribe:
                same_tr = [au for au in p.board_units() if au.deff > 0 and au.tribe == u.tribe]
                wk = _weakest_unit(same_tr)
                if wk is not None:
                    _cleanse_unit(wk)
                    wk.apply_perm_buff(0, v1)
            elif pk == "evo_hybrid_summon_elems_atk" and u is not summoned and summoned.tribe == u.tribe:
                el_cnt = _hybrid_distinct_elems(eng, side, u.tribe)
                if el_cnt > 0 and not summoned.is_barrier:
                    summoned.apply_perm_buff(el_cnt * v1, 0)


def evo_on_spell_cast(eng: Any, side: int) -> None:
    p = eng.players[side]
    opp_side = 1 - side
    for u in list(p.board_units()):
        if u.deff <= 0 or u.is_silenced():
            continue
        for pa in list(u.passives):
            pk = pa.get("kind", "")
            v1 = int(pa.get("v1", 0))
            if pk == "evo_spell_heal_weakest":
                wk = _weakest_unit([au for au in p.board_units() if au.deff > 0 and au.deff < au.max_def])
                if wk is not None:
                    eng._heal_unit_with_hooks(side, wk, v1)
            elif pk == "evo_spell_weaken_strongest":
                st_e = _strongest_unit(_living_enemies(eng, opp_side))
                if st_e is not None:
                    _weaken_unit_atk(st_e, v1)


def evo_on_hp_paid(eng: Any, side: int, amount: int) -> None:
    if amount <= 0:
        return
    p = eng.players[side]
    opp_side = 1 - side
    for u in list(p.board_units()):
        if u.deff <= 0:
            continue
        if u.is_evolving and u.evo_cond == "commander_hp_lost":
            eng._advance_evo(side, u, "commander_hp_lost", 1)
        if not u.is_silenced():
            for pa in list(u.passives):
                if pa.get("kind") == "evo_hp_pay_freeze_weakest":
                    if getattr(u, "_evo_hp_freeze_turn", -1) != eng.turn:
                        u._evo_hp_freeze_turn = eng.turn
                        cnt = int(pa.get("count", 1))
                        dur = int(pa.get("dur", 1))
                        cands = sorted(
                            [eu for eu in _living_enemies(eng, opp_side) if eu.frozen <= 0],
                            key=lambda x: (x.deff, x.slot),
                        )
                        for eu in cands[:cnt]:
                            eng._apply_status(opp_side, eu, "freeze", dur, source_side=side)


def evo_on_enemy_bounced(eng: Any, bounce_owner_side: int) -> None:
    p = eng.players[bounce_owner_side]
    opp = eng.players[1 - bounce_owner_side]
    for u in list(p.board_units()):
        if u.deff <= 0 or u.is_silenced():
            continue
        for pa in list(u.passives):
            if pa.get("kind") == "evo_on_enemy_bounce_mana_tax":
                v1 = int(pa.get("v1", 1))
                opp._evo_next_turn_mana = int(getattr(opp, "_evo_next_turn_mana", 0)) - v1


def evo_on_actual_heal(eng: Any, side: int, unit: MonsterUnit, healed_amt: int) -> None:
    if healed_amt <= 0 or unit is None or unit.deff <= 0 or unit.is_silenced():
        return
    for pa in list(unit.passives):
        if pa.get("kind") == "evo_on_actual_heal_atk":
            unit.apply_perm_buff(int(pa.get("v1", 1)), 0)


def evo_on_relocate(eng: Any, side: int, unit: MonsterUnit) -> None:
    if unit is None or unit.deff <= 0 or unit.is_silenced():
        return
    opp_side = 1 - side
    opp = eng.players[opp_side]
    for pa in list(unit.passives):
        if pa.get("kind") == "evo_relocate_gust_opp":
            eu = opp.board[unit.slot] if 0 <= unit.slot < BOARD_SLOTS else None
            if eu is not None and eu.deff > 0:
                eng._damage_unit(opp_side, eu, int(pa.get("v1", 5)), source_side=side, killer_unit=unit)


def evo_on_evade(eng: Any, def_side: int, defender: MonsterUnit, atk_side: int, attacker: MonsterUnit) -> None:
    if defender is None or defender.deff <= 0 or defender.is_silenced():
        return
    if attacker is None or attacker.deff <= 0:
        return
    for pa in list(defender.passives):
        if pa.get("kind") == "evo_evade_counter_air":
            eng._damage_unit(atk_side, attacker, int(pa.get("v1", 5)), source_side=def_side, killer_unit=defender)


# =====================================================================
# 3. COMBAT, DAMAGE REDUCTION, EVASION, DEATH & SKILL HOOKS
# =====================================================================
def evo_extra_evasion(eng: Any, side: int, u: MonsterUnit) -> int:
    if u is None or u.deff <= 0 or u.is_barrier:
        return 0
    ev = int(getattr(u, "_evo_temp_evasion", 0))
    if not u.is_silenced():
        for pa in u.passives:
            if pa.get("kind") == "evo_air_first_evade_pct" and getattr(u, "_evo_first_evade_turn", -1) != eng.turn:
                ev += int(pa.get("pct", 30))
    for au in eng.players[side].board_units():
        if au.deff <= 0 or au.is_silenced():
            continue
        for pa in au.passives:
            if pa.get("kind") == "evo_aura_tribe_evasion" and au.tribe == u.tribe:
                ev += int(pa.get("pct", 15))
    return ev


def evo_extra_dmg_reduce(eng: Any, owner_side: int, u: MonsterUnit, killer_unit: Optional[MonsterUnit], is_dot: bool) -> int:
    if is_dot or u is None or u.deff <= 0:
        return 0
    red = int(getattr(u, "_evo_temp_dmg_red", 0))
    if killer_unit is not None and int(getattr(killer_unit, "_evo_atk_damp_1t", 0)) > 0:
        red += int(getattr(killer_unit, "_evo_atk_damp_1t", 0))
    if not u.is_silenced():
        for pa in u.passives:
            pk = pa.get("kind", "")
            if pk == "evo_dmg_reduce_from_weakened" and killer_unit is not None and killer_unit.weakened > 0:
                red += int(pa.get("v1", 4))
            elif pk == "evo_spell_dmg_reduce" and eng._dmg_cause in ("spell", "active"):
                red += int(pa.get("v1", 2))
            elif pk == "evo_first_hit_armor" and getattr(u, "_evo_first_armor_turn", -1) != eng.turn:
                u._evo_first_armor_turn = eng.turn
                red += int(pa.get("v1", 3))
    for au in eng.players[owner_side].board_units():
        if au.deff <= 0 or au.is_silenced():
            continue
        for pa in au.passives:
            if pa.get("kind") == "evo_aura_tribe_dmg_reduce" and au.tribe == u.tribe:
                red += int(pa.get("v1", 2))
    return red


def evo_check_undying_save(eng: Any, owner_side: int, u: MonsterUnit) -> bool:
    """#1481 evo_undying_scope: once per benefited unit per match."""
    if getattr(u, "_evo_undying_used", False):
        return False
    for au in eng.players[owner_side].board_units():
        if au.deff <= 0 or au.is_silenced():
            continue
        for pa in au.passives:
            if pa.get("kind") == "evo_undying_scope":
                sc = str(pa.get("scope", "self"))
                covered = (
                    (sc == "self" and au is u)
                    or (sc == "self_and_adj" and (au is u or abs(au.slot - u.slot) == 1))
                    or (sc == "self_and_weakest" and (au is u or u is _weakest_unit([x for x in eng.players[owner_side].board_units() if x is not au and x.deff > 0])))
                )
                if covered:
                    u._evo_undying_used = True
                    return True
    return False


def evo_attack_bonus_dmg(eng: Any, side: int, attacker: MonsterUnit, defender: MonsterUnit) -> int:
    if attacker is None or defender is None or attacker.deff <= 0:
        return 0
    bonus = 0
    if not attacker.is_silenced():
        for pa in attacker.passives:
            pk = pa.get("kind", "")
            v1 = int(pa.get("v1", 0))
            if pk == "evo_curse_bonus_dmg" and _is_cursed_or_weakened(defender):
                bonus += v1
            elif pk == "evo_barrier_breaker" and defender.is_barrier:
                bonus += v1
            elif pk == "evo_frozen_bonus_dmg" and defender.frozen > 0:
                bonus += v1
            elif pk == "evo_blind_bonus_dmg" and defender.blind_turns > 0:
                bonus += v1
            elif pk == "evo_corroded_bonus_dmg" and defender.max_def < defender.base_def:
                bonus += v1
            elif pk == "evo_wounded_sand_bonus_dmg" and defender.deff < defender.max_def:
                bonus += v1
    for au in eng.players[side].board_units():
        if au.deff <= 0 or au.is_silenced():
            continue
        for pa in au.passives:
            pk = pa.get("kind", "")
            v1 = int(pa.get("v1", 0))
            if pk == "evo_tribe_wounded_bonus_dmg" and au.tribe == attacker.tribe and defender.deff < defender.max_def:
                bonus += v1
            elif pk == "evo_aura_tribe_barrier_breaker" and au.tribe == attacker.tribe and defender.is_barrier:
                bonus += v1
    return bonus


def evo_on_attack_after(eng: Any, side: int, attacker: MonsterUnit, defender: MonsterUnit, def_was_wounded: bool) -> None:
    p = eng.players[side]
    opp_side = 1 - side
    opp = eng.players[opp_side]
    if attacker is None:
        return

    # Self attack passives
    if attacker.deff > 0 and not attacker.is_silenced():
        for pa in list(attacker.passives):
            pk = pa.get("kind", "")
            v1 = int(pa.get("v1", 0))
            if pk == "evo_hit_corrode" and defender is not None and defender.deff > 0:
                _corrode_unit(defender, v1)
            elif pk == "evo_hit_anti_heal" and defender is not None and defender.deff > 0:
                defender.anti_heal_turns = max(defender.anti_heal_turns, max(1, int(pa.get("dur", 1))))
            elif pk == "evo_fragile_siphon_def" and defender is not None and defender.deff > 0 and defender.vulnerable_turns > 0:
                _corrode_unit(defender, v1)
                attacker.apply_perm_buff(0, v1)
            elif pk == "evo_attack_adj_tribe_def":
                for au in _adj_allies(eng, side, attacker.slot):
                    if au.tribe == attacker.tribe:
                        au.apply_perm_buff(0, v1)
            elif pk == "evo_attack_zap_leader":
                eng._damage_commander(opp_side, v1, source_side=side)
            elif pk == "evo_adj_tribe_attack_electric_splash" and defender is not None:
                if any(au.tribe == attacker.tribe for au in _adj_allies(eng, side, attacker.slot)):
                    for adj_e in _adj_enemies_of_slot(eng, opp_side, defender.slot):
                        eng._damage_unit(opp_side, adj_e, v1, source_side=side, killer_unit=attacker, is_aoe=True)

    # Board-wide tribe attack passives & evolution triggers
    for u in list(p.board_units()):
        if u.deff <= 0:
            continue
        if u.is_evolving and u.tribe == attacker.tribe:
            if u.evo_cond == "tribe_attacks":
                eng._advance_evo(side, u, "tribe_attacks", 1)
            elif u.evo_cond == "tribe_attack_wounded" and def_was_wounded:
                eng._advance_evo(side, u, "tribe_attack_wounded", 1)
        if u.is_silenced():
            continue
        for pa in list(u.passives):
            pk = pa.get("kind", "")
            v1 = int(pa.get("v1", 0))
            if pk == "evo_tribe_attack_self_atk" and u is not attacker and attacker.tribe == u.tribe:
                u.apply_perm_buff(v1, 0)
            elif pk == "evo_tribe_attack_weaken_target" and attacker.tribe == u.tribe and defender is not None and defender.deff > 0:
                _weaken_unit_atk(defender, v1)
            elif pk == "evo_adj_tribe_attack_assist" and u is not attacker and attacker.tribe == u.tribe and abs(attacker.slot - u.slot) == 1:
                eu = opp.board[u.slot] if 0 <= u.slot < BOARD_SLOTS else None
                if eu is not None and eu.deff > 0:
                    eng._damage_unit(opp_side, eu, v1, source_side=side, killer_unit=u)
            elif pk == "evo_adj_tribe_attack_self_atk" and u is not attacker and attacker.tribe == u.tribe and abs(attacker.slot - u.slot) == 1:
                u.apply_perm_buff(v1, 0)


def evo_on_damage_taken(
    eng: Any, owner_side: int, u: MonsterUnit, source_side: int,
    killer_unit: Optional[MonsterUnit], actual_dealt: int, reduced_amt: int, is_combat: bool
) -> None:
    if u is None or u.deff <= 0 or u.is_silenced() or actual_dealt <= 0:
        return
    p = eng.players[owner_side]
    for pa in list(u.passives):
        pk = pa.get("kind", "")
        v1 = int(pa.get("v1", 0))
        if pk == "evo_hit_adj_def":
            for au in _adj_allies(eng, owner_side, u.slot):
                au.apply_perm_buff(0, v1)
        elif pk == "evo_hit_self_def":
            u.apply_perm_buff(0, v1)
        elif pk == "evo_hit_next_mana":
            p._evo_next_turn_mana = int(getattr(p, "_evo_next_turn_mana", 0)) + v1
        elif is_combat and killer_unit is not None and killer_unit.deff > 0 and killer_unit.owner != owner_side:
            if pk == "evo_hit_freeze":
                dur = int(pa.get("dur", 1))
                eng._apply_status(killer_unit.owner, killer_unit, "freeze", dur, source_side=owner_side)
                if int(pa.get("splash", 0)) > 0:
                    adjs = _adj_enemies_of_slot(eng, killer_unit.owner, killer_unit.slot)
                    if adjs:
                        eng._apply_status(killer_unit.owner, adjs[0], "freeze", dur, source_side=owner_side)
            elif pk == "evo_hit_blind":
                dur = int(pa.get("dur", 1))
                eng._apply_status(killer_unit.owner, killer_unit, "blind", dur, source_side=owner_side)
                if int(pa.get("splash", 0)) > 0:
                    adjs = _adj_enemies_of_slot(eng, killer_unit.owner, killer_unit.slot)
                    if adjs:
                        eng._apply_status(killer_unit.owner, adjs[0], "blind", dur, source_side=owner_side)
            elif pk == "evo_hit_root":
                eng._apply_status(killer_unit.owner, killer_unit, "root", int(pa.get("dur", 1)), source_side=owner_side)
            elif pk == "evo_hit_distort_both":
                _weaken_unit_atk(killer_unit, v1)
                _corrode_unit(killer_unit, v1)
            elif pk == "evo_reflect_reduced_mult" and reduced_amt > 0:
                ref_d = max(1, pct_of(reduced_amt, int(pa.get("pct", 100))))
                eng._damage_unit(killer_unit.owner, killer_unit, ref_d, source_side=owner_side, is_dot=True)


def evo_on_unit_death(eng: Any, dead_side: int, dead_u: MonsterUnit, killer_side: int, killer_u: Optional[MonsterUnit]) -> None:
    if dead_u is None:
        return
    # 1. Dead unit's own Last Breath evo_* passives
    if not dead_u.is_silenced():
        for pa in list(dead_u.passives):
            if pa.get("kind") == "evo_lb_dmg_strongest":
                st_e = _strongest_unit(_living_enemies(eng, 1 - dead_side))
                if st_e is not None:
                    eng._damage_unit(1 - dead_side, st_e, int(pa.get("v1", 6)), source_side=dead_side)

    # 2. Allied board reactions on dead_side (Tribe deaths)
    dp = eng.players[dead_side]
    for u in list(dp.board_units()):
        if u is dead_u or u.deff <= 0:
            continue
        if u.is_evolving and u.evo_cond == "tribe_ally_deaths" and u.tribe == dead_u.tribe:
            eng._advance_evo(dead_side, u, "tribe_ally_deaths", 1)
        if u.is_silenced():
            continue
        for pa in list(u.passives):
            pk = pa.get("kind", "")
            v1 = int(pa.get("v1", 0))
            if u.tribe == dead_u.tribe:
                if pk == "evo_tribe_death_self_atk":
                    u.apply_perm_buff(v1, 0)
                elif pk == "evo_tribe_death_self_def":
                    u.apply_perm_buff(0, v1)
                elif pk == "evo_tribe_death_self_both":
                    u.apply_perm_buff(v1, v1)
                elif pk == "evo_tribe_death_heal_leader":
                    eng._heal_commander_with_hooks(dead_side, v1)
                elif pk == "evo_tribe_death_fire_all_enemies":
                    for eu in _living_enemies(eng, 1 - dead_side):
                        eng._damage_unit(1 - dead_side, eu, v1, source_side=dead_side, killer_unit=u, is_aoe=True)

    # 3. Killer side reactions (kills + cursed deaths)
    if killer_side in (0, 1) and killer_side != dead_side:
        kp = eng.players[killer_side]
        if killer_u is not None and killer_u.deff > 0 and not killer_u.is_silenced():
            for pa in list(killer_u.passives):
                if pa.get("kind") == "evo_kill_splash_fire":
                    for adj_e in _adj_enemies_of_slot(eng, dead_side, dead_u.slot):
                        eng._damage_unit(dead_side, adj_e, int(pa.get("v1", 5)), source_side=killer_side, killer_unit=killer_u, is_aoe=True)
        for u in list(kp.board_units()):
            if u.deff <= 0:
                continue
            if killer_u is not None and u.is_evolving and u.evo_cond == "tribe_kills" and u.tribe == killer_u.tribe:
                eng._advance_evo(killer_side, u, "tribe_kills", 1)
            if u.is_silenced():
                continue
            for pa in list(u.passives):
                pk = pa.get("kind", "")
                v1 = int(pa.get("v1", 0))
                if pk == "evo_cursed_death_steal_base_atk" and _is_cursed_or_weakened(dead_u):
                    gain = max(1, pct_of(dead_u.base_atk, int(pa.get("pct", 25))))
                    u.apply_perm_buff(gain, 0)
                elif killer_u is not None and u.tribe == killer_u.tribe:
                    if pk == "evo_tribe_kill_electric_leader":
                        eng._damage_commander(dead_side, v1, source_side=killer_side)
                    elif pk == "evo_tribe_kill_all_tribe_both":
                        for au in kp.board_units():
                            if au.deff > 0 and au.tribe == u.tribe and not au.is_barrier:
                                au.apply_perm_buff(v1, v1)


def evo_on_skill_activated(eng: Any, side: int, caster: MonsterUnit, op: Dict[str, Any], is_manual: bool) -> None:
    p = eng.players[side]
    opp_side = 1 - side
    p._evo_skills_executed_turn = int(getattr(p, "_evo_skills_executed_turn", 0)) + 1

    if not is_manual:
        return  # Auto-procs / Echo copies never trigger manual-skill passives or re-prime Echo!

    # Evolution triggers on manual skill activation
    if caster.is_evolving and caster.evo_cond == "self_ability_used":
        eng._advance_evo(side, caster, "self_ability_used", 1)

    for u in list(p.board_units()):
        if u.deff <= 0:
            continue
        if u.is_evolving and u.evo_cond == "tribe_abilities_used" and u.tribe == caster.tribe:
            eng._advance_evo(side, u, "tribe_abilities_used", 1)
        if u.is_silenced():
            continue
        for pa in list(u.passives):
            pk = pa.get("kind", "")
            v1 = int(pa.get("v1", 0))
            if pk == "evo_skill_zap_leader":
                eng._damage_commander(opp_side, v1, source_side=side)
            elif pk == "evo_ally_skill_zap_weakest":
                wk = _weakest_unit(_living_enemies(eng, opp_side))
                if wk is not None:
                    eng._damage_unit(opp_side, wk, v1, source_side=side, killer_unit=u)
            elif pk == "evo_manual_skill_next_disc":
                if getattr(u, "_evo_disc_turn", -1) != eng.turn:
                    u._evo_disc_turn = eng.turn
                    p._evo_next_skill_disc = max(int(getattr(p, "_evo_next_skill_disc", 0)), int(pa.get("disc", 1)))
            elif u.tribe == caster.tribe:
                if pk == "evo_tribe_skill_zap_weakest":
                    wk = _weakest_unit(_living_enemies(eng, opp_side))
                    if wk is not None:
                        eng._damage_unit(opp_side, wk, v1, source_side=side, killer_unit=u)
                elif pk == "evo_tribe_skill_all_tribe_atk":
                    for au in p.board_units():
                        if au.deff > 0 and au.tribe == u.tribe and not au.is_barrier:
                            au.apply_perm_buff(v1, 0)
                elif pk == "evo_tribe_skill_all_tribe_def":
                    for au in p.board_units():
                        if au.deff > 0 and au.tribe == u.tribe:
                            au.apply_perm_buff(0, v1)


# =====================================================================
# 4. ALL 54 EVO_* ACTIVE SKILLS EXECUTOR & PRECONDITION GUARD
# =====================================================================
def evo_can_use_active(eng: Any, side: int, u: MonsterUnit, op: Dict[str, Any]) -> bool:
    p = eng.players[side]
    opp_side = 1 - side
    k = str(op.get("kind", ""))
    enemies = _living_enemies(eng, opp_side, include_stealth=False)
    all_enemies = _living_enemies(eng, opp_side, include_stealth=True)

    if k in ("evo_burn_multi", "evo_weaken_atk", "evo_corrode_strongest", "evo_sand_blast_strongest_antiheal", "evo_swarm_count_strike",
             "evo_swallow_corrode", "evo_swallow_crush", "evo_abyssal_crush_weaken", "evo_fragile_multi", "evo_chain_lightning_2", "evo_freeze_multi",
             "evo_blind_multi", "evo_silence_multi", "evo_skill_lock_multi", "evo_disarm_multi",
             "evo_root_multi", "evo_swap_atk_def_multi", "evo_hybrid_elems_corrode_2", "evo_hybrid_elems_sand_burst_2",
             "evo_aoe_skills_used_electric", "evo_all_enemies_atk_damp_1t", "evo_each_tribe_freeze_opp",
             "evo_max_tribe_def_ice_aoe", "evo_pull_weakest_to_strongest_tribe", "evo_poison_multi",
             "evo_corrode_all_enemies", "evo_sandstorm_aoe_blind", "evo_grave_tribe_fire_strongest", "evo_steal_buffs_multi",
             "evo_bounce_enemy_tax_1t", "evo_execute_pct"):
        if not all_enemies:
            return False
    if k in ("evo_blood_pact_leader", "evo_blood_pact_ice_enemy"):
        if p.hp <= int(op.get("self_hp", 10)):
            return False
        if k == "evo_blood_pact_ice_enemy" and not enemies:
            return False
    elif k == "evo_wounded_exec_electric":
        return any(eu.deff < eu.max_def for eu in enemies)
    elif k == "evo_execute_pct":
        pct = int(op.get("pct", 35))
        return any(eu.max_def > 0 and (eu.deff * 100) < (eu.max_def * pct) for eu in enemies)
    elif k == "evo_lane_lock_multi":
        return bool(eng.players[opp_side].empty_slots())
    elif k == "evo_swap_ally_gust_opp":
        return any(au is not u and au.rooted <= 0 for au in p.board_units()) and u.rooted <= 0
    elif k == "evo_recall_ally_disc":
        return len(p.hand) < p.hand_limit() and any(au is not u and au.rooted <= 0 and not au.is_spy for au in p.board_units())
    elif k == "evo_copy_tribe_hand_disc":
        return len(p.hand) < p.hand_limit() and any(au.tribe == u.tribe and not au.is_spy and au.card_id > 0 for au in p.board_units())
    elif k == "evo_revive_strongest_tribe":
        return p.board_count() < p.board_limit() and any(
            (eng.db.get(cid) is not None and eng.db.get(cid).type == "monster" and eng.db.get(cid).tribe == u.tribe)
            for cid in p.graveyard
        )
    elif k == "evo_trigger_tribe_lb_multi":
        return any(au.tribe == u.tribe and getattr(au, "_evo_lb_triggered_turn", -1) != eng.turn for au in p.board_units())
    elif k == "evo_prime_tribe_skill_echo":
        return not bool(getattr(p, "_evo_echo_tribe_primed", False))
    elif k == "evo_bounce_enemy_tax_1t":
        return any(eu.rooted <= 0 for eu in enemies)
    return True


def evo_execute_active(eng: Any, side: int, u: MonsterUnit, op: Dict[str, Any], target_slot: int = -1) -> bool:
    """Executes any evo_* active skill. Returns True if handled."""
    k = str(op.get("kind", ""))
    if not k.startswith("evo_"):
        return False
    p = eng.players[side]
    opp_side = 1 - side
    opp = eng.players[opp_side]
    v1 = int(op.get("v1", 0))
    cnt = int(op.get("count", 1))
    dur = int(op.get("dur", 1))
    pct = int(op.get("pct", 0))

    def pick_enemy() -> Optional[MonsterUnit]:
        if 0 <= target_slot < BOARD_SLOTS and opp.board[target_slot] is not None and opp.board[target_slot].deff > 0 and not opp.board[target_slot].stealth:
            return opp.board[target_slot]
        return _strongest_unit(_living_enemies(eng, opp_side, include_stealth=False)) or _strongest_unit(_living_enemies(eng, opp_side, include_stealth=True))

    def pick_ally(require_tribe: bool = False, exclude_self: bool = False) -> Optional[MonsterUnit]:
        if 0 <= target_slot < BOARD_SLOTS and p.board[target_slot] is not None and p.board[target_slot].deff > 0:
            cand = p.board[target_slot]
            if (not exclude_self or cand is not u) and (not require_tribe or cand.tribe == u.tribe):
                return cand
        cands = [au for au in p.board_units() if au.deff > 0 and (not exclude_self or au is not u) and (not require_tribe or au.tribe == u.tribe)]
        return _strongest_unit(cands)

    # --- Dispatch all 54 evo_* actives ---
    if k == "evo_burn_multi":
        cands = _living_enemies(eng, opp_side)
        eng.rng.shuffle(cands)
        for eu in cands[:cnt]:
            eng._apply_status(opp_side, eu, "burn", dur, source_side=side)
    elif k == "evo_weaken_atk":
        eu = pick_enemy()
        if eu is not None:
            _weaken_unit_atk(eu, v1)
    elif k == "evo_heal_allies":
        cands = sorted([au for au in p.board_units() if au.deff > 0], key=lambda x: (x.deff / max(1, x.max_def), x.slot))
        for au in cands[:cnt]:
            eng._heal_unit_with_hooks(side, au, v1)
    elif k == "evo_corrode_strongest":
        eu = _strongest_unit(_living_enemies(eng, opp_side))
        if eu is not None:
            _corrode_unit(eu, v1)
    elif k == "evo_sand_blast_strongest_antiheal":
        eu = _strongest_unit(_living_enemies(eng, opp_side))
        if eu is not None:
            eng._damage_unit(opp_side, eu, v1, source_side=side, killer_unit=u)
            if eu.deff > 0:
                eu.anti_heal_turns = max(eu.anti_heal_turns, dur)
    elif k == "evo_blood_pact_leader":
        hp_c = int(op.get("self_hp", 10))
        if p.hp > hp_c:
            p.hp -= hp_c
            evo_on_hp_paid(eng, side, hp_c)
            eng._damage_commander(opp_side, v1, source_side=side)
    elif k == "evo_tribe_all_def":
        for au in p.board_units():
            if au.deff > 0 and au.tribe == u.tribe:
                au.apply_perm_buff(0, v1)
    elif k == "evo_adj_tribe_dmg_red":
        for au in _adj_allies(eng, side, u.slot):
            if au.tribe == u.tribe:
                au._evo_temp_dmg_red = max(int(getattr(au, "_evo_temp_dmg_red", 0)), v1)
                au._evo_temp_dmg_red_dur = max(int(getattr(au, "_evo_temp_dmg_red_dur", 0)), dur)
    elif k in ("evo_def_crush_electric", "evo_def_crush_earth"):
        eu = opp.board[u.slot] if 0 <= u.slot < BOARD_SLOTS else None
        if eu is None or eu.deff <= 0:
            eu = pick_enemy()
        if eu is not None:
            dmg = max(1, pct_of(u.deff, pct))
            eng._damage_unit(opp_side, eu, dmg, source_side=side, killer_unit=u)
    elif k == "evo_swarm_count_strike":
        eu = pick_enemy()
        t_cnt = sum(1 for au in p.board_units() if au.deff > 0 and au.tribe == u.tribe)
        if eu is not None and t_cnt > 0:
            eng._damage_unit(opp_side, eu, t_cnt * v1, source_side=side, killer_unit=u)
    elif k == "evo_swallow_corrode":
        eu = pick_enemy()
        if eu is not None and eu.rooted <= 0:
            eslot = eu.slot
            opp.board[eslot] = None
            pend = getattr(opp, "_evo_phased_out", None)
            if pend is None:
                pend = []
                opp._evo_phased_out = pend
            pend.append({"card_id": eu.card_id, "return_turn": eng.turn + max(1, dur), "corrode": v1})
    elif k == "evo_swallow_crush":
        eu = pick_enemy()
        if eu is not None and eu.rooted <= 0:
            eslot = eu.slot
            opp.board[eslot] = None
            pend = getattr(opp, "_evo_phased_out", None)
            if pend is None:
                pend = []
                opp._evo_phased_out = pend
            pend.append({"card_id": eu.card_id, "return_turn": eng.turn + max(1, dur), "crush_dmg": v1})
    elif k == "evo_abyssal_crush_weaken":
        eu = pick_enemy()
        if eu is not None:
            eng._damage_unit(opp_side, eu, v1, source_side=side, killer_unit=u)
            if eu.deff > 0 and v2 > 0:
                _weaken_unit_atk(eu, v2)
    elif k == "evo_fragile_multi":
        cands = _living_enemies(eng, opp_side)
        eng.rng.shuffle(cands)
        for eu in cands[:cnt]:
            eu.vulnerable_turns = max(eu.vulnerable_turns, dur)
    elif k == "evo_chain_lightning_2":
        cands = _living_enemies(eng, opp_side)
        eng.rng.shuffle(cands)
        for eu in cands[:2]:
            eng._damage_unit(opp_side, eu, v1, source_side=side, killer_unit=u, is_aoe=True)
    elif k == "evo_freeze_multi":
        cands = [eu for eu in _living_enemies(eng, opp_side) if eu.frozen <= 0]
        eng.rng.shuffle(cands)
        for eu in cands[:cnt]:
            eng._apply_status(opp_side, eu, "freeze", dur, source_side=side)
    elif k == "evo_cleanse_multi":
        cands = [au for au in p.board_units() if au.deff > 0]
        cands.sort(key=lambda x: (0 if _is_cursed_or_weakened(x) else 1, x.slot))
        for au in cands[:cnt]:
            _cleanse_unit(au)
        if op.get("leader"):
            p.anti_heal_turns = 0
    elif k == "evo_blind_multi":
        cands = _living_enemies(eng, opp_side)
        eng.rng.shuffle(cands)
        for eu in cands[:cnt]:
            eng._apply_status(opp_side, eu, "blind", dur, source_side=side)
    elif k == "evo_swap_ally_gust_opp":
        au = pick_ally(exclude_self=True)
        if au is not None and u.rooted <= 0 and au.rooted <= 0:
            s1, s2 = u.slot, au.slot
            p.board[s1], p.board[s2] = au, u
            au.slot, u.slot = s1, s2
            eu = opp.board[u.slot] if 0 <= u.slot < BOARD_SLOTS else None
            if eu is not None and eu.deff > 0:
                eng._damage_unit(opp_side, eu, v1, source_side=side, killer_unit=u)
    elif k == "evo_silence_multi":
        cands = [eu for eu in _living_enemies(eng, opp_side) if eu.silenced <= 0]
        eng.rng.shuffle(cands)
        for eu in cands[:cnt]:
            eng._apply_status(opp_side, eu, "silence", dur, source_side=side)
    elif k == "evo_self_and_adj_def":
        u.apply_perm_buff(0, v1)
        for au in _adj_allies(eng, side, u.slot):
            au.apply_perm_buff(0, v1)
    elif k == "evo_skill_lock_multi":
        cands = [eu for eu in _living_enemies(eng, opp_side) if eu.skill_locked_turns <= 0]
        eng.rng.shuffle(cands)
        for eu in cands[:cnt]:
            eu.skill_locked_turns = max(eu.skill_locked_turns, dur)
    elif k == "evo_beam_opp_and_leader":
        eu = opp.board[u.slot] if 0 <= u.slot < BOARD_SLOTS else None
        if eu is not None and eu.deff > 0:
            eng._damage_unit(opp_side, eu, v1, source_side=side, killer_unit=u)
        eng._damage_commander(opp_side, v1, source_side=side)
    elif k == "evo_disarm_multi":
        cands = [eu for eu in _living_enemies(eng, opp_side) if not eu.is_barrier and eu.disarm_turns <= 0]
        eng.rng.shuffle(cands)
        for eu in cands[:cnt]:
            eu.disarm_turns = max(eu.disarm_turns, dur)
            eu.can_attack = False
    elif k == "evo_status_immune_multi":
        cands = sorted([au for au in p.board_units() if au.deff > 0], key=lambda x: (x.deff, x.slot))
        for au in cands[:cnt]:
            au.status_immune_turns = max(getattr(au, "status_immune_turns", 0), dur)
    elif k == "evo_root_multi":
        cands = [eu for eu in _living_enemies(eng, opp_side) if eu.rooted <= 0]
        eng.rng.shuffle(cands)
        for eu in cands[:cnt]:
            eng._apply_status(opp_side, eu, "root", dur, source_side=side)
    elif k == "evo_lane_lock_multi":
        empties = opp.empty_slots()
        for sl in empties[:cnt]:
            opp.lane_locked_turns[sl] = max(opp.lane_locked_turns[sl], dur)
    elif k == "evo_recall_ally_disc":
        cands = [au for au in p.board_units() if au is not u and au.rooted <= 0 and not au.is_spy and au.card_id > 0]
        wk = _weakest_unit(cands)
        if wk is not None and len(p.hand) < p.hand_limit():
            p.board[wk.slot] = None
            p.hand.append(HandCard(card_id=wk.card_id, cost_mod=-int(op.get("disc", 1))))
    elif k == "evo_swap_atk_def_multi":
        cands = [eu for eu in _living_enemies(eng, opp_side, include_stealth=False) if not eu.is_barrier]
        first = pick_enemy()
        picked = []
        if first is not None and not first.is_barrier:
            picked.append(first)
        for eu in cands:
            if eu not in picked and len(picked) < cnt:
                picked.append(eu)
        for eu in picked:
            old_a, old_d = max(1, eu.atk), max(1, eu.deff)
            eu.atk = old_d
            eu.max_def = max(1, old_a)
            eu.deff = max(1, old_a)
    elif k == "evo_wounded_exec_electric":
        wounded = [eu for eu in _living_enemies(eng, opp_side, include_stealth=False) if eu.deff < eu.max_def]
        eu = pick_enemy()
        if eu is None or eu.deff >= eu.max_def:
            eu = _weakest_unit(wounded)
        if eu is not None:
            dmg = v1 * 2 if (eu.max_def > 0 and eu.deff * 2 < eu.max_def) else v1
            eng._damage_unit(opp_side, eu, dmg, source_side=side, killer_unit=u)
    elif k == "evo_grant_tribe_haste_ds":
        cands = [au for au in p.board_units() if au.deff > 0 and au.tribe == u.tribe and not au.is_barrier and not au.is_all_attack]
        first = pick_ally(require_tribe=True)
        picked = [first] if (first is not None and not first.is_all_attack) else []
        for au in cands:
            if au not in picked and len(picked) < cnt:
                picked.append(au)
        for au in picked:
            au.haste = True
            au.can_attack = True
            au.double_strike = True
    elif k == "evo_blood_pact_ice_enemy":
        hp_c = int(op.get("self_hp", 10))
        eu = pick_enemy()
        if p.hp > hp_c and eu is not None:
            p.hp -= hp_c
            evo_on_hp_paid(eng, side, hp_c)
            eng._damage_unit(opp_side, eu, v1, source_side=side, killer_unit=u)
    elif k == "evo_heal_all_tribe":
        for au in list(p.board_units()):
            if au.deff > 0 and au.tribe == u.tribe:
                eng._heal_unit_with_hooks(side, au, v1)
    elif k == "evo_hybrid_elems_corrode_2":
        el_cnt = _hybrid_distinct_elems(eng, side, u.tribe)
        if el_cnt > 0:
            cands = _living_enemies(eng, opp_side)
            eng.rng.shuffle(cands)
            for eu in cands[:2]:
                _corrode_unit(eu, el_cnt * v1)
    elif k == "evo_hybrid_elems_sand_burst_2":
        el_cnt = _hybrid_distinct_elems(eng, side, u.tribe)
        if el_cnt > 0:
            cands = _living_enemies(eng, opp_side)
            eng.rng.shuffle(cands)
            for eu in cands[:2]:
                eng._damage_unit(opp_side, eu, el_cnt * v1, source_side=side, killer_unit=u, is_aoe=True)
    elif k == "evo_tribe_next_skill_disc":
        dmap = getattr(p, "_evo_next_tribe_skill_disc", None)
        if dmap is None:
            dmap = {}
            p._evo_next_tribe_skill_disc = dmap
        dmap[u.tribe] = max(dmap.get(u.tribe, 0), int(op.get("disc", 1)))
    elif k == "evo_revive_strongest_tribe":
        empties = p.empty_slots()
        if empties and p.board_count() < p.board_limit():
            cands = []
            for cid in p.graveyard:
                cd = eng.db.get(cid)
                if cd is not None and cd.type == "monster" and cd.tribe == u.tribe:
                    cands.append(cd)
            if cands:
                best_cd = max(cands, key=lambda x: (x.tier, x.atk + x.deff, x.id))
                nu = eng._summon_monster(side, best_cd, empties[0], is_resurrected=True)
                if nu is not None:
                    dpct = int(op.get("def_pct", 50))
                    nu.deff = max(1, pct_of(nu.base_def, dpct))
    elif k == "evo_tribe_count_fire_opp":
        eu = opp.board[u.slot] if 0 <= u.slot < BOARD_SLOTS else None
        if eu is None or eu.deff <= 0:
            eu = pick_enemy()
        w_cnt = sum(1 for au in p.board_units() if au.deff > 0 and au.tribe == u.tribe)
        if eu is not None and w_cnt > 0:
            eng._damage_unit(opp_side, eu, w_cnt * v1, source_side=side, killer_unit=u)
    elif k == "evo_steal_buffs_multi":
        cands = [eu for eu in _living_enemies(eng, opp_side, include_stealth=False) if eu.perm_atk_buff > 0 or eu.perm_def_buff > 0]
        first = pick_enemy()
        picked = [first] if (first is not None and (first.perm_atk_buff > 0 or first.perm_def_buff > 0)) else []
        for eu in cands:
            if eu not in picked and len(picked) < cnt:
                picked.append(eu)
        for eu in picked:
            sa, sd = eu.perm_atk_buff, eu.perm_def_buff
            eu.atk = max(1 if not eu.is_barrier else 0, eu.atk - sa)
            eu.max_def = max(1, eu.max_def - sd)
            eu.deff = min(eu.deff, eu.max_def)
            eu.perm_atk_buff = 0
            eu.perm_def_buff = 0
            u.apply_perm_buff(sa, sd)
    elif k == "evo_execute_pct":
        cands = [eu for eu in _living_enemies(eng, opp_side, include_stealth=False) if eu.max_def > 0 and eu.deff * 100 < eu.max_def * pct]
        eu = pick_enemy()
        if eu is None or not (eu.max_def > 0 and eu.deff * 100 < eu.max_def * pct):
            eu = _strongest_unit(cands)
        if eu is not None:
            eng._damage_unit(opp_side, eu, eu.deff + 999, source_side=side, killer_unit=u)
    elif k == "evo_self_taunt_dur":
        u.taunt = True
        u._evo_taunt_dur = max(int(getattr(u, "_evo_taunt_dur", 0)), dur)
    elif k == "evo_transfer_def_to_adj":
        adjs = _adj_allies(eng, side, u.slot)
        if adjs and u.deff > 1:
            xfer = min(u.deff - 1, max(1, pct_of(u.deff, pct)))
            u.deff -= xfer
            for au in adjs:
                au.apply_perm_buff(0, xfer)
    elif k == "evo_aoe_skills_used_electric":
        sk_cnt = max(1, int(getattr(p, "_evo_skills_executed_turn", 1)))
        for eu in _living_enemies(eng, opp_side):
            eng._damage_unit(opp_side, eu, sk_cnt * v1, source_side=side, killer_unit=u, is_aoe=True)
    elif k == "evo_grant_damage_immune_1t":
        au = pick_ally()
        if au is not None:
            au._evo_dmg_immune_turns = max(int(getattr(au, "_evo_dmg_immune_turns", 0)), 1)
    elif k == "evo_equalize_weakest_def":
        wk = _weakest_unit([au for au in p.board_units() if au.deff > 0 and au is not u])
        if wk is not None:
            target_d = min(wk.max_def, max(wk.deff, pct_of(u.deff, pct)))
            if target_d > wk.deff:
                eng._heal_unit_with_hooks(side, wk, target_d - wk.deff)
    elif k == "evo_bounce_enemy_tax_1t":
        eu = pick_enemy()
        if eu is not None and eu.rooted <= 0:
            opp.board[eu.slot] = None
            tax = int(op.get("tax", 1))
            if len(opp.hand) < opp.hand_limit() and eu.card_id > 0:
                hc = HandCard(card_id=eu.card_id, cost_mod=tax)
                hc._evo_tax_turn = eng.turn + 1
                hc._evo_tax_amt = tax
                opp.hand.append(hc)
            evo_on_enemy_bounced(eng, side)
    elif k == "evo_all_enemies_atk_damp_1t":
        for eu in _living_enemies(eng, opp_side):
            eu._evo_atk_damp_1t = max(int(getattr(eu, "_evo_atk_damp_1t", 0)), v1)
    elif k == "evo_tribe_evasion_1t":
        for au in p.board_units():
            if au.deff > 0 and au.tribe == u.tribe and not au.is_barrier:
                au._evo_temp_evasion = max(int(getattr(au, "_evo_temp_evasion", 0)), pct)
    elif k == "evo_copy_tribe_hand_disc":
        au = pick_ally(require_tribe=True)
        if au is not None and au.card_id > 0 and len(p.hand) < p.hand_limit():
            p.hand.append(HandCard(card_id=au.card_id, cost_mod=-int(op.get("disc", 1))))
    elif k == "evo_trigger_tribe_lb_multi":
        cands = [au for au in p.board_units() if au.deff > 0 and au.tribe == u.tribe and getattr(au, "_evo_lb_triggered_turn", -1) != eng.turn]
        first = pick_ally(require_tribe=True)
        picked = [first] if (first is not None and first in cands) else []
        for au in cands:
            if au not in picked and len(picked) < cnt:
                picked.append(au)
        for au in picked:
            au._evo_lb_triggered_turn = eng.turn
            if hasattr(eng, "_trigger_last_breath_only"):
                eng._trigger_last_breath_only(side, au)
            else:
                # Safely run LB passives without killing au or firing death triggers
                for pa in list(au.passives):
                    pk = pa.get("kind", "")
                    if pk == "evo_lb_dmg_strongest":
                        st_e = _strongest_unit(_living_enemies(eng, opp_side))
                        if st_e is not None:
                            eng._damage_unit(opp_side, st_e, int(pa.get("v1", 6)), source_side=side)
                    elif pk == "lb_dmg_all_enemies":
                        for eu in _living_enemies(eng, opp_side):
                            eng._damage_unit(opp_side, eu, int(pa.get("v1", 5)), source_side=side, is_aoe=True)
                    elif pk == "lb_dmg_leader":
                        eng._damage_commander(opp_side, int(pa.get("v1", 8)), source_side=side)
                    elif pk == "lb_heal_leader":
                        eng._heal_commander_with_hooks(side, int(pa.get("v1", 8)))
    elif k == "evo_grave_tribe_fire_strongest":
        g_cnt = sum(1 for cid in p.graveyard if eng.db.get(cid) is not None and eng.db.get(cid).tribe == u.tribe)
        st_e = _strongest_unit(_living_enemies(eng, opp_side))
        if st_e is not None and g_cnt > 0:
            eng._damage_unit(opp_side, st_e, g_cnt * v1, source_side=side, killer_unit=u)
    elif k == "evo_each_tribe_freeze_opp":
        for au in p.board_units():
            if au.deff > 0 and au.tribe == u.tribe and 0 <= au.slot < BOARD_SLOTS:
                eu = opp.board[au.slot]
                if eu is not None and eu.deff > 0:
                    eng._apply_status(opp_side, eu, "freeze", dur, source_side=side)
    elif k == "evo_max_tribe_def_ice_aoe":
        max_d = max((au.deff for au in p.board_units() if au.deff > 0 and au.tribe == u.tribe), default=0)
        if max_d > 0:
            dmg = max(1, pct_of(max_d, pct))
            for eu in _living_enemies(eng, opp_side):
                eng._damage_unit(opp_side, eu, dmg, source_side=side, killer_unit=u, is_aoe=True)
    elif k == "evo_pull_weakest_to_strongest_tribe":
        st_a = _strongest_unit([au for au in p.board_units() if au.deff > 0 and au.tribe == u.tribe])
        wk_e = _weakest_unit([eu for eu in _living_enemies(eng, opp_side) if eu.rooted <= 0])
        if st_a is not None and wk_e is not None and wk_e.slot != st_a.slot:
            old_sl, dst_sl = wk_e.slot, st_a.slot
            occ = opp.board[dst_sl]
            if occ is None or occ.rooted <= 0:
                opp.board[dst_sl], opp.board[old_sl] = wk_e, occ
                wk_e.slot = dst_sl
                if occ is not None:
                    occ.slot = old_sl
    elif k == "evo_poison_multi":
        cands = sorted(_living_enemies(eng, opp_side), key=lambda x: (0 if x.poison <= 0 else 1, 0 if x.deff < x.max_def else 1, x.slot))
        for eu in cands[:cnt]:
            eng._apply_status(opp_side, eu, "poison", 99, source_side=side)
    elif k == "evo_prime_tribe_skill_echo":
        p._evo_echo_tribe_primed = True
    elif k == "evo_corrode_all_enemies":
        for eu in _living_enemies(eng, opp_side):
            _corrode_unit(eu, v1)
    elif k == "evo_sandstorm_aoe_blind":
        for eu in _living_enemies(eng, opp_side):
            eng._damage_unit(opp_side, eu, v1, source_side=side, killer_unit=u, is_aoe=True)
        wk = _weakest_unit(_living_enemies(eng, opp_side))
        if wk is not None:
            eng._apply_status(opp_side, wk, "blind", dur, source_side=side)
    elif k == "evo_light_tribe_cleanse_shield":
        for au in p.board_units():
            if au.deff > 0 and au.tribe == u.tribe:
                _cleanse_unit(au)
                au.apply_perm_buff(0, v1)
    else:
        return False
    return True
