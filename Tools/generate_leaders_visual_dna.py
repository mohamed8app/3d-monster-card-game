# -*- coding: utf-8 -*-
"""
Leader Summoned War-Spirit Visual DNA Generator — Deck of Veils (V4.2)
Built on the approved #11 Dawnkeeper Celestia breakthrough:
  1. Full-bleed 1:1 Square late-1990s dark-fantasy oil paintings (NO blueprint attachment, NO circular border
     choking Gemini — Card_Art_Assistant automatically crops every 1:1 image into an exact 922px circular
     medallion with a uniform slender beveled antique-metal ring inside 1024x1024 RGBA PNG!).
  2. Summoned Ancestral War-Spirit soul: every Leader is a fallen legendary war-commander invoked from
     a talisman (lower armor/mantle dissolves softly into rising embers, ash, mist, or spirit-wisps;
     glowing spirit-eyes break realistic photography).
  3. 80 COMPLETELY UNIQUE Playstyle Command & Support Actions (10 Playstyles x 8 distinct actions each = 0 repeats!)
     so every Leader's buff and battlefield role is instantly readable at a glance.
  4. Zero royal museum king portraits, zero screaming open-mouth clones, zero literal Earth animals,
     zero word 'portrait' (strict 1:1 square aspect ratio).

Outputs:
  - C:\\Users\\mohamed\\Desktop\\شيت_القادة_80_V4_Replace.xlsx (80 rows, sorted by numeric ID, Card_Art_Assistant ready)
  - d:\\deck game\\Docs\\leaders_visual_manifest.json
"""

from __future__ import annotations

import collections
import json
import os
import re
from typing import Any

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill

from family_80_distinct_forms import FAMILY_10_FORMS

CARDS_JSON = r"d:\deck game\UnityGame\Assets\Resources\cards_10000.json"
CARDS_AR_JSON = r"d:\deck game\UnityGame\Assets\Resources\Data\cards_ar.json"
FAMILIES_DNA_JSON = r"d:\deck game\Docs\families_80_visual_dna.json"
MANIFEST_JSON = r"d:\deck game\Docs\leaders_visual_manifest.json"
DESKTOP_LEADERS_XLSX = os.path.join(os.path.expanduser("~"), "Desktop", "شيت_القادة_80_V4_Replace.xlsx")

PROMPT_VERSION = "v4.2-leaders-80-unique-war-spirit-actions"

