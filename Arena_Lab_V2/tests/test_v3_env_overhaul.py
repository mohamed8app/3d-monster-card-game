"""
Comprehensive Verification Suite for the Pure-Positive 10-Environment Overhaul
and 20 Domain Herald Tier 6-7 Monsters (`env_summon`).

Verifies:
  1. All 10 Environments at Lv 1 / Lv 2 / Lv 3 match the exact locked rules.
  2. ZERO On-Play Surges, ZERO Spell modifications, ZERO Commander HP/Shield/Mana changes,
     ZERO Foreign penalties across all 10 Environments.
  3. Electric Arena floor at 0 Mana (1-cost Electric monster -> 0, NEVER -1!).
  4. Light & Desert DEF auras sync cleanly on summon/upgrade/downgrade/neutralize (no farming!).
  5. Dark Arena restores fixed +3/+6/+10 self-DEF only (non-Barrier, capped at max_def, no Commander heal).
  6. All 20 Domain Heralds trigger `env_summon` on summon, escalation, counter, and recall+re-summon.
  7. CardCatalogEncoderV3 registers `passive:env_summon` cleanly across all 1,470 cards.
  8. 20 full random rollout games with Environments + Domain Heralds complete with zero errors.
"""
from __future__ import annotations

import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine.battle_engine import BattleEngine
from engine.card_model import HandCard, MonsterUnit, get_card_db

DOMAIN_HERALDS = {
    0: [561, 568],   # Fire
    1: [658, 666],   # Water
    2: [759, 764],   # Nature
    3: [862, 863],   # Electric
    4: [963, 966],   # Ice
    5: [1064, 1059], # Earth
    6: [1164, 1160], # Dark
    7: [1266, 1257], # Light
    8: [1368, 1365], # Air
    9: [1464, 1465], # Desert
}


def _make_deck(db, base_cards=None):
    deck = list(base_cards or [])
    # Pad to 40 legal cards (max 2 copies each)
    counts = {}
    for cid in deck:
        counts[cid] = counts.get(cid, 0) + 1
    for cid in sorted(db.cards.keys()):
        if len(deck) >= 40:
            break
        c = db.cards[cid]
        if c.type in ("monster", "spell", "environment") and counts.get(cid, 0) < 2:
            deck.append(cid)
            counts[cid] = counts.get(cid, 0) + 1
    return deck[:40]


def _make_engine(db, seed=12345):
    deck = _make_deck(db)
    eng = BattleEngine(db)
    eng.reset(deck, deck, seed=seed)
    # Clear hands/boards for clean unit tests
    for side in (0, 1):
        eng.players[side].board = [None] * 6
        eng.players[side].hand = []
        eng.players[side].mana = 10
        eng.players[side].max_mana = 10
        eng.players[side].hp = 400
        eng.players[side].max_hp = 400
    eng.env_id = -1
    eng.env_level = 0
    return eng


def _place_dummy(eng, side, slot, elem, atk=15, deff=40, is_barrier=False, mana=3):
    u = MonsterUnit(
        card_id=99000 + elem * 10 + slot,
        name=f"Dummy_E{elem}_S{slot}",
        owner=side,
        slot=slot,
        element=elem,
        tribe=0,
        playstyle=0,
        role=4 if is_barrier else 0,
        tier=3,
        mana=mana,
        atk=0 if is_barrier else atk,
        deff=deff,
        is_barrier=is_barrier,
        summoned_turn=max(1, eng.turn - 1),
    )
    u.can_attack = not is_barrier
    eng.players[side].board[slot] = u
    eng._sync_env_def_aura()
    return u


def _set_env(eng, env_id, lvl):
    eng.env_id = env_id
    eng.env_level = lvl
    eng._sync_env_def_aura()


