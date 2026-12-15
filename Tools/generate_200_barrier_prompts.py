#!/usr/bin/env python3
"""
Generates d:\\deck game\\Barrier_Redesign_200_Prompts.xlsx for ALL 200 Barrier cards
(10 Elements x 20 Barriers, locked quota T1:4, T2:4, T3:4, T4:3, T5:3, T6:1, T7:1).

Upgraded to 60 100%-GROUNDED, BELIEVABLE military, architectural, and natural dark-fantasy
defensive fortifications (ZERO gimmicky or implausible objects like giant sundials, flying
swords, or floating helmets). Every single barrier makes complete tactical and architectural
sense, while keeping tasteful, varied inanimate carved stone guardian/soldier statues in T4-T7.
"""
import json
import os
from collections import Counter, defaultdict
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment

ROOT = r"d:\deck game"
SRC_JSON = os.path.join(ROOT, "UnityGame", "Assets", "Resources", "cards_10000.json")
OUT_XLSX = os.path.join(ROOT, "Barrier_Redesign_200_Prompts.xlsx")

CAMERA_ANGLES = [
    "dramatic low-angle upward shot from ground level emphasizing towering defensive presence",
    "monumental symmetrical front-on eye-level composition framing the barrier dead-center",
    "sweeping diagonal three-quarter perspective stretching across a rugged choke point",
    "dramatic view from inside a shadowed canyon approach looking straight up at the barrier",
    "overhanging cliff-edge three-quarter perspective revealing sheer drop and fortifications",
    "tight heroic low-relief medium-wide angle highlighting weathered stone, metal, and elemental textures",
    "atmospheric silhouetted side-three-quarter angle with strong dramatic rim-lighting from behind",
    "elevated angled tactical overlook capturing the full curved defensive arc across the pass",
]

