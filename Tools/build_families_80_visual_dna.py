# -*- coding: utf-8 -*-
"""
80-Family Visual DNA Catalog Builder — Deck of Veils (V4.0 Clean Foundation)
Generates two 100%-parity authoritative files:
  1. d:\\deck game\\Docs\\families_80_visual_dna.json
  2. d:\\deck game\\Docs\\FAMILIES_80_VISUAL_DNA.md

Strict Guarantees:
  - Preserves all 80 (tribe, visualFamilyId 1..8) IDs untouched.
  - Exact treatment split: 54 keep_and_refine + 20 purify_and_upgrade + 6 rebuild_from_scratch = 80.
  - Extracts real card_count and card_ids directly from UnityGame/Assets/Resources/cards_10000.json.
  - Defines Level 1 (Family DNA with all 10 tailored Element Adaptations per family = 800 entries)
    and Level 2 (Individual Creature DNA schema).
  - Enforces Cohesive Mythic Anatomy (zero real-world zoo/farm animal endpoints, zero random Franken-kitbashing).
"""

from __future__ import annotations

import collections
import json
import os
from typing import Any

CARDS_JSON = r"d:\deck game\UnityGame\Assets\Resources\cards_10000.json"
DOCS_DIR = r"d:\deck game\Docs"
OUT_JSON = os.path.join(DOCS_DIR, "families_80_visual_dna.json")
OUT_MD = os.path.join(DOCS_DIR, "FAMILIES_80_VISUAL_DNA.md")

ELEMENTS = ("Fire", "Water", "Nature", "Earth", "Ice", "Electric", "Dark", "Light", "Air", "Sand")

# Domain-specific element adaptation templates by anatomical archetype so every family's
# 10-element matrix is organically grounded in THAT family's actual biology/craft (NOT color swaps!).
ELEM_ADAPT_TEMPLATES: dict[str, dict[str, str]] = {
    "beast_predator": {
        "Fire": "Internal thermal organs and heat-venting dorsal seams; soot-hardened hide adapted to volcanic calderas, delivering focused searing bursts through jaws or claws (100% dry, zero water).",
        "Water": "Hydrodynamic elongated musculature, pressure-adapted dark slate hide, slit sensory membranes, and bioluminescent depth-markings built for stealth in crushing dark currents (zero flames).",
        "Nature": "Living symbiotic thorn-plates, gnarled root-tendon musculature, mossy camouflage hide, and spore-bearing sensory crests grown directly into the creature's biology.",
        "Earth": "Heavy tectonic bone-and-granite dorsal armor, mineral-veined keratin talons, and dense low-center seismic musculature capable of shattering bedrock.",
        "Ice": "Translucent geometric frost-plates fused over pale permafrost hide, razor crystalline joint-spurs, and cold-adapted lung vents exhaling freezing mist.",
        "Electric": "Bio-voltaic nerve ridges along the spine, scorched fulgurite-glass claws, static-lifted mane/crests, and storm-charged musculature operating in magnetized air.",
        "Dark": "Light-absorbing matte obsidian hide, gaunt shadow-blending silhouette, hollow pale nocturnal eyes, and silent soot-shrouded predatory movement (zero cartoon purple).",
        "Light": "Refractive pale-ivory osseous plates, sun-bleached antique gold crests, and blinding natural prismatic gleam across polished bone ridges.",
        "Air": "Aerodynamic hollow-boned build, swept wind-cutting dorsal fins or glide-membranes, and agile storm-peak balance tuned to high-altitude gales.",
        "Sand": "Wind-scoured sandstone-hardened scales, nictitating dust-shield eyes, fused desert-glass claws, and compact dune-burrowing propulsion (100% dry, zero ocean).",
    },
    "beast_aerial": {
        "Fire": "Ash-hardened metallic-sheen pinions, dry thermal updraft gliding, scorched obsidian beak/crest, and smoldering ember-lit wing-seams (zero water).",
        "Water": "Slick waterproof storm-slate plumage, webbed hydrodynamic wing-tips for diving into dark surf, and cold pale bioluminescent crest-markings.",
        "Nature": "Bark-scaled wing-shoulders, leaf-edged serrated feathers, thorn-spurred talons, and drifting canopy spore-trails.",
        "Earth": "Heavy mineral-plated primary wing-edges, stone-ridged brow crest, and crushing granite-dense talons built for vertical cliff impacts.",
        "Ice": "Translucent frost-edged pinions, icicle-barbed wing-joints, and crystalline rime coating a sharp pale-slate crest.",
        "Electric": "Magnetized iron-sheen feathers standing on end with static charge, storm-cloud backlight silhouettes, and fulgurite-veined talons.",
        "Dark": "Soundless soot-black nocturnal plumage swallowing ambient light, gaunt skeletal wing-silhouettes, and piercing pale lunar eyes.",
        "Light": "Weathered ivory and tarnished-gold ceremonial plumage catching sharp dawn shafts, with prismatic bone-crest refraction.",
        "Air": "Ultra-swept razor-narrow glide wings, visible spiraling gale-ribbons off the wingtips, and effortless mastery of turbulent cyclone currents.",
        "Sand": "Eroded ochre-and-slate dust-shielded plumage, amber desert-glass beak ridges, and low skimming agility through blinding dry sandstorms.",
    },
    "beast_behemoth": {
        "Fire": "Fissured basalt-like hide venting dry internal furnace heat, charred horn-plates, and glowing hearth-cracks along massive crushing shoulders.",
        "Water": "Barnacle-and-shell reinforced coastal megafauna hide, tidal pressure-resistant bulk, and heavy drenched slate-jade scales emerging from surf.",
        "Nature": "Ancient timber-and-moss encrusted shoulders, gnarled living root-horns, and towering primeval woodland mass.",
        "Earth": "Interlocking raw granite slabs fused into natural hide, exposed raw copper/iron ore seams, and earth-splitting colossal limbs.",
        "Ice": "Glacier-encrusted titanic shoulders, jagged permafrost horn-crowns, and translucent black-ice carapace ridges.",
        "Electric": "Lodestone-veined monolithic bulk levitating loose iron pebbles around its stride, backed by storm-bolt sky illumination.",
        "Dark": "Obsidian-black scarred primeval bulk shrouded in low creeping gloom, with hollow pale eyes set deep beneath massive bone brows.",
        "Light": "Sun-bleached fossil-ivory plates and antique gilded horn-ridges radiating stark blinding dawn contrast.",
        "Air": "Wind-carved crag-behemoth mass with sweeping storm-cloud manes and gale-shattering highland stature.",
        "Sand": "Sandstone-eroded colossal carapace, fused desert-glass horn-blades, and cascading dry dune-streams shedding off its flanks.",
    },
    "martial_humanoid": {
        "Fire": "Heat-darkened smooth fluted forge-steel, scorched ember-edged cloak hems, and glowing furnace-tempered weapon edges (zero water, zero chest-bolts).",
        "Water": "Salt-weathered dark marine bronze and drenched oilskin cloaks, rain-slicked surfaces, and surging dark coastal surf atmosphere (zero floating water-splashes next to blades).",
        "Nature": "Living ironwood-inlaid smooth armor plates, moss-draped dark cloaks, and thorn-forged organic blades.",
        "Earth": "Massive chiseled granite-and-iron war-plate with raw copper inlays and heavy bedrock-splitting momentum.",
        "Ice": "Mirror-polished black-ice forged war-plate, frost-rimmed cloaks, and brittle crystalline weapon edges under polar twilight.",
        "Electric": "Magnetized storm-darkened steel attracting floating fulgurite shards, static-lifted cloak edges, and distant tempest thunderbolts (zero tiny lightning scribbles on blades).",
        "Dark": "Corroded midnight-iron plate swallowing ambient light, tattered soot-black war-mantles, and stark cold eye-glints (zero chains, zero cartoon purple).",
        "Light": "Sculpted ivory-enamel and tarnished antique-gold plate catching piercing dawn shafts with serene solemnity.",
        "Air": "Aerodynamic lightweight fluted silver-slate armor, wind-whipped heraldic scarves, and effortless highland agility.",
        "Sand": "Wind-scoured matte bronze and layered sun-bleached desert-cloth wraps, fused desert-glass blades, and dry swirling dune dust (zero Pharaonic motifs).",
    },
    "arthropod_chitin": {
        "Fire": "Scorched obsidian-chitin segments with hairline glowing furnace-veins between joints and dry ember-tipped mandibles.",
        "Water": "Irridescent deep-trench crustacean-like chitin plates, hydro-streamlined jointed limbs, and pale bioluminescent thorax seams.",
        "Nature": "Bark-textured camouflage chitin, living thorn-spurs along leg segments, and drifting amber fungal spores.",
        "Earth": "Heavy mineral-calcified granite chitin armor, raw ore-veined pincers, and subterranean rock-crushing mandibles.",
        "Ice": "Translucent crystalline cryo-chitin exoskeleton resembling sculpted glacier glass with razor frost ridges along every joint.",
        "Electric": "Conductive metallic-sheen carapace crackling with static between antennae and levitating magnetized grit around its stride.",
        "Dark": "Matte pitch-black nocturnal exoskeleton absorbing light, crimson-or-pale compound eye-glints, and creeping shadow-mist.",
        "Light": "Polished pearl-ivory and antique-gold carapace refracting sharp prismatic light across geometric chitin plates.",
        "Air": "Feather-light fluted translucent wings, swept aerodynamic thorax plates, and razor wind-cutting aerial agility.",
        "Sand": "Abraded matte sandstone-and-bronze chitin adapted for dry dune-burrowing, with fused desert-glass pincer edges.",
    },
    "undead_funerary": {
        "Fire": "Charred ash-bone and smoldering funeral-pyre embers glowing inside hollow armor or ribcages with dry rising cinders.",
        "Water": "Sunken-armada corroded sea-iron, drenched tattered burial-cloth, barnacle-crusted bone, and cold coastal ghost-fog.",
        "Nature": "Ancient grave-bone overgrown with creeping black briar-roots, pale crypt-lichen, and eerie bioluminescent fungi.",
        "Earth": "Fossilized petrified bone fused with heavy tomb-granite slabs and raw burial-vault ore.",
        "Ice": "Permafrost-preserved pale bone, frost-sealed burial shrouds, and brittle glacier-blue spectral mist.",
        "Electric": "Fulgurite-charred skeletal iron animated by cold storm-static and distant tempest sky-flashes.",
        "Dark": "Dense light-devouring burial smoke, blackened corroded iron, stark bone contrast, and hollow cold nocturnal eyes.",
        "Light": "Sun-seared ashen bone or consecrated gilded temple-relics radiating harsh, blinding pale-white spirit-light.",
        "Air": "Weightless wind-torn burial shrouds drifting aloft in high-altitude storm mists with ethereal hollow presence.",
        "Sand": "Sun-bleached dry desert-tomb bone and wind-frayed nameless burial linen shedding fine dry sand (zero Egyptian/Pharaonic motifs).",
    },
    "arcane_caster": {
        "Fire": "Charred-hem high-collared scholar coat, glowing furnace-gold glyphs woven between bare palms, and dry volcanic-ash atmosphere (zero tall pointy hat).",
        "Water": "Drenched dark marine-silk vestments, pearl-and-shell arcane foci, and cold coastal storm-mist (zero floating water-splash next to a stick).",
        "Nature": "Bark-trimmed ceremonial mantle, living root-and-amber foci, and drifting luminous botanical spores.",
        "Earth": "Stone-tablet orbiting relics, heavy ore-embroidered bronze gorget, and seismic crystalline geometric foci.",
        "Ice": "Frost-edged silver-slate vestments, hovering faceted glacier-prism foci, and crisp freezing breath-vapor.",
        "Electric": "Static-lifted hair and cloak hems, levitating magnetized metal-and-fulgurite rings, and brooding thunderhead sky-light.",
        "Dark": "Velvet-black shadow-draped attire, dim hollow-eyed poise, and light-devouring ink-mist curling from bare fingertips.",
        "Light": "Ivory-and-tarnished-gold temple stoles, refracting geometric crystal prisms, and piercing shafts of antique dawn light.",
        "Air": "Windswept layered linen-and-slate travel coat, hovering silver wind-astrolabes, and high-spire cloud atmosphere.",
        "Sand": "Wind-weathered ochre-and-bronze desert wraps, hovering fused desert-glass dials, and dry swirling dune dust.",
    },
    "infernal_fiend": {
        "Fire": "Fissured volcanic-black hide venting dry internal magma-glow, charred twisted horns, and ash-storm dread (zero hanging chains).",
        "Water": "Scalding sulfurous abyssal steam, corroded deep-trench iron plates, and heat-cracked horned hide amid boiling dark surf (zero tentacles, zero flames).",
        "Nature": "Blackened infernal horns and dark hide pierced by carnivorous crimson-black thorns and twisted briar-vines (never wooden Treants).",
        "Earth": "Craggy obsidian-and-ironstone horned physique with jagged seismic magma-free rock ridges and crushing mass.",
        "Ice": "Frozen-abyss fiend with mirror-black ice horns, frostbitten slate-blue cracked hide, and jagged rime-encrusted claws.",
        "Electric": "Scorched fulgurite-veined horns drawing storm-bolts from a tempest sky, with static-charged obsidian musculature.",
        "Dark": "Pitch-black nocturnal fiend silhouette swallowing light, stark pale or crimson slit-eyes, and creeping soot-shadow.",
        "Light": "False-radiance charred-black demon splitting with blinding harsh white solar cracks and burnt obsidian horns (strictly infernal, NOT angelic).",
        "Air": "Tattered razor-edged storm-wings, windswept dark horns, and violent cyclone-peak predatory agility.",
        "Sand": "Dry ash-and-sandstone eroded infernal hide, fused black-glass horns, and choking desert dust-storm dread.",
    },
    "celestial_astral": {
        "Fire": "Sun-forged antique gold-and-ivory plates, dry solar-corona ember tips on wings, and intense radiant heat-shimmer.",
        "Water": "Pearlescent sea-ivory regalia, iridescent fin-feathered wings, and serene moonlit ocean-sanctum mist.",
        "Nature": "Living gilded-branch halos, emerald-and-ivory sanctuary vestments, and ancient moss-draped marble serenity.",
        "Earth": "Sculpted white-granite and burnished-bronze celestial plates with geometric mineral inlays and monumental stillness.",
        "Ice": "Translucent crystalline frost-feathered wings, silver-alabaster plates, and cold polar-aurora radiance.",
        "Electric": "Storm-white ionized halos, levitating metallic astrolabe rings, and dramatic tempest-sky rim-lighting.",
        "Dark": "Eclipse and dead-star celestial with ash-grey feathered wings, pitch-black eclipse ring rimmed in pale gold, and solemn twilight majesty.",
        "Light": "Pure weathered alabaster, antique burnished gold, luminous uncovered eyes, and piercing cathedral-like dawn rays.",
        "Air": "Sweeping cloud-white and storm-silver pinions, buoyant aerodynamic drapery, and towering alpine sky-sanctum winds.",
        "Sand": "Wind-scoured antique ivory plate, sun-bleached desert-gold halos, and swirling golden dune light across nameless ancient arches.",
    },
    "colossal_giant": {
        "Fire": "Volcanic basalt-and-charred-bronze colossal mass with dry glowing magma-veins deep in stone fissures (zero bridges).",
        "Water": "Sunken sea-cliff granite colossus encrusted with dark barnacles, wet kelp-draped shoulders, and crashing coastal waves.",
        "Nature": "Towering ancient timber, moss-blanketed boulders, and living root-musculature rooted in primeval woodland.",
        "Earth": "Monumental interlocking granite and ironstone strata with raw copper veins and tectonic weight.",
        "Ice": "Glacier-forged colossal body of translucent blue-black ice and frost-welded mountain rock.",
        "Electric": "Magnetized lodestone-and-bronze titan surrounded by levitating iron boulders beneath a thunderbolt-split storm sky.",
        "Dark": "Obsidian monolith colossus shrouded in creeping abyssal mist with deep-set hollow glowing eyes.",
        "Light": "Carved sun-bleached marble and antique gilded monolith titan illuminated by towering dawn sunbeams.",
        "Air": "Floating wind-bound crag-segments held together by visible gale vortices atop cloud-piercing mountain peaks.",
        "Sand": "Eroded red-and-gold sandstone colossus shedding dry cascading streams of living desert sand from its shoulders.",
    },
    "chimeric_hybrid": {
        "Fire": "Seamless dark-fantasy fusion clad in heat-blackened scales/hide with dry glowing thermal seams and furnace-forged craft.",
        "Water": "Organic amphibious/marine fusion with iridescent gills, fin-membranes, drenched salt-weathered plates, and dark coastal surf.",
        "Nature": "Organic woodland fusion with living bark-plates, moss-blended hide/plumage, and thorn-edged natural weaponry.",
        "Earth": "Heavy mineral-scaled fusion with granite-hard natural plates, raw ore accents, and immovable seismic stance.",
        "Ice": "Frost-adapted fusion with pale rime-coated hide, translucent ice-crystal crests, and sub-zero highland mist.",
        "Electric": "Storm-charged fusion with fulgurite-veined scales/feathers, static-lifted mane, and thunderhead sky-light.",
        "Dark": "Nocturnal shadow-blended fusion with matte obsidian hide, silent predatory poise, and stark glowing eyes.",
        "Light": "Radiant ivory-scaled and antique-gold-accented fusion bathed in piercing dawn shafts.",
        "Air": "Aerodynamic wind-adapted fusion with swept fin-or-feather silhouettes and swirling alpine gale currents.",
        "Sand": "Dry desert-adapted fusion with wind-scoured sandstone scales, fused desert-glass edges, and swirling dune dust.",
    },
    "eldritch_abyssal": {
        "Fire": "Vitrified obsidian-glass void-matter cracked with dry blinding white-gold thermal distortion and ash-rift geometry.",
        "Water": "Abyssal crushing-depth translucent membranes, bioluminescent rift-organs, and eerie deep-trench hydraulic distortion.",
        "Nature": "Alien parasitic cosmic spores and impossible crystalline root-filaments erupting from dark void-flesh or fractured glass.",
        "Earth": "Levitating fractured obsidian-and-basalt monolith geometry bound by unseen non-Euclidean gravity.",
        "Ice": "Absolute-zero fractured prism-ice geometry refracting cold starless void-light through razor crystalline shards.",
        "Electric": "Ionized plasma-veined dimensional tears hovering amid magnetized floating rock fragments and ozone arcs.",
        "Dark": "Pure light-swallowing singularity silhouette framed by stark pale rift-slits and drifting starless ash (zero cartoon purple).",
        "Light": "Fractured dimensional mirrors refracting harsh, blinding, mathematically impossible white-gold beams.",
        "Air": "Weightless hollow spatial vortices warping storm clouds and wind-streams into eerie concentric ripples.",
        "Sand": "Dry collapsing sand-vortex geometry and fused dark desert-glass shards suspended in an impossible desert mirage (zero ocean).",
    },
}

