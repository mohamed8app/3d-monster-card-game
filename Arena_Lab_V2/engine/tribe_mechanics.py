# -*- coding: utf-8 -*-
"""
Dedicated Tribe-Path Regular Monster Mechanics Engine (`tr_*`) for Arena_Lab_V2.
Mirrored 1-to-1 by Unity `TribeMechanicsEngine.cs`.
Tribe IDs: Celestials=0, Demons=1, Undead=2, Mages=3, Warriors=4,
           Abyssals=5, Giants=6, Hybrids=7, Beasts=8, Insects=9.
"""
from __future__ import annotations
from typing import Any, Dict, List, Optional
from .card_model import BOARD_SLOTS, MonsterUnit
from . import mon_mechanics as _m
from . import demons_mechanics as _de
from . import celestials_mechanics as _ce
from . import giants_mechanics as _gi
from . import hybrids_mechanics as _hy
from . import abyssals_mechanics as _ab

TRIBE_UNDEAD = 2
TRIBE_MAGES = 3
TRIBE_WARRIORS = 4
TRIBE_BEASTS = 8
TRIBE_INSECTS = 9


def _is_mage(u: Optional[MonsterUnit]) -> bool:
    return bool(u is not None and u.deff > 0 and u.tribe == TRIBE_MAGES)


def _living_mages(eng: Any, side: int, exclude: Optional[MonsterUnit] = None) -> List[MonsterUnit]:
    return [u for u in _m._living(eng, side) if u.tribe == TRIBE_MAGES and u is not exclude]


def tr_has_first_spell_discount_aura(eng: Any, side: int) -> bool:
    """#1375 P1 / #1330 P1: First spell cast each turn costs -1 Mana (min 1, non-stacking)."""
    for u in _m._living(eng, side):
        if u.is_silenced():
            continue
        for pa in u.passives:
            if pa.get("kind") in ("tr_ma_1375_dune_oracle_discount", "tr_ma_1330_sky_archmage_discount"):
                return True
    return False


def _tutor_first_spell(eng: Any, side: int) -> bool:
    """Tutor first Spell from top of deck preserving order; else draw top card; skip if hand full."""
    p = eng.players[side]
    if len(p.hand) >= 10:
        return False
    for idx, cid in enumerate(p.deck):
        c = eng.db.get(cid)
        if c is not None and c.type == "spell":
            p.deck.pop(idx)
            pre = len(p.hand)
            p.add_to_hand(cid, drawn_turn=eng.turn)
            if len(p.hand) > pre:
                _m.mon_on_extra_draw(eng, side)
                return True
            return False
    if p.deck:
        pre = len(p.hand)
        eng._draw_card(side, check_deckout=False)
        return len(p.hand) > pre
    return False


def _copy_enemy_spell(eng: Any, side: int, opp_side: int, source: str, max_tier: int, cheapest: bool = False, disc: int = 0) -> bool:
    """Copy a T1..max_tier Spell from opp deck/grave (original stays). source in ('deck','grave','grave_then_deck')."""
    p = eng.players[side]
    opp = eng.players[opp_side]
    if len(p.hand) >= 10:
        return False
    pools = []
    if source == "deck":
        pools = [opp.deck]
    elif source == "grave":
        pools = [opp.graveyard]
    else:
        pools = [opp.graveyard, opp.deck]
    for pool in pools:
        cands = []
        for cid in pool:
            c = eng.db.get(cid)
            if c is not None and c.type == "spell" and c.tier <= max_tier:
                cands.append(c)
        if cands:
            if cheapest:
                best = min(cands, key=lambda x: (x.mana, x.id))
            else:
                best = max(cands, key=lambda x: (x.mana, x.id))
            pre = len(p.hand)
            p.add_to_hand(best.id, drawn_turn=eng.turn)
            if len(p.hand) > pre:
                if disc > 0 and best.mana > 1:
                    p.hand[-1].cost_mod = max(-(best.mana - 1), p.hand[-1].cost_mod - disc)
                return True
            return False
    return False


def _can_reclaim_grave_spell(eng: Any, side: int, max_tier: int = 3) -> bool:
    p = eng.players[side]
    if len(p.hand) >= 10:
        return False
    for cid in p.graveyard:
        c = eng.db.get(cid)
        if c is not None and c.type == "spell" and c.tier <= max_tier:
            return True
    return False


def _reclaim_grave_spell(eng: Any, side: int, max_tier: int = 3, cheapest: bool = False) -> bool:
    """Move a T1..max_tier Spell from owner's graveyard to hand (no discount)."""
    p = eng.players[side]
    if len(p.hand) >= 10:
        return False
    cands = []
    for cid in p.graveyard:
        c = eng.db.get(cid)
        if c is not None and c.type == "spell" and c.tier <= max_tier:
            cands.append(c)
    if not cands:
        return False
    best = min(cands, key=lambda x: (x.mana, x.id)) if cheapest else max(cands, key=lambda x: (x.mana, x.id))
    p.graveyard.remove(best.id)
    pre = len(p.hand)
    p.add_to_hand(best.id, drawn_turn=eng.turn)
    return len(p.hand) > pre


def _is_undead(u: Optional[MonsterUnit]) -> bool:
    return bool(u is not None and u.deff > 0 and u.tribe == TRIBE_UNDEAD)


def _living_undead(eng: Any, side: int, exclude: Optional[MonsterUnit] = None) -> List[MonsterUnit]:
    return [u for u in _m._living(eng, side) if u.tribe == TRIBE_UNDEAD and u is not exclude]


def _grave_monsters_count(eng: Any, side: int) -> int:
    """Count original non-token Monsters in side's graveyard."""
    p = eng.players[side]
    cnt = 0
    for cid in p.graveyard:
        if cid >= 9000:
            continue
        c = eng.db.get(cid)
        if c is not None and c.type == "monster" and not c.is_barrier:
            cnt += 1
    return cnt


def _grave_undead_count(eng: Any, side: int, exclude_cid: int = -1) -> int:
    p = eng.players[side]
    cnt = 0
    skipped = False
    for cid in p.graveyard:
        if cid >= 9000:
            continue
        if cid == exclude_cid and not skipped:
            skipped = True
            continue
        c = eng.db.get(cid)
        if c is not None and c.type == "monster" and not c.is_barrier and c.tribe == TRIBE_UNDEAD:
            cnt += 1
    return cnt


def _both_graves_monsters_count(eng: Any) -> int:
    return _grave_monsters_count(eng, 0) + _grave_monsters_count(eng, 1)


def _mill_opponent(eng: Any, opp_side: int, count: int = 1) -> int:
    """Move top `count` cards from opponent's deck to their graveyard (NO Last Breath)."""
    p = eng.players[opp_side]
    milled = 0
    for _ in range(count):
        if not p.deck:
            break
        cid = p.deck.pop(0)
        p.graveyard.append(cid)
        milled += 1
    return milled


def _entomb_weakest_undead(eng: Any, side: int, max_tier: int = 2) -> bool:
    """Deterministic Entomb (Lowest Tier -> Lowest ATK+DEF -> Lowest ID), NO Last Breath."""
    p = eng.players[side]
    cands = []
    for idx, cid in enumerate(p.deck):
        if cid >= 9000:
            continue
        c = eng.db.get(cid)
        if c is not None and c.type == "monster" and not c.is_barrier and c.tribe == TRIBE_UNDEAD and c.tier <= max_tier:
            cands.append((c.tier, c.atk + c.deff, c.id, idx, cid))
    if not cands:
        return False
    cands.sort(key=lambda x: (x[0], x[1], x[2]))
    _, _, _, idx, cid = cands[0]
    p.deck.pop(idx)
    p.graveyard.append(cid)
    return True


def _copy_enemy_grave_monster(eng: Any, side: int, opp_side: int, max_tier: int = 2) -> bool:
    """Copy strongest T1..max_tier Monster from opp graveyard to hand (original stays in opp grave)."""
    p = eng.players[side]
    opp = eng.players[opp_side]
    if len(p.hand) >= 10:
        return False
    cands = []
    for cid in opp.graveyard:
        if cid >= 9000:
            continue
        c = eng.db.get(cid)
        if c is not None and c.type == "monster" and not c.is_barrier and c.tier <= max_tier:
            cands.append(c)
    if not cands:
        return False
    best = max(cands, key=lambda x: (x.tier, x.atk + x.deff, x.id))
    p.add_to_hand(best.id, drawn_turn=eng.turn)
    return True


def _recover_grave_undead(eng: Any, side: int, exclude_cid: int = -1, max_tier: int = 2, disc: int = 1) -> bool:
    """Deterministic Undead grave-to-hand recovery (Highest Tier -> ATK+DEF -> ID) with temp -1 Mana."""
    p = eng.players[side]
    if len(p.hand) >= 10:
        return False
    cands = []
    for cid in p.graveyard:
        if cid >= 9000 or cid == exclude_cid:
            continue
        c = eng.db.get(cid)
        if c is not None and c.type == "monster" and not c.is_barrier and c.tribe == TRIBE_UNDEAD and c.tier <= max_tier:
            cands.append(c)
    if not cands:
        return False
    best = max(cands, key=lambda x: (x.tier, x.atk + x.deff, x.id))
    p.graveyard.remove(best.id)
    pre_len = len(p.hand)
    p.add_to_hand(best.id, drawn_turn=eng.turn)
    if len(p.hand) > pre_len and disc > 0:
        p.hand[-1].cost_mod = max(-1, p.hand[-1].cost_mod - disc)
    return True


def _can_resurrect_undead(eng: Any, side: int, exclude_cid: int = -1, max_tier: int = 2) -> bool:
    p = eng.players[side]
    has_slot = any(p.board[sl] is None and p.lane_locked_turns[sl] <= 0 for sl in range(BOARD_SLOTS))
    if not has_slot:
        return False
    for cid in p.graveyard:
        if cid >= 9000 or cid == exclude_cid:
            continue
        c = eng.db.get(cid)
        if c is not None and c.type == "monster" and not c.is_barrier and c.tribe == TRIBE_UNDEAD and c.tier <= max_tier:
            return True
    return False


def _resurrect_grave_undead(eng: Any, side: int, exclude_cid: int = -1, max_tier: int = 2, def_pct: int = 60, temp_atk: int = 0) -> Optional[MonsterUnit]:
    """True Necromancy to board: 100% Base ATK, floor(Base DEF * def_pct // 100), no On Summon, preserves Once/match."""
    p = eng.players[side]
    dst = -1
    for sl in range(BOARD_SLOTS):
        if p.board[sl] is None and p.lane_locked_turns[sl] <= 0:
            dst = sl
            break
    if dst < 0:
        return None
    cands = []
    for cid in p.graveyard:
        if cid >= 9000 or cid == exclude_cid:
            continue
        c = eng.db.get(cid)
        if c is not None and c.type == "monster" and not c.is_barrier and c.tribe == TRIBE_UNDEAD and c.tier <= max_tier:
            cands.append(c)
    if not cands:
        return None
    best = max(cands, key=lambda x: (x.tier, x.atk + x.deff, x.id))
    p.graveyard.remove(best.id)
    rev_def = max(1, (best.deff * def_pct) // 100)
    rev = MonsterUnit(
        card_id=best.id, name=best.name, owner=side, slot=dst,
        element=best.element, tribe=best.tribe, playstyle=best.playstyle, role=best.role,
        tier=best.tier, mana=best.mana, atk=best.atk, deff=rev_def,
        is_token=False, passives=list(best.passives), actives=list(best.actives), summoned_turn=eng.turn,
    )
    used_om = getattr(p, "_tr_un_once_match_ids", None)
    if used_om and best.id in used_om:
        rev._mon_match = set(used_om[best.id])
    if temp_atk > 0:
        rev.temp_atk_buff += temp_atk
    p.board[dst] = rev
    return rev


def _record_once_match(eng: Any, side: int, u: MonsterUnit, tag: str) -> None:
    p = eng.players[side]
    om = getattr(p, "_tr_un_once_match_ids", None)
    if om is None:
        om = {}
        p._tr_un_once_match_ids = om
    om.setdefault(u.card_id, set()).add(tag)


def _is_insect(u: Optional[MonsterUnit]) -> bool:
    return bool(u is not None and u.deff > 0 and u.tribe == TRIBE_INSECTS)


def _active_insects(eng: Any, side: int, exclude: Optional[MonsterUnit] = None) -> List[MonsterUnit]:
    """Active (non-cocooned) living Insects."""
    return [u for u in _m._living(eng, side) if u.tribe == TRIBE_INSECTS and u is not exclude]


def _living_insects_incl_cocoon(eng: Any, side: int, exclude: Optional[MonsterUnit] = None) -> List[MonsterUnit]:
    """All living Insects INCLUDING cocooned ones (for Swarm count thresholds)."""
    return [u for u in _m._living_incl_cocoon(eng, side) if u.tribe == TRIBE_INSECTS and u is not exclude]


def _adj_active_insects(eng: Any, side: int, slot: int) -> List[MonsterUnit]:
    return [u for u in _m._adj_units(eng, side, slot) if u.tribe == TRIBE_INSECTS]


def _grave_insects_count(eng: Any, side: int) -> int:
    p = eng.players[side]
    cnt = 0
    for cid in p.graveyard:
        c = eng.db.get(cid)
        if c is not None and c.type == "monster" and not c.is_barrier and c.tribe == TRIBE_INSECTS:
            cnt += 1
    return cnt


def _recover_grave_insect(eng: Any, side: int, exclude_cid: int = -1, max_tier: int = 3, disc: int = 1) -> bool:
    """Deterministic grave pick (Tier -> ATK+DEF -> ID) with temp -1 Mana on hand copy only."""
    p = eng.players[side]
    if len(p.hand) >= 10:
        return False
    cands = []
    for cid in p.graveyard:
        if cid == exclude_cid:
            continue
        c = eng.db.get(cid)
        if c is not None and c.type == "monster" and not c.is_barrier and c.tribe == TRIBE_INSECTS and c.tier <= max_tier:
            cands.append(c)
    if not cands:
        return False
    best = max(cands, key=lambda x: (x.tier, x.atk + x.deff, x.id))
    p.graveyard.remove(best.id)
    pre_len = len(p.hand)
    p.add_to_hand(best.id, drawn_turn=eng.turn)
    if len(p.hand) > pre_len and disc > 0:
        p.hand[-1].cost_mod = max(-1, p.hand[-1].cost_mod - disc)
    return True


def _spawn_insect_token(eng: Any, side: int, name: str, elem: int, atk: int, deff: int, preferred_slot: int = -1, only_preferred: bool = False) -> Optional[MonsterUnit]:
    """Unified Insect token spawner: is_token=True, no Split, triggers summon hooks."""
    p = eng.players[side]
    slots_to_try = []
    if 0 <= preferred_slot < BOARD_SLOTS:
        slots_to_try.append(preferred_slot)
    if not only_preferred:
        for sl in range(BOARD_SLOTS):
            if sl != preferred_slot:
                slots_to_try.append(sl)
    for sl in slots_to_try:
        if p.board[sl] is None and p.lane_locked_turns[sl] <= 0:
            tok = MonsterUnit(
                card_id=99900, name=name, owner=side, slot=sl,
                element=elem, tribe=TRIBE_INSECTS, playstyle=0, role=0,
                tier=1, mana=1, atk=atk, deff=deff,
                is_token=True, passives=[], actives=[], summoned_turn=eng.turn,
            )
            p.board[sl] = tok
            tr_on_summon(eng, side, tok)
            return tok
    return None


def _is_warrior(u: Optional[MonsterUnit]) -> bool:
    return bool(u is not None and u.deff > 0 and u.tribe == TRIBE_WARRIORS)


def _living_warriors(eng: Any, side: int, exclude: Optional[MonsterUnit] = None) -> List[MonsterUnit]:
    return [u for u in _m._living(eng, side) if u.tribe == TRIBE_WARRIORS and u is not exclude]


def _adj_warriors(eng: Any, side: int, slot: int) -> List[MonsterUnit]:
    return [u for u in _m._adj_units(eng, side, slot) if u.tribe == TRIBE_WARRIORS]


def _is_flank(slot: int) -> bool:
    return slot in (0, 5)


def _is_center(slot: int) -> bool:
    return slot in (2, 3)


def _sync_993_taunt(eng: Any, side: int) -> None:
    """#993 dynamic adjacency Taunt (active iff adjacent to >=1 living Warrior)."""
    for u in _m._living(eng, side):
        if any(pa.get("kind") == "tr_wa_993_shield_wall_anchor" for pa in u.passives):
            u.taunt = (not u.is_silenced()) and (len(_adj_warriors(eng, side, u.slot)) >= 1)


def _is_beast(u: Optional[MonsterUnit]) -> bool:
    return bool(u is not None and u.deff > 0 and u.tribe == TRIBE_BEASTS)


def _living_beasts(eng: Any, side: int, exclude: Optional[MonsterUnit] = None) -> List[MonsterUnit]:
    return [u for u in _m._living(eng, side) if u.tribe == TRIBE_BEASTS and u is not exclude]


def _adj_beasts(eng: Any, side: int, slot: int) -> List[MonsterUnit]:
    return [u for u in _m._adj_units(eng, side, slot) if u.tribe == TRIBE_BEASTS]


def _has_any_debuff(u: Optional[MonsterUnit]) -> bool:
    if u is None:
        return False
    return bool(
        u.burn_turns > 0 or u.poison > 0 or u.bleed_turns > 0 or u.contagion_turns > 0
        or u.frozen > 0 or u.disarm_turns > 0 or u.rooted > 0 or u.blind_turns > 0
        or u.vulnerable_turns > 0 or u.anti_heal_turns > 0 or u.weakened > 0
        or u.skill_locked_turns > 0 or u.is_silenced() or u.sleep_turns > 0
    )


def _spawn_wild_cub(eng: Any, side: int) -> Optional[MonsterUnit]:
    """#732 Wild Cub token (Beasts / Nature, 5 ATK / 10 DEF). Triggers Beast summon hooks."""
    p = eng.players[side]
    for sl in range(BOARD_SLOTS):
        if p.board[sl] is None and p.lane_locked_turns[sl] <= 0:
            tok = MonsterUnit(
                card_id=99732, name="Wild Cub", owner=side, slot=sl,
                element=2, tribe=TRIBE_BEASTS, playstyle=0, role=0,
                tier=1, mana=1, atk=5, deff=10,
                is_token=True, passives=[], actives=[], summoned_turn=eng.turn,
            )
            p.board[sl] = tok
            tr_on_summon(eng, side, tok)
            return tok
    return None


# =====================================================================
# 1. ON SUMMON (SELF + ALLY BEAST OBSERVERS)
# =====================================================================
def tr_on_summon(eng: Any, side: int, u: MonsterUnit) -> None:
    if u is None or u.deff <= 0:
        return
    _de.de_on_summon(eng, side, u)
    _ce.ce_on_summon(eng, side, u)
    _gi.gi_on_summon(eng, side, u)
    _hy.hy_on_summon(eng, side, u)
    _ab.ab_on_summon(eng, side, u)
    opp_side = 1 - side

    # A. Self On-Summon passives
    if not u.is_silenced():
        for pa in u.passives:
            k = str(pa.get("kind", ""))
            if not k.startswith("tr_"):
                continue
            if k == "tr_be_1032_cavern_stalker":
                u.stealth = True
                u.stealth_turns = max(u.stealth_turns, 2)
            elif k == "tr_be_485_cinder_wing_roost":
                u.taunt = True
            elif k == "tr_be_789_spark_dive_predator":
                if len(_living_beasts(eng, side, exclude=u)) >= 1:
                    u.haste = True
                    u.can_attack = True
            elif k == "tr_be_1228_dawn_pack_blessing":
                if len(_living_beasts(eng, side, exclude=u)) >= 1:
                    eng._heal_commander_with_hooks(side, int(pa.get("hp", 4)))
                    aff = [b for b in _living_beasts(eng, side) if not _m._is_pure_unit(b)]
                    if not _m._is_pure_unit(u):
                        _m._cleanse_one_with_hooks(eng, side, u)
                    elif aff:
                        _m._cleanse_one_with_hooks(eng, side, _m._strongest(aff))
            elif k == "tr_be_590_tide_scout_flock":
                if len(_living_beasts(eng, side, exclude=u)) >= 1:
                    eng._draw_card(side, check_deckout=False)
            elif k == "tr_be_1049_silt_fin_ambush":
                u.stealth = True
                u.stealth_turns = max(u.stealth_turns, 2)
            elif k == "tr_be_1212_sun_horn_stampede":
                cnt = 2 if len(_living_beasts(eng, side, exclude=u)) >= 1 else 1
                cands = _m._sort_strongest([e for e in _m._living(eng, opp_side) if not e.is_barrier and not e.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, e)])
                for eu in cands[:cnt]:
                    eng._apply_status(opp_side, eu, "blind", int(pa.get("dur", 1)), source_side=side)
            elif k == "tr_be_491_magma_burrow_carapace":
                u.spell_immune = True
            elif k == "tr_be_1001_crag_stampede_gore":
                if len(_living_beasts(eng, side, exclude=u)) >= 2:
                    u.haste = True
                    u.can_attack = True
            elif k == "tr_be_669_leviathan_pack_citadel":
                u.taunt = True
            elif k == "tr_be_966_permafrost_burrow_armor":
                u.ability_immune = True
            elif k == "tr_be_732_primeval_brood_mother":
                u.taunt = True
            elif k == "tr_be_1205_solar_flock_sovereign":
                for b in list(_living_beasts(eng, side)):
                    if not _m._is_pure_unit(b):
                        _m._cleanse_one_with_hooks(eng, side, b)
                cands = _m._sort_strongest([e for e in _m._living(eng, opp_side) if not e.is_barrier and not e.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, e)])
                for eu in cands[:2]:
                    eng._apply_status(opp_side, eu, "blind", int(pa.get("dur", 1)), source_side=side)
            elif k == "tr_be_547_apex_magma_predator":
                if len(_living_beasts(eng, side, exclude=u)) >= 2:
                    u.haste = True
                    u.can_attack = True
            elif k == "tr_be_1255_astral_behemoth_aegis":
                u.spell_immune = True
            # === WARRIORS ON-SUMMON ===
            elif k in ("tr_wa_494_flank_raider_ambush", "tr_wa_1231_radiant_lancer_charge", "tr_wa_1356_gale_lancer_wedge"):
                if _is_flank(u.slot):
                    u.haste = True; u.can_attack = True
            elif k in ("tr_wa_478_ironbreaker_retort", "tr_wa_1416_dune_bulwark_discipline", "tr_wa_1350_sky_shield_matriarch", "tr_wa_1164_oathbreaker_citadel", "tr_wa_549_ember_parry_grandmaster"):
                u.taunt = True
            elif k == "tr_wa_989_iron_vanguard_lockdown":
                _m._lock_leftmost_empty_lane(eng, opp_side, int(pa.get("dur", 1)))
                st = _m._strongest([e for e in _m._living(eng, opp_side) if not e.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, e)])
                if st is not None:
                    eng._apply_status(opp_side, st, "weaken", int(pa.get("v2", 3)), source_side=side)
            elif k == "tr_wa_710_briar_vanguard_pin":
                opp_u = _m._opp_unit(eng, opp_side, u.slot)
                tgt = opp_u if opp_u is not None else _m._strongest(_m._living(eng, opp_side))
                if tgt is not None and not tgt.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, tgt):
                    eng._apply_status(opp_side, tgt, "root", int(pa.get("dur", 1)), source_side=side)
                for adj in _adj_warriors(eng, side, u.slot):
                    _m._apply_temp_def(adj, int(pa.get("v1", 3)))
            elif k == "tr_wa_979_siege_charger_impact":
                opp_u = _m._opp_unit(eng, opp_side, u.slot)
                tgt = opp_u if opp_u is not None else _m._strongest(_m._living(eng, opp_side))
                if tgt is not None and not eng.done:
                    is_bt = tgt.is_barrier or tgt.taunt
                    d = int(pa.get("v2", 8)) if is_bt else int(pa.get("v1", 4))
                    eng._damage_unit(opp_side, tgt, d, source_side=side, killer_unit=u)
                    if is_bt and tgt.deff > 0:
                        _m._strip_one_positive_buff(tgt)
            elif k == "tr_wa_735_thorn_lancer_encirclement":
                cnt = 2 if len(_living_warriors(eng, side, exclude=u)) >= 1 else 1
                cands = _m._sort_strongest([e for e in _m._living(eng, opp_side) if not e.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, e)])
                for eu in cands[:cnt]:
                    eng._apply_status(opp_side, eu, "root", int(pa.get("dur", 1)), source_side=side)
            elif k == "tr_wa_666_empress_tactical_tides":
                u.spell_immune = True
            # === INSECTS ON-SUMMON ===
            elif k in ("tr_in_783_spark_chitin_ambush", "tr_in_497_ember_locust_ambush", "tr_in_968_glacier_widow_ambush"):
                u.stealth = True; u.stealth_turns = max(u.stealth_turns, 2)
            elif k == "tr_in_909_frost_dust_spores":
                st = _m._strongest([e for e in _m._living(eng, opp_side) if not e.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, e)])
                if st is not None:
                    eng._apply_status(opp_side, st, "weaken", int(pa.get("v1", 2)), source_side=side)
            elif k in ("tr_in_1000_trapdoor_web_split", "tr_in_540_magma_comb_guard", "tr_in_852_voltaic_trilobite_shell", "tr_in_847_storm_hive_broodmother", "tr_in_1239_sanctum_brood_shell"):
                u.taunt = True
            elif k == "tr_in_1187_sun_hive_purification":
                aff = [x for x in _active_insects(eng, side) if _has_any_debuff(x)]
                if aff:
                    _m._cleanse_one_with_hooks(eng, side, _m._strongest(aff))
                eng._heal_commander_with_hooks(side, int(pa.get("hp", 3)))
            elif k == "tr_in_853_volt_mantis_ambush":
                if len(_living_insects_incl_cocoon(eng, side, exclude=u)) >= 1 or _grave_insects_count(eng, side) >= 2:
                    u.haste = True; u.can_attack = True
            elif k == "tr_in_994_burrow_carapace_snare":
                opp_u = _m._opp_unit(eng, opp_side, u.slot)
                tgt = opp_u if opp_u is not None else _m._strongest(_m._living(eng, opp_side))
                if tgt is not None and not tgt.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, tgt):
                    eng._apply_status(opp_side, tgt, "root", int(pa.get("dur", 1)), source_side=side)
                _m._lock_leftmost_empty_lane(eng, opp_side, int(pa.get("dur", 1)))
            elif k == "tr_in_1096_grave_brood_recovery":
                if _grave_insects_count(eng, side) >= 2:
                    _recover_grave_insect(eng, side, exclude_cid=1096, max_tier=3, disc=int(pa.get("disc", 1)))
            elif k == "tr_in_1440_quicksand_web_snare":
                st = _m._strongest([e for e in _m._living(eng, opp_side) if not e.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, e)])
                if st is not None:
                    eng._apply_status(opp_side, st, "root", int(pa.get("dur", 1)), source_side=side)
                    if not st.is_barrier:
                        eng._apply_status(opp_side, st, "blind", int(pa.get("dur", 1)), source_side=side)
            elif k == "tr_in_1059_monolith_hive_split":
                u.ability_immune = True
            elif k == "tr_in_963_permafrost_colony_chill":
                cands = _m._sort_strongest([e for e in _m._living(eng, opp_side) if not e.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, e)])
                for eu in cands[:2]:
                    eng._apply_status(opp_side, eu, "weaken", int(pa.get("v1", 3)), source_side=side)
                _m._lock_leftmost_empty_lane(eng, opp_side, int(pa.get("dur", 1)))
            elif k in ("tr_in_1355_sky_hive_citadel", "tr_in_764_eternal_overmind_matriarch"):
                u.spell_immune = True
            # === UNDEAD ON-SUMMON ===
            elif k == "tr_un_601_drowned_tomb_mill":
                _mill_opponent(eng, opp_side, int(pa.get("mill", 1)))
            elif k == "tr_un_1378_tomb_ambush_revenant":
                if _grave_undead_count(eng, side) >= 1:
                    u.haste = True; u.can_attack = True
            elif k == "tr_un_1396_nightmare_grave_feed":
                if _entomb_weakest_undead(eng, side, max_tier=2):
                    u.temp_atk_buff += int(pa.get("atk", 2))
            elif k in ("tr_un_535_cinder_steed_pyre", "tr_un_1119_dark_reaper_vigil", "tr_un_611_drowned_steed_vengeance", "tr_un_1035_crypt_steed_rebirth", "tr_un_1140_cursed_plate_bastion", "tr_un_1329_spectral_queen_veil"):
                u.taunt = True
            elif k == "tr_un_1431_sand_banshee_wail":
                u.stealth = True; u.stealth_turns = max(u.stealth_turns, 2)
            elif k == "tr_un_703_venom_banshee_elegy":
                if getattr(eng.players[side], "_tr_un_board_death_turn", -1) == eng.turn or _grave_undead_count(eng, side) >= 2:
                    u.haste = True; u.can_attack = True
            elif k == "tr_un_750_ossified_root_citadel":
                u.taunt = True; u.ability_immune = True
            elif k == "tr_un_1121_bone_dragon_entomb":
                _entomb_weakest_undead(eng, side, max_tier=3)
            elif k == "tr_un_1346_headless_gale_rider":
                if _grave_monsters_count(eng, opp_side) >= 3 or getattr(eng.players[side], "_tr_un_board_death_turn", -1) == eng.turn:
                    u.haste = True; u.can_attack = True
            elif k == "tr_un_537_pyre_bone_lord_aura":
                u.spell_immune = True
            elif k == "tr_un_1274_sky_bone_wyrm_haste":
                u.haste = True; u.can_attack = True
            elif k == "tr_un_1066_ancient_vampire_sovereign":
                u.spell_immune = True; u.stealth = True; u.stealth_turns = max(u.stealth_turns, 2)
            elif k == "tr_un_1464_crimson_dune_overlord":
                u.ability_immune = True
            # === MAGES ON-SUMMON ===
            elif k == "tr_ma_571_astral_tide_ambush":
                if len(eng.players[side].hand) >= 4 or eng.players[side].spells_played_turn >= 1:
                    u.haste = True; u.can_attack = True
            elif k in ("tr_ma_708_runesmith_ward_shell", "tr_ma_1015_stone_druid_ward", "tr_ma_515_solar_astral_bulwark", "tr_ma_664_chrono_tide_bastion", "tr_ma_1308_gale_lich_shroud"):
                u.taunt = True
            elif k in ("tr_ma_1211_gem_prism_stealth", "tr_ma_1039_stone_oracle_breaker", "tr_ma_1148_shadow_queen_espionage"):
                u.stealth = True; u.stealth_turns = max(u.stealth_turns, 2)
            elif k in ("tr_ma_1116_lich_ward_bulwark", "tr_ma_1195_astral_sanctum_ward", "tr_ma_1153_eternal_rift_citadel"):
                u.taunt = True; u.spell_immune = True
            elif k == "tr_ma_706_chrono_vine_portal":
                for eu in _m._sort_strongest([e for e in _m._living(eng, opp_side) if not e.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, e)])[:2]:
                    eng._apply_status(opp_side, eu, "root", int(pa.get("dur", 1)), source_side=side)
                st = _m._strongest([e for e in _m._living(eng, opp_side) if not e.is_barrier])
                if st is not None:
                    _m._apply_poison(eng, opp_side, st, int(pa.get("v1", 3)), side)
            elif k == "tr_ma_630_tidal_lich_siphon":
                if len(eng.players[opp_side].hand) >= 3 or eng.players[side].spells_played_turn >= 1:
                    u.haste = True; u.can_attack = True
            elif k in ("tr_ma_1045_asteroid_ward_citadel", "tr_ma_953_frozen_epoch_citadel"):
                u.taunt = True; u.ability_immune = True
            elif k in ("tr_ma_1048_archmage_stone_mastery", "tr_ma_1330_sky_archmage_discount", "tr_ma_661_tidal_archmage_sovereign"):
                u.spell_immune = True

    # D. On Other Insect Summon observers (#728 P1, incl. tokens & Split, 1/T)
    if u.tribe == TRIBE_INSECTS:
        for au in list(_m._living(eng, side)):
            if au is u or au.deff <= 0 or au.is_silenced():
                continue
            for pa in au.passives:
                if pa.get("kind") == "tr_in_728_brood_nurse_carapace" and _m._once_turn(au, "tr_728_nurse", eng.turn):
                    used = getattr(u, "_tr_728_buffed", 0)
                    cap = int(pa.get("cap", 4))
                    add = min(int(pa.get("v1", 2)), max(0, cap - used))
                    if add > 0:
                        u.max_def += add; u.deff += add; u.perm_def_buff += add; u._tr_728_buffed = used + add

    # C. Warriors summon counter & 2nd-Warrior-summoned observers (#495, #1179, #633, #867)
    if u.tribe == TRIBE_WARRIORS:
        p = eng.players[side]
        p._tr_war_summons_turn = int(getattr(p, "_tr_war_summons_turn", 0)) + 1
        w_cnt = p._tr_war_summons_turn
        if not u.is_silenced():
            for pa in u.passives:
                if pa.get("kind") == "tr_wa_867_lightning_valkyrie_sovereign":
                    if w_cnt >= 2 or _is_flank(u.slot):
                        u.haste = True; u.can_attack = True
        if w_cnt == 2:
            for au in list(_m._living(eng, side)):
                if au.deff <= 0 or au.is_silenced() or eng.done:
                    continue
                for pa in au.passives:
                    pk = str(pa.get("kind", ""))
                    if pk == "tr_wa_495_spear_phalanx_guard" and _m._once_turn(au, "tr_495_2nd", eng.turn):
                        _m._apply_temp_def(u, int(pa.get("v1", 3)))
                        st = _m._strongest(_m._living(eng, opp_side))
                        if st is not None and not eng.done:
                            eng._damage_unit(opp_side, st, int(pa.get("v2", 3)), source_side=side, killer_unit=au)
                    elif pk == "tr_wa_1179_paladin_rallying_standard" and _m._once_turn(au, "tr_1179_2nd", eng.turn):
                        eng._heal_commander_with_hooks(side, int(pa.get("hp", 4)))
                        if _has_any_debuff(u):
                            _m._cleanse_one_with_hooks(eng, side, u)
                        else:
                            aff = [w for w in _living_warriors(eng, side) if _has_any_debuff(w)]
                            if aff:
                                _m._cleanse_one_with_hooks(eng, side, _m._strongest(aff))
                        for adj in _adj_warriors(eng, side, au.slot):
                            _m._apply_temp_def(adj, int(pa.get("v1", 2)))
                    elif pk == "tr_wa_633_tide_commander_cadence" and _m._once_turn(au, "tr_633_2nd", eng.turn):
                        au.temp_atk_buff += int(pa.get("atk", 3))
                        p.mana = min(10, p.mana + 1)
        _sync_993_taunt(eng, side)

    # B. On Other Beast Summon observers (#992, #1281, #732)
    if u.tribe == TRIBE_BEASTS:
        for au in list(_m._living(eng, side)):
            if au is u or au.deff <= 0 or au.is_silenced():
                continue
            for pa in au.passives:
                pk = str(pa.get("kind", ""))
                if pk == "tr_be_992_boulder_pack_alpha" and _m._once_turn(au, "tr_992_alpha", eng.turn):
                    used = getattr(au, "_mon_total_buff", 0)
                    cap = int(pa.get("cap", 6))
                    add = min(int(pa.get("v1", 2)), max(0, cap - used))
                    if add > 0:
                        au.atk += add; au.perm_atk_buff += add
                        au.max_def += add; au.deff += add; au.perm_def_buff += add
                        au._mon_total_buff = used + add
                elif pk == "tr_be_1281_stampede_tailwind" and _m._once_turn(au, "tr_1281_wind", eng.turn):
                    u.temp_atk_buff += int(pa.get("atk", 2))
                    _m._apply_temp_def(u, int(pa.get("v1", 3)))
                    if len(_living_beasts(eng, side)) >= 3:
                        last_d = getattr(au, "_tr_1281_last_draw_turn", -99)
                        if eng.turn - last_d >= 2:
                            au._tr_1281_last_draw_turn = eng.turn
                            eng._draw_card(side, check_deckout=False)
                elif pk == "tr_be_732_primeval_brood_mother" and _m._once_turn(au, "tr_732_brood", eng.turn):
                    _m._restore_def(eng, side, au, int(pa.get("v1", 5)))
                    used = getattr(u, "_tr_732_buffed", 0)
                    cap = int(pa.get("cap", 6))
                    add = min(int(pa.get("v2", 3)), max(0, cap - used))
                    if add > 0:
                        u.atk += add; u.perm_atk_buff += add
                        u.max_def += add; u.deff += add; u.perm_def_buff += add
                        u._tr_732_buffed = used + add