# 5 DISTINCT rich oil-painting Color & Material Palettes per Element (50 palettes total!)
# Eliminates single-color monotony (e.g. Fire is NOT all red+black!) while keeping 100% Element purity.
ELEMENT_PALETTES = {
    "Fire": [
        ("Sun-Forged Brass & Golden Fire", "burnished golden-brass armor plates, warm sun-baked ochre stone, and bright white-gold solar fire", "radiant golden-amber daylight and intense white-gold flame highlights (100% dry fiery atmosphere, ZERO water or ice)"),
        ("Antique Copper & Sulfur-Amber", "hammered antique copper, dark bronze ironwork, glowing yellow-amber sulfur crystals, and scorched sandstone", "warm sulfur-yellow and burnt-amber glow under smoky ochre twilight skies (100% dry fiery atmosphere, ZERO water or ice)"),
        ("Pale Ash-Stone & White-Hot Coal", "sun-bleached pale volcanic pumice, chalk-white ash-stone, and glowing bright-orange coal seams", "high-contrast bright ash-daylight with vivid tangerine-gold ember glow (100% dry fiery atmosphere, ZERO water or ice)"),
        ("Kiln Terracotta & Hearth-Orange", "warm kiln-baked terracotta brick, russet red-ochre canyon stone, and bright bronze flame-braziers", "rich warm sunset-orange and glowing hearth-amber lighting (100% dry fiery atmosphere, ZERO water or ice)"),
        ("Obsidian & Deep Crimson Magma", "charred black volcanic basalt, forged blackened-iron bands, and glowing deep-crimson magma veins", "dramatic volcanic crimson under-lighting against smoky dark-amber skies (100% dry fiery atmosphere, ZERO water or ice)"),
    ],
    "Water": [
        ("Sunlit Emerald-Turquoise Reef", "sun-dappled turquoise coral-stone, pale sea-limestone, and sparkling aquamarine surf", "bright sunlit coastal turquoise illumination with crisp white sea-foam (ZERO fire or orange flames)"),
        ("Pearl-Marble & Pale Aquamarine", "weathered ivory sea-marble, polished pearl inlays, and translucent pale-aqua tidal curtains", "luminous silver-blue morning mist and shimmering aquamarine highlights (ZERO fire or orange flames)"),
        ("Stormy Slate & Verdigris Copper", "dark wave-battered slate stone, heavily oxidized verdigris-green copper bands, and churning silver spray", "dramatic overcast storm-grey daylight with rich sea-green reflections (ZERO fire or orange flames)"),
        ("Midnight Indigo & Moonlit Silver", "deep indigo sea-basalt, barnacle-crusted ironwork, and rushing silver-lit nocturnal waves", "cool moonlit silver-blue chiaroscuro and deep abyssal shadows (ZERO fire or orange flames)"),
        ("Bioluminescent Cyan & Deep Teal", "ancient drowned temple-stone veined with glowing cyan sea-moss and polished dark-teal coral", "ethereal bioluminescent cyan-teal glow rising from dark ocean depths (ZERO fire or orange flames)"),
    ],
    "Earth": [
        ("Sunlit Golden-Ochre Sandstone", "warm carved golden-ochre limestone, honey-colored sandstone blocks, and brushed bronze bands", "bright warm late-afternoon golden sunlight and crisp earthy shadows"),
        ("Mossy Emerald & Dark Slate", "deep forest-moss draped grey-green slate, ancient root-bound boulders, and weathered iron clamps", "rich dappled woodland-green and cool grey stone illumination"),
        ("Russet Terracotta & Raw Copper", "layered red-brown claystone, hammered raw copper rivets, and rust-toned iron-ore bedrock", "warm dramatic canyon dusk light with deep terracotta and bronze tones"),
        ("Subterranean Amber-Quartz & Iron", "dark subterranean granite split by glowing golden amber-quartz crystal seams and heavy dark iron", "dramatic warm amber crystal illumination inside cool stone shadows"),
        ("Pale Alpine Limestone & Gold Lichen", "bright wind-carved pale-grey alpine limestone flecked with golden-yellow highland lichen and pale granite", "crisp bright highland daylight with clean silver-grey and warm gold highlights"),
    ],
    "Air": [
        ("Dawn-Rose Clouds & Ivory Stone", "pale carved ivory-limestone, brushed silver filigree, and drifting rose-gold dawn cloud-ribbons", "luminous rose-amber sunrise light breaking across high alpine peaks"),
        ("Cerulean Sky-Blue & Polished Silver", "gleaming pale-blue sky-slate, polished moon-silver wind-braces, and crisp white mountain mist", "bright clear cerulean high-altitude daylight with brilliant silver rim-light"),
        ("Storm-Slate & Burnished Copper", "weathered dark storm-slate, riveted burnished-copper wind-vanes, and swirling grey gale-clouds", "dramatic silver-grey thunderhead lighting with warm copper glint"),
        ("Sunlit Chalk-Cliff & Horizon Gold", "tall wind-scoured white chalk-stone, pale sandstone arches, and golden-lit cloud currents", "warm golden-hour alpine sunlight sweeping across misty sky valleys"),
        ("Misty Alpine Teal & Brushed Pewter", "cool blue-grey highland granite, matte brushed pewter ironwork, and curling pale-teal cloud mist", "crisp atmospheric mountain twilight with soft silver-teal glow"),
    ],
    "Electric": [
        ("Storm-Bronze & Golden-Amber Arcs", "dark hammered storm-bronze, faceted amber-gold conductor crystals, and crackling golden-white static arcs", "dramatic twilight storm skies lit by brilliant golden-white lightning flashes"),
        ("Pale Quartz-Silver & Electric Sapphire", "gleaming pale-white storm-quartz monoliths, brushed steel bands, and vivid sapphire-blue lightning", "crisp high-contrast silver daylight slashed by bright sapphire electric arcs"),
        ("Verdigris Copper & Turquoise Bolts", "oxidized green-patina copper plates, dark ironstone pillars, and blazing turquoise-white electric discharges", "moody coastal tempest lighting with vivid turquoise-cyan spark reflections"),
        ("Dark Lodestone & Violet-Lilac Static", "jagged blackened magnetic lodestone, gunmetal steel bracing, and glowing violet-lilac static webs", "brooding midnight indigo storm-clouds lit by sharp violet-white flashes"),
        ("Midnight Steel & White-Cyan Tempest", "storm-forged gunmetal steel, dark blue-grey slate, and blinding white-cyan lightning spears", "intense high-contrast nocturnal storm illumination with crisp electric-blue highlights"),
    ],
    "Ice": [
        ("Sunlit Alpine Snow & Sky-Blue Glacier", "bright sun-drenched white snow-stone, crystal-clear sky-blue glacial ice, and pale silver fittings", "crisp bright winter midday sunlight reflecting brilliantly off pure white-and-sky-blue ice (ZERO fire)"),
        ("Rose-Gold Alpenglow on Frosted Stone", "frosted pale-granite blocks, translucent ice-sheets catching warm pale rose-pink sunset alpenglow, and tarnished silver", "stunning high-mountain winter sunset painting snowfields in pale rose, lavender, and icy blue (ZERO fire)"),
        ("Pale-Jade Glacier & Frosted Teal", "ancient compressed sea-jade glacier ice, frost-rimmed pale teal crystal, and weathered white-bronze", "luminous translucent pale-jade and frosty turquoise light filtering through solid ice (ZERO fire)"),
        ("Arctic Sapphire & Moonlit Silver", "deep royal-sapphire glacial blocks, dark frost-bitten slate, and gleaming icicle-draped silver iron", "cold silver full-moon illumination casting crisp indigo and sapphire shadows (ZERO fire)"),
        ("Midnight Indigo & Aurora Emerald", "sculpted dark frost-basalt, jagged translucent blue-white ice walls, and pale frosted steel", "dramatic polar night lit by shimmering emerald-and-violet aurora ribbons overhead (ZERO fire)"),
    ],
    "Nature": [
        ("Golden Autumn-Oak & Russet Moss", "colossal warm russet-gold autumn ironwood, copper-red fallen foliage, and amber-mossy stone", "rich golden autumn afternoon sunbeams filtering through warm amber woodland mist"),
        ("Sunlit Lush Emerald & Ivory Blossoms", "vibrant living emerald-green vines, sunlit pale-oak timber, and blooming ivory-white forest briars", "bright cheerful dappled morning sunlight pouring through lush green canopy"),
        ("Misty Jade-Teal Swamp Cypress", "gnarled pale-grey swamp cypress roots, deep jade-teal river moss, and weathered dark woodland stone", "atmospheric misty teal-green twilight light over ancient quiet forest waters"),
        ("Pale Silver-Birch & Spring-Green", "intertwined pale white-silver birch trunks, bright lime-green spring moss, and pale mossy limestone", "fresh bright spring-daylight illumination with clean silver-white and vibrant green contrast"),
        ("Twilight Bioluminescent Teal-Gold", "ancient dark heartwood bark veined with glowing golden-teal forest spores and emerald root-knots", "mysterious twilight forest glow with warm golden-emerald bioluminescence"),
    ],
    "Light": [
        ("Ivory-Marble & Radiant Dawn-Gold", "pristine carved ivory-white marble, burnished sunlit-gold filigree, and radiant dawn-lit alabaster", "glorious golden dawn sunlight pouring through bright warm clouds"),
        ("Rose-Amber Sunrise Alabaster", "translucent warm rose-ivory alabaster panels, hammered rose-gold trims, and sunlit pale limestone", "soft luminous rose-amber sunrise glow illuminating elevated temple stones"),
        ("Sunlit Limestone & Aged Bronze", "warm carved pale-limestone, weathered antique-bronze relief trims, and bright golden-ivory crystal inlays", "crisp bright midday sunlight with warm bronze and pale-ivory highlights"),
        ("Warm Honey-Sandstone & White-Gold", "warm honey-colored carved temple sandstone, luminous white-gold relief work, and bright quartz panes", "rich warm golden-hour sunlight with serene luminous ivory highlights"),
        ("Pearl-White Quartz & Opaline Light", "faceted pearl-white quartz monoliths, pale platinum filigree, and soft opalescent crystal surfaces", "ethereal bright pearlescent daylight with gentle iridescent pastel-gold sheen"),
    ],
    "Dark": [
        ("Moonlit Silver-Slate & Pale Bone-Stone", "weathered pale ash-grey slate, carved ivory bone-stone masonry, and tarnished moon-silver ironwork", "crisp cold silver full-moon illumination against deep charcoal-blue night skies"),
        ("Spectral-Teal Mist & Tarnished Iron", "rusted dark gothic ironwork, mossy blackened-granite blocks, and swirling ghostly teal catacomb mist", "eerie cold spectral-teal under-lighting piercing dark shadowed stone vaults"),
        ("Ashen Charcoal & Dried-Crimson Rust", "weathered dark charcoal masonry, aged crimson-rust iron plates, and scorched dark-iron chains", "moody overcast twilight with subtle deep-crimson dusk rim-lighting and ash-grey shadows"),
        ("Antique-Bronze & Shadowed Indigo", "tarnished dark antique-bronze relief plates, deep indigo night-stone, and midnight-blue shadow-mist", "brooding deep indigo twilight illumination with dull weathered bronze highlights"),
        ("Gothic Obsidian & Amethyst-Violet", "jagged blackened obsidian monoliths, spiked dark-iron filigree, and faint glowing amethyst runes", "dramatic dark chiaroscuro lit by deep violet-amethyst nocturnal mist"),
    ],
    "Desert": [
        ("Sun-Bleached Ivory Limestone & Pale Gold", "bright sun-bleached pale ivory desert limestone, wind-carved chalk-sandstone, and brushed pale gold", "blazing high-noon desert sunlight with crisp bright ivory and pale-gold shadows (ZERO Pharaonic motifs)"),
        ("Burnt-Terracotta & Red-Ochre Canyon", "rich deep red-ochre canyon rock, carved terracotta sandstone blocks, and dark weathered iron straps", "dramatic burnt-orange desert sunset casting deep crimson-ochre shadows (ZERO Pharaonic motifs)"),
        ("Hammered Bronze & Warm Amber Dunes", "golden-amber sandstone masonry, heavy hammered antique-bronze plates, and cascading wind-blown sand", "warm golden-hour sunlight illuminating rich amber and bronze textures (ZERO Pharaonic motifs)"),
        ("Twilight Indigo Sky & Lantern-Gold Stone", "weathered dusk-ochre desert stone lit by warm amber fire-braziers beneath a deep twilight-indigo sky", "stunning high-contrast deep blue desert dusk with warm glowing golden-amber highlights (ZERO Pharaonic motifs)"),
        ("Salt-Flat Silver-Ochre & Turquoise-Copper", "pale sun-cracked desert salt-stone, weathered ochre rock, and oxidized turquoise-patina oasis bronze", "bright arid morning light combining pale silver-sandstone with rich turquoise-copper accents (ZERO Pharaonic motifs)"),
    ],
}

