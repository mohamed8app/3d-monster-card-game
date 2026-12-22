# 🎬 دليل إعادة تصميم فيديوهات البيئات الـ 31 (Seamless Realm-Shift & Perfect Loop Guide)

هذا المرجع الرسمي يوثّق **خطة البرومبتات الكاملة لجميع فيديوهات ساحة المعركة (`31` فيديو: `arena_ground` + `10` عناصر × `3` مستويات)** باستخدام **Google Flow / Veo** (أو أي أداة تدعم `First Frame + Last Frame`) لضمان:
1. **لوب مثالي 100% بدون أي قطع أو قفزة (`Zero-Seam Loop`).**
2. **إحساس حقيقي بالتنقل والتحوّل داخل نفس الساحة** عند التبديل بين بيئة وأخرى أو الترقية من `L1 → L2 → L3`.
3. **وضوح تام للبطاقات (`6×2`)** في المنتصف، وتطابق تام مع [ART_STYLE_GUIDE.md](./ART_STYLE_GUIDE.md) و[AUDIO_MIX_AND_ENVIRONMENT_GUIDE.md](./AUDIO_MIX_AND_ENVIRONMENT_GUIDE.md).

---

## 1. المواصفات الفنية المعتمدة (توحيد جميع الـ 31 فيديو)

| البند | المواصفة |
| :--- | :--- |
| **الأبعاد والنسبة** | `16:9` (`1280×720` أو `1920×1080` حسب خيار التوليد — **بدون مط أبداً**) |
| **المدة** | `8s – 10s` (أفضل مدى يمنع الإحساس بالتكرار السريع) |
| **معدل الإطارات** | `24 fps` ثابت |
| **الصوت داخل `.mp4`** | **صامت / يُحذف بعد التوليد** (لأن الـ 31 ملف صوت `.ogg` مفصولة في `StreamingAssets/Audio/Environments/`) |
| **زاوية الكاميرا (مقفولة 100%)** | `Strictly 90° Top-Down Orthographic Aerial View` — كاميرا ثابتة تماماً، صفر Pan / Zoom / Tilt |
| **المجلد المستهدف** | `UnityGame/Assets/StreamingAssets/Environments/Videos/` |

> **ملاحظة مهمة:** يوجد حالياً **12 فيديو** (`air`, `earth`, `electric`, `light`) مفقودة من قائمة `KnownMobileVideoStems` في [BattlefieldAtmosphereEngine.cs](../UnityGame/Assets/Scripts/UI/BattlefieldAtmosphereEngine.cs)، كما أن 6 بيئات (`dark, desert, fire, forest, ice, water`) مضغوطة بحجم صغير جداً (`~0.5 MB`). بعد استلام الـ 31 فيديو الجديدة سنوحّد كل الملفات ونضيف الـ 12 المفقودة للموبايل ونطوّر تأثير الانتقال البصري في المحرك.

---

## 2. قاعدة "سر التحوّل السحري" بين البيئات (The Shared Arena Anchor)

حتى يشعر اللاعب فعلاً أن **الساحة نفسها تتبدل وتتحوّل تحت البطاقات** عند الانتقال من `arena_ground` إلى `Fire L1 → Fire L2 → Fire L3` أو من `Fire` إلى `Ice`:
* **المنطقة الوسطى (`X: 12%–88%`, `Y: 14%–86%`):** أرضية **مستوية ومقروءة** بتباين متوسط-داكن (يمنع ازدحام التفاصيل تحت الكروت أو بياض ساطع يضيع الأرقام).
* **الأطراف الخارجية (`Outer 12%–15%`):** تحتوي على المعالم الضخمة (أنهار حمم، جدران جليدية، جذور أشجار، أمواج ساحلية، أعمدة رخامية، صدوع مظلمة).
* **الهندسة المركزية الموحّدة (`Shared Subtle Medallion`):** حلقة حجرية دائرية قديمة غاطسة وممسوحة في **مركز الأرضية بالضبط** وبنفس الحجم النسبي في كل الـ 31 فيديو — تعمل كمِرساة بصرية للعين تجعل التحوّل من عالم لآخر سلساً ومذهلاً (`100%` دائرية بدون تشويه، خاصة في `env_light_3`).

---

## 3. خطوات العمل السريعة لكل بيئة (Google Flow / Veo)

1. **خطوة `L1` (إنشاء الصورة الأساسية):** انسخ **برومبت صورة `L1`** (بنسبة `16:9`) لتوليد الصورة الأولى عالية الدقة.
2. **خطوة `L2` (تطوير نفس الأرضية):** ارفع صورة `L1` واستخدم **برومبت التعديل `L2`** (نفس الكاميرا والحجارة والحلقة المركزية بالضبط — تتصاعد الطاقة فقط).
3. **خطوة `L3` (الذروة الكارثية):** ارفع صورة `L2` واستخدم **برومبت التعديل `L3`** (نفس الكاميرا والحلقة المركزية بالضبط — ذروة الثوران/الاضطراب على الأطراف والشقوق مع بقاء الوسط مقروءاً).
4. **تحويل كل صورة إلى فيديو لوب مثالي (`First Frame = Last Frame`):**
   * ضع **نفس الصورة** في خانة **البداية (`First Frame`)** وخانة **النهاية (`Last Frame`)** معاً.
   * الصق **برومبت الفيديو** المقابل، واضبط المدة على `8–10s` والنسبة `16:9`.
5. **أداة الضمان بعد التنزيل:** بعد ما تنزّل الـ 31 فيديو، أخبرني وسنمرّرها بسكربت `ffmpeg` تلقائي يشيل الصوت المدمج + يتأكد من نعومة نقطة الالتقاء (`Zero-Seam`) + يوحّد الدقة والـ bitrate.

---

## 4. لاحقة الأسلوب الموحّدة (انسخها كما هي مع البرومبتات عند الحاجة)

**Image Style Lock (مُضمّنة داخل كل برومبت `L1`):**
> `Classic late-1990s dark-fantasy PC oil painting, strictly 90-degree flat top-down orthographic aerial view of a tabletop battlefield floor, edge-to-edge 16:9 composition, zero horizon, zero sky dome, zero characters or creatures, zero cards, zero text, zero UI, zero modern or industrial elements, zero real-world or Pharaonic symbols.`

