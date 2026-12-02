# -*- coding: utf-8 -*-
"""
Exports the V2 1,470-Card Master Database (`data/__KEEP_CARDS_V2_1470_JSON__`) and trained AI settled decks
(`saved_models/*/settled_deck.json`) directly into the Unity Game Engine (`UnityGame/Assets/Resources/`).

Generates:
  1. `UnityGame/Assets/Resources/cards_10000.json` (All 1,470 cards with English descriptions & v2_ops_json)
  2. `UnityGame/Assets/Resources/champion_decks.json` & `UnityGame/champion_decks.json` (V2 40-card decks, max 2 copies)
"""

from __future__ import annotations

import json
import os
import struct
import sys
import time
from typing import Any, Dict, List

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

V2_JSON_PATH = os.path.join(ROOT_DIR, "data", "cards_v2_2270.json")
SAVED_MODELS_DIR = os.path.join(ROOT_DIR, "saved_models")
LOGS_ROSTER_PATH = os.path.join(ROOT_DIR, "logs", "roster_stats.json")

UNITY_DIR = os.path.abspath(os.path.join(ROOT_DIR, "..", "UnityGame"))
UNITY_RESOURCES_DIR = os.path.join(UNITY_DIR, "Assets", "Resources")
UNITY_BRAINS_DIR = os.path.join(UNITY_RESOURCES_DIR, "V2Brains")
UNITY_CARDS_JSON = os.path.join(UNITY_RESOURCES_DIR, "cards_10000.json")
UNITY_CHAMP_RES_JSON = os.path.join(UNITY_RESOURCES_DIR, "champion_decks.json")
UNITY_CHAMP_EXT_JSON = os.path.join(UNITY_DIR, "champion_decks.json")
UNITY_ROSTER42_RES_JSON = os.path.join(UNITY_RESOURCES_DIR, "v2_roster_42.json")
UNITY_ROSTER42_EXT_JSON = os.path.join(UNITY_DIR, "v2_roster_42.json")
UNITY_ROSTER41_RES_JSON = os.path.join(UNITY_RESOURCES_DIR, "v2_roster_41.json")
UNITY_ROSTER41_EXT_JSON = os.path.join(UNITY_DIR, "v2_roster_41.json")

TIER_TITLES = {
    0: "Tier 0 - Relic",
    1: "Tier 1 - Basic",
    2: "Tier 2 - Common",
    3: "Tier 3 - Tactical",
    4: "Tier 4 - Elite",
    5: "Tier 5 - Master",
    6: "Tier 6 - Mythic",
    7: "Tier 7 - Supreme",
}

ENV_DESCRIPTIONS = {
    0: "Shared Fire Arena (1 Mana | Permanent Shared Arena): All Monsters get +1/+2/+3 ATK. Fire Resonance (Fire Allies): +5/+8/+11 ATK, +3/+5/+7 On-Hit Burn, & On-Cast Scorch Surge!",
    1: "Shared Water Arena (1 Mana | Permanent Shared Arena): All Monsters heal +2/+3/+4 DEF/turn. Water Resonance (Water Allies): +4/+6/+9 ATK, +6/+10/+15 DEF Heal + Cleanse/turn, & On-Cast Tidal Surge!",
    2: "Shared Nature Arena (1 Mana | Permanent Shared Arena): Both Commanders heal +5/+8/+12 HP/turn. Nature Resonance (Nature Allies): +4/+6/+9 ATK, +5/+8/+12 DEF on summon, +10/+16/+24 HP/turn, & On-Cast Bloom Surge!",
    3: "Shared Electric Arena (1 Mana | Permanent Shared Arena): All Monsters get -1/-1/-2 Active Skill Cost. Electric Resonance (Electric Allies): +5/+8/+11 ATK, +1/+1/+2 Temp Mana/turn, & On-Cast Lightning Surge!",
    4: "Shared Ice Arena (1 Mana | Permanent Shared Arena): All Monsters take -1/-2/-3 Combat Damage. Ice Resonance (Ice Allies): +4/+6/+9 ATK, -5/-8/-12 Damage Reduction, 35%/50%/70% On-Hit Freeze, & On-Cast Freeze Surge!",
    5: "Shared Earth Arena (1 Mana | Permanent Shared Arena): All Monsters gain +1/+2/+3 Reflect. Earth Resonance (Earth Allies): +4/+6/+9 ATK, +6/+10/+15 Thorn Reflect, +5/+8/+12 DEF on summon, & On-Cast Quake Fortify!",
    6: "Shared Dark Arena (1 Mana | Permanent Shared Arena): All Monsters gain +6%/+10%/+14% Evasion. Dark Resonance (Dark Allies): +5/+8/+11 ATK, +25%/+35%/+45% Life Leech, +12%/+18%/+24% Evasion, & On-Cast Soul Drain!",
    7: "Shared Light Arena (1 Mana | Permanent Shared Arena): All Monsters Cleanse & heal +2/+3/+5 DEF/turn. Light Resonance (Light Allies): +4/+6/+9 ATK, +6/+10/+14 DEF Cleanse/Heal, +10/+16/+22 HP/turn, & On-Cast Sanctuary Surge!",
    8: "Shared Air Arena (1 Mana | Permanent Shared Arena): All Flank Monsters get +1/+2/+3 ATK. Air Resonance (Air Allies): +5/+8/+11 ATK, +18%/+26%/+35% Evasion, Rush on summon, & On-Cast Gale Surge!",
    9: "Shared Desert Arena (1 Mana | Permanent Shared Arena): All Monsters get +2/+4/+6 Active Skill Bonus. Desert Resonance (Desert Allies): +5/+8/+11 ATK, +4/+6/+9 On-Hit Bleed, & Sandstorm erodes 3/5/8 DEF from non-Desert foes!",
}


def _format_passive_rider(rider: Any) -> str:
    if not isinstance(rider, dict):
        return ""
    rk = str(rider.get("r", ""))
    rv = int(rider.get("v", 0))
    rv2 = int(rider.get("v2", 2))
    if rk == "burn":
        return f" + Inflicts {rv} On-Hit Burn (Single Target)"
    if rk == "poison":
        return f" + Inflicts {rv} On-Hit Poison (Single Target)"
    if rk == "cleanse_def":
        return f" + Cleanses self & gains +{rv} DEF"
    if rk == "heal_hp":
        return f" + Restores +{rv} Commander HP"
    if rk == "ping_opp":
        return f" + On summon, deals {rv} damage to strongest enemy"
    if rk == "weaken_opp":
        return f" + Weakens strongest enemy by -{rv} ATK"
    if rk == "def_reflect":
        return f" + Gains +{rv} DEF & +{rv2} Damage Reflect"
    if rk == "leech_hp":
        return f" + Heals your Commander +{rv} HP"
    if rk == "evasion":
        return f" + Gains +{rv}% Attack Dodge Evasion"
    if rk == "root_opp":
        return " + On summon, Roots strongest enemy for 1 turn"
    if rk == "def_bonus":
        return f" + Gains +{rv} DEF"
    return ""


