# -*- coding: utf-8 -*-
"""
Leader Legendary War-Relics Visual DNA & Clean Blueprint Generator — Deck of Veils (V5.0)
80 Epic, High-Craft Dark-Fantasy War-Relic Artifacts (10 Tribes x 8 completely unique relics = 0 repeats!)
Strictly grounded physical craftsmanship:
  - ZERO living creatures, hands, or faces
  - ZERO goofy/trivial parts (no beaks, plain feathers, tiny pebbles)
  - ZERO sword-in-the-stone (Arthurian cliche)
  - ZERO illogical floating haloes/crowns
  - Exact 1024x1024 (1:1) clean geometric Blueprint (922px medallion diameter) + Tribe-matched slender
    sculpted circular medallion frame + pure flat #000000 pitch-black exterior + ZERO pop-out.

Outputs:
  - C:\\Users\\mohamed\\Desktop\\LEADER_BLUEPRINT_1024x1024.png
  - C:\\Users\\mohamed\\Desktop\\شيت_القادة_80_V4_Replace.xlsx (80 rows, Card_Art_Assistant ready)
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
from PIL import Image, ImageDraw

CARDS_JSON = r"d:\deck game\UnityGame\Assets\Resources\cards_10000.json"
CARDS_AR_JSON = r"d:\deck game\UnityGame\Assets\Resources\Data\cards_ar.json"
FAMILIES_DNA_JSON = r"d:\deck game\Docs\families_80_visual_dna.json"
MANIFEST_JSON = r"d:\deck game\Docs\leaders_visual_manifest.json"

DESKTOP_DIR = os.path.join(os.path.expanduser("~"), "Desktop")
BLUEPRINT_PNG = os.path.join(DESKTOP_DIR, "LEADER_BLUEPRINT_1024x1024.png")
DESKTOP_LEADERS_XLSX = os.path.join(DESKTOP_DIR, "شيت_القادة_80_V4_Replace.xlsx")

PROMPT_VERSION = "v5.1-leaders-80-legendary-war-relics-upgraded-27"

# Bespoke dramatic upgrades for the 27 regenerated Leader Relics (ZERO lying on broken walls, ZERO flat head-on shields, ZERO duplicate hammers/swords!)
UPGRADED_27_RELICS: dict[int, tuple[str, str]] = {
    11: ("Sun-Forged Seraphim War-Standard", "a grand upright gilded-bronze seraphim legion-standard topped with a radiant sculpted solar-spearhead and draped in scorched ivory-and-crimson battle-silk mounted proudly in an ornate dark-marble sanctuary socket, glowing with dry golden dawn embers"),
    16: ("Eclipsed Cathedral War-Reliquary", "an upright ornate blackened-silver and alabaster gothic reliquary-shrine housing a gleaming vertical lunar-steel relic-blade behind an open crescent eclipse-arch, framed in dramatic three-quarter perspective"),
    18: ("Winged Gargoyle War-Brazier", "a formidable sculpted black-iron and basalt demon-wing war-brazier mounted on an ornate clawed iron pedestal, its deep forged bowl glowing with intense dry furnace coals in dramatic three-quarter angle"),
    19: ("Serrated Obsidian Demon-Blade Trophy", "a majestic jagged black-iron and gold-inlaid infernal greatsword mounted vertically inside an ornate horned bronze war-rack with rising silver-grey illusion mist, dramatic low three-quarter perspective"),
    22: ("Horned Pit-Lord's War-Drum", "a colossal scarred dark-iron and stretched primeval-hide infernal war-drum framed by curved bronze horn-struts and glowing amber ember-studs, viewed in dramatic three-quarter perspective"),
    26: ("Skeletal Crypt-Lord's Scepter-Relic", "an ornate upright blackened-silver and carved pale-bone necromantic war-scepter crowned with a caged glacial-blue spirit-crystal, mounted vertically in a dark gothic iron chalice-stand"),
    35: ("Imperial Marshal's Winged Breastplate", "a masterwork battle-scarred dark-steel and gilded-bronze war-marshal's cuirass mounted proudly upright on an antique iron armor-stand with a flowing crimson-gold command cape draped over one pauldron, three-quarter heroic angle"),
    36: ("Tusked Warlord's Iron War-Trophy", "a ferocious heavy antique-bronze and forged-iron warlord's horned shoulder-pauldron and curved double-axe trophy mounted proudly upright on a carved dark-iron war-rack, dramatic three-quarter perspective"),
    38: ("Dwarven Rune-Forged War-Horn & Anvil-Crest", "a monumental octagonal dwarven war-anvil inlaid with glowing antique-bronze geometric runes and crowned by a sculpted iron-banded mountain battle-horn, heroic three-quarter angle"),
    41: ("Abyssal Void-Dragon Rib-Reliquary", "an eerie sculptural vertical obsidian-and-pewter war-reliquary shaped like interlocking swept void-dragon spine-blades cradling a glowing glacial-blue rift-shard, dramatic three-quarter angle"),
    47: ("Primeval Crag-Titan's War-Totem", "a towering carved dark-granite and oxidized-bronze ancient giant war-totem monolith etched with glowing sapphire-blue bastion-glyphs, dramatic low three-quarter perspective"),
    50: ("Living Ironwood Canopy-Crown Relic", "a monumental gnarled dark-ironwood and hammered-bronze druidic war-crown entwined with sculpted metallic roots and gleaming silver-steel trim mounted proudly on an ornate carved plinth, three-quarter angle"),
    53: ("Labyrinth Minotaur War-Brazier & Horns", "an imposing hammered-bronze labyrinth altar-brazier flanked by twin massive curved dark-iron minotaur horn-crests glowing with warm honey-amber hive-embers, heroic three-quarter view"),
    55: ("Gilded Serpent-Queen's Coiled Crown-Urn", "an exquisite tall antique-bronze and jade-inlaid naga war-urn wrapped in sculpted golden metallic serpent coils crowned by a gleaming curved ceremonial crest, dramatic three-quarter perspective"),
    56: ("Cataphract War-Centaur's Chamfron Helm", "a magnificent articulated antique-steel and gilded-bronze armored war-steed chamfron head-armor mounted proudly upright on an ornate iron cavalry display-stand, dramatic three-quarter angle"),
    58: ("Sovereign Abyssal Triton War-Trident", "a majestic towering ceremonial ocean-sovereign war-trident forged from gilded coral-bronze, glowing pale pearl-ivory, and dark-steel wave-prongs rising heroically upright from a sculpted bronze sea-crest pedestal amidst luminous silver-teal mist, dramatic low three-quarter angle"),
    60: ("Gilded Basilisk-Crest War-Helm", "an intimidating sculpted antique-bronze and dark-slate scaled basilisk war-helm with flaring ribbed hood-crests mounted proudly upright on a dark iron stand, dramatic three-quarter angle"),
    63: ("Leviathan-Bone Abyssal Compass-Beacon", "an imposing ancient nautical deep-sea war-beacon forged from carved fossilized leviathan-bone ribs and oxidized verdigris-bronze housing a luminous cold steel-blue depth-crystal, dramatic three-quarter angle"),
    64: ("Primeval Apex-Fang War-Totem", "a fierce upright dark-bronze and carved bone tribal hunting-totem crowned by three curved primeval predator fangs dripping with eerie emerald-amber alchemical venom-mist, dramatic three-quarter angle"),
    67: ("Gilded Scarab-Carapace War-Pauldron", "a monumental sculpted antique-gold and charred-bronze layered scarab-chitin shoulder-pauldron mounted proudly upright on a dark iron armor-stand, dramatic three-quarter perspective"),
    68: ("Ivory-Chitin Hive-Knight's Crest-Helm", "an aristocratic sleek polished ivory-chitin and tarnished-brass winged insectoid knight-helm mounted proudly upright on a carved dark pedestal surrounded by crisp sky-blue arcane sparks, dramatic three-quarter angle"),
    73: ("Tectonic Siege-Titan's Iron Gauntlet-Fist", "a colossal clenched hammered-iron and raw-granite armored siege-gauntlet rising monumentally upright from a bronze plinth with glowing golden bastion-seams, dramatic low three-quarter angle"),
    95: ("Imperial Iron Legion Eagle-Free War-Standard", "a formidable upright blackened-steel and silver-trimmed legion war-standard topped with an angular forged-iron sunburst-axe finial and tattered dark-navy banner, dramatic three-quarter angle"),
    109: ("Primordial Storm-Titan's Rune-Lantern", "a monumental chiseled-granite and oxidized-bronze giant's storm-lantern glowing intensely with crisp glacial sky-blue arcane lightning-light inside heavy carved stone ribs, dramatic three-quarter angle"),
    143: ("Vampire Blood-Lord's Crimson Chalice-Reliquary", "an ornate towering gothic blackened-silver chalice-reliquary set with a glowing deep-amber and oxblood crystal heart, framed by delicate sculpted metallic thorn-arches, dramatic three-quarter angle"),
    154: ("Obsidian Scorpion-Taur's Poisoned Censer", "a sinister segmented dark-chitin and forged-silver war-censer shaped like an arched scorpion-tail crest venting pale moon-silver mirage mist, dramatic three-quarter angle"),
    165: ("Cathedral Gate-Guardian's Great Golden Key-Relic", "a monumental masterwork antique-gold and polished-steel ceremonial sanctuary war-key mounted upright on an ornate velvet-free alabaster pedestal bathed in warm amber battle-light, dramatic three-quarter angle"),
}

# Slender sculpted circular medallion frame tailored to each Tribe's material (NEVER thick/bulky!)
TRIBE_FRAME_STYLE: dict[str, str] = {
    "Beasts": "slender sculpted antique-bronze and carved primeval-bone circular medallion ring with subtle fang-notch engravings",
    "Warriors": "slender fluted forged dark-steel and tarnished-gold circular medallion ring with battle-worn bevels",
    "Insects": "slender sculpted polished obsidian-chitin and antique-copper circular medallion ring with fine segmented ridges",
    "Undead": "slender corroded blackened-silver and cracked crypt-iron circular medallion ring with gothic filigree notches",
    "Mages": "slender engraved antique-brass and arcane-silver circular medallion ring etched with tiny non-readable runic bands",
    "Demons": "slender scorched black-iron and dull burnished-bronze circular medallion ring with subtle angular horn-fluting",
    "Celestials": "slender refined cathedral-gold and pale ivory-silver circular medallion ring with delicate sun-bevel trim",
    "Giants": "slender chiseled dark-granite and oxidized-bronze circular medallion ring with heavy monolithic carved bands",
    "Hybrids": "slender hammered antique-copper and carved mineral-stone circular medallion ring blending organic and forged textures",
    "Abyssals": "slender matte dark-obsidian and tarnished pale-pewter circular medallion ring with uncanny geometric fissures",
}

# 10 Tribes x 8 EPIC, HIGH-CRAFT, GROUNDED War-Relics (80 completely unique legendary artifacts!)
# ZERO sword-in-stone, ZERO floating haloes, ZERO beaks/feathers/goofy items!
TRIBE_8_RELICS: dict[str, list[tuple[str, str]]] = {
    "Beasts": [
        ("Bronze-Bound Primal War-Horn", "a colossal curved primeval apex-predator war-horn bound in intricately hammered antique bronze bands and dark iron rings resting across weathered dark stone"),
        ("Gilded Basilisk-Scale Buckler", "an ancient round war-buckler forged from overlapping dark petrified reptile-scales riveted inside a heavy burnished-bronze rim, scarred by deep claw-marks"),
        ("Carved Sky-Talon War-Gauntlet", "a masterwork armored bronze-and-bone war-gauntlet forged with three sweeping obsidian talon-blades mounted over darkened leather and weathered plates"),
        ("Siege-Horn Battering Crown", "an imposing heavy battle-crown forged from twin sweeping fossilized siege-beast horns bolted seamlessly to an antique hammered-iron war-band"),
        ("Abyssal Leviathan-Bone Harpoon", "an ornate ceremonial deep-sea war-harpoon crafted from dark fossilized leviathan bone and oxidized verdigris-bronze resting atop a carved stone pedestal"),
        ("Nocturnal Fang-Crest Amulet", "a heavy hexagonal dark-iron and antique-gold war-medallion encasing three curved primeval predator fangs arranged in a fierce symmetrical crest"),
        ("Tectonic Burrow-Claw Maul", "a brutal prehistoric war-maul whose massive head is forged from fused obsidian stone and bronze-capped excavation-claws resting on shattered slate"),
        ("Primordial Drake-Scale Standard", "a grand tattered war-standard topped with a sculpted bronze dragon-crest and draped in heavy overlapping scale-armored crimson-umber cloth"),
    ],
    "Warriors": [
        ("Battle-Scarred Marshal's Greatsword", "an ancient masterwork dark-steel greatsword with an ornate tarnished-bronze crossguard resting horizontally across a weathered stone war-altar draped in a tattered crimson pennant"),
        ("Notched Warlord's Cleaver-Axe", "a massive double-beveled iron war-cleaver with braided leather grip and heavy bronze-banded cheek-plates leaning resolutely against a cracked stone parapet"),
        ("Crossed Duelist Sabers & Gauntlets", "a pair of masterwork curved dark-steel war-sabers crossed cleanly over a pair of articulated fluted steel battle-gauntlets upon dark slate"),
        ("Dwarven Rune-Forged War-Hammer", "a monumental angular dwarven forge-hammer of brushed dark steel and antique bronze inlays resting solidly atop a scarred granite block"),
        ("Fortress Halberd & Kite-Shield", "a towering fluted steel war-halberd resting diagonally behind a heavily battle-dented iron-and-brass kite-shield wedged with snapped arrow shafts"),
        ("Elven Silver-Filigree War-Bow", "an exquisite tall recurved dark-wood and tarnished-silver war-bow resting beside a leather quiver of silver-fletched war-arrows on mossy stone"),
        ("Visored Vanguard Greathelm", "a noble battle-scarred full-plate steel greathelm with a swept gilded visor-crest and deep sword-gouges resting solidly upon an antique iron pedestal"),
        ("Imperial Siege-Breaker Flail", "a formidable masterwork blackened-steel spiked war-flail and embossed iron bracer resting across a heavy weathered stone plinth"),
    ],
    "Insects": [
        ("Obsidian Dread-Scorpion Blade", "a lethal curved dark-chitin and forged-bronze war-blade modeled after a segmented scorpion-stinger, resting across a carved volcanic stone cradle"),
        ("Silver-Web Arachnid Signet-Ring", "an oversized monumental dark-silver and obsidian war-seal ring inlaid with geometric silver web-filigree and a faceted dark crystal core"),
        ("Gilded Siege-Scarab Shield", "a domed heavy war-shield crafted from fluted antique-bronze and charred-umber scarab carapace plates rimmed with hammered gold"),
        ("Chitin Knight's Gilded Lance", "a sleek aristocratic war-lance forged from polished ivory-chitin and tarnished antique brass resting diagonally across a dark carved pedestal"),
        ("Twin Scythe-Mantis War-Sickles", "a pair of razor-edged serrated obsidian-chitin war-sickles crossed symmetrically atop a weathered moss-stained slate altar"),
        ("Sovereign Moth-Crest Lantern", "an ornate gothic antique-bronze war-lantern whose pierced metal shutters form symmetrical dark-moth wing-patterns glowing softly from within"),
        ("Amber-Encased Hive-Heart Relic", "a monumental faceted chunk of raw glowing honey-amber encased in a heavy sculpted antique-bronze cage-pedestal pulsing with ancient swarm-vitality"),
        ("Cambrian Trilobite War-Helm", "an ancient three-lobed dark-iron and sea-jade fossil-plate battle-helm sculpted with sweeping ribbed carapace flanges resting on wet basalt"),
    ],
    "Undead": [
        ("Corroded Reaper's War-Scythe", "a tall weathered dark-steel war-scythe with a crescent blade etched in faded antique scrollwork resting diagonally against a mossy stone crypt-plinth"),
        ("Tarnished Funeral Queen's Tiara & Dagger", "a cracked blackened-silver gothic war-coronet resting solidly upon dark velvet-free stone beside an ornate slender silver-hilted ritual dagger"),
        ("Hollow Sepulcher Greathelm", "an ancient blackened full-plate knight's helmet with deep battle-cracks and faint cold spirit-light glowing strictly inside its dark visor-slit"),
        ("Bone-Bound Crypt-Lord's Mace", "a heavy flanged blackened-iron war-mace wrapped in tarnished silver wire and carved pale bone inlays resting across a cracked marble slab"),
        ("Gilded Death-Mask Reliquary", "a solemn antique hammered-gold and weathered-bronze funeral war-mask (pure fantasy, zero Egyptian motifs) mounted upright on a dark iron stand"),
        ("Obsidian Soul-Lantern Cage", "an ornate centuries-old corroded wrought-iron soul-lantern resting on a cracked stone altar, cradling a cold ghostly flame inside its gothic bars"),
        ("Crimson-Ruby Vampire Rapier", "an aristocratic blackened-steel dueling rapier with an intricate gothic swept-hilt inlaid with a single deep oxblood garnet resting on dark stone"),
        ("Cracked Bronze Doom-Bell", "a heavy ancient tarnished-bronze funeral war-bell with a deep jagged fracture down its side suspended solidly within a short dark-iron yoke"),
    ],
    "Mages": [
        ("Iron-Clasped Battle-Grimoire", "a heavy ancient leather-bound arcane war-grimoire resting open on a carved stone lectern with glowing geometric parchment diagrams rising faintly off its pages"),
        ("Elemental Crystal Prism-Reliquary", "a multifaceted raw mineral crystal prism mounted securely inside a heavy carved antique-bronze cradle pulsing with restrained elemental light"),
        ("Carved Elder Rune-Stone Tablet", "an ancient weathered slate-and-bronze rune-tablet deeply etched with glowing archaic non-readable glyphs resting upright in a heavy granite base"),
        ("Skeletal Lich's Phylactery Chalice", "an ornate blackened-silver and carved-bone arcane vessel capped with a pierced metal lid leaking thin wisps of cold luminous spirit-mist"),
        ("Master Alchemist's Brass Alembic", "an intricate antique hammered-brass and thick blown-glass alchemical war-flask resting in an iron tripod-cradle glowing with volatile golden-emerald elixir"),
        ("Pierced Temple War-Censer", "an ornate antique gilded-bronze ceremonial war-censer resting on a carved marble dish, venting delicate curling ribbons of luminous incense-smoke"),
        ("Gilded Brass Armillary Astrolabe", "a masterwork concentric antique-brass celestial astrolabe mounted firmly on a dark marble pedestal with fine engraved geometric rings"),
        ("Gnarled Archmage's Ritual Scepter", "a short commanding scepter of petrified dark ironwood wrapped in tarnished silver wire and crowned by a firmly set multifaceted star-crystal"),
    ],
    "Demons": [
        ("Horned Black-Iron Demon War-Helm", "a terrifying masterwork forged black-iron war-helm crowned with massive sweeping ribbed obsidian horns and fierce furnace glow inside its dark visor-slit"),
        ("Scorched Gargoyle-Wing Buckler", "a heavy angular dark-iron and cracked-basalt war-shield sculpted with folded stone-wing ridges and dull glowing copper seams"),
        ("Serrated Hell-Knight's Greatsword", "a brutal notched dark-iron greatsword with an angular bronze horn-crossguard resting diagonally across a scorched basalt stone altar"),
        ("Cracked Iron Nightmare-Mask", "a sinister sculpted blackened-bronze demon war-mask with swept temple-horns and glowing recessed eye-slits mounted on an iron stand"),
        ("Obsidian Blood-Pact Chalice", "a heavy gothic dark-obsidian and burnished-copper war-chalice engraved with angular infernal bands resting solidly on dark volcanic stone"),
        ("Spiked Pit-Lord's War-Maul", "a colossal hammered dark-iron siege-maul with brutal flanged faces and scorched bronze binding resting heavily upon fractured obsidian rock"),
        ("Triple-Fang Hellhound Collar-Crest", "a heavy forged black-iron and bronze war-gorget studded with three massive curved obsidian fangs resting solidly on cracked slate"),
        ("Charred Infernal War-Standard", "a towering scorched blackened-iron legion standard bearing an angular horned bronze emblem and tattered ember-edged dark cloth"),
    ],
    "Celestials": [
        ("Dawn-Forged Seraphim War-Spear", "a noble gleaming tarnished-gold and polished-steel war-spear resting diagonally across a carved white-alabaster sanctuary plinth with faint warm dawn-gleam"),
        ("Gilded Cathedral Sun-Mirror Shield", "a magnificent round antique-ivory and cathedral-gold war-shield with an embossed sunburst boss resting firmly against a fluted marble column"),
        ("Balanced Brass Arbiter's Scales", "a grand antique tarnished-gold and steel judicial war-scale standing firmly on a carved alabaster base, perfectly balanced with glowing light-weights"),
        ("Astral Dragon-Crest War-Helm", "an exquisite fluted antique-gold and ivory-steel war-helm sculpted with swept stylized draconic wing-crests resting solidly on white stone"),
        ("Ivory-and-Gold Sanctuary War-Banner", "a majestic weathered ivory-linen war-banner hung from a gilded brass crossbar with antique gold embroidery and subtle dawn illumination"),
        ("Eclipsed Ash-Silver Greatsword", "a solemn tarnished moon-silver greatsword with a dark-iron solar-eclipse crossguard resting cleanly across a cracked slate temple step"),
        ("Engraved Gate-Guardian's Key-Halberd", "a towering ceremonial antique-bronze and silver gate-halberd whose ornate shaft resembles a massive sanctuary key resting against carved stone"),
        ("Six-Pointed Seraphic Reliquary Crown", "an ornate masterwork antique-gold and alabaster battle-diadem resting solidly upon a dark-stone cathedral cushion-altar bathed in warm dawn light"),
    ],
    "Giants": [
        ("Colossal Crag-Troll War-Club", "a massive iron-banded petrified ironwood and raw-granite war-maul resting heavily across fractured mountain boulders"),
        ("Cyclops Forge-Master's Anvil-Hammer", "a monumental hammered dark-iron smithing war-hammer resting solidly atop a scarred antique bronze-rimmed stone anvil"),
        ("Rune-Carved Granite Monolith-Shield", "a massive slab-like shield carved from solid grey granite inlaid with oxidized verdigris-copper runes resting upright against a rocky outcrop"),
        ("Ancient Ironwood Root-Scepter", "a colossal gnarled staff-relic of petrified dark ironwood wrapped in thick hammered bronze bands and weathered emerald moss"),
        ("Crowned Storm-Giant's War-Helm", "a huge battered fluted steel-and-bronze titan helmet with heavy brow-guards resting solidly on a stepped stone quarry ledge"),
        ("Four-Ringed Titan Battle-Gauntlet", "a monumental sculpted dark-iron and granite-plated siege-gauntlet resting upright on cracked stone, radiating immense crushing weight"),
        ("Fortress-Keystone Citadel Seal", "a heavy hexagonal carved limestone-and-bronze fortress keystone etched with architectural bastion-reliefs resting on weathered masonry"),
        ("Primordial Elder-Titan's Greataxe", "a legendary colossal double-headed dark-bronze and granite-edged greataxe resting across a massive cracked mountain boulder"),
    ],
    "Hybrids": [
        ("Bronze-Capped Minotaur Labyrinth-Axe", "a massive curved double-headed dark-bronze battle-axe wrapped in scarred hide resting across a weathered stone labyrinth-block"),
        ("Triple-Crest Chimera War-Shield", "an ornate heavy antique-copper and dark-steel war-shield embossed with a fierce three-crested mythic hybrid relief resting on dark rock"),
        ("Gilded Naga Serpent-Glaive", "a sinuous wavy-bladed antique-bronze and steel war-glaive coiled with sculpted metallic scale-filigree resting on mossy carved stone"),
        ("Armored War-Centaur's Barded Lance", "a formidable fluted steel cavalry war-lance and heavy bronze shoulder-pauldron resting diagonally across a ruined stone wall"),
        ("Griffin-Crest Sky-Hunter's Helm", "a sleek sculpted dark-bronze and steel winged war-helm with an angular curved visor-crest resting solidly on a cliffside stone plinth"),
        ("Forged Abyssal Triton War-Trident", "a menacing three-pronged oxidized-bronze and dark-steel sea-trident inlaid with pale pearl-ivory resting across wet coastal basalt"),
        ("Obsidian Scorpion-Taur War-Halberd", "a wicked serrated dark-chitin and forged-iron polearm with curved pincer-guards resting cleanly across a dark sandstone block"),
        ("Sovereign Apex-Hybrid Battle-Standard", "a commanding heavy bronze-and-iron war-standard crowned with an intricate horned-and-winged metallic crest draped in weathered dark cloth"),
    ],
    "Abyssals": [
        ("Void-Dragon Obsidian Fang-Blade", "an eerie jagged dark-obsidian and pale-pewter ceremonial war-blade etched with uncanny geometric fractures resting on black basalt"),
        ("Sunken Kraken-Bronze Nautilus-Relic", "a monumental coiled deep-sea nautilus-shell encased in corroded antique bronze bands and dark steel rivets resting on wet dark stone"),
        ("Cosmic Monolith Optical-Astrolabe", "an unsettling asymmetrical dark-basalt and tarnished-pewter eldritch compass-frame holding a deeply embedded iridescent glass lens"),
        ("Cracked Rift-Mirror Talisman", "an ornate blackened-silver gothic hand-mirror with a web of luminous pale cracks across its dark reflective glass resting on a stone stand"),
        ("Quicksilver Chalice of the Void", "a heavy matte-obsidian vessel brimming with still, mirror-bright dark liquid mercury reflecting eerie pale starlight upon a carved plinth"),
        ("Carapace-Forged Rift War-Gauntlet", "an alien asymmetrical dark-chitin and oxidized-pewter armored gauntlet with elongated geometric plates resting on fractured stone"),
        ("Tattered Voidwing Iron Lantern", "a gaunt angular black-iron eldritch lantern sculpted with sharp geometric wing-fins radiating cold pale star-white light from its core"),
        ("Shattered Star-Stone Obelisk-Seal", "a compact monumental dark-quartz and iron monolith-relic split by luminous golden-white gravitational seams resting solidly in a bronze base"),
    ],
}

# Playstyle atmospheric signature around the Relic (ZERO purple/violet!)
PLAYSTYLE_RELIC_AURA: dict[str, str] = {
    "Pyro": "subtle dry crimson-gold embers and faint furnace heat-shimmer rising gently around the relic",
    "Alpha": "fierce warm amber-bronze battle-light and swirling dust-sparks evoking an unstoppable frontline charge",
    "Bastion": "steady warm gold and cool sapphire-slate protective light rimming the relic's sturdy contours",
    "Sparta": "crisp cold forged-steel silver glints and disciplined slate-blue chiaroscuro lighting",
    "Viper": "faint curling wisps of eerie toxic emerald-amber alchemical vapor or dark crimson gleam along the relic's edges",
    "Tactician": "sharp calculating directional moonlight and subtle antique war-gold highlights across engraved details",
    "Arcane": "delicate crisp glacial sky-blue runic sparks and luminous silver starlight orbiting quietly near the relic",
    "Reaper": "chilling ribbons of pale bone-white and ghostly teal spirit-mist drifting softly upward from the relic",
    "Mirage": "enigmatic pale moon-silver mist and subtle mirror-like phantom light reflections around the relic",
    "Hive": "warm glowing honey-amber resin light with tiny distant luminous swarm-motes drifting softly in the dark backdrop",
}

FORBIDDEN_POSITIVE = [
    "portrait", "portraits", "beak", "feather", "feathers", "driven into", "stuck in a stone",
    "sword in stone", "floating halo", "floating crown", "hovering halo", "hovering crown",
    "wolf", "dog", "cat", "lion", "tiger", "eagle", "owl", "boar", "pig", "buffalo", "gorilla",
    "cockroach", "wasp", "beholder",
]


def generate_clean_blueprint_png(out_path: str) -> None:
    """Generates a razor-clean 1024x1024 geometric circle blueprint (NO cluttered text!) for Gemini."""
    size = 1024
    cx, cy = 512, 512
    outer_r = 461   # Exact 922px diameter matching process_leader_medallion_png!
    inner_r = 439   # Clean 22px slender sculpted medallion ring band

    img = Image.new("RGB", (size, size), (0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Pure #000000 black exterior; subtle warm-grey metallic band showing exact ring width; clean dark slate interior
    draw.ellipse([cx - outer_r, cy - outer_r, cx + outer_r, cy + outer_r], fill=(72, 64, 52), outline=(210, 182, 122), width=3)
    draw.ellipse([cx - inner_r, cy - inner_r, cx + inner_r, cy + inner_r], fill=(20, 22, 26), outline=(140, 124, 92), width=2)

    img.save(out_path, format="PNG")
    print(f"CLEAN_BLUEPRINT_SAVED: {out_path} ({size}x{size}, outer_diam=922px, ring=22px, zero text clutter)")


def main() -> None:
    generate_clean_blueprint_png(BLUEPRINT_PNG)

    cards = json.load(open(CARDS_JSON, encoding="utf-8"))["cards"]
    ar_map = {int(c["id"]): c for c in json.load(open(CARDS_AR_JSON, encoding="utf-8"))["cards"]}
    fam_dna_map = {f["family_key"]: f for f in json.load(open(FAMILIES_DNA_JSON, encoding="utf-8"))["families"]}

    leaders = sorted(
        [c for c in cards if str(c.get("card_type", "")).lower() == "leader" or str(c.get("role", "")).lower() == "leader"],
        key=lambda x: int(x["id"]),
    )
    assert len(leaders) == 80, f"Expected 80 leaders, got {len(leaders)}"

    tribe_counters: dict[str, int] = collections.defaultdict(int)
    records: list[dict[str, Any]] = []

    for c in leaders:
        cid = int(c["id"])
        tribe = str(c["tribe"])
        ps = str(c.get("playstyle") or "Alpha")
        cname = str(c.get("name") or f"Leader #{cid}")
        ar_name = ar_map.get(cid, {}).get("name", "")
        raw_desc = str(c.get("description") or c.get("active_skill") or "").strip()

        tribe_counters[tribe] += 1
        fid = int(c.get("visualFamilyId") or tribe_counters[tribe])
        fam_key = f"{tribe}_F{fid}"
        fam_dna = fam_dna_map[fam_key]

        if cid in UPGRADED_27_RELICS:
            relic_title, relic_desc = UPGRADED_27_RELICS[cid]
        else:
            relic_title, relic_desc = TRIBE_8_RELICS[tribe][(tribe_counters[tribe] - 1) % 8]
        frame_style = TRIBE_FRAME_STYLE[tribe]
        ps_aura = PLAYSTYLE_RELIC_AURA.get(ps, PLAYSTYLE_RELIC_AURA["Alpha"])

        final_prompt = (
            "Generate a strictly 1:1 square image (equal width and height, aspect ratio 1:1) following the EXACT "
            "circular medallion diameter, center, and slender ring thickness of the attached 1024x1024 Blueprint template. "
            "Late-1990s aged dark-fantasy 2D oil and acrylic painting on textured linen canvas (HoMM III / classic 1998 "
            "RPG legendary artifact spirit), heavy visible brushwork, warm antique varnish, dramatic Rembrandt chiaroscuro. "
            f"Legendary Fallen-Commander War-Relic ({tribe} lineage): {relic_desc}. "
            f"Playstyle Atmosphere ({ps}): {ps_aura}, set against a deep dark atmospheric interior backdrop. "
            f"Custom Circular Frame: enclosed cleanly inside a {frame_style} matching the exact ring size and position "
            "of the attached Blueprint (slender, refined, NOT thick or bulky). "
            "Strict Containment & Background: 100% of the relic, weapon tips, bases, mist, and glow MUST stay strictly "
            "INSIDE the circular medallion ring with ZERO pop-out; the entire exterior outside the circular ring MUST be "
            "pure flat #000000 pitch-black with zero smoke, zero glow, and zero gradient. "
            "Exclusions: 100% inanimate relic artifact only—no living creatures, no humans, no faces, no hands, "
            "no floating disconnected crowns or haloes, no purple/violet, no 3D CGI/photo/cartoon/anime, "
            "no modernity/steampunk, no real-world flags/emblems/Egyptian motifs, no text, numbers, or watermarks. "
            "Strictly 1:1 square aspect ratio."
        )
        final_prompt = re.sub(r"\s{2,}", " ", final_prompt).strip()

        pos_part = final_prompt.split("Exclusions:")[0].lower()
        for fw in FORBIDDEN_POSITIVE:
            assert not re.search(rf"\b{re.escape(fw)}\b", pos_part), f"Forbidden term '{fw}' leaked in #{cid}"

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
            "relic_title": relic_title,
            "status_note": f"War-Relic | {fam_key} | {ps} | {relic_title}",
            "visual_identity_summary": f"{tribe} Relic: {relic_title} — {cname} [{ps}]",
            "internal_design_spec": f"Tribe={tribe} | SubFaction={fam_key} | Playstyle={ps}\nRelic: {relic_desc}\nFrame: {frame_style}\nAbility: {raw_desc[:160]}",
            "word_count": len(final_prompt.split()),
            "final_image_prompt": final_prompt,
        })

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Leaders_80_Relics_V5"
    headers = [
        "ID", "Filename", "Card Name", "Type", "Monster Category", "Status",
        "Tribe", "Sub-Faction", "Playstyle", "Relic Artifact",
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
            r["status_note"], r["tribe"], r["family_key"], r["playstyle"], r["relic_title"],
            r["visual_identity_summary"], r["internal_design_spec"], r["word_count"], r["final_image_prompt"],
        ])

    ws.freeze_panes = "A2"
    widths = {
        "A": 8, "B": 12, "C": 26, "D": 10, "E": 12, "F": 40, "G": 12,
        "H": 14, "I": 12, "J": 28, "K": 40, "L": 48, "M": 11, "N": 95,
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
                "blueprint_png": BLUEPRINT_PNG,
                "total_leaders": len(records),
                "unique_relics": len({(r["tribe"], r["relic_title"]) for r in records}),
                "desktop_xlsx": DESKTOP_LEADERS_XLSX,
                "records": records,
            },
            f,
            ensure_ascii=False,
            indent=2,
        )

    wcs = [r["word_count"] for r in records]
    print(f"LEADER_RELICS_V5_GENERATED: {len(records)}/80 | UNIQUE_RELICS: {len({(r['tribe'], r['relic_title']) for r in records})}/80")
    print(f"WORD_COUNT: min={min(wcs)}, avg={sum(wcs)/len(wcs):.1f}, max={max(wcs)}")
    print(f"SAVED_XLSX: {DESKTOP_LEADERS_XLSX}")


if __name__ == "__main__":
    main()