**Video Motion Lock (مُضمّنة داخل كل برومبت فيديو):**
> `STRICTLY LOCKED static overhead tripod camera. Zero zoom, zero pan, zero tilt, zero rotation, zero camera shake, zero scene cuts, zero flashbang bursts. Subtle continuous cyclical ambient motion only so the first frame and last frame match seamlessly in an endless loop.`

---

## 5. البرومبتات الكاملة للـ 31 فيديو

---

### `00.` الساحة الافتراضية المحايدة — `arena_ground.mp4`

* **Image Prompt (`arena_ground`):**
  > `Classic late-1990s dark-fantasy PC oil painting, strictly 90-degree flat top-down orthographic aerial view of an ancient weathered stone-and-sand coastal sanctuary battlefield floor, edge-to-edge 16:9 composition. Flat, uncluttered, walkable central arena surface of muted dark slate flagstones dusted with dry sand and faint cracks, featuring a subtle recessed circular ancient carved stone medallion ring centered exactly in the middle of the floor. Along the outer 12% edges only: worn moss-free sea-cliff ledges, gentle dark shoreline stone stairs, and muted deep teal-grey ocean tide lapping softly at the far bottom-right and top-right corners. Balanced moody dusk lighting, rich mid-dark contrast ideal for game cards on top. Zero horizon, zero sky, zero characters, zero creatures, zero text, zero modern elements, zero real-world symbols.`
* **Video Loop Prompt (`arena_ground.mp4` — First & Last Frame = same image):**
  > `STRICTLY LOCKED static overhead tripod camera. Zero zoom, zero pan, zero tilt, zero rotation, zero cuts. Gentle continuous ambient loop: soft slow-moving sea foam washes gently in and out along the far outer rock edge, faint translucent dust motes and thin coastal mist drift lazily across the worn central stone medallion ring, subtle slow shifting dusk cloud shadows glide across the flagstones. All stone geometry and the centered circular ring stay completely fixed. First and last frames match seamlessly.`

---

### `01.` بيئة النار — `env_fire_1/2/3.mp4` *(جافة 100% — صفر ماء أو دخان رمادي طاغي)*

* **Image Prompt — `L1` (`env_fire_1`):**
  > `Classic late-1990s dark-fantasy PC oil painting, strictly 90-degree flat top-down orthographic aerial view of an ancient dry volcanic obsidian-and-basalt battlefield floor, edge-to-edge 16:9 composition. Flat, uncluttered central combat arena made of dark charcoal cracked basalt slabs with hairline threads of faintly glowing amber-orange magma deep inside a few narrow seams, centered around a subtle recessed circular rune-carved dark stone medallion ring. Outer 12% border only: jagged scorched volcanic ridges, dry ash beds, and narrow slow molten rivulets tucked at the corners. Dry fiery warmth, deep dark-slate contrast keeping the center very readable. Zero water, zero ice, zero smoke walls, zero horizon, zero creatures, zero text, zero modern elements.`
* **Image Edit Prompt — `L2` (ارفع `L1`):**
  > `Keep the exact same 90-degree top-down camera angle, exact same basalt slab layout, outer ridges, and exact centered circular stone medallion ring. Escalate the volcanic ground to Stage 2: widen the floor fissures so warm molten orange-gold magma flows steadily beneath the cracked stone slabs, illuminate the carved grooves of the central circular medallion ring with steady ember-amber light, add dry drifting glowing embers and subtle rising heat haze along the edges. Keep the central combat surface darker and flat enough for cards to stay clearly readable. Zero creatures, zero text, zero water.`
* **Image Edit Prompt — `L3` (ارفع `L2`):**
  > `Keep the exact same 90-degree top-down camera angle, exact same basalt slab layout, and exact centered circular stone medallion ring. Escalate to Stage 3 volcanic cataclysm: wide glowing molten crimson-gold magma channels encircle the outer 15% border with violent bubbling pools and scorching fissure webs spreading between the broken center slabs. The central stone medallion ring blazes bright molten gold-amber inside its carved channels while the flat upper slab faces remain charred obsidian-black so card art still pops cleanly. Intense dry embers, bright radiant under-glow, zero smoke washout, zero creatures, zero text, zero water.`
* **Video Loop Prompt — `env_fire_1.mp4` (`L1`):**
  > `STRICTLY LOCKED static overhead tripod camera. Zero zoom, zero pan, zero tilt, zero shake, zero cuts. Calm cyclical volcanic loop: hairline amber magma veins pulse slowly and faintly inside the dark cracks, a few tiny dry sparks and wispy transparent heat shimmer drift gently upward, stone slabs stay completely still. Seamless endless loop matching first and last frame.`
* **Video Loop Prompt — `env_fire_2.mp4` (`L2`):**
  > `STRICTLY LOCKED static overhead tripod camera. Zero zoom, zero pan, zero tilt, zero shake, zero cuts. Active cyclical volcanic loop: molten orange lava creeps slowly and continuously through the carved cracks and around the circular center medallion grooves, warm pulsing amber under-glow rises and falls steadily, streams of small dry embers drift cyclically across the dark basalt floor. Seamless endless loop matching first and last frame.`
* **Video Loop Prompt — `env_fire_3.mp4` (`L3`):**
  > `STRICTLY LOCKED static overhead tripod camera. Zero zoom, zero pan, zero tilt, zero shake, zero cuts. Intense cyclical volcanic cataclysm loop: roaring molten rivers swirl and bubble continuously along the outer border channels, bright crimson-gold veins surge rhythmically around the glowing circular center medallion, dense glowing embers and fiery heat distortion rise smoothly across the dark obsidian slabs while stone layout remains fixed. Seamless endless loop matching first and last frame.`

---

### `02.` بيئة الماء — `env_water_1/2/3.mp4` *(صفر نار أو حمم)*

