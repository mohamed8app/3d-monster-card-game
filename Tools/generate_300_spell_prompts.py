#!/usr/bin/env python3
"""
Generates d:\\deck game\\Spell_Redesign_300_Prompts.xlsx for ALL 300 Spell cards (IDs 171-470)
with 300 100%-UNIQUE bespoke antique dip-pen grimoire visual motifs directly depicting each
card's exact skill description.

Strictly adheres to:
- Docs/ART_STYLE_GUIDE.md (Section 5A & Section 7 Spell Master Template)
- UnityGame/Assets/Scripts/Utils/MonsterArtLoader.cs (GetSpellScrollCategory 4-scroll sync)
- Card_Art_Assistant/card_art_assistant.py (compatible Excel columns & path)
"""
import json
import os
import re
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment

ROOT = r"d:\deck game"
SRC_JSON = os.path.join(ROOT, "UnityGame", "Assets", "Resources", "cards_10000.json")
OUT_XLSX = os.path.join(ROOT, "Spell_Redesign_300_Prompts.xlsx")

# Exact 4-Scroll Parchment & Ink specs matching StreamingAssets/card_scroll_spell_{attack,curse,buff,utility}.png
PAPER_SPEC = {
    "Attack": (
        "#E7CA97",
        "warm tan antique parchment (#E7CA97)",
        "dark sepia-charcoal dip-pen ink and fine crosshatching",
    ),
    "Curse": (
        "#5C5756",
        "dark charcoal-ash weathered parchment (#5C5756)",
        "high-contrast bright bone-ivory and silver etched ink lines (NEVER dark black ink on dark paper)",
    ),
    "Buff": (
        "#E0E3CD",
        "pale ivory-sage parchment (#E0E3CD)",
        "dark antique bronze dip-pen ink and fine crosshatching",
    ),
    "Utility": (
        "#D4DDE4",
        "pale silvered astral-blue parchment (#D4DDE4)",
        "deep indigo-charcoal dip-pen ink and crisp geometric linework",
    ),
}

# Exact sync with MonsterArtLoader.cs GetSpellScrollCategory()
ATTACK_KINDS = {
    "dmg_single", "aoe_enemy", "dmg_leader", "cleave_enemy", "execute_enemy",
    "def_slam", "detonate_dots", "random_bolts", "solar_sacrifice", "swarm_bite",
    "barrier_breaker", "board_wipe", "forced_duel", "giant_slayer", "grave_detonate",
    "hero_sacrifice", "mercy_execute", "self_oblivion", "shared_pain",
}
CURSE_KINDS = {
    "recall_spell", "mind_control", "melt_enemy_def", "pull_hook_spell", "drain_enemy_mana",
    "reduce_enemy_max_mana", "deck_burn_spell", "shifting_curse", "spy_plant_spell", "polymorph",
    "hand_discard_spell", "counter_betrayal", "counter_stand_alone", "counter_oblivion",
    "counter_exorcism", "swap_atk_enemy", "body_swap", "cursed_mirror", "death_prophecy",
    "delayed_vengeance", "disarm_enemy", "double_dot", "double_punish", "fate_link",
    "forbidden_slot", "gravity_shift", "halve_enemy_atk", "hand_tax_dmg", "mana_burn",
    "memory_lock", "plague_spread", "puppet_rebel", "purge_enemy_buffs", "reset_stats",
    "skill_tax", "slot_trap", "vengeful_curse",
}
BUFF_KINDS = {
    "buff_ally", "aoe_ally", "heal_leader", "double_skill_1t",
    "grant_double_strike", "boost_skills", "stat_flip", "time_rewind",
    "battle_legacy", "double_atk_1t", "elixir_immortality", "equalize_def",
    "glass_or_iron", "justice_mirror", "martyr_shield", "shadow_split",
    "spawn_tokens", "temp_evolve_hand",
}

TIER_SCALE = {
    1: "Tier 1 Basic Grimoire Craft — clean, focused single arcane motif with crisp apprentice inkwork and restrained luminous accent",
    2: "Tier 2 Field Specialist Craft — sharper geometric precision, layered crosshatching, and distinct magical radiance",
    3: "Tier 3 Veteran Arcana Craft — dynamic energy arcs, intricate runic rings, and commanding visual weight",
    4: "Tier 4 Elite Manuscript Craft — richly detailed focal relic with multi-layered arcane sigils and dramatic luminous interplay",
    5: "Tier 5 Rare Masterwork Craft — grand high-sorcery composition, ornate astronomical marginalia, and intense focused luminescence",
    6: "Tier 6 Ancient Sovereign Craft — monumental mythic aura radiating across elaborate concentric seal arrays and fine gold-etched linework",
    7: "Tier 7 Iconic Legendary Grimoire Masterwork — awe-inspiring supreme arcane centerpiece with breathtakingly intricate celestial-runic craftsmanship",
}

SIGIL_FRAMES = [
    "concentric octagonal astrolabe rings with fine compass ticks and non-readable ancient runic marginalia",
    "interlocking double diamond seal geometry with celestial corner nodes and etched arcane glyphs",
    "triple-ringed alchemical planetary orbit arcs with delicate crosshatched grimoire annotations",
    "hexagonal arcane lattice rings with symmetrical corner sigil knots and ancient rune bands",
    "crescent lunar-phase wheel with radiating meridian hairlines and fine dotted astronomical rings",
    "triangular triad seal geometry with balanced counterweight circles and flowing marginalia flourishes",
    "ornate Gothic rose-window tracery ring with fine stippled arcane arcs and unreadable elder runes",
    "twin vertical rune-pillar filigree bands framing a central circular astrolabe seal",
    "spiraling golden-ratio vortex rings with delicate geometric compass dividers in the corners",
    "eight-pointed star-compass mandala with needle-fine celestial degree ticks and ancient rune rings",
    "overlapping twin armillary sphere arcs with fine cartographic corner stars and elder script strokes",
    "cathedral lancet arch geometry enclosing concentric circular rune seals and stippled alchemical nodes",
]

