# -*- coding: utf-8 -*-
"""
Dedicated Tribe-Path Abyssals Mechanics (`tr_ab_*` — 43 cards, 86 unique ops) for Arena_Lab_V2.
Mirrored 1-to-1 by Unity `TribeMechanicsEngine.Abyssals.cs`.
"""
from __future__ import annotations
from typing import Any, Dict, List, Optional
from .card_model import BOARD_SLOTS, MonsterUnit
from . import mon_mechanics as _m

TRIBE_ABYSSALS = 5


def _is_abyssal(u: Optional[MonsterUnit]) -> bool:
    return bool(u is not None and u.deff > 0 and u.tribe == TRIBE_ABYSSALS)


def _living_abyssals(eng: Any, side: int, exclude: Optional[MonsterUnit] = None) -> List[MonsterUnit]:
    return [u for u in _m._living(eng, side) if u.tribe == TRIBE_ABYSSALS and u is not exclude]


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
        or u.disarm_turns > 0 or u.skill_locked_turns > 0 or u.sleep_turns > 0
    )


def _has_positive_buff(u: Optional[MonsterUnit]) -> bool:
    if u is None or u.deff <= 0:
        return False
    return (
        u.taunt or u.stealth or u.stealth_turns > 0 or u.temp_atk_buff > 0
        or u.temp_def_buff > 0 or u.status_immune_turns > 0 or u.double_strike
        or u.double_strike_temp or u.undying_turns > 0 or u.evasion_turns > 0
        or int(getattr(u, "_tr_ab_evade_charges", 0)) > 0
        or int(getattr(u, "_tr_ab_temp_dr", 0)) > 0
    )


def _grant_evade_1(u: Optional[MonsterUnit]) -> bool:
    if u is None or u.deff <= 0 or u.is_barrier:
        return False
    if int(getattr(u, "_tr_ab_evade_charges", 0)) <= 0:
        u._tr_ab_evade_charges = 1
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
    if u is None or u.deff <= 1 or amt <= 0:
        return 0
    new_def = max(1, u.deff - amt)
    diff = u.deff - new_def
    u.deff = new_def
    return diff


def _cleanse_one_debuff(u: Optional[MonsterUnit]) -> bool:
    if u is None or u.deff <= 0 or not _has_any_debuff(u):
        return False
    for attr in ("frozen", "sleep_turns", "disarm_turns", "skill_locked_turns", "blind_turns",
                 "rooted", "weakened", "contagion_turns", "anti_heal_turns", "vulnerable_turns", "silenced"):
        if int(getattr(u, attr, 0)) > 0:
            setattr(u, attr, 0)
            return True
    if u.burn > 0:
        u.burn = 0; u.burn_turns = 0; return True
    if u.poison > 0:
        u.poison = 0; return True
    if u.bleed > 0:
        u.bleed = 0; u.bleed_turns = 0; return True
    return False


def _strip_one_buff(u: Optional[MonsterUnit]) -> bool:
    if u is None or u.deff <= 0:
        return False
    if int(getattr(u, "_tr_ab_evade_charges", 0)) > 0:
        u._tr_ab_evade_charges = 0
        return True
    if int(getattr(u, "_tr_ab_temp_dr", 0)) > 0:
        u._tr_ab_temp_dr = 0
        return True
    return _m._strip_one_positive_buff(u)


def _strongest_non_barrier(units: List[MonsterUnit]) -> Optional[MonsterUnit]:
    cands = [u for u in units if u.deff > 0 and not u.is_barrier]
    return _m._strongest(cands) if cands else None


def _top_n_strongest(units: List[MonsterUnit], n: int) -> List[MonsterUnit]:
    alive = [u for u in units if u.deff > 0]
    alive.sort(key=lambda x: (_eff_atk(x), x.deff, -x.slot), reverse=True)
    return alive[:n]


def _grant_temp_def_next(u: Optional[MonsterUnit], amt: int) -> None:
    if u is None or u.deff <= 0 or amt <= 0:
        return
    u.max_def += amt
    u.deff += amt
    u._tr_ab_temp_def_next = int(getattr(u, "_tr_ab_temp_def_next", 0)) + amt


def _grant_temp_atk_next(u: Optional[MonsterUnit], amt: int) -> None:
    if u is None or u.deff <= 0 or amt <= 0:
        return
    u.temp_atk_buff += amt
    u._tr_ab_temp_atk_next = int(getattr(u, "_tr_ab_temp_atk_next", 0)) + amt


# --- Shared Token Factories (Single canonical definitions!) ---
def _spawn_abyssal_token(eng: Any, side: int, name: str, atk: int, deff: int, taunt: bool = False, preferred_slot: int = -1) -> Optional[MonsterUnit]:
    p = eng.players[side]
    slot = -1
    if 0 <= preferred_slot < BOARD_SLOTS and p.board[preferred_slot] is None:
        slot = preferred_slot
    else:
        for i in range(BOARD_SLOTS):
            if p.board[i] is None:
                slot = i
                break
    if slot < 0:
        return None
    tok = MonsterUnit(
        card_id=0, name=name, owner=side, slot=slot,
        element=6, tribe=TRIBE_ABYSSALS, playstyle=0, role=0,
        tier=1, mana=1, atk=atk, deff=deff, is_token=True,
    )
    if taunt:
        tok.taunt = True
    p.board[slot] = tok
    return tok


def _spawn_mirror_shard(eng: Any, side: int, preferred_slot: int = -1) -> Optional[MonsterUnit]:
    return _spawn_abyssal_token(eng, side, "Mirror Shard", 3, 5, taunt=True, preferred_slot=preferred_slot)


def _spawn_abyssal_ooze(eng: Any, side: int, preferred_slot: int = -1) -> Optional[MonsterUnit]:
    return _spawn_abyssal_token(eng, side, "Abyssal Ooze", 3, 6, taunt=False, preferred_slot=preferred_slot)


# --- Cross-Card Event Notifications (#499 P1, #987 P2, #1152 P1, #1061 P1, #1219 P2) ---
def _notify_ab_status(eng: Any, side: int, target: Optional[MonsterUnit], kind: str) -> None:
    """kind in ('silence', 'sleep', 'contagion'). Direct ally application only (excludes passive contagion auto-spread)."""
    if eng.done or target is None or target.deff <= 0:
        return
    opp_side = 1 - side
    for h in list(_living_abyssals(eng, side)):
        if h.deff <= 0 or h.is_silenced() or eng.done:
            continue
        for pa in h.passives:
            pk = str(pa.get("kind", ""))
            if pk == "tr_ab_499_p1" and kind in ("silence", "contagion") and _m._once_turn(h, "tr_ab_499_p1", eng.turn):
                if target.deff > 0:
                    eng._damage_unit(opp_side, target, 2, source_side=side, killer_unit=h)
                others = _living_abyssals(eng, side, exclude=h)
                if others:
                    st = _m._strongest(others)
                    if st is not None:
                        st.temp_atk_buff += 2
            elif pk == "tr_ab_987_p2" and kind in ("silence", "sleep") and _m._once_turn(h, "tr_ab_987_p2", eng.turn):
                st = _m._strongest(_m._living(eng, opp_side))
                if st is not None:
                    _reduce_current_def(st, 2)
            elif pk == "tr_ab_1061_p1" and kind in ("silence", "sleep", "contagion") and _m._once_turn(h, "tr_ab_1061_p1", eng.turn):
                unrooted = [e for e in _m._living(eng, opp_side) if not e.is_barrier and e.rooted <= 0]
                if unrooted:
                    _apply_root_raw(_m._strongest(unrooted), 1)
                st = _m._strongest(_m._living(eng, opp_side))
                if st is not None:
                    _reduce_current_def(st, 2)