* **Image Prompt — `L1` (`env_water_1`):**
  > `Classic late-1990s dark-fantasy PC oil painting, strictly 90-degree flat top-down orthographic aerial view of a submerged ancient sunken marble sanctuary battlefield floor, edge-to-edge 16:9 composition. Flat, uncluttered central combat arena covered by crystal-clear shallow dark sapphire-teal sea water over smooth blue-grey flagstones with soft rippling golden-cyan light caustics, centered around a subtle recessed circular carved stone medallion ring resting beneath the calm water. Outer 12% border only: smooth weathered submerged stone balustrades, mossy tide-pools, and gentle deep-ocean ledges. Moody readable mid-dark palette. Zero fire, zero creatures, zero fish swarms, zero horizon, zero text, zero modern elements.`
* **Image Edit Prompt — `L2` (ارفع `L1`):**
  > `Keep the exact same 90-degree top-down camera angle, exact same submerged stone flagstones, outer ledges, and exact centered circular stone medallion ring. Escalate to Stage 2 surging tide: deepen the water into richer cobalt-cerulean currents, add sweeping curved white sea-foam ribbons curling around the outer border, brighten moving aqua-cyan caustic patterns across the floor, and softly ignite the carved channels of the centered circular stone medallion with cool bioluminescent teal light. Keep central contrast readable for game cards. Zero fire, zero creatures, zero text.`
* **Image Edit Prompt — `L3` (ارفع `L2`):**
  > `Keep the exact same 90-degree top-down camera angle, exact same submerged stone layout, and exact centered circular stone medallion ring. Escalate to Stage 3 abyssal maelstrom: powerful deep-sapphire ocean currents spiral smoothly around the outer 15% rim forming churning white-cyan foam arcs encircling the flooded sanctuary. Luminous electric-aqua tide energy surges strongly around the circular center medallion ring while the central flooded arena floor remains clear enough dark indigo-blue for cards to read sharply. Zero fire, zero creatures, zero text.`
* **Video Loop Prompt — `env_water_1.mp4` (`L1`):**
  > `STRICTLY LOCKED static overhead tripod camera. Zero zoom, zero pan, zero tilt, zero shake, zero cuts. Calm cyclical water loop: slow crystal ripples expand softly across shallow dark sapphire water, delicate cyan light caustics shimmer and sway smoothly over the submerged stone slabs and center medallion ring. Stone stays completely fixed. Seamless endless loop matching first and last frame.`
* **Video Loop Prompt — `env_water_2.mp4` (`L2`):**
  > `STRICTLY LOCKED static overhead tripod camera. Zero zoom, zero pan, zero tilt, zero shake, zero cuts. Active cyclical tidal loop: flowing cobalt water currents sweep steadily around the sunken sanctuary, white sea-foam trails curl and reform continuously along the outer stone border, aqua caustics ripple rhythmically over the glowing teal center medallion ring. Seamless endless loop matching first and last frame.`
* **Video Loop Prompt — `env_water_3.mp4` (`L3`):**
  > `STRICTLY LOCKED static overhead tripod camera. Zero zoom, zero pan, zero tilt, zero shake, zero cuts. Dramatic cyclical maelstrom loop: powerful sapphire-indigo water currents rotate smoothly in a continuous endless vortex ring along the outer edges, white-cyan sea foam churns and orbits symmetrically around the bright aqua-lit center medallion ring, while the flat dark center remains stable and readable. Seamless endless loop matching first and last frame.`

---

### `03.` بيئة الجليد — `env_ice_1/2/3.mp4` *(صفر نار)*

* **Image Prompt — `L1` (`env_ice_1`):**
  > `Classic late-1990s dark-fantasy PC oil painting, strictly 90-degree flat top-down orthographic aerial view of an ancient frozen glacial sanctum battlefield floor, edge-to-edge 16:9 composition. Flat, uncluttered central combat arena made of smooth dark slate-blue translucent ice over ancient buried flagstones dusted with pale frost, centered around a subtle recessed circular carved frost-stone medallion ring beneath the clear ice. Outer 12% border only: low faceted blue-white glacier shelves, snow-drifted rock ledges, and delicate crystalline ice fringes. Deep cool slate-indigo mid-dark contrast so cards pop crisply. Zero fire, zero creatures, zero horizon, zero text, zero modern elements.`
* **Image Edit Prompt — `L2` (ارفع `L1`):**
  > `Keep the exact same 90-degree top-down camera angle, exact same frozen stone layout, outer glacier shelves, and exact centered circular stone medallion ring. Escalate to Stage 2 bitter frost: spread intricate crystalline frost fractures across the dark ice, add wind-blown ribbons of fine white snow sweeping across the perimeter, sharpen blue-white specular sheen along the outer ice spires, and softly illuminate the centered circular medallion ring with pale glacial cyan glow beneath the ice. Center stays dark blue-slate and readable. Zero fire, zero creatures, zero text.`
* **Image Edit Prompt — `L3` (ارفع `L2`):**
  > `Keep the exact same 90-degree top-down camera angle, exact same frozen layout, and exact centered circular stone medallion ring. Escalate to Stage 3 absolute-zero blizzard: jagged luminescent ice crystal formations crowd the outer 15% border glowing with icy cyan and faint aurora-teal reflections on deep blue glacier cracks. Sweeping translucent blizzard snow veils race across the rim while the recessed circular medallion ring glows sharp crystalline ice-blue beneath cracked dark midnight ice in the center. Zero fire, zero creatures, zero text.`
* **Video Loop Prompt — `env_ice_1.mp4` (`L1`):**
  > `STRICTLY LOCKED static overhead tripod camera. Zero zoom, zero pan, zero tilt, zero shake, zero cuts. Calm cyclical frost loop: wispy thin translucent cold mist drifts lazily across dark glacial ice, a handful of tiny delicate snowflakes float smoothly across the frame, subtle cool frost sheen shimmers softly inside the center medallion ring. Ice floor stays completely still. Seamless endless loop matching first and last frame.`
* **Video Loop Prompt — `env_ice_2.mp4` (`L2`):**
  > `STRICTLY LOCKED static overhead tripod camera. Zero zoom, zero pan, zero tilt, zero shake, zero cuts. Active cyclical winter loop: steady angled ribbons of fine snow blow smoothly across the frozen stone arena, icy cyan light pulses softly through the deep glacial cracks and circular center medallion ring, swirling pale frost vapor trails continuously along the outer ridges. Seamless endless loop matching first and last frame.`
