# -*- coding: utf-8 -*-
"""
Monster Visual DNA Generator — Deck of Veils (V4.2)
Implements ART_STYLE_GUIDE.md (V4) + MONSTER_VISUAL_DNA_BIBLE.md (V2 Final Locked).

Generates:
  - Pilot 30 (--mode pilot): 30 carefully curated cards (+ S2/S3 showcase for evolving filter test)
    -> d:\\deck game\\Docs\\monster_visual_manifest_pilot30.json
    -> d:\\deck game\\Docs\\Monsters_Visual_DNA_Pilot30_Replace.xlsx
  - Full 880 (--mode full): All 880 attack monsters (730 Regular + 70 A/B Stance + 80 Evolving x3 = 1,040 rows)
    -> d:\\deck game\\Docs\\monster_visual_manifest.json
    -> d:\\deck game\\Docs\\Monsters_Visual_DNA_880_Replace.xlsx
"""

from __future__ import annotations

import argparse
import collections
import json
import os
import re
from typing import Any

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill

CARDS_JSON = r"d:\deck game\UnityGame\Assets\Resources\cards_10000.json"
CARDS_AR_JSON = r"d:\deck game\UnityGame\Assets\Resources\Data\cards_ar.json"
DOCS_DIR = r"d:\deck game\Docs"
PROMPT_VERSION = "v4.3"

# ============================================================================
# 1. CLAN VISUAL ANCHORS (10 Independent Clan DNA Definitions)
# ============================================================================
CLAN_ANCHORS: dict[str, dict[str, str]] = {
    "Beasts": {
        "anchor": "feral predatory beast anatomy with muscular wild-creature proportions, fantasy-transformed fangs, claws, horns, or osteoderm plates (zero humanoid face, never a plain zoo animal)",
        "face_rule": "savage predatory animalistic head with fierce glowing eyes and double-ridged jaws",
        "anti_overlap": "primal fleshy beast anatomy (distinct from celestial, skeletal, or cosmic-tentacle forms)",
    },
    "Warriors": {
        "anchor": "disciplined martial combatant proportions in forged dark-fantasy war-plate and strapped leather with heavy battle weaponry",
        "face_rule": "enclosed battle helm, carved metal war-mask, or deep shadowed hood with pupil-less glowing eyes",
        "anti_overlap": "original dark-fantasy armor only (no mage robes, no demonic horns, no real-world historical armor)",
    },
    "Insects": {
        "anchor": "fully articulated multi-segmented arthropod anatomy (head, thorax, abdomen), jointed chitinous limbs, antennae, compound eyes, and serrated mandibles",
        "face_rule": "inhuman multifaceted compound eyes and clicking serrated mandibles",
        "anti_overlap": "pure segmented insectoid silhouette (never humanoid-torso centaur/arachne hybrids)",
    },
    "Undead": {
        "anchor": "funerary death-bound anatomy of weathered bone, tattered burial shrouds, corroded grave-iron, or drifting spectral mist",
        "face_rule": "hollow glowing eye sockets, funerary iron mask, or corpse-pale unearthly visage",
        "anti_overlap": "crypt and tomb aesthetics only (no demonic horns, no Egyptian or Pharaonic motifs)",
    },
    "Mages": {
        "anchor": "arcane spellcaster silhouette draped in layered rune-embroidered ceremonial robes, wielding a staff, scepter, grimoire, or floating crystal focus",
        "face_rule": "deep shadowed cowl with pupil-less glowing eyes or enigmatic porcelain/metal arcane mask",
        "anti_overlap": "strictly robes and magical implements only (NEVER knight shields, battleaxes, or heavy infantry plate)",
    },
    "Demons": {
        "anchor": "asymmetric infernal fiend anatomy with twisted blackened horns, clawed hands or cloven limbs, cracked rugged hide, and heavy rusted torment-chains",
        "face_rule": "cruel horned infernal visage or weathered iron torture-mask with fierce glowing slit eyes",
        "anti_overlap": "infernal horn-and-chain silhouette (distinct from rock/wood Giants and tentacled Abyssals)",
    },
    "Celestials": {
        "anchor": "majestic symmetrical astral anatomy with sculpted ivory-gold or star-forged plates, feathered or radiant geometric wings, and floating astrolabe rings",
        "face_rule": "serene featureless celestial mask or luminous pupil-less eyes beneath an astral crown",
        "anti_overlap": "harmonious star-forged geometry and radiant symmetry (distinct from fleshy Beasts or infernal Demons)",
    },
    "Giants": {
        "anchor": "monumental broad-shouldered colossal mass with architectural weight, thick pillar-like limbs, and primal stone, ancient bark, or weathered bronze plating",
        "face_rule": "craggy primordial stone-hewn visage or ancient carved monolith helm",
        "anti_overlap": "primordial earth-shattering bulk (never infernal horns/chains of Demons)",
    },
    "Hybrids": {
        "anchor": "seamless organic anatomical fusion combining two or three distinct creature anatomies with natural transitional scales, fur, feathers, or chitin",
        "face_rule": "bestial-hybrid snarling visage or horned predatory helm-mask",
        "anti_overlap": "both fused anatomies clearly integrated organically (never a human with a pasted animal head; no D&D lookalikes)",
    },
    "Abyssals": {
        "anchor": "alien non-Euclidean eldritch anatomy of void-flesh, asymmetrical tendrils, fractured dimensional glass, or clustering cosmic eyes",
        "face_rule": "completely inhuman alien sensory organs, glowing rift-slits, or floating ocular geometry (zero humanoid face)",
        "anti_overlap": "alien dimensional-rift physiology (strictly original, never D&D Beholders or Mind-Flayers)",
    },
}