# =====================================================================
# 2. TURN START & TURN END
# =====================================================================
def tr_on_turn_start(eng: Any, side: int) -> None:
    p = eng.players[side]
    opp_side = 1 - side
    _de.de_on_turn_start(eng, side)
    _ce.ce_on_turn_start(eng, side)
    _gi.gi_on_turn_start(eng, side)
    _hy.hy_on_turn_start(eng, side)
    _ab.ab_on_turn_start(eng, side)
    p._tr_beast_skills_turn = 0
    p._tr_war_summons_turn = 0
    p._tr_war_attackers_turn = []
    p._tr_war_skills_turn = 0
    for u in _m._living(eng, side):
        u._tr_temp_pierce = False
        # === INSECTS COCOON EMERGENCE TRIGGERS ===
        ck = getattr(u, "_tr_in_cocoon_kind", "") or ""
        if ck and u.cocoon_turns <= 0 and u.deff > 0 and not eng.done:
            u._tr_in_cocoon_kind = ""
            if ck == "tr_in_909_rime_silk_cocoon":
                _m._restore_def(eng, side, u, 6)
                for eu in _m._sort_strongest([e for e in _m._living(eng, opp_side) if not e.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, e)])[:2]:
                    eng._apply_status(opp_side, eu, "weaken", 3, source_side=side)
                _spawn_insect_token(eng, side, "Frost Mite", 4, 4, 8)
            elif ck == "tr_in_1105_obsidian_husk_cocoon":
                _m._restore_def(eng, side, u, 8)
                for eu in _m._sort_strongest(_m._living(eng, opp_side))[:2]:
                    if eu.deff > 0 and not eng.done:
                        eng._damage_unit(opp_side, eu, 5, source_side=side, killer_unit=u, is_aoe=True)
                        if eu.deff > 0:
                            _m._apply_vulnerable(eng, opp_side, eu, 1)
            elif ck == "tr_in_656_dew_silk_cocoon":
                _m._restore_def(eng, side, u, 10)
                eng._draw_card(side, check_deckout=False)
                for ins in _active_insects(eng, side, exclude=u):
                    _m._apply_temp_def(ins, 3)
            elif ck == "tr_in_852_thunder_carapace_cocoon":
                _m._restore_def(eng, side, u, 10)
                surv = []
                for eu in _m._sort_strongest(_m._living(eng, opp_side))[:2]:
                    if eu.deff > 0 and not eng.done:
                        eng._damage_unit(opp_side, eu, 6, source_side=side, killer_unit=u, is_aoe=True)
                        if eu.deff > 0:
                            surv.append(eu)
                st = _m._strongest([e for e in surv if not e.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, e)])
                if st is not None:
                    eng._apply_status(opp_side, st, "disarm", 1, source_side=side)
            elif ck == "tr_in_1312_sky_beetle_cocoon":
                _m._restore_def(eng, side, u, 10)
                u.temp_atk_buff += 4
                st = _m._strongest(_m._living(eng, opp_side))
                if st is not None and not eng.done:
                    eng._damage_unit(opp_side, st, 8, source_side=side, killer_unit=u)
                if len(_living_insects_incl_cocoon(eng, side)) >= 3:
                    u.double_strike_temp = True
            elif ck == "tr_in_1351_gale_wing_cocoon":
                _m._restore_def(eng, side, u, 12)
                u.double_strike_temp = True
                for eu in list(_m._living(eng, opp_side)):
                    if eu.deff > 0 and not eng.done:
                        eng._damage_unit(opp_side, eu, 6, source_side=side, killer_unit=u, is_aoe=True)
            elif ck == "tr_in_1239_golden_queen_cocoon":
                _m._restore_def(eng, side, u, 14)
                for _ in range(2):
                    _spawn_insect_token(eng, side, "Radiant Scarab", 7, 6, 11)
                for ins in list(_active_insects(eng, side)):
                    if _has_any_debuff(ins):
                        _m._cleanse_one_with_hooks(eng, side, ins)
            elif ck == "tr_in_1465_fossil_husk_cocoon":
                _m._restore_def(eng, side, u, 14)
                u.stealth = True; u.stealth_turns = max(u.stealth_turns, 2)
                for eu in _m._sort_strongest([e for e in _m._living(eng, opp_side) if not e.is_barrier])[:2]:
                    _m._apply_bleed(eng, opp_side, eu, 3, side)
    _sync_993_taunt(eng, side)
    for u in list(_m._living(eng, side)):
        if u.deff <= 0 or u.is_silenced() or eng.done:
            continue
        for pa in u.passives:
            k = str(pa.get("kind", ""))
            if not k.startswith("tr_"):
                continue
            if k == "tr_be_487_boiling_fin_aura" and _m._once_turn(u, "tr_487_aura", eng.turn):
                if len(_living_beasts(eng, side)) >= 2:
                    for adj in _adj_beasts(eng, side, u.slot):
                        adj.temp_atk_buff += int(pa.get("atk", 2))
            elif k == "tr_be_697_reef_pack_growth" and _m._once_turn(u, "tr_697_growth", eng.turn):
                if len(_living_beasts(eng, side)) >= 3:
                    used = getattr(u, "_mon_total_buff", 0)
                    cap = int(pa.get("cap", 6))
                    add = min(int(pa.get("v1", 2)), max(0, cap - used))
                    if add > 0:
                        u.atk += add; u.perm_atk_buff += add
                        u.max_def += add; u.deff += add; u.perm_def_buff += add
                        u._mon_total_buff = used + add
                    w_o = [b for b in _living_beasts(eng, side, exclude=u) if _m._is_wounded(b)]
                    if w_o:
                        _m._restore_def(eng, side, _m._weakest(w_o), int(pa.get("v2", 3)))
            elif k == "tr_be_1436_dune_falcon_spotter" and _m._once_turn(u, "tr_1436_spot", eng.turn):
                if len(_living_beasts(eng, side)) >= 2:
                    cands = [e for e in _m._living(eng, opp_side) if not e.is_barrier and not e.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, e) and e.bleed_turns <= 0]
                    st = _m._strongest(cands)
                    if st is not None:
                        _m._apply_bleed(eng, opp_side, st, int(pa.get("dur", 2)), side)
                    else:
                        st2 = _m._strongest(_m._living(eng, opp_side))
                        if st2 is not None and not eng.done:
                            eng._damage_unit(opp_side, st2, int(pa.get("v1", 3)), source_side=side, killer_unit=u)
            elif k == "tr_be_669_tidal_brood_shelter" and _m._once_turn(u, "tr_669_shelt", eng.turn):
                if len(_living_beasts(eng, side)) >= 2:
                    w = [b for b in _living_beasts(eng, side) if _m._is_wounded(b)]
                    if w:
                        _m._restore_def(eng, side, _m._weakest(w), int(pa.get("v1", 4)))
                    if u.deff * 2 > u.max_def:
                        p.mana = min(10, p.mana + 1)
            elif k == "tr_be_1438_sovereign_pack_herald" and _m._once_turn(u, "tr_1438_herald", eng.turn):
                for b in _living_beasts(eng, side, exclude=u):
                    b.temp_atk_buff += int(pa.get("atk", 2))
                if len(_living_beasts(eng, side)) >= 3:
                    eng._draw_card(side, check_deckout=False)
            elif k == "tr_be_1255_astral_behemoth_aegis" and _m._once_turn(u, "tr_1255_aegis", eng.turn):
                if len(_living_beasts(eng, side)) >= 3:
                    st = _m._strongest([e for e in _m._living(eng, opp_side) if _m._has_active_skill(e) and not e.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, e)])
                    if st is not None:
                        eng._apply_status(opp_side, st, "skill_lock", int(pa.get("dur", 1)), source_side=side)
                    eng._heal_commander_with_hooks(side, int(pa.get("hp", 5)))
            # === WARRIORS TURN-START ===
            elif k == "tr_wa_939_frost_cavalry_banner" and _m._once_turn(u, "tr_939_ban", eng.turn):
                if len(_living_warriors(eng, side)) >= 2:
                    tgt = _m._strongest(_living_warriors(eng, side, exclude=u))
                    if tgt is not None:
                        used = getattr(tgt, "_tr_939_buffed", 0)
                        cap = int(pa.get("cap", 6))
                        add = min(int(pa.get("v1", 2)), max(0, cap - used))
                        if add > 0:
                            tgt.atk += add; tgt.perm_atk_buff += add
                            tgt.max_def += add; tgt.deff += add; tgt.perm_def_buff += add
                            tgt._tr_939_buffed = used + add
            elif k == "tr_wa_1451_dune_valkyrie_aegis" and _m._once_turn(u, "tr_1451_aegis", eng.turn):
                if len(_living_warriors(eng, side)) >= 2:
                    w = [x for x in _living_warriors(eng, side) if _m._is_wounded(x)]
                    if w:
                        _m._restore_def(eng, side, _m._weakest(w), int(pa.get("v2", 4)))
                    opp_u = _m._opp_unit(eng, opp_side, u.slot)
                    tgt = opp_u if (opp_u is not None and not opp_u.is_barrier and not opp_u.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, opp_u)) else _m._strongest([e for e in _m._living(eng, opp_side) if not e.is_barrier and not e.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, e)])
                    if tgt is not None:
                        eng._apply_status(opp_side, tgt, "blind", int(pa.get("dur", 1)), source_side=side)
            elif k == "tr_wa_1128_iron_marshals_standard" and _m._once_turn(u, "tr_1128_std", eng.turn):
                for w in _living_warriors(eng, side):
                    if _is_flank(w.slot):
                        w.temp_atk_buff += int(pa.get("atk", 3))
                    elif _is_center(w.slot):
                        _m._apply_temp_def(w, int(pa.get("v1", 4)))
            elif k == "tr_wa_666_empress_tactical_tides" and _m._once_turn(u, "tr_666_emp", eng.turn):
                if len(_living_warriors(eng, side)) >= 2:
                    eng.players[opp_side].locked_mana_next = min(3, eng.players[opp_side].locked_mana_next + 1)
                    eng._draw_card(side, check_deckout=False)
            # === INSECTS TURN-START ===
            elif k == "tr_in_728_pollen_spore_mend" and _m._once_turn(u, "tr_728_mend", eng.turn):
                if len(_living_insects_incl_cocoon(eng, side)) >= 2:
                    w = [x for x in _active_insects(eng, side) if _m._is_wounded(x)]
                    if w:
                        _m._restore_def(eng, side, _m._weakest(w), int(pa.get("v1", 3)))
            elif k == "tr_in_1446_dune_swarm_pollen" and _m._once_turn(u, "tr_1446_pol", eng.turn):
                others = _active_insects(eng, side, exclude=u)
                if len(_living_insects_incl_cocoon(eng, side)) >= 3:
                    for ins in others:
                        ins.temp_atk_buff += int(pa.get("atk", 2))
                elif others:
                    _m._strongest(others).temp_atk_buff += int(pa.get("atk", 2))
            elif k == "tr_in_1259_solar_colony_sustenance" and _m._once_turn(u, "tr_1259_sus", eng.turn):
                if len(_living_insects_incl_cocoon(eng, side)) >= 3:
                    aff = [x for x in _active_insects(eng, side) if _has_any_debuff(x)]
                    if aff:
                        _m._cleanse_one_with_hooks(eng, side, _m._strongest(aff))
                    eng._heal_commander_with_hooks(side, int(pa.get("hp", 4)))
            elif k == "tr_in_764_eternal_overmind_matriarch" and _m._once_turn(u, "tr_764_mat", eng.turn):
                _spawn_insect_token(eng, side, "Apex Larva", 2, 7, 12)
                if len(_living_insects_incl_cocoon(eng, side)) >= 3:
                    cap = int(pa.get("cap", 6))
                    inc = int(pa.get("v1", 2))
                    for ins in _active_insects(eng, side):
                        used = getattr(ins, "_tr_764_buffed", 0)
                        add = min(inc, max(0, cap - used))
                        if add > 0:
                            ins.atk += add; ins.perm_atk_buff += add
                            ins.max_def += add; ins.deff += add; ins.perm_def_buff += add
                            ins._tr_764_buffed = used + add
            # === UNDEAD TURN-START ===
            elif k == "tr_un_556_ashen_queen_dirge" and _m._once_turn(u, "tr_un_556_ts", eng.turn):
                if _grave_undead_count(eng, side) >= 2:
                    for ally in _m._sort_strongest(_living_undead(eng, side, exclude=u))[:2]:
                        ally.temp_atk_buff += int(pa.get("atk", 3))
                    st = _m._strongest(_m._living(eng, opp_side))
                    if st is not None:
                        _m._apply_burn(eng, opp_side, st, int(pa.get("v1", 4)), int(pa.get("dur", 2)), side)
            elif k == "tr_un_537_pyre_bone_lord_aura" and _m._once_turn(u, "tr_un_537_ts", eng.turn):
                for ally in _living_undead(eng, side, exclude=u):
                    ally.temp_atk_buff += int(pa.get("atk", 3))
                st = _m._strongest(_m._living(eng, opp_side))
                if st is not None:
                    _m._apply_burn(eng, opp_side, st, int(pa.get("v1", 4)), int(pa.get("dur", 2)), side)
            elif k == "tr_un_1464_crimson_dune_overlord" and _m._once_turn(u, "tr_un_1464_ts", eng.turn):
                st = _m._strongest([e for e in _m._living(eng, opp_side) if not e.is_barrier])
                if st is not None:
                    _m._apply_bleed(eng, opp_side, st, int(pa.get("dur", 3)), side)
                eng._damage_commander(opp_side, int(pa.get("face", 3)), source_side=side)
                eng._heal_commander_with_hooks(side, int(pa.get("hp", 3)))
            # === MAGES TURN-START ===
            elif k == "tr_ma_1235_temple_mana_reserve" and _m._once_turn(u, "tr_ma_1235_ts", eng.turn):
                if len(p.hand) >= 5 or len(_living_mages(eng, side, exclude=u)) >= 2:
                    p.mana = min(10, p.mana + int(pa.get("mana", 1)))
            elif k == "tr_ma_1045_asteroid_ward_citadel" and _m._once_turn(u, "tr_ma_1045_ts", eng.turn):
                if len(p.hand) >= 4 or len(_living_mages(eng, side, exclude=u)) >= 2:
                    _m._restore_def(eng, side, u, int(pa.get("v1", 5)))
                    eng._heal_commander_with_hooks(side, int(pa.get("hp", 3)))


def tr_on_turn_end_pre_burn(eng: Any, side: int) -> None:
    p = eng.players[side]
    opp_side = 1 - side
    _de.de_on_turn_end_pre_burn(eng, side)
    _ce.ce_on_turn_end_pre_burn(eng, side)
    _gi.gi_on_turn_end_pre_burn(eng, side)
    _hy.hy_on_turn_end_pre_burn(eng, side)
    _ab.ab_on_turn_end_pre_burn(eng, side)
    p._tr_last_turn_manual_skills = int(getattr(p, "_mon_manual_skills_turn", 0))
    p._tr_ma_last_turn_spells = int(getattr(p, "spells_played_turn", 0))
    for u in list(_m._living(eng, side)):
        if u.deff <= 0 or u.is_silenced() or eng.done:
            continue
        for pa in u.passives:
            k = str(pa.get("kind", ""))
            if not k.startswith("tr_"):
                continue
            if k == "tr_be_896_winter_den_warmth" and _m._once_turn(u, "tr_896_warm", eng.turn):
                if len(_living_beasts(eng, side)) >= 2:
                    w = [b for b in _living_beasts(eng, side) if _m._is_wounded(b)]
                    if w:
                        _m._restore_def(eng, side, _m._weakest(w), int(pa.get("v1", 3)))
            elif k == "tr_be_1436_blood_scent_rally" and _m._once_turn(u, "tr_1436_rally", eng.turn):
                distinct = [e for e in _m._living(eng, opp_side) if _m._is_wounded(e) or e.bleed_turns > 0]
                if len(distinct) >= 2:
                    cap = int(pa.get("cap", 6))
                    inc = int(pa.get("v1", 2))
                    for tgt in _m._sort_strongest(_living_beasts(eng, side, exclude=u))[:2]:
                        used = getattr(tgt, "_tr_1436_buffed", 0)
                        add = min(inc, max(0, cap - used))
                        if add > 0:
                            tgt.atk += add; tgt.perm_atk_buff += add; tgt._tr_1436_buffed = used + add
            elif k == "tr_be_1458_dune_shark_carapace" and _m._once_turn(u, "tr_1458_regen", eng.turn):
                if len(_living_beasts(eng, side)) >= 2:
                    _m._restore_def(eng, side, u, int(pa.get("v1", 3)))
            elif k == "tr_be_1205_dazzling_talon_tax" and _m._once_turn(u, "tr_1205_tax", eng.turn):
                if len(_living_beasts(eng, side)) >= 3:
                    st = _m._strongest(_m._living(eng, opp_side))
                    if st is not None:
                        _m._strip_one_positive_buff(st)
                    fd = int(pa.get("v2", 5)) if _m._hp_ge_70(eng, side) else int(pa.get("face", 3))
                    eng._damage_commander(opp_side, fd, source_side=side)
            elif k == "tr_be_1255_pack_crown_dominion" and _m._once_turn(u, "tr_1255_crown", eng.turn):
                if len(_living_beasts(eng, side)) >= 3:
                    cap = int(pa.get("cap", 6))
                    inc = int(pa.get("v1", 2))
                    for tgt in _living_beasts(eng, side):
                        used = getattr(tgt, "_tr_1255_buffed", 0)
                        add = min(inc, max(0, cap - used))
                        if add > 0:
                            tgt.atk += add; tgt.perm_atk_buff += add
                            tgt.max_def += add; tgt.deff += add; tgt.perm_def_buff += add
                            tgt._tr_1255_buffed = used + add
            # === WARRIORS TURN-END ===
            elif k == "tr_wa_1209_valkyrie_field_command" and _m._once_turn(u, "tr_1209_cmd", eng.turn):
                if len(getattr(p, "_tr_war_attackers_turn", [])) >= 2:
                    eng._heal_commander_with_hooks(side, int(pa.get("hp", 5)))
                    w = [x for x in _living_warriors(eng, side) if _m._is_wounded(x)]
                    if w:
                        _m._restore_def(eng, side, _m._weakest(w), int(pa.get("v1", 4)))
            elif k == "tr_wa_735_overgrown_flank_trap" and _m._once_turn(u, "tr_735_trap", eng.turn):
                rooted = [e for e in _m._living(eng, opp_side) if e.rooted > 0]
                if rooted:
                    for eu in list(rooted):
                        if eu.deff > 0 and not eng.done:
                            eng._damage_unit(opp_side, eu, int(pa.get("v1", 4)), source_side=side, killer_unit=u, is_aoe=True)
                    w = [x for x in _living_warriors(eng, side) if _m._is_wounded(x)]
                    if w:
                        _m._restore_def(eng, side, _m._weakest(w), int(pa.get("v2", 4)))
            elif k == "tr_wa_666_high_command_counter_tide" and _m._once_turn(u, "tr_666_tide", eng.turn):
                if len(getattr(p, "_tr_war_attackers_turn", [])) >= 2:
                    b_cands = [e for e in _m._living(eng, opp_side) if e.tier <= 4 and e.rooted <= 0 and not e.is_barrier]
                    bounced = False
                    if b_cands:
                        bounced = _m._bounce_enemy(eng, side, opp_side, _m._weakest(b_cands))
                    if not bounced and not eng.done:
                        st = _m._strongest(_m._living(eng, opp_side))
                        if st is not None:
                            eng._damage_unit(opp_side, st, int(pa.get("v1", 7)), source_side=side, killer_unit=u)
                        if not eng.done:
                            eng._damage_commander(opp_side, int(pa.get("face", 5)), source_side=side)
            # === INSECTS TURN-END ===
            elif k == "tr_in_1176_sun_shell_swarm_horn" and _m._once_turn(u, "tr_1176_horn", eng.turn):
                if len(_living_insects_incl_cocoon(eng, side)) >= 3:
                    used = getattr(u, "_mon_total_buff", 0)
                    cap = int(pa.get("cap", 6))
                    add = min(int(pa.get("v1", 2)), max(0, cap - used))
                    if add > 0:
                        u.atk += add; u.perm_atk_buff += add
                        u.max_def += add; u.deff += add; u.perm_def_buff += add
                        u._mon_total_buff = used + add
                    _m._cleanse_one_with_hooks(eng, side, u)
            elif k == "tr_in_892_chilled_sting_resonance" and _m._once_turn(u, "tr_892_res", eng.turn):
                cands = _m._sort_strongest([e for e in _m._living(eng, opp_side) if e.poison > 0 or e.bleed_turns > 0 or _m._is_weakened(e)])[:int(pa.get("cap", 3))]
                for eu in cands:
                    if eu.deff > 0 and not eng.done:
                        eng._damage_unit(opp_side, eu, int(pa.get("v1", 2)), source_side=side, killer_unit=u, is_aoe=True)
            elif k == "tr_in_1187_radiant_brood_mend" and _m._once_turn(u, "tr_1187_mend", eng.turn):
                if len(_living_insects_incl_cocoon(eng, side)) >= 3:
                    w = [x for x in _active_insects(eng, side) if _m._is_wounded(x)]
                    if w:
                        _m._restore_def(eng, side, _m._weakest(w), int(pa.get("v1", 3)))
            elif k == "tr_in_1446_blood_nectar_siphon" and _m._once_turn(u, "tr_1446_siph", eng.turn):
                if any(e.bleed_turns > 0 or e.poison > 0 for e in _m._living(eng, opp_side)):
                    eng._heal_commander_with_hooks(side, int(pa.get("hp", 4)))
                    w = [x for x in _active_insects(eng, side) if _m._is_wounded(x)]
                    if w:
                        _m._restore_def(eng, side, _m._weakest(w), int(pa.get("v1", 3)))
            elif k == "tr_in_1440_silken_brood_ambush" and _m._once_turn(u, "tr_1440_amb", eng.turn):
                if any(e.rooted > 0 or e.blind_turns > 0 for e in _m._living(eng, opp_side)):
                    _spawn_insect_token(eng, side, "Dune Spiderling", 9, 5, 9)
                    eng._damage_commander(opp_side, int(pa.get("face", 3)), source_side=side)
            elif k == "tr_in_963_cryo_hive_attrition" and _m._once_turn(u, "tr_963_att", eng.turn):
                cands = _m._sort_strongest([e for e in _m._living(eng, opp_side) if _m._is_weakened(e) or e.frozen > 0 or e.rooted > 0])[:2]
                hit_any = False
                for eu in cands:
                    if eu.deff > 0 and not eng.done:
                        dlt = eng._damage_unit(opp_side, eu, int(pa.get("v1", 4)), source_side=side, killer_unit=u, is_aoe=True)
                        if dlt > 0:
                            hit_any = True
                if hit_any:
                    eng._heal_commander_with_hooks(side, int(pa.get("hp", 4)))
            # === UNDEAD TURN-END ===
            elif k == "tr_un_878_frost_armor_ward" and _m._once_turn(u, "tr_un_878_te", eng.turn):
                w = [x for x in _living_undead(eng, side) if _m._is_wounded(x)]
                if w:
                    _m._restore_def(eng, side, _m._weakest(w), int(pa.get("v1", 4)))
            # === MAGES TURN-END ===
            elif k == "tr_ma_1139_grave_spell_distill" and _m._once_turn(u, "tr_ma_1139_te", eng.turn):
                if p.spells_played_turn >= 2 or len(p.hand) >= 5:
                    st = _m._strongest(_m._living(eng, opp_side))
                    if st is not None and not eng.done:
                        eng._damage_unit(opp_side, st, int(pa.get("v1", 3)), source_side=side, killer_unit=u)
                    eng._heal_commander_with_hooks(side, int(pa.get("hp", 3)))
            elif k == "tr_ma_1195_astral_sanctum_ward" and _m._once_turn(u, "tr_ma_1195_te", eng.turn):
                if len(p.hand) >= 4:
                    _m._restore_def(eng, side, u, int(pa.get("v1", 4)))
                    eng._heal_commander_with_hooks(side, int(pa.get("hp", 3)))
            elif k == "tr_ma_953_frozen_epoch_citadel" and _m._once_turn(u, "tr_ma_953_te", eng.turn):
                st = _m._strongest([e for e in _m._living(eng, opp_side) if not e.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, e)])
                if st is not None:
                    eng._apply_status(opp_side, st, "weaken", int(pa.get("v2", 3)), source_side=side)
                if len(p.hand) >= 5:
                    _m._restore_def(eng, side, u, int(pa.get("v3", 5)))


# =====================================================================
# 3. MANUAL SKILL & EXTRA DRAW HOOKS
# =====================================================================
def tr_on_manual_skill_pre(eng: Any, side: int, caster: Optional[MonsterUnit]) -> None:
    if eng.done or caster is None:
        return
    _de.de_on_manual_skill_pre(eng, side, caster)
    _ce.ce_on_manual_skill_pre(eng, side, caster)
    _hy.hy_on_manual_skill_pre(eng, side, caster)
    _ab.ab_on_manual_skill_pre(eng, side, caster)
    p = eng.players[side]
    opp_side = 1 - side
    if caster.tribe == TRIBE_WARRIORS:
        p._tr_war_skills_turn = int(getattr(p, "_tr_war_skills_turn", 0)) + 1
        w_sk = p._tr_war_skills_turn
        for u in list(_m._living(eng, side)):
            if u.deff <= 0 or u.is_silenced() or eng.done:
                continue
            for pa in u.passives:
                k = str(pa.get("kind", ""))
                if k == "tr_wa_834_volt_discipline_reflex" and _m._once_turn(u, "tr_834_ref", eng.turn):
                    _m._apply_temp_def(u, int(pa.get("v1", 3)))
                elif k == "tr_wa_832_storm_axe_charge" and w_sk == 1 and _m._once_turn(u, "tr_832_chg", eng.turn):
                    u.temp_atk_buff += int(pa.get("atk", 4))
                    u._tr_temp_pierce = True
    if caster.tribe == TRIBE_INSECTS:
        for u in list(_m._living(eng, side)):
            if u.deff <= 0 or u.is_silenced() or eng.done:
                continue
            for pa in u.passives:
                if pa.get("kind") == "tr_in_844_static_antenna_relay" and _m._once_turn(u, "tr_844_rel", eng.turn):
                    p.mana = min(10, p.mana + 1)
                    st = _m._strongest(_m._living(eng, opp_side))
                    if st is not None and not eng.done:
                        eng._damage_unit(opp_side, st, int(pa.get("v1", 3)), source_side=side, killer_unit=u)
    if caster.tribe == TRIBE_UNDEAD:
        for u in list(_m._living(eng, side)):
            if u.deff <= 0 or u.is_silenced() or eng.done:
                continue
            for pa in u.passives:
                pk = str(pa.get("kind", ""))
                if pk == "tr_un_846_volt_reaper_conduit" and _m._once_turn(u, "tr_un_846_cond", eng.turn):
                    w = [x for x in _living_undead(eng, side) if _m._is_wounded(x)]
                    if w:
                        _m._restore_def(eng, side, _m._weakest(w), int(pa.get("v1", 3)))
                    st = _m._strongest(_m._living(eng, opp_side))
                    if st is not None and not eng.done:
                        eng._damage_unit(opp_side, st, int(pa.get("v2", 3)), source_side=side, killer_unit=u)
                elif pk == "tr_un_830_storm_banshee_shriek" and _m._once_turn(u, "tr_un_830_shr", eng.turn):
                    st = _m._strongest(_m._living(eng, opp_side))
                    if st is not None and not eng.done:
                        eng._damage_unit(opp_side, st, int(pa.get("v1", 4)), source_side=side, killer_unit=u)
                    if _both_graves_monsters_count(eng) >= 5:
                        u.temp_atk_buff += int(pa.get("atk", 3))
                elif pk == "tr_un_829_static_blood_tax" and _m._once_turn(u, "tr_un_829_tax", eng.turn):
                    st = _m._strongest(_m._living(eng, opp_side))
                    if st is not None and not eng.done:
                        eng._damage_unit(opp_side, st, int(pa.get("v1", 4)), source_side=side, killer_unit=u)
                    eng._heal_commander_with_hooks(side, int(pa.get("hp", 3)))
    if caster.tribe != TRIBE_BEASTS:
        return
    p._tr_beast_skills_turn = int(getattr(p, "_tr_beast_skills_turn", 0)) + 1
    b_cnt = p._tr_beast_skills_turn
    for u in list(_m._living(eng, side)):
        if u.deff <= 0 or u.is_silenced() or eng.done:
            continue
        for pa in u.passives:
            k = str(pa.get("kind", ""))
            if k == "tr_be_779_static_tail_jolt" and _m._once_turn(u, "tr_779_jolt", eng.turn):
                st = _m._strongest(_m._living(eng, opp_side))
                if st is not None and not eng.done:
                    eng._damage_unit(opp_side, st, int(pa.get("v1", 3)), source_side=side, killer_unit=u)
            elif k == "tr_be_850_burrow_charge_surge" and _m._once_turn(u, "tr_850_surge", eng.turn):
                u.temp_atk_buff += int(pa.get("atk", 4))
            elif k == "tr_be_866_storm_wyvern_pack_chain" and b_cnt == 2 and _m._once_turn(u, "tr_866_chain", eng.turn):
                u.double_strike_temp = True


