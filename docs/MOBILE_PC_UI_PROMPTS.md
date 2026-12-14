# Deck of Veils — Official Master UI Prompt Pack (`Smoked Glass & Celestial Astrolabe`)

> **الستايل المعتمد رسمياً (PC + Mobile + All Menus):**
> **`Smoked Obsidian Glass + Fine Burnished Antique Brass & Moonlit Silver Celestial Astrolabe Geometry + Faceted Diamond/Octagonal Gems + Open-Arena (92% Live Environment)`**
> *(بروح Elden Ring & Clair Obscur — صفر Hearthstone، صفر كتل حجرية كرتونية، صفر مربعات برمجية، صفر نصوص مرسومة داخل الصور).*
>
> **الترتيب المعتمد للتنفيذ:**
> 1. **الدفعات 1 إلى 4:** كل قطع **الكمبيوتر (`PC`) + القوائم + المؤشرات + النوافذ** (تشتغل للموبايل كمان عبر `9-Slice` و `UILayoutProfile`).
> 2. **الدفعة 5:** القطع الإضافية الخاصة بالموبايل (**الحجر الروني للعهد** + **لوحة الشروط الجانبية على الشمال** + أزرار اللمس).
>
> **طريقة الاستخدام:** انسخ كل دفعة في Gemini، ولّد الصور، احفظها في مجلد واحد وأعطني مساره — وأنا أقصّها وأفرّغ الخلفية البيضاء (`#FFFFFF`) وأضبط `9-Slice` وأركّبها في Unity تلقائياً.

---

## القواعد الذهبية الموحّدة لكل الصور
1. **الزاوية:** `Pure Orthographic 2D Front-Facing` (مسطحة 100% — صفر ميل 3D أو منظور، متماثلة تماماً).
2. **الخلفية للقص الآلي:** معزولة على **خلفية بيضاء صافية 100% (`#FFFFFF`)** بحواف حادة تماماً وبدون أي ظل خارجي مسرّب على الأبيض *(باستثناء خلفية القائمة ودائرة الاستدعاء)*.
3. **الهوية البصرية:** زجاج أوبسيديان دخاني داكن + خطوط نحاس عتيق وفضة قمرية رفيعة وحادة + دوائر وأقواس إسطرلاب فلكي + أشكال معيّنة (`Diamond / Octagon`) + جواهر متوهجة ناعمة.
4. **صفر نصوص:** ممنوع تماماً أي حروف أو أرقام أو رموز فرعونية.

---

## الدفعة 1: شاشة المعركة الرئيسية للكمبيوتر (`PC Battle Screen Core HUD — 7 Assets`)

