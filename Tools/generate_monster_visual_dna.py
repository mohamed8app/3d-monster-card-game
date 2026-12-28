# -*- coding: utf-8 -*-
"""
Monster Visual DNA Generator — Deck of Veils (V4.2: Identity Without Creative Restrictions + 8-Palette Element Diversity)
Implements ART_STYLE_GUIDE.md (V4.1) + FAMILIES_80_VISUAL_DNA.md (V4.0) + ART_PRODUCTION_ROADMAP.md.

Outputs (Desktop-only Excel workflow + central Docs manifest):
  - d:\\deck game\\Docs\\monster_visual_manifest.json
  - C:\\Users\\mohamed\\Desktop\\شيت_الوحوش_العادية_وAB_المجمع_800_Replace.xlsx (800 rows, sorted by numeric ID)
  - C:\\Users\\mohamed\\Desktop\\شيت_الوحوش_المتطورة_المجمع_240_Replace.xlsx (240 rows, sorted by Stage, ID)
"""

from __future__ import annotations

import collections
import json
import os
import re
import shutil
from typing import Any

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill

from family_80_distinct_forms import ELEMENT_16_SETTINGS, FAMILY_10_FORMS

CARDS_JSON = r"d:\deck game\UnityGame\Assets\Resources\cards_10000.json"
CARDS_AR_JSON = r"d:\deck game\UnityGame\Assets\Resources\Data\cards_ar.json"
FAMILIES_DNA_JSON = r"d:\deck game\Docs\families_80_visual_dna.json"
DOCS_DIR = r"d:\deck game\Docs"
BY_FAMILY_DIR = os.path.join(DOCS_DIR, "شيتات_الوحوش_حسب_الفصيلة")
EVOLVING_INDEPENDENT_DIR = os.path.join(DOCS_DIR, "شيت_الوحوش_المتطورة_المستقل")
MANIFEST_JSON = os.path.join(DOCS_DIR, "monster_visual_manifest.json")

DESKTOP_DIR = os.path.join(os.path.expanduser("~"), "Desktop")
DESKTOP_REGULAR_AB_XLSX = os.path.join(DESKTOP_DIR, "شيت_الوحوش_العادية_وAB_المجمع_800_Replace.xlsx")
DESKTOP_EVOLVING_XLSX = os.path.join(DESKTOP_DIR, "شيت_الوحوش_المتطورة_المجمع_240_Replace.xlsx")

PROMPT_VERSION = "v4.3-800-unique-forms-160-settings-8palette"

TRIBE_AR_FOLDER: dict[str, str] = {
    "Beasts": "01_الوحوش",
    "Warriors": "02_المحاربون",
    "Insects": "03_الحشرات",
    "Undead": "04_الأموات_الأحياء",
    "Mages": "05_السحرة",
    "Demons": "06_الشياطين",
    "Celestials": "07_السماويون",
    "Giants": "08_العمالقة",
    "Hybrids": "09_الهجائن",
    "Abyssals": "10_كائنات_الهاوية",
}

STYLE_OPEN = (
    "Late-1990s aged dark-fantasy 2D oil and acrylic painting on linen canvas (HoMM III / 1998 tabletop spirit), "
    "warm antique varnish, visible brushwork, dramatic Rembrandt chiaroscuro, vertical 3:4 portrait."
)

CREATIVE_FREEDOM_CLAUSE = (
    "Creative Expression Freedom: choose the most expressive moment for this creature's nature and role—"
    "freely invent its posture, movement, facial expression, and camera perspective; solo focal subject "
    "(~75% of frame) with instant small-card silhouette clarity."
)

GLOBAL_EXCLUSIONS = (
    "Exclusions: no children/teens, no literal Earth wildlife/pets as final form, no 3D CGI/photo/cartoon/anime, "
    "no modernity/steampunk, no real-world flags/emblems/historical armor or competing IP, no ground magic circles, "
    "straps, chains, rivets, text, frames, or watermarks."
)

# Tier visual scale translated purely into artistic gravitas (zero raw numbers!)
TIER_VISUAL_PRESENCE: dict[int, str] = {
    1: "clean humble initiate build with one focused natural silhouette and minimal ornamentation",
    2: "seasoned field-hardened form with sharper anatomical definition and practical battle-worn texture",
    3: "mature veteran presence with refined craftsmanship, striking structural weight, and unmistakable menace",
    4: "elite high-craft dark-fantasy stature with intricate weathered materials and commanding aura",
    5: "rare master-rank silhouette radiating formidable authority and ancient battle-tested grandeur",
    6: "ancient mythic sovereign stature whose sheer presence subtly bends the surrounding light and atmosphere",
    7: "iconic supreme legendary apparition of unforgettable silhouette and awe-inspiring primordial majesty",
}