* **Video Loop Prompt — `env_ice_3.mp4` (`L3`):**
  > `STRICTLY LOCKED static overhead tripod camera. Zero zoom, zero pan, zero tilt, zero shake, zero cuts. Intense cyclical blizzard loop: fast dense swirling streams of sparkling wind-driven snow and glacial mist sweep continuously around the outer perimeter, aurora-cyan reflections ripple smoothly through the deep ice fractures and glowing center medallion ring while the underlying frozen floor stays fixed. Seamless endless loop matching first and last frame.`

---

### `04.` بيئة الأرض — `env_earth_1/2/3.mp4` *(صخر وطبقات تكتونية — مميزة عن الغابة بدون أشجار كثيفة)*

* **Image Prompt — `L1` (`env_earth_1`):**
  > `Classic late-1990s dark-fantasy PC oil painting, strictly 90-degree flat top-down orthographic aerial view of an ancient carved canyon-stone and iron-rich slate monolith battlefield floor, edge-to-edge 16:9 composition. Flat, uncluttered central combat arena made of massive interlocking warm-umber and dark-granite flagstones with faint dry dust seams, centered around a subtle recessed circular carved stone medallion ring. Outer 12% border only: rugged stepped mesa rock ledges, weathered dry ochre-brown crags, and carved ancient stone pillars seen purely from straight above. Grounded earthy mid-dark contrast ideal for cards. Zero lush forest canopy, zero lava, zero horizon, zero creatures, zero text, zero modern elements.`
* **Image Edit Prompt — `L2` (ارفع `L1`):**
  > `Keep the exact same 90-degree top-down camera angle, exact same interlocking granite flagstones, outer stepped rock ledges, and exact centered circular stone medallion ring. Escalate to Stage 2 tectonic awakening: widen deep dry fault cracks radiating from the outer border, expose faint warm amber-ochre mineral crystal veins buried deep inside the fissures, add small levitating pebbles resting barely above the perimeter cracks, and illuminate the carved grooves of the centered circular medallion ring with subtle warm earthen amber energy. Keep central slabs flat and readable. Zero lava, zero trees, zero creatures, zero text.`
* **Image Edit Prompt — `L3` (ارفع `L2`):**
  > `Keep the exact same 90-degree top-down camera angle, exact same granite layout, and exact centered circular stone medallion ring. Escalate to Stage 3 tectonic upheaval: dramatic deep subterranean chasms crack open along the outer 15% rim revealing glowing amber-gold raw earth crystal seams and billowing dry ochre dust plumes around fractured stepped boulder walls. The centered circular medallion ring pulses with bold warm bronze-amber geomantic runes while the central granite combat floor remains unbroken enough for cards to stay crisp. Zero molten lava, zero creatures, zero text.`
* **Video Loop Prompt — `env_earth_1.mp4` (`L1`):**
  > `STRICTLY LOCKED static overhead tripod camera. Zero zoom, zero pan, zero tilt, zero shake, zero cuts. Calm cyclical earth loop: gentle dry canyon dust drifts slowly across weathered granite flagstones, subtle shifting cloud shadows creep gradually over the stone cracks and centered circular medallion ring. Rocks remain completely fixed. Seamless endless loop matching first and last frame.`
* **Video Loop Prompt — `env_earth_2.mp4` (`L2`):**
  > `STRICTLY LOCKED static overhead tripod camera. Zero zoom, zero pan, zero tilt, zero shake, zero cuts. Active cyclical tectonic loop: dry mineral dust curls steadily up from the fault cracks, warm amber-ochre crystal veins beneath the stone pulse softly and rhythmically, tiny dust grains tremble and drift along the outer ledges around the glowing center medallion ring. Stone geometry remains fixed. Seamless endless loop matching first and last frame.`
* **Video Loop Prompt — `env_earth_3.mp4` (`L3`):**
  > `STRICTLY LOCKED static overhead tripod camera. Zero zoom, zero pan, zero tilt, zero shake, zero cuts. Intense cyclical tectonic cataclysm loop: thick sweeping golden-brown dust currents swirl continuously along the fractured outer chasms, intense warm amber-bronze mineral energy surges steadily through the deep cracks and blazing circular center medallion ring, tiny pebbles hover and gently bob in place above the perimeter fissures. Seamless endless loop matching first and last frame.`

---

### `05.` بيئة الكهرباء — `env_electric_1/2/3.mp4` *(صفر أبراج/أسلاك أو أجهزة حديثة)*

* **Image Prompt — `L1` (`env_electric_1`):**
  > `Classic late-1990s dark-fantasy PC oil painting, strictly 90-degree flat top-down orthographic aerial view of a high-altitude ancient dark storm-slate and copper-inlaid ritual stone battlefield floor, edge-to-edge 16:9 composition. Flat, uncluttered central combat arena of wet dark-charcoal slate flagstones traced with very thin tarnished silver-blue rune channels, centered around a subtle recessed circular carved stone medallion ring. Outer 12% border only: low weathered jagged stone monolith bases and dark rain-slicked ridge edges. Moody deep navy-charcoal contrast. Zero modern wires, zero industrial metal coils, zero machines, zero creatures, zero horizon, zero text.`
* **Image Edit Prompt — `L2` (ارفع `L1`):**
  > `Keep the exact same 90-degree top-down camera angle, exact same wet slate stone layout, outer monolith bases, and exact centered circular stone medallion ring. Escalate to Stage 2 storm charge: awaken steady glowing electric cyan-blue energy threads inside the thin stone rune channels, add subtle dancing static spark arcs bridging across the outer perimeter stone cracks, sharpen cool storm-blue rain sheen on the floor, and softly light the centered circular medallion ring with pale cobalt-cyan electricity. Center remains dark slate and clean for cards. Zero modern tech, zero creatures, zero text.`