ELEMENT_BIOMES = {
    "Fire": [
        "a cracked obsidian lava-field under bright amber-gold skies",
        "the rim of a sun-baked sulfur caldera with glowing yellow-orange vents",
        "a scorched cinder-rock mountain pass wreathed in dry golden ash-haze",
        "a jagged red-sandstone volcanic ravine spanned by hardened magma ridges",
        "an ancient blackened-stone forge-gorge lit by deep subterranean lava pools",
        "a dry wind-blasted white-ash plain dotted with glowing ember vents",
        "a towering terracotta-slate volcano flank streaked with cooling lava flows",
        "a sunless subterranean magma cavern with glowing basalt stalactites",
    ],
    "Water": [
        "a stormy nocturnal sea-cliff pounded by towering white-crested waves",
        "a sunlit turquoise coastal reef bathed in shimmering emerald-aqua shafts",
        "a misty tidal gorge where twin ocean currents collide in white spray",
        "a drowned ivory-marble harbor partially submerged beneath swirling blue tides",
        "a jagged sea-stack archipelago under heavy silver-blue monsoon clouds",
        "a deep coastal rocky inlet lit by ghostly cyan sea-mist",
        "a cascading coastal waterfall plunging down dark mossy sea-cliffs",
        "an ancient flooded sea-cave echoing with surging indigo swells",
    ],
    "Earth": [
        "a towering terraced granite canyon bathed in warm late-afternoon light",
        "an ancient primeval quarry lined with colossal split megaliths",
        "a rugged boulder-strewn highland pass framed by jagged slate crags",
        "a deep subterranean crystal-and-granite cavern lit by glowing amber ore",
        "a weathered sandstone-and-moss plateau overlooking misty valleys",
        "a colossal natural stone sinkhole ringed by layered tectonic cliffs",
        "an overgrown ancient mountain road carved into living bedrock",
        "a windswept alpine granite ridge dusted with golden lichen and raw ore",
    ],
    "Air": [
        "a dizzying sky-high alpine peak rising above a sea of sunlit clouds",
        "a narrow razor-back mountain ridge swept by visible ribbons of gale-force wind",
        "a steep wind-scoured pale monolith pass high above misty chasms",
        "a howling high-altitude canyon where clouds funnel through stone spires",
        "a windswept cliffside plateau under dramatic rose-gold dawn clouds",
        "an ancient mountain watch-ridge ringed by swirling cerulean cloud currents",
        "a steep misty highland precipice overlooking distant cloud-veiled peaks",
        "a towering wind-carved chalk-and-slate pinnacle battered by mountain gusts",
    ],
    "Electric": [
        "a jagged magnetized iron-peak mountain ridge under roaring thunderclouds",
        "a blackened basalt storm-plateau bristling with natural lightning-struck spires",
        "a dark coastal cliffside lashed by dry electrical tempest arcs",
        "a cavernous crystalline lodestone gorge humming with static blue sparks",
        "a shattered highland mesa illuminated by branching golden-white lightning",
        "an ancient storm-swept ridge of metallic slate and glowing blue fulgurites",
        "a towering crag beneath a swirling dark-indigo thunderhead vortex",
        "a desolate iron-rock valley crisscrossed by dancing turquoise static arcs",
    ],
    "Ice": [
        "a bright sunlit blue-white glacial crevasse beneath clear arctic skies",
        "a frozen mountain tundra painted in pale rose-gold winter sunset alpenglow",
        "an immense translucent pale-jade ice-cavern gleaming with crystal stalactites",
        "a jagged arctic fjord rimmed with frozen waterfalls and dark frost-stone",
        "a desolate snow-buried highland pass under a cold silver winter moon",
        "a towering frozen waterfall cliff locked in solid sapphire-white ice",
        "a windswept polar ice-shelf fractured into towering crystalline ridges",
        "a silent frost-choked alpine valley shimmering with pale emerald-violet aurora",
    ],
    "Nature": [
        "a towering golden-autumn redwood grove carpeted in russet ferns",
        "a misty ancient swamp-forest crisscrossed by colossal knotted cypress roots",
        "a sunlit woodland ravine overgrown with giant ivory-flowering briars and moss",
        "a twilight root-bound forest hollow glowing with golden-teal spores",
        "an overgrown ruined forest glade reclaimed by towering silver-birch trunks",
        "a terraced jungle cliff cascading with thick hanging vines and emerald mist",
        "a sacred mossy highland grove ringed by ancient weathered oak roots",
        "a dense thorny bramble-canyon lit by shafts of golden-green morning light",
    ],
    "Light": [
        "a sunlit high-marble sanctuary terrace rising above golden dawn clouds",
        "a gleaming white-stone canyon bathed in dazzling shafts of morning sunlight",
        "a serene gilded highland plateau overlooking a radiant rose-amber valley",
        "an ancient alabaster temple approach framed by soaring sunlit colonnades",
        "a radiant cloud-piercing citadel ridge glowing with warm ivory-gold light",
        "a pristine quartz-and-marble gorge shimmering with refracted golden rays",
        "a sacred sunlit hilltop overlooking misty golden-hour plains",
        "a monumental white-limestone pass illuminated by a brilliant halo of dawn light",
    ],
    "Dark": [
        "a dead mist-shrouded obsidian moor under a pale silver full moon",
        "a bleak gothic canyon of jagged slate choked with creeping graveyard fog",
        "a shadowy subterranean catacomb chasm lit by cold spectral-teal soul-mist",
        "a cursed blackened-stone highland pass beneath bruised nocturnal storm clouds",
        "an ancient ruined necropolis valley draped in drifting ash-grey mist",
        "a sheer dark-basalt ravine where cold pale fog pools along the floor",
        "a desolate moonlit crag overlooking a sea of swirling pitch-black shadow",
        "a silent sunken crypt-gorge ringed by twisted dead ironwood silhouettes",
    ],
    "Desert": [
        "a sweeping sun-bleached ivory sand-dune pass under a blazing noon sun",
        "a towering red-ochre desert slot-canyon streaked with blowing sand-ribbons",
        "a sun-bleached arid rocky mesa overlooking endless shimmering heat-haze dunes",
        "a dry wind-carved sandstone badlands gorge at deep indigo-and-gold dusk",
        "an ancient buried desert canyon half-swallowed by cascading golden sand-drifts",
        "a jagged sun-cracked desert escarpment lit by fierce golden-hour sunlight",
        "a rocky oasis ravine framed by weathered ochre cliffs and pale salt-stone",
        "a vast windswept desert plateau beneath a fiery amber-and-crimson horizon",
    ],
}