# 10 Playstyles x 8 COMPLETELY DISTINCT, instantly readable battlefield command & support actions (80 unique!)
PLAYSTYLE_8_ACTIONS: dict[str, list[tuple[str, str]]] = {
    "Pyro": [
        ("Blazing Charge Spear", "raising a blazing ember-tipped war-spear diagonally forward as dry fire-sparks stream from its tip, rallying the clan to an incendiary charge"),
        ("Ignited War-Banner", "hoisting a scorched tattered war-banner whose edges erupt in roaring crimson-gold embers to ignite battlefield fury"),
        ("Molten Blade Tempering", "running a gauntleted hand along a heavy war-blade as intense white-gold forge-heat ignites down its steel edge"),
        ("Incendiary Strike Launch", "thrusting an outstretched hand forward to hurl a focused spear of dry crimson flame directly toward enemy lines"),
        ("Burning War-Drum Signal", "striking a scarred iron war-gong with a glowing gauntlet, sending a shockwave of dry orange cinders across the air"),
        ("Solar Fire-Pillar Call", "raising one arm skyward as a dramatic narrow column of blazing golden-crimson fire descends behind their shoulder"),
        ("Crushed Ember-Relic", "crushing a glowing raw ember-crystal inside a clenched armored fist, showering intense dry sparks outward"),
        ("Flaming War-Bow Aim", "drawing back a heavy dark-iron war-bow nocked with a blazing fiery arrow aimed decisively at the enemy commander"),
    ],
    "Alpha": [
        ("Vanguard Charge Point", "leaning forward in explosive momentum while pointing a heavy notched blade straight ahead to lead a crushing assault"),
        ("War-Horn Rally Call", "raising an ancient carved bone war-horn in one hand while gesturing forward with fierce rallying urgency"),
        ("Twin-Weapon Breakthrough", "crossing then sweeping twin heavy combat blades outward as if smashing straight through an enemy frontline"),
        ("Crashing Gauntlet Slam", "driving a massive battle-scarred fist downward onto cracked stone, unleashing a surge of raw kinetic shock-dust"),
        ("Fierce Banner Thrust", "planting a heavy iron war-standard angled sharply forward as a rallying point for an unstoppable charge"),
        ("Predator Leap Command", "crouching slightly forward with claws or weapon primed in coiled athletic momentum, signaling an immediate pounce"),
        ("Overhead Cleave Rally", "lifting a heavy battle-axe high above one shoulder in a decisive, commanding strike-signal to the vanguard"),
        ("Unstoppable Stride Lead", "stepping boldly forward through swirling battlefield dust with weapon leveled and eyes locked fiercely on the target"),
    ],
    "Bastion": [
        ("Aegis Shield-Wall Raise", "bracing a massive battle-scarred kite-shield forward as a luminous golden-blue protective ward-arc ripples across its face"),
        ("Planted Greatsword Anchor", "planting a heavy greatsword upright before their chest with both gauntlets, projecting an immovable defensive aura"),
        ("Warding Barrier Projection", "extending one armored palm forward to project a crisp translucent curved energy-shield deflecting incoming sparks"),
        ("Fortress Horn Stand", "standing like an unshakeable bulwark with heavy shoulder-plates braced and a broad iron buckler angled defensively"),
        ("Sanctuary Ring Invocation", "holding a glowing antique bronze ward-seal aloft as a subtle protective ring of warm light encircles their shoulders"),
        ("Iron Portcullis Stance", "gripping a heavy war-halberd horizontally across their torso in a resolute, unyielding line-holding guard"),
        ("Stone-Armor Empowerment", "clenching both gauntleted fists at chest height as glowing mineral armor-reinforcement seams harden across their plates"),
        ("Tower-Shield Bulwark", "anchoring behind a towering engraved metal tower-shield scarred by deflected arrows, sheltering the army behind them"),
    ],
    "Sparta": [
        ("Phalanx Spear Salute", "holding a long leaf-bladed war-spear upright at a disciplined sharp angle, uniting the legion into an iron formation"),
        ("Shield-and-Spear Lock", "locking a heavy round embossed war-shield tightly beside a leveled bronze-tipped pike in strict martial poise"),
        ("Iron-Axe Discipline", "gripping a heavy double-edged war-axe diagonally across scarred steel plate with cold, unshakeable military focus"),
        ("Commander's Baton Order", "holding a heavy forged-iron marshal's mace upright against their shoulder in austere veteran command"),
        ("Crossed-Blades Readiness", "holding twin straight tempered steel blades in a tight, disciplined defensive-offensive guard before their chest"),
        ("Battle-Standard Bearing", "grasping a tall iron-ringed legion standard pole firmly upright amid drifting cold grey battle-smoke"),
        ("Gauntlet-on-Hilt Resolve", "resting one armored gauntlet firmly on a broadsword pommel while signaling tactical formation with the other hand"),
        ("Halberd Line-Hold", "planting a towering crescent steel halberd solidly into the ground beside them in cold, fearless phalanx resolve"),
    ],
    "Viper": [
        ("Venom-Blade Coating", "slowly drawing a curved dark-iron dagger across a glowing vial of toxic emerald-amber venom to coat the edge"),
        ("Toxin-Vial Crushing", "tilting a cracked antique glass alchemical flask that pours a thin smoking ribbon of pale olive-green poison vapor"),
        ("Bleeding-Mark Point", "pointing a serrated crimson-stained hunting blade sharply forward to single out a wounded, bleeding target"),
        ("Poisoned Arrow Preparation", "holding a barbed dark-metal arrow whose tip glistens with a bright drop of luminous green-gold toxin"),
        ("Serrated Hook Brandish", "raising paired curved rending-hooks dripping with faint dark crimson bleed-ichor in cold predatory focus"),
        ("Corrosive Mist Channel", "cupping one clawed hand where a curling wisp of eerie toxic-jade poison smoke rises cleanly from dark herbs"),
        ("Ambush Snare Trigger", "holding taut a wicked jagged iron ambush-blade gleaming with subtle caustic sheen in deep shadow"),
        ("Venomous Chalice Pour", "tilting an antique tarnished-copper poison chalice releasing a drifting trail of toxic amber-green vapor"),
    ],
    "Tactician": [
        ("Battlefield Command Gesture", "extending one gloved hand forward in a sharp, calm two-finger tactical directive guiding troops with precision"),
        ("War-Map Scroll Study", "unrolling a weathered parchment tactical battle-map illuminated by faint golden geometric lines between both hands"),
        ("Hourglass Timing Control", "holding an antique brass battlefield hourglass upright, controlling the exact tempo and turn of combat"),
        ("Astrolabe Calculation", "turning the gleaming brass rings of a hovering antique war-astrolabe with calm, calculating strategic focus"),
        ("Chess-Piece Strategy", "holding a carved antique iron war-piece between thumb and forefinger with a cool, knowing strategist's gaze"),
        ("Compass & Blade Alignment", "aligning a slender antique bronze divider-compass above a leveled steel blade in sharp tactical poise"),
        ("Signal-Lantern Directive", "raising a shuttered antique brass signal-lantern casting a sharp beam of golden light to direct flanking squads"),
        ("Sealed Orders Presentation", "holding forth a wax-sealed iron-bound war-decree glowing faintly with amber tactical runes"),
    ],
    "Arcane": [
        ("Twin-Palm Spell Surge", "raising both bare hands apart as crisp glacial sky-blue runic geometry crackles cleanly between their fingertips"),
        ("Open Grimoire Invocation", "holding open a heavy antique leather-bound grimoire from which luminous silver-blue arcane glyphs rise upward"),
        ("Crystal Prism Focus", "channeling a sharp concentrated beam of pale cerulean arcane energy through a hovering multifaceted crystal prism"),
        ("Ritual Staff Discharge", "thrusting a slender gnarled antique ritual staff forward as its metallic finial blazes with electric-blue starlight"),
        ("Orbiting Rune-Stones", "guiding three carved antique stone rune-tablets orbiting smoothly around their raised casting hand"),
        ("Arcane Censer Surge", "swinging a pierced antique brass censer that trails glowing pale-cyan runic mist across the air"),
        ("Geometric Sigil Weave", "tracing a crisp luminous silver-blue geometric spell-arc in mid-air with two outstretched fingers"),
        ("Spell-Orb Condensation", "condensing a bright swirling sphere of pure glacial-blue arcane energy cleanly above one open upturned palm"),
    ],
    "Reaper": [
        ("War-Scythe Harvest Sweep", "raising a long curved dark-steel war-scythe gleaming with cold ghostly-teal soul-mist along its crescent edge"),
        ("Soul-Lantern Summoning", "lifting a corroded iron funeral-lantern from which pale bone-white and teal spirit-wisps stream upward"),
        ("Tolling Doom-Bell", "gripping a cracked antique bronze funeral-bell whose silent toll releases drifting waves of cold graveyard mist"),
        ("Grave-Tome Awakening", "holding open a blackened bone-clasped necromantic ledger as faint skeletal spirit-trails rise from its pages"),
        ("Executioner's Verdict", "resting a broad notched dark-iron executioner's blade across one shoulder in chilling, serene finality"),
        ("Hourglass of Mortality", "tilting a fractured bone-framed hourglass pouring pale glowing ash-sand into swirling dark spirit-smoke"),
        ("Reaping Sickle Command", "holding twin curved bone-handled reaping sickles poised downward as ghostly teal embers drift upward"),
        ("Funeral Banner Call", "hoisting a shredded ink-black memorial war-standard rallying fallen souls back from the grave"),
    ],
    "Mirage": [
        ("Ghostly Double-Echo", "extending one open hand calmly as a faint translucent silver phantom-echo of their own silhouette splits slightly behind them"),
        ("Shattered Mirror Trick", "holding a fractured antique silver mirror-shard that reflects pale moonlight and confusing illusory glints"),
        ("Silver Mist Veil-Part", "sweeping one arm gracefully through swirling pearl-silver fog that parts to reveal deceptive shifting outlines"),
        ("Phantom Mask Shift", "lifting a sleek sculpted silver theater-of-war half-mask beside their face with an enigmatic, unreadable expression"),
        ("Illusion Prism Refract", "turning a pale translucent moonstone prism between their fingers, splitting cold light into twin ghostly reflections"),
        ("Vanishing Cloak Sweep", "drawing a tattered silver-trimmed cloak half across their lower face as their edges dissolve into pearl mist"),
        ("Decoy Blade Feint", "holding a gleaming silver dueling-blade angled so its pale ghostly afterimage trails cleanly in mid-air"),
        ("Moonlit Ripple Conjure", "dipping fingertips into a hovering vertical ripple of liquid silver mirror-mist that distorts the dark background"),
    ],
    "Hive": [
        ("Swarm-Banner Rally", "hoisting a heavy chitin-and-bronze swarm war-standard glowing with warm honey-amber light as tiny glowing motes gather behind it"),
        ("Brood-Horn Call", "lifting a ribbed dark-chitin summoning horn as warm amber resin-sparks swarm densely in the smoky background"),
        ("Hive-Lantern Beacon", "raising a glowing amber-glass hive-beacon that draws dozens of tiny distant luminous swarm-sparks toward the frontline"),
        ("Overlord Pincer Command", "raising sharp armored claws or weapon forward as a dense golden-amber rallying aura pulses outward"),
        ("Queen-Scepter Directive", "pointing a carved amber-and-obsidian hive-scepter forward to unleash a coordinated wave of allied troops"),
        ("Resin-Relic Invocation", "cradling a glowing raw honey-amber brood-crystal whose warm radiance echoes with tiny gathering silhouettes in the mist"),
        ("Chitin Drum-Signal", "striking an antique ribbed bronze-and-chitin war-drum sending warm golden acoustic ripples through the dark air"),
        ("Swarm-Cloak Unfurl", "spreading arms wide as tattered dark-gold war-mantle billows amid swirling warm amber swarm-embers"),
    ],
}