* **Image Edit Prompt — `L3` (ارفع `L2`):**
  > `Keep the exact same 90-degree top-down camera angle, exact same stone layout, and exact centered circular stone medallion ring. Escalate to Stage 3 thunderstorm overload: branching brilliant cyan-and-white lightning webs race continuously along the outer 15% border monoliths and deep carved channels, crackling halo plasma rings glow intensely around the perimeter edges, and the centered circular medallion ring shines crisp electric cyan-white inside deep dark midnight slate. Keep center floor flat and legible (avoid solid blinding white wash). Zero modern tech, zero creatures, zero text.`
* **Video Loop Prompt — `env_electric_1.mp4` (`L1`):**
  > `STRICTLY LOCKED static overhead tripod camera. Zero zoom, zero pan, zero tilt, zero shake, zero cuts. Calm cyclical storm loop: faint static cyan glints ripple slowly along the thin carved stone rune seams, gentle diagonal wind-blown storm mist drifts across the dark wet slate floor and central medallion ring. Stone stays fixed. Seamless endless loop matching first and last frame.`
* **Video Loop Prompt — `env_electric_2.mp4` (`L2`):**
  > `STRICTLY LOCKED static overhead tripod camera. Zero zoom, zero pan, zero tilt, zero shake, zero cuts. Active cyclical electric loop: delicate crackling cyan spark arcs travel smoothly and continuously along the perimeter stone channels, pulsing cobalt-blue voltage glows rhythmically through the circular center medallion ring, fast fine rain mist drifts across the glossy dark slate. Seamless endless loop matching first and last frame.`
* **Video Loop Prompt — `env_electric_3.mp4` (`L3`):**
  > `STRICTLY LOCKED static overhead tripod camera. Zero zoom, zero pan, zero tilt, zero shake, zero cuts. Dramatic cyclical lightning-storm loop: bright electric cyan-white arcs crackle and flow continuously around the outer stone perimeter and carved channels, steady rhythmic plasma pulses orbit the blazing circular center medallion ring, sweeping dark storm vapor whips smoothly around the edges with zero blinding full-screen flashes. Seamless endless loop matching first and last frame.`

---

### `06.` بيئة الهواء — `env_air_1/2/3.mp4` *(مرتفعات غيوم ورياح — تباين هادئ يبرز الكروت)*

* **Image Prompt — `L1` (`env_air_1`):**
  > `Classic late-1990s dark-fantasy PC oil painting, strictly 90-degree flat top-down orthographic aerial view of a floating ancient sky-temple alabaster-and-grey-stone terrace battlefield floor suspended amidst high-altitude clouds, edge-to-edge 16:9 composition. Flat, uncluttered central combat arena made of cool weathered blue-grey limestone slabs (NOT bright white so game cards pop clearly), centered around a subtle recessed circular carved wind-compass medallion ring. Outer 12% border only: curved wind-eroded temple stone parapets with soft muted silver-blue drifting clouds visible right below the outer edges. Serene airy twilight-slate palette. Zero birds, zero flying ships, zero creatures, zero text, zero modern elements.`
* **Image Edit Prompt — `L2` (ارفع `L1`):**
  > `Keep the exact same 90-degree top-down camera angle, exact same cool grey-blue temple stone terrace, outer parapets, and exact centered circular stone medallion ring. Escalate to Stage 2 rising gale: sweep silky curved ribbons of translucent silver-white wind currents across the outer 15% border, deepen swirling layered slate-blue cloud banks rolling beneath the parapet edges, scatter a few delicate pale drifting cloud wisps and dry pale wind-petals around the rim, and softly illuminate the centered circular wind medallion ring with pale sky-teal shimmer. Center stays readable mid-dark stone. Zero creatures, zero text.`
* **Image Edit Prompt — `L3` (ارفع `L2`):**
  > `Keep the exact same 90-degree top-down camera angle, exact same temple terrace layout, and exact centered circular stone medallion ring. Escalate to Stage 3 raging cyclone: majestic layered spiral gale-wind bands of misty silver-cyan and deep storm-blue clouds whip smoothly around the entire outer 15% border framing the stone terrace like the calm eye of a hurricane. Crisp glowing sky-teal wind runes trace the centered circular medallion ring while the central stone arena remains grounded, slightly overcast, and crisp for cards. Zero creatures, zero lightning bolts, zero text.`
* **Video Loop Prompt — `env_air_1.mp4` (`L1`):**
  > `STRICTLY LOCKED static overhead tripod camera. Zero zoom, zero pan, zero tilt, zero shake, zero cuts. Calm cyclical sky-wind loop: soft translucent wisps of high-altitude cloud mist glide lazily across the stone terrace and past the outer stone edges, subtle cool daylight cloud shadows drift gently over the center medallion ring. Stone remains fixed. Seamless endless loop matching first and last frame.`
* **Video Loop Prompt — `env_air_2.mp4` (`L2`):**
  > `STRICTLY LOCKED static overhead tripod camera. Zero zoom, zero pan, zero tilt, zero shake, zero cuts. Active cyclical gale loop: graceful silky wind streams and curling silver mist sweep steadily across the temple perimeter, layered clouds drift smoothly below the outer stone parapet rim, faint pale sky-teal breeze glow pulses softly inside the centered circular medallion ring. Seamless endless loop matching first and last frame.`
* **Video Loop Prompt — `env_air_3.mp4` (`L3`):**
  > `STRICTLY LOCKED static overhead tripod camera. Zero zoom, zero pan, zero tilt, zero shake, zero cuts. Dramatic cyclical cyclone-eye loop: powerful sweeping silver-cyan wind currents and dense storm-blue cloud bands spiral continuously around the outer terrace edges in smooth circular motion, wind-charged teal runes ripple softly around the centered circular medallion ring while the central stone combat floor stays calm and readable. Seamless endless loop matching first and last frame.`

---

### `07.` بيئة الغابة — `env_forest_1/2/3.mp4` *(طبيعة حية وجذور وطحالب — مميزة عن الأرض)*