def format_passive_item(p: Dict[str, Any]) -> str:
    k = str(p.get("kind", "passive"))
    v1 = int(p.get("v1", 0))
    v2 = int(p.get("v2", 0))
    pct = int(p.get("pct", 0))
    dur = max(1, int(p.get("dur", 1)))
    cnt = max(1, int(p.get("count", 1)))
    rider_txt = _format_passive_rider(p.get("rider"))

    if k == "adj_buff_summon":
        return f"On Summon (Adjacent Allies): Grants left and right adjacent allies +{v1} ATK and +{v2} DEF.{rider_txt}"
    if k == "all_attack":
        extras = []
        if v1 > 0:
            extras.append(f"+{v1} DEF")
        if p.get("spell_imm"):
            extras.append("Spell Immunity")
        if p.get("cleanse"):
            extras.append("Cleanse on summon")
        ex_s = f" ({', '.join(extras)})" if extras else ""
        return f"Sweeping Barrage (All Enemies): Attacks hit ALL occupied enemy lanes at once; ATK is permanently locked{ex_s}.{rider_txt}"
    if k == "arena_upgrade_once":
        return f"Arena Architect (Global): On summon, upgrades the active Shared Arena by +1 level (up to Level 3), or activates this monster's Elemental Arena.{rider_txt}"
    if k == "ascend":
        return f"Ascension (Self): Evolves once after surviving 2 turns or scoring a kill, gaining +{v1} ATK, +{v2} DEF, and +{pct}% Life Leech.{rider_txt}"
    if k == "aura_weaken_opp":
        return f"Intimidating Aura (All Enemies): Reduces enemy ATK by -{v1} while this monster is on the board.{rider_txt}"
    if k == "bonus_stats_summon":
        stats = []
        if v1 > 0:
            stats.append(f"+{v1} ATK")
        if v2 > 0:
            stats.append(f"+{v2} DEF")
        return f"Battle Ready (Self): Enters the board with {' and '.join(stats) or 'bonus stats'}.{rider_txt}"
    if k in ("bypass", "pierce"):
        val = pct or v1
        return f"Armor Pierce (Single Target -> Enemy Commander): {val}% of attack damage also pierces directly to the enemy Commander.{rider_txt}"
    if k == "chameleon":
        ex_s = f" (+{v1} DEF)" if v1 > 0 else ""
        return f"Tribal Chameleon (Self): Counts as every Tribe so any friendly Commander Spirit aura empowers it{ex_s}.{rider_txt}"
    if k == "cleanse_heal_aura":
        if p.get("summon"):
            return f"Purifying Wave (All Allies): On summon, cleanses negative ailments and heals +{v1} DEF across ALL allied monsters.{rider_txt}"
        return f"Purifying Halo (All Allies): At the start of your turn, cleanses ailments and heals +{v1} DEF across ALL allied monsters.{rider_txt}"
    if k == "cleave":
        ex_s = f" and inflicts {v1} On-Hit Burn" if v1 > 0 else ""
        return f"Sweeping Cleave (Target Enemy + Adjacent): Deals {pct or v1}% splash damage to enemies beside your target{ex_s}.{rider_txt}"
    if k == "cost_discount":
        if v1 == 0:
            return f"Spell Discount (Your Hand): Reduces the Mana cost of all Spells in your hand by 1.{rider_txt}"
        if v1 == 1:
            return f"Summon Discount (Your Hand): Reduces the Mana cost of all Monsters in your hand by 1.{rider_txt}"
        return f"Universal Discount (Your Hand): Reduces the Mana cost of ALL cards in your hand by 1.{rider_txt}"
    if k == "deck_burn_summon":
        return f"Deck Mill (Enemy Deck): On summon, discards {max(1, v1)} card(s) from the enemy's deck to their Graveyard.{rider_txt}"
    if k == "doppelganger":
        cap_s = f" costing up to {v1} Mana" if 0 < v1 < 99 else ""
        def_s = f" (+{v2} extra DEF)" if v2 > 0 else ""
        return f"Shapeshifter (Self <- Single Strongest Enemy): On summon, transforms into a copy of the strongest enemy{cap_s}{def_s}.{rider_txt}"
    if k == "double_strike":
        stats = []
        if v1 > 0:
            stats.append(f"+{v1} ATK")
        if v2 > 0:
            stats.append(f"+{v2} DEF")
        ex_s = f" ({', '.join(stats)})" if stats else ""
        return f"Twin Strike (Self): Attacks twice during each Combat Phase{ex_s}.{rider_txt}"
    if k == "enrage":
        ex_s = f" and +{v2} Damage Reflect" if v2 > 0 else ""
        return f"Enrage (Self): While below max DEF, gains +{v1} ATK{ex_s}.{rider_txt}"
    if k == "evasion":
        ev = pct or v1
        ex_s = f" (+{v1} ATK)" if pct > 0 and v1 > 0 else ""
        return f"Mirage Evasion (Self): {ev}% chance to dodge incoming monster attacks completely{ex_s}.{rider_txt}"
    if k == "flank_bonus":
        ex_s = f" and +{v2} DEF" if v2 > 0 else ""
        return f"Flank Mastery (Self): Gains +{v1} ATK{ex_s} while placed in any outer Flank lane.{rider_txt}"
    if k == "center_bonus":
        return f"Center Vanguard (Self): Gains +{v1} ATK and +{v2} DEF while placed in Center lanes.{rider_txt}"
    if k == "grave_scaling":
        return f"Graveyard Growth (Self): Gains +{v1} ATK and +{v2} DEF for every 3 cards in your Graveyard (up to +12).{rider_txt}"
    if k == "hand_discard_summon":
        ex_s = f" and deals {v2} damage to the enemy Commander" if v2 > 0 else ""
        return f"Hand Disruption (Enemy Hand): On summon, discards {max(1, v1)} random card from the enemy's hand{ex_s}.{rider_txt}"
    if k == "haste":
        extras = []
        if v1 > 0:
            extras.append(f"+{v1} ATK")
        if v2 > 0:
            extras.append(f"+{v2} On-Hit Burn")
        if int(p.get("tok_atk", 0)) > 0:
            extras.append(f"+{int(p['tok_atk'])} ATK to Allied Tokens")
        ex_s = f" ({', '.join(extras)})" if extras else ""
        return f"Rush (Self): Can attack immediately on the turn summoned{ex_s}.{rider_txt}"
    if k == "hydra_split":
        return f"Hydra Division (Self -> Board): Once per turn when surviving damage, summons a Hydra clone with {pct or 50}% of current stats.{rider_txt}"
    if k == "lb_burn_boom":
        return f"Last Breath (All Enemies): On death, deals {v1} damage and inflicts 2 Burn to ALL enemy monsters.{rider_txt}"
    if k == "lb_clone_hand":
        ex_s = f" (+{v2} bonus)" if v2 > 0 else ""
        return f"Last Breath (Self -> Hand): On death, returns a copy of this monster to your hand costing -{max(1, v1)} Mana{ex_s}.{rider_txt}"
    if k == "lb_dmg_leader":
        return f"Last Breath (Enemy Commander): On death, deals {v1} direct damage to the enemy Commander.{rider_txt}"
    if k == "lb_draw":
        ex_s = f" and restores +{v2} Commander HP" if v2 > 0 else ""
        return f"Last Breath (You): On death, draws {max(1, v1)} card(s){ex_s}.{rider_txt}"
    if k == "lb_freeze":
        ex_s = f" and deals {v1} damage" if v1 > 0 else ""
        return f"Last Breath (Single Strongest Enemy): On death, Freezes the strongest enemy for {dur} turn(s){ex_s}.{rider_txt}"
    if k == "lb_grave_return":
        dmg_s = f" deals {v1} damage to enemy Commander and" if v1 > 0 else ""
        return f"Last Breath (Your Graveyard): On death,{dmg_s} returns 1 card from Graveyard to hand costing -{max(1, v2)} Mana.{rider_txt}"
    if k == "lb_heal_leader":
        ex_s = " and cleanses ALL allied monsters" if p.get("cleanse") else ""
        return f"Last Breath (Your Commander): On death, restores +{max(1, v1)} Commander HP{ex_s}.{rider_txt}"
    if k == "lb_mana":
        return f"Last Breath (You): On death, grants +{max(1, v1)} temporary Mana for your turn.{rider_txt}"
    if k == "lb_poison":
        ex_s = f" and deals {v2} damage" if v2 > 0 else ""
        return f"Last Breath (All Enemies): On death, inflicts {max(1, v1)} Poison to ALL enemy monsters{ex_s}.{rider_txt}"
    if k == "lb_token":
        return f"Last Breath (Allied Board): On death, summons {cnt} Brood Token(s) ({v1} ATK / {v2} DEF) in empty slots.{rider_txt}"
    if k == "life_leech":
        ex_s = f" (+{v1} ATK)" if v1 > 0 else ""
        return f"Life Leech (Self -> Your Commander): Heals your Commander for {pct or v1}% of combat damage dealt{ex_s}.{rider_txt}"
    if k == "lone_wolf":
        return f"Lone Wolf (Self): Gains +{v1} ATK and +{v2} DEF while this is the only monster on your board.{rider_txt}"
    if k == "mana_lock_summon":
        return f"Mana Lock (Enemy Commander): On summon, locks {max(1, v1)} enemy Mana on their next turn.{rider_txt}"
    if k == "on_death_grow":
        dmg_v = int(p.get("dmg", 0))
        ex_s = f" and deals {dmg_v} dmg to enemy Commander" if dmg_v > 0 else ""
        return f"Soul Harvester (Self): Whenever any monster dies, permanently gains +{v1} ATK and +{v2} DEF{ex_s}.{rider_txt}"
    if k == "on_death_regen":
        return f"Death Siphon (Self & Commander): Whenever any monster dies, restores +{v1} DEF to this unit and +{v2} Commander HP.{rider_txt}"
    if k == "on_hit_bleed":
        return f"Serrated Strike (Single Target): Combat hits inflict {v1} Bleed per turn on the target enemy.{rider_txt}"
    if k == "on_hit_burn":
        return f"Igniting Strike (Single Target): Combat hits inflict {v1} Burn damage per turn on the target enemy.{rider_txt}"
    if k == "on_hit_poison":
        return f"Venomous Fang (Single Target): Combat hits inflict {v1} Poison (melts DEF) on the target enemy.{rider_txt}"
    if k == "on_hit_freeze":
        return f"Cryo Touch (Single Target): Freezes the attacked enemy monster for 1 turn.{rider_txt}"
    if k == "on_hit_silence":
        return f"Nullifying Blade (Single Target): Silences the attacked enemy's passives and skills for 1 turn.{rider_txt}"
    if k == "on_hit_weaken":
        return f"Crippling Blow (Single Target): Weakens the attacked enemy by -{v1} ATK.{rider_txt}"
    if k == "on_skill_grow":
        return f"Skill Synergy (Self): Permanently gains +{v1} ATK and +{v2} DEF whenever any friendly Active Skill is used.{rider_txt}"
    if k in ("on_spell_grow", "on_spell_buff"):
        return f"Spell Resonance (Self): Permanently gains +{v1} ATK and +{v2} DEF whenever you cast a Spell.{rider_txt}"
    if k == "open_lane":
        return f"Open Lane Striker (Self): Gains +{v1} ATK while the opposite enemy lane is empty.{rider_txt}"
    if k == "pack_aura":
        return f"Pack Synergy (Self): Gains +{v1} ATK and +{v2} DEF for each other allied monster on your board.{rider_txt}"
    if k == "perm_mana_summon":
        extras = []
        if p.get("temp"):
            extras.append("+1 Temp Mana")
        if int(p.get("bdef", 0)) > 0:
            extras.append(f"+{int(p['bdef'])} DEF to self")
        if v2 > 0:
            extras.append(f"+{v2} Commander HP")
        ex_s = f" ({', '.join(extras)})" if extras else ""
        return f"Aether Spring (You): On summon, gain +{max(1, v1)} permanent Max Mana{ex_s}.{rider_txt}"
    if k in ("reflect", "reflect_flat"):
        dot_k = str(p.get("dot_k", "") or "")
        dot_v = int(p.get("dot_v", 0))
        dot_s = f" and inflicts {dot_v} {dot_k.title()}" if dot_k and dot_v > 0 else ""
        return f"Thorn Carapace (Self -> Attacker): Reflects {v1} damage back to any attacker{dot_s}.{rider_txt}"
    if k == "reflect_pct":
        return f"Mirror Aegis (Self -> Attacker): Reflects {pct or v1}% of incoming combat damage back to the attacker.{rider_txt}"
    if k == "root_lock":
        sil_s = " & Silences it" if p.get("silence") else ""
        dmg_s = f", dealing {v1} damage" if v1 > 0 else ""
        return f"On Summon (Single Strongest Enemy): Roots strongest enemy for {dur} turn(s){sil_s}{dmg_s}.{rider_txt}"
    if k == "rooted_immune_regen":
        extras = []
        if v1 > 0:
            extras.append(f"+{v1} DEF")
        if v2 > 0:
            extras.append(f"reduces all incoming damage taken by {v2}")
        ex_s = f"; {' and '.join(extras)}" if extras else ""
        return f"Unstoppable Bastion (Self): Immune to Freeze, Silence & negative status effects{ex_s}.{rider_txt}"
    if k == "skill_conduit":
        return f"Skill Conduit (All Allies): Boosts all friendly monsters' Active Skills by +{max(1, v2)} bonus damage/healing.{rider_txt}"
    if k == "spell_immune":
        ex_s = f" (+{v1} DEF)" if v1 > 0 else ""
        return f"Spell Ward (Self): Immune to enemy targeted and AoE Spells{ex_s}.{rider_txt}"
    if k == "spell_ping":
        return f"Spell Conduit (Enemy Commander): Whenever you cast a Spell, deals {max(1, v1)} direct damage to the enemy Commander.{rider_txt}"
    if k == "spell_power_aura":
        return f"Arcane Amplifier (All Your Spells): Boosts all your Spells by +{max(1, v1)} bonus Spell Damage while on board.{rider_txt}"
    if k == "spy_plant":
        p_s = " & Poison" if p.get("poison") else ""
        return f"Sabotage (Enemy Board): On summon, plants a Spy Parasite ({max(8, v1)} DEF, deals {max(3, v2)}/turn{p_s} to nearby enemies) on an empty enemy slot.{rider_txt}"
    if k == "status_immune":
        ex_s = f" (+{v1} DEF)" if v1 > 0 else ""
        return f"Status Immunity (Self): Immune to Freeze, Silence, Root, Burn, Poison & Bleed{ex_s}.{rider_txt}"
    if k == "steal_aether_face":
        return f"Aether Thief (Enemy Commander): Whenever this monster deals direct combat damage to enemy Commander, steal +{v1 or 1} permanent Mana.{rider_txt}"
    if k == "stealth":
        ex_s = f" (+{v1} ATK)" if v1 > 0 else ""
        return f"Shadow Stealth (Self): Cannot be targeted by enemy single-target Spells or blocked before attacking{ex_s}.{rider_txt}"
    if k == "strip_buffs_hit":
        return f"Dispel Strike (Single Target): Deals +{v1} bonus damage against buffed enemies and strips their combat buffs.{rider_txt}"
    if k == "summon_clone_self":
        return f"Mirror Split (Allied Board): On summon, creates a clone of itself with {pct or 50}% ATK and DEF in an empty allied slot.{rider_txt}"
    if k == "summon_draw":
        ex_s = f" and gains +{v2} DEF" if v2 > 0 else ""
        return f"Tactical Insight (You): On summon, draws {max(1, v1)} card(s){ex_s}.{rider_txt}"
    if k == "summon_freeze":
        cap_s = f" (Cost <= {v1})" if 0 < v1 < 99 else ""
        dmg_s = f" and deals {v2} damage" if v2 > 0 else ""
        return f"On Summon (Single Strongest Enemy): Freezes the strongest enemy{cap_s} for 1 turn{dmg_s}.{rider_txt}"
    if k == "summon_recall_enemy":
        cap_s = f" (Cost <= {v1})" if 0 < v1 < 99 else ""
        def_s = f" and grants self +{v2} DEF" if v2 > 0 else ""
        return f"On Summon (Single Strongest Enemy): Returns the strongest enemy{cap_s} to opponent's hand{def_s}.{rider_txt}"
    if k == "summon_silence":
        dmg_s = f" and deals {v1} damage" if v1 > 0 else ""
        return f"On Summon (Single Strongest Enemy): Silences the strongest enemy for {dur} turn(s){dmg_s}.{rider_txt}"
    if k == "summon_steal_atk":
        return f"On Summon (Single Strongest Enemy -> Self): Steals {v1} ATK permanently from the strongest enemy.{rider_txt}"
    if k == "summon_tax_mana":
        dmg_s = f" and deals {v2} damage to the enemy Commander" if v2 > 0 else ""
        return f"Mana Drain (Enemy Commander): On summon, locks 1 enemy Mana next turn{dmg_s}.{rider_txt}"
    if k == "summon_token":
        return f"Pack Call (Allied Board): On summon, spawns {cnt} Hive Token(s) ({v1} ATK / {v2} DEF) in empty allied slots.{rider_txt}"
    if k == "taunt":
        ex_s = f" (+{v1} DEF)" if v1 > 0 else ""
        return f"Taunt (Protects Allies): Enemy normal attacks must target this monster first{ex_s}.{rider_txt}"
    if k == "taunt_evasion":
        return f"Phantom Taunt (Protects Allies): Enemies must attack this unit first; {pct}% chance to dodge incoming attacks.{rider_txt}"
    if k == "taunt_reflect_pct":
        ex_s = f" (+{v1} DEF)" if v1 > 0 else ""
        return f"Spiked Taunt (Protects Allies): Enemies must attack this unit first; reflects {pct}% of incoming combat damage{ex_s}.{rider_txt}"
    if k == "temp_mana_summon":
        ex_s = f" and gains +{v2} DEF" if v2 > 0 else ""
        return f"Mana Surge (You): On summon, gain +{max(1, v1)} temporary Mana this turn{ex_s}.{rider_txt}"
    if k == "turn_heal_aura":
        hp_s = f" and heals your Commander +{v2} HP" if v2 > 0 else ""
        return f"Start of Turn (All Allies): Heals ALL allied monsters +{v1} DEF{hp_s}.{rider_txt}"
    if k == "undying_1def":
        ex_s = f" (+{v1} DEF)" if v1 > 0 else ""
        return f"Undying Will (Self): Survives the first lethal hit standing at 1 DEF instead of dying (once per battle){ex_s}.{rider_txt}"

    clean_k = k.replace("_", " ").title()
    details = []
    if v1:
        details.append(f"+{v1}")
    if v2:
        details.append(f"+{v2}")
    if pct:
        details.append(f"{pct}%")
    suffix = f" ({', '.join(details)})" if details else ""
    return f"{clean_k}{suffix}.{rider_txt}"