# Playstyle color & lighting palettes (ZERO purple/violet!)
PLAYSTYLE_PALETTE: dict[str, str] = {
    "Pyro": "burnished antique bronze, deep crimson-umber, and dry golden-orange ember glow",
    "Alpha": "weathered bronze, deep forest-emerald accents, and dramatic warm amber battle-light",
    "Bastion": "polished ivory-stone, antique cathedral gold trim, and cool sapphire-slate shadows",
    "Sparta": "forged dark steel, crisp silver highlights, and austere cold slate-blue chiaroscuro",
    "Viper": "dark olive-jade patina, tarnished copper, and eerie toxic-emerald or crimson rim-light",
    "Tactician": "deep iron-navy steel, antique war-gold accents, and crisp directional moonlight",
    "Arcane": "glacial sky-blue runic gleam, oxidized brass, and deep midnight-indigo shadows",
    "Reaper": "bleached bone-ivory, cold ghostly teal spirit-mist, and velvety ink-black chiaroscuro",
    "Mirage": "pale moon-silver, cool pearl-grey mist, and stark luminous chiaroscuro contrast",
    "Hive": "dark obsidian-bronze, warm glowing honey-amber resin, and rich subterranean chiaroscuro",
}

# Tribe-appropriate spirit face/expression variety (NO forced masks on everyone, NO screaming open mouths!)
TRIBE_EXPRESSION_POOL: dict[str, list[str]] = {
    "Warriors": [
        "austere stylized oil-painted veteran face with battle-scarred brow, glowing pale spirit-eyes, and firm closed-mouth resolve",
        "enclosed fluted antique war-helm with calm blazing spirit-eyes gleaming inside the dark visor slit",
        "weathered dark-iron half-visor revealing a resolute scarred jaw and luminous spectral eyes",
        "solemn stylized mature adult war-captain visage with windswept grey-streaked hair and glowing spirit-eyes",
    ],
    "Mages": [
        "stylized gaunt oil-painted archmage face beneath a deep shadowed cowl, glowing pupil-less spirit-eyes, calm closed mouth",
        "sculpted antique tarnished-silver arcane half-mask with piercing luminous spirit-eyes and austere composure",
        "hooded solemn occult visage half-veiled in shadow with bright glowing eyes and quiet commanding focus",
        "weathered elder rune-master stylized oil-painted face with intense glowing eyes and serene authority",
    ],
    "Celestials": [
        "austere stylized oil-painted celestial visage with glowing pupil-less dawn-gold eyes and calm fierce closed-mouth resolve",
        "sculpted radiant antique-gold war-visor helm with luminous white-gold eyes shining calmly from within",
        "serene weathered celestial-commander face with luminous spectral eyes, cracked tarnished halo, and firm heroic poise",
        "hooded veiled eclipse-angel visage with glowing pale-silver eyes and solemn tragic dignity",
    ],
    "Beasts": [
        "archaic bone-ridged primeval predator skull with sunken blazing spirit-eyes and closed-jaw lethal stillness",
        "scarred horned mythic beast visage with fierce cold narrow eyes and imposing silent predatory authority",
    ],
    "Insects": [
        "sculpted horned obsidian-chitin head-crest with luminous faceted predator eyes and menacing closed mandibles",
        "commanding angular armored insectoid visor-head with glowing compound eyes and cold disciplined stillness",
    ],
    "Undead": [
        "gaunt hooded skeletal death-visage with quiet glowing spirit-fire burning inside hollow eye-sockets",
        "cracked tarnished-metal funeral death-mask with cold spectral eyes gleaming silently from behind it",
        "pale stylized ash-tinted revenant face with glowing spirit-eyes and chilling serene composure",
    ],
    "Demons": [
        "scarred horned demon general with closed mouth, cold stoic iron determination, and blazing furnace spirit-eyes",
        "sinister mature horned demoness/warlock with swept obsidian horns, stylized ash-tinted features, glowing slit eyes, and a cold sly closed-mouth half-smile",
        "cracked antique iron half-masked horned demon commander with calm blazing eyes and menacing quiet authority",
        "ancient horned obsidian-browed abyssal fiend with firm shut jaws and intimidating unblinking spectral gaze",
    ],
    "Giants": [
        "craggy stone-scarred titan commander brow with deep glowing ancient spirit-eyes and stoic closed-mouth resolve",
        "horned antique iron-masked colossus war-chief with blazing eyes gleaming through carved metal slits",
    ],
    "Hybrids": [
        "fierce mythic horned/crested hybrid war-commander with intense glowing spirit-eyes and firm closed-jaw focus",
        "armored monstrous hybrid champion with scarred archaic features, luminous eyes, and calm deadly poise",
    ],
    "Abyssals": [
        "eerie alien carapace-crested void-commander with luminous uncanny sensory eyes and silent cosmic stillness",
        "faceless hooded eldritch war-specter with faint glowing star-pinpoints shining inside a shadowed void-cowl",
    ],
}