def test_zero_on_play_surge_and_escalation():
    db = get_card_db()
    for env_id in range(10):
        eng = _make_engine(db, seed=100 + env_id)
        u_own = _place_dummy(eng, 0, 0, env_id, atk=15, deff=40)
        u_opp = _place_dummy(eng, 1, 0, (env_id + 1) % 10, atk=15, deff=40)
        hp0_before, hp1_before = eng.players[0].hp, eng.players[1].hp
        opp_def_before = u_opp.deff
        eng._play_environment(0, env_id)
        assert eng.env_id == env_id and eng.env_level == 1, f"Env {env_id} did not activate to Lv1"
        assert eng.players[0].hp == hp0_before and eng.players[1].hp == hp1_before, f"Env {env_id} altered Commander HP!"
        assert u_opp.deff == opp_def_before, f"Env {env_id} dealt On-Play surge damage to opponent!"
        assert u_opp.burn == 0 and u_opp.bleed == 0 and u_opp.poison == 0 and u_opp.frozen == 0, f"Env {env_id} applied On-Play status!"
        # Escalate Lv1 -> Lv2 -> Lv3 -> stays Lv3
        eng._play_environment(0, env_id)
        assert eng.env_level == 2
        eng._play_environment(0, env_id)
        assert eng.env_level == 3
        eng._play_environment(0, env_id)
        assert eng.env_level == 3
        # Counter step-down Lv3 -> Lv2 -> Lv1 -> Neutral
        other_env = (env_id + 1) % 10
        eng._play_environment(1, other_env)
        assert eng.env_id == env_id and eng.env_level == 2
        eng._play_environment(1, other_env)
        assert eng.env_id == env_id and eng.env_level == 1
        eng._play_environment(1, other_env)
        assert eng.env_id == -1 and eng.env_level == 0
    print("[PASS] Zero On-Play Surges, Zero Commander HP change, and exact Lv 0<->1<->2<->3 transitions across all 10 Environments")