# 8-Palette Surface, Hide & Lighting Spectrum per Element (breaks monochrome skin repetition!)
ELEMENT_PALETTE_SPECTRUM: dict[str, list[str]] = {
    "Fire": [
        "burnished antique brass, pale ivory bone, and deep crimson lacquer under crisp daylight contrast",
        "bleached ash-white hide, dry terracotta-clay plates, and muted ochre dust in warm hazy light",
        "oxidized verdigris-teal bronze, weathered hammered copper, and bright white-gold forge heat",
        "cool polished silver-steel surfaces paired with rich imperial vermilion accents and clean smoke",
        "cool pale slate-grey volcanic pumice and sulfur-gold highlights with dry crisp contrast",
        "deep wine-burgundy hide, tarnished moon-silver trim, and restrained amber hearth reflections",
        "sun-drenched alabaster-ivory and burnt-sienna desert shadows with crisp high-key warmth",
        "matte charred obsidian surfaces with subtle focused ember-orange light along strike seams",
    ],
    "Water": [
        "iridescent pale mother-of-pearl, bleached coral-ivory, and cool seafoam mist",
        "weathered oxidized bronze, deep crimson sea-coral plating, and murky sunlit shallows",
        "gleaming wet silver-pewter scales, storm-grey surf tones, and crisp overcast daylight",
        "rich emerald-jade abyssal surfaces with warm pale gold bioluminescent markings",
        "deep Prussian-blue and bone-white carapace with cool moonlight glinting off wet edges",
        "dark slate-iron hide, sunken verdigris-green patina, and muted amber lantern-like depth glow",
        "pale glacial-aquamarine skin, weathered driftwood brown, and misty coastal dawn light",
        "midnight ink-indigo surfaces accented by stark pearl-white crests and wet chiaroscuro",
    ],
    "Nature": [
        "autumnal russet-copper foliage, bleached silver-birch bark, and warm golden-hour forest light",
        "pale ivory-white lichen, weathered ash-grey ancient heartwood, and muted sage mist",
        "deep burgundy-crimson thornwood, dark walnut timber, and pale amber sap highlights",
        "sun-dappled olive-ochre moss, warm sandstone-brown roots, and crisp woodland daylight",
        "verdigris-jade living plates, dark ebony ironwood, and faint pale-gold drifting spores",
        "dried winter-bramble umber, pale bone-colored fungi crests, and cool overcast fog",
        "rich bronze-olive foliage, weathered copper-bark hide, and warm amber canopy shafts",
        "deep forest-emerald patina, dark peat-brown sinew, and subtle luminous lime-gold veins",
    ],
    "Earth": [
        "pale sun-bleached limestone, warm sandstone-ochre, and weathered antique bronze veins",
        "cool blue-grey slate slabs, oxidized verdigris-copper seams, and crisp mountain daylight",
        "deep terracotta-red canyon rock, dark iron-umber plates, and dusty golden rim-light",
        "mottled ivory-and-charcoal marbleized stone with tarnished silver-ore striations",
        "moss-dusted olive granite, pale quartz crystal edges, and muted overcast highland light",
        "raw ochre-gold pyrite veins embedded in dark weathered basalt and warm umber shadow",
        "weathered chalk-grey monolith stone, rusted iron-red fissures, and dry canyon dust",
        "dense obsidian-brown bedrock paired with gleaming raw copper plates and dramatic chiaroscuro",
    ],
    "Ice": [
        "warm alpenglow rose-gold twilight reflecting across crisp white frost and pale slate-blue ice",
        "stark ivory-white permafrost bone, tarnished antique silver, and deep charcoal-grey stone",
        "translucent sea-green glacial crystal, weathered pale-grey hide, and bright winter sun",
        "deep Prussian-indigo black-ice plates with sharp gleaming crystal-white rime edges",
        "weathered copper-bronze snow-patina, frosted pale-umber fur/hide, and crisp overcast glare",
        "pearlescent pale-lavender-free silver-white frost, cool pewter steel, and stark snowy mist",
        "aquamarine frozen-depth crystal contrasted with dark wet slate and pale cyan highlights",
        "bleached tundra-bone ivory, cold iron-grey shadows, and sparkling diamond-dust air",
    ],
    "Electric": [
        "bright brushed pewter-steel, pale sunlit storm-cloud white, and sharp brass-gold conductors",
        "oxidized turquoise-copper plates, weathered dark iron, and crisp white-gold static arcs",
        "pale storm-silver hide, scorched fulgurite-tan glass edges, and dramatic backlit cloud glare",
        "deep storm-indigo and antique tarnished bronze with cool ice-blue voltaic tension",
        "bleached bone-white fulgurite ridges, dark slate-grey stone, and stark overcast contrast",
        "burnished amber-copper plating, wet gunmetal steel, and crisp pale-yellow sky-flash light",
        "cool charcoal-blue storm patina, gleaming chrome-silver spines, and electric teal mist",
        "dark volcanic-iron surfaces lit by stark cold white-cyan lightning silhouette backlighting",
    ],
    "Dark": [
        "stark pale lunar-ivory bone contrasted against deep velvety ink-black shadow",
        "tarnished antique silver-pewter, cold ash-grey shrouds, and hushed moonlit mist",
        "deep oxblood-crimson accents, matte charcoal-iron armor, and brooding Rembrandt chiaroscuro",
        "weathered slate-indigo surfaces, pale ghostly sea-green eyes, and cold twilight haze",
        "smoked bronze-umber patina, hollow pitch-black crevices, and faint dusty amber candle-glow",
        "bleached parchment-grey hide, coal-black silhouette edges, and stark foggy contrast",
        "matte obsidian-black plates with delicate tarnished gold filigree and cold silver rim-light",
        "soot-velvet darkness, pale bone-white crests, and ominous overcast eclipse lighting",
    ],
    "Light": [
        "warm cathedral-gold leaf, weathered alabaster marble, and rich burnt-umber shadow depth",
        "gleaming polished silver-ivory, cool dawn sky-blue reflections, and crisp morning radiance",
        "tarnished antique brass, pale cream-linen vestments, and warm golden-ochre sunlight",
        "pearl-white porcelain-bone surfaces, subtle copper-rose dawn highlights, and stark contrast",
        "sun-bleached limestone ivory, deep bronze armor accents, and heroic high-key illumination",
        "radiant pale champagne-gold patina, weathered slate-grey stone contrast, and crisp clarity",
        "pristine warm ivory-white, rich royal-crimson cloth trim, and luminous antique gold trim",
        "bright burnished electrum, pale alabaster highlights, and dramatic cathedral-shaft chiaroscuro",
    ],
    "Air": [
        "bright sunlit cloud-white, pale sky-cerulean steel, and gleaming brushed silver contours",
        "weathered highland-slate grey, crisp ivory-bone edges, and sweeping bright misty daylight",
        "pale verdigris-sage patina, tarnished antique silver, and cool alpine wind-swept clarity",
        "warm golden-dawn ochre clouds backlighting crisp charcoal-silver aerodynamic silhouettes",
        "pearlescent dove-grey and cream-white plumage/plates with soft pale-cyan gale ribbons",
        "weathered bronze-and-pewter mountain tones, crisp white cloud-drift, and cool crisp light",
        "pale sandstone-ivory highland surfaces, cool indigo-grey shadow, and razor-sharp wind motion",
        "silver-white mist, storm-pewter armor contours, and dramatic high-altitude sunlit contrast",
    ],
    "Sand": [
        "pale sun-bleached chalk-ivory, warm honey-gold sandstone, and crisp bright desert daylight",
        "terracotta-red canyon clay, tarnished antique bronze, and rich deep umber shadows",
        "translucent fused amber desert-glass, cool weathered slate-grey rock, and dry ochre dust",
        "bleached bone-white carapace, faded crimson-rust desert cloth, and harsh midday glare",
        "burnished copper-ochre scales, warm saffron-gold highlights, and arid sunlit haze",
        "weathered olive-khaki desert stone, pale limestone ridges, and muted antique gold patina",
        "deep burnt-sienna dunes, tarnished silver-brass accents, and dramatic low-sun twilight shadows",
        "pale parchment-cream sandstone, charcoal-brown crevices, and drifting golden dust veil",
    ],
}

