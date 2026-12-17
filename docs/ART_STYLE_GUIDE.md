# 🎨 دليل الهوية الفنية البصرية لتوليد صور الكروت (Art Style Guide — V3 Clean Constitution)

> **مبدأ الفصل الصارم (Architecture Separation — إلزامي):**
> * **هذا الملف (`ART_STYLE_GUIDE.md`) يحكم "كيف يُرسم الكارت؟"** فقط: الأسلوب الفني، الجودة، المقاسات، نقاء العناصر، الممنوعات، وشروط الوجوه والتشريح.
> * **ملف [بطاقات اللعبه.xlsx](./بطاقات اللعبه.xlsx) (و[التصنيف الشامل.xlsx](./التصنيف الشامل.xlsx)) يحكم "ماذا يُرسم وكم عدده؟"** حصراً: أعداد كل نوع مخلوق، وتوزيع العناصر والعشائر والأساليب والـ Tiers.
> * **يُمنع وضع أي حصص أو أرقام توزيع ثابتة لعنصر معين (مثل نسب الماء أو أمثلة بطاقات بعينها) داخل هذا الدليل** حتى لا تتعارض قواعد الأسلوب مع خطة توزيع الرسومات أثناء توليد البرومبتات.

---

## 📐 1. المقاسات والأبعاد الإلزامية (Strict Resolution & Aspect Ratio)
* **الوحوش (`Monsters`) والحواجز (`Barriers`) والعهود (`Covenants`):** عمودية بالكامل بنسبة **`3:4` Portrait** (`896x1200` أو `1792x2400` بكسل، الارتفاع أكبر دائماً من العرض `w < h`). **يُمنع منعاً باتاً** أي مقاس أفقي عريض (`16:9` أو `4:3` أفقي أو مربع).
* **التعويذات (`Spells`):** تُولد عمودية **`3:4` Portrait** ثم تُعالج تلقائياً إلى **`750x1068` RGBA PNG** بحواف ناعمة لورق البردي.
* **تمائم القادة (`Leaders`):** مربع **`1024x1024` (`1:1`) PNG**.
* **البيئات (`Environments`):** عريضة **`16:9`** (مكتملة مع فيديوهات اللوب الخاصة بها).

---

## 🏛️ 2. الهوية الفنية العامة وثبات الجودة عبر التايرات (Art Direction & Tier Scale)
* **الأسلوب الأساسي الثابت:** لوحة فنية زيتية وإكريليك واقعية كلاسيكية داكنة تحاكي العصر الذهبي لألعاب الخيال للحاسوب الشخصي (Late-90s & Early-2000s PC Fantasy Oil Painting) — المرجع البصري: **Astral Masters / Spectromancer / Heroes of Might and Magic III / Classic 1999 MTG Art**.
* **ثبات جودة الرسم بين الـ Tiers (`T1–T7`):** جميع البطاقات تُنفّذ بنفس المستوى الفني العالي في الرسم الزيتي والإضاءة والملمس والتشريح. **الـ Tier لا يغيّر دقة الرسم، بل يرفع فخامة الفكرة والهيبة والتعقيد فقط:**
  - **Tier 1:** كائن مبتدئ واضح، عتاد أولي، فكرة بصرية واحدة نظيفة دون زينة ملكية أو هالة ضخمة.
  - **Tier 2:** متخصص ميداني، عتاد عملي أو سمة تشريحية/سحرية أوضح.
  - **Tier 3:** مقاتل ناضج أو مفترس متمرس، حركة أقوى وهوية قتالية مميزة.
  - **Tier 4:** نخبة ذات تصميم مركّب ومواد متقنة وتكوين درامي واضح.
  - **Tier 5:** بطل نادر أو مفترس مهيمن بحضور قوي وسمات أسطورية واضحة.
  - **Tier 6:** كائن قديم أو سيادي أو أسطوري يتأثر المحيط بهيبته (دون إلزام أن يكون عملاقاً بالحجم).
  - **Tier 7:** شخصية أو مخلوق أيقوني لا يُنسى، أعلى فكرة بصرية وتكوين سينمائي استثنائي (قد يكون عملاقاً أو طيفاً أو ساحراً أو مغتالاً رشيقاً أو أسطورة أعماق — الحجم وحده لا يحدد القوة).

---