def tr_on_extra_draw(eng: Any, side: int) -> None:
    if eng.done:
        return
    for u in list(_m._living(eng, side)):
        if u.deff <= 0 or u.is_silenced() or eng.done:
            continue
        for pa in u.passives:
            if pa.get("kind") == "tr_be_590_current_glide_recovery" and _m._once_turn(u, "tr_590_rec", eng.turn):
                tgt = _m._strongest(_living_beasts(eng, side, exclude=u))
                if tgt is not None:
                    used = getattr(tgt, "_tr_590_buffed", 0)
                    cap = int(pa.get("cap", 6))
                    add = min(int(pa.get("v1", 2)), max(0, cap - used))
                    if add > 0:
                        tgt.atk += add; tgt.perm_atk_buff += add
                        tgt.max_def += add; tgt.deff += add; tgt.perm_def_buff += add
                        tgt._tr_590_buffed = used + add
                _m._restore_def(eng, side, u, int(pa.get("v2", 3)))
            elif pa.get("kind") == "tr_ma_1429_dune_shaman_draw_boon" and _m._once_turn(u, "tr_ma_1429_drw", eng.turn):
                st_m = _m._strongest(_living_mages(eng, side, exclude=u))
                if st_m is not None:
                    st_m.temp_atk_buff += int(pa.get("atk", 2))
                    _m._apply_temp_def(st_m, int(pa.get("v1", 2)))
                _m._restore_def(eng, side, u, int(pa.get("v2", 3)))
            elif pa.get("kind") == "tr_ma_1063_monolith_mana_tap" and _m._once_turn(u, "tr_ma_1063_drw", eng.turn):
                eng.players[side].mana = min(10, eng.players[side].mana + int(pa.get("mana", 1)))
                _m._restore_def(eng, side, u, int(pa.get("v1", 3)))
            elif pa.get("kind") == "tr_ma_664_chrono_tide_bastion" and _m._once_turn(u, "tr_ma_664_drw", eng.turn):
                _m._restore_def(eng, side, u, int(pa.get("v1", 5)))
                eng._heal_commander_with_hooks(side, int(pa.get("hp", 3)))
            elif pa.get("kind") == "tr_ma_1330_gale_archive_flow" and _m._once_turn(u, "tr_ma_1330_drw", eng.turn):
                eng._heal_commander_with_hooks(side, int(pa.get("hp", 4)))
                opp_side = 1 - side
                st = _m._strongest(_m._living(eng, opp_side))
                if st is not None and not eng.done:
                    eng._damage_unit(opp_side, st, int(pa.get("v1", 4)), source_side=side, killer_unit=u)


def tr_on_spell_cast(eng: Any, caster_side: int) -> None:
    """Post-spell-resolution hooks for Owner Spell Cast AND Opponent Enemy Spell Cast."""
    if eng.done:
        return
    _de.de_on_spell_cast(eng, caster_side)
    _ce.ce_on_spell_cast(eng, caster_side)
    opp_side = 1 - caster_side
    # A. Owner Spell Cast observers
    for u in list(_m._living(eng, caster_side)):
        if u.deff <= 0 or u.is_silenced() or eng.done:
            continue
        for pa in u.passives:
            k = str(pa.get("kind", ""))
            if not k.startswith("tr_ma_"):
                continue
            if k == "tr_ma_708_runesmith_ward_shell" and _m._once_turn(u, "tr_ma_708_sp", eng.turn):
                _m._restore_def(eng, caster_side, u, int(pa.get("v1", 3)))
                wk_m = _m._weakest(_living_mages(eng, caster_side, exclude=u))
                if wk_m is not None:
                    _m._apply_temp_def(wk_m, int(pa.get("v2", 2)))
            elif k == "tr_ma_1375_sand_oracle_omen" and _m._once_turn(u, "tr_ma_1375_sp", eng.turn):
                st = _m._strongest([e for e in _m._living(eng, opp_side) if not e.is_barrier])
                if st is not None:
                    _m._apply_bleed(eng, opp_side, st, int(pa.get("dur", 3)), caster_side)
                w = [x for x in _living_mages(eng, caster_side) if _m._is_wounded(x)]
                if w:
                    _m._restore_def(eng, caster_side, _m._weakest(w), int(pa.get("v1", 2)))
            elif k == "tr_ma_691_astral_canopy_ward" and _m._once_turn(u, "tr_ma_691_sp", eng.turn):
                _m._restore_def(eng, caster_side, u, int(pa.get("v1", 4)))
                eng._heal_commander_with_hooks(caster_side, int(pa.get("hp", 3)))
            elif k == "tr_ma_772_lich_spell_jolt" and _m._once_turn(u, "tr_ma_772_sp", eng.turn):
                st = _m._strongest(_m._living(eng, opp_side))
                if st is not None and not eng.done:
                    eng._damage_unit(opp_side, st, int(pa.get("v1", 3)), source_side=caster_side, killer_unit=u)
                u.temp_atk_buff += int(pa.get("atk", 2))
            elif k == "tr_ma_1139_blight_alchemist_brew" and _m._once_turn(u, "tr_ma_1139_sp", eng.turn):
                st = _m._strongest([e for e in _m._living(eng, opp_side) if not e.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, e)])
                if st is not None:
                    _m._apply_vulnerable(eng, opp_side, st, 1)
                    eng._apply_status(opp_side, st, "anti_heal", int(pa.get("dur", 2)), source_side=caster_side)
            elif k == "tr_ma_509_pyre_grimoire_seal" and _m._once_turn(u, "tr_ma_509_sp", eng.turn):
                st = _m._strongest(_m._living(eng, opp_side))
                if st is not None:
                    _m._apply_burn(eng, opp_side, st, int(pa.get("v1", 4)), int(pa.get("dur", 2)), caster_side)
                    _m._strip_one_positive_buff(st)
            elif k == "tr_ma_731_verdant_scribe_ink" and _m._once_turn(u, "tr_ma_731_sp", eng.turn):
                used = getattr(u, "_mon_total_buff", 0)
                cap = int(pa.get("cap", 6))
                add = min(int(pa.get("v1", 2)), max(0, cap - used))
                if add > 0:
                    u.atk += add; u.perm_atk_buff += add
                    u.max_def += add; u.deff += add; u.perm_def_buff += add
                    u._mon_total_buff = used + add
                _m._restore_def(eng, caster_side, u, int(pa.get("v2", 3)))
            elif k == "tr_ma_1235_oracle_spell_sanctify" and _m._once_turn(u, "tr_ma_1235_sp", eng.turn):
                aff = [x for x in _living_mages(eng, caster_side) if _has_any_debuff(x)]
                if aff:
                    _m._cleanse_one_with_hooks(eng, caster_side, _m._weakest(aff))
                eng._heal_commander_with_hooks(caster_side, int(pa.get("hp", 4)))
            elif k == "tr_ma_1246_radiant_scribe_surge" and _m._once_turn(u, "tr_ma_1246_sp", eng.turn):
                st = _m._strongest(_m._living(eng, opp_side))
                if st is not None and not eng.done:
                    eng._damage_unit(opp_side, st, int(pa.get("v1", 4)), source_side=caster_side, killer_unit=u)
                if _m._hp_ge_70(eng, caster_side) and not eng.done:
                    eng._damage_commander(opp_side, int(pa.get("face", 3)), source_side=caster_side)
            elif k == "tr_ma_930_frost_shaman_chill" and _m._once_turn(u, "tr_ma_930_sp", eng.turn):
                for eu in _m._sort_strongest([e for e in _m._living(eng, opp_side) if not e.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, e)])[:2]:
                    eng._apply_status(opp_side, eu, "weaken", int(pa.get("v1", 3)), source_side=caster_side)
            elif k == "tr_ma_1020_granite_grimoire_might" and _m._once_turn(u, "tr_ma_1020_sp", eng.turn):
                _m._apply_temp_def(u, int(pa.get("v1", 4)))
                if _m._has_frozen_lane(eng, opp_side) or any(e.rooted > 0 for e in _m._living(eng, opp_side)):
                    st = _m._strongest(_m._living(eng, opp_side))
                    if st is not None and not eng.done:
                        eng._damage_unit(opp_side, st, int(pa.get("v2", 4)), source_side=caster_side, killer_unit=u)
            elif k == "tr_ma_1063_stone_lich_archive" and _m._once_turn(u, "tr_ma_1063_sp", eng.turn):
                tgt = _m._strongest(_living_mages(eng, caster_side, exclude=u))
                if tgt is not None:
                    used = getattr(tgt, "_tr_ma_1063_buffed", 0)
                    cap = int(pa.get("cap", 6))
                    add = min(int(pa.get("v1", 3)), max(0, cap - used))
                    if add > 0:
                        tgt.max_def += add; tgt.deff += add; tgt.perm_def_buff += add; tgt._tr_ma_1063_buffed = used + add
                eng._heal_commander_with_hooks(caster_side, int(pa.get("hp", 3)))
            elif k == "tr_ma_818_chrono_volt_overclock" and _m._once_turn(u, "tr_ma_818_sp", eng.turn):
                u.double_strike_temp = True
                eng.players[caster_side].mana = min(10, eng.players[caster_side].mana + int(pa.get("mana", 1)))
            elif k == "tr_ma_1048_archmage_stone_mastery" and _m._once_turn(u, "tr_ma_1048_sp", eng.turn):
                tgt = _m._strongest(_living_mages(eng, caster_side, exclude=u)) or u
                used = getattr(tgt, "_tr_ma_1048_buffed", 0)
                cap = int(pa.get("cap", 6))
                add = min(int(pa.get("v1", 2)), max(0, cap - used))
                if add > 0:
                    tgt.atk += add; tgt.perm_atk_buff += add
                    tgt.max_def += add; tgt.deff += add; tgt.perm_def_buff += add
                    tgt._tr_ma_1048_buffed = used + add
                st = _m._strongest(_m._living(eng, opp_side))
                if st is not None and not eng.done:
                    eng._damage_unit(opp_side, st, int(pa.get("v2", 4)), source_side=caster_side, killer_unit=u)
            elif k == "tr_ma_1330_sky_archmage_discount" and _m._once_turn(u, "tr_ma_1330_sp", eng.turn):
                for mg in _living_mages(eng, caster_side):
                    mg.temp_atk_buff += int(pa.get("atk", 2))
                    mg._mon_temp_ev = max(getattr(mg, "_mon_temp_ev", 0), int(pa.get("ev", 15)))
            elif k == "tr_ma_661_tidal_archmage_sovereign" and _m._once_turn(u, "tr_ma_661_sp", eng.turn):
                for eu in _m._sort_strongest(_m._living(eng, opp_side))[:2]:
                    if eu.deff > 0 and not eng.done:
                        eng._damage_unit(opp_side, eu, int(pa.get("v1", 5)), source_side=caster_side, killer_unit=u, is_aoe=True)
                last_d = getattr(u, "_tr_ma_661_last_draw_turn", -99)
                if eng.turn - last_d >= 2 and not eng.done:
                    u._tr_ma_661_last_draw_turn = eng.turn
                    eng._draw_card(caster_side, check_deckout=False)

    # B. Opponent Enemy Spell Cast observers (#1094, #1223, #515, #1308, #1148, #1153)
    for u in list(_m._living(eng, opp_side)):
        if u.deff <= 0 or u.is_silenced() or eng.done:
            continue
        for pa in u.passives:
            k = str(pa.get("kind", ""))
            if k == "tr_ma_1094_dark_oracle_spell_tax" and _m._once_turn(u, "tr_ma_1094_tax", eng.turn):
                eng._damage_commander(caster_side, int(pa.get("face", 4)), source_side=opp_side)
                st = _m._strongest(_m._living(eng, caster_side))
                if st is not None and not eng.done:
                    _m._apply_vulnerable(eng, caster_side, st, 1)
            elif k == "tr_ma_1223_radiant_lich_seal" and _m._once_turn(u, "tr_ma_1223_sp", eng.turn):
                aff = [x for x in _living_mages(eng, opp_side) if _has_any_debuff(x)]
                if aff:
                    _m._cleanse_one_with_hooks(eng, opp_side, _m._strongest(aff))
                st = _m._strongest([e for e in _m._living(eng, caster_side) if not e.is_barrier and not e.status_immune and not _m.mon_has_adj_status_immune(eng, caster_side, e)])
                if st is not None:
                    eng._apply_status(caster_side, st, "blind", int(pa.get("dur", 1)), source_side=opp_side)
            elif k == "tr_ma_515_counter_star_flare" and _m._once_turn(u, "tr_ma_515_sp", eng.turn):
                st = _m._strongest(_m._living(eng, caster_side))
                if st is not None and not eng.done:
                    eng._damage_unit(caster_side, st, int(pa.get("v1", 5)), source_side=opp_side, killer_unit=u)
                    if st.deff > 0:
                        _m._apply_burn(eng, caster_side, st, int(pa.get("v2", 4)), int(pa.get("dur", 2)), opp_side)
            elif k == "tr_ma_1308_wind_spell_siphon" and _m._once_turn(u, "tr_ma_1308_sp", eng.turn):
                _m._restore_def(eng, opp_side, u, int(pa.get("v1", 5)))
                last_d = getattr(u, "_tr_ma_1308_last_draw_turn", -99)
                if eng.turn - last_d >= 2 and not eng.done:
                    u._tr_ma_1308_last_draw_turn = eng.turn
                    eng._draw_card(opp_side, check_deckout=False)
            elif k == "tr_ma_1148_arcane_eclipse_tax" and _m._once_turn(u, "tr_ma_1148_sp", eng.turn):
                eng._damage_commander(caster_side, int(pa.get("face", 4)), source_side=opp_side)
                eng._heal_commander_with_hooks(opp_side, int(pa.get("hp", 4)))
                u.temp_atk_buff += int(pa.get("atk", 3))
            elif k == "tr_ma_1153_temporal_counter_tax" and _m._once_turn(u, "tr_ma_1153_sp", eng.turn):
                eng._damage_commander(caster_side, int(pa.get("face", 6)), source_side=opp_side)
                eng.players[caster_side].locked_mana_next = min(3, eng.players[caster_side].locked_mana_next + 1)
                eng._heal_commander_with_hooks(opp_side, int(pa.get("hp", 4)))


# =====================================================================
# 4. COMBAT HOOKS (ATTACK BONUS, ATTACK AFTER, DR, AOE DR, CAP, DEFENDED)
# =====================================================================
def tr_attack_bonus_dmg(eng: Any, side: int, attacker: MonsterUnit, defender: MonsterUnit) -> int:
    if attacker is None or attacker.is_silenced() or defender is None:
        return 0
    opp_side = 1 - side
    bonus = _de.de_attack_bonus_dmg(eng, side, attacker, defender) + _ce.ce_attack_bonus_dmg(eng, side, attacker, defender) + _gi.gi_attack_bonus_dmg(eng, side, attacker, defender) + _hy.hy_attack_bonus_dmg(eng, side, attacker, defender) + _ab.ab_attack_bonus_dmg(eng, side, attacker, defender)
    attacker._tr_pre_stealth = bool(attacker.stealth or attacker.stealth_turns > 0)
    attacker._tr_un_pre_debuffed = _has_any_debuff(defender)
    attacker._tr_un_pre_wounded_bleed = bool(_m._is_wounded(defender) or defender.bleed_turns > 0)
    attacker._tr_un_pre_pois_root = bool(defender.poison > 0 or defender.rooted > 0)
    attacker._tr_ma_pre_burning = bool(defender.burn_turns > 0)
    attacker._tr_ma_pre_wk_frz = bool(_m._is_weakened(defender) or defender.frozen > 0)
    attacker._tr_ma_pre_root = bool(defender.rooted > 0)
    attacker._tr_ma_pre_hand_ge4 = bool(len(eng.players[side].hand) >= 4)
    other_b = len(_living_beasts(eng, side, exclude=attacker))
    all_b = len(_living_beasts(eng, side))
    for pa in attacker.passives:
        k = str(pa.get("kind", ""))
        if not k.startswith("tr_"):
            continue
        if k == "tr_be_676_venom_pack_ambush" and other_b >= 1 and _m._once_turn(attacker, "tr_676_amb", eng.turn):
            bonus += int(pa.get("v1", 2))
        elif k == "tr_be_676_predators_siphon" and (defender.poison > 0 or defender.rooted > 0) and _m._once_turn(attacker, "tr_676_siph", eng.turn):
            eng._heal_commander_with_hooks(side, int(pa.get("hp", 3)))
            _m._restore_def(eng, side, attacker, int(pa.get("v1", 2)))
        elif k == "tr_be_885_frost_coil_strike" and _m._is_weakened(defender) and _m._once_turn(attacker, "tr_885_bonus", eng.turn):
            bonus += int(pa.get("v2", 3))
        elif k == "tr_be_1032_cavern_stalker" and attacker._tr_pre_stealth and other_b >= 1 and _m._once_turn(attacker, "tr_1032_stalk", eng.turn):
            bonus += int(pa.get("v1", 3))
        elif k == "tr_be_685_canopy_pack_frenzy" and other_b >= 1 and _m._once_turn(attacker, "tr_685_frenzy", eng.turn):
            bonus += min(int(pa.get("cap", 6)), other_b * int(pa.get("v1", 2)))
        elif k == "tr_be_789_spark_dive_predator" and _m._once_turn(attacker, "tr_789_dive", eng.turn):
            wk = _m._weakest(_m._living(eng, opp_side))
            if wk is defender:
                bonus += int(pa.get("v1", 3))
        elif k == "tr_be_992_stone_claw_rend" and (defender.taunt or defender.is_barrier or _m._has_dr(eng, opp_side, defender)) and _m._once_turn(attacker, "tr_992_rend", eng.turn):
            bonus += int(pa.get("v1", 4))
        elif k == "tr_be_1228_sun_fang_pursuit" and (eng.players[side].hp >= eng.players[opp_side].hp or all_b >= 3) and _m._once_turn(attacker, "tr_1228_purs", eng.turn):
            bonus += int(pa.get("v1", 3))
        elif k == "tr_be_1131_night_pack_siphon" and other_b >= 1 and _has_any_debuff(defender) and _m._once_turn(attacker, "tr_1131_siph", eng.turn):
            bonus += int(pa.get("v1", 4))
        elif k == "tr_be_1322_sky_wyvern_cleave" and all_b >= 3 and _m._once_turn(attacker, "tr_1322_bonus", eng.turn):
            bonus += int(pa.get("v1", 3))
        elif k == "tr_be_648_high_tide_momentum" and other_b >= 1 and _m._once_turn(attacker, "tr_648_mom", eng.turn):
            bonus += min(int(pa.get("cap", 6)), len(eng.players[side].hand))
        elif k == "tr_be_697_kelp_jaw_overwhelm" and attacker.deff > defender.deff and _m._once_turn(attacker, "tr_697_over", eng.turn):
            bonus += int(pa.get("v1", 5))
        elif k == "tr_be_1001_crag_stampede_gore" and (_m._is_wounded(defender) or defender.is_barrier) and _m._once_turn(attacker, "tr_1001_gore", eng.turn):
            bonus += int(pa.get("v1", 5))
        elif k == "tr_be_647_abyssal_tide_pack_rush" and _m._once_turn(attacker, "tr_647_rush", eng.turn):
            if other_b >= 1:
                bonus += min(int(pa.get("cap", 6)), other_b * int(pa.get("v1", 2)))
            if len(eng.players[side].hand) >= 4:
                _m._restore_def(eng, side, attacker, int(pa.get("v2", 4)))
        elif k == "tr_be_547_king_of_the_hunt" and _m._once_turn(attacker, "tr_547_hunt", eng.turn):
            if other_b >= 1:
                bonus += min(int(pa.get("cap", 9)), other_b * int(pa.get("v1", 3)))
        # === WARRIORS ATTACK BONUS ===
        elif k == "tr_wa_1336_wind_formation_shift" and (_is_flank(attacker.slot) or _m._opp_lane_empty(eng, opp_side, attacker.slot)) and _m._once_turn(attacker, "tr_1336_shf", eng.turn):
            bonus += int(pa.get("v1", 3))
        elif k == "tr_wa_875_frost_lance_formation" and (_is_center(attacker.slot) or len(_adj_warriors(eng, side, attacker.slot)) >= 2) and _m._once_turn(attacker, "tr_875_form", eng.turn):
            bonus += int(pa.get("v1", 3))
        elif k == "tr_wa_931_duelist_cold_edge" and _is_flank(attacker.slot) and _m._once_turn(attacker, "tr_931_flk", eng.turn):
            bonus += int(pa.get("v1", 3))
        elif k == "tr_wa_1225_sun_axe_duelist" and (eng.players[side].hp >= eng.players[opp_side].hp or defender.atk > attacker.atk) and _m._once_turn(attacker, "tr_1225_duel", eng.turn):
            bonus += int(pa.get("v1", 4))
        elif k == "tr_wa_733_canopy_volley_archer" and any(x != id(attacker) for x in getattr(eng.players[side], "_tr_war_attackers_turn", [])) and _m._once_turn(attacker, "tr_733_vol", eng.turn):
            bonus += int(pa.get("v1", 4))
        elif k == "tr_wa_989_iron_vanguard_lockdown" and defender.atk >= 12 and _m._once_turn(attacker, "tr_989_atk", eng.turn):
            bonus += int(pa.get("v1", 4))
            _m._strip_one_positive_buff(defender)
        elif k == "tr_wa_1297_twin_gale_followup" and any(x != id(attacker) for x in getattr(eng.players[side], "_tr_war_attackers_turn", [])) and _m._once_turn(attacker, "tr_1297_fup", eng.turn):
            bonus += int(pa.get("v1", 4))
            attacker._mon_temp_ev = max(getattr(attacker, "_mon_temp_ev", 0), int(pa.get("ev", 20)))
        elif k == "tr_wa_1373_sandshear_duelist" and (_m._is_wounded(defender) or defender.bleed_turns > 0) and _m._once_turn(attacker, "tr_1373_duel", eng.turn):
            bonus += int(pa.get("v1", 4))
        elif k == "tr_wa_633_high_tide_lance" and len(eng.players[side].hand) >= 4 and _m._once_turn(attacker, "tr_633_ht", eng.turn):
            bonus += int(pa.get("v1", 4))
        elif k == "tr_wa_979_trampled_formation" and _m._has_frozen_lane(eng, opp_side) and _m._once_turn(attacker, "tr_979_trm", eng.turn):
            bonus += int(pa.get("v1", 4))
        elif k == "tr_wa_565_blazing_vanguard_marshal" and any(x != id(attacker) for x in getattr(eng.players[side], "_tr_war_attackers_turn", [])) and _m._once_turn(attacker, "tr_565_mar", eng.turn):
            bonus += int(pa.get("v1", 4))
        elif k == "tr_wa_1356_wind_breakthrough" and (_m._opp_lane_empty(eng, opp_side, attacker.slot) or any(x != id(attacker) for x in getattr(eng.players[side], "_tr_war_attackers_turn", []))) and _m._once_turn(attacker, "tr_1356_brk", eng.turn):
            bonus += int(pa.get("v1", 5))
        # === INSECTS ATTACK BONUS ===
        elif k == "tr_in_520_brood_flame_sting" and len(_living_insects_incl_cocoon(eng, side)) >= 3 and _m._once_turn(attacker, "tr_520_sting", eng.turn):
            bonus += int(pa.get("v1", 2))
        elif k == "tr_in_783_hive_venom_finisher" and (defender.poison > 0 or defender.burn_turns > 0 or defender.bleed_turns > 0) and _m._once_turn(attacker, "tr_783_fin", eng.turn):
            bonus += int(pa.get("v1", 4))
        elif k == "tr_in_497_ember_locust_ambush" and attacker._tr_pre_stealth and _m._once_turn(attacker, "tr_497_amb", eng.turn):
            bonus += int(pa.get("v1", 4))
        elif k == "tr_in_586_tide_swarm_scythe" and _m._once_turn(attacker, "tr_586_scy", eng.turn):
            bonus += min(int(pa.get("cap", 5)), _grave_insects_count(eng, side))
            if len(_living_insects_incl_cocoon(eng, side)) >= 3:
                last_d = getattr(attacker, "_tr_586_last_draw_turn", -99)
                if eng.turn - last_d >= 2:
                    attacker._tr_586_last_draw_turn = eng.turn
                    eng._draw_card(side, check_deckout=False)
        elif k == "tr_in_1406_sand_scorpion_sting" and (defender.bleed_turns > 0 or defender.poison > 0) and _m._once_turn(attacker, "tr_1406_bon", eng.turn):
            bonus += int(pa.get("v1", 3))
        elif k == "tr_in_542_pyre_mandible_frenzy" and _m._once_turn(attacker, "tr_542_frz", eng.turn):
            other_i = len(_living_insects_incl_cocoon(eng, side, exclude=attacker))
            bonus += min(int(pa.get("cap", 6)), other_i * int(pa.get("v1", 2)))
        elif k == "tr_in_994_burrow_carapace_snare" and defender.rooted > 0 and _m._once_turn(attacker, "tr_994_snare", eng.turn):
            bonus += int(pa.get("v1", 4))
            _m._strip_one_positive_buff(defender)
        elif k == "tr_in_749_venom_hornet_exec" and (defender.poison > 0 or defender.rooted > 0) and _m._once_turn(attacker, "tr_749_bon", eng.turn):
            bonus += int(pa.get("v1", 5))
        elif k == "tr_in_968_glacier_widow_ambush" and attacker._tr_pre_stealth and _m._once_turn(attacker, "tr_968_amb", eng.turn):
            bonus += int(pa.get("v1", 5))
        elif k == "tr_in_1411_sanguine_swarm_sting" and (_m._is_wounded(defender) or defender.bleed_turns > 0) and _m._once_turn(attacker, "tr_1411_bon", eng.turn):
            bonus += int(pa.get("v1", 4))
        elif k == "tr_in_1351_cyclone_dragonfly_swarm" and _m._once_turn(attacker, "tr_1351_swm", eng.turn):
            other_i = len(_living_insects_incl_cocoon(eng, side, exclude=attacker))
            bonus += min(int(pa.get("cap", 6)), other_i * int(pa.get("v1", 2)))
        elif k == "tr_in_1449_dune_centipede_ravager" and _grave_insects_count(eng, side) >= 3 and _m._once_turn(attacker, "tr_1449_bon", eng.turn):
            bonus += int(pa.get("v1", 4))
        elif k == "tr_in_1465_cambrian_apex_devourer" and _m._once_turn(attacker, "tr_1465_bon", eng.turn):
            bonus += min(int(pa.get("cap", 8)), _grave_insects_count(eng, side) * int(pa.get("v1", 2)))
        # === UNDEAD ATTACK BONUS ===
        elif k == "tr_un_901_frost_grave_chill" and _grave_monsters_count(eng, opp_side) >= 2 and _m._once_turn(attacker, "tr_un_901_bon", eng.turn):
            bonus += int(pa.get("v2", 2))
        elif k == "tr_un_1114_phantom_soul_drain" and (_grave_undead_count(eng, side) >= 1 or attacker._tr_un_pre_debuffed) and _m._once_turn(attacker, "tr_un_1114_drn", eng.turn):
            eng._heal_commander_with_hooks(side, int(pa.get("hp", 3)))
            eng._damage_commander(opp_side, int(pa.get("face", 2)), source_side=side)
        elif k == "tr_un_1378_tomb_ambush_revenant" and attacker._tr_un_pre_wounded_bleed and _m._once_turn(attacker, "tr_un_1378_bon", eng.turn):
            bonus += int(pa.get("v1", 3))
        elif k == "tr_un_1076_cursed_shroud_drain" and attacker._tr_un_pre_debuffed and _m._once_turn(attacker, "tr_un_1076_bon", eng.turn):
            bonus += int(pa.get("v1", 3))
        elif k == "tr_un_1431_sand_banshee_wail" and attacker._tr_pre_stealth and _m._once_turn(attacker, "tr_un_1431_bon", eng.turn):
            bonus += int(pa.get("v1", 4))
        elif k == "tr_un_703_venom_banshee_elegy" and attacker._tr_un_pre_pois_root and _m._once_turn(attacker, "tr_un_703_bon", eng.turn):
            bonus += int(pa.get("v2", 4))
            eng._heal_commander_with_hooks(side, int(pa.get("hp", 4)))
        elif k == "tr_un_1016_tomb_iron_bulwark" and attacker.deff > defender.deff and _m._once_turn(attacker, "tr_un_1016_bon", eng.turn):
            bonus += int(pa.get("v1", 4))
        elif k == "tr_un_1292_wind_soul_plunder" and _grave_monsters_count(eng, opp_side) >= 3 and _m._once_turn(attacker, "tr_un_1292_plun", eng.turn):
            eng._damage_commander(opp_side, int(pa.get("face", 4)), source_side=side)
            eng._heal_commander_with_hooks(side, int(pa.get("hp", 3)))
        elif k == "tr_un_1121_bone_dragon_entomb" and _m._once_turn(attacker, "tr_un_1121_bon", eng.turn):
            bonus += min(int(pa.get("cap", 6)), _grave_undead_count(eng, side) * int(pa.get("v1", 2)))
        elif k == "tr_un_1346_headless_gale_rider" and (_m._opp_lane_empty(eng, opp_side, attacker.slot) or _grave_monsters_count(eng, opp_side) >= 4) and _m._once_turn(attacker, "tr_un_1346_bon", eng.turn):
            bonus += int(pa.get("v1", 4))
        elif k == "tr_un_1274_sky_bone_wyrm_haste" and _grave_monsters_count(eng, opp_side) >= 4 and _m._once_turn(attacker, "tr_un_1274_bon", eng.turn):
            bonus += int(pa.get("v1", 5))
        elif k == "tr_un_1066_ancient_vampire_sovereign" and attacker._tr_pre_stealth and _m._once_turn(attacker, "tr_un_1066_bon", eng.turn):
            bonus += int(pa.get("v1", 6))
            _m._strip_one_positive_buff(defender)
        # === MAGES ATTACK BONUS ===
        elif k == "tr_ma_571_constellation_hand_edge" and _m._once_turn(attacker, "tr_ma_571_bon", eng.turn):
            bonus += min(int(pa.get("cap", 4)), len(eng.players[side].hand))
        elif k == "tr_ma_1211_gem_prism_stealth" and attacker._tr_pre_stealth and _m._once_turn(attacker, "tr_ma_1211_bon", eng.turn):
            bonus += int(pa.get("v1", 3))
        elif k == "tr_ma_1094_dark_oracle_spell_tax" and attacker._tr_ma_pre_hand_ge4 and _m._once_turn(attacker, "tr_ma_1094_atk", eng.turn):
            bonus += int(pa.get("v1", 3))
        elif k == "tr_ma_1419_sand_alchemist_cleave" and attacker._tr_ma_pre_hand_ge4 and _m._once_turn(attacker, "tr_ma_1419_bon", eng.turn):
            bonus += int(pa.get("v1", 3))
        elif k == "tr_ma_509_pyre_grimoire_seal" and attacker._tr_ma_pre_burning and _m._once_turn(attacker, "tr_ma_509_atk", eng.turn):
            bonus += int(pa.get("v2", 4))
            eng._damage_commander(opp_side, int(pa.get("face", 3)), source_side=side)
        elif k == "tr_ma_706_chrono_vine_portal" and attacker._tr_un_pre_pois_root and _m._once_turn(attacker, "tr_ma_706_atk", eng.turn):
            bonus += int(pa.get("v2", 4))
            eng.players[opp_side].locked_mana_next = min(3, eng.players[opp_side].locked_mana_next + 1)
        elif k == "tr_ma_1039_stone_oracle_breaker" and attacker._tr_pre_stealth and _m._once_turn(attacker, "tr_ma_1039_bon", eng.turn):
            bonus += int(pa.get("v2", 7)) if (defender.is_barrier or defender.taunt) else int(pa.get("v1", 5))
        elif k == "tr_ma_1246_illuminated_hand_strike" and (attacker._tr_ma_pre_hand_ge4 or eng.players[side].spells_played_turn >= 1) and _m._once_turn(attacker, "tr_ma_1246_bon", eng.turn):
            bonus += int(pa.get("v1", 4))
        elif k == "tr_ma_910_frost_grimoire_shatter" and attacker._tr_ma_pre_wk_frz and _m._once_turn(attacker, "tr_ma_910_bon", eng.turn):
            bonus += int(pa.get("v1", 5))
            st = _m._strongest([e for e in _m._living(eng, opp_side) if e is not defender and not e.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, e)])
            if st is not None:
                eng._apply_status(opp_side, st, "weaken", int(pa.get("v2", 3)), source_side=side)
        elif k == "tr_ma_1048_conclave_earth_breaker" and (defender.is_barrier or defender.taunt or attacker._tr_ma_pre_root) and _m._once_turn(attacker, "tr_ma_1048_bon", eng.turn):
            bonus += int(pa.get("v1", 5))
        elif k == "tr_ma_1148_shadow_queen_espionage" and attacker._tr_pre_stealth and _m._once_turn(attacker, "tr_ma_1148_bon", eng.turn):
            bonus += int(pa.get("v1", 6))
    return bonus