# 300 100%-UNIQUE bespoke (glow, central_motif) directly depicting each card's EXACT skill description.
# Color-locked strictly to ART_STYLE_GUIDE.md:
#   - Curse: amethyst-violet & ghostly silver ONLY (NO crimson/red/orange)
#   - Buff: warm solar gold & pure emerald green ONLY (NO crimson/red/violet/purple)
#   - Utility: ethereal astral-cyan, sapphire & polished silver ONLY (NO crimson/red/orange)
#   - Attack: theme-matched glow (Frost=glacial ice-blue, Poison/Acid=toxic acid-green,
#     Earth/DEF-slam/Quake=molten bronze-amber, Arcane/Lightning/Silence/Magic=electric sapphire-starlight,
#     Reaper/Grave=spectral teal-silver, Pyro/Bleed/Execute/Blood=crimson-ember)
BESPOKE_300 = {
    # ===================== ALPHA (171-200) =====================
    171: ("glacial ice-blue and frost-silver luminous glow", "a jagged hexagonal frost crystal encasing a trapped horned monster silhouette in solid ice"),
    172: ("warm solar gold and pure emerald-green luminous glow", "two radiant gilded palms mending a cracked stone heater-shield with glowing emerald seams"),
    173: ("electric sapphire-blue and starlight-silver luminous glow", "a swirling ribbon of liquid quicksilver coiling tightly around a sealed brass spell-bell to mute its chime"),
    174: ("amethyst-violet and ghostly silver luminous glow", "a heavy iron rune-padlock clamping shut two glowing mana-crystal conduits inside a dark cage"),
    175: ("soft warm gold and pale emerald luminous glow", "a tranquil olive-branch wreath resting gently over a polished round buckler radiating protective light"),
    176: ("pure emerald-green and warm solar-gold luminous glow", "twin purifying sparks of bright gold light washing dark thorny soot off two side-by-side shields"),
    177: ("molten bronze-amber and steel-gold luminous glow", "two armored gauntlets gripping crossed broadswords locked hilt-to-hilt in a forced head-on duel"),
    178: ("amethyst-violet and ghostly silver luminous glow", "a spiraling dark gravitational vortex pulling three scattered enemy battle-standards inward toward the center lane"),
    179: ("warm solar-gold and soft emerald luminous glow", "a delicate silver ewer pouring luminous emerald restorative dew onto a weathered breastplate"),
    180: ("pure emerald-green and radiant gold luminous glow", "a pristine crystalline dome encircling a knight's helm while dissolving dark miasma tendrils outside its rim"),
    181: ("warm dawn-gold and bright emerald luminous glow", "rising sunbeams cresting over a towering kite shield, forging bright golden reinforcement plates across its face"),
    182: ("amethyst-violet and pale silver luminous glow", "an antique skeletal balance scale weighing down an open enemy spellbook with heavy chained iron tax weights"),
    183: ("ethereal astral-cyan and polished silver luminous glow", "an ornate oval tomb-mirror projecting a lunging ghostly warrior apparition forward out of grave mist"),
    184: ("bright sapphire-cyan and polished silver luminous glow", "twin resonant silver tuning forks emitting overlapping double concentric spell-echo shockwaves"),
    185: ("radiant emerald-green and warm gold luminous glow", "a gentle downpour of luminous golden-emerald raindrops washing dark blight off an entire row of allied shields"),
    186: ("warm solar-gold and deep emerald luminous glow", "a gilded chalice tethered by a glowing emerald lifeline conduit to a fortified guardian shield"),
    187: ("amethyst-violet and ghostly silver luminous glow", "a spectral retribution dagger hovering behind a marked ally's shield, aimed back at any striking foe"),
    188: ("blazing solar-gold and luminous emerald luminous glow", "a grand royal crown bathed in a cascading pillar of warm golden healing light from above"),
    189: ("crimson-ember and scarlet luminous glow", "a sweeping wave of barbed razor-thorns slicing simultaneously across an entire row of enemy silhouettes"),
    190: ("bright emerald-green and warm gold luminous glow", "pulsing golden roots of vitality surging upward through a full line of battered allied armor crests"),
    191: ("warm amber-gold and emerald luminous glow", "a crossed sword and shield forged together inside a glowing emerald-gold fortification crest"),
    192: ("electric sapphire-blue and starlight-silver luminous glow", "a sweeping horizontal veil of glowing silver rune-chains clamping shut the mouths of an entire enemy row"),
    193: ("radiant gold and rich emerald luminous glow", "heavenly pillars of emerald-gold light permanently crystallizing towering diamond-hard armor over all allied shields"),
    194: ("crimson-ember and searing gold luminous glow", "a focused crimson energy lance piercing straight past frontline silhouettes into a distant crowned throne"),
    195: ("pure emerald-green and soft gold luminous glow", "a sacred censer wafting luminous emerald purification mist that strips dark shackles from a single armored figure"),
    196: ("warm solar-gold and serene emerald luminous glow", "a golden ceremonial scale pouring radiant healing light directly into a fractured commander's medallion"),
    197: ("ethereal astral-cyan and starlight-silver luminous glow", "a cracked stone crypt archway bursting open as a mighty revived champion rises back onto the battlefield"),
    198: ("warm gold and vibrant emerald luminous glow", "an ancient fortified stone bastion wall rapidly rebuilding its shattered battlements in swirling golden-emerald sand"),
    199: ("bright solar-gold and pure emerald luminous glow", "twin ornate garden-gate portals opening side by side to birth two armored emerald-gold sentinel crests"),
    200: ("spectral teal and cold silver luminous glow", "a vast sweeping crescent reaper-scythe harvesting fragile cracked shields across the entire battlefield into ash"),

    # ===================== SPARTA (201-230) =====================
    201: ("crimson-ember and bronze luminous glow", "a barbed iron war-javelin hurtling straight through storm clouds to strike a distant commander's crest"),
    202: ("ethereal astral-cyan and polished silver luminous glow", "a luminous silver arcane quill lifting a single glowing rune-card cleanly out of a leather-bound deck stack"),
    203: ("electric sapphire-blue and starlight-silver luminous glow", "a concentrated spear of crackling sapphire magic shattering a single target's crystalline ward"),
    204: ("spectral teal and pale silver luminous glow", "a chilling wisp of hollow spectral mist coiling around a heavy war-axe, rusting and dulling its blade"),
    205: ("molten bronze-amber and crimson-ember luminous glow", "a sharp bronze bodkin arrow piercing cleanly through a royal war-banner's central emblem"),
    206: ("glacial ice-blue and frost-silver luminous glow", "a long frost-forged silver needle pinning a roaring beast's shadow jaw tightly shut with ice seals"),
    207: ("amethyst-violet and ghostly silver luminous glow", "an intricate arcane memory-vault mechanism sealed shut by two glowing amethyst keyhole runes"),
    208: ("warm solar-gold and emerald luminous glow", "a fallen knight's glowing golden broadsword transferring its luminous blade-aura directly into a neighboring ally's hilt"),
    209: ("amethyst-violet and ghostly silver luminous glow", "a spectral taloned hand tearing a glowing card out of an enemy hand while hurling a shard at their crown"),
    210: ("ethereal astral-cyan and polished silver luminous glow", "a crystal purification alembic distilling dark status-thorns off an ally into bright swirling blue mana droplets"),
    211: ("amethyst-violet and ghostly silver luminous glow", "a coiled amethyst vortex lasso yanking a small enemy beast silhouette backward into a floating card outline"),
    212: ("blazing crimson-ember and molten orange luminous glow", "a fierce diagonal barrage of jagged flaming meteors plunging downward onto an entire row of enemy foes"),
    213: ("amethyst-violet and ghostly silver luminous glow", "a sacrificial silver chalice spilling dark essence to shatter an ornate floating covenant tablet and spirit halo"),
    214: ("amethyst-violet and ghostly silver luminous glow", "two heavy spectral rune-chains binding an allied helm and an opposing beast skull in mutual doom"),
    215: ("ethereal astral-cyan and polished silver luminous glow", "a cracked crystalline contagion vial leaking glowing cyan-silver arcane tendrils that leap between adjacent attackers"),
    216: ("warm solar-gold and pure emerald luminous glow", "twin vanguard spears crossed before two gleaming shields bathed in shared golden-emerald battle light"),
    217: ("bright solar-gold and emerald luminous glow", "a radiant golden chrysalis splitting open around a small warrior to project a towering titan's armored silhouette"),
    218: ("amethyst-violet and ghostly silver luminous glow", "a sweeping silver-violet shockwave stripping glowing crowns, shields, and aura rings off an entire enemy row"),
    219: ("amethyst-violet and ghostly silver luminous glow", "heavy crossed iron-silver silence chains locking both an enemy spirit medallion and covenant altar completely mute"),
    220: ("pure emerald-green and warm solar-gold luminous glow", "a vast domed sanctuary bell projecting a serene golden-emerald protective canopy over an entire allied formation"),
    221: ("electric sapphire-blue and starlight-silver luminous glow", "a coiled whip of crackling sapphire lightning lashing down onto a single armored enemy target"),
    222: ("amethyst-violet and ghostly silver luminous glow", "a carved marionette crossbeam with taut silver-violet strings forcing an enemy warrior to strike its own neighbor"),
    223: ("electric sapphire-blue and starlight-silver luminous glow", "a wide horizontal crescent arc of crackling sapphire energy cleaving cleanly through three aligned enemy pillars"),
    224: ("amethyst-violet and ghostly silver luminous glow", "twin swirling amethyst banishment portals pulling two enemy battle-silhouettes backward off the board into cards"),
    225: ("molten bronze-amber and steel-gold luminous glow", "a colossal balanced war-hammer slamming into stone to send crushing radial shockwaves across all enemy foes"),
    226: ("spectral teal and piercing silver luminous glow", "a vertical annihilation pillar of cold spectral lightning disintegrating a towering crowned juggernaut through its wards"),
    227: ("amethyst-violet and ghostly silver luminous glow", "a massive rune-carved gavel shattering a suspended enemy covenant stone tablet into drifting silver dust"),
    228: ("ethereal astral-cyan and polished silver luminous glow", "a glowing skeleton-key lantern lifting a fallen armored warrior's card cleanly up from an open stone tomb"),
    229: ("amethyst-violet and ghostly silver luminous glow", "a radiant amethyst banishment seal dissolving an enemy commander's spirit amulet permanently into void smoke"),
    230: ("bright sapphire-cyan and polished silver luminous glow", "a gilded astrolabe telescope drawing the single largest, highest-crowned titan card out of a glowing deck stack"),

    # ===================== PYRO (231-260) =====================
    231: ("crimson-ember and blazing orange luminous glow", "a swirling brand of six ignited fire-sparks searing directly into a single enemy monster's chestplate"),
    232: ("crimson-ember and molten orange luminous glow", "a whistling feathered ember-dart streaking past battlefield shields straight into a distant enemy crown"),
    233: ("crimson-ember and bright orange luminous glow", "a razor-sharp lance of concentrated fiery energy punching cleanly through a single enemy's iron shield"),
    234: ("warm solar-gold and radiant emerald luminous glow", "an ornate faceted crystal phial glowing with a suspended golden phoenix feather hovering above rising embers of rebirth"),
    235: ("crimson-ember and warm orange luminous glow", "a crackling flint-and-tinder spark igniting jagged tongues of flame around a single enemy target"),
    236: ("warm solar-gold and emerald luminous glow", "a charging warrior's broadsword trailing bright golden-emerald speed streaks as it surges forward instantly"),
    237: ("warm solar-gold and pure emerald luminous glow", "a heavily cracked kite shield held steadfast by radiant golden hands refusing to break at its final sliver"),
    238: ("ethereal astral-cyan and polished silver luminous glow", "twin curved cyan-silver exchange arrows orbiting two allied knight crests as they swap battlefield lanes"),
    239: ("blazing crimson-ember and molten gold luminous glow", "a searing volcanic spear piercing straight through a distant royal throne crest in a burst of sparks"),
    240: ("amethyst-violet and ghostly silver luminous glow", "an overflowing arcane tax-cauldron erupting with punitive amethyst sparks as excess enemy cards spill over its rim"),
    241: ("crimson-ember and molten orange luminous glow", "a compact globule of splashing molten magma bursting against a single stone-armored enemy"),
    242: ("ethereal astral-cyan and polished silver luminous glow", "a serene translucent crystalline stasis-cocoon sealing an allied knight safely inside unbreakable cyan light"),
    243: ("amethyst-violet and ghostly silver luminous glow", "a twisted silver-etched mandragora root-totem stripping ornate golden crowns and armor back to bare stone outlines"),
    244: ("blazing crimson-ember and bright orange luminous glow", "a leaping forked firebolt jumping across three adjacent enemy targets in a crackling triangular chain"),
    245: ("amethyst-violet and ghostly silver luminous glow", "cracked unused mana-crystals detonating inward in jagged amethyst lightning toward an enemy commander's crown"),
    246: ("amethyst-violet and ghostly silver luminous glow", "a heavy iron-silver war-mace smashing a wax-sealed enemy covenant tablet cleanly into shattered halves"),
    247: ("blazing crimson-ember and molten gold luminous glow", "a double-edged solar spear plunging into a distant enemy crown while fiery recoil sparks scorch the caster's hilt"),
    248: ("ethereal astral-cyan and polished silver luminous glow", "a translucent spectral hand lifting a glowing mirrored copy of a card straight out of a rival's open grimoire"),
    249: ("blazing crimson-ember and fiery orange luminous glow", "a swirling cyclone of roaring flames engulfing an entire horizontal line of enemy silhouettes"),
    250: ("volcanic crimson-ember and molten orange luminous glow", "a fissured volcanic caldera blasting an upward pillar of magma directly toward a high distant crown"),
    251: ("spectral teal and crimson-ember luminous glow", "a shattered graveyard urn erupting in a chain-reaction volley of fiery bone-sparks toward an enemy crown"),
    252: ("blazing crimson-ember and solar-gold luminous glow", "a heroic warrior's radiant sun-blade shattering itself into a single devastating beam striking a giant foe"),
    253: ("cataclysmic crimson-ember and molten orange luminous glow", "multiple glowing burn-seals across enemy silhouettes converging into a single blinding core chain-detonation"),
    254: ("intense crimson-ember and white-hot orange luminous glow", "a massive branded pillar of searing fire engulfing a single towering enemy titan from head to foot"),
    255: ("volcanic crimson-ember and molten orange luminous glow", "a surging pyroclastic avalanche of glowing magma boulders crashing directly into a fortified enemy throne"),
    256: ("radiant solar-gold and bright emerald luminous glow", "a blazing golden supernova shockwave surging behind an entire allied row, propelling every weapon forward"),
    257: ("ethereal astral-cyan and polished silver luminous glow", "a glowing compass needle pulling one illuminated star-card cleanly out of an open grimoire stack"),
    258: ("blazing crimson-ember and molten orange luminous glow", "a dense diagonal shower of burning meteor-stones raining fire across an entire row of enemy monsters"),
    259: ("apocalyptic crimson-ember and volcanic orange luminous glow", "a colossal sky-splitting ring of fire engulfing the entire enemy battlefield in relentless consuming flames"),
    260: ("blazing crimson-ember and incandescent gold luminous glow", "a falling star-comet of concentrated solar fire descending straight onto an enemy commander's shattered crown"),

    # ===================== VIPER (261-290) =====================
    261: ("toxic acid-green and venomous olive luminous glow", "a slender barbed blowgun dart dripping glowing emerald-acid venom into a single enemy silhouette"),
    262: ("crimson-ember and dark scarlet luminous glow", "a curved serrated assassin's kris carving a deep diagonal crimson slash across a single target"),
    263: ("warm solar-gold and bright emerald luminous glow", "a gilded brush coating the edge of an allied short-sword with gleaming emerald-gold honing oil"),
    264: ("bright emerald-green and warm solar-gold luminous glow", "a thorny briar-rimmed convex shield bouncing jagged incoming strikes straight back toward their source"),
    265: ("ethereal astral-cyan and polished silver luminous glow", "a silver hunting hound's tracking compass guiding a single glowing card smoothly into an open hand"),
    266: ("toxic acid-green and earthy olive luminous glow", "thick gnarled thorny bramble roots erupting from cracked earth to coil tightly around a single beast's legs"),
    267: ("toxic acid-green and venomous lime luminous glow", "a massive curved obsidian serpent-fang striking downward and injecting searing green venom into one target"),
    268: ("crimson-ember and scarlet luminous glow", "twin parallel jagged talon-blades slicing downward in unison, leaving two bright crimson impact gashes"),
    269: ("toxic acid-green and venomous olive luminous glow", "a twisting barbed venom-bolt curving gracefully around frontline shields to strike a distant enemy crown"),
    270: ("toxic acid-green and venomous lime luminous glow", "a wide sweeping crescent wave of corrosive serpent mist washing across an entire row of enemy silhouettes"),
    271: ("crimson-ember and spectral teal luminous glow", "two enemy masks joined by a taut glowing barbed nerve-cord pulsing with synchronized mirrored pain"),
    272: ("ethereal astral-cyan and polished silver luminous glow", "an ornate twin-bulb arcane hourglass flipping mid-air with bright upward-flowing blue sand refreshing a knight's sword"),
    273: ("molten bronze-amber and crimson-ember luminous glow", "a colossal notched greatsword cleaving straight down through the towering shadow of a giant colossus"),
    274: ("crimson-ember and deep scarlet luminous glow", "a concentrated vertical downpour of razor-sharp ruby needles piercing a single isolated enemy target"),
    275: ("toxic acid-green and venomous olive luminous glow", "a bubbling alchemical glass retort pouring a searing stream of acid directly onto a royal enemy crown"),
    276: ("crimson-ember and cold silver luminous glow", "a single clean downward executioner's stiletto plunging swiftly through a cracked enemy crest"),
    277: ("warm solar-gold and pure emerald luminous glow", "a lush emerald-gold apothecary vial pouring soothing luminous nectar into a commander's royal chalice"),
    278: ("bright solar-gold and emerald luminous glow", "a coiled golden serpent wreathing a warrior's twin-echoing blade poised to strike twice in one breath"),
    279: ("blazing solar-gold and vivid emerald luminous glow", "a massive surge of golden-emerald power doubling the gleaming size and radiance of a single warrior's war-axe"),
    280: ("crimson-ember and scarlet luminous glow", "a radial burst of crimson arterial thorns erupting simultaneously beneath an entire row of enemy foes"),
    281: ("warm solar-gold and pure emerald luminous glow", "a grand balanced iron-and-gold leveling bar bringing tall and short battlefield shields to the exact same height"),
    282: ("amethyst-violet and ghostly silver luminous glow", "a pulsing cursed plague-censer wafting amethyst contagion tendrils outward from a central victim to adjacent foes"),
    283: ("electric sapphire-blue and starlight-silver luminous glow", "four jagged forked bolts of crackling blue lightning arcing erratically across scattered enemy targets"),
    284: ("ethereal astral-cyan and polished silver luminous glow", "a shimmering cyan-silver summoning circle pulling a fallen warrior's form upright out of an open grave"),
    285: ("intense toxic acid-green and venomous lime luminous glow", "a towering hooded king-cobra's skeletal fangs plunging into a single enemy target in a burst of glowing venom"),
    286: ("amethyst-violet and ghostly silver luminous glow", "a radiant amethyst crown of hypnotic rings seizing an enemy beast's mind and turning its jaws toward its own row"),
    287: ("toxic acid-green and dark venomous olive luminous glow", "a rolling dense cloud of glowing toxic spores and miasma smothering an entire row of enemy silhouettes"),
    288: ("ethereal astral-cyan and polished silver luminous glow", "twin swirling cyan-silver card-ribbons fanning two illuminated rune-cards cleanly out of a deck stack"),
    289: ("amethyst-violet and ghostly silver luminous glow", "twin mirrored alchemical flasks doubling glowing amethyst-silver venom coils across every enemy silhouette"),
    290: ("toxic acid-green and crimson-ember luminous glow", "a catastrophic triple-ring detonation igniting burn, poison, and bleed sigils simultaneously across all enemies"),

    # ===================== BASTION (291-320) =====================
    291: ("warm solar-gold and emerald luminous glow", "heavy interlocking granite masonry plates snapping tightly around a single allied heater-shield"),
    292: ("warm solar-gold and bright emerald luminous glow", "a ringing golden war-horn emitting restorative emerald waves that seal deep cracks in a single ally's shield"),
    293: ("molten bronze-amber and crimson-ember luminous glow", "a self-inflicted bronze dagger shattering the caster's own covenant tablet in a spray of glowing splinters"),
    294: ("pure emerald-green and warm gold luminous glow", "deep luminous emerald anchor-roots gripping an allied shield firmly while washing away dark creeping curses"),
    295: ("warm solar-gold and pale emerald luminous glow", "twin interlocking diamond-cut bulwark shields rising side by side in bright protective golden-emerald light"),
    296: ("ethereal astral-cyan and polished silver luminous glow", "a vigilant silver sentinel gauntlet drawing a single illuminated rune-card from a neat stone card-case"),
    297: ("warm solar-gold and vibrant emerald luminous glow", "two allied spears and two kite shields bound together by a glowing golden-emerald vanguard ribbon"),
    298: ("amethyst-violet and ghostly silver luminous glow", "an empty battlefield tile sealed beneath heavy crossed amethyst-silver chains and a glowing forbidden X-sigil"),
    299: ("radiant solar-gold and pure emerald luminous glow", "a fractured granite tower-shield completely restoring itself to pristine glowing solidity from base to crest"),
    300: ("amethyst-violet and ghostly silver luminous glow", "a grim two-chambered skeletal hourglass hovering above a marked enemy silhouette as its final sand falls"),
    301: ("molten bronze-amber and steel-gold luminous glow", "a heavy bronze executioner's cleaver shattering a fragile, brittle small shield in a single decisive blow"),
    302: ("molten bronze-amber and amber-gold luminous glow", "a massive fortified tower-shield slamming forward like a battering ram into a towering enemy silhouette"),
    303: ("bright solar-gold and pure emerald luminous glow", "a winged golden-emerald spear-tip soaring cleanly over enemy frontline shields straight toward a distant crown"),
    304: ("radiant solar-gold and luminous emerald luminous glow", "a sweeping wave of emerald-gold anvil sparks fully repairing every dented shield across an entire allied row"),
    305: ("warm solar-gold and emerald luminous glow", "a proud tribal bastion crest uniting a broadsword and battlement tower inside glowing golden fortification rings"),
    306: ("pure emerald-green and blazing solar-gold luminous glow", "a glowing rune-hammer tempering an allied blade and shield on an anvil while burning away dark status-soot"),
    307: ("amethyst-violet and ghostly silver luminous glow", "an ornate silver-etched mirror-ward floating before an allied knight, deflecting an incoming enemy spell-bolt backward"),
    308: ("molten bronze-amber and incandescent gold luminous glow", "a colossal ironbound fortress-gate crashing downward onto the largest enemy silhouette on the field"),
    309: ("ethereal astral-cyan and polished silver luminous glow", "a tall crystalline mountain-mirror reflecting an enemy warrior's form and stepping its exact clone onto the allied side"),
    310: ("warm solar-gold and deep emerald luminous glow", "an immovable stone keep turret permanently fusing onto a single allied shield in radiant golden mortar"),
    311: ("molten bronze-amber and earthy amber luminous glow", "jagged tectonic seismic fissures splitting open beneath an entire row of enemy silhouettes with flying boulders"),
    312: ("molten bronze-amber and fiery bronze luminous glow", "a spiked iron siege-ram smashing straight through a towering inanimate enemy stone barrier into rubble"),
    313: ("electric sapphire-blue and starlight-silver luminous glow", "six radiant star-bolts of crackling sapphire energy raining down from a fractured granite constellation onto enemies"),
    314: ("radiant solar-gold and rich emerald luminous glow", "a towering monolithic marble pillar glowing with permanent golden-emerald reinforcement runes around one ally"),
    315: ("molten bronze-amber and fiery gold luminous glow", "an immense glowing tower-shield unleashing a wide shockwave blast that hammers a central foe and both neighbors"),
    316: ("blazing solar-gold and pure emerald luminous glow", "a grand royal citadel bastion rising around a glowing commander's crown, flooding it with golden healing light"),
    317: ("warm solar-gold and luminous emerald luminous glow", "a radiant golden scale of justice equalizing a small allied knight's sword and shield to match a giant foe's"),
    318: ("ethereal astral-cyan and polished silver luminous glow", "a triple-paneled silver hand-mirror unfolding three glowing rune-cards neatly out of an astral deck"),
    319: ("amethyst-violet and ghostly silver luminous glow", "heavy silver-violet manacles clamping a fierce enemy warrior's weapon-arm pinned motionless to its side"),
    320: ("volcanic molten bronze-amber and searing gold luminous glow", "an entire jagged mountain peak slamming down across the whole enemy board and distant throne in seismic shockwaves"),

    # ===================== MIRAGE (321-350) =====================
    321: ("toxic acid-green and earthy olive luminous glow", "a sprawling web of thorny emerald-olive snare vines erupting across the ground to root every enemy monster"),
    322: ("warm solar-gold and soft emerald luminous glow", "a hooded silk cloak woven with golden healing threads wrapping protectively around a commander's crest"),
    323: ("amethyst-violet and ghostly silver luminous glow", "a spectral silver-violet grappling hook yanking a flanking enemy silhouette sideways into the center lane"),
    324: ("warm solar-gold and bright emerald luminous glow", "a gleaming golden vanguard beacon-shield drawing all attention forward with bold concentric taunt rings"),
    325: ("bright solar-gold and vivid emerald luminous glow", "a shimmering golden-emerald whetstone permanently sharpening an allied warrior's curved scimitar to a radiant edge"),
    326: ("amethyst-violet and ghostly silver luminous glow", "a silver-violet smoke-cloak whisking a single allied rogue smoothly back into an awaiting hand"),
    327: ("ethereal astral-cyan and polished silver luminous glow", "a swirling circular fan of cards dissolving into a deck and emerging anew as fresh glowing cards"),
    328: ("ethereal astral-cyan and polished silver luminous glow", "a cracked silver hand-mirror projecting a translucent half-scale phantom duplicate beside an allied warrior"),
    329: ("bright sapphire-cyan and polished silver luminous glow", "a delicate silver balance-scale lifting heavy mana-weights off an entire fanned hand of glowing cards"),
    330: ("warm solar-gold and pure emerald luminous glow", "a golden pocket-astrolabe spinning backward to restore an allied shield to pristine condition while clearing dark mist"),
    331: ("warm solar-gold and bright emerald luminous glow", "a pivoting golden-emerald yin-yang fulcrum cleanly swapping a warrior's broadsword and kite shield"),
    332: ("ethereal astral-cyan and polished silver luminous glow", "a spectral silver lantern lifting an echoed ghost-card of a fallen enemy out of the opponent's open grave"),
    333: ("electric sapphire-blue and starlight-silver luminous glow", "an angled crystal prism focusing a sharp beam of refracted sapphire magic straight into one enemy target"),
    334: ("ethereal astral-cyan and polished silver luminous glow", "an ornate silver-framed floor mirror stepping an exact living duplicate of an enemy warrior across the glass"),
    335: ("amethyst-violet and ghostly silver luminous glow", "a glowing amethyst collar with a short silver tether momentarily pulling a small enemy beast across the midline"),
    336: ("crimson-ember and scarlet luminous glow", "a fan of razor-edged phantom throwing-cards slicing simultaneously across an entire row of enemy foes"),
    337: ("amethyst-violet and ghostly silver luminous glow", "twin crossed spectral arrows swapping the glowing blades between an allied champion and the strongest enemy"),
    338: ("amethyst-violet and ghostly silver luminous glow", "a spiraling amethyst wind-funnel bouncing a formidable enemy monster back into a floating card silhouette"),
    339: ("amethyst-violet and ghostly silver luminous glow", "a swirling puff of amethyst transformation smoke shrinking a fierce armored monster into a tiny harmless woollen sheep"),
    340: ("amethyst-violet and ghostly silver luminous glow", "delicate glowing silver-violet puppet strings descending onto an enemy champion's limbs to seize control"),
    341: ("pure emerald-green and radiant solar-gold luminous glow", "a shimmering hexagonal prism-vault enclosing an allied champion so incoming hostile spell-bolts bounce harmlessly off"),
    342: ("spectral teal and cold silver luminous glow", "a razor-sharp spectral vortex blade cutting an enemy silhouette cleanly out of existence in drifting silver ash"),
    343: ("bright sapphire-cyan and polished silver luminous glow", "a grand full-length silver-gilded mirror birthing a complete, full-power duplicate beside an allied champion"),
    344: ("amethyst-violet and ghostly silver luminous glow", "a permanent iron-amethyst loyalty crown locking onto a captured enemy champion as it turns to face its former master"),
    345: ("radiant solar-gold and emerald luminous glow", "a sweeping banner of golden-emerald war-light permanently sharpening the weapons of an entire allied army"),
    346: ("amethyst-violet and ghostly silver luminous glow", "two sweeping amethyst whirlwind ribbons lifting a pair of enemy monsters simultaneously back to the opponent's hand"),
    347: ("deep amethyst-violet and luminous silver luminous glow", "an all-seeing silver-amethyst diadem wrapping an enemy titan's mind in permanent hypnotic dominion rings"),
    348: ("brilliant sapphire-cyan and starlight-silver luminous glow", "a colossal shattered mirror-portal unleashing a charging, full-power clone of the strongest enemy titan with speed trails"),
    349: ("radiant astral-cyan and starlight-silver luminous glow", "a grand hall of angled silver mirrors projecting two full-strength charging clones beside one allied champion"),
    350: ("intense amethyst-violet and bright silver luminous glow", "twin glowing amethyst-silver marionette rings seizing two enemy champions simultaneously with double-strike trails"),

    # ===================== HIVE (351-380) =====================
    351: ("warm solar-gold and bright emerald luminous glow", "a single ornate glowing brood-egg cracking open on the battlefield to birth an agile chitinous assassin silhouette"),
    352: ("warm solar-gold and vivid emerald luminous glow", "a fierce stylized wolf-pack crest howling concentric golden-emerald war-rings across an entire allied row"),
    353: ("bright solar-gold and vivid emerald luminous glow", "a razor-sharp crystalline glass broadsword blazing with massive golden attack power over a fragile cracked buckler"),
    354: ("warm solar-gold and soft emerald luminous glow", "two interlocked hexagonal honeycomb crests reinforcing a single ally's spear and shield in harmony"),
    355: ("ethereal astral-cyan and polished silver luminous glow", "a crackling swarm of luminous cyan mana-fireflies swirling together into two bright temporary mana crystals"),
    356: ("warm solar-gold and deep emerald luminous glow", "an impenetrable domed ironbound carapace shell sealing tightly around a single ally while sheathing its blade"),
    357: ("warm solar-gold and vibrant emerald luminous glow", "twin sand-carved chitinous brood-cocoons splitting open side by side to unleash two desert insect attackers"),
    358: ("ethereal astral-cyan and polished silver luminous glow", "a trio of gleaming astral mana-gems being harvested from a luminous honeycomb lattice into a silver vessel"),
    359: ("warm solar-gold and bright emerald luminous glow", "two crackling golden-emerald summoning pods bursting open simultaneously to birth a pair of fierce hunting beasts"),
    360: ("radiant solar-gold and emerald luminous glow", "a thundering stampede wave of golden-emerald hoof-sparks driving an entire allied row forward to strike immediately"),
    361: ("ethereal astral-cyan and polished silver luminous glow", "a scouting compass-moth with silver wings lifting two illuminated rune-cards out of an open deck"),
    362: ("warm solar-gold and vivid emerald luminous glow", "a single glowing brood-crest splitting cleanly down the middle into two fierce darting assassin silhouettes"),
    363: ("amethyst-violet and ghostly silver luminous glow", "two opposing shadowed silhouettes exchanging glowing stat-cores through an interlocking amethyst figure-eight seal"),
    364: ("bright solar-gold and rich emerald luminous glow", "a commanding alpha-beast totem radiating heavy golden-emerald fortification rings across all allied warriors"),
    365: ("warm solar-gold and pure emerald luminous glow", "twin flanking woodland light-portals opening on opposite edges to summon two agile elven attackers"),
    366: ("ethereal astral-cyan and polished silver luminous glow", "a gleaming silver nectar-dropper refilling an open hand with a single fresh glowing rune-card"),
    367: ("warm solar-gold and deep emerald luminous glow", "two earthen root-chrysalises erupting from mossy stone to unleash a pair of sharp-clawed earth assassins"),
    368: ("amethyst-violet and ghostly silver luminous glow", "a concealed spiked jaw-trap etched in glowing amethyst runes waiting on an empty enemy battlefield slot"),
    369: ("warm solar-gold and luminous emerald luminous glow", "a single allied warrior splitting down a luminous seam into two identical twin silhouettes standing side by side"),
    370: ("blazing solar-gold and vivid emerald luminous glow", "a surging golden-emerald alpha war-banner propelling an entire armored line forward with boosted blades and shields"),
    371: ("warm solar-gold and vibrant emerald luminous glow", "a rising verdant tide of glowing emerald-gold spores lifting and bolstering every allied silhouette on the board"),
    372: ("radiant solar-gold and bright emerald luminous glow", "a triple-chambered brood-hive bursting open in golden light to unleash three charging beast silhouettes at once"),
    373: ("glacial ice-blue and frost-silver luminous glow", "a sweeping blizzard wave of razor-sharp hexagonal ice crystals freezing an entire row of enemy monsters solid"),
    374: ("blazing solar-gold and bright emerald luminous glow", "a massive golden-emerald war-horn blast supercharging the weapons of an entire stampeding allied row"),
    375: ("pure emerald-green and warm gold luminous glow", "a gleaming emerald-gold chrysalis shedding dark cursed thorns off a single ally while reinforcing its armor"),
    376: ("bright sapphire-cyan and polished silver luminous glow", "an ornate hexagonal silver vault opening to fan three illuminated rune-cards into an open hand"),
    377: ("blazing solar-gold and vivid emerald luminous glow", "a ferocious swarm-aura of golden locust-sparks fusing onto a single ally's weapon for one devastating strike"),
    378: ("radiant solar-gold and luminous emerald luminous glow", "twin echoing golden-emerald strike-arcs sweeping behind every allied silhouette for a relentless double-strike"),
    379: ("amethyst-violet and ghostly silver luminous glow", "a grand imperial amethyst seal shrinking a towering enemy champion down into a tiny bewildered woollen sheep"),
    380: ("molten bronze-amber and crimson-ember luminous glow", "a unified wedge of charging silhouettes channeling their combined blades into one massive strike against an enemy crown"),

    # ===================== REAPER (381-410) =====================
    381: ("warm solar-gold and pure emerald luminous glow", "two gleaming golden-emerald sentinel lanterns drawing all hostile arrows toward a pair of allied guardians"),
    382: ("ethereal astral-cyan and polished silver luminous glow", "a luminous silver alchemical extractor drawing one permanent glowing blue aether-gem out of an ancient stone core"),
    383: ("bright sapphire-cyan and polished silver luminous glow", "a single permanent faceted sapphire mana-crystal taking root atop a silver arcane pedestal"),
    384: ("ethereal astral-cyan and polished silver luminous glow", "a spectral scale trading a wisp of vapor for two bright temporary glowing blue mana-orbs"),
    385: ("warm solar-gold and soft emerald luminous glow", "a serene gilded sanctuary urn emitting gentle golden healing light toward a commander's crest"),
    386: ("spectral teal and cold silver luminous glow", "a curling tendril of cold spectral grave-whisper piercing straight through a single enemy silhouette"),
    387: ("spectral teal and pale silver luminous glow", "a chorus of ghostly tomb-echoes surging upward from stacked gravestones to bombard a distant enemy crown"),
    388: ("ethereal astral-cyan and polished silver luminous glow", "a glowing cyan-silver ribcage seal lifting a fallen lesser warrior cleanly upright from an open grave"),
    389: ("ethereal astral-cyan and polished silver luminous glow", "three drifting luminous blue soul-wisps coalescing into three temporary glowing mana-gems"),
    390: ("crimson-ember and spectral teal luminous glow", "a jagged crimson-teal blood-blade streaking downward to cleave a single enemy monster"),
    391: ("ethereal astral-cyan and polished silver luminous glow", "an allied knight turning half-translucent in serene cyan-silver spectral mist as hostile arrows pass harmlessly through"),
    392: ("spectral teal and crimson-ember luminous glow", "a grim funerary altar trading a shattered allied sword to drop a fatal spectral guillotine onto an enemy foe"),
    393: ("ethereal astral-cyan and polished silver luminous glow", "a cracked spectral amphora leaking pale cyan-silver contagion mist that corrodes and weakens an enemy attacker"),
    394: ("amethyst-violet and ghostly silver luminous glow", "an ornate cursed silver chalice doubling jagged spectral wound-marks across every enemy silhouette"),
    395: ("spectral teal and cold silver luminous glow", "a sweeping horizontal wave of ghostly wraith-wisps surging across an entire row of enemy silhouettes"),
    396: ("spectral teal and pale silver luminous glow", "twin intertwined ghostly wisps darting past the frontline directly into a distant enemy commander's crown"),
    397: ("bright sapphire-cyan and polished silver luminous glow", "two permanent radiant blue aether-crystals locking eternally into an ornate silver pact-seal"),
    398: ("ethereal astral-cyan and polished silver luminous glow", "an ornate faceted silver phylactery opening to restore a fallen allied champion back onto the battlefield"),
    399: ("warm solar-gold and rich emerald luminous glow", "ancient golden guardian plates rising from an ancestral memorial to permanently fortify one allied shield"),
    400: ("warm solar-gold and pure emerald luminous glow", "a glowing golden-emerald botanical scroll unfurling restorative light onto a commander's medallion"),
    401: ("spectral teal and piercing silver luminous glow", "a dark rune-carved soul-altar unleashing a radial shockwave of ghostly teal energy across all enemy monsters"),
    402: ("ethereal astral-cyan and polished silver luminous glow", "a spectral silver grappling lantern reaching across twin graveyards to revive a mighty fallen warrior onto your side"),
    403: ("brilliant sapphire-cyan and starlight-silver luminous glow", "a colossal subterranean crypt-gate swinging wide as a towering revived titan steps back into the fray"),
    404: ("ethereal astral-cyan and polished silver luminous glow", "twin glowing cyan-silver grave-seals simultaneously lifting two fallen warriors back onto the battlefield"),
    405: ("bright astral-cyan and polished silver luminous glow", "a luminous silver crescent lantern harvesting a fallen champion's spirit from the crypt back onto the board"),
    406: ("spectral teal and crimson-ember luminous glow", "an erupting graveyard crypt blasting a dense volley of vengeful teal-crimson soul-bolts at an enemy crown"),
    407: ("ethereal astral-cyan and polished silver luminous glow", "a glowing cyan-silver scroll floating cleanly upward out of an open tomb back into an awaiting palm"),
    408: ("warm solar-gold and luminous emerald luminous glow", "a radiant golden-emerald soul-lantern gently knitting together cracks across a commander's royal crest"),
    409: ("radiant solar-gold and pure emerald luminous glow", "three luminous golden-emerald battle-banners rising in unison to summon three armored sentinel tokens onto the board"),
    410: ("amethyst-violet and ghostly silver luminous glow", "a dark ironbone crypt-gate planting a hunched hooded spy-parasite silhouette into an empty enemy board slot"),

    # ===================== TACTICIAN (411-440) =====================
    411: ("molten bronze-amber and steel-gold luminous glow", "a clean chivalric broadsword executing a fallen enemy crest while a single glowing card drifts gently to the rival"),
    412: ("warm solar-gold and bright emerald luminous glow", "a gilded commander's baton permanently sharpening an allied warrior's greatsword with radiant golden runes"),
    413: ("ethereal astral-cyan and polished silver luminous glow", "two crackling cyan-silver tactical battery-runes snapping into alignment for an instant surge of temporary mana"),
    414: ("pure emerald-green and warm gold luminous glow", "a serene crystal lotus blooming over an allied helm, reinforcing its shield and dispelling dark mental fog"),
    415: ("warm solar-gold and vibrant emerald luminous glow", "a gleaming golden-emerald spearhead surging forward along a crisp tactical arrow to strike immediately"),
    416: ("pure emerald-green and warm solar-gold luminous glow", "an interlocking hexagonal emerald-gold ward-cloak shielding a single ally cleanly from every status affliction"),
    417: ("glacial ice-blue and cold silver luminous glow", "a colossal cataclysmic tidal wave crashing across the entire battlefield, sweeping every monster on both sides away"),
    418: ("bright solar-gold and pure emerald luminous glow", "twin mirrored golden-emerald gearless astrolabe rings doubling a single ally's glowing active skill crest"),
    419: ("radiant solar-gold and emerald luminous glow", "a whirling golden tempest-blade carving two consecutive luminous crescent strike-arcs for a single warrior"),
    420: ("warm solar-gold and pure emerald luminous glow", "a commanding gilded bugle emitting a rich golden-emerald wave of restoration directly into a leader's crown"),
    421: ("warm solar-gold and bright emerald luminous glow", "two balanced golden-emerald tactical chess-pieces cleanly swapping sword and shield values permanently"),
    422: ("ethereal astral-cyan and polished silver luminous glow", "an elevated silver surveyor's spyglass illuminating one permanent glowing sapphire mana-star on the tactical map"),
    423: ("ethereal astral-cyan and polished silver luminous glow", "a crisp silver arcane coil recharging one bright temporary blue mana-crystal on a tactical slate"),
    424: ("radiant solar-gold and vibrant emerald luminous glow", "a gilded conductor's baton weaving twin double-echo emerald-gold arcs over two allied champions simultaneously"),
    425: ("bright solar-gold and emerald luminous glow", "a sweeping golden war-pennant permanently raising the gleaming attack blades of an entire allied formation"),
    426: ("warm solar-gold and pure emerald luminous glow", "a sharp golden-emerald formation wedge punching cleanly through a shield wall to pierce a distant commander"),
    427: ("glacial ice-blue and frost-silver luminous glow", "twin angled shards of glacial frost pinning two flanking enemy silhouettes frozen motionless in ice"),
    428: ("ethereal astral-cyan and polished silver luminous glow", "a compact silver-etched resonance prism pulsing with one crisp temporary cyan mana-charge"),
    429: ("molten bronze-amber and earthy amber luminous glow", "a shattering battlefield-wide seismic collapse cracking the ground beneath both allied and enemy rows alike"),
    430: ("warm solar-gold and bright emerald luminous glow", "a golden tactical metronome pendulum swinging twice in bright emerald-gold arcs beside an allied sword"),
    431: ("molten bronze-amber and crimson-ember luminous glow", "twin precision bronze war-arrows striking down the two smallest fragile silhouettes on the enemy board"),
    432: ("radiant solar-gold and deep emerald luminous glow", "an ornate masterwork golden aegis projecting permanent emerald-gold reinforcement plates across every allied shield"),
    433: ("electric sapphire-blue and starlight-silver luminous glow", "a focused harmonic symphony of crackling sapphire lightning converging into one massive strike on a single foe"),
    434: ("blazing solar-gold and vibrant emerald luminous glow", "a symmetrical golden phalanx banner bathing an entire allied formation in unified sword-and-shield radiance"),
    435: ("bright solar-gold and pure emerald luminous glow", "a glowing golden arsenal rack presenting a second fully charged skill-sigil to a single allied champion"),
    436: ("electric sapphire-blue and starlight-silver luminous glow", "three thin converging sapphire tactical beams uniting into a single pinpoint magic impact on one enemy"),
    437: ("toxic acid-green and venomous lime luminous glow", "a dense synchronized barrage of toxic green venom-mist sweeping relentlessly across every enemy monster"),
    438: ("blazing solar-gold and vivid emerald luminous glow", "an imperial golden war-standard driving an entire allied army forward in an immediate high-powered charge"),
    439: ("brilliant sapphire-cyan and starlight-silver luminous glow", "a grand silver scrying astrolabe inspecting three floating cards and drawing the brightest two into an open hand"),
    440: ("spectral teal and cold silver luminous glow", "a heavy spectral silver clamp crushing and shrinking a single enemy champion's massive war-blade permanently"),

    # ===================== ARCANE (441-470) =====================
    441: ("ethereal astral-cyan and polished silver luminous glow", "a sudden upward geyser of luminous cyan aether crystallizing into two bright temporary mana-gems"),
    442: ("pure emerald-green and warm solar-gold luminous glow", "a calm luminous emerald-gold sage's halo encircling a single ally's brow to ward off all hostile ailments"),
    443: ("amethyst-violet and ghostly silver luminous glow", "a spiraling amethyst gale-whirlwind sweeping a single enemy silhouette smoothly back into a floating card"),
    444: ("electric sapphire-blue and starlight-silver luminous glow", "a crackling overcharged sapphire rune-orb discharging a crisp arc of magic lightning into one enemy target"),
    445: ("electric sapphire-blue and starlight-silver luminous glow", "a slender zigzagging chain of bright sapphire sparks striking sharply into a single enemy silhouette"),
    446: ("ethereal astral-cyan and polished silver luminous glow", "a sleek silver alchemical funnel transmuting arcane dust into two instant glowing blue temporary mana-crystals"),
    447: ("crimson-ember and deep scarlet luminous glow", "razor-sharp crimson arcane papercut blades bursting from an open grimoire to inflict deep bleeding gashes on one foe"),
    448: ("bright astral-cyan and polished silver luminous glow", "a bubbling celestial stone spring overflowing with three radiant temporary sapphire mana-droplets"),
    449: ("ethereal astral-cyan and polished silver luminous glow", "a neat circular silver ouroboros-style arcane ring distilling spent sparks into one fresh temporary blue mana-gem"),
    450: ("warm solar-gold and pure emerald luminous glow", "a shimmering golden-emerald hollow decoy silhouette stepping forward with a bright taunt shield to absorb an incoming blow"),
    451: ("electric sapphire-blue and starlight-silver luminous glow", "an interlocking triad of glowing sapphire arcane rings firing a concentrated bolt into one enemy monster"),
    452: ("glacial ice-blue and frost-silver luminous glow", "an ornate crystalline frost-bell descending over a single enemy silhouette to lock it completely frozen in ice"),
    453: ("electric sapphire-blue and starlight-silver luminous glow", "a sweeping silver-sapphire dome of absolute stillness placing glowing mute-seals over every enemy silhouette"),
    454: ("bright sapphire-cyan and polished silver luminous glow", "an ancient celestial aqueduct flooding a silver basin with two permanent radiant blue aether-crystals"),
    455: ("amethyst-violet and ghostly silver luminous glow", "a storm of sharp amethyst lightning shards striking an enemy crown directly from a bloated fan of hoarded cards"),
    456: ("brilliant sapphire-cyan and polished silver luminous glow", "an intricate silver arcane crystal-battery locking two permanent blue mana-cores and one glowing live spark into place"),
    457: ("ethereal astral-cyan and polished silver luminous glow", "a luminous silver arcane mirror-ring duplicating a casting scroll's glyph so it triggers twice in bright cyan light"),
    458: ("electric sapphire-blue and starlight-silver luminous glow", "a razor-sharp crescent arc of crackling sapphire starlight cleaving through a central enemy and both adjacent foes"),
    459: ("brilliant astral-cyan and starlight-silver luminous glow", "a roaring celestial waterfall of pure cyan aether pouring six luminous temporary mana-crystals into an open chalice"),
    460: ("amethyst-violet and ghostly silver luminous glow", "a floating silver-amethyst archive ribbon folding a single enemy silhouette neatly back onto the top of a closed deck"),
    461: ("electric sapphire-blue and starlight-silver luminous glow", "four jagged celestial lightning bolts plunging downward from a star-cluster onto scattered enemies and a distant crown"),
    462: ("radiant sapphire-cyan and starlight-silver luminous glow", "a blazing celestial prism anchoring two permanent sapphire mana-stars and a live cyan surge above an altar"),
    463: ("amethyst-violet and ghostly silver luminous glow", "a luminous silver-amethyst recall tether drawing a single allied warrior gracefully off the battlefield back into hand"),
    464: ("electric sapphire-blue and starlight-silver luminous glow", "a raging horizontal tempest of crackling sapphire arcane lightning sweeping across an entire row of enemy foes"),
    465: ("brilliant sapphire-cyan and starlight-silver luminous glow", "a grand double-ringed celestial echo-seal amplifying a luminous spell-burst into twin supercharged cyan detonations"),
    466: ("deep amethyst-violet and luminous silver luminous glow", "a grand swirling amethyst transmutation vortex turning a mighty armored enemy titan permanently into a tiny harmless sheep"),
    467: ("radiant astral-cyan and starlight-silver luminous glow", "an awe-inspiring twin-core celestial aether star expanding permanently above an ornate silver observatory altar"),
    468: ("electric sapphire-blue and starlight-silver luminous glow", "an open ancient grimoire unleashing a blinding spherical nova of crackling sapphire runes across every enemy monster"),
    469: ("amethyst-violet and ghostly silver luminous glow", "a razor-sharp amethyst-silver crescent blade cleaving a massive enemy granite shield cleanly in half"),
    470: ("brilliant astral-cyan and starlight-silver luminous glow", "an infinite celestial spiral of illuminated star-scrolls delivering one chosen glowing spell-card into an open palm"),
}


