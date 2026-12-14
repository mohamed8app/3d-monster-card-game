# Deck of Veils — Phase 2: Battle Screen UI Prompt Pack (`Polished Black Marble & Matte Moon-Silver`)

> **النظام المعتمد نهائياً:**
> * **الخامة الموحّدة:** رخام أسود مصقول بعروق فضية-رمادية خفيفة جداً + إطارات فضة قمرية مطفية مشطوفة الزوايا (`Clean 45-Degree Chamfered Edges`) + وهج داخلي ناعم.
> * **0% برمجة في الأشكال:** كل قطعة في شاشة المعركة لها تصميم AI مخصص (زر سحب الورق، مكان خروج الكروت، مكان حرق الورق، صحة اللاعبين الأخضر والأحمر، القائد، Mana/Aether، إنهاء الدور، العهد، البيئة، الـ Inspector، الشارات، والحالات).
> * **التوليد على خلفية سوداء صافية `#000000` (ممنوع الأبيض `#FFFFFF` نهائياً!):** عشان القص والدمج يطلعوا بـ **ظل داكن ناعم طبيعي** فوق البيئات الـ 30 بدون أي حواف بيضاء للأبد.
> * **تفريق حقيقي بين مقاسات الكمبيوتر (`PC 16:9`) والموبايل (`Mobile 20:9`):** القطع اللي مقاسها مختلف ليها برومبتاتها المخصصة في الدفعة 3 عشان مفيش ولا قطعة تتمطّ أو تتضغط.

---

## الدفعة 1: القطع الأساسية لشاشة المعركة (`Core Battle Relics & Vitality — 7 Images on #000000`)

انسخ المربع ده بالكامل في Gemini:

```markdown
Generate the following 7 standalone 2D dark-fantasy game UI assets one by one for "Deck of Veils" in our locked "Polished Black Marble & Matte Moon-Silver" style (STRICTLY NOT Hearthstone).

STRICT GLOBAL RULES FOR ALL 7 IMAGES (ZERO CUTOUT ARTIFACTS):
1. Pure orthographic front-facing flat 2D game UI (ZERO 3D tilt, ZERO perspective, 100% symmetrical).
2. Isolated on a PURE SOLID FLAT BLACK BACKGROUND (#000000) with generous black margin around every piece.
3. SMOOTH CLOSED GEOMETRIC SILHOUETTES ONLY: sleek polished black marble slabs with faint silver-grey veins, framed by crisp flat-chamfered matte moon-silver borders (clean 45-degree chamfered corners). STRICTLY NO thin spikes, NO dangling chains, NO intricate hollow filigree loops, NO chunky gold stone, NO text, NO letters, NO numbers.
4. Before each image, output ONLY its exact filename.

1. ui_commander_octagon_frame.png [Aspect 1:1 — Square, Hollow #000000 Center]
A sleek, clean chamfered octagonal polished black-marble & matte moon-silver Commander portrait frame on pure black (#000000), with a pure solid black (#000000) octagonal cutout in the exact center (70% diameter) for the portrait. Subtle inlaid silver corner line accents and four tiny pale-silver star dots at cardinal points.

2. ui_hp_vitality_bars_3pack.png [Aspect 16:9 — 3 Stacked Horizontal Bars on #000000]
Three well-separated sleek horizontal vitality bar pieces stacked vertically on pure black (#000000) with wide black spacing:
- Top (HP Bar Frame): Clean chamfered horizontal polished black-marble trough framed in matte moon-silver with 45-degree angled metallic end caps and a recessed dark inner channel.
- Middle (Player Green HP Fill): Luminous glowing emerald-green glass energy fill bar matching the exact inner channel.
- Bottom (Enemy Red HP Fill): Luminous glowing crimson-red glass energy fill bar matching the exact inner channel.

3. ui_end_turn_eclipse_dial.png [Aspect 1:1 — Square Signature End-Turn Button]
A striking, clean chamfered octagonal polished black-marble & matte moon-silver End-Turn button on pure black (#000000): recessed concentric moon-silver eclipse rings glowing softly with warm moonlit-gold light around a clean dark-marble center ready for text overlay. Smooth closed outer silhouette, ZERO spikes, ZERO text.

4. ui_draw_card_button.png [Aspect 16:9 — Sleek Horizontal Draw Card Pill Button]
A sleek, chamfered horizontal polished black-marble & matte moon-silver Draw Card button on pure black (#000000), featuring a luminous glowing sapphire-blue arcane card-spark sigil recessed cleanly on the left side and a wide smooth dark-marble center for text. Smooth closed chamfered silhouette, ZERO text.

5. ui_deck_pedestal_and_env_socket_2pack.png [Aspect 16:9 — 2 Side-by-Side Vertical 3:4 Frames on #000000]
Two well-separated vertical card-proportioned (3:4) polished black-marble plinths placed side by side on pure black (#000000) with wide black gaps:
- Left (Deck Pedestal / Where Cards Draw From): Smooth chamfered black-marble vertical card pedestal with fine inlaid matte moon-silver double lines and a subtle recessed crescent emblem in the dark center.
- Right (Shared Environment Card Socket): Matching chamfered black-marble vertical frame with a subtle pale-gold and moon-silver inlaid inner trim for the active Environment card.

6. ui_sacrifice_burn_altar.png [Aspect 1:1 — Square Card Burn / Sacrifice Altar]
A heavy, sleek chamfered octagonal polished black-marble & matte moon-silver Sacrifice / Card Burn Altar plate isolated on pure black (#000000), featuring a deeply recessed glowing molten crimson-ember flame vortex sigil in the center. Smooth closed geometric outer edges, ZERO spikes, ZERO text.

7. ui_round_banner_and_hand_rail_2pack.png [Aspect 16:9 — 2 Stacked Horizontal Strips on #000000]
Two well-separated sleek horizontal strips stacked vertically on pure black (#000000) with wide black gaps:
- Top (Round / Turn Banner): Slim chamfered horizontal polished black-marble ribbon with matte moon-silver hairline border and tiny inlaid pale-gold diamond end accents.
- Bottom (Bottom Hand Dock Rail): Ultra-low-profile chamfered polished black-marble horizontal bar with a crisp matte moon-silver top edge line.
```