* **Image Prompt — `L1` (`env_forest_1`):**
  > `Classic late-1990s dark-fantasy PC oil painting, strictly 90-degree flat top-down orthographic aerial view of a secluded ancient moss-grown forest clearing battlefield floor, edge-to-edge 16:9 composition. Flat, uncluttered central combat arena made of dark rich forest loam, flat velvet-green moss patches, and sunken weathered stone paving tiles, centered around a subtle recessed circular carved druid-stone medallion ring woven softly with fine creeping moss. Outer 12% border only: thick dark gnarled oak roots, dense emerald ferns, fallen amber leaves, and ancient mossy canopy fringes framing the clearing strictly around the perimeter. Deep forest-emerald mid-dark contrast ideal for cards. Zero creatures, zero animals, zero mushrooms covering the center, zero horizon, zero text.`
* **Image Edit Prompt — `L2` (ارفع `L1`):**
  > `Keep the exact same 90-degree top-down camera angle, exact same mossy forest clearing floor, outer roots, ferns, and exact centered circular stone medallion ring. Escalate to Stage 2 living bloom: thicken creeping glowing-edged emerald vines creeping slightly inward across the perimeter edges, dot the outer roots with delicate bioluminescent pale-emerald and soft gold spores, drift scattered golden-green leaves slowly around the clearing, and softly ignite the carved channels of the centered circular stone medallion ring with serene living emerald-gold light. Center remains clear and dark-mossy. Zero creatures, zero text.`
* **Image Edit Prompt — `L3` (ارفع `L2`):**
  > `Keep the exact same 90-degree top-down camera angle, exact same forest clearing layout, and exact centered circular stone medallion ring. Escalate to Stage 3 wild overgrowth surge: massive ancient intertwined glowing-veined emerald roots pulse richly along the entire outer 15% rim blooming with luminous teal-emerald forest flora and dense swirling golden-green pollen spores framing the sanctuary. The centered circular medallion ring glows rich verdant emerald-amber across its ancient carved channels while the central arena floor stays uncluttered and readable for cards. Zero creatures, zero text.`
* **Video Loop Prompt — `env_forest_1.mp4` (`L1`):**
  > `STRICTLY LOCKED static overhead tripod camera. Zero zoom, zero pan, zero tilt, zero shake, zero cuts. Calm cyclical forest loop: gentle dappled forest-canopy light and leaf shadows sway slowly across the mossy floor and stone medallion ring, a few tiny pale pollen motes drift softly through the air, outer fern fronds gently rustle in place. Ground stays fixed. Seamless endless loop matching first and last frame.`
* **Video Loop Prompt — `env_forest_2.mp4` (`L2`):**
  > `STRICTLY LOCKED static overhead tripod camera. Zero zoom, zero pan, zero tilt, zero shake, zero cuts. Active cyclical woodland loop: luminous soft emerald-gold spores float and swirl lazily across the clearing, outer vines and ferns sway rhythmically in a gentle breeze, soft living emerald light pulses slowly around the carved grooves of the centered circular medallion ring. Seamless endless loop matching first and last frame.`
* **Video Loop Prompt — `env_forest_3.mp4` (`L3`):**
  > `STRICTLY LOCKED static overhead tripod camera. Zero zoom, zero pan, zero tilt, zero shake, zero cuts. Dramatic cyclical ancient-nature surge loop: thick streams of glowing emerald-teal spores and drifting autumn-green leaves swirl continuously in a living breeze around the outer perimeter roots, lush glowing root veins pulse steadily and brightly around the radiant centered circular medallion ring while the central floor stays stable and readable. Seamless endless loop matching first and last frame.`

---

### `08.` بيئة الصحراء / الرمال — `env_desert_1/2/3.mp4` *(صفر رموز فرعونية أو أهرامات)*

* **Image Prompt — `L1` (`env_desert_1`):**
  > `Classic late-1990s dark-fantasy PC oil painting, strictly 90-degree flat top-down orthographic aerial view of a vast ancient wind-rippled dark-ochre and burnt-sienna desert sand sanctuary battlefield floor, edge-to-edge 16:9 composition. Flat, uncluttered central combat arena made of smooth fine wind-rippled golden-bronze sand dusted over weathered dark sandstone tiles (muted warm mid-dark tone, NOT blinding yellow), centered around a subtle recessed circular carved geometric sandstone medallion ring half-buried in thin sand. Outer 12% border only: smooth curved dune crests, jagged wind-carved dark desert rock outcrops, and drifted amber sandbanks. Zero pyramids, zero Egyptian or Pharaonic symbols, zero hieroglyphs, zero creatures, zero horizon, zero text.`
* **Image Edit Prompt — `L2` (ارفع `L1`):**
  > `Keep the exact same 90-degree top-down camera angle, exact same sandstone floor, outer dunes, rock outcrops, and exact centered circular sandstone medallion ring. Escalate to Stage 2 shifting sands: sweep bold curved streams of golden-amber blowing sand across the perimeter edges, deepen curved wind-carved sand vortex grooves swirling gently around the outer rim, reveal warm shimmering amber-glass veins glistening slightly beneath the blowing dunes, and softly awaken the recessed circular sandstone medallion ring with warm bronze-amber shimmer. Center remains readable warm umber. Zero Pharaonic symbols, zero creatures, zero text.`
* **Image Edit Prompt — `L3` (ارفع `L2`):**
  > `Keep the exact same 90-degree top-down camera angle, exact same desert sanctuary layout, and exact centered circular sandstone medallion ring. Escalate to Stage 3 raging sandstorm vortex: dense dramatic swirling walls of amber-gold desert sand race around the outer 15% border like a colossal quicksand cyclone, glowing veins of heat-fused golden-orange desert glass radiate beneath cracks around the blazing circular sandstone medallion ring while the central combat sand floor stays darker burnt-bronze and readable for cards. Zero Pharaonic symbols, zero creatures, zero text.`
* **Video Loop Prompt — `env_desert_1.mp4` (`L1`):**
  > `STRICTLY LOCKED static overhead tripod camera. Zero zoom, zero pan, zero tilt, zero shake, zero cuts. Calm cyclical desert loop: whisper-thin wisps of fine golden sand drift smoothly across the rippled sand floor and barely graze the weathered circular stone medallion ring, soft warm sunlight shadows glide slowly over the dunes. Stone ring stays fixed. Seamless endless loop matching first and last frame.`