## 🧩 3. نظام الطبقات الست لتخطيط وتنويع الرسومات (6-Layer Planning System)
عند توليد أي برومبت من الشيت، تُحدَّد هوية الكارت عبر **6 طبقات منظّمة داخل الشيت وسكربت التوليد فقط** *(ولا تُطبع كنصوص تاغات داخل الصورة أبداً)*:
1. **العائلة البصرية (`Visual Family`):** الفئة الرئيسية المختارة من [بطاقات اللعبه.xlsx](./بطاقات اللعبه.xlsx).
2. **النوع الفرعي (`Sub-Archetype / Species`):** النوع المحدد داخل العائلة لضمان عدم تكرار شكل واحد (يُدار عبر قوائم فرعية `Sub-Pools` متوازنة).
3. **هوية الشخصية (`Character Identity`):** للكائنات العاقلة فقط (أميرة بالغة، ملك/ملكة، قائد، صياد، حداد، كاهن/كاهنة، مخادع...)، بينما الكائنات البرية تبقى مفترسات أصيلة.
4. **شكل الجسم (`Body Silhouette`):** تدوير متنوع بين (ثنائي الأرجل، رباعي، أفعواني، مجنّح، متعدد الأطراف، بحري/برمائي، طيفي، كتلة صخرية/عنصرية، بناء جامد).
5. **التكوين الفني والكاميرا (`Art Composition & Framing`):** تدوير إجباري بين **8–10+ زوايا ولقطات** (`لقطة سفلية مهيبة، كمين علوي مائل، بورتريه حركي نصفي 3/4، اندفاع جانبي قطري، انبثاق من الأرض/الماء، ترصّد من حافة جرف، مشهد طقوسي/حرفي من فوق الكتف`) — وممنوع تكرار وقفات الاستوديو الأمامية المتصلبة.
6. **العنصر والـ Tier (`Element & Tier`):** يحددان البيئة المصغرة (`8+ Micro-Biomes` لكل عنصر)، والإضاءة، ومستوى الهيبة.

---

## 🐉 4. قواعد تصميم بطاقات الوحوش والحواجز (Monsters & Barriers Rules)

### 👑 أ. قاعدة العمر والوجوه والأميرات البالغات (STRICT NO CHILDREN & Adult Princesses Rule — إلزامي)
* **ممنوع الأطفال والمراهقون منعاً باتاً (`STRICTLY NO Children / Kids / Young Teens`):** يُمنع رسم أي طفل أو فتى أو مراهق في أي بطاقة من بطاقات اللعبة على الإطلاق. جميع الشخصيات شبه البشرية يجب أن تكون **بالغة وناضجة تماماً (`Mature Adult`)**.
* **القاعدة العامة للوجوه (الغموض غير البشري):** لعموم المحاربين والسحرة والأقزام والفرسان والملائكة، يُمنع رسم وجوه بشرية عادية/حديثة؛ يجب استخدام **خوذات مغلقة، أقنعة معدنية أو خزفية غامضة، قلنسوات مظلمة بعيون متوهجة بلا بؤبؤ، أو ملامح وبشرة عنصرية غير بشرية**.
* **الاستثناء الصريح — الأميرات والملكات البالغات الجميلات (`Graceful Adult Fantasy Princesses`):** يُسمح ضمن الحصة المحددة في شيت التخطيط برسم **أميرات وملكات فانتازيا بالغات وجميلات الملامح** (من الإلف، الميرفلك، السماويات، أو الساحرات والنبيلات) بملامح جميلة كلاسيكية مرسومة بالزيت تتناسب مع عالم الفانتازيا المظلمة (ببشرة وعينين مضيئتين أو تفاصيل ملكية عنصرية، وبلا أي طابع أنيمي أو عصري وبلا مظهر طفولي مطلقاً).

### 🦴 ب. التشريح الفانتازي والتحويل الإبداعي (Fantasy-Transformed Anatomy)
* **الإلهام الحيواني/الطبيعي بشرط التحويل الفانتازي:** يُسمح بالإلهام التشريحي من أي حيوان أو طائر أو زاحف أو برمائي أو حشرة أو رخوي أو كائن بحري أو نبات/فطر مفترس، **بشرط تحويله فعلياً إلى كائن فانتازي أصيل** عبر صفائح عظمية أو بلورية، قرون غير طبيعية، فكوك مزدوجة، خامات عنصرية، أو تشريح غامض شرس.
* **الممنوع:** نسخ حيوان عادي أو أليف كما يظهر في الطبيعة/حديقة الحيوان مع مجرد إضافة توهج لوني.

