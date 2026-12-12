# 🎬 دليل مؤثرات العهود والقيود — نظام الـ Battlefield Cut-In المعتمد (Covenant VFX Guide)

هذا الدليل هو المرجع الإلزامي المعتمد والنهائي لتصميم وتجهيز مؤثرات بطاقات العهد والقيد (`IDs 71–170`).

---

## 🏆 1. الفكرة المعتمدة النهائية (`Battlefield Cut-In Vignette`)

بعد اختبار طرق التفريغ (`Black-Key Shader` و`Green-Screen Sprite Sheet` والتعتيم الثقيل `70%`)، تم اعتماد **نظام الـ Battlefield Cut-In بالوشاح الداكن الخفيف (`Light Translucent Veil`)** لأنه يحافظ على **جودة الفيديو الأصلية كاملة (`1280x720 HD`) بدون قص المجسمات، وفي نفس الوقت يبقي كروت الوحوش والميدان واضحة تحته حتى لا ينفصل اللاعب عن الجيم**:

1. **تظليل خفيف شفاف للساحة (`~22%` Arena Veil):** لحظة لعب العهد، يُضاف وشاح داكن خفيف جدّاً فوق أرضية الميدان داخل الإطار النحاسي (`0 → 22%`) في `0.18s` (بدلاً من التعتيم الكامل الذي يطمس البطاقات).
2. **تشغيل الفيديو بمقاس ميدان المعركة بالظبط وفوق الكروت مع وشاح `26%`:**
   * الحاوية `CovenantCutInArenaHost` موضوعة في `BattleUIManager.cs` **فوق طبقة الكروت (`BattleSlotsOverlay`) مباشرة** وتحت طبقة الطيران (`CardFlightLayer`).
   * بأبعاد الميدان الداخلي الدقيقة (`anchorMin: 0.2289, 0.1850` → `anchorMax: 0.7711, 0.8150`) مع `RectMask2D` و`AspectRatioFitter (EnvelopeParent 16:9)`.
   * الشادر (`UI/BlackKeyOverlay`) يتعامل بذكاء مع الإضاءة: الأجزاء المضيئة والملونة من مجسم الفيديو تبقى **100% واضحة ونقية بألوانها الأصلية**، بينما الخلفية السوداء النقية تتحول إلى **وشاح خفيف شبه شفاف (`_MinVeilAlpha = 0.26`)** يغطي عيب الخلفية السوداء ويذوب تدريجياً للأطراف عبر **قناع بيضاوي ناعم (`Soft Radial Vignette`, `_EdgeStart=0.55, _EdgeEnd=0.98`)** — فترى الكروت والميدان تحت المؤثر بوضوح وتبقى متصلاً بالمباراة!
3. **الصوت الأصلي المدمج:** يُشغَّل صوت الفيديو الستيريو المدمج (`AAC 48kHz`) مباشرة بالتزامن مع الصورة (`VideoAudioOutputMode.Direct`).
4. **عودة النور واستقرار البطاقة:** في آخر `~0.34s` يختفي التعتيم والفيديو ويعود نور البورد، وتنطلق **بطاقة العهد الأصلية** لتطير من منتصف الميدان وتستقر داخل خانة العهد (`PlayerCovenantSlot` / `EnemyCovenantSlot`) مع نبضة تثبيت.

---

## 🎯 2. القاعدة الإبداعية الإلزامية في برومبت الفيديو (Mandatory Dual Visual Rule)

> [!IMPORTANT]
> **كل برومبت فيديو لعهد (`IDs 71–170`) لازم يجمع بوضوح بين عنصرين:**
> 1. **رمز بصري من صورة العهد نفسها (`Card Art Anchor`):** الحلقات، القفص، الكأس، الغصن، الميزان، الساعة، السلاسل، المخطوطة، أو المرايا كما هي مرسومة في البطاقة.
> 2. **دلالة بصرية صريحة على "الشرط أو القيد المفروض على النفس" (`Self-Imposed Binding / Penalty`) + تفصيل رمزي متنوع (`Varied Symbolic Twist`):** يجب أن يشاهد اللاعب داخل الـ 2.5 ثانية ما يجسّد القيد/التضحية التي يدفعها على نفسه قبل أو أثناء إطلاق الطاقة.

### جدول ترجمة قيود اللعبة (`covenant_ops`) إلى مشاهد بصرية:

