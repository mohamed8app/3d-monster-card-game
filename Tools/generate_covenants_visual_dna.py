#!/usr/bin/env python3
"""
Deck of Veils — Covenant Visual DNA Prompt Generator (V5.0)
Generates 80 bespoke late-90s dark-fantasy oil-painting prompts (STRICT Vertical 3:4 Portrait)
for all 80 active Covenants in cards_10000.json (8 per Playstyle x 10 Playstyles).

Rules enforced:
- Mandatory Dual Visual Rule: Every Covenant depicts BOTH its sacred/forbidden Relic (Boon)
  AND an explicit, varied physical/magical Binding/Sacrifice reflecting its card restriction.
- ZERO red ropes/cords, ZERO repeated stone pedestals, ZERO purple/violet hues.
- Playstyle-matched dual-accent lighting from ART_STYLE_GUIDE.md.
- Tier T1-T7 gravitas scaling + Creative Composition Freedom (V4.1).
- Outputs:
  - C:\\Users\\mohamed\\Desktop\\شيت_العهود_والقيود_80_Replace.xlsx (sorted by numeric ID, Card_Art_Assistant ready)
  - d:\\deck game\\Docs\\covenants_visual_manifest.json
"""

import collections
import json
import os
import re
import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill

ROOT = r"d:\deck game"
CARDS_JSON = os.path.join(ROOT, "UnityGame", "Assets", "Resources", "cards_10000.json")
MANIFEST_JSON = os.path.join(ROOT, "Docs", "covenants_visual_manifest.json")
DESKTOP_XLSX = os.path.join(os.path.expanduser("~"), "Desktop", "شيت_العهود_والقيود_80_Replace.xlsx")
PROMPT_VERSION = "V5.0_Covenants_DualRelicBinding"

# 10 Approved Playstyle Lighting Palettes (ZERO purple/violet — synced with ART_STYLE_GUIDE.md)
PLAYSTYLE_PALETTES = {
    "Alpha":     ("emerald-green vitality glow and warm sunlit antique gold", "verdigris bronze, carved pale jade, living mossy timber"),
    "Sparta":    ("cold steel-blue glint and austere moonlit silver", "forged dark iron, gunmetal steel, weathered slate"),
    "Pyro":      ("crimson ember firelight and molten amber-gold sparks", "charred black iron, slag-crusted basalt, glowing brass"),
    "Viper":     ("sickly swamp-emerald luminescence and deep arterial burgundy-crimson", "tarnished dark copper, blackened bone, etched venom-glass"),
    "Bastion":   ("warm burnished bronze-gold and deep sapphire-blue ward light", "fortress granite, riveted gilded bronze, heavy tempered steel"),
    "Mirage":    ("pale moonlit silver shimmer and pearlescent mist-white", "tarnished quicksilver, smoked mirror-glass, weathered alabaster"),
    "Hive":      ("warm honey-amber luminescence and burnished copper-ochre", "hexagonal fossilized amber, dark chitin-bronze, carved beeswax-gold"),
    "Reaper":    ("ghostly pale-turquoise spirit fire and stark bone-white", "bleached ancient bone, corroded iron, funeral ash-stone"),
    "Tactician": ("regal war-banner gold and deep midnight navy-blue", "inlaid brass, dark polished walnut, engraved campaign steel"),
    "Arcane":    ("electric sky-cyan discharges and crisp frost-silver sheen", "celestial brass, etched frost-quartz, deep indigo-slate"),
}

TIER_GRAVITAS = {
    1: "intimate hand-forged oath-relic of austere craftsmanship",
    2: "refined ritual pact-instrument bearing etched binding marks",
    3: "ornate veteran war-sanctum artifact heavy with sworn authority",
    4: "imposing vaulted chamber relic radiating formidable arcane weight",
    5: "monumental high-conclave covenant engine of solemn grandeur",
    6: "cathedral-scale mythic binding monument pulsing with ancient dread",
    7: "apocalyptic supreme sovereign artifact of world-altering majesty and irreversible toll",
}

