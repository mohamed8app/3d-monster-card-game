#!/usr/bin/env python3
"""
Generates d:\\deck game\\Environment_Redesign_10_Prompts.xlsx for all 10 Environment cards (IDs 1-10)
preserving each card's iconic portal-opener / elemental-gateway concept WITH a bespoke, ornate,
element-forged full-bleed card frame baked directly into the Vertical 3:4 Portrait artwork.

Unity has been updated to disable the external card_frame_{element}.png overlay on Environment cards,
while retaining the dynamic Top-Center Mana Cost number socket. Each bespoke frame includes a clean,
blank circular top-center medallion socket so the live Mana Cost number sits centered inside it.
"""
import os
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment

ROOT = r"d:\deck game"
OUT_XLSX = os.path.join(ROOT, "Environment_Redesign_10_Prompts.xlsx")

ENV_10 = [
    (
        1, "env_fire.jpg", "Fire", "Fire Arena",
        "a hooded fire-summoner seen from behind in tattered charred robes gripping a twisted ember-crystal staff, standing on a jagged obsidian cliff above glowing magma rivers while raising one hand to open a towering stone archway roaring with swirling volcanic flames and rising sparks",
        "an ornate bespoke volcanic-obsidian and forged dark-bronze full-bleed trading card frame with glowing molten magma fissures, chamfered corner ember-studs, and a clean blank dark-ruby circular medallion socket centered at the very top edge",
    ),
    (
        2, "env_water.jpg", "Water", "Water Arena",
        "a hooded tide-mage seen from behind levitating above crashing nocturnal ocean waves, arms outstretched to summon a colossal swirling bioluminescent teal-and-sapphire whirlpool portal inside an ancient barnacle-encrusted sea-stone archway",
        "an ornate bespoke weathered sea-stone and tarnished moon-silver full-bleed trading card frame carved with flowing wave filigree, pearl-teal corner inlays, and a clean blank deep-sapphire circular medallion socket centered at the very top edge",
    ),
    (
        3, "env_forest.jpg", "Nature", "Nature Arena",
        "a hooded forest-druid seen from behind kneeling amid giant mossy tree roots inside a primeval twilight woodland, pressing glowing emerald palms to the earth as cascading golden-green life spores and radiant blossoms erupt upward into a living archway of intertwined ancient boughs",
        "an ornate bespoke carved dark-oak, intertwined living vines, and antique-bronze full-bleed trading card frame inlaid with subtle glowing emerald leaf-filigree and a clean blank forest-emerald circular medallion socket centered at the very top edge",
    ),
    (
        4, "env_electric.jpg", "Electric", "Electric Arena",
        "a hooded storm-caller seen from behind standing atop a jagged mountain precipice with storm-whipped robes, raising both crackling hands skyward as a blinding jagged bolt of white-blue lightning tears downward from a swirling violet-sapphire tempest vortex overhead",
        "an ornate bespoke storm-forged gunmetal-steel and brushed silver full-bleed trading card frame etched with angular lightning-arc inlays, glowing electric-sapphire corner nodes, and a clean blank storm-sapphire circular medallion socket centered at the very top edge",
    ),
    (
        5, "env_ice.jpg", "Ice", "Ice Arena",
        "a fur-cloaked frost-summoner seen from behind riding a massive armored white dire-wolf along a sheer glacial cliff beneath shimmering emerald-violet aurora skies, extending one gloved hand to open a swirling crystalline frost-vortex portal framed by jagged ice monoliths",
        "an ornate bespoke sculpted glacial-crystal and frosted moon-silver full-bleed trading card frame with sharp geometric ice-facet corners, delicate snowflake-free arcane bevels, and a clean blank frost-blue circular medallion socket centered at the very top edge",
    ),
    (
        6, "env_earth.jpg", "Earth", "Earth Arena",
        "a hooded geomancer seen from behind standing triumphantly atop the shoulders of a colossal mossy stone-and-magma colossus, raising an earthen staff as giant fractured monolith boulders levitate skyward into a swirling golden-amber dust vortex above craggy canyons",
        "an ornate bespoke chiseled dark-granite and hammered antique-bronze full-bleed trading card frame inlaid with glowing amber-quartz bevels, heavy stone corner keystones, and a clean blank dark-amber circular medallion socket centered at the very top edge",
    ),
    (
        7, "env_dark.jpg", "Dark", "Dark Arena",
        "a hooded shadow-warlock seen from behind clutching an ancient iron-clasped grimoire while floating above cracked obsidian flagstones, raising a glowing violet-veined hand to open a towering dark-stone portal swirling with a deep cosmic starless void-nebula vortex",
        "an ornate bespoke gothic blackened-obsidian and tarnished silver-iron full-bleed trading card frame with delicate lancet filigree, subtle glowing amethyst corner gems, and a clean blank dark-amethyst circular medallion socket centered at the very top edge",
    ),
    (
        8, "env_light.jpg", "Light", "Light Arena",
        "a white-and-gold robed radiant arch-cleric seen from behind ascending grand marble temple stairs above sunlit clouds, raising a glowing solar scepter before a towering gilded cathedral archway pouring dazzling beams of celestial dawn-light across the heavens",
        "an ornate bespoke carved ivory-marble and burnished sunlit-gold full-bleed trading card frame with cathedral-arch filigree, pearl-gold corner inlays, and a clean blank radiant-gold circular medallion socket centered at the very top edge",
    ),
    (
        9, "env_air.jpg", "Air", "Air Arena",
        "a hooded wind-monk seen from behind meditating serenely atop a windswept alpine crag as billowing storm-grey ribbons of wind rise into a colossal towering cyclonic tornado funnel sweeping across dramatic cloud-shrouded mountain peaks",
        "an ornate bespoke brushed moon-silver and pale storm-slate full-bleed trading card frame with swept aerodynamic cloud-scroll filigree, crisp chamfered corners, and a clean blank silver-cyan circular medallion socket centered at the very top edge",
    ),
    (
        10, "env_desert.jpg", "Desert", "Desert Arena",
        "a hooded desert nomad-mage seen from behind carrying a glowing brass lantern atop windswept golden dunes, extending one hand to weave swirling golden sand-ribbons into a towering ancient weathered sandstone desert portal archway radiating warm sun-fire (ZERO Pharaonic or Egyptian symbols)",
        "an ornate bespoke carved golden-sandstone and hammered antique-bronze full-bleed trading card frame with intricate geometric desert-carving filigree (ZERO hieroglyphics or Egyptian motifs) and a clean blank burnt-amber circular medallion socket centered at the very top edge",
    ),
]


