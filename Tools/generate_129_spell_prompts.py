#!/usr/bin/env python3
"""
Generates d:\deck game\Spell_129_Updated_Prompts.xlsx for all 141 updated Spell cards
with 141 100%-UNIQUE bespoke antique dip-pen grimoire visual motifs (ZERO repetition).
Synced 100% with MonsterArtLoader.cs Scroll Categories (Attack / Curse / Buff / Utility).
"""
import json
import os
import subprocess
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment

ROOT = r"d:\deck game"
SRC_JSON = os.path.join(ROOT, "UnityGame", "Assets", "Resources", "cards_10000.json")
OUT_XLSX = os.path.join(ROOT, "Spell_129_Updated_Prompts.xlsx")

PAPER_SPEC = {
    "Attack": ("#E7CA97", "warm antique parchment (#E7CA97) with dark sepia dip-pen ink and"),
    "Curse": ("#5C5756", "dark charcoal-obsidian parchment (#5C5756) with bright bone-ivory and silver etched ink and"),
    "Buff": ("#E0E3CD", "soft sage-ivory parchment (#E0E3CD) with dark sepia-bronze dip-pen ink and"),
    "Utility": ("#D4DDE4", "cool slate-parchment (#D4DDE4) with crisp charcoal-indigo dip-pen ink and"),
}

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

SIGIL_FRAMES = [
    "concentric octagonal astrolabe rings with fine compass ticks",
    "interlocking double diamond seal geometry with celestial corner nodes",
    "triple-ringed alchemical brass-style planetary orbit lines",
    "hexagonal arcane lattice arcs with delicate geometric marginalia",
    "crescent lunar-phase wheel with radiating meridian lines",
    "triangular triad sigil frame with balanced counterweight circles",
    "ornate Gothic rose-window tracery ring with fine stippled dots",
    "twin vertical rune-pillar borders framing a central circular seal",
    "spiraling Fibonacci vortex geometry with fine crosshatched corners",
    "star-compass mandala with eight pointed astrolabe needles",
]

