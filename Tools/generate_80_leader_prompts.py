#!/usr/bin/env python3
"""
Generates d:\\deck game\\Leader_Redesign_80_Prompts.xlsx for ALL 80 Leader Medallions:
- 60 Commander Spirit Cards (IDs 11-70 -> 11.png .. 70.png)
- 20 Commander Avatar Portraits (AV01-AV20 -> leader_<tribe>_<role>.png)

Key Specifications:
- Unified 1:1 square (1024x1024) circular medallion filling 90% of canvas diameter
- Sleek, thin, perfectly circular ornate metallic rim (3-4% width, smooth outer edge,
  ZERO protruding spikes/bolts/chains) on solid pure white (#FFFFFF) outer corners
  so it mounts cleanly on BOTH the Commander Spirit card AND the circular battlefield slot.
- 100% Tribe-Authentic Anatomy (10 tribes x 8 unique leaders = 80 zero-clone portraits)
- Warriors include 2 proud, seasoned Black-skinned dark-fantasy leaders (#35 Drakos & #38 Valeria)
- Strict ART_STYLE_GUIDE.md compliance (late-90s PC oil painting, mature adults only,
  no anime/cartoon/3D CGI/steampunk/Pharaonic/text/watermarks).
"""
import json
import os
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment

ROOT = r"d:\deck game"
SRC_JSON = os.path.join(ROOT, "UnityGame", "Assets", "Resources", "cards_10000.json")
OUT_XLSX = os.path.join(ROOT, "Leader_Redesign_80_Prompts.xlsx")

# Subtle tribe-harmonized thin circular rims (all locked to exact same 3-4% thin clean silhouette)
TRIBE_RIM = {
    "Celestials": "sleek, thin circular brushed sunlit-gold and pearl filigree rim",
    "Demons": "sleek, thin circular blackened-bronze and dark obsidian-iron rim",
    "Ghosts": "sleek, thin circular tarnished moon-silver and pale etched-bone rim",
    "Mages": "sleek, thin circular burnished arcane-silver and deep sapphire-enamel rim",
    "Warriors": "sleek, thin circular forged dark-steel and matte antique-gold rim",
    "Dwarves": "sleek, thin circular hammered antique-bronze and carved rune-gold rim",
    "Giants": "sleek, thin circular weathered dark-granite and ancient copper-iron rim",
    "Elves": "sleek, thin circular delicate silvered-gold botanical leaf-scroll rim",
    "Beasts": "sleek, thin circular weathered antique-bronze and primal carved-ivory rim",
    "Insects": "sleek, thin circular dark chitin-bronze and warm carved-amber rim",
}

