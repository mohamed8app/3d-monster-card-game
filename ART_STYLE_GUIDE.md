# 🎨 دليل الهوية الفنية البصرية لتوليد صور الكروت (Art Style Guide)

هذا الدليل هو المرجع الإلزامي الثابت لـ **Gemini** وأي نموذج ذكاء اصطناعي أو مصمم لتوليد ورسم صور الكروت الخاصة بمشروع لعبة الكروت (`Deck Game`).  
**الهدف:** ضمان توحيد النمط الفني بدقة متناهية لجميع الكروت لتبدو كأنها رُسمت بريشة فنان أسطوري واحد من العصر الذهبي لألعاب الخيال الكلاسيكية، مع تنوع قصصي وبصري ثري بعيداً عن الرتابة.

---

## 🏛️ 1. المرجع الفني العام (Art Direction & Heritage)
* **الأسلوب الأساسي:** لوحة فنية زيتية وإكريليك واقعية كلاسيكية تحاكي فنون ألعاب الخيال للحاسوب الشخصي في أواخر التسعينيات وبداية الألفينات (Late-90s & Early-2000s PC Fantasy Game Oil Painting).
* **المراجع الفنية المحددة بدقة (Visual Benchmarks):**
  - فنون لعبة **Astral Masters** و **Spectromancer**.
  - لوحات وشاشات وحوش **Heroes of Might and Magic III** (HoMM3).
  - الفنون الكلاسيكية الأصلية لكروت **Magic: The Gathering (MTG)** الصادرة عام 1999 وما حولها.

---

## 🐉 2. تعليمات وقواعد تصميم بطاقات الوحوش (Monster Cards)

> **⚠️ مرجع منع التكرار الإلزامي:** قبل تصميم أي وحش جديد، يجب مراجعة وتحديث ملف سجل الوحوش [MONSTERS_ART_LOG.md](./MONSTERS_ART_LOG.md) لضمان عدم تكرار الوضعيات (Poses) أو البيئات أو لوحات الألوان بين الوحوش المتقاربة في العنصر أو الدور.

### 🛡️ أ. قاعدة بطاقات الحواجز والدفاع (Defensive & 0-ATK Barrier Rules) - إلزامي
* **بطاقات الحواجز بدون هجوم (`ATK == 0` / `Barrier`) — ممنوع رسمها كوحوش:** أي بطاقة دفاعية هجومها **0** ليست وحشاً ولا مخلوقاً؛ **يُمنع منعاً باتاً** رسمها على شكل وحش، كائن حي، غولم، تمثال متحرك، أو جندي إطلاقاً. يجب تصميمها حصراً كـ **بناء أو حاجز طبيعي/سحري جامد** (مثل: حاجز جليدي ضخم، جرف صخري منيع، سور قلعة محصّن، متراس بركاني، بوابة حجرية موصدة، أو جدار درع طاقي) بدون أي كائن حي.
* **بطاقات الدفاع ذات الهجوم (`ATK > 0` / `Defender`) — ممنوع الأسلحة الهجومية:** بطاقات الوحوش الدفاعية التي تملك هجوماً أكبر من 0 يمكن أن تكون كائنات حية، لكن **يُمنع منعاً باتاً** أن تظهر ممسكة بسيف، خنجر، رمح هجومي، أو أي سلاح اشتباك قتالي.
* **البدائل المعتمدة لـ `Defender` (`ATK > 0`):** يُرسم الكائن ممسكاً بترس ضخم (Tower Shield)، دروع حجرية/معدنية ثقيلة، عصا حراسة (Staff of Warding)، أو في وضعية ثبات دفاعي (Defensive Stance / Guarding Posture) كجدار صامد، أو تحيط به هالة حماية وحراسة.