# Legacy fallback material anchor (used only if an element is ever missing from spectrum)
ELEMENT_MATERIAL_ANCHOR: dict[str, str] = {
    "Fire": "restrained dry heat and antique forge materials",
    "Water": "wet coastal realism and abyssal depth tones",
    "Nature": "symbiotic organic wood, moss, and living textures",
    "Earth": "tectonic stone and natural mineral weight",
    "Ice": "crisp frost crystal and cold winter air",
    "Electric": "magnetized storm patina and static sky tension",
    "Dark": "velvety shadow and stark pale bone contrast",
    "Light": "antique ivory, tarnished gold, and dawn chiaroscuro",
    "Air": "swept aerodynamic contours and sheared gale currents",
    "Sand": "wind-scoured sandstone and fused desert-glass",
}

# Role personality flavors (describes nature/demeanor WITHOUT mandating a fixed pose!)
ROLE_NATURE: dict[str, str] = {
    "Attacker": "predatory offensive intensity and lethal decisive energy",
    "Defender": "immovable fortified resilience and protective heavy poise",
    "Assassin": "lean silent agility, surgical precision, and poised deadly grace",
    "Disruptor": "unsettling calculating cunning and oppressive tactical control",
    "Support": "solemn commanding composure and ancient empowering gravitas",
    "Evolving": "ascendant metamorphic vigor and burgeoning mythic power",
}

# Humanoid face/equipment diversity pools (purely positive, varied ages/genders, zero wizard hats)
UNMASKED_MATURE_FACES = [
    "an uncovered mature adult warrior's face with weathered cheekbones, an old battle scar, and resolute dark eyes",
    "an uncovered mature adult noblewoman's classical oil-painted face with austere poise and piercing steady gaze",
    "an uncovered seasoned middle-aged veteran's face with sharp angular features and calm iron resolve",
    "an uncovered poised adult sentinel's face with windswept dark hair, high brow, and solemn classical gravitas",
]

PRINCESS_ROYAL_FACES = [
    "a graceful mature adult dark-fantasy princess with classical Renaissance oil-painted beauty, regal composure, and austere antique vestments",
    "a sovereign mature adult fantasy queen with poised classical oil-painted features, antique filigree crown, and commanding timeless dignity",
]

MAGE_CONDUIT_VARIATIONS = [
    "channeling arcane force directly through bare weathered hands with focused discipline",
    "guiding an ancient floating brass-and-bone astrolabe suspended near their fingertips",
    "drawing power from a heavy weathered leather-bound grimoire open beside them",
    "focusing elemental energy through a carved multifaceted crystal prism held lightly",
    "swinging an antique pierced-iron ceremonial censer trailing thin arcane incense",
    "bearing a slender gnarled antique ritual staff of dark wood and tarnished metal",
]

# Targeted family refinements from our 10-card review (pure positive anatomy)
FAMILY_POSITIVE_REFINEMENTS: dict[str, str] = {
    "Beasts_F1": "distinctive extinct primeval predator anatomy with a sloped ossified skull-crest, heavy prehistoric shoulders, gaunt sinewy ribs, and elongated killing forelimbs",
    "Beasts_F3": "archaic non-mundane mythic sky-reaper built with a serrated dark-bone skull-beak, craggy horned brow-ridge, hooked wing-joint talons, and heavy prehistoric pinions",
    "Beasts_F4": "colossal organic primeval siege-juggernaut armored in natural overlapping bone-scales, sweeping archaic horn-crown, and monumental living battering-ram weight",
    "Insects_F4": "innovative aristocratic dark-fantasy chitin knight with sculpted fluted thoracic armor, angular blade-edged carapace fins, and regal geometric translucent wings",
    "Insects_F7": "monumental dark-fantasy armored brood-carrier sculpted like a living obsidian-and-bone reliquary with heavy ribbed dorsal vaults and crushing iron-dark mandibles",
    "Demons_F1": "lean razor-clawed hell-stalker of grim sculptural menace, scarred ash-dark musculature, swept archaic horns, and taut predatory silhouette",
    "Celestials_F6": "solemn ash-winged exiled eclipse celestial with weathered charcoal-and-silver plumage, billowing tarnished-silver vestments, and austere classical presence",
    "Abyssals_F3": "asymmetric living cosmic-geological horror composed of shifting mineral-organic plates with deeply embedded iridescent sensory lenses pulsing in eerie stillness",
}

# Family keys eligible for Mature Adult Princess / Royal Female portrayal
PRINCESS_ELIGIBLE_FAMILIES = {
    "Warriors_F7", "Mages_F7", "Celestials_F2", "Celestials_F4", "Demons_F5", "Undead_F4",
}

# Families where ~18-20% unmasked diverse adult faces apply
UNMASKED_ELIGIBLE_TRIBES = {"Warriors", "Mages"}

