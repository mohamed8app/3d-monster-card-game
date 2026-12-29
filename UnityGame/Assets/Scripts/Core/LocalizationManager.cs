using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using System.Text.RegularExpressions;
using UnityEngine;
using UnityEngine.UI;
using MonsterCardGame.Data;

namespace MonsterCardGame.Core
{
    public enum GameLanguage
    {
        English = 0,
        Arabic = 1,
        Other = 2
    }

    [Serializable]
    public class LanguageDefinition
    {
        public string code = "en";
        public string nameEn = "English";
        public string nativeName = "English";
        public bool isRtl = false;
        public string fontResource = "Fonts/Metamorphous-Regular";
        public string bodyFontResource = "";
        public float fontScale = 1.0f;
        public string uiFile = "Localization/ui_en";
        public string cardsFile = "";
    }

    [Serializable]
    internal class LanguageManifestData
    {
        public string defaultLanguage = "en";
        public LanguageDefinition[] languages;
    }

    [Serializable]
    internal class KvEntry
    {
        public string k;
        public string v;
    }

    [Serializable]
    internal class UiLanguagePackData
    {
        public string code;
        public KvEntry[] keys;
        public KvEntry[] exact;
        public KvEntry[] terms;
    }

    /// <summary>
    /// Scalable Data-Driven Localization Engine (20+ Languages Ready).
    /// - Loads language manifest from Resources/Localization/languages.json
    /// - Loads UI packs from Resources/Localization/ui_&lt;code&gt;.json (keys + exact phrases + dynamic terms)
    /// - Loads Card packs from Resources/Data/cards_&lt;code&gt;.json
    /// - Automatic RTL Contextual Shaper + BiDi Reverser for RTL languages (Arabic, Persian, Urdu, etc.)
    /// - Responsive BestFit + Overflow guard so text never clips or vanishes on any screen resolution
    /// - Built-in Missing-String Collector writes any future untranslated strings to persistentDataPath
    /// </summary>
    public static class LocalizationManager
    {
        private const string PrefKey = "DeckOfVeils_Language";

        private static bool initialized = false;
        private static readonly List<LanguageDefinition> availableLanguages = new List<LanguageDefinition>();
        private static int currentLangIdx = 0;
        private static LanguageDefinition currentDef;

        private static readonly Dictionary<string, string> enFallbackKeys = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
        private static readonly Dictionary<string, string> activeKeys = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
        private static readonly Dictionary<string, string> activeExact = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
        private static readonly List<(string src, string dst)> activeTerms = new List<(string, string)>();
        private static readonly Dictionary<int, (string name, string desc)> activeCardMap = new Dictionary<int, (string, string)>();
        private static readonly Dictionary<string, string> cardEnNameToLocalName = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);

        private static readonly Dictionary<string, Font> fontCache = new Dictionary<string, Font>();
        private static readonly HashSet<string> loggedMissingStrings = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        private static LocalizationAutoUpdater runnerInstance;

        public static event Action OnLanguageChanged;

        public static IReadOnlyList<LanguageDefinition> AvailableLanguages
        {
            get { EnsureInitialized(); return availableLanguages; }
        }

        public static LanguageDefinition CurrentDef
        {
            get { EnsureInitialized(); return currentDef; }
        }

        public static string CurrentLanguageCode
        {
            get { EnsureInitialized(); return currentDef != null ? currentDef.code : "en"; }
        }

        public static GameLanguage CurrentLanguage
        {
            get
            {
                string code = CurrentLanguageCode;
                if (string.Equals(code, "en", StringComparison.OrdinalIgnoreCase)) return GameLanguage.English;
                if (string.Equals(code, "ar", StringComparison.OrdinalIgnoreCase)) return GameLanguage.Arabic;
                return GameLanguage.Other;
            }
        }

        public static bool IsEnglish => string.Equals(CurrentLanguageCode, "en", StringComparison.OrdinalIgnoreCase);
        public static bool IsLocalized => !IsEnglish;
        public static bool IsArabic => string.Equals(CurrentLanguageCode, "ar", StringComparison.OrdinalIgnoreCase);
        public static bool IsRtl => CurrentDef != null && CurrentDef.isRtl;
        public static FontStyle RecommendedBoldStyle => IsEnglish ? FontStyle.Bold : FontStyle.Normal;
        public static float ActiveFontScale => (CurrentDef != null && CurrentDef.fontScale > 0.1f) ? CurrentDef.fontScale : 1.0f;

        [Serializable]
        private class CardLocEntry
        {
            public int id;
            public string en;
            public string name;
            public string desc;
        }

        [Serializable]
        private class CardLocDatabase
        {
            public CardLocEntry[] cards;
        }

        private static void EnsureInitialized()
        {
            if (initialized) return;
            initialized = true;

            LoadManifest();
            LoadEnFallbackKeys();

            string saved = PlayerPrefs.GetString(PrefKey, "en");
            int idx = availableLanguages.FindIndex(l => string.Equals(l.code, saved, StringComparison.OrdinalIgnoreCase));
            if (idx < 0) idx = 0;

            ApplyLanguageByIndex(idx, savePref: false, fireEvent: false);
            EnsureRunner();
        }

        private static void LoadManifest()
        {
            availableLanguages.Clear();
            try
            {
                var asset = Resources.Load<TextAsset>("Localization/languages");
                if (asset != null && !string.IsNullOrEmpty(asset.text))
                {
                    var manifest = JsonUtility.FromJson<LanguageManifestData>(asset.text);
                    if (manifest != null && manifest.languages != null && manifest.languages.Length > 0)
                    {
                        availableLanguages.AddRange(manifest.languages);
                    }
                }
            }
            catch (Exception ex)
            {
                Debug.LogWarning($"[LocalizationManager] Failed to load Localization/languages.json: {ex.Message}");
            }

            if (availableLanguages.Count == 0)
            {
                availableLanguages.Add(new LanguageDefinition
                {
                    code = "en", nameEn = "English", nativeName = "English", isRtl = false,
                    fontResource = "Fonts/Metamorphous-Regular", bodyFontResource = "", fontScale = 1.0f,
                    uiFile = "Localization/ui_en", cardsFile = ""
                });
                availableLanguages.Add(new LanguageDefinition
                {
                    code = "ar", nameEn = "Arabic", nativeName = "العربية", isRtl = true,
                    fontResource = "Fonts/NotoNaskhArabic-Bold", bodyFontResource = "Fonts/NotoNaskhArabic-Bold", fontScale = 1.05f,
                    uiFile = "Localization/ui_ar", cardsFile = "Data/cards_ar"
                });
            }
        }