### 🎭 ب. قاعدة الخيال والغموض ومنع تطابق حيوانات العالم الحقيقي (Original Fantasy Strangeness & Tier Scaling) - إلزامي
* **ممنوع عالم الحيوان الواقعي (NO Real-World Wildlife / Animal Lookalikes):** يُمنع منعاً باتاً رسم كروت الوحوش (`Beasts`, `Insects`, إلخ) كحيوانات حقيقية مألوفة من عالمنا الواقعي (مثل: أسد، ذئب، غرير، سلحفاة، خنفساء عادية، وشق، أو أيل عادي) بمجرد إضافة نار أو توهج عليها؛ يجب ألا تشبه اللوحة وثائقيات الحيوانات أبداً.
* **إحساس الألعاب والغموض والغرابة (Game-Ready Fantasy, Mystery & Uncanny Anatomy):** يجب أن يمتلك كل كائن **تشريحاً خيالياً أصيلاً ولمسة غموض وغرابة وشراسة** مستوحاة من ألعاب الخيال الكلاسيكية (`HoMM III` و`Astral Masters` و`1999 MTG`) — مثل: هجائن كيميرية غامضة، صفائح عظمية أو صخرية أو بلورية ملتحمة بالجلد، قرون متفرعة غير طبيعية، فكوك مزدوجة، عيون متعددة أو وجوه مقنّعة خالية من الملامح البشرية المعتادة، وأجنحة أو أطراف أثرية سحرية.
* **تدرج الشراسة والهيبة والغرابة حسب التاير (`Tier-Scaled Ferocity`):**
  - **Tier 1:** كائنات غامضة غريبة ومقنّعة أو مسوخ سحرية صغيرة مخيفة تثير التساؤل والفضول.
  - **Tier 2:** مفترسات ومحاربون متحورون أشد شراسة وحدّة بتصميم غير مألوف وعتاد سحري غريب.
  - **Tier 3:** وحوش وهجائن أسطورية شرسة وكيانات مهجّنة مرعبة ذات حضور قتالي قوي.
  - **Tier 4–7:** زعماء وكيانات ملحمية مرعبة وخارقة للطبيعة (تنانين وحشية، هيدرا، شياطين متعددة الأذرع/القرون، أمراء أطياف ملكية، وملائكة سماوية غريبة مهيبة).

* **ممنوع المظاهر الحديثة أو الصناعية (ZERO Modernity & Zero Industrial Tech — إلزامي):** يُمنع منعاً باتاً وجود أي مظهر من مظاهر العصر الحديث أو الثورة الصناعية داخل الرسومات؛ **ممنوع قضبان القطار أو عربات المناجم (NO minecart rails / railway tracks)، مداخن المصانع (NO factory chimneys)، الصمامات أو الأنابيب البخارية أو العدادات، النظارات الصناعية، التروس أو المعاطف الحديثة**. كل البيئات والأدوات يجب أن تنتمي حصرياً إلى **عالم الفانتازيا المظلمة القديم والعصور الوسطى** (كهوف طبيعية، صخور منحوتة، أنقاض أثرية، مواقد حجرية بدائية، معادن مطروقة يدوياً، قلاع عتيقة).

### 🌍 ج. كسر رتابة الوضعيات و"استوديو التصوير" (Life, Storytelling & Context)
* **ممنوع الوضعيات الثابتة الساذجة (NO Stiff Studio Photoshoot Poses):** لا تجعل كل الوحوش واقفة بمفردها تنظر للكاميرا كأنها في جلسة تصوير فوتوغرافي، ولا تجعل كل محارب يقف فقط في وضعية قتال مكررة.
* **إبراز دور ووظيفة الكائن في بيئته الطبيعية الحية (World-Building & Life Activity):**
  - محارب يؤدي عملاً في قريته، أو يرمم درعه قرب كوخ خشبي.
  - ساحر منشغل بتحضير خلطة سحرية في مختبره بين القوارير والمخطوطات.
  - شبح يقود فيلقاً من الأطياف الهائمة عبر ممر مظلم.
  - حداد عملاق يطرق معدناً ملتهباً، صياد يتربص بين الأدغال، كائن أسطوري يرعى بيوضه أو صغاره في عشه الجبلي، حارس يراقب الليل من شرفة قلعة متآكلة.
* **الخلفيات والتكوين:** الكائن ما زال هو بطل الكادر الرئيسي (يشغل مساحة بارزة ~70-80%)، ولكن المشهد يروي قصة بيئية وحياة حقيقية للكائن.