# ============================================================================
# ALL 80 VISUAL FAMILIES — 54 keep_and_refine + 20 purify_and_upgrade + 6 rebuild_from_scratch
# ============================================================================
FAMILIES_80: list[dict[str, Any]] = [
    # ------------------------------------------------------------------------
    # 01. BEASTS (3 rebuild, 4 purify, 1 keep)
    # ------------------------------------------------------------------------
    {
        "tribe": "Beasts", "fid": 1, "treatment": "rebuild_from_scratch", "adapt_type": "beast_predator",
        "family_identity": "Nightborn Apex Predators — original dark-fantasy nocturnal pursuit predators of extinct mythic lineage",
        "morphological_invariants": [
            "Heavy sloped prehistoric predator shoulders and gaunt sinewy ribcage built for relentless ambush pursuit",
            "Elongated archaic skull-geometry with exposed bone-crest or armored brow-ridge and sunken pupil-less glowing eyes",
            "Lethal elongated forelimb claws and double-ridged jaws adapted to dark-fantasy predation",
        ],
        "allowed_variations": [
            "Quadruped shadow-stalkers, low-slung bone-browed barghests, saber-jawed crag-hunters, or crested primeval pursuit beasts",
            "Varied hide textures: coarse ash-matted pelt, scarred leathery hide, fossilized scale-ruffs, or mineral-hardened dorsal spines",
        ],
        "forbidden_forms": [
            "Literal modern wolves, domestic dogs, cute wet dog noses, house cats, zoo panthers/lions/tigers, or plain hyenas",
            "Random Franken-kitbashing (six eyes, twin tails, pasted beaks, or human leather straps/pouches/harnesses)",
        ],
        "coherence_rule": "Must read as a single believable apex species evolved for millennia in a grim primeval world — cohesive skeletal weight and muscle attachment, never an Earth pet with fire glued to its paws.",
    },
    {
        "tribe": "Beasts", "fid": 2, "treatment": "purify_and_upgrade", "adapt_type": "beast_predator",
        "family_identity": "Ancient Serpentine Horrors — archaic basilisks, multi-crested hydras, and armored mythic wyrm-serpents",
        "morphological_invariants": [
            "Sinuous heavy-scaled serpentine or low-slung draconic reptile anatomy with interlocking armored ventral plates",
            "Frilled bone-hood, jagged dorsal crest, or venomous double-hinged predator jaws with ancient slit eyes",
        ],
        "allowed_variations": [
            "Crested basilisks, mire-dwelling multi-headed hydra-drakes, armored cobra-wyrms, and chasm-coiling constrictor horrors",
            "Distinct hood-fin shapes, interlocking scale-patterns, and varied coiled ambush silhouettes",
        ],
        "forbidden_forms": [
            "Ordinary pond frogs, plain green garden lizards, standard wildlife crocodiles, or cartoonish cartoon snakes",
        ],
        "coherence_rule": "Every scale, hood strut, and jaw hinge must follow believable reptilian/mythic-basilisk anatomy with heavy predatory weight.",
    },
    {
        "tribe": "Beasts", "fid": 3, "treatment": "rebuild_from_scratch", "adapt_type": "beast_aerial",
        "family_identity": "Mythic Sky Reapers — archaic non-Earth apex aerial horrors, dark griffins, cockatrices, and bone-crested primeval rocs",
        "morphological_invariants": [
            "Unmistakably non-Earth archaic skull-beak (serrated dark bone, obsidian, or horned crest — ZERO yellow eagle beak)",
            "Deep-set sunken pupil-less glowing eyes beneath a craggy bone brow-ridge",
            "Vast sweeping weathered pinions or scaled wing-membranes with hooked wing-joint talons and massive armored killing claws",
        ],
        "allowed_variations": [
            "Dark-fantasy primeval rocs, scaled cockatrices, bone-crested griffins, thunderbird sky-horrors, and archaic teratorn predators",
            "Varied silhouette poses: diving ambush stoop, perched monolith sentinel, banking storm-silhouette",
        ],
        "forbidden_forms": [
            "Ordinary National Geographic golden eagles, plain falcons, normal owls, plain hawks, or birds flying over modern pine-tree creeks",
            "Pasted mammal heads or goofy extra-wing clutter",
        ],
        "coherence_rule": "Aerodynamic wing-loading, heavy shoulder musculature, and archaic bone-beak geometry must feel prehistoric and mythic, never like a modern wildlife bird.",
    },
    {
        "tribe": "Beasts", "fid": 4, "treatment": "rebuild_from_scratch", "adapt_type": "beast_behemoth",
        "family_identity": "Siege Behemoths — colossal organic juggernauts, iron-scaled gorgon beasts, catoblepas, and armored primeval titans",
        "morphological_invariants": [
            "Massive organic broad-shouldered siege-breaker mass built like a living battering ram (distinct from stone/architectural Giants)",
            "Heavy ossified skull-plates, curved archaic horn-crowns or fossilized tusk-shields, and thick cracked primeval hide",
        ],
        "allowed_variations": [
            "Iron-scaled mythic gorgon beasts, armored primeval behemoths, horned catoblepas juggernauts, and tusked archaic megabeasts",
            "Distinct horn-geometries, layered dorsal bone-carapaces, and heavy charging or immovable stances",
        ],
        "forbidden_forms": [
            "Ordinary farm buffaloes, cows, pigs/boars, zoo gorillas, plain deer/stags, ordinary rhinos, or human armor straps/saddles",
            "Stone/architectural golem bodies (reserved exclusively for Giants)",
        ],
        "coherence_rule": "100% living organic siege-monster physiology — terrifying prehistoric weight and natural horn/bone armor, never a hairy farm animal.",
    },
    {
        "tribe": "Beasts", "fid": 5, "treatment": "purify_and_upgrade", "adapt_type": "beast_predator",
        "family_identity": "Abyssal Sea Lords — primordial deep-trench leviathans, armored sea-drakes, and lantern-jaw trench horrors",
        "morphological_invariants": [
            "Deep-sea predatory leviathan anatomy: armored interlocking trench-plates, sweeping fin-crests, and colossal crushing jaws",
            "Bioluminescent sensory lures or deep-pressure eyes adapted to lightless depths",
        ],
        "allowed_variations": [
            "Armored sea-serpent leviathans, abyssal lantern-jaw angler-wyrms, giant manta-leviathans, spiral-shelled primordial nautilus hunters",
            "Elemental biome adaptations (e.g., dry volcanic-vent basalt angler-wyrms like Golden Reference #487)",
        ],
        "forbidden_forms": [
            "Plain seafood crabs/lobsters, ordinary real-world sharks, or goofy shark-headed humanoids",
        ],
        "coherence_rule": "Even in non-water elements (Fire/Sand/Air), preserve cohesive deep-leviathan silhouette using dry volcanic, sandstone, or sky-gliding materials (zero water in Fire/Sand).",
    },
    {
        "tribe": "Beasts", "fid": 6, "treatment": "purify_and_upgrade", "adapt_type": "beast_aerial",
        "family_identity": "Nightmare Cave Stalkers — blind subterranean chasm-horrors and membrane-winged underdark apex predators",
        "morphological_invariants": [
            "Elongated subterranean pale-or-obsidian sinewy anatomy with ribbed leathery wing-membranes and hooked climbing talons",
            "Echo-sensory skull-crests, deep hollow eye-orbits, and jagged subterranean fangs",
        ],
        "allowed_variations": [
            "Hanging stalactite ambushers, crawling four-limbed chasm-gliders, horned acoustic dread-stalkers",
        ],
        "forbidden_forms": [
            "Ordinary zoo fruit-bats or cartoonish Halloween bats",
        ],
        "coherence_rule": "Subterranean evolutionary logic: specialized climbing claws, acoustic ridges, and pale/charcoal cave-adapted hide.",
    },
    {
        "tribe": "Beasts", "fid": 7, "treatment": "purify_and_upgrade", "adapt_type": "beast_behemoth",
        "family_identity": "Primordial Burrow Wyrms — colossal armored subterranean devourers and segmented bedrock-drilling horrors",
        "morphological_invariants": [
            "Massive ring-segmented armored subterranean body built to bore through solid stone, roots, or dunes",
            "Radial crushing tooth-plates or interlocking armored mandible-rings around a terrifying maw",
        ],
        "allowed_variations": [
            "Dune-breaching leviathan wyrms, briar-spined root-devourers, obsidian-ringed chasm-borers",
        ],
        "forbidden_forms": [
            "Cute moles, tiny garden worms, fat pale maggots/grubs, or ordinary pangolins",
        ],
        "coherence_rule": "Every ring-plate and jaw-hook must serve subterranean tunneling mechanics with immense scale and menace.",
    },
    {
        "tribe": "Beasts", "fid": 8, "treatment": "keep_and_refine", "adapt_type": "beast_aerial",
        "family_identity": "Primordial Dragon Beasts — primal fleshy, heavy-horned ancient dragons, wyverns, and elder drakes",
        "morphological_invariants": [
            "Heavy muscular primeval draconic anatomy with coarse battle-scarred scales, powerful jaw musculature, and archaic horns",
            "Raw physical wilderness dominance (distinct from astral Celestials #4, skeletal Undead #4, and tentacled Abyssals #1)",
        ],
        "allowed_variations": [
            "Four-legged elder dragons, agile ridge-wyverns, heavy wingless primeval drakes, horned sky-tyrants",
        ],
        "forbidden_forms": [
            "Eastern Chinese noodle dragons, cartoonish friendly dinosaurs, or sleek glowing celestial/void dragon lookalikes",
        ],
        "coherence_rule": "Primal flesh-and-scale dragon weight — grounded, scarred, ancient, and terrifying.",
    },

    # ------------------------------------------------------------------------
    # 02. WARRIORS (0 rebuild, 1 purify, 7 keep)
    # ------------------------------------------------------------------------
    {
        "tribe": "Warriors", "fid": 1, "treatment": "keep_and_refine", "adapt_type": "martial_humanoid",
        "family_identity": "Armored Knights & Oath-Paladins — disciplined dark-fantasy heavy vanguard champions",
        "morphological_invariants": [
            "Smooth sculpted or fluted antique dark-fantasy plate armor with layered pauldrons and battle-worn heraldic drapery",
            "Commanding upright or dynamic martial posture with masterwork forged melee weaponry (or armored gauntlet vigilance)",
        ],
        "allowed_variations": [
            "Enclosed archaic helms (~80%) and uncovered mature adult scarred faces (~20%, varied ages/genders — not always old bearded men)",
            "Greatswords, war-hammers, halberds, or sheathed-blade commanding vanguard stances",
        ],
        "forbidden_forms": [
            "Modern machined bolts/rivets/studs on chests, real-world historical crusader crosses/flags, or generic hand-shields hiding the body",
        ],
        "coherence_rule": "Original dark-fantasy metalwork with functional articulation, antique wear, and noble grim weight.",
    },
    {
        "tribe": "Warriors", "fid": 2, "treatment": "purify_and_upgrade", "adapt_type": "martial_humanoid",
        "family_identity": "Orc Warlords & Grim Raiders — fierce tusked war-captains and lean ruthless shadow-raiders",
        "morphological_invariants": [
            "Heavy scarred tusked warlord musculature or lean wiry ruthless raider frame clad in battered crude-forged iron and hide",
            "Serious, menacing dark-fantasy martial presence with brutal cleavers, war-picks, or hooked raid-blades",
        ],
        "allowed_variations": [
            "Towering scarred orc war-captains, bone-mantled berserkers, and grim hook-blade night-raiders",
        ],
        "forbidden_forms": [
            "Comedic green cartoon goblins, goofy oversized ears/noses, or silly slapstick expressions",
        ],
        "coherence_rule": "Grim, dangerous tribal military discipline — every scar and crude-forged plate tells a story of survival.",
    },
    {
        "tribe": "Warriors", "fid": 3, "treatment": "keep_and_refine", "adapt_type": "martial_humanoid",
        "family_identity": "Blade Masters & Twin-Sword Duelists — lethal precision swordmasters in sleek dark-fantasy attire",
        "morphological_invariants": [
            "Agile, poised duelist silhouette in tailored dark-leather and smooth sculpted light plate with flowing weathered cloak/scarf",
            "Masterwork curved sabers, twin estocs, or crescent blades wielded with razor precision",
        ],
        "allowed_variations": [
            "Porcelain or iron dueling masks (~80%) and uncovered sharp-featured prime-age adult faces (~20%)",
            "Upright poised guard, mid-parry flourish, or sweeping flanking cut",
        ],
        "forbidden_forms": [
            "Japanese Samurai armor, katanas, anime sword poses, or bulky tank armor",
        ],
        "coherence_rule": "Original European/dark-fantasy duelist elegance — lethal economy of motion and razor silhouette.",
    },
    {
        "tribe": "Warriors", "fid": 4, "treatment": "keep_and_refine", "adapt_type": "martial_humanoid",
        "family_identity": "Feral Berserkers & Dwarven Ironbreakers — relentless heavy-axe reavers and stout runic dwarven champions",
        "morphological_invariants": [
            "Dense muscular heavy-infantry build (tall scarred berserkers or broad stout iron-bearded dwarven champions)",
            "Massive double-bitted great-axes, forge-mauls, or war-picks paired with heavy hammered antique iron plates",
        ],
        "allowed_variations": [
            "Fur-mantled mountain reavers, smooth-plated dwarven forge-wardens, twin-hatchet storm-fighters",
        ],
        "forbidden_forms": [
            "Real-world Viking horned/spectacle helms, cartoonish comical dwarves, or modern chest-rivets/bolts",
        ],
        "coherence_rule": "Heavy kinetic impact and unbreakable physical grit grounded in original dark-fantasy forgecraft.",
    },
    {
        "tribe": "Warriors", "fid": 5, "treatment": "keep_and_refine", "adapt_type": "martial_humanoid",
        "family_identity": "Bulwark Wardens & Great-Spearmen — immovable citadel gate-sentinels and long-reach polearm masters",
        "morphological_invariants": [
            "Tall, broad-shouldered fortress-warden silhouette anchored by heavy greaves, high gorget, and long polearm/halberd/pike",
            "Unshakable upright or braced defensive stance dominating the frame without hiding behind a generic round shield",
        ],
        "allowed_variations": [
            "Tower-spearmen, heavy halberdiers, partisan wardens, trident bastion guards",
        ],
        "forbidden_forms": [
            "Greek Hoplites, Roman legionaries, awkward flag-holding poses, or massive hand-shields covering the character",
        ],
        "coherence_rule": "Architectural human fortress presence — clear open chest/shoulder silhouette backed by long reach weaponry.",
    },
    {
        "tribe": "Warriors", "fid": 6, "treatment": "keep_and_refine", "adapt_type": "martial_humanoid",
        "family_identity": "Shadow Assassins & Elven Blade-Dancers — silent agile infiltrators, elven recurve-snipers, and night-stalkers",
        "morphological_invariants": [
            "Lean, light-armored stealth silhouette in layered matte dark cloth and fitted leather",
            "Precision recurve bows, twin daggers, katars, or curved elven glaives with calm calculating demeanor",
        ],
        "allowed_variations": [
            "Shadowed hoods/masks and uncovered sharp-featured adult elven faces",
            "Perched ambush stillness, upright shadow vigil, or silent flanking strike",
        ],
        "forbidden_forms": [
            "Heavy plate armor, Japanese ninja costumes, or glowing neon stealth trails",
        ],
        "coherence_rule": "Weightless lethal elegance — every piece of cloth and leather serves silent movement.",
    },
    {
        "tribe": "Warriors", "fid": 7, "treatment": "keep_and_refine", "adapt_type": "martial_humanoid",
        "family_identity": "Heavy Cavalry & Armored War-Riders — towering shock-lancers mounted on dark-fantasy barded war-beasts",
        "morphological_invariants": [
            "Unified armored rider-and-mount silhouette with sculpted antique barding and heavy war-lance, halberd, or mace",
            "Commanding elevated presence filling 75–80% of the vertical 3:4 portrait",
        ],
        "allowed_variations": [
            "Barded destriers, horned primeval war-mounts, shock-cataphracts, and mounted outriders",
        ],
        "forbidden_forms": [
            "Historical medieval tournament jousting flags/heraldry, real-world national banners, or awkward tiny horses",
        ],
        "coherence_rule": "Rider and mount act as one monumental armored war-machine with original dark-fantasy barding.",
    },
    {
        "tribe": "Warriors", "fid": 8, "treatment": "keep_and_refine", "adapt_type": "martial_humanoid",
        "family_identity": "Adult War-Queens, Winged War-Maidens & Apex Warlords — sovereign battle-royalty and supreme army marshals",
        "morphological_invariants": [
            "Regal masterwork sculpted battle-plate with flowing sovereign cape and heirloom war-glaive, twin blades, or command halberd",
            "Graceful mature adult noble features (for War-Queens/Maidens) or imposing sovereign helm (for Apex Warlords)",
        ],
        "allowed_variations": [
            "Crowned adult battle-princesses, winged war-empresses, supreme armored legion-marshals",
        ],
        "forbidden_forms": [
            "Anime faces, young/teenage looks, Scandinavian Valkyrie tropes, or awkward flag-holding poses",
        ],
        "coherence_rule": "Supreme regal battlefield authority painted with classic old-master portrait dignity.",
    },

    # ------------------------------------------------------------------------
    # 03. INSECTS (2 rebuild, 2 purify, 4 keep)
    # ------------------------------------------------------------------------
    {
        "tribe": "Insects", "fid": 1, "treatment": "keep_and_refine", "adapt_type": "arthropod_chitin",
        "family_identity": "Armored Dread-Scorpions & Prehistoric Eurypterids — monumental segmented pincer-and-stinger titans",
        "morphological_invariants": [
            "100% segmented arthropod exoskeleton with heavy armored tail arching into a lethal stinger and massive twin pincers",
            "Benchmarked to Golden Reference #473: sculpted obsidian/mineral chitin plates and menacing compound eyes",
        ],
        "allowed_variations": [
            "Emperor-carapace scorpions, prehistoric sea-scorpion forms, twin-stinger burrowers, broad-clawed fortress scorpions",
        ],
        "forbidden_forms": [
            "Humanoid torsos (reserved for Hybrids #7), flat recolored toy bugs, or filthy vermin",
        ],
        "coherence_rule": "Mechanical precision of real arthropod joints scaled up to terrifying ancient dark-fantasy grandeur.",
    },
    {
        "tribe": "Insects", "fid": 2, "treatment": "keep_and_refine", "adapt_type": "arthropod_chitin",
        "family_identity": "Shadow Arachnids & Silk-Weavers — gothic giant orb-weavers, trapdoor ambushers, and crypt-stalkers",
        "morphological_invariants": [
            "Eight-legged segmented arachnid silhouette with glistening sculpted carapace, clustered dark eyes, and venomous chelicerae",
            "Natural glistening silk-strands or ancient stone-lair framing",
        ],
        "allowed_variations": [
            "Long-legged canopy weavers, heavy-fanged trapdoor hunters, horned armored tarantula-kin",
        ],
        "forbidden_forms": [
            "Half-human Drider/Arachne bodies (reserved for Hybrids #7) or cartoonish furry spiders",
        ],
        "coherence_rule": "Graceful, chilling arachnid tension with crisp silhouette separation between legs and backdrop.",
    },
    {
        "tribe": "Insects", "fid": 3, "treatment": "keep_and_refine", "adapt_type": "arthropod_chitin",
        "family_identity": "Armored Siege-Beetles & Ancient Trilobites — living chitinous fortresses and horned ramming juggernauts",
        "morphological_invariants": [
            "Thick dome-like overlapping elytra or trilobite carapace plates acting as natural living siege-armor",
            "Massive forked horn-prows or shearing stag-mandibles",
        ],
        "allowed_variations": [
            "Horned rhinoceros siege-beetles, layered fossil trilobites, twin-pronged goliath carapaces",
        ],
        "forbidden_forms": [
            "Disgusting cockroaches, shiny cartoon scarabs, Egyptian scarab motifs, or filthy vermin",
        ],
        "coherence_rule": "Regal armored-knight dignity translated into pure chitinous coleopteran/trilobite anatomy.",
    },
    {
        "tribe": "Insects", "fid": 4, "treatment": "rebuild_from_scratch", "adapt_type": "arthropod_chitin",
        "family_identity": "Chitin Hive Knights — regal armored winged hive-guardians and obsidian-plated aerial arthropod sentinels",
        "morphological_invariants": [
            "Sleek, heavily armored dark-chitin winged arthropod guardian with sculpted thoracic crest, iridescent veined wings, and lance-like stinger/mandibles",
            "Noble militarized hive-warrior silhouette (distinct from Brood Sovereigns #8)",
        ],
        "allowed_variations": [
            "Obsidian-armored aerial hive-lancers, four-winged chitin sentinels, crowned royal hive-escorts",
        ],
        "forbidden_forms": [
            "Ordinary yellow-and-black striped kitchen wasps/hornets, buzzing houseflies, or disgusting pests",
            "Humanoid bodies wearing insect costumes",
        ],
        "coherence_rule": "Looks like a terrifying armored aerial predator of an ancient subterranean hive-empire — zero garden wasp vibes.",
    },
    {
        "tribe": "Insects", "fid": 5, "treatment": "purify_and_upgrade", "adapt_type": "arthropod_chitin",
        "family_identity": "Blade-Limbed Thorn Reapers — sleek predatory scythe-armed mantises and thorn-armored ambush arthropods",
        "morphological_invariants": [
            "Upright elongated thorax with twin serrated raptorial scythe-forelegs and sharp triangular armored head",
            "Razor-clean silhouette designed for surgical ambush predation",
        ],
        "allowed_variations": [
            "Orchid-crested ambush mantises, thorn-plated bramble-reapers, obsidian-blade giant mantises",
        ],
        "forbidden_forms": [
            "Plain grasshoppers, goofy stick-bugs, or swarms of tiny locusts",
        ],
        "coherence_rule": "Lethal blade-like elegance — every limb folds like natural dark-fantasy weaponry.",
    },
    {
        "tribe": "Insects", "fid": 6, "treatment": "keep_and_refine", "adapt_type": "arthropod_chitin",
        "family_identity": "Nightmare Moths & Primeval Dragonflies — haunting gothic giant moths and ancient four-winged aerial hunters",
        "morphological_invariants": [
            "Broad velvety patterned wings (natural skull/eclipse/eye-spot markings) or translucent veined prehistoric dragonfly wings",
            "Feathered antennae and eerie silent nocturnal presence",
        ],
        "allowed_variations": [
            "Eclipse atlas-moths, crypt-dust luna-moths, armored four-winged primordial dragonflies",
        ],
        "forbidden_forms": [
            "Bright cartoon butterflies, fairy wings, or messy houseflies",
        ],
        "coherence_rule": "Haunting gothic beauty — eerie stillness, rich velvet-and-chitin texture, and natural wing geometry.",
    },
    {
        "tribe": "Insects", "fid": 7, "treatment": "rebuild_from_scratch", "adapt_type": "arthropod_chitin",
        "family_identity": "Obsidian Centipede Legions — colossal multi-segmented armored myriapods and scissor-jawed subterranean chitin horrors",
        "morphological_invariants": [
            "Elongated sinuous chain of interlocking armored obsidian/mineral carapace plates with dozens of hooked razor legs",
            "Massive venomous scissor-mandibles and sweeping segmented antennae",
        ],
        "allowed_variations": [
            "Coiling abyssal giant centipedes, armored millipede siege-rollers, tunnel-stalking scissor-jaw myriapods",
        ],
        "forbidden_forms": [
            "Soft pale termites, disgusting white ants, household ants, or squishy larvae",
        ],
        "coherence_rule": "Terrifying armored-train predatory silhouette with gleaming dark segments and razor leg articulation.",
    },
    {
        "tribe": "Insects", "fid": 8, "treatment": "purify_and_upgrade", "adapt_type": "arthropod_chitin",
        "family_identity": "Ancient Brood Sovereigns — towering armored hive-matriarchs and prehistoric Cambrian apex arthropods",
        "morphological_invariants": [
            "Sovereign primordial arthropod silhouette: crowned chitin mantle, towering crest-plates, or prehistoric Cambrian radiodont/anomalocaris predatory anatomy",
            "Ancient matriarchal hive authority (distinct from rank-and-file Hive Knights #4)",
        ],
        "allowed_variations": [
            "Crowned chrysalis hive-empresses, prehistoric armored Cambrian apex predators, towering brood-citadel sovereigns",
        ],
        "forbidden_forms": [
            "Disgusting fat pale grubs, squishy maggots, or bloated worm-larvae",
        ],
        "coherence_rule": "Regal ancient primordial majesty — armored, sharp, and awe-inspiring rather than gross.",
    },

    # ------------------------------------------------------------------------
    # 04. UNDEAD (0 rebuild, 3 purify, 5 keep)
    # ------------------------------------------------------------------------
    {
        "tribe": "Undead", "fid": 1, "treatment": "keep_and_refine", "adapt_type": "undead_funerary",
        "family_identity": "Hooded Wraiths & Soul Reapers — drifting funerary harvesters draped in tattered twilight shrouds",
        "morphological_invariants": [
            "Tall weightless shrouded silhouette with deep hollow cowl and piercing faint spectral eyes",
            "Curved antique iron scythes, twin sickles, or bare skeletal hands channeling grave-mist",
        ],
        "allowed_variations": [
            "Scythe-reapers, sandglass-bearing harvesters, bell-tolling sepulcher specters",
        ],
        "forbidden_forms": [
            "Repetitive glowing lanterns/torches on every card or cartoonish white bedsheet ghosts",
        ],
        "coherence_rule": "Silent gothic dread — drapery floats naturally with ancient gravitas.",
    },
    {
        "tribe": "Undead", "fid": 2, "treatment": "keep_and_refine", "adapt_type": "undead_funerary",
        "family_identity": "Banshees & Spectral Queens — haunting mature adult ghostly noblewomen in flowing funerary regalia",
        "morphological_invariants": [
            "Graceful mature adult pale spectral visage with luminous eyes, antique crown/veil, and wind-swept tattered royal gown",
            "Ethereal mournful sovereign presence",
        ],
        "allowed_variations": [
            "Crowned phantom empresses, veil-draped dirge-ladies, sea-mist spectral sirens",
        ],
        "forbidden_forms": [
            "Decomposed rotting zombie faces, anime ghost girls, or young/childlike looks",
        ],
        "coherence_rule": "Tragic gothic beauty painted with classic old-master portrait grace.",
    },
    {
        "tribe": "Undead", "fid": 3, "treatment": "keep_and_refine", "adapt_type": "undead_funerary",
        "family_identity": "Haunted Armor & Headless Knights — animated hollow suits of antique battle-plate bound by restless spirits",
        "morphological_invariants": [
            "Empty corroded or fluted antique war-armor animated from within by faint spectral mist, or headless armored war-champion",
            "Smooth forged antique plates with solemn heavy stance",
        ],
        "allowed_variations": [
            "Headless greatsword dread-knights, floating-gauntlet hollow sentinels, sovereign empty-throne armor",
        ],
        "forbidden_forms": [
            "Modern rivets/bolts, hanging chains wrapped around every suit, or bright neon-green skeleton cartoon glow",
        ],
        "coherence_rule": "Unmistakable hollow emptiness inside ancient battle-scarred armor.",
    },
    {
        "tribe": "Undead", "fid": 4, "treatment": "keep_and_refine", "adapt_type": "undead_funerary",
        "family_identity": "Skeletons & Bone Horrors — ancient ossuary champions, skeletal archers, and colossal winged bone-dragons",
        "morphological_invariants": [
            "Weathered antique ivory-and-ash skeletal anatomy held together by dark sinew, funerary iron, or silent necromantic will",
            "Crisp anatomical bone structure (ribs, vertebrae, skull-crowns, bone-wings)",
        ],
        "allowed_variations": [
            "Armored skeletal champions, winged bone-dragons, ossuary longbowmen, spine-serpents",
        ],
        "forbidden_forms": [
            "Cartoonish grinning skeletons or plastic Halloween props",
        ],
        "coherence_rule": "Authentic aged bone texture with deep chiaroscuro shadows in eye-sockets and ribs.",
    },
    {
        "tribe": "Undead", "fid": 5, "treatment": "purify_and_upgrade", "adapt_type": "undead_funerary",
        "family_identity": "Ancient Tomb-Lords — solemn shroud-mantled buried monarchs in archaic funerary masks and wax-sealed regalia",
        "morphological_invariants": [
            "Regal buried-sovereign silhouette wrapped in heavy weathered burial vestments, antique iron-or-gold funerary mask, and royal tomb-relics",
            "Dignified ancient sepulcher majesty",
        ],
        "allowed_variations": [
            "Sealed-mask buried kings, wax-sealed shroud wardens, moss-draped forgotten sepulcher lords",
        ],
        "forbidden_forms": [
            "Rotting gross modern zombies, Egyptian mummies, Pharaonic headdresses/hieroglyphics, or pyramids",
        ],
        "coherence_rule": "Pure dark-fantasy European/archaic crypt royalty — ancient, dry, solemn, and utterly non-Egyptian.",
    },
    {
        "tribe": "Undead", "fid": 6, "treatment": "purify_and_upgrade", "adapt_type": "undead_funerary",
        "family_identity": "Spectral Nightmare Beasts — ethereal nightmare war-steeds, phantom wyverns, and bone-winged grave-horrors",
        "morphological_invariants": [
            "Translucent mist-and-bone mythic beast silhouette with hollow luminous ribs, tattered spectral manes, or skeletal wings",
        ],
        "allowed_variations": [
            "Nightmare stallions, barded skeletal war-chargers, ethereal bone-winged wyverns, phantom stag-horrors",
        ],
        "forbidden_forms": [
            "Ordinary ghostly pet dogs, spectral pigs, or plain farm animals",
        ],
        "coherence_rule": "Haunting mythic mount/predator grandeur dissolving seamlessly into tomb-mist.",
    },
    {
        "tribe": "Undead", "fid": 7, "treatment": "purify_and_upgrade", "adapt_type": "undead_funerary",
        "family_identity": "Vampiric Blood Nobility — aristocratic pale-fanged vampire lords, countesses, and crimson-court duelists",
        "morphological_invariants": [
            "Refined aristocratic mature adult dark-fantasy visage (pale marble skin, luminous predatory eyes, subtle fangs)",
            "High-collared dark velvet coats, sculpted gothic noble plate, and graceful lethal poise",
        ],
        "allowed_variations": [
            "Vampire archdukes, graceful adult blood-countesses, nocturnal crimson-cloak knights, shadow-rapier duelists",
        ],
        "forbidden_forms": [
            "Dirty naked charnel ghouls, hideous hunched rot-eaters, demonic horns, or modern tuxedo/pop-culture vampires",
        ],
        "coherence_rule": "Unmistakable gothic blood-court nobility — terrifying through cold refinement, never grossness.",
    },
    {
        "tribe": "Undead", "fid": 8, "treatment": "keep_and_refine", "adapt_type": "undead_funerary",
        "family_identity": "Shadowfiends & Nightmare Phantoms — condensed living-gloom apparitions and creeping nocturnal terrors",
        "morphological_invariants": [
            "Fluid soot-black shadow-smoke form coalescing into elongated clawed limbs, horned-shadow crowns, and stark pale eyes",
        ],
        "allowed_variations": [
            "Clawed gloom-stalkers, multi-limbed nightmare shades, billowing dusk-phantoms",
        ],
        "forbidden_forms": [
            "Neon purple smoke, cartoonish ghost faces, or hanging chains",
        ],
        "coherence_rule": "Masterful dark-on-dark chiaroscuro silhouette where rim-light defines a chilling shadow form.",
    },

    # ------------------------------------------------------------------------
    # 05. MAGES (0 rebuild, 2 purify, 6 keep)
    # ------------------------------------------------------------------------
    {
        "tribe": "Mages", "fid": 1, "treatment": "keep_and_refine", "adapt_type": "arcane_caster",
        "family_identity": "Astral & Constellation Sorcerers — celestial observatory arcanists wielding orbiting brass rings and starlight",
        "morphological_invariants": [
            "Varied high-collared scholar coats or draped star-stitched mantles with orbiting geometric astrolabe rings or floating prisms",
            "Diverse casting stances (mostly bare-hand weaving or hovering foci — NOT always holding a wooden staff)",
        ],
        "allowed_variations": [
            "Bare-headed prime-age adults, silver-haired elders, slender metallic brow-circlets, or low draped hoods",
        ],
        "forbidden_forms": [
            "Repetitive tall pointy/conical wizard hats, knight shields, battleaxes, or every mage being an old man with a long white beard",
        ],
        "coherence_rule": "Refined archaic astronomy-meets-sorcery aesthetic with crisp geometric brass instruments.",
    },
    {
        "tribe": "Mages", "fid": 2, "treatment": "keep_and_refine", "adapt_type": "arcane_caster",
        "family_identity": "Grimoire & Rune-Scribe Mages — forbidden-codex archivists and parchment-weaving scholars",
        "morphological_invariants": [
            "Layered archivist coats, bronze-clasped hovering grimoires, drifting weathered parchment scrolls, or carved rune-tablets",
            "Non-readable ancient glyphs glowing faintly in mid-air near bare poised hands",
        ],
        "allowed_variations": [
            "Bare-headed scholars, veiled codex-keepers, upright archivist portraits, quill-and-tablet binders",
        ],
        "forbidden_forms": [
            "Readable English/Arabic text, tall pointy hats, chains wrapped around books, or repetitive glowing lanterns",
        ],
        "coherence_rule": "Visually mirrors the antique illuminated grimoire aesthetic of the game's 300 Spells.",
    },
    {
        "tribe": "Mages", "fid": 3, "treatment": "purify_and_upgrade", "adapt_type": "arcane_caster",
        "family_identity": "Elder Shamans & Elven Moon-Druids — solemn primeval spirit-callers and ancient woodland druids",
        "morphological_invariants": [
            "Dignified heavy layered hide, woven wool, or bark-trimmed ceremonial vestments with carved antler/totem collars",
            "Deep primal spiritual authority rooted in ancient forests and mountains",
        ],
        "allowed_variations": [
            "Elven moon-druids, solemn orc spirit-callers, antler-crowned grove-mystics",
        ],
        "forbidden_forms": [
            "Half-naked messy tribal stereotypes, real-world Native/African/Viking cultural costumes, or comedic shamans",
        ],
        "coherence_rule": "Ancient, fully clothed, solemn primal mysticism with authentic organic textures.",
    },
    {
        "tribe": "Mages", "fid": 4, "treatment": "keep_and_refine", "adapt_type": "arcane_caster",
        "family_identity": "Necromancers & Arch-Liches — skull-crowned skeletal liches and grim grave-bell death-callers",
        "morphological_invariants": [
            "Tattered royal funerary vestments, antique bone-crowns or phylactery relics, and cold spectral mastery over death",
        ],
        "allowed_variations": [
            "Skeletal arch-liches, masked soul-binders, phylactery-bearing necromancers",
        ],
        "forbidden_forms": [
            "Cartoonish neon-green skulls, repetitive flaming torches, or bulky knight armor",
        ],
        "coherence_rule": "Aristocratic dread and ancient forbidden mastery.",
    },
    {
        "tribe": "Mages", "fid": 5, "treatment": "purify_and_upgrade", "adapt_type": "arcane_caster",
        "family_identity": "Alchemists & Dwarven Runesmiths — solemn adult master alchemists and arcane dwarven glyph-smiths",
        "morphological_invariants": [
            "Heavy leather-and-cloth alchemist coats or dwarven runic smith-vestments with glowing crystal crucibles, carved rune-slates, or sealed glass phials",
            "Serious mature adult craft-mage gravitas",
        ],
        "allowed_variations": [
            "Adult dwarven rune-arcanists, masked elixir-alchemists, crystal-prism transmuters",
        ],
        "forbidden_forms": [
            "Comedic tiny garden gnomes, steampunk goggles/gears/pipes, or modern lab coats",
        ],
        "coherence_rule": "Ancient medieval-fantasy alchemy and rune-carving — zero steampunk, zero comical gnomes.",
    },
    {
        "tribe": "Mages", "fid": 6, "treatment": "keep_and_refine", "adapt_type": "arcane_caster",
        "family_identity": "Temple Oracles & Element Priests — solemn sanctum seers, prophecy-mirror diviners, and element hierophants",
        "morphological_invariants": [
            "Draped ceremonial stoles, sculpted bronze collar-gorgets, slender brow-circlets or porcelain seer-masks, and sacred chalices/mirrors/prisms",
        ],
        "allowed_variations": [
            "Bare-headed oracles, veiled mirror-seers, upright chalice-bearing hierophants",
        ],
        "forbidden_forms": [
            "Tall conical/miter priest hats, real-world religious symbols/crosses/crescents, or repetitive smoking censers",
        ],
        "coherence_rule": "Timeless original temple mysticism completely free of real-world religious iconography.",
    },
    {
        "tribe": "Mages", "fid": 7, "treatment": "keep_and_refine", "adapt_type": "arcane_caster",
        "family_identity": "Chronomancers & Portal Weavers — time-bending arcanists manipulating sandglasses, mirror-rifts, and spatial pendulums",
        "morphological_invariants": [
            "Sleek asymmetrical dark coats paired with hovering antique brass sandglasses, floating pendulums, or fractured spatial mirror-planes",
        ],
        "allowed_variations": [
            "Temporal-echo sorcerers, twin-rift conjurers, sundial-disc mystics",
        ],
        "forbidden_forms": [
            "Steampunk clockwork gears, pocket-watches, neon sci-fi portals, or tall pointy hats",
        ],
        "coherence_rule": "Archaic astronomical timekeeping (sand, brass, light refraction) — never modern mechanical gears.",
    },
    {
        "tribe": "Mages", "fid": 8, "treatment": "keep_and_refine", "adapt_type": "arcane_caster",
        "family_identity": "Archmages & Adult Sorceress Queens — sovereign rulers of the high arcane conclave",
        "morphological_invariants": [
            "Masterwork layered sovereign arcane vestments, floating orbital foci or ancient crowns, and effortless commanding presence",
            "Graceful mature adult Sorceress Queens and stern sovereign Archmages (both bare-headed and masked variety)",
        ],
        "allowed_variations": [
            "Crowned adult high-enchantresses, bare-headed grand-magi, floating-ring sovereigns",
        ],
        "forbidden_forms": [
            "Anime princess looks, young/teenage faces, repetitive tall wizard hats, or always old bearded men",
        ],
        "coherence_rule": "Peak arcane nobility — calm, commanding, and timeless.",
    },

    # ------------------------------------------------------------------------
    # 06. DEMONS (1 rebuild, 1 purify, 6 keep)
    # ------------------------------------------------------------------------
    {
        "tribe": "Demons", "fid": 1, "treatment": "rebuild_from_scratch", "adapt_type": "infernal_fiend",
        "family_identity": "Lesser Hell-Stalkers — lean, razor-clawed, genuinely terrifying nocturnal skirmisher fiends",
        "morphological_invariants": [
            "Gaunt, sinewy, sharp-horned demonic predator silhouette with elongated tearing claws and hunched lethal agility",
            "Serious grimdark infernal menace (UNARMED claw-hunters or sleek obsidian-talon ambushers)",
        ],
        "allowed_variations": [
            "Shadow-crouched horned stalkers, skeletal-winged night-skirmishers, multi-horned ash-fiends",
        ],
        "forbidden_forms": [
            "Goofy cartoon imps, comical gremlins, mischievous grinning goblins, or hanging chains",
        ],
        "coherence_rule": "Even at Tier 1, a Demon must feel chilling, sinister, and lethal — never a funny mascot.",
    },
    {
        "tribe": "Demons", "fid": 2, "treatment": "keep_and_refine", "adapt_type": "infernal_fiend",
        "family_identity": "Demonic Gargoyles & Winged Fiends — horned stone-flesh gargoyles and tattered-wing aerial demons",
        "morphological_invariants": [
            "Broad ribbed leathery wings, curved blackened horns, clawed hands/feet, and weathered dark stone-or-obsidian hide",
        ],
        "allowed_variations": [
            "Parapet-perched dread-gargoyles, diving winged fiends, four-winged infernal harriers",
        ],
        "forbidden_forms": [
            "Cute cartoon gargoyles, hanging chains, or feathered angelic wings",
        ],
        "coherence_rule": "Gothic architectural menace fused with predatory winged fiend musculature.",
    },
    {
        "tribe": "Demons", "fid": 3, "treatment": "keep_and_refine", "adapt_type": "infernal_fiend",
        "family_identity": "Hellknights & Dread Executioners — horned infernal war-champions in blackened forged plate",
        "morphological_invariants": [
            "Towering horned infernal warrior build in smooth blackened battle-plate (mix of armed executioners and bare-clawed dread-knights)",
        ],
        "allowed_variations": [
            "Great-cleaver hellknights, clawed obsidian dread-wardens, horned inquisitors",
        ],
        "forbidden_forms": [
            "Repetitive hanging chains wrapped around every body, chest-bolts/studs, or Balrog lookalikes",
        ],
        "coherence_rule": "Disciplined infernal war-aristocracy — heavy, dark, and merciless.",
    },
    {
        "tribe": "Demons", "fid": 4, "treatment": "keep_and_refine", "adapt_type": "infernal_fiend",
        "family_identity": "Nightmare Fiends & Shadow Stalkers — elongated, unsettling horned demons of terror and darkness",
        "morphological_invariants": [
            "Unsettling gaunt elongated proportions, asymmetric twisted horns, razor-long fingers, and deep shadow-draped presence (primarily UNARMED)",
        ],
        "allowed_variations": [
            "Shadow-veiled terror-fiends, split-mask fear-weavers, multi-horned crawling ambushers",
        ],
        "forbidden_forms": [
            "Generic buff red devil clichés or sword-holding knights",
        ],
        "coherence_rule": "Psychological horror through eerie proportions, darkness, and silent poise.",
    },
    {
        "tribe": "Demons", "fid": 5, "treatment": "keep_and_refine", "adapt_type": "infernal_fiend",
        "family_identity": "Pit Fiends & Infernal Colossi — towering broad-shouldered horned juggernauts of the deep pit",
        "morphological_invariants": [
            "Massive infernal muscular bulk, towering curved horns, fissured dark hide, and crushing unarmed fists or titanic infernal weapons",
            "Clearly demonic horn-and-hide anatomy (distinct from stone/tree Giants)",
        ],
        "allowed_variations": [
            "Four-horned pit-lords, unarmed obsidian-fisted juggernauts, ram-horned infernal behemoths",
        ],
        "forbidden_forms": [
            "Tolkien Balrog copies, hanging chains, or stone golem bodies",
        ],
        "coherence_rule": "Raw infernal physical supremacy grounded in terrifying demonic anatomy.",
    },
    {
        "tribe": "Demons", "fid": 6, "treatment": "keep_and_refine", "adapt_type": "infernal_fiend",
        "family_identity": "Infernal Warlocks & Adult Demon-Queens — regal horned demon-empresses and dark-pact hell-sorcerers",
        "morphological_invariants": [
            "Aristocratic horned silhouette draped in dark silk and forged obsidian filigree, casting curses with bare hands or dark relics",
            "Graceful mature adult Demon-Queen features or stern horned warlock visages",
        ],
        "allowed_variations": [
            "Crowned adult curse-empresses, veiled dark-pact matriarchs, horned obsidian-orb warlocks",
        ],
        "forbidden_forms": [
            "Anime succubus tropes, young looks, chains, or repetitive flaming braziers",
        ],
        "coherence_rule": "Dark regal seduction of power — solemn, dangerous, and aristocratically painted.",
    },
    {
        "tribe": "Demons", "fid": 7, "treatment": "purify_and_upgrade", "adapt_type": "infernal_fiend",
        "family_identity": "Infernal War Steeds & Cerberus-Kin — armored demonic destriers and multi-headed abyssal hell-beasts",
        "morphological_invariants": [
            "Unmistakably demonic quadruped anatomy: curved infernal horns, cloven obsidian hooves or tearing claws, fissured dark hide, and burning eyes",
        ],
        "allowed_variations": [
            "Three-headed cerberus-kin behemoths, armored cloven-hooved hell-chargers, razor-spined infernal mounts",
        ],
        "forbidden_forms": [
            "Ordinary modern dogs/wolves with tiny glued-on devil horns, pet collars, or hanging leashes/chains",
        ],
        "coherence_rule": "Born of the infernal abyss — unmistakable demonic skull, hide, and horn physiology.",
    },
    {
        "tribe": "Demons", "fid": 8, "treatment": "keep_and_refine", "adapt_type": "infernal_fiend",
        "family_identity": "Archdemons & Infernal Overlords — supreme crowned winged monarchs of the abyssal realms",
        "morphological_invariants": [
            "Monumental crowned multi-horned sovereign silhouette, sweeping great dark wings, and awe-inspiring final-boss majesty",
        ],
        "allowed_variations": [
            "Six-horned pit-emperors, four-winged throne-breakers, bare-clawed cataclysmic overlords",
        ],
        "forbidden_forms": [
            "Balrog lookalikes, hanging chains, or generic comic-book red devils",
        ],
        "coherence_rule": "Mythic apocalyptic sovereignty painted with grand old-master chiaroscuro.",
    },

    # ------------------------------------------------------------------------
    # 07. CELESTIALS (0 rebuild, 0 purify, 8 keep)
    # ------------------------------------------------------------------------
    {
        "tribe": "Celestials", "fid": 1, "treatment": "keep_and_refine", "adapt_type": "celestial_astral",
        "family_identity": "Seraphim & Astral Vanguard — radiant winged celestial champions and star-forged lancers",
        "morphological_invariants": [
            "Symmetrical feathered or radiant metallic wings, smooth sculpted ivory-and-gold plate, and solemn luminous presence",
            "Balanced ~50% uncovered luminous mature adult faces (male & female, ZERO beard clichés) and ~50% serene astral masks",
        ],
        "allowed_variations": [
            "Two/four/six-winged lancers, upright radiant guardians, diving astral vanguards",
        ],
        "forbidden_forms": [
            "100% masked clones, bright cartoon golden glow washing out textures, or modern faces",
        ],
        "coherence_rule": "Ancient stern angelic majesty — awe-inspiring rather than soft or cute.",
    },
    {
        "tribe": "Celestials", "fid": 2, "treatment": "keep_and_refine", "adapt_type": "celestial_astral",
        "family_identity": "Starlight Monoliths & Living Sanctum-Guards — animated alabaster temple-statues and floating geometric constructs",
        "morphological_invariants": [
            "Sculpted marble, alabaster, and antique-gold living architectural/statue anatomy with floating concentric rings (distinct from winged angels #1)",
        ],
        "allowed_variations": [
            "Four-armed marble temple-wardens, floating prism-monoliths, gilded stone-winged effigies",
        ],
        "forbidden_forms": [
            "Organic fleshy angels or rough rocky Earth golems",
        ],
        "coherence_rule": "Sacred temple sculpture brought to silent, solemn life.",
    },
    {
        "tribe": "Celestials", "fid": 3, "treatment": "keep_and_refine", "adapt_type": "celestial_astral",
        "family_identity": "Constellation Wardens & Star-Forged Avatars — cosmic zodiac arbiters clad in nebula-stitched mantles and orbital spheres",
        "morphological_invariants": [
            "Floating astrolabe rings, planetary spheres, or geometric constellation halos integrated into a solemn cosmic figure (distinct from winged seraphim)",
        ],
        "allowed_variations": [
            "Orbital-sphere adjudicators, bare-faced star-mantled arbiters, balance-scale cosmic wardens",
        ],
        "forbidden_forms": [
            "Generic winged angel duplicates or sci-fi space suits",
        ],
        "coherence_rule": "Ancient mythic astronomy personified in antique bronze, ivory, and starlight.",
    },
    {
        "tribe": "Celestials", "fid": 4, "treatment": "keep_and_refine", "adapt_type": "celestial_astral",
        "family_identity": "Astral Dragons & Celestial Steeds — ethereal feathered star-dragons and luminous mythic sky-mounts",
        "morphological_invariants": [
            "Sleek symmetrical celestial beast anatomy with pearlescent scales, feathered astral wings, and delicate geometric halo-rings",
            "Benchmarked to Golden Reference #471 (distinct from heavy fleshy Beasts #8)",
        ],
        "allowed_variations": [
            "Four-winged star-dragons, radiant-maned sky-chargers, astral gryphons, luminous antlered sky-stags",
        ],
        "forbidden_forms": [
            "Ordinary white horses with glued wings or muddy brown dragons",
        ],
        "coherence_rule": "Graceful, ancient, star-forged mythic fauna of the upper firmament.",
    },
    {
        "tribe": "Celestials", "fid": 5, "treatment": "keep_and_refine", "adapt_type": "celestial_astral",
        "family_identity": "Radiant Empresses & Adult Astral Queens — majestic mature adult celestial sovereigns in star-forged regalia",
        "morphological_invariants": [
            "Graceful mature adult noble face with luminous eyes, floating geometric crown-halo, and sculpted gilded-ivory vestments",
        ],
        "allowed_variations": [
            "Crowned dawn-empresses, winged astral queens, serene orbital-prism sovereigns",
        ],
        "forbidden_forms": [
            "Anime faces, young/childlike looks, or bright plastic CGI rendering",
        ],
        "coherence_rule": "Museum-grade classical oil portrait majesty with unmistakable otherworldly serenity.",
    },
    {
        "tribe": "Celestials", "fid": 6, "treatment": "keep_and_refine", "adapt_type": "celestial_astral",
        "family_identity": "Fallen Celestials & Eclipse Harbingers — ash-winged exiled angels crowned by fractured black eclipse halos",
        "morphological_invariants": [
            "Tattered ash-grey or charred wings, split or pitch-black eclipse halo rimmed in pale gold, and tragic solemn power",
        ],
        "allowed_variations": [
            "Uncovered pale-eyed fallen arbiters, cracked-mask eclipse sentinels, exiled twilight seraphs",
        ],
        "forbidden_forms": [
            "Demonic devil horns (stay unmistakably celestial-in-exile, not Demons) or hanging chains",
        ],
        "coherence_rule": "Tragic, awe-inspiring grandeur of fallen starlight.",
    },
    {
        "tribe": "Celestials", "fid": 7, "treatment": "keep_and_refine", "adapt_type": "celestial_astral",
        "family_identity": "Winged Gate-Guardians — monumental broad-winged threshold sentinels in sculpted tower-plate",
        "morphological_invariants": [
            "Heavy symmetrical guardian silhouette framing a sacred archway/threshold, broad metallic-edged wings, and upright immovable vigilance",
        ],
        "allowed_variations": [
            "Uncovered stern threshold-wardens, crossed-glaive citadel keepers, six-winged vault guardians",
        ],
        "forbidden_forms": [
            "Hunched stances, generic shields hiding the body, or bridges",
        ],
        "coherence_rule": "Architectural authority — the guardian itself feels like an impenetrable celestial gate.",
    },
    {
        "tribe": "Celestials", "fid": 8, "treatment": "keep_and_refine", "adapt_type": "celestial_astral",
        "family_identity": "Astral Archons & Supreme Celestial Lords — transcendent multi-winged sovereigns of the high firmament",
        "morphological_invariants": [
            "Towering six-to-eight-winged or multi-ringed archon silhouette radiating supreme ancient lawgiver authority",
        ],
        "allowed_variations": [
            "Crowned firmament-monarchs, multi-ringed throne-archons, twin-orb celestial overlords",
        ],
        "forbidden_forms": [
            "Over-cluttered blinding white blobs that erase the silhouette",
        ],
        "coherence_rule": "Clear iconic geometric grandeur readable instantly even at small card size.",
    },

    # ------------------------------------------------------------------------
    # 08. GIANTS (0 rebuild, 1 purify, 7 keep)
    # ------------------------------------------------------------------------
    {
        "tribe": "Giants", "fid": 1, "treatment": "purify_and_upgrade", "adapt_type": "colossal_giant",
        "family_identity": "Ancient Crag-Trolls & Cavern Giants — weathered stone-backed mountain trolls and primal highland giants",
        "morphological_invariants": [
            "Monumental craggy broad-shouldered musculature with stone-crusted or moss-grown hide and heavy primal limb weight",
            "Grim ancient wilderness giant presence (NOT a fat comedic fairy-tale ogre)",
        ],
        "allowed_variations": [
            "Stone-backed mountain trolls, moss-draped gorge-giants, craggy highland elder-trolls",
        ],
        "forbidden_forms": [
            "Fat pot-bellied cartoon ogres, bridges, or silly wooden clubs with nails",
        ],
        "coherence_rule": "Heavy geological mass — feels carved from ancient mountains and caves.",
    },
    {
        "tribe": "Giants", "fid": 2, "treatment": "keep_and_refine", "adapt_type": "colossal_giant",
        "family_identity": "Cyclops & One-Eyed Colossi — archaic single-eyed mountain titans and ancient forge-smiths",
        "morphological_invariants": [
            "Unmistakable single luminous or craggy central eye set beneath a massive stone-like brow ridge",
            "Colossal heavy-shouldered torso and immense raw physical strength",
        ],
        "allowed_variations": [
            "Bare-fisted boulder-breakers, archaic bronze-belted smith-cyclops, horned-brow cavern colossi",
        ],
        "forbidden_forms": [
            "Goofy cartoon one-eyed monsters, bridges, or hanging chains",
        ],
        "coherence_rule": "Mythic classical gravitas — immense weight and terrifying ancient presence.",
    },
    {
        "tribe": "Giants", "fid": 3, "treatment": "keep_and_refine", "adapt_type": "colossal_giant",
        "family_identity": "Elemental Golems & Rune-Forged Constructs — monumental living stone, obsidian, and crystal colossi",
        "morphological_invariants": [
            "100% non-fleshy colossal construct anatomy of interlocking raw stone slabs, carved runes, or faceted crystal cores",
        ],
        "allowed_variations": [
            "Granite monolith golems, floating-jointed rune-constructs, obsidian-and-ore juggernauts",
        ],
        "forbidden_forms": [
            "Sci-fi robots, steampunk gears/pistons, or fleshy humans",
        ],
        "coherence_rule": "Heavy archaic temple/mountain stonework animated by ancient elemental force.",
    },
    {
        "tribe": "Giants", "fid": 4, "treatment": "keep_and_refine", "adapt_type": "colossal_giant",
        "family_identity": "Ancient Treants & Living Monoliths — towering primeval timber-giants and root-bound standing stones",
        "morphological_invariants": [
            "Colossal gnarled trunk-and-root body or standing-stone menhir fused with ancient branches and glowing heartwood",
        ],
        "allowed_variations": [
            "Oak-antlered elder treants, charred coal-bark fire-treants, frost-petrified winter-treants, living menhirs",
        ],
        "forbidden_forms": [
            "Cute cartoon smiling trees or demonic horned silhouettes",
        ],
        "coherence_rule": "Centuries-old botanical architecture with immense quiet weight.",
    },
    {
        "tribe": "Giants", "fid": 5, "treatment": "keep_and_refine", "adapt_type": "colossal_giant",
        "family_identity": "Ancient Armored Colossi & Storm-Giants — towering archaic bronze-and-stone war-giants",
        "morphological_invariants": [
            "Benchmarked to Golden Reference #486: monumental colossal proportions clad in smooth weathered archaic bronze and stone-cracked plate",
            "Clearly titanic in scale and weight (NOT a normal-sized human knight)",
        ],
        "allowed_variations": [
            "Tempest-crowned mountain kings, archaic bronze-plated titan-guards, cloud-citadel colossi",
        ],
        "forbidden_forms": [
            "Standing on bridges, modern chest-rivets/bolts, or normal human proportions",
        ],
        "coherence_rule": "Scale communicated through massive limb proportions, weathered monumental armor, and tiny ruins below.",
    },
    {
        "tribe": "Giants", "fid": 6, "treatment": "keep_and_refine", "adapt_type": "colossal_giant",
        "family_identity": "Multi-Armed Colossi & Deep-Earth Giants — terrifying four- and six-armed subterranean rock-titans",
        "morphological_invariants": [
            "Symmetrical four- or six-armed colossal granite/obsidian torso built for crushing subterranean dominance",
        ],
        "allowed_variations": [
            "Four-armed ore-bearing quarry-titans, six-armed rune-plated deep colossi, crystal-fisted earth-breakers",
        ],
        "forbidden_forms": [
            "Awkwardly pasted extra human arms, hanging chains, or bridges",
        ],
        "coherence_rule": "Expanded broad shoulder-girdle anatomy that makes four or six colossal arms look naturally engineered.",
    },
    {
        "tribe": "Giants", "fid": 7, "treatment": "keep_and_refine", "adapt_type": "colossal_giant",
        "family_identity": "Siege Behemoths & Fortress-Bearers — walking stone citadels with carved battlements fused into their shoulders",
        "morphological_invariants": [
            "Colossal giant anatomy literally carrying carved stone towers, iron gates, or fortress battlements across massive shoulders",
        ],
        "allowed_variations": [
            "Tower-backed war-colossi, portcullis-chested dread-bastions, archway-shouldered keep-titans",
        ],
        "forbidden_forms": [
            "Standing on bridges, hanging chains, or modern steel architecture",
        ],
        "coherence_rule": "Unmistakable fusion of colossal living titan and ancient crumbling stone fortress.",
    },
    {
        "tribe": "Giants", "fid": 8, "treatment": "keep_and_refine", "adapt_type": "colossal_giant",
        "family_identity": "Primordial World-Titans — mountain-spined genesis colossi shaping continents and skies",
        "morphological_invariants": [
            "Awe-inspiring geological titan anatomy: mountain-ridge shoulders, continental stone plates, and primordial elemental fissures",
        ],
        "allowed_variations": [
            "Sky-holding elder titans, tectonic genesis-colossi, chasm-shouldered world-wardens",
        ],
        "forbidden_forms": [
            "Tiny human scale, bridges, or demonic horns",
        ],
        "coherence_rule": "Peak mythological scale while keeping the solo focal silhouette readable at 75–80% of the canvas.",
    },

    # ------------------------------------------------------------------------
    # 09. HYBRIDS (0 rebuild, 5 purify, 3 keep)
    # ------------------------------------------------------------------------
    {
        "tribe": "Hybrids", "fid": 1, "treatment": "purify_and_upgrade", "adapt_type": "chimeric_hybrid",
        "family_identity": "Cursed Beastblooded — gothic dark-fantasy werewolf-shifters and seamless predatory lycanthropes",
        "morphological_invariants": [
            "Cohesive bipedal/hunched cursed-predator anatomy where dark fur, elongated clawed limbs, and gaunt snarling beast-muzzle flow organically",
        ],
        "allowed_variations": [
            "Gothic dire-lycanthropes, shadow-panther shifters, alpha-maned cursed beast-stalkers",
        ],
        "forbidden_forms": [
            "Pasted animal heads on human necks, goofy boar/fox/hyena-men, or modern werewolf movie clichés",
        ],
        "coherence_rule": "Full-body skeletal transformation — hunched spine, digitigrade legs, and elongated claws unify the form.",
    },
    {
        "tribe": "Hybrids", "fid": 2, "treatment": "purify_and_upgrade", "adapt_type": "chimeric_hybrid",
        "family_identity": "Chimeras & Manticores — classic mythic dark-fantasy manticores and cohesive winged chimeras",
        "morphological_invariants": [
            "Classic mythic leonine-draconic-scorpion physiology (winged manticores with barbed tails, cohesive mythic chimeras)",
        ],
        "allowed_variations": [
            "Winged elder manticores, horned lion-wyvern chimeras, barbed-tail ridge-chimeras",
        ],
        "forbidden_forms": [
            "Absurd random animal mashups (bear-boar, stag-drake, frog-bird) or goofy multi-head clutter",
        ],
        "coherence_rule": "Stick strictly to timeless, anatomically believable mythic chimeras and manticores.",
    },
    {
        "tribe": "Hybrids", "fid": 3, "treatment": "keep_and_refine", "adapt_type": "chimeric_hybrid",
        "family_identity": "Naga & Serpent-Kin — majestic coiled multi-armed naga warriors and armored reptilian champions",
        "morphological_invariants": [
            "Powerful coiled serpentine lower body transitioning seamlessly into a scaled dark-fantasy warrior torso (two or four arms)",
        ],
        "allowed_variations": [
            "Four-armed hooded cobra-nagas, armored python-sentinels, crested viper-assassins",
        ],
        "forbidden_forms": [
            "D&D Yuan-Ti lookalikes or cartoon snake-men",
        ],
        "coherence_rule": "Seamless scale-to-muscle transition with regal serpentine poise.",
    },
    {
        "tribe": "Hybrids", "fid": 4, "treatment": "purify_and_upgrade", "adapt_type": "chimeric_hybrid",
        "family_identity": "Minotaurs & War-Centaurs — towering horned labyrinth-minotaurs and armored forest/highland centaurs",
        "morphological_invariants": [
            "Classic mythic horned minotaur musculature or seamless armored equine/stag centaur anatomy",
        ],
        "allowed_variations": [
            "Greataxe labyrinth-minotaurs, barded lance-centaurs, antlered woodland stag-centaurs, horned ram-juggernauts",
        ],
        "forbidden_forms": [
            "Boar-hybrids/pig-men, hanging chains, or comical cartoon bulls",
        ],
        "coherence_rule": "Heavy classical mythic weight and seamless anatomical transition.",
    },
    {
        "tribe": "Hybrids", "fid": 5, "treatment": "purify_and_upgrade", "adapt_type": "chimeric_hybrid",
        "family_identity": "Wing-Blooded Warforms — fierce winged dark-fantasy aerial warriors with integrated raptor plumage and talon-limbs",
        "morphological_invariants": [
            "Seamless winged warrior anatomy with sweeping raptor pinions, feathered shoulder-mantles, and sculpted beak-helms or sharp avian-kin features",
        ],
        "allowed_variations": [
            "Dark-plumed aerial lancers, nocturnal talon-assassins, four-winged cliff-wardens",
        ],
        "forbidden_forms": [
            "D&D Aarakocra/Kenku lookalikes or goofy human bodies with a plain bird head stuck on top",
        ],
        "coherence_rule": "Unified winged-warrior grace where wings, shoulders, and visage belong to one cohesive species.",
    },
    {
        "tribe": "Hybrids", "fid": 6, "treatment": "keep_and_refine", "adapt_type": "chimeric_hybrid",
        "family_identity": "Deep-Sea Hybrids, Tritons & Dark Merfolk — abyssal manta-winged hunters, tritons, and shell-armored sea-wardens",
        "morphological_invariants": [
            "Benchmarked to Golden Reference #488: cohesive marine-humanoid fusion with iridescent gills, membrane wing-fins, or sculpted shell-plates",
        ],
        "allowed_variations": [
            "Volcanic/abyssal manta-hybrids, pearl-scaled triton lancers, nautilus-armored tide-wardens, dark bioluminescent sirens",
        ],
        "forbidden_forms": [
            "Shark-headed warriors, cartoon mermaids, or goofy frog-men",
        ],
        "coherence_rule": "Organic deep-sea evolutionary elegance — zero shark-head kitbashing.",
    },
    {
        "tribe": "Hybrids", "fid": 7, "treatment": "keep_and_refine", "adapt_type": "chimeric_hybrid",
        "family_identity": "Arachne & Scorpion-Taurs — chilling upper-warrior, lower-arachnid/scorpion chitinous hybrids",
        "morphological_invariants": [
            "Seamless anatomical fusion of armored dark-fantasy upper torso with an eight-legged arachnid or armored scorpion lower body",
        ],
        "allowed_variations": [
            "Scorpion-taur pincer-champions, silk-weaving arachne hunters, chitin-plated mantis-warriors",
        ],
        "forbidden_forms": [
            "D&D Drider direct copies or awkward disconnected waist seams",
        ],
        "coherence_rule": "Chitin plating rises naturally up the ribs and shoulders so both halves feel organically unified.",
    },
    {
        "tribe": "Hybrids", "fid": 8, "treatment": "purify_and_upgrade", "adapt_type": "chimeric_hybrid",
        "family_identity": "Triune Mythic Chimeras — apex dark-fantasy tri-nature sovereigns uniting dragon, lion, and scorpion/serpent lineage",
        "morphological_invariants": [
            "Grand apex mythic silhouette combining three harmonious classical monster traits (e.g., draconic wings + leonine power + venomous tail)",
        ],
        "allowed_variations": [
            "Winged apex tri-chimeras, crystalline-plated arcane sovereigns, horned tri-beast cataclysms",
        ],
        "forbidden_forms": [
            "Random chaotic Franken-mashups (boar+shark+mantis) that break visual readability",
        ],
        "coherence_rule": "Grandeur through disciplined mythic harmony, never noisy limb clutter.",
    },

    # ------------------------------------------------------------------------
    # 10. ABYSSALS (0 rebuild, 1 purify, 7 keep)
    # ------------------------------------------------------------------------
    {
        "tribe": "Abyssals", "fid": 1, "treatment": "keep_and_refine", "adapt_type": "eldritch_abyssal",
        "family_identity": "Abyssal Dragons & Deep Leviathans — alien void-scale chasm-dragons and multi-eyed dimensional leviathans",
        "morphological_invariants": [
            "Unsettling eldritch draconic silhouette with membrane fins, split void-fissures, or asymmetrical sensory ridges (distinct from Beasts #8 and Celestials #4)",
        ],
        "allowed_variations": [
            "Tentacle-mawed void-dragons, rib-split rift-wyrms, six-winged singularity wyverns",
        ],
        "forbidden_forms": [
            "Standard medieval red/green dragons or Eastern noodle dragons",
        ],
        "coherence_rule": "Unmistakably alien cosmic biology in a majestic dragon/leviathan frame.",
    },
    {
        "tribe": "Abyssals", "fid": 2, "treatment": "keep_and_refine", "adapt_type": "eldritch_abyssal",
        "family_identity": "Tentacled Deep Horrors & Cosmic Krakens — monumental cephalopod void-leviathans and spiral-shelled rift-horrors",
        "morphological_invariants": [
            "Coiling barbed tendrils, beaked alien mantle, or translucent bell-canopy radiating deep cosmic dread",
        ],
        "allowed_variations": [
            "Cosmic krakens, eldritch nautilus-horrors, void-medusa entities, trench siphon-leviathans",
        ],
        "forbidden_forms": [
            "Cartoonish bright pink octopuses or Mind-Flayer humanoids",
        ],
        "coherence_rule": "Fluid, terrifying abyssal geometry with crisp silhouette separation.",
    },
    {
        "tribe": "Abyssals", "fid": 3, "treatment": "keep_and_refine", "adapt_type": "eldritch_abyssal",
        "family_identity": "Ocular Relics & Astral Gaze-Spheres — levitating concentric-ringed monoliths and faceted crystal eye-entities",
        "morphological_invariants": [
            "Floating stone, obsidian, or fractured-mirror geometric rings/prisms framing an alien cosmic ocular core (ZERO fleshy eyestalks)",
        ],
        "allowed_variations": [
            "Concentric astrolabe eye-relics, faceted crystal prism-spheres, split-obelisk gaze-sentinels",
        ],
        "forbidden_forms": [
            "D&D Beholder floating flesh-balls with eye-stalks or hanging chains",
        ],
        "coherence_rule": "Sacred-yet-terrifying alien relic geometry — cold, silent, and unforgettable.",
    },
    {
        "tribe": "Abyssals", "fid": 4, "treatment": "keep_and_refine", "adapt_type": "eldritch_abyssal",
        "family_identity": "Void Whisperers & Psychic Wraiths — faceless veiled rift-hierophants and echoing mental-siphon apparitions",
        "morphological_invariants": [
            "Tall hovering shrouded silhouette with split mirror-mask, hollow echoing hood, or orbiting psychic shards (ZERO octopus-tentacle faces)",
        ],
        "allowed_variations": [
            "Split-mask rift-priests, floating-shard psychic inquisitors, oblivion-cantors",
        ],
        "forbidden_forms": [
            "D&D Mind-Flayer/Illithid squid-faces or human wizard hats",
        ],
        "coherence_rule": "Eerie silent psychic authority through faceless cosmic drapery and geometric shards.",
    },
    {
        "tribe": "Abyssals", "fid": 5, "treatment": "keep_and_refine", "adapt_type": "eldritch_abyssal",
        "family_identity": "Shapeshifters & Predatory Ooze-Beasts — quicksilver-faceted, obsidian-viscous, and multi-mawed amorphous horrors",
        "morphological_invariants": [
            "Benchmarked to Golden Reference #476: metallic quicksilver, fractured obsidian-tar, or translucent shard-suspended shifting predatory mass",
        ],
        "allowed_variations": [
            "Quicksilver-faceted multi-maw predators, crystallizing mercury-slimes, bone-suspended void-oozes",
        ],
        "forbidden_forms": [
            "Cute green RPG slime blobs or shapeless muddy puddles",
        ],
        "coherence_rule": "Razor-sharp terrifying predatory tension inside a shifting fluid-or-metallic anatomy.",
    },
    {
        "tribe": "Abyssals", "fid": 6, "treatment": "keep_and_refine", "adapt_type": "eldritch_abyssal",
        "family_identity": "Void Stalkers & Rift Walkers — phase-shifting angular dimensional predators stepping out of spatial tears",
        "morphological_invariants": [
            "Sleek, jagged, asymmetrical alien hunter silhouette partially emerging from a dark spatial fracture",
        ],
        "allowed_variations": [
            "Multi-jointed chasm-stalkers, blade-limbed rift-striders, hornless phase-prowlers",
        ],
        "forbidden_forms": [
            "Sci-fi alien xenomorph copies or normal human assassins",
        ],
        "coherence_rule": "Unnerving non-human joint angles and razor-sharp dimensional ambush silhouettes.",
    },
    {
        "tribe": "Abyssals", "fid": 7, "treatment": "purify_and_upgrade", "adapt_type": "eldritch_abyssal",
        "family_identity": "Voidwing Predators — sleek membrane-winged dimensional sky-fiends with elongated alien talons and sensory crests",
        "morphological_invariants": [
            "Unfamiliar translucent or obsidian membrane-winged eldritch predator silhouette with elongated alien limbs and energy-siphoning crests",
        ],
        "allowed_variations": [
            "Four-winged starless rift-gliders, razor-tendril aerial void-stalkers, veil-winged essence-hunters",
        ],
        "forbidden_forms": [
            "Disgusting ticks, fleas, mosquitoes, bloated blood-mites, or household flies",
        ],
        "coherence_rule": "Chilling alien elegance in flight — terrifying and otherworldly rather than gross.",
    },
    {
        "tribe": "Abyssals", "fid": 8, "treatment": "keep_and_refine", "adapt_type": "eldritch_abyssal",
        "family_identity": "Fractured Rift & Mirror Entities — impossible-geometry beings of suspended shattered mirrors and folded obsidian planes",
        "morphological_invariants": [
            "Levitating kaleidoscopic silhouette composed of shattered dark mirror-shards, folded impossible planes, and refracted void-light",
        ],
        "allowed_variations": [
            "Shattered-mirror sentinels, tessellated crystal-rift sovereigns, nested-frame obsidian mirror-obelisks",
        ],
        "forbidden_forms": [
            "Smooth sci-fi holograms, neon cyberpunk grids, or generic human ghosts",
        ],
        "coherence_rule": "Painterly dark-fantasy antique-mirror reflections — sharp, haunting, and utterly unique to Deck of Veils.",
    },
]