def _notify_ab_mill(eng: Any, side: int) -> None:
    if eng.done:
        return
    p = eng.players[side]
    opp_side = 1 - side
    # #1152 P1 (1/turn across all copies)
    if int(getattr(p, "_tr_ab_1152_p1_turn", -1)) != eng.turn:
        has_1152 = any(not h.is_silenced() and any(pa.get("kind") == "tr_ab_1152_p1" for pa in h.passives) for h in _living_abyssals(eng, side))
        if has_1152:
            p._tr_ab_1152_p1_turn = eng.turn
            eng._heal_commander_with_hooks(side, 3)
            wk = _m._weakest(_living_abyssals(eng, side))
            if wk is not None:
                gained = int(getattr(wk, "_tr_ab_1152_def_gained", 0))
                add = min(2, max(0, 6 - gained))
                if add > 0:
                    wk.max_def += add; wk.deff += add
                    wk._tr_ab_1152_def_gained = gained + add
    for h in list(_living_abyssals(eng, side)):
        if h.deff <= 0 or h.is_silenced() or eng.done:
            continue
        for pa in h.passives:
            pk = str(pa.get("kind", ""))
            if pk == "tr_ab_987_p2" and _m._once_turn(h, "tr_ab_987_p2", eng.turn):
                st = _m._strongest(_m._living(eng, opp_side))
                if st is not None:
                    _reduce_current_def(st, 2)
            elif pk == "tr_ab_1061_p1" and _m._once_turn(h, "tr_ab_1061_p1", eng.turn):
                unrooted = [e for e in _m._living(eng, opp_side) if not e.is_barrier and e.rooted <= 0]
                if unrooted:
                    _apply_root_raw(_m._strongest(unrooted), 1)
                st = _m._strongest(_m._living(eng, opp_side))
                if st is not None:
                    _reduce_current_def(st, 2)


def _notify_ab_copy_success(eng: Any, side: int) -> None:
    if eng.done:
        return
    p = eng.players[side]
    # #1152 P1 (1/turn across all copies)
    if int(getattr(p, "_tr_ab_1152_p1_turn", -1)) != eng.turn:
        has_1152 = any(not h.is_silenced() and any(pa.get("kind") == "tr_ab_1152_p1" for pa in h.passives) for h in _living_abyssals(eng, side))
        if has_1152:
            p._tr_ab_1152_p1_turn = eng.turn
            eng._heal_commander_with_hooks(side, 3)
            wk = _m._weakest(_living_abyssals(eng, side))
            if wk is not None:
                gained = int(getattr(wk, "_tr_ab_1152_def_gained", 0))
                add = min(2, max(0, 6 - gained))
                if add > 0:
                    wk.max_def += add; wk.deff += add
                    wk._tr_ab_1152_def_gained = gained + add
    # #1219 P2 (1/turn)
    for h in list(_living_abyssals(eng, side)):
        if h.deff <= 0 or h.is_silenced() or eng.done:
            continue
        if any(pa.get("kind") == "tr_ab_1219_p2" for pa in h.passives) and _m._once_turn(h, "tr_ab_1219_p2", eng.turn):
            others = _living_abyssals(eng, side, exclude=h)
            tgt = _m._strongest(others) if others else h
            if tgt is not None:
                _grant_evade_1(tgt)


# --- Canonical Mill & Copy Helpers ---
def _mill_opp(eng: Any, side: int, count: int) -> int:
    """Mill up to `count` cards from top of opponent's deck to opponent's graveyard. Returns actual milled count."""
    opp = eng.players[1 - side]
    milled = 0
    for _ in range(count):
        if not opp.deck:
            break
        cid = opp.deck.pop(0)
        opp.graveyard.append(cid)
        milled += 1
    if milled > 0:
        _notify_ab_mill(eng, side)
    return milled


def _copy_from_opp(eng: Any, side: int, min_tier: int, max_tier: int, source: str = "deck") -> bool:
    """source in ('deck', 'grave', 'grave_then_deck'). Returns True iff a card was actually copied to hand."""
    p = eng.players[side]
    opp = eng.players[1 - side]
    if len(p.hand) >= 10:
        return False
    pools = [opp.deck] if source == "deck" else ([opp.graveyard] if source == "grave" else [opp.graveyard, opp.deck])
    for pool in pools:
        cands = []
        for cid in pool:
            c = eng.db.get(cid)
            if c is not None and min_tier <= c.tier <= max_tier:
                cands.append(cid)
        if cands:
            chosen = eng.rng.choice(cands)
            pre = len(p.hand)
            p.add_to_hand(chosen, drawn_turn=eng.turn)
            if len(p.hand) > pre:
                _notify_ab_copy_success(eng, side)
                return True
            return False
    return False


# --- Status Appliers ---
def _valid_status_target(u: Optional[MonsterUnit]) -> bool:
    return bool(u is not None and u.deff > 0 and not u.is_barrier and not u.status_immune and u.status_immune_turns <= 0)


def _apply_root_raw(u: Optional[MonsterUnit], dur: int) -> bool:
    if not _valid_status_target(u): return False
    u.rooted = max(u.rooted, dur); return True


def _apply_weaken(u: Optional[MonsterUnit], amt: int) -> bool:
    if not _valid_status_target(u): return False
    u.weakened = max(u.weakened, amt); return True


def _apply_vulnerable(u: Optional[MonsterUnit], dur: int) -> bool:
    if not _valid_status_target(u): return False
    u.vulnerable_turns = max(u.vulnerable_turns, dur); return True


def _apply_blind(u: Optional[MonsterUnit], dur: int) -> bool:
    if not _valid_status_target(u): return False
    u.blind_turns = max(u.blind_turns, dur); return True


def _apply_disarm(u: Optional[MonsterUnit], dur: int) -> bool:
    if not _valid_status_target(u): return False
    u.disarm_turns = max(u.disarm_turns, dur); return True


def _apply_skill_lock(u: Optional[MonsterUnit], dur: int) -> bool:
    if not _valid_status_target(u): return False
    u.skill_locked_turns = max(u.skill_locked_turns, dur); return True


def _apply_freeze(u: Optional[MonsterUnit], dur: int) -> bool:
    if not _valid_status_target(u): return False
    u.frozen = max(u.frozen, dur); return True


def _apply_anti_heal(u: Optional[MonsterUnit], dur: int) -> bool:
    if not _valid_status_target(u): return False
    u.anti_heal_turns = max(u.anti_heal_turns, dur); return True


def _apply_burn(u: Optional[MonsterUnit], val: int, dur: int) -> bool:
    if not _valid_status_target(u): return False
    u.burn = max(u.burn, val); u.burn_turns = max(u.burn_turns, dur); return True


def _apply_poison(u: Optional[MonsterUnit], val: int) -> bool:
    if not _valid_status_target(u): return False
    u.poison = max(u.poison, val); return True


def _apply_bleed(u: Optional[MonsterUnit], val: int, dur: int) -> bool:
    if not _valid_status_target(u): return False
    u.bleed = max(u.bleed, val); u.bleed_turns = max(u.bleed_turns, dur); return True


def _apply_silence(eng: Any, side: int, u: Optional[MonsterUnit], dur: int) -> bool:
    if not _valid_status_target(u): return False
    u.silenced = max(u.silenced, dur)
    _notify_ab_status(eng, side, u, "silence")
    return True


