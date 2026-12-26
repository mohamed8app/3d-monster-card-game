# 🧬 دستور الحمض النووي البصري للفصائل الثمانين (`FAMILIES_80_VISUAL_DNA.md` — V4.0)

> **التطابق التام (`100% JSON ↔ Markdown Parity`):** هذا الملف مُولّد مباشرةً من [families_80_visual_dna.json](./families_80_visual_dna.json) ومستخرج عدديًا من [cards_10000.json](../UnityGame/Assets/Resources/cards_10000.json) دون أي افتراض نظري.
> **المعيار الذهبي الأعلى (`Global Coherence Law`):** لا يكفي أن يكون الوحش غير موجود في الطبيعة؛ يجب أيضًا ألا يبدو كخليط عشوائي من أجزاء حيوانات مختلفة. نريد كائنًا خياليًا متماسك التشريح، وظيفته البيولوجية أو السحرية مفهومة بصريًا، وله شخصية لا تُنسى — وبصفر أسماء حيوانات واقعية كتصميم نهائي في البرومبت.

---

## 📊 1. الملخص العددي المقفول (مستخرج آليًا من `cards_10000.json`)

| الفئة / المعالجة | العدد | الملاحظة |
|---|---:|---|
| إجمالي الفصائل البصرية المحفوظة بنفس معرفاتها | **`80`** | `10` عشائر × `8` فصائل (`F1..F8`) |
| ✅ `keep_and_refine` (ممتازة — الحفاظ والتنقيح) | **`54`** | ضبط التنفيذ وكسر التكرار |
| ⚠️ `purify_and_upgrade` (تحتاج تنقية وتطوير) | **`20`** | حذف الأنواع الضعيفة/المضحكة/المقززة |
| 🔄 `rebuild_from_scratch` (إعادة بناء تشريحي) | **`6`** | `Beasts F1, F3, F4` + `Insects F4, F7` + `Demons F1` |
| إجمالي البطاقات المستخرجة (`ATK > 0`) | **`880`** | `Regular=730` \| `AB_Stance=70` \| `Evolving=80` |
| المراجع البصرية الذهبية (`Golden Visual References`) | **`#471, #473, #476, #486, #488`** | لمعايرة مستوى الخيال وجودة الخامات دون نسخها |

---

## 🏗️ 2. معمارية المستويين (`Level 1: Family DNA` + `Level 2: Individual Creature DNA`)
* **المستوى الأول (`Family DNA` — أدناه لكل الـ 80 فصيلة):** `family_identity` | `morphological_invariants` | `allowed_variations` | `forbidden_forms` | `coherence_rule` | `element_adaptation` (تعريف مستقل لكل عنصر من العناصر العشرة).
* **المستوى الثاني (`Individual Creature DNA` — لكل بطاقة عند التوليد):** `individual_visual_identity` | `body_plan` | `silhouette_signature` | `distinctive_anatomical_features` — مع الفصل بين `internal_design_spec` و`visual_identity_summary` و`final_image_prompt` (بهدف مرن `~140–180` كلمة دون التضحية بالتشريح أو الهوية).

---

## 1. عشيرة `Beasts` (`8` فصائل)

### `Beasts_F1` — الضواري والذئاب والسنوريات والخفافيش *(الأصل: Canines, Felines & Nocturnal Predators)*
* **المعالجة:** 🔄 Rebuild from Scratch (إعادة بناء تشريحي)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=8` | `AB_Stance=2` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #489, #574, #716, #777, #896, #992, #1202, #1294
  * `AB_Stance IDs`: #1073, #1415 | `Evolving IDs`: #1477
* **`family_identity`:** Nightborn Apex Predators — original dark-fantasy nocturnal pursuit predators of extinct mythic lineage
* **`morphological_invariants`:** Heavy sloped prehistoric predator shoulders and gaunt sinewy ribcage built for relentless ambush pursuit ; Elongated archaic skull-geometry with exposed bone-crest or armored brow-ridge and sunken pupil-less glowing eyes ; Lethal elongated forelimb claws and double-ridged jaws adapted to dark-fantasy predation
* **`allowed_variations`:** Quadruped shadow-stalkers, low-slung bone-browed barghests, saber-jawed crag-hunters, or crested primeval pursuit beasts ; Varied hide textures: coarse ash-matted pelt, scarred leathery hide, fossilized scale-ruffs, or mineral-hardened dorsal spines
* **`forbidden_forms`:** Literal modern wolves, domestic dogs, cute wet dog noses, house cats, zoo panthers/lions/tigers, or plain hyenas ; Random Franken-kitbashing (six eyes, twin tails, pasted beaks, or human leather straps/pouches/harnesses)
* **`coherence_rule`:** Must read as a single believable apex species evolved for millennia in a grim primeval world — cohesive skeletal weight and muscle attachment, never an Earth pet with fire glued to its paws.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Internal thermal organs and heat-venting dorsal seams; soot-hardened hide adapted to volcanic calderas, delivering focused searing bursts through jaws or claws (100% dry, zero water).
  * **`Water`:** Hydrodynamic elongated musculature, pressure-adapted dark slate hide, slit sensory membranes, and bioluminescent depth-markings built for stealth in crushing dark currents (zero flames).
  * **`Nature`:** Living symbiotic thorn-plates, gnarled root-tendon musculature, mossy camouflage hide, and spore-bearing sensory crests grown directly into the creature's biology.
  * **`Earth`:** Heavy tectonic bone-and-granite dorsal armor, mineral-veined keratin talons, and dense low-center seismic musculature capable of shattering bedrock.
  * **`Ice`:** Translucent geometric frost-plates fused over pale permafrost hide, razor crystalline joint-spurs, and cold-adapted lung vents exhaling freezing mist.
  * **`Electric`:** Bio-voltaic nerve ridges along the spine, scorched fulgurite-glass claws, static-lifted mane/crests, and storm-charged musculature operating in magnetized air.
  * **`Dark`:** Light-absorbing matte obsidian hide, gaunt shadow-blending silhouette, hollow pale nocturnal eyes, and silent soot-shrouded predatory movement (zero cartoon purple).
  * **`Light`:** Refractive pale-ivory osseous plates, sun-bleached antique gold crests, and blinding natural prismatic gleam across polished bone ridges.
  * **`Air`:** Aerodynamic hollow-boned build, swept wind-cutting dorsal fins or glide-membranes, and agile storm-peak balance tuned to high-altitude gales.
  * **`Sand`:** Wind-scoured sandstone-hardened scales, nictitating dust-shield eyes, fused desert-glass claws, and compact dune-burrowing propulsion (100% dry, zero ocean).

### `Beasts_F2` — الزواحف والأفاعي والبرمائيات السامة *(الأصل: Reptiles, Serpents & Amphibians)*
* **المعالجة:** ⚠️ Purify & Upgrade (تنقية وتطوير)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=10` | `AB_Stance=0` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #492, #626, #676, #779, #885, #996, #1122, #1226, #1272, #1461
  * `AB_Stance IDs`: — | `Evolving IDs`: #1485
* **`family_identity`:** Ancient Serpentine Horrors — archaic basilisks, multi-crested hydras, and armored mythic wyrm-serpents
* **`morphological_invariants`:** Sinuous heavy-scaled serpentine or low-slung draconic reptile anatomy with interlocking armored ventral plates ; Frilled bone-hood, jagged dorsal crest, or venomous double-hinged predator jaws with ancient slit eyes
* **`allowed_variations`:** Crested basilisks, mire-dwelling multi-headed hydra-drakes, armored cobra-wyrms, and chasm-coiling constrictor horrors ; Distinct hood-fin shapes, interlocking scale-patterns, and varied coiled ambush silhouettes
* **`forbidden_forms`:** Ordinary pond frogs, plain green garden lizards, standard wildlife crocodiles, or cartoonish cartoon snakes
* **`coherence_rule`:** Every scale, hood strut, and jaw hinge must follow believable reptilian/mythic-basilisk anatomy with heavy predatory weight.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Internal thermal organs and heat-venting dorsal seams; soot-hardened hide adapted to volcanic calderas, delivering focused searing bursts through jaws or claws (100% dry, zero water).
  * **`Water`:** Hydrodynamic elongated musculature, pressure-adapted dark slate hide, slit sensory membranes, and bioluminescent depth-markings built for stealth in crushing dark currents (zero flames).
  * **`Nature`:** Living symbiotic thorn-plates, gnarled root-tendon musculature, mossy camouflage hide, and spore-bearing sensory crests grown directly into the creature's biology.
  * **`Earth`:** Heavy tectonic bone-and-granite dorsal armor, mineral-veined keratin talons, and dense low-center seismic musculature capable of shattering bedrock.
  * **`Ice`:** Translucent geometric frost-plates fused over pale permafrost hide, razor crystalline joint-spurs, and cold-adapted lung vents exhaling freezing mist.
  * **`Electric`:** Bio-voltaic nerve ridges along the spine, scorched fulgurite-glass claws, static-lifted mane/crests, and storm-charged musculature operating in magnetized air.
  * **`Dark`:** Light-absorbing matte obsidian hide, gaunt shadow-blending silhouette, hollow pale nocturnal eyes, and silent soot-shrouded predatory movement (zero cartoon purple).
  * **`Light`:** Refractive pale-ivory osseous plates, sun-bleached antique gold crests, and blinding natural prismatic gleam across polished bone ridges.
  * **`Air`:** Aerodynamic hollow-boned build, swept wind-cutting dorsal fins or glide-membranes, and agile storm-peak balance tuned to high-altitude gales.
  * **`Sand`:** Wind-scoured sandstone-hardened scales, nictitating dust-shield eyes, fused desert-glass claws, and compact dune-burrowing propulsion (100% dry, zero ocean).

### `Beasts_F3` — الطيور الجارحة والمخلوقات المجنّحة *(الأصل: Raptors & Mythic Avians)*
* **المعالجة:** 🔄 Rebuild from Scratch (إعادة بناء تشريحي)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=9` | `AB_Stance=1` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #474, #590, #807, #894, #1029, #1150, #1205, #1288, #1436
  * `AB_Stance IDs`: #681 | `Evolving IDs`: #1499
* **`family_identity`:** Mythic Sky Reapers — archaic non-Earth apex aerial horrors, dark griffins, cockatrices, and bone-crested primeval rocs
* **`morphological_invariants`:** Unmistakably non-Earth archaic skull-beak (serrated dark bone, obsidian, or horned crest — ZERO yellow eagle beak) ; Deep-set sunken pupil-less glowing eyes beneath a craggy bone brow-ridge ; Vast sweeping weathered pinions or scaled wing-membranes with hooked wing-joint talons and massive armored killing claws
* **`allowed_variations`:** Dark-fantasy primeval rocs, scaled cockatrices, bone-crested griffins, thunderbird sky-horrors, and archaic teratorn predators ; Varied silhouette poses: diving ambush stoop, perched monolith sentinel, banking storm-silhouette
* **`forbidden_forms`:** Ordinary National Geographic golden eagles, plain falcons, normal owls, plain hawks, or birds flying over modern pine-tree creeks ; Pasted mammal heads or goofy extra-wing clutter
* **`coherence_rule`:** Aerodynamic wing-loading, heavy shoulder musculature, and archaic bone-beak geometry must feel prehistoric and mythic, never like a modern wildlife bird.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Ash-hardened metallic-sheen pinions, dry thermal updraft gliding, scorched obsidian beak/crest, and smoldering ember-lit wing-seams (zero water).
  * **`Water`:** Slick waterproof storm-slate plumage, webbed hydrodynamic wing-tips for diving into dark surf, and cold pale bioluminescent crest-markings.
  * **`Nature`:** Bark-scaled wing-shoulders, leaf-edged serrated feathers, thorn-spurred talons, and drifting canopy spore-trails.
  * **`Earth`:** Heavy mineral-plated primary wing-edges, stone-ridged brow crest, and crushing granite-dense talons built for vertical cliff impacts.
  * **`Ice`:** Translucent frost-edged pinions, icicle-barbed wing-joints, and crystalline rime coating a sharp pale-slate crest.
  * **`Electric`:** Magnetized iron-sheen feathers standing on end with static charge, storm-cloud backlight silhouettes, and fulgurite-veined talons.
  * **`Dark`:** Soundless soot-black nocturnal plumage swallowing ambient light, gaunt skeletal wing-silhouettes, and piercing pale lunar eyes.
  * **`Light`:** Weathered ivory and tarnished-gold ceremonial plumage catching sharp dawn shafts, with prismatic bone-crest refraction.
  * **`Air`:** Ultra-swept razor-narrow glide wings, visible spiraling gale-ribbons off the wingtips, and effortless mastery of turbulent cyclone currents.
  * **`Sand`:** Eroded ochre-and-slate dust-shielded plumage, amber desert-glass beak ridges, and low skimming agility through blinding dry sandstorms.

### `Beasts_F4` — العمالقة البريّة وذوات الحوافر والقرود الوحشية *(الأصل: Megafauna, Hooved & Armored Brutes)*
* **المعالجة:** 🔄 Rebuild from Scratch (إعادة بناء تشريحي)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=8` | `AB_Stance=2` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #475, #648, #748, #822, #1001, #1137, #1212, #1281
  * `AB_Stance IDs`: #893, #1410 | `Evolving IDs`: #980
* **`family_identity`:** Siege Behemoths — colossal organic juggernauts, iron-scaled gorgon beasts, catoblepas, and armored primeval titans
* **`morphological_invariants`:** Massive organic broad-shouldered siege-breaker mass built like a living battering ram (distinct from stone/architectural Giants) ; Heavy ossified skull-plates, curved archaic horn-crowns or fossilized tusk-shields, and thick cracked primeval hide
* **`allowed_variations`:** Iron-scaled mythic gorgon beasts, armored primeval behemoths, horned catoblepas juggernauts, and tusked archaic megabeasts ; Distinct horn-geometries, layered dorsal bone-carapaces, and heavy charging or immovable stances
* **`forbidden_forms`:** Ordinary farm buffaloes, cows, pigs/boars, zoo gorillas, plain deer/stags, ordinary rhinos, or human armor straps/saddles ; Stone/architectural golem bodies (reserved exclusively for Giants)
* **`coherence_rule`:** 100% living organic siege-monster physiology — terrifying prehistoric weight and natural horn/bone armor, never a hairy farm animal.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Fissured basalt-like hide venting dry internal furnace heat, charred horn-plates, and glowing hearth-cracks along massive crushing shoulders.
  * **`Water`:** Barnacle-and-shell reinforced coastal megafauna hide, tidal pressure-resistant bulk, and heavy drenched slate-jade scales emerging from surf.
  * **`Nature`:** Ancient timber-and-moss encrusted shoulders, gnarled living root-horns, and towering primeval woodland mass.
  * **`Earth`:** Interlocking raw granite slabs fused into natural hide, exposed raw copper/iron ore seams, and earth-splitting colossal limbs.
  * **`Ice`:** Glacier-encrusted titanic shoulders, jagged permafrost horn-crowns, and translucent black-ice carapace ridges.
  * **`Electric`:** Lodestone-veined monolithic bulk levitating loose iron pebbles around its stride, backed by storm-bolt sky illumination.
  * **`Dark`:** Obsidian-black scarred primeval bulk shrouded in low creeping gloom, with hollow pale eyes set deep beneath massive bone brows.
  * **`Light`:** Sun-bleached fossil-ivory plates and antique gilded horn-ridges radiating stark blinding dawn contrast.
  * **`Air`:** Wind-carved crag-behemoth mass with sweeping storm-cloud manes and gale-shattering highland stature.
  * **`Sand`:** Sandstone-eroded colossal carapace, fused desert-glass horn-blades, and cascading dry dune-streams shedding off its flanks.

### `Beasts_F5` — وحوش البحار العضوية والقشريات والأسماك المدرّعة *(الأصل: Organic Sea Beasts, Armored Sharks & Giant Mollusks)*
* **المعالجة:** ⚠️ Purify & Upgrade (تنقية وتطوير)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=10` | `AB_Stance=0` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #487, #669, #697, #816, #922, #1049, #1133, #1263, #1334, #1458
  * `AB_Stance IDs`: — | `Evolving IDs`: #823
* **`family_identity`:** Abyssal Sea Lords — primordial deep-trench leviathans, armored sea-drakes, and lantern-jaw trench horrors
* **`morphological_invariants`:** Deep-sea predatory leviathan anatomy: armored interlocking trench-plates, sweeping fin-crests, and colossal crushing jaws ; Bioluminescent sensory lures or deep-pressure eyes adapted to lightless depths
* **`allowed_variations`:** Armored sea-serpent leviathans, abyssal lantern-jaw angler-wyrms, giant manta-leviathans, spiral-shelled primordial nautilus hunters ; Elemental biome adaptations (e.g., dry volcanic-vent basalt angler-wyrms like Golden Reference #487)
* **`forbidden_forms`:** Plain seafood crabs/lobsters, ordinary real-world sharks, or goofy shark-headed humanoids
* **`coherence_rule`:** Even in non-water elements (Fire/Sand/Air), preserve cohesive deep-leviathan silhouette using dry volcanic, sandstone, or sky-gliding materials (zero water in Fire/Sand).
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Internal thermal organs and heat-venting dorsal seams; soot-hardened hide adapted to volcanic calderas, delivering focused searing bursts through jaws or claws (100% dry, zero water).
  * **`Water`:** Hydrodynamic elongated musculature, pressure-adapted dark slate hide, slit sensory membranes, and bioluminescent depth-markings built for stealth in crushing dark currents (zero flames).
  * **`Nature`:** Living symbiotic thorn-plates, gnarled root-tendon musculature, mossy camouflage hide, and spore-bearing sensory crests grown directly into the creature's biology.
  * **`Earth`:** Heavy tectonic bone-and-granite dorsal armor, mineral-veined keratin talons, and dense low-center seismic musculature capable of shattering bedrock.
  * **`Ice`:** Translucent geometric frost-plates fused over pale permafrost hide, razor crystalline joint-spurs, and cold-adapted lung vents exhaling freezing mist.
  * **`Electric`:** Bio-voltaic nerve ridges along the spine, scorched fulgurite-glass claws, static-lifted mane/crests, and storm-charged musculature operating in magnetized air.
  * **`Dark`:** Light-absorbing matte obsidian hide, gaunt shadow-blending silhouette, hollow pale nocturnal eyes, and silent soot-shrouded predatory movement (zero cartoon purple).
  * **`Light`:** Refractive pale-ivory osseous plates, sun-bleached antique gold crests, and blinding natural prismatic gleam across polished bone ridges.
  * **`Air`:** Aerodynamic hollow-boned build, swept wind-cutting dorsal fins or glide-membranes, and agile storm-peak balance tuned to high-altitude gales.
  * **`Sand`:** Wind-scoured sandstone-hardened scales, nictitating dust-shield eyes, fused desert-glass claws, and compact dune-burrowing propulsion (100% dry, zero ocean).

### `Beasts_F6` — الخفافيش العملاقة ومفترسات الكهوف الليلية *(الأصل: Giant Bats, Cave-Stalkers & Nocturnal Beasts)*
* **المعالجة:** ⚠️ Purify & Upgrade (تنقية وتطوير)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=10` | `AB_Stance=0` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #485, #575, #685, #789, #918, #1032, #1131, #1228, #1332, #1466
  * `AB_Stance IDs`: — | `Evolving IDs`: #957
* **`family_identity`:** Nightmare Cave Stalkers — blind subterranean chasm-horrors and membrane-winged underdark apex predators
* **`morphological_invariants`:** Elongated subterranean pale-or-obsidian sinewy anatomy with ribbed leathery wing-membranes and hooked climbing talons ; Echo-sensory skull-crests, deep hollow eye-orbits, and jagged subterranean fangs
* **`allowed_variations`:** Hanging stalactite ambushers, crawling four-limbed chasm-gliders, horned acoustic dread-stalkers
* **`forbidden_forms`:** Ordinary zoo fruit-bats or cartoonish Halloween bats
* **`coherence_rule`:** Subterranean evolutionary logic: specialized climbing claws, acoustic ridges, and pale/charcoal cave-adapted hide.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Ash-hardened metallic-sheen pinions, dry thermal updraft gliding, scorched obsidian beak/crest, and smoldering ember-lit wing-seams (zero water).
  * **`Water`:** Slick waterproof storm-slate plumage, webbed hydrodynamic wing-tips for diving into dark surf, and cold pale bioluminescent crest-markings.
  * **`Nature`:** Bark-scaled wing-shoulders, leaf-edged serrated feathers, thorn-spurred talons, and drifting canopy spore-trails.
  * **`Earth`:** Heavy mineral-plated primary wing-edges, stone-ridged brow crest, and crushing granite-dense talons built for vertical cliff impacts.
  * **`Ice`:** Translucent frost-edged pinions, icicle-barbed wing-joints, and crystalline rime coating a sharp pale-slate crest.
  * **`Electric`:** Magnetized iron-sheen feathers standing on end with static charge, storm-cloud backlight silhouettes, and fulgurite-veined talons.
  * **`Dark`:** Soundless soot-black nocturnal plumage swallowing ambient light, gaunt skeletal wing-silhouettes, and piercing pale lunar eyes.
  * **`Light`:** Weathered ivory and tarnished-gold ceremonial plumage catching sharp dawn shafts, with prismatic bone-crest refraction.
  * **`Air`:** Ultra-swept razor-narrow glide wings, visible spiraling gale-ribbons off the wingtips, and effortless mastery of turbulent cyclone currents.
  * **`Sand`:** Eroded ochre-and-slate dust-shielded plumage, amber desert-glass beak ridges, and low skimming agility through blinding dry sandstorms.

### `Beasts_F7` — الديدان العملاقة ومفترسات الأنفاق والأشواك *(الأصل: Great Worms, Subterranean Burrowers & Bramble-Beasts)*
* **المعالجة:** ⚠️ Purify & Upgrade (تنقية وتطوير)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=10` | `AB_Stance=0` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #491, #647, #736, #850, #966, #1050, #1138, #1258, #1311, #1468
  * `AB_Stance IDs`: — | `Evolving IDs`: #1191
* **`family_identity`:** Primordial Burrow Wyrms — colossal armored subterranean devourers and segmented bedrock-drilling horrors
* **`morphological_invariants`:** Massive ring-segmented armored subterranean body built to bore through solid stone, roots, or dunes ; Radial crushing tooth-plates or interlocking armored mandible-rings around a terrifying maw
* **`allowed_variations`:** Dune-breaching leviathan wyrms, briar-spined root-devourers, obsidian-ringed chasm-borers
* **`forbidden_forms`:** Cute moles, tiny garden worms, fat pale maggots/grubs, or ordinary pangolins
* **`coherence_rule`:** Every ring-plate and jaw-hook must serve subterranean tunneling mechanics with immense scale and menace.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Fissured basalt-like hide venting dry internal furnace heat, charred horn-plates, and glowing hearth-cracks along massive crushing shoulders.
  * **`Water`:** Barnacle-and-shell reinforced coastal megafauna hide, tidal pressure-resistant bulk, and heavy drenched slate-jade scales emerging from surf.
  * **`Nature`:** Ancient timber-and-moss encrusted shoulders, gnarled living root-horns, and towering primeval woodland mass.
  * **`Earth`:** Interlocking raw granite slabs fused into natural hide, exposed raw copper/iron ore seams, and earth-splitting colossal limbs.
  * **`Ice`:** Glacier-encrusted titanic shoulders, jagged permafrost horn-crowns, and translucent black-ice carapace ridges.
  * **`Electric`:** Lodestone-veined monolithic bulk levitating loose iron pebbles around its stride, backed by storm-bolt sky illumination.
  * **`Dark`:** Obsidian-black scarred primeval bulk shrouded in low creeping gloom, with hollow pale eyes set deep beneath massive bone brows.
  * **`Light`:** Sun-bleached fossil-ivory plates and antique gilded horn-ridges radiating stark blinding dawn contrast.
  * **`Air`:** Wind-carved crag-behemoth mass with sweeping storm-cloud manes and gale-shattering highland stature.
  * **`Sand`:** Sandstone-eroded colossal carapace, fused desert-glass horn-blades, and cascading dry dune-streams shedding off its flanks.

### `Beasts_F8` — التنانين البدائية والديناصورات والبهيموث *(الأصل: Dragons, Wyverns & Prehistoric Behemoths)*
* **المعالجة:** ✅ Keep & Refine (الحفاظ والتنقيح)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=8` | `AB_Stance=2` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #547, #655, #732, #866, #959, #1255, #1322, #1438
  * `AB_Stance IDs`: #1069, #1170 | `Evolving IDs`: #1142