### 🎨 د. التميز والجرأة اللونية - كسر نمطية ألوان العناصر (Color Diversity)
* **تجنب الرتابة النمطية المعتادة لـ Gemini:** لا تحصر الوحوش في قوالب لونية مستهلكة (مثل جعل كل وحش نار أحمر وبني داكن فقط، وكل وحش ماء أزرق فقط، وكل وحش نور أصفر ساطع).
* **الإبحار بريشة فنان مبدع:** يجب استخدام تناغمات لونية غنية وغير متوقعة مع الحفاظ على الأسلوب الزيتي الكلاسيكي:
  - **عنصر النار (Fire):** لهب أزرق سماوي حارق، أحجار بركانية سوداء مع شقوق بنفسجية، رماد فضي وبياض ناصع في قلب الحرارة، لمعات نحاسية وذهبية عتيقة.
  - **عنصر الماء (Water):** تدرجات الزمرد والفيروز، أعماق بحرية مع دروع صدفية قزحية، لمسات فسفورية واقعية، رغوة شاحبة.
  - **عنصر النور (Light):** عاجي، برونزي متأكسد، سماء شفقية وردية أو زبرجدية، ضوء قمر فضي بارد، أو ألوان بلورية منشورية.
  - **عنصر الأرض والظلام والرياح:** طحالب خضراء عميقة، تراب كبريتي، غيوم بنفسجية رمادية، معادن صدئة تعكس البيئة.

---

## 📜 3. تعليمات وقواعد تصميم بطاقات السحر (Spell Cards)

تختلف بطاقات السحر تماماً عن بطاقات الوحوش؛ حيث يتم عرض رسمة السحر داخل فريم سكرول عتيق من ورق البردي القديم (`card_scroll_spell.png`):

### 🟤 أ. لوحة الألوان الإجبارية (Strict Antique Sepia & Black Monochrome)
* **ألوان محددة حصراً:** الرسمة تكون حصرياً بتدرجات **البني العتيق، الأسود الحبري، والفحم الداكن** (Antique Sepia, Charcoal, Deep Black Ink, and Aged Parchment Wash).
* **ممنوع الألوان الملونة والفاقعة:** ممنوع منعاً باتاً استخدام ألوان الطيف (لا أحمر، لا أزرق، لا أخضر، إلخ). اللوحة يجب أن تبدو كرسمة يد أثرية نادرة على مخطوطة من العصور الوسطى (Ancient Grimoire Manuscript Illustration).

### 🔮 ب. التعبير البصري عن وظيفة التعويذة وميكانيكيتها (Spell Function Imagery)
يجب أن يجسد الرسم جوهر ميكانيكا الكارت ووظيفته السحرية في اللعبة:
* **تعاويذ سحب الكروت (Card Draw / Library):** تتضمن الرسمة أوراقاً، كروتاً سحرية طافية متناثرة، أو صفحات مخطوطة تتطاير من كتاب سحر قديم.
* **تعاويذ إحياء الموتى والمقبرة (Resurrection / Graveyard):** تتضمن مقبرة حجرية عتيقة، شواهد قبور متصدعة، أو يداً/كائناً ينبثق من القبر المشقوق نحو الأعلى، مع خيوط طاقة حبرية داكنة.
* **تعاويذ التدمير والضرر (Destruction / Damage):** تصدع أرضي عميق، صاعقة حبرية تسحق هيكلاً، أو طاقة سحرية تمزق هدفاً.
* **تعاويذ التحكم والتثبيت (Stun / Freeze / Lock):** سلاسل سحرية حبرية، قيود رونية، أو قفص طاقي يحيط برمز.
* **دمج الرموز الرونية:** تدعيم الرسمة دائماً بتمائم، طلاسم غامضة، وحروف سحرية قديمة (Arcane Sigils, Occult Glyphs, Runes).

### 🗝️ ج. البديل عند التجريد أو تعذر التمثيل الحسي (Esoteric Sigil Fallback)
* إذا كانت التعويذة ذات تأثير مجرد يصعب رسمه حرفياً، يتم رسم **رمز سحري غريب، نادر، وبدائي (Rare Esoteric Arcane Sigil / Occult Geometry / Mystic Seal)** مرسوم بالحبر الأسود المتآكل والبني الداكن وكأنه ختم استحضار سحري من مخطوطة محرمة.

