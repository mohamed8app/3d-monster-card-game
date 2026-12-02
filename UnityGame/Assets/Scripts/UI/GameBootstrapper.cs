using System;
using System.IO;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;
using UnityEngine.EventSystems;
using MonsterCardGame.Core;
using MonsterCardGame.Data;
using MonsterCardGame.Utils;

namespace MonsterCardGame.UI
{
    public class GameBootstrapper : MonoBehaviour
    {
        private static Font defaultFont;
        private static readonly Dictionary<string, Sprite> resourceSpriteCache = new Dictionary<string, Sprite>();
        private static Sprite _circleSprite;
        private static Sprite _ornateFrameSprite;
        private static Sprite _hollowOrnateBorderSprite;
        private static Sprite _beveledButtonSprite;
        private static Sprite _medallionRingSprite;
        private static Sprite _playerSlotPedestalSprite;
        private static Sprite _enemySlotPedestalSprite;
        private static Sprite _summoningCircleSprite;
        private static Sprite _handTraySprite;
        private static Sprite _elementalAuraHaloSprite;
        private static Sprite _circularBlueFlareSprite;
        private static Sprite _mirageRippleSprite;
        private static Sprite _mirageWaveSweepSprite;
        private static Sprite _abilityFlashCoreSprite;
        private static Sprite _abilityShockwaveRingSprite;
        private static Sprite _crossedSwordsSprite;
        private static Sprite _circularSpiritRimSprite;
        private static Sprite _rightwardFlameGlowSprite;
        private static Sprite _spiritCrestSprite;
        private static Sprite _rightWingAltarSprite;

        public static Font GetFont()
        {
            if (defaultFont == null)
            {
                try
                {
                    defaultFont = Resources.Load<Font>("Fonts/ArabicFont");
                }
                catch { }

                if (defaultFont == null)
                {
                    try
                    {
                        defaultFont = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
                    }
                    catch { }
                }

                if (defaultFont == null)
                {
                    try
                    {
                        defaultFont = Resources.GetBuiltinResource<Font>("Arial.ttf");
                    }
                    catch { }
                }
            }
            return defaultFont;
        }