        private static void LoadEnFallbackKeys()
        {
            enFallbackKeys.Clear();
            var enAsset = Resources.Load<TextAsset>("Localization/ui_en");
            if (enAsset == null || string.IsNullOrEmpty(enAsset.text)) return;
            try
            {
                var pack = JsonUtility.FromJson<UiLanguagePackData>(enAsset.text);
                if (pack?.keys != null)
                {
                    foreach (var kv in pack.keys)
                        if (!string.IsNullOrEmpty(kv.k)) enFallbackKeys[kv.k] = kv.v ?? kv.k;
                }
            }
            catch (Exception ex)
            {
                Debug.LogWarning($"[LocalizationManager] Failed to parse ui_en.json: {ex.Message}");
            }
        }

        private static void ApplyLanguageByIndex(int idx, bool savePref, bool fireEvent)
        {
            if (availableLanguages.Count == 0) return;
            currentLangIdx = ((idx % availableLanguages.Count) + availableLanguages.Count) % availableLanguages.Count;
            currentDef = availableLanguages[currentLangIdx];

            activeKeys.Clear();
            activeExact.Clear();
            activeTerms.Clear();
            activeCardMap.Clear();
            cardEnNameToLocalName.Clear();
            loggedMissingStrings.Clear();

            // Load UI pack for selected language
            if (!string.IsNullOrEmpty(currentDef.uiFile))
            {
                var uiAsset = Resources.Load<TextAsset>(currentDef.uiFile);
                if (uiAsset != null && !string.IsNullOrEmpty(uiAsset.text))
                {
                    try
                    {
                        var pack = JsonUtility.FromJson<UiLanguagePackData>(uiAsset.text);
                        if (pack?.keys != null)
                            foreach (var kv in pack.keys)
                                if (!string.IsNullOrEmpty(kv.k)) activeKeys[kv.k] = kv.v ?? "";
                        if (pack?.exact != null)
                            foreach (var kv in pack.exact)
                                if (!string.IsNullOrEmpty(kv.k)) activeExact[kv.k] = kv.v ?? "";
                        if (pack?.terms != null)
                            foreach (var kv in pack.terms)
                                if (!string.IsNullOrEmpty(kv.k) && !string.IsNullOrEmpty(kv.v))
                                    activeTerms.Add((kv.k, kv.v));
                    }
                    catch (Exception ex)
                    {
                        Debug.LogWarning($"[LocalizationManager] Failed to load UI pack {currentDef.uiFile}: {ex.Message}");
                    }
                }
            }

            // Load Card translations pack for selected language
            if (!string.IsNullOrEmpty(currentDef.cardsFile))
            {
                var cardAsset = Resources.Load<TextAsset>(currentDef.cardsFile);
                if (cardAsset != null && !string.IsNullOrEmpty(cardAsset.text))
                {
                    try
                    {
                        var db = JsonUtility.FromJson<CardLocDatabase>(cardAsset.text);
                        if (db?.cards != null)
                            foreach (var c in db.cards)
                            {
                                activeCardMap[c.id] = (c.name ?? "", c.desc ?? "");
                                if (!string.IsNullOrEmpty(c.en) && !string.IsNullOrEmpty(c.name))
                                    cardEnNameToLocalName[c.en] = c.name;
                            }
                    }
                    catch (Exception ex)
                    {
                        Debug.LogWarning($"[LocalizationManager] Failed to load Card pack {currentDef.cardsFile}: {ex.Message}");
                    }
                }
            }

            if (savePref)
            {
                PlayerPrefs.SetString(PrefKey, currentDef.code);
                PlayerPrefs.Save();
            }

            Debug.Log($"🌐 [LocalizationManager] Active language: {currentDef.code} ({currentDef.nameEn}) | Keys: {activeKeys.Count} | Exact: {activeExact.Count} | Terms: {activeTerms.Count} | Cards: {activeCardMap.Count}");

            if (fireEvent)
            {
                EnsureRunner();
                OnLanguageChanged?.Invoke();
                runnerInstance?.ForceRefreshAllNow();
            }
        }

        public static void SetLanguageCode(string code)
        {
            EnsureInitialized();
            int idx = availableLanguages.FindIndex(l => string.Equals(l.code, code, StringComparison.OrdinalIgnoreCase));
            if (idx < 0 || idx == currentLangIdx) return;
            ApplyLanguageByIndex(idx, savePref: true, fireEvent: true);
        }

        public static void SetLanguage(GameLanguage lang)
        {
            SetLanguageCode(lang == GameLanguage.Arabic ? "ar" : "en");
        }

        /// <summary>
        /// Cycles cleanly through ALL languages registered in Resources/Localization/languages.json (supports 20+ languages).
        /// </summary>
        public static GameLanguage ToggleLanguage()
        {
            EnsureInitialized();
            if (availableLanguages.Count <= 1) return CurrentLanguage;
            ApplyLanguageByIndex(currentLangIdx + 1, savePref: true, fireEvent: true);
            return CurrentLanguage;
        }

        public static void EnsureRunner()
        {
            if (runnerInstance != null || !Application.isPlaying) return;
            var go = new GameObject("LocalizationAutoUpdater");
            UnityEngine.Object.DontDestroyOnLoad(go);
            runnerInstance = go.AddComponent<LocalizationAutoUpdater>();
        }

        private static Font LoadFontCached(string resourcePath)
        {
            if (string.IsNullOrEmpty(resourcePath)) return null;
            if (!fontCache.TryGetValue(resourcePath, out Font f) || f == null)
            {
                f = Resources.Load<Font>(resourcePath);
                fontCache[resourcePath] = f;
            }
            return f;
        }

