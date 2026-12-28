# 🎨 المرجع الشامل لجميع أنواع بطاقات `Deck of Veils` (`CARD_ART_TYPES_MASTER_REFERENCE.md`)

> **الغرض من هذا الملف:** مرجع إنتاج دائم لكل نوع من أنواع بطاقات اللعبة الـ **`6`** — يشمل المقاسات، القواعد البصرية، أساليب الرسم المعتمدة، مسارات المجلدات والمولّدات، وقوالب البرومبت الإنجليزية الجاهزة لتعديل أو إعادة تصميم أي بطاقة مستقبلًا بضغطة واحدة دون الإخلال بهوية العالم الفني.

---

## 📊 1. خريطة الإنجاز والمواصفات التقنية الشاملة

| النوع | العدد | المقاس والصيغة | المجلد داخل Unity | أسلوب الرسم المعتمد | المولّد الدائم |
|---|---:|---|---|---|---|
| **1. الوحوش العادية و`A/B`** | `800` (`730+70`) | عمودي `3:4` (`.jpg`) | `StreamingAssets/CardsArt/Monsters/{ID}.jpg` | لوحة زيتية وإكريليك عتيقة (`Late-90s HoMM III / 1998`) | [generate_monster_visual_dna.py](../Tools/generate_monster_visual_dna.py) |
| **2. الوحوش المتطورة (`S1/S2/S3`)** | `240` (`80×3`) | عمودي `3:4` (`.jpg`) | `Monsters/{ID}.jpg`, `{ID}_s2.jpg`, `{ID}_s3.jpg` | نفس الأسلوب الزيتي العتيق مع تصعيد الوقفة والهيبة والغرور | [generate_monster_visual_dna.py](../Tools/generate_monster_visual_dna.py) |
| **3. الحواجز والدروع (`ATK == 0`)** | `150` (`120+30`) | عمودي `3:4` (`.jpg`) | `StreamingAssets/CardsArt/Monsters/{ID}.jpg` | بناء معماري/طبيعي/سحري جامد `100%` (زيتي عتيق) | [generate_barriers_visual_dna.py](../Tools/generate_barriers_visual_dna.py) |
| **4. تمائم القادة (`War-Relics`)** | `80` | مربع `1:1` `1024×1024` RGBA `.png` (قطر `922px`) | `StreamingAssets/CardsArt/Leaders/{ID}.png` | أثر حربي أسطوري فخم داخل إطار دائري رفيع مخصّص للعشيرة | [generate_leaders_visual_dna.py](../Tools/generate_leaders_visual_dna.py) |
| **5. التعويذات (`Spells`)** | `300` | عمودي `3:4` ← معالج إلى `750×1068` RGBA `.png` | `StreamingAssets/CardsArt/Spells/{ID}.png` | مخطوطات حبر ريشة وتظليل عتيق + توهج لوني للـ`10 Playstyles` | `Card_Art_Assistant` (تحويل آلي لورق البردي) |
| **6. العهود والقيود (`Covenants`)** | `80` | عمودي `3:4` (`.jpg`) | `StreamingAssets/CardsArt/Covenants/{ID}.jpg` | أثر قيد/عهد مادي أو سحري مظلم (متنوع بلا تكرار حبل أحمر) | قيد التحديث (المرحلة `4`) |

---

## 🦁 2. الوحوش العادية و`A/B Stance` (`800` بطاقة — فلسفة `V4.3`)

* **فلسفة التصميم (`Identity Without Creative Restrictions`):**
  * **الثابت:** العشيرة (`10`) + الفصيلة من الـ`80` ([FAMILIES_80_VISUAL_DNA.md](./FAMILIES_80_VISUAL_DNA.md)) + النموذج التشريحي الفريد من الـ`800` ([family_80_distinct_forms.py](../Tools/family_80_distinct_forms.py)) + البيئة الملموسة غير المكررة (`16` بيئة لكل عنصر) + لوحة الألوان (`8` لوحات لكل عنصر لمنع التكرار اللوني).
  * **الحر:** الوقفة، الحركة، تعبير الوجه، وزاوية الكاميرا يختارها المولّد بحرية لإبراز أفضل لحظة معبّرة عن الوحش.
  * **القواعد الصارمة:** صفر أرقام/إحصائيات خام (`ATK/DEF/Tier`) في البرومبت، صفر عبارات نفي داخل الوصف الإيجابي، صفر حيوانات مزرعة/حديقة حيوان كما هي في الطبيعة، صفر دوائر سحرية تحت الأرجل، صفر سلاسل أو أحزمة أو مسامير.
  * **تمييز `A/B Stance` (`70` بطاقة):** لمسة توتر كمين مزدوج محسوب (`coiled dual-intent ambush tension`).