        private static bool TryGetWindowedCliOverride(out int reqW, out int reqH)
        {
            reqW = 1280;
            reqH = 576;
            bool forceWindowed = false;
            try
            {
                string[] args = Environment.GetCommandLineArgs();
                for (int i = 0; i < args.Length; i++)
                {
                    string a = args[i];
                    if (string.Equals(a, "-mobile-preview", StringComparison.OrdinalIgnoreCase))
                    {
                        forceWindowed = true;
                        if (i + 2 < args.Length && int.TryParse(args[i + 1], out int mw) && int.TryParse(args[i + 2], out int mh) && mw >= 320 && mh >= 320)
                        {
                            reqW = mw;
                            reqH = mh;
                        }
                    }
                    else if (string.Equals(a, "-screen-fullscreen", StringComparison.OrdinalIgnoreCase) && i + 1 < args.Length && args[i + 1] == "0")
                    {
                        forceWindowed = true;
                    }
                    else if (string.Equals(a, "-screen-width", StringComparison.OrdinalIgnoreCase) && i + 1 < args.Length && int.TryParse(args[i + 1], out int sw) && sw >= 320)
                    {
                        reqW = sw;
                    }
                    else if (string.Equals(a, "-screen-height", StringComparison.OrdinalIgnoreCase) && i + 1 < args.Length && int.TryParse(args[i + 1], out int sh) && sh >= 320)
                    {
                        reqH = sh;
                    }
                }
            }
            catch { }
            return forceWindowed;
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        private static void ApplyStartupFullscreen()
        {
            EnsureFullScreenDisplay();
        }

        public static void EnsureFullScreenDisplay(bool ignoreCliOverride = false)
        {
            #if UNITY_ANDROID || UNITY_IOS
            Screen.orientation = ScreenOrientation.AutoRotation;
            Screen.autorotateToLandscapeLeft = true;
            Screen.autorotateToLandscapeRight = true;
            Screen.autorotateToPortrait = false;
            Screen.autorotateToPortraitUpsideDown = false;
            Screen.sleepTimeout = SleepTimeout.NeverSleep;
            #elif !UNITY_EDITOR
            if (!ignoreCliOverride && TryGetWindowedCliOverride(out int winW, out int winH))
            {
                Screen.fullScreenMode = FullScreenMode.Windowed;
                Screen.fullScreen = false;
                Screen.SetResolution(winW, winH, FullScreenMode.Windowed);
                return;
            }

            int nativeW = (Display.main != null && Display.main.systemWidth > 0)
                ? Display.main.systemWidth
                : Screen.currentResolution.width;
            int nativeH = (Display.main != null && Display.main.systemHeight > 0)
                ? Display.main.systemHeight
                : Screen.currentResolution.height;

            if (nativeW <= 0 || nativeH <= 0)
            {
                nativeW = 1920;
                nativeH = 1080;
            }

            Screen.fullScreenMode = FullScreenMode.FullScreenWindow;
            Screen.fullScreen = true;
            Screen.SetResolution(nativeW, nativeH, FullScreenMode.FullScreenWindow);
            #endif
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void EnsureScreenPreviewHotkey()
        {
            if (Application.isPlaying && ScreenPreviewController.Instance == null)
            {
                var go = new GameObject("ScreenPreviewController");
                DontDestroyOnLoad(go);
                go.AddComponent<ScreenPreviewController>();
            }
        }

        /// <summary>
        /// Allows cycling desktop/mobile aspect ratio previews at runtime with F10 on any screen.
        /// </summary>
        private class ScreenPreviewController : MonoBehaviour
        {
            public static ScreenPreviewController Instance { get; private set; }
            private int previewMode = 0; // 0=PC Fullscreen, 1=Mobile 20:9, 2=Mobile 16:9, 3=Portrait 9:16
            private float toastTimer = 0f;
            private string toastMsg = "";
            private GUIStyle toastStyle;

            private void Awake()
            {
                if (Instance == null)
                {
                    Instance = this;
                    if (TryGetWindowedCliOverride(out int w, out int h))
                    {
                        previewMode = (w < h) ? 3 : 1;
                        toastMsg = $"Mobile Preview ({w}x{h}) — Press F10 to switch ratio";
                        toastTimer = 4.0f;
                    }
                }
                else
                {
                    Destroy(gameObject);
                }
            }

            private void Update()
            {
                if (toastTimer > 0f) toastTimer -= Time.unscaledDeltaTime;

                if (Input.GetKeyDown(KeyCode.F10))
                {
                    previewMode = (previewMode + 1) % 4;
                    ApplyPreviewMode(previewMode);
                }
            }

            private void ApplyPreviewMode(int mode)
            {
                switch (mode)
                {
                    case 1:
                        Screen.SetResolution(1280, 576, FullScreenMode.Windowed);
                        toastMsg = "Mobile Landscape 20:9 (1280x576) — F10: Next";
                        break;
                    case 2:
                        Screen.SetResolution(1184, 666, FullScreenMode.Windowed);
                        toastMsg = "Mobile Landscape 16:9 (1184x666) — F10: Next";
                        break;
                    case 3:
                        Screen.SetResolution(405, 720, FullScreenMode.Windowed);
                        toastMsg = "Mobile Portrait 9:16 (405x720) — F10: PC Fullscreen";
                        break;
                    default:
                        EnsureFullScreenDisplay(ignoreCliOverride: true);
                        toastMsg = "PC Fullscreen Mode — F10: Mobile Preview";
                        break;
                }
                toastTimer = 3.2f;
            }

            private void OnGUI()
            {
                if (toastTimer <= 0f || string.IsNullOrEmpty(toastMsg)) return;
                if (toastStyle == null)
                {
                    toastStyle = new GUIStyle(GUI.skin.box);
                    toastStyle.fontSize = 14;
                    toastStyle.fontStyle = FontStyle.Bold;
                    toastStyle.alignment = TextAnchor.MiddleCenter;
                    toastStyle.normal.textColor = new Color(0.95f, 0.97f, 1f, 1f);
                }
                float w = 430f;
                float h = 30f;
                GUI.Box(new Rect((Screen.width - w) * 0.5f, 8f, w, h), toastMsg, toastStyle);
            }
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        public static void AutoInitializeGame()
        {
            if (Application.isPlaying)
            {
                EnsureFullScreenDisplay();

                // Remove any pre-baked scene objects to ensure all frames, sprites, and UI elements are constructed freshly in memory
                var oldGms = FindObjectsOfType<GameManager>();
                for (int i = 0; i < oldGms.Length; i++)
                {
                    if (oldGms[i] != null) DestroyImmediate(oldGms[i].gameObject);
                }

                var oldUis = FindObjectsOfType<BattleUIManager>();
                for (int i = 0; i < oldUis.Length; i++)
                {
                    if (oldUis[i] != null) DestroyImmediate(oldUis[i].gameObject);
                }

                var oldCanvas = GameObject.Find("MainCanvas");
                if (oldCanvas != null) DestroyImmediate(oldCanvas);

                // Reset static sprite caches so updated assets reload freshly from disk
                _rightWingAltarSprite = null;
                _handTraySprite = null;
            }
            else if (FindObjectOfType<GameManager>() != null)
            {
                return;
            }

            Debug.Log("🚀 Building AAA Fantasy Tactical Battlefield & Zonal UI...");

            // 1. Camera & Audio
            EnsureCamera();
            EnsureSoundManager();

            // 2. EventSystem & Input
            EnsureEventSystem();

            // 3. Main Canvas
            var canvas = CreateMainCanvas();

            // 4. Core Game Objects
            var gameManagerObj = new GameObject("GameManager");
            var gm = gameManagerObj.AddComponent<GameManager>();
            var combatSystem = gameManagerObj.AddComponent<CombatSystem>();

            var playerObj = new GameObject("HumanPlayer");
            playerObj.transform.SetParent(gameManagerObj.transform);
            var humanPlayer = playerObj.AddComponent<PlayerState>();
            humanPlayer.playerName = "Supreme Commander (You)";

            var aiObj = new GameObject("AIOpponent");
            aiObj.transform.SetParent(gameManagerObj.transform);
            var aiPlayer = aiObj.AddComponent<PlayerState>();
            aiPlayer.playerName = "Shadow Warlord (Enemy)";
            var aiBrain = aiObj.AddComponent<AIOpponent>();
            aiBrain.aiPlayer = aiPlayer;
            aiBrain.humanPlayer = humanPlayer;

            gm.humanPlayer = humanPlayer;
            gm.aiPlayer = aiPlayer;
            gm.aiOpponent = aiBrain;

            // 5. Build 6 Board Slots per Player
            for (int i = 0; i < 6; i++)
            {
                var pSlotObj = new GameObject($"Player_Slot_{i}");
                pSlotObj.transform.SetParent(playerObj.transform);
                var pSlot = pSlotObj.AddComponent<BoardSlot>();
                pSlot.Initialize(i, true);
                humanPlayer.slots[i] = pSlot;

                var eSlotObj = new GameObject($"Enemy_Slot_{i}");
                eSlotObj.transform.SetParent(aiObj.transform);
                var eSlot = eSlotObj.AddComponent<BoardSlot>();
                eSlot.Initialize(i, false);
                aiPlayer.slots[i] = eSlot;
            }

            // 6. Build Interactive Visual Arena on Canvas
            var uiManagerObj = new GameObject("BattleUIManager");
            uiManagerObj.transform.SetParent(canvas.transform);
            var ui = uiManagerObj.AddComponent<BattleUIManager>();

            BuildVisualArena(canvas.transform, ui, humanPlayer, aiPlayer);

            // 7. Link Database Asset & Start Match
            var jsonAsset = Resources.Load<TextAsset>("monsters_150");
            gm.monstersJsonFile = jsonAsset;

            Debug.Log("🎉 AAA Fantasy Tactical Battlefield built! Ready for battle.");
        }

        private static void EnsureCamera()
        {
            Camera cam = Camera.main;
            if (cam == null)
            {
                var camObj = new GameObject("Main Camera");
                cam = camObj.AddComponent<Camera>();
                camObj.tag = "MainCamera";
                camObj.transform.position = new Vector3(0, 0, -10);
                cam.clearFlags = CameraClearFlags.SolidColor;
                cam.backgroundColor = new Color(0.04f, 0.05f, 0.08f);
            }

            if (cam.GetComponent<AudioListener>() == null)
            {
                cam.gameObject.AddComponent<AudioListener>();
            }
        }

        private static void EnsureSoundManager()
        {
            if (UnityEngine.Object.FindAnyObjectByType<MonsterCardGame.Audio.SoundManager>() == null)
            {
                var smObj = new GameObject("SoundManager");
                smObj.AddComponent<MonsterCardGame.Audio.SoundManager>();
            }
        }

        private static void EnsureEventSystem()
        {
            if (FindObjectOfType<EventSystem>() == null)
            {
                var esObj = new GameObject("EventSystem");
                esObj.AddComponent<EventSystem>();
                esObj.AddComponent<StandaloneInputModule>();
            }
        }

        private static Canvas CreateMainCanvas()
        {
            var canvasObj = new GameObject("MainCanvas");
            var canvas = canvasObj.AddComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            canvas.pixelPerfect = false;

            var scaler = canvasObj.AddComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(1920, 1080);
            scaler.screenMatchMode = CanvasScaler.ScreenMatchMode.Expand;
            scaler.matchWidthOrHeight = 0.5f;
            scaler.dynamicPixelsPerUnit = 2.5f;

            canvasObj.AddComponent<GraphicRaycaster>();
            return canvas;
        }

        public static Sprite LoadResourceSprite(string resPath)
        {
            if (resourceSpriteCache.TryGetValue(resPath, out Sprite cached) && cached != null)
            {
                return cached;
            }
            var tex = Resources.Load<Texture2D>(resPath);
            if (tex != null)
            {
                var sp = Sprite.Create(tex, new Rect(0, 0, tex.width, tex.height), new Vector2(0.5f, 0.5f));
                resourceSpriteCache[resPath] = sp;
                return sp;
            }
            return null;
        }

        private static GameObject CreateAnchoredBox(Transform parent, string name, Color color, Vector2 anchorMin, Vector2 anchorMax, bool raycast = false)
        {
            var obj = new GameObject(name);
            obj.transform.SetParent(parent, false);
            var rt = obj.AddComponent<RectTransform>();
            rt.anchorMin = anchorMin;
            rt.anchorMax = anchorMax;
            rt.offsetMin = Vector2.zero;
            rt.offsetMax = Vector2.zero;
            var img = obj.AddComponent<Image>();
            img.color = color;
            img.raycastTarget = raycast;
            return obj;
        }

        private static void BuildVisualArena(Transform canvas, BattleUIManager ui, PlayerState human, PlayerState ai)
        {
            // 0.0 Master Screen Container for whole-screen tremor & unified visuals (Zero black bars PC + Mobile!)
            var screenRoot = CreatePanel(canvas, "ScreenRootContainer", Color.clear,
                Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero);
            var screenRootImg = screenRoot.GetComponent<Image>();
            if (screenRootImg != null) screenRootImg.raycastTarget = false;

            // Unified Dark Obsidian Backdrop behind everything
            var mainBg = CreatePanel(screenRoot.transform, "MainCanvasBackground", new Color(0.03f, 0.04f, 0.06f, 1f),
                Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero);
            mainBg.transform.SetAsFirstSibling();

            Sprite masterFrameSprite = LoadResourceSprite("ui_master_board_frame");
            Sprite arenaGroundSprite = LoadResourceSprite("arena_ground");

            // =========================================================================
            // ZONE 1: Center Battlefield Arena Window (sits BEHIND the 2K ultra-slim brass frame!)
            // Exact 2K window: X = 0.2398..0.7602, Unity Y = 0.1826..0.8174 (with 0.002 bleed under frame)
            // =========================================================================
            var centerBoard = CreateAnchoredBox(screenRoot.transform, "CenterBattleBoard", new Color(0.04f, 0.05f, 0.08f, 1f),
                new Vector2(0.2378f, 0.1806f), new Vector2(0.7622f, 0.8194f), false);
            ui.centerBoardRect = centerBoard.GetComponent<RectTransform>();

            // 1.1 Open Battle Plain Ground & Live Environment Video Layer
            var bgObj = new GameObject("ArenaBackground");
            bgObj.transform.SetParent(centerBoard.transform, false);
            bgObj.transform.SetAsFirstSibling();
            var bgRect = bgObj.AddComponent<RectTransform>();
            bgRect.anchorMin = Vector2.zero;
            bgRect.anchorMax = Vector2.one;
            bgRect.sizeDelta = Vector2.zero;
            var bgImg = bgObj.AddComponent<Image>();
            bgImg.raycastTarget = false;
            if (arenaGroundSprite != null)
            {
                bgImg.sprite = arenaGroundSprite;
                bgImg.color = Color.white;
            }
            else
            {
                bgImg.color = new Color(0.12f, 0.16f, 0.14f, 1f);
            }

            // 1.2 Dynamic Weather & Atmosphere Overlay inside CenterBattleBoard
            var atmosObj = new GameObject("EnvironmentAtmosphereOverlay");
            atmosObj.transform.SetParent(centerBoard.transform, false);
            atmosObj.transform.SetSiblingIndex(1);
            var atmosRect = atmosObj.AddComponent<RectTransform>();
            atmosRect.anchorMin = Vector2.zero;
            atmosRect.anchorMax = Vector2.one;
            atmosRect.sizeDelta = Vector2.zero;
            var atmosImg = atmosObj.AddComponent<Image>();
            atmosImg.color = Color.clear;
            atmosImg.raycastTarget = false;
            ui.envAtmosphereOverlay = atmosImg;

            // =========================================================================
            // ZONE 1.5: UNIFIED HAND-PAINTED ANTIQUE BRASS & WALNUT MASTER FRAME
            // Covers 100% edge-to-edge over PC (16:9) & Mobile (20:9+) with punched center window!
            // =========================================================================
            var masterFrameObj = CreateAnchoredBox(screenRoot.transform, "MasterBoardFrameOverlay", Color.white,
                Vector2.zero, Vector2.one, false);
            var masterImg = masterFrameObj.GetComponent<Image>();
            if (masterFrameSprite != null)
            {
                masterImg.sprite = masterFrameSprite;
                masterImg.preserveAspect = false;
                masterImg.color = Color.white;
            }
            else
            {
                masterImg.color = Color.clear;
            }

            // =========================================================================
            // ZONE 1.8: 12 Tactical Battlefield Slots ABOVE frame overlay (orbs & pills never clip!)
            // =========================================================================
            var slotsOverlay = new GameObject("BattleSlotsOverlay");
            slotsOverlay.transform.SetParent(screenRoot.transform, false);
            var slotsRt = slotsOverlay.AddComponent<RectTransform>();
            slotsRt.anchorMin = new Vector2(0.2414f, 0.1850f);
            slotsRt.anchorMax = new Vector2(0.7586f, 0.8150f);
            slotsRt.offsetMin = Vector2.zero;
            slotsRt.offsetMax = Vector2.zero;
            BuildSlotsRow(slotsOverlay.transform, ui, ai, false);
            BuildSlotsRow(slotsOverlay.transform, ui, human, true);

            // =========================================================================
            // ZONE 2 & 3: Top Enemy Hand & Bottom Player Hand over Painted Walnut Trays
            // =========================================================================
            BuildHandDock(screenRoot.transform, ui, false, null);
            BuildHandDock(screenRoot.transform, ui, true, null);

            // =========================================================================
            // ZONE 4: LEFT WING SOCKETS (Anchored cleanly onto 2K painted sockets)
            // =========================================================================
            BuildCommanderCitadel(screenRoot.transform, ui, false, null);
            BuildCommanderCitadel(screenRoot.transform, ui, true, null);

            // 4.1 Painted Scroll Icon Button -> Toggles Battle Chronicle Drawer
            var chronicleBtnObj = CreateAnchoredBox(screenRoot.transform, "LeftChronicleIconBtn", new Color(1f, 1f, 1f, 0f),
                new Vector2(0.0164f, 0.7236f), new Vector2(0.1117f, 0.7667f), true);
            var chronicleBtn = chronicleBtnObj.AddComponent<Button>();
            chronicleBtn.targetGraphic = chronicleBtnObj.GetComponent<Image>();
            chronicleBtn.onClick.AddListener(() => { ui.ToggleCombatLogDrawer(); });

            // 4.2 Painted Gear Icon Button -> Opens Main Menu / Settings
            var gearBtnObj = CreateAnchoredBox(screenRoot.transform, "LeftMenuGearIconBtn", new Color(1f, 1f, 1f, 0f),
                new Vector2(0.1227f, 0.7236f), new Vector2(0.2180f, 0.7667f), true);
            var gearBtn = gearBtnObj.AddComponent<Button>();
            gearBtn.targetGraphic = gearBtnObj.GetComponent<Image>();
            gearBtn.onClick.AddListener(() =>
            {
                if (CardGalleryUIManager.Instance != null) CardGalleryUIManager.Instance.ShowMainMenu();
                else ui.OnQuitClicked();
            });

            // 4.3 MASSIVE Central Card Inspector Chamber (exact 2K brass recess X:0.0120..0.2225, Y:0.2375..0.6958)
            var detailsPanel = CreateAnchoredBox(screenRoot.transform, "CardDetailsInspectorPanel", new Color(0f, 0f, 0f, 0f),
                new Vector2(0.0120f, 0.2375f), new Vector2(0.2225f, 0.6958f), false);
            ui.cardDetailsPanel = detailsPanel;

            // Header bar (Top 14%: Card Name + Sapphire Cost Circle)
            var detailHeaderBar = CreateAnchoredBox(detailsPanel.transform, "DetailHeaderBar", new Color(0.07f, 0.09f, 0.13f, 0.72f),
                new Vector2(0.02f, 0.85f), new Vector2(0.98f, 0.98f), false);

            var nameObj = new GameObject("DetailName");
            nameObj.transform.SetParent(detailHeaderBar.transform, false);
            var nameRt = nameObj.AddComponent<RectTransform>();
            nameRt.anchorMin = new Vector2(0.03f, 0.05f);
            nameRt.anchorMax = new Vector2(0.82f, 0.95f);
            nameRt.offsetMin = Vector2.zero;
            nameRt.offsetMax = Vector2.zero;
            ui.detailNameText = nameObj.AddComponent<Text>();
            ui.detailNameText.font = GetFont();
            ui.detailNameText.fontStyle = FontStyle.Bold;
            ui.detailNameText.text = "Select a Card";
            ui.detailNameText.fontSize = 16;
            ui.detailNameText.color = new Color(0.95f, 0.96f, 0.99f);
            ui.detailNameText.alignment = TextAnchor.MiddleLeft;
            ui.detailNameText.resizeTextForBestFit = true;
            ui.detailNameText.resizeTextMinSize = 12;
            ui.detailNameText.resizeTextMaxSize = 18;
            AddTextShadow(ui.detailNameText);

            var costHolder = CreateAnchoredBox(detailHeaderBar.transform, "FullCostCircle", new Color(0.14f, 0.36f, 0.68f, 1f),
                new Vector2(0.84f, 0.10f), new Vector2(0.97f, 0.90f), false);
            costHolder.GetComponent<Image>().sprite = GetCircleSprite();
            var costTxtObj = new GameObject("MedallionText");
            costTxtObj.transform.SetParent(costHolder.transform, false);
            var costTxtRt = costTxtObj.AddComponent<RectTransform>();
            costTxtRt.anchorMin = Vector2.zero;
            costTxtRt.anchorMax = Vector2.one;
            costTxtRt.offsetMin = Vector2.zero;
            costTxtRt.offsetMax = Vector2.zero;
            ui.detailCostText = costTxtObj.AddComponent<Text>();
            ui.detailCostText.font = GetFont();
            ui.detailCostText.fontStyle = FontStyle.Bold;
            ui.detailCostText.text = "-";
            ui.detailCostText.fontSize = 16;
            ui.detailCostText.color = Color.white;
            ui.detailCostText.alignment = TextAnchor.MiddleCenter;
            AddTextShadow(ui.detailCostText);

            // Art window removed per clean text-first inspector layout (full width for stats, cost & skills!)
            ui.detailCardArt = null;

            var metaBar = CreateAnchoredBox(detailsPanel.transform, "MetaBar", new Color(0.08f, 0.10f, 0.15f, 0.84f),
                new Vector2(0.02f, 0.75f), new Vector2(0.98f, 0.83f), false);
            var metaTxtObj = new GameObject("DetailMeta");
            metaTxtObj.transform.SetParent(metaBar.transform, false);
            var metaRt = metaTxtObj.AddComponent<RectTransform>();
            metaRt.anchorMin = new Vector2(0.03f, 0.04f);
            metaRt.anchorMax = new Vector2(0.97f, 0.96f);
            metaRt.offsetMin = Vector2.zero;
            metaRt.offsetMax = Vector2.zero;
            ui.detailMetaText = metaTxtObj.AddComponent<Text>();
            ui.detailMetaText.font = GetFont();
            ui.detailMetaText.fontStyle = FontStyle.Bold;
            ui.detailMetaText.text = "Tap any card";
            ui.detailMetaText.fontSize = 14;
            ui.detailMetaText.color = new Color(0.76f, 0.88f, 0.98f);
            ui.detailMetaText.alignment = TextAnchor.MiddleCenter;
            ui.detailMetaText.resizeTextForBestFit = true;
            ui.detailMetaText.resizeTextMinSize = 10;
            ui.detailMetaText.resizeTextMaxSize = 15;
            AddTextShadow(ui.detailMetaText);

            var atkBadge = CreateAnchoredBox(detailsPanel.transform, "FullAtkBadge", new Color(0.40f, 0.12f, 0.14f, 0.94f),
                new Vector2(0.02f, 0.63f), new Vector2(0.49f, 0.73f), false);
            var atkTxtObj = new GameObject("AtkText");
            atkTxtObj.transform.SetParent(atkBadge.transform, false);
            var atkRt = atkTxtObj.AddComponent<RectTransform>();
            atkRt.anchorMin = Vector2.zero; atkRt.anchorMax = Vector2.one; atkRt.offsetMin = Vector2.zero; atkRt.offsetMax = Vector2.zero;
            ui.detailAtkText = atkTxtObj.AddComponent<Text>();
            ui.detailAtkText.font = GetFont(); ui.detailAtkText.fontStyle = FontStyle.Bold; ui.detailAtkText.text = "ATK  -";
            ui.detailAtkText.fontSize = 16; ui.detailAtkText.color = new Color(1f, 0.90f, 0.90f); ui.detailAtkText.alignment = TextAnchor.MiddleCenter;
            ui.detailAtkText.resizeTextForBestFit = true; ui.detailAtkText.resizeTextMinSize = 12; ui.detailAtkText.resizeTextMaxSize = 18;
            AddTextShadow(ui.detailAtkText);

            var defBadge = CreateAnchoredBox(detailsPanel.transform, "FullDefBadge", new Color(0.12f, 0.34f, 0.19f, 0.94f),
                new Vector2(0.51f, 0.63f), new Vector2(0.98f, 0.73f), false);
            var defTxtObj = new GameObject("DefText");
            defTxtObj.transform.SetParent(defBadge.transform, false);
            var defRt = defTxtObj.AddComponent<RectTransform>();
            defRt.anchorMin = Vector2.zero; defRt.anchorMax = Vector2.one; defRt.offsetMin = Vector2.zero; defRt.offsetMax = Vector2.zero;
            ui.detailDefText = defTxtObj.AddComponent<Text>();
            ui.detailDefText.font = GetFont(); ui.detailDefText.fontStyle = FontStyle.Bold; ui.detailDefText.text = "DEF  -";
            ui.detailDefText.fontSize = 16; ui.detailDefText.color = new Color(0.90f, 1f, 0.92f); ui.detailDefText.alignment = TextAnchor.MiddleCenter;
            ui.detailDefText.resizeTextForBestFit = true; ui.detailDefText.resizeTextMinSize = 12; ui.detailDefText.resizeTextMaxSize = 18;
            AddTextShadow(ui.detailDefText);

            var statusBadge = CreateAnchoredBox(detailsPanel.transform, "DetailStatusBadge", new Color(0.07f, 0.10f, 0.14f, 0.90f),
                new Vector2(0.02f, 0.53f), new Vector2(0.98f, 0.61f), false);
            var stTxtObj = new GameObject("DetailStatus");
            stTxtObj.transform.SetParent(statusBadge.transform, false);
            var stRt = stTxtObj.AddComponent<RectTransform>();
            stRt.anchorMin = new Vector2(0.03f, 0.04f); stRt.anchorMax = new Vector2(0.97f, 0.96f); stRt.offsetMin = Vector2.zero; stRt.offsetMax = Vector2.zero;
            ui.detailStatusText = stTxtObj.AddComponent<Text>();
            ui.detailStatusText.font = GetFont(); ui.detailStatusText.fontStyle = FontStyle.Bold; ui.detailStatusText.text = "Ready";
            ui.detailStatusText.fontSize = 13; ui.detailStatusText.color = new Color(0.54f, 0.92f, 0.70f); ui.detailStatusText.alignment = TextAnchor.MiddleCenter;
            ui.detailStatusText.horizontalOverflow = HorizontalWrapMode.Wrap; ui.detailStatusText.verticalOverflow = VerticalWrapMode.Truncate;
            ui.detailStatusText.resizeTextForBestFit = true; ui.detailStatusText.resizeTextMinSize = 10; ui.detailStatusText.resizeTextMaxSize = 14;
            ui.detailStatsText = ui.detailStatusText;

            // Lower Half (Y: 0.02..0.51): Spacious full-width Card Skills & Effects Box
            var descBox = CreateAnchoredBox(detailsPanel.transform, "DescBox", new Color(0.03f, 0.04f, 0.06f, 0.65f),
                new Vector2(0.02f, 0.02f), new Vector2(0.98f, 0.51f), false);
            var descObj = new GameObject("DetailDesc");
            descObj.transform.SetParent(descBox.transform, false);
            var descRt = descObj.AddComponent<RectTransform>();
            descRt.anchorMin = Vector2.zero;
            descRt.anchorMax = Vector2.one;
            descRt.offsetMin = new Vector2(10, 8);
            descRt.offsetMax = new Vector2(-10, -8);
            ui.detailDescText = descObj.AddComponent<Text>();
            ui.detailDescText.font = GetFont();
            ui.detailDescText.text = "Tap any Monster, Spell, Covenant, Environment, or Spirit to inspect full abilities and effects.";
            ui.detailDescText.fontSize = 16;
            ui.detailDescText.color = new Color(0.94f, 0.96f, 0.99f);
            ui.detailDescText.alignment = TextAnchor.UpperLeft;
            ui.detailDescText.horizontalOverflow = HorizontalWrapMode.Wrap;
            ui.detailDescText.verticalOverflow = VerticalWrapMode.Truncate;
            ui.detailDescText.resizeTextForBestFit = true;
            ui.detailDescText.resizeTextMinSize = 12;
            ui.detailDescText.resizeTextMaxSize = 18;
            ui.detailDescText.lineSpacing = 1.15f;
            AddTextShadow(ui.detailDescText);

            // 4.4 Hidden-by-default Battle Chronicle Popup Drawer (opened via Scroll Icon Button)
            BuildScrollableCombatLog(screenRoot.transform, ui, 0f, 440f);

            // =========================================================================
            // ZONE 5: RIGHT WING SOCKETS (Exact 2K layout coordinates)
            // =========================================================================
            // Top-Right Crimson Ribbon -> TopTurnBar (hosts Gallery / Deck / Menu quick buttons)
            var turnBadgePanel = CreateAnchoredBox(screenRoot.transform, "TopTurnBar", Color.clear,
                new Vector2(0.7742f, 0.9625f), new Vector2(0.9914f, 0.9875f), false);
            ui.turnInfoText = CreateText(turnBadgePanel.transform, "TurnInfoText", "", 12,
                new Color(0.95f, 0.96f, 1.0f), TextAnchor.MiddleCenter, Vector2.zero, new Vector2(300, 28));
            ui.turnInfoText.gameObject.SetActive(false);

            // Lower-Right Steel-Blue Ribbon Title ("PLAYER SPIRIT & COVENANT")
            var playerRightRibbon = CreateAnchoredBox(screenRoot.transform, "PlayerRightSpiritRibbon", Color.clear,
                new Vector2(0.7742f, 0.4194f), new Vector2(0.9914f, 0.4444f), false);
            var prRibTxtObj = new GameObject("PlayerRightRibbonText");
            prRibTxtObj.transform.SetParent(playerRightRibbon.transform, false);
            var prRibRt = prRibTxtObj.AddComponent<RectTransform>();
            prRibRt.anchorMin = Vector2.zero; prRibRt.anchorMax = Vector2.one; prRibRt.offsetMin = Vector2.zero; prRibRt.offsetMax = Vector2.zero;
            var prRibTxt = prRibTxtObj.AddComponent<Text>();
            prRibTxt.font = GetFont();
            prRibTxt.fontStyle = FontStyle.Bold;
            prRibTxt.text = "PLAYER SPIRIT & COVENANT";
            prRibTxt.fontSize = 12;
            prRibTxt.color = new Color(0.86f, 0.93f, 1.0f);
            prRibTxt.alignment = TextAnchor.MiddleCenter;
            prRibTxt.resizeTextForBestFit = true; prRibTxt.resizeTextMinSize = 9; prRibTxt.resizeTextMaxSize = 13;
            prRibTxt.raycastTarget = false;
            AddTextShadow(prRibTxt);

            ui.endTurnButton = null;
            ui.quitButton = null;

            // Row 1: Enemy Spirit Circle (left) + Enemy Dedicated Covenant Slot (right)
            BuildSideLeaderSlot(screenRoot.transform, ui, false, 0f, 0f, 0f);
            BuildSideCovenantSlot(screenRoot.transform, ui, false);

            // Row 2: Shared Environment Card Slot (centered inside painted brass diamond frame)
            BuildSharedEnvironmentSlot(screenRoot.transform, ui, 0f, 0f, 0f, 0f);

            // Row 3: Player Spirit Circle (left) + Player Dedicated Covenant Slot (right)
            BuildSideLeaderSlot(screenRoot.transform, ui, true, 0f, 0f, 0f);
            BuildSideCovenantSlot(screenRoot.transform, ui, true);

            // Row 4: Golden Hourglass End Turn (left) + Cyan Crystal Aether Draw (right)
            BuildAstralHourglassMedallion(screenRoot.transform, ui);
            BuildAetherDrawButton(screenRoot.transform, ui);

            // 10.5 Top-Level Overlay for Card Flight Animations
            var flightLayerObj = new GameObject("CardFlightLayer");
            flightLayerObj.transform.SetParent(screenRoot.transform, false);
            var flightLayerRect = flightLayerObj.AddComponent<RectTransform>();
            flightLayerRect.anchorMin = Vector2.zero;
            flightLayerRect.anchorMax = Vector2.one;
            flightLayerRect.sizeDelta = Vector2.zero;
            flightLayerRect.anchoredPosition = Vector2.zero;
            ui.cardFlightLayer = flightLayerRect;

            // 11. Epic Game Over Modal
            BuildGameOverModal(canvas, ui);

            // 11.5 Card QA Simulator Sandbox Overlay
            CardSimulatorManager.AttachToBattleScreen(screenRoot.transform, ui);

            // Keep the Battle Arena deactivated until player clicks START GAME
            screenRoot.SetActive(false);

            // 12. Standalone Start Screen & Card Gallery
            CardGalleryUIManager.AttachToCanvas(canvas, turnBadgePanel.transform, screenRoot);
        }

        private static void BuildAstralHourglassMedallion(Transform screenRoot, BattleUIManager ui)
        {
            // Anchored directly over the 2K Golden Hourglass medallion (Right Wing Row 4 Left)
            var anchor = new GameObject("AstralHourglassMedallion");
            anchor.transform.SetParent(screenRoot, false);
            var anchorRect = anchor.AddComponent<RectTransform>();
            anchorRect.anchorMin = new Vector2(0.7898f, 0.0389f);
            anchorRect.anchorMax = new Vector2(0.8633f, 0.1694f);
            anchorRect.offsetMin = Vector2.zero;
            anchorRect.offsetMax = Vector2.zero;

            var hitImg = anchor.AddComponent<Image>();
            hitImg.sprite = GetCircleSprite();
            hitImg.color = new Color(1f, 1f, 1f, 0.004f); // Transparent so hand-painted golden hourglass shines!
            hitImg.raycastTarget = true;

            var scalePivotObj = new GameObject("MedallionScalePivot");
            scalePivotObj.transform.SetParent(anchor.transform, false);
            var scaleRect = scalePivotObj.AddComponent<RectTransform>();
            scaleRect.anchorMin = Vector2.zero;
            scaleRect.anchorMax = Vector2.one;
            scaleRect.offsetMin = Vector2.zero;
            scaleRect.offsetMax = Vector2.zero;

            // Subtle breathing glow halo over painted golden hourglass
            var haloObj = new GameObject("HourglassAuraHalo");
            haloObj.transform.SetParent(scalePivotObj.transform, false);
            var haloRect = haloObj.AddComponent<RectTransform>();
            haloRect.anchorMin = new Vector2(-0.15f, -0.15f);
            haloRect.anchorMax = new Vector2(1.15f, 1.15f);
            haloRect.offsetMin = Vector2.zero;
            haloRect.offsetMax = Vector2.zero;
            var haloImg = haloObj.AddComponent<Image>();
            haloImg.sprite = GetCircularBlueFlareSprite();
            haloImg.color = new Color(1.0f, 0.82f, 0.30f, 0.28f);
            haloImg.raycastTarget = false;

            // Spinning subtle astrolabe ring rim around painted hourglass
            var ringObj = new GameObject("HourglassRuneRing");
            ringObj.transform.SetParent(scalePivotObj.transform, false);
            var ringRect = ringObj.AddComponent<RectTransform>();
            ringRect.anchorMin = new Vector2(-0.04f, -0.04f);
            ringRect.anchorMax = new Vector2(1.04f, 1.04f);
            ringRect.offsetMin = Vector2.zero;
            ringRect.offsetMax = Vector2.zero;
            var ringImg = ringObj.AddComponent<Image>();
            ringImg.sprite = GetSummoningCircleSprite();
            ringImg.color = new Color(1.0f, 0.86f, 0.42f, 0.40f);
            ringImg.raycastTarget = false;

            // Crisp nameplate pill tucked cleanly underneath the 2K golden hourglass medallion
            var plaque = CreateAnchoredBox(anchor.transform, "HourglassNameplate", new Color(0.05f, 0.06f, 0.10f, 0.90f),
                new Vector2(-0.08f, -0.25f), new Vector2(1.08f, -0.02f), true);
            var plaqueImg = plaque.GetComponent<Image>();
            var plaqueOut = plaque.AddComponent<Outline>();
            plaqueOut.effectColor = new Color(0.86f, 0.68f, 0.28f, 0.92f);
            plaqueOut.effectDistance = new Vector2(1.2f, 1.2f);

            var capObj = new GameObject("HourglassCaption");
            capObj.transform.SetParent(plaque.transform, false);
            var capRt = capObj.AddComponent<RectTransform>();
            capRt.anchorMin = Vector2.zero; capRt.anchorMax = Vector2.one; capRt.offsetMin = Vector2.zero; capRt.offsetMax = Vector2.zero;
            var captionTxt = capObj.AddComponent<Text>();
            captionTxt.font = GetFont();
            captionTxt.fontStyle = FontStyle.Bold;
            captionTxt.text = "⏳ PASS TURN";
            captionTxt.fontSize = 12;
            captionTxt.color = new Color(1f, 0.92f, 0.68f);
            captionTxt.alignment = TextAnchor.MiddleCenter;
            captionTxt.resizeTextForBestFit = true;
            captionTxt.resizeTextMinSize = 9;
            captionTxt.resizeTextMaxSize = 13;
            captionTxt.raycastTarget = false;
            AddTextShadow(captionTxt);

            var btn = anchor.AddComponent<Button>();
            btn.transition = Selectable.Transition.None;
            btn.navigation = new Navigation { mode = Navigation.Mode.None };
            btn.targetGraphic = hitImg;

            var ctrl = anchor.AddComponent<AstralHourglassControl>();
            ctrl.hourglassButton = btn;
            ctrl.scalePivot = scaleRect;
            ctrl.flipPivot = null;
            ctrl.medallionImage = null;
            ctrl.outerRuneRing = ringImg;
            ctrl.glowHalo = haloImg;
            ctrl.flareCore = null;
            ctrl.captionText = captionTxt;
            ctrl.captionBgImage = plaqueImg;
            ctrl.BindButton();

            ui.hourglassControl = ctrl;
        }

        private static void BuildAetherDrawButton(Transform screenRoot, BattleUIManager ui)
        {
            // Anchored directly over the 2K Glowing Cyan Crystal medallion (Right Wing Row 4 Right)
            var btnObj = CreateAnchoredBox(screenRoot, "AetherDrawButton", new Color(1f, 1f, 1f, 0.004f),
                new Vector2(0.9023f, 0.0389f), new Vector2(0.9758f, 0.1694f), true);
            btnObj.GetComponent<Image>().sprite = GetCircleSprite();

            var btn = btnObj.AddComponent<Button>();
            btn.targetGraphic = btnObj.GetComponent<Image>();
            btn.navigation = new Navigation { mode = Navigation.Mode.None };
            btn.onClick.AddListener(() => { GameManager.Instance?.OnPlayerAetherDrawClicked(); });

            // Crisp pill label tucked cleanly underneath the glowing cyan crystal
            var pill = CreateAnchoredBox(btnObj.transform, "AetherDrawLabelPill", new Color(0.05f, 0.10f, 0.16f, 0.90f),
                new Vector2(-0.08f, -0.25f), new Vector2(1.08f, -0.02f), false);
            var outline = pill.AddComponent<Outline>();
            outline.effectColor = new Color(0.32f, 0.84f, 1.0f, 0.92f);
            outline.effectDistance = new Vector2(1.2f, 1.2f);

            var txtObj = new GameObject("AetherDrawText");
            txtObj.transform.SetParent(pill.transform, false);
            var txtRt = txtObj.AddComponent<RectTransform>();
            txtRt.anchorMin = Vector2.zero; txtRt.anchorMax = Vector2.one; txtRt.offsetMin = Vector2.zero; txtRt.offsetMax = Vector2.zero;
            var txt = txtObj.AddComponent<Text>();
            txt.font = GetFont();
            txt.fontStyle = FontStyle.Bold;
            txt.text = "✨ DRAW (2💧)";
            txt.fontSize = 12;
            txt.color = new Color(0.84f, 0.98f, 1.0f);
            txt.alignment = TextAnchor.MiddleCenter;
            txt.resizeTextForBestFit = true;
            txt.resizeTextMinSize = 9;
            txt.resizeTextMaxSize = 13;
            txt.raycastTarget = false;
            AddTextShadow(txt);

            ui.aetherDrawButton = btn;
            ui.aetherDrawButtonText = txt;
        }

        private static void BuildBattleTestingToolbar(Transform parent, BattleUIManager ui)
        {
            var toolbar = CreatePanel(parent, "BattleTestingToolbar",
                new Color(0.04f, 0.06f, 0.09f, 0.94f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(420f, 492f), new Vector2(350f, 36f));

            var outline = toolbar.AddComponent<Outline>();
            outline.effectColor = new Color(0.24f, 0.32f, 0.44f, 0.90f);
            outline.effectDistance = new Vector2(1f, 1f);

            // 1. Player Spirit Cycle Button [P]
            ui.testCyclePlayerSpiritButton = CreateBeveledButton(toolbar.transform, "TestCyclePlayerSpiritBtn", "👑 Player ⟳",
                new Color(0.12f, 0.24f, 0.40f, 0.96f), new Color(0.85f, 0.94f, 1.0f),
                new Vector2(-116f, 0f), new Vector2(106f, 26f), 10,
                () => { if (BattleUIManager.Instance != null) BattleUIManager.Instance.OnTestCycleSpiritClicked(); });

            // 2. Enemy Spirit Cycle Button [O]
            ui.testCycleEnemySpiritButton = CreateBeveledButton(toolbar.transform, "TestCycleEnemySpiritBtn", "💀 Enemy ⟳",
                new Color(0.40f, 0.12f, 0.16f, 0.96f), new Color(1.0f, 0.85f, 0.88f),
                new Vector2(0f, 0f), new Vector2(106f, 26f), 10,
                () => { if (BattleUIManager.Instance != null) BattleUIManager.Instance.OnTestCycleEnemySpiritClicked(); });

            // 3. Environment Cycle Button [E]
            ui.testCycleEnvButton = CreateBeveledButton(toolbar.transform, "TestCycleEnvBtn", "🌍 Env ⟳",
                new Color(0.12f, 0.32f, 0.20f, 0.96f), new Color(0.85f, 1.0f, 0.90f),
                new Vector2(116f, 0f), new Vector2(106f, 26f), 10,
                () => { if (BattleUIManager.Instance != null) BattleUIManager.Instance.OnTestCycleEnvironmentClicked(); });
        }

        private static void BuildScrollableCombatLog(Transform parent, BattleUIManager ui, float centerY, float height)
        {
            // Popup Battle Chronicle Drawer triggered by the Left Scroll Icon button (exact 2K inspector bounds)
            var logPanel = CreateAnchoredBox(parent, "CombatLogPanel", new Color(0.05f, 0.06f, 0.09f, 0.96f),
                new Vector2(0.0102f, 0.2347f), new Vector2(0.2242f, 0.6986f), true);
            var logOut = logPanel.AddComponent<Outline>();
            logOut.effectColor = new Color(0.72f, 0.56f, 0.28f, 0.92f);
            logOut.effectDistance = new Vector2(1.8f, 1.8f);

            var logHeaderBar = CreateAnchoredBox(logPanel.transform, "LogHeaderBar", new Color(0.10f, 0.12f, 0.17f, 0.96f),
                new Vector2(0.02f, 0.91f), new Vector2(0.98f, 0.985f), false);
            var lhTxtObj = new GameObject("LogHeader");
            lhTxtObj.transform.SetParent(logHeaderBar.transform, false);
            var lhRt = lhTxtObj.AddComponent<RectTransform>();
            lhRt.anchorMin = new Vector2(0.04f, 0f); lhRt.anchorMax = new Vector2(0.78f, 1f); lhRt.offsetMin = Vector2.zero; lhRt.offsetMax = Vector2.zero;
            var lhTxt = lhTxtObj.AddComponent<Text>();
            lhTxt.font = GetFont(); lhTxt.fontStyle = FontStyle.Bold; lhTxt.text = "📜 BATTLE CHRONICLE";
            lhTxt.fontSize = 13; lhTxt.color = new Color(0.92f, 0.88f, 0.72f); lhTxt.alignment = TextAnchor.MiddleLeft;
            AddTextShadow(lhTxt);

            var closeBtnObj = CreateAnchoredBox(logHeaderBar.transform, "CloseLogBtn", new Color(0.45f, 0.14f, 0.16f, 0.95f),
                new Vector2(0.82f, 0.12f), new Vector2(0.97f, 0.88f), true);
            var closeBtn = closeBtnObj.AddComponent<Button>();
            closeBtn.targetGraphic = closeBtnObj.GetComponent<Image>();
            closeBtn.onClick.AddListener(() => { ui.ToggleCombatLogDrawer(); });
            var cTxt = CreateText(closeBtnObj.transform, "CloseTxt", "✕", 12, Color.white, TextAnchor.MiddleCenter, Vector2.zero, new Vector2(28, 22));
            cTxt.fontStyle = FontStyle.Bold;

            // ScrollRect container spanning interior underneath header bar
            var scrollObj = new GameObject("LogScrollView");
            scrollObj.transform.SetParent(logPanel.transform, false);
            var scrollRt = scrollObj.AddComponent<RectTransform>();
            scrollRt.anchorMin = new Vector2(0.02f, 0.02f);
            scrollRt.anchorMax = new Vector2(0.98f, 0.895f);
            scrollRt.offsetMin = Vector2.zero;
            scrollRt.offsetMax = Vector2.zero;

            var scrollRect = scrollObj.AddComponent<ScrollRect>();
            scrollRect.horizontal = false;
            scrollRect.vertical = true;
            scrollRect.movementType = ScrollRect.MovementType.Clamped;
            scrollRect.scrollSensitivity = 28f;
            scrollRect.inertia = true;
            scrollRect.decelerationRate = 0.135f;

            var viewportObj = new GameObject("Viewport");
            viewportObj.transform.SetParent(scrollObj.transform, false);
            var vpRt = viewportObj.AddComponent<RectTransform>();
            vpRt.anchorMin = Vector2.zero;
            vpRt.anchorMax = Vector2.one;
            vpRt.offsetMin = Vector2.zero;
            vpRt.offsetMax = new Vector2(-12, 0);
            var vpImg = viewportObj.AddComponent<Image>();
            vpImg.color = new Color(0.02f, 0.03f, 0.05f, 0.45f);
            viewportObj.AddComponent<RectMask2D>();
            scrollRect.viewport = vpRt;

            var contentObj = new GameObject("LogContent");
            contentObj.transform.SetParent(viewportObj.transform, false);
            var contentRt = contentObj.AddComponent<RectTransform>();
            contentRt.anchorMin = new Vector2(0f, 1f);
            contentRt.anchorMax = new Vector2(1f, 1f);
            contentRt.pivot = new Vector2(0.5f, 1f);
            contentRt.anchoredPosition = Vector2.zero;
            contentRt.sizeDelta = new Vector2(0f, 0f);

            var vlg = contentObj.AddComponent<VerticalLayoutGroup>();
            vlg.padding = new RectOffset(4, 4, 4, 4);
            vlg.spacing = 4f;
            vlg.childAlignment = TextAnchor.UpperLeft;
            vlg.childControlWidth = true;
            vlg.childControlHeight = true;
            vlg.childForceExpandWidth = true;
            vlg.childForceExpandHeight = false;

            var csf = contentObj.AddComponent<ContentSizeFitter>();
            csf.horizontalFit = ContentSizeFitter.FitMode.Unconstrained;
            csf.verticalFit = ContentSizeFitter.FitMode.PreferredSize;
            scrollRect.content = contentRt;

            var sbObj = new GameObject("LogScrollbarVertical");
            sbObj.transform.SetParent(scrollObj.transform, false);
            var sbRt = sbObj.AddComponent<RectTransform>();
            sbRt.anchorMin = new Vector2(1f, 0f);
            sbRt.anchorMax = new Vector2(1f, 1f);
            sbRt.pivot = new Vector2(1f, 0.5f);
            sbRt.anchoredPosition = Vector2.zero;
            sbRt.sizeDelta = new Vector2(8f, 0f);
            var sbTrack = sbObj.AddComponent<Image>();
            sbTrack.color = new Color(0.08f, 0.11f, 0.16f, 0.90f);

            var slideArea = new GameObject("Sliding Area");
            slideArea.transform.SetParent(sbObj.transform, false);
            var saRt = slideArea.AddComponent<RectTransform>();
            saRt.anchorMin = Vector2.zero;
            saRt.anchorMax = Vector2.one;
            saRt.offsetMin = new Vector2(1, 2);
            saRt.offsetMax = new Vector2(-1, -2);

            var handleObj = new GameObject("Handle");
            handleObj.transform.SetParent(slideArea.transform, false);
            var hRt = handleObj.AddComponent<RectTransform>();
            hRt.anchorMin = Vector2.zero;
            hRt.anchorMax = Vector2.one;
            hRt.sizeDelta = Vector2.zero;
            var hImg = handleObj.AddComponent<Image>();
            hImg.color = new Color(0.76f, 0.60f, 0.28f, 0.92f);

            var sb = sbObj.AddComponent<Scrollbar>();
            sb.direction = Scrollbar.Direction.BottomToTop;
            sb.targetGraphic = hImg;
            sb.handleRect = hRt;
            scrollRect.verticalScrollbar = sb;
            scrollRect.verticalScrollbarVisibility = ScrollRect.ScrollbarVisibility.Permanent;

            ui.combatLogScrollRect = scrollRect;
            ui.combatLogContent = contentRt;
            ui.combatLogScrollbar = sb;
            ui.combatLogText = null;
            ui.combatLogPanelObj = logPanel;
            logPanel.SetActive(false); // Closed by default so the large Card Inspector stays clean!
        }

        private static void BuildSideLeaderSlot(Transform parent, BattleUIManager ui, bool isPlayerSide, float centerX, float centerY, float height)
        {
            string panelName = isPlayerSide ? "PlayerLeaderSlotPanel" : "EnemyLeaderSlotPanel";
            string cardBtnName = isPlayerSide ? "PlayerLeaderCardSlot" : "EnemyLeaderCardSlot";

            // Exact 2K 1:1 circular Spirit Amulet socket coordinates from master_board_layout_2k.json
            Vector2 aMin = isPlayerSide ? new Vector2(0.7793f, 0.2215f) : new Vector2(0.7793f, 0.7646f);
            Vector2 aMax = isPlayerSide ? new Vector2(0.8738f, 0.3896f) : new Vector2(0.8738f, 0.9326f);

            var panel = new GameObject(panelName);
            panel.transform.SetParent(parent, false);
            var panelRt = panel.AddComponent<RectTransform>();
            panelRt.anchorMin = aMin;
            panelRt.anchorMax = aMax;
            panelRt.offsetMin = Vector2.zero;
            panelRt.offsetMax = Vector2.zero;

            var circleAnchor = new GameObject("SpiritCircleRoot");
            circleAnchor.transform.SetParent(panel.transform, false);
            var circleAnchorRt = circleAnchor.AddComponent<RectTransform>();
            circleAnchorRt.anchorMin = Vector2.zero;
            circleAnchorRt.anchorMax = Vector2.one;
            circleAnchorRt.offsetMin = Vector2.zero;
            circleAnchorRt.offsetMax = Vector2.zero;

            var cardObj = new GameObject(cardBtnName);
            cardObj.transform.SetParent(circleAnchor.transform, false);
            var cardRt = cardObj.AddComponent<RectTransform>();
            cardRt.anchorMin = Vector2.zero;
            cardRt.anchorMax = Vector2.one;
            cardRt.offsetMin = Vector2.zero;
            cardRt.offsetMax = Vector2.zero;
            var cardImg = cardObj.AddComponent<Image>();
            cardImg.sprite = GetCircleSprite();
            cardImg.color = new Color(1f, 1f, 1f, 0.004f);
            cardImg.raycastTarget = true;
            var cardBtn = cardObj.AddComponent<Button>();
            cardBtn.targetGraphic = cardImg;

            var artObj = new GameObject("LeaderCardArt");
            artObj.transform.SetParent(cardObj.transform, false);
            var artRt = artObj.AddComponent<RectTransform>();
            artRt.anchorMin = new Vector2(0.01f, 0.01f);
            artRt.anchorMax = new Vector2(0.99f, 0.99f);
            artRt.offsetMin = Vector2.zero;
            artRt.offsetMax = Vector2.zero;
            var artImg = artObj.AddComponent<Image>();
            artImg.preserveAspect = true;
            artImg.raycastTarget = false;
            artObj.SetActive(false);

            var spiritCtrl = panel.AddComponent<CommanderSpiritSlotController>();
            spiritCtrl.isPlayerSide = isPlayerSide;
            spiritCtrl.slotButton = cardBtn;
            spiritCtrl.circleRoot = circleAnchorRt;
            spiritCtrl.flameCoronaGlow = null;
            spiritCtrl.flamePlumePrimary = null;
            spiritCtrl.flamePlumeSecondary = null;
            spiritCtrl.flameSparks = null;
            spiritCtrl.flameSparkImages = null;
            spiritCtrl.outerRuneRing = null;
            spiritCtrl.circularRim = null;
            spiritCtrl.categoryPillBg = null;
            spiritCtrl.categoryPillText = null;
            spiritCtrl.panelTintOverlay = null;
            spiritCtrl.SetCategoryTheme(null);

            if (isPlayerSide)
            {
                ui.playerLeaderSlotButton = cardBtn;
                ui.playerLeaderCardArt = artImg;
                ui.playerLeaderEmptyGroup = null;
                ui.playerLeaderCostText = null;
                ui.playerLeaderNameText = null;
                ui.playerLeaderTribeText = null;
                ui.playerLeaderDescText = null;
                ui.playerSpiritController = spiritCtrl;
            }
            else
            {
                ui.enemyLeaderSlotButton = cardBtn;
                ui.enemyLeaderCardArt = artImg;
                ui.enemyLeaderEmptyGroup = null;
                ui.enemyLeaderCostText = null;
                ui.enemyLeaderNameText = null;
                ui.enemyLeaderDescText = null;
                ui.enemySpiritController = spiritCtrl;
            }
        }

        private static void BuildSideCovenantSlot(Transform parent, BattleUIManager ui, bool isPlayerSide)
        {
            string panelName = isPlayerSide ? "PlayerCovenantSlotPanel" : "EnemyCovenantSlotPanel";
            // Exact 2K 3:4 portrait Covenant/Binding card sockets (100% symmetrical Enemy & Player!)
            Vector2 aMin = isPlayerSide ? new Vector2(0.9023f, 0.2097f) : new Vector2(0.9023f, 0.7528f);
            Vector2 aMax = isPlayerSide ? new Vector2(0.9828f, 0.4014f) : new Vector2(0.9828f, 0.9444f);

            var slotObj = CreateAnchoredBox(parent, panelName, new Color(1f, 1f, 1f, 0.004f), aMin, aMax, true);
            var btn = slotObj.AddComponent<Button>();
            btn.targetGraphic = slotObj.GetComponent<Image>();

            var artObj = new GameObject("CovenantCardArt");
            artObj.transform.SetParent(slotObj.transform, false);
            var artRt = artObj.AddComponent<RectTransform>();
            artRt.anchorMin = Vector2.zero;
            artRt.anchorMax = Vector2.one;
            artRt.offsetMin = Vector2.zero;
            artRt.offsetMax = Vector2.zero;
            var artImg = artObj.AddComponent<Image>();
            artImg.preserveAspect = false;
            artImg.raycastTarget = false;
            artObj.SetActive(false);

            if (isPlayerSide)
            {
                ui.playerCovenantSlotButton = btn;
                ui.playerCovenantCardArt = artImg;
            }
            else
            {
                ui.enemyCovenantSlotButton = btn;
                ui.enemyCovenantCardArt = artImg;
            }
        }

        private static void BuildSharedEnvironmentSlot(Transform parent, BattleUIManager ui, float centerX, float centerY, float width, float height)
        {
            // Exact 2K centered 3:4 Shared Environment Card socket (Right Wing Row 2)
            var envAltar = new GameObject("SharedEnvSlotPanel");
            envAltar.transform.SetParent(parent, false);
            var envAltarRt = envAltar.AddComponent<RectTransform>();
            envAltarRt.anchorMin = new Vector2(0.8355f, 0.4806f);
            envAltarRt.anchorMax = new Vector2(0.9301f, 0.7056f);
            envAltarRt.offsetMin = Vector2.zero;
            envAltarRt.offsetMax = Vector2.zero;
            ui.envAltarPanel = envAltar;

            ui.testCycleEnvButton = null;
            ui.testCycleLevelButton = null;

            var envCardObj = CreateAnchoredBox(envAltar.transform, "SharedEnvCardSlot", new Color(1f, 1f, 1f, 0.004f),
                Vector2.zero, Vector2.one, true);
            var envSlotBtn = envCardObj.AddComponent<Button>();
            envSlotBtn.targetGraphic = envCardObj.GetComponent<Image>();
            ui.envSlotButton = envSlotBtn;

            var artObj = new GameObject("SharedEnvCardArt");
            artObj.transform.SetParent(envCardObj.transform, false);
            var artRt = artObj.AddComponent<RectTransform>();
            artRt.anchorMin = new Vector2(0.02f, 0.02f);
            artRt.anchorMax = new Vector2(0.98f, 0.98f);
            artRt.offsetMin = Vector2.zero;
            artRt.offsetMax = Vector2.zero;
            var artImg = artObj.AddComponent<Image>();
            artImg.preserveAspect = false;
            artImg.raycastTarget = false;
            artImg.color = Color.clear;
            artObj.AddComponent<EnvironmentCardAnimator>();
            artObj.SetActive(false);
            ui.envCardArtImage = artImg;

            var frameObj = new GameObject("SharedEnvFrameOverlay");
            frameObj.transform.SetParent(envCardObj.transform, false);
            var frameRt = frameObj.AddComponent<RectTransform>();
            frameRt.anchorMin = Vector2.zero;
            frameRt.anchorMax = Vector2.one;
            frameRt.offsetMin = Vector2.zero;
            frameRt.offsetMax = Vector2.zero;
            var frameImg = frameObj.AddComponent<Image>();
            frameImg.sprite = null;
            frameImg.color = Color.white;
            frameImg.preserveAspect = false;
            frameImg.raycastTarget = false;
            frameImg.enabled = false;
            ui.envCardFrameImage = frameImg;

            ui.envCardCostText = null;
            ui.envCardTitleText = null;
            ui.envIconText = null;
            ui.envNameText = null;
            ui.envOwnerText = null;
            ui.envLevelText = null;
            ui.envBuffText = null;
            ui.envDebuffText = null;
            ui.envDurationText = null;
        }

        private static void BuildGameOverModal(Transform canvas, BattleUIManager ui)
        {
            var overlay = CreatePanel(canvas, "GameOverModalOverlay", new Color(0.02f, 0.03f, 0.06f, 0.92f),
                Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero);

            var modalBox = CreateOrnatePanel(overlay.transform, "ModalBox", new Color(0.08f, 0.10f, 0.16f, 0.98f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(680, 560));

            var modalOutline = modalBox.GetComponent<Outline>();
            if (modalOutline == null) modalOutline = modalBox.AddComponent<Outline>();
            modalOutline.effectColor = new Color(0.42f, 0.56f, 0.72f, 0.95f);
            modalOutline.effectDistance = new Vector2(2.5f, 2.5f);
            ui.gameOverModalOutline = modalOutline;

            ui.gameOverTitleText = CreateText(modalBox.transform, "TitleText", "🏆 LEGENDARY VICTORY!", 28,
                new Color(0.88f, 0.94f, 1f), TextAnchor.UpperCenter, new Vector2(0, 220), new Vector2(640, 42));
            AddTextShadow(ui.gameOverTitleText);

            ui.gameOverSubtitleText = CreateText(modalBox.transform, "SubtitleText", "You crushed the enemy warlord and claimed supreme dominion over the arena!", 15,
                new Color(0.9f, 0.95f, 1f), TextAnchor.UpperCenter, new Vector2(0, 175), new Vector2(640, 30));

            var statsBox = CreateOrnatePanel(modalBox.transform, "StatsBox", new Color(0.05f, 0.06f, 0.11f, 0.94f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0, 20), new Vector2(600, 240));

            CreateText(statsBox.transform, "StatsHeader", "BATTLE SUMMARY & STATISTICS", 15,
                new Color(0.78f, 0.86f, 0.95f), TextAnchor.UpperCenter, new Vector2(0, 95), new Vector2(560, 24));

            ui.gameOverStatsText = CreateText(statsBox.transform, "StatsContent", "Calculating battle statistics...", 15,
                Color.white, TextAnchor.MiddleCenter, new Vector2(0, -12), new Vector2(560, 180));

            ui.restartGameButton = CreateBeveledButton(modalBox.transform, "RestartBtn", "🔁 Play Again",
                new Color(0.18f, 0.65f, 0.35f, 0.98f), Color.white,
                new Vector2(-155, -220), new Vector2(270, 52), 16,
                () => ui.SendMessage("OnRestartClicked"));

            ui.gameOverQuitButton = CreateBeveledButton(modalBox.transform, "QuitBtn", "🚪 Quit Game",
                new Color(0.75f, 0.18f, 0.22f, 0.98f), Color.white,
                new Vector2(155, -220), new Vector2(240, 52), 16,
                () => ui.SendMessage("OnQuitClicked"));

            overlay.SetActive(false);
            ui.gameOverPanel = overlay;
        }

        private static void BuildCommanderCitadel(Transform screenRoot, BattleUIManager ui, bool isPlayerSide, Sprite dockArtSprite)
        {
            string prefix = isPlayerSide ? "Player" : "Enemy";

            // 1. Title Ribbon (Enemy: top crimson strip; Player: lower steel-blue strip — exact 2K bounds)
            Vector2 titleMin = isPlayerSide ? new Vector2(0.0086f, 0.1861f) : new Vector2(0.0086f, 0.9625f);
            Vector2 titleMax = isPlayerSide ? new Vector2(0.2258f, 0.2111f) : new Vector2(0.2258f, 0.9875f);
            var titleHolder = CreateAnchoredBox(screenRoot, $"{prefix}TitleRibbon", Color.clear, titleMin, titleMax, false);
            var titleObj = new GameObject($"{prefix}LeaderTitle");
            titleObj.transform.SetParent(titleHolder.transform, false);
            var titleRt = titleObj.AddComponent<RectTransform>();
            titleRt.anchorMin = Vector2.zero; titleRt.anchorMax = Vector2.one; titleRt.offsetMin = Vector2.zero; titleRt.offsetMax = Vector2.zero;
            var titleTxt = titleObj.AddComponent<Text>();
            titleTxt.font = GetFont();
            titleTxt.fontStyle = FontStyle.Bold;
            titleTxt.text = isPlayerSide ? "PLAYER COMMANDER" : "ENEMY WARLORD";
            titleTxt.fontSize = 13;
            titleTxt.color = isPlayerSide ? new Color(0.84f, 0.92f, 1.0f) : new Color(0.98f, 0.84f, 0.84f);
            titleTxt.alignment = TextAnchor.MiddleCenter;
            titleTxt.resizeTextForBestFit = true; titleTxt.resizeTextMinSize = 10; titleTxt.resizeTextMaxSize = 14;
            AddTextShadow(titleTxt);
            if (isPlayerSide) ui.playerTitleText = titleTxt;
            else ui.enemyTitleText = titleTxt;

            // 2. Circular Masked Commander Portrait directly inside 2K Left Wing 1:1 circle
            Vector2 portMin = isPlayerSide ? new Vector2(0.0109f, 0.0250f) : new Vector2(0.0109f, 0.8000f);
            Vector2 portMax = isPlayerSide ? new Vector2(0.0906f, 0.1667f) : new Vector2(0.0906f, 0.9417f);
            var portraitMaskObj = CreateAnchoredBox(screenRoot, $"{prefix}PortraitMask", Color.white, portMin, portMax, false);
            var maskImg = portraitMaskObj.GetComponent<Image>();
            maskImg.sprite = GetCircleSprite();
            var mask = portraitMaskObj.AddComponent<Mask>();
            mask.showMaskGraphic = false;

            var avatarObj = new GameObject($"{prefix}AvatarImage");
            avatarObj.transform.SetParent(portraitMaskObj.transform, false);
            var rectAv = avatarObj.AddComponent<RectTransform>();
            rectAv.anchorMin = Vector2.zero; rectAv.anchorMax = Vector2.one; rectAv.offsetMin = Vector2.zero; rectAv.offsetMax = Vector2.zero;
            var avImg = avatarObj.AddComponent<Image>();
            avImg.preserveAspect = false;
            avImg.raycastTarget = false;

            Sprite avSprite = isPlayerSide ? MonsterArtLoader.GetPlayerAvatarSprite() : MonsterArtLoader.GetEnemyAvatarSprite();
            if (avSprite != null)
            {
                avImg.sprite = avSprite;
                avImg.color = Color.white;
            }
            else
            {
                avImg.color = isPlayerSide ? new Color(0.18f, 0.36f, 0.62f, 1f) : new Color(0.56f, 0.18f, 0.22f, 1f);
            }
            if (isPlayerSide) ui.playerAvatarImage = avImg;
            else ui.enemyAvatarImage = avImg;

            // 3. Upper Recessed HP Bar Track (exact 2K upper dark recess)
            Vector2 hpMin = isPlayerSide ? new Vector2(0.0992f, 0.1097f) : new Vector2(0.0992f, 0.8847f);
            Vector2 hpMax = isPlayerSide ? new Vector2(0.2234f, 0.1583f) : new Vector2(0.2234f, 0.9333f);
            var hpBarObj = CreateAnchoredBox(screenRoot, $"{prefix}HpBar", new Color(0.04f, 0.05f, 0.07f, 0.72f), hpMin, hpMax, false);
            var fillArea = new GameObject("Fill Area");
            fillArea.transform.SetParent(hpBarObj.transform, false);
            var faRt = fillArea.AddComponent<RectTransform>();
            faRt.anchorMin = Vector2.zero; faRt.anchorMax = Vector2.one; faRt.offsetMin = new Vector2(2, 2); faRt.offsetMax = new Vector2(-2, -2);
            var fillObj = new GameObject("Fill");
            fillObj.transform.SetParent(fillArea.transform, false);
            var fRt = fillObj.AddComponent<RectTransform>();
            fRt.anchorMin = Vector2.zero; fRt.anchorMax = Vector2.one; fRt.offsetMin = Vector2.zero; fRt.offsetMax = Vector2.zero;
            var fImg = fillObj.AddComponent<Image>();
            fImg.color = isPlayerSide ? new Color(0.16f, 0.72f, 0.34f, 0.96f) : new Color(0.82f, 0.18f, 0.24f, 0.96f);
            fImg.raycastTarget = false;
            var hpSlider = hpBarObj.AddComponent<Slider>();
            hpSlider.fillRect = fRt;
            hpSlider.interactable = false;
            hpSlider.minValue = 0f;
            hpSlider.maxValue = 1f;
            hpSlider.value = 1f;

            var hpTxtObj = new GameObject($"{prefix}HpText");
            hpTxtObj.transform.SetParent(hpBarObj.transform, false);
            var hpTxtRt = hpTxtObj.AddComponent<RectTransform>();
            hpTxtRt.anchorMin = Vector2.zero; hpTxtRt.anchorMax = Vector2.one; hpTxtRt.offsetMin = Vector2.zero; hpTxtRt.offsetMax = Vector2.zero;
            var hpTxt = hpTxtObj.AddComponent<Text>();
            hpTxt.font = GetFont(); hpTxt.fontStyle = FontStyle.Bold; hpTxt.text = "500 / 500 HP";
            hpTxt.fontSize = 14; hpTxt.color = Color.white; hpTxt.alignment = TextAnchor.MiddleCenter;
            hpTxt.resizeTextForBestFit = true; hpTxt.resizeTextMinSize = 11; hpTxt.resizeTextMaxSize = 16;
            hpTxt.raycastTarget = false;
            AddTextShadow(hpTxt);

            if (isPlayerSide) { ui.playerHpSlider = hpSlider; ui.playerHpText = hpTxt; }
            else { ui.enemyHpSlider = hpSlider; ui.enemyHpText = hpTxt; }

            // 4. Lower Split Twin Chambers: Left = Sapphire MANA, Right = Golden AETHER (large clear numbers, zero deck/∞ clutter)
            Vector2 manaMin = isPlayerSide ? new Vector2(0.0992f, 0.0319f) : new Vector2(0.0992f, 0.8069f);
            Vector2 manaMax = isPlayerSide ? new Vector2(0.1590f, 0.0931f) : new Vector2(0.1590f, 0.8681f);
            var manaBox = CreateAnchoredBox(screenRoot, $"{prefix}ManaChamber", Color.clear, manaMin, manaMax, false);

            Vector2 aetherMin = isPlayerSide ? new Vector2(0.1637f, 0.0319f) : new Vector2(0.1637f, 0.8069f);
            Vector2 aetherMax = isPlayerSide ? new Vector2(0.2234f, 0.0931f) : new Vector2(0.2234f, 0.8681f);
            var aetherBox = CreateAnchoredBox(screenRoot, $"{prefix}AetherChamber", Color.clear, aetherMin, aetherMax, false);
            var aetherRect = aetherBox.GetComponent<RectTransform>();

            // Bottom Left Deck & Right Sacrifice Graveyard will hold the true deck origin & burn altar; keep Left Wing DeckOrigin unused
            var deckOriginObj = new GameObject($"{prefix}DeckOrigin");
            deckOriginObj.transform.SetParent(aetherBox.transform, false);
            var deckOriginRect = deckOriginObj.AddComponent<RectTransform>();
            deckOriginRect.anchorMin = new Vector2(1f, 0.5f);
            deckOriginRect.anchorMax = new Vector2(1f, 0.5f);
            deckOriginRect.sizeDelta = new Vector2(16, 16);
            deckOriginRect.anchoredPosition = Vector2.zero;

            // Left Twin Socket: MANA label + giant Sapphire-White Number (to the right of painted Mana Gem at 0..0.40)
            var manaLblObj = new GameObject($"{prefix}ManaLabel");
            manaLblObj.transform.SetParent(manaBox.transform, false);
            var mlRt = manaLblObj.AddComponent<RectTransform>();
            mlRt.anchorMin = new Vector2(0.41f, 0.62f); mlRt.anchorMax = new Vector2(0.96f, 0.92f); mlRt.offsetMin = Vector2.zero; mlRt.offsetMax = Vector2.zero;
            var mlTxt = manaLblObj.AddComponent<Text>();
            mlTxt.font = GetFont(); mlTxt.fontStyle = FontStyle.Bold; mlTxt.text = "MANA";
            mlTxt.fontSize = 10; mlTxt.color = new Color(0.56f, 0.81f, 1.0f); mlTxt.alignment = TextAnchor.MiddleCenter;
            mlTxt.resizeTextForBestFit = true; mlTxt.resizeTextMinSize = 7; mlTxt.resizeTextMaxSize = 11;
            mlTxt.raycastTarget = false;
            AddTextShadow(mlTxt);

            var manaNumObj = new GameObject($"{prefix}ManaNumberText");
            manaNumObj.transform.SetParent(manaBox.transform, false);
            var mnRt = manaNumObj.AddComponent<RectTransform>();
            mnRt.anchorMin = new Vector2(0.41f, 0.06f); mnRt.anchorMax = new Vector2(0.96f, 0.64f); mnRt.offsetMin = Vector2.zero; mnRt.offsetMax = Vector2.zero;
            var manaNumTxt = manaNumObj.AddComponent<Text>();
            manaNumTxt.font = GetFont(); manaNumTxt.fontStyle = FontStyle.Bold; manaNumTxt.text = "0";
            manaNumTxt.fontSize = 24; manaNumTxt.color = new Color(0.92f, 0.97f, 1.0f); manaNumTxt.alignment = TextAnchor.MiddleCenter;
            manaNumTxt.resizeTextForBestFit = true; manaNumTxt.resizeTextMinSize = 14; manaNumTxt.resizeTextMaxSize = 28;
            manaNumTxt.raycastTarget = false;
            AddTextShadow(manaNumTxt);

            // Right Twin Socket: AETHER label + giant Warm-Gold Number (to the right of painted Aether Crystal at 0..0.40)
            var aetherLblObj = new GameObject($"{prefix}AetherLabel");
            aetherLblObj.transform.SetParent(aetherBox.transform, false);
            var alRt = aetherLblObj.AddComponent<RectTransform>();
            alRt.anchorMin = new Vector2(0.41f, 0.62f); alRt.anchorMax = new Vector2(0.96f, 0.92f); alRt.offsetMin = Vector2.zero; alRt.offsetMax = Vector2.zero;
            var alTxt = aetherLblObj.AddComponent<Text>();
            alTxt.font = GetFont(); alTxt.fontStyle = FontStyle.Bold; alTxt.text = "AETHER";
            alTxt.fontSize = 10; alTxt.color = new Color(0.99f, 0.83f, 0.52f); alTxt.alignment = TextAnchor.MiddleCenter;
            alTxt.resizeTextForBestFit = true; alTxt.resizeTextMinSize = 7; alTxt.resizeTextMaxSize = 11;
            alTxt.raycastTarget = false;
            AddTextShadow(alTxt);

            var aetherNumObj = new GameObject($"{prefix}AetherNumberText");
            aetherNumObj.transform.SetParent(aetherBox.transform, false);
            var anRt = aetherNumObj.AddComponent<RectTransform>();
            anRt.anchorMin = new Vector2(0.41f, 0.06f); anRt.anchorMax = new Vector2(0.96f, 0.64f); anRt.offsetMin = Vector2.zero; anRt.offsetMax = Vector2.zero;
            var aetherNumTxt = aetherNumObj.AddComponent<Text>();
            aetherNumTxt.font = GetFont(); aetherNumTxt.fontStyle = FontStyle.Bold; aetherNumTxt.text = "0";
            aetherNumTxt.fontSize = 24; aetherNumTxt.color = new Color(1.0f, 0.96f, 0.84f); aetherNumTxt.alignment = TextAnchor.MiddleCenter;
            aetherNumTxt.resizeTextForBestFit = true; aetherNumTxt.resizeTextMinSize = 14; aetherNumTxt.resizeTextMaxSize = 28;
            aetherNumTxt.raycastTarget = false;
            AddTextShadow(aetherNumTxt);

            if (isPlayerSide)
            {
                ui.playerPowerAnchor = aetherRect;
                if (ui.playerDeckAnchor == null) ui.playerDeckAnchor = deckOriginRect;
                ui.playerPowerText = manaNumTxt;
                ui.playerAetherText = aetherNumTxt;
            }
            else
            {
                ui.enemyPowerAnchor = aetherRect;
                ui.enemyDeckAnchor = deckOriginRect;
                ui.enemyPowerText = manaNumTxt;
                ui.enemyAetherText = aetherNumTxt;
                ui.enemyHandCountText = null;
            }
        }

        private static void BuildHandDock(Transform parent, BattleUIManager ui, bool isPlayerSide, Sprite dockArtSprite)
        {
            if (isPlayerSide)
            {
                // 1. Slimmer Left Astral Draw Portal Dock (92px @ 2K — cards materialize from here!)
                var deckDock = CreateAnchoredBox(parent, "PlayerDrawDeckDock", new Color(0f, 0f, 0f, 0f),
                    new Vector2(0.2437f, 0.0174f), new Vector2(0.2797f, 0.1667f), false);
                var deckOrigin = new GameObject("PlayerDeckOrigin");
                deckOrigin.transform.SetParent(deckDock.transform, false);
                var deckOriginRt = deckOrigin.AddComponent<RectTransform>();
                deckOriginRt.anchorMin = new Vector2(0.5f, 0.60f);
                deckOriginRt.anchorMax = new Vector2(0.5f, 0.60f);
                deckOriginRt.sizeDelta = new Vector2(16f, 16f);
                deckOriginRt.anchoredPosition = Vector2.zero;
                ui.playerDeckAnchor = deckOriginRt;

                var deckLblObj = new GameObject("PlayerDeckCountLabel");
                deckLblObj.transform.SetParent(deckDock.transform, false);
                var dlRt = deckLblObj.AddComponent<RectTransform>();
                dlRt.anchorMin = new Vector2(0.03f, 0.02f);
                dlRt.anchorMax = new Vector2(0.97f, 0.22f);
                dlRt.offsetMin = Vector2.zero;
                dlRt.offsetMax = Vector2.zero;
                var dlTxt = deckLblObj.AddComponent<Text>();
                dlTxt.font = GetFont();
                dlTxt.fontStyle = FontStyle.Bold;
                dlTxt.text = "DECK (40)";
                dlTxt.fontSize = 10;
                dlTxt.color = new Color(0.68f, 0.87f, 1.0f);
                dlTxt.alignment = TextAnchor.MiddleCenter;
                dlTxt.resizeTextForBestFit = true;
                dlTxt.resizeTextMinSize = 7;
                dlTxt.resizeTextMaxSize = 11;
                dlTxt.raycastTarget = false;
                AddTextShadow(dlTxt);
                ui.playerDeckCountText = dlTxt;

                // 2. Wider Center Player Hand Tray (large, crisp readable cards on both Mobile & PC!)
                var dock = CreateAnchoredBox(parent, "HandPanel", Color.clear,
                    new Vector2(0.2820f, 0.0146f), new Vector2(0.7180f, 0.1694f), false);

                var cardsContainer = new GameObject("CardsContainer");
                cardsContainer.transform.SetParent(dock.transform, false);
                var rectCC = cardsContainer.AddComponent<RectTransform>();
                rectCC.anchorMin = new Vector2(0.5f, 0.5f);
                rectCC.anchorMax = new Vector2(0.5f, 0.5f);
                rectCC.pivot = new Vector2(0.5f, 0.5f);
                rectCC.sizeDelta = new Vector2(1060f, 184f);
                rectCC.anchoredPosition = new Vector2(0f, 3f);
                rectCC.localScale = Vector3.one * 0.98f;

                var layout = cardsContainer.AddComponent<HorizontalLayoutGroup>();
                layout.padding = new RectOffset(4, 4, 0, 0);
                layout.spacing = 7f;
                layout.childAlignment = TextAnchor.MiddleCenter;
                layout.childControlWidth = false;
                layout.childControlHeight = false;
                layout.childForceExpandWidth = false;
                layout.childForceExpandHeight = false;
                ui.playerHandContainer = cardsContainer.transform;

                // 3. Slimmer Right Sacrifice Graveyard Altar Drop Zone (92px @ 2K — drag card here on Mobile or PC to burn!)
                var graveDock = CreateAnchoredBox(parent, "PlayerSacrificeGraveyardDropZone", new Color(1f, 0.44f, 0.12f, 0f),
                    new Vector2(0.7203f, 0.0174f), new Vector2(0.7562f, 0.1667f), true);
                var graveImg = graveDock.GetComponent<Image>();
                var graveOut = graveDock.AddComponent<Outline>();
                graveOut.effectColor = new Color(0.55f, 0.40f, 0.22f, 0f);
                graveOut.effectDistance = new Vector2(2f, 2f);
                ui.sacrificeDropGlow = graveImg;
                ui.sacrificeDropOutline = graveOut;

                var graveCenter = new GameObject("GraveyardBurnTarget");
                graveCenter.transform.SetParent(graveDock.transform, false);
                var gcRt = graveCenter.AddComponent<RectTransform>();
                gcRt.anchorMin = new Vector2(0.5f, 0.58f);
                gcRt.anchorMax = new Vector2(0.5f, 0.58f);
                gcRt.sizeDelta = new Vector2(16f, 16f);
                gcRt.anchoredPosition = Vector2.zero;
                ui.playerGraveyardAnchor = graveDock.GetComponent<RectTransform>();

                var sacLblObj = new GameObject("SacrificeStatusLabel");
                sacLblObj.transform.SetParent(graveDock.transform, false);
                var slRt = sacLblObj.AddComponent<RectTransform>();
                slRt.anchorMin = new Vector2(0.03f, 0.10f);
                slRt.anchorMax = new Vector2(0.97f, 0.26f);
                slRt.offsetMin = Vector2.zero;
                slRt.offsetMax = Vector2.zero;
                var slTxt = sacLblObj.AddComponent<Text>();
                slTxt.font = GetFont();
                slTxt.fontStyle = FontStyle.Bold;
                slTxt.text = "SACRIFICE";
                slTxt.fontSize = 11;
                slTxt.color = new Color(0.98f, 0.76f, 0.44f);
                slTxt.alignment = TextAnchor.MiddleCenter;
                slTxt.resizeTextForBestFit = true;
                slTxt.resizeTextMinSize = 8;
                slTxt.resizeTextMaxSize = 11;
                slTxt.raycastTarget = false;
                AddTextShadow(slTxt);
                ui.sacrificeStatusText = slTxt;

                var subLblObj = new GameObject("SacrificeSubLabel");
                subLblObj.transform.SetParent(graveDock.transform, false);
                var subRt = subLblObj.AddComponent<RectTransform>();
                subRt.anchorMin = new Vector2(0.03f, 0.01f);
                subRt.anchorMax = new Vector2(0.97f, 0.13f);
                subRt.offsetMin = Vector2.zero;
                subRt.offsetMax = Vector2.zero;
                var subTxt = subLblObj.AddComponent<Text>();
                subTxt.font = GetFont();
                subTxt.fontStyle = FontStyle.Bold;
                subTxt.text = "+1 Aether";
                subTxt.fontSize = 9;
                subTxt.color = new Color(0.86f, 0.78f, 0.64f, 0.90f);
                subTxt.alignment = TextAnchor.MiddleCenter;
                subTxt.resizeTextForBestFit = true;
                subTxt.resizeTextMinSize = 7;
                subTxt.resizeTextMaxSize = 10;
                subTxt.raycastTarget = false;
                AddTextShadow(subTxt);
            }
            else
            {
                // Enemy Hand Tray (centered cleanly across upper walnut trough)
                var dock = CreateAnchoredBox(parent, "TopHeaderZone", Color.clear,
                    new Vector2(0.2414f, 0.8285f), new Vector2(0.7586f, 0.9875f), false);

                var cardsContainer = new GameObject("EnemyCardsContainer");
                cardsContainer.transform.SetParent(dock.transform, false);
                var rectCC = cardsContainer.AddComponent<RectTransform>();
                rectCC.anchorMin = new Vector2(0.5f, 0.5f);
                rectCC.anchorMax = new Vector2(0.5f, 0.5f);
                rectCC.pivot = new Vector2(0.5f, 0.5f);
                rectCC.sizeDelta = new Vector2(1110f, 184f);
                rectCC.anchoredPosition = Vector2.zero;
                rectCC.localScale = Vector3.one * 0.89f;

                var layout = cardsContainer.AddComponent<HorizontalLayoutGroup>();
                layout.padding = new RectOffset(8, 8, 0, 0);
                layout.spacing = 14f;
                layout.childAlignment = TextAnchor.MiddleCenter;
                layout.childControlWidth = false;
                layout.childControlHeight = false;
                layout.childForceExpandWidth = false;
                layout.childForceExpandHeight = false;
                ui.enemyHandContainer = cardsContainer.transform;
            }
        }

        private static void BuildSlotsRow(Transform parent, BattleUIManager ui, PlayerState player, bool isPlayerSide)
        {
            float anchorY = isPlayerSide ? 0.255f : 0.745f;

            for (int i = 0; i < 6; i++)
            {
                float anchorX = (i + 0.5f) / 6f;

                var slotObj = CreatePanel(parent, $"{(isPlayerSide ? "P" : "E")}_SlotView_{i}",
                    Color.clear,
                    new Vector2(anchorX, anchorY), new Vector2(anchorX, anchorY), Vector2.zero, new Vector2(148, 184));
                slotObj.transform.localScale = Vector3.one * 0.94f;

                var slotImg = slotObj.GetComponent<Image>();
                slotImg.color = Color.clear;

                // 1. Subtle Translucent Dark Shadow Flare behind the summoning dais (preserves arena colors)
                var flareObj = new GameObject("SlotAuraFlare");
                flareObj.transform.SetParent(slotObj.transform, false);
                var flareRect = flareObj.AddComponent<RectTransform>();
                flareRect.anchorMin = new Vector2(0.5f, 0.5f);
                flareRect.anchorMax = new Vector2(0.5f, 0.5f);
                flareRect.sizeDelta = new Vector2(156f, 156f);
                flareRect.anchoredPosition = Vector2.zero;
                var flareImg = flareObj.AddComponent<Image>();
                flareImg.sprite = GetCircularBlueFlareSprite();
                flareImg.color = new Color(0f, 0f, 0f, 0.16f);
                flareImg.raycastTarget = false;

                // 2. Single Subtle Translucent Black Summoning Circle
                var circleObj = new GameObject("SummoningCircle");
                circleObj.transform.SetParent(slotObj.transform, false);
                var circleRect = circleObj.AddComponent<RectTransform>();
                circleRect.anchorMin = new Vector2(0.5f, 0.5f);
                circleRect.anchorMax = new Vector2(0.5f, 0.5f);
                circleRect.sizeDelta = new Vector2(130f, 130f);
                circleRect.anchoredPosition = Vector2.zero;
                var circleImg = circleObj.AddComponent<Image>();
                circleImg.sprite = GetSummoningCircleSprite();
                circleImg.color = new Color(0.02f, 0.02f, 0.03f, 0.30f);
                circleImg.raycastTarget = false;

                var slotView = slotObj.AddComponent<SlotView>();
                slotView.Setup(i, isPlayerSide, player.slots[i]);
                slotView.summoningCircleImage = circleImg;
                slotView.innerRuneRingImage = null;
                slotView.slotAuraFlare = flareImg;
                slotView.slotFlareCore = null;
                slotView.slotNameText = null;

                if (isPlayerSide) ui.playerSlotViews[i] = slotView;
                else ui.enemySlotViews[i] = slotView;
            }
        }

        // =========================================================================
        // Procedural AAA Fantasy UI Frame, Medallion & Button Generators
        // =========================================================================

        public static Sprite GetOrnateFrameSprite()
        {
            if (_ornateFrameSprite != null) return _ornateFrameSprite;
            int size = 128;
            Texture2D tex = new Texture2D(size, size, TextureFormat.RGBA32, false);
            tex.filterMode = FilterMode.Bilinear;

            for (int y = 0; y < size; y++)
            {
                for (int x = 0; x < size; x++)
                {
                    int dx = Mathf.Min(x, size - 1 - x);
                    int dy = Mathf.Min(y, size - 1 - y);
                    int dEdge = Mathf.Min(dx, dy);

                    bool isCornerMedallion = (dx < 20 && dy < 20);
                    Color px;

                    if (dEdge == 0)
                    {
                        px = new Color(0.03f, 0.04f, 0.06f, 0.98f);
                    }
                    else if (isCornerMedallion)
                    {
                        float cDist = Mathf.Max(Mathf.Abs(dx - 10), Mathf.Abs(dy - 10));
                        if (cDist <= 3.5f)
                        {
                            px = new Color(0.56f, 0.62f, 0.72f, 1f);
                        }
                        else if (cDist <= 7.5f)
                        {
                            float bevel = (y > size / 2 || x < size / 2) ? 1.12f : 0.82f;
                            px = new Color(Mathf.Clamp01(0.34f * bevel), Mathf.Clamp01(0.38f * bevel), Mathf.Clamp01(0.46f * bevel), 1f);
                        }
                        else
                        {
                            px = new Color(0.16f, 0.18f, 0.23f, 1f);
                        }
                    }
                    else if (dEdge >= 1 && dEdge <= 4)
                    {
                        bool topOrLeft = (y > size - 6) || (x < 6);
                        px = topOrLeft
                            ? new Color(0.34f, 0.38f, 0.46f, 1f)
                            : new Color(0.16f, 0.19f, 0.24f, 1f);
                    }
                    else if (dEdge >= 5 && dEdge <= 8)
                    {
                        px = new Color(0.09f, 0.11f, 0.15f, 0.98f);
                    }
                    else if (dEdge >= 9 && dEdge <= 10)
                    {
                        px = new Color(0.25f, 0.29f, 0.36f, 0.95f);
                    }
                    else
                    {
                        float vig = Mathf.Clamp01((dEdge - 10f) / 26f);
                        float pattern = ((x + y) % 8 == 0 || (x - y + 256) % 12 == 0) ? 0.04f : 0f;
                        float baseVal = Mathf.Lerp(0.58f, 0.92f, vig) + pattern;
                        px = new Color(baseVal, baseVal, baseVal, 1f);
                    }

                    tex.SetPixel(x, y, px);
                }
            }
            tex.Apply();
            _ornateFrameSprite = Sprite.Create(tex, new Rect(0, 0, size, size), new Vector2(0.5f, 0.5f), 100f, 0, SpriteMeshType.FullRect, new Vector4(22, 22, 22, 22));
            return _ornateFrameSprite;
        }

        public static Sprite GetHollowOrnateBorderSprite()
        {
            if (_hollowOrnateBorderSprite != null) return _hollowOrnateBorderSprite;
            int size = 128;
            Texture2D tex = new Texture2D(size, size, TextureFormat.RGBA32, false);
            tex.filterMode = FilterMode.Bilinear;

            for (int y = 0; y < size; y++)
            {
                for (int x = 0; x < size; x++)
                {
                    int dx = Mathf.Min(x, size - 1 - x);
                    int dy = Mathf.Min(y, size - 1 - y);
                    int dEdge = Mathf.Min(dx, dy);
                    bool isCorner = (dx < 18 && dy < 18);

                    Color px = Color.clear;
                    if (dEdge == 0)
                    {
                        px = new Color(0.04f, 0.05f, 0.07f, 0.95f);
                    }
                    else if (isCorner)
                    {
                        float cDist = Mathf.Max(Mathf.Abs(dx - 9), Mathf.Abs(dy - 9));
                        if (cDist <= 3f)
                            px = new Color(0.56f, 0.62f, 0.72f, 1f);
                        else if (cDist <= 7f)
                            px = new Color(0.36f, 0.41f, 0.50f, 1f);
                        else
                            px = new Color(0.16f, 0.19f, 0.24f, 0.95f);
                    }
                    else if (dEdge >= 1 && dEdge <= 4)
                    {
                        bool hi = (y > size - 6) || (x < 6);
                        px = hi ? new Color(0.42f, 0.47f, 0.56f, 1f) : new Color(0.22f, 0.25f, 0.31f, 1f);
                    }
                    else if (dEdge >= 5 && dEdge <= 7)
                    {
                        px = new Color(0.09f, 0.11f, 0.14f, 0.92f);
                    }
                    else if (dEdge == 8 || dEdge == 9)
                    {
                        px = new Color(0.32f, 0.37f, 0.45f, 0.90f);
                    }
                    else if (dEdge >= 10 && dEdge <= 16)
                    {
                        float shadowAlpha = Mathf.Lerp(0.45f, 0f, (dEdge - 10f) / 6f);
                        px = new Color(0f, 0f, 0f, shadowAlpha);
                    }

                    tex.SetPixel(x, y, px);
                }
            }
            tex.Apply();
            _hollowOrnateBorderSprite = Sprite.Create(tex, new Rect(0, 0, size, size), new Vector2(0.5f, 0.5f), 100f, 0, SpriteMeshType.FullRect, new Vector4(20, 20, 20, 20));
            return _hollowOrnateBorderSprite;
        }

        public static Sprite GetBeveledButtonSprite()
        {
            if (_beveledButtonSprite != null) return _beveledButtonSprite;
            int w = 128, h = 64;
            Texture2D tex = new Texture2D(w, h, TextureFormat.RGBA32, false);
            tex.filterMode = FilterMode.Bilinear;

            for (int y = 0; y < h; y++)
            {
                float ny = (float)y / (h - 1);
                for (int x = 0; x < w; x++)
                {
                    int dx = Mathf.Min(x, w - 1 - x);
                    int dy = Mathf.Min(y, h - 1 - y);
                    int dEdge = Mathf.Min(dx, dy);
                    bool isCorner = (dx < 12 && dy < 12);

                    Color px;
                    if (dEdge == 0)
                    {
                        px = new Color(0.03f, 0.04f, 0.06f, 0.98f);
                    }
                    else if (isCorner)
                    {
                        px = new Color(0.32f, 0.36f, 0.44f, 1f);
                    }
                    else if (dEdge >= 1 && dEdge <= 3)
                    {
                        px = (ny > 0.5f)
                            ? new Color(0.42f, 0.46f, 0.54f, 1f)
                            : new Color(0.18f, 0.21f, 0.26f, 1f);
                    }
                    else if (dEdge == 4 || dEdge == 5)
                    {
                        px = new Color(0.12f, 0.14f, 0.19f, 0.98f);
                    }
                    else
                    {
                        float grad = Mathf.Lerp(0.68f, 1.08f, ny);
                        if (ny > 0.72f && ny < 0.88f) grad += 0.14f;
                        grad = Mathf.Clamp01(grad);
                        px = new Color(grad, grad, grad, 1f);
                    }
                    tex.SetPixel(x, y, px);
                }
            }
            tex.Apply();
            _beveledButtonSprite = Sprite.Create(tex, new Rect(0, 0, w, h), new Vector2(0.5f, 0.5f), 100f, 0, SpriteMeshType.FullRect, new Vector4(16, 14, 16, 14));
            return _beveledButtonSprite;
        }

        public static Sprite GetMedallionRingSprite()
        {
            if (_medallionRingSprite != null) return _medallionRingSprite;
            int size = 96;
            Texture2D tex = new Texture2D(size, size, TextureFormat.RGBA32, false);
            tex.filterMode = FilterMode.Bilinear;
            Vector2 center = new Vector2((size - 1) * 0.5f, (size - 1) * 0.5f);
            float maxR = size * 0.48f;

            for (int y = 0; y < size; y++)
            {
                for (int x = 0; x < size; x++)
                {
                    float dist = Vector2.Distance(new Vector2(x, y), center);
                    if (dist > maxR + 1f)
                    {
                        tex.SetPixel(x, y, Color.clear);
                        continue;
                    }

                    float alpha = Mathf.Clamp01(maxR - dist + 1f);
                    float nr = dist / maxR;
                    Color px;
                    if (nr > 0.82f)
                    {
                        px = new Color(0.54f, 0.60f, 0.70f, alpha);
                    }
                    else if (nr > 0.72f)
                    {
                        px = new Color(0.13f, 0.16f, 0.21f, alpha);
                    }
                    else if (nr > 0.65f)
                    {
                        px = new Color(0.38f, 0.44f, 0.52f, alpha);
                    }
                    else
                    {
                        float glow = Mathf.Lerp(1f, 0.65f, nr / 0.65f);
                        px = new Color(glow, glow, glow, alpha);
                    }
                    tex.SetPixel(x, y, px);
                }
            }
            tex.Apply();
            _medallionRingSprite = Sprite.Create(tex, new Rect(0, 0, size, size), new Vector2(0.5f, 0.5f));
            return _medallionRingSprite;
        }

        public static Sprite GetSlotPedestalSprite(bool isEnemy)
        {
            if (isEnemy && _enemySlotPedestalSprite != null) return _enemySlotPedestalSprite;
            if (!isPlayerPedestalNull(isEnemy) && !isEnemy) return _playerSlotPedestalSprite;

            int w = 148, h = 184;
            Texture2D tex = new Texture2D(w, h, TextureFormat.RGBA32, false);
            tex.filterMode = FilterMode.Bilinear;

            Color primaryRim = isEnemy ? new Color(0.68f, 0.34f, 0.34f, 0.85f) : new Color(0.45f, 0.62f, 0.76f, 0.85f);
            Color goldAccent = isEnemy ? new Color(0.56f, 0.32f, 0.34f, 0.80f) : new Color(0.42f, 0.50f, 0.60f, 0.80f);
            Color plateFill = isEnemy ? new Color(0.10f, 0.06f, 0.08f, 0.18f) : new Color(0.06f, 0.09f, 0.14f, 0.18f);

            Vector2 circleCenter = new Vector2(w * 0.5f, h * 0.5f);

            for (int y = 0; y < h; y++)
            {
                for (int x = 0; x < w; x++)
                {
                    int dx = Mathf.Min(x, w - 1 - x);
                    int dy = Mathf.Min(y, h - 1 - y);
                    int dEdge = Mathf.Min(dx, dy);

                    bool isCornerBracket = (dx < 22 && dy < 22) && (dx < 5 || dy < 5);

                    Color px = plateFill;

                    if (dEdge <= 1)
                    {
                        px = new Color(goldAccent.r, goldAccent.g, goldAccent.b, 0.75f);
                    }
                    else if (isCornerBracket)
                    {
                        px = goldAccent;
                    }
                    else if (dEdge >= 2 && dEdge <= 3)
                    {
                        px = new Color(primaryRim.r, primaryRim.g, primaryRim.b, 0.55f);
                    }
                    else
                    {
                        float cDist = Vector2.Distance(new Vector2(x, y), circleCenter);
                        if (Mathf.Abs(cDist - 52f) < 2.2f || Mathf.Abs(cDist - 38f) < 1.5f)
                        {
                            px = new Color(primaryRim.r, primaryRim.g, primaryRim.b, 0.65f);
                        }
                        else if (cDist < 52f)
                        {
                            px = new Color(plateFill.r * 1.2f, plateFill.g * 1.2f, plateFill.b * 1.2f, 0.22f);
                        }
                    }

                    tex.SetPixel(x, y, px);
                }
            }
            tex.Apply();
            Sprite sp = Sprite.Create(tex, new Rect(0, 0, w, h), new Vector2(0.5f, 0.5f));
            if (isEnemy) _enemySlotPedestalSprite = sp;
            else _playerSlotPedestalSprite = sp;
            return sp;
        }

        private static bool isPlayerPedestalNull(bool isEnemy)
        {
            return isEnemy ? (_enemySlotPedestalSprite == null) : (_playerSlotPedestalSprite == null);
        }

        private static Sprite LoadStreamingOrResourceSprite(ref Sprite cache, string fileName, string resourceName, float mipBias = -0.35f)
        {
            if (cache != null) return cache;

            var resTex = Resources.Load<Texture2D>(resourceName);
            if (resTex != null)
            {
                resTex.filterMode = FilterMode.Trilinear;
                cache = Sprite.Create(resTex, new Rect(0, 0, resTex.width, resTex.height), new Vector2(0.5f, 0.5f), 100f);
                return cache;
            }

            string streamPath = Path.Combine(Application.streamingAssetsPath, fileName);
            if (File.Exists(streamPath))
            {
                try
                {
                    byte[] bytes = File.ReadAllBytes(streamPath);
                    Texture2D tex = new Texture2D(2, 2, TextureFormat.RGBA32, true);
                    if (tex.LoadImage(bytes))
                    {
                        tex.filterMode = FilterMode.Trilinear;
                        tex.anisoLevel = 16;
                        tex.mipMapBias = mipBias;
                        cache = Sprite.Create(tex, new Rect(0, 0, tex.width, tex.height), new Vector2(0.5f, 0.5f), 100f);
                        return cache;
                    }
                }
                catch { }
            }

            return null;
        }

        public static Sprite GetSummoningCircleSprite()
        {
            return LoadStreamingOrResourceSprite(ref _summoningCircleSprite, "summoning_circle.png", "summoning_circle", -0.5f)
                   ?? GetCircleSprite();
        }

        public static Sprite GetHandTraySprite()
        {
            return LoadStreamingOrResourceSprite(ref _handTraySprite, "hand_tray_frame.jpg", "hand_tray_frame", -0.35f);
        }

        public static Sprite GetRightWingAltarSprite()
        {
            return LoadStreamingOrResourceSprite(ref _rightWingAltarSprite, "ui_right_wing_altar.jpg", "ui_right_wing_altar", -0.35f);
        }

        public static GameObject CreateOrnatePanel(Transform parent, string name, Color color, Vector2 anchorMin, Vector2 anchorMax, Vector2 pos, Vector2 size)
        {
            var obj = CreatePanel(parent, name, color, anchorMin, anchorMax, pos, size);
            var img = obj.GetComponent<Image>();
            if (img != null)
            {
                img.sprite = GetOrnateFrameSprite();
                img.type = Image.Type.Sliced;
            }
            return obj;
        }

        public static GameObject CreateHollowOrnatePanel(Transform parent, string name, Color borderTint, Vector2 anchorMin, Vector2 anchorMax, Vector2 pos, Vector2 size)
        {
            var obj = CreatePanel(parent, name, borderTint, anchorMin, anchorMax, pos, size);
            var img = obj.GetComponent<Image>();
            if (img != null)
            {
                img.sprite = GetHollowOrnateBorderSprite();
                img.type = Image.Type.Sliced;
                img.raycastTarget = false;
            }
            return obj;
        }

        public static GameObject CreateMedallion(Transform parent, string name, Color color, Vector2 pos, Vector2 size, string symbol, int fontSize)
        {
            var obj = CreatePanel(parent, name, color, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), pos, size);
            var img = obj.GetComponent<Image>();
            if (img != null)
            {
                img.sprite = GetMedallionRingSprite();
                img.type = Image.Type.Simple;
            }
            var txt = CreateText(obj.transform, "MedallionText", symbol, fontSize, Color.white, TextAnchor.MiddleCenter, Vector2.zero, size);
            txt.raycastTarget = false;
            AddTextShadow(txt);
            return obj;
        }

        public static Button CreateBeveledButton(Transform parent, string name, string label, Color bgColor, Color textColor, Vector2 pos, Vector2 size, int fontSize, UnityEngine.Events.UnityAction onClick)
        {
            var btnObj = CreatePanel(parent, name, bgColor, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), pos, size);
            var img = btnObj.GetComponent<Image>();
            if (img != null)
            {
                img.sprite = GetBeveledButtonSprite();
                img.type = Image.Type.Sliced;
            }

            var btn = btnObj.AddComponent<Button>();
            btn.targetGraphic = img;
            if (onClick != null) btn.onClick.AddListener(onClick);

            var txt = CreateText(btnObj.transform, "BtnText", label, fontSize, textColor, TextAnchor.MiddleCenter, Vector2.zero, size);
            txt.raycastTarget = false;
            AddTextShadow(txt);
            return btn;
        }

        public static void AddTextShadow(Text txt)
        {
            if (txt == null) return;
            var sh = txt.gameObject.GetComponent<Shadow>();
            if (sh == null) sh = txt.gameObject.AddComponent<Shadow>();
            sh.effectColor = new Color(0f, 0f, 0f, 0.88f);
            sh.effectDistance = new Vector2(1.5f, -1.5f);
        }

        public static Slider CreateSlider(Transform parent, string name, Color bgColor, Color fillColor, Vector2 pos, Vector2 size)
        {
            var sliderObj = CreateOrnatePanel(parent, name, bgColor, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), pos, size);
            var slider = sliderObj.AddComponent<Slider>();
            slider.interactable = false;
            slider.transition = Selectable.Transition.None;

            var fillArea = new GameObject("Fill Area");
            fillArea.transform.SetParent(sliderObj.transform, false);
            var rectFA = fillArea.AddComponent<RectTransform>();
            rectFA.anchorMin = Vector2.zero;
            rectFA.anchorMax = Vector2.one;
            rectFA.sizeDelta = new Vector2(-8, -6);

            var fill = new GameObject("Fill");
            fill.transform.SetParent(fillArea.transform, false);
            var rectF = fill.AddComponent<RectTransform>();
            rectF.anchorMin = Vector2.zero;
            rectF.anchorMax = Vector2.one;
            rectF.sizeDelta = Vector2.zero;
            var fillImg = fill.AddComponent<Image>();
            fillImg.color = fillColor;

            slider.targetGraphic = fillImg;
            slider.fillRect = rectF;
            slider.minValue = 0f;
            slider.maxValue = 1f;
            slider.value = 1f;

            return slider;
        }

        public static Sprite GetCircleSprite()
        {
            if (_circleSprite != null) return _circleSprite;
            int size = 64;
            Texture2D tex = new Texture2D(size, size, TextureFormat.RGBA32, false);
            tex.filterMode = FilterMode.Bilinear;
            float radius = size * 0.48f;
            Vector2 center = new Vector2((size - 1) * 0.5f, (size - 1) * 0.5f);

            for (int y = 0; y < size; y++)
            {
                for (int x = 0; x < size; x++)
                {
                    float dist = Vector2.Distance(new Vector2(x, y), center);
                    float alpha = Mathf.Clamp01(radius - dist + 0.5f);
                    tex.SetPixel(x, y, new Color(1f, 1f, 1f, alpha));
                }
            }
            tex.Apply();
            _circleSprite = Sprite.Create(tex, new Rect(0, 0, size, size), new Vector2(0.5f, 0.5f));
            return _circleSprite;
        }

        public static Sprite GetElementalAuraHaloSprite()
        {
            if (_elementalAuraHaloSprite != null) return _elementalAuraHaloSprite;

            int w = 192, h = 232;
            Texture2D tex = new Texture2D(w, h, TextureFormat.RGBA32, false);
            tex.filterMode = FilterMode.Bilinear;
            float cx = (w - 1) * 0.5f;
            float cy = (h - 1) * 0.5f;
            float halfCardW = 72f;
            float halfCardH = 90f;

            for (int y = 0; y < h; y++)
            {
                for (int x = 0; x < w; x++)
                {
                    float dx = Mathf.Abs(x - cx);
                    float dy = Mathf.Abs(y - cy);

                    // Signed distance outside the card frame rectangle
                    float qx = Mathf.Max(dx - halfCardW, 0f);
                    float qy = Mathf.Max(dy - halfCardH, 0f);
                    float outDist = Mathf.Sqrt(qx * qx + qy * qy);

                    if (outDist > 24f)
                    {
                        tex.SetPixel(x, y, Color.clear);
                        continue;
                    }

                    float angle = Mathf.Atan2(y - cy, x - cx);
                    float wisp = 0.82f + 0.18f * Mathf.Sin(angle * 10f + outDist * 0.25f);
                    float glow = outDist <= 1.5f
                        ? 0.92f
                        : Mathf.Exp(-(outDist - 1.5f) * 0.145f) * wisp;

                    float edgeFade = Mathf.Clamp01((24f - outDist) / 5f);
                    float alpha = Mathf.Clamp01(glow * edgeFade);
                    float whiteness = Mathf.Lerp(0.75f, 1.0f, Mathf.Exp(-outDist * 0.25f));
                    tex.SetPixel(x, y, new Color(whiteness, whiteness, whiteness, alpha));
                }
            }

            tex.Apply();
            _elementalAuraHaloSprite = Sprite.Create(tex, new Rect(0, 0, w, h), new Vector2(0.5f, 0.5f));
            return _elementalAuraHaloSprite;
        }

        public static Sprite GetCircularBlueFlareSprite()
        {
            if (_circularBlueFlareSprite != null) return _circularBlueFlareSprite;

            int size = 192;
            Texture2D tex = new Texture2D(size, size, TextureFormat.RGBA32, false);
            tex.filterMode = FilterMode.Bilinear;
            float c = (size - 1) * 0.5f;
            float maxR = size * 0.49f;

            for (int y = 0; y < size; y++)
            {
                for (int x = 0; x < size; x++)
                {
                    float nx = (x - c) / maxR;
                    float ny = (y - c) / maxR;
                    float r = Mathf.Sqrt(nx * nx + ny * ny);
                    if (r >= 0.99f)
                    {
                        tex.SetPixel(x, y, Color.clear);
                        continue;
                    }

                    // Smooth radial bloom + luminous circular corona peaking right outside the 72px medallion rim
                    float bloom = Mathf.Exp(-r * r * 4.4f) * 0.72f;
                    float coronaRim = Mathf.Exp(-Mathf.Pow((r - 0.54f) * 7.5f, 2f)) * 0.88f;

                    float angle = Mathf.Atan2(ny, nx);
                    float rayPrimary = Mathf.Pow(Mathf.Abs(Mathf.Cos(angle * 2f)), 10f);
                    float rayDiag = Mathf.Pow(Mathf.Abs(Mathf.Cos(angle * 2f + Mathf.PI * 0.5f)), 8f);
                    float radialEnvelope = Mathf.Pow(Mathf.Clamp01(1f - r), 1.55f);
                    float flareRays = (rayPrimary * 0.42f + rayDiag * 0.22f) * radialEnvelope;

                    float edgeFade = Mathf.Clamp01((0.99f - r) / 0.22f);
                    edgeFade = edgeFade * edgeFade * (3f - 2f * edgeFade);

                    float alpha = Mathf.Clamp01((bloom + coronaRim + flareRays) * edgeFade);
                    float heat = Mathf.Clamp01(coronaRim * 0.65f + bloom * 0.5f + flareRays * 0.7f);
                    float redCh = Mathf.Lerp(0.45f, 0.92f, heat);
                    float greenCh = Mathf.Lerp(0.80f, 0.98f, heat);

                    tex.SetPixel(x, y, new Color(redCh, greenCh, 1.0f, alpha));
                }
            }

            tex.Apply();
            _circularBlueFlareSprite = Sprite.Create(tex, new Rect(0, 0, size, size), new Vector2(0.5f, 0.5f));
            return _circularBlueFlareSprite;
        }

        public static Sprite GetMirageRippleSprite()
        {
            if (_mirageRippleSprite != null) return _mirageRippleSprite;

            int w = 256, h = 128;
            Texture2D tex = new Texture2D(w, h, TextureFormat.RGBA32, false);
            tex.filterMode = FilterMode.Bilinear;

            for (int y = 0; y < h; y++)
            {
                float ny = (y / (float)(h - 1)) * 2f - 1f;
                float edgeY = Mathf.Clamp01((1f - Mathf.Abs(ny)) / 0.25f);
                edgeY = edgeY * edgeY * (3f - 2f * edgeY);

                for (int x = 0; x < w; x++)
                {
                    float nx = (x / (float)(w - 1)) * 2f - 1f;
                    float edgeX = Mathf.Clamp01((1f - Mathf.Abs(nx)) / 0.18f);
                    edgeX = edgeX * edgeX * (3f - 2f * edgeX);

                    // Overlapping liquid heat/arcane mirage caustic bands
                    float w1 = 0.5f + 0.5f * Mathf.Sin(y * 0.34f + Mathf.Sin(x * 0.055f) * 2.4f);
                    float w2 = 0.5f + 0.5f * Mathf.Sin(y * 0.22f - Mathf.Cos(x * 0.042f) * 2.1f);
                    float caustic = Mathf.Pow(w1 * 0.58f + w2 * 0.42f, 2.2f);
                    float shimmer = Mathf.Pow(w1 * w2, 1.8f);

                    float alpha = Mathf.Clamp01((caustic * 0.72f + shimmer * 0.48f) * edgeX * edgeY);
                    float lum = Mathf.Lerp(0.76f, 1.0f, shimmer);
                    tex.SetPixel(x, y, new Color(lum, lum * 0.98f, 1f, alpha));
                }
            }

            tex.Apply();
            _mirageRippleSprite = Sprite.Create(tex, new Rect(0, 0, w, h), new Vector2(0.5f, 0.5f));
            return _mirageRippleSprite;
        }

        public static Sprite GetMirageWaveSweepSprite()
        {
            if (_mirageWaveSweepSprite != null) return _mirageWaveSweepSprite;

            int w = 160, h = 160;
            Texture2D tex = new Texture2D(w, h, TextureFormat.RGBA32, false);
            tex.filterMode = FilterMode.Bilinear;

            for (int y = 0; y < h; y++)
            {
                float ny = (y / (float)(h - 1)) * 2f - 1f;
                float envY = Mathf.Clamp01(1f - ny * ny);
                float curveOffset = Mathf.Sin(ny * 2.6f) * 0.14f;

                for (int x = 0; x < w; x++)
                {
                    float nx = (x / (float)(w - 1)) * 2f - 1f - curveOffset;
                    float core = Mathf.Exp(-nx * nx * 16f);
                    float trailingHaze = Mathf.Exp(-(nx + 0.28f) * (nx + 0.28f) * 5.2f) * 0.58f;
                    float ripple = 0.78f + 0.22f * Mathf.Sin(y * 0.40f + nx * 10f);

                    float alpha = Mathf.Clamp01((core + trailingHaze) * envY * ripple);
                    float peak = Mathf.Clamp01(core * 0.85f);
                    tex.SetPixel(x, y, new Color(Mathf.Lerp(0.75f, 1f, peak), Mathf.Lerp(0.92f, 1f, peak), 1f, alpha));
                }
            }

            tex.Apply();
            _mirageWaveSweepSprite = Sprite.Create(tex, new Rect(0, 0, w, h), new Vector2(0.5f, 0.5f));
            return _mirageWaveSweepSprite;
        }

        public static Sprite GetCircularSpiritRimSprite()
        {
            if (_circularSpiritRimSprite != null) return _circularSpiritRimSprite;

            int size = 192;
            Texture2D tex = new Texture2D(size, size, TextureFormat.RGBA32, false);
            tex.filterMode = FilterMode.Bilinear;
            float c = (size - 1) * 0.5f;
            float maxR = size * 0.49f;

            for (int y = 0; y < size; y++)
            {
                for (int x = 0; x < size; x++)
                {
                    float nx = (x - c) / maxR;
                    float ny = (y - c) / maxR;
                    float r = Mathf.Sqrt(nx * nx + ny * ny);
                    if (r < 0.72f || r > 0.99f)
                    {
                        tex.SetPixel(x, y, Color.clear);
                        continue;
                    }

                    // Double sculpted ring with glowing inner & outer bezel edges and 4 compass prongs
                    float innerEdge = Mathf.Exp(-Mathf.Pow((r - 0.785f) * 26f, 2f));
                    float midBand = Mathf.Clamp01((r - 0.76f) * 14f) * Mathf.Clamp01((0.92f - r) * 14f);
                    float outerEdge = Mathf.Exp(-Mathf.Pow((r - 0.905f) * 24f, 2f));
                    float haloGlow = Mathf.Exp(-Mathf.Pow((r - 0.93f) * 14f, 2f)) * 0.55f;

                    float angle = Mathf.Atan2(ny, nx);
                    float prongPattern = Mathf.Pow(Mathf.Abs(Mathf.Cos(angle * 2f)), 18f);
                    float prongs = prongPattern * Mathf.Clamp01((r - 0.77f) * 16f) * Mathf.Clamp01((0.97f - r) * 16f) * 0.85f;

                    float bevelShade = Mathf.Lerp(0.32f, 1.0f, Mathf.Clamp01(innerEdge * 0.85f + outerEdge * 0.95f + prongs * 0.75f));
                    float alpha = Mathf.Clamp01(midBand * 0.92f + innerEdge * 0.88f + outerEdge * 0.95f + haloGlow + prongs);
                    tex.SetPixel(x, y, new Color(bevelShade, bevelShade, bevelShade, alpha));
                }
            }

            tex.Apply();
            _circularSpiritRimSprite = Sprite.Create(tex, new Rect(0, 0, size, size), new Vector2(0.5f, 0.5f));
            return _circularSpiritRimSprite;
        }

        public static Sprite GetRightwardFlameGlowSprite()
        {
            if (_rightwardFlameGlowSprite != null) return _rightwardFlameGlowSprite;

            int w = 256, h = 128;
            Texture2D tex = new Texture2D(w, h, TextureFormat.RGBA32, false);
            tex.filterMode = FilterMode.Bilinear;

            for (int y = 0; y < h; y++)
            {
                float v = y / (float)(h - 1);
                float dy = v - 0.50f;
                float edgeV = Mathf.Clamp01((0.49f - Mathf.Abs(dy)) / 0.14f);
                edgeV = edgeV * edgeV * (3f - 2f * edgeV);

                for (int x = 0; x < w; x++)
                {
                    float u = x / (float)(w - 1);
                    float dx = (u - 0.255f) * 2.0f; // aspect-normalized distance from circular medallion center
                    float r = Mathf.Sqrt(dx * dx + dy * dy);

                    // Soft circular ember rim hugging around the circular card
                    float circleHalo = Mathf.Exp(-Mathf.Pow((r - 0.39f) * 5.2f, 2f)) * 0.78f;

                    float plume = 0f;
                    float core = 0f;
                    if (dx >= -0.22f)
                    {
                        float along = Mathf.Clamp01((dx + 0.08f) / 1.54f);
                        float wave1 = Mathf.Sin(dx * 6.8f + dy * 10.5f) * 0.13f;
                        float wave2 = Mathf.Cos(dx * 11.2f - dy * 14.0f) * 0.08f;
                        float flameWick = (wave1 + wave2) * Mathf.Clamp01(along * 2.4f);
                        float spread = Mathf.Max(0.11f, 0.45f * (1f - along * 0.65f) + flameWick);

                        float streakTex = 0.76f + 0.24f * Mathf.Sin(dy * 24f - dx * 5.5f);
                        float envelope = Mathf.Pow(Mathf.Clamp01(1f - along), 1.30f);
                        plume = Mathf.Exp(-Mathf.Pow(dy / spread, 2.0f)) * envelope * streakTex * 0.88f;

                        // Focused hotter core trailing right off the eastern semicircle
                        core = Mathf.Exp(-Mathf.Pow(dy / Mathf.Max(0.08f, spread * 0.48f), 2.0f)) * Mathf.Pow(Mathf.Clamp01(1f - along), 2.2f) * 0.65f;
                    }

                    float edgeU = Mathf.Clamp01((u - 0.01f) / 0.10f) * Mathf.Clamp01((0.99f - u) / 0.16f);
                    float alpha = Mathf.Clamp01((circleHalo + plume) * edgeV * edgeU);
                    float lum = Mathf.Clamp01(0.74f + core * 0.32f + circleHalo * 0.20f);
                    tex.SetPixel(x, y, new Color(lum, lum * 0.96f, lum * 0.94f, alpha));
                }
            }

            tex.Apply();
            _rightwardFlameGlowSprite = Sprite.Create(tex, new Rect(0, 0, w, h), new Vector2(0.5f, 0.5f));
            return _rightwardFlameGlowSprite;
        }

        public static Sprite GetSpiritCrestSprite()
        {
            if (_spiritCrestSprite != null) return _spiritCrestSprite;

            int size = 128;
            Texture2D tex = new Texture2D(size, size, TextureFormat.RGBA32, false);
            tex.filterMode = FilterMode.Bilinear;
            float c = (size - 1) * 0.5f;
            float maxR = size * 0.46f;

            for (int y = 0; y < size; y++)
            {
                for (int x = 0; x < size; x++)
                {
                    float nx = (x - c) / maxR;
                    float ny = (y - c) / maxR;
                    float r = Mathf.Sqrt(nx * nx + ny * ny);
                    if (r > 1.0f)
                    {
                        tex.SetPixel(x, y, Color.clear);
                        continue;
                    }

                    // Stylized ethereal hooded spirit crest + swirling spectral flame cloak
                    float crownY = ny - 0.32f;
                    float headDist = Mathf.Sqrt(nx * nx * 1.45f + crownY * crownY * 1.25f);
                    float headGlow = Mathf.Clamp01((0.30f - headDist) * 7f);

                    // Cloak body widening cleanly toward shoulders & tapering downward into twin wisps
                    float cloakW = 0.24f + Mathf.Clamp01((0.36f - ny) * 0.85f) * 0.30f;
                    float taper = Mathf.Clamp01((ny + 0.68f) * 3.5f);
                    float wispTail = Mathf.Sin(ny * 8f + nx * 5f) * 0.06f * Mathf.Clamp01(-ny);
                    float cloakDist = Mathf.Abs(nx + wispTail) / cloakW;
                    float cloakMask = (ny <= 0.42f && ny >= -0.70f)
                        ? Mathf.Clamp01((1.0f - cloakDist) * 4.5f) * taper
                        : 0f;

                    // Subtle glowing eye slits
                    float eyeL = Mathf.Sqrt(Mathf.Pow((nx + 0.11f) * 2.2f, 2f) + Mathf.Pow((ny - 0.30f) * 3.8f, 2f));
                    float eyeR = Mathf.Sqrt(Mathf.Pow((nx - 0.11f) * 2.2f, 2f) + Mathf.Pow((ny - 0.30f) * 3.8f, 2f));
                    float eyeCut = Mathf.Clamp01((Mathf.Min(eyeL, eyeR) - 0.12f) * 14f);

                    // Outer swirling flame wisp halo
                    float angle = Mathf.Atan2(ny, nx);
                    float halo = Mathf.Exp(-Mathf.Pow((r - 0.72f + Mathf.Sin(angle * 3f) * 0.06f) * 7.5f, 2f)) * 0.55f;

                    float body = Mathf.Max(headGlow, cloakMask) * Mathf.Lerp(0.35f, 1.0f, eyeCut);
                    float eyeGlow = (1f - eyeCut) * headGlow * 1.0f;
                    float alpha = Mathf.Clamp01((body * 0.85f + halo + eyeGlow) * Mathf.Clamp01((1.0f - r) * 5f));
                    float shade = Mathf.Clamp01(0.75f + eyeGlow * 0.25f + halo * 0.2f);
                    tex.SetPixel(x, y, new Color(shade, shade, shade, alpha));
                }
            }

            tex.Apply();
            _spiritCrestSprite = Sprite.Create(tex, new Rect(0, 0, size, size), new Vector2(0.5f, 0.5f));
            return _spiritCrestSprite;
        }

        public static Sprite GetAbilityFlashCoreSprite()
        {
            if (_abilityFlashCoreSprite != null) return _abilityFlashCoreSprite;

            int size = 96;
            Texture2D tex = new Texture2D(size, size, TextureFormat.RGBA32, false);
            tex.filterMode = FilterMode.Bilinear;
            float c = (size - 1) * 0.5f;
            float maxR = size * 0.48f;

            for (int y = 0; y < size; y++)
            {
                for (int x = 0; x < size; x++)
                {
                    float nx = (x - c) / maxR;
                    float ny = (y - c) / maxR;
                    float r = Mathf.Sqrt(nx * nx + ny * ny);
                    if (r > 1.05f)
                    {
                        tex.SetPixel(x, y, Color.clear);
                        continue;
                    }

                    // Soft circular halo + sharp 4-point star flare + subtle diagonal rays
                    float orb = Mathf.Exp(-r * r * 5.5f);
                    float crossFlare = (Mathf.Exp(-Mathf.Abs(nx) * 14f) * Mathf.Exp(-r * 2.2f))
                                     + (Mathf.Exp(-Mathf.Abs(ny) * 14f) * Mathf.Exp(-r * 2.2f));
                    float diag1 = (nx + ny) * 0.7071f;
                    float diag2 = (nx - ny) * 0.7071f;
                    float diagFlare = 0.5f * ((Mathf.Exp(-Mathf.Abs(diag1) * 18f) * Mathf.Exp(-r * 3.0f))
                                            + (Mathf.Exp(-Mathf.Abs(diag2) * 18f) * Mathf.Exp(-r * 3.0f)));

                    float coreCircle = Mathf.Clamp01((0.46f - r) * 8f) * 0.75f;
                    float intensity = Mathf.Clamp01(orb * 0.85f + crossFlare * 0.65f + diagFlare * 0.5f + coreCircle);
                    float edgeFade = Mathf.Clamp01((1.02f - r) * 5f);
                    float alpha = Mathf.Clamp01(intensity * edgeFade);
                    float bright = Mathf.Lerp(0.85f, 1.0f, intensity);

                    tex.SetPixel(x, y, new Color(bright, bright, bright, alpha));
                }
            }

            tex.Apply();
            _abilityFlashCoreSprite = Sprite.Create(tex, new Rect(0, 0, size, size), new Vector2(0.5f, 0.5f));
            return _abilityFlashCoreSprite;
        }

        public static Sprite GetAbilityShockwaveRingSprite()
        {
            if (_abilityShockwaveRingSprite != null) return _abilityShockwaveRingSprite;

            int size = 128;
            Texture2D tex = new Texture2D(size, size, TextureFormat.RGBA32, false);
            tex.filterMode = FilterMode.Bilinear;
            float c = (size - 1) * 0.5f;
            float maxR = size * 0.48f;

            for (int y = 0; y < size; y++)
            {
                for (int x = 0; x < size; x++)
                {
                    float nx = (x - c) / maxR;
                    float ny = (y - c) / maxR;
                    float r = Mathf.Sqrt(nx * nx + ny * ny);
                    if (r > 1.0f)
                    {
                        tex.SetPixel(x, y, Color.clear);
                        continue;
                    }

                    float ring1 = Mathf.Exp(-Mathf.Pow((r - 0.82f) * 9.5f, 2f));
                    float ring2 = 0.45f * Mathf.Exp(-Mathf.Pow((r - 0.62f) * 12f, 2f));
                    float alpha = Mathf.Clamp01(ring1 + ring2) * Mathf.Clamp01((1.0f - r) * 8f);
                    tex.SetPixel(x, y, new Color(1f, 1f, 1f, alpha));
                }
            }

            tex.Apply();
            _abilityShockwaveRingSprite = Sprite.Create(tex, new Rect(0, 0, size, size), new Vector2(0.5f, 0.5f));
            return _abilityShockwaveRingSprite;
        }

        private static void EvalSwordShape(float u, float v, out float alpha, out float shade)
        {
            const float aa = 0.035f;
            alpha = 0f;
            shade = 0.9f;

            // Blade (-0.26 to 0.84)
            if (u >= -0.28f && u <= 0.88f)
            {
                float halfW = (u <= 0.56f) ? 0.088f : Mathf.Max(0f, 0.088f * (0.84f - u) / 0.28f);
                float dBlade = halfW - v;
                float a = Mathf.Clamp01((dBlade + aa * 0.5f) / aa);
                if (a > alpha)
                {
                    alpha = a;
                    shade = (v < 0.028f) ? 1.0f : 0.84f;
                }
            }

            // Crossguard (-0.37 to -0.25)
            float dGuard = Mathf.Min(Mathf.Min(u + 0.37f, -0.25f - u), 0.27f - v);
            float ga = Mathf.Clamp01((dGuard + aa * 0.5f) / aa);
            if (ga > alpha)
            {
                alpha = ga;
                shade = 0.96f;
            }

            // Grip (-0.68 to -0.37)
            float dGrip = Mathf.Min(Mathf.Min(u + 0.68f, -0.37f - u), 0.052f - v);
            float ha = Mathf.Clamp01((dGrip + aa * 0.5f) / aa);
            if (ha > alpha)
            {
                alpha = ha;
                shade = 0.72f;
            }

            // Pommel at (-0.74, 0)
            float dPommel = 0.092f - Mathf.Sqrt((u + 0.74f) * (u + 0.74f) + v * v);
            float pa = Mathf.Clamp01((dPommel + aa * 0.5f) / aa);
            if (pa > alpha)
            {
                alpha = pa;
                shade = 0.95f;
            }
        }

        public static Sprite GetCrossedSwordsSprite()
        {
            if (_crossedSwordsSprite != null) return _crossedSwordsSprite;

            int size = 96;
            Texture2D tex = new Texture2D(size, size, TextureFormat.RGBA32, false);
            tex.filterMode = FilterMode.Bilinear;
            float c = (size - 1) * 0.5f;
            float maxR = size * 0.46f;

            for (int y = 0; y < size; y++)
            {
                for (int x = 0; x < size; x++)
                {
                    float nx = (x - c) / maxR;
                    float ny = (y - c) / maxR;

                    // Sword 1: bottom-left -> top-right (+45 deg)
                    float u1 = (nx + ny) * 0.7071f;
                    float v1 = Mathf.Abs((-nx + ny) * 0.7071f);
                    EvalSwordShape(u1, v1, out float a1, out float s1);

                    // Sword 2: bottom-right -> top-left (-45 deg)
                    float u2 = (-nx + ny) * 0.7071f;
                    float v2 = Mathf.Abs((nx + ny) * 0.7071f);
                    EvalSwordShape(u2, v2, out float a2, out float s2);

                    // Subtle bevel overlap shadow where Sword 2 crosses Sword 1
                    EvalSwordShape(u2, Mathf.Max(0f, v2 - 0.045f), out float a2Shadow, out float _);

                    float outA = Mathf.Clamp01(a1 + a2 * (1f - a1));
                    if (outA <= 0.005f)
                    {
                        tex.SetPixel(x, y, Color.clear);
                        continue;
                    }

                    float s1Shadowed = s1 * Mathf.Lerp(1f, 0.45f, a2Shadow * (1f - a2));
                    float outShade = Mathf.Lerp(s1Shadowed, s2, a2);
                    tex.SetPixel(x, y, new Color(outShade, outShade * 0.98f, outShade * 0.92f, outA));
                }
            }

            tex.Apply();
            _crossedSwordsSprite = Sprite.Create(tex, new Rect(0, 0, size, size), new Vector2(0.5f, 0.5f));
            return _crossedSwordsSprite;
        }

        public static GameObject CreateCirclePanel(Transform parent, string name, Color color, Vector2 anchorMin, Vector2 anchorMax, Vector2 pos, Vector2 size)
        {
            var obj = CreatePanel(parent, name, color, anchorMin, anchorMax, pos, size);
            var img = obj.GetComponent<Image>();
            if (img != null)
            {
                img.sprite = GetCircleSprite();
                img.type = Image.Type.Simple;
            }
            return obj;
        }

        public static GameObject CreatePanel(Transform parent, string name, Color color, Vector2 anchorMin, Vector2 anchorMax, Vector2 pos, Vector2 size)
        {
            var obj = new GameObject(name);
            obj.transform.SetParent(parent, false);
            var rect = obj.AddComponent<RectTransform>();
            rect.anchorMin = anchorMin;
            rect.anchorMax = anchorMax;
            rect.anchoredPosition = pos;
            rect.sizeDelta = size;

            var img = obj.AddComponent<Image>();
            img.color = color;
            return obj;
        }

        public static Text CreateText(Transform parent, string name, string content, int fontSize, Color color, TextAnchor align, Vector2 pos, Vector2 size)
        {
            var obj = new GameObject(name);
            obj.transform.SetParent(parent, false);
            var rect = obj.AddComponent<RectTransform>();
            rect.anchoredPosition = pos;
            rect.sizeDelta = size;

            var txt = obj.AddComponent<Text>();
            txt.font = GetFont();
            txt.fontStyle = FontStyle.Bold;
            txt.text = content;
            txt.fontSize = fontSize;
            txt.color = color;
            txt.alignment = align;
            txt.horizontalOverflow = HorizontalWrapMode.Overflow;
            txt.verticalOverflow = VerticalWrapMode.Overflow;
            return txt;
        }

        public static Button CreateButton(Transform parent, string name, string label, Color bgColor, Color textColor, Vector2 pos, Vector2 size, UnityEngine.Events.UnityAction onClick)
        {
            return CreateBeveledButton(parent, name, label, bgColor, textColor, pos, size, 15, onClick);
        }

        public static Button CreateAnchorButton(Transform parent, string name, string label, Color bgColor, Color textColor, Vector2 anchorMin, Vector2 anchorMax, Vector2 pos, Vector2 size, UnityEngine.Events.UnityAction onClick)
        {
            var btn = CreateBeveledButton(parent, name, label, bgColor, textColor, pos, size, 15, onClick);
            var rt = btn.GetComponent<RectTransform>();
            rt.anchorMin = anchorMin;
            rt.anchorMax = anchorMax;
            rt.anchoredPosition = pos;
            return btn;
        }
    }

    public class QuitButtonHandler : MonoBehaviour, UnityEngine.EventSystems.IPointerClickHandler
    {
        public void OnPointerClick(UnityEngine.EventSystems.PointerEventData eventData)
        {
            Debug.Log("🚪 Quit button clicked via PointerClick!");
            if (BattleUIManager.Instance != null)
            {
                BattleUIManager.Instance.OnQuitClicked();
            }
            else
            {
                Application.Quit();
                try
                {
                    System.Diagnostics.Process.GetCurrentProcess().Kill();
                }
                catch { }
            }
        }
    }
}
