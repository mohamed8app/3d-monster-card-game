# -*- coding: utf-8 -*-
"""
Barrier Visual DNA Generator — Deck of Veils (V4: 150 Inanimate Barriers & Colossal Castles)
Generates all 150 Barrier prompts (120 Element-Path + 30 Playstyle/A-B Colossal Castles)
in the exact late-1990s aged dark-fantasy 2D oil-painting style matching the 800 Monsters.

Structure per Element (15 Barriers x 10 Elements = 150 total):
  - 12 Element-Path Barriers (T1=3, T2=3, T3=2, T4=2, T5=1, T6=1) across 4 locked pillars:
      1. Great Walls, Colossal Gates, Fortified Bridges & Elemental Dams (3/element)
      2. Colossal Cliffs, Chasms & Primeval Natural Formations (3/element)
      3. Arcane Energy Shields, Force Domes & Deflecting Magic Barriers (3/element)
      4. Pure Elemental Force Walls — Fire Wall, Tsunami Wave, Ice Wall, Cyclone, Thunder-Vortex, Sandstorm, etc. (3/element)
  - 3 Playstyle / A-B Barriers (T3=1, T5=1, T7=1):
      - 100% Colossal Castles & Fortresses escalating dramatically in scale:
        T3 = Fortified Keep & Bastion | T5 = Colossal Tiered Fortress | T7 = Supreme Legendary World-Citadel.

Outputs:
  - d:\\deck game\\Docs\\barriers_visual_manifest.json
  - C:\\Users\\mohamed\\Desktop\\شيت_الحواجز_والدروع_150_Replace.xlsx (sorted by numeric ID, Card_Art_Assistant ready)
"""

from __future__ import annotations

import collections
import json
import os
import re
from typing import Any

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill

CARDS_JSON = r"d:\deck game\UnityGame\Assets\Resources\cards_10000.json"
CARDS_AR_JSON = r"d:\deck game\UnityGame\Assets\Resources\Data\cards_ar.json"
MANIFEST_JSON = r"d:\deck game\Docs\barriers_visual_manifest.json"
DESKTOP_BARRIERS_XLSX = os.path.join(os.path.expanduser("~"), "Desktop", "شيت_الحواجز_والدروع_150_Replace.xlsx")

PROMPT_VERSION = "v4.0-barriers-150-elemental-and-castles"

STYLE_OPEN = (
    "Late-1990s aged dark-fantasy 2D oil and acrylic painting on linen canvas (HoMM III / 1998 tabletop spirit), "
    "warm antique varnish, visible brushwork, dramatic Rembrandt chiaroscuro, vertical 3:4 portrait."
)

CREATIVE_FREEDOM = (
    "Creative Expression Freedom: choose the most monumental architectural or natural camera perspective, "
    "scale, and dramatic lighting; sole inanimate focal barrier (~75-80% of frame) with instant small-card "
    "silhouette clarity and battle-tested realism."
)

BARRIER_EXCLUSIONS = (
    "Exclusions: 100% inanimate structure or elemental phenomenon only—no living creatures, no monsters, "
    "no golems, no humans or soldiers, no 3D CGI/photo/cartoon/anime, no modernity/steampunk, no real-world "
    "flags/emblems/historical or Egyptian motifs, no text, frames, borders, or watermarks."
)

TIER_SCALE_PHRASE: dict[int, str] = {
    1: "compact gritty frontline defensive obstacle with raw rugged silhouette and battle-worn scars",
    2: "sturdy tactical fortification of imposing height, weathered durability, and clear defensive mass",
    3: "heavy high-craft defensive landmark radiating formidable unyielding resilience",
    4: "elite monumental defensive structure towering decisively across the battlefield",
    5: "vast masterwork bastion of breathtaking scale dominating the entire horizon",
    6: "ancient mythic defensive wonder whose overwhelming majesty bends the surrounding atmosphere",
    7: "supreme legendary unbreakable world-landmark of awe-inspiring apocalyptic grandeur",
}

