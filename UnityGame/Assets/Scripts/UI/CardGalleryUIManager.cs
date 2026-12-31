using System;
using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;
using UnityEngine.EventSystems;
using MonsterCardGame.Audio;
using MonsterCardGame.Core;

namespace MonsterCardGame.UI
{
    /// <summary>
    /// Modern AAA Dark-Fantasy Main Menu Hub ("Polished Black Marble & Matte Moon-Silver").
    /// Legacy procedural Collection, Deck Builder, Model Picker, and 12-button vertical menu have been cleanly removed.
    /// Features:
    ///   - Full-width Top Navigation Bar: HOME | TOURNAMENTS | COLLECTION | STORE + Profile / Codex / Settings / Quit (PC only)
    ///   - Open Dramatic Sanctuary Showcase
    ///   - Bottom-Right Active Deck Bar + Hero PLAY Button -> opens Structured Play Mode Selector
    ///     (SOLO vs AI: Random AI Duel [ACTIVE], Campaign [Disabled], Bot League [Disabled] |
    ///      CASUAL: Solo / Multiplayer [Disabled] | RANKED: Solo / Multiplayer [Disabled])
    ///   - Clean Marble Settings Modal & Dev Lab (Card Simulator / AI Coach Replay)
    /// </summary>
    public class CardGalleryUIManager : MonoBehaviour
    {
        public static CardGalleryUIManager Instance { get; private set; }

        private GameObject battleScreenRoot;
        private GameObject mainMenuOverlay;
        private GameObject playModesModal;
        private GameObject settingsModal;
        private GameObject languagePickerModal;
        private readonly List<(LanguageDefinition def, Image bg, Text lbl)> languagePickerItems = new List<(LanguageDefinition, Image, Text)>();
        private GameObject devLabModal;
        private Image transitionCurtainImage;
        private Coroutine transitionCoroutine;
        private bool isTransitioning = false;

        public bool IsAnyOverlayActive =>
            mainMenuOverlay != null && mainMenuOverlay.activeInHierarchy;

        private Text playBtnLabelText;
        private Text randomDuelBtnLabelText;
        private Text activeDeckLabelText;
        private Text quickAiDuelLabelText;
        private Text quickCampaignLabelText;
        private Text quickRankedLabelText;

        private readonly List<(Text txt, string key, bool preferFantasy)> localizedTexts = new List<(Text, string, bool)>();
        private Action refreshSettingsLocalizationHook;
        private bool pendingFreshMatch = false;
        private bool cliRandomDuelHandled = false;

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
            RefreshPlayButtonLabels();
        }

        private void Awake()
        {
            Instance = this;
        }

        private void Start()
        {
            if (GameManager.Instance == null || !GameManager.Instance.deferAutoInit)
            {
                HandleCliRandomDuelIfNeeded();
            }
        }

        public void RefreshAfterBootLoading()
        {
            RefreshPlayButtonLabels();
            HandleCliRandomDuelIfNeeded();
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

            mgr.BuildMainMenuOverlay(rootObj.transform);
            mgr.EnsureTransitionCurtain();
            mgr.ShowMainMenu();
            return mgr;
        }