# 80 Bespoke Covenant Designs: card_id -> (binding_motif, relic_and_binding_visual, unique_setting)
# Every entry has a unique centerpiece, unique binding mechanism, and unique background setting.
COVENANT_SPECS = {
    # === ALPHA (8) ===
    71: ("Iron Collar Clamp & Wax-Sealed Scroll",
         "a hammered silver dew-chalice overflowing with luminous emerald nectar, its rim clamped down by a heavy hinged iron collar bolted shut over a cracked green wax seal",
         "moss-draped sunken cloister archway in soft dawn mist"),
    72: ("Bronze Pruning Shears & Iron Root-Brace",
         "a living twisted ancient bough sprouting radiant golden-emerald blossoms, rigidly braced inside an iron surveyor's frame with heavy bronze pruning clamps restricting new shoots",
         "quiet sun-dappled forest glade beside a mossy stone well"),
    74: ("Single-Notch Iron Yoke & Battle Salve Urn",
         "an ornate antique brass apothecary urn pouring glowing emerald healing steam, locked inside a narrow single-notch iron battle-yoke that permits only one blade-slot to open",
         "torchlit medieval field infirmary tent with weathered timber beams"),
    75: ("Glass Bell-Jar & Leaden Stasis Weights",
         "a pristine blooming emerald lotus suspended untouched inside a thick ribbed glass stasis bell-jar, pinned to an oak table by three heavy leaden plumb-weights and iron clasps",
         "silent herbalist conservatory with frosted leaded windows"),
    76: ("Thorn-Bitten Blood Cup & Dripping Gold Funnel",
         "a tall fluted bronze goblet brimming with radiant crimson-gold vitality, encircled by inward-facing iron thorn-rings that pierce the vessel's sides so dark droplets steadily drain away",
         "candlelit stone reliquary niche carved into dark cliffside rock"),
    77: ("Split Halved Shield & Radiant Sun-Censer",
         "a soaring gilded sun-censer pouring waves of purifying emerald-gold light, suspended above a ceremonial breastplate cleanly cleaved in half and bolted open by iron wedges",
         "high vaulted abbey nave with shafts of dusty golden daylight"),
    78: ("Massive Sacrificial Brass Basin & Crimson Siphon Spikes",
         "a colossal cathedral-scale crimson-and-gold vitality font fed by living golden root-conduits, crowned by a jagged ring of inward-pointing brass blood-tithe spikes draining a heavy crimson tribute into a dark floor grate",
         "vast subterranean healing basilica flooded with shallow reflective water"),
    79: ("Locked Sanctuary Portcullis & Overflowing Spring Bowl",
         "a sculpted jade fountain-basin overflowing with cascading golden-green grace, completely walled off from the front by a lowered heavy wrought-iron sanctuary portcullis sealed with a solid bronze padlock",
         "overgrown cliffside sanctuary garden overlooking misty ravines"),

    # === SPARTA (8) ===
    81: ("Twin-Slot Iron Toll-Gate & Heavy Tax Coin Scale",
         "a brutal forged-steel war-scale balancing two oversized stamped iron toll-medallions, locked inside a rigid twin-slot iron turnstile bar that physically blocks any third passage",
         "rain-slicked stone bridge tollhouse under brooding grey clouds"),
    82: ("Five-Notch Iron Ration Box & Sealed Grain Chest",
         "a riveted steel military ration-coffer with exactly five numbered iron clasps snapped shut, a heavy iron inspection stamp pressing down over glowing blue-silver reserve crystals inside",
         "austere stone garrison quartermaster vault lined with iron racks"),
    83: ("Shattered Spell-Staff in Iron Stocks & Anti-Mage Shield",
         "a pristine steel tower-shield gleaming with cold blue-silver runes, mounted directly over a snapped wooden wizard staff locked immobile inside heavy bolted iron stocks",
         "windswept mountain fortress battlement overlooking jagged peaks"),
    84: ("Severed Iron Supply-Chain & Single-Card Steel Frame",
         "a solitary gleaming steel battle-tablet held aloft in a cold silver vice, while thick snapped iron supply links hang severed and lifeless beneath a heavy iron guillotine-bar",
         "bleak snow-dusted canyon supply road between sheer slate cliffs"),
    85: ("Heavy Iron Sieve-Grate & Towering Steel Pillar",
         "a monolithic fluted steel mana-pillar radiating cold blue-silver power, rising through a massive iron portcullis sieve-grate whose wide bars crush and reject smaller iron tokens below",
         "industrial-free ancient stone quarry citadel beneath stormy skies"),
    88: ("Four-Pillar Iron Boundary Fence & Siege Battering Ram",
         "a heavy iron-bound war-ram glowing with steel-blue siege runes, hemmed tightly inside a square four-post iron palisade cage that leaves zero room beyond four rigid markers",
         "muddy trench siege-camp before darkened stone ramparts at dusk"),
    89: ("Cracked Dry Iron Water-Canteen & Blood-Forged Ingot",
         "a bone-dry cracked iron canteen nailed shut with a jagged steel spike beside a glowing molten-silver war-ingot forged directly over a dark iron tribute grate",
         "parched grey ash-wasteland littered with broken shields"),
    90: ("Colossal Iron Throne with Descending Guillotine Collar",
         "a monumental cold-steel war-throne radiating sovereign blue-silver authority, its towering back fitted with an ominous iron sacrifice yoke and weighted chains poised over a single stone step",
         "cavernous black-slate imperial hall lit by cold high clerestory windows"),

    # === PYRO (8) ===
    91: ("Shattered Stone Wall Fragment & Ignited Flint Anvil",
         "a blazing iron spark-anvil erupting with fierce crimson-amber sparks, resting atop the pulverized rubble of a broken defensive stone wall split cleanly apart by an iron wedge",
         "charred volcanic ridge under drifting glowing ash"),
    92: ("Burned Cloak-Pin & Exposed Iron Brazier",
         "an open cast-iron war-brazier roaring with relentless crimson embers, with a scorched metal stealth-clasp and broken shield-boss riveted flat and useless to its glowing rim",
         "smoldering ruined watchtower floor open to the night sky"),
    93: ("Spiked Iron Gauntlet-Grip & Blazing War-Horn",
         "a blackened bronze war-horn belching sheets of crimson-gold battle-flame, its iron handle studded with sharp inward-facing barbs stained dark by the toll of every sounding",
         "cracked obsidian battlefield crater lit by distant burning banners"),
    96: ("Cracked Pressure-Crucible & Riveted Slag Bands",
         "a white-hot forged iron crucible overflowing with volatile molten-amber steel, strapped tightly in strained riveted iron bands cracking from relentless internal heat and sparks",
         "cavernous subterranean smithy hall with soot-blackened stone arches"),
    97: ("Iron Ash-Chute & Blackened Pyre Grate",
         "a grim tall iron cremation grate blazing with intense crimson-amber fire, fed by a tilted iron chute dropping scorched parchment scrolls straight into the roaring coals",
         "windswept blackened stone courtyard under an orange ember-lit sky"),
    98: ("Welded Iron Tomb-Lid & Scorched Fire-Altar",
         "a blazing crimson-iron sacrificial bowl erupting with fierce flame, welded directly atop a sealed iron sepulcher lid bolted shut with glowing red-hot rivets so nothing beneath can rise",
         "scorched basalt burial ground cracked with glowing magma veins"),
    99: ("Padlocked Iron Spell-Muzzle & Towering Doomsday Pyre",
         "a towering cathedral-like iron bonfire cage raging with blinding crimson-gold flames, with a heavy padlocked iron gag-ring and sealed skill-runes clamped cold around its base",
         "desolate cinder plain beneath swirling smoke clouds"),
    100: ("Colossal Shattering Solar-Hourglass & Molten Eclipse Ring",
          "a cataclysmic bronze-and-obsidian solar eclipse ring burning with blinding crimson-gold fire, fused to a massive cracking iron hourglass whose last glowing ember-sands plunge rapidly downward",
          "shattering obsidian mountain summit under a burning apocalyptic sky"),

    # === VIPER (8) ===
    101: ("Iron Height-Gauge Bar & Venom-Dipped Lancet",
          "a wicked curved dark-copper surgical lancet dripping glowing swamp-emerald venom and dark burgundy droplets, mounted beneath a low riveted iron ceiling-bar that crushes taller crests",
          "damp subterranean stone apothecary cellar with dripping arches"),
    102: ("Notched Dulled Blade-Clamp & Open Bleeding Vial",
          "an etched glass venom-vial pulsing with swamp-green and dark crimson ichor, clamped beside a broadsword whose edge is locked inside a heavy notched iron dulling-vise",
          "misty bogside timber shack lit by a low green oil lantern"),
    104: ("Weighted Copper Toll-Cuff & Acid-Etched Glands",
          "a cluster of dark brass alchemical retorts bubbling with corrosive emerald acid, weighed down by a massive tarnished-copper shackle-weight stamped with heavy tax counterweights",
          "moss-slicked sewer aqueduct vault with green mineral stains"),
    105: ("Gagged Copper Spirit-Mask & Swirling Crimson-Green Censer",
          "a perforated dark-copper plague censer exhaling dense crimson and swamp-emerald mist, chained directly over a silenced hollow metal spirit-mask bound shut by an iron mouth-plate",
          "fog-choked cypress marsh graveyard at twilight"),
    106: ("Sealed Iron Quiver-Cap & Slow-Drip Venom Clepsydra",
          "an intricate brass water-clock dripping thick luminous emerald venom drop by drop into a blackened stone basin, while a bolted iron cap seals a bundle of unused spell-darts shut",
          "shadowed alchemist cloister with damp flagstone floors"),
    107: ("Infectious Copper Crucible & Barbed Collar Ring",
          "a bubbling dark-copper plague cauldron overflowing with glowing green contagion mist, encircled by a spiked iron inoculation collar that marks every vessel passing through it",
          "crumbling stone quarantine abbey overgrown with dark ivy"),
    108: ("Crimson Blood-Tax Lancet-Wheel & Twin-Fang Chalice",
          "a grand nightmare chalice of blackened bone and dark copper overflowing with luminous swamp-green venom and dark crimson blood, locked inside a rotating iron toll-wheel of sharp surgical blades",
          "deep sunken catacomb chamber beneath gnarled swamp roots"),
    110: ("Indestructible Iron Crucible-Lock & Eternal Plague Lamp",
          "an ancient riveted copper plague-lantern burning with an unquenchable swamp-green and crimson flame, welded shut inside a solid iron tax-cage weighted with heavy copper ballast stones",
          "petrified black-wood bog temple shrouded in stagnant mist"),

    # === BASTION (8) ===
    111: ("Iron Ground-Anchor Stakes & Thorned Bronze Buckler",
          "a gleaming gilded-bronze sanctuary shield wrapped in living metallic thorns glowing sapphire-blue, pinned firmly to the floor by heavy forged iron anchor-stakes that prevent forward charge",
          "fortified stone courtyard gatehouse in crisp morning light"),
    112: ("Weighted Bronze Skill-Clamp & Faceted Sapphire Bulwark",
          "a thick octagonal polished-steel reflecting bulwark radiating brilliant sapphire-blue and bronze ward-light, its side gears gripped tight by a heavy screw-driven bronze tension clamp",
          "grand vaulted fortress armory with high stone pillars"),
    113: ("Sealed Iron Vault-Slot & Monolithic Granite Obelisk",
          "an unyielding carved granite fortress-monolith veined with glowing bronze-gold and sapphire runes, its sacrificial offering slot welded permanently shut with a thick riveted steel plate",
          "high mountain bastion terrace carved into sheer bedrock"),
    114: ("Closed Iron Weather-Shutters & Layered Steel Aegis",
          "a multi-layered gilded-bronze and steel citadel aegis glowing with steady sapphire fortification runes, encased behind heavy bolted iron storm-shutters sealing out the sky",
          "enclosed stone fortress keep interior with slit windows"),
    115: ("Chained Sheathed Sword & Radiant Retribution Tower-Shield",
          "a towering ornate bronze-and-sapphire tower-shield blazing with counter-strike light, with a knight's longsword welded permanently inside its steel scabbard and bolted flat across the shield's base",
          "solemn castle throne-corridor lit by cool blue-gold torches"),
    117: ("Bolted Outer Flank-Gates & Twin Bronze Sentinel Pillars",
          "two proud carved bronze-and-granite sentinel pillars standing shoulder-to-shoulder in sapphire ward-light, flanked on both outer sides by slammed shut iron portcullis barriers sealed with heavy crossbars",
          "narrow fortified stone causeway bridge between rocky chasms"),
    118: ("Frozen Iron Weight-Brace & Null-Magic Sapphire Core",
          "a pristine sapphire-and-bronze ward-sphere repelling crackling outside energy, locked rigid inside a heavy graduated iron caliper-brace that freezes its scale immovable",
          "austere subterranean citadel treasury with smooth marble floors"),
    120: ("Colossal Single-Pedestal Iron Ring & Sovereign Citadel Crown",
          "a monumental fortress-crown of gilded bronze and sapphire ward-stone resting atop a single towering granite dais, surrounded by five slammed iron floor-hatches bolted shut leaving only one lone throne open",
          "vast solitary circular fortress dome under towering stone arches"),

    # === MIRAGE (8) ===
    121: ("Locked Silver Deck-Box & Watching Quicksilver Lens",
          "an eerie hovering silver-rimmed optical lens rippling with liquid quicksilver reflections, positioned above a sealed alabaster card-coffer permanently clasped shut with a heavy silver hasp",
          "moonlit gallery of tall draped stone arches and pale mist"),
    122: ("Thorn-Lined Silver Purse & Stolen Mask-Key",
          "a sleek tarnished-silver skeleton key and pale theatrical half-mask shimmering with pearl-white illusion, resting atop a sharp-rimmed iron blood-toll dish stained dark at its edge",
          "narrow fog-veiled cobbled alleyway beneath antique iron streetlamps"),
    123: ("Hollow Silver Shadow-Clasp & Bleeding Mirror-Pin",
          "an ornate quicksilver mimic-brooch casting a double pearlescent shadow, anchored to a dark slate slab by a sharp silver needle-clasp demanding a stolen keepsake to stay calm",
          "dim candlelit backstage hall with pale stone columns"),
    125: ("Iron Crown-Guillotine & Repeating Silver Echo-Bell",
          "a luminous pearlescent silver hand-bell radiating concentric ripples of white mirage-light, suspended beneath a heavy iron threshold-bar that slices off oversized royal crests",
          "echoing moonlit marble colonnade shrouded in low silver fog"),
    126: ("Weighted Silver Tax-Shackle & Bewitched Arch-Mirror",
          "a tall antique tarnished-silver standing mirror shimmering with ghostly pearl-white silhouettes inside its glass, its heavy base weighed down by thick iron toll-shackles",
          "abandoned noble conservatory with cracked pale-glass skylights"),
    128: ("Overturned Ash-Tray of Discarded Scrolls & Silver Mind-Crown",
          "a delicate filigree silver diadem glowing with hypnotic pearl-white light, poised over an iron brazier-pan heaped with freshly discarded blank parchment sheets",
          "quiet moonlit library balcony overlooking misty spires"),
    129: ("Sealed Silver Grimoire-Lock & Phantom Vault-Door",
          "an ornate circular silver vault-door slightly ajar with luminous white phantom-mist pouring out, while a thick personal spellbook beside it is bolted shut inside an iron vice-lock",
          "hidden subterranean silver-veined treasury hall"),
    130: ("Three-Fold Sacrificial Silver Basin & Grand Masquerade Mask",
          "a breathtaking sovereign masquerade mask of hammered quicksilver and alabaster blazing with radiant pearl-white illusion, rising above three empty iron sacrifice-chalices linked by dark silver drain-channels",
          "vast moonlit grand ballroom in silent ruined splendor"),

    # === HIVE (8) ===
    131: ("Barred Iron Gate-Latch & First Amber Brood-Comb",
          "a sculpted hexagonal amber brood-comb glowing with warm honey-gold light, fronted by a locked triple-bolt iron latch that requires three brass keys turned simultaneously to open",
          "warm subterranean amber-veined cavern gallery"),
    132: ("Cracked Thin Chitin-Plate & Twin Copper Wing-Chimes",
          "an intricate pair of burnished-copper resonance chimes shaped like serrated insect wings humming with golden-amber light, resting over a fragile cracked bronze armor plate",
          "high hollow canyon cliff-hive carved with hexagonal niches"),
    133: ("Three-Pronged Tribute Scale & Central Amber Hive-Core",
          "a radiant faceted honey-amber hive-core pulsing with warm copper light, mounted atop a three-pan brass balance-scale tipped dangerously toward a sharp iron toll-needle",
          "torchlit subterranean amber chamber with carved hexagonal pillars"),
    134: ("Sealed Bronze Inkwell-Clamp & Ascetic Chitin Tablet",
          "a humble carved wax-and-copper brood-tablet glowing softly with honey-amber runes, pressed beneath a heavy brass stopper-clamp sealing off oversized ornate ink-vessels",
          "austere sandstone scriptorium cell with narrow sunlit slits"),
    135: ("Low Copper Arch-Limiter & Endless Small Coin-Hopper",
          "a gleaming bronze funnel pouring a steady stream of small glowing amber brood-tokens, fitted beneath a low heavy riveted copper lintel that blocks all large heavy ingots",
          "bustling ancient subterranean mint-chamber carved in ochre stone"),
    136: ("Four-Bar Iron Hand-Cuff & Humble Tin Beggar-Bowl",
          "a weathered copper-and-amber sovereign begging-bowl overflowing with radiant honey-gold swarm-sparks, framed by a four-notched iron cuff that clamps shut whenever too full",
          "dusty sun-baked sandstone archway beside worn temple steps"),
    137: ("Flat Iron Ceiling-Press & Bursting Amber Egg-Cluster",
          "a vibrant cluster of luminous honey-amber brood-cells radiating warm copper energy, compressed underneath a heavy flat cast-iron ceiling-press capping its upward growth",
          "warm ochre catacomb alcove lined with fossilized honeycomb rock"),
    140: ("Six-Socket Monumental Hive-Engine & Blood-Tax Drain",
          "a colossal cathedral-scale hexagonal copper-and-amber sovereign hive-wheel with six glowing sockets, its lower rim ringed with dark iron penalty-spikes ready to bleed any empty socket",
          "cavernous golden-lit subterranean grand hive sanctuary"),

    # === REAPER (8) ===
    141: ("Barbed Iron Toll-Hook & Recessed Bone Ossuary Pit",
          "a carved bone-and-iron funeral urn glowing with eerie pale-turquoise spirit-fire, suspended over a dark stone ossuary pit by a barbed iron hook that exacts a sharp tribute on every toll",
          "misty ash-grey hillside cemetery beneath withered cypress trees"),
    142: ("Three-Skull Counterweight & Spectral Soul-Lantern",
          "a corroded iron harvester's lantern blazing with ghostly pale-turquoise flame and swirling bone-white wisps, hung from a tilting iron balance requiring three heavy skull-weights below",
          "cold fog-shrouded stone crypt stairwell"),
    144: ("Iron Wrist-Shackle & Echoing Funeral Bell",
          "a cracked pale-bone and iron grave-bell shimmering with ghostly turquoise resonance, its iron clapper temporarily bound in a heavy cold-iron delay-shackle",
          "silent moonlit abbey bell-tower dusted with pale ash"),
    145: ("Triple-Barred Crypt-Gate & Restless Turquoise Sarcophagus",
          "an ornate weathered stone sarcophagus lid slightly cracked open with bright turquoise spirit-fire pouring out, crossed by three heavy iron lock-bars restricting further entry",
          "deep subterranean stone tomb lined with carved alcoves"),
    146: ("Bone Dice-Cup & Iron Discard-Chute",
          "a carved ivory bone dice-cup spilling ghostly turquoise fate-runes over a dark iron gaming-slab, beside an open iron chute dropping a shadowed parchment card into an ash-pit",
          "candlelit ruined ossuary cellar with cold draughts"),
    147: ("Spiked Iron Soul-Cage & Radiant Turquoise Phylactery",
          "a breathtaking hexagonal bone-and-iron phylactery blazing with intense pale-turquoise necromantic fire, encased inside an inward-spiked iron reliquary cage demanding a heavy life-tithe",
          "dark ash-black subterranean necropolis vault"),
    149: ("Shattered Half-Heart Vessel & Sovereign Lich-Crown",
          "a terrifying tall jagged iron-and-bone Lich-Crown blazing with blinding pale-turquoise sovereign fire, resting atop a cracked obsidian life-vessel cleaved cleanly down to half its height",
          "colossal ruined cathedral crypt under cold spectral light"),
    150: ("Descending Iron Sacrifice-Scythe & Open Underworld Arch",
          "a monumental carved bone-and-slate Underworld Gate glowing with swirling pale-turquoise spirit-mist, fronted by a heavy weighted iron pendulum-blade poised over a single offering stone",
          "bleak volcanic ash canyon leading to a cavernous tomb entrance"),

    # === TACTICIAN (8) ===
    151: ("Ticking Brass Penalty-Metronome & War-Map Compass",
          "an ornate inlaid brass war-compass and golden tactical astrolabe gleaming with navy-and-gold light, coupled to a sharp-tipped brass metronome that strikes an iron penalty-plate if left idle",
          "lantern-lit military command tent with dark wooden map-tables"),
    152: ("Barbed Brass Order-Baton & Shifting Chess-Ranks",
          "a carved gold-and-navy ivory war-standard surrounded by sliding inlaid brass rank-markers, its central command baton wrapped in sharp iron wire demanding a personal toll per command",
          "austere stone war-council hall with high arched windows"),
    153: ("Locked Sword-Rest & Turning Brass Chrono-Dial",
          "a gleaming golden-brass tactical dial with rotating engraved navy-steel rings, mechanically linked to an iron sword-clamp that locks a war-blade immobile whenever the dial turns",
          "quiet clockwork-free antique observatory study with maps and charts"),
    155: ("Chained War-Drum & Golden Commander's Whistle",
          "a burnished brass-and-navy tactical command-horn glowing with warm golden authority, linked by a taut iron chain to a silent war-drum whose mallet stays locked until the horn sounds",
          "high stone fortress overlook above a mist-covered valley"),
    156: ("Abrasive Sand-Glass Sleeve & Tactical Sand-Table",
          "an ornate carved wooden war-table covered in glowing golden-navy tactical sand-contours, its brass hourglass-valve steadily grinding away protective stone chips with every turn",
          "weathered desert-fortress strategy chamber with arched stone alcoves"),
    157: ("Single-Slot Brass Lock-Box & Solitary Golden Crown-Piece",
          "a regal solitary golden chess-king piece gleaming in deep navy-and-gold light, seated inside a heavy riveted brass command-frame with only a single narrow lever-slot open",
          "dimly lit imperial war-room with dark walnut paneling"),
    159: ("Overheated Cracking Brass Bell & Twin-Cadence Batons",
          "two crossed inlaid gold-and-navy conductor's war-batons radiating brilliant dual-pulse light, hovering over a bronze resonance-bell visibly splitting with white-hot stress cracks",
          "grand stone amphitheater command-box at twilight"),
    160: ("Blunted Halved War-Blade & Supreme Maestro's Golden Astrolabe",
          "a monumental sovereign gold-and-navy tactical orrery blazing with majestic command-light, suspended directly above a heavy iron war-blade permanently sealed inside a blunt steel sheath",
          "vast vaulted imperial strategy cathedral beneath starlit high windows"),

    # === ARCANE (8) ===
    161: ("Silver Quill-Shear & Overflowing Cyan Ink-Flask",
          "a radiant crystal ink-flask glowing with electric sky-cyan arcane fire and a silver dip-quill, paired with a sharp hinged silver shear poised to trim away excess monster-tokens",
          "tall ancient stone scriptorium illuminated by cool cyan lantern light"),
    162: ("Single-Gate Frost-Quartz Clamp & Twin Arc-Coils",
          "two forged celestial-brass resonance rods arcing with vivid sky-cyan lightning, anchored into a narrow single-channel frost-quartz clamp that restricts physical summoning to one gate",
          "high windswept stone observatory tower under crisp starlight"),
    163: ("Heavy Indigo Toll-Weight & Glowing Runic Hourglass-Seal",
          "a luminous frost-silver and sky-cyan arcane seal-tablet pulsing with spell-energy, tethered to a heavy indigo-slate counterweight that drops whenever iron precedes magic",
          "quiet marble arcane archive with towering bookshelves"),
    164: ("Siphoning Silver Needle & Sealed Reserve Grimoire",
          "an ornate celestial-brass spell-tome radiating brilliant electric cyan and frost-silver light, connected by a delicate silver siphon-needle that subtly dims a small iron shield beside it",
          "cool candlelit scholar's cloister with etched slate floors"),
    166: ("Crackling Storm-Cage & Radiant Sky-Cyan Conduit",
          "a soaring faceted frost-quartz storm-conduit erupting with electric sky-cyan arcs, enclosed inside a resonant bronze lightning-lattice that discharges stinging static onto everything nearby",
          "open stone spire parapet amidst gathering silver storm clouds"),
    167: ("Monumental Locked Summoning-Door & Infinite Cyan Echo-Mirror",
          "a breathtaking sovereign arcane echo-orrery of celestial brass and frost-quartz blazing with cascading sky-cyan spell-light, standing before a massive iron creature-portal permanently welded shut with frost-sealed bars",
          "vast starlit arcane sanctum dome of dark indigo stone"),
    168: ("Frost-Locked Mana-Crystal & Celestial Arcane Sundial",
          "an intricate celestial-brass arcane sundial shimmering with sky-cyan and frost-silver numerals, one of its glowing mana-prisms visibly encased in a rigid block of dark frost-lock iron",
          "elevated stone courtyard sundial terrace at frosty dawn"),
    170: ("Elevated Brass Tax-Ring & Swirling Spellstorm Astrolabe",
          "a grand suspended celestial-brass astrolabe swirling with electric sky-cyan spellstorm currents, its lower rim fitted with a heavy weighted indigo-slate toll-ring bearing down on small crests",
          "cavernous vaulted arcane dome lit by drifting cyan sparks"),
}