        public static Font GetFontForLanguage(LanguageDefinition def, bool preferFantasy = true)
        {
            EnsureInitialized();
            if (def != null)
            {
                if (preferFantasy)
                {
                    string path = !string.IsNullOrEmpty(def.fontResource)
                        ? def.fontResource
                        : def.bodyFontResource;
                    if (!string.IsNullOrEmpty(path))
                    {
                        Font f = LoadFontCached(path);
                        if (f != null) return f;
                    }
                }
                else
                {
                    if (!string.IsNullOrEmpty(def.bodyFontResource))
                    {
                        Font f = LoadFontCached(def.bodyFontResource);
                        if (f != null) return f;
                    }
                    return Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
                }
            }
            if (preferFantasy)
            {
                Font fan = LoadFontCached("Fonts/Metamorphous-Regular");
                if (fan != null) return fan;
            }
            return Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
        }

        public static string FormatNativeName(LanguageDefinition def)
        {
            if (def == null) return "";
            string raw = string.IsNullOrEmpty(def.nativeName) ? def.nameEn : def.nativeName;
            return def.isRtl ? ShapeArabicMultiline(raw) : raw;
        }

        public static Font GetActiveFont(bool preferFantasy = true)
        {
            EnsureInitialized();
            return GetFontForLanguage(currentDef, preferFantasy);
        }

        public static string TRaw(string key, string fallbackEn = null)
        {
            EnsureInitialized();
            if (activeKeys.TryGetValue(key, out string val) && !string.IsNullOrEmpty(val))
            {
                return val;
            }
            if (enFallbackKeys.TryGetValue(key, out string enVal) && !string.IsNullOrEmpty(enVal))
            {
                return enVal;
            }
            return fallbackEn ?? key;
        }

        public static string T(string key, string fallbackEn = null)
        {
            string raw = TRaw(key, fallbackEn);
            return IsRtl ? ShapeArabicMultiline(raw) : raw;
        }

        public static string FormatText(string text)
        {
            if (string.IsNullOrEmpty(text)) return "";
            return IsRtl ? ShapeArabicMultiline(text) : text;
        }

        public static void ApplyToText(Text txt, string key, string fallbackEn = null, bool preferFantasy = true)
        {
            if (txt == null) return;
            txt.font = GetActiveFont(preferFantasy);
            if (!IsEnglish) txt.fontStyle = FontStyle.Normal;
            txt.text = T(key, fallbackEn);
        }

        public static string GetCardName(CardData card)
        {
            if (card == null) return "";
            EnsureInitialized();
            if (IsEnglish) return card.name ?? "";
            if (activeCardMap.TryGetValue(card.id, out var tr) && !string.IsNullOrEmpty(tr.name))
            {
                return IsRtl ? ShapeArabicMultiline(tr.name) : tr.name;
            }
            return card.name ?? "";
        }

        public static string GetCardDescriptionRaw(CardData card)
        {
            if (card == null) return "";
            EnsureInitialized();
            if (IsEnglish) return card.description ?? "";
            if (activeCardMap.TryGetValue(card.id, out var tr) && !string.IsNullOrEmpty(tr.desc))
                return tr.desc;
            return card.description ?? "";
        }

        private static string WrapColoredSection(string header, string body, string headerHex, string bodyHex, bool rtl, int wrapChars)
        {
            var sb = new StringBuilder();
            if (!string.IsNullOrEmpty(header))
            {
                string hOut = rtl ? ShapeArabicLine(header) : header;
                sb.Append($"<color={headerHex}><b>{hOut}</b></color>");
            }
            if (!string.IsNullOrEmpty(body))
            {
                if (sb.Length > 0) sb.Append('\n');
                string shaped = rtl ? WrapAndShapeRtl(body, wrapChars) : body;
                string[] lines = shaped.Split('\n');
                for (int i = 0; i < lines.Length; i++)
                {
                    if (i > 0) sb.Append('\n');
                    sb.Append($"<color={bodyHex}>{lines[i]}</color>");
                }
            }
            return sb.ToString();
        }