# 12 distinct Element-Path Barrier concepts per Element (3 Walls/Gates, 3 Cliffs/Natural, 3 Magic Shields, 3 Elemental Force Walls)
ELEMENT_12_BARRIERS: dict[str, list[tuple[str, str]]] = {
    "Fire": [
        # Pillar 1: Walls, Gates, Bridges, Dams (3)
        ("Great Wall / Gate", "colossal soot-dark volcanic aqueduct wall spanning a narrow canyon with glowing magma sluice-channels pouring between heavy stone arches"),
        ("Great Wall / Gate", "towering bronze-clad fortress gate sealed by massive forged-iron doors radiating dry furnace heat across a scorched mountain pass"),
        ("Great Wall / Gate", "fortified jagged basalt rampart wall reinforced with burnished-brass buttresses and scarred by centuries of siege impacts"),
        # Pillar 2: Cliffs & Natural Formations (3)
        ("Colossal Cliff", "sheer towering cliff-wall of interlocking hexagonal black-basalt columns rising like an unscalable volcanic precipice"),
        ("Colossal Cliff", "jagged curved crescent of hardened obsidian lava-spires thrust upward from fractured bedrock to block the valley"),
        ("Colossal Cliff", "monumental red-hot terracotta and dark slate canyon crag split by glowing dry hearth-fissures"),
        # Pillar 3: Arcane Magic Shields (3)
        ("Magic Shield", "immense semi-transparent dome of woven golden-crimson arcane fire-ward deflecting incoming force in luminous geometric ripples"),
        ("Magic Shield", "vertical translucent curtain of forged solar-amber runic force-barrier anchored between two weathered bronze monolith-posts"),
        ("Magic Shield", "faceted crystalline amber-gold energy shield hovering solidly across a ruined stone archway like an impenetrable fiery prism"),
        # Pillar 4: Pure Elemental Force Walls (3)
        ("Elemental Force Wall", "titanic roaring wall of towering crimson-and-gold flames surging vertically into smoky dusk skies to seal the entire pass"),
        ("Elemental Force Wall", "blinding cascading curtain of molten volcanic fire falling from a fractured high ridge like an impassable burning waterfall"),
        ("Elemental Force Wall", "swirling colossal firestorm vortex of rising embers, dry ash, and searing white-gold flame-columns blocking the horizon"),
    ],
    "Water": [
        ("Great Wall / Gate", "monumental weathered limestone sea-gate with massive timber-and-bronze doors braced against surging dark ocean foam"),
        ("Great Wall / Gate", "colossal arched stone river-dam spanning a misty canyon with roaring white cascades spilling through fortified spillways"),
        ("Great Wall / Gate", "twin-towered flooded stone causeway bridge spanned by heavy weathered iron harbor-booms above churning dark tides"),
        ("Colossal Cliff", "sheer towering coastal cliff-wall of wet dark basalt and calcified white sea-coral rising vertically from turbulent black surf"),
        ("Colossal Cliff", "massive semicircular reef-barrier of petrified giant coral-spires and barnacle-armored sea-stacks blocking a foggy strait"),
        ("Colossal Cliff", "imposing canyon wall of slick emerald-slate rock pouring dozens of cold silver mountain waterfalls across the path"),
        ("Magic Shield", "vast translucent dome of pressurized shimmering aquamarine water-magic holding back the storm with crisp refractive ripples"),
        ("Magic Shield", "towering vertical sheet of luminous deep-jade arcane liquid barrier sealed between submerged mossy stone pillars"),
        ("Magic Shield", "concentric layered shields of swirling translucent sea-glass energy glowing faintly with pale bioluminescent depth-light"),
        ("Elemental Force Wall", "colossal towering tsunami tidal wave frozen at its majestic crest like a solid mountain of dark teal water and sunlit seafoam"),
        ("Elemental Force Wall", "immense vertical curtain of surging pressurized ocean currents rising straight out of a flooded sunken courtyard"),
        ("Elemental Force Wall", "raging towering waterspout cyclone of dark storm-water and luminous mist spinning solidly across a misty mountain gorge"),
    ],
    "Nature": [
        ("Great Wall / Gate", "ancient moss-covered stone forest gatehouse bound shut by massive thick living ironwood vines and weathered oak doors"),
        ("Great Wall / Gate", "colossal overgrown stone aqueduct-wall swallowed by centuries of gnarled canopy roots and cascading woodland foliage"),
        ("Great Wall / Gate", "fortified ruined abbey rampart wall reinforced by giant petrified timber palisades and autumn-russet ivy"),
        ("Colossal Cliff", "sheer mossy canyon cliff-face crowned with towering ancient redwoods whose massive roots form an unscalable natural wall"),
        ("Colossal Cliff", "impenetrable mountain ridge of giant petrified ironwood trunks and mossy granite boulders sealing a misty forest valley"),
        ("Colossal Cliff", "colossal natural arch of fused ancient timber and limestone crags choked with dense impenetrable briars"),
        ("Magic Shield", "luminous translucent dome of woven emerald-and-amber botanical light-filaments pulsing softly amidst drifting golden forest spores"),
        ("Magic Shield", "towering vertical ward-curtain of shimmering sage-green arcane energy framed by ancient carved megalith stones"),
        ("Magic Shield", "interlocking crystalline amber-sap energy barrier glowing warmly across a shadowy primeval woodland threshold"),
        ("Elemental Force Wall", "colossal impenetrable wall of giant twisted living thorn-vines and barbed ironwood briars surging upward to block the sky"),
        ("Elemental Force Wall", "towering living rampart of tightly woven ancient tree-roots and massive blossoming crimson-thorn branches"),
        ("Elemental Force Wall", "vast swirling wall of dense autumn leaves, drifting luminescent forest spores, and tangled rising canopy-boughs"),
    ],
    "Electric": [
        ("Great Wall / Gate", "towering dark-slate fortress wall crowned with oxidized verdigris-copper lightning-spires crackling with crisp white-gold arcs"),
        ("Great Wall / Gate", "colossal storm-lashed iron-and-basalt citadel gate bridged by glowing static-charged bronze conductors"),
        ("Great Wall / Gate", "fortified high-altitude stone viaduct spanned by crackling pale-cyan voltaic barriers beneath racing thunderheads"),
        ("Colossal Cliff", "sheer jagged mountain precipice of magnetized dark iron-ore and fused fulgurite-glass pillars under storm glare"),
        ("Colossal Cliff", "towering fractured ridge of shattered basalt crags where heavy loose iron boulders float motionless in static suspension"),
        ("Colossal Cliff", "imposing dark storm-blasted canyon cliff streaked with luminous pale fulgurite veins carved by ancient lightning"),
        ("Magic Shield", "immense crackling hemisphere of translucent ice-blue and white-gold voltaic energy-lattice deflecting strikes cleanly"),
        ("Magic Shield", "vertical translucent sheet of taut geometric storm-silver force-barrier humming between weathered pewter pillars"),
        ("Magic Shield", "layered prismatic barrier of magnetized pale-cyan arcane arcs anchored across a ruined open-sky stone colonnade"),
        ("Elemental Force Wall", "titanic raging thunder-vortex cyclone of dark storm-clouds and blinding vertical lightning-bolts sealing the entire horizon"),
        ("Elemental Force Wall", "impassable shimmering curtain of cascading forked white-gold lightning bolts pouring continuously from storm clouds to bedrock"),
        ("Elemental Force Wall", "colossal spinning tempest of electrified silver-indigo gale-rings and crackling thunder-sparks blocking a highland pass"),
    ],
    "Ice": [
        ("Great Wall / Gate", "massive frost-armored northern stone bastion wall encased in thick translucent black permafrost and heavy iron-bound doors"),
        ("Great Wall / Gate", "colossal arched glacial stone bridge fortified with jagged icicle-portcullis spears over a bottomless snowy chasm"),
        ("Great Wall / Gate", "towering rime-crusted fortress gate carved seamlessly into a sheer white-and-slate alpine glacier"),
        ("Colossal Cliff", "sheer monumental cliff-face of ancient blue-white glacial ice towering hundreds of feet above a frozen rocky valley"),
        ("Colossal Cliff", "impenetrable jagged ridge of angled black-ice spires and snow-packed granite crags catching rose-gold twilight"),
        ("Colossal Cliff", "colossal frozen mountain waterfall solidified into a towering glass-hard curtain of pale turquoise ice columns"),
        ("Magic Shield", "gleaming translucent dome of faceted geometric permafrost-crystal magic refracting crisp winter dawn light"),
        ("Magic Shield", "vertical mirror-smooth sheet of shimmering silver-blue frost-ward energy suspended between carved stone monoliths"),
        ("Magic Shield", "layered hexagonal crystalline ice-barrier hovering solidly across a frozen abbey archway in sparkling diamond-dust mist"),
        ("Elemental Force Wall", "titanic jagged glacial ice-wall erupting violently upward in colossal razor-edged crystal slabs to seal the battlefield"),
        ("Elemental Force Wall", "blinding towering blizzard-wall of howling white snow, freezing pale-blue mist, and swirling razor sleet"),
        ("Elemental Force Wall", "monumental rising glacier-wave of shattered translucent ice-shards frozen in an unstoppable defensive crest"),
    ],
    "Earth": [
        ("Great Wall / Gate", "colossal curved defensive stone dam-wall braced by monumental stepped granite buttresses across a deep red-rock canyon"),
        ("Great Wall / Gate", "massive cyclopean fortress wall of interlocking unmortared granite monoliths with a sealed heavy bronze vault-gate"),
        ("Great Wall / Gate", "towering fortified quarry-bridge wall armored in raw copper-veined stone slabs and rugged defensive battlements"),
        ("Colossal Cliff", "sheer towering canyon cliff-wall of striated terracotta sandstone and dark slate rising straight into hazy highland clouds"),
        ("Colossal Cliff", "impenetrable jagged barricade of colossal angled stone spikes and fractured bedrock slabs thrust upward from the earth"),
        ("Colossal Cliff", "monumental prehistoric granite precipice pierced by gleaming veins of raw quartz and oxidized copper-ochre ore"),
        ("Magic Shield", "massive faceted amber-and-slate crystalline force-shield anchored in living bedrock with subtle glowing mineral geometry"),
        ("Magic Shield", "towering translucent ochre-gold tectonic ward-curtain holding heavy fractured boulders suspended in calm gravitational stasis"),
        ("Magic Shield", "interlocking hexagonal shield-wall of dense shimmering stone-and-crystal arcane plates sealing a subterranean archway"),
        ("Elemental Force Wall", "titanic rising tectonic cliff-wall of shattered bedrock and towering stone plates erupting straight out of the cracked ground"),
        ("Elemental Force Wall", "colossal cascading landslide-curtain of heavy boulders, fractured slate, and dry ochre dust forming an impassable rocky rampart"),
        ("Elemental Force Wall", "monumental jagged wall of towering raw quartz-and-granite crystal spires bursting upward across a mountain pass"),
    ],
    "Dark": [
        ("Great Wall / Gate", "ominous towering black-stone fortress wall crowned with corroded wrought-iron spikes and a massive sealed crypt-gate"),
        ("Great Wall / Gate", "colossal twin-towered Gothic stone bridge spanning a mist-choked abyss under a pale veiled moon"),
        ("Great Wall / Gate", "ancient weathered obsidian rampart wall scarred by centuries of shadow-warfare and framed by drifting cold crypt-fog"),
        ("Colossal Cliff", "sheer ink-black obsidian cliff-wall rising vertically out of a fathomless foggy chasm under a dim eclipse sky"),
        ("Colossal Cliff", "jagged towering ridge of sharp charcoal-slate crags and weathered pale-bone mineral outcrops blocking a desolate moor"),
        ("Colossal Cliff", "imposing dark-basalt canyon precipice split by a narrow shadow-drenched fissure leaking cold lunar mist"),
        ("Magic Shield", "eerie translucent dome of light-absorbing matte-black and pale-silver shadow-ward rippling with hushed chiaroscuro light"),
        ("Magic Shield", "vertical curtain of shimmering smoked-obsidian and tarnished-silver arcane barrier sealed inside a towering Gothic arch"),
        ("Magic Shield", "layered dark-glass mirror-like force-shield floating silently across a forsaken crypt threshold in pale moonlight"),
        ("Elemental Force Wall", "titanic towering wall of impenetrable churning coal-black shadow-smoke and cold pale-silver lunar wisps sealing the horizon"),
        ("Elemental Force Wall", "monumental vertical curtain of dark abyssal eclipse-mist rising like a solid cathedral of living gloom"),
        ("Elemental Force Wall", "colossal swirling dark-void vortex of silent soot-black fog and pale bone-grey shadow ribbons blocking the pass"),
    ],
    "Light": [
        ("Great Wall / Gate", "soaring sunlit alabaster-and-gold curved viaduct wall spanning a vast mountain valley in radiant golden morning shafts"),
        ("Great Wall / Gate", "colossal white-marble sanctuary gate sealed by gleaming tarnished-gold doors and layered cathedral stone buttresses"),
        ("Great Wall / Gate", "monumental ivory-limestone rampart wall inlaid with antique brass reliefs bathed in crisp heroic dawn chiaroscuro"),
        ("Colossal Cliff", "sheer dazzling chalk-white limestone cliff-wall rising above sunlit cloud-seas like a towering natural cathedral"),
        ("Colossal Cliff", "majestic jagged ridge of sun-bleached ivory rock spires catching blazing golden morning rays across a misty gorge"),
        ("Colossal Cliff", "imposing pale-marble canyon precipice crowned by gleaming weathered antique-gold mineral strata"),
        ("Magic Shield", "radiant translucent dome of woven cathedral-gold and pure alabaster light-energy deflecting force in crisp luminous arcs"),
        ("Magic Shield", "towering vertical curtain of shimmering prismatic dawn-light barrier anchored between fluted white-marble pillars"),
        ("Magic Shield", "grand faceted sun-crystal force-shield hovering serenely across a sunlit temple gateway with warm golden chiaroscuro"),
        ("Elemental Force Wall", "titanic blinding curtain of pure vertical golden dawn-light pouring down from parted clouds like a solid wall of radiance"),
        ("Elemental Force Wall", "colossal surging wall of shimmering pale-gold solar beams and luminous dust-motes sealing a vast marble courtyard"),
        ("Elemental Force Wall", "monumental radiant aurora-like pillar-wall of warm ivory and antique-gold light rising majestically into the sky"),
    ],
    "Air": [
        ("Great Wall / Gate", "lofty sky-high sandstone-and-silver citadel wall perched along a dizzying mountain ridge above swirling white cloud-seas"),
        ("Great Wall / Gate", "colossal ruined stone viaduct bridge spanning a vast foggy alpine chasm with sweeping wind-carved defensive arches"),
        ("Great Wall / Gate", "towering weathered slate wind-gate pierced by slender vertical channels that howl with deflecting mountain gales"),
        ("Colossal Cliff", "sheer razor-backed alpine limestone cliff-face jutting straight out of billowing silver-white highland clouds"),
        ("Colossal Cliff", "impenetrable cluster of towering wind-carved sandstone needle-spires rising above a vast misty valley abyss"),
        ("Colossal Cliff", "monumental overhanging mountain precipice swept cleanly by bright pale-silver ribbons of high-altitude wind"),
        ("Magic Shield", "sleek translucent dome of compressed shimmering wind-glass energy bending drifting cloud-mist smoothly around its curve"),
        ("Magic Shield", "towering vertical curtain of crystalline silver-white gale-ward force anchored between slender hilltop temple columns"),
        ("Magic Shield", "layered concentric rings of luminous pale-cyan air-pressure barriers hovering serenely across an open mountain archway"),
        ("Elemental Force Wall", "titanic towering cyclone tornado-wall of roaring silver-white wind-ribbons and racing highland clouds sealing the entire pass"),
        ("Elemental Force Wall", "impassable vertical tempest-curtain of sheared gale-force winds and swirling pale alpine mist blasting skyward"),
        ("Elemental Force Wall", "colossal swirling twin-vortex wall of sunlit cloud-banks and razor-clean wind-currents blocking the horizon"),
    ],
    "Sand": [
        ("Great Wall / Gate", "colossal stepped desert stone-dam wall holding back cascading waterfalls of dry golden sand across a red-rock gorge"),
        ("Great Wall / Gate", "massive weathered terracotta-and-bronze desert fortress gate half-buried in drifting ochre dunes (zero Egyptian motifs)"),
        ("Great Wall / Gate", "towering eroded sandstone viaduct wall spanning a vast arid canyon beneath harsh golden desert sunlight"),
        ("Colossal Cliff", "sheer monumental red-sandstone mesa cliff-wall rising vertically out of cracked arid salt-flats"),
        ("Colossal Cliff", "impenetrable jagged ridge of fused translucent amber desert-glass spires and wind-scoured ochre crags"),
        ("Colossal Cliff", "colossal wind-hollowed terracotta canyon precipice casting deep cool umber shadows across drifting dunes"),
        ("Magic Shield", "shimmering translucent dome of vitrified amber desert-glass energy deflecting heat and blows in crisp golden ripples"),
        ("Magic Shield", "towering vertical curtain of glowing saffron-ochre arcane sand-ward framed by weathered sandstone monoliths"),
        ("Magic Shield", "faceted crystalline honey-gold energy barrier hovering solidly across a ruined desert caravan-courtyard archway"),
        ("Elemental Force Wall", "titanic towering sandstorm haboob wall of churning burnt-sienna dust and roaring golden grit swallowing the entire horizon"),
        ("Elemental Force Wall", "impassable vertical curtain of cascading dry ochre sand and swirling desert-glass shards surging skyward"),
        ("Elemental Force Wall", "colossal spinning desert dust-cyclone vortex rising like a solid pillar of sunlit terracotta sand across a canyon"),
    ],
}