# 60 100%-GROUNDED, BELIEVABLE BARRIER ARCHETYPES (12 T1 + 24 T2/T3 + 16 T4/T5 + 8 T6/T7 = 60!)
# Optional 4th tuple item = preferred elements (None = universal)
ARCHETYPES_T1 = [
    ("spiked_palisade", "Spiked Palisade", "a rugged low field palisade of angled sharpened stakes, lashed timber-and-stone crossbeams, and iron spikes planted across the trail", None),
    ("natural_pile", "Natural Boulder/Reef Pile", "a jagged raw barricade of piled elemental boulders, fractured slabs, and sharp natural rock formations blocking the narrow pass", None),
    ("thorny_hedge", "Thorny Briar / Root Hedge", "a dense impenetrable tangle of petrified thorns, gnarled twisted roots, and jagged elemental brambles choking the path", None),
    ("fortified_trench", "Fortified Trench & Slab", "a dug-in defensive trench backed by angled heavy stone slabs and braced timber-iron earthworks", None),
    ("planted_shields", "Planted War-Shield Wall", "a tightly interlocked row of scarred oversized metal-and-stone war-shields driven upright into the ground as a field bulwark", None),
    ("chain_barricade", "Taut Chain Barricade", "heavy forged iron anchor-posts linked by multiple taut spiked chains and hanging iron-barbed cross-bars sealing the pass", None),
    ("crystal_cluster", "Jagged Crystal Cluster", "a bristling cluster of raw razor-sharp elemental crystal spires erupting diagonally out of cracked ground to block passage", None),
    ("rune_cairn", "Low Rune-Cairn Boundary", "a weathered defensive row of stacked ancient boundary cairns etched with faintly glowing non-readable warding runes", None),
    ("wrecked_hull", "Wrecked Warship Hull Barricade", "a splintered ironbound warship hull wedged sideways between coastal rocks and reinforced with stakes as an improvised sea-wall", ("Water", "Ice", "Air")),
    ("braced_earthwork", "Braced Stone-and-Timber Rampart", "a low sloped defensive earthwork armored with fitted flat stones, heavy timber braces, and iron-tipped defense stakes", None),
    ("felled_log_wall", "Felled Ironwood Log Barricade", "a formidable barricade of massive petrified ironwood tree trunks stacked and staked across a narrow gorge", ("Nature", "Earth", "Fire", "Dark")),
    ("scree_caltrap_pass", "Jagged Scree & Iron-Caltrap Pass", "a treacherous narrow pass choked with sharp tumbled scree boulders and heavy forged iron anti-cavalry spikes", ("Desert", "Earth", "Fire", "Electric")),
]