def format_active_item(a: Dict[str, Any]) -> str:
    k = str(a.get("kind", "dmg_single"))
    cost = int(a.get("cost", 1))
    v1 = int(a.get("v1", 0))
    v2 = int(a.get("v2", 0))
    pct = int(a.get("pct", 0))
    fx = str(a.get("fx", "") or "")
    atk_b = int(a.get("atk", 0))
    def_b = int(a.get("deff", 0))
    hp_b = int(a.get("hp", 0))
    cap = int(a.get("cap", 0))

    fx_label = ""
    if fx:
        if fx in ("burn", "poison", "bleed", "weaken"):
            fx_label = f" + {max(2, v2)} {fx.title()}"
        else:
            fx_label = f" + {fx.title()} ({max(1, int(a.get('dur', 1)))}T)"

    if k == "dmg_single":
        extra = fx_label
        if int(a.get("exec_below", 0)) > 0:
            extra += f" (Instant kill if DEF <= {a['exec_below']})"
        if int(a.get("leech", 0)) > 0:
            extra += f", heals Commander {a['leech']}% of dmg"
        if int(a.get("heal_hp", 0)) > 0:
            extra += f", heals +{a['heal_hp']} Commander HP"
        if int(a.get("self_def", 0)) > 0:
            extra += f", Self +{a['self_def']} DEF"
        return f"[{cost} Mana] Precision Strike (Single Enemy): Deal {v1} damage to 1 target enemy{extra}."
    if k == "aoe_enemy":
        extra = fx_label
        if int(a.get("weaken", 0)) > 0:
            extra += f" & -{a['weaken']} ATK"
        if int(a.get("leech", 0)) > 0:
            extra += f", heals Commander {a['leech']}%"
        if a.get("cleanse"):
            extra += " + Cleanse self"
        return f"[{cost} Mana] Tempest Wave (All Enemies): Deal {v1} damage to ALL enemy monsters{extra}."
    if k == "cleave_enemy":
        extra = fx_label
        if int(a.get("heal_hp", 0)) > 0:
            extra += f", heals +{a['heal_hp']} Commander HP"
        if int(a.get("self_def", 0)) > 0:
            extra += f", Self +{a['self_def']} DEF"
        return f"[{cost} Mana] Sweeping Cleave (Target Enemy + Adjacent): Deal {v1} damage to target enemy and adjacent foes{extra}."
    if k == "buff_ally":
        parts = []
        if atk_b > 0: parts.append(f"+{atk_b} ATK")
        if def_b > 0: parts.append(f"+{def_b} DEF")
        if a.get("haste"): parts.append("Rush")
        if a.get("cleanse"): parts.append("Cleanse")
        if a.get("taunt"): parts.append("Taunt")
        if a.get("stealth"): parts.append("Stealth")
        if a.get("imm"): parts.append("Status Immunity")
        if int(a.get("ev", 0)) > 0: parts.append(f"+{a['ev']}% Evasion")
        if int(a.get("leech", 0)) > 0: parts.append(f"+{a['leech']}% Leech")
        if int(a.get("reflect", 0)) > 0: parts.append(f"+{a['reflect']} Reflect")
        sd = f" (Self takes {a['self_dmg']} dmg)" if int(a.get("self_dmg", 0)) > 0 else ""
        return f"[{cost} Mana] Fortify Ally (Single Ally): Grant 1 allied monster {', '.join(parts) or 'combat buffs'}{sd}."
    if k == "aoe_ally":
        parts = []
        if atk_b > 0: parts.append(f"+{atk_b} ATK")
        if def_b > 0: parts.append(f"+{def_b} DEF")
        if a.get("haste"): parts.append("Rush")
        if a.get("cleanse"): parts.append("Cleanse")
        if a.get("imm"): parts.append("Status Immunity")
        if int(a.get("ev", 0)) > 0: parts.append(f"+{a['ev']}% Evasion")
        if int(a.get("leech", 0)) > 0: parts.append(f"+{a['leech']}% Leech")
        if int(a.get("reflect", 0)) > 0: parts.append(f"+{a['reflect']} Reflect")
        if hp_b > 0: parts.append(f"Heal Commander +{hp_b} HP")
        return f"[{cost} Mana] War Cry (All Allies): Grant ALL allied monsters {', '.join(parts) or 'combat buffs'}."
    if k == "heal_leader":
        extra = f" + Self +{v2} DEF" if v2 > 0 else ""
        if a.get("cleanse"): extra += " + Cleanse allies"
        return f"[{cost} Mana] Sovereign Mend (Your Commander): Restore +{v1} Commander HP{extra}."
    if k == "dmg_leader":
        extra = f" & Heal +{a['heal']} HP" if int(a.get("heal", 0)) > 0 else ""
        if int(a.get("weaken", 0)) > 0: extra += f" & Weaken enemy board (-{a['weaken']} ATK)"
        if a.get("double_burn"): extra += " & Double Enemy Burn"
        return f"[{cost} Mana] Commander Bolt (Enemy Commander): Deal {v1} direct damage to enemy Commander{extra}."
    if k == "spawn_token":
        cnt = max(1, int(a.get("count", 1)))
        return f"[{cost} Mana] Brood Spawn (Allied Board): Summon {cnt} Token(s) ({max(2, v1)} ATK / {max(2, v2 or v1)} DEF{' with Rush' if a.get('haste') else ''})."
    if k == "gain_temp_mana":
        extra = f" & Heal +{v2} Commander HP" if v2 > 0 else ""
        return f"[{cost} Mana] Mana Surge (You): Gain +{max(1, v1)} temporary Mana{extra}."
    if k == "drain_enemy_mana":
        extra = f" & deal {v2} Commander damage" if v2 > 0 else ""
        return f"[{cost} Mana] Mana Siphon (Enemy Commander): Lock {max(1, v1)} enemy Mana{extra}."
    if k == "detonate_dots":
        return f"[{cost} Mana] Cataclysm Detonate (All Enemies): Trigger all Burn/Poison/Bleed on all enemies (+{v1} bonus damage)."
    if k == "recall_enemy":
        cap_s = f" (Cost <= {cap})" if 0 < cap < 99 else ""
        dmg_s = f"Deal {v1} dmg and return 1 enemy" if v1 > 0 else "Return 1 enemy"
        return f"[{cost} Mana] Banish Recall (Single Enemy): {dmg_s}{cap_s} to opponent's hand."
    if k == "recall_ally":
        mana_s = f" & +{a['mana']} Temp Mana" if int(a.get("mana", 0)) > 0 else ""
        return f"[{cost} Mana] Tactical Recall (Single Ally): Return 1 allied monster to your hand & heal +{v1} HP{mana_s}."
    if k == "double_skill_1t":
        return f"[{cost} Mana] Overclock Spark (Single Ally): Allow 1 allied monster to use its Active Skill twice this turn and add +{v1} Active Skill Bonus."
    if k == "grant_double_strike":
        return f"[{cost} Mana] Windfury Blessing (Single Ally): Grant 1 allied monster Double Strike (+{v1} Temp ATK) this turn."
    if k == "revive_board":
        cap_s = f" (Cost <= {cap})" if 0 < cap < 99 else ""
        return f"[{cost} Mana] Necro Call (Graveyard -> Board): Resurrect 1 fallen monster{cap_s} from your Graveyard with +{v1} ATK."
    if k == "grave_to_hand":
        return f"[{cost} Mana] Soul Recovery (Graveyard -> Hand): Return 1 card from your Graveyard to hand (-1 Mana cost)."
    if k == "copy_enemy_hand":
        return f"[{cost} Mana] Mirage Theft (Enemy Hand -> Your Hand): Copy 1 random card from enemy hand (-1 Mana cost, Self +{v1} DEF)."
    if k == "discount_hand_spells":
        return f"[{cost} Mana] Arcane Discount (Your Hand): Reduce Mana cost of Spells in your hand by 1 (+{v2} Commander HP)."
    if k == "buff_center":
        return f"[{cost} Mana] Vanguard Shield (Center Allies): Grant Center allies +{v1} DEF & heal +{v2} Commander HP."
    if k == "warrior_call":
        mode = "summon directly to board" if a.get("to_board") else "draw to hand"
        buff_s = f" with +{a['buff']}/+{a['buff']}" if int(a.get("buff", 0)) > 0 else ""
        return f"[{cost} Mana] Warrior Call (Your Deck): Search 1 monster (Cost <= {cap or 7}) and {mode}{buff_s}."
    if k == "devour_3":
        return f"[{cost} Mana] Abyssal Devour (Single Enemy -> Self): Destroy 1 enemy (Cost <= {a.get('max_cost', 3)}) and absorb {pct or 40}% of its ATK & DEF."
    if k == "mind_control_temp":
        return f"[{cost} Mana] Puppeteer Strings (Single Enemy): Temporarily seize 1 enemy (Cost <= {cap or 4}) for this turn with +{v1} Temp ATK."
    if k == "pull_hook":
        return f"[{cost} Mana] Chain Pull Hook (Single Enemy): Deal {v1} damage and drag 1 enemy monster into this lane."
    if k == "shifting_curse":
        return f"[{cost} Mana] Shifting Curse (Single Enemy -> Jumps on Death): Inflict a {v1}-damage Curse that jumps to another monster when its host dies."
    if k == "relocate_self":
        return f"[{cost} Mana] Tactical Relocate (Self): Move this monster to an empty allied slot on your board."
    if k == "reposition_ally":
        return f"[{cost} Mana] Tactical Reposition (Single Ally): Move another allied monster to an empty slot on your board."
    if k == "sac_ally_draw2":
        return f"[{cost} Mana] Knowledge Sacrifice (Single Ally): Sacrifice 1 allied monster to draw {v1 or 2} cards."
    if k == "sac_ally_aether":
        return f"[{cost} Mana] Aether Sacrifice (Single Ally): Sacrifice 1 allied monster to gain +{v1 or 1} permanent Max Mana and +{v1 or 1} Mana now."
    if k == "ally_atk_to_def":
        return f"[{cost} Mana] Shield Conversion (Single Ally): Convert all ATK of 1 allied monster into permanent DEF and grant it Taunt."
    if k == "absorb_ally_atk":
        cap_val = cap or 14
        return f"[{cost} Mana] Strength Absorption (All Other Allies -> Self): Gain temporary +ATK equal to the combined ATK of your other allies (max +{cap_val})."
    if k == "def_to_atk":
        return f"[{cost} Mana] Fortress to Blade (Self): Convert {v1 or 4} max DEF into permanent +ATK on this monster."
    if k == "flip_enemy_stats":
        return f"[{cost} Mana] Stat Inversion (Single Enemy): Swap current ATK and DEF of 1 target enemy monster."
    if k == "mirror_enemy_exact":
        return f"[{cost} Mana] Mirror Form (Single Enemy -> Self): Copy 1 target enemy monster's exact ATK and DEF stats."
    if k == "betray_commander":
        return f"[{cost} Mana] Treason Strike (Single Enemy): Force 1 target enemy monster to attack its own Commander for its full ATK."
    if k == "discard_hand_mana":
        return f"[{cost} Mana] Mana Discard (Your Hand): Discard 1 card from your hand to gain +{v1 or 3} temporary Mana."
    if k == "discard_hand_2aether":
        return f"[{cost} Mana] Aether Discard (Your Hand): Discard 1 card from your hand to gain +{v1 or 2} permanent Max Mana."
    if k == "dmg_face_aether":
        return f"[{cost} Mana] Aether Blast (Enemy Commander): Deal direct damage to the enemy Commander equal to your current Max Mana."

    clean_k = k.replace("_", " ").title()
    return f"[{cost} Mana] {clean_k}: Effect +{v1 or pct or 10}."


