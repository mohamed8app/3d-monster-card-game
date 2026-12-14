using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;
using UnityEngine.EventSystems;
using MonsterCardGame.Audio;
using MonsterCardGame.Core;
using MonsterCardGame.Data;
using MonsterCardGame.Utils;

namespace MonsterCardGame.UI
{
    /// <summary>
    /// Full-Screen Main Menu & Comprehensive Card Gallery / Asset Inspector (All-English UI).
    /// Displays all cards (Monsters, Spells, Environments Lv1-3, Commander Spirits)
    /// with category/element/clan/completion filters and side-by-side Hand + Battlefield previews.
    /// Waits for player to click START GAME before starting the battle match.
    /// </summary>
    public class CardGalleryUIManager : MonoBehaviour
    {
        public static CardGalleryUIManager Instance { get; private set; }

        public enum TypeFilter
        {
            All,
            Monsters,
            Spells,
            Covenants,
            Environments,
            Leaders
        }

        public enum ArtStatusFilter
        {
            All,
            HasArt,
            MissingArt,
            Has25D
        }

        public enum GalleryViewMode
        {
            BothHandAndField,
            HandOnly,
            FieldOnly
        }

        private GameObject battleScreenRoot;
        private GameObject mainMenuOverlay;
        private GameObject galleryOverlay;
        private GameObject modelPickerOverlay;
        public bool IsAnyOverlayActive =>
            (mainMenuOverlay != null && mainMenuOverlay.activeInHierarchy) ||
            (galleryOverlay != null && galleryOverlay.activeInHierarchy) ||
            (deckBuilderOverlay != null && deckBuilderOverlay.activeInHierarchy) ||
            (modelPickerOverlay != null && modelPickerOverlay.activeInHierarchy);
        private Text mainMenuStatsText;
        private Text startBtnLabelText;
        private Text opponentStatusText;
        private Text playerDeckStatusText;

        // Multi-language UI registry (English default + full Arabic toggle)
        private readonly List<(Text txt, string key, bool preferFantasy)> localizedTexts = new List<(Text, string, bool)>();
        private Action refreshSettingsLocalizationHook;

        private Text RegisterLoc(Text txt, string key, bool preferFantasy = true)
        {
            if (txt == null || string.IsNullOrEmpty(key)) return txt;
            localizedTexts.Add((txt, key, preferFantasy));
            LocalizationManager.ApplyToText(txt, key, txt.text, preferFantasy);
            return txt;
        }

        public void RefreshAllLocalizedUI()
        {
            LocalizationManager.EnsureRunner();
            for (int i = 0; i < localizedTexts.Count; i++)
            {
                var item = localizedTexts[i];
                if (item.txt != null)
                {
                    LocalizationManager.ApplyToText(item.txt, item.key, item.txt.text, item.preferFantasy);
                }
            }
            refreshSettingsLocalizationHook?.Invoke();
            RefreshOpponentAndDeckBadges();
            if (selectedCard != null) SelectCardForInspector(selectedCard);
            if (galleryOverlay != null && galleryOverlay.activeInHierarchy) PopulateGridPage();
            if (deckBuilderOverlay != null && deckBuilderOverlay.activeInHierarchy) PopulateDeckBuilderCatalog();
        }

        // 42-Model Picker Modal state & references
        private enum ModelPickerMode { OpponentBrainAndDeck, PlayerDeckOnly }
        private ModelPickerMode modelPickerMode = ModelPickerMode.OpponentBrainAndDeck;
        private string modelPickerCategoryFilter = "All";
        private string modelPickerPreviewId = "style_pyro";
        private bool pendingFreshMatchOnSelectionChange = false;
        private bool galleryNeedsRefresh = true;
        private string cachedMainMenuSummaryText = null;
        private Text modelPickerTitleText;
        private Text modelPickerPreviewHeaderText;
        private Text modelPickerPreviewSummaryText;
        private Text modelPickerPreviewCardsText;
        private Text modelPickerConfirmBtnText;
        private Transform modelPickerGridContent;
        private readonly List<ButtonHighlightPair> modelPickerCatButtons = new List<ButtonHighlightPair>();

        // Filter state
        private TypeFilter currentTypeFilter = TypeFilter.All;
        private ArtStatusFilter currentStatusFilter = ArtStatusFilter.All;
        private GalleryViewMode currentViewMode = GalleryViewMode.BothHandAndField;
        private string currentElementFilter = "All";
        private string currentTribeFilter = "All";
        private int currentTierFilter = 0; // 0 = All, 1..7 = Tier
        private int currentPage = 0;

        // Cached master catalog & filtered list
        private readonly List<CardData> masterCatalog = new List<CardData>();
        private readonly List<CardData> filteredCards = new List<CardData>();
        private CardData selectedCard = null;

        // UI references in Gallery
        private Transform gridContainer;
        private Text headerStatsText;
        private Text pageIndicatorText;
        private Transform inspectorHandHolder;
        private Transform inspectorFieldHolder;
        private Text inspectorTitleText;
        private Text inspectorMetaText;
        private Text inspectorChecklistText;
        private Text inspectorAbilitiesHeaderText;
        private Text inspectorAbilitiesText;

        private readonly List<ButtonHighlightPair> typeButtons = new List<ButtonHighlightPair>();
        private readonly List<ButtonHighlightPair> statusButtons = new List<ButtonHighlightPair>();
        private readonly List<ButtonHighlightPair> viewModeButtons = new List<ButtonHighlightPair>();
        private readonly List<ButtonHighlightPair> elementButtons = new List<ButtonHighlightPair>();
        private readonly List<ButtonHighlightPair> tribeButtons = new List<ButtonHighlightPair>();
        private readonly List<ButtonHighlightPair> tierButtons = new List<ButtonHighlightPair>();

        // Custom Deck Builder UI references & state
        private class DeckBuilderCardControl
        {
            public Text badgeText;
            public Button plusButton;
            public Button minusButton;
        }

        private GameObject deckBuilderOverlay;
        private readonly List<int> workingCustomDeckIds = new List<int>();
        private readonly Dictionary<int, DeckBuilderCardControl> deckBuilderControls = new Dictionary<int, DeckBuilderCardControl>();
        private Transform deckBuilderCatalogGrid;
        private Transform deckBuilderTrayList;
        private Text deckBuilderStatusText;
        private Text deckBuilderBreakdownText;
        private Text deckBuilderAvgCostText;
        private Text deckBuilderFilterCountText;
        private Text deckBuilderNoticeText;
        private Image deckBuilderInspectorArtImg;
        private Text deckBuilderInspectorTitleText;
        private Text deckBuilderInspectorBodyText;
        private Coroutine deckBuilderNoticeCoroutine;

        private TypeFilter deckBuilderTypeFilter = TypeFilter.Monsters;
        private string deckBuilderElementFilter = "All";
        private string deckBuilderTribeFilter = "All";
        private readonly List<ButtonHighlightPair> deckBuilderTypeButtons = new List<ButtonHighlightPair>();
        private readonly List<ButtonHighlightPair> deckBuilderElementButtons = new List<ButtonHighlightPair>();
        private readonly List<ButtonHighlightPair> deckBuilderTribeButtons = new List<ButtonHighlightPair>();

        private struct ButtonHighlightPair
        {
            public string key;
            public Image bg;
            public Outline outline;
            public Color baseColor;
        }

        private void Awake()
        {
            Instance = this;
        }

        private void Start()
        {
            // Refresh catalog after GameManager has loaded the card database in Start()
            if (GameManager.Instance == null || !GameManager.Instance.deferAutoInit)
            {
                Invoke(nameof(DelayedInitialize), 0.05f);
            }
        }

        public void RefreshAfterBootLoading()
        {
            RebuildMasterCatalog();
            RefreshMainMenuSummary(forceRescan: true);
            galleryNeedsRefresh = true;
            HandleCliRandomDuelIfNeeded();
        }

        private void DelayedInitialize()
        {
            RebuildMasterCatalog();
            RefreshMainMenuSummary(forceRescan: true);
            galleryNeedsRefresh = true;
        }

        public static CardGalleryUIManager AttachToCanvas(Transform canvasTransform, Transform rightWingTopBar, GameObject screenRootObj = null)
        {
            var rootObj = new GameObject("CardGalleryUIManager");
            rootObj.transform.SetParent(canvasTransform, false);
            var rect = rootObj.AddComponent<RectTransform>();
            rect.anchorMin = Vector2.zero;
            rect.anchorMax = Vector2.one;
            rect.sizeDelta = Vector2.zero;
            rect.anchoredPosition = Vector2.zero;

            var mgr = rootObj.AddComponent<CardGalleryUIManager>();
            mgr.battleScreenRoot = screenRootObj;
            if (mgr.battleScreenRoot != null)
            {
                mgr.battleScreenRoot.SetActive(false);
            }

            mgr.BuildBattleTopBarButtons(rightWingTopBar);
            mgr.BuildGalleryOverlay(rootObj.transform);
            mgr.BuildMainMenuOverlay(rootObj.transform);
            mgr.BuildDeckBuilderOverlay(rootObj.transform);
            mgr.BuildModelPickerOverlay(rootObj.transform);

            // Start on standalone Start Screen without any battle running in the background
            mgr.ShowMainMenu();
            return mgr;
        }

        private void BuildBattleTopBarButtons(Transform rightWingTopBar)
        {
            // Legacy in-battle top navigation bar (VFX / GALLERY / DECK / MENU) removed by design.
            // Players access Quick Settings and Return to Main Menu cleanly via the Left Gear Icon (or Escape).
        }

        public void ShowMainMenu()
        {
            Time.timeScale = 0f;
            BattleUIManager.Instance?.ResetAndIsolateForMenuExit();
            CardSimulatorManager.Instance?.ExitSimulatorUI();
            AICoachReplayManager.Instance?.ExitCoachReplayUI();
            if (GameManager.Instance != null)
            {
                if (GameManager.Instance.isCoachReplayMode)
                {
                    GameManager.Instance.ExitCoachReplayMode();
                }
                GameManager.Instance.CancelAutoEndTurn();
            }

            if (battleScreenRoot != null)
            {
                battleScreenRoot.SetActive(false);
            }

            // Guarantee Menu/Gallery host always renders cleanly on top of MainCanvas
            transform.SetAsLastSibling();

            var gm = GameManager.Instance;
            if (gm != null && gm.allMonsters != null && gm.allMonsters.Count > 0 && masterCatalog.Count == 0)
            {
                RebuildMasterCatalog();
            }
            RefreshMainMenuSummary(forceRescan: false);
            if (galleryOverlay != null) galleryOverlay.SetActive(false);
            if (deckBuilderOverlay != null) deckBuilderOverlay.SetActive(false);
            if (modelPickerOverlay != null) modelPickerOverlay.SetActive(false);
            if (mainMenuOverlay != null)
            {
                mainMenuOverlay.SetActive(true);
                mainMenuOverlay.transform.SetAsLastSibling();
            }

            SoundManager.Instance?.PlayMainMenuBgm(1.6f);

            if (gm == null || !gm.deferAutoInit)
            {
                HandleCliRandomDuelIfNeeded();
            }
        }

        private void HandleCliRandomDuelIfNeeded()
        {
            if (cliRandomDuelHandled) return;
            cliRandomDuelHandled = true;
            try
            {
                var gm = GameManager.Instance;
                var cliArgs = System.Environment.GetCommandLineArgs();
                for (int i = 0; i < cliArgs.Length; i++)
                {
                    if (string.Equals(cliArgs[i], "--random-duel", System.StringComparison.OrdinalIgnoreCase))
                    {
                        if (gm != null)
                        {
                            gm.ConfigureRandomDeckDuel();
                            pendingFreshMatchOnSelectionChange = true;
                        }
                        StartOrResumeMatch();
                        break;
                    }
                }
            }
            catch { }
        }
        private bool cliRandomDuelHandled = false;

        public void StartOrResumeMatch()
        {
            Time.timeScale = 1f;
            SoundManager.Instance?.StopBGM(0.85f);
            CardSimulatorManager.Instance?.ExitSimulatorUI();
            AICoachReplayManager.Instance?.ExitCoachReplayUI();
            if (mainMenuOverlay != null) mainMenuOverlay.SetActive(false);
            if (galleryOverlay != null) galleryOverlay.SetActive(false);
            if (deckBuilderOverlay != null) deckBuilderOverlay.SetActive(false);
            if (modelPickerOverlay != null) modelPickerOverlay.SetActive(false);

            if (battleScreenRoot != null)
            {
                battleScreenRoot.SetActive(true);
            }

            var ui = BattleUIManager.Instance;
            if (ui != null)
            {
                ui.EnsureAtmosphereEngine();
            }

            bool justStartedOrRestarted = false;
            var gm = GameManager.Instance;
            if (gm != null)
            {
                if (gm.isSimulatorMode || gm.isCoachReplayMode)
                {
                    if (gm.isSimulatorMode) gm.ExitSimulatorMode();
                    if (gm.isCoachReplayMode) gm.ExitCoachReplayMode();
                    pendingFreshMatchOnSelectionChange = false;
                    gm.StartGame();
                    justStartedOrRestarted = true;
                }
                else if (!gm.isMatchStarted)
                {
                    pendingFreshMatchOnSelectionChange = false;
                    gm.StartGame();
                    justStartedOrRestarted = true;
                }
                else if (pendingFreshMatchOnSelectionChange || gm.currentPhase == GamePhase.GameOver)
                {
                    pendingFreshMatchOnSelectionChange = false;
                    gm.RestartGame();
                    justStartedOrRestarted = true;
                }
            }

            if (ui != null)
            {
                ui.StartBattleArenaVisuals(syncAllUi: !justStartedOrRestarted);
            }
        }

        public void OpenCardSimulator()
        {
            Time.timeScale = 1f;
            SoundManager.Instance?.StopBGM(0.6f);
            AICoachReplayManager.Instance?.ExitCoachReplayUI();
            if (GameManager.Instance != null && GameManager.Instance.isCoachReplayMode)
            {
                GameManager.Instance.ExitCoachReplayMode();
            }
            if (mainMenuOverlay != null) mainMenuOverlay.SetActive(false);
            if (galleryOverlay != null) galleryOverlay.SetActive(false);
            if (deckBuilderOverlay != null) deckBuilderOverlay.SetActive(false);
            if (modelPickerOverlay != null) modelPickerOverlay.SetActive(false);

            if (battleScreenRoot != null)
            {
                battleScreenRoot.SetActive(true);
            }

            var ui = BattleUIManager.Instance;
            if (ui != null)
            {
                ui.EnsureAtmosphereEngine();
            }

            var sim = CardSimulatorManager.Instance;
            if (sim == null && battleScreenRoot != null)
            {
                sim = CardSimulatorManager.AttachToBattleScreen(battleScreenRoot.transform, ui);
            }

            var gm = GameManager.Instance;
            if (gm != null)
            {
                gm.StartSimulatorMode();
            }

            if (sim != null)
            {
                sim.EnterSimulator();
            }

            if (ui != null)
            {
                ui.StartBattleArenaVisuals(syncAllUi: true);
            }
        }

        public void OpenAICoachReplay()
        {
            Time.timeScale = 1f;
            SoundManager.Instance?.StopBGM(0.6f);
            CardSimulatorManager.Instance?.ExitSimulatorUI();
            if (GameManager.Instance != null && GameManager.Instance.isSimulatorMode)
            {
                GameManager.Instance.ExitSimulatorMode();
            }
            if (mainMenuOverlay != null) mainMenuOverlay.SetActive(false);
            if (galleryOverlay != null) galleryOverlay.SetActive(false);
            if (deckBuilderOverlay != null) deckBuilderOverlay.SetActive(false);
            if (modelPickerOverlay != null) modelPickerOverlay.SetActive(false);

            if (battleScreenRoot != null)
            {
                battleScreenRoot.SetActive(true);
            }

            var ui = BattleUIManager.Instance;
            if (ui != null)
            {
                ui.EnsureAtmosphereEngine();
            }

            var coach = AICoachReplayManager.Instance;
            if (coach == null && battleScreenRoot != null)
            {
                coach = AICoachReplayManager.AttachToBattleScreen(battleScreenRoot.transform, ui);
            }

            if (coach != null)
            {
                coach.EnterCoachReplay(loadFeaturedIfAvailable: true);
            }

            if (ui != null)
            {
                ui.StartBattleArenaVisuals(syncAllUi: true);
            }
        }

        public void OpenGallery(TypeFilter typeFilter = TypeFilter.All, ArtStatusFilter statusFilter = ArtStatusFilter.All)
        {
            Time.timeScale = 0f;
            BattleUIManager.Instance?.ResetAndIsolateForMenuExit();
            if (GameManager.Instance != null)
            {
                GameManager.Instance.CancelAutoEndTurn();
            }

            if (battleScreenRoot != null)
            {
                battleScreenRoot.SetActive(false);
            }
            transform.SetAsLastSibling();

            if (masterCatalog.Count == 0)
            {
                RebuildMasterCatalog();
            }
            if (mainMenuOverlay != null) mainMenuOverlay.SetActive(false);
            if (deckBuilderOverlay != null) deckBuilderOverlay.SetActive(false);
            if (galleryOverlay != null)
            {
                galleryOverlay.SetActive(true);
                galleryOverlay.transform.SetAsLastSibling();
            }

            if (galleryNeedsRefresh || currentTypeFilter != typeFilter || currentStatusFilter != statusFilter)
            {
                currentTypeFilter = typeFilter;
                currentStatusFilter = statusFilter;
                galleryNeedsRefresh = false;
                ApplyFiltersAndRefresh(0);
            }
        }