ARCHETYPES_T2_T3 = [
    ("portcullis_gate", "Iron Portcullis Gate", "a heavy stone archway sealed shut by a lowered spiked iron portcullis grate anchored into thick defensive side-buttresses", None),
    ("viaduct_bridge", "Fortified Canyon Bridge", "a fortified multi-arch stone defense bridge with crenellated parapets spanning a treacherous elemental chasm", None),
    ("arcane_mirror", "Arcane Mirror Monolith", "a towering curved reflective crystal-and-polished-metal mirror monolith set in carved stone mounts, angled to deflect incoming magic", None),
    ("sluice_dam", "Elemental Sluice Dam", "a massive reinforced stepped sluice-dam wall holding back and channeling surging elemental energy behind heavy buttressed spillways", None),
    ("stone_circle", "Standing Stone Circle", "a defensive semicircle of towering weathered monolith dolmens linked by faint shimmering warding arcs", None),
    ("warding_brazier", "Warding Brazier Pillar", "a grand stone defensive bastion crowned by an ornate warding beacon pillar radiating a calm protective sanctuary aura", None),
    ("hanging_cages", "Hanging Iron-Cage Barrier", "a grim defensive stone-and-iron crossbeam wall hung with heavy spiked iron war-cages and weighted chains across the gap", ("Dark", "Fire", "Desert", "Electric")),
    ("razor_fin_wall", "Razor-Fin Stone Bulwark", "a fierce angled stone wall bristling with sweeping blade-like carved stone fins and serrated defensive ridges", None),
    ("basalt_columns", "Hexagonal Column Wall", "a towering natural-and-carved wall of tightly packed hexagonal columnar stone pillars rising like an unscalable cliff", None),
    ("timber_war_gate", "Ironbound War-Gate", "colossal double doors of ancient iron-strapped timber studded with heavy bronze bosses, wedged shut inside a rocky pass", None),
    ("barbican_gatehouse", "Fortified Barbican Gatehouse", "a deep double-walled medieval stone barbican choke-point with arrow slits, murder-holes, and heavy iron-bound inner gates", None),
    ("natural_archway", "Natural Elemental Archway", "a soaring natural rock archway fortified with carved keystones and pouring cascades of elemental energy down its sides", None),
    ("windbreak_buttress", "Sloped Windbreak Buttress Wall", "an aerodynamic curved stone defense wall reinforced with towering ribbed flying buttresses built to withstand violent gales", ("Air", "Electric", "Ice", "Water")),
    ("prismatic_facets", "Prismatic Facet Wall", "an angular geometric barrier of interlocking faceted crystal-and-stone plates refracting sharp beams of elemental light", None),
    ("ballista_bastion", "Fortified Ballista Bastion", "a sturdy stone defense platform mounted with heavy unmanned iron-and-timber siege ballistae aimed outward (ZERO living crew)", None),
    ("crypt_shrine", "Fortified Crypt Shrine", "an ancient weathered stone cenotaph and sealed funerary shrine wall etched with glowing memorial runes and protective alcoves", None),
    ("raised_drawbridge", "Raised Drawbridge & Moat Wall", "a heavy iron-reinforced timber drawbridge winched upright against a fortified stone gatehouse above a deep defensive moat", None),
    ("square_watchtower", "Square Stone Watchtower Bastion", "a stout square-walled stone watchtower flanked by crenellated curtain walls sealing a narrow highland trail", None),
    ("elevated_aqueduct", "Elevated Elemental Aqueduct Wall", "a towering tiered stone aqueduct wall channeling glowing elemental currents along its upper parapet to bar the valley below", ("Fire", "Water", "Earth", "Light")),
    ("harbor_boom_chain", "Harbor Boom-Chain Barrier", "two squat stone sea-towers stretching a colossal spiked iron harbor-boom chain across a stormy strait", ("Water", "Ice", "Air")),
    ("frozen_waterfall", "Solid Frozen-Waterfall Ice Wall", "an immense sheer curtain of solid glacial ice formed from a frozen canyon waterfall, reinforced with carved frost-stone piers", ("Ice", "Water")),
    ("stepped_terrace", "Stepped Basalt Terrace Wall", "a wide ascending barrier of three stepped volcanic-basalt defensive terraces with sharp overhanging stone lips", ("Fire", "Earth", "Desert", "Dark")),
    ("bronze_vault_doors", "Bronze-Clad Canyon Vault Doors", "colossal sealed hammered-bronze vault doors set directly into sheer living canyon cliffs with heavy locking bars", ("Desert", "Earth", "Fire", "Light")),
    ("hollow_redwood_gate", "Hollow Ancient Redwood Gate", "a colossal ancient living ironwood trunk spanning a forest ravine with a fortified root-bound gateway carved through its base", ("Nature", "Earth")),
]

