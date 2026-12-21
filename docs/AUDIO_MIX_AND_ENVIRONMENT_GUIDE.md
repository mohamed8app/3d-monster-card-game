# 🎛️ دليل الهندسة الصوتية ومزج البيئات والتعاويذ (Audio Mix & Environment Architecture Guide)

هذا المرجع الرسمي يوثّق **قواعد التوازن الصوتي (Audio Mix Hierarchy)**، **نظام أصوات البيئات ذات الـ 3 مستويات**، و**وصفة V3 المعتمدة لمزج التعاويذ** في مشروع **Deck Game**.

---

## 1. هرم التوازن الصوتي في المعركة (Battle Mix Hierarchy)

لضمان وضوح كل طبقة صوتية بدون تداخل أو ضوضاء (Muddy Mix) أثناء اشتداد المعركة، تُضبط المستويات وفق الهرم التالي:

| الطبقة | الأولوية | المستوى المستهدف | السلوك التفاعلي (Dynamic Mixing) |
| :--- | :---: | :---: | :--- |
| **1. المؤثرات والتعاويذ (`SFX` & `Signature SFX`)** | الأعلى | `100%` | تبقى دائماً في المقدمة بوضوح تام (`peak ≈ -0.6 dB`, `RMS ≈ -16 to -19 dB`). |
| **2. الشخصيات المتحدثة (`Voice-Over`)** *(مستقبلاً)* | الأعلى | `100%` | تخفض الـ BGM تلقائياً عبر `SoundManager.DuckBgm()` وتمنع تداخل صوتين معاً. |
| **3. موسيقى المعركة (`BGM`)** | الوسط | `68%` (`BattleBgmVolumeScale`) | تنتقل تلقائياً من `bgm_battle_main.ogg` إلى `bgm_battle_climax.ogg` عند هبوط دم أي لاعب إلى **`<= 120 HP`**. تنخفض مؤقتاً عند فيديوهات العهود (`Covenant VFX`)، كمائن `A/B` الأسطورية (`T6–T7`)، و**تنخفض بنسبة `15–20%` تلقائياً طوال تفعيل أي بيئة مستوى 3 (`L3`)**. |
| **4. أجواء البيئات (`Ambient Loops`)** | الخلفية | متدرّج `L1 < L2 < L3` | تدخل بـ **Dual-Channel Equal-Power Crossfade** ناعم مباشرة بعد صوت بوابة البيئة (`env_activate.wav`)، ولها سلايدر تحكم مستقل (`AMBIENT`) في الإعدادات. |

---

## 2. فصل الترددات بين الموسيقى والبيئات (EQ Carving)

لتفادي تصادم أصوات البيئات مع الموسيقى الأوركسترالية:
* **موسيقى المعركة (`BGM`)** تشغل النطاق الأوسط (`300 Hz – 2.5 kHz`).
* **أصوات البيئات (`Ambient`)** تُعالج قبل تحويلها إلى `.ogg` لتبرز في **الأطراف**:
  * **العمق المنخفض (`Sub-bass / Low`)**: هدير الحمم، اهتزاز الهاوية (`Dark L3`)، الرعد البعيد، وهدير الصدوع الصخرية.
  * **التفاصيل العالية (`High / Air`)**: الهمسات الشبحية (`Dark`)، طقطقة اللهب (`Fire`)، شرارات البرق (`Electric`)، حفيف الأوراق والرمال.
* **تدرّج القوة (Loudness Scaling) عبر المستويات الـ 3:**
  * **`Level 1` (`L1`)**: خلفية ناعمة وموحية (`~35%` حضور، `RMS ≈ -24 dB`) — تمنح هوية المكان دون مزاحمة الموسيقى.
  * **`Level 2` (`L2`)**: حضور واضح ومسموع بوضوح جنب الموسيقى (`~55%` حضور، `RMS ≈ -20 dB`).
  * **`Level 3` (`L3`)**: ذروة كارثية متزامنة مع اهتزاز الشاشة في `BattlefieldAtmosphereEngine.cs` (`~75%` حضور، `RMS ≈ -17 dB`) مع خفض خفيف للـ BGM (`15–20%`).

---

## 3. هيكل ملفات أصوات البيئات (31 Loop — 3 مستويات لكل بيئة)

تُحفظ جميع ملفات الأجواء بصيغة **`.ogg` (Stereo, Vorbis)** داخل:
`UnityGame/Assets/StreamingAssets/Audio/Environments/`

ويقرأها [`BattlefieldAtmosphereEngine.cs`](../UnityGame/Assets/Scripts/UI/BattlefieldAtmosphereEngine.cs) تلقائياً وفق التسمية المعتمدة:

