# -*- coding: utf-8 -*-
"""
Token Visual DNA Generator — Deck of Veils (V4: All 31 Battlefield Tokens)
Generates all 31 Token artworks (27 newly named tokens + 4 refreshed core tokens)
in the exact late-1990s aged dark-fantasy 2D oil-painting style matching the 800 Monsters.

Outputs:
  - C:\\Users\\mohamed\\Desktop\\شيت_التوكنات_31_V4_Replace.xlsx (Card_Art_Assistant ready -> Resources/Tokens/)
  - d:\\deck game\\Docs\\tokens_visual_manifest.json
"""

from __future__ import annotations

import json
import os
import re

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill

DESKTOP_XLSX = os.path.join(os.path.expanduser("~"), "Desktop", "شيت_التوكنات_31_V4_Replace.xlsx")
MANIFEST_JSON = r"d:\deck game\Docs\tokens_visual_manifest.json"
PROMPT_VERSION = "v4.0-tokens-31-complete"

STYLE_OPEN = (
    "Late-1990s aged dark-fantasy 2D oil and acrylic painting on linen canvas (HoMM III / 1998 tabletop spirit), "
    "warm antique varnish, visible brushwork, dramatic Rembrandt chiaroscuro, vertical 3:4 portrait."
)

FREEDOM = (
    "Creative Expression Freedom: choose the most expressive, character-defining posture, movement, and camera "
    "perspective; solo focal subject (~75% of frame) with instant small-card silhouette clarity."
)

EXCLUSIONS = (
    "Exclusions: no children/teens, no literal cute/household Earth pests or pets, no 3D CGI/photo/cartoon/anime, "
    "no modernity/steampunk, no real-world flags/emblems/Egyptian motifs, no ground magic circles, straps, chains, "
    "rivets, text, frames, or watermarks."
)