# 60 Numbered Leader Spirit Cards (IDs 11-70) — exact tribe anatomy + card identity + varied poses/roles
LEADERS_60 = {
    # ---------------- CELESTIALS (11-16) ----------------
    11: (
        "Dawnkeeper Celestia — a graceful mature adult Celestial high-matriarch with luminous alabaster-gold skin, "
        "radiant golden pupil-less eyes, flowing ivory-white hair crowned by a delicate sunlit halo, folded pearlescent feathered wings "
        "framing her shoulders, wearing embossed ivory-and-gold celestial vestments bathed in warm dawn healing light",
        "three-quarter regal portrait looking gently forward, warm golden sunrise cathedral backdrop",
    ),
    12: (
        "Seraph Auriel — a serene mature adult Celestial seraphim guardian with gleaming ivory-bronze feathered wings arched behind him, "
        "an ornate open-browed gilded angelic helm revealing glowing golden eyes and noble chiseled features, clad in radiant white-gold "
        "paladin plate with a luminous emerald-gold life-ward sigil on his breastplate",
        "slight upward heroic three-quarter angle, soft luminous celestial temple vaults behind",
    ),
    13: (
        "Archon Seraph Orion — a towering armored Celestial archon commander wearing a sculpted golden winged visored greathelm "
        "with twin beams of pure white-gold light shining from the visor slit, massive layered ivory-and-gold pauldrons, and six "
        "luminous feathered wing-tips visible behind his fortress-like stance",
        "commanding low-angle front-three-quarter bust portrait, radiant sun-pierced storm clouds behind",
    ),
    14: (
        "Wing-Commander Gabriel — a poised mature adult Celestial sky-marshal with swept silver-blonde hair, glowing sunlit eyes, "
        "sharp noble angelic features, winged gilded shoulder-mantle, and a luminous silver purification cloak billowing around "
        "polished alabaster battle-plate",
        "dynamic angled three-quarter portrait turning toward the viewer, bright dawn sky pillars behind",
    ),
    15: (
        "Arch-Priestess Solaris — a majestic mature adult Celestial oracle-queen with radiant golden-bronze skin, glowing starlit eyes, "
        "an ornate crescent sun-diadem above braided silver-gold hair, translucent feathered wings of woven light behind her shoulders, "
        "holding a hovering golden solar-orb near her collar",
        "composed symmetrical ceremonial portrait, glowing astronomical sun-sanctum background",
    ),
    16: (
        "Radiant Judge Michael — a stern mature adult Celestial arbiter wearing a crowned silver-and-gold half-mask over glowing "
        "white-gold eyes, broad sculpted angelic breastplate inscribed with unreadable elder runes, and blazing golden-feathered wings "
        "framing his silhouette against crimson-gold twilight",
        "dramatic three-quarter side-lit portrait, towering golden marble tribunal arches behind",
    ),

    # ---------------- DEMONS (17-22) ----------------
    17: (
        "Chainlord Asmodai — a fearsome horned Demon overlord with ash-crimson cracked skin, four swept obsidian ram-horns, "
        "burning amber pupil-less eyes, jagged fangs, and heavy blackened-iron shackles draped across spiked dark-bronze pauldrons",
        "menacing low-angle three-quarter portrait, smoky subterranean iron-forge glow behind",
    ),
    18: (
        "Emberlord Malakor — a tyrannical volcanic Demon warlord with charred basalt-dark skin veined with glowing magma cracks, "
        "a crown of curved jagged lava-horns, blazing furnace-orange eyes, and smoking blackened-iron collar plates radiating intense heat",
        "intense forward-leaning three-quarter bust, volcanic ember-lit cavern backdrop",
    ),
    19: (
        "Infernal Duke Ignius — an aristocratic horned Demon nobleman with deep crimson-obsidian skin, tall swept symmetrical "
        "ebony horns inlaid with gold rings, fierce burning yellow eyes, sharp aristocratic fangs, and a high-collared black velvet and "
        "gilded-bronze infernal mantle",
        "haughty angled three-quarter portrait, shadowy hellfire cathedral pillars behind",
    ),
    20: (
        "Crimson Viper Carmilla — a deadly mature adult Demoness huntress with pale ashen-crimson inhuman skin, sleek backward-swept "
        "obsidian horns, slitted glowing crimson eyes, subtle fanged smirk, and jagged dark-silver scale armor draped in tattered crimson silk",
        "predatory over-the-shoulder three-quarter gaze, dark smoky obsidian hall behind",
    ),
    21: (
        "Mirror Fiend Belphal — an uncanny trickster Demon with split obsidian-and-silver inhuman visage, asymmetrical twisted horns, "
        "glowing violet-amber slit eyes, a fractured dark-crystal half-mask, and shimmering shadowy smoke curling around clawed shoulders",
        "eerie tilted three-quarter portrait, fractured shadowy mirror-vault background",
    ),
    22: (
        "Blood Baroness Lilitha — a regal mature adult Demoness sovereign with dark porcelain-ash skin, towering curved ebony horns "
        "bearing a blood-ruby circlet, luminous crimson eyes, dark bat-like wing ridges rising behind her shoulders, and ornate gothic "
        "black-iron and velvet regalia",
        "imperious slightly-elevated three-quarter portrait, dim crimson-lit obsidian sanctum behind",
    ),

    # ---------------- GHOSTS (23-28) ----------------
    23: (
        "Lady Morghana — a haunting mature adult Spectral Banshee-Queen with translucent pale moonlit skin, hollow glowing silver-teal "
        "eyes, weightless floating silver-white hair, a tarnished shattered silver coronet, and tattered flowing funerary silk dissolving into mist",
        "melancholic graceful three-quarter portrait, mist-shrouded moonlit crypt arches behind",
    ),
    24: (
        "Warden of Silence Malvis — a grim hooded Spectral Crypt-Warden wearing a cracked pale porcelain-bone funerary mask with "
        "hollow glowing teal eye-sockets, heavy spectral iron-linked gorget, and ethereal blue-grey grave-shroud drifting like underwater smoke",
        "still ominous straight-on portrait, cold silent tomb-corridor shadows behind",
    ),
    25: (
        "Mirage Wraith Vesper — an elusive faceless Spectral Phantom with a drifting translucent hood revealing only twin piercing "
        "pale-cyan eyes and a faintly visible ghostly jawline, wisps of silver ectoplasm trailing off layered tattered astral robes",
        "evasive angled three-quarter profile fading at the edges, swirling pale graveyard fog behind",
    ),
    26: (
        "Spectral Mimic Noctis — an eerie dual-visage Ghostly Shade wearing a split cracked silver theatrical spirit-mask over "
        "swirling hollow teal mist, ethereal clawed collar clasps, and drifting pale-blue phantom ribbons coiling through darkness",
        "unsettling tilted three-quarter portrait, moonlit ruined observatory shadows behind",
    ),
    27: (
        "Archlich Valkor — an ancient skeletal Ghost Archlich sovereign with a weathered ivory skull, blazing ice-teal soul-flames "
        "burning inside deep eye sockets, a jagged tarnished-silver necromantic crown, and decayed royal velvet-and-bone shoulder mantle",
        "commanding low-angle three-quarter portrait, cold teal-lit catacomb vault behind",
    ),
    28: (
        "Soul Reaper Serapha — a solemn mature adult Spectral Harvester with pale translucent ghost-flesh, glowing pale-turquoise "
        "pupil-less eyes beneath a tattered silver-trimmed veil, a spectral sickle-blade crest behind her shoulder, and drifting soul-wisps",
        "poised three-quarter portrait looking sharply aside, misty astral cemetery twilight behind",
    ),

    # ---------------- MAGES (29-34) ----------------
    29: (
        "Void Inquisitor Arcanus — a mysterious senior Mage wearing a deep indigo-black velvet hood and an ornate silver filigree "
        "arcane mask with glowing sapphire eyes, layered rune-stitched robes, and a floating geometric crystal prism hovering beside his collar",
        "severe angled three-quarter portrait, dim starlit arcane library vaults behind",
    ),
    30: (
        "Illusionist Miragius — an enigmatic elder Mage in shimmering midnight-blue and silver-embroidered silk robes, wearing a "
        "crescent-shaped gilded-silver half-mask over glowing pale-blue eyes, wisps of refracted starlight curling around his high collar",
        "clever sideways three-quarter gaze, candlelit mirror-strewn study behind",
    ),
    31: (
        "Astrea the Voidseer — a serene mature adult High-Sorceress Mage with glowing pupil-less starlight-blue eyes, silver-streaked "
        "dark hair swept beneath a celestial astrolabe circlet, deep midnight-indigo robes etched with glowing arcane runes, holding a small void-orb",
        "composed three-quarter portrait, deep cosmic observatory dome behind",
    ),
    32: (
        "Chronomancer Chronosel — a wise ancient Time-Mage with long silver beard, deep-shadowed hood revealing glowing amber-sapphire "
        "eyes, antique brass-and-silver astrolabe collar rings (NO industrial gears), and rune-woven royal-blue robes surrounded by drifting golden sand",
        "contemplative three-quarter portrait, timeless vaulted clockless star-hall behind",
    ),
    33: (
        "Archmagus Zarathos — a supreme elder Archmage with a commanding hooded visage shrouded in shadow except for blazing sapphire "
        "eyes and a long braided white beard, towering gold-trimmed arcane mantle, and crackling electric-blue runes orbiting his staff-head",
        "majestic low-angle front-three-quarter portrait, towering lightning-lit wizard spire behind",
    ),
    34: (
        "Stormweaver Lyra — a fierce mature adult Tempest-Sorceress Mage with wind-whipped silver-white hair, glowing electric-cyan "
        "eyes, silver-filigree brow-circlet, flowing storm-blue silk robes, and miniature arcs of crackling sapphire lightning dancing over her shoulders",
        "dynamic angled three-quarter portrait, dark thundercloud-lit citadel parapet behind",
    ),

    # ---------------- WARRIORS (35-40) — INCLUDES 2 BLACK-SKINNED LEADERS (#35 & #38) ----------------
    35: (
        "Siege Commander Drakos — a commanding, battle-hardened mature Black-skinned male Warrior warlord with rich deep-ebony skin, "
        "fierce weathered features, a short braided black-and-silver beard clasped with bronze rings, heavy scarred gunmetal-steel "
        "siege-plate pauldrons, and a tattered crimson-brown war-cloak",
        "powerful low-angle three-quarter portrait, smoky torchlit fortress battlements behind",
    ),
    36: (
        "Iron Silence Knight Kael — a formidable armored Warrior champion wearing a closed fluted dark-steel sallet greathelm with "
        "a narrow visor slit glowing faintly with cold determination, battered silver-edged gorget, and a heavy wolf-fur trimmed iron mantle",
        "stoic front-three-quarter bust portrait, misty rain-swept stone ramparts behind",
    ),
    37: (
        "Arena Executioner Vargas — a ruthless veteran Warrior gladiator-lord wearing a scarred blackened-iron half-helm and spiked "
        "chainmail coif framing fierce weathered eyes, weathered bronze-and-steel shoulder armor with battle notches, and dark leather straps",
        "intense gritty three-quarter side-lit portrait, torchlit stone colosseum archway behind",
    ),
    38: (
        "Valeria the Shieldmaiden — a noble, fierce mature adult Black-skinned female Warrior commander with luminous dark-mahogany skin, "
        "intricately braided dark hair threaded with antique-gold cuffs, resolute battle-tested gaze, and ornate dark-steel and gold-trimmed "
        "vanguard plate with a raised shield-rim behind her shoulder",
        "heroic upright three-quarter portrait, warm golden-hour stone citadel walls behind",
    ),
    39: (
        "Bannerlord Gareth — a seasoned mature male Warrior knight-commander with graying cropped hair, a clean scar across his cheek, "
        "stern steadfast expression, polished dark-steel cuirass embossed with a royal crest, and a weathered crimson-and-gold war-banner behind him",
        "dignified three-quarter portrait, dramatic overcast battlefield banners behind",
    ),
    40: (
        "Iron Marshal Garik — a grizzled elder Warrior high-marshal with an iron-gray beard, weathered stern face, one battle-scarred "
        "brow, heavy riveted steel plate armor with antique-gold marshal trim, and a dark crimson cloak pinned by an iron lion-clasp",
        "authoritative slightly-low three-quarter portrait, ember-lit war-camp tent and torches behind",
    ),

    # ---------------- DWARVES (41-46) ----------------
    41: (
        "Forgeking Thorin — a mighty stocky Dwarven king with a thick forked russet-and-silver beard braided with heavy gold rune-rings, "
        "a forged iron-and-gold mountain crown resting on a broad brow, fierce amber eyes, and massive hammered bronze-and-steel royal plate",
        "regal low-angle three-quarter portrait, glowing subterranean dwarven forge-pillars behind",
    ),
    42: (
        "Magma Bombardier Brunar — a rugged stocky Dwarven pyromancer-artificer with a singed dark-brown braided beard, heavy forged "
        "iron open-faced helm with bronze brow-guard, fierce grinning eyes lit by molten slag, and thick soot-stained basalt-and-bronze armor",
        "dynamic angled three-quarter portrait, glowing magma-lit mountain foundry behind",
    ),
    43: (
        "Runesmith Brunda — a proud mature adult female Dwarven master-runesmith with thick copper-red braided hair woven with gold "
        "rune-beads, strong noble features, heavy bronze-and-steel artisan pauldrons etched with glowing amber runes, and a fur-lined forge mantle",
        "confident three-quarter portrait, warm glowing rune-anvil hall behind",
    ),
    44: (
        "Mountain Bastion Durin — an immovable veteran Dwarven shield-lord wearing a horned-crest bronze-and-steel mountain helm "
        "framing a massive snow-white braided beard, stern granite-hard gaze, and towering layered interlocking stone-and-iron pauldrons",
        "solid front-three-quarter portrait, colossal carved mountain-gate pillars behind",
    ),
    45: (
        "Grand Artificer Kazad — a wise elder Dwarven rune-master with a long intricately knotted silver beard, ornate gilded-bronze "
        "rune-circlet (NO goggles or steampunk tech), keen glowing amber eyes, and masterwork rune-inscribed copper-and-steel robes and pauldrons",
        "thoughtful three-quarter portrait, warm lantern-lit subterranean rune-vault behind",
    ),
    46: (
        "Siege-Tactician Borin — a grizzled stocky Dwarven battle-captain with an iron-braided black beard, scarred cheek, heavy "
        "riveted steel-and-bronze dome helm, thick mountain-ram fur cloak, and a carved stone war-horn strapped across his armored chest",
        "commanding three-quarter portrait, torchlit dwarven fortress bridge behind",
    ),

    # ---------------- GIANTS (47-52) ----------------
    47: (
        "Volcanic Titan Surtr — a colossal primordial Fire-Giant with craggy blackened-basalt stone flesh split by glowing molten-magma "
        "veins, a jagged crown of volcanic rock ridges, blazing furnace-orange eyes, and massive lava-crusted shoulders radiating heat",
        "monumental low-angle portrait, ash-filled volcanic caldera glow behind",
    ),
    48: (
        "Meteor Hurler Goliath — an ancient Star-Stone Giant with pitted dark meteorite-iron skin, glowing amber-bronze mineral "
        "fissures across a massive square-jawed stone face, fiery orange-gold eyes, and rough boulder-like armored shoulders",
        "imposing angled three-quarter portrait, dramatic meteor-streaked mountain sky behind",
    ),
    49: (
        "Basalt Matriarch Skaya — an ancient monumental female Stone-Giant matriarch sculpted from dark hexagonal basalt and veined "
        "with glowing turquoise-amber quartz crystals, serene solemn monolithic features, and a towering natural rock-spire crown",
        "majestic symmetrical front-three-quarter portrait, misty ancient megalith canyon behind",
    ),
    50: (
        "Pillar of Earth Atlas — a primordial Earth-Giant colossus with weathered mossy-granite skin, a beard of hanging stalactite "
        "stone and braided roots, deep glowing emerald-amber eyes, and colossal temple-pillar stone shoulders",
        "towering upward-looking portrait, sun-dappled ancient cliffside sanctuary behind",
    ),
    51: (
        "Crag Titan Kronos — a fierce jagged Mountain-Giant warlord with fractured slate-grey rocky skin, glowing golden-bronze fissure "
        "eyes, a massive rune-carved copper jaw-plate, and craggy snow-dusted granite shoulders",
        "ferocious low-angle three-quarter portrait, stormy high-altitude mountain peaks behind",
    ),
    52: (
        "Tomb Colossus Obsidian — an ancient dark Obsidian-Giant sentinel with glossy fractured volcanic-glass skin, glowing pale-gold "
        "carved runes across its impassive monolithic visage, hollow luminous amber eyes, and weathered dark-copper temple shoulder-plates",
        "ominous straight-on portrait, shadowy subterranean monolithic crypt behind",
    ),

    # ---------------- ELVES (53-58) ----------------
    53: (
        "Rootwarden Sylvandor — a noble mature adult male High-Elf woodland lord with distinct long pointed ears, serene timeless "
        "features, silver-green eyes, long dark-auburn hair woven with living oak leaves, and sculpted bronze-and-living-bark mantle",
        "dignified three-quarter portrait, sun-filtered ancient emerald forest canopy behind",
    ),
    54: (
        "Spring Priestess Ariadne — a graceful mature adult Elven princess-priestess with long pointed ears, luminous fair skin, "
        "gentle glowing emerald eyes, flowing golden-blonde hair crowned with a silver-leaf blossom circlet, and ivory-and-sage silken robes",
        "radiant soft-lit three-quarter portrait, sunlit woodland sacred spring behind",
    ),
    55: (
        "Mirage Weaver Thalassia — an enigmatic mature adult Elven illusion-noblewoman with long pointed ears, pale moonlit skin, "
        "glowing silver-violet eyes, cascading midnight-blue hair beneath a crescent silver filigree diadem, and shimmering mist-woven robes",
        "alluring over-the-shoulder three-quarter gaze, moonlit silver-birch mist behind",
    ),
    56: (
        "Grove Sovereign Sylvina — a regal mature adult Elven forest queen with long pointed ears, noble classic oil-painted beauty, "
        "piercing amber-green eyes, an intricate crown of woven silver antlers and emerald leaves, and royal forest-green velvet mantle",
        "commanding upright three-quarter portrait, twilight ancient heartwood grove behind",
    ),
    57: (
        "Moonbow Elara — a keen mature adult Elven huntress-princess with long pointed ears, focused glowing silver-blue eyes, "
        "braided silver-white hair, sleek moon-silver leather and leaf-scale shoulder armor, and the curved tip of a glowing silver bow behind her",
        "sharp alert three-quarter profile, crescent-moonlit pine forest behind",
    ),
    58: (
        "Star-Archon Elaron — an ancient high-born male Star-Elf archon with long pointed ears, luminous pale-gold eyes, long flowing "
        "platinum hair, a delicate celestial silver crown, and deep midnight-indigo and gold embroidered astral court vestments",
        "serene elevated three-quarter portrait, starlit elven marble spire behind",
    ),

    # ---------------- BEASTS (59-64) ----------------
    59: (
        "Clawmother Ravika — a fierce fantasy-transformed Dire-Tigress Beast matriarch with sabre-fangs, glowing amber predatory eyes, "
        "bone-plated ridged brow, thick striped russet-and-ebony mane, and primal carved-ivory bone talismans around her massive shoulders",
        "ferocious snarling three-quarter portrait, misty twilight primal jungle behind",
    ),
    60: (
        "Sacred Stag Cernus — a majestic fantasy-transformed Primal Stag-Lord with towering branching obsidian-and-gold antlers "
        "glowing softly with warm ember-light, noble lupine-cervid dark-fantasy visage, blazing golden eyes, and thick moss-and-fur mane",
        "regal slightly-low three-quarter portrait, golden-lit ancient sacred forest behind",
    ),
    61: (
        "Ashmane Fenrir — a terrifying fantasy-transformed Dire-Wolf alpha with ash-grey and charred-black bristling fur, glowing "
        "crimson-amber wolf eyes, jagged bone-ridged muzzle with bared fangs, and battle-scarred iron-linked primal collar",
        "predatory lunging three-quarter bust, smoky frost-and-ember mountain ridge behind",
    ),
    62: (
        "Fang-Lord Veprix — a lethal fantasy-transformed Horned Panther-Wyrm alpha with sleek obsidian scaled fur, double rows of "
        "ivory fangs, glowing venomous-amber slit eyes, swept bone-spurs along its cheekbones, and tribal bronze-claw neck-trophies",
        "stalking low-angled three-quarter portrait, shadowy rocky canyon den behind",
    ),
    63: (
        "Pack Alpha Ragar — a massive fantasy-transformed War-Lion Beast-King with a towering dark-bronze mane braided with bone "
        "charms, fierce glowing golden eyes, scarred ridged snout, heavy curved horn-like brow crests, and weathered leather-and-bone shoulder armor",
        "dominant roaring three-quarter portrait, sunlit windswept savanna crags behind",
    ),
    64: (
        "Denmother Kira — a formidable fantasy-transformed Great-Bear Beast matriarch with thick silver-tipped charcoal fur, glowing "
        "emerald-amber eyes, rune-scarred bone brow-plates, fierce protective snarl, and ancient primal stone totems braided into her ruff",
        "protective sturdy front-three-quarter portrait, snowy pine-mountain cave mouth behind",
    ),

    # ---------------- INSECTS (65-70) ----------------
    65: (
        "Mantis Queen Zerilla — a regal fantasy-transformed Orchid-Mantis Insect sovereign with sculpted dark-emerald and obsidian "
        "chitin plates, glowing golden-green faceted eyes, delicate swept antennae-crest, sharp serrated mandibles, and folded bladed forelimbs",
        "poised predatory three-quarter portrait, dim emerald-lit ancient hive-canopy behind",
    ),
    66: (
        "Venomtail Skorpion — a deadly fantasy-transformed Armored Scorpion-Lord with glossy obsidian-and-crimson chitin carapace, "
        "clusters of glowing acid-green eyes, heavy serrated pincer-mandibles, and a curved venomous stinger-crest arching behind his head",
        "menacing low-angle three-quarter portrait, dark desert basalt canyon behind",
    ),
    67: (
        "Chameleon Mimic Chimera — an uncanny fantasy-transformed Iridescent Stick-Mantis & Beetle sovereign with shifting teal-gold "
        "opalescent chitin armor, swirling hypnotic amber-green compound eyes, fanned crown-crest ridges, and translucent veined wing-cases",
        "eerie tilted three-quarter portrait, bioluminescent fungal cavern behind",
    ),
    68: (
        "Hive Emperor Chitinus — a monumental fantasy-transformed Horned Rhinoceros-Beetle emperor with massive gleaming dark-bronze "
        "and ebony carapace plates, a towering forked royal cephalic horn, blazing amber faceted eyes, and jagged armored carapace-pauldrons",
        "imperious low-angle front-three-quarter portrait, towering subterranean amber-hive arches behind",
    ),
    69: (
        "Swarm Queen Vespa — a fierce fantasy-transformed Royal Hornet-Queen with sleek black-and-burnished-gold segmented chitin, "
        "luminous amber-gold compound eyes, sweeping golden antennae, razor mandibles, and translucent veined amber wings framing her shoulders",
        "commanding angled three-quarter portrait, warm glowing honeycomb cathedral behind",
    ),
    70: (
        "Crypt Scarab Khepri — an ancient fantasy-transformed Tomb-Beetle sovereign with weathered dark-obsidian and pale-teal "
        "chitin armor (ZERO Pharaonic or Egyptian symbols), glowing spectral-teal compound eyes, twin curved horned mandibles, and rune-etched carapace",
        "solemn ominous front-three-quarter portrait, misty subterranean stone-crypt behind",
    ),
}