FORBIDDEN_WORDS = [
    "portrait", "portraits", "royal", "regal", "king", "queen", "emperor", "empress",
    "monarch", "velvet", "renaissance", "wolf", "wolves", "dog", "dogs", "cat", "cats",
    "lion", "tiger", "panther", "hyena", "eagle", "owl", "hawk", "falcon", "buffalo",
    "cow", "pig", "boar", "gorilla", "deer", "stag", "rhino", "cockroach", "housefly",
    "tick", "frog", "lizard", "wasp", "beholder",
]


def clean_form(text: str) -> str:
    t = re.sub(r"\(\s*(?:zero|no|never|pure\s+fantasy)[^)]*\)", "", text or "", flags=re.IGNORECASE)
    t = re.sub(r"\b(?:crowned|crown|royal|regal|sovereign|monarch|emperor|empress|king|queen|princess|duchess|baroness)\b", "veteran", t, flags=re.IGNORECASE)
    t = re.sub(r"\b(?:velvet|brocade|silk|renaissance)\b", "tattered war-cloth", t, flags=re.IGNORECASE)
    for fw in FORBIDDEN_WORDS:
        t = re.sub(rf"\b{re.escape(fw)}s?\b", "mythic war-entity", t, flags=re.IGNORECASE)
    t = re.sub(r"\s{2,}", " ", t).strip(" ,;-.")
    return t