ARCHETYPES_T4_T5 = [
    ("knight_sentinel_wall", "Carved Knight Sentinel Wall", "a monumental fortress wall featuring a massive 100%-inanimate carved stone statue of an armored knight kneeling with a planted greatsword built directly into the stone masonry", None),
    ("twin_statue_gate", "Twin Guardian Statue Gate", "a grand fortified gateway flanked by two colossal 100%-inanimate carved stone guardian statues holding crossed shields above the sealed portal", None),
    ("archive_tower", "Fortified Archive Tower", "a tall armored stone-and-bronze arcane archive bastion with narrow rune-lit slit windows and sealed stone vault-doors", None),
    ("domed_sanctuary", "Domed Sanctuary Keep", "a heavily fortified circular domed sanctuary keep with concentric ribbed stone buttresses and a glowing protective keystone", None),
    ("twin_seal_gate", "Twin-Seal Split Gate (A/B)", "a dramatic symmetrical split-design fortified gate divided into two contrasting engraved halves — each bearing a distinct glowing arcane lock-seal symbolizing dual hidden traps", None),
    ("runic_obelisk", "Runic Obelisk Spire", "a towering tapered elemental defense monolith encircled by heavy carved stone warding rings (pure fantasy, ZERO Egyptian/Pharaonic motifs)", None),
    ("cliffside_bastion", "Cliffside Hanging Bastion", "a dramatic fortified stone bastion cantilevered directly out of a sheer vertical cliff face with reinforced underside arches", None),
    ("triumphal_arch", "Triumphal War-Arch Bulwark", "a colossal carved triumphal war-arch sealed solid with heavy rune-inscribed defense plates and battle-scarred relief carvings", None),
    ("titan_shield_rampart", "Interlocking Titan-Shield Rampart", "a formidable curved rampart forged from gigantic interlocking sculpted metallic-stone tower shields bolted together into an unbroken wall", None),
    ("caged_core_pillar", "Caged Elemental Core Pillar", "a towering armored hexagonal cage of dark metal-and-stone ribs encasing a fiercely glowing elemental power core", None),
    ("astral_observatory", "Fortified Beacon Observatory", "a high stone fortress tower crowned with motionless carved stone-and-bronze celestial rings focusing a protective elemental beam", None),
    ("fortified_lighthouse", "Fortified Elemental Lighthouse", "a towering armored coastal or mountain stone lighthouse bastion casting a fierce protective warding beacon through storm clouds", ("Water", "Air", "Electric", "Light", "Ice")),
    ("stepped_ziggurat", "Stepped Monolith Ziggurat Bastion", "a monumental terraced stone fortress-ziggurat with massive sloped defensive walls and narrow fortified stairways (pure fantasy, ZERO Egyptian motifs)", ("Desert", "Earth", "Fire", "Dark")),
    ("crossed_wing_gate", "Crossed-Shield Guardian Statue Gate", "a majestic gateway framed by two towering 100%-inanimate carved stone guardian statues whose massive stone wings or tower-shields arch together to seal the pass", ("Light", "Air", "Dark", "Ice")),
    ("river_lock_gate", "Fortified River-Lock Citadel Gate", "a massive twin-towered fortress water-gate with heavy iron flood-sluices sealing a narrow gorge", ("Water", "Nature", "Earth")),
    ("mountain_tunnel_gate", "Carved Mountain-Tunnel Fortress Gate", "an impenetrable fortified stone-and-iron fortress portal hewn directly into the face of a colossal vertical mountain wall", None),
]

ARCHETYPES_T6_T7 = [
    ("sovereign_citadel", "Sovereign Citadel Wall", "an awe-inspiring legendary sovereign citadel wall stretching across jagged mountain ridges with layered battlements, grand gates, and overwhelming monumental scale", None),
    ("stone_king_throne", "Colossal Stone-King Throne Gate", "a breathtaking monolithic fortress gate sculpted as a colossal 100%-inanimate seated stone-king guardian statue whose giant carved throne and armor form the impassable stronghold", None),
    ("mythic_cathedral", "Mythic Cathedral Bastion", "a soaring gothic-fantasy cathedral fortress bastion with towering flying buttresses, vaulted lancet defenses, and radiant elemental majesty", None),
    ("cataclysmic_stronghold", "Cataclysmic Elemental Stronghold", "an epic mythic fortress built directly into the heart of a raging elemental cataclysm, harnessing raw geological and arcane power as an unbreakable wall", None),
    ("eternal_triple_rampart", "Triple-Tiered Eternal Rampart", "a colossal three-tiered ascending stone-and-metal rampart complex crowned with a single focused arcane warding crest of supreme legendary grandeur", None),
    ("twin_peak_dam", "Twin-Peak Fortress Dam", "a titanic fortified stone citadel-dam wedged seamlessly between two towering jagged mountain peaks, completely sealing the entire valley", None),
    ("concentric_ring_fort", "Concentric Ring Fortress", "a monumental multi-layered concentric stone stronghold with outer curtain walls, inner bastion towers, and an impregnable central keep", None),
    ("cliff_carved_citadel", "Monolithic Cliff-Carved Stronghold", "an unforgettable ancient stronghold carved entirely out of a colossal sheer mountain face with towering colonnades, sealed bronze gates, and immense stone reliefs", None),
]

TIER_CRAFT = {
    1: "Tier 1 Basic Field Barricade — grounded, humble, functional battlefield obstacle with simple materials and NO royal citadel grandeur",
    2: "Tier 2 Tactical Defense — solid engineered defensive structure with clear silhouette and purposeful elemental reinforcement",
    3: "Tier 3 Veteran Fortification — imposing battle-hardened barrier with intricate stonework, metal bracing, and vivid elemental energy",
    4: "Tier 4 Elite Bulwark — grand monumental architecture, dramatic sculptural detail, and commanding defensive presence",
    5: "Tier 5 Rare Masterwork Bastion — awe-inspiring high-fantasy stronghold feature with intricate ancient runic craftsmanship",
    6: "Tier 6 Ancient Sovereign Fortress — colossal mythic defensive wonder dominating the entire landscape with unforgettable scale",
    7: "Tier 7 Legendary Iconic Stronghold — supreme once-in-an-era architectural masterpiece of breathtaking cinematic grandeur",
}

ALL_ARCHS = ARCHETYPES_T1 + ARCHETYPES_T2_T3 + ARCHETYPES_T4_T5 + ARCHETYPES_T6_T7
ARCH_BY_KEY = {a[0]: a for a in ALL_ARCHS}


def _fits_elem(key: str, elem: str) -> bool:
    pref = ARCH_BY_KEY[key][3]
    return pref is None or elem in pref