# 20 Named Commander Avatar Portraits (2 per tribe -> leader_<tribe>_<role>.png)
LEADERS_20_NAMED = [
    ("AV01", "leader_celestials_priestess.png", "Celestials", "High Priestess of Dawn",
     "a radiant mature adult Celestial High-Priestess with luminous alabaster skin, glowing golden eyes, braided ivory hair beneath a delicate feathered gold tiara, soft white-gold wings behind her shoulders, and flowing ivory-and-gold ceremonial robes",
     "serene soft-lit three-quarter portrait, sunlit marble sanctuary behind"),
    ("AV02", "leader_celestials_seraph.png", "Celestials", "Vanguard Seraph Commander",
     "a noble armored Celestial Seraph commander with glowing sunlit eyes beneath an open winged golden-silver coronet-helm, sculpted white-gold breastplate, and grand luminous feathered wings framed neatly inside the circle",
     "heroic upright three-quarter portrait, bright golden cloud-citadel behind"),

    ("AV03", "leader_demons_baroness.png", "Demons", "Infernal Baroness",
     "a commanding mature adult Demoness Baroness with pale smoky-crimson skin, sweeping obsidian curved horns, glowing amber slit eyes, dark-iron gothic collar armor, and tattered crimson-black court mantle",
     "imperious angled three-quarter portrait, ember-lit obsidian hall behind"),
    ("AV04", "leader_demons_lord.png", "Demons", "Abyssal Demon Lord",
     "a terrifying horned Abyssal Demon Lord with volcanic blackened-crimson skin, massive jagged obsidian horns, blazing furnace-orange eyes, fanged snarl, and charred dark-bronze warlord pauldrons",
     "menacing low-angle three-quarter portrait, smoky hellfire chasm behind"),

    ("AV05", "leader_ghosts_archlich.png", "Ghosts", "Sovereign Archlich",
     "an ancient skeletal Ghost Archlich with weathered ivory skull, intense cold teal soul-fire eyes, tarnished silver spiky crown, and decayed dark-indigo funerary mantle wreathed in pale ectoplasmic mist",
     "ominous low-angle three-quarter portrait, cold moonlit crypt behind"),
    ("AV06", "leader_ghosts_queen.png", "Ghosts", "Phantom Queen",
     "a haunting mature adult Ghostly Queen with translucent pale silver-white skin, hollow luminous pale-cyan eyes, floating ethereal hair beneath a cracked silver coronet, and drifting spectral veil",
     "graceful melancholic three-quarter portrait, misty nocturnal tomb-garden behind"),

    ("AV07", "leader_mages_archmagus.png", "Mages", "Grand Archmagus",
     "a revered elder Archmage in deep indigo-and-silver rune-woven robes, shadowed hood revealing glowing sapphire eyes and a neat silver beard, ornate silver astrolabe collar, and subtle orbiting blue arcane runes",
     "authoritative three-quarter portrait, starlit wizard tower archive behind"),
    ("AV08", "leader_mages_voidseer.png", "Mages", "Astral Voidseer",
     "a mysterious mature adult female Voidseer Mage wearing a deep midnight hood and silver-etched arcane brow-veil over glowing starlight-cyan eyes, dark velvet astral robes, and shimmering cosmic dust around her shoulders",
     "enigmatic angled three-quarter portrait, deep starlit astral dome behind"),

    ("AV09", "leader_warriors_maiden.png", "Warriors", "Vanguard Shieldmaiden",
     "a battle-tested mature adult female Warrior Shieldmaiden with braided dark-blonde hair, resolute weathered expression, subtle cheek scar, engraved dark-steel and antique-gold plate armor, and a fur-trimmed cobalt war-cloak",
     "steadfast heroic three-quarter portrait, dramatic overcast fortress wall behind"),
    ("AV10", "leader_warriors_marshal.png", "Warriors", "Iron War-Marshal",
     "a grizzled veteran male Warrior Marshal with iron-gray beard, stern scarred brow, heavy riveted gunmetal-steel breastplate and pauldrons, and a weathered dark-crimson commander cloak clasped in bronze",
     "commanding low-angle three-quarter portrait, torchlit stone war-camp behind"),

    ("AV11", "leader_dwarves_forgeking.png", "Dwarves", "High Forgeking",
     "a regal stocky Dwarven Forgeking with a massive braided chestnut-and-silver beard clasped in gold rune-bands, heavy forged iron-and-gold mountain crown, keen amber eyes, and thick hammered bronze-steel royal plate",
     "dignified front-three-quarter portrait, glowing mountain forge-hall behind"),
    ("AV12", "leader_dwarves_runesmith.png", "Dwarves", "Master Runesmith",
     "a seasoned stocky Dwarven Master-Runesmith with braided iron-gray beard, heavy bronze-trimmed open helm, glowing amber forge-light reflecting off rune-inscribed steel pauldrons, and thick leather-and-iron smith apron",
     "focused three-quarter portrait, warm glowing subterranean rune-smithy behind"),

    ("AV13", "leader_giants_matriarch.png", "Giants", "Stone Matriarch",
     "a monumental ancient female Stone-Giant Matriarch with weathered dark-granite skin veined with glowing pale-gold quartz lines, solemn carved monolithic features, and a natural basalt-crystal crest",
     "majestic upright three-quarter portrait, misty ancient megalith ridge behind"),
    ("AV14", "leader_giants_titan.png", "Giants", "Colossal Mountain Titan",
     "a towering primordial Mountain-Giant Titan with craggy volcanic-basalt skin split by glowing molten-amber cracks, fierce burning bronze eyes, and massive boulder-carved shoulders",
     "imposing low-angle three-quarter portrait, stormy volcanic peak behind"),

    ("AV15", "leader_elves_archer.png", "Elves", "Silverleaf Master-Archer",
     "a graceful mature adult Elven Master-Archer with distinct long pointed ears, keen glowing emerald-silver eyes, braided auburn-blonde hair, sleek forest-green and silver-leaf leather armor, and a curved bow-tip behind her shoulder",
     "alert angled three-quarter portrait, moonlit ancient woodland behind"),
    ("AV16", "leader_elves_elder.png", "Elves", "High Woodland Elder",
     "a timeless mature adult male Elven High-Elder with long pointed ears, serene wise features, flowing silver-white hair beneath a delicate silver-branch circlet, luminous golden-green eyes, and deep emerald-and-gold court robes",
     "composed regal three-quarter portrait, sun-dappled elven marble grove behind"),

    ("AV17", "leader_beasts_fenrir.png", "Beasts", "Alpha Dire-Wolf Fenrir",
     "a fierce fantasy-transformed Dire-Wolf Alpha with thick bristling charcoal-and-silver mane, glowing amber predatory eyes, bone-ridged muzzle with sharp fangs, and primal bronze-and-bone war-trophies",
     "ferocious angled three-quarter portrait, misty pine-mountain twilight behind"),
    ("AV18", "leader_beasts_huntress.png", "Beasts", "Primal Lioness Huntress",
     "a deadly fantasy-transformed Primal Lioness-Panther matriarch with sleek dark-russet fur, fierce glowing golden eyes, swept bone brow-spurs, sabre-fangs, and carved ivory primal neck-adornments",
     "predatory poised three-quarter portrait, golden twilight savanna crags behind"),

    ("AV19", "leader_insects_emperor.png", "Insects", "Chitin Hive Emperor",
     "a towering fantasy-transformed Armored Beetle-Emperor with gleaming obsidian-and-bronze carapace plates, imposing forked royal horn, glowing amber compound eyes, and serrated armored mandibles",
     "commanding low-angle three-quarter portrait, glowing amber-hive vault behind"),
    ("AV20", "leader_insects_queen.png", "Insects", "Swarm Mantis Queen",
     "a regal fantasy-transformed Royal Mantis-Queen with sculpted iridescent dark-gold and emerald chitin armor, glowing luminous amber-green compound eyes, sweeping antennae crest, and delicate translucent veined wings behind her",
     "poised imperious three-quarter portrait, dimly lit ancient hive-sanctum behind"),
]