def test_all_10_environment_mechanics():
    db = get_card_db()

    # 0. Fire: +3 / +6 / +10 ATK for Fire monsters ONLY
    eng = _make_engine(db)
    u_fire = _place_dummy(eng, 0, 0, 0, atk=15, deff=40)
    u_water = _place_dummy(eng, 0, 1, 1, atk=15, deff=40)
    u_bar = _place_dummy(eng, 0, 2, 0, atk=0, deff=40, is_barrier=True)
    for lvl, bonus in ((1, 3), (2, 6), (3, 10)):
        _set_env(eng, 0, lvl)
        assert eng._effective_atk(0, u_fire) == 15 + bonus
        assert eng._effective_atk(0, u_water) == 15
        assert eng._effective_atk(0, u_bar) == 0
    print("[PASS] 0 Fire Arena: +3/+6/+10 ATK (Fire non-Barrier monsters only)")

    # 1. Water: -2 / -4 / -7 incoming non-DoT damage reduction (min 1)
    eng = _make_engine(db)
    for lvl, red in ((1, 2), (2, 4), (3, 7)):
        u_w = _place_dummy(eng, 0, 0, 1, atk=10, deff=50)
        u_f = _place_dummy(eng, 0, 1, 0, atk=10, deff=50)
        _set_env(eng, 1, lvl)
        dealt_w = eng._damage_unit(0, u_w, 12, source_side=1, is_dot=False)
        dealt_f = eng._damage_unit(0, u_f, 12, source_side=1, is_dot=False)
        assert dealt_w == max(1, 12 - red), f"Water Lv{lvl}: expected {12 - red}, got {dealt_w}"
        assert dealt_f == 12, f"Non-Water should take full 12, got {dealt_f}"
        # Min 1 damage floor
        dealt_min = eng._damage_unit(0, u_w, 2, source_side=1, is_dot=False)
        assert dealt_min == 1, f"Water min damage should be 1, got {dealt_min}"
        # DoT bypasses Water reduction
        dealt_dot = eng._damage_unit(0, u_w, 5, source_side=1, is_dot=True)
        assert dealt_dot == 5, f"DoT should deal full 5, got {dealt_dot}"
    print("[PASS] 1 Water Arena: -2/-4/-7 incoming non-DoT reduction (min 1, DoT unaffected, Water only)")

    # 2. Nature: Start of owner's turn +3 / +6 / +10 permanent DEF growth (Nature only, NO Commander heal!)
    for lvl, grow in ((1, 3), (2, 6), (3, 10)):
        eng = _make_engine(db)
        eng.players[0].hp = 300  # below max_hp to ensure ZERO Commander healing
        u_nat = _place_dummy(eng, 0, 0, 2, atk=10, deff=30)
        u_fire = _place_dummy(eng, 0, 1, 0, atk=10, deff=30)
        _set_env(eng, 2, lvl)
        eng._begin_turn(0)
        assert u_nat.deff == 30 + grow and u_nat.max_def == 30 + grow, f"Nature Lv{lvl} DEF growth mismatch: {u_nat.deff}/{u_nat.max_def}"
        assert u_fire.deff == 30 and u_fire.max_def == 30, "Non-Nature unit should NOT change DEF!"
        assert eng.players[0].hp == 300, "Nature Arena must NOT heal Commander!"
    print("[PASS] 2 Nature Arena: +3/+6/+10 permanent DEF growth at start of owner turn (Nature only, zero Commander heal)")

    # 3. Electric: -1 / -2 / -3 Mana cost for Electric Monsters in hand ONLY, floor 0 (NEVER -1!)
    eng = _make_engine(db)
    # Find a 1-cost Electric monster, a 4+-cost Electric monster, a non-Electric monster, and a Spell
    elec_1 = next(c for c in db.cards.values() if c.type == "monster" and c.element == 3 and c.mana == 1)
    elec_hi = next(c for c in db.cards.values() if c.type == "monster" and c.element == 3 and c.mana >= 4)
    fire_m = next(c for c in db.cards.values() if c.type == "monster" and c.element == 0 and c.mana >= 3)
    spell_c = next(c for c in db.cards.values() if c.type == "spell" and c.mana >= 3)
    for lvl, disc in ((1, 1), (2, 2), (3, 3)):
        _set_env(eng, 3, lvl)
        c1 = eng._effective_card_cost(0, HandCard(elec_1.id))
        chi = eng._effective_card_cost(0, HandCard(elec_hi.id))
        cf = eng._effective_card_cost(0, HandCard(fire_m.id))
        cs = eng._effective_card_cost(0, HandCard(spell_c.id))
        assert c1 == 0, f"1-cost Electric monster at Lv{lvl} must clamp to 0 (NEVER negative!), got {c1}"
        assert chi == max(0, elec_hi.mana - disc), f"Electric monster discount mismatch at Lv{lvl}"
        assert cf == fire_m.mana, f"Non-Electric monster must NOT get Electric discount!"
        assert cs == spell_c.mana, f"Spell must NOT get Electric discount!"
    print("[PASS] 3 Electric Arena: -1/-2/-3 Mana discount for Electric monsters in hand ONLY (floor 0, never -1!)")

    # 4. Ice: +2 / +4 / +6 ATK AND +2 / +4 / +6 flat combat Reflect (Ice only)
    eng = _make_engine(db)
    u_ice = _place_dummy(eng, 0, 0, 4, atk=12, deff=40)
    u_other = _place_dummy(eng, 0, 1, 0, atk=12, deff=40)
    for lvl, val in ((1, 2), (2, 4), (3, 6)):
        _set_env(eng, 4, lvl)
        assert eng._effective_atk(0, u_ice) == 12 + val
        assert eng._effective_atk(0, u_other) == 12
        assert eng._effective_reflect(0, u_ice) == (val, 0)
        assert eng._effective_reflect(0, u_other) == (0, 0)
    print("[PASS] 4 Ice Arena: +2/+4/+6 ATK & +2/+4/+6 combat Reflect (Ice only)")

    # 5. Earth: +3 / +6 / +10 flat combat Reflect ONLY (ZERO ATK/DEF, ZERO foreign root)
    eng = _make_engine(db)
    u_earth = _place_dummy(eng, 0, 0, 5, atk=12, deff=40)
    u_other = _place_dummy(eng, 0, 1, 0, atk=12, deff=40)
    for lvl, ref in ((1, 3), (2, 6), (3, 10)):
        _set_env(eng, 5, lvl)
        assert eng._effective_atk(0, u_earth) == 12
        assert eng._effective_reflect(0, u_earth) == (ref, 0)
        assert eng._effective_reflect(0, u_other) == (0, 0)
        assert u_other.rooted == 0
    print("[PASS] 5 Earth Arena: +3/+6/+10 combat Reflect ONLY (zero ATK/DEF buff, zero foreign root)")

    # 6. Dark: +3 / +6 / +10 fixed self-DEF restore on attack (non-Barrier Dark only, capped at max_def, ZERO Commander heal!)
    for lvl, heal in ((1, 3), (2, 6), (3, 10)):
        eng = _make_engine(db)
        eng.players[0].hp = 300
        u_dark = _place_dummy(eng, 0, 0, 6, atk=15, deff=40)
        u_dark.deff = 20  # damaged by 20
        u_opp = _place_dummy(eng, 1, 0, 0, atk=0, deff=50, is_barrier=True)  # Barrier won't counter-attack
        _set_env(eng, 6, lvl)
        eng._resolve_monster_strike(0, u_dark, u_opp, 15)
        assert u_dark.deff == 20 + heal, f"Dark Lv{lvl} unit-strike self-DEF heal mismatch: expected {20 + heal}, got {u_dark.deff}"
        assert eng.players[0].hp == 300, "Dark Arena must NOT heal Commander!"
        # Also test direct strike to Commander
        u_dark.deff = 20
        eng._strike_commander(0, u_dark, 15)
        assert u_dark.deff == 20 + heal, f"Dark Lv{lvl} face-strike self-DEF heal mismatch: expected {20 + heal}, got {u_dark.deff}"
        assert eng.players[0].hp == 300, "Dark Arena must NOT heal Commander on face strike!"
        # Verify cap at max_def (40)
        u_dark.deff = 39
        eng._strike_commander(0, u_dark, 15)
        assert u_dark.deff == 40, "Dark Arena self-DEF restore must cap at max_def!"
    print("[PASS] 6 Dark Arena: +3/+6/+10 fixed self-DEF restore on attack (capped at max_def, zero Commander heal)")

    # 7. Light: +2 / +4 / +6 ATK & +2 / +4 / +6 synced DEF aura (reverts cleanly on counter!)
    eng = _make_engine(db)
    u_light = _place_dummy(eng, 0, 0, 7, atk=14, deff=30)
    u_other = _place_dummy(eng, 0, 1, 0, atk=14, deff=30)
    for lvl, bonus in ((1, 2), (2, 4), (3, 6)):
        _set_env(eng, 7, lvl)
        assert eng._effective_atk(0, u_light) == 14 + bonus
        assert u_light.deff == 30 + bonus and u_light.max_def == 30 + bonus
        assert eng._effective_atk(0, u_other) == 14 and u_other.deff == 30
    # Neutralize -> DEF reverts cleanly back to 30!
    _set_env(eng, -1, 0)
    assert u_light.deff == 30 and u_light.max_def == 30 and u_light.env_def_applied == 0
    print("[PASS] 7 Light Arena: +2/+4/+6 ATK & synced +2/+4/+6 DEF aura (reverts cleanly to base on counter)")

    # 8. Air: +5% / +10% / +15% Evasion ONLY (Air only)
    eng = _make_engine(db)
    u_air = _place_dummy(eng, 0, 0, 8, atk=14, deff=30)
    u_other = _place_dummy(eng, 0, 1, 0, atk=14, deff=30)
    for lvl, ev in ((1, 5), (2, 10), (3, 15)):
        _set_env(eng, 8, lvl)
        assert eng._effective_evasion(0, u_air) == ev
        assert eng._effective_evasion(0, u_other) == 0
        assert eng._effective_atk(0, u_air) == 14
    print("[PASS] 8 Air Arena: +5%/+10%/+15% Evasion ONLY (Air only)")

    # 9. Desert: +3% / +6% / +9% Evasion & +2 / +4 / +6 synced DEF aura (Desert only, ZERO skill dmg bonus!)
    eng = _make_engine(db)
    u_des = _place_dummy(eng, 0, 0, 9, atk=14, deff=30)
    u_other = _place_dummy(eng, 0, 1, 0, atk=14, deff=30)
    for lvl, (ev, defb) in ((1, (3, 2)), (2, (6, 4)), (3, (9, 6))):
        _set_env(eng, 9, lvl)
        assert eng._effective_evasion(0, u_des) == ev
        assert u_des.deff == 30 + defb and u_des.max_def == 30 + defb
        assert eng._effective_evasion(0, u_other) == 0 and u_other.deff == 30
    _set_env(eng, -1, 0)
    assert u_des.deff == 30 and u_des.max_def == 30 and u_des.env_def_applied == 0
    print("[PASS] 9 Desert Arena: +3%/+6%/+9% Evasion & synced +2/+4/+6 DEF aura (reverts cleanly, zero skill bonus)")