def get_unity_category(v2_ops_json: str) -> str:
    kind = ""
    try:
        kind = json.loads(v2_ops_json or "{}").get("kind", "")
    except Exception:
        kind = ""
    if not kind or kind in ATTACK_KINDS:
        return "Attack"
    if kind in CURSE_KINDS:
        return "Curse"
    if kind in BUFF_KINDS:
        return "Buff"
    return "Utility"


def audit_prompts(rows: list[dict]) -> None:
    assert len(rows) == 300, f"Expected 300 spells, got {len(rows)}"
    ids = [r["id"] for r in rows]
    assert ids == list(range(171, 471)), "IDs must cover 171..470 continuously"

    motifs = [r["motif"] for r in rows]
    assert len(motifs) == len(set(motifs)), f"Duplicate motifs: {len(motifs)} vs {len(set(motifs))}"

    prompts = [r["prompt"] for r in rows]
    assert len(prompts) == len(set(prompts)), "Duplicate full prompts found"

    # Strict category color-leak checks
    color_errors = []
    for r in rows:
        cat = r["category"]
        glow_low = r["glow"].lower()
        motif_low = r["motif"].lower()
        combined = glow_low + " " + motif_low
        if cat == "Curse":
            for bad in ("crimson", "scarlet", "orange", "fiery", "ember", "emerald", "gold"):
                if bad in glow_low:
                    color_errors.append((r["id"], cat, f"Forbidden glow '{bad}' in '{r['glow']}'"))
        elif cat == "Buff":
            for bad in ("crimson", "scarlet", "violet", "amethyst", "purple", "blood"):
                if bad in glow_low:
                    color_errors.append((r["id"], cat, f"Forbidden glow '{bad}' in '{r['glow']}'"))
        elif cat == "Utility":
            for bad in ("crimson", "scarlet", "orange", "ember", "emerald", "violet", "amethyst"):
                if bad in glow_low:
                    color_errors.append((r["id"], cat, f"Forbidden glow '{bad}' in '{r['glow']}'"))
        elif cat == "Attack":
            desc_low = r["desc"].lower()
            if "freeze" in desc_low and any(b in glow_low for b in ("crimson", "red", "orange", "ember")):
                color_errors.append((r["id"], cat, f"Freeze spell has red/fire glow: '{r['glow']}'"))
            if ("poison" in desc_low and "burn" not in desc_low and "bleed" not in desc_low) and any(
                b in glow_low for b in ("crimson", "red", "orange", "ember")
            ):
                color_errors.append((r["id"], cat, f"Pure Poison spell has red/fire glow: '{r['glow']}'"))

        # Check no raw game stat numbers leaked into motif
        if re.search(r"(\+\d+|-\d+|<=|>=|\b\d+\s*(atk|def|hp|mana|dmg|damage)\b)", combined):
            color_errors.append((r["id"], cat, f"Raw stat/number leaked into motif: '{r['motif']}'"))

    if color_errors:
        for e in color_errors[:20]:
            print("AUDIT ERROR:", e)
        raise AssertionError(f"Audit failed with {len(color_errors)} errors!")