def build_prompt(tribe: str, subject_desc: str, pose_bg: str) -> str:
    rim = TRIBE_RIM[tribe]
    return (
        f"A classic late-90s PC dark-fantasy oil painting circular medallion portrait (STRICT 1:1 square, 1024x1024) "
        f"of {subject_desc}.\n"
        f"Framing & Unified Thin Circular Rim (MANDATORY): Centered perfectly circular medallion filling exactly 90% of the square canvas diameter, "
        f"enclosed inside a {rim} (strictly thin 3-4% rim width, perfectly smooth clean circular outer edge with ZERO protruding spikes, bolts, chains, "
        f"or wings extending outside the circle). Everything outside the thin circular rim is 100% solid pure white (#FFFFFF) clean background "
        f"for seamless dual mounting on both the Commander Spirit card and the circular battlefield medallion slot.\n"
        f"Pose & Atmosphere: {pose_bg}, head-and-shoulders heroic portrait filling 80% of the inner circle with vivid focal clarity.\n"
        f"Rendering: Classic late-90s dark-fantasy masterwork oil painting (Astral Masters, Heroes of Might and Magic III, classic 1999 MTG art), "
        f"rich tactile brushstrokes, dramatic chiaroscuro lighting, 100% authentic {tribe} tribe anatomy.\n"
        f"Exclusions: NO thick chunky frames, NO jagged spikes or ornaments outside the circle, NO children or young teens (strictly mature adult), "
        f"NO cartoon, NO anime, NO glossy 3D plastic CGI, NO modernity or steampunk/industrial tech (NO goggles/gears), "
        f"NO Pharaonic/Egyptian or real-world symbols, NO text, letters, numbers, or watermarks."
    )