| البيئة | المستوى 1 (`L1`) | المستوى 2 (`L2`) | المستوى 3 (`L3`) |
| :--- | :--- | :--- | :--- |
| **الساحة الافتراضية** | `arena_ground.ogg` | — | — |
| **الظلام (`Dark`)** | `env_dark_1.ogg` | `env_dark_2.ogg` | `env_dark_3.ogg` |
| **النار (`Fire`)** | `env_fire_1.ogg` | `env_fire_2.ogg` | `env_fire_3.ogg` |
| **الماء (`Water`)** | `env_water_1.ogg` | `env_water_2.ogg` | `env_water_3.ogg` |
| **الجليد (`Ice`)** | `env_ice_1.ogg` | `env_ice_2.ogg` | `env_ice_3.ogg` |
| **الكهرباء (`Electric`)** | `env_electric_1.ogg` | `env_electric_2.ogg` | `env_electric_3.ogg` |
| **الأرض (`Earth`)** | `env_earth_1.ogg` | `env_earth_2.ogg` | `env_earth_3.ogg` |
| **الهواء (`Air`)** | `env_air_1.ogg` | `env_air_2.ogg` | `env_air_3.ogg` |
| **الصحراء (`Desert`)** | `env_desert_1.ogg` | `env_desert_2.ogg` | `env_desert_3.ogg` |
| **الغابة (`Forest`)** | `env_forest_1.ogg` | `env_forest_2.ogg` | `env_forest_3.ogg` |
| **النور (`Light`)** | `env_light_1.ogg` | `env_light_2.ogg` | `env_light_3.ogg` |

### إعدادات توليد أصوات البيئات على ElevenLabs:
* `🪄 Prompt Enhance`: **`Off`** (إلزامي لمنع التوسّع العشوائي).
* `∞ Loop`: **`On`** (لضمان اتصال سلس بدون قطْع).
* `◎ Prompt Influence`: **`55%`**.
* `🕒 Duration`: **`30s`** (أو أقصى مدة متاحة).
* **ملاحظة خاصة لبيئة الظلام (`Dark`)**: يُمنع استخدام كلمات `wind / breeze / storm` حتى لا ينحرف الصوت إلى رياح عادية؛ يُعتمد على الرعب الخارق الصافي (همهمة هاوية، همسات ظلال شبحية، تشقّق صدوع مظلمة).

---

## 4. الأنظمة الصوتية المعتمدة والمكتملة في المعركة

### أ) أصوات التعاويذ — الـ 10 أساليب (`20` ملفاً في `Resources/Audio/SFX/Spells/`)
* كل أسلوب من الأساليب الـ 10 (`Alpha, Sparta, Pyro, Viper, Bastion, Mirage, Hive, Reaper, Tactician, Arcane`) يمتلك **نسختين عشوائيتين** (`spell_{playstyle}_1.wav` و `spell_{playstyle}_2.wav`) يختار بينهما `SoundManager.PlaySpellCast()` عشوائياً.
* تُدمج كل نسخة عبر الأداة الدائمة [`Tools/mix_playstyle_spell.py`](../Tools/mix_playstyle_spell.py) بوصفة **V3 Signature Recipe**:
  * **طبقة السحر في المقدمة** (`MAGIC_RMS = 0.185`).
  * **طبقة ترنيمة/همس الشخصية** خلفها بسلاسة (`VOICE_RMS = 0.044–0.056`) متزامنة من أول لحظة (`VOICE_OFFSET_SEC = 0.00`).
  * **صدى ستيريو سحري (6-Tap Ping-Pong Ethereal Echo)** مع مرشّح دفء `3600 Hz` على ذيول الصدى.
  * **قص تلقائي للصمت الفارغ** + Soft-Limiter عند `-0.6 dB` + Fade-out ناعم `45 ms`.

### ب) الهجوم الجسدي الديناميكي — 3 طبقات حسب الـ `ATK` الفعلي (`SoundManager.PlayCardAttack`)
* **`ATK 1 – 6`**: `card_attack_light.wav`
* **`ATK 7 – 12`**: `card_attack.wav`
* **`ATK 13+`**: `card_attack_heavy.wav`

### ج) كمائن `A/B` الخفية — 3 طبقات حسب التاير (`SoundManager.PlayHiddenStanceTrigger`)
* **`T1 – T2`**: `SFX/HiddenStance/hidden_stance_trigger_light.wav`
* **`T3 – T5`**: `SFX/HiddenStance/hidden_stance_trigger_medium.wav`
* **`T6 – T7`**: `SFX/hidden_stance_trigger.wav` *(الأسطوري + `DuckBgm` تلقائي)*.

### د) بوابة البيئة الموحدة ومسك البطاقة
* **بوابة استدعاء البيئة**: `SFX/env_activate.wav` (بوابة أبعاد سحرية موحّدة تسلّم الساحة بسلاسة لصوت البيئة الـ Ambient الجديد).
* **مسك/سحب البطاقة**: `SFX/card_select.wav` (صوت جاف وقصير `0.39s` مربوط بالنقر والسحب `OnBeginDrag` بدون أي تشويش سحري).
* **أصوات ملغاة لمنع التداخل**: `combat_start`, `card_hit`, `hp_damage`, `hp_heal`, `turn_end`.