```markdown
Generate the following 7 standalone 2D dark-fantasy game UI assets one by one for "Deck of Veils" in our locked "Smoked Glass & Celestial Astrolabe" style (inspired by Elden Ring & Clair Obscur — refined, razor-sharp, dark-luxury elegance; STRICTLY NO chunky Hearthstone stone or thick cartoon borders).

GLOBAL RULES FOR ALL 7 IMAGES:
1. Pure orthographic front-facing flat 2D game UI (ZERO 3D tilt, ZERO perspective, 100% symmetrical).
2. Isolated on pure solid flat white background (#FFFFFF) with razor-sharp outer edges and ZERO outer drop shadow bleeding onto white.
3. Unified Material DNA: translucent dark smoked obsidian glass, razor-fine burnished antique brass and moonlit silver filigree lines, delicate celestial astrolabe arcs, crisp diamond geometry, and luminous faceted gems.
4. STRICTLY ZERO text, ZERO letters, ZERO numbers, ZERO Pharaonic symbols.
5. Before each image, output ONLY its exact filename.

1. ui_arena_astrolabe_border.png [Aspect 16:9 — 9-Slice Ready Outer Screen Bezel]
An ultra-slim rectangular outer screen frame in 16:9 widescreen, with 92% of the center completely empty pure solid flat white (#FFFFFF). Only the outermost 3-4% edge features a hair-thin burnished antique brass and moonlit silver double hairline border with delicate curved celestial astrolabe corner arcs and a subtle small curved top-center crest notch. Clean straight middle edges so it 9-slice stretches across both 16:9 PC and 20:9 Mobile screens.

2. ui_commander_diamond_frame.png [Aspect 1:1 — Square Commander Portrait Frame]
A sleek, regal diamond-shaped (45-degree rotated square) Commander portrait frame isolated on pure white (#FFFFFF), with a pure solid flat white (#FFFFFF) diamond cutout in the exact center (68% size) for the avatar. Crafted from fine burnished antique brass and moonlit silver filigree layered over delicate concentric celestial astrolabe corner arcs and tiny glowing pale-gold star points at the four diamond tips.

3. ui_hp_vitality_bars_kit.png [Aspect 16:9 — 3 Separated Slim Horizontal Bars]
Three well-separated sleek horizontal vitality bar pieces stacked vertically on pure white (#FFFFFF) with wide white spacing:
- Top: Razor-slim dark smoked-obsidian glass horizontal bar trough framed by hair-thin burnished antique brass lines with sharp diamond-pointed metallic end tips (9-slice ready).
- Middle: Luminous emerald-jade glowing horizontal vitality fill beam (Player HP).
- Bottom: Luminous crimson-ruby glowing horizontal vitality fill beam (Enemy HP).

4. ui_astrolabe_end_turn_dial.png [Aspect 1:1 — Signature Rotating End-Turn Button]
A breathtaking, ornate circular Celestial Astrolabe Dial button isolated on pure white (#FFFFFF): concentric burnished antique brass and moonlit silver astronomical rings, fine celestial degree markings, four sharp compass-star points extending cleanly outward (N/S/E/W), and a deep dark-obsidian glowing eclipse center disk ready for clean "END TURN" text overlay. ZERO baked text.

5. ui_inspector_and_covenant_frames_2pack.png [Aspect 16:9 — Side-by-Side Vertical Panels, 9-Slice Ready]
Two well-separated tall vertical smoked-obsidian glass panels placed side by side on pure white (#FFFFFF) with wide white gaps:
- Left (Card Inspector Panel): Sleek vertical dark smoked-obsidian slab framed by hair-thin antique brass double lines, delicate crescent-moon and celestial corner filigree, and a subtle inner divider line separating upper card showcase from lower description area.
- Right (Active Covenant Frame): Slimmer vertical dark smoked-obsidian plaque trimmed in antique brass with a subtle celestial eclipse crest at top and clean dark center for the active Covenant card.

6. ui_deck_and_sacrifice_seals_2pack.png [Aspect 16:9 — Side-by-Side Pair]
Two well-separated sleek dark-fantasy tabletop relics placed side by side on pure white (#FFFFFF):
- Left (Deck Pedestal Frame): Vertical card-proportioned dark smoked-obsidian frame trimmed in fine antique brass with a delicate golden crescent-eclipse astrolabe emblem etched subtly inside.
- Right (Sacrifice / Graveyard Seal): Circular dark smoked-obsidian & moonlit silver astrolabe medallion featuring an ethereal pale-silver spectral sword-and-veil sigil in the center.

7. ui_hand_rail_and_round_banner_2pack.png [Aspect 16:9 — 2 Stacked Horizontal Strips, 9-Slice Ready]
Two well-separated sleek horizontal strips stacked vertically on pure white (#FFFFFF):
- Top (Round / Turn Banner): Slim horizontal dark smoked-obsidian ribbon framed by fine antique brass lines with tiny glowing crescent-moon accents on the left and right ends, clean dark center for text.
- Bottom (Bottom Hand Dock Rail): Ultra-low-profile horizontal dark smoked-obsidian bar with a whisper-thin antique brass upper line and delicate star-diamond end finials.
```

---

## الدفعة 2: كل المؤشرات والشارات وأيقونات الـ HUD (`All Indicators, Stat Badges & Status Icons — 5 Assets`)