def main():
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "10 Pre-Framed Environments"
    headers = ["ID", "Filename", "Type", "Element", "Arena Name", "Final Art Prompt"]
    ws.append(headers)

    hdr_fill = PatternFill("solid", fgColor="1E293B")
    hdr_font = Font(bold=True, color="FDE68A", size=11)
    for col in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col)
        cell.fill = hdr_fill
        cell.font = hdr_font
        cell.alignment = Alignment(horizontal="center", vertical="center")

    for cid, fname, elem, name, scene, frame_desc in ENV_10:
        prompt = (
            f"A complete, self-contained classic late-1990s PC dark-fantasy oil painting Environment Arena Card "
            f"(STRICT Vertical 3:4 portrait, w < h, full-bleed edge-to-edge card composition with ZERO outer margin or white background).\n"
            f"Bespoke Built-In Card Frame (MANDATORY): Enclosed seamlessly inside {frame_desc}. "
            f"The frame hugs the very outer edges of the 3:4 rectangle cleanly (thin-to-medium refined architectural border, ~6-8% width, "
            f"leaving 84-88% open central art window), with the top-center circular medallion completely empty and blank inside (ZERO numbers, ZERO letters, ZERO icons inside the top medallion).\n"
            f"Central Scene: Inside the bespoke frame, a sweeping atmospheric masterwork oil painting of {scene}.\n"
            f"Rendering & Lighting: Classic late-1990s dark-fantasy PC oil painting on canvas, rich tactile brushstrokes, "
            f"dramatic chiaroscuro lighting, cohesive color harmony seamlessly uniting the bespoke frame and the elemental portal scene.\n"
            f"Exclusions: NO text, NO card title banner, NO letters, NO numbers, NO stats, NO watermarks, "
            f"NO white margins or drop-shadows outside the card edges, NO children or young teens, "
            f"NO cartoon, NO anime, NO glossy 3D plastic CGI, NO modernity or steampunk tech, NO Pharaonic/Egyptian or real-world symbols."
        )
        ws.append([cid, fname, "Environment", elem, name, prompt])

    widths = [6, 18, 13, 12, 18, 118]
    for col_idx, w in enumerate(widths, 1):
        ws.column_dimensions[openpyxl.utils.get_column_letter(col_idx)].width = w
    for row in ws.iter_rows(min_row=2, max_row=ws.max_row):
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)

    ws.freeze_panes = "A2"
    wb.save(OUT_XLSX)
    print(f"SUCCESS: Generated 10 Pre-Framed Environment Card prompts -> {OUT_XLSX}")


if __name__ == "__main__":
    main()