def main() -> None:
    cards = json.load(open(CARDS_JSON, encoding="utf-8"))["cards"]
    ar_map = {int(c["id"]): c for c in json.load(open(CARDS_AR_JSON, encoding="utf-8"))["cards"]}
    fam_dna_map = {f["family_key"]: f for f in json.load(open(FAMILIES_DNA_JSON, encoding="utf-8"))["families"]}

    leaders = sorted(
        [c for c in cards if str(c.get("card_type", "")).lower() == "leader" or str(c.get("role", "")).lower() == "leader"],
        key=lambda x: int(x["id"]),
    )
    assert len(leaders) == 80, f"Expected 80 leaders, got {len(leaders)}"

    tribe_counters: dict[str, int] = collections.defaultdict(int)
    ps_counters: dict[str, int] = collections.defaultdict(int)
    records: list[dict[str, Any]] = []

    for c in leaders:
        cid = int(c["id"])
        tribe = str(c["tribe"])
        ps = str(c.get("playstyle") or "Alpha")
        cname = str(c.get("name") or f"Leader #{cid}")
        ar_name = ar_map.get(cid, {}).get("name", "")
        raw_desc = str(c.get("description") or c.get("active_skill") or "").strip()

        # Use real visualFamilyId from cards_10000.json if present, else sequential 1..8 per Tribe
        tribe_counters[tribe] += 1
        fid = int(c.get("visualFamilyId") or tribe_counters[tribe])
        fam_key = f"{tribe}_F{fid}"
        fam_dna = fam_dna_map[fam_key]

        # Unique 1-of-8 action inside this Playstyle (0 repeats across all 80 leaders!)
        ps_idx = ps_counters[ps]
        ps_counters[ps] += 1
        action_title, action_desc = PLAYSTYLE_8_ACTIONS[ps][ps_idx % 8]

        # Pick distinct creature/armor silhouette from FAMILY_10_FORMS
        forms = FAMILY_10_FORMS.get(fam_key) or []
        base_form = clean_form(forms[(fid + ps_idx) % len(forms)] if forms else fam_dna["family_identity"].split("—")[0])

        expr_pool = TRIBE_EXPRESSION_POOL[tribe]
        expr_desc = expr_pool[(tribe_counters[tribe] - 1) % len(expr_pool)]
        pal_desc = PLAYSTYLE_PALETTE.get(ps, PLAYSTYLE_PALETTE["Alpha"])

        # Summoned ancestral war-spirit framing (approved #11 Dawnkeeper Celestia formula!)
        safe_cname = clean_form(cname)
        safe_fam_lbl = clean_form(fam_dna["family_identity"].split("—")[0].strip())
        final_prompt = (
            "Generate a strictly 1:1 square image (equal width and height, aspect ratio 1:1). "
            "Late-1990s aged dark-fantasy 2D oil and acrylic painting on textured linen canvas (HoMM III / 1998 "
            "tabletop card-game spirit), heavy visible brushwork, warm antique varnish, dramatic Rembrandt chiaroscuro. "
            f"Summoned Ancestral War-Spirit: {safe_cname}, the invoked battlefield ghost of a fallen {tribe} commander "
            f"({safe_fam_lbl}): {base_form}, with {expr_desc}. "
            f"Signature {ps} War-Action: {action_desc}. "
            "The lower edges of their battle-scarred armor and tattered mantle dissolve softly into rising embers, "
            "ash, or spectral mist—unmistakably an ancient fallen commander invoked back into war. "
            f"Color & lighting palette: {pal_desc}. "
            "Centered composition keeping head, shoulders, and signature action comfortably inside the middle 75% "
            "of the square canvas against a dark atmospheric smoky void (so it crops cleanly into a circular medallion). "
            "Exclusions: no circular border or frame, no open screaming mouth, no realistic human photography, "
            "no historical king portrait, no children/teens, no literal Earth wildlife/pets, no purple/violet, "
            "no 3D CGI/cartoon/anime, no modernity/steampunk, no real-world flags/emblems/Egyptian motifs, no text or watermarks. "
            "Strictly 1:1 square aspect ratio."
        )
        final_prompt = re.sub(r"\s{2,}", " ", final_prompt).strip()

        # Hard QA audit on positive portion
        pos_part = final_prompt.split("Exclusions:")[0].lower()
        for fw in FORBIDDEN_WORDS:
            assert not re.search(rf"\b{re.escape(fw)}\b", pos_part), f"Forbidden word '{fw}' leaked in #{cid}"

        records.append({
            "card_id": cid,
            "filename": f"{cid}.png",
            "card_name": cname,
            "card_name_ar": ar_name,
            "card_type": "Leader",
            "monster_category": "Leader",
            "tribe": tribe,
            "family_key": fam_key,
            "playstyle": ps,
            "action_title": action_title,
            "status_note": f"War-Spirit | {fam_key} | {ps}: {action_title}",
            "visual_identity_summary": f"{cname} ({tribe} / {ps}) — {action_title}",
            "internal_design_spec": f"Tribe={tribe} | SubFaction={fam_key} | Playstyle={ps} ({action_title})\nGame Ability: {raw_desc[:180]}\nSpirit Form: {base_form}",
            "word_count": len(final_prompt.split()),
            "final_image_prompt": final_prompt,
        })

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Leaders_80_V4_2"
    headers = [
        "ID", "Filename", "Card Name", "Type", "Monster Category", "Status",
        "Tribe", "Sub-Faction", "Playstyle", "Unique War-Action",
        "Visual Identity Summary", "Internal Design Spec", "Word Count", "Final Art Prompt",
    ]
    ws.append(headers)
    hfill = PatternFill("solid", fgColor="1F2937")
    hfont = Font(bold=True, color="FFFFFF", size=11)
    for col_i in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col_i)
        cell.fill = hfill
        cell.font = hfont
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    for r in records:
        ws.append([
            r["card_id"], r["filename"], r["card_name"], r["card_type"], r["monster_category"],
            r["status_note"], r["tribe"], r["family_key"], r["playstyle"], r["action_title"],
            r["visual_identity_summary"], r["internal_design_spec"], r["word_count"], r["final_image_prompt"],
        ])

    ws.freeze_panes = "A2"
    widths = {
        "A": 8, "B": 12, "C": 26, "D": 10, "E": 12, "F": 40, "G": 12,
        "H": 14, "I": 12, "J": 24, "K": 38, "L": 48, "M": 11, "N": 95,
    }
    for col, w in widths.items():
        ws.column_dimensions[col].width = w
    for row_i in range(2, ws.max_row + 1):
        for col_i in range(1, len(headers) + 1):
            ws.cell(row=row_i, column=col_i).alignment = Alignment(vertical="top", wrap_text=True)

    wb.save(DESKTOP_LEADERS_XLSX)

    with open(MANIFEST_JSON, "w", encoding="utf-8") as f:
        json.dump(
            {
                "prompt_version": PROMPT_VERSION,
                "total_leaders": len(records),
                "unique_actions": len({(r["playstyle"], r["action_title"]) for r in records}),
                "desktop_xlsx": DESKTOP_LEADERS_XLSX,
                "records": records,
            },
            f,
            ensure_ascii=False,
            indent=2,
        )

    wcs = [r["word_count"] for r in records]
    print(f"LEADERS_V4_2_GENERATED: {len(records)}/80 | UNIQUE_PLAYSTYLE_ACTIONS: {len({(r['playstyle'], r['action_title']) for r in records})}/80")
    print(f"WORD_COUNT: min={min(wcs)}, avg={sum(wcs)/len(wcs):.1f}, max={max(wcs)}")
    print(f"SAVED_XLSX: {DESKTOP_LEADERS_XLSX}")


if __name__ == "__main__":
    main()