def build_prompt(card: dict) -> dict:
    cid = int(card["id"])
    name = card["name"].strip()
    ps = card["playstyle"].strip()
    tier = int(card.get("tier_num") or card.get("cost") or 1)
    desc = (card.get("effect_text") or card.get("description") or "").replace("\n", " ").strip()

    if cid not in COVENANT_SPECS:
        raise KeyError(f"Missing bespoke visual spec for Covenant ID #{cid} ({name})")

    motif, centerpiece, setting = COVENANT_SPECS[cid]
    glow_palette, mat_palette = PLAYSTYLE_PALETTES[ps]
    gravitas = TIER_GRAVITAS[tier]

    prompt = (
        f"A classic 2D hand-painted dark-fantasy oil and acrylic painting (STRICT Vertical 3:4 portrait, w < h) "
        f"of the Covenant relic '{name}' ({ps} archetype, Tier {tier} — {gravitas}). "
        f"Focal Subject: {centerpiece}, crafted from {mat_palette} and illuminated by {glow_palette}. "
        f"Both the sacred Covenant relic and its physical binding mechanism are unmistakably clear in a single unified dark-fantasy composition. "
        f"Creative Composition Freedom: choose the most dramatic camera angle, lighting contrast, and framing to showcase the relic's weight, material texture, and solemn authority with a bold readable silhouette at small card thumbnail size. "
        f"Setting & Lighting: {setting}; atmospheric background supports the artifact without swallowing it. "
        f"Late-90s / early-2000s golden-age PC dark-fantasy masterwork (Astral Masters, Spectromancer, HoMM III, classic 1999 MTG spirit), "
        f"warm antique varnish, tactile visible oil brushstrokes, dramatic Rembrandt chiaroscuro lighting, solo focal centerpiece filling 75-80% of the canvas. "
        f"Global Exclusions: no living creatures or human figures, no red ropes or red cords, no purple or violet colors, no 3D CGI/photorealism/cartoon/anime, "
        f"no modernity or steampunk gears/pipes, no Pharaonic or real-world emblems, no ground magic circles, no readable text, letters, numbers, frames, borders, or watermarks."
    )

    wc = len(prompt.split())
    return {
        "card_id": cid,
        "filename": f"{cid}.jpg",
        "card_name": name,
        "card_type": "Covenant",
        "playstyle": ps,
        "tier_num": tier,
        "binding_motif": motif,
        "effect_summary": desc,
        "visual_identity_summary": f"{ps} T{tier} | {motif}",
        "internal_design_spec": f"Relic+Binding: {centerpiece} | Setting: {setting} | Palette: {glow_palette}",
        "word_count": wc,
        "final_image_prompt": prompt,
    }