def tr_on_attack_after(
    eng: Any, side: int, attacker: MonsterUnit, defender: MonsterUnit,
    dmg: int, dealt: int, def_pre_def: int,
    def_was_rooted: bool = False,
) -> None:
    if attacker is not None and defender is not None:
        _de.de_on_attack_after(eng, side, attacker, defender, dealt)
        _ce.ce_on_attack_after(eng, side, attacker, defender)
        _gi.gi_on_attack_after(eng, side, attacker, defender)
        _hy.hy_on_attack_after(eng, side, attacker, defender)
        _ab.ab_on_attack_after(eng, side, attacker, defender)
    if attacker is None or defender is None or eng.done:
        return
    opp_side = 1 - side
    other_b = len(_living_beasts(eng, side, exclude=attacker))
    all_b = len(_living_beasts(eng, side))
    def_was_wounded = (def_pre_def < defender.max_def)

    if not attacker.is_silenced():
        for pa in attacker.passives:
            k = str(pa.get("kind", ""))
            if not k.startswith("tr_"):
                continue
            if k == "tr_be_676_venom_pack_ambush" and defender.deff > 0 and other_b >= 1 and _m._once_turn(attacker, "tr_676_pois", eng.turn):
                _m._apply_poison(eng, opp_side, defender, int(pa.get("v2", 2)), side)
            elif k == "tr_be_885_frost_coil_strike" and defender.deff > 0 and all_b >= 2 and _m._once_turn(attacker, "tr_885_wk", eng.turn):
                if not defender.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, defender):
                    eng._apply_status(opp_side, defender, "weaken", int(pa.get("v1", 2)), source_side=side)
            elif k == "tr_be_850_thunder_tunnel_breach" and (def_was_rooted or defender.disarm_turns > 0 or defender.skill_locked_turns > 0) and _m._once_turn(attacker, "tr_850_breach", eng.turn):
                wk = _m._weakest([e for e in _m._living(eng, opp_side) if e is not defender])
                if wk is not None and not eng.done:
                    eng._damage_unit(opp_side, wk, int(pa.get("v1", 4)), source_side=side, killer_unit=attacker)
            elif k == "tr_be_1049_crushing_jaw_finisher" and defender.deff <= 0 and other_b >= 1 and _m._once_turn(attacker, "tr_1049_fin", eng.turn):
                used = getattr(attacker, "_mon_total_buff", 0)
                cap = int(pa.get("cap", 9))
                add = min(int(pa.get("v1", 3)), max(0, cap - used))
                if add > 0:
                    attacker.atk += add; attacker.perm_atk_buff += add; attacker._mon_total_buff = used + add
                eng._damage_commander(opp_side, int(pa.get("face", 4)), source_side=side)
            elif k == "tr_be_1131_night_pack_siphon":
                if dealt > 0:
                    siph = max(1, (dealt * int(pa.get("pct", 30))) // 100)
                    eng._heal_commander_with_hooks(side, siph)
                if defender.deff > 0 and other_b >= 1 and _has_any_debuff(defender) and _m._once_turn(attacker, "tr_1131_ah", eng.turn):
                    if not defender.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, defender):
                        eng._apply_status(opp_side, defender, "anti_heal", int(pa.get("dur", 2)), source_side=side)
            elif k == "tr_be_1212_sun_horn_stampede" and defender.blind_turns > 0 and _m._once_turn(attacker, "tr_1212_atk", eng.turn):
                if defender.deff > 0:
                    _m._strip_one_positive_buff(defender)
                wk_b = _m._weakest(_living_beasts(eng, side, exclude=attacker))
                if wk_b is not None:
                    _m._apply_temp_def(wk_b, int(pa.get("v1", 3)))
            elif k == "tr_be_1322_sky_wyvern_cleave":
                # 40% Cleave on original adjacent slots FIRST, then push primary target if surviving & 3+ Beasts
                cl_dmg = max(1, (dmg * int(pa.get("pct", 40))) // 100)
                for adj in list(_m._adj_units(eng, opp_side, defender.slot)):
                    if adj.deff > 0 and not eng.done:
                        eng._damage_unit(opp_side, adj, cl_dmg, source_side=side, killer_unit=attacker, is_aoe=True)
                if defender.deff > 0 and all_b >= 3 and _m._once_turn(attacker, "tr_1322_push", eng.turn):
                    _m._push_adj_left_first(eng, opp_side, defender)
            elif k == "tr_be_648_tidal_herd_trample" and defender.deff <= 0:
                ov = max(0, dmg - def_pre_def)
                if ov > 0:
                    eng._damage_commander(opp_side, ov, source_side=side)
            elif k == "tr_be_648_high_tide_momentum" and defender.deff <= 0 and _m._once_turn(attacker, "tr_648_mana", eng.turn):
                eng.players[side].mana = min(10, eng.players[side].mana + 1)
            elif k == "tr_be_697_kelp_jaw_overwhelm" and defender.deff > 0 and _m._once_turn(attacker, "tr_697_pois", eng.turn):
                _m._apply_poison(eng, opp_side, defender, int(pa.get("v2", 3)), side)
            elif k == "tr_be_1001_crag_stampede_gore" and defender.deff <= 0 and _m._once_turn(attacker, "tr_1001_kill", eng.turn):
                eng._damage_commander(opp_side, int(pa.get("face", 5)), source_side=side)
            elif k == "tr_be_547_apex_magma_predator" and defender.deff <= 0:
                ov = max(0, dmg - def_pre_def)
                if ov > 0:
                    eng._damage_commander(opp_side, ov, source_side=side)
            elif k == "tr_be_547_king_of_the_hunt":
                if defender.deff > 0 and _m._once_turn(attacker, "tr_547_burn", eng.turn):
                    _m._apply_burn(eng, opp_side, defender, 4, int(pa.get("dur", 2)), side)
                if defender.deff <= 0 and _m._once_turn(attacker, "tr_547_kill", eng.turn):
                    eng._damage_commander(opp_side, int(pa.get("face", 8)), source_side=side)
                    for b in _living_beasts(eng, side, exclude=attacker):
                        b.temp_atk_buff += int(pa.get("atk", 3))
            # === WARRIORS ON-ATTACK-AFTER ===
            elif k == "tr_wa_494_torch_kill_momentum" and defender.deff <= 0 and _m._once_turn(attacker, "tr_494_kill", eng.turn):
                st = _m._strongest(_m._living(eng, opp_side))
                if st is not None:
                    _m._apply_burn(eng, opp_side, st, int(pa.get("v1", 3)), int(pa.get("dur", 2)), side)
                eng._damage_commander(opp_side, int(pa.get("face", 3)), source_side=side)
            elif k == "tr_wa_875_frost_lance_formation" and defender.deff > 0 and (_is_center(attacker.slot) or len(_adj_warriors(eng, side, attacker.slot)) >= 2) and _m._once_turn(attacker, "tr_875_wk", eng.turn):
                if not defender.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, defender):
                    eng._apply_status(opp_side, defender, "weaken", int(pa.get("v2", 2)), source_side=side)
            elif k == "tr_wa_931_duelist_cold_edge" and defender.deff <= 0 and _m._once_turn(attacker, "tr_931_kill", eng.turn):
                attacker.stealth = True; attacker.stealth_turns = max(attacker.stealth_turns, 2)
            elif k == "tr_wa_1225_sun_axe_duelist" and defender.deff <= 0 and _m._once_turn(attacker, "tr_1225_kill", eng.turn):
                _m._restore_def(eng, side, attacker, int(pa.get("v2", 4)))
            elif k == "tr_wa_1434_sand_crippling_cut" and defender.deff > 0 and _m._once_turn(attacker, "tr_1434_cut", eng.turn):
                _m._apply_bleed(eng, opp_side, defender, int(pa.get("dur", 3)), side)
                if def_was_wounded and not defender.is_barrier and not defender.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, defender):
                    eng._apply_status(opp_side, defender, "blind", 1, source_side=side)
            elif k == "tr_wa_733_canopy_volley_archer" and defender.deff > 0 and _m._once_turn(attacker, "tr_733_pois", eng.turn):
                _m._apply_poison(eng, opp_side, defender, int(pa.get("v2", 3)), side)
            elif k == "tr_wa_1297_twin_gale_followup":
                cl_dmg = max(1, (dmg * int(pa.get("pct", 40))) // 100)
                for adj in list(_m._adj_units(eng, opp_side, defender.slot)):
                    if adj.deff > 0 and not eng.done:
                        eng._damage_unit(opp_side, adj, cl_dmg, source_side=side, killer_unit=attacker, is_aoe=True)
            elif k in ("tr_wa_1373_sandshear_duelist", "tr_wa_1356_gale_lancer_wedge", "tr_wa_867_lightning_valkyrie_sovereign") and defender.deff <= 0:
                ov = max(0, dmg - def_pre_def)
                if ov > 0:
                    eng._damage_commander(opp_side, ov, source_side=side)
            elif k == "tr_wa_633_high_tide_lance" and defender.deff <= 0 and _m._once_turn(attacker, "tr_633_draw", eng.turn):
                eng._draw_card(side, check_deckout=False)
            elif k == "tr_wa_710_briar_vanguard_pin" and (def_was_rooted or defender.poison > 0) and _m._once_turn(attacker, "tr_710_pin", eng.turn):
                if defender.deff > 0:
                    _m._strip_one_positive_buff(defender)
                w = [x for x in _living_warriors(eng, side) if _m._is_wounded(x)]
                if w:
                    _m._restore_def(eng, side, _m._weakest(w), int(pa.get("v2", 4)))
            elif k == "tr_wa_832_thunder_kill_cleave" and defender.deff <= 0 and _m._once_turn(attacker, "tr_832_kill", eng.turn):
                d_slot = defender.slot
                for adj in list(_m._adj_units(eng, opp_side, d_slot)):
                    if adj.deff > 0 and not eng.done:
                        eng._damage_unit(opp_side, adj, int(pa.get("v1", 5)), source_side=side, killer_unit=attacker, is_aoe=True)
                st = _m._strongest([e for e in _m._living(eng, opp_side) if not e.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, e)])
                if st is not None and not eng.done:
                    eng._apply_status(opp_side, st, "disarm", int(pa.get("dur", 1)), source_side=side)
            elif k == "tr_wa_979_trampled_formation" and _m._once_turn(attacker, "tr_979_lock", eng.turn):
                _m._lock_leftmost_empty_lane(eng, opp_side, int(pa.get("dur", 1)))
            elif k == "tr_wa_565_blazing_vanguard_marshal":
                if defender.deff > 0 and any(x != id(attacker) for x in getattr(eng.players[side], "_tr_war_attackers_turn", [])) and _m._once_turn(attacker, "tr_565_burn", eng.turn):
                    _m._apply_burn(eng, opp_side, defender, 4, int(pa.get("dur", 2)), side)
                if defender.deff <= 0 and _m._once_turn(attacker, "tr_565_kill", eng.turn):
                    for adj in _adj_warriors(eng, side, attacker.slot):
                        adj.temp_atk_buff += int(pa.get("atk", 3))
            # === INSECTS ON-ATTACK-AFTER ===
            elif k == "tr_in_520_brood_flame_sting" and defender.deff > 0 and len(_living_insects_incl_cocoon(eng, side)) >= 3 and _m._once_turn(attacker, "tr_520_burn", eng.turn):
                _m._apply_burn(eng, opp_side, defender, 3, int(pa.get("dur", 2)), side)
            elif k == "tr_in_497_ember_locust_ambush" and getattr(attacker, "_tr_pre_stealth", False):
                if defender.deff > 0 and _m._once_turn(attacker, "tr_497_burn", eng.turn):
                    _m._apply_burn(eng, opp_side, defender, 3, int(pa.get("dur", 2)), side)
                elif defender.deff <= 0 and _m._once_turn(attacker, "tr_497_kill", eng.turn):
                    _spawn_insect_token(eng, side, "Ember Locust", 0, 5, 8)
            elif k == "tr_in_1406_sand_scorpion_sting" and defender.deff > 0 and _m._once_turn(attacker, "tr_1406_bld", eng.turn):
                _m._apply_bleed(eng, opp_side, defender, int(pa.get("dur", 3)), side)
            elif k in ("tr_in_542_centipede_swarm_march", "tr_in_1449_dune_centipede_ravager"):
                cl_dmg = max(1, (dmg * int(pa.get("pct", 40))) // 100)
                for adj in list(_m._adj_units(eng, opp_side, defender.slot)):
                    if adj.deff > 0 and not eng.done:
                        eng._damage_unit(opp_side, adj, cl_dmg, source_side=side, killer_unit=attacker, is_aoe=True)
                if k == "tr_in_1449_dune_centipede_ravager" and defender.deff > 0 and _m._once_turn(attacker, "tr_1449_bld", eng.turn):
                    _m._apply_bleed(eng, opp_side, defender, int(pa.get("dur", 3)), side)
            elif k == "tr_in_749_venom_hornet_exec" and defender.deff <= 0 and _m._once_turn(attacker, "tr_749_kill", eng.turn):
                eng._damage_commander(opp_side, int(pa.get("face", 5)), source_side=side)
                _spawn_insect_token(eng, side, "Venom Wasp", 2, 6, 9)
            elif k == "tr_in_968_glacier_widow_ambush" and getattr(attacker, "_tr_pre_stealth", False):
                if defender.deff > 0 and _m._once_turn(attacker, "tr_968_frz", eng.turn):
                    if not defender.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, defender):
                        eng._apply_status(opp_side, defender, "freeze", int(pa.get("dur", 1)), source_side=side)
                elif defender.deff <= 0 and _m._once_turn(attacker, "tr_968_kill", eng.turn):
                    st = _m._strongest([e for e in _m._living(eng, opp_side) if not e.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, e)])
                    if st is not None:
                        eng._apply_status(opp_side, st, "weaken", int(pa.get("v2", 3)), source_side=side)
            elif k in ("tr_in_1411_dune_hornet_pierce", "tr_in_1465_cambrian_apex_devourer") and defender.deff <= 0:
                ov = max(0, dmg - def_pre_def)
                if ov > 0:
                    eng._damage_commander(opp_side, ov, source_side=side)
                if k == "tr_in_1465_cambrian_apex_devourer" and _m._once_turn(attacker, "tr_1465_kill", eng.turn):
                    _m._restore_def(eng, side, attacker, int(pa.get("v2", 6)))
                    eng._damage_commander(opp_side, int(pa.get("face", 6)), source_side=side)
            elif k == "tr_in_1411_sanguine_swarm_sting" and defender.deff > 0 and _m._once_turn(attacker, "tr_1411_bld", eng.turn):
                _m._apply_bleed(eng, opp_side, defender, int(pa.get("dur", 3)), side)
            elif k == "tr_in_1351_cyclone_dragonfly_swarm" and defender.deff <= 0 and _m._once_turn(attacker, "tr_1351_kill", eng.turn):
                eng._draw_card(side, check_deckout=False)
            # === UNDEAD ON-ATTACK-AFTER ===
            elif k == "tr_un_901_frost_grave_chill" and defender.deff > 0 and _m._once_turn(attacker, "tr_un_901_wk", eng.turn):
                if not defender.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, defender):
                    eng._apply_status(opp_side, defender, "weaken", int(pa.get("v1", 2)), source_side=side)
            elif k == "tr_un_1114_crypt_hunger_siphon" and defender.deff <= 0 and _m._once_turn(attacker, "tr_un_1114_kill", eng.turn):
                used = getattr(attacker, "_mon_total_buff", 0)
                cap = int(pa.get("cap", 6))
                add = min(int(pa.get("v1", 2)), max(0, cap - used))
                if add > 0:
                    attacker.atk += add; attacker.perm_atk_buff += add; attacker._mon_total_buff = used + add
                _m._restore_def(eng, side, attacker, int(pa.get("v2", 3)))
            elif k == "tr_un_1378_tomb_ambush_revenant" and defender.deff > 0 and getattr(attacker, "_tr_un_pre_wounded_bleed", False) and _m._once_turn(attacker, "tr_un_1378_bld", eng.turn):
                _m._apply_bleed(eng, opp_side, defender, int(pa.get("dur", 3)), side)
            elif k == "tr_un_1396_sand_wraith_bleed" and _m._once_turn(attacker, "tr_un_1396_bld", eng.turn):
                if defender.deff > 0:
                    _m._apply_bleed(eng, opp_side, defender, int(pa.get("dur", 3)), side)
                if _grave_undead_count(eng, side) >= 2:
                    eng._damage_commander(opp_side, int(pa.get("face", 2)), source_side=side)
            elif k == "tr_un_1076_cursed_shroud_drain" and _m._once_turn(attacker, "tr_un_1076_ah", eng.turn):
                if defender.deff > 0 and not defender.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, defender):
                    eng._apply_status(opp_side, defender, "anti_heal", int(pa.get("dur", 2)), source_side=side)
                if getattr(attacker, "_tr_un_pre_debuffed", False) and dealt > 0:
                    siph = max(1, (dealt * int(pa.get("pct", 30))) // 100)
                    eng._heal_commander_with_hooks(side, siph)
            elif k == "tr_un_1390_dune_tomb_mill" and _m._once_turn(attacker, "tr_un_1390_mill", eng.turn):
                _mill_opponent(eng, opp_side, 1)
                if defender.deff > 0 and getattr(attacker, "_tr_un_pre_wounded_bleed", False) and not defender.is_barrier and not defender.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, defender):
                    eng._apply_status(opp_side, defender, "blind", int(pa.get("dur", 1)), source_side=side)
            elif k == "tr_un_1420_headless_knight_cleave":
                cl_dmg = max(1, (dmg * int(pa.get("pct", 40))) // 100)
                for adj in list(_m._adj_units(eng, opp_side, defender.slot)):
                    if adj.deff > 0 and not eng.done:
                        eng._damage_unit(opp_side, adj, cl_dmg, source_side=side, killer_unit=attacker, is_aoe=True)
                if defender.deff <= 0 and _m._once_turn(attacker, "tr_un_1420_kill", eng.turn):
                    _m._apply_temp_def(attacker, int(pa.get("v1", 3)))
                    st = _m._strongest([e for e in _m._living(eng, opp_side) if not e.is_barrier])
                    if st is not None:
                        _m._apply_bleed(eng, opp_side, st, int(pa.get("dur", 3)), side)
            elif k == "tr_un_1431_sand_banshee_wail" and getattr(attacker, "_tr_pre_stealth", False) and (def_was_wounded or defender.deff <= 0) and _m._once_turn(attacker, "tr_un_1431_face", eng.turn):
                eng._damage_commander(opp_side, int(pa.get("face", 4)), source_side=side)
            elif k == "tr_un_703_venom_banshee_elegy" and defender.deff > 0 and _m._once_turn(attacker, "tr_un_703_pois", eng.turn):
                _m._apply_poison(eng, opp_side, defender, int(pa.get("v1", 3)), side)
            elif k == "tr_un_743_crypt_ghoul_siphon" and _m._once_turn(attacker, "tr_un_743_siph", eng.turn):
                pre_pw = def_was_wounded or (defender.poison > 0)
                if defender.deff > 0:
                    _m._apply_poison(eng, opp_side, defender, int(pa.get("v1", 3)), side)
                    if not defender.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, defender):
                        eng._apply_status(opp_side, defender, "anti_heal", int(pa.get("dur", 2)), source_side=side)
                if pre_pw and dealt > 0:
                    _m._restore_def(eng, side, attacker, max(1, (dealt * int(pa.get("pct", 50))) // 100))
            elif k in ("tr_un_830_spectral_volt_pierce", "tr_un_1346_headless_gale_rider", "tr_un_1066_ancient_vampire_sovereign") and defender.deff <= 0:
                ov = max(0, dmg - def_pre_def)
                if ov > 0:
                    eng._damage_commander(opp_side, ov, source_side=side)
                if k == "tr_un_830_spectral_volt_pierce" and _m._once_turn(attacker, "tr_un_830_kill", eng.turn):
                    eng.players[side].mana = min(10, eng.players[side].mana + 1)
                    st = _m._strongest([e for e in _m._living(eng, opp_side) if not e.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, e)])
                    if st is not None:
                        eng._apply_status(opp_side, st, "disarm", int(pa.get("dur", 1)), source_side=side)
            elif k == "tr_un_829_volt_vampire_siphon" and _m._once_turn(attacker, "tr_un_829_siph", eng.turn):
                if dealt > 0:
                    _m._restore_def(eng, side, attacker, max(1, (dealt * int(pa.get("pct", 50))) // 100))
                if getattr(attacker, "_tr_un_pre_debuffed", False):
                    eng.players[side].mana = min(10, eng.players[side].mana + 1)
            elif k == "tr_un_1121_ossuary_kill_harvest" and defender.deff <= 0 and _m._once_turn(attacker, "tr_un_1121_kill", eng.turn):
                eng._damage_commander(opp_side, int(pa.get("face", 5)), source_side=side)
                eng._heal_commander_with_hooks(side, int(pa.get("hp", 5)))
            elif k == "tr_un_1274_sky_bone_wyrm_haste" and _m._once_turn(attacker, "tr_un_1274_mill", eng.turn):
                _mill_opponent(eng, opp_side, 1)
            elif k == "tr_un_1274_gale_reaper_kill" and defender.deff <= 0 and _m._once_turn(attacker, "tr_un_1274_kill", eng.turn):
                attacker.stealth = True; attacker.stealth_turns = max(attacker.stealth_turns, 2)
                eng._damage_commander(opp_side, int(pa.get("face", 5)), source_side=side)
            elif k == "tr_un_1066_crimson_monolith_feast" and _m._once_turn(attacker, "tr_un_1066_feast", eng.turn):
                if dealt > 0:
                    _m._restore_def(eng, side, attacker, max(1, (dealt * int(pa.get("pct", 50))) // 100))
                if defender.deff <= 0:
                    used = getattr(attacker, "_mon_total_buff", 0)
                    cap = int(pa.get("cap", 6))
                    add = min(int(pa.get("v1", 3)), max(0, cap - used))
                    if add > 0:
                        attacker.atk += add; attacker.perm_atk_buff += add
                        attacker.max_def += add; attacker.deff += add; attacker.perm_def_buff += add
                        attacker._mon_total_buff = used + add
                    eng._heal_commander_with_hooks(side, int(pa.get("hp", 6)))
            # === MAGES ON-ATTACK-AFTER ===
            elif k == "tr_ma_571_constellation_hand_edge" and defender.deff <= 0 and _m._once_turn(attacker, "tr_ma_571_kill", eng.turn):
                eng._draw_card(side, check_deckout=False)
            elif k == "tr_ma_1211_gem_prism_stealth" and defender.deff > 0 and getattr(attacker, "_tr_pre_stealth", False) and _m._once_turn(attacker, "tr_ma_1211_bld", eng.turn):
                if not defender.is_barrier and not defender.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, defender):
                    eng._apply_status(opp_side, defender, "blind", int(pa.get("dur", 1)), source_side=side)
            elif k == "tr_ma_772_phylactery_spell_reclaim" and defender.deff <= 0 and "tr_ma_772_rec" not in getattr(attacker, "_mon_match", set()):
                if _reclaim_grave_spell(eng, side, max_tier=3, cheapest=True):
                    _m._once_match(attacker, "tr_ma_772_rec")
            elif k == "tr_ma_1094_dark_oracle_spell_tax" and defender.deff > 0 and getattr(attacker, "_tr_ma_pre_hand_ge4", False) and _m._once_turn(attacker, "tr_ma_1094_ah", eng.turn):
                if not defender.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, defender):
                    eng._apply_status(opp_side, defender, "anti_heal", int(pa.get("dur", 2)), source_side=side)
            elif k == "tr_ma_1419_sand_alchemist_cleave":
                cl_dmg = max(1, (dmg * int(pa.get("pct", 40))) // 100)
                for adj in list(_m._adj_units(eng, opp_side, defender.slot)):
                    if adj.deff > 0 and not eng.done:
                        eng._damage_unit(opp_side, adj, cl_dmg, source_side=side, killer_unit=attacker, is_aoe=True)
                if defender.deff > 0 and getattr(attacker, "_tr_ma_pre_hand_ge4", False) and _m._once_turn(attacker, "tr_ma_1419_bld", eng.turn):
                    _m._apply_bleed(eng, opp_side, defender, int(pa.get("dur", 3)), side)
            elif k == "tr_ma_731_toxic_quill_strike":
                if defender.deff > 0 and _m._once_turn(attacker, "tr_ma_731_pois", eng.turn):
                    _m._apply_poison(eng, opp_side, defender, int(pa.get("v1", 3)), side)
                if defender.deff <= 0 and getattr(attacker, "_tr_ma_pre_hand_ge4", False):
                    ov = max(0, dmg - def_pre_def)
                    if ov > 0:
                        eng._damage_commander(opp_side, ov, source_side=side)
            elif k == "tr_ma_1039_stone_oracle_breaker" and defender.deff > 0 and getattr(attacker, "_tr_pre_stealth", False) and _m._once_turn(attacker, "tr_ma_1039_str", eng.turn):
                _m._strip_one_positive_buff(defender)
            elif k == "tr_ma_630_tidal_lich_siphon" and _m._once_turn(attacker, "tr_ma_630_atk", eng.turn):
                if not _copy_enemy_spell(eng, side, opp_side, source="deck", max_tier=4, cheapest=False, disc=0):
                    eng.players[opp_side].locked_mana_next = min(3, eng.players[opp_side].locked_mana_next + 1)
                if defender.deff <= 0 and attacker.deff > 0:
                    attacker.stealth = True; attacker.stealth_turns = max(attacker.stealth_turns, 2)
            elif k in ("tr_ma_910_frost_grimoire_shatter", "tr_ma_661_tidal_archmage_sovereign") and defender.deff <= 0:
                ov = max(0, dmg - def_pre_def)
                if ov > 0:
                    eng._damage_commander(opp_side, ov, source_side=side)
            elif k == "tr_ma_1048_conclave_earth_breaker" and defender.deff > 0 and (defender.is_barrier or defender.taunt or getattr(attacker, "_tr_ma_pre_root", False)) and _m._once_turn(attacker, "tr_ma_1048_str", eng.turn):
                _m._strip_one_positive_buff(defender)
            elif k == "tr_ma_1148_shadow_queen_espionage" and defender.deff > 0 and getattr(attacker, "_tr_pre_stealth", False) and _m._once_turn(attacker, "tr_ma_1148_deb", eng.turn):
                _m._apply_vulnerable(eng, opp_side, defender, 1)
                if not defender.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, defender):
                    eng._apply_status(opp_side, defender, "anti_heal", int(pa.get("dur", 2)), source_side=side)

    # Temp Pierce from #832 P1
    if getattr(attacker, "_tr_temp_pierce", False) and defender.deff <= 0:
        ov = max(0, dmg - def_pre_def)
        if ov > 0:
            eng._damage_commander(opp_side, ov, source_side=side)

    # Record distinct Warrior attacker + adjacent #1416 P2 + ally Warrior combat kill observers (#1088, #1128)
    if attacker.tribe == TRIBE_WARRIORS:
        atk_list = getattr(eng.players[side], "_tr_war_attackers_turn", None)
        if atk_list is None:
            atk_list = []
            eng.players[side]._tr_war_attackers_turn = atk_list
        if id(attacker) not in atk_list:
            atk_list.append(id(attacker))
        for adj in _adj_warriors(eng, side, attacker.slot):
            if adj.is_silenced():
                continue
            for pa in adj.passives:
                if pa.get("kind") == "tr_wa_1416_phalanx_sand_hardening" and _m._once_turn(adj, "tr_1416_hard", eng.turn):
                    used = getattr(adj, "_mon_total_buff", 0)
                    cap = int(pa.get("cap", 6))
                    add = min(int(pa.get("v1", 2)), max(0, cap - used))
                    if add > 0:
                        adj.max_def += add; adj.deff += add; adj.perm_def_buff += add; adj._mon_total_buff = used + add
                    _m._restore_def(eng, side, adj, int(pa.get("v1", 2)))
        if defender.deff <= 0 and not eng.done:
            for au in list(_m._living(eng, side)):
                if au.deff <= 0 or au.is_silenced() or eng.done:
                    continue
                for pa in au.passives:
                    pk = str(pa.get("kind", ""))
                    if pk == "tr_wa_1088_war_drum_mark" and _m._once_turn(au, "tr_1088_drum", eng.turn):
                        eng._heal_commander_with_hooks(side, int(pa.get("hp", 3)))
                        if attacker.deff > 0:
                            _m._apply_temp_def(attacker, int(pa.get("v1", 2)))
                    elif pk == "tr_wa_1128_spoils_of_phalanx" and _m._once_turn(au, "tr_1128_spoil", eng.turn):
                        eng._draw_card(side, check_deckout=False)
                        eng._damage_commander(opp_side, int(pa.get("face", 4)), source_side=side)

    # Observer #1438 P2: Dune-Hunt Coordination (Other Beast attacks pre-Wounded enemy, 1/T)
    if attacker.tribe == TRIBE_BEASTS and def_was_wounded and not eng.done:
        for au in list(_m._living(eng, side)):
            if au is attacker or au.deff <= 0 or au.is_silenced() or eng.done:
                continue
            for pa in au.passives:
                if pa.get("kind") == "tr_be_1438_dune_hunt_coordination" and _m._once_turn(au, "tr_1438_coord", eng.turn):
                    if defender.deff > 0:
                        eng._damage_unit(opp_side, defender, int(pa.get("v1", 5)), source_side=side, killer_unit=au)
                    else:
                        eng._damage_commander(opp_side, int(pa.get("face", 4)), source_side=side)


def tr_get_combat_dmg_reduce(eng: Any, def_side: int, defender: MonsterUnit, attacker: Optional[MonsterUnit]) -> int:
    if defender is None:
        return 0
    red = _de.de_get_combat_dmg_reduce(defender) + _ce.ce_get_combat_dmg_reduce(defender) + _gi.gi_get_combat_dmg_reduce(defender) + _hy.hy_get_combat_dmg_reduce(eng, def_side, defender) + _ab.ab_get_combat_dmg_reduce(defender)
    if not defender.is_silenced():
        for pa in defender.passives:
            k = str(pa.get("kind", ""))
            if k == "tr_be_807_storm_flock_vigil" and len(_living_beasts(eng, def_side, exclude=defender)) >= 1:
                red += int(pa.get("dr", 2))
            elif k in ("tr_be_1458_dune_shark_carapace", "tr_be_966_permafrost_burrow_armor"):
                red += int(pa.get("dr", 3))
            elif k == "tr_wa_993_shield_wall_anchor" and len(_adj_warriors(eng, def_side, defender.slot)) >= 1:
                red += int(pa.get("dr", 2))
            elif k in ("tr_wa_1024_stone_phalanx_brace", "tr_wa_1416_dune_bulwark_discipline"):
                red += int(pa.get("dr", 2))
            elif k in ("tr_wa_1164_oathbreaker_citadel", "tr_wa_549_ember_parry_grandmaster"):
                red += int(pa.get("dr", 3))
            elif k in ("tr_in_1006_chitin_dust_canopy", "tr_in_656_misty_wing_shell"):
                red += int(pa.get("dr", 2))
            elif k in ("tr_in_852_voltaic_trilobite_shell", "tr_in_847_storm_hive_broodmother"):
                red += int(pa.get("dr", 3))
            elif k in ("tr_un_890_glacial_shroud_guard", "tr_un_1016_tomb_iron_bulwark"):
                red += int(pa.get("dr", 2))
            elif k == "tr_un_1140_cursed_plate_bastion":
                red += int(pa.get("dr", 3))
            elif k in ("tr_ma_691_astral_canopy_ward", "tr_ma_1020_granite_grimoire_might"):
                red += int(pa.get("dr", 2))
            elif k in ("tr_ma_515_solar_astral_bulwark", "tr_ma_664_chrono_tide_bastion"):
                red += int(pa.get("dr", 3))
    # #1015 P2: Adjacent Mage allies gain DR 2 (non-stacking)
    if defender.tribe == TRIBE_MAGES:
        for adj in _m._adj_units(eng, def_side, defender.slot):
            if not adj.is_silenced() and any(pa.get("kind") == "tr_ma_1015_runic_flank_aegis" for pa in adj.passives):
                red += 2
                break
    # #878 P1: Adjacent Undead allies gain DR 2 (non-stacking)
    if defender.tribe == TRIBE_UNDEAD:
        for adj in _m._adj_units(eng, def_side, defender.slot):
            if not adj.is_silenced() and any(pa.get("kind") == "tr_un_878_frost_armor_ward" for pa in adj.passives):
                red += 2
                break
    # #495 P1: Center Warrior adjacent Warriors gain DR 2 (non-stacking)
    if defender.tribe == TRIBE_WARRIORS:
        for adj in _m._adj_units(eng, def_side, defender.slot):
            if not adj.is_silenced() and _is_center(adj.slot) and any(pa.get("kind") == "tr_wa_495_spear_phalanx_guard" for pa in adj.passives):
                red += 2
                break
    # #894 P1: Adjacent Beast allies gain DR 2 (non-stacking)
    if defender.tribe == TRIBE_BEASTS:
        for adj in _m._adj_units(eng, def_side, defender.slot):
            if not adj.is_silenced() and any(pa.get("kind") == "tr_be_894_glacier_nest_sanctuary" for pa in adj.passives):
                red += 2
                break
    return red


def tr_get_aoe_dmg_reduce(eng: Any, def_side: int, defender: MonsterUnit) -> int:
    """AoE Damage Reduction for Beasts (#1311 adj -3, #732 other -4) & Insects (#1006 other -3, #1239 other -4)."""
    if defender is None:
        return 0
    red = _de.de_get_aoe_dmg_reduce(eng, def_side, defender) + _gi.gi_get_aoe_dmg_reduce(eng, def_side, defender)
    if defender.tribe == TRIBE_BEASTS:
        for adj in _m._adj_units(eng, def_side, defender.slot):
            if not adj.is_silenced() and any(pa.get("kind") == "tr_be_1311_wind_burrow_rampart" for pa in adj.passives):
                red += 3
                break
        for au in _m._living(eng, def_side):
            if au is not defender and not au.is_silenced() and any(pa.get("kind") == "tr_be_732_primeval_brood_mother" for pa in au.passives):
                red += 4
                break
    elif defender.tribe == TRIBE_INSECTS:
        for au in _m._living(eng, def_side):
            if au is not defender and not au.is_silenced() and any(pa.get("kind") == "tr_in_1006_chitin_dust_canopy" for pa in au.passives):
                red += 3
                break
        for au in _m._living(eng, def_side):
            if au is not defender and not au.is_silenced() and any(pa.get("kind") == "tr_in_1239_sanctum_brood_shell" for pa in au.passives):
                red += 4
                break
    return red


def tr_get_combat_dmg_cap(defender: MonsterUnit) -> int:
    if defender is None or defender.is_silenced():
        return 0
    for pa in defender.passives:
        if pa.get("kind") in ("tr_be_669_leviathan_pack_citadel", "tr_wa_1451_dune_valkyrie_aegis", "tr_in_1059_monolith_hive_split", "tr_un_750_ossified_root_citadel", "tr_ma_953_frozen_epoch_citadel", "tr_ma_1153_eternal_rift_citadel"):
            return int(pa.get("v1", 14))
    return 0


def tr_on_combat_defended(eng: Any, def_side: int, defender: MonsterUnit, atk_side: int, attacker: MonsterUnit, actual_dealt: int) -> None:
    if defender is None or defender.deff <= 0 or actual_dealt <= 0 or eng.done:
        return
    _de.de_on_combat_defended(eng, def_side, defender, atk_side, attacker, actual_dealt)
    _ce.ce_on_combat_defended(eng, def_side, defender, atk_side, attacker, actual_dealt)
    _gi.gi_on_combat_defended(eng, def_side, defender, atk_side, attacker, actual_dealt)
    _hy.hy_on_combat_defended(eng, def_side, defender, atk_side, attacker, actual_dealt)
    _ab.ab_on_combat_defended(eng, def_side, defender, atk_side, attacker, actual_dealt)
    if defender.is_silenced() or eng.done:
        return
    other_b = len(_living_beasts(eng, def_side, exclude=defender))
    for pa in defender.passives:
        k = str(pa.get("kind", ""))
        if not k.startswith("tr_"):
            continue
        if k == "tr_be_807_storm_flock_vigil" and attacker is not None and attacker.deff > 0 and _m._once_turn(defender, "tr_807_vigil", eng.turn):
            eng._damage_unit(atk_side, attacker, int(pa.get("v1", 3)), source_side=def_side, killer_unit=defender)
            if int(getattr(eng.players[def_side], "_tr_last_turn_manual_skills", 0)) > 0:
                st_b = _m._strongest(_living_beasts(eng, def_side, exclude=defender))
                if st_b is not None:
                    st_b.temp_atk_buff += int(pa.get("atk", 2))
        elif k == "tr_be_485_cinder_wing_roost" and other_b >= 1 and attacker is not None and attacker.deff > 0 and _m._once_turn(defender, "tr_485_roost", eng.turn):
            if attacker.burn_turns > 0:
                eng._damage_unit(atk_side, attacker, int(pa.get("v2", 4)), source_side=def_side, killer_unit=defender)
            else:
                _m._apply_burn(eng, atk_side, attacker, int(pa.get("v1", 3)), int(pa.get("dur", 2)), def_side)
        elif k == "tr_be_1311_wind_burrow_rampart" and _m._once_turn(defender, "tr_1311_ramp", eng.turn):
            if attacker is not None and attacker.deff > 0 and not attacker.status_immune and not _m.mon_has_adj_status_immune(eng, atk_side, attacker):
                eng._apply_status(atk_side, attacker, "root", int(pa.get("dur", 1)), source_side=def_side)
            used = getattr(defender, "_mon_total_buff", 0)
            cap = int(pa.get("cap", 6))
            add = min(int(pa.get("v1", 2)), max(0, cap - used))
            if add > 0:
                defender.max_def += add; defender.deff += add; defender.perm_def_buff += add; defender._mon_total_buff = used + add
        elif k == "tr_be_966_frost_den_retaliation" and other_b >= 1 and _m._once_turn(defender, "tr_966_ret", eng.turn):
            if attacker is not None and attacker.deff > 0 and not attacker.status_immune and not _m.mon_has_adj_status_immune(eng, atk_side, attacker):
                eng._apply_status(atk_side, attacker, "weaken", int(pa.get("v1", 3)), source_side=def_side)
            wk_b = _m._weakest(_living_beasts(eng, def_side, exclude=defender))
            if wk_b is not None:
                _m._apply_temp_def(wk_b, int(pa.get("v2", 4)))
        # === WARRIORS ON-COMBAT-DEFENDED ===
        elif k == "tr_wa_993_shield_wall_anchor" and _m._once_turn(defender, "tr_993_def", eng.turn):
            adj_w = _adj_warriors(eng, def_side, defender.slot)
            if adj_w:
                _m._apply_temp_def(_m._strongest(adj_w), int(pa.get("v1", 2)))
        elif k == "tr_wa_478_ironbreaker_retort" and _m._once_turn(defender, "tr_478_ret", eng.turn):
            used = getattr(defender, "_mon_total_buff", 0)
            cap = int(pa.get("cap", 6))
            add = min(int(pa.get("v1", 2)), max(0, cap - used))
            if add > 0:
                defender.atk += add; defender.perm_atk_buff += add; defender._mon_total_buff = used + add
        elif k == "tr_wa_1350_tailwind_counter_formation" and _m._once_turn(defender, "tr_1350_counter", eng.turn):
            if attacker is not None and attacker.deff > 0:
                _m._push_adj_left_first(eng, atk_side, attacker)
            wk_w = _m._weakest(_living_warriors(eng, def_side, exclude=defender))
            _m._apply_temp_def(wk_w if wk_w is not None else defender, int(pa.get("v1", 3)))
        elif k == "tr_wa_1164_dread_phalanx_tax" and _m._once_turn(defender, "tr_1164_tax", eng.turn):
            if attacker is not None and attacker.deff > 0:
                _m._apply_vulnerable(eng, atk_side, attacker, int(pa.get("dur", 1)))
            if len(_adj_warriors(eng, def_side, defender.slot)) >= 1:
                eng._heal_commander_with_hooks(def_side, int(pa.get("hp", 4)))
        elif k == "tr_wa_549_ember_parry_grandmaster" and attacker is not None and attacker.deff > 0 and _m._once_turn(defender, "tr_549_parry", eng.turn):
            refl = max(4, (actual_dealt * int(pa.get("pct", 35))) // 100)
            eng._damage_unit(atk_side, attacker, refl, source_side=def_side, killer_unit=defender)
            used = getattr(defender, "_mon_total_buff", 0)
            cap = int(pa.get("cap", 8))
            add = min(int(pa.get("v1", 2)), max(0, cap - used))
            if add > 0:
                defender.atk += add; defender.perm_atk_buff += add; defender._mon_total_buff = used + add
        # === INSECTS ON-COMBAT-DEFENDED ===
        elif k == "tr_in_540_magma_comb_guard" and _m._once_turn(defender, "tr_540_comb", eng.turn):
            if attacker is not None and attacker.deff > 0:
                _m._apply_burn(eng, atk_side, attacker, 3, int(pa.get("dur", 2)), def_side)
            if _grave_insects_count(eng, def_side) >= 2:
                _m._restore_def(eng, def_side, defender, int(pa.get("v1", 3)))
        elif k == "tr_in_852_static_brood_capacitor" and attacker is not None and attacker.deff > 0 and _m._once_turn(defender, "tr_852_cap", eng.turn):
            eng._damage_unit(atk_side, attacker, int(pa.get("v1", 4)), source_side=def_side, killer_unit=defender)
            if attacker.deff > 0 and not attacker.status_immune and not _m.mon_has_adj_status_immune(eng, atk_side, attacker):
                if len(_living_insects_incl_cocoon(eng, def_side)) >= 2 or _grave_insects_count(eng, def_side) >= 3:
                    eng._apply_status(atk_side, attacker, "skill_lock", int(pa.get("dur", 1)), source_side=def_side)
        elif k == "tr_in_1355_wind_spore_recursion" and _m._once_turn(defender, "tr_1355_rec", eng.turn):
            _spawn_insect_token(eng, def_side, "Gale Wasp", 8, 6, 9)
            if attacker is not None and attacker.deff > 0:
                _m._push_adj_left_first(eng, atk_side, attacker)
        # === UNDEAD ON-COMBAT-DEFENDED (actual_dealt > 0 guaranteed) ===
        elif k == "tr_un_535_cinder_steed_pyre" and attacker is not None and attacker.deff > 0 and _m._once_turn(defender, "tr_un_535_pyre", eng.turn):
            was_burning = attacker.burn_turns > 0
            _m._apply_burn(eng, atk_side, attacker, int(pa.get("v1", 3)), int(pa.get("dur", 2)), def_side)
            if was_burning:
                eng._damage_commander(atk_side, int(pa.get("face", 3)), source_side=def_side)
        elif k == "tr_un_890_glacial_shroud_guard" and attacker is not None and attacker.deff > 0 and _m._once_turn(defender, "tr_un_890_wk", eng.turn):
            if not attacker.status_immune and not _m.mon_has_adj_status_immune(eng, atk_side, attacker):
                eng._apply_status(atk_side, attacker, "weaken", int(pa.get("v1", 3)), source_side=def_side)
        elif k == "tr_un_1035_sepulcher_hoof_retort" and attacker is not None and attacker.deff > 0 and _m._once_turn(defender, "tr_un_1035_ret", eng.turn):
            eng._damage_unit(atk_side, attacker, int(pa.get("v1", 4)), source_side=def_side, killer_unit=defender)
            if attacker.deff > 0 and not attacker.status_immune and not _m.mon_has_adj_status_immune(eng, atk_side, attacker):
                eng._apply_status(atk_side, attacker, "root", int(pa.get("dur", 1)), source_side=def_side)
        elif k == "tr_un_1140_cursed_plate_bastion" and _m._once_turn(defender, "tr_un_1140_bast", eng.turn):
            if attacker is not None and attacker.deff > 0:
                _m._apply_vulnerable(eng, atk_side, attacker, int(pa.get("dur", 1)))
            eng._damage_commander(atk_side, int(pa.get("face", 3)), source_side=def_side)
        elif k == "tr_un_1329_spectral_queen_veil" and _m._once_turn(defender, "tr_un_1329_veil", eng.turn):
            _mill_opponent(eng, atk_side, 1)
            _m._restore_def(eng, def_side, defender, int(pa.get("v1", 5)))
        # === MAGES ON-COMBAT-DEFENDED (actual_dealt > 0) ===
        elif k == "tr_ma_708_alchemist_vial_snare" and attacker is not None and attacker.deff > 0 and _m._once_turn(defender, "tr_ma_708_def", eng.turn):
            if not attacker.status_immune and not _m.mon_has_adj_status_immune(eng, atk_side, attacker):
                eng._apply_status(atk_side, attacker, "root", int(pa.get("dur", 1)), source_side=def_side)
            _m._apply_poison(eng, atk_side, attacker, int(pa.get("v1", 2)), def_side)
        elif k == "tr_ma_1015_stone_druid_ward" and _m._once_turn(defender, "tr_ma_1015_def", eng.turn):
            if attacker is not None and attacker.deff > 0 and not attacker.status_immune and not _m.mon_has_adj_status_immune(eng, atk_side, attacker):
                eng._apply_status(atk_side, attacker, "root", int(pa.get("dur", 1)), source_side=def_side)
            used = getattr(defender, "_mon_total_buff", 0)
            cap = int(pa.get("cap", 6))
            add = min(int(pa.get("v1", 2)), max(0, cap - used))
            if add > 0:
                defender.max_def += add; defender.deff += add; defender.perm_def_buff += add; defender._mon_total_buff = used + add
        elif k == "tr_ma_1116_lich_ward_bulwark" and _m._once_turn(defender, "tr_ma_1116_def", eng.turn):
            eng._damage_commander(atk_side, int(pa.get("face", 3)), source_side=def_side)
            eng._heal_commander_with_hooks(def_side, int(pa.get("hp", 3)))
            if attacker is not None and attacker.deff > 0 and not attacker.status_immune and not _m.mon_has_adj_status_immune(eng, atk_side, attacker):
                eng._apply_status(atk_side, attacker, "weaken", int(pa.get("v1", 2)), source_side=def_side)
        elif k == "tr_ma_515_solar_astral_bulwark" and _m._once_turn(defender, "tr_ma_515_def", eng.turn):
            if attacker is not None and attacker.deff > 0:
                _m._apply_burn(eng, atk_side, attacker, int(pa.get("v1", 4)), int(pa.get("dur", 2)), def_side)
            eng._damage_commander(atk_side, int(pa.get("face", 3)), source_side=def_side)
        elif k == "tr_ma_664_portal_ebb_retort" and _m._once_turn(defender, "tr_ma_664_def", eng.turn):
            if attacker is not None and attacker.deff > 0 and not attacker.status_immune and not _m.mon_has_adj_status_immune(eng, atk_side, attacker):
                eng._apply_status(atk_side, attacker, "weaken", int(pa.get("v1", 3)), source_side=def_side)
            last_d = getattr(defender, "_tr_ma_664_last_draw_turn", -99)
            if eng.turn - last_d >= 2 and not eng.done:
                defender._tr_ma_664_last_draw_turn = eng.turn
                eng._draw_card(def_side, check_deckout=False)
        elif k == "tr_ma_1153_eternal_rift_citadel" and _m._once_turn(defender, "tr_ma_1153_def", eng.turn):
            if attacker is not None and attacker.deff > 0:
                _m._apply_vulnerable(eng, atk_side, attacker, 1)
                if not attacker.status_immune and not _m.mon_has_adj_status_immune(eng, atk_side, attacker):
                    eng._apply_status(atk_side, attacker, "anti_heal", int(pa.get("dur", 2)), source_side=def_side)
            _m._restore_def(eng, def_side, defender, int(pa.get("v2", 5)))


def tr_get_evasion_bonus(eng: Any, side: int, u: MonsterUnit) -> int:
    if u is None or u.deff <= 0:
        return 0
    bon = _de.de_get_evasion_bonus(u) + _ce.ce_get_evasion_bonus(u) + _gi.gi_get_evasion_bonus(u) + _hy.hy_get_evasion_bonus(u) + _ab.ab_get_evasion_bonus(u)
    if not u.is_silenced():
        for pa in u.passives:
            k = str(pa.get("kind", ""))
            if k in ("tr_wa_1336_gale_flank_skirmisher", "tr_wa_1434_dune_blade_flanking") and _is_flank(u.slot):
                bon += int(pa.get("ev", 20))
            elif k in ("tr_wa_834_spark_parry_stance", "tr_wa_1350_sky_shield_matriarch"):
                bon += int(pa.get("ev", 20))
            elif k in ("tr_in_656_misty_wing_shell", "tr_in_1351_cyclone_dragonfly_swarm", "tr_in_1355_sky_hive_citadel", "tr_un_1292_gale_phantom_evasion", "tr_un_1329_spectral_queen_veil", "tr_un_1274_sky_bone_wyrm_haste", "tr_ma_1308_gale_lich_shroud"):
                bon += int(pa.get("ev", 20))
    if u.tribe == TRIBE_WARRIORS:
        for adj in _m._adj_units(eng, side, u.slot):
            if not adj.is_silenced() and any(pa.get("kind") == "tr_wa_1290_zephyr_screen_ward" for pa in adj.passives):
                bon += 15
                break
    return bon


def tr_on_evade(eng: Any, def_side: int, evader: MonsterUnit, atk_side: int, attacker: Optional[MonsterUnit]) -> None:
    if eng.done or evader is None or evader.deff <= 0 or evader.is_silenced():
        return
    _de.de_on_evade(eng, def_side, evader, atk_side, attacker)
    _ce.ce_on_evade(eng, def_side, evader, atk_side, attacker)
    _gi.gi_on_evade(eng, def_side, evader, atk_side, attacker)
    _hy.hy_on_evade(eng, def_side, evader, atk_side, attacker)
    _ab.ab_on_evade(eng, def_side, evader, atk_side, attacker)
    for pa in evader.passives:
        k = str(pa.get("kind", ""))
        if k == "tr_wa_834_spark_parry_stance" and _m._once_turn(evader, "tr_834_ev", eng.turn):
            if attacker is not None and attacker.deff > 0:
                eng._damage_unit(atk_side, attacker, int(pa.get("v1", 5)), source_side=def_side, killer_unit=evader)
            st_w = _m._strongest(_living_warriors(eng, def_side, exclude=evader))
            (st_w if st_w is not None else evader).temp_atk_buff += int(pa.get("atk", 2))
        elif k == "tr_wa_1350_tailwind_counter_formation" and _m._once_turn(evader, "tr_1350_counter", eng.turn):
            if attacker is not None and attacker.deff > 0:
                _m._push_adj_left_first(eng, atk_side, attacker)
            wk_w = _m._weakest(_living_warriors(eng, def_side, exclude=evader))
            _m._apply_temp_def(wk_w if wk_w is not None else evader, int(pa.get("v1", 3)))
        elif k == "tr_in_1355_wind_spore_recursion" and _m._once_turn(evader, "tr_1355_rec", eng.turn):
            _spawn_insect_token(eng, def_side, "Gale Wasp", 8, 6, 9)
            if attacker is not None and attacker.deff > 0:
                _m._push_adj_left_first(eng, atk_side, attacker)
        elif k == "tr_un_1292_gale_phantom_evasion" and _m._once_turn(evader, "tr_un_1292_ev", eng.turn):
            if attacker is not None and attacker.deff > 0:
                eng._damage_unit(atk_side, attacker, int(pa.get("v1", 4)), source_side=def_side, killer_unit=evader)
                if attacker.deff > 0:
                    _m._push_adj_left_first(eng, atk_side, attacker)
        elif k == "tr_un_1329_spectral_queen_veil" and _m._once_turn(evader, "tr_un_1329_veil", eng.turn):
            _mill_opponent(eng, atk_side, 1)
            _m._restore_def(eng, def_side, evader, int(pa.get("v1", 5)))
        elif k == "tr_ma_1308_gale_lich_shroud" and _m._once_turn(evader, "tr_ma_1308_ev", eng.turn):
            if attacker is not None and attacker.deff > 0:
                eng._damage_unit(atk_side, attacker, int(pa.get("v1", 5)), source_side=def_side, killer_unit=evader)
                if attacker.deff > 0:
                    _m._push_adj_left_first(eng, atk_side, attacker)


def tr_on_hit_leader(eng: Any, side: int, attacker: Optional[MonsterUnit]) -> None:
    if eng.done or attacker is None or attacker.deff <= 0:
        return
    _hy.hy_on_hit_leader(eng, side, attacker)
    _ab.ab_on_hit_leader(eng, side, attacker)
    opp_side = 1 - side
    if attacker.tribe == TRIBE_WARRIORS:
        atk_list = getattr(eng.players[side], "_tr_war_attackers_turn", None)
        if atk_list is None:
            atk_list = []
            eng.players[side]._tr_war_attackers_turn = atk_list
        if id(attacker) not in atk_list:
            atk_list.append(id(attacker))
        for au in list(_m._living(eng, side)):
            if au.is_silenced() or eng.done:
                continue
            for pa in au.passives:
                if pa.get("kind") == "tr_wa_939_winter_charge_chill" and _m._once_turn(au, "tr_939_hl", eng.turn):
                    st = _m._strongest([e for e in _m._living(eng, opp_side) if not e.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, e)])
                    if st is not None:
                        eng._apply_status(opp_side, st, "weaken", int(pa.get("v1", 3)), source_side=side)
                    eng._heal_commander_with_hooks(side, int(pa.get("hp", 4)))
    if not attacker.is_silenced():
        for pa in attacker.passives:
            k = str(pa.get("kind", ""))
            if k == "tr_wa_1336_wind_formation_shift" and _m._once_turn(attacker, "tr_1336_hl", eng.turn):
                wk = _m._weakest(_m._living(eng, opp_side))
                if wk is not None and not eng.done:
                    eng._damage_unit(opp_side, wk, int(pa.get("v2", 2)), source_side=side, killer_unit=attacker)
            elif k == "tr_wa_1231_banner_breaker" and _m._once_turn(attacker, "tr_1231_hl", eng.turn):
                eng._damage_commander(opp_side, int(pa.get("v1", 4)), source_side=side)
                eng._draw_card(side, check_deckout=False)
                eng.players[side].mana = min(10, eng.players[side].mana + 1)
            elif k == "tr_wa_1356_wind_breakthrough" and _m._once_turn(attacker, "tr_1356_hl", eng.turn):
                cap = int(pa.get("cap", 6))
                inc = int(pa.get("atk", 2))
                for w in _living_warriors(eng, side, exclude=attacker):
                    used = getattr(w, "_tr_1356_buffed", 0)
                    add = min(inc, max(0, cap - used))
                    if add > 0:
                        w.atk += add; w.perm_atk_buff += add; w._tr_1356_buffed = used + add
            elif k == "tr_un_1292_wind_soul_plunder" and _grave_monsters_count(eng, opp_side) >= 3 and _m._once_turn(attacker, "tr_un_1292_plun", eng.turn):
                eng._damage_commander(opp_side, int(pa.get("face", 4)), source_side=side)
                eng._heal_commander_with_hooks(side, int(pa.get("hp", 3)))


# =====================================================================
# 5. ON UNIT DEATH OBSERVERS (#487 P2, #1138 P1)
# =====================================================================
def tr_on_unit_death(eng: Any, owner_side: int, u: MonsterUnit, killer_side: int, killer_unit: Optional[MonsterUnit] = None) -> None:
    if eng.done or u is None:
        return
    _de.de_on_unit_death(eng, owner_side, u, killer_side, killer_unit)
    _ce.ce_on_unit_death(eng, owner_side, u, killer_side, killer_unit)
    _gi.gi_on_unit_death(eng, owner_side, u, killer_side, killer_unit)
    _ab.ab_on_unit_death(eng, owner_side, u, killer_side, killer_unit)
    opp_side = 1 - owner_side
    eng.players[0]._tr_un_board_death_turn = eng.turn
    eng.players[1]._tr_un_board_death_turn = eng.turn
    was_burning = (u.burn_turns > 0 or u.burn > 0 or getattr(u, "_mon_was_burning_death", False))
    for au in list(_m._living(eng, opp_side)):
        if au.deff <= 0 or au.is_silenced() or eng.done:
            continue
        for pa in au.passives:
            k = str(pa.get("kind", ""))
            if k == "tr_be_487_blood_heat_frenzy" and was_burning and _m._once_turn(au, "tr_487_frenzy", eng.turn):
                w = [b for b in _living_beasts(eng, opp_side) if _m._is_wounded(b)]
                if w:
                    _m._restore_def(eng, opp_side, _m._weakest(w), int(pa.get("v1", 4)))
                eng._damage_commander(owner_side, int(pa.get("face", 3)), source_side=opp_side)
            elif k == "tr_be_1138_carrion_pack_devourer" and len(_living_beasts(eng, opp_side, exclude=au)) >= 1 and _m._once_turn(au, "tr_1138_dev", eng.turn):
                used = getattr(au, "_mon_total_buff", 0)
                cap = int(pa.get("cap", 9))
                add = min(int(pa.get("v1", 3)), max(0, cap - used))
                if add > 0:
                    au.atk += add; au.perm_atk_buff += add
                    au.max_def += add; au.deff += add; au.perm_def_buff += add
                    au._mon_total_buff = used + add
                eng._heal_commander_with_hooks(opp_side, int(pa.get("hp", 4)))
    # Direct killer hooks (#733 P2, #867 P2) — non-DoT only (killer_unit is not None)
    if killer_unit is not None and killer_unit.deff > 0 and killer_unit.owner == opp_side and not killer_unit.is_silenced() and not eng.done:
        for pa in killer_unit.passives:
            pk = str(pa.get("kind", ""))
            if pk == "tr_wa_733_elven_kill_quiver" and _m._once_turn(killer_unit, "tr_733_quiv", eng.turn):
                eng._draw_card(opp_side, check_deckout=False)
                used = getattr(killer_unit, "_mon_total_buff", 0)
                cap = int(pa.get("cap", 6))
                add = min(int(pa.get("v1", 2)), max(0, cap - used))
                if add > 0:
                    killer_unit.atk += add; killer_unit.perm_atk_buff += add; killer_unit._mon_total_buff = used + add
            elif pk == "tr_wa_867_chain_kill_commander" and _m._once_turn(killer_unit, "tr_867_ck", eng.turn):
                killer_unit.stealth = True; killer_unit.stealth_turns = max(killer_unit.stealth_turns, 2)
                eng.players[opp_side].mana = min(10, eng.players[opp_side].mana + 1)
                eng._damage_commander(owner_side, int(pa.get("face", 6)), source_side=opp_side)
    _sync_993_taunt(eng, owner_side)

    # === INSECTS LAST BREATH (SELF SPLIT / PING, NON-TOKEN ONLY) ===
    if not u.is_silenced() and not u.is_token and not eng.done:
        for pa in u.passives:
            k = str(pa.get("kind", ""))
            if k == "tr_in_520_cinder_web_split":
                _spawn_insect_token(eng, owner_side, "Ember Spiderling", 0, 5, 8, preferred_slot=u.slot, only_preferred=True)
            elif k == "tr_in_783_hive_venom_finisher":
                st = _m._strongest(_m._living(eng, opp_side))
                if st is not None and not eng.done:
                    eng._damage_unit(opp_side, st, int(pa.get("v2", 3)), source_side=owner_side, killer_unit=u)
            elif k == "tr_in_892_frost_wasp_colony":
                _spawn_insect_token(eng, owner_side, "Frost Wasp", 4, 5, 8, preferred_slot=u.slot, only_preferred=True)
            elif k == "tr_in_1000_trapdoor_web_split":
                _spawn_insect_token(eng, owner_side, "Earth Weaverling", 5, 5, 10, preferred_slot=u.slot, only_preferred=True)
                st = _m._strongest([e for e in _m._living(eng, opp_side) if not e.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, e)])
                if st is not None:
                    eng._apply_status(opp_side, st, "root", int(pa.get("dur", 1)), source_side=owner_side)
            elif k == "tr_in_540_queens_last_swarm":
                _spawn_insect_token(eng, owner_side, "Ember Hornet", 0, 6, 10, preferred_slot=u.slot, only_preferred=True)
            elif k == "tr_in_1162_necro_ant_split":
                _spawn_insect_token(eng, owner_side, "Dread Ant", 6, 6, 10, preferred_slot=u.slot, only_preferred=True)
                st = _m._strongest([e for e in _m._living(eng, opp_side) if not e.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, e)])
                if st is not None:
                    _m._apply_vulnerable(eng, opp_side, st, int(pa.get("dur", 1)))
            elif k == "tr_in_1059_monolith_hive_split":
                _spawn_insect_token(eng, owner_side, "Granite Beetle", 5, 7, 14, preferred_slot=u.slot, only_preferred=True)
                _spawn_insect_token(eng, owner_side, "Granite Beetle", 5, 7, 14)

    # === INSECTS ALLY DEATH OBSERVERS (owner_side active/non-cocooned Insects, 1/T) ===
    if u.tribe == TRIBE_INSECTS and not eng.done:
        for au in list(_m._living(eng, owner_side)):
            if au is u or au.deff <= 0 or au.is_silenced() or eng.done:
                continue
            for pa in au.passives:
                pk = str(pa.get("kind", ""))
                if pk == "tr_in_975_carapace_hive_recycler" and _m._once_turn(au, "tr_975_rec", eng.turn):
                    act_i = _active_insects(eng, owner_side)
                    if act_i:
                        _m._apply_temp_def(_m._weakest(act_i), int(pa.get("v1", 3)))
                    eng._heal_commander_with_hooks(owner_side, int(pa.get("hp", 3)))
                    if _grave_insects_count(eng, owner_side) >= 3 and act_i:
                        _m._strongest(act_i).temp_atk_buff += int(pa.get("atk", 2))
                elif pk == "tr_in_1105_crypt_mantis_molt" and _m._once_turn(au, "tr_1105_molt", eng.turn):
                    used = getattr(au, "_mon_total_buff", 0)
                    cap = int(pa.get("cap", 6))
                    add = min(int(pa.get("v1", 2)), max(0, cap - used))
                    if add > 0:
                        au.max_def += add; au.deff += add; au.perm_def_buff += add; au._mon_total_buff = used + add
                elif pk == "tr_in_656_tidal_molting_draw" and _m._once_turn(au, "tr_656_draw", eng.turn):
                    _m._restore_def(eng, owner_side, au, int(pa.get("v1", 3)))
                    if len(eng.players[owner_side].hand) < 5:
                        last_d = getattr(au, "_tr_656_last_draw_turn", -99)
                        if eng.turn - last_d >= 2:
                            au._tr_656_last_draw_turn = eng.turn
                            eng._draw_card(owner_side, check_deckout=False)
                elif pk == "tr_in_847_storm_hive_broodmother" and _m._once_turn(au, "tr_847_brood", eng.turn):
                    st = _m._strongest(_m._living(eng, opp_side))
                    if st is not None and not eng.done:
                        eng._damage_unit(opp_side, st, int(pa.get("v1", 4)), source_side=owner_side, killer_unit=au)
                    _m._restore_def(eng, owner_side, au, int(pa.get("v1", 4)))
                elif pk == "tr_in_1239_immortal_swarm_rebirth" and _m._once_turn(au, "tr_1239_reb", eng.turn):
                    _m._restore_def(eng, owner_side, au, int(pa.get("v1", 5)))
                    st_i = _m._strongest(_active_insects(eng, owner_side))
                    if st_i is not None:
                        used = getattr(st_i, "_tr_1239_buffed", 0)
                        cap = int(pa.get("cap", 6))
                        add = min(int(pa.get("v2", 2)), max(0, cap - used))
                        if add > 0:
                            st_i.atk += add; st_i.perm_atk_buff += add
                            st_i.max_def += add; st_i.deff += add; st_i.perm_def_buff += add
                            st_i._tr_1239_buffed = used + add
                elif pk == "tr_in_764_endless_cycle_hive" and _m._once_turn(au, "tr_764_cyc", eng.turn):
                    eng._heal_commander_with_hooks(owner_side, int(pa.get("hp", 5)))
                    eng._damage_commander(opp_side, int(pa.get("face", 4)), source_side=owner_side)
                    st = _m._strongest(_m._living(eng, opp_side))
                    if st is not None and not eng.done:
                        _m._apply_poison(eng, opp_side, st, int(pa.get("v1", 3)), owner_side)

    # === #1406 P2: Dune-Swarm Scavenger (Enemy with Bleed or Poison dies, 1/T) ===
    if (u.bleed_turns > 0 or u.poison > 0) and not eng.done:
        for au in list(_m._living(eng, opp_side)):
            if au.deff <= 0 or au.is_silenced() or eng.done:
                continue
            for pa in au.passives:
                if pa.get("kind") == "tr_in_1406_dune_swarm_scavenger" and _m._once_turn(au, "tr_1406_scav", eng.turn):
                    _m._restore_def(eng, opp_side, au, int(pa.get("v1", 4)))
                    used = getattr(au, "_mon_total_buff", 0)
                    cap = int(pa.get("cap", 6))
                    add = min(int(pa.get("atk", 2)), max(0, cap - used))
                    if add > 0:
                        au.atk += add; au.perm_atk_buff += add; au._mon_total_buff = used + add

    # === UNDEAD TRUE SELF-REBIRTH (#1199, #1035) ===
    did_rebirth = False
    if not u.is_token and u.card_id in (1199, 1035):
        p_own = eng.players[owner_side]
        rb_set = getattr(p_own, "_tr_un_rebirth_used_ids", None)
        if rb_set is None:
            rb_set = set()
            p_own._tr_un_rebirth_used_ids = rb_set
        if u.card_id not in rb_set:
            # First actual death ALWAYS consumes the single Rebirth opportunity (even if Silenced or unmet)
            rb_set.add(u.card_id)
            if not u.is_silenced() and 0 <= u.slot < BOARD_SLOTS and p_own.board[u.slot] is None and p_own.lane_locked_turns[u.slot] <= 0:
                c_orig = eng.db.get(u.card_id)
                if c_orig is not None:
                    if u.card_id == 1199 and any(pa.get("kind") == "tr_un_1199_penitent_phantom_rebirth" for pa in u.passives):
                        rev_def = max(1, (c_orig.deff * 50) // 100)
                        rev = MonsterUnit(
                            card_id=c_orig.id, name=c_orig.name, owner=owner_side, slot=u.slot,
                            element=c_orig.element, tribe=c_orig.tribe, playstyle=c_orig.playstyle, role=c_orig.role,
                            tier=c_orig.tier, mana=c_orig.mana, atk=c_orig.atk, deff=rev_def,
                            is_token=False, passives=list(c_orig.passives), actives=list(c_orig.actives), summoned_turn=eng.turn,
                        )
                        p_own.board[u.slot] = rev
                        if c_orig.id in p_own.graveyard:
                            p_own.graveyard.remove(c_orig.id)
                        aff = [x for x in _living_undead(eng, owner_side) if _has_any_debuff(x)]
                        if aff:
                            _m._cleanse_one_with_hooks(eng, owner_side, _m._strongest(aff))
                        eng._heal_commander_with_hooks(owner_side, 4)
                        did_rebirth = True
                    elif u.card_id == 1035 and _grave_undead_count(eng, owner_side, exclude_cid=1035) >= 2:
                        rev_def = max(1, (c_orig.deff * 50) // 100)
                        rev = MonsterUnit(
                            card_id=c_orig.id, name=c_orig.name, owner=owner_side, slot=u.slot,
                            element=c_orig.element, tribe=c_orig.tribe, playstyle=c_orig.playstyle, role=c_orig.role,
                            tier=c_orig.tier, mana=c_orig.mana, atk=c_orig.atk, deff=rev_def,
                            is_token=False, passives=list(c_orig.passives), actives=list(c_orig.actives), summoned_turn=eng.turn,
                        )
                        rev.taunt = True
                        p_own.board[u.slot] = rev
                        if c_orig.id in p_own.graveyard:
                            p_own.graveyard.remove(c_orig.id)
                        _m._lock_leftmost_empty_lane(eng, opp_side, 1)
                        did_rebirth = True

    # === UNDEAD LAST BREATH (skipped if turned into Rebirth) ===
    if not did_rebirth and not u.is_silenced() and not u.is_token and not eng.done:
        for pa in u.passives:
            k = str(pa.get("kind", ""))
            if k == "tr_un_601_drowned_tomb_mill":
                if _grave_monsters_count(eng, opp_side) >= 2:
                    eng.players[opp_side].locked_mana_next = min(3, eng.players[opp_side].locked_mana_next + 1)
                else:
                    _mill_opponent(eng, opp_side, 1)
            elif k == "tr_un_901_frozen_last_breath":
                st = _m._strongest(_m._living(eng, opp_side))
                if st is not None and not eng.done:
                    if not st.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, st):
                        eng._apply_status(opp_side, st, "weaken", int(pa.get("v1", 3)), source_side=owner_side)
                    eng._damage_unit(opp_side, st, int(pa.get("v2", 3)), source_side=owner_side, killer_unit=u)
            elif k == "tr_un_890_glacial_shroud_guard":
                st = _m._strongest([e for e in _m._living(eng, opp_side) if not e.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, e)])
                if st is not None:
                    eng._apply_status(opp_side, st, "freeze", 1, source_side=owner_side)
            elif k == "tr_un_1119_twin_curse_breath":
                st = _m._strongest([e for e in _m._living(eng, opp_side) if not e.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, e)])
                if st is not None:
                    _m._apply_vulnerable(eng, opp_side, st, 1)
                    eng._apply_status(opp_side, st, "anti_heal", int(pa.get("dur", 2)), source_side=owner_side)
            elif k == "tr_un_611_drowned_steed_vengeance":
                _mill_opponent(eng, opp_side, int(pa.get("mill", 2)))
            elif k == "tr_un_737_grave_root_armor":
                for eu in _m._sort_strongest([e for e in _m._living(eng, opp_side) if not e.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, e)])[:2]:
                    eng._apply_status(opp_side, eu, "root", 1, source_side=owner_side)
                st = _m._strongest([e for e in _m._living(eng, opp_side) if not e.is_barrier and not e.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, e)])
                if st is not None:
                    _m._apply_contagion(eng, opp_side, st, int(pa.get("dur", 3)), owner_side)
            elif k == "tr_un_940_shattered_bone_chill":
                for eu in list(_m._living(eng, opp_side)):
                    if eu.deff > 0 and not eng.done:
                        eng._damage_unit(opp_side, eu, int(pa.get("v1", 4)), source_side=owner_side, killer_unit=u, is_aoe=True)
                st = _m._strongest([e for e in _m._living(eng, opp_side) if not e.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, e)])
                if st is not None:
                    eng._apply_status(opp_side, st, "weaken", int(pa.get("v2", 2)), source_side=owner_side)
            elif k == "tr_un_1016_inherited_grave_plate":
                tgt = _m._strongest(_living_undead(eng, owner_side, exclude=u))
                if tgt is not None:
                    used = getattr(tgt, "_tr_un_1016_buffed", 0)
                    cap = int(pa.get("cap", 8))
                    add = min(int(pa.get("v1", 4)), max(0, cap - used))
                    if add > 0:
                        tgt.max_def += add; tgt.deff += add; tgt.perm_def_buff += add; tgt._tr_un_1016_buffed = used + add
                    tgt.taunt = True; tgt._mon_temp_taunt = True
            elif k == "tr_un_878_glacial_plate_breath":
                for eu in _m._sort_strongest([e for e in _m._living(eng, opp_side) if not e.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, e)])[:2]:
                    eng._apply_status(opp_side, eu, "weaken", int(pa.get("v1", 3)), source_side=owner_side)
                for ally in _living_undead(eng, owner_side, exclude=u):
                    _m._apply_temp_def(ally, int(pa.get("v2", 4)))
            elif k == "tr_un_750_overgrown_ossuary_breath":
                for eu in _m._sort_strongest([e for e in _m._living(eng, opp_side) if not e.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, e)])[:2]:
                    eng._apply_status(opp_side, eu, "root", int(pa.get("dur", 1)), source_side=owner_side)
                st = _m._strongest([e for e in _m._living(eng, opp_side) if not e.is_barrier])
                if st is not None:
                    _m._apply_poison(eng, opp_side, st, int(pa.get("v1", 4)), owner_side)
                _recover_grave_undead(eng, owner_side, exclude_cid=750, max_tier=3, disc=int(pa.get("disc", 1)))

    # === UNDEAD ANY-BOARD-DEATH OBSERVER (#1119 P1 on both sides, excluding self) ===
    for s_chk in (0, 1):
        for au in list(_m._living(eng, s_chk)):
            if au is u or au.deff <= 0 or au.is_silenced() or eng.done:
                continue
            for pa in au.passives:
                if pa.get("kind") == "tr_un_1119_dark_reaper_vigil" and _m._once_turn(au, "tr_un_1119_vig", eng.turn):
                    used = getattr(au, "_mon_total_buff", 0)
                    cap = int(pa.get("cap", 6))
                    add = min(int(pa.get("v1", 2)), max(0, cap - used))
                    if add > 0:
                        au.max_def += add; au.deff += add; au.perm_def_buff += add; au._mon_total_buff = used + add
                    eng._heal_commander_with_hooks(s_chk, int(pa.get("hp", 2)))

    # === UNDEAD ALLY DEATH OBSERVERS (owner_side living Undead, 1/T) ===
    if u.tribe == TRIBE_UNDEAD and not eng.done:
        for au in list(_m._living(eng, owner_side)):
            if au is u or au.deff <= 0 or au.is_silenced() or eng.done:
                continue
            for pa in au.passives:
                pk = str(pa.get("kind", ""))
                if pk == "tr_un_846_soul_spark_recall" and "tr_un_846_rec" not in getattr(au, "_mon_match", set()):
                    if _recover_grave_undead(eng, owner_side, exclude_cid=846, max_tier=2, disc=int(pa.get("disc", 1))):
                        _m._once_match(au, "tr_un_846_rec")
                        _record_once_match(eng, owner_side, au, "tr_un_846_rec")
                elif pk == "tr_un_611_drowned_steed_vengeance" and _m._once_turn(au, "tr_un_611_veng", eng.turn):
                    _m._restore_def(eng, owner_side, au, int(pa.get("v1", 5)))
                    last_d = getattr(au, "_tr_un_611_last_draw_turn", -99)
                    if eng.turn - last_d >= 2:
                        au._tr_un_611_last_draw_turn = eng.turn
                        eng._draw_card(owner_side, check_deckout=False)
                elif pk == "tr_un_815_voltaic_armor_legacy" and _m._once_turn(au, "tr_un_815_leg", eng.turn):
                    st_u = _m._strongest(_living_undead(eng, owner_side))
                    if st_u is not None:
                        st_u.temp_atk_buff += int(pa.get("atk", 3))
                    st = _m._strongest(_m._living(eng, opp_side))
                    if st is not None and not eng.done:
                        eng._damage_unit(opp_side, st, int(pa.get("v1", 4)), source_side=owner_side, killer_unit=au)
                elif pk == "tr_un_940_bone_frost_retribution" and _m._once_turn(au, "tr_un_940_ret", eng.turn):
                    st = _m._strongest([e for e in _m._living(eng, opp_side) if not e.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, e)])
                    if st is not None:
                        eng._apply_status(opp_side, st, "weaken", int(pa.get("v1", 3)), source_side=owner_side)
                    _m._lock_leftmost_empty_lane(eng, opp_side, 1)
                elif pk == "tr_un_556_ashen_queen_dirge" and _m._once_turn(au, "tr_un_556_dth", eng.turn):
                    st = _m._strongest(_m._living(eng, opp_side))
                    if st is not None and not eng.done:
                        eng._damage_unit(opp_side, st, int(pa.get("v2", 4)), source_side=owner_side, killer_unit=au)
                    eng._heal_commander_with_hooks(owner_side, int(pa.get("hp", 3)))
                elif pk == "tr_un_1140_headless_death_toll" and _m._once_turn(au, "tr_un_1140_toll", eng.turn):
                    _m._restore_def(eng, owner_side, au, int(pa.get("v1", 4)))
                    st = _m._strongest([e for e in _m._living(eng, opp_side) if not e.is_barrier and not e.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, e)])
                    if st is not None:
                        _m._apply_contagion(eng, opp_side, st, int(pa.get("dur", 3)), owner_side)
                elif pk == "tr_un_537_cinder_death_harvest" and _m._once_turn(au, "tr_un_537_dth", eng.turn):
                    st = _m._strongest(_m._living(eng, opp_side))
                    if st is not None and not eng.done:
                        eng._damage_unit(opp_side, st, int(pa.get("v1", 5)), source_side=owner_side, killer_unit=au)
                    eng._damage_commander(opp_side, int(pa.get("face", 3)), source_side=owner_side)
                    eng._heal_commander_with_hooks(owner_side, int(pa.get("hp", 3)))

    # === UNDEAD ENEMY BOARD DEATH OBSERVERS (#743 P2, #1464 P2) ===
    if not eng.done:
        for au in list(_m._living(eng, opp_side)):
            if au.deff <= 0 or au.is_silenced() or eng.done:
                continue
            for pa in au.passives:
                pk = str(pa.get("kind", ""))
                if pk == "tr_un_743_venom_grave_feast" and (u.poison > 0 or u.anti_heal_turns > 0) and _m._once_turn(au, "tr_un_743_fst", eng.turn):
                    used = getattr(au, "_mon_total_buff", 0)
                    cap = int(pa.get("cap", 6))
                    add = min(int(pa.get("v1", 2)), max(0, cap - used))
                    if add > 0:
                        au.atk += add; au.perm_atk_buff += add
                        au.max_def += add; au.deff += add; au.perm_def_buff += add
                        au._mon_total_buff = used + add
                    eng._heal_commander_with_hooks(opp_side, int(pa.get("hp", 4)))
                elif pk == "tr_un_1464_soul_eclipse_harvest" and _m._once_turn(au, "tr_un_1464_harv", eng.turn):
                    cap = int(pa.get("cap", 6))
                    inc = int(pa.get("v1", 2))
                    for ally in _living_undead(eng, opp_side):
                        used = getattr(ally, "_tr_un_1464_buffed", 0)
                        add = min(inc, max(0, cap - used))
                        if add > 0:
                            ally.atk += add; ally.perm_atk_buff += add
                            ally.max_def += add; ally.deff += add; ally.perm_def_buff += add
                            ally._tr_un_1464_buffed = used + add
                    eng._damage_commander(owner_side, int(pa.get("face", 4)), source_side=opp_side)
                elif pk == "tr_ma_1223_radiant_lich_seal" and _m._once_turn(au, "tr_ma_1223_dth", eng.turn):
                    eng._heal_commander_with_hooks(opp_side, int(pa.get("hp", 4)))
                    au.temp_atk_buff += int(pa.get("atk", 3))