* **Video Loop Prompt — `env_desert_2.mp4` (`L2`):**
  > `STRICTLY LOCKED static overhead tripod camera. Zero zoom, zero pan, zero tilt, zero shake, zero cuts. Active cyclical sandstorm loop: steady sweeping ribbons of amber blowing sand travel continuously across the arena edges, shimmering fine dust grains orbit smoothly around the perimeter dunes, soft warm bronze light pulses gently inside the carved circular sandstone medallion ring. Seamless endless loop matching first and last frame.`
* **Video Loop Prompt — `env_desert_3.mp4` (`L3`):**
  > `STRICTLY LOCKED static overhead tripod camera. Zero zoom, zero pan, zero tilt, zero shake, zero cuts. Intense cyclical sand-vortex loop: dense golden-ochre sand currents and swirling dust clouds race continuously in a dramatic circular sandstorm ring around the outer 15% border, molten-amber desert-glass seams shimmer rhythmically around the glowing centered circular medallion ring while the inner floor stays crisp and stable. Seamless endless loop matching first and last frame.`

---

### `09.` بيئة النور — `env_light_1/2/3.mp4` *(حلقة دائرية مركزية هندسية دقيقة — `100%` مقروءة بدون بياض مفرط)*

* **Image Prompt — `L1` (`env_light_1`):**
  > `Classic late-1990s dark-fantasy PC oil painting, strictly 90-degree flat top-down orthographic aerial view of a sacred ancient dusk-lit warm-ivory and champagne-grey marble celestial sanctum battlefield floor, edge-to-edge 16:9 composition. Flat, uncluttered central combat arena made of polished muted warm-taupe and slate-ivory marble flagstones inlaid with delicate antique brushed-gold geometric rings (rich mid-tone, NOT blinding white so cards pop cleanly), centered around a perfectly symmetrical recessed circular gilded solar medallion ring. Outer 12% border only: ornate gothic-fantasy carved stone arches/parapet bases, soft gilded trim, and gentle warm golden sunbeams falling obliquely onto the corners. Zero real-world religious symbols, zero creatures, zero horizon, zero text.`
* **Image Edit Prompt — `L2` (ارفع `L1`):**
  > `Keep the exact same 90-degree top-down camera angle, exact same marble flagstones, outer stone parapet bases, and exact perfectly round centered gilded solar medallion ring. Escalate to Stage 2 solar awakening: illuminate the delicate inlaid gold geometric lines and outer filigree trim with steady warm radiant amber-gold light, add drifting floating golden dust motes and soft diagonal shafts of luminous warm sunlight touching the edges, and make the perfectly round central circular medallion ring glow gracefully with serene warm gold-ivory radiance. Keep marble faces rich muted sandstone-slate so cards stay completely legible. Zero real-world symbols, zero creatures, zero text.`
* **Image Edit Prompt — `L3` (ارفع `L2`):**
  > `Keep the exact same 90-degree top-down camera angle, exact same marble layout, and exact perfectly round centered gilded solar medallion ring. Escalate to Stage 3 radiant solar ascension: blaze ornate concentric geometric light rings in luminous warm white-gold and amber along the outer 15% border accompanied by cascading soft golden halo rays and glittering luminous motes framing the arena. The perfectly round central solar medallion ring shines crisp brilliant gold-ivory inside its exact carved geometry while the flat surrounding marble slab tone stays softly shaded warm slate-champagne so cards stay sharply readable (zero full-screen white blowout). Zero real-world symbols, zero creatures, zero text.`
* **Video Loop Prompt — `env_light_1.mp4` (`L1`):**
  > `STRICTLY LOCKED static overhead tripod camera. Zero zoom, zero pan, zero tilt, zero shake, zero cuts. Calm cyclical sacred-light loop: soft warm golden sunlight motes drift gently and continuously through oblique rays across the marble floor, delicate antique-gold shimmer breathes slowly around the perfectly round centered circular solar medallion ring. Marble stays fixed. Seamless endless loop matching first and last frame.`
* **Video Loop Prompt — `env_light_2.mp4` (`L2`):**
  > `STRICTLY LOCKED static overhead tripod camera. Zero zoom, zero pan, zero tilt, zero shake, zero cuts. Active cyclical solar loop: steady warm golden light waves travel gracefully outward and fade smoothly along the inlaid geometric marble channels, sparkling golden dust motes drift rhythmically through sweeping warm sunbeams around the glowing round center medallion ring. Seamless endless loop matching first and last frame.`
* **Video Loop Prompt — `env_light_3.mp4` (`L3`):**
  > `STRICTLY LOCKED static overhead tripod camera. Zero zoom, zero pan, zero tilt, zero shake, zero cuts. Radiant cyclical solar-ascension loop: brilliant warm gold-ivory light pulses rotate and orbit smoothly along the perfectly round centered circular medallion ring and outer concentric geometric halo rings, shimmering streams of golden embers of light float softly around the perimeter while the central floor stays evenly lit and crisp with zero blinding flashes. Seamless endless loop matching first and last frame.`

---

### `10.` بيئة الظلام — `env_dark_1/2/3.mp4` *(رعب خارق وصدوع هاوية — بدون رياح عادية كما هو موثّق في دليل الصوت)*

* **Image Prompt — `L1` (`env_dark_1`):**
  > `Classic late-1990s dark-fantasy PC oil painting, strictly 90-degree flat top-down orthographic aerial view of a silent ancient abyssal eclipse-stone ritual sanctuary battlefield floor, edge-to-edge 16:9 composition. Flat, uncluttered central combat arena made of deep obsidian-violet and charcoal-slate broken flagstones dusted with cold ash, centered around a subtle recessed circular carved shadow-eclipse stone medallion ring emitting faint bruised-indigo ambient dimness. Outer 12% border only: fractured dark void monolith bases, deep light-swallowing abyssal chasm edges, and creeping wispy cold charcoal-indigo vapor. Moody atmospheric shadow contrast keeping the center readable (NOT flat pitch black). Zero generic windstorms, zero skulls pile clutter, zero creatures, zero horizon, zero text.`