def _apply_sleep(eng: Any, side: int, u: Optional[MonsterUnit], dur: int) -> bool:
    if not _valid_status_target(u): return False
    u.sleep_turns = max(u.sleep_turns, dur)
    _notify_ab_status(eng, side, u, "sleep")
    return True


def _apply_contagion(eng: Any, side: int, u: Optional[MonsterUnit], dur: int) -> bool:
    if not _valid_status_target(u): return False
    u.contagion_turns = max(u.contagion_turns, dur)
    _notify_ab_status(eng, side, u, "contagion")
    return True


def _try_607_p1(eng: Any, side: int, u: MonsterUnit) -> None:
    """#607 P1: Once per match on summon or EOT. Do NOT consume charge or fallback if 3+ enemies & no empty slot."""
    if getattr(u, "_tr_ab_607_used", False) or u.deff <= 0 or u.is_silenced():
        return
    enemies = _m._living(eng, 1 - side)
    if len(enemies) >= 3:
        if _spawn_mirror_shard(eng, side) is not None:
            u._tr_ab_607_used = True
    elif 1 <= len(enemies) <= 2:
        others = _living_abyssals(eng, side, exclude=u)
        if others:
            st = _m._strongest(others)
            if st is not None:
                gained = int(getattr(st, "_tr_ab_607_def_gained", 0))
                add = min(3, max(0, 6 - gained))
                if add > 0:
                    st.max_def += add; st.deff += add
                    st._tr_ab_607_def_gained = gained + add
                _grant_evade_1(st)
                u._tr_ab_607_used = True