def pick_archetype_for_barrier(barrier: dict, used_in_elem: set[str], global_usage: Counter, elem_idx: int, slot_idx: int):
    """Selects a 100% unique grounded archetype within the element, preferring element-exclusive & least-used globally."""
    elem = barrier["element"]
    tier = int(barrier["tier_num"])
    ops = json.loads(barrier.get("v2_ops_json") or "{}")
    p_kinds = {p.get("kind", "") for p in (ops.get("passives") or [])}
    a_kinds = {a.get("kind", "") for a in (ops.get("actives") or [])}
    is_ab = any("arm_stance" in k for k in a_kinds)

    if tier == 1:
        tier_pool = [a[0] for a in ARCHETYPES_T1 if _fits_elem(a[0], elem)]
    elif tier in (2, 3):
        tier_pool = [a[0] for a in ARCHETYPES_T2_T3 if _fits_elem(a[0], elem)]
    elif tier in (4, 5):
        tier_pool = [a[0] for a in ARCHETYPES_T4_T5 if _fits_elem(a[0], elem)]
    else:
        tier_pool = [a[0] for a in ARCHETYPES_T6_T7 if _fits_elem(a[0], elem)]

    preferred = []
    if is_ab:
        if tier >= 4:
            preferred += ["twin_seal_gate", "twin_statue_gate", "crossed_wing_gate", "caged_core_pillar"]
        elif tier >= 2:
            preferred += ["barbican_gatehouse", "raised_drawbridge", "bronze_vault_doors", "arcane_mirror", "stone_circle"]
        else:
            preferred += ["rune_cairn", "chain_barricade", "planted_shields", "crystal_cluster"]

    if "barrier_spell_mirror" in p_kinds or "spell_intercept" in p_kinds or "spell_immune" in p_kinds:
        preferred += ["arcane_mirror", "prismatic_facets", "runic_obelisk", "astral_observatory", "fortified_lighthouse"]
    if "barrier_survive_draw" in p_kinds:
        preferred += ["archive_tower", "astral_observatory", "domed_sanctuary", "square_watchtower"]
    if "cleanse_heal_aura" in p_kinds or "turn_heal_aura" in p_kinds:
        preferred += ["warding_brazier", "domed_sanctuary", "fortified_lighthouse", "natural_archway", "hollow_redwood_gate"]
    if "lb_revive" in p_kinds or "lb_heal_leader" in p_kinds or "lb_dmg_all" in p_kinds:
        preferred += ["crypt_shrine", "caged_core_pillar", "warding_brazier", "stepped_ziggurat"]
    if "barrier_retaliate_dot" in p_kinds or "barrier_retaliate_cc" in p_kinds:
        preferred += ["razor_fin_wall", "ballista_bastion", "hanging_cages", "thorny_hedge", "spiked_palisade", "scree_caltrap_pass"]
    if "dmg_reduce" in p_kinds or "damage_cap_armor" in p_kinds:
        preferred += ["titan_shield_rampart", "knight_sentinel_wall", "mountain_tunnel_gate", "basalt_columns", "stepped_terrace", "timber_war_gate"]

    # First try ability-matched keys in the right tier band (preferring least-used globally!)
    valid_pref = [k for k in preferred if k in tier_pool and k not in used_in_elem]
    if valid_pref:
        best_k = min(valid_pref, key=lambda k: (global_usage[k], preferred.index(k)))
        return ARCH_BY_KEY[best_k]

    # Otherwise pick from tier_pool prioritizing element-exclusive first, then least-used globally!
    avail = [k for k in tier_pool if k not in used_in_elem]
    if avail:
        avail.sort(key=lambda k: (global_usage[k], 0 if ARCH_BY_KEY[k][3] is not None else 1, (tier_pool.index(k) + elem_idx * 3 + slot_idx) % len(tier_pool)))
        return ARCH_BY_KEY[avail[0]]

    # Fallback across all element-compatible archetypes
    for a in ALL_ARCHS:
        if _fits_elem(a[0], elem) and a[0] not in used_in_elem:
            return a
    raise RuntimeError("Exhausted archetypes!")


def ability_visual_accent(barrier: dict) -> str:
    ops = json.loads(barrier.get("v2_ops_json") or "{}")
    p_kinds = [p.get("kind", "") for p in (ops.get("passives") or [])]
    a_kinds = [a.get("kind", "") for a in (ops.get("actives") or [])]
    if any("arm_stance" in k for k in a_kinds):
        return "featuring twin contrasting arcane ward-seals glowing faintly on opposite sides of the barrier"
    if "barrier_spell_mirror" in p_kinds or "spell_intercept" in p_kinds:
        return "with polished runes and reflective surfaces visibly deflecting shimmering spell-sparks"
    if "barrier_survive_draw" in p_kinds:
        return "inscribed with ancient glowing archive glyphs and recessed stone scroll-niches"
    if "cleanse_heal_aura" in p_kinds or "turn_heal_aura" in p_kinds:
        return "emanating a calm, restorative protective aura radiating softly outward from its keystone"
    if "lb_dmg_all" in p_kinds:
        return "laced with unstable glowing energy fissures ready to rupture violently if shattered"
    if "lb_revive" in p_kinds or "lb_heal_leader" in p_kinds:
        return "adorned with solemn glowing spirit-ward lanterns and ancient memorial carvings"
    if "barrier_retaliate_dot" in p_kinds or "barrier_retaliate_cc" in p_kinds:
        return "bristling with hazardous defensive barbs and punishing elemental retaliation defenses along its face"
    if "dmg_reduce" in p_kinds or "damage_cap_armor" in p_kinds:
        return "reinforced with thick battle-scarred interlocking armor plates that shrug off heavy siege impacts"
    return "built with massive, unyielding structural thickness and battle-worn defensive permanence"