### 🌀 د. شرط التنوع ومنع تكرار الوحوش + الرموز الغريبة غير المفهومة (Visual Diversity & Cryptic Glyphs — إلزامي)
* **إبراز أثر التعويذة مباشرة:** يجب أن يعبّر الرسم عن **الأثر الفعلي للتعويذة** بوضوح فوري (حركة التأثير والنتيجة)، وتجنب الأشكال الجامدة العامة التي لا تدل على الميكانيكا (مثل الاكتفاء بكأس أو كرة طاقة عامة).
* **ممنوع تكرار الوحوش في بطاقات السحر (NO Repetitive Monster Imagery):** لتفادي النمط المكرر والحفاظ على فرق واضح بين كروت الوحوش وكروت السحر، **يُمنع إدخال وحوش أو كائنات حية في كل تعويذة**. يجب التنويع الإلزامي في بطاقات السحر بين:
  1. **الأختام والمخططات السحرية الغامضة:** دوائر هندسية محرمة، أسطرلابات، أختام حصن محطمة أو مُرمَّمة، ومخططات طاقية.
  2. **الأدوات والظواهر المجردة (بدون وحوش):** مخطوطات متطايرة، أختام دروع، سلاسل منكسرة، موجات حبرية، سيوف أو صواعق هندسية، قوارير وموازين أثرية.
  3. **المشاهد الرمزية الجزئية عند اللزوم فقط:** مثل يد سحرية تلمس ختماً أو تنبثق من حجر مشقوق، مع تجنب تكرارها في البطاقات المتتالية.
* **رموز وكتابات غريبة وغير مفهومة (Strange Incomprehensible Occult Glyphs):** تُطعَّم بطاقات السحر بطلاسم وكتابات غريبة وعشوائية غير مفهومة ولا قابلة للقراءة (Alien/Cryptic Esoteric Calligraphy & Non-Human Geometry على طراز المخطوطات السحرية المحرمة)، مع **منع أي حروف مقروءة (إنجليزية/عربية/لاتينية) أو رموز فرعونية أو واقعية**.

---

## 🚫 4. الممنوعات العامة الصارمة (Negative Prompt & Strict Exclusions)
يُمنع منعاً باتاً في جميع الكروت (وحوش وسحر):
* **لا للرسوم الكرتونية:** ممنوع الكرتون أو أسلوب بيكسار/ديزني (NO Cartoon, NO Disney/Pixar).
* **لا للأنيمي والمانجا:** ممنوع الرسم الياباني أو الـ Chibi (NO Anime, NO Manga).
* **لا لخطوط الكوميكس والتحديد الأسود:** ممنوع التحديد السميك بالخطوط السوداء أو التظليل المسطح (NO Comic Book, NO Cel-shading, NO Flat Vector, NO thick black ink outlines).
* **لا للمظهر البلاستيكي ثلاثي الأبعاد:** ممنوع رندر الـ 3D البلاستيكي اللامع أو الأسطح الرقمية الملساء (NO 3D CGI plastic render, NO airbrushed digital gradient).
* **لا لنصوص أو إحصائيات نهائياً (إلزامية دعم التعريب والترجمة - Localization Ready):** ممنوع منعاً باتاً كتابة أي نصوص، أسماء، أرقام، إحصائيات، علامات مائية، أو إطارات داخل الصورة (NO text, NO names, NO numbers, NO stats, NO watermark, NO borders/frames)؛ لضمان أن تكون جميع بطاقات اللعبة جاهزة تماماً للترجمة والتعريب المتعدد مستقبلاً، حيث تُعرض أي بيانات نصية حصرياً عبر واجهة المستخدم البرمجية (UI) وليس مدمجة بالرسمة.
* **لا لرموز فرعونية أو هويات دول وحضارات واقعية (Pure Original Fantasy World):** يُمنع منعاً باتاً استخدام أي رموز فرعونية (مثل الهيروغليفية، مفتاح الحياة، عين حورس، أبو الهول، الأهرامات) أو أي رموز دينية أو وطنية أو أثرية مرتبطة بأي دولة أو حضارة حقيقية حالية أو تاريخية (NO Pharaonic symbols, NO hieroglyphics, NO real-world country flags, religious icons, or real-world civilization emblems)؛ يجب أن تنتمي كل الرموز والنقوش لعالم خيالي أصيل خاص باللعبة فقط.

