"""
Regular Monsters (Element-Path & Tribe-Path) — Dedicated Mechanics Module for Arena_Lab_V2.
100% 1-to-1 parity with UnityGame/Assets/Scripts/Core/MonsterMechanicsEngine.cs.
Currently covers:
  - Fire Element-Path (30 Cards: Stages 1-3, T1-T7) — all `mon_f_*` passive & active ops.
"""
from __future__ import annotations
from typing import Any, Dict, List, Optional
from engine.card_model import MonsterUnit, BOARD_SLOTS


def _living(eng: Any, side: int) -> List[MonsterUnit]:
    return [u for u in eng.players[side].board_units() if u.deff > 0 and not u.is_spy and u.cocoon_turns <= 0]


def _living_incl_cocoon(eng: Any, side: int) -> List[MonsterUnit]:
    return [u for u in eng.players[side].board_units() if u.deff > 0 and not u.is_spy]


def _strongest(units: List[MonsterUnit]) -> Optional[MonsterUnit]:
    if not units:
        return None
    return max(units, key=lambda x: (x.atk + x.deff, x.tier, -x.slot))


def _weakest(units: List[MonsterUnit]) -> Optional[MonsterUnit]:
    if not units:
        return None
    return min(units, key=lambda x: (x.deff, x.atk, x.slot))


def _sort_strongest(units: List[MonsterUnit]) -> List[MonsterUnit]:
    return sorted(units, key=lambda x: (-(x.atk + x.deff), -x.tier, x.slot))


def _adj_units(eng: Any, side: int, slot: int) -> List[MonsterUnit]:
    p = eng.players[side]
    out: List[MonsterUnit] = []
    for s in (slot - 1, slot + 1):
        if 0 <= s < BOARD_SLOTS and p.board[s] is not None and p.board[s].deff > 0 and not p.board[s].is_spy and p.board[s].cocoon_turns <= 0:
            out.append(p.board[s])
    return out


def _opp_unit(eng: Any, opp_side: int, slot: int) -> Optional[MonsterUnit]:
    if 0 <= slot < BOARD_SLOTS:
        eu = eng.players[opp_side].board[slot]
        if eu is not None and eu.deff > 0 and not eu.is_spy and eu.cocoon_turns <= 0:
            return eu
    return None


def _once_turn(u: MonsterUnit, tag: str, turn: int) -> bool:
    d = getattr(u, "_mon_once", None)
    if d is None:
        d = {}
        u._mon_once = d
    if d.get(tag) == turn:
        return False
    d[tag] = turn
    return True


def _once_match(u: MonsterUnit, tag: str) -> bool:
    s = getattr(u, "_mon_match", None)
    if s is None:
        s = set()
        u._mon_match = s
    if tag in s:
        return False
    s.add(tag)
    return True


def _apply_burn(eng: Any, target_side: int, target: MonsterUnit, dmg: int, dur: int, source_side: int) -> None:
    if target is None or target.deff <= 0 or target.status_immune or target.cocoon_turns > 0:
        return
    eng._apply_status(target_side, target, "burn", max(1, dmg), source_side=source_side)
    if target.burn_turns > 0:
        target.burn_turns = max(target.burn_turns, max(1, dur))
        target.burn = max(target.burn, max(1, dmg))


def _extend_burn_direct(target: MonsterUnit, add_turns: int = 1, cap: int = 4) -> bool:
    """Direct Burn duration extension without re-applying Burn or triggering on-Burn hooks."""
    if target is None or target.deff <= 0 or target.burn_turns <= 0:
        return False
    before = target.burn_turns
    target.burn_turns = min(cap, target.burn_turns + max(1, add_turns))
    return target.burn_turns > before


def _apply_temp_def(u: MonsterUnit, amt: int) -> None:
    if u is None or u.deff <= 0 or amt <= 0:
        return
    u.temp_def_buff += amt
    u.deff += amt
    u.max_def += amt
    u._mon_temp_def_exp = getattr(u, "_mon_temp_def_exp", 0) + amt


def _escalate_element_arena(eng: Any, side: int, elem_id: int) -> None:
    """Unified Shared Arena State Transition (matches Unity GameManager.ApplySharedEnvironmentChange):
    1) Neutral (no active arena) -> activate elem_id at Lv 1.
    2) Same Element -> escalate +1 Lv (1 -> 2 -> 3).
    3) Opposing Element -> downgrade -1 Lv (3 -> 2 -> 1 -> Neutral).
    """
    if eng.env_id < 0 or eng.env_level <= 0:
        eng.env_id = elem_id
        eng.env_level = 1
        eng.env_turns = 10
        eng.env_owner = side
    elif eng.env_id == elem_id:
        if eng.env_level < 3:
            eng.env_level += 1
        eng.env_turns = 10
        eng.env_owner = side
    else:
        if eng.env_level > 1:
            eng.env_level -= 1
            eng.env_turns = 10
        else:
            eng.env_id = -1
            eng.env_level = 0
            eng.env_turns = 0
    if hasattr(eng, "_sync_env_def_aura"):
        eng._sync_env_def_aura()


def _escalate_fire_arena(eng: Any, side: int) -> None:
    _escalate_element_arena(eng, side, 0)


def _cleanse_all_negative(u: MonsterUnit) -> int:
    cnt = 0
    for _ in range(16):
        if _cleanse_one_negative(u):
            cnt += 1
        else:
            break
    return cnt


def _bounce_enemy(eng: Any, source_side: int, target_side: int, tgt: MonsterUnit) -> bool:
    if tgt is None or tgt.deff <= 0 or tgt.is_barrier or tgt.rooted > 0 or tgt.cocoon_turns > 0:
        return False
    opp = eng.players[target_side]
    if 0 <= tgt.slot < BOARD_SLOTS and opp.board[tgt.slot] is tgt:
        opp.board[tgt.slot] = None
    if not tgt.is_token and tgt.card_id > 0 and len(opp.hand) < 10:
        opp.add_to_hand(tgt.card_id, drawn_turn=eng.turn)
    from . import bar_mechanics as _bar
    _bar.bar_on_enemy_bounce(eng, source_side)
    mon_on_enemy_bounce(eng, source_side)
    return True


def _restore_def(eng: Any, side: int, target: Optional[MonsterUnit], amt: int) -> int:
    """Restores missing DEF (up to max_def) and fires unified On Actual Heal hooks if >0."""
    if target is None or target.deff <= 0 or amt <= 0 or target.anti_heal_turns > 0:
        return 0
    healed = target.heal_def(amt)
    if healed > 0 and not eng.done:
        from . import bar_mechanics as _bar
        _bar.bar_on_actual_heal(eng, side, healed)
        mon_on_actual_heal(eng, side, healed, healed_unit=target)
    return healed


def _spawn_nature_token(eng: Any, side: int, name: str = "Nature Sprout", atk: int = 4, deff: int = 8) -> Optional[MonsterUnit]:
    p = eng.players[side]
    for sl in range(BOARD_SLOTS):
        if p.board[sl] is None and p.lane_locked_turns[sl] <= 0:
            tok = MonsterUnit(
                card_id=0, name=name, owner=side, slot=sl, element=2, tribe=-1,
                playstyle=0, role=0, tier=1, mana=1, atk=atk, deff=deff,
                is_token=True, passives=[], actives=[], summoned_turn=eng.turn,
            )
            p.board[sl] = tok
            p.telemetry.tokens_spawned += 1
            return tok
    return None


def _apply_contagion(eng: Any, target_side: int, target: Optional[MonsterUnit], dur: int, source_side: int) -> None:
    if target is None or target.deff <= 0 or target.is_barrier or target.status_immune or target.cocoon_turns > 0:
        return
    eng._apply_status(target_side, target, "contagion", max(1, dur), source_side=source_side)
    if target.contagion_turns > 0:
        target.contagion_turns = max(target.contagion_turns, max(1, dur))


def _apply_poison(eng: Any, target_side: int, target: Optional[MonsterUnit], dmg: int, source_side: int) -> None:
    if target is None or target.deff <= 0 or target.is_barrier or target.status_immune or target.cocoon_turns > 0:
        return
    eng._apply_status(target_side, target, "poison", max(1, dmg), source_side=source_side)


def _is_weakened(u: Optional[MonsterUnit]) -> bool:
    return u is not None and (u.weakened > 0 or u.atk < u.base_atk)


def _is_impaired(u: Optional[MonsterUnit]) -> bool:
    return u is not None and (
        u.frozen > 0 or u.disarm_turns > 0 or u.sleep_turns > 0 or u.skill_locked_turns > 0
    )


def _is_ice_trigger_impaired(u: Optional[MonsterUnit]) -> bool:
    return u is not None and (
        u.frozen > 0 or u.disarm_turns > 0 or u.sleep_turns > 0
    )


def _has_active_skill(u: Optional[MonsterUnit]) -> bool:
    return u is not None and bool(u.actives)


def _is_silenced_or_locked(u: Optional[MonsterUnit]) -> bool:
    return u is not None and (u.silenced > 0 or u.skill_locked_turns > 0)


def _dark_curse_count(u: Optional[MonsterUnit]) -> int:
    """Locked 5-status Dark Curse Registry: Vulnerable, Anti-Heal, Contagion, Weaken, Silence (distinct count 0..5)."""
    if u is None:
        return 0
    return (
        (1 if u.vulnerable_turns > 0 else 0)
        + (1 if u.anti_heal_turns > 0 else 0)
        + (1 if u.contagion_turns > 0 else 0)
        + (1 if u.weakened > 0 else 0)
        + (1 if u.silenced > 0 else 0)
    )


def _has_dark_curse(u: Optional[MonsterUnit]) -> bool:
    return _dark_curse_count(u) > 0


def _apply_vulnerable(eng: Any, target_side: int, target: Optional[MonsterUnit], dur: int = 1) -> None:
    if target is None or target.deff <= 0:
        return
    if target.status_immune or target.status_immune_turns > 0 or mon_has_adj_status_immune(eng, target_side, target):
        return
    target.vulnerable_turns = max(target.vulnerable_turns, dur)


def _deck_mill(eng: Any, target_side: int, cnt: int = 1) -> int:
    opp = eng.players[target_side]
    milled = 0
    for _ in range(max(1, cnt)):
        if opp.deck:
            opp.graveyard.append(opp.deck.pop())
            milled += 1
    return milled


def _lowest_def_ratio_ally(units: List[MonsterUnit]) -> Optional[MonsterUnit]:
    if not units:
        return None
    return min(units, key=lambda x: (x.deff / max(1, x.max_def), x.deff, x.slot))


def mon_on_hp_paid(eng: Any, side: int, amt: int) -> None:
    """Unified Blood Pact listener (fires ONCE per deliberate Commander HP payment)."""
    if eng.done or amt <= 0:
        return
    opp_side = 1 - side
    for au in list(_living(eng, side)):
        if au.is_silenced() or eng.done:
            continue
        for pa in au.passives:
            k = str(pa.get("kind", ""))
            # #1093 P1: Nightmare Blood-Tithe (1/T -> strongest other Dark/any ally +3 temp ATK + lowest DEF ratio ally +2 DEF)
            if k == "mon_d_1093_nightmare_blood_tithe":
                if _once_turn(au, "1093_tithe", eng.turn):
                    others = [x for x in _living(eng, side) if x is not au]
                    dk_o = [x for x in others if x.element == 6]
                    tgt = _strongest(dk_o) if dk_o else _strongest(others)
                    if tgt is not None:
                        tgt.temp_atk_buff += int(pa.get("atk", 3))
                    low = _lowest_def_ratio_ally(_living(eng, side))
                    if low is not None:
                        _restore_def(eng, side, low, int(pa.get("v1", 2)))

            # #1117 P2: Pain-Fueled Might (1/T -> +2 perm ATK self, cap +6)
            elif k == "mon_d_1117_pain_fueled_might":
                if _once_turn(au, "1117_pain", eng.turn):
                    used = getattr(au, "_mon_total_buff", 0)
                    cap = int(pa.get("cap", 6))
                    add = min(int(pa.get("v1", 2)), max(0, cap - used))
                    if add > 0:
                        au.atk += add
                        au.perm_atk_buff += add
                        au._mon_total_buff = used + add

            # #1099 P1: Obsidian Blood-Vessel (1/T -> lowest ratio ally +4 DEF + strongest other Dark/any +2/+2 perm cap +6/ally)
            elif k == "mon_d_1099_obsidian_blood_vessel":
                if _once_turn(au, "1099_vessel", eng.turn):
                    low = _lowest_def_ratio_ally(_living(eng, side))
                    if low is not None:
                        _restore_def(eng, side, low, int(pa.get("v1", 4)))
                    others = [x for x in _living(eng, side) if x is not au]
                    dk_o = [x for x in others if x.element == 6]
                    tgt = _strongest(dk_o) if dk_o else _strongest(others)
                    if tgt is not None:
                        used = getattr(tgt, "_mon_1099_buffed", 0)
                        cap = int(pa.get("cap", 6))
                        add = min(int(pa.get("v2", 2)), max(0, cap - used))
                        if add > 0:
                            tgt.atk += add; tgt.perm_atk_buff += add
                            tgt.max_def += add; tgt.deff += add; tgt.perm_def_buff += add
                            tgt._mon_1099_buffed = used + add

            # #1159 P2: Throne of Paid Blood (1/T -> 6 face + +3 perm ATK self cap +9)
            elif k == "mon_d_1159_throne_paid_blood":
                if _once_turn(au, "1159_throne", eng.turn):
                    eng._damage_commander(opp_side, int(pa.get("face", 6)), source_side=side)
                    used = getattr(au, "_mon_total_buff", 0)
                    cap = int(pa.get("cap", 9))
                    add = min(int(pa.get("v1", 3)), max(0, cap - used))
                    if add > 0:
                        au.atk += add
                        au.perm_atk_buff += add
                        au._mon_total_buff = used + add


def _pay_commander_hp(eng: Any, side: int, amt: int) -> bool:
    """Deliberate Blood Pact HP payment: only succeeds if Commander HP > amt. Fires BOTH Barrier & Monster listeners ONCE."""
    p = eng.players[side]
    if amt <= 0 or p.hp <= amt or eng.done:
        return False
    p.hp -= amt
    from . import bar_mechanics as _bar
    _bar.bar_on_hp_paid(eng, side, amt)
    mon_on_hp_paid(eng, side, amt)
    return True


def _is_pure_unit(u: Optional[MonsterUnit]) -> bool:
    if u is None:
        return False
    return not (
        u.burn > 0 or u.burn_turns > 0 or u.poison > 0 or u.bleed > 0 or u.bleed_turns > 0
        or u.contagion_turns > 0 or u.frozen > 0 or u.silenced > 0 or u.rooted > 0
        or u.weakened > 0 or u.shifting_curse_dmg > 0 or u.sleep_turns > 0
        or u.anti_heal_turns > 0 or u.blind_turns > 0 or u.berserk_turns > 0
        or u.disarm_turns > 0 or u.skill_locked_turns > 0 or u.vulnerable_turns > 0
    )


def _all_allies_pure(eng: Any, side: int) -> bool:
    living = _living(eng, side)
    return bool(living) and all(_is_pure_unit(au) for au in living)


def _hp_ge_70(eng: Any, side: int) -> bool:
    p = eng.players[side]
    return p.hp * 10 >= p.max_hp * 7


def _mon_on_cleanse(eng: Any, side: int, cleansed_u: Optional[MonsterUnit]) -> None:
    """Unified On Cleanse listener: fires Barrier #1193 + Monster #1189 & #1208."""
    if eng.done:
        return
    opp_side = 1 - side
    from . import bar_mechanics as _bar
    _bar.bar_on_cleanse(eng, side, cleansed_u)
    for au in list(_living(eng, side)):
        if au.is_silenced() or eng.done:
            continue
        for pa in au.passives:
            k = str(pa.get("kind", ""))
            # #1189 P1: Redeemed Gargoyle's Grace (1/T -> strongest other Light/any +3 temp ATK + +3 HP)
            if k == "mon_l_1189_redeemed_gargoyle_grace" and _once_turn(au, "1189_grace", eng.turn):
                others = [x for x in _living(eng, side) if x is not au]
                lt_o = [x for x in others if x.element == 7]
                tgt = _strongest(lt_o) if lt_o else _strongest(others)
                if tgt is not None:
                    tgt.temp_atk_buff += int(pa.get("atk", 3))
                eng._heal_commander_with_hooks(side, int(pa.get("hp", 3)))
            # #1208 P1: Sun-Druid's Purification (1/T -> +2 perm ATK cap +6 + 3 dmg weakest enemy; dmg continues past cap!)
            elif k == "mon_l_1208_sun_druid_purification" and _once_turn(au, "1208_puri", eng.turn):
                used = getattr(au, "_mon_total_buff", 0)
                cap = int(pa.get("cap", 6))
                add = min(int(pa.get("v1", 2)), max(0, cap - used))
                if add > 0:
                    au.atk += add; au.perm_atk_buff += add; au._mon_total_buff = used + add
                wk = _weakest(_living(eng, opp_side))
                if wk is not None and not eng.done:
                    eng._damage_unit(opp_side, wk, int(pa.get("v2", 3)), source_side=side, killer_unit=au)


def _cleanse_one_with_hooks(eng: Any, side: int, target: Optional[MonsterUnit]) -> bool:
    if target is None or target.deff <= 0:
        return False
    if _cleanse_one_negative(target):
        _mon_on_cleanse(eng, side, target)
        return True
    return False


def _is_empty_lane(eng: Any, side: int, slot: int) -> bool:
    p = eng.players[side]
    return 0 <= slot < BOARD_SLOTS and p.board[slot] is None and p.lane_locked_turns[slot] <= 0


def _empty_lane_count(eng: Any, side: int) -> int:
    p = eng.players[side]
    return sum(1 for sl in range(BOARD_SLOTS) if p.board[sl] is None)


def _opp_lane_empty(eng: Any, opp_side: int, slot: int) -> bool:
    return 0 <= slot < BOARD_SLOTS and eng.players[opp_side].board[slot] is None


def mon_on_relocate(eng: Any, side: int, moved_u: Optional[MonsterUnit]) -> None:
    """Unified On Relocate listener (fires ONCE per unit that actually changed lanes)."""
    if eng.done or moved_u is None or moved_u.deff <= 0:
        return
    p = eng.players[side]
    opp_side = 1 - side
    moved_u._mon_relocated_turn = eng.turn
    p._mon_relocates_turn = getattr(p, "_mon_relocates_turn", 0) + 1
    from . import bar_mechanics as _bar
    _bar.bar_on_relocate(eng, side, moved_u)

    # Allied listeners on `side`
    for au in list(_living(eng, side)):
        if au.is_silenced() or eng.done:
            continue
        for pa in au.passives:
            k = str(pa.get("kind", ""))
            # #1319 P2: Open-Lane Sting (self relocated, 1/T -> +4 temp ATK + 3 face)
            if k == "mon_a_1319_open_lane_sting" and au is moved_u and _once_turn(au, "1319_sting", eng.turn):
                au.temp_atk_buff += int(pa.get("atk", 4))
                eng._damage_commander(opp_side, int(pa.get("face", 3)), source_side=side)
            # #1302 P1: Runic Tailwind (any ally relocated, 1/T -> +2 perm ATK self cap +6 + 2 dmg weakest enemy)
            elif k == "mon_a_1302_runic_tailwind" and _once_turn(au, "1302_tail", eng.turn):
                used = getattr(au, "_mon_total_buff", 0)
                cap = int(pa.get("cap", 6))
                add = min(int(pa.get("v1", 2)), max(0, cap - used))
                if add > 0:
                    au.atk += add; au.perm_atk_buff += add; au._mon_total_buff = used + add
                wk = _weakest(_living(eng, opp_side))
                if wk is not None and not eng.done:
                    eng._damage_unit(opp_side, wk, int(pa.get("v2", 2)), source_side=side, killer_unit=au)
            # #1299 P1: Codex of Wind-Currents (any ally relocated, 1/T -> +3 HP + moved ally +2 perm ATK cap +6/ally + +3 temp DEF)
            elif k == "mon_a_1299_codex_wind_currents" and _once_turn(au, "1299_codex", eng.turn):
                eng._heal_commander_with_hooks(side, int(pa.get("hp", 3)))
                if moved_u.deff > 0:
                    used = getattr(moved_u, "_mon_1299_buffed", 0)
                    cap = int(pa.get("cap", 6))
                    add = min(int(pa.get("v1", 2)), max(0, cap - used))
                    if add > 0:
                        moved_u.atk += add; moved_u.perm_atk_buff += add; moved_u._mon_1299_buffed = used + add
                    _apply_temp_def(moved_u, int(pa.get("v2", 3)))

    # Enemy listeners on `opp_side` (#1369 P2: Slipstream Web-Sting — On Enemy Relocate 1/T -> 5 dmg + Weaken -3)
    for eu in list(_living(eng, opp_side)):
        if eu.is_silenced() or eng.done:
            continue
        for pa in eu.passives:
            if pa.get("kind") == "mon_a_1369_slipstream_web_sting" and _once_turn(eu, "1369_web", eng.turn):
                if moved_u.deff > 0:
                    eng._damage_unit(side, moved_u, int(pa.get("v1", 5)), source_side=opp_side, killer_unit=eu)
                    if moved_u.deff > 0 and not moved_u.status_immune:
                        eng._apply_status(side, moved_u, "weaken", int(pa.get("v2", 3)), source_side=opp_side)


def _relocate_unit_to(eng: Any, side: int, u: Optional[MonsterUnit], dst: int) -> bool:
    if u is None or u.deff <= 0 or u.rooted > 0 or not _is_empty_lane(eng, side, dst) or u.slot == dst:
        return False
    p = eng.players[side]
    p.board[u.slot] = None
    u.slot = dst
    p.board[dst] = u
    mon_on_relocate(eng, side, u)
    return True


def _swap_two_units(eng: Any, side: int, a: Optional[MonsterUnit], b: Optional[MonsterUnit]) -> bool:
    if a is None or b is None or a is b or a.deff <= 0 or b.deff <= 0 or a.rooted > 0 or b.rooted > 0:
        return False
    p = eng.players[side]
    sa, sb = a.slot, b.slot
    p.board[sa], p.board[sb] = b, a
    a.slot, b.slot = sb, sa
    # Deterministic order: lower original slot first
    first, second = (a, b) if sa < sb else (b, a)
    mon_on_relocate(eng, side, first)
    if second.deff > 0 and not eng.done:
        mon_on_relocate(eng, side, second)
    return True


def _push_adj_left_first(eng: Any, target_side: int, target: Optional[MonsterUnit]) -> bool:
    if target is None or target.deff <= 0 or target.rooted > 0:
        return False
    for dst in (target.slot - 1, target.slot + 1):
        if _is_empty_lane(eng, target_side, dst):
            return _relocate_unit_to(eng, target_side, target, dst)
    return False


def mon_get_evasion_bonus(eng: Any, side: int, u: MonsterUnit) -> int:
    if u is None or u.deff <= 0:
        return 0
    bon = getattr(u, "_mon_temp_ev", 0)
    if not u.is_silenced():
        for pa in u.passives:
            if pa.get("kind") in ("mon_a_1368_wind_empress_bulwark", "mon_a_1353_immortal_mist_citadel"):
                bon += int(pa.get("ev", 25))
    for adj in _adj_units(eng, side, u.slot):
        if not adj.is_silenced() and any(pa.get("kind") == "mon_a_1352_evasive_void_maze" for pa in adj.passives):
            bon += 10
            break
    from . import tribe_mechanics as _tr
    bon += _tr.tr_get_evasion_bonus(eng, side, u)
    return bon


def mon_on_evade(eng: Any, def_side: int, evader: MonsterUnit, atk_side: int, attacker: Optional[MonsterUnit]) -> None:
    if eng.done or evader is None or evader.deff <= 0:
        return
    for au in list(_living(eng, def_side)):
        if au.is_silenced() or eng.done:
            continue
        for pa in au.passives:
            k = str(pa.get("kind", ""))
            if k == "mon_a_1338_whirlwind_mischief" and au is evader and _once_turn(au, "1338_ev", eng.turn):
                au.temp_atk_buff += int(pa.get("atk", 3))
                eng._damage_commander(atk_side, int(pa.get("face", 3)), source_side=def_side)
            elif k == "mon_a_1316_spectral_wind_gallop" and _once_turn(au, "1316_ev", eng.turn):
                _apply_temp_def(evader, int(pa.get("v1", 3)))
                eng._damage_commander(atk_side, int(pa.get("face", 4)), source_side=def_side)
            elif k == "mon_a_1352_evasive_void_maze" and _once_turn(au, "1352_ev", eng.turn):
                _restore_def(eng, def_side, au, int(pa.get("v1", 4)))
                eng._heal_commander_with_hooks(def_side, int(pa.get("hp", 3)))
    from . import tribe_mechanics as _tr
    _tr.tr_on_evade(eng, def_side, evader, atk_side, attacker)


def mon_on_manual_skill_pre(eng: Any, side: int, caster: Optional[MonsterUnit]) -> None:
    """Called ONCE per manual monster Active Skill BEFORE executing its body."""
    if eng.done:
        return
    p = eng.players[side]
    opp_side = 1 - side
    p._mon_manual_skills_turn = getattr(p, "_mon_manual_skills_turn", 0) + 1
    if caster is not None and caster.element == 3:
        p._mon_774_disc_used = True
    cnt = p._mon_manual_skills_turn

    for au in list(_living(eng, side)):
        if au.is_silenced() or eng.done:
            continue
        for pa in au.passives:
            k = str(pa.get("kind", ""))
            # #774 P1: Astral Conduit (1/T per copy -> weakest other ally +3 temp DEF & +2 HP)
            if k == "mon_el_774_astral_conduit":
                if _once_turn(au, "774_conduit", eng.turn):
                    wk = _weakest([x for x in _living(eng, side) if x is not au])
                    if wk is not None:
                        _apply_temp_def(wk, int(pa.get("v1", 3)))
                    eng._heal_commander_with_hooks(side, int(pa.get("hp", 2)))

            # #777 P1: Storm-Pack Relay (On 2nd+ manual Active Skill 1/T -> caster +3 temp ATK + 4 dmg strongest enemy)
            elif k == "mon_el_777_storm_pack_relay":
                if cnt >= 2 and _once_turn(au, "777_relay", eng.turn):
                    if caster is not None and caster.deff > 0:
                        caster.temp_atk_buff += int(pa.get("atk", 3))
                    st = _strongest(_living(eng, opp_side))
                    if st is not None:
                        eng._damage_unit(opp_side, st, int(pa.get("v1", 4)), source_side=side, killer_unit=au)

            # #813 P2: Cursed Static Drain (On 2nd+ manual Active Skill 1/T -> Weaken -3 strongest + 3 face)
            elif k == "mon_el_813_cursed_static_drain":
                if cnt >= 2 and _once_turn(au, "813_drain", eng.turn):
                    valid = [eu for eu in _living(eng, opp_side) if not eu.status_immune]
                    st = _strongest(valid)
                    if st is not None:
                        eng._apply_status(opp_side, st, "weaken", int(pa.get("v1", 3)), source_side=side)
                    eng._damage_commander(opp_side, int(pa.get("face", 3)), source_side=side)

            # #855 P1: Overlord's Voltage Surge (up to 3/T -> +3 temp ATK self + 3 dmg strongest enemy)
            elif k == "mon_el_855_overlord_voltage_surge":
                if getattr(au, "_mon_855_proc_t", -1) != eng.turn:
                    au._mon_855_proc_t = eng.turn
                    au._mon_855_procs_turn = 0
                if getattr(au, "_mon_855_procs_turn", 0) < int(pa.get("cap", 3)):
                    au._mon_855_procs_turn = getattr(au, "_mon_855_procs_turn", 0) + 1
                    au.temp_atk_buff += int(pa.get("atk", 3))
                    st = _strongest(_living(eng, opp_side))
                    if st is not None:
                        eng._damage_unit(opp_side, st, int(pa.get("v1", 3)), source_side=side, killer_unit=au)

            # #855 P2: Archdemon's Dual-Arc (>=2 manual skills this turn -> Double Strike for this turn)
            elif k == "mon_el_855_archdemon_dual_arc":
                if cnt >= 2:
                    au.double_strike_temp = True

            # #870 P1: Twin-Blade Resonance (up to 3/T including self -> other Electric allies +1 temp ATK + 2 HP)
            elif k == "mon_el_870_twin_blade_resonance":
                if getattr(au, "_mon_870_proc_t", -1) != eng.turn:
                    au._mon_870_proc_t = eng.turn
                    au._mon_870_procs_turn = 0
                if getattr(au, "_mon_870_procs_turn", 0) < int(pa.get("cap", 3)):
                    au._mon_870_procs_turn = getattr(au, "_mon_870_procs_turn", 0) + 1
                    for ally in _living(eng, side):
                        if ally is not au and ally.element == 3:
                            ally.temp_atk_buff += int(pa.get("atk", 1))
                    eng._heal_commander_with_hooks(side, int(pa.get("hp", 2)))
    from . import tribe_mechanics as _tr
    _tr.tr_on_manual_skill_pre(eng, side, caster)


def _spawn_ice_token(eng: Any, side: int, name: str = "Cryo-Larva", atk: int = 7, deff: int = 10) -> Optional[MonsterUnit]:
    p = eng.players[side]
    for sl in range(BOARD_SLOTS):
        if p.board[sl] is None and p.lane_locked_turns[sl] <= 0:
            tok = MonsterUnit(
                card_id=0, name=name, owner=side, slot=sl,
                element=4, tribe=9, playstyle=0, role=0,
                tier=1, mana=1, atk=atk, deff=deff, is_token=True,
            )
            tok.summoned_turn = eng.turn
            p.board[sl] = tok
            return tok
    return None


def _mon_on_freeze_shatter(eng: Any, side: int) -> None:
    """Fires #948 P2 Shatterlight Blessing (Once/turn) when Freeze is Shattered."""
    if eng.done:
        return
    for au in list(_living(eng, side)):
        if au.is_silenced():
            continue
        for pa in au.passives:
            if pa.get("kind") == "mon_i_948_shatterlight_blessing":
                if _once_turn(au, "948_shatterlight", eng.turn):
                    used = getattr(au, "_mon_total_buff", 0)
                    cap = int(pa.get("cap", 6))
                    add = min(int(pa.get("v1", 2)), cap - used)
                    if add > 0:
                        others = [x for x in _living(eng, side) if x is not au]
                        ice_others = [x for x in others if x.element == 4]
                        tgt = _strongest(ice_others) if ice_others else _strongest(others)
                        if tgt is not None:
                            tgt.atk += add
                            tgt.perm_atk_buff += add
                            tgt.max_def += add
                            tgt.deff += add
                            tgt.perm_def_buff += add
                            au._mon_total_buff = used + add


def _shatter_freeze(eng: Any, side: int, tgt: Optional[MonsterUnit]) -> bool:
    if tgt is not None and tgt.frozen > 0:
        tgt.frozen = 0
        tgt._mon_was_impaired_death = True
        _mon_on_freeze_shatter(eng, side)
        return True
    return False


def _has_frozen_lane(eng: Any, side: int) -> bool:
    return any(t > 0 for t in eng.players[side].lane_locked_turns)


def _count_frozen_lanes(eng: Any, side: int) -> int:
    return sum(1 for t in eng.players[side].lane_locked_turns if t > 0)


def _lock_leftmost_empty_lane(eng: Any, target_side: int, dur: int = 1) -> bool:
    opp = eng.players[target_side]
    for sl in range(BOARD_SLOTS):
        if opp.board[sl] is None and opp.lane_locked_turns[sl] <= 0:
            opp.lane_locked_turns[sl] = max(opp.lane_locked_turns[sl], max(1, dur))
            return True
    return False


def _has_dr(eng: Any, side: int, u: MonsterUnit) -> bool:
    if u.dmg_reduce_flat > 0 or getattr(u, "_mon_temp_dr", 0) > 0:
        return True
    if any(pa.get("kind") == "dmg_reduce" for pa in u.passives):
        return True
    return mon_get_combat_dmg_reduce(eng, side, u, None) > 0


def _strip_one_positive_buff(u: MonsterUnit) -> bool:
    if u is None or u.deff <= 0:
        return False
    if u.temp_atk_buff > 0:
        u.temp_atk_buff = 0
        return True
    if u.perm_atk_buff > 0:
        u.atk = max(0, u.atk - u.perm_atk_buff)
        u.perm_atk_buff = 0
        return True
    if u.temp_def_buff > 0:
        rm = u.temp_def_buff
        u.temp_def_buff = 0
        u.max_def = max(1, u.max_def - rm)
        u.deff = min(u.deff, u.max_def)
        return True
    if u.taunt:
        u.taunt = False
        return True
    if u.evasion_turns > 0:
        u.evasion_turns = 0
        return True
    if u.stealth:
        u.stealth = False
        u.stealth_turns = 0
        return True
    if u.half_dmg_turns > 0:
        u.half_dmg_turns = 0
        return True
    return False


def _strip_all_positive_buffs(u: MonsterUnit) -> int:
    cnt = 0
    for _ in range(12):
        if _strip_one_positive_buff(u):
            cnt += 1
        else:
            break
    return cnt


def _cleanse_one_negative(u: MonsterUnit) -> bool:
    if u is None or u.deff <= 0:
        return False
    if u.burn_turns > 0 or u.burn > 0:
        u.burn = 0
        u.burn_turns = 0
        return True
    if u.poison > 0:
        u.poison = 0
        return True
    if u.bleed_turns > 0 or u.bleed > 0:
        u.bleed = 0
        u.bleed_turns = 0
        return True
    if u.contagion_turns > 0:
        u.contagion_turns = 0
        return True
    if u.frozen > 0:
        u.frozen = 0
        return True
    if u.sleep_turns > 0:
        u.sleep_turns = 0
        return True
    if u.silenced > 0:
        u.silenced = 0
        return True
    if u.disarm_turns > 0:
        u.disarm_turns = 0
        return True
    if getattr(u, "skill_locked_turns", 0) > 0:
        u.skill_locked_turns = 0
        return True
    if u.rooted > 0:
        u.rooted = 0
        return True
    if u.blind_turns > 0:
        u.blind_turns = 0
        return True
    if u.vulnerable_turns > 0:
        u.vulnerable_turns = 0
        return True
    if u.anti_heal_turns > 0:
        u.anti_heal_turns = 0
        return True
    if u.weakened > 0:
        u.weakened = 0
        return True
    return False


def _is_wounded(u: Optional[MonsterUnit]) -> bool:
    return bool(u is not None and u.deff > 0 and u.deff < u.max_def)


def _apply_bleed(eng: Any, target_side: int, target: Optional[MonsterUnit], dur: int = 3, source_side: int = -1) -> None:
    if target is None or target.deff <= 0 or target.is_barrier:
        return
    if target.status_immune or mon_has_adj_status_immune(eng, target_side, target):
        return
    target.bleed = 5
    target.bleed_turns = max(target.bleed_turns, int(dur))


# =====================================================================
# 1. PASSIVE INIT / SUMMON HOOKS
# =====================================================================
def mon_on_summon(eng: Any, side: int, u: MonsterUnit) -> None:
    if u is None or u.deff <= 0 or u.is_silenced():
        return
    p = eng.players[side]
    opp_side = 1 - side
    opp = eng.players[opp_side]

    for pa in u.passives:
        k = str(pa.get("kind", ""))
        if not k.startswith("mon_"):
            continue

        # #479 P1: Blazing Gate Blessing
        if k == "mon_f_479_gate_blessing":
            others = [au for au in _living(eng, side) if au is not u and not au.is_barrier]
            fire_others = [au for au in others if au.element == 0]
            tgt = _strongest(fire_others) if fire_others else _strongest(others)
            if tgt is not None:
                amt = int(pa.get("v1", 3)) if fire_others else int(pa.get("v2", 2))
                cap_atk = tgt.base_atk * 2
                add = max(0, min(amt, cap_atk - tgt.atk))
                if add > 0:
                    tgt.atk += add
                    tgt.perm_atk_buff += add

        # #531 P1: Alchemical Detonation
        elif k == "mon_f_531_alch_detonate":
            burning = [eu for eu in _living(eng, opp_side) if eu.burn_turns > 0]
            if burning:
                tgt = _strongest(burning)
                if tgt is not None:
                    tslot = tgt.slot
                    tgt._mon_was_burning_death = True
                    tgt.burn = 0
                    tgt.burn_turns = 0
                    adj = _adj_units(eng, opp_side, tslot)
                    eng._dmg_cause = "passive"
                    eng._damage_unit(opp_side, tgt, int(pa.get("v1", 8)), source_side=side, killer_unit=u)
                    for au in adj:
                        if not eng.done and au.deff > 0:
                            eng._damage_unit(opp_side, au, int(pa.get("v2", 3)), source_side=side, killer_unit=u, is_aoe=True)
            else:
                wk = _weakest(_living(eng, opp_side))
                if wk is not None:
                    _apply_burn(eng, opp_side, wk, int(pa.get("burn", 5)), int(pa.get("dur", 2)), side)

        # #531 P2: Smoke-Flask Veil (1T Stealth)
        elif k == "mon_f_531_smoke_veil":
            u.stealth = True
            u.stealth_turns = max(u.stealth_turns, int(pa.get("dur", 1)))

        # #539 P1 & #484 P1: Fire Domain Herald / High Oracle of the Pyre
        elif k in ("mon_f_539_domain_herald", "mon_f_484_high_oracle"):
            _escalate_fire_arena(eng, side)

        # #567 P1: Ember Rift Step
        elif k == "mon_f_567_rift_step":
            eu = _opp_unit(eng, opp_side, u.slot)
            if eu is not None:
                _apply_burn(eng, opp_side, eu, int(pa.get("v1", 5)), int(pa.get("dur", 2)), side)
            if any(au is not u and au.element == 0 for au in _living(eng, side)):
                p.temp_mana += int(pa.get("mana", 1))

        # #534 P1: Hellfire Chains (Root 1T + Burn 6x2 on strongest enemy)
        elif k == "mon_f_534_hellfire_chains":
            st = _strongest(_living(eng, opp_side))
            if st is not None:
                if not st.status_immune:
                    eng._apply_status(opp_side, st, "root", 1, source_side=side)
                _apply_burn(eng, opp_side, st, int(pa.get("v1", 6)), int(pa.get("dur", 2)), side)

        # #541 P1: Spectral Rider (Stealth until end of owner's next turn or first attack)
        elif k == "mon_f_541_spectral_rider":
            u.stealth = True
            u.stealth_turns = max(u.stealth_turns, 2)  # lasts through owner's next turn so ambush strike works after summoning sickness
            u._mon_stealth_ambush_ready = True

        # #506 P1: Three-Headed Hellhound (Twin Strike)
        elif k == "mon_f_506_cerberus_twin":
            u.double_strike = True

        # #543 P1: Immortal Cavalry Bastion (Undying 1/Match)
        elif k == "mon_f_543_cavalry_bastion":
            u.undying_ready = True

        # === WATER ELEMENT-PATH ON-SUMMON ===
        # #584 P1: Trilobite Tide-Shell (+4 perm DEF to weakest other Water ally or +3 other ally; 5+ hand -> +1 temp Mana)
        elif k == "mon_w_584_trilobite_shell":
            others = [au for au in _living(eng, side) if au is not u]
            w_others = [au for au in others if au.element == 1]
            tgt = _weakest(w_others) if w_others else _weakest(others)
            if tgt is not None:
                add = int(pa.get("v1", 4)) if w_others else int(pa.get("v2", 3))
                tgt.max_def += add
                tgt.deff += add
                tgt.perm_def_buff += add
            if len(p.hand) >= 5:
                p.temp_mana += int(pa.get("mana", 1))

        # #626 P2: Slippery Scales (Stealth until end of owner's next turn or first attack)
        elif k == "mon_w_626_slippery_scales":
            u.stealth = True
            u.stealth_turns = max(u.stealth_turns, 2)
            u._mon_stealth_ambush_ready = True

        # #595 P1: Drowning Silk Web (Root 1T strongest enemy + Mana Burn 3 on opponent next turn)
        elif k == "mon_w_595_drowning_web":
            st = _strongest(_living(eng, opp_side))
            if st is not None and not st.status_immune:
                eng._apply_status(opp_side, st, "root", 1, source_side=side)
            opp.mana_burn_turns = max(opp.mana_burn_turns, int(pa.get("dur", 1)))
            opp.mana_burn_dmg = max(opp.mana_burn_dmg, int(pa.get("v1", 3)))

        # #596 P1: Kraken Undertow Grasp (Gravity Pull strongest enemy opposite if empty & not Rooted + Disarm 1T regardless)
        elif k == "mon_w_596_kraken_grasp":
            st = _strongest(_living(eng, opp_side))
            if st is not None:
                if 0 <= u.slot < BOARD_SLOTS and opp.board[u.slot] is None and opp.lane_locked_turns[u.slot] <= 0 and st.rooted <= 0:
                    opp.board[st.slot] = None
                    st.slot = u.slot
                    opp.board[u.slot] = st
                if not st.status_immune:
                    st.disarm_turns = max(st.disarm_turns, int(pa.get("dur", 1)))

        # #603 P1 & #615 P1: Water Domain Herald / Eclipse Tide-Herald
        elif k in ("mon_w_603_domain_herald", "mon_w_615_eclipse_herald"):
            _escalate_element_arena(eng, side, 1)

        # #650 P1: Cambrian Abyss Throne (Undying 1/Match)
        elif k == "mon_w_650_cambrian_throne":
            u.undying_ready = True

        # === NATURE ELEMENT-PATH ON-SUMMON ===
        # #693 P1: Sapling Trickster (spawn 4/8 Sprout if space; if >=3 living allies -> +2 perm DEF to all other allies)
        elif k == "mon_n_693_sapling_trickster":
            _spawn_nature_token(eng, side, "Nature Sprout", 4, 8)
            living_all = _living(eng, side)
            if len(living_all) >= 3:
                for au in living_all:
                    if au is not u:
                        cap_d = au.base_def * 2
                        add = max(0, min(int(pa.get("v1", 2)), cap_d - au.max_def))
                        if add > 0:
                            au.max_def += add
                            au.deff += add
                            au.perm_def_buff += add

        # #688 P1: Blight-Steed Stalker (Stealth until end of next turn or first attack)
        elif k == "mon_n_688_blight_stalker":
            u.stealth = True
            u.stealth_turns = max(u.stealth_turns, 2)
            u._mon_stealth_ambush_ready = True

        # #730 P1: Living Root-Fortress (spawn 4/8 Sprout)
        elif k == "mon_n_730_root_fortress":
            _spawn_nature_token(eng, side, "Nature Sprout", 4, 8)

        # #736 P1 & #759 P1: Nature Domain Herald / Blight-Lich Domain Warden
        elif k in ("mon_n_736_domain_herald", "mon_n_759_blight_lich"):
            _escalate_element_arena(eng, side, 2)

        # #767 P1: Queen of the Overgrowth (Status Immune)
        elif k == "mon_n_767_overgrowth_queen":
            u.status_immune = True

        # === EARTH ELEMENT-PATH ON-SUMMON ===
        # #1010 P1: Stone-Anchor Pull (if opposite empty & unlocked -> pull weakest non-Rooted enemy & deal 4 rock dmg)
        elif k == "mon_e_1010_anchor_pull":
            if 0 <= u.slot < BOARD_SLOTS and opp.board[u.slot] is None and opp.lane_locked_turns[u.slot] <= 0:
                cands = [eu for eu in _living(eng, opp_side) if eu.rooted <= 0]
                wk = _weakest(cands)
                if wk is not None:
                    opp.board[wk.slot] = None
                    wk.slot = u.slot
                    opp.board[u.slot] = wk
                    eng._dmg_cause = "passive"
                    eng._damage_unit(opp_side, wk, int(pa.get("v1", 4)), source_side=side, killer_unit=u)

        # #1046 P1: Dwarven Rune-Anvil (adjacent allies +4 perm DEF up to +100% base)
        elif k == "mon_e_1046_rune_anvil":
            for au in _adj_units(eng, side, u.slot):
                cap_d = au.base_def * 2
                add = max(0, min(int(pa.get("v1", 4)), cap_d - au.max_def))
                if add > 0:
                    au.max_def += add; au.deff += add; au.perm_def_buff += add

        # #971 P1: Chasm-Whisperer (Stealth until end of next turn or first attack)
        elif k == "mon_e_971_chasm_whisper":
            u.stealth = True
            u.stealth_turns = max(u.stealth_turns, 2)
            u._mon_stealth_ambush_ready = True

        # #1058 P1 & #1038 P1: Earth Domain Herald / Cyclops Petrifying Gaze
        elif k in ("mon_e_1058_domain_herald", "mon_e_1038_cyclops_gaze"):
            _escalate_element_arena(eng, side, 5)

        # #1051 P1: Tectonic Rift-Step (Haste)
        elif k == "mon_e_1051_rift_step":
            u.haste = True
            u.can_attack = True

        # #1065 P1: War-Queen's Bulwark (Taunt + Undying 1/Match)
        elif k == "mon_e_1065_warqueen_bulwark":
            u.taunt = True
            u.undying_ready = True

        # #1050 P1: World-Burrower Titan (Spell Immune)
        elif k == "mon_e_1050_world_burrower":
            u.spell_immune = True

        # === ICE ELEMENT-PATH ON-SUMMON ===
        # #887 P1: Hibernation Chill (Sleep 1T weakest non-Status Immune enemy)
        elif k == "mon_i_887_hibernation_chill":
            valid = [eu for eu in _living(eng, opp_side) if not eu.status_immune]
            wk = _weakest(valid)
            if wk is not None:
                eng._apply_status(opp_side, wk, "sleep", int(pa.get("dur", 1)), source_side=side)

        # #917 P1: Frosthound Bulwark (Taunt)
        elif k == "mon_i_917_frosthound_bulwark":
            u.taunt = True

        # #923 P1: Frost-Axe Lock (Freeze 1T opposite; fallback Disarm 1T strongest valid)
        elif k == "mon_i_923_frost_axe_lock":
            dur = int(pa.get("dur", 1))
            opp_u = _opp_unit(eng, opp_side, u.slot)
            if opp_u is not None and not opp_u.status_immune:
                eng._apply_status(opp_side, opp_u, "freeze", dur, source_side=side)
            else:
                valid = [eu for eu in _living(eng, opp_side) if not eu.status_immune]
                st = _strongest(valid)
                if st is not None:
                    eng._apply_status(opp_side, st, "disarm", dur, source_side=side)

        # #937 P1: Frost-Carapace Ambush (Stealth until end of next turn / attack)
        elif k == "mon_i_937_frost_carapace_ambush":
            u.stealth = True
            u.stealth_turns = max(u.stealth_turns, 2)
            u._mon_stealth_ambush_ready = True

        # #938 P1: Ice Domain Herald (shared-arena priority for Ice=4)
        elif k == "mon_i_938_ice_domain_herald":
            _escalate_element_arena(eng, side, 4)

        # #949 P1: Frost-Banshee Wail (Sleep 1T 2 weakest non-Status Immune enemies)
        elif k == "mon_i_949_banshee_wail":
            valid = sorted([eu for eu in _living(eng, opp_side) if not eu.status_immune], key=lambda x: (x.atk, x.deff, x.slot))
            for wk in valid[:2]:
                eng._apply_status(opp_side, wk, "sleep", int(pa.get("dur", 1)), source_side=side)

        # #951 P1: Lich's Permafrost Seal (Mana Lock 2 1T cap 3 + Weaken -3 ATK 1T top 2 enemies)
        elif k == "mon_i_951_lich_permafrost_seal":
            eng.players[opp_side].locked_mana_next = min(3, eng.players[opp_side].locked_mana_next + int(pa.get("v1", 2)))
            valid = _sort_strongest([eu for eu in _living(eng, opp_side) if not eu.status_immune])
            for st in valid[:2]:
                eng._apply_status(opp_side, st, "weaken", int(pa.get("v2", 3)), source_side=side)

        # === ELECTRIC ELEMENT-PATH ON-SUMMON ===
        elif k == "mon_el_799_storm_raider_rush":
            u.haste = True
            u.can_attack = True
        elif k == "mon_el_811_phantom_short_circuit":
            valid = [eu for eu in _living(eng, opp_side) if not eu.status_immune]
            st = _strongest(valid)
            if st is not None:
                eng._apply_status(opp_side, st, "silence", int(pa.get("dur", 1)), source_side=side)
                if _has_active_skill(st) and not eng.done:
                    eng._damage_unit(opp_side, st, int(pa.get("v1", 4)), source_side=side, killer_unit=u)
        elif k == "mon_el_800_oracle_static_veil":
            u.stealth = True
            u.stealth_turns = max(u.stealth_turns, 2)
        elif k == "mon_el_805_hive_spark_disruption":
            valid = [eu for eu in _living(eng, opp_side) if not eu.status_immune]
            with_sk = [eu for eu in valid if _has_active_skill(eu)]
            st = _strongest(with_sk) if with_sk else _strongest(valid)
            if st is not None:
                eng._apply_status(opp_side, st, "skill_lock", int(pa.get("dur", 1)), source_side=side)
        elif k == "mon_el_859_electric_domain_herald":
            _escalate_element_arena(eng, side, 3)
        elif k == "mon_el_837_thunder_cavalry_bulwark":
            u.taunt = True
        elif k == "mon_el_868_leviathan_static_citadel":
            u.spell_immune = True

        # === DARK ELEMENT-PATH ON-SUMMON ===
        elif k == "mon_d_1084_hex_imp_mischief":
            valid = [eu for eu in _living(eng, opp_side) if not eu.status_immune]
            st = _strongest(valid)
            if st is not None:
                eng._apply_status(opp_side, st, "anti_heal", int(pa.get("dur", 2)), source_side=side)
            _deck_mill(eng, opp_side, int(pa.get("v1", 1)))
        elif k == "mon_d_1083_moon_shaman_totem":
            u.taunt = True
        elif k == "mon_d_1108_shadow_dancer_cloak":
            u.stealth = True
            u.stealth_turns = max(u.stealth_turns, 2)
        elif k == "mon_d_1145_dark_domain_herald":
            _escalate_element_arena(eng, side, 6)
        elif k == "mon_d_1149_nightmare_terror":
            valid = _sort_strongest([eu for eu in _living(eng, opp_side) if not eu.status_immune])
            for st in valid[:2]:
                eng._apply_status(opp_side, st, "weaken", int(pa.get("v1", 3)), source_side=side)
            _deck_mill(eng, opp_side, int(pa.get("v2", 2)))
        elif k == "mon_d_1133_abyssal_shell_agony":
            u.taunt = True
        elif k == "mon_d_1161_immortal_horned_bulwark":
            u.undying_ready = True

        # === LIGHT ELEMENT-PATH ON-SUMMON ===
        elif k == "mon_l_1202_sun_wolf_purity_howl":
            aff = _sort_strongest([au for au in _living(eng, side) if not _is_pure_unit(au)])
            if aff and _cleanse_one_with_hooks(eng, side, aff[0]):
                pass
            else:
                eng._heal_commander_with_hooks(side, int(pa.get("hp", 4)))
        elif k == "mon_l_1222_dazzling_halo":
            valid = [eu for eu in _living(eng, opp_side) if not eu.status_immune]
            st = _strongest(valid)
            if st is not None:
                eng._apply_status(opp_side, st, "blind", int(pa.get("dur", 1)), source_side=side)
        elif k == "mon_l_1232_radiant_chimera_glare":
            for st in _sort_strongest([eu for eu in _living(eng, opp_side) if not eu.status_immune])[:2]:
                eng._apply_status(opp_side, st, "blind", int(pa.get("dur", 1)), source_side=side)
        elif k == "mon_l_1233_luminous_tentacle_veil":
            u.stealth = True
            u.stealth_turns = max(u.stealth_turns, 2)
        elif k == "mon_l_1254_light_domain_herald":
            _escalate_element_arena(eng, side, 7)
        elif k == "mon_l_1265_sanctified_queen_bulwark":
            u.taunt = True

        # === AIR ELEMENT-PATH ON-SUMMON ===
        elif k == "mon_a_1301_wind_gate_dive":
            u.haste = True
            u.can_attack = True
        elif k == "mon_a_1319_wind_scorpion_glide":
            u.stealth = True
            u.stealth_turns = max(u.stealth_turns, 2)
        elif k == "mon_a_1280_ogre_gust_exhale":
            u.taunt = True
        elif k == "mon_a_1324_air_domain_herald":
            _escalate_element_arena(eng, side, 8)
        elif k == "mon_a_1368_wind_empress_bulwark":
            u.taunt = True
        elif k == "mon_a_1271_immortal_cyclone_hound":
            u.taunt = True
            u.undying_ready = True

        # === SAND ELEMENT-PATH ON-SUMMON ===
        elif k == "mon_s_1376_ogre_quicksand":
            opp_u = _opp_unit(eng, opp_side, u.slot)
            tgt = opp_u if (opp_u is not None and not opp_u.status_immune and not mon_has_adj_status_immune(eng, opp_side, opp_u)) else _strongest([eu for eu in _living(eng, opp_side) if not eu.status_immune and not mon_has_adj_status_immune(eng, opp_side, eu)])
            if tgt is None:
                tgt = opp_u if opp_u is not None else _strongest(_living(eng, opp_side))
            if tgt is not None and not eng.done:
                if not tgt.status_immune and not mon_has_adj_status_immune(eng, opp_side, tgt):
                    eng._apply_status(opp_side, tgt, "root", int(pa.get("dur", 1)), source_side=side)
                if tgt.deff > 0 and not eng.done:
                    eng._damage_unit(opp_side, tgt, int(pa.get("v1", 2)), source_side=side, killer_unit=u)
        elif k == "mon_s_1405_sandstone_bulwark":
            u.taunt = True
        elif k == "mon_s_1433_cunning_dust_trick":
            st = _strongest([eu for eu in _living(eng, opp_side) if not eu.is_barrier and not eu.status_immune and not mon_has_adj_status_immune(eng, opp_side, eu)])
            if st is not None:
                eng._apply_status(opp_side, st, "blind", int(pa.get("dur", 1)), source_side=side)
            for eu in list(_living(eng, opp_side)):
                if eu.deff > 0 and not eng.done:
                    eng._damage_unit(opp_side, eu, int(pa.get("v1", 2)), source_side=side, killer_unit=u, is_aoe=True)
        elif k == "mon_s_1392_sand_domain_herald":
            _escalate_element_arena(eng, side, 9)
        elif k == "mon_s_1466_dune_bat_ambush":
            u.stealth = True
            u.stealth_turns = max(u.stealth_turns, 2)
        elif k == "mon_s_1463_dune_empress_citadel":
            u.taunt = True
        elif k == "mon_s_1468_hidden_dune_burrow":
            u.stealth = True
            u.stealth_turns = max(u.stealth_turns, 2)
        elif k == "mon_s_1439_desert_titan_citadel":
            u.spell_immune = True
    from . import tribe_mechanics as _tr
    _tr.tr_on_summon(eng, side, u)


# =====================================================================
# 2. TURN START & TURN END HOOKS
# =====================================================================
def mon_on_turn_start(eng: Any, side: int) -> None:
    p = eng.players[side]
    opp_side = 1 - side
    p._mon_manual_skills_turn = 0
    p._mon_774_disc_used = False
    p._mon_relocates_turn = 0

    # Expire temporary DEF & temporary Taunt granted until start of owner's next turn
    for u in list(_living_incl_cocoon(eng, side)):
        exp_d = getattr(u, "_mon_temp_def_exp", 0)
        if exp_d > 0:
            u.temp_def_buff = max(0, u.temp_def_buff - exp_d)
            u.max_def = max(1, u.max_def - exp_d)
            u.deff = min(u.deff, u.max_def)
            u._mon_temp_def_exp = 0
        if getattr(u, "_mon_temp_taunt", False):
            u._mon_temp_taunt = False
            if not any(pa.get("kind") == "taunt" for pa in u.passives):
                u.taunt = False
        # #539 Cocoon emergence trigger (cocoon_turns was decremented to 0 in _begin_turn)
        if getattr(u, "_mon_cocoon_pending", False) and u.cocoon_turns <= 0 and u.deff > 0:
            u._mon_cocoon_pending = False
            if u.anti_heal_turns <= 0:
                u.heal_def(10)
            for sl in (u.slot - 1, u.slot, u.slot + 1):
                eu = _opp_unit(eng, opp_side, sl)
                if eu is not None:
                    _apply_burn(eng, opp_side, eu, 5, 2, side)

        # #637 Seabed Cocoon emergence trigger (restore +12 DEF, draw 1 extra card, Mana Lock 1)
        if getattr(u, "_mon_637_cocoon_pending", False) and u.cocoon_turns <= 0 and u.deff > 0:
            u._mon_637_cocoon_pending = False
            if u.anti_heal_turns <= 0:
                u.heal_def(12)
            eng._draw_card(side, check_deckout=False)
            eng.players[opp_side].locked_mana_next = min(3, eng.players[opp_side].locked_mana_next + 1)

        # Clear #613 first-hit DR at start of owner's turn
        if getattr(u, "_mon_613_first_dr", 0) > 0:
            u._mon_613_first_dr = 0
        if getattr(u, "_mon_694_reflect_pct", 0) > 0:
            u._mon_694_reflect_pct = 0
        if getattr(u, "_mon_temp_dr", 0) > 0:
            u._mon_temp_dr = 0
        if getattr(u, "_mon_temp_cap", 0) > 0:
            u._mon_temp_cap = 0
        # #990 Stone-Shell Cocoon emergence
        if getattr(u, "_mon_990_cocoon_pending", False) and u.cocoon_turns <= 0 and u.deff > 0:
            u._mon_990_cocoon_pending = False
            _restore_def(eng, side, u, 8)
            u.temp_atk_buff += 4
        # #937 Cryo-Chitin Cocoon emergence (+8 DEF restore, 7 dmg weakest enemy + Disarm 1T)
        if getattr(u, "_mon_937_cocoon_pending", False) and u.cocoon_turns <= 0 and u.deff > 0:
            u._mon_937_cocoon_pending = False
            _restore_def(eng, side, u, 8)
            wk = _weakest(_living(eng, opp_side))
            if wk is not None and not eng.done:
                eng._damage_unit(opp_side, wk, 7, source_side=side, killer_unit=u)
                if wk.deff > 0 and not wk.status_immune:
                    eng._apply_status(opp_side, wk, "disarm", 1, source_side=side)
        # #798 Static-Chitin Cocoon emergence (+8 DEF restore + 6 dmg 2 weakest enemies)
        if getattr(u, "_mon_798_cocoon_pending", False) and u.cocoon_turns <= 0 and u.deff > 0:
            u._mon_798_cocoon_pending = False
            _restore_def(eng, side, u, 8)
            wks = sorted(_living(eng, opp_side), key=lambda x: (x.atk, x.deff, x.slot))[:2]
            for wk in wks:
                if wk.deff > 0 and not eng.done:
                    eng._damage_unit(opp_side, wk, 6, source_side=side, killer_unit=u, is_aoe=True)
        # #1130 Shadow-Carapace Cocoon emergence (+10 DEF restore + 5 dmg & Vulnerable 1T top 2 enemies)
        if getattr(u, "_mon_1130_cocoon_pending", False) and u.cocoon_turns <= 0 and u.deff > 0:
            u._mon_1130_cocoon_pending = False
            _restore_def(eng, side, u, 10)
            for eu in _sort_strongest(_living(eng, opp_side))[:2]:
                if eu.deff > 0 and not eng.done:
                    eng._damage_unit(opp_side, eu, 5, source_side=side, killer_unit=u, is_aoe=True)
                    if eu.deff > 0:
                        _apply_vulnerable(eng, opp_side, eu, 1)
        # #1224 Chrysalis of Dawn emergence (Cleanse 1 from every afflicted ally incl self -> +10 DEF self -> 8 dmg strongest)
        if getattr(u, "_mon_1224_cocoon_pending", False) and u.cocoon_turns <= 0 and u.deff > 0:
            u._mon_1224_cocoon_pending = False
            for au in list(_living(eng, side)):
                if au.deff > 0 and not eng.done:
                    _cleanse_one_with_hooks(eng, side, au)
            _restore_def(eng, side, u, 10)
            st = _strongest(_living(eng, opp_side))
            if st is not None and not eng.done:
                eng._damage_unit(opp_side, st, 8, source_side=side, killer_unit=u)
        # #1369 Sky-Silk Cocoon emergence (+10 DEF restore, relocate opposite empty enemy lane, 8 dmg weakest)
        if getattr(u, "_mon_1369_cocoon_pending", False) and u.cocoon_turns <= 0 and u.deff > 0:
            u._mon_1369_cocoon_pending = False
            _restore_def(eng, side, u, 10)
            if u.rooted <= 0:
                for dst in range(BOARD_SLOTS):
                    if _is_empty_lane(eng, side, dst) and _opp_lane_empty(eng, opp_side, dst):
                        _relocate_unit_to(eng, side, u, dst)
                        break
            wk = _weakest(_living(eng, opp_side))
            if wk is not None and not eng.done:
                eng._damage_unit(opp_side, wk, 8, source_side=side, killer_unit=u)
        # #1409 Gilded Sand-Cocoon emergence (+10 DEF restore, 9 dmg top 2 enemies [13 if Wounded], Bleed 5x3T)
        if getattr(u, "_mon_1409_cocoon_pending", False) and u.cocoon_turns <= 0 and u.deff > 0:
            u._mon_1409_cocoon_pending = False
            _restore_def(eng, side, u, 10)
            for eu in _sort_strongest(_living(eng, opp_side))[:2]:
                if eu.deff > 0 and not eng.done:
                    d_em = 13 if _is_wounded(eu) else 9
                    eng._damage_unit(opp_side, eu, d_em, source_side=side, killer_unit=u, is_aoe=True)
                    if eu.deff > 0:
                        _apply_bleed(eng, opp_side, eu, 3, side)
        if getattr(u, "_mon_temp_ev", 0) > 0:
            u._mon_temp_ev = 0
        # #726 Colony Cocoon emergence trigger
        if getattr(u, "_mon_726_cocoon_pending", False) and u.cocoon_turns <= 0 and u.deff > 0:
            u._mon_726_cocoon_pending = False
            _restore_def(eng, side, u, 12)
            for au in _living(eng, side):
                if au is not u:
                    au.temp_atk_buff += 3
                    _apply_temp_def(au, 3)

    # #615 P1: Eclipse Tide-Herald aura (if OPPONENT has living #615 AND Water Arena active -> lock 1 Mana this turn, non-stacking, cap 3)
    if eng.env_id == 1 and eng.env_level > 0:
        if any(not eu.is_silenced() and any(pa.get("kind") == "mon_w_615_eclipse_herald" for pa in eu.passives) for eu in _living(eng, opp_side)):
            if p.mana > 0:
                p.mana = max(0, p.mana - 1)

    # Start-of-turn monster passives
    for u in list(_living(eng, side)):
        if eng.done or u.deff <= 0 or u.is_silenced():
            continue
        for pa in u.passives:
            k = str(pa.get("kind", ""))
            # #521 P1: Ashen Wraith Seal
            if k == "mon_f_521_wraith_seal" and _once_turn(u, "521_seal", eng.turn):
                burning = [eu for eu in _living(eng, opp_side) if eu.burn_turns > 0]
                if burning:
                    tgt = _strongest(burning)
                    if tgt is not None and not tgt.status_immune:
                        tgt.skill_locked_turns = max(getattr(tgt, "skill_locked_turns", 0), 1)
                else:
                    st = _strongest(_living(eng, opp_side))
                    if st is not None:
                        _apply_burn(eng, opp_side, st, int(pa.get("v1", 5)), int(pa.get("dur", 2)), side)
            # #564 P1: War-Queen's Siege Aura
            elif k == "mon_f_564_siege_aura" and _once_turn(u, "564_siege", eng.turn):
                ens = sorted(_living(eng, opp_side), key=lambda x: x.slot)
                if ens:
                    picks = [ens[0]] if len(ens) == 1 else [ens[0], ens[-1]]
                    for tgt in picks:
                        _apply_burn(eng, opp_side, tgt, int(pa.get("v1", 6)), int(pa.get("dur", 2)), side)
            # #629 P2: Purifying Tide-Nectar (Start of Turn 1/Turn: Cleanse 1 weakest afflicted ally + restore +4 DEF)
            elif k == "mon_w_629_tide_nectar" and _once_turn(u, "629_nectar", eng.turn):
                aff = [au for au in _living(eng, side) if (au.burn_turns > 0 or au.poison > 0 or au.bleed_turns > 0 or au.contagion_turns > 0 or au.frozen > 0 or au.sleep_turns > 0 or au.silenced > 0 or au.disarm_turns > 0 or getattr(au, "skill_locked_turns", 0) > 0 or au.rooted > 0 or au.blind_turns > 0 or au.vulnerable_turns > 0 or au.anti_heal_turns > 0 or au.weakened > 0)]
                wk = _weakest(aff)
                if wk is not None and _cleanse_one_negative(wk):
                    if wk.anti_heal_turns <= 0:
                        wk.heal_def(int(pa.get("v1", 4)))
            # #650 P1: Cambrian Abyss Throne (Start of Turn 1/Turn: Draw 1 extra card -> Extra Draw hooks -> if hand >= 5 restore +6 DEF)
            elif k == "mon_w_650_cambrian_throne" and _once_turn(u, "650_throne", eng.turn):
                eng._draw_card(side, check_deckout=False)
                if len(p.hand) >= 5 and u.deff > 0 and u.anti_heal_turns <= 0:
                    u.heal_def(int(pa.get("v1", 6)))
            # #713 P1: Blighted Eclipse Aura (SoT 1/Turn: Weaken -2 ATK up to 3 strongest Poisoned enemies)
            elif k == "mon_n_713_blighted_eclipse" and _once_turn(u, "713_eclipse", eng.turn):
                pois = _sort_strongest([eu for eu in _living(eng, opp_side) if eu.poison > 0])
                for tgt in pois[: int(pa.get("cap", 3))]:
                    if not tgt.status_immune:
                        eng._apply_status(opp_side, tgt, "weaken", int(pa.get("v1", 2)), source_side=side)
            # #759 P1: Blight-Lich Domain Warden (SoT while Nature Arena active: restore +5 missing DEF to self)
            elif k == "mon_n_759_blight_lich" and eng.env_id == 2 and eng.env_level > 0 and _once_turn(u, "759_regen", eng.turn):
                _restore_def(eng, side, u, int(pa.get("v1", 5)))
            # #739 P1: Overlord of the Bramble (SoT 1/Turn: snapshot already Rooted/Poisoned -> 3 dmg top 3 -> THEN Root strongest non-Rooted)
            elif k == "mon_n_739_bramble_overlord" and _once_turn(u, "739_overlord", eng.turn):
                pre_aff = _sort_strongest([eu for eu in _living(eng, opp_side) if eu.rooted > 0 or eu.poison > 0])
                eng._dmg_cause = "passive"
                for tgt in pre_aff[: int(pa.get("cap", 3))]:
                    if not eng.done and tgt.deff > 0:
                        eng._damage_unit(opp_side, tgt, int(pa.get("v1", 3)), source_side=side, killer_unit=u, is_aoe=True)
                non_r = [eu for eu in _living(eng, opp_side) if eu.rooted <= 0]
                st_nr = _strongest(non_r)
                if st_nr is not None and not st_nr.status_immune:
                    eng._apply_status(opp_side, st_nr, "root", int(pa.get("dur", 1)), source_side=side)
            # === EARTH START OF TURN ===
            # #998 P1: Tectonic Wail (SoT 1/Turn: if opp has Frozen Lane -> +3 temp ATK + 3 dmg top 3 enemies)
            elif k == "mon_e_998_tectonic_wail" and _once_turn(u, "998_wail", eng.turn):
                if _has_frozen_lane(eng, opp_side):
                    u.temp_atk_buff += int(pa.get("atk", 3))
                    eng._dmg_cause = "passive"
                    for tgt in _sort_strongest(_living(eng, opp_side))[: int(pa.get("cap", 3))]:
                        if not eng.done and tgt.deff > 0:
                            eng._damage_unit(opp_side, tgt, int(pa.get("v1", 3)), source_side=side, killer_unit=u, is_aoe=True)
            # #1058 P2: Living Monolith Aura (SoT while Earth Arena active, non-stacking across copies)
            elif k == "mon_e_1058_monolith_aura" and eng.env_id == 5 and eng.env_level > 0:
                if getattr(p, "_mon_1058_turn", -1) != eng.turn:
                    # Use u's turn tag + side check so 2 copies don't stack
                    if not any(au is not u and not au.is_silenced() and any(x.get("kind") == "mon_e_1058_monolith_aura" for x in au.passives) and getattr(au, "_mon_once", {}).get("1058_aura") == eng.turn for au in _living(eng, side)):
                        if _once_turn(u, "1058_aura", eng.turn):
                            for au in _living(eng, side):
                                if au is not u and au.element == 5:
                                    # Refresh +3 temp DEF without stacking
                                    cur_1058 = getattr(au, "_mon_1058_temp_def", 0)
                                    need = max(0, int(pa.get("v1", 3)) - cur_1058)
                                    if need > 0:
                                        _apply_temp_def(au, need)
                                        au._mon_1058_temp_def = cur_1058 + need
                            wounded = [au for au in _living(eng, side) if au.deff < au.max_def and au.anti_heal_turns <= 0]
                            wk = _weakest(wounded)
                            if wk is not None:
                                _restore_def(eng, side, wk, int(pa.get("v2", 4)))
            # #1038 P1: Cyclops Petrifying Gaze (SoT while Earth Arena active -> Weaken -3 strongest enemy, non-stacking)
            elif k == "mon_e_1038_cyclops_gaze" and eng.env_id == 5 and eng.env_level > 0:
                if not any(au is not u and not au.is_silenced() and any(x.get("kind") == "mon_e_1038_cyclops_gaze" for x in au.passives) and getattr(au, "_mon_once", {}).get("1038_gaze") == eng.turn for au in _living(eng, side)):
                    if _once_turn(u, "1038_gaze", eng.turn):
                        st = _strongest(_living(eng, opp_side))
                        if st is not None and not st.status_immune:
                            eng._apply_status(opp_side, st, "weaken", int(pa.get("v1", 3)), source_side=side)

            # === ICE ELEMENT-PATH TURN-START ===
            # #911 P1: Frost-Queen's Curse (-2 perm ATK min 1, cap -6 per target; 1x Skill Lock on first drop below base)
            elif k == "mon_i_911_frost_queen_curse":
                if _once_turn(u, "911_curse", eng.turn):
                    valid = [eu for eu in _living(eng, opp_side) if not eu.status_immune]
                    st = _strongest(valid)
                    if st is not None:
                        drained = getattr(st, "_mon_911_atk_drained", 0)
                        cap = int(pa.get("cap", 6))
                        red = min(int(pa.get("v1", 2)), max(0, cap - drained))
                        if red > 0:
                            actual = max(0, st.atk - max(1, st.atk - red))
                            st.atk = max(1, st.atk - red)
                            st._mon_911_atk_drained = drained + actual
                        if st.atk < st.base_atk and not getattr(st, "_mon_911_locked", False):
                            st._mon_911_locked = True
                            eng._apply_status(opp_side, st, "skill_lock", int(pa.get("dur", 1)), source_side=side)

            # #967 P1: World-Frost Resonance (if Ice Arena active -> top 2 other Ice/any allies +2/+2 perm cap +6/+6 per ally + 4 HP)
            elif k == "mon_i_967_world_frost_resonance":
                if getattr(eng, "env_id", -1) == 4 and _once_turn(u, "967_res", eng.turn):
                    others = [au for au in _living(eng, side) if au is not u]
                    ice_others = _sort_strongest([au for au in others if au.element == 4])
                    picks = ice_others[:2] if len(ice_others) >= 2 else (ice_others + [x for x in _sort_strongest(others) if x not in ice_others])[:2]
                    cap = int(pa.get("cap", 6))
                    inc = int(pa.get("v1", 2))
                    for tgt in picks:
                        used = getattr(tgt, "_mon_967_buffed", 0)
                        add = min(inc, max(0, cap - used))
                        if add > 0:
                            tgt.atk += add
                            tgt.perm_atk_buff += add
                            tgt.max_def += add
                            tgt.deff += add
                            tgt.perm_def_buff += add
                            tgt._mon_967_buffed = used + add
                    eng._heal_commander_with_hooks(side, int(pa.get("hp", 4)))

            # === ELECTRIC ELEMENT-PATH TURN-START ===
            # #796 P2: Deep-Core Capacitor (4 dmg up to 3 strongest Silenced/Skill-Locked; if >=1 hit -> +3 temp DEF)
            elif k == "mon_el_796_deep_core_capacitor":
                if _once_turn(u, "796_cap", eng.turn):
                    qual = _sort_strongest([eu for eu in _living(eng, opp_side) if _is_silenced_or_locked(eu)])[: int(pa.get("cap", 3))]
                    hit_any = False
                    for eu in qual:
                        if eu.deff > 0 and not eng.done:
                            eng._damage_unit(opp_side, eu, int(pa.get("v1", 4)), source_side=side, killer_unit=u, is_aoe=True)
                            hit_any = True
                    if hit_any and u.deff > 0:
                        _apply_temp_def(u, int(pa.get("v2", 3)))

            # #860 P1: Storm-Titan's Authority (while Electric Arena active -> top 2 other Electric/any +2/+2 perm cap +6/ally + 4 face)
            elif k == "mon_el_860_storm_titan_authority":
                if getattr(eng, "env_id", -1) == 3 and _once_turn(u, "860_auth", eng.turn):
                    others = [au for au in _living(eng, side) if au is not u]
                    el_o = _sort_strongest([au for au in others if au.element == 3])
                    picks = el_o[:2] if len(el_o) >= 2 else (el_o + [x for x in _sort_strongest(others) if x not in el_o])[:2]
                    cap = int(pa.get("cap", 6))
                    inc = int(pa.get("v1", 2))
                    for tgt in picks:
                        used = getattr(tgt, "_mon_860_buffed", 0)
                        add = min(inc, max(0, cap - used))
                        if add > 0:
                            tgt.atk += add; tgt.perm_atk_buff += add
                            tgt.max_def += add; tgt.deff += add; tgt.perm_def_buff += add
                            tgt._mon_860_buffed = used + add
                    eng._damage_commander(opp_side, int(pa.get("face", 4)), source_side=side)

            # === DARK ELEMENT-PATH TURN-START ===
            # #1113 P1: Hive-Queen's Blood-Nectar (>=2 Dark allies -> +5 HP + Contagion 3T strongest non-Barrier without it, else 4 dmg)
            elif k == "mon_d_1113_hive_blood_nectar":
                dk_cnt = sum(1 for au in _living(eng, side) if au.element == 6)
                if dk_cnt >= 2 and _once_turn(u, "1113_nectar", eng.turn):
                    eng._heal_commander_with_hooks(side, int(pa.get("hp", 5)))
                    elig = [eu for eu in _living(eng, opp_side) if not eu.is_barrier and not eu.status_immune and eu.contagion_turns <= 0]
                    st = _strongest(elig)
                    if st is not None:
                        _apply_contagion(eng, opp_side, st, int(pa.get("dur", 3)), side)
                    else:
                        st_any = _strongest(_living(eng, opp_side))
                        if st_any is not None and not eng.done:
                            eng._damage_unit(opp_side, st_any, int(pa.get("v1", 4)), source_side=side, killer_unit=u)

            # #1167 P1: Dark-Domain Chimera (while Dark Arena active -> 3 dmg top 3 cursed + Deck Mill 1 ONCE + +4 HP if >=1 hit)
            elif k == "mon_d_1167_dark_domain_chimera":
                if getattr(eng, "env_id", -1) == 6 and _once_turn(u, "1167_chimera", eng.turn):
                    cursed = _sort_strongest([eu for eu in _living(eng, opp_side) if _has_dark_curse(eu)])[: int(pa.get("cap", 3))]
                    hit_any = False
                    for eu in cursed:
                        if eu.deff > 0 and not eng.done:
                            eu._mon_was_dark_cursed_death = True
                            eng._damage_unit(opp_side, eu, int(pa.get("v1", 3)), source_side=side, killer_unit=u, is_aoe=True)
                            if eu.deff > 0:
                                eu._mon_was_dark_cursed_death = False
                            hit_any = True
                    _deck_mill(eng, opp_side, 1)
                    if hit_any and not eng.done:
                        eng._heal_commander_with_hooks(side, int(pa.get("hp", 4)))

            # === LIGHT ELEMENT-PATH TURN-START ===
            elif k == "mon_l_1263_sun_fin_sovereign":
                if _hp_ge_70(eng, side) and _is_pure_unit(u) and _once_turn(u, "1263_fin", eng.turn):
                    used = getattr(u, "_mon_1263_buffed", 0)
                    cap = int(pa.get("cap", 6))
                    add = min(int(pa.get("v1", 2)), max(0, cap - used))
                    if add > 0:
                        u.atk += add; u.perm_atk_buff += add
                        u.max_def += add; u.deff += add; u.perm_def_buff += add
                        u._mon_1263_buffed = used + add
            elif k == "mon_l_1258_sun_burrower_radiance":
                if _hp_ge_70(eng, side) and _once_turn(u, "1258_rad", eng.turn):
                    valid = [eu for eu in _living(eng, opp_side) if not eu.status_immune]
                    st = _strongest(valid) or _strongest(_living(eng, opp_side))
                    if st is not None:
                        if not st.status_immune:
                            eng._apply_status(opp_side, st, "blind", int(pa.get("dur", 1)), source_side=side)
                        eng._damage_unit(opp_side, st, int(pa.get("v1", 4)), source_side=side, killer_unit=u)
            elif k == "mon_l_1266_prism_sanctum_resonance":
                if getattr(eng, "env_id", -1) == 7 and _once_turn(u, "1266_res", eng.turn):
                    others = [au for au in _living(eng, side) if au is not u]
                    lt_o = _sort_strongest([au for au in others if au.element == 7])
                    picks = lt_o[:2] if len(lt_o) >= 2 else (lt_o + [x for x in _sort_strongest(others) if x not in lt_o])[:2]
                    cap = int(pa.get("cap", 6))
                    inc = int(pa.get("v1", 2))
                    for tgt in picks:
                        used = getattr(tgt, "_mon_1266_buffed", 0)
                        add = min(inc, max(0, cap - used))
                        if add > 0:
                            tgt.atk += add; tgt.perm_atk_buff += add
                            tgt.max_def += add; tgt.deff += add; tgt.perm_def_buff += add
                            tgt._mon_1266_buffed = used + add
                    eng._heal_commander_with_hooks(side, int(pa.get("hp", 5)))

            # === AIR ELEMENT-PATH TURN-START ===
            elif k == "mon_a_1333_sky_current_throne":
                if getattr(eng, "env_id", -1) == 8 and _once_turn(u, "1333_throne", eng.turn):
                    others = [au for au in _living(eng, side) if au is not u]
                    air_o = _sort_strongest([au for au in others if au.element == 8])
                    picks = air_o[:2] if len(air_o) >= 2 else (air_o + [x for x in _sort_strongest(others) if x not in air_o])[:2]
                    cap = int(pa.get("cap", 6))
                    inc = int(pa.get("v1", 2))
                    for tgt in picks:
                        used = getattr(tgt, "_mon_1333_buffed", 0)
                        add = min(inc, max(0, cap - used))
                        if add > 0:
                            tgt.atk += add; tgt.perm_atk_buff += add
                            tgt.max_def += add; tgt.deff += add; tgt.perm_def_buff += add
                            tgt._mon_1333_buffed = used + add
                        tgt._mon_temp_ev = max(getattr(tgt, "_mon_temp_ev", 0), int(pa.get("ev", 15)))
                    eng._heal_commander_with_hooks(side, int(pa.get("hp", 4)))

            # === SAND ELEMENT-PATH TURN-START ===
            elif k == "mon_s_1453_sand_bone_hunger":
                if getattr(eng, "env_id", -1) == 9 and _once_turn(u, "1453_hunger", eng.turn):
                    cands = _sort_strongest([eu for eu in _living(eng, opp_side) if _is_wounded(eu) or eu.bleed_turns > 0])[:int(pa.get("cap", 3))]
                    hit_any = False
                    for eu in cands:
                        if eu.deff > 0 and not eng.done:
                            dlt = eng._damage_unit(opp_side, eu, int(pa.get("v1", 4)), source_side=side, killer_unit=u, is_aoe=True)
                            if dlt > 0:
                                hit_any = True
                    if hit_any and u.deff > 0:
                        used = getattr(u, "_mon_total_buff", 0)
                        cap_a = int(pa.get("atk", 6))
                        add = min(int(pa.get("v2", 2)), max(0, cap_a - used))
                        if add > 0:
                            u.atk += add; u.perm_atk_buff += add; u._mon_total_buff = used + add
    from . import tribe_mechanics as _tr
    _tr.tr_on_turn_start(eng, side)


def mon_on_turn_end_pre_burn(eng: Any, side: int) -> None:
    """Runs at End of Turn BEFORE Burn DoT ticks (guarantees #562 ordering)."""
    p = eng.players[side]
    opp_side = 1 - side
    opp = eng.players[opp_side]

    for u in list(_living(eng, side)):
        if eng.done or u.deff <= 0 or u.is_silenced():
            continue
        # #541 P1: Expire Spectral Rider stealth at end of owner's next turn if not already broken
        if getattr(u, "_mon_stealth_ambush_ready", False) and u.own_turns_survived >= 1:
            u._mon_stealth_ambush_ready = False
            u.stealth = False
            u.stealth_turns = 0

        for pa in u.passives:
            k = str(pa.get("kind", ""))
            # #472 P1: Ignited Volley Aura (+2 perm ATK to highest-ATK adj ally, max +8 total)
            if k == "mon_f_472_ignited_volley" and _once_turn(u, "472_volley", eng.turn):
                cap = int(pa.get("cap", 8))
                used = getattr(u, "_mon_total_buff", 0)
                if used < cap and any(eu.burn_turns > 0 for eu in _living(eng, opp_side)):
                    adj = [au for au in _adj_units(eng, side, u.slot) if not au.is_barrier]
                    if adj:
                        best = max(adj, key=lambda x: (x.atk, -x.slot))
                        add = min(int(pa.get("v1", 2)), cap - used)
                        if add > 0:
                            best.atk += add
                            best.perm_atk_buff += add
                            u._mon_total_buff = used + add

            # #471 P1: Astral Ember Breath (>=2 Burning -> weakest other ally +4 temp DEF & +4 HP)
            elif k == "mon_f_471_astral_breath" and _once_turn(u, "471_astral", eng.turn):
                b_cnt = sum(1 for eu in _living(eng, opp_side) if eu.burn_turns > 0)
                if b_cnt >= 2:
                    others = [au for au in _living(eng, side) if au is not u]
                    wk = _weakest(others)
                    if wk is not None:
                        _apply_temp_def(wk, int(pa.get("v1", 4)))
                    eng._heal_commander_with_hooks(side, int(pa.get("hp", 4)))

            # #562 P1: Solar Constellation Decree (>=2 Burning -> Frozen Lane leftmost empty + 4 dmg to up to 3 strongest Burning)
            elif k == "mon_f_562_constellation_decree" and _once_turn(u, "562_decree", eng.turn):
                burning = _sort_strongest([eu for eu in _living(eng, opp_side) if eu.burn_turns > 0])
                if len(burning) >= 2:
                    for sl in range(BOARD_SLOTS):
                        if opp.board[sl] is None and opp.lane_locked_turns[sl] <= 0:
                            opp.lane_locked_turns[sl] = max(opp.lane_locked_turns[sl], 1)
                            break
                    eng._dmg_cause = "passive"
                    for tgt in burning[: int(pa.get("cap", 3))]:
                        if not eng.done and tgt.deff > 0:
                            eng._damage_unit(opp_side, tgt, int(pa.get("v1", 4)), source_side=side, killer_unit=u, is_aoe=True)

            # #613 P2: Lunar Mist Recovery (EoT 1/Turn: >=1 unspent Mana -> restore +3 DEF + first-hit DR 2 next opp turn)
            elif k == "mon_w_613_lunar_mist" and _once_turn(u, "613_mist", eng.turn):
                if (p.mana + p.temp_mana) >= 1:
                    if u.anti_heal_turns <= 0:
                        u.heal_def(int(pa.get("v1", 3)))
                    u._mon_613_first_dr = int(pa.get("dr", 2))

            # #618 P1: Storm-Gargoyle Ascent (EoT 1/Turn: >=4 actual Mana spent -> +2 perm ATK, cap +8 total)
            elif k == "mon_w_618_storm_ascent" and _once_turn(u, "618_ascent", eng.turn):
                if p.mana_spent_this_turn >= int(pa.get("mana", 4)):
                    cap = int(pa.get("cap", 8))
                    used = getattr(u, "_mon_total_buff", 0)
                    add = min(int(pa.get("v1", 2)), cap - used)
                    if add > 0:
                        u.atk += add
                        u.perm_atk_buff += add
                        u._mon_total_buff = used + add

            # #682 P2: Revitalizing Pollen (EoT 1/Turn: restore +3 DEF weakest injured other ally -> if >0, +2 temp ATK)
            elif k == "mon_n_682_revital_pollen" and _once_turn(u, "682_pollen", eng.turn):
                wounded = [au for au in _living(eng, side) if au is not u and au.deff < au.max_def and au.anti_heal_turns <= 0]
                wk = _weakest(wounded)
                if wk is not None:
                    h_amt = _restore_def(eng, side, wk, int(pa.get("v1", 3)))
                    if h_amt > 0:
                        wk.temp_atk_buff += int(pa.get("v2", 2))

            # #730 P2: Living Bark Regen (EoT 1/Turn: +3 DEF per other living ally incl tokens, cap +9)
            elif k == "mon_n_730_bark_regen" and _once_turn(u, "730_bark", eng.turn):
                other_cnt = sum(1 for au in _living(eng, side) if au is not u)
                amt = min(int(pa.get("cap", 9)), other_cnt * int(pa.get("v1", 3)))
                if amt > 0:
                    _restore_def(eng, side, u, amt)

            # #746 P2: Verdant Dragon Growth (EoT 1/Turn: >=4 living allies -> +2/+2 perm, cap +8/+8 total)
            elif k == "mon_n_746_verdant_growth" and _once_turn(u, "746_growth", eng.turn):
                if len(_living(eng, side)) >= 4:
                    cap = int(pa.get("cap", 8))
                    used = getattr(u, "_mon_total_buff", 0)
                    add = min(int(pa.get("v1", 2)), cap - used)
                    if add > 0:
                        u.atk += add; u.perm_atk_buff += add
                        u.max_def += add; u.deff += add; u.perm_def_buff += add
                        u._mon_total_buff = used + add

            # #726 P1: Colony Spore-Swarm (EoT while not Cocooned, 1/Turn: if empty lane & another Nature ally -> spawn Sprout)
            elif k == "mon_n_726_colony_swarm" and _once_turn(u, "726_swarm", eng.turn):
                if any(au is not u and au.element == 2 for au in _living(eng, side)):
                    _spawn_nature_token(eng, side, "Nature Sprout", 4, 8)

            # #767 P2: Overgrowth Snare (EoT 1/Turn: >=4 living allies -> Root 1T top 2 enemies + 4 face)
            elif k == "mon_n_767_overgrowth_snare" and _once_turn(u, "767_snare", eng.turn):
                if len(_living(eng, side)) >= 4:
                    top2 = _sort_strongest(_living(eng, opp_side))[:2]
                    for tgt in top2:
                        if not tgt.status_immune:
                            eng._apply_status(opp_side, tgt, "root", int(pa.get("dur", 1)), source_side=side)
                    eng._damage_commander(opp_side, int(pa.get("face", 4)), source_side=side)

            # === EARTH END OF TURN ===
            # #1019 P1: Runesmith's Tempering (+3 perm DEF weakest other Earth/any ally cap +9; if granted & DEF>=22 -> +2 temp ATK)
            elif k == "mon_e_1019_runesmith_temper" and _once_turn(u, "1019_temper", eng.turn):
                cap = int(pa.get("cap", 9))
                used = getattr(u, "_mon_total_buff", 0)
                add = min(int(pa.get("v1", 3)), cap - used)
                if add > 0:
                    others = [au for au in _living(eng, side) if au is not u]
                    e_others = [au for au in others if au.element == 5]
                    tgt = _weakest(e_others) if e_others else _weakest(others)
                    if tgt is not None:
                        tgt.max_def += add; tgt.deff += add; tgt.perm_def_buff += add
                        u._mon_total_buff = used + add
                        if tgt.deff >= 22:
                            tgt.temp_atk_buff += int(pa.get("atk", 2))

            # #1033 P1: Tremor-Plate Echo (adj allies that survived combat hit during opp last turn -> +4 DEF restore & +2 perm ATK cap +6 total left-to-right)
            elif k == "mon_e_1033_tremor_echo" and _once_turn(u, "1033_echo", eng.turn):
                cap = int(pa.get("cap", 6))
                for au in sorted(_adj_units(eng, side, u.slot), key=lambda x: x.slot):
                    if getattr(au, "_mon_survived_opp_turn", False):
                        _restore_def(eng, side, au, int(pa.get("v1", 4)))
                        used = getattr(u, "_mon_total_buff", 0)
                        add = min(int(pa.get("atk", 2)), cap - used)
                        if add > 0:
                            au.atk += add; au.perm_atk_buff += add
                            u._mon_total_buff = used + add

            # #1040 P2: Bastion Surge (EoT 1/Turn: >=2 OTHER Earth allies with DEF >= 22 -> strongest non-Barrier Earth ally incl self +3 perm ATK cap +9 + 4 face)
            elif k == "mon_e_1040_bastion_surge" and _once_turn(u, "1040_surge", eng.turn):
                other_e22 = [au for au in _living(eng, side) if au is not u and au.element == 5 and au.deff >= 22]
                if len(other_e22) >= 2:
                    cap = int(pa.get("cap", 9))
                    used = getattr(u, "_mon_total_buff", 0)
                    add = min(int(pa.get("v1", 3)), cap - used)
                    if add > 0:
                        e_all = [au for au in _living(eng, side) if au.element == 5 and not au.is_barrier]
                        st = _strongest(e_all)
                        if st is not None:
                            st.atk += add; st.perm_atk_buff += add
                            u._mon_total_buff = used + add
                    eng._damage_commander(opp_side, int(pa.get("face", 4)), source_side=side)

            # #1050 P1: World-Burrower Titan (EoT 1/Turn: attempt +6 DEF restore; then if DEF >= 35 -> 6 face + 4 to strongest enemy)
            elif k == "mon_e_1050_world_burrower" and _once_turn(u, "1050_titan", eng.turn):
                _restore_def(eng, side, u, int(pa.get("self_def", 6)))
                if u.deff >= 35 and not eng.done:
                    eng._damage_commander(opp_side, int(pa.get("face", 6)), source_side=side)
                    st = _strongest(_living(eng, opp_side))
                    if st is not None and not eng.done:
                        eng._dmg_cause = "passive"
                        eng._damage_unit(opp_side, st, int(pa.get("v1", 4)), source_side=side, killer_unit=u)

    # Clear _mon_survived_opp_turn and _mon_1058_temp_def flags for side at end of side's turn
    for u in _living_incl_cocoon(eng, side):
        u._mon_survived_opp_turn = False
        u._mon_1058_temp_def = 0

    # === ICE ELEMENT-PATH TURN-END ===
    for u in list(_living(eng, side)):
        if u.is_silenced() or eng.done:
            continue
        for pa in u.passives:
            k = str(pa.get("kind", ""))

            # #884 P1: Borealis Ward (if any enemy Frozen/Disarmed/Asleep -> weakest other ally +4 temp DEF & +3 HP)
            if k == "mon_i_884_borealis_ward":
                if any(_is_ice_trigger_impaired(eu) for eu in _living(eng, opp_side)):
                    if _once_turn(u, "884_ward", eng.turn):
                        wk = _weakest([au for au in _living(eng, side) if au is not u])
                        if wk is not None:
                            _apply_temp_def(wk, int(pa.get("v1", 4)))
                        eng._heal_commander_with_hooks(side, int(pa.get("hp", 3)))

            # #949 P2: Cold-Hearted Harvest (if >=2 enemies Impaired or ATK < Base -> +2 perm ATK cap +8 + 4 face)
            elif k == "mon_i_949_cold_hearted_harvest":
                cnt = sum(1 for eu in _living(eng, opp_side) if _is_impaired(eu) or _is_weakened(eu))
                if cnt >= 2 and _once_turn(u, "949_harvest", eng.turn):
                    used = getattr(u, "_mon_total_buff", 0)
                    cap = int(pa.get("cap", 8))
                    add = min(int(pa.get("v1", 2)), max(0, cap - used))
                    if add > 0:
                        u.atk += add
                        u.perm_atk_buff += add
                        u._mon_total_buff = used + add
                    eng._damage_commander(opp_side, int(pa.get("face", 4)), source_side=side)

            # #951 P2: Phylactery of Winter (per Impaired enemy max 3 -> 3 face dmg max 9 + 2 missing DEF self max 6)
            elif k == "mon_i_951_phylactery_of_winter":
                cnt = min(int(pa.get("cap", 3)), sum(1 for eu in _living(eng, opp_side) if _is_impaired(eu)))
                if cnt > 0 and _once_turn(u, "951_phyl", eng.turn):
                    eng._damage_commander(opp_side, cnt * int(pa.get("v1", 3)), source_side=side)
                    _restore_def(eng, side, u, cnt * int(pa.get("v2", 2)))

            # === ELECTRIC ELEMENT-PATH TURN-END ===
            # #782 P2: Static Troll Hide (if >=1 manual skill this turn -> restore +3 missing DEF self)
            elif k == "mon_el_782_static_troll_hide":
                if getattr(eng.players[side], "_mon_manual_skills_turn", 0) >= 1 and _once_turn(u, "782_hide", eng.turn):
                    _restore_def(eng, side, u, int(pa.get("v1", 3)))

            # #839 P1: Phalanx Surge-Vanguard (if >=2 manual skills this turn -> top 2 other Electric/any +2/+2 perm cap +6/ally + 4 HP)
            elif k == "mon_el_839_phalanx_surge_vanguard":
                if getattr(eng.players[side], "_mon_manual_skills_turn", 0) >= 2 and _once_turn(u, "839_phalanx", eng.turn):
                    others = [au for au in _living(eng, side) if au is not u]
                    el_o = _sort_strongest([au for au in others if au.element == 3])
                    picks = el_o[:2] if len(el_o) >= 2 else (el_o + [x for x in _sort_strongest(others) if x not in el_o])[:2]
                    cap = int(pa.get("cap", 6))
                    inc = int(pa.get("v1", 2))
                    for tgt in picks:
                        used = getattr(tgt, "_mon_839_buffed", 0)
                        add = min(inc, max(0, cap - used))
                        if add > 0:
                            tgt.atk += add; tgt.perm_atk_buff += add
                            tgt.max_def += add; tgt.deff += add; tgt.perm_def_buff += add
                            tgt._mon_839_buffed = used + add
                    eng._heal_commander_with_hooks(side, int(pa.get("hp", 4)))

            # === DARK ELEMENT-PATH TURN-END ===
            # #1083 P1: Moon-Shaman's Hex-Totem (if any Dark-Cursed enemy -> +3 missing DEF self & +2 HP)
            elif k == "mon_d_1083_moon_shaman_totem":
                if any(_has_dark_curse(eu) for eu in _living(eng, opp_side)) and _once_turn(u, "1083_totem", eng.turn):
                    _restore_def(eng, side, u, int(pa.get("v1", 3)))
                    eng._heal_commander_with_hooks(side, int(pa.get("hp", 2)))

            # #1127 P1: Ocular Curse-Siphon (per Dark-Cursed enemy max 3 -> 2 face max 6 + 1 HP max 3)
            elif k == "mon_d_1127_ocular_curse_siphon":
                cnt = min(int(pa.get("cap", 3)), sum(1 for eu in _living(eng, opp_side) if _has_dark_curse(eu)))
                if cnt > 0 and _once_turn(u, "1127_siphon", eng.turn):
                    eng._damage_commander(opp_side, cnt * int(pa.get("v1", 2)), source_side=side)
                    eng._heal_commander_with_hooks(side, cnt * int(pa.get("hp", 1)))

            # #1149 P2: Shadow-Hex Echo (if >=2 Dark-Cursed enemies -> 4 face + Deck Mill 1)
            elif k == "mon_d_1149_shadow_hex_echo":
                cnt = sum(1 for eu in _living(eng, opp_side) if _has_dark_curse(eu))
                if cnt >= 2 and _once_turn(u, "1149_echo", eng.turn):
                    eng._damage_commander(opp_side, int(pa.get("face", 4)), source_side=side)
                    _deck_mill(eng, opp_side, int(pa.get("v1", 1)))

            # #1137 P2: Blight-Horn Rally (if any enemy has >=2 distinct Dark Curses -> top 2 Dark/any allies incl self +2/+2 perm cap +6/ally + 4 face)
            elif k == "mon_d_1137_blight_horn_rally":
                if any(_dark_curse_count(eu) >= 2 for eu in _living(eng, opp_side)) and _once_turn(u, "1137_rally", eng.turn):
                    all_a = _living(eng, side)
                    dk_a = _sort_strongest([au for au in all_a if au.element == 6])
                    picks = dk_a[:2] if len(dk_a) >= 2 else (dk_a + [x for x in _sort_strongest(all_a) if x not in dk_a])[:2]
                    cap = int(pa.get("cap", 6))
                    inc = int(pa.get("v1", 2))
                    for tgt in picks:
                        used = getattr(tgt, "_mon_1137_buffed", 0)
                        add = min(inc, max(0, cap - used))
                        if add > 0:
                            tgt.atk += add; tgt.perm_atk_buff += add
                            tgt.max_def += add; tgt.deff += add; tgt.perm_def_buff += add
                            tgt._mon_1137_buffed = used + add
                    eng._damage_commander(opp_side, int(pa.get("face", 4)), source_side=side)

            # === LIGHT ELEMENT-PATH TURN-END ===
            elif k == "mon_l_1202_luminous_pack_stride":
                if _all_allies_pure(eng, side) and _once_turn(u, "1202_stride", eng.turn):
                    wk = _weakest([au for au in _living(eng, side) if au is not u])
                    if wk is not None:
                        _apply_temp_def(wk, int(pa.get("v1", 3)))
            elif k == "mon_l_1204_constellation_ascendance":
                if _is_pure_unit(u) and _hp_ge_70(eng, side) and _once_turn(u, "1204_asc", eng.turn):
                    used = getattr(u, "_mon_total_buff", 0)
                    cap = int(pa.get("cap", 6))
                    add = min(int(pa.get("v1", 2)), max(0, cap - used))
                    if add > 0:
                        u.atk += add; u.perm_atk_buff += add; u._mon_total_buff = used + add
                    eng._damage_commander(opp_side, int(pa.get("face", 3)), source_side=side)
            elif k == "mon_l_1213_pearl_shell_sanctuary":
                if _all_allies_pure(eng, side) and _once_turn(u, "1213_pearl", eng.turn):
                    _restore_def(eng, side, u, int(pa.get("v1", 4)))
                    wk = _weakest([au for au in _living(eng, side) if au is not u])
                    if wk is not None:
                        _apply_temp_def(wk, int(pa.get("v2", 3)))
            elif k == "mon_l_1232_dazzled_prey":
                if _once_turn(u, "1232_prey", eng.turn):
                    blinded = _sort_strongest([eu for eu in _living(eng, opp_side) if eu.blind_turns > 0])[: int(pa.get("cap", 3))]
                    hit_any = False
                    for eu in blinded:
                        if eu.deff > 0 and not eng.done:
                            eng._damage_unit(opp_side, eu, int(pa.get("v1", 3)), source_side=side, killer_unit=u, is_aoe=True)
                            hit_any = True
                    if hit_any and not eng.done:
                        eng._heal_commander_with_hooks(side, int(pa.get("hp", 2)))

            # === AIR ELEMENT-PATH TURN-END ===
            elif k == "mon_a_1324_tentacle_cyclone":
                if getattr(eng, "env_id", -1) == 8 and _once_turn(u, "1324_cyc", eng.turn):
                    valid = [eu for eu in _living(eng, opp_side) if eu.rooted <= 0]
                    st = _strongest(valid)
                    if st is not None:
                        moved = _push_adj_left_first(eng, opp_side, st)
                        if st.deff > 0 and not eng.done:
                            eng._damage_unit(opp_side, st, int(pa.get("v1", 3)) if moved else int(pa.get("v2", 5)), source_side=side, killer_unit=u)
            elif k == "mon_a_1313_open_lane_warden":
                if getattr(eng.players[side], "_mon_relocates_turn", 0) >= 2 and _once_turn(u, "1313_ward", eng.turn):
                    all_a = _living(eng, side)
                    air_a = _sort_strongest([au for au in all_a if au.element == 8])
                    picks = air_a[:2] if len(air_a) >= 2 else (air_a + [x for x in _sort_strongest(all_a) if x not in air_a])[:2]
                    cap = int(pa.get("cap", 6))
                    inc = int(pa.get("v1", 2))
                    for tgt in picks:
                        used = getattr(tgt, "_mon_1313_buffed", 0)
                        add = min(inc, max(0, cap - used))
                        if add > 0:
                            tgt.atk += add; tgt.perm_atk_buff += add
                            tgt.max_def += add; tgt.deff += add; tgt.perm_def_buff += add
                            tgt._mon_1313_buffed = used + add
                    eng._damage_commander(opp_side, int(pa.get("face", 4)), source_side=side)
            elif k == "mon_a_1296_echo_open_voids":
                if _once_turn(u, "1296_voids", eng.turn):
                    empty_c = min(int(pa.get("cap", 4)), _empty_lane_count(eng, opp_side))
                    if empty_c > 0:
                        eng._damage_commander(opp_side, empty_c * int(pa.get("v1", 3)), source_side=side)
                    if _opp_lane_empty(eng, opp_side, u.slot):
                        used = getattr(u, "_mon_total_buff", 0)
                        cap_a = int(pa.get("atk", 6))
                        add = min(int(pa.get("v2", 2)), max(0, cap_a - used))
                        if add > 0:
                            u.atk += add; u.perm_atk_buff += add; u._mon_total_buff = used + add

            # === SAND ELEMENT-PATH TURN-END ===
            elif k == "mon_s_1433_wound_cackle":
                if _once_turn(u, "1433_cackle", eng.turn):
                    if sum(1 for eu in _living(eng, opp_side) if _is_wounded(eu)) >= 2:
                        eng._damage_commander(opp_side, int(pa.get("face", 3)), source_side=side)
            elif k == "mon_s_1392_star_desiccation":
                if getattr(eng, "env_id", -1) == 9 and _once_turn(u, "1392_desic", eng.turn):
                    cands = _sort_strongest([eu for eu in _living(eng, opp_side) if _is_wounded(eu)])[:2]
                    hit_any = False
                    for eu in cands:
                        if eu.deff > 0 and not eng.done:
                            dlt = eng._damage_unit(opp_side, eu, int(pa.get("v1", 3)), source_side=side, killer_unit=u, is_aoe=True)
                            if dlt > 0:
                                hit_any = True
                    if hit_any and not eng.done:
                        eng._damage_commander(opp_side, int(pa.get("face", 3)), source_side=side)
            elif k == "mon_s_1427_swarm_wound_feast":
                if _once_turn(u, "1427_feast", eng.turn):
                    if sum(1 for eu in _living(eng, opp_side) if _is_wounded(eu)) >= 2:
                        others = [au for au in _living(eng, side) if au is not u]
                        sand_o = _sort_strongest([au for au in others if au.element == 9])
                        picks = sand_o[:2] if len(sand_o) >= 2 else (sand_o + [x for x in _sort_strongest(others) if x not in sand_o])[:2]
                        cap = int(pa.get("cap", 6))
                        inc = int(pa.get("v1", 2))
                        for tgt in picks:
                            used = getattr(tgt, "_mon_1427_buffed", 0)
                            add = min(inc, max(0, cap - used))
                            if add > 0:
                                tgt.atk += add; tgt.perm_atk_buff += add
                                tgt.max_def += add; tgt.deff += add; tgt.perm_def_buff += add
                                tgt._mon_1427_buffed = used + add
                        eng._heal_commander_with_hooks(side, int(pa.get("hp", 3)))
            elif k == "mon_s_1439_eternal_sand_swallow":
                if _once_turn(u, "1439_swallow", eng.turn):
                    st = _strongest([eu for eu in _living(eng, opp_side) if not eu.status_immune and not mon_has_adj_status_immune(eng, opp_side, eu)])
                    if st is not None:
                        eng._apply_status(opp_side, st, "root", int(pa.get("dur", 1)), source_side=side)
                    snaps = _sort_strongest([eu for eu in _living(eng, opp_side) if _is_wounded(eu) or eu.bleed_turns > 0 or eu.blind_turns > 0 or eu.rooted > 0])[:int(pa.get("cap", 4))]
                    cnt = len(snaps)
                    for eu in snaps:
                        if eu.deff > 0 and not eng.done:
                            eng._damage_unit(opp_side, eu, int(pa.get("v1", 5)), source_side=side, killer_unit=u, is_aoe=True)
                    if cnt > 0 and not eng.done:
                        eng._damage_commander(opp_side, cnt * int(pa.get("face", 3)), source_side=side)
    from . import tribe_mechanics as _tr
    _tr.tr_on_turn_end_pre_burn(eng, side)


# =====================================================================
# 3. BURN TICK HOOKS (#484 Oracle +2 non-stacking, #548 Phantom Ember)
# =====================================================================
def mon_get_burn_tick_bonus(eng: Any, burner_side: int) -> int:
    """#484 High Oracle of the Pyre: +2 to enemy Burn ticks while alive AND Fire Arena active (non-stacking)."""
    if eng.env_id != 0 or eng.env_level <= 0:
        return 0
    for u in _living(eng, burner_side):
        if u.is_silenced():
            continue
        for pa in u.passives:
            if pa.get("kind") == "mon_f_484_high_oracle":
                return int(pa.get("v1", 2))
    return 0


def mon_get_poison_tick_bonus(eng: Any, poisoner_side: int) -> int:
    """#759 Blight-Lich Domain Warden: +2 to periodic enemy Poison ticks while alive AND Nature Arena active (non-stacking)."""
    if eng.env_id != 2 or eng.env_level <= 0:
        return 0
    for u in _living(eng, poisoner_side):
        if u.is_silenced():
            continue
        for pa in u.passives:
            if pa.get("kind") == "mon_n_759_blight_lich":
                return int(pa.get("v2", 2))
    return 0


def mon_on_actual_heal(eng: Any, side: int, healed: int, healed_unit: Optional[MonsterUnit] = None) -> None:
    """Unified On Actual Heal (>0): fires for both HP heal and DEF restore (#716 Pack-Frenzy, #753 Verdant Prism)."""
    if eng.done or healed <= 0:
        return
    for u in list(_living(eng, side)):
        if eng.done or u.deff <= 0 or u.is_silenced():
            continue
        for pa in u.passives:
            k = str(pa.get("kind", ""))
            # #716 P1: Overgrowth Pack-Frenzy (+2 perm ATK, cap +8 total, 1/Turn)
            if k == "mon_n_716_pack_frenzy" and _once_turn(u, "716_heal", eng.turn):
                cap = int(pa.get("cap", 8))
                used = getattr(u, "_mon_total_buff", 0)
                add = min(int(pa.get("v1", 2)), cap - used)
                if add > 0:
                    u.atk += add
                    u.perm_atk_buff += add
                    u._mon_total_buff = used + add
            # #753 P1: Verdant Prism Resonance (On OTHER ally actual DEF restore >0, 1/Turn: weakest other ally +2/+2 perm cap +8/+8 + 4 HP)
            elif k == "mon_n_753_verdant_prism" and healed_unit is not None and healed_unit is not u and _once_turn(u, "753_prism", eng.turn):
                cap = int(pa.get("cap", 8))
                used = getattr(u, "_mon_total_buff", 0)
                add = min(int(pa.get("v1", 2)), cap - used)
                if add > 0:
                    wk = _weakest([au for au in _living(eng, side) if au is not u])
                    if wk is not None:
                        wk.atk += add; wk.perm_atk_buff += add
                        wk.max_def += add; wk.deff += add; wk.perm_def_buff += add
                        u._mon_total_buff = used + add
                eng._heal_commander_with_hooks(side, int(pa.get("hp", 4)))


def mon_on_burn_tick(eng: Any, burner_side: int) -> None:
    """#548 Phantom Ember Link: 1/Turn when Burn ticks on an enemy, restore +3 DEF to most wounded Fire ally."""
    for u in list(_living(eng, burner_side)):
        if u.is_silenced():
            continue
        for pa in u.passives:
            if pa.get("kind") == "mon_f_548_phantom_ember" and _once_turn(u, "548_ember", eng.turn):
                fire_allies = [au for au in _living(eng, burner_side) if au.element == 0 and au.deff < au.max_def and au.anti_heal_turns <= 0]
                tgt = min(fire_allies, key=lambda x: (x.deff - x.max_def, x.slot)) if fire_allies else (u if u.deff < u.max_def and u.anti_heal_turns <= 0 else None)
                if tgt is not None:
                    tgt.heal_def(int(pa.get("v1", 3)))


# =====================================================================
# 4. COMBAT ATTACK / DAMAGE REDUCTION / CAP / RETALIATE / OVERKILL HOOKS
# =====================================================================
def mon_attack_bonus_dmg(eng: Any, side: int, attacker: MonsterUnit, defender: MonsterUnit) -> int:
    if attacker is None or attacker.is_silenced():
        return 0
    bonus = 0
    opp_side = 1 - side
    for pa in attacker.passives:
        k = str(pa.get("kind", ""))
        # #498 P1: Magma Furnace Core (+2 per Burning enemy, max +8, 1/Turn)
        if k == "mon_f_498_magma_core" and _once_turn(attacker, "498_core", eng.turn):
            b_cnt = sum(1 for eu in _living(eng, opp_side) if eu.burn_turns > 0)
            bonus += min(int(pa.get("cap", 8)), b_cnt * int(pa.get("v1", 2)))
        # #541 P1: Spectral Rider first strike from Stealth (+6 + Burn 6x2, 1/Match)
        elif k == "mon_f_541_spectral_rider" and getattr(attacker, "_mon_stealth_ambush_ready", False) and attacker.stealth:
            if _once_match(attacker, "541_ambush"):
                attacker._mon_stealth_ambush_ready = False
                bonus += int(pa.get("v1", 6))
                attacker._mon_541_apply_burn = (int(pa.get("burn", 6)), int(pa.get("dur", 2)))
        # #568 P1: Pit Lord's Overkill Inferno (+6 combat damage vs Burning before computing overflow)
        elif k == "mon_f_568_pit_overkill" and defender is not None and defender.burn_turns > 0:
            bonus += int(pa.get("v1", 6))
        # #625 P1: Hand-Tide Predator (check hand sizes at strike start -> +3 temp ATK)
        elif k == "mon_w_625_hand_predator" and _once_turn(attacker, "625_hand", eng.turn):
            if len(eng.players[side].hand) > len(eng.players[opp_side].hand):
                bonus += int(pa.get("v1", 3))
        # #660 P1: Open-Tide Charger (+5 ATK when opposite lane is empty at attack start)
        elif k == "mon_w_660_open_charger":
            if 0 <= attacker.slot < BOARD_SLOTS and eng.players[opp_side].board[attacker.slot] is None:
                bonus += int(pa.get("v1", 5))
        # === NATURE COMBAT BONUS ===
        # #672 P1: Feral Contagion Bite (+3 ATK vs already Poisoned/Contagion, 1/Turn)
        elif k == "mon_n_672_feral_contagion" and defender is not None and (defender.poison > 0 or defender.contagion_turns > 0):
            if _once_turn(attacker, "672_bite", eng.turn):
                bonus += int(pa.get("v1", 3))
        # #716 P1: Overgrowth Pack-Frenzy (+3 dmg when attacking at full DEF)
        elif k == "mon_n_716_pack_frenzy" and attacker.deff >= attacker.max_def:
            bonus += int(pa.get("v2", 3))
        # #720 P2: Venom-Talon Exploit (+4 dmg vs Poisoned/Rooted, 1/Turn)
        elif k == "mon_n_720_venom_talon" and defender is not None and (defender.poison > 0 or defender.rooted > 0):
            if _once_turn(attacker, "720_talon", eng.turn):
                bonus += int(pa.get("v1", 4))
        # #688 P1: Blight-Steed Stalker (+6 dmg first Stealth strike vs Poisoned/Contagion, 1/Match)
        elif k == "mon_n_688_blight_stalker" and getattr(attacker, "_mon_stealth_ambush_ready", False) and attacker.stealth:
            if defender is not None and (defender.poison > 0 or defender.contagion_turns > 0) and _once_match(attacker, "688_ambush"):
                attacker._mon_stealth_ambush_ready = False
                bonus += int(pa.get("v1", 6))
        # #762 P1: Plague-Wyrm Fangs (+5 dmg vs already Poisoned, 1/Turn)
        elif k == "mon_n_762_plague_fangs" and defender is not None and defender.poison > 0:
            if _once_turn(attacker, "762_fang", eng.turn):
                bonus += int(pa.get("v1", 5))
        # === EARTH COMBAT BONUS ===
        # #973 P1: Faultline Hound (+4 dmg if target Weakened OR opp has Frozen Lane, 1/Turn)
        elif k == "mon_e_973_faultline_hound" and defender is not None:
            if (_is_weakened(defender) or _has_frozen_lane(eng, opp_side)) and _once_turn(attacker, "973_hound", eng.turn):
                bonus += int(pa.get("v1", 4))
        # #976 P1: Fault-Rift Breaker (+4 dmg if own DEF > target DEF before hit, 1/Turn)
        elif k == "mon_e_976_fault_breaker" and defender is not None and attacker.deff > defender.deff:
            if _once_turn(attacker, "976_def", eng.turn):
                bonus += int(pa.get("v1", 4))
        # #971 P1: Chasm-Whisperer (+5 dmg first strike from Stealth, 1/Match)
        elif k == "mon_e_971_chasm_whisper" and getattr(attacker, "_mon_stealth_ambush_ready", False) and attacker.stealth:
            if _once_match(attacker, "971_ambush"):
                attacker._mon_stealth_ambush_ready = False
                bonus += int(pa.get("v1", 5))
                if defender is not None and not defender.status_immune:
                    eng._apply_status(opp_side, defender, "weaken", int(pa.get("v2", 4)), source_side=side)
        # #1052 P1: Empress of the Monolith (+3 ATK while DEF >= 20, included in Cleave)
        elif k == "mon_e_1052_monolith_empress" and attacker.deff >= 20:
            bonus += int(pa.get("v1", 3))
        # #1051 P1: Tectonic Rift-Step (+5 dmg if opp Frozen Lane OR target Weakened, 1/Turn)
        elif k == "mon_e_1051_rift_step" and defender is not None:
            if (_has_frozen_lane(eng, opp_side) or _is_weakened(defender)) and _once_turn(attacker, "1051_step", eng.turn):
                bonus += int(pa.get("v1", 5))

        # === ICE ELEMENT-PATH ATTACK BONUS ===
        # #872 P1: Shatter-Spear (+5 vs Frozen or Disarmed before hit, 1/T)
        elif k == "mon_i_872_shatter_spear" and defender is not None:
            if (defender.frozen > 0 or defender.disarm_turns > 0) and _once_turn(attacker, "872_spear", eng.turn):
                bonus += int(pa.get("v1", 5))

        # #874 P1: Frostbite Skewer (+3 if already Weakened/ATK < Base before hit, 1/T)
        elif k == "mon_i_874_frostbite_skewer" and defender is not None:
            if _is_weakened(defender) and _once_turn(attacker, "874_bonus", eng.turn):
                bonus += int(pa.get("v2", 3))

        # #888 P1: Cryo-Stinger (+2 if ATK < Base before hit, 1/T)
        elif k == "mon_i_888_cryo_stinger" and defender is not None:
            if defender.atk < defender.base_atk and _once_turn(attacker, "888_bonus", eng.turn):
                bonus += int(pa.get("v1", 2))

        # #937 P1: Frost-Carapace Ambush (first Stealth strike 1/Match -> +6 vs Impaired or Weakened)
        elif k == "mon_i_937_frost_carapace_ambush" and defender is not None:
            if attacker.stealth and getattr(attacker, "_mon_stealth_ambush_ready", False):
                if (_is_impaired(defender) or _is_weakened(defender)) and _once_match(attacker, "937_ambush"):
                    bonus += int(pa.get("v1", 6))
                attacker._mon_stealth_ambush_ready = False

        # #952 P2: Glacier Avalanche Charge (+6 vs Frozen/Disarmed/Asleep/ATK<Base, 1/T)
        elif k == "mon_i_952_avalanche_charge" and defender is not None:
            if (_is_ice_trigger_impaired(defender) or defender.atk < defender.base_atk) and _once_turn(attacker, "952_avalanche", eng.turn):
                bonus += int(pa.get("v1", 6))
                _strip_one_positive_buff(defender)

        # #959 P2: Permafrost Apex (first attack 1/T: if Impaired before hit -> +5 bonus dmg + restore 4 DEF)
        elif k == "mon_i_959_permafrost_apex" and defender is not None:
            if _is_impaired(defender) and _once_turn(attacker, "959_apex", eng.turn):
                bonus += int(pa.get("v1", 5))
                _restore_def(eng, side, attacker, int(pa.get("v2", 4)))

        # === ELECTRIC ELEMENT-PATH ATTACK BONUS ===
        elif k == "mon_el_782_thunder_club_surge" and defender is not None:
            if getattr(eng.players[side], "_mon_manual_skills_turn", 0) >= 1 and _once_turn(attacker, "782_surge", eng.turn):
                bonus += int(pa.get("v1", 4))
        elif k == "mon_el_799_storm_raider_rush" and defender is not None:
            if _is_silenced_or_locked(defender) and _once_turn(attacker, "799_rush", eng.turn):
                bonus += int(pa.get("v1", 3))
        elif k == "mon_el_781_thunder_hoof_momentum" and defender is not None:
            if attacker.skills_used_this_turn >= 1 and _once_turn(attacker, "781_hoof", eng.turn):
                bonus += int(pa.get("v1", 4))
                _apply_temp_def(attacker, int(pa.get("v2", 3)))

        # === DARK ELEMENT-PATH ATTACK BONUS ===
        elif k == "mon_d_1107_curse_feeder_fang" and defender is not None:
            if _has_dark_curse(defender) and _once_turn(attacker, "1107_fang", eng.turn):
                bonus += int(pa.get("v1", 3))
                eng._heal_commander_with_hooks(side, int(pa.get("hp", 3)))
        elif k == "mon_d_1074_fallen_lance_leech" and defender is not None:
            if _has_dark_curse(defender) and _once_turn(attacker, "1074_lance", eng.turn):
                bonus += int(pa.get("v1", 4))
                _restore_def(eng, side, attacker, int(pa.get("v2", 4)))
        elif k == "mon_d_1145_void_star_momentum" and defender is not None:
            if getattr(eng, "env_id", -1) == 6 and _has_dark_curse(defender) and _once_turn(attacker, "1145_void", eng.turn):
                bonus += int(pa.get("v1", 4))
        elif k == "mon_d_1144_serpent_hex_amplifier" and defender is not None:
            c_cnt = min(int(pa.get("cap", 3)), _dark_curse_count(defender))
            if c_cnt > 0 and _once_turn(attacker, "1144_hex", eng.turn):
                bonus += c_cnt * int(pa.get("v1", 3))

        # === LIGHT ELEMENT-PATH ATTACK BONUS ===
        elif k == "mon_l_1171_sun_stinger_purity" and defender is not None:
            if _once_turn(attacker, "1171_stinger", eng.turn):
                if _is_pure_unit(attacker):
                    bonus += int(pa.get("v1", 3))
                if _hp_ge_70(eng, side):
                    eng._damage_commander(opp_side, int(pa.get("face", 2)), source_side=side)
        elif k == "mon_l_1203_radiant_gate_strike" and defender is not None:
            if (defender.blind_turns > 0 or defender.atk > attacker.atk) and _once_turn(attacker, "1203_gate", eng.turn):
                bonus += int(pa.get("v1", 4))
        elif k == "mon_l_1178_prism_mimic_strike" and defender is not None:
            if _once_turn(attacker, "1178_mimic", eng.turn):
                stripped = _strip_one_positive_buff(defender)
                if stripped or _hp_ge_70(eng, side):
                    bonus += int(pa.get("v1", 3))
                    _restore_def(eng, side, attacker, int(pa.get("v2", 3)))
        elif k == "mon_l_1233_purity_reaver" and defender is not None:
            if _is_pure_unit(attacker) and eng.players[side].hp > eng.players[opp_side].hp and _once_turn(attacker, "1233_reaver", eng.turn):
                bonus += int(pa.get("v1", 5))
        elif k == "mon_l_1224_radiant_stinger_judgment" and defender is not None:
            if _is_pure_unit(attacker) and (defender.blind_turns > 0 or defender.atk >= 14) and _once_turn(attacker, "1224_judge", eng.turn):
                bonus += int(pa.get("v1", 6))

        # === AIR ELEMENT-PATH ATTACK BONUS ===
        elif k == "mon_a_1293_astral_wind_gap" and defender is not None:
            if _opp_lane_empty(eng, opp_side, attacker.slot) and _once_turn(attacker, "1293_gap", eng.turn):
                bonus += int(pa.get("v1", 3))
                wk = _weakest(_living(eng, opp_side))
                if wk is not None and not eng.done:
                    eng._damage_unit(opp_side, wk, int(pa.get("v2", 2)), source_side=side, killer_unit=attacker)
        elif k == "mon_a_1288_raptor_high_dive" and defender is not None:
            if (_opp_lane_empty(eng, opp_side, attacker.slot) or _empty_lane_count(eng, side) >= 2) and _once_turn(attacker, "1288_dive", eng.turn):
                bonus += int(pa.get("v1", 4))
        elif k == "mon_a_1273_manticore_gale_pounce" and defender is not None:
            if (getattr(attacker, "_mon_relocated_turn", -1) == eng.turn or _opp_lane_empty(eng, opp_side, attacker.slot)) and _once_turn(attacker, "1273_pounce", eng.turn):
                bonus += int(pa.get("v1", 5))
        elif k == "mon_a_1314_disarray_predator" and defender is not None:
            if (getattr(attacker, "_mon_relocated_turn", -1) == eng.turn or _opp_lane_empty(eng, opp_side, attacker.slot)) and _once_turn(attacker, "1314_pred", eng.turn):
                bonus += int(pa.get("v1", 4))
                if defender.is_barrier:
                    bp = max(1, ((attacker.atk + bonus) * int(pa.get("pct", 35))) // 100)
                    eng._damage_commander(opp_side, bp, source_side=side)
        elif k == "mon_a_1354_open_channel_pounce" and defender is not None:
            if (getattr(attacker, "_mon_relocated_turn", -1) == eng.turn or _opp_lane_empty(eng, opp_side, attacker.slot)) and _once_turn(attacker, "1354_pounce", eng.turn):
                bonus += int(pa.get("v1", 6))

        # === SAND ELEMENT-PATH ATTACK BONUS ===
        elif k == "mon_s_1408_bleeding_scorpion_fang" and defender is not None:
            if defender.bleed_turns > 0 and _once_turn(attacker, "1408_fang", eng.turn):
                bonus += int(pa.get("v1", 3))
        elif k == "mon_s_1391_desert_wound_hunter" and defender is not None:
            if _is_wounded(defender) and _once_turn(attacker, "1391_hunt", eng.turn):
                bonus += int(pa.get("v1", 4))
        elif k == "mon_s_1461_dune_viper_stalker" and defender is not None:
            is_w = _is_wounded(defender)
            is_b = (defender.bleed_turns > 0)
            if (is_w or is_b) and _once_turn(attacker, "1461_viper", eng.turn):
                bonus += int(pa.get("v2", 7)) if (is_w and is_b) else int(pa.get("v1", 4))
        elif k == "mon_s_1466_sand_blood_drinker" and defender is not None:
            if defender.bleed_turns > 0 and _once_turn(attacker, "1466_drink", eng.turn):
                eng._heal_commander_with_hooks(side, int(pa.get("hp", 4)))
                _restore_def(eng, side, attacker, int(pa.get("v1", 4)))
        elif k == "mon_s_1387_scouring_storm_authority" and defender is not None:
            if (getattr(eng, "env_id", -1) == 9 or defender.bleed_turns > 0 or defender.blind_turns > 0) and _once_turn(attacker, "1387_auth", eng.turn):
                bonus += int(pa.get("v1", 5))
                _strip_one_positive_buff(defender)
        elif k == "mon_s_1388_desert_piercer_lance" and defender is not None:
            if _is_wounded(defender) and _once_turn(attacker, "1388_lance", eng.turn):
                bonus += int(pa.get("v1", 5))
        elif k == "mon_s_1437_sanguine_waste_hunger" and defender is not None:
            if (_is_wounded(defender) or defender.bleed_turns > 0) and _once_turn(attacker, "1437_hunger", eng.turn):
                bonus += int(pa.get("v1", 5))
                _restore_def(eng, side, attacker, int(pa.get("v2", 4)))
        elif k == "mon_s_1409_trilobite_piercing_horn" and defender is not None:
            if (_is_wounded(defender) or defender.rooted > 0) and _once_turn(attacker, "1409_horn", eng.turn):
                bonus += int(pa.get("v1", 6))
    from . import tribe_mechanics as _tr
    bonus += _tr.tr_attack_bonus_dmg(eng, side, attacker, defender)
    if defender is not None:
        defender._mon_pre_vuln = (defender.vulnerable_turns > 0)
        defender._mon_was_dark_cursed_death = _has_dark_curse(defender)
    return bonus


def mon_on_attack_after(
    eng: Any,
    side: int,
    attacker: MonsterUnit,
    defender: MonsterUnit,
    dmg: int,
    dealt: int,
    def_pre_def: int,
    def_was_burning: bool,
    def_was_poisoned: bool = False,
    def_was_rooted: bool = False,
    def_was_impaired: bool = False,
    def_was_weakened: bool = False,
) -> None:
    if attacker is None or eng.done:
        return
    opp_side = 1 - side

    # Break #541 ambush stealth on attack
    if getattr(attacker, "_mon_541_apply_burn", None):
        b_dmg, b_dur = attacker._mon_541_apply_burn
        attacker._mon_541_apply_burn = None
        if defender is not None and defender.deff > 0:
            _apply_burn(eng, opp_side, defender, b_dmg, b_dur, side)

    if attacker.is_silenced():
        return

    for pa in attacker.passives:
        k = str(pa.get("kind", ""))

        # #477 P1: Cinder Leech Strike
        if k == "mon_f_477_cinder_leech":
            if defender is not None and defender.deff > 0:
                _apply_burn(eng, opp_side, defender, int(pa.get("v1", 4)), int(pa.get("dur", 2)), side)
            if def_was_burning and _once_turn(attacker, "477_leech", eng.turn):
                if attacker.deff > 0 and attacker.anti_heal_turns <= 0:
                    attacker.heal_def(int(pa.get("v2", 3)))
                eng._heal_commander_with_hooks(side, int(pa.get("hp", 2)))

        # #559 P1: Blazing Timber Cleave (50% cleave + spread Burn to non-Burning adj enemies 1/Turn)
        elif k == "mon_f_559_timber_cleave" and defender is not None:
            splash = max(1, (dmg * int(pa.get("pct", 50))) // 100)
            adj = _adj_units(eng, opp_side, defender.slot)
            for au in adj:
                if not eng.done and au.deff > 0:
                    eng._dmg_cause = "passive"
                    eng._damage_unit(opp_side, au, splash, source_side=side, killer_unit=attacker, is_aoe=True)
            if def_was_burning and _once_turn(attacker, "559_spread", eng.turn):
                for au in adj:
                    if not eng.done and au.deff > 0 and au.burn_turns <= 0:
                        _apply_burn(eng, opp_side, au, int(pa.get("v1", 4)), int(pa.get("dur", 2)), side)

        # #522 P1: Chimera Flame Pressure (On Attack 1/Turn: Burn 6x2 + Weaken -4 ATK 1T)
        elif k == "mon_f_522_chimera_pressure" and defender is not None and defender.deff > 0:
            if _once_turn(attacker, "522_pressure", eng.turn):
                _apply_burn(eng, opp_side, defender, int(pa.get("v1", 6)), int(pa.get("dur", 2)), side)
                if not defender.status_immune:
                    eng._apply_status(opp_side, defender, "weaken", int(pa.get("v2", 4)), source_side=side)

        # #506 P1: Cerberus Twin Strike Burn per hit
        elif k == "mon_f_506_cerberus_twin" and defender is not None and defender.deff > 0:
            _apply_burn(eng, opp_side, defender, int(pa.get("v1", 6)), int(pa.get("dur", 2)), side)

        # #568 P1: Pit Lord's Overkill Carryover (combat only)
        elif k == "mon_f_568_pit_overkill" and defender is not None and defender.deff <= 0 and not eng.done:
            overflow = max(0, dmg - def_pre_def)
            if overflow > 0:
                eng._damage_commander(opp_side, overflow, source_side=side)

        # #529 P2: Scorch Hunter (Combat Kill of Burning enemy -> 6 direct Commander dmg, 1/Turn)
        elif k == "mon_f_529_scorch_hunter" and defender is not None and defender.deff <= 0 and def_was_burning and not eng.done:
            if _once_turn(attacker, "529_hunter", eng.turn):
                eng._damage_commander(opp_side, int(pa.get("v1", 6)), source_side=side)

        # #506 P2: Unquenchable Maw (Combat Kill -> +8 DEF + 8 Commander dmg, 1/Turn)
        elif k == "mon_f_506_unquenchable_maw" and defender is not None and defender.deff <= 0 and not eng.done:
            if _once_turn(attacker, "506_maw", eng.turn):
                if attacker.deff > 0 and attacker.anti_heal_turns <= 0:
                    attacker.heal_def(int(pa.get("v1", 8)))
                eng._damage_commander(opp_side, int(pa.get("face", 8)), source_side=side)

        # === WATER COMBAT AFTER ===
        # #593 P1: Abyssal Undertow Push (after damage, if target survives -> Push left-to-right + Weaken -2, else +3 dmg)
        elif k == "mon_w_593_undertow_push" and defender is not None and defender.deff > 0 and not eng.done:
            if _once_turn(attacker, "593_push", eng.turn):
                moved = False
                opp = eng.players[opp_side]
                if defender.rooted <= 0:
                    for nsl in (defender.slot - 1, defender.slot + 1):
                        if 0 <= nsl < BOARD_SLOTS and opp.board[nsl] is None and opp.lane_locked_turns[nsl] <= 0:
                            opp.board[defender.slot] = None
                            defender.slot = nsl
                            opp.board[nsl] = defender
                            moved = True
                            break
                if moved:
                    if not defender.status_immune:
                        eng._apply_status(opp_side, defender, "weaken", int(pa.get("v1", 2)), source_side=side)
                else:
                    eng._dmg_cause = "passive"
                    eng._damage_unit(opp_side, defender, int(pa.get("v2", 3)), source_side=side, killer_unit=attacker)

        # #625 P2: Undertow Siphon (On Combat Damage 1/Turn -> +2 DEF + 2 HP)
        elif k == "mon_w_625_undertow_siphon" and dealt > 0 and _once_turn(attacker, "625_siphon", eng.turn):
            if attacker.deff > 0 and attacker.anti_heal_turns <= 0:
                attacker.heal_def(int(pa.get("v1", 2)))
            eng._heal_commander_with_hooks(side, int(pa.get("hp", 2)))

        # #626 P1: Sea-Viper Fang (On Attack -> Poison 3)
        elif k == "mon_w_626_viper_fang" and defender is not None and defender.deff > 0:
            if not defender.status_immune:
                eng._apply_status(opp_side, defender, "poison", int(pa.get("v1", 3)), source_side=side)

        # #594 P1: Tide-Gate Spellblade (if cast spell this turn & attacked -> 4 direct Commander dmg 1/Turn)
        elif k == "mon_w_594_tide_spellblade" and getattr(attacker, "_mon_594_spell_turn", -1) == eng.turn and not eng.done:
            if _once_turn(attacker, "594_face", eng.turn):
                eng._damage_commander(opp_side, int(pa.get("face", 4)), source_side=side)

        # #589 P1: Crimson Tide Siphon (Combat Kill 1/Turn -> +6 DEF + 6 HP + Draw 1 extra)
        elif k == "mon_w_589_crimson_siphon" and defender is not None and defender.deff <= 0 and not eng.done:
            if _once_turn(attacker, "589_siphon", eng.turn):
                if attacker.deff > 0 and attacker.anti_heal_turns <= 0:
                    attacker.heal_def(int(pa.get("v1", 6)))
                eng._heal_commander_with_hooks(side, int(pa.get("hp", 6)))
                eng._draw_card(side, check_deckout=False)

        # === NATURE COMBAT AFTER ===
        # #672 P1: Feral Contagion Bite (apply Contagion 2x3)
        elif k == "mon_n_672_feral_contagion" and defender is not None and defender.deff > 0:
            _apply_contagion(eng, opp_side, defender, int(pa.get("dur", 3)), side)

        # #675 P1: Grave-Spore Ambush (apply Poison 3; kill of PRE-POISONED enemy 1/Turn -> +4 DEF + 4 face)
        elif k == "mon_n_675_grave_spore" and defender is not None:
            if defender.deff > 0:
                _apply_poison(eng, opp_side, defender, int(pa.get("v1", 3)), side)
            elif def_was_poisoned and not eng.done and _once_turn(attacker, "675_kill", eng.turn):
                _restore_def(eng, side, attacker, int(pa.get("v2", 4)))
                eng._damage_commander(opp_side, int(pa.get("face", 4)), source_side=side)

        # #715 P1: Bramble-Chain Overgrowth (Cleave 40%; attacking Rooted enemy 1/Turn -> +2 perm ATK cap +6 & +4 DEF restore)
        elif k == "mon_n_715_bramble_chain" and defender is not None:
            splash = max(1, (dmg * int(pa.get("pct", 40))) // 100)
            for au in _adj_units(eng, opp_side, defender.slot):
                if not eng.done and au.deff > 0:
                    eng._dmg_cause = "passive"
                    eng._damage_unit(opp_side, au, splash, source_side=side, killer_unit=attacker, is_aoe=True)
            if def_was_rooted and _once_turn(attacker, "715_root", eng.turn):
                cap = int(pa.get("cap", 6))
                used = getattr(attacker, "_mon_total_buff", 0)
                add = min(int(pa.get("v1", 2)), cap - used)
                if add > 0:
                    attacker.atk += add; attacker.perm_atk_buff += add
                    attacker._mon_total_buff = used + add
                _restore_def(eng, side, attacker, int(pa.get("v2", 4)))

        # #746 P1: Emerald Venom Breath (Poison 3; if PRE-POISONED 1/Turn -> 5 dmg to adj)
        elif k == "mon_n_746_emerald_venom" and defender is not None:
            if defender.deff > 0:
                _apply_poison(eng, opp_side, defender, int(pa.get("v1", 3)), side)
            if def_was_poisoned and _once_turn(attacker, "746_splash", eng.turn):
                for au in _adj_units(eng, opp_side, defender.slot):
                    if not eng.done and au.deff > 0:
                        eng._dmg_cause = "passive"
                        eng._damage_unit(opp_side, au, int(pa.get("splash", 5)), source_side=side, killer_unit=attacker, is_aoe=True)

        # #748 P2: Trample the Entangled (On Attack 1/Turn -> Weaken -3; if Rooted -> restore +5 DEF)
        elif k == "mon_n_748_trample_entangled" and defender is not None and _once_turn(attacker, "748_trample", eng.turn):
            if defender.deff > 0 and not defender.status_immune:
                eng._apply_status(opp_side, defender, "weaken", int(pa.get("v1", 3)), source_side=side)
            if def_was_rooted:
                _restore_def(eng, side, attacker, int(pa.get("v2", 5)))

        # #762 P1: Plague-Wyrm Fangs (apply Poison 3 + Contagion 2x3)
        elif k == "mon_n_762_plague_fangs" and defender is not None and defender.deff > 0:
            _apply_poison(eng, opp_side, defender, 3, side)
            _apply_contagion(eng, opp_side, defender, int(pa.get("dur", 3)), side)

        # === EARTH COMBAT AFTER ===
        # #973 P1: Faultline Hound (Combat Kill 1/Turn -> 3 direct Commander dmg)
        elif k == "mon_e_973_faultline_hound" and defender is not None and defender.deff <= 0 and not eng.done:
            if _once_turn(attacker, "973_kill", eng.turn):
                eng._damage_commander(opp_side, int(pa.get("face", 3)), source_side=side)

        # #974 P1: Stone-Edge Parry (On Attack 1/Turn -> Weaken -3)
        elif k == "mon_e_974_stone_parry" and defender is not None and defender.deff > 0:
            if _once_turn(attacker, "974_parry", eng.turn) and not defender.status_immune:
                eng._apply_status(opp_side, defender, "weaken", int(pa.get("v1", 3)), source_side=side)

        # #1014 P1 & #1052 P1: Cleave (40% / 50% splash to adjacent enemies)
        elif k in ("mon_e_1014_tomb_cleave", "mon_e_1052_monolith_empress") and defender is not None:
            splash = max(1, (dmg * int(pa.get("pct", 40))) // 100)
            for au in _adj_units(eng, opp_side, defender.slot):
                if not eng.done and au.deff > 0:
                    eng._dmg_cause = "passive"
                    eng._damage_unit(opp_side, au, splash, source_side=side, killer_unit=attacker, is_aoe=True)

        # #976 P1: Fault-Rift Breaker (independent 4 face dmg if target is Barrier or has Taunt, 1/Turn)
        elif k == "mon_e_976_fault_breaker" and defender is not None and (defender.is_barrier or defender.taunt) and not eng.done:
            if _once_turn(attacker, "976_face", eng.turn):
                eng._damage_commander(opp_side, int(pa.get("face", 4)), source_side=side)

        # #1011 P1: Gravity-Well Gaze (if target Weakened 1/Turn -> Strip 1 if any + gain +2 perm ATK cap +6)
        elif k == "mon_e_1011_gravity_gaze" and defender is not None and _is_weakened(defender):
            if _once_turn(attacker, "1011_gaze", eng.turn):
                if defender.deff > 0:
                    _strip_one_positive_buff(defender)
                cap = int(pa.get("cap", 6))
                used = getattr(attacker, "_mon_total_buff", 0)
                add = min(int(pa.get("v1", 2)), cap - used)
                if add > 0:
                    attacker.atk += add; attacker.perm_atk_buff += add
                    attacker._mon_total_buff = used + add

        # #971 P2: Shatter-Armor Opportunist (Combat Kill 1/Turn -> lock leftmost empty lane + 5 face dmg)
        elif k == "mon_e_971_shatter_kill" and defender is not None and defender.deff <= 0 and not eng.done:
            if _once_turn(attacker, "971_kill", eng.turn):
                _lock_leftmost_empty_lane(eng, opp_side, int(pa.get("dur", 1)))
                eng._damage_commander(opp_side, int(pa.get("face", 5)), source_side=side)

        # === ICE ELEMENT-PATH ON-ATTACK-AFTER ===
        # #874 P1: Frostbite Skewer (Weaken -2 ATK 1T, 1/T)
        elif k == "mon_i_874_frostbite_skewer" and defender is not None and defender.deff > 0 and not defender.status_immune:
            if _once_turn(attacker, "874_wk", eng.turn):
                eng._apply_status(opp_side, defender, "weaken", int(pa.get("v1", 2)), source_side=side)

        # #888 P1: Cryo-Stinger (if ATK < Base before hit -> Skill Lock 1T, 1/T)
        elif k == "mon_i_888_cryo_stinger" and defender is not None and defender.deff > 0 and not defender.status_immune:
            if def_was_weakened and defender.atk < defender.base_atk and _once_turn(attacker, "888_lock", eng.turn):
                eng._apply_status(opp_side, defender, "skill_lock", int(pa.get("dur", 1)), source_side=side)

        # #913 P1: Frostfire Ravager (On Combat Kill 1/T of Frozen/Disarmed/Weakened -> +3 perm ATK cap +9 + 4 face)
        elif k == "mon_i_913_frostfire_ravager" and defender is not None and defender.deff <= 0 and not eng.done:
            if (def_was_impaired or def_was_weakened) and _once_turn(attacker, "913_kill", eng.turn):
                used = getattr(attacker, "_mon_total_buff", 0)
                cap = int(pa.get("cap", 9))
                add = min(int(pa.get("v1", 3)), max(0, cap - used))
                if add > 0:
                    attacker.atk += add
                    attacker.perm_atk_buff += add
                    attacker._mon_total_buff = used + add
                eng._damage_commander(opp_side, int(pa.get("face", 4)), source_side=side)

        # #920 P2: Chilled Soul Harvest (On Combat Kill 1/T of Impaired/Weakened -> Extra Draw 1 + 4 face)
        elif k == "mon_i_920_chilled_soul_harvest" and defender is not None and defender.deff <= 0 and not eng.done:
            if (def_was_impaired or def_was_weakened) and _once_turn(attacker, "920_kill", eng.turn):
                eng._draw_card(side, check_deckout=False)
                eng._damage_commander(opp_side, int(pa.get("face", 4)), source_side=side)

        # #952 P1: Siege-Ice Piercer (Pierce: excess lethal combat damage overflows to enemy Commander)
        elif k == "mon_i_952_siege_pierce" and defender is not None and defender.deff <= 0 and not eng.done:
            overflow = max(0, dmg - def_pre_def)
            if overflow > 0:
                eng._damage_commander(opp_side, overflow, source_side=side)

        # #959 P2: Permafrost Apex (if NOT Impaired before hit on first attack 1/T -> Weaken -3 ATK 1T)
        elif k == "mon_i_959_permafrost_apex" and defender is not None and defender.deff > 0 and not defender.status_immune:
            if not def_was_impaired and _once_turn(attacker, "959_apex", eng.turn):
                eng._apply_status(opp_side, defender, "weaken", int(pa.get("v3", 3)), source_side=side)

        # === ELECTRIC ELEMENT-PATH ON-ATTACK-AFTER ===
        elif k == "mon_el_808_runic_arc_bolt" and defender is not None and not eng.done:
            if _once_turn(attacker, "808_arc", eng.turn):
                others = [eu for eu in _living(eng, opp_side) if eu is not defender]
                wk = _weakest(others)
                if wk is not None:
                    eng._damage_unit(opp_side, wk, int(pa.get("v1", 3)), source_side=side, killer_unit=attacker)
                else:
                    eng._damage_commander(opp_side, int(pa.get("face", 2)), source_side=side)
        elif k == "mon_el_797_cyclops_storm_beam" and defender is not None and defender.deff <= 0 and not eng.done:
            if _once_turn(attacker, "797_beam", eng.turn):
                rem = _living(eng, opp_side)
                if rem:
                    wk = _weakest(rem)
                    if wk is not None:
                        eng._damage_unit(opp_side, wk, int(pa.get("v1", 5)), source_side=side, killer_unit=attacker)
                    if not eng.done:
                        eng._damage_commander(opp_side, int(pa.get("face", 4)), source_side=side)
                else:
                    eng._damage_commander(opp_side, int(pa.get("empty_dmg", 6)), source_side=side)
        elif k == "mon_el_800_circuit_overload" and defender is not None and defender.deff <= 0 and not eng.done:
            if getattr(eng.players[side], "_mon_manual_skills_turn", 0) >= 1 and _once_turn(attacker, "800_over", eng.turn):
                eng.players[side].temp_mana += int(pa.get("mana", 1))
                eng._draw_card(side, check_deckout=False)
        elif k == "mon_el_796_multi_arm_static_lock" and defender is not None and not eng.done:
            if _once_turn(attacker, "796_lock", eng.turn):
                if defender.deff > 0 and not defender.status_immune:
                    eng._apply_status(opp_side, defender, "skill_lock", int(pa.get("dur", 1)), source_side=side)
                for asl in (defender.slot - 1, defender.slot + 1):
                    ae = _opp_unit(eng, opp_side, asl)
                    if ae is not None and not eng.done:
                        eng._damage_unit(opp_side, ae, int(pa.get("splash", 4)), source_side=side, killer_unit=attacker, is_aoe=True)
                        break

    # #816 A1 temporary Pierce for this turn
    if getattr(attacker, "_mon_816_pierce_turn", -1) == eng.turn and defender is not None and defender.deff <= 0 and not eng.done:
        ov = max(0, dmg - def_pre_def)
        if ov > 0:
            eng._damage_commander(opp_side, ov, source_side=side)

    # === DARK ELEMENT-PATH ON-ATTACK-AFTER ===
    if not attacker.is_silenced() and not eng.done:
        pre_dc = getattr(defender, "_mon_was_dark_cursed_death", False) if defender is not None else False
        pre_v = getattr(defender, "_mon_pre_vuln", False) if defender is not None else False
        for pa in attacker.passives:
            k = str(pa.get("kind", ""))
            if k == "mon_d_1089_baleful_gaze" and defender is not None:
                if _once_turn(attacker, "1089_gaze", eng.turn):
                    if pre_v:
                        eng._damage_commander(opp_side, int(pa.get("face", 3)), source_side=side)
                    elif defender.deff > 0:
                        _apply_vulnerable(eng, opp_side, defender, int(pa.get("dur", 1)))
            elif k == "mon_d_1091_venom_shadow_stinger" and defender is not None and defender.deff > 0 and not defender.is_barrier:
                if _once_turn(attacker, "1091_sting", eng.turn):
                    _apply_contagion(eng, opp_side, defender, int(pa.get("dur", 3)), side)
            elif k == "mon_d_1108_marked_for_execution" and defender is not None and defender.deff <= 0 and pre_dc:
                if _once_turn(attacker, "1108_mark", eng.turn):
                    used = getattr(attacker, "_mon_total_buff", 0)
                    cap = int(pa.get("cap", 9))
                    add = min(int(pa.get("v1", 3)), max(0, cap - used))
                    if add > 0:
                        attacker.atk += add; attacker.perm_atk_buff += add; attacker._mon_total_buff = used + add
                    eng._damage_commander(opp_side, int(pa.get("face", 4)), source_side=side)
            elif k == "mon_d_1150_shadow_raptor_swoop" and defender is not None and defender.deff > 0:
                if _once_turn(attacker, "1150_swoop", eng.turn):
                    _strip_one_positive_buff(defender)
                    if not defender.status_immune:
                        eng._apply_status(opp_side, defender, "anti_heal", int(pa.get("dur", 2)), source_side=side)
            elif k == "mon_d_1129_blood_blade_siphon" and defender is not None and defender.deff <= 0 and pre_dc:
                if _once_turn(attacker, "1129_siphon", eng.turn):
                    eng._heal_commander_with_hooks(side, int(pa.get("hp", 6)))
                    used = getattr(attacker, "_mon_total_buff", 0)
                    cap = int(pa.get("cap", 8))
                    add = min(int(pa.get("v1", 2)), max(0, cap - used))
                    if add > 0:
                        attacker.atk += add; attacker.perm_atk_buff += add; attacker._mon_total_buff = used + add
            elif k == "mon_d_1169_dread_lancer_pierce" and defender is not None and defender.deff <= 0:
                ov = max(0, dmg - def_pre_def)
                if ov > 0:
                    eng._damage_commander(opp_side, ov, source_side=side)
            elif k == "mon_l_1256_dawn_edge_discipline" and defender is not None and defender.deff <= 0:
                if _is_pure_unit(attacker) and _once_turn(attacker, "1256_disc", eng.turn):
                    eng._heal_commander_with_hooks(side, int(pa.get("hp", 5)))
                    eng._damage_commander(opp_side, int(pa.get("face", 4)), source_side=side)
            elif k == "mon_l_1262_archon_righteous_pierce" and defender is not None and defender.deff <= 0:
                ov = max(0, dmg - def_pre_def)
                if ov > 0:
                    eng._damage_commander(opp_side, ov, source_side=side)
            elif k == "mon_a_1300_cyclone_shield_bash" and defender is not None and defender.deff > 0:
                if _once_turn(attacker, "1300_bash", eng.turn):
                    if _push_adj_left_first(eng, opp_side, defender):
                        if defender.deff > 0 and not defender.status_immune:
                            eng._apply_status(opp_side, defender, "disarm", int(pa.get("dur", 1)), source_side=side)
                    elif defender.deff > 0 and not eng.done:
                        eng._damage_unit(opp_side, defender, int(pa.get("v1", 4)), source_side=side, killer_unit=attacker)
            elif k == "mon_a_1354_locust_swarm_pierce" and defender is not None and defender.deff <= 0:
                ov = max(0, dmg - def_pre_def)
                if ov > 0:
                    eng._damage_commander(opp_side, ov, source_side=side)

            # === SAND ELEMENT-PATH ON-ATTACK-AFTER ===
            elif k == "mon_s_1408_bleeding_scorpion_fang" and defender is not None and defender.deff > 0:
                if _once_turn(attacker, "1408_fang", eng.turn):
                    _apply_bleed(eng, opp_side, defender, int(pa.get("dur", 3)), side)
            elif k == "mon_s_1391_desert_wound_hunter" and defender is not None and defender.deff <= 0:
                if def_pre_def < defender.max_def and _once_turn(attacker, "1391_kill", eng.turn):
                    eng._damage_commander(opp_side, int(pa.get("face", 3)), source_side=side)
            elif k == "mon_s_1414_dune_fortress_fall" and defender is not None:
                if _once_turn(attacker, "1414_fall", eng.turn):
                    if defender.deff > 0:
                        _strip_one_positive_buff(defender)
                        if not defender.status_immune and not mon_has_adj_status_immune(eng, opp_side, defender):
                            eng._apply_status(opp_side, defender, "root", int(pa.get("dur", 1)), source_side=side)
                    if def_pre_def < defender.max_def and not eng.done:
                        wk = _weakest([eu for eu in _living(eng, opp_side) if eu is not defender])
                        if wk is not None:
                            eng._damage_unit(opp_side, wk, int(pa.get("v1", 4)), source_side=side, killer_unit=attacker)
            elif k == "mon_s_1421_bleeding_sand_ink" and defender is not None and defender.deff <= 0:
                if (def_pre_def < defender.max_def or getattr(defender, "_mon_was_wounded_bleed_death", False)) and _once_turn(attacker, "1421_ink", eng.turn):
                    used = getattr(attacker, "_mon_total_buff", 0)
                    cap = int(pa.get("cap", 6))
                    add = min(int(pa.get("v1", 2)), max(0, cap - used))
                    if add > 0:
                        attacker.atk += add; attacker.perm_atk_buff += add; attacker._mon_total_buff = used + add
                    eng._draw_card(side, check_deckout=False)
            elif k in ("mon_s_1388_desert_piercer_lance", "mon_s_1409_trilobite_piercing_horn") and defender is not None and defender.deff <= 0:
                ov = max(0, dmg - def_pre_def)
                if ov > 0:
                    eng._damage_commander(opp_side, ov, source_side=side)
    from . import tribe_mechanics as _tr
    _tr.tr_on_attack_after(eng, side, attacker, defender, dmg, dealt, def_pre_def, def_was_rooted=def_was_rooted)
    if defender is not None and defender.deff > 0:
        defender._mon_was_dark_cursed_death = False
        defender._mon_pre_vuln = False


def mon_get_combat_dmg_reduce(eng: Any, def_side: int, defender: MonsterUnit, attacker: Optional[MonsterUnit]) -> int:
    """Combat damage reduction from monster passives (#486 conditional DR 5, #543 non-stacking adj DR 3)."""
    if defender is None:
        return 0
    red = 0
    # #486 P2: Superheated Plate (if attacker is Burning, reduce this hit by 5, 1/Turn)
    if not defender.is_silenced() and attacker is not None and attacker.burn_turns > 0:
        for pa in defender.passives:
            if pa.get("kind") == "mon_f_486_superheated_plate" and _once_turn(defender, "486_dr", eng.turn):
                red += int(pa.get("v2", 5))
                break
    # #613 P2: Lunar Mist first-hit DR 2 (consumed on first combat hit)
    if getattr(defender, "_mon_613_first_dr", 0) > 0:
        red += defender._mon_613_first_dr
        defender._mon_613_first_dr = 0
    # Temp DR until start of next turn (#1013, #1046, #977)
    if getattr(defender, "_mon_temp_dr", 0) > 0:
        red += defender._mon_temp_dr
    # #637 P2: Silt-Shell Plating (on landed combat hit, 4+ cards in hand -> DR 4, 1/Turn)
    if not defender.is_silenced() and len(eng.players[def_side].hand) >= 4:
        for pa in defender.passives:
            if pa.get("kind") == "mon_w_637_silt_plating" and _once_turn(defender, "637_dr", eng.turn):
                red += int(pa.get("dr", 4))
                break
    # #658 P1: Sunken Fortress DR 3
    if not defender.is_silenced():
        for pa in defender.passives:
            if pa.get("kind") == "mon_w_658_fortress_soul":
                red += int(pa.get("dr", 3))
                break
    # #543 P1, #650 P2, #1040 P1: Adjacent allies gain non-stacking DR
    has_543 = False
    has_650 = False
    has_1040 = False
    for adj in _adj_units(eng, def_side, defender.slot):
        if adj.is_silenced():
            continue
        if not has_543 and any(pa.get("kind") == "mon_f_543_cavalry_bastion" for pa in adj.passives):
            red += 3
            has_543 = True
        if not has_650 and any(pa.get("kind") == "mon_w_650_brood_shell" for pa in adj.passives):
            red += 3
            has_650 = True
        if not has_1040 and any(pa.get("kind") in ("mon_e_1040_stone_hide", "mon_d_1137_dark_hide_vanguard", "mon_l_1254_citadel_of_radiance") for pa in adj.passives):
            red += 2
            has_1040 = True
    if not defender.is_silenced():
        for pa in defender.passives:
            if pa.get("kind") in ("mon_l_1213_pearl_shell_sanctuary", "mon_s_1428_dune_queen_mirage", "mon_s_1439_desert_titan_citadel"):
                red += int(pa.get("dr", 3))
    from . import tribe_mechanics as _tr
    red += _tr.tr_get_combat_dmg_reduce(eng, def_side, defender, attacker)
    return red


def mon_has_adj_status_immune(eng: Any, side: int, u: MonsterUnit) -> bool:
    """#650 P2: Adjacent allies gain Status Immune against new negative statuses while #650 is alive."""
    if u is None:
        return False
    for adj in _adj_units(eng, side, u.slot):
        if not adj.is_silenced() and any(pa.get("kind") in ("mon_w_650_brood_shell", "mon_i_948_sanctum_frost_aura") for pa in adj.passives):
            return True
    return False


def mon_get_combat_dmg_cap(defender: MonsterUnit) -> int:
    """Single-hit combat Damage Cap (#504=14, #1038=14, #1053 temp=12)."""
    if defender is None:
        return 0
    cap = getattr(defender, "_mon_temp_cap", 0)
    if not defender.is_silenced():
        for pa in defender.passives:
            if pa.get("kind") in ("mon_f_504_prism_cap", "mon_e_1038_granite_cap", "mon_el_868_leviathan_static_citadel", "mon_l_1269_redeemed_overlord_citadel", "mon_a_1353_immortal_mist_citadel", "mon_s_1463_dune_empress_citadel"):
                v = int(pa.get("v1", 14))
                cap = v if cap <= 0 else min(cap, v)
    from . import tribe_mechanics as _tr
    tr_cap = _tr.tr_get_combat_dmg_cap(defender)
    if tr_cap > 0:
        cap = tr_cap if cap <= 0 else min(cap, tr_cap)
    return cap


def mon_on_combat_defended(eng: Any, def_side: int, defender: MonsterUnit, atk_side: int, attacker: MonsterUnit, actual_dealt: int) -> None:
    """Triggered after defender takes actual combat damage."""
    if defender is not None and defender.deff > 0 and actual_dealt > 0:
        defender._mon_survived_opp_turn = True
    if eng.done or attacker is None or attacker.deff <= 0:
        return
    # #543 P1: Adjacent ally retaliates Burn 5x2 (1/Turn per adjacent ally, non-stacking)
    for adj in _adj_units(eng, def_side, defender.slot):
        if not adj.is_silenced() and any(pa.get("kind") == "mon_f_543_cavalry_bastion" for pa in adj.passives):
            if _once_turn(defender, "543_adj_burn", eng.turn):
                _apply_burn(eng, atk_side, attacker, 5, 2, def_side)
            break

    if defender.is_silenced():
        return

    for pa in defender.passives:
        k = str(pa.get("kind", ""))
        # #474 P2: Scorching Wing Gust (On Survive Hit, 1/Turn)
        if k == "mon_f_474_wing_gust" and defender.deff > 0 and _once_turn(defender, "474_gust", eng.turn):
            was_b = attacker.burn_turns > 0
            eng._dmg_cause = "counter"
            eng._damage_unit(atk_side, attacker, int(pa.get("v1", 4)), source_side=def_side, killer_unit=defender)
            if was_b and attacker.deff > 0 and not attacker.status_immune:
                eng._apply_status(atk_side, attacker, "weaken", int(pa.get("v2", 3)), source_side=def_side)

        # #486 P2: Superheated Plate (retaliate 5 fire dmg, 1/Turn)
        elif k == "mon_f_486_superheated_plate" and _once_turn(defender, "486_ret", eng.turn):
            eng._dmg_cause = "counter"
            eng._damage_unit(atk_side, attacker, int(pa.get("v1", 5)), source_side=def_side, killer_unit=defender)

        # #504 P1: Mirror-Flame Refraction (Reflect 35% of actual damage received after Cap + extend Burn +1T)
        elif k == "mon_f_504_mirror_refract" and actual_dealt > 0:
            refl = max(1, int(round(actual_dealt * int(pa.get("pct", 35)) / 100.0)))
            eng._dmg_cause = "counter"
            eng._damage_unit(atk_side, attacker, refl, source_side=def_side, killer_unit=defender)
            if attacker.deff > 0 and attacker.burn_turns > 0 and _once_turn(defender, "504_ext", eng.turn):
                _extend_burn_direct(attacker, 1, int(pa.get("cap", 4)))

        # #624 P2: Suffocating Undertow (On Survive Hit 1/Turn -> Weaken -3)
        elif k == "mon_w_624_suffocating_undertow" and defender.deff > 0 and _once_turn(defender, "624_under", eng.turn):
            if not attacker.status_immune:
                eng._apply_status(atk_side, attacker, "weaken", int(pa.get("v1", 3)), source_side=def_side)

        # #629 P1: Coral Shell Reflect (25% of actual received combat damage, no recursive loops)
        elif k == "mon_w_629_coral_reflect" and actual_dealt > 0:
            refl = max(1, int(round(actual_dealt * int(pa.get("pct", 25)) / 100.0)))
            eng._dmg_cause = "counter"
            eng._damage_unit(atk_side, attacker, refl, source_side=def_side, killer_unit=defender)

        # #637 P2: Silt-Shell Plating Poison on landed combat hit (4+ cards in hand, 1/Turn)
        elif k == "mon_w_637_silt_plating" and actual_dealt > 0 and len(eng.players[def_side].hand) >= 4:
            if _once_turn(defender, "637_pois", eng.turn) and not attacker.status_immune:
                eng._apply_status(atk_side, attacker, "poison", int(pa.get("v1", 3)), source_side=def_side)

        # === NATURE COMBAT DEFENDED ===
        # #718 P1: Toxic Ooze Split (1/Match: on survive hit WITH empty lane -> spawn 4/9 Toxic Ooze + Poison attacker; do NOT consume if full)
        elif k == "mon_n_718_ooze_split" and defender.deff > 0:
            if "718_split" not in getattr(defender, "_mon_match", set()):
                p_def = eng.players[def_side]
                if any(p_def.board[sl] is None and p_def.lane_locked_turns[sl] <= 0 for sl in range(BOARD_SLOTS)):
                    if _once_match(defender, "718_split"):
                        _spawn_nature_token(eng, def_side, "Toxic Ooze", 4, 9)
                        _apply_poison(eng, atk_side, attacker, int(pa.get("v1", 3)), def_side)

        # #705 P2: Overgrown Grasp (On Attacked 1/Turn -> Root 1T attacker)
        elif k == "mon_n_705_overgrown_grasp" and _once_turn(defender, "705_grasp", eng.turn):
            if not attacker.status_immune:
                eng._apply_status(atk_side, attacker, "root", int(pa.get("dur", 1)), source_side=def_side)

        # #770 P1: Naga Venom Scales (On Survive Hit 1/Turn -> Poison 3 attacker + restore +3 DEF)
        elif k == "mon_n_770_naga_scales" and defender.deff > 0 and _once_turn(defender, "770_naga", eng.turn):
            _apply_poison(eng, atk_side, attacker, int(pa.get("v1", 3)), def_side)
            _restore_def(eng, def_side, defender, int(pa.get("v2", 3)))

        # === EARTH COMBAT DEFENDED ===
        # #974 P2: Granite Guard (On Survive Hit 1/Turn -> +2 perm DEF cap +6)
        elif k == "mon_e_974_granite_guard" and defender.deff > 0 and _once_turn(defender, "974_guard", eng.turn):
            cap = int(pa.get("cap", 6))
            used = getattr(defender, "_mon_total_buff", 0)
            add = min(int(pa.get("v1", 2)), cap - used)
            if add > 0:
                defender.max_def += add; defender.deff += add; defender.perm_def_buff += add
                defender._mon_total_buff = used + add

        # #985 P2: Granite Sting Retaliation (On Survive Hit 1/Turn -> 3 dmg attacker + weakest adj ally +3 temp DEF)
        elif k == "mon_e_985_granite_sting" and defender.deff > 0 and _once_turn(defender, "985_sting", eng.turn):
            eng._dmg_cause = "counter"
            eng._damage_unit(atk_side, attacker, int(pa.get("v1", 3)), source_side=def_side, killer_unit=defender)
            wk_adj = _weakest(_adj_units(eng, def_side, defender.slot))
            if wk_adj is not None:
                _apply_temp_def(wk_adj, int(pa.get("v2", 3)))

        # #1013 P1: Steadfast Bastion Spear (On Survive Hit 1/Turn -> +3 perm ATK cap +9 & DR 2 until next turn)
        elif k == "mon_e_1013_steadfast_spear" and defender.deff > 0 and _once_turn(defender, "1013_spear", eng.turn):
            cap = int(pa.get("cap", 9))
            used = getattr(defender, "_mon_total_buff", 0)
            add = min(int(pa.get("v1", 3)), cap - used)
            if add > 0:
                defender.atk += add; defender.perm_atk_buff += add
                defender._mon_total_buff = used + add
            defender._mon_temp_dr = max(getattr(defender, "_mon_temp_dr", 0), int(pa.get("dr", 2)))

        # #1012 P1: Iron-Carapace Centipede (On Survive Hit 1/Turn -> 4 dmg attacker + -2 perm ATK min 1)
        elif k == "mon_e_1012_iron_centipede" and defender.deff > 0 and _once_turn(defender, "1012_centi", eng.turn):
            eng._dmg_cause = "counter"
            eng._damage_unit(atk_side, attacker, int(pa.get("v1", 4)), source_side=def_side, killer_unit=defender)
            if attacker.deff > 0 and not attacker.is_barrier and not attacker.status_immune:
                attacker.atk = max(1, attacker.atk - int(pa.get("v2", 2)))

        # #1029 P2: Cliff-Roost Bulwark (On Survive Hit 1/Turn -> strongest non-Barrier Earth ally incl self +2/+2 perm cap +6/+6)
        elif k == "mon_e_1029_cliff_roost" and defender.deff > 0 and _once_turn(defender, "1029_roost", eng.turn):
            cap = int(pa.get("cap", 6))
            used = getattr(defender, "_mon_total_buff", 0)
            add = min(int(pa.get("v1", 2)), cap - used)
            if add > 0:
                e_all = [au for au in _living(eng, def_side) if au.element == 5 and not au.is_barrier]
                st = _strongest(e_all)
                if st is not None:
                    st.atk += add; st.perm_atk_buff += add
                    st.max_def += add; st.deff += add; st.perm_def_buff += add
                    defender._mon_total_buff = used + add

        # #1065 P2: Sovereign Counter-Quake (On Survive Hit 1/Turn -> Reflect 35% of actual received + weakest other ally +4 temp DEF)
        elif k == "mon_e_1065_counter_quake" and defender.deff > 0 and actual_dealt > 0 and _once_turn(defender, "1065_quake", eng.turn):
            refl = max(1, int(round(actual_dealt * int(pa.get("pct", 35)) / 100.0)))
            eng._dmg_cause = "counter"
            eng._damage_unit(atk_side, attacker, refl, source_side=def_side, killer_unit=defender)
            wk_o = _weakest([au for au in _living(eng, def_side) if au is not defender])
            if wk_o is not None:
                _apply_temp_def(wk_o, int(pa.get("v1", 4)))

    # #694 A1 temporary Reflect 35% of actual received combat damage
    r694 = getattr(defender, "_mon_694_reflect_pct", 0)
    if r694 > 0 and actual_dealt > 0 and attacker.deff > 0 and not eng.done:
        refl = max(1, int(round(actual_dealt * r694 / 100.0)))
        eng._dmg_cause = "counter"
        eng._damage_unit(atk_side, attacker, refl, source_side=def_side, killer_unit=defender)

    # === ICE ELEMENT-PATH ON-COMBAT-DEFENDED ===
    if not defender.is_silenced() and not eng.done:
        for pa in defender.passives:
            k = str(pa.get("kind", ""))
            # #917 P1: Frosthound Bulwark (On Survive Hit 1/T: Weaken -3 ATK 1T + 3 dmg to attacker)
            if k == "mon_i_917_frosthound_bulwark" and defender.deff > 0 and attacker.deff > 0:
                if _once_turn(defender, "917_bulwark", eng.turn):
                    if not attacker.status_immune:
                        eng._apply_status(atk_side, attacker, "weaken", int(pa.get("v1", 3)), source_side=def_side)
                    eng._damage_unit(atk_side, attacker, int(pa.get("v2", 3)), source_side=def_side, killer_unit=defender)

            # #906 P1: Mind-Frost Lullaby (On Survive Hit 1/T: Sleep 1T attacker + restore +3 DEF)
            elif k == "mon_i_906_mind_frost_lullaby" and defender.deff > 0:
                if _once_turn(defender, "906_lullaby", eng.turn):
                    if attacker.deff > 0 and not attacker.status_immune:
                        eng._apply_status(atk_side, attacker, "sleep", int(pa.get("dur", 1)), source_side=def_side)
                    _restore_def(eng, def_side, defender, int(pa.get("v1", 3)))

            # #911 P2: Mirror-Frost Reflect (30% of actual received combat damage)
            elif k == "mon_i_911_mirror_frost_reflect" and actual_dealt > 0 and attacker.deff > 0:
                refl_i = max(1, (actual_dealt * int(pa.get("pct", 30))) // 100)
                eng._damage_unit(atk_side, attacker, refl_i, source_side=def_side, killer_unit=defender)

            # #961 P2: Numbing Fang (On Attacked 1/T: Disarm 1T attacker + restore +3 DEF)
            elif k == "mon_i_961_numbing_fang":
                if _once_turn(defender, "961_fang", eng.turn):
                    if attacker.deff > 0 and not attacker.status_immune:
                        eng._apply_status(atk_side, attacker, "disarm", int(pa.get("dur", 1)), source_side=def_side)
                    if defender.deff > 0:
                        _restore_def(eng, def_side, defender, int(pa.get("v1", 3)))

            # === ELECTRIC ELEMENT-PATH ON-COMBAT-DEFENDED ===
            elif k == "mon_el_776_rift_capacitor" and defender.deff > 0:
                if _once_turn(defender, "776_cap", eng.turn):
                    others = [au for au in _living(eng, def_side) if au is not defender]
                    el_o = [au for au in others if au.element == 3]
                    ally = _strongest(el_o) if el_o else _strongest(others)
                    if ally is not None:
                        ally.temp_atk_buff += int(pa.get("atk", 2))
                    wk = _weakest(_living(eng, atk_side))
                    if wk is not None and not eng.done:
                        eng._damage_unit(atk_side, wk, int(pa.get("v1", 3)), source_side=def_side, killer_unit=defender)
            elif k == "mon_el_859_ocular_arc_ward" and defender.deff > 0 and actual_dealt > 0:
                if _once_turn(defender, "859_ward", eng.turn):
                    if attacker.deff > 0:
                        refl_e = max(1, (actual_dealt * int(pa.get("pct", 30))) // 100)
                        eng._damage_unit(atk_side, attacker, refl_e, source_side=def_side, killer_unit=defender)
                    if not eng.done:
                        face_e = int(pa.get("face_f", 5)) if getattr(eng, "env_id", -1) == 3 else int(pa.get("face", 3))
                        eng._damage_commander(atk_side, face_e, source_side=def_side)
            elif k == "mon_el_837_thunder_cavalry_bulwark" and defender.deff > 0:
                if _once_turn(defender, "837_bulwark", eng.turn):
                    _restore_def(eng, def_side, defender, int(pa.get("v1", 4)))
                    others = [au for au in _living(eng, def_side) if au is not defender]
                    el_o = [au for au in others if au.element == 3]
                    ally = _strongest(el_o) if el_o else _strongest(others)
                    if ally is not None:
                        ally.temp_atk_buff += int(pa.get("atk", 3))
                    if getattr(eng, "env_id", -1) == 3 and attacker.deff > 0 and not eng.done:
                        eng._damage_unit(atk_side, attacker, int(pa.get("v2", 5)), source_side=def_side, killer_unit=defender)

            # === DARK ELEMENT-PATH ON-COMBAT-DEFENDED ===
            elif k == "mon_d_1085_wail_of_frailty" and defender.deff > 0 and attacker.deff > 0:
                if _once_turn(defender, "1085_wail", eng.turn):
                    _apply_vulnerable(eng, atk_side, attacker, int(pa.get("dur", 1)))
            elif k == "mon_d_1133_abyssal_shell_agony" and defender.deff > 0:
                if _once_turn(defender, "1133_agony", eng.turn):
                    if attacker.deff > 0:
                        _apply_vulnerable(eng, atk_side, attacker, int(pa.get("dur", 1)))
                        if not attacker.status_immune:
                            eng._apply_status(atk_side, attacker, "anti_heal", 2, source_side=def_side)
                    eng._heal_commander_with_hooks(def_side, int(pa.get("hp", 4)))
            elif k == "mon_d_1161_immortal_horned_bulwark" and defender.deff > 0 and actual_dealt > 0 and attacker.deff > 0:
                if _once_turn(defender, "1161_refl", eng.turn):
                    refl_d = max(1, (actual_dealt * int(pa.get("pct", 30))) // 100)
                    eng._damage_unit(atk_side, attacker, refl_d, source_side=def_side, killer_unit=defender)

            # === LIGHT ELEMENT-PATH ON-COMBAT-DEFENDED (actual_dealt > 0 strictly!) ===
            elif k == "mon_l_1226_mirage_scale_glare" and defender.deff > 0 and actual_dealt > 0:
                if _once_turn(defender, "1226_glare", eng.turn):
                    if attacker.deff > 0 and not attacker.status_immune:
                        eng._apply_status(atk_side, attacker, "blind", int(pa.get("dur", 1)), source_side=def_side)
                    eng._heal_commander_with_hooks(def_side, int(pa.get("hp", 3)))
            elif k == "mon_l_1254_citadel_of_radiance" and defender.deff > 0 and actual_dealt > 0 and attacker.deff > 0:
                if getattr(eng, "env_id", -1) == 7 and _once_turn(defender, "1254_refl", eng.turn):
                    refl_l = max(1, (actual_dealt * int(pa.get("pct", 30))) // 100)
                    eng._damage_unit(atk_side, attacker, refl_l, source_side=def_side, killer_unit=defender)
            elif k == "mon_l_1265_sanctified_queen_bulwark" and defender.deff > 0 and actual_dealt > 0:
                if _once_turn(defender, "1265_bulwark", eng.turn):
                    _cleanse_one_with_hooks(eng, def_side, defender)
                    eng._heal_commander_with_hooks(def_side, int(pa.get("hp", 4)))
            elif k == "mon_l_1269_redeemed_overlord_citadel" and defender.deff > 0 and actual_dealt > 0 and attacker.deff > 0:
                if _once_turn(defender, "1269_refl", eng.turn):
                    refl_ov = max(1, (actual_dealt * int(pa.get("pct", 30))) // 100)
                    eng._damage_unit(atk_side, attacker, refl_ov, source_side=def_side, killer_unit=defender)
            elif k == "mon_a_1280_ogre_gust_exhale" and defender.deff > 0 and actual_dealt > 0 and attacker.deff > 0:
                if _once_turn(defender, "1280_gust", eng.turn):
                    if not _push_adj_left_first(eng, atk_side, attacker) and attacker.deff > 0 and not eng.done:
                        eng._damage_unit(atk_side, attacker, int(pa.get("v1", 4)), source_side=def_side, killer_unit=defender)

            # === SAND ELEMENT-PATH ON-COMBAT-DEFENDED (actual_dealt > 0 strictly!) ===
            elif k == "mon_s_1405_sandstone_bulwark" and defender.deff > 0 and actual_dealt > 0:
                if _once_turn(defender, "1405_bulwark", eng.turn):
                    if attacker.deff > 0 and not attacker.status_immune and not mon_has_adj_status_immune(eng, atk_side, attacker):
                        eng._apply_status(atk_side, attacker, "root", int(pa.get("dur", 1)), source_side=def_side)
                    _restore_def(eng, def_side, defender, int(pa.get("v1", 2)))
            elif k == "mon_s_1428_dune_queen_mirage" and defender.deff > 0 and actual_dealt > 0 and attacker.deff > 0:
                if _once_turn(defender, "1428_mirage", eng.turn):
                    eng._damage_unit(atk_side, attacker, int(pa.get("v1", 3)), source_side=def_side, killer_unit=defender)
                    if attacker.deff > 0 and not eng.done:
                        _apply_bleed(eng, atk_side, attacker, int(pa.get("dur", 3)), def_side)
            elif k == "mon_s_1463_reflective_sand_glare" and defender.deff > 0 and actual_dealt > 0:
                if _once_turn(defender, "1463_glare", eng.turn):
                    if attacker.deff > 0 and not attacker.is_barrier:
                        if not attacker.status_immune and not mon_has_adj_status_immune(eng, atk_side, attacker):
                            eng._apply_status(atk_side, attacker, "blind", int(pa.get("dur", 1)), source_side=def_side)
                        _apply_bleed(eng, atk_side, attacker, 3, def_side)
                    eng._heal_commander_with_hooks(def_side, int(pa.get("hp", 4)))
    from . import tribe_mechanics as _tr
    _tr.tr_on_combat_defended(eng, def_side, defender, atk_side, attacker, actual_dealt)


# =====================================================================
# 5. LAST BREATH / DEATH / REBIRTH HOOKS
# =====================================================================
def mon_on_unit_death(eng: Any, owner_side: int, u: MonsterUnit, killer_side: int, killer_unit: Optional[MonsterUnit] = None) -> None:
    if eng.done:
        return
    opp_side = 1 - owner_side
    was_burning = (u.burn_turns > 0 or u.burn > 0 or getattr(u, "_mon_was_burning_death", False))

    # A. Self Last Breath & Rebirth
    if not u.is_silenced():
        for pa in u.passives:
            k = str(pa.get("kind", ""))
            # #479 P2: Gatekeeper's Ember (check any enemy Burning BEFORE applying new Burn)
            if k == "mon_f_479_lb_ember":
                if any(eu.burn_turns > 0 for eu in _living(eng, opp_side)):
                    eng._heal_commander_with_hooks(owner_side, int(pa.get("hp", 6)))
                st = _strongest(_living(eng, opp_side))
                if st is not None:
                    _apply_burn(eng, opp_side, st, int(pa.get("v1", 5)), int(pa.get("dur", 2)), owner_side)

            # #541 P2: Haunted Armor Rupture
            elif k == "mon_f_541_armor_rupture":
                eu = _opp_unit(eng, opp_side, u.slot)
                if eu is not None:
                    eu_b = eu.burn_turns > 0
                    eng._dmg_cause = "passive"
                    eng._damage_unit(opp_side, eu, int(pa.get("v1", 7)), source_side=owner_side, killer_unit=u)
                    if eu_b and not eng.done:
                        eng._damage_commander(opp_side, int(pa.get("v2", 5)), source_side=owner_side)

            # #474 P1: Cinder Phoenix Rebirth (1/Match, 50% base stats, NO On Summon)
            elif k == "mon_f_474_phoenix_rebirth" and not u.is_resurrected and _once_match(u, "474_rebirth"):
                p = eng.players[owner_side]
                if 0 <= u.slot < BOARD_SLOTS and p.board[u.slot] is None:
                    pct = int(pa.get("pct", 50))
                    r_atk = max(1, (u.base_atk * pct + 50) // 100)
                    r_def = max(1, (u.base_def * pct + 50) // 100)
                    rev = MonsterUnit(
                        card_id=u.card_id, name=u.name, owner=owner_side, slot=u.slot,
                        element=u.element, tribe=u.tribe, playstyle=u.playstyle, role=u.role,
                        tier=u.tier, mana=u.mana, atk=r_atk, deff=r_def,
                        is_resurrected=True, passives=list(u.passives), actives=list(u.actives),
                        summoned_turn=eng.turn,
                    )
                    rev._mon_match = {"474_rebirth"}
                    p.board[u.slot] = rev

            # #619 P2: Albatross Tide-Return (Last Breath: Draw 1; if 5+ hand after draw -> restore +3 DEF to weakest injured ally)
            elif k == "mon_w_619_albatross_return":
                eng._draw_card(owner_side, check_deckout=False)
                if len(eng.players[owner_side].hand) >= 5:
                    wounded = [au for au in _living(eng, owner_side) if au.deff < au.max_def and au.anti_heal_turns <= 0]
                    wk = _weakest(wounded)
                    if wk is not None:
                        wk.heal_def(int(pa.get("v1", 3)))

            # #658 P1: Sunken Fortress Soul-Return (1/Match persists across resummon: return to hand costing -2 Mana)
            elif k == "mon_w_658_fortress_soul":
                p = eng.players[owner_side]
                if not getattr(p, "_mon_658_soul_done", False):
                    p._mon_658_soul_done = True
                    if len(p.hand) < 10:
                        pre_len = len(p.hand)
                        p.add_to_hand(u.card_id, drawn_turn=eng.turn)
                        if len(p.hand) > pre_len:
                            p.hand[-1].cost_mod -= int(pa.get("disc", 2))

            # === NATURE LAST BREATH ===
            # #704 P2: Sprout-Seed Legacy (restore +4 DEF most wounded Nature/any ally + Root 1T strongest enemy)
            elif k == "mon_n_704_sprout_legacy":
                w_nat = [au for au in _living(eng, owner_side) if au.element == 2 and au.deff < au.max_def and au.anti_heal_turns <= 0]
                w_any = [au for au in _living(eng, owner_side) if au.deff < au.max_def and au.anti_heal_turns <= 0]
                pool = w_nat if w_nat else w_any
                if pool:
                    tgt = min(pool, key=lambda x: (x.deff - x.max_def, x.slot))
                    _restore_def(eng, owner_side, tgt, int(pa.get("v1", 4)))
                st = _strongest(_living(eng, opp_side))
                if st is not None and not st.status_immune:
                    eng._apply_status(opp_side, st, "root", int(pa.get("dur", 1)), source_side=owner_side)

            # #734 P1: Spore-Mind Brood (summon up to 2 Sprouts + Contagion 2x3 strongest enemy)
            elif k == "mon_n_734_spore_brood":
                for _ in range(int(pa.get("v1", 2))):
                    _spawn_nature_token(eng, owner_side, "Nature Sprout", 4, 8)
                st = _strongest(_living(eng, opp_side))
                if st is not None:
                    _apply_contagion(eng, opp_side, st, int(pa.get("dur", 3)), owner_side)

            # #739 P2: Overlord's Grave-Bloom (1/Match: recover strongest OTHER Nature monster from grave costing -2 + Poison 3 strongest enemy)
            elif k == "mon_n_739_grave_bloom":
                p = eng.players[owner_side]
                if not getattr(p, "_mon_739_grave_done", False):
                    p._mon_739_grave_done = True
                    cands = [eng.db.get(cid) for cid in p.graveyard if cid != 739 and eng.db.get(cid).type == "monster" and not eng.db.get(cid).is_barrier and eng.db.get(cid).element == 2]
                    if cands and len(p.hand) < 10:
                        best_c = max(cands, key=lambda x: (x.tier, x.atk + x.deff))
                        p.graveyard.remove(best_c.id)
                        pre_len = len(p.hand)
                        p.add_to_hand(best_c.id, drawn_turn=eng.turn)
                        if len(p.hand) > pre_len:
                            p.hand[-1].cost_mod -= int(pa.get("disc", 2))
                st = _strongest(_living(eng, opp_side))
                if st is not None:
                    _apply_poison(eng, opp_side, st, int(pa.get("v1", 3)), owner_side)

            # #977 P1: Ossuary Monolith Rebirth (1/Match: revive at 50% base stats NO On Summon + Frozen Lane 1T)
            elif k == "mon_e_977_ossuary_rebirth" and not u.is_resurrected and _once_match(u, "977_rebirth"):
                p = eng.players[owner_side]
                if 0 <= u.slot < BOARD_SLOTS and p.board[u.slot] is None:
                    pct = int(pa.get("pct", 50))
                    r_atk = max(1, (u.base_atk * pct + 50) // 100)
                    r_def = max(1, (u.base_def * pct + 50) // 100)
                    rev = MonsterUnit(
                        card_id=u.card_id, name=u.name, owner=owner_side, slot=u.slot,
                        element=u.element, tribe=u.tribe, playstyle=u.playstyle, role=u.role,
                        tier=u.tier, mana=u.mana, atk=r_atk, deff=r_def,
                        is_resurrected=True, passives=list(u.passives), actives=list(u.actives),
                        summoned_turn=eng.turn,
                    )
                    rev._mon_match = {"977_rebirth"}
                    p.board[u.slot] = rev
                _lock_leftmost_empty_lane(eng, opp_side, int(pa.get("dur", 1)))

            # #773 P1: Voltaic Revenant Rebirth (Once/match, non-Execute, valid original slot -> 5 ATK / 20 DEF + Skill Lock top 2)
            elif k == "mon_el_773_voltaic_revenant_rebirth" and not u.is_resurrected:
                p = eng.players[owner_side]
                if 0 <= u.slot < BOARD_SLOTS and p.board[u.slot] is None and p.lane_locked_turns[u.slot] <= 0:
                    if _once_match(u, "773_rebirth"):
                        rev = MonsterUnit(
                            card_id=u.card_id, name=u.name, owner=owner_side, slot=u.slot,
                            element=u.element, tribe=u.tribe, playstyle=u.playstyle, role=u.role,
                            tier=u.tier, mana=u.mana, atk=5, deff=20,
                            is_resurrected=True, passives=list(u.passives), actives=list(u.actives),
                            summoned_turn=eng.turn,
                        )
                        rev._mon_match = {"773_rebirth"}
                        p.board[u.slot] = rev
                        valid = _sort_strongest([eu for eu in _living(eng, opp_side) if not eu.status_immune])
                        for eu in valid[:2]:
                            eng._apply_status(opp_side, eu, "skill_lock", int(pa.get("dur", 1)), source_side=owner_side)

            # #1453 P1: Dune-Dragon Rebirth (Once/match, non-Execute, valid unlocked slot -> 9 ATK / 14 DEF + 5 AoE)
            elif k == "mon_s_1453_dune_dragon_rebirth" and not u.is_resurrected:
                p = eng.players[owner_side]
                if 0 <= u.slot < BOARD_SLOTS and p.board[u.slot] is None and p.lane_locked_turns[u.slot] <= 0:
                    if _once_match(u, "1453_rebirth"):
                        rev = MonsterUnit(
                            card_id=u.card_id, name=u.name, owner=owner_side, slot=u.slot,
                            element=u.element, tribe=u.tribe, playstyle=u.playstyle, role=u.role,
                            tier=u.tier, mana=u.mana, atk=9, deff=14,
                            is_resurrected=True, passives=list(u.passives), actives=list(u.actives),
                            summoned_turn=eng.turn,
                        )
                        rev._mon_match = {"1453_rebirth"}
                        p.board[u.slot] = rev
                        for eu in list(_living(eng, opp_side)):
                            if eu.deff > 0 and not eng.done:
                                eng._damage_unit(opp_side, eu, int(pa.get("v1", 5)), source_side=owner_side, killer_unit=rev, is_aoe=True)

    # A2. Allied Death observers on owner_side (#614 Drowned Lantern, #726 Colony Sustenance, #767 Queen of the Overgrowth)
    for au in list(_living(eng, owner_side)):
        if eng.done or au is u or au.deff <= 0 or au.is_silenced():
            continue
        for pa in au.passives:
            pk = str(pa.get("kind", ""))
            if pk == "mon_w_614_drowned_lantern" and _once_turn(au, "614_lantern", eng.turn):
                eng._draw_card(owner_side, check_deckout=False)
                wk = _weakest(_living(eng, owner_side))
                if wk is not None:
                    _apply_temp_def(wk, int(pa.get("v1", 4)))
            elif pk == "mon_n_726_colony_sustenance" and _once_turn(au, "726_sust", eng.turn):
                wounded = [x for x in _living(eng, owner_side) if x.deff < x.max_def and x.anti_heal_turns <= 0]
                if wounded:
                    tgt = min(wounded, key=lambda x: (x.deff - x.max_def, x.slot))
                    _restore_def(eng, owner_side, tgt, int(pa.get("v1", 4)))
                eng._heal_commander_with_hooks(owner_side, int(pa.get("hp", 4)))
            elif pk == "mon_n_767_overgrowth_queen" and _once_turn(au, "767_queen", eng.turn):
                _spawn_nature_token(eng, owner_side, "Nature Sprout", 4, 8)
                cap = int(pa.get("cap", 8))
                used = getattr(au, "_mon_total_buff", 0)
                add = min(int(pa.get("v1", 2)), cap - used)
                if add > 0:
                    st_other = _strongest([x for x in _living(eng, owner_side) if x is not au])
                    if st_other is not None:
                        st_other.atk += add; st_other.perm_atk_buff += add
                        st_other.max_def += add; st_other.deff += add; st_other.perm_def_buff += add
                        au._mon_total_buff = used + add

    # B. Enemy Burning Death observers on opp_side (#534 P2, #564 P2)
    if was_burning and not eng.done:
        for au in list(_living(eng, opp_side)):
            if eng.done or au.deff <= 0 or au.is_silenced():
                continue
            for pa in au.passives:
                k = str(pa.get("kind", ""))
                # #534 P2: Executioner's Furnace (+3 perm ATK, max +9 total, 1/Turn)
                if k == "mon_f_534_exec_furnace" and _once_turn(au, "534_furnace", eng.turn):
                    cap = int(pa.get("cap", 9))
                    used = getattr(au, "_mon_total_buff", 0)
                    add = min(int(pa.get("v1", 3)), cap - used)
                    if add > 0:
                        au.atk += add
                        au.perm_atk_buff += add
                        au._mon_total_buff = used + add
                # #564 P2: Warlord's Reckoning (Weaken -3 ATK all living enemies + draw 1, 1/Turn)
                elif k == "mon_f_564_warlord_reckoning" and _once_turn(au, "564_reckon", eng.turn):
                    for eu in _living(eng, owner_side):
                        if not eu.status_immune:
                            eng._apply_status(owner_side, eu, "weaken", int(pa.get("v1", 3)), source_side=opp_side)
                    eng._draw_card(opp_side)

    # === ICE ELEMENT-PATH ON-UNIT-DEATH ===
    # #948 P2: Shatterlight Blessing (when an Impaired enemy dies, 1/T)
    was_imp_dead = _is_impaired(u) or getattr(u, "_mon_was_impaired_death", False)
    if was_imp_dead and not eng.done:
        _mon_on_freeze_shatter(eng, opp_side)

    # #950 P2: Absolute-Zero Executioner (On Kill 1/T by #950 — combat or Active — of Impaired or ATK < Base enemy -> 8 face + Extra Draw 1)
    if killer_unit is not None and killer_unit.deff > 0 and killer_unit.owner == opp_side and not killer_unit.is_silenced() and not eng.done:
        if was_imp_dead or _is_weakened(u):
            for pa in killer_unit.passives:
                if pa.get("kind") == "mon_i_950_absolute_zero_executioner":
                    if _once_turn(killer_unit, "950_exec", eng.turn):
                        eng._damage_commander(owner_side, int(pa.get("face", 8)), source_side=opp_side)
                        eng._draw_card(opp_side, check_deckout=False)

    # === DARK ELEMENT-PATH ON-UNIT-DEATH ===
    was_dc_dead = _has_dark_curse(u) or getattr(u, "_mon_was_dark_cursed_death", False)
    if was_dc_dead and not eng.done:
        # #1132 P2: Carrion Curse-Feast (1/T -> strongest other Dark/any ally +3 temp ATK + Extra Draw 1)
        for au in list(_living(eng, opp_side)):
            if au.is_silenced() or eng.done:
                continue
            for pa in au.passives:
                if pa.get("kind") == "mon_d_1132_carrion_curse_feast" and _once_turn(au, "1132_feast", eng.turn):
                    others = [x for x in _living(eng, opp_side) if x is not au]
                    dk_o = [x for x in others if x.element == 6]
                    tgt = _strongest(dk_o) if dk_o else _strongest(others)
                    if tgt is not None:
                        tgt.temp_atk_buff += int(pa.get("atk", 3))
                    eng._draw_card(opp_side, check_deckout=False)
        # #1110 P1: Fallen Monolith's Pact (On Kill by #1110 of Dark-Cursed enemy, 1/T -> +8 HP + 8 face)
        if killer_unit is not None and killer_unit.deff > 0 and killer_unit.owner == opp_side and not killer_unit.is_silenced():
            for pa in killer_unit.passives:
                if pa.get("kind") == "mon_d_1110_fallen_monolith_pact" and _once_turn(killer_unit, "1110_pact", eng.turn):
                    eng._heal_commander_with_hooks(opp_side, int(pa.get("hp", 8)))
                    eng._damage_commander(owner_side, int(pa.get("face", 8)), source_side=opp_side)

    # === SAND ELEMENT-PATH ON-UNIT-DEATH (PRE-LETHAL SNAPSHOT STRICTLY!) ===
    was_wb_dead = bool(getattr(u, "_mon_was_wounded_bleed_death", False))
    if was_wb_dead and not eng.done:
        # #1435 P1: Desert Bone-Harvest (On enemy death from ANY source, 1/T -> +4 HP + +3 temp ATK Sand/any ally + Extra Draw 1)
        for au in list(_living(eng, opp_side)):
            if au.is_silenced() or eng.done:
                continue
            for pa in au.passives:
                if pa.get("kind") == "mon_s_1435_desert_bone_harvest" and _once_turn(au, "1435_harvest", eng.turn):
                    eng._heal_commander_with_hooks(opp_side, int(pa.get("hp", 4)))
                    others = [x for x in _living(eng, opp_side) if x is not au]
                    sand_o = [x for x in others if x.element == 9]
                    tgt = _strongest(sand_o) if sand_o else _strongest(others)
                    if tgt is not None:
                        tgt.temp_atk_buff += int(pa.get("atk", 3))
                    eng._draw_card(opp_side, check_deckout=False)
        # #1468 P2: Devour Wounded Prey (On Kill by #1468 combat or Active, 1/T -> +3 perm ATK cap +9 + 6 face)
        if killer_unit is not None and killer_unit.deff > 0 and killer_unit.owner == opp_side and not killer_unit.is_silenced():
            for pa in killer_unit.passives:
                if pa.get("kind") == "mon_s_1468_devour_wounded_prey" and _once_turn(killer_unit, "1468_devour", eng.turn):
                    used = getattr(killer_unit, "_mon_total_buff", 0)
                    cap = int(pa.get("cap", 9))
                    add = min(int(pa.get("v1", 3)), max(0, cap - used))
                    if add > 0:
                        killer_unit.atk += add; killer_unit.perm_atk_buff += add; killer_unit._mon_total_buff = used + add
                    eng._damage_commander(owner_side, int(pa.get("face", 6)), source_side=opp_side)
    from . import tribe_mechanics as _tr
    _tr.tr_on_unit_death(eng, owner_side, u, killer_side, killer_unit=killer_unit)


# =====================================================================
# 6. ACTIVE SKILL VALIDATION & EXECUTION (`mon_*`)
# =====================================================================
def mon_can_use_active(eng: Any, side: int, u: MonsterUnit, op: Dict[str, Any]) -> bool:
    k = str(op.get("kind", ""))
    opp_side = 1 - side
    if k == "mon_f_539_ember_cocoon":
        return "539_cocoon" not in getattr(u, "_mon_match", set())
    if k == "mon_w_637_seabed_cocoon":
        return "637_cocoon" not in getattr(u, "_mon_match", set())
    if k == "mon_n_726_colony_cocoon":
        return "726_cocoon" not in getattr(u, "_mon_match", set())
    if k == "mon_e_990_stone_cocoon":
        return "990_cocoon" not in getattr(u, "_mon_match", set())
    if k == "mon_i_937_cryo_chitin_cocoon":
        return "937_cocoon" not in getattr(u, "_mon_match", set())
    if k == "mon_el_798_static_chitin_cocoon":
        return "798_cocoon" not in getattr(u, "_mon_match", set())
    if k == "mon_d_1130_shadow_carapace_cocoon":
        return "1130_cocoon" not in getattr(u, "_mon_match", set())
    if k == "mon_l_1224_chrysalis_of_dawn":
        return "1224_cocoon" not in getattr(u, "_mon_match", set())
    if k == "mon_a_1369_sky_silk_cocoon":
        return "1369_cocoon" not in getattr(u, "_mon_match", set())
    if k == "mon_s_1409_gilded_sand_cocoon":
        return "1409_cocoon" not in getattr(u, "_mon_match", set())
    if k == "mon_f_564_ashen_link":
        return len(_living(eng, opp_side)) >= 2
    if k == "mon_f_564_formation_breaker":
        return any(eu.burn_turns > 0 for eu in _living(eng, opp_side))
    if k == "mon_w_612_ebb_recall":
        return any(au is not u and not au.is_barrier for au in _living(eng, side))
    return True


# =====================================================================
# 5b. WATER EVENT HOOKS (Extra Draw, Spell Cast, Enemy Bounce, Hit Leader)
# =====================================================================
def mon_on_extra_draw(eng: Any, side: int) -> None:
    if eng.done:
        return
    opp_side = 1 - side
    for u in list(_living(eng, side)):
        if eng.done or u.deff <= 0 or u.is_silenced():
            continue
        for pa in u.passives:
            k = str(pa.get("kind", ""))
            # #575 P1: Tidal Cave Echo (1/Turn: +3 HP + restore +2 DEF most wounded ally)
            if k == "mon_w_575_cave_echo" and _once_turn(u, "575_echo", eng.turn):
                eng._heal_commander_with_hooks(side, int(pa.get("hp", 3)))
                wounded = [au for au in _living(eng, side) if au.deff < au.max_def and au.anti_heal_turns <= 0]
                if wounded:
                    tgt = min(wounded, key=lambda x: (x.deff - x.max_def, x.slot))
                    tgt.heal_def(int(pa.get("v1", 2)))
            # #649 P1: Sunken Bone-Tide (1/Turn: +3/+3 perm to strongest other Water ally cap +9/+9 total + 5 face dmg)
            elif k == "mon_w_649_bone_tide" and _once_turn(u, "649_bone", eng.turn):
                cap = int(pa.get("cap", 9))
                used = getattr(u, "_mon_total_buff", 0)
                add = min(int(pa.get("v1", 3)), cap - used)
                if add > 0:
                    others = [au for au in _living(eng, side) if au is not u and not au.is_barrier]
                    w_others = [au for au in others if au.element == 1]
                    tgt = _strongest(w_others) if w_others else _strongest(others)
                    if tgt is not None:
                        tgt.atk += add
                        tgt.perm_atk_buff += add
                        tgt.max_def += add
                        tgt.deff += add
                        tgt.perm_def_buff += add
                        u._mon_total_buff = used + add
                eng._damage_commander(opp_side, int(pa.get("face", 5)), source_side=side)
    from . import tribe_mechanics as _tr
    _tr.tr_on_extra_draw(eng, side)


def mon_on_spell_cast(eng: Any, side: int) -> None:
    if eng.done:
        return
    p = eng.players[side]
    opp_side = 1 - side
    for u in list(_living(eng, side)):
        if eng.done or u.deff <= 0 or u.is_silenced():
            continue
        for pa in u.passives:
            k = str(pa.get("kind", ""))
            # #594 P1: Tide-Gate Spellblade (+3 temp ATK 1/Turn + arm face ping on combat attack)
            if k == "mon_w_594_tide_spellblade" and _once_turn(u, "594_spell", eng.turn):
                u.temp_atk_buff += int(pa.get("v1", 3))
                u._mon_594_spell_turn = eng.turn
            # #631 P1: Scribe's Flow (1/Turn: Weaken -2 ATK strongest enemy)
            elif k == "mon_w_631_scribes_flow" and _once_turn(u, "631_flow", eng.turn):
                st = _strongest(_living(eng, opp_side))
                if st is not None and not st.status_immune:
                    eng._apply_status(opp_side, st, "weaken", int(pa.get("v1", 2)), source_side=side)
            # #591 P1: High-Tide Foresight (1/Turn: hand < 6 -> draw 1 extra; else +3 temp ATK)
            elif k == "mon_w_591_high_tide" and _once_turn(u, "591_tide", eng.turn):
                if len(p.hand) < int(pa.get("cap", 6)):
                    eng._draw_card(side, check_deckout=False)
                else:
                    u.temp_atk_buff += int(pa.get("v1", 3))
    from . import tribe_mechanics as _tr
    _tr.tr_on_spell_cast(eng, side)


def mon_on_enemy_bounce(eng: Any, source_side: int) -> None:
    if eng.done:
        return
    for u in list(_living(eng, source_side)):
        if eng.done or u.deff <= 0 or u.is_silenced():
            continue
        for pa in u.passives:
            # #604 P1: Tidal Spear Thrust (1/Turn: +3 perm ATK, cap +9 total)
            if pa.get("kind") == "mon_w_604_tidal_spear" and _once_turn(u, "604_spear", eng.turn):
                cap = int(pa.get("cap", 9))
                used = getattr(u, "_mon_total_buff", 0)
                add = min(int(pa.get("v1", 3)), cap - used)
                if add > 0:
                    u.atk += add
                    u.perm_atk_buff += add
                    u._mon_total_buff = used + add


def mon_on_hit_leader(eng: Any, side: int, attacker: Optional[MonsterUnit]) -> None:
    if eng.done or attacker is None or attacker.deff <= 0 or attacker.is_silenced():
        return
    opp_side = 1 - side
    for pa in attacker.passives:
        k = str(pa.get("kind", ""))
        # #660 P1: Open-Tide Charger (direct combat damage to Commander -> draw 1 extra card 1/Turn)
        if k == "mon_w_660_open_charger" and _once_turn(attacker, "660_draw", eng.turn):
            eng._draw_card(side, check_deckout=False)
        # #594 P1: Tide-Gate Spellblade (if cast spell this turn -> 4 direct Commander dmg 1/Turn)
        elif k == "mon_w_594_tide_spellblade" and getattr(attacker, "_mon_594_spell_turn", -1) == eng.turn:
            if _once_turn(attacker, "594_face", eng.turn):
                eng._damage_commander(opp_side, int(pa.get("face", 4)), source_side=side)
        # === AIR ELEMENT-PATH ON-HIT-LEADER ===
        elif k == "mon_a_1301_wind_gate_dive" and _once_turn(attacker, "1301_hl", eng.turn):
            _apply_temp_def(attacker, int(pa.get("v1", 3)))
            wk = _weakest(_living(eng, opp_side))
            if wk is not None and not eng.done:
                eng._damage_unit(opp_side, wk, int(pa.get("v2", 3)), source_side=side, killer_unit=attacker)
        elif k == "mon_a_1288_raptor_high_dive" and _once_turn(attacker, "1288_hl", eng.turn):
            _apply_temp_def(attacker, int(pa.get("v2", 2)))
        elif k == "mon_a_1334_open_channel_breach" and _once_turn(attacker, "1334_hl", eng.turn):
            used = getattr(attacker, "_mon_total_buff", 0)
            cap = int(pa.get("cap", 6))
            add = min(int(pa.get("v1", 2)), max(0, cap - used))
            if add > 0:
                attacker.atk += add; attacker.perm_atk_buff += add; attacker._mon_total_buff = used + add
            eng._damage_commander(opp_side, int(pa.get("face", 3)), source_side=side)
        elif k == "mon_a_1323_open_lane_momentum" and _once_turn(attacker, "1323_hl", eng.turn):
            used = getattr(attacker, "_mon_total_buff", 0)
            cap = int(pa.get("cap", 9))
            add = min(int(pa.get("v1", 3)), max(0, cap - used))
            if add > 0:
                attacker.atk += add; attacker.perm_atk_buff += add; attacker._mon_total_buff = used + add
            _restore_def(eng, side, attacker, int(pa.get("v2", 4)))
    from . import tribe_mechanics as _tr
    _tr.tr_on_hit_leader(eng, side, attacker)


def mon_execute_active(eng: Any, side: int, u: MonsterUnit, op: Dict[str, Any], target_slot: int = -1) -> None:
    k = str(op.get("kind", ""))
    p = eng.players[side]
    opp_side = 1 - side
    opp = eng.players[opp_side]
    eng._dmg_cause = "ability"

    def pick_enemy() -> Optional[MonsterUnit]:
        return eng._pick_ability_enemy(side, target_slot)

    # #473 A1: Ember Carapace Sting
    if k == "mon_f_473_carapace_sting":
        _apply_temp_def(u, int(op.get("v1", 4)))
        eu = _opp_unit(eng, opp_side, u.slot)
        if eu is not None:
            _apply_burn(eng, opp_side, eu, int(op.get("v2", 4)), int(op.get("dur", 2)), side)

    # #489 A1: Scorchfang Pounce
    elif k == "mon_f_489_scorchfang":
        t = pick_enemy()
        if t is not None:
            dmg = int(op.get("v2", 11)) if t.burn_turns > 0 else int(op.get("v1", 6))
            eng._damage_unit(opp_side, t, dmg, source_side=side, killer_unit=u)
        else:
            eng._damage_commander(opp_side, int(op.get("v1", 6)), source_side=side)

    # #510 A1: Shaman's Cinder Ward
    elif k == "mon_f_510_cinder_ward":
        u.taunt = True
        u._mon_temp_taunt = True
        burning = _sort_strongest([eu for eu in _living(eng, opp_side) if eu.burn_turns > 0])
        for tgt in burning[: int(op.get("cap", 3))]:
            if not eng.done and tgt.deff > 0:
                eng._damage_unit(opp_side, tgt, int(op.get("v1", 3)), source_side=side, killer_unit=u, is_aoe=True)

    # #472 A1: Spark-Arrow Volley
    elif k == "mon_f_472_spark_arrow":
        t = pick_enemy()
        if t is not None:
            _apply_burn(eng, opp_side, t, int(op.get("v1", 5)), int(op.get("dur", 2)), side)
        ally = _weakest(_living(eng, side))
        if ally is not None:
            _apply_temp_def(ally, int(op.get("v2", 5)))

    # #514 A1: Ashen Shroud Hex
    elif k == "mon_f_514_ashen_shroud":
        t = pick_enemy()
        if t is not None:
            dur = int(op.get("dur", 2))
            _apply_burn(eng, opp_side, t, int(op.get("v1", 6)), dur, side)
            if not t.status_immune:
                t.anti_heal_turns = max(t.anti_heal_turns, dur)

    # #529 A1: Cinder Gore
    elif k == "mon_f_529_cinder_gore":
        t = _weakest([eu for eu in _living(eng, opp_side) if not eu.ability_immune])
        if t is not None:
            dmg = int(op.get("v2", 12)) if (t.burn_turns > 0 or t.deff < t.max_def) else int(op.get("v1", 8))
            eng._damage_unit(opp_side, t, dmg, source_side=side, killer_unit=u)
        else:
            eng._damage_commander(opp_side, int(op.get("v1", 8)), source_side=side)

    # #548 A1: Ash Siphon
    elif k == "mon_f_548_ash_siphon":
        if any(eu.burn_turns > 0 for eu in _living(eng, opp_side)):
            eng._draw_card(side)
            allies = [au for au in _living(eng, side) if not au.is_barrier]
            best = _strongest(allies)
            if best is not None:
                best.temp_atk_buff += int(op.get("v1", 3))
        else:
            wk = _weakest(_living(eng, opp_side))
            if wk is not None:
                _apply_burn(eng, opp_side, wk, int(op.get("burn", 4)), int(op.get("dur", 2)), side)

    # #471 A1: Solar Flare Extension
    elif k == "mon_f_471_flare_extend":
        burning = [eu for eu in _living(eng, opp_side) if eu.burn_turns > 0]
        if burning:
            for eu in burning:
                _extend_burn_direct(eu, int(op.get("v1", 1)), int(op.get("cap", 4)))
        else:
            st = _strongest(_living(eng, opp_side))
            if st is not None:
                _apply_burn(eng, opp_side, st, int(op.get("burn", 6)), int(op.get("dur", 2)), side)

    # #498 A1: Molten Slag Volley (Split Damage left-to-right remainder)
    elif k == "mon_f_498_slag_volley":
        burning = sorted([eu for eu in _living(eng, opp_side) if eu.burn_turns > 0], key=lambda x: x.slot)
        if burning:
            total = int(op.get("v1", 9))
            n = len(burning)
            base_d = total // n
            rem = total % n
            for idx, eu in enumerate(burning):
                if eng.done or eu.deff <= 0:
                    continue
                d = base_d + (1 if idx < rem else 0)
                if d > 0:
                    eng._damage_unit(opp_side, eu, d, source_side=side, killer_unit=u, is_aoe=True)
        else:
            t = pick_enemy()
            if t is not None:
                eng._damage_unit(opp_side, t, int(op.get("v2", 7)), source_side=side, killer_unit=u)
                if t.deff > 0:
                    _apply_burn(eng, opp_side, t, int(op.get("burn", 5)), int(op.get("dur", 2)), side)

    # #508 A1: Hellfire Coup de Grace (Execute <= 12 DEF if Burning, bypasses Undying per Law #41)
    elif k == "mon_f_508_hellfire_exec":
        t = pick_enemy()
        if t is not None:
            if t.burn_turns > 0 and t.deff <= int(op.get("exec_below", 12)):
                t._mon_was_burning_death = True
                eng._destroy_unit(opp_side, t, killer_side=side, killer_unit=u, cause="ability")
            else:
                eng._damage_unit(opp_side, t, int(op.get("v1", 10)), source_side=side, killer_unit=u)
        else:
            eng._damage_commander(opp_side, int(op.get("v1", 10)), source_side=side)

    # #539 A1: Ember Cocoon (Insect Only, 1/Match, Law #38)
    elif k == "mon_f_539_ember_cocoon":
        if _once_match(u, "539_cocoon"):
            u.cocoon_turns = 1
            u._mon_cocoon_pending = True

    # #567 A1: Rift Ember Purge
    elif k == "mon_f_567_rift_purge":
        allies = _living(eng, side)
        # Prefer an ally with a negative status
        cleansed = False
        for au in allies:
            if _cleanse_one_negative(au):
                cleansed = True
                break
        if cleansed:
            st = _strongest(_living(eng, opp_side))
            if st is not None:
                _apply_burn(eng, opp_side, st, int(op.get("v1", 6)), int(op.get("dur", 2)), side)

    # #475 A1: Searing Stampede
    elif k == "mon_f_475_stampede":
        eu = _opp_unit(eng, opp_side, u.slot)
        if eu is not None:
            was_b = eu.burn_turns > 0
            eng._damage_unit(opp_side, eu, int(op.get("v1", 9)), source_side=side, killer_unit=u)
            if was_b and not eng.done:
                eng._damage_commander(opp_side, int(op.get("v2", 5)), source_side=side)
        else:
            eng._damage_commander(opp_side, int(op.get("empty_dmg", 8)), source_side=side)

    # #475 A2: Predator's Blaze
    elif k == "mon_f_475_predator_blaze":
        t = pick_enemy()
        if t is not None and not t.status_immune:
            t.vulnerable_turns = max(t.vulnerable_turns, int(op.get("dur", 1)))
        u.temp_atk_buff += int(op.get("v1", 4))

    # #522 A1: Tri-Headed Inferno
    elif k == "mon_f_522_tri_inferno":
        targets = _sort_strongest(_living(eng, opp_side))[: int(op.get("cap", 3))]
        for tgt in targets:
            if eng.done or tgt.deff <= 0:
                continue
            was_b = tgt.burn_turns > 0
            dmg = int(op.get("v1", 5)) + (int(op.get("v2", 3)) if was_b else 0)
            if was_b:
                _strip_one_positive_buff(tgt)
            eng._damage_unit(opp_side, tgt, dmg, source_side=side, killer_unit=u, is_aoe=True)

    # #534 A1: Blazing Chain Cleave
    elif k == "mon_f_534_chain_cleave":
        t = pick_enemy()
        if t is not None:
            tslot = t.slot
            adj = _adj_units(eng, opp_side, tslot)
            main_d = int(op.get("v2", 14)) if (t.rooted > 0 or t.burn_turns > 0) else int(op.get("v1", 10))
            eng._damage_unit(opp_side, t, main_d, source_side=side, killer_unit=u)
            for au in adj:
                if not eng.done and au.deff > 0:
                    eng._damage_unit(opp_side, au, int(op.get("splash", 5)), source_side=side, killer_unit=u, is_aoe=True)

    # #541 A1: Headless Reckoning
    elif k == "mon_f_541_headless_reckoning":
        burning = [eu for eu in _living(eng, opp_side) if eu.burn_turns > 0 and not eu.ability_immune]
        if burning:
            tgt = _strongest(burning)
            if tgt is not None:
                eng._damage_unit(opp_side, tgt, int(op.get("v1", 9)), source_side=side, killer_unit=u)
                if tgt.deff <= 0 and not eng.done:
                    eng._heal_commander_with_hooks(side, int(op.get("hp", 6)))
                    _cleanse_one_negative(u)
        else:
            wk = _weakest([eu for eu in _living(eng, opp_side) if not eu.ability_immune])
            if wk is not None:
                eng._damage_unit(opp_side, wk, int(op.get("v2", 7)), source_side=side, killer_unit=u)

    # #504 A1: Refracted Ignition
    elif k == "mon_f_504_refracted_ignite":
        ens = _sort_strongest(_living(eng, opp_side))
        if any(eu.burn_turns > 0 for eu in ens):
            non_b = [eu for eu in ens if eu.burn_turns <= 0][:2]
            for tgt in non_b:
                _apply_burn(eng, opp_side, tgt, int(op.get("v1", 6)), int(op.get("dur", 2)), side)
        else:
            for tgt in ens[:2]:
                _apply_burn(eng, opp_side, tgt, int(op.get("v2", 5)), int(op.get("dur", 2)), side)

    # #562 A1: Stellar Eclipse Lock
    elif k == "mon_f_562_eclipse_lock":
        burning = [eu for eu in _living(eng, opp_side) if eu.burn_turns > 0]
        if burning:
            tgt = _strongest(burning)
            if tgt is not None and not tgt.status_immune:
                eng._apply_status(opp_side, tgt, "silence", 1, source_side=side)
            opp.locked_mana_next = min(3, opp.locked_mana_next + int(op.get("lock", 1)))
        else:
            st = _strongest(_living(eng, opp_side))
            if st is not None:
                _apply_burn(eng, opp_side, st, int(op.get("v1", 6)), int(op.get("dur", 2)), side)
                if not st.status_immune:
                    st.skill_locked_turns = max(getattr(st, "skill_locked_turns", 0), 1)

    # #484 A1: Ritual of Twin Comets (snapshot was_burning BEFORE 7 AoE)
    elif k == "mon_f_484_twin_comets":
        ens = _living(eng, opp_side)
        snap = [(eu, eu.burn_turns > 0) for eu in ens]
        face_total = 0
        face_cap = int(op.get("cap", 12))
        face_per = int(op.get("face", 3))
        for eu, was_b in snap:
            if eng.done or eu.deff <= 0:
                continue
            eng._damage_unit(opp_side, eu, int(op.get("v1", 7)), source_side=side, killer_unit=u, is_aoe=True)
            if was_b:
                face_total = min(face_cap, face_total + face_per)
            elif eu.deff > 0:
                _apply_burn(eng, opp_side, eu, int(op.get("burn", 6)), int(op.get("dur", 2)), side)
        if face_total > 0 and not eng.done:
            eng._damage_commander(opp_side, face_total, source_side=side)

    # #564 A1: Ashen Fate Link (Shared Pain 1T + Burn 6x2 on 2 strongest enemies)
    elif k == "mon_f_564_ashen_link":
        top2 = _sort_strongest(_living(eng, opp_side))[:2]
        if len(top2) == 2:
            a, b = top2[0], top2[1]
            if not a.status_immune and not b.status_immune:
                a.shared_pain_turns = max(a.shared_pain_turns, 1)
                a.fate_link_slot = b.slot
                b.shared_pain_turns = max(b.shared_pain_turns, 1)
                b.fate_link_slot = a.slot
            _apply_burn(eng, opp_side, a, int(op.get("v1", 6)), int(op.get("dur", 2)), side)
            _apply_burn(eng, opp_side, b, int(op.get("v1", 6)), int(op.get("dur", 2)), side)

    # #564 A2: Formation Breaker (push if adj empty, Strip All Buffs, 8 fire dmg)
    elif k == "mon_f_564_formation_breaker":
        burning = [eu for eu in _living(eng, opp_side) if eu.burn_turns > 0]
        tgt = _strongest(burning)
        if tgt is not None:
            if tgt.rooted <= 0:
                for nsl in (tgt.slot - 1, tgt.slot + 1):
                    if 0 <= nsl < BOARD_SLOTS and opp.board[nsl] is None and opp.lane_locked_turns[nsl] <= 0:
                        opp.board[tgt.slot] = None
                        tgt.slot = nsl
                        opp.board[nsl] = tgt
                        break
            _strip_all_positive_buffs(tgt)
            eng._damage_unit(opp_side, tgt, int(op.get("v1", 8)), source_side=side, killer_unit=u)

    # #506 A1: Cataclysmic Ignition (snapshot was_burning before clearing Burn, 14 dmg + 4/unit face cap 16)
    elif k == "mon_f_506_cataclysm_ignite":
        burning = [eu for eu in _living(eng, opp_side) if eu.burn_turns > 0]
        face_total = 0
        face_cap = int(op.get("cap", 16))
        face_per = int(op.get("face", 4))
        for eu in burning:
            eu._mon_was_burning_death = True
            eu.burn = 0
            eu.burn_turns = 0
        for eu in burning:
            if eng.done or eu.deff <= 0:
                continue
            eng._damage_unit(opp_side, eu, int(op.get("v1", 14)), source_side=side, killer_unit=u, is_aoe=True)
            face_total = min(face_cap, face_total + face_per)
        if face_total > 0 and not eng.done:
            eng._damage_commander(opp_side, face_total, source_side=side)

    # #506 A2: Howl of the Inferno (+5 temp ATK all Fire allies + Burn 6x2 all living enemies)
    elif k == "mon_f_506_inferno_howl":
        for au in _living(eng, side):
            if au.element == 0 and not au.is_barrier:
                au.temp_atk_buff += int(op.get("v1", 5))
        for eu in _living(eng, opp_side):
            _apply_burn(eng, opp_side, eu, int(op.get("burn", 6)), int(op.get("dur", 2)), side)

    # #543 A1: Molten Lance Charge (Taunt until start of next turn + check Burning before 12 dmg + Disarm 1T)
    elif k == "mon_f_543_molten_lance":
        u.taunt = True
        u._mon_temp_taunt = True
        st = _strongest(_living(eng, opp_side))
        if st is not None:
            was_b = st.burn_turns > 0
            eng._damage_unit(opp_side, st, int(op.get("v1", 12)), source_side=side, killer_unit=u)
            if was_b and st.deff > 0 and not st.status_immune:
                st.disarm_turns = max(st.disarm_turns, int(op.get("dur", 1)))

    # #543 A2: Blazing Cavalry Rally (+12 HP, +10 self DEF restore, top-2 other allies +4 ATK / +6 temp DEF)
    elif k == "mon_f_543_cavalry_rally":
        eng._heal_commander_with_hooks(side, int(op.get("hp", 12)))
        if u.anti_heal_turns <= 0:
            u.heal_def(int(op.get("self_def", 10)))
        others = [au for au in _living(eng, side) if au is not u and not au.is_barrier]
        others.sort(key=lambda x: (-x.atk, x.slot))
        for au in others[:2]:
            au.temp_atk_buff += int(op.get("atk", 4))
            _apply_temp_def(au, int(op.get("deff", 6)))

    # =====================================================================
    # WATER ELEMENT-PATH ACTIVE SKILLS (`mon_w_*`)
    # =====================================================================
    # #575 A1: Hydro Sonar Pulse
    elif k == "mon_w_575_hydro_sonar":
        ally = _weakest(_living(eng, side))
        if ally is not None:
            _apply_temp_def(ally, int(op.get("v1", 3)))
        if (p.mana + p.temp_mana) >= 1:
            eng._heal_commander_with_hooks(side, int(op.get("hp", 4)))

    # #604 A1: Riptide Knockback
    elif k == "mon_w_604_riptide_knockback":
        eu = _opp_unit(eng, opp_side, u.slot)
        if eu is not None:
            eng._damage_unit(opp_side, eu, int(op.get("v1", 6)), source_side=side, killer_unit=u)
            if eu.deff > 0 and eu.deff <= int(op.get("cap", 12)) and not eu.is_barrier and eu.rooted <= 0:
                _bounce_enemy(eng, side, opp_side, eu)

    # #616 A1: Undertow Mana Siphon (check locked Mana BEFORE applying new lock)
    elif k == "mon_w_616_mana_siphon":
        had_lock = opp.locked_mana_next > 0
        t = pick_enemy()
        dmg = int(op.get("v2", 11)) if had_lock else int(op.get("v1", 7))
        if t is not None:
            eng._damage_unit(opp_side, t, dmg, source_side=side, killer_unit=u)
        else:
            eng._damage_commander(opp_side, dmg, source_side=side)
        opp.locked_mana_next = min(3, opp.locked_mana_next + int(op.get("lock", 1)))

    # #631 A1: Tidal Formation Swap
    elif k == "mon_w_631_formation_swap":
        elig = [eu for eu in _living(eng, opp_side) if eu.rooted <= 0]
        if len(elig) >= 2:
            st = _strongest(elig)
            wk = _weakest([e for e in elig if e is not st])
            if st is not None and wk is not None:
                s1, s2 = st.slot, wk.slot
                opp.board[s1], opp.board[s2] = wk, st
                st.slot, wk.slot = s2, s1
                if not st.status_immune:
                    st.skill_locked_turns = max(getattr(st, "skill_locked_turns", 0), int(op.get("dur", 1)))
        else:
            st = _strongest(_living(eng, opp_side))
            if st is not None:
                eng._damage_unit(opp_side, st, int(op.get("v1", 6)), source_side=side, killer_unit=u)
                if st.deff > 0 and not st.status_immune:
                    st.skill_locked_turns = max(getattr(st, "skill_locked_turns", 0), int(op.get("dur", 1)))

    # #596 A1: Tentacle Whirlpool
    elif k == "mon_w_596_whirlpool":
        dmg = int(op.get("v2", 7)) if len(p.hand) >= 5 else int(op.get("v1", 5))
        wk_v = int(op.get("weaken", 3))
        for sl in (u.slot - 1, u.slot, u.slot + 1):
            eu = _opp_unit(eng, opp_side, sl)
            if eu is not None and not eng.done:
                eng._damage_unit(opp_side, eu, dmg, source_side=side, killer_unit=u, is_aoe=True)
                if eu.deff > 0 and not eu.status_immune:
                    eng._apply_status(opp_side, eu, "weaken", wk_v, source_side=side)

    # #603 A1: Purifying Surge
    elif k == "mon_w_603_purifying_surge":
        cleansed = 0
        if _cleanse_one_negative(u):
            cleansed += 1
        others = [au for au in _living(eng, side) if au is not u]
        for au in sorted(others, key=lambda x: (x.deff, x.slot)):
            if _cleanse_one_negative(au):
                cleansed += 1
                break
        dmg = min(int(op.get("cap", 12)), int(op.get("v1", 6)) + cleansed * int(op.get("v2", 3)))
        st = _strongest(_living(eng, opp_side))
        if st is not None:
            eng._damage_unit(opp_side, st, dmg, source_side=side, killer_unit=u)

    # #608 A1: Riptide Cleaver
    elif k == "mon_w_608_riptide_cleaver":
        t = pick_enemy()
        if t is not None:
            cond = (len(opp.hand) < 4) or (t.deff > u.deff)
            dmg = int(op.get("v2", 13)) if cond else int(op.get("v1", 9))
            eng._damage_unit(opp_side, t, dmg, source_side=side, killer_unit=u)
        else:
            eng._damage_commander(opp_side, int(op.get("v1", 9)), source_side=side)

    # #612 A1: Tidal Colossus Surge
    elif k == "mon_w_612_colossus_surge":
        if len(p.hand) >= 4:
            u.double_strike_temp = True
        else:
            u.temp_atk_buff += int(op.get("v1", 4))

    # #612 A2: Tactical Ebb-Recall (one-time -1 Mana discount, min 1, non-stacking)
    elif k == "mon_w_612_ebb_recall":
        others = [au for au in _living(eng, side) if au is not u and not au.is_barrier and not au.is_token and au.card_id > 0]
        if others:
            tgt = _weakest(others)
            if tgt is not None:
                p.board[tgt.slot] = None
                if len(p.hand) < 10:
                    pre_len = len(p.hand)
                    p.add_to_hand(tgt.card_id, drawn_turn=eng.turn)
                    if len(p.hand) > pre_len:
                        p.hand[-1].cost_mod = min(p.hand[-1].cost_mod, -int(op.get("disc", 1)))
        eng._heal_commander_with_hooks(side, int(op.get("hp", 6)))

    # #618 A1: Monsoon Dive
    elif k == "mon_w_618_monsoon_dive":
        eu = _opp_unit(eng, opp_side, u.slot)
        if eu is not None:
            adj = _adj_units(eng, opp_side, eu.slot)
            _strip_one_positive_buff(eu)
            eng._damage_unit(opp_side, eu, int(op.get("v1", 7)), source_side=side, killer_unit=u)
            for au in adj:
                if not eng.done and au.deff > 0:
                    eng._damage_unit(opp_side, au, int(op.get("splash", 4)), source_side=side, killer_unit=u, is_aoe=True)

    # #624 A1: Abyssal Banish Recall
    elif k == "mon_w_624_banish_recall":
        cands = [eu for eu in _living(eng, opp_side) if not eu.is_barrier and eu.mana <= int(op.get("cap", 4)) and not eu.ability_immune]
        t = _strongest(cands) if cands else pick_enemy()
        if t is not None:
            eng._damage_unit(opp_side, t, int(op.get("v1", 7)), source_side=side, killer_unit=u)
            if t.deff > 0 and not t.is_barrier and t.mana <= int(op.get("cap", 4)) and t.rooted <= 0:
                _bounce_enemy(eng, side, opp_side, t)

    # #589 A1: Mist-Fang Drain
    elif k == "mon_w_589_mist_fang":
        t = pick_enemy()
        if t is not None:
            bonus_heal = (t.poison > 0 or t.deff < t.max_def)
            eng._damage_unit(opp_side, t, int(op.get("v1", 9)), source_side=side, killer_unit=u)
            if t.deff > 0 and not t.status_immune:
                t.anti_heal_turns = max(t.anti_heal_turns, int(op.get("dur", 2)))
            if bonus_heal:
                eng._heal_commander_with_hooks(side, int(op.get("hp", 5)))

    # #589 A2: Tidal Bat Ambush
    elif k == "mon_w_589_bat_ambush":
        u.stealth = True
        u.stealth_turns = max(u.stealth_turns, int(op.get("dur", 2)))
        u._mon_stealth_ambush_ready = True
        wk2 = sorted(_living(eng, opp_side), key=lambda x: (x.deff, x.atk, x.slot))[:2]
        for tgt in wk2:
            if not eng.done and tgt.deff > 0:
                eng._damage_unit(opp_side, tgt, int(op.get("v1", 6)), source_side=side, killer_unit=u, is_aoe=True)

    # #591 A1: Deluge of Knowledge (min(17, 5 + 2*H))
    elif k == "mon_w_591_deluge_knowledge":
        h = len(p.hand)
        dmg = min(int(op.get("cap", 17)), int(op.get("v1", 5)) + int(op.get("v2", 2)) * h)
        st = _strongest(_living(eng, opp_side))
        if st is not None:
            eng._damage_unit(opp_side, st, dmg, source_side=side, killer_unit=u)

    # #629 A1: Nullify Essence (Silence 1T + Strip 1 + 6 dmg)
    elif k == "mon_w_629_nullify_essence":
        t = pick_enemy()
        if t is not None:
            if not t.status_immune:
                eng._apply_status(opp_side, t, "silence", int(op.get("dur", 1)), source_side=side)
            _strip_one_positive_buff(t)
            eng._damage_unit(opp_side, t, int(op.get("v1", 6)), source_side=side, killer_unit=u)

    # #637 A1: Seabed Cocoon (Insect Only, 1/Match, Law #38)
    elif k == "mon_w_637_seabed_cocoon":
        if _once_match(u, "637_cocoon"):
            u.cocoon_turns = 1
            u._mon_637_cocoon_pending = True

    # #658 A1: Sovereign Tide-Wall
    elif k == "mon_w_658_tide_wall":
        eng._heal_commander_with_hooks(side, int(op.get("hp", 10)))
        if u.anti_heal_turns <= 0:
            u.heal_def(int(op.get("self_def", 8)))
        if len(p.hand) >= 5:
            for au in _living(eng, side):
                if au is not u:
                    _apply_temp_def(au, int(op.get("v1", 4)))

    # #660 A1: Phantom Wave-Lance (10 or 15 if opp locked Mana OR fewer cards)
    elif k == "mon_w_660_wave_lance":
        cond = (opp.locked_mana_next > 0) or (len(opp.hand) < len(p.hand))
        dmg = int(op.get("v2", 15)) if cond else int(op.get("v1", 10))
        st = _strongest(_living(eng, opp_side))
        if st is not None:
            eng._damage_unit(opp_side, st, dmg, source_side=side, killer_unit=u)

    # #660 A2: Twin-Tide Rally
    elif k == "mon_w_660_twin_rally":
        for au in _living(eng, side):
            if au.element == 1 and not au.is_barrier:
                au.temp_atk_buff += int(op.get("v1", 4))
                _cleanse_one_negative(au)

    # #615 A1: Great Eclipse Ebb ((1) Bounce weakest <=5 non-Barrier non-Rooted, (2) Mana Burn 4, (3) 6 AoE)
    elif k == "mon_w_615_eclipse_ebb":
        elig = [eu for eu in _living(eng, opp_side) if not eu.is_barrier and eu.mana <= int(op.get("cap", 5)) and eu.rooted <= 0]
        if elig:
            _bounce_enemy(eng, side, opp_side, _weakest(elig))
        opp.mana_burn_turns = max(opp.mana_burn_turns, 1)
        opp.mana_burn_dmg = max(opp.mana_burn_dmg, int(op.get("v2", 4)))
        for eu in list(_living(eng, opp_side)):
            if not eng.done and eu.deff > 0:
                eng._damage_unit(opp_side, eu, int(op.get("v1", 6)), source_side=side, killer_unit=u, is_aoe=True)

    # #655 A1: Leviathan Tidal Crush (Taunt + min(20, floor(35% DEF)) to strongest + half to top 3 others)
    elif k == "mon_w_655_leviathan_crush":
        u.taunt = True
        u._mon_temp_taunt = True
        main_d = min(int(op.get("cap", 20)), (u.deff * int(op.get("pct", 35))) // 100)
        splash_d = main_d // 2
        ens = _sort_strongest(_living(eng, opp_side))
        if ens:
            main_t = ens[0]
            others = ens[1:4]
            if main_d > 0:
                eng._damage_unit(opp_side, main_t, main_d, source_side=side, killer_unit=u)
            for ot in others:
                if not eng.done and ot.deff > 0 and splash_d > 0:
                    eng._damage_unit(opp_side, ot, splash_d, source_side=side, killer_unit=u, is_aoe=True)

    # #650 A1: Cambrian Bulwark Slam (min(22, floor(50% DEF)) + kill -> +2 temp Mana)
    elif k == "mon_w_650_bulwark_slam":
        t = pick_enemy()
        dmg = min(int(op.get("cap", 22)), (u.deff * int(op.get("pct", 50))) // 100)
        if t is not None and dmg > 0:
            eng._damage_unit(opp_side, t, dmg, source_side=side, killer_unit=u)
            if t.deff <= 0:
                p.temp_mana += int(op.get("mana", 2))

    # #650 A2: Broodmother's Deluge (+14 HP, Cleanse All all allies, +5 temp DEF all allies)
    elif k == "mon_w_650_brood_deluge":
        eng._heal_commander_with_hooks(side, int(op.get("hp", 14)))
        for au in _living(eng, side):
            _cleanse_all_negative(au)
            _apply_temp_def(au, int(op.get("v1", 5)))

    # #651 A1: Abyssal Prism Shatter (snapshot H & hand advantage -> min(26, 12+2H) + min(14, 2H) face + Execute <=10)
    elif k == "mon_w_651_prism_shatter":
        h = len(p.hand)
        had_adv = h > len(opp.hand)
        dmg = min(int(op.get("cap", 26)), int(op.get("v1", 12)) + int(op.get("v2", 2)) * h)
        face = min(int(op.get("face", 14)), 2 * h)
        st = _strongest(_living(eng, opp_side))
        if st is not None:
            eng._damage_unit(opp_side, st, dmg, source_side=side, killer_unit=u)
            if had_adv and st.deff > 0 and st.deff <= int(op.get("exec_below", 10)) and not eng.done:
                eng._destroy_unit(opp_side, st, killer_side=side, killer_unit=u, cause="ability")
        if face > 0 and not eng.done:
            eng._damage_commander(opp_side, face, source_side=side)

    # =====================================================================
    # NATURE ELEMENT-PATH ACTIVE SKILLS (`mon_n_*`)
    # =====================================================================
    # #674 A1: Wither-Root Claw
    elif k == "mon_n_674_wither_claw":
        t = pick_enemy()
        if t is not None:
            dmg = int(op.get("v2", 10)) if (t.rooted > 0 or t.poison > 0) else int(op.get("v1", 6))
            eng._damage_unit(opp_side, t, dmg, source_side=side, killer_unit=u)
        else:
            eng._damage_commander(opp_side, int(op.get("v1", 6)), source_side=side)

    # #696 A1: Silk-Root Snare
    elif k == "mon_n_696_silk_snare":
        _apply_temp_def(u, int(op.get("v1", 4)))
        eu = _opp_unit(eng, opp_side, u.slot)
        if eu is not None and not eu.status_immune:
            eng._apply_status(opp_side, eu, "root", int(op.get("dur", 1)), source_side=side)

    # #713 A1: Eclipse Vine Bind
    elif k == "mon_n_713_vine_bind":
        st = _strongest(_living(eng, opp_side))
        if st is not None:
            if not st.status_immune:
                eng._apply_status(opp_side, st, "root", 1, source_side=side)
                st.anti_heal_turns = max(st.anti_heal_turns, int(op.get("dur", 2)))
            eng._damage_unit(opp_side, st, int(op.get("v1", 5)), source_side=side, killer_unit=u)

    # #720 A1: Mark of Rot (6 dmg FIRST, THEN Vulnerable 1T)
    elif k == "mon_n_720_mark_of_rot":
        t = pick_enemy()
        if t is not None:
            eng._damage_unit(opp_side, t, int(op.get("v1", 6)), source_side=side, killer_unit=u)
            if t.deff > 0 and not t.status_immune:
                t.vulnerable_turns = max(t.vulnerable_turns, int(op.get("dur", 1)))

    # #688 A1: Plague-Hoof Cleave (snapshot Poison first, 7 main + 4 adj, if Poisoned -> Contagion 2x3 to adj)
    elif k == "mon_n_688_plague_cleave":
        t = pick_enemy()
        if t is not None:
            was_p = t.poison > 0
            adj = _adj_units(eng, opp_side, t.slot)
            eng._damage_unit(opp_side, t, int(op.get("v1", 7)), source_side=side, killer_unit=u)
            for au in adj:
                if not eng.done and au.deff > 0:
                    eng._damage_unit(opp_side, au, int(op.get("splash", 4)), source_side=side, killer_unit=u, is_aoe=True)
                    if was_p and au.deff > 0:
                        _apply_contagion(eng, opp_side, au, int(op.get("dur", 3)), side)

    # #705 A1: Bramble Quake (snapshot top 2 & Root status -> Root both -> pre-Rooted takes 7 dmg + Strip 1)
    elif k == "mon_n_705_bramble_quake":
        top2 = _sort_strongest(_living(eng, opp_side))[:2]
        snap = [(tgt, tgt.rooted > 0) for tgt in top2]
        for tgt, was_r in snap:
            if eng.done or tgt.deff <= 0:
                continue
            if not tgt.status_immune:
                eng._apply_status(opp_side, tgt, "root", int(op.get("dur", 1)), source_side=side)
            if was_r:
                _strip_one_positive_buff(tgt)
                eng._damage_unit(opp_side, tgt, int(op.get("v1", 7)), source_side=side, killer_unit=u, is_aoe=True)

    # #719 A1: Lush Algal Bloom (+4 DEF restore to injured Nature allies -> ONLY those actually restored >0 AND at Max DEF get +2/+2 perm cap +6/+6 per ally)
    elif k == "mon_n_719_algal_bloom":
        cap = int(op.get("cap", 6))
        for au in list(_living(eng, side)):
            if au.element == 2 and au.deff < au.max_def and au.anti_heal_turns <= 0:
                h_amt = _restore_def(eng, side, au, int(op.get("v1", 4)))
                if h_amt > 0 and au.deff >= au.max_def:
                    used = getattr(au, "_mon_719_bloom_used", 0)
                    add = min(int(op.get("v2", 2)), cap - used)
                    if add > 0:
                        au.atk += add; au.perm_atk_buff += add
                        au.max_def += add; au.deff += add; au.perm_def_buff += add
                        au._mon_719_bloom_used = used + add

    # #730 A1: Canopy Bulwark (Taunt + all tokens +4 temp DEF + weakest non-token other ally +4 temp DEF)
    elif k == "mon_n_730_canopy_bulwark":
        u.taunt = True
        u._mon_temp_taunt = True
        amt = int(op.get("v1", 4))
        for au in _living(eng, side):
            if au.is_token:
                _apply_temp_def(au, amt)
        non_tok = [au for au in _living(eng, side) if au is not u and not au.is_token]
        wk = _weakest(non_tok)
        if wk is not None:
            _apply_temp_def(wk, amt)

    # #770 A1: Marsh Vitality (+7 HP + restore +5 DEF self and weakest injured adjacent ally)
    elif k == "mon_n_770_marsh_vitality":
        eng._heal_commander_with_hooks(side, int(op.get("hp", 7)))
        _restore_def(eng, side, u, int(op.get("v1", 5)))
        adj_w = [au for au in _adj_units(eng, side, u.slot) if au.deff < au.max_def and au.anti_heal_turns <= 0]
        wk = _weakest(adj_w)
        if wk is not None:
            _restore_def(eng, side, wk, int(op.get("v1", 5)))

    # #694 A1: Thorn-Duelist Riposte (Taunt + Reflect 35% until next turn + 6 or 10 dmg to opposite enemy)
    elif k == "mon_n_694_thorn_riposte":
        u.taunt = True
        u._mon_temp_taunt = True
        u._mon_694_reflect_pct = int(op.get("pct", 35))
        eu = _opp_unit(eng, opp_side, u.slot)
        if eu is not None:
            dmg = int(op.get("v2", 10)) if (eu.rooted > 0 or eu.poison > 0) else int(op.get("v1", 6))
            eng._damage_unit(opp_side, eu, dmg, source_side=side, killer_unit=u)

    # #726 A1: Colony Cocoon (Insect Only, 1/Match, Law #38)
    elif k == "mon_n_726_colony_cocoon":
        if _once_match(u, "726_cocoon"):
            u.cocoon_turns = 1
            u._mon_726_cocoon_pending = True

    # #736 A1: Burrow Bramble Eruption (snapshot Root/Poison -> 6 AoE + 4 bonus if Rooted/Poisoned)
    elif k == "mon_n_736_bramble_eruption":
        ens = _living(eng, opp_side)
        snap = [(eu, eu.rooted > 0 or eu.poison > 0) for eu in ens]
        for eu, bon in snap:
            if not eng.done and eu.deff > 0:
                dmg = int(op.get("v1", 6)) + (int(op.get("v2", 4)) if bon else 0)
                eng._damage_unit(opp_side, eu, dmg, source_side=side, killer_unit=u, is_aoe=True)

    # #748 A1: Jungle Devour (Execute (!Barrier && Cost<=3 && DEF<=14) || (!Barrier && Poisoned && DEF<=16) -> +3/+6 perm cap +6/+12; else 9 dmg weakest)
    elif k == "mon_n_748_jungle_devour":
        cands = [
            eu for eu in _living(eng, opp_side)
            if not eu.is_barrier and not eu.ability_immune and (
                (eu.mana <= 3 and eu.deff <= 14) or (eu.poison > 0 and eu.deff <= 16)
            )
        ]
        if cands:
            tgt = _strongest(cands)
            if tgt is not None:
                eng._destroy_unit(opp_side, tgt, killer_side=side, killer_unit=u, cause="ability")
                cap = int(op.get("cap", 6))
                used = getattr(u, "_mon_total_buff", 0)
                add_a = min(int(op.get("atk", 3)), cap - used)
                if add_a > 0:
                    add_d = add_a * 2
                    u.atk += add_a; u.perm_atk_buff += add_a
                    u.max_def += add_d; u.deff += add_d; u.perm_def_buff += add_d
                    u._mon_total_buff = used + add_a
        else:
            wk = _weakest([eu for eu in _living(eng, opp_side) if not eu.ability_immune])
            if wk is not None:
                eng._damage_unit(opp_side, wk, int(op.get("v1", 9)), source_side=side, killer_unit=u)

    # #752 A1: Twin-Fang Contagion (8 dmg + Poison 3 + Contagion 2x3)
    elif k == "mon_n_752_twin_fang":
        t = pick_enemy()
        if t is not None:
            eng._damage_unit(opp_side, t, int(op.get("v1", 8)), source_side=side, killer_unit=u)
            if t.deff > 0:
                _apply_poison(eng, opp_side, t, 3, side)
                _apply_contagion(eng, opp_side, t, int(op.get("dur", 3)), side)

    # #752 A2: Spore-Burst Detonation (5 once to Poisoned/Contagion, 9 if BOTH; do NOT remove)
    elif k == "mon_n_752_spore_burst":
        for eu in list(_living(eng, opp_side)):
            if eng.done or eu.deff <= 0:
                continue
            has_p = eu.poison > 0
            has_c = eu.contagion_turns > 0
            if has_p or has_c:
                dmg = int(op.get("v2", 9)) if (has_p and has_c) else int(op.get("v1", 5))
                eng._damage_unit(opp_side, eu, dmg, source_side=side, killer_unit=u, is_aoe=True)

    # #734 A1: Spore-Puppet Treason (direct Commander dmg = min(18, atk) of strongest Poisoned/Contagion enemy; else 9 dmg + Poison 3)
    elif k == "mon_n_734_spore_treason":
        aff = [eu for eu in _living(eng, opp_side) if eu.poison > 0 or eu.contagion_turns > 0]
        if aff:
            st = _strongest(aff)
            if st is not None:
                fd = min(int(op.get("cap", 18)), max(1, st.atk))
                eng._damage_commander(opp_side, fd, source_side=side)
        else:
            st = _strongest(_living(eng, opp_side))
            if st is not None:
                eng._damage_unit(opp_side, st, int(op.get("v1", 9)), source_side=side, killer_unit=u)
                if st.deff > 0:
                    _apply_poison(eng, opp_side, st, 3, side)

    # #753 A1: Living Canopy Mirror (+5 DEF restore all injured allies; >=4 living allies -> Status Immune 1T top 2 allies)
    elif k == "mon_n_753_canopy_mirror":
        for au in list(_living(eng, side)):
            if au.deff < au.max_def:
                _restore_def(eng, side, au, int(op.get("v1", 5)))
        allies = _living(eng, side)
        if len(allies) >= 4:
            for top_a in _sort_strongest(allies)[:2]:
                top_a.status_immune_turns = max(top_a.status_immune_turns, 1)

    # #739 A1: Venomous Essence Siphon (Weaken -3 strongest + gain +3 perm ATK cap +9 + 8 dmg + Anti-Heal 2T)
    elif k == "mon_n_739_venom_siphon":
        st = _strongest(_living(eng, opp_side))
        if st is not None:
            if not st.status_immune:
                eng._apply_status(opp_side, st, "weaken", int(op.get("v2", 3)), source_side=side)
                st.anti_heal_turns = max(st.anti_heal_turns, int(op.get("dur", 2)))
            cap = int(op.get("cap", 9))
            used = getattr(u, "_mon_total_buff", 0)
            add = min(int(op.get("v2", 3)), cap - used)
            if add > 0:
                u.atk += add; u.perm_atk_buff += add
                u._mon_total_buff = used + add
            eng._damage_unit(opp_side, st, int(op.get("v1", 8)), source_side=side, killer_unit=u)

    # #762 A1: Pandemic Execute (check (Poisoned && Contagion) || (Poisoned && DEF<=14) BEFORE hit -> Execute + restore +8 DEF once; else 12 dmg)
    elif k == "mon_n_762_pandemic_exec":
        t = pick_enemy()
        if t is not None:
            do_exec = (t.poison > 0 and t.contagion_turns > 0) or (t.poison > 0 and t.deff <= int(op.get("exec_below", 14)))
            if do_exec:
                eng._destroy_unit(opp_side, t, killer_side=side, killer_unit=u, cause="ability")
                _restore_def(eng, side, u, int(op.get("v2", 8)))
            else:
                eng._damage_unit(opp_side, t, int(op.get("v1", 12)), source_side=side, killer_unit=u)

    # #762 A2: Pandemic Surge (snapshot Poisoned first -> Poison top 3 non-Poisoned; 8 dmg to pre-Poisoned)
    elif k == "mon_n_762_pandemic_surge":
        ens = _living(eng, opp_side)
        pre_p = [eu for eu in ens if eu.poison > 0]
        non_p = _sort_strongest([eu for eu in ens if eu.poison <= 0])[: int(op.get("cap", 3))]
        for tgt in non_p:
            _apply_poison(eng, opp_side, tgt, 3, side)
        for tgt in pre_p:
            if not eng.done and tgt.deff > 0:
                eng._damage_unit(opp_side, tgt, int(op.get("v1", 8)), source_side=side, killer_unit=u, is_aoe=True)

    # #744 A1: Rite of the World-Tree (snapshot A -> min(26,10+3A) + min(14,2A) face -> +5 DEF all injured -> 1 Sprout)
    elif k == "mon_n_744_world_tree":
        a_cnt = len(_living(eng, side))
        dmg = min(int(op.get("cap", 26)), int(op.get("v1", 10)) + int(op.get("v2", 3)) * a_cnt)
        face = min(int(op.get("face", 14)), 2 * a_cnt)
        st = _strongest(_living(eng, opp_side))
        if st is not None:
            eng._damage_unit(opp_side, st, dmg, source_side=side, killer_unit=u)
        if face > 0 and not eng.done:
            eng._damage_commander(opp_side, face, source_side=side)
        for au in list(_living(eng, side)):
            if au.deff < au.max_def:
                _restore_def(eng, side, au, int(op.get("self_def", 5)))
        _spawn_nature_token(eng, side, "Nature Sprout", 4, 8)

    # #767 A1: Swarm Assault (snapshot A -> min(14, 4+2A) to top 2 enemies + Silence 1T strongest)
    elif k == "mon_n_767_swarm_assault":
        a_cnt = len(_living(eng, side))
        dmg = min(int(op.get("cap", 14)), int(op.get("v1", 4)) + int(op.get("v2", 2)) * a_cnt)
        top2 = _sort_strongest(_living(eng, opp_side))[:2]
        for idx, tgt in enumerate(top2):
            if not eng.done and tgt.deff > 0:
                eng._damage_unit(opp_side, tgt, dmg, source_side=side, killer_unit=u, is_aoe=True)
                if idx == 0 and tgt.deff > 0 and not tgt.status_immune:
                    eng._apply_status(opp_side, tgt, "silence", int(op.get("dur", 1)), source_side=side)

    # #767 A2: Great Overgrowth Awakening (spawn up to 2 Sprouts FIRST -> all living allies +3/+4 temp & +6 DEF restore)
    elif k == "mon_n_767_great_awakening":
        _spawn_nature_token(eng, side, "Nature Sprout", 4, 8)
        _spawn_nature_token(eng, side, "Nature Sprout", 4, 8)
        for au in list(_living(eng, side)):
            au.temp_atk_buff += int(op.get("atk", 3))
            _apply_temp_def(au, int(op.get("deff", 4)))
            _restore_def(eng, side, au, int(op.get("v1", 6)))

    # =====================================================================
    # EARTH ELEMENT-PATH ACTIVE SKILLS (`mon_e_*`)
    # =====================================================================
    # #986 A1: Crag-Fang Slam (min(11, floor(50% DEF)))
    elif k == "mon_e_986_crag_slam":
        t = pick_enemy()
        dmg = min(int(op.get("cap", 11)), (u.deff * int(op.get("pct", 50))) // 100)
        if t is not None and dmg > 0:
            eng._damage_unit(opp_side, t, dmg, source_side=side, killer_unit=u)
        elif dmg > 0:
            eng._damage_commander(opp_side, dmg, source_side=side)

    # #996 A1: Basilisk Stone-Lock (4 dmg opposite + lock leftmost empty lane; else Weaken -3 opposite)
    elif k == "mon_e_996_stone_lock":
        eu = _opp_unit(eng, opp_side, u.slot)
        if eu is not None:
            eng._damage_unit(opp_side, eu, int(op.get("v1", 4)), source_side=side, killer_unit=u)
        locked = _lock_leftmost_empty_lane(eng, opp_side, int(op.get("dur", 1)))
        if not locked and eu is not None and eu.deff > 0 and not eu.status_immune:
            eng._apply_status(opp_side, eu, "weaken", int(op.get("v2", 3)), source_side=side)

    # #997 A1: Gargoyle Impact (read opp DEF -> +3 temp DEF -> compare after buff -> 5 or 8 dmg)
    elif k == "mon_e_997_gargoyle_impact":
        eu = _opp_unit(eng, opp_side, u.slot)
        opp_def_before = eu.deff if eu is not None else -1
        _apply_temp_def(u, int(op.get("self_def", 3)))
        if eu is not None:
            dmg = int(op.get("v2", 8)) if u.deff > opp_def_before else int(op.get("v1", 5))
            eng._damage_unit(opp_side, eu, dmg, source_side=side, killer_unit=u)

    # #990 A1: Chitin Armor-Crack (8 or 12 if Barrier OR Taunt OR DR)
    elif k == "mon_e_990_armor_crack":
        t = pick_enemy()
        if t is not None:
            bon = t.is_barrier or t.taunt or _has_dr(eng, opp_side, t)
            dmg = int(op.get("v2", 12)) if bon else int(op.get("v1", 8))
            eng._damage_unit(opp_side, t, dmg, source_side=side, killer_unit=u)
        else:
            eng._damage_commander(opp_side, int(op.get("v1", 8)), source_side=side)

    # #990 A2: Stone-Shell Cocoon (Insect Only, 1/Match, Law #38)
    elif k == "mon_e_990_stone_cocoon":
        if _once_match(u, "990_cocoon"):
            u.cocoon_turns = 1
            u._mon_990_cocoon_pending = True

    # #1010 A1: Tectonic Pin (Disarm 1T + 5 dmg opposite; if empty -> Weaken -3 strongest enemy)
    elif k == "mon_e_1010_tectonic_pin":
        eu = _opp_unit(eng, opp_side, u.slot)
        if eu is not None:
            if not eu.status_immune:
                eu.disarm_turns = max(eu.disarm_turns, int(op.get("dur", 1)))
            eng._damage_unit(opp_side, eu, int(op.get("v1", 5)), source_side=side, killer_unit=u)
        else:
            st = _strongest(_living(eng, opp_side))
            if st is not None and not st.status_immune:
                eng._apply_status(opp_side, st, "weaken", int(op.get("v2", 3)), source_side=side)

    # #1014 A1: Sarcophagus Slam (6 dmg to opp & Slot ± 1 even if opp empty; Strip 1 on opp if present)
    elif k == "mon_e_1014_sarcophagus_slam":
        eu = _opp_unit(eng, opp_side, u.slot)
        if eu is not None:
            _strip_one_positive_buff(eu)
        for sl in (u.slot - 1, u.slot, u.slot + 1):
            tgt = _opp_unit(eng, opp_side, sl)
            if tgt is not None and not eng.done:
                eng._damage_unit(opp_side, tgt, int(op.get("v1", 6)), source_side=side, killer_unit=u, is_aoe=True)

    # #1023 A1: Shell-Cracker Ambush (8 or 12 to weakest if Frozen Lane OR Wounded; kill -> +4 temp DEF)
    elif k == "mon_e_1023_shell_cracker":
        wk = _weakest([eu for eu in _living(eng, opp_side) if not eu.ability_immune])
        if wk is not None:
            bon = _has_frozen_lane(eng, opp_side) or (wk.deff < wk.max_def)
            dmg = int(op.get("v2", 12)) if bon else int(op.get("v1", 8))
            eng._damage_unit(opp_side, wk, dmg, source_side=side, killer_unit=u)
            if wk.deff <= 0:
                _apply_temp_def(u, int(op.get("self_def", 4)))

    # #998 A1: Seismic Dirge (if empty unlocked lane -> lock leftmost & 6 dmg top 2; else 8 dmg top 2)
    elif k == "mon_e_998_seismic_dirge":
        locked = _lock_leftmost_empty_lane(eng, opp_side, int(op.get("dur", 1)))
        dmg = int(op.get("v1", 6)) if locked else int(op.get("v2", 8))
        for tgt in _sort_strongest(_living(eng, opp_side))[:2]:
            if not eng.done and tgt.deff > 0:
                eng._damage_unit(opp_side, tgt, dmg, source_side=side, killer_unit=u, is_aoe=True)

    # #1011 A1: Gravitic Crush (min(14, floor(45% DEF)) + Weaken -3)
    elif k == "mon_e_1011_gravitic_crush":
        t = pick_enemy()
        dmg = min(int(op.get("cap", 14)), (u.deff * int(op.get("pct", 45))) // 100)
        if t is not None:
            if dmg > 0:
                eng._damage_unit(opp_side, t, dmg, source_side=side, killer_unit=u)
            if t.deff > 0 and not t.status_immune:
                eng._apply_status(opp_side, t, "weaken", int(op.get("v1", 3)), source_side=side)

    # #1029 A1: Crag-Talon Dive (6 dmg + Disarm 1T opposite; if empty -> +6 temp DEF self)
    elif k == "mon_e_1029_crag_dive":
        eu = _opp_unit(eng, opp_side, u.slot)
        if eu is not None:
            if not eu.status_immune:
                eu.disarm_turns = max(eu.disarm_turns, int(op.get("dur", 1)))
            eng._damage_unit(opp_side, eu, int(op.get("v1", 6)), source_side=side, killer_unit=u)
        else:
            _apply_temp_def(u, int(op.get("self_def", 6)))

    # #1033 A1: Obsidian Tempering (strongest other Earth/any ally +4 temp DEF -> +ATK = min(6, floor(20% DEF after)))
    elif k == "mon_e_1033_obsidian_temper":
        others = [au for au in _living(eng, side) if au is not u and not au.is_barrier]
        e_others = [au for au in others if au.element == 5]
        tgt = _strongest(e_others) if e_others else _strongest(others)
        if tgt is not None:
            _apply_temp_def(tgt, int(op.get("v1", 4)))
            add_atk = min(int(op.get("cap", 6)), (tgt.deff * int(op.get("pct", 20))) // 100)
            tgt.temp_atk_buff += add_atk

    # #1046 A1: Anvil Rally (self & strongest adj ally DR 3 until next turn + 5 dmg strongest enemy)
    elif k == "mon_e_1046_anvil_rally":
        dr_v = int(op.get("dr", 3))
        u._mon_temp_dr = max(getattr(u, "_mon_temp_dr", 0), dr_v)
        st_adj = _strongest(_adj_units(eng, side, u.slot))
        if st_adj is not None:
            st_adj._mon_temp_dr = max(getattr(st_adj, "_mon_temp_dr", 0), dr_v)
        st = _strongest(_living(eng, opp_side))
        if st is not None:
            eng._damage_unit(opp_side, st, int(op.get("v1", 5)), source_side=side, killer_unit=u)

    # #971 A1: Rift-Stone Execute (10 dmg; if Weakened && DEF <= 14 before hit -> Execute bypassing Undying)
    elif k == "mon_e_971_rift_exec":
        t = pick_enemy()
        if t is not None:
            if _is_weakened(t) and t.deff <= int(op.get("exec_below", 14)):
                eng._destroy_unit(opp_side, t, killer_side=side, killer_unit=u, cause="ability")
            else:
                eng._damage_unit(opp_side, t, int(op.get("v1", 10)), source_side=side, killer_unit=u)

    # #1052 A1: Monolith Wave (7 dmg top 3 enemies + Strip 1 from strongest)
    elif k == "mon_e_1052_monolith_wave":
        top3 = _sort_strongest(_living(eng, opp_side))[: int(op.get("cap", 3))]
        for idx, tgt in enumerate(top3):
            if not eng.done and tgt.deff > 0:
                if idx == 0:
                    _strip_one_positive_buff(tgt)
                eng._damage_unit(opp_side, tgt, int(op.get("v1", 7)), source_side=side, killer_unit=u, is_aoe=True)

    # #1052 A2: Sovereign Stone-Lance (min(18, floor(55% DEF BEFORE buff)) to strongest + +5 temp DEF self)
    elif k == "mon_e_1052_stone_lance":
        dmg = min(int(op.get("cap", 18)), (u.deff * int(op.get("pct", 55))) // 100)
        st = _strongest(_living(eng, opp_side))
        if st is not None and dmg > 0:
            eng._damage_unit(opp_side, st, dmg, source_side=side, killer_unit=u)
        _apply_temp_def(u, int(op.get("self_def", 5)))

    # #1053 A1: Basalt Fortress (Taunt + Cap 12 until next turn + restore +6 DEF)
    elif k == "mon_e_1053_basalt_fortress":
        u.taunt = True
        u._mon_temp_taunt = True
        u._mon_temp_cap = int(op.get("cap", 12))
        _restore_def(eng, side, u, int(op.get("self_def", 6)))

    # #1053 A2: Colossus Tremor Slam (min(18, floor(40% DEF)) to strongest + 5 to all others)
    elif k == "mon_e_1053_tremor_slam":
        main_d = min(int(op.get("cap", 18)), (u.deff * int(op.get("pct", 40))) // 100)
        ens = _sort_strongest(_living(eng, opp_side))
        if ens:
            main_t = ens[0]
            others = ens[1:]
            if main_d > 0:
                eng._damage_unit(opp_side, main_t, main_d, source_side=side, killer_unit=u)
            for ot in others:
                if not eng.done and ot.deff > 0:
                    eng._damage_unit(opp_side, ot, int(op.get("v1", 5)), source_side=side, killer_unit=u, is_aoe=True)

    # #977 A1: Ribcage Tremor (DR 3 until next turn + min(14, floor(30% DEF)) to opp & Slot ± 1)
    elif k == "mon_e_977_ribcage_tremor":
        u._mon_temp_dr = max(getattr(u, "_mon_temp_dr", 0), int(op.get("dr", 3)))
        dmg = min(int(op.get("cap", 14)), (u.deff * int(op.get("pct", 30))) // 100)
        if dmg > 0:
            for sl in (u.slot - 1, u.slot, u.slot + 1):
                tgt = _opp_unit(eng, opp_side, sl)
                if tgt is not None and not eng.done:
                    eng._damage_unit(opp_side, tgt, dmg, source_side=side, killer_unit=u, is_aoe=True)

    # #1051 A1: Portal Shatter (check Barrier/Taunt/DR/DEF>=25 BEFORE hit -> Strip All + 15 dmg; else 11 dmg)
    elif k == "mon_e_1051_portal_shatter":
        t = pick_enemy()
        if t is not None:
            bon = t.is_barrier or t.taunt or _has_dr(eng, opp_side, t) or (t.deff >= 25)
            if bon:
                _strip_all_positive_buffs(t)
                eng._damage_unit(opp_side, t, int(op.get("v2", 15)), source_side=side, killer_unit=u)
            else:
                eng._damage_unit(opp_side, t, int(op.get("v1", 11)), source_side=side, killer_unit=u)

    # #1051 A2: Chronostone Ambush (8 dmg weakest + 6 face; kill -> +6 DEF restore + Stealth 1T)
    elif k == "mon_e_1051_chronostone":
        wk = _weakest([eu for eu in _living(eng, opp_side) if not eu.ability_immune])
        killed = False
        if wk is not None:
            eng._damage_unit(opp_side, wk, int(op.get("v1", 8)), source_side=side, killer_unit=u)
            killed = wk.deff <= 0
        if not eng.done:
            eng._damage_commander(opp_side, int(op.get("face", 6)), source_side=side)
        if killed and u.deff > 0:
            _restore_def(eng, side, u, int(op.get("self_def", 6)))
            u.stealth = True
            u.stealth_turns = max(u.stealth_turns, 1)

    # #1038 A1: Boulder Cataclysm (lock leftmost empty lane if any -> 7 dmg top 3 + Skill Lock 1T strongest)
    elif k == "mon_e_1038_boulder_cataclysm":
        _lock_leftmost_empty_lane(eng, opp_side, int(op.get("dur", 1)))
        top3 = _sort_strongest(_living(eng, opp_side))[: int(op.get("cap", 3))]
        for idx, tgt in enumerate(top3):
            if not eng.done and tgt.deff > 0:
                eng._damage_unit(opp_side, tgt, int(op.get("v1", 7)), source_side=side, killer_unit=u, is_aoe=True)
                if idx == 0 and tgt.deff > 0 and not tgt.status_immune:
                    tgt.skill_locked_turns = max(getattr(tgt, "skill_locked_turns", 0), int(op.get("dur", 1)))

    # #1065 A1: Iron Phalanx Command (all other Earth allies +5 temp DEF & +3 temp ATK + self +8 DEF restore)
    elif k == "mon_e_1065_iron_phalanx":
        for au in _living(eng, side):
            if au is not u and au.element == 5:
                _apply_temp_def(au, int(op.get("deff", 5)))
                if not au.is_barrier:
                    au.temp_atk_buff += int(op.get("atk", 3))
        _restore_def(eng, side, u, int(op.get("self_def", 8)))

    # #1065 A2: Monolith Breaker (min(16, floor(35% DEF)) to top 2 + Weaken -3 to both)
    elif k == "mon_e_1065_monolith_breaker":
        dmg = min(int(op.get("cap", 16)), (u.deff * int(op.get("pct", 35))) // 100)
        for tgt in _sort_strongest(_living(eng, opp_side))[:2]:
            if not eng.done and tgt.deff > 0:
                if dmg > 0:
                    eng._damage_unit(opp_side, tgt, dmg, source_side=side, killer_unit=u, is_aoe=True)
                if tgt.deff > 0 and not tgt.status_immune:
                    eng._apply_status(opp_side, tgt, "weaken", int(op.get("v1", 3)), source_side=side)

    # =====================================================================

    # #1030 A1: Tectonic Plate Collapse (lock up to 2 lanes -> L = total locked -> min(16, 8+3L) AoE + min(12, 4L) face + Disarm 1T strongest)
    elif k == "mon_e_1030_plate_collapse":
        _lock_leftmost_empty_lane(eng, opp_side, int(op.get("dur", 1)))
        _lock_leftmost_empty_lane(eng, opp_side, int(op.get("dur", 1)))
        l_cnt = _count_frozen_lanes(eng, opp_side)
        dmg = min(int(op.get("cap", 16)), int(op.get("v1", 8)) + int(op.get("v2", 3)) * l_cnt)
        face = min(int(op.get("face", 12)), 4 * l_cnt)
        ens = _sort_strongest(_living(eng, opp_side))
        for idx, tgt in enumerate(ens):
            if not eng.done and tgt.deff > 0:
                eng._damage_unit(opp_side, tgt, dmg, source_side=side, killer_unit=u, is_aoe=True)
                if idx == 0 and tgt.deff > 0 and not tgt.status_immune:
                    tgt.disarm_turns = max(tgt.disarm_turns, int(op.get("dur", 1)))
        if face > 0 and not eng.done:
            eng._damage_commander(opp_side, face, source_side=side)

    # #1050 A1: Seismic Devour Slam (min(22, floor(45% DEF)) to strongest; if survives with DEF <= 10 -> Execute bypassing Undying)
    elif k == "mon_e_1050_seismic_devour":
        st = _strongest(_living(eng, opp_side))
        if st is not None:
            dmg = min(int(op.get("cap", 22)), (u.deff * int(op.get("pct", 45))) // 100)
            if dmg > 0:
                eng._damage_unit(opp_side, st, dmg, source_side=side, killer_unit=u)
            if st.deff > 0 and st.deff <= int(op.get("exec_below", 10)) and not eng.done:
                eng._destroy_unit(opp_side, st, killer_side=side, killer_unit=u, cause="ability")

    # #1050 A2: Great Tectonic Upheaval (+10 DEF restore self, +10 HP -> min(15, floor(30% DEF after)) AoE + Weaken -3 all)
    elif k == "mon_e_1050_great_upheaval":
        _restore_def(eng, side, u, int(op.get("self_def", 10)))
        eng._heal_commander_with_hooks(side, int(op.get("hp", 10)))
        dmg = min(int(op.get("cap", 15)), (u.deff * int(op.get("pct", 30))) // 100)
        for tgt in list(_living(eng, opp_side)):
            if not eng.done and tgt.deff > 0:
                if dmg > 0:
                    eng._damage_unit(opp_side, tgt, dmg, source_side=side, killer_unit=u, is_aoe=True)
                if tgt.deff > 0 and not tgt.status_immune:
                    eng._apply_status(opp_side, tgt, "weaken", int(op.get("v1", 3)), source_side=side)

    # =====================================================================
    # ICE ELEMENT-PATH ACTIVE SKILLS (20 ACTIVES — STAGES 1, 2, 3)
    # =====================================================================

    # #899 A1: Gelid Carapace (+4 temp DEF + Disarm 1T opposite; if opp empty restore +4 missing DEF)
    elif k == "mon_i_899_gelid_carapace":
        _apply_temp_def(u, int(op.get("v1", 4)))
        opp_u = _opp_unit(eng, opp_side, u.slot)
        if opp_u is not None:
            if not opp_u.status_immune:
                eng._apply_status(opp_side, opp_u, "disarm", int(op.get("dur", 1)), source_side=side)
        else:
            _restore_def(eng, side, u, int(op.get("v1", 4)))

    # #907 A1: Frost-Tip Volley (4 dmg or 7 if Frozen/Disarmed/Asleep + +2 temp ATK strongest other Ice/any ally)
    elif k == "mon_i_907_frost_tip_volley":
        t = pick_enemy()
        if t is not None:
            dmg = int(op.get("v2", 7)) if _is_ice_trigger_impaired(t) else int(op.get("v1", 4))
            eng._damage_unit(opp_side, t, dmg, source_side=side, killer_unit=u)
        others = [au for au in _living(eng, side) if au is not u]
        ice_o = [au for au in others if au.element == 4]
        ally = _strongest(ice_o) if ice_o else _strongest(others)
        if ally is not None:
            ally.temp_atk_buff += int(op.get("atk", 2))

    # #884 A1: Glacial Starlight (Cleanse 1 afflicted ally + +3 temp ATK strongest ally; else Extra Draw 1 + +3 temp ATK)
    elif k == "mon_i_884_glacial_starlight":
        cleansed = False
        for au in _sort_strongest(_living(eng, side)):
            if _cleanse_one_negative(au):
                cleansed = True
                break
        if not cleansed:
            eng._draw_card(side, check_deckout=False)
        st_a = _strongest(_living(eng, side))
        if st_a is not None:
            st_a.temp_atk_buff += int(op.get("atk", 3))

    # #913 A1: Glacial Shatter (7 dmg; if pre-Frozen -> Shatter Freeze, 13 dmg + 3 splash to Slot +- 1)
    elif k == "mon_i_913_glacial_shatter":
        t = pick_enemy()
        if t is not None:
            tslot = t.slot
            if t.frozen > 0:
                _shatter_freeze(eng, side, t)
                eng._damage_unit(opp_side, t, int(op.get("v2", 13)), source_side=side, killer_unit=u)
                for adj_sl in (tslot - 1, tslot + 1):
                    adj_e = _opp_unit(eng, opp_side, adj_sl)
                    if adj_e is not None and not eng.done:
                        eng._damage_unit(opp_side, adj_e, int(op.get("splash", 3)), source_side=side, killer_unit=u, is_aoe=True)
            else:
                eng._damage_unit(opp_side, t, int(op.get("v1", 7)), source_side=side, killer_unit=u)

    # #916 A1: Rime-Mantis Cleave (snapshot -> 6 dmg opp & Slot +- 1, +3 = 9 to pre-Frozen/Disarmed/Asleep)
    elif k == "mon_i_916_rime_mantis_cleave":
        base_d = int(op.get("v1", 6))
        bon_d = int(op.get("v2", 3))
        snaps = []
        for sl in (u.slot - 1, u.slot, u.slot + 1):
            eu = _opp_unit(eng, opp_side, sl)
            if eu is not None:
                snaps.append((eu, _is_ice_trigger_impaired(eu)))
        for eu, is_imp in snaps:
            if eu.deff > 0 and not eng.done:
                if is_imp:
                    eu._mon_was_impaired_death = True
                eng._damage_unit(opp_side, eu, base_d + (bon_d if is_imp else 0), source_side=side, killer_unit=u, is_aoe=True)
                if eu.deff > 0:
                    eu._mon_was_impaired_death = False

    # #906 A1: Psychic Frost-Echo (5 dmg up to 3 strongest Asleep/Skill-Locked/Disarmed; else Skill Lock 1T strongest + +5 temp DEF)
    elif k == "mon_i_906_psychic_frost_echo":
        qual = _sort_strongest([eu for eu in _living(eng, opp_side) if eu.sleep_turns > 0 or eu.skill_locked_turns > 0 or eu.disarm_turns > 0])
        if qual:
            for eu in qual[:3]:
                if eu.deff > 0 and not eng.done:
                    eu._mon_was_impaired_death = True
                    eng._damage_unit(opp_side, eu, int(op.get("v1", 5)), source_side=side, killer_unit=u, is_aoe=True)
                    if eu.deff > 0:
                        eu._mon_was_impaired_death = False
        else:
            valid = [eu for eu in _living(eng, opp_side) if not eu.status_immune]
            st = _strongest(valid)
            if st is not None:
                eng._apply_status(opp_side, st, "skill_lock", int(op.get("dur", 1)), source_side=side)
            _apply_temp_def(u, int(op.get("v2", 5)))

    # #918 A1: Glacial Sonic Dive (8 dmg; if ATK < Base or Impaired before hit -> 12 dmg + restore +4 DEF self)
    elif k == "mon_i_918_glacial_sonic_dive":
        t = pick_enemy()
        if t is not None:
            cond = _is_weakened(t) or _is_impaired(t)
            if cond:
                t._mon_was_impaired_death = _is_impaired(t)
            eng._damage_unit(opp_side, t, int(op.get("v2", 12)) if cond else int(op.get("v1", 8)), source_side=side, killer_unit=u)
            if t.deff > 0:
                t._mon_was_impaired_death = False
            if cond:
                _restore_def(eng, side, u, int(op.get("v3", 4)))

    # #920 A1: Rime Reap (7 dmg 2 weakest; pre-Frozen Shattered for +5 = 12)
    elif k == "mon_i_920_rime_reap":
        wks = sorted(_living(eng, opp_side), key=lambda x: (x.atk, x.deff, x.slot))[:2]
        snaps = [(eu, eu.frozen > 0) for eu in wks]
        for eu, was_f in snaps:
            if eu.deff > 0 and not eng.done:
                if was_f:
                    _shatter_freeze(eng, side, eu)
                eng._damage_unit(opp_side, eu, int(op.get("v1", 7)) + (int(op.get("v2", 5)) if was_f else 0), source_side=side, killer_unit=u, is_aoe=True)

    # #922 A1: Cryo-Shell Bash (6 dmg opp/strongest + Disarm 1T or Freeze 1T if pre-Weakened)
    elif k == "mon_i_922_cryo_shell_bash":
        t = _opp_unit(eng, opp_side, u.slot) or _strongest(_living(eng, opp_side))
        if t is not None:
            was_wk = _is_weakened(t)
            eng._damage_unit(opp_side, t, int(op.get("v1", 6)), source_side=side, killer_unit=u)
            if t.deff > 0 and not t.status_immune:
                eng._apply_status(opp_side, t, "freeze" if was_wk else "disarm", int(op.get("dur", 1)), source_side=side)

    # #937 A1: Cryo-Chitin Cocoon (Insect Only, 1/Match, Law #38)
    elif k == "mon_i_937_cryo_chitin_cocoon":
        if _once_match(u, "937_cocoon"):
            u.cocoon_turns = max(u.cocoon_turns, 1)
            u._mon_937_cocoon_pending = True

    # #938 A1: Glacial Decree (Weaken -3 ATK 1T top 2; if Ice Arena active restore +6 DEF self + 4 dmg both)
    elif k == "mon_i_938_glacial_decree":
        top2 = _sort_strongest(_living(eng, opp_side))[:2]
        ice_on = (getattr(eng, "env_id", -1) == 4)
        for eu in top2:
            if eu.deff > 0 and not eu.status_immune:
                eng._apply_status(opp_side, eu, "weaken", int(op.get("v1", 3)), source_side=side)
            if ice_on and eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, int(op.get("v3", 4)), source_side=side, killer_unit=u, is_aoe=True)
        if ice_on:
            _restore_def(eng, side, u, int(op.get("v2", 6)))

    # #948 A1: Starfrost Mend (+7 HP + top 2 Ice/any allies +3 temp ATK)
    elif k == "mon_i_948_starfrost_mend":
        eng._heal_commander_with_hooks(side, int(op.get("hp", 7)))
        all_a = _living(eng, side)
        ice_a = _sort_strongest([au for au in all_a if au.element == 4])
        picks = ice_a[:2] if len(ice_a) >= 2 else (ice_a + [x for x in _sort_strongest(all_a) if x not in ice_a])[:2]
        for au in picks:
            au.temp_atk_buff += int(op.get("atk", 3))

    # #873 A1: Abyssal Rime Breath (7 dmg top 3 + Weaken -2 ATK 1T)
    elif k == "mon_i_873_abyssal_rime_breath":
        for eu in _sort_strongest(_living(eng, opp_side))[:3]:
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, int(op.get("v1", 7)), source_side=side, killer_unit=u, is_aoe=True)
                if eu.deff > 0 and not eu.status_immune:
                    eng._apply_status(opp_side, eu, "weaken", int(op.get("v2", 2)), source_side=side)

    # #873 A2: Leviathan Shatter (10 dmg strongest; if pre-Frozen -> Shatter Freeze, 16 dmg + 5 AoE all other enemies)
    elif k == "mon_i_873_leviathan_shatter":
        st = _strongest(_living(eng, opp_side))
        if st is not None:
            if st.frozen > 0:
                _shatter_freeze(eng, side, st)
                others = [eu for eu in _living(eng, opp_side) if eu is not st]
                eng._damage_unit(opp_side, st, int(op.get("v2", 16)), source_side=side, killer_unit=u)
                for eu in others:
                    if eu.deff > 0 and not eng.done:
                        eng._damage_unit(opp_side, eu, int(op.get("splash", 5)), source_side=side, killer_unit=u, is_aoe=True)
            else:
                eng._damage_unit(opp_side, st, int(op.get("v1", 10)), source_side=side, killer_unit=u)

    # #908 A1: Valkyrie Shatter-Execute (11 dmg; pre-Frozen & DEF<=16 OR Disarmed/Asleep/Skill-Locked & DEF<=13 -> Execute + 5 face)
    elif k == "mon_i_908_valkyrie_shatter_execute":
        t = pick_enemy()
        if t is not None:
            pre_f = (t.frozen > 0)
            pre_other = (t.disarm_turns > 0 or t.sleep_turns > 0 or t.skill_locked_turns > 0)
            if (pre_f and t.deff <= int(op.get("th_f", 16))) or (pre_other and t.deff <= int(op.get("th_i", 13))):
                if pre_f:
                    _shatter_freeze(eng, side, t)
                else:
                    t._mon_was_impaired_death = True
                eng._destroy_unit(opp_side, t, killer_side=side, killer_unit=u, cause="ability")
                if not eng.done:
                    eng._damage_commander(opp_side, int(op.get("face", 5)), source_side=side)
            else:
                eng._damage_unit(opp_side, t, int(op.get("v1", 11)), source_side=side, killer_unit=u)

    # #949 A1: Banshee Shatter-Scream (snapshot -> 6 AoE; pre-Asleep/Frozen take +4 = 10, waking Sleep & Shattering Freeze)
    elif k == "mon_i_949_banshee_shatter_scream":
        snaps = [(eu, eu.frozen > 0, eu.sleep_turns > 0) for eu in _living(eng, opp_side)]
        base_d = int(op.get("v1", 6))
        bon_d = int(op.get("v2", 4))
        for eu, was_f, was_s in snaps:
            if eu.deff > 0 and not eng.done:
                if was_f:
                    _shatter_freeze(eng, side, eu)
                elif was_s:
                    eu._mon_was_impaired_death = True
                eng._damage_unit(opp_side, eu, base_d + (bon_d if (was_f or was_s) else 0), source_side=side, killer_unit=u, is_aoe=True)
                if eu.deff > 0:
                    eu._mon_was_impaired_death = False

    # #961 A1: Permafrost Coil (6 dmg + Freeze 1T strongest non-Status Immune + independently lock leftmost empty enemy lane 1T)
    elif k == "mon_i_961_permafrost_coil":
        valid = [eu for eu in _living(eng, opp_side) if not eu.status_immune]
        st = _strongest(valid)
        if st is not None:
            eng._damage_unit(opp_side, st, int(op.get("v1", 6)), source_side=side, killer_unit=u)
            if st.deff > 0 and not st.status_immune:
                eng._apply_status(opp_side, st, "freeze", int(op.get("dur", 1)), source_side=side)
        _lock_leftmost_empty_lane(eng, opp_side, int(op.get("dur", 1)))

    # #952 A1: Fortress-Cracking Shatter (11 dmg; if pre-Frozen -> Shatter Freeze, 17 dmg + 6 face; else Disarm 1T)
    elif k == "mon_i_952_fortress_shatter":
        t = pick_enemy()
        if t is not None:
            if t.frozen > 0:
                _shatter_freeze(eng, side, t)
                eng._damage_unit(opp_side, t, int(op.get("v2", 17)), source_side=side, killer_unit=u)
                if not eng.done:
                    eng._damage_commander(opp_side, int(op.get("face", 6)), source_side=side)
            else:
                eng._damage_unit(opp_side, t, int(op.get("v1", 11)), source_side=side, killer_unit=u)
                if t.deff > 0 and not t.status_immune:
                    eng._apply_status(opp_side, t, "disarm", int(op.get("dur", 1)), source_side=side)

    # #967 A1: Awaken the Glacier (activate/upgrade Ice Arena; if Lv3 -> Extra Draw 1 + restore +6 DEF all Ice allies)
    elif k == "mon_i_967_awaken_glacier":
        if getattr(eng, "env_id", -1) == 4 and getattr(eng, "env_level", 0) >= 3:
            eng._draw_card(side, check_deckout=False)
            for au in list(_living(eng, side)):
                if au.element == 4:
                    _restore_def(eng, side, au, int(op.get("v1", 6)))
        else:
            _escalate_element_arena(eng, side, 4)

    # #967 A2: Titan's Frost-Wave (7 AoE + Weaken -3 1T; if Ice Arena active -> strongest other ally +5 temp ATK)
    elif k == "mon_i_967_titans_frost_wave":
        for eu in list(_living(eng, opp_side)):
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, int(op.get("v1", 7)), source_side=side, killer_unit=u, is_aoe=True)
                if eu.deff > 0 and not eu.status_immune:
                    eng._apply_status(opp_side, eu, "weaken", int(op.get("v2", 3)), source_side=side)
        if getattr(eng, "env_id", -1) == 4:
            st_a = _strongest([au for au in _living(eng, side) if au is not u])
            if st_a is not None:
                st_a.temp_atk_buff += int(op.get("atk", 5))

    # #945 A1: Cryo-Brood Awakening (spawn up to 2 Cryo-Larva 7/10; per allied unit max 5 -> +2 HP & 2 dmg strongest; if any enemy Impaired -> Ice/Insect allies +3 temp ATK)
    elif k == "mon_i_945_cryo_brood_awakening":
        for _ in range(2):
            _spawn_ice_token(eng, side, "Cryo-Larva", 7, 10)
        cnt = min(5, len(_living(eng, side)))
        if cnt > 0:
            eng._heal_commander_with_hooks(side, cnt * int(op.get("v1", 2)))
            st_e = _strongest(_living(eng, opp_side))
            if st_e is not None and not eng.done:
                eng._damage_unit(opp_side, st_e, cnt * int(op.get("v1", 2)), source_side=side, killer_unit=u)
        if any(_is_impaired(eu) for eu in _living(eng, opp_side)):
            for au in _living(eng, side):
                if au.element == 4 or au.tribe == 9:
                    au.temp_atk_buff += int(op.get("atk", 3))

    # #959 A1: Deep-Freeze Gale (Freeze 1T strongest non-Status Immune + 7 dmg + 4 splash Slot +- 1)
    elif k == "mon_i_959_deep_freeze_gale":
        valid = [eu for eu in _living(eng, opp_side) if not eu.status_immune]
        st = _strongest(valid) or _strongest(_living(eng, opp_side))
        if st is not None:
            tslot = st.slot
            if not st.status_immune:
                eng._apply_status(opp_side, st, "freeze", int(op.get("dur", 1)), source_side=side)
            eng._damage_unit(opp_side, st, int(op.get("v1", 7)), source_side=side, killer_unit=u)
            for adj_sl in (tslot - 1, tslot + 1):
                adj_e = _opp_unit(eng, opp_side, adj_sl)
                if adj_e is not None and not eng.done:
                    eng._damage_unit(opp_side, adj_e, int(op.get("splash", 4)), source_side=side, killer_unit=u, is_aoe=True)

    # #959 A2: Cataclysmic Shatter-Breath (snapshot -> 9 AoE; max 1 bonus per enemy: pre-Frozen Shatter +7=16 priority, else pre-Disarmed/Asleep/Skill-Locked +4=13)
    elif k == "mon_i_959_cataclysmic_shatter_breath":
        snaps = [(eu, eu.frozen > 0, (eu.disarm_turns > 0 or eu.sleep_turns > 0 or eu.skill_locked_turns > 0)) for eu in _living(eng, opp_side)]
        base_d = int(op.get("v1", 9))
        bon_f = int(op.get("v2", 7))
        bon_o = int(op.get("v3", 4))
        for eu, was_f, was_o in snaps:
            if eu.deff > 0 and not eng.done:
                if was_f:
                    _shatter_freeze(eng, side, eu)
                    d = base_d + bon_f
                elif was_o:
                    eu._mon_was_impaired_death = True
                    d = base_d + bon_o
                else:
                    d = base_d
                eng._damage_unit(opp_side, eu, d, source_side=side, killer_unit=u, is_aoe=True)
                if eu.deff > 0:
                    eu._mon_was_impaired_death = False

    # #946 A1: Crimson-Frost Eclipse (snapshot -> 10 AoE +4 once per Impaired; top 2 surviving non-Status Immune: -2 perm ATK cap -4/target & 1x Skill Lock/target/match; +8 HP & +8 DEF self)
    elif k == "mon_i_946_crimson_frost_eclipse":
        snaps = [(eu, eu.frozen > 0, _is_impaired(eu)) for eu in _living(eng, opp_side)]
        base_d = int(op.get("v1", 10))
        bon_d = int(op.get("v2", 4))
        for eu, was_f, was_imp in snaps:
            if eu.deff > 0 and not eng.done:
                if was_f:
                    _shatter_freeze(eng, side, eu)
                elif was_imp:
                    eu._mon_was_impaired_death = True
                eng._damage_unit(opp_side, eu, base_d + (bon_d if was_imp else 0), source_side=side, killer_unit=u, is_aoe=True)
                if eu.deff > 0:
                    eu._mon_was_impaired_death = False
        surv = _sort_strongest([eu for eu in _living(eng, opp_side) if not eu.status_immune])
        drain_amt = int(op.get("drain", 2))
        drain_cap = int(op.get("cap", 4))
        for eu in surv[:2]:
            drained = getattr(eu, "_mon_946_atk_drained", 0)
            red = min(drain_amt, max(0, drain_cap - drained))
            if red > 0:
                actual = max(0, eu.atk - max(1, eu.atk - red))
                eu.atk = max(1, eu.atk - red)
                eu._mon_946_atk_drained = drained + actual
            if not getattr(eu, "_mon_946_locked", False):
                eu._mon_946_locked = True
                eng._apply_status(opp_side, eu, "skill_lock", int(op.get("dur", 1)), source_side=side)
        eng._heal_commander_with_hooks(side, int(op.get("hp", 8)))

        _restore_def(eng, side, u, int(op.get("hp", 8)))

    # #950 A1: Chimera's Rime-Sting (12 dmg strongest + Disarm 1T + Weaken -4 ATK 1T)
    elif k == "mon_i_950_chimera_rime_sting":
        st = _strongest(_living(eng, opp_side))
        if st is not None:
            eng._damage_unit(opp_side, st, int(op.get("v1", 12)), source_side=side, killer_unit=u)
            if st.deff > 0 and not st.status_immune:
                eng._apply_status(opp_side, st, "disarm", int(op.get("dur", 1)), source_side=side)
                eng._apply_status(opp_side, st, "weaken", int(op.get("v2", 4)), source_side=side)

    # #950 A2: Sovereign Shatter-Fang (16 dmg; pre-Frozen & DEF<=24 -> Shatter + Execute + 10 face; else pre-Other-Impaired & DEF<=18 -> Execute + 6 face)
    elif k == "mon_i_950_sovereign_shatter_fang":
        t = pick_enemy()
        if t is not None:
            pre_f = (t.frozen > 0)
            pre_other = (t.disarm_turns > 0 or t.sleep_turns > 0 or t.skill_locked_turns > 0)
            if pre_f and t.deff <= int(op.get("th_f", 24)):
                _shatter_freeze(eng, side, t)
                eng._destroy_unit(opp_side, t, killer_side=side, killer_unit=u, cause="ability")
                if not eng.done:
                    eng._damage_commander(opp_side, int(op.get("face_f", 10)), source_side=side)
            elif pre_other and t.deff <= int(op.get("th_i", 18)):
                t._mon_was_impaired_death = True
                eng._destroy_unit(opp_side, t, killer_side=side, killer_unit=u, cause="ability")
                if not eng.done:
                    eng._damage_commander(opp_side, int(op.get("face_i", 6)), source_side=side)
            else:
                eng._damage_unit(opp_side, t, int(op.get("v1", 16)), source_side=side, killer_unit=u)

    # =====================================================================
    # ELECTRIC ELEMENT-PATH ACTIVE SKILLS (22 ACTIVES — STAGES 1, 2, 3)
    # =====================================================================
    elif k == "mon_el_780_eclipse_static_seal":
        all_e = _living(eng, opp_side)
        with_sk = [eu for eu in all_e if _has_active_skill(eu)]
        t = _strongest(with_sk) if with_sk else _strongest(all_e)
        if t is not None:
            had_sk = _has_active_skill(t)
            eng._damage_unit(opp_side, t, int(op.get("v1", 3)), source_side=side, killer_unit=u)
            if t.deff > 0 and not t.status_immune:
                eng._apply_status(opp_side, t, "skill_lock", int(op.get("dur", 1)), source_side=side)
            if had_sk and not eng.done:
                eng._damage_commander(opp_side, int(op.get("face", 3)), source_side=side)

    elif k == "mon_el_793_hellspark_pounce":
        wk = _weakest(_living(eng, opp_side))
        is2 = getattr(eng.players[side], "_mon_manual_skills_turn", 0) >= 2
        if wk is not None:
            eng._damage_unit(opp_side, wk, int(op.get("v2", 8)) if is2 else int(op.get("v1", 4)), source_side=side, killer_unit=u)
        if is2:
            u.temp_atk_buff += int(op.get("atk", 3))

    elif k == "mon_el_776_phase_arc_guard":
        _apply_temp_def(u, int(op.get("v1", 4)))
        u.taunt = True
        u._mon_temp_taunt = True

    elif k == "mon_el_781_centaur_fork_charge":
        t = _opp_unit(eng, opp_side, u.slot) or _strongest(_living(eng, opp_side))
        if t is not None:
            tslot = t.slot
            eng._damage_unit(opp_side, t, int(op.get("v1", 6)), source_side=side, killer_unit=u)
            chained = False
            for asl in (tslot - 1, tslot + 1):
                ae = _opp_unit(eng, opp_side, asl)
                if ae is not None and not eng.done:
                    eng._damage_unit(opp_side, ae, int(op.get("splash", 4)), source_side=side, killer_unit=u, is_aoe=True)
                    chained = True
                    break
            if not chained and not eng.done:
                eng._damage_commander(opp_side, int(op.get("face", 3)), source_side=side)

    elif k == "mon_el_790_naga_bio_shock":
        t = _opp_unit(eng, opp_side, u.slot) or _strongest(_living(eng, opp_side))
        if t is not None:
            eng._damage_unit(opp_side, t, int(op.get("v1", 5)), source_side=side, killer_unit=u)
            if t.deff > 0 and not t.status_immune:
                eng._apply_status(opp_side, t, "silence", int(op.get("dur", 1)), source_side=side)
        _restore_def(eng, side, u, int(op.get("v2", 4)))

    elif k == "mon_el_795_astral_storm_aegis":
        u._mon_temp_dr = max(getattr(u, "_mon_temp_dr", 0), int(op.get("dr", 3)))
        _restore_def(eng, side, u, int(op.get("v1", 5)))
        for eu in _sort_strongest(_living(eng, opp_side))[:2]:
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, int(op.get("v2", 4)), source_side=side, killer_unit=u, is_aoe=True)
        if getattr(eng.players[side], "_mon_manual_skills_turn", 0) >= 2:
            u.taunt = True
            u._mon_temp_taunt = True

    elif k == "mon_el_798_volt_mandible_snap":
        t = pick_enemy()
        if t is not None:
            cond = _is_silenced_or_locked(t) or getattr(eng.players[side], "_mon_manual_skills_turn", 0) >= 2
            eng._damage_unit(opp_side, t, int(op.get("v2", 12)) if cond else int(op.get("v1", 8)), source_side=side, killer_unit=u)

    elif k == "mon_el_798_static_chitin_cocoon":
        if _once_match(u, "798_cocoon"):
            u.cocoon_turns = max(u.cocoon_turns, 1)
            u._mon_798_cocoon_pending = True

    elif k == "mon_el_800_rite_split_bolt":
        all_e = _living(eng, opp_side)
        if len(all_e) == 1:
            eng._damage_unit(opp_side, all_e[0], int(op.get("v3", 10)), source_side=side, killer_unit=u)
        elif len(all_e) >= 2:
            wk = _weakest(all_e)
            st = _strongest(all_e)
            if wk is not None:
                eng._damage_unit(opp_side, wk, int(op.get("v1", 7)), source_side=side, killer_unit=u, is_aoe=True)
            if st is not None and st is not wk and st.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, st, int(op.get("v2", 5)), source_side=side, killer_unit=u, is_aoe=True)

    elif k == "mon_el_805_neuro_volt_sting":
        t = pick_enemy()
        if t is not None:
            was_lk = (t.skill_locked_turns > 0)
            eng._damage_unit(opp_side, t, int(op.get("v2", 9)) if was_lk else int(op.get("v1", 5)), source_side=side, killer_unit=u)
            if t.deff > 0 and not t.status_immune:
                eng._apply_status(opp_side, t, "silence", int(op.get("dur", 1)), source_side=side)
            if was_lk and not eng.done:
                eng._damage_commander(opp_side, int(op.get("face", 4)), source_side=side)

    elif k == "mon_el_813_thunder_wing_disrupt":
        top2 = _sort_strongest(_living(eng, opp_side))[:2]
        for idx, eu in enumerate(top2):
            if idx == 0:
                _strip_one_positive_buff(eu)
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, int(op.get("v1", 6)), source_side=side, killer_unit=u, is_aoe=True)

    elif k == "mon_el_821_static_silk_snare":
        t = _opp_unit(eng, opp_side, u.slot) or _strongest(_living(eng, opp_side))
        if t is not None:
            tslot = t.slot
            eng._damage_unit(opp_side, t, int(op.get("v1", 7)), source_side=side, killer_unit=u)
            if t.deff > 0 and not t.status_immune:
                eng._apply_status(opp_side, t, "root", int(op.get("dur", 1)), source_side=side)
            if getattr(eng.players[side], "_mon_manual_skills_turn", 0) >= 2:
                for asl in (tslot - 1, tslot + 1):
                    ae = _opp_unit(eng, opp_side, asl)
                    if ae is not None and not eng.done:
                        eng._damage_unit(opp_side, ae, int(op.get("splash", 4)), source_side=side, killer_unit=u, is_aoe=True)

    elif k == "mon_el_848_sanctum_overcharge":
        eng._heal_commander_with_hooks(side, int(op.get("hp", 7)))
        for au in _sort_strongest(_living(eng, side)):
            if _cleanse_one_negative(au):
                break
        others = [au for au in _living(eng, side) if au is not u]
        el_o = [au for au in others if au.element == 3]
        ally = _strongest(el_o) if el_o else _strongest(others)
        if ally is not None:
            ally.temp_atk_buff += int(op.get("atk", 4))

    elif k == "mon_el_848_monolith_conduit_pulse":
        for eu in list(_living(eng, opp_side)):
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, int(op.get("v1", 6)), source_side=side, killer_unit=u, is_aoe=True)
        if getattr(eng, "env_id", -1) == 3 and not eng.done:
            eng.players[side].temp_mana += int(op.get("mana", 1))
            eng._draw_card(side, check_deckout=False)

    elif k == "mon_el_859_astral_eye_beam":
        valid = [eu for eu in _living(eng, opp_side) if not eu.status_immune]
        t = _strongest(valid) or _strongest(_living(eng, opp_side))
        if t is not None:
            eng._damage_unit(opp_side, t, int(op.get("v1", 8)), source_side=side, killer_unit=u)
            if t.deff > 0 and not t.status_immune:
                eng._apply_status(opp_side, t, "silence", int(op.get("dur", 1)), source_side=side)
        if getattr(eng, "env_id", -1) == 3:
            _restore_def(eng, side, u, int(op.get("v2", 6)))

    elif k == "mon_el_863_sovereign_volt_exec":
        t = pick_enemy()
        if t is not None:
            is2 = getattr(eng.players[side], "_mon_manual_skills_turn", 0) >= 2
            exec_cond = (_is_silenced_or_locked(t) and t.deff <= int(op.get("th_f", 15))) or (is2 and t.deff <= int(op.get("th_i", 13)))
            if exec_cond:
                t._mon_match = set(getattr(t, "_mon_match", set())) | {"773_rebirth"}
                eng._destroy_unit(opp_side, t, killer_side=side, killer_unit=u, cause="ability")
                if not eng.done:
                    eng._damage_commander(opp_side, int(op.get("face", 5)), source_side=side)
            else:
                eng._damage_unit(opp_side, t, int(op.get("v1", 11)), source_side=side, killer_unit=u)

    elif k == "mon_el_870_spark_step_tempo":
        wk = _weakest(_living(eng, opp_side))
        if wk is not None:
            eng._damage_unit(opp_side, wk, int(op.get("v1", 6)), source_side=side, killer_unit=u)
        _apply_temp_def(u, int(op.get("v2", 4)))
        if getattr(eng.players[side], "_mon_manual_skills_turn", 0) >= 2:
            eng.players[side].temp_mana += int(op.get("mana", 1))

    elif k == "mon_el_870_tempest_blade_chain":
        sk_cnt = min(int(op.get("cap", 3)), max(1, getattr(eng.players[side], "_mon_manual_skills_turn", 1)))
        aoe_d = int(op.get("v1", 5)) + sk_cnt * int(op.get("v2", 2))
        for eu in list(_living(eng, opp_side)):
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, aoe_d, source_side=side, killer_unit=u, is_aoe=True)
        st_a = _strongest([au for au in _living(eng, side) if au is not u])
        if st_a is not None:
            st_a.temp_atk_buff += int(op.get("atk", 4))

    elif k == "mon_el_773_tomb_capacitor_discharge":
        u._mon_temp_dr = max(getattr(u, "_mon_temp_dr", 0), int(op.get("dr", 3)))
        _restore_def(eng, side, u, int(op.get("v1", 6)))
        d = int(op.get("v3", 9)) if getattr(eng.players[side], "_mon_manual_skills_turn", 0) >= 2 else int(op.get("v2", 6))
        for eu in _sort_strongest(_living(eng, opp_side))[:2]:
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, d, source_side=side, killer_unit=u, is_aoe=True)

    elif k == "mon_el_860_awaken_storm_sky":
        if getattr(eng, "env_id", -1) == 3 and getattr(eng, "env_level", 0) >= 3:
            eng._draw_card(side, check_deckout=False)
            eng.players[side].temp_mana += int(op.get("mana", 1))
        else:
            _escalate_element_arena(eng, side, 3)

    elif k == "mon_el_860_primordial_chain_cataclysm":
        seen = set()
        for hop_d in (int(op.get("v1", 9)), int(op.get("v2", 7)), int(op.get("v3", 5))):
            rem = [eu for eu in _living(eng, opp_side) if id(eu) not in seen]
            tgt = _strongest(rem)
            if tgt is None or eng.done:
                break
            seen.add(id(tgt))
            eng._damage_unit(opp_side, tgt, hop_d, source_side=side, killer_unit=u, is_aoe=True)
        if getattr(eng.players[side], "_mon_manual_skills_turn", 0) >= 2 and not eng.done:
            eng._damage_commander(opp_side, int(op.get("face", 8)), source_side=side)

    elif k == "mon_el_816_abyssal_volt_maelstrom":
        sk_cnt = min(int(op.get("cap", 3)), max(1, getattr(eng.players[side], "_mon_manual_skills_turn", 1)))
        aoe_d = int(op.get("v1", 10)) + sk_cnt * int(op.get("v2", 3))
        for eu in list(_living(eng, opp_side)):
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, aoe_d, source_side=side, killer_unit=u, is_aoe=True)
        surv = _living(eng, opp_side)
        for eu in surv:
            _strip_one_positive_buff(eu)
        st_v = _strongest([eu for eu in surv if not eu.status_immune])
        if st_v is not None and not eng.done:
            eng._apply_status(opp_side, st_v, "silence", int(op.get("dur", 1)), source_side=side)
        u.temp_atk_buff += int(op.get("atk", 5))
        u._mon_816_pierce_turn = eng.turn

    elif k == "mon_el_868_abyssal_arc_detention":
        for eu in _sort_strongest(_living(eng, opp_side))[:2]:
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, int(op.get("v1", 9)), source_side=side, killer_unit=u, is_aoe=True)
                if eu.deff > 0 and not eu.status_immune and not mon_has_adj_status_immune(eng, opp_side, eu) and not getattr(eu, "_mon_868_locked", False):
                    pre_lk = eu.skill_locked_turns
                    eng._apply_status(opp_side, eu, "skill_lock", int(op.get("dur", 1)), source_side=side)
                    if eu.skill_locked_turns > pre_lk:
                        eu._mon_868_locked = True
        _restore_def(eng, side, u, int(op.get("v2", 8)))

    elif k == "mon_el_868_sovereign_storm_singularity":
        sk_cnt = min(int(op.get("cap", 3)), max(1, getattr(eng.players[side], "_mon_manual_skills_turn", 1)))
        aoe_d = sk_cnt * int(op.get("v1", 6))
        for eu in list(_living(eng, opp_side)):
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, aoe_d, source_side=side, killer_unit=u, is_aoe=True)
        if not eng.done:
            eng._damage_commander(opp_side, sk_cnt * int(op.get("face", 4)), source_side=side)
        eng._heal_commander_with_hooks(side, int(op.get("hp", 8)))

    # =====================================================================
    # DARK ELEMENT-PATH ACTIVE SKILLS (22 ACTIVES — STAGES 1, 2, 3)
    # =====================================================================
    elif k == "mon_d_1082_blight_root_ambush":
        t = pick_enemy()
        paid = _pay_commander_hp(eng, side, int(op.get("hp_cost", 2)))
        if t is not None and not eng.done:
            d = (int(op.get("v3", 11)) if _has_dark_curse(t) else int(op.get("v2", 9))) if paid else int(op.get("v1", 5))
            eng._damage_unit(opp_side, t, d, source_side=side, killer_unit=u)

    elif k == "mon_d_1090_eclipse_ward_siphon":
        _apply_temp_def(u, int(op.get("v1", 4)))
        t = _opp_unit(eng, opp_side, u.slot) or _strongest([eu for eu in _living(eng, opp_side) if not eu.status_immune]) or _strongest(_living(eng, opp_side))
        if t is not None:
            had_dc = _has_dark_curse(t)
            if not t.status_immune:
                eng._apply_status(opp_side, t, "weaken", int(op.get("v2", 2)), source_side=side)
            if had_dc:
                eng._heal_commander_with_hooks(side, int(op.get("hp", 4)))

    elif k == "mon_d_1089_blood_eye_beam":
        t = pick_enemy()
        paid = _pay_commander_hp(eng, side, int(op.get("hp_cost", 3)))
        if t is not None and not eng.done:
            eng._damage_unit(opp_side, t, int(op.get("v2", 10)) if paid else int(op.get("v1", 6)), source_side=side, killer_unit=u)
            if t.deff > 0 and not t.status_immune:
                eng._apply_status(opp_side, t, "anti_heal", int(op.get("dur", 2)), source_side=side)

    elif k == "mon_d_1091_abyssal_pincer_curse":
        t = _opp_unit(eng, opp_side, u.slot) or _strongest(_living(eng, opp_side))
        if t is not None:
            had2 = _dark_curse_count(t) >= 2
            eng._damage_unit(opp_side, t, int(op.get("v2", 9)) if had2 else int(op.get("v1", 6)), source_side=side, killer_unit=u)
            if t.deff > 0 and not t.status_immune:
                eng._apply_status(opp_side, t, "weaken", int(op.get("v3", 3)), source_side=side)
            if had2:
                _deck_mill(eng, opp_side, 2)

    elif k == "mon_d_1117_blood_quake_sweep":
        paid = _pay_commander_hp(eng, side, int(op.get("hp_cost", 3)))
        d = int(op.get("v2", 6)) if paid else int(op.get("v1", 4))
        for sl in (u.slot - 1, u.slot, u.slot + 1):
            eu = _opp_unit(eng, opp_side, sl)
            if eu is not None and not eng.done:
                eng._damage_unit(opp_side, eu, d, source_side=side, killer_unit=u, is_aoe=True)

    elif k == "mon_d_1074_searing_eclipse_thrust":
        t = pick_enemy()
        if t is not None:
            had2 = _dark_curse_count(t) >= 2
            eng._damage_unit(opp_side, t, int(op.get("v2", 13)) if had2 else int(op.get("v1", 8)), source_side=side, killer_unit=u)
            if had2 and not eng.done:
                eng._heal_commander_with_hooks(side, int(op.get("hp", 5)))

    elif k == "mon_d_1092_blood_ink_seal":
        paid = _pay_commander_hp(eng, side, int(op.get("hp_cost", 3)))
        st = _strongest(_living(eng, opp_side))
        if st is not None and not eng.done:
            eng._damage_unit(opp_side, st, int(op.get("v2", 6)) if paid else int(op.get("v1", 4)), source_side=side, killer_unit=u)
            if st.deff > 0:
                _apply_vulnerable(eng, opp_side, st, int(op.get("dur", 1)))
                if paid and not st.status_immune:
                    eng._apply_status(opp_side, st, "silence", int(op.get("dur", 1)), source_side=side)
        if paid and not eng.done:
            eng._draw_card(side, check_deckout=False)

    elif k == "mon_d_1132_talon_of_wither":
        for eu in _sort_strongest([x for x in _living(eng, opp_side) if not x.status_immune])[:2]:
            eng._apply_status(opp_side, eu, "anti_heal", int(op.get("dur", 2)), source_side=side)
            eng._apply_status(opp_side, eu, "weaken", int(op.get("v1", 3)), source_side=side)
        eng._heal_commander_with_hooks(side, int(op.get("hp", 4)))

    elif k == "mon_d_1145_eclipse_flare":
        for eu in _sort_strongest(_living(eng, opp_side))[:2]:
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, int(op.get("v1", 6)), source_side=side, killer_unit=u, is_aoe=True)
        if getattr(eng, "env_id", -1) == 6 and not eng.done:
            st = _strongest([eu for eu in _living(eng, opp_side) if not eu.status_immune])
            if st is not None:
                _apply_vulnerable(eng, opp_side, st, int(op.get("dur", 1)))

    elif k == "mon_d_1149_dread_spread_pulse":
        cursed = [eu for eu in _living(eng, opp_side) if _has_dark_curse(eu)]
        if cursed:
            for eu in cursed:
                if eu.deff > 0 and not eng.done:
                    eu._mon_was_dark_cursed_death = True
                    eng._damage_unit(opp_side, eu, int(op.get("v1", 5)), source_side=side, killer_unit=u, is_aoe=True)
                    if eu.deff > 0:
                        eu._mon_was_dark_cursed_death = False
        else:
            non_b = [eu for eu in _living(eng, opp_side) if not eu.is_barrier]
            st = _strongest(non_b) or _strongest(_living(eng, opp_side))
            if st is not None:
                eng._damage_unit(opp_side, st, int(op.get("v1", 5)), source_side=side, killer_unit=u)
                if st.deff > 0 and not st.is_barrier:
                    _apply_contagion(eng, opp_side, st, int(op.get("dur", 3)), side)

    elif k == "mon_d_1150_carrion_dive_hex":
        wk = _weakest(_living(eng, opp_side))
        if wk is not None:
            eng._damage_unit(opp_side, wk, int(op.get("v1", 7)), source_side=side, killer_unit=u)
            if wk.deff > 0:
                _apply_vulnerable(eng, opp_side, wk, int(op.get("dur", 1)))
            elif not eng.done:
                eng._heal_commander_with_hooks(side, int(op.get("hp", 6)))
                st = _strongest([eu for eu in _living(eng, opp_side) if not eu.status_immune])
                if st is not None:
                    _apply_vulnerable(eng, opp_side, st, int(op.get("dur", 1)))

    elif k == "mon_d_1129_crimson_curse_flurry":
        paid = _pay_commander_hp(eng, side, int(op.get("hp_cost", 4)))
        d = int(op.get("v2", 9)) if paid else int(op.get("v1", 6))
        top2 = _sort_strongest(_living(eng, opp_side))[:2]
        for eu in top2:
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, d, source_side=side, killer_unit=u, is_aoe=True)
        if paid and not eng.done:
            surv = _strongest([eu for eu in top2 if eu.deff > 0 and not eu.status_immune])
            if surv is not None:
                _apply_vulnerable(eng, opp_side, surv, int(op.get("dur", 1)))

    elif k == "mon_d_1130_abyssal_shell_taunt":
        u.taunt = True
        u._mon_temp_taunt = True
        _restore_def(eng, side, u, int(op.get("v1", 6)))
        t = _opp_unit(eng, opp_side, u.slot) or _strongest([eu for eu in _living(eng, opp_side) if not eu.status_immune])
        if t is not None and not t.status_immune:
            eng._apply_status(opp_side, t, "weaken", int(op.get("v2", 3)), source_side=side)

    elif k == "mon_d_1130_shadow_carapace_cocoon":
        if _once_match(u, "1130_cocoon"):
            u.cocoon_turns = max(u.cocoon_turns, 1)
            u._mon_1130_cocoon_pending = True

    elif k == "mon_d_1144_venom_shadow_coil":
        for eu in _sort_strongest(_living(eng, opp_side))[:2]:
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, int(op.get("v1", 6)), source_side=side, killer_unit=u, is_aoe=True)
                if eu.deff > 0 and not eu.status_immune:
                    if not eu.is_barrier:
                        _apply_contagion(eng, opp_side, eu, int(op.get("dur", 3)), side)
                    eng._apply_status(opp_side, eu, "weaken", int(op.get("v2", 3)), source_side=side)

    elif k == "mon_d_1144_blood_coil_siphon":
        t = pick_enemy()
        paid = _pay_commander_hp(eng, side, int(op.get("hp_cost", 4)))
        if t is not None and not eng.done:
            had2 = _dark_curse_count(t) >= 2
            eng._damage_unit(opp_side, t, int(op.get("v2", 12)) if paid else int(op.get("v1", 8)), source_side=side, killer_unit=u)
            if paid and had2 and not eng.done:
                eng._heal_commander_with_hooks(side, int(op.get("hp", 8)))

    elif k == "mon_d_1169_curse_reaper_coup":
        t = pick_enemy()
        if t is not None:
            dc = _dark_curse_count(t)
            if (dc >= 2 and t.deff <= int(op.get("th_f", 18))) or (dc == 1 and t.deff <= int(op.get("th_i", 14))):
                t._mon_was_dark_cursed_death = True
                t._mon_match = set(getattr(t, "_mon_match", set())) | {"773_rebirth"}
                eng._destroy_unit(opp_side, t, killer_side=side, killer_unit=u, cause="ability")
                if not eng.done:
                    eng._damage_commander(opp_side, int(op.get("face", 6)), source_side=side)
            else:
                eng._damage_unit(opp_side, t, int(op.get("v1", 11)), source_side=side, killer_unit=u)

    elif k == "mon_d_1161_blood_labyrinth_trample":
        paid = _pay_commander_hp(eng, side, int(op.get("hp_cost", 4)))
        d = int(op.get("v2", 8)) if paid else int(op.get("v1", 5))
        for eu in list(_living(eng, opp_side)):
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, d, source_side=side, killer_unit=u, is_aoe=True)
        if paid and not eng.done:
            for eu in _sort_strongest([x for x in _living(eng, opp_side) if not x.status_immune])[:2]:
                _apply_vulnerable(eng, opp_side, eu, int(op.get("dur", 1)))
        _restore_def(eng, side, u, d)

    elif k == "mon_d_1167_awaken_abyssal_sky":
        if getattr(eng, "env_id", -1) == 6 and getattr(eng, "env_level", 0) >= 3:
            eng._draw_card(side, check_deckout=False)
            st = _strongest([eu for eu in _living(eng, opp_side) if not eu.status_immune])
            if st is not None:
                _apply_vulnerable(eng, opp_side, st, int(op.get("dur", 1)))
        else:
            _escalate_element_arena(eng, side, 6)

    elif k == "mon_d_1167_chimera_curse_cataclysm":
        snaps = [(eu, min(int(op.get("cap", 3)), _dark_curse_count(eu))) for eu in _living(eng, opp_side)]
        b_d = int(op.get("v1", 7))
        per_c = int(op.get("v2", 3))
        for eu, c_cnt in snaps:
            if eu.deff > 0 and not eng.done:
                if c_cnt > 0:
                    eu._mon_was_dark_cursed_death = True
                eng._damage_unit(opp_side, eu, b_d + c_cnt * per_c, source_side=side, killer_unit=u, is_aoe=True)
                if eu.deff > 0:
                    eu._mon_was_dark_cursed_death = False
        for eu in _living(eng, opp_side):
            _strip_one_positive_buff(eu)

    elif k == "mon_d_1110_blood_star_sacrifice":
        paid = _pay_commander_hp(eng, side, int(op.get("hp_cost", 5)))
        if paid:
            u.temp_atk_buff += int(op.get("v2", 6))
            u.double_strike_temp = True
            eng._draw_card(side, check_deckout=False)
        else:
            u.temp_atk_buff += int(op.get("v1", 4))

    elif k == "mon_d_1110_judgement_fallen_sanctum":
        t = pick_enemy()
        if t is not None:
            if _dark_curse_count(t) >= 2 and t.deff <= int(op.get("th_f", 24)):
                t._mon_was_dark_cursed_death = True
                t._mon_match = set(getattr(t, "_mon_match", set())) | {"773_rebirth"}
                eng._destroy_unit(opp_side, t, killer_side=side, killer_unit=u, cause="ability")
                if not eng.done:
                    eng._damage_commander(opp_side, int(op.get("face", 10)), source_side=side)
            else:
                if _has_dark_curse(t):
                    t._mon_was_dark_cursed_death = True
                eng._damage_unit(opp_side, t, int(op.get("v1", 16)), source_side=side, killer_unit=u)
                if t.deff > 0:
                    t._mon_was_dark_cursed_death = False

    elif k == "mon_d_1159_decree_total_wither":
        top3 = _sort_strongest(_living(eng, opp_side))[:3]
        for eu in top3:
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, int(op.get("v1", 8)), source_side=side, killer_unit=u, is_aoe=True)
                if eu.deff > 0:
                    _apply_vulnerable(eng, opp_side, eu, int(op.get("dur", 1)))
                    if not eu.status_immune:
                        eng._apply_status(opp_side, eu, "anti_heal", 2, source_side=side)
        _deck_mill(eng, opp_side, int(op.get("v2", 3)))

    elif k == "mon_d_1159_sovereign_blood_eclipse":
        paid = _pay_commander_hp(eng, side, int(op.get("hp_cost", 5)))
        snaps = [(eu, _has_dark_curse(eu)) for eu in _living(eng, opp_side)]
        cursed_cnt = min(int(op.get("cap", 3)), sum(1 for _, c in snaps if c))
        base_d = int(op.get("v1", 14)) if paid else int(op.get("v3", 10))
        bon_d = int(op.get("v2", 4)) if paid else 3
        for eu, is_c in snaps:
            if eu.deff > 0 and not eng.done:
                if is_c:
                    eu._mon_was_dark_cursed_death = True
                eng._damage_unit(opp_side, eu, base_d + (bon_d if is_c else 0), source_side=side, killer_unit=u, is_aoe=True)
                if eu.deff > 0:
                    eu._mon_was_dark_cursed_death = False
        if paid and cursed_cnt > 0 and not eng.done:
            drain_amt = cursed_cnt * int(op.get("face", 3))
            eng._damage_commander(opp_side, drain_amt, source_side=side)
            eng._heal_commander_with_hooks(side, drain_amt)

    # =====================================================================
    # LIGHT ELEMENT-PATH ACTIVE SKILLS (22 ACTIVES — STAGES 1, 2, 3)
    # =====================================================================
    elif k == "mon_l_1186_dawn_blade_flash":
        _apply_temp_def(u, int(op.get("v1", 4)))
        t = _opp_unit(eng, opp_side, u.slot) or _strongest([eu for eu in _living(eng, opp_side) if not eu.status_immune])
        if t is not None and not t.status_immune:
            eng._apply_status(opp_side, t, "blind", int(op.get("dur", 1)), source_side=side)
        if _is_pure_unit(u):
            eng._heal_commander_with_hooks(side, int(op.get("hp", 3)))

    elif k == "mon_l_1188_prism_core_smite":
        t = pick_enemy()
        if t is not None:
            cond = _hp_ge_70(eng, side) or eng.players[side].hp > eng.players[opp_side].hp
            eng._damage_unit(opp_side, t, int(op.get("v2", 8)) if cond else int(op.get("v1", 5)), source_side=side, killer_unit=u)

    elif k == "mon_l_1220_aegis_dawn_titan":
        aff = _sort_strongest([au for au in _living(eng, side) if not _is_pure_unit(au)])
        for au in aff[:2]:
            if not eng.done:
                _cleanse_one_with_hooks(eng, side, au)
        others = [au for au in _living(eng, side) if au is not u]
        lt_o = [au for au in others if au.element == 7]
        ally = _strongest(lt_o) if lt_o else _strongest(others)
        if ally is not None:
            _apply_temp_def(ally, int(op.get("v1", 4)))
        eng._heal_commander_with_hooks(side, int(op.get("hp", 5)))

    elif k == "mon_l_1222_solar_flash_rebuke":
        st = _strongest(_living(eng, opp_side))
        if st is not None:
            was_bl = (st.blind_turns > 0)
            _strip_one_positive_buff(st)
            eng._damage_unit(opp_side, st, int(op.get("v2", 10)) if was_bl else int(op.get("v1", 6)), source_side=side, killer_unit=u)

    elif k == "mon_l_1250_spear_purification":
        t = _opp_unit(eng, opp_side, u.slot) or _strongest(_living(eng, opp_side))
        if t is not None:
            eng._damage_unit(opp_side, t, int(op.get("v1", 5)), source_side=side, killer_unit=u)
        _cleanse_one_with_hooks(eng, side, u)

    elif k == "mon_l_1250_radiant_phalanx_charge":
        t = pick_enemy()
        pure_b = _all_allies_pure(eng, side)
        if t is not None:
            eng._damage_unit(opp_side, t, int(op.get("v2", 10)) if pure_b else int(op.get("v1", 7)), source_side=side, killer_unit=u)
        st_a = _strongest([au for au in _living(eng, side) if au is not u])
        if st_a is not None:
            st_a.temp_atk_buff += int(op.get("atk", 2))

    elif k == "mon_l_1175_radiant_spirit_cleanse":
        for au in [u] + _adj_units(eng, side, u.slot):
            if au.deff > 0 and not eng.done:
                _cleanse_one_with_hooks(eng, side, au)
        _restore_def(eng, side, u, int(op.get("v1", 6)))
        eng._heal_commander_with_hooks(side, int(op.get("hp", 4)))

    elif k == "mon_l_1229_seraph_wing_blessing":
        eng._heal_commander_with_hooks(side, int(op.get("hp", 7)))
        others = [au for au in _living(eng, side) if au is not u]
        lt_o = [au for au in others if au.element == 7]
        ally = _strongest(lt_o) if lt_o else _strongest(others)
        if ally is not None:
            ally.status_immune_turns = max(ally.status_immune_turns, int(op.get("dur", 1)))
            ally.temp_atk_buff += int(op.get("atk", 4))
        if _hp_ge_70(eng, side) and not eng.done:
            eng._draw_card(side, check_deckout=False)

    elif k == "mon_l_1232_prismatic_roar":
        for eu in _sort_strongest(_living(eng, opp_side))[:2]:
            if eu.deff > 0 and not eng.done:
                was_bl = (eu.blind_turns > 0)
                _strip_one_positive_buff(eu)
                eng._damage_unit(opp_side, eu, int(op.get("v2", 8)) if was_bl else int(op.get("v1", 5)), source_side=side, killer_unit=u, is_aoe=True)

    elif k == "mon_l_1233_star_ink_judgment":
        t = pick_enemy()
        if t is not None:
            cond = (t.blind_turns > 0) or (t.atk >= 14)
            eng._damage_unit(opp_side, t, int(op.get("v2", 12)) if cond else int(op.get("v1", 8)), source_side=side, killer_unit=u)
            if cond and not eng.done:
                eng._heal_commander_with_hooks(side, int(op.get("hp", 4)))

    elif k == "mon_l_1256_blinding_cross_slash":
        t = _opp_unit(eng, opp_side, u.slot) or _strongest(_living(eng, opp_side))
        if t is not None:
            eng._damage_unit(opp_side, t, int(op.get("v1", 6)), source_side=side, killer_unit=u)
            if t.deff > 0 and not t.status_immune:
                eng._apply_status(opp_side, t, "blind", int(op.get("dur", 1)), source_side=side)
        _cleanse_one_with_hooks(eng, side, u)

    elif k == "mon_l_1194_solar_verdict_order":
        for eu in _sort_strongest(_living(eng, opp_side))[:2]:
            if eu.deff > 0 and not eng.done:
                _strip_one_positive_buff(eu)
                eng._damage_unit(opp_side, eu, int(op.get("v1", 7)), source_side=side, killer_unit=u, is_aoe=True)
                if eu.deff > 0 and not eu.status_immune:
                    eng._apply_status(opp_side, eu, "blind", int(op.get("dur", 1)), source_side=side)
        if _all_allies_pure(eng, side) and not eng.done:
            eng._heal_commander_with_hooks(side, int(op.get("hp", 6)))
            eng._draw_card(side, check_deckout=False)

    elif k == "mon_l_1248_dawn_drinker_guard":
        u.taunt = True
        u._mon_temp_taunt = True
        _restore_def(eng, side, u, int(op.get("v1", 6)))
        eng._heal_commander_with_hooks(side, int(op.get("hp", 5)))

    elif k == "mon_l_1248_purifying_crimson_ray":
        st = _strongest(_living(eng, opp_side))
        if st is not None:
            d = int(op.get("v2", 12)) if _hp_ge_70(eng, side) else int(op.get("v1", 8))
            eng._damage_unit(opp_side, st, d, source_side=side, killer_unit=u)
        aff = _sort_strongest([au for au in _living(eng, side) if not _is_pure_unit(au)])
        if aff and not eng.done:
            _cleanse_one_with_hooks(eng, side, aff[0])

    elif k == "mon_l_1254_bastion_dawn_pulse":
        for au in [u] + _adj_units(eng, side, u.slot):
            _restore_def(eng, side, au, int(op.get("v1", 6)))
        if getattr(eng, "env_id", -1) == 7:
            for eu in list(_living(eng, opp_side)):
                if eu.deff > 0 and not eng.done:
                    eng._damage_unit(opp_side, eu, int(op.get("v2", 6)), source_side=side, killer_unit=u, is_aoe=True)

    elif k == "mon_l_1263_tide_of_light_breach":
        t = pick_enemy()
        if t is not None:
            cond = _hp_ge_70(eng, side) or getattr(eng, "env_id", -1) == 7
            eng._damage_unit(opp_side, t, int(op.get("v2", 13)) if cond else int(op.get("v1", 9)), source_side=side, killer_unit=u)
            if cond and not eng.done:
                eng._damage_commander(opp_side, int(op.get("face", 4)), source_side=side)

    elif k == "mon_l_1224_gilded_hive_needle":
        t = pick_enemy()
        if t is not None:
            pure_b = _all_allies_pure(eng, side)
            _strip_one_positive_buff(t)
            eng._damage_unit(opp_side, t, int(op.get("v2", 14)) if pure_b else int(op.get("v1", 10)), source_side=side, killer_unit=u)

    elif k == "mon_l_1224_chrysalis_of_dawn":
        if _once_match(u, "1224_cocoon"):
            u.cocoon_turns = max(u.cocoon_turns, 1)
            u._mon_1224_cocoon_pending = True

    elif k == "mon_l_1258_bramble_light_eruption":
        for eu in list(_living(eng, opp_side)):
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, int(op.get("v1", 7)), source_side=side, killer_unit=u, is_aoe=True)
        for eu in _living(eng, opp_side):
            _strip_one_positive_buff(eu)
        if _all_allies_pure(eng, side) and not eng.done:
            eng._heal_commander_with_hooks(side, int(op.get("hp", 6)))

    elif k == "mon_l_1265_aegis_of_absolution":
        u._mon_temp_dr = max(getattr(u, "_mon_temp_dr", 0), int(op.get("dr", 3)))
        _restore_def(eng, side, u, int(op.get("v1", 8)))
        st_a = _strongest([au for au in _living(eng, side) if au is not u])
        if st_a is not None:
            st_a.status_immune_turns = max(st_a.status_immune_turns, int(op.get("dur", 1)))

    elif k == "mon_l_1262_sovereign_radiant_verdict":
        t = pick_enemy()
        if t is not None:
            if _all_allies_pure(eng, side) and _hp_ge_70(eng, side) and t.deff <= int(op.get("th_f", 20)):
                t._mon_match = set(getattr(t, "_mon_match", set())) | {"773_rebirth"}
                eng._destroy_unit(opp_side, t, killer_side=side, killer_unit=u, cause="ability")
                if not eng.done:
                    eng._damage_commander(opp_side, int(op.get("face", 8)), source_side=side)
            else:
                was_pure = _is_pure_unit(u)
                eng._damage_unit(opp_side, t, int(op.get("v1", 13)), source_side=side, killer_unit=u)
                if was_pure and not eng.done:
                    eng._heal_commander_with_hooks(side, int(op.get("hp", 5)))

    elif k == "mon_l_1266_awaken_dawn_mirror":
        if getattr(eng, "env_id", -1) == 7 and getattr(eng, "env_level", 0) >= 3:
            eng._draw_card(side, check_deckout=False)
            for au in list(_living(eng, side)):
                if au.deff > 0 and not eng.done:
                    _cleanse_one_with_hooks(eng, side, au)
        else:
            _escalate_element_arena(eng, side, 7)

    elif k == "mon_l_1266_refracted_judgment_wave":
        cond = (getattr(eng, "env_id", -1) == 7) or _all_allies_pure(eng, side)
        d = int(op.get("v2", 13)) if cond else int(op.get("v1", 8))
        for eu in list(_living(eng, opp_side)):
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, d, source_side=side, killer_unit=u, is_aoe=True)
        if cond and not eng.done:
            for au in _sort_strongest(_living(eng, side))[:2]:
                au.temp_atk_buff += int(op.get("atk", 4))

    elif k == "mon_l_1218_solar_sovereign_cataclysm":
        # 1. Cleanse 1 negative status from every afflicted ally including self (completing all On Cleanse triggers first)
        for au in list(_living(eng, side)):
            if au.deff > 0 and not eng.done:
                _cleanse_one_with_hooks(eng, side, au)
        # 2. Count Pure living allies (max 5) -> 10 + 2 * min(P, 5)
        pure_cnt = min(int(op.get("cap", 5)), sum(1 for au in _living(eng, side) if _is_pure_unit(au)))
        aoe_d = int(op.get("v1", 10)) + pure_cnt * int(op.get("v2", 2))
        for eu in list(_living(eng, opp_side)):
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, aoe_d, source_side=side, killer_unit=u, is_aoe=True)
        # 3. If Commander HP >= 70% -> +5 temp ATK + Double Strike this turn
        if _hp_ge_70(eng, side) and u.deff > 0:
            u.temp_atk_buff += int(op.get("atk", 5))
            u.double_strike_temp = True

    elif k == "mon_l_1269_sanctuary_dawn_throne":
        cand = [au for au in _living(eng, side) if au is not u and not au.is_barrier and not au.undying_ready]
        tgt = _strongest(cand)
        if tgt is not None:
            tgt.undying_ready = True
        else:
            _restore_def(eng, side, u, int(op.get("v1", 10)))
        eng._heal_commander_with_hooks(side, int(op.get("hp", 10)))
        u.taunt = True
        u._mon_temp_taunt = True

    elif k == "mon_l_1269_final_light_absolution":
        cond = _hp_ge_70(eng, side) or _all_allies_pure(eng, side)
        for eu in list(_living(eng, opp_side)):
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, int(op.get("v1", 12)), source_side=side, killer_unit=u, is_aoe=True)
                if eu.deff > 0 and not eu.status_immune:
                    eng._apply_status(opp_side, eu, "blind", int(op.get("dur", 1)), source_side=side)
        if cond and not eng.done:
            eng._damage_commander(opp_side, int(op.get("face", 10)), source_side=side)
            _restore_def(eng, side, u, int(op.get("v2", 10)))

    # =====================================================================
    # AIR ELEMENT-PATH ACTIVE SKILLS (21 ACTIVES — STAGES 1, 2, 3)
    # =====================================================================
    elif k == "mon_a_1337_astral_shift_current":
        if u.rooted <= 0:
            opp_st = _strongest([eu for eu in _living(eng, opp_side) if eu.slot != u.slot and _is_empty_lane(eng, side, eu.slot)])
            if opp_st is not None:
                _relocate_unit_to(eng, side, u, opp_st.slot)
            else:
                for dst in range(BOARD_SLOTS):
                    if _is_empty_lane(eng, side, dst):
                        _relocate_unit_to(eng, side, u, dst)
                        break
        _apply_temp_def(u, int(op.get("v1", 4)))
        u.taunt = True
        u._mon_temp_taunt = True

    elif k == "mon_a_1272_serpent_wind_coil":
        moved = False
        if u.rooted <= 0:
            for dst in (u.slot - 1, u.slot + 1):
                if _is_empty_lane(eng, side, dst):
                    moved = _relocate_unit_to(eng, side, u, dst)
                    break
        if moved:
            _apply_temp_def(u, int(op.get("v1", 5)))
        else:
            _restore_def(eng, side, u, int(op.get("v1", 5)))

    elif k == "mon_a_1295_scattering_shroud_gale":
        t = _opp_unit(eng, opp_side, u.slot) or _strongest(_living(eng, opp_side))
        if t is not None:
            eng._damage_unit(opp_side, t, int(op.get("v1", 6)), source_side=side, killer_unit=u)
            if t.deff > 0 and not eng.done:
                _push_adj_left_first(eng, opp_side, t)
        if _opp_lane_empty(eng, opp_side, u.slot) and not eng.done:
            eng._damage_commander(opp_side, int(op.get("face", 4)), source_side=side)

    elif k == "mon_a_1302_runic_wind_swap":
        cand = [au for au in _living(eng, side) if au is not u and au.rooted <= 0]
        partner = _strongest(cand)
        if partner is not None and u.rooted <= 0:
            if _swap_two_units(eng, side, u, partner):
                u.temp_atk_buff += int(op.get("atk", 2))
                partner.temp_atk_buff += int(op.get("atk", 2))
        st = _strongest(_living(eng, opp_side))
        if st is not None and not eng.done:
            eng._damage_unit(opp_side, st, int(op.get("v1", 5)), source_side=side, killer_unit=u)

    elif k == "mon_a_1334_jetstream_surge":
        t = pick_enemy()
        opp_empty = _opp_lane_empty(eng, opp_side, u.slot)
        if t is not None:
            eng._damage_unit(opp_side, t, int(op.get("v2", 10)) if opp_empty else int(op.get("v1", 7)), source_side=side, killer_unit=u)
        if u.deff > 0 and u.rooted <= 0 and not eng.done:
            for dst in range(BOARD_SLOTS):
                if _is_empty_lane(eng, side, dst) and _opp_lane_empty(eng, opp_side, dst):
                    _relocate_unit_to(eng, side, u, dst)
                    break

    elif k == "mon_a_1273_wind_tail_leap":
        moved = False
        if u.rooted <= 0:
            wk = _weakest(_living(eng, opp_side))
            if wk is not None and _is_empty_lane(eng, side, wk.slot):
                moved = _relocate_unit_to(eng, side, u, wk.slot)
            else:
                for dst in range(BOARD_SLOTS):
                    if _is_empty_lane(eng, side, dst):
                        moved = _relocate_unit_to(eng, side, u, dst)
                        break
        t = pick_enemy()
        if t is not None and not eng.done:
            eng._damage_unit(opp_side, t, int(op.get("v2", 11)) if moved else int(op.get("v1", 8)), source_side=side, killer_unit=u)

    elif k == "mon_a_1309_tempest_bough_swap":
        cand = _sort_strongest([au for au in _living(eng, side) if au.rooted <= 0])
        if len(cand) >= 2:
            if _swap_two_units(eng, side, cand[0], cand[1]):
                for au in (cand[0], cand[1]):
                    if au.deff > 0:
                        au.temp_atk_buff += int(op.get("atk", 3))
                        _apply_temp_def(au, int(op.get("v1", 4)))
        else:
            st = _strongest(_living(eng, side))
            if st is not None:
                _apply_temp_def(st, int(op.get("v2", 5)))

    elif k == "mon_a_1309_evasive_leaf_gust":
        eng._heal_commander_with_hooks(side, int(op.get("hp", 6)))
        others = [au for au in _living(eng, side) if au is not u]
        air_o = [au for au in others if au.element == 8]
        ally = _strongest(air_o) if air_o else _strongest(others)
        if ally is not None:
            ally._mon_temp_ev = max(getattr(ally, "_mon_temp_ev", 0), int(op.get("ev", 20)))
        if getattr(eng.players[side], "_mon_relocates_turn", 0) >= 1 and not eng.done:
            eng._draw_card(side, check_deckout=False)

    elif k == "mon_a_1316_phantom_dash":
        cand = [au for au in _living(eng, side) if au is not u and au.rooted <= 0]
        ally = _strongest(cand)
        if ally is not None:
            moved = False
            for dst in range(BOARD_SLOTS):
                if _is_empty_lane(eng, side, dst) and _opp_lane_empty(eng, opp_side, dst):
                    moved = _relocate_unit_to(eng, side, ally, dst)
                    break
            if not moved:
                for dst in range(BOARD_SLOTS):
                    if _is_empty_lane(eng, side, dst):
                        _relocate_unit_to(eng, side, ally, dst)
                        break
            if ally.deff > 0:
                ally.temp_atk_buff += int(op.get("atk", 4))

    elif k == "mon_a_1323_sweeping_axe_vortex":
        opp_c = _opp_unit(eng, opp_side, u.slot)
        for sl in (u.slot - 1, u.slot, u.slot + 1):
            eu = _opp_unit(eng, opp_side, sl)
            if eu is not None and not eng.done:
                eng._damage_unit(opp_side, eu, int(op.get("v1", 6)), source_side=side, killer_unit=u, is_aoe=True)
        if opp_c is not None and opp_c.deff > 0 and not eng.done:
            _push_adj_left_first(eng, opp_side, opp_c)

    elif k == "mon_a_1324_abyssal_current_snatch":
        cand = _sort_strongest([eu for eu in _living(eng, opp_side) if eu.rooted <= 0])
        if len(cand) >= 2:
            _swap_two_units(eng, opp_side, cand[0], cand[1])
            _strip_one_positive_buff(cand[0])
            for eu in (cand[0], cand[1]):
                if eu.deff > 0 and not eng.done:
                    eng._damage_unit(opp_side, eu, int(op.get("v1", 5)), source_side=side, killer_unit=u, is_aoe=True)
        elif len(cand) == 1:
            _strip_one_positive_buff(cand[0])
            eng._damage_unit(opp_side, cand[0], int(op.get("v1", 5)), source_side=side, killer_unit=u)

    elif k == "mon_a_1313_realign_formation":
        cand = _sort_strongest([au for au in _living(eng, side) if au is not u and au.rooted <= 0])[:2]
        for ally in cand:
            for dst in range(BOARD_SLOTS):
                if _is_empty_lane(eng, side, dst):
                    if _relocate_unit_to(eng, side, ally, dst):
                        _restore_def(eng, side, ally, int(op.get("v1", 5)))
                    break
        if not eng.done:
            eng._draw_card(side, check_deckout=False)

    elif k == "mon_a_1314_tri_fusion_vortex":
        top2 = _sort_strongest(_living(eng, opp_side))[:2]
        for eu in top2:
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, int(op.get("v1", 8)), source_side=side, killer_unit=u, is_aoe=True)
        surv = _strongest([eu for eu in top2 if eu.deff > 0 and eu.rooted <= 0])
        if surv is not None and not eng.done:
            _push_adj_left_first(eng, opp_side, surv)
        if getattr(eng, "env_id", -1) == 8 and not eng.done:
            eng._damage_commander(opp_side, int(op.get("face", 5)), source_side=side)

    elif k == "mon_a_1331_spirit_gale_banish":
        t = pick_enemy()
        if t is not None:
            eng._damage_unit(opp_side, t, int(op.get("v1", 7)), source_side=side, killer_unit=u)
            if t.deff > 0 and t.rooted <= 0 and t.tier <= int(op.get("cap", 4)) and not eng.done:
                _bounce_enemy(eng, side, opp_side, t)
            elif not eng.done:
                eng._damage_commander(opp_side, int(op.get("face", 5)), source_side=side)

    elif k == "mon_a_1368_throne_protective_breeze":
        _restore_def(eng, side, u, int(op.get("v1", 6)))
        st_a = _strongest([au for au in _living(eng, side) if au is not u])
        if st_a is not None:
            st_a.temp_atk_buff += int(op.get("atk", 3))
            if not st_a.taunt:
                st_a.stealth = True
                st_a.stealth_turns = max(st_a.stealth_turns, 1)

    elif k == "mon_a_1368_empress_sweeping_tempest":
        for eu in list(_living(eng, opp_side)):
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, int(op.get("v1", 6)), source_side=side, killer_unit=u, is_aoe=True)
        st = _strongest([eu for eu in _living(eng, opp_side) if eu.rooted <= 0])
        if st is not None and not eng.done:
            _push_adj_left_first(eng, opp_side, st)
        eng._heal_commander_with_hooks(side, int(op.get("hp", 5)))

    elif k == "mon_a_1354_mantis_storm_cleave":
        was_empty = _opp_lane_empty(eng, opp_side, u.slot)
        for sl in (u.slot - 1, u.slot, u.slot + 1):
            eu = _opp_unit(eng, opp_side, sl)
            if eu is not None and not eng.done:
                eng._damage_unit(opp_side, eu, int(op.get("v1", 9)), source_side=side, killer_unit=u, is_aoe=True)
        if was_empty and not eng.done:
            eng._damage_commander(opp_side, int(op.get("face", 6)), source_side=side)

    elif k == "mon_a_1369_scattering_cyclone_web":
        top2 = _sort_strongest(_living(eng, opp_side))[:2]
        for eu in top2:
            if eu.deff <= 0 or eng.done:
                continue
            moved = _push_adj_left_first(eng, opp_side, eu)
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, int(op.get("v1", 7)) if moved else int(op.get("v2", 10)), source_side=side, killer_unit=u, is_aoe=True)

    elif k == "mon_a_1369_sky_silk_cocoon":
        if _once_match(u, "1369_cocoon"):
            u.cocoon_turns = max(u.cocoon_turns, 1)
            u._mon_1369_cocoon_pending = True

    elif k == "mon_a_1271_infernal_gale_howl":
        u._mon_temp_ev = max(getattr(u, "_mon_temp_ev", 0), int(op.get("ev", 25)))
        _restore_def(eng, side, u, int(op.get("v1", 8)))
        for eu in list(_living(eng, opp_side)):
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, int(op.get("v2", 8)), source_side=side, killer_unit=u, is_aoe=True)
        st = _strongest([eu for eu in _living(eng, opp_side) if eu.rooted <= 0])
        if st is not None and not eng.done:
            _push_adj_left_first(eng, opp_side, st)

    elif k == "mon_a_1365_chronal_portal_scramble":
        opp_p = eng.players[opp_side]
        # 1. Deterministic board-snapshot shift left by 1 (no 0->5 wrap, Rooted stay, no overwrite); if all 6 occupied -> swap top 2 non-Rooted
        if all(opp_p.board[sl] is not None for sl in range(BOARD_SLOTS)):
            cand = _sort_strongest([eu for eu in _living(eng, opp_side) if eu.rooted <= 0])
            if len(cand) >= 2:
                _swap_two_units(eng, opp_side, cand[0], cand[1])
        else:
            moved_list = []
            for sl in range(1, BOARD_SLOTS):
                eu = opp_p.board[sl]
                if eu is not None and eu.deff > 0 and eu.rooted <= 0 and _is_empty_lane(eng, opp_side, sl - 1):
                    opp_p.board[sl] = None
                    eu.slot = sl - 1
                    opp_p.board[sl - 1] = eu
                    moved_list.append(eu)
            for eu in moved_list:
                if eu.deff > 0 and not eng.done:
                    mon_on_relocate(eng, opp_side, eu)
        # 2. 9 AoE air damage
        for eu in list(_living(eng, opp_side)):
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, int(op.get("v1", 9)), source_side=side, killer_unit=u, is_aoe=True)
        # 3. Bounce strongest surviving non-Rooted Tier <= 5 else 7 face
        st = _strongest([eu for eu in _living(eng, opp_side) if eu.rooted <= 0])
        if st is not None and st.tier <= int(op.get("cap", 5)) and not eng.done:
            _bounce_enemy(eng, side, opp_side, st)
        elif not eng.done:
            eng._damage_commander(opp_side, int(op.get("face", 7)), source_side=side)

    elif k == "mon_a_1296_awaken_storm_sky":
        if getattr(eng, "env_id", -1) == 8 and getattr(eng, "env_level", 0) >= 3:
            eng._draw_card(side, check_deckout=False)
            for au in _living(eng, side):
                if au.element == 8:
                    au.temp_atk_buff += int(op.get("atk", 3))
        else:
            _escalate_element_arena(eng, side, 8)

    elif k == "mon_a_1296_sovereign_void_cyclone":
        empty_e = min(int(op.get("cap", 4)), _empty_lane_count(eng, opp_side))
        aoe_d = int(op.get("v1", 12)) + empty_e * int(op.get("v2", 2))
        for eu in list(_living(eng, opp_side)):
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, aoe_d, source_side=side, killer_unit=u, is_aoe=True)
        for eu in _sort_strongest([x for x in _living(eng, opp_side) if x.rooted <= 0])[:2]:
            if eu.deff > 0 and not eng.done:
                _push_adj_left_first(eng, opp_side, eu)
        if u.deff > 0:
            u.double_strike_temp = True

    elif k == "mon_a_1353_crimson_wind_wing":
        if u.rooted <= 0:
            st = _strongest([eu for eu in _living(eng, opp_side) if _is_empty_lane(eng, side, eu.slot)])
            if st is not None:
                _relocate_unit_to(eng, side, u, st.slot)
        u.taunt = True
        u._mon_temp_taunt = True
        _restore_def(eng, side, u, int(op.get("v1", 10)))
        eng._heal_commander_with_hooks(side, int(op.get("hp", 8)))

    elif k == "mon_a_1353_night_lord_tornado":
        for eu in list(_living(eng, opp_side)):
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, int(op.get("v1", 11)), source_side=side, killer_unit=u, is_aoe=True)
        open_allies = min(int(op.get("cap", 4)), sum(1 for au in _living(eng, side) if _opp_lane_empty(eng, opp_side, au.slot)))
        if open_allies > 0 and not eng.done:
            eng._damage_commander(opp_side, open_allies * int(op.get("face", 3)), source_side=side)
        eng._heal_commander_with_hooks(side, int(op.get("hp", 8)))

    # =================================================================
    # SAND ELEMENT-PATH ACTIVE SKILLS (mon_s_*)
    # =================================================================
    elif k == "mon_s_1383_dune_eye_mirage":
        others = [au for au in _living(eng, side) if au is not u]
        sand_o = [au for au in others if au.element == 9]
        tgt_a = _strongest(sand_o) if sand_o else _strongest(others)
        if tgt_a is not None:
            tgt_a.temp_atk_buff += int(op.get("atk", 3))
        st = _strongest(_living(eng, opp_side))
        if st is not None and not eng.done:
            d = int(op.get("v2", 5)) if _is_wounded(st) else int(op.get("v1", 3))
            eng._damage_unit(opp_side, st, d, source_side=side, killer_unit=u)

    elif k == "mon_s_1386_parasitic_sand_shell":
        _apply_temp_def(u, int(op.get("v1", 4)))
        opp_u = _opp_unit(eng, opp_side, u.slot)
        tgt = opp_u if (opp_u is not None and not opp_u.is_barrier) else _strongest([eu for eu in _living(eng, opp_side) if not eu.is_barrier])
        if tgt is not None:
            was_w = _is_wounded(tgt)
            _apply_bleed(eng, opp_side, tgt, int(op.get("dur", 3)), side)
            if was_w:
                _restore_def(eng, side, u, int(op.get("v2", 3)))

    elif k == "mon_s_1408_jagged_dune_sting":
        t = pick_enemy()
        if t is not None and not eng.done:
            d = int(op.get("v2", 7)) if (_is_wounded(t) or t.bleed_turns > 0) else int(op.get("v1", 4))
            eng._damage_unit(opp_side, t, d, source_side=side, killer_unit=u)

    elif k == "mon_s_1398_adaptive_sand_ward":
        low = _lowest_def_ratio_ally(_living(eng, side))
        if low is not None:
            _restore_def(eng, side, low, int(op.get("v1", 5)))
            _apply_temp_def(low, int(op.get("v2", 3)))
        enemies = _living(eng, opp_side)
        if any(eu.bleed_turns > 0 or eu.blind_turns > 0 for eu in enemies):
            eng._heal_commander_with_hooks(side, int(op.get("hp", 4)))
        if sum(1 for eu in enemies if _is_wounded(eu)) >= 2:
            eng._draw_card(side, check_deckout=False)

    elif k == "mon_s_1418_blinding_dust_wing":
        for eu in _sort_strongest(_living(eng, opp_side))[:2]:
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, int(op.get("v1", 4)), source_side=side, killer_unit=u, is_aoe=True)
                if eu.deff > 0 and not eu.is_barrier and not eu.status_immune and not mon_has_adj_status_immune(eng, opp_side, eu):
                    eng._apply_status(opp_side, eu, "blind", int(op.get("dur", 1)), source_side=side)
        _apply_temp_def(u, int(op.get("v2", 4)))

    elif k == "mon_s_1432_open_wound_scythe":
        wk = _weakest(_living(eng, opp_side))
        if wk is not None and not eng.done:
            d = int(op.get("v2", 8)) if _is_wounded(wk) else int(op.get("v1", 5))
            eng._damage_unit(opp_side, wk, d, source_side=side, killer_unit=u)

    elif k == "mon_s_1432_verdict_perishing_sands":
        t = pick_enemy()
        if t is not None and not eng.done:
            if (t.bleed_turns > 0 or t.blind_turns > 0) and t.deff <= int(op.get("th_f", 10)):
                t._mon_was_wounded_bleed_death = bool(t.deff < t.max_def or t.bleed_turns > 0)
                t._mon_match = set(getattr(t, "_mon_match", set())) | {"773_rebirth", "1453_rebirth"}
                eng._destroy_unit(opp_side, t, killer_side=side, killer_unit=u, cause="ability")
                if not eng.done:
                    eng._damage_commander(opp_side, int(op.get("face", 4)), source_side=side)
            else:
                eng._damage_unit(opp_side, t, int(op.get("v1", 7)), source_side=side, killer_unit=u)

    elif k == "mon_s_1433_imp_quicksand_trap":
        t = pick_enemy()
        if t is not None and not eng.done:
            d = int(op.get("v2", 8)) if (t.bleed_turns > 0 or t.blind_turns > 0) else int(op.get("v1", 5))
            eng._damage_unit(opp_side, t, d, source_side=side, killer_unit=u)
            if t.deff > 0 and not t.status_immune and not mon_has_adj_status_immune(eng, opp_side, t):
                eng._apply_status(opp_side, t, "root", int(op.get("dur", 1)), source_side=side)

    elif k == "mon_s_1392_sandstorm_breath":
        top2 = _sort_strongest(_living(eng, opp_side))[:2]
        surv = []
        for eu in top2:
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, int(op.get("v1", 5)), source_side=side, killer_unit=u, is_aoe=True)
                if eu.deff > 0:
                    surv.append(eu)
                    if not eu.is_barrier and not eu.status_immune and not mon_has_adj_status_immune(eng, opp_side, eu):
                        eng._apply_status(opp_side, eu, "blind", int(op.get("dur", 1)), source_side=side)
        if getattr(eng, "env_id", -1) == 9 and surv and not eng.done:
            st = _strongest([x for x in surv if not x.status_immune and not mon_has_adj_status_immune(eng, opp_side, x)])
            if st is not None:
                eng._apply_status(opp_side, st, "root", int(op.get("dur", 1)), source_side=side)

    elif k == "mon_s_1412_sand_axe_tremor":
        u._mon_temp_dr = max(getattr(u, "_mon_temp_dr", 0), int(op.get("dr", 3)))
        _restore_def(eng, side, u, int(op.get("v1", 6)))
        opp_u = _opp_unit(eng, opp_side, u.slot)
        tgt = opp_u if opp_u is not None else _strongest(_living(eng, opp_side))
        if tgt is not None and not eng.done:
            eng._damage_unit(opp_side, tgt, int(op.get("v2", 5)), source_side=side, killer_unit=u)
            if tgt.deff > 0:
                _apply_bleed(eng, opp_side, tgt, int(op.get("dur", 3)), side)

    elif k == "mon_s_1421_searing_dune_hex":
        t = pick_enemy()
        if t is not None and not eng.done:
            d = int(op.get("v2", 10)) if (t.bleed_turns > 0 or t.blind_turns > 0) else int(op.get("v1", 6))
            eng._damage_unit(opp_side, t, d, source_side=side, killer_unit=u)
            if t.deff > 0:
                _apply_bleed(eng, opp_side, t, int(op.get("dur", 3)), side)

    elif k == "mon_s_1466_sand_cave_shriek":
        for eu in _sort_strongest(_living(eng, opp_side))[:3]:
            if eu.deff > 0 and not eng.done:
                d = int(op.get("v2", 8)) if _is_wounded(eu) else int(op.get("v1", 5))
                eng._damage_unit(opp_side, eu, d, source_side=side, killer_unit=u, is_aoe=True)

    elif k == "mon_s_1387_sandglass_vortex":
        snaps = [(eu, (eu.bleed_turns > 0 or eu.blind_turns > 0)) for eu in _living(eng, opp_side)]
        for eu, flagged in snaps:
            if eu.deff > 0 and not eng.done:
                d = int(op.get("v2", 10)) if flagged else int(op.get("v1", 7))
                eng._damage_unit(opp_side, eu, d, source_side=side, killer_unit=u, is_aoe=True)

    elif k == "mon_s_1435_dune_drain_rite":
        wounded = [eu for eu in _living(eng, opp_side) if _is_wounded(eu)]
        if wounded:
            for eu in list(wounded):
                if eu.deff > 0 and not eng.done:
                    eng._damage_unit(opp_side, eu, int(op.get("v1", 5)), source_side=side, killer_unit=u, is_aoe=True)
        else:
            for eu in _sort_strongest(_living(eng, opp_side))[:2]:
                if eu.deff > 0 and not eng.done:
                    eng._damage_unit(opp_side, eu, int(op.get("v2", 6)), source_side=side, killer_unit=u, is_aoe=True)
                    if eu.deff > 0:
                        _apply_bleed(eng, opp_side, eu, int(op.get("dur", 3)), side)

    elif k == "mon_s_1441_hardened_sand_stand":
        u.taunt = True
        u._mon_temp_taunt = True
        _restore_def(eng, side, u, int(op.get("v1", 6)))
        opp_u = _opp_unit(eng, opp_side, u.slot)
        tgt = opp_u if (opp_u is not None and not opp_u.is_barrier) else _strongest([eu for eu in _living(eng, opp_side) if not eu.is_barrier])
        if tgt is not None and not tgt.status_immune and not mon_has_adj_status_immune(eng, opp_side, tgt):
            eng._apply_status(opp_side, tgt, "blind", int(op.get("dur", 1)), source_side=side)

    elif k == "mon_s_1441_pinning_spear_strike":
        t = pick_enemy()
        if t is not None and not eng.done:
            was_w = _is_wounded(t)
            eng._damage_unit(opp_side, t, int(op.get("v1", 8)), source_side=side, killer_unit=u)
            if t.deff > 0 and not t.status_immune and not mon_has_adj_status_immune(eng, opp_side, t):
                eng._apply_status(opp_side, t, "root", int(op.get("dur", 1)), source_side=side)
            if was_w and not eng.done:
                _restore_def(eng, side, u, int(op.get("v2", 6)))
                eng._damage_commander(opp_side, int(op.get("face", 4)), source_side=side)

    elif k == "mon_s_1447_night_bleed_claw":
        t = pick_enemy()
        if t is not None and not eng.done:
            eng._damage_unit(opp_side, t, int(op.get("v1", 8)), source_side=side, killer_unit=u)
            if t.deff > 0:
                _apply_bleed(eng, opp_side, t, int(op.get("dur", 3)), side)
        if u.deff > 0:
            u.stealth = True
            u.stealth_turns = max(u.stealth_turns, 2)

    elif k == "mon_s_1447_crimson_mirage_exec":
        t = pick_enemy()
        if t is not None and not eng.done:
            if _is_wounded(t) and (t.bleed_turns > 0 or t.blind_turns > 0) and t.deff <= int(op.get("th_f", 16)):
                t._mon_was_wounded_bleed_death = True
                t._mon_match = set(getattr(t, "_mon_match", set())) | {"773_rebirth", "1453_rebirth"}
                eng._destroy_unit(opp_side, t, killer_side=side, killer_unit=u, cause="ability")
                if not eng.done:
                    eng._damage_commander(opp_side, int(op.get("face", 6)), source_side=side)
            else:
                eng._damage_unit(opp_side, t, int(op.get("v1", 11)), source_side=side, killer_unit=u)

    elif k == "mon_s_1463_awaken_desert_throne":
        if getattr(eng, "env_id", -1) == 9 and getattr(eng, "env_level", 0) >= 3:
            _restore_def(eng, side, u, int(op.get("v1", 8)))
            for eu in list(_living(eng, opp_side)):
                if _is_wounded(eu) and eu.deff > 0 and not eng.done:
                    eng._damage_unit(opp_side, eu, int(op.get("v2", 6)), source_side=side, killer_unit=u, is_aoe=True)
        else:
            _escalate_element_arena(eng, side, 9)

    elif k == "mon_s_1468_pinning_burrow_ambush":
        t = pick_enemy()
        if t is not None and not eng.done:
            eng._damage_unit(opp_side, t, int(op.get("v1", 9)), source_side=side, killer_unit=u)
            if t.deff > 0:
                if not t.status_immune and not mon_has_adj_status_immune(eng, opp_side, t):
                    eng._apply_status(opp_side, t, "root", int(op.get("dur", 1)), source_side=side)
                _apply_bleed(eng, opp_side, t, 3, side)

    elif k == "mon_s_1468_desert_devour_jaws":
        t = pick_enemy()
        if t is not None and not eng.done:
            cond = (_is_wounded(t) and t.deff <= int(op.get("th_f", 20))) or ((t.bleed_turns > 0 or t.rooted > 0) and t.deff <= int(op.get("th_i", 18)))
            if cond:
                t._mon_was_wounded_bleed_death = bool(t.deff < t.max_def or t.bleed_turns > 0)
                t._mon_match = set(getattr(t, "_mon_match", set())) | {"773_rebirth", "1453_rebirth"}
                eng._destroy_unit(opp_side, t, killer_side=side, killer_unit=u, cause="ability")
                if not eng.done:
                    eng._damage_commander(opp_side, int(op.get("face", 6)), source_side=side)
            else:
                eng._damage_unit(opp_side, t, int(op.get("v1", 12)), source_side=side, killer_unit=u)

    elif k == "mon_s_1409_gilded_sand_cocoon":
        if _once_match(u, "1409_cocoon"):
            u.cocoon_turns = 1
            u._mon_1409_cocoon_pending = True

    elif k == "mon_s_1453_bone_shard_sandstorm":
        snaps = [(eu, (_is_wounded(eu) or eu.bleed_turns > 0)) for eu in _living(eng, opp_side)]
        for eu, flagged in snaps:
            if eu.deff > 0 and not eng.done:
                d = int(op.get("v2", 14)) if flagged else int(op.get("v1", 10))
                eng._damage_unit(opp_side, eu, d, source_side=side, killer_unit=u, is_aoe=True)
                if eu.deff > 0 and not eu.is_barrier and not eu.status_immune and not mon_has_adj_status_immune(eng, opp_side, eu):
                    eng._apply_status(opp_side, eu, "blind", int(op.get("dur", 1)), source_side=side)

    elif k == "mon_s_1395_dune_warlord_harvest_cry":
        for eu in list(_living(eng, opp_side)):
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, int(op.get("v1", 9)), source_side=side, killer_unit=u, is_aoe=True)
                if eu.deff > 0:
                    _apply_bleed(eng, opp_side, eu, int(op.get("dur", 3)), side)
        w_cnt = min(int(op.get("cap", 4)), sum(1 for eu in _living(eng, opp_side) if _is_wounded(eu)))
        if w_cnt > 0 and not eng.done:
            atk_add = w_cnt * int(op.get("atk", 2))
            for au in _living(eng, side):
                if au.element == 9:
                    au.temp_atk_buff += atk_add
            eng._heal_commander_with_hooks(side, w_cnt * int(op.get("hp", 3)))
        if not eng.done:
            eng._draw_card(side, check_deckout=False)
