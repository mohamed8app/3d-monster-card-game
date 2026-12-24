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
    """Deterministic priority (#539/#484 Fire=0, #603/#615 Water=1):
    1) If target Arena not active -> activate Lv 1.
    2) Else if target Arena < Max Lv (3) -> +1 Lv.
    3) Else if opposing env active -> weaken -1 Lv.
    """
    if eng.env_id != elem_id or eng.env_level <= 0:
        eng.env_id = elem_id
        eng.env_level = 1
        eng.env_owner = side
    elif eng.env_level < 3:
        eng.env_level += 1
        eng.env_owner = side
    elif eng.env_id != elem_id and eng.env_level > 0:
        eng.env_level = max(0, eng.env_level - 1)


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


# =====================================================================
# 2. TURN START & TURN END HOOKS
# =====================================================================
def mon_on_turn_start(eng: Any, side: int) -> None:
    p = eng.players[side]
    opp_side = 1 - side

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
        if not has_1040 and any(pa.get("kind") == "mon_e_1040_stone_hide" for pa in adj.passives):
            red += 2
            has_1040 = True
    return red


def mon_has_adj_status_immune(eng: Any, side: int, u: MonsterUnit) -> bool:
    """#650 P2: Adjacent allies gain Status Immune against new negative statuses while #650 is alive."""
    if u is None:
        return False
    for adj in _adj_units(eng, side, u.slot):
        if not adj.is_silenced() and any(pa.get("kind") == "mon_w_650_brood_shell" for pa in adj.passives):
            return True
    return False


def mon_get_combat_dmg_cap(defender: MonsterUnit) -> int:
    """Single-hit combat Damage Cap (#504=14, #1038=14, #1053 temp=12)."""
    if defender is None:
        return 0
    cap = getattr(defender, "_mon_temp_cap", 0)
    if not defender.is_silenced():
        for pa in defender.passives:
            if pa.get("kind") in ("mon_f_504_prism_cap", "mon_e_1038_granite_cap"):
                v = int(pa.get("v1", 14))
                cap = v if cap <= 0 else min(cap, v)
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


# =====================================================================
# 5. LAST BREATH / DEATH / REBIRTH HOOKS
# =====================================================================
def mon_on_unit_death(eng: Any, owner_side: int, u: MonsterUnit, killer_side: int) -> None:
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
        others = [au for au in _living(eng, side) if au is not u and not au.is_barrier]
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