---

## 📋 5. قوالب البرومبت التوليدي المعتمدة (Master Prompt Templates)

### 🦁 أولاً: قالب كروت الوحوش (Monster Card Template)

```text
ارسم لي: [<اسم الكائن ووصف دوره والنشاط الذي يمارسه، مثلاً: ساحر أرواح وقور يحضر إكسيراً في معمله المليء بالجرار العتيقة>]

المواصفات الفنية الإجبارية لأسلوب الرسم:
- نوع الرسم: لوحة فنية زيتية وإكريليك واقعية كلاسيكية تحاكي فنون ألعاب أواخر التسعينيات وأوائل الألفينات (Astral Masters, Heroes of Might and Magic III, classic 1999 MTG art).
- التجسيم والملمس: تجسيم ثلاثي الأبعاد واقعي، ملمس عضوي خشن (حراشف، جلد، عضلات، قماش، دروع) بفرشاة زيتية دقيقة واضحة الملمس.
- التشريح والخيال وتدرج التاير: ممنوع تماماً نسخ حيوانات العالم الحقيقي أو الكائنات المألوفة؛ صمّم كائناً خيالياً أصيلاً غامضاً وشريراً/شجاعاً بتفاصيل تشريحية غريبة غير مألوفة تتناسب شراستها وهيبتها مع التاير (Tier).
- التكوين والحياة: مشهد حي يروي قصة ووظيفة الكائن وبيئته دون وضعيات استوديو تصوير متصلبة. [إذا كان الكارت بدون هجوم `ATK == 0`: ممنوع رسم أي وحش أو كائن حي، يُرسم حصراً كحاجز أو جرف صخري أو سور حصين جامد. أما إذا كان دفاعياً `ATK > 0`: ممنوع تماماً حمل السيوف أو أسلحة الهجوم، التركيز على الدروع الضخمة أو وضعية الحراسة والثبات].
- التنوع اللوني: ألوان زيتية غنية وجريئة غير نمطية متناسقة، بعيداً عن حصر العنصر في لون واحد مستهلك، مع إضاءة طبيعية واضحة تكشف ملامح وتشريح الكائن.
- المقاس: عمودي بنسبة 3:4 (Portrait)، الكائن يملأ 75-80% من الكادر دون تشتيت في الخلفية.
- الممنوعات: ممنوع عالم الحيوان الواقعي، ممنوع أي مظهر حداثة أو صناعة (لا قضبان قطار أو مناجم، لا مداخن أو أنابيب بخار)، ممنوع الكرتون، الأنيمي، خطوط الكوميكس، المظهر البلاستيكي، الرموز الفرعونية أو رموز أي دولة أو حضارة حقيقية، وأي نصوص أو أرقام أو إطارات مرسومة.
```

**صيغة الإنجليزية للوحوش (For English Generation):**
```text
A classic fantasy masterwork oil painting of [Insert Monster & Action, e.g., a serene swamp herbalist shaman brewing glowing elixirs inside an ancient overgrown hut].
Art Style: Authentic late 1990s & early 2000s PC fantasy game oil illustration (Astral Masters, HoMM3, 1999 classic MTG art).
Composition & Action: Original otherworldly dark-fantasy creature with mysterious, uncanny game-ready anatomy scaled in ferocity and grandeur to its Tier (STRICTLY NO ordinary real-world animals or wildlife lookalikes). Dynamic environmental storytelling scene showing the entity actively engaged in its lore/role, strictly NO stiff studio photoshoot poses. [If 0 ATK Barrier: NO monsters, NO living creatures, NO golems—depict ONLY an inanimate physical or elemental barrier such as an ice wall, rocky cliff, or stone bastion. If Defender with ATK > 0: NO swords or offensive weapons; equipped with a heavy tower shield or guarding stance].
Rendering & Color: High-relief realistic 3D volume, rich unconventional harmonious color palette avoiding monochrome cliches, refined visible canvas brushstrokes, mysterious dramatic lighting revealing uncanny anatomy.
Orientation: Vertical portrait 3:4 aspect ratio, creature fills 75-80% of the frame.
Exclusions: Absolutely NO real-world zoo/wildlife animal anatomy, NO modernity or industrial elements (NO railway/minecart rails, NO trains, NO factory chimneys, NO steam valves/pipes, NO gears, NO goggles, NO modern clothes), NO cartoon, NO anime, NO comic outlines, NO cel-shading, NO glossy 3D CGI plastic look, NO Pharaonic/hieroglyphic symbols or real-world country/civilization emblems, and NO text, borders, or watermarks.
```