* **قالب إعادة تصميم أي وحش عادي مستقبلًا:**
```text
Late-1990s aged dark-fantasy 2D oil and acrylic painting on linen canvas (HoMM III / 1998 tabletop spirit), warm antique varnish, visible brushwork, dramatic Rembrandt chiaroscuro, vertical 3:4 portrait. A solitary [element]-infused dark-fantasy [unique coherent creature anatomy] ([Tribe] lineage). Setting: [concrete non-cliche environment]. Built with a [build weight/agility] and [tier gravitas], expressing [role demeanor]. Color & material palette: [chosen 1-of-8 palette]; elemental trait: [element integration]. Creative Expression Freedom: choose the most expressive moment for this creature's nature and role—freely invent its posture, movement, facial expression, and camera perspective; solo focal subject (~75% of frame) with instant small-card silhouette clarity. Exclusions: no children/teens, no literal Earth wildlife/pets as final form, no 3D CGI/photo/cartoon/anime, no modernity/steampunk, no real-world flags/emblems/historical armor or competing IP, no ground magic circles, straps, chains, rivets, text, frames, or watermarks.
```

---

## 🐉 3. الوحوش المتطورة (`240` صورة = `80` وحش × `3` مراحل)

* **آلية العمل:** تُرفع صورة `S1` كمرجع عند توليد `S2`، وتُرفع صورة `S2` كمرجع عند توليد `S3` (يُحفظ نسخة تلقائية في `Desktop\صور_الوحوش_المتطورة_للمرجع\`).
* **قوس تصعيد الوقفة والهيبة والغرور (إلزامي):**
  * **`Stage 1` (`{ID}.jpg`):** بنية ناشئة رشيقة ومتأهّبة تسعى لإثبات نفسها.
  * **`Stage 2` (`{ID}_s2.jpg`):** الحفاظ على السلالة من صورة `S1` مع **تغيير الوقفة ومسكة السلاح وزاوية الكاميرا بالكامل** إلى محارب ناضج أضخم وأثقل بهيبة نخبة.
  * **`Stage 3` (`{ID}_s3.jpg`):** **تحويل الوقفة والتكوين بالكامل عن `S2`** إلى **سكون ملكي هادئ واطمئنان وغرور منتهى القوة** — زاوية سفلية مهيبة، سلاح ممسوك بخفة بيد واحدة أو مغروس بثقة أو مستغني عنه، و**نظرة باردة متعالية ودونية (`cold, contemptuous downward gaze`)** تحتقر باقي الوحوش مع هيبة `T7` مطلقة تخضع لها السماء والإضاءة.

---

## 🏰 4. الحواجز والدروع (`150` بطاقة `ATK == 0` — `V4`)

* **قاعدة غير قابلة للنقاش:** بناء معماري أو طبيعي أو ظاهرة عنصرية **جامدة `100%` بلا أي كائنات حية أو وحوش أو غولم أو جنود**.
* **التقسيم المعتمد (`120` عنصر + `30` قلاع `Playstyle / A-B`):**
  1. **الأسوار والبوابات الكبيرة والجسور والسدود (`30` بطاقة — `3`/عنصر).**
  2. **الجروف الصخرية والحوائط الطبيعية الجبارة (`30` بطاقة — `3`/عنصر).**
  3. **الدروع السحرية وحواجز الطاقة العاكسة (`30` بطاقة — `3`/عنصر).**
  4. **ظواهر العناصر العظمى (`30` بطاقة — `3`/عنصر):** حاجز نار شاهق، موجة تسونامي، جدار أشواك، جدار جليد، إعصار رعد، جرف صخري متصاعد، ستار ظلام، ستار نور، إعصار هواء، عاصفة رملية.
  5. **قلاع `Playstyle / A-B` (`30` بطاقة — `3`/عنصر):** **`T3`** حصن حربي متين ← **`T5`** قلعة ضخمة مدرّجة متعددة الأسوار ← **`T7`** قلعة عالم أسطورية عظمى لا تُكسر.
* **قالب إعادة تصميم أي حاجز مستقبلًا:**
```text
Late-1990s aged dark-fantasy 2D oil and acrylic painting on linen canvas (HoMM III / 1998 tabletop spirit), warm antique varnish, visible brushwork, dramatic Rembrandt chiaroscuro, vertical 3:4 portrait. A monumental, completely inanimate [element]-element dark-fantasy [defensive barrier OR castle fortress]: [specific architectural/natural/elemental concept]. Scaled as a [tier architectural scale]. Color & material palette: [element palette]. Subtle battle-tested weathering and siege resilience proving it stands completely unbroken. Creative Expression Freedom: choose the most monumental architectural or natural camera perspective, scale, and dramatic lighting; sole inanimate focal barrier (~75-80% of frame) with instant small-card silhouette clarity. Exclusions: 100% inanimate structure or elemental phenomenon only—no living creatures, no monsters, no golems, no humans or soldiers, no 3D CGI/photo/cartoon/anime, no modernity/steampunk, no real-world flags/emblems/historical or Egyptian motifs, no text, frames, borders, or watermarks.
```

---

## 👑 5. تمائم القادة (`80` أثر حربي أسطوري — `V5.1`)

* **الهوية البصرية المقفولة (`Tier 0 - Relic`):** كل قائد هو **أثر حربي أسطوري فخم (`Legendary War-Relic`)** يعكس عشيرته و`Playstyle` الخاص به — **جامد `100%` بلا كائنات حية أو وجوه أو أيدٍ**.
* **قواعد التصميم والجودة الصارمة:**
  * **المقاس والبلو برينت:** مربع `1:1` (`1024×1024`) مع إرفاق [LEADER_BLUEPRINT_1024x1024.png](file:///C:/Users/mohamed/Desktop/LEADER_BLUEPRINT_1024x1024.png) (قطر التميمة الموحد `922px`، إطار رفيع مخصّص لخامة العشيرة، احتواء `100%` داخل الدائرة `ZERO pop-out`، وخلفية سوداء خالصة `#000000` خارج الدائرة يزيلها `Card_Art_Assistant` تلقائيًا إلى RGBA شفاف).
  * **ممنوعات الجودة:** ممنوع السيوف المغروسة في الحجر (تجنّب الأسطورة البريطانية)، ممنوع الهالات أو التيجان الطائرة غير المنطقية، ممنوع القطع التافهة (مناقير/ريش عادي)، ممنوع الدروع المسطّحة في وش الكاميرا مباشرة، وممنوع إلقاء السلاح على سور مكسور كأنه خردة — **دائمًا عرض ثلاثي الأبعاد مهيب بزاوية `3/4` على حامل ملكي أو محراب أو قاعدة أثرية**.
  * **ممنوع كتابة كلمة `portrait`** داخل برومبت القائد (لأن جيمناي يفسّرها `3:4`).
* **قالب إعادة تصميم أي أثر قائد مستقبلًا:**
```text
Generate a strictly 1:1 square image (equal width and height, aspect ratio 1:1) following the EXACT circular medallion diameter, center, and slender ring thickness of the attached 1024x1024 Blueprint template. Late-1990s aged dark-fantasy 2D oil and acrylic painting on textured linen canvas (HoMM III / classic 1998 RPG legendary artifact spirit), heavy visible brushwork, warm antique varnish, dramatic Rembrandt chiaroscuro. Legendary Fallen-Commander War-Relic ([Tribe] lineage): [proud upright sculptural artifact on royal display stand/pedestal in dramatic three-quarter angle]. Playstyle Atmosphere ([Playstyle]): [playstyle mist/sparks/lighting], set against a deep dark atmospheric interior backdrop. Custom Circular Frame: enclosed cleanly inside a [tribe slender circular ring] matching the exact ring size and position of the attached Blueprint. Strict Containment & Background: 100% of the relic and glow MUST stay strictly INSIDE the circular medallion ring with ZERO pop-out; exterior MUST be pure flat #000000 pitch-black. Exclusions: 100% inanimate relic artifact only—no living creatures, no humans, no faces, no hands, no sword in stone, no floating disconnected crowns/haloes, no broken scrap walls, no purple/violet, no 3D CGI/photo/cartoon/anime, no text or watermarks. Strictly 1:1 square aspect ratio.
```

---

## 📜 6. بطاقات السحر (`300` تعويذة — معتمدة ومقفولة `300 / 300`)

* **الأسلوب:** رسم مخطوطات سحرية عتيقة بحبر الريشة والتظليل المتقاطع (`Illuminated Antique Dip-Pen Grimoire`) على ورق بردي مطابق لكل `Playstyle` من العشرة (منها لفافتان داكنتان: `Pyro` و`Reaper`، و8 لفافات فاتحة) مع لونَي توهج مميزين لكل أسلوب (صفر بنفسجي)، ورموز رونية هندسية غير مقروءة، وأطراف صافية تمامًا (`Zero Dark Vignette`).
* **المعالجة الآلية:** يُولّد `3:4 Portrait` ويُحوّله `Card_Art_Assistant` تلقائيًا إلى `750×1068 RGBA PNG` بحواف ناعمة تندمج في لفافة الأسلوب. (راجع التفاصيل اللونية الكاملة في القسم 7 من [ART_STYLE_GUIDE.md](./ART_STYLE_GUIDE.md)).

---

## ⚖️ 7. بطاقات العهود والقيود (`80` عهدًا — قواعد التصميم الحالية وقيد التطوير)

* **المقاس:** عمودي `3:4 Portrait` (`.jpg`) في `StreamingAssets/CardsArt/Covenants/{ID}.jpg`.
* **المبدأ البصري:** رمز مادي أو سحري للقيد والعهد (أختام، أقفال، موازين ضرائب، أقفاص، أشواك، ألواح رونية، بلورات، قيود جليدية أو ظلال، عقود مختومة) — مع **منع تكرار الحبل الأحمر** وتنويع القاعدة والزاوية بحيث تكون واضحة ومقروءة على الموبايل والكمبيوتر، ومتناغمة مع فيديوهات VFX الخاصة بالعهود ([COVENANT_VFX_GUIDE.md](./COVENANT_VFX_GUIDE.md)).