# ============================================================================
# 2. ELEMENT SIGNATURES (Non-Color) + 8 PALETTES + 8 MICRO-BIOMES
# ============================================================================
ELEMENT_DATA: dict[str, dict[str, Any]] = {
    "Fire": {
        "signature": "glowing thermal fissures, internal hearth-embers, scorched basalt/forged heat-cracks, and dry rising heat-distortion (100% dry, ZERO visible water or ice)",
        "palettes": [
            "Obsidian black & molten gold fissures",
            "Tarnished verdigris copper & warm forge-ember orange",
            "Cool silver ash & blinding white-gold furnace core",
            "Dark sulfur slate & searing blue-white dry thermal flame",
            "Charred ivory bone & incandescent amber sparks",
            "Hammered gunmetal steel & deep volcanic crimson embers",
            "Smoky olive-grey basalt & rare chartreuse sulfur-flame",
            "Blackened bronze cinder & deep wine-red thermal glow",
        ],
        "biomes": [
            "jagged basalt volcanic caldera rim",
            "crusted dry magma flats with glowing cracks",
            "ancient ruined obsidian forge hall",
            "windswept black ash desert under ember-streaked sky",
            "splitting basalt pillars venting dry furnace heat",
            "glowing sulfur-crusted cavern of dry thermal vents",
            "forged iron bridge spanning a molten chasm",
            "choking cinder-storm ridge under smoky twilight",
        ],
        "forbidden_words": ["water", "ocean", "sea foam", "rain", "ice", "frost", "snow", "glacier", "wet", "drenched"],
    },
    "Water": {
        "signature": "fluid hydraulic pressure, wet coral/shell plating, swirling liquid currents, and deep-sea bioluminescent moisture (ZERO red/orange fire or flames)",
        "palettes": [
            "Abyssal indigo & bioluminescent cyan-teal",
            "Storm-sea slate grey & crisp seafoam ivory",
            "Deep oceanic jade & warm iridescent pearl shell",
            "Dark marine teal & tarnished sunken-ship brass",
            "Midnight trench black & cold pale-mint bioluminescence",
            "Deep reef crimson-brown coral & clear turquoise water",
            "Moonlit silver-blue & drifting sea-mist grey",
            "Kelp olive-green & faint amber deep-sea lantern glow",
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
        "signature": "living organic growth of gnarled ancient bark, thorny vines, creeping moss, fungal caps, or drifting botanical spores",
        "palettes": [
            "Deep forest moss & luminous amber tree-sap",
            "Autumn rust copper & dark gnarled umber bark",
            "Venomous bog-green & pale bleached bone-thorns",
            "Nightshade charcoal bark & ghostly silver-white lichen",
            "Blood-crimson briar thorns & near-black pine needles",
            "Fungal golden ochre & eerie teal drifting spores",
            "Grey petrified wood & glowing emerald heartwood veins",
            "Swamp bronze-brown & sharp acidic lime venom accents",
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
        "signature": "interlocking stratified stone plates, raw granite/obsidian slabs, exposed metallic ore veins, and seismic rubble fractures",
        "palettes": [
            "Heavy granite grey & raw burnished copper ore veins",
            "Black ironstone & warm golden topaz crystal seams",
            "Deep canyon terracotta red-rock & dark grey basalt",
            "Weathered greenstone slate & muted antique gold inlays",
            "Chalky ivory limestone & oxidized bronze strata",
            "Matte pewter iron & smoky white quartz fissures",
            "Opaque malachite stone & dark charcoal shale",
            "Warm canyon ochre sandstone & razor-black obsidian shards",
        ],
        "biomes": [
            "yawning seismic fault-line chasm",
            "abandoned ancient crystal-veined mine cavern",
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
        "signature": "razor-sharp crystalline frost geometry, translucent frozen armor-glaze, jagged icicle ridges, and biting sub-zero sleet",
        "palettes": [
            "Translucent glacier cyan & crisp hoarfrost white",
            "Mirror-dark black ice & cold silver steel",
            "Arctic slate grey & pale gold twilight rim-light",
            "Deep frozen jade ice & swirling snow mist",
            "Midnight frost navy & bright electric ice-blue cracks",
            "Permafrost ivory bone & dull cold pewter metal",
            "Charcoal crag stone & faint teal polar-aurora sheen",
            "Hoarfrost ash-grey & rare frozen crimson-iron accents",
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
        "signature": "jagged branching lightning arcs, crackling ionized static filaments, magnetized floating metal/stone fragments, and ozone discharge",
        "palettes": [
            "Storm-cloud indigo & razor white-gold lightning arcs",
            "Dark gunmetal steel & high-voltage electric cyan",
            "Weathered bronze-copper & blinding ozone blue-white",
            "Black fulgurite glass & pale sulfur-yellow static",
            "Silver thundercloud grey & sharp teal plasma",
            "Charcoal bronze & rare amber-gold dry lightning",
            "Bleached ivory bone & crackling blue-white static",
            "Deep storm slate & radiant platinum-white flash",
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
        "signature": "condensed light-devouring shadows, drifting soot-black smoke tendrils, corroded night-iron, and grim curse-seals (NO cartoon purple)",
        "palettes": [
            "Pitch obsidian black & stark blood-seal crimson",
            "Funeral ash-black & pale spectral bone-ivory",
            "Midnight corroded iron & sickly pale spectral teal",
            "Charred velvet black & tarnished cold silver",
            "Total eclipse black & piercing cold amber eyes",
            "Deep soot umber & rusted cursed chain-iron",
            "Gloom slate grey & ghostly pale willow-green glow",
            "Smoky dark onyx & dull burnished dark bronze",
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
        "signature": "crisp prismatic light-refraction, searing pure white-gold radiance, clean geometric halos, and polished sun-forged surfaces",
        "palettes": [
            "Polished ivory marble & antique burnished gold",
            "Pure silver-white & pale glacial sapphire accents",
            "Warm dawn rose-bronze & luminous ivory sunbeams",
            "Translucent alabaster & radiant platinum-white",
            "Sun-bleached ash-bone & searing white solar flare",
            "Lustrous pearl ivory & deep antique sanctum emerald",
            "Aged celestial brass & cool sky-gold radiance",
            "Charred pitch-black & blinding white-hot eclipse halo",
        ],
        "biomes": [
            "sun-drenched ruined marble sanctum court",
            "celestial pillared gate suspended above sunlit clouds",
            "high alpine peak bathed in piercing dawn shafts",
            "ancient hall of angled light-reflecting monoliths",
            "ivory stone bridge spanning a radiant sky-chasm",
            "sacred broken arches pierced by blinding sunbeams",
            "glaring white salt-flat horizon under harsh sun",
            "ancient stone celestial observatory terrace",
        ],
        "forbidden_words": [],
    },
    "Air": {
        "signature": "visible spiraling wind-ribbons, windswept plumage or shredded banners, aerodynamic light-boned structure, and swirling cloud vortices",
        "palettes": [
            "Storm-cloud silver-grey & crisp white wind-streams",
            "Pale sky-teal & layered ivory falcon plumage",
            "Highland slate grey & wind-scoured antique bronze",
            "Dusk cloud ochre-gold & deep twilight indigo",
            "Mist white & cool pale-jade mountain breeze",
            "Thunderhead charcoal & pale diffused golden rays",
            "Wind-carved pale stone & muted ash-blue",
            "Windswept ivory linen & dark raptor-feather umber",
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
        "signature": "eroded living sand-grain texture, wind-scoured sandstone plates, fused desert fulgurite glass, and dry swirling dune particles (100% dry, ZERO ocean/water)",
        "palettes": [
            "Sun-baked dune gold & wind-scoured antique bronze",
            "Deep red-desert sandstone & blackened iron",
            "Sun-bleached bone ivory & pale white alkali sand",
            "Fused dark-green desert glass & warm ochre dust",
            "Dusk desert canyon crimson & rich earthy umber",
            "Dry volcanic black desert sand & bright hammered copper",
            "Sandstorm grey-buff & faint mirage-teal shimmer",
            "Fossilized stone grey & deep burnt sienna",
        ],
        "biomes": [
            "towering knife-edge dunes in a dry blinding sandstorm",
            "wind-eroded red sandstone canyon arches",
            "sinking funnel of living dry quicksand dunes",
            "half-buried nameless ancient desert ruins (zero Pharaonic motifs)",
            "glittering flat of lightning-fused desert glass",
            "barren expanse of dry black desert dunes",
            "bleak dune graveyard of colossal bleached ribs",
            "shadowed desert badlands gorge at dusk",
        ],
        "forbidden_words": ["ocean", "sea", "wave", "wet", "rain", "coral", "pharaoh", "pyramid", "egyptian", "hieroglyph"],
    },
}

# ============================================================================
# 3. 80 VISUAL FAMILIES SUB-SPECIES POOLS (Anti-Repetition Inside Each Family)
# ============================================================================
FAMILY_SUBSPECIES: dict[tuple[str, int], list[str]] = {
    ("Beasts", 1): ["dire ridge-backed wolf", "saber-fanged shadow panther", "horned bone-crested hyena", "armored tundra lynx", "six-eyed cave jackal", "spined iron-jawed hound", "maned war-lion beast", "razor-clawed dusk wolverine", "obsidian-fanged snow leopard", "plated dune-fang hound"],
    ("Beasts", 2): ["frilled crest-basilisk", "armored horned viper", "spined swamp hydra-drake", "plated swamp crocodile-beast", "two-jawed venom salamander", "bone-hooded cobra-wyrm", "crag-backed monitor lizard", "barbed venomous toad-brute", "serrated ridge-python", "spiked desert horned-lizard"],
    ("Beasts", 3): ["iron-feathered war-roc", "horned bone-beaked vulture", "razor-winged storm falcon", "crested nocturnal war-owl", "armored talons condor-beast", "plumed cinder-hawk", "four-winged cliff harrier", "spined crane-stalker", "hook-beaked frost eagle", "long-tailed bone-shrike"],
    ("Beasts", 4): ["armored tusked war-boar", "four-horned crag-bison", "plated dire rhinoceros", "antlered bone-stag brute", "maned tusked cave-ape", "spined war-ram juggernaut", "iron-hooved elk-behemoth", "crested dire mammoth-kin", "armored cliff-gorilla", "horned plated ox-titan"],
    ("Beasts", 5): ["armored megalodon-shark", "spined abyssal leviathan-eel", "plated giant battle-crab", "tusked sea-serpent predator", "bone-shelled nautilus-brute", "razor-finned manta-stalker", "horned angler-beast", "spiked giant lobster-horror", "plated hammerhead hunter", "barbed deep-ray predator"],
    ("Beasts", 6): ["giant horned cave-bat", "spined blind cavern-stalker", "winged subterranean fang-beast", "armored chasm-crawler", "echo-crested nightmare bat", "razor-winged crypt-glider", "four-eared cavern prowler", "hook-winged cliff-vampire bat", "bone-winged subterranean hunter", "plated deep-cave lurker"],
    ("Beasts", 7): ["colossal segmented sand-worm", "armored tusked tunnel-borer", "briar-spined root-wyrm", "mandibled subterranean devourer", "plated chasm-centipede beast", "horned burrowing mole-brute", "razor-ringed earth-worm", "thorn-backed trench-stalker", "iron-jawed cavern grub-beast", "spined fissure-burrower"],
    ("Beasts", 8): ["heavy horned primordial dragon", "razor-winged ridge wyvern", "armored quadruped land-behemoth", "crested primeval drake", "tusked plated tyrant-saurian", "spined wingless elder-wyrm", "horned sky-tyrant dragon", "armored tail-club behemoth", "twin-crested apex wyvern", "colossal primal elder-dragon"],
    ("Warriors", 1): ["heavy-plated vanguard knight", "horned-helm bastion paladin", "scarred iron-plate champion", "towering greatsword sentinel", "mantled citadel knight", "spiked-pauldron dread-knight", "crested war-hammer templar", "winged-helm oath-knight", "fluted-armor siege-knight", "halberdier iron-warden"],
    ("Warriors", 2): ["tusked iron-jawed orc warlord", "scarred cleaver-wielding orc brute", "crouched hook-blade goblin raider", "armored war-banner orc captain", "dual-chopper goblin skirmisher", "spiked-shoulder orc juggernaut", "masked bone-armor orc berserker", "chain-flail goblin ambusher", "great-club cave orc", "scarred axe-throwing orc hunter"],
    ("Warriors", 3): ["masked twin-scimitar duelist", "cloaked curved-blade master", "porcelain-masked rapier fencer", "iron-visor great-saber slayer", "scarf-veiled whip-blade fighter", "armored reverse-grip blade-dancer", "horned-mask falchion master", "blindfolded-helm crescent-blade duelist", "spiked-gauntlet twin-dagger master", "hooded long-blade executioner"],
    ("Warriors", 4): ["horned-helm twin-axe berserker", "runic iron-bearded dwarf ironbreaker", "fur-mantled great-axe reaver", "braided-beard dwarf hammer-thane", "scarred greataxe juggernaut", "plated subterranean dwarf axe-guard", "wild-maned war-pick raider", "heavy-gauntlet dwarf maul-breaker", "chain-wrapped executioner berserker", "iron-masked war-cleaver savage"],
    ("Warriors", 5): ["armored pike-warden", "heavy-greaves halberd sentinel", "spiked-gauntlet glaive bulwark", "plated twin-spear phalanx-guard", "iron-mantled tower-spearman", "heavy-cuirass partisan defender", "crest-helmed fortress warden", "chain-armored poleaxe guardian", "broad-shouldered war-trident guard", "layered-plate bastion lancer"],
    ("Warriors", 6): ["masked elven twin-dagger dancer", "hooded longbow shadow-archer", "veiled curved-blade elven stalker", "iron-masked garrote-blade assassin", "cloaked crossbow night-sniper", "agile twin-katar phantom-killer", "horned-mask throwing-blade hunter", "shadow-hooded elven recurve-archer", "lean hooked-blade ambush-slayer", "masked chain-sickle prowler"],
    ("Warriors", 7): ["armored lance-charging war-rider", "barded war-steed heavy lancer", "plated dire-mount shock-cavalry", "horned-helm axe-cavalry rider", "spiked-barding charger knight", "cloaked bow-cavalry outrider", "iron-plated war-beast rider", "halberd-bearing shock-trooper rider", "armored banner-lancer on war-mount", "heavy-barded vanguard cataphract"],
    ("Warriors", 8): ["graceful mature adult war-queen in sculpted battle-plate", "winged adult war-maiden with radiant war-glaive", "crowned mature adult battle-princess wielding twin blades", "iron-masked supreme army warlord", "winged adult shield-queen in ornate war-armor", "crowned mature adult sovereign marshal", "horned-helm apex conqueror warlord", "graceful mature adult Valkyrie-free winged war-empress", "cloaked mature adult general-queen with war-standard", "armored apex legion-commander"],
    ("Insects", 1): ["armored twin-pincer giant scorpion", "segmented prehistoric sea-scorpion", "barbed double-stinger dread-scorpion", "plated burrow-scorpion", "spined carapace emperor-scorpion", "razor-clawed cliff-scorpion", "long-tailed whip-scorpion", "horned chitin-plate eurypterid", "crested cave-scorpion", "massive pincer-jawed apex-scorpion"],
    ("Insects", 2): ["long-legged orb-weaver arachnid", "heavy-fanged trapdoor spider", "spined camel-spider solifugid", "armored widow-stalker spider", "horned cavern-weaver arachnid", "razor-legged hunting wolf-spider", "silk-armored canopy-arachnid", "multi-eyed crypt-tarantula", "barbed ambush-funnel spider", "colossal brood-fang arachnid"],
    ("Insects", 3): ["horned rhinoceros siege-beetle", "segmented prehistoric trilobite-brute", "armored stag-mandible beetle", "spined carapace dung-juggernaut", "plated iron-wing scarab-free titan-beetle", "razor-shell diving beetle", "crested goliath-shell beetle", "barbed subterranean click-beetle", "layered-plate ancient trilobite", "massive horn-ramming apex-beetle"],
    ("Insects", 4): ["armored giant war-hornet", "crowned multi-winged hive-queen", "barbed-stinger killer wasp", "spined-thorax mud-dauber fiend", "razor-winged yellowjacket-horror", "plated needle-stinger ichneumon", "horned brood-guard wasp", "long-abdomen paper-hive queen", "crescent-jawed hunter hornet", "colossal apex-stinger wasp-matriarch"],
    ("Insects", 5): ["scythe-armed giant praying mantis", "horned swarm-locust ravager", "razor-spined thorn-bug stalker", "long-limbed orchid-mimic mantis", "plated leaf-blade katydid", "serrated-arm ambush-mantis", "winged plague-grasshopper brute", "barbed stick-insect hunter", "crested sickle-claw mantis", "colossal apex-blade mantis"],
    ("Insects", 6): ["skull-patterned nightmare death-moth", "giant prehistoric four-winged dragonfly", "feathered-antennae shadow-moth", "razor-winged damselfly hunter", "velvet-winged venom-moth", "armored-thorax hawkmoth horror", "spined-wing nocturnal luna-moth", "elongated-tail giant darner-dragonfly", "dust-shedding crypt-moth", "colossal apex-wing nightmare-moth"],
    ("Insects", 7): ["giant mandibled army-ant soldier", "armored-head termite juggernaut", "segmented giant venomous centipede", "spined-plate driver-ant ravager", "long-jawed trap-jaw ant", "acid-sac soldier termite", "plated armored millipede-brute", "barbed subterranean tunnel-centipede", "horned colony-guard ant", "colossal multi-legged apex-centipede"],
    ("Insects", 8): ["swollen-abdomen broodmother queen", "armored giant apex-larva", "prehistoric Cambrian anomalocaris-predator", "plated cocoon-bearing hive-matriarch", "spined great grub-devourer", "multi-limbed primordial opabinia-horror", "horned chrysalis-warden", "segmented ancient halluci-spined predator", "colossal egg-sac hive-empress", "apex primordial swarm-sovereign"],
    ("Undead", 1): ["tattered-cloak hooded soul-reaper", "scythe-wielding floating wraith", "lantern-bearing grave-specter", "chain-draped hollow phantom", "masked shrouds-wraith", "twin-sickle crypt-reaper", "faceless mist-cowl apparition", "horned-cowl harvest-wraith", "floating hourglass-reaper", "ancient sovereign soul-harvester"],
    ("Undead", 2): ["graceful mature adult spectral banshee queen", "weeping veil-draped spirit empress", "crowned adult wailing ghost-lady", "floating tattered-gown frost-banshee", "hollow-eyed adult mourning queen", "wind-swept spectral noblewoman", "chained adult crypt-siren", "crowned ghostly veil-sovereign", "luminous-eyed adult phantom-princess", "ancient regal banshee-matriarch"],
    ("Undead", 3): ["hollow haunted greatsword armor", "headless armored dread-knight", "floating-gauntlets cursed plate-suit", "chained empty-helm sentinel", "cracked spectral-filled war-armor", "headless halberdier revenant", "rusted cursed-visor paladin-husk", "animated fluted-plate executioner", "headless war-axe juggernaut", "ancient sovereign empty-throne armor"],
    ("Undead", 4): ["armored skeletal greatsword champion", "colossal winged bone-dragon", "rib-caged multi-armed bone-horror", "skeletal war-archer with bone bow", "horned skull-crowned bone-lord", "fused skeletal spine-serpent", "iron-riveted giant skeleton-brute", "skeletal spear-warden", "winged ribcage wyvern-husk", "ancient bone-colossus sovereign"],
    ("Undead", 5): ["fantasy shroud-wrapped ancient revenant (zero Egyptian motifs)", "chain-bound crypt-corpse warden", "wax-sealed burial-cloth tomb-walker", "iron-collared ancient grave-husk", "tattered-linen sepulcher sentinel", "moss-draped forgotten tomb-lord", "bandaged-claw crypt-stalker", "heavy-shroud catacomb-revenant", "sealed-mask ancient buried-king", "primordial tomb-bound apex-revenant"],
    ("Undead", 6): ["gaunt spectral nightmare war-steed", "hollow-ribbed phantom dire-wolf", "mist-winged ghostly raven-beast", "armored skeletal war-charger", "flickering spirit-stag horror", "chained phantom war-hound", "spectral saber-toothed prowler", "ethereal bone-winged wyvern", "shadow-maned nightmare stallion", "colossal ghostly apex-beast"],
    ("Undead", 7): ["aristocratic pale-fanged vampire lord in dark high-collared coat", "bat-winged nocturnal vampire stalker", "hunched clawed crypt-ghoul", "armored crimson-cloak vampire knight", "long-taloned grave-feaster ghoul", "graceful mature adult vampire countess", "gaunt bone-chewing charnel-ghoul", "rapier-wielding shadow vampire duelist", "frenzied winged blood-fiend vampire", "ancient sovereign elder-vampire"],
    ("Undead", 8): ["smoke-bodied clawed shadowfiend", "multi-limbed nightmare phantom", "tattered-void terror-stalker", "horned shadow-mist prowler", "faceless creeping gloom-horror", "razor-taloned dream-eater shade", "shifting-silhouette dread-phantom", "crowned shadow-abyss fiend", "chained nightmare-echo apparition", "colossal sovereign void-shadow"],
    ("Mages", 1): ["astrolabe-wielding astral sorcerer in star-stitched robes", "hooded constellation-orb mage", "masked celestial-staff stargazer", "floating-rings zodiac arcanist", "robed eclipse-scepter mage", "veiled comet-crystal conjurer", "tall-collared observatory sorcerer", "orbital-prism astral sage", "crowned star-chart arch-sorcerer", "ancient cosmic-orrery mage"],
    ("Mages", 2): ["chained-grimoire rune-scribe mage", "floating-scrolls arcane scholar", "hooded quill-and-tome hex-writer", "masked forbidden-codex warlock", "robed sigil-tablet binder", "lantern-and-tome archivist mage", "scroll-mantled glyph-weaver", "ink-stained rune-circle conjurer", "armored-cuff codex keeper", "ancient grand-librarian archmage"],
    ("Mages", 3): ["antler-masked tribal bone-shaman", "hooded elven moon-druid with gnarled staff", "tusked orc totem-shaman in hide robes", "veiled elven root-weaver druid", "feathered skull-staff spirit-shaman", "cloaked elven star-grove druid", "bone-beaded primal storm-shaman", "bark-mantled elder forest-druid", "masked orc ember-shaman", "ancient grand-totem arch-druid"],
    ("Mages", 4): ["skull-crowned skeletal lich in tattered royal robes", "hooded bone-staff necromancer", "masked phylactery-bearing death-caller", "rib-armored spirit-lantern necromancer", "floating-skull dread-lich", "shrouded grave-bell death-mage", "horned-mask bone-conjurer", "tattered-mantle soul-binder lich", "censer-swinging crypt-necromancer", "ancient sovereign arch-lich"],
    ("Mages", 5): ["bearded dwarven runesmith mage with glowing rune-hammer and robes", "masked alchemist wielding glowing vials and alembic staff", "gnome gem-mage with floating faceted crystal-focus", "apron-robed dwarven forge-arcanist", "goggle-free masked elixir-concocter mage", "crystal-crowned gnome prism-sorcerer", "rune-carved stone-tablet dwarven sage", "satchel-laden herbal-alchemist mage", "floating-crucible transmutation mage", "master dwarven grand-runesmith"],
    ("Mages", 6): ["blindfolded-mask temple oracle in ceremonial vestments", "golden-masked element high-priest with censer-staff", "veiled prophecy-mirror seer", "tall-mitered masked sanctum-cleric", "incense-wielding hooded diviner", "porcelain-masked ritual-chanter", "staff-and-chalice element hierophant", "ringed-mask astral augur", "robed relic-bearer priest", "supreme masked high-oracle"],
    ("Mages", 7): ["hourglass-staff chronomancer in layered robes", "portal-ring weaving rift-mage", "masked mirror-illusion weaver", "floating-pendulum time-sage", "veiled fractured-clockwork-free sandglass mage", "twin-portal conjuring dimension-mage", "prism-staff mirage-arcanist", "hooded temporal-echo sorcerer", "astrolabe-portal master", "ancient timeless arch-chronomancer"],
    ("Mages", 8): ["graceful mature adult sorceress queen in ornate arcane robes", "crowned adult high-enchantress wielding a radiant crystal staff", "hooded supreme council archmage", "mature adult empress-mage surrounded by floating runic rings", "masked grand-magus of the high conclave", "graceful mature adult arcane sovereign with floating grimoire", "ancient bearded-free masked elder archmage", "crowned adult high-sorceress with twin orbital foci", "regal hooded supreme elemental-magus", "iconic apex archmage-sovereign"],
    ("Demons", 1): ["cackling horned imp trickster", "crouched razor-clawed chaos gremlin", "winged barbed-tail fiendlet", "grinning iron-collar mischief-imp", "spined leaping spark-gremlin", "hook-nosed cauldron-imp", "four-armed tiny torment-fiend", "tattered-wing dagger-imp", "chittering hex-bearing gremlin", "horned ember-hurling trickster-imp"],
    ("Demons", 2): ["winged horned obsidian gargoyle", "perched clawed stone-flesh fiend", "tattered-bat-wing dread-gargoyle", "spined-tail diving winged-demon", "iron-collared horned spire-fiend", "razor-taloned nocturnal gargoyle", "four-winged infernal harpy-fiend", "cracked-hide soaring terror-gargoyle", "barbed-wing ambush fiend", "colossal apex winged-gargoyle"],
    ("Demons", 3): ["chain-wrapped horned hellknight", "iron-masked torment executioner with great-cleaver", "spiked-plate infernal flail-knight", "manacled dread-warden with hooked chains", "horned-helm greatsword hell-champion", "branded-armor infernal inquisitor", "barbed-chain whip-executioner", "heavy-iron cage-pauldron hellknight", "flaming-brand-free cursed poleaxe hell-guard", "supreme chained dread-executioner"],
    ("Demons", 4): ["gaunt multi-horned nightmare fiend", "elongated-claw shadow-stalking demon", "twisted-spine terror-fiend", "faceless stitched-mask dread-demon", "smoke-draped ambush nightmare-stalker", "four-eyed crawling horror-demon", "razor-limbed night-torment fiend", "bent-horned fear-weaver demon", "tattered-flesh gloom-fiend", "apex sovereign nightmare-demon"],
    ("Demons", 5): ["massive broad-shouldered horned pit-fiend", "towering cracked-hide infernal colossus", "chain-draped giant war-maul pit-lord", "four-horned seismic hell-brute", "spiked-back colossal torment-giant", "iron-jawed abyssal pit-juggernaut", "lava-cracked-hide dread-behemoth", "twin-cleaver towering hell-titan", "manacled heavy-horned pit-warden", "colossal apex pit-overlord"],
    ("Demons", 6): ["graceful mature adult demon-queen in horned regal vestments", "robed horned infernal warlock with cursed staff", "crowned adult curse-empress with floating hex-sigils", "masked blood-pact hell-sorcerer", "mature adult infernal matriarch wielding torment-chains", "horned skull-scepter demon-warlock", "veiled adult dark-pact demoness-queen", "ritual-brazier infernal hex-priest", "crowned adult sovereign demon-enchantress", "ancient grand-warlock of the pit"],
    ("Demons", 7): ["three-headed snarling cerberus-kin hound", "armored horned hellhound predator", "spiked-mane infernal nightmare steed", "chain-collared twin-fanged dread-hound", "cloven-hooved scorched war-charger", "razor-spined pack-alpha hellhound", "iron-muzzled pit-stalker hound", "horned skeletal-hide demon-mount", "barbed-tail hunting infernal-wolf", "colossal apex cerberus-behemoth"],
    ("Demons", 8): ["crowned towering archdemon overlord", "great-winged infernal emperor with obsidian blade", "six-horned supreme pit-sovereign", "chain-mantled dread arch-fiend", "armored horned tyrant of the abyss", "scepter-bearing supreme hell-monarch", "cracked-crown cataclysmic archdemon", "winged greatsword infernal conqueror", "horned throne-breaker overlord", "iconic apex supreme archdemon"],
    ("Celestials", 1): ["winged seraphim spear-vanguard", "four-winged astral halberdier", "masked radiant-lance celestial knight", "crested-helm twin-blade seraph", "mantled star-glaive vanguard", "armored six-winged celestial champion", "haloed war-hammer seraph-guard", "swept-wing diving astral lancer", "ornate-cuirass radiant swordsman", "supreme winged seraphim commander"],
    ("Celestials", 2): ["animated alabaster sanctum-guard statue", "floating-ring starlight monolith sentinel", "faceted-pillar living temple-warden", "masked marble-plate astral guardian", "four-armed carved sanctum-colossus", "halo-crowned obelisk-free prism-warden", "gilded stone-winged gate-statue", "levitating-limb sacred construct", "inscribed-plate living reliquary-guard", "colossal apex sanctum-monolith"],
    ("Celestials", 3): ["constellation-mantled astral warden", "orbital-rings star-forged avatar", "astrolabe-wielding zodiac sentinel", "nebula-cloaked celestial arbiter", "geometric-halo planetary guardian", "floating-spheres starlight adjudicator", "crowned comet-spear astral avatar", "prism-winged constellation keeper", "radiant-scale cosmic warden", "supreme celestial zodiac-avatar"],
    ("Celestials", 4): ["sleek feathered-wing astral dragon", "horned radiant celestial war-steed", "halo-crested starlight wyvern", "armored-barding winged sky-charger", "luminous-scaled cosmic drake", "mane-of-light celestial unicorn-kin", "four-winged serene astral serpent-dragon", "star-bridled soaring celestial griffin-kin", "radiant-antlered astral stag-steed", "colossal sovereign star-dragon"],
    ("Celestials", 5): ["graceful mature adult radiant empress in star-forged regalia", "crowned adult astral queen with floating halo-rings", "winged mature adult celestial princess wielding a light-scepter", "serene adult starlight sovereign in flowing gilded robes", "armored mature adult dawn-queen with radiant glaive", "mature adult moon-crowned astral matriarch", "graceful adult sky-throne princess with orbital prisms", "crowned mature adult constellation empress", "winged adult twilight-star sovereign", "iconic mature adult supreme celestial empress"],
    ("Celestials", 6): ["ash-winged fallen celestial knight", "black-haloed eclipse harbinger", "cracked-mask exiled seraph with broken-ring aura", "tattered-feather dusk-fallen warden", "chained-wing dead-star arbiter", "scorched-plate fallen spear-angel", "split-halo penumbra sentinel", "obsidian-winged eclipse executioner", "blindfolded fallen oath-breaker seraph", "colossal sovereign eclipse-archangel"],
    ("Celestials", 7): ["great-winged celestial gate-guardian with twin halberds", "four-winged threshold-sentinel in tower-plate", "key-spear wielding astral portal-warden", "broad-winged archway keeper", "masked heavy-plate vault-guardian", "crossed-glaives sky-gate sentinel", "floating-shield-free armored wing-warden", "horn-sounding threshold herald-guard", "ornate-mantled sanctum-gate champion", "colossal apex gate-sovereign"],
    ("Celestials", 8): ["six-winged supreme astral archon", "crowned celestial lord of the high firmament", "multi-ringed throne-bearing archon", "radiant-scepter supreme sky-sovereign", "armored star-mantled grand-archon", "geometric-haloed cosmic lawgiver", "twin-sun-orb celestial overlord", "towering winged firmament-monarch", "mask-crowned supreme astral judge", "iconic apex supreme celestial lord"],
    ("Giants", 1): ["hunched tusked crag-ogre with stone club", "moss-draped gnarled ancient troll", "scarred heavy-jawed war-ogre", "long-armed stone-backed cavern troll", "iron-collared mountain ogre-brute", "spined regenerating bog-troll", "horned-skull belted hill-ogre", "craggy ridge-backed bridge-troll", "massive cleaver-wielding butcher-ogre", "colossal elder chieftain-troll"],
    ("Giants", 2): ["one-eyed stone-forged cyclops smith", "massive club-wielding mountain cyclops", "scarred horned-brow war-cyclops", "armored-pauldron boulder-hurling cyclops", "bearded crag-faced elder cyclops", "chain-wrapped arena-breaker cyclops", "single-glowing-eye cavern cyclops", "heavy-axe highland cyclops", "plate-browed siege cyclops", "colossal apex sovereign cyclops"],
    ("Giants", 3): ["rune-carved granite golem", "faceted crystal-core living construct", "floating-jointed monolith golem", "iron-banded ancient stone-automaton", "cracked-obsidian runic juggernaut", "engraved-pillar temple golem", "raw-ore veined forge-construct", "moss-crusted archaic boulder-golem", "layered-slate guardian construct", "colossal apex rune-colossus"],
    ("Giants", 4): ["gnarled ancient oak treant giant", "towering living stone-and-root monolith", "antler-branched elder forest-treant", "hollow-trunk glowing-heart wood-giant", "moss-bearded primordial grove-warden", "craggy cliff-pillar living menhir", "thorn-armored bramble-treant", "petrified-bark ancient colossus", "canopy-crowned elder tree-shepherd", "colossal world-root apex-treant"],
    ("Giants", 5): ["ancient bronze-armored storm-giant", "lightning-crowned highland colossus", "weathered-plate archaic war-giant", "cloaked mountain-king storm-giant", "great-spear wielding tempest-colossus", "runic-helm elder iron-giant", "bearded thunder-hammer giant", "layered-cuirass ancient titan-guard", "wind-mantled peak-dwelling storm-giant", "colossal sovereign tempest-emperor"],
    ("Giants", 6): ["four-armed subterranean rock-giant", "six-armed obsidian deep-earth colossus", "multi-limbed ore-bearing cavern-giant", "four-armed great-pickaxe quarry-giant", "spined-back four-armed crag-juggernaut", "chained four-armed abyss-earth giant", "six-armed rune-plated deep-colossus", "crystal-fisted four-armed earth-breaker", "broad-chested multi-armed mountain-warden", "colossal apex hundred-hand-inspired earth-giant"],
    ("Giants", 7): ["fortress-shouldered siege behemoth", "battering-ram wielding bastion-giant", "tower-backed armored war-colossus", "iron-gated living citadel-giant", "chain-hauling wall-breaker behemoth", "battlement-crowned stone siege-giant", "spiked-plow charging fortress-bearer", "catapult-free boulder-carrying siege-titan", "armored bridge-crushing juggernaut", "colossal apex walking-citadel giant"],
    ("Giants", 8): ["primordial mountain-spined world-titan", "craggy sky-holding elder titan", "continental-plate armored genesis-titan", "fissured-chest primordial earth-sovereign", "ancient crown-horned world-shaper", "glacier-and-stone primeval colossus", "cataclysmic tectonic apex-titan", "bearded primordial storm-and-rock titan", "monolith-striding elder world-warden", "iconic apex primordial world-titan"],
    ("Hybrids", 1): ["hunched muscular dire werewolf-shifter", "armored-gauntlet war-lycanthrope", "elongated-claw feline-panther shifter", "scarred alpha-mane wolf-hybrid", "agile twin-blade jackal-shifter", "horned-brow bear-kin were-brute", "cloaked nocturnal fox-fang shifter", "spined-back hyena-kin lycan", "feral leaping tiger-shifter", "colossal apex alpha-lycanthrope"],
    ("Hybrids", 2): ["lion-goat-serpent tri-headed chimera", "spiked-tail winged manticore predator", "horned bull-eagle fused beast", "twin-headed wolf-wyvern chimera", "barbed-tail lion-scorpion manticore", "armored bear-boar fused juggernaut", "serpent-tailed panther-hawk chimera", "four-winged stag-drake hybrid", "multi-fanged hound-basilisk chimera", "colossal apex elder-manticore"],
    ("Hybrids", 3): ["four-armed hooded cobra-naga warrior", "coiled armored python-kin sentinel", "crested venomous viper-naga assassin", "spined crocodile-kin reptilian brute", "twin-blade monitor-lizard hybrid", "hooded sea-snake naga mystic", "plated tortoise-shell reptilian guardian", "frilled basilisk-kin spear-hybrid", "horned dragon-kin lizardman champion", "colossal apex sovereign-naga"],
    ("Hybrids", 4): ["massive horned greataxe minotaur", "armored spear-charging centaur lancer", "tusked war-boar bull-hybrid", "antlered forest-stag centaur archer", "iron-ringed heavy-maul labyrinth-minotaur", "barded heavy-plate war-centaur", "four-horned ram-headed juggernaut", "cloaked dual-blade elk-hybrid", "scarred chain-flail minotaur-brute", "colossal apex horned war-centaur"],
    ("Hybrids", 5): ["winged falcon-headed spear-hybrid", "razor-taloned owl-kin nocturnal hunter", "armored vulture-winged scavenger-hybrid", "plumed eagle-kin aerial lancer", "horned raven-hybrid shadow-stalker", "swept-wing hawk-kin twin-blade warrior", "crested condor-hybrid cliff-warden", "spined-wing shrike-kin assassin", "gilded-plume phoenix-free solar-raptor hybrid", "colossal apex winged talon-lord"],
    ("Hybrids", 6): ["armored great-white shark-kin brute", "pincer-armed crustacean crab-hybrid", "trident-wielding hammerhead shark-warrior", "spined lobster-shell deep-hybrid", "amphibious horned frog-kin hunter", "barbed manta-winged sea-hybrid", "tusked walrus-plated abyssal-hybrid", "razor-finned angler-kin stalker", "coral-armored eel-kin spear-hybrid", "colossal apex megalodon-hybrid"],
    ("Hybrids", 7): ["armored scorpion-taur pincer-warrior", "multi-eyed arachne spider-taur stalker", "chitin-plated mantis-armed insectoid hybrid", "horned beetle-carapace warrior-hybrid", "winged hornet-kin spear-hybrid", "barbed-tail whip-scorpion taur", "four-armed weaver-arachne hunter", "mandibled ant-kin juggernaut-hybrid", "spined centipede-taur ambush-hybrid", "colossal apex chitin-empress hybrid"],
    ("Hybrids", 8): ["winged dragon-lion-scorpion tri-hybrid", "armored wolf-eagle-serpent arcane chimera", "four-armed shark-drake-mantis apex hybrid", "horned minotaur-wyvern-arachnid fusion", "three-natured bear-falcon-viper juggernaut", "crystalline-plated chimera-sovereign", "winged panther-hydra-scorpion apex beast", "multi-crested drake-stag-serpent hybrid", "armored tri-beast cataclysmic fusion", "iconic apex supreme tri-chimera"],
    ("Abyssals", 1): ["tentacle-mawed abyssal void-dragon", "colossal multi-eyed deep leviathan", "fin-winged eldritch trench-dragon", "rib-split dimensional rift-wyrm", "elongated barbed abyssal sea-dragon", "hornless maw-faced void-leviathan", "membrane-winged chasm-drake", "bioluminescent-fissure deep-dragon", "spined rift-swimming leviathan", "iconic apex primordial abyss-dragon"],
    ("Abyssals", 2): ["beaked multi-tentacled cosmic kraken", "floating-mantle deep-void octopus horror", "barbed-sucker chasm-squid monstrosity", "armored-shell tentacled nautilus-eldritch", "coiling hundred-tendril rift-horror", "lantern-lure abyssal cuttlefish-fiend", "spined-tentacle ambush kraken-kin", "translucent-bell void-jellyfish horror", "clawed-tentacle deep-trench stalker", "colossal apex cosmic-kraken"],
    ("Abyssals", 3): ["floating concentric-ringed ocular relic (NO D&D Beholder)", "faceted crystal-eye prism sphere", "chained blind-orb surrounded by slit-eye halos", "levitating stone-ringed astral gaze-monolith", "fractured-mirror multi-pupil floating idol", "horned-iron astrolabe housing a giant cosmic eye", "drifting clustered-iris void-lantern", "spined geometric octahedron eye-entity", "haloed obsidian gaze-totem", "colossal apex all-seeing rift-sphere"],
    ("Abyssals", 4): ["faceless void-robed psychic whisperer (NO D&D Mind-Flayer)", "floating veiled thought-eater wraith", "split-mask echoing rift-priest", "haloed-static mental-leech apparition", "tattered-cloak hollow-crown void-herald", "elongated-finger mind-weaver specter", "censer-bearing nightmare-whisperer", "floating-shard psychic inquisitor", "shadow-veiled oblivion-cantor", "supreme sovereign void-whisperer"],
    ("Abyssals", 5): ["amorphous fanged predatory ooze-beast", "half-formed shifting-limb mimic-horror", "translucent bone-suspended slime-stalker", "spined tar-like shapeshifter predator", "multimaw flowing protoplasm-brute", "crystallizing-edge living quicksilver-ooze", "engulfing pseudopod ambush-slime", "morphing-clawed chasm-shapeshifter", "veined gelatinous devourer-beast", "colossal apex primordial ooze-sovereign"],
    ("Abyssals", 6): ["phase-shifting lean void-stalker", "long-limbed dimensional rift-walker", "split-silhouette jagged-clawed void-hunter", "hunched portal-stepping ambush-fiend", "hornless sleek tear-in-space prowler", "multi-jointed flickering chasm-stalker", "blade-armed rift-strider", "crouched shadow-fracture predator", "floating-step dimensional assassin", "colossal apex supreme rift-walker"],
    ("Abyssals", 7): ["flesh-winged barbed abyssal parasite", "leech-mawed flying void-tick fiend", "membrane-winged chitin-parasite horror", "hook-limbed clinging nerve-parasite", "spined-wing nocturnal blood-mite fiend", "segmented winged void-locust parasite", "proboscis-jawed hovering siphon-fiend", "translucent-wing brood-parasite", "razor-tendril winged husk-rider", "colossal apex parasite-matriarch"],
    ("Abyssals", 8): ["floating shattered-mirror humanoid-silhouette entity", "impossible-geometry tessellated crystal-rift being", "fractured-glass multi-reflection sentinel", "levitating Escher-like folded-plane horror", "razor-shard kaleidoscopic mirror-stalker", "cracked-prism dimensional-echo entity", "nested-frame floating glass-void construct", "refraction-blade wielding mirror-fiend", "broken-portal shard-crowned entity", "iconic apex fractured-reality sovereign"],
}

# ============================================================================
# 3B. INDIVIDUAL VISUAL IDENTITY POOL (Anatomical Uniqueness Per Card)
# ============================================================================
INDIVIDUAL_IDENTITIES: dict[str, list[str]] = {
    "Beasts": [
        "armored external skull-crest and noticeably asymmetrical oversized forelimbs",
        "split double-hinged lower jaw with interlocking serrated bone ridges",
        "jagged dorsal spine-fin plates running unevenly from neck to tail",
        "massive scarred shoulder-hump studded with protruding osteoderm spikes",
        "elongated whip-like barbed tail ending in a heavy bone-club",
        "asymmetric broken horn-crown and deeply notched battle-scarred snout",
        "triple-clawed raptor-like forepaws with translucent membrane webbing",
        "thick layered neck-frill of overlapping fossilized scale-plates",
        "hollowed rib-flanks exposing pulsing elemental core-veins beneath the hide",
        "twin curved lower tusks framing a heavy crushing predatorial mandible",
    ],
    "Warriors": [
        "asymmetric towering left-shoulder palisade pauldron forged from layered plates",
        "split-visor horned iron helm with a trailing shredded battle-scarf",
        "oversized notched greatsword chained directly to a heavy reinforced gauntlet",
        "scarred lamellar-inspired original fantasy cuirass etched with glowing ward-grooves",
        "twin jagged curved blades locked onto spiked forearm bracers",
        "heavy iron mantle draped with trophy-rings and battered siege-plates",
        "crested faceplate mask with three vertical eye-slits and high collar-guard",
        "massive polearm with an asymmetrical crescent counterweight blade",
        "articulated beast-jaw knee-guards and reinforced ribbed war-greaves",
        "layered half-cloak pinned by a fractured arcane relic medallion",
    ],
    "Insects": [
        "segmented carapace split into overlapping sword-blade-like chitin plates",
        "oversized asymmetrical crushing right pincer paired with a serrated slicing left claw",
        "translucent ribbed wing-casings revealing glowing internal thorax-segments",
        "forked crown-like rhinoceros horn curving forward over multifaceted eyes",
        "long whip-like barbed antennae trailing faint elemental dust",
        "twin segmented stinger-tails arching asymmetrically over its armored back",
        "mandibles arranged in a three-part radial pincer jaw",
        "heavy spiny femur plates built like interlocking serrated saws",
        "bulging armored brood-abdomen banded with contrasting chitin stripes",
        "razor-edged mantis-like raptorial forelegs notched with hooks",
    ],
    "Undead": [
        "open ribcage housing a suspended glowing funerary lantern-core",
        "cracked iron burial-mask bolted across one half of the skull",
        "elongated skeletal fingers tipped with corroded grave-iron talons",
        "drifting tattered shroud-ribbons bound by heavy rusted coffin-chains",
        "asymmetrical bone-wing structure with one shattered pinion trailing spirit-mist",
        "hollowed armored helm leaking dense pale spectral smoke from the visor",
        "fused double-spine hunchback studded with ancient rusted nails",
        "wax-sealed parchment strips fluttering from corroded shoulder-plates",
        "exposed jawbone hinged with rusted iron clasps and glowing eye-sockets",
        "floating severed crown hovering slightly above a shrouded skull",
    ],
    "Mages": [
        "staff crowned with an orbiting fractured geometric prism ring",
        "asymmetric high-collared mantle lined with glowing non-readable runic embroidery",
        "heavy chained grimoire hovering open beside one gauntleted hand",
        "porcelain split-face mask with one eye-slit radiating intense elemental light",
        "layered ceremonial stole weighted with hanging elemental crystal censers",
        "floating triad of jagged rune-tablets circling the mage's shoulders",
        "gnarled twisted catalyst-scepter fused around a pulsing raw crystal heart",
        "tattered hooded cape whose hem dissolves into drifting elemental embers or mist",
        "ornate forearm astrolabe rings spinning around the casting hand",
        "tall asymmetrical miter-hood shadowing twin pupil-less luminous eyes",
    ],
    "Demons": [
        "severely asymmetrical twisted horns — one towering spiral, one jagged broken stump",
        "heavy hooked torment-chains embedded directly into cracked shoulder-flesh",
        "elongated double-jointed clawed arms hanging below heavy armored knees",
        "split vertical jaw-seam glowing from within a charred iron muzzle-mask",
        "tattered ribbed bat-like wings pierced by rusted iron shackles",
        "branded glowing pact-scars carved across a broad hunched chest",
        "barbed prehensile tail tipped with an iron flail-spike",
        "spiked iron collar-cage framing a snarling horned visage",
        "cloven hooves encased in bolted blackened siege-iron",
        "exposed dorsal vertebrae protruding like jagged obsidian blades",
    ],
    "Celestials": [
        "split double-halo of interlocking concentric gold-and-ivory astrolabe rings",
        "asymmetrical swept wing-set combining metallic blade-feathers with radiant light-plumes",
        "smooth featureless porcelain-gold mask etched with subtle star-chart lines",
        "floating detached shoulder-plates hovering around a sculpted ivory cuirass",
        "spear-like radiant glaive with a hollow geometric sun-ring blade",
        "draping constellation-stitched mantle pinned by glowing star-clasps",
        "multi-layered crown of thin vertical light-spires above luminous eyes",
        "winged greaves and articulated metallic-feather gauntlets",
        "twin orbiting miniature celestial spheres flanking the shoulders",
        "fractured eclipse-ring floating behind the back with a pale gilded rim",
    ],
    "Giants": [
        "open crystalline rib-chest housing a visibly pulsing elemental core-heart",
        "massive asymmetrical stone-slab right forearm dwarfing the left",
        "craggy mountain-ridge shoulders jutting higher than the carved stone head",
        "ancient broken chains and iron siege-hooks hanging from thick forearms",
        "deeply fissured torso plates bound together by glowing elemental veins",
        "towering horned monolith brow-ridge shadowing a single or twin glowing eyes",
        "gnarled root-and-boulder knees giving an immovable architectural stance",
        "enormous two-handed rough-hewn pillar weapon chipped from raw bedrock",
        "layered bronze-and-granite shoulder battlements framing the neck",
        "cracked colossal knuckles encrusted with jagged raw crystal clusters",
    ],
    "Hybrids": [
        "jagged transitional crest where mammalian fur merges seamlessly into armored scales",
        "asymmetrical fused arms — one heavy clawed beast-limb, one armored blade-arm",
        "serrated dorsal fins running down a muscular quadruped or centaur-like spine",
        "double-tiered curved horns framing a snarling chimeric predator muzzle",
        "winged shoulder-blades sprouting above heavy clawed predatory forelimbs",
        "chitin-plated lower torso transitioning organically into a scarred warrior chest",
        "barbed venomous scorpion-like tail coiling above a broad horned back",
        "layered feather-mantle neck transitioning into sharp reptilian forearms",
        "twin contrasting facial traits — predator fangs beneath a horned armored brow",
        "massive crushing pincer-claw paired with a swift hooked-blade limb",
    ],
    "Abyssals": [
        "floating fractured mirror-shards orbiting a split void-flesh torso",
        "asymmetrical cluster of three differently sized luminous slit-eyes along the crest",
        "translucent outer membrane revealing suspended non-Euclidean geometric ribs",
        "coiling barbed tendrils emerging from a cracked glass-like armored shell",
        "split vertical silhouette where one side refracts like shattered prism-glass",
        "levitating concentric stone-and-void rings framing an alien sensory core",
        "elongated multi-jointed limbs bending at unsettling non-human angles",
        "hollowed dimensional tear in the chest leaking drifting starless distortion",
        "beaked chitinous maw surrounded by asymmetrical twitching feeler-fronds",
        "tessellated crystalline carapace plates shifting like broken kaleidoscope panes",
    ],
}


def is_ab_stance_card(card: dict[str, Any]) -> bool:
    ops = str(card.get("v2_ops_json") or "").lower()
    return ("arm_stance_a" in ops) or ("arm_stance_b" in ops)


def pick_fitting_palette(tribe: str, element: str, slot_idx: int, fid: int) -> str:
    palettes = list(ELEMENT_DATA[element]["palettes"])
    # Do not force charred-black Light palette onto pure Celestials
    if element == "Light" and tribe == "Celestials":
        palettes = [p for p in palettes if "charred pitch-black" not in p.lower()]
    return palettes[(slot_idx + fid) % len(palettes)]


# ============================================================================
# 4. 6 MOTION ARCHETYPES & 6 APPROVED READABLE CAMERA ANGLES
# ============================================================================
MOTION_BY_ROLE: dict[str, list[str]] = {
    "Attacker": ["lunging forward in a lethal predatory strike", "charging diagonally at full momentum with weapon or claws poised", "cleaving mid-leap in an unstoppable offensive assault"],
    "Defender": ["braced firmly on fractured ground in an unyielding counter-stance (NO repetitive hand-shield hiding the body)", "parrying an unseen blow with heavy weapon or armored limb while holding the line", "slamming down with immovable fortress-like posture ready to retaliate"],
    "Assassin": ["coiled low in a lethal ambush crouch preparing a sudden strike", "vaulting swiftly through shadow in a mid-air flanking lunge", "emerging silently from cover with blades or fangs poised for a killing blow"],
    "Support": ["channeling a focused ritual surge of elemental energy with raised staff, relic, or original fantasy standard", "sanctifying the surrounding ground in an active empowering gesture", "drawing elemental power inward to fortify nearby allies"],
    "Disruptor": ["springing a calculated battlefield snare or shattering the ground to disrupt foes", "unleashing a targeted hex, chain-bind, or debilitating pulse toward an off-screen target", "ambushing from an unexpected angle to sever an opponent's stance"],
    "Evolving": ["surging with awakening primal energy in a dynamic battle-ready stance", "unleashing an escalating predatory assault as its form intensifies", "commanding the battlefield in a towering, unstoppable apex posture"],
}

FLYING_FAMILIES = {
    ("Beasts", 3), ("Beasts", 6), ("Beasts", 8),
    ("Celestials", 1), ("Celestials", 4), ("Celestials", 6), ("Celestials", 7), ("Celestials", 8),
    ("Demons", 2), ("Demons", 8),
    ("Hybrids", 2), ("Hybrids", 5), ("Hybrids", 8),
    ("Insects", 4), ("Insects", 6),
    ("Undead", 1), ("Undead", 2), ("Undead", 8),
    ("Abyssals", 1), ("Abyssals", 3), ("Abyssals", 4), ("Abyssals", 7), ("Abyssals", 8),
    ("Warriors", 8),
}

APPROVED_CAMERAS = [
    "dramatic low-angle heroic 3/4 view emphasizing imposing stature",
    "dynamic 3/4 mid-action battle angle with strong foreground depth",
    "sweeping diagonal side-rush perspective capturing raw momentum",
    "elevated predator ambush angle looking slightly down along the strike vector",
    "ground-level emerging perspective as the creature bursts into the frame",
    "cinematic over-the-shoulder action angle framing weapon or elemental surge",
]

TIER_SCALE_TEXT = {
    1: "Tier 1 initiate scale: clean focused silhouette, raw unadorned gear or fledgling anatomy, single modest elemental effect, no royal crowns or massive auras",
    2: "Tier 2 field-specialist scale: practical battle-worn gear or sharper predatory traits, focused elemental energy around weapon or claws",
    3: "Tier 3 seasoned combatant scale: mature hardened anatomy, layered armor or thick natural plating, stronger elemental discharge across the body",
    4: "Tier 4 elite veteran scale: intricate forged materials, battle-scarred prestige details, dramatic high-contrast lighting and pronounced elemental presence",
    5: "Tier 5 dominant champion scale: commanding mythic traits (ornate crests, relics, or apex anatomy), unmistakable elemental pressure distorting nearby air/ground",
    6: "Tier 6 ancient sovereign scale: rare masterwork materials, sweeping elemental energy shaping its immediate surroundings, awe-inspiring cinematic presence (size alone does not define power)",
    7: "Tier 7 iconic legendary apex scale: unforgettable pinnacle design, supreme craftsmanship and mythic aura transforming the immediate atmosphere while keeping the solo subject clearly readable at 75-80% of the frame",
}

PRINCESS_FAMILIES = {
    ("Celestials", 5),
    ("Warriors", 8),
    ("Mages", 8),
    ("Undead", 2),
    ("Demons", 6),
}

# ============================================================================
# 5. EXPANDABLE CONFLICT RESOLUTION REGISTRY (Subfaction x Element)
# ============================================================================
def resolve_conflict_rule(tribe: str, fid: int, element: str) -> str | None:
    if (tribe == "Beasts" and fid == 5) or (tribe == "Hybrids" and fid == 6):
        if element == "Fire":
            return "CONFLICT OVERRIDE (Sea x Fire): preserve predatory marine-shark/crustacean anatomy forged from cracked black volcanic basalt plates, internal dry magma veins, and searing dry thermal steam — ZERO visible ocean water or wet effects"
        if element == "Sand":
            return "CONFLICT OVERRIDE (Sea x Sand): sand-swimming dune-shark or sandstone-carapace crustacean surging through dry living desert dunes — ZERO ocean water or moisture"
        if element == "Air":
            return "CONFLICT OVERRIDE (Sea x Air): sky-gliding cloud-manta or wind-shark buoyed by swirling storm-cloud currents — ZERO ocean water"
        if element == "Earth":
            return "CONFLICT OVERRIDE (Sea x Earth): fossilized granite-armored deep-sea predator plated in heavy stone strata"
    if tribe == "Undead" and element == "Light":
        if fid == 7:
            return "CONFLICT OVERRIDE (Vampire x Light): sun-seared ashen vampire with flaking charred-pale skin, dark tattered coat and fangs, blinding white solar rays bursting from seared cracks as it drains soul-light"
        return "CONFLICT OVERRIDE (Undead x Light): gilded ancient temple-bone or hollowed sanctum-armor burning with searing pale-white spirit-light"
    if tribe == "Undead" and element == "Nature":
        return "CONFLICT OVERRIDE (Undead x Nature): decayed funerary form overgrown with creeping black thorns, roots, and glowing grave-fungi"
    if tribe == "Demons":
        if element == "Water":
            return "CONFLICT OVERRIDE (Demons x Water): scalding abyssal steam, rusted drowned iron chains, cracked heat-reddened horned hide, and dark sulfurous boiling depths — preserve horned infernal silhouette (NO Abyssal tentacles, NO blue recolor)"
        if element == "Light":
            return "CONFLICT OVERRIDE (Demons x Light): blinding false-radiance demon with blackened charred hide splitting with harsh white-hot light and scorched obsidian horns (NOT angelic)"
        if element == "Nature":
            return "CONFLICT OVERRIDE (Demons x Nature): black iron infernal armor and horns pierced by blood-crimson thorns and carnivorous vines (NEVER wooden Treants like Giants)"
        if element == "Ice":
            return "CONFLICT OVERRIDE (Demons x Ice): frozen-abyss fiend with black-ice horns, frost-encrusted torment chains, and blue-grey frostbitten hide"
    if tribe == "Giants" and fid == 4:
        if element == "Fire":
            return "CONFLICT OVERRIDE (Treant x Fire): colossal charred coal-bark ancient tree-giant splitting with glowing internal hearth-embers and dry ash"
        if element == "Ice":
            return "CONFLICT OVERRIDE (Treant x Ice): petrified winter-tree giant encased in jagged crystalline frost and icicle boughs"
        if element == "Air":
            return "CONFLICT OVERRIDE (Treant x Air): wind-bent storm-peak tree-giant with swirling gale vortices around its gnarled boughs"
        if element == "Sand":
            return "CONFLICT OVERRIDE (Treant x Sand): petrified dry desert ironwood giant shedding cascading streams of sand from its roots"
    if tribe == "Insects":
        if element == "Ice":
            return "CONFLICT OVERRIDE (Insects x Ice): translucent crystalline cryo-carapace chitin with sharp frost ridges along every joint (NO flat blue recolor)"
        if element == "Fire":
            return "CONFLICT OVERRIDE (Insects x Fire): scorched obsidian-chitin shell with glowing thermal veins and ember-edged wings"
        if element == "Water":
            return "CONFLICT OVERRIDE (Insects x Water): amphibious coral-plated chitinous arthropod with finned jointed limbs"
    if tribe == "Abyssals":
        if element == "Nature":
            return "CONFLICT OVERRIDE (Abyssals x Nature): alien cosmic parasitic spores and impossible crystalline-root tendrils erupting from void-flesh or fractured mirrors"
        if element == "Sand":
            return "CONFLICT OVERRIDE (Abyssals x Sand): dry sand-vortex kraken or living quicksand ooze emerging from a sinking desert funnel (ZERO ocean moisture)"
        if element == "Light":
            return "CONFLICT OVERRIDE (Abyssals x Light): fractured mirrors and eldritch prisms refracting harsh distorted blinding white rays"
    if tribe == "Celestials":
        if element == "Dark":
            return "CONFLICT OVERRIDE (Celestials x Dark): eclipse and dead-star celestial with ash-grey feathered wings, pitch-black eclipse halo rimmed in pale gold, and extinguished starlight"
        if element == "Sand":
            return "CONFLICT OVERRIDE (Celestials x Sand): wind-scoured desert-sanctum celestial in sand-eroded ivory plate amidst swirling golden dune gusts"
    return None

# ============================================================================
# 6. POSITIVE VISUALIZABLE SKILL HOOK EXTRACTOR (Strict Filter)
# ============================================================================
POSITIVE_SKILL_VISUALS: list[tuple[str, str, set[str]]] = [
    ("burn", "trailing dry glowing embers and scorched heat-sparks from its strike", {"Water", "Ice"}),
    ("bleed", "serrated jagged claws or notched crimson-stained edges built to tear", set()),
    ("poison", "dripping venomous ichor glistening along fangs, mandibles, or blade edge", set()),
    ("freeze", "jagged frost-crystals erupting at the impact point to lock foes in ice", {"Fire"}),
    ("root", "erupting snaring vines, chains, or stone tendrils gripping the ground beneath", set()),
    ("cocoon", "glistening defensive silk-strands or hardened chrysalis plates sheathing its flanks", set()),
    ("contagion", "drifting eerie spores or creeping dark-mist wisps radiating outward", set()),
    ("mirror", "floating razor-sharp fractured mirror-shards reflecting distorted light", set()),
    ("blood_pact", "glowing crimson pact-seals etched across its armor or hide", set()),
    ("double_strike", "blurred twin-strike motion arcs signaling relentless double attacks", set()),
    ("cleave", "wide sweeping arc of kinetic force tearing across the foreground", set()),
    ("pierce", "concentrated armor-piercing lance-point or glowing focal impact tip", set()),
    ("stealth", "partially dissolving into low drifting shadow-mist as it stalks", set()),
    ("taunt", "commanding defiant roar or planted vanguard weapon drawing all attention", set()),
    ("bounce", "forceful shockwave gust or surging current primed to hurl foes backward", set()),
    ("revive", "swirling soul-wisps rising from fractured ground at its feet", set()),
    ("heal", "warm restorative wisps of luminous energy cradling its stance", set()),
]

NEGATION_WORDS = ("immune", "immunity", "prevent", "resist", "cannot_be", "anti_", "block_freeze", "negate", "nullify_dmg")


def extract_positive_skill_hook(card: dict[str, Any]) -> str | None:
    ops_raw = str(card.get("v2_ops_json") or "").lower()
    if not ops_raw or ops_raw == "{}":
        return None
    elem = card.get("element", "")
    # Parse only actual op kinds, ignoring any immunity/negation kinds
    try:
        ops_obj = json.loads(card.get("v2_ops_json") or "{}")
    except Exception:
        return None
    kinds: list[str] = []
    for bucket in ("passives", "actives"):
        for item in ops_obj.get(bucket, []) or []:
            k = str(item.get("kind", "")).lower()
            if not k or any(neg in k for neg in NEGATION_WORDS):
                continue
            kinds.append(k)
    joined = " ".join(kinds)
    for token, visual_phrase, forbidden_elems in POSITIVE_SKILL_VISUALS:
        if elem in forbidden_elems:
            continue
        if token in joined:
            return visual_phrase
    return None


# ============================================================================
# 7. STAT PROFILE CLASSIFIER (Exclusive Priority Order)
# ============================================================================
def classify_stat_profile(atk: int, defense: int, avg_atk: float, avg_def: float) -> tuple[str, str]:
    hi_atk_12 = atk >= avg_atk * 1.12
    hi_def_12 = defense >= avg_def * 1.12
    if hi_atk_12 and hi_def_12:
        return (
            "Titan Bruiser",
            "overwhelming dual-threat physique combining massive thick multi-layered defensive plating with terrifyingly oversized lethal weaponry or crushing jaws",
        )
    if atk >= avg_atk * 1.15:
        return (
            "Apex Offense",
            "visibly hyper-lethal offensive build with oversized or twin razor-sharp weapons, elongated tearing claws/fangs, taut predatory musculature, and concentrated killing-blow intensity",
        )
    if defense >= avg_def * 1.15:
        return (
            "Colossal Fortress",
            "visibly monumental defensive bulk with heavy multi-layered armor plates, thick reinforced carapace or stone-hard hide, and a broad immovable bulwark silhouette (NO generic hand-shield hiding the body)",
        )
    return (
        "Tactical Balanced",
        "well-proportioned battle-ready silhouette balancing agility, armor, and role craftsmanship",
    )


# ============================================================================
# 8. PROMPT ASSEMBLER + BUILT-IN QA AUDITOR
# ============================================================================
GLOBAL_EXCLUSIONS = (
    "NO children, NO kids, NO young teens, NO untransformed plain zoo/wildlife animals, NO cheap recolor, "
    "NO 3D CGI plastic render, NO photorealism/photography, NO cartoon, NO anime/manga, NO comic black outlines, NO cel-shading, "
    "NO modernity or steampunk/industrial tech (NO rails, chimneys, steam pipes, gears, goggles), "
    "NO resemblance to any real-world country flags, national/religious/political emblems, or real-world civilizations/historical armor "
    "(NO Pharaonic/hieroglyphics, NO Samurai/Katana/Oni, NO Vikings/Hoplites/Gladiators, NO Eastern Chinese dragons), "
    "NO competing game logos, icons, or iconic franchise monsters (NO D&D Beholders/Mind-Flayers/Driders/Yuan-Ti, NO Balrog, "
    "NO MTG/Yu-Gi-Oh/Hearthstone/Warhammer/Elden Ring/Pokemon/LoL lookalikes), NO text, readable letters, numbers, borders, frames, or watermarks."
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
    role = card.get("role") or "Attacker"
    tier = int(card.get("tier_num") or 1)
    atk = int(card.get("atk") or 0)
    defense = int(card.get("def") or 0)
    win_path = card.get("win_path") or "Element"

    if role == "Evolving":
        mcat = f"Evolving_S{stage}"
    elif is_ab_stance_card(card):
        mcat = "AB_Stance"
    else:
        mcat = "Regular"

    ar_entry = ar_map.get(cid, {})
    en_name = str(ar_entry.get("en") or card.get("name") or f"Card #{cid}").strip()
    ar_name = str(ar_entry.get("name") or "").strip()
    display_name = f"{en_name} | {ar_name}" if ar_name else en_name

    clan_info = CLAN_ANCHORS[tribe]
    elem_info = ELEMENT_DATA[element]

    sub_pool = FAMILY_SUBSPECIES.get((tribe, fid), [vfamily.lower()])
    sub_species = sub_pool[slot_idx % len(sub_pool)]

    id_pool = INDIVIDUAL_IDENTITIES[tribe]
    individual_identity = id_pool[(slot_idx + fid * 2 + tier) % len(id_pool)]

    palette_theme = pick_fitting_palette(tribe, element, slot_idx, fid)
    micro_biome = elem_info["biomes"][(slot_idx + fid * 3) % len(elem_info["biomes"])]
    camera_angle = APPROVED_CAMERAS[(slot_idx + tier) % len(APPROVED_CAMERAS)]

    # Motion variety (allow soaring/hovering for flying families on rotating slots)
    motions = list(MOTION_BY_ROLE.get(role, MOTION_BY_ROLE["Attacker"]))
    if (tribe, fid) in FLYING_FAMILIES:
        motions.append("soaring or diving dynamically through the air with sweeping momentum")
    motion_archetype = motions[(slot_idx + cid) % len(motions)]

    avg_atk, avg_def = tier_avgs[tier]
    stat_profile, stat_visual = classify_stat_profile(atk, defense, avg_atk, avg_def)
    conflict_rule = resolve_conflict_rule(tribe, fid, element)
    skill_hook = extract_positive_skill_hook(card) if mcat != "AB_Stance" else None

    # Princess / Face rule
    is_princess_slot = (tribe, fid) in PRINCESS_FAMILIES and any(
        w in sub_species.lower() for w in ("princess", "queen", "empress", "maiden", "countess", "lady", "noblewoman", "sorceress", "enchantress", "matriarch")
    )
    if is_princess_slot:
        face_clause = "graceful mature adult dark-fantasy woman (strictly mature adult, classic late-90s oil-painted noble features with luminous elemental eyes, NO anime, NO modern face, NO youthful/childlike traits)"
    else:
        face_clause = clan_info["face_rule"]

    # Special clauses for A/B Stance and Evolving S2/S3
    special_clause = ""
    if mcat == "AB_Stance":
        special_clause = (
            "DUAL-STANCE HIDDEN AMBUSH IDENTITY (A/B Card): visibly telegraph two contrasting tactical options — "
            "wielding paired contrasting implements or a split defensive/offensive coiled ambush posture ready to spring either hidden trap. "
        )
    elif mcat == "Evolving_S1":
        special_clause = (
            "EVOLUTION STAGE 1 (Base Form): establish a clean, iconic foundational silhouette and core anatomy that leaves clear visual headroom to escalate dramatically in Stage 2 and Stage 3. "
        )
    elif mcat == "Evolving_S2":
        special_clause = (
            f"EVOLUTION STAGE 2 (REFERENCING {cid}.jpg): preserve the exact same creature identity, face/mask, and core silhouette from Stage 1 ({cid}.jpg), "
            "but dramatically escalate its prestige, battle-forged armor/anatomy, physical grandeur, and surging elemental power to an awakened elite form. "
        )
    elif mcat == "Evolving_S3":
        special_clause = (
            f"EVOLUTION STAGE 3 APEX ASCENSION (REFERENCING {cid}_s2.jpg): preserve the unmistakable core creature identity from Stage 2 ({cid}_s2.jpg), "
            "now ascended to its supreme mythical apex form — maximum regal grandeur, awe-inspiring evolved anatomy, and cataclysmic elemental majesty while keeping the solo subject clearly readable at 75-80% of the frame. "
        )

    conflict_clause = f"{conflict_rule}. " if conflict_rule else ""
    skill_clause = f"Signature Ability Accent: {skill_hook}. " if skill_hook else ""

    # Tier escalation (boosted for S2/S3)
    eff_tier = min(7, tier + (1 if stage == 2 else (3 if stage == 3 else 0)))
    tier_clause = TIER_SCALE_TEXT[eff_tier]

    filename = f"{cid}.jpg" if stage == 1 else f"{cid}_s{stage}.jpg"
    asset_path = f"UnityGame/Assets/StreamingAssets/CardsArt/Monsters/{filename}"
    silhouette_desc = f"{stat_profile} | {sub_species} | {motion_archetype.split(' ')[0]}"

    prompt = (
        f"A classic 2D hand-painted dark-fantasy oil and acrylic painting (STRICT Vertical 3:4 portrait, w < h) "
        f"of a {element}-infused {tribe} {sub_species}. "
        f"Clan & Family DNA: {clan_info['anchor']}; {face_clause}; {clan_info['anti_overlap']}. "
        f"Individual Visual Identity: {individual_identity}. "
        f"Element-in-Anatomy: {elem_info['signature']}. {conflict_clause}"
        f"Build & Prestige: {stat_visual}; {tier_clause}. {special_clause}"
        f"Pose & Silhouette: {motion_archetype}, bold immediately readable silhouette at small mobile card thumbnail size. "
        f"{skill_clause}"
        f"Camera & Setting: {camera_angle} inside a {micro_biome}; background supports the creature without swallowing it. "
        f"Palette & Rendering: rich non-cliche oil palette of {palette_theme}; late-90s / early-2000s golden-age PC dark-fantasy masterwork "
        f"(Astral Masters, Spectromancer, HoMM III, classic 1999 MTG spirit), tactile visible oil brushstrokes, authentic physical materials, dramatic cinematic lighting. "
        f"Framing: single dominant solo focal subject filling 75-80% of the canvas (NO crowds; any rare secondary lore detail blurred in background and <=15%). "
        f"Strict Exclusions: {GLOBAL_EXCLUSIONS}"
    )

    return {
        "card_id": cid,
        "prompt_version": PROMPT_VERSION,
        "monster_category": mcat,
        "stage": stage,
        "filename": filename,
        "card_name": display_name,
        "en_name": en_name,
        "tribe": tribe,
        "element": element,
        "visual_family_id": fid,
        "visual_family": vfamily,
        "clan_visual_anchor": clan_info["anchor"],
        "element_visual_anchor": elem_info["signature"],
        "family_visual_anchor": f"{vfamily} -> {sub_species}",
        "sub_species": sub_species,
        "individual_visual_identity": individual_identity,
        "role": role,
        "tier_num": tier,
        "atk": atk,
        "def": defense,
        "stat_profile": stat_profile,
        "palette_theme": palette_theme,
        "micro_biome": micro_biome,
        "motion_archetype": motion_archetype,
        "camera_angle": camera_angle,
        "silhouette": silhouette_desc,
        "skill_hook": skill_hook,
        "conflict_rule": conflict_rule,
        "visual_prompt": prompt,
        "asset_path": asset_path,
        "art_status": "PILOT_READY",
    }


def select_pilot_30(regular_monsters: list[dict[str, Any]], tier_avgs: dict[int, tuple[float, float]]) -> list[tuple[dict[str, Any], int]]:
    """
    Selects 30 strictly REGULAR monsters (excluding A/B Stance, Evolving, Barriers):
    - Covers all 10 Tribes and all 10 Elements + both Element and Tribe win_paths
    - Covers multiple Fire palettes (anti-monochrome test)
    - Covers hard conflicts (Beasts#5 x Fire, Demons x Light, Demons x Water, Undead#7 x Light, Abyssals x Sand, Giants#4 x Fire, Insects x Ice, Celestials x Dark)
    - Covers T1, T4, T7, all 5 regular roles, Apex Offense, Colossal Fortress, Titan Bruiser
    """
    chosen: list[tuple[dict[str, Any], int]] = []
    used_ids: set[int] = set()

    def pick_one(predicate) -> dict[str, Any] | None:
        for c in regular_monsters:
            if c["id"] in used_ids:
                continue
            if predicate(c):
                used_ids.add(c["id"])
                chosen.append((c, 1))
                return c
        return None

    # 1. Hard conflict showcases (8 cards)
    pick_one(lambda c: c["tribe"] == "Beasts" and c.get("visualFamilyId") == 5 and c["element"] == "Fire")
    pick_one(lambda c: c["tribe"] == "Demons" and c["element"] == "Light")
    pick_one(lambda c: c["tribe"] == "Demons" and c["element"] == "Water")
    pick_one(lambda c: c["tribe"] == "Undead" and c.get("visualFamilyId") == 7 and c["element"] == "Light")
    pick_one(lambda c: c["tribe"] == "Abyssals" and c["element"] == "Sand")
    pick_one(lambda c: c["tribe"] == "Giants" and c.get("visualFamilyId") == 4 and c["element"] == "Fire")
    pick_one(lambda c: c["tribe"] == "Insects" and c["element"] == "Ice")
    pick_one(lambda c: c["tribe"] == "Celestials" and c["element"] == "Dark")

    # 2. Remaining tribes (Warriors, Mages, Hybrids) + remaining elements (Nature, Earth, Electric, Air)
    pick_one(lambda c: c["tribe"] == "Warriors" and c["element"] == "Electric")
    pick_one(lambda c: c["tribe"] == "Mages" and c["element"] == "Nature")
    pick_one(lambda c: c["tribe"] == "Hybrids" and c["element"] == "Earth")
    pick_one(lambda c: c["tribe"] == "Beasts" and c["element"] == "Air")

    # 3. Extra Fire cards to prove non-red/brown palette diversity (2 more Fire cards)
    pick_one(lambda c: c["element"] == "Fire" and c["tribe"] == "Mages")
    pick_one(lambda c: c["element"] == "Fire" and c["tribe"] == "Warriors")

    # 4. Stat extremes (Titan Bruiser, Apex Offense, Colossal Fortress) + Tier anchors (T1, T4, T7)
    pick_one(lambda c: c["atk"] >= tier_avgs[c["tier_num"]][0] * 1.12 and c["def"] >= tier_avgs[c["tier_num"]][1] * 1.12)
    pick_one(lambda c: c["tier_num"] == 1 and c["atk"] >= tier_avgs[1][0] * 1.15)
    pick_one(lambda c: c["tier_num"] == 1 and c["def"] >= tier_avgs[1][1] * 1.15)
    pick_one(lambda c: c["tier_num"] == 4 and c["atk"] >= tier_avgs[4][0] * 1.15)
    pick_one(lambda c: c["tier_num"] == 4 and c["def"] >= tier_avgs[4][1] * 1.15)
    pick_one(lambda c: c["tier_num"] == 7 and c["tribe"] == "Abyssals")
    pick_one(lambda c: c["tier_num"] == 7 and c["tribe"] == "Giants")
    pick_one(lambda c: c["tier_num"] == 7 and c["win_path"] == "Element")

    # 5. Adult Princess check + Role & Path diversity (T2, T3, T5, T6)
    pick_one(lambda c: c["tribe"] == "Celestials" and c.get("visualFamilyId") == 5 and c["tier_num"] >= 5)
    pick_one(lambda c: c["role"] == "Disruptor" and c["tier_num"] == 3 and c["win_path"] == "Tribe")
    pick_one(lambda c: c["role"] == "Support" and c["tier_num"] == 5 and c["win_path"] == "Element")
    pick_one(lambda c: c["role"] == "Assassin" and c["tier_num"] == 2 and c["win_path"] == "Tribe")
    pick_one(lambda c: c["role"] == "Defender" and c["tier_num"] == 6 and c["win_path"] == "Tribe")
    pick_one(lambda c: c["tribe"] == "Hybrids" and c["element"] == "Water")
    pick_one(lambda c: c["tribe"] == "Insects" and c["element"] == "Nature")
    pick_one(lambda c: c["tribe"] == "Undead" and c["element"] == "Dark" and c["tier_num"] >= 4)

    for c in regular_monsters:
        if len(chosen) >= 30:
            break
        if c["id"] not in used_ids:
            used_ids.add(c["id"])
            chosen.append((c, 1))

    return chosen[:30]


def export_excel(records: list[dict[str, Any]], out_xlsx: str, sheet_title: str) -> None:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = sheet_title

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
            f"REPLACE | {rec['tribe']} | {rec['element']} | F{rec['visual_family_id']} | "
            f"T{rec['tier_num']} {rec['role']} | {rec['stat_profile']} ({rec['atk']}/{rec['def']})"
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
    widths = {1: 8, 2: 14, 3: 11, 4: 16, 5: 44, 6: 34, 7: 110}
    for col_idx, w in widths.items():
        ws.column_dimensions[openpyxl.utils.get_column_letter(col_idx)].width = w

    wb.save(out_xlsx)


def audit_records(records: list[dict[str, Any]]) -> list[str]:
    issues: list[str] = []
    seen_palettes_in_elem: dict[str, set[str]] = collections.defaultdict(set)
    for r in records:
        p_low = r["visual_prompt"].lower()
        # Exclude the Strict Exclusions tail when checking positive body for forbidden element terms
        body = p_low.split("strict exclusions:")[0]
        elem = r["element"]
        for fw in ELEMENT_DATA[elem].get("forbidden_words", []):
            # Allow explicit negation phrases like "zero visible ocean water" or "no ocean"
            cleaned = re.sub(r"(zero|no)\s+[a-z0-9\-\/ ]{0,25}" + re.escape(fw), "", body)
            if re.search(rf"\b{re.escape(fw)}\b", cleaned):
                issues.append(f"#{r['card_id']} ({elem}): unexpected term '{fw}' in prompt body")
        seen_palettes_in_elem[elem].add(r["palette_theme"])
    return issues


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Monster Visual DNA manifest & Excel for Card_Art_Assistant.")
    parser.add_argument("--mode", choices=("pilot", "full"), default="pilot")
    args = parser.parse_args()

    with open(CARDS_JSON, "r", encoding="utf-8") as f:
        cards = json.load(f)["cards"]
    with open(CARDS_AR_JSON, "r", encoding="utf-8") as f:
        ar_list = json.load(f)["cards"]
    ar_map = {int(c["id"]): c for c in ar_list}

    attack_monsters = [
        c for c in cards
        if c.get("card_type") == "monster" and not c.get("is_barrier") and (c.get("atk", 0) or 0) > 0
    ]
    regular_monsters = [
        c for c in attack_monsters
        if c.get("role") != "Evolving" and not is_ab_stance_card(c)
    ]

    # Compute Tier averages strictly from Regular (730) so A/B & Evolving do not skew Regular stats
    by_tier = collections.defaultdict(list)
    for c in regular_monsters:
        by_tier[int(c["tier_num"])].append((int(c["atk"]), int(c["def"])))
    tier_avgs = {
        t: (sum(x[0] for x in vals) / len(vals), sum(x[1] for x in vals) / len(vals))
        for t, vals in by_tier.items()
    }

    # Deterministic per-(tribe, visualFamilyId) slot counter for zero repetition
    fam_counters: dict[tuple[str, int], int] = collections.defaultdict(int)
    records: list[dict[str, Any]] = []

    if args.mode == "pilot":
        selected = select_pilot_30(regular_monsters, tier_avgs)
        # Keep same slot_idx for S1/S2/S3 of the same evolving card
        card_slot_cache: dict[int, int] = {}
        for c, stage in selected:
            cid = int(c["id"])
            key = (c["tribe"], int(c.get("visualFamilyId") or 1))
            if cid not in card_slot_cache:
                card_slot_cache[cid] = fam_counters[key]
                fam_counters[key] += 1
            records.append(build_manifest_record(c, ar_map, tier_avgs, card_slot_cache[cid], stage=stage))
        out_json = os.path.join(DOCS_DIR, "monster_visual_manifest_pilot30.json")
        out_xlsx = os.path.join(DOCS_DIR, "Monsters_Visual_DNA_Pilot30_Replace.xlsx")
        sheet_title = "Pilot_30_Visual_DNA"
    else:
        attack_monsters.sort(key=lambda x: int(x["id"]))
        for c in attack_monsters:
            key = (c["tribe"], int(c.get("visualFamilyId") or 1))
            s_idx = fam_counters[key]
            fam_counters[key] += 1
            if c.get("role") == "Evolving":
                for st in (1, 2, 3):
                    records.append(build_manifest_record(c, ar_map, tier_avgs, s_idx, stage=st))
            else:
                records.append(build_manifest_record(c, ar_map, tier_avgs, s_idx, stage=1))
        out_json = os.path.join(DOCS_DIR, "monster_visual_manifest.json")
        out_xlsx = os.path.join(DOCS_DIR, "Monsters_Visual_DNA_880_Replace.xlsx")
        sheet_title = "Monsters_880_Visual_DNA"

    issues = audit_records(records)
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(
            {
                "prompt_version": PROMPT_VERSION,
                "mode": args.mode,
                "total_rows": len(records),
                "category_counts": dict(collections.Counter(r["monster_category"] for r in records)),
                "records": records,
            },
            f,
            ensure_ascii=False,
            indent=2,
        )
    export_excel(records, out_xlsx, sheet_title)

    print(f"Generated {len(records)} rows ({args.mode})")
    print("Categories:", dict(collections.Counter(r["monster_category"] for r in records)))
    print("Tribes covered:", len({r["tribe"] for r in records}), "/ 10")
    print("Elements covered:", len({r["element"] for r in records}), "/ 10")
    print("Fire palettes used:", sorted({r["palette_theme"] for r in records if r["element"] == "Fire"}))
    print("Stat profiles:", dict(collections.Counter(r["stat_profile"] for r in records)))
    print("Conflicts covered:", sum(1 for r in records if r["conflict_rule"]))
    print("QA Audit issues:", len(issues))
    for iss in issues[:10]:
        print("  ISSUE:", iss)
    print("JSON:", out_json)
    print("XLSX:", out_xlsx)


if __name__ == "__main__":
    main()