# Safe sensory-thematic skill keywords (strictly solo-safe, element-safe, zero crowd words)
SAFE_SKILL_CUES: list[tuple[str, str, set[str] | None]] = [
    (r"\bcleave\b|\bsweep\b|\bscythe\b", "subtle visual echo of sweeping wide-arc cutting momentum", None),
    (r"\bstealth\b|\bshadow\b|\bveil\b", "hushed shadow-blending obscurity and silent ambush tension", None),
    (r"\bvenom\b|\bpoison\b|\btoxic\b|\bacid\b", "faint glistening alchemical venom sheen along claws or fangs", None),
    (r"\bbleed\b|\brend\b|\bfang\b|\bclaw\b", "serrated predatory edges primed for deep rending strikes", None),
    (r"\broot\b|\bthorn\b|\bbramble\b|\bvine\b", "entangling organic briar-tendrils stirring near its contact points", {"Nature", "Earth"}),
    (r"\bfreeze\b|\bfrost\b|\brime\b|\bglacial\b", "sharp crystalline frost-vapor radiating calmly from its form", {"Ice", "Water"}),
    (r"\bburn\b|\bscorch\b|\bember\b|\bpyre\b|\bcinder\b", "focused dry ember-heat shimmering cleanly along its strike edges", {"Fire"}),
    (r"\bpierce\b|\blance\b|\bneedle\b|\bspear\b", "tapered armor-piercing silhouette built for surgical penetration", None),
    (r"\bcocoon\b|\bcarapace\b|\bshell\b|\bbulwark\b", "interlocking defensive carapace plates radiating fortress-like endurance", None),
    (r"\bgravitic\b|\bquake\b|\bseismic\b|\bcrag\b", "heavy localized gravitational or seismic weight cracking nearby stone", {"Earth", "Dark", "Abyssals"}),
    (r"\bgale\b|\bcyclone\b|\btempest\b|\bwind\b", "crisp sheared wind-ribbons deflecting air around its silhouette", {"Air", "Electric"}),
    (r"\bsand\b|\bdune\b|\bdesert\b", "fine dry ochre sand streaming cleanly off weathered ridges", {"Sand"}),
    (r"\bcleanse\b|\bpurif\b|\bradiant\b|\bsolar\b", "austere clarifying beam of warm pale dawn radiance", {"Light"}),
]

# Negative phrases to sanitize when pulling text from families_80_visual_dna.json
NEGATIVE_FRAGMENT_RE = re.compile(
    r"\(\s*(?:zero|no|never|100%\s+dry[^)]*|not\s+[^)]*)\b[^)]*\)",
    flags=re.IGNORECASE,
)

# Forbidden literal Earth wildlife/pest terms in the POSITIVE prompt body
FORBIDDEN_POSITIVE_ANIMALS = [
    "wolf", "wolves", "dog", "dogs", "cat", "cats", "lion", "tiger", "panther", "hyena",
    "eagle", "owl", "hawk", "falcon", "buffalo", "cow", "pig", "boar", "gorilla", "deer",
    "stag", "rhino", "cockroach", "housefly", "tick", "frog", "lizard", "wasp", "beholder",
]


def is_ab_stance_card(card: dict[str, Any]) -> bool:
    try:
        ops = json.loads(card.get("v2_ops_json") or "{}")
    except Exception:
        return False
    if not isinstance(ops, dict):
        return False
    for bucket in ("passives", "actives"):
        for item in ops.get(bucket, []) or []:
            if isinstance(item, dict) and str(item.get("kind", "")).strip().lower() in ("arm_stance_a", "arm_stance_b"):
                return True
    return False