---

## الدفعة 2: كل المؤشرات والشارات وأيقونات الحالات (`Indicators, Stat Gems & Status Badges — 4 Images on #000000`)

انسخ المربع ده بالكامل في Gemini:

```markdown
Generate the following 4 standalone 2D dark-fantasy game UI indicator sheets one by one for "Deck of Veils" in the EXACT same "Polished Black Marble & Matte Moon-Silver" style.
STRICT RULES: Pure orthographic flat 2D, isolated on PURE SOLID FLAT BLACK BACKGROUND (#000000) with wide black spacing, clean closed chamfered geometric silhouettes, ZERO spikes, ZERO text, ZERO numbers. Before each image, output ONLY its exact filename.

1. ui_stat_gems_4pack.png [Aspect 1:1 — 2x2 Grid of 4 Chamfered Stat Badges]
Four crisp, high-contrast chamfered diamond/octagonal stat badges arranged in a 2x2 grid on pure black (#000000) with wide black spacing, each framed in matte moon-silver over polished black marble:
- Top-Left (Mana): Recessed luminous sapphire-blue faceted crystal center.
- Top-Right (Aether): Recessed luminous pale-gold amber crystal center.
- Bottom-Left (ATK): Recessed deep crimson-ruby shield-diamond center.
- Bottom-Right (DEF): Recessed deep emerald-jade shield-diamond center.
All four have clean dark-tinted glowing centers for big readable numbers.

2. ui_utility_seals_4pack.png [Aspect 1:1 — 2x2 Grid of 4 Octagonal Utility Buttons]
Four matching chamfered octagonal polished black-marble & matte moon-silver icon buttons arranged in a 2x2 grid on pure black (#000000) with wide black gaps:
- Top-Left (Chronicle / Battle Log): Clean minimalist etched moon-silver open book icon in center.
- Top-Right (Settings): Clean minimalist etched moon-silver celestial compass/star-wheel icon in center (NO industrial gear).
- Bottom-Left (Audio): Clean minimalist etched moon-silver arcane soundwave/harp icon in center.
- Bottom-Right (Close / Cancel): Clean minimalist etched moon-silver "X" cross symbol in center.

3. ui_status_icons_6pack.png [Aspect 16:9 — 2x3 Grid of 6 Chamfered Status Badges]
Six crisp, mobile-readable chamfered diamond black-marble & matte moon-silver status badges arranged in a 2x3 grid on pure black (#000000) with wide black gaps:
- Row 1 Col 1 (Burn): Glowing ember-orange flame sigil.
- Row 1 Col 2 (Freeze): Glowing ice-cyan crystal shard sigil.
- Row 1 Col 3 (Poison): Glowing toxic-emerald droplet/thorn sigil.
- Row 2 Col 1 (Shield): Glowing moon-silver ward hexagon sigil.
- Row 2 Col 2 (Stun/Bind): Glowing violet-silver locked diamond sigil.
- Row 2 Col 3 (Buff/Empower): Glowing pale-gold upward chevron-star sigil.

4. ui_summon_floor_ring.png [Aspect 1:1 — Floor Summoning Rune Ring on #000000]
A refined, symmetrical geometric summoning circle on pure solid black (#000000) for additive floor blending: crisp luminous matte moon-silver and faint pale-gold concentric octagonal rings, subtle eclipse crescents, and clean geometric star-chart lines. ZERO text.
```