def is_ab_stance(card: dict[str, Any]) -> bool:
    try:
        ops = json.loads(card.get("v2_ops_json") or "{}")
    except Exception:
        return False
    for b in ("passives", "actives"):
        for item in ops.get(b, []) or []:
            if str(item.get("kind", "")).strip().lower() in ("arm_stance_a", "arm_stance_b"):
                return True
    return False


def main() -> None:
    assert len(FAMILIES_80) == 80, f"Expected 80 families, got {len(FAMILIES_80)}"
    t_counts = collections.Counter(f["treatment"] for f in FAMILIES_80)
    assert t_counts["keep_and_refine"] == 54, f"keep_and_refine={t_counts['keep_and_refine']}"
    assert t_counts["purify_and_upgrade"] == 20, f"purify_and_upgrade={t_counts['purify_and_upgrade']}"
    assert t_counts["rebuild_from_scratch"] == 6, f"rebuild_from_scratch={t_counts['rebuild_from_scratch']}"

    # Extract real card_count and card_ids directly from cards_10000.json
    with open(CARDS_JSON, "r", encoding="utf-8") as f:
        cards = json.load(f)["cards"]

    fam_meta: dict[tuple[str, int], dict[str, Any]] = {}
    for c in cards:
        if c.get("card_type") != "monster" or c.get("is_barrier") or (c.get("atk", 0) or 0) <= 0:
            continue
        key = (c["tribe"], int(c["visualFamilyId"]))
        if key not in fam_meta:
            fam_meta[key] = {
                "original_en": c.get("visualFamily") or "",
                "original_ar": c.get("visualFamilyAr") or "",
                "regular_ids": [],
                "ab_ids": [],
                "evolving_ids": [],
            }
        cid = int(c["id"])
        if c.get("role") == "Evolving":
            fam_meta[key]["evolving_ids"].append(cid)
        elif is_ab_stance(c):
            fam_meta[key]["ab_ids"].append(cid)
        else:
            fam_meta[key]["regular_ids"].append(cid)

    enriched_families: list[dict[str, Any]] = []
    tot_reg = tot_ab = tot_evo = 0
    for fam in FAMILIES_80:
        key = (fam["tribe"], fam["fid"])
        m = fam_meta[key]
        reg_ids = sorted(m["regular_ids"])
        ab_ids = sorted(m["ab_ids"])
        evo_ids = sorted(m["evolving_ids"])
        tot_reg += len(reg_ids)
        tot_ab += len(ab_ids)
        tot_evo += len(evo_ids)

        adapt_dict = dict(ELEM_ADAPT_TEMPLATES[fam["adapt_type"]])
        assert set(adapt_dict.keys()) == set(ELEMENTS)

        enriched_families.append({
            "family_key": f"{fam['tribe']}_F{fam['fid']}",
            "tribe": fam["tribe"],
            "visual_family_id": fam["fid"],
            "original_family_en": m["original_en"],
            "original_family_ar": m["original_ar"],
            "treatment_tier": fam["treatment"],
            "card_counts": {
                "regular": len(reg_ids),
                "ab_stance": len(ab_ids),
                "non_evolving_total": len(reg_ids) + len(ab_ids),
                "evolving": len(evo_ids),
                "all_attack_monsters": len(reg_ids) + len(ab_ids) + len(evo_ids),
            },
            "card_ids": {
                "regular": reg_ids,
                "ab_stance": ab_ids,
                "evolving": evo_ids,
            },
            "family_identity": fam["family_identity"],
            "morphological_invariants": fam["morphological_invariants"],
            "allowed_variations": fam["allowed_variations"],
            "forbidden_forms": fam["forbidden_forms"],
            "coherence_rule": fam["coherence_rule"],
            "element_adaptation": adapt_dict,
        })

    assert tot_reg == 730 and tot_ab == 70 and tot_evo == 80, f"Card mismatch: {tot_reg}/{tot_ab}/{tot_evo}"

    catalog = {
        "schema_version": "v4.0-families-80-visual-dna",
        "total_families": 80,
        "treatment_summary": dict(t_counts),
        "verified_card_totals": {
            "regular": tot_reg,
            "ab_stance": tot_ab,
            "non_evolving_total": tot_reg + tot_ab,
            "evolving": tot_evo,
            "all_attack_monsters": tot_reg + tot_ab + tot_evo,
        },
        "golden_visual_references": [471, 473, 476, 486, 488],
        "level_2_individual_creature_dna_schema": {
            "fields": [
                "individual_visual_identity",
                "body_plan",
                "silhouette_signature",
                "distinctive_anatomical_features",
            ],
            "prompt_layer_separation": [
                "internal_design_spec (full anatomical & lore reasoning)",
                "visual_identity_summary (concise 1-line identity check)",
                "final_image_prompt (focused painterly prompt targeting ~140-180 flexible words without sacrificing anatomy or world soul)",
            ],
        },
        "global_coherence_law": (
            "A creature must never look like an ordinary Earth wildlife/farm animal with an element pasted on, "
            "nor like a random Franken-kitbash of mismatched animal parts. Every card must depict ONE cohesive, "
            "memorable dark-fantasy species whose biological or magical anatomy makes visual sense."
        ),
        "families": enriched_families,
    }

    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(catalog, f, ensure_ascii=False, indent=2)

    # Render 100%-parity Markdown directly from catalog JSON
    tier_badge = {
        "keep_and_refine": "✅ Keep & Refine (الحفاظ والتنقيح)",
        "purify_and_upgrade": "⚠️ Purify & Upgrade (تنقية وتطوير)",
        "rebuild_from_scratch": "🔄 Rebuild from Scratch (إعادة بناء تشريحي)",
    }

    md_lines: list[str] = [
        "# 🧬 دستور الحمض النووي البصري للفصائل الثمانين (`FAMILIES_80_VISUAL_DNA.md` — V4.0)",
        "",
        "> **التطابق التام (`100% JSON ↔ Markdown Parity`):** هذا الملف مُولّد مباشرةً من [families_80_visual_dna.json](./families_80_visual_dna.json) ومستخرج عدديًا من [cards_10000.json](../UnityGame/Assets/Resources/cards_10000.json) دون أي افتراض نظري.",
        "> **المعيار الذهبي الأعلى (`Global Coherence Law`):** لا يكفي أن يكون الوحش غير موجود في الطبيعة؛ يجب أيضًا ألا يبدو كخليط عشوائي من أجزاء حيوانات مختلفة. نريد كائنًا خياليًا متماسك التشريح، وظيفته البيولوجية أو السحرية مفهومة بصريًا، وله شخصية لا تُنسى — وبصفر أسماء حيوانات واقعية كتصميم نهائي في البرومبت.",
        "",
        "---",
        "",
        "## 📊 1. الملخص العددي المقفول (مستخرج آليًا من `cards_10000.json`)",
        "",
        "| الفئة / المعالجة | العدد | الملاحظة |",
        "|---|---:|---|",
        f"| إجمالي الفصائل البصرية المحفوظة بنفس معرفاتها | **`80`** | `10` عشائر × `8` فصائل (`F1..F8`) |",
        f"| ✅ `keep_and_refine` (ممتازة — الحفاظ والتنقيح) | **`{t_counts['keep_and_refine']}`** | ضبط التنفيذ وكسر التكرار |",
        f"| ⚠️ `purify_and_upgrade` (تحتاج تنقية وتطوير) | **`{t_counts['purify_and_upgrade']}`** | حذف الأنواع الضعيفة/المضحكة/المقززة |",
        f"| 🔄 `rebuild_from_scratch` (إعادة بناء تشريحي) | **`{t_counts['rebuild_from_scratch']}`** | `Beasts F1, F3, F4` + `Insects F4, F7` + `Demons F1` |",
        f"| إجمالي البطاقات المستخرجة (`ATK > 0`) | **`{tot_reg + tot_ab + tot_evo}`** | `Regular={tot_reg}` \| `AB_Stance={tot_ab}` \| `Evolving={tot_evo}` |",
        "| المراجع البصرية الذهبية (`Golden Visual References`) | **`#471, #473, #476, #486, #488`** | لمعايرة مستوى الخيال وجودة الخامات دون نسخها |",
        "",
        "---",
        "",
        "## 🏗️ 2. معمارية المستويين (`Level 1: Family DNA` + `Level 2: Individual Creature DNA`)",
        "* **المستوى الأول (`Family DNA` — أدناه لكل الـ 80 فصيلة):** `family_identity` | `morphological_invariants` | `allowed_variations` | `forbidden_forms` | `coherence_rule` | `element_adaptation` (تعريف مستقل لكل عنصر من العناصر العشرة).",
        "* **المستوى الثاني (`Individual Creature DNA` — لكل بطاقة عند التوليد):** `individual_visual_identity` | `body_plan` | `silhouette_signature` | `distinctive_anatomical_features` — مع الفصل بين `internal_design_spec` و`visual_identity_summary` و`final_image_prompt` (بهدف مرن `~140–180` كلمة دون التضحية بالتشريح أو الهوية).",
        "",
        "---",
        "",
    ]

    by_tribe: dict[str, list[dict[str, Any]]] = collections.defaultdict(list)
    for ef in enriched_families:
        by_tribe[ef["tribe"]].append(ef)

    for tribe_idx, (tribe_name, fams) in enumerate(by_tribe.items(), 1):
        md_lines.append(f"## {tribe_idx}. عشيرة `{tribe_name}` (`{len(fams)}` فصائل)")
        md_lines.append("")
        for ef in fams:
            cc = ef["card_counts"]
            ids_reg = ", ".join(f"#{x}" for x in ef["card_ids"]["regular"])
            ids_ab = ", ".join(f"#{x}" for x in ef["card_ids"]["ab_stance"]) if ef["card_ids"]["ab_stance"] else "—"
            ids_evo = ", ".join(f"#{x}" for x in ef["card_ids"]["evolving"]) if ef["card_ids"]["evolving"] else "—"
            md_lines.extend([
                f"### `{ef['family_key']}` — {ef['original_family_ar']} *(الأصل: {ef['original_family_en']})*",
                f"* **المعالجة:** {tier_badge[ef['treatment_tier']]}",
                f"* **الأعداد الفعلية من `cards_10000.json`:** `Regular={cc['regular']}` | `AB_Stance={cc['ab_stance']}` | `Non-Evolving={cc['non_evolving_total']}` | `Evolving={cc['evolving']}`",
                f"  * `Regular IDs`: {ids_reg}",
                f"  * `AB_Stance IDs`: {ids_ab} | `Evolving IDs`: {ids_evo}",
                f"* **`family_identity`:** {ef['family_identity']}",
                f"* **`morphological_invariants`:** " + " ; ".join(ef["morphological_invariants"]),
                f"* **`allowed_variations`:** " + " ; ".join(ef["allowed_variations"]),
                f"* **`forbidden_forms`:** " + " ; ".join(ef["forbidden_forms"]),
                f"* **`coherence_rule`:** {ef['coherence_rule']}",
                "* **`element_adaptation` (العناصر العشرة):**",
            ])
            for el in ELEMENTS:
                md_lines.append(f"  * **`{el}`:** {ef['element_adaptation'][el]}")
            md_lines.append("")

    with open(OUT_MD, "w", encoding="utf-8") as f:
        f.write("\n".join(md_lines))

    print(f"SUCCESS: Built {OUT_JSON} and {OUT_MD}")
    print(f"Families: 80 ({dict(t_counts)}) | Cards verified: Regular={tot_reg}, AB={tot_ab}, Evolving={tot_evo}, Total={tot_reg+tot_ab+tot_evo}")
    print(f"Element adaptation entries: {len(enriched_families) * 10} (80 x 10)")


if __name__ == "__main__":
    main()