# 31 Complete Battlefield Tokens: (id, filename, token_name, tribe, element, stats, visual_concept, setting, palette)
TOKENS_31 = [
    # --- 1. INSECT TOKENS (20) ---
    (9901, "token_apex_larva.jpg", "Apex Larva", "Insects", "Nature", "7/12",
     "a fierce primeval armored chitin grub-horror with overlapping moss-veined bone-plates, serrated emerald mandibles, and hooked fore-claws emerging from dark woodland roots",
     "inside a dim mossy hollow tree-root cavern with shafts of forest twilight",
     "deep walnut-brown chitin, antique verdigris-moss, and pale amber glow"),
    (9902, "token_cryo_larva.jpg", "Cryo-Larva", "Insects", "Ice", "7/10",
     "a rugged frost-plated glacial larva-beast with translucent black-ice dorsal segments, jagged crystal brow-spurs, and cold pale-cyan sensory filaments",
     "within a silent blue-shadowed glacial ice-crevasse lit by crisp winter sun",
     "translucent turquoise permafrost, dark wet slate, and pale alpenglow highlights"),
    (9903, "token_spark_larva.jpg", "Spark Larva", "Insects", "Electric", "6/10",
     "an agile storm-charged chitin nymph armored in oxidized bronze-slate segments with scorched fulgurite-glass dorsal spines humming with subtle static tension",
     "atop dark rain-wet basalt flagstones beneath a distant silver storm-cloud flash",
     "oxidized turquoise-copper, brushed pewter-steel, and crisp white-gold static glints"),
    (9904, "token_brood_beetle.jpg", "Brood Beetle", "Insects", "Nature", "5/9",
     "a compact heavily armored dark-fantasy horn-beetle with fluted bark-toned elytra, twin curved serrated mandibles, and stout clawed legs",
     "on a gnarled moss-covered ancient stone archway inside a misty woodland",
     "autumnal russet-copper, dark ironwood brown, and pale ivory lichen accents"),
    (9905, "token_granite_beetle.jpg", "Granite Beetle", "Insects", "Earth", "7/14",
     "a thick slab-armored tectonic scarab-beetle whose heavy domed carapace is fused from raw grey granite plates and oxidized copper-ochre ore veins",
     "inside a stepped subterranean limestone quarry gallery under warm ochre light",
     "weathered slate-grey granite, raw copper-ochre veins, and deep umber shadows"),
    (9906, "token_radiant_scarab.jpg", "Radiant Scarab", "Insects", "Light", "6/11",
     "a gleaming ceremonial ivory-and-antique-gold armored war-scarab with fluted metallic wing-cases and a sharp curved horn-crest catching bright dawn light",
     "across a sunlit weathered alabaster temple courtyard with warm golden shadows",
     "warm cathedral-gold leaf, polished pale ivory, and rich burnt-umber depth"),
    (9907, "token_ember_spiderling.jpg", "Ember Spiderling", "Insects", "Fire", "5/8",
     "a sleek agile obsidian-chitin arachnid hatchling with slender razor-spurred legs and restrained dry ember-orange warmth pulsing along its dark segmented joints",
     "inside a smoky ruined soot-vaulted stone foundry lit by warm hearth-glow",
     "matte charred obsidian, burnished antique brass, and subtle dry ember accents"),
    (9908, "token_dune_spiderling.jpg", "Dune Spiderling", "Insects", "Sand", "5/9",
     "a lean arid-adapted dark-fantasy desert arachnid armored in wind-scoured terracotta carapace plates and translucent amber desert-glass leg-spurs",
     "along a sun-baked red-sandstone canyon ledge swept by fine golden dust",
     "terracotta-red sandstone, fused amber desert-glass, and cool slate shadows"),
    (9909, "token_earth_weaverling.jpg", "Earth Weaverling", "Insects", "Earth", "5/10",
     "a sturdy burrowing trapdoor-arachnid minion with heavy pebble-textured mineral cephalothorax, thick curved fangs, and dusty ochre silk-strands",
     "at the mouth of a dark subterranean bedrock fissure lined with quartz seams",
     "pale sun-bleached limestone, warm sandstone-ochre, and charcoal-brown shadow"),
    (9910, "token_dread_ant.jpg", "Dread Ant", "Insects", "Dark", "6/10",
     "a grim armored obsidian-and-bone hive-soldier with towering serrated black-iron mandibles, angular horned head-shield, and gaunt six-legged silhouette",
     "inside a hushed moonlit gothic stone crypt shrouded in pale drifting mist",
     "matte ink-black chitin, stark pale lunar-ivory bone, and cold silver rim-light"),
    (9911, "token_frost_ant.jpg", "Frost Ant", "Insects", "Ice", "6/10",
     "a razor-armored permafrost hive-soldier sheathed in pale frost-etched chitin plates, ice-barbed mandibles, and crystalline leg-spurs",
     "across a cracked black-slate frozen mountain viaduct under pale winter clouds",
     "stark ivory-white frost, deep Prussian-indigo black-ice, and tarnished silver"),
    (9912, "token_ember_hornet.jpg", "Ember Hornet", "Insects", "Fire", "6/10",
     "a sleek aristocratic dark-fantasy winged chitin-striker with sculpted smoked-brass armor segments, sharp geometric amber wings, and a curved blade-stinger",
     "inside an abandoned volcanic-ash stone cloister lit by hazy ochre dusk",
     "burnished antique brass, pale ash-grey stone, and restrained crimson-gold gleam"),
    (9913, "token_ember_locust.jpg", "Ember Locust", "Insects", "Fire", "5/8",
     "a gaunt armored cinder-winged leaping chitin-reaper with powerful coiled hind-legs, angular serrated head-crest, and glowing dry heat-seams along its thorax",
     "across a dry cracked clay salt-flat under brooding twilight ash clouds",
     "oxidized bronze, charred terracotta-red chitin, and crisp warm amber rim-light"),
    (9914, "token_frost_wasp.jpg", "Frost Wasp", "Insects", "Ice", "5/8",
     "a razor-fast sculpted glacial chitin-interceptor with four translucent frost-veined geometric wings, slender permafrost-blue armor, and bladed forelimbs",
     "inside a frost-rimed ruined abbey archway hanging with sharp icicles",
     "translucent sea-green glacial crystal, frosted pewter steel, and rose-gold twilight"),
    (9915, "token_gale_wasp.jpg", "Gale Wasp", "Insects", "Air", "6/9",
     "an aerodynamic storm-silver winged chitin-dart with swept keel-shaped gunmetal armor plates and razor translucent wings slicing clean pale wind-ribbons",
     "high above a dizzying misty mountain bridge swept by bright highland clouds",
     "bright sunlit cloud-white, cool highland-slate grey, and brushed antique silver"),
    (9916, "token_tide_wasp.jpg", "Tide Wasp", "Insects", "Water", "5/9",
     "a sleek pressure-armored sea-chitin skirmisher with iridescent wet dark-jade carapace, translucent fin-veined wings, and pale bioluminescent depth-markings",
     "inside a dim flooded sunken marble colonnade lit by pale underwater shafts",
     "weathered oxidized verdigris-bronze, pale pearl-ivory, and deep stormy teal"),
    (9917, "token_venom_wasp.jpg", "Venom Wasp", "Insects", "Nature", "6/9",
     "a sinister thorn-crested forest chitin-assassin with dark olive-bronze sculpted armor, narrow leaf-veined wings, and a gleaming toxic-emerald stinger-blade",
     "within an overgrown shadowed stone ruin tangled in dark forest briars",
     "deep forest-emerald patina, dark ironwood brown, and eerie pale amber-green glow"),
    (9918, "token_frost_mite.jpg", "Frost Mite", "Insects", "Ice", "4/8",
     "a compact jagged crystalline-shelled permafrost arthropod-minion with interlocking white-ice carapace ridges and sharp hooked gripping claws",
     "inside a narrow cold subterranean frost-crypt lined with ancient frozen stone",
     "bleached tundra-bone ivory, cold iron-grey stone, and crisp cyan frost highlights"),
    (9919, "token_sand_mite.jpg", "Sand Mite", "Insects", "Sand", "4/8",
     "a compact heavy-shelled desert obsidian-and-sandstone burrow-arthropod with fluted ochre carapace plates and fused amber desert-glass pincers",
     "inside a half-buried weathered sandstone archway filled with dry golden silt",
     "pale sun-bleached chalk-ivory, warm honey-gold sandstone, and deep umber shadow"),
    (9920, "token_sand_centipede.jpg", "Sand Centipede", "Insects", "Sand", "6/10",
     "a sinuous segmented desert chitin-stalker with interlocking burnt-sienna armor rings, sweeping hooked legs, and jagged amber-glass venom mandibles",
     "along a wind-carved terracotta desert canyon wall under dramatic low sunlight",
     "deep burnt-sienna, tarnished antique bronze, and pale dry ochre dust"),

    # --- 2. NATURE & BEAST TOKENS (3) ---
    (9921, "token_nature_sprout.jpg", "Nature Sprout", "Nature", "Nature", "4/8",
     "a fierce compact primeval wood-spirit sapling-guardian woven from gnarled dark ironwood roots, mossy bark-plates, and glowing amber knot-eyes",
     "inside a sun-dappled ancient redwood grove floor carpeted in moss and ferns",
     "deep walnut heartwood, russet-copper moss, and warm golden canopy shafts"),
    (9922, "token_toxic_ooze.jpg", "Toxic Ooze", "Nature", "Nature", "4/9",
     "a sinister semi-translucent dark-emerald and tar-amber alchemical swamp-slime horror studded with absorbed thorny twigs and bubbling corrosive mist",
     "within a misty sunken woodland fen choked with ancient gnarled roots",
     "rich bog-emerald patina, dark peat-umber, and eerie pale chartreuse highlights"),
    (9923, "token_wild_cub.jpg", "Wild Cub", "Beasts", "Nature", "5/8",
     "a fierce compact primeval woodland drake-hatchling with overlapping moss-tinted reptilian bark-scales, a sweeping curved thorn-horn brow-crest, sunken glowing amber eyes, and jagged prehistoric claws emerging from dark brambles",
     "atop gnarled mossy ancient forest roots inside a misty twilight ravine",
     "deep forest-emerald scales, dark walnut-bark plates, and warm amber twilight rim-light"),

    # --- 3. ABYSSAL, DEMON & AMBUSH TOKENS (4) ---
    (9924, "token_abyssal_ooze.jpg", "Abyssal Ooze", "Abyssals", "Dark", "3/6",
     "an eerie shifting quicksilver-and-obsidian eldritch ooze-entity with glossy reflective liquid flanks, half-formed pale bone-crests, and cold glowing pinpoint eyes",
     "inside a hushed pitch-dark obsidian cavern lit by a cold silver skylight",
     "mirror-bright dark mercury, matte ink-black shadow, and pale lunar silver"),
    (9925, "token_mirror_shard.jpg", "Mirror Shard", "Abyssals", "Dark", "3/5",
     "an unsettling translucent phantom-echo entity sculpted from jagged hovering shards of dark smoked-silver glass and shifting liquid mercury forming a gaunt faceless spectral torso with hollow luminous pale eyes",
     "materializing inside a shadowed gothic stone sanctuary filled with cold drifting silver fog",
     "tarnished antique silver, smoked reflective obsidian-glass, and pale pearl-white chiaroscuro"),
    (9926, "token_imp_spy.jpg", "Imp Spy", "Demons", "Dark", "1/4",
     "a gaunt sinister horned shadow-fiend scout with swept obsidian horns, wicked sly closed-mouth grin, glowing amber eyes, and tattered smoky wings crouching stealthily",
     "perched in the high dark rafters of a candlelit stone dungeon corridor",
     "matte charcoal hide, tarnished bronze accents, and warm distant torchlight"),
    (9927, "token_swarm_ambush.jpg", "Swarm Ambush", "Insects", "Dark", "5/8",
     "a razor-lean nocturnal obsidian-chitin ambush-stalker emerging suddenly from a dark crevice with twin hooked scythe-forelimbs and luminous amber eyes",
     "bursting from a narrow shadowed crack in ancient mossy dungeon flagstones",
     "glossy pitch-black chitin, weathered antique copper, and stark chiaroscuro"),

    # --- 4. REFRESHED CORE TOKENS (4 — replacing old Resources/Tokens) ---
    (9928, "token_stone_wall.jpg", "Stone Wall", "Neutral", "Earth", "0/12",
     "a rugged, completely inanimate battle-scarred defensive barricade wall of massive interlocked raw grey granite blocks braced across a rocky pass (zero living creatures)",
     "sealing a dusty dark mountain canyon corridor under moody overcast skies",
     "cool weathered slate-grey granite, warm ochre dust, and deep umber shadows"),
    (9929, "token_goat.jpg", "Cursed Hex-Effigy", "Neutral", "Dark", "1/1",
     "a tiny fragile cursed dark-fantasy hex-effigy construct made of cracked pale clay, withered twisted twigs, and a chipped weathered stone mask leaking faint dim ash-grey curse-smoke, looking unmistakably frail and stripped of power",
     "standing alone on cracked mossy flagstones in bleak overcast twilight ruins",
     "pale cracked clay-ivory, weathered dark umber, and dim pale-grey curse mist"),
    (9930, "spy_parasite.jpg", "Spy Parasite", "Abyssals", "Dark", "0/4",
     "a sinister translucent bone-and-obsidian eldritch spy-parasite clinging silently to dark stone, pulsing with a faint cold pale-teal sensory core that siphons energy",
     "clinging inside the shadowed underside of a damp ancient stone archway",
     "matte obsidian chitin, bleached bone-ivory, and eerie ghostly-teal gleam"),
    (9931, "spy_saboteur.jpg", "Spy Saboteur", "Demons", "Dark", "0/4",
     "a hooded faceless dark-fantasy shadow-saboteur phantom draped in ink-black tatters holding a cracked smoking bronze glyph-seal to sabotage enemy lines",
     "lurking within a foggy midnight castle alleyway under cold veiled moonlight",
     "deep velvety charcoal, smoked antique bronze, and pale silver-grey mist"),
]