# 30 Playstyle / A-B Barriers = 100% Colossal Castles & Citadels (exact T3, T5, T7 escalation per Element!)
ELEMENT_CASTLES_T3_T5_T7: dict[str, dict[int, str]] = {
    "Fire": {
        3: "formidable volcanic-basalt and burnished-bronze fortified keep built atop a smoking red-rock crag with heavy crenellated towers and dry forge-beacons",
        5: "colossal tiered mountain-foundry fortress-citadel of blackened granite walls, cascading dry lava-moat channels, and towering brass-crowned bastions",
        7: "supreme legendary volcanic sovereign world-citadel rising like an unbreakable dark-iron and gilded-bronze mountain-castle into bruised amber twilight clouds",
    },
    "Water": {
        3: "sturdy storm-lashed coastal stone keep fortified with oxidized-bronze seawalls, arched harbor-gates, and towering weathered lighthouse-bastions",
        5: "colossal tiered sunken-archipelago fortress-citadel rising from turbulent dark-jade waters with cascading stone aqueduct-ramparts and mighty twin keeps",
        7: "supreme legendary oceanic sovereign world-citadel of monumental wet slate, pale coral-ivory towers, and colossal cathedral-scale sea-ramparts defying the storm",
    },
    "Nature": {
        3: "ancient moss-draped stone woodland keep built seamlessly around giant ironwood roots with fortified timber-and-granite battlements",
        5: "colossal tiered primeval forest fortress-citadel crowned with living redwood-canopy towers, ivy-wrapped ramparts, and massive arched stone viaducts",
        7: "supreme legendary world-tree sovereign citadel where monumental weathered limestone castle-spires fuse with a titanic thousand-year-old ancient canopy",
    },
    "Electric": {
        3: "grim highland storm-keep of dark slate and oxidized copper-capped watchtowers standing resolute beneath flashing indigo thunderheads",
        5: "colossal tiered lightning-citadel fortress bristling with antique bronze spire-conductors, fortified stone ramparts, and dramatic backlit storm-glare",
        7: "supreme legendary tempest sovereign world-citadel crowning an iron-ore mountain peak, its towering cathedral-like fortress-spires wreathed in silent static majesty",
    },
    "Ice": {
        3: "rugged frost-rimed northern stone keep perched atop a jagged snowy cliff with heavy glacier-bound battlements and iron-plated gatehouse",
        5: "colossal tiered alpine permafrost fortress-citadel carved straight into translucent blue-white glacial cliffs with towering snow-crowned keep-towers",
        7: "supreme legendary eternal-winter sovereign world-citadel of monumental black-ice and pale-granite spires soaring above an endless frozen mountain sea",
    },
    "Earth": {
        3: "massive cyclopean granite hilltop keep built from colossal interlocked quarry-slabs with squat unyielding watchtowers and heavy bronze gates",
        5: "colossal tiered canyon-quarry fortress-citadel stepping dramatically up a sheer terracotta-and-slate mountainside with multi-layered ramparts",
        7: "supreme legendary tectonic sovereign world-citadel carved directly out of an entire towering mountain peak, radiating eternal immovable stone majesty",
    },
    "Dark": {
        3: "forbidding Gothic black-stone crypt-keep with towering narrow lancet-towers, iron-spiked battlements, and cold moonlit fog",
        5: "colossal tiered obsidian cathedral-fortress spanning a shadowy abyss with flying buttress-bridges, dark soaring spires, and hushed chiaroscuro dread",
        7: "supreme legendary eclipse sovereign world-citadel of monumental ink-black Gothic masonry and pale-silver moonlit towers dominating a sunless horizon",
    },
    "Light": {
        3: "noble sunlit white-limestone sanctuary-keep with gilded-bronze dome-towers, gleaming arched ramparts, and crisp golden morning shadows",
        5: "colossal tiered alabaster-and-gold mountain citadel rising above misty valleys with sweeping cathedral-walls and soaring radiant spires",
        7: "supreme legendary solar sovereign world-citadel of breathtaking white-marble and antique-gold architecture bathed in heroic cathedral dawn-shafts",
    },
    "Air": {
        3: "lofty cliffside alpine watch-keep built atop a narrow wind-carved stone spire overlooking vast drifting highland cloud-banks",
        5: "colossal tiered sky-ridge fortress-citadel linked by soaring stone suspension-arches and slender silver-slate towers high above the clouds",
        7: "supreme legendary cloud-crown sovereign world-citadel perched impossibly across towering sunlit mountain needles amid sweeping celestial skies",
    },
    "Sand": {
        3: "rugged sun-baked terracotta and ochre-sandstone desert keep with battered stepped walls and heavy antique-bronze gates (zero Egyptian motifs)",
        5: "colossal tiered canyon-mesa desert fortress-citadel of weathered red sandstone, towering bronze-rimmed bastions, and cascading dry sand-curtains",
        7: "supreme legendary desert sovereign world-citadel hewn into a titanic burnt-sienna massif with monumental amber-glass inlays and unbreakable grand towers",
    },
}