```markdown
Generate the following 5 standalone 2D dark-fantasy game UI indicator kits one by one for "Deck of Veils" in the EXACT same "Smoked Glass & Celestial Astrolabe" style.
STRICT RULES: Pure orthographic 2D flat front-facing, isolated on pure solid flat white (#FFFFFF), razor-sharp edges, ZERO outer shadow bleed, ZERO text/numbers/letters. Before each image, output ONLY its exact filename.

1. ui_diamond_stat_badges_4pack.png [Aspect 1:1 — 2x2 Grid of 4 Faceted Diamond Badges]
Four crisp, high-contrast faceted diamond (rhombus) stat medallions arranged in a clean 2x2 grid on pure white (#FFFFFF) with wide white gaps:
- Top-Left (Mana): Glowing faceted sapphire-blue crystal diamond set in fine antique brass & silver prongs with clean dark-sapphire center for a big number.
- Top-Right (Aether): Glowing faceted pale golden-amber crystal diamond set in fine antique brass prongs with clean dark-amber center.
- Bottom-Left (ATK): Sharp crimson-obsidian diamond badge framed in burnished antique brass with a subtle crimson inner glow and clean dark center.
- Bottom-Right (DEF): Sharp emerald-obsidian diamond badge framed in moonlit silver-brass with a subtle emerald inner glow and clean dark center.

2. ui_top_utility_seals_4pack.png [Aspect 1:1 — 2x2 Grid of 4 Circular Astrolabe Seals]
Four matching circular dark smoked-obsidian & fine antique-brass astrolabe icon seals arranged in a 2x2 grid on pure white (#FFFFFF) with wide white spacing:
- Top-Left (Chronicle / Battle Log): Minimal fine-line antique gold open grimoire book icon inside the obsidian circle.
- Top-Right (Settings): Minimal fine-line antique gold celestial astrolabe star-wheel icon inside the obsidian circle (fantasy astronomical wheel, NOT industrial gear).
- Bottom-Left (Audio / Sound): Minimal fine-line antique gold arcane harp/soundwave crest inside the obsidian circle.
- Bottom-Right (Close / Cancel): Minimal fine-line antique gold crossed twin blades "X" icon inside the obsidian circle.

3. ui_status_effect_icons_6pack.png [Aspect 16:9 — 2x3 Grid of 6 Diamond Status Indicators]
Six crisp, tiny-readable diamond dark-fantasy status effect badges arranged in a 2x3 grid on pure white (#FFFFFF) with wide white gaps, each framed in hair-thin antique brass over dark obsidian:
- Row 1 Col 1 (Burn / Pyro): Glowing ember-orange arcane flame sigil.
- Row 1 Col 2 (Freeze / Frost): Glowing ice-cyan crystalline snowflake-shard sigil.
- Row 1 Col 3 (Poison / Decay): Glowing toxic-emerald dripping vial/thorn sigil.
- Row 2 Col 1 (Shield / Barrier): Glowing moonlit-silver hexagonal ward-shield sigil.
- Row 2 Col 2 (Stun / Bind): Glowing violet-gold crossed chains/eclipse-lock sigil.
- Row 2 Col 3 (Buff / Empower): Glowing warm-gold ascending celestial spear/star sigil.

4. ui_card_cost_and_rarity_gems_4pack.png [Aspect 16:9 — 4 Horizontal Faceted Gems]
Four matching faceted dark-fantasy card gems arranged horizontally on pure white (#FFFFFF) with wide white gaps:
- 1st (Mana Cost Gem): Faceted deep sapphire diamond set in thin moonlit silver bezel (clean center for cost number).
- 2nd (Common Tier): Brushed tarnished iron-silver small diamond emblem.
- 3rd (Rare Tier): Luminous celestial sapphire & brass small diamond emblem.
- 4th (Mythic/Apex Tier): Radiant golden eclipse-sun & antique 24k brass diamond emblem.

5. ui_summon_astrolabe_circle.png [Aspect 1:1 — Glowing Battlefield Floor Ring on Pure Black #000000]
An intricate, symmetrical celestial astrolabe summoning circle isolated on pure solid black (#000000) background (for additive blending onto the arena floor): fine luminous antique-gold and pale silver concentric astronomical rings, delicate star-chart ticks, subtle eclipse crescents, and octagonal geometry. ZERO readable text.
```

---

## الدفعة 3: القوائم الرئيسية، النوافذ، الأزرار، السلايدرز، والانتصار/الهزيمة (`All Menus & Modals — PC + Mobile — 7 Assets`)