def format_leader_description(card: Dict[str, Any]) -> str:
    ops = card.get("leader_ops") or {}
    tribe = card.get("tribe_name", "Tribe")
    summon_parts: List[str] = []
    if ops.get("summon_heal_hp", 0) > 0:
        summon_parts.append(f"Restore +{ops['summon_heal_hp']} Your Commander HP")
    if ops.get("summon_dmg_face", 0) > 0:
        summon_parts.append(f"Deal {ops['summon_dmg_face']} damage to Enemy Commander")
    if ops.get("summon_dmg_enemy", 0) > 0:
        summon_parts.append(f"Deal {ops['summon_dmg_enemy']} damage to ALL enemy monsters")
    if ops.get("summon_buff_atk", 0) > 0 or ops.get("summon_buff_def", 0) > 0:
        summon_parts.append(f"Grant ALL allies +{ops.get('summon_buff_atk', 0)} ATK / +{ops.get('summon_buff_def', 0)} DEF")
    if ops.get("summon_draw", 0) > 0:
        summon_parts.append(f"Draw {ops['summon_draw']} card(s)")
    if ops.get("summon_mana", 0) > 0:
        summon_parts.append(f"Gain +{ops['summon_mana']} temporary Mana")
    if ops.get("summon_cleanse"):
        summon_parts.append("Cleanse ALL allied monsters")
    if ops.get("summon_freeze"):
        summon_parts.append("Freeze single strongest enemy")
    if ops.get("summon_silence"):
        summon_parts.append("Silence single strongest enemy")
    if ops.get("summon_root"):
        summon_parts.append("Root single strongest enemy for 2 turns")
    if ops.get("summon_weaken", 0) > 0:
        summon_parts.append(f"Weaken ALL enemies by -{ops['summon_weaken']} ATK")
    if ops.get("summon_burn", 0) > 0:
        summon_parts.append(f"Inflict {ops['summon_burn']} Burn on ALL enemies")
    if ops.get("summon_poison", 0) > 0:
        summon_parts.append(f"Inflict {ops['summon_poison']} Poison on ALL enemies")
    if ops.get("summon_bleed", 0) > 0:
        summon_parts.append(f"Inflict {ops['summon_bleed']} Bleed on ALL enemies")
    if ops.get("summon_clone"):
        summon_parts.append("Summon a 70% Clone")
    if ops.get("summon_copy_hand"):
        summon_parts.append("Copy 1 card from enemy hand (-1 Mana)")
    if ops.get("summon_mind_control"):
        summon_parts.append("Steal 1 enemy monster (Cost <= 3)")
    if ops.get("summon_recall"):
        summon_parts.append("Return 1 enemy monster (Cost <= 3) to hand")
    if ops.get("summon_tokens", 0) > 0:
        summon_parts.append(f"Summon {ops['summon_tokens']} Token(s) (5/5 Rush)")
    if ops.get("summon_revive"):
        summon_parts.append("Resurrect 1 fallen ally with Rush")
    if ops.get("summon_double_skill"):
        summon_parts.append("Grant 1 ally Double Active Skill this turn")

    aura_parts: List[str] = []
    if ops.get("aura_atk", 0) > 0:
        aura_parts.append(f"+{ops['aura_atk']} ATK to all {tribe} allies")
    if ops.get("aura_def", 0) > 0:
        aura_parts.append(f"+{ops['aura_def']} DEF on summon to {tribe} allies")
    if ops.get("aura_center_atk", 0) > 0:
        aura_parts.append(f"+{ops['aura_center_atk']} ATK to Center {tribe} allies")
    if ops.get("aura_flank_atk", 0) > 0:
        aura_parts.append(f"+{ops['aura_flank_atk']} ATK to Flank {tribe} allies")
    if ops.get("aura_open_lane_atk", 0) > 0:
        aura_parts.append(f"+{ops['aura_open_lane_atk']} ATK to {tribe} allies facing an empty lane")
    if ops.get("aura_pack_atk", 0) > 0:
        aura_parts.append(f"+{ops['aura_pack_atk']} ATK when 3+ {tribe} allies are on board")
    if ops.get("aura_grave_atk", 0) > 0:
        aura_parts.append(f"+{ops['aura_grave_atk']} max ATK scaling from Graveyard")
    if ops.get("aura_low_hp_atk", 0) > 0:
        aura_parts.append(f"+{ops['aura_low_hp_atk']} ATK while your Commander HP <= 220")
    if ops.get("aura_high_hp_atk", 0) > 0:
        aura_parts.append(f"+{ops['aura_high_hp_atk']} ATK while your Commander HP >= 280")
    if ops.get("aura_survive_atk", 0) > 0:
        aura_parts.append(f"+{ops['aura_survive_atk']} ATK whenever a {tribe} ally survives damage")
    if ops.get("aura_kill_heal", 0) > 0:
        aura_parts.append(f"+{ops['aura_kill_heal']} DEF healed whenever a {tribe} ally scores a kill")
    if ops.get("aura_heal_hp", 0) > 0:
        aura_parts.append(f"+{ops['aura_heal_hp']} Your Commander HP/turn (while {tribe} ally is on board)")
    if ops.get("aura_heal_def", 0) > 0:
        aura_parts.append(f"+{ops['aura_heal_def']} DEF healed per turn to all {tribe} allies")
    if ops.get("aura_cleanse_turn", 0) > 0:
        aura_parts.append(f"Cleanse & heal +{ops['aura_cleanse_turn']} DEF to a {tribe} ally each turn")
    if ops.get("aura_banner_token", 0) > 0:
        bt = ops["aura_banner_token"]
        aura_parts.append(f"Summon a {bt}/{bt + 2} Clan Token each turn")
    if ops.get("aura_reflect", 0) > 0:
        aura_parts.append(f"+{ops['aura_reflect']} Thorn Reflect on {tribe} allies")
    if ops.get("aura_dmg_reduce", 0) > 0:
        aura_parts.append(f"-{ops['aura_dmg_reduce']} damage taken by {tribe} allies")
    if ops.get("aura_evasion", 0) > 0:
        aura_parts.append(f"+{ops['aura_evasion']}% Evasion for {tribe} allies")
    if ops.get("aura_leech", 0) > 0:
        aura_parts.append(f"+{ops['aura_leech']}% Life Leech for {tribe} allies")
    if ops.get("aura_cleave_pct", 0) > 0:
        aura_parts.append(f"{ops['aura_cleave_pct']}% Adjacent Cleave on {tribe} attacks")
    if ops.get("aura_pierce_pct", 0) > 0:
        aura_parts.append(f"{ops['aura_pierce_pct']}% Enemy Commander Pierce on {tribe} attacks")
    if ops.get("aura_anti_barrier", 0) > 0:
        aura_parts.append(f"+{ops['aura_anti_barrier']} bonus damage against Taunt/Barriers")
    if ops.get("aura_burn", 0) > 0:
        aura_parts.append(f"+{ops['aura_burn']} On-Hit Burn on {tribe} allies")
    if ops.get("aura_poison", 0) > 0:
        aura_parts.append(f"+{ops['aura_poison']} On-Hit Poison on {tribe} allies")
    if ops.get("aura_bleed", 0) > 0:
        aura_parts.append(f"+{ops['aura_bleed']} On-Hit Bleed on {tribe} allies")
    if ops.get("aura_skill_disc", 0) > 0:
        aura_parts.append(f"-{ops['aura_skill_disc']} Active Skill Cost for {tribe} allies")
    if ops.get("aura_skill_power", 0) > 0:
        aura_parts.append(f"+{ops['aura_skill_power']} Active Skill Bonus for {tribe} allies")
    if ops.get("aura_spell_power", 0) > 0:
        aura_parts.append(f"+{ops['aura_spell_power']} Spell Damage (while {tribe} ally is on board)")
    if ops.get("aura_spell_ping", 0) > 0:
        aura_parts.append(f"Deal {ops['aura_spell_ping']} Enemy Commander dmg per Spell cast")
    if ops.get("aura_death_ping", 0) > 0:
        aura_parts.append(f"Deal {ops['aura_death_ping']} Enemy Commander dmg when a {tribe} ally dies")
    if ops.get("aura_weaken_opp", 0) > 0:
        aura_parts.append(f"-{ops['aura_weaken_opp']} ATK to all opposing enemy monsters")

    a_txt = "; ".join(aura_parts) if aura_parts else f"Empowers all your {tribe} allies"
    if summon_parts:
        return f"On Summon: {'; '.join(summon_parts)}.\nPassive Aura ({tribe} Allies Only): {a_txt}."
    return f"Passive Aura (All Your {tribe} Allies): {a_txt}."