        private static string FormatLocalizedCardRichText(CardData card, string raw, string evoPrefix, bool rtl, int wrapChars)
        {
            var sections = new List<string>();
            bool isAr = IsArabic;

            if (!string.IsNullOrEmpty(evoPrefix))
            {
                string[] evoLines = evoPrefix.Replace("\r\n", "\n").Split('\n');
                string evoHdr = evoLines.Length > 0 ? evoLines[0].Trim() : "";
                string evoBody = evoLines.Length > 1 ? string.Join("\n", evoLines, 1, evoLines.Length - 1).Trim() : "";
                sections.Add(WrapColoredSection(evoHdr, evoBody, "#FDE047", "#CBD5E1", rtl, wrapChars));
            }

            string text = (raw ?? "").Replace("\r\n", "\n").Trim();
            if (card.cardType == CardType.Covenant)
            {
                // Split Restriction vs Covenant cleanly
                string covMarker = isAr ? "العهد:" : "Covenant:";
                int covIdx = text.IndexOf(covMarker, StringComparison.OrdinalIgnoreCase);
                if (covIdx > 0)
                {
                    string restPart = text.Substring(0, covIdx).Trim();
                    restPart = Regex.Replace(restPart, @"^(?:القيد|القيود|Restriction|Self-Restriction)\s*:\s*", "", RegexOptions.IgnoreCase).Trim();
                    string covPart = text.Substring(covIdx + covMarker.Length).Trim();
                    sections.Add(WrapColoredSection(isAr ? "القيد:" : "RESTRICTION:", restPart, "#FF5C5C", "#FFE4E4", rtl, wrapChars));
                    sections.Add(WrapColoredSection(isAr ? "العهد:" : "COVENANT:", covPart, "#F2CE7E", "#FFF8E1", rtl, wrapChars));
                    return string.Join("\n", sections);
                }
                sections.Add(WrapColoredSection(isAr ? "عهد المذبح:" : "COVENANT:", text, "#F2CE7E", "#FFF8E1", rtl, wrapChars));
                return string.Join("\n", sections);
            }
            if (card.cardType == CardType.Spell)
            {
                sections.Add(WrapColoredSection(isAr ? "تأثير التعويذة:" : "SPELL:", text, "#D8B8FF", "#EEF2F7", rtl, wrapChars));
                return string.Join("\n", sections);
            }
            if (card.cardType == CardType.Leader)
            {
                sections.Add(WrapColoredSection(isAr ? "هالة القائد:" : "COMMANDER AURA:", text, "#F2CE7E", "#EEF2F7", rtl, wrapChars));
                return string.Join("\n", sections);
            }
            if (card.cardType == CardType.Environment)
            {
                sections.Add(WrapColoredSection(isAr ? "ساحة المعركة:" : "ARENA:", text, "#68E89B", "#EEF2F7", rtl, wrapChars));
                return string.Join("\n", sections);
            }

            // Monster / Barrier / Evolver: split Passive 1, Passive 2, Active 1, Active 2, Stance A, Stance B with distinct colors!
            string norm = text.Replace(" || ", "\n");
            string[] linesRaw = norm.Split(new[] { '\n' }, StringSplitOptions.RemoveEmptyEntries);
            int passiveCount = 0;
            int activeCount = 0;

            for (int li = 0; li < linesRaw.Length; li++)
            {
                string line = linesRaw[li].Trim();
                if (string.IsNullOrEmpty(line)) continue;

                bool isActiveBlock = Regex.IsMatch(line, @"^(?:المهارة النشطة|المهارات النشطة|Active|Actives)\s*:", RegexOptions.IgnoreCase)
                                     || line.StartsWith("[");
                if (isActiveBlock)
                {
                    string body = Regex.Replace(line, @"^(?:المهارة النشطة|المهارات النشطة|Active|Actives)\s*:\s*", "", RegexOptions.IgnoreCase).Trim();
                    string[] subActs = body.Split(new[] { " | " }, StringSplitOptions.RemoveEmptyEntries);
                    for (int a = 0; a < subActs.Length; a++)
                    {
                        string seg = subActs[a].Trim();
                        if (string.IsNullOrEmpty(seg)) continue;
                        activeCount++;
                        string hdrHex = activeCount == 1 ? "#38E1FF" : "#FF6B81";
                        string bodyHex = activeCount == 1 ? "#E2F6FF" : "#FFEBEF";
                        string lbl = isAr
                            ? (subActs.Length > 1 || activeCount > 1 ? $"المهارة النشطة {activeCount}:" : "المهارة النشطة:")
                            : (subActs.Length > 1 || activeCount > 1 ? $"ACTIVE {activeCount}:" : "ACTIVE:");
                        sections.Add(WrapColoredSection(lbl, seg, hdrHex, bodyHex, rtl, wrapChars));
                    }
                    continue;
                }

                string pBody = Regex.Replace(line, @"^(?:القدرات الكامنة|القدرة الكامنة|القدرات السلبية|المهارات الأساسية|العناصر السلبية|السلبيين|Passives?)\s*:\s*", "", RegexOptions.IgnoreCase).Trim();
                string[] subParts = pBody.Split(new[] { " | " }, StringSplitOptions.RemoveEmptyEntries);
                int totalPassivesInLine = 0;
                for (int k = 0; k < subParts.Length; k++)
                {
                    string tk = subParts[k].Trim();
                    if (!string.IsNullOrEmpty(tk)
                        && !Regex.IsMatch(tk, @"^(?:الخيار المخفي|الموقف المخفي|Hidden Stance)\s*(?:A|B|أ|ب)\s*:", RegexOptions.IgnoreCase)
                        && !Regex.IsMatch(tk, @"^(?:المهارة النشطة|Active)\s*:", RegexOptions.IgnoreCase))
                        totalPassivesInLine++;
                }

                for (int p = 0; p < subParts.Length; p++)
                {
                    string seg = subParts[p].Trim();
                    if (string.IsNullOrEmpty(seg)) continue;

                    if (Regex.IsMatch(seg, @"^(?:الخيار المخفي|الموقف المخفي|Hidden Stance)\s*(?:A|أ)\s*:", RegexOptions.IgnoreCase))
                    {
                        string rest = Regex.Replace(seg, @"^(?:الخيار المخفي|الموقف المخفي|Hidden Stance)\s*(?:A|أ)\s*:\s*", "", RegexOptions.IgnoreCase).Trim();
                        sections.Add(WrapColoredSection(isAr ? "الخيار المخفي A:" : "STANCE A:", rest, "#C4B5FD", "#F3E8FF", rtl, wrapChars));
                    }
                    else if (Regex.IsMatch(seg, @"^(?:الخيار المخفي|الموقف المخفي|Hidden Stance)\s*(?:B|ب)\s*:", RegexOptions.IgnoreCase))
                    {
                        string rest = Regex.Replace(seg, @"^(?:الخيار المخفي|الموقف المخفي|Hidden Stance)\s*(?:B|ب)\s*:\s*", "", RegexOptions.IgnoreCase).Trim();
                        sections.Add(WrapColoredSection(isAr ? "الخيار المخفي B:" : "STANCE B:", rest, "#FBBF24", "#FEF3C7", rtl, wrapChars));
                    }
                    else if (Regex.IsMatch(seg, @"^(?:المهارة النشطة|Active)\s*:", RegexOptions.IgnoreCase))
                    {
                        string rest = Regex.Replace(seg, @"^(?:المهارة النشطة|Active)\s*:\s*", "", RegexOptions.IgnoreCase).Trim();
                        activeCount++;
                        string hdrHex = activeCount == 1 ? "#38E1FF" : "#FF6B81";
                        string bodyHex = activeCount == 1 ? "#E2F6FF" : "#FFEBEF";
                        string lbl = isAr
                            ? (activeCount > 1 ? $"المهارة النشطة {activeCount}:" : "المهارة النشطة:")
                            : (activeCount > 1 ? $"ACTIVE {activeCount}:" : "ACTIVE:");
                        sections.Add(WrapColoredSection(lbl, rest, hdrHex, bodyHex, rtl, wrapChars));
                    }
                    else
                    {
                        passiveCount++;
                        string hdrHex = passiveCount == 1 ? "#FFD866" : "#F59E0B";
                        string bodyHex = passiveCount == 1 ? "#FFFFFF" : "#F8FAFC";
                        bool multiPassive = totalPassivesInLine > 1 || passiveCount > 1;
                        string lbl = isAr
                            ? (multiPassive ? $"القدرة الكامنة {passiveCount}:" : "القدرة الكامنة:")
                            : (multiPassive ? $"PASSIVE {passiveCount}:" : "PASSIVE:");
                        sections.Add(WrapColoredSection(lbl, seg, hdrHex, bodyHex, rtl, wrapChars));
                    }
                }
            }

            return string.Join("\n", sections);
        }