### 🛡️ ج. نقاء العشيرة والعنصر والحواجز والبطل الوحيد (Purity, Barriers & Focal Clarity)
* **نقاء العشيرة والعنصر وحماية النفي (`Ability Negation Guard`):**
  - السحرة (`Mages`) يرتدون أردية سحرية ويحملون عصياً أو صولجانات أو بلورات طاقة فقط (يُمنع تسليح السحرة بفؤوس أو دروع فرسان).
  - التأثيرات البصرية تتبع عنصر البطاقة حصراً (يُمنع تماماً ظهور لهب أحمر/برتقالي في كروت الماء، ويُمنع ظهور ماء أو جليد أو أمطار في كروت النار).
  - يجب استبعاد الكلمات المنفية في وصف المهارات (مثل `Immune to Freeze / Burn`) قبل توليد البرومبت حتى لا يتسلل عنصر معاكس للوحة.
* **الحواجز بدون هجوم (`ATK == 0` / `Barrier`):** تُرسم حصراً كـ **بناء أو حاجز طبيعي/معماري/سحري جامد 100%** بدون أي كائن حي أو وحش أو جندي أو غولم متحرك.
* **المدافعون ذوو الهجوم (`ATK > 0` / `Defender`):** يُرسمون كمقاتلين فاعلين بأسلحة أو قدرات مناسبة لعشيرتهم مع تجنب إخفائهم خلف تروس يدوية مكررة.
* **تطابق الدور مع الهيئة (`Role-Locked Silhouette`):** المغتال (`Assassin`) يكون رشيقاً خفيفاً متسللاً بلا دروع ثقيلة؛ والدعم (`Support`) يظهر في طقس تعزيز/راية/مبخرة/حماية أثرية.
* **البطل الوحيد والمشهد الحي (`Solo Focal Subject`):** يشغل الكائن الرئيسي **`75–80%`** من الكادر منفرداً في مشهد قصصي حي داخل بيئته. يُمنع رسم حشود أو وحوش ثانوية منافسة (وإن وُجد عنصر ثانوي لضرورة القصة القصوى فلا يتجاوز **`15%`** ويكون مموّهاً بالخلفية).
* **التنوع اللوني (`Color Diversity`):** استخدام لوحات ألوان زيتية غنية وجريئة ومتناغمة وكسر حصر كل عنصر بلون واحد مستهلك، مع الحفاظ على جفاف بيئة النار تماماً.

---

## 📜 5. قواعد بطاقات السحر والعهود والقادة (Spells, Covenants & Leaders)

### 🟤 أ. بطاقات السحر (`Spells` — `750x1068` Illuminated Grimoire + 10-Playstyle Scroll System)
* **المزيج المعتمد (القديم + الجديد — ثابت دون تغيير في نسبة الرموز):** رسم مخطوطات سحرية كلاسيكي بحبر الريشة والتظليل الدقيق (`dip-pen ink & crosshatched engraving`) غني بـ **الحروف الرونية الغامضة غير المقروءة والرموز السحرية والدوائر الهندسية الفلكية والهوامش الخيميائية** التي تؤطر مشهداً محورياً واضحاً (`65–72%` من الكادر) يعبّر مباشرةً عن اسم ووظيفة التعويذة (بلا تكرار بين البطاقات)، مع تدرج فخامة حسب الـ `Tier (1–7)`، وأطراف خارجية (`10–12%`) صافية تماماً **بلا أي هالة سوداء (`Zero Dark Vignette`)** للاندماج التلقائي داخل لفافة الأسلوب.
* **نظام الـ 10 لفّافات حسب الأسلوب (`card_scroll_spell_{playstyle}.png` — كود لون خلفية كل تصميم مطابق 100% للّفافة الفعلية + حبر عالي التباين + لونين توهج لكل أسلوب + تفريغ خلفية الورق لشفافية `alpha=0` للاندماج التام، وممنوع البنفسجي):**
  - **1. الشفاء (`Alpha` — `card_scroll_spell_alpha.png`):** لون خلفية التصميم `#E7E0C4` (عاجي-زمردي فاتح) | حبر برونزي داكن | توهج **أخضر زمردي + ذهبي دافئ**.
  - **2. حصار الموارد (`Sparta` — `card_scroll_spell_sparta.png`):** لون خلفية التصميم `#C4C5BB` (رمادي فولاذي فاتح) | حبر نيلي فحمي داكن | توهج **أزرق فولاذي + فضي بارد**.
  - **3. الحرق المباشر (`Pyro` — `card_scroll_spell_pyro.png`):** لون خلفية التصميم **`#332F28`** (أسود فحمي دافئ) | حبر **عاجي دافئ / نحاسي فاتح بارز** *(ممنوع الحبر الأسود المعتم على الورق الأسود)* | توهج **أحمر قرمزي + أصفر جمر**.
  - **4. السم والنزيف (`Viper` — `card_scroll_spell_viper.png`):** لون خلفية التصميم **`#676244`** (زيتوني عتيق داكن) | حبر ثنائي التباين (بني-أسود + عاجي فاتح) | توهج **أخضر مستنقعي سام + عنابي دموي** *(ممنوع الوردي والزهور)*.
  - **5. الدفاع والحصن (`Bastion` — `card_scroll_spell_bastion.png`):** لون خلفية التصميم `#F2EAD5` (عاجي دافئ) | حبر برونزي داكن | توهج **برونزي ذهبي + أزرق ياقوتي**.
  - **6. النسخ والسرقة (`Mirage` — `card_scroll_spell_mirage.png`):** لون خلفية التصميم `#DDDED8` (فضي-عاجي بارد) | حبر فحمي داكن | توهج **فضي قمري + أبيض لؤلؤي ضبابي** *(ممنوع البنفسجي)*.
  - **7. القطيع والتكاثر (`Hive` — `card_scroll_spell_hive.png`):** لون خلفية التصميم `#E8CD97` (بردي عسلي دافئ) | حبر بني نحاسي داكن | توهج **كهرماني عسلي + نحاسي دافئ**.
  - **8. المقبرة والبعث (`Reaper` — `card_scroll_spell_reaper.png`):** لون خلفية التصميم **`#222322`** (أسود أردوازي جنائزي بارد) | حبر **رمادي عظمي / فضي فاتح بارز** *(ممنوع الحبر الأسود المعتم على الورق الأسود)* | توهج **فيروزي شبحي + أبيض عظمي** *(ممنوع البنفسجي)*.
  - **9. دعم المهارات (`Tactician` — `card_scroll_spell_tactician.png`):** لون خلفية التصميم `#E7D7B6` (عاجي ملكي عتيق) | حبر كحلي-بني داكن | توهج **ذهبي حربي + أزرق كحلي**.
  - **10. مطر السحر (`Arcane` — `card_scroll_spell_arcane.png`):** لون خلفية التصميم `#CDD7DB` (سماوي-فضي باهت) | حبر نيلي داكن | توهج **أزرق سماوي كهربائي + فضي ثلجي** *(ممنوع البنفسجي)*.