def format_covenant_description(card: Dict[str, Any]) -> str:
    ops = card.get("covenant_ops") or {}
    rest: List[str] = []
    if ops.get("self_hp_init_loss", 0) > 0:
        rest.append(f"When played, your Commander immediately loses {ops['self_hp_init_loss']} HP")
    if ops.get("self_hp_cap", 0) > 0:
        rest.append(f"Your maximum Commander HP cannot exceed {ops['self_hp_cap']}")
    if ops.get("self_hp_turn", 0) > 0:
        rest.append(f"At the start of your turn, lose {ops['self_hp_turn']} Commander HP")
    if ops.get("self_hp_on_attack", 0) > 0:
        rest.append(f"Whenever one of your monsters attacks, lose {ops['self_hp_on_attack']} Commander HP")
    if ops.get("self_hp_extra_spell_dmg", 0) > 0:
        rest.append(f"Every Spell you cast also costs you {ops['self_hp_extra_spell_dmg']} Commander HP")
    if ops.get("ally_dmg_eot", 0) > 0:
        rest.append(f"At the end of your turn, ALL your monsters take {ops['ally_dmg_eot']} damage")
    if ops.get("self_atk_pen", 0) > 0:
        rest.append(f"ALL your monsters get -{ops['self_atk_pen']} ATK")
    if ops.get("self_def_pen", 0) > 0:
        rest.append(f"ALL your monsters get -{ops['self_def_pen']} DEF")
    if ops.get("self_atk_pct_pen", 0) > 0:
        rest.append(f"ALL your monsters lose {ops['self_atk_pct_pen']}% ATK")
    if ops.get("self_def_pct_pen", 0) > 0:
        rest.append(f"ALL your monsters lose {ops['self_def_pct_pen']}% DEF")
    if ops.get("self_def_cap", 0) > 0:
        rest.append(f"Your monsters' DEF cannot exceed {ops['self_def_cap']}")
    if ops.get("ban_self_spells"):
        rest.append("You cannot cast Magic Spells")
    if ops.get("ban_face_attack"):
        rest.append("Your monsters cannot attack the enemy Commander directly")
    if ops.get("ban_face_spell"):
        rest.append("Your Spells cannot deal direct damage to the enemy Commander")
    if ops.get("ban_normal_attack"):
        rest.append("Your monsters cannot perform normal attacks")
    if ops.get("ban_self_heal"):
        rest.append("Your Commander cannot recover HP")
    if ops.get("ban_self_extra_draw"):
        rest.append("You cannot draw extra cards (1 card per turn only)")
    if ops.get("ban_self_dots"):
        rest.append("Your cards cannot inflict Burn, Poison, or Bleed")
    if ops.get("ban_self_revive"):
        rest.append("You cannot revive monsters from your Graveyard")
    if ops.get("ban_skill_gt1"):
        rest.append("You cannot activate monster skills costing more than 1 Mana")
    if 0 < int(ops.get("ban_hand_monster_ge", 99)) < 99:
        rest.append(f"You cannot summon monsters costing {ops['ban_hand_monster_ge']} or more Mana")
    if ops.get("delay_leader_turn5"):
        rest.append("Your Commander Spirit aura stays locked until Turn 5")
    if ops.get("discard_hand_eot"):
        rest.append("At the end of your turn, discard all cards remaining in your hand")
    if ops.get("discard_cheapest_2t"):
        rest.append("Every 2nd turn, discard your cheapest card in hand")
    if ops.get("sac_every_2nd"):
        rest.append("Every 2nd turn, your weakest monster on the board is destroyed")
    if ops.get("skip_every_3rd"):
        rest.append("Every 3rd turn, you cannot play cards or attack")
    if ops.get("single_attacker_turn"):
        rest.append("Only 1 of your monsters can attack each turn")
    if 0 < int(ops.get("max_board_self", 6)) < 6:
        rest.append(f"Your board is limited to {ops['max_board_self']} monster slot(s)")
    if 0 < int(ops.get("max_hand_self", 7)) < 7:
        rest.append(f"Your maximum hand size is reduced to {ops['max_hand_self']} card(s)")
    if 0 < int(ops.get("max_mana_self", 10)) < 10:
        rest.append(f"Your maximum Mana is capped at {ops['max_mana_self']}")
    if 0 < int(ops.get("max_plays_turn", 99)) < 99:
        rest.append(f"You can play at most {ops['max_plays_turn']} card(s) per turn")
    if 0 < int(ops.get("max_summons_turn", 99)) < 99:
        rest.append(f"You can summon at most {ops['max_summons_turn']} monster(s) per turn")
    if ops.get("monster_tax_all", 0) > 0:
        rest.append(f"ALL your monsters cost +{ops['monster_tax_all']} extra Mana")
    if ops.get("monster_tax_high", 0) > 0:
        rest.append(f"Your monsters costing 5+ Mana cost +{ops['monster_tax_high']} extra Mana")
    if ops.get("spell_tax_all", 0) > 0:
        rest.append(f"ALL your Spells cost +{ops['spell_tax_all']} extra Mana")
    if ops.get("self_mana_tax_if_lt2", 0) > 0:
        rest.append(f"Lose {ops['self_mana_tax_if_lt2']} Mana at turn start if you control fewer than 2 monsters")
    if ops.get("turn_limit_lose", 0) > 0:
        rest.append(f"You must win within {ops['turn_limit_lose']} turns or lose immediately")
    if not rest:
        rest.append("No extra stat penalty (occupies your 1 Altar Covenant slot)")

    rew: List[str] = []
    if ops.get("rew_atk", 0) > 0:
        rew.append(f"ALL your monsters gain +{ops['rew_atk']} ATK")
    if ops.get("rew_def", 0) > 0:
        rew.append(f"ALL your monsters gain +{ops['rew_def']} DEF")
    if ops.get("rew_stat_pct", 0) > 0:
        rew.append(f"ALL your monsters gain +{ops['rew_stat_pct']}% ATK and DEF")
    if ops.get("rew_hp_turn", 0) > 0:
        rew.append(f"Heal +{ops['rew_hp_turn']} Commander HP at the start of every turn")
    if ops.get("rew_burn", 0) > 0:
        rew.append(f"ALL your monsters inflict +{ops['rew_burn']} Burn on hit")
    if ops.get("rew_poison", 0) > 0:
        rew.append(f"ALL your monsters inflict +{ops['rew_poison']} Poison on hit")
    if ops.get("rew_bleed", 0) > 0:
        rew.append(f"ALL your monsters inflict +{ops['rew_bleed']} Bleed on hit")
    if ops.get("rew_cleanse"):
        rew.append("Cleanses negative ailments from ALL your monsters each turn")
    if ops.get("rew_reflect", 0) > 0:
        rew.append(f"ALL your monsters gain +{ops['rew_reflect']} Damage Reflect")
    if ops.get("rew_reflect_pct", 0) > 0:
        rew.append(f"ALL your monsters reflect {ops['rew_reflect_pct']}% of combat damage")
    if ops.get("rew_leech_pct", 0) > 0:
        rew.append(f"ALL your monsters gain +{ops['rew_leech_pct']}% Life Leech (heals Commander)")
    if ops.get("rew_dmg_reduce", 0) > 0:
        rew.append(f"ALL your monsters take {ops['rew_dmg_reduce']} less damage per hit")
    if ops.get("rew_haste"):
        rew.append("ALL your monsters gain Rush (can attack immediately on summon)")
    if ops.get("rew_taunt"):
        rew.append("ALL your monsters gain Taunt")
    if ops.get("rew_extra_draw", 0) > 0:
        rew.append(f"Draw +{ops['rew_extra_draw']} extra card(s) every turn")
    if ops.get("rew_temp_mana", 0) > 0:
        rew.append(f"Gain +{ops['rew_temp_mana']} bonus temporary Mana every turn")
    if ops.get("rew_token_turn", 0) > 0:
        rew.append(f"Summon {ops['rew_token_turn']} Token(s) (4 ATK / 5 DEF) to empty slots each turn")
    if ops.get("rew_skill_disc", 0) > 0:
        rew.append(f"ALL your monsters' Active Skills cost -{ops['rew_skill_disc']} Mana")
    if ops.get("rew_spell_disc", 0) > 0:
        rew.append(f"ALL your Spells cost -{ops['rew_spell_disc']} Mana")
    if ops.get("rew_revive_disc", 0) > 0:
        rew.append(f"Revived allies refund +{ops['rew_revive_disc']} Mana")
    if ops.get("rew_skill_power", 0) > 0:
        rew.append(f"ALL your Active Skills deal +{ops['rew_skill_power']} bonus damage/healing")
    if ops.get("rew_spell_power", 0) > 0:
        rew.append(f"ALL your Spells deal +{ops['rew_spell_power']} bonus Spell Damage")
    if ops.get("rew_double_skill"):
        rew.append("ALL your monsters can activate their Active Skills twice per turn")
    if ops.get("rew_enemy_face", 0) > 0:
        rew.append(f"Deals {ops['rew_enemy_face']} direct damage to the enemy Commander each turn")
    if ops.get("rew_enemy_mana_loss", 0) > 0:
        rew.append(f"Locks {ops['rew_enemy_mana_loss']} enemy Mana on their next turn")
    if ops.get("rew_disrupt_eot", 0) > 0:
        rew.append("Every 2nd turn, discards 1 random card from enemy hand")
    if ops.get("rew_steal_copy", 0) > 0:
        rew.append("Every 2nd turn, copies 1 random card from enemy hand (-1 Mana)")
    if not rew:
        rew.append("Strengthens your board synergy")

    return f"Restriction: {'; '.join(rest)}.\nCovenant: {'; '.join(rew)}."