        public void ShowMainMenu()
        {
            if (transitionCoroutine != null)
            {
                StopCoroutine(transitionCoroutine);
                transitionCoroutine = null;
            }
            isTransitioning = false;
            if (transitionCurtainImage != null)
            {
                var c = transitionCurtainImage.color;
                c.a = 0f;
                transitionCurtainImage.color = c;
                transitionCurtainImage.raycastTarget = false;
                transitionCurtainImage.gameObject.SetActive(false);
            }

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

            if (battleScreenRoot != null) battleScreenRoot.SetActive(false);

            transform.SetAsLastSibling();
            if (playModesModal != null) playModesModal.SetActive(false);
            if (settingsModal != null) settingsModal.SetActive(false);
            if (languagePickerModal != null) languagePickerModal.SetActive(false);
            if (devLabModal != null) devLabModal.SetActive(false);

            if (mainMenuOverlay != null)
            {
                mainMenuOverlay.SetActive(true);
                mainMenuOverlay.transform.SetAsLastSibling();
            }

            RefreshPlayButtonLabels();
            SoundManager.Instance?.PlayMainMenuBgm(1.6f);

            var gm = GameManager.Instance;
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
                var cliArgs = Environment.GetCommandLineArgs();
                for (int i = 0; i < cliArgs.Length; i++)
                {
                    if (string.Equals(cliArgs[i], "--random-duel", StringComparison.OrdinalIgnoreCase))
                    {
                        if (gm != null)
                        {
                            gm.ConfigureRandomDeckDuel();
                            pendingFreshMatch = true;
                        }
                        StartOrResumeMatchImmediate();
                        break;
                    }
                }
            }
            catch { }
        }

        private void EnsureTransitionCurtain()
        {
            if (transitionCurtainImage != null) return;
            var obj = new GameObject("TransitionFadeCurtain", typeof(RectTransform), typeof(Canvas), typeof(GraphicRaycaster), typeof(Image));
            obj.transform.SetParent(transform, false);
            var rt = obj.GetComponent<RectTransform>();
            rt.anchorMin = Vector2.zero;
            rt.anchorMax = Vector2.one;
            rt.offsetMin = Vector2.zero;
            rt.offsetMax = Vector2.zero;

            var canvas = obj.GetComponent<Canvas>();
            canvas.overrideSorting = true;
            canvas.sortingOrder = 32000;

            transitionCurtainImage = obj.GetComponent<Image>();
            transitionCurtainImage.color = new Color(0.015f, 0.018f, 0.032f, 0f);
            transitionCurtainImage.raycastTarget = false;
            obj.SetActive(false);
        }

        private void BeginBattleTransition(Action switchAction, float bgmFadeSeconds = 0.65f)
        {
            if (isTransitioning) return;
            EnsureTransitionCurtain();
            if (transitionCoroutine != null) StopCoroutine(transitionCoroutine);
            transitionCoroutine = StartCoroutine(TransitionToBattleRoutine(switchAction, bgmFadeSeconds));
        }

        private IEnumerator TransitionToBattleRoutine(Action switchAction, float bgmFadeSeconds)
        {
            isTransitioning = true;
            var obj = transitionCurtainImage.gameObject;
            obj.SetActive(true);
            transitionCurtainImage.raycastTarget = true;

            Color baseCol = new Color(0.015f, 0.018f, 0.032f, 0f);
            transitionCurtainImage.color = baseCol;

            SoundManager.Instance?.StopBGM(Mathf.Min(bgmFadeSeconds, 0.45f));

            // Phase 1: Crisp smooth unscaled fade out to deep obsidian black (0.22s)
            const float fadeOutDur = 0.22f;
            float t = 0f;
            while (t < fadeOutDur)
            {
                t += Time.unscaledDeltaTime;
                float u = Mathf.Clamp01(t / fadeOutDur);
                float eased = u * u * (3f - 2f * u);
                baseCol.a = eased;
                transitionCurtainImage.color = baseCol;
                yield return null;
            }
            baseCol.a = 1f;
            transitionCurtainImage.color = baseCol;

            // Switch cleanly behind opaque black veil
            switchAction?.Invoke();

            // Brief single frame + 0.06s settle behind curtain to prevent any flicker
            yield return null;
            float hold = 0f;
            const float holdDur = 0.06f;
            while (hold < holdDur)
            {
                hold += Time.unscaledDeltaTime;
                yield return null;
            }

            // Phase 2: Crisp smooth unscaled fade in to reveal the live battlefield (0.30s)
            const float fadeInDur = 0.30f;
            t = 0f;
            while (t < fadeInDur)
            {
                t += Time.unscaledDeltaTime;
                float u = Mathf.Clamp01(t / fadeInDur);
                float eased = u * u * (3f - 2f * u);
                baseCol.a = 1f - eased;
                transitionCurtainImage.color = baseCol;
                yield return null;
            }
            baseCol.a = 0f;
            transitionCurtainImage.color = baseCol;
            transitionCurtainImage.raycastTarget = false;
            obj.SetActive(false);

            isTransitioning = false;
            transitionCoroutine = null;
        }

        public void StartOrResumeMatch()
        {
            BeginBattleTransition(StartOrResumeMatchImmediate, 0.80f);
        }

        private void StartOrResumeMatchImmediate()
        {
            Time.timeScale = 1f;
            CardSimulatorManager.Instance?.ExitSimulatorUI();
            AICoachReplayManager.Instance?.ExitCoachReplayUI();

            if (playModesModal != null) playModesModal.SetActive(false);
            if (settingsModal != null) settingsModal.SetActive(false);
            if (languagePickerModal != null) languagePickerModal.SetActive(false);
            if (devLabModal != null) devLabModal.SetActive(false);
            if (mainMenuOverlay != null) mainMenuOverlay.SetActive(false);

            if (battleScreenRoot != null) battleScreenRoot.SetActive(true);

            var ui = BattleUIManager.Instance;
            if (ui != null) ui.EnsureAtmosphereEngine();

            bool justStartedOrRestarted = false;
            var gm = GameManager.Instance;
            if (gm != null)
            {
                if (gm.isSimulatorMode || gm.isCoachReplayMode)
                {
                    if (gm.isSimulatorMode) gm.ExitSimulatorMode();
                    if (gm.isCoachReplayMode) gm.ExitCoachReplayMode();
                    pendingFreshMatch = false;
                    gm.StartGame();
                    justStartedOrRestarted = true;
                }
                else if (gm.humanPlayer == null || gm.aiPlayer == null)
                {
                    pendingFreshMatch = false;
                    gm.StartGame();
                    justStartedOrRestarted = true;
                }
                else if (!gm.isMatchStarted || gm.currentPhase == GamePhase.GameOver ||
                         !gm.humanPlayer.IsAlive || !gm.aiPlayer.IsAlive || pendingFreshMatch)
                {
                    pendingFreshMatch = false;
                    gm.RestartGame();
                    justStartedOrRestarted = true;
                }
            }

            if (ui != null)
            {
                ui.StartBattleArenaVisuals(syncAllUi: !justStartedOrRestarted);
            }

            // When resuming an existing live match, StartGame/RestartGame was skipped — restart Battle BGM cleanly
            if (!justStartedOrRestarted && gm != null && gm.humanPlayer != null && gm.aiPlayer != null)
            {
                SoundManager.Instance?.ResumeBattleBgm(
                    gm.humanPlayer.currentHp, gm.humanPlayer.maxHp,
                    gm.aiPlayer.currentHp, gm.aiPlayer.maxHp,
                    gm.currentTurn, 1.4f);
            }
        }

        public void OpenCardSimulator()
        {
            BeginBattleTransition(OpenCardSimulatorImmediate, 0.60f);
        }

        private void OpenCardSimulatorImmediate()
        {
            Time.timeScale = 1f;
            AICoachReplayManager.Instance?.ExitCoachReplayUI();
            if (GameManager.Instance != null && GameManager.Instance.isCoachReplayMode)
            {
                GameManager.Instance.ExitCoachReplayMode();
            }

            if (playModesModal != null) playModesModal.SetActive(false);
            if (settingsModal != null) settingsModal.SetActive(false);
            if (languagePickerModal != null) languagePickerModal.SetActive(false);
            if (devLabModal != null) devLabModal.SetActive(false);
            if (mainMenuOverlay != null) mainMenuOverlay.SetActive(false);
            if (battleScreenRoot != null) battleScreenRoot.SetActive(true);

            var ui = BattleUIManager.Instance;
            if (ui != null) ui.EnsureAtmosphereEngine();

            var sim = CardSimulatorManager.Instance;
            if (sim == null && battleScreenRoot != null)
            {
                sim = CardSimulatorManager.AttachToBattleScreen(battleScreenRoot.transform, ui);
            }

            var gm = GameManager.Instance;
            if (gm != null) gm.StartSimulatorMode();
            if (sim != null) sim.EnterSimulator();
            if (ui != null) ui.StartBattleArenaVisuals(syncAllUi: true);
        }

        public void OpenAICoachReplay()
        {
            BeginBattleTransition(OpenAICoachReplayImmediate, 0.60f);
        }

        private void OpenAICoachReplayImmediate()
        {
            Time.timeScale = 1f;
            CardSimulatorManager.Instance?.ExitSimulatorUI();
            if (GameManager.Instance != null && GameManager.Instance.isSimulatorMode)
            {
                GameManager.Instance.ExitSimulatorMode();
            }

            if (playModesModal != null) playModesModal.SetActive(false);
            if (settingsModal != null) settingsModal.SetActive(false);
            if (languagePickerModal != null) languagePickerModal.SetActive(false);
            if (devLabModal != null) devLabModal.SetActive(false);
            if (mainMenuOverlay != null) mainMenuOverlay.SetActive(false);
            if (battleScreenRoot != null) battleScreenRoot.SetActive(true);

            var ui = BattleUIManager.Instance;
            if (ui != null) ui.EnsureAtmosphereEngine();

            var coach = AICoachReplayManager.Instance;
            if (coach == null && battleScreenRoot != null)
            {
                coach = AICoachReplayManager.AttachToBattleScreen(battleScreenRoot.transform, ui);
            }

            if (coach != null) coach.EnterCoachReplay(loadFeaturedIfAvailable: true);
            if (ui != null) ui.StartBattleArenaVisuals(syncAllUi: true);
        }

        private bool CanResumeLiveMatch()
        {
            var gm = GameManager.Instance;
            return gm != null
                && gm.isMatchStarted
                && !pendingFreshMatch
                && gm.currentPhase != GamePhase.GameOver
                && gm.humanPlayer != null && gm.humanPlayer.IsAlive
                && gm.aiPlayer != null && gm.aiPlayer.IsAlive;
        }

        private void RefreshPlayButtonLabels()
        {
            bool canResume = CanResumeLiveMatch();
            if (playBtnLabelText != null)
            {
                string key = canResume ? "RESUME_DUEL" : "PLAY";
                LocalizationManager.ApplyToText(playBtnLabelText, key, canResume ? "RESUME" : "PLAY", true);
            }
            if (randomDuelBtnLabelText != null)
            {
                string key = canResume ? "RESUME_AI_DUEL" : "RANDOM_AI_DUEL";
                LocalizationManager.ApplyToText(randomDuelBtnLabelText, key, canResume ? "RESUME AI DUEL" : "RANDOM AI DUEL", true);
                randomDuelBtnLabelText.fontStyle = FontStyle.Normal;
            }
            if (activeDeckLabelText != null)
            {
                LocalizationManager.ApplyToText(activeDeckLabelText, "ACTIVE_DECK_RANDOM", "ACTIVE DECK: RANDOM DECK", false);
                activeDeckLabelText.fontStyle = LocalizationManager.RecommendedBoldStyle;
            }
            if (quickAiDuelLabelText != null)
            {
                string key = canResume ? "RESUME_DUEL" : "AI_DUEL";
                LocalizationManager.ApplyToText(quickAiDuelLabelText, key, canResume ? "RESUME DUEL" : "AI DUEL", true);
                quickAiDuelLabelText.fontStyle = FontStyle.Normal;
            }
            if (quickCampaignLabelText != null)
            {
                LocalizationManager.ApplyToText(quickCampaignLabelText, "CAMPAIGN", "CAMPAIGN", true);
                quickCampaignLabelText.fontStyle = FontStyle.Normal;
            }
            if (quickRankedLabelText != null)
            {
                LocalizationManager.ApplyToText(quickRankedLabelText, "RANKED", "RANKED", true);
                quickRankedLabelText.fontStyle = FontStyle.Normal;
            }
        }

        private static void AttachUiHoverSfx(GameObject go)
        {
            if (go == null) return;
            var trigger = go.GetComponent<EventTrigger>() ?? go.AddComponent<EventTrigger>();
            var entry = new EventTrigger.Entry { eventID = EventTriggerType.PointerEnter };
            entry.callback.AddListener(_ => SoundManager.Instance?.PlayUiHover());
            trigger.triggers.Add(entry);
        }

        private void BuildMainMenuOverlay(Transform parent)
        {
            mainMenuOverlay = GameBootstrapper.CreatePanel(parent, "MainMenuOverlay", new Color(0.015f, 0.018f, 0.028f, 1f),
                Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero);

            bool isMobile = UILayoutProfile.IsMobile;

            if (isMobile)
            {
                BuildMobileMainMenuOverlay();
                return;
            }

            // =========================================================================
            // 1. FULL-BLEED OBSIDIAN MARBLE HALL BACKGROUND (User-Approved Marble Sanctuary)
            // =========================================================================
            Texture2D bgTex = MarbleUITheme.GetTexture(MarbleUITheme.MainMenuBgWide)
                           ?? Resources.Load<Texture2D>("UI/main_menu_bg");
            if (bgTex != null)
            {
                var bgGo = new GameObject("MainMenuBackdrop", typeof(RectTransform), typeof(RawImage), typeof(AspectRatioFitter));
                bgGo.transform.SetParent(mainMenuOverlay.transform, false);
                var bgRt = bgGo.GetComponent<RectTransform>();
                bgRt.anchorMin = Vector2.zero;
                bgRt.anchorMax = Vector2.one;
                bgRt.offsetMin = Vector2.zero;
                bgRt.offsetMax = Vector2.zero;
                var fitter = bgGo.GetComponent<AspectRatioFitter>();
                fitter.aspectMode = AspectRatioFitter.AspectMode.EnvelopeParent;
                fitter.aspectRatio = (float)bgTex.width / Mathf.Max(1, bgTex.height);
                var bgImg = bgGo.GetComponent<RawImage>();
                bgImg.texture = bgTex;
                bgImg.color = new Color(0.95f, 0.96f, 0.98f, 1f);
                bgImg.raycastTarget = false;
            }

            // Subtle dark vignette at top & bottom for effortless contrast
            var topShade = GameBootstrapper.CreatePanel(mainMenuOverlay.transform, "TopAtmosphereShade",
                new Color(0.01f, 0.014f, 0.024f, 0.42f),
                new Vector2(0f, 0.88f), Vector2.one, Vector2.zero, Vector2.zero);
            topShade.GetComponent<Image>().raycastTarget = false;

            var botShade = GameBootstrapper.CreatePanel(mainMenuOverlay.transform, "BottomAtmosphereShade",
                new Color(0.01f, 0.014f, 0.024f, 0.48f),
                Vector2.zero, new Vector2(1f, 0.18f), Vector2.zero, Vector2.zero);
            botShade.GetComponent<Image>().raycastTarget = false;

            // =========================================================================
            // 2. FULL-WIDTH TOP NAVIGATION BAR (49 — pc_top_nav_bar.png 2720x180, exact 15.11:1 -> 1920x127 = 0.1176 height!)
            // =========================================================================
            var topBarObj = new GameObject("TopNavigationBar", typeof(RectTransform), typeof(Image));
            topBarObj.transform.SetParent(mainMenuOverlay.transform, false);
            var topBarRt = topBarObj.GetComponent<RectTransform>();
            topBarRt.anchorMin = new Vector2(0f, 0.8824f);
            topBarRt.anchorMax = Vector2.one;
            topBarRt.offsetMin = Vector2.zero;
            topBarRt.offsetMax = Vector2.zero;
            var topBarImg = topBarObj.GetComponent<Image>();
            topBarImg.raycastTarget = true;
            if (MarbleUITheme.ApplySprite(topBarImg, MarbleUITheme.PcTopNavBar, true))
            {
                topBarImg.type = Image.Type.Simple;
                topBarImg.preserveAspect = true;
            }
            else if (MarbleUITheme.ApplySprite(topBarImg, MarbleUITheme.HandTrayFrame, false))
            {
                topBarImg.type = Image.Type.Simple;
                topBarImg.preserveAspect = false;
            }
            else
            {
                topBarImg.color = new Color(0.04f, 0.045f, 0.06f, 0.94f);
            }

            // Far-Left: Frameless Veil & Star Game Logo + Mini Wordmark (STRICTLY 0% STRETCH via AspectRatioFitter.FitInParent!)
            var iconTex = MarbleUITheme.GetTexture(MarbleUITheme.LogoVeilStarOnly)
                       ?? Resources.Load<Texture2D>("UI/deck_of_veils_icon");
            if (iconTex != null)
            {
                var iconBox = new GameObject("TopBarGameIconBox", typeof(RectTransform));
                iconBox.transform.SetParent(topBarObj.transform, false);
                var ibRt = iconBox.GetComponent<RectTransform>();
                ibRt.anchorMin = new Vector2(0.032f, 0.14f);
                ibRt.anchorMax = new Vector2(0.068f, 0.86f);
                ibRt.offsetMin = Vector2.zero;
                ibRt.offsetMax = Vector2.zero;

                var iconObj = new GameObject("TopBarGameIcon", typeof(RectTransform), typeof(RawImage), typeof(AspectRatioFitter));
                iconObj.transform.SetParent(iconBox.transform, false);
                var iRt = iconObj.GetComponent<RectTransform>();
                iRt.anchorMin = Vector2.zero;
                iRt.anchorMax = Vector2.one;
                iRt.offsetMin = Vector2.zero;
                iRt.offsetMax = Vector2.zero;
                var iFit = iconObj.GetComponent<AspectRatioFitter>();
                iFit.aspectMode = AspectRatioFitter.AspectMode.FitInParent;
                iFit.aspectRatio = (float)iconTex.width / Mathf.Max(1, iconTex.height);
                var iImg = iconObj.GetComponent<RawImage>();
                iImg.texture = iconTex;
                iImg.raycastTarget = false;
            }

            var wordmarkTex = Resources.Load<Texture2D>("UI/deck_of_veils_wordmark");
            if (wordmarkTex != null)
            {
                var mlBox = new GameObject("TopBarWordmarkBox", typeof(RectTransform));
                mlBox.transform.SetParent(topBarObj.transform, false);
                var mlbRt = mlBox.GetComponent<RectTransform>();
                mlbRt.anchorMin = new Vector2(0.072f, 0.22f);
                mlbRt.anchorMax = new Vector2(0.232f, 0.78f);
                mlbRt.offsetMin = Vector2.zero;
                mlbRt.offsetMax = Vector2.zero;

                var miniLogo = new GameObject("TopBarWordmark", typeof(RectTransform), typeof(RawImage), typeof(AspectRatioFitter));
                miniLogo.transform.SetParent(mlBox.transform, false);
                var mlRt = miniLogo.GetComponent<RectTransform>();
                mlRt.anchorMin = Vector2.zero;
                mlRt.anchorMax = Vector2.one;
                mlRt.offsetMin = Vector2.zero;
                mlRt.offsetMax = Vector2.zero;
                var mlFit = miniLogo.GetComponent<AspectRatioFitter>();
                mlFit.aspectMode = AspectRatioFitter.AspectMode.FitInParent;
                mlFit.aspectRatio = (float)wordmarkTex.width / Mathf.Max(1, wordmarkTex.height);
                var mlImg = miniLogo.GetComponent<RawImage>();
                mlImg.texture = wordmarkTex;
                mlImg.raycastTarget = false;
                MonsterCardGame.UI.VFX.WordmarkLivingVFX.Attach(miniLogo, isMini: true);
            }

            // Center 4 Pillars: HOME | TOURNAMENTS | COLLECTION | STORE (Red dot marks unfinished inner UI!)
            BuildTopNavTab(topBarObj.transform, "TabHome", "HOME", "HOME", new Vector2(0.28f, 0.40f), isActive: true, onClick: null, showTodoDot: false);
            BuildTopNavTab(topBarObj.transform, "TabTournaments", "TOURNAMENTS", "TOURNAMENTS", new Vector2(0.40f, 0.54f), isActive: false, onClick: null, showTodoDot: true);
            BuildTopNavTab(topBarObj.transform, "TabCollection", "COLLECTION", "COLLECTION", new Vector2(0.54f, 0.67f), isActive: false, onClick: null, showTodoDot: true);
            BuildTopNavTab(topBarObj.transform, "TabStore", "STORE", "STORE", new Vector2(0.67f, 0.77f), isActive: false, onClick: null, showTodoDot: true);

            // Right Utility Icons: Diamond Profile + Codex + Settings + Quit (PC Only)
            BuildTopBarProfileDiamond(topBarObj.transform, isMobile ? 0.835f : 0.815f, showTodoDot: true);

            BuildTopBarSealIcon(topBarObj.transform, "BtnTopCodex", MarbleUITheme.SealChronicle,
                isMobile ? 0.895f : 0.870f, () => { /* Codex — future AAA screen */ }, false, showTodoDot: true);

            BuildTopBarSealIcon(topBarObj.transform, "BtnTopSettings", MarbleUITheme.SealSettings,
                isMobile ? 0.955f : 0.918f, () =>
                {
                    if (settingsModal != null)
                    {
                        refreshSettingsLocalizationHook?.Invoke();
                        settingsModal.SetActive(true);
                        settingsModal.transform.SetAsLastSibling();
                    }
                }, false, showTodoDot: false);

            if (!isMobile)
            {
                BuildTopBarSealIcon(topBarObj.transform, "BtnTopQuit", MarbleUITheme.SealClose,
                    0.966f, () => Application.Quit(), true, showTodoDot: false);
            }

            // =========================================================================
            // 3. DEAD-CENTER SANCTUARY WORDMARK BELOW ECLIPSE (STRICTLY 0% STRETCH!)
            // =========================================================================
            if (wordmarkTex != null)
            {
                var htBox = new GameObject("HeroWordmarkBox", typeof(RectTransform));
                htBox.transform.SetParent(mainMenuOverlay.transform, false);
                var htbRt = htBox.GetComponent<RectTransform>();
                htbRt.anchorMin = new Vector2(0.265f, 0.535f);
                htbRt.anchorMax = new Vector2(0.735f, 0.680f);
                htbRt.offsetMin = Vector2.zero;
                htbRt.offsetMax = Vector2.zero;

                var heroTitle = new GameObject("HeroWordmark", typeof(RectTransform), typeof(RawImage), typeof(AspectRatioFitter));
                heroTitle.transform.SetParent(htBox.transform, false);
                var htRt = heroTitle.GetComponent<RectTransform>();
                htRt.anchorMin = Vector2.zero;
                htRt.anchorMax = Vector2.one;
                htRt.offsetMin = Vector2.zero;
                htRt.offsetMax = Vector2.zero;
                var htFit = heroTitle.GetComponent<AspectRatioFitter>();
                htFit.aspectMode = AspectRatioFitter.AspectMode.FitInParent;
                htFit.aspectRatio = (float)wordmarkTex.width / Mathf.Max(1, wordmarkTex.height);
                var htImg = heroTitle.GetComponent<RawImage>();
                htImg.texture = wordmarkTex;
                htImg.raycastTarget = false;
                MonsterCardGame.UI.VFX.WordmarkLivingVFX.Attach(heroTitle, isMini: false);
            }

            // =========================================================================
            // 4. BOTTOM-RIGHT PRIMARY ACTION ZONE: ACTIVE DECK BAR (51 — 5.97:1) + HERO PLAY BUTTON (48 — 5.09:1)
            // =========================================================================
            var deckBarObj = new GameObject("ActiveDeckBar", typeof(RectTransform), typeof(Image), typeof(Button));
            deckBarObj.transform.SetParent(mainMenuOverlay.transform, false);
            var dbRt = deckBarObj.GetComponent<RectTransform>();
            dbRt.anchorMin = new Vector2(0.545f, 0.060f);
            dbRt.anchorMax = new Vector2(0.768f, 0.126f);
            dbRt.offsetMin = Vector2.zero;
            dbRt.offsetMax = Vector2.zero;
            var dbImg = deckBarObj.GetComponent<Image>();
            dbImg.raycastTarget = true;
            var dbBtn = deckBarObj.GetComponent<Button>();
            dbBtn.targetGraphic = dbImg;
            dbBtn.onClick.AddListener(() =>
            {
                ProLeague60DeckPicker.Open(mainMenuOverlay.transform, (pickedLabel) =>
                {
                    if (activeDeckLabelText != null)
                        activeDeckLabelText.text = $"ACTIVE: {pickedLabel}";
                    pendingFreshMatch = true;
                    StartOrResumeMatch();
                });
            });
            if (MarbleUITheme.ApplySprite(dbImg, MarbleUITheme.PcActiveDeckBar, true))
            {
                dbImg.type = Image.Type.Simple;
                dbImg.preserveAspect = true;
            }
            else if (MarbleUITheme.ApplySprite(dbImg, MarbleUITheme.MenuBtnSlim, true))
            {
                dbImg.type = Image.Type.Simple;
                dbImg.preserveAspect = true;
            }
            else
            {
                dbImg.color = new Color(0.05f, 0.06f, 0.09f, 0.92f);
            }

            var deckIconObj = new GameObject("ActiveDeckIcon", typeof(RectTransform), typeof(Image));
            deckIconObj.transform.SetParent(deckBarObj.transform, false);
            var diRt = deckIconObj.GetComponent<RectTransform>();
            diRt.anchorMin = new Vector2(0.048f, 0.17f);
            diRt.anchorMax = new Vector2(0.190f, 0.83f);
            diRt.offsetMin = Vector2.zero;
            diRt.offsetMax = Vector2.zero;
            var diImg = deckIconObj.GetComponent<Image>();
            diImg.raycastTarget = false;
            if (MarbleUITheme.ApplySprite(diImg, MarbleUITheme.IconActiveDeckVeil, true) ||
                MarbleUITheme.ApplySprite(diImg, MarbleUITheme.IconActiveDeck, true))
            {
                diImg.type = Image.Type.Simple;
                diImg.preserveAspect = true;
            }
            else
            {
                deckIconObj.SetActive(false);
            }

            activeDeckLabelText = GameBootstrapper.CreateText(deckBarObj.transform, "ActiveDeckLabel",
                "ACTIVE DECK: RANDOM DECK", 15,
                new Color(0.90f, 0.93f, 0.97f), TextAnchor.MiddleCenter, Vector2.zero, Vector2.zero);
            var adRt = activeDeckLabelText.rectTransform;
            adRt.anchorMin = new Vector2(0.205f, 0.12f);
            adRt.anchorMax = new Vector2(0.94f, 0.88f);
            adRt.offsetMin = Vector2.zero;
            adRt.offsetMax = Vector2.zero;
            activeDeckLabelText.resizeTextForBestFit = true;
            activeDeckLabelText.resizeTextMinSize = 11;
            activeDeckLabelText.resizeTextMaxSize = 16;
            activeDeckLabelText.raycastTarget = false;
            GameBootstrapper.AddTextShadow(activeDeckLabelText);

            // Giant Hero PLAY Button (48 — opens Structured Play Mode Selector!)
            var playBtn = GameBootstrapper.CreateMenuPlaqueButton(mainMenuOverlay.transform, "BtnHeroPlay", "PLAY",
                Vector2.zero, new Vector2(360f, 71f), 30, true,
                () =>
                {
                    RefreshPlayButtonLabels();
                    if (playModesModal != null)
                    {
                        playModesModal.SetActive(true);
                        playModesModal.transform.SetAsLastSibling();
                    }
                });
            var pbRt = playBtn.GetComponent<RectTransform>();
            pbRt.anchorMin = new Vector2(0.774f, 0.046f);
            pbRt.anchorMax = new Vector2(0.972f, 0.142f);
            pbRt.offsetMin = Vector2.zero;
            pbRt.offsetMax = Vector2.zero;
            playBtnLabelText = playBtn.GetComponentInChildren<Text>();
            RegisterLoc(playBtnLabelText, "PLAY", true);

            // =========================================================================
            // 4b. LOWER-LEFT QUICK-ACCESS MODE SPOTLIGHT CARDS (PC ONLY — 0% STRETCH!)
            // =========================================================================
            if (!isMobile)
            {
                var cardsRow = new GameObject("QuickModeCardsRow", typeof(RectTransform));
                cardsRow.transform.SetParent(mainMenuOverlay.transform, false);
                var crRt = cardsRow.GetComponent<RectTransform>();
                crRt.anchorMin = new Vector2(0.058f, 0.098f);
                crRt.anchorMax = new Vector2(0.410f, 0.394f);
                crRt.offsetMin = Vector2.zero;
                crRt.offsetMax = Vector2.zero;

                quickAiDuelLabelText = BuildQuickModeCard(cardsRow.transform, "QuickModeCard_AiDuel",
                    "AI DUEL", MarbleUITheme.PcModeArtAiDuel,
                    new Vector2(0f, 0f), new Vector2(204f, 320f), true,
                    () =>
                    {
                        if (!CanResumeLiveMatch() && GameManager.Instance != null)
                        {
                            GameManager.Instance.ConfigureRandomDeckDuel();
                        }
                        StartOrResumeMatch();
                    });

                quickCampaignLabelText = BuildQuickModeCard(cardsRow.transform, "QuickModeCard_Campaign",
                    "CAMPAIGN", MarbleUITheme.PcModeArtCampaign,
                    new Vector2(230f, 0f), new Vector2(204f, 320f), false, null);

                quickRankedLabelText = BuildQuickModeCard(cardsRow.transform, "QuickModeCard_Ranked",
                    "RANKED", MarbleUITheme.PcModeArtRanked,
                    new Vector2(460f, 0f), new Vector2(204f, 320f), false, null);
            }

            // =========================================================================
            // 5. BOTTOM-LEFT SUBTLE DEVELOPER LAB BUTTON (Simulator & AI Coach Replay)
            // =========================================================================
            var devBtn = GameBootstrapper.CreateMenuPlaqueButton(mainMenuOverlay.transform, "BtnOpenDevLab", "DEV LAB",
                Vector2.zero, new Vector2(148f, 36f), 13, false,
                () =>
                {
                    if (devLabModal != null)
                    {
                        devLabModal.SetActive(true);
                        devLabModal.transform.SetAsLastSibling();
                    }
                });
            var devRt = devBtn.GetComponent<RectTransform>();
            devRt.anchorMin = new Vector2(0.018f, 0.030f);
            devRt.anchorMax = new Vector2(0.105f, 0.072f);
            devRt.offsetMin = Vector2.zero;
            devRt.offsetMax = Vector2.zero;

            // =========================================================================
            // 6. OVERLAY MODALS (PLAY MODES SELECTOR + MARBLE SETTINGS + DEV LAB)
            // =========================================================================
            BuildPlayModesModal(mainMenuOverlay.transform);
            BuildMainMenuSettingsModal(mainMenuOverlay.transform);
            BuildDevLabModal(mainMenuOverlay.transform);
        }

        // =========================================================================
        // DEDICATED MOBILE (20:9) MAIN MENU HUB — STRICTLY 0% STRETCH & ZERO QUIT!
        // Follows Docs/MAIN_MENU_ARCHITECTURE.md exactly: HOME | TOURNAMENTS | COLLECTION | STORE
        // Keeps Desktop (PC 16:9) 100% isolated and untouched!
        // =========================================================================
        private void BuildMobileMainMenuOverlay()
        {
            // 1. Full-Bleed Obsidian Marble Hall (3061x1312 ≈ 21:9, native fit on 20:9!)
            Texture2D bgTex = MarbleUITheme.GetTexture(MarbleUITheme.MainMenuBgWide)
                           ?? Resources.Load<Texture2D>("UI/main_menu_bg");
            if (bgTex != null)
            {
                var bgGo = new GameObject("MobileMenuBackdrop", typeof(RectTransform), typeof(RawImage), typeof(AspectRatioFitter));
                bgGo.transform.SetParent(mainMenuOverlay.transform, false);
                var bgRt = bgGo.GetComponent<RectTransform>();
                bgRt.anchorMin = Vector2.zero;
                bgRt.anchorMax = Vector2.one;
                bgRt.offsetMin = Vector2.zero;
                bgRt.offsetMax = Vector2.zero;
                var fitter = bgGo.GetComponent<AspectRatioFitter>();
                fitter.aspectMode = AspectRatioFitter.AspectMode.EnvelopeParent;
                fitter.aspectRatio = (float)bgTex.width / Mathf.Max(1, bgTex.height);
                var bgImg = bgGo.GetComponent<RawImage>();
                bgImg.texture = bgTex;
                bgImg.color = new Color(0.95f, 0.96f, 0.98f, 1f);
                bgImg.raycastTarget = false;
            }

            // 2. Top-Left Profile Banner Plate (62 — 4.45:1) + Larger Overlapping Diamond Avatar (52 — 1:1)
            var profBanner = new GameObject("MobileProfileBanner", typeof(RectTransform), typeof(Image), typeof(Button));
            profBanner.transform.SetParent(mainMenuOverlay.transform, false);
            var pbRt = profBanner.GetComponent<RectTransform>();
            pbRt.anchorMin = new Vector2(0.062f, 0.760f);
            pbRt.anchorMax = new Vector2(0.358f, 0.916f);
            pbRt.offsetMin = Vector2.zero;
            pbRt.offsetMax = Vector2.zero;
            var pbImg = profBanner.GetComponent<Image>();
            if (MarbleUITheme.ApplySprite(pbImg, MarbleUITheme.MobProfileBanner, true))
            {
                pbImg.type = Image.Type.Simple;
                pbImg.preserveAspect = true;
            }
            profBanner.GetComponent<Button>().transition = Selectable.Transition.None;

            var pName = GameBootstrapper.CreateText(profBanner.transform, "ProfileName", "COMMANDER", 34,
                new Color(0.95f, 0.97f, 1.0f), TextAnchor.MiddleLeft, Vector2.zero, Vector2.zero);
            var pnRt = pName.rectTransform;
            pnRt.anchorMin = new Vector2(0.255f, 0.45f);
            pnRt.anchorMax = new Vector2(0.855f, 0.85f);
            pnRt.offsetMin = Vector2.zero;
            pnRt.offsetMax = Vector2.zero;
            pName.font = GameBootstrapper.GetFantasyFont();
            pName.fontStyle = FontStyle.Normal;
            pName.resizeTextForBestFit = true;
            pName.resizeTextMinSize = 16;
            pName.resizeTextMaxSize = 36;
            pName.raycastTarget = false;
            GameBootstrapper.AddTextShadow(pName);

            var pRank = GameBootstrapper.CreateText(profBanner.transform, "ProfileRank", "RANK  —", 22,
                new Color(0.80f, 0.86f, 0.94f), TextAnchor.MiddleLeft, Vector2.zero, Vector2.zero);
            var prRt = pRank.rectTransform;
            prRt.anchorMin = new Vector2(0.255f, 0.15f);
            prRt.anchorMax = new Vector2(0.835f, 0.46f);
            prRt.offsetMin = Vector2.zero;
            prRt.offsetMax = Vector2.zero;
            pRank.fontStyle = FontStyle.Bold;
            pRank.resizeTextForBestFit = true;
            pRank.resizeTextMinSize = 13;
            pRank.resizeTextMaxSize = 24;
            pRank.raycastTarget = false;
            GameBootstrapper.AddTextShadow(pRank);

            // Overlapping exact 1:1 Diamond Avatar Frame (larger & bolder + red todo dot for unfinished Profile screen!)
            var diamond = new GameObject("MobileProfileDiamond", typeof(RectTransform), typeof(Image), typeof(Button));
            diamond.transform.SetParent(mainMenuOverlay.transform, false);
            var dRt = diamond.GetComponent<RectTransform>();
            dRt.anchorMin = new Vector2(0.068f, 0.838f);
            dRt.anchorMax = new Vector2(0.068f, 0.838f);
            dRt.pivot = new Vector2(0.5f, 0.5f);
            dRt.anchoredPosition = Vector2.zero;
            dRt.sizeDelta = new Vector2(224f, 224f);
            diamond.GetComponent<Image>().color = Color.clear;
            diamond.GetComponent<Button>().transition = Selectable.Transition.None;

            var avObj = new GameObject("MobAvatarArt", typeof(RectTransform), typeof(Image));
            avObj.transform.SetParent(diamond.transform, false);
            var avRt = avObj.GetComponent<RectTransform>();
            avRt.anchorMin = new Vector2(0.11f, 0.11f);
            avRt.anchorMax = new Vector2(0.89f, 0.89f);
            avRt.offsetMin = Vector2.zero;
            avRt.offsetMax = Vector2.zero;
            var avImg = avObj.GetComponent<Image>();
            avImg.raycastTarget = false;
            MarbleUITheme.ApplySprite(avImg, MarbleUITheme.CommanderAvatarPlayer, true);

            var dFrameSpr = MarbleUITheme.GetSprite(MarbleUITheme.DiamondAvatarFrame);
            if (dFrameSpr != null)
            {
                var frObj = new GameObject("MobDiamondFrame", typeof(RectTransform), typeof(Image));
                frObj.transform.SetParent(diamond.transform, false);
                var frRt = frObj.GetComponent<RectTransform>();
                frRt.anchorMin = Vector2.zero;
                frRt.anchorMax = Vector2.one;
                frRt.offsetMin = Vector2.zero;
                frRt.offsetMax = Vector2.zero;
                var frImg = frObj.GetComponent<Image>();
                frImg.sprite = dFrameSpr;
                frImg.preserveAspect = true;
                frImg.color = Color.white;
                frImg.raycastTarget = false;
            }
            AttachRedTodoDot(diamond.transform, new Vector2(0.80f, 0.80f), new Vector2(-4f, -4f), 34f);

            // 3. Top-Right Utility Seals: SETTINGS + CODEX (STRICTLY NO QUIT ON MOBILE!)
            BuildMobileTopSeal(mainMenuOverlay.transform, "BtnMobSettings", MarbleUITheme.SealSettings,
                new Vector2(0.845f, 0.845f), 128f, () =>
                {
                    if (settingsModal != null)
                    {
                        refreshSettingsLocalizationHook?.Invoke();
                        settingsModal.SetActive(true);
                        settingsModal.transform.SetAsLastSibling();
                    }
                }, false);

            BuildMobileTopSeal(mainMenuOverlay.transform, "BtnMobCodex", MarbleUITheme.SealChronicle,
                new Vector2(0.935f, 0.845f), 128f, null, true);

            // 4. Center Sanctuary Wordmark (Clean, no floating emblem above — 0% Stretch!)
            var wmTex = Resources.Load<Texture2D>("UI/deck_of_veils_wordmark");
            if (wmTex != null)
            {
                var wmBox = new GameObject("MobHeroWordmarkBox", typeof(RectTransform));
                wmBox.transform.SetParent(mainMenuOverlay.transform, false);
                var wmbRt = wmBox.GetComponent<RectTransform>();
                wmbRt.anchorMin = new Vector2(0.220f, 0.475f);
                wmbRt.anchorMax = new Vector2(0.780f, 0.675f);
                wmbRt.offsetMin = Vector2.zero;
                wmbRt.offsetMax = Vector2.zero;

                var wmObj = new GameObject("MobHeroWordmark", typeof(RectTransform), typeof(RawImage), typeof(AspectRatioFitter));
                wmObj.transform.SetParent(wmBox.transform, false);
                var wRt = wmObj.GetComponent<RectTransform>();
                wRt.anchorMin = Vector2.zero;
                wRt.anchorMax = Vector2.one;
                wRt.offsetMin = Vector2.zero;
                wRt.offsetMax = Vector2.zero;
                var wFit = wmObj.GetComponent<AspectRatioFitter>();
                wFit.aspectMode = AspectRatioFitter.AspectMode.FitInParent;
                wFit.aspectRatio = (float)wmTex.width / Mathf.Max(1, wmTex.height);
                var wImg = wmObj.GetComponent<RawImage>();
                wImg.texture = wmTex;
                wImg.raycastTarget = false;
                MonsterCardGame.UI.VFX.WordmarkLivingVFX.Attach(wmObj, isMini: false);
            }

            // 5. Bottom-Left 4-Tab Thumb Bar (61 — 11.03:1, exact measured dividers [0.2713, 0.4996, 0.7278]!)
            var mobNav = new GameObject("MobileBottomNavBar", typeof(RectTransform), typeof(Image));
            mobNav.transform.SetParent(mainMenuOverlay.transform, false);
            var mnRt = mobNav.GetComponent<RectTransform>();
            mnRt.anchorMin = new Vector2(0.020f, 0.046f);
            mnRt.anchorMax = new Vector2(0.680f, 0.179f);
            mnRt.offsetMin = Vector2.zero;
            mnRt.offsetMax = Vector2.zero;
            var mnImg = mobNav.GetComponent<Image>();
            mnImg.raycastTarget = true;
            if (MarbleUITheme.ApplySprite(mnImg, MarbleUITheme.MobBottomNavBar, true))
            {
                mnImg.type = Image.Type.Simple;
                mnImg.preserveAspect = true;
            }

            // Locked pillars: HOME | TOURNAMENTS | COLLECTION | STORE
            BuildMobileBottomTab(mobNav.transform, "MobTabHome", "HOME", "HOME", new Vector2(0.055f, 0.268f), true, false);
            BuildMobileBottomTab(mobNav.transform, "MobTabTournaments", "TOURNAMENTS", "TOURNAMENTS", new Vector2(0.275f, 0.496f), false, true);
            BuildMobileBottomTab(mobNav.transform, "MobTabCollection", "COLLECTION", "COLLECTION", new Vector2(0.503f, 0.724f), false, true);
            BuildMobileBottomTab(mobNav.transform, "MobTabStore", "STORE", "STORE", new Vector2(0.731f, 0.945f), false, true);

            // 6. Bottom-Right Chunky Hero PLAY Button (63 — 2.43:1, zero stretch!)
            var playObj = new GameObject("MobBtnHeroPlay", typeof(RectTransform), typeof(Image), typeof(Button));
            playObj.transform.SetParent(mainMenuOverlay.transform, false);
            var plRt = playObj.GetComponent<RectTransform>();
            plRt.anchorMin = new Vector2(0.700f, 0.030f);
            plRt.anchorMax = new Vector2(0.980f, 0.295f);
            plRt.offsetMin = Vector2.zero;
            plRt.offsetMax = Vector2.zero;
            var plImg = playObj.GetComponent<Image>();
            if (MarbleUITheme.ApplySprite(plImg, MarbleUITheme.MobBtnPlayHero, true))
            {
                plImg.type = Image.Type.Simple;
                plImg.preserveAspect = true;
            }
            var plBtn = playObj.GetComponent<Button>();
            plBtn.targetGraphic = plImg;
            var cb = plBtn.colors;
            cb.normalColor = Color.white;
            cb.highlightedColor = new Color(1.16f, 1.20f, 1.26f, 1f);
            cb.pressedColor = new Color(0.86f, 0.90f, 0.96f, 1f);
            plBtn.colors = cb;
            plBtn.onClick.AddListener(() =>
            {
                SoundManager.Instance?.PlayUiClick();
                RefreshPlayButtonLabels();
                if (playModesModal != null)
                {
                    playModesModal.SetActive(true);
                    playModesModal.transform.SetAsLastSibling();
                }
            });
            AttachUiHoverSfx(playObj);

            playBtnLabelText = GameBootstrapper.CreateText(playObj.transform, "Label", "PLAY", 54,
                new Color(0.96f, 0.98f, 1.0f), TextAnchor.MiddleCenter, Vector2.zero, Vector2.zero);
            var plLblRt = playBtnLabelText.rectTransform;
            plLblRt.anchorMin = new Vector2(0.16f, 0.20f);
            plLblRt.anchorMax = new Vector2(0.84f, 0.80f);
            plLblRt.offsetMin = Vector2.zero;
            plLblRt.offsetMax = Vector2.zero;
            playBtnLabelText.font = GameBootstrapper.GetFantasyFont();
            playBtnLabelText.fontStyle = FontStyle.Normal;
            playBtnLabelText.resizeTextForBestFit = true;
            playBtnLabelText.resizeTextMinSize = 28;
            playBtnLabelText.resizeTextMaxSize = 62;
            playBtnLabelText.raycastTarget = false;
            GameBootstrapper.AddTextShadow(playBtnLabelText);
            RegisterLoc(playBtnLabelText, "PLAY", true);

            // 7. Shared Overlay Modals (Play Modes, Settings, Dev Lab)
            BuildPlayModesModal(mainMenuOverlay.transform);
            BuildMainMenuSettingsModal(mainMenuOverlay.transform);
            BuildDevLabModal(mainMenuOverlay.transform);
        }

        private void BuildMobileTopSeal(Transform parent, string name, string spriteKey, Vector2 anchor, float sizePx, Action onClick, bool showTodoDot)
        {
            var obj = new GameObject(name, typeof(RectTransform), typeof(Image), typeof(Button));
            obj.transform.SetParent(parent, false);
            var rt = obj.GetComponent<RectTransform>();
            rt.anchorMin = anchor;
            rt.anchorMax = anchor;
            rt.pivot = new Vector2(0.5f, 0.5f);
            rt.anchoredPosition = Vector2.zero;
            rt.sizeDelta = new Vector2(sizePx, sizePx);

            var img = obj.GetComponent<Image>();
            MarbleUITheme.ApplySprite(img, spriteKey, true);
            img.preserveAspect = true;

            var btn = obj.GetComponent<Button>();
            btn.targetGraphic = img;
            var cb = btn.colors;
            cb.normalColor = Color.white;
            cb.highlightedColor = new Color(1.16f, 1.20f, 1.26f, 1f);
            cb.pressedColor = new Color(0.86f, 0.90f, 0.96f, 1f);
            btn.colors = cb;
            btn.onClick.AddListener(() =>
            {
                if (onClick != null)
                {
                    SoundManager.Instance?.PlayUiClick();
                    onClick.Invoke();
                }
            });
            if (showTodoDot)
            {
                AttachRedTodoDot(obj.transform, new Vector2(0.84f, 0.84f), Vector2.zero, 28f);
            }
        }

        private void BuildMobileBottomTab(Transform parent, string name, string label, string locKey, Vector2 xSpan, bool isActive, bool showTodoDot)
        {
            var tab = new GameObject(name, typeof(RectTransform), typeof(Image), typeof(Button));
            tab.transform.SetParent(parent, false);
            var rt = tab.GetComponent<RectTransform>();
            rt.anchorMin = new Vector2(xSpan.x, 0.14f);
            rt.anchorMax = new Vector2(xSpan.y, 0.86f);
            rt.offsetMin = Vector2.zero;
            rt.offsetMax = Vector2.zero;

            var hit = tab.GetComponent<Image>();
            hit.color = Color.clear;
            tab.GetComponent<Button>().transition = Selectable.Transition.None;

            var txt = GameBootstrapper.CreateText(tab.transform, "Label", label, 28,
                isActive ? new Color(0.98f, 0.99f, 1.0f) : new Color(0.80f, 0.84f, 0.90f),
                TextAnchor.MiddleCenter, Vector2.zero, Vector2.zero);
            var tRt = txt.rectTransform;
            tRt.anchorMin = new Vector2(0.05f, 0.08f);
            tRt.anchorMax = new Vector2(0.95f, 0.92f);
            tRt.offsetMin = Vector2.zero;
            tRt.offsetMax = Vector2.zero;
            txt.font = GameBootstrapper.GetFantasyFont();
            txt.fontStyle = FontStyle.Normal;
            txt.resizeTextForBestFit = true;
            txt.resizeTextMinSize = 16;
            txt.resizeTextMaxSize = 31;
            txt.raycastTarget = false;
            GameBootstrapper.AddTextShadow(txt);
            RegisterLoc(txt, locKey, true);

            if (isActive)
            {
                var ul = GameBootstrapper.CreatePanel(tab.transform, "MobActiveUnderline",
                    new Color(0.88f, 0.93f, 1.0f, 0.94f),
                    new Vector2(0.26f, 0.14f), new Vector2(0.74f, 0.20f), Vector2.zero, Vector2.zero);
                ul.GetComponent<Image>().raycastTarget = false;
            }
            if (showTodoDot)
            {
                AttachRedTodoDot(tab.transform, new Vector2(0.88f, 0.80f), Vector2.zero, 25f);
            }
        }

        private static void AttachRedTodoDot(Transform parent, Vector2 anchor, Vector2 offset, float sizePx = 18f)
        {
            if (parent == null) return;
            var dot = new GameObject("UnfinishedTodoDot", typeof(RectTransform), typeof(Image));
            dot.transform.SetParent(parent, false);
            var rt = dot.GetComponent<RectTransform>();
            rt.anchorMin = anchor;
            rt.anchorMax = anchor;
            rt.pivot = new Vector2(0.5f, 0.5f);
            rt.anchoredPosition = offset;
            rt.sizeDelta = new Vector2(sizePx, sizePx);
            var img = dot.GetComponent<Image>();
            img.raycastTarget = false;
            if (!MarbleUITheme.ApplySprite(img, MarbleUITheme.IndicatorRedDot, true))
            {
                img.color = new Color(0.92f, 0.16f, 0.18f, 1f);
            }
            else
            {
                img.type = Image.Type.Simple;
                img.preserveAspect = true;
            }
        }

        private void BuildTopNavTab(Transform parent, string name, string label, string locKey, Vector2 xSpan, bool isActive, Action onClick, bool showTodoDot = false)
        {
            var tabObj = new GameObject(name, typeof(RectTransform), typeof(Image), typeof(Button));
            tabObj.transform.SetParent(parent, false);
            var rt = tabObj.GetComponent<RectTransform>();
            rt.anchorMin = new Vector2(xSpan.x, 0.08f);
            rt.anchorMax = new Vector2(xSpan.y, 0.92f);
            rt.offsetMin = Vector2.zero;
            rt.offsetMax = Vector2.zero;

            var bg = tabObj.GetComponent<Image>();
            bg.color = Color.clear;

            var txt = GameBootstrapper.CreateText(tabObj.transform, "Label", label, 19,
                isActive ? new Color(0.98f, 0.99f, 1.0f) : new Color(0.68f, 0.72f, 0.78f),
                TextAnchor.MiddleCenter, Vector2.zero, Vector2.zero);
            var tRt = txt.rectTransform;
            tRt.anchorMin = Vector2.zero;
            tRt.anchorMax = Vector2.one;
            tRt.offsetMin = Vector2.zero;
            tRt.offsetMax = Vector2.zero;
            txt.font = GameBootstrapper.GetFantasyFont();
            txt.fontStyle = FontStyle.Normal;
            txt.resizeTextForBestFit = true;
            txt.resizeTextMinSize = 12;
            txt.resizeTextMaxSize = 20;
            txt.raycastTarget = false;
            GameBootstrapper.AddTextShadow(txt);
            RegisterLoc(txt, locKey, true);

            if (isActive)
            {
                // Subtle moon-silver active underline
                var ul = GameBootstrapper.CreatePanel(tabObj.transform, "ActiveUnderline",
                    new Color(0.86f, 0.91f, 0.98f, 0.92f),
                    new Vector2(0.24f, 0.04f), new Vector2(0.76f, 0.10f), Vector2.zero, Vector2.zero);
                ul.GetComponent<Image>().raycastTarget = false;
            }

            if (showTodoDot)
            {
                AttachRedTodoDot(tabObj.transform, new Vector2(0.86f, 0.68f), new Vector2(0f, 0f), 17f);
            }

            var btn = tabObj.GetComponent<Button>();
            btn.transition = Selectable.Transition.None;
            btn.onClick.AddListener(() =>
            {
                if (onClick != null)
                {
                    SoundManager.Instance?.PlayUiClick();
                    onClick.Invoke();
                }
            });
            if (onClick != null) AttachUiHoverSfx(tabObj);
        }

        private void BuildTopBarProfileDiamond(Transform parent, float centerX, bool showTodoDot = false)
        {
            // Exact 1:1 square diamond profile socket (52 — ui_diamond_avatar_frame.png, hole=[0.142..0.857])
            var holder = new GameObject("TopBarProfileDiamond", typeof(RectTransform), typeof(Image), typeof(Button));
            holder.transform.SetParent(parent, false);
            var rt = holder.GetComponent<RectTransform>();
            rt.anchorMin = new Vector2(centerX, 0.5f);
            rt.anchorMax = new Vector2(centerX, 0.5f);
            rt.pivot = new Vector2(0.5f, 0.5f);
            rt.anchoredPosition = new Vector2(0f, -6f);
            rt.sizeDelta = new Vector2(112f, 112f);
            var hitImg = holder.GetComponent<Image>();
            hitImg.color = Color.clear;

            // Player Commander Diamond Portrait tucked cleanly behind the sculpted 45-degree diamond bevel
            var avObj = new GameObject("AvatarArt", typeof(RectTransform), typeof(Image));
            avObj.transform.SetParent(holder.transform, false);
            var avRt = avObj.GetComponent<RectTransform>();
            avRt.anchorMin = new Vector2(0.11f, 0.11f);
            avRt.anchorMax = new Vector2(0.89f, 0.89f);
            avRt.offsetMin = Vector2.zero;
            avRt.offsetMax = Vector2.zero;
            var avImg = avObj.GetComponent<Image>();
            avImg.raycastTarget = false;
            MarbleUITheme.ApplySprite(avImg, MarbleUITheme.CommanderAvatarPlayer, true);

            // Optional sculpted diamond bezel frame ON TOP (once 52 ui_diamond_avatar_frame.png is added!)
            var frameSpr = MarbleUITheme.GetSprite(MarbleUITheme.DiamondAvatarFrame);
            if (frameSpr != null)
            {
                var frObj = new GameObject("DiamondFrameOverlay", typeof(RectTransform), typeof(Image));
                frObj.transform.SetParent(holder.transform, false);
                var frRt = frObj.GetComponent<RectTransform>();
                frRt.anchorMin = Vector2.zero;
                frRt.anchorMax = Vector2.one;
                frRt.offsetMin = Vector2.zero;
                frRt.offsetMax = Vector2.zero;
                var frImg = frObj.GetComponent<Image>();
                frImg.sprite = frameSpr;
                frImg.preserveAspect = true;
                frImg.color = Color.white;
                frImg.raycastTarget = false;
            }

            var btn = holder.GetComponent<Button>();
            btn.transition = Selectable.Transition.None;
            // Profile (Replays + Leaderboards + Rank) — intentionally dormant until dedicated AAA Profile screen is built
            if (showTodoDot)
            {
                AttachRedTodoDot(holder.transform, new Vector2(0.78f, 0.78f), new Vector2(-4f, -4f), 20f);
            }
        }

        private void BuildTopBarSealIcon(Transform parent, string name, string spriteKey, float centerX, Action onClick, bool playBackSfx, bool showTodoDot = false)
        {
            var obj = new GameObject(name, typeof(RectTransform), typeof(Image), typeof(Button));
            obj.transform.SetParent(parent, false);
            var rt = obj.GetComponent<RectTransform>();
            rt.anchorMin = new Vector2(centerX - 0.020f, 0.14f);
            rt.anchorMax = new Vector2(centerX + 0.020f, 0.86f);
            rt.offsetMin = Vector2.zero;
            rt.offsetMax = Vector2.zero;

            var img = obj.GetComponent<Image>();
            if (!MarbleUITheme.ApplySprite(img, spriteKey, true))
            {
                img.color = new Color(0.55f, 0.60f, 0.68f, 0.85f);
            }

            var btn = obj.GetComponent<Button>();
            btn.targetGraphic = img;
            var cb = btn.colors;
            cb.normalColor = Color.white;
            cb.highlightedColor = new Color(1.18f, 1.22f, 1.28f, 1f);
            cb.pressedColor = new Color(0.84f, 0.88f, 0.94f, 1f);
            btn.colors = cb;
            btn.onClick.AddListener(() =>
            {
                if (playBackSfx) SoundManager.Instance?.PlayUiBack();
                else SoundManager.Instance?.PlayUiClick();
                onClick?.Invoke();
            });
            AttachUiHoverSfx(obj);
            if (showTodoDot)
            {
                AttachRedTodoDot(obj.transform, new Vector2(0.86f, 0.80f), new Vector2(0f, 0f), 18f);
            }
        }

        private Text BuildQuickModeCard(Transform parent, string name, string label, string artKey,
            Vector2 anchoredPos, Vector2 size, bool isActive, Action onClick)
        {
            var cardObj = new GameObject(name, typeof(RectTransform), typeof(CanvasGroup), typeof(Image), typeof(Button));
            cardObj.transform.SetParent(parent, false);
            var rt = cardObj.GetComponent<RectTransform>();
            rt.anchorMin = Vector2.zero;
            rt.anchorMax = Vector2.zero;
            rt.pivot = Vector2.zero;
            rt.anchoredPosition = anchoredPos;
            rt.sizeDelta = size;

            var hitImg = cardObj.GetComponent<Image>();
            hitImg.color = Color.clear;
            hitImg.raycastTarget = isActive;

            var cg = cardObj.GetComponent<CanvasGroup>();
            cg.alpha = 1f;

            // Layer 1: Hollow arched-window art (EnvelopeParent, 0% distortion, tucked behind frame bevel)
            var artWindow = new GameObject("ModeArtWindow", typeof(RectTransform), typeof(RectMask2D));
            artWindow.transform.SetParent(cardObj.transform, false);
            var awRt = artWindow.GetComponent<RectTransform>();
            awRt.anchorMin = new Vector2(0.088f, 0.280f);
            awRt.anchorMax = new Vector2(0.912f, 0.940f);
            awRt.offsetMin = Vector2.zero;
            awRt.offsetMax = Vector2.zero;

            var artTex = MarbleUITheme.GetTexture(artKey);
            if (artTex != null)
            {
                var artObj = new GameObject("ModeArtImage", typeof(RectTransform), typeof(RawImage), typeof(AspectRatioFitter));
                artObj.transform.SetParent(artWindow.transform, false);
                var aiRt = artObj.GetComponent<RectTransform>();
                aiRt.anchorMin = Vector2.zero;
                aiRt.anchorMax = Vector2.one;
                aiRt.offsetMin = Vector2.zero;
                aiRt.offsetMax = Vector2.zero;
                var fitter = artObj.GetComponent<AspectRatioFitter>();
                fitter.aspectMode = AspectRatioFitter.AspectMode.EnvelopeParent;
                fitter.aspectRatio = (float)artTex.width / Mathf.Max(1, artTex.height);
                var rawImg = artObj.GetComponent<RawImage>();
                rawImg.texture = artTex;
                rawImg.raycastTarget = false;
            }

            // Layer 2: Polished Black Marble & Matte Moon-Silver frame overlay (exact 0.6377 native aspect)
            var frameObj = new GameObject("ModeFrameOverlay", typeof(RectTransform), typeof(Image));
            frameObj.transform.SetParent(cardObj.transform, false);
            var fRt = frameObj.GetComponent<RectTransform>();
            fRt.anchorMin = Vector2.zero;
            fRt.anchorMax = Vector2.one;
            fRt.offsetMin = Vector2.zero;
            fRt.offsetMax = Vector2.zero;
            var fImg = frameObj.GetComponent<Image>();
            fImg.raycastTarget = false;
            if (MarbleUITheme.ApplySprite(fImg, MarbleUITheme.PcModeCardFrame, true))
            {
                fImg.type = Image.Type.Simple;
                fImg.preserveAspect = true;
            }

            // Layer 3: Lower marble nameplate title (strictly inside Y=[0.065..0.215])
            var titleTxt = GameBootstrapper.CreateText(cardObj.transform, "ModeTitleLabel", label, 16,
                new Color(0.95f, 0.97f, 1.0f),
                TextAnchor.MiddleCenter, Vector2.zero, Vector2.zero);
            var tRt = titleTxt.rectTransform;
            tRt.anchorMin = new Vector2(0.10f, 0.065f);
            tRt.anchorMax = new Vector2(0.90f, 0.215f);
            tRt.offsetMin = Vector2.zero;
            tRt.offsetMax = Vector2.zero;
            titleTxt.font = GameBootstrapper.GetFantasyFont();
            titleTxt.fontStyle = FontStyle.Normal;
            titleTxt.resizeTextForBestFit = true;
            titleTxt.resizeTextMinSize = 10;
            titleTxt.resizeTextMaxSize = 17;
            titleTxt.raycastTarget = false;
            GameBootstrapper.AddTextShadow(titleTxt);

            var btn = cardObj.GetComponent<Button>();
            btn.interactable = isActive;
            btn.targetGraphic = fImg;
            if (isActive)
            {
                var cb = btn.colors;
                cb.normalColor = Color.white;
                cb.highlightedColor = new Color(1.16f, 1.20f, 1.26f, 1f);
                cb.pressedColor = new Color(0.86f, 0.90f, 0.96f, 1f);
                cb.colorMultiplier = 1f;
                cb.fadeDuration = 0.12f;
                btn.colors = cb;
                btn.onClick.AddListener(() =>
                {
                    SoundManager.Instance?.PlayUiClick();
                    onClick?.Invoke();
                });
                AttachUiHoverSfx(cardObj);
            }
            else
            {
                btn.transition = Selectable.Transition.None;
                AttachRedTodoDot(cardObj.transform, new Vector2(0.86f, 0.90f), new Vector2(0f, 0f), 22f);
            }

            return titleTxt;
        }

        // =========================================================================
        // PLAY MODE SELECTOR MODAL (All 3 Branches Structured — Only Random AI Duel Active!)
        // =========================================================================
        private void BuildPlayModesModal(Transform parent)
        {
            playModesModal = GameBootstrapper.CreatePanel(parent, "PlayModesOverlay",
                new Color(0.01f, 0.014f, 0.024f, 0.84f),
                Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero);

            var modalBox = GameBootstrapper.CreatePanel(playModesModal.transform, "PlayModesModalBox", Color.white,
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(1140f, 580f));
            var modalImg = modalBox.GetComponent<Image>();
            if (MarbleUITheme.ApplySprite(modalImg, MarbleUITheme.ModalWindow, false))
            {
                modalImg.type = Image.Type.Simple;
                modalImg.preserveAspect = false;
            }
            else
            {
                modalImg.color = new Color(0.03f, 0.04f, 0.06f, 0.98f);
            }

            var titleTxt = GameBootstrapper.CreateText(modalBox.transform, "PlayModesTitle", "SELECT BATTLE MODE", 30,
                new Color(0.95f, 0.97f, 1.0f), TextAnchor.MiddleCenter, new Vector2(0f, 198f), new Vector2(720f, 44f));
            titleTxt.font = GameBootstrapper.GetFantasyFont();
            titleTxt.fontStyle = FontStyle.Normal;
            titleTxt.raycastTarget = false;
            GameBootstrapper.AddTextShadow(titleTxt);

            // Column 1 (Left): SOLO vs AI (PvE)
            BuildModeColumnHeader(modalBox.transform, "SOLO  vs  AI", -330f, 126f);

            var randomDuelBtn = GameBootstrapper.CreateMenuPlaqueButton(modalBox.transform, "BtnModeRandomAiDuel", "RANDOM AI DUEL",
                new Vector2(-330f, 56f), new Vector2(290f, 57f), 17, true,
                () =>
                {
                    if (GameManager.Instance != null)
                    {
                        if (GameManager.Instance.isDuoMode)
                        {
                            GameManager.Instance.isDuoMode = false;
                            pendingFreshMatch = true;
                        }
                        if (!CanResumeLiveMatch())
                        {
                            GameManager.Instance.ConfigureRandomDeckDuel();
                        }
                    }
                    StartOrResumeMatch();
                });
            randomDuelBtnLabelText = randomDuelBtn.GetComponentInChildren<Text>();

            // Active 2v2 Duo vs AI Test Mode (1 Human + 1 AI Partner vs 2 AI Opponents)
            GameBootstrapper.CreateMenuPlaqueButton(modalBox.transform, "BtnModeDuo2v2Ai", "2v2 DUO  vs  AI",
                new Vector2(-330f, -14f), new Vector2(290f, 52f), 16, true,
                () =>
                {
                    if (GameManager.Instance != null)
                    {
                        GameManager.Instance.isDuoMode = true;
                        GameManager.Instance.ConfigureRandomDeckDuel();
                        pendingFreshMatch = true;
                    }
                    StartOrResumeMatch();
                });

            BuildDisabledModeButton(modalBox.transform, "BtnModeCampaign", "CAMPAIGN", new Vector2(-330f, -76f));
            BuildDisabledModeButton(modalBox.transform, "BtnModeBotLeague", "BOT LEAGUE", new Vector2(-330f, -132f));

            // Column 2 (Center): CASUAL (Unranked)
            BuildModeColumnHeader(modalBox.transform, "CASUAL", 0f, 126f);
            BuildDisabledModeButton(modalBox.transform, "BtnModeCasualSolo", "CASUAL SOLO", new Vector2(0f, 56f));
            BuildDisabledModeButton(modalBox.transform, "BtnModeCasualMulti", "CASUAL MULTIPLAYER", new Vector2(0f, -14f));

            // Column 3 (Right): RANKED
            BuildModeColumnHeader(modalBox.transform, "RANKED", 330f, 126f);
            BuildDisabledModeButton(modalBox.transform, "BtnModeRankedSolo", "RANKED SOLO", new Vector2(330f, 56f));
            BuildDisabledModeButton(modalBox.transform, "BtnModeRankedMulti", "RANKED MULTIPLAYER", new Vector2(330f, -14f));

            // Bottom BACK button
            var backBtn = GameBootstrapper.CreateMenuPlaqueButton(modalBox.transform, "BtnPlayModesBack", "BACK",
                new Vector2(0f, -196f), new Vector2(220f, 44f), 16, false,
                () => playModesModal.SetActive(false), playBackSfx: true);
            RegisterLoc(backBtn.GetComponentInChildren<Text>(), "BACK", true);

            playModesModal.SetActive(false);
        }

        private static void BuildModeColumnHeader(Transform parent, string title, float posX, float posY)
        {
            var hdr = GameBootstrapper.CreateText(parent, $"Header_{title}", title, 18,
                new Color(0.84f, 0.89f, 0.96f), TextAnchor.MiddleCenter, new Vector2(posX, posY), new Vector2(280f, 32f));
            hdr.font = GameBootstrapper.GetFantasyFont();
            hdr.fontStyle = FontStyle.Normal;
            hdr.raycastTarget = false;
            GameBootstrapper.AddTextShadow(hdr);
        }

        private static void BuildDisabledModeButton(Transform parent, string name, string label, Vector2 pos)
        {
            var btn = GameBootstrapper.CreateMenuPlaqueButton(parent, name, label,
                pos, new Vector2(290f, 36f), 14, false, null);
            btn.interactable = false;
            var cg = btn.gameObject.AddComponent<CanvasGroup>();
            cg.alpha = 0.42f;
            cg.interactable = false;
            cg.blocksRaycasts = false;
            // Vivid red dot placed on parent (outside dimmed CanvasGroup) so it stays 100% sharp!
            AttachRedTodoDot(parent, new Vector2(0.5f, 0.5f), pos + new Vector2(134f, 12f), 17f);
        }

        // =========================================================================
        // CLEAN MARBLE MAIN MENU SETTINGS MODAL (0% Procedural Boxes / Outlines!)
        // =========================================================================
        private void BuildMainMenuSettingsModal(Transform parent)
        {
            settingsModal = GameBootstrapper.CreatePanel(parent, "MainMenuSettingsOverlay",
                new Color(0.01f, 0.014f, 0.024f, 0.84f),
                Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero);

            var modalBox = GameBootstrapper.CreatePanel(settingsModal.transform, "SettingsModalBox", Color.white,
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(1040f, 560f));
            var modalImg = modalBox.GetComponent<Image>();
            if (MarbleUITheme.ApplySprite(modalImg, MarbleUITheme.ModalWindow, false))
            {
                modalImg.type = Image.Type.Simple;
                modalImg.preserveAspect = false;
            }
            else
            {
                modalImg.color = new Color(0.03f, 0.04f, 0.06f, 0.98f);
            }

            var title = GameBootstrapper.CreateText(modalBox.transform, "SettingsTitle", "SETTINGS", 28,
                new Color(0.95f, 0.97f, 1.0f), TextAnchor.MiddleCenter, new Vector2(0f, 180f), new Vector2(460f, 40f));
            title.font = GameBootstrapper.GetFantasyFont();
            title.fontStyle = FontStyle.Normal;
            title.raycastTarget = false;
            GameBootstrapper.AddTextShadow(title);
            RegisterLoc(title, "SETTINGS", true);

            var sm = SoundManager.Instance;
            Slider musicSlider = null, sfxSlider = null, ambSlider = null;
            Text musicPct = null, sfxPct = null, ambPct = null;
            Text musicBtnLbl = null, sfxBtnLbl = null, ambBtnLbl = null;
            Text langLbl = null, fsLbl = null;

            Action refreshUi = () =>
            {
                var cur = SoundManager.Instance;
                if (cur != null)
                {
                    if (musicSlider != null) musicSlider.SetValueWithoutNotify(cur.bgmVolume);
                    if (musicPct != null) musicPct.text = $"{Mathf.RoundToInt(cur.bgmVolume * 100f)}%";
                    if (musicBtnLbl != null) LocalizationManager.ApplyToText(musicBtnLbl, cur.IsBgmMuted ? "OFF" : "ON", cur.IsBgmMuted ? "OFF" : "ON", false);

                    if (sfxSlider != null) sfxSlider.SetValueWithoutNotify(cur.sfxVolume);
                    if (sfxPct != null) sfxPct.text = $"{Mathf.RoundToInt(cur.sfxVolume * 100f)}%";
                    if (sfxBtnLbl != null) LocalizationManager.ApplyToText(sfxBtnLbl, cur.IsSfxMuted ? "OFF" : "ON", cur.IsSfxMuted ? "OFF" : "ON", false);

                    if (ambSlider != null) ambSlider.SetValueWithoutNotify(cur.ambientVolume);
                    if (ambPct != null) ambPct.text = $"{Mathf.RoundToInt(cur.ambientVolume * 100f)}%";
                    if (ambBtnLbl != null) LocalizationManager.ApplyToText(ambBtnLbl, cur.IsAmbientMuted ? "OFF" : "ON", cur.IsAmbientMuted ? "OFF" : "ON", false);
                }
                if (langLbl != null)
                {
                    string fallbackLang = LocalizationManager.CurrentDef != null
                        ? $"LANGUAGE: {LocalizationManager.CurrentDef.nativeName}"
                        : "LANGUAGE: ENGLISH";
                    LocalizationManager.ApplyToText(langLbl, "LANG_LABEL", fallbackLang, true);
                }
                if (fsLbl != null)
                {
                    string fsKey = Screen.fullScreen ? "DISPLAY_FS" : "DISPLAY_WIN";
                    LocalizationManager.ApplyToText(fsLbl, fsKey, Screen.fullScreen ? "DISPLAY: FULLSCREEN" : "DISPLAY: WINDOWED", true);
                }
            };
            refreshSettingsLocalizationHook = refreshUi;

            // Left Column: Audio Sliders
            BuildAudioRow(modalBox.transform, "MUSIC", -225f, 88f, sm != null ? sm.bgmVolume : 0.65f,
                v => { SoundManager.Instance?.SetBgmVolume(v); refreshUi(); },
                () => { SoundManager.Instance?.ToggleBgmMute(); refreshUi(); },
                out musicSlider, out musicPct, out musicBtnLbl);

            BuildAudioRow(modalBox.transform, "SOUND EFFECTS", -225f, 6f, sm != null ? sm.sfxVolume : 0.85f,
                v => { SoundManager.Instance?.SetSfxVolume(v); refreshUi(); },
                () => { SoundManager.Instance?.ToggleSfxMute(); refreshUi(); },
                out sfxSlider, out sfxPct, out sfxBtnLbl);

            BuildAudioRow(modalBox.transform, "ARENA AMBIENCE", -225f, -76f, sm != null ? sm.ambientVolume : 0.75f,
                v => { SoundManager.Instance?.SetAmbientVolume(v); refreshUi(); },
                () => { SoundManager.Instance?.ToggleAmbientMute(); refreshUi(); },
                out ambSlider, out ambPct, out ambBtnLbl);

            // Right Column: Language & Display
            var langBtn = GameBootstrapper.CreateMenuPlaqueButton(modalBox.transform, "BtnMenuLanguage",
                "LANGUAGE: ENGLISH", new Vector2(236f, 44f), new Vector2(344f, 42f), 16, false,
                () => OpenLanguagePickerModal(parent));
            langLbl = langBtn.GetComponentInChildren<Text>();

            var fsBtn = GameBootstrapper.CreateMenuPlaqueButton(modalBox.transform, "BtnMenuDisplay",
                Screen.fullScreen ? "DISPLAY: FULLSCREEN" : "DISPLAY: WINDOWED",
                new Vector2(236f, -24f), new Vector2(344f, 42f), 16, false,
                () =>
                {
                    if (BattleUIManager.Instance != null) BattleUIManager.Instance.ToggleFullScreen();
                    else Screen.fullScreen = !Screen.fullScreen;
                    refreshUi();
                });
            fsLbl = fsBtn.GetComponentInChildren<Text>();

            var closeBtn = GameBootstrapper.CreateMenuPlaqueButton(modalBox.transform, "BtnMenuSettingsClose", "CLOSE",
                new Vector2(0f, -196f), new Vector2(244f, 48f), 18, true,
                () =>
                {
                    if (languagePickerModal != null) languagePickerModal.SetActive(false);
                    settingsModal.SetActive(false);
                }, playBackSfx: true);
            RegisterLoc(closeBtn.GetComponentInChildren<Text>(), "CLOSE", true);

            refreshUi();
            settingsModal.SetActive(false);
        }

        private void OpenLanguagePickerModal(Transform parent)
        {
            if (languagePickerModal == null)
            {
                BuildLanguagePickerModal(parent);
            }
            RefreshLanguagePickerHighlights();
            languagePickerModal.SetActive(true);
            languagePickerModal.transform.SetAsLastSibling();
        }

        private void BuildLanguagePickerModal(Transform parent)
        {
            languagePickerModal = GameBootstrapper.CreatePanel(parent, "LanguagePickerOverlay",
                new Color(0.01f, 0.014f, 0.024f, 0.88f),
                Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero);

            var modalBox = GameBootstrapper.CreatePanel(languagePickerModal.transform, "LanguagePickerBox", Color.white,
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(1060f, 590f));
            var modalImg = modalBox.GetComponent<Image>();
            if (MarbleUITheme.ApplySprite(modalImg, MarbleUITheme.ModalWindow, false))
            {
                modalImg.type = Image.Type.Simple;
                modalImg.preserveAspect = false;
            }
            else
            {
                modalImg.color = new Color(0.03f, 0.04f, 0.06f, 0.98f);
            }

            var title = GameBootstrapper.CreateText(modalBox.transform, "LangPickerTitle", "LANGUAGE", 26,
                new Color(0.95f, 0.97f, 1.0f), TextAnchor.MiddleCenter, new Vector2(0f, 212f), new Vector2(560f, 38f));
            title.font = LocalizationManager.GetActiveFont(true);
            title.fontStyle = FontStyle.Normal;
            title.raycastTarget = false;
            GameBootstrapper.AddTextShadow(title);
            RegisterLoc(title, "LANG_LABEL", true);

            languagePickerItems.Clear();
            var langs = LocalizationManager.AvailableLanguages;
            const int cols = 3;
            const float btnW = 282f;
            const float btnH = 44f;
            const float colGap = 18f;
            const float rowGap = 10f;
            float startX = -((cols - 1) * (btnW + colGap)) * 0.5f;
            float startY = 148f;

            for (int i = 0; i < langs.Count; i++)
            {
                var def = langs[i];
                int col = i % cols;
                int row = i / cols;
                float px = startX + col * (btnW + colGap);
                float py = startY - row * (btnH + rowGap);

                string capturedCode = def.code;
                var btn = GameBootstrapper.CreateMenuPlaqueButton(modalBox.transform, $"BtnLang_{def.code}",
                    LocalizationManager.FormatNativeName(def),
                    new Vector2(px, py), new Vector2(btnW, btnH), 16, false,
                    () =>
                    {
                        LocalizationManager.SetLanguageCode(capturedCode);
                        RefreshAllLocalizedUI();
                        RefreshLanguagePickerHighlights();
                        languagePickerModal.SetActive(false);
                    });

                var lbl = btn.GetComponentInChildren<Text>();
                if (lbl != null)
                {
                    lbl.font = LocalizationManager.GetFontForLanguage(def, true);
                    lbl.fontStyle = FontStyle.Normal;
                    lbl.resizeTextForBestFit = true;
                    lbl.resizeTextMinSize = 11;
                    lbl.resizeTextMaxSize = 17;
                }
                languagePickerItems.Add((def, btn.GetComponent<Image>(), lbl));
            }

            var closeBtn = GameBootstrapper.CreateMenuPlaqueButton(modalBox.transform, "BtnLangPickerClose", "CLOSE",
                new Vector2(0f, -218f), new Vector2(244f, 46f), 18, true,
                () => languagePickerModal.SetActive(false), playBackSfx: true);
            RegisterLoc(closeBtn.GetComponentInChildren<Text>(), "CLOSE", true);

            RefreshLanguagePickerHighlights();
            languagePickerModal.SetActive(false);
        }

        private void RefreshLanguagePickerHighlights()
        {
            string activeCode = LocalizationManager.CurrentLanguageCode;
            for (int i = 0; i < languagePickerItems.Count; i++)
            {
                var (def, bg, lbl) = languagePickerItems[i];
                bool isSel = string.Equals(def.code, activeCode, StringComparison.OrdinalIgnoreCase);
                if (bg != null)
                {
                    bg.color = isSel ? new Color(1.0f, 0.90f, 0.62f, 1f) : Color.white;
                }
                if (lbl != null)
                {
                    lbl.font = LocalizationManager.GetFontForLanguage(def, true);
                    lbl.fontStyle = FontStyle.Normal;
                    string nativeText = LocalizationManager.FormatNativeName(def);
                    lbl.text = isSel ? $"✓  {nativeText}" : nativeText;
                    lbl.color = isSel ? new Color(1.0f, 0.92f, 0.52f) : new Color(0.92f, 0.95f, 1.0f);
                }
            }
        }

        private static void BuildAudioRow(Transform parent, string label, float centerX, float rowY, float initVal,
            UnityEngine.Events.UnityAction<float> onSlide, UnityEngine.Events.UnityAction onMute,
            out Slider slider, out Text pctTxt, out Text muteLbl)
        {
            var lbl = GameBootstrapper.CreateText(parent, $"Lbl_{label}", label, 14,
                new Color(0.88f, 0.92f, 0.98f), TextAnchor.MiddleLeft, new Vector2(centerX - 80f, rowY + 24f), new Vector2(260f, 22f));
            lbl.font = GameBootstrapper.GetFantasyFont();
            lbl.fontStyle = FontStyle.Normal;
            lbl.raycastTarget = false;
            GameBootstrapper.AddTextShadow(lbl);

            pctTxt = GameBootstrapper.CreateText(parent, $"Pct_{label}", $"{Mathf.RoundToInt(initVal * 100f)}%", 13,
                new Color(0.82f, 0.90f, 0.98f), TextAnchor.MiddleRight, new Vector2(centerX + 128f, rowY + 24f), new Vector2(90f, 22f));
            pctTxt.raycastTarget = false;
            GameBootstrapper.AddTextShadow(pctTxt);

            slider = GameBootstrapper.CreateOrnateVolumeSlider(parent, $"Slider_{label}",
                new Vector2(centerX - 66f, rowY - 8f), new Vector2(280f, 30f), initVal, onSlide);

            var muteBtn = GameBootstrapper.CreateMenuPlaqueButton(parent, $"Mute_{label}", "ON",
                new Vector2(centerX + 150f, rowY - 8f), new Vector2(126f, 30f), 13, false, onMute);
            muteLbl = muteBtn.GetComponentInChildren<Text>();
        }

        // =========================================================================
        // DEVELOPER-ONLY LAB MODAL (Card Simulator + AI Coach Replay + Fresh Match)
        // =========================================================================
        private void BuildDevLabModal(Transform parent)
        {
            devLabModal = GameBootstrapper.CreatePanel(parent, "DevLabOverlay",
                new Color(0.01f, 0.014f, 0.024f, 0.84f),
                Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero);

            var modalBox = GameBootstrapper.CreatePanel(devLabModal.transform, "DevLabBox", Color.white,
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(720f, 440f));
            var modalImg = modalBox.GetComponent<Image>();
            if (MarbleUITheme.ApplySprite(modalImg, MarbleUITheme.ModalWindow, false))
            {
                modalImg.type = Image.Type.Simple;
                modalImg.preserveAspect = false;
            }
            else
            {
                modalImg.color = new Color(0.03f, 0.04f, 0.06f, 0.98f);
            }

            var title = GameBootstrapper.CreateText(modalBox.transform, "DevLabTitle", "DEVELOPER LAB", 24,
                new Color(0.95f, 0.97f, 1.0f), TextAnchor.MiddleCenter, new Vector2(0f, 146f), new Vector2(460f, 36f));
            title.font = GameBootstrapper.GetFantasyFont();
            title.fontStyle = FontStyle.Normal;
            title.raycastTarget = false;
            GameBootstrapper.AddTextShadow(title);

            GameBootstrapper.CreateMenuPlaqueButton(modalBox.transform, "BtnDevSimulator", "CARD QA SIMULATOR",
                new Vector2(0f, 64f), new Vector2(360f, 44f), 16, false,
                () =>
                {
                    devLabModal.SetActive(false);
                    OpenCardSimulator();
                });

            GameBootstrapper.CreateMenuPlaqueButton(modalBox.transform, "BtnDevCoachReplay", "AI COACH REPLAY",
                new Vector2(0f, 4f), new Vector2(360f, 44f), 16, false,
                () =>
                {
                    devLabModal.SetActive(false);
                    OpenAICoachReplay();
                });

            GameBootstrapper.CreateMenuPlaqueButton(modalBox.transform, "BtnDevFreshMatch", "START FRESH RANDOM MATCH",
                new Vector2(0f, -56f), new Vector2(360f, 44f), 15, false,
                () =>
                {
                    devLabModal.SetActive(false);
                    if (GameManager.Instance != null) GameManager.Instance.ConfigureRandomDeckDuel();
                    pendingFreshMatch = true;
                    StartOrResumeMatch();
                });

            GameBootstrapper.CreateMenuPlaqueButton(modalBox.transform, "BtnDevClose", "CLOSE",
                new Vector2(0f, -138f), new Vector2(220f, 44f), 16, true,
                () => devLabModal.SetActive(false), playBackSfx: true);

            devLabModal.SetActive(false);
        }
    }
}