* **Image Edit Prompt — `L2` (ارفع `L1`):**
  > `Keep the exact same 90-degree top-down camera angle, exact same dark obsidian-slate stone layout, outer abyssal edges, and exact centered circular shadow-eclipse medallion ring. Escalate to Stage 2 abyssal breach: open narrow glowing supernatural fissures along the outer stone perimeter leaking eerie deep crimson-violet and pale spectral-indigo void light, thicken ghostly creeping shadow tendrils coiling softly around the outer border (no wind blur), and softly ignite the centered circular eclipse medallion ring with haunting cold ultraviolet-violet and pale ash-silver outline glow. Center remains dark charcoal-slate and readable. Zero creatures, zero text.`
* **Image Edit Prompt — `L3` (ارفع `L2`):**
  > `Keep the exact same 90-degree top-down camera angle, exact same stone layout, and exact centered circular shadow-eclipse medallion ring. Escalate to Stage 3 void eclipse cataclysm: wide reality-tearing abyssal rifts fracture the outer 15% border blazing with ominous dark-void violet, abyssal black cores, and eerie spectral silver-crimson energy threads creeping inward like cracked glass shadows. The centered circular eclipse medallion ring radiates a haunting dark eclipse corona (pitch-obsidian center rimmed in eerie silver-violet glow) while the flat arena stone remains readable for cards. Zero creatures, zero modern tech, zero text.`
* **Video Loop Prompt — `env_dark_1.mp4` (`L1`):**
  > `STRICTLY LOCKED static overhead tripod camera. Zero zoom, zero pan, zero tilt, zero shake, zero cuts. Eerie silent cyclical shadow loop: ghostly cold charcoal-indigo vapor creeps very slowly and lazily along the abyssal outer border cracks, faint dim shadow-silver light breathes softly inside the centered circular eclipse medallion ring. Zero wind streaks, stone stays fixed. Seamless endless loop matching first and last frame.`
* **Video Loop Prompt — `env_dark_2.mp4` (`L2`):**
  > `STRICTLY LOCKED static overhead tripod camera. Zero zoom, zero pan, zero tilt, zero shake, zero cuts. Active supernatural abyss loop: slow coiling shadowy tendrils of spectral indigo-violet mist drift organically inward from the outer rifts and dissolve smoothly before reaching the center, haunting void light pulses softly along the perimeter fissures and around the glowing eclipse medallion ring. Stone stays fixed. Seamless endless loop matching first and last frame.`
* **Video Loop Prompt — `env_dark_3.mp4` (`L3`):**
  > `STRICTLY LOCKED static overhead tripod camera. Zero zoom, zero pan, zero tilt, zero shake, zero cuts. Intense cyclical abyssal-eclipse cataclysm loop: ominous dark-void violet and spectral silver-crimson energy ripples steadily outward through the fracturing outer perimeter rifts, slow hypnotic rings of eclipse shadow mist orbit tightly along the outer rim while the circular eclipse medallion ring pulses darkly at the center. Floor geometry stays fixed. Seamless endless loop matching first and last frame.`

---

## 6. جدول مراجعة الملفات النهائية (`31 / 31`)

| البيئة | `L1` | `L2` | `L3` |
| :--- | :---: | :---: | :---: |
| **الساحة الافتراضية** | `arena_ground.mp4` ⬜ | — | — |
| **النار (`Fire`)** | `env_fire_1.mp4` ⬜ | `env_fire_2.mp4` ⬜ | `env_fire_3.mp4` ⬜ |
| **الماء (`Water`)** | `env_water_1.mp4` ⬜ | `env_water_2.mp4` ⬜ | `env_water_3.mp4` ⬜ |
| **الجليد (`Ice`)** | `env_ice_1.mp4` ⬜ | `env_ice_2.mp4` ⬜ | `env_ice_3.mp4` ⬜ |
| **الأرض (`Earth`)** | `env_earth_1.mp4` ⬜ | `env_earth_2.mp4` ⬜ | `env_earth_3.mp4` ⬜ |
| **الكهرباء (`Electric`)** | `env_electric_1.mp4` ⬜ | `env_electric_2.mp4` ⬜ | `env_electric_3.mp4` ⬜ |
| **الهواء (`Air`)** | `env_air_1.mp4` ⬜ | `env_air_2.mp4` ⬜ | `env_air_3.mp4` ⬜ |
| **الغابة (`Forest`)** | `env_forest_1.mp4` ⬜ | `env_forest_2.mp4` ⬜ | `env_forest_3.mp4` ⬜ |
| **الصحراء (`Desert`)** | `env_desert_1.mp4` ⬜ | `env_desert_2.mp4` ⬜ | `env_desert_3.mp4` ⬜ |
| **النور (`Light`)** | `env_light_1.mp4` ⬜ | `env_light_2.mp4` ⬜ | `env_light_3.mp4` ⬜ |
| **الظلام (`Dark`)** | `env_dark_1.mp4` ⬜ | `env_dark_2.mp4` ⬜ | `env_dark_3.mp4` ⬜ |

---

## 7. خطوة المعالجة والدمج في Unity (بعد ما تنزّل الفيديوهات)

1. **تنظيف وتوحيد الفيديوهات:** حذف الصوت المدمج (`-an`)، توحيد الدقة و`fps` وجودة H.264، وعمل **Cyclic Tail-to-Head Crossfade (`0.8s–1.0s`)** لأي فيديو فيه انحراف بسيط بين أول فريم وآخر فريم.
2. **تحديث [BattlefieldAtmosphereEngine.cs](../UnityGame/Assets/Scripts/UI/BattlefieldAtmosphereEngine.cs):**
   * إضافة الـ **12 فيديو الناقصة** (`air`, `earth`, `electric`, `light`) إلى `KnownMobileVideoStems` حتى تعمل كل الـ 31 بيئة على الموبايل أيضاً.
   * ترقية الانتقال من `Crossfade` مسطّح (`1.65s`) إلى **تحوّل عنصري ديناميكي** (موجة/حلقة طاقة أو ضباب متصاعد من المركز للخارج متزامن مع `env_activate.wav` ومع نفس موقع الـ `Medallion` المركزي!).