def format_spell_description(card: Dict[str, Any]) -> str:
    op = card.get("spell_ops") or {}
    k = str(op.get("kind", "dmg_single"))
    v1 = int(op.get("v1", 0))
    v2 = int(op.get("v2", 0))
    dur = max(1, int(op.get("dur", 1)))
    draw_n = int(op.get("draw", 0))
    draw_suffix = f" Draw {draw_n} card(s)." if draw_n > 0 else ""

    if k in ("exorcism", "counter_exorcism"):
        return "[Enemy Commander Spirit] Permanently banish the enemy's active Commander Spirit from the game."
    if k in ("betrayal", "counter_betrayal"):
        sd = int(op.get("self_dmg", 40))
        return f"[Enemy Commander] Pay {sd} HP to shatter the enemy's active Altar Covenant & disrupt their Spirit aura."
    if k in ("oblivion", "counter_oblivion"):
        return "[Enemy Altar Covenant] Shatter and destroy the enemy's active Altar Covenant immediately."
    if k in ("stand_alone", "counter_stand_alone"):
        return f"[Enemy Spirit & Covenant] Silence the enemy's Commander Spirit & Altar Covenant for {max(2, dur)} turns."

    if k == "dmg_single":
        parts = []
        if v1 > 0:
            parts.append(f"Deal {v1} magic damage to 1 enemy monster")
        if int(op.get("bonus_if_dmg", 0)) > 0:
            parts.append(f"(increases to {op['bonus_if_dmg']} damage if the enemy is already wounded)")
        fx = str(op.get("fx", "") or "")
        if fx:
            if fx in ("burn", "poison", "bleed", "weaken"):
                parts.append(f"inflict {max(2, v2)} {fx.title()}")
            else:
                parts.append(f"{fx.title()} it for {dur} turn(s)")
        if int(op.get("weaken", 0)) > 0:
            parts.append(f"reduce its ATK by -{op['weaken']}")
        if int(op.get("leech", 0)) > 0:
            parts.append(f"heal your Commander +{op['leech']} HP")
        if op.get("overkill"):
            parts.append("excess damage hits enemy Commander")
        if op.get("mana_on_kill"):
            parts.append("gain +1 Mana if it kills")
        cap_s = f" (Mana Cost <= {op['cap']})" if 0 < int(op.get("cap", 99)) < 99 else ""
        return f"[Single Enemy]{cap_s} {'; '.join(parts) or 'Strike 1 target enemy monster'}.{draw_suffix}"

    if k in ("aoe_enemy", "dmg_aoe"):
        cnt_lim = int(op.get("cnt", 0))
        scope = f"[Up to {cnt_lim} Strongest Enemies]" if cnt_lim > 1 else "[All Enemy Monsters]"
        parts = []
        gm = int(op.get("grave_mult", 0))
        if gm > 0:
            parts.append(f"Deal {gm} damage per Monster in your Graveyard (max {op.get('cap', 42)})")
        elif v1 > 0:
            parts.append(f"Deal {v1} damage to each targeted enemy")
        fx = str(op.get("fx", "") or "")
        if fx:
            if fx in ("burn", "poison", "bleed", "weaken"):
                parts.append(f"inflict {max(2, v2)} {fx.title()}")
            else:
                parts.append(f"{fx.title()} for {dur} turn(s)")
        if int(op.get("weaken", 0)) > 0:
            parts.append(f"weaken ATK by -{op['weaken']}")
        if int(op.get("bleed", 0)) > 0:
            parts.append(f"inflict {op['bleed']} Bleed")
        if op.get("root"):
            parts.append(f"Root for {dur} turn(s)")
        if op.get("silence"):
            parts.append(f"Silence for {dur} turn(s)")
        if op.get("face_match"):
            parts.append("also deal the same damage directly to the enemy Commander")
        elif int(op.get("face", 0)) > 0:
            parts.append(f"also deal {op['face']} damage directly to the enemy Commander")
        if op.get("leech"):
            parts.append("heal your Commander for 50% of total damage dealt")
        if int(op.get("heal", 0)) > 0:
            parts.append(f"heal your Commander +{op['heal']} HP")
        return f"{scope} {'; '.join(parts) or 'Strike enemy board'}.{draw_suffix}"

    if k == "cleave_enemy":
        parts = []
        if v1 > 0:
            parts.append(f"Deal {v1} damage to target enemy and both adjacent enemies")
        fx = str(op.get("fx", "") or "")
        if fx:
            if fx in ("burn", "poison", "bleed", "weaken"):
                parts.append(f"inflict {max(2, v2)} {fx.title()}")
            else:
                parts.append(f"{fx.title()} them for {dur} turn(s)")
        if int(op.get("weaken", 0)) > 0:
            parts.append(f"weaken ATK by -{op['weaken']}")
        if op.get("root") and fx != "root":
            parts.append(f"Root them for {dur} turn(s)")
        return f"[Target Enemy + Adjacent (Up to 3 Enemies)] {'; '.join(parts)}.{draw_suffix}"

    if k == "dmg_leader":
        bcap = int(op.get("board_atk_cap", 0))
        gm = int(op.get("grave_mult", 0))
        sd = int(op.get("self_dmg", 0))
        if bcap > 0:
            msg = f"Deal direct damage to enemy Commander equal to your board's total ATK (max {bcap})"
        elif gm > 0:
            msg = f"Deal {v1} direct damage to enemy Commander (+{gm} per card in Graveyard, max +60)"
        else:
            msg = f"Deal {v1} direct damage to the enemy Commander"
        if sd > 0:
            msg += f" (your Commander also takes {sd} self-damage)"
        return f"[Enemy Commander] {msg}.{draw_suffix}"

    if k == "heal_leader":
        parts = [f"Restore +{v1} Commander HP"]
        if int(op.get("max_hp", 0)) > 0:
            parts.append(f"+{op['max_hp']} Max HP")
        if op.get("cleanse"):
            parts.append("cleanse negative ailments on ALL allied monsters")
        return f"[Your Commander] {'; '.join(parts)}.{draw_suffix}"

    if k == "buff_ally":
        cnt = max(1, int(op.get("cnt", 1)))
        scope = "[Single Ally]" if cnt == 1 else f"[Up to {cnt} Allies]"
        target_phrase = "1 allied monster" if cnt == 1 else f"up to {cnt} allied monsters"
        parts = []
        if int(op.get("atk", 0)) > 0: parts.append(f"+{op['atk']} ATK")
        if int(op.get("deff", 0)) > 0: parts.append(f"+{op['deff']} DEF")
        if op.get("cleanse"): parts.append("Cleanse negative effects")
        if op.get("haste"): parts.append("Rush (attack this turn)")
        if op.get("taunt"): parts.append("Taunt")
        if op.get("stealth"): parts.append("Stealth")
        if op.get("imm"): parts.append("Status Immunity")
        if op.get("bypass"): parts.append("75% Commander Pierce")
        if int(op.get("reflect", 0)) > 0: parts.append(f"+{op['reflect']} Damage Reflect")
        if int(op.get("reflect_pct", 0)) > 0: parts.append(f"+{op['reflect_pct']}% Damage Reflection")
        if int(op.get("ev", 0)) > 0: parts.append(f"+{op['ev']}% Attack Dodge Evasion")
        if int(op.get("leech", 0)) > 0: parts.append(f"+{op['leech']}% Life Leech")
        if not parts:
            parts.append("combat fortification (+2 ATK / +2 DEF)")
        return f"{scope} Grant {target_phrase}: {', '.join(parts)}.{draw_suffix}"

    if k in ("aoe_ally", "buff_all_allies"):
        parts = []
        if int(op.get("atk", 0)) > 0: parts.append(f"+{op['atk']} ATK")
        if int(op.get("deff", 0)) > 0: parts.append(f"+{op['deff']} DEF")
        if op.get("full_heal"): parts.append("full DEF restore")
        if op.get("cleanse"): parts.append("Cleanse all negative ailments")
        if op.get("haste"): parts.append("Rush (attack this turn)")
        if op.get("imm"): parts.append("Status Immunity")
        if int(op.get("reflect", 0)) > 0: parts.append(f"+{op['reflect']} Damage Reflect")
        if int(op.get("reflect_pct", 0)) > 0: parts.append(f"+{op['reflect_pct']}% Damage Reflection")
        req_s = " (requires using an Active Skill first this turn)" if op.get("req_skill") else ""
        hp_s = f" Also heal your Commander +{op['hp']} HP." if int(op.get("hp", 0)) > 0 else ""
        body = f"Grant ALL allied monsters: {', '.join(parts)}{req_s}." if parts else ""
        return f"[All Allied Monsters] {body}{hp_s}{draw_suffix}".strip()

    if k == "boost_skills":
        parts = [f"Boost ALL your Active Skills this turn by +{int(op.get('v1', 6))} bonus damage/healing"]
        if int(op.get("disc", 0)) > 0:
            parts.append(f"reduce Active Skill Mana cost by -{op['disc']}")
        if int(op.get("mana", 0)) > 0:
            parts.append(f"gain +{op['mana']} temporary Mana")
        if op.get("refresh"):
            parts.append("reset Active Skill cooldowns on all your monsters")
        return f"[All Allied Monsters] {'; '.join(parts)}.{draw_suffix}"

    if k == "def_slam":
        pct = int(op.get("pct", 50))
        cap_v = int(op.get("cap", 99))
        if op.get("center_aoe"):
            return f"[All Enemies + Enemy Commander] Deal {pct}% of your Center allies' combined DEF (max {cap_v}) to ALL enemies AND the enemy Commander."
        if op.get("cleave"):
            return f"[Target Enemy + Adjacent] Deal {pct}% of your highest ally DEF (max {cap_v}) to target enemy and adjacent enemies."
        return f"[Single Strongest Enemy] Deal {pct}% of your highest ally DEF (max {cap_v}) to the strongest enemy monster."

    if k == "detonate_dots":
        mult = max(1, int(op.get("mult", 1)))
        ex = f" + {op['dmg']} extra damage" if int(op.get("dmg", 0)) > 0 else ""
        le = "; heal your Commander for damage dealt" if op.get("leech") else ""
        return f"[All Enemies] Immediately trigger all Burn, Poison & Bleed on all enemies x{mult}{ex}{le}.{draw_suffix}"

    if k == "melt_enemy_def":
        pct = int(op.get("pct", 50))
        scope = "[All Enemy Monsters]" if op.get("aoe") else "[Single Enemy]"
        target_w = "ALL enemies" if op.get("aoe") else "1 target enemy"
        parts = [f"Cut {target_w}'s DEF by {pct}%"]
        if int(op.get("dmg", 0)) > 0: parts.append(f"deal {op['dmg']} damage")
        if int(op.get("poison", 0)) > 0: parts.append(f"inflict {op['poison']} Poison")
        if int(op.get("bleed", 0)) > 0: parts.append(f"inflict {op['bleed']} Bleed")
        if op.get("silence"): parts.append(f"Silence for {dur} turn(s)")
        return f"{scope} {'; '.join(parts)}.{draw_suffix}"

    if k == "execute_enemy":
        cap_v = int(op.get("cap", 999))
        fb = int(op.get("fallback", 20))
        parts = []
        if op.get("sac"):
            parts.append("Sacrifice your strongest ally to")
        if cap_v >= 999:
            parts.append("instantly destroy 1 enemy monster")
        else:
            parts.append(f"instantly destroy 1 enemy with DEF <= {cap_v} (or deal {fb} damage if higher)")
        if int(op.get("splash", 0)) > 0:
            parts.append(f"then deal {op['splash']} damage to ALL enemy monsters")
        if int(op.get("poison_all", 0)) > 0:
            parts.append(f"then inflict {op['poison_all']} Poison on ALL enemy monsters")
        return f"[Single Enemy{' + All Enemies' if op.get('splash') or op.get('poison_all') else ''}] {' '.join(parts)}.{draw_suffix}"

    if k == "mind_control":
        cnt = max(1, int(op.get("cnt", 1)))
        scope = "[Single Enemy]" if cnt == 1 else f"[Up to {cnt} Enemies]"
        perm_s = "permanently" if op.get("perm") else "until end of turn"
        cap_s = f" (Cost <= {op['cap']})" if 0 < int(op.get("cap", 99)) < 99 else ""
        dbl_s = " with Double Strike" if op.get("dbl") else ""
        return f"{scope} Seize control of {cnt} enemy monster(s){cap_s} {perm_s}{dbl_s} onto your board."

    if k == "clone_board":
        cnt = max(1, int(op.get("cnt", 1)))
        pct = int(op.get("pct", 100))
        src_s = "enemy" if op.get("from_enemy") else "allied"
        cap_s = f" (Cost <= {op['cap']})" if 0 < int(op.get("cap", 99)) < 99 else ""
        mods = []
        if op.get("haste"): mods.append("Rush")
        if op.get("stealth"): mods.append("Stealth")
        mod_s = f" with {' & '.join(mods)}" if mods else ""
        return f"[Single Ally -> Board] Summon {cnt} clone(s) of a {src_s} monster{cap_s} at {pct}% stats{mod_s} in empty slot(s)."

    if k == "doppelganger_spell":
        cap_s = f" (Cost <= {op['cap']})" if 0 < int(op.get("cap", 99)) < 99 else ""
        h_s = " with Rush" if op.get("haste") else ""
        return f"[Allied Board] Summon an exact copy of the strongest enemy monster{cap_s}{h_s} onto your board."

    if k == "grant_double_strike":
        cnt = max(1, int(op.get("cnt", 1)))
        scope = "[All Allied Monsters]" if cnt >= 6 else ("[Single Ally]" if cnt == 1 else f"[Up to {cnt} Allies]")
        atk_s = f" and +{op['atk']} Temp ATK" if int(op.get("atk", 0)) > 0 else ""
        mana_s = f" Gain +{op['mana']} temporary Mana." if int(op.get("mana", 0)) > 0 else ""
        who = "ALL allied monsters" if cnt >= 6 else f"{cnt} allied monster(s)"
        return f"{scope} Grant {who} Double Strike (attacks twice this turn){atk_s}.{mana_s}"

    if k == "double_skill_1t":
        cnt = max(1, int(op.get("cnt", 1)))
        scope = "[All Allied Monsters]" if cnt >= 6 else ("[Single Ally]" if cnt == 1 else f"[Up to {cnt} Allies]")
        who = "ALL allied monsters" if cnt >= 6 else f"{cnt} allied monster(s)"
        parts = [f"Allow {who} to use Active Skills twice this turn"]
        if op.get("dbl_atk"): parts.append("also grant Double Strike")
        if op.get("free"): parts.append("make Active Skills free (-5 Mana) this turn")
        if int(op.get("mana", 0)) > 0: parts.append(f"gain +{op['mana']} temporary Mana")
        return f"{scope} {'; '.join(parts)}."

    if k == "recall_spell":
        cnt = max(1, int(op.get("cnt", 1)))
        is_en = bool(op.get("enemy"))
        scope = ("[Single Enemy]" if cnt == 1 else f"[Up to {cnt} Enemies]") if is_en else ("[Single Ally]" if cnt == 1 else f"[Up to {cnt} Allies]")
        cap_s = f" (Cost <= {op['cap']})" if 0 < int(op.get("cap", 99)) < 99 else ""
        who = f"{cnt} enemy monster(s){cap_s} to opponent's hand" if is_en else f"{cnt} allied monster(s){cap_s} to your hand"
        extras = []
        if int(op.get("hp", 0)) > 0: extras.append(f"heal Commander +{op['hp']} HP")
        if int(op.get("mana", 0)) > 0: extras.append(f"gain +{op['mana']} Temp Mana")
        if op.get("spawn"): extras.append(f"spawn a {op['spawn'][0]}/{op['spawn'][1]} Token")
        ex_s = f"; {'; '.join(extras)}" if extras else ""
        return f"{scope} Return {who}{ex_s}."

    if k in ("revive_board", "revive_grave"):
        cnt = max(1, int(op.get("cnt", 1)))
        cap_s = f" (Cost <= {op['cap']})" if 0 < int(op.get("cap", 99)) < 99 else ""
        src_s = "either player's Graveyard" if op.get("from_enemy") else "your Graveyard"
        mods = []
        if op.get("haste"): mods.append("Rush")
        if int(op.get("atk", 0)) > 0: mods.append(f"+{op['atk']} ATK")
        mod_s = f" with {' & '.join(mods)}" if mods else ""
        hp_s = f" Restore +{op['hp']} Commander HP." if int(op.get("hp", 0)) > 0 else ""
        return f"[Graveyard -> Allied Board] Revive {cnt} fallen monster(s){cap_s} from {src_s} directly to your board{mod_s}.{hp_s}"

    if k == "grave_to_hand":
        cnt = max(1, int(op.get("cnt", 1)))
        disc = int(op.get("disc", 1))
        parts = [f"Return {cnt} card(s) from your Graveyard to hand costing -{disc} Mana"]
        if int(op.get("hp_cost", 0)) > 0: parts.append(f"costs {op['hp_cost']} Commander HP")
        if int(op.get("hp", 0)) > 0: parts.append(f"heal +{op['hp']} Commander HP")
        return f"[Your Graveyard -> Hand] {'; '.join(parts)}."

    if k == "copy_enemy_hand":
        cnt = max(1, int(op.get("cnt", 1)))
        disc = int(op.get("disc", 1))
        return f"[Enemy Hand -> Your Hand] Copy {cnt} random card(s) from the enemy's hand (costing -{disc} Mana).{draw_suffix}"

    if k == "spawn_tokens":
        cnt = max(1, int(op.get("cnt", 2)))
        ta = v1 if v1 > 0 else 5
        td = v2 if v2 > 0 else 5
        sac_s = "Sacrifice 1 ally, then summon" if op.get("sac") else "Summon"
        h_s = " with Rush" if op.get("haste") else ""
        atk_s = f" All your monsters gain +{op['atk']} ATK this turn." if int(op.get("atk", 0)) > 0 else ""
        return f"[Allied Board] {sac_s} {cnt} Swarm Token(s) ({ta} ATK / {td} DEF){h_s} in empty slots.{atk_s}"

    if k == "pure_draw":
        parts = [f"Draw {max(1, draw_n or v1 or 2)} card(s)"]
        if int(op.get("hp", 0)) > 0: parts.append(f"heal Commander +{op['hp']} HP")
        if int(op.get("mana", 0)) > 0: parts.append(f"gain +{op['mana']} Temp Mana")
        if int(op.get("disc", 0)) > 0: parts.append("reduce the drawn card's Mana cost by 1")
        return f"[Your Deck -> Hand] {'; '.join(parts)}."

    if k == "temp_mana":
        parts = [f"Gain +{max(1, v1 or 2)} temporary Mana this turn"]
        if int(op.get("sp", 0)) > 0: parts.append(f"+{op['sp']} bonus Spell Damage this turn")
        if int(op.get("hp_cost", 0)) > 0: parts.append(f"costs {op['hp_cost']} Commander HP")
        return f"[Your Commander] {'; '.join(parts)}.{draw_suffix}"

    if k == "perm_mana":
        parts = [f"Gain +{max(1, v1 or 1)} permanent Max Mana and +1 current Mana"]
        if op.get("sac"): parts.append("requires sacrificing 1 allied monster")
        if int(op.get("hp_cost", 0)) > 0: parts.append(f"costs {op['hp_cost']} Commander HP")
        if int(op.get("hp_heal", 0)) > 0: parts.append(f"restores +{op['hp_heal']} Commander HP")
        return f"[Your Commander] {'; '.join(parts)}.{draw_suffix}"

    if k == "drain_enemy_mana":
        parts = [f"Lock {max(1, v1 or 2)} enemy Mana on their next turn"]
        if int(op.get("gain", 0)) > 0: parts.append(f"you gain +{op['gain']} temporary Mana")
        if op.get("freeze"): parts.append("also Freeze the strongest enemy monster for 1 turn")
        return f"[Enemy Commander] {'; '.join(parts)}."

    if k == "reduce_enemy_max_mana":
        parts = [f"Permanently reduce the enemy Commander's Max Mana by -{max(1, v1 or 1)}"]
        if int(op.get("dmg", 0)) > 0: parts.append(f"deal {op['dmg']} damage to enemy Commander")
        if op.get("silence_all"): parts.append(f"Silence ALL enemies for {dur}T")
        if op.get("root_all"): parts.append(f"Root ALL enemies for {max(2, dur)}T")
        return f"[Enemy Commander & Board] {'; '.join(parts)}."

    if k == "echo_next_spell":
        sp_s = f" (+{v1} bonus Spell Damage)" if v1 > 0 else ""
        return f"[Next Spell You Cast] The next Spell you cast this turn automatically triggers twice{sp_s}.{draw_suffix}"

    if k == "random_bolts":
        cnt = max(1, int(op.get("cnt", 4)))
        dmg = int(op.get("dmg", 8))
        d_s = " Reduce Mana cost of Spells in your hand to 1." if op.get("disc_spells_to_1") else ""
        return f"[Random Enemies / Enemy Commander] Fire {cnt} random lightning bolts dealing {dmg} damage each to enemy monsters or enemy Commander.{d_s}"

    if k == "polymorph":
        cap_s = f" (Cost <= {op['cap']})" if 0 < int(op.get("cap", 99)) < 99 else ""
        return f"[Single Enemy] Transform 1 enemy monster{cap_s} permanently into a harmless 1 ATK / 1 DEF Sheep Token."

    if k == "pull_hook_spell":
        parts = ["Pull a Flank enemy monster into the opposing Center lane"]
        if int(op.get("burn", 0)) > 0: parts.append(f"inflict {op['burn']} Burn")
        if op.get("root"): parts.append("Root it for 1 turn")
        return f"[Single Enemy Flank] {'; '.join(parts)}.{draw_suffix}"

    if k == "spy_plant_spell":
        p_s = " & Poison" if op.get("poison") else ""
        fb = int(op.get("fallback_dmg", 14))
        return f"[Empty Enemy Slot / Single Enemy] Plant a Spy Parasite ({v1 or 14} DEF, deals {v2 or 3}/turn{p_s} to adjacent enemies) on an empty enemy lane (or deal {fb} dmg if full)."

    if k == "shifting_curse":
        return f"[Single Enemy -> Jumps on Death] Inflict a {v1 or 5}-damage Curse that jumps to another monster when its host dies."

    if k == "solar_sacrifice":
        pct = int(op.get("pct", 150))
        return f"[Single Ally -> Single Enemy] Destroy your strongest ally to deal {pct}% of its ATK as damage to the strongest enemy (or enemy Commander)."

    if k == "stat_flip":
        bd = int(op.get("bonus_def", 0))
        bd_s = f" with +{bd} bonus DEF" if bd > 0 else ""
        hp_s = f" Restore +{op['hp']} Commander HP." if int(op.get("hp", 0)) > 0 else ""
        if op.get("twin"):
            return f"[Up to 2 Monsters] Swap current ATK and DEF on 2 allied monsters{bd_s}.{hp_s}"
        return f"[Single Monster] Swap current ATK and DEF of 1 non-Barrier monster{bd_s}.{hp_s}"

    if k == "swap_atk_enemy":
        return "[Single Ally <-> Single Enemy] Swap base ATK between your strongest monster and the strongest enemy monster."

    if k == "swap_lanes":
        atk_b = int(op.get("atk", 4))
        def_b = int(op.get("deff", 0))
        buff_s = f"+{atk_b} ATK" + (f" / +{def_b} DEF" if def_b > 0 else "")
        return f"[Single Ally] Swap an allied monster into the opposite-side lane and grant it {buff_s}."

    if k == "swarm_bite":
        return f"[All Lanes / Enemy Board] Each allied monster deals {v1 or 4} direct damage to the enemy across from it (or hits enemy Commander if unblocked)."

    if k == "time_rewind":
        return f"[All Allies & Commander] Restore all allied monsters to their previous turn's DEF, cleanse all ailments, and heal +{op.get('hp', 35)} Commander HP."

    if k == "trigger_lb":
        return "[Single Ally] Trigger an allied monster's Last Breath ability immediately without destroying it (or deal 8 damage & heal +10 HP)."

    if k == "hand_discard_spell":
        dmg_s = f" and deal {op['dmg']} damage to the enemy Commander" if int(op.get("dmg", 0)) > 0 else ""
        return f"[Enemy Hand & Commander] Force enemy to discard {max(1, v1)} random card(s){dmg_s}."

    if k == "deck_burn_spell":
        parts = [f"Discard the top {max(1, v1 or 4)} cards from the enemy's deck"]
        if int(op.get("burn", 0)) > 0: parts.append(f"inflict {op['burn']} Burn on ALL enemies")
        if int(op.get("weaken", 0)) > 0: parts.append(f"weaken ALL enemies by -{op['weaken']} ATK")
        return f"[Enemy Deck & Board] {'; '.join(parts)}."

    return f"[Battlefield] Instant tactical magic effect ({k.replace('_', ' ').title()}).{draw_suffix}"