# =====================================================================
# 6. ACTIVE SKILLS (`tr_*`)
# =====================================================================
def tr_can_use_active(eng: Any, side: int, u: MonsterUnit, op: Dict[str, Any]) -> bool:
    k = str(op.get("kind", ""))
    if k in (
        "tr_in_909_rime_silk_cocoon", "tr_in_1105_obsidian_husk_cocoon", "tr_in_656_dew_silk_cocoon",
        "tr_in_852_thunder_carapace_cocoon", "tr_in_1312_sky_beetle_cocoon", "tr_in_1351_gale_wing_cocoon",
        "tr_in_1239_golden_queen_cocoon", "tr_in_1465_fossil_husk_cocoon",
    ):
        return k not in getattr(u, "_mon_match", set())
    if k == "tr_un_583_abyssal_necromancy":
        return k not in getattr(u, "_mon_match", set()) and _can_resurrect_undead(eng, side, exclude_cid=-1, max_tier=2)
    if k == "tr_un_815_spark_resurrection_rite":
        return k not in getattr(u, "_mon_match", set()) and _can_resurrect_undead(eng, side, exclude_cid=815, max_tier=2)
    if k == "tr_un_1268_radiant_soul_recall":
        return k not in getattr(u, "_mon_match", set()) and _can_resurrect_undead(eng, side, exclude_cid=1268, max_tier=3)
    if k == "tr_un_537_ashen_grand_resurrection":
        return k not in getattr(u, "_mon_match", set()) and _can_resurrect_undead(eng, side, exclude_cid=537, max_tier=4)
    if k == "tr_ma_1235_sanctum_spell_reclaim":
        return k not in getattr(u, "_mon_match", set()) and _can_reclaim_grave_spell(eng, side, max_tier=3)
    if k == "tr_ma_1063_lithic_spell_reclaim":
        return k not in getattr(u, "_mon_match", set()) and _can_reclaim_grave_spell(eng, side, max_tier=4)
    if k == "tr_ma_1330_celestial_spell_reclaim":
        return k not in getattr(u, "_mon_match", set()) and _can_reclaim_grave_spell(eng, side, max_tier=5)
    return True