```markdown
Generate the following 7 standalone 2D dark-fantasy game UI assets one by one for ALL Menus, Settings, Deck Builder, Collection Vault, and Victory/Defeat screens of "Deck of Veils" in the EXACT same "Smoked Glass & Celestial Astrolabe" style.
STRICT RULES: Assets #2 to #7 MUST be pure orthographic flat 2D isolated on pure solid flat white (#FFFFFF) with razor-sharp edges, ZERO outer shadow bleed, ZERO text/numbers. Before each image, output ONLY its exact filename.

1. ui_main_menu_eclipse_sanctuary_wide.jpg [Aspect 21:9 — Ultra-Wide Main Menu Backdrop for PC 16:9 & Mobile 20:9]
A breathtaking dark-fantasy twilight obsidian sanctuary terrace overlooking mist-shrouded jagged mountains beneath a glowing solar eclipse in ultra-wide 21:9 composition, painted in rich classic dark-fantasy oil-painting style matching the Deck of Veils arena. Keep the grand eclipse and architectural symmetry centered in the middle 16:9 zone so it crops gracefully on 16:9 PC monitors while extending full-bleed to 20:9 mobile edges. Deep moody dark shadows along the lower-left and center-bottom for crystal-clear menu button readability. ZERO characters, ZERO text.

2. ui_title_crest_emblem.png [Aspect 16:9 — Ornamental Header Crest Above Title]
An exquisite, symmetrical dark-fantasy celestial eclipse crest isolated on pure white (#FFFFFF): a glowing golden-brass solar eclipse ring flanked by razor-fine burnished antique brass and moonlit silver astrolabe wings and delicate sweeping filigree arcs. Clean, minimal, luxurious emblem designed to sit behind or above the "DECK OF VEILS" title text. ZERO text.

3. ui_menu_buttons_3pack.png [Aspect 16:9 — 3 Stacked Horizontal Buttons, 9-Slice Ready]
Three well-separated sleek horizontal menu buttons stacked vertically on pure white (#FFFFFF) with wide white gaps:
- Top (Hero Primary Button): Deep dark smoked-obsidian button encased in refined double-line antique 24k brass filigree with sharp diamond star clasps on the left and right ends and a subtle warm golden inner rim glow.
- Middle (Normal Button): Clean matte dark smoked-obsidian rectangle with hair-thin tarnished brass border and subtle tiny diamond corner dots.
- Bottom (Hover / Active Button): Illuminated dark smoked-obsidian button with bright radiant golden-silver double hairline border and glowing diamond end clasps.
All three have wide, uncluttered dark centers for crisp Arabic/English text.

4. ui_modal_astrolabe_window.png [Aspect 4:3 — 9-Slice Ready Modal Dialog / Settings / Deck Popup]
A refined, symmetrical dark-fantasy modal window frame isolated on pure white (#FFFFFF): deep translucent-look dark smoked-obsidian interior panel bordered by hair-thin burnished antique brass and moonlit silver double lines, delicate curved astrolabe corner arcs, and a subtle small solar-eclipse diamond crest centered on the top rim. Clean straight inner edges for flawless 9-slice scaling on PC and Mobile.

5. ui_tabs_and_headers_3pack.png [Aspect 16:9 — 2 Side-by-Side Tabs + 1 Wide Section Header, 9-Slice Ready]
Three well-separated UI pieces on pure white (#FFFFFF) with wide white spacing:
- Top-Left (Active Tab): Sleek dark smoked-obsidian tab framed in bright antique brass with a glowing golden bottom accent line and tiny diamond center pip.
- Top-Right (Inactive Tab): Muted charcoal-obsidian tab with subtle dim bronze hairline border.
- Bottom (Wide Collection / Menu Header Ribbon): Long slim dark smoked-obsidian header bar with hair-thin antique brass top/bottom borders and delicate crescent finials at both ends.

6. ui_slider_and_toggle_kit.png [Aspect 16:9 — Settings Controls Kit]
Four cleanly separated settings controls arranged neatly on pure white (#FFFFFF) with wide white spacing:
- Top: Slim horizontal dark smoked-obsidian recessed slider track framed in fine antique brass (9-slice ready) + matching glowing golden fill bar right below it.
- Bottom-Left: Faceted glowing pale-gold diamond slider knob set in fine brass prongs.
- Bottom-Right: Sleek horizontal obsidian-brass toggle switch frame (ON state with glowing emerald-gold diamond core).

7. ui_victory_defeat_astrolabe_crests_2pack.png [Aspect 16:9 — Side-by-Side Pair]
Two grand, refined heraldic emblems placed side by side on pure white (#FFFFFF) with wide white gaps:
- Left (Victory Crest): Radiant golden-brass solar eclipse astrolabe crown with symmetrical razor-fine winged filigree and a glowing emerald-gold diamond core.
- Right (Defeat Crest): Fractured dark-obsidian & tarnished silver eclipsed crescent ring with delicate cracked astrolabe arcs and a dim crimson-ember diamond core.
```

---

## الدفعة 4: شاشات التحميل والمجموعة وبناء التشكيلة (`Loading Bar & Deck Builder — 3 Assets`)