def build_unity_cards() -> List[Dict[str, Any]]:
    with open(V2_JSON_PATH, "r", encoding="utf-8") as f:
        v2_data = json.load(f)

    unity_cards: List[Dict[str, Any]] = []
    for raw in v2_data["cards"]:
        cid = int(raw["id"])
        ctype = str(raw["type"])
        tier_num = int(raw.get("tier", 1))
        tier_title = TIER_TITLES.get(tier_num, f"Tier {tier_num}")
        elem = raw.get("element_name", "None")
        if elem == "None":
            elem = "Fire" if ctype == "monster" else "Arcane"
        tribe = raw.get("tribe_name", "None")
        if tribe == "None":
            tribe = ""
        playstyle = raw.get("playstyle_name", "Free")
        role = raw.get("role_name", "None")
        if role == "None":
            role = ctype.capitalize()

        passives_list: List[str] = []
        actives_list: List[str] = []
        v2_ops: Dict[str, Any] = {}

        if ctype == "environment":
            card_type_enum = 2
            env_id = int(raw.get("env_id", cid - 1))
            desc = ENV_DESCRIPTIONS.get(env_id, f"Shared {elem} Battlefield Arena (1 Mana).")
            v2_ops = {"env_id": env_id}
        elif ctype == "leader":
            card_type_enum = 3
            desc = format_leader_description(raw)
            v2_ops = raw.get("leader_ops") or {}
        elif ctype == "covenant":
            card_type_enum = 4
            desc = format_covenant_description(raw)
            v2_ops = raw.get("covenant_ops") or {}
        elif ctype == "spell":
            card_type_enum = 1
            desc = format_spell_description(raw)
            v2_ops = raw.get("spell_ops") or {}
        else:
            card_type_enum = 0
            for p_obj in raw.get("passives", []):
                passives_list.append(format_passive_item(p_obj))
            for a_obj in raw.get("actives", []):
                actives_list.append(format_active_item(a_obj))
            v2_ops = {
                "is_barrier": bool(raw.get("is_barrier", False)),
                "is_all_attack": bool(raw.get("is_all_attack", False)),
                "passives": raw.get("passives", []),
                "actives": raw.get("actives", []),
            }
            desc_parts = []
            if raw.get("is_barrier"):
                desc_parts.append("[Neutral Barrier • 0 ATK Locked]")
            elif raw.get("is_all_attack"):
                desc_parts.append("[All-Attack Unit • ATK Locked]")
            if passives_list:
                desc_parts.append("Passives: " + " | ".join(passives_list))
            if actives_list:
                desc_parts.append("Actives: " + " | ".join(actives_list))
            if not desc_parts:
                desc_parts.append(f"Pure {elem} {tribe} {role} ({playstyle} Style) with high raw combat stats.")
            desc = " • ".join(desc_parts)

        passives_text = " | ".join(passives_list) if passives_list else "None"
        active_skill_text = " | ".join(actives_list) if actives_list else (desc if ctype == "spell" else "None")

        # Determine SpellTargetMode for spells
        spell_target_mode = 0  # Global
        spell_power = int(raw.get("atk", 0))
        if ctype == "spell":
            sp_ops = raw.get("spell_ops") or {}
            sk = str(sp_ops.get("kind", "dmg_single"))
            spell_power = int(sp_ops.get("v1", 12))
            if sk in ("dmg_single", "execute_enemy", "polymorph", "pull_hook_spell", "mind_control",
                      "shifting_curse", "cleave_enemy", "freeze_enemy", "silence_enemy",
                      "burn_enemy", "poison_enemy", "bleed_enemy"):
                spell_target_mode = 1  # Enemy
            elif sk == "melt_enemy_def" and not sp_ops.get("aoe"):
                spell_target_mode = 1  # Enemy
            elif sk == "def_slam" and (sp_ops.get("cleave") or not sp_ops.get("center_aoe")):
                spell_target_mode = 1  # Enemy
            elif sk == "recall_spell":
                spell_target_mode = 1 if sp_ops.get("enemy") else 2
            elif sk in ("buff_ally", "grant_double_strike", "double_skill_1t", "trigger_lb", "swap_lanes", "swap_atk_enemy"):
                spell_target_mode = 2  # Ally
            elif sk == "clone_board" and not sp_ops.get("from_enemy"):
                spell_target_mode = 2  # Ally
            elif sk == "stat_flip":
                spell_target_mode = 3  # Any

        unity_cards.append({
            "id": cid,
            "name": str(raw["name"]),
            "cardType": card_type_enum,
            "card_type": ctype,
            "element": elem,
            "tribe": tribe,
            "playstyle": playstyle,
            "group": elem,
            "group_en": elem,
            "role": role,
            "tier": tier_title,
            "tier_title": tier_title,
            "tier_num": tier_num,
            "cost": int(raw.get("mana", 1)),
            "powerCost": 0,
            "atk": 0 if raw.get("is_barrier", False) else int(raw.get("atk", 0)),
            "def": int(raw.get("def", 0)),
            "is_barrier": bool(raw.get("is_barrier", False)),
            "is_all_attack": bool(raw.get("is_all_attack", False)),
            "passives_text": passives_text,
            "active_skill": active_skill_text,
            "passives": passives_list,
            "active_skills": actives_list,
            "description": desc,
            "spellType": cid if ctype == "spell" else 0,
            "spellTargetMode": spell_target_mode,
            "spellPower": spell_power,
            "v2_ops_json": json.dumps(v2_ops, ensure_ascii=False),
            "p_score": float(raw.get("p_cnt", 0) * 2.5),
            "a_score": float(raw.get("a_cnt", 0) * 3.0),
            "win_rate": 50.0,
        })

    return unity_cards