def main():
    with open(SRC_JSON, encoding="utf-8") as f:
        data = json.load(f)
    spells = sorted([c for c in data["cards"] if c.get("cardType") == 1], key=lambda x: x["id"])
    assert len(spells) == 300, f"Expected 300 spells in cards_10000.json, found {len(spells)}"

    rows = []
    cat_counts = {}
    for idx, c in enumerate(spells):
        cid = c["id"]
        assert cid in BESPOKE_300, f"Missing bespoke entry for spell ID {cid}"
        cat = get_unity_category(c.get("v2_ops_json", ""))
        cat_counts[cat] = cat_counts.get(cat, 0) + 1

        paper_hex, paper_desc, ink_desc = PAPER_SPEC[cat]
        tier_num = int(c.get("tier_num", 1) or 1)
        tier_scale = TIER_SCALE.get(tier_num, TIER_SCALE[1])
        glow, motif = BESPOKE_300[cid]
        sigil_frame = SIGIL_FRAMES[idx % len(SIGIL_FRAMES)]

        article = "an" if glow[0].lower() in "aeiou" else "a"
        prompt = (
            f"An authentic late-90s dark-fantasy illuminated grimoire manuscript illustration "
            f"(STRICT Vertical 3:4 portrait, w < h) drawn directly onto {paper_desc}: "
            f"{motif}, framed by {sigil_frame}.\n"
            f"Scale & Craft: {tier_scale}. Executed in {ink_desc}, enhanced with {article} {glow}.\n"
            f"Composition & Scroll Blending (MANDATORY): One bold, immediately readable central focal silhouette "
            f"occupying 65-72% of the frame, richly enriched with abundant crisp ancient non-readable runic letters, "
            f"inked arcane symbols, concentric geometric sigil rings, and classic grimoire marginalia; "
            f"keep the outer 10-12% edges completely clean {paper_desc} with ZERO dark outer vignette so it melts invisibly into the scroll frame.\n"
            f"Exclusions: NO dark outer vignette, NO card scroll/frame/border drawn inside, "
            f"NO readable English/Arabic/Latin letters or numbers, NO cartoon, NO anime, NO glossy 3D CGI, "
            f"NO modernity or steampunk tech, NO Pharaonic/Egyptian or real-world emblems."
        )

        rows.append({
            "id": cid,
            "name": c["name"],
            "category": cat,
            "paper_hex": paper_hex,
            "tier": f"T{tier_num}",
            "playstyle": c.get("playstyle", ""),
            "cost": c.get("cost", 1),
            "desc": c["description"],
            "glow": glow,
            "motif": motif,
            "prompt": prompt,
        })

    audit_prompts(rows)

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "300 Unique Spell Prompts"
    headers = [
        "ID", "Spell Name", "Type", "Scroll Category", "Paper Hex",
        "Tier", "Playstyle", "Mana", "Exact Skill Description", "Final Art Prompt",
    ]
    ws.append(headers)

    hdr_fill = PatternFill("solid", fgColor="1E293B")
    hdr_font = Font(bold=True, color="FDE68A", size=11)
    for col in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col)
        cell.fill = hdr_fill
        cell.font = hdr_font
        cell.alignment = Alignment(horizontal="center", vertical="center")

    cat_fills = {
        "Attack": PatternFill("solid", fgColor="FDF2DC"),
        "Curse": PatternFill("solid", fgColor="E2DFDE"),
        "Buff": PatternFill("solid", fgColor="EFF2E4"),
        "Utility": PatternFill("solid", fgColor="E8EFF5"),
    }

    for r in rows:
        ws.append([
            r["id"],
            r["name"],
            "Spell",
            r["category"],
            r["paper_hex"],
            r["tier"],
            r["playstyle"],
            r["cost"],
            r["desc"],
            r["prompt"],
        ])
        row_idx = ws.max_row
        fill = cat_fills.get(r["category"])
        if fill:
            ws.cell(row=row_idx, column=4).fill = fill
            ws.cell(row=row_idx, column=5).fill = fill

    widths = [7, 24, 8, 15, 11, 7, 12, 7, 50, 108]
    for col_idx, w in enumerate(widths, 1):
        ws.column_dimensions[openpyxl.utils.get_column_letter(col_idx)].width = w

    for row in ws.iter_rows(min_row=2, max_row=ws.max_row):
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)

    ws.freeze_panes = "A2"
    wb.save(OUT_XLSX)
    print(f"SUCCESS: Generated 300 100%-UNIQUE Spell prompts -> {OUT_XLSX}")
    print("Categories:", cat_counts)


if __name__ == "__main__":
    main()