# =====================================================================
# 1. ON SUMMON
# =====================================================================
def ab_on_summon(eng: Any, side: int, u: MonsterUnit) -> None:
    if eng.done or u is None or u.deff <= 0 or u.is_silenced():
        return
    opp_side = 1 - side
    enemies = _m._living(eng, opp_side)
    for pa in u.passives:
        k = str(pa.get("kind", ""))
        if k in ("tr_ab_819_p1", "tr_ab_657_p1", "tr_ab_1206_p1", "tr_ab_585_p1", "tr_ab_1158_p1", "tr_ab_1243_p1", "tr_ab_1457_p1", "tr_ab_933_p1"):
            u.taunt = True
        elif k in ("tr_ab_1279_p1", "tr_ab_864_p1", "tr_ab_809_p1", "tr_ab_1227_p1"):
            u.haste = True
        elif k == "tr_ab_1318_p1":
            _grant_evade_1(u)
        elif k == "tr_ab_671_p1":
            st = _strongest_non_barrier(enemies)
            if st is not None:
                _apply_contagion(eng, side, st, 3)
        elif k == "tr_ab_987_p1":
            st = _strongest_non_barrier(enemies)
            if st is not None:
                _apply_root_raw(st, 1)
                _apply_vulnerable(st, 1)
        elif k == "tr_ab_1072_p1":
            _mill_opp(eng, side, 2)
        elif k == "tr_ab_912_p1":
            if any(e.frozen > 0 or e.sleep_turns > 0 or e.contagion_turns > 0 for e in enemies):
                u.stealth_turns = max(u.stealth_turns, 1)
        elif k == "tr_ab_936_p1":
            if enemies:
                max_e_atk = max(_eff_atk(e) for e in enemies)
                my_atk = _eff_atk(u)
                if max_e_atk > my_atk:
                    gain = max(1, min(6, (max_e_atk - my_atk) // 2))
                    _grant_temp_atk_next(u, gain)
        elif k == "tr_ab_607_p1":
            _try_607_p1(eng, side, u)


# =====================================================================
# 2. TURN START & TURN END
# =====================================================================
def ab_on_turn_start(eng: Any, side: int) -> None:
    for u in _m._living(eng, side):
        td = int(getattr(u, "_tr_ab_temp_def_next", 0))
        if td > 0:
            u.max_def = max(1, u.max_def - td)
            u.deff = min(u.deff, u.max_def)
            u._tr_ab_temp_def_next = 0
        if int(getattr(u, "_tr_ab_temp_dr", 0)) > 0:
            u._tr_ab_temp_dr = 0
        if getattr(u, "_tr_ab_temp_taunt", False):
            u._tr_ab_temp_taunt = False
            if not any(pa.get("kind") in ("taunt", "tr_ab_819_p1", "tr_ab_657_p1", "tr_ab_1206_p1", "tr_ab_585_p1", "tr_ab_1158_p1", "tr_ab_1243_p1", "tr_ab_1457_p1", "tr_ab_933_p1") for pa in u.passives):
                u.taunt = False
        carry_atk = int(getattr(u, "_tr_ab_temp_atk_next", 0))
        if carry_atk > 0:
            u.temp_atk_buff += carry_atk
            u._tr_ab_temp_atk_next = 0


def ab_on_turn_end_pre_burn(eng: Any, side: int) -> None:
    if eng.done:
        return
    opp_side = 1 - side
    opp_p = eng.players[opp_side]
    for u in list(_living_abyssals(eng, side)):
        if u.deff <= 0 or u.is_silenced() or eng.done:
            continue
        enemies = _m._living(eng, opp_side)
        for pa in u.passives:
            k = str(pa.get("kind", ""))
            if k == "tr_ab_671_p1" and _m._once_turn(u, "tr_ab_671_eot", eng.turn):
                if any(e.contagion_turns > 0 or e.poison > 0 or e.silenced > 0 for e in enemies):
                    wounded = [h for h in _living_abyssals(eng, side) if h.deff < h.max_def]
                    if wounded:
                        _restore_missing_def(_m._weakest(wounded), 3)
                    else:
                        eng._heal_commander_with_hooks(side, 2)
            elif k == "tr_ab_1072_p1" and _m._once_turn(u, "tr_ab_1072_eot", eng.turn):
                if len(opp_p.graveyard) >= 5:
                    others = _living_abyssals(eng, side, exclude=u)
                    if others:
                        _grant_temp_atk_next(_m._strongest(others), 2)
                    eng._damage_commander(opp_side, 2, source_side=side)
            elif k == "tr_ab_915_p1" and _m._once_turn(u, "tr_ab_915_eot", eng.turn):
                if any(e.frozen > 0 or e.sleep_turns > 0 or e.silenced > 0 for e in enemies):
                    others = _living_abyssals(eng, side, exclude=u)
                    if others:
                        st = _m._strongest(others)
                        if st is not None:
                            _grant_temp_atk_next(st, 3)
                            st._tr_ab_temp_dr = max(int(getattr(st, "_tr_ab_temp_dr", 0)), 2)
                else:
                    st_e = _strongest_non_barrier(enemies)
                    if st_e is not None:
                        _apply_weaken(st_e, 2)
            elif k == "tr_ab_1158_p2" and _m._once_turn(u, "tr_ab_1158_p2", eng.turn):
                cnt = sum(1 for e in enemies if e.contagion_turns > 0)
                if cnt > 0:
                    _restore_missing_def(u, min(6, cnt * 2))
                    eng._damage_commander(opp_side, min(3, cnt), source_side=side)
            elif k == "tr_ab_607_p1":
                _try_607_p1(eng, side, u)
            elif k == "tr_ab_933_p2" and _m._once_turn(u, "tr_ab_933_p2", eng.turn):
                uniq_inf = sum(1 for e in enemies if e.contagion_turns > 0 or e.frozen > 0 or e.sleep_turns > 0 or e.silenced > 0)
                if uniq_inf >= 2:
                    _restore_missing_def(u, 6)
                    eng._draw_card(side, check_deckout=False)
                else:
                    st_e = _strongest_non_barrier(enemies)
                    if st_e is not None:
                        _apply_freeze(st_e, 1)


# =====================================================================
# 3. MANUAL ACTIVE SKILL HOOK
# =====================================================================
def ab_on_manual_skill_pre(eng: Any, side: int, caster: Optional[MonsterUnit]) -> None:
    if eng.done or caster is None:
        return
    opp_side = 1 - side
    opp_p = eng.players[opp_side]

    # A) Enemy monster manual skill -> triggers opponent's #819 P2, #1152 P2, #557 P1 (each 1/turn across all copies!)
    ab_opp = _living_abyssals(eng, opp_side)
    if ab_opp:
        if int(getattr(opp_p, "_tr_ab_819_p2_turn", -1)) != eng.turn:
            src819 = next((h for h in ab_opp if not h.is_silenced() and any(pa.get("kind") == "tr_ab_819_p2" for pa in h.passives)), None)
            if src819 is not None:
                opp_p._tr_ab_819_p2_turn = eng.turn
                if caster.deff > 0:
                    eng._damage_unit(side, caster, 3, source_side=opp_side, killer_unit=src819)
                _mill_opp(eng, opp_side, 1)
        if int(getattr(opp_p, "_tr_ab_1152_p2_turn", -1)) != eng.turn:
            src1152 = next((h for h in ab_opp if not h.is_silenced() and any(pa.get("kind") == "tr_ab_1152_p2" for pa in h.passives)), None)
            if src1152 is not None:
                opp_p._tr_ab_1152_p2_turn = eng.turn
                if caster.deff > 0:
                    _apply_vulnerable(caster, 1)
        if int(getattr(opp_p, "_tr_ab_557_p1_turn", -1)) != eng.turn:
            src557 = next((h for h in ab_opp if not h.is_silenced() and any(pa.get("kind") == "tr_ab_557_p1" for pa in h.passives)), None)
            if src557 is not None:
                opp_p._tr_ab_557_p1_turn = eng.turn
                if caster.deff > 0:
                    _apply_burn(caster, 3, 2)
                eng._damage_commander(side, 3, source_side=opp_side)

    # B) #1219 P2 when #1219 itself activates a manual Active Skill
    if _is_abyssal(caster) and not caster.is_silenced():
        if any(pa.get("kind") == "tr_ab_1219_p2" for pa in caster.passives) and _m._once_turn(caster, "tr_ab_1219_p2", eng.turn):
            others = _living_abyssals(eng, side, exclude=caster)
            tgt = _m._strongest(others) if others else caster
            if tgt is not None:
                _grant_evade_1(tgt)


# =====================================================================
# 4. COMBAT ATTACK BONUS & PRE-HIT SNAPSHOTS
# =====================================================================
def ab_attack_bonus_dmg(eng: Any, side: int, attacker: MonsterUnit, defender: MonsterUnit) -> int:
    if eng.done or attacker is None or defender is None or attacker.deff <= 0:
        return 0
    opp_side = 1 - side
    opp_p = eng.players[opp_side]
    bonus = 0

    attacker._tr_ab_pre_mental = (defender.silenced > 0 or defender.sleep_turns > 0 or defender.contagion_turns > 0 or defender.skill_locked_turns > 0)
    attacker._tr_ab_pre_sil_slp = (defender.silenced > 0 or defender.sleep_turns > 0)
    attacker._tr_ab_pre_slp_v_b = (defender.sleep_turns > 0 or defender.vulnerable_turns > 0 or defender.blind_turns > 0)
    attacker._tr_ab_pre_c_s_v = (defender.contagion_turns > 0 or defender.silenced > 0 or defender.vulnerable_turns > 0)
    attacker._tr_ab_pre_f_s_s = (defender.frozen > 0 or defender.sleep_turns > 0 or defender.silenced > 0)
    attacker._tr_ab_pre_s_f_c = (defender.silenced > 0 or defender.frozen > 0 or defender.contagion_turns > 0)
    attacker._tr_ab_pre_c_p = (defender.contagion_turns > 0 or defender.poison > 0)
    attacker._tr_ab_pre_buffed = _has_positive_buff(defender)
    attacker._tr_ab_pre_atk_higher = (_eff_atk(defender) > _eff_atk(attacker))
    attacker._tr_ab_pre_opp_grave = len(opp_p.graveyard)
    attacker._tr_ab_pre_opp_deck_empty = (len(opp_p.deck) == 0)

    if attacker.is_silenced():
        return 0

    for pa in attacker.passives:
        k = str(pa.get("kind", ""))
        if k == "tr_ab_476_p1":
            if attacker._tr_ab_pre_mental and _m._once_turn(attacker, "tr_ab_476_p1", eng.turn):
                bonus += 4
                attacker._tr_ab_476_armed = True
        elif k == "tr_ab_687_p1":
            if attacker._tr_ab_pre_atk_higher and _m._once_turn(attacker, "tr_ab_687_p1", eng.turn):
                bonus += 4
                attacker._tr_ab_687_armed = True
        elif k == "tr_ab_1197_p1":
            if attacker._tr_ab_pre_atk_higher and _m._once_turn(attacker, "tr_ab_1197_p1", eng.turn):
                diff = _eff_atk(defender) - _eff_atk(attacker)
                bonus += max(1, min(5, diff // 2))
                attacker._tr_ab_1197_armed = True
        elif k == "tr_ab_1279_p1":
            if attacker._tr_ab_pre_slp_v_b:
                bonus += 4
        elif k == "tr_ab_1384_p1":
            if not defender.is_barrier and attacker._tr_ab_pre_c_s_v:
                bonus += 4
                attacker._tr_ab_1384_armed = True
        elif k == "tr_ab_788_p1":
            bonus += min(6, attacker._tr_ab_pre_opp_grave // 2)
            if any(e.silenced > 0 or e.skill_locked_turns > 0 for e in _m._living(eng, opp_side)):
                attacker._tr_temp_pierce = True
        elif k == "tr_ab_912_p1":
            if attacker._tr_ab_pre_f_s_s:
                attacker._tr_temp_pierce = True
                bonus += 5
        elif k == "tr_ab_533_p1":
            if _m._once_turn(attacker, "tr_ab_533_p1", eng.turn):
                if attacker._tr_ab_pre_buffed:
                    _strip_one_buff(defender)
                    attacker.temp_atk_buff += 4
                    attacker._tr_temp_pierce = True
                    attacker._tr_ab_533_burn_armed = False
                else:
                    attacker._tr_ab_533_burn_armed = bool(_living_abyssals(eng, side, exclude=attacker))
        elif k == "tr_ab_738_p1":
            if _m._once_turn(attacker, "tr_ab_738_p1", eng.turn):
                if attacker._tr_ab_pre_c_p:
                    bonus += 5
                    _restore_missing_def(attacker, 4)
                    attacker._tr_ab_738_contagion_armed = False
                else:
                    attacker._tr_ab_738_contagion_armed = True
        elif k == "tr_ab_864_p1":
            if defender.deff > attacker.deff or len(defender.actives) > 0:
                attacker._tr_temp_pierce = True
                bonus += 5
        elif k == "tr_ab_1109_p1":
            if _living_abyssals(eng, side, exclude=attacker):
                attacker.temp_cleave_1t = True
        elif k == "tr_ab_809_p1":
            cond = (defender.silenced > 0 or defender.sleep_turns > 0 or defender.skill_locked_turns > 0 or defender.vulnerable_turns > 0 or attacker._tr_ab_pre_opp_grave >= 8)
            if cond:
                attacker._tr_temp_pierce = True
                bonus += 5
        elif k == "tr_ab_1219_p1":
            if _m._once_turn(attacker, "tr_ab_1219_p1", eng.turn):
                enemies = _m._living(eng, opp_side)
                max_e = max((_eff_atk(e) for e in enemies), default=0)
                my_a = _eff_atk(attacker)
                if max_e > my_a:
                    bonus += max(1, min(6, (max_e - my_a) // 2))
                else:
                    attacker._tr_temp_pierce = True
        elif k == "tr_ab_636_p1":
            bonus += min(8, attacker._tr_ab_pre_opp_grave // 2)
            if attacker._tr_ab_pre_opp_grave >= 10 or attacker._tr_ab_pre_opp_deck_empty:
                attacker.temp_cleave_1t = True
                attacker._tr_temp_pierce = True
        elif k == "tr_ab_1227_p1":
            attacker._tr_temp_pierce = True
            bonus += 8 if attacker._tr_ab_pre_opp_deck_empty else min(8, attacker._tr_ab_pre_opp_grave // 2)

    return bonus


# =====================================================================
# 5. AFTER COMBAT ATTACK, ON UNIT DEATH & ON HIT LEADER
# =====================================================================
def ab_on_attack_after(eng: Any, side: int, attacker: MonsterUnit, defender: Optional[MonsterUnit]) -> None:
    if eng.done or attacker is None:
        return
    opp_side = 1 - side

    # #659 P1: allied Abyssal attacked pre-Silenced or pre-Slept enemy
    if _is_abyssal(attacker) and defender is not None and getattr(attacker, "_tr_ab_pre_sil_slp", False):
        for h in list(_living_abyssals(eng, side)):
            if h.deff > 0 and not h.is_silenced() and any(pa.get("kind") == "tr_ab_659_p1" for pa in h.passives):
                if _m._once_turn(h, "tr_ab_659_p1", eng.turn):
                    others_e = [e for e in _m._living(eng, opp_side) if e is not defender]
                    if others_e:
                        _reduce_current_def(_m._strongest(others_e), 3)
                    h._tr_ab_temp_dr = max(int(getattr(h, "_tr_ab_temp_dr", 0)), 2)

    if attacker.is_silenced():
        return

    for pa in attacker.passives:
        k = str(pa.get("kind", ""))
        if k == "tr_ab_476_p1" and getattr(attacker, "_tr_ab_476_armed", False):
            attacker._tr_ab_476_armed = False
            if defender is not None and defender.deff > 0:
                _apply_burn(defender, 2, 2)
        elif k == "tr_ab_687_p1" and getattr(attacker, "_tr_ab_687_armed", False):
            attacker._tr_ab_687_armed = False
            if defender is not None and defender.deff > 0:
                _apply_poison(defender, 2)
        elif k == "tr_ab_1197_p1" and getattr(attacker, "_tr_ab_1197_armed", False):
            attacker._tr_ab_1197_armed = False
            if defender is not None and defender.deff > 0:
                _strip_one_buff(defender)
        elif k == "tr_ab_1384_p1" and getattr(attacker, "_tr_ab_1384_armed", False):
            attacker._tr_ab_1384_armed = False
            if defender is not None and defender.deff > 0:
                _apply_bleed(defender, 2, 2)
        elif k == "tr_ab_936_p2" and attacker.deff > 0 and defender is not None:
            if not getattr(attacker, "_tr_ab_936_shard_used", False) and getattr(attacker, "_tr_ab_pre_s_f_c", False):
                if _spawn_mirror_shard(eng, side) is not None:
                    attacker._tr_ab_936_shard_used = True
        elif k == "tr_ab_533_p1" and getattr(attacker, "_tr_ab_533_burn_armed", False):
            attacker._tr_ab_533_burn_armed = False
            if defender is not None and defender.deff > 0:
                _apply_burn(defender, 3, 2)
        elif k == "tr_ab_738_p1" and getattr(attacker, "_tr_ab_738_contagion_armed", False):
            attacker._tr_ab_738_contagion_armed = False
            if defender is not None and defender.deff > 0:
                _apply_contagion(eng, side, defender, 4)
        elif k == "tr_ab_1227_p1":
            if defender is not None and defender.deff > 0:
                _strip_one_buff(defender)


def ab_on_unit_death(eng: Any, owner_side: int, u: MonsterUnit, killer_side: int, killer_unit: Optional[MonsterUnit]) -> None:
    if eng.done or u is None:
        return
    # A) #687 P2: Original card dies while another allied Abyssal is alive -> spawn Abyssal Ooze (3/6) + Contagion (2T) on killer
    if not u.is_token and not u.is_clone and not u.is_silenced():
        if any(pa.get("kind") == "tr_ab_687_p2" for pa in u.passives):
            if _living_abyssals(eng, owner_side, exclude=u):
                _spawn_abyssal_ooze(eng, owner_side, preferred_slot=u.slot)
                if killer_unit is not None and killer_unit.deff > 0 and killer_side != owner_side:
                    _apply_contagion(eng, owner_side, killer_unit, 2)

    # B) Killer-side Abyssal on-kill passives (includes primary & Cleave kills, AFTER enemy enters graveyard!)
    if killer_unit is None or killer_unit.deff <= 0 or killer_unit.is_silenced() or killer_side == owner_side:
        return
    opp_p = eng.players[owner_side]
    for pa in killer_unit.passives:
        k = str(pa.get("kind", ""))
        if k == "tr_ab_1279_p2" and _m._once_turn(killer_unit, "tr_ab_1279_p2", eng.turn):
            _mill_opp(eng, killer_side, 2)
            killer_unit.stealth_turns = max(killer_unit.stealth_turns, 1)
        elif k == "tr_ab_912_p1" and _m._once_turn(killer_unit, "tr_ab_912_kill", eng.turn):
            eng._heal_commander_with_hooks(killer_side, 4)
        elif k == "tr_ab_864_p1" and _m._once_turn(killer_unit, "tr_ab_864_kill", eng.turn):
            rem = _strongest_non_barrier(_m._living(eng, owner_side))
            if rem is not None:
                _apply_silence(eng, killer_side, rem, 1)
        elif k == "tr_ab_1109_p2" and _m._once_turn(killer_unit, "tr_ab_1109_p2", eng.turn):
            if len(opp_p.graveyard) >= 6:
                gained = int(getattr(killer_unit, "_tr_ab_1109_gained", 0))
                add = min(3, max(0, 6 - gained))
                if add > 0:
                    killer_unit.atk += add; killer_unit.max_def += add; killer_unit.deff += add
                    killer_unit._tr_ab_1109_gained = gained + add
                eng._heal_commander_with_hooks(killer_side, 3)
            else:
                _mill_opp(eng, killer_side, 2)
        elif k == "tr_ab_809_p2" and _m._once_turn(killer_unit, "tr_ab_809_p2", eng.turn):
            if len(opp_p.deck) == 0:
                eng._damage_commander(owner_side, 5, source_side=killer_side)
                killer_unit.stealth_turns = max(killer_unit.stealth_turns, 1)
            else:
                _mill_opp(eng, killer_side, 2)
        elif k == "tr_ab_1227_p2" and _m._once_turn(killer_unit, "tr_ab_1227_p2", eng.turn):
            eng._damage_commander(owner_side, 5, source_side=killer_side)
            _grant_evade_1(killer_unit)
            if not getattr(killer_unit, "_tr_ab_1227_shard_used", False):
                if _spawn_mirror_shard(eng, killer_side) is not None:
                    killer_unit._tr_ab_1227_shard_used = True


def ab_on_hit_leader(eng: Any, side: int, attacker: Optional[MonsterUnit]) -> None:
    if eng.done or attacker is None or attacker.deff <= 0 or attacker.is_silenced():
        return
    if any(pa.get("kind") == "tr_ab_1227_p2" for pa in attacker.passives):
        if _m._once_turn(attacker, "tr_ab_1227_p2", eng.turn):
            eng._damage_commander(1 - side, 5, source_side=side)
            _grant_evade_1(attacker)
            if not getattr(attacker, "_tr_ab_1227_shard_used", False):
                if _spawn_mirror_shard(eng, side) is not None:
                    attacker._tr_ab_1227_shard_used = True


# =====================================================================
# 6. COMBAT DR, ON DEFENDED, EVASION & ON EVADE
# =====================================================================
def ab_get_combat_dmg_reduce(defender: MonsterUnit) -> int:
    if defender is None or defender.deff <= 0:
        return 0
    red = int(getattr(defender, "_tr_ab_temp_dr", 0))
    if not defender.is_silenced():
        for pa in defender.passives:
            if pa.get("kind") in ("tr_ab_1404_p1", "tr_ab_1061_p2", "tr_ab_1243_p1", "tr_ab_933_p1"):
                red += 2
    return red


def ab_on_combat_defended(eng: Any, def_side: int, defender: MonsterUnit, atk_side: int, attacker: MonsterUnit, actual_dealt: int) -> None:
    if eng.done or defender is None or defender.deff <= 0 or defender.is_silenced():
        return
    atk_p = eng.players[atk_side]
    atk_eff = _eff_atk(attacker)
    def_eff = _eff_atk(defender)

    for pa in defender.passives:
        k = str(pa.get("kind", ""))
        if k == "tr_ab_819_p1" and _m._once_turn(defender, "tr_ab_819_p1", eng.turn):
            if attacker is not None and attacker.deff > 0:
                _apply_silence(eng, def_side, attacker, 1)
        elif k == "tr_ab_657_p1" and _m._once_turn(defender, "tr_ab_657_p1", eng.turn):
            if attacker is not None and attacker.deff > 0:
                eng._damage_unit(atk_side, attacker, 3, source_side=def_side, killer_unit=defender)
                if attacker.deff > 0:
                    _apply_weaken(attacker, 2)
        elif k == "tr_ab_657_p2" and not getattr(defender, "_tr_ab_657_shard_used", False):
            if _spawn_mirror_shard(eng, def_side) is not None:
                defender._tr_ab_657_shard_used = True
        elif k == "tr_ab_1206_p1" and _m._once_turn(defender, "tr_ab_1206_p1", eng.turn):
            if attacker is not None and attacker.deff > 0:
                _apply_blind(attacker, 1)
            _restore_missing_def(defender, 3)
        elif k == "tr_ab_1318_p1" and _m._once_turn(defender, "tr_ab_1318_p1", eng.turn):
            if attacker is not None and attacker.deff > 0:
                _apply_contagion(eng, def_side, attacker, 4)
            others = _living_abyssals(eng, def_side, exclude=defender)
            if others:
                _restore_missing_def(_m._weakest(others), 3)
        elif k == "tr_ab_1384_p2" and not getattr(defender, "_tr_ab_1384_veil_used", False):
            # Trigger on first actual transition from Full DEF to Wounded
            if actual_dealt > 0 and defender.deff < defender.max_def and (defender.deff + actual_dealt) >= defender.max_def:
                defender._tr_ab_1384_veil_used = True
                defender.stealth_turns = max(defender.stealth_turns, 1)
                _mill_opp(eng, def_side, 1)
        elif k == "tr_ab_585_p1" and _m._once_turn(defender, "tr_ab_585_p1", eng.turn):
            if attacker is not None and attacker.deff > 0:
                _apply_weaken(attacker, 2)
            _grant_temp_atk_next(defender, 2)
            if len(atk_p.graveyard) >= 6:
                _restore_missing_def(defender, 4)
        elif k == "tr_ab_1158_p1" and actual_dealt > 0 and attacker is not None and attacker.deff > 0:
            key = f"tr_ab_1158_p1_{id(attacker)}"
            if _m._once_turn(defender, key, eng.turn):
                _apply_contagion(eng, def_side, attacker, 4)
        elif k == "tr_ab_1404_p1" and _m._once_turn(defender, "tr_ab_1404_p1", eng.turn):
            if attacker is not None and attacker.deff > 0:
                _apply_root_raw(attacker, 1)
            if atk_eff > def_eff:
                _restore_missing_def(defender, 4)
                if attacker is not None and attacker.deff > 0:
                    _apply_bleed(attacker, 2, 2)
        elif k == "tr_ab_1243_p2" and _m._once_turn(defender, "tr_ab_1243_p2", eng.turn):
            pre_no_sk_or_sil = (attacker is not None and (len(attacker.actives) == 0 or attacker.silenced > 0))
            if attacker is not None and attacker.deff > 0:
                _apply_silence(eng, def_side, attacker, 1)
                _apply_blind(attacker, 1)
            _restore_missing_def(defender, 5)
            if pre_no_sk_or_sil:
                eng._damage_commander(atk_side, 4, source_side=def_side)
        elif k == "tr_ab_1457_p1" and _m._once_turn(defender, "tr_ab_1457_p1", eng.turn):
            if attacker is not None and attacker.deff > 0:
                _apply_contagion(eng, def_side, attacker, 4)
                _apply_bleed(attacker, 3, 2)
            _restore_missing_def(defender, 5)
            if not getattr(defender, "_tr_ab_1457_ooze_used", False) and len(atk_p.graveyard) >= 8:
                if _spawn_abyssal_ooze(eng, def_side) is not None:
                    defender._tr_ab_1457_ooze_used = True
        elif k == "tr_ab_933_p1" and actual_dealt > 0 and attacker is not None and attacker.deff > 0:
            key = f"tr_ab_933_p1_{id(attacker)}"
            if _m._once_turn(defender, key, eng.turn):
                _apply_contagion(eng, def_side, attacker, 4)


def ab_get_evasion_bonus(u: MonsterUnit) -> int:
    if u is None or u.deff <= 0:
        return 0
    return 100 if int(getattr(u, "_tr_ab_evade_charges", 0)) > 0 else 0


def ab_on_evade(eng: Any, def_side: int, evader: MonsterUnit, atk_side: int, attacker: Optional[MonsterUnit]) -> None:
    if eng.done or evader is None or evader.deff <= 0:
        return
    if int(getattr(evader, "_tr_ab_evade_charges", 0)) > 0:
        evader._tr_ab_evade_charges = 0
    if evader.is_silenced():
        return
    if any(pa.get("kind") == "tr_ab_1318_p1" for pa in evader.passives) and _m._once_turn(evader, "tr_ab_1318_p1", eng.turn):
        if attacker is not None and attacker.deff > 0:
            _apply_contagion(eng, def_side, attacker, 4)
            if attacker.deff > 0 and not eng.done:
                eng._damage_unit(1 - def_side, attacker, 4, source_side=def_side, killer_unit=evader)
        others = [au for au in _m._living(eng, def_side) if au is not evader]
        if others:
            _restore_missing_def(_m._weakest(others), 7)


# =====================================================================
# 7. ACTIVE SKILLS (34 UNIQUE tr_ab_*_a* OPS)
# =====================================================================
def ab_execute_active(eng: Any, side: int, u: MonsterUnit, op: Dict[str, Any], target_slot: int = -1) -> bool:
    k = str(op.get("kind", ""))
    if not k.startswith("tr_ab_"):
        return False
    opp_side = 1 - side
    p = eng.players[side]
    opp_p = eng.players[opp_side]
    enemies = _m._living(eng, opp_side)
    other_abs = _living_abyssals(eng, side, exclude=u)

    if k == "tr_ab_476_a1":
        st = _m._strongest(enemies)
        if st is not None:
            eng._damage_unit(opp_side, st, 4, source_side=side, killer_unit=u)
            _mill_opp(eng, side, 1)
            if other_abs and st.deff > 0:
                _apply_vulnerable(st, 1)
        else:
            _mill_opp(eng, side, 1)
        return True

    if k == "tr_ab_582_a1":
        st = _m._strongest(enemies)
        if st is not None:
            eng._damage_unit(opp_side, st, 4, source_side=side, killer_unit=u)
        _copy_from_opp(eng, side, 1, 2, source="deck")
        if other_abs:
            others_nb = [e for e in _m._living(eng, opp_side) if e is not st and not e.is_barrier]
            if others_nb:
                _apply_sleep(eng, side, _m._weakest(others_nb), 1)
        return True

    if k == "tr_ab_1098_a1":
        st = _strongest_non_barrier(enemies)
        if st is not None:
            pre_cond = (st.contagion_turns > 0 or st.silenced > 0 or st.sleep_turns > 0)
            _apply_silence(eng, side, st, 1)
            _apply_vulnerable(st, 1)
            _mill_opp(eng, side, 2)
            if pre_cond and st.deff > 0:
                eng._damage_unit(opp_side, st, 4, source_side=side, killer_unit=u)
                eng._heal_commander_with_hooks(side, 2)
        else:
            _mill_opp(eng, side, 2)
        return True

    if k == "tr_ab_499_a1":
        st = _m._strongest(enemies)
        if st is not None:
            pre_cond = (st.contagion_turns > 0 or st.silenced > 0 or st.sleep_turns > 0)
            snap_deb = [e for e in enemies if not e.is_barrier and _has_any_debuff(e)]
            eng._damage_unit(opp_side, st, 4, source_side=side, killer_unit=u)
            if pre_cond:
                for e in snap_deb:
                    if e.deff > 0:
                        _apply_burn(e, 3, 2)
        return True

    if k == "tr_ab_657_a1":
        _restore_missing_def(u, 4)
        _copy_from_opp(eng, side, 1, 3, source="deck")
        return True

    if k == "tr_ab_695_a1":
        st = _strongest_non_barrier(enemies)
        if st is not None:
            _apply_contagion(eng, side, st, 4)
        _mill_opp(eng, side, 1)
        if sum(1 for e in _m._living(eng, opp_side) if e.contagion_turns > 0) >= 2:
            eng._heal_commander_with_hooks(side, 3)
        return True

    if k == "tr_ab_695_a2":
        st = _strongest_non_barrier(enemies)
        if st is not None:
            pre_cp = (st.contagion_turns > 0 or st.poison > 0)
            _apply_sleep(eng, side, st, 1)
            if pre_cp:
                _apply_vulnerable(st, 2)
        return True

    if k == "tr_ab_1197_a1":
        st = _m._strongest(enemies)
        if st is not None:
            pre_sv = (st.silenced > 0 or st.vulnerable_turns > 0)
            eng._damage_unit(opp_side, st, 5, source_side=side, killer_unit=u)
            if st.deff > 0:
                _apply_blind(st, 1)
            if pre_sv:
                _restore_missing_def(u, 4)
        return True

    if k == "tr_ab_1206_a1":
        u._tr_ab_temp_dr = max(int(getattr(u, "_tr_ab_temp_dr", 0)), 2)
        st = _strongest_non_barrier(enemies)
        if st is not None:
            _apply_silence(eng, side, st, 1)
        return True

    if k == "tr_ab_1384_a1":
        pre_g5 = (len(opp_p.graveyard) >= 5)
        st = _m._strongest(enemies)
        if st is not None:
            eng._damage_unit(opp_side, st, 5, source_side=side, killer_unit=u)
            if st.deff > 0:
                _apply_vulnerable(st, 1)
                if pre_g5:
                    _apply_bleed(st, 3, 2)
        return True

    if k == "tr_ab_900_a1":
        st = _m._strongest(enemies)
        if st is not None:
            pre_cond = (st.contagion_turns > 0 or st.sleep_turns > 0 or st.silenced > 0)
            eng._damage_unit(opp_side, st, 5, source_side=side, killer_unit=u)
            if pre_cond:
                if st.deff > 0:
                    _apply_freeze(st, 1)
                _restore_missing_def(u, 4)
        return True

    if k == "tr_ab_900_a2":
        snap = [(e, (e.frozen > 0 or e.contagion_turns > 0)) for e in enemies]
        killed_any = False
        for e, boosted in snap:
            if e.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, e, 7 if boosted else 4, source_side=side, killer_unit=u, is_aoe=True)
                if e.deff <= 0:
                    killed_any = True
        if killed_any:
            eng._draw_card(side, check_deckout=False)
        return True

    if k == "tr_ab_936_a1":
        st = _m._strongest(enemies)
        if st is not None:
            pre_buff = _has_positive_buff(st)
            eng._damage_unit(opp_side, st, 5, source_side=side, killer_unit=u)
            if pre_buff:
                if st.deff > 0:
                    _strip_one_buff(st)
                _grant_temp_def_next(u, 3)
                _grant_evade_1(u)
        return True

    if k == "tr_ab_1152_a1":
        pre_g6 = (len(opp_p.graveyard) >= 6)
        _copy_from_opp(eng, side, 1, 3, source="grave_then_deck")
        if pre_g6:
            eng._damage_commander(opp_side, 3, source_side=side)
        return True

    if k == "tr_ab_1158_a1":
        non_b = [e for e in enemies if not e.is_barrier]
        uninf = [e for e in non_b if e.contagion_turns <= 0]
        tgt = _m._strongest(uninf) if uninf else (_m._strongest(non_b) if non_b else None)
        if tgt is not None:
            _apply_contagion(eng, side, tgt, 4)
        for e in list(_m._living(eng, opp_side)):
            if e.deff > 0 and e.contagion_turns > 0 and not eng.done:
                eng._damage_unit(opp_side, e, 3, source_side=side, killer_unit=u)
        return True

    if k == "tr_ab_512_a1":
        atk_gain = max(2, min(5, len(opp_p.hand) // 2))
        tgt = _m._strongest(other_abs) if other_abs else u
        if tgt is not None:
            tgt.temp_atk_buff += atk_gain
            _restore_missing_def(tgt, 5)
        if len(opp_p.hand) >= 5:
            st = _m._strongest(enemies)
            if st is not None:
                eng._damage_unit(opp_side, st, 5, source_side=side, killer_unit=u)
                if st.deff > 0:
                    _apply_burn(st, 3, 2)
        return True

    if k == "tr_ab_533_a1":
        pre_g8 = (len(opp_p.graveyard) >= 8)
        st = _m._strongest(enemies)
        if st is not None:
            eng._damage_unit(opp_side, st, 6, source_side=side, killer_unit=u)
            if pre_g8:
                for e in list(_m._living(eng, opp_side)):
                    if e is not st and e.deff > 0 and not eng.done:
                        eng._damage_unit(opp_side, e, 4, source_side=side, killer_unit=u, is_aoe=True)
        return True

    if k == "tr_ab_557_a1":
        st = _m._strongest(enemies)
        if st is not None:
            pre_cond = (st.silenced > 0 or st.skill_locked_turns > 0 or st.vulnerable_turns > 0)
            eng._damage_unit(opp_side, st, 5, source_side=side, killer_unit=u)
            if pre_cond:
                if st.deff > 0:
                    _apply_disarm(st, 1)
                _mill_opp(eng, side, 1)
        return True

    if k == "tr_ab_557_a2":
        top2 = _top_n_strongest([e for e in enemies if not e.is_barrier], 2)
        for t in top2:
            _apply_skill_lock(t, 1)
            _apply_vulnerable(t, 1)
        if len(other_abs) >= 2:
            for t in top2:
                if t.deff > 0 and not eng.done:
                    eng._damage_unit(opp_side, t, 4, source_side=side, killer_unit=u)
        return True

    if k == "tr_ab_607_a1":
        wounded = [h for h in _living_abyssals(eng, side) if h.deff < h.max_def]
        if wounded:
            wk = _m._weakest(wounded)
            if wk is not None:
                _restore_missing_def(wk, 6)
                _cleanse_one_debuff(wk)
        if len(opp_p.hand) > len(p.hand):
            eng._draw_card(side, check_deckout=False)
        return True

    if k == "tr_ab_659_a1":
        top2 = _top_n_strongest([e for e in enemies if not e.is_barrier], 2)
        if len(top2) >= 1:
            _apply_sleep(eng, side, top2[0], 1)
        if len(top2) >= 2:
            _apply_weaken(top2[1], 2)
        return True

    if k == "tr_ab_659_a2":
        valid_bounce = [
            e for e in enemies
            if not e.is_barrier and e.tier <= 4 and not getattr(e, "unshakeable", False)
            and not any(pa.get("kind") in ("unshakeable", "bounce_immune") for pa in e.passives)
        ]
        if valid_bounce:
            wk = _m._weakest(valid_bounce)
            if wk is not None:
                if 0 <= wk.slot < BOARD_SLOTS and opp_p.board[wk.slot] is wk:
                    opp_p.board[wk.slot] = None
                if wk.card_id > 0 and not wk.is_token and len(opp_p.hand) < 10:
                    opp_p.add_to_hand(wk.card_id, drawn_turn=eng.turn)
        else:
            st = _m._strongest(enemies)
            if st is not None:
                eng._damage_unit(opp_side, st, 6, source_side=side, killer_unit=u)
                if st.deff > 0:
                    _apply_silence(eng, side, st, 1)
        return True

    if k == "tr_ab_738_a1":
        snap = [e for e in enemies if e.contagion_turns > 0 or e.poison > 0]
        for e in snap:
            if e.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, e, 4, source_side=side, killer_unit=u)
        if len(snap) >= 2:
            for e in snap:
                if e.deff > 0:
                    _apply_anti_heal(e, 2)
        return True

    if k == "tr_ab_738_a2":
        st = _strongest_non_barrier(enemies)
        if st is not None:
            _apply_contagion(eng, side, st, 4)
            _apply_poison(st, 3)
        _spawn_abyssal_ooze(eng, side)
        return True

    if k == "tr_ab_1109_a1":
        st = _m._strongest(enemies)
        if st is not None:
            pre_cond = (st.silenced > 0 or st.sleep_turns > 0 or st.contagion_turns > 0 or st.vulnerable_turns > 0)
            eng._damage_unit(opp_side, st, 9 if pre_cond else 6, source_side=side, killer_unit=u)
        return True

    if k == "tr_ab_809_a1":
        st = _m._strongest(enemies)
        if st is not None:
            eng._damage_unit(opp_side, st, 7, source_side=side, killer_unit=u)
            if st.deff > 0:
                _strip_one_buff(st)
                _apply_skill_lock(st, 1)
        return True

    if k == "tr_ab_1061_a1":
        if len(opp_p.deck) == 0:
            eng._damage_commander(opp_side, 4, source_side=side)
        else:
            _mill_opp(eng, side, 2)
        st = _m._strongest(_m._living(eng, opp_side))
        if st is not None:
            eng._damage_unit(opp_side, st, 5, source_side=side, killer_unit=u)
            if st.deff > 0:
                _apply_vulnerable(st, 1)
        return True

    if k == "tr_ab_1061_a2":
        snap = [(e, (e.rooted > 0 or e.silenced > 0)) for e in enemies]
        for e, boosted in snap:
            if e.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, e, 8 if boosted else 5, source_side=side, killer_unit=u, is_aoe=True)
        return True

    if k == "tr_ab_1219_a1":
        st = _m._strongest(enemies)
        if st is not None:
            eng._damage_unit(opp_side, st, 6, source_side=side, killer_unit=u)
            if st.deff > 0 and _strip_one_buff(st):
                _restore_missing_def(u, 5)
        return True

    if k == "tr_ab_1219_a2":
        _copy_from_opp(eng, side, 1, 4, source="grave_then_deck")
        for t in _top_n_strongest(enemies, 2):
            if t.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, t, 6, source_side=side, killer_unit=u)
        return True

    if k == "tr_ab_636_a1":
        for t in _top_n_strongest(enemies, 2):
            if t.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, t, 7, source_side=side, killer_unit=u)
        milled = _mill_opp(eng, side, 3)
        missing = 3 - milled
        if missing > 0:
            eng._damage_commander(opp_side, missing * 3, source_side=side)
        _spawn_mirror_shard(eng, side)
        return True

    if k == "tr_ab_933_a1":
        slept_tgt = _strongest_non_barrier(enemies)
        if slept_tgt is not None:
            _apply_sleep(eng, side, slept_tgt, 1)
        snap_others = [e for e in enemies if e is not slept_tgt and (e.contagion_turns > 0 or e.frozen > 0)]
        for e in snap_others:
            if e.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, e, 6, source_side=side, killer_unit=u)
        return True

    if k == "tr_ab_1064_a1":
        u.taunt = True
        u._tr_ab_temp_taunt = True
        u._tr_ab_temp_dr = max(int(getattr(u, "_tr_ab_temp_dr", 0)), 3)
        _restore_missing_def(u, 8)
        for t in _top_n_strongest([e for e in enemies if not e.is_barrier], 2):
            _apply_silence(eng, side, t, 1)
            _apply_root_raw(t, 1)
        for e in list(_m._living(eng, opp_side)):
            if e.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, e, 6, source_side=side, killer_unit=u, is_aoe=True)
        if len(opp_p.graveyard) >= 10 or len(opp_p.deck) == 0:
            eng._damage_commander(opp_side, 4, source_side=side)
        return True

    if k == "tr_ab_1160_a1":
        for e in list(enemies):
            if not e.is_barrier:
                _apply_silence(eng, side, e, 1)
                _apply_vulnerable(e, 2)
        milled = _mill_opp(eng, side, 2)
        missing = 2 - milled
        if missing > 0:
            eng._damage_commander(opp_side, missing * 3, source_side=side)
        for e in list(_m._living(eng, opp_side)):
            if e.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, e, 4, source_side=side, killer_unit=u, is_aoe=True)
        _copy_from_opp(eng, side, 3, 6, source="grave")
        return True

    return False