ELEMENT_PALETTES: dict[str, list[str]] = {
    "Fire": [
        "burnished antique brass, pale ash-ivory stone, and deep crimson-amber accents",
        "cool weathered slate-grey basalt, glowing dry white-gold forge heat, and smoky ochre",
        "oxidized verdigris bronze, terracotta-red stone, and warm twilight amber",
        "charred obsidian masonry, tarnished antique copper, and restrained crimson-orange ember light",
    ],
    "Water": [
        "weathered oxidized verdigris-bronze, pale coral-ivory, and deep stormy teal",
        "wet silver-pewter slate, sunlit seafoam white, and rich emerald-jade depths",
        "Prussian-blue coastal stone, muted amber lantern reflections, and misty grey daylight",
        "pale glacial-aquamarine mist, dark drenched timber-umber, and crisp overcast contrast",
    ],
    "Nature": [
        "autumnal russet-copper foliage, weathered silver-grey stone, and golden-hour forest light",
        "deep forest-emerald moss, dark walnut ironwood, and pale ivory lichen",
        "warm sandstone-ochre ruins, crimson-burgundy briarwood, and soft amber canopy shafts",
        "muted sage mist, weathered peat-brown roots, and crisp overcast woodland contrast",
    ],
    "Electric": [
        "oxidized turquoise-copper, dark storm-indigo slate, and sharp white-gold backlighting",
        "brushed pewter-steel, pale sunlit storm-cloud white, and antique brass accents",
        "weathered charcoal-blue stone, bleached bone-white fulgurite glass, and cool cyan tension",
        "burnished amber-copper spires, wet gunmetal basalt, and dramatic silver storm-flash light",
    ],
    "Ice": [
        "warm rose-gold alpenglow twilight reflecting across translucent sea-green glacial ice",
        "stark ivory-white snow, deep Prussian-indigo black-ice, and dark wet slate",
        "weathered copper-bronze patina, frosted pale-grey granite, and crisp overcast glare",
        "aquamarine frozen crystal, tarnished antique silver, and sparkling pale winter sun",
    ],
    "Earth": [
        "sun-bleached pale limestone, warm sandstone-ochre, and oxidized verdigris-copper veins",
        "terracotta-red canyon stone, dark iron-umber shadows, and golden highland sunlight",
        "cool blue-grey slate slabs, pale quartz crystal seams, and crisp mountain daylight",
        "mottled ivory-and-charcoal granite, raw ochre-gold ore veins, and warm dusty rim-light",
    ],
    "Dark": [
        "matte obsidian-black stone, stark pale lunar-ivory contrast, and cold silver moonlight",
        "tarnished antique pewter, deep oxblood-crimson accents, and velvety Rembrandt shadows",
        "weathered ash-grey Gothic masonry, hushed slate-indigo mist, and dim eclipse lighting",
        "smoked bronze-umber ironwork, coal-black crevices, and faint ghostly sea-green gleam",
    ],
    "Light": [
        "warm cathedral-gold leaf, polished white alabaster, and deep burnt-umber shadow depth",
        "gleaming silver-ivory marble, cool pale dawn-blue sky reflections, and crisp radiance",
        "tarnished antique brass, sun-bleached limestone ivory, and warm golden-ochre sunlight",
        "pearl-white carved stone, subtle copper-rose dawn highlights, and heroic high-key contrast",
    ],
    "Air": [
        "bright sunlit cloud-white, pale sky-cerulean slate, and brushed antique silver",
        "warm golden-dawn ochre clouds backlighting crisp charcoal-silver highland silhouettes",
        "pale verdigris-sage stone, pearlescent dove-grey mist, and cool alpine clarity",
        "weathered sandstone-ivory crags, cool indigo-grey abyssal shadows, and crisp wind-light",
    ],
    "Sand": [
        "terracotta-red sandstone, burnished antique bronze, and fused amber desert-glass",
        "pale sun-bleached chalk-ivory stone, honey-gold sand, and crisp bright desert daylight",
        "deep burnt-sienna dunes, cool weathered slate-grey rock shadows, and low-sun twilight",
        "warm saffron-ochre cliffs, tarnished silver-brass trim, and arid sunlit dust haze",
    ],
}