# 141 100%-UNIQUE bespoke (glow, central_motif) tailored to each Spell's exact NEW ability
BESPOKE_141 = {
    171: ("glacial ice-blue luminous glow", "a single luminous teardrop freezing mid-air inside a sharp hexagonal frost crystal"),
    173: ("silver-amethyst arcane glow", "a flowing ribbon of liquid quicksilver coiling tightly around a sealed brass bell"),
    174: ("smoldering violet-amber glow", "a heavy iron rune-padlock clamping shut a cracked sapphire mana-crystal siphon"),
    177: ("crimson-gold spark glow", "two armored gauntlets gripping crossed broadswords locked hilt-to-hilt in a clash"),
    178: ("deep sapphire-indigo vortex glow", "a spiraling gravitational singularity pulling three floating rune monoliths inward"),
    182: ("molten bronze-violet glow", "an antique brass balance scale weighing down a chained spellbook with heavy iron weights"),
    183: ("spectral emerald-teal glow", "an ornate oval soul-mirror projecting a rising ghostly warrior silhouette from mist"),
    184: ("electric sapphire-starlight glow", "twin resonant silver tuning forks emitting overlapping double arcane shockwave rings"),
    187: ("crimson-violet curse glow", "a cracked ruby heart pierced by a backward-flying spectral retribution dagger"),
    189: ("crimson-ember blood glow", "a shattered golden harp whose snapped strings transform into barbed bleeding thorns"),
    192: ("amethyst-silver hush glow", "a crystalline fountain basin frozen silent beneath a veil of crossed rune-seals"),
    194: ("crimson-sapphire bolt glow", "a jagged crimson spear-beam piercing straight through a distant crowned war-banner"),
    197: ("spectral jade-gold glow", "a cracked stone crypt archway opening to let a radiant winged spirit ascend"),
    199: ("warm golden-emerald glow", "twin twin-arch summoning gates birthing two armored sentinel crests side by side"),
    200: ("pale bone-crimson harvest glow", "a sweeping crescent reaper-scythe reaping fragile stone shields into drifting ash"),
    201: ("fiery bronze-crimson glow", "a barbed iron javelin trailing ember sparks into a fractured commander's crest"),
    206: ("icy amethyst-violet glow", "a frost-rimmed silver needle pinning a roaring beast's shadow jaw shut"),
    207: ("deep indigo-silver lock glow", "an intricate clockwork memory-vault locked by three turning keyhole runes"),
    208: ("warm molten bronze-gold glow", "a glowing battle-standard passing an incandescent ember-blade to a smaller shield"),
    210: ("glacial-cyan to pure-gold glow", "a swirling purification chalice transmuting dark thorn-vines into bright mana droplets"),
    212: ("blazing crimson-orange glow", "five jagged flaming meteor stones plunging through storm clouds toward the earth"),
    214: ("crimson-violet spectral glow", "two intertwined rune-chains binding a knight's helm and a beast's skull together"),
    215: ("smoldering ember-violet glow", "a cracked obsidian hourglass storing crimson impact sparks and firing them upward"),
    217: ("iridescent emerald-gold glow", "a chrysalis of golden light splitting open to reveal a towering horned titan silhouette"),
    218: ("pale silver-violet dispel glow", "a sweeping arcane broom of pale light stripping glowing armor plates off enemy silhouettes"),
    220: ("warm radiant gold-ivory glow", "a domed sanctuary bell projecting a shimmering golden barrier over five small shields"),
    221: ("fiery crimson-ember glow", "a coiled whip of serrated arcane fire snapping down onto a single stone target"),
    222: ("eerie violet-emerald glow", "a carved wooden marionette crossbeam with taut silver threads forcing two blades to clash"),
    223: ("electric sapphire-crimson glow", "a sweeping horizontal shockwave crescent cleaving through three aligned stone pillars"),
    225: ("molten amber-crimson glow", "an enormous stone war-hammer crashing down to send radial shockwaves across a wide circle"),
    226: ("void-crimson annihilation glow", "a towering beam of dark crimson lightning obliterating a crowned juggernaut silhouette"),
    228: ("spectral teal-silver glow", "a skeleton-key lantern lifting an armored relic card upward out of an open tomb"),
    230: ("electric starlight-gold glow", "a gilded astrolabe telescope pulling the brightest colossal crown-rune from a deck stack"),
    234: ("radiant phoenix-gold glow", "an ornate crystal phial glowing with a suspended phoenix feather over rising ash"),
    237: ("warm amber-gold shield glow", "a heavily dented kite shield held upright by radiant golden hands refusing to shatter"),
    238: ("sapphire-teal kinetic glow", "twin curved directional arrows orbiting two swapped chess-like knight crests"),
    240: ("crimson-amber warning glow", "an overflowing arcane cauldron erupting with punitive firebolts as excess cards spill out"),
    242: ("soft pearl-cyan stasis glow", "a translucent crystalline cocoon wrapping a resting knight in serene unbreakable light"),
    243: ("acid-emerald & silver glow", "a horned mandragora root-totem stripping ornate crowns back to bare stone outlines"),
    245: ("blazing sapphire-crimson glow", "an unspent mana prism igniting from within and exploding outward in searing fire"),
    246: ("fiery crimson-bronze glow", "a massive spiked iron mace smashing a wax-sealed covenant stone tablet in half"),
    248: ("spectral sapphire-violet glow", "a translucent phantom hand lifting a glowing scroll out of a rival's open grimoire"),
    250: ("volcanic molten-orange glow", "a roaring fissure volcano spewing an upward pillar of magma toward a distant crown"),
    251: ("ashen crimson-teal glow", "a cracked urn of bone-ash detonating in a chain reaction of fiery skull-sparks"),
    252: ("blinding solar-crimson glow", "a radiant sun-blade shattering itself into a focused beam of pure solar destruction"),
    253: ("cataclysmic ember-crimson glow", "multiple burning fuse-seals converging into a single blinding core detonation"),
    257: ("crisp sapphire-starlight glow", "a single luminous quill drawing a glowing star-card out of a swirling inkwell"),
    264: ("emerald-gold mirror glow", "a thorny briar-rimmed convex shield bouncing jagged crimson arrows straight back"),
    266: ("earthy emerald-amber glow", "thick gnarled thorny bramble roots erupting from stone to entangle a beast's legs"),
    267: ("toxic acid-crimson glow", "a curved obsidian serpent-fang dripping glowing venom onto a single cracked target"),
    268: ("crimson-scarlet twin glow", "twin parallel jagged claw-blades slicing downward leaving twin glowing red arcs"),
    269: ("crimson-violet curse-bolt glow", "a twisted thorny bolt curving around shields to strike a distant crown sigil"),
    270: ("acid-green & crimson glow", "a wide sweeping crescent wave of venomous mist washing over a row of silhouettes"),
    271: ("crimson-violet link glow", "two enemy masks joined by a glowing barbed nerve-cord pulsing with shared pain"),
    272: ("bright sapphire-bronze glow", "an ornate twin-bulb hourglass flipping upside-down with upward-flowing blue sand"),
    273: ("crimson-gold slayer glow", "a colossal greatsword cleaving straight down through the chest of a towering giant shadow"),
    274: ("crimson-scarlet rain glow", "a dense vertical downpour of razor-sharp ruby shards piercing a single target"),
    275: ("toxic-amber corrosive glow", "a bubbling alchemical retort pouring a searing stream onto a royal crown emblem"),
    277: ("warm emerald-gold healing glow", "a blooming lotus chalice radiating concentric waves of restorative golden mist"),
    279: ("radiant gold-crimson surge glow", "a roaring lion-crest expanding into a colossal double-sized silhouette of pure gold"),
    280: ("deep crimson blood-mist glow", "a swirling crimson cyclone of razor-petals lacerating an entire frontline"),
    281: ("balanced silver-emerald glow", "an alchemical leveling compass flattening tall and short pillars to identical height"),
    282: ("toxic green-crimson contagion glow", "a bursting plague-vial sending glowing spore-arcs leaping from one mask to its neighbors"),
    283: ("electric sapphire-violet glow", "four forked lightning bolts striking randomly across four scattered target runes"),
    284: ("spectral emerald-cyan glow", "a glowing necromantic bell tolling above a cracked grave-slab as a spirit rises"),
    286: ("violet-crimson mind glow", "a horned psychic crown projecting hypnotic rings into a bewildered warrior's helm"),
    287: ("toxic acid-green cloud glow", "a skull-shaped censer billowing thick luminescent green poison mist across the field"),
    288: ("sapphire-starlight dual glow", "two fanned arcane cards emerging simultaneously from a glowing celestial portal"),
    289: ("bubbling neon-acid glow", "a twin-necked alchemical flask pouring glowing green catalyst onto bubbling poison drops"),
    293: ("ashen crimson-gold glow", "a sacrificial altar dagger cutting a glowing red covenant ribbon to free an imprisoned seal"),
    298: ("silver-violet barrier glow", "crossed iron warning-spears and a glowing hexagonal seal blocking an empty stone pedestal"),
    300: ("pale bone-violet omen glow", "a tolling obsidian sundial casting a shadow scythe over a marked creature's hourglass"),
    301: ("cold steel-crimson glow", "a sharp executioner's axe severing a fragile cracked-porcelain shield in one stroke"),
    303: ("golden-sapphire lance glow", "a winged spear-tip phasing cleanly past towering fortress walls toward a distant crown"),
    307: ("silver-amethyst mirror glow", "an octagonal rune-mirror deflecting a purple spell-bolt straight back to its caster"),
    309: ("icy sapphire-emerald glow", "a tall crystal prism duplicating an enemy warrior's reflection into a solid ally"),
    312: ("molten bronze-crimson glow", "a massive jagged iron ram-head shattering an ornate stone fortress barrier into rubble"),
    313: ("electric sapphire-gold star glow", "six dazzling star-bolts raining down from a fractured constellation ring"),
    317: ("radiant gold-silver balance glow", "an ornate beam scale bringing two opposing knight silhouettes to exact equal stature"),
    318: ("bright sapphire-starlight glow", "three luminous rune-cards fanning out from an open celestial grimoire"),
    319: ("silver-violet restraint glow", "heavy stone-iron gauntlets locking around a warrior's sword-arm and scabbard"),
    321: ("earthy bronze-emerald glow", "four heavy iron ground-anchors pinning four leaping shadow silhouettes to the floor"),
    322: ("soft emerald-gold cloak glow", "a hooded sanctuary cloak weaving warm golden light around a scarred crown"),
    323: ("misty sapphire-violet glow", "a swirling mist-lasso yanking a distant flank silhouette into the center sigil"),
    324: ("golden-amber bastion glow", "a towering horned shield-emblem planting itself firmly in front of smaller crests"),
    325: ("warm fiery-gold edge glow", "a whetstone wheel showering bright golden sparks across a gleaming longsword"),
    329: ("sapphire-silver arcane glow", "an arcane abacus sliding glowing mana beads downward to lighten a row of scrolls"),
    330: ("soft emerald-cyan rewind glow", "a luminous celestial dial spinning counterclockwise to mend a cracked shield whole"),
    332: ("spectral teal-indigo glow", "a ghostly raven carrying a fallen enemy's glowing crest out of a misty tomb"),
    336: ("crimson-scarlet card-slash glow", "a fanned deck of sharp metallic cards slicing crimson slashes across enemy armor"),
    341: ("radiant gold-sapphire ward glow", "a luminous dome of runic glass deflecting incoming violet spell-arrows harmlessly"),
    342: ("void-crimson obliteration glow", "a swirling vortex of dark blades disintegrating a single armored silhouette into dust"),
    345: ("bright golden-amber banner glow", "a raised battle-standard projecting glowing golden spearheads above an entire row"),
    346: ("violet-silver wind-banish glow", "twin swirling gale-vortices lifting two enemy silhouettes back into mist"),
    353: ("fiery gold-crimson glass glow", "a dazzling razor-sharp crystal sword burning brightly atop a paper-thin cracked shield"),
    356: ("warm bronze-emerald shell glow", "a massive layered tortoise-carapace fortress dome encasing a crouched warrior"),
    363: ("twisted violet-amber swap glow", "two opposite-colored soul spheres trading places inside a figure-eight rune knot"),
    368: ("amber-crimson snare glow", "a concealed jawed rune-trap glowing beneath loose flagstones in an empty lane"),
    369: ("emerald-indigo twin split glow", "a single warrior silhouette cleaving cleanly into two identical side-by-side twins"),
    373: ("glacial ice-blue blizzard glow", "a howling frost-ring encasing an entire row of monster silhouettes in jagged ice"),
    377: ("bright amber-gold surge glow", "a blazing temporary aura-blade flaring twice its normal size for one decisive strike"),
    379: ("amethyst-emerald whimsy glow", "a swirling polymorph vortex turning a towering horned demon silhouette into a tiny fluffy sheep"),
    381: ("warm gold-bronze twin glow", "two massive tower-shields interlocking side by side to guard a vulnerable rear line"),
    384: ("electric cyan-gold mana glow", "two glowing diamond mana-shards crackling with fresh temporary energy"),
    386: ("crimson-violet whisper glow", "a ghostly skull exhaling a focused bolt of dark crimson energy at a single foe"),
    389: ("radiant cyan-sapphire mana glow", "three luminous crystal mana-shards rising in a triad from a swirling aether pool"),
    393: ("heavy bronze-violet gravity glow", "crushing downward gravitational rings flattening a row of monstrous silhouettes' weapons"),
    394: ("dark crimson-scarlet swarm glow", "dozens of crimson blood-leeches multiplying across bleeding wound-runes"),
    397: ("sapphire-gold permanent glow", "an expanding golden-rimmed aether vessel permanently widening to hold two extra stars"),
    399: ("sage-gold fortification glow", "a sculpted stone monolith shield rising around an allied warrior in gleaming gold"),
    409: ("warm golden-emerald triad glow", "three glowing summoning circles igniting simultaneously in three empty arena lanes"),
    410: ("toxic violet-green ambush glow", "a spiked parasitic pod burrowing beneath an empty enemy pedestal with glowing eyes"),
    411: ("crimson-gold mercy glow", "a gleaming golden guillotine blade falling swiftly beside a single fluttering card"),
    412: ("fiery amber-gold edge glow", "an enchanted forge-anvil tempering a broadsword with glowing permanent runes"),
    416: ("pure pearl-gold immunity glow", "a radiant halo of six cleansing feathers shielding a warrior from fire, frost, and venom"),
    417: ("cataclysmic teal-crimson flood glow", "a towering tidal wave of dark arcane water sweeping every monster off the board"),
    420: ("warm golden-amber mend glow", "an ornate royal goblet overflowing with golden nectar onto a cracked crown"),
    421: ("iridescent bronze-cyan flip glow", "an inverted sword-and-shield emblem rotating 180 degrees inside a gear-ring"),
    422: ("electric cyan-gold eye glow", "an all-seeing astral eye crystalizing a single permanent mana-gem at its pupil"),
    425: ("warm gold-orange twin glow", "twin crossed war-axes radiating permanent golden battle-runes across a row"),
    427: ("glacial cyan-silver twin glow", "twin jagged icicle spears piercing and freezing two flank silhouettes simultaneously"),
    429: ("molten amber-crimson quake glow", "a shattering tectonic fault-line erupting upward beneath every pillar on the battlefield"),
    431: ("crimson-steel cull glow", "twin crescent daggers swiftly striking down the two smallest cracked silhouettes"),
    433: ("blazing sapphire-crimson arc glow", "a massive conductor's baton unleashing a concentrated thunderbolt of pure magic"),
    437: ("toxic acid-emerald tempo glow", "a rhythmic double-metronome spraying glowing emerald venom drops across a row"),
    439: ("electric starlight-indigo scry glow", "an astral crystal lens illuminating three hovering cards and drawing two toward a hand"),
    440: ("crimson-iron weaking glow", "heavy notched shackles snapping onto a giant's broadsword to permanently dull its edge"),
    442: ("warm sage-gold sage glow", "an ancient illuminated scroll unrolling a protective aura-seal against all curses"),
    443: ("silver-violet gale-return glow", "a swirling cyclone lifting a single enemy warrior upward back into mist"),
    446: ("bright cyan-gold spark glow", "a lightning-fast alchemical converter turning a spark into two glowing mana crystals"),
    447: ("crimson-ink bleed glow", "an antique dip-pen nib stabbing downward to spill ten crimson ink-blood drops"),
    450: ("misty silver-gold decoy glow", "a hollow cloaked shadow-puppet standing boldly ahead of a hidden ally to take the blow"),
    452: ("glacial ice-blue salvage glow", "a salvaged frost-rune crystal snapping shut around a single charging monster"),
    453: ("amethyst-silver hush wave glow", "a concentric wave of silent silver ripples extinguishing every roaring mouth-sigil"),
    454: ("radiant cyan-sapphire flood glow", "an overflowing ancient wellspring permanently filling two ornate golden mana chalices"),
    455: ("violet-crimson mind-bolt glow", "a fractured psychic crown firing jagged bolts for every card held in a rival hand"),
    460: ("indigo-silver return glow", "an arcane vortex folding an enemy warrior straight back onto the top of a closed deck"),
    463: ("sapphire-teal rescue glow", "a luminous golden tether pulling an injured allied knight safely back to hand"),
    467: ("brilliant cyan-gold aether glow", "a radiant twin-core aether star expanding permanently above an arcane altar"),
    469: ("amethyst-crimson cleave glow", "a razor-sharp violet crescent slicing a massive granite shield cleanly in half"),
    470: ("electric starlight-violet tutor glow", "an infinite spiral of glowing star-scrolls delivering one chosen spell into an open palm"),
}