def tr_execute_active(eng: Any, side: int, u: MonsterUnit, op: Dict[str, Any], target_slot: int = -1) -> None:
    if eng.done or u is None or u.deff <= 0:
        return
    if _de.de_execute_active(eng, side, u, op, target_slot):
        return
    if _ce.ce_execute_active(eng, side, u, op, target_slot):
        return
    if _gi.gi_execute_active(eng, side, u, op, target_slot):
        return
    if _hy.hy_execute_active(eng, side, u, op, target_slot):
        return
    if _ab.ab_execute_active(eng, side, u, op, target_slot):
        return
    k = str(op.get("kind", ""))
    opp_side = 1 - side

    def pick_enemy() -> Optional[MonsterUnit]:
        return eng._pick_ability_enemy(side, target_slot)

    if k == "tr_be_574_tidal_pack_guard":
        u.taunt = True; u._mon_temp_taunt = True
        _m._apply_temp_def(u, int(op.get("v1", 3)))
        adj_b = _adj_beasts(eng, side, u.slot)
        if adj_b:
            _m._apply_temp_def(_m._strongest(adj_b), int(op.get("v1", 3)))

    elif k == "tr_be_1032_crag_fang_swoop":
        t = pick_enemy()
        if t is not None and not eng.done:
            my_opp = eng.players[side].board[t.slot] if 0 <= t.slot < BOARD_SLOTS else None
            cond = t.is_barrier or (my_opp is not None and my_opp is not u and my_opp.deff > 0 and my_opp.tribe == TRIBE_BEASTS)
            d = int(op.get("v2", 6)) if cond else int(op.get("v1", 4))
            eng._damage_unit(opp_side, t, d, source_side=side, killer_unit=u)

    elif k == "tr_be_1294_gale_prowl_shift":
        if u.rooted <= 0:
            st_e = _m._strongest(_m._living(eng, opp_side))
            if st_e is not None and _m._is_empty_lane(eng, side, st_e.slot):
                _m._relocate_unit_to(eng, side, u, st_e.slot)
        _m._apply_temp_def(u, int(op.get("v1", 3)))
        u._mon_temp_ev = max(getattr(u, "_mon_temp_ev", 0), int(op.get("ev", 20)))
        if _adj_beasts(eng, side, u.slot):
            _m._apply_temp_def(u, int(op.get("v2", 2)))

    elif k == "tr_be_1332_echo_screech_scatter":
        opp_u = _m._opp_unit(eng, opp_side, u.slot)
        tgt = opp_u if opp_u is not None else _m._strongest(_m._living(eng, opp_side))
        if tgt is not None and not eng.done:
            eng._damage_unit(opp_side, tgt, int(op.get("v1", 3)), source_side=side, killer_unit=u)
            if tgt.deff > 0:
                if not _m._push_adj_left_first(eng, opp_side, tgt):
                    if not tgt.is_barrier and not tgt.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, tgt):
                        eng._apply_status(opp_side, tgt, "blind", int(op.get("dur", 1)), source_side=side)
        if len(_living_beasts(eng, side)) >= 2:
            wk_b = _m._weakest(_living_beasts(eng, side, exclude=u))
            if wk_b is not None:
                _m._apply_temp_def(wk_b, int(op.get("v2", 2)))

    elif k == "tr_be_492_scorch_spit_snare":
        opp_u = _m._opp_unit(eng, opp_side, u.slot)
        tgt = opp_u if opp_u is not None else _m._strongest(_m._living(eng, opp_side))
        if tgt is not None and not eng.done:
            eng._damage_unit(opp_side, tgt, int(op.get("v1", 3)), source_side=side, killer_unit=u)
            if tgt.deff > 0:
                _m._apply_burn(eng, opp_side, tgt, int(op.get("v2", 2)), int(op.get("dur", 2)), side)
                if len(_living_beasts(eng, side)) >= 2:
                    _m._strip_one_positive_buff(tgt)

    elif k == "tr_be_492_ember_fang_lock":
        t = pick_enemy()
        if t is not None and not eng.done:
            was_b = (t.burn_turns > 0)
            eng._damage_unit(opp_side, t, int(op.get("v1", 6)), source_side=side, killer_unit=u)
            if t.deff > 0 and not t.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, t):
                eng._apply_status(opp_side, t, "anti_heal", int(op.get("dur", 2)), source_side=side)
            if was_b and len(_living_beasts(eng, side, exclude=u)) >= 1 and not eng.done:
                eng._damage_commander(opp_side, int(op.get("face", 3)), source_side=side)

    elif k == "tr_be_685_thorn_wing_dive":
        t = pick_enemy()
        if t is not None and not eng.done:
            eng._damage_unit(opp_side, t, int(op.get("v1", 5)), source_side=side, killer_unit=u)
            if t.deff > 0 and not t.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, t):
                eng._apply_status(opp_side, t, "root", int(op.get("dur", 1)), source_side=side)
        if _adj_beasts(eng, side, u.slot):
            _m._restore_def(eng, side, u, int(op.get("v2", 4)))

    elif k == "tr_be_779_volt_coil_disarm":
        t = pick_enemy()
        if t is not None and not eng.done:
            eng._damage_unit(opp_side, t, int(op.get("v1", 5)), source_side=side, killer_unit=u)
            if t.deff > 0 and not t.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, t):
                eng._apply_status(opp_side, t, "disarm", int(op.get("dur", 1)), source_side=side)
        st_b = _m._strongest(_living_beasts(eng, side, exclude=u))
        if st_b is not None:
            st_b.temp_atk_buff += int(op.get("atk", 2))

    elif k == "tr_be_896_frost_howl_rally":
        st_b = _m._strongest(_living_beasts(eng, side, exclude=u))
        if st_b is not None:
            st_b.temp_atk_buff += int(op.get("atk", 3))
            _m._apply_temp_def(st_b, int(op.get("v1", 3)))
        st_e = _m._strongest([e for e in _m._living(eng, opp_side) if not e.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, e)])
        if st_e is not None:
            eng._apply_status(opp_side, st_e, "weaken", int(op.get("v2", 2)), source_side=side)

    elif k == "tr_be_992_quake_pounce":
        opp_u = _m._opp_unit(eng, opp_side, u.slot)
        tgt = opp_u if opp_u is not None else _m._strongest(_m._living(eng, opp_side))
        if tgt is not None and not eng.done:
            eng._damage_unit(opp_side, tgt, int(op.get("v1", 6)), source_side=side, killer_unit=u)
        _m._apply_temp_def(u, int(op.get("v2", 4)))

    elif k == "tr_be_1228_radiant_swoop":
        t = pick_enemy()
        if t is not None and not eng.done:
            eng._damage_unit(opp_side, t, int(op.get("v1", 5)), source_side=side, killer_unit=u)
            if t.deff > 0 and not t.is_barrier and not t.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, t):
                eng._apply_status(opp_side, t, "blind", int(op.get("dur", 1)), source_side=side)
        if len(_living_beasts(eng, side)) >= 2:
            st_b = _m._strongest(_living_beasts(eng, side, exclude=u))
            if st_b is not None:
                st_b.temp_atk_buff += int(op.get("atk", 2))

    elif k == "tr_be_487_scalding_tide_surge":
        for eu in _m._sort_strongest(_m._living(eng, opp_side))[:2]:
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, int(op.get("v1", 5)), source_side=side, killer_unit=u, is_aoe=True)
                if eu.deff > 0:
                    _m._apply_burn(eng, opp_side, eu, 3, int(op.get("dur", 2)), side)
        st_b = _m._strongest(_living_beasts(eng, side, exclude=u))
        if st_b is not None:
            _m._apply_temp_def(st_b, int(op.get("v2", 3)))

    elif k == "tr_be_850_arc_burrow_eruption":
        opp_u = _m._opp_unit(eng, opp_side, u.slot)
        tgt = opp_u if opp_u is not None else _m._strongest(_m._living(eng, opp_side))
        if tgt is not None and not eng.done:
            t_slot = tgt.slot
            eng._damage_unit(opp_side, tgt, int(op.get("v1", 6)), source_side=side, killer_unit=u)
            if tgt.deff > 0 and not tgt.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, tgt):
                eng._apply_status(opp_side, tgt, "root", int(op.get("dur", 1)), source_side=side)
            if len(_living_beasts(eng, side)) >= 3 and not eng.done:
                for adj in list(_m._adj_units(eng, opp_side, t_slot)):
                    if adj.deff > 0 and not eng.done:
                        eng._damage_unit(opp_side, adj, int(op.get("v2", 4)), source_side=side, killer_unit=u, is_aoe=True)

    elif k == "tr_be_894_frost_gale_shelter":
        w = [b for b in _living_beasts(eng, side) if _m._is_wounded(b)]
        tgt_b = _m._strongest(w) if w else u
        _m._restore_def(eng, side, tgt_b, int(op.get("v1", 5)))
        tgt_b.status_immune_turns = max(tgt_b.status_immune_turns, 1)
        if len(_living_beasts(eng, side)) >= 2:
            st_e = _m._strongest([e for e in _m._living(eng, opp_side) if not e.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, e)])
            if st_e is not None:
                eng._apply_status(opp_side, st_e, "disarm", int(op.get("dur", 1)), source_side=side)

    elif k == "tr_be_1049_stone_shark_bite":
        t = pick_enemy()
        if t is not None and not eng.done:
            d = int(op.get("v2", 12)) if (_m._is_wounded(t) and len(_living_beasts(eng, side, exclude=u)) >= 1) else int(op.get("v1", 9))
            eng._damage_unit(opp_side, t, d, source_side=side, killer_unit=u)
            if t.deff > 0:
                _m._strip_one_positive_buff(t)

    elif k == "tr_be_1122_abyssal_coil_bulwark":
        u.taunt = True; u._mon_temp_taunt = True
        u._mon_temp_dr = max(getattr(u, "_mon_temp_dr", 0), int(op.get("dr", 3)))
        opp_u = _m._opp_unit(eng, opp_side, u.slot)
        tgt = opp_u if opp_u is not None else _m._strongest(_m._living(eng, opp_side))
        if tgt is not None:
            _m._apply_vulnerable(eng, opp_side, tgt, int(op.get("dur", 1)))

    elif k == "tr_be_1122_venom_blood_pack_rite":
        t = pick_enemy()
        if t is not None and not eng.done:
            eng._damage_unit(opp_side, t, int(op.get("v1", 5)), source_side=side, killer_unit=u)
            if t.deff > 0:
                _m._apply_poison(eng, opp_side, t, int(op.get("v2", 3)), side)
        if len(_living_beasts(eng, side)) >= 2 and not eng.done:
            eng._heal_commander_with_hooks(side, int(op.get("hp", 5)))
            _m._restore_def(eng, side, u, int(op.get("hp", 5)))

    elif k == "tr_be_491_molten_den_shield":
        u.taunt = True; u._mon_temp_taunt = True
        _m._restore_def(eng, side, u, int(op.get("v1", 6)))
        for adj in _adj_beasts(eng, side, u.slot):
            _m._apply_temp_def(adj, int(op.get("v2", 4)))

    elif k == "tr_be_491_cinder_tunnel_eruption":
        d = int(op.get("v2", 7)) if len(_living_beasts(eng, side)) >= 3 else int(op.get("v1", 5))
        for eu in list(_m._living(eng, opp_side)):
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, d, source_side=side, killer_unit=u, is_aoe=True)
        for eu in _m._sort_strongest(_m._living(eng, opp_side))[:2]:
            _m._apply_burn(eng, opp_side, eu, 3, int(op.get("dur", 2)), side)

    elif k == "tr_be_822_thunder_hoof_jammer":
        surv = []
        for eu in _m._sort_strongest(_m._living(eng, opp_side))[:2]:
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, int(op.get("v1", 7)), source_side=side, killer_unit=u, is_aoe=True)
                if eu.deff > 0:
                    surv.append(eu)
        valid_s = [e for e in surv if not e.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, e)]
        sk_s = [e for e in valid_s if _m._has_active_skill(e)]
        if sk_s:
            eng._apply_status(opp_side, _m._strongest(sk_s), "skill_lock", int(op.get("dur", 1)), source_side=side)
        elif valid_s:
            eng._apply_status(opp_side, _m._strongest(valid_s), "disarm", int(op.get("dur", 1)), source_side=side)
        if len(_living_beasts(eng, side)) >= 2:
            st_b = _m._strongest(_living_beasts(eng, side, exclude=u))
            if st_b is not None:
                st_b.temp_atk_buff += int(op.get("atk", 3))

    elif k == "tr_be_1436_sand_talon_aid":
        w = [b for b in _living_beasts(eng, side) if _m._is_wounded(b)]
        tgt_b = _m._weakest(w) if w else u
        _m._restore_def(eng, side, tgt_b, int(op.get("v1", 6)))
        tgt_b.temp_atk_buff += int(op.get("atk", 3))
        st_w = _m._strongest([e for e in _m._living(eng, opp_side) if _m._is_wounded(e) and not e.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, e)])
        if st_w is not None:
            eng._apply_status(opp_side, st_w, "root", int(op.get("dur", 1)), source_side=side)

    elif k == "tr_be_1458_sand_fin_intercept":
        u.taunt = True; u._mon_temp_taunt = True
        st_e = _m._strongest([e for e in _m._living(eng, opp_side) if not e.is_barrier and not e.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, e)])
        if st_e is not None:
            eng._apply_status(opp_side, st_e, "blind", int(op.get("dur", 1)), source_side=side)

    elif k == "tr_be_1458_quicksand_jaw_crunch":
        t = pick_enemy()
        if t is not None and not eng.done:
            d = int(op.get("v2", 11)) if (_m._is_wounded(t) and len(_living_beasts(eng, side, exclude=u)) >= 1) else int(op.get("v1", 8))
            eng._damage_unit(opp_side, t, d, source_side=side, killer_unit=u)
            if t.deff > 0:
                _m._apply_bleed(eng, opp_side, t, int(op.get("dur", 3)), side)

    elif k == "tr_be_647_tidal_burrow_undertow":
        t = pick_enemy()
        if t is not None and not eng.done:
            eng._damage_unit(opp_side, t, int(op.get("v1", 8)), source_side=side, killer_unit=u)
            bounced = False
            if t.deff > 0 and len(_living_beasts(eng, side)) >= 3 and t.tier <= 4 and t.rooted <= 0:
                bounced = _m._bounce_enemy(eng, side, opp_side, t)
            if not bounced and not eng.done:
                eng._damage_commander(opp_side, int(op.get("face", 5)), source_side=side)
                eng._draw_card(side, check_deckout=False)

    elif k == "tr_be_669_deep_current_safeguard":
        _m._restore_def(eng, side, u, int(op.get("v1", 8)))
        for b in _living_beasts(eng, side, exclude=u):
            _m._apply_temp_def(b, int(op.get("v2", 4)))

    elif k == "tr_be_866_volt_wing_rally":
        u.temp_atk_buff += int(op.get("atk", 3))
        st_b = _m._strongest(_living_beasts(eng, side, exclude=u))
        if st_b is not None:
            st_b.temp_atk_buff += int(op.get("atk", 3))
        opp_u = _m._opp_unit(eng, opp_side, u.slot)
        tgt = opp_u if opp_u is not None else _m._strongest(_m._living(eng, opp_side))
        if tgt is not None and not eng.done:
            eng._damage_unit(opp_side, tgt, int(op.get("v1", 5)), source_side=side, killer_unit=u)

    elif k == "tr_be_866_tempest_brood_overdrive":
        other_b = len(_living_beasts(eng, side, exclude=u))
        d = int(op.get("v1", 8)) + min(int(op.get("cap", 6)), other_b * int(op.get("v2", 2)))
        for eu in list(_m._living(eng, opp_side)):
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, d, source_side=side, killer_unit=u, is_aoe=True)
        st_e = _m._strongest([e for e in _m._living(eng, opp_side) if not e.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, e)])
        if st_e is not None and not eng.done:
            eng._apply_status(opp_side, st_e, "disarm", int(op.get("dur", 1)), source_side=side)

    elif k == "tr_be_966_glacial_tunnel_seal":
        u.taunt = True; u._mon_temp_taunt = True
        _m._lock_leftmost_empty_lane(eng, opp_side, int(op.get("dur", 1)))

    elif k == "tr_be_966_subzero_pack_lock":
        surv = []
        for eu in _m._sort_strongest(_m._living(eng, opp_side))[:2]:
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, int(op.get("v1", 6)), source_side=side, killer_unit=u, is_aoe=True)
                if eu.deff > 0:
                    surv.append(eu)
        valid_s = [e for e in surv if not e.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, e)]
        if valid_s and not eng.done:
            st = _m._strongest(valid_s)
            if len(_living_beasts(eng, side)) >= 2:
                eng._apply_status(opp_side, st, "freeze", int(op.get("dur", 1)), source_side=side)
            else:
                eng._apply_status(opp_side, st, "weaken", int(op.get("v2", 3)), source_side=side)

    elif k == "tr_be_1138_shadow_burrow_rend":
        t = pick_enemy()
        if t is not None and not eng.done:
            eng._damage_unit(opp_side, t, int(op.get("v1", 9)), source_side=side, killer_unit=u)
            if t.deff > 0:
                _m._apply_vulnerable(eng, opp_side, t, 1)
                if not t.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, t):
                    eng._apply_status(opp_side, t, "anti_heal", int(op.get("dur", 2)), source_side=side)
            elif not eng.done:
                eng._damage_commander(opp_side, int(op.get("face", 6)), source_side=side)

    elif k == "tr_be_732_overgrowth_pack_call":
        for _ in range(int(op.get("v1", 2))):
            _spawn_wild_cub(eng, side)
        heal = min(int(op.get("cap", 12)), len(_living_beasts(eng, side)) * int(op.get("hp", 3)))
        if heal > 0:
            eng._heal_commander_with_hooks(side, heal)

    elif k == "tr_be_1205_radiant_sky_dive":
        for eu in list(_m._living(eng, opp_side)):
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, int(op.get("v1", 9)), source_side=side, killer_unit=u, is_aoe=True)
        cands = _m._sort_strongest([e for e in _m._living(eng, opp_side) if not e.is_barrier and not e.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, e)])
        for eu in cands[:2]:
            eng._apply_status(opp_side, eu, "blind", int(op.get("dur", 1)), source_side=side)
        for b in _living_beasts(eng, side, exclude=u):
            b.status_immune_turns = max(b.status_immune_turns, 1)

    elif k == "tr_be_1438_sand_pack_invigoration":
        w = _m._sort_strongest([b for b in _living_beasts(eng, side) if _m._is_wounded(b)])
        for b in w[:2]:
            _m._restore_def(eng, side, b, int(op.get("v1", 7)))
        for b in _living_beasts(eng, side):
            b.temp_atk_buff += int(op.get("atk", 3))

    elif k == "tr_be_1438_desert_behemoth_stampede":
        snaps = [(eu, _m._is_wounded(eu)) for eu in _m._living(eng, opp_side)]
        for eu, was_w in snaps:
            if eu.deff > 0 and not eng.done:
                d = int(op.get("v2", 11)) if was_w else int(op.get("v1", 8))
                eng._damage_unit(opp_side, eu, d, source_side=side, killer_unit=u, is_aoe=True)
        for eu in _m._sort_strongest([e for e in _m._living(eng, opp_side) if not e.is_barrier])[:2]:
            _m._apply_bleed(eng, opp_side, eu, int(op.get("dur", 3)), side)

    elif k == "tr_be_1255_radiant_roar_order":
        top2 = _m._sort_strongest(_m._living(eng, opp_side))[:2]
        for eu in top2:
            _m._strip_all_positive_buffs(eu)
            if not eu.is_barrier and not eu.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, eu):
                eng._apply_status(opp_side, eu, "blind", int(op.get("dur", 1)), source_side=side)
        st_b = _m._strongest(_living_beasts(eng, side, exclude=u))
        if st_b is not None and not st_b.undying_ready:
            st_b.undying_ready = True

    elif k == "tr_be_1255_sovereign_pack_cataclysm":
        b_cnt = len(_living_beasts(eng, side))
        aoe_d = int(op.get("v1", 10)) + min(int(op.get("cap", 8)), b_cnt * int(op.get("v2", 2)))
        for eu in list(_m._living(eng, opp_side)):
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, aoe_d, source_side=side, killer_unit=u, is_aoe=True)
        for b in list(_living_beasts(eng, side)):
            if not _m._is_pure_unit(b):
                _m._cleanse_one_with_hooks(eng, side, b)
        fd = min(int(op.get("cap", 8)), b_cnt * int(op.get("face", 2)))
        if fd > 0 and not eng.done:
            eng._damage_commander(opp_side, fd, source_side=side)

    # =================================================================
    # WARRIORS TRIBE-PATH ACTIVE SKILLS (tr_wa_*)
    # =================================================================
    elif k == "tr_wa_573_tide_breach_vanguard":
        opp_u = _m._opp_unit(eng, opp_side, u.slot)
        tgt = opp_u if opp_u is not None else _m._strongest(_m._living(eng, opp_side))
        if tgt is not None and not eng.done:
            eng._damage_unit(opp_side, tgt, int(op.get("v1", 4)), source_side=side, killer_unit=u)
        if (_is_center(u.slot) or int(getattr(eng.players[side], "_tr_war_summons_turn", 0)) >= 2) and not eng.done:
            eng._draw_card(side, check_deckout=False)
            _m._apply_temp_def(u, int(op.get("v2", 2)))

    elif k == "tr_wa_871_frost_blade_setup":
        t = pick_enemy()
        if t is not None and not eng.done:
            cond = (t.slot == u.slot and _m._is_wounded(t))
            eng._damage_unit(opp_side, t, int(op.get("v2", 6)) if cond else int(op.get("v1", 4)), source_side=side, killer_unit=u)
            if t.deff > 0 and not t.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, t):
                if cond:
                    eng._apply_status(opp_side, t, "disarm", 1, source_side=side)
                else:
                    eng._apply_status(opp_side, t, "weaken", 2, source_side=side)

    elif k == "tr_wa_1088_shadow_banner_call":
        st_w = _m._strongest(_living_warriors(eng, side, exclude=u))
        if st_w is not None:
            opp_u = _m._opp_unit(eng, opp_side, st_w.slot)
            tgt = opp_u if opp_u is not None else _m._strongest(_m._living(eng, opp_side))
            if tgt is not None:
                _m._apply_vulnerable(eng, opp_side, tgt, int(op.get("dur", 1)))
            st_w.temp_atk_buff += int(op.get("atk", 2))
        else:
            st_e = _m._strongest(_m._living(eng, opp_side))
            if st_e is not None:
                _m._apply_vulnerable(eng, opp_side, st_e, int(op.get("dur", 1)))
            u.temp_atk_buff += int(op.get("atk", 2))

    elif k == "tr_wa_729_bramble_pike_thrust":
        opp_u = _m._opp_unit(eng, opp_side, u.slot)
        tgt = opp_u if opp_u is not None else _m._strongest(_m._living(eng, opp_side))
        if tgt is not None and not eng.done:
            eng._damage_unit(opp_side, tgt, int(op.get("v1", 6)), source_side=side, killer_unit=u)
            if tgt.deff > 0 and not tgt.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, tgt):
                eng._apply_status(opp_side, tgt, "root", int(op.get("dur", 1)), source_side=side)
        if _adj_warriors(eng, side, u.slot):
            _m._restore_def(eng, side, u, int(op.get("v2", 4)))
            u.temp_atk_buff += int(op.get("atk", 2))

    elif k == "tr_wa_875_glacial_shield_break":
        t = pick_enemy()
        if t is not None and not eng.done:
            d = int(op.get("v2", 8)) if (_m._is_weakened(t) or t.taunt) else int(op.get("v1", 5))
            eng._damage_unit(opp_side, t, d, source_side=side, killer_unit=u)
            if t.deff > 0:
                _m._strip_one_positive_buff(t)

    elif k == "tr_wa_1024_formation_swap_guard":
        if u.rooted <= 0:
            cands = [w for w in _living_warriors(eng, side, exclude=u) if w.rooted <= 0]
            if cands:
                wk = _m._weakest(cands)
                if _m._swap_two_units(eng, side, u, wk):
                    _m._apply_temp_def(wk, int(op.get("v2", 3)))
                    _sync_993_taunt(eng, side)
        u.taunt = True; u._mon_temp_taunt = True
        _m._apply_temp_def(u, int(op.get("v1", 4)))

    elif k == "tr_wa_1075_blood_oath_vanguard":
        tgt = _m._strongest(_living_warriors(eng, side, exclude=u)) or u
        tgt.temp_atk_buff += int(op.get("atk", 3))
        if _is_flank(tgt.slot):
            _m._apply_temp_def(tgt, int(op.get("v1", 2)))

    elif k == "tr_wa_1075_dread_axe_harvest":
        t = pick_enemy()
        if t is not None and not eng.done:
            eng._damage_unit(opp_side, t, int(op.get("v1", 5)), source_side=side, killer_unit=u)
            if t.deff > 0 and not t.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, t):
                eng._apply_status(opp_side, t, "anti_heal", int(op.get("dur", 2)), source_side=side)
            elif t.deff <= 0 and not eng.done:
                eng._heal_commander_with_hooks(side, int(op.get("hp", 4)))
                st_w = _m._strongest(_living_warriors(eng, side, exclude=u))
                if st_w is not None:
                    used = getattr(st_w, "_tr_1075_buffed", 0)
                    cap = int(op.get("cap", 6))
                    add = min(int(op.get("atk", 2)), max(0, cap - used))
                    if add > 0:
                        st_w.atk += add; st_w.perm_atk_buff += add; st_w._tr_1075_buffed = used + add

    elif k == "tr_wa_1434_mirage_step_disarm":
        t = pick_enemy()
        if t is not None and not eng.done:
            eng._damage_unit(opp_side, t, int(op.get("v1", 5)), source_side=side, killer_unit=u)
            if t.deff > 0 and not t.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, t):
                if not t.is_barrier:
                    eng._apply_status(opp_side, t, "blind", int(op.get("dur", 1)), source_side=side)
                my_opp = eng.players[side].board[t.slot] if 0 <= t.slot < BOARD_SLOTS else None
                if my_opp is not None and my_opp is not u and my_opp.deff > 0 and my_opp.tribe == TRIBE_WARRIORS:
                    eng._apply_status(opp_side, t, "root", int(op.get("dur", 1)), source_side=side)

    elif k == "tr_wa_690_iron_herb_dressing":
        ws = _living_warriors(eng, side)
        need = [w for w in ws if _m._is_wounded(w) or _has_any_debuff(w)]
        tgt = _m._weakest(need) if need else _m._weakest(ws)
        if tgt is not None:
            _m._restore_def(eng, side, tgt, int(op.get("v1", 6)))
            _m._apply_temp_def(tgt, int(op.get("v2", 3)))
            _m._cleanse_one_with_hooks(eng, side, tgt)

    elif k == "tr_wa_690_thorn_axe_snare":
        t = pick_enemy()
        if t is not None and not eng.done:
            eng._damage_unit(opp_side, t, int(op.get("v1", 6)), source_side=side, killer_unit=u)
            if t.deff > 0 and not t.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, t):
                eng._apply_status(opp_side, t, "root", int(op.get("dur", 1)), source_side=side)
        st_w = _m._strongest(_living_warriors(eng, side, exclude=u))
        if st_w is not None:
            st_w.temp_atk_buff += int(op.get("atk", 3))

    elif k == "tr_wa_733_briar_arrow_snipe":
        wk = _m._weakest(_m._living(eng, opp_side))
        if wk is not None and not eng.done:
            d = int(op.get("v2", 9)) if (wk.poison > 0 or wk.rooted > 0) else int(op.get("v1", 6))
            eng._damage_unit(opp_side, wk, d, source_side=side, killer_unit=u)

    elif k == "tr_wa_834_arc_blade_challenge":
        u.taunt = True; u._mon_temp_taunt = True
        opp_u = _m._opp_unit(eng, opp_side, u.slot)
        tgt = opp_u if opp_u is not None else _m._strongest(_m._living(eng, opp_side))
        if tgt is not None and not eng.done:
            eng._damage_unit(opp_side, tgt, int(op.get("v1", 5)), source_side=side, killer_unit=u)
            if tgt.deff > 0 and not tgt.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, tgt):
                eng._apply_status(opp_side, tgt, "disarm", int(op.get("dur", 1)), source_side=side)

    elif k == "tr_wa_1290_gale_intercept_dash":
        st_e = _m._strongest(_m._living(eng, opp_side))
        if u.rooted <= 0 and st_e is not None and _m._is_empty_lane(eng, side, st_e.slot):
            _m._relocate_unit_to(eng, side, u, st_e.slot)
            _sync_993_taunt(eng, side)
        u.taunt = True; u._mon_temp_taunt = True
        _m._apply_temp_def(u, int(op.get("v1", 5)))
        final_opp = _m._opp_unit(eng, opp_side, u.slot)
        if final_opp is not None:
            _m._push_adj_left_first(eng, opp_side, final_opp)

    elif k == "tr_wa_1362_whirlwind_pike_sweep":
        any_pushed = False
        for eu in _m._sort_strongest(_m._living(eng, opp_side))[:2]:
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, int(op.get("v1", 6)), source_side=side, killer_unit=u, is_aoe=True)
                if eu.deff > 0 and _m._push_adj_left_first(eng, opp_side, eu):
                    any_pushed = True
        if not any_pushed and not eng.done:
            eng._damage_commander(opp_side, int(op.get("face", 4)), source_side=side)
            _m._apply_temp_def(u, int(op.get("v2", 4)))

    elif k == "tr_wa_1373_scimitar_hamstring":
        t = pick_enemy()
        if t is not None and not eng.done:
            eng._damage_unit(opp_side, t, int(op.get("v1", 6)), source_side=side, killer_unit=u)
            if t.deff > 0:
                _m._apply_bleed(eng, opp_side, t, int(op.get("dur", 3)), side)
                if _is_flank(u.slot) and not t.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, t):
                    eng._apply_status(opp_side, t, "root", 1, source_side=side)

    elif k == "tr_wa_1416_blinding_shield_bash":
        opp_u = _m._opp_unit(eng, opp_side, u.slot)
        tgt = opp_u if opp_u is not None else _m._strongest(_m._living(eng, opp_side))
        if tgt is not None and not eng.done:
            was_w = _m._is_wounded(tgt)
            eng._damage_unit(opp_side, tgt, int(op.get("v1", 5)), source_side=side, killer_unit=u)
            if tgt.deff > 0 and not tgt.is_barrier and not tgt.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, tgt):
                eng._apply_status(opp_side, tgt, "blind", int(op.get("dur", 1)), source_side=side)
            if was_w:
                _m._apply_temp_def(u, int(op.get("v2", 4)))

    elif k == "tr_wa_633_riptide_formation_break":
        t = pick_enemy()
        if t is not None and not eng.done:
            eng._damage_unit(opp_side, t, int(op.get("v1", 8)), source_side=side, killer_unit=u)
            bounced = False
            if t.deff > 0 and t.tier <= 3 and t.rooted <= 0 and len(_living_warriors(eng, side)) >= 2:
                bounced = _m._bounce_enemy(eng, side, opp_side, t)
            if not bounced and not eng.done:
                _m._apply_temp_def(u, int(op.get("v2", 5)))
                eng._draw_card(side, check_deckout=False)

    elif k == "tr_wa_939_glacial_spur":
        tgt_w = _m._strongest(_living_warriors(eng, side, exclude=u)) or u
        _m._apply_temp_def(tgt_w, int(op.get("v1", 4)))
        tgt_w.status_immune_turns = max(tgt_w.status_immune_turns, 1)
        opp_u = _m._opp_unit(eng, opp_side, u.slot)
        tgt_e = opp_u if opp_u is not None else _m._strongest(_m._living(eng, opp_side))
        if tgt_e is not None and not tgt_e.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, tgt_e):
            eng._apply_status(opp_side, tgt_e, "disarm", int(op.get("dur", 1)), source_side=side)

    elif k == "tr_wa_979_earth_lancer_breach":
        t = pick_enemy()
        if t is not None and not eng.done:
            d = int(op.get("v2", 12)) if (t.is_barrier or t.taunt) else int(op.get("v1", 8))
            eng._damage_unit(opp_side, t, d, source_side=side, killer_unit=u)
        _m._apply_temp_def(u, int(op.get("v3", 5)))

    elif k == "tr_wa_1209_radiant_line_order":
        aff = _m._sort_strongest([w for w in _living_warriors(eng, side) if _has_any_debuff(w)])
        for w in aff[:2]:
            _m._cleanse_one_with_hooks(eng, side, w)
        for w in _living_warriors(eng, side):
            w.temp_atk_buff += int(op.get("atk", 2))

    elif k == "tr_wa_1209_spear_tactical_dawn":
        t = pick_enemy()
        if t is not None and not eng.done:
            eng._damage_unit(opp_side, t, int(op.get("v1", 7)), source_side=side, killer_unit=u)
            if t.deff > 0 and not t.is_barrier and not t.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, t):
                eng._apply_status(opp_side, t, "blind", int(op.get("dur", 1)), source_side=side)
        if _is_center(u.slot):
            for adj in _adj_warriors(eng, side, u.slot):
                _m._apply_temp_def(adj, int(op.get("v2", 4)))

    elif k == "tr_wa_565_pyre_line_rally":
        u.temp_atk_buff += int(op.get("atk", 3))
        for adj in _adj_warriors(eng, side, u.slot):
            adj.temp_atk_buff += int(op.get("atk", 3))
        opp_u = _m._opp_unit(eng, opp_side, u.slot)
        tgt = opp_u if opp_u is not None else _m._strongest(_m._living(eng, opp_side))
        if tgt is not None and not eng.done:
            eng._damage_unit(opp_side, tgt, int(op.get("v1", 4)), source_side=side, killer_unit=u)

    elif k == "tr_wa_565_infernal_cavalry_breach":
        for eu in _m._sort_strongest(_m._living(eng, opp_side))[:2]:
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, int(op.get("v1", 9)), source_side=side, killer_unit=u, is_aoe=True)
                if eu.deff > 0:
                    _m._apply_burn(eng, opp_side, eu, 4, int(op.get("dur", 2)), side)
        if _is_center(u.slot) and not eng.done:
            eng._damage_commander(opp_side, int(op.get("face", 5)), source_side=side)

    elif k == "tr_wa_735_bramble_charge_disarm":
        t = pick_enemy()
        if t is not None and not eng.done:
            eng._damage_unit(opp_side, t, int(op.get("v1", 7)), source_side=side, killer_unit=u)
            if t.deff > 0:
                if not t.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, t):
                    eng._apply_status(opp_side, t, "root", int(op.get("dur", 1)), source_side=side)
                    eng._apply_status(opp_side, t, "disarm", int(op.get("dur", 1)), source_side=side)
                if _is_flank(u.slot):
                    _m._strip_one_positive_buff(t)

    elif k == "tr_wa_1164_dark_aegis_realign":
        _m._restore_def(eng, side, u, int(op.get("v1", 7)))
        for adj in _adj_warriors(eng, side, u.slot):
            _m._apply_temp_def(adj, int(op.get("v2", 4)))

    elif k == "tr_wa_1164_executioners_decree":
        t = pick_enemy()
        if t is not None and not eng.done:
            had_v = (t.vulnerable_turns > 0)
            eng._damage_unit(opp_side, t, int(op.get("v2", 12)) if had_v else int(op.get("v1", 8)), source_side=side, killer_unit=u)
            if t.deff > 0 and not t.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, t):
                eng._apply_status(opp_side, t, "anti_heal", int(op.get("dur", 2)), source_side=side)
            if had_v and not eng.done:
                eng.players[opp_side].locked_mana_next = min(3, eng.players[opp_side].locked_mana_next + 1)

    elif k == "tr_wa_1451_sand_phalanx_command":
        u.taunt = True; u._mon_temp_taunt = True
        for w in _living_warriors(eng, side, exclude=u):
            _m._apply_temp_def(w, int(op.get("v1", 4)))
        opp_u = _m._opp_unit(eng, opp_side, u.slot)
        tgt = opp_u if opp_u is not None else _m._strongest(_m._living(eng, opp_side))
        if tgt is not None and not eng.done:
            eng._damage_unit(opp_side, tgt, int(op.get("v2", 6)), source_side=side, killer_unit=u)
            if tgt.deff > 0:
                _m._apply_bleed(eng, opp_side, tgt, int(op.get("dur", 3)), side)

    elif k == "tr_wa_549_twin_flame_sweep":
        for eu in list(_m._living(eng, opp_side)):
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, int(op.get("v1", 9)), source_side=side, killer_unit=u, is_aoe=True)
        for eu in _m._sort_strongest(_m._living(eng, opp_side))[:2]:
            _m._apply_burn(eng, opp_side, eu, 4, int(op.get("dur", 2)), side)
        _m._restore_def(eng, side, u, int(op.get("v2", 8)))

    elif k == "tr_wa_1128_formation_counter_order":
        for eu in _m._sort_strongest(_m._living(eng, opp_side))[:2]:
            _m._apply_vulnerable(eng, opp_side, eu, int(op.get("dur", 1)))
        tgt_w = _m._strongest(_living_warriors(eng, side, exclude=u)) or u
        tgt_w.double_strike_temp = True

    elif k == "tr_wa_1147_war_queens_decisive_strike":
        t = pick_enemy()
        if t is not None and not eng.done:
            d = int(op.get("v2", 14)) if (t.vulnerable_turns > 0 or _m._is_wounded(t)) else int(op.get("v1", 10))
            eng._damage_unit(opp_side, t, d, source_side=side, killer_unit=u)
            if t.deff <= 0 and not eng.done:
                cap = int(op.get("cap", 6))
                inc = int(op.get("v3", 3))
                for w in _living_warriors(eng, side):
                    used = getattr(w, "_tr_1147_buffed", 0)
                    add = min(inc, max(0, cap - used))
                    if add > 0:
                        w.atk += add; w.perm_atk_buff += add
                        w.max_def += add; w.deff += add; w.perm_def_buff += add
                        w._tr_1147_buffed = used + add
                eng._damage_commander(opp_side, int(op.get("face", 6)), source_side=side)

    elif k == "tr_wa_867_volt_flank_relocation":
        if u.rooted <= 0:
            moved = False
            for dst in (0, 5):
                if _m._is_empty_lane(eng, side, dst):
                    _m._relocate_unit_to(eng, side, u, dst)
                    moved = True
                    break
            if not moved:
                wk = _m._weakest(_m._living(eng, opp_side))
                if wk is not None and _m._is_empty_lane(eng, side, wk.slot):
                    _m._relocate_unit_to(eng, side, u, wk.slot)
            _sync_993_taunt(eng, side)
        t = pick_enemy()
        if t is not None and not eng.done:
            eng._damage_unit(opp_side, t, int(op.get("v1", 9)), source_side=side, killer_unit=u)
            if t.deff > 0 and not t.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, t):
                eng._apply_status(opp_side, t, "skill_lock", int(op.get("dur", 1)), source_side=side)

    elif k == "tr_wa_867_tempest_warlord_exec":
        t = pick_enemy()
        if t is not None and not eng.done:
            orig_slot = t.slot
            cond = _m._is_wounded(t) or t.disarm_turns > 0 or t.skill_locked_turns > 0
            eng._damage_unit(opp_side, t, int(op.get("v2", 18)) if cond else int(op.get("v1", 14)), source_side=side, killer_unit=u)
            for adj in list(_m._adj_units(eng, opp_side, orig_slot)):
                if adj.deff > 0 and not eng.done:
                    eng._damage_unit(opp_side, adj, int(op.get("v3", 6)), source_side=side, killer_unit=u, is_aoe=True)
        for w in _living_warriors(eng, side, exclude=u):
            w.temp_atk_buff += int(op.get("atk", 3))

    # =================================================================
    # INSECTS TRIBE-PATH ACTIVE SKILLS (tr_in_*)
    # =================================================================
    elif k == "tr_in_686_venom_burrow_sting":
        t = pick_enemy()
        if t is not None and not eng.done:
            eng._damage_unit(opp_side, t, int(op.get("v1", 3)), source_side=side, killer_unit=u)
            if t.deff > 0:
                _m._apply_poison(eng, opp_side, t, int(op.get("v2", 2)), side)
                if len(_living_insects_incl_cocoon(eng, side)) >= 3 and not t.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, t):
                    eng._apply_status(opp_side, t, "root", int(op.get("dur", 1)), source_side=side)

    elif k in (
        "tr_in_909_rime_silk_cocoon", "tr_in_1105_obsidian_husk_cocoon", "tr_in_656_dew_silk_cocoon",
        "tr_in_852_thunder_carapace_cocoon", "tr_in_1312_sky_beetle_cocoon", "tr_in_1351_gale_wing_cocoon",
        "tr_in_1239_golden_queen_cocoon", "tr_in_1465_fossil_husk_cocoon",
    ):
        if _m._once_match(u, k):
            u.cocoon_turns = 1
            u._tr_in_cocoon_kind = k

    elif k == "tr_in_728_larva_nurture_call":
        _spawn_insect_token(eng, side, "Brood Beetle", 2, 5, 9)
        st_i = _m._strongest(_active_insects(eng, side, exclude=u))
        if st_i is not None:
            st_i.temp_atk_buff += int(op.get("atk", 2))

    elif k == "tr_in_892_rime_hive_surge":
        for eu in _m._sort_strongest([e for e in _m._living(eng, opp_side) if not e.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, e)])[:2]:
            eng._apply_status(opp_side, eu, "weaken", int(op.get("v1", 2)), source_side=side)
        toks = [x for x in _active_insects(eng, side) if x.is_token]
        if toks:
            for tk in toks:
                tk.temp_atk_buff += int(op.get("atk", 2))
        else:
            u.temp_atk_buff += int(op.get("atk", 2))

    elif k == "tr_in_1077_widows_grave_bite":
        t = pick_enemy()
        if t is not None and not eng.done:
            d = int(op.get("v1", 5)) + min(int(op.get("cap", 5)), _grave_insects_count(eng, side))
            eng._damage_unit(opp_side, t, d, source_side=side, killer_unit=u)
            if t.deff > 0:
                _m._apply_poison(eng, opp_side, t, int(op.get("v2", 3)), side)

    elif k == "tr_in_1187_gilded_mantis_guard":
        u.taunt = True; u._mon_temp_taunt = True
        _m._apply_temp_def(u, int(op.get("v1", 4)))
        opp_u = _m._opp_unit(eng, opp_side, u.slot)
        tgt = opp_u if (opp_u is not None and not opp_u.is_barrier) else _m._strongest([e for e in _m._living(eng, opp_side) if not e.is_barrier])
        if tgt is not None and not tgt.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, tgt):
            eng._apply_status(opp_side, tgt, "blind", int(op.get("dur", 1)), source_side=side)

    elif k == "tr_in_540_cinder_hive_mend":
        _m._restore_def(eng, side, u, int(op.get("v1", 6)))
        for adj in _adj_active_insects(eng, side, u.slot):
            _m._apply_temp_def(adj, int(op.get("v2", 3)))

    elif k == "tr_in_542_termite_ash_bite":
        t = pick_enemy()
        if t is not None and not eng.done:
            d = int(op.get("v2", 9)) if (t.is_barrier or t.burn_turns > 0) else int(op.get("v1", 6))
            eng._damage_unit(opp_side, t, d, source_side=side, killer_unit=u)
            if t.deff > 0:
                _m._apply_burn(eng, opp_side, t, 3, int(op.get("dur", 2)), side)

    elif k == "tr_in_605_tide_wasp_disperse":
        t = pick_enemy()
        if t is not None and not eng.done:
            eng._damage_unit(opp_side, t, int(op.get("v1", 7)), source_side=side, killer_unit=u)
            bounced = (t.deff > 0 and t.tier <= 3 and t.rooted <= 0 and _m._bounce_enemy(eng, side, opp_side, t))
            if not bounced and not eng.done:
                eng.players[opp_side].locked_mana_next = min(3, eng.players[opp_side].locked_mana_next + 1)
                _spawn_insect_token(eng, side, "Tide Wasp", 1, 5, 9)

    elif k == "tr_in_853_spark_scythe_arc":
        t = pick_enemy()
        if t is not None and not eng.done:
            had_dot = (t.poison > 0 or t.burn_turns > 0 or t.bleed_turns > 0)
            eng._damage_unit(opp_side, t, int(op.get("v1", 6)), source_side=side, killer_unit=u)
            if t.deff > 0 and not t.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, t):
                eng._apply_status(opp_side, t, "disarm", int(op.get("dur", 1)), source_side=side)
            if had_dot and not eng.done:
                wk = _m._weakest([e for e in _m._living(eng, opp_side) if e is not t])
                if wk is not None:
                    eng._damage_unit(opp_side, wk, int(op.get("v2", 4)), source_side=side, killer_unit=u)

    elif k == "tr_in_1106_plague_moth_burst":
        d = int(op.get("v1", 6)) + min(int(op.get("cap", 4)), _grave_insects_count(eng, side))
        surv = []
        for eu in _m._sort_strongest(_m._living(eng, opp_side))[:2]:
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, d, source_side=side, killer_unit=u, is_aoe=True)
                if eu.deff > 0:
                    surv.append(eu)
        st = _m._strongest([e for e in surv if not e.is_barrier and not e.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, e)])
        if st is not None:
            _m._apply_contagion(eng, opp_side, st, int(op.get("dur", 3)), side)

    elif k == "tr_in_1446_sand_moth_dust":
        st = _m._strongest([e for e in _m._living(eng, opp_side) if not e.is_barrier and not e.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, e)])
        if st is not None:
            eng._apply_status(opp_side, st, "blind", int(op.get("dur", 1)), source_side=side)
            _m._apply_bleed(eng, opp_side, st, 3, side)
        _spawn_insect_token(eng, side, "Sand Mite", 9, 4, 8)

    elif k == "tr_in_749_toxic_hive_needle":
        t = pick_enemy()
        if t is not None and not eng.done:
            d = int(op.get("v2", 12)) if (t.poison > 0 or t.bleed_turns > 0) else int(op.get("v1", 8))
            eng._damage_unit(opp_side, t, d, source_side=side, killer_unit=u)
            if t.deff > 0:
                _m._apply_poison(eng, opp_side, t, int(op.get("v3", 3)), side)

    elif k == "tr_in_1096_cambrian_husk_consume":
        d = int(op.get("v1", 7)) + min(int(op.get("cap", 4)), _grave_insects_count(eng, side))
        for eu in _m._sort_strongest(_m._living(eng, opp_side))[:2]:
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, d, source_side=side, killer_unit=u, is_aoe=True)
        eng._heal_commander_with_hooks(side, int(op.get("hp", 5)))

    elif k == "tr_in_1162_blight_mandible_lock":
        t = pick_enemy()
        if t is not None and not eng.done:
            eng._damage_unit(opp_side, t, int(op.get("v1", 6)), source_side=side, killer_unit=u)
            if t.deff > 0:
                _m._apply_vulnerable(eng, opp_side, t, 1)
                if not t.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, t):
                    eng._apply_status(opp_side, t, "anti_heal", int(op.get("dur", 2)), source_side=side)

    elif k == "tr_in_1162_contagion_swarm_wave":
        for eu in list(_m._living(eng, opp_side)):
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, int(op.get("v1", 6)), source_side=side, killer_unit=u, is_aoe=True)
        for eu in _m._sort_strongest([e for e in _m._living(eng, opp_side) if not e.is_barrier])[:2]:
            _m._apply_contagion(eng, opp_side, eu, int(op.get("dur", 3)), side)

    elif k == "tr_in_1312_gale_wing_dive":
        t = pick_enemy()
        if t is not None and not eng.done:
            eng._damage_unit(opp_side, t, int(op.get("v1", 7)), source_side=side, killer_unit=u)
            pushed = (t.deff > 0 and _m._push_adj_left_first(eng, opp_side, t))
            if not pushed and u.deff > 0:
                u._mon_temp_ev = max(getattr(u, "_mon_temp_ev", 0), int(op.get("ev", 25)))
                u.temp_atk_buff += int(op.get("atk", 3))

    elif k == "tr_in_1411_desert_wasp_volley":
        for eu in _m._sort_strongest(_m._living(eng, opp_side))[:3]:
            if eu.deff > 0 and not eng.done:
                d = int(op.get("v2", 9)) if (_m._is_wounded(eu) or eu.bleed_turns > 0) else int(op.get("v1", 6))
                eng._damage_unit(opp_side, eu, d, source_side=side, killer_unit=u, is_aoe=True)

    elif k == "tr_in_847_spark_larva_hatch":
        for _ in range(int(op.get("v1", 2))):
            _spawn_insect_token(eng, side, "Spark Larva", 3, 6, 10)
        st = _m._strongest([e for e in _m._living(eng, opp_side) if not e.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, e)])
        if st is not None:
            eng._apply_status(opp_side, st, "disarm", int(op.get("dur", 1)), source_side=side)

    elif k == "tr_in_1259_radiant_hive_rally":
        for ins in _active_insects(eng, side):
            ins.temp_atk_buff += int(op.get("atk", 2))
            _m._apply_temp_def(ins, int(op.get("v1", 3)))

    elif k == "tr_in_1259_dawn_termite_renewal":
        _recover_grave_insect(eng, side, exclude_cid=-1, max_tier=3, disc=int(op.get("disc", 1)))
        w = [x for x in _active_insects(eng, side) if _m._is_wounded(x)]
        if w:
            _m._restore_def(eng, side, _m._weakest(w), int(op.get("v1", 6)))

    elif k == "tr_in_1449_sandshear_colony_surge":
        t = pick_enemy()
        if t is not None and not eng.done:
            d = int(op.get("v2", 12)) if (t.bleed_turns > 0 or t.poison > 0) else int(op.get("v1", 8))
            eng._damage_unit(opp_side, t, d, source_side=side, killer_unit=u)
            if t.deff <= 0 and not eng.done:
                _spawn_insect_token(eng, side, "Sand Centipede", 9, 6, 10)
                eng._damage_commander(opp_side, int(op.get("face", 4)), source_side=side)

    elif k == "tr_in_963_glacial_ant_lockdown":
        t = pick_enemy()
        if t is not None and not eng.done:
            eng._damage_unit(opp_side, t, int(op.get("v1", 7)), source_side=side, killer_unit=u)
            if t.deff > 0 and not t.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, t):
                if len(_living_insects_incl_cocoon(eng, side)) >= 2 or _grave_insects_count(eng, side) >= 3:
                    eng._apply_status(opp_side, t, "freeze", int(op.get("dur", 1)), source_side=side)
                else:
                    eng._apply_status(opp_side, t, "weaken", int(op.get("v2", 3)), source_side=side)

    elif k == "tr_in_963_blizzard_brood_eruption":
        for eu in list(_m._living(eng, opp_side)):
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, int(op.get("v1", 8)), source_side=side, killer_unit=u, is_aoe=True)
        for eu in _m._sort_strongest([e for e in _m._living(eng, opp_side) if not e.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, e)])[:2]:
            eng._apply_status(opp_side, eu, "weaken", int(op.get("v2", 3)), source_side=side)
        _spawn_insect_token(eng, side, "Frost Ant", 4, 6, 10)

    elif k == "tr_in_1239_aegis_of_the_hive":
        for ins in _active_insects(eng, side, exclude=u):
            ins.status_immune_turns = max(ins.status_immune_turns, 1)
            _m._apply_temp_def(ins, int(op.get("v1", 4)))
        eng._heal_commander_with_hooks(side, int(op.get("hp", 5)))

    elif k == "tr_in_1355_tempest_hive_counter":
        for eu in _m._sort_strongest(_m._living(eng, opp_side))[:2]:
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, int(op.get("v1", 9)), source_side=side, killer_unit=u, is_aoe=True)
        u.taunt = True; u._mon_temp_taunt = True
        _m._apply_temp_def(u, int(op.get("v2", 6)))
        if (len(_living_insects_incl_cocoon(eng, side)) >= 3 or _grave_insects_count(eng, side) >= 4) and not eng.done:
            eng._draw_card(side, check_deckout=False)

    elif k == "tr_in_1465_cambrian_extinction_swarm":
        i_cnt = len(_living_insects_incl_cocoon(eng, side))
        aoe_d = int(op.get("v1", 10)) + min(int(op.get("cap", 8)), i_cnt * int(op.get("v2", 2)))
        for eu in list(_m._living(eng, opp_side)):
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, aoe_d, source_side=side, killer_unit=u, is_aoe=True)
        for eu in _m._sort_strongest([e for e in _m._living(eng, opp_side) if not e.is_barrier])[:2]:
            _m._apply_bleed(eng, opp_side, eu, int(op.get("dur", 3)), side)
        fd = min(int(op.get("face_cap", 4)), _grave_insects_count(eng, side))
        if fd > 0 and not eng.done:
            eng._damage_commander(opp_side, fd, source_side=side)

    # =================================================================
    # UNDEAD TRIBE-PATH ACTIVE SKILLS (tr_un_*)
    # =================================================================
    elif k == "tr_un_684_soul_harvest_mend":
        w = [x for x in _living_undead(eng, side) if _m._is_wounded(x)]
        if w:
            _m._restore_def(eng, side, _m._weakest(w), int(op.get("v1", 4)))
        eng._heal_commander_with_hooks(side, int(op.get("hp", 3)))
        if _both_graves_monsters_count(eng) >= 3:
            st = _m._strongest([e for e in _m._living(eng, opp_side) if not e.is_barrier])
            if st is not None:
                _m._apply_poison(eng, opp_side, st, int(op.get("v2", 2)), side)

    elif k == "tr_un_820_voltaic_crypt_ward":
        u.taunt = True; u._mon_temp_taunt = True
        _m._apply_temp_def(u, int(op.get("v1", 4)))
        if _grave_undead_count(eng, side) >= 2:
            st = _m._strongest(_m._living(eng, opp_side))
            if st is not None and not eng.done:
                eng._damage_unit(opp_side, st, int(op.get("v2", 4)), source_side=side, killer_unit=u)

    elif k == "tr_un_535_ash_pyre_retort":
        top2 = _m._sort_strongest(_m._living(eng, opp_side))[:2]
        had_burn = any(e.burn_turns > 0 for e in top2)
        for eu in top2:
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, int(op.get("v1", 5)), source_side=side, killer_unit=u, is_aoe=True)
        if had_burn:
            _m._restore_def(eng, side, u, int(op.get("v2", 5)))
            eng._heal_commander_with_hooks(side, int(op.get("hp", 3)))

    elif k == "tr_un_583_grave_echo_siphon":
        if not _copy_enemy_grave_monster(eng, side, opp_side, max_tier=2):
            _mill_opponent(eng, opp_side, 1)
            eng._draw_card(side, check_deckout=False)

    elif k == "tr_un_583_abyssal_necromancy":
        if k not in getattr(u, "_mon_match", set()) and _can_resurrect_undead(eng, side, exclude_cid=-1, max_tier=2):
            if _resurrect_grave_undead(eng, side, exclude_cid=-1, max_tier=2, def_pct=int(op.get("pct", 60))) is not None:
                _m._once_match(u, k)
                _record_once_match(eng, side, u, k)

    elif k == "tr_un_846_reaper_surge_bolt":
        t = pick_enemy()
        if t is not None and not eng.done:
            eng._damage_unit(opp_side, t, int(op.get("v1", 6)), source_side=side, killer_unit=u)
            if t.deff > 0 and not t.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, t):
                eng._apply_status(opp_side, t, "disarm", int(op.get("dur", 1)), source_side=side)
            elif t.deff <= 0:
                eng.players[side].mana = min(10, eng.players[side].mana + 1)

    elif k == "tr_un_1119_soul_tether_drain":
        t = pick_enemy()
        if t is not None and not eng.done:
            d = int(op.get("v2", 9)) if (t.vulnerable_turns > 0 or t.anti_heal_turns > 0) else int(op.get("v1", 6))
            eng._damage_unit(opp_side, t, d, source_side=side, killer_unit=u)
        _m._restore_def(eng, side, u, int(op.get("v3", 4)))

    elif k == "tr_un_1390_cursed_sand_scourge":
        t = pick_enemy()
        if t is not None and not eng.done:
            eng._damage_unit(opp_side, t, int(op.get("v1", 5)), source_side=side, killer_unit=u)
            if t.deff > 0:
                _m._apply_bleed(eng, opp_side, t, int(op.get("dur", 3)), side)
        if _grave_monsters_count(eng, opp_side) >= 3 and not eng.done:
            eng._damage_commander(opp_side, int(op.get("face", 4)), source_side=side)

    elif k == "tr_un_737_blight_armor_snare":
        t = pick_enemy()
        if t is not None and not eng.done:
            eng._damage_unit(opp_side, t, int(op.get("v1", 6)), source_side=side, killer_unit=u)
            if t.deff > 0:
                if not t.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, t):
                    eng._apply_status(opp_side, t, "root", int(op.get("dur", 1)), source_side=side)
                if _both_graves_monsters_count(eng) >= 4:
                    _m._strip_one_positive_buff(t)
                    _m._apply_poison(eng, opp_side, t, int(op.get("v2", 3)), side)

    elif k == "tr_un_815_spark_resurrection_rite":
        if k not in getattr(u, "_mon_match", set()) and _can_resurrect_undead(eng, side, exclude_cid=815, max_tier=2):
            if _resurrect_grave_undead(eng, side, exclude_cid=815, max_tier=2, def_pct=int(op.get("pct", 60))) is not None:
                _m._once_match(u, k)
                _record_once_match(eng, side, u, k)
                st = _m._strongest([e for e in _m._living(eng, opp_side) if _m._has_active_skill(e) and not e.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, e)])
                if st is not None:
                    eng._apply_status(opp_side, st, "skill_lock", int(op.get("dur", 1)), source_side=side)

    elif k == "tr_un_940_ossuary_freeze_lock":
        t = pick_enemy()
        if t is not None and not eng.done:
            cond = _grave_monsters_count(eng, opp_side) >= 2 or _m._is_weakened(t)
            eng._damage_unit(opp_side, t, int(op.get("v1", 7)), source_side=side, killer_unit=u)
            if t.deff > 0 and cond and not t.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, t):
                eng._apply_status(opp_side, t, "freeze", int(op.get("dur", 1)), source_side=side)

    elif k == "tr_un_972_gravestone_reaper_cleave":
        t = pick_enemy()
        if t is not None and not eng.done:
            is_bt = t.is_barrier or t.taunt
            d = int(op.get("v1", 6)) + min(int(op.get("cap", 6)), _grave_undead_count(eng, side) * int(op.get("v2", 2)))
            eng._damage_unit(opp_side, t, d, source_side=side, killer_unit=u)
            if is_bt or t.deff <= 0:
                _m._restore_def(eng, side, u, int(op.get("v3", 5)))
                eng._heal_commander_with_hooks(side, int(op.get("hp", 4)))

    elif k == "tr_un_1016_monolith_sepulcher_slam":
        t = pick_enemy()
        if t is not None and not eng.done:
            eng._damage_unit(opp_side, t, int(op.get("v1", 7)), source_side=side, killer_unit=u)
            if t.deff > 0 and not t.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, t):
                eng._apply_status(opp_side, t, "root", int(op.get("dur", 1)), source_side=side)
        if _grave_undead_count(eng, side) >= 3:
            _m._apply_temp_def(u, int(op.get("v2", 5)))

    elif k == "tr_un_1035_earthen_entomb_mend":
        if _entomb_weakest_undead(eng, side, max_tier=2):
            _m._restore_def(eng, side, u, int(op.get("v1", 7)))
            _m._apply_temp_def(u, int(op.get("v2", 3)))
        else:
            _m._restore_def(eng, side, u, int(op.get("fallback", 4)))

    elif k == "tr_un_1292_phantom_gale_sweep":
        killed = False
        for eu in _m._sort_strongest(_m._living(eng, opp_side))[:2]:
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, int(op.get("v1", 6)), source_side=side, killer_unit=u, is_aoe=True)
                if eu.deff <= 0:
                    killed = True
        _mill_opponent(eng, opp_side, 1)
        if killed and u.deff > 0:
            u.stealth = True; u.stealth_turns = max(u.stealth_turns, 2)

    elif k == "tr_un_628_sunken_queen_lament":
        u.taunt = True; u._mon_temp_taunt = True
        _m._restore_def(eng, side, u, int(op.get("v1", 7)))
        cands = [e for e in _m._living(eng, opp_side) if e.tier <= 3 and not e.is_barrier and e.rooted <= 0]
        bounced = False
        if cands:
            cands.sort(key=lambda x: (x.deff, x.atk, x.slot))
            bounced = _m._bounce_enemy(eng, side, opp_side, cands[0])
        if not bounced:
            _mill_opponent(eng, opp_side, int(op.get("mill", 2)))
            eng.players[opp_side].locked_mana_next = min(3, eng.players[opp_side].locked_mana_next + 1)

    elif k == "tr_un_830_banshee_tempest_arc":
        surv = []
        for eu in _m._sort_strongest(_m._living(eng, opp_side))[:2]:
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, int(op.get("v1", 7)), source_side=side, killer_unit=u, is_aoe=True)
                if eu.deff > 0:
                    surv.append(eu)
        st = _m._strongest([e for e in surv if _m._has_active_skill(e) and not e.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, e)])
        if st is not None:
            eng._apply_status(opp_side, st, "skill_lock", int(op.get("dur", 1)), source_side=side)

    elif k == "tr_un_1140_sepulcher_chain_drain":
        t = pick_enemy()
        if t is not None and not eng.done:
            d = int(op.get("v2", 11)) if (t.vulnerable_turns > 0 or t.contagion_turns > 0) else int(op.get("v1", 7))
            eng._damage_unit(opp_side, t, d, source_side=side, killer_unit=u)
        eng._heal_commander_with_hooks(side, int(op.get("hp", 4)))

    elif k == "tr_un_1268_dawn_reaper_slash":
        t = pick_enemy()
        if t is not None and not eng.done:
            eng._damage_unit(opp_side, t, int(op.get("v1", 8)), source_side=side, killer_unit=u)
            if t.deff > 0:
                _m._strip_one_positive_buff(t)
            else:
                aff = [x for x in _living_undead(eng, side) if _has_any_debuff(x)]
                if aff:
                    _m._cleanse_one_with_hooks(eng, side, _m._strongest(aff))
                eng._heal_commander_with_hooks(side, int(op.get("hp", 4)))

    elif k == "tr_un_1268_radiant_soul_recall":
        if k not in getattr(u, "_mon_match", set()) and _can_resurrect_undead(eng, side, exclude_cid=1268, max_tier=3):
            if _resurrect_grave_undead(eng, side, exclude_cid=1268, max_tier=3, def_pct=int(op.get("pct", 65))) is not None:
                _m._once_match(u, k)
                _record_once_match(eng, side, u, k)
                st = _m._strongest([e for e in _m._living(eng, opp_side) if not e.is_barrier and not e.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, e)])
                if st is not None:
                    eng._apply_status(opp_side, st, "blind", int(op.get("dur", 1)), source_side=side)

    elif k == "tr_un_829_crimson_volt_lock":
        t = pick_enemy()
        if t is not None and not eng.done:
            eng._damage_unit(opp_side, t, int(op.get("v1", 8)), source_side=side, killer_unit=u)
            if t.deff > 0 and not t.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, t):
                eng._apply_status(opp_side, t, "anti_heal", int(op.get("dur", 2)), source_side=side)
                eng._apply_status(opp_side, t, "skill_lock", 1, source_side=side)

    elif k == "tr_un_829_storm_vampire_drain":
        top2 = _m._sort_strongest(_m._living(eng, opp_side))[:2]
        pre_flags = [(eu, _has_any_debuff(eu)) for eu in top2]
        drains = 0
        for eu, was_deb in pre_flags:
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, int(op.get("v1", 8)), source_side=side, killer_unit=u, is_aoe=True)
                if eu.deff > 0 and was_deb:
                    drains += 1
        amt = min(6, drains * int(op.get("face", 3)))
        if amt > 0 and not eng.done:
            eng._damage_commander(opp_side, amt, source_side=side)
            eng._heal_commander_with_hooks(side, amt)

    elif k == "tr_un_1121_sepulcher_roar_exec":
        t = pick_enemy()
        if t is not None and not eng.done:
            d = int(op.get("v2", 14)) if (_has_any_debuff(t) or _m._is_wounded(t)) else int(op.get("v1", 9))
            eng._damage_unit(opp_side, t, d, source_side=side, killer_unit=u)
            if t.deff > 0:
                _m._apply_vulnerable(eng, opp_side, t, int(op.get("dur", 1)))

    elif k == "tr_un_1329_enemy_grave_echo":
        if not _copy_enemy_grave_monster(eng, side, opp_side, max_tier=4):
            _mill_opponent(eng, opp_side, 2)
            eng._draw_card(side, check_deckout=False)

    elif k == "tr_un_1329_banshee_gale_banish":
        for eu in list(_m._living(eng, opp_side)):
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, int(op.get("v1", 7)), source_side=side, killer_unit=u, is_aoe=True)
        if _grave_monsters_count(eng, opp_side) >= 4 and not eng.done:
            st = _m._strongest(_m._living(eng, opp_side))
            if st is not None:
                _m._push_adj_left_first(eng, opp_side, st)
            eng._damage_commander(opp_side, int(op.get("face", 5)), source_side=side)

    elif k == "tr_un_1346_phantom_lance_sweep":
        t = pick_enemy()
        if t is not None and not eng.done:
            eng._damage_unit(opp_side, t, int(op.get("v1", 10)), source_side=side, killer_unit=u)
            if t.deff > 0:
                _m._push_adj_left_first(eng, opp_side, t)
            else:
                _mill_opponent(eng, opp_side, 1)
                if u.deff > 0:
                    u._mon_temp_ev = max(getattr(u, "_mon_temp_ev", 0), int(op.get("ev", 25)))

    elif k == "tr_un_537_infernal_ossuary_breath":
        for eu in _m._sort_strongest(_m._living(eng, opp_side))[:2]:
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, int(op.get("v1", 8)), source_side=side, killer_unit=u, is_aoe=True)
                if eu.deff > 0:
                    _m._apply_burn(eng, opp_side, eu, 4, int(op.get("dur", 2)), side)

    elif k == "tr_un_537_ashen_grand_resurrection":
        if k not in getattr(u, "_mon_match", set()) and _can_resurrect_undead(eng, side, exclude_cid=537, max_tier=4):
            if _resurrect_grave_undead(eng, side, exclude_cid=537, max_tier=4, def_pct=int(op.get("pct", 70)), temp_atk=int(op.get("atk", 3))) is not None:
                _m._once_match(u, k)
                _record_once_match(eng, side, u, k)

    elif k == "tr_un_861_grave_storm_overload":
        aoe_d = int(op.get("v1", 5)) + min(int(op.get("cap", 6)), _grave_monsters_count(eng, opp_side))
        for eu in list(_m._living(eng, opp_side)):
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, aoe_d, source_side=side, killer_unit=u, is_aoe=True)
        st = _m._strongest([e for e in _m._living(eng, opp_side) if not e.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, e)])
        if st is not None:
            eng._apply_status(opp_side, st, "disarm", int(op.get("dur", 1)), source_side=side)
        eng.players[opp_side].locked_mana_next = min(3, eng.players[opp_side].locked_mana_next + 1)
        _mill_opponent(eng, opp_side, 1)

    elif k == "tr_un_1274_bone_cyclone_mill":
        t = pick_enemy()
        if t is not None and not eng.done:
            eng._damage_unit(opp_side, t, int(op.get("v1", 9)), source_side=side, killer_unit=u)
            _mill_opponent(eng, opp_side, int(op.get("mill", 2)))
            if t.deff > 0:
                _m._push_adj_left_first(eng, opp_side, t)

    elif k == "tr_un_1274_empty_crypt_verdict":
        t = pick_enemy()
        if t is not None and not eng.done:
            eng._damage_unit(opp_side, t, int(op.get("v1", 12)), source_side=side, killer_unit=u)
        fd = min(int(op.get("cap", 8)), _grave_monsters_count(eng, opp_side) * 2)
        if fd > 0 and not eng.done:
            eng._damage_commander(opp_side, fd, source_side=side)

    elif k == "tr_un_1464_sanguine_sand_rend":
        t = pick_enemy()
        if t is not None and not eng.done:
            d = int(op.get("v2", 15)) if (_m._is_wounded(t) or t.bleed_turns > 0) else int(op.get("v1", 11))
            eng._damage_unit(opp_side, t, d, source_side=side, killer_unit=u)
            if t.deff > 0 and not t.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, t):
                eng._apply_status(opp_side, t, "anti_heal", int(op.get("dur", 2)), source_side=side)
        eng._heal_commander_with_hooks(side, int(op.get("hp", 5)))

    elif k == "tr_un_1464_eclipse_of_tombs":
        for eu in list(_m._living(eng, opp_side)):
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, int(op.get("v1", 10)), source_side=side, killer_unit=u, is_aoe=True)
        for eu in _m._sort_strongest([e for e in _m._living(eng, opp_side) if not e.is_barrier])[:2]:
            _m._apply_bleed(eng, opp_side, eu, int(op.get("dur", 3)), side)
        drn = min(int(op.get("cap", 6)), _both_graves_monsters_count(eng))
        if drn > 0 and not eng.done:
            eng._damage_commander(opp_side, drn, source_side=side)
            eng._heal_commander_with_hooks(side, drn)

    # =================================================================
    # MAGES TRIBE-PATH ACTIVE SKILLS (tr_ma_*)
    # =================================================================
    elif k == "tr_ma_794_shaman_spell_spark":
        t = pick_enemy()
        if t is not None and not eng.done:
            cast_sp = eng.players[side].spells_played_turn >= 1
            eng._damage_unit(opp_side, t, int(op.get("v2", 7)) if cast_sp else int(op.get("v1", 4)), source_side=side, killer_unit=u)
            if cast_sp and t.deff > 0 and not t.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, t):
                eng._apply_status(opp_side, t, "disarm", int(op.get("dur", 1)), source_side=side)

    elif k == "tr_ma_1211_prism_spell_polish":
        _tutor_first_spell(eng, side)
        eng._heal_commander_with_hooks(side, int(op.get("hp", 3)))

    elif k == "tr_ma_1303_oracle_wind_gale":
        t = pick_enemy()
        if t is not None and not eng.done:
            eng._damage_unit(opp_side, t, int(op.get("v1", 4)), source_side=side, killer_unit=u)
            if t.deff > 0:
                _m._push_adj_left_first(eng, opp_side, t)
        if len(eng.players[side].hand) >= 4 and not eng.done:
            eng._damage_commander(opp_side, int(op.get("face", 3)), source_side=side)
            u._mon_temp_ev = max(getattr(u, "_mon_temp_ev", 0), int(op.get("ev", 20)))

    elif k == "tr_ma_1393_astral_spell_pilfer":
        if not _copy_enemy_spell(eng, side, opp_side, source="deck", max_tier=3, cheapest=True, disc=0):
            st = _m._strongest(_m._living(eng, opp_side))
            if st is not None and not eng.done:
                eng._damage_unit(opp_side, st, int(op.get("v1", 4)), source_side=side, killer_unit=u)
                if st.deff > 0 and not st.is_barrier and not st.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, st):
                    eng._apply_status(opp_side, st, "blind", int(op.get("dur", 1)), source_side=side)

    elif k == "tr_ma_772_voltaic_lich_lance":
        t = pick_enemy()
        if t is not None and not eng.done:
            d = int(op.get("v2", 9)) if eng.players[side].spells_played_turn >= 1 else int(op.get("v1", 6))
            eng._damage_unit(opp_side, t, d, source_side=side, killer_unit=u)

    elif k == "tr_ma_897_frost_vial_ambush":
        t = pick_enemy()
        if t is not None and not eng.done:
            eng._damage_unit(opp_side, t, int(op.get("v1", 4)), source_side=side, killer_unit=u)
            if t.deff > 0 and not t.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, t):
                eng._apply_status(opp_side, t, "weaken", int(op.get("v2", 3)), source_side=side)
        if u.deff > 0:
            u.stealth = True; u.stealth_turns = max(u.stealth_turns, 2)

    elif k == "tr_ma_897_rune_shatter_burst":
        t = pick_enemy()
        if t is not None and not eng.done:
            cond = _m._is_weakened(t) or t.frozen > 0
            eng._damage_unit(opp_side, t, int(op.get("v2", 10)) if cond else int(op.get("v1", 6)), source_side=side, killer_unit=u)
            if cond and t.deff > 0 and not t.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, t):
                eng._apply_status(opp_side, t, "freeze", int(op.get("dur", 1)), source_side=side)

    elif k == "tr_ma_1015_earthen_circle_lock":
        _m._restore_def(eng, side, u, int(op.get("v1", 6)))
        _m._lock_leftmost_empty_lane(eng, opp_side, int(op.get("dur", 1)))

    elif k == "tr_ma_1139_stolen_formula_copy":
        if not _copy_enemy_spell(eng, side, opp_side, source="grave", max_tier=3, cheapest=False, disc=0):
            st = _m._strongest(_m._living(eng, opp_side))
            if st is not None and not eng.done:
                eng._damage_unit(opp_side, st, int(op.get("v1", 6)), source_side=side, killer_unit=u)
            eng.players[opp_side].locked_mana_next = min(3, eng.players[opp_side].locked_mana_next + 1)

    elif k == "tr_ma_1291_zephyr_spell_tutor":
        _tutor_first_spell(eng, side)
        tgt = _m._strongest(_living_mages(eng, side, exclude=u)) or u
        tgt.temp_atk_buff += int(op.get("atk", 2))

    elif k == "tr_ma_1291_druid_gale_veil":
        u._mon_temp_ev = max(getattr(u, "_mon_temp_ev", 0), int(op.get("ev", 25)))
        _m._apply_temp_def(u, int(op.get("v1", 3)))
        wk_m = _m._weakest(_living_mages(eng, side, exclude=u))
        if wk_m is not None:
            wk_m._mon_temp_ev = max(getattr(wk_m, "_mon_temp_ev", 0), int(op.get("ev", 25)))
            _m._apply_temp_def(wk_m, int(op.get("v1", 3)))
        if len(eng.players[side].hand) >= 4:
            st = _m._strongest(_m._living(eng, opp_side))
            if st is not None:
                _m._push_adj_left_first(eng, opp_side, st)

    elif k == "tr_ma_1429_sand_shaman_ritual":
        eng._draw_card(side, check_deckout=False)
        st = _m._strongest([e for e in _m._living(eng, opp_side) if not e.is_barrier])
        if st is not None:
            _m._apply_bleed(eng, opp_side, st, int(op.get("dur", 3)), side)
        if eng.players[side].spells_played_turn >= 1:
            eng._heal_commander_with_hooks(side, int(op.get("hp", 4)))

    elif k == "tr_ma_731_grimoire_thorn_burst":
        t = pick_enemy()
        if t is not None and not eng.done:
            d = int(op.get("v2", 10)) if (t.poison > 0 or t.rooted > 0) else int(op.get("v1", 7))
            eng._damage_unit(opp_side, t, d, source_side=side, killer_unit=u)
            if t.deff > 0 and not t.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, t):
                eng._apply_status(opp_side, t, "root", int(op.get("dur", 1)), source_side=side)

    elif k == "tr_ma_1195_starlight_ward_beam":
        st = _m._strongest([e for e in _m._living(eng, opp_side) if not e.is_barrier and not e.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, e)])
        if st is not None:
            eng._apply_status(opp_side, st, "blind", int(op.get("dur", 1)), source_side=side)
        tgt = _m._strongest(_living_mages(eng, side, exclude=u)) or u
        tgt.spell_immune_temp_turns = max(getattr(tgt, "spell_immune_temp_turns", 0), 1)
        _m._apply_temp_def(tgt, int(op.get("v1", 4)))

    elif k == "tr_ma_1235_sanctum_spell_reclaim":
        if k not in getattr(u, "_mon_match", set()) and _reclaim_grave_spell(eng, side, max_tier=3, cheapest=False):
            _m._once_match(u, k)
            w = [x for x in _living_mages(eng, side) if _m._is_wounded(x)]
            if w:
                _m._restore_def(eng, side, _m._weakest(w), int(op.get("v1", 5)))

    elif k == "tr_ma_1246_grimoire_solar_judgment":
        t = pick_enemy()
        if t is not None and not eng.done:
            eng._damage_unit(opp_side, t, int(op.get("v1", 8)), source_side=side, killer_unit=u)
            if t.deff > 0:
                _m._strip_one_positive_buff(t)
            else:
                eng._draw_card(side, check_deckout=False)

    elif k == "tr_ma_1394_hourglass_portal_shift":
        _tutor_first_spell(eng, side)
        st = _m._strongest([e for e in _m._living(eng, opp_side) if not e.is_barrier])
        if st is not None:
            _m._apply_bleed(eng, opp_side, st, int(op.get("dur", 3)), side)

    elif k == "tr_ma_1394_chrono_sand_warp":
        cands = [e for e in _m._living(eng, opp_side) if e.tier <= 3 and not e.is_barrier and e.rooted <= 0]
        bounced = False
        if cands:
            cands.sort(key=lambda x: (x.tier, x.atk + x.deff, x.card_id))
            bounced = _m._bounce_enemy(eng, side, opp_side, cands[0])
        if not bounced and not eng.done:
            st = _m._strongest(_m._living(eng, opp_side))
            if st is not None:
                eng._damage_unit(opp_side, st, int(op.get("v1", 7)), source_side=side, killer_unit=u)
                if st.deff > 0 and not st.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, st):
                    eng._apply_status(opp_side, st, "skill_lock", int(op.get("dur", 1)), source_side=side)

    elif k == "tr_ma_930_glacial_mana_snare":
        t = pick_enemy()
        if t is not None and not eng.done:
            was_wk = _m._is_weakened(t)
            eng._damage_unit(opp_side, t, int(op.get("v1", 7)), source_side=side, killer_unit=u)
            if t.deff > 0:
                if was_wk:
                    if not t.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, t):
                        eng._apply_status(opp_side, t, "freeze", int(op.get("dur", 1)), source_side=side)
                else:
                    if not t.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, t):
                        eng._apply_status(opp_side, t, "weaken", int(op.get("v2", 3)), source_side=side)
                    eng.players[opp_side].locked_mana_next = min(3, eng.players[opp_side].locked_mana_next + 1)

    elif k == "tr_ma_930_winter_spell_heist":
        if not _copy_enemy_spell(eng, side, opp_side, source="grave_then_deck", max_tier=4, cheapest=False, disc=int(op.get("disc", 1))):
            for eu in list(_m._living(eng, opp_side)):
                if eu.deff > 0 and not eng.done:
                    eng._damage_unit(opp_side, eu, int(op.get("v1", 6)), source_side=side, killer_unit=u, is_aoe=True)

    elif k == "tr_ma_1020_runic_quake_seal":
        t = pick_enemy()
        if t is not None and not eng.done:
            d = int(op.get("v2", 11)) if (t.is_barrier or t.taunt) else int(op.get("v1", 8))
            eng._damage_unit(opp_side, t, d, source_side=side, killer_unit=u)
            if t.deff > 0 and not t.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, t):
                eng._apply_status(opp_side, t, "root", int(op.get("dur", 1)), source_side=side)

    elif k == "tr_ma_1020_grimoire_monolith_surge":
        for eu in _m._sort_strongest(_m._living(eng, opp_side))[:2]:
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, int(op.get("v1", 7)), source_side=side, killer_unit=u, is_aoe=True)
        _m._lock_leftmost_empty_lane(eng, opp_side, int(op.get("dur", 1)))
        if eng.players[side].spells_played_turn >= 1:
            for mg in _living_mages(eng, side):
                _m._apply_temp_def(mg, int(op.get("v2", 4)))

    elif k == "tr_ma_1045_astral_gravity_pin":
        for eu in _m._sort_strongest([e for e in _m._living(eng, opp_side) if not e.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, e)])[:2]:
            eng._apply_status(opp_side, eu, "root", int(op.get("dur", 1)), source_side=side)
        st = _m._strongest([e for e in _m._living(eng, opp_side) if not e.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, e)])
        if st is not None:
            eng._apply_status(opp_side, st, "weaken", int(op.get("v1", 3)), source_side=side)
        if int(getattr(eng.players[opp_side], "_tr_ma_last_turn_spells", 0)) >= 1 and not eng.done:
            eng._damage_commander(opp_side, int(op.get("face", 5)), source_side=side)

    elif k == "tr_ma_1063_lithic_spell_reclaim":
        if k not in getattr(u, "_mon_match", set()) and _reclaim_grave_spell(eng, side, max_tier=4, cheapest=False):
            _m._once_match(u, k)
            for mg in _living_mages(eng, side):
                _m._apply_temp_def(mg, int(op.get("v1", 3)))

    elif k == "tr_ma_1247_chrono_light_lance":
        t = pick_enemy()
        if t is not None and not eng.done:
            d = int(op.get("v1", 8)) + min(int(op.get("cap", 5)), len(eng.players[side].hand))
            eng._damage_unit(opp_side, t, d, source_side=side, killer_unit=u)
            if t.deff > 0:
                if not t.is_barrier and not t.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, t):
                    eng._apply_status(opp_side, t, "blind", int(op.get("dur", 1)), source_side=side)
            else:
                _tutor_first_spell(eng, side)

    elif k == "tr_ma_818_rift_lightning_lance":
        t = pick_enemy()
        if t is not None and not eng.done:
            d = int(op.get("v2", 13)) if eng.players[side].spells_played_turn >= 1 else int(op.get("v1", 9))
            eng._damage_unit(opp_side, t, d, source_side=side, killer_unit=u)
            if t.deff > 0 and not t.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, t):
                eng._apply_status(opp_side, t, "skill_lock", int(op.get("dur", 1)), source_side=side)

    elif k == "tr_ma_910_winter_tome_tutor":
        _tutor_first_spell(eng, side)
        for eu in _m._sort_strongest([e for e in _m._living(eng, opp_side) if not e.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, e)])[:2]:
            eng._apply_status(opp_side, eu, "weaken", int(op.get("v1", 3)), source_side=side)

    elif k == "tr_ma_910_runic_glacier_burst":
        surv = []
        for eu in _m._sort_strongest(_m._living(eng, opp_side))[:2]:
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, int(op.get("v1", 8)), source_side=side, killer_unit=u, is_aoe=True)
                if eu.deff > 0:
                    surv.append(eu)
        st = _m._strongest([e for e in surv if not e.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, e)])
        if st is not None:
            eng._apply_status(opp_side, st, "freeze", int(op.get("dur", 1)), source_side=side)

    elif k == "tr_ma_1048_archmage_tectonic_seal":
        for eu in _m._sort_strongest(_m._living(eng, opp_side))[:2]:
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, int(op.get("v1", 8)), source_side=side, killer_unit=u, is_aoe=True)
                if eu.deff > 0 and not eu.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, eu):
                    eng._apply_status(opp_side, eu, "root", int(op.get("dur", 1)), source_side=side)
        _m._apply_temp_def(u, int(op.get("v2", 5)))

    elif k == "tr_ma_1308_spectral_gale_push":
        t = pick_enemy()
        if t is not None and not eng.done:
            eng._damage_unit(opp_side, t, int(op.get("v1", 7)), source_side=side, killer_unit=u)
            pushed = (t.deff > 0 and _m._push_adj_left_first(eng, opp_side, t))
            if not pushed and u.deff > 0:
                _m._apply_temp_def(u, int(op.get("v2", 5)))
                u._mon_temp_ev = max(getattr(u, "_mon_temp_ev", 0), int(op.get("ev", 20)))

    elif k == "tr_ma_1308_lich_tempest_ward":
        for eu in list(_m._living(eng, opp_side)):
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, int(op.get("v1", 7)), source_side=side, killer_unit=u, is_aoe=True)
        for mg in _living_mages(eng, side, exclude=u):
            _m._apply_temp_def(mg, int(op.get("v2", 4)))

    elif k == "tr_ma_953_temporal_blizzard_stop":
        for eu in list(_m._living(eng, opp_side)):
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, int(op.get("v1", 6)), source_side=side, killer_unit=u, is_aoe=True)
        st = _m._strongest([e for e in _m._living(eng, opp_side) if not e.status_immune and not _m.mon_has_adj_status_immune(eng, opp_side, e)])
        if st is not None:
            eng._apply_status(opp_side, st, "freeze", int(op.get("dur", 1)), source_side=side)
        eng.players[opp_side].locked_mana_next = min(3, eng.players[opp_side].locked_mana_next + 1)

    elif k == "tr_ma_1148_royal_spell_theft":
        if not _copy_enemy_spell(eng, side, opp_side, source="grave_then_deck", max_tier=5, cheapest=False, disc=int(op.get("disc", 1))):
            st = _m._strongest(_m._living(eng, opp_side))
            if st is not None and not eng.done:
                eng._damage_unit(opp_side, st, int(op.get("v1", 10)), source_side=side, killer_unit=u)
                if st.deff > 0:
                    _m._apply_vulnerable(eng, opp_side, st, 1)

    elif k == "tr_ma_1148_conclave_shadow_exec":
        t = pick_enemy()
        if t is not None and not eng.done:
            d = int(op.get("v2", 16)) if _has_any_debuff(t) else int(op.get("v1", 12))
            eng._damage_unit(opp_side, t, d, source_side=side, killer_unit=u)
            if t.deff <= 0 and not eng.done:
                if u.deff > 0:
                    u.stealth = True; u.stealth_turns = max(u.stealth_turns, 2)
                eng._damage_commander(opp_side, int(op.get("face", 5)), source_side=side)

    elif k == "tr_ma_1330_archmage_gale_tutor":
        _tutor_first_spell(eng, side)
        st = _m._strongest(_m._living(eng, opp_side))
        if st is not None:
            _m._push_adj_left_first(eng, opp_side, st)

    elif k == "tr_ma_1330_celestial_spell_reclaim":
        if k not in getattr(u, "_mon_match", set()) and _reclaim_grave_spell(eng, side, max_tier=5, cheapest=False):
            _m._once_match(u, k)
            eng.players[side].mana = min(10, eng.players[side].mana + int(op.get("mana", 2)))

    elif k == "tr_ma_661_arcane_tsunami_draw":
        t = pick_enemy()
        if t is not None and not eng.done:
            d = int(op.get("v1", 9)) + min(int(op.get("cap", 6)), len(eng.players[side].hand))
            eng._damage_unit(opp_side, t, d, source_side=side, killer_unit=u)
            if t.deff <= 0:
                eng.players[side].mana = min(10, eng.players[side].mana + int(op.get("mana", 2)))

    elif k == "tr_ma_661_grand_archive_deluge":
        # Exact locked order: 1) Bounce weakest eligible T1-T4 -> 2) 10 AoE to remaining -> 3) 5 direct face dmg
        cands = [e for e in _m._living(eng, opp_side) if e.tier <= 4 and not e.is_barrier and e.rooted <= 0]
        bounced = False
        if cands:
            cands.sort(key=lambda x: (x.tier, x.atk + x.deff, x.card_id))
            bounced = _m._bounce_enemy(eng, side, opp_side, cands[0])
        if not bounced:
            eng.players[opp_side].locked_mana_next = min(3, eng.players[opp_side].locked_mana_next + 2)
        for eu in list(_m._living(eng, opp_side)):
            if eu.deff > 0 and not eng.done:
                eng._damage_unit(opp_side, eu, int(op.get("v1", 10)), source_side=side, killer_unit=u, is_aoe=True)
        if not eng.done:
            eng._damage_commander(opp_side, int(op.get("face", 5)), source_side=side)