| نوع القيد في الكود (`covenant_ops`) | المعنى داخل اللعب | الرمز البصري الإلزامي للشرط + أفكار عشوائية متنوعة |
| :--- | :--- | :--- |
| **`self_atk_pen` / `ban_normal_attack`** | تقليص الهجوم أو منع الهجوم | سيف/نصل متوهج يتثلم ويتكسر ويتقيّد بسلاسل وقفل روني فوق الأداة |
| **`self_hp_turn` / `self_hp_cap` / `self_hp_init_loss`** | نزيف دم القائد / سقف دم | سلاسل تلتف وتكبس بلورة/قلباً قرمزيّاً متوهجاً حتى يتصدع، أو ختم ناري يكوي حافة دائرة الحياة |
| **`max_board_self` / `max_hand_self` / `ban_hand_monster_ge`** | تقييد خانات البورد أو اليد | قضبان وقفص حديدي مسنن ينغلق بقفل ضخم ليحصر المساحة المتاحة |
| **`ban_self_spells` / `ban_face_spell` / `ban_self_heal`** | حظر السحر / الوجه / العلاج | أختام شمعية أو صفائح حديدية تنطبق بإحكام فوق رمز روني مكسور وتحرقه |
| **`spell_tax_all` / `monster_tax_all` / `max_mana_self`** | ضريبة مانا أو سقف طاقة | كفة ميزان برونزية ثقيلة تسحب بلورة مانا زرقاء وتُقفل عليها فتتشقق شظايا أثير |
| **`discard_hand_eot` / `sac_every_2nd` / `turn_limit_lose`** | التضحية أو الحرق أو العد التنازلي | أوراق ميثاق أثرية تتطاير وتحترق في المنتصف، أو ساعة رملية بلورية تتشقق مع كل نبضة |

### 📌 القالب القياسي لبرومبت الفيديو (10 ثواني ← يُقص لأول 2.55 ثانية):

```text
High-end 2D/3D dark-fantasy game spell VFX animation (16:9 widescreen, 1280x720), centered strictly within the middle 65% safe zone against a COMPLETELY EMPTY, PURE SOLID PITCH-BLACK (#000000) VOID BACKGROUND. No floor, no ground, no walls, wide pitch-black margins all around so it blends seamlessly inside a soft radial spotlight vignette.

Visual Identity & Self-Binding Condition (MANDATORY):
- Card Art Anchor: [وصف دقيق للعنصر المرسوم في بطاقة العهد نفسها].
- Binding Penalty Symbol + Unique Twist: [مشهد صريح يوضح القيد والتضحية على النفس بناءً على covenant_ops + لمسة رمزية متفردة].

Timeline (Front-loaded for crisp 2.5-second burst):
- 0.0s to 0.6s: At dead center against pure pitch-black darkness, the [Card Art Anchor] and [Binding Seal / Chains / Scale / Stamp] materialize rapidly and lock/snap shut to enforce the self-binding oath.
- 0.6s to 1.75s: With the binding penalty sealed, the relic unleashes its reward power in a dramatic radial energy wave and glowing particles inside the center 70% safe zone.
- 1.75s to 2.50s: The energy and relic cleanly dissolve back into #000000 darkness.
- 2.50s to 10.0s: Remains calm pure pitch-black void.

Visual Style: Rich AAA dark-fantasy cinematic RPG Cut-In (full realistic lighting, rich shadows, glowing highlights — zero need to strip shadows), locked stationary front-facing camera, zero camera shake, zero readable text, zero UI, zero borders or watermarks.
```

---

## 🛠️ 3. خطوات التحويل والتثبيت في 3 ثواني

بعد توليد الفيديو الـ 10 ثواني (بالخلفية السوداء وصوته) لبطاقة برقم `<ID>` (`71..170`):

1. شغّل أداة القص الرسمية [`Tools/process_covenant_vfx.py`](./Tools/process_covenant_vfx.py):
   ```powershell
   python "d:\deck game\Tools\process_covenant_vfx.py" --input "C:\Users\mohamed\Desktop\video.mp4" --id 73
   ```
   *(تقوم الأداة بقص أول `2.55s` بدقة `1280x720 @ 24fps` مع الحفاظ على 100% من الألوان الأصلية + الصوت الستيريو AAC، وتنسخه تلقائياً إلى `UnityGame` و`Game_Windows_Exe`).*
2. افتح [Play_Game.bat](./Play_Game.bat) وجرب مباشرة — لا تحتاج إعادة Build طالما لم تُعدّل أكواد Unity (`StreamingAssets` يُقرأ فوراً!).

---

## 📦 4. المرجع الهندسي في كود Unity
* **[BattleUIManager.cs](./UnityGame/Assets/Scripts/UI/BattleUIManager.cs):** حاوية `CovenantCutInArenaHost` + التظليل الخفيف `22%` + `AspectRatioFitter (EnvelopeParent)` + طيران واستقرار البطاقة `LaunchCovenantSettleFlight`.
* **[UIBlackKeyOverlay.shader](./UnityGame/Assets/Resources/Shaders/UIBlackKeyOverlay.shader):** شادر الـ `Light Translucent Veil + Soft Radial Vignette` (`_MinVeilAlpha=0.26`, `_EdgeStart=0.55, _EdgeEnd=0.98`) مع حفظ 100% من ألوان المجسمات المضيئة.
* **[GameManager.cs](./UnityGame/Assets/Scripts/Core/GameManager.cs):** تمرير جهة اللاعب/الخصم إلى `PlayCovenantVfxOverlay(covCard, isHumanCov)`.
