# 🎵 دليل تصميم موسيقى اللعبة وكلمات الأغنية على Suno AI (`Deck of Veils`)

هذا الدليل يحفظ **كلمات أغنية الشاشة الرئيسية (`Lift the Veil`)**، و**برومبتات المعركة والحسم**، و**إعدادات التصميم على Suno AI**، وطريقة التحويل والتركيب في Unity — كمرجع دائم في حال الرغبة في التعديل أو توليد نسخ جديدة مستقبلاً.

---

## 🎯 1. القاعدة الذهبية للهوية الصوتية
* **100% أصوات بشرية (أوبرا / كورال / همهمات قديمة) + طبول حربية صافية فقط.**
* **0% آلات موسيقية لحنية** (لا كمان، لا بيانو، لا جيتار، لا أوركسترا، لا ناي، لا سينث).
* **0% إيقاعات شرقية/عربية** في معزوفات المعركة (طابع فانتازيا مظلمة قديمة / شمالية ملحمية مثل *God of War / Vikings / Dune*).

### الملفات المعتمدة حالياً في المشروع (`UnityGame/Assets/Resources/Audio/BGM/`):
| الملف | الدور في اللعبة | المدة |
| :--- | :--- | :---: |
| `bgm_main_menu.ogg` | هوية الشاشة الرئيسية (**Lift the Veil**) — تعمل بعد `2.5` ثانية من فتح اللعبة | `3:31` |
| `bgm_battle_1.ogg` | المعركة العادية (عشوائي #1 — طبول حربية وقبلية + أوبرا) | `3:08` |
| `bgm_battle_2.ogg` | المعركة العادية (عشوائي #2 — طبول شمالية `Nordic` + كورال رهبان) | `3:09` |
| `bgm_battle_climax_1.ogg` | مرحلة الحسم `<= 120 HP` (عشوائي #1) | `2:12` |
| `bgm_battle_climax_2.ogg` | مرحلة الحسم `<= 120 HP` (عشوائي #2 — حصار شمالي سريع) | `2:14` |

---

## 🛠️ 2. خطوات التصميم على Suno AI (بالترتيب)

1. افتح صفحة **Create** في [suno.com](https://suno.com).
2. حوّل الوضع من `Simple` إلى **`Advanced`** (في النسخ الأقدم يُسمى `Custom`).
3. تأكد أن خيار `Instrumental` **مغلق (`Off`)**.
4. **ملاحظة مهمة للنسخة المجانية (`v6-mini`):** خانة `Exclude Styles` تكون مخفية، لذلك نضع قائمة الممنوعات (`NO strings, NO violin...`) **مباشرةً في نهاية مربع `Styles`** وكذلك داخل أقواس `[...]` في الـ `Lyrics`.
5. **لتجنب رسالة `Your lyrics contain copyrighted material` الكاذبة** في مقاطع المعركة:
   * امسح خانة `Lyrics` تماماً قبل اللصق حتى لا يبقى سطر قديم.
   * تجنّب كلمات حماسية مستهلكة مثل `Rise! Fight! Stand!` في المعركة، واستخدم بدلاً منها **الهمهمات والآهات الأوبرالية فقط** (`Mmm... Ooooh... Aaaah...`).
6. **مدة المقطع:** اترك Suno يولّد المدة الطبيعية (`2:00` – `3:30` دقيقة) بدون تقييد، ثم يتم قص الصمت وموازنة الصوت وقت التركيب.
7. **لو أوقف Suno زر التحميل (Download):** يمكن تسجيل الصوت بجودة استوديو مباشرة عبر الأداة المحلية [`Tools/launch_audio_recorder.bat`](../Tools/launch_audio_recorder.bat).

---

## 👑 3. أغنية الشاشة الرئيسية — `Lift the Veil` (`bgm_main_menu.ogg`)

### ✅ النسخة النهائية المعتمدة (3 كوبليهات + كورال أوبرالي واسع + تصاعد طبول)

#### 🥁 خانة `Styles`:
```text
Strictly a cappella human choir and pure acoustic war drums percussion only, zero instruments, no melody instruments whatsoever, dark fantasy epic ancient vocal anthem, powerful driving multi-layered taiko war drums, tribal hand drums, frame drums and rhythmic stomps with strong heroic buildup, soaring operatic female soprano and deep rhythmic male throat humming choir, NO strings, NO violin, NO cello, NO brass, NO horn, NO piano, NO guitar, NO flute, NO harp, NO synth, NO orchestra, drums and voices only
```

#### 📜 خانة `Lyrics`:
```text
[Intro - Pure acoustic war drums and frame drums only, deep male throat humming, a cappella]
Mmm... Ooooh... Mmm...
Aaaah... Ooooh...

[Choral Swell - Wordless operatic soprano and ancient choir over rising war drums, voices and drums only]
Aaaah... Ooooh... Eeeeh... Aaaah...

[Verse 1 - Solemn operatic soprano over steady driving war drums, no instruments]
Ten ancient tribes await the call,
Beyond the ash and shattered wall...
The silent arena wakes tonight,
Beneath the shadow of the Veil.

[Chorus 1 - Powerful epic choir and pounding war drums]
Lift the Veil!
Aaaah... Ooooh!
Lift the Veil!
Only the worthy shall survive!

[Percussive Interlude - Fast layered tribal war drums and fierce rhythmic male chants, drums and voices only]
Ha! ... Mmm... Ha! ... Mmm...
Aaaah... Ooooh... Aaaah!

[Verse 2 - Deep resonant male choir with driving battle drums, a cappella]
From burning peaks and frozen seas,
Through ancient woods and shadowed breeze...
Each oath is sealed, each fate is drawn,
We stand until the final dawn!

[Choral Build-Up - Soaring wordless soprano and full choir rising with thunderous war drum rolls]
Aaaah... Ooooh... Aaaah!
Mmm... Ha! ... Aaaah!

[Verse 3 - Dramatic operatic soprano and male choir together over intense war drums]
No crown is given, none is spared,
When ancient titans stand declared...
The clash of realms shakes sky and stone,
One banner rises to the throne!

[Final Explosive Chorus - Maximum thundering war drums and full operatic choir, zero instruments]
Lift the Veil!
Aaaah... Ooooh!
Lift the Veil!
Only the worthy shall survive!

[Outro - Slowing heavy war drums, soft echoing choir humming fading gently, a cappella]
Lift the Veil...
Mmm... Ooooh... Mmm...
```

#### 📖 معاني الكلمات بالعربية (ملخص سريع):
* **Verse 1:** عشر عشائر قديمة تنتظر النداء، ما وراء الرماد والسور المحطم... الساحة الصامتة تستيقظ الليلة، تحت ظل الحِجاب.
* **Chorus:** ارفعِ الحِجاب! ولا يبقى إلا الجدير!
* **Verse 2:** من القمم المشتعلة والبحار المتجمدة، عبر الغابات القديمة ونسيم الظلال... كل عهدٍ قد خُتم، وكل قدرٍ قد سُحب، نثبت حتى الفجر الأخير!
* **Verse 3:** لا تاج يُمنح، ولا أحد يُستثنى، حين يُعلن العمالقة القدامى حضورهم... تصادم العوالم يهزّ السماء والصخر، وراية واحدة ترتفع إلى العرش!

---

### 🔄 نسخة بديلة مختصرة (70% كورال وهمهمات + كلام أقل)
*(مرجع لو أردت لاحقاً نسخة أهدأ بكلام أقل ومساحة كورال أكبر — تُستخدم بنفس خانة `Styles` أعلاه)*:
```text
[Intro - Slow heavy ancient war drums pulsing, long deep male choir throat humming]
Mmm... Ooooh... Mmm...
Aaaah... Ooooh...

[Choral Swell - Haunting wordless operatic female soprano and full ancient choir]
Aaaah... Ooooh... Eeeeh... Aaaah...

[Verse - Solemn echoing soprano voice over slow war drums]
Ten ancient tribes await the call...
Beneath the shadow of the Veil.

[Long Wordless Choir Interlude - Deep rhythmic male humming and soaring soprano vocalise with heavy war drums]
Mmm... Ha! ... Mmm... Ha!
Aaaah... Ooooh... Aaaah...

[Chorus - Grand epic choir and thundering war drums]
Lift the Veil!
Aaaah... Ooooh...
Lift the Veil!
Only the worthy shall survive!

[Extended Choral Climax - Powerful wordless operatic choir harmonies with driving war drums]
Aaaah... Ooooh... Aaaah...
Mmm... Ooooh... Aaaah...

[Outro - Slowing war drums, haunting choir humming fading softly]
Lift the Veil...
Mmm... Ooooh... Mmm...
```

---

## ⚔️ 4. أصوات المعركة العادية (`bgm_battle_1`, `bgm_battle_2`, ...)

### 🥁 النمط 1 — `bgm_battle_1` (طبول تايكو وقبلية + أوبرا)
* **`Styles`:**
```text
Strictly a cappella ancient warrior vocal chants and pure acoustic war drums percussion only, zero instruments, epic dark fantasy battle rhythm, driving heavy taiko war drums, deep tribal hand drums, frame drums and war stomps with intense combat momentum, fierce rhythmic male warrior throat humming and dramatic wordless operatic choir swells, NO strings, NO violin, NO cello, NO brass, NO horn, NO piano, NO guitar, NO flute, NO synth, NO orchestra, drums and human voices only
```

### 🥁 النمط 2 — `bgm_battle_2` (طبول حرب شمالية `Nordic/Viking` + كورال رهبان — بدون أي إيقاع عربي/شرقي)
* **`Styles`:**
```text
Strictly a cappella dark Nordic medieval war drums and deep monastic warrior choir only, zero instruments, epic Viking dark fantasy battle march, colossal booming bass war drums, heavy resonant taiko drums and slow thundering battlefield stomps, deep low bass male choir humming alternating with haunting cold operatic soprano harmonies, grim ancient medieval siege tension, NO middle eastern percussion, NO tabla, NO darbuka, NO claps, NO strings, NO violin, NO brass, NO piano, NO guitar, NO synth, NO orchestra, drums and human voices only
```

### 📜 `Lyrics` الموحّدة للمعركة العادية (بدون كلمات إنجليزية — آمنة 100% من الـ Copyright):
```text
[Intro - Driving ancient acoustic war drums and frame drums only, zero instruments]
[Deep male humming choir]
Mmm... Ooooh... Mmm...
Mmm... Ooooh...

[Rhythmic Battle Percussion - Heavy taiko war drums and tribal stomps]
[Deep ancient male vocal chant, wordless]
Ooooh... Aaaah... Ooooh...
Mmm... Ooooh... Aaaah...

[Operatic Swell - Dramatic wordless female soprano over steady war drums]
Aaaah... Eeeeh... Ooooh...
Aaaah... Ooooh...

[Heavy War Drum Break - Multi-layered tribal drums and rhythmic warrior breathing]
Mmm... Mmm... Ooooh...

[Epic Choir Climax - Full wordless operatic choir and pounding war drums, zero instruments]
Aaaah... Ooooh... Aaaah...
Ooooh... Mmm... Aaaah...

[Outro - Steady echoing war drums and deep male humming]
Mmm... Ooooh... Mmm...
```

---

## 🔥 5. أصوات مرحلة الحسم `<= 120 HP` (`bgm_battle_climax_1`, `bgm_battle_climax_2`, ...)

### 🥁 النمط 1 — `bgm_battle_climax_1` (طبول حربية سريعة + أوبرا حماسية)
* **`Styles`:**
```text
Strictly a cappella urgent operatic choir and relentless fast acoustic war drums percussion only, zero instruments, intense high-stakes dark fantasy final showdown, rapid thundering taiko drums, frantic tribal battle percussion rolls and fierce warrior war cries, soaring dramatic wordless operatic soprano and pounding male choir chants, maximum adrenaline climax, NO strings, NO violin, NO brass, NO piano, NO guitar, NO synth, NO orchestra, drums and human voices only
```

### 🥁 النمط 2 — `bgm_battle_climax_2` (طبول حصار شمالي سريعة + كورال أوبرالي ضخم)
* **`Styles`:**
```text
Strictly a cappella frantic dark Nordic siege war drums and monumental operatic choir only, zero instruments, intense Viking dark fantasy final clash, rapid thundering colossal bass drums and relentless heavy taiko war rolls, soaring dramatic operatic soprano and fierce booming low male warrior choir trading powerful wordless harmonies, maximum dark medieval showdown adrenaline, NO middle eastern percussion, NO tabla, NO darbuka, NO claps, NO strings, NO violin, NO brass, NO piano, NO guitar, NO synth, NO orchestra, drums and human voices only
```

### 📜 `Lyrics` الموحّدة لمرحلة الحسم (بدون كلمات إنجليزية):
```text
[Intro - Fast relentless thunderous war drum rolls, zero instruments]
[Urgent deep male choir, wordless]
Ooooh... Aaaah... Ooooh...

[Soaring Operatic Swell - Intense dramatic wordless soprano over rapid pounding war drums]
Aaaah... Eeeeh... Aaaah...
Ooooh... Aaaah... Eeeeh...

[Maximum Drum Fury - Fast layered taiko drums and intense ancient choir]
Aaaah... Ooooh... Aaaah...
Mmm... Ooooh... Aaaah...

[Final Showdown - Monumental wordless operatic choir and thundering war drums]
Aaaah... Ooooh... Aaaah...
```

---

## ⚙️ 6. مواصفات التحويل والتركيب في Unity (هام جداً)

> ⚠️ **تحذير مهم لملفات Suno MP3:** ملفات Suno المحمّلة تحتوي غالباً على **صورة غلاف مدمجة (Album Art)**، وإذا تم تحويلها بـ `ffmpeg` بدون خيار `-vn` يتحول الغلاف إلى مسار فيديو (`Theora`) داخل ملف `.ogg` مما يجعل **Unity يتجاهل الملف تماماً ولا يشغّله**!

* **الصيغة القياسية الإلزامية:** `OGG Vorbis`، ستيريو `44100 Hz`، جودة `-q:a 6`، موازنة `-14 LUFS / -1.0 dBTP`، مع قص الصمت في البداية والنهاية وإزالة أي مسار فيديو (`-vn`):
```bash
ffmpeg -y -i "input.mp3" -vn -ar 44100 -ac 2 \
  -af "silenceremove=start_periods=1:start_silence=0.05:start_threshold=-50dB,areverse,silenceremove=start_periods=1:start_silence=0.08:start_threshold=-50dB,areverse,loudnorm=I=-14:TP=-1.0:LRA=11" \
  -c:a libvorbis -q:a 6 "bgm_main_menu.ogg"
```
* **مسار التركيب:** `UnityGame/Assets/Resources/Audio/BGM/`
* **آلية التشغيل التلقائي في `SoundManager.cs`:**
  * أي ملف باسم `bgm_battle_1.ogg`, `bgm_battle_2.ogg`, `bgm_battle_3.ogg`... يُضاف تلقائياً لقائمة المعركة العشوائية بدون تكرار متتالي.
  * أي ملف باسم `bgm_battle_climax_1.ogg`, `bgm_battle_climax_2.ogg`... يُضاف تلقائياً لقائمة مرحلة الحسم (`<= 120 HP`).