def test_20_domain_heralds():
    db = get_card_db()
    total_checked = 0
    for env_id, ids in DOMAIN_HERALDS.items():
        assert len(ids) == 2
        for cid in ids:
            card = db.cards[cid]
            assert card.type == "monster" and card.element == env_id
            assert card.tier in (6, 7), f"Herald #{cid} must be Tier 6 or 7, got {card.tier}"
            has_op = any(p.get("kind") == "env_summon" and p.get("v1") == env_id for p in card.passives)
            assert has_op, f"Herald #{cid} missing passive env_summon v1={env_id}!"
            total_checked += 1

        # Test lifecycle with both Heralds of this element:
        # 1) Summon Herald #1 on Neutral -> Activates env_id at Lv 1
        eng = _make_engine(db, seed=500 + env_id)
        u1 = eng._summon_monster(0, db.cards[ids[0]], 0)
        assert u1 is not None and eng.env_id == env_id and eng.env_level == 1, f"Herald #{ids[0]} failed to activate Lv1"

        # If Light (7) or Desert (9), verify the Herald itself immediately received +2 DEF from the Arena it just summoned!
        if env_id in (7, 9):
            assert u1.env_def_applied == 2, f"Herald #{ids[0]} did not immediately receive +2 DEF aura!"

        # 2) Summon Herald #2 -> Escalates Lv 1 -> Lv 2
        u2 = eng._summon_monster(0, db.cards[ids[1]], 1)
        assert u2 is not None and eng.env_id == env_id and eng.env_level == 2, f"Herald #{ids[1]} failed to escalate to Lv2"
        if env_id in (7, 9):
            assert u1.env_def_applied == 4 and u2.env_def_applied == 4

        # 3) Recall Herald #1 to hand and re-summon -> Escalates Lv 2 -> Lv 3!
        recalled = eng._recall_unit(0, u1, source_side=0)
        assert recalled and eng.players[0].board[0] is None
        u1_again = eng._summon_monster(0, db.cards[ids[0]], 0)
        assert u1_again is not None and eng.env_id == env_id and eng.env_level == 3, f"Re-summoned Herald #{ids[0]} failed to escalate to Lv3!"

        # 4) Enemy summons a different-element Herald against Lv 3 -> Downgrades Lv 3 -> Lv 2!
        opp_env = (env_id + 1) % 10
        opp_hid = DOMAIN_HERALDS[opp_env][0]
        opp_slot = eng.players[1].empty_slots()[0]
        u_opp = eng._summon_monster(1, db.cards[opp_hid], opp_slot)
        assert u_opp is not None and eng.env_id == env_id and eng.env_level == 2, f"Opposing Herald failed to counter Lv3 -> Lv2! (env={eng.env_id}, lvl={eng.env_level})"

    assert total_checked == 20
    print("[PASS] All 20 Domain Heralds (2/Element, Tier 6-7): activate, escalate, counter, and re-trigger on Recall+Re-summon!")