* **رموز غير مقروءة فقط:** يُمنع تماماً أي حروف إنجليزية/عربية/لاتينية مقروءة أو أرقام أو رموز فرعونية/واقعية، ويُمنع رسم إطار أو لفافة داخل صورة السحر نفسها.

### ⚖️ ب. بطاقات العهود والقيود (`Covenants` — `3:4 Portrait`)
* **تنوع مظهر القيد (`Binding Variety`):** تنويع رمز القيد وتكوينه وزاويته عبر الأنماط المعتمدة في [بطاقات اللعبه.xlsx](./بطاقات اللعبه.xlsx) (جنازير، حلقات ختم، أقفال، أقفاص، أشواك وجذور، ألواح رونية، بلورات، موازين، قيود جليدية، قيود ظلال، عقود مختومة) — **مع منع تكرار الحبل الأحمر ومنع تكرار نفس المذبح الحجري المتطابق في كل البطاقات**.

### 👑 ج. تمائم أرواح القادة (`Leaders` — `1024x1024` `1:1`)
* بورتريهات زيتية فخمة واضحة الملامح والهيبة داخل إطار التميمة الدائري، مع تنويع الأدوار البصرية لكل عشيرة (حاكم سيادي، قائد حربي، ساحر أعلى، كائن بدائي، كاهن/كاهنة، حكيم/صانع، مخادع) بحيث لا تتكرر نفس الشخصية بملابس مختلفة.

---

## 🚫 6. الممنوعات العامة الصارمة (Strict Global Exclusions)
يُمنع منعاً باتاً في جميع بطاقات اللعبة:
1. **لا أطفال أو مراهقين:** ممنوع رسم الأطفال أو الفتية أو المراهقين (`NO Children, NO Kids, NO Young Teens`).
2. **لا للكرتون والأنيمي والكوميكس والـ 3D البلاستيكي:** (`NO Cartoon, NO Disney/Pixar, NO Anime, NO Manga, NO Chibi, NO Comic black outlines, NO Cel-shading, NO glossy 3D CGI plastic render`).
3. **لا حداثة أو تكنولوجيا صناعية:** ممنوع قضبان القطار، عربات المناجم، المداخن، المصانع، أنابيب/صمامات البخار، التروس الصناعية، النظارات الستيمبانك، أو الملابس العصرية (`ZERO Modernity & ZERO Steampunk/Industrial Tech`).
4. **لا نصوص أو أرقام أو إطارات مرسومة:** (`NO Text, NO Letters, NO Numbers, NO Stats, NO Watermarks, NO Card Frames/Borders`) لضمان جاهزية الترجمة والتعريب الكامل عبر واجهة Unity.
5. **لا رموز فرعونية أو حضارات واقعية:** ممنوع تماماً الهيروغليفية، عين حورس، مفتاح الحياة، الأهرامات، أبو الهول، أو أي رموز دينية/وطنية/تاريخية واقعية (حتى عند رسم مومياوات محنّطة، تُرسم كـ **فانتازيا قديمة بلفائف كتان متآكلة وخواتم خيالية بلا أي طابع فرعوني**).