---

### 📜 ثانياً: قالب كروت السحر (Spell / Ancient Scroll Template)

```text
ارسم لي: تعويذة سحرية لكارت بعنوان [<اسم التعويذة وأثرها الدقيق في اللعبة، مثلاً: لمسة الترميم وتدعيم الدفاع +14>]

المواصفات الفنية الإجبارية لبطاقات السحر:
- نوع الرسم والأسلوب: رسمة مخطوطة سحرية أثرية قديمة من العصور الوسطى (Ancient Grimoire Manuscript Illustration) مخصصة للعرض داخل فريم سكرول عتيق.
- لوحة الألوان الإجبارية: تدرجات الأسود الحبري، الفحم الداكن، والبني العتيق فقط (Sepia, Charcoal, Deep Black Ink on Aged Parchment)، ممنوع تماماً أي ألوان ملونة أو فاقعة.
- التعبير البصري والتنوع (بدون تكرار وحوش): رسم يجسد أثر التعويذة وميكانيكيتها مباشرة عبر مخططات سحرية أو أدوات أثرية أو موجات وأختام محطمة/مُرمَّمة **بدون وضع وحوش أو كائنات حية إلا عند الضرورة القصوى وبلا تكرار**، لمنع تحوّل بطاقات السحر إلى نمط مكرر.
- الرموز الغريبة وغير المفهومة: تزيين وتطعيم الرسم برموز وطلاسم هندسية غريبة وغير مفهومة وغير قابلة للقراءة (Cryptic Alien Grimoire Calligraphy & Occult Seals) خالية تماماً من أي حروف مقروءة.
- المقاس: عمودي بنسبة 3:4 (Portrait)، الرسم يتوسط الكادر بوضوح وتناسق مع ملمس الورق القديم.
- الممنوعات: ممنوع أي ألوان أخرى غير البني والأسود، ممنوع تكرار الوحوش في السحر، ممنوع الكرتون أو الأنيمي، ممنوع الرموز الفرعونية أو رموز أي دولة أو حضارة حقيقية، وممنوع الحروف المقروءة أو إطارات الكروت أو النصوص الحديثة.
```

**صيغة الإنجليزية للتعاويذ (For English Generation):**
```text
An authentic forbidden medieval grimoire manuscript illustration depicting the exact spell effect of [Insert Spell Name & Concrete Visual Action, e.g., Mending Touch: a geometric ink-etched hand-seal touching a cracked stone bastion emblem as radiant parchment veins fuse the fractures shut and build concentric fortification rings].
Art Style & Medium: Medieval manuscript ink-wash, fine dip-pen cross-hatching, and aged sepia etching, designed specifically for an antique scroll parchment frame.
Color Palette: STRICTLY MONOCHROMATIC aged vintage brown sepia, charcoal, deep black ink, and uninked aged parchment highlights. Absolutely NO colorful pigments, NO vibrant hues.
Visual Diversity & Cryptic Symbols: Emphasize the magical mechanism directly using arcane diagrams, artifacts, shattering/healing seals, or energy waves — strictly NO repetitive monsters or creatures so spells retain an ancient codex identity. Incorporate clusters of strange, asymmetrical, incomprehensible esoteric glyphs and unreadable occult calligraphy.
Composition: Centered vertical mystical visual with clear high-contrast silhouette readable at small card sizes, soft faded ink/parchment edges.
Orientation: Vertical portrait 3:4 aspect ratio.
Exclusions: NO colors, NO repetitive monsters/characters, NO readable English/Arabic/Latin letters, NO cartoon, NO anime, NO modern CGI glow, NO Pharaonic/hieroglyphic symbols or real-world country/civilization emblems, NO card frames, borders, or printed UI text.
```