def main():
    cards = json.load(open(SRC_JSON, "r", encoding="utf-8"))["cards"]
    barriers = sorted([c for c in cards if c.get("cardType") == 0 and c.get("is_barrier")], key=lambda x: (x["element"], int(x["tier_num"]), x["id"]))
    assert len(barriers) == 200, f"Expected 200 barriers, got {len(barriers)}"
    assert len(ALL_ARCHS) == 60, f"Expected 60 grounded archetypes, got {len(ALL_ARCHS)}"

    elems = sorted({b["element"] for b in barriers})
    rows = []
    global_usage = Counter()
    global_name_usage = Counter()
    elem_arch_sets = defaultdict(set)

    for e_idx, elem in enumerate(elems):
        eb = [b for b in barriers if b["element"] == elem]
        palettes = ELEMENT_PALETTES[elem]
        biomes = ELEMENT_BIOMES[elem]

        for s_idx, b in enumerate(eb):
            cid = b["id"]
            tier = int(b["tier_num"])
            akey, aname, astruct, _ = pick_archetype_for_barrier(b, elem_arch_sets[elem], global_usage, e_idx, s_idx)
            elem_arch_sets[elem].add(akey)
            global_usage[akey] += 1
            global_name_usage[aname] += 1

            pal_name, pal_materials, pal_lighting = palettes[s_idx % len(palettes)]
            cam = CAMERA_ANGLES[(e_idx * 3 + s_idx) % len(CAMERA_ANGLES)]
            biome = biomes[(s_idx + e_idx) % len(biomes)]
            accent = ability_visual_accent(b)
            tier_desc = TIER_CRAFT[tier]

            prompt = (
                f"A classic late-1990s PC dark-fantasy masterwork oil painting (STRICT Vertical 3:4 portrait, w < h) "
                f"of {astruct}, crafted from {pal_materials}, {accent}.\n"
                f"Camera & Composition: {cam}. Single monumental 100%-inanimate architectural/natural defensive structure "
                f"filling 75-80% of the vertical canvas inside {biome}.\n"
                f"Scale, Palette & Rendering: {tier_desc}. Rich varied oil-painting color palette ({pal_name}), "
                f"tactile brushwork, realistic weathered relief, and {pal_lighting}.\n"
                f"Exclusions: 100% INANIMATE structure ONLY (if a carved statue is specified, it MUST be unmistakably lifeless weathered stone/metal sculpture, "
                f"STRICTLY ZERO living creatures, soldiers, monsters, animals, or moving golems), NO glowing square sci-fi forcefield grids, "
                f"NO landscape 16:9 framing, NO children, NO cartoon, NO anime, NO glossy 3D CGI, NO modernity or steampunk tech (NO gears, pipes, rails, chimneys), "
                f"NO Pharaonic/Egyptian or real-world symbols, NO flags, NO national banners, NO text, letters, numbers, card frames, or watermarks."
            )

            rows.append({
                "id": cid,
                "filename": f"{cid}.jpg",
                "element": elem,
                "tier": f"T{tier}",
                "def": b["def"],
                "palette": pal_name,
                "archetype": aname,
                "ability": b["description"],
                "prompt": prompt,
            })

    rows.sort(key=lambda r: r["id"])

    assert len(rows) == 200
    assert len({r["id"] for r in rows}) == 200
    assert len({r["prompt"] for r in rows}) == 200
    for elem in elems:
        assert len(elem_arch_sets[elem]) == 20, f"{elem} did not get 20 unique archetypes!"

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "200 Grounded Barrier Prompts"
    headers = [
        "ID", "Filename", "Type", "Element", "Tier", "DEF",
        "Color Palette (5/Elem)", "Barrier Archetype (60-Pool)", "Card Ability", "Final Art Prompt",
    ]
    ws.append(headers)

    hdr_fill = PatternFill("solid", fgColor="1E293B")
    hdr_font = Font(bold=True, color="FDE68A", size=11)
    for col in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col)
        cell.fill = hdr_fill
        cell.font = hdr_font
        cell.alignment = Alignment(horizontal="center", vertical="center")

    elem_fills = {
        "Fire": PatternFill("solid", fgColor="FDE8E8"),
        "Water": PatternFill("solid", fgColor="E0F2FE"),
        "Earth": PatternFill("solid", fgColor="FEF3C7"),
        "Air": PatternFill("solid", fgColor="F1F5F9"),
        "Electric": PatternFill("solid", fgColor="EDE9FE"),
        "Ice": PatternFill("solid", fgColor="ECFEFF"),
        "Nature": PatternFill("solid", fgColor="DCFCE7"),
        "Light": PatternFill("solid", fgColor="FEFCE8"),
        "Dark": PatternFill("solid", fgColor="E2E8F0"),
        "Desert": PatternFill("solid", fgColor="FFEDD5"),
    }

    for r in rows:
        ws.append([
            r["id"],
            r["filename"],
            "Monster",
            r["element"],
            r["tier"],
            r["def"],
            r["palette"],
            r["archetype"],
            r["ability"],
            r["prompt"],
        ])
        row_idx = ws.max_row
        fill = elem_fills.get(r["element"])
        if fill:
            ws.cell(row=row_idx, column=4).fill = fill

    widths = [7, 13, 9, 11, 6, 7, 28, 30, 48, 112]
    for col_idx, w in enumerate(widths, 1):
        ws.column_dimensions[openpyxl.utils.get_column_letter(col_idx)].width = w
    for row in ws.iter_rows(min_row=2, max_row=ws.max_row):
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)

    ws.freeze_panes = "A2"
    wb.save(OUT_XLSX)
    print(f"SUCCESS: Generated 200 100%-GROUNDED Barrier prompts -> {OUT_XLSX}")
    print(f"Distinct grounded archetypes used: {len(global_name_usage)} / 60")
    print(f"Max times any single archetype appears across all 200 cards: {max(global_name_usage.values())}")
    print("Top 8:", global_name_usage.most_common(8))


if __name__ == "__main__":
    main()
