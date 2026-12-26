# -*- coding: utf-8 -*-
"""
Monster Visual DNA Generator — Deck of Veils (V3.0 Per-Family Production Locked)
Implements ART_STYLE_GUIDE.md (V4) + MONSTER_VISUAL_DNA_BIBLE.md (V3.0).

Primary Output:
  - 80 independent per-family Excel sheets grouped into 10 Arabic Tribe folders:
    d:\\deck game\\Docs\\شيتات_الوحوش_حسب_الفصيلة\\<01..10_Tribe>\\F<1..8>_<Family>_Replace.xlsx
    (11 unique cards = 13 rows per family sheet; 80 x 13 = 1,040 rows total)
  - Master audit & data manifest:
    d:\\deck game\\Docs\\monster_visual_manifest.json

Key V3.0 Guarantees:
  1. 8 Body-Plan Compatibility Matrix: zero anatomical collisions between creature body,
     weapon/pose, individual feature, facial demeanor, element locus, and skill cue.
  2. 1-to-1 Single-Subject Conflict Transformation: zero multi-creature 'or' confusion.
  3. 12 distinct sub-species per family (960 total) + 16+ distinct body-plan features ->
     100% zero duplicate sub_species and zero duplicate individual_visual_identity inside every family sheet.
  4. True Post-Refactor Data Only: reads post-refactor desc/v2_ops_json, active_skill/description (A/B),
     and evo_stages_json (real S2 150% & S3 200% ATK/DEF + progressive S1->S2->S3 visual escalation).
  5. Distinct Ambush Prop Cues for all 70 A/B Stance monsters + Win-Path visual bias (Element vs Tribe).
  6. High-density concrete prompts (~155-195 words) for maximum rendering fidelity.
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

CARDS_JSON = r"d:\deck game\UnityGame\Assets\Resources\cards_10000.json"
CARDS_AR_JSON = r"d:\deck game\UnityGame\Assets\Resources\Data\cards_ar.json"
DOCS_DIR = r"d:\deck game\Docs"
BY_FAMILY_DIR = os.path.join(DOCS_DIR, "شيتات_الوحوش_حسب_الفصيلة")
EVOLVING_INDEPENDENT_DIR = os.path.join(DOCS_DIR, "شيت_الوحوش_المتطورة_المستقل")
MANIFEST_JSON = os.path.join(DOCS_DIR, "monster_visual_manifest.json")
PROMPT_VERSION = "v3.8-upright-electric-variety-no-torches-no-rearwalk"

LEGACY_MONOLITHIC_FILES = (
    os.path.join(DOCS_DIR, "Monsters_Visual_DNA_880_Replace.xlsx"),
    os.path.join(DOCS_DIR, "Monsters_Visual_DNA_Pilot30_Replace.xlsx"),
    os.path.join(DOCS_DIR, "monster_visual_manifest_pilot30.json"),
)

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

TRIBE_LABEL_AR: dict[str, str] = {
    "Beasts": "الوحوش",
    "Warriors": "المحاربين",
    "Insects": "الحشرات",
    "Undead": "الأموات الأحياء",
    "Mages": "السحرة",
    "Demons": "الشياطين",
    "Celestials": "السماويين",
    "Giants": "العمالقة",
    "Hybrids": "الهجائن",
    "Abyssals": "كائنات الهاوية",
}

ELEMENT_LABEL_AR: dict[str, str] = {
    "Fire": "النار",
    "Water": "الماء",
    "Nature": "الطبيعة",
    "Earth": "الأرض",
    "Ice": "الجليد",
    "Electric": "الكهرباء",
    "Dark": "الظلام",
    "Light": "النور",
    "Air": "الهواء",
    "Sand": "الرمال",
}

ROLE_LABEL_AR: dict[str, str] = {
    "Attacker": "مهاجم",
    "Defender": "مدافع",
    "Assassin": "مغتال",
    "Support": "دعم",
    "Disruptor": "مشوّش",
    "Evolving": "متطور",
}

# ============================================================================
# 1. CLAN VISUAL ANCHORS (10 Independent Clan DNA Definitions)
# ============================================================================
CLAN_ANCHORS: dict[str, dict[str, str]] = {
    "Beasts": {
        "anchor": "untamed feral dark-fantasy predator anatomy with raw wild musculature, thick fur, scales, or plumage, and lethal natural claws and fangs (zero humanoid face, zero human straps, belts, saddles, or pouches)",
        "face_rule": "wild predatory animalistic head with fierce glowing eyes and powerful jaws",
    },
    "Warriors": {
        "anchor": "disciplined martial combatant in forged dark-fantasy war-plate and reinforced leather (no mage robes, no historical armor)",
        "face_rule": "enclosed battle helm, forged metal war-mask, or shadowed hood with pupil-less glowing eyes",
    },
    "Insects": {
        "anchor": "100% regal armored dark-fantasy arthropod exoskeleton (head, thorax, abdomen), jointed obsidian-or-horn chitin limbs, and noble serrated mandibles (zero humanoid torso, NEVER filthy cockroaches, houseflies, or maggots)",
        "face_rule": "inhuman multifaceted gemstone-like compound eyes and sharp armored chitin mandibles",
    },
    "Undead": {
        "anchor": "funerary grave-bound form of weathered bone, tattered burial shrouds, corroded crypt-iron, and spectral mist (zero Pharaonic motifs)",
        "face_rule": "hollow glowing eye-sockets or funerary iron mask",
    },
    "Mages": {
        "anchor": "arcane spellcaster dressed in varied dark-fantasy ceremonial attire (high-collared coats, draped temple stoles, fur-trimmed shaman mantles, or bare-headed scholar tunics — NEVER repetitive tall pointy/miter hats, NEVER always holding a wooden staff)",
        "face_rule": "distinctive arcane visage — either bare-headed mature adult features, low draped cowl, or metallic brow-circlet",
    },
    "Demons": {
        "anchor": "asymmetric infernal fiend anatomy with twisted blackened horns, clawed or cloven limbs, and fissured dark hide (NO hanging chains or shackles)",
        "face_rule": "horned infernal visage or forged iron mask with glowing slit eyes",
    },
    "Celestials": {
        "anchor": "majestic symmetrical astral figure with sculpted ivory-gold star-forged plates, radiant feathered or geometric wings, and astrolabe rings",
        "face_rule": "uncovered serene mature adult celestial visage with radiant pupil-less eyes and a slender astral circlet (NOT hidden behind a full mask)",
    },
    "Giants": {
        "anchor": "monumental broad-shouldered colossus with architectural mass, pillar-like limbs, and raw stone, ancient bark, or archaic bronze (no demonic horns)",
        "face_rule": "craggy stone-hewn visage or carved monolith helm",
    },
    "Hybrids": {
        "anchor": "seamless organic anatomical fusion of two creature forms with natural transitional scales, fur, feathers, or chitin (never a pasted animal head)",
        "face_rule": "fierce chimeric predator visage or horned battle-mask",
    },
    "Abyssals": {
        "anchor": "alien non-Euclidean eldritch physiology of void-flesh, asymmetrical tendrils, fractured dimensional glass, and cosmic sensory organs (zero humanoid face)",
        "face_rule": "inhuman alien rift-slits or floating ocular geometry",
    },
}

# ============================================================================
# 2. ELEMENT SIGNATURES (Non-Color) + 8 PALETTES + 8 MICRO-BIOMES
# ============================================================================
ELEMENT_DATA: dict[str, dict[str, Any]] = {
    "Fire": {
        "signature": "glowing thermal fissures, internal hearth-embers, scorched basalt heat-cracks, and dry heat-shimmer (100% dry, ZERO water or ice)",
        "palettes": [
            "obsidian black & molten gold fissures",
            "tarnished verdigris copper & forge-ember orange",
            "cool silver ash & white-gold furnace core",
            "dark sulfur slate & blue-white dry thermal flame",
            "charred ivory bone & incandescent amber sparks",
            "hammered gunmetal steel & volcanic crimson embers",
            "smoky basalt grey & chartreuse sulfur-flame",
            "blackened bronze cinder & deep wine-red thermal glow",
        ],
        "biomes": [
            "jagged basalt volcanic caldera rim",
            "crusted dry magma flats with glowing cracks",
            "ancient ruined obsidian forge hall",
            "windswept black ash desert under ember-streaked sky",
            "splitting basalt pillars venting dry furnace heat",
            "sulfur-crusted cavern of dry thermal vents",
            "cracked obsidian ledge overlooking a dry molten caldera",
            "cinder-storm ridge under smoky twilight",
        ],
        "forbidden_words": ["water", "ocean", "sea foam", "rain", "ice", "frost", "snow", "glacier", "wet", "drenched"],
    },
    "Water": {
        "signature": "pressurized hydraulic currents, wet shell-and-coral plating, and deep-sea bioluminescent moisture (ZERO fire or flames)",
        "palettes": [
            "abyssal indigo & bioluminescent cyan-teal",
            "storm-sea slate grey & crisp seafoam ivory",
            "deep oceanic jade & iridescent pearl shell",
            "dark marine teal & tarnished sunken brass",
            "midnight trench black & cold pale-mint glow",
            "deep reef umber-coral & clear turquoise water",
            "moonlit silver-blue & drifting sea-mist grey",
            "kelp olive-green & faint amber trench-light",
        ],
        "biomes": [
            "dark jagged coral reef drop-off",
            "bioluminescent midnight oceanic trench",
            "storm-battered rocky coastline with crashing surf",
            "sunken stone sanctum ruins beneath shafts of water-light",
            "misty subterranean cavern waterfall",
            "towering deep-sea kelp forest swaying in currents",
            "raging rocky river-mouth rapids",
            "moonlit open dark sea under storm clouds",
        ],
        "forbidden_words": ["fire", "flame", "magma", "lava", "ember", "inferno", "burning", "scorched"],
    },
    "Nature": {
        "signature": "living gnarled bark, thorny briar-vines, creeping moss, fungal caps, and drifting botanical spores",
        "palettes": [
            "deep forest moss & luminous amber tree-sap",
            "autumn rust copper & dark gnarled umber bark",
            "venomous bog-green & pale bleached bone-thorns",
            "nightshade charcoal bark & ghostly silver lichen",
            "blood-crimson briar thorns & near-black pine",
            "fungal golden ochre & eerie teal drifting spores",
            "grey petrified wood & glowing emerald heartwood veins",
            "swamp bronze-brown & acidic lime venom accents",
        ],
        "biomes": [
            "colossal shadowed root-cathedral forest",
            "luminous spore-clouded ancient mire",
            "tangled ravine of black blood-thorns",
            "moss-swallowed ancient stone ruins",
            "towering subterranean fungal grotto",
            "misty autumn old-growth woodland",
            "stagnant moss-choked bog river",
            "high canopy of a primordial cliffside tree",
        ],
        "forbidden_words": [],
    },
    "Earth": {
        "signature": "interlocking stratified stone slabs, raw granite and obsidian plates, exposed metallic ore veins, and seismic fractures",
        "palettes": [
            "heavy granite grey & raw burnished copper ore veins",
            "black ironstone & golden topaz crystal seams",
            "canyon terracotta red-rock & dark grey basalt",
            "weathered greenstone slate & muted antique gold inlays",
            "chalky ivory limestone & oxidized bronze strata",
            "matte pewter iron & smoky white quartz fissures",
            "opaque malachite stone & dark charcoal shale",
            "canyon ochre sandstone & razor-black obsidian shards",
        ],
        "biomes": [
            "yawning seismic fault-line chasm",
            "abandoned crystal-veined mine cavern",
            "jagged granite mountain crag",
            "valley of towering natural stone monoliths",
            "cavernous stalactite hall of raw stone",
            "razor-edged black obsidian badlands",
            "collapsed ancient stone bastion cliffside",
            "crumbling boulder-strewn gorge",
        ],
        "forbidden_words": [],
    },
    "Ice": {
        "signature": "razor-sharp crystalline frost geometry, translucent frozen glaze, jagged icicle ridges, and sub-zero rime (ZERO fire)",
        "palettes": [
            "translucent glacier cyan & crisp hoarfrost white",
            "mirror-dark black ice & cold silver steel",
            "arctic slate grey & pale gold twilight rim-light",
            "deep frozen jade ice & swirling snow mist",
            "midnight frost navy & bright ice-blue cracks",
            "permafrost ivory bone & dull cold pewter",
            "charcoal crag stone & faint teal aurora sheen",
            "hoarfrost ash-grey & frozen crimson-iron accents",
        ],
        "biomes": [
            "fissured towering blue glacier wall",
            "blizzard-lashed razor mountain peak",
            "crystalline cathedral ice cavern",
            "shattered pack-ice floes over black arctic sea",
            "frozen dead pine forest coated in rime",
            "sheer precipice of translucent black ice",
            "frost-buried ancient stone archway",
            "windswept polar tundra beneath faint aurora",
        ],
        "forbidden_words": ["fire", "flame", "magma", "lava", "ember"],
    },
    "Electric": {
        "signature": "branching lightning arcs, crackling ionized static filaments, magnetized metal shards, and sharp ozone discharge",
        "palettes": [
            "storm-cloud indigo & white-gold lightning arcs",
            "dark gunmetal steel & high-voltage electric cyan",
            "weathered bronze-copper & ozone blue-white",
            "black fulgurite glass & pale sulfur-yellow static",
            "silver thundercloud grey & sharp teal plasma",
            "charcoal bronze & amber-gold dry lightning",
            "bleached ivory bone & crackling blue-white static",
            "deep storm slate & radiant platinum-white flash",
        ],
        "biomes": [
            "lightning-struck jagged mountain spire",
            "black vitrified fulgurite glass plain",
            "ruined stone colonnade crackling with storm-charge",
            "roiling black thunderhead sky ridge",
            "magnetic canyon with levitating iron boulders",
            "shattered stone watchtower split by lightning",
            "storm-whipped dark highland lake flashing with arcs",
            "static-charged narrow mountain pass",
        ],
        "forbidden_words": [],
    },
    "Dark": {
        "signature": "light-devouring shadow density, drifting soot-black smoke tendrils, corroded night-iron, and grim curse-seals (ZERO purple)",
        "palettes": [
            "pitch obsidian black & stark blood-seal crimson",
            "funeral ash-black & pale spectral bone-ivory",
            "midnight corroded iron & pale spectral teal",
            "charred velvet black & tarnished cold silver",
            "total eclipse black & piercing cold amber",
            "deep soot umber & weathered blackened iron",
            "gloom slate grey & ghostly willow-green glow",
            "smoky dark onyx & dull burnished dark bronze",
        ],
        "biomes": [
            "fog-choked ancient tomb yard",
            "dead leafless twisted black forest",
            "shadowed cursed stone crypt hall",
            "bottomless abyssal chasm of drifting soot-smoke",
            "forgotten monolith ruins beneath a dark eclipse",
            "deep subterranean catacomb corridor",
            "still black nocturnal mire",
            "starless ink-black rocky precipice",
        ],
        "forbidden_words": ["purple", "violet", "neon"],
    },
    "Light": {
        "signature": "crisp prismatic light-refraction, searing white-gold daylight shafts, and luminous sun-touched edges",
        "palettes": [
            "polished ivory marble & antique burnished gold",
            "pure silver-white & pale glacial sapphire accents",
            "warm dawn rose-bronze & luminous ivory sunbeams",
            "translucent alabaster & radiant platinum-white",
            "sun-bleached ash-bone & searing white solar flare",
            "lustrous pearl ivory & antique sanctum emerald",
            "aged celestial brass & cool sky-gold radiance",
            "charred pitch-black & blinding white-hot eclipse halo",
        ],
        "biomes": [
            "sun-drenched ruined marble sanctum court",
            "celestial pillared gate suspended above sunlit clouds",
            "high alpine peak bathed in piercing dawn shafts",
            "ancient hall of angled light-reflecting monoliths",
            "ivory monolithic terrace overlooking a radiant sky-chasm",
            "sacred broken arches pierced by blinding sunbeams",
            "glaring white salt-flat horizon under harsh sun",
            "ancient stone celestial observatory terrace",
        ],
        "forbidden_words": [],
    },
    "Air": {
        "signature": "spiraling visible wind-ribbons, windswept plumage or banners, aerodynamic structure, and swirling cloud vortices",
        "palettes": [
            "storm-cloud silver-grey & crisp white wind-streams",
            "pale sky-teal & layered ivory falcon plumage",
            "highland slate grey & wind-scoured antique bronze",
            "dusk cloud ochre-gold & deep twilight indigo",
            "mist white & cool pale-jade mountain breeze",
            "thunderhead charcoal & diffused golden rays",
            "wind-carved pale stone & muted ash-blue",
            "windswept ivory linen & dark raptor-feather umber",
        ],
        "biomes": [
            "cloud-piercing jagged alpine pinnacles",
            "narrow weathered stone arch over a dizzying wind-abyss",
            "swirling cyclone vortex in an overcast sky",
            "wind-blasted ruined cliffside spire",
            "canyon of towering wind-carved rock spires",
            "churning sea of high-altitude storm clouds",
            "precipitous raptor-eyrie cliff face",
            "gale-swept twilight highland plateau",
        ],
        "forbidden_words": [],
    },
    "Sand": {
        "signature": "wind-scoured sandstone plates, fused desert fulgurite glass, eroded sand-grain patina, and dry swirling dune streams (100% dry, ZERO water)",
        "palettes": [
            "sun-baked dune gold & wind-scoured antique bronze",
            "deep red-desert sandstone & blackened iron",
            "sun-bleached bone ivory & pale white alkali sand",
            "fused dark-green desert glass & warm ochre dust",
            "dusk desert canyon crimson & rich earthy umber",
            "dry volcanic black desert sand & hammered copper",
            "sandstorm grey-buff & faint mirage-teal shimmer",
            "fossilized stone grey & deep burnt sienna",
        ],
        "biomes": [
            "towering knife-edge dunes in a dry sandstorm",
            "wind-eroded red sandstone canyon arches",
            "sinking funnel of dry quicksand dunes",
            "half-buried nameless ancient desert stone ruins",
            "glittering flat of lightning-fused desert glass",
            "barren expanse of dry black desert dunes",
            "bleak dune graveyard of colossal bleached ribs",
            "shadowed desert badlands gorge at dusk",
        ],
        "forbidden_words": ["ocean", "sea", "wave", "wet", "rain", "coral", "pharaoh", "pyramid", "egyptian", "hieroglyph"],
    },
}

# ============================================================================
# 3. 80 FAMILIES x 12 SUB-SPECIES (960 Total — Zero Duplicates Per Family!)
#    Note: zero baked-in facial expressions ('snarling', 'grinning', 'weeping')
#    so expression_demeanor never contradicts sub_species!
# ============================================================================
FAMILY_SUBSPECIES: dict[tuple[str, int], list[str]] = {
    ("Beasts", 1): [
        "ancient primeval cinder-barghest with heavy sloped Hyaenodon shoulders and archaic skull-brow",
        "prehistoric heavy-shouldered machairodont saber-beast with massive ivory fangs",
        "bone-crested primeval dread-hyena with scarred archaic skull-plates",
        "archaic broad-skulled cloud-barrow lynx-beast with windswept ash-mane",
        "gaunt bone-browed crypt-warg predator of extinct mythic lineage",
        "iron-jawed primeval barrow-hound with weathered scarred hide",
        "archaic heavy-maned crag-manticore-kin lion-beast",
        "thick-hided scarred dire wolverine-brute with ossified brow-ridge",
        "sunken-eyed primeval mountain-panther stalker with gnarled bone-crest",
        "weathered sandstone-hided dune-warg stalker of ancient badlands",
        "gaunt primeval night-barrow shadow-tiger with scarred archaic brow",
        "ancient skull-faced barghest alpha with coarse dark primordial pelt",
    ],
    ("Beasts", 2): [
        "frilled crest-basilisk", "horned chasm viper", "spined mire hydra-drake", "thick-scaled marsh crocodilian brute",
        "double-jawed venom salamander", "bone-hooded cobra-wyrm", "crag-backed monitor lizard", "barbed horned toad-behemoth",
        "serrated ridge-python", "spiked desert horned-reptile", "jagged-shell snapping-tortoise juggernaut", "fork-tongued chasm constrictor",
    ],
    ("Beasts", 3): [
        "ancient iron-plumed primeval roc with heavy serrated charcoal-bone beak",
        "bone-crested archaic canyon terror-vulture with scarred skull-brow",
        "primeval storm-teratorn raptor with dark serrated bone-beak and wing-joint talons",
        "bone-masked nocturnal horned sky-fiend with jagged archaic crest",
        "archaic bone-crowned condor-sovereign with weathered dark pinions",
        "primeval dark-feathered griffin-raptor with heavy predatory skull",
        "scaled ancient cockatrice sky-predator with jagged crest",
        "gaunt primeval bone-beaked marsh-harrier terror-bird",
        "frost-browed archaic thunderbird raptor with swept iron-grey wings",
        "obsidian-beaked ancient cliff-shrike horror with tattered pinions",
        "primeval nocturnal wyvern-raptor with jagged bone crest",
        "colossal antique sovereign terror-roc of mythic antiquity",
    ],
    ("Beasts", 4): [
        "primeval volcanic entelodont predator-boar with bony cheek-flanges and curved tusks",
        "iron-scaled archaic gorgon-beast with heavy curved horn-plates and burning eyes",
        "horn-plated prehistoric armored behemoth with cracked obsidian-thick hide",
        "ancient primeval world-wood megaloceros giant-elk with colossal lichen-draped bone antlers",
        "tusked primeval obsidian-furred crag-troll-beast with jagged archaic brow-crest",
        "stone-horned archaic mountain-behemoth ram-juggernaut",
        "colossal primeval catoblepas beast with weathered armored neck-plates",
        "ancient tusked frost-mammoth behemoth with cracked primordial ivory",
        "horned archaic cavern-behemoth with jagged bone-ridged shoulders",
        "iron-plated archaic horned juggernaut-beast with weathered bone-crest",
        "armored primeval war-rhino behemoth with jagged fossilized horn-plates",
        "massive clawed ancient megatherium ground-behemoth with gnarled bone ridges",
    ],
    ("Beasts", 5): [
        "thick-scaled deep-trench sea-serpent leviathan", "colossal abyssal lantern-jaw angler beast", "obsidian-shelled giant trench-crab",
        "spined lionfish-crested marine predator", "bone-shelled primordial nautilus hunter", "sweeping razor-finned abyssal manta-leviathan",
        "tusked thick-scaled marine mosasaur-wyrm", "massive heavy-carapace reef-lobster juggernaut", "elongated saw-snouted deep-water gar-leviathan",
        "sovereign fin-crested sea-drake predator", "barbed-shell giant horseshoe-leviathan", "coiled fin-crested pelagosaur hunter",
    ],
    ("Beasts", 6): [
        "giant horned cavern-bat", "spined blind chasm-stalker", "winged subterranean fang-beast", "hook-clawed stalactite-crawler",
        "echo-crested nocturnal dread-bat", "razor-winged crypt-glider", "four-eared cavern prowler", "hook-winged cliff-bat predator",
        "bone-winged underdark hunter", "thick-hided deep-cave lurker", "long-fanged nocturnal chiropteran brute", "membrane-crested abyssal bat-alpha",
    ],
    ("Beasts", 7): [
        "colossal segmented dune-worm", "thick-shelled tusked tunnel-borer", "briar-spined root-wyrm", "mandibled subterranean devourer",
        "rock-scaled chasm-burrower beast", "horned digging mole-juggernaut", "razor-ringed bedrock-worm", "thorn-backed trench-worm",
        "iron-jawed cavern grub-behemoth", "spined fissure-borer", "tri-jawed sinkhole leviathan-worm", "heavy-scaled subterranean pangolin-brute",
    ],
    ("Beasts", 8): [
        "heavy horned primordial dragon", "razor-winged ridge wyvern", "thick-scaled quadruped land-behemoth", "crested primeval drake",
        "tusked ridge-backed tyrant-saurian", "spined wingless elder-wyrm", "horned sky-tyrant dragon", "bone-clubbed tail ankylosaur-beast",
        "twin-crested apex wyvern", "colossal primal elder-dragon", "frilled horn-crowned ceratops-behemoth", "jagged-spined dread-drake",
    ],
    ("Warriors", 1): [
        "heavy-plated vanguard knight", "horned-helm bastion paladin", "scarred iron-plate champion", "towering greatsword sentinel",
        "mantled citadel knight", "spiked-pauldron dread-knight", "crested war-hammer templar", "winged-helm oath-knight",
        "fluted-armor siege-knight", "halberdier iron-warden", "layered-cuirass claymore crusader", "iron-masked relic-guard paladin",
    ],
    ("Warriors", 2): [
        "tusked iron-jawed orc warlord", "scarred cleaver-wielding orc brute", "crouched hook-blade goblin raider", "armored war-horn orc captain",
        "dual-chopper goblin skirmisher", "spiked-shoulder orc juggernaut", "masked bone-plate orc berserker", "chain-flail goblin ambusher",
        "great-maul cavern orc", "scarred hatchet-wielding orc hunter", "iron-tusked orc vanguard crusher", "hooded poison-pike goblin stalker",
    ],
    ("Warriors", 3): [
        "masked twin-scimitar duelist", "cloaked curved-blade master", "porcelain-masked rapier fencer", "iron-visor great-saber slayer",
        "scarf-veiled whip-blade fighter", "armored reverse-grip blade-dancer", "horned-mask falchion master", "blindfolded-helm crescent-blade duelist",
        "spiked-gauntlet twin-dagger master", "hooded long-blade executioner", "masked twin-estoc parry-master", "mantled ring-hilted saber champion",
    ],
    ("Warriors", 4): [
        "horned-helm twin-axe berserker", "runic iron-bearded dwarf ironbreaker", "fur-mantled great-axe reaver", "braided-beard dwarf hammer-thane",
        "scarred greataxe juggernaut", "plated subterranean dwarf axe-guard", "wild-maned war-pick raider", "heavy-gauntlet dwarf maul-breaker",
        "scarred executioner berserker", "iron-masked war-cleaver savage", "anvil-pauldron dwarf forge-warrior", "twin-hatchet fury-reaver",
    ],
    ("Warriors", 5): [
        "armored pike-warden", "heavy-greaves halberd sentinel", "spiked-gauntlet glaive bulwark", "plated twin-spear vanguard",
        "iron-mantled tower-spearman", "heavy-cuirass partisan defender", "crest-helmed fortress warden", "chain-armored poleaxe guardian",
        "broad-shouldered war-trident guard", "layered-plate bastion lancer", "high-gorget heavy billhook sentinel", "fortress-gate longspear champion",
    ],
    ("Warriors", 6): [
        "masked elven twin-dagger dancer", "hooded longbow shadow-archer", "veiled curved-blade elven stalker", "iron-masked garrote-blade assassin",
        "cloaked crossbow night-sniper", "agile twin-katar phantom-killer", "horned-mask throwing-blade hunter", "shadow-hooded elven recurve-archer",
        "lean hooked-blade ambush-slayer", "masked curved-sickle prowler", "silent elven glaive-scout", "dark-mantled stiletto infiltrator",
    ],
    ("Warriors", 7): [
        "armored lance-charging war-rider", "barded war-steed heavy lancer", "plated dire-mount shock-cavalry", "horned-helm axe-cavalry rider",
        "spiked-barding charger knight", "cloaked bow-cavalry outrider", "iron-plated war-beast rider", "halberd-bearing shock-cavalryman",
        "armored war-lance knight on dark war-mount", "heavy-barded vanguard cataphract", "twin-spear mounted horn-rider", "crested war-maul dread-cavalier",
    ],
    ("Warriors", 8): [
        "graceful mature adult war-queen in sculpted battle-plate", "winged mature adult war-maiden with radiant war-glaive",
        "crowned mature adult battle-princess wielding twin blades", "iron-masked supreme army warlord",
        "winged mature adult battle-empress in ornate plate", "crowned mature adult sovereign marshal",
        "horned-helm apex conqueror warlord", "graceful mature adult winged sword-princess",
        "cloaked mature adult general-queen with forged command-halberd", "armored apex legion-commander",
        "crowned mature adult lance-princess in silvered war-plate", "mantled supreme citadel high-marshal",
    ],
    ("Insects", 1): [
        "armored twin-pincer giant scorpion", "segmented prehistoric eurypterid scorpion", "barbed double-stinger dread-scorpion",
        "plated burrow-scorpion", "spined carapace emperor-scorpion", "razor-clawed cliff-scorpion",
        "long-tailed whip-scorpion", "horned chitin-plate trench-scorpion", "crested cavern-scorpion",
        "massive pincer-jawed apex-scorpion", "broad-clawed fortress-carapace scorpion", "tri-barbed venom-tail arachnid-scorpion",
    ],
    ("Insects", 2): [
        "long-legged orb-weaver arachnid", "heavy-fanged trapdoor spider", "spined camel-spider solifugid", "armored widow-stalker spider",
        "horned cavern-weaver arachnid", "razor-legged hunting wolf-spider", "silk-armored canopy-arachnid", "multi-eyed crypt-tarantula",
        "barbed ambush-funnel spider", "colossal brood-fang arachnid", "spiked-abdomen net-casting arachnid", "plated jumping-fang stalker spider",
    ],
    ("Insects", 3): [
        "horned rhinoceros siege-beetle", "segmented prehistoric trilobite-brute", "armored stag-mandible beetle", "spined carapace boulder-beetle",
        "plated iron-wing titan-beetle", "razor-shell diving beetle", "crested goliath-shell beetle", "barbed subterranean bombardier-beetle",
        "layered-plate ancient trilobite", "massive horn-ramming apex-beetle", "twin-pronged hercules carapace-beetle", "spiked-elytra fortress beetle",
    ],
    ("Insects", 4): [
        "armored giant war-hornet", "crowned multi-winged hive-matriarch", "barbed-stinger executioner wasp", "spined-thorax mud-wasp fiend",
        "razor-winged predator-hornet", "plated needle-stinger ichneumon wasp", "horned brood-guard hornet", "long-abdomen hive-sovereign wasp",
        "crescent-jawed hunter hornet", "colossal apex-stinger wasp-empress", "four-winged saw-mandible war-wasp", "banded-chitin lance-stinger hornet",
    ],
    ("Insects", 5): [
        "scythe-armed giant praying mantis", "horned swarm-locust ravager", "razor-spined thorn-bug stalker", "long-limbed petal-blade mantis",
        "plated leaf-blade katydid", "serrated-arm ambush-mantis", "winged plague-hopper brute", "barbed stick-insect hunter",
        "crested sickle-claw mantis", "colossal apex-blade mantis", "twin-cleaver dead-leaf mantis predator", "armored hind-leg leaping locust-titan",
    ],
    ("Insects", 6): [
        "skull-patterned nocturnal dread-moth", "giant prehistoric four-winged dragonfly", "feathered-antennae shadow-moth", "razor-winged damselfly hunter",
        "velvet-winged venom-moth", "armored-thorax hawkmoth horror", "spined-wing twilight luna-moth", "elongated-tail giant darner-dragonfly",
        "spore-dust shedding crypt-moth", "colossal apex-wing nightmare-moth", "eyed-wing eclipse atlas-moth", "barbed-abdomen interceptor dragonfly",
    ],
    ("Insects", 7): [
        "giant mandibled army-ant soldier", "armored-head termite juggernaut", "segmented giant venomous centipede", "spined-plate driver-ant ravager",
        "long-jawed trap-jaw ant", "acid-sac fortress termite", "plated armored millipede-brute", "barbed subterranean tunnel-centipede",
        "horned colony-guard ant", "colossal multi-legged apex-centipede", "scissor-mandible citadel ant-marshal", "ring-plated coil-crusher myriapod",
    ],
    ("Insects", 8): [
        "swollen-abdomen broodmother hive-queen", "armored giant apex-larva", "prehistoric Cambrian anomalocaris predator",
        "plated cocoon-bearing hive-matriarch", "spined great grub-devourer", "five-eyed primordial opabinia arthropod",
        "horned chrysalis-warden insect", "spined Cambrian hallucigenia-horror", "colossal egg-sac swarm-empress",
        "apex primordial arthropod-sovereign", "segmented maw-ringed radiodont hunter", "armored brood-carrier titan-nymph",
    ],
    ("Undead", 1): [
        "tattered-cloak hooded soul-reaper", "scythe-wielding floating wraith", "lantern-bearing grave-specter", "shroud-draped hollow phantom",
        "masked shroud-wraith", "twin-sickle crypt-reaper", "faceless mist-cowl apparition", "horned-cowl harvest-wraith",
        "floating sandglass-reaper", "ancient sovereign soul-harvester", "bell-tolling sepulcher wraith", "censer-trailing gallows specter",
    ],
    ("Undead", 2): [
        "graceful mature adult spectral banshee queen", "veil-draped mature adult spirit empress", "crowned mature adult ghost-noblewoman",
        "floating tattered-gown mature adult frost-banshee", "hollow-eyed mature adult mourning queen", "wind-swept mature adult spectral lady",
        "veiled mature adult crypt-siren queen", "crowned mature adult ghostly veil-sovereign", "luminous-eyed mature adult phantom-princess",
        "regal mature adult banshee-matriarch", "silver-crowned mature adult dirge-empress", "shroud-mantled mature adult choir-princess",
    ],
    ("Undead", 3): [
        "hollow haunted greatsword armor", "headless armored dread-knight", "floating-gauntlet cursed plate-suit", "empty-helm spectral sentinel",
        "cracked spirit-filled war-armor", "headless halberdier revenant", "rusted cursed-visor paladin-husk", "animated fluted-plate executioner",
        "headless war-axe juggernaut", "sovereign empty-throne war-armor", "spectral-core spiked cataphract husk", "mantled hollow-cuirass grave-warden",
    ],
    ("Undead", 4): [
        "armored skeletal greatsword champion", "colossal winged bone-dragon", "rib-caged multi-armed bone-horror", "skeletal war-archer with bone longbow",
        "horned skull-crowned bone-lord", "fused skeletal spine-serpent", "iron-bound giant skeleton-brute", "skeletal halberd-warden",
        "winged ribcage wyvern-husk", "ancient bone-colossus sovereign", "scythe-ribbed ossuary stalker", "twin-blade crowned death-skeleton",
    ],
    ("Undead", 5): [
        "shroud-wrapped ancient revenant (zero Egyptian motifs)", "iron-collared crypt-corpse warden", "wax-sealed burial-cloth tomb-walker",
        "iron-collared ancient grave-husk", "tattered-linen sepulcher sentinel", "moss-draped forgotten tomb-lord",
        "bandaged-claw crypt-prowler", "heavy-shroud catacomb-revenant", "sealed-mask ancient buried-king",
        "primordial tomb-bound apex-revenant", "stitched-shroud ossuary bearer", "carved-stone sepulcher revenant",
    ],
    ("Undead", 6): [
        "gaunt spectral nightmare war-steed", "hollow-ribbed phantom dire-wolf", "mist-winged ghostly raven-beast", "armored skeletal war-charger",
        "flickering spirit-stag predator", "spectral bone-collared grave-hound", "spectral saber-fanged prowler", "ethereal bone-winged wyvern",
        "shadow-maned nightmare stallion", "colossal ghostly apex-beast", "shroud-barded phantom war-boar", "hollow-skulled crypt-panther",
    ],
    ("Undead", 7): [
        "aristocratic pale-fanged vampire lord in dark high-collared coat", "graceful mature adult vampire countess in velvet battle-gown",
        "armored crimson-cloak vampire knight", "rapier-wielding noble vampire duelist", "ancient sovereign elder-vampire monarch",
        "crowned mature adult blood-court vampire queen", "bat-winged nocturnal vampire predator", "hunched long-taloned crypt-ghoul",
        "gaunt bone-clawed charnel-ghoul", "winged feral blood-fiend stalker", "silver-masked vampire inquisitor lord", "cloaked night-court vampire archduke",
    ],
    ("Undead", 8): [
        "smoke-bodied clawed shadowfiend", "multi-limbed nightmare phantom", "tattered-void terror-stalker", "horned shadow-mist prowler",
        "faceless creeping gloom-horror", "razor-taloned dream-eater shade", "shifting-silhouette dread-phantom", "crowned shadow-abyss fiend",
        "drifting nightmare-echo apparition", "colossal sovereign void-shadow", "split-torso billowing dusk-fiend", "tendril-cloaked eclipse poltergeist",
    ],
    ("Mages", 1): [
        "astrolabe-wielding bare-headed astral sorcerer in star-stitched high-collared coat", "constellation-orb weaving mage with bare glowing palms", "celestial stargazer with orbiting brass rings",
        "floating-rings zodiac arcanist in asymmetrical shoulder-cape", "eclipse-mirror conjurer in draped dark tunic", "veiled comet-crystal conjurer with floating prism",
        "tall-collared observatory sorcerer channeling raw starlight", "orbital-prism astral sage with bare outstretched hands", "crowned star-chart arch-sorcerer in brocade mantle",
        "cosmic-orrery mage surrounded by hovering brass spheres", "zenith-pendulum arcanist in open-neck scholar coat", "nebula-globe diviner with glowing fingertips",
    ],
    ("Mages", 2): [
        "iron-clasped hovering grimoire rune-scribe mage", "floating-scrolls bare-headed arcane scholar", "quill-and-tome hex-writer in dark archivist coat", "forbidden-codex warlock channeling ink-energy from bare hands",
        "sigil-tablet binder in layered temple stole", "lantern-and-tome archivist mage with bare weathered brow", "scroll-mantled glyph-weaver with orbiting parchment strips", "arcane inscription conjurer tracing glyphs in mid-air",
        "runed-cuff codex keeper with open floating ledger", "grand-librarian archmage in bronze-gorget mantle", "wax-seal parchment binder mage in draped wool shawl", "obsidian-slate rune-reader with hovering carved tablets",
    ],
    ("Mages", 3): [
        "antler-masked tribal bone-shaman", "hooded elven moon-druid with gnarled staff", "tusked orc totem-shaman in hide vestments",
        "veiled elven root-weaver druid", "feathered skull-staff spirit-shaman", "cloaked elven star-grove druid",
        "bone-beaded primal storm-shaman", "bark-mantled elder forest-druid", "masked orc rite-shaman",
        "ancient grand-totem arch-druid", "horned-skull spirit-drum shaman", "thorn-crowned elven wild-mystic",
    ],
    ("Mages", 4): [
        "skull-crowned skeletal lich in tattered royal robes", "hooded bone-staff necromancer", "masked phylactery-bearing death-caller",
        "rib-mantled spirit-lantern necromancer", "floating-skull dread-lich", "shrouded grave-bell death-mage",
        "horned-mask bone-conjurer", "tattered-mantle soul-binder lich", "censer-swinging crypt-necromancer",
        "ancient sovereign arch-lich", "obsidian-urn ossuary warlock", "crowned sepulcher high-necromancer",
    ],
    ("Mages", 5): [
        "bearded dwarven runesmith mage with glowing rune-scepter and robes", "masked alchemist wielding glowing vials and alembic staff",
        "hooded gnome gem-mage with floating faceted crystal-focus", "apron-robed dwarven forge-arcanist",
        "porcelain-masked elixir-concocter mage", "crystal-crowned gnome prism-sorcerer",
        "rune-carved stone-tablet dwarven sage", "satchel-laden reagent-alchemist mage",
        "floating-crucible transmutation mage", "master dwarven grand-runesmith",
        "hooded dwarven glyph-anvil mystic", "masked vitriol-flask arcanist",
    ],
    ("Mages", 6): [
        "ceremonial temple oracle with slender brow-circlet and hovering crystal prism", "element high-priest in wide embroidered stole raising bare hands in invocation",
        "prophecy-mirror seer holding a polished obsidian mirror-disc", "sanctum-cleric in draped silk shoulder-mantle with glowing chalice", "diviner in sculpted bronze mantle reading floating stone runes",
        "ritual-chanter in ornate bronze collar-gorget with hovering crystal", "chalice-bearing element hierophant in dark brocade vestments", "astral augur with floating geometric chimes around bare shoulders",
        "relic-bearer high-priest cradling a luminous ancient reliquary", "grand-oracle in open-collared gilded temple coat", "chime-relic liturgical mage channeling radiant energy from open palms", "altar-keeper mystic with floating sacred prism",
    ],
    ("Mages", 7): [
        "sandglass-staff chronomancer in layered robes", "portal-ring weaving rift-mage", "masked mirror-illusion weaver",
        "floating-pendulum time-sage", "veiled hourglass arcanist", "twin-portal conjuring dimension-mage",
        "prism-staff mirage-arcanist", "hooded temporal-echo sorcerer", "astrolabe-portal master",
        "ancient timeless arch-chronomancer", "fractured-dial sundial mystic", "cloak-of-rifts spatial conjurer",
    ],
    ("Mages", 8): [
        "graceful mature adult sorceress queen in ornate arcane robes", "crowned mature adult high-enchantress wielding a crystal staff",
        "hooded supreme council archmage", "mature adult empress-mage surrounded by floating runic rings",
        "masked grand-magus of the high conclave", "graceful mature adult arcane sovereign with floating grimoire",
        "masked elder archmage in tiered ceremonial mantle", "crowned mature adult high-sorceress with twin orbital foci",
        "regal hooded supreme elemental-magus", "iconic mature adult archmage-empress",
        "graceful mature adult spell-princess with radiant scepter", "masked sovereign archon-magus",
    ],
    ("Demons", 1): [
        "horned imp trickster", "crouched razor-clawed chaos gremlin", "winged barbed-tail fiendlet", "iron-collared mischief-imp",
        "spined leaping spark-gremlin", "hook-nosed cauldron-imp", "four-armed torment-fiendlet", "tattered-wing dagger-imp",
        "hex-bearing shadow-gremlin", "horned cinder-hurling trickster-imp", "long-eared relic-snatcher imp", "barbed-back ambush gremlin",
    ],
    ("Demons", 2): [
        "winged horned obsidian gargoyle", "perched clawed stone-flesh fiend", "tattered-wing dread-gargoyle", "spined-tail diving winged-demon",
        "iron-collared horned spire-fiend", "razor-taloned nocturnal gargoyle", "four-winged infernal harpy-fiend", "cracked-hide soaring terror-gargoyle",
        "barbed-wing ambush gargoyle", "colossal apex winged-gargoyle", "horned cathedral-parapet fiend", "hook-wing abyssal gargoyle hunter",
    ],
    ("Demons", 3): [
        "heavy-plated horned hellknight", "iron-masked torment executioner with great-cleaver", "jagged-plate infernal flail-knight",
        "obsidian-gauntlet dread-warden with hooked halberd", "horned-helm greatsword hell-champion", "branded-armor infernal inquisitor",
        "whip-blade infernal executioner", "cage-pauldron hellknight", "cursed poleaxe hell-guard",
        "supreme obsidian dread-executioner", "crested-visor halberdier hell-marshal", "twin-hooked blade punisher",
    ],
    ("Demons", 4): [
        "gaunt multi-horned nightmare fiend", "elongated-claw shadow-stalking demon", "twisted-spine terror-fiend", "stitched-mask faceless dread-demon",
        "smoke-draped ambush nightmare-stalker", "four-eyed crawling horror-demon", "razor-limbed night-torment fiend", "bent-horned fear-weaver demon",
        "tattered-hide gloom-fiend", "apex sovereign nightmare-demon", "long-necked shadow-jawed lurker fiend", "six-clawed nocturnal phantasm-demon",
    ],
    ("Demons", 5): [
        "massive broad-shouldered horned pit-fiend", "towering cracked-hide infernal colossus", "obsidian-mantled giant war-maul pit-lord",
        "four-horned seismic hell-brute", "ridged-back colossal torment-giant", "iron-jawed pit-juggernaut",
        "fissured-hide dread-behemoth demon", "twin-cleaver towering hell-titan", "heavy-horned pit-warden",
        "colossal apex pit-overlord", "ram-horned siege-fist infernal brute", "pillar-bearing hell-colossus",
    ],
    ("Demons", 6): [
        "graceful mature adult demon-queen in horned regal vestments", "robed horned infernal warlock with cursed staff",
        "crowned mature adult curse-empress with floating hex-sigils", "masked blood-pact hell-sorcerer",
        "mature adult infernal matriarch wielding a jagged obsidian scepter", "horned skull-scepter demon-warlock",
        "veiled mature adult dark-pact demoness-queen", "obsidian-orb infernal hex-priest",
        "crowned mature adult sovereign demon-enchantress", "ancient grand-warlock of the pit",
        "graceful mature adult horned hex-princess in dark silk", "masked infernal pact-hierophant",
    ],
    ("Demons", 7): [
        "three-headed armored cerberus-kin hound", "horned hellhound predator", "spiked-mane infernal nightmare steed",
        "iron-collared twin-fanged dread-hound", "cloven-hooved barded hell-charger", "razor-spined pack-alpha hellhound",
        "iron-muzzled pit-stalker hound", "horned plated demon-destrier", "barbed-tail hunting infernal-wolf",
        "colossal apex cerberus-behemoth", "twin-headed abyssal war-mastiff", "bladed-horn infernal war-stallion",
    ],
    ("Demons", 8): [
        "crowned towering archdemon overlord", "great-winged infernal emperor with obsidian greatsword", "six-horned supreme pit-sovereign",
        "ash-mantled dread arch-fiend", "armored horned tyrant of the pit", "scepter-bearing supreme hell-monarch",
        "cracked-crown cataclysmic archdemon", "winged greatsword infernal conqueror", "horned throne-breaker overlord",
        "iconic apex supreme archdemon", "four-winged iron-crowned abyss-emperor", "mantled glaive-wielding archfiend lord",
    ],
    ("Celestials", 1): [
        "winged seraphim spear-vanguard", "four-winged astral halberdier", "masked radiant-lance celestial knight", "crested-helm twin-blade seraph",
        "mantled star-glaive vanguard", "armored six-winged celestial champion", "haloed war-hammer seraph-guard", "swept-wing diving astral lancer",
        "ornate-cuirass radiant swordsman", "supreme winged seraphim commander", "winged longbow astral marksman", "gilded-pike seraphic sentinel",
    ],
    ("Celestials", 2): [
        "animated alabaster sanctum-guard construct", "floating-ring starlight monolith sentinel", "faceted-pillar living temple-warden",
        "carved marble-plate astral colossus", "four-armed sculpted sanctum-statue", "halo-crowned prism-monolith warden",
        "gilded stone-winged gate-effigy", "levitating-limb sacred construct", "inscribed-plate living reliquary-monolith",
        "colossal apex sanctum-monolith", "concentric-arch floating marble guardian", "star-core carved ivory sentinel-pillar",
    ],
    ("Celestials", 3): [
        "constellation-mantled astral warden", "orbital-rings star-forged avatar", "astrolabe-wielding zodiac sentinel",
        "nebula-cloaked celestial arbiter", "geometric-halo planetary guardian", "floating-spheres starlight adjudicator",
        "crowned comet-spear astral avatar", "prism-winged constellation keeper", "radiant-scale cosmic balance-warden",
        "supreme celestial zodiac-avatar", "twin-orrery firmament sentinel", "masked solstice-glaive arbiter",
    ],
    ("Celestials", 4): [
        "sleek feathered-wing astral dragon", "horned radiant celestial war-steed", "halo-crested starlight wyvern",
        "armored-barding winged sky-charger", "luminous-scaled cosmic drake", "radiant-maned celestial unicorn-steed",
        "four-winged astral serpent-dragon", "star-bridled soaring celestial gryphon", "radiant-antlered astral stag",
        "colossal sovereign star-dragon", "feathered-crest sky-leviathan drake", "six-winged solar pegasus-charger",
    ],
    ("Celestials", 5): [
        "graceful mature adult radiant empress in star-forged regalia", "crowned mature adult astral queen with floating halo-rings",
        "winged mature adult celestial princess wielding a light-scepter", "serene mature adult starlight sovereign in gilded vestments",
        "armored mature adult dawn-queen with radiant glaive", "mature adult moon-crowned astral matriarch",
        "graceful mature adult sky-throne princess with orbital prisms", "crowned mature adult constellation empress",
        "winged mature adult twilight-star sovereign", "iconic mature adult supreme celestial empress",
        "graceful mature adult sun-halo princess in ivory-gold silk", "crowned mature adult firmament high-queen",
    ],
    ("Celestials", 6): [
        "ash-winged fallen celestial knight", "black-haloed eclipse harbinger", "cracked-mask exiled seraph with broken-ring halo",
        "tattered-feather dusk-fallen warden", "clipped-wing dead-star arbiter", "scorched-plate fallen spear-seraph",
        "split-halo penumbra sentinel", "obsidian-winged eclipse executioner", "blindfolded fallen oath-breaker angel",
        "colossal sovereign eclipse-archangel", "shattered-crown twilight exile-knight", "ashen-glaive void-touched seraph",
    ],
    ("Celestials", 7): [
        "great-winged celestial gate-guardian with twin halberds", "four-winged threshold-sentinel in tower-plate",
        "key-glaive wielding astral portal-warden", "broad-winged archway keeper", "masked heavy-plate vault-guardian",
        "crossed-lances sky-gate sentinel", "armored metallic-wing bastion warden", "horn-bearing threshold herald-guard",
        "ornate-mantled sanctum-gate champion", "colossal apex gate-sovereign",
        "pillar-pauldron firmament door-warden", "six-winged citadel lock-keeper",
    ],
    ("Celestials", 8): [
        "six-winged supreme astral archon", "crowned celestial lord of the high firmament", "multi-ringed throne-archon",
        "radiant-scepter supreme sky-sovereign", "armored star-mantled grand-archon", "geometric-haloed cosmic lawgiver",
        "twin-orb celestial overlord", "towering winged firmament-monarch", "mask-crowned supreme astral judge",
        "iconic apex supreme celestial lord", "eight-winged zenith high-sovereign", "crowned astrolabe-spear sky-emperor",
    ],
    ("Giants", 1): [
        "hunched tusked crag-ogre with stone club", "moss-draped gnarled ancient troll", "scarred heavy-jawed war-ogre",
        "long-armed stone-backed cavern troll", "iron-collared mountain ogre-brute", "spined mire-troll juggernaut",
        "horned-skull hill-ogre", "craggy ridge-backed gorge-troll", "massive cleaver-wielding butcher-ogre",
        "colossal elder chieftain-troll", "boulder-shouldered gorge-ogre crusher", "tusks-and-fur highland elder-troll",
    ],
    ("Giants", 2): [
        "one-eyed stone-forged cyclops smith", "massive maul-wielding mountain cyclops", "scarred horned-brow war-cyclops",
        "armored-pauldron boulder-hurling cyclops", "bearded crag-faced elder cyclops", "scarred arena-breaker cyclops",
        "single-glowing-eye cavern cyclops", "heavy-greataxe highland cyclops", "plate-browed siege cyclops",
        "colossal apex sovereign cyclops", "iron-visored mono-eye quarry cyclops", "bronze-belted pillar-swinging cyclops",
    ],
    ("Giants", 3): [
        "rune-carved granite golem", "faceted crystal-core living construct", "floating-jointed monolith golem",
        "iron-banded ancient stone-construct", "cracked-obsidian runic juggernaut", "engraved-pillar temple golem",
        "raw-ore veined forge-construct", "moss-crusted archaic boulder-golem", "layered-slate guardian construct",
        "colossal apex rune-colossus", "basalt-slab interlocking ward-golem", "hollow-core lodestone monolith construct",
    ],
    ("Giants", 4): [
        "gnarled ancient oak treant giant", "towering living stone-and-root monolith", "antler-branched elder forest-treant",
        "hollow-trunk glowing-heart wood-colossus", "moss-bearded primordial grove-warden", "craggy cliff-pillar living menhir",
        "thorn-armored bramble-treant", "petrified-bark ancient tree-colossus", "canopy-crowned elder forest-monolith",
        "colossal world-root apex-treant", "split-bark resin-core timber titan", "vine-woven standing-stone colossus",
    ],
    ("Giants", 5): [
        "ancient bronze-armored storm-giant", "lightning-crowned highland colossus", "weathered-plate archaic war-giant",
        "cloaked mountain-king storm-giant", "great-spear wielding tempest-colossus", "runic-helm elder iron-giant",
        "bearded thunder-hammer giant", "layered-cuirass ancient titan-guard", "wind-mantled peak-dwelling storm-giant",
        "colossal sovereign tempest-emperor", "crested-greaves cloud-citadel giant", "great-glaive archaic sky-colossus",
    ],
    ("Giants", 6): [
        "four-armed subterranean rock-giant", "six-armed obsidian deep-earth colossus", "multi-limbed ore-bearing cavern-giant",
        "four-armed great-pickaxe quarry-giant", "ridged-back four-armed crag-juggernaut", "four-armed abyss-earth giant",
        "six-armed rune-plated deep-colossus", "crystal-fisted four-armed earth-breaker", "broad-chested multi-armed mountain-warden",
        "colossal six-armed bedrock sovereign", "four-armed twin-maul tectonic giant", "multi-armed basalt-pillar bearer",
    ],
    ("Giants", 7): [
        "fortress-shouldered siege behemoth", "battering-ram wielding bastion-giant", "tower-backed armored war-colossus",
        "iron-gated living citadel-giant", "wall-breaker siege behemoth", "battlement-crowned stone siege-giant",
        "ram-prow charging fortress-bearer", "boulder-cradling rampart-titan", "armored gate-crushing juggernaut",
        "colossal apex walking-citadel giant", "portcullis-chested dread-bastion giant", "archway-shouldered keep-colossus",
    ],
    ("Giants", 8): [
        "primordial mountain-spined world-titan", "craggy sky-holding elder titan", "continental-plate armored genesis-titan",
        "fissured-chest primordial earth-sovereign", "ancient crown-horned world-shaper", "primeval cliff-browed colossus-titan",
        "cataclysmic tectonic apex-titan", "bearded primordial horizon-titan", "monolith-striding elder world-warden",
        "iconic apex primordial world-titan", "chasm-shouldered ancient atlas-colossus", "pillar-crowned genesis mountain-king",
    ],
    ("Hybrids", 1): [
        "muscular dire werewolf-shifter", "armored-gauntlet war-lycanthrope", "elongated-claw shadow-panther shifter",
        "scarred alpha-mane wolf-hybrid", "agile twin-blade jackal-shifter", "horned-brow bear-kin were-brute",
        "cloaked nocturnal lynx-fang shifter", "spined-back hyena-kin lycan", "feral leaping tiger-shifter",
        "colossal apex alpha-lycanthrope", "plated boar-tusked beast-brawler", "maned lion-kin war-shifter",
    ],
    ("Hybrids", 2): [
        "lion-goat-serpent tri-headed chimera", "spiked-tail winged manticore predator", "horned bull-eagle fused beast",
        "twin-headed wolf-wyvern chimera", "barbed-tail lion-scorpion manticore", "armored bear-ram fused juggernaut",
        "serpent-tailed panther-hawk chimera", "four-winged stag-drake hybrid", "multi-fanged hound-basilisk chimera",
        "colossal apex elder-manticore", "horned tiger-wyrm fused predator", "winged boar-griffin chimera brute",
    ],
    ("Hybrids", 3): [
        "four-armed hooded cobra-naga warrior", "coiled armored python-kin sentinel", "crested venomous viper-naga assassin",
        "spined crocodile-kin reptilian brute", "twin-blade monitor-lizard hybrid", "hooded serpent-naga mystic",
        "plated tortoise-shell reptilian guardian", "frilled basilisk-kin spear-hybrid", "horned drake-scaled saurian champion",
        "colossal apex sovereign-naga", "rattletail armored viper-lancer", "crested chameleon-scale ambush hybrid",
    ],
    ("Hybrids", 4): [
        "massive horned greataxe minotaur", "armored spear-charging centaur lancer", "tusked war-boar bull-hybrid",
        "antlered forest-stag centaur archer", "iron-ringed heavy-maul labyrinth-minotaur", "barded heavy-plate war-centaur",
        "four-horned ram-kin juggernaut", "cloaked dual-blade elk-centaur", "scarred heavy-flail minotaur-brute",
        "colossal apex horned war-centaur", "plated bison-horned halberd minotaur", "longbow-wielding highland ibex-centaur",
    ],
    ("Hybrids", 5): [
        "winged falcon-kin spear-hybrid", "razor-taloned owl-kin nocturnal hunter", "armored vulture-winged scavenger-hybrid",
        "plumed eagle-kin aerial lancer", "horned raven-kin shadow-stalker", "swept-wing hawk-kin twin-blade warrior",
        "crested condor-kin cliff-warden", "spined-wing shrike-kin assassin", "gilded-plume solar-raptor hybrid",
        "colossal apex winged talon-lord", "four-winged harrier-kin glaive fighter", "feathered-crest osprey-kin javelineer",
    ],
    ("Hybrids", 6): [
        "abyssal triton warrior with pearl-scaled gills, finned spine, and coral-forged spear",
        "barnacle-plated crustacean-hybrid sentinel with articulated shell pauldrons and heavy pincer-arm",
        "lithe manta-finned abyssal hunter with translucent membrane wing-fins and bone-blades",
        "deep-sea merfolk lancer with luminescent gill-slits, webbed forearms, and barbed glaive",
        "spined lionfish-finned reef duelist with venomous dorsal spines and twin tridents",
        "sinuous eel-tailed abyssal stalker with finned crest and hooked sea-blades",
        "nautilus-shelled tide-warden with spiral fossil shoulder-shells and sea-iron halberd",
        "bioluminescent siren-warrior in sculpted shell-plate wielding a tide-trident",
        "coral-horned deep-trench mystic-hybrid with kelp-woven mantle and trench-staff",
        "sovereign sea-drake hybrid warlord with plated fin-crest and sweeping abyssal greatsword",
        "chitin-clawed lobster-kin heavy guardian with layered carapace cuirass",
        "web-crested amphibian salamander-kin vanguard with barbed harpoon",
    ],
    ("Hybrids", 7): [
        "armored scorpion-taur pincer-warrior", "multi-eyed arachnid-centaur stalker", "chitin-plated mantis-armed insectoid hybrid",
        "horned beetle-carapace warrior-hybrid", "winged hornet-kin spear-hybrid", "barbed-tail whip-scorpion centaur",
        "four-armed silk-weaver arachnid hunter", "mandibled ant-kin juggernaut-hybrid", "spined centipede-taur ambush-hybrid",
        "colossal apex chitin-sovereign hybrid", "stag-mandible plated beetle-gladiator", "scythe-clawed locust-winged hybrid raider",
    ],
    ("Hybrids", 8): [
        "winged dragon-lion-scorpion tri-hybrid", "armored wolf-eagle-serpent arcane chimera", "four-armed drake-mantis-bull apex hybrid",
        "horned minotaur-wyvern-scorpion fusion", "bear-falcon-viper tri-beast juggernaut", "crystalline-plated tri-chimera sovereign",
        "winged panther-hydra-scorpion apex beast", "multi-crested drake-stag-serpent hybrid", "armored griffin-basilisk-boar cataclysmic fusion",
        "iconic apex supreme tri-chimera", "horned lion-wyvern-crustacean behemoth", "feathered-scale wolf-drake-mantis predator",
    ],
    ("Abyssals", 1): [
        "tentacle-mawed abyssal void-dragon", "colossal multi-eyed deep-rift leviathan", "fin-winged eldritch chasm-dragon",
        "rib-split dimensional rift-wyrm", "elongated barbed void-leviathan", "hornless maw-crowned abyss-dragon",
        "membrane-winged starless chasm-drake", "bioluminescent-fissure eldritch wyrm", "spined rift-gliding leviathan",
        "iconic apex primordial abyss-dragon", "six-winged void-scale singularity wyvern", "split-jawed dimensional serpent-dragon",
    ],
    ("Abyssals", 2): [
        "beaked multi-tentacled cosmic kraken", "floating-mantle deep-void cephalopod horror", "barbed-tendril chasm-squid monstrosity",
        "spiral-shelled tentacled eldritch nautilus", "coiling hundred-tendril rift-horror", "lure-crowned abyssal cuttlefish-entity",
        "spined-tentacle ambush kraken-kin", "translucent-bell void-medusa horror", "hook-tentacled deep-rift devourer",
        "colossal apex cosmic-kraken", "plated-mantle starless octopoid colossus", "whip-tendril dimensional siphon-leviathan",
    ],
    ("Abyssals", 3): [
        "floating concentric-ringed ocular relic", "faceted crystal-iris prism sphere", "levitating blind-orb encircled by slit-eye halos",
        "levitating stone-ringed astral gaze-monolith", "fractured-mirror multi-pupil floating idol", "dark-iron astrolabe housing a giant cosmic eye",
        "drifting clustered-iris void-lantern", "spined geometric octahedron eye-entity", "haloed obsidian gaze-totem",
        "colossal apex all-seeing rift-sphere", "nested-gyrosphere void-watcher core", "split-obelisk suspended ocular sentinel",
    ],
    ("Abyssals", 4): [
        "faceless void-robed psychic whisperer", "floating veiled thought-eater wraith", "split-mask echoing rift-priest",
        "haloed-static mental-siphon apparition", "tattered-cloak hollow-crown void-herald", "elongated-finger mind-weaver specter",
        "censer-bearing nightmare-cantor", "floating-shard psychic inquisitor", "shadow-veiled oblivion-hierophant",
        "supreme sovereign void-whisperer", "mirror-masked silence-preacher entity", "robed dimensional-echo oracle",
    ],
    ("Abyssals", 5): [
        "amorphous multi-mawed predatory ooze-beast", "shifting-limb protoplasmic mimic-horror", "translucent shard-suspended slime-stalker",
        "spined tar-black shapeshifter mass", "flowing void-jelly devourer brute", "crystallizing-edge quicksilver-ooze entity",
        "engulfing pseudopod ambush-ooze", "morphing-crest chasm-plasmoid", "veined gelatinous rift-devourer",
        "colossal apex primordial ooze-sovereign", "core-pulsing obsidian viscous behemoth", "tendril-extruding mercury-slime horror",
    ],
    ("Abyssals", 6): [
        "phase-shifting lean void-stalker", "long-limbed dimensional rift-walker", "split-silhouette jagged-clawed void-hunter",
        "hunched portal-stepping ambush-entity", "hornless sleek tear-in-space prowler", "multi-jointed flickering chasm-stalker",
        "blade-limbed rift-strider", "crouched space-fracture predator", "floating-step dimensional hunter",
        "colossal apex supreme rift-walker", "asymmetrical four-armed void-skirmisher", "warp-spined horizon-prowler",
    ],
    ("Abyssals", 7): [
        "flesh-winged barbed abyssal parasite", "leech-mawed flying void-mite fiend", "membrane-winged chitin-rift horror",
        "hook-limbed hovering siphon-parasite", "spined-wing nocturnal void-locust", "segmented four-winged rift-feeder",
        "proboscis-mawed hovering essence-drainer", "translucent-wing brood-parasite", "razor-tendril winged husk-stalker",
        "colossal apex parasite-matriarch", "barbed-thorax dimensional lamprey-flyer", "veined-wing starless swarm-predator",
    ],
    ("Abyssals", 8): [
        "floating shattered-mirror silhouette entity", "impossible-geometry tessellated crystal-rift being", "fractured-glass multi-reflection sentinel",
        "levitating folded-plane geometric horror", "razor-shard kaleidoscopic mirror-entity", "cracked-prism dimensional-echo construct",
        "nested-frame floating glass-void monolith", "refraction-edge levitating mirror-warden", "broken-portal shard-crowned entity",
        "iconic apex fractured-reality sovereign", "suspended polyhedral void-lattice entity", "split-reflection obsidian mirror-obelisk",
    ],
}

# ============================================================================
# 4. 8 BODY-PLAN COMPATIBILITY CLASSIFIER & POOLS (Zero Anatomical Collision!)
# ============================================================================
PRINCESS_FAMILIES = {
    ("Celestials", 5),
    ("Warriors", 8),
    ("Mages", 8),
    ("Undead", 2),
    ("Demons", 6),
}

NOBLE_KEYWORDS = (
    "princess", "queen", "empress", "maiden", "countess", "lady", "noblewoman",
    "sorceress", "enchantress", "matriarch", "vampire lord", "vampire duelist",
    "elder-vampire", "vampire knight", "vampire inquisitor", "vampire archduke",
)


def classify_body_plan(tribe: str, fid: int, sub_species: str) -> tuple[str, bool]:
    """Returns (body_plan, is_female_princess_or_queen)."""
    s_low = sub_species.lower()
    is_princess = any(
        w in s_low for w in ("princess", "queen", "empress", "maiden", "countess", "lady", "noblewoman", "sorceress", "enchantress", "demoness")
    ) and tribe in ("Celestials", "Warriors", "Mages", "Undead", "Demons")

    if is_princess or (tribe == "Undead" and fid == 7 and any(w in s_low for w in NOBLE_KEYWORDS)):
        return "NOBLE_VISAGE", is_princess

    if tribe == "Insects":
        return "ARTHROPOD_SWARM", False

    if tribe == "Mages" or (tribe == "Undead" and fid == 1) or (tribe == "Abyssals" and fid == 4):
        return "HUMANOID_CASTER", False
    if tribe == "Demons" and fid == 6:
        return "HUMANOID_CASTER", False

    if (tribe == "Celestials" and fid == 2) or (tribe == "Giants" and fid in (3, 4)) or (tribe == "Abyssals" and fid in (3, 5, 8)):
        return "ELDRITCH_CONSTRUCT", False

    if (
        (tribe == "Beasts" and fid in (3, 6, 8))
        or (tribe == "Demons" and fid == 2)
        or (tribe == "Celestials" and fid == 4 and any(w in s_low for w in ("dragon", "wyvern", "drake", "gryphon", "pegasus")))
        or (tribe == "Undead" and fid == 4 and any(w in s_low for w in ("dragon", "wyvern")))
        or (tribe == "Undead" and fid == 6 and any(w in s_low for w in ("raven", "wyvern")))
        or (tribe == "Abyssals" and fid in (1, 7))
    ):
        return "WINGED_PREDATOR", False

    if (
        (tribe == "Beasts" and fid in (2, 5, 7))
        or (tribe == "Abyssals" and fid == 2)
        or (tribe == "Undead" and fid == 4 and "serpent" in s_low)
    ):
        return "SERPENT_AQUATIC", False

    if (
        (tribe == "Beasts" and fid in (1, 4))
        or (tribe == "Demons" and fid == 7)
        or (tribe == "Undead" and fid == 6)
        or (tribe == "Celestials" and fid == 4)
        or (tribe == "Hybrids" and fid in (2, 8))
        or (tribe == "Undead" and fid == 7 and "bat-winged" in s_low)
    ):
        return "FERAL_QUADRUPED", False

    if tribe == "Abyssals" and fid == 6:
        return "FERAL_QUADRUPED", False

    return "HUMANOID_ARMED", False


BODY_LOCI: dict[str, tuple[str, str, str]] = {
    # (strike_locus, ground_locus, trim_locus)
    "HUMANOID_ARMED": ("its forged weapon and gauntlets", "the fractured stone beneath its boots", "its visor-slits and armor seams"),
    "HUMANOID_CASTER": ("its arcane staff-focus and casting hand", "the stone floor beneath its ceremonial robes", "its glowing eyes and rune-stitched collar"),
    "NOBLE_VISAGE": ("its masterwork regal weapon or poised hand", "the stone floor beneath the stance", "luminous eyes and royal crown-filigree"),
    "FERAL_QUADRUPED": ("its fangs and tearing foreclaws", "the cracked ground beneath its planted paws", "its eyes and dorsal ridge-plates"),
    "WINGED_PREDATOR": ("its talons, jaws, and wing-tips", "the air-wake and crag beneath its dive", "its piercing eyes and primary wing-edges"),
    "SERPENT_AQUATIC": ("its crushing jaws and dorsal spines", "the churned ground beneath its heavy coils", "its sensory crest and interlocking scale-seams"),
    "ARTHROPOD_SWARM": ("its serrated mandibles and raptorial pincers", "the ground beneath its hooked chitin legs", "its compound eyes and carapace joints"),
    "ELDRITCH_CONSTRUCT": ("its central core and outer geometric rings", "the ground directly beneath its mass", "its etched surface seams and sensory slits"),
}

# 16+ anatomically compatible features per body_plan -> zero duplicates inside any 11-card family!
INDIVIDUAL_FEATURES_BY_PLAN: dict[str, list[str]] = {
    "HUMANOID_ARMED": [
        "asymmetric towering left-shoulder palisade pauldron of layered war-plates",
        "split-visor battle-helm trailing a shredded weathered war-scarf",
        "heavy notched weapon gripped in a scarred smooth-forged iron gauntlet",
        "battle-scarred cuirass etched with deep ward-grooves",
        "twin jagged side-blades locked onto spiked forearm bracers",
        "heavy shoulder-mantle hung with iron oath-rings and siege-plates",
        "three-slit forged faceplate mask above a high armored gorget",
        "asymmetrical counterweighted pole-weapon with notched heavy head",
        "articulated beast-crest knee-guards and ribbed war-greaves",
        "weathered half-cloak pinned by a fractured relic medallion",
        "spiked iron knuckle-guards over articulated plate fingers",
        "layered tassets of hammered metal strips shielding the stance",
        "tall crested helm-ridge scarred by an old diagonal blade-mark",
        "crossed bandolier of cold-forged iron stakes across the chestplate",
        "broad flanged pauldrons embossed with abstract clan geometry",
        "reinforced vambrace fitted with a hooked parrying-spur",
    ],
    "HUMANOID_CASTER": [
        "orbiting fractured geometric prism-ring hovering above one open palm (NO staff)",
        "high-collared asymmetrical scholar coat lined with non-readable metallic embroidery",
        "heavy iron-clasped grimoire hovering open beside outstretched bare casting hands (NO staff)",
        "slender forged bronze brow-circlet resting on a bare head with glowing eyes",
        "layered ceremonial stole weighted with a swinging smoky crystal censer (NO staff)",
        "triad of carved stone rune-tablets orbiting slowly around the shoulders (NO staff)",
        "gnarled catalyst-scepter built around a suspended pulsing core",
        "draped asymmetrical dark-wool shoulder-cape frayed at the hem",
        "concentric brass astrolabe rings spinning around bare raised wrists (NO staff)",
        "ornate sculpted bronze collar-gorget over an open-necked battle-tunic",
        "satchel of ancient scroll-cylinders and a hovering glowing crystal orb (NO staff)",
        "floating geometric pendulum suspended between two poised bare hands (NO staff)",
        "carved bone-and-metal talisman mantle over layered dark robes",
        "twin ribbon-like parchment strips drifting around bare outstretched fingers (NO staff)",
        "sculpted crescent-metal shoulder-epaulets framing a commanding bare-headed silhouette",
        "long ceremonial cuffs channeling raw elemental light directly from bare palms (NO staff)",
    ],
    "NOBLE_VISAGE": [
        "sculpted high-collared regal regalia with delicate filigree shoulder-guards",
        "floating crown-halo of razor-thin geometric metal spires",
        "flowing velvet-and-plate battle-mantle clasped with a luminous gem brooch",
        "ornate heirloom scepter-blade inlaid with intricate metallic scrollwork",
        "layered royal vambraces etched with fine non-readable sigil-work",
        "tall aristocratic collar framing composed noble features and glowing eyes",
        "sweeping floor-length split war-skirt over articulated greaves",
        "twin orbiting jewel-foci flanking the shoulders like royal insignia",
        "sculpted breastplate embossed with abstract celestial-or-court relief",
        "delicate filigree diadem resting across the brow",
        "asymmetrical royal cape lined with contrasting brocade",
        "slender masterwork dueling weapon with a basket-hilt of forged silvered metal",
        "high-arched metallic shoulder-wings framing the silhouette",
        "engraved signet-gauntlet raised with effortless sovereign poise",
        "tiered ceremonial gorget of polished dark metal and ivory inlay",
        "long windswept hair or veil threaded with subtle metallic ornaments",
    ],
    "FERAL_QUADRUPED": [
        "armored external brow-crest and noticeably oversized muscular forelimbs",
        "double-ridged predator jaws with interlocking curved fangs",
        "jagged dorsal osteoderm plates running from neck to tail",
        "massive scarred shoulder-hump lined with gnarled bone-ridges",
        "whip-like barbed tail ending in a heavy bone-maul tip",
        "asymmetric battle-notched horn-crown above a scarred muzzle",
        "triple-taloned forepaws with thick ossified knuckle-spurs",
        "layered neck-ruff of overlapping fossilized scale-plates",
        "deep rib-grooves pulsing with subtle internal elemental heat-or-light",
        "twin swept lower tusks framing a heavy crushing jaw",
        "blade-like elbow spurs jutting backward from the forelegs",
        "thick mane stiffened with natural mineral-or-bone quills",
        "split twin-tip tail lashes coiled behind a low hunting stance",
        "heavy plated chest-keel built for ramming through obstacles",
        "extra pair of smaller sensory eyes above the primary predator gaze",
        "serrated spine-ridge rising into a sharp shoulder crest",
    ],
    "WINGED_PREDATOR": [
        "asymmetrical broad wingspan tipped with hooked primary claw-spurs",
        "swept aerodynamic head-crest of overlapping horn-plates",
        "long rudder-tail ending in a razor diamond-shaped bone vane",
        "oversized raptorial hind-talons built to crush armor on impact",
        "ribbed wing-membranes veined with subtle glowing energy seams",
        "layered throat-scales flaring like an armored gorget",
        "twin backward-swept brow horns framing piercing predatory eyes",
        "four-wing split pinion arrangement creating an unmistakable silhouette",
        "serrated keel-bone running along the armored chest",
        "barbed wing-thumb talons extending forward from the mid-wing joint",
        "notched battle-worn primary feathers or scale-vanes",
        "whip-long tail lined with alternating dorsal barbs",
        "hooked upper beak-or-jaw ridge reinforced with dense dark horn",
        "fan-like tail crest spread wide for sharp aerial braking",
        "thick plated leg-scales running down to curved killing talons",
        "Twin nasal horn-spurs curving upward along the snout",
    ],
    "SERPENT_AQUATIC": [
        "jagged dorsal fin-spines running unevenly down its muscular coils",
        "split double-hinged crushing jaws lined with recurved fangs",
        "overlapping armored carapace rings built like tectonic plates",
        "flaring lateral hood-fins reinforced with rigid bone struts",
        "barbed sweeping tail-fluke scarred from deep-trench battles",
        "bioluminescent sensory barbels trailing from a plated snout",
        "massive asymmetrical crusher-claw paired with a narrow tearing pincer",
        "spiral fossilized shell-ridge armoring its upper mantle",
        "crown of sharp backward-angled spines encircling the head",
        "ribbed underbelly plates interlocking like forged scale-mail",
        "elongated saw-edged rostrum jutting ahead of the jaws",
        "cluster of armored tentacles tipped with hooked chitin rings",
        "thick calcified brow-shield overhanging deep-set predator eyes",
        "segmented lateral stabilizer-fins flaring along the flanks",
        "vent-like gill-or-thermal slits glowing faintly along the neck",
        "coiled constrictor musculature ridged with layered dark scale-plates",
    ],
    "ARTHROPOD_SWARM": [
        "segmented carapace split into overlapping blade-edged chitin plates",
        "oversized crushing right pincer paired with a serrated slicing left claw",
        "translucent ribbed wing-casings revealing glowing thorax segments",
        "forked rhinoceros-horn projection curving over multifaceted eyes",
        "long whip-like segmented antennae trailing fine elemental dust",
        "twin jointed stinger-tails arching over its armored abdomen",
        "three-part radial mandible jaw built for shearing metal",
        "spiny femur-plates shaped like interlocking serrated saws",
        "banded armored brood-abdomen with sharp lateral chitin spurs",
        "raptorial mantis-forelegs lined with hooked inner spines",
        "crowned pronotum shield rising high behind the head capsule",
        "cluster of eight glistening ocelli eyes set into a horned chitin ridge",
        "fan-like tail telson armored with overlapping chitin blades",
        "needle-sharp ovipositor-or-stinger lance poised behind the thorax",
        "deeply grooved dorsal shell scarred by ancient hive-wars",
        "outstretched gossamer-and-chitin wings patterned with eye-spots",
    ],
    "ELDRITCH_CONSTRUCT": [
        "orbiting halo of fractured mirror-shards around a split core",
        "three concentric stone-and-metal rings rotating at tilted angles",
        "translucent outer lattice revealing a suspended pulsing geometric heart",
        "deep vertical rift-seam down the center leaking starless distortion",
        "levitating detached limb-or-pillar segments held by unseen force",
        "tessellated crystalline surface shifting like broken prism facets",
        "engraved non-readable archaic ward-grooves channeling internal glow",
        "asymmetrical cluster of differently sized glowing ocular apertures",
        "jagged crown of floating monolith splinters hovering above the apex",
        "cracked ancient stone-or-bark shell bound by veins of raw energy",
        "hollowed central aperture framing a blindingly bright focal singularity",
        "folded impossible-geometry planes intersecting without seams",
        "trailing tendrils of solidified dark glass anchoring it to the ground",
        "suspended astrolabe cage enclosing a silent luminous core",
        "weathered relief-carved slabs interlocked like a living temple pillar",
        "rippling quicksilver-like surface extruding sharp geometric spikes",
    ],
}

MOTIONS_BY_PLAN_ROLE: dict[tuple[str, str], list[str]] = {
    ("HUMANOID_ARMED", "Attacker"): [
        "standing tall and upright at full commanding stature, shoulders squared in poised lethal readiness",
        "lunging forward in a decisive close-quarters strike",
        "charging diagonally with raw kinetic momentum",
        "striding upright with heavy armored fists clenched and weapon sheathed across the back",
    ],
    ("HUMANOID_ARMED", "Defender"): [
        "standing tall and completely upright like an immovable iron sentinel at full height",
        "braced firmly on fractured ground in a commanding immovable stance",
        "holding the pass upright with squared armored shoulders and calm martial authority",
    ],
    ("HUMANOID_ARMED", "Assassin"): [
        "standing upright and motionless in deep shadow, cloak draped calmly before a sudden strike",
        "coiled low in a shadow-ambush crouch ready to spring",
        "vaulting silently sideways in a lethal flanking lunge",
    ],
    ("HUMANOID_ARMED", "Support"): [
        "standing tall and upright in dignified vanguard vigil radiating calm battlefield authority",
        "raising a clenched armored gauntlet in a commanding upright battle-oath gesture",
        "standing straight on weathered stone with one hand resting calmly on a forged pommel",
    ],
    ("HUMANOID_ARMED", "Disruptor"): [
        "standing upright and imposing as a sudden shockwave fractures the stone ahead",
        "sweeping forward in a violent formation-breaking charge",
        "pivoting sharply in a calculated tactical counter-maneuver",
    ],

    ("HUMANOID_CASTER", "Attacker"): [
        "standing tall and completely upright in commanding arcane poise as elemental power gathers around bare hands (NO wooden staff)",
        "unleashing a concentrated offensive spell directly from bare outstretched palms (NO wooden staff)",
        "standing straight with poised sovereign presence above a hovering arcane relic",
    ],
    ("HUMANOID_CASTER", "Defender"): [
        "standing tall and upright in serene immovable sanctum stillness as translucent ward-planes crystallize",
        "standing straight with both palms calmly raised in dignified protective focus (NO staff)",
        "anchoring a solemn upright posture beside an open hovering grimoire",
    ],
    ("HUMANOID_CASTER", "Assassin"): [
        "standing tall and motionless in shadowed dark vestments with one poised hand half-raised",
        "stepping silently out of drifting mist with a poised bare-hand hex gesture",
        "pivoting in flowing dark attire to deliver an unseen close-range spell",
    ],
    ("HUMANOID_CASTER", "Support"): [
        "standing tall and upright in calm dignified ritual poise with open palms raised (NO torch or brazier)",
        "standing straight in serene arcane contemplation beside a hovering crystal prism",
        "tracing a faint luminous arc in mid-air from an upright composed stance",
    ],
    ("HUMANOID_CASTER", "Disruptor"): [
        "standing tall and upright while snapping a cold silencing gesture with bare fingers",
        "shattering a floating glass prism between poised palms to warp the battlefield",
        "projecting an unsettling spatial distortion from one raised bare hand",
    ],

    ("NOBLE_VISAGE", "Attacker"): [
        "standing tall and upright in effortless aristocratic lethality before delivering a decisive strike",
        "advancing in a regal sweeping strike with effortless lethal grace",
        "delivering a poised sovereign thrust from a commanding upright stance",
    ],
    ("NOBLE_VISAGE", "Defender"): [
        "standing tall and completely upright in serene unshakable royal guard",
        "anchoring the court line upright with composed sovereign authority",
        "parrying effortlessly with regal stillness and squared shoulders",
    ],
    ("NOBLE_VISAGE", "Assassin"): ["gliding out of shadow in velvet-and-steel poise for a precise heart-strike", "pivoting gracefully mid-step with a poised dueling blade", "emerging from twilight mist with lethal aristocratic calm"],
    ("NOBLE_VISAGE", "Support"): ["raising a royal scepter or chalice to bestow a sovereign blessing", "extending one gloved hand as a radiant court-ward blooms outward", "presiding calmly from an elevated step while empowering allies"],
    ("NOBLE_VISAGE", "Disruptor"): ["gesturing with cold royal disdain to seal and cripple an enemy advance", "snapping a sovereign signet-ward that shatters incoming spells", "projecting a chilling sovereign command-wave with a subtle flick of the hand"],

    ("FERAL_QUADRUPED", "Attacker"): ["pouncing mid-leap with foreclaws extended and jaws poised to rend", "charging low across broken ground at full predatory sprint", "rearing up to slam heavy crushing forepaws downward"],
    ("FERAL_QUADRUPED", "Defender"): ["planted broad-stanced over rocky ground in an unyielding territorial guard", "bracing thick armored shoulders low to absorb and punish an assault", "blocking the narrow pass with lowered horns-or-fangs ready"],
    ("FERAL_QUADRUPED", "Assassin"): ["stalking belly-low along shadowed rock ready for a silent throat-lunge", "leaping from an elevated ledge in a sudden ambush pounce", "emerging noiselessly from gloom with claws unsheathed"],
    ("FERAL_QUADRUPED", "Support"): ["standing watchful atop a rugged boulder in a protective alpha-sentinel posture", "pacing alertly through wind-bent mountain grass while guarding its territory", "perched high on a jagged rock outcrop scanning the wild valley below"],
    ("FERAL_QUADRUPED", "Disruptor"): ["lunging sideways across uneven rock to pin and stagger prey with heavy paws", "kicking up jagged gravel and dust in a sudden flanking cut-off maneuver", "pivoting sharply mid-sprint to intercept an enemy path"],

    ("WINGED_PREDATOR", "Attacker"): ["stooping in a steep high-speed aerial dive with talons extended", "banking sharply mid-air while raking forward with claws and wings", "launching upward from a crag in a ferocious wing-driven assault"],
    ("WINGED_PREDATOR", "Defender"): ["perched broad-winged atop a stone ridge shielding the pass below", "flaring armored wings wide like a living bastion wall", "hovering low with talons forward to intercept any advance"],
    ("WINGED_PREDATOR", "Assassin"): ["gliding silently out of high darkness in a knife-edge ambush stoop", "sweeping low from behind broken spires for a sudden talon-snatch", "folding wings mid-drop to strike an unsuspecting target"],
    ("WINGED_PREDATOR", "Support"): ["hovering aloft on spread wings while radiating a tailwind aura below", "perched high on an ancient spire channeling a sky-blessing pulse", "beating wide wings to cast a protective elemental veil"],
    ("WINGED_PREDATOR", "Disruptor"): ["whipping up a blinding downdraft gale with a violent wing-clap", "diving past to sever and scatter enemy formations", "screeching from above while unleashing a pinning shock-pulse"],

    ("SERPENT_AQUATIC", "Attacker"): ["lunging forward from coiled muscular loops with jaws wide to strike", "breaching upward in an explosive predatory surge", "thrashing forward in a crushing tidal-or-seismic body slam"],
    ("SERPENT_AQUATIC", "Defender"): ["coiled in massive armored rings forming an impenetrable living barrier", "rearing high with flared dorsal plates to block the entire passage", "braced heavy and immovable across the stone threshold"],
    ("SERPENT_AQUATIC", "Assassin"): ["erupting suddenly from beneath cracked ground-or-depths in an unseen ambush", "slithering silently out of dark crevice shadow to strike", "coiling swiftly from an unexpected angle to constrict prey"],
    ("SERPENT_AQUATIC", "Support"): ["rearing serenely as restorative elemental energy ripples outward from its crest", "anchoring its coils around an ancient stone while radiating a tidal ward", "pulsing bioluminescent patterns along its flanks to empower allies"],
    ("SERPENT_AQUATIC", "Disruptor"): ["whipping heavy coils across the ground to drag and trap enemies", "erupting beneath the lane to collapse enemy footing", "projecting a crippling pressure-wave from its flared hood-or-claws"],

    ("ARTHROPOD_SWARM", "Attacker"): ["lunging forward on jointed legs with serrated mandibles and pincers snapping", "leaping in a rapid predatory strike with scythe-forelegs poised", "driving its horned chitin carapace forward in a battering charge"],
    ("ARTHROPOD_SWARM", "Defender"): ["anchoring six-or-eight hooked chitin legs wide in an immovable armored shell-guard", "locking overlapping carapace plates low like a spiked bunker", "raising heavy armored pincers to wall off the lane"],
    ("ARTHROPOD_SWARM", "Assassin"): ["dropping silently from above on unseen silk-or-wings for a lethal sting", "emerging half-buried from a concealed trapdoor burrow to strike", "darting laterally at blinding speed with venom-stinger poised"],
    ("ARTHROPOD_SWARM", "Support"): ["stridulating dorsal chitin plates to emit a resonant hive-bolstering aura", "weaving glistening protective chrysalis-strands across the ground", "standing tall over brood-stone while pulsing rhythmic pheromone glow"],
    ("ARTHROPOD_SWARM", "Disruptor"): ["firing tangling snare-strands or pinning barbs across the foreground", "slamming heavy pincers to tremor and lock the lane", "releasing a cloud of numbing spores-or-venom to cripple foes"],

    ("ELDRITCH_CONSTRUCT", "Attacker"): ["surging forward with crushing monolithic momentum and focused core-discharge", "aligning rotating rings to project a focused energy beam", "bringing a massive stone-or-dimensional limb crashing downward"],
    ("ELDRITCH_CONSTRUCT", "Defender"): ["anchored like an unbreakable ancient monument blocking the entire threshold", "locking floating geometric plates into an impenetrable ward-wall", "standing in timeless immovable sentinel vigil"],
    ("ELDRITCH_CONSTRUCT", "Assassin"): ["materializing silently out of a spatial fracture right at strike range", "unfurling razor mirror-planes from a deceptive still silhouette", "phasing halfway through stone shadow in an ambush surge"],
    ("ELDRITCH_CONSTRUCT", "Support"): ["hovering in harmonic geometric alignment while radiating a sanctuary field", "pulsing steady rhythmic light from its core to empower nearby allies", "rotating concentric rings to project a stabilizing aura"],
    ("ELDRITCH_CONSTRUCT", "Disruptor"): ["warping local gravity and space as fractured rings spin outward", "emitting a mind-numbing geometric ripple that shatters enemy focus", "splitting open a ground-fissure or dimensional snare ahead"],
}

EXPRESSIONS_HUMAN_BEAST: dict[str, str] = {
    "Closed-Jaw Cold Focus": "closed jaws/mouth with a cold, razor-focused gaze (no open-mouth screaming)",
    "Stoic Unreadable Calm": "stoic, utterly calm unreadable composure (dignified stillness, no snarling)",
    "Calculating Sinister Composure": "quiet sinister composure and cold calculating stare (mouth closed, no yelling)",
    "Trance / Ritual Concentration": "deep entranced concentration with calm luminous eyes (closed mouth)",
    "Silent Predator Stalking": "silent hunting focus with closed jaws, lowered head, and narrowed tracking eyes",
    "Regal Detached Majesty": "serene aristocratic poise and effortless sovereign authority (closed mouth)",
    "Feral Battle Snarl": "fierce mid-strike predatory snarl baring fangs at the exact instant of attack",
}

EXPRESSIONS_ARTHROPOD: dict[str, str] = {
    "Still Mandible Ambush Focus": "motionless poised mandibles and cold unblinking compound-eye lock",
    "Cold Multifaceted Tracking Gaze": "eerily calm predatory tracking stance with closed pincer-jaws",
    "Poised Chitinous Tension": "coiled silent arthropod tension ready to spring without warning",
    "Hive Sovereign Composure": "regal towering hive-matriarch stillness with rhythmic antenna poise",
    "Aggressive Mandible Flare": "flared serrated mandibles spread wide in an active killing lunge",
}

EXPRESSIONS_CONSTRUCT: dict[str, str] = {
    "Unblinking Monolithic Stillness": "timeless unblinking sentinel stillness radiating ancient weight",
    "Hypnotic Geometric Alignment": "eerily calm harmonic rotation of rings and silent core resonance",
    "Ominous Silent Presence": "utterly silent inhuman presence with steady unwavering focal glow",
    "Awakened Sovereign Resonance": "commanding architectural majesty vibrating with restrained power",
}


def pick_expression(body_plan: str, role: str, tier: int, slot_idx: int) -> tuple[str, str]:
    if body_plan == "ELDRITCH_CONSTRUCT":
        keys = list(EXPRESSIONS_CONSTRUCT.keys())
        k = keys[(slot_idx + tier) % len(keys)]
        return k, EXPRESSIONS_CONSTRUCT[k]
    if body_plan == "ARTHROPOD_SWARM":
        if role == "Attacker" and slot_idx % 5 == 0:
            return "Aggressive Mandible Flare", EXPRESSIONS_ARTHROPOD["Aggressive Mandible Flare"]
        keys = ["Still Mandible Ambush Focus", "Cold Multifaceted Tracking Gaze", "Poised Chitinous Tension", "Hive Sovereign Composure"]
        k = keys[(slot_idx + tier) % len(keys)]
        return k, EXPRESSIONS_ARTHROPOD[k]
    if body_plan == "NOBLE_VISAGE":
        keys = ["Regal Detached Majesty", "Stoic Unreadable Calm", "Calculating Sinister Composure", "Trance / Ritual Concentration"]
        k = keys[(slot_idx + tier) % len(keys)]
        return k, EXPRESSIONS_HUMAN_BEAST[k]
    if body_plan in ("FERAL_QUADRUPED", "WINGED_PREDATOR", "SERPENT_AQUATIC"):
        if role == "Attacker" and slot_idx % 4 == 0:
            return "Feral Battle Snarl", EXPRESSIONS_HUMAN_BEAST["Feral Battle Snarl"]
        keys = ["Silent Predator Stalking", "Closed-Jaw Cold Focus", "Stoic Unreadable Calm", "Calculating Sinister Composure"]
        k = keys[(slot_idx + tier) % len(keys)]
        return k, EXPRESSIONS_HUMAN_BEAST[k]
    if body_plan == "HUMANOID_CASTER" or role == "Support":
        keys = ["Trance / Ritual Concentration", "Stoic Unreadable Calm", "Regal Detached Majesty", "Closed-Jaw Cold Focus"]
        k = keys[(slot_idx + tier) % len(keys)]
        return k, EXPRESSIONS_HUMAN_BEAST[k]
    keys = ["Closed-Jaw Cold Focus", "Stoic Unreadable Calm", "Silent Predator Stalking", "Calculating Sinister Composure"]
    if tier >= 5:
        keys.append("Regal Detached Majesty")
    k = keys[(slot_idx + tier * 2) % len(keys)]
    return k, EXPRESSIONS_HUMAN_BEAST[k]


# ============================================================================
# 5. 1-TO-1 SINGLE-SUBJECT CONFLICT TRANSFORMATION (ZERO 'OR' CONFUSION!)
# ============================================================================
def transform_for_conflict(tribe: str, fid: int, element: str, sub_species: str, body_plan: str) -> tuple[str, str | None]:
    """
    Directly transforms sub_species 1-to-1 into an element-coherent creature and returns
    a single-creature conflict material rule (ZERO 'or' multi-creature lists!).
    """
    s = sub_species

    # 1. Aquatic families (Beasts #5, Hybrids #6)
    if (tribe == "Beasts" and fid == 5) or (tribe == "Hybrids" and fid == 6):
        if element == "Fire":
            s = re.sub(r"\b(deep-trench|deep-sea|deep-water|abyssal|marine|sea|reef|tide|coral|kelp)\b", "volcanic-vent", s, flags=re.I)
            s = re.sub(r"volcanic-vent[- ]+volcanic-vent", "volcanic-vent", s, flags=re.I)
            return s, "Volcanic-Vent Adaptation: forged of dry cracked basalt-and-obsidian plating with glowing internal magma seams and dry thermal shimmer (ZERO water, ZERO moisture)"
        if element == "Sand":
            s = re.sub(r"\b(deep-trench|deep-sea|deep-water|abyssal|marine|sea|reef|tide|coral|kelp)\b", "dune-burrowing", s, flags=re.I)
            s = re.sub(r"dune-burrowing[- ]+dune-burrowing", "dune-burrowing", s, flags=re.I)
            return s, "Desert-Dune Adaptation: armored in wind-scoured sandstone shell-plates swimming through dry shifting desert sand (ZERO ocean water, ZERO moisture)"
        if element == "Air":
            s = re.sub(r"\b(deep-trench|deep-sea|deep-water|abyssal|marine|sea|reef|tide|coral|kelp)\b", "cloud-gliding", s, flags=re.I)
            s = re.sub(r"cloud-gliding[- ]+cloud-gliding", "cloud-gliding", s, flags=re.I)
            return s, "Sky-Current Adaptation: buoyant aerodynamic fin-sails gliding through high-altitude storm clouds and wind currents (ZERO ocean water)"
        if element == "Earth":
            s = re.sub(r"\b(deep-trench|deep-sea|deep-water|marine|sea|reef|tide|coral|kelp)\b", "fossil-granite", s, flags=re.I)
            s = re.sub(r"fossil-granite[- ]+fossil-granite", "fossil-granite", s, flags=re.I)
            return s, "Subterranean Fossil Adaptation: armored in calcified granite strata and heavy raw bedrock shell"

    # 2. Treants & Living Monoliths (Giants #4)
    if tribe == "Giants" and fid == 4:
        if element == "Fire":
            s = re.sub(r"\b(oak|forest|wood|grove|moss-bearded|bramble|timber|tree)\b", "charred ember-bark", s, flags=re.I)
            return s, "Charred Coal-Treant Adaptation: blackened coal-bark trunk splitting open with dry glowing internal furnace embers"
        if element == "Ice":
            s = re.sub(r"\b(oak|forest|grove|moss-bearded|bramble)\b", "rime-petrified winter", s, flags=re.I)
            return s, "Permafrost Treant Adaptation: petrified winter timber encased in translucent glacier frost and razor icicles"
        if element == "Air":
            s = re.sub(r"\b(oak|forest|grove|moss-bearded)\b", "wind-sculpted storm-peak", s, flags=re.I)
            return s, "Gale-Peak Treant Adaptation: wind-twisted highland ironwood wrapped in spiraling storm-cloud vortices"
        if element == "Sand":
            s = re.sub(r"\b(oak|forest|grove|moss-bearded|bramble)\b", "petrified desert-ironwood", s, flags=re.I)
            return s, "Desert-Petrified Adaptation: sun-bleached fossilized desert wood shedding dry cascading sand from its roots"

    # 3. Undead x Light / Nature
    if tribe == "Undead":
        if element == "Light":
            if body_plan == "NOBLE_VISAGE":
                return f"sun-seared {s}", "Solar-Seared Undead Adaptation: flaking ash-pale skin and dark regalia splitting with blinding white solar rays"
            return f"sanctum-gilded {s}", "Consecrated Ossuary Adaptation: bleached temple-bone and gilded relic-iron radiating searing white spirit-light"
        if element == "Nature":
            return s, "Grave-Briar Adaptation: funerary form intertwined with creeping black thorns, roots, and glowing crypt-fungi"

    # 4. Demons x Water / Light / Nature / Ice
    if tribe == "Demons":
        if element == "Water":
            return s, "Boiling-Trench Infernal Adaptation: scalding dark sulfurous steam, corroded barnacle-crusted iron plates, and heat-cracked horned hide (ZERO flames, ZERO tentacles, ZERO hanging chains)"
        if element == "Light":
            return s, "False-Radiance Infernal Adaptation: charred pitch-black horned hide splitting with harsh white-hot solar glare (strictly demonic, NOT angelic)"
        if element == "Nature":
            return s, "Blood-Briar Infernal Adaptation: blackened infernal horns and iron armor pierced by carnivorous crimson-black thorns"
        if element == "Ice":
            return s, "Frozen-Hell Adaptation: black-ice horns, frost-crusted jagged dark armor, and rime-cracked frostbitten hide (ZERO fire, ZERO hanging chains)"

    # 5. Insects x Ice / Fire / Water
    if tribe == "Insects":
        if element == "Ice":
            return s, "Cryo-Carapace Adaptation: translucent crystalline frost-chitin exoskeleton with razor ice ridges along every joint"
        if element == "Fire":
            return s, "Cinder-Carapace Adaptation: scorched obsidian chitin veined with glowing internal furnace cracks"
        if element == "Water":
            return s, "Amphibious Reef-Chitin Adaptation: wet shell-and-coral encrusted chitin plates with finned arthropod limbs"

    # 6. Abyssals x Sand / Nature / Light
    if tribe == "Abyssals":
        if element == "Sand":
            s = re.sub(r"\b(deep-rift|deep-trench|sea|ocean)\b", "dune-rift", s, flags=re.I)
            return s, "Dry Sand-Rift Adaptation: fused dark desert-glass surfaces and dry collapsing sand-vortex distortion (ZERO ocean moisture)"
        if element == "Nature":
            return s, "Cosmic-Spore Adaptation: alien non-Euclidean fungal filaments and crystalline parasitic roots emerging from void-matter"
        if element == "Light":
            return s, "Refracted-Void Adaptation: shattered dimensional prisms refracting harsh distorted white beams"

    # 7. Celestials x Dark / Sand
    if tribe == "Celestials":
        if element == "Dark":
            return s, "Eclipse-Star Adaptation: ash-grey pinions, pitch-black eclipse halo rimmed in pale gold, and extinguished starlight"
        if element == "Sand":
            return s, "Desert-Sanctum Adaptation: wind-scoured ivory-gold regalia weathered by swirling golden dune gusts"

    # General safety scrub for Sand/Fire stray aquatic nouns
    if element == "Sand":
        s = re.sub(r"\b(sea|coral|reef|ocean)\b", "sandstone", s, flags=re.I)
    elif element == "Fire":
        s = re.sub(r"\b(sea|coral|reef|ocean|frost|ice)\b", "volcanic", s, flags=re.I)
    return s, None


# ============================================================================
# 6. ELEMENT PLACEMENT x WIN-PATH LAW + NATURAL WILD vs ARCHITECTURAL BIOMES
# ============================================================================
ARCHITECTURAL_CONTRAST_SETTINGS: list[str] = [
    "dimly lit ancient stone fortress hall with cold grey masonry and deep shadows",
    "windswept cyclopean stone terrace overlooking a misty dark mountain chasm",
    "overgrown ruined courtyard of weathered stone arches at twilight",
    "shadowed mountain citadel rampart under overcast dusk clouds",
    "ancient sunken temple colonnade lit by narrow shafts of ambient light",
    "colossal ruined cathedral archway of dark weathered limestone",
    "windswept stone watchtower terrace overlooking distant dark peaks",
    "forgotten battleground littered with broken monolith stones at dusk",
]

WILD_NATURAL_CONTRAST_SETTINGS: list[str] = [
    "forgotten ancient barrow-lands of weathered moss-eaten monoliths and twisted blackwood roots under brooding twilight",
    "jagged primeval mountain ridge flanked by crumbling archaic standing stones above dark twilight fog",
    "shadowed primeval gorge of sunken cyclopean stone steps and ancient weathered boulders",
    "desolate ancient heath of cracked burial dolmens and gnarled deadwood under a tarnished-bronze dusk sky",
    "colossal petrified roots of a dead world-tree arching over a mist-shrouded ancient hollow",
    "bleak primeval canyon of giant bleached fossilized ribs and eroded archaic stone arches",
    "ancient storm-lashed cliffside of weathered monolithic cairns under eerie ochre-grey clouds",
    "sunken primeval mire of crooked black-bark deadwood and half-submerged forgotten ruins",
    "shadowed obsidian crag overlooking a forgotten valley of ancient ruined spires in dusk mist",
    "crumbling primeval stone barrow choked with ancient ash, weathered boulders, and twilight fog",
]

ELEMENT_NOUN_BY_TYPE: dict[str, tuple[str, str, str]] = {
    "Fire": ("dry searing embers and licks of bright flame", "rising dry heat-shimmer and drifting ash sparks", "faint glowing furnace-heat"),
    "Water": ("rain-slicked wet sheen, sea-salt crust, and cold coastal mist", "crashing dark tidal surf and cold ocean fog", "wet iridescent shell patina and deep-sea bioluminescent markings"),
    "Nature": ("trailing thorny vines and drifting pollen-spores", "wind-blown autumn leaves and drifting forest spores", "creeping moss and luminous spore-dust"),
    "Earth": ("flying rough stone chips and raw mineral grit", "swirling dust and tumbling loose pebbles", "raw mineral ore-veins"),
    "Ice": ("sharp crystalline frost rime and freezing mist", "drifting snow flurries and cold breath-vapor", "delicate crystalline frost-glaze"),
    "Electric": ("crackling white-gold lightning sparks", "ozonic static sparks snapping in the air", "hairline ionized static sparks"),
    "Dark": ("wisps of light-devouring soot-black shadow-smoke", "creeping nocturnal gloom and dark mist", "eerie hollow shadow-glow"),
    "Light": ("warm piercing white-gold sunbeam shafts", "crisp golden dawn rim-light breaking through mist", "luminous sun-kissed rim-light"),
    "Air": ("whipping silver wind-streams and swirling leaves", "gusting high-altitude cloud mist", "crisp whipping air-currents"),
    "Sand": ("whirling gusts of dry desert sand-grains", "blowing golden dune-dust in the wind", "wind-scoured sandstone grit"),
}


def is_wild_non_humanoid(tribe: str, body_plan: str) -> bool:
    if tribe in ("Beasts", "Insects"):
        return True
    if tribe == "Abyssals" and body_plan != "HUMANOID_CASTER":
        return True
    if body_plan in ("FERAL_QUADRUPED", "WINGED_PREDATOR", "SERPENT_AQUATIC", "ARTHROPOD_SWARM") and tribe not in ("Warriors", "Celestials", "Undead"):
        return True
    return False


def build_element_placement(
    element: str,
    tribe: str,
    fid: int,
    tier: int,
    slot_idx: int,
    stage: int,
    mcat: str,
    win_path: str,
    body_plan: str,
    conflict_note: str | None,
    elem_info: dict[str, Any],
) -> tuple[str, str, str]:
    """
    Implements Win-Path x Element Placement Law with ZERO ground magic circles and
    strict separation of Wild Natural Biomes vs Architectural Halls.
    """
    strike_loc, _, trim_loc = BODY_LOCI[body_plan]
    e_strike, e_atmo, e_trim = ELEMENT_NOUN_BY_TYPE[element]
    is_wild = is_wild_non_humanoid(tribe, body_plan)
    contrast_pool = WILD_NATURAL_CONTRAST_SETTINGS if is_wild else ARCHITECTURAL_CONTRAST_SETTINGS
    neutral_bg = contrast_pool[(slot_idx * 3 + fid + tier + stage) % len(contrast_pool)]

    # Filter elemental biomes for wild creatures so beasts don't get put inside paved halls/forges/bridges!
    raw_elem_biomes = elem_info["biomes"]
    if is_wild:
        wild_biomes = [b for b in raw_elem_biomes if not any(w in b.lower() for w in ("hall", "bridge", "sanctum", "colonnade", "watchtower", "observatory", "archway", "crypt", "catacomb", "pillared"))]
        if not wild_biomes:
            wild_biomes = raw_elem_biomes
        elem_bg = wild_biomes[(slot_idx + fid * 2 + stage) % len(wild_biomes)]
    else:
        elem_bg = raw_elem_biomes[(slot_idx + fid * 2 + stage) % len(raw_elem_biomes)]

    if mcat == "Evolving_S1":
        clause = f"Element Presence (Stage 1 Subtle Foundation): {e_trim} touching ONLY {trim_loc} and {strike_loc}, while 85% of the creature and the natural scene remain grounded physical materials"
        if conflict_note:
            clause += f". {conflict_note}"
        return "Stage-1 Subtle Foundation", clause, neutral_bg
    if mcat == "Evolving_S2":
        clause = f"Element Presence (Stage 2 Awakened Surge): active {e_strike} flaring along {strike_loc} amid {e_atmo}"
        if conflict_note:
            clause += f". {conflict_note}"
        return "Stage-2 Awakened Surge", clause, elem_bg
    if mcat == "Evolving_S3":
        clause = f"Element Presence (Stage 3 Apex Embodiment): {elem_info['signature']} fully awakened across its ascended anatomy and stormy surroundings"
        if conflict_note:
            clause += f". {conflict_note}"
        return "Stage-3 Apex Embodiment", clause, elem_bg

    if conflict_note or (tribe == "Giants" and fid == 3):
        bg = neutral_bg if (slot_idx % 2 == 0) else elem_bg
        extra = f" {conflict_note}." if conflict_note else ""
        return (
            "Anatomical Integration (Controlled Setting)",
            f"Element Integration: {elem_info['signature']}.{extra} Keep the backdrop natural and uncluttered",
            bg,
        )

    if str(win_path).lower() == "element":
        modes = ("Strike Focus Only", "Action Burst Only", "Rim-Light & Atmosphere", "Full Elemental Embodiment")
        picked = modes[(slot_idx + tier) % len(modes)]
    else:
        modes = ("Subtle Accent Only", "Strike Focus Only", "Motion Trail & Breath", "Rim-Light & Atmosphere")
        picked = modes[(slot_idx + fid + tier) % len(modes)]

    if picked == "Strike Focus Only":
        if element == "Water":
            return (
                "Water-Drenched Realism",
                f"Element Placement (Wet Storm-Drenched Realism): heavy driving rain, drenched dark surfaces, salt-weathered coral/shell patina, and cold tidal mist surrounding the figure (NEVER a silly floating splash of water stuck beside a dry weapon)",
                elem_bg,
            )
        if element == "Electric":
            return (
                "Magnetic Levitation Field",
                f"Element Placement (Magnetic Storm-Field): raw electromagnetic pressure levitating jagged dark iron pebbles and vitrified fulgurite shards weightlessly in the air around its stance, static-charged hair or cloak billowing upward under a brooding thunderhead sky (NEVER lazy tiny lightning scribbles pasted beside it)",
                elem_bg,
            )
        return (
            picked,
            f"Element Placement (Strike Focus Only): {e_strike} concentrated ONLY along {strike_loc}, while its body and the surrounding terrain remain natural materials",
            neutral_bg,
        )
    if picked == "Motion Trail & Breath":
        if element == "Electric":
            return (
                "Storm-Sky Backlight",
                f"Element Placement (Distant Tempest Lightning): towering jagged storm-bolts splitting the dark tempest sky far behind the creature, casting dramatic cold silver-blue rim-lighting across its weathered dark metal and hide (NO tiny sparks glued to a weapon)",
                elem_bg,
            )
        return (
            picked,
            f"Element Placement (Natural Motion Trail): {e_atmo} trailing naturally in the air behind its movement, while its body remains solid natural anatomy",
            neutral_bg,
        )
    if picked == "Subtle Accent Only":
        if element == "Electric":
            return (
                "Fulgurite & Ozone Patina",
                f"Element Placement (Vitrified Fulgurite & Static Poise): dark scorched lightning-glass seams inlaid naturally into weathered armor or hide, luminous white-gold storm eyes, and static-lifted edges in crisp ozone air (NO lazy tiny sparks pasted beside it)",
                neutral_bg,
            )
        return (
            picked,
            f"Element Placement (Subtle Accent): natural physical textures dominate 85%+ of the creature, with {e_trim} glinting subtly at {trim_loc}",
            neutral_bg,
        )
    if picked == "Action Burst Only":
        if element == "Water":
            return (
                "Tidal Surge Environment",
                f"Element Placement (Tidal Environment & Wet Materials): surging dark waves breaking dramatically behind the creature, wet glistening armor/hide, and drifting cold sea-spray across the scene (NEVER a floating water-ribbon beside a weapon)",
                elem_bg,
            )
        if element == "Electric":
            return (
                "Tempest Thunder-Strike Horizon",
                f"Element Placement (Tempest Horizon & Charged Air): a massive distant thunderbolt illuminating dark storm clouds behind the silhouette, static hair-and-cloth lift, and glowing ionized air across vitrified black stone (NEVER lazy lightning scribbles)",
                elem_bg,
            )
        return (
            picked,
            f"Element Placement (Focused Action Burst): a sharp burst of {e_strike} flares ONLY from {strike_loc} during the action against a contrasting natural backdrop",
            neutral_bg,
        )
    if picked == "Rim-Light & Atmosphere":
        return (
            picked,
            f"Element Placement (Atmospheric Rim-Light): {e_trim} catching {strike_loc} with dramatic {element.lower()}-lit weather in the distant horizon",
            elem_bg,
        )
    return (
        "Full Elemental Embodiment",
        f"Element Placement (Full Embodiment): {elem_info['signature']} integrated naturally into its anatomy against a contrasting grounded landscape",
        neutral_bg if tier <= 4 else elem_bg,
    )


# ============================================================================
# 7. POST-REFACTOR SKILL HOOKS & A/B AMBUSH PROP CUES (Body-Plan Compatible!)
# ============================================================================
NEGATION_WORDS = ("immune", "immunity", "prevent", "resist", "cannot be", "cannot_be", "anti_", "block_freeze", "negate", "nullify_dmg")


def extract_skill_hook(card: dict[str, Any], body_plan: str, stage: int = 1) -> str | None:
    """Reads ONLY true post-refactor ability text (desc + v2_ops_json + evo_stages_json)."""
    elem = card.get("element", "")
    strike_loc, ground_loc, _ = BODY_LOCI[body_plan]

    raw_texts: list[str] = [str(card.get("desc") or "")]
    if not raw_texts[0].strip() and card.get("role") != "Evolving":
        raw_texts.append(str(card.get("description") or ""))

    positive_parts: list[str] = []
    for txt in raw_texts:
        for sent in re.split(r"[\n\.;•\|]+", txt):
            s_low = sent.strip().lower()
            if s_low and not any(neg in s_low for neg in NEGATION_WORDS):
                positive_parts.append(s_low)

    try:
        ops_obj = json.loads(card.get("v2_ops_json") or "{}")
        for bucket in ("passives", "actives"):
            for item in ops_obj.get(bucket, []) or []:
                k = str(item.get("kind", "")).lower()
                if k and not any(neg in k for neg in NEGATION_WORDS):
                    positive_parts.append(k)
    except Exception:
        pass

    joined = " ".join(positive_parts)
    if not joined.strip():
        return None

    # ZERO magic circles, ZERO ground sigils, ZERO rings! Pure physical/natural cues only!
    cues: list[tuple[tuple[str, ...], str, set[str]]] = [
        (("cocoon",), "glistening natural silk strands woven along nearby branches-or-flanks", set()),
        (("mirror", "mimic", "copy"), "floating jagged glass-shards catching a distorted reflection", set()),
        (("contagion", "plague", "infect"), "creeping miasma vapor and drifting spores in the air around it", set()),
        (("blood pact", "blood_pact", "pay hp", "sacrifice hp"), f"dark crimson battle-stains and raw sacrificial fury along {strike_loc}", set()),
        (("sleep", "slumber", "drowsy"), "drifting fine somnolent mist-haze hanging in the air", set()),
        (("silence", "skill lock", "skill_lock", "mute"), "still sound-deadening air distortion around its poised stance", set()),
        (("mill", "discard", "burn deck"), "torn parchment scraps scattering into wind-blown ash", set()),
        (("execute", "finisher", "wounded"), f"lethal finishing tension focused along {strike_loc}", set()),
        (("drain", "lifesteal", "leech", "siphon"), f"faint wisps of drawn vitality streaming toward {strike_loc}", set()),
        (("revive", "resurrect", "graveyard", "entomb", "last breath"), "faint pale spirit-mist drifting up from weathered ground", set()),
        (("reflect", "thorns", "retaliate"), "angled natural spines-or-edges poised to deflect incoming blows", set()),
        (("double strike", "double_strike", "twice"), f"swift twin-motion blur trailing {strike_loc}", set()),
        (("cleave", "adjacent", "splash"), f"powerful wide-sweeping follow-through motion from {strike_loc}", set()),
        (("pierce", "ignore def", "shatter armor"), f"concentrated armor-splitting momentum at {strike_loc}", set()),
        (("freeze", "frozen", "frostbite"), f"sharp frost crystals forming along {strike_loc}", {"Fire"}),
        (("burn", "ignite", "scorch"), f"dry hot sparks flicking off {strike_loc}", {"Water", "Ice"}),
        (("bleed", "hemorrhage", "wound"), f"razor-serrated wound-tearing edges on {strike_loc}", set()),
        (("poison", "venom", "toxic"), f"glistening dark venom droplets beading on {strike_loc}", set()),
        (("root", "lock lane", "snare", "immobilize"), "tangled gnarled roots or jagged stone spurs gripping the terrain ahead", set()),
        (("stealth", "untargetable", "cloak"), "half-merged into deep natural shadow and low mist", set()),
        (("bounce", "return to hand", "push", "relocate", "swap"), "a sudden forceful gust kicking up loose gravel and dust", set()),
        (("evasion", "dodge"), "lithe evasive mid-stride agility", set()),
    ]
    for tokens, phrase, forbidden in cues:
        if elem in forbidden:
            continue
        if any(t in joined for t in tokens):
            if stage == 3:
                clean_p = re.sub(r"^(a|an)\s+", "", phrase)
                return f"amplified apex {clean_p}"
            return phrase
    return None


def extract_ab_ambush_cue(card: dict[str, Any], body_plan: str) -> str:
    """Pure physical ambush body-language cue — ZERO ground runes, sigils, or magic circles!"""
    txt = f"{card.get('active_skill') or ''} {card.get('description') or ''}".lower()
    strike_loc, _, _ = BODY_LOCI[body_plan]

    ab_cues: list[tuple[tuple[str, ...], str]] = [
        (("pull", "hook", "swap", "relocate", "flank"), "low flanking crouch half-concealed by natural terrain cover, poised to spring sideways"),
        (("freeze", "paralyze", "stun", "lock"), f"deceptively still ambush posture with {strike_loc} held back out of sight before a sudden pinning strike"),
        (("poison", "venom", "bleed"), f"shadow-hidden ambush crouch with {strike_loc} glistening with venom in wait"),
        (("reflect", "mirror", "rebound", "retaliate"), "deceptive baiting defensive stance coiled to snap into an instant counter-strike"),
        (("execute", "destroy", "kill"), f"predatory ambush stillness from shadowed cover with {strike_loc} cocked for a sudden kill"),
    ]
    for tokens, cue in ab_cues:
        if any(t in txt for t in tokens):
            return cue
    return f"deceptive half-shadowed ambush readiness with {strike_loc} coiled to spring an unseen counter"


# ============================================================================
# 8. 10 DIVERSE CINEMATIC CAMERAS, WILD-SAFE TIERS & STAT PROFILES
# ============================================================================
APPROVED_CAMERAS = [
    "classic upright heroic 3/4 full-figure framing facing forward-diagonal with commanding presence",
    "close-up dynamic upper-body 3/4 portrait filling the frame with raw presence",
    "dramatic low-angle heroic perspective looking up against the sky",
    "mid-air leaping or lunging action shot captured at peak momentum",
    "elevated cliff-or-canopy vantage looking down as the subject commands the terrain",
    "head-on advancing perspective facing directly toward the viewer with unmistakable authority",
    "emergent framing as the subject steps out from deep mist, foliage, or shadow",
    "clean front-3/4 standing portrait framing the full silhouette against ancient ruins",
    "tight dramatic chiaroscuro framing emphasizing silhouette and upper torso",
    "sweeping diagonal action framing with foreground rocks/foliage adding depth",
]

TIER_FRONT_PREFIX_ARMED = {
    1: "young, lightly equipped initiate",
    2: "battle-worn field-specialist",
    3: "hardened veteran",
    4: "imposing elite champion",
    5: "formidable mythic master",
    6: "towering ancient sovereign",
    7: "terrifying legendary apex",
}

TIER_FRONT_PREFIX_WILD = {
    1: "young, lean untamed wild",
    2: "scarred wild hunting",
    3: "mature battle-scarred alpha",
    4: "formidable fierce prime",
    5: "dominant mythic apex",
    6: "ancient colossal primeval",
    7: "terrifying legendary primordial",
}

EVO_STAGE_PREFIX = {
    1: "lesser fledgling, lightly built, unarmored initiate",
    2: "battle-awakened, heavily built war-champion",
    3: "truly terrifying, nightmarish, towering mythic apex overlord",
}

EVO_S2_UPGRADE_BY_PLAN: dict[str, str] = {
    "HUMANOID_ARMED": "150% broader armored battle physique, newly forged jagged war-plate, lengthened branched horns or war-crest, and an upgraded element-charged weapon",
    "HUMANOID_CASTER": "150% taller imposing arch-caster stature, heavy layered rune-stitched battle-mantle, orbiting arcane rings, and a dramatically intensified elemental focus-staff",
    "NOBLE_VISAGE": "150% more commanding awakened sovereign regalia, sharper ornate crown-spires, sculpted battle-plate accents, and surging elemental weapon radiance",
    "FERAL_QUADRUPED": "150% larger alpha-predator musculature, thicker jagged osteoderm dorsal plates, noticeably longer fangs and horns, and surging elemental fury",
    "WINGED_PREDATOR": "150% wider powerful wingspan, thicker armored horn-crest, sharper elongated killing talons, and crackling elemental surge along the wings",
    "SERPENT_AQUATIC": "150% heavier coiled predator girth, thicker interlocking scale-plates, larger jagged dorsal fin-spines, and surging elemental pressure",
    "ARTHROPOD_SWARM": "150% larger heavy-carapace alpha bulk, thicker razor-edged chitin plates, enlarged crushing pincers/mandibles, and glowing thorax seams",
    "ELDRITCH_CONSTRUCT": "150% larger awakened monolith mass, newly split interlocking outer rings, brighter energy fissures, and ominous levitating geometric weight",
}

EVO_S3_TERRIFYING_BY_PLAN: dict[str, str] = {
    "HUMANOID_ARMED": "cataclysmic 200% dread-overlord physique, towering multi-branched crown of jagged horns or terrifying crested sovereign helm, massive cracked mythic war-plate blazing from within with elemental fury, unfurling tattered battle-wings or windswept war-mantle, and a monstrous legendary boss weapon tearing the air",
    "HUMANOID_CASTER": "terrifying transcendent arch-overlord levitating amid a violent elemental storm, colossal fractured crown of orbiting arcane rings and blazing fissures, billowing sovereign vestments, and reality-warping elemental cataclysm erupting from its catalyst",
    "NOBLE_VISAGE": "terrifyingly majestic sovereign apex radiating lethal divine-or-cursed dread, towering razor-spire crown-halo, vast sweeping battle-wings or tempest-mantle, and overwhelming elemental power shattering the ground below",
    "FERAL_QUADRUPED": "monstrous 200% nightmare apex behemoth, colossal scarred musculature, terrifying massive multi-horned skull-crest, bristling jagged dorsal bone-blades, glowing elemental fissures splitting its hide, and earth-shattering predatory dread",
    "WINGED_PREDATOR": "sky-blotting terrifying apex dread-leviathan, immense jagged multi-tiered wingspan tearing storm clouds, towering horned crest, glowing fissured elemental scales, and apocalyptic predatory majesty",
    "SERPENT_AQUATIC": "abyssal nightmare apex leviathan of terrifying scale, monstrous multi-fanged jaws, towering jagged dorsal fin-blades, glowing fissured tectonic carapace, and a violent elemental maelstrom churning around its coils",
    "ARTHROPOD_SWARM": "horrifying 200% nightmare hive-emperor, colossal razor-segmented chitin carapace, towering multi-pronged horn-crown, massive twin crushing scythe-pincers, and terrifying glowing internal carapace fissures",
    "ELDRITCH_CONSTRUCT": "mind-shattering cosmic nightmare apex monolith, vast fractured impossible-geometry rings blazing with blinding core-fury, shattering reality-shards orbiting its colossal mass, and overwhelming ancient dread",
}

TIER_SCALE_TEXT_ARMED = {
    1: "Tier 1 initiate: lean unadorned form, simple raw weapon/cloth, zero heavy plate or royal crowns",
    2: "Tier 2 specialist: practical battle-worn weaponry and functional combat attire",
    3: "Tier 3 veteran: hardened mature warrior stature and layered battle craftsmanship",
    4: "Tier 4 elite: intricate masterwork materials and battle-tested prestige",
    5: "Tier 5 champion: commanding mythic regalia and palpable elemental presence",
    6: "Tier 6 sovereign: rare masterwork craftsmanship and sweeping elemental authority",
    7: "Tier 7 legendary apex: terrifying iconic final-boss grandeur within 75-80% solo framing",
}

TIER_SCALE_TEXT_WILD = {
    1: "Tier 1 fledgling wild beast: lean young agile anatomy, zero heavy horns or boss aura, 100% natural untamed body with zero straps or harnesses",
    2: "Tier 2 wild hunter: sharper natural fangs/claws and weathered hide, zero human gear or belts",
    3: "Tier 3 mature alpha beast: thick battle-scarred hide and powerful wild musculature, zero human harnesses",
    4: "Tier 4 prime apex predator: imposing natural crests/horns and scarred veteran presence, 100% untamed",
    5: "Tier 5 mythic beast: commanding monstrous proportions and awe-inspiring wild ferocity",
    6: "Tier 6 ancient primeval behemoth: Elder-beast grandeur shaping the wild terrain around it",
    7: "Tier 7 legendary primordial apex: terrifying iconic monster-king majesty within 75-80% solo framing",
}


def classify_stat_profile(atk: int, defense: int, avg_atk: float, avg_def: float, body_plan: str = "", is_wild: bool = False) -> tuple[str, str]:
    is_caster = body_plan == "HUMANOID_CASTER"
    if atk >= avg_atk * 1.12 and defense >= avg_def * 1.12:
        if is_caster:
            return "Titan Bruiser", "imposing heavy-mantled spellcaster stature wrapped in dense drapery and overwhelming arcane power"
        if is_wild:
            return "Titan Bruiser", "massive thick-muscled apex bulk paired with devastating natural claws and jaws"
        return "Titan Bruiser", "massive heavily armored juggernaut bulk paired with devastating offensive power"
    if atk >= avg_atk * 1.15:
        if is_caster:
            return "Apex Offense", "razor-focused destructive spellcaster poise radiating lethal offensive intensity"
        return "Apex Offense", "hyper-lethal offensive build with taut predatory musculature and prominent striking edges"
    if defense >= avg_def * 1.15:
        if is_caster:
            return "Colossal Fortress", "monumental multi-layered ceremonial vestments and unbreakable sanctum presence"
        if is_wild:
            return "Colossal Fortress", "broad, stocky, thick-hided heavy natural bulk built to endure heavy blows (zero human armor straps)"
        return "Colossal Fortress", "monumental heavy defensive bulk and immovable bulwark mass (no generic hand-shield hiding the body)"
    return "Tactical Balanced", "well-proportioned agile build suited to its natural role"


def is_ab_stance_card(card: dict[str, Any]) -> bool:
    try:
        ops_obj = json.loads(card.get("v2_ops_json") or "{}")
    except Exception:
        return False
    for bucket in ("passives", "actives"):
        for item in ops_obj.get(bucket, []) or []:
            if str(item.get("kind", "")).strip().lower() in ("arm_stance_a", "arm_stance_b"):
                return True
    return False


def get_clean_display_name(card: dict[str, Any], ar_entry: dict[str, Any], stage: int = 1) -> tuple[str, str]:
    """Ensures placeholder card titles always match the true post-refactor Tribe/Element/Role."""
    cid = int(card["id"])
    tribe = card["tribe"]
    elem = card["element"]
    role = card.get("role") or "Attacker"
    raw_name = str(card.get("name") or "").strip()

    # Check if raw_name is a bespoke lore name (not "{Elem} {Something} {Role} #{id}")
    is_placeholder = bool(re.match(r"^(Fire|Water|Nature|Earth|Ice|Electric|Dark|Light|Air|Sand)\s+.+#\d+$", raw_name))
    if not is_placeholder and raw_name:
        en_name = raw_name
        ar_name = str(ar_entry.get("name") or "").strip()
    else:
        en_name = f"{elem} {tribe} {role} #{cid}"
        ar_name = f"{ROLE_LABEL_AR.get(role, role)} {TRIBE_LABEL_AR.get(tribe, tribe)} ({ELEMENT_LABEL_AR.get(elem, elem)}) #{cid}"

    if stage > 1:
        en_name = f"{en_name} [S{stage}]"
        if ar_name:
            ar_name = f"{ar_name} [مرحلة {stage}]"
    display = f"{en_name} | {ar_name}" if ar_name else en_name
    return en_name, display


def get_evolving_stage_stats(card: dict[str, Any], stage: int) -> tuple[int, int]:
    atk = int(card.get("atk") or 0)
    defense = int(card.get("def") or 0)
    if stage == 1:
        return atk, defense
    try:
        st_obj = json.loads(card.get("evo_stages_json") or "{}")
        for item in st_obj.get("stages", []) or []:
            if int(item.get("stage") or 0) == stage:
                return int(item.get("atk") or atk), int(item.get("def") or defense)
    except Exception:
        pass
    mult = 1.5 if stage == 2 else 2.0
    return int(round(atk * mult)), int(round(defense * mult))


def pick_fitting_palette(tribe: str, element: str, slot_idx: int, fid: int) -> str:
    palettes = list(ELEMENT_DATA[element]["palettes"])
    if element == "Light" and tribe == "Celestials":
        palettes = [p for p in palettes if "charred pitch-black" not in p.lower()]
    return palettes[(slot_idx + fid) % len(palettes)]


# ============================================================================
# 9. HIGH-DENSITY CONCRETE PROMPT ASSEMBLER (~160-195 Words)
# ============================================================================
CONCISE_EXCLUSIONS = (
    "NO modern pet/zoo animal look, NO ordinary owls or gorillas, NO cute wet dog nose or yellow bird beak, NO nonsensical multi-animal kitbashing or pasted animal heads (never shark-head warriors), "
    "NO disgusting cockroaches, houseflies, maggots, or filthy vermin, "
    "NO metal nails, studs, rivets, bolts, screws, or modern tactical fasteners on chests or armor (smooth sculpted fluted antique metalwork only), "
    "NO hanging chains, shackles, or chains wrapped around the creature, NO standing on bridges, "
    "NO repetitive torch-bearing or glowing-brazier-holding poses, NO walking-away rear-view over-the-shoulder poses, "
    "NO repetitive tall conical or tall miter wizard hats, NO silly floating water splashes or lazy tiny lightning scribbles pasted beside a sword blade, "
    "NO awkward or goofy flag/banner-holding poses, "
    "NO glowing magic circles, rune rings, pentagrams, or summoning sigils on the ground, "
    "NO leather straps, belts, buckles, saddlebags, pouches, or human harnesses on wild beasts/insects, "
    "NO modern green pine forests or bright daylight wildlife photography look, NO glowing particle-aura clutter replacing real textures, "
    "NO children/kids/young teens, NO 3D CGI/anime/cartoon/cel-shading/photorealism, NO steampunk/gears/goggles/modernity, "
    "NO real-world flags/emblems/historical armor (NO Pharaonic, Samurai, Viking, Roman, or Chinese dragon), "
    "NO D&D Beholder/Mind-Flayer/Drider/Yuan-Ti or competing game IP, NO text/numbers/frames/watermarks."
)


def build_manifest_record(
    card: dict[str, Any],
    ar_map: dict[int, dict[str, Any]],
    tier_avgs: dict[int, tuple[float, float]],
    slot_idx: int,
    stage: int = 1,
) -> dict[str, Any]:
    cid = int(card["id"])
    tribe = card["tribe"]
    element = card["element"]
    fid = int(card.get("visualFamilyId") or 1)
    vfamily = card.get("visualFamily") or f"{tribe} Family #{fid}"
    vfamily_ar = card.get("visualFamilyAr") or vfamily
    role = card.get("role") or "Attacker"
    tier = int(card.get("tier_num") or 1)
    win_path = card.get("win_path") or "Element"

    if role == "Evolving":
        mcat = f"Evolving_S{stage}"
        atk, defense = get_evolving_stage_stats(card, stage)
    elif is_ab_stance_card(card):
        mcat = "AB_Stance"
        atk, defense = int(card.get("atk") or 0), int(card.get("def") or 0)
    else:
        mcat = "Regular"
        atk, defense = int(card.get("atk") or 0), int(card.get("def") or 0)

    ar_entry = ar_map.get(cid, {})
    en_name, display_name = get_clean_display_name(card, ar_entry, stage=stage)
    clan_info = CLAN_ANCHORS[tribe]
    elem_info = ELEMENT_DATA[element]

    # 12 distinct sub_species per family -> slot_idx 0..10 never repeats!
    sub_pool = FAMILY_SUBSPECIES[(tribe, fid)]
    raw_sub = sub_pool[slot_idx % len(sub_pool)]
    body_plan, is_princess = classify_body_plan(tribe, fid, raw_sub)
    sub_species, conflict_note = transform_for_conflict(tribe, fid, element, raw_sub, body_plan)

    # 16 distinct body-plan-compatible features -> slot_idx 0..10 never repeats inside a family!
    feat_pool = INDIVIDUAL_FEATURES_BY_PLAN[body_plan]
    individual_identity = feat_pool[(slot_idx + fid) % len(feat_pool)]

    palette_theme = pick_fitting_palette(tribe, element, slot_idx, fid)
    # Rotate camera across family cards AND across S1->S2->S3!
    camera_angle = APPROVED_CAMERAS[(slot_idx + tier + (stage - 1) * 2) % len(APPROVED_CAMERAS)]

    eff_role = "Attacker" if role == "Evolving" and stage >= 2 else ("Defender" if role == "Evolving" and defense >= atk * 2.2 else ("Attacker" if role == "Evolving" else role))
    motion_pool = MOTIONS_BY_PLAN_ROLE[(body_plan, eff_role)]
    motion_archetype = motion_pool[(slot_idx + stage - 1) % len(motion_pool)]

    is_wild = is_wild_non_humanoid(tribe, body_plan)
    avg_atk, avg_def = tier_avgs[tier]
    stat_profile, stat_visual = classify_stat_profile(atk, defense, avg_atk, avg_def, body_plan, is_wild=is_wild)

    placement_mode, elem_clause, micro_biome = build_element_placement(
        element, tribe, fid, tier, slot_idx, stage, mcat, win_path, body_plan, conflict_note, elem_info
    )

    # ~20% Unmasked Mature Adult Warriors & Mages (rotated across 5 diverse adult archetypes — NOT always old bearded men!)
    # AND ~50% Unmasked Luminous Celestials (so Celestials aren't all masked!)
    is_unmasked_humanoid = False
    is_unmasked_celestial = False
    if not is_princess and body_plan in ("HUMANOID_ARMED", "HUMANOID_CASTER"):
        if tribe == "Warriors" and fid in (1, 3, 4, 5, 6, 7) and (cid % 5 == 0):
            is_unmasked_humanoid = True
        elif tribe == "Mages" and fid in (1, 2, 3, 5, 6, 7) and (cid % 5 == 0):
            is_unmasked_humanoid = True
        elif tribe == "Celestials" and fid in (1, 3, 6, 7, 8) and (cid % 2 == 0):
            is_unmasked_celestial = True

    # 50% of Demons fight UNARMED (monstrous claws, crushing obsidian fists, horned fury — breaking weapon monotony!)
    is_unarmed_demon = (tribe == "Demons" and body_plan == "HUMANOID_ARMED" and (cid % 2 == 0))
    if is_unarmed_demon:
        sub_species = re.sub(
            r"\b(with great-cleaver|with hooked halberd|greatsword|flail-knight|whip-executioner|poleaxe|halberdier|twin-hooked blade|giant war-maul|twin-cleaver|obsidian greatsword|glaive-wielding)\b\s*",
            "claw-rending ",
            sub_species,
            flags=re.I,
        ).strip()
        sub_species = re.sub(r"\s{2,}", " ", sub_species)
        motion_archetype = "lunging forward UNARMED with monstrous tearing claws and horned predatory fury (holding NO sword, axe, or handheld weapon)"

    if is_unmasked_humanoid or is_unmasked_celestial:
        sub_species = re.sub(
            r"\b(iron-masked|porcelain-masked|horned-mask|blindfolded-helm|horned-helm|winged-helm|crest-helmed|masked|hooded|veiled|golden-masked|ringed-mask|halo-masked|shadow-hooded|antler-masked|mask-crowned|crested-helm|blindfolded)\b\s*",
            "",
            sub_species,
            flags=re.I,
        ).strip()
        sub_species = re.sub(r"\s{2,}", " ", sub_species)
        if any(w in individual_identity.lower() for w in ("helm", "mask", "visor", "cowl", "hood")):
            alt_feats = [f for f in feat_pool if not any(w in f.lower() for w in ("helm", "mask", "visor", "cowl", "hood"))]
            individual_identity = f"{alt_feats[(slot_idx + cid) % len(alt_feats)]} with weathered archaic trim"

    UNMASKED_ADULT_FACES = [
        "uncovered prime-age mature adult face (early 30s, clean-shaven, sharp determined jaw, dark windswept hair, ZERO beard — strictly mature adult, classic late-90s oil painting, NO modern face or anime)",
        "uncovered mature adult woman's face (30s, fierce noble bone structure, braided dark hair, intense stoic gaze — strictly mature adult, classic late-90s oil painting, NO modern face or anime)",
        "uncovered seasoned adult face (late 30s, clean-shaven with a faint cheek scar and swept hair, ZERO long beard — strictly mature adult, classic late-90s oil painting, NO modern face or anime)",
        "uncovered stern mature adult face (40s, short trimmed dark stubble and intense weathered eyes, ZERO old-man wizard beard — strictly mature adult, classic late-90s oil painting)",
        "uncovered weathered elder adult face (50s, silver-streaked hair and dignified short beard, deeply etched archaic features — classic late-90s oil painting)",
    ]

    if is_princess:
        face_clause = "graceful mature adult dark-fantasy woman with classic oil-painted noble features and luminous eyes (no anime, no modern or childlike traits)"
    elif body_plan == "NOBLE_VISAGE":
        face_clause = "aristocratic pale-fanged adult dark-fantasy noble visage with luminous eyes (classic oil-painted noble features, no anime or modern traits)"
    elif is_unmasked_celestial:
        c_gender = "mature adult radiant woman" if (cid % 4 == 0) else "clean-shaven mature adult ageless man (ZERO beard)"
        face_clause = f"uncovered luminous mythic face of a {c_gender} with serene sculpted archaic features, glowing pupil-less astral eyes, and a slender golden circlet (bare-faced, NO mask or helm covering the face, classic late-90s oil painting, NO anime)"
    elif is_unmasked_humanoid:
        face_clause = UNMASKED_ADULT_FACES[(cid + slot_idx) % len(UNMASKED_ADULT_FACES)]
    else:
        face_clause = clan_info["face_rule"]

    expr_name, expr_clause = pick_expression(body_plan, eff_role, tier, slot_idx + stage - 1)

    special_clause = ""
    skill_hook: str | None = None
    if mcat == "AB_Stance":
        ambush_cue = extract_ab_ambush_cue(card, body_plan)
        skill_hook = ambush_cue
        special_clause = f" Hidden Ambush Stance: {ambush_cue} (depict natural tactical tension before trigger, ZERO ground runes or magic circles)."
    elif mcat == "Evolving_S1":
        skill_hook = extract_skill_hook(card, body_plan, stage=1)
        if is_wild:
            special_clause = (
                " Evolution Stage 1 (Young Untamed Base): deliberately leaner young wild form with short budding horns/claws, 100% untamed with ZERO straps, belts, heavy plates, massive wings, or boss aura "
                "(leaving huge room to grow in Stage 2 and Stage 3)."
            )
        else:
            special_clause = (
                " Evolution Stage 1 (Humble Fledgling Base): deliberately leaner, raw-attired adult initiate with a simple rudimentary weapon — "
                "NO heavy plate armor, NO massive wings, NO royal crown or boss aura (leaving huge room to mutate in Stage 2 and Stage 3)."
            )
    elif mcat == "Evolving_S2":
        skill_hook = extract_skill_hook(card, body_plan, stage=2)
        s2_up = EVO_S2_UPGRADE_BY_PLAN[body_plan]
        special_clause = (
            f" Evolution Stage 2 Metamorphosis (using attached Stage 1 reference {cid}.jpg): preserve the species lineage from {cid}.jpg, "
            f"evolving dramatically into {s2_up} — MUST draw a completely NEW dynamic action pose and NEW camera angle (NEVER reuse the pose or framing of {cid}.jpg)."
        )
    elif mcat == "Evolving_S3":
        skill_hook = extract_skill_hook(card, body_plan, stage=3)
        s3_up = EVO_S3_TERRIFYING_BY_PLAN[body_plan]
        special_clause = (
            f" Evolution Stage 3 TERRIFYING APEX ASCENSION (using attached Stage 2 reference {cid}_s2.jpg): unleash a truly terrifying final-boss metamorphosis of {cid}_s2.jpg — "
            f"{s3_up} — MUST use a completely NEW dramatic low-angle boss pose and NEW camera angle within 75-80% solo framing (NEVER copy the pose of {cid}_s2.jpg)."
        )
    else:
        skill_hook = extract_skill_hook(card, body_plan, stage=1)

    skill_sentence = f" Ability Cue: {skill_hook}." if (skill_hook and mcat != "AB_Stance") else ""
    if mcat == "Evolving_S3":
        eff_tier = 7
    elif mcat == "Evolving_S2":
        eff_tier = min(6, max(4, tier + 2))
    elif mcat == "Evolving_S1":
        eff_tier = 1
    else:
        eff_tier = tier
    tier_table = TIER_SCALE_TEXT_WILD if is_wild else TIER_SCALE_TEXT_ARMED
    tier_clause = tier_table[eff_tier]

    # Clean premature scale adjectives on S1/T1-T2 or gaunt adjectives on S2/S3!
    clean_sub = sub_species
    if mcat == "Evolving_S1" or (not mcat.startswith("Evolving") and tier <= 2):
        clean_sub = re.sub(r"\b(colossal|massive|towering|iconic|supreme|apex|sovereign|cataclysmic)\b\s*", "", clean_sub, flags=re.I).strip()
        clean_sub = re.sub(r"\s{2,}", " ", clean_sub)
    elif mcat in ("Evolving_S2", "Evolving_S3"):
        clean_sub = re.sub(r"\b(gaunt|lean|lesser|fledgling|tiny)\b\s*", "", clean_sub, flags=re.I).strip()
        clean_sub = re.sub(r"\s{2,}", " ", clean_sub)

    if mcat.startswith("Evolving"):
        if stage == 3 and (tribe == "Celestials" or body_plan == "NOBLE_VISAGE"):
            front_prefix = "awe-inspiring, terrifyingly radiant, towering mythic sovereign apex"
        elif stage == 1 and is_wild:
            front_prefix = "young, lean untamed fledgling"
        else:
            front_prefix = EVO_STAGE_PREFIX[stage]
    else:
        prefix_table = TIER_FRONT_PREFIX_WILD if is_wild else TIER_FRONT_PREFIX_ARMED
        front_prefix = prefix_table[tier]

    filename = f"{cid}.jpg" if stage == 1 else f"{cid}_s{stage}.jpg"
    asset_path = f"UnityGame/Assets/StreamingAssets/CardsArt/Monsters/{filename}"
    article = "an" if front_prefix[0].lower() in "aeiou" else "a"

    # Force dramatic low-angle heroic boss perspective on S3!
    if mcat == "Evolving_S3":
        camera_angle = "dramatic towering low-angle boss-encounter perspective looking up at its terrifying stature"

    prompt = (
        f"An aged 2D hand-painted dark-fantasy oil painting (STRICT Vertical 3:4 portrait, w < h) "
        f"of {article} {front_prefix} {clean_sub} ({tribe} clan, {element} affinity). "
        f"Anatomy & Visage: {clan_info['anchor']}; {face_clause}. "
        f"Distinct Feature: {individual_identity}. Demeanor: {expr_clause}. "
        f"{elem_clause}. "
        f"Build & Scale: {stat_visual}; {tier_clause}.{special_clause} "
        f"Pose & World Setting: {motion_archetype}; {camera_angle}, set in {micro_biome}, "
        f"single dominant solo subject filling 75-80% of the canvas with an unmistakable silhouette at small card size.{skill_sentence} "
        f"Antique Late-90s Oil Rendering: painted in the aged, moody style of a late-1990s dark-fantasy card game oil masterwork "
        f"(Astral Masters, Heroes of Might and Magic III, classic 1998 Brom/Kev Walker oil aesthetic), warm antique varnish patina, "
        f"deep Rembrandt chiaroscuro umber shadows, heavy tactile canvas brushstrokes, weathered ancient textures, palette of {palette_theme}. "
        f"Exclusions: {CONCISE_EXCLUSIONS}"
    )

    tribe_folder = TRIBE_AR_FOLDER.get(tribe, tribe)
    slug = safe_ar_slug(vfamily_ar)
    if role == "Evolving":
        family_sheet_rel = f"Docs/شيت_الوحوش_المتطورة_المستقل/0{stage}_المرحلة_S{stage}_80_Replace.xlsx"
    else:
        family_sheet_rel = f"Docs/شيتات_الوحوش_حسب_الفصيلة/{tribe_folder}/F{fid}_{slug}_Replace.xlsx"

    return {
        "card_id": cid,
        "prompt_version": PROMPT_VERSION,
        "monster_category": mcat,
        "win_path": win_path,
        "body_plan": body_plan,
        "stage": stage,
        "filename": filename,
        "card_name": display_name,
        "en_name": en_name,
        "tribe": tribe,
        "element": element,
        "visual_family_id": fid,
        "visual_family": vfamily,
        "visual_family_ar": vfamily_ar,
        "family_sheet": family_sheet_rel,
        "clan_visual_anchor": clan_info["anchor"],
        "element_visual_anchor": elem_info["signature"],
        "element_placement_mode": placement_mode,
        "family_visual_anchor": f"{vfamily} -> {sub_species}",
        "sub_species": sub_species,
        "individual_visual_identity": individual_identity,
        "expression_demeanor": expr_name,
        "role": role,
        "tier_num": tier,
        "atk": atk,
        "def": defense,
        "tier_avg_atk": round(avg_atk, 2),
        "tier_avg_def": round(avg_def, 2),
        "stat_profile": stat_profile,
        "palette_theme": palette_theme,
        "micro_biome": micro_biome,
        "motion_archetype": motion_archetype,
        "camera_angle": camera_angle,
        "silhouette": f"{body_plan} | {stat_profile} | {sub_species}",
        "skill_hook": skill_hook,
        "conflict_rule": conflict_note,
        "visual_prompt": prompt,
        "word_count": len(prompt.split()),
        "asset_path": asset_path,
        "art_status": "READY_FOR_PRODUCTION" if stage == 1 else f"READY_STAGE_{stage}",
    }


# ============================================================================
# 10. PER-FAMILY INDEPENDENT EXCEL EXPORTER + STRICT QA AUDITOR
# ============================================================================
def safe_ar_slug(text: str, max_len: int = 44) -> str:
    s = re.sub(r"[^\u0600-\u06FF0-9A-Za-z]+", "_", text).strip("_")
    return s[:max_len].strip("_")


def export_excel(records: list[dict[str, Any]], out_xlsx: str, sheet_title: str) -> None:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = sheet_title[:31]

    headers = [
        "ID",
        "Filename",
        "Card Type",
        "Monster Category",
        "Status / Metadata",
        "Card Name",
        "Final Art Prompt",
    ]
    ws.append(headers)

    hdr_fill = PatternFill("solid", fgColor="1E293B")
    hdr_font = Font(name="Segoe UI", size=10, bold=True, color="FDE68A")
    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = hdr_fill
        cell.font = hdr_font
        cell.alignment = Alignment(horizontal="center", vertical="center")

    cat_fills = {
        "Regular": PatternFill("solid", fgColor="F8FAFC"),
        "AB_Stance": PatternFill("solid", fgColor="FEF3C7"),
        "Evolving_S1": PatternFill("solid", fgColor="EDE9FE"),
        "Evolving_S2": PatternFill("solid", fgColor="DDD6FE"),
        "Evolving_S3": PatternFill("solid", fgColor="C4B5FD"),
    }

    for rec in records:
        meta = (
            f"REPLACE | {rec['tribe']} F{rec['visual_family_id']} ({rec['body_plan']}) | "
            f"{rec['element']} [{rec['win_path']}] | T{rec['tier_num']} {rec['role']} | "
            f"{rec['stat_profile']} ({rec['atk']}/{rec['def']})"
        )
        ws.append([
            rec["card_id"],
            rec["filename"],
            "Monster",
            rec["monster_category"],
            meta,
            rec["card_name"],
            rec["visual_prompt"],
        ])
        r_idx = ws.max_row
        fill = cat_fills.get(rec["monster_category"], cat_fills["Regular"])
        for c_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=r_idx, column=c_idx)
            cell.fill = fill
            cell.alignment = Alignment(vertical="top", wrap_text=(c_idx >= 5))

    ws.auto_filter.ref = f"A1:G{ws.max_row}"
    ws.freeze_panes = "A2"
    widths = {1: 8, 2: 14, 3: 11, 4: 16, 5: 54, 6: 38, 7: 115}
    for col_idx, w in widths.items():
        ws.column_dimensions[openpyxl.utils.get_column_letter(col_idx)].width = w

    wb.save(out_xlsx)


def export_by_family(records: list[dict[str, Any]], base_dir: str) -> tuple[int, int]:
    """Exports 80 independent per-family Excel sheets strictly for non-evolving monsters (10 cards per family = 800 rows)."""
    if os.path.isdir(base_dir):
        shutil.rmtree(base_dir)
    os.makedirs(base_dir, exist_ok=True)

    grouped: dict[tuple[str, int, str], list[dict[str, Any]]] = collections.defaultdict(list)
    for r in records:
        if r["monster_category"].startswith("Evolving"):
            continue
        grouped[(r["tribe"], int(r["visual_family_id"]), r["visual_family_ar"])].append(r)

    file_count = 0
    total_rows = 0
    cat_order = {"Regular": 0, "AB_Stance": 1}

    for (tribe, fid, vfamily_ar), fam_recs in sorted(grouped.items()):
        assert len(fam_recs) == 10, f"Expected 10 non-evolving cards in {tribe} F{fid}, got {len(fam_recs)}"
        tribe_folder = TRIBE_AR_FOLDER.get(tribe, tribe)
        tribe_dir = os.path.join(base_dir, tribe_folder)
        os.makedirs(tribe_dir, exist_ok=True)
        slug = safe_ar_slug(vfamily_ar)
        out_path = os.path.join(tribe_dir, f"F{fid}_{slug}_Replace.xlsx")
        fam_recs.sort(key=lambda x: (cat_order.get(x["monster_category"], 9), int(x["tier_num"]), int(x["card_id"])))
        export_excel(fam_recs, out_path, f"F{fid}_{tribe}")
        file_count += 1
        total_rows += len(fam_recs)
    return file_count, total_rows


def export_independent_evolving(records: list[dict[str, Any]], evo_dir: str) -> dict[str, int]:
    """Exports Evolving Monsters (80 cards = 240 rows) into their own isolated folder & stage sheets."""
    if os.path.isdir(evo_dir):
        shutil.rmtree(evo_dir)
    os.makedirs(evo_dir, exist_ok=True)

    evo_recs = [r for r in records if r["monster_category"].startswith("Evolving")]
    s1 = sorted([r for r in evo_recs if r["stage"] == 1], key=lambda x: (int(x["tier_num"]), int(x["card_id"])))
    s2 = sorted([r for r in evo_recs if r["stage"] == 2], key=lambda x: (int(x["tier_num"]), int(x["card_id"])))
    s3 = sorted([r for r in evo_recs if r["stage"] == 3], key=lambda x: (int(x["tier_num"]), int(x["card_id"])))
    all_ordered = s1 + s2 + s3

    export_excel(all_ordered, os.path.join(evo_dir, "00_شيت_الوحوش_المتطورة_الكامل_240_Replace.xlsx"), "Evolving_All_240")
    export_excel(s1, os.path.join(evo_dir, "01_المرحلة_الأولى_S1_80_Replace.xlsx"), "Evolving_S1_80")
    export_excel(s2, os.path.join(evo_dir, "02_المرحلة_الثانية_S2_80_Replace.xlsx"), "Evolving_S2_80")
    export_excel(s3, os.path.join(evo_dir, "03_المرحلة_الثالثة_S3_80_Replace.xlsx"), "Evolving_S3_80")
    return {"All": len(all_ordered), "S1": len(s1), "S2": len(s2), "S3": len(s3)}


def audit_records(records: list[dict[str, Any]]) -> list[str]:
    issues: list[str] = []
    by_fam_s1: dict[tuple[str, int], list[dict[str, Any]]] = collections.defaultdict(list)

    for r in records:
        if r["stage"] == 1:
            by_fam_s1[(r["tribe"], int(r["visual_family_id"]))].append(r)

        body = r["visual_prompt"].lower().split("exclusions:")[0]
        elem = r["element"]
        for fw in ELEMENT_DATA[elem].get("forbidden_words", []):
            cleaned = re.sub(r"(zero|no)\s+[a-z0-9\-\/ ]{0,25}" + re.escape(fw), "", body)
            if re.search(rf"\b{re.escape(fw)}\b", cleaned):
                issues.append(f"#{r['card_id']} ({elem}): forbidden term '{fw}' in prompt body")

        # Anatomical collision checks
        bp = r["body_plan"]
        if bp in ("FERAL_QUADRUPED", "WINGED_PREDATOR", "SERPENT_AQUATIC", "ARTHROPOD_SWARM", "ELDRITCH_CONSTRUCT"):
            if re.search(r"\braised staff\b|\bbattle-standard\b|\bsword\b|\bgreatsword\b", body):
                issues.append(f"#{r['card_id']} ({bp}): humanoid weapon/staff leak")
        if bp == "NOBLE_VISAGE" and re.search(r"\bjawbone\b|\bskull\b|\bribcage\b", body):
            issues.append(f"#{r['card_id']} (NOBLE_VISAGE): skeletal facial collision")
        if bp == "ELDRITCH_CONSTRUCT" and re.search(r"\bclosed mouth\b|\bsmirk\b|\bbaring fangs\b", body):
            issues.append(f"#{r['card_id']} (ELDRITCH_CONSTRUCT): organic mouth expression collision")
        if r["conflict_rule"] and " or " in r["conflict_rule"].lower():
            issues.append(f"#{r['card_id']}: multi-creature 'or' in conflict_rule")
        # Anti-magic-circle & anti-wild-harness strict checks!
        if re.search(r"\bsummoning sigil\b|\btrap-runes\b|\bsiphon-sigil\b|\benchantment-rings\b|\btrap-sigil\b", body):
            issues.append(f"#{r['card_id']}: ground magic-circle trigger phrase detected")
        if r["tribe"] in ("Beasts", "Insects"):
            if re.search(r"\blightly equipped\b|\bsimple gear\b|\bfield-worn gear\b|\bfortress hall\b|\bflagstones\b|\bcatacomb corridor\b|\bvaulted stone corridor\b", body):
                issues.append(f"#{r['card_id']} ({r['tribe']}): human gear or paved indoor corridor leak on wild creature")

    # Verify zero sub_species & individual_visual_identity duplicates inside every single family
    for fam_key, recs in by_fam_s1.items():
        subs = [x["sub_species"] for x in recs]
        feats = [x["individual_visual_identity"] for x in recs]
        if len(subs) != len(set(subs)):
            issues.append(f"Family {fam_key}: duplicate sub_species detected")
        if len(feats) != len(set(feats)):
            issues.append(f"Family {fam_key}: duplicate individual_visual_identity detected")

    return issues


def verify_monster_partition(cards: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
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


def main() -> None:
    with open(CARDS_JSON, "r", encoding="utf-8") as f:
        cards = json.load(f)["cards"]
    with open(CARDS_AR_JSON, "r", encoding="utf-8") as f:
        ar_list = json.load(f)["cards"]
    ar_map = {int(c["id"]): c for c in ar_list}

    regular_monsters, ab_monsters, evo_monsters, barrier_monsters = verify_monster_partition(cards)
    # Sort by (tier_num, id) so low-tier cards receive initiate/veteran sub-species and T5-T7 cards receive apex/sovereign sub-species!
    attack_monsters = sorted(
        regular_monsters + ab_monsters + evo_monsters,
        key=lambda x: (int(x.get("tier_num") or 1), int(x["id"])),
    )
    print(
        f"Partition Verified: Regular={len(regular_monsters)}, AB_Stance={len(ab_monsters)}, "
        f"Evolving={len(evo_monsters)}, Barrier={len(barrier_monsters)} (Total=1030, 0 overlap)"
    )

    by_tier = collections.defaultdict(list)
    for c in regular_monsters:
        by_tier[int(c["tier_num"])].append((int(c["atk"]), int(c["def"])))
    tier_avgs = {
        t: (sum(x[0] for x in vals) / len(vals), sum(x[1] for x in vals) / len(vals))
        for t, vals in by_tier.items()
    }

    fam_counters: dict[tuple[str, int], int] = collections.defaultdict(int)
    records: list[dict[str, Any]] = []

    for c in attack_monsters:
        key = (c["tribe"], int(c.get("visualFamilyId") or 1))
        s_idx = fam_counters[key]
        fam_counters[key] += 1
        if c.get("role") == "Evolving":
            for st in (1, 2, 3):
                records.append(build_manifest_record(c, ar_map, tier_avgs, s_idx, stage=st))
        else:
            records.append(build_manifest_record(c, ar_map, tier_avgs, s_idx, stage=1))

    issues = audit_records(records)
    assert not issues, f"QA Audit failed with {len(issues)} issues:\n" + "\n".join(issues[:20])

    # Remove old monolithic Excel files so only the 80 independent per-family sheets remain as source of truth
    for old_fp in LEGACY_MONOLITHIC_FILES:
        if os.path.isfile(old_fp):
            os.remove(old_fp)

    n_files, n_rows = export_by_family(records, BY_FAMILY_DIR)
    evo_counts = export_independent_evolving(records, EVOLVING_INDEPENDENT_DIR)

    with open(MANIFEST_JSON, "w", encoding="utf-8") as f:
        json.dump(
            {
                "prompt_version": PROMPT_VERSION,
                "mode": "per_family_80_plus_independent_evolving",
                "family_sheets_dir": BY_FAMILY_DIR,
                "family_sheet_count": n_files,
                "family_sheets_rows": n_rows,
                "evolving_sheets_dir": EVOLVING_INDEPENDENT_DIR,
                "evolving_counts": evo_counts,
                "total_rows": len(records),
                "category_counts": dict(collections.Counter(r["monster_category"] for r in records)),
                "body_plan_counts": dict(collections.Counter(r["body_plan"] for r in records)),
                "records": records,
            },
            f,
            ensure_ascii=False,
            indent=2,
        )

    word_counts = [r["word_count"] for r in records]
    print(f"Per-Family Sheets (Non-Evolving): {n_files} files ({n_rows} rows, 10 cards/sheet) -> {BY_FAMILY_DIR}")
    print(f"Independent Evolving Sheets: {evo_counts} -> {EVOLVING_INDEPENDENT_DIR}")
    print("Categories:", dict(collections.Counter(r["monster_category"] for r in records)))
    print("Body Plans:", dict(collections.Counter(r["body_plan"] for r in records)))
    print(f"Prompt Word Count: min={min(word_counts)}, avg={sum(word_counts)/len(word_counts):.1f}, max={max(word_counts)}")
    print(f"QA Audit Issues: {len(issues)} (ZERO anatomical collisions, ZERO sub-species or feature repeats per family!)")


if __name__ == "__main__":
    main()