def main():
    with open(CARDS_JSON, encoding="utf-8") as f:
        data = json.load(f)
    cards = data if isinstance(data, list) else data.get("cards", list(data.values()))
    covs = sorted(
        [c for c in cards if "covenant" in str(c.get("type", "") or c.get("card_type", "")).lower()],
        key=lambda x: int(x["id"]),
    )
    assert len(covs) == 80, f"Expected 80 Covenants, got {len(covs)}"

    records = [build_prompt(c) for c in covs]

    # QA validation
    qa_errors = []
    seen_motifs = set()
    seen_settings = set()
    for r in records:
        p_low = r["final_image_prompt"].lower()
        # Check forbidden terms in positive description (before Global Exclusions)
        pos_part = p_low.split("global exclusions:")[0]
        for bad in ("red rope", "red cord", "purple", "violet", "steampunk", "pharaonic", "child"):
            if bad in pos_part:
                qa_errors.append(f"#{r['card_id']}: forbidden term '{bad}' in positive prompt")
        if r["binding_motif"] in seen_motifs:
            qa_errors.append(f"#{r['card_id']}: duplicate motif '{r['binding_motif']}'")
        seen_motifs.add(r["binding_motif"])
        setting = COVENANT_SPECS[r["card_id"]][2]
        if setting in seen_settings:
            qa_errors.append(f"#{r['card_id']}: duplicate setting '{setting}'")
        seen_settings.add(setting)

    assert not qa_errors, "QA FAILED:\n" + "\n".join(qa_errors)

    # Export Desktop Excel (Card_Art_Assistant compatible)
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Covenants_80_V5"
    headers = [
        "ID", "Filename", "Card Name", "Type", "Playstyle", "Tier",
        "Binding Motif", "Visual Identity Summary", "Effect Summary",
        "Word Count", "Final Art Prompt",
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
            r["card_id"], r["filename"], r["card_name"], r["card_type"],
            r["playstyle"], f"T{r['tier_num']}", r["binding_motif"],
            r["visual_identity_summary"], r["effect_summary"],
            r["word_count"], r["final_image_prompt"],
        ])

    ws.freeze_panes = "A2"
    widths = {
        "A": 8, "B": 12, "C": 28, "D": 11, "E": 12, "F": 7,
        "G": 32, "H": 34, "I": 44, "J": 11, "K": 95,
    }
    for col, w in widths.items():
        ws.column_dimensions[col].width = w
    for row_i in range(2, ws.max_row + 1):
        for col_i in range(1, len(headers) + 1):
            ws.cell(row=row_i, column=col_i).alignment = Alignment(vertical="top", wrap_text=True)

    wb.save(DESKTOP_XLSX)

    with open(MANIFEST_JSON, "w", encoding="utf-8") as f:
        json.dump(
            {
                "prompt_version": PROMPT_VERSION,
                "total_covenants": len(records),
                "by_playstyle": dict(collections.Counter(r["playstyle"] for r in records)),
                "by_tier": dict(sorted(collections.Counter(f"T{r['tier_num']}" for r in records).items())),
                "desktop_xlsx": DESKTOP_XLSX,
                "records": records,
            },
            f,
            ensure_ascii=False,
            indent=2,
        )

    avg_wc = sum(r["word_count"] for r in records) / len(records)
    print(f"OK | {len(records)}/80 Covenants generated | QA_ERRORS=0 | avg_words={avg_wc:.1f}")
    print(f"Desktop Excel: {DESKTOP_XLSX}")
    print(f"Manifest JSON: {MANIFEST_JSON}")


if __name__ == "__main__":
    main()