def get_unity_category(v2_ops_json: str) -> str:
    kind = ""
    try:
        kind = json.loads(v2_ops_json or "{}").get("kind", "")
    except Exception:
        kind = ""
    if kind in ATTACK_KINDS:
        return "Attack"
    if kind in CURSE_KINDS:
        return "Curse"
    if kind in BUFF_KINDS:
        return "Buff"
    return "Utility"


def main():
    cur = json.loads(open(SRC_JSON, encoding="utf-8").read())
    cur_spells = {c["id"]: c for c in cur["cards"] if c.get("cardType") == 1}
    old_raw = subprocess.check_output(["git", "show", "HEAD:UnityGame/Assets/Resources/cards_10000.json"], cwd=ROOT)
    old = json.loads(old_raw.decode("utf-8"))
    old_spells = {c["id"]: c for c in old["cards"] if c.get("cardType") == 1}

    # Verify 100% uniqueness of central motifs
    motifs = [v[1] for v in BESPOKE_141.values()]
    assert len(motifs) == len(set(motifs)) == 141, f"Duplicate motifs found! {len(motifs)} vs {len(set(motifs))}"

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "141 Unique Spell Prompts"
    headers = ["ID", "Name", "Type", "Category", "Paper Hex", "Playstyle", "Cost", "New Ability", "Old Ability", "Clean Prompt"]
    ws.append(headers)

    hdr_fill = PatternFill("solid", fgColor="1E293B")
    hdr_font = Font(bold=True, color="FDE68A", size=11)
    for col in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col)
        cell.fill = hdr_fill
        cell.font = hdr_font
        cell.alignment = Alignment(horizontal="center", vertical="center")

    cats = {}
    for idx, cid in enumerate(sorted(BESPOKE_141.keys())):
        c = cur_spells[cid]
        o = old_spells.get(cid, {})
        cat = get_unity_category(c.get("v2_ops_json", ""))
        cats[cat] = cats.get(cat, 0) + 1
        paper_hex, paper_desc = PAPER_SPEC[cat]
        glow, motif = BESPOKE_141[cid]
        sigil_frame = SIGIL_FRAMES[idx % len(SIGIL_FRAMES)]

        prompt = (
            f"Vertical 3:4 portrait antique dip-pen grimoire spell illustration on {paper_desc} {glow}. "
            f"Unique central focal subject (68% frame): {motif}, clearly illustrating the spell's effect ({c['description']}). "
            f"Surrounded by {sigil_frame} and non-readable ancient runic marginalia. "
            f"Clean uniform parchment margins with ZERO dark outer vignette, ZERO readable English or Arabic letters, "
            f"ZERO Pharaonic or modern icons, and crisp hand-inked crosshatching."
        )

        ws.append([
            cid,
            c["name"],
            "Spell",
            cat,
            paper_hex,
            c.get("playstyle", ""),
            c.get("cost", 1),
            c["description"],
            o.get("description", ""),
            prompt,
        ])

    widths = [8, 22, 10, 12, 12, 12, 8, 48, 44, 96]
    for idx, w in enumerate(widths, 1):
        ws.column_dimensions[openpyxl.utils.get_column_letter(idx)].width = w

    for row in ws.iter_rows(min_row=2, max_row=ws.max_row):
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)

    wb.save(OUT_XLSX)
    print(f"Saved 141 100%-UNIQUE Spell prompts -> {OUT_XLSX}")
    print("Categories:", cats)


if __name__ == "__main__":
    main()