def main() -> None:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Tokens_31_V4"
    headers = [
        "ID", "Filename", "Card Name", "Type", "Monster Category", "Status",
        "Tribe", "Element", "Stats", "Word Count", "Final Art Prompt",
    ]
    ws.append(headers)
    hfill = PatternFill("solid", fgColor="1F2937")
    hfont = Font(bold=True, color="FFFFFF", size=11)
    for col_i in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col_i)
        cell.fill = hfill
        cell.font = hfont
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    records = []
    for cid, fname, name, tribe, elem, stats, concept, setting, palette in TOKENS_31:
        prompt = re.sub(
            r"\s{2,}",
            " ",
            f"{STYLE_OPEN} Battlefield Token ({tribe} / {elem}): {concept}. Setting: {setting}. "
            f"Color & material palette: {palette}. {FREEDOM} {EXCLUSIONS}",
        ).strip()
        wc = len(prompt.split())
        status = f"Token | {tribe} | {elem} | {stats} -> Resources/Tokens/{fname}"
        ws.append([cid, fname, name, "Token", "Token", status, tribe, elem, stats, wc, prompt])
        records.append({
            "id": cid, "filename": fname, "name": name, "tribe": tribe, "element": elem,
            "stats": stats, "word_count": wc, "prompt": prompt,
        })

    ws.freeze_panes = "A2"
    widths = {"A": 8, "B": 26, "C": 20, "D": 9, "E": 12, "F": 44, "G": 11, "H": 10, "I": 8, "J": 11, "K": 95}
    for col, w in widths.items():
        ws.column_dimensions[col].width = w
    for row_i in range(2, ws.max_row + 1):
        for col_i in range(1, len(headers) + 1):
            ws.cell(row=row_i, column=col_i).alignment = Alignment(vertical="top", wrap_text=True)

    wb.save(DESKTOP_XLSX)
    with open(MANIFEST_JSON, "w", encoding="utf-8") as f:
        json.dump({"prompt_version": PROMPT_VERSION, "total_tokens": len(records), "records": records}, f, ensure_ascii=False, indent=2)

    wcs = [r["word_count"] for r in records]
    print(f"TOKENS_GENERATED: {len(records)}/31 | WORD_COUNT: min={min(wcs)}, avg={sum(wcs)/len(wcs):.1f}, max={max(wcs)}")
    print(f"SAVED_XLSX: {DESKTOP_XLSX}")


if __name__ == "__main__":
    main()