        // =========================================================================
        // 1. MAIN MENU OVERLAY (Start Game + Card Gallery + Live Asset Report)
        // =========================================================================
        private void BuildMainMenuOverlay(Transform parent)
        {
            mainMenuOverlay = GameBootstrapper.CreatePanel(parent, "MainMenuOverlay",
                new Color(0.02f, 0.02f, 0.04f, 1f),
                Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero);

            // =========================================================================
            // 3-SLIDE SMOOTH CROSSFADE PANORAMA + 2.5D BREATHING + CENTER MIST + FIXED CREST
            // =========================================================================
            var slideTextures = new List<Texture2D>();
            var marbleWideMenuBg = MarbleUITheme.GetTexture(MarbleUITheme.MainMenuBgWide);
            if (marbleWideMenuBg != null)
            {
                slideTextures.Add(marbleWideMenuBg);
            }
            else
            {
                for (int s = 1; s <= 3; s++)
                {
                    var t = Resources.Load<Texture2D>($"UI/main_menu_bg_{s}");
                    if (t != null) slideTextures.Add(t);
                }
                if (slideTextures.Count == 0)
                {
                    var fallbackBg = Resources.Load<Texture2D>("UI/main_menu_bg");
                    if (fallbackBg != null) slideTextures.Add(fallbackBg);
                }
            }

            if (slideTextures.Count > 0)
            {
                // Dedicated ISOLATED Sub-Canvas so animating zoom/fade NEVER triggers a parent Canvas mesh rebuild!
                var backdropRoot = new GameObject("MainMenuBackdropRoot", typeof(RectTransform), typeof(Canvas));
                backdropRoot.transform.SetParent(mainMenuOverlay.transform, false);
                var brt = backdropRoot.GetComponent<RectTransform>();
                brt.anchorMin = Vector2.zero;
                brt.anchorMax = Vector2.one;
                brt.offsetMin = Vector2.zero;
                brt.offsetMax = Vector2.zero;
                var subCanvas = backdropRoot.GetComponent<Canvas>();
                subCanvas.overrideSorting = false;
                subCanvas.pixelPerfect = false;

                var slideLayers = new RawImage[slideTextures.Count];
                var slideGroups = new CanvasGroup[slideTextures.Count];
                for (int i = 0; i < slideTextures.Count; i++)
                {
                    var go = new GameObject($"MainMenuBgSlide_{i}", typeof(RectTransform), typeof(RawImage), typeof(AspectRatioFitter), typeof(CanvasGroup));
                    go.transform.SetParent(backdropRoot.transform, false);
                    var rt = go.GetComponent<RectTransform>();
                    rt.anchorMin = Vector2.zero;
                    rt.anchorMax = Vector2.one;
                    rt.offsetMin = Vector2.zero;
                    rt.offsetMax = Vector2.zero;

                    var raw = go.GetComponent<RawImage>();
                    raw.texture = slideTextures[i];
                    raw.color = Color.white;
                    raw.raycastTarget = false;

                    var cg = go.GetComponent<CanvasGroup>();
                    cg.alpha = (i == 0) ? 1f : 0f;
                    cg.interactable = false;
                    cg.blocksRaycasts = false;

                    var arf = go.GetComponent<AspectRatioFitter>();
                    arf.aspectMode = AspectRatioFitter.AspectMode.EnvelopeParent;
                    arf.aspectRatio = (float)slideTextures[i].width / Mathf.Max(1, slideTextures[i].height);
                    slideLayers[i] = raw;
                    slideGroups[i] = cg;
                }

                if (slideLayers.Length > 1)
                {
                    var fader = backdropRoot.AddComponent<MainMenuBackdropFader>();
                    fader.Initialize(slideLayers, slideGroups, holdSeconds: 10.0f, fadeSeconds: 4.5f);
                }
            }

            // Smooth Gaussian Center Twilight Mist Scrim (graduated darkness behind center crest & menu only)
            var mistTex = Resources.Load<Texture2D>("UI/menu_center_mist_vignette");
            if (mistTex != null)
            {
                var mistGo = new GameObject("MainMenuCenterMistScrim", typeof(RectTransform), typeof(RawImage));
                mistGo.transform.SetParent(mainMenuOverlay.transform, false);
                var mrt = mistGo.GetComponent<RectTransform>();
                mrt.anchorMin = Vector2.zero;
                mrt.anchorMax = Vector2.one;
                mrt.offsetMin = Vector2.zero;
                mrt.offsetMax = Vector2.zero;
                var mraw = mistGo.GetComponent<RawImage>();
                mraw.texture = mistTex;
                mraw.color = Color.white;
                mraw.raycastTarget = false;
            }

            // Fixed Standalone DECK OF VEILS Marble & Moon-Silver Crest + Crisp Engraved Title
            var marbleCrestTex = MarbleUITheme.GetTexture(MarbleUITheme.TitleCrest);
            var crestTex = marbleCrestTex ?? Resources.Load<Texture2D>("UI/deck_of_veils_title_crest");
            Font activeMenuFont = Resources.Load<Font>("Fonts/Metamorphous-Regular") ?? Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
            if (crestTex != null)
            {
                var crestGo = new GameObject("MainMenuTitleCrest", typeof(RectTransform), typeof(RawImage));
                crestGo.transform.SetParent(mainMenuOverlay.transform, false);
                var crt = crestGo.GetComponent<RectTransform>();
                crt.anchorMin = new Vector2(0.5f, 0.5f);
                crt.anchorMax = new Vector2(0.5f, 0.5f);
                crt.pivot = new Vector2(0.5f, 0.5f);
                float crestH = marbleCrestTex != null ? 245f : 346f;
                float crestW = crestH * ((float)crestTex.width / Mathf.Max(1, crestTex.height));
                crt.sizeDelta = new Vector2(crestW, crestH);
                crt.anchoredPosition = new Vector2(0f, marbleCrestTex != null ? 378f : 336f);

                var craw = crestGo.GetComponent<RawImage>();
                craw.texture = crestTex;
                craw.color = Color.white;
                craw.raycastTarget = false;
            }
            if (marbleCrestTex != null)
            {
                var wordmarkTex = Resources.Load<Texture2D>("UI/deck_of_veils_wordmark");
                if (wordmarkTex != null)
                {
                    var titleGo = new GameObject("MainMenuTitleWordmark", typeof(RectTransform), typeof(RawImage));
                    titleGo.transform.SetParent(mainMenuOverlay.transform, false);
                    var trt = titleGo.GetComponent<RectTransform>();
                    trt.anchorMin = new Vector2(0.5f, 0.5f);
                    trt.anchorMax = new Vector2(0.5f, 0.5f);
                    trt.pivot = new Vector2(0.5f, 0.5f);
                    float wmH = 104f;
                    float wmW = wmH * ((float)wordmarkTex.width / Mathf.Max(1, wordmarkTex.height));
                    trt.sizeDelta = new Vector2(wmW, wmH);
                    trt.anchoredPosition = new Vector2(0f, 212f);
                    var wraw = titleGo.GetComponent<RawImage>();
                    wraw.texture = wordmarkTex;
                    wraw.color = Color.white;
                    wraw.raycastTarget = false;
                }
                else
                {
                    var titleGo = new GameObject("MainMenuTitleText", typeof(RectTransform), typeof(Text));
                    titleGo.transform.SetParent(mainMenuOverlay.transform, false);
                    var trt = titleGo.GetComponent<RectTransform>();
                    trt.anchorMin = new Vector2(0.5f, 0.5f);
                    trt.anchorMax = new Vector2(0.5f, 0.5f);
                    trt.pivot = new Vector2(0.5f, 0.5f);
                    trt.sizeDelta = new Vector2(1080f, 76f);
                    trt.anchoredPosition = new Vector2(0f, 224f);
                    var tTxt = titleGo.GetComponent<Text>();
                    tTxt.font = activeMenuFont;
                    tTxt.text = "D E C K   O F   V E I L S";
                    tTxt.fontSize = 54;
                    tTxt.color = new Color(0.95f, 0.90f, 0.74f);
                    tTxt.alignment = TextAnchor.MiddleCenter;
                    tTxt.raycastTarget = false;
                    var sh = titleGo.AddComponent<Shadow>();
                    sh.effectColor = new Color(0f, 0f, 0f, 0.92f);
                    sh.effectDistance = new Vector2(2.5f, -3f);
                }
            }

            // =========================================================================
            // SHIP-READY UNIFIED PRODUCTION MAIN MENU (Floating Ornate Marble & Moon-Silver Plaques)
            // =========================================================================
            // Pure Polished Black Marble & Matte Moon-Silver buttons (ZERO yellow!)
            Sprite pureMarbleMenuBtn = MarbleUITheme.GetSprite(MarbleUITheme.MenuBtnNormal);
            Sprite heroSpr = pureMarbleMenuBtn;
            Sprite normSpr = pureMarbleMenuBtn;
            Sprite hoverSpr = pureMarbleMenuBtn;
            if (heroSpr == null) { var heroTex = Resources.Load<Texture2D>("UI/menu_btn_hero"); if (heroTex != null) heroSpr = Sprite.Create(heroTex, new Rect(0, 0, heroTex.width, heroTex.height), new Vector2(0.5f, 0.5f)); }
            if (normSpr == null) { var normTex = Resources.Load<Texture2D>("UI/menu_btn_normal"); if (normTex != null) normSpr = Sprite.Create(normTex, new Rect(0, 0, normTex.width, normTex.height), new Vector2(0.5f, 0.5f)); }
            if (hoverSpr == null) { var hoverTex = Resources.Load<Texture2D>("UI/menu_btn_hover"); if (hoverTex != null) hoverSpr = Sprite.Create(hoverTex, new Rect(0, 0, hoverTex.width, hoverTex.height), new Vector2(0.5f, 0.5f)); }

            // Helper to spawn a custom ornate dark-fantasy plaque button with silky-smooth hover fade!
            Func<string, string, Vector2, Vector2, int, bool, Action, Button> createPlaqueBtn =
                (btnName, label, pos, size, fontSize, isHero, onClick) =>
                {
                    var go = new GameObject(btnName, typeof(RectTransform), typeof(Image), typeof(Button));
                    go.transform.SetParent(mainMenuOverlay.transform, false);
                    var rt = go.GetComponent<RectTransform>();
                    rt.anchorMin = new Vector2(0.5f, 0.5f);
                    rt.anchorMax = new Vector2(0.5f, 0.5f);
                    rt.pivot = new Vector2(0.5f, 0.5f);
                    rt.anchoredPosition = pos;
                    rt.sizeDelta = size;

                    var img = go.GetComponent<Image>();
                    img.sprite = isHero ? (heroSpr ?? normSpr) : normSpr;
                    img.type = Image.Type.Simple;
                    img.preserveAspect = false;
                    img.color = img.sprite != null ? Color.white : (isHero ? new Color(0.12f, 0.36f, 0.22f, 0.94f) : new Color(0.08f, 0.09f, 0.14f, 0.88f));

                    var btn = go.GetComponent<Button>();
                    btn.targetGraphic = img;
                    if (hoverSpr != null)
                    {
                        MarbleUITheme.AttachSmoothHoverFade(go, hoverSpr, true);
                    }
                    else
                    {
                        var cb = btn.colors;
                        cb.highlightedColor = new Color(1.25f, 1.15f, 0.92f, 1f);
                        cb.pressedColor = new Color(0.90f, 0.80f, 0.60f, 1f);
                        btn.colors = cb;
                    }

                    btn.onClick.AddListener(() =>
                    {
                        if (btnName == "BtnQuitApp") SoundManager.Instance?.PlayUiBack();
                        else SoundManager.Instance?.PlayUiClick();
                        onClick?.Invoke();
                    });
                    AttachUiHoverSfx(go);

                    var txtGo = new GameObject("Label", typeof(RectTransform), typeof(Text));
                    txtGo.transform.SetParent(go.transform, false);
                    var trt = txtGo.GetComponent<RectTransform>();
                    trt.anchorMin = Vector2.zero;
                    trt.anchorMax = Vector2.one;
                    trt.offsetMin = new Vector2(18f, 2f);
                    trt.offsetMax = new Vector2(-18f, -2f);

                    var txt = txtGo.GetComponent<Text>();
                    txt.text = label;
                    txt.font = activeMenuFont;
                    txt.fontSize = fontSize;
                    txt.fontStyle = FontStyle.Normal;
                    txt.alignment = TextAnchor.MiddleCenter;
                    txt.color = isHero ? new Color(0.99f, 0.92f, 0.72f) : new Color(0.93f, 0.86f, 0.70f);
                    txt.raycastTarget = false;
                    var sh = txtGo.AddComponent<Shadow>();
                    sh.effectColor = new Color(0f, 0f, 0f, 0.92f);
                    sh.effectDistance = new Vector2(1.5f, -1.5f);

                    return btn;
                };

            // Reusable Info/Feature Modal builder for Tournaments, Shop, Quests, Leaderboards, Codex
            Func<string, string, string, (string label, Action action)[], GameObject> createFeatureModal =
                (modalName, titleStr, bodyStr, actions) =>
                {
                    var modal = GameBootstrapper.CreateOrnatePanel(mainMenuOverlay.transform, modalName,
                        new Color(0.04f, 0.05f, 0.08f, 0.96f),
                        new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(640f, 440f));
                    var mo = modal.AddComponent<Outline>();
                    mo.effectColor = new Color(0.86f, 0.70f, 0.36f, 0.85f);
                    mo.effectDistance = new Vector2(2f, 2f);

                    var t = GameBootstrapper.CreateText(modal.transform, "Title", titleStr, 24,
                        new Color(0.96f, 0.86f, 0.56f), TextAnchor.MiddleCenter, new Vector2(0f, 174f), new Vector2(580f, 38f));
                    t.font = activeMenuFont;
                    t.fontStyle = FontStyle.Normal;
                    GameBootstrapper.AddTextShadow(t);

                    var b = GameBootstrapper.CreateText(modal.transform, "Body", bodyStr, 13,
                        new Color(0.86f, 0.90f, 0.96f), TextAnchor.MiddleCenter, new Vector2(0f, 92f), new Vector2(560f, 110f));
                    b.lineSpacing = 1.32f;
                    GameBootstrapper.AddTextShadow(b);

                    if (actions != null)
                    {
                        float stepY = actions.Length >= 4 ? 46f : 52f;
                        float btnH = actions.Length >= 4 ? 40f : 44f;
                        float startY = actions.Length >= 4 ? 12f : -6f;
                        for (int i = 0; i < actions.Length; i++)
                        {
                            var act = actions[i];
                            bool isSoon = act.label.Contains("SOON");
                            Color bg = isSoon
                                ? new Color(0.10f, 0.11f, 0.16f, 0.88f)
                                : (i == 0 || act.label.Contains("PRACTICE") || act.label.Contains("PLAY")
                                    ? new Color(0.14f, 0.40f, 0.24f, 0.96f)
                                    : new Color(0.15f, 0.19f, 0.28f, 0.94f));
                            Color fg = isSoon ? new Color(0.64f, 0.64f, 0.70f) : new Color(0.96f, 0.94f, 0.86f);
                            GameBootstrapper.CreateBeveledButton(modal.transform, $"BtnAct_{i}", act.label,
                                bg, fg,
                                new Vector2(0f, startY - i * stepY), new Vector2(500f, btnH), 13,
                                () => act.action?.Invoke());
                        }
                    }

                    var closeBtn = GameBootstrapper.CreateBeveledButton(modal.transform, "BtnClose", "BACK TO MENU",
                        new Color(0.36f, 0.14f, 0.16f, 0.96f), Color.white,
                        new Vector2(0f, -172f), new Vector2(200f, 38f), 13,
                        () => { SoundManager.Instance?.PlayUiBack(); modal.SetActive(false); });
                    RegisterLoc(closeBtn.GetComponentInChildren<Text>(), "BACK_TO_MENU", false);
                    modal.SetActive(false);
                    return modal;
                };

            // Production Settings Modal (Hidden by Default — Ornate Image Plaques & Gold Sliders + Language & Support)
            var settingsModal = GameBootstrapper.CreateOrnatePanel(mainMenuOverlay.transform, "SettingsModal",
                new Color(0.035f, 0.045f, 0.075f, 0.98f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(650f, 650f));
            var settingsOutline = settingsModal.GetComponent<Outline>() ?? settingsModal.AddComponent<Outline>();
            settingsOutline.effectColor = new Color(0.86f, 0.70f, 0.36f, 0.88f);
            settingsOutline.effectDistance = new Vector2(2.5f, 2.5f);

            var settingsTitle = GameBootstrapper.CreateText(settingsModal.transform, "SettingsTitle",
                "SETTINGS", 28,
                new Color(0.97f, 0.87f, 0.58f), TextAnchor.MiddleCenter, new Vector2(0f, 278f), new Vector2(520f, 38f));
            settingsTitle.font = activeMenuFont;
            settingsTitle.fontStyle = FontStyle.Normal;
            settingsTitle.raycastTarget = false;
            GameBootstrapper.AddTextShadow(settingsTitle);
            RegisterLoc(settingsTitle, "SETTINGS_TITLE", true);

            var setDiv = GameBootstrapper.CreatePanel(settingsModal.transform, "SettingsHeaderDivider",
                new Color(0.84f, 0.68f, 0.34f, 0.55f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0f, 248f), new Vector2(500f, 2f));
            setDiv.GetComponent<Image>().raycastTarget = false;

            var setAudioCard = GameBootstrapper.CreatePanel(settingsModal.transform, "MainMenuSettingsAudioCard",
                new Color(0.020f, 0.028f, 0.052f, 0.96f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0f, 88f), new Vector2(580f, 290f));
            var setCardOut = setAudioCard.AddComponent<Outline>();
            setCardOut.effectColor = new Color(0.76f, 0.60f, 0.30f, 0.40f);
            setCardOut.effectDistance = new Vector2(1.5f, 1.5f);

            Slider setBgmSlider = null;
            Text setBgmPct = null;
            Text setMusicLabel = null;
            Slider setSfxSlider = null;
            Text setSfxPct = null;
            Text setSfxLabel = null;
            Slider setAmbSlider = null;
            Text setAmbPct = null;
            Text setAmbLabel = null;
            Text setLangLabel = null;
            Text setFsLabel = null;

            Action refreshMainMenuSettingsUi = () =>
            {
                var sm = SoundManager.Instance;
                Font uiFont = LocalizationManager.GetActiveFont(false);
                Font fantasyUiFont = LocalizationManager.GetActiveFont(true);
                string onStr = LocalizationManager.T("ON", "ON");
                string mutedStr = LocalizationManager.T("MUTED", "MUTED");
                if (sm != null)
                {
                    if (setBgmSlider != null) setBgmSlider.SetValueWithoutNotify(sm.bgmVolume);
                    if (setBgmPct != null)
                    {
                        setBgmPct.font = uiFont;
                        setBgmPct.text = sm.IsBgmMuted ? mutedStr : $"{Mathf.RoundToInt(sm.bgmVolume * 100f)}%";
                        setBgmPct.color = sm.IsBgmMuted ? new Color(0.95f, 0.56f, 0.52f) : new Color(0.99f, 0.89f, 0.60f);
                    }
                    if (setMusicLabel != null) { setMusicLabel.font = uiFont; setMusicLabel.text = sm.IsBgmMuted ? mutedStr : onStr; }

                    if (setSfxSlider != null) setSfxSlider.SetValueWithoutNotify(sm.sfxVolume);
                    if (setSfxPct != null)
                    {
                        setSfxPct.font = uiFont;
                        setSfxPct.text = sm.IsSfxMuted ? mutedStr : $"{Mathf.RoundToInt(sm.sfxVolume * 100f)}%";
                        setSfxPct.color = sm.IsSfxMuted ? new Color(0.95f, 0.56f, 0.52f) : new Color(0.99f, 0.89f, 0.60f);
                    }
                    if (setSfxLabel != null) { setSfxLabel.font = uiFont; setSfxLabel.text = sm.IsSfxMuted ? mutedStr : onStr; }

                    if (setAmbSlider != null) setAmbSlider.SetValueWithoutNotify(sm.ambientVolume);
                    if (setAmbPct != null)
                    {
                        setAmbPct.font = uiFont;
                        setAmbPct.text = sm.IsAmbientMuted ? mutedStr : $"{Mathf.RoundToInt(sm.ambientVolume * 100f)}%";
                        setAmbPct.color = sm.IsAmbientMuted ? new Color(0.95f, 0.56f, 0.52f) : new Color(0.99f, 0.89f, 0.60f);
                    }
                    if (setAmbLabel != null) { setAmbLabel.font = uiFont; setAmbLabel.text = sm.IsAmbientMuted ? mutedStr : onStr; }
                }
                if (setLangLabel != null)
                {
                    setLangLabel.font = fantasyUiFont;
                    setLangLabel.text = LocalizationManager.T("LANG_LABEL", "LANGUAGE: ENGLISH");
                }
                if (setFsLabel != null)
                {
                    setFsLabel.font = fantasyUiFont;
                    setFsLabel.text = Screen.fullScreen
                        ? LocalizationManager.T("DISPLAY_FS", "DISPLAY: FULLSCREEN")
                        : LocalizationManager.T("DISPLAY_WIN", "DISPLAY: WINDOWED");
                }
            };
            refreshSettingsLocalizationHook = refreshMainMenuSettingsUi;

            var initSm = Application.isPlaying ? SoundManager.Instance : null;

            // Row 1: Menu Music
            var bgmLbl = GameBootstrapper.CreateText(setAudioCard.transform, "LblMenuMusic", "MENU MUSIC", 14,
                new Color(0.92f, 0.85f, 0.68f), TextAnchor.MiddleLeft, new Vector2(-114f, 114f), new Vector2(280f, 24f));
            bgmLbl.font = activeMenuFont; bgmLbl.fontStyle = FontStyle.Normal; bgmLbl.raycastTarget = false;
            GameBootstrapper.AddTextShadow(bgmLbl);
            RegisterLoc(bgmLbl, "MENU_MUSIC", true);
            setBgmPct = GameBootstrapper.CreateText(setAudioCard.transform, "PctMenuMusic", "72%", 14,
                new Color(0.99f, 0.89f, 0.60f), TextAnchor.MiddleRight, new Vector2(114f, 114f), new Vector2(140f, 24f));
            setBgmPct.raycastTarget = false; GameBootstrapper.AddTextShadow(setBgmPct);
            setBgmSlider = GameBootstrapper.CreateOrnateVolumeSlider(setAudioCard.transform, "SliderMenuMusic",
                new Vector2(-66f, 78f), new Vector2(356f, 34f), initSm != null ? initSm.bgmVolume : 0.72f,
                v => { SoundManager.Instance?.SetBgmVolume(v); refreshMainMenuSettingsUi(); });
            var setMusicBtn = GameBootstrapper.CreateMenuPlaqueButton(setAudioCard.transform, "BtnSettingsMusic", "ON",
                new Vector2(200f, 78f), new Vector2(112f, 34f), 13, false,
                () => { SoundManager.Instance?.ToggleBgmMute(); refreshMainMenuSettingsUi(); });
            setMusicLabel = setMusicBtn.GetComponentInChildren<Text>();

            // Row 2: Sound Effects
            var sfxLbl = GameBootstrapper.CreateText(setAudioCard.transform, "LblMenuSfx", "SOUND EFFECTS", 14,
                new Color(0.92f, 0.85f, 0.68f), TextAnchor.MiddleLeft, new Vector2(-114f, 26f), new Vector2(280f, 24f));
            sfxLbl.font = activeMenuFont; sfxLbl.fontStyle = FontStyle.Normal; sfxLbl.raycastTarget = false;
            GameBootstrapper.AddTextShadow(sfxLbl);
            RegisterLoc(sfxLbl, "SOUND_EFFECTS", true);
            setSfxPct = GameBootstrapper.CreateText(setAudioCard.transform, "PctMenuSfx", "88%", 14,
                new Color(0.99f, 0.89f, 0.60f), TextAnchor.MiddleRight, new Vector2(114f, 26f), new Vector2(140f, 24f));
            setSfxPct.raycastTarget = false; GameBootstrapper.AddTextShadow(setSfxPct);
            setSfxSlider = GameBootstrapper.CreateOrnateVolumeSlider(setAudioCard.transform, "SliderMenuSfx",
                new Vector2(-66f, -10f), new Vector2(356f, 34f), initSm != null ? initSm.sfxVolume : 0.88f,
                v => { SoundManager.Instance?.SetSfxVolume(v); refreshMainMenuSettingsUi(); });
            var setSfxBtn = GameBootstrapper.CreateMenuPlaqueButton(setAudioCard.transform, "BtnSettingsSfx", "ON",
                new Vector2(200f, -10f), new Vector2(112f, 34f), 13, false,
                () => { SoundManager.Instance?.ToggleSfxMute(); refreshMainMenuSettingsUi(); });
            setSfxLabel = setSfxBtn.GetComponentInChildren<Text>();

            // Row 3: Arena Ambience
            var ambLbl = GameBootstrapper.CreateText(setAudioCard.transform, "LblMenuAmb", "ARENA AMBIENCE", 14,
                new Color(0.92f, 0.85f, 0.68f), TextAnchor.MiddleLeft, new Vector2(-114f, -62f), new Vector2(280f, 24f));
            ambLbl.font = activeMenuFont; ambLbl.fontStyle = FontStyle.Normal; ambLbl.raycastTarget = false;
            GameBootstrapper.AddTextShadow(ambLbl);
            RegisterLoc(ambLbl, "ARENA_AMBIENCE", true);
            setAmbPct = GameBootstrapper.CreateText(setAudioCard.transform, "PctMenuAmb", "75%", 14,
                new Color(0.99f, 0.89f, 0.60f), TextAnchor.MiddleRight, new Vector2(114f, -62f), new Vector2(140f, 24f));
            setAmbPct.raycastTarget = false; GameBootstrapper.AddTextShadow(setAmbPct);
            setAmbSlider = GameBootstrapper.CreateOrnateVolumeSlider(setAudioCard.transform, "SliderMenuAmb",
                new Vector2(-66f, -98f), new Vector2(356f, 34f), initSm != null ? initSm.ambientVolume : 0.75f,
                v => { SoundManager.Instance?.SetAmbientVolume(v); refreshMainMenuSettingsUi(); });
            var setAmbBtn = GameBootstrapper.CreateMenuPlaqueButton(setAudioCard.transform, "BtnSettingsAmb", "ON",
                new Vector2(200f, -98f), new Vector2(112f, 34f), 13, false,
                () => { SoundManager.Instance?.ToggleAmbientMute(); refreshMainMenuSettingsUi(); });
            setAmbLabel = setAmbBtn.GetComponentInChildren<Text>();

            // Language Switcher (English Default <-> Full Arabic Localization with NotoNaskhArabic-Bold @ 105%)
            var setLangBtn = GameBootstrapper.CreateMenuPlaqueButton(settingsModal.transform, "BtnSettingsLanguage",
                LocalizationManager.T("LANG_LABEL", "LANGUAGE: ENGLISH"),
                new Vector2(0f, -92f), new Vector2(468f, 42f), 16, false,
                () =>
                {
                    LocalizationManager.ToggleLanguage();
                    RefreshAllLocalizedUI();
                });
            setLangLabel = setLangBtn.GetComponentInChildren<Text>();

            // Display Mode Toggle (Main Menu Image Plaque)
            var setFsBtn = GameBootstrapper.CreateMenuPlaqueButton(settingsModal.transform, "BtnSettingsFullscreen",
                Screen.fullScreen ? "DISPLAY: FULLSCREEN" : "DISPLAY: WINDOWED",
                new Vector2(0f, -144f), new Vector2(468f, 42f), 16, false,
                () =>
                {
                    if (BattleUIManager.Instance != null) BattleUIManager.Instance.ToggleFullScreen();
                    else Screen.fullScreen = !Screen.fullScreen;
                    refreshMainMenuSettingsUi();
                });
            setFsLabel = setFsBtn.GetComponentInChildren<Text>();

            // Technical Support Modal (Ready for future expansion: Tickets, Bug Reports, FAQ)
            GameObject supportModal = createFeatureModal("SupportModal", "TECHNICAL SUPPORT",
                "Need help, found a bug, or have a suggestion?\nDirect In-Game Support Tickets, Bug Reporter & Help Desk\nare coming soon and will be expanded in future updates!",
                new (string, Action)[]
                {
                    ("REPORT A BUG  —  SOON", () => { }),
                    ("CONTACT SUPPORT TEAM  —  SOON", () => { }),
                    ("FAQ & TROUBLESHOOTING  —  SOON", () => { }),
                });
            if (supportModal != null)
            {
                RegisterLoc(supportModal.transform.Find("Title")?.GetComponent<Text>(), "SUPPORT_TITLE", true);
                RegisterLoc(supportModal.transform.Find("Body")?.GetComponent<Text>(), "SUPPORT_BODY", false);
                RegisterLoc(supportModal.transform.Find("BtnAct_0")?.GetComponentInChildren<Text>(), "SUPPORT_BUG", false);
                RegisterLoc(supportModal.transform.Find("BtnAct_1")?.GetComponentInChildren<Text>(), "SUPPORT_TICKET", false);
                RegisterLoc(supportModal.transform.Find("BtnAct_2")?.GetComponentInChildren<Text>(), "SUPPORT_FAQ", false);
            }

            // Technical Support Button inside Settings
            var setSupportBtn = GameBootstrapper.CreateMenuPlaqueButton(settingsModal.transform, "BtnSettingsSupport",
                "SUPPORT",
                new Vector2(0f, -196f), new Vector2(468f, 42f), 16, false,
                () =>
                {
                    if (supportModal != null)
                    {
                        supportModal.SetActive(true);
                        supportModal.transform.SetAsLastSibling();
                    }
                });
            RegisterLoc(setSupportBtn.GetComponentInChildren<Text>(), "SUPPORT", true);

            // Close Button (Main Menu Image Plaque)
            var setCloseBtn = GameBootstrapper.CreateMenuPlaqueButton(settingsModal.transform, "BtnSettingsClose",
                "CLOSE",
                new Vector2(0f, -260f), new Vector2(300f, 44f), 18, true,
                () => settingsModal.SetActive(false), playBackSfx: true);
            RegisterLoc(setCloseBtn.GetComponentInChildren<Text>(), "CLOSE", true);
            settingsModal.SetActive(false);

            // Feature Modals for Campaign, Online Arena, Tournaments, Shop, Quests, Leaderboards, Codex
            GameObject campaignModal = null;
            campaignModal = createFeatureModal("CampaignModal", "CAMPAIGN — CHRONICLES OF THE VEIL",
                "Challenge the Guardians of the 10 Elements, conquer sacred arenas,\nand unlock ancient Covenants across the story chapters.",
                new (string, Action)[]
                {
                    ("CHAPTER I: TRIAL OF THE FIRST VEIL  (PLAY NOW)", () => { campaignModal.SetActive(false); pendingFreshMatchOnSelectionChange = true; StartOrResumeMatch(); }),
                    ("CHAPTER II: CITADEL OF ASH & FROST  (COMING SOON)", () => { }),
                    ("CHAPTER III: THE ECLIPSE SANCTUARY  (COMING SOON)", () => { }),
                });

            GameObject onlineModal = null;
            onlineModal = createFeatureModal("OnlineArenaModal", "MULTIPLAYER",
                "Online Ranked & Co-Op Tag servers are being prepared for launch.\nSharpen your 40-card deck against our Champion AI right now!",
                new (string, Action)[]
                {
                    ("1v1 RANKED DUEL  —  SOON", () => { }),
                    ("2v2 TAG DUEL (RANKED)  —  SOON", () => { }),
                    ("PRIVATE FRIEND DUEL  —  SOON", () => { }),
                    ("PRACTICE VS CHAMPION AI", () => { onlineModal.SetActive(false); StartOrResumeMatch(); }),
                });

            GameObject tournamentsModal = null;
            tournamentsModal = createFeatureModal("TournamentsModal", "GRAND TOURNAMENTS",
                "Compete in 8-Player & 64-Player Elimination Cups for exclusive\nCommander Spirits, gilded Covenant frames, and Championship titles.",
                new (string, Action)[]
                {
                    ("ENTER TRIAL GAUNTLET VS CHAMPION AI", () => { tournamentsModal.SetActive(false); pendingFreshMatchOnSelectionChange = true; StartOrResumeMatch(); }),
                    ("WEEKLY VEIL CUP  (OPENING SEASON 1)", () => { }),
                    ("GRAND CHAMPIONSHIP BRACKET  (OPENING SEASON 1)", () => { }),
                });

            GameObject shopModal = null;
            shopModal = createFeatureModal("ShopModal", "THE ARCANE VAULT — SHOP",
                "Acquire Elemental Card Packs, Covenant Relic VFX, Commander Spirits,\nand Sanctuary Cosmetics. Zero pay-to-win — all 1,500 cards are earnable!",
                new (string, Action)[]
                {
                    ("BROWSE ALL 1,500 CARDS IN COLLECTION", () => { shopModal.SetActive(false); OpenGallery(TypeFilter.All, ArtStatusFilter.All); }),
                    ("ELEMENTAL BOOSTER PACKS  (SEASON 1)", () => { }),
                    ("COMMANDER SPIRITS & RELICS  (SEASON 1)", () => { }),
                });

            var questsModal = createFeatureModal("QuestsModal", "QUESTS & ACHIEVEMENTS",
                "DAILY TRIALS:\n• Win 1 Tactical Duel  (0 / 1)  —  Reward: 250 Aether Shards\n• Activate 2 Covenants in Battle  (0 / 2)  —  Reward: 150 Aether Shards\n• Evolve a Monster to Stage 3  (0 / 1)  —  Reward: 300 Aether Shards",
                new (string, Action)[]
                {
                    ("PLAY A DUEL TO PROGRESS QUESTS", () => { StartOrResumeMatch(); }),
                });

            var leaderboardsModal = createFeatureModal("LeaderboardsModal", "GLOBAL LEADERBOARDS",
                "SEASON 0 PRE-LAUNCH STANDINGS:\n#1  Master Fighter V4 (Apex Neural Champion) — 2,850 MMR\n#2  Gora (Aggressive Combat AI) — 2,420 MMR\n#3  Navi (Tactical Control AI) — 2,390 MMR\nYour Rank: Unranked — Win duels to climb the Veil Ladder!",
                new (string, Action)[]
                {
                    ("CHALLENGE THE LADDER NOW", () => { StartOrResumeMatch(); }),
                });

            var codexModal = createFeatureModal("CodexModal", "CODEX — RULES OF THE VEIL",
                "• AETHER MANA: Sacrifice cards from hand to generate permanent Mana.\n• COVENANTS: Bind yourself with a strict rule to unlock massive power.\n• EVOLUTION: Ascend Evolving Monsters from Stage 1 → Stage 2 → Stage 3.\n• HIDDEN STANCES (A/B): Deploy secret tactical traps that trigger on clash.",
                null);

            // =========================================================================
            // SINGLE UNIFIED VERTICAL MENU (Floating Cleanly Lower in Center Dark Void)
            // =========================================================================
            var startBtn = createPlaqueBtn("BtnStartMatch", "PLAY",
                new Vector2(0f, 114f), new Vector2(404f, 56f), 28, true,
                () => StartOrResumeMatch());
            startBtnLabelText = startBtn.GetComponentInChildren<Text>();
            RegisterLoc(startBtnLabelText, "PLAY", true);

            float y = 56f;
            float step = 40f;
            Vector2 itemSize = new Vector2(364f, 37f);

            var btnCamp = createPlaqueBtn("BtnOpenCampaign", "CAMPAIGN", new Vector2(0f, y), itemSize, 18, false,
                () => { campaignModal.SetActive(true); campaignModal.transform.SetAsLastSibling(); });
            RegisterLoc(btnCamp.GetComponentInChildren<Text>(), "CAMPAIGN", true);
            y -= step;

            var btnOnline = createPlaqueBtn("BtnOpenOnlineArena", "MULTIPLAYER", new Vector2(0f, y), itemSize, 18, false,
                () => { onlineModal.SetActive(true); onlineModal.transform.SetAsLastSibling(); });
            RegisterLoc(btnOnline.GetComponentInChildren<Text>(), "MULTIPLAYER", true);
            y -= step;

            var btnTourn = createPlaqueBtn("BtnOpenTournaments", "TOURNAMENTS", new Vector2(0f, y), itemSize, 18, false,
                () => { tournamentsModal.SetActive(true); tournamentsModal.transform.SetAsLastSibling(); });
            RegisterLoc(btnTourn.GetComponentInChildren<Text>(), "TOURNAMENTS", true);
            y -= step;

            var btnDeck = createPlaqueBtn("BtnOpenDeckBuilder", "DECK BUILDER", new Vector2(0f, y), itemSize, 18, false,
                () => OpenDeckBuilder());
            RegisterLoc(btnDeck.GetComponentInChildren<Text>(), "DECK_BUILDER", true);
            y -= step;

            var btnGal = createPlaqueBtn("BtnOpenGallery", "COLLECTION", new Vector2(0f, y), itemSize, 18, false,
                () => OpenGallery(TypeFilter.All, ArtStatusFilter.All));
            RegisterLoc(btnGal.GetComponentInChildren<Text>(), "COLLECTION", true);
            y -= step;

            var btnShop = createPlaqueBtn("BtnOpenShop", "SHOP", new Vector2(0f, y), itemSize, 18, false,
                () => { shopModal.SetActive(true); shopModal.transform.SetAsLastSibling(); });
            RegisterLoc(btnShop.GetComponentInChildren<Text>(), "SHOP", true);
            y -= step;

            var btnRep = createPlaqueBtn("BtnOpenReplays", "REPLAYS", new Vector2(0f, y), itemSize, 18, false,
                () => OpenAICoachReplay());
            RegisterLoc(btnRep.GetComponentInChildren<Text>(), "REPLAYS", true);
            y -= step;

            var btnQuest = createPlaqueBtn("BtnOpenQuests", "QUESTS", new Vector2(0f, y), itemSize, 18, false,
                () => { questsModal.SetActive(true); questsModal.transform.SetAsLastSibling(); });
            RegisterLoc(btnQuest.GetComponentInChildren<Text>(), "QUESTS", true);
            y -= step;

            var btnLead = createPlaqueBtn("BtnOpenLeaderboards", "LEADERBOARDS", new Vector2(0f, y), itemSize, 18, false,
                () => { leaderboardsModal.SetActive(true); leaderboardsModal.transform.SetAsLastSibling(); });
            RegisterLoc(btnLead.GetComponentInChildren<Text>(), "LEADERBOARDS", true);
            y -= step;

            var btnCodex = createPlaqueBtn("BtnOpenCodex", "CODEX", new Vector2(0f, y), itemSize, 18, false,
                () => { codexModal.SetActive(true); codexModal.transform.SetAsLastSibling(); });
            RegisterLoc(btnCodex.GetComponentInChildren<Text>(), "CODEX", true);
            y -= (step + 6f);

            // Stacked Bottom Pair: SETTINGS above QUIT (Unified size & weight with all Main Menu items)
            var btnSet = createPlaqueBtn("BtnOpenSettings", "SETTINGS", new Vector2(0f, y), itemSize, 18, false,
                () =>
                {
                    refreshMainMenuSettingsUi();
                    settingsModal.SetActive(true);
                    settingsModal.transform.SetAsLastSibling();
                });
            RegisterLoc(btnSet.GetComponentInChildren<Text>(), "SETTINGS", true);
            y -= step;

            var quitBtn = createPlaqueBtn("BtnQuitApp", "QUIT", new Vector2(0f, y), itemSize, 18, false,
                () => Application.Quit());
            var quitTxt = quitBtn.GetComponentInChildren<Text>();
            if (quitTxt != null)
            {
                quitTxt.color = new Color(0.96f, 0.72f, 0.68f);
                RegisterLoc(quitTxt, "QUIT", true);
            }

            // Register Feature Modal titles & bodies for live language switching
            if (campaignModal != null)
            {
                RegisterLoc(campaignModal.transform.Find("Title")?.GetComponent<Text>(), "CAMPAIGN_TITLE", true);
                RegisterLoc(campaignModal.transform.Find("Body")?.GetComponent<Text>(), "CAMPAIGN_BODY", false);
                RegisterLoc(campaignModal.transform.Find("BtnAct_0")?.GetComponentInChildren<Text>(), "CAMP_CH1", false);
                RegisterLoc(campaignModal.transform.Find("BtnAct_1")?.GetComponentInChildren<Text>(), "CAMP_CH2", false);
                RegisterLoc(campaignModal.transform.Find("BtnAct_2")?.GetComponentInChildren<Text>(), "CAMP_CH3", false);
            }
            if (onlineModal != null)
            {
                RegisterLoc(onlineModal.transform.Find("Title")?.GetComponent<Text>(), "MULTI_TITLE", true);
                RegisterLoc(onlineModal.transform.Find("Body")?.GetComponent<Text>(), "MULTI_BODY", false);
                RegisterLoc(onlineModal.transform.Find("BtnAct_0")?.GetComponentInChildren<Text>(), "MULTI_1V1", false);
                RegisterLoc(onlineModal.transform.Find("BtnAct_1")?.GetComponentInChildren<Text>(), "MULTI_2V2", false);
                RegisterLoc(onlineModal.transform.Find("BtnAct_2")?.GetComponentInChildren<Text>(), "MULTI_FRIEND", false);
                RegisterLoc(onlineModal.transform.Find("BtnAct_3")?.GetComponentInChildren<Text>(), "MULTI_AI", false);
            }
            if (tournamentsModal != null)
            {
                RegisterLoc(tournamentsModal.transform.Find("Title")?.GetComponent<Text>(), "TOURN_TITLE", true);
                RegisterLoc(tournamentsModal.transform.Find("Body")?.GetComponent<Text>(), "TOURN_BODY", false);
            }
            if (shopModal != null)
            {
                RegisterLoc(shopModal.transform.Find("Title")?.GetComponent<Text>(), "SHOP_TITLE", true);
                RegisterLoc(shopModal.transform.Find("Body")?.GetComponent<Text>(), "SHOP_BODY", false);
            }
            if (questsModal != null)
            {
                RegisterLoc(questsModal.transform.Find("Title")?.GetComponent<Text>(), "QUESTS_TITLE", true);
                RegisterLoc(questsModal.transform.Find("Body")?.GetComponent<Text>(), "QUESTS_BODY", false);
            }
            if (leaderboardsModal != null)
            {
                RegisterLoc(leaderboardsModal.transform.Find("Title")?.GetComponent<Text>(), "LEADERS_TITLE", true);
                RegisterLoc(leaderboardsModal.transform.Find("Body")?.GetComponent<Text>(), "LEADERS_BODY", false);
            }
            if (codexModal != null)
            {
                RegisterLoc(codexModal.transform.Find("Title")?.GetComponent<Text>(), "CODEX_TITLE", true);
                RegisterLoc(codexModal.transform.Find("Body")?.GetComponent<Text>(), "CODEX_BODY", false);
            }

            // =========================================================================
            // DEV & AI LAB MODAL (Hidden Behind Discreet Bottom-Right "DEV LAB" Button)
            // =========================================================================
            var devLabModal = GameBootstrapper.CreateOrnatePanel(mainMenuOverlay.transform, "DevLabOverlayModal",
                new Color(0.03f, 0.05f, 0.09f, 0.97f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(1140f, 700f));
            var devLabOutline = devLabModal.AddComponent<Outline>();
            devLabOutline.effectColor = new Color(0.84f, 0.68f, 0.36f, 0.82f);
            devLabOutline.effectDistance = new Vector2(2f, 2f);

            var devTitle = GameBootstrapper.CreateText(devLabModal.transform, "DevLabTitle",
                "🧪  DECK OF VEILS — DEVELOPER & AI TESTING LAB", 20,
                new Color(0.96f, 0.86f, 0.55f), TextAnchor.MiddleCenter, new Vector2(0f, 312f), new Vector2(960f, 34f));
            devTitle.fontStyle = FontStyle.Bold;
            GameBootstrapper.AddTextShadow(devTitle);

            GameBootstrapper.CreateBeveledButton(devLabModal.transform, "BtnOpenAudioLab",
                "🔊 AUDIO SOUND LAB",
                new Color(0.14f, 0.34f, 0.42f, 0.96f), new Color(0.95f, 0.96f, 1f),
                new Vector2(-468f, 312f), new Vector2(174f, 34f), 11,
                () => AudioSoundLab.Open());

            GameBootstrapper.CreateBeveledButton(devLabModal.transform, "BtnDevLabClose",
                "✕ CLOSE",
                new Color(0.40f, 0.14f, 0.16f, 0.96f), Color.white,
                new Vector2(495f, 312f), new Vector2(110f, 34f), 12,
                () => devLabModal.SetActive(false));

            // Row 1: Simulator, AI Coach, VFX Lab, Random Duel, Fresh Match
            GameBootstrapper.CreateBeveledButton(devLabModal.transform, "BtnOpenSimulator",
                "🧪 CARD SIMULATOR",
                new Color(0.08f, 0.36f, 0.46f, 0.96f), new Color(0.90f, 1f, 1f),
                new Vector2(-436f, 250f), new Vector2(204f, 44f), 12,
                () => { devLabModal.SetActive(false); OpenCardSimulator(); });

            GameBootstrapper.CreateBeveledButton(devLabModal.transform, "BtnOpenCoachReplay",
                "🎬 AI REPLAY COACH",
                new Color(0.42f, 0.30f, 0.08f, 0.96f), new Color(1f, 0.95f, 0.78f),
                new Vector2(-218f, 250f), new Vector2(204f, 44f), 12,
                () => { devLabModal.SetActive(false); OpenAICoachReplay(); });

            GameBootstrapper.CreateBeveledButton(devLabModal.transform, "BtnSpellVfxGallery",
                "✦ SPELL VFX LAB",
                new Color(0.28f, 0.16f, 0.46f, 0.96f), new Color(0.95f, 0.90f, 1f),
                new Vector2(0f, 250f), new Vector2(204f, 44f), 12,
                () => SpellVFXGallery.Open());

            GameBootstrapper.CreateBeveledButton(devLabModal.transform, "BtnRandomDeckDuelV4",
                "🎲 RANDOM DUEL (V4)",
                new Color(0.10f, 0.42f, 0.26f, 0.96f), new Color(0.95f, 1f, 0.90f),
                new Vector2(218f, 250f), new Vector2(204f, 44f), 12,
                () =>
                {
                    devLabModal.SetActive(false);
                    if (GameManager.Instance != null)
                    {
                        GameManager.Instance.ConfigureRandomDeckDuel();
                        pendingFreshMatchOnSelectionChange = true;
                    }
                    RefreshOpponentAndDeckBadges();
                    StartOrResumeMatch();
                });

            GameBootstrapper.CreateBeveledButton(devLabModal.transform, "BtnRestartFreshMatch",
                "🔄 FRESH MATCH",
                new Color(0.16f, 0.24f, 0.34f, 0.96f), new Color(0.90f, 0.95f, 1f),
                new Vector2(436f, 250f), new Vector2(204f, 44f), 12,
                () =>
                {
                    devLabModal.SetActive(false);
                    pendingFreshMatchOnSelectionChange = true;
                    StartOrResumeMatch();
                });

            // Row 2: AI Opponent Selection (42 Brains)
            var oppBox = GameBootstrapper.CreateOrnatePanel(devLabModal.transform, "OpponentSelectionPanel",
                new Color(0.06f, 0.09f, 0.16f, 0.95f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0f, 182f), new Vector2(1076f, 52f));
            var oppBoxOutline = oppBox.AddComponent<Outline>();
            oppBoxOutline.effectColor = new Color(0.32f, 0.52f, 0.78f, 0.80f);

            GameBootstrapper.CreateBeveledButton(oppBox.transform, "BtnOppPrev",
                "◀ PREV AI",
                new Color(0.16f, 0.24f, 0.38f, 0.98f), Color.white,
                new Vector2(-470f, 0f), new Vector2(110f, 34f), 11,
                () =>
                {
                    if (GameManager.Instance != null)
                    {
                        GameManager.Instance.CycleOpponentModel41(-1);
                        pendingFreshMatchOnSelectionChange = true;
                    }
                    RefreshOpponentAndDeckBadges();
                });

            GameBootstrapper.CreateBeveledButton(oppBox.transform, "BtnPickOpponent41",
                "🧠 CHOOSE AI OPPONENT (42 BRAINS)",
                new Color(0.24f, 0.18f, 0.52f, 0.98f), new Color(0.96f, 0.92f, 1f),
                new Vector2(-268f, 0f), new Vector2(268f, 34f), 11,
                () => OpenModelPicker(ModelPickerMode.OpponentBrainAndDeck));

            opponentStatusText = GameBootstrapper.CreateText(oppBox.transform, "OpponentStatusText",
                "Active AI Brain & Deck: [Style] Pyro • V3 Apex Mythic", 12,
                new Color(0.96f, 0.90f, 0.72f), TextAnchor.MiddleCenter, new Vector2(142f, 0f), new Vector2(520f, 36f));
            opponentStatusText.fontStyle = FontStyle.Bold;
            GameBootstrapper.AddTextShadow(opponentStatusText);

            GameBootstrapper.CreateBeveledButton(oppBox.transform, "BtnOppNext",
                "NEXT AI ▶",
                new Color(0.16f, 0.24f, 0.38f, 0.98f), Color.white,
                new Vector2(470f, 0f), new Vector2(110f, 34f), 11,
                () =>
                {
                    if (GameManager.Instance != null)
                    {
                        GameManager.Instance.CycleOpponentModel41(1);
                        pendingFreshMatchOnSelectionChange = true;
                    }
                    RefreshOpponentAndDeckBadges();
                });

            // Row 3: Player Deck Selection (42 AI Decks / Mirror / Draft / Custom)
            var deckBox = GameBootstrapper.CreateOrnatePanel(devLabModal.transform, "PlayerDeckSelectionPanel",
                new Color(0.05f, 0.07f, 0.12f, 0.95f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0f, 102f), new Vector2(1076f, 78f));
            var deckBoxOutline = deckBox.AddComponent<Outline>();
            deckBoxOutline.effectColor = new Color(0.24f, 0.42f, 0.62f, 0.80f);

            GameBootstrapper.CreateBeveledButton(deckBox.transform, "BtnPickPlayerDeck41",
                "📚 CHOOSE FROM 42 AI DECKS", new Color(0.16f, 0.36f, 0.58f, 0.98f), Color.white,
                new Vector2(-385f, 12f), new Vector2(260f, 32f), 11,
                () => OpenModelPicker(ModelPickerMode.PlayerDeckOnly));

            GameBootstrapper.CreateBeveledButton(deckBox.transform, "BtnMirrorOppDeck",
                "🪞 MIRROR OPPONENT DECK", new Color(0.36f, 0.22f, 0.50f, 0.98f), new Color(0.95f, 0.92f, 1f),
                new Vector2(-115f, 12f), new Vector2(246f, 32f), 11,
                () =>
                {
                    if (GameManager.Instance != null)
                    {
                        GameManager.Instance.SetPlayerDeckModel41(GameManager.Instance.selectedOpponentModelId);
                        pendingFreshMatchOnSelectionChange = true;
                    }
                    RefreshOpponentAndDeckBadges();
                });

            GameBootstrapper.CreateBeveledButton(deckBox.transform, "BtnDeckDraft",
                "🎲 BALANCED DRAFT", new Color(0.18f, 0.38f, 0.28f, 0.95f), Color.white,
                new Vector2(145f, 12f), new Vector2(236f, 32f), 11,
                () => SetPlayerDeckInMenu(GameManager.PlayerDeckSelection.BalancedDraft));

            GameBootstrapper.CreateBeveledButton(deckBox.transform, "BtnDeckCustom",
                "🛠️ CUSTOM BUILDER", new Color(0.44f, 0.26f, 0.14f, 0.95f), new Color(1f, 0.95f, 0.85f),
                new Vector2(398f, 12f), new Vector2(236f, 32f), 11,
                () => { devLabModal.SetActive(false); OpenDeckBuilder(); });

            playerDeckStatusText = GameBootstrapper.CreateText(deckBox.transform, "PlayerDeckStatus",
                "Selected Deck: [Free] Free_02 (Apex) Settled Deck (40 Cards)", 11,
                new Color(0.85f, 1f, 0.90f), TextAnchor.MiddleCenter, new Vector2(0f, -22f), new Vector2(1020f, 20f));
            GameBootstrapper.AddTextShadow(playerDeckStatusText);

            // Row 4: Arena Lab Sync & Category Shortcuts
            GameBootstrapper.CreateBeveledButton(devLabModal.transform, "BtnSyncArenaLabLive",
                "🔄 SYNC ARENA_LAB_V2", new Color(0.12f, 0.40f, 0.28f, 0.96f), new Color(0.90f, 1f, 0.94f),
                new Vector2(-436f, 30f), new Vector2(204f, 36f), 11,
                () =>
                {
                    if (GameManager.Instance != null)
                    {
                        GameManager.Instance.ReloadLiveArenaLabV2();
                        pendingFreshMatchOnSelectionChange = true;
                    }
                    RefreshMainMenuSummary(forceRescan: true);
                });

            GameBootstrapper.CreateBeveledButton(devLabModal.transform, "BtnQuickMonsters",
                "🐺 MONSTERS", new Color(0.16f, 0.22f, 0.34f, 0.96f), new Color(0.90f, 0.95f, 1f),
                new Vector2(-218f, 30f), new Vector2(204f, 36f), 11,
                () => { devLabModal.SetActive(false); OpenGallery(TypeFilter.Monsters, ArtStatusFilter.All); });

            GameBootstrapper.CreateBeveledButton(devLabModal.transform, "BtnQuickSpells",
                "📜 SPELLS", new Color(0.26f, 0.16f, 0.38f, 0.96f), new Color(0.94f, 0.90f, 1f),
                new Vector2(0f, 30f), new Vector2(204f, 36f), 11,
                () => { devLabModal.SetActive(false); OpenGallery(TypeFilter.Spells, ArtStatusFilter.All); });

            GameBootstrapper.CreateBeveledButton(devLabModal.transform, "BtnQuickCovenants",
                "⚖️ COVENANTS", new Color(0.46f, 0.14f, 0.18f, 0.96f), new Color(1f, 0.92f, 0.72f),
                new Vector2(218f, 30f), new Vector2(204f, 36f), 11,
                () => { devLabModal.SetActive(false); OpenGallery(TypeFilter.Covenants, ArtStatusFilter.All); });

            GameBootstrapper.CreateBeveledButton(devLabModal.transform, "BtnQuickEnvsAndSpirits",
                "🌋 ENVS & SPIRITS", new Color(0.12f, 0.28f, 0.32f, 0.96f), new Color(0.88f, 0.98f, 1f),
                new Vector2(436f, 30f), new Vector2(204f, 36f), 11,
                () => { devLabModal.SetActive(false); OpenGallery(TypeFilter.Environments, ArtStatusFilter.All); });

            // Row 5: Asset Completion Audit Box
            var auditPanel = GameBootstrapper.CreateOrnatePanel(devLabModal.transform, "AssetAuditPanel",
                new Color(0.02f, 0.04f, 0.07f, 0.96f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0f, -162f), new Vector2(1076f, 310f));
            var auditOutline = auditPanel.AddComponent<Outline>();
            auditOutline.effectColor = new Color(0.24f, 0.36f, 0.52f, 0.80f);

            var auditHeader = GameBootstrapper.CreateText(auditPanel.transform, "AuditHeader",
                "📊 PROJECT CARD & ARTWORK COMPLETION STATUS", 15,
                new Color(0.96f, 0.86f, 0.55f), TextAnchor.MiddleCenter, new Vector2(0f, 128f), new Vector2(1020f, 26f));
            auditHeader.fontStyle = FontStyle.Bold;
            GameBootstrapper.AddTextShadow(auditHeader);

            mainMenuStatsText = GameBootstrapper.CreateText(auditPanel.transform, "MainMenuStatsText",
                "Scanning card database and artwork assets...", 13,
                new Color(0.88f, 0.94f, 1f), TextAnchor.MiddleCenter, new Vector2(0f, -12f), new Vector2(1020f, 240f));
            mainMenuStatsText.lineSpacing = 1.25f;
            GameBootstrapper.AddTextShadow(mainMenuStatsText);

            devLabModal.SetActive(false);

            // Discreet Bottom-Right "DEV LAB" Button
            var devLabBtn = GameBootstrapper.CreateBeveledButton(mainMenuOverlay.transform, "BtnOpenDevLab",
                "🧪 DEV LAB",
                new Color(0.06f, 0.08f, 0.12f, 0.82f), new Color(0.76f, 0.82f, 0.92f),
                Vector2.zero, new Vector2(124f, 34f), 11,
                () =>
                {
                    RefreshMainMenuSummary(forceRescan: true);
                    RefreshOpponentAndDeckBadges();
                    devLabModal.SetActive(true);
                    devLabModal.transform.SetAsLastSibling();
                });
            var devRt = devLabBtn.GetComponent<RectTransform>();
            devRt.anchorMin = new Vector2(1f, 0f);
            devRt.anchorMax = new Vector2(1f, 0f);
            devRt.pivot = new Vector2(1f, 0f);
            devRt.anchoredPosition = new Vector2(-24f, 22f);
        }

        private void SetPlayerDeckInMenu(GameManager.PlayerDeckSelection deck)
        {
            if (GameManager.Instance != null)
            {
                GameManager.Instance.SetPlayerDeck(deck);
                pendingFreshMatchOnSelectionChange = true;
            }
            RefreshOpponentAndDeckBadges();
        }

        private void RefreshOpponentAndDeckBadges()
        {
            var gm = GameManager.Instance;
            if (gm == null) return;

            string oppDisplay = gm.GetOpponentDisplayName();
            if (opponentStatusText != null)
            {
                if (gm.aiUseRandomDeck)
                {
                    opponentStatusText.text =
                        $"🎲 Master Fighter V4 (Cycle 139)  |  Random 40-Card Deck  |  V4B1 Brain Active";
                }
                else
                {
                    var entry = gm.GetModelEntryById(gm.selectedOpponentModelId);
                    if (entry != null)
                    {
                        opponentStatusText.text =
                            $"🧠 {entry.display_name}  |  M:{entry.matches}  ELO:{entry.elo:0}  |  {gm.liveArenaSyncStatus}";
                    }
                    else
                    {
                        opponentStatusText.text = $"Active Opponent: {oppDisplay}";
                    }
                }
            }

            if (playerDeckStatusText != null)
            {
                playerDeckStatusText.text = $"Your 40-Card Deck: {gm.GetSelectedDeckDisplayName()}";
            }

            if (startBtnLabelText != null)
            {
                string key = (gm.isMatchStarted && !pendingFreshMatchOnSelectionChange)
                    ? "RESUME_DUEL"
                    : "PLAY";
                LocalizationManager.ApplyToText(startBtnLabelText, key, key == "RESUME_DUEL" ? "RESUME DUEL" : "PLAY", true);
            }
        }

        // =========================================================================
        // 1.5 FULL-SCREEN 42-MODEL NEURAL AI & DECK SELECTOR MODAL
        // =========================================================================
        private void BuildModelPickerOverlay(Transform parent)
        {
            modelPickerOverlay = GameBootstrapper.CreatePanel(parent, "ModelPicker41Overlay",
                new Color(0.02f, 0.03f, 0.06f, 0.99f),
                Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero);

            var modalFrame = GameBootstrapper.CreateOrnatePanel(modelPickerOverlay.transform, "ModelPickerFrame",
                new Color(0.04f, 0.06f, 0.11f, 1f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(1820f, 1000f));
            var frameOut = modalFrame.AddComponent<Outline>();
            frameOut.effectColor = new Color(0.42f, 0.68f, 0.96f, 0.90f);
            frameOut.effectDistance = new Vector2(2f, 2f);

            // Top Header
            var topBar = GameBootstrapper.CreateOrnatePanel(modalFrame.transform, "ModelPickerTopBar",
                new Color(0.08f, 0.12f, 0.22f, 0.98f),
                new Vector2(0.5f, 1f), new Vector2(0.5f, 1f), new Vector2(0f, -44f), new Vector2(1780f, 68f));

            modelPickerTitleText = GameBootstrapper.CreateText(topBar.transform, "ModelPickerTitle",
                "🧠 SELECT AI OPPONENT (42 TRAINED NEURAL BRAINS & 40-CARD DECKS)", 22,
                new Color(0.96f, 0.88f, 0.62f), TextAnchor.MiddleLeft, new Vector2(-120f, 0f), new Vector2(1420f, 44f));
            modelPickerTitleText.fontStyle = FontStyle.Bold;
            GameBootstrapper.AddTextShadow(modelPickerTitleText);

            GameBootstrapper.CreateBeveledButton(topBar.transform, "BtnCloseModelPicker",
                "✖ CLOSE",
                new Color(0.46f, 0.16f, 0.18f, 0.98f), Color.white,
                new Vector2(800f, 0f), new Vector2(130f, 42f), 13,
                () => { if (modelPickerOverlay != null) modelPickerOverlay.SetActive(false); });

            // Category Filter Tabs Row (7 Categories across 1,780px bar)
            var catBar = GameBootstrapper.CreateOrnatePanel(modalFrame.transform, "ModelPickerCategoryBar",
                new Color(0.06f, 0.09f, 0.16f, 0.96f),
                new Vector2(0.5f, 1f), new Vector2(0.5f, 1f), new Vector2(0f, -110f), new Vector2(1780f, 50f));

            modelPickerCatButtons.Clear();
            var catDefs = new (string key, string label, Color col)[]
            {
                ("All", "ALL MODELS (42)", new Color(0.20f, 0.34f, 0.56f, 0.96f)),
                ("Free", "FREE MODELS (10)", new Color(0.18f, 0.42f, 0.34f, 0.96f)),
                ("Playstyle", "PLAYSTYLE (10)", new Color(0.44f, 0.24f, 0.52f, 0.96f)),
                ("Environment", "ENVIRONMENT (10)", new Color(0.52f, 0.28f, 0.16f, 0.96f)),
                ("Tribe", "TRIBE CLANS (10)", new Color(0.20f, 0.36f, 0.48f, 0.96f)),
                ("Anomaly", "GLITCH_41 (1)", new Color(0.58f, 0.14f, 0.22f, 0.96f)),
                ("Blitz", "BLITZ_42 (1)", new Color(0.68f, 0.36f, 0.08f, 0.96f)),
            };
            float catStartX = -756f;
            float catStep = 252f;
            for (int i = 0; i < catDefs.Length; i++)
            {
                var cd = catDefs[i];
                var btn = GameBootstrapper.CreateBeveledButton(catBar.transform, $"BtnCat_{cd.key}",
                    cd.label, cd.col, Color.white,
                    new Vector2(catStartX + i * catStep, 0f), new Vector2(240f, 36f), 11,
                    () =>
                    {
                        modelPickerCategoryFilter = cd.key;
                        RefreshModelPickerGrid();
                    });
                var img = btn.GetComponent<Image>();
                var ol = btn.GetComponent<Outline>() ?? btn.gameObject.AddComponent<Outline>();
                modelPickerCatButtons.Add(new ButtonHighlightPair { key = cd.key, bg = img, outline = ol, baseColor = cd.col });
            }

            // Left Scrollable 41-Model Grid Panel
            var leftPanel = GameBootstrapper.CreateOrnatePanel(modalFrame.transform, "ModelGridPanel",
                new Color(0.03f, 0.05f, 0.09f, 0.98f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(-290f, -68f), new Vector2(1190f, 804f));

            var scrollGo = new GameObject("ModelScrollRect", typeof(RectTransform), typeof(ScrollRect), typeof(RectMask2D));
            scrollGo.transform.SetParent(leftPanel.transform, false);
            var scrollRt = scrollGo.GetComponent<RectTransform>();
            scrollRt.anchorMin = Vector2.zero;
            scrollRt.anchorMax = Vector2.one;
            scrollRt.offsetMin = new Vector2(12f, 12f);
            scrollRt.offsetMax = new Vector2(-12f, -12f);

            var contentGo = new GameObject("Content", typeof(RectTransform), typeof(GridLayoutGroup), typeof(ContentSizeFitter));
            contentGo.transform.SetParent(scrollGo.transform, false);
            var contentRt = contentGo.GetComponent<RectTransform>();
            contentRt.anchorMin = new Vector2(0f, 1f);
            contentRt.anchorMax = new Vector2(1f, 1f);
            contentRt.pivot = new Vector2(0.5f, 1f);
            contentRt.anchoredPosition = Vector2.zero;
            contentRt.sizeDelta = new Vector2(0f, 800f);

            var glg = contentGo.GetComponent<GridLayoutGroup>();
            glg.cellSize = new Vector2(368f, 76f);
            glg.spacing = new Vector2(12f, 10f);
            glg.padding = new RectOffset(8, 8, 8, 12);
            glg.constraint = GridLayoutGroup.Constraint.FixedColumnCount;
            glg.constraintCount = 3;

            var csf = contentGo.GetComponent<ContentSizeFitter>();
            csf.verticalFit = ContentSizeFitter.FitMode.PreferredSize;

            var sr = scrollGo.GetComponent<ScrollRect>();
            sr.content = contentRt;
            sr.viewport = scrollRt;
            sr.horizontal = false;
            sr.vertical = true;
            sr.scrollSensitivity = 36f;

            modelPickerGridContent = contentGo.transform;

            // Right Live 40-Card Deck Inspector Panel
            var rightPanel = GameBootstrapper.CreateOrnatePanel(modalFrame.transform, "ModelDeckPreviewPanel",
                new Color(0.05f, 0.08f, 0.14f, 0.98f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(605f, -68f), new Vector2(575f, 804f));
            var rOut = rightPanel.AddComponent<Outline>();
            rOut.effectColor = new Color(0.86f, 0.72f, 0.34f, 0.85f);

            modelPickerPreviewHeaderText = GameBootstrapper.CreateText(rightPanel.transform, "PreviewHeader",
                "MODEL DECK INSPECTOR", 16,
                new Color(0.98f, 0.88f, 0.56f), TextAnchor.MiddleCenter, new Vector2(0f, 368f), new Vector2(545f, 44f));
            modelPickerPreviewHeaderText.fontStyle = FontStyle.Bold;
            GameBootstrapper.AddTextShadow(modelPickerPreviewHeaderText);

            modelPickerPreviewSummaryText = GameBootstrapper.CreateText(rightPanel.transform, "PreviewSummary",
                "Select any model on the left to inspect its 40-card settled deck.", 12,
                new Color(0.78f, 0.92f, 1f), TextAnchor.MiddleCenter, new Vector2(0f, 322f), new Vector2(545f, 40f));
            GameBootstrapper.AddTextShadow(modelPickerPreviewSummaryText);

            // Scrollable Card List inside Right Preview Panel
            var deckScrollGo = new GameObject("DeckPreviewScroll", typeof(RectTransform), typeof(ScrollRect), typeof(RectMask2D));
            deckScrollGo.transform.SetParent(rightPanel.transform, false);
            var dsRt = deckScrollGo.GetComponent<RectTransform>();
            dsRt.anchorMin = new Vector2(0.5f, 0.5f);
            dsRt.anchorMax = new Vector2(0.5f, 0.5f);
            dsRt.sizeDelta = new Vector2(545f, 590f);
            dsRt.anchoredPosition = new Vector2(0f, -2f);

            var dsContent = new GameObject("DeckTextContent", typeof(RectTransform), typeof(ContentSizeFitter));
            dsContent.transform.SetParent(deckScrollGo.transform, false);
            var dscRt = dsContent.GetComponent<RectTransform>();
            dscRt.anchorMin = new Vector2(0f, 1f);
            dscRt.anchorMax = new Vector2(1f, 1f);
            dscRt.pivot = new Vector2(0.5f, 1f);
            dscRt.anchoredPosition = Vector2.zero;
            dscRt.sizeDelta = new Vector2(0f, 590f);
            var dCsf = dsContent.GetComponent<ContentSizeFitter>();
            dCsf.verticalFit = ContentSizeFitter.FitMode.PreferredSize;

            modelPickerPreviewCardsText = dsContent.AddComponent<Text>();
            modelPickerPreviewCardsText.font = GameBootstrapper.GetFont();
            modelPickerPreviewCardsText.fontSize = 12;
            modelPickerPreviewCardsText.color = new Color(0.90f, 0.95f, 1f);
            modelPickerPreviewCardsText.alignment = TextAnchor.UpperLeft;
            modelPickerPreviewCardsText.lineSpacing = 1.22f;
            modelPickerPreviewCardsText.supportRichText = true;

            var dSr = deckScrollGo.GetComponent<ScrollRect>();
            dSr.content = dscRt;
            dSr.viewport = dsRt;
            dSr.horizontal = false;
            dSr.vertical = true;
            dSr.scrollSensitivity = 32f;

            // Confirm Button at Bottom of Right Preview Panel
            var confirmBtn = GameBootstrapper.CreateBeveledButton(rightPanel.transform, "BtnConfirmModelPick",
                "✅ CONFIRM SELECTION",
                new Color(0.14f, 0.48f, 0.26f, 0.98f), Color.white,
                new Vector2(0f, -352f), new Vector2(520f, 56f), 16,
                () => ConfirmModelPickerSelection());
            modelPickerConfirmBtnText = confirmBtn.GetComponentInChildren<Text>();

            modelPickerOverlay.SetActive(false);
        }

        private void OpenModelPicker(ModelPickerMode mode)
        {
            modelPickerMode = mode;
            var gm = GameManager.Instance;
            if (gm != null)
            {
                gm.LoadV2Roster41();
                modelPickerPreviewId = (mode == ModelPickerMode.OpponentBrainAndDeck)
                    ? gm.selectedOpponentModelId
                    : (string.IsNullOrEmpty(gm.selectedPlayerModelDeckId) ? gm.selectedOpponentModelId : gm.selectedPlayerModelDeckId);
            }

            if (modelPickerTitleText != null)
            {
                int totalModelsCount = gm != null ? gm.GetRoster41Models().Count : 42;
                if (totalModelsCount <= 0) totalModelsCount = 42;
                modelPickerTitleText.text = (mode == ModelPickerMode.OpponentBrainAndDeck)
                    ? $"🧠 CHALLENGE ANY OF THE {totalModelsCount} TRAINED NEURAL AI MODELS (BRAIN + 40-CARD DECK)"
                    : $"📚 PICK ANY OF THE {totalModelsCount} AI SETTLED DECKS AS YOUR 40-CARD BATTLE DECK";
            }

            if (modelPickerOverlay != null)
            {
                modelPickerOverlay.SetActive(true);
                modelPickerOverlay.transform.SetAsLastSibling();
            }

            RefreshModelPickerGrid();
            RefreshModelPickerPreview(modelPickerPreviewId);
        }

        private static Color GetCategoryColor(string cat)
        {
            switch (cat)
            {
                case "Free": return new Color(0.14f, 0.34f, 0.28f, 0.96f);
                case "Playstyle": return new Color(0.32f, 0.18f, 0.42f, 0.96f);
                case "Environment": return new Color(0.42f, 0.22f, 0.14f, 0.96f);
                case "Tribe": return new Color(0.14f, 0.28f, 0.42f, 0.96f);
                case "Anomaly": return new Color(0.50f, 0.12f, 0.20f, 0.96f);
                case "Blitz": return new Color(0.54f, 0.26f, 0.08f, 0.96f);
                default: return new Color(0.18f, 0.24f, 0.36f, 0.96f);
            }
        }

        private void RefreshModelPickerGrid()
        {
            if (modelPickerGridContent == null || GameManager.Instance == null) return;

            foreach (var pair in modelPickerCatButtons)
            {
                bool active = string.Equals(pair.key, modelPickerCategoryFilter, StringComparison.OrdinalIgnoreCase);
                if (pair.bg != null) pair.bg.color = active ? new Color(0.92f, 0.72f, 0.24f, 1f) : pair.baseColor;
                if (pair.outline != null) pair.outline.effectColor = active ? Color.white : new Color(0.28f, 0.42f, 0.62f, 0.75f);
            }

            for (int i = modelPickerGridContent.childCount - 1; i >= 0; i--)
                Destroy(modelPickerGridContent.GetChild(i).gameObject);

            var allModels = GameManager.Instance.GetRoster41Models();
            foreach (var entry in allModels)
            {
                if (entry == null) continue;
                if (modelPickerCategoryFilter != "All" &&
                    !string.Equals(entry.category, modelPickerCategoryFilter, StringComparison.OrdinalIgnoreCase))
                    continue;

                var localEntry = entry;
                bool isSelected = string.Equals(localEntry.model_id, modelPickerPreviewId, StringComparison.OrdinalIgnoreCase);
                Color bgCol = isSelected ? new Color(0.20f, 0.44f, 0.72f, 1f) : GetCategoryColor(localEntry.category);

                string btnLabel = $"{localEntry.display_name}\nMatches: {localEntry.matches}  •  ELO: {localEntry.elo:0}  •  WR: {localEntry.win_rate:0.0}%";
                var btn = GameBootstrapper.CreateBeveledButton(modelPickerGridContent, $"ModelBtn_{localEntry.model_id}",
                    btnLabel, bgCol, Color.white, Vector2.zero, new Vector2(368f, 76f), 11,
                    () =>
                    {
                        modelPickerPreviewId = localEntry.model_id;
                        RefreshModelPickerGrid();
                        RefreshModelPickerPreview(localEntry.model_id);
                    });

                var ol = btn.GetComponent<Outline>() ?? btn.gameObject.AddComponent<Outline>();
                ol.effectColor = isSelected ? new Color(1f, 0.90f, 0.35f, 1f) : new Color(0.32f, 0.46f, 0.66f, 0.65f);
                ol.effectDistance = isSelected ? new Vector2(2.5f, 2.5f) : new Vector2(1f, 1f);
            }
        }

        private void RefreshModelPickerPreview(string modelId)
        {
            var gm = GameManager.Instance;
            if (gm == null) return;
            var entry = gm.GetModelEntryById(modelId);
            if (entry == null) return;

            if (modelPickerPreviewHeaderText != null)
                modelPickerPreviewHeaderText.text = $"{entry.display_name}\n({entry.category} Model • Neural OBS-220)";

            int monsters = 0, spells = 0, envs = 0, leaders = 0, covs = 0;
            float manaSum = 0f;
            var counts = new Dictionary<int, int>();
            if (entry.card_ids != null)
            {
                foreach (int cid in entry.card_ids)
                {
                    counts[cid] = (counts.TryGetValue(cid, out int cur) ? cur : 0) + 1;
                    if (gm.masterCardIndex.TryGetValue(cid, out var c) && c != null)
                    {
                        manaSum += c.cost;
                        if (c.cardType == CardType.Monster) monsters++;
                        else if (c.cardType == CardType.Spell) spells++;
                        else if (c.cardType == CardType.Environment) envs++;
                        else if (c.cardType == CardType.Leader) leaders++;
                        else if (c.cardType == CardType.Covenant) covs++;
                    }
                }
            }

            int total = entry.card_ids != null ? entry.card_ids.Length : 0;
            float avgMana = total > 0 ? manaSum / total : 0f;

            if (modelPickerPreviewSummaryText != null)
            {
                modelPickerPreviewSummaryText.text =
                    $"40-Card Settled Deck | Avg Mana: {avgMana:0.00} | Unique: {counts.Count}\n" +
                    $"Monsters: {monsters} • Spells: {spells} • Envs: {envs} • Leaders: {leaders} • Covenants: {covs}";
            }

            if (modelPickerPreviewCardsText != null)
            {
                var uniqueIds = new List<int>(counts.Keys);
                uniqueIds.Sort((a, b) =>
                {
                    gm.masterCardIndex.TryGetValue(a, out var ca);
                    gm.masterCardIndex.TryGetValue(b, out var cb);
                    int ta = ca != null ? (int)ca.cardType : 9;
                    int tb = cb != null ? (int)cb.cardType : 9;
                    if (ta != tb) return ta.CompareTo(tb);
                    int ma = ca != null ? ca.cost : 0;
                    int mb = cb != null ? cb.cost : 0;
                    if (ma != mb) return ma.CompareTo(mb);
                    return a.CompareTo(b);
                });

                var sb = new System.Text.StringBuilder();
                foreach (int cid in uniqueIds)
                {
                    int qty = counts[cid];
                    if (gm.masterCardIndex.TryGetValue(cid, out var c) && c != null)
                    {
                        string stats = c.cardType == CardType.Monster ? $" [{c.atk}/{c.def}]" : "";
                        string tag = c.cardType.ToString().ToUpper();
                        sb.AppendLine($"  <b>x{qty}</b>  [{c.cost}M] <color=#FDE68A>{c.name}</color>{stats}  <color=#94A3B8>({tag} #{cid})</color>");
                    }
                    else
                    {
                        sb.AppendLine($"  <b>x{qty}</b>  Card #{cid}");
                    }
                }
                modelPickerPreviewCardsText.text = sb.ToString();
            }

            if (modelPickerConfirmBtnText != null)
            {
                modelPickerConfirmBtnText.text = (modelPickerMode == ModelPickerMode.OpponentBrainAndDeck)
                    ? $"⚔️ CHALLENGE {entry.display_name.ToUpper()}"
                    : $"🎴 PLAY WITH {entry.display_name.ToUpper()} DECK";
            }
        }

        private void ConfirmModelPickerSelection()
        {
            var gm = GameManager.Instance;
            if (gm != null && !string.IsNullOrEmpty(modelPickerPreviewId))
            {
                if (modelPickerMode == ModelPickerMode.OpponentBrainAndDeck)
                    gm.SetOpponentModel41(modelPickerPreviewId);
                else
                    gm.SetPlayerDeckModel41(modelPickerPreviewId);

                pendingFreshMatchOnSelectionChange = true;
            }
            if (modelPickerOverlay != null) modelPickerOverlay.SetActive(false);
            RefreshOpponentAndDeckBadges();
        }

        private void RefreshMainMenuSummary(bool forceRescan = false)
        {
            RefreshOpponentAndDeckBadges();

            if (mainMenuStatsText == null) return;
            if (masterCatalog.Count == 0)
            {
                mainMenuStatsText.text = "Loading V2 card catalog and neural AI roster...";
                return;
            }
            if (!forceRescan && !string.IsNullOrEmpty(cachedMainMenuSummaryText))
            {
                mainMenuStatsText.text = cachedMainMenuSummaryText;
                return;
            }

            int mTotal = 0, mArt = 0, m25D = 0;
            int sTotal = 0, sArt = 0;
            int eTotal = 0, eArt = 0;
            int lTotal = 0, lArt = 0;
            int cTotal = 0, cArt = 0;

            foreach (var c in masterCatalog)
            {
                if (c == null) continue;
                bool hasArt = HasCardArtwork(c);
                if (c.cardType == CardType.Monster)
                {
                    mTotal++;
                    if (hasArt) mArt++;
                    if (MonsterArtLoader.HasStandby25DAssets(c)) m25D++;
                }
                else if (c.cardType == CardType.Spell)
                {
                    sTotal++;
                    if (hasArt) sArt++;
                }
                else if (c.cardType == CardType.Environment)
                {
                    eTotal++;
                    if (hasArt) eArt++;
                }
                else if (c.cardType == CardType.Leader)
                {
                    lTotal++;
                    if (hasArt) lArt++;
                }
                else if (c.cardType == CardType.Covenant)
                {
                    cTotal++;
                    if (hasArt) cArt++;
                }
            }

            string[] elems = { "Fire", "Water", "Ice", "Electric", "Earth", "Nature", "Air", "Light", "Dark", "Desert" };
            int elemFramesReady = 0;
            foreach (var el in elems)
            {
                if (MonsterArtLoader.GetCardFrameOverlaySprite(el) != null) elemFramesReady++;
            }

            string[] tribes = { "Beasts", "Ghosts", "Dwarves", "Elves", "Warriors", "Giants", "Insects", "Mages", "Demons", "Celestials" };
            int clanEmblemsReady = 0;
            foreach (var tr in tribes)
            {
                if (MonsterArtLoader.GetClanEmblemSprite(tr) != null) clanEmblemsReady++;
            }

            int totalCards = mTotal + sTotal + eTotal + lTotal + cTotal;
            int totalArt = mArt + sArt + eArt + lArt + cArt;
            int totalMissing = Mathf.Max(0, totalCards - totalArt);

            cachedMainMenuSummaryText =
                $"TOTAL CARDS IN V2 CATALOG: {totalCards}   |   ✅ COMPLETED ART: {totalArt}   |   ⚠️ MISSING ART: {totalMissing}\n\n" +
                $"• 🐺 Monsters: Total {mTotal}   |   ✅ Has Art: {mArt}   |   ⚠️ Missing Art: {mTotal - mArt}   |   🎬 2.5D Standby Ready: {m25D}\n" +
                $"• 📜 Spells: Total {sTotal}   |   ✅ Has Art: {sArt}   |   ⚠️ Missing Art: {sTotal - sArt}\n" +
                $"• ⚖️ Altar Covenants: Total {cTotal}   |   ✅ Has Art: {cArt}   |   ⚠️ Missing Art: {cTotal - cArt}\n" +
                $"• 🌋 Environments (10 Elements): Total {eTotal}   |   ✅ Ground Art Ready: {eArt}   |   ⚠️ Missing: {eTotal - eArt}\n" +
                $"• 👑 Commander Spirits: Total {lTotal}   |   ✅ Has Art: {lArt}   |   ⚠️ Missing Art: {lTotal - lArt}\n\n" +
                $"• 🖼️ Elemental Card Frames: {elemFramesReady} / 10 Ready ✅     |     🛡️ Top-Left Clan Emblems: {clanEmblemsReady} / 10 Ready ✅";
            mainMenuStatsText.text = cachedMainMenuSummaryText;
        }

        // =========================================================================
        // 2. FULL-SCREEN ARCANE CARD COLLECTION (DARK FANTASY GRIMOIRE VAULT)
        // =========================================================================
        private Font GetFantasyFont()
        {
            return Resources.Load<Font>("Fonts/Metamorphous-Regular") ?? Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
        }

        private void BuildGalleryOverlay(Transform parent)
        {
            Font fantasyFont = GetFantasyFont();
            Color goldBorder = new Color(0.84f, 0.68f, 0.36f, 0.72f);
            Color goldBright = new Color(0.98f, 0.88f, 0.60f, 1f);
            Color parchmentText = new Color(0.93f, 0.88f, 0.76f, 1f);
            Color obsidianDeep = new Color(0.04f, 0.035f, 0.055f, 0.96f);
            Color obsidianPanel = new Color(0.06f, 0.055f, 0.08f, 0.94f);

            galleryOverlay = GameBootstrapper.CreatePanel(parent, "CardGalleryOverlay",
                new Color(0.025f, 0.02f, 0.035f, 1f),
                Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero);

            // Collection Vault 21:9 Black Marble Arcane Observatory Backdrop
            var bgTex = MarbleUITheme.GetTexture(MarbleUITheme.CollectionBgWide)
                        ?? Resources.Load<Texture2D>("UI/main_menu_bg");
            if (bgTex != null)
            {
                var bgGo = new GameObject("GalleryAtmosphereBg", typeof(RectTransform), typeof(RawImage), typeof(AspectRatioFitter));
                bgGo.transform.SetParent(galleryOverlay.transform, false);
                var bgRt = bgGo.GetComponent<RectTransform>();
                bgRt.anchorMin = Vector2.zero;
                bgRt.anchorMax = Vector2.one;
                bgRt.offsetMin = Vector2.zero;
                bgRt.offsetMax = Vector2.zero;
                var raw = bgGo.GetComponent<RawImage>();
                raw.texture = bgTex;
                raw.color = new Color(0.45f, 0.40f, 0.36f, 0.16f);
                raw.raycastTarget = false;
                var arf = bgGo.GetComponent<AspectRatioFitter>();
                arf.aspectMode = AspectRatioFitter.AspectMode.EnvelopeParent;
                arf.aspectRatio = (float)bgTex.width / Mathf.Max(1, bgTex.height);
            }

            // Load custom ornate button plaques for primary gallery controls
            // Pure Polished Black Marble & Matte Moon-Silver buttons (ZERO yellow!)
            Sprite pureMarbleMenuBtn = MarbleUITheme.GetSprite(MarbleUITheme.MenuBtnNormal);
            Sprite heroSpr = pureMarbleMenuBtn;
            Sprite normSpr = pureMarbleMenuBtn;
            Sprite hoverSpr = pureMarbleMenuBtn;
            if (heroSpr == null) { var heroTex = Resources.Load<Texture2D>("UI/menu_btn_hero"); if (heroTex != null) heroSpr = Sprite.Create(heroTex, new Rect(0, 0, heroTex.width, heroTex.height), new Vector2(0.5f, 0.5f)); }
            if (normSpr == null) { var normTex = Resources.Load<Texture2D>("UI/menu_btn_normal"); if (normTex != null) normSpr = Sprite.Create(normTex, new Rect(0, 0, normTex.width, normTex.height), new Vector2(0.5f, 0.5f)); }
            if (hoverSpr == null) { var hoverTex = Resources.Load<Texture2D>("UI/menu_btn_hover"); if (hoverTex != null) hoverSpr = Sprite.Create(hoverTex, new Rect(0, 0, hoverTex.width, hoverTex.height), new Vector2(0.5f, 0.5f)); }

            Func<Transform, string, string, Vector2, Vector2, int, bool, Action, Button> createGalleryPlaque =
                (p, n, lbl, pos, sz, fs, isHero, onClick) =>
                {
                    var go = new GameObject(n, typeof(RectTransform), typeof(Image), typeof(Button));
                    go.transform.SetParent(p, false);
                    var rt = go.GetComponent<RectTransform>();
                    rt.anchorMin = new Vector2(0.5f, 0.5f);
                    rt.anchorMax = new Vector2(0.5f, 0.5f);
                    rt.pivot = new Vector2(0.5f, 0.5f);
                    rt.anchoredPosition = pos;
                    rt.sizeDelta = sz;

                    var img = go.GetComponent<Image>();
                    img.sprite = isHero ? (heroSpr ?? normSpr) : normSpr;
                    img.color = Color.white;

                    var btn = go.GetComponent<Button>();
                    btn.targetGraphic = img;
                    if (hoverSpr != null)
                    {
                        btn.transition = Selectable.Transition.SpriteSwap;
                        btn.spriteState = new SpriteState { highlightedSprite = hoverSpr, pressedSprite = hoverSpr, selectedSprite = hoverSpr };
                    }
                    btn.onClick.AddListener(() =>
                    {
                        if (n == "BtnBackToMenu") SoundManager.Instance?.PlayUiBack();
                        else SoundManager.Instance?.PlayUiClick();
                        onClick?.Invoke();
                    });
                    AttachUiHoverSfx(go);

                    var tGo = new GameObject("Label", typeof(RectTransform), typeof(Text));
                    tGo.transform.SetParent(go.transform, false);
                    var trt = tGo.GetComponent<RectTransform>();
                    trt.anchorMin = Vector2.zero; trt.anchorMax = Vector2.one;
                    trt.offsetMin = new Vector2(10f, 1f); trt.offsetMax = new Vector2(-10f, -1f);
                    var t = tGo.GetComponent<Text>();
                    t.text = lbl;
                    t.font = fantasyFont;
                    t.fontSize = fs;
                    t.fontStyle = FontStyle.Normal;
                    t.alignment = TextAnchor.MiddleCenter;
                    t.color = isHero ? goldBright : parchmentText;
                    t.raycastTarget = false;
                    var sh = tGo.AddComponent<Shadow>();
                    sh.effectColor = new Color(0f, 0f, 0f, 0.92f);
                    sh.effectDistance = new Vector2(1.2f, -1.2f);
                    return btn;
                };

            // 2.1 Top Header Bar (y = 514, height = 48)
            var topBar = GameBootstrapper.CreateOrnatePanel(galleryOverlay.transform, "GalleryTopBar",
                obsidianPanel,
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0f, 514f), new Vector2(1896f, 48f));
            var topOut = topBar.AddComponent<Outline>();
            topOut.effectColor = goldBorder;
            topOut.effectDistance = new Vector2(1.5f, 1.5f);

            createGalleryPlaque(topBar.transform, "BtnBackToMenu", "MAIN MENU",
                new Vector2(-854f, 0f), new Vector2(166f, 34f), 13, false, () => ShowMainMenu());

            createGalleryPlaque(topBar.transform, "BtnGoToBattle", "PLAY DUEL",
                new Vector2(-682f, 0f), new Vector2(160f, 34f), 13, true, () => StartOrResumeMatch());

            headerStatsText = GameBootstrapper.CreateText(topBar.transform, "GalleryHeaderStats",
                "THE ARCANE COLLECTION", 19,
                goldBright, TextAnchor.MiddleCenter, new Vector2(-30f, 0f), new Vector2(880f, 38f));
            headerStatsText.font = fantasyFont;
            headerStatsText.fontStyle = FontStyle.Normal;
            GameBootstrapper.AddTextShadow(headerStatsText);

            // View Mode Toggle Buttons on Right of Top Bar
            AddViewModeButton(topBar.transform, "Both", "HAND & FIELD", new Vector2(540f, 0f), new Vector2(164f, 30f), GalleryViewMode.BothHandAndField);
            AddViewModeButton(topBar.transform, "Hand", "HAND ONLY", new Vector2(708f, 0f), new Vector2(132f, 30f), GalleryViewMode.HandOnly);
            AddViewModeButton(topBar.transform, "Field", "FIELD ONLY", new Vector2(848f, 0f), new Vector2(134f, 30f), GalleryViewMode.FieldOnly);

            // 2.2 Filter Row 1: Card Types + Status + Tier (y = 466, height = 38)
            var filterRow1 = GameBootstrapper.CreatePanel(galleryOverlay.transform, "FilterRow1_TypeAndStatus",
                obsidianDeep,
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0f, 466f), new Vector2(1896f, 38f));
            var f1Out = filterRow1.AddComponent<Outline>();
            f1Out.effectColor = new Color(0.68f, 0.54f, 0.28f, 0.42f);

            AddTypeFilterButton(filterRow1.transform, "All", "ALL", new Vector2(-898f, 0f), new Vector2(76f, 28f), TypeFilter.All);
            AddTypeFilterButton(filterRow1.transform, "Monsters", "MONSTERS", new Vector2(-802f, 0f), new Vector2(104f, 28f), TypeFilter.Monsters);
            AddTypeFilterButton(filterRow1.transform, "Spells", "SPELLS", new Vector2(-698f, 0f), new Vector2(92f, 28f), TypeFilter.Spells);
            AddTypeFilterButton(filterRow1.transform, "Covenants", "COVENANTS", new Vector2(-588f, 0f), new Vector2(114f, 28f), TypeFilter.Covenants);
            AddTypeFilterButton(filterRow1.transform, "Environments", "ARENAS", new Vector2(-482f, 0f), new Vector2(88f, 28f), TypeFilter.Environments);
            AddTypeFilterButton(filterRow1.transform, "Leaders", "SPIRITS", new Vector2(-388f, 0f), new Vector2(88f, 28f), TypeFilter.Leaders);

            // Status filter buttons (clean muted obsidian-gold pills)
            AddStatusFilterButton(filterRow1.transform, "All", "ALL ART", new Vector2(-276f, 0f), new Vector2(94f, 28f), ArtStatusFilter.All, new Color(0.11f, 0.10f, 0.14f, 0.96f));
            AddStatusFilterButton(filterRow1.transform, "HasArt", "READY", new Vector2(-176f, 0f), new Vector2(94f, 28f), ArtStatusFilter.HasArt, new Color(0.10f, 0.18f, 0.13f, 0.96f));
            AddStatusFilterButton(filterRow1.transform, "MissingArt", "PENDING", new Vector2(-72f, 0f), new Vector2(102f, 28f), ArtStatusFilter.MissingArt, new Color(0.22f, 0.12f, 0.10f, 0.96f));
            AddStatusFilterButton(filterRow1.transform, "Has25D", "ANIMATED", new Vector2(36f, 0f), new Vector2(102f, 28f), ArtStatusFilter.Has25D, new Color(0.14f, 0.13f, 0.22f, 0.96f));

            // Tier filter buttons (All, T1..T7)
            AddTierFilterButton(filterRow1.transform, 0, "ALL TIERS", new Vector2(194f, 0f), new Vector2(92f, 28f));
            for (int t = 1; t <= 7; t++)
            {
                AddTierFilterButton(filterRow1.transform, t, $"T{t}", new Vector2(228f + t * 56f, 0f), new Vector2(48f, 28f));
            }

            // 2.3 Filter Row 2: 10 Elements (y = 426, height = 34)
            var filterRow2 = GameBootstrapper.CreatePanel(galleryOverlay.transform, "FilterRow2_Elements",
                new Color(0.035f, 0.03f, 0.05f, 0.94f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0f, 426f), new Vector2(1896f, 34f));

            string[] elemKeys = { "All", "Fire", "Water", "Ice", "Electric", "Earth", "Nature", "Air", "Light", "Dark", "Desert" };
            string[] elemLabels = {
                "ALL ELEMENTS", "FIRE", "WATER", "ICE", "ELECTRIC",
                "EARTH", "NATURE", "AIR", "LIGHT", "DARK", "DESERT"
            };
            for (int i = 0; i < elemKeys.Length; i++)
            {
                float x = -800f + i * 160f;
                AddElementFilterButton(filterRow2.transform, elemKeys[i], elemLabels[i], new Vector2(x, 0f), new Vector2(150f, 26f));
            }

            // 2.4 Filter Row 3: 10 Clans / Tribes (y = 388, height = 34)
            var filterRow3 = GameBootstrapper.CreatePanel(galleryOverlay.transform, "FilterRow3_Tribes",
                new Color(0.035f, 0.03f, 0.05f, 0.94f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0f, 388f), new Vector2(1896f, 34f));

            string[] tribeKeys = { "All", "Beasts", "Ghosts", "Dwarves", "Elves", "Warriors", "Giants", "Insects", "Mages", "Demons", "Celestials" };
            string[] tribeLabels = {
                "ALL CLANS", "BEASTS", "GHOSTS", "DWARVES", "ELVES",
                "WARRIORS", "GIANTS", "INSECTS", "MAGES", "DEMONS", "CELESTIALS"
            };
            for (int i = 0; i < tribeKeys.Length; i++)
            {
                float x = -840f + i * 168f;
                AddTribeFilterButton(filterRow3.transform, tribeKeys[i], tribeLabels[i], new Vector2(x, 0f), new Vector2(158f, 26f));
            }

            // 2.5 Left/Center Paginated Grid Area (1330 x 824, centered at x = -280, y = -48)
            var gridPanel = GameBootstrapper.CreateOrnatePanel(galleryOverlay.transform, "GalleryGridPanel",
                new Color(0.03f, 0.025f, 0.045f, 0.92f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(-280f, -48f), new Vector2(1330f, 824f));
            var gridOut = gridPanel.AddComponent<Outline>();
            gridOut.effectColor = new Color(0.76f, 0.60f, 0.32f, 0.58f);
            gridOut.effectDistance = new Vector2(1.5f, 1.5f);

            var gridObj = new GameObject("CardsGridContainer");
            gridObj.transform.SetParent(gridPanel.transform, false);
            var gridRt = gridObj.AddComponent<RectTransform>();
            gridRt.anchorMin = new Vector2(0.5f, 0.5f);
            gridRt.anchorMax = new Vector2(0.5f, 0.5f);
            gridRt.sizeDelta = new Vector2(1306f, 752f);
            gridRt.anchoredPosition = new Vector2(0f, 24f);
            gridContainer = gridObj.transform;

            // Bottom Pagination Controls inside Grid Panel
            var pageBar = GameBootstrapper.CreatePanel(gridPanel.transform, "PaginationBar",
                obsidianPanel,
                new Vector2(0.5f, 0f), new Vector2(0.5f, 0f), new Vector2(0f, 26f), new Vector2(1306f, 44f));
            var pageOut = pageBar.AddComponent<Outline>();
            pageOut.effectColor = new Color(0.72f, 0.58f, 0.30f, 0.45f);

            createGalleryPlaque(pageBar.transform, "BtnFirstPage", "FIRST", new Vector2(-560f, 0f), new Vector2(116f, 32f), 12, false, () => ChangePage(-99999));
            createGalleryPlaque(pageBar.transform, "BtnPrev10Page", "-10", new Vector2(-440f, 0f), new Vector2(96f, 32f), 12, false, () => ChangePage(-10));
            createGalleryPlaque(pageBar.transform, "BtnPrevPage", "PREV", new Vector2(-316f, 0f), new Vector2(132f, 32f), 13, false, () => ChangePage(-1));

            pageIndicatorText = GameBootstrapper.CreateText(pageBar.transform, "PageIndicatorText",
                "Page 1 / 1", 15, goldBright, TextAnchor.MiddleCenter, Vector2.zero, new Vector2(440f, 34f));
            pageIndicatorText.font = fantasyFont;
            pageIndicatorText.fontStyle = FontStyle.Normal;
            GameBootstrapper.AddTextShadow(pageIndicatorText);

            createGalleryPlaque(pageBar.transform, "BtnNextPage", "NEXT", new Vector2(316f, 0f), new Vector2(132f, 32f), 13, false, () => ChangePage(1));
            createGalleryPlaque(pageBar.transform, "BtnNext10Page", "+10", new Vector2(440f, 0f), new Vector2(96f, 32f), 12, false, () => ChangePage(10));
            createGalleryPlaque(pageBar.transform, "BtnLastPage", "LAST", new Vector2(560f, 0f), new Vector2(116f, 32f), 12, false, () => ChangePage(99999));

            // 2.6 Right Side Panel: Arcane Card Showcase Pedestal (550 x 824 at x = 670, y = -48)
            var inspectorPanel = GameBootstrapper.CreateOrnatePanel(galleryOverlay.transform, "GalleryInspectorPanel",
                new Color(0.045f, 0.038f, 0.06f, 0.95f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(670f, -48f), new Vector2(550f, 824f));
            var inspOut = inspectorPanel.AddComponent<Outline>();
            inspOut.effectColor = goldBorder;
            inspOut.effectDistance = new Vector2(2f, 2f);

            inspectorTitleText = GameBootstrapper.CreateText(inspectorPanel.transform, "InspectorTitle",
                "CARD SHOWCASE", 20,
                goldBright, TextAnchor.MiddleCenter, new Vector2(0f, 384f), new Vector2(520f, 34f));
            inspectorTitleText.font = fantasyFont;
            inspectorTitleText.fontStyle = FontStyle.Normal;
            GameBootstrapper.AddTextShadow(inspectorTitleText);

            inspectorMetaText = GameBootstrapper.CreateText(inspectorPanel.transform, "InspectorMeta",
                "", 12, new Color(0.84f, 0.78f, 0.64f), TextAnchor.MiddleCenter, new Vector2(0f, 354f), new Vector2(520f, 22f));

            // Dual Preview Stage (524 x 294 at y = 188)
            var dualStage = GameBootstrapper.CreateOrnatePanel(inspectorPanel.transform, "DualPreviewStage",
                new Color(0.025f, 0.02f, 0.035f, 0.96f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0f, 188f), new Vector2(524f, 294f));
            var stageOut = dualStage.AddComponent<Outline>();
            stageOut.effectColor = new Color(0.76f, 0.60f, 0.30f, 0.52f);

            var lblHand = GameBootstrapper.CreateText(dualStage.transform, "LblHand",
                "HAND VIEW", 13, goldBright,
                TextAnchor.MiddleCenter, new Vector2(-130f, 128f), new Vector2(230f, 24f));
            lblHand.font = fantasyFont;
            lblHand.fontStyle = FontStyle.Normal;
            GameBootstrapper.AddTextShadow(lblHand);

            var lblField = GameBootstrapper.CreateText(dualStage.transform, "LblField",
                "BATTLEFIELD VIEW", 13, goldBright,
                TextAnchor.MiddleCenter, new Vector2(130f, 128f), new Vector2(230f, 24f));
            lblField.font = fantasyFont;
            lblField.fontStyle = FontStyle.Normal;
            GameBootstrapper.AddTextShadow(lblField);

            var handHolderObj = new GameObject("InspectorHandHolder");
            handHolderObj.transform.SetParent(dualStage.transform, false);
            var hhRt = handHolderObj.AddComponent<RectTransform>();
            hhRt.anchorMin = new Vector2(0.5f, 0.5f);
            hhRt.anchorMax = new Vector2(0.5f, 0.5f);
            hhRt.sizeDelta = new Vector2(220f, 240f);
            hhRt.anchoredPosition = new Vector2(-130f, -10f);
            inspectorHandHolder = handHolderObj.transform;

            var fieldHolderObj = new GameObject("InspectorFieldHolder");
            fieldHolderObj.transform.SetParent(dualStage.transform, false);
            var fhRt = fieldHolderObj.AddComponent<RectTransform>();
            fhRt.anchorMin = new Vector2(0.5f, 0.5f);
            fhRt.anchorMax = new Vector2(0.5f, 0.5f);
            fhRt.sizeDelta = new Vector2(220f, 240f);
            fhRt.anchoredPosition = new Vector2(130f, -10f);
            inspectorFieldHolder = fieldHolderObj.transform;

            // Compact Asset Status Strip
            var checklistPanel = GameBootstrapper.CreateOrnatePanel(inspectorPanel.transform, "AssetChecklistPanel",
                new Color(0.055f, 0.048f, 0.072f, 0.94f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0f, 2f), new Vector2(524f, 64f));
            var chkOut = checklistPanel.AddComponent<Outline>();
            chkOut.effectColor = new Color(0.68f, 0.54f, 0.28f, 0.38f);

            inspectorChecklistText = GameBootstrapper.CreateText(checklistPanel.transform, "ChecklistBody",
                "", 10, parchmentText, TextAnchor.MiddleLeft, Vector2.zero, new Vector2(502f, 52f));
            inspectorChecklistText.lineSpacing = 1.15f;
            inspectorChecklistText.supportRichText = true;
            inspectorChecklistText.resizeTextForBestFit = true;
            inspectorChecklistText.resizeTextMinSize = 8;
            inspectorChecklistText.resizeTextMaxSize = 11;

            // Prominent Card Traits, Passives & Active Skills Grimoire Box
            var abilitiesPanel = GameBootstrapper.CreateOrnatePanel(inspectorPanel.transform, "AbilitiesPanel",
                new Color(0.035f, 0.03f, 0.05f, 0.96f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0f, -212f), new Vector2(524f, 346f));
            var abOut = abilitiesPanel.AddComponent<Outline>();
            abOut.effectColor = new Color(0.76f, 0.60f, 0.30f, 0.55f);

            inspectorAbilitiesHeaderText = GameBootstrapper.CreateText(abilitiesPanel.transform, "AbilitiesHeader",
                "TRAITS, PASSIVES & ACTIVE SKILLS", 14,
                goldBright, TextAnchor.MiddleLeft, new Vector2(0f, 152f), new Vector2(496f, 26f));
            inspectorAbilitiesHeaderText.font = fantasyFont;
            inspectorAbilitiesHeaderText.fontStyle = FontStyle.Normal;
            GameBootstrapper.AddTextShadow(inspectorAbilitiesHeaderText);

            inspectorAbilitiesText = GameBootstrapper.CreateText(abilitiesPanel.transform, "AbilitiesBody",
                "", 12, parchmentText, TextAnchor.UpperLeft, new Vector2(0f, -14f), new Vector2(496f, 298f));
            inspectorAbilitiesText.lineSpacing = 1.24f;
            inspectorAbilitiesText.resizeTextForBestFit = true;
            inspectorAbilitiesText.resizeTextMinSize = 10;
            inspectorAbilitiesText.resizeTextMaxSize = 13;
        }

        // =========================================================================
        // 2.5 CUSTOM DECK BUILDER OVERLAY (Scrollable Monster/Card Library + Deck Tray)
        // =========================================================================
        private void BuildDeckBuilderOverlay(Transform parent)
        {
            deckBuilderOverlay = GameBootstrapper.CreatePanel(parent, "CustomDeckBuilderOverlay",
                new Color(0.02f, 0.03f, 0.05f, 0.99f),
                Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero);

            // Center Modal Window (1860 x 1030)
            var modal = GameBootstrapper.CreateOrnatePanel(deckBuilderOverlay.transform, "DeckBuilderModal",
                new Color(0.04f, 0.06f, 0.10f, 1f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(1860f, 1030f));
            var modalOutline = modal.AddComponent<Outline>();
            modalOutline.effectColor = new Color(0.35f, 0.60f, 0.92f, 0.85f);
            modalOutline.effectDistance = new Vector2(2f, 2f);

            // 1. Top Header Bar (1820 x 64 at y = 472)
            var topBar = GameBootstrapper.CreateOrnatePanel(modal.transform, "DeckBuilderTopBar",
                new Color(0.06f, 0.09f, 0.16f, 0.98f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0f, 472f), new Vector2(1820f, 64f));

            var titleTxt = GameBootstrapper.CreateText(topBar.transform, "Title",
                "🛠️ CUSTOM DECK BUILDER • CRAFT YOUR 40-CARD BATTLE DECK", 20,
                new Color(0.96f, 0.88f, 0.62f), TextAnchor.MiddleLeft, new Vector2(-180f, 10f), new Vector2(1200f, 28f));
            titleTxt.fontStyle = FontStyle.Bold;
            GameBootstrapper.AddTextShadow(titleTxt);

            var subTxt = GameBootstrapper.CreateText(topBar.transform, "Subtitle",
                "Scroll through monsters and cards • Click (+) to add, (−) to remove • Max 2 copies per card • Exactly 40 cards required", 12,
                new Color(0.76f, 0.88f, 0.98f), TextAnchor.MiddleLeft, new Vector2(-180f, -14f), new Vector2(1200f, 20f));
            GameBootstrapper.AddTextShadow(subTxt);

            GameBootstrapper.CreateBeveledButton(topBar.transform, "BtnCloseDeckBuilder",
                "✖️ CLOSE / MENU",
                new Color(0.36f, 0.16f, 0.18f, 0.98f), new Color(1f, 0.90f, 0.90f),
                new Vector2(790f, 0f), new Vector2(160f, 38f), 12,
                () => CloseDeckBuilder());

            // 2. Left Column: Monster & Card Library (Width 1260, Height 868, at x = -275, y = -36)
            var libPanel = GameBootstrapper.CreateOrnatePanel(modal.transform, "CardLibraryPanel",
                new Color(0.03f, 0.04f, 0.08f, 0.98f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(-275f, -36f), new Vector2(1260f, 868f));
            var libOutline = libPanel.AddComponent<Outline>();
            libOutline.effectColor = new Color(0.22f, 0.36f, 0.54f, 0.85f);

            // Filter Bar 1: Type Tabs (y = 408 inside libPanel, size 1240 x 32)
            var typeBar = GameBootstrapper.CreatePanel(libPanel.transform, "TypeFilterBar",
                new Color(0.05f, 0.08f, 0.14f, 0.98f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0f, 408f), new Vector2(1240f, 32f));

            AddDeckBuilderTypeButton(typeBar.transform, TypeFilter.Monsters, "🐺 MONSTERS (1000)", new Vector2(-525f, 0f), new Vector2(168f, 26f));
            AddDeckBuilderTypeButton(typeBar.transform, TypeFilter.Spells, "📜 SPELLS (300)", new Vector2(-358f, 0f), new Vector2(150f, 26f));
            AddDeckBuilderTypeButton(typeBar.transform, TypeFilter.Covenants, "⚖️ COVENANTS (100)", new Vector2(-192f, 0f), new Vector2(168f, 26f));
            AddDeckBuilderTypeButton(typeBar.transform, TypeFilter.Environments, "🌋 ENVS (10)", new Vector2(-46f, 0f), new Vector2(112f, 26f));
            AddDeckBuilderTypeButton(typeBar.transform, TypeFilter.Leaders, "👑 SPIRITS (60)", new Vector2(88f, 0f), new Vector2(140f, 26f));
            AddDeckBuilderTypeButton(typeBar.transform, TypeFilter.All, "🎴 ALL (1500)", new Vector2(226f, 0f), new Vector2(124f, 26f));

            deckBuilderFilterCountText = GameBootstrapper.CreateText(typeBar.transform, "FilterCountText",
                "Showing 240 Monsters", 11,
                new Color(0.92f, 0.96f, 1f), TextAnchor.MiddleRight, new Vector2(510f, 0f), new Vector2(200f, 24f));
            deckBuilderFilterCountText.fontStyle = FontStyle.Bold;

            // Filter Bar 2: Element Tabs (y = 374 inside libPanel, size 1240 x 28)
            var elemBar = GameBootstrapper.CreatePanel(libPanel.transform, "ElementFilterBar",
                new Color(0.04f, 0.06f, 0.10f, 0.98f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0f, 374f), new Vector2(1240f, 28f));

            string[] elemKeys = { "All", "Fire", "Water", "Ice", "Electric", "Earth", "Nature", "Air", "Light", "Dark", "Desert" };
            string[] elemLabels = { "ALL ELEM", "🔥 Fire", "💧 Water", "❄️ Ice", "⚡ Elec", "🪨 Earth", "🌿 Nature", "🌪️ Air", "✨ Light", "🌑 Dark", "🏜️ Desert" };
            for (int i = 0; i < elemKeys.Length; i++)
            {
                float x = -550f + i * 110f;
                AddDeckBuilderElementButton(elemBar.transform, elemKeys[i], elemLabels[i], new Vector2(x, 0f), new Vector2(104f, 22f));
            }

            // Filter Bar 3: Clan / Tribe Tabs (y = 342 inside libPanel, size 1240 x 28)
            var tribeBar = GameBootstrapper.CreatePanel(libPanel.transform, "TribeFilterBar",
                new Color(0.04f, 0.06f, 0.10f, 0.98f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0f, 342f), new Vector2(1240f, 28f));

            string[] tribeKeys = { "All", "Beasts", "Ghosts", "Dwarves", "Elves", "Warriors", "Giants", "Insects", "Mages", "Demons", "Celestials" };
            string[] tribeLabels = { "ALL CLANS", "🐺 Beasts", "👻 Ghosts", "⛏️ Dwarves", "🏹 Elves", "⚔️ Warriors", "🗿 Giants", "🕷️ Insects", "🧙 Mages", "👹 Demons", "👼 Celestials" };
            for (int i = 0; i < tribeKeys.Length; i++)
            {
                float x = -555f + i * 111f;
                AddDeckBuilderTribeButton(tribeBar.transform, tribeKeys[i], tribeLabels[i], new Vector2(x, 0f), new Vector2(104f, 22f));
            }

            // Scrollable Catalog Grid Viewport (size 1240 x 596 at y = 14)
            var scrollObj = new GameObject("CatalogScrollView");
            scrollObj.transform.SetParent(libPanel.transform, false);
            var scrollRt = scrollObj.AddComponent<RectTransform>();
            scrollRt.anchorMin = new Vector2(0.5f, 0.5f);
            scrollRt.anchorMax = new Vector2(0.5f, 0.5f);
            scrollRt.sizeDelta = new Vector2(1240f, 596f);
            scrollRt.anchoredPosition = new Vector2(0f, 14f);

            var scrollRect = scrollObj.AddComponent<ScrollRect>();
            scrollRect.horizontal = false;
            scrollRect.vertical = true;
            scrollRect.movementType = ScrollRect.MovementType.Clamped;
            scrollRect.scrollSensitivity = 45f;
            scrollRect.inertia = true;

            var viewportObj = new GameObject("Viewport");
            viewportObj.transform.SetParent(scrollObj.transform, false);
            var vpRt = viewportObj.AddComponent<RectTransform>();
            vpRt.anchorMin = Vector2.zero;
            vpRt.anchorMax = Vector2.one;
            vpRt.sizeDelta = Vector2.zero;
            var vpImg = viewportObj.AddComponent<Image>();
            vpImg.color = new Color(0.02f, 0.03f, 0.05f, 0.25f);
            viewportObj.AddComponent<RectMask2D>();
            scrollRect.viewport = vpRt;

            var contentObj = new GameObject("CatalogContent");
            contentObj.transform.SetParent(viewportObj.transform, false);
            var contentRt = contentObj.AddComponent<RectTransform>();
            contentRt.anchorMin = new Vector2(0f, 1f);
            contentRt.anchorMax = new Vector2(1f, 1f);
            contentRt.pivot = new Vector2(0.5f, 1f);
            contentRt.anchoredPosition = Vector2.zero;
            contentRt.sizeDelta = Vector2.zero;

            var glg = contentObj.AddComponent<GridLayoutGroup>();
            glg.cellSize = new Vector2(186f, 258f);
            glg.spacing = new Vector2(14f, 12f);
            glg.padding = new RectOffset(12, 12, 10, 10);
            glg.constraint = GridLayoutGroup.Constraint.FixedColumnCount;
            glg.constraintCount = 6;

            var csf = contentObj.AddComponent<ContentSizeFitter>();
            csf.verticalFit = ContentSizeFitter.FitMode.PreferredSize;

            scrollRect.content = contentRt;
            deckBuilderCatalogGrid = contentObj.transform;

            // Live Card Features & Artwork Inspector Bar at bottom of Library Panel (size 1240 x 134 at y = -357)
            var dbInspPanel = GameBootstrapper.CreateOrnatePanel(libPanel.transform, "DeckBuilderInspectorPanel",
                new Color(0.05f, 0.08f, 0.14f, 0.98f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0f, -357f), new Vector2(1240f, 134f));
            var dbInspOut = dbInspPanel.AddComponent<Outline>();
            dbInspOut.effectColor = new Color(0.30f, 0.52f, 0.84f, 0.85f);

            var dbArtBox = GameBootstrapper.CreatePanel(dbInspPanel.transform, "InspectorArtThumb",
                new Color(0.02f, 0.03f, 0.06f, 1f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(-558f, 0f), new Vector2(96f, 114f));
            deckBuilderInspectorArtImg = dbArtBox.GetComponent<Image>();
            deckBuilderInspectorArtImg.preserveAspect = true;

            deckBuilderInspectorTitleText = GameBootstrapper.CreateText(dbInspPanel.transform, "InspectorTitle",
                "SELECT OR CLICK ANY CARD (👁️) TO INSPECT ITS TRAITS & ABILITIES", 13,
                new Color(0.98f, 0.88f, 0.52f), TextAnchor.MiddleLeft, new Vector2(54f, 44f), new Vector2(1100f, 24f));
            deckBuilderInspectorTitleText.fontStyle = FontStyle.Bold;
            GameBootstrapper.AddTextShadow(deckBuilderInspectorTitleText);

            deckBuilderInspectorBodyText = GameBootstrapper.CreateText(dbInspPanel.transform, "InspectorBody",
                "Passives and Active Skills will appear here cleanly while building your 40-card deck.", 11,
                new Color(0.90f, 0.94f, 1f), TextAnchor.UpperLeft, new Vector2(54f, -15f), new Vector2(1100f, 88f));
            deckBuilderInspectorBodyText.lineSpacing = 1.15f;
            deckBuilderInspectorBodyText.supportRichText = true;
            deckBuilderInspectorBodyText.resizeTextForBestFit = true;
            deckBuilderInspectorBodyText.resizeTextMinSize = 9;
            deckBuilderInspectorBodyText.resizeTextMaxSize = 12;

            // 3. Right Column: Selected Deck Tray (Width 530, Height 868, at x = 635, y = -36)
            var trayPanel = GameBootstrapper.CreateOrnatePanel(modal.transform, "DeckTrayPanel",
                new Color(0.03f, 0.05f, 0.09f, 0.98f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(635f, -36f), new Vector2(530f, 868f));
            var trayOutline = trayPanel.AddComponent<Outline>();
            trayOutline.effectColor = new Color(0.28f, 0.44f, 0.64f, 0.85f);

            // Tray Header Box (size 510 x 96 at y = 370)
            var trayHdr = GameBootstrapper.CreateOrnatePanel(trayPanel.transform, "TrayHeaderBox",
                new Color(0.06f, 0.09f, 0.16f, 0.98f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0f, 370f), new Vector2(510f, 96f));

            deckBuilderStatusText = GameBootstrapper.CreateText(trayHdr.transform, "TrayStatus",
                "⚠️ 0 / 40 CARDS (40 NEEDED)", 16,
                new Color(1f, 0.85f, 0.3f), TextAnchor.MiddleCenter, new Vector2(0f, 24f), new Vector2(490f, 26f));
            deckBuilderStatusText.fontStyle = FontStyle.Bold;
            GameBootstrapper.AddTextShadow(deckBuilderStatusText);

            deckBuilderBreakdownText = GameBootstrapper.CreateText(trayHdr.transform, "TrayBreakdown",
                "Monsters: 0 • Spells: 0 • Envs: 0 • Spirits: 0", 11,
                new Color(0.78f, 0.90f, 1f), TextAnchor.MiddleCenter, new Vector2(0f, -2f), new Vector2(490f, 20f));

            deckBuilderAvgCostText = GameBootstrapper.CreateText(trayHdr.transform, "TrayAvgCost",
                "Average Mana Cost: 0.0 💎", 11,
                new Color(0.96f, 0.88f, 0.62f), TextAnchor.MiddleCenter, new Vector2(0f, -24f), new Vector2(490f, 18f));

            // Scrollable Tray List Viewport (size 510 x 620 at y = 0)
            var trayScrollObj = new GameObject("TrayScrollView");
            trayScrollObj.transform.SetParent(trayPanel.transform, false);
            var trayScrollRt = trayScrollObj.AddComponent<RectTransform>();
            trayScrollRt.anchorMin = new Vector2(0.5f, 0.5f);
            trayScrollRt.anchorMax = new Vector2(0.5f, 0.5f);
            trayScrollRt.sizeDelta = new Vector2(510f, 620f);
            trayScrollRt.anchoredPosition = new Vector2(0f, 0f);

            var trayScrollRect = trayScrollObj.AddComponent<ScrollRect>();
            trayScrollRect.horizontal = false;
            trayScrollRect.vertical = true;
            trayScrollRect.movementType = ScrollRect.MovementType.Clamped;
            trayScrollRect.scrollSensitivity = 30f;
            trayScrollRect.inertia = true;

            var trayVpObj = new GameObject("Viewport");
            trayVpObj.transform.SetParent(trayScrollObj.transform, false);
            var trayVpRt = trayVpObj.AddComponent<RectTransform>();
            trayVpRt.anchorMin = Vector2.zero;
            trayVpRt.anchorMax = Vector2.one;
            trayVpRt.sizeDelta = Vector2.zero;
            var trayVpImg = trayVpObj.AddComponent<Image>();
            trayVpImg.color = new Color(0.02f, 0.03f, 0.05f, 0.35f);
            trayVpObj.AddComponent<RectMask2D>();
            trayScrollRect.viewport = trayVpRt;

            var trayContentObj = new GameObject("TrayContent");
            trayContentObj.transform.SetParent(trayVpObj.transform, false);
            var trayContentRt = trayContentObj.AddComponent<RectTransform>();
            trayContentRt.anchorMin = new Vector2(0f, 1f);
            trayContentRt.anchorMax = new Vector2(1f, 1f);
            trayContentRt.pivot = new Vector2(0.5f, 1f);
            trayContentRt.anchoredPosition = Vector2.zero;
            trayContentRt.sizeDelta = Vector2.zero;

            var vlg = trayContentObj.AddComponent<VerticalLayoutGroup>();
            vlg.padding = new RectOffset(4, 4, 4, 4);
            vlg.spacing = 4f;
            vlg.childControlWidth = true;
            vlg.childControlHeight = false;
            vlg.childForceExpandWidth = true;
            vlg.childForceExpandHeight = false;

            var trayCsf = trayContentObj.AddComponent<ContentSizeFitter>();
            trayCsf.verticalFit = ContentSizeFitter.FitMode.PreferredSize;

            trayScrollRect.content = trayContentRt;
            deckBuilderTrayList = trayContentObj.transform;

            // Tray Bottom Controls Box (size 510 x 112 at y = -368)
            var trayBottom = GameBootstrapper.CreateOrnatePanel(trayPanel.transform, "TrayBottomControls",
                new Color(0.06f, 0.09f, 0.16f, 0.98f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0f, -368f), new Vector2(510f, 112f));

            GameBootstrapper.CreateBeveledButton(trayBottom.transform, "BtnAutoFill",
                "🎲 AUTO-FILL TO 40",
                new Color(0.16f, 0.36f, 0.48f, 0.96f), Color.white,
                new Vector2(-128f, 24f), new Vector2(236f, 36f), 12,
                () => AutoFillCustomDeck());

            GameBootstrapper.CreateBeveledButton(trayBottom.transform, "BtnClearDeck",
                "🗑️ CLEAR ALL",
                new Color(0.48f, 0.16f, 0.16f, 0.96f), Color.white,
                new Vector2(128f, 24f), new Vector2(236f, 36f), 12,
                () => ClearCustomDeck());

            GameBootstrapper.CreateBeveledButton(trayBottom.transform, "BtnSaveEquipDeck",
                "💾 SAVE & EQUIP CUSTOM DECK (40)",
                new Color(0.14f, 0.50f, 0.26f, 0.98f), new Color(0.95f, 1f, 0.95f),
                new Vector2(0f, -22f), new Vector2(492f, 42f), 14,
                () => SaveAndEquipCustomDeck());

            // Floating Toast Notice Banner (at y = -494)
            deckBuilderNoticeText = GameBootstrapper.CreateText(modal.transform, "DeckNoticeText",
                "", 13,
                new Color(1f, 0.90f, 0.55f), TextAnchor.MiddleCenter, new Vector2(0f, -494f), new Vector2(1200f, 26f));
            deckBuilderNoticeText.fontStyle = FontStyle.Bold;
            GameBootstrapper.AddTextShadow(deckBuilderNoticeText);

            deckBuilderOverlay.SetActive(false);
        }

        private void AddDeckBuilderTypeButton(Transform parent, TypeFilter filter, string label, Vector2 pos, Vector2 size)
        {
            var btn = GameBootstrapper.CreateBeveledButton(parent, $"BtnType_{filter}", label,
                new Color(0.14f, 0.20f, 0.30f), Color.white, pos, size, 11,
                () => SetDeckBuilderTypeFilter(filter));
            var outline = btn.gameObject.AddComponent<Outline>();
            outline.effectColor = Color.clear;
            deckBuilderTypeButtons.Add(new ButtonHighlightPair
            {
                key = filter.ToString(),
                bg = btn.GetComponent<Image>(),
                outline = outline,
                baseColor = new Color(0.14f, 0.20f, 0.30f)
            });
        }

        private void AddDeckBuilderElementButton(Transform parent, string elemKey, string label, Vector2 pos, Vector2 size)
        {
            var btn = GameBootstrapper.CreateBeveledButton(parent, $"BtnElem_{elemKey}", label,
                new Color(0.12f, 0.16f, 0.24f), Color.white, pos, size, 10,
                () => SetDeckBuilderElementFilter(elemKey));
            var outline = btn.gameObject.AddComponent<Outline>();
            outline.effectColor = Color.clear;
            deckBuilderElementButtons.Add(new ButtonHighlightPair
            {
                key = elemKey,
                bg = btn.GetComponent<Image>(),
                outline = outline,
                baseColor = new Color(0.12f, 0.16f, 0.24f)
            });
        }

        private void AddDeckBuilderTribeButton(Transform parent, string tribeKey, string label, Vector2 pos, Vector2 size)
        {
            var btn = GameBootstrapper.CreateBeveledButton(parent, $"BtnTribe_{tribeKey}", label,
                new Color(0.12f, 0.16f, 0.24f), Color.white, pos, size, 10,
                () => SetDeckBuilderTribeFilter(tribeKey));
            var outline = btn.gameObject.AddComponent<Outline>();
            outline.effectColor = Color.clear;
            deckBuilderTribeButtons.Add(new ButtonHighlightPair
            {
                key = tribeKey,
                bg = btn.GetComponent<Image>(),
                outline = outline,
                baseColor = new Color(0.12f, 0.16f, 0.24f)
            });
        }

        private void SetDeckBuilderTypeFilter(TypeFilter filter)
        {
            deckBuilderTypeFilter = filter;
            UpdateDeckBuilderFilterHighlights();
            PopulateDeckBuilderCatalog();
        }

        private void SetDeckBuilderElementFilter(string elem)
        {
            deckBuilderElementFilter = elem;
            UpdateDeckBuilderFilterHighlights();
            PopulateDeckBuilderCatalog();
        }

        private void SetDeckBuilderTribeFilter(string tribe)
        {
            deckBuilderTribeFilter = tribe;
            UpdateDeckBuilderFilterHighlights();
            PopulateDeckBuilderCatalog();
        }

        private void UpdateDeckBuilderFilterHighlights()
        {
            foreach (var b in deckBuilderTypeButtons)
            {
                bool active = b.key.Equals(deckBuilderTypeFilter.ToString(), StringComparison.OrdinalIgnoreCase);
                if (b.bg != null) b.bg.color = active ? new Color(0.24f, 0.46f, 0.72f, 0.98f) : b.baseColor;
                if (b.outline != null) b.outline.effectColor = active ? new Color(0.6f, 0.9f, 1f) : Color.clear;
            }

            foreach (var b in deckBuilderElementButtons)
            {
                bool active = b.key.Equals(deckBuilderElementFilter, StringComparison.OrdinalIgnoreCase);
                if (b.bg != null) b.bg.color = active ? new Color(0.36f, 0.44f, 0.62f, 0.98f) : b.baseColor;
                if (b.outline != null) b.outline.effectColor = active ? new Color(0.8f, 0.95f, 1f) : Color.clear;
            }

            foreach (var b in deckBuilderTribeButtons)
            {
                bool active = b.key.Equals(deckBuilderTribeFilter, StringComparison.OrdinalIgnoreCase);
                if (b.bg != null) b.bg.color = active ? new Color(0.52f, 0.32f, 0.20f, 0.98f) : b.baseColor;
                if (b.outline != null) b.outline.effectColor = active ? new Color(1f, 0.88f, 0.45f) : Color.clear;
            }
        }

        public void OpenDeckBuilder()
        {
            Time.timeScale = 0f;
            BattleUIManager.Instance?.ResetAndIsolateForMenuExit();
            if (GameManager.Instance != null)
            {
                GameManager.Instance.CancelAutoEndTurn();
            }
            if (battleScreenRoot != null)
            {
                battleScreenRoot.SetActive(false);
            }
            transform.SetAsLastSibling();

            RebuildMasterCatalog();

            // Load existing custom deck IDs
            var currentIds = (GameManager.Instance != null)
                ? GameManager.Instance.GetCustomDeckCardIds()
                : new List<int>();

            workingCustomDeckIds.Clear();
            if (currentIds != null)
            {
                workingCustomDeckIds.AddRange(currentIds);
            }

            // Always open directly on the Monsters tab by default!
            deckBuilderTypeFilter = TypeFilter.Monsters;
            deckBuilderElementFilter = "All";
            deckBuilderTribeFilter = "All";

            if (mainMenuOverlay != null) mainMenuOverlay.SetActive(false);
            if (galleryOverlay != null) galleryOverlay.SetActive(false);
            if (battleScreenRoot != null) battleScreenRoot.SetActive(false);

            if (deckBuilderOverlay != null)
            {
                deckBuilderOverlay.SetActive(true);
                deckBuilderOverlay.transform.SetAsLastSibling();
            }

            UpdateDeckBuilderFilterHighlights();
            PopulateDeckBuilderCatalog();
            RefreshDeckBuilderTray();
        }

        public void CloseDeckBuilder()
        {
            if (deckBuilderOverlay != null) deckBuilderOverlay.SetActive(false);
            ShowMainMenu();
        }

        private void PopulateDeckBuilderCatalog()
        {
            if (deckBuilderCatalogGrid == null) return;

            for (int i = deckBuilderCatalogGrid.childCount - 1; i >= 0; i--)
            {
                Destroy(deckBuilderCatalogGrid.GetChild(i).gameObject);
            }
            deckBuilderControls.Clear();

            List<CardData> matched = new List<CardData>();
            foreach (var c in masterCatalog)
            {
                if (c == null) continue;
                if (deckBuilderTypeFilter == TypeFilter.Monsters && c.cardType != CardType.Monster) continue;
                if (deckBuilderTypeFilter == TypeFilter.Spells && c.cardType != CardType.Spell) continue;
                if (deckBuilderTypeFilter == TypeFilter.Covenants && c.cardType != CardType.Covenant) continue;
                if (deckBuilderTypeFilter == TypeFilter.Environments && c.cardType != CardType.Environment) continue;
                if (deckBuilderTypeFilter == TypeFilter.Leaders && c.cardType != CardType.Leader) continue;

                if (deckBuilderElementFilter != "All" && deckBuilderTypeFilter != TypeFilter.Leaders && deckBuilderTypeFilter != TypeFilter.Covenants)
                {
                    if (string.IsNullOrEmpty(c.element) || !c.element.Equals(deckBuilderElementFilter, StringComparison.OrdinalIgnoreCase))
                        continue;
                }

                if (deckBuilderTribeFilter != "All" && deckBuilderTypeFilter != TypeFilter.Covenants)
                {
                    if (string.IsNullOrEmpty(c.tribe) || !c.tribe.Equals(deckBuilderTribeFilter, StringComparison.OrdinalIgnoreCase))
                        continue;
                }

                matched.Add(c);
            }

            // Prioritize artwork-ready cards first so monster portraits showcase cleanly at the top
            matched.Sort((a, b) =>
            {
                bool ha = HasCardArtwork(a);
                bool hb = HasCardArtwork(b);
                if (ha != hb) return hb.CompareTo(ha);
                int ta = (int)a.cardType;
                int tb = (int)b.cardType;
                if (ta != tb) return ta.CompareTo(tb);
                return a.id.CompareTo(b.id);
            });

            if (deckBuilderFilterCountText != null)
            {
                string typeName = deckBuilderTypeFilter switch
                {
                    TypeFilter.Monsters => "Monsters",
                    TypeFilter.Spells => "Spells",
                    TypeFilter.Covenants => "Altar Covenants",
                    TypeFilter.Environments => "Environments",
                    TypeFilter.Leaders => "Commander Spirits",
                    _ => "Total Cards"
                };
                string elemStr = (deckBuilderElementFilter == "All") ? "All Elements" : $"{deckBuilderElementFilter}";
                string tribeStr = (deckBuilderTribeFilter == "All") ? "All Clans" : $"{deckBuilderTribeFilter}";
                deckBuilderFilterCountText.text = $"Showing {matched.Count} {typeName} | {elemStr} • {tribeStr}";
            }

            foreach (var card in matched)
            {
                CreateDeckBuilderCatalogTile(card);
            }

            if (matched.Count > 0)
            {
                InspectDeckBuilderCard(matched[0]);
            }
            else
            {
                InspectDeckBuilderCard(null);
            }

            UpdateDeckBuilderCatalogBadges();
        }

        private void InspectDeckBuilderCard(CardData card)
        {
            if (deckBuilderInspectorTitleText == null || deckBuilderInspectorBodyText == null) return;

            if (card == null)
            {
                deckBuilderInspectorTitleText.text = "NO MATCHING CARD";
                deckBuilderInspectorBodyText.text = "";
                if (deckBuilderInspectorArtImg != null)
                {
                    deckBuilderInspectorArtImg.sprite = null;
                    deckBuilderInspectorArtImg.color = new Color(0.05f, 0.08f, 0.14f, 0.8f);
                }
                return;
            }

            if (deckBuilderInspectorArtImg != null)
            {
                Sprite sp = MonsterArtLoader.GetCardSprite(card);
                if (sp != null)
                {
                    deckBuilderInspectorArtImg.sprite = sp;
                    deckBuilderInspectorArtImg.color = Color.white;
                }
                else
                {
                    deckBuilderInspectorArtImg.sprite = null;
                    deckBuilderInspectorArtImg.color = MonsterArtLoader.GetEnvironmentAtmosphereColor(card.element);
                }
            }

            string elemEmoji = MonsterArtLoader.GetElementEmoji(card.element);
            string tribeEmoji = MonsterArtLoader.GetTribeEmoji(card.tribe);
            if (LocalizationManager.IsArabic)
            {
                Font arFont = LocalizationManager.GetActiveFont(false);
                deckBuilderInspectorTitleText.font = arFont;
                deckBuilderInspectorTitleText.fontStyle = FontStyle.Normal;
                deckBuilderInspectorTitleText.alignment = TextAnchor.MiddleRight;
                string arName = LocalizationManager.GetCardName(card);
                string statsPart = card.cardType == CardType.Monster
                    ? $"#{card.id} | {card.cost} | {card.atk}/{card.def}"
                    : $"#{card.id} | {card.cost}";
                deckBuilderInspectorTitleText.text = $"{arName}   ({statsPart})";
                LocalizationManager.ApplyAdaptiveCardDescription(deckBuilderInspectorBodyText, card, shortMaxSize: 17, medMaxSize: 14, longMaxSize: 11, minSize: 9);
            }
            else if (card.cardType == CardType.Monster)
            {
                Font enFont = LocalizationManager.GetActiveFont(false);
                deckBuilderInspectorTitleText.font = enFont;
                deckBuilderInspectorBodyText.font = enFont;
                string flags = (card.is_barrier ? "  |  🧱 BARRIER" : "") + (card.is_all_attack ? "  |  🌪️ ALL-ATTACK" : "");
                deckBuilderInspectorTitleText.text =
                    $"#{card.id} {card.name}   •   💎 {card.cost} Mana   ⚔️ {card.atk}   🛡️ {card.def}   |   {elemEmoji} {card.element} • {tribeEmoji} {card.tribe} • {card.role}{flags}";
                deckBuilderInspectorBodyText.text = BattleUIManager.FormatMonsterAbilityRichText(card, null);
            }
            else if (card.cardType == CardType.Spell)
            {
                Font enFont = LocalizationManager.GetActiveFont(false);
                deckBuilderInspectorTitleText.font = enFont;
                deckBuilderInspectorBodyText.font = enFont;
                deckBuilderInspectorTitleText.text = $"#{card.id} {card.name}   •   💎 {card.cost} Mana   |   🔮 {card.playstyle} Spell • {BattleUIManager.FormatSpellTargetBadge(card)}";
                deckBuilderInspectorBodyText.text = $"<color=#D29BFF><b>🔮 SPELL EFFECT:</b></color> {BattleUIManager.SanitizeAbilityText(card.description)}";
            }
            else if (card.cardType == CardType.Covenant)
            {
                Font enFont = LocalizationManager.GetActiveFont(false);
                deckBuilderInspectorTitleText.font = enFont;
                deckBuilderInspectorBodyText.font = enFont;
                deckBuilderInspectorTitleText.text = $"#{card.id} {card.name}   •   🩸 {card.cost} Mana   |   ⚖️ {card.playstyle} Covenant";
                deckBuilderInspectorBodyText.text = BattleUIManager.FormatCovenantRichText(card.description);
            }
            else if (card.cardType == CardType.Leader)
            {
                Font enFont = LocalizationManager.GetActiveFont(false);
                deckBuilderInspectorTitleText.font = enFont;
                deckBuilderInspectorBodyText.font = enFont;
                deckBuilderInspectorTitleText.text = $"#{card.id} {card.name}   •   💎 {card.cost} Mana   |   👑 {tribeEmoji} {card.tribe} Commander Spirit";
                deckBuilderInspectorBodyText.text = $"<color=#FFD866><b>👑 COMMANDER AURA:</b></color> {BattleUIManager.SanitizeAbilityText(card.description)}";
            }
            else
            {
                Font enFont = LocalizationManager.GetActiveFont(false);
                deckBuilderInspectorTitleText.font = enFont;
                deckBuilderInspectorBodyText.font = enFont;
                deckBuilderInspectorTitleText.text = $"{card.name}   •   💎 {card.cost} Mana   |   🌍 Shared Permanent Environment";
                deckBuilderInspectorBodyText.text = BattleUIManager.SanitizeAbilityText(card.description);
            }
        }

        private void CreateDeckBuilderCatalogTile(CardData card)
        {
            if (card == null || deckBuilderCatalogGrid == null) return;

            Color elemColor = MonsterArtLoader.GetElementColor(card.element);
            string elemEmoji = MonsterArtLoader.GetElementEmoji(card.element);
            string tribeEmoji = MonsterArtLoader.GetTribeEmoji(card.tribe);

            var cellObj = GameBootstrapper.CreateOrnatePanel(deckBuilderCatalogGrid, $"BuilderCard_{card.id}",
                new Color(0.04f, 0.06f, 0.10f, 0.98f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(186f, 258f));
            var cellOut = cellObj.AddComponent<Outline>();
            cellOut.effectColor = new Color(elemColor.r, elemColor.g, elemColor.b, 0.75f);
            cellOut.effectDistance = new Vector2(1.5f, 1.5f);

            // Header (Mana pill + Name)
            var hdr = GameBootstrapper.CreatePanel(cellObj.transform, "Hdr",
                new Color(0.07f, 0.10f, 0.16f, 0.98f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0f, 114f), new Vector2(178f, 24f));

            var manaPill = GameBootstrapper.CreatePanel(hdr.transform, "ManaPill",
                new Color(0.12f, 0.32f, 0.56f, 0.95f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(-66f, 0f), new Vector2(38f, 20f));
            var manaTxt = GameBootstrapper.CreateText(manaPill.transform, "Txt", $"💎{card.cost}", 10,
                Color.white, TextAnchor.MiddleCenter, Vector2.zero, new Vector2(38f, 20f));
            manaTxt.fontStyle = FontStyle.Bold;

            var nameTxt = GameBootstrapper.CreateText(hdr.transform, "Name", LocalizationManager.GetCardName(card), 10,
                new Color(0.95f, 0.96f, 1f), LocalizationManager.IsArabic ? TextAnchor.MiddleRight : TextAnchor.MiddleLeft, new Vector2(20f, 0f), new Vector2(126f, 20f));
            nameTxt.font = LocalizationManager.GetActiveFont(false);
            nameTxt.fontStyle = FontStyle.Bold;
            nameTxt.resizeTextForBestFit = true;
            nameTxt.resizeTextMinSize = 7;
            nameTxt.resizeTextMaxSize = 10;
            nameTxt.horizontalOverflow = HorizontalWrapMode.Wrap;
            nameTxt.verticalOverflow = VerticalWrapMode.Truncate;

            // Artwork Box
            var artBox = GameBootstrapper.CreatePanel(cellObj.transform, "ArtBox",
                new Color(0.02f, 0.03f, 0.06f, 1f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0f, 44f), new Vector2(176f, 110f));
            var artImg = artBox.GetComponent<Image>();
            artImg.preserveAspect = true;
            Sprite customArt = MonsterArtLoader.GetCardSprite(card);
            if (customArt != null)
            {
                artImg.sprite = customArt;
                artImg.color = Color.white;
            }
            else
            {
                artImg.color = new Color(elemColor.r * 0.35f, elemColor.g * 0.35f, elemColor.b * 0.35f, 0.85f);
                var missingLbl = GameBootstrapper.CreateText(artBox.transform, "NoArtId", $"#{card.id}\n{card.element}", 11,
                    new Color(0.92f, 0.95f, 1f), TextAnchor.MiddleCenter, Vector2.zero, new Vector2(120f, 44f));
                missingLbl.fontStyle = FontStyle.Bold;
                missingLbl.raycastTarget = false;
            }

            // Clicking art inspects & adds 1 copy to deck
            CardData capturedCard = card;
            var artBtn = artBox.AddComponent<Button>();
            artBtn.targetGraphic = artImg;
            artBtn.onClick.AddListener(() =>
            {
                InspectDeckBuilderCard(capturedCard);
                AddCardToCustomDeck(capturedCard.id);
            });

            // Quick Inspect Button (top-left of ArtBox, inspects traits without adding)
            GameBootstrapper.CreateBeveledButton(artBox.transform, "BtnInspect", "👁️",
                new Color(0.10f, 0.22f, 0.38f, 0.92f), Color.white,
                new Vector2(-68f, 41f), new Vector2(28f, 20f), 10,
                () => InspectDeckBuilderCard(capturedCard));

            // Tier badge
            var tierPill = GameBootstrapper.CreatePanel(artBox.transform, "TierPill",
                new Color(0.08f, 0.12f, 0.20f, 0.88f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(68f, 41f), new Vector2(32f, 18f));
            var tierTxt = GameBootstrapper.CreateText(tierPill.transform, "Txt", $"T{Mathf.Max(1, card.tier_num)}", 9,
                new Color(1f, 0.88f, 0.45f), TextAnchor.MiddleCenter, Vector2.zero, new Vector2(32f, 18f));
            tierTxt.fontStyle = FontStyle.Bold;

            // Tag badge
            string tagLabel = card.cardType switch
            {
                CardType.Monster => $"{elemEmoji}{tribeEmoji} {card.tribe}",
                CardType.Spell => $"🔮 {card.playstyle} Spell",
                CardType.Covenant => $"⚖️ {card.playstyle} Covenant",
                CardType.Environment => $"🌋 {card.element} Env",
                CardType.Leader => $"👑 {card.tribe}",
                _ => $"{card.element}"
            };
            var tagPill = GameBootstrapper.CreatePanel(artBox.transform, "TagPill",
                new Color(0.06f, 0.08f, 0.14f, 0.88f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(-28f, -42f), new Vector2(114f, 18f));
            var tagTxt = GameBootstrapper.CreateText(tagPill.transform, "Txt", tagLabel, 9,
                new Color(0.85f, 0.94f, 1f), TextAnchor.MiddleLeft, new Vector2(4f, 0f), new Vector2(106f, 16f));
            tagTxt.raycastTarget = false;

            // Stats / Role Row
            string statStr = card.cardType switch
            {
                CardType.Monster => $"⚔️ {card.atk}   🛡️ {card.def}  • {card.role}",
                CardType.Spell => $"🔮 Spell • Tier {Mathf.Max(1, card.tier_num)}",
                CardType.Environment => "🌋 Shared Arena",
                CardType.Leader => "👑 Commander Spirit",
                CardType.Covenant => $"⚖️ Covenant • T{Mathf.Max(1, card.tier_num)}",
                _ => $"#{card.id}"
            };
            var statTxt = GameBootstrapper.CreateText(cellObj.transform, "Stat", statStr, 10,
                (card.cardType == CardType.Monster) ? new Color(0.96f, 0.88f, 0.58f) : new Color(0.78f, 0.90f, 1f),
                TextAnchor.MiddleCenter, new Vector2(0f, -20f), new Vector2(178f, 18f));
            statTxt.fontStyle = FontStyle.Bold;

            // Compact Traits & Skills Strip directly on each Deck Builder Tile
            var traitTxt = GameBootstrapper.CreateText(cellObj.transform, "Traits", FormatCompactCardFeatures(card, includeHeaderStats: false), 8,
                new Color(0.88f, 0.94f, 1f), TextAnchor.UpperCenter, new Vector2(0f, -52f), new Vector2(176f, 44f));
            traitTxt.supportRichText = true;
            traitTxt.lineSpacing = 1.08f;
            traitTxt.resizeTextForBestFit = true;
            traitTxt.resizeTextMinSize = 7;
            traitTxt.resizeTextMaxSize = 9;
            traitTxt.verticalOverflow = VerticalWrapMode.Truncate;
            traitTxt.raycastTarget = false;

            // Quantity Control Bar
            var ctrlBar = GameBootstrapper.CreatePanel(cellObj.transform, "CtrlBar",
                new Color(0.06f, 0.08f, 0.14f, 0.98f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0f, -98f), new Vector2(176f, 34f));

            var minusBtn = GameBootstrapper.CreateBeveledButton(ctrlBar.transform, "Minus", "−",
                new Color(0.44f, 0.16f, 0.16f, 0.96f), Color.white,
                new Vector2(-62f, 0f), new Vector2(36f, 26f), 14,
                () => RemoveCardFromCustomDeck(card.id));

            var badgeTxt = GameBootstrapper.CreateText(ctrlBar.transform, "Badge", "0 / 2", 11,
                Color.white, TextAnchor.MiddleCenter, Vector2.zero, new Vector2(80f, 26f));
            badgeTxt.fontStyle = FontStyle.Bold;

            var plusBtn = GameBootstrapper.CreateBeveledButton(ctrlBar.transform, "Plus", "+",
                new Color(0.14f, 0.44f, 0.24f, 0.96f), Color.white,
                new Vector2(62f, 0f), new Vector2(36f, 26f), 14,
                () => AddCardToCustomDeck(card.id));

            deckBuilderControls[card.id] = new DeckBuilderCardControl
            {
                badgeText = badgeTxt,
                plusButton = plusBtn,
                minusButton = minusBtn
            };
        }

        private void UpdateDeckBuilderCatalogBadges()
        {
            Dictionary<int, int> counts = new Dictionary<int, int>();
            foreach (var cid in workingCustomDeckIds)
            {
                counts[cid] = counts.TryGetValue(cid, out int c) ? c + 1 : 1;
            }

            int totalInDeck = workingCustomDeckIds.Count;

            foreach (var kvp in deckBuilderControls)
            {
                int cid = kvp.Key;
                var ctrl = kvp.Value;
                if (ctrl == null) continue;

                int count = counts.TryGetValue(cid, out int c) ? c : 0;

                if (ctrl.badgeText != null)
                {
                    if (count == 0)
                    {
                        ctrl.badgeText.text = "0 / 2";
                        ctrl.badgeText.color = new Color(0.6f, 0.65f, 0.75f);
                    }
                    else if (count == 1)
                    {
                        ctrl.badgeText.text = "1 / 2";
                        ctrl.badgeText.color = new Color(0.35f, 0.85f, 1f);
                    }
                    else
                    {
                        ctrl.badgeText.text = "2 / 2 (MAX)";
                        ctrl.badgeText.color = new Color(0.4f, 1f, 0.5f);
                    }
                }

                if (ctrl.plusButton != null)
                {
                    ctrl.plusButton.interactable = (count < 2 && totalInDeck < 40);
                }
                if (ctrl.minusButton != null)
                {
                    ctrl.minusButton.interactable = (count > 0);
                }
            }
        }

        private void AddCardToCustomDeck(int cardId)
        {
            if (workingCustomDeckIds.Count >= 40)
            {
                ShowDeckBuilderNotification("⚠️ Deck is full (40/40)! Remove a card or click Save.");
                return;
            }

            int count = 0;
            for (int i = 0; i < workingCustomDeckIds.Count; i++)
            {
                if (workingCustomDeckIds[i] == cardId) count++;
            }

            if (count >= 2)
            {
                ShowDeckBuilderNotification("⚠️ Maximum 2 copies allowed per card!");
                return;
            }

            workingCustomDeckIds.Add(cardId);
            UpdateDeckBuilderCatalogBadges();
            RefreshDeckBuilderTray();

            var card = masterCatalog.Find(c => c != null && c.id == cardId);
            InspectDeckBuilderCard(card);
            string name = (card != null) ? card.name : $"Card #{cardId}";
            ShowDeckBuilderNotification($"Added {name} ({count + 1}/2). Total: {workingCustomDeckIds.Count}/40");
        }

        private void RemoveCardFromCustomDeck(int cardId)
        {
            int idx = workingCustomDeckIds.IndexOf(cardId);
            if (idx >= 0)
            {
                workingCustomDeckIds.RemoveAt(idx);
                UpdateDeckBuilderCatalogBadges();
                RefreshDeckBuilderTray();

                var card = masterCatalog.Find(c => c != null && c.id == cardId);
                InspectDeckBuilderCard(card);
                string name = (card != null) ? card.name : $"Card #{cardId}";
                ShowDeckBuilderNotification($"Removed 1 copy of {name}. Total: {workingCustomDeckIds.Count}/40");
            }
        }

        private void ClearCustomDeck()
        {
            workingCustomDeckIds.Clear();
            UpdateDeckBuilderCatalogBadges();
            RefreshDeckBuilderTray();
            ShowDeckBuilderNotification("🗑️ Custom deck cleared (0/40 cards).");
        }

        private void RefreshDeckBuilderTray()
        {
            if (deckBuilderTrayList == null) return;

            for (int i = deckBuilderTrayList.childCount - 1; i >= 0; i--)
            {
                Destroy(deckBuilderTrayList.GetChild(i).gameObject);
            }

            int total = workingCustomDeckIds.Count;
            int mCount = 0, sCount = 0, eCount = 0, lCount = 0;
            int totalCost = 0;

            Dictionary<int, int> counts = new Dictionary<int, int>();
            Dictionary<int, CardData> cardsById = new Dictionary<int, CardData>();

            foreach (var cid in workingCustomDeckIds)
            {
                counts[cid] = counts.TryGetValue(cid, out int c) ? c + 1 : 1;
                if (!cardsById.ContainsKey(cid))
                {
                    var card = masterCatalog.Find(x => x != null && x.id == cid);
                    if (card != null) cardsById[cid] = card;
                }
            }

            List<CardData> uniqueList = new List<CardData>(cardsById.Values);
            uniqueList.Sort((a, b) =>
            {
                int typeOrderA = (int)a.cardType;
                int typeOrderB = (int)b.cardType;
                if (typeOrderA != typeOrderB) return typeOrderA.CompareTo(typeOrderB);
                if (a.cost != b.cost) return a.cost.CompareTo(b.cost);
                return string.Compare(a.name, b.name, StringComparison.Ordinal);
            });

            foreach (var card in uniqueList)
            {
                int cp = counts[card.id];
                totalCost += card.cost * cp;
                if (card.cardType == CardType.Monster) mCount += cp;
                else if (card.cardType == CardType.Spell) sCount += cp;
                else if (card.cardType == CardType.Environment) eCount += cp;
                else if (card.cardType == CardType.Leader) lCount += cp;

                CreateDeckBuilderTrayRow(card, cp);
            }

            float avgCost = (total > 0) ? (totalCost / (float)total) : 0f;

            if (deckBuilderStatusText != null)
            {
                if (total == 40)
                {
                    deckBuilderStatusText.text = "✨ 40 / 40 CARDS (READY TO BATTLE)";
                    deckBuilderStatusText.color = new Color(0.42f, 1f, 0.58f);
                }
                else if (total < 40)
                {
                    deckBuilderStatusText.text = $"⚠️ {total} / 40 CARDS ({40 - total} MORE NEEDED)";
                    deckBuilderStatusText.color = (total == 0) ? new Color(1f, 0.45f, 0.45f) : new Color(1f, 0.85f, 0.35f);
                }
                else
                {
                    deckBuilderStatusText.text = $"⚠️ {total} / 40 CARDS ({total - 40} EXCEEDED)";
                    deckBuilderStatusText.color = new Color(1f, 0.4f, 0.4f);
                }
            }

            if (deckBuilderBreakdownText != null)
            {
                deckBuilderBreakdownText.text = $"Monsters: {mCount}  •  Spells: {sCount}  •  Envs: {eCount}  •  Spirits: {lCount}";
            }

            if (deckBuilderAvgCostText != null)
            {
                deckBuilderAvgCostText.text = $"Average Mana Cost: {avgCost:F1} 💎";
            }

            if (uniqueList.Count == 0)
            {
                var emptyTxt = GameBootstrapper.CreateText(deckBuilderTrayList, "EmptyTrayText",
                    "Your custom deck is currently empty.\n\nBrowse the library on the left and click (+) on monsters or cards to add them to your deck!", 13,
                    new Color(0.70f, 0.80f, 0.92f), TextAnchor.MiddleCenter, Vector2.zero, new Vector2(480f, 160f));
                emptyTxt.lineSpacing = 1.3f;
            }
        }

        private void CreateDeckBuilderTrayRow(CardData card, int copies)
        {
            Color elemColor = MonsterArtLoader.GetElementColor(card.element);
            string elemEmoji = MonsterArtLoader.GetElementEmoji(card.element);
            string typeStr = card.cardType switch
            {
                CardType.Monster => "Monster",
                CardType.Spell => "Spell",
                CardType.Environment => "Env",
                CardType.Leader => "Spirit",
                _ => "Card"
            };

            var rowObj = GameBootstrapper.CreatePanel(deckBuilderTrayList, $"TrayRow_{card.id}",
                new Color(0.06f, 0.08f, 0.14f, 0.95f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(494f, 36f));
            var rowOut = rowObj.AddComponent<Outline>();
            rowOut.effectColor = new Color(elemColor.r, elemColor.g, elemColor.b, 0.45f);
            rowOut.effectDistance = new Vector2(1f, 1f);

            var le = rowObj.AddComponent<LayoutElement>();
            le.minHeight = 36f;
            le.preferredHeight = 36f;
            le.flexibleWidth = 1f;

            // Cost Pill
            var costPill = GameBootstrapper.CreatePanel(rowObj.transform, "CostPill",
                new Color(0.12f, 0.28f, 0.48f, 0.95f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(-228f, 0f), new Vector2(30f, 24f));
            var cTxt = GameBootstrapper.CreateText(costPill.transform, "Txt", $"💎{card.cost}", 9,
                Color.white, TextAnchor.MiddleCenter, Vector2.zero, new Vector2(30f, 24f));
            cTxt.fontStyle = FontStyle.Bold;

            // Card Name
            var nameTxt = GameBootstrapper.CreateText(rowObj.transform, "Name", card.name, 11,
                Color.white, TextAnchor.MiddleLeft, new Vector2(-80f, 0f), new Vector2(240f, 24f));
            nameTxt.fontStyle = FontStyle.Bold;

            // Tag (Element + Type)
            var tagTxt = GameBootstrapper.CreateText(rowObj.transform, "Tag", $"{elemEmoji} {typeStr}", 10,
                new Color(0.75f, 0.88f, 1f), TextAnchor.MiddleLeft, new Vector2(95f, 0f), new Vector2(90f, 22f));

            // Copies Badge
            Color copyCol = (copies == 2) ? new Color(1f, 0.88f, 0.4f) : Color.white;
            var copyTxt = GameBootstrapper.CreateText(rowObj.transform, "Copies", $"x{copies}", 12,
                copyCol, TextAnchor.MiddleCenter, new Vector2(165f, 0f), new Vector2(34f, 24f));
            copyTxt.fontStyle = FontStyle.Bold;

            // Minus Button
            GameBootstrapper.CreateBeveledButton(rowObj.transform, "BtnMinus", "−",
                new Color(0.44f, 0.16f, 0.16f, 0.95f), Color.white,
                new Vector2(202f, 0f), new Vector2(28f, 26f), 14,
                () => RemoveCardFromCustomDeck(card.id));

            // Plus Button
            var plusBtn = GameBootstrapper.CreateBeveledButton(rowObj.transform, "BtnPlus", "+",
                new Color(0.14f, 0.44f, 0.24f, 0.95f), Color.white,
                new Vector2(234f, 0f), new Vector2(28f, 26f), 14,
                () => AddCardToCustomDeck(card.id));
            plusBtn.interactable = (copies < 2 && workingCustomDeckIds.Count < 40);
        }

        private void AutoFillCustomDeck()
        {
            int needed = 40 - workingCustomDeckIds.Count;
            if (needed <= 0)
            {
                ShowDeckBuilderNotification("Deck already has 40 cards!");
                return;
            }

            Dictionary<int, int> counts = new Dictionary<int, int>();
            foreach (var cid in workingCustomDeckIds)
            {
                counts[cid] = counts.TryGetValue(cid, out int c) ? c + 1 : 1;
            }

            List<CardData> pool = new List<CardData>(masterCatalog);
            for (int i = 0; i < pool.Count; i++)
            {
                int r = UnityEngine.Random.Range(i, pool.Count);
                var temp = pool[i];
                pool[i] = pool[r];
                pool[r] = temp;
            }

            int added = 0;
            // 1. First add monsters
            foreach (var c in pool)
            {
                if (c == null || c.cardType != CardType.Monster) continue;
                int currentCopies = counts.TryGetValue(c.id, out int cp) ? cp : 0;
                while (currentCopies < 2 && workingCustomDeckIds.Count < 40)
                {
                    workingCustomDeckIds.Add(c.id);
                    currentCopies++;
                    counts[c.id] = currentCopies;
                    added++;
                    if (workingCustomDeckIds.Count >= 40) break;
                }
                if (workingCustomDeckIds.Count >= 40) break;
            }

            // 2. If still needed, add spells
            if (workingCustomDeckIds.Count < 40)
            {
                foreach (var c in pool)
                {
                    if (c == null || c.cardType != CardType.Spell) continue;
                    int currentCopies = counts.TryGetValue(c.id, out int cp) ? cp : 0;
                    while (currentCopies < 2 && workingCustomDeckIds.Count < 40)
                    {
                        workingCustomDeckIds.Add(c.id);
                        currentCopies++;
                        counts[c.id] = currentCopies;
                        added++;
                        if (workingCustomDeckIds.Count >= 40) break;
                    }
                    if (workingCustomDeckIds.Count >= 40) break;
                }
            }

            UpdateDeckBuilderCatalogBadges();
            RefreshDeckBuilderTray();
            ShowDeckBuilderNotification($"✨ Auto-filled {added} cards to complete 40/40 deck!");
        }

        private void SaveAndEquipCustomDeck()
        {
            if (workingCustomDeckIds.Count != 40)
            {
                int remaining = 40 - workingCustomDeckIds.Count;
                if (remaining > 0)
                {
                    ShowDeckBuilderNotification($"⚠️ Please complete all 40 cards before saving! ({remaining} more needed, or click AUTO-FILL).");
                }
                else
                {
                    ShowDeckBuilderNotification($"⚠️ Deck has {workingCustomDeckIds.Count} cards! Maximum is exactly 40 cards.");
                }
                return;
            }

            if (GameManager.Instance != null)
            {
                GameManager.Instance.SaveCustomDeck(workingCustomDeckIds, "Player Custom Deck");
                GameManager.Instance.SetPlayerDeck(GameManager.PlayerDeckSelection.CustomJson);
            }

            CloseDeckBuilder();
            RefreshOpponentAndDeckBadges();
        }

        private void ShowDeckBuilderNotification(string msg)
        {
            if (deckBuilderNoticeText == null) return;
            deckBuilderNoticeText.text = msg;
            if (deckBuilderNoticeCoroutine != null) StopCoroutine(deckBuilderNoticeCoroutine);
            deckBuilderNoticeCoroutine = StartCoroutine(ClearNoticeAfterDelay());
        }

        private System.Collections.IEnumerator ClearNoticeAfterDelay()
        {
            yield return new WaitForSeconds(3.5f);
            if (deckBuilderNoticeText != null) deckBuilderNoticeText.text = "";
        }

        // =========================================================================
        // 3. CATALOG BUILDING & FILTERING
        // =========================================================================
        private void RebuildMasterCatalog()
        {
            masterCatalog.Clear();
            var gm = GameManager.Instance;

            // 1. Monsters (sorted by ID)
            if (gm != null && gm.allMonsters != null && gm.allMonsters.Count > 0)
            {
                var monstersCopy = new List<MonsterData>(gm.allMonsters);
                monstersCopy.Sort((a, b) => (a?.id ?? 0).CompareTo(b?.id ?? 0));
                foreach (var m in monstersCopy)
                {
                    if (m != null) masterCatalog.Add(m);
                }
            }

            // 2. Spells (sorted by ID)
            var spells = SpellDatabase.GetAllSpells();
            if (spells != null && spells.Count > 0)
            {
                var spellsCopy = new List<CardData>(spells);
                spellsCopy.Sort((a, b) => (a?.id ?? 0).CompareTo(b?.id ?? 0));
                foreach (var s in spellsCopy)
                {
                    if (s != null) masterCatalog.Add(s);
                }
            }

            // 3. Environments (All 10 Elements = 10 unified Environment Cards)
            string[] envElems = { "Fire", "Water", "Ice", "Electric", "Earth", "Nature", "Air", "Light", "Dark", "Desert" };
            foreach (var el in envElems)
            {
                var envCard = new EnvironmentCardData(el, 1);
                envCard.name = $"{el} Environment";
                envCard.tier_num = 1;
                masterCatalog.Add(envCard);
            }

            // 4. Commander Spirits / Leaders (sorted by ID)
            if (gm != null && gm.allLeaders != null && gm.allLeaders.Count > 0)
            {
                var leadersCopy = new List<CardData>(gm.allLeaders);
                leadersCopy.Sort((a, b) => (a?.id ?? 0).CompareTo(b?.id ?? 0));
                foreach (var l in leadersCopy)
                {
                    if (l != null) masterCatalog.Add(l);
                }
            }

            // 5. Right-Wing Altar Covenants (100 cards, IDs 71..170)
            if (gm != null && gm.allCovenants != null && gm.allCovenants.Count > 0)
            {
                var covCopy = new List<CardData>(gm.allCovenants);
                covCopy.Sort((a, b) => (a?.id ?? 0).CompareTo(b?.id ?? 0));
                foreach (var cov in covCopy)
                {
                    if (cov != null) masterCatalog.Add(cov);
                }
            }
        }

        public static bool HasCardArtwork(CardData card)
        {
            if (card == null) return false;
            // Zero-VRAM instant check! Never decode/upload 1,470 full-res Texture2Ds just to count artwork.
            return MonsterArtLoader.HasCardArtworkFast(card);
        }

        private void ApplyFiltersAndRefresh(int targetPage)
        {
            filteredCards.Clear();
            int hasArtCount = 0;
            int missingArtCount = 0;

            foreach (var c in masterCatalog)
            {
                if (c == null) continue;

                // Type filter
                if (currentTypeFilter == TypeFilter.Monsters && c.cardType != CardType.Monster) continue;
                if (currentTypeFilter == TypeFilter.Spells && c.cardType != CardType.Spell) continue;
                if (currentTypeFilter == TypeFilter.Covenants && c.cardType != CardType.Covenant) continue;
                if (currentTypeFilter == TypeFilter.Environments && c.cardType != CardType.Environment) continue;
                if (currentTypeFilter == TypeFilter.Leaders && c.cardType != CardType.Leader) continue;

                // Element filter (Leaders & Covenants have NO element association)
                if (currentElementFilter != "All" && currentTypeFilter != TypeFilter.Leaders && currentTypeFilter != TypeFilter.Covenants)
                {
                    if (string.IsNullOrEmpty(c.element) || !c.element.Equals(currentElementFilter, StringComparison.OrdinalIgnoreCase))
                        continue;
                }

                // Tribe filter (Covenants have NO tribe association)
                if (currentTribeFilter != "All" && currentTypeFilter != TypeFilter.Covenants)
                {
                    if (string.IsNullOrEmpty(c.tribe) || !c.tribe.Equals(currentTribeFilter, StringComparison.OrdinalIgnoreCase))
                        continue;
                }

                // Tier filter
                if (currentTierFilter > 0 && Mathf.Max(1, c.tier_num) != currentTierFilter)
                {
                    continue;
                }

                bool hasArt = HasCardArtwork(c);
                bool has25D = (c.cardType == CardType.Monster) && MonsterArtLoader.HasStandby25DAssets(c);

                // Art Status filter
                if (currentStatusFilter == ArtStatusFilter.HasArt && !hasArt) continue;
                if (currentStatusFilter == ArtStatusFilter.MissingArt && hasArt) continue;
                if (currentStatusFilter == ArtStatusFilter.Has25D && !has25D) continue;

                filteredCards.Add(c);
                if (hasArt) hasArtCount++;
                else missingArtCount++;
            }

            // When viewing All Statuses, place cards WITH artwork first so illustrated Monsters appear immediately
            if (currentStatusFilter == ArtStatusFilter.All)
            {
                filteredCards.Sort((a, b) =>
                {
                    bool ha = HasCardArtwork(a);
                    bool hb = HasCardArtwork(b);
                    if (ha != hb) return hb.CompareTo(ha);
                    int ta = (int)a.cardType;
                    int tb = (int)b.cardType;
                    if (ta != tb) return ta.CompareTo(tb);
                    return a.id.CompareTo(b.id);
                });
            }

            UpdateFilterButtonHighlights();

            int pageSize = (currentViewMode == GalleryViewMode.BothHandAndField) ? 8 : 12;
            int totalPages = Mathf.Max(1, Mathf.CeilToInt(filteredCards.Count / (float)pageSize));
            currentPage = Mathf.Clamp(targetPage, 0, totalPages - 1);

            if (headerStatsText != null)
            {
                headerStatsText.text =
                    $"🎴 FILTER RESULTS: {filteredCards.Count} Cards   |   ✅ HAS ART: {hasArtCount}   |   ⚠️ MISSING ART: {missingArtCount}";
            }

            if (pageIndicatorText != null)
            {
                pageIndicatorText.text = $"Page {currentPage + 1} / {totalPages}  (Showing {filteredCards.Count} Cards)";
            }

            PopulateGridPage();

            if (filteredCards.Count > 0)
            {
                int firstIdx = currentPage * pageSize;
                if (selectedCard == null || !filteredCards.Contains(selectedCard))
                {
                    SelectCardForInspector(filteredCards[Mathf.Clamp(firstIdx, 0, filteredCards.Count - 1)]);
                }
                else
                {
                    SelectCardForInspector(selectedCard);
                }
            }
            else
            {
                SelectCardForInspector(null);
            }
        }

        private void ChangePage(int delta)
        {
            ApplyFiltersAndRefresh(currentPage + delta);
        }

        // =========================================================================
        // 4. GRID RENDERING (Hand View + Battlefield Slot View)
        // =========================================================================
        private void PopulateGridPage()
        {
            if (gridContainer == null) return;

            for (int i = gridContainer.childCount - 1; i >= 0; i--)
            {
                Destroy(gridContainer.GetChild(i).gameObject);
            }

            if (filteredCards.Count == 0)
            {
                var emptyTxt = GameBootstrapper.CreateText(gridContainer, "EmptyFilterText",
                    "No cards match the selected filters.", 18,
                    new Color(0.75f, 0.82f, 0.92f), TextAnchor.MiddleCenter, Vector2.zero, new Vector2(800f, 60f));
                emptyTxt.fontStyle = FontStyle.Bold;
                return;
            }

            bool isBoth = (currentViewMode == GalleryViewMode.BothHandAndField);
            int cols = isBoth ? 4 : 6;
            int rows = 2;
            int pageSize = cols * rows;
            int startIdx = currentPage * pageSize;
            int endIdx = Mathf.Min(filteredCards.Count, startIdx + pageSize);

            float cellW = isBoth ? 316f : 210f;
            float cellH = 364f;
            float gapX = isBoth ? 10f : 8f;
            float gapY = 12f;

            float totalW = cols * cellW + (cols - 1) * gapX;
            float totalH = rows * cellH + (rows - 1) * gapY;
            float startX = -totalW * 0.5f + cellW * 0.5f;
            float startY = totalH * 0.5f - cellH * 0.5f;

            for (int idx = startIdx; idx < endIdx; idx++)
            {
                int local = idx - startIdx;
                int r = local / cols;
                int c = local % cols;

                float x = startX + c * (cellW + gapX);
                float y = startY - r * (cellH + gapY);

                CardData card = filteredCards[idx];
                BuildGridCell(gridContainer, card, new Vector2(x, y), new Vector2(cellW, cellH), isBoth);
            }
        }

        private void BuildGridCell(Transform parent, CardData card, Vector2 pos, Vector2 size, bool isBoth)
        {
            bool hasArt = HasCardArtwork(card);
            Color borderCol = hasArt
                ? new Color(0.22f, 0.62f, 0.36f, 0.85f)
                : new Color(0.78f, 0.36f, 0.18f, 0.90f);

            var cellObj = GameBootstrapper.CreateOrnatePanel(parent, $"GalleryCell_{card.id}",
                new Color(0.05f, 0.07f, 0.12f, 0.98f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), pos, size);
            var cellOut = cellObj.AddComponent<Outline>();
            cellOut.effectColor = borderCol;
            cellOut.effectDistance = new Vector2(1.5f, 1.5f);

            // Header bar inside cell
            var hdr = GameBootstrapper.CreatePanel(cellObj.transform, "CellHeader",
                new Color(0.08f, 0.11f, 0.18f, 0.96f),
                new Vector2(0.5f, 1f), new Vector2(0.5f, 1f), new Vector2(0f, -15f), new Vector2(size.x - 8f, 24f));

            string elemEmoji = MonsterArtLoader.GetElementEmoji(card.element);
            string tribeEmoji = MonsterArtLoader.GetTribeEmoji(card.tribe);
            string typeTag = card.cardType switch
            {
                CardType.Monster => $"#{card.id} {elemEmoji}{tribeEmoji} T{Mathf.Max(1, card.tier_num)}",
                CardType.Spell => $"🔮 #{card.id} T{Mathf.Max(1, card.tier_num)}",
                CardType.Environment => $"🌋 {card.element} Environment",
                CardType.Leader => $"👑 #{card.id} {tribeEmoji} {card.tribe}",
                CardType.Covenant => $"⚖️ #{card.id} T{Mathf.Max(1, card.tier_num)}",
                _ => $"#{card.id}"
            };

            var hdrTxt = GameBootstrapper.CreateText(hdr.transform, "HdrText", typeTag, 11,
                new Color(0.92f, 0.96f, 1f), TextAnchor.MiddleLeft, new Vector2(-32f, 0f), new Vector2(size.x - 84f, 22f));
            hdrTxt.fontStyle = FontStyle.Bold;
            hdrTxt.raycastTarget = false;

            string statusLabel = hasArt ? "✅ READY" : "⚠️ MISSING";
            Color statusCol = hasArt ? new Color(0.42f, 0.98f, 0.58f) : new Color(1f, 0.62f, 0.36f);
            var stTxt = GameBootstrapper.CreateText(hdr.transform, "StatusText", statusLabel, 10,
                statusCol, TextAnchor.MiddleRight, new Vector2(size.x * 0.5f - 44f, 0f), new Vector2(78f, 22f));
            stTxt.fontStyle = FontStyle.Bold;
            stTxt.raycastTarget = false;

            if (isBoth)
            {
                var subH = GameBootstrapper.CreateText(cellObj.transform, "SubHand", "✋ HAND", 10,
                    new Color(0.75f, 0.86f, 0.98f), TextAnchor.MiddleCenter, new Vector2(-76f, 148f), new Vector2(140f, 16f));
                subH.raycastTarget = false;

                var subF = GameBootstrapper.CreateText(cellObj.transform, "SubField", "🏟️ FIELD", 10,
                    new Color(0.78f, 0.95f, 0.84f), TextAnchor.MiddleCenter, new Vector2(76f, 148f), new Vector2(140f, 16f));
                subF.raycastTarget = false;

                // Left: Player Hand Card (scaled 0.86)
                var handWrap = new GameObject("HandWrap");
                handWrap.transform.SetParent(cellObj.transform, false);
                var hwRt = handWrap.AddComponent<RectTransform>();
                hwRt.anchorMin = new Vector2(0.5f, 0.5f);
                hwRt.anchorMax = new Vector2(0.5f, 0.5f);
                hwRt.anchoredPosition = new Vector2(-77f, 28f);
                hwRt.localScale = new Vector3(0.86f, 0.86f, 1f);
                BuildHandPreviewInto(handWrap.transform, card);

                // Right: Battlefield Slot Token (scaled 0.84)
                var fieldWrap = new GameObject("FieldWrap");
                fieldWrap.transform.SetParent(cellObj.transform, false);
                var fwRt = fieldWrap.AddComponent<RectTransform>();
                fwRt.anchorMin = new Vector2(0.5f, 0.5f);
                fwRt.anchorMax = new Vector2(0.5f, 0.5f);
                fwRt.anchoredPosition = new Vector2(77f, 28f);
                fwRt.localScale = new Vector3(0.84f, 0.84f, 1f);
                BuildFieldPreviewInto(fieldWrap.transform, card);
            }
            else if (currentViewMode == GalleryViewMode.HandOnly)
            {
                var handWrap = new GameObject("HandWrapSingle");
                handWrap.transform.SetParent(cellObj.transform, false);
                var hwRt = handWrap.AddComponent<RectTransform>();
                hwRt.anchorMin = new Vector2(0.5f, 0.5f);
                hwRt.anchorMax = new Vector2(0.5f, 0.5f);
                hwRt.anchoredPosition = new Vector2(0f, 26f);
                hwRt.localScale = new Vector3(1.04f, 1.04f, 1f);
                BuildHandPreviewInto(handWrap.transform, card);
            }
            else
            {
                var fieldWrap = new GameObject("FieldWrapSingle");
                fieldWrap.transform.SetParent(cellObj.transform, false);
                var fwRt = fieldWrap.AddComponent<RectTransform>();
                fwRt.anchorMin = new Vector2(0.5f, 0.5f);
                fwRt.anchorMax = new Vector2(0.5f, 0.5f);
                fwRt.anchoredPosition = new Vector2(0f, 26f);
                fwRt.localScale = new Vector3(1.00f, 1.00f, 1f);
                BuildFieldPreviewInto(fieldWrap.transform, card);
            }

            // Dedicated Features & Traits Strip at bottom of each Gallery Card Cell
            var footerBox = GameBootstrapper.CreatePanel(cellObj.transform, "TraitsFooterBox",
                new Color(0.03f, 0.05f, 0.09f, 0.96f),
                new Vector2(0.5f, 0f), new Vector2(0.5f, 0f), new Vector2(0f, 43f), new Vector2(size.x - 10f, 78f));
            footerBox.GetComponent<Image>().raycastTarget = false;

            var ftr = GameBootstrapper.CreateText(footerBox.transform, "CellFooter", FormatCompactCardFeatures(card, includeHeaderStats: true), 10,
                new Color(0.90f, 0.94f, 1f), TextAnchor.UpperLeft, Vector2.zero, new Vector2(size.x - 18f, 72f));
            ftr.supportRichText = true;
            ftr.lineSpacing = 1.08f;
            ftr.resizeTextForBestFit = true;
            ftr.resizeTextMinSize = 7;
            ftr.resizeTextMaxSize = 10;
            ftr.horizontalOverflow = HorizontalWrapMode.Wrap;
            ftr.verticalOverflow = VerticalWrapMode.Truncate;
            ftr.raycastTarget = false;

            // Invisible full-cell click button to inspect card in the Right Stage
            var clickBtnObj = GameBootstrapper.CreatePanel(cellObj.transform, "CellClickBtn", new Color(0f, 0f, 0f, 0.001f),
                Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero);
            var btn = clickBtnObj.AddComponent<Button>();
            CardData captured = card;
            btn.onClick.AddListener(() => SelectCardForInspector(captured));
        }

        private void BuildHandPreviewInto(Transform parent, CardData card)
        {
            if (BattleUIManager.Instance != null && card != null)
            {
                var handCardObj = BattleUIManager.Instance.CreateDynamicCardUI(parent, card);
                if (handCardObj != null)
                {
                    var rt = handCardObj.GetComponent<RectTransform>();
                    if (rt != null)
                    {
                        rt.anchorMin = new Vector2(0.5f, 0.5f);
                        rt.anchorMax = new Vector2(0.5f, 0.5f);
                        rt.anchoredPosition = Vector2.zero;
                    }
                    foreach (var g in handCardObj.GetComponentsInChildren<Graphic>(true))
                    {
                        if (g != null) g.raycastTarget = false;
                    }
                }
            }
        }

        /// <summary>
        /// Builds the authentic Battlefield (Field Slot) representation for any card type
        /// so the user can see how the card looks when deployed on the board.
        /// </summary>
        private void BuildFieldPreviewInto(Transform parent, CardData card)
        {
            if (card == null) return;
            Color elemColor = MonsterArtLoader.GetElementColor(card.element);

            var root = GameBootstrapper.CreatePanel(parent, "FieldSlotPreviewRoot", new Color(0.03f, 0.04f, 0.07f, 0.95f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(156f, 196f));
            root.GetComponent<Image>().raycastTarget = false;

            if (card.cardType == CardType.Monster)
            {
                // 1. Stone Pedestal & Glowing Summoning Circle
                var pedObj = GameBootstrapper.CreatePanel(root.transform, "Pedestal", Color.white,
                    new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(152f, 188f));
                var pedImg = pedObj.GetComponent<Image>();
                pedImg.sprite = GameBootstrapper.GetSlotPedestalSprite(false);
                pedImg.color = new Color(0.75f, 0.82f, 0.92f, 0.85f);
                pedImg.raycastTarget = false;

                var circleObj = GameBootstrapper.CreatePanel(root.transform, "SummoningCircle", Color.white,
                    new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(144f, 144f));
                var circleImg = circleObj.GetComponent<Image>();
                circleImg.sprite = GameBootstrapper.GetSummoningCircleSprite();
                circleImg.color = new Color(elemColor.r, elemColor.g, elemColor.b, 0.72f);
                circleImg.raycastTarget = false;

                // 2. Field Card Token (148 x 184)
                var token = GameBootstrapper.CreatePanel(root.transform, "FieldCardToken", new Color(0.04f, 0.05f, 0.08f, 1f),
                    new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(148f, 184f));
                token.GetComponent<Image>().raycastTarget = false;

                Sprite customArt = MonsterArtLoader.GetCardSprite(card);
                var artObj = new GameObject("MonsterArt");
                artObj.transform.SetParent(token.transform, false);
                var rectArt = artObj.AddComponent<RectTransform>();
                rectArt.anchorMin = Vector2.zero;
                rectArt.anchorMax = Vector2.one;
                rectArt.sizeDelta = Vector2.zero;
                var artImg = artObj.AddComponent<Image>();
                artImg.raycastTarget = false;

                if (customArt != null)
                {
                    artImg.sprite = customArt;
                    artImg.color = Color.white;
                    if (MonsterArtLoader.HasStandby25DAssets(card))
                    {
                        var anim = artObj.AddComponent<MonsterStandbyAnimator>();
                        anim.Configure(card, false);
                    }
                }
                else
                {
                    artImg.color = MonsterArtLoader.GetEnvironmentAtmosphereColor(card.element);
                    var idTxt = GameBootstrapper.CreateText(token.transform, "MissingIdText", $"#{card.id}\n{card.name}", 11,
                        Color.Lerp(elemColor, Color.white, 0.45f), TextAnchor.MiddleCenter, new Vector2(0f, 6f), new Vector2(106f, 64f));
                    idTxt.fontStyle = FontStyle.Bold;
                    idTxt.resizeTextForBestFit = true;
                    idTxt.resizeTextMinSize = 8;
                    idTxt.resizeTextMaxSize = 11;
                    idTxt.horizontalOverflow = HorizontalWrapMode.Wrap;
                    idTxt.verticalOverflow = VerticalWrapMode.Truncate;
                    idTxt.raycastTarget = false;
                    GameBootstrapper.AddTextShadow(idTxt);
                }

                // Elemental Frame Overlay
                var frameObj = new GameObject("FrameOverlay");
                frameObj.transform.SetParent(token.transform, false);
                var rectFrame = frameObj.AddComponent<RectTransform>();
                rectFrame.anchorMin = Vector2.zero;
                rectFrame.anchorMax = Vector2.one;
                rectFrame.sizeDelta = Vector2.zero;
                var frameImg = frameObj.AddComponent<Image>();
                frameImg.sprite = MonsterArtLoader.GetCardFrameOverlaySprite(card.element);
                frameImg.color = Color.white;
                frameImg.preserveAspect = false;
                frameImg.raycastTarget = false;

                // Top-Left Clan Emblem Badge (enlarged & inset cleanly away from frame edges)
                Sprite clanSprite = MonsterArtLoader.GetClanEmblemSprite(card.tribe);
                if (clanSprite != null)
                {
                    var clanObj = new GameObject("ClanEmblemBadge");
                    clanObj.transform.SetParent(token.transform, false);
                    var rectClan = clanObj.AddComponent<RectTransform>();
                    rectClan.anchorMin = new Vector2(0f, 1f);
                    rectClan.anchorMax = new Vector2(0f, 1f);
                    rectClan.sizeDelta = new Vector2(37f, 37f);
                    rectClan.anchoredPosition = new Vector2(22.5f, -22.5f);
                    var clanImg = clanObj.AddComponent<Image>();
                    clanImg.sprite = clanSprite;
                    clanImg.color = Color.white;
                    clanImg.preserveAspect = true;
                    clanImg.raycastTarget = false;
                }

                // Cost, ATK, DEF numbers
                var txtCost = GameBootstrapper.CreateText(token.transform, "CostText", card.cost.ToString(), 14,
                    new Color(0.92f, 0.95f, 1f), TextAnchor.MiddleCenter, new Vector2(0f, -11f), new Vector2(28f, 22f));
                txtCost.rectTransform.anchorMin = new Vector2(0.5f, 1f);
                txtCost.rectTransform.anchorMax = new Vector2(0.5f, 1f);
                txtCost.rectTransform.anchoredPosition = new Vector2(0f, -11f);
                txtCost.fontStyle = FontStyle.Bold;
                txtCost.raycastTarget = false;
                GameBootstrapper.AddTextShadow(txtCost);

                string atkVal = (card.cardType == CardType.Environment) ? "∞" : card.atk.ToString();
                int atkSize = (card.cardType == CardType.Environment) ? 17 : 15;
                var txtAtk = GameBootstrapper.CreateText(token.transform, "AtkText", atkVal, atkSize,
                    Color.white, TextAnchor.MiddleCenter, new Vector2(17.5f, 20.5f), new Vector2(26f, 22f));
                txtAtk.rectTransform.anchorMin = new Vector2(0f, 0f);
                txtAtk.rectTransform.anchorMax = new Vector2(0f, 0f);
                txtAtk.rectTransform.anchoredPosition = new Vector2(17.5f, 20.5f);
                txtAtk.fontStyle = FontStyle.Bold;
                txtAtk.raycastTarget = false;
                GameBootstrapper.AddTextShadow(txtAtk);

                string defVal = (card.cardType == CardType.Environment) ? "∞" : card.def.ToString();
                int defSize = (card.cardType == CardType.Environment) ? 17 : 15;
                var txtDef = GameBootstrapper.CreateText(token.transform, "DefText", defVal, defSize,
                    Color.white, TextAnchor.MiddleCenter, new Vector2(-17.5f, 20.5f), new Vector2(26f, 22f));
                txtDef.rectTransform.anchorMin = new Vector2(1f, 0f);
                txtDef.rectTransform.anchorMax = new Vector2(1f, 0f);
                txtDef.rectTransform.anchoredPosition = new Vector2(-17.5f, 20.5f);
                txtDef.fontStyle = FontStyle.Bold;
                txtDef.raycastTarget = false;
                GameBootstrapper.AddTextShadow(txtDef);

                // 3. Active Ability Sigils on Battlefield Preview (🔵 Blue for Skill 1, 🔴 Red for Skill 2)
                List<string> previewActives = new List<string>();
                if (card.active_skills != null && card.active_skills.Count > 0)
                {
                    previewActives.AddRange(card.active_skills);
                }
                else if (!string.IsNullOrEmpty(card.active_skill) && !card.active_skill.StartsWith("None"))
                {
                    foreach (var a in card.active_skill.Split(new[] { " | " }, StringSplitOptions.RemoveEmptyEntries))
                    {
                        string clean = a.Trim();
                        if (!string.IsNullOrEmpty(clean) && !clean.StartsWith("None")) previewActives.Add(clean);
                    }
                }

                if (previewActives.Count >= 1)
                {
                    bool twoSkills = previewActives.Count >= 2;
                    CreateFieldPreviewSigil(root.transform, "PreviewSigil1",
                        twoSkills ? new Vector2(-22f, -68f) : new Vector2(0f, -68f),
                        SlotView.Skill1BlueColor, new Color(0.06f, 0.34f, 0.68f, 0.98f),
                        GetPreviewSkillCost(previewActives[0]));

                    if (twoSkills)
                    {
                        CreateFieldPreviewSigil(root.transform, "PreviewSigil2",
                            new Vector2(22f, -68f),
                            SlotView.Skill2RedColor, new Color(0.68f, 0.10f, 0.18f, 0.98f),
                            GetPreviewSkillCost(previewActives[1]));
                    }
                }
            }
            else if (card.cardType == CardType.Environment)
            {
                int lv = Mathf.Max(1, card.envLevel);
                Sprite groundArt = BattlefieldAtmosphereEngine.GetOrLoadGroundSprite(card.element, lv)
                                ?? MonsterArtLoader.GetCardSprite(card);

                var groundObj = GameBootstrapper.CreatePanel(root.transform, "ArenaGroundPreview", Color.white,
                    Vector2.zero, Vector2.one, Vector2.zero, new Vector2(-8f, -8f));
                var gImg = groundObj.GetComponent<Image>();
                gImg.raycastTarget = false;
                if (groundArt != null)
                {
                    gImg.sprite = groundArt;
                    gImg.color = Color.white;
                }
                else
                {
                    gImg.color = MonsterArtLoader.GetEnvironmentAtmosphereColor(card.element);
                }
            }
            else if (card.cardType == CardType.Leader)
            {
                Color catCol = MonsterArtLoader.GetSpiritCategoryColor(card, true);
                var halo = GameBootstrapper.CreateCirclePanel(root.transform, "AltarHalo",
                    new Color(catCol.r, catCol.g, catCol.b, 0.28f),
                    new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0f, 12f), new Vector2(136f, 136f));
                halo.GetComponent<Image>().raycastTarget = false;

                var disc = GameBootstrapper.CreateCirclePanel(halo.transform, "AltarDisc",
                    new Color(0.04f, 0.05f, 0.09f, 1f),
                    new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(130f, 130f));
                disc.GetComponent<Image>().raycastTarget = false;
                var mask = disc.AddComponent<Mask>();
                mask.showMaskGraphic = false;

                Sprite spArt = MonsterArtLoader.GetCardSprite(card);
                if (spArt != null)
                {
                    var artObj = GameBootstrapper.CreatePanel(disc.transform, "SpiritArt", Color.white,
                        Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero);
                    var aImg = artObj.GetComponent<Image>();
                    aImg.sprite = spArt;
                    aImg.preserveAspect = true;
                    aImg.raycastTarget = false;
                }
                else
                {
                    var crestObj = GameBootstrapper.CreatePanel(disc.transform, "SpiritCrest", Color.Lerp(catCol, Color.white, 0.3f),
                        new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(84f, 84f));
                    var cImg = crestObj.GetComponent<Image>();
                    cImg.sprite = GameBootstrapper.GetSpiritCrestSprite();
                    cImg.raycastTarget = false;

                    var rimObj = GameBootstrapper.CreatePanel(halo.transform, "AltarRim", Color.Lerp(catCol, Color.white, 0.35f),
                        new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(128f, 128f));
                    var rImg = rimObj.GetComponent<Image>();
                    rImg.sprite = GameBootstrapper.GetCircularSpiritRimSprite();
                    rImg.raycastTarget = false;
                }

                var lbl = GameBootstrapper.CreateText(root.transform, "AltarLbl", "SPIRIT ALTAR ON BOARD", 10,
                    Color.Lerp(catCol, Color.white, 0.5f), TextAnchor.MiddleCenter, new Vector2(0f, -74f), new Vector2(144f, 20f));
                lbl.fontStyle = FontStyle.Bold;
                lbl.raycastTarget = false;
            }
            else if (card.cardType == CardType.Spell)
            {
                var circleObj = GameBootstrapper.CreatePanel(root.transform, "SpellCastCircle",
                    new Color(0.58f, 0.36f, 0.95f, 0.72f),
                    new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0f, 10f), new Vector2(138f, 138f));
                var cImg = circleObj.GetComponent<Image>();
                cImg.sprite = GameBootstrapper.GetSummoningCircleSprite();
                cImg.raycastTarget = false;

                Sprite spArt = MonsterArtLoader.GetCardSprite(card);
                if (spArt != null)
                {
                    var artObj = GameBootstrapper.CreatePanel(root.transform, "SpellArtField", Color.white,
                        new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0f, 10f), new Vector2(104f, 126f));
                    var aImg = artObj.GetComponent<Image>();
                    aImg.sprite = spArt;
                    aImg.preserveAspect = true;
                    aImg.raycastTarget = false;
                }
                else
                {
                    var iconTxt = GameBootstrapper.CreateText(root.transform, "SpellIconTxt",
                        $"🔮\n#{card.id}", 24, new Color(0.88f, 0.78f, 1f),
                        TextAnchor.MiddleCenter, new Vector2(0f, 12f), new Vector2(110f, 80f));
                    iconTxt.fontStyle = FontStyle.Bold;
                    iconTxt.raycastTarget = false;
                }

                var lbl = GameBootstrapper.CreateText(root.transform, "SpellFieldLbl", "BATTLEFIELD SPELL CAST", 10,
                    new Color(0.86f, 0.78f, 1f), TextAnchor.MiddleCenter, new Vector2(0f, -74f), new Vector2(144f, 20f));
                lbl.fontStyle = FontStyle.Bold;
                lbl.raycastTarget = false;
            }
            else if (card.cardType == CardType.Covenant)
            {
                var circleObj = GameBootstrapper.CreatePanel(root.transform, "CovenantAltarCircle",
                    new Color(0.88f, 0.22f, 0.24f, 0.65f),
                    new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0f, 10f), new Vector2(142f, 142f));
                var cImg = circleObj.GetComponent<Image>();
                cImg.sprite = GameBootstrapper.GetSummoningCircleSprite();
                cImg.raycastTarget = false;

                var covToken = GameBootstrapper.CreatePanel(root.transform, "CovenantAltarToken", Color.clear,
                    new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0f, 10f), new Vector2(114f, 152f));
                var covImg = covToken.GetComponent<Image>();
                covImg.raycastTarget = false;

                Sprite customCovArt = MonsterArtLoader.GetCardSprite(card);
                BattleUIManager.ApplyCovenantFrameWithArt(covImg, customCovArt, Color.white, true);
                if (customCovArt == null)
                {
                    var emblem = GameBootstrapper.CreateText(covToken.transform, "CovFieldEmblem", $"⚖️\n#{card.id}", 15,
                        new Color(0.96f, 0.82f, 0.45f), TextAnchor.MiddleCenter, new Vector2(0f, 27f), new Vector2(68f, 40f));
                    emblem.fontStyle = FontStyle.Bold;
                    emblem.raycastTarget = false;
                    GameBootstrapper.AddTextShadow(emblem);
                }

                var nameTxt = GameBootstrapper.CreateText(covToken.transform, "CovFieldName", card.name, 8,
                    new Color(0.18f, 0.08f, 0.04f), TextAnchor.MiddleCenter, new Vector2(0f, -32f), new Vector2(66f, 24f));
                nameTxt.fontStyle = FontStyle.Bold;
                nameTxt.resizeTextForBestFit = true;
                nameTxt.resizeTextMinSize = 6;
                nameTxt.resizeTextMaxSize = 8;
                nameTxt.horizontalOverflow = HorizontalWrapMode.Wrap;
                nameTxt.verticalOverflow = VerticalWrapMode.Truncate;
                nameTxt.raycastTarget = false;

                var costTxt = GameBootstrapper.CreateText(covToken.transform, "CovFieldCost", card.cost.ToString(), 13,
                    new Color(1f, 0.95f, 0.85f), TextAnchor.MiddleCenter, new Vector2(0f, 12f), new Vector2(24f, 22f));
                costTxt.rectTransform.anchorMin = new Vector2(0.5f, 0f);
                costTxt.rectTransform.anchorMax = new Vector2(0.5f, 0f);
                costTxt.rectTransform.anchoredPosition = new Vector2(0f, 12f);
                costTxt.fontStyle = FontStyle.Bold;
                costTxt.raycastTarget = false;
                GameBootstrapper.AddTextShadow(costTxt);

                var lbl = GameBootstrapper.CreateText(root.transform, "CovenantFieldLbl", "RIGHT-WING ALTAR COVENANT", 9,
                    new Color(0.96f, 0.78f, 0.36f), TextAnchor.MiddleCenter, new Vector2(0f, -76f), new Vector2(148f, 18f));
                lbl.fontStyle = FontStyle.Bold;
                lbl.raycastTarget = false;
            }
        }

        // =========================================================================
        // 5. RIGHT-SIDE INSPECTOR & MISSING ASSET CHECKLIST
        // =========================================================================
        private void SelectCardForInspector(CardData card)
        {
            selectedCard = card;

            if (inspectorHandHolder != null)
            {
                for (int i = inspectorHandHolder.childCount - 1; i >= 0; i--)
                    Destroy(inspectorHandHolder.GetChild(i).gameObject);
            }
            if (inspectorFieldHolder != null)
            {
                for (int i = inspectorFieldHolder.childCount - 1; i >= 0; i--)
                    Destroy(inspectorFieldHolder.GetChild(i).gameObject);
            }

            if (card == null)
            {
                if (inspectorTitleText != null) inspectorTitleText.text = "NO CARD SELECTED";
                if (inspectorMetaText != null) inspectorMetaText.text = "";
                if (inspectorChecklistText != null) inspectorChecklistText.text = "";
                if (inspectorAbilitiesHeaderText != null) inspectorAbilitiesHeaderText.text = "✨ CARD TRAITS & ABILITIES";
                if (inspectorAbilitiesText != null) inspectorAbilitiesText.text = "";
                return;
            }

            // Build Large Hand & Field Previews
            if (inspectorHandHolder != null)
            {
                var wrapH = new GameObject("LargeHandPreview");
                wrapH.transform.SetParent(inspectorHandHolder, false);
                var rtH = wrapH.AddComponent<RectTransform>();
                rtH.anchoredPosition = Vector2.zero;
                rtH.localScale = new Vector3(1.18f, 1.18f, 1f);
                BuildHandPreviewInto(wrapH.transform, card);
            }

            if (inspectorFieldHolder != null)
            {
                var wrapF = new GameObject("LargeFieldPreview");
                wrapF.transform.SetParent(inspectorFieldHolder, false);
                var rtF = wrapF.AddComponent<RectTransform>();
                rtF.anchoredPosition = Vector2.zero;
                rtF.localScale = new Vector3(1.12f, 1.12f, 1f);
                BuildFieldPreviewInto(wrapF.transform, card);
            }

            string elemEmoji = MonsterArtLoader.GetElementEmoji(card.element);
            string tribeEmoji = MonsterArtLoader.GetTribeEmoji(card.tribe);

            if (inspectorTitleText != null)
            {
                if (LocalizationManager.IsArabic)
                {
                    inspectorTitleText.font = LocalizationManager.GetActiveFont(true);
                    inspectorTitleText.text = $"{LocalizationManager.GetCardName(card)}  #{card.id}";
                }
                else
                {
                    inspectorTitleText.font = LocalizationManager.GetActiveFont(true);
                    inspectorTitleText.text = $"CARD #{card.id} — {card.name} ({card.cardType})";
                }
            }

            if (inspectorMetaText != null)
            {
                string tribePart = string.IsNullOrEmpty(card.tribe) ? "Universal" : $"{tribeEmoji} {card.tribe}";
                if (card.cardType == CardType.Leader)
                {
                    inspectorMetaText.text = $"Clan: {tribePart}   |   Role: Commander Spirit (Neutral)   |   Cost: {card.cost} Mana";
                }
                else
                {
                    inspectorMetaText.text = $"Element: {elemEmoji} {card.element}   |   Clan: {tribePart}   |   Tier: T{Mathf.Max(1, card.tier_num)}";
                }
            }

            // Build Asset Completion Checklist
            bool hasArt = HasCardArtwork(card);
            bool hasElemFrame = MonsterArtLoader.GetCardFrameOverlaySprite(card.element) != null;
            bool hasClanEmblem = string.IsNullOrEmpty(card.tribe) || MonsterArtLoader.GetClanEmblemSprite(card.tribe) != null;
            bool has25D = (card.cardType == CardType.Monster) && MonsterArtLoader.HasStandby25DAssets(card);

            string expectedArtFile = card.cardType switch
            {
                CardType.Monster => $"CardsArt/Monsters/{card.id}.jpg (or {card.id}.png)",
                CardType.Spell => $"CardsArt/Spells/{card.id}.jpg (or {card.id}.png)",
                CardType.Environment => $"env_{card.element.ToLowerInvariant()}_lv1.png",
                CardType.Leader => $"CardsArt/Leaders/{card.id}.png (or {card.id}.jpg)",
                _ => $"{card.id}.png"
            };

            if (inspectorChecklistText != null)
            {
                string artBadge = hasArt
                    ? $"<color=#6CE896>✅ Artwork READY ({expectedArtFile})</color>"
                    : $"<color=#FF9E66>⚠️ Artwork MISSING ({expectedArtFile})</color>";
                string frameBadge = (card.cardType == CardType.Monster)
                    ? (hasElemFrame ? $"<color=#6CE896>✅ {card.element} Frame</color>" : $"<color=#FF7B7B>❌ {card.element} Frame</color>")
                    : $"<color=#7CC4FF>✅ {card.cardType} Frame</color>";
                string clanBadge = (card.cardType == CardType.Monster && !string.IsNullOrEmpty(card.tribe))
                    ? (hasClanEmblem ? $"<color=#6CE896>✅ {card.tribe} Emblem</color>" : $"<color=#FF7B7B>❌ {card.tribe} Emblem</color>")
                    : "<color=#94A3B8>➖ Clan Emblem N/A</color>";
                string animBadge = (card.cardType == CardType.Monster)
                    ? (has25D ? "<color=#60A5FA>🎬 2.5D Ready</color>" : "<color=#CBD5E1>🖼️ Static Art</color>")
                    : "";

                inspectorChecklistText.text = $"{artBadge}\n{frameBadge}   |   {clanBadge}" + (string.IsNullOrEmpty(animBadge) ? "" : $"   |   {animBadge}");
            }

            if (inspectorAbilitiesHeaderText != null)
            {
                inspectorAbilitiesHeaderText.text = card.cardType switch
                {
                    CardType.Monster => "✨ MONSTER TRAITS, PASSIVES & ACTIVE SKILLS",
                    CardType.Spell => "🔮 SPELL EFFECT & TARGETING",
                    CardType.Environment => "🌍 SHARED PERMANENT ARENA RULES",
                    CardType.Covenant => "⚖️ RIGHT-WING ALTAR COVENANT RULES",
                    CardType.Leader => "👑 COMMANDER SPIRIT AURA",
                    _ => "📜 CARD FEATURES & EFFECT"
                };
            }

            if (inspectorAbilitiesText != null)
            {
                if (LocalizationManager.IsArabic)
                {
                    LocalizationManager.ApplyAdaptiveCardDescription(inspectorAbilitiesText, card, shortMaxSize: 18, medMaxSize: 15, longMaxSize: 12, minSize: 9);
                }
                else
                {
                    inspectorAbilitiesText.supportRichText = true;
                    inspectorAbilitiesText.font = LocalizationManager.GetActiveFont(false);
                    if (card.cardType == CardType.Monster)
                {
                    string extraTags = "";
                    if (card.is_barrier) extraTags += "\n<color=#93C5FD>🧱 <b>BARRIER UNIT:</b> Defends allies in its lane (Cannot normal attack)</color>";
                    if (card.is_all_attack) extraTags += "\n<color=#FDA4AF>🌪️ <b>SWEEPING BARRAGE:</b> Normal attacks strike ALL enemy monsters at once</color>";

                    inspectorAbilitiesText.text =
                        $"<color=#FDE68A><b>💎 Cost: {card.cost} Mana   |   ⚔️ ATK: {card.atk}   |   🛡️ DEF: {card.def}   |   Role: {card.role}</b></color>" +
                        extraTags + "\n\n" +
                        BattleUIManager.FormatMonsterAbilityRichText(card, null);
                }
                else if (card.cardType == CardType.Environment)
                {
                    string elemName = EnvironmentCardData.NormalizeElement(card.element);
                    int lvl = Mathf.Max(1, card.envLevel);
                    if (EnvironmentCardData.TryGetProfile(elemName, out var prof))
                    {
                        inspectorAbilitiesText.text =
                            $"💎 Cost: {card.cost} Mana   |   ⚔️ ATK: ∞   |   🛡️ DEF: ∞   |   Role: Shared Permanent Environment\n\n" +
                            $"<color=#58E085><b>🌍 [SHARED {elemName.ToUpper()} ARENA — LEVEL {lvl} (PERMANENT)]:</b></color>\n" +
                            $"<color=#FFD866>• Arena Rules:</color> {prof.perkDesc}\n\n" +
                            $"<color=#8B949E><i>Shared Permanent Rule (Both Players): Never expires by turns. Same element upgrades Level (+1, max Lv3); different element lowers Level (-1, or cancels Lv1 back to Neutral).</i></color>";
                    }
                    else
                    {
                        inspectorAbilitiesText.text =
                            $"💎 Cost: {card.cost} Mana   |   ⚔️ ATK: ∞   |   🛡️ DEF: ∞   |   Role: Shared Environment\n\n" +
                            $"• Effect Description:\n{card.description}";
                    }
                }
                else if (card.cardType == CardType.Spell)
                {
                    string targetBadge = BattleUIManager.FormatSpellTargetBadge(card);
                    string cleanDesc = BattleUIManager.SanitizeAbilityText(card.description);
                    inspectorAbilitiesText.text =
                        $"💎 Cost: {card.cost} Mana   |   🎯 Scope: {targetBadge}\n\n" +
                        $"<color=#D29BFF><b>🔮 SPELL EFFECT:</b></color>\n<color=#FFFFFF>{cleanDesc}</color>";
                }
                else if (card.cardType == CardType.Covenant)
                {
                    inspectorAbilitiesText.text =
                        $"💎 Cost: {card.cost} Mana   |   ⚖️ Role: Altar Covenant\n\n" +
                        BattleUIManager.FormatCovenantRichText(card.description);
                }
                else if (card.cardType == CardType.Leader)
                {
                    string cleanDesc = BattleUIManager.SanitizeAbilityText(card.description);
                    inspectorAbilitiesText.text =
                        $"💎 Cost: {card.cost} Mana   |   👑 Role: Commander Spirit\n\n" +
                        $"<color=#FFD866><b>👑 COMMANDER AURA:</b></color>\n<color=#FFFFFF>{cleanDesc}</color>";
                }
                else
                {
                    inspectorAbilitiesText.text =
                        $"💎 Cost: {card.cost} Mana   |   Role: {card.role}\n\n" +
                        $"• Effect Description:\n{BattleUIManager.SanitizeAbilityText(card.description)}";
                }
                }
            }
        }

        private static string FormatCompactCardFeatures(CardData card, bool includeHeaderStats)
        {
            if (card == null) return "";

            var lines = new List<string>();
            if (includeHeaderStats)
            {
                string hdr = card.cardType switch
                {
                    CardType.Monster =>
                        $"<color=#FDE68A><b>💎{card.cost}  ⚔️{card.atk}  🛡️{card.def} • {card.role}</b></color>" +
                        (card.is_barrier ? " <color=#93C5FD>🧱</color>" : "") +
                        (card.is_all_attack ? " <color=#FDA4AF>🌪️</color>" : ""),
                    CardType.Spell => $"<color=#D29BFF><b>💎{card.cost} • {card.role}</b></color>",
                    CardType.Environment => $"<color=#58E085><b>💎{card.cost} • Permanent Arena (Lv1-3)</b></color>",
                    CardType.Leader => $"<color=#FFD866><b>💎{card.cost} • {MonsterArtLoader.FormatSpiritTitle(card)}</b></color>",
                    CardType.Covenant => $"<color=#FCA5A5><b>🩸{card.cost} • ⚖️ {card.playstyle} Covenant</b></color>",
                    _ => ""
                };
                if (!string.IsNullOrEmpty(hdr)) lines.Add(hdr);
            }

            if (card.cardType == CardType.Monster)
            {
                var passives = CollectAbilityEntries(card.passives, card.passives_text);
                var actives = CollectAbilityEntries(card.active_skills, card.active_skill);

                foreach (var p in passives)
                {
                    string shortP = ShortenTraitLine(BattleUIManager.SanitizeAbilityText(p), includeHeaderStats ? 64 : 42);
                    if (!string.IsNullOrEmpty(shortP))
                        lines.Add($"<color=#FFD866><b>🛡️</b></color> {shortP}");
                    if (lines.Count >= 3) break;
                }

                if (lines.Count < 4)
                {
                    foreach (var a in actives)
                    {
                        string shortA = ShortenTraitLine(BattleUIManager.SanitizeAbilityText(a), includeHeaderStats ? 64 : 42);
                        if (!string.IsNullOrEmpty(shortA))
                            lines.Add($"<color=#38E1FF><b>⚡</b></color> {shortA}");
                        if (lines.Count >= 4) break;
                    }
                }

                if (passives.Count == 0 && actives.Count == 0)
                {
                    string fb = ShortenTraitLine(BattleUIManager.SanitizeAbilityText(card.description), 64);
                    lines.Add(string.IsNullOrEmpty(fb) ? "<color=#94A3B8>Combat Unit</color>" : fb);
                }
            }
            else
            {
                string desc = ShortenTraitLine(BattleUIManager.SanitizeAbilityText(card.description), includeHeaderStats ? 88 : 54);
                if (!string.IsNullOrEmpty(desc))
                {
                    lines.Add($"<color=#CBD5E1>{desc}</color>");
                }
            }

            return string.Join("\n", lines);
        }

        private static List<string> CollectAbilityEntries(List<string> list, string pipeText)
        {
            var result = new List<string>();
            if (list != null && list.Count > 0)
            {
                foreach (var item in list)
                {
                    if (!string.IsNullOrEmpty(item) && !item.StartsWith("None", StringComparison.OrdinalIgnoreCase))
                        result.Add(item.Trim());
                }
                if (result.Count > 0) return result;
            }

            if (!string.IsNullOrEmpty(pipeText) && !pipeText.StartsWith("None", StringComparison.OrdinalIgnoreCase))
            {
                foreach (var seg in pipeText.Split(new[] { " | " }, StringSplitOptions.RemoveEmptyEntries))
                {
                    string clean = seg.Trim();
                    if (clean.StartsWith("1. ") || clean.StartsWith("2. ")) clean = clean.Substring(3).Trim();
                    if (!string.IsNullOrEmpty(clean) && !clean.StartsWith("None", StringComparison.OrdinalIgnoreCase))
                        result.Add(clean);
                }
            }
            return result;
        }

        private static string ShortenTraitLine(string text, int maxLen)
        {
            if (string.IsNullOrEmpty(text)) return "";
            string clean = text.Trim().Replace("\n", " ").Replace("\r", " ");
            if (clean.Length <= maxLen) return clean;
            return clean.Substring(0, Mathf.Max(8, maxLen - 1)).TrimEnd() + "…";
        }

        private static string GetPreviewSkillCost(string act)
        {
            if (string.IsNullOrEmpty(act)) return "1";
            if (act.Contains("Cost 3") || act.Contains("3 Mana") || act.Contains("3 Power")) return "3";
            if (act.Contains("Cost 2") || act.Contains("2 Mana") || act.Contains("2 Power")) return "2";
            return "1";
        }

        private static void CreateFieldPreviewSigil(Transform parent, string name, Vector2 pos, Color accentCol, Color pipBgCol, string costStr)
        {
            var sigilObj = new GameObject(name);
            sigilObj.transform.SetParent(parent, false);
            var rt = sigilObj.AddComponent<RectTransform>();
            rt.anchorMin = new Vector2(0.5f, 0.5f);
            rt.anchorMax = new Vector2(0.5f, 0.5f);
            rt.sizeDelta = new Vector2(38f, 38f);
            rt.anchoredPosition = pos;

            var bgImg = sigilObj.AddComponent<Image>();
            bgImg.sprite = GameBootstrapper.GetCircleSprite();
            bgImg.color = new Color(0.05f, 0.08f, 0.14f, 0.80f);
            bgImg.raycastTarget = false;

            var ringObj = new GameObject("Ring");
            ringObj.transform.SetParent(sigilObj.transform, false);
            var rRect = ringObj.AddComponent<RectTransform>();
            rRect.anchorMin = new Vector2(0.5f, 0.5f);
            rRect.anchorMax = new Vector2(0.5f, 0.5f);
            rRect.sizeDelta = new Vector2(46f, 46f);
            var rImg = ringObj.AddComponent<Image>();
            rImg.sprite = GameBootstrapper.GetSummoningCircleSprite();
            rImg.color = accentCol;
            rImg.raycastTarget = false;

            var flashObj = new GameObject("Flash");
            flashObj.transform.SetParent(sigilObj.transform, false);
            var fRect = flashObj.AddComponent<RectTransform>();
            fRect.anchorMin = new Vector2(0.5f, 0.5f);
            fRect.anchorMax = new Vector2(0.5f, 0.5f);
            fRect.sizeDelta = new Vector2(38f, 38f);
            var fImg = flashObj.AddComponent<Image>();
            fImg.sprite = GameBootstrapper.GetAbilityFlashCoreSprite();
            fImg.color = Color.Lerp(accentCol, Color.white, 0.25f);
            fImg.raycastTarget = false;

            var swObj = new GameObject("Swords");
            swObj.transform.SetParent(sigilObj.transform, false);
            var swRect = swObj.AddComponent<RectTransform>();
            swRect.anchorMin = new Vector2(0.5f, 0.5f);
            swRect.anchorMax = new Vector2(0.5f, 0.5f);
            swRect.sizeDelta = new Vector2(24f, 24f);
            var swImg = swObj.AddComponent<Image>();
            swImg.sprite = GameBootstrapper.GetCrossedSwordsSprite();
            swImg.color = Color.Lerp(accentCol, Color.white, 0.65f);
            swImg.raycastTarget = false;

            var pipObj = GameBootstrapper.CreateCirclePanel(sigilObj.transform, "CostPip",
                pipBgCol, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(13f, -12f), new Vector2(16f, 16f));
            pipObj.GetComponent<Image>().raycastTarget = false;
            var pipOutline = pipObj.AddComponent<Outline>();
            pipOutline.effectColor = Color.Lerp(accentCol, Color.white, 0.35f);
            pipOutline.effectDistance = new Vector2(1f, 1f);

            var txt = GameBootstrapper.CreateText(pipObj.transform, "CostTxt", costStr, 9,
                Color.white, TextAnchor.MiddleCenter, Vector2.zero, new Vector2(16f, 16f));
            txt.fontStyle = FontStyle.Bold;
            txt.raycastTarget = false;
            GameBootstrapper.AddTextShadow(txt);
        }

        // =========================================================================
        // 6. FILTER BUTTON HELPERS
        // =========================================================================
        private static void AttachUiHoverSfx(GameObject go)
        {
            if (go == null) return;
            var trigger = go.GetComponent<EventTrigger>() ?? go.AddComponent<EventTrigger>();
            var entry = new EventTrigger.Entry { eventID = EventTriggerType.PointerEnter };
            entry.callback.AddListener(_ => SoundManager.Instance?.PlayUiHover());
            trigger.triggers.Add(entry);
        }

        private void ApplyFantasyChipStyle(Button btn, int fontSize)
        {
            if (btn == null) return;
            AttachUiHoverSfx(btn.gameObject);
            var t = btn.GetComponentInChildren<Text>();
            if (t != null)
            {
                t.font = GetFantasyFont();
                t.fontStyle = FontStyle.Normal;
                t.fontSize = fontSize;
                t.color = new Color(0.94f, 0.88f, 0.74f, 1f);
            }
        }

        private void AddTypeFilterButton(Transform parent, string key, string label, Vector2 pos, Vector2 size, TypeFilter filter)
        {
            Color baseCol = new Color(0.09f, 0.08f, 0.12f, 0.96f);
            var btn = GameBootstrapper.CreateBeveledButton(parent, $"BtnType_{key}", label,
                baseCol, new Color(0.94f, 0.88f, 0.74f), pos, size, 12,
                () =>
                {
                    SoundManager.Instance?.PlayUiClick();
                    currentTypeFilter = filter;
                    ApplyFiltersAndRefresh(0);
                });
            ApplyFantasyChipStyle(btn, 12);
            typeButtons.Add(new ButtonHighlightPair
            {
                key = filter.ToString(),
                bg = btn.GetComponent<Image>(),
                outline = btn.GetComponent<Outline>(),
                baseColor = baseCol
            });
        }

        private void AddStatusFilterButton(Transform parent, string key, string label, Vector2 pos, Vector2 size, ArtStatusFilter filter, Color baseCol)
        {
            var btn = GameBootstrapper.CreateBeveledButton(parent, $"BtnStatus_{key}", label,
                baseCol, new Color(0.94f, 0.88f, 0.74f), pos, size, 11,
                () =>
                {
                    SoundManager.Instance?.PlayUiClick();
                    currentStatusFilter = filter;
                    ApplyFiltersAndRefresh(0);
                });
            ApplyFantasyChipStyle(btn, 11);
            statusButtons.Add(new ButtonHighlightPair
            {
                key = filter.ToString(),
                bg = btn.GetComponent<Image>(),
                outline = btn.GetComponent<Outline>(),
                baseColor = baseCol
            });
        }

        private void AddViewModeButton(Transform parent, string key, string label, Vector2 pos, Vector2 size, GalleryViewMode mode)
        {
            Color baseCol = new Color(0.10f, 0.09f, 0.14f, 0.96f);
            var btn = GameBootstrapper.CreateBeveledButton(parent, $"BtnViewMode_{key}", label,
                baseCol, new Color(0.94f, 0.88f, 0.74f), pos, size, 11,
                () =>
                {
                    SoundManager.Instance?.PlayUiClick();
                    currentViewMode = mode;
                    ApplyFiltersAndRefresh(0);
                });
            ApplyFantasyChipStyle(btn, 11);
            viewModeButtons.Add(new ButtonHighlightPair
            {
                key = mode.ToString(),
                bg = btn.GetComponent<Image>(),
                outline = btn.GetComponent<Outline>(),
                baseColor = baseCol
            });
        }

        private void AddElementFilterButton(Transform parent, string elemKey, string label, Vector2 pos, Vector2 size)
        {
            Color baseCol = elemKey == "All"
                ? new Color(0.10f, 0.09f, 0.13f, 0.96f)
                : Color.Lerp(new Color(0.07f, 0.06f, 0.09f, 0.96f), MonsterArtLoader.GetElementColor(elemKey), 0.28f);

            var btn = GameBootstrapper.CreateBeveledButton(parent, $"BtnElem_{elemKey}", label,
                baseCol, new Color(0.94f, 0.88f, 0.74f), pos, size, 11,
                () =>
                {
                    SoundManager.Instance?.PlayUiClick();
                    currentElementFilter = elemKey;
                    ApplyFiltersAndRefresh(0);
                });
            ApplyFantasyChipStyle(btn, 11);
            elementButtons.Add(new ButtonHighlightPair
            {
                key = elemKey,
                bg = btn.GetComponent<Image>(),
                outline = btn.GetComponent<Outline>(),
                baseColor = baseCol
            });
        }

        private void AddTribeFilterButton(Transform parent, string tribeKey, string label, Vector2 pos, Vector2 size)
        {
            Color baseCol = new Color(0.09f, 0.08f, 0.12f, 0.96f);
            var btn = GameBootstrapper.CreateBeveledButton(parent, $"BtnTribe_{tribeKey}", label,
                baseCol, new Color(0.94f, 0.88f, 0.74f), pos, size, 11,
                () =>
                {
                    SoundManager.Instance?.PlayUiClick();
                    currentTribeFilter = tribeKey;
                    ApplyFiltersAndRefresh(0);
                });
            ApplyFantasyChipStyle(btn, 11);
            tribeButtons.Add(new ButtonHighlightPair
            {
                key = tribeKey,
                bg = btn.GetComponent<Image>(),
                outline = btn.GetComponent<Outline>(),
                baseColor = baseCol
            });
        }

        private void AddTierFilterButton(Transform parent, int tierNum, string label, Vector2 pos, Vector2 size)
        {
            Color baseCol = new Color(0.09f, 0.08f, 0.12f, 0.96f);
            var btn = GameBootstrapper.CreateBeveledButton(parent, $"BtnTier_{tierNum}", label,
                baseCol, new Color(0.94f, 0.88f, 0.74f), pos, size, 11,
                () =>
                {
                    SoundManager.Instance?.PlayUiClick();
                    currentTierFilter = tierNum;
                    ApplyFiltersAndRefresh(0);
                });
            ApplyFantasyChipStyle(btn, 11);
            tierButtons.Add(new ButtonHighlightPair
            {
                key = tierNum.ToString(),
                bg = btn.GetComponent<Image>(),
                outline = btn.GetComponent<Outline>(),
                baseColor = baseCol
            });
        }

        private void UpdateFilterButtonHighlights()
        {
            HighlightGroup(typeButtons, currentTypeFilter.ToString());
            HighlightGroup(statusButtons, currentStatusFilter.ToString());
            HighlightGroup(viewModeButtons, currentViewMode.ToString());
            HighlightGroup(elementButtons, currentElementFilter);
            HighlightGroup(tribeButtons, currentTribeFilter);
            HighlightGroup(tierButtons, currentTierFilter.ToString());
        }

        private void HighlightGroup(List<ButtonHighlightPair> list, string activeKey)
        {
            foreach (var item in list)
            {
                bool active = string.Equals(item.key, activeKey, StringComparison.OrdinalIgnoreCase);
                if (item.bg != null)
                {
                    item.bg.color = active
                        ? Color.Lerp(item.baseColor, new Color(0.56f, 0.42f, 0.16f, 1f), 0.65f)
                        : item.baseColor;
                }
                if (item.outline != null)
                {
                    item.outline.effectColor = active
                        ? new Color(0.99f, 0.86f, 0.48f, 1f)
                        : new Color(0.54f, 0.44f, 0.24f, 0.48f);
                }
            }
        }

        private class MainMenuBackdropFader : MonoBehaviour
        {
            private RawImage[] layers;
            private CanvasGroup[] groups;
            private float[] breathAges;
            private float holdDuration = 10.0f;
            private float fadeDuration = 4.5f;

            private int currentIdx = 0;
            private int nextIdx = 1;
            private float timer = 0f;
            private bool fading = false;

            private void Awake()
            {
                QualitySettings.vSyncCount = 1;
                Application.targetFrameRate = 60;
            }

            public void Initialize(RawImage[] slideLayers, CanvasGroup[] slideGroups, float holdSeconds = 10.0f, float fadeSeconds = 4.5f)
            {
                layers = slideLayers;
                groups = slideGroups;
                holdDuration = Mathf.Max(3f, holdSeconds);
                fadeDuration = Mathf.Max(1.0f, fadeSeconds);
                currentIdx = 0;
                nextIdx = (layers != null && layers.Length > 1) ? 1 : 0;
                timer = 0f;
                fading = false;

                if (layers != null)
                {
                    breathAges = new float[layers.Length];
                    for (int i = 0; i < layers.Length; i++)
                    {
                        if (groups != null && i < groups.Length && groups[i] != null)
                            groups[i].alpha = (i == 0) ? 1f : 0f;
                        if (layers[i] != null)
                            layers[i].uvRect = new Rect(0f, 0f, 1f, 1f);
                    }
                }
            }

            private void Update()
            {
                if (layers == null || groups == null || layers.Length < 2) return;
                float dt = Mathf.Min(Time.unscaledDeltaTime, 0.033f);
                timer += dt;

                float totalSpan = holdDuration + fadeDuration * 2f;

                breathAges[currentIdx] += dt;
                ApplyUvZoom(currentIdx, totalSpan);

                if (!fading)
                {
                    if (timer >= holdDuration)
                    {
                        fading = true;
                        timer = 0f;
                        nextIdx = (currentIdx + 1) % layers.Length;
                        breathAges[nextIdx] = 0f;
                        layers[nextIdx].uvRect = new Rect(0f, 0f, 1f, 1f);
                        groups[nextIdx].alpha = (nextIdx < currentIdx) ? 1f : 0f;
                    }
                }
                else
                {
                    breathAges[nextIdx] += dt;
                    ApplyUvZoom(nextIdx, totalSpan);

                    float t = Mathf.Clamp01(timer / fadeDuration);
                    float smooth = t * t * t * (t * (t * 6f - 15f) + 10f);

                    if (nextIdx > currentIdx)
                    {
                        groups[currentIdx].alpha = 1f;
                        groups[nextIdx].alpha = smooth;
                    }
                    else
                    {
                        groups[nextIdx].alpha = 1f;
                        groups[currentIdx].alpha = 1f - smooth;
                    }

                    if (t >= 1f)
                    {
                        groups[currentIdx].alpha = 0f;
                        layers[currentIdx].uvRect = new Rect(0f, 0f, 1f, 1f);
                        breathAges[currentIdx] = 0f;
                        groups[nextIdx].alpha = 1f;
                        currentIdx = nextIdx;
                        fading = false;
                        timer = 0f;
                    }
                }
            }

            private void ApplyUvZoom(int idx, float totalSpan)
            {
                if (layers[idx] == null) return;
                float u = Mathf.Clamp01(breathAges[idx] / Mathf.Max(1f, totalSpan));
                // Ultra-smooth bilinear GPU UV zoom (zero RectTransform layout rebuild!)
                float ease = 0.5f - 0.5f * Mathf.Cos(u * Mathf.PI);
                float inset = 0.018f * ease;
                float span = 1f - 2f * inset;
                layers[idx].uvRect = new Rect(inset, inset, span, span);
            }
        }
    }
}