def main():
    with open(SRC_JSON, encoding="utf-8") as f:
        data = json.load(f)
    json_leaders = {c["id"]: c for c in data["cards"] if c.get("cardType") == 3}
    assert len(json_leaders) == 60, f"Expected 60 leader cards in JSON, got {len(json_leaders)}"

    rows = []
    tribe_counts = {}

    # 1) 60 Numbered Commander Spirit Cards (11..70)
    for cid in range(11, 71):
        c = json_leaders[cid]
        tribe = c.get("tribe", "")
        assert cid in LEADERS_60, f"Missing leader prompt for ID {cid}"
        subj, pose_bg = LEADERS_60[cid]
        prompt = build_prompt(tribe, subj, pose_bg)
        tribe_counts[tribe] = tribe_counts.get(tribe, 0) + 1
        rows.append({
            "id": cid,
            "filename": f"{cid}.png",
            "group": "Commander Spirit Card (11-70)",
            "tribe": tribe,
            "playstyle": c.get("playstyle", ""),
            "name": c["name"],
            "blessing": c["description"],
            "subject": subj,
            "prompt": prompt,
        })

    # 2) 20 Named Commander Avatar Portraits
    for av_id, fname, tribe, role_name, subj, pose_bg in LEADERS_20_NAMED:
        prompt = build_prompt(tribe, subj, pose_bg)
        tribe_counts[tribe] = tribe_counts.get(tribe, 0) + 1
        rows.append({
            "id": av_id,
            "filename": fname,
            "group": "Commander Avatar Portrait (Named)",
            "tribe": tribe,
            "playstyle": "Tribe Avatar",
            "name": role_name,
            "blessing": f"Battlefield & Deck Commander Portrait ({tribe})",
            "subject": subj,
            "prompt": prompt,
        })

    # Strict audit
    assert len(rows) == 80, f"Expected 80 leaders, got {len(rows)}"
    assert len({r["filename"] for r in rows}) == 80, "Duplicate filenames!"
    assert len({r["subject"] for r in rows}) == 80, "Duplicate subject descriptions!"
    assert len({r["prompt"] for r in rows}) == 80, "Duplicate full prompts!"
    assert all(cnt == 8 for cnt in tribe_counts.values()) and len(tribe_counts) == 10, f"Expected 8 per 10 tribes, got {tribe_counts}"

    # Verify 2 Black-skinned Warrior leaders exist
    black_warriors = [r["id"] for r in rows if r["tribe"] == "Warriors" and "black-skinned" in r["subject"].lower()]
    assert len(black_warriors) == 2, f"Expected 2 Black-skinned Warrior leaders, found {black_warriors}"

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "80 Unified Leader Medallions"
    headers = [
        "ID", "Filename", "Type", "Category", "Tribe", "Playstyle",
        "Leader Name", "Blessing / Role", "Final Art Prompt",
    ]
    ws.append(headers)

    hdr_fill = PatternFill("solid", fgColor="1E293B")
    hdr_font = Font(bold=True, color="FDE68A", size=11)
    for col in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col)
        cell.fill = hdr_fill
        cell.font = hdr_font
        cell.alignment = Alignment(horizontal="center", vertical="center")

    tribe_fills = {
        "Celestials": PatternFill("solid", fgColor="FEF9E7"),
        "Demons": PatternFill("solid", fgColor="FDEDEC"),
        "Ghosts": PatternFill("solid", fgColor="EBF5FB"),
        "Mages": PatternFill("solid", fgColor="EEF2FF"),
        "Warriors": PatternFill("solid", fgColor="F2F4F4"),
        "Dwarves": PatternFill("solid", fgColor="FEF5E7"),
        "Giants": PatternFill("solid", fgColor="F5EEF8"),
        "Elves": PatternFill("solid", fgColor="EAFAF1"),
        "Beasts": PatternFill("solid", fgColor="FDF2E9"),
        "Insects": PatternFill("solid", fgColor="F4F6E8"),
    }

    for r in rows:
        ws.append([
            r["id"],
            r["filename"],
            "Leader",
            r["group"],
            r["tribe"],
            r["playstyle"],
            r["name"],
            r["blessing"],
            r["prompt"],
        ])
        row_idx = ws.max_row
        fill = tribe_fills.get(r["tribe"])
        if fill:
            ws.cell(row=row_idx, column=5).fill = fill

    widths = [8, 30, 9, 28, 13, 13, 26, 48, 112]
    for col_idx, w in enumerate(widths, 1):
        ws.column_dimensions[openpyxl.utils.get_column_letter(col_idx)].width = w

    for row in ws.iter_rows(min_row=2, max_row=ws.max_row):
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)

    ws.freeze_panes = "A2"
    wb.save(OUT_XLSX)
    print(f"SUCCESS: Generated 80 100%-UNIQUE Unified Leader prompts -> {OUT_XLSX}")
    print("Tribe distribution:", tribe_counts)
    print("Black-skinned Warrior leaders:", black_warriors)


if __name__ == "__main__":
    main()