def main() -> None:
    cards = json.load(open(CARDS_JSON, encoding="utf-8"))["cards"]
    ar_map = {int(c["id"]): c for c in json.load(open(CARDS_AR_JSON, encoding="utf-8"))["cards"]}
    barriers = sorted(
        [c for c in cards if c.get("card_type") == "monster" and c.get("is_barrier")],
        key=lambda x: int(x["id"]),
    )
    assert len(barriers) == 150, f"Expected 150 barriers, got {len(barriers)}"

    # Track per-element index for the 12 Element-Path barriers
    elem_idx: dict[str, int] = collections.defaultdict(int)
    records: list[dict[str, Any]] = []

    for c in barriers:
        cid = int(c["id"])
        elem = str(c["element"])
        tier_num = int(c["tier_num"])
        dfn = int(c.get("def") or 0)
        wp = str(c.get("win_path") or "Element")
        ps = str(c.get("playstyle") or "")
        cname = str(c.get("name") or f"Barrier #{cid}")
        ar_name = ar_map.get(cid, {}).get("name", "")

        palettes = ELEMENT_PALETTES[elem]
        tier_phrase = TIER_SCALE_PHRASE[tier_num]

        if wp == "Playstyle":
            pillar = f"Colossal Castle (T{tier_num} A/B)"
            concept = ELEMENT_CASTLES_T3_T5_T7[elem][tier_num]
            pal = palettes[(cid + tier_num) % len(palettes)]
            lead = (
                f"A monumental, completely inanimate {elem.lower()}-element dark-fantasy castle fortress: {concept}. "
                f"Scaled as a {tier_phrase}."
            )
        else:
            idx = elem_idx[elem]
            elem_idx[elem] += 1
            pillar, concept = ELEMENT_12_BARRIERS[elem][idx % 12]
            pal = palettes[idx % len(palettes)]
            lead = (
                f"A monumental, completely inanimate {elem.lower()}-element dark-fantasy defensive barrier: {concept}. "
                f"Scaled as a {tier_phrase}."
            )

        positive_body = (
            f"{lead} "
            f"Color & material palette: {pal}. "
            "Subtle battle-tested weathering and siege resilience proving it stands completely unbroken."
        )
        final_prompt = re.sub(r"\s{2,}", " ", f"{STYLE_OPEN} {positive_body} {CREATIVE_FREEDOM} {BARRIER_EXCLUSIONS}").strip()

        # QA checks: zero raw stats/tiers/ids inside positive body
        pos_low = positive_body.lower()
        assert not re.search(r"\bdef\b|\batk\b|\btier\s*[1-7]\b|\bt[1-7]\b|#\d+", pos_low), f"Stat leak in #{cid}"

        records.append({
            "card_id": cid,
            "filename": f"{cid}.jpg",
            "card_name": cname,
            "card_name_ar": ar_name,
            "card_type": "Monster",
            "monster_category": "Barrier",
            "element": elem,
            "tier_num": tier_num,
            "def": dfn,
            "win_path": wp,
            "playstyle": ps,
            "pillar": pillar,
            "status_note": f"Barrier ({wp}) | {elem} | T{tier_num} | DEF {dfn} | {pillar}",
            "visual_identity_summary": f"{elem} {pillar} — #{cid}",
            "internal_design_spec": f"WinPath={wp} | Playstyle={ps} | T{tier_num} | DEF={dfn}\nConcept: {concept}\nPalette: {pal}",
            "word_count": len(final_prompt.split()),
            "final_image_prompt": final_prompt,
        })

    # Write Desktop Excel workbook (100% compatible with Card_Art_Assistant)
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Barriers_150_V4"
    headers = [
        "ID", "Filename", "Card Name", "Type", "Monster Category", "Status",
        "Element", "Tier", "Win Path", "Pillar", "Visual Identity Summary",
        "Internal Design Spec", "Word Count", "Final Art Prompt",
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
            r["status_note"], r["element"], f"T{r['tier_num']}", r["win_path"], r["pillar"],
            r["visual_identity_summary"], r["internal_design_spec"], r["word_count"], r["final_image_prompt"],
        ])

    ws.freeze_panes = "A2"
    widths = {
        "A": 8, "B": 12, "C": 24, "D": 10, "E": 14, "F": 40, "G": 11,
        "H": 8, "I": 11, "J": 22, "K": 34, "L": 46, "M": 11, "N": 95,
    }
    for col, w in widths.items():
        ws.column_dimensions[col].width = w
    for row_i in range(2, ws.max_row + 1):
        for col_i in range(1, len(headers) + 1):
            ws.cell(row=row_i, column=col_i).alignment = Alignment(vertical="top", wrap_text=True)

    wb.save(DESKTOP_BARRIERS_XLSX)

    with open(MANIFEST_JSON, "w", encoding="utf-8") as f:
        json.dump(
            {
                "prompt_version": PROMPT_VERSION,
                "total_barriers": len(records),
                "by_win_path": dict(collections.Counter(r["win_path"] for r in records)),
                "by_pillar": dict(collections.Counter(r["pillar"] for r in records)),
                "desktop_xlsx": DESKTOP_BARRIERS_XLSX,
                "records": records,
            },
            f,
            ensure_ascii=False,
            indent=2,
        )

    wcs = [r["word_count"] for r in records]
    print(f"BARRIERS_GENERATED: {len(records)}/150 (120 Element + 30 Playstyle Castles)")
    print(f"BY_PILLAR: {dict(collections.Counter(r['pillar'] for r in records))}")
    print(f"WORD_COUNT: min={min(wcs)}, avg={sum(wcs)/len(wcs):.1f}, max={max(wcs)}")
    print(f"SAVED_XLSX: {DESKTOP_BARRIERS_XLSX}")
    print(f"SAVED_MANIFEST: {MANIFEST_JSON}")


if __name__ == "__main__":
    main()