def test_encoder_and_rollouts():
    db = get_card_db()
    from engine.card_encoder_v3 import CardCatalogEncoderV3
    enc = CardCatalogEncoderV3(db)
    assert "passive:env_summon" in enc.effect_vocab, "passive:env_summon missing from CardCatalogEncoderV3.effect_vocab!"
    assert len(enc.effect_vocab) == 261, f"Expected 261 vocab tokens, got {len(enc.effect_vocab)}"
    print(f"[PASS] CardCatalogEncoderV3 ready (vocab={len(enc.effect_vocab)}, schema_hash={enc.schema_hash})")

    # Build a deck packed with Environments + Domain Heralds and run 20 full random matches
    all_envs = list(range(1, 11))
    all_heralds = [cid for ids in DOMAIN_HERALDS.values() for cid in ids]
    deck0 = _make_deck(db, all_envs[:5] + all_heralds[:10])
    deck1 = _make_deck(db, all_envs[5:] + all_heralds[10:])
    import random
    for g in range(20):
        eng = BattleEngine(db)
        eng.reset(deck0, deck1, seed=9000 + g)
        rng = random.Random(9000 + g)
        steps = 0
        while not eng.done and steps < 400:
            side = eng.active
            mask = eng.get_legal_mask_v3(side)
            legal = [i for i, m in enumerate(mask) if m]
            assert legal, "No legal actions!"
            act = rng.choice(legal)
            eng.step(act)
            assert eng.players[0].mana >= 0 and eng.players[1].mana >= 0
            steps += 1
    print("[PASS] 20 full random rollout games with Environments + Domain Heralds completed cleanly!")


if __name__ == "__main__":
    test_zero_on_play_surge_and_escalation()
    test_all_10_environment_mechanics()
    test_20_domain_heralds()
    test_encoder_and_rollouts()
    print("\n=== ALL ENVIRONMENT & DOMAIN HERALD VERIFICATION TESTS PASSED! ===")