---

## الدفعة 3: القطع المخصصة لكل منصة بمقاسها الدقيق (`PC-Specific vs Mobile-Specific Panels — 4 Images on #000000`)

> **ليه الدفعة دي منفصلة؟** عشان **مقاس لوحات PC (`16:9`) غير مقاس لوحات Mobile (`20:9`)** — فبدل ما نمطّ صورة واحدة، كل منصة ليها قطعها المصممة بنسبتها الحقيقية!

انسخ المربع ده بالكامل في Gemini:

```markdown
Generate the following 4 platform-specific 2D dark-fantasy game UI assets one by one for "Deck of Veils" in the EXACT same "Polished Black Marble & Matte Moon-Silver" style.
STRICT RULES: Pure orthographic flat 2D, isolated on PURE SOLID FLAT BLACK BACKGROUND (#000000) with generous black margin, clean 45-degree chamfered closed silhouettes, ZERO spikes, ZERO text, ZERO numbers. Before each image, output ONLY its exact filename.

1. pc_inspector_and_covenant_2pack.png [Aspect 16:9 — PC Desktop Side-by-Side Vertical Panels]
Two well-separated sleek vertical polished black-marble & matte moon-silver tablets for 16:9 PC desktop placed side by side on pure black (#000000):
- Left (PC Card Inspector Tablet — tall 2:4 proportion): Smooth chamfered polished black-marble slab with matte moon-silver double hairline border, a clean inlaid silver horizontal divider separating the upper card-art chamber from the lower description chamber.
- Right (PC Active Covenant Frame — 3:4 card proportion): Matching chamfered polished black-marble vertical card frame with a subtle small pale-gold eclipse crescent inlaid at top-center.

2. pc_commander_hud_plate.png [Aspect 16:9 — PC Wide Commander Backing Plate]
A sleek, low-profile horizontal chamfered polished black-marble & matte moon-silver Commander HUD backing plate on pure black (#000000), designed to sit cleanly beside the octagonal Commander portrait on PC (holding nameplate, HP bar, and Mana/Aether counters in one cohesive marble slab).

3. mob_covenant_runic_stone.png [Aspect 1:1 — Mobile Battlefield Compact Runic Covenant Stone]
A bold, tactile chamfered octagonal polished black-marble & matte moon-silver Runic Covenant Stone isolated on pure black (#000000): smooth heavy chamfered obsidian-marble stone with inlaid silver geometric binding grooves and a luminous glowing moon-gold eclipse rune sigil in the center. Engineered for unmistakable 6-inch mobile readability and thumb tapping.

4. mob_left_condition_panel.png [Aspect 3:4 — Mobile Left Slide-Out Covenant & Card Condition Panel]
A clean, slightly wider vertical 3:4 chamfered polished black-marble & matte moon-silver slide-out panel on pure black (#000000), designed specifically for Mobile left-edge slide-out when tapping a Covenant Runic Stone or Card: upper recessed moon-silver showcase border for the card artwork and a spacious, high-contrast dark matte-marble lower chamber for large readable Arabic/English condition text.
```

---

## الخطوة التالية بعد التوليد
أول ما تولّد الـ **3 دفعات (15 صورة على `#000000`)** وتحطهم في مجلد، ابعتلي مكانه وأنا:
1. أقصّهم من `#000000` بـ **ظل داكن ناعم طبيعي (`Soft Ambient Shadow`)** وأفحص كل قطعة بنفسي على خلفية الساحة الداكنة.
2. أركّب **100% من قطع شاشة المعركة** (زر السحب، قاعدة الكروت، مذبح الحرق، HP الأخضر والأحمر، القادة، Mana/Aether، إنهاء الدور، الـ Inspector، العهد PC + الحجر الروني Mobile، الشارات والحالات) بدون أي مربع برمجي واحد.
3. وبعد ما نعتمد شاشة المعركة باللقطة (Screenshot) من Unity، ننتقل مباشرة **للمرحلة 3 (القائمة الرئيسية + المعرض + الإعدادات + النصر والهزيمة)** بنفس الخامة!