* **`family_identity`:** Primordial Dragon Beasts — primal fleshy, heavy-horned ancient dragons, wyverns, and elder drakes
* **`morphological_invariants`:** Heavy muscular primeval draconic anatomy with coarse battle-scarred scales, powerful jaw musculature, and archaic horns ; Raw physical wilderness dominance (distinct from astral Celestials #4, skeletal Undead #4, and tentacled Abyssals #1)
* **`allowed_variations`:** Four-legged elder dragons, agile ridge-wyverns, heavy wingless primeval drakes, horned sky-tyrants
* **`forbidden_forms`:** Eastern Chinese noodle dragons, cartoonish friendly dinosaurs, or sleek glowing celestial/void dragon lookalikes
* **`coherence_rule`:** Primal flesh-and-scale dragon weight — grounded, scarred, ancient, and terrifying.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Ash-hardened metallic-sheen pinions, dry thermal updraft gliding, scorched obsidian beak/crest, and smoldering ember-lit wing-seams (zero water).
  * **`Water`:** Slick waterproof storm-slate plumage, webbed hydrodynamic wing-tips for diving into dark surf, and cold pale bioluminescent crest-markings.
  * **`Nature`:** Bark-scaled wing-shoulders, leaf-edged serrated feathers, thorn-spurred talons, and drifting canopy spore-trails.
  * **`Earth`:** Heavy mineral-plated primary wing-edges, stone-ridged brow crest, and crushing granite-dense talons built for vertical cliff impacts.
  * **`Ice`:** Translucent frost-edged pinions, icicle-barbed wing-joints, and crystalline rime coating a sharp pale-slate crest.
  * **`Electric`:** Magnetized iron-sheen feathers standing on end with static charge, storm-cloud backlight silhouettes, and fulgurite-veined talons.
  * **`Dark`:** Soundless soot-black nocturnal plumage swallowing ambient light, gaunt skeletal wing-silhouettes, and piercing pale lunar eyes.
  * **`Light`:** Weathered ivory and tarnished-gold ceremonial plumage catching sharp dawn shafts, with prismatic bone-crest refraction.
  * **`Air`:** Ultra-swept razor-narrow glide wings, visible spiraling gale-ribbons off the wingtips, and effortless mastery of turbulent cyclone currents.
  * **`Sand`:** Eroded ochre-and-slate dust-shielded plumage, amber desert-glass beak ridges, and low skimming agility through blinding dry sandstorms.

## 2. عشيرة `Warriors` (`8` فصائل)

### `Warriors_F1` — الفرسان المدرّعون والبلادين *(الأصل: Armored Knights & Paladins)*
* **المعالجة:** ✅ Keep & Refine (الحفاظ والتنقيح)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=9` | `AB_Stance=1` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #565, #633, #710, #875, #989, #1164, #1179, #1300, #1441
  * `AB_Stance IDs`: #838 | `Evolving IDs`: #1483
* **`family_identity`:** Armored Knights & Oath-Paladins — disciplined dark-fantasy heavy vanguard champions
* **`morphological_invariants`:** Smooth sculpted or fluted antique dark-fantasy plate armor with layered pauldrons and battle-worn heraldic drapery ; Commanding upright or dynamic martial posture with masterwork forged melee weaponry (or armored gauntlet vigilance)
* **`allowed_variations`:** Enclosed archaic helms (~80%) and uncovered mature adult scarred faces (~20%, varied ages/genders — not always old bearded men) ; Greatswords, war-hammers, halberds, or sheathed-blade commanding vanguard stances
* **`forbidden_forms`:** Modern machined bolts/rivets/studs on chests, real-world historical crusader crosses/flags, or generic hand-shields hiding the body
* **`coherence_rule`:** Original dark-fantasy metalwork with functional articulation, antique wear, and noble grim weight.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Heat-darkened smooth fluted forge-steel, scorched ember-edged cloak hems, and glowing furnace-tempered weapon edges (zero water, zero chest-bolts).
  * **`Water`:** Salt-weathered dark marine bronze and drenched oilskin cloaks, rain-slicked surfaces, and surging dark coastal surf atmosphere (zero floating water-splashes next to blades).
  * **`Nature`:** Living ironwood-inlaid smooth armor plates, moss-draped dark cloaks, and thorn-forged organic blades.
  * **`Earth`:** Massive chiseled granite-and-iron war-plate with raw copper inlays and heavy bedrock-splitting momentum.
  * **`Ice`:** Mirror-polished black-ice forged war-plate, frost-rimmed cloaks, and brittle crystalline weapon edges under polar twilight.
  * **`Electric`:** Magnetized storm-darkened steel attracting floating fulgurite shards, static-lifted cloak edges, and distant tempest thunderbolts (zero tiny lightning scribbles on blades).
  * **`Dark`:** Corroded midnight-iron plate swallowing ambient light, tattered soot-black war-mantles, and stark cold eye-glints (zero chains, zero cartoon purple).
  * **`Light`:** Sculpted ivory-enamel and tarnished antique-gold plate catching piercing dawn shafts with serene solemnity.
  * **`Air`:** Aerodynamic lightweight fluted silver-slate armor, wind-whipped heraldic scarves, and effortless highland agility.
  * **`Sand`:** Wind-scoured matte bronze and layered sun-bleached desert-cloth wraps, fused desert-glass blades, and dry swirling dune dust (zero Pharaonic motifs).

### `Warriors_F2` — الأوركس والغوبلن المقاتلون *(الأصل: Orc Warlords & Goblin Raiders)*
* **المعالجة:** ⚠️ Purify & Upgrade (تنقية وتطوير)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=9` | `AB_Stance=1` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #494, #573, #704, #799, #871, #993, #1088, #1336, #1395
  * `AB_Stance IDs`: #1201 | `Evolving IDs`: #1488
* **`family_identity`:** Orc Warlords & Grim Raiders — fierce tusked war-captains and lean ruthless shadow-raiders
* **`morphological_invariants`:** Heavy scarred tusked warlord musculature or lean wiry ruthless raider frame clad in battered crude-forged iron and hide ; Serious, menacing dark-fantasy martial presence with brutal cleavers, war-picks, or hooked raid-blades
* **`allowed_variations`:** Towering scarred orc war-captains, bone-mantled berserkers, and grim hook-blade night-raiders
* **`forbidden_forms`:** Comedic green cartoon goblins, goofy oversized ears/noses, or silly slapstick expressions
* **`coherence_rule`:** Grim, dangerous tribal military discipline — every scar and crude-forged plate tells a story of survival.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Heat-darkened smooth fluted forge-steel, scorched ember-edged cloak hems, and glowing furnace-tempered weapon edges (zero water, zero chest-bolts).
  * **`Water`:** Salt-weathered dark marine bronze and drenched oilskin cloaks, rain-slicked surfaces, and surging dark coastal surf atmosphere (zero floating water-splashes next to blades).
  * **`Nature`:** Living ironwood-inlaid smooth armor plates, moss-draped dark cloaks, and thorn-forged organic blades.
  * **`Earth`:** Massive chiseled granite-and-iron war-plate with raw copper inlays and heavy bedrock-splitting momentum.
  * **`Ice`:** Mirror-polished black-ice forged war-plate, frost-rimmed cloaks, and brittle crystalline weapon edges under polar twilight.
  * **`Electric`:** Magnetized storm-darkened steel attracting floating fulgurite shards, static-lifted cloak edges, and distant tempest thunderbolts (zero tiny lightning scribbles on blades).
  * **`Dark`:** Corroded midnight-iron plate swallowing ambient light, tattered soot-black war-mantles, and stark cold eye-glints (zero chains, zero cartoon purple).
  * **`Light`:** Sculpted ivory-enamel and tarnished antique-gold plate catching piercing dawn shafts with serene solemnity.
  * **`Air`:** Aerodynamic lightweight fluted silver-slate armor, wind-whipped heraldic scarves, and effortless highland agility.
  * **`Sand`:** Wind-scoured matte bronze and layered sun-bleached desert-cloth wraps, fused desert-glass blades, and dry swirling dune dust (zero Pharaonic motifs).

### `Warriors_F3` — أسياد النصل والمبارزون المقنّعون *(الأصل: Masked Blade Masters & Twin-Blade Duelists)*
* **المعالجة:** ✅ Keep & Refine (الحفاظ والتنقيح)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=9` | `AB_Stance=1` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #549, #694, #870, #931, #974, #1129, #1256, #1297, #1373
  * `AB_Stance IDs`: #588 | `Evolving IDs`: #1493
* **`family_identity`:** Blade Masters & Twin-Sword Duelists — lethal precision swordmasters in sleek dark-fantasy attire
* **`morphological_invariants`:** Agile, poised duelist silhouette in tailored dark-leather and smooth sculpted light plate with flowing weathered cloak/scarf ; Masterwork curved sabers, twin estocs, or crescent blades wielded with razor precision
* **`allowed_variations`:** Porcelain or iron dueling masks (~80%) and uncovered sharp-featured prime-age adult faces (~20%) ; Upright poised guard, mid-parry flourish, or sweeping flanking cut
* **`forbidden_forms`:** Japanese Samurai armor, katanas, anime sword poses, or bulky tank armor
* **`coherence_rule`:** Original European/dark-fantasy duelist elegance — lethal economy of motion and razor silhouette.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Heat-darkened smooth fluted forge-steel, scorched ember-edged cloak hems, and glowing furnace-tempered weapon edges (zero water, zero chest-bolts).
  * **`Water`:** Salt-weathered dark marine bronze and drenched oilskin cloaks, rain-slicked surfaces, and surging dark coastal surf atmosphere (zero floating water-splashes next to blades).
  * **`Nature`:** Living ironwood-inlaid smooth armor plates, moss-draped dark cloaks, and thorn-forged organic blades.
  * **`Earth`:** Massive chiseled granite-and-iron war-plate with raw copper inlays and heavy bedrock-splitting momentum.
  * **`Ice`:** Mirror-polished black-ice forged war-plate, frost-rimmed cloaks, and brittle crystalline weapon edges under polar twilight.
  * **`Electric`:** Magnetized storm-darkened steel attracting floating fulgurite shards, static-lifted cloak edges, and distant tempest thunderbolts (zero tiny lightning scribbles on blades).
  * **`Dark`:** Corroded midnight-iron plate swallowing ambient light, tattered soot-black war-mantles, and stark cold eye-glints (zero chains, zero cartoon purple).
  * **`Light`:** Sculpted ivory-enamel and tarnished antique-gold plate catching piercing dawn shafts with serene solemnity.
  * **`Air`:** Aerodynamic lightweight fluted silver-slate armor, wind-whipped heraldic scarves, and effortless highland agility.
  * **`Sand`:** Wind-scoured matte bronze and layered sun-bleached desert-cloth wraps, fused desert-glass blades, and dry swirling dune dust (zero Pharaonic motifs).

### `Warriors_F4` — محاربو الوحشية والفؤوس والأقزام الرونيون *(الأصل: Feral Berserkers, Great-Axers & Dwarven Ironbreakers)*
* **المعالجة:** ✅ Keep & Refine (الحفاظ والتنقيح)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=10` | `AB_Stance=0` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #478, #608, #690, #832, #923, #1046, #1075, #1225, #1323, #1412
  * `AB_Stance IDs`: — | `Evolving IDs`: #524
* **`family_identity`:** Feral Berserkers & Dwarven Ironbreakers — relentless heavy-axe reavers and stout runic dwarven champions
* **`morphological_invariants`:** Dense muscular heavy-infantry build (tall scarred berserkers or broad stout iron-bearded dwarven champions) ; Massive double-bitted great-axes, forge-mauls, or war-picks paired with heavy hammered antique iron plates
* **`allowed_variations`:** Fur-mantled mountain reavers, smooth-plated dwarven forge-wardens, twin-hatchet storm-fighters
* **`forbidden_forms`:** Real-world Viking horned/spectacle helms, cartoonish comical dwarves, or modern chest-rivets/bolts
* **`coherence_rule`:** Heavy kinetic impact and unbreakable physical grit grounded in original dark-fantasy forgecraft.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Heat-darkened smooth fluted forge-steel, scorched ember-edged cloak hems, and glowing furnace-tempered weapon edges (zero water, zero chest-bolts).
  * **`Water`:** Salt-weathered dark marine bronze and drenched oilskin cloaks, rain-slicked surfaces, and surging dark coastal surf atmosphere (zero floating water-splashes next to blades).
  * **`Nature`:** Living ironwood-inlaid smooth armor plates, moss-draped dark cloaks, and thorn-forged organic blades.
  * **`Earth`:** Massive chiseled granite-and-iron war-plate with raw copper inlays and heavy bedrock-splitting momentum.
  * **`Ice`:** Mirror-polished black-ice forged war-plate, frost-rimmed cloaks, and brittle crystalline weapon edges under polar twilight.
  * **`Electric`:** Magnetized storm-darkened steel attracting floating fulgurite shards, static-lifted cloak edges, and distant tempest thunderbolts (zero tiny lightning scribbles on blades).
  * **`Dark`:** Corroded midnight-iron plate swallowing ambient light, tattered soot-black war-mantles, and stark cold eye-glints (zero chains, zero cartoon purple).
  * **`Light`:** Sculpted ivory-enamel and tarnished antique-gold plate catching piercing dawn shafts with serene solemnity.
  * **`Air`:** Aerodynamic lightweight fluted silver-slate armor, wind-whipped heraldic scarves, and effortless highland agility.
  * **`Sand`:** Wind-scoured matte bronze and layered sun-bleached desert-cloth wraps, fused desert-glass blades, and dry swirling dune dust (zero Pharaonic motifs).

### `Warriors_F5` — حملة التروس العظمى والرمّاحون المدرّعون *(الأصل: Bulwark Shield-Wardens & Great-Spearmen)*
* **المعالجة:** ✅ Keep & Refine (الحفاظ والتنقيح)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=10` | `AB_Stance=0` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #495, #604, #729, #839, #874, #1024, #1128, #1250, #1362, #1416
  * `AB_Stance IDs`: — | `Evolving IDs`: #1056
* **`family_identity`:** Bulwark Wardens & Great-Spearmen — immovable citadel gate-sentinels and long-reach polearm masters
* **`morphological_invariants`:** Tall, broad-shouldered fortress-warden silhouette anchored by heavy greaves, high gorget, and long polearm/halberd/pike ; Unshakable upright or braced defensive stance dominating the frame without hiding behind a generic round shield
* **`allowed_variations`:** Tower-spearmen, heavy halberdiers, partisan wardens, trident bastion guards
* **`forbidden_forms`:** Greek Hoplites, Roman legionaries, awkward flag-holding poses, or massive hand-shields covering the character
* **`coherence_rule`:** Architectural human fortress presence — clear open chest/shoulder silhouette backed by long reach weaponry.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Heat-darkened smooth fluted forge-steel, scorched ember-edged cloak hems, and glowing furnace-tempered weapon edges (zero water, zero chest-bolts).
  * **`Water`:** Salt-weathered dark marine bronze and drenched oilskin cloaks, rain-slicked surfaces, and surging dark coastal surf atmosphere (zero floating water-splashes next to blades).
  * **`Nature`:** Living ironwood-inlaid smooth armor plates, moss-draped dark cloaks, and thorn-forged organic blades.
  * **`Earth`:** Massive chiseled granite-and-iron war-plate with raw copper inlays and heavy bedrock-splitting momentum.
  * **`Ice`:** Mirror-polished black-ice forged war-plate, frost-rimmed cloaks, and brittle crystalline weapon edges under polar twilight.
  * **`Electric`:** Magnetized storm-darkened steel attracting floating fulgurite shards, static-lifted cloak edges, and distant tempest thunderbolts (zero tiny lightning scribbles on blades).
  * **`Dark`:** Corroded midnight-iron plate swallowing ambient light, tattered soot-black war-mantles, and stark cold eye-glints (zero chains, zero cartoon purple).
  * **`Light`:** Sculpted ivory-enamel and tarnished antique-gold plate catching piercing dawn shafts with serene solemnity.
  * **`Air`:** Aerodynamic lightweight fluted silver-slate armor, wind-whipped heraldic scarves, and effortless highland agility.
  * **`Sand`:** Wind-scoured matte bronze and layered sun-bleached desert-cloth wraps, fused desert-glass blades, and dry swirling dune dust (zero Pharaonic motifs).

### `Warriors_F6` — القتلة المقنّعون ومبارزو ورماة الجان (Elves) *(الأصل: Masked Assassins, Elven Blade-Dancers & Shadow-Archers)*
* **المعالجة:** ✅ Keep & Refine (الحفاظ والتنقيح)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=9` | `AB_Stance=1` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #472, #733, #834, #907, #1010, #1108, #1186, #1290, #1434
  * `AB_Stance IDs`: #627 | `Evolving IDs`: #1284
* **`family_identity`:** Shadow Assassins & Elven Blade-Dancers — silent agile infiltrators, elven recurve-snipers, and night-stalkers
* **`morphological_invariants`:** Lean, light-armored stealth silhouette in layered matte dark cloth and fitted leather ; Precision recurve bows, twin daggers, katars, or curved elven glaives with calm calculating demeanor
* **`allowed_variations`:** Shadowed hoods/masks and uncovered sharp-featured adult elven faces ; Perched ambush stillness, upright shadow vigil, or silent flanking strike
* **`forbidden_forms`:** Heavy plate armor, Japanese ninja costumes, or glowing neon stealth trails
* **`coherence_rule`:** Weightless lethal elegance — every piece of cloth and leather serves silent movement.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Heat-darkened smooth fluted forge-steel, scorched ember-edged cloak hems, and glowing furnace-tempered weapon edges (zero water, zero chest-bolts).
  * **`Water`:** Salt-weathered dark marine bronze and drenched oilskin cloaks, rain-slicked surfaces, and surging dark coastal surf atmosphere (zero floating water-splashes next to blades).
  * **`Nature`:** Living ironwood-inlaid smooth armor plates, moss-draped dark cloaks, and thorn-forged organic blades.
  * **`Earth`:** Massive chiseled granite-and-iron war-plate with raw copper inlays and heavy bedrock-splitting momentum.
  * **`Ice`:** Mirror-polished black-ice forged war-plate, frost-rimmed cloaks, and brittle crystalline weapon edges under polar twilight.
  * **`Electric`:** Magnetized storm-darkened steel attracting floating fulgurite shards, static-lifted cloak edges, and distant tempest thunderbolts (zero tiny lightning scribbles on blades).
  * **`Dark`:** Corroded midnight-iron plate swallowing ambient light, tattered soot-black war-mantles, and stark cold eye-glints (zero chains, zero cartoon purple).
  * **`Light`:** Sculpted ivory-enamel and tarnished antique-gold plate catching piercing dawn shafts with serene solemnity.
  * **`Air`:** Aerodynamic lightweight fluted silver-slate armor, wind-whipped heraldic scarves, and effortless highland agility.
  * **`Sand`:** Wind-scoured matte bronze and layered sun-bleached desert-cloth wraps, fused desert-glass blades, and dry swirling dune dust (zero Pharaonic motifs).

### `Warriors_F7` — فرسان الخيالة المدرّعون والرمّاحون *(الأصل: Heavy Cavalry, Armored Lancers & War-Riders)*
* **المعالجة:** ✅ Keep & Refine (الحفاظ والتنقيح)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=8` | `AB_Stance=2` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #543, #735, #837, #939, #979, #1169, #1231, #1356
  * `AB_Stance IDs`: #670, #1377 | `Evolving IDs`: #802
* **`family_identity`:** Heavy Cavalry & Armored War-Riders — towering shock-lancers mounted on dark-fantasy barded war-beasts
* **`morphological_invariants`:** Unified armored rider-and-mount silhouette with sculpted antique barding and heavy war-lance, halberd, or mace ; Commanding elevated presence filling 75–80% of the vertical 3:4 portrait
* **`allowed_variations`:** Barded destriers, horned primeval war-mounts, shock-cataphracts, and mounted outriders
* **`forbidden_forms`:** Historical medieval tournament jousting flags/heraldry, real-world national banners, or awkward tiny horses
* **`coherence_rule`:** Rider and mount act as one monumental armored war-machine with original dark-fantasy barding.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Heat-darkened smooth fluted forge-steel, scorched ember-edged cloak hems, and glowing furnace-tempered weapon edges (zero water, zero chest-bolts).
  * **`Water`:** Salt-weathered dark marine bronze and drenched oilskin cloaks, rain-slicked surfaces, and surging dark coastal surf atmosphere (zero floating water-splashes next to blades).
  * **`Nature`:** Living ironwood-inlaid smooth armor plates, moss-draped dark cloaks, and thorn-forged organic blades.
  * **`Earth`:** Massive chiseled granite-and-iron war-plate with raw copper inlays and heavy bedrock-splitting momentum.
  * **`Ice`:** Mirror-polished black-ice forged war-plate, frost-rimmed cloaks, and brittle crystalline weapon edges under polar twilight.
  * **`Electric`:** Magnetized storm-darkened steel attracting floating fulgurite shards, static-lifted cloak edges, and distant tempest thunderbolts (zero tiny lightning scribbles on blades).
  * **`Dark`:** Corroded midnight-iron plate swallowing ambient light, tattered soot-black war-mantles, and stark cold eye-glints (zero chains, zero cartoon purple).
  * **`Light`:** Sculpted ivory-enamel and tarnished antique-gold plate catching piercing dawn shafts with serene solemnity.
  * **`Air`:** Aerodynamic lightweight fluted silver-slate armor, wind-whipped heraldic scarves, and effortless highland agility.
  * **`Sand`:** Wind-scoured matte bronze and layered sun-bleached desert-cloth wraps, fused desert-glass blades, and dry swirling dune dust (zero Pharaonic motifs).

### `Warriors_F8` — أميرات الحرب والمقاتلات المجنّحات وقادة الجيوش *(الأصل: Winged War-Maidens, Adult War-Queens & Apex Warlords)*
* **المعالجة:** ✅ Keep & Refine (الحفاظ والتنقيح)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=9` | `AB_Stance=1` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #564, #666, #867, #908, #1065, #1147, #1209, #1350, #1451
  * `AB_Stance IDs`: #769 | `Evolving IDs`: #943
* **`family_identity`:** Adult War-Queens, Winged War-Maidens & Apex Warlords — sovereign battle-royalty and supreme army marshals
* **`morphological_invariants`:** Regal masterwork sculpted battle-plate with flowing sovereign cape and heirloom war-glaive, twin blades, or command halberd ; Graceful mature adult noble features (for War-Queens/Maidens) or imposing sovereign helm (for Apex Warlords)
* **`allowed_variations`:** Crowned adult battle-princesses, winged war-empresses, supreme armored legion-marshals
* **`forbidden_forms`:** Anime faces, young/teenage looks, Scandinavian Valkyrie tropes, or awkward flag-holding poses
* **`coherence_rule`:** Supreme regal battlefield authority painted with classic old-master portrait dignity.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Heat-darkened smooth fluted forge-steel, scorched ember-edged cloak hems, and glowing furnace-tempered weapon edges (zero water, zero chest-bolts).
  * **`Water`:** Salt-weathered dark marine bronze and drenched oilskin cloaks, rain-slicked surfaces, and surging dark coastal surf atmosphere (zero floating water-splashes next to blades).
  * **`Nature`:** Living ironwood-inlaid smooth armor plates, moss-draped dark cloaks, and thorn-forged organic blades.
  * **`Earth`:** Massive chiseled granite-and-iron war-plate with raw copper inlays and heavy bedrock-splitting momentum.
  * **`Ice`:** Mirror-polished black-ice forged war-plate, frost-rimmed cloaks, and brittle crystalline weapon edges under polar twilight.
  * **`Electric`:** Magnetized storm-darkened steel attracting floating fulgurite shards, static-lifted cloak edges, and distant tempest thunderbolts (zero tiny lightning scribbles on blades).
  * **`Dark`:** Corroded midnight-iron plate swallowing ambient light, tattered soot-black war-mantles, and stark cold eye-glints (zero chains, zero cartoon purple).
  * **`Light`:** Sculpted ivory-enamel and tarnished antique-gold plate catching piercing dawn shafts with serene solemnity.
  * **`Air`:** Aerodynamic lightweight fluted silver-slate armor, wind-whipped heraldic scarves, and effortless highland agility.
  * **`Sand`:** Wind-scoured matte bronze and layered sun-bleached desert-cloth wraps, fused desert-glass blades, and dry swirling dune dust (zero Pharaonic motifs).

## 3. عشيرة `Insects` (`8` فصائل)

### `Insects_F1` — العقارب والعقارب البحرية البدائية *(الأصل: Scorpions & Prehistoric Sea Scorpions)*
* **المعالجة:** ✅ Keep & Refine (الحفاظ والتنقيح)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=9` | `AB_Stance=1` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #473, #686, #783, #888, #975, #1091, #1171, #1319, #1406
  * `AB_Stance IDs`: #576 | `Evolving IDs`: #1472
* **`family_identity`:** Armored Dread-Scorpions & Prehistoric Eurypterids — monumental segmented pincer-and-stinger titans
* **`morphological_invariants`:** 100% segmented arthropod exoskeleton with heavy armored tail arching into a lethal stinger and massive twin pincers ; Benchmarked to Golden Reference #473: sculpted obsidian/mineral chitin plates and menacing compound eyes
* **`allowed_variations`:** Emperor-carapace scorpions, prehistoric sea-scorpion forms, twin-stinger burrowers, broad-clawed fortress scorpions
* **`forbidden_forms`:** Humanoid torsos (reserved for Hybrids #7), flat recolored toy bugs, or filthy vermin
* **`coherence_rule`:** Mechanical precision of real arthropod joints scaled up to terrifying ancient dark-fantasy grandeur.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Scorched obsidian-chitin segments with hairline glowing furnace-veins between joints and dry ember-tipped mandibles.
  * **`Water`:** Irridescent deep-trench crustacean-like chitin plates, hydro-streamlined jointed limbs, and pale bioluminescent thorax seams.
  * **`Nature`:** Bark-textured camouflage chitin, living thorn-spurs along leg segments, and drifting amber fungal spores.
  * **`Earth`:** Heavy mineral-calcified granite chitin armor, raw ore-veined pincers, and subterranean rock-crushing mandibles.
  * **`Ice`:** Translucent crystalline cryo-chitin exoskeleton resembling sculpted glacier glass with razor frost ridges along every joint.
  * **`Electric`:** Conductive metallic-sheen carapace crackling with static between antennae and levitating magnetized grit around its stride.
  * **`Dark`:** Matte pitch-black nocturnal exoskeleton absorbing light, crimson-or-pale compound eye-glints, and creeping shadow-mist.
  * **`Light`:** Polished pearl-ivory and antique-gold carapace refracting sharp prismatic light across geometric chitin plates.
  * **`Air`:** Feather-light fluted translucent wings, swept aerodynamic thorax plates, and razor wind-cutting aerial agility.
  * **`Sand`:** Abraded matte sandstone-and-bronze chitin adapted for dry dune-burrowing, with fused desert-glass pincer edges.

### `Insects_F2` — العناكب والنسّاجون وعناكب الجمل *(الأصل: Arachnids, Web-Weavers & Solifugae)*
* **المعالجة:** ✅ Keep & Refine (الحفاظ والتنقيح)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=9` | `AB_Stance=1` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #520, #595, #696, #821, #968, #1000, #1077, #1369, #1440
  * `AB_Stance IDs`: #1244 | `Evolving IDs`: #1474
* **`family_identity`:** Shadow Arachnids & Silk-Weavers — gothic giant orb-weavers, trapdoor ambushers, and crypt-stalkers
* **`morphological_invariants`:** Eight-legged segmented arachnid silhouette with glistening sculpted carapace, clustered dark eyes, and venomous chelicerae ; Natural glistening silk-strands or ancient stone-lair framing
* **`allowed_variations`:** Long-legged canopy weavers, heavy-fanged trapdoor hunters, horned armored tarantula-kin
* **`forbidden_forms`:** Half-human Drider/Arachne bodies (reserved for Hybrids #7) or cartoonish furry spiders
* **`coherence_rule`:** Graceful, chilling arachnid tension with crisp silhouette separation between legs and backdrop.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Scorched obsidian-chitin segments with hairline glowing furnace-veins between joints and dry ember-tipped mandibles.
  * **`Water`:** Irridescent deep-trench crustacean-like chitin plates, hydro-streamlined jointed limbs, and pale bioluminescent thorax seams.
  * **`Nature`:** Bark-textured camouflage chitin, living thorn-spurs along leg segments, and drifting amber fungal spores.
  * **`Earth`:** Heavy mineral-calcified granite chitin armor, raw ore-veined pincers, and subterranean rock-crushing mandibles.
  * **`Ice`:** Translucent crystalline cryo-chitin exoskeleton resembling sculpted glacier glass with razor frost ridges along every joint.
  * **`Electric`:** Conductive metallic-sheen carapace crackling with static between antennae and levitating magnetized grit around its stride.
  * **`Dark`:** Matte pitch-black nocturnal exoskeleton absorbing light, crimson-or-pale compound eye-glints, and creeping shadow-mist.
  * **`Light`:** Polished pearl-ivory and antique-gold carapace refracting sharp prismatic light across geometric chitin plates.
  * **`Air`:** Feather-light fluted translucent wings, swept aerodynamic thorax plates, and razor wind-cutting aerial agility.
  * **`Sand`:** Abraded matte sandstone-and-bronze chitin adapted for dry dune-burrowing, with fused desert-glass pincer edges.

### `Insects_F3` — الخنافس المدرّعة وثلاثيات الفصوص البدائية *(الأصل: Armored Beetles & Prehistoric Trilobites)*
* **المعالجة:** ✅ Keep & Refine (الحفاظ والتنقيح)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=10` | `AB_Stance=0` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #539, #584, #728, #852, #937, #994, #1130, #1176, #1312, #1409
  * `AB_Stance IDs`: — | `Evolving IDs`: #1491
* **`family_identity`:** Armored Siege-Beetles & Ancient Trilobites — living chitinous fortresses and horned ramming juggernauts
* **`morphological_invariants`:** Thick dome-like overlapping elytra or trilobite carapace plates acting as natural living siege-armor ; Massive forked horn-prows or shearing stag-mandibles
* **`allowed_variations`:** Horned rhinoceros siege-beetles, layered fossil trilobites, twin-pronged goliath carapaces
* **`forbidden_forms`:** Disgusting cockroaches, shiny cartoon scarabs, Egyptian scarab motifs, or filthy vermin
* **`coherence_rule`:** Regal armored-knight dignity translated into pure chitinous coleopteran/trilobite anatomy.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Scorched obsidian-chitin segments with hairline glowing furnace-veins between joints and dry ember-tipped mandibles.
  * **`Water`:** Irridescent deep-trench crustacean-like chitin plates, hydro-streamlined jointed limbs, and pale bioluminescent thorax seams.
  * **`Nature`:** Bark-textured camouflage chitin, living thorn-spurs along leg segments, and drifting amber fungal spores.
  * **`Earth`:** Heavy mineral-calcified granite chitin armor, raw ore-veined pincers, and subterranean rock-crushing mandibles.
  * **`Ice`:** Translucent crystalline cryo-chitin exoskeleton resembling sculpted glacier glass with razor frost ridges along every joint.
  * **`Electric`:** Conductive metallic-sheen carapace crackling with static between antennae and levitating magnetized grit around its stride.
  * **`Dark`:** Matte pitch-black nocturnal exoskeleton absorbing light, crimson-or-pale compound eye-glints, and creeping shadow-mist.
  * **`Light`:** Polished pearl-ivory and antique-gold carapace refracting sharp prismatic light across geometric chitin plates.
  * **`Air`:** Feather-light fluted translucent wings, swept aerodynamic thorax plates, and razor wind-cutting aerial agility.
  * **`Sand`:** Abraded matte sandstone-and-bronze chitin adapted for dry dune-burrowing, with fused desert-glass pincer edges.

### `Insects_F4` — الدبابير والزنابير وملكات الخلايا *(الأصل: Hornets, Wasps & Hive Queens)*
* **المعالجة:** 🔄 Rebuild from Scratch (إعادة بناء تشريحي)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=9` | `AB_Stance=1` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #540, #605, #749, #805, #892, #985, #1113, #1224, #1411
  * `AB_Stance IDs`: #1339 | `Evolving IDs`: #578
* **`family_identity`:** Chitin Hive Knights — regal armored winged hive-guardians and obsidian-plated aerial arthropod sentinels
* **`morphological_invariants`:** Sleek, heavily armored dark-chitin winged arthropod guardian with sculpted thoracic crest, iridescent veined wings, and lance-like stinger/mandibles ; Noble militarized hive-warrior silhouette (distinct from Brood Sovereigns #8)
* **`allowed_variations`:** Obsidian-armored aerial hive-lancers, four-winged chitin sentinels, crowned royal hive-escorts
* **`forbidden_forms`:** Ordinary yellow-and-black striped kitchen wasps/hornets, buzzing houseflies, or disgusting pests ; Humanoid bodies wearing insect costumes
* **`coherence_rule`:** Looks like a terrifying armored aerial predator of an ancient subterranean hive-empire — zero garden wasp vibes.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Scorched obsidian-chitin segments with hairline glowing furnace-veins between joints and dry ember-tipped mandibles.
  * **`Water`:** Irridescent deep-trench crustacean-like chitin plates, hydro-streamlined jointed limbs, and pale bioluminescent thorax seams.
  * **`Nature`:** Bark-textured camouflage chitin, living thorn-spurs along leg segments, and drifting amber fungal spores.
  * **`Earth`:** Heavy mineral-calcified granite chitin armor, raw ore-veined pincers, and subterranean rock-crushing mandibles.
  * **`Ice`:** Translucent crystalline cryo-chitin exoskeleton resembling sculpted glacier glass with razor frost ridges along every joint.
  * **`Electric`:** Conductive metallic-sheen carapace crackling with static between antennae and levitating magnetized grit around its stride.
  * **`Dark`:** Matte pitch-black nocturnal exoskeleton absorbing light, crimson-or-pale compound eye-glints, and creeping shadow-mist.
  * **`Light`:** Polished pearl-ivory and antique-gold carapace refracting sharp prismatic light across geometric chitin plates.
  * **`Air`:** Feather-light fluted translucent wings, swept aerodynamic thorax plates, and razor wind-cutting aerial agility.
  * **`Sand`:** Abraded matte sandstone-and-bronze chitin adapted for dry dune-burrowing, with fused desert-glass pincer edges.

### `Insects_F5` — السرعوف القاتل والجراد وحشرات الأشواك *(الأصل: Mantises, Locusts & Thorn-Bugs)*
* **المعالجة:** ⚠️ Purify & Upgrade (تنقية وتطوير)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=9` | `AB_Stance=1` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #497, #586, #853, #916, #990, #1105, #1187, #1354, #1427
  * `AB_Stance IDs`: #689 | `Evolving IDs`: #756
* **`family_identity`:** Blade-Limbed Thorn Reapers — sleek predatory scythe-armed mantises and thorn-armored ambush arthropods
* **`morphological_invariants`:** Upright elongated thorax with twin serrated raptorial scythe-forelegs and sharp triangular armored head ; Razor-clean silhouette designed for surgical ambush predation
* **`allowed_variations`:** Orchid-crested ambush mantises, thorn-plated bramble-reapers, obsidian-blade giant mantises
* **`forbidden_forms`:** Plain grasshoppers, goofy stick-bugs, or swarms of tiny locusts
* **`coherence_rule`:** Lethal blade-like elegance — every limb folds like natural dark-fantasy weaponry.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Scorched obsidian-chitin segments with hairline glowing furnace-veins between joints and dry ember-tipped mandibles.
  * **`Water`:** Irridescent deep-trench crustacean-like chitin plates, hydro-streamlined jointed limbs, and pale bioluminescent thorax seams.
  * **`Nature`:** Bark-textured camouflage chitin, living thorn-spurs along leg segments, and drifting amber fungal spores.
  * **`Earth`:** Heavy mineral-calcified granite chitin armor, raw ore-veined pincers, and subterranean rock-crushing mandibles.
  * **`Ice`:** Translucent crystalline cryo-chitin exoskeleton resembling sculpted glacier glass with razor frost ridges along every joint.
  * **`Electric`:** Conductive metallic-sheen carapace crackling with static between antennae and levitating magnetized grit around its stride.
  * **`Dark`:** Matte pitch-black nocturnal exoskeleton absorbing light, crimson-or-pale compound eye-glints, and creeping shadow-mist.
  * **`Light`:** Polished pearl-ivory and antique-gold carapace refracting sharp prismatic light across geometric chitin plates.
  * **`Air`:** Feather-light fluted translucent wings, swept aerodynamic thorax plates, and razor wind-cutting aerial agility.
  * **`Sand`:** Abraded matte sandstone-and-bronze chitin adapted for dry dune-burrowing, with fused desert-glass pincer edges.

### `Insects_F6` — العثّات الكابوسية واليعاسيب البدائية *(الأصل: Nightmare Moths & Giant Dragonflies)*
* **المعالجة:** ✅ Keep & Refine (الحفاظ والتنقيح)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=9` | `AB_Stance=1` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #656, #682, #844, #909, #1006, #1106, #1218, #1351, #1446
  * `AB_Stance IDs`: #532 | `Evolving IDs`: #1214
* **`family_identity`:** Nightmare Moths & Primeval Dragonflies — haunting gothic giant moths and ancient four-winged aerial hunters
* **`morphological_invariants`:** Broad velvety patterned wings (natural skull/eclipse/eye-spot markings) or translucent veined prehistoric dragonfly wings ; Feathered antennae and eerie silent nocturnal presence
* **`allowed_variations`:** Eclipse atlas-moths, crypt-dust luna-moths, armored four-winged primordial dragonflies
* **`forbidden_forms`:** Bright cartoon butterflies, fairy wings, or messy houseflies
* **`coherence_rule`:** Haunting gothic beauty — eerie stillness, rich velvet-and-chitin texture, and natural wing geometry.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Scorched obsidian-chitin segments with hairline glowing furnace-veins between joints and dry ember-tipped mandibles.
  * **`Water`:** Irridescent deep-trench crustacean-like chitin plates, hydro-streamlined jointed limbs, and pale bioluminescent thorax seams.
  * **`Nature`:** Bark-textured camouflage chitin, living thorn-spurs along leg segments, and drifting amber fungal spores.
  * **`Earth`:** Heavy mineral-calcified granite chitin armor, raw ore-veined pincers, and subterranean rock-crushing mandibles.
  * **`Ice`:** Translucent crystalline cryo-chitin exoskeleton resembling sculpted glacier glass with razor frost ridges along every joint.
  * **`Electric`:** Conductive metallic-sheen carapace crackling with static between antennae and levitating magnetized grit around its stride.
  * **`Dark`:** Matte pitch-black nocturnal exoskeleton absorbing light, crimson-or-pale compound eye-glints, and creeping shadow-mist.
  * **`Light`:** Polished pearl-ivory and antique-gold carapace refracting sharp prismatic light across geometric chitin plates.
  * **`Air`:** Feather-light fluted translucent wings, swept aerodynamic thorax plates, and razor wind-cutting aerial agility.
  * **`Sand`:** Abraded matte sandstone-and-bronze chitin adapted for dry dune-burrowing, with fused desert-glass pincer edges.

### `Insects_F7` — النمل الحربي والترمايت والحريشات البدائية *(الأصل: Army Ants, Termites & Giant Centipedes)*
* **المعالجة:** 🔄 Rebuild from Scratch (إعادة بناء تشريحي)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=9` | `AB_Stance=1` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #542, #637, #726, #798, #963, #1012, #1162, #1259, #1449
  * `AB_Stance IDs`: #1343 | `Evolving IDs`: #1101
* **`family_identity`:** Obsidian Centipede Legions — colossal multi-segmented armored myriapods and scissor-jawed subterranean chitin horrors
* **`morphological_invariants`:** Elongated sinuous chain of interlocking armored obsidian/mineral carapace plates with dozens of hooked razor legs ; Massive venomous scissor-mandibles and sweeping segmented antennae
* **`allowed_variations`:** Coiling abyssal giant centipedes, armored millipede siege-rollers, tunnel-stalking scissor-jaw myriapods
* **`forbidden_forms`:** Soft pale termites, disgusting white ants, household ants, or squishy larvae
* **`coherence_rule`:** Terrifying armored-train predatory silhouette with gleaming dark segments and razor leg articulation.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Scorched obsidian-chitin segments with hairline glowing furnace-veins between joints and dry ember-tipped mandibles.
  * **`Water`:** Irridescent deep-trench crustacean-like chitin plates, hydro-streamlined jointed limbs, and pale bioluminescent thorax seams.
  * **`Nature`:** Bark-textured camouflage chitin, living thorn-spurs along leg segments, and drifting amber fungal spores.
  * **`Earth`:** Heavy mineral-calcified granite chitin armor, raw ore-veined pincers, and subterranean rock-crushing mandibles.
  * **`Ice`:** Translucent crystalline cryo-chitin exoskeleton resembling sculpted glacier glass with razor frost ridges along every joint.
  * **`Electric`:** Conductive metallic-sheen carapace crackling with static between antennae and levitating magnetized grit around its stride.
  * **`Dark`:** Matte pitch-black nocturnal exoskeleton absorbing light, crimson-or-pale compound eye-glints, and creeping shadow-mist.
  * **`Light`:** Polished pearl-ivory and antique-gold carapace refracting sharp prismatic light across geometric chitin plates.
  * **`Air`:** Feather-light fluted translucent wings, swept aerodynamic thorax plates, and razor wind-cutting aerial agility.
  * **`Sand`:** Abraded matte sandstone-and-bronze chitin adapted for dry dune-burrowing, with fused desert-glass pincer edges.

### `Insects_F8` — أمّهات الأعشاش واليرقات ومفترسات الكامبري *(الأصل: Broodmothers, Great Larvae & Cambrian Apex)*
* **المعالجة:** ⚠️ Purify & Upgrade (تنقية وتطوير)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=9` | `AB_Stance=1` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #650, #764, #847, #945, #1059, #1096, #1239, #1355, #1465
  * `AB_Stance IDs`: #560 | `Evolving IDs`: #1443
* **`family_identity`:** Ancient Brood Sovereigns — towering armored hive-matriarchs and prehistoric Cambrian apex arthropods
* **`morphological_invariants`:** Sovereign primordial arthropod silhouette: crowned chitin mantle, towering crest-plates, or prehistoric Cambrian radiodont/anomalocaris predatory anatomy ; Ancient matriarchal hive authority (distinct from rank-and-file Hive Knights #4)
* **`allowed_variations`:** Crowned chrysalis hive-empresses, prehistoric armored Cambrian apex predators, towering brood-citadel sovereigns
* **`forbidden_forms`:** Disgusting fat pale grubs, squishy maggots, or bloated worm-larvae
* **`coherence_rule`:** Regal ancient primordial majesty — armored, sharp, and awe-inspiring rather than gross.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Scorched obsidian-chitin segments with hairline glowing furnace-veins between joints and dry ember-tipped mandibles.
  * **`Water`:** Irridescent deep-trench crustacean-like chitin plates, hydro-streamlined jointed limbs, and pale bioluminescent thorax seams.
  * **`Nature`:** Bark-textured camouflage chitin, living thorn-spurs along leg segments, and drifting amber fungal spores.
  * **`Earth`:** Heavy mineral-calcified granite chitin armor, raw ore-veined pincers, and subterranean rock-crushing mandibles.
  * **`Ice`:** Translucent crystalline cryo-chitin exoskeleton resembling sculpted glacier glass with razor frost ridges along every joint.
  * **`Electric`:** Conductive metallic-sheen carapace crackling with static between antennae and levitating magnetized grit around its stride.
  * **`Dark`:** Matte pitch-black nocturnal exoskeleton absorbing light, crimson-or-pale compound eye-glints, and creeping shadow-mist.
  * **`Light`:** Polished pearl-ivory and antique-gold carapace refracting sharp prismatic light across geometric chitin plates.
  * **`Air`:** Feather-light fluted translucent wings, swept aerodynamic thorax plates, and razor wind-cutting aerial agility.
  * **`Sand`:** Abraded matte sandstone-and-bronze chitin adapted for dry dune-burrowing, with fused desert-glass pincer edges.

## 4. عشيرة `Undead` (`8` فصائل)

### `Undead_F1` — الأطياف والريث المقنّعون *(الأصل: Hooded Wraiths & Soul Reapers)*
* **المعالجة:** ✅ Keep & Refine (الحفاظ والتنقيح)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=10` | `AB_Stance=0` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #521, #614, #684, #846, #920, #972, #1119, #1268, #1331, #1432
  * `AB_Stance IDs`: — | `Evolving IDs`: #1490
* **`family_identity`:** Hooded Wraiths & Soul Reapers — drifting funerary harvesters draped in tattered twilight shrouds
* **`morphological_invariants`:** Tall weightless shrouded silhouette with deep hollow cowl and piercing faint spectral eyes ; Curved antique iron scythes, twin sickles, or bare skeletal hands channeling grave-mist
* **`allowed_variations`:** Scythe-reapers, sandglass-bearing harvesters, bell-tolling sepulcher specters
* **`forbidden_forms`:** Repetitive glowing lanterns/torches on every card or cartoonish white bedsheet ghosts
* **`coherence_rule`:** Silent gothic dread — drapery floats naturally with ancient gravitas.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Charred ash-bone and smoldering funeral-pyre embers glowing inside hollow armor or ribcages with dry rising cinders.
  * **`Water`:** Sunken-armada corroded sea-iron, drenched tattered burial-cloth, barnacle-crusted bone, and cold coastal ghost-fog.
  * **`Nature`:** Ancient grave-bone overgrown with creeping black briar-roots, pale crypt-lichen, and eerie bioluminescent fungi.
  * **`Earth`:** Fossilized petrified bone fused with heavy tomb-granite slabs and raw burial-vault ore.
  * **`Ice`:** Permafrost-preserved pale bone, frost-sealed burial shrouds, and brittle glacier-blue spectral mist.
  * **`Electric`:** Fulgurite-charred skeletal iron animated by cold storm-static and distant tempest sky-flashes.
  * **`Dark`:** Dense light-devouring burial smoke, blackened corroded iron, stark bone contrast, and hollow cold nocturnal eyes.
  * **`Light`:** Sun-seared ashen bone or consecrated gilded temple-relics radiating harsh, blinding pale-white spirit-light.
  * **`Air`:** Weightless wind-torn burial shrouds drifting aloft in high-altitude storm mists with ethereal hollow presence.
  * **`Sand`:** Sun-bleached dry desert-tomb bone and wind-frayed nameless burial linen shedding fine dry sand (zero Egyptian/Pharaonic motifs).

### `Undead_F2` — البانشي وملكات الأرواح البالغات *(الأصل: Banshees & Spectral Queens)*
* **المعالجة:** ✅ Keep & Refine (الحفاظ والتنقيح)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=9` | `AB_Stance=1` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #556, #628, #703, #830, #949, #998, #1085, #1329, #1431
  * `AB_Stance IDs`: #1200 | `Evolving IDs`: #1497
* **`family_identity`:** Banshees & Spectral Queens — haunting mature adult ghostly noblewomen in flowing funerary regalia
* **`morphological_invariants`:** Graceful mature adult pale spectral visage with luminous eyes, antique crown/veil, and wind-swept tattered royal gown ; Ethereal mournful sovereign presence
* **`allowed_variations`:** Crowned phantom empresses, veil-draped dirge-ladies, sea-mist spectral sirens
* **`forbidden_forms`:** Decomposed rotting zombie faces, anime ghost girls, or young/childlike looks
* **`coherence_rule`:** Tragic gothic beauty painted with classic old-master portrait grace.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Charred ash-bone and smoldering funeral-pyre embers glowing inside hollow armor or ribcages with dry rising cinders.
  * **`Water`:** Sunken-armada corroded sea-iron, drenched tattered burial-cloth, barnacle-crusted bone, and cold coastal ghost-fog.
  * **`Nature`:** Ancient grave-bone overgrown with creeping black briar-roots, pale crypt-lichen, and eerie bioluminescent fungi.
  * **`Earth`:** Fossilized petrified bone fused with heavy tomb-granite slabs and raw burial-vault ore.
  * **`Ice`:** Permafrost-preserved pale bone, frost-sealed burial shrouds, and brittle glacier-blue spectral mist.
  * **`Electric`:** Fulgurite-charred skeletal iron animated by cold storm-static and distant tempest sky-flashes.
  * **`Dark`:** Dense light-devouring burial smoke, blackened corroded iron, stark bone contrast, and hollow cold nocturnal eyes.
  * **`Light`:** Sun-seared ashen bone or consecrated gilded temple-relics radiating harsh, blinding pale-white spirit-light.
  * **`Air`:** Weightless wind-torn burial shrouds drifting aloft in high-altitude storm mists with ethereal hollow presence.
  * **`Sand`:** Sun-bleached dry desert-tomb bone and wind-frayed nameless burial linen shedding fine dry sand (zero Egyptian/Pharaonic motifs).

### `Undead_F3` — الدروع المسكونة والفرسان بلا رؤوس *(الأصل: Haunted Armor & Headless Knights)*
* **المعالجة:** ✅ Keep & Refine (الحفاظ والتنقيح)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=9` | `AB_Stance=1` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #541, #660, #737, #815, #878, #1016, #1140, #1346, #1420
  * `AB_Stance IDs`: #1234 | `Evolving IDs`: #1498
* **`family_identity`:** Haunted Armor & Headless Knights — animated hollow suits of antique battle-plate bound by restless spirits
* **`morphological_invariants`:** Empty corroded or fluted antique war-armor animated from within by faint spectral mist, or headless armored war-champion ; Smooth forged antique plates with solemn heavy stance
* **`allowed_variations`:** Headless greatsword dread-knights, floating-gauntlet hollow sentinels, sovereign empty-throne armor
* **`forbidden_forms`:** Modern rivets/bolts, hanging chains wrapped around every suit, or bright neon-green skeleton cartoon glow
* **`coherence_rule`:** Unmistakable hollow emptiness inside ancient battle-scarred armor.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Charred ash-bone and smoldering funeral-pyre embers glowing inside hollow armor or ribcages with dry rising cinders.
  * **`Water`:** Sunken-armada corroded sea-iron, drenched tattered burial-cloth, barnacle-crusted bone, and cold coastal ghost-fog.
  * **`Nature`:** Ancient grave-bone overgrown with creeping black briar-roots, pale crypt-lichen, and eerie bioluminescent fungi.
  * **`Earth`:** Fossilized petrified bone fused with heavy tomb-granite slabs and raw burial-vault ore.
  * **`Ice`:** Permafrost-preserved pale bone, frost-sealed burial shrouds, and brittle glacier-blue spectral mist.
  * **`Electric`:** Fulgurite-charred skeletal iron animated by cold storm-static and distant tempest sky-flashes.
  * **`Dark`:** Dense light-devouring burial smoke, blackened corroded iron, stark bone contrast, and hollow cold nocturnal eyes.
  * **`Light`:** Sun-seared ashen bone or consecrated gilded temple-relics radiating harsh, blinding pale-white spirit-light.
  * **`Air`:** Weightless wind-torn burial shrouds drifting aloft in high-altitude storm mists with ethereal hollow presence.
  * **`Sand`:** Sun-bleached dry desert-tomb bone and wind-frayed nameless burial linen shedding fine dry sand (zero Egyptian/Pharaonic motifs).

### `Undead_F4` — الهياكل العظمية وتنانين العظم *(الأصل: Skeletons & Bone Horrors)*
* **المعالجة:** ✅ Keep & Refine (الحفاظ والتنقيح)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=9` | `AB_Stance=1` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #537, #649, #750, #861, #940, #977, #1121, #1274, #1453
  * `AB_Stance IDs`: #1245 | `Evolving IDs`: #880
* **`family_identity`:** Skeletons & Bone Horrors — ancient ossuary champions, skeletal archers, and colossal winged bone-dragons
* **`morphological_invariants`:** Weathered antique ivory-and-ash skeletal anatomy held together by dark sinew, funerary iron, or silent necromantic will ; Crisp anatomical bone structure (ribs, vertebrae, skull-crowns, bone-wings)
* **`allowed_variations`:** Armored skeletal champions, winged bone-dragons, ossuary longbowmen, spine-serpents
* **`forbidden_forms`:** Cartoonish grinning skeletons or plastic Halloween props
* **`coherence_rule`:** Authentic aged bone texture with deep chiaroscuro shadows in eye-sockets and ribs.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Charred ash-bone and smoldering funeral-pyre embers glowing inside hollow armor or ribcages with dry rising cinders.
  * **`Water`:** Sunken-armada corroded sea-iron, drenched tattered burial-cloth, barnacle-crusted bone, and cold coastal ghost-fog.
  * **`Nature`:** Ancient grave-bone overgrown with creeping black briar-roots, pale crypt-lichen, and eerie bioluminescent fungi.
  * **`Earth`:** Fossilized petrified bone fused with heavy tomb-granite slabs and raw burial-vault ore.
  * **`Ice`:** Permafrost-preserved pale bone, frost-sealed burial shrouds, and brittle glacier-blue spectral mist.
  * **`Electric`:** Fulgurite-charred skeletal iron animated by cold storm-static and distant tempest sky-flashes.
  * **`Dark`:** Dense light-devouring burial smoke, blackened corroded iron, stark bone contrast, and hollow cold nocturnal eyes.
  * **`Light`:** Sun-seared ashen bone or consecrated gilded temple-relics radiating harsh, blinding pale-white spirit-light.
  * **`Air`:** Weightless wind-torn burial shrouds drifting aloft in high-altitude storm mists with ethereal hollow presence.
  * **`Sand`:** Sun-bleached dry desert-tomb bone and wind-frayed nameless burial linen shedding fine dry sand (zero Egyptian/Pharaonic motifs).

### `Undead_F5` — الرفات المكفّنة والموتى القدامى *(الأصل: Shrouded Revenants & Tomb-Bound Dead)*
* **المعالجة:** ⚠️ Purify & Upgrade (تنقية وتطوير)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=9` | `AB_Stance=1` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #514, #601, #675, #773, #901, #1014, #1076, #1295, #1378
  * `AB_Stance IDs`: #1177 | `Evolving IDs`: #700
* **`family_identity`:** Ancient Tomb-Lords — solemn shroud-mantled buried monarchs in archaic funerary masks and wax-sealed regalia
* **`morphological_invariants`:** Regal buried-sovereign silhouette wrapped in heavy weathered burial vestments, antique iron-or-gold funerary mask, and royal tomb-relics ; Dignified ancient sepulcher majesty
* **`allowed_variations`:** Sealed-mask buried kings, wax-sealed shroud wardens, moss-draped forgotten sepulcher lords
* **`forbidden_forms`:** Rotting gross modern zombies, Egyptian mummies, Pharaonic headdresses/hieroglyphics, or pyramids
* **`coherence_rule`:** Pure dark-fantasy European/archaic crypt royalty — ancient, dry, solemn, and utterly non-Egyptian.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Charred ash-bone and smoldering funeral-pyre embers glowing inside hollow armor or ribcages with dry rising cinders.
  * **`Water`:** Sunken-armada corroded sea-iron, drenched tattered burial-cloth, barnacle-crusted bone, and cold coastal ghost-fog.
  * **`Nature`:** Ancient grave-bone overgrown with creeping black briar-roots, pale crypt-lichen, and eerie bioluminescent fungi.
  * **`Earth`:** Fossilized petrified bone fused with heavy tomb-granite slabs and raw burial-vault ore.
  * **`Ice`:** Permafrost-preserved pale bone, frost-sealed burial shrouds, and brittle glacier-blue spectral mist.
  * **`Electric`:** Fulgurite-charred skeletal iron animated by cold storm-static and distant tempest sky-flashes.
  * **`Dark`:** Dense light-devouring burial smoke, blackened corroded iron, stark bone contrast, and hollow cold nocturnal eyes.
  * **`Light`:** Sun-seared ashen bone or consecrated gilded temple-relics radiating harsh, blinding pale-white spirit-light.
  * **`Air`:** Weightless wind-torn burial shrouds drifting aloft in high-altitude storm mists with ethereal hollow presence.
  * **`Sand`:** Sun-bleached dry desert-tomb bone and wind-frayed nameless burial linen shedding fine dry sand (zero Egyptian/Pharaonic motifs).

### `Undead_F6` — الأشباح الوحشية وخيول الكوابيس *(الأصل: Spectral Beasts & Phantom Steeds)*
* **المعالجة:** ⚠️ Purify & Upgrade (تنقية وتطوير)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=10` | `AB_Stance=0` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #535, #611, #688, #820, #890, #1035, #1114, #1175, #1316, #1390
  * `AB_Stance IDs`: — | `Evolving IDs`: #1237
* **`family_identity`:** Spectral Nightmare Beasts — ethereal nightmare war-steeds, phantom wyverns, and bone-winged grave-horrors
* **`morphological_invariants`:** Translucent mist-and-bone mythic beast silhouette with hollow luminous ribs, tattered spectral manes, or skeletal wings
* **`allowed_variations`:** Nightmare stallions, barded skeletal war-chargers, ethereal bone-winged wyverns, phantom stag-horrors
* **`forbidden_forms`:** Ordinary ghostly pet dogs, spectral pigs, or plain farm animals
* **`coherence_rule`:** Haunting mythic mount/predator grandeur dissolving seamlessly into tomb-mist.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Charred ash-bone and smoldering funeral-pyre embers glowing inside hollow armor or ribcages with dry rising cinders.
  * **`Water`:** Sunken-armada corroded sea-iron, drenched tattered burial-cloth, barnacle-crusted bone, and cold coastal ghost-fog.
  * **`Nature`:** Ancient grave-bone overgrown with creeping black briar-roots, pale crypt-lichen, and eerie bioluminescent fungi.
  * **`Earth`:** Fossilized petrified bone fused with heavy tomb-granite slabs and raw burial-vault ore.
  * **`Ice`:** Permafrost-preserved pale bone, frost-sealed burial shrouds, and brittle glacier-blue spectral mist.
  * **`Electric`:** Fulgurite-charred skeletal iron animated by cold storm-static and distant tempest sky-flashes.
  * **`Dark`:** Dense light-devouring burial smoke, blackened corroded iron, stark bone contrast, and hollow cold nocturnal eyes.
  * **`Light`:** Sun-seared ashen bone or consecrated gilded temple-relics radiating harsh, blinding pale-white spirit-light.
  * **`Air`:** Weightless wind-torn burial shrouds drifting aloft in high-altitude storm mists with ethereal hollow presence.
  * **`Sand`:** Sun-bleached dry desert-tomb bone and wind-frayed nameless burial linen shedding fine dry sand (zero Egyptian/Pharaonic motifs).

### `Undead_F7` — مصاصو الدماء وغيلان المقابر *(الأصل: Vampire Lords, Night-Stalkers & Crypt Ghouls)*
* **المعالجة:** ⚠️ Purify & Upgrade (تنقية وتطوير)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=8` | `AB_Stance=2` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #589, #743, #829, #946, #1066, #1248, #1353, #1464
  * `AB_Stance IDs`: #538, #1151 | `Evolving IDs`: #1123
* **`family_identity`:** Vampiric Blood Nobility — aristocratic pale-fanged vampire lords, countesses, and crimson-court duelists
* **`morphological_invariants`:** Refined aristocratic mature adult dark-fantasy visage (pale marble skin, luminous predatory eyes, subtle fangs) ; High-collared dark velvet coats, sculpted gothic noble plate, and graceful lethal poise
* **`allowed_variations`:** Vampire archdukes, graceful adult blood-countesses, nocturnal crimson-cloak knights, shadow-rapier duelists
* **`forbidden_forms`:** Dirty naked charnel ghouls, hideous hunched rot-eaters, demonic horns, or modern tuxedo/pop-culture vampires
* **`coherence_rule`:** Unmistakable gothic blood-court nobility — terrifying through cold refinement, never grossness.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Charred ash-bone and smoldering funeral-pyre embers glowing inside hollow armor or ribcages with dry rising cinders.
  * **`Water`:** Sunken-armada corroded sea-iron, drenched tattered burial-cloth, barnacle-crusted bone, and cold coastal ghost-fog.
  * **`Nature`:** Ancient grave-bone overgrown with creeping black briar-roots, pale crypt-lichen, and eerie bioluminescent fungi.
  * **`Earth`:** Fossilized petrified bone fused with heavy tomb-granite slabs and raw burial-vault ore.
  * **`Ice`:** Permafrost-preserved pale bone, frost-sealed burial shrouds, and brittle glacier-blue spectral mist.
  * **`Electric`:** Fulgurite-charred skeletal iron animated by cold storm-static and distant tempest sky-flashes.
  * **`Dark`:** Dense light-devouring burial smoke, blackened corroded iron, stark bone contrast, and hollow cold nocturnal eyes.
  * **`Light`:** Sun-seared ashen bone or consecrated gilded temple-relics radiating harsh, blinding pale-white spirit-light.
  * **`Air`:** Weightless wind-torn burial shrouds drifting aloft in high-altitude storm mists with ethereal hollow presence.
  * **`Sand`:** Sun-bleached dry desert-tomb bone and wind-frayed nameless burial linen shedding fine dry sand (zero Egyptian/Pharaonic motifs).

### `Undead_F8` — مفترسو الظل وأشباح الكوابيس *(الأصل: Shadowfiends & Nightmare Phantoms)*
* **المعالجة:** ✅ Keep & Refine (الحفاظ والتنقيح)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=9` | `AB_Stance=1` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #548, #583, #674, #811, #887, #1093, #1199, #1292, #1396
  * `AB_Stance IDs`: #1018 | `Evolving IDs`: #1456
* **`family_identity`:** Shadowfiends & Nightmare Phantoms — condensed living-gloom apparitions and creeping nocturnal terrors
* **`morphological_invariants`:** Fluid soot-black shadow-smoke form coalescing into elongated clawed limbs, horned-shadow crowns, and stark pale eyes
* **`allowed_variations`:** Clawed gloom-stalkers, multi-limbed nightmare shades, billowing dusk-phantoms
* **`forbidden_forms`:** Neon purple smoke, cartoonish ghost faces, or hanging chains
* **`coherence_rule`:** Masterful dark-on-dark chiaroscuro silhouette where rim-light defines a chilling shadow form.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Charred ash-bone and smoldering funeral-pyre embers glowing inside hollow armor or ribcages with dry rising cinders.
  * **`Water`:** Sunken-armada corroded sea-iron, drenched tattered burial-cloth, barnacle-crusted bone, and cold coastal ghost-fog.
  * **`Nature`:** Ancient grave-bone overgrown with creeping black briar-roots, pale crypt-lichen, and eerie bioluminescent fungi.
  * **`Earth`:** Fossilized petrified bone fused with heavy tomb-granite slabs and raw burial-vault ore.
  * **`Ice`:** Permafrost-preserved pale bone, frost-sealed burial shrouds, and brittle glacier-blue spectral mist.
  * **`Electric`:** Fulgurite-charred skeletal iron animated by cold storm-static and distant tempest sky-flashes.
  * **`Dark`:** Dense light-devouring burial smoke, blackened corroded iron, stark bone contrast, and hollow cold nocturnal eyes.
  * **`Light`:** Sun-seared ashen bone or consecrated gilded temple-relics radiating harsh, blinding pale-white spirit-light.
  * **`Air`:** Weightless wind-torn burial shrouds drifting aloft in high-altitude storm mists with ethereal hollow presence.
  * **`Sand`:** Sun-bleached dry desert-tomb bone and wind-frayed nameless burial linen shedding fine dry sand (zero Egyptian/Pharaonic motifs).

## 5. عشيرة `Mages` (`8` فصائل)

### `Mages_F1` — سحرة الأبراج والأجرام السماوية *(الأصل: Arcane & Astral Sorcerers)*
* **المعالجة:** ✅ Keep & Refine (الحفاظ والتنقيح)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=9` | `AB_Stance=1` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #515, #571, #691, #774, #1045, #1090, #1195, #1293, #1393
  * `AB_Stance IDs`: #914 | `Evolving IDs`: #1479
* **`family_identity`:** Astral & Constellation Sorcerers — celestial observatory arcanists wielding orbiting brass rings and starlight
* **`morphological_invariants`:** Varied high-collared scholar coats or draped star-stitched mantles with orbiting geometric astrolabe rings or floating prisms ; Diverse casting stances (mostly bare-hand weaving or hovering foci — NOT always holding a wooden staff)
* **`allowed_variations`:** Bare-headed prime-age adults, silver-haired elders, slender metallic brow-circlets, or low draped hoods
* **`forbidden_forms`:** Repetitive tall pointy/conical wizard hats, knight shields, battleaxes, or every mage being an old man with a long white beard
* **`coherence_rule`:** Refined archaic astronomy-meets-sorcery aesthetic with crisp geometric brass instruments.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Charred-hem high-collared scholar coat, glowing furnace-gold glyphs woven between bare palms, and dry volcanic-ash atmosphere (zero tall pointy hat).
  * **`Water`:** Drenched dark marine-silk vestments, pearl-and-shell arcane foci, and cold coastal storm-mist (zero floating water-splash next to a stick).
  * **`Nature`:** Bark-trimmed ceremonial mantle, living root-and-amber foci, and drifting luminous botanical spores.
  * **`Earth`:** Stone-tablet orbiting relics, heavy ore-embroidered bronze gorget, and seismic crystalline geometric foci.
  * **`Ice`:** Frost-edged silver-slate vestments, hovering faceted glacier-prism foci, and crisp freezing breath-vapor.
  * **`Electric`:** Static-lifted hair and cloak hems, levitating magnetized metal-and-fulgurite rings, and brooding thunderhead sky-light.
  * **`Dark`:** Velvet-black shadow-draped attire, dim hollow-eyed poise, and light-devouring ink-mist curling from bare fingertips.
  * **`Light`:** Ivory-and-tarnished-gold temple stoles, refracting geometric crystal prisms, and piercing shafts of antique dawn light.
  * **`Air`:** Windswept layered linen-and-slate travel coat, hovering silver wind-astrolabes, and high-spire cloud atmosphere.
  * **`Sand`:** Wind-weathered ochre-and-bronze desert wraps, hovering fused desert-glass dials, and dry swirling dune dust.

### `Mages_F2` — سحرة الكتب المحرّمة والمخطوطات *(الأصل: Grimoire & Rune-Scribe Mages)*
* **المعالجة:** ✅ Keep & Refine (الحفاظ والتنقيح)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=9` | `AB_Stance=1` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #509, #631, #731, #910, #1020, #1092, #1246, #1299, #1421
  * `AB_Stance IDs`: #771 | `Evolving IDs`: #1480
* **`family_identity`:** Grimoire & Rune-Scribe Mages — forbidden-codex archivists and parchment-weaving scholars
* **`morphological_invariants`:** Layered archivist coats, bronze-clasped hovering grimoires, drifting weathered parchment scrolls, or carved rune-tablets ; Non-readable ancient glyphs glowing faintly in mid-air near bare poised hands
* **`allowed_variations`:** Bare-headed scholars, veiled codex-keepers, upright archivist portraits, quill-and-tablet binders
* **`forbidden_forms`:** Readable English/Arabic text, tall pointy hats, chains wrapped around books, or repetitive glowing lanterns
* **`coherence_rule`:** Visually mirrors the antique illuminated grimoire aesthetic of the game's 300 Spells.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Charred-hem high-collared scholar coat, glowing furnace-gold glyphs woven between bare palms, and dry volcanic-ash atmosphere (zero tall pointy hat).
  * **`Water`:** Drenched dark marine-silk vestments, pearl-and-shell arcane foci, and cold coastal storm-mist (zero floating water-splash next to a stick).
  * **`Nature`:** Bark-trimmed ceremonial mantle, living root-and-amber foci, and drifting luminous botanical spores.
  * **`Earth`:** Stone-tablet orbiting relics, heavy ore-embroidered bronze gorget, and seismic crystalline geometric foci.
  * **`Ice`:** Frost-edged silver-slate vestments, hovering faceted glacier-prism foci, and crisp freezing breath-vapor.
  * **`Electric`:** Static-lifted hair and cloak hems, levitating magnetized metal-and-fulgurite rings, and brooding thunderhead sky-light.
  * **`Dark`:** Velvet-black shadow-draped attire, dim hollow-eyed poise, and light-devouring ink-mist curling from bare fingertips.
  * **`Light`:** Ivory-and-tarnished-gold temple stoles, refracting geometric crystal prisms, and piercing shafts of antique dawn light.
  * **`Air`:** Windswept layered linen-and-slate travel coat, hovering silver wind-astrolabes, and high-spire cloud atmosphere.
  * **`Sand`:** Wind-weathered ochre-and-bronze desert wraps, hovering fused desert-glass dials, and dry swirling dune dust.

### `Mages_F3` — الشامان وسحرة القبائل ودرويد الجان (Elves) *(الأصل: Tribal/Orc Shamans & Elven Moon/Nature Druids)*
* **المعالجة:** ⚠️ Purify & Upgrade (تنقية وتطوير)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=9` | `AB_Stance=1` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #510, #603, #794, #930, #1015, #1083, #1208, #1291, #1429
  * `AB_Stance IDs`: #683 | `Evolving IDs`: #1487
* **`family_identity`:** Elder Shamans & Elven Moon-Druids — solemn primeval spirit-callers and ancient woodland druids
* **`morphological_invariants`:** Dignified heavy layered hide, woven wool, or bark-trimmed ceremonial vestments with carved antler/totem collars ; Deep primal spiritual authority rooted in ancient forests and mountains
* **`allowed_variations`:** Elven moon-druids, solemn orc spirit-callers, antler-crowned grove-mystics
* **`forbidden_forms`:** Half-naked messy tribal stereotypes, real-world Native/African/Viking cultural costumes, or comedic shamans
* **`coherence_rule`:** Ancient, fully clothed, solemn primal mysticism with authentic organic textures.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Charred-hem high-collared scholar coat, glowing furnace-gold glyphs woven between bare palms, and dry volcanic-ash atmosphere (zero tall pointy hat).
  * **`Water`:** Drenched dark marine-silk vestments, pearl-and-shell arcane foci, and cold coastal storm-mist (zero floating water-splash next to a stick).
  * **`Nature`:** Bark-trimmed ceremonial mantle, living root-and-amber foci, and drifting luminous botanical spores.
  * **`Earth`:** Stone-tablet orbiting relics, heavy ore-embroidered bronze gorget, and seismic crystalline geometric foci.
  * **`Ice`:** Frost-edged silver-slate vestments, hovering faceted glacier-prism foci, and crisp freezing breath-vapor.
  * **`Electric`:** Static-lifted hair and cloak hems, levitating magnetized metal-and-fulgurite rings, and brooding thunderhead sky-light.
  * **`Dark`:** Velvet-black shadow-draped attire, dim hollow-eyed poise, and light-devouring ink-mist curling from bare fingertips.
  * **`Light`:** Ivory-and-tarnished-gold temple stoles, refracting geometric crystal prisms, and piercing shafts of antique dawn light.
  * **`Air`:** Windswept layered linen-and-slate travel coat, hovering silver wind-astrolabes, and high-spire cloud atmosphere.
  * **`Sand`:** Wind-weathered ochre-and-bronze desert wraps, hovering fused desert-glass dials, and dry swirling dune dust.

### `Mages_F4` — النيكرومانسر وسحرة الموت والليتش *(الأصل: Necromancers, Death-Callers & Liches)*
* **المعالجة:** ✅ Keep & Refine (الحفاظ والتنقيح)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=9` | `AB_Stance=1` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #630, #759, #772, #951, #1063, #1116, #1223, #1308, #1435
  * `AB_Stance IDs`: #536 | `Evolving IDs`: #555
* **`family_identity`:** Necromancers & Arch-Liches — skull-crowned skeletal liches and grim grave-bell death-callers
* **`morphological_invariants`:** Tattered royal funerary vestments, antique bone-crowns or phylactery relics, and cold spectral mastery over death
* **`allowed_variations`:** Skeletal arch-liches, masked soul-binders, phylactery-bearing necromancers
* **`forbidden_forms`:** Cartoonish neon-green skulls, repetitive flaming torches, or bulky knight armor
* **`coherence_rule`:** Aristocratic dread and ancient forbidden mastery.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Charred-hem high-collared scholar coat, glowing furnace-gold glyphs woven between bare palms, and dry volcanic-ash atmosphere (zero tall pointy hat).
  * **`Water`:** Drenched dark marine-silk vestments, pearl-and-shell arcane foci, and cold coastal storm-mist (zero floating water-splash next to a stick).
  * **`Nature`:** Bark-trimmed ceremonial mantle, living root-and-amber foci, and drifting luminous botanical spores.
  * **`Earth`:** Stone-tablet orbiting relics, heavy ore-embroidered bronze gorget, and seismic crystalline geometric foci.
  * **`Ice`:** Frost-edged silver-slate vestments, hovering faceted glacier-prism foci, and crisp freezing breath-vapor.
  * **`Electric`:** Static-lifted hair and cloak hems, levitating magnetized metal-and-fulgurite rings, and brooding thunderhead sky-light.
  * **`Dark`:** Velvet-black shadow-draped attire, dim hollow-eyed poise, and light-devouring ink-mist curling from bare fingertips.
  * **`Light`:** Ivory-and-tarnished-gold temple stoles, refracting geometric crystal prisms, and piercing shafts of antique dawn light.
  * **`Air`:** Windswept layered linen-and-slate travel coat, hovering silver wind-astrolabes, and high-spire cloud atmosphere.
  * **`Sand`:** Wind-weathered ochre-and-bronze desert wraps, hovering fused desert-glass dials, and dry swirling dune dust.

### `Mages_F5` — الخيميائيون وصاغة الرونز (أقزام وغنوم سحرة) *(الأصل: Alchemists, Dwarven Runesmiths & Gnome Gem-Mages)*
* **المعالجة:** ⚠️ Purify & Upgrade (تنقية وتطوير)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=10` | `AB_Stance=0` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #531, #616, #708, #808, #897, #1019, #1139, #1211, #1302, #1419
  * `AB_Stance IDs`: — | `Evolving IDs`: #641
* **`family_identity`:** Alchemists & Dwarven Runesmiths — solemn adult master alchemists and arcane dwarven glyph-smiths
* **`morphological_invariants`:** Heavy leather-and-cloth alchemist coats or dwarven runic smith-vestments with glowing crystal crucibles, carved rune-slates, or sealed glass phials ; Serious mature adult craft-mage gravitas
* **`allowed_variations`:** Adult dwarven rune-arcanists, masked elixir-alchemists, crystal-prism transmuters
* **`forbidden_forms`:** Comedic tiny garden gnomes, steampunk goggles/gears/pipes, or modern lab coats
* **`coherence_rule`:** Ancient medieval-fantasy alchemy and rune-carving — zero steampunk, zero comical gnomes.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Charred-hem high-collared scholar coat, glowing furnace-gold glyphs woven between bare palms, and dry volcanic-ash atmosphere (zero tall pointy hat).
  * **`Water`:** Drenched dark marine-silk vestments, pearl-and-shell arcane foci, and cold coastal storm-mist (zero floating water-splash next to a stick).
  * **`Nature`:** Bark-trimmed ceremonial mantle, living root-and-amber foci, and drifting luminous botanical spores.
  * **`Earth`:** Stone-tablet orbiting relics, heavy ore-embroidered bronze gorget, and seismic crystalline geometric foci.
  * **`Ice`:** Frost-edged silver-slate vestments, hovering faceted glacier-prism foci, and crisp freezing breath-vapor.
  * **`Electric`:** Static-lifted hair and cloak hems, levitating magnetized metal-and-fulgurite rings, and brooding thunderhead sky-light.
  * **`Dark`:** Velvet-black shadow-draped attire, dim hollow-eyed poise, and light-devouring ink-mist curling from bare fingertips.
  * **`Light`:** Ivory-and-tarnished-gold temple stoles, refracting geometric crystal prisms, and piercing shafts of antique dawn light.
  * **`Air`:** Windswept layered linen-and-slate travel coat, hovering silver wind-astrolabes, and high-spire cloud atmosphere.
  * **`Sand`:** Wind-weathered ochre-and-bronze desert wraps, hovering fused desert-glass dials, and dry swirling dune dust.

### `Mages_F6` — كهنة المعابد والعرّافون المقنّعون *(الأصل: Masked Oracles & Element Priests)*
* **المعالجة:** ✅ Keep & Refine (الحفاظ والتنقيح)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=10` | `AB_Stance=0` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #484, #591, #744, #800, #938, #1039, #1094, #1235, #1303, #1375
  * `AB_Stance IDs`: — | `Evolving IDs`: #1025
* **`family_identity`:** Temple Oracles & Element Priests — solemn sanctum seers, prophecy-mirror diviners, and element hierophants
* **`morphological_invariants`:** Draped ceremonial stoles, sculpted bronze collar-gorgets, slender brow-circlets or porcelain seer-masks, and sacred chalices/mirrors/prisms
* **`allowed_variations`:** Bare-headed oracles, veiled mirror-seers, upright chalice-bearing hierophants
* **`forbidden_forms`:** Tall conical/miter priest hats, real-world religious symbols/crosses/crescents, or repetitive smoking censers
* **`coherence_rule`:** Timeless original temple mysticism completely free of real-world religious iconography.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Charred-hem high-collared scholar coat, glowing furnace-gold glyphs woven between bare palms, and dry volcanic-ash atmosphere (zero tall pointy hat).
  * **`Water`:** Drenched dark marine-silk vestments, pearl-and-shell arcane foci, and cold coastal storm-mist (zero floating water-splash next to a stick).
  * **`Nature`:** Bark-trimmed ceremonial mantle, living root-and-amber foci, and drifting luminous botanical spores.
  * **`Earth`:** Stone-tablet orbiting relics, heavy ore-embroidered bronze gorget, and seismic crystalline geometric foci.
  * **`Ice`:** Frost-edged silver-slate vestments, hovering faceted glacier-prism foci, and crisp freezing breath-vapor.
  * **`Electric`:** Static-lifted hair and cloak hems, levitating magnetized metal-and-fulgurite rings, and brooding thunderhead sky-light.
  * **`Dark`:** Velvet-black shadow-draped attire, dim hollow-eyed poise, and light-devouring ink-mist curling from bare fingertips.
  * **`Light`:** Ivory-and-tarnished-gold temple stoles, refracting geometric crystal prisms, and piercing shafts of antique dawn light.
  * **`Air`:** Windswept layered linen-and-slate travel coat, hovering silver wind-astrolabes, and high-spire cloud atmosphere.
  * **`Sand`:** Wind-weathered ochre-and-bronze desert wraps, hovering fused desert-glass dials, and dry swirling dune dust.

### `Mages_F7` — سحرة البوابات والزمن والأوهام *(الأصل: Chronomancers & Portal Weavers)*
* **المعالجة:** ✅ Keep & Refine (الحفاظ والتنقيح)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=9` | `AB_Stance=1` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #664, #706, #818, #953, #1051, #1153, #1247, #1365, #1394
  * `AB_Stance IDs`: #517 | `Evolving IDs`: #1305
* **`family_identity`:** Chronomancers & Portal Weavers — time-bending arcanists manipulating sandglasses, mirror-rifts, and spatial pendulums
* **`morphological_invariants`:** Sleek asymmetrical dark coats paired with hovering antique brass sandglasses, floating pendulums, or fractured spatial mirror-planes
* **`allowed_variations`:** Temporal-echo sorcerers, twin-rift conjurers, sundial-disc mystics
* **`forbidden_forms`:** Steampunk clockwork gears, pocket-watches, neon sci-fi portals, or tall pointy hats
* **`coherence_rule`:** Archaic astronomical timekeeping (sand, brass, light refraction) — never modern mechanical gears.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Charred-hem high-collared scholar coat, glowing furnace-gold glyphs woven between bare palms, and dry volcanic-ash atmosphere (zero tall pointy hat).
  * **`Water`:** Drenched dark marine-silk vestments, pearl-and-shell arcane foci, and cold coastal storm-mist (zero floating water-splash next to a stick).
  * **`Nature`:** Bark-trimmed ceremonial mantle, living root-and-amber foci, and drifting luminous botanical spores.
  * **`Earth`:** Stone-tablet orbiting relics, heavy ore-embroidered bronze gorget, and seismic crystalline geometric foci.
  * **`Ice`:** Frost-edged silver-slate vestments, hovering faceted glacier-prism foci, and crisp freezing breath-vapor.
  * **`Electric`:** Static-lifted hair and cloak hems, levitating magnetized metal-and-fulgurite rings, and brooding thunderhead sky-light.
  * **`Dark`:** Velvet-black shadow-draped attire, dim hollow-eyed poise, and light-devouring ink-mist curling from bare fingertips.
  * **`Light`:** Ivory-and-tarnished-gold temple stoles, refracting geometric crystal prisms, and piercing shafts of antique dawn light.
  * **`Air`:** Windswept layered linen-and-slate travel coat, hovering silver wind-astrolabes, and high-spire cloud atmosphere.
  * **`Sand`:** Wind-weathered ochre-and-bronze desert wraps, hovering fused desert-glass dials, and dry swirling dune dust.

### `Mages_F8` — ملكات السحر وأسياد المحفل الأعظم *(الأصل: Archmages & Adult Sorceress Queens)*
* **المعالجة:** ✅ Keep & Refine (الحفاظ والتنقيح)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=8` | `AB_Stance=2` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #661, #767, #863, #1048, #1148, #1194, #1330, #1387
  * `AB_Stance IDs`: #558, #969 | `Evolving IDs`: #784
* **`family_identity`:** Archmages & Adult Sorceress Queens — sovereign rulers of the high arcane conclave
* **`morphological_invariants`:** Masterwork layered sovereign arcane vestments, floating orbital foci or ancient crowns, and effortless commanding presence ; Graceful mature adult Sorceress Queens and stern sovereign Archmages (both bare-headed and masked variety)
* **`allowed_variations`:** Crowned adult high-enchantresses, bare-headed grand-magi, floating-ring sovereigns
* **`forbidden_forms`:** Anime princess looks, young/teenage faces, repetitive tall wizard hats, or always old bearded men
* **`coherence_rule`:** Peak arcane nobility — calm, commanding, and timeless.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Charred-hem high-collared scholar coat, glowing furnace-gold glyphs woven between bare palms, and dry volcanic-ash atmosphere (zero tall pointy hat).
  * **`Water`:** Drenched dark marine-silk vestments, pearl-and-shell arcane foci, and cold coastal storm-mist (zero floating water-splash next to a stick).
  * **`Nature`:** Bark-trimmed ceremonial mantle, living root-and-amber foci, and drifting luminous botanical spores.
  * **`Earth`:** Stone-tablet orbiting relics, heavy ore-embroidered bronze gorget, and seismic crystalline geometric foci.
  * **`Ice`:** Frost-edged silver-slate vestments, hovering faceted glacier-prism foci, and crisp freezing breath-vapor.
  * **`Electric`:** Static-lifted hair and cloak hems, levitating magnetized metal-and-fulgurite rings, and brooding thunderhead sky-light.
  * **`Dark`:** Velvet-black shadow-draped attire, dim hollow-eyed poise, and light-devouring ink-mist curling from bare fingertips.
  * **`Light`:** Ivory-and-tarnished-gold temple stoles, refracting geometric crystal prisms, and piercing shafts of antique dawn light.
  * **`Air`:** Windswept layered linen-and-slate travel coat, hovering silver wind-astrolabes, and high-spire cloud atmosphere.
  * **`Sand`:** Wind-weathered ochre-and-bronze desert wraps, hovering fused desert-glass dials, and dry swirling dune dust.

## 6. عشيرة `Demons` (`8` فصائل)

### `Demons_F1` — العفاريت الصغار ومخلوقات الفوضى *(الأصل: Imps, Gremlins & Fiendish Tricksters)*
* **المعالجة:** 🔄 Rebuild from Scratch (إعادة بناء تشريحي)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=9` | `AB_Stance=1` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #523, #635, #693, #895, #1017, #1084, #1210, #1338, #1433
  * `AB_Stance IDs`: #806 | `Evolving IDs`: #1484
* **`family_identity`:** Lesser Hell-Stalkers — lean, razor-clawed, genuinely terrifying nocturnal skirmisher fiends
* **`morphological_invariants`:** Gaunt, sinewy, sharp-horned demonic predator silhouette with elongated tearing claws and hunched lethal agility ; Serious grimdark infernal menace (UNARMED claw-hunters or sleek obsidian-talon ambushers)
* **`allowed_variations`:** Shadow-crouched horned stalkers, skeletal-winged night-skirmishers, multi-horned ash-fiends
* **`forbidden_forms`:** Goofy cartoon imps, comical gremlins, mischievous grinning goblins, or hanging chains
* **`coherence_rule`:** Even at Tier 1, a Demon must feel chilling, sinister, and lethal — never a funny mascot.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Fissured volcanic-black hide venting dry internal magma-glow, charred twisted horns, and ash-storm dread (zero hanging chains).
  * **`Water`:** Scalding sulfurous abyssal steam, corroded deep-trench iron plates, and heat-cracked horned hide amid boiling dark surf (zero tentacles, zero flames).
  * **`Nature`:** Blackened infernal horns and dark hide pierced by carnivorous crimson-black thorns and twisted briar-vines (never wooden Treants).
  * **`Earth`:** Craggy obsidian-and-ironstone horned physique with jagged seismic magma-free rock ridges and crushing mass.
  * **`Ice`:** Frozen-abyss fiend with mirror-black ice horns, frostbitten slate-blue cracked hide, and jagged rime-encrusted claws.
  * **`Electric`:** Scorched fulgurite-veined horns drawing storm-bolts from a tempest sky, with static-charged obsidian musculature.
  * **`Dark`:** Pitch-black nocturnal fiend silhouette swallowing light, stark pale or crimson slit-eyes, and creeping soot-shadow.
  * **`Light`:** False-radiance charred-black demon splitting with blinding harsh white solar cracks and burnt obsidian horns (strictly infernal, NOT angelic).
  * **`Air`:** Tattered razor-edged storm-wings, windswept dark horns, and violent cyclone-peak predatory agility.
  * **`Sand`:** Dry ash-and-sandstone eroded infernal hide, fused black-glass horns, and choking desert dust-storm dread.

### `Demons_F2` — الغارغويل الشيطانية المجنّحة *(الأصل: Demonic Gargoyles & Winged Fiends)*
* **المعالجة:** ✅ Keep & Refine (الحفاظ والتنقيح)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=10` | `AB_Stance=0` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #519, #618, #720, #813, #879, #997, #1104, #1189, #1320, #1450
  * `AB_Stance IDs`: — | `Evolving IDs`: #1489
* **`family_identity`:** Demonic Gargoyles & Winged Fiends — horned stone-flesh gargoyles and tattered-wing aerial demons
* **`morphological_invariants`:** Broad ribbed leathery wings, curved blackened horns, clawed hands/feet, and weathered dark stone-or-obsidian hide
* **`allowed_variations`:** Parapet-perched dread-gargoyles, diving winged fiends, four-winged infernal harriers
* **`forbidden_forms`:** Cute cartoon gargoyles, hanging chains, or feathered angelic wings
* **`coherence_rule`:** Gothic architectural menace fused with predatory winged fiend musculature.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Fissured volcanic-black hide venting dry internal magma-glow, charred twisted horns, and ash-storm dread (zero hanging chains).
  * **`Water`:** Scalding sulfurous abyssal steam, corroded deep-trench iron plates, and heat-cracked horned hide amid boiling dark surf (zero tentacles, zero flames).
  * **`Nature`:** Blackened infernal horns and dark hide pierced by carnivorous crimson-black thorns and twisted briar-vines (never wooden Treants).
  * **`Earth`:** Craggy obsidian-and-ironstone horned physique with jagged seismic magma-free rock ridges and crushing mass.
  * **`Ice`:** Frozen-abyss fiend with mirror-black ice horns, frostbitten slate-blue cracked hide, and jagged rime-encrusted claws.
  * **`Electric`:** Scorched fulgurite-veined horns drawing storm-bolts from a tempest sky, with static-charged obsidian musculature.
  * **`Dark`:** Pitch-black nocturnal fiend silhouette swallowing light, stark pale or crimson slit-eyes, and creeping soot-shadow.
  * **`Light`:** False-radiance charred-black demon splitting with blinding harsh white solar cracks and burnt obsidian horns (strictly infernal, NOT angelic).
  * **`Air`:** Tattered razor-edged storm-wings, windswept dark horns, and violent cyclone-peak predatory agility.
  * **`Sand`:** Dry ash-and-sandstone eroded infernal hide, fused black-glass horns, and choking desert dust-storm dread.

### `Demons_F3` — فرسان الجحيم وجلّادو السلاسل *(الأصل: Hellknights & Chain-Bound Executioners)*
* **المعالجة:** ✅ Keep & Refine (الحفاظ والتنقيح)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=9` | `AB_Stance=1` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #534, #587, #715, #849, #889, #1087, #1267, #1364, #1397
  * `AB_Stance IDs`: #978 | `Evolving IDs`: #1494
* **`family_identity`:** Hellknights & Dread Executioners — horned infernal war-champions in blackened forged plate
* **`morphological_invariants`:** Towering horned infernal warrior build in smooth blackened battle-plate (mix of armed executioners and bare-clawed dread-knights)
* **`allowed_variations`:** Great-cleaver hellknights, clawed obsidian dread-wardens, horned inquisitors
* **`forbidden_forms`:** Repetitive hanging chains wrapped around every body, chest-bolts/studs, or Balrog lookalikes
* **`coherence_rule`:** Disciplined infernal war-aristocracy — heavy, dark, and merciless.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Fissured volcanic-black hide venting dry internal magma-glow, charred twisted horns, and ash-storm dread (zero hanging chains).
  * **`Water`:** Scalding sulfurous abyssal steam, corroded deep-trench iron plates, and heat-cracked horned hide amid boiling dark surf (zero tentacles, zero flames).
  * **`Nature`:** Blackened infernal horns and dark hide pierced by carnivorous crimson-black thorns and twisted briar-vines (never wooden Treants).
  * **`Earth`:** Craggy obsidian-and-ironstone horned physique with jagged seismic magma-free rock ridges and crushing mass.
  * **`Ice`:** Frozen-abyss fiend with mirror-black ice horns, frostbitten slate-blue cracked hide, and jagged rime-encrusted claws.
  * **`Electric`:** Scorched fulgurite-veined horns drawing storm-bolts from a tempest sky, with static-charged obsidian musculature.
  * **`Dark`:** Pitch-black nocturnal fiend silhouette swallowing light, stark pale or crimson slit-eyes, and creeping soot-shadow.
  * **`Light`:** False-radiance charred-black demon splitting with blinding harsh white solar cracks and burnt obsidian horns (strictly infernal, NOT angelic).
  * **`Air`:** Tattered razor-edged storm-wings, windswept dark horns, and violent cyclone-peak predatory agility.
  * **`Sand`:** Dry ash-and-sandstone eroded infernal hide, fused black-glass horns, and choking desert dust-storm dread.

### `Demons_F4` — شياطين الكوابيس والظلال المشوّهة *(الأصل: Nightmare Fiends & Shadow Stalkers)*
* **المعالجة:** ✅ Keep & Refine (الحفاظ والتنقيح)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=10` | `AB_Stance=0` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #508, #624, #673, #814, #962, #1033, #1149, #1196, #1335, #1447
  * `AB_Stance IDs`: — | `Evolving IDs`: #501
* **`family_identity`:** Nightmare Fiends & Shadow Stalkers — elongated, unsettling horned demons of terror and darkness
* **`morphological_invariants`:** Unsettling gaunt elongated proportions, asymmetric twisted horns, razor-long fingers, and deep shadow-draped presence (primarily UNARMED)
* **`allowed_variations`:** Shadow-veiled terror-fiends, split-mask fear-weavers, multi-horned crawling ambushers
* **`forbidden_forms`:** Generic buff red devil clichés or sword-holding knights
* **`coherence_rule`:** Psychological horror through eerie proportions, darkness, and silent poise.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Fissured volcanic-black hide venting dry internal magma-glow, charred twisted horns, and ash-storm dread (zero hanging chains).
  * **`Water`:** Scalding sulfurous abyssal steam, corroded deep-trench iron plates, and heat-cracked horned hide amid boiling dark surf (zero tentacles, zero flames).
  * **`Nature`:** Blackened infernal horns and dark hide pierced by carnivorous crimson-black thorns and twisted briar-vines (never wooden Treants).
  * **`Earth`:** Craggy obsidian-and-ironstone horned physique with jagged seismic magma-free rock ridges and crushing mass.
  * **`Ice`:** Frozen-abyss fiend with mirror-black ice horns, frostbitten slate-blue cracked hide, and jagged rime-encrusted claws.
  * **`Electric`:** Scorched fulgurite-veined horns drawing storm-bolts from a tempest sky, with static-charged obsidian musculature.
  * **`Dark`:** Pitch-black nocturnal fiend silhouette swallowing light, stark pale or crimson slit-eyes, and creeping soot-shadow.
  * **`Light`:** False-radiance charred-black demon splitting with blinding harsh white solar cracks and burnt obsidian horns (strictly infernal, NOT angelic).
  * **`Air`:** Tattered razor-edged storm-wings, windswept dark horns, and violent cyclone-peak predatory agility.
  * **`Sand`:** Dry ash-and-sandstone eroded infernal hide, fused black-glass horns, and choking desert dust-storm dread.

### `Demons_F5` — جبابرة الجحيم وأسياد الحمم *(الأصل: Pit Fiends & Infernal Colossi)*
* **المعالجة:** ✅ Keep & Refine (الحفاظ والتنقيح)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=9` | `AB_Stance=1` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #568, #643, #851, #913, #1053, #1165, #1249, #1366, #1452
  * `AB_Stance IDs`: #692 | `Evolving IDs`: #1043
* **`family_identity`:** Pit Fiends & Infernal Colossi — towering broad-shouldered horned juggernauts of the deep pit
* **`morphological_invariants`:** Massive infernal muscular bulk, towering curved horns, fissured dark hide, and crushing unarmed fists or titanic infernal weapons ; Clearly demonic horn-and-hide anatomy (distinct from stone/tree Giants)
* **`allowed_variations`:** Four-horned pit-lords, unarmed obsidian-fisted juggernauts, ram-horned infernal behemoths
* **`forbidden_forms`:** Tolkien Balrog copies, hanging chains, or stone golem bodies
* **`coherence_rule`:** Raw infernal physical supremacy grounded in terrifying demonic anatomy.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Fissured volcanic-black hide venting dry internal magma-glow, charred twisted horns, and ash-storm dread (zero hanging chains).
  * **`Water`:** Scalding sulfurous abyssal steam, corroded deep-trench iron plates, and heat-cracked horned hide amid boiling dark surf (zero tentacles, zero flames).
  * **`Nature`:** Blackened infernal horns and dark hide pierced by carnivorous crimson-black thorns and twisted briar-vines (never wooden Treants).
  * **`Earth`:** Craggy obsidian-and-ironstone horned physique with jagged seismic magma-free rock ridges and crushing mass.
  * **`Ice`:** Frozen-abyss fiend with mirror-black ice horns, frostbitten slate-blue cracked hide, and jagged rime-encrusted claws.
  * **`Electric`:** Scorched fulgurite-veined horns drawing storm-bolts from a tempest sky, with static-charged obsidian musculature.
  * **`Dark`:** Pitch-black nocturnal fiend silhouette swallowing light, stark pale or crimson slit-eyes, and creeping soot-shadow.
  * **`Light`:** False-radiance charred-black demon splitting with blinding harsh white solar cracks and burnt obsidian horns (strictly infernal, NOT angelic).
  * **`Air`:** Tattered razor-edged storm-wings, windswept dark horns, and violent cyclone-peak predatory agility.
  * **`Sand`:** Dry ash-and-sandstone eroded infernal hide, fused black-glass horns, and choking desert dust-storm dread.

### `Demons_F6` — سحرة الجحيم وملكات اللعنات *(الأصل: Infernal Warlocks & Adult Demon-Queens)*
* **المعالجة:** ✅ Keep & Refine (الحفاظ والتنقيح)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=9` | `AB_Stance=1` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #570, #665, #707, #843, #911, #1008, #1265, #1298, #1428
  * `AB_Stance IDs`: #1157 | `Evolving IDs`: #1359
* **`family_identity`:** Infernal Warlocks & Adult Demon-Queens — regal horned demon-empresses and dark-pact hell-sorcerers
* **`morphological_invariants`:** Aristocratic horned silhouette draped in dark silk and forged obsidian filigree, casting curses with bare hands or dark relics ; Graceful mature adult Demon-Queen features or stern horned warlock visages
* **`allowed_variations`:** Crowned adult curse-empresses, veiled dark-pact matriarchs, horned obsidian-orb warlocks
* **`forbidden_forms`:** Anime succubus tropes, young looks, chains, or repetitive flaming braziers
* **`coherence_rule`:** Dark regal seduction of power — solemn, dangerous, and aristocratically painted.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Fissured volcanic-black hide venting dry internal magma-glow, charred twisted horns, and ash-storm dread (zero hanging chains).
  * **`Water`:** Scalding sulfurous abyssal steam, corroded deep-trench iron plates, and heat-cracked horned hide amid boiling dark surf (zero tentacles, zero flames).
  * **`Nature`:** Blackened infernal horns and dark hide pierced by carnivorous crimson-black thorns and twisted briar-vines (never wooden Treants).
  * **`Earth`:** Craggy obsidian-and-ironstone horned physique with jagged seismic magma-free rock ridges and crushing mass.
  * **`Ice`:** Frozen-abyss fiend with mirror-black ice horns, frostbitten slate-blue cracked hide, and jagged rime-encrusted claws.
  * **`Electric`:** Scorched fulgurite-veined horns drawing storm-bolts from a tempest sky, with static-charged obsidian musculature.
  * **`Dark`:** Pitch-black nocturnal fiend silhouette swallowing light, stark pale or crimson slit-eyes, and creeping soot-shadow.
  * **`Light`:** False-radiance charred-black demon splitting with blinding harsh white solar cracks and burnt obsidian horns (strictly infernal, NOT angelic).
  * **`Air`:** Tattered razor-edged storm-wings, windswept dark horns, and violent cyclone-peak predatory agility.
  * **`Sand`:** Dry ash-and-sandstone eroded infernal hide, fused black-glass horns, and choking desert dust-storm dread.

### `Demons_F7` — الكلاب الشيطانية ومطايا الجحيم الممسوخة *(الأصل: Hellhounds, Cerberus-Kin & Demonic Steeds)*
* **المعالجة:** ⚠️ Purify & Upgrade (تنقية وتطوير)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=10` | `AB_Stance=0` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #506, #632, #712, #793, #917, #973, #1086, #1173, #1271, #1372
  * `AB_Stance IDs`: — | `Evolving IDs`: #927
* **`family_identity`:** Infernal War Steeds & Cerberus-Kin — armored demonic destriers and multi-headed abyssal hell-beasts
* **`morphological_invariants`:** Unmistakably demonic quadruped anatomy: curved infernal horns, cloven obsidian hooves or tearing claws, fissured dark hide, and burning eyes
* **`allowed_variations`:** Three-headed cerberus-kin behemoths, armored cloven-hooved hell-chargers, razor-spined infernal mounts
* **`forbidden_forms`:** Ordinary modern dogs/wolves with tiny glued-on devil horns, pet collars, or hanging leashes/chains
* **`coherence_rule`:** Born of the infernal abyss — unmistakable demonic skull, hide, and horn physiology.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Fissured volcanic-black hide venting dry internal magma-glow, charred twisted horns, and ash-storm dread (zero hanging chains).
  * **`Water`:** Scalding sulfurous abyssal steam, corroded deep-trench iron plates, and heat-cracked horned hide amid boiling dark surf (zero tentacles, zero flames).
  * **`Nature`:** Blackened infernal horns and dark hide pierced by carnivorous crimson-black thorns and twisted briar-vines (never wooden Treants).
  * **`Earth`:** Craggy obsidian-and-ironstone horned physique with jagged seismic magma-free rock ridges and crushing mass.
  * **`Ice`:** Frozen-abyss fiend with mirror-black ice horns, frostbitten slate-blue cracked hide, and jagged rime-encrusted claws.
  * **`Electric`:** Scorched fulgurite-veined horns drawing storm-bolts from a tempest sky, with static-charged obsidian musculature.
  * **`Dark`:** Pitch-black nocturnal fiend silhouette swallowing light, stark pale or crimson slit-eyes, and creeping soot-shadow.
  * **`Light`:** False-radiance charred-black demon splitting with blinding harsh white solar cracks and burnt obsidian horns (strictly infernal, NOT angelic).
  * **`Air`:** Tattered razor-edged storm-wings, windswept dark horns, and violent cyclone-peak predatory agility.
  * **`Sand`:** Dry ash-and-sandstone eroded infernal hide, fused black-glass horns, and choking desert dust-storm dread.

### `Demons_F8` — أسياد وأباطرة الجحيم *(الأصل: Archdemons & Infernal Overlords)*
* **المعالجة:** ✅ Keep & Refine (الحفاظ والتنقيح)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=7` | `AB_Stance=3` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #505, #739, #855, #1060, #1269, #1361, #1417
  * `AB_Stance IDs`: #667, #925, #1097 | `Evolving IDs`: #1180
* **`family_identity`:** Archdemons & Infernal Overlords — supreme crowned winged monarchs of the abyssal realms
* **`morphological_invariants`:** Monumental crowned multi-horned sovereign silhouette, sweeping great dark wings, and awe-inspiring final-boss majesty
* **`allowed_variations`:** Six-horned pit-emperors, four-winged throne-breakers, bare-clawed cataclysmic overlords
* **`forbidden_forms`:** Balrog lookalikes, hanging chains, or generic comic-book red devils
* **`coherence_rule`:** Mythic apocalyptic sovereignty painted with grand old-master chiaroscuro.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Fissured volcanic-black hide venting dry internal magma-glow, charred twisted horns, and ash-storm dread (zero hanging chains).
  * **`Water`:** Scalding sulfurous abyssal steam, corroded deep-trench iron plates, and heat-cracked horned hide amid boiling dark surf (zero tentacles, zero flames).
  * **`Nature`:** Blackened infernal horns and dark hide pierced by carnivorous crimson-black thorns and twisted briar-vines (never wooden Treants).
  * **`Earth`:** Craggy obsidian-and-ironstone horned physique with jagged seismic magma-free rock ridges and crushing mass.
  * **`Ice`:** Frozen-abyss fiend with mirror-black ice horns, frostbitten slate-blue cracked hide, and jagged rime-encrusted claws.
  * **`Electric`:** Scorched fulgurite-veined horns drawing storm-bolts from a tempest sky, with static-charged obsidian musculature.
  * **`Dark`:** Pitch-black nocturnal fiend silhouette swallowing light, stark pale or crimson slit-eyes, and creeping soot-shadow.
  * **`Light`:** False-radiance charred-black demon splitting with blinding harsh white solar cracks and burnt obsidian horns (strictly infernal, NOT angelic).
  * **`Air`:** Tattered razor-edged storm-wings, windswept dark horns, and violent cyclone-peak predatory agility.
  * **`Sand`:** Dry ash-and-sandstone eroded infernal hide, fused black-glass horns, and choking desert dust-storm dread.

## 7. عشيرة `Celestials` (`8` فصائل)

### `Celestials_F1` — الملائكة المحاربون وحملة الرماح *(الأصل: Seraphim & Astral Vanguard)*
* **المعالجة:** ✅ Keep & Refine (الحفاظ والتنقيح)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=10` | `AB_Stance=0` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #552, #638, #745, #775, #872, #1013, #1074, #1230, #1345, #1388
  * `AB_Stance IDs`: — | `Evolving IDs`: #1473
* **`family_identity`:** Seraphim & Astral Vanguard — radiant winged celestial champions and star-forged lancers
* **`morphological_invariants`:** Symmetrical feathered or radiant metallic wings, smooth sculpted ivory-and-gold plate, and solemn luminous presence ; Balanced ~50% uncovered luminous mature adult faces (male & female, ZERO beard clichés) and ~50% serene astral masks
* **`allowed_variations`:** Two/four/six-winged lancers, upright radiant guardians, diving astral vanguards
* **`forbidden_forms`:** 100% masked clones, bright cartoon golden glow washing out textures, or modern faces
* **`coherence_rule`:** Ancient stern angelic majesty — awe-inspiring rather than soft or cute.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Sun-forged antique gold-and-ivory plates, dry solar-corona ember tips on wings, and intense radiant heat-shimmer.
  * **`Water`:** Pearlescent sea-ivory regalia, iridescent fin-feathered wings, and serene moonlit ocean-sanctum mist.
  * **`Nature`:** Living gilded-branch halos, emerald-and-ivory sanctuary vestments, and ancient moss-draped marble serenity.
  * **`Earth`:** Sculpted white-granite and burnished-bronze celestial plates with geometric mineral inlays and monumental stillness.
  * **`Ice`:** Translucent crystalline frost-feathered wings, silver-alabaster plates, and cold polar-aurora radiance.
  * **`Electric`:** Storm-white ionized halos, levitating metallic astrolabe rings, and dramatic tempest-sky rim-lighting.
  * **`Dark`:** Eclipse and dead-star celestial with ash-grey feathered wings, pitch-black eclipse ring rimmed in pale gold, and solemn twilight majesty.
  * **`Light`:** Pure weathered alabaster, antique burnished gold, luminous uncovered eyes, and piercing cathedral-like dawn rays.
  * **`Air`:** Sweeping cloud-white and storm-silver pinions, buoyant aerodynamic drapery, and towering alpine sky-sanctum winds.
  * **`Sand`:** Wind-scoured antique ivory plate, sun-bleached desert-gold halos, and swirling golden dune light across nameless ancient arches.

### `Celestials_F2` — حراس المعابد النجمية وتماثيل النور *(الأصل: Starlight Monoliths & Living Sanctum-Guards)*
* **المعالجة:** ✅ Keep & Refine (الحفاظ والتنقيح)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=9` | `AB_Stance=1` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #530, #606, #758, #848, #948, #1110, #1221, #1289, #1445
  * `AB_Stance IDs`: #1047 | `Evolving IDs`: #1475
* **`family_identity`:** Starlight Monoliths & Living Sanctum-Guards — animated alabaster temple-statues and floating geometric constructs
* **`morphological_invariants`:** Sculpted marble, alabaster, and antique-gold living architectural/statue anatomy with floating concentric rings (distinct from winged angels #1)
* **`allowed_variations`:** Four-armed marble temple-wardens, floating prism-monoliths, gilded stone-winged effigies
* **`forbidden_forms`:** Organic fleshy angels or rough rocky Earth golems
* **`coherence_rule`:** Sacred temple sculpture brought to silent, solemn life.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Sun-forged antique gold-and-ivory plates, dry solar-corona ember tips on wings, and intense radiant heat-shimmer.
  * **`Water`:** Pearlescent sea-ivory regalia, iridescent fin-feathered wings, and serene moonlit ocean-sanctum mist.
  * **`Nature`:** Living gilded-branch halos, emerald-and-ivory sanctuary vestments, and ancient moss-draped marble serenity.
  * **`Earth`:** Sculpted white-granite and burnished-bronze celestial plates with geometric mineral inlays and monumental stillness.
  * **`Ice`:** Translucent crystalline frost-feathered wings, silver-alabaster plates, and cold polar-aurora radiance.
  * **`Electric`:** Storm-white ionized halos, levitating metallic astrolabe rings, and dramatic tempest-sky rim-lighting.
  * **`Dark`:** Eclipse and dead-star celestial with ash-grey feathered wings, pitch-black eclipse ring rimmed in pale gold, and solemn twilight majesty.
  * **`Light`:** Pure weathered alabaster, antique burnished gold, luminous uncovered eyes, and piercing cathedral-like dawn rays.
  * **`Air`:** Sweeping cloud-white and storm-silver pinions, buoyant aerodynamic drapery, and towering alpine sky-sanctum winds.
  * **`Sand`:** Wind-scoured antique ivory plate, sun-bleached desert-gold halos, and swirling golden dune light across nameless ancient arches.

### `Celestials_F3` — حراس الأبراج والكواكب النجمية *(الأصل: Constellation Wardens & Star-Forged Avatars)*
* **المعالجة:** ✅ Keep & Refine (الحفاظ والتنقيح)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=10` | `AB_Stance=0` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #562, #572, #757, #828, #884, #988, #1145, #1204, #1337, #1459
  * `AB_Stance IDs`: — | `Evolving IDs`: #1492
* **`family_identity`:** Constellation Wardens & Star-Forged Avatars — cosmic zodiac arbiters clad in nebula-stitched mantles and orbital spheres
* **`morphological_invariants`:** Floating astrolabe rings, planetary spheres, or geometric constellation halos integrated into a solemn cosmic figure (distinct from winged seraphim)
* **`allowed_variations`:** Orbital-sphere adjudicators, bare-faced star-mantled arbiters, balance-scale cosmic wardens
* **`forbidden_forms`:** Generic winged angel duplicates or sci-fi space suits
* **`coherence_rule`:** Ancient mythic astronomy personified in antique bronze, ivory, and starlight.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Sun-forged antique gold-and-ivory plates, dry solar-corona ember tips on wings, and intense radiant heat-shimmer.
  * **`Water`:** Pearlescent sea-ivory regalia, iridescent fin-feathered wings, and serene moonlit ocean-sanctum mist.
  * **`Nature`:** Living gilded-branch halos, emerald-and-ivory sanctuary vestments, and ancient moss-draped marble serenity.
  * **`Earth`:** Sculpted white-granite and burnished-bronze celestial plates with geometric mineral inlays and monumental stillness.
  * **`Ice`:** Translucent crystalline frost-feathered wings, silver-alabaster plates, and cold polar-aurora radiance.
  * **`Electric`:** Storm-white ionized halos, levitating metallic astrolabe rings, and dramatic tempest-sky rim-lighting.
  * **`Dark`:** Eclipse and dead-star celestial with ash-grey feathered wings, pitch-black eclipse ring rimmed in pale gold, and solemn twilight majesty.
  * **`Light`:** Pure weathered alabaster, antique burnished gold, luminous uncovered eyes, and piercing cathedral-like dawn rays.
  * **`Air`:** Sweeping cloud-white and storm-silver pinions, buoyant aerodynamic drapery, and towering alpine sky-sanctum winds.
  * **`Sand`:** Wind-scoured antique ivory plate, sun-bleached desert-gold halos, and swirling golden dune light across nameless ancient arches.

### `Celestials_F4` — التنانين النجمية والمخلوقات السماوية *(الأصل: Astral Dragons & Celestial Steeds)*
* **المعالجة:** ✅ Keep & Refine (الحفاظ والتنقيح)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=10` | `AB_Stance=0` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #471, #644, #746, #795, #921, #1021, #1111, #1207, #1283, #1392
  * `AB_Stance IDs`: — | `Evolving IDs`: #545
* **`family_identity`:** Astral Dragons & Celestial Steeds — ethereal feathered star-dragons and luminous mythic sky-mounts
* **`morphological_invariants`:** Sleek symmetrical celestial beast anatomy with pearlescent scales, feathered astral wings, and delicate geometric halo-rings ; Benchmarked to Golden Reference #471 (distinct from heavy fleshy Beasts #8)
* **`allowed_variations`:** Four-winged star-dragons, radiant-maned sky-chargers, astral gryphons, luminous antlered sky-stags
* **`forbidden_forms`:** Ordinary white horses with glued wings or muddy brown dragons
* **`coherence_rule`:** Graceful, ancient, star-forged mythic fauna of the upper firmament.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Sun-forged antique gold-and-ivory plates, dry solar-corona ember tips on wings, and intense radiant heat-shimmer.
  * **`Water`:** Pearlescent sea-ivory regalia, iridescent fin-feathered wings, and serene moonlit ocean-sanctum mist.
  * **`Nature`:** Living gilded-branch halos, emerald-and-ivory sanctuary vestments, and ancient moss-draped marble serenity.
  * **`Earth`:** Sculpted white-granite and burnished-bronze celestial plates with geometric mineral inlays and monumental stillness.
  * **`Ice`:** Translucent crystalline frost-feathered wings, silver-alabaster plates, and cold polar-aurora radiance.
  * **`Electric`:** Storm-white ionized halos, levitating metallic astrolabe rings, and dramatic tempest-sky rim-lighting.
  * **`Dark`:** Eclipse and dead-star celestial with ash-grey feathered wings, pitch-black eclipse ring rimmed in pale gold, and solemn twilight majesty.
  * **`Light`:** Pure weathered alabaster, antique burnished gold, luminous uncovered eyes, and piercing cathedral-like dawn rays.
  * **`Air`:** Sweeping cloud-white and storm-silver pinions, buoyant aerodynamic drapery, and towering alpine sky-sanctum winds.
  * **`Sand`:** Wind-scoured antique ivory plate, sun-bleached desert-gold halos, and swirling golden dune light across nameless ancient arches.

### `Celestials_F5` — ملكات وأميرات السماء البالغات *(الأصل: Radiant Empresses & Adult Astral Queens)*
* **المعالجة:** ✅ Keep & Refine (الحفاظ والتنقيح)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=9` | `AB_Stance=1` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #561, #609, #766, #886, #1052, #1146, #1260, #1368, #1463
  * `AB_Stance IDs`: #831 | `Evolving IDs`: #1325
* **`family_identity`:** Radiant Empresses & Adult Astral Queens — majestic mature adult celestial sovereigns in star-forged regalia
* **`morphological_invariants`:** Graceful mature adult noble face with luminous eyes, floating geometric crown-halo, and sculpted gilded-ivory vestments
* **`allowed_variations`:** Crowned dawn-empresses, winged astral queens, serene orbital-prism sovereigns
* **`forbidden_forms`:** Anime faces, young/childlike looks, or bright plastic CGI rendering
* **`coherence_rule`:** Museum-grade classical oil portrait majesty with unmistakable otherworldly serenity.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Sun-forged antique gold-and-ivory plates, dry solar-corona ember tips on wings, and intense radiant heat-shimmer.
  * **`Water`:** Pearlescent sea-ivory regalia, iridescent fin-feathered wings, and serene moonlit ocean-sanctum mist.
  * **`Nature`:** Living gilded-branch halos, emerald-and-ivory sanctuary vestments, and ancient moss-draped marble serenity.
  * **`Earth`:** Sculpted white-granite and burnished-bronze celestial plates with geometric mineral inlays and monumental stillness.
  * **`Ice`:** Translucent crystalline frost-feathered wings, silver-alabaster plates, and cold polar-aurora radiance.
  * **`Electric`:** Storm-white ionized halos, levitating metallic astrolabe rings, and dramatic tempest-sky rim-lighting.
  * **`Dark`:** Eclipse and dead-star celestial with ash-grey feathered wings, pitch-black eclipse ring rimmed in pale gold, and solemn twilight majesty.
  * **`Light`:** Pure weathered alabaster, antique burnished gold, luminous uncovered eyes, and piercing cathedral-like dawn rays.
  * **`Air`:** Sweeping cloud-white and storm-silver pinions, buoyant aerodynamic drapery, and towering alpine sky-sanctum winds.
  * **`Sand`:** Wind-scoured antique ivory plate, sun-bleached desert-gold halos, and swirling golden dune light across nameless ancient arches.

### `Celestials_F6` — الملائكة الساقطون وحراس الكسوف *(الأصل: Fallen Celestials & Eclipse Harbingers)*
* **المعالجة:** ✅ Keep & Refine (الحفاظ والتنقيح)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=8` | `AB_Stance=2` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #507, #615, #713, #780, #919, #1009, #1222, #1385
  * `AB_Stance IDs`: #1118, #1341 | `Evolving IDs`: #1253
* **`family_identity`:** Fallen Celestials & Eclipse Harbingers — ash-winged exiled angels crowned by fractured black eclipse halos
* **`morphological_invariants`:** Tattered ash-grey or charred wings, split or pitch-black eclipse halo rimmed in pale gold, and tragic solemn power
* **`allowed_variations`:** Uncovered pale-eyed fallen arbiters, cracked-mask eclipse sentinels, exiled twilight seraphs
* **`forbidden_forms`:** Demonic devil horns (stay unmistakably celestial-in-exile, not Demons) or hanging chains
* **`coherence_rule`:** Tragic, awe-inspiring grandeur of fallen starlight.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Sun-forged antique gold-and-ivory plates, dry solar-corona ember tips on wings, and intense radiant heat-shimmer.
  * **`Water`:** Pearlescent sea-ivory regalia, iridescent fin-feathered wings, and serene moonlit ocean-sanctum mist.
  * **`Nature`:** Living gilded-branch halos, emerald-and-ivory sanctuary vestments, and ancient moss-draped marble serenity.
  * **`Earth`:** Sculpted white-granite and burnished-bronze celestial plates with geometric mineral inlays and monumental stillness.
  * **`Ice`:** Translucent crystalline frost-feathered wings, silver-alabaster plates, and cold polar-aurora radiance.
  * **`Electric`:** Storm-white ionized halos, levitating metallic astrolabe rings, and dramatic tempest-sky rim-lighting.
  * **`Dark`:** Eclipse and dead-star celestial with ash-grey feathered wings, pitch-black eclipse ring rimmed in pale gold, and solemn twilight majesty.
  * **`Light`:** Pure weathered alabaster, antique burnished gold, luminous uncovered eyes, and piercing cathedral-like dawn rays.
  * **`Air`:** Sweeping cloud-white and storm-silver pinions, buoyant aerodynamic drapery, and towering alpine sky-sanctum winds.
  * **`Sand`:** Wind-scoured antique ivory plate, sun-bleached desert-gold halos, and swirling golden dune light across nameless ancient arches.

### `Celestials_F7` — حراس البوابات السماوية المجنّحون *(الأصل: Winged Gate-Guardians)*
* **المعالجة:** ✅ Keep & Refine (الحفاظ والتنقيح)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=9` | `AB_Stance=1` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #479, #594, #717, #792, #924, #1034, #1203, #1301, #1399
  * `AB_Stance IDs`: #1112 | `Evolving IDs`: #1078
* **`family_identity`:** Winged Gate-Guardians — monumental broad-winged threshold sentinels in sculpted tower-plate
* **`morphological_invariants`:** Heavy symmetrical guardian silhouette framing a sacred archway/threshold, broad metallic-edged wings, and upright immovable vigilance
* **`allowed_variations`:** Uncovered stern threshold-wardens, crossed-glaive citadel keepers, six-winged vault guardians
* **`forbidden_forms`:** Hunched stances, generic shields hiding the body, or bridges
* **`coherence_rule`:** Architectural authority — the guardian itself feels like an impenetrable celestial gate.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Sun-forged antique gold-and-ivory plates, dry solar-corona ember tips on wings, and intense radiant heat-shimmer.
  * **`Water`:** Pearlescent sea-ivory regalia, iridescent fin-feathered wings, and serene moonlit ocean-sanctum mist.
  * **`Nature`:** Living gilded-branch halos, emerald-and-ivory sanctuary vestments, and ancient moss-draped marble serenity.
  * **`Earth`:** Sculpted white-granite and burnished-bronze celestial plates with geometric mineral inlays and monumental stillness.
  * **`Ice`:** Translucent crystalline frost-feathered wings, silver-alabaster plates, and cold polar-aurora radiance.
  * **`Electric`:** Storm-white ionized halos, levitating metallic astrolabe rings, and dramatic tempest-sky rim-lighting.
  * **`Dark`:** Eclipse and dead-star celestial with ash-grey feathered wings, pitch-black eclipse ring rimmed in pale gold, and solemn twilight majesty.
  * **`Light`:** Pure weathered alabaster, antique burnished gold, luminous uncovered eyes, and piercing cathedral-like dawn rays.
  * **`Air`:** Sweeping cloud-white and storm-silver pinions, buoyant aerodynamic drapery, and towering alpine sky-sanctum winds.
  * **`Sand`:** Wind-scoured antique ivory plate, sun-bleached desert-gold halos, and swirling golden dune light across nameless ancient arches.

### `Celestials_F8` — أسياد السماء والعروش العظام *(الأصل: Astral Archons & Supreme Celestial Lords)*
* **المعالجة:** ✅ Keep & Refine (الحفاظ والتنقيح)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=8` | `AB_Stance=2` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #551, #639, #817, #934, #1067, #1159, #1262, #1333
  * `AB_Stance IDs`: #761, #1469 | `Evolving IDs`: #1401
* **`family_identity`:** Astral Archons & Supreme Celestial Lords — transcendent multi-winged sovereigns of the high firmament
* **`morphological_invariants`:** Towering six-to-eight-winged or multi-ringed archon silhouette radiating supreme ancient lawgiver authority
* **`allowed_variations`:** Crowned firmament-monarchs, multi-ringed throne-archons, twin-orb celestial overlords
* **`forbidden_forms`:** Over-cluttered blinding white blobs that erase the silhouette
* **`coherence_rule`:** Clear iconic geometric grandeur readable instantly even at small card size.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Sun-forged antique gold-and-ivory plates, dry solar-corona ember tips on wings, and intense radiant heat-shimmer.
  * **`Water`:** Pearlescent sea-ivory regalia, iridescent fin-feathered wings, and serene moonlit ocean-sanctum mist.
  * **`Nature`:** Living gilded-branch halos, emerald-and-ivory sanctuary vestments, and ancient moss-draped marble serenity.
  * **`Earth`:** Sculpted white-granite and burnished-bronze celestial plates with geometric mineral inlays and monumental stillness.
  * **`Ice`:** Translucent crystalline frost-feathered wings, silver-alabaster plates, and cold polar-aurora radiance.
  * **`Electric`:** Storm-white ionized halos, levitating metallic astrolabe rings, and dramatic tempest-sky rim-lighting.
  * **`Dark`:** Eclipse and dead-star celestial with ash-grey feathered wings, pitch-black eclipse ring rimmed in pale gold, and solemn twilight majesty.
  * **`Light`:** Pure weathered alabaster, antique burnished gold, luminous uncovered eyes, and piercing cathedral-like dawn rays.
  * **`Air`:** Sweeping cloud-white and storm-silver pinions, buoyant aerodynamic drapery, and towering alpine sky-sanctum winds.
  * **`Sand`:** Wind-scoured antique ivory plate, sun-bleached desert-gold halos, and swirling golden dune light across nameless ancient arches.

## 8. عشيرة `Giants` (`8` فصائل)

### `Giants_F1` — الغيلان الضخمة والترولز القدماء *(الأصل: Ogres & Ancient Trolls)*
* **المعالجة:** ⚠️ Purify & Upgrade (تنقية وتطوير)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=9` | `AB_Stance=1` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #490, #592, #727, #782, #991, #1135, #1174, #1280, #1376
  * `AB_Stance IDs`: #877 | `Evolving IDs`: #1476
* **`family_identity`:** Ancient Crag-Trolls & Cavern Giants — weathered stone-backed mountain trolls and primal highland giants
* **`morphological_invariants`:** Monumental craggy broad-shouldered musculature with stone-crusted or moss-grown hide and heavy primal limb weight ; Grim ancient wilderness giant presence (NOT a fat comedic fairy-tale ogre)
* **`allowed_variations`:** Stone-backed mountain trolls, moss-draped gorge-giants, craggy highland elder-trolls
* **`forbidden_forms`:** Fat pot-bellied cartoon ogres, bridges, or silly wooden clubs with nails
* **`coherence_rule`:** Heavy geological mass — feels carved from ancient mountains and caves.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Volcanic basalt-and-charred-bronze colossal mass with dry glowing magma-veins deep in stone fissures (zero bridges).
  * **`Water`:** Sunken sea-cliff granite colossus encrusted with dark barnacles, wet kelp-draped shoulders, and crashing coastal waves.
  * **`Nature`:** Towering ancient timber, moss-blanketed boulders, and living root-musculature rooted in primeval woodland.
  * **`Earth`:** Monumental interlocking granite and ironstone strata with raw copper veins and tectonic weight.
  * **`Ice`:** Glacier-forged colossal body of translucent blue-black ice and frost-welded mountain rock.
  * **`Electric`:** Magnetized lodestone-and-bronze titan surrounded by levitating iron boulders beneath a thunderbolt-split storm sky.
  * **`Dark`:** Obsidian monolith colossus shrouded in creeping abyssal mist with deep-set hollow glowing eyes.
  * **`Light`:** Carved sun-bleached marble and antique gilded monolith titan illuminated by towering dawn sunbeams.
  * **`Air`:** Floating wind-bound crag-segments held together by visible gale vortices atop cloud-piercing mountain peaks.
  * **`Sand`:** Eroded red-and-gold sandstone colossus shedding dry cascading streams of living desert sand from its shoulders.

### `Giants_F2` — السايكلوبس ذوو العين الواحدة *(الأصل: Cyclops & One-Eyed Colossi)*
* **المعالجة:** ✅ Keep & Refine (الحفاظ والتنقيح)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=9` | `AB_Stance=1` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #511, #646, #747, #797, #944, #1038, #1089, #1198, #1317
  * `AB_Stance IDs`: #1371 | `Evolving IDs`: #1478
* **`family_identity`:** Cyclops & One-Eyed Colossi — archaic single-eyed mountain titans and ancient forge-smiths
* **`morphological_invariants`:** Unmistakable single luminous or craggy central eye set beneath a massive stone-like brow ridge ; Colossal heavy-shouldered torso and immense raw physical strength
* **`allowed_variations`:** Bare-fisted boulder-breakers, archaic bronze-belted smith-cyclops, horned-brow cavern colossi
* **`forbidden_forms`:** Goofy cartoon one-eyed monsters, bridges, or hanging chains
* **`coherence_rule`:** Mythic classical gravitas — immense weight and terrifying ancient presence.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Volcanic basalt-and-charred-bronze colossal mass with dry glowing magma-veins deep in stone fissures (zero bridges).
  * **`Water`:** Sunken sea-cliff granite colossus encrusted with dark barnacles, wet kelp-draped shoulders, and crashing coastal waves.
  * **`Nature`:** Towering ancient timber, moss-blanketed boulders, and living root-musculature rooted in primeval woodland.
  * **`Earth`:** Monumental interlocking granite and ironstone strata with raw copper veins and tectonic weight.
  * **`Ice`:** Glacier-forged colossal body of translucent blue-black ice and frost-welded mountain rock.
  * **`Electric`:** Magnetized lodestone-and-bronze titan surrounded by levitating iron boulders beneath a thunderbolt-split storm sky.
  * **`Dark`:** Obsidian monolith colossus shrouded in creeping abyssal mist with deep-set hollow glowing eyes.
  * **`Light`:** Carved sun-bleached marble and antique gilded monolith titan illuminated by towering dawn sunbeams.
  * **`Air`:** Floating wind-bound crag-segments held together by visible gale vortices atop cloud-piercing mountain peaks.
  * **`Sand`:** Eroded red-and-gold sandstone colossus shedding dry cascading streams of living desert sand from its shoulders.

### `Giants_F3` — الغولم والكيانات الصخرية والبلورية *(الأصل: Elemental Golems & Rune-Forged Constructs)*
* **المعالجة:** ✅ Keep & Refine (الحفاظ والتنقيح)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=10` | `AB_Stance=0` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #498, #651, #698, #827, #898, #995, #1099, #1188, #1282, #1405
  * `AB_Stance IDs`: — | `Evolving IDs`: #1495
* **`family_identity`:** Elemental Golems & Rune-Forged Constructs — monumental living stone, obsidian, and crystal colossi
* **`morphological_invariants`:** 100% non-fleshy colossal construct anatomy of interlocking raw stone slabs, carved runes, or faceted crystal cores
* **`allowed_variations`:** Granite monolith golems, floating-jointed rune-constructs, obsidian-and-ore juggernauts
* **`forbidden_forms`:** Sci-fi robots, steampunk gears/pistons, or fleshy humans
* **`coherence_rule`:** Heavy archaic temple/mountain stonework animated by ancient elemental force.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Volcanic basalt-and-charred-bronze colossal mass with dry glowing magma-veins deep in stone fissures (zero bridges).
  * **`Water`:** Sunken sea-cliff granite colossus encrusted with dark barnacles, wet kelp-draped shoulders, and crashing coastal waves.
  * **`Nature`:** Towering ancient timber, moss-blanketed boulders, and living root-musculature rooted in primeval woodland.
  * **`Earth`:** Monumental interlocking granite and ironstone strata with raw copper veins and tectonic weight.
  * **`Ice`:** Glacier-forged colossal body of translucent blue-black ice and frost-welded mountain rock.
  * **`Electric`:** Magnetized lodestone-and-bronze titan surrounded by levitating iron boulders beneath a thunderbolt-split storm sky.
  * **`Dark`:** Obsidian monolith colossus shrouded in creeping abyssal mist with deep-set hollow glowing eyes.
  * **`Light`:** Carved sun-bleached marble and antique gilded monolith titan illuminated by towering dawn sunbeams.
  * **`Air`:** Floating wind-bound crag-segments held together by visible gale vortices atop cloud-piercing mountain peaks.
  * **`Sand`:** Eroded red-and-gold sandstone colossus shedding dry cascading streams of living desert sand from its shoulders.

### `Giants_F4` — عمالقة الأشجار والأعمدة الحية *(الأصل: Ancient Treants & Living Monoliths)*
* **المعالجة:** ✅ Keep & Refine (الحفاظ والتنقيح)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=9` | `AB_Stance=1` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #559, #577, #725, #835, #954, #1058, #1082, #1184, #1309
  * `AB_Stance IDs`: #1374 | `Evolving IDs`: #620
* **`family_identity`:** Ancient Treants & Living Monoliths — towering primeval timber-giants and root-bound standing stones
* **`morphological_invariants`:** Colossal gnarled trunk-and-root body or standing-stone menhir fused with ancient branches and glowing heartwood
* **`allowed_variations`:** Oak-antlered elder treants, charred coal-bark fire-treants, frost-petrified winter-treants, living menhirs
* **`forbidden_forms`:** Cute cartoon smiling trees or demonic horned silhouettes
* **`coherence_rule`:** Centuries-old botanical architecture with immense quiet weight.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Volcanic basalt-and-charred-bronze colossal mass with dry glowing magma-veins deep in stone fissures (zero bridges).
  * **`Water`:** Sunken sea-cliff granite colossus encrusted with dark barnacles, wet kelp-draped shoulders, and crashing coastal waves.
  * **`Nature`:** Towering ancient timber, moss-blanketed boulders, and living root-musculature rooted in primeval woodland.
  * **`Earth`:** Monumental interlocking granite and ironstone strata with raw copper veins and tectonic weight.
  * **`Ice`:** Glacier-forged colossal body of translucent blue-black ice and frost-welded mountain rock.
  * **`Electric`:** Magnetized lodestone-and-bronze titan surrounded by levitating iron boulders beneath a thunderbolt-split storm sky.
  * **`Dark`:** Obsidian monolith colossus shrouded in creeping abyssal mist with deep-set hollow glowing eyes.
  * **`Light`:** Carved sun-bleached marble and antique gilded monolith titan illuminated by towering dawn sunbeams.
  * **`Air`:** Floating wind-bound crag-segments held together by visible gale vortices atop cloud-piercing mountain peaks.
  * **`Sand`:** Eroded red-and-gold sandstone colossus shedding dry cascading streams of living desert sand from its shoulders.

### `Giants_F5` — جبابرة العواصف والدروع القديمة *(الأصل: Ancient Armored Colossi & Storm-Giants)*
* **المعالجة:** ✅ Keep & Refine (الحفاظ والتنقيح)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=10` | `AB_Stance=0` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #486, #612, #705, #791, #935, #1031, #1115, #1220, #1363, #1448
  * `AB_Stance IDs`: — | `Evolving IDs`: #1003
* **`family_identity`:** Ancient Armored Colossi & Storm-Giants — towering archaic bronze-and-stone war-giants
* **`morphological_invariants`:** Benchmarked to Golden Reference #486: monumental colossal proportions clad in smooth weathered archaic bronze and stone-cracked plate ; Clearly titanic in scale and weight (NOT a normal-sized human knight)
* **`allowed_variations`:** Tempest-crowned mountain kings, archaic bronze-plated titan-guards, cloud-citadel colossi
* **`forbidden_forms`:** Standing on bridges, modern chest-rivets/bolts, or normal human proportions
* **`coherence_rule`:** Scale communicated through massive limb proportions, weathered monumental armor, and tiny ruins below.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Volcanic basalt-and-charred-bronze colossal mass with dry glowing magma-veins deep in stone fissures (zero bridges).
  * **`Water`:** Sunken sea-cliff granite colossus encrusted with dark barnacles, wet kelp-draped shoulders, and crashing coastal waves.
  * **`Nature`:** Towering ancient timber, moss-blanketed boulders, and living root-musculature rooted in primeval woodland.
  * **`Earth`:** Monumental interlocking granite and ironstone strata with raw copper veins and tectonic weight.
  * **`Ice`:** Glacier-forged colossal body of translucent blue-black ice and frost-welded mountain rock.
  * **`Electric`:** Magnetized lodestone-and-bronze titan surrounded by levitating iron boulders beneath a thunderbolt-split storm sky.
  * **`Dark`:** Obsidian monolith colossus shrouded in creeping abyssal mist with deep-set hollow glowing eyes.
  * **`Light`:** Carved sun-bleached marble and antique gilded monolith titan illuminated by towering dawn sunbeams.
  * **`Air`:** Floating wind-bound crag-segments held together by visible gale vortices atop cloud-piercing mountain peaks.
  * **`Sand`:** Eroded red-and-gold sandstone colossus shedding dry cascading streams of living desert sand from its shoulders.

### `Giants_F6` — العمالقة متعددو الأذرع وعمالقة الأعماق الصخرية *(الأصل: Multi-Armed Colossi & Deep-Earth Giants)*
* **المعالجة:** ✅ Keep & Refine (الحفاظ والتنقيح)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=9` | `AB_Stance=1` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #513, #634, #714, #796, #1070, #1117, #1185, #1313, #1460
  * `AB_Stance IDs`: #947 | `Evolving IDs`: #1348
* **`family_identity`:** Multi-Armed Colossi & Deep-Earth Giants — terrifying four- and six-armed subterranean rock-titans
* **`morphological_invariants`:** Symmetrical four- or six-armed colossal granite/obsidian torso built for crushing subterranean dominance
* **`allowed_variations`:** Four-armed ore-bearing quarry-titans, six-armed rune-plated deep colossi, crystal-fisted earth-breakers
* **`forbidden_forms`:** Awkwardly pasted extra human arms, hanging chains, or bridges
* **`coherence_rule`:** Expanded broad shoulder-girdle anatomy that makes four or six colossal arms look naturally engineered.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Volcanic basalt-and-charred-bronze colossal mass with dry glowing magma-veins deep in stone fissures (zero bridges).
  * **`Water`:** Sunken sea-cliff granite colossus encrusted with dark barnacles, wet kelp-draped shoulders, and crashing coastal waves.
  * **`Nature`:** Towering ancient timber, moss-blanketed boulders, and living root-musculature rooted in primeval woodland.
  * **`Earth`:** Monumental interlocking granite and ironstone strata with raw copper veins and tectonic weight.
  * **`Ice`:** Glacier-forged colossal body of translucent blue-black ice and frost-welded mountain rock.
  * **`Electric`:** Magnetized lodestone-and-bronze titan surrounded by levitating iron boulders beneath a thunderbolt-split storm sky.
  * **`Dark`:** Obsidian monolith colossus shrouded in creeping abyssal mist with deep-set hollow glowing eyes.
  * **`Light`:** Carved sun-bleached marble and antique gilded monolith titan illuminated by towering dawn sunbeams.
  * **`Air`:** Floating wind-bound crag-segments held together by visible gale vortices atop cloud-piercing mountain peaks.
  * **`Sand`:** Eroded red-and-gold sandstone colossus shedding dry cascading streams of living desert sand from its shoulders.

### `Giants_F7` — عمالقة القلاع والحصار *(الأصل: Siege Behemoths & Fortress-Bearers)*
* **المعالجة:** ✅ Keep & Refine (الحفاظ والتنقيح)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=10` | `AB_Stance=0` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #550, #658, #730, #854, #952, #1057, #1095, #1254, #1275, #1414
  * `AB_Stance IDs`: — | `Evolving IDs`: #857
* **`family_identity`:** Siege Behemoths & Fortress-Bearers — walking stone citadels with carved battlements fused into their shoulders
* **`morphological_invariants`:** Colossal giant anatomy literally carrying carved stone towers, iron gates, or fortress battlements across massive shoulders
* **`allowed_variations`:** Tower-backed war-colossi, portcullis-chested dread-bastions, archway-shouldered keep-titans
* **`forbidden_forms`:** Standing on bridges, hanging chains, or modern steel architecture
* **`coherence_rule`:** Unmistakable fusion of colossal living titan and ancient crumbling stone fortress.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Volcanic basalt-and-charred-bronze colossal mass with dry glowing magma-veins deep in stone fissures (zero bridges).
  * **`Water`:** Sunken sea-cliff granite colossus encrusted with dark barnacles, wet kelp-draped shoulders, and crashing coastal waves.
  * **`Nature`:** Towering ancient timber, moss-blanketed boulders, and living root-musculature rooted in primeval woodland.
  * **`Earth`:** Monumental interlocking granite and ironstone strata with raw copper veins and tectonic weight.
  * **`Ice`:** Glacier-forged colossal body of translucent blue-black ice and frost-welded mountain rock.
  * **`Electric`:** Magnetized lodestone-and-bronze titan surrounded by levitating iron boulders beneath a thunderbolt-split storm sky.
  * **`Dark`:** Obsidian monolith colossus shrouded in creeping abyssal mist with deep-set hollow glowing eyes.
  * **`Light`:** Carved sun-bleached marble and antique gilded monolith titan illuminated by towering dawn sunbeams.
  * **`Air`:** Floating wind-bound crag-segments held together by visible gale vortices atop cloud-piercing mountain peaks.
  * **`Sand`:** Eroded red-and-gold sandstone colossus shedding dry cascading streams of living desert sand from its shoulders.

### `Giants_F8` — التيتان أسياد العالم البدائيون *(الأصل: Primordial World-Titans)*
* **المعالجة:** ✅ Keep & Refine (الحفاظ والتنقيح)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=7` | `AB_Stance=3` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #566, #751, #860, #967, #1166, #1241, #1439
  * `AB_Stance IDs`: #617, #1037, #1315 | `Evolving IDs`: #677
* **`family_identity`:** Primordial World-Titans — mountain-spined genesis colossi shaping continents and skies
* **`morphological_invariants`:** Awe-inspiring geological titan anatomy: mountain-ridge shoulders, continental stone plates, and primordial elemental fissures
* **`allowed_variations`:** Sky-holding elder titans, tectonic genesis-colossi, chasm-shouldered world-wardens
* **`forbidden_forms`:** Tiny human scale, bridges, or demonic horns
* **`coherence_rule`:** Peak mythological scale while keeping the solo focal silhouette readable at 75–80% of the canvas.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Volcanic basalt-and-charred-bronze colossal mass with dry glowing magma-veins deep in stone fissures (zero bridges).
  * **`Water`:** Sunken sea-cliff granite colossus encrusted with dark barnacles, wet kelp-draped shoulders, and crashing coastal waves.
  * **`Nature`:** Towering ancient timber, moss-blanketed boulders, and living root-musculature rooted in primeval woodland.
  * **`Earth`:** Monumental interlocking granite and ironstone strata with raw copper veins and tectonic weight.
  * **`Ice`:** Glacier-forged colossal body of translucent blue-black ice and frost-welded mountain rock.
  * **`Electric`:** Magnetized lodestone-and-bronze titan surrounded by levitating iron boulders beneath a thunderbolt-split storm sky.
  * **`Dark`:** Obsidian monolith colossus shrouded in creeping abyssal mist with deep-set hollow glowing eyes.
  * **`Light`:** Carved sun-bleached marble and antique gilded monolith titan illuminated by towering dawn sunbeams.
  * **`Air`:** Floating wind-bound crag-segments held together by visible gale vortices atop cloud-piercing mountain peaks.
  * **`Sand`:** Eroded red-and-gold sandstone colossus shedding dry cascading streams of living desert sand from its shoulders.

## 9. عشيرة `Hybrids` (`8` فصائل)

### `Hybrids_F1` — المستذئبون وهجائن الضواري (Lycanthropes) *(الأصل: Werewolves & Beast-Shifters)*
* **المعالجة:** ⚠️ Purify & Upgrade (تنقية وتطوير)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=9` | `AB_Stance=1` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #493, #613, #672, #845, #986, #1071, #1172, #1321, #1407
  * `AB_Stance IDs`: #876 | `Evolving IDs`: #1471
* **`family_identity`:** Cursed Beastblooded — gothic dark-fantasy werewolf-shifters and seamless predatory lycanthropes
* **`morphological_invariants`:** Cohesive bipedal/hunched cursed-predator anatomy where dark fur, elongated clawed limbs, and gaunt snarling beast-muzzle flow organically
* **`allowed_variations`:** Gothic dire-lycanthropes, shadow-panther shifters, alpha-maned cursed beast-stalkers
* **`forbidden_forms`:** Pasted animal heads on human necks, goofy boar/fox/hyena-men, or modern werewolf movie clichés
* **`coherence_rule`:** Full-body skeletal transformation — hunched spine, digitigrade legs, and elongated claws unify the form.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Seamless dark-fantasy fusion clad in heat-blackened scales/hide with dry glowing thermal seams and furnace-forged craft.
  * **`Water`:** Organic amphibious/marine fusion with iridescent gills, fin-membranes, drenched salt-weathered plates, and dark coastal surf.
  * **`Nature`:** Organic woodland fusion with living bark-plates, moss-blended hide/plumage, and thorn-edged natural weaponry.
  * **`Earth`:** Heavy mineral-scaled fusion with granite-hard natural plates, raw ore accents, and immovable seismic stance.
  * **`Ice`:** Frost-adapted fusion with pale rime-coated hide, translucent ice-crystal crests, and sub-zero highland mist.
  * **`Electric`:** Storm-charged fusion with fulgurite-veined scales/feathers, static-lifted mane, and thunderhead sky-light.
  * **`Dark`:** Nocturnal shadow-blended fusion with matte obsidian hide, silent predatory poise, and stark glowing eyes.
  * **`Light`:** Radiant ivory-scaled and antique-gold-accented fusion bathed in piercing dawn shafts.
  * **`Air`:** Aerodynamic wind-adapted fusion with swept fin-or-feather silhouettes and swirling alpine gale currents.
  * **`Sand`:** Dry desert-adapted fusion with wind-scoured sandstone scales, fused desert-glass edges, and swirling dune dust.

### `Hybrids_F2` — الكيميرا والمانتيكور والوحوش المركّبة *(الأصل: Chimeras, Manticores & Fused Beasts)*
* **المعالجة:** ⚠️ Purify & Upgrade (تنقية وتطوير)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=9` | `AB_Stance=1` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #516, #645, #836, #950, #1040, #1120, #1232, #1273, #1422
  * `AB_Stance IDs`: #765 | `Evolving IDs`: #1481
* **`family_identity`:** Chimeras & Manticores — classic mythic dark-fantasy manticores and cohesive winged chimeras
* **`morphological_invariants`:** Classic mythic leonine-draconic-scorpion physiology (winged manticores with barbed tails, cohesive mythic chimeras)
* **`allowed_variations`:** Winged elder manticores, horned lion-wyvern chimeras, barbed-tail ridge-chimeras
* **`forbidden_forms`:** Absurd random animal mashups (bear-boar, stag-drake, frog-bird) or goofy multi-head clutter
* **`coherence_rule`:** Stick strictly to timeless, anatomically believable mythic chimeras and manticores.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Seamless dark-fantasy fusion clad in heat-blackened scales/hide with dry glowing thermal seams and furnace-forged craft.
  * **`Water`:** Organic amphibious/marine fusion with iridescent gills, fin-membranes, drenched salt-weathered plates, and dark coastal surf.
  * **`Nature`:** Organic woodland fusion with living bark-plates, moss-blended hide/plumage, and thorn-edged natural weaponry.
  * **`Earth`:** Heavy mineral-scaled fusion with granite-hard natural plates, raw ore accents, and immovable seismic stance.
  * **`Ice`:** Frost-adapted fusion with pale rime-coated hide, translucent ice-crystal crests, and sub-zero highland mist.
  * **`Electric`:** Storm-charged fusion with fulgurite-veined scales/feathers, static-lifted mane, and thunderhead sky-light.
  * **`Dark`:** Nocturnal shadow-blended fusion with matte obsidian hide, silent predatory poise, and stark glowing eyes.
  * **`Light`:** Radiant ivory-scaled and antique-gold-accented fusion bathed in piercing dawn shafts.
  * **`Air`:** Aerodynamic wind-adapted fusion with swept fin-or-feather silhouettes and swirling alpine gale currents.
  * **`Sand`:** Dry desert-adapted fusion with wind-scoured sandstone scales, fused desert-glass edges, and swirling dune dust.

### `Hybrids_F3` — الناغا وهجائن الزواحف والأفاعي *(الأصل: Naga, Serpent-Kin & Reptilian Hybrids)*
* **المعالجة:** ✅ Keep & Refine (الحفاظ والتنقيح)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=9` | `AB_Stance=1` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #602, #770, #790, #961, #1030, #1144, #1240, #1360, #1430
  * `AB_Stance IDs`: #528 | `Evolving IDs`: #1500
* **`family_identity`:** Naga & Serpent-Kin — majestic coiled multi-armed naga warriors and armored reptilian champions
* **`morphological_invariants`:** Powerful coiled serpentine lower body transitioning seamlessly into a scaled dark-fantasy warrior torso (two or four arms)
* **`allowed_variations`:** Four-armed hooded cobra-nagas, armored python-sentinels, crested viper-assassins
* **`forbidden_forms`:** D&D Yuan-Ti lookalikes or cartoon snake-men
* **`coherence_rule`:** Seamless scale-to-muscle transition with regal serpentine poise.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Seamless dark-fantasy fusion clad in heat-blackened scales/hide with dry glowing thermal seams and furnace-forged craft.
  * **`Water`:** Organic amphibious/marine fusion with iridescent gills, fin-membranes, drenched salt-weathered plates, and dark coastal surf.
  * **`Nature`:** Organic woodland fusion with living bark-plates, moss-blended hide/plumage, and thorn-edged natural weaponry.
  * **`Earth`:** Heavy mineral-scaled fusion with granite-hard natural plates, raw ore accents, and immovable seismic stance.
  * **`Ice`:** Frost-adapted fusion with pale rime-coated hide, translucent ice-crystal crests, and sub-zero highland mist.
  * **`Electric`:** Storm-charged fusion with fulgurite-veined scales/feathers, static-lifted mane, and thunderhead sky-light.
  * **`Dark`:** Nocturnal shadow-blended fusion with matte obsidian hide, silent predatory poise, and stark glowing eyes.
  * **`Light`:** Radiant ivory-scaled and antique-gold-accented fusion bathed in piercing dawn shafts.
  * **`Air`:** Aerodynamic wind-adapted fusion with swept fin-or-feather silhouettes and swirling alpine gale currents.
  * **`Sand`:** Dry desert-adapted fusion with wind-scoured sandstone scales, fused desert-glass edges, and swirling dune dust.

### `Hybrids_F4` — المينوتور والسنتور وهجائن الحوافر *(الأصل: Minotaurs, Centaurs & Horned Hybrids)*
* **المعالجة:** ⚠️ Purify & Upgrade (تنقية وتطوير)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=9` | `AB_Stance=1` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #529, #711, #781, #932, #1022, #1161, #1257, #1342, #1413
  * `AB_Stance IDs`: #610 | `Evolving IDs`: #480
* **`family_identity`:** Minotaurs & War-Centaurs — towering horned labyrinth-minotaurs and armored forest/highland centaurs
* **`morphological_invariants`:** Classic mythic horned minotaur musculature or seamless armored equine/stag centaur anatomy
* **`allowed_variations`:** Greataxe labyrinth-minotaurs, barded lance-centaurs, antlered woodland stag-centaurs, horned ram-juggernauts
* **`forbidden_forms`:** Boar-hybrids/pig-men, hanging chains, or comical cartoon bulls
* **`coherence_rule`:** Heavy classical mythic weight and seamless anatomical transition.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Seamless dark-fantasy fusion clad in heat-blackened scales/hide with dry glowing thermal seams and furnace-forged craft.
  * **`Water`:** Organic amphibious/marine fusion with iridescent gills, fin-membranes, drenched salt-weathered plates, and dark coastal surf.
  * **`Nature`:** Organic woodland fusion with living bark-plates, moss-blended hide/plumage, and thorn-edged natural weaponry.
  * **`Earth`:** Heavy mineral-scaled fusion with granite-hard natural plates, raw ore accents, and immovable seismic stance.
  * **`Ice`:** Frost-adapted fusion with pale rime-coated hide, translucent ice-crystal crests, and sub-zero highland mist.
  * **`Electric`:** Storm-charged fusion with fulgurite-veined scales/feathers, static-lifted mane, and thunderhead sky-light.
  * **`Dark`:** Nocturnal shadow-blended fusion with matte obsidian hide, silent predatory poise, and stark glowing eyes.
  * **`Light`:** Radiant ivory-scaled and antique-gold-accented fusion bathed in piercing dawn shafts.
  * **`Air`:** Aerodynamic wind-adapted fusion with swept fin-or-feather silhouettes and swirling alpine gale currents.
  * **`Sand`:** Dry desert-adapted fusion with wind-scoured sandstone scales, fused desert-glass edges, and swirling dune dust.

### `Hybrids_F5` — هجائن الطيور والكواسر المجنّحة *(الأصل: Avian Hybrids & Winged Talon-Kin)*
* **المعالجة:** ⚠️ Purify & Upgrade (تنقية وتطوير)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=10` | `AB_Stance=0` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #518, #619, #709, #778, #891, #1007, #1132, #1229, #1277, #1418
  * `AB_Stance IDs`: — | `Evolving IDs`: #598
* **`family_identity`:** Wing-Blooded Warforms — fierce winged dark-fantasy aerial warriors with integrated raptor plumage and talon-limbs
* **`morphological_invariants`:** Seamless winged warrior anatomy with sweeping raptor pinions, feathered shoulder-mantles, and sculpted beak-helms or sharp avian-kin features
* **`allowed_variations`:** Dark-plumed aerial lancers, nocturnal talon-assassins, four-winged cliff-wardens
* **`forbidden_forms`:** D&D Aarakocra/Kenku lookalikes or goofy human bodies with a plain bird head stuck on top
* **`coherence_rule`:** Unified winged-warrior grace where wings, shoulders, and visage belong to one cohesive species.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Seamless dark-fantasy fusion clad in heat-blackened scales/hide with dry glowing thermal seams and furnace-forged craft.
  * **`Water`:** Organic amphibious/marine fusion with iridescent gills, fin-membranes, drenched salt-weathered plates, and dark coastal surf.
  * **`Nature`:** Organic woodland fusion with living bark-plates, moss-blended hide/plumage, and thorn-edged natural weaponry.
  * **`Earth`:** Heavy mineral-scaled fusion with granite-hard natural plates, raw ore accents, and immovable seismic stance.
  * **`Ice`:** Frost-adapted fusion with pale rime-coated hide, translucent ice-crystal crests, and sub-zero highland mist.
  * **`Electric`:** Storm-charged fusion with fulgurite-veined scales/feathers, static-lifted mane, and thunderhead sky-light.
  * **`Dark`:** Nocturnal shadow-blended fusion with matte obsidian hide, silent predatory poise, and stark glowing eyes.
  * **`Light`:** Radiant ivory-scaled and antique-gold-accented fusion bathed in piercing dawn shafts.
  * **`Air`:** Aerodynamic wind-adapted fusion with swept fin-or-feather silhouettes and swirling alpine gale currents.
  * **`Sand`:** Dry desert-adapted fusion with wind-scoured sandstone scales, fused desert-glass edges, and swirling dune dust.

### `Hybrids_F6` — هجائن البحار والأعماق والبرمائيات *(الأصل: Shark-Kin, Crustacean & Deep Hybrids)*
* **المعالجة:** ✅ Keep & Refine (الحفاظ والتنقيح)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=9` | `AB_Stance=1` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #488, #593, #719, #960, #1023, #1134, #1213, #1344, #1389
  * `AB_Stance IDs`: #810 | `Evolving IDs`: #741
* **`family_identity`:** Deep-Sea Hybrids, Tritons & Dark Merfolk — abyssal manta-winged hunters, tritons, and shell-armored sea-wardens
* **`morphological_invariants`:** Benchmarked to Golden Reference #488: cohesive marine-humanoid fusion with iridescent gills, membrane wing-fins, or sculpted shell-plates
* **`allowed_variations`:** Volcanic/abyssal manta-hybrids, pearl-scaled triton lancers, nautilus-armored tide-wardens, dark bioluminescent sirens
* **`forbidden_forms`:** Shark-headed warriors, cartoon mermaids, or goofy frog-men
* **`coherence_rule`:** Organic deep-sea evolutionary elegance — zero shark-head kitbashing.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Seamless dark-fantasy fusion clad in heat-blackened scales/hide with dry glowing thermal seams and furnace-forged craft.
  * **`Water`:** Organic amphibious/marine fusion with iridescent gills, fin-membranes, drenched salt-weathered plates, and dark coastal surf.
  * **`Nature`:** Organic woodland fusion with living bark-plates, moss-blended hide/plumage, and thorn-edged natural weaponry.
  * **`Earth`:** Heavy mineral-scaled fusion with granite-hard natural plates, raw ore accents, and immovable seismic stance.
  * **`Ice`:** Frost-adapted fusion with pale rime-coated hide, translucent ice-crystal crests, and sub-zero highland mist.
  * **`Electric`:** Storm-charged fusion with fulgurite-veined scales/feathers, static-lifted mane, and thunderhead sky-light.
  * **`Dark`:** Nocturnal shadow-blended fusion with matte obsidian hide, silent predatory poise, and stark glowing eyes.
  * **`Light`:** Radiant ivory-scaled and antique-gold-accented fusion bathed in piercing dawn shafts.
  * **`Air`:** Aerodynamic wind-adapted fusion with swept fin-or-feather silhouettes and swirling alpine gale currents.
  * **`Sand`:** Dry desert-adapted fusion with wind-scoured sandstone scales, fused desert-glass edges, and swirling dune dust.

### `Hybrids_F7` — هجائن العناكب والعقارب والحشرات *(الأصل: Arachne, Scorpion-Taurs & Insectoid Hybrids)*
* **المعالجة:** ✅ Keep & Refine (الحفاظ والتنقيح)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=10` | `AB_Stance=0` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #496, #629, #752, #833, #964, #984, #1136, #1242, #1310, #1408
  * `AB_Stance IDs`: — | `Evolving IDs`: #1156
* **`family_identity`:** Arachne & Scorpion-Taurs — chilling upper-warrior, lower-arachnid/scorpion chitinous hybrids
* **`morphological_invariants`:** Seamless anatomical fusion of armored dark-fantasy upper torso with an eight-legged arachnid or armored scorpion lower body
* **`allowed_variations`:** Scorpion-taur pincer-champions, silk-weaving arachne hunters, chitin-plated mantis-warriors
* **`forbidden_forms`:** D&D Drider direct copies or awkward disconnected waist seams
* **`coherence_rule`:** Chitin plating rises naturally up the ribs and shoulders so both halves feel organically unified.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Seamless dark-fantasy fusion clad in heat-blackened scales/hide with dry glowing thermal seams and furnace-forged craft.
  * **`Water`:** Organic amphibious/marine fusion with iridescent gills, fin-membranes, drenched salt-weathered plates, and dark coastal surf.
  * **`Nature`:** Organic woodland fusion with living bark-plates, moss-blended hide/plumage, and thorn-edged natural weaponry.
  * **`Earth`:** Heavy mineral-scaled fusion with granite-hard natural plates, raw ore accents, and immovable seismic stance.
  * **`Ice`:** Frost-adapted fusion with pale rime-coated hide, translucent ice-crystal crests, and sub-zero highland mist.
  * **`Electric`:** Storm-charged fusion with fulgurite-veined scales/feathers, static-lifted mane, and thunderhead sky-light.
  * **`Dark`:** Nocturnal shadow-blended fusion with matte obsidian hide, silent predatory poise, and stark glowing eyes.
  * **`Light`:** Radiant ivory-scaled and antique-gold-accented fusion bathed in piercing dawn shafts.
  * **`Air`:** Aerodynamic wind-adapted fusion with swept fin-or-feather silhouettes and swirling alpine gale currents.
  * **`Sand`:** Dry desert-adapted fusion with wind-scoured sandstone scales, fused desert-glass edges, and swirling dune dust.

### `Hybrids_F8` — الهجائن العليا والوحوش ثلاثية الدمج *(الأصل: Apex Tri-Hybrids & Arcane Chimeras)*
* **المعالجة:** ⚠️ Purify & Upgrade (تنقية وتطوير)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=8` | `AB_Stance=2` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #522, #662, #760, #955, #1041, #1167, #1314, #1437
  * `AB_Stance IDs`: #862, #1261 | `Evolving IDs`: #1423
* **`family_identity`:** Triune Mythic Chimeras — apex dark-fantasy tri-nature sovereigns uniting dragon, lion, and scorpion/serpent lineage
* **`morphological_invariants`:** Grand apex mythic silhouette combining three harmonious classical monster traits (e.g., draconic wings + leonine power + venomous tail)
* **`allowed_variations`:** Winged apex tri-chimeras, crystalline-plated arcane sovereigns, horned tri-beast cataclysms
* **`forbidden_forms`:** Random chaotic Franken-mashups (boar+shark+mantis) that break visual readability
* **`coherence_rule`:** Grandeur through disciplined mythic harmony, never noisy limb clutter.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Seamless dark-fantasy fusion clad in heat-blackened scales/hide with dry glowing thermal seams and furnace-forged craft.
  * **`Water`:** Organic amphibious/marine fusion with iridescent gills, fin-membranes, drenched salt-weathered plates, and dark coastal surf.
  * **`Nature`:** Organic woodland fusion with living bark-plates, moss-blended hide/plumage, and thorn-edged natural weaponry.
  * **`Earth`:** Heavy mineral-scaled fusion with granite-hard natural plates, raw ore accents, and immovable seismic stance.
  * **`Ice`:** Frost-adapted fusion with pale rime-coated hide, translucent ice-crystal crests, and sub-zero highland mist.
  * **`Electric`:** Storm-charged fusion with fulgurite-veined scales/feathers, static-lifted mane, and thunderhead sky-light.
  * **`Dark`:** Nocturnal shadow-blended fusion with matte obsidian hide, silent predatory poise, and stark glowing eyes.
  * **`Light`:** Radiant ivory-scaled and antique-gold-accented fusion bathed in piercing dawn shafts.
  * **`Air`:** Aerodynamic wind-adapted fusion with swept fin-or-feather silhouettes and swirling alpine gale currents.
  * **`Sand`:** Dry desert-adapted fusion with wind-scoured sandstone scales, fused desert-glass edges, and swirling dune dust.

## 10. عشيرة `Abyssals` (`8` فصائل)

### `Abyssals_F1` — تنانين الهاوية والليفاياثان السحيق *(الأصل: Abyssal Dragons & Deep Leviathans)*
* **المعالجة:** ✅ Keep & Refine (الحفاظ والتنقيح)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=8` | `AB_Stance=2` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #512, #636, #762, #868, #873, #1064, #1160, #1227
  * `AB_Stance IDs`: #1340, #1467 | `Evolving IDs`: #1482
* **`family_identity`:** Abyssal Dragons & Deep Leviathans — alien void-scale chasm-dragons and multi-eyed dimensional leviathans
* **`morphological_invariants`:** Unsettling eldritch draconic silhouette with membrane fins, split void-fissures, or asymmetrical sensory ridges (distinct from Beasts #8 and Celestials #4)
* **`allowed_variations`:** Tentacle-mawed void-dragons, rib-split rift-wyrms, six-winged singularity wyverns
* **`forbidden_forms`:** Standard medieval red/green dragons or Eastern noodle dragons
* **`coherence_rule`:** Unmistakably alien cosmic biology in a majestic dragon/leviathan frame.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Vitrified obsidian-glass void-matter cracked with dry blinding white-gold thermal distortion and ash-rift geometry.
  * **`Water`:** Abyssal crushing-depth translucent membranes, bioluminescent rift-organs, and eerie deep-trench hydraulic distortion.
  * **`Nature`:** Alien parasitic cosmic spores and impossible crystalline root-filaments erupting from dark void-flesh or fractured glass.
  * **`Earth`:** Levitating fractured obsidian-and-basalt monolith geometry bound by unseen non-Euclidean gravity.
  * **`Ice`:** Absolute-zero fractured prism-ice geometry refracting cold starless void-light through razor crystalline shards.
  * **`Electric`:** Ionized plasma-veined dimensional tears hovering amid magnetized floating rock fragments and ozone arcs.
  * **`Dark`:** Pure light-swallowing singularity silhouette framed by stark pale rift-slits and drifting starless ash (zero cartoon purple).
  * **`Light`:** Fractured dimensional mirrors refracting harsh, blinding, mathematically impossible white-gold beams.
  * **`Air`:** Weightless hollow spatial vortices warping storm clouds and wind-streams into eerie concentric ripples.
  * **`Sand`:** Dry collapsing sand-vortex geometry and fused dark desert-glass shards suspended in an impossible desert mirage (zero ocean).

### `Abyssals_F2` — وحوش المجسّات والأخطبوطات الكونية *(الأصل: Tentacled Deep Horrors & Kraken-Kin)*
* **المعالجة:** ✅ Keep & Refine (الحفاظ والتنقيح)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=9` | `AB_Stance=1` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #499, #596, #738, #864, #900, #1109, #1233, #1324, #1384
  * `AB_Stance IDs`: #1036 | `Evolving IDs`: #1486
* **`family_identity`:** Tentacled Deep Horrors & Cosmic Krakens — monumental cephalopod void-leviathans and spiral-shelled rift-horrors
* **`morphological_invariants`:** Coiling barbed tendrils, beaked alien mantle, or translucent bell-canopy radiating deep cosmic dread
* **`allowed_variations`:** Cosmic krakens, eldritch nautilus-horrors, void-medusa entities, trench siphon-leviathans
* **`forbidden_forms`:** Cartoonish bright pink octopuses or Mind-Flayer humanoids
* **`coherence_rule`:** Fluid, terrifying abyssal geometry with crisp silhouette separation.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Vitrified obsidian-glass void-matter cracked with dry blinding white-gold thermal distortion and ash-rift geometry.
  * **`Water`:** Abyssal crushing-depth translucent membranes, bioluminescent rift-organs, and eerie deep-trench hydraulic distortion.
  * **`Nature`:** Alien parasitic cosmic spores and impossible crystalline root-filaments erupting from dark void-flesh or fractured glass.
  * **`Earth`:** Levitating fractured obsidian-and-basalt monolith geometry bound by unseen non-Euclidean gravity.
  * **`Ice`:** Absolute-zero fractured prism-ice geometry refracting cold starless void-light through razor crystalline shards.
  * **`Electric`:** Ionized plasma-veined dimensional tears hovering amid magnetized floating rock fragments and ozone arcs.
  * **`Dark`:** Pure light-swallowing singularity silhouette framed by stark pale rift-slits and drifting starless ash (zero cartoon purple).
  * **`Light`:** Fractured dimensional mirrors refracting harsh, blinding, mathematically impossible white-gold beams.
  * **`Air`:** Weightless hollow spatial vortices warping storm clouds and wind-streams into eerie concentric ripples.
  * **`Sand`:** Dry collapsing sand-vortex geometry and fused dark desert-glass shards suspended in an impossible desert mirage (zero ocean).

### `Abyssals_F3` — الأجرام المحدّقة وهالات العيون الكونية *(الأصل: Ocular Relics & Astral Gaze-Spheres)*
* **المعالجة:** ✅ Keep & Refine (الحفاظ والتنقيح)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=9` | `AB_Stance=1` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #557, #582, #687, #859, #912, #1011, #1127, #1219, #1383
  * `AB_Stance IDs`: #1276 | `Evolving IDs`: #1496
* **`family_identity`:** Ocular Relics & Astral Gaze-Spheres — levitating concentric-ringed monoliths and faceted crystal eye-entities
* **`morphological_invariants`:** Floating stone, obsidian, or fractured-mirror geometric rings/prisms framing an alien cosmic ocular core (ZERO fleshy eyestalks)
* **`allowed_variations`:** Concentric astrolabe eye-relics, faceted crystal prism-spheres, split-obelisk gaze-sentinels
* **`forbidden_forms`:** D&D Beholder floating flesh-balls with eye-stalks or hanging chains
* **`coherence_rule`:** Sacred-yet-terrifying alien relic geometry — cold, silent, and unforgettable.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Vitrified obsidian-glass void-matter cracked with dry blinding white-gold thermal distortion and ash-rift geometry.
  * **`Water`:** Abyssal crushing-depth translucent membranes, bioluminescent rift-organs, and eerie deep-trench hydraulic distortion.
  * **`Nature`:** Alien parasitic cosmic spores and impossible crystalline root-filaments erupting from dark void-flesh or fractured glass.
  * **`Earth`:** Levitating fractured obsidian-and-basalt monolith geometry bound by unseen non-Euclidean gravity.
  * **`Ice`:** Absolute-zero fractured prism-ice geometry refracting cold starless void-light through razor crystalline shards.
  * **`Electric`:** Ionized plasma-veined dimensional tears hovering amid magnetized floating rock fragments and ozone arcs.
  * **`Dark`:** Pure light-swallowing singularity silhouette framed by stark pale rift-slits and drifting starless ash (zero cartoon purple).
  * **`Light`:** Fractured dimensional mirrors refracting harsh, blinding, mathematically impossible white-gold beams.
  * **`Air`:** Weightless hollow spatial vortices warping storm clouds and wind-streams into eerie concentric ripples.
  * **`Sand`:** Dry collapsing sand-vortex geometry and fused dark desert-glass shards suspended in an impossible desert mirage (zero ocean).

### `Abyssals_F4` — كهنة الهمس السحيق وملتهمو العقول *(الأصل: Void Whisperers & Psychic Wraiths)*
* **المعالجة:** ✅ Keep & Refine (الحفاظ والتنقيح)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=10` | `AB_Stance=0` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #533, #607, #734, #809, #906, #971, #1152, #1243, #1296, #1404
  * `AB_Stance IDs`: — | `Evolving IDs`: #653
* **`family_identity`:** Void Whisperers & Psychic Wraiths — faceless veiled rift-hierophants and echoing mental-siphon apparitions
* **`morphological_invariants`:** Tall hovering shrouded silhouette with split mirror-mask, hollow echoing hood, or orbiting psychic shards (ZERO octopus-tentacle faces)
* **`allowed_variations`:** Split-mask rift-priests, floating-shard psychic inquisitors, oblivion-cantors
* **`forbidden_forms`:** D&D Mind-Flayer/Illithid squid-faces or human wizard hats
* **`coherence_rule`:** Eerie silent psychic authority through faceless cosmic drapery and geometric shards.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Vitrified obsidian-glass void-matter cracked with dry blinding white-gold thermal distortion and ash-rift geometry.
  * **`Water`:** Abyssal crushing-depth translucent membranes, bioluminescent rift-organs, and eerie deep-trench hydraulic distortion.
  * **`Nature`:** Alien parasitic cosmic spores and impossible crystalline root-filaments erupting from dark void-flesh or fractured glass.
  * **`Earth`:** Levitating fractured obsidian-and-basalt monolith geometry bound by unseen non-Euclidean gravity.
  * **`Ice`:** Absolute-zero fractured prism-ice geometry refracting cold starless void-light through razor crystalline shards.
  * **`Electric`:** Ionized plasma-veined dimensional tears hovering amid magnetized floating rock fragments and ozone arcs.
  * **`Dark`:** Pure light-swallowing singularity silhouette framed by stark pale rift-slits and drifting starless ash (zero cartoon purple).
  * **`Light`:** Fractured dimensional mirrors refracting harsh, blinding, mathematically impossible white-gold beams.
  * **`Air`:** Weightless hollow spatial vortices warping storm clouds and wind-streams into eerie concentric ripples.
  * **`Sand`:** Dry collapsing sand-vortex geometry and fused dark desert-glass shards suspended in an impossible desert mirage (zero ocean).

### `Abyssals_F5` — المتحوّلون والهلاميات المفترسة *(الأصل: Shapeshifters & Predatory Ooze-Beasts)*
* **المعالجة:** ✅ Keep & Refine (الحفاظ والتنقيح)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=9` | `AB_Stance=1` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #476, #657, #718, #788, #899, #1098, #1178, #1279, #1398
  * `AB_Stance IDs`: #999 | `Evolving IDs`: #841
* **`family_identity`:** Shapeshifters & Predatory Ooze-Beasts — quicksilver-faceted, obsidian-viscous, and multi-mawed amorphous horrors
* **`morphological_invariants`:** Benchmarked to Golden Reference #476: metallic quicksilver, fractured obsidian-tar, or translucent shard-suspended shifting predatory mass
* **`allowed_variations`:** Quicksilver-faceted multi-maw predators, crystallizing mercury-slimes, bone-suspended void-oozes
* **`forbidden_forms`:** Cute green RPG slime blobs or shapeless muddy puddles
* **`coherence_rule`:** Razor-sharp terrifying predatory tension inside a shifting fluid-or-metallic anatomy.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Vitrified obsidian-glass void-matter cracked with dry blinding white-gold thermal distortion and ash-rift geometry.
  * **`Water`:** Abyssal crushing-depth translucent membranes, bioluminescent rift-organs, and eerie deep-trench hydraulic distortion.
  * **`Nature`:** Alien parasitic cosmic spores and impossible crystalline root-filaments erupting from dark void-flesh or fractured glass.
  * **`Earth`:** Levitating fractured obsidian-and-basalt monolith geometry bound by unseen non-Euclidean gravity.
  * **`Ice`:** Absolute-zero fractured prism-ice geometry refracting cold starless void-light through razor crystalline shards.
  * **`Electric`:** Ionized plasma-veined dimensional tears hovering amid magnetized floating rock fragments and ozone arcs.
  * **`Dark`:** Pure light-swallowing singularity silhouette framed by stark pale rift-slits and drifting starless ash (zero cartoon purple).
  * **`Light`:** Fractured dimensional mirrors refracting harsh, blinding, mathematically impossible white-gold beams.
  * **`Air`:** Weightless hollow spatial vortices warping storm clouds and wind-streams into eerie concentric ripples.
  * **`Sand`:** Dry collapsing sand-vortex geometry and fused dark desert-glass shards suspended in an impossible desert mirage (zero ocean).

### `Abyssals_F6` — ممسوخو الصدع وصيادو الفراغ *(الأصل: Void Stalkers & Rift Walkers)*
* **المعالجة:** ✅ Keep & Refine (الحفاظ والتنقيح)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=10` | `AB_Stance=0` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #567, #585, #671, #776, #915, #976, #1072, #1206, #1318, #1391
  * `AB_Stance IDs`: — | `Evolving IDs`: #902
* **`family_identity`:** Void Stalkers & Rift Walkers — phase-shifting angular dimensional predators stepping out of spatial tears
* **`morphological_invariants`:** Sleek, jagged, asymmetrical alien hunter silhouette partially emerging from a dark spatial fracture
* **`allowed_variations`:** Multi-jointed chasm-stalkers, blade-limbed rift-striders, hornless phase-prowlers
* **`forbidden_forms`:** Sci-fi alien xenomorph copies or normal human assassins
* **`coherence_rule`:** Unnerving non-human joint angles and razor-sharp dimensional ambush silhouettes.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Vitrified obsidian-glass void-matter cracked with dry blinding white-gold thermal distortion and ash-rift geometry.
  * **`Water`:** Abyssal crushing-depth translucent membranes, bioluminescent rift-organs, and eerie deep-trench hydraulic distortion.
  * **`Nature`:** Alien parasitic cosmic spores and impossible crystalline root-filaments erupting from dark void-flesh or fractured glass.
  * **`Earth`:** Levitating fractured obsidian-and-basalt monolith geometry bound by unseen non-Euclidean gravity.
  * **`Ice`:** Absolute-zero fractured prism-ice geometry refracting cold starless void-light through razor crystalline shards.
  * **`Electric`:** Ionized plasma-veined dimensional tears hovering amid magnetized floating rock fragments and ozone arcs.
  * **`Dark`:** Pure light-swallowing singularity silhouette framed by stark pale rift-slits and drifting starless ash (zero cartoon purple).
  * **`Light`:** Fractured dimensional mirrors refracting harsh, blinding, mathematically impossible white-gold beams.
  * **`Air`:** Weightless hollow spatial vortices warping storm clouds and wind-streams into eerie concentric ripples.
  * **`Sand`:** Dry collapsing sand-vortex geometry and fused dark desert-glass shards suspended in an impossible desert mirage (zero ocean).

### `Abyssals_F7` — الطفيليات المظلمة والأجنحة الغشائية *(الأصل: Abyssal Parasites & Flesh-Winged Fiends)*
* **المعالجة:** ⚠️ Purify & Upgrade (تنقية وتطوير)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=9` | `AB_Stance=1` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #477, #625, #695, #819, #933, #987, #1107, #1197, #1386
  * `AB_Stance IDs`: #1278 | `Evolving IDs`: #721
* **`family_identity`:** Voidwing Predators — sleek membrane-winged dimensional sky-fiends with elongated alien talons and sensory crests
* **`morphological_invariants`:** Unfamiliar translucent or obsidian membrane-winged eldritch predator silhouette with elongated alien limbs and energy-siphoning crests
* **`allowed_variations`:** Four-winged starless rift-gliders, razor-tendril aerial void-stalkers, veil-winged essence-hunters
* **`forbidden_forms`:** Disgusting ticks, fleas, mosquitoes, bloated blood-mites, or household flies
* **`coherence_rule`:** Chilling alien elegance in flight — terrifying and otherworldly rather than gross.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Vitrified obsidian-glass void-matter cracked with dry blinding white-gold thermal distortion and ash-rift geometry.
  * **`Water`:** Abyssal crushing-depth translucent membranes, bioluminescent rift-organs, and eerie deep-trench hydraulic distortion.
  * **`Nature`:** Alien parasitic cosmic spores and impossible crystalline root-filaments erupting from dark void-flesh or fractured glass.
  * **`Earth`:** Levitating fractured obsidian-and-basalt monolith geometry bound by unseen non-Euclidean gravity.
  * **`Ice`:** Absolute-zero fractured prism-ice geometry refracting cold starless void-light through razor crystalline shards.
  * **`Electric`:** Ionized plasma-veined dimensional tears hovering amid magnetized floating rock fragments and ozone arcs.
  * **`Dark`:** Pure light-swallowing singularity silhouette framed by stark pale rift-slits and drifting starless ash (zero cartoon purple).
  * **`Light`:** Fractured dimensional mirrors refracting harsh, blinding, mathematically impossible white-gold beams.
  * **`Air`:** Weightless hollow spatial vortices warping storm clouds and wind-streams into eerie concentric ripples.
  * **`Sand`:** Dry collapsing sand-vortex geometry and fused dark desert-glass shards suspended in an impossible desert mirage (zero ocean).

### `Abyssals_F8` — كيانات الهندسة المستحيلة والمرايا المكسورة *(الأصل: Fractured Rift & Mirror Entities)*
* **المعالجة:** ✅ Keep & Refine (الحفاظ والتنقيح)
* **الأعداد الفعلية من `cards_10000.json`:** `Regular=9` | `AB_Stance=1` | `Non-Evolving=10` | `Evolving=1`
  * `Regular IDs`: #504, #659, #753, #936, #1061, #1158, #1266, #1352, #1457
  * `AB_Stance IDs`: #812 | `Evolving IDs`: #1379
* **`family_identity`:** Fractured Rift & Mirror Entities — impossible-geometry beings of suspended shattered mirrors and folded obsidian planes
* **`morphological_invariants`:** Levitating kaleidoscopic silhouette composed of shattered dark mirror-shards, folded impossible planes, and refracted void-light
* **`allowed_variations`:** Shattered-mirror sentinels, tessellated crystal-rift sovereigns, nested-frame obsidian mirror-obelisks
* **`forbidden_forms`:** Smooth sci-fi holograms, neon cyberpunk grids, or generic human ghosts
* **`coherence_rule`:** Painterly dark-fantasy antique-mirror reflections — sharp, haunting, and utterly unique to Deck of Veils.
* **`element_adaptation` (العناصر العشرة):**
  * **`Fire`:** Vitrified obsidian-glass void-matter cracked with dry blinding white-gold thermal distortion and ash-rift geometry.
  * **`Water`:** Abyssal crushing-depth translucent membranes, bioluminescent rift-organs, and eerie deep-trench hydraulic distortion.
  * **`Nature`:** Alien parasitic cosmic spores and impossible crystalline root-filaments erupting from dark void-flesh or fractured glass.
  * **`Earth`:** Levitating fractured obsidian-and-basalt monolith geometry bound by unseen non-Euclidean gravity.
  * **`Ice`:** Absolute-zero fractured prism-ice geometry refracting cold starless void-light through razor crystalline shards.
  * **`Electric`:** Ionized plasma-veined dimensional tears hovering amid magnetized floating rock fragments and ozone arcs.
  * **`Dark`:** Pure light-swallowing singularity silhouette framed by stark pale rift-slits and drifting starless ash (zero cartoon purple).
  * **`Light`:** Fractured dimensional mirrors refracting harsh, blinding, mathematically impossible white-gold beams.
  * **`Air`:** Weightless hollow spatial vortices warping storm clouds and wind-streams into eerie concentric ripples.
  * **`Sand`:** Dry collapsing sand-vortex geometry and fused dark desert-glass shards suspended in an impossible desert mirage (zero ocean).