```markdown
Generate the following 3 standalone 2D dark-fantasy UI assets one by one in the EXACT same "Smoked Glass & Celestial Astrolabe" style. Pure orthographic 2D flat front-facing, isolated on pure solid flat white (#FFFFFF), ZERO shadow bleed, ZERO text. Before each image, output ONLY its exact filename.

1. ui_loading_bar_kit.png [Aspect 16:9 — Frame + Luminous Fill]
Two separated wide slim horizontal loading bar pieces stacked vertically on pure white (#FFFFFF):
- Top: Ultra-sleek dark smoked-obsidian horizontal loading channel framed by fine antique brass lines with sharp celestial diamond spearhead ends (9-slice ready).
- Bottom: Matching luminous golden-amber & moonlit-silver glowing energy fill bar.

2. ui_deck_slot_row_plate.png [Aspect 16:9 — Deck Builder List Item, 9-Slice Ready]
A sleek, slim horizontal card-list row plate on pure white (#FFFFFF) for the Deck Builder sidebar: dark smoked-obsidian bar framed by a hair-thin antique brass border with a small diamond cost socket on the left and a subtle glowing vertical accent line on the right.

3. ui_collection_vault_bg_wide.jpg [Aspect 21:9 — Ultra-Wide Background Painting]
A dark, moody, softly out-of-focus gothic arcane library & obsidian celestial observatory background in ultra-wide 21:9 format, dark charcoal-indigo tones with faint distant golden astrolabe light beams so foreground cards in the Collection Gallery pop with 100% contrast. ZERO text, ZERO busy foreground clutter.
```

---

## الدفعة 5: القطع الإضافية الخاصة بالموبايل (`Mobile-Specific Covenant Runic Stone & Left Condition Panel — 2 Assets`)

> **تُستخدم تلقائياً عندما يكون `UILayoutProfile.IsMobile == true`:** يظهر العهد كـ **حجر روني إسطرلابي** في ساحة الموبايل، وعند اللمس تنزلق **لوحة الشروط الجانبية على الشمال** بسلاسة.

```markdown
Generate the following 2 standalone 2D dark-fantasy mobile UI assets one by one in the EXACT same "Smoked Glass & Celestial Astrolabe" style. Pure orthographic 2D flat front-facing, isolated on pure solid flat white (#FFFFFF), ZERO shadow bleed, ZERO text. Before each image, output ONLY its exact filename.

1. ui_mob_covenant_runic_stone.png [Aspect 1:1 — Mobile Battlefield Covenant Runic Stone]
A sleek, unmistakable octagonal dark smoked-obsidian Runic Covenant Stone isolated on pure white (#FFFFFF), encircled by delicate forged antique brass chains and fine celestial astrolabe ring arcs, with a luminous golden eclipse-rune sigil glowing cleanly in its dark center. Designed to be crisp, iconic, and easily tappable on a 6-inch mobile battlefield.

2. ui_mob_left_condition_panel.png [Aspect 3:4 — Vertical Slide-Out Left Inspector Panel, 9-Slice Ready]
A tall, sleek vertical translucent-look dark smoked-obsidian glass side panel isolated on pure white (#FFFFFF), framed by hair-thin burnished antique brass and moonlit silver celestial corner filigree, with a subtle golden eclipse-lock crest at top-center, an upper recessed showcase border for the Covenant card artwork, and a clean matte-obsidian lower area for crisp readable Arabic/English condition text.
```

---

## حالة الأساس البرمجي (جاهز للربط المباشر!)
* [UILayoutProfile.cs](file:///d:/deck%20game/UnityGame/Assets/Scripts/UI/UILayoutProfile.cs) — جاهز (يفرق تلقائياً بين `Desktop` و `Mobile` + معاينة من قائمة Unity).
* [SafeAreaFitter.cs](file:///d:/deck%20game/UnityGame/Assets/Scripts/UI/SafeAreaFitter.cs) — جاهز (حماية النوتش للموبايل مع إبقاء الخلفية `Full Screen`).
* [DraggableCard.cs](file:///d:/deck%20game/UnityGame/Assets/Scripts/UI/DraggableCard.cs) — مربوط بإزاحة الصباع على الموبايل.
* [BattleSceneBuilder.cs](file:///d:/deck%20game/UnityGame/Assets/Editor/BattleSceneBuilder.cs) — مؤمّن ضد ضغط الصور + فيه أزرار `UI Preview (Auto / Desktop / Mobile)`.