def verify_monster_partition(
    cards: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    all_mons = [c for c in cards if c.get("card_type") == "monster"]
    seen_ids: set[int] = set()
    regular, ab_stance, evolving, barriers = [], [], [], []
    for c in all_mons:
        cid = int(c["id"])
        assert cid not in seen_ids, f"Duplicate monster ID: {cid}"
        seen_ids.add(cid)
        is_bar = bool(c.get("is_barrier"))
        atk = int(c.get("atk") or 0)
        role = str(c.get("role") or "")
        is_ab = is_ab_stance_card(c)

        if is_bar:
            assert atk == 0, f"Barrier #{cid} has non-zero ATK={atk}"
            barriers.append(c)
        elif role == "Evolving":
            assert atk > 0 and not is_ab, f"Evolving #{cid} invalid atk/ab"
            evolving.append(c)
        elif is_ab:
            assert atk > 0, f"AB_Stance #{cid} has atk={atk}"
            ab_stance.append(c)
        else:
            assert atk > 0, f"Regular #{cid} has atk={atk}"
            regular.append(c)

    assert len(regular) == 730 and len(ab_stance) == 70 and len(evolving) == 80 and len(barriers) == 150
    return regular, ab_stance, evolving, barriers


def clean_positive_text(text: str) -> str:
    """Strips parenthetical negative caveats, raw IDs/tiers, and forbidden negative-priming clauses."""
    t = NEGATIVE_FRAGMENT_RE.sub("", text or "")
    # Remove trailing '— ZERO ...' or ', never ...' clauses
    t = re.split(r"\s+—\s+(?:ZERO|NO|NEVER)\b|\s*,\s*never\b|\s*;\s*never\b", t, maxsplit=1, flags=re.IGNORECASE)[0]
    t = re.sub(r"\b(?:zero|never|not\s+a|no\s+ordinary|no\s+plain|no\s+cartoon)\b[^.;,]*", "", t, flags=re.IGNORECASE)
    # Strip any internal reference IDs (#473), Tier labels, or raw stat tokens
    t = re.sub(r"\(\s*(?:like|e\.g\.,?|see)?\s*#\d+[^)]*\)", "", t, flags=re.IGNORECASE)
    t = re.sub(r"#\d+", "", t)
    t = re.sub(r"\b(?:tier\s*[1-7]|t[1-7]|atk|def)\b", "", t, flags=re.IGNORECASE)
    # Remove literal forbidden animal nouns if any remained in legacy descriptive text
    for fw in FORBIDDEN_POSITIVE_ANIMALS:
        t = re.sub(rf"\b{re.escape(fw)}s?\b", "primeval creature", t, flags=re.IGNORECASE)
    t = re.sub(r"\s{2,}", " ", t).strip(" ,;-.")
    return t


def pick_stat_build_phrase(atk: int, dfn: int, avg_atk: float, avg_def: float, role: str) -> str:
    """Translates raw ATK/DEF into pure visual proportions — ZERO numbers ever emitted."""
    atk_ratio = atk / max(1.0, avg_atk)
    def_ratio = dfn / max(1.0, avg_def)
    if atk_ratio >= 1.25 and def_ratio <= 0.85:
        return "razor-lean high-lethality build focused entirely on explosive striking power"
    if def_ratio >= 1.25 and atk_ratio <= 0.85:
        return "heavily fortified, broad-shouldered bastion build emphasizing immense physical resilience"
    if atk_ratio >= 1.18 and def_ratio >= 1.15:
        return "imposing powerhouse physique balancing crushing offensive might with formidable durability"
    if role == "Assassin":
        return "lithe, low-profile predator build stripped of unnecessary bulk for swift lethal motion"
    if role == "Defender":
        return "solid, deeply anchored sentinel physique built to absorb devastating blows"
    return "well-proportioned, battle-honed physique balanced between agility and enduring strength"


def extract_safe_skill_echo(card: dict[str, Any]) -> str:
    """Extracts at most one subtle, solo-safe, element-pure thematic cue from ability text."""
    raw_text = f"{card.get('active_skill') or ''} {card.get('desc') or ''}"
    # Strip negated passive clauses like 'Immune to Freeze/Burn/Poison'
    sanitized = re.sub(r"immune\s+to\s+[a-z,\s/&]+", "", raw_text, flags=re.IGNORECASE)
    sanitized = re.sub(r"cannot\s+be\s+[a-z,\s/&]+", "", sanitized, flags=re.IGNORECASE)
    elem = str(card.get("element") or "")
    for pat, cue, allowed_elems in SAFE_SKILL_CUES:
        if allowed_elems is not None and elem not in allowed_elems:
            continue
        if re.search(pat, sanitized, flags=re.IGNORECASE):
            return cue
    return ""


def build_humanoid_flavor(tribe: str, fam_key: str, element: str, s_idx: int) -> str:
    """Adds varied faces, princess exceptions, mage conduits, or unarmed demon variety cleanly."""
    parts: list[str] = []
    if fam_key in PRINCESS_ELIGIBLE_FAMILIES and (s_idx % 4 == 1):
        parts.append(PRINCESS_ROYAL_FACES[s_idx % len(PRINCESS_ROYAL_FACES)])
    elif tribe in UNMASKED_ELIGIBLE_TRIBES and (s_idx % 5 == 2):
        parts.append(UNMASKED_MATURE_FACES[s_idx % len(UNMASKED_MATURE_FACES)])
    elif tribe == "Celestials" and (s_idx % 2 == 0):
        parts.append("an uncovered serene mature adult celestial countenance with luminous pupil-less eyes and timeless dignity")

    if tribe == "Mages":
        parts.append(MAGE_CONDUIT_VARIATIONS[s_idx % len(MAGE_CONDUIT_VARIATIONS)])
    elif tribe == "Demons" and (s_idx % 2 == 0):
        parts.append("fighting completely unarmed with natural obsidian claws, curved horns, and raw infernal presence")

    if fam_key == "Mages_F4" and element == "Water":
        parts.append("unmistakably a robed dark-fantasy arcane tide-mage channeling dense abyssal water magic")
    return "; ".join(parts)


def build_evolving_stage_clause(stage: int) -> tuple[str, str]:
    """Returns (front_lead_clause, closing_escalation_clause) with explicit pose, camera & demeanor evolution."""
    if stage == 1:
        return (
            "INCIPIENT STAGE ONE FORM:",
            "Compact, lean nascent form with modest proportions, minimal ornamentation, and alert, hungry, battle-ready body language eager to prove itself.",
        )
    if stage == 2:
        return (
            "ASCENDED STAGE TWO EVOLUTION (preserve the recognizable creature lineage from the attached Stage One reference image, "
            "but COMPLETELY CHANGE THE POSE, WEAPON/LIMB CARRIAGE, AND CAMERA ANGLE—do NOT repeat Stage One's stance):",
            "Visibly larger, heavier, and battle-hardened—gaining intricate sculpted armor or matured natural plates, sharper elongated crests/horns/wings, "
            "and a brand-new dynamic, aggressive veteran posture radiating fierce awakened confidence and active battlefield dominance.",
        )
    return (
        "SUPREME FINAL APEX EVOLUTION — STAGE THREE ABSOLUTE SOVEREIGNTY (preserve the ancestral lineage from the attached Stage Two reference image, "
        "but COMPLETELY TRANSFORM THE POSE, COMPOSITION, AND CAMERA PERSPECTIVE—NEVER copy Stage Two's stance or weapon grip):",
        "Monumental godlike stature framed from a towering low-angle perspective. Instead of straining or swinging frantically, embody effortless, "
        "unhurried sovereign stillness and supreme arrogant composure—weapon held casually in one hand, planted effortlessly, or abandoned for sheer "
        "unbothered dominance—head tilted slightly with a cold, contemptuous downward gaze looking down in quiet imperial disdain upon lesser creatures, "
        "crowned with grand ancestral regalia or vast towering wings/plates while the surrounding sky and lighting bow to its overwhelming elemental supremacy.",
    )


def build_manifest_record(
    card: dict[str, Any],
    ar_map: dict[int, dict[str, Any]],
    fam_dna: dict[str, Any],
    tier_avgs: dict[int, tuple[float, float]],
    s_idx: int,
    stage: int = 1,
) -> dict[str, Any]:
    cid = int(card["id"])
    tribe = str(card["tribe"])
    fam_id = int(card.get("visualFamilyId") or 1)
    fam_key = f"{tribe}_F{fam_id}"
    element = str(card["element"])
    role = str(card.get("role") or "Attacker")
    tier_num = int(card.get("tier_num") or 1)
    atk = int(card.get("atk") or 0)
    dfn = int(card.get("def") or 0)
    is_ab = is_ab_stance_card(card)

    if role == "Evolving":
        mcat = f"Evolving_S{stage}"
        fname = f"{cid}.jpg" if stage == 1 else f"{cid}_s{stage}.jpg"
    elif is_ab:
        mcat = "AB_Stance"
        fname = f"{cid}.jpg"
    else:
        mcat = "Regular"
        fname = f"{cid}.jpg"

    avg_atk, avg_def = tier_avgs.get(tier_num, (10.0, 20.0))
    if role == "Evolving":
        if stage == 1:
            eff_tier = min(2, tier_num)
            build_phrase = "lean, compact nascent physique with agile unadorned proportions"
            role_phrase = "raw emerging potential and focused untamed vigor"
        elif stage == 2:
            eff_tier = min(5, tier_num + 2)
            build_phrase = "expanded, formidable battle-hardened physique with heavy matured anatomy and sharpened weapons or claws"
            role_phrase = "awakened champion power, fierce seasoned dominance, and unmistakable elite authority"
        else:
            eff_tier = 7
            build_phrase = "colossal, awe-inspiring supreme sovereign physique radiating overwhelming apex power and unbothered legendary weight"
            role_phrase = "absolute serene arrogance, effortless invincibility, and a cold contemptuous gaze looking down on all lesser beings"
        tier_phrase = TIER_VISUAL_PRESENCE.get(eff_tier, TIER_VISUAL_PRESENCE[7])
    else:
        build_phrase = pick_stat_build_phrase(atk, dfn, avg_atk, avg_def, role)
        tier_phrase = TIER_VISUAL_PRESENCE.get(tier_num, TIER_VISUAL_PRESENCE[3])
        role_phrase = ROLE_NATURE.get(role, ROLE_NATURE["Attacker"])

    # Level 1 Family DNA + Level 2 Unique Creature Archetype (800 distinct forms, zero cross-element recolors!)
    fam_identity_raw = fam_dna["family_identity"].split("—")[0].strip()
    invariants = fam_dna.get("morphological_invariants") or []
    variations = fam_dna.get("allowed_variations") or []
    inv_pick = clean_positive_text(invariants[s_idx % len(invariants)]) if invariants else ""
    var_pick = clean_positive_text(variations[s_idx % len(variations)]) if variations else ""
    elem_adapt = clean_positive_text(fam_dna.get("element_adaptation", {}).get(element, ""))
    elem_anchor = ELEMENT_MATERIAL_ANCHOR.get(element, "")

    # Unique per-card archetype from FAMILY_10_FORMS (guarantees 10 distinct silhouettes per family across the 10 elements!)
    forms_pool = FAMILY_10_FORMS.get(fam_key) or []
    unique_form = clean_positive_text(forms_pool[s_idx % len(forms_pool)]) if forms_pool else ""

    # Concrete non-cliche setting from ELEMENT_16_SETTINGS (prevents 85% rocky-beach / volcano default backgrounds!)
    settings_pool = ELEMENT_16_SETTINGS.get(element) or []
    setting_idx = (cid * 5 + fam_id * 3 + s_idx * 7) % len(settings_pool) if settings_pool else 0
    setting_phrase = clean_positive_text(settings_pool[setting_idx]) if settings_pool else "in an atmospheric dark-fantasy ruin"

    core_anatomy = unique_form if unique_form else FAMILY_POSITIVE_REFINEMENTS.get(fam_key, f"{fam_identity_raw} anatomy featuring {inv_pick}")
    distinctive_feature = var_pick.split(";")[0].strip() if var_pick else inv_pick

    humanoid_flavor = build_humanoid_flavor(tribe, fam_key, element, s_idx)
    skill_echo = extract_safe_skill_echo(card)

    # Concise unique Level 2 visual identity summary
    stage_tag = f" (Stage {stage})" if role == "Evolving" else (" [Dual-Intent Ambush]" if is_ab else "")
    form_short = (unique_form[:65] + "…") if len(unique_form) > 65 else (unique_form or fam_identity_raw)
    visual_identity_summary = f"{element} {form_short} — {role} #{cid}{stage_tag}"

    # Assemble clean positive creature description (ZERO raw stats, ZERO negative-priming phrases)
    evo_lead, evo_tail = build_evolving_stage_clause(stage) if role == "Evolving" else ("", "")
    subject_sentences: list[str] = []
    if evo_lead:
        subject_sentences.append(evo_lead)
    subject_sentences.extend([
        f"A solitary {element.lower()}-infused dark-fantasy {core_anatomy} ({tribe} lineage).",
        f"Setting: {setting_phrase}.",
        f"Built with a {build_phrase} and {tier_phrase}, expressing {role_phrase}.",
    ])
    if humanoid_flavor:
        subject_sentences.append(f"Character detail: {humanoid_flavor}.")
    elif distinctive_feature:
        subject_sentences.append(f"Anatomical character: {distinctive_feature}.")

    # Pick rotating 8-palette surface/color spectrum per element so cards of the same element never look monochrome
    palettes = ELEMENT_PALETTE_SPECTRUM.get(element, [])
    palette_idx = (cid * 3 + fam_id + s_idx) % len(palettes) if palettes else 0
    palette_phrase = palettes[palette_idx] if palettes else ELEMENT_MATERIAL_ANCHOR.get(element, "")

    # Element integration: combine diverse surface palette with clean family adaptation (avoiding repetitive magma-crack skin on non-obsidian Fire palettes)
    elem_short = elem_adapt.split(".")[0].strip()
    if element == "Fire" and palette_idx != 7:
        elem_short = re.sub(
            r"\b(?:charred|soot-hardened|basalt-like|molten|lava-cracked|ember-veined)\b",
            "heat-forged",
            elem_short,
            flags=re.IGNORECASE,
        )
    if elem_short:
        subject_sentences.append(f"Color & material palette: {palette_phrase}; elemental trait: {elem_short}.")
    else:
        subject_sentences.append(f"Color & material palette: {palette_phrase}.")

    if is_ab:
        subject_sentences.append(
            "Subtle coiled dual-intent ambush tension—alert, calculating, and poised between two decisive responses."
        )
    if skill_echo:
        subject_sentences.append(f"Optional atmospheric hint: {skill_echo}.")
    if evo_tail:
        subject_sentences.append(evo_tail)

    positive_body = " ".join(s.strip() for s in subject_sentences if s.strip())
    final_prompt = f"{STYLE_OPEN} {positive_body} {CREATIVE_FREEDOM_CLAUSE} {GLOBAL_EXCLUSIONS}"
    final_prompt = re.sub(r"\s{2,}", " ", final_prompt).strip()

    internal_design_spec = (
        f"Family: {fam_key} ({fam_dna['treatment_tier']}) | Lineage: {fam_dna['family_identity']}\n"
        f"Stats Reference (Internal Only): T{tier_num} | {role} | ATK={atk} / DEF={dfn} | Category={mcat}\n"
        f"Body Plan & Build: {build_phrase}\n"
        f"Distinctive Features: {distinctive_feature or core_anatomy}\n"
        f"Element Adaptation ({element}): {elem_adapt}"
    )

    ar_name = ar_map.get(cid, {}).get("name", "")
    status_note = f"{fam_key} ({fam_dna['treatment_tier']}) | {element} | T{tier_num} | {role} | {atk}/{dfn}"
    if role == "Evolving":
        status_note += f" | Stage {stage}"
    elif is_ab:
        status_note += " | A/B Stance"

    return {
        "card_id": cid,
        "filename": fname,
        "card_name": str(card.get("name") or f"Card #{cid}"),
        "card_name_ar": ar_name,
        "card_type": "Monster",
        "monster_category": mcat,
        "stage": stage,
        "tribe": tribe,
        "family_key": fam_key,
        "visual_family_id": fam_id,
        "family_name_ar": fam_dna.get("original_family_ar", ""),
        "treatment_tier": fam_dna["treatment_tier"],
        "element": element,
        "tier_num": tier_num,
        "role": role,
        "atk": atk,
        "def": dfn,
        "status_note": status_note,
        "visual_identity_summary": visual_identity_summary,
        "internal_design_spec": internal_design_spec,
        "positive_body": positive_body,
        "final_image_prompt": final_prompt,
        "word_count": len(final_prompt.split()),
    }


def audit_records(records: list[dict[str, Any]]) -> list[str]:
    issues: list[str] = []
    seen_identities: dict[str, set[str]] = collections.defaultdict(set)

    for r in records:
        pos = r["positive_body"].lower()
        cid = r["card_id"]

        # 1. Zero raw stat numbers or Tier labels in positive prompt
        if re.search(r"\batk\b|\bdef\b|\btier\s*[1-7]\b|\bt[1-7]\b|#\d+", pos):
            issues.append(f"#{cid}: raw stat/tier/id leaked into positive prompt")

        # 2. Zero forbidden Earth wildlife/pest nouns in positive prompt
        for fw in FORBIDDEN_POSITIVE_ANIMALS:
            if re.search(rf"\b{re.escape(fw)}\b", pos):
                issues.append(f"#{cid}: forbidden animal noun '{fw}' in positive prompt")

        # 3. Zero negative-priming phrases in positive prompt
        if re.search(r"\bnot a\b|\bnever a\b|\bzero \w+|\bno cartoon\b|\bno ordinary\b", pos):
            issues.append(f"#{cid}: negative-priming phrase leaked into positive prompt")

        # 4. Zero ground magic circles or chains/straps in positive prompt
        if re.search(r"\bmagic circle\b|\bsummoning sigil\b|\btrap-runes\b|\bchains\b|\bstraps\b|\brivets\b", pos):
            issues.append(f"#{cid}: banned trope leaked into positive prompt")

        # 5. Unique visual_identity_summary per family+stage
        k = f"{r['family_key']}_s{r['stage']}"
        if r["visual_identity_summary"] in seen_identities[k]:
            issues.append(f"#{cid}: duplicate visual_identity_summary in {k}")
        seen_identities[k].add(r["visual_identity_summary"])

    return issues


def write_excel_sheet(records: list[dict[str, Any]], out_path: str, sheet_title: str) -> None:
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = sheet_title[:31]

    headers = [
        "ID",
        "Filename",
        "Card Name",
        "Type",
        "Monster Category",
        "Status",
        "Family",
        "Element",
        "Tier",
        "Role",
        "Visual Identity Summary",
        "Internal Design Spec",
        "Word Count",
        "Final Art Prompt",
    ]
    ws.append(headers)

    header_fill = PatternFill("solid", fgColor="1F2937")
    header_font = Font(bold=True, color="FFFFFF", size=11)
    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    for r in records:
        ws.append([
            r["card_id"],
            r["filename"],
            r["card_name"],
            r["card_type"],
            r["monster_category"],
            r["status_note"],
            r["family_key"],
            r["element"],
            f"T{r['tier_num']}",
            r["role"],
            r["visual_identity_summary"],
            r["internal_design_spec"],
            r["word_count"],
            r["final_image_prompt"],
        ])

    ws.freeze_panes = "A2"
    widths = {
        "A": 8, "B": 13, "C": 28, "D": 10, "E": 16, "F": 38, "G": 14,
        "H": 11, "I": 8, "J": 12, "K": 36, "L": 48, "M": 11, "N": 95,
    }
    for col, w in widths.items():
        ws.column_dimensions[col].width = w

    for row_idx in range(2, ws.max_row + 1):
        for col_idx in range(1, len(headers) + 1):
            ws.cell(row=row_idx, column=col_idx).alignment = Alignment(vertical="top", wrap_text=True)

    wb.save(out_path)


def export_by_family(records: list[dict[str, Any]], out_dir: str) -> tuple[int, int]:
    if os.path.isdir(out_dir):
        shutil.rmtree(out_dir)
    os.makedirs(out_dir, exist_ok=True)

    grouped: dict[tuple[str, int], list[dict[str, Any]]] = collections.defaultdict(list)
    for r in records:
        if r["monster_category"] in ("Regular", "AB_Stance"):
            grouped[(r["tribe"], r["visual_family_id"])].append(r)

    n_files = 0
    n_rows = 0
    for (tribe, fid), recs in sorted(grouped.items()):
        recs_sorted = sorted(recs, key=lambda x: x["card_id"])
        folder = os.path.join(out_dir, TRIBE_AR_FOLDER[tribe])
        safe_ar = re.sub(r'[\\/:*?"<>|]+', "_", recs_sorted[0]["family_name_ar"]).strip()
        fname = f"F{fid}_{safe_ar}_Replace.xlsx"
        write_excel_sheet(recs_sorted, os.path.join(folder, fname), f"{tribe}_F{fid}")
        n_files += 1
        n_rows += len(recs_sorted)
    return n_files, n_rows


def export_independent_evolving(records: list[dict[str, Any]], out_dir: str) -> dict[str, int]:
    if os.path.isdir(out_dir):
        shutil.rmtree(out_dir)
    os.makedirs(out_dir, exist_ok=True)

    evo_all = sorted(
        [r for r in records if r["monster_category"].startswith("Evolving_")],
        key=lambda x: (x["stage"], x["card_id"]),
    )
    counts: dict[str, int] = {}
    for st in (1, 2, 3):
        subset = [r for r in evo_all if r["stage"] == st]
        write_excel_sheet(subset, os.path.join(out_dir, f"Evolving_Stage{st}_80_Replace.xlsx"), f"Evolving_S{st}")
        counts[f"S{st}"] = len(subset)
    write_excel_sheet(evo_all, os.path.join(out_dir, "Evolving_All_240_Replace.xlsx"), "Evolving_All_240")
    counts["All"] = len(evo_all)
    return counts


def main() -> None:
    with open(CARDS_JSON, "r", encoding="utf-8") as f:
        cards = json.load(f)["cards"]
    with open(CARDS_AR_JSON, "r", encoding="utf-8") as f:
        ar_map = {int(c["id"]): c for c in json.load(f)["cards"]}
    with open(FAMILIES_DNA_JSON, "r", encoding="utf-8") as f:
        fam_dna_map = {fam["family_key"]: fam for fam in json.load(f)["families"]}

    regular_monsters, ab_monsters, evo_monsters, barrier_monsters = verify_monster_partition(cards)
    print(
        f"Partition Verified: Regular={len(regular_monsters)}, AB_Stance={len(ab_monsters)}, "
        f"Evolving={len(evo_monsters)}, Barrier={len(barrier_monsters)} (Total=1030, 0 overlap)"
    )

    by_tier: dict[int, list[tuple[int, int]]] = collections.defaultdict(list)
    for c in regular_monsters:
        by_tier[int(c["tier_num"])].append((int(c["atk"]), int(c["def"])))
    tier_avgs = {
        t: (sum(x[0] for x in vals) / len(vals), sum(x[1] for x in vals) / len(vals))
        for t, vals in by_tier.items()
    }

    attack_monsters = sorted(
        regular_monsters + ab_monsters + evo_monsters,
        key=lambda x: (int(x.get("tier_num") or 1), int(x["id"])),
    )

    fam_counters: dict[str, int] = collections.defaultdict(int)
    records: list[dict[str, Any]] = []

    for c in attack_monsters:
        fam_key = f"{c['tribe']}_F{int(c.get('visualFamilyId') or 1)}"
        s_idx = fam_counters[fam_key]
        fam_counters[fam_key] += 1
        fam_dna = fam_dna_map[fam_key]
        if c.get("role") == "Evolving":
            for st in (1, 2, 3):
                records.append(build_manifest_record(c, ar_map, fam_dna, tier_avgs, s_idx, stage=st))
        else:
            records.append(build_manifest_record(c, ar_map, fam_dna, tier_avgs, s_idx, stage=1))

    issues = audit_records(records)
    assert not issues, f"QA Audit failed with {len(issues)} issues:\n" + "\n".join(issues[:25])

    # Clean up legacy distributed Docs folders (user works strictly from Desktop master workbooks)
    for legacy_dir in (BY_FAMILY_DIR, EVOLVING_INDEPENDENT_DIR):
        if os.path.isdir(legacy_dir):
            shutil.rmtree(legacy_dir)

    # Export Desktop master workbooks sorted strictly by numeric ID
    reg_ab_sorted = sorted(
        [r for r in records if r["monster_category"] in ("Regular", "AB_Stance")],
        key=lambda x: x["card_id"],
    )
    evo_sorted = sorted(
        [r for r in records if r["monster_category"].startswith("Evolving_")],
        key=lambda x: (x["stage"], x["card_id"]),
    )
    write_excel_sheet(reg_ab_sorted, DESKTOP_REGULAR_AB_XLSX, "Regular_AB_800_V4_2")
    write_excel_sheet(evo_sorted, DESKTOP_EVOLVING_XLSX, "Evolving_240_V4_2")

    with open(MANIFEST_JSON, "w", encoding="utf-8") as f:
        json.dump(
            {
                "prompt_version": PROMPT_VERSION,
                "philosophy": "Deck of Veils: Identity Without Creative Restrictions + 8-Palette Element Diversity",
                "total_rows": len(records),
                "category_counts": dict(collections.Counter(r["monster_category"] for r in records)),
                "desktop_regular_ab_xlsx": DESKTOP_REGULAR_AB_XLSX,
                "desktop_evolving_xlsx": DESKTOP_EVOLVING_XLSX,
                "records": records,
            },
            f,
            ensure_ascii=False,
            indent=2,
        )

    wcs = [r["word_count"] for r in records]
    print(f"V4.2 Manifest Saved: {MANIFEST_JSON} ({len(records)} rows)")
    print(f"Desktop Regular+AB (ID-sorted): {len(reg_ab_sorted)} rows -> {DESKTOP_REGULAR_AB_XLSX}")
    print(f"Desktop Evolving (Stage,ID-sorted): {len(evo_sorted)} rows -> {DESKTOP_EVOLVING_XLSX}")
    print(f"Word Count: min={min(wcs)}, avg={sum(wcs)/len(wcs):.1f}, max={max(wcs)}")
    print(f"QA Audit Issues: {len(issues)} (PASS)")


if __name__ == "__main__":
    main()