        /// <summary>
        /// Adaptive card description formatter: color-codes Passive 1/2, Active 1/2, Stance A/B,
        /// Covenant & Spell sections in ALL languages (LTR & RTL), measures real box width for
        /// full-width RTL wrapping, and scales font size smoothly up to a clear comfortable cap.
        /// </summary>
        public static void ApplyAdaptiveCardDescription(Text target, CardData card, int shortMaxSize = 20, int medMaxSize = 19, int longMaxSize = 18, int minSize = 12, MonsterInstance instance = null)
        {
            if (target == null || card == null) return;
            target.font = GetActiveFont(false);
            target.fontStyle = FontStyle.Normal;
            target.supportRichText = true;
            target.horizontalOverflow = HorizontalWrapMode.Wrap;
            target.verticalOverflow = VerticalWrapMode.Truncate;
            target.resizeTextForBestFit = true;

            bool isMobile = MonsterCardGame.UI.UILayoutProfile.IsMobile;
            int capMax = isMobile ? 27 : 20;
            int capMin = isMobile ? 15 : 12;

            string raw = GetCardDescriptionRaw(card);
            string evoPrefix = MonsterCardGame.UI.BattleUIManager.FormatEvolutionPrefixLocalized(card, instance);
            int totalLen = raw.Length + (evoPrefix != null ? evoPrefix.Length : 0);

            // Compute exact RTL wrap width from the actual pixel width of the reading box so text ALWAYS spans 100% width!
            float boxW = target.rectTransform != null ? target.rectTransform.rect.width : 0f;
            float estFont = totalLen <= 160 ? capMax : (totalLen <= 320 ? (capMax + capMin) * 0.55f : capMin + 2f);
            int wrapChars;
            if (boxW > 80f)
            {
                wrapChars = Mathf.Clamp(Mathf.FloorToInt(boxW / (0.47f * estFont)), 40, 74);
            }
            else
            {
                wrapChars = totalLen <= 160 ? 48 : (totalLen <= 320 ? 58 : 68);
            }

            string rich = FormatLocalizedCardRichText(card, raw, evoPrefix, IsRtl, wrapChars);

            target.alignment = IsRtl ? TextAnchor.UpperRight : TextAnchor.UpperLeft;
            target.lineSpacing = IsRtl ? 0.98f : 1.12f;
            target.resizeTextMinSize = capMin;
            target.resizeTextMaxSize = capMax;
            target.fontSize = capMax;
            target.text = rich;
        }

        public static string GetCardDescription(CardData card, int maxCharsPerLine = 42)
        {
            if (card == null) return "";
            EnsureInitialized();
            if (IsEnglish) return card.description ?? "";
            if (activeCardMap.TryGetValue(card.id, out var tr) && !string.IsNullOrEmpty(tr.desc))
            {
                return IsRtl ? WrapAndShapeRtl(tr.desc, maxCharsPerLine) : tr.desc;
            }
            return card.description ?? "";
        }

        /// <summary>
        /// Word-wraps RTL text BEFORE shaping & reversing each line so Unity Legacy UI.Text
        /// displays multi-line Arabic paragraphs in the true top-to-bottom reading order!
        /// </summary>
        public static string WrapAndShapeRtl(string input, int maxCharsPerLine = 42)
        {
            if (string.IsNullOrEmpty(input)) return "";
            if (maxCharsPerLine < 16) maxCharsPerLine = 42;
            string[] paragraphs = input.Replace("\r\n", "\n").Split('\n');
            var outLines = new List<string>(paragraphs.Length * 2);
            for (int p = 0; p < paragraphs.Length; p++)
            {
                string para = paragraphs[p].Trim();
                if (string.IsNullOrEmpty(para))
                {
                    outLines.Add("");
                    continue;
                }
                if (para.Length <= maxCharsPerLine)
                {
                    outLines.Add(ShapeArabicLine(para));
                    continue;
                }
                string[] words = para.Split(' ');
                var curLine = new StringBuilder(maxCharsPerLine + 8);
                for (int w = 0; w < words.Length; w++)
                {
                    string word = words[w];
                    if (string.IsNullOrEmpty(word)) continue;
                    if (curLine.Length > 0 && curLine.Length + 1 + word.Length > maxCharsPerLine)
                    {
                        outLines.Add(ShapeArabicLine(curLine.ToString()));
                        curLine.Clear();
                    }
                    if (curLine.Length > 0) curLine.Append(' ');
                    curLine.Append(word);
                }
                if (curLine.Length > 0)
                {
                    outLines.Add(ShapeArabicLine(curLine.ToString()));
                }
            }
            return string.Join("\n", outLines);
        }

        public static bool ContainsAnyArabic(string s)
        {
            if (string.IsNullOrEmpty(s)) return false;
            for (int i = 0; i < s.Length; i++)
            {
                char c = s[i];
                if ((c >= 0x0600 && c <= 0x06FF) || (c >= 0xFE70 && c <= 0xFEFF) || (c >= 0xFB50 && c <= 0xFDFF))
                    return true;
            }
            return false;
        }