def load_settled_or_default(model_id: str, fallback_ids: List[int]) -> List[int]:
    from engine.card_model import DECK_SIZE, extract_settled_deck_ids
    p = os.path.join(SAVED_MODELS_DIR, model_id, "settled_deck.json")
    if os.path.isfile(p):
        try:
            with open(p, "r", encoding="utf-8") as f:
                d = json.load(f)
            ids = extract_settled_deck_ids(d, expected_len=DECK_SIZE)
            if len(ids) == DECK_SIZE:
                return ids
        except Exception:
            pass
    return fallback_ids


def build_default_40_deck(cards: List[Dict[str, Any]], filter_fn, env_id: int = 1, leader_id: int = 11, cov_id: int = 71) -> List[int]:
    from engine.card_model import DECK_SIZE
    deck: List[int] = [env_id, env_id, leader_id, cov_id]
    pool = [c["id"] for c in cards if filter_fn(c) and c["id"] not in (env_id, leader_id, cov_id)]
    for cid in pool:
        if len(deck) >= DECK_SIZE:
            break
        deck.append(cid)
        if len(deck) < DECK_SIZE:
            deck.append(cid)
    # Pad if needed
    for c in cards:
        if len(deck) >= DECK_SIZE:
            break
        if c["card_type"] == "monster" and deck.count(c["id"]) < 2:
            deck.append(c["id"])
    return deck[:DECK_SIZE]


def export_all() -> None:
    os.makedirs(UNITY_RESOURCES_DIR, exist_ok=True)
    unity_cards = build_unity_cards()

    # 1. Write UnityGame/Assets/Resources/cards_10000.json
    wrapper = {"cards": unity_cards}
    with open(UNITY_CARDS_JSON, "w", encoding="utf-8") as f:
        json.dump(wrapper, f, indent=2, ensure_ascii=False)
    print(f"[OK] Exported {len(unity_cards)} V2 cards to: {UNITY_CARDS_JSON}")

    # 2. Build V2 Champion & Archetype Decks (40 cards each, max 2 copies per card)
    gora_fb = build_default_40_deck(unity_cards, lambda c: c["card_type"] in ("monster", "spell") and c["element"] in ("Fire", "Electric", "Dark"), env_id=1, leader_id=17, cov_id=91)
    navi_fb = build_default_40_deck(unity_cards, lambda c: c["card_type"] in ("monster", "spell") and c["element"] in ("Water", "Ice", "Light"), env_id=2, leader_id=11, cov_id=71)
    fire_fb = build_default_40_deck(unity_cards, lambda c: c["card_type"] == "monster" and c["element"] == "Fire", env_id=1, leader_id=17, cov_id=91)
    water_fb = build_default_40_deck(unity_cards, lambda c: c["card_type"] == "monster" and c["element"] == "Water", env_id=2, leader_id=11, cov_id=71)
    earth_fb = build_default_40_deck(unity_cards, lambda c: c["card_type"] == "monster" and c["element"] == "Earth", env_id=6, leader_id=35, cov_id=111)
    ghosts_fb = build_default_40_deck(unity_cards, lambda c: c["card_type"] == "monster" and c["tribe"] == "Ghosts", env_id=7, leader_id=23, cov_id=141)

    gora_ids = load_settled_or_default("free_01", gora_fb)
    navi_ids = load_settled_or_default("free_02", navi_fb)
    fire_ids = load_settled_or_default("env_fire", fire_fb)
    water_ids = load_settled_or_default("env_water", water_fb)
    earth_ids = load_settled_or_default("env_earth", earth_fb)
    ghosts_ids = load_settled_or_default("tribe_ghosts", ghosts_fb)

    champ_payload = {
        "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "training_matches_analyzed": 1470,
        "gora": {
            "name": "Gora (Free_01 Vanguard AI)",
            "title": "V2 Neural Settled Deck (40 Cards • Max 2 Copies)",
            "combat_style": "Aggressive & Tactical Tempo",
            "description": "Trained across the 1,470-card V2 database under the 37 Constitution Rules.",
            "card_ids": gora_ids,
        },
        "navi": {
            "name": "Navi (Free_02 Apex AI)",
            "title": "V2 Neural Settled Deck (40 Cards • Max 2 Copies • Disjoint from Gora)",
            "combat_style": "Control & Synergy Mastery",
            "description": "Trained across the 1,470-card V2 database with zero card overlap against Gora.",
            "card_ids": navi_ids,
        },
        "archetypes": {
            "fire_aggro": {
                "name": "Fire Domain Settled Deck",
                "title": "Fire Environment Specialist (40 Cards)",
                "combat_style": "Burn & Ignition",
                "description": "Settled deck from [Env] Fire Domain model.",
                "card_ids": fire_ids,
            },
            "water_control": {
                "name": "Water Domain Settled Deck",
                "title": "Water Environment Specialist (40 Cards)",
                "combat_style": "Tidal Sustain & Control",
                "description": "Settled deck from [Env] Water Domain model.",
                "card_ids": water_ids,
            },
            "granite_bastion_stalemate": {
                "name": "Earth Domain Settled Deck",
                "title": "Earth Fortress & Reflect (40 Cards)",
                "combat_style": "Solid Fortress",
                "description": "Settled deck from [Env] Earth Domain model.",
                "card_ids": earth_ids,
            },
            "shadow_necromancy": {
                "name": "Ghosts Clan Settled Deck",
                "title": "Ghosts Tribal Necromancy (40 Cards)",
                "combat_style": "Graveyard & Mirage",
                "description": "Settled deck from [Tribe] Ghosts model.",
                "card_ids": ghosts_ids,
            },
        },
    }

    for path in (UNITY_CHAMP_RES_JSON, UNITY_CHAMP_EXT_JSON):
        with open(path, "w", encoding="utf-8") as f:
            json.dump(champ_payload, f, indent=2, ensure_ascii=False)
        print(f"[OK] Exported V2 Champion Decks to: {path}")

    # 3. Export ALL 42 Trained Neural Brains (`V2Brains/<model_id>.bytes`) + `v2_roster_42.json`
    export_42_neural_brains_and_roster()


def _write_brain_binary(fighter_state: Dict[str, Any], out_path: str) -> int:
    """
    Writes FighterNet(OBS_DIM=220, 256, 128, ACTION_DIM=62) weights into a compact
    little-endian binary format (`V2BR` header + raw float32 arrays) readable natively
    in Unity C# with zero external libraries (~383 KB per model).
    """
    import numpy as np

    keys = [
        "fc1.weight", "fc1.bias",
        "ln1.weight", "ln1.bias",
        "fc2.weight", "fc2.bias",
        "ln2.weight", "ln2.bias",
        "policy_head.weight", "policy_head.bias",
        "value_head.weight", "value_head.bias",
    ]
    w1 = fighter_state["fc1.weight"].detach().cpu().numpy().astype("<f4")
    w2 = fighter_state["fc2.weight"].detach().cpu().numpy().astype("<f4")
    wp = fighter_state["policy_head.weight"].detach().cpu().numpy().astype("<f4")
    h1, obs_dim = int(w1.shape[0]), int(w1.shape[1])
    h2 = int(w2.shape[0])
    act_dim = int(wp.shape[0])

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "wb") as f:
        f.write(b"V2BR")
        f.write(struct.pack("<5I", 1, obs_dim, h1, h2, act_dim))
        for k in keys:
            arr = np.ascontiguousarray(fighter_state[k].detach().cpu().numpy(), dtype="<f4")
            f.write(arr.tobytes())
    return os.path.getsize(out_path)


def export_42_neural_brains_and_roster() -> None:
    """Exports all 42 Arena_Lab_V2 neural FighterNet brains & 40-card settled decks into Unity."""
    import numpy as np
    from engine.ai_brain import ModelBrain
    from engine.card_model import DECK_SIZE, extract_settled_deck_ids, get_card_db
    from engine.roster_40 import ROSTER_40, build_legal_card_mask

    db = get_card_db()
    os.makedirs(UNITY_BRAINS_DIR, exist_ok=True)

    roster_stats: Dict[str, Any] = {}
    for cand in (LOGS_ROSTER_PATH, LOGS_ROSTER_PATH + ".bak"):
        if os.path.isfile(cand):
            try:
                with open(cand, "r", encoding="utf-8") as f:
                    roster_stats = json.load(f)
                break
            except Exception:
                pass

    models_out: List[Dict[str, Any]] = []
    total_bytes = 0
    rng = np.random.default_rng(2026)

    for spec in ROSTER_40:
        mid = spec.model_id
        brain = ModelBrain.load_or_create(mid, db, use_warm_start=False)

        # Export exact 220-dim FighterNet binary weights to BOTH Unity Resources & live Arena_Lab_V2 folder!
        bin_path = os.path.join(UNITY_BRAINS_DIR, f"{mid}.bytes")
        total_bytes += _write_brain_binary(brain.fighter.state_dict(), bin_path)
        live_bin_path = os.path.join(SAVED_MODELS_DIR, mid, "brain_unity.bytes")
        _write_brain_binary(brain.fighter.state_dict(), live_bin_path)

        # Load exact 40-card settled deck (or build deterministic settled deck from trained drafter)
        deck_ids: List[int] = []
        s_path = os.path.join(SAVED_MODELS_DIR, mid, "settled_deck.json")
        if os.path.isfile(s_path):
            try:
                with open(s_path, "r", encoding="utf-8") as f:
                    sdata = json.load(f)
                deck_ids = extract_settled_deck_ids(sdata, expected_len=DECK_SIZE)
            except Exception:
                pass

        if len(deck_ids) != DECK_SIZE:
            lmask = build_legal_card_mask(spec, db)
            deck_ids = [int(x) for x in brain.drafter.build_deck(lmask, spec.required_card_id, deterministic=True, rng=rng)]

        st = roster_stats.get(mid, {})
        matches = max(int(brain.matches_trained), int(st.get("matches", 0)))
        wins = int(st.get("wins", 0))
        elo = float(st.get("elo", 1200.0))
        win_rate = round(100.0 * wins / matches, 1) if (matches > 0 and wins > 0) else 50.0

        models_out.append({
            "model_id": mid,
            "display_name": spec.display_name,
            "category": spec.category,
            "matches": matches,
            "elo": round(elo, 1),
            "win_rate": win_rate,
            "brain_resource": f"V2Brains/{mid}",
            "card_ids": deck_ids,
        })

    payload = {
        "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "obs_dim": 220,
        "action_dim": 62,
        "total_models": len(models_out),
        "models": models_out,
    }
    for path in (UNITY_ROSTER42_RES_JSON, UNITY_ROSTER42_EXT_JSON, UNITY_ROSTER41_RES_JSON, UNITY_ROSTER41_EXT_JSON):
        with open(path, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2, ensure_ascii=False)
        print(f"[OK] Exported {len(models_out)} Neural Brains ({total_bytes / (1024*1024):.2f} MB) + Roster to: {path}")


export_41_neural_brains_and_roster = export_42_neural_brains_and_roster


if __name__ == "__main__":
    export_all()