---

## 📋 7. القالب الإنجليزي النظيف المعتمد للبرومبتات (Clean Master Templates)

### 🦁 قالب الوحوش والحواجز (Monsters & Barriers)
```text
A classic vertical 3:4 portrait fantasy oil painting of [Concrete Subject Description matching Visual Family + Sub-Archetype + Body Silhouette + Character Identity/Mature Adult Princess if designated + Element & Tier Scale — NO raw spreadsheet tags printed].
Camera & Pose: [Distinct Camera Angle & Dynamic Lived-in Action Pose matching Role — rotate across 8-10+ angles, NO stiff front studio pose].
Setting & Action: Actively [Element-pure ability action with negated terms stripped] inside [Distinct Micro-Biome from 8+ element biomes]. [For 0-ATK Barrier: 100% inanimate architectural/natural/magical structure, ZERO creatures or living statues. For ATK > 0: tribe-appropriate weapon/sorcery without repetitive shields; Mages always in robes with staves/orbs].
Rendering & Color: Late-90s PC dark-fantasy masterwork oil painting (Astral Masters, HoMM III, classic 1999 MTG aesthetic), realistic 3D relief and tactile canvas brushstrokes, rich harmonious non-cliche palette, dramatic lighting.
Framing: STRICT Vertical 3:4 portrait (w < h, NO 16:9 landscape), single dominant focal subject filling 75-80% of canvas (no crowds; any rare lore secondary detail blurred and <=15%).
Exclusions: NO children, NO kids, NO young teens, NO untransformed plain zoo animals, NO modernity or steampunk/industrial tech (NO rails, chimneys, steam pipes, gears, goggles), NO cartoon, NO anime, NO comic outlines, NO glossy 3D plastic CGI, NO Pharaonic/hieroglyphic or real-world symbols, NO text, numbers, borders, or watermarks.
```

### 📜 قالب السحر (Spells — Illuminated Grimoire + 10-Playstyle Scroll Glow)
```text
An authentic late-90s dark-fantasy illuminated grimoire manuscript illustration (STRICT Vertical 3:4 portrait, w < h) drawn directly onto [Playstyle Background Hex matching its scroll: Alpha #E7E0C4 / Sparta #C4C5BB / Pyro #332F28 / Viper #676244 / Bastion #F2EAD5 / Mirage #DDDED8 / Hive #E8CD97 / Reaper #222322 / Tactician #E7D7B6 / Arcane #CDD7DB]: [Unique Concrete Visual Scene Directly Expressing the Card's Exact Name & Effect], [Rotating Rich Runic & Geometric Arcane Sigil Frame].
Scale & Craft: [Tier 1-7 Scale]. Executed in [Playstyle Ink: dark bronze/sepia/indigo on light scrolls; bright warm ivory/copper on dark Pyro scroll; bright bone-silver on dark Reaper scroll], enhanced with [Exact 2-Color Playstyle Luminous Glow: Alpha emerald+gold / Sparta steel-blue+silver / Pyro crimson+ember-yellow / Viper swamp-green+blood-crimson / Bastion bronze+sapphire / Mirage moon-silver+pearl / Hive honey-amber+copper / Reaper spectral-teal+bone-white / Tactician war-gold+navy / Arcane sky-blue+frost-silver — NO violet/purple].
Composition & Scroll Blending (MANDATORY): One bold, immediately readable central focal silhouette occupying 65-72% of the frame, richly enriched with abundant crisp ancient runic letters, glowing/inked arcane symbols, concentric geometric sigil rings, and classic grimoire marginalia; keep the outer 10-12% edges clean playstyle paper with ZERO dark outer vignette so it melts invisibly into the scroll frame.
Exclusions: NO dark outer vignette, NO card scroll/frame/border drawn inside, NO purple/violet, NO readable English/Arabic/Latin letters or numbers, NO cartoon, NO anime, NO glossy 3D CGI, NO Pharaonic/Egyptian or real-world emblems.
```