        private static bool ContainsLatinLetters(string s)
        {
            if (string.IsNullOrEmpty(s)) return false;
            for (int i = 0; i < s.Length; i++)
            {
                char c = s[i];
                if ((c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z')) return true;
            }
            return false;
        }

        private static string StripTagsAndLeadingDecor(string s)
        {
            if (string.IsNullOrEmpty(s)) return "";
            string clean = Regex.Replace(s, "<[^>]+>", "").Trim();
            int start = 0;
            while (start < clean.Length && !char.IsLetterOrDigit(clean[start]) && clean[start] != '+')
                start++;
            return clean.Substring(start).Trim();
        }

        /// <summary>
        /// Universal data-driven auto-translator for ANY loaded non-English language pack (ui_&lt;code&gt;.json).
        /// 1. Exact phrase match (raw or decor-stripped)
        /// 2. Ordered dynamic term replacements (for formatted HUD/Gallery/Battle strings)
        /// 3. Logs any still-untranslated English string once to persistentDataPath for easy 20+ language maintenance.
        /// </summary>
        public static bool TryTranslateDynamicText(string rawEn, out string result)
        {
            result = null;
            EnsureInitialized();
            if (IsEnglish || string.IsNullOrEmpty(rawEn)) return false;
            if (IsRtl && ContainsAnyArabic(rawEn)) return false;

            string trimmed = rawEn.Trim();
            if (activeExact.TryGetValue(trimmed, out string exactMatch))
            {
                result = IsRtl ? ShapeArabicMultiline(exactMatch) : exactMatch;
                return true;
            }

            string stripped = StripTagsAndLeadingDecor(trimmed);
            if (!string.IsNullOrEmpty(stripped) && activeExact.TryGetValue(stripped, out string strippedMatch))
            {
                result = IsRtl ? ShapeArabicMultiline(strippedMatch) : strippedMatch;
                return true;
            }

            // Direct Card English Name -> Localized Card Name match (covers Leader altars, hand cards, tooltips!)
            if (!string.IsNullOrEmpty(stripped) && cardEnNameToLocalName.TryGetValue(stripped, out string cardLocName))
            {
                result = IsRtl ? ShapeArabicMultiline(cardLocName) : cardLocName;
                return true;
            }

            // Dynamic tier badge (e.g., T1..T7)
            if (stripped.Length == 2 && (stripped[0] == 'T' || stripped[0] == 't') && char.IsDigit(stripped[1]) && IsArabic)
            {
                result = ShapeArabicMultiline("رتبة " + stripped[1]);
                return true;
            }

            // Apply ordered dynamic phrase & term replacements from ui_<code>.json
            string work = Regex.Replace(trimmed, "<[^>]+>", "");
            bool changed = false;
            for (int i = 0; i < activeTerms.Count; i++)
            {
                var (src, dst) = activeTerms[i];
                if (work.IndexOf(src, StringComparison.OrdinalIgnoreCase) < 0) continue;

                if (src.Length <= 4 && !src.Contains(" ") && !src.Contains(":"))
                {
                    string replaced = Regex.Replace(work, $@"\b{Regex.Escape(src)}\b", dst, RegexOptions.IgnoreCase);
                    if (replaced != work) { work = replaced; changed = true; }
                }
                else
                {
                    string replaced = Regex.Replace(work, Regex.Escape(src), dst, RegexOptions.IgnoreCase);
                    if (replaced != work) { work = replaced; changed = true; }
                }
            }

            if (changed)
            {
                result = IsRtl ? ShapeArabicMultiline(work) : work;
                return true;
            }

            // Record any remaining untranslated English UI string once for future translation updates
            if (ContainsLatinLetters(stripped) && stripped.Length >= 3 && stripped.Length <= 140)
            {
                RecordMissingString(stripped);
            }
            return false;
        }

        private static void RecordMissingString(string text)
        {
            if (!loggedMissingStrings.Add(text)) return;
            try
            {
                string dir = Path.Combine(Application.persistentDataPath, "Localization");
                Directory.CreateDirectory(dir);
                string file = Path.Combine(dir, $"missing_{CurrentLanguageCode}.txt");
                File.AppendAllText(file, text + Environment.NewLine, Encoding.UTF8);
            }
            catch { }
        }

        // =========================================================================
        // PURE-C# ARABIC CONTEXTUAL SHAPER + RTL BIDI REVERSER (FOR UNITY LEGACY TEXT)
        // =========================================================================
        private static readonly Dictionary<char, char[]> ArabicForms = new Dictionary<char, char[]>
        {
            ['\u0621'] = new[] { '\uFE80', '\uFE80', '\0', '\0' },
            ['\u0622'] = new[] { '\uFE81', '\uFE82', '\0', '\0' },
            ['\u0623'] = new[] { '\uFE83', '\uFE84', '\0', '\0' },
            ['\u0624'] = new[] { '\uFE85', '\uFE86', '\0', '\0' },
            ['\u0625'] = new[] { '\uFE87', '\uFE88', '\0', '\0' },
            ['\u0626'] = new[] { '\uFE89', '\uFE8A', '\uFE8B', '\uFE8C' },
            ['\u0627'] = new[] { '\uFE8D', '\uFE8E', '\0', '\0' },
            ['\u0628'] = new[] { '\uFE8F', '\uFE90', '\uFE91', '\uFE92' },
            ['\u0629'] = new[] { '\uFE93', '\uFE94', '\0', '\0' },
            ['\u062A'] = new[] { '\uFE95', '\uFE96', '\uFE97', '\uFE98' },
            ['\u062B'] = new[] { '\uFE99', '\uFE9A', '\uFE9B', '\uFE9C' },
            ['\u062C'] = new[] { '\uFE9D', '\uFE9E', '\uFE9F', '\uFEA0' },
            ['\u062D'] = new[] { '\uFEA1', '\uFEA2', '\uFEA3', '\uFEA4' },
            ['\u062E'] = new[] { '\uFEA5', '\uFEA6', '\uFEA7', '\uFEA8' },
            ['\u062F'] = new[] { '\uFEA9', '\uFEAA', '\0', '\0' },
            ['\u0630'] = new[] { '\uFEAB', '\uFEAC', '\0', '\0' },
            ['\u0631'] = new[] { '\uFEAD', '\uFEAE', '\0', '\0' },
            ['\u0632'] = new[] { '\uFEAF', '\uFEB0', '\0', '\0' },
            ['\u0633'] = new[] { '\uFEB1', '\uFEB2', '\uFEB3', '\uFEB4' },
            ['\u0634'] = new[] { '\uFEB5', '\uFEB6', '\uFEB7', '\uFEB8' },
            ['\u0635'] = new[] { '\uFEB9', '\uFEBA', '\uFEBB', '\uFEBC' },
            ['\u0636'] = new[] { '\uFEBD', '\uFEBE', '\uFEBF', '\uFEC0' },
            ['\u0637'] = new[] { '\uFEC1', '\uFEC2', '\uFEC3', '\uFEC4' },
            ['\u0638'] = new[] { '\uFEC5', '\uFEC6', '\uFEC7', '\uFEC8' },
            ['\u0639'] = new[] { '\uFEC9', '\uFECA', '\uFECB', '\uFECC' },
            ['\u063A'] = new[] { '\uFECD', '\uFECE', '\uFECF', '\uFED0' },
            ['\u0640'] = new[] { '\u0640', '\u0640', '\u0640', '\u0640' },
            ['\u0641'] = new[] { '\uFED1', '\uFED2', '\uFED3', '\uFED4' },
            ['\u0642'] = new[] { '\uFED5', '\uFED6', '\uFED7', '\uFED8' },
            ['\u0643'] = new[] { '\uFED9', '\uFEDA', '\uFEDB', '\uFEDC' },
            ['\u0644'] = new[] { '\uFEDD', '\uFEDE', '\uFEDF', '\uFEE0' },
            ['\u0645'] = new[] { '\uFEE1', '\uFEE2', '\uFEE3', '\uFEE4' },
            ['\u0646'] = new[] { '\uFEE5', '\uFEE6', '\uFEE7', '\uFEE8' },
            ['\u0647'] = new[] { '\uFEE9', '\uFEEA', '\uFEEB', '\uFEEC' },
            ['\u0648'] = new[] { '\uFEED', '\uFEEE', '\0', '\0' },
            ['\u0649'] = new[] { '\uFEEF', '\uFEF0', '\0', '\0' },
            ['\u064A'] = new[] { '\uFEF1', '\uFEF2', '\uFEF3', '\uFEF4' },
        };

        private static bool IsArabicLetter(char c) => ArabicForms.ContainsKey(c);
        private static bool ConnectsLeft(char c) => ArabicForms.TryGetValue(c, out var f) && f[2] != '\0';
        private static bool IsTashkeel(char c) => c >= '\u064B' && c <= '\u065F';

        public static string ShapeArabicMultiline(string input)
        {
            if (string.IsNullOrEmpty(input)) return "";
            if (!input.Contains("\n")) return ShapeArabicLine(input);
            string[] lines = input.Split('\n');
            for (int i = 0; i < lines.Length; i++)
                lines[i] = ShapeArabicLine(lines[i]);
            return string.Join("\n", lines);
        }

        private static string ShapeArabicLine(string line)
        {
            if (string.IsNullOrEmpty(line)) return "";

            // Guard against double-shaping/double-reversing already-shaped Arabic presentation forms
            bool hasUnshapedArabic = false;
            for (int i = 0; i < line.Length; i++)
            {
                char ch = line[i];
                if (ch >= '\uFE70' && ch <= '\uFEFF') return line;
                if (IsArabicLetter(ch)) hasUnshapedArabic = true;
            }
            if (!hasUnshapedArabic) return line;

            var shaped = new List<char>(line.Length);
            for (int i = 0; i < line.Length; i++)
            {
                char c = line[i];
                if (IsTashkeel(c)) continue;
                // Strip unsupported Unicode emojis & symbol glyphs (prevents broken diamond boxes in Arabic fonts)
                if (char.IsSurrogate(c) || (c >= '\u2600' && c <= '\u27BF') || (c >= '\uFE00' && c <= '\uFE0F'))
                    continue;

                // Lam-Alef ligatures
                if (c == '\u0644' && i + 1 < line.Length)
                {
                    char next = line[i + 1];
                    char ligIso = '\0', ligFin = '\0';
                    if (next == '\u0627') { ligIso = '\uFEFB'; ligFin = '\uFEFC'; }
                    else if (next == '\u0623') { ligIso = '\uFEF7'; ligFin = '\uFEF8'; }
                    else if (next == '\u0625') { ligIso = '\uFEF9'; ligFin = '\uFEFA'; }
                    else if (next == '\u0622') { ligIso = '\uFEF5'; ligFin = '\uFEF6'; }
                    if (ligIso != '\0')
                    {
                        bool prevConn = FindPrevLetter(line, i, out char prev) && ConnectsLeft(prev);
                        shaped.Add(prevConn ? ligFin : ligIso);
                        i++;
                        continue;
                    }
                }

                if (ArabicForms.TryGetValue(c, out var forms))
                {
                    bool prevConn = FindPrevLetter(line, i, out char prev) && ConnectsLeft(prev);
                    bool nextConn = FindNextLetter(line, i, out char next) && IsArabicLetter(next) && forms[2] != '\0';
                    char outChar = (prevConn, nextConn) switch
                    {
                        (true, true) => forms[3] != '\0' ? forms[3] : forms[1],
                        (true, false) => forms[1],
                        (false, true) => forms[2],
                        _ => forms[0]
                    };
                    shaped.Add(outChar);
                }
                else
                {
                    if (c == '(') shaped.Add(')');
                    else if (c == ')') shaped.Add('(');
                    else if (c == '[') shaped.Add(']');
                    else if (c == ']') shaped.Add('[');
                    else shaped.Add(c);
                }
            }

            var result = new StringBuilder(shaped.Count);
            int idx = shaped.Count - 1;
            while (idx >= 0)
            {
                if (IsLtrRunChar(shaped[idx]))
                {
                    int end = idx;
                    while (idx >= 0 && IsLtrRunChar(shaped[idx])) idx--;
                    for (int k = idx + 1; k <= end; k++) result.Append(shaped[k]);
                }
                else
                {
                    result.Append(shaped[idx]);
                    idx--;
                }
            }
            return result.ToString();
        }

        private static bool FindPrevLetter(string s, int i, out char prev)
        {
            for (int k = i - 1; k >= 0; k--)
            {
                if (IsTashkeel(s[k])) continue;
                prev = s[k];
                return true;
            }
            prev = '\0';
            return false;
        }

        private static bool FindNextLetter(string s, int i, out char next)
        {
            for (int k = i + 1; k < s.Length; k++)
            {
                if (IsTashkeel(s[k])) continue;
                next = s[k];
                return true;
            }
            next = '\0';
            return false;
        }

        private static bool IsLtrRunChar(char c)
        {
            return (c >= '0' && c <= '9') || (c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z') ||
                   c == '+' || c == '-' || c == '%' || c == '.' || c == '/' || c == '#' || c == '_';
        }
    }

    /// <summary>
    /// Persistent runtime localization scanner supporting 20+ languages.
    /// Automatically translates every active UI.Text via the loaded language pack (ui_&lt;code&gt;.json),
    /// applies the language's font &amp; responsive BestFit scale, and cleanly restores original English when switching back.
    /// </summary>
    public class LocalizationAutoUpdater : MonoBehaviour
    {
        private class TextSnapshot
        {
            public string origText;
            public Font origFont;
            public int origFontSize;
            public FontStyle origFontStyle;
            public bool origBestFit;
            public int origMinSize;
            public int origMaxSize;
            public VerticalWrapMode origVOverflow;
            public string lastAppliedText;
            public string lastLangCode;
            public bool wasLocalized = false;
        }

        private readonly Dictionary<Text, TextSnapshot> snapshots = new Dictionary<Text, TextSnapshot>(256);
        private float nextScanTime = 0f;

        private void Update()
        {
            if (Time.unscaledTime < nextScanTime) return;
            nextScanTime = Time.unscaledTime + 0.25f;
            if (!LocalizationManager.IsEnglish)
            {
                ScanAndApply(false);
            }
        }

        public void ForceRefreshAllNow()
        {
            ScanAndApply(true);
        }

        private void ScanAndApply(bool forceAll)
        {
            bool isEn = LocalizationManager.IsEnglish;
            string langCode = LocalizationManager.CurrentLanguageCode;
            Font langFont = isEn ? null : LocalizationManager.GetActiveFont(false);
            float fontScale = LocalizationManager.ActiveFontScale;
            bool isRtl = LocalizationManager.IsRtl;

            Text[] allTexts = Resources.FindObjectsOfTypeAll<Text>();
            for (int i = 0; i < allTexts.Length; i++)
            {
                Text t = allTexts[i];
                if (t == null || !t.gameObject.scene.IsValid()) continue;
                // Preserve each Language Picker option's own native font & native name across all language switches
                if (t.transform.parent != null && t.transform.parent.name.StartsWith("BtnLang_", StringComparison.Ordinal)) continue;
                // NEVER strip RichText <color> tags or overwrite typography on managed Card Inspector description boxes!
                if (t.name == "DetailDesc") continue;

                if (!snapshots.TryGetValue(t, out var snap))
                {
                    snap = new TextSnapshot
                    {
                        origText = t.text,
                        origFont = t.font,
                        origFontSize = t.fontSize,
                        origFontStyle = t.fontStyle,
                        origBestFit = t.resizeTextForBestFit,
                        origMinSize = t.resizeTextMinSize,
                        origMaxSize = t.resizeTextMaxSize,
                        origVOverflow = t.verticalOverflow
                    };
                    snapshots[t] = snap;
                }

                if (isEn)
                {
                    if (snap.wasLocalized)
                    {
                        if (snap.origFont != null && t.font != snap.origFont) t.font = snap.origFont;
                        if (snap.origFontSize > 0) t.fontSize = snap.origFontSize;
                        t.fontStyle = snap.origFontStyle;
                        t.resizeTextForBestFit = snap.origBestFit;
                        t.resizeTextMinSize = snap.origMinSize;
                        t.resizeTextMaxSize = snap.origMaxSize;
                        t.verticalOverflow = snap.origVOverflow;
                        if (t.text == snap.lastAppliedText && !string.IsNullOrEmpty(snap.origText))
                        {
                            t.text = snap.origText;
                        }
                        snap.wasLocalized = false;
                        snap.lastLangCode = "en";
                    }
                    continue;
                }

                // Switching from one non-English language to another: restore original English source first
                if (snap.wasLocalized && snap.lastLangCode != langCode && t.text == snap.lastAppliedText && !string.IsNullOrEmpty(snap.origText))
                {
                    t.text = snap.origText;
                }

                string cur = t.text ?? "";
                bool alreadyLocalized = (isRtl && LocalizationManager.ContainsAnyArabic(cur)) ||
                                        (snap.wasLocalized && snap.lastLangCode == langCode && cur == snap.lastAppliedText);

                if (!alreadyLocalized)
                {
                    if (cur != snap.lastAppliedText)
                    {
                        snap.origText = cur;
                    }
                    if (LocalizationManager.TryTranslateDynamicText(cur, out string translated))
                    {
                        t.text = translated;
                        snap.lastAppliedText = translated;
                        cur = translated;
                        alreadyLocalized = true;
                    }
                }

                // Enforce the exact chosen language font across EVERY Text in the entire game (100% unified!)
                if (langFont != null && (t.font != langFont || t.fontStyle != FontStyle.Normal))
                {
                    t.font = langFont;
                    t.fontStyle = FontStyle.Normal;
                }

                if (alreadyLocalized)
                {
                    if (forceAll || !snap.wasLocalized || snap.lastLangCode != langCode)
                    {
                        if (!cur.Contains("\n"))
                        {
                            int baseSize = snap.origFontSize > 0 ? snap.origFontSize : t.fontSize;
                            int scaled = Mathf.Clamp(Mathf.RoundToInt(baseSize * fontScale), 9, 96);
                            t.fontSize = scaled;
                            t.resizeTextForBestFit = true;
                            t.resizeTextMinSize = Mathf.Clamp(Mathf.RoundToInt(baseSize * 0.65f), 8, scaled);
                            t.resizeTextMaxSize = scaled;
                            t.verticalOverflow = VerticalWrapMode.Overflow;
                        }
                        snap.lastLangCode = langCode;
                        snap.wasLocalized = true;
                    }
                }
                else if (forceAll || !snap.wasLocalized)
                {
                    snap.lastLangCode = langCode;
                    snap.wasLocalized = true;
                }
            }
        }
    }
}
