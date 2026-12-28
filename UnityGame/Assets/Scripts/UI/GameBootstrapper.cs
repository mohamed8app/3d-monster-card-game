using System;
using System.IO;
using System.Collections;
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
        private static Font fantasyFont;
        private static Sprite _menuPlaqueHeroSprite;
        private static Sprite _menuPlaqueNormalSprite;
        private static Sprite _menuPlaqueHoverSprite;
        private static Sprite _loadingBarFrameSprite;
        private static Sprite _loadingBarFillSprite;
        private static Sprite _bottomFadeGradientSprite;
        private static Sprite _topFadeGradientSprite;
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

        public static Font GetFantasyFont()
        {
            if (fantasyFont == null)
            {
                try { fantasyFont = Resources.Load<Font>("Fonts/Metamorphous-Regular"); } catch { }
                if (fantasyFont == null) fantasyFont = GetFont();
            }
            return fantasyFont;
        }

        public static void AttachUiHoverSfx(GameObject go)
        {
            if (go == null) return;
            var trigger = go.GetComponent<EventTrigger>() ?? go.AddComponent<EventTrigger>();
            var entry = new EventTrigger.Entry { eventID = EventTriggerType.PointerEnter };
            entry.callback.AddListener(_ => MonsterCardGame.Audio.SoundManager.Instance?.PlayUiHover());
            trigger.triggers.Add(entry);
        }

        private static Sprite _menuPlaqueSlimSprite;

        private static void EnsureMenuPlaqueSprites()
        {
            // Pure Polished Black Marble & Matte Moon-Silver buttons (exact native aspect sets — ZERO stretching!)
            var pureHeroWide = MarbleUITheme.GetSprite(MarbleUITheme.MenuBtnHeroWide);
            var pureSlimBtn = MarbleUITheme.GetSprite(MarbleUITheme.MenuBtnSlim);
            var pureMarbleBtn = MarbleUITheme.GetSprite(MarbleUITheme.MenuBtnNormal);

            if (_menuPlaqueHeroSprite == null)
            {
                _menuPlaqueHeroSprite = pureHeroWide ?? pureMarbleBtn;
                if (_menuPlaqueHeroSprite == null)
                {
                    var tex = Resources.Load<Texture2D>("UI/menu_btn_hero");
                    if (tex != null) _menuPlaqueHeroSprite = Sprite.Create(tex, new Rect(0, 0, tex.width, tex.height), new Vector2(0.5f, 0.5f));
                }
            }
            if (_menuPlaqueSlimSprite == null)
            {
                _menuPlaqueSlimSprite = pureSlimBtn ?? pureMarbleBtn;
            }
            if (_menuPlaqueNormalSprite == null)
            {
                _menuPlaqueNormalSprite = pureMarbleBtn;
                if (_menuPlaqueNormalSprite == null)
                {
                    var tex = Resources.Load<Texture2D>("UI/menu_btn_normal");
                    if (tex != null) _menuPlaqueNormalSprite = Sprite.Create(tex, new Rect(0, 0, tex.width, tex.height), new Vector2(0.5f, 0.5f));
                }
            }
            if (_menuPlaqueHoverSprite == null)
            {
                _menuPlaqueHoverSprite = pureMarbleBtn;
                if (_menuPlaqueHoverSprite == null)
                {
                    var tex = Resources.Load<Texture2D>("UI/menu_btn_hover");
                    if (tex != null) _menuPlaqueHoverSprite = Sprite.Create(tex, new Rect(0, 0, tex.width, tex.height), new Vector2(0.5f, 0.5f));
                }
            }
        }

        /// <summary>
        /// Creates a Main-Menu-grade ornate image plaque button with exact native aspect selection (ZERO stretching!).
        /// </summary>
        public static Button CreateMenuPlaqueButton(Transform parent, string name, string label, Vector2 pos, Vector2 size,
            int fontSize, bool isHero, UnityEngine.Events.UnityAction onClick, bool isDanger = false, bool playBackSfx = false)
        {
            EnsureMenuPlaqueSprites();

            var go = new GameObject(name, typeof(RectTransform), typeof(Image), typeof(Button));
            go.transform.SetParent(parent, false);
            var rt = go.GetComponent<RectTransform>();
            rt.anchorMin = new Vector2(0.5f, 0.5f);
            rt.anchorMax = new Vector2(0.5f, 0.5f);
            rt.pivot = new Vector2(0.5f, 0.5f);
            rt.anchoredPosition = pos;
            rt.sizeDelta = size;

            float rectAspect = size.x / Mathf.Max(1f, size.y);
            var img = go.GetComponent<Image>();
            if (isHero)
            {
                img.sprite = _menuPlaqueHeroSprite ?? _menuPlaqueNormalSprite;
            }
            else if (rectAspect >= 5.8f && _menuPlaqueSlimSprite != null)
            {
                img.sprite = _menuPlaqueSlimSprite;
            }
            else
            {
                img.sprite = _menuPlaqueNormalSprite;
            }
            img.type = Image.Type.Simple;
            img.preserveAspect = true;
            img.color = img.sprite != null
                ? Color.white
                : (isHero ? new Color(0.12f, 0.36f, 0.22f, 0.94f) : new Color(0.08f, 0.09f, 0.14f, 0.92f));

            var btn = go.GetComponent<Button>();
            btn.targetGraphic = img;
            if (_menuPlaqueHoverSprite != null)
            {
                MarbleUITheme.AttachSmoothHoverFade(go, _menuPlaqueHoverSprite, true);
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
                if (playBackSfx || isDanger) MonsterCardGame.Audio.SoundManager.Instance?.PlayUiBack();
                else MonsterCardGame.Audio.SoundManager.Instance?.PlayUiClick();
                onClick?.Invoke();
            });
            AttachUiHoverSfx(go);

            var txtGo = new GameObject("Label", typeof(RectTransform), typeof(Text));
            txtGo.transform.SetParent(go.transform, false);
            var trt = txtGo.GetComponent<RectTransform>();
            trt.anchorMin = Vector2.zero;
            trt.anchorMax = Vector2.one;
            trt.offsetMin = new Vector2(16f, 2f);
            trt.offsetMax = new Vector2(-16f, -2f);

            var txt = txtGo.GetComponent<Text>();
            txt.text = label;
            txt.font = GetFantasyFont();
            txt.fontSize = fontSize;
            txt.fontStyle = FontStyle.Normal;
            txt.alignment = TextAnchor.MiddleCenter;
            txt.resizeTextForBestFit = true;
            txt.resizeTextMinSize = Mathf.Max(10, fontSize - 5);
            txt.resizeTextMaxSize = fontSize;
            txt.color = isDanger
                ? new Color(0.96f, 0.72f, 0.68f)
                : (isHero ? new Color(0.99f, 0.92f, 0.72f) : new Color(0.93f, 0.86f, 0.70f));
            txt.raycastTarget = false;

            var sh = txtGo.AddComponent<Shadow>();
            sh.effectColor = new Color(0f, 0f, 0f, 0.92f);
            sh.effectDistance = new Vector2(1.5f, -1.5f);

            return btn;
        }

        /// <summary>
        /// Creates an ornate antique-gold volume slider reusing UI/loading_bar_frame and UI/loading_bar_fill sprites.
        /// </summary>
        public static Slider CreateOrnateVolumeSlider(Transform parent, string name, Vector2 pos, Vector2 size,
            float initialValue, UnityEngine.Events.UnityAction<float> onValueChanged)
        {
            if (_loadingBarFrameSprite == null)
            {
                _loadingBarFrameSprite = MarbleUITheme.GetSprite(MarbleUITheme.SliderTrack);
                if (_loadingBarFrameSprite == null)
                {
                    var tex = Resources.Load<Texture2D>("UI/loading_bar_frame");
                    if (tex != null) _loadingBarFrameSprite = Sprite.Create(tex, new Rect(0, 0, tex.width, tex.height), new Vector2(0.5f, 0.5f));
                }
            }
            if (_loadingBarFillSprite == null)
            {
                _loadingBarFillSprite = MarbleUITheme.GetSprite(MarbleUITheme.SliderFill);
                if (_loadingBarFillSprite == null)
                {
                    var tex = Resources.Load<Texture2D>("UI/loading_bar_fill");
                    if (tex != null) _loadingBarFillSprite = Sprite.Create(tex, new Rect(0, 0, tex.width, tex.height), new Vector2(0.5f, 0.5f));
                }
            }

            var sliderObj = new GameObject(name, typeof(RectTransform), typeof(Slider));
            sliderObj.transform.SetParent(parent, false);
            var srt = sliderObj.GetComponent<RectTransform>();
            srt.anchorMin = new Vector2(0.5f, 0.5f);
            srt.anchorMax = new Vector2(0.5f, 0.5f);
            srt.pivot = new Vector2(0.5f, 0.5f);
            srt.anchoredPosition = pos;
            srt.sizeDelta = size;

            var slider = sliderObj.GetComponent<Slider>();
            slider.minValue = 0f;
            slider.maxValue = 1f;
            slider.direction = Slider.Direction.LeftToRight;

            // Ornate gothic bar frame background
            var bgObj = new GameObject("FrameBg", typeof(RectTransform), typeof(Image));
            bgObj.transform.SetParent(sliderObj.transform, false);
            var bgRt = bgObj.GetComponent<RectTransform>();
            bgRt.anchorMin = Vector2.zero;
            bgRt.anchorMax = Vector2.one;
            bgRt.offsetMin = Vector2.zero;
            bgRt.offsetMax = Vector2.zero;
            var bgImg = bgObj.GetComponent<Image>();
            if (_loadingBarFrameSprite != null)
            {
                bgImg.sprite = _loadingBarFrameSprite;
                bgImg.color = Color.white;
            }
            else
            {
                bgImg.color = new Color(0.05f, 0.06f, 0.10f, 0.96f);
            }

            // Inner groove matching loading_bar_frame recessed slot
            var fillArea = new GameObject("FillArea", typeof(RectTransform));
            fillArea.transform.SetParent(sliderObj.transform, false);
            var fillAreaRt = fillArea.GetComponent<RectTransform>();
            fillAreaRt.anchorMin = new Vector2(0.085f, 0.30f);
            fillAreaRt.anchorMax = new Vector2(0.915f, 0.70f);
            fillAreaRt.offsetMin = Vector2.zero;
            fillAreaRt.offsetMax = Vector2.zero;

            var fillObj = new GameObject("Fill", typeof(RectTransform), typeof(Image));
            fillObj.transform.SetParent(fillArea.transform, false);
            var fillRt = fillObj.GetComponent<RectTransform>();
            fillRt.anchorMin = Vector2.zero;
            fillRt.anchorMax = Vector2.one;
            fillRt.offsetMin = Vector2.zero;
            fillRt.offsetMax = Vector2.zero;
            var fillImg = fillObj.GetComponent<Image>();
            if (_loadingBarFillSprite != null)
            {
                fillImg.sprite = _loadingBarFillSprite;
                fillImg.color = Color.white;
            }
            else
            {
                fillImg.color = new Color(0.92f, 0.76f, 0.34f, 1f);
            }
            fillImg.raycastTarget = false;

            // Draggable burnished gold medallion handle
            var handleArea = new GameObject("HandleSlideArea", typeof(RectTransform));
            handleArea.transform.SetParent(sliderObj.transform, false);
            var handleAreaRt = handleArea.GetComponent<RectTransform>();
            handleAreaRt.anchorMin = new Vector2(0.085f, 0f);
            handleAreaRt.anchorMax = new Vector2(0.915f, 1f);
            handleAreaRt.offsetMin = Vector2.zero;
            handleAreaRt.offsetMax = Vector2.zero;

            var handleObj = new GameObject("Handle", typeof(RectTransform), typeof(Image));
            handleObj.transform.SetParent(handleArea.transform, false);
            var handleRt = handleObj.GetComponent<RectTransform>();
            handleRt.sizeDelta = new Vector2(22f, 22f);
            var handleImg = handleObj.GetComponent<Image>();
            if (!MarbleUITheme.ApplySprite(handleImg, MarbleUITheme.SliderKnob, true))
            {
                handleImg.sprite = GetCircleSprite();
                handleImg.color = new Color(0.98f, 0.85f, 0.46f, 1f);
            }
            var hOutline = handleObj.AddComponent<Outline>();
            hOutline.effectColor = new Color(0.18f, 0.12f, 0.04f, 0.95f);
            hOutline.effectDistance = new Vector2(1.5f, -1.5f);

            slider.fillRect = fillRt;
            slider.handleRect = handleRt;
            slider.targetGraphic = handleImg;
            slider.SetValueWithoutNotify(Mathf.Clamp01(initialValue));
            if (onValueChanged != null)
            {
                slider.onValueChanged.AddListener(onValueChanged);
            }
            return slider;
        }

        public static Sprite GetSoftVerticalGradientSprite(bool darkAtBottom)
        {
            if (darkAtBottom && _bottomFadeGradientSprite != null) return _bottomFadeGradientSprite;
            if (!darkAtBottom && _topFadeGradientSprite != null) return _topFadeGradientSprite;

            const int h = 64;
            Texture2D tex = new Texture2D(1, h, TextureFormat.RGBA32, false);
            tex.wrapMode = TextureWrapMode.Clamp;
            tex.filterMode = FilterMode.Bilinear;
            for (int y = 0; y < h; y++)
            {
                float t = y / (float)(h - 1); // 0 = bottom, 1 = top
                float a = darkAtBottom ? Mathf.Pow(1f - t, 1.55f) : Mathf.Pow(t, 1.75f);
                tex.SetPixel(0, y, new Color(1f, 1f, 1f, Mathf.Clamp01(a)));
            }
            tex.Apply();
            Sprite spr = Sprite.Create(tex, new Rect(0, 0, 1, h), new Vector2(0.5f, 0.5f));
            if (darkAtBottom) _bottomFadeGradientSprite = spr;
            else _topFadeGradientSprite = spr;
            return spr;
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

                // Ensure Camera & EventSystem exist immediately so Loading Screen renders on Frame 1
                EnsureCamera();
                EnsureEventSystem();

                var loaderObj = new GameObject("StartupLoadingRunner");
                var runner = loaderObj.AddComponent<StartupLoadingRunner>();
                runner.BeginStagedBoot();
                return;
            }
            else if (FindObjectOfType<GameManager>() != null)
            {
                return;
            }

            BuildSceneSynchronous();
        }

        private sealed class StartupLoadingRunner : MonoBehaviour
        {
            private Canvas loadingCanvas;
            private CanvasGroup canvasGroup;
            private RectTransform barFillRect;
            private Text statusText;
            private Text percentText;
            private float displayedProgress = 0f;

            public void BeginStagedBoot()
            {
                BuildLoadingOverlay();
                StartCoroutine(BootSequenceCoroutine());
            }

            private void BuildLoadingOverlay()
            {
                var canvasObj = new GameObject("StartupLoadingCanvas");
                canvasObj.transform.SetParent(transform, false);
                loadingCanvas = canvasObj.AddComponent<Canvas>();
                loadingCanvas.renderMode = RenderMode.ScreenSpaceOverlay;
                loadingCanvas.sortingOrder = 9999;

                var scaler = canvasObj.AddComponent<CanvasScaler>();
                scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
                scaler.referenceResolution = new Vector2(1920f, 1080f);
                scaler.screenMatchMode = CanvasScaler.ScreenMatchMode.Expand;
                scaler.matchWidthOrHeight = 0.5f;

                canvasObj.AddComponent<GraphicRaycaster>();
                canvasGroup = canvasObj.AddComponent<CanvasGroup>();
                canvasGroup.alpha = 1f;
                canvasGroup.blocksRaycasts = true;

                // Deep obsidian base backdrop
                var bgObj = new GameObject("Backdrop");
                bgObj.transform.SetParent(canvasObj.transform, false);
                var bgRect = bgObj.AddComponent<RectTransform>();
                bgRect.anchorMin = Vector2.zero;
                bgRect.anchorMax = Vector2.one;
                bgRect.sizeDelta = Vector2.zero;
                var bgImg = bgObj.AddComponent<Image>();
                bgImg.color = new Color(0.018f, 0.016f, 0.028f, 1f);

                // Atmospheric sanctuary artwork behind loading screen (21:9 covers PC 16:9 & Mobile 20:9!)
                var artTex = MarbleUITheme.GetTexture(MarbleUITheme.MainMenuBgWide)
                             ?? Resources.Load<Texture2D>("UI/main_menu_bg_1")
                             ?? Resources.Load<Texture2D>("UI/main_menu_bg");
                if (artTex != null)
                {
                    var artObj = new GameObject("LoadingAtmosphereArt", typeof(RectTransform), typeof(RawImage), typeof(AspectRatioFitter));
                    artObj.transform.SetParent(bgObj.transform, false);
                    var artRt = artObj.GetComponent<RectTransform>();
                    artRt.anchorMin = Vector2.zero;
                    artRt.anchorMax = Vector2.one;
                    artRt.offsetMin = Vector2.zero;
                    artRt.offsetMax = Vector2.zero;
                    var artRaw = artObj.GetComponent<RawImage>();
                    artRaw.texture = artTex;
                    artRaw.color = new Color(0.55f, 0.50f, 0.48f, 0.24f);
                    artRaw.raycastTarget = false;
                    var arf = artObj.GetComponent<AspectRatioFitter>();
                    arf.aspectMode = AspectRatioFitter.AspectMode.EnvelopeParent;
                    arf.aspectRatio = (float)artTex.width / Mathf.Max(1, artTex.height);
                }

                // Smooth radial twilight mist scrim
                var mistTex = Resources.Load<Texture2D>("UI/menu_center_mist_vignette");
                if (mistTex != null)
                {
                    var mistObj = new GameObject("LoadingCenterMist", typeof(RectTransform), typeof(RawImage));
                    mistObj.transform.SetParent(bgObj.transform, false);
                    var mrt = mistObj.GetComponent<RectTransform>();
                    mrt.anchorMin = Vector2.zero;
                    mrt.anchorMax = Vector2.one;
                    mrt.offsetMin = Vector2.zero;
                    mrt.offsetMax = Vector2.zero;
                    var mraw = mistObj.GetComponent<RawImage>();
                    mraw.texture = mistTex;
                    mraw.color = new Color(1f, 1f, 1f, 0.92f);
                    mraw.raycastTarget = false;
                }

                var fantasyFont = Resources.Load<Font>("Fonts/Metamorphous-Regular");

                // Hero Centerpiece: Official DECK OF VEILS Black Marble & Moon-Silver Title Crest + Engraved Title
                var marbleCrestTex = MarbleUITheme.GetTexture(MarbleUITheme.TitleCrest);
                var crestTex = marbleCrestTex ?? Resources.Load<Texture2D>("UI/deck_of_veils_title_crest");
                if (crestTex != null)
                {
                    var crestObj = new GameObject("LoadingTitleCrest", typeof(RectTransform), typeof(RawImage));
                    crestObj.transform.SetParent(bgObj.transform, false);
                    var crt = crestObj.GetComponent<RectTransform>();
                    crt.anchorMin = new Vector2(0.5f, 0.5f);
                    crt.anchorMax = new Vector2(0.5f, 0.5f);
                    crt.pivot = new Vector2(0.5f, 0.5f);
                    float ch = marbleCrestTex != null ? 260f : 370f;
                    float cw = ch * ((float)crestTex.width / Mathf.Max(1, crestTex.height));
                    crt.sizeDelta = new Vector2(cw, ch);
                    crt.anchoredPosition = new Vector2(0f, marbleCrestTex != null ? 195f : 152f);
                    var craw = crestObj.GetComponent<RawImage>();
                    craw.texture = crestTex;
                    craw.color = Color.white;
                    craw.raycastTarget = false;
                }
                if (marbleCrestTex != null || crestTex == null)
                {
                    var wordmarkTex = Resources.Load<Texture2D>("UI/deck_of_veils_wordmark");
                    if (wordmarkTex != null)
                    {
                        float wmH = 112f;
                        float wmW = wmH * ((float)wordmarkTex.width / Mathf.Max(1, wordmarkTex.height));
                        var wmBox = new GameObject("LoadingTitleWordmarkBox", typeof(RectTransform));
                        wmBox.transform.SetParent(bgObj.transform, false);
                        var boxRt = wmBox.GetComponent<RectTransform>();
                        boxRt.anchorMin = new Vector2(0.5f, 0.5f);
                        boxRt.anchorMax = new Vector2(0.5f, 0.5f);
                        boxRt.pivot = new Vector2(0.5f, 0.5f);
                        boxRt.sizeDelta = new Vector2(wmW, wmH);
                        boxRt.anchoredPosition = new Vector2(0f, marbleCrestTex != null ? 16f : 120f);

                        var wmObj = new GameObject("LoadingTitleWordmark", typeof(RectTransform), typeof(RawImage));
                        wmObj.transform.SetParent(wmBox.transform, false);
                        var wrt = wmObj.GetComponent<RectTransform>();
                        wrt.anchorMin = Vector2.zero;
                        wrt.anchorMax = Vector2.one;
                        wrt.offsetMin = Vector2.zero;
                        wrt.offsetMax = Vector2.zero;
                        var wraw = wmObj.GetComponent<RawImage>();
                        wraw.texture = wordmarkTex;
                        wraw.color = Color.white;
                        wraw.raycastTarget = false;
                        MonsterCardGame.UI.VFX.WordmarkLivingVFX.Attach(wmObj, isMini: false);
                    }
                    else
                    {
                        var titleText = CreateText(bgObj.transform, "Title",
                            "D E C K   O F   V E I L S", 54,
                            new Color(0.95f, 0.90f, 0.74f), TextAnchor.MiddleCenter,
                            new Vector2(0f, marbleCrestTex != null ? 24f : 120f), new Vector2(1060f, 76f));
                        if (fantasyFont != null) titleText.font = fantasyFont;
                        titleText.fontStyle = FontStyle.Normal;
                        titleText.raycastTarget = false;
                        AddTextShadow(titleText);
                    }
                }

                // Percentage label cleanly above the ornate loading bar
                percentText = CreateText(bgObj.transform, "PercentLabel",
                    "0%", 24,
                    new Color(0.99f, 0.90f, 0.62f), TextAnchor.MiddleCenter,
                    new Vector2(0f, -78f), new Vector2(240f, 34f));
                if (fantasyFont != null) percentText.font = fantasyFont;
                percentText.fontStyle = FontStyle.Normal;
                AddTextShadow(percentText);

                // Custom Black Marble & Moon-Silver Loading Bar
                var barFrameTex = MarbleUITheme.GetTexture(MarbleUITheme.LoadingBarFrame) ?? Resources.Load<Texture2D>("UI/loading_bar_frame");
                var barFillTex = MarbleUITheme.GetTexture(MarbleUITheme.LoadingBarFill) ?? Resources.Load<Texture2D>("UI/loading_bar_fill");

                var trackObj = new GameObject("ProgressTrack", typeof(RectTransform));
                trackObj.transform.SetParent(bgObj.transform, false);
                var trackRect = trackObj.GetComponent<RectTransform>();
                trackRect.anchorMin = new Vector2(0.5f, 0.5f);
                trackRect.anchorMax = new Vector2(0.5f, 0.5f);
                trackRect.sizeDelta = new Vector2(880f, 96f);
                trackRect.anchoredPosition = new Vector2(0f, -138f);

                if (barFrameTex != null)
                {
                    var frameImg = trackObj.AddComponent<RawImage>();
                    frameImg.texture = barFrameTex;
                    frameImg.color = Color.white;
                    frameImg.raycastTarget = false;
                }
                else
                {
                    var fallbackImg = trackObj.AddComponent<Image>();
                    fallbackImg.color = new Color(0.04f, 0.04f, 0.06f, 0.95f);
                }

                // Inner groove container matching the exact recessed track inside loading_bar_frame.png
                var grooveObj = new GameObject("ProgressGroove", typeof(RectTransform));
                grooveObj.transform.SetParent(trackObj.transform, false);
                var grooveRt = grooveObj.GetComponent<RectTransform>();
                grooveRt.anchorMin = new Vector2(0.074f, 0.34f);
                grooveRt.anchorMax = new Vector2(0.926f, 0.66f);
                grooveRt.offsetMin = Vector2.zero;
                grooveRt.offsetMax = Vector2.zero;

                // Luminous Molten-Gold Progress Fill (anchorMax.x driven 0..1)
                var fillObj = new GameObject("ProgressFill", typeof(RectTransform));
                fillObj.transform.SetParent(grooveObj.transform, false);
                barFillRect = fillObj.GetComponent<RectTransform>();
                barFillRect.anchorMin = new Vector2(0f, 0f);
                barFillRect.anchorMax = new Vector2(0f, 1f);
                barFillRect.offsetMin = Vector2.zero;
                barFillRect.offsetMax = Vector2.zero;
                if (barFillTex != null)
                {
                    var fillRaw = fillObj.AddComponent<RawImage>();
                    fillRaw.texture = barFillTex;
                    fillRaw.color = Color.white;
                    fillRaw.raycastTarget = false;
                }
                else
                {
                    var fillImg = fillObj.AddComponent<Image>();
                    fillImg.color = new Color(0.92f, 0.72f, 0.28f, 1f);
                }

                // Stage description label cleanly below the ornate loading bar
                statusText = CreateText(bgObj.transform, "StatusLabel",
                    "Awakening the Sanctuary...", 16,
                    new Color(0.92f, 0.86f, 0.72f), TextAnchor.MiddleCenter,
                    new Vector2(0f, -206f), new Vector2(860f, 30f));
                if (fantasyFont != null) statusText.font = fantasyFont;
                statusText.fontStyle = FontStyle.Normal;
                AddTextShadow(statusText);

                // Subtle golden hairline divider + Rotating Tactical Lore Tip
                var divObj = new GameObject("TipDivider", typeof(RectTransform), typeof(Image));
                divObj.transform.SetParent(bgObj.transform, false);
                var divRt = divObj.GetComponent<RectTransform>();
                divRt.anchorMin = new Vector2(0.5f, 0.5f);
                divRt.anchorMax = new Vector2(0.5f, 0.5f);
                divRt.sizeDelta = new Vector2(540f, 1.5f);
                divRt.anchoredPosition = new Vector2(0f, -286f);
                divObj.GetComponent<Image>().color = new Color(0.84f, 0.68f, 0.36f, 0.45f);

                string[] tips = new string[]
                {
                    "Sacrifice unused cards from your hand to forge permanent Aether Mana.",
                    "Covenants bind both strength and sacrifice — master their restriction to dominate.",
                    "Hidden Dual-Stances conceal your true intent until the exact moment of clash.",
                    "Barriers hold the line with zero Attack — shatter them before striking the Commander.",
                    "Evolving Monsters ascend from Stage I to Stage III, unlocking devastating forms.",
                    "Ten Elements and Ten Clans clash beneath the Veil — build a 40-card synergy."
                };
                string chosenTip = tips[UnityEngine.Random.Range(0, tips.Length)];
                var tipTxt = CreateText(bgObj.transform, "LoreTipText",
                    chosenTip, 15,
                    new Color(0.76f, 0.70f, 0.56f), TextAnchor.MiddleCenter,
                    new Vector2(0f, -326f), new Vector2(980f, 34f));
                if (fantasyFont != null) tipTxt.font = fantasyFont;
                tipTxt.fontStyle = FontStyle.Normal;
                AddTextShadow(tipTxt);
            }

            private void SetProgress(float target, string message)
            {
                displayedProgress = Mathf.Clamp01(target);
                if (barFillRect != null)
                {
                    barFillRect.anchorMax = new Vector2(displayedProgress, 1f);
                }
                if (percentText != null)
                {
                    percentText.text = $"{Mathf.RoundToInt(displayedProgress * 100f)}%";
                }
                if (statusText != null)
                {
                    statusText.text = message;
                }
            }

            private IEnumerator BootSequenceCoroutine()
            {
                SetProgress(0.08f, "Initializing Audio & Sound Effects Engine...");
                yield return null;

                Debug.Log("🚀 Building AAA Fantasy Tactical Battlefield & Zonal UI...");
                EnsureSoundManager();

                SetProgress(0.24f, "Initializing Core Combat & Rules Engine...");
                yield return null;

                var canvas = CreateMainCanvas();
                var gameManagerObj = new GameObject("GameManager");
                var gm = gameManagerObj.AddComponent<GameManager>();
                gm.deferAutoInit = true;
                gameManagerObj.AddComponent<CombatSystem>();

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

                SetProgress(0.46f, "Building Tactical Battlefield & Arena UI...");
                yield return null;

                var uiManagerObj = new GameObject("BattleUIManager");
                uiManagerObj.transform.SetParent(canvas.transform);
                var ui = uiManagerObj.AddComponent<BattleUIManager>();
                BuildVisualArena(canvas.transform, ui, humanPlayer, aiPlayer);

                SetProgress(0.68f, "Loading 1,470 Cards, Spells & Covenants Database...");
                yield return null;

                gm.monstersJsonFile = Resources.Load<TextAsset>("monsters_150");
                gm.InitializeDatabaseAndCatalog();

                SetProgress(0.84f, "Loading Master Fighter V4 Neural Brain & Roster...");
                yield return null;

                gm.LoadV2Roster41(forceReload: true);
                try { V3MasterFighterBrain.Load("master_fighter_v3"); } catch { }

                SetProgress(0.95f, "Preparing Card Gallery & Arena...");
                yield return null;

                if (CardGalleryUIManager.Instance != null)
                {
                    CardGalleryUIManager.Instance.RefreshAfterBootLoading();
                }

                SetProgress(1.0f, "Ready for Battle!");
                Debug.Log("🎉 AAA Fantasy Tactical Battlefield built! Ready for battle.");
                yield return new WaitForSecondsRealtime(0.20f);

                // Smooth fade out
                float fadeDuration = 0.30f;
                float t = 0f;
                while (t < fadeDuration)
                {
                    t += Time.unscaledDeltaTime;
                    if (canvasGroup != null)
                    {
                        canvasGroup.alpha = Mathf.Clamp01(1f - (t / fadeDuration));
                    }
                    yield return null;
                }

                Destroy(gameObject);
            }
        }

        private static void BuildSceneSynchronous()
        {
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
            scaler.dynamicPixelsPerUnit = 4.0f;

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
            ui.battleScreenRoot = screenRoot;

            // Unified Dark Obsidian Backdrop behind everything
            var mainBg = CreatePanel(screenRoot.transform, "MainCanvasBackground", new Color(0.03f, 0.04f, 0.06f, 1f),
                Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero);
            mainBg.transform.SetAsFirstSibling();

            bool useMarbleUI = MarbleUITheme.IsAvailable;
            Sprite masterFrameSprite = useMarbleUI ? null : LoadResourceSprite("ui_master_board_frame");
            Sprite arenaGroundSprite = LoadResourceSprite("arena_ground");

            // =========================================================================
            // ZONE 1: Open-Arena Battlefield Window (Full-Screen 100% live environment when Marble UI is active!)
            // =========================================================================
            Vector2 boardMin = useMarbleUI ? Vector2.zero : new Vector2(0.2253f, 0.1806f);
            Vector2 boardMax = useMarbleUI ? Vector2.one : new Vector2(0.7747f, 0.8194f);
            var centerBoard = CreateAnchoredBox(screenRoot.transform, "CenterBattleBoard", new Color(0.04f, 0.05f, 0.08f, 1f),
                boardMin, boardMax, false);
            centerBoard.AddComponent<RectMask2D>();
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
            // ZONE 1.8: 12 Tactical Battlefield Slots ABOVE frame overlay (expanded for Open-Arena!)
            // =========================================================================
            var slotsOverlay = new GameObject("BattleSlotsOverlay");
            slotsOverlay.transform.SetParent(screenRoot.transform, false);
            var slotsRt = slotsOverlay.AddComponent<RectTransform>();
            bool isMobileSlots = UILayoutProfile.Current.isMobileLayout;
            if (isMobileSlots)
            {
                // Mobile (20:9, true 2400x1080 Expand canvas): Tight edge-to-edge 6x2 grid with huge cards!
                slotsRt.anchorMin = new Vector2(0.088f, 0.282f);
                slotsRt.anchorMax = new Vector2(0.736f, 0.846f);
            }
            else
            {
                slotsRt.anchorMin = useMarbleUI ? new Vector2(0.236f, 0.190f) : new Vector2(0.2289f, 0.1850f);
                slotsRt.anchorMax = useMarbleUI ? new Vector2(0.764f, 0.835f) : new Vector2(0.7711f, 0.8150f);
            }
            slotsRt.offsetMin = Vector2.zero;
            slotsRt.offsetMax = Vector2.zero;
            BuildSlotsRow(slotsOverlay.transform, ui, ai, false);
            BuildSlotsRow(slotsOverlay.transform, ui, human, true);

            // =========================================================================
            // Dedicated SafeArea HUD layer (full-bleed on PC 16:9, automatically avoids camera notch & gesture bar on Mobile 20:9!)
            Transform hudRoot = useMarbleUI ? SafeAreaFitter.CreateContainer(screenRoot.transform, "BattleSafeAreaHUD") : screenRoot.transform;

            // =========================================================================
            // ZONE 2 & 3: Top Enemy Hand & Bottom Player Hand
            // =========================================================================
            BuildHandDock(hudRoot, ui, false, null);
            BuildHandDock(hudRoot, ui, true, null);

            // =========================================================================
            // ZONE 4: LEFT WING (Commander Citadels, Utility Seals & Card Inspector)
            // =========================================================================
            BuildCommanderCitadel(hudRoot, ui, false, null);
            BuildCommanderCitadel(hudRoot, ui, true, null);

            // 4.1–4.3 Unified Left-Wing Card Details & Utility Tablet (40)
            // Fills the ENTIRE clean gap between Enemy HUD (0.822) and Player HUD (0.168) without touching them!
            bool isMobInsp = UILayoutProfile.Current.covenantInspectorOnLeft;
            if (useMarbleUI && !isMobInsp)
            {
                // Exact native 0.6468 aspect ratio (438x680 on 1920x1080 -> zero stretching!)
                var detailsPanel = CreateAnchoredBox(hudRoot, "CardDetailsInspectorPanel", Color.white,
                    new Vector2(0.008f, 0.180f), new Vector2(0.236f, 0.810f), false);
                var dpImg = detailsPanel.GetComponent<Image>();
                MarbleUITheme.ApplySprite(dpImg, MarbleUITheme.PcInspectorPanel, false);
                dpImg.type = Image.Type.Simple;
                dpImg.preserveAspect = false;
                ui.cardDetailsPanel = detailsPanel;

                // Tier 1 Left: Chronicle / Battle Log Button (pixel-exact sculpted rim + Book icon illumination on Hover/Press/Open)
                var chronicleBtnObj = CreateAnchoredBox(detailsPanel.transform, "LeftChronicleIconBtn", new Color(1f, 1f, 1f, 0.004f),
                    new Vector2(0.055f, 0.892f), new Vector2(0.492f, 0.968f), true);
                var chronicleBtn = chronicleBtnObj.AddComponent<Button>();
                chronicleBtn.targetGraphic = chronicleBtnObj.GetComponent<Image>();
                chronicleBtn.transition = Selectable.Transition.None;
                chronicleBtn.navigation = new Navigation { mode = Navigation.Mode.None };
                var chronicleLitObj = CreateAnchoredBox(chronicleBtnObj.transform, "ChronicleLitOverlay", new Color(1f, 1f, 1f, 0f),
                    Vector2.zero, Vector2.one, false);
                var chronicleLitImg = chronicleLitObj.GetComponent<Image>();
                MarbleUITheme.ApplySprite(chronicleLitImg, MarbleUITheme.InspectorChronicleLit, false);
                chronicleLitImg.type = Image.Type.Simple;
                chronicleLitImg.preserveAspect = false;
                var chronicleCtrl = chronicleBtnObj.AddComponent<InspectorPocketButtonController>();
                chronicleCtrl.litOverlayImage = chronicleLitImg;
                chronicleCtrl.pressTargetRect = chronicleLitObj.GetComponent<RectTransform>();
                chronicleCtrl.isActiveCheck = () => ui.combatLogPanelObj != null && ui.combatLogPanelObj.activeSelf;
                AttachUiHoverSfx(chronicleBtnObj);
                chronicleBtn.onClick.AddListener(() =>
                {
                    MonsterCardGame.Audio.SoundManager.Instance?.PlayUiClick();
                    ui.ToggleCombatLogDrawer();
                });

                // Tier 1 Right: Settings Button (pixel-exact sculpted rim + Gear icon illumination on Hover/Press/Open)
                var gearBtnObj = CreateAnchoredBox(detailsPanel.transform, "LeftMenuGearIconBtn", new Color(1f, 1f, 1f, 0.004f),
                    new Vector2(0.508f, 0.892f), new Vector2(0.945f, 0.968f), true);
                var gearBtn = gearBtnObj.AddComponent<Button>();
                gearBtn.targetGraphic = gearBtnObj.GetComponent<Image>();
                gearBtn.transition = Selectable.Transition.None;
                gearBtn.navigation = new Navigation { mode = Navigation.Mode.None };
                var gearLitObj = CreateAnchoredBox(gearBtnObj.transform, "SettingsLitOverlay", new Color(1f, 1f, 1f, 0f),
                    Vector2.zero, Vector2.one, false);
                var gearLitImg = gearLitObj.GetComponent<Image>();
                MarbleUITheme.ApplySprite(gearLitImg, MarbleUITheme.InspectorSettingsLit, false);
                gearLitImg.type = Image.Type.Simple;
                gearLitImg.preserveAspect = false;
                var gearCtrl = gearBtnObj.AddComponent<InspectorPocketButtonController>();
                gearCtrl.litOverlayImage = gearLitImg;
                gearCtrl.pressTargetRect = gearLitObj.GetComponent<RectTransform>();
                gearCtrl.isActiveCheck = () => ui.battleSettingsPanel != null && ui.battleSettingsPanel.activeSelf;
                AttachUiHoverSfx(gearBtnObj);
                gearBtn.onClick.AddListener(() =>
                {
                    MonsterCardGame.Audio.SoundManager.Instance?.PlayUiClick();
                    ui.ToggleBattleSettingsModal();
                });

                // Tier 2 Left: Mana Cost number centered dead-center inside the built-in Sapphire-Blue Crystal Gem
                // Measured gem: X=[0.0761..0.1466], Y=[0.7821..0.8530]
                var costTxtObj = new GameObject("MedallionText");
                costTxtObj.transform.SetParent(detailsPanel.transform, false);
                var costTxtRt = costTxtObj.AddComponent<RectTransform>();
                costTxtRt.anchorMin = new Vector2(0.058f, 0.780f);
                costTxtRt.anchorMax = new Vector2(0.166f, 0.856f);
                costTxtRt.offsetMin = Vector2.zero;
                costTxtRt.offsetMax = Vector2.zero;
                ui.detailCostText = costTxtObj.AddComponent<Text>();
                ui.detailCostText.font = GetFont();
                ui.detailCostText.fontStyle = FontStyle.Bold;
                ui.detailCostText.text = "-";
                ui.detailCostText.fontSize = 20;
                ui.detailCostText.color = Color.white;
                ui.detailCostText.alignment = TextAnchor.MiddleCenter;
                ui.detailCostText.resizeTextForBestFit = true;
                ui.detailCostText.resizeTextMinSize = 13;
                ui.detailCostText.resizeTextMaxSize = 22;
                ui.detailCostText.raycastTarget = false;
                AddTextShadow(ui.detailCostText);

                // Tier 2 Right: Card Name strictly centered inside its dedicated chamber right of the blue Mana gem
                var nameObj = new GameObject("DetailName");
                nameObj.transform.SetParent(detailsPanel.transform, false);
                var nameRt = nameObj.AddComponent<RectTransform>();
                nameRt.anchorMin = new Vector2(0.178f, 0.788f);
                nameRt.anchorMax = new Vector2(0.922f, 0.848f);
                nameRt.offsetMin = Vector2.zero;
                nameRt.offsetMax = Vector2.zero;
                ui.detailNameText = nameObj.AddComponent<Text>();
                ui.detailNameText.font = LocalizationManager.GetActiveFont(true);
                ui.detailNameText.fontStyle = LocalizationManager.RecommendedBoldStyle;
                ui.detailNameText.text = "Select a Card";
                ui.detailNameText.fontSize = 18;
                ui.detailNameText.color = new Color(0.96f, 0.97f, 0.99f);
                ui.detailNameText.alignment = TextAnchor.MiddleCenter;
                ui.detailNameText.horizontalOverflow = HorizontalWrapMode.Wrap;
                ui.detailNameText.verticalOverflow = VerticalWrapMode.Truncate;
                ui.detailNameText.resizeTextForBestFit = true;
                ui.detailNameText.resizeTextMinSize = 13;
                ui.detailNameText.resizeTextMaxSize = 21;
                ui.detailNameText.raycastTarget = false;
                AddTextShadow(ui.detailNameText);

                // Strictly NO card art box, NO ATK box, NO DEF box — maximum clean space for card details & effects!
                ui.detailCardArt = null;
                ui.detailAtkText = null;
                ui.detailDefText = null;

                // Tier 3 Top: Centered Card Type / Element / Tribe Meta line strictly inside silver safe-zone
                var metaTxtObj = new GameObject("DetailMeta");
                metaTxtObj.transform.SetParent(detailsPanel.transform, false);
                var metaRt = metaTxtObj.AddComponent<RectTransform>();
                metaRt.anchorMin = new Vector2(0.074f, 0.696f);
                metaRt.anchorMax = new Vector2(0.926f, 0.738f);
                metaRt.offsetMin = Vector2.zero;
                metaRt.offsetMax = Vector2.zero;
                ui.detailMetaText = metaTxtObj.AddComponent<Text>();
                ui.detailMetaText.font = GetFont();
                ui.detailMetaText.fontStyle = FontStyle.Bold;
                ui.detailMetaText.text = "Tap any card";
                ui.detailMetaText.fontSize = 14;
                ui.detailMetaText.color = new Color(0.82f, 0.91f, 0.99f);
                ui.detailMetaText.alignment = TextAnchor.MiddleCenter;
                ui.detailMetaText.horizontalOverflow = HorizontalWrapMode.Wrap;
                ui.detailMetaText.verticalOverflow = VerticalWrapMode.Truncate;
                ui.detailMetaText.resizeTextForBestFit = true;
                ui.detailMetaText.resizeTextMinSize = 11;
                ui.detailMetaText.resizeTextMaxSize = 15;
                ui.detailMetaText.raycastTarget = false;
                AddTextShadow(ui.detailMetaText);

                // Tier 3 Sub-line: Centered Live Status / Playability summary
                var stTxtObj = new GameObject("DetailStatus");
                stTxtObj.transform.SetParent(detailsPanel.transform, false);
                var stRt = stTxtObj.AddComponent<RectTransform>();
                stRt.anchorMin = new Vector2(0.074f, 0.650f);
                stRt.anchorMax = new Vector2(0.926f, 0.692f);
                stRt.offsetMin = Vector2.zero;
                stRt.offsetMax = Vector2.zero;
                ui.detailStatusText = stTxtObj.AddComponent<Text>();
                ui.detailStatusText.font = GetFont();
                ui.detailStatusText.fontStyle = FontStyle.Bold;
                ui.detailStatusText.text = "Ready";
                ui.detailStatusText.fontSize = 13;
                ui.detailStatusText.color = new Color(0.36f, 0.91f, 0.60f);
                ui.detailStatusText.alignment = TextAnchor.MiddleCenter;
                ui.detailStatusText.horizontalOverflow = HorizontalWrapMode.Wrap;
                ui.detailStatusText.verticalOverflow = VerticalWrapMode.Truncate;
                ui.detailStatusText.resizeTextForBestFit = true;
                ui.detailStatusText.resizeTextMinSize = 11;
                ui.detailStatusText.resizeTextMaxSize = 15;
                ui.detailStatusText.raycastTarget = false;
                AddTextShadow(ui.detailStatusText);
                ui.detailStatsText = ui.detailStatusText;

                // Tier 3 Main Chamber: Adaptive dark-marble reading space (Y=0.050..0.640) with Smart Responsive Typography
                var descObj = new GameObject("DetailDesc");
                descObj.transform.SetParent(detailsPanel.transform, false);
                var descRt = descObj.AddComponent<RectTransform>();
                descRt.anchorMin = new Vector2(0.074f, 0.050f);
                descRt.anchorMax = new Vector2(0.926f, 0.640f);
                descRt.offsetMin = Vector2.zero;
                descRt.offsetMax = Vector2.zero;
                ui.detailDescText = descObj.AddComponent<Text>();
                ui.detailDescText.font = GetFont();
                ui.detailDescText.text = "Tap any Monster, Spell, Covenant, Environment, or Spirit to inspect full abilities and effects.";
                ui.detailDescText.fontSize = 18;
                ui.detailDescText.color = new Color(0.93f, 0.95f, 0.97f);
                ui.detailDescText.alignment = TextAnchor.MiddleLeft;
                ui.detailDescText.horizontalOverflow = HorizontalWrapMode.Wrap;
                ui.detailDescText.verticalOverflow = VerticalWrapMode.Truncate;
                ui.detailDescText.resizeTextForBestFit = true;
                ui.detailDescText.resizeTextMinSize = 11;
                ui.detailDescText.resizeTextMaxSize = 23;
                ui.detailDescText.lineSpacing = 1.18f;
                ui.detailDescText.raycastTarget = false;
                AddTextShadow(ui.detailDescText);
            }
            else
            {
            // Dedicated Mobile (20:9) HUD Corner Seals + Hidden-by-Default Tap-to-Inspect Popup (65 — 0% Stretch!)
            // 4.1 Chronicle Log Octagonal Marble Seal (stacked neatly along far-left edge on Mobile to free full board width!)
            var chronicleBtnObj = CreateAnchoredBox(hudRoot, "LeftChronicleIconBtn", new Color(1f, 1f, 1f, 0f),
                isMobInsp ? new Vector2(0.012f, 0.728f) : (useMarbleUI ? new Vector2(0.010f, 0.726f) : new Vector2(0.0155f, 0.7236f)),
                isMobInsp ? new Vector2(0.058f, 0.798f) : (useMarbleUI ? new Vector2(0.068f, 0.788f) : new Vector2(0.1058f, 0.7667f)), true);
            if (useMarbleUI) MarbleUITheme.ApplySprite(chronicleBtnObj.GetComponent<Image>(), MarbleUITheme.SealChronicle, true);
            var chronicleBtn = chronicleBtnObj.AddComponent<Button>();
            chronicleBtn.targetGraphic = chronicleBtnObj.GetComponent<Image>();
            chronicleBtn.onClick.AddListener(() => { ui.ToggleCombatLogDrawer(); });

            // 4.2 Settings Octagonal Marble Seal (uses new 64 Gear Icon!)
            var gearBtnObj = CreateAnchoredBox(hudRoot, "LeftMenuGearIconBtn", new Color(1f, 0.88f, 0.52f, 0.004f),
                isMobInsp ? new Vector2(0.012f, 0.648f) : (useMarbleUI ? new Vector2(0.074f, 0.726f) : new Vector2(0.1162f, 0.7236f)),
                isMobInsp ? new Vector2(0.058f, 0.718f) : (useMarbleUI ? new Vector2(0.132f, 0.788f) : new Vector2(0.2064f, 0.7667f)), true);
            if (useMarbleUI) MarbleUITheme.ApplySprite(gearBtnObj.GetComponent<Image>(), MarbleUITheme.SealSettings, true);
            var gearBtn = gearBtnObj.AddComponent<Button>();
            gearBtn.targetGraphic = gearBtnObj.GetComponent<Image>();
            var gearColors = gearBtn.colors;
            gearColors.normalColor = useMarbleUI ? Color.white : new Color(1f, 1f, 1f, 0.004f);
            gearColors.highlightedColor = useMarbleUI ? new Color(1f, 0.96f, 0.86f, 1f) : new Color(1f, 0.86f, 0.46f, 0.22f);
            gearColors.pressedColor = useMarbleUI ? new Color(0.82f, 0.84f, 0.90f, 1f) : new Color(0.95f, 0.72f, 0.30f, 0.36f);
            gearColors.selectedColor = gearColors.normalColor;
            gearBtn.colors = gearColors;
            AttachUiHoverSfx(gearBtnObj);
            gearBtn.onClick.AddListener(() =>
            {
                MonsterCardGame.Audio.SoundManager.Instance?.PlayUiClick();
                ui.ToggleBattleSettingsModal();
            });

            // 4.3 Mobile Hidden-by-Default Tap-to-Inspect Popup (65 — mob_card_inspect_popup.png 1432x2185, exact 0.6554 aspect!)
            // Placed cleanly on the left side when tapped so ALL battlefield slots remain visible & tappable on the right!
            var mobInspectOverlay = CreateAnchoredBox(hudRoot, "MobileCardInspectOverlay", Color.clear,
                new Vector2(0.012f, 0.045f), new Vector2(0.370f, 0.955f), false);
            var mioImg = mobInspectOverlay.GetComponent<Image>();
            if (mioImg != null) mioImg.raycastTarget = false;
            ui.mobileInspectOverlay = mobInspectOverlay;

            var detailsPanel = new GameObject("CardDetailsInspectorPanel", typeof(RectTransform), typeof(Image), typeof(AspectRatioFitter));
            detailsPanel.transform.SetParent(mobInspectOverlay.transform, false);
            var dpRt = detailsPanel.GetComponent<RectTransform>();
            dpRt.anchorMin = Vector2.zero;
            dpRt.anchorMax = Vector2.one;
            dpRt.offsetMin = Vector2.zero;
            dpRt.offsetMax = Vector2.zero;
            var dpFit = detailsPanel.GetComponent<AspectRatioFitter>();
            dpFit.aspectMode = AspectRatioFitter.AspectMode.FitInParent;
            dpFit.aspectRatio = 1432f / 2185f;
            var dpImg = detailsPanel.GetComponent<Image>();
            dpImg.raycastTarget = true;
            if (useMarbleUI && (MarbleUITheme.ApplySprite(dpImg, MarbleUITheme.MobCardInspectPopup, true) ||
                                MarbleUITheme.ApplySprite(dpImg, MarbleUITheme.PcInspectorPanel, true)))
            {
                dpImg.type = Image.Type.Simple;
                dpImg.preserveAspect = true;
            }
            else
            {
                dpImg.color = new Color(0.04f, 0.05f, 0.08f, 0.96f);
            }
            ui.cardDetailsPanel = detailsPanel;

            // Close (X) Seal Button cleanly perched at the top-right chamfered corner
            var closeInspectObj = new GameObject("MobileInspectCloseBtn", typeof(RectTransform), typeof(Image), typeof(Button));
            closeInspectObj.transform.SetParent(detailsPanel.transform, false);
            var ciRt = closeInspectObj.GetComponent<RectTransform>();
            ciRt.anchorMin = new Vector2(0.95f, 0.96f);
            ciRt.anchorMax = new Vector2(0.95f, 0.96f);
            ciRt.pivot = new Vector2(0.5f, 0.5f);
            ciRt.anchoredPosition = Vector2.zero;
            ciRt.sizeDelta = new Vector2(62f, 62f);
            var ciImg = closeInspectObj.GetComponent<Image>();
            MarbleUITheme.ApplySprite(ciImg, MarbleUITheme.SealClose, true);
            ciImg.preserveAspect = true;
            var ciBtn = closeInspectObj.GetComponent<Button>();
            ciBtn.targetGraphic = ciImg;
            ciBtn.onClick.AddListener(() =>
            {
                MonsterCardGame.Audio.SoundManager.Instance?.PlayUiBack();
                ui.CloseMobileInspectPopup();
            });

            // Sapphire-Blue Diamond Gem Mana Cost (exact measured center on 65: X=[0.066..0.244], Y=[0.834..0.953])
            var costTxtObj = new GameObject("MedallionText");
            costTxtObj.transform.SetParent(detailsPanel.transform, false);
            var costTxtRt = costTxtObj.AddComponent<RectTransform>();
            costTxtRt.anchorMin = new Vector2(0.066f, 0.834f);
            costTxtRt.anchorMax = new Vector2(0.244f, 0.953f);
            costTxtRt.offsetMin = Vector2.zero;
            costTxtRt.offsetMax = Vector2.zero;
            ui.detailCostText = costTxtObj.AddComponent<Text>();
            ui.detailCostText.font = GetFont();
            ui.detailCostText.fontStyle = FontStyle.Bold;
            ui.detailCostText.text = "-";
            ui.detailCostText.fontSize = 34;
            ui.detailCostText.color = Color.white;
            ui.detailCostText.alignment = TextAnchor.MiddleCenter;
            ui.detailCostText.resizeTextForBestFit = true;
            ui.detailCostText.resizeTextMinSize = 20;
            ui.detailCostText.resizeTextMaxSize = 38;
            ui.detailCostText.raycastTarget = false;
            var costSh = ui.detailCostText.gameObject.AddComponent<Shadow>();
            costSh.effectColor = new Color(0f, 0f, 0f, 0.65f);
            costSh.effectDistance = new Vector2(0.8f, -0.8f);

            // Card Name strictly centered inside the upper title bar of 65 (X=[0.245..0.855], Y=[0.848..0.935])
            var nameObj = new GameObject("DetailName");
            nameObj.transform.SetParent(detailsPanel.transform, false);
            var nameRt = nameObj.AddComponent<RectTransform>();
            nameRt.anchorMin = new Vector2(0.245f, 0.848f);
            nameRt.anchorMax = new Vector2(0.855f, 0.935f);
            nameRt.offsetMin = Vector2.zero;
            nameRt.offsetMax = Vector2.zero;
            ui.detailNameText = nameObj.AddComponent<Text>();
            ui.detailNameText.font = LocalizationManager.GetActiveFont(true);
            ui.detailNameText.fontStyle = LocalizationManager.RecommendedBoldStyle;
            ui.detailNameText.text = "Select a Card";
            ui.detailNameText.fontSize = 28;
            ui.detailNameText.color = new Color(0.96f, 0.97f, 0.99f);
            ui.detailNameText.alignment = TextAnchor.MiddleCenter;
            ui.detailNameText.horizontalOverflow = HorizontalWrapMode.Wrap;
            ui.detailNameText.verticalOverflow = VerticalWrapMode.Truncate;
            ui.detailNameText.resizeTextForBestFit = true;
            ui.detailNameText.resizeTextMinSize = 19;
            ui.detailNameText.resizeTextMaxSize = 32;
            ui.detailNameText.raycastTarget = false;
            var nameSh = ui.detailNameText.gameObject.AddComponent<Shadow>();
            nameSh.effectColor = new Color(0f, 0f, 0f, 0.55f);
            nameSh.effectDistance = new Vector2(0.8f, -0.8f);

            ui.detailCardArt = null;
            ui.detailAtkText = null;
            ui.detailDefText = null;

            // Meta line cleanly inside top of big obsidian chamber (Y=[0.742..0.790])
            var metaTxtObj = new GameObject("DetailMeta");
            metaTxtObj.transform.SetParent(detailsPanel.transform, false);
            var metaRt = metaTxtObj.AddComponent<RectTransform>();
            metaRt.anchorMin = new Vector2(0.112f, 0.742f);
            metaRt.anchorMax = new Vector2(0.888f, 0.790f);
            metaRt.offsetMin = Vector2.zero;
            metaRt.offsetMax = Vector2.zero;
            ui.detailMetaText = metaTxtObj.AddComponent<Text>();
            ui.detailMetaText.font = GetFont();
            ui.detailMetaText.fontStyle = FontStyle.Bold;
            ui.detailMetaText.text = "Tap any card";
            ui.detailMetaText.fontSize = 23;
            ui.detailMetaText.color = new Color(0.82f, 0.91f, 0.99f);
            ui.detailMetaText.alignment = TextAnchor.MiddleCenter;
            ui.detailMetaText.horizontalOverflow = HorizontalWrapMode.Wrap;
            ui.detailMetaText.verticalOverflow = VerticalWrapMode.Truncate;
            ui.detailMetaText.resizeTextForBestFit = true;
            ui.detailMetaText.resizeTextMinSize = 16;
            ui.detailMetaText.resizeTextMaxSize = 26;
            ui.detailMetaText.raycastTarget = false;

            // Live Status line (Y=[0.692..0.740])
            var stTxtObj = new GameObject("DetailStatus");
            stTxtObj.transform.SetParent(detailsPanel.transform, false);
            var stRt = stTxtObj.AddComponent<RectTransform>();
            stRt.anchorMin = new Vector2(0.112f, 0.692f);
            stRt.anchorMax = new Vector2(0.888f, 0.740f);
            stRt.offsetMin = Vector2.zero;
            stRt.offsetMax = Vector2.zero;
            ui.detailStatusText = stTxtObj.AddComponent<Text>();
            ui.detailStatusText.font = GetFont();
            ui.detailStatusText.fontStyle = FontStyle.Bold;
            ui.detailStatusText.text = "Ready";
            ui.detailStatusText.fontSize = 22;
            ui.detailStatusText.color = new Color(0.36f, 0.91f, 0.60f);
            ui.detailStatusText.alignment = TextAnchor.MiddleCenter;
            ui.detailStatusText.horizontalOverflow = HorizontalWrapMode.Wrap;
            ui.detailStatusText.verticalOverflow = VerticalWrapMode.Truncate;
            ui.detailStatusText.resizeTextForBestFit = true;
            ui.detailStatusText.resizeTextMinSize = 16;
            ui.detailStatusText.resizeTextMaxSize = 25;
            ui.detailStatusText.raycastTarget = false;
            ui.detailStatsText = ui.detailStatusText;

            // Main large obsidian reading chamber (Y=[0.072..0.680])
            var descObj = new GameObject("DetailDesc");
            descObj.transform.SetParent(detailsPanel.transform, false);
            var descRt = descObj.AddComponent<RectTransform>();
            descRt.anchorMin = new Vector2(0.112f, 0.072f);
            descRt.anchorMax = new Vector2(0.888f, 0.680f);
            descRt.offsetMin = Vector2.zero;
            descRt.offsetMax = Vector2.zero;
            ui.detailDescText = descObj.AddComponent<Text>();
            ui.detailDescText.font = GetFont();
            ui.detailDescText.text = "";
            ui.detailDescText.fontSize = 27;
            ui.detailDescText.color = new Color(0.95f, 0.97f, 0.99f);
            ui.detailDescText.alignment = TextAnchor.UpperLeft;
            ui.detailDescText.horizontalOverflow = HorizontalWrapMode.Wrap;
            ui.detailDescText.verticalOverflow = VerticalWrapMode.Truncate;
            ui.detailDescText.resizeTextForBestFit = true;
            ui.detailDescText.resizeTextMinSize = 17;
            ui.detailDescText.resizeTextMaxSize = 33;
            ui.detailDescText.lineSpacing = 1.18f;
            ui.detailDescText.raycastTarget = false;

            // Start completely hidden on Mobile so the battlefield stays 100% open until player taps a card!
            mobInspectOverlay.SetActive(false);
            }

            // 4.4 Hidden-by-default Battle Chronicle Popup Drawer
            BuildScrollableCombatLog(hudRoot, ui, 0f, 440f);

            // =========================================================================
            // ZONE 5: RIGHT WING (Spirits, Covenants, Environment & End Turn — clean without title ribbons)
            // =========================================================================
            var turnBadgePanel = CreateAnchoredBox(hudRoot, "TopTurnBar", Color.clear,
                new Vector2(0.772f, 0.950f), new Vector2(0.992f, 0.990f), false);

            ui.turnInfoText = CreateText(turnBadgePanel.transform, "TurnInfoText", "", 12,
                new Color(0.95f, 0.96f, 1.0f), TextAnchor.MiddleCenter, Vector2.zero, new Vector2(300, 28));
            ui.turnInfoText.gameObject.SetActive(false);

            ui.endTurnButton = null;
            ui.quitButton = null;

            // Row 1: Enemy Spirit Circle + Enemy Covenant
            BuildSideLeaderSlot(hudRoot, ui, false, 0f, 0f, 0f);
            BuildSideCovenantSlot(hudRoot, ui, false);

            // Row 2: Shared Environment Card Socket
            BuildSharedEnvironmentSlot(hudRoot, ui, 0f, 0f, 0f, 0f);

            // Row 3: Player Spirit Circle + Player Covenant
            BuildSideLeaderSlot(hudRoot, ui, true, 0f, 0f, 0f);
            BuildSideCovenantSlot(hudRoot, ui, true);

            // Row 4: End Turn Marble Eclipse Dial (Draw Card is now unified directly into the clickable Deck Vault!)
            BuildAstralHourglassMedallion(hudRoot, ui);
            if (!MarbleUITheme.IsAvailable)
            {
                BuildAetherDrawButton(hudRoot, ui);
            }

            // 10.5 Top-Level Overlay for Card Flight Animations
            var flightLayerObj = new GameObject("CardFlightLayer");
            flightLayerObj.transform.SetParent(screenRoot.transform, false);
            var flightLayerRect = flightLayerObj.AddComponent<RectTransform>();
            flightLayerRect.anchorMin = Vector2.zero;
            flightLayerRect.anchorMax = Vector2.one;
            flightLayerRect.sizeDelta = Vector2.zero;
            flightLayerRect.anchoredPosition = Vector2.zero;
            ui.cardFlightLayer = flightLayerRect;

            // 10.6 Dedicated Isolated Layer for Transient Battle VFX (Banners, Floating Damage/Status, Dragged Cards)
            // Parented strictly INSIDE ScreenRootContainer so exiting battle leaves ZERO stray UI over Main Menu!
            var transientLayerObj = new GameObject("BattleTransientVfxLayer");
            transientLayerObj.transform.SetParent(screenRoot.transform, false);
            var transientLayerRect = transientLayerObj.AddComponent<RectTransform>();
            transientLayerRect.anchorMin = Vector2.zero;
            transientLayerRect.anchorMax = Vector2.one;
            transientLayerRect.sizeDelta = Vector2.zero;
            transientLayerRect.anchoredPosition = Vector2.zero;
            ui.battleTransientVfxLayer = transientLayerRect;

            // 10.9 In-Battle Quick Settings Modal (Isolated inside ScreenRootContainer, opened via Left Gear Icon or Escape)
            BuildBattleSettingsModal(screenRoot.transform, ui);

            // 11. Epic Game Over Modal (Isolated inside ScreenRootContainer)
            BuildGameOverModal(screenRoot.transform, ui);

            // 11.5 Card QA Simulator Sandbox & AI Coach Replay Overlays
            CardSimulatorManager.AttachToBattleScreen(screenRoot.transform, ui);
            AICoachReplayManager.AttachToBattleScreen(screenRoot.transform, ui);

            // Keep the Battle Arena deactivated until player clicks START GAME
            screenRoot.SetActive(false);

            // 12. Standalone Start Screen & Card Gallery
            CardGalleryUIManager.AttachToCanvas(canvas, turnBadgePanel.transform, screenRoot);
        }

        private static void BuildAstralHourglassMedallion(Transform screenRoot, BattleUIManager ui)
        {
            bool useMarble = MarbleUITheme.IsAvailable;
            bool useUnifiedDial = useMarble && MarbleUITheme.GetSprite(MarbleUITheme.EndTurnUnifiedDial) != null;
            bool isMobile = UILayoutProfile.Current.isMobileLayout;
            var anchor = new GameObject("AstralHourglassMedallion");
            anchor.transform.SetParent(screenRoot, false);
            var anchorRect = anchor.AddComponent<RectTransform>();
            if (useUnifiedDial)
            {
                // Integrated Unified Dial (1024x809 = 1.2658 aspect): Main Crossed-Swords Dial + Carved 30s Timer Groove + Fused Left Round Medallion!
                // Sized slightly wider to the left so the main dial stays dead-on the midline with 0% stretching!
                anchorRect.anchorMin = isMobile ? new Vector2(0.736f, 0.422f) : new Vector2(0.738f, 0.422f);
                anchorRect.anchorMax = isMobile ? new Vector2(0.876f, 0.603f) : new Vector2(0.876f, 0.603f);
            }
            else if (useMarble && isMobile)
            {
                anchorRect.anchorMin = new Vector2(0.766f, 0.420f);
                anchorRect.anchorMax = new Vector2(0.874f, 0.605f);
            }
            else if (useMarble)
            {
                anchorRect.anchorMin = new Vector2(0.766f, 0.420f);
                anchorRect.anchorMax = new Vector2(0.874f, 0.605f);
            }
            else
            {
                anchorRect.anchorMin = new Vector2(0.8010f, 0.0389f);
                anchorRect.anchorMax = new Vector2(0.8706f, 0.1694f);
            }
            anchorRect.offsetMin = Vector2.zero;
            anchorRect.offsetMax = Vector2.zero;

            var scalePivotObj = new GameObject("MedallionScalePivot");
            scalePivotObj.transform.SetParent(anchor.transform, false);
            var scaleRect = scalePivotObj.AddComponent<RectTransform>();
            scaleRect.anchorMin = Vector2.zero;
            scaleRect.anchorMax = Vector2.one;
            scaleRect.offsetMin = Vector2.zero;
            scaleRect.offsetMax = Vector2.zero;

            // Strict 0% stretching on the unified dial (AspectRatioFitter lives on the CHILD scalePivotObj, NEVER on anchor!)
            if (useUnifiedDial)
            {
                var arf = scalePivotObj.AddComponent<AspectRatioFitter>();
                arf.aspectMode = AspectRatioFitter.AspectMode.FitInParent;
                arf.aspectRatio = 1024f / 809f;
            }

            Transform visualParent = useUnifiedDial ? scalePivotObj.transform : anchor.transform;
            var hitImg = visualParent.gameObject.AddComponent<Image>();
            string dialKey = useUnifiedDial ? MarbleUITheme.EndTurnUnifiedDial : MarbleUITheme.EndTurnDial;
            if (!MarbleUITheme.ApplySprite(hitImg, dialKey, true))
            {
                hitImg.sprite = GetCircleSprite();
                hitImg.color = new Color(1f, 1f, 1f, 0.004f);
            }
            hitImg.raycastTarget = true;

            Image haloImg = null;
            Image ringImg = null;
            Image swordSparkImg = null;
            Image shockwaveImg = null;
            Image timerRingImg = null;
            Text roundNumTxt = null;
            RectTransform roundSocketRt = null;
            Text captionTxt = null;
            Image plaqueImg = null;

            if (useMarble)
            {
                // 1. Luminous Painted Circular Backlight Halo BEHIND the Main Crossed-Swords Dial
                var backHaloObj = CreateAnchoredBox(screenRoot, "EndTurnDialUnderglow", new Color(1f, 1f, 1f, 0f),
                    useUnifiedDial ? new Vector2(0.752f, 0.382f) : (anchorRect.anchorMin - new Vector2(0.028f, 0.044f)),
                    useUnifiedDial ? new Vector2(0.896f, 0.642f) : (anchorRect.anchorMax + new Vector2(0.028f, 0.044f)), false);
                backHaloObj.transform.SetSiblingIndex(anchor.transform.GetSiblingIndex());
                haloImg = backHaloObj.GetComponent<Image>();
                MarbleUITheme.ApplySprite(haloImg, MarbleUITheme.EndTurnDialHalo, true);
                haloImg.color = new Color(1f, 1f, 1f, 0f);

                // 2. Expanding Shockwave Ring on Click Clash Burst (behind dial rim)
                var shockObj = CreateAnchoredBox(screenRoot, "EndTurnClashShockwave", new Color(1f, 1f, 1f, 0f),
                    useUnifiedDial ? new Vector2(0.756f, 0.390f) : (anchorRect.anchorMin - new Vector2(0.022f, 0.036f)),
                    useUnifiedDial ? new Vector2(0.892f, 0.634f) : (anchorRect.anchorMax + new Vector2(0.022f, 0.036f)), false);
                shockObj.transform.SetSiblingIndex(anchor.transform.GetSiblingIndex());
                shockwaveImg = shockObj.GetComponent<Image>();
                MarbleUITheme.ApplySprite(shockwaveImg, MarbleUITheme.EndTurnDialHalo, true);
                shockwaveImg.color = new Color(1f, 1f, 1f, 0f);
                shockwaveImg.enabled = false;

                if (useUnifiedDial)
                {
                    // 3. Recessed 30-Second Radial Timer Ring seated pixel-aligned INSIDE the carved circular groove
                    //    (Main dial center = (0.6094, 0.5006); groove radius = 0.3337*H; ring_mean_r = 0.7501 -> box = 0.703W x 0.890H)
                    var timerObj = CreateAnchoredBox(visualParent, "EndTurn30sTimerRing", new Color(0.68f, 0.92f, 1.0f, 0.92f),
                        new Vector2(0.258f, 0.056f), new Vector2(0.961f, 0.946f), false);
                    timerRingImg = timerObj.GetComponent<Image>();
                    if (MarbleUITheme.ApplySprite(timerRingImg, MarbleUITheme.EndTurnTimerRing, true))
                    {
                        timerRingImg.type = Image.Type.Filled;
                        timerRingImg.fillMethod = Image.FillMethod.Radial360;
                        timerRingImg.fillOrigin = (int)Image.Origin360.Top;
                        timerRingImg.fillClockwise = true;
                        timerRingImg.fillAmount = 1f;
                    }
                    timerRingImg.raycastTarget = false;

                    // 4. Left Round Medallion Cap rendered ON TOP of the Timer Ring so the glowing 30s track tucks cleanly BEHIND the left medallion rim!
                    var roundCapObj = CreateAnchoredBox(visualParent, "EndTurnRoundCapOverlay", Color.white,
                        Vector2.zero, Vector2.one, false);
                    var roundCapImg = roundCapObj.GetComponent<Image>();
                    MarbleUITheme.ApplySprite(roundCapImg, MarbleUITheme.EndTurnRoundCap, true);
                    roundCapImg.raycastTarget = false;

                    // 5. Left Circular Obsidian Round Counter Socket (centered at (0.202, 0.500)) — displays Round 1..40+ & Shock Electricity!
                    var roundSocketObj = new GameObject("EndTurnRoundSocket", typeof(RectTransform));
                    roundSocketObj.transform.SetParent(visualParent, false);
                    roundSocketRt = roundSocketObj.GetComponent<RectTransform>();
                    roundSocketRt.anchorMin = new Vector2(0.088f, 0.352f);
                    roundSocketRt.anchorMax = new Vector2(0.316f, 0.648f);
                    roundSocketRt.offsetMin = Vector2.zero;
                    roundSocketRt.offsetMax = Vector2.zero;

                    // Subtle antique-gold inner ember glow behind the carved ancient numeral
                    var rGlowObj = new GameObject("RoundCounterInnerGlow", typeof(RectTransform), typeof(RawImage));
                    rGlowObj.transform.SetParent(roundSocketObj.transform, false);
                    var rGlowRt = rGlowObj.GetComponent<RectTransform>();
                    rGlowRt.anchorMin = new Vector2(0.08f, 0.08f);
                    rGlowRt.anchorMax = new Vector2(0.92f, 0.92f);
                    rGlowRt.offsetMin = Vector2.zero;
                    rGlowRt.offsetMax = Vector2.zero;
                    var rGlowImg = rGlowObj.GetComponent<RawImage>();
                    rGlowImg.texture = Resources.Load<Texture2D>("StatusVFX/vfx_combat_num_bloom");
                    rGlowImg.color = new Color(0.92f, 0.72f, 0.28f, 0.28f);
                    rGlowImg.raycastTarget = false;

                    var rTxtObj = new GameObject("RoundCounterText", typeof(RectTransform));
                    rTxtObj.transform.SetParent(roundSocketObj.transform, false);
                    var rTxtRt = rTxtObj.GetComponent<RectTransform>();
                    rTxtRt.anchorMin = new Vector2(0.04f, 0.04f);
                    rTxtRt.anchorMax = new Vector2(0.96f, 0.96f);
                    rTxtRt.offsetMin = Vector2.zero;
                    rTxtRt.offsetMax = Vector2.zero;
                    roundNumTxt = rTxtObj.AddComponent<Text>();
                    roundNumTxt.font = GetFantasyFont();
                    roundNumTxt.fontStyle = FontStyle.Bold;
                    roundNumTxt.text = "1";
                    roundNumTxt.fontSize = isMobile ? 30 : 28;
                    roundNumTxt.color = new Color(0.98f, 0.87f, 0.58f, 1f);
                    roundNumTxt.alignment = TextAnchor.MiddleCenter;
                    roundNumTxt.resizeTextForBestFit = true;
                    roundNumTxt.resizeTextMinSize = 14;
                    roundNumTxt.resizeTextMaxSize = isMobile ? 36 : 34;
                    roundNumTxt.raycastTarget = false;
                    var rOut = rTxtObj.AddComponent<Outline>();
                    rOut.effectColor = new Color(0.08f, 0.05f, 0.02f, 0.98f);
                    rOut.effectDistance = new Vector2(1.8f, -1.8f);
                    var rShad = rTxtObj.AddComponent<Shadow>();
                    rShad.effectColor = new Color(0f, 0f, 0f, 0.95f);
                    rShad.effectDistance = new Vector2(0f, -2.5f);

                    // 6. Living Golden-White Metallic Clash Spark dead-center on the Crossed Swords (0.6094, 0.5006)
                    var sparkObj = CreateAnchoredBox(visualParent, "EndTurnSwordClashSpark", new Color(1f, 1f, 1f, 0f),
                        new Vector2(0.35f, 0.18f), new Vector2(0.87f, 0.82f), false);
                    swordSparkImg = sparkObj.GetComponent<Image>();
                    MarbleUITheme.ApplySprite(swordSparkImg, MarbleUITheme.EndTurnSwordSpark, true);
                    swordSparkImg.color = new Color(1f, 1f, 1f, 0f);
                }
                else
                {
                    // Legacy single-dial Sword Clash Spark dead-center (0.5, 0.5)
                    var sparkObj = CreateAnchoredBox(anchor.transform, "EndTurnSwordClashSpark", new Color(1f, 1f, 1f, 0f),
                        new Vector2(0.14f, 0.14f), new Vector2(0.86f, 0.86f), false);
                    swordSparkImg = sparkObj.GetComponent<Image>();
                    MarbleUITheme.ApplySprite(swordSparkImg, MarbleUITheme.EndTurnSwordSpark, true);
                    swordSparkImg.color = new Color(1f, 1f, 1f, 0f);
                }
            }
            else
            {
                var haloObj = new GameObject("HourglassAuraHalo");
                haloObj.transform.SetParent(scalePivotObj.transform, false);
                var haloRect = haloObj.AddComponent<RectTransform>();
                haloRect.anchorMin = new Vector2(-0.15f, -0.15f);
                haloRect.anchorMax = new Vector2(1.15f, 1.15f);
                haloRect.offsetMin = Vector2.zero;
                haloRect.offsetMax = Vector2.zero;
                haloImg = haloObj.AddComponent<Image>();
                haloImg.sprite = GetCircularBlueFlareSprite();
                haloImg.color = new Color(1.0f, 0.82f, 0.30f, 0.28f);
                haloImg.raycastTarget = false;

                var ringObj = new GameObject("HourglassRuneRing");
                ringObj.transform.SetParent(scalePivotObj.transform, false);
                var ringRect = ringObj.AddComponent<RectTransform>();
                ringRect.anchorMin = new Vector2(-0.04f, -0.04f);
                ringRect.anchorMax = new Vector2(1.04f, 1.04f);
                ringRect.offsetMin = Vector2.zero;
                ringRect.offsetMax = Vector2.zero;
                ringImg = ringObj.AddComponent<Image>();
                ringImg.sprite = GetSummoningCircleSprite();
                ringImg.color = new Color(1.0f, 0.86f, 0.42f, 0.40f);
                ringImg.raycastTarget = false;

                var plaque = CreateAnchoredBox(anchor.transform, "HourglassNameplate",
                    new Color(0.05f, 0.06f, 0.10f, 0.90f),
                    new Vector2(-0.08f, -0.25f),
                    new Vector2(1.08f, -0.02f), true);
                plaqueImg = plaque.GetComponent<Image>();
                var plaqueOut = plaque.AddComponent<Outline>();
                plaqueOut.effectColor = new Color(0.86f, 0.68f, 0.28f, 0.92f);
                plaqueOut.effectDistance = new Vector2(1.2f, 1.2f);

                var capObj = new GameObject("HourglassCaption");
                capObj.transform.SetParent(plaque.transform, false);
                var capRt = capObj.AddComponent<RectTransform>();
                capRt.anchorMin = Vector2.zero; capRt.anchorMax = Vector2.one; capRt.offsetMin = Vector2.zero; capRt.offsetMax = Vector2.zero;
                captionTxt = capObj.AddComponent<Text>();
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
            }

            var btn = anchor.AddComponent<Button>();
            btn.transition = Selectable.Transition.None;
            btn.navigation = new Navigation { mode = Navigation.Mode.None };
            btn.targetGraphic = hitImg;

            var ctrl = anchor.AddComponent<AstralHourglassControl>();
            ctrl.hourglassButton = btn;
            ctrl.scalePivot = useUnifiedDial ? scaleRect : (useMarble ? anchorRect : scaleRect);
            ctrl.flipPivot = null;
            ctrl.medallionImage = useMarble ? hitImg : null;
            ctrl.outerRuneRing = ringImg;
            ctrl.glowHalo = haloImg;
            ctrl.flareCore = null;
            ctrl.swordSparkImage = swordSparkImg;
            ctrl.clashShockwaveImage = shockwaveImg;
            ctrl.timerRingImage = timerRingImg;
            ctrl.roundCounterText = roundNumTxt;
            ctrl.roundSocketRect = roundSocketRt;
            ctrl.captionText = captionTxt;
            ctrl.captionBgImage = plaqueImg;
            ctrl.BindButton();

            ui.hourglassControl = ctrl;
        }

        private static void BuildAetherDrawButton(Transform screenRoot, BattleUIManager ui)
        {
            bool useMarble = MarbleUITheme.IsAvailable;
            var btnObj = CreateAnchoredBox(screenRoot, "AetherDrawButton", new Color(1f, 1f, 1f, 0.004f),
                useMarble ? new Vector2(0.884f, 0.045f) : new Vector2(0.9075f, 0.0389f),
                useMarble ? new Vector2(0.994f, 0.168f) : new Vector2(0.9771f, 0.1694f), true);
            if (!MarbleUITheme.ApplySprite(btnObj.GetComponent<Image>(), MarbleUITheme.DrawCardButton, true))
            {
                btnObj.GetComponent<Image>().sprite = GetCircleSprite();
            }

            var btn = btnObj.AddComponent<Button>();
            btn.targetGraphic = btnObj.GetComponent<Image>();
            btn.navigation = new Navigation { mode = Navigation.Mode.None };
            btn.onClick.AddListener(() => { GameManager.Instance?.OnPlayerAetherDrawClicked(); });

            Text txt = null;
            // Keep Marble Draw Card Button 100% pure (zero "DRAW" text overlay)
            if (!useMarble)
            {
                var pill = CreateAnchoredBox(btnObj.transform, "AetherDrawLabelPill",
                    new Color(0.05f, 0.10f, 0.16f, 0.90f),
                    new Vector2(-0.08f, -0.25f),
                    new Vector2(1.08f, -0.02f), false);
                var outline = pill.AddComponent<Outline>();
                outline.effectColor = new Color(0.32f, 0.84f, 1.0f, 0.92f);
                outline.effectDistance = new Vector2(1.2f, 1.2f);

                var txtObj = new GameObject("AetherDrawText");
                txtObj.transform.SetParent(pill.transform, false);
                var txtRt = txtObj.AddComponent<RectTransform>();
                txtRt.anchorMin = Vector2.zero; txtRt.anchorMax = Vector2.one; txtRt.offsetMin = Vector2.zero; txtRt.offsetMax = Vector2.zero;
                txt = txtObj.AddComponent<Text>();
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
            }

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
            Font fantasyFont = Resources.Load<Font>("Fonts/Metamorphous-Regular") ?? GetFont();

            // Dedicated 2:3 Left-Wing Battle Chronicle Tablet (41) — opens cleanly in the EXACT same Left-Wing slot as Card Details (40)!
            // Never blocks the battlefield, never touches Enemy HUD (0.822) or Player HUD (0.168).
            var logPanel = CreateAnchoredBox(parent, "CombatLogPanel", Color.white,
                new Vector2(0.008f, 0.180f), new Vector2(0.236f, 0.810f), true);
            var lpImg = logPanel.GetComponent<Image>();
            if (MarbleUITheme.ApplySprite(lpImg, MarbleUITheme.PcChronicleTablet, false))
            {
                lpImg.type = Image.Type.Simple;
                lpImg.preserveAspect = false;
            }
            else
            {
                lpImg.color = new Color(0.05f, 0.06f, 0.09f, 0.96f);
                var logOut = logPanel.AddComponent<Outline>();
                logOut.effectColor = new Color(0.55f, 0.62f, 0.74f, 0.90f);
                logOut.effectDistance = new Vector2(1.8f, 1.8f);
            }

            // Tier 1 Center: Crisp Chronicle title inside the top beveled title strip (X=[0.22..0.78], Y=[0.892..0.946])
            var lhTxtObj = new GameObject("LogHeader");
            lhTxtObj.transform.SetParent(logPanel.transform, false);
            var lhRt = lhTxtObj.AddComponent<RectTransform>();
            lhRt.anchorMin = new Vector2(0.220f, 0.892f);
            lhRt.anchorMax = new Vector2(0.780f, 0.946f);
            lhRt.offsetMin = Vector2.zero;
            lhRt.offsetMax = Vector2.zero;
            var lhTxt = lhTxtObj.AddComponent<Text>();
            lhTxt.font = fantasyFont;
            lhTxt.fontStyle = FontStyle.Normal;
            lhTxt.text = "C H R O N I C L E";
            lhTxt.fontSize = 15;
            lhTxt.color = new Color(0.92f, 0.95f, 1.0f);
            lhTxt.alignment = TextAnchor.MiddleCenter;
            lhTxt.resizeTextForBestFit = true;
            lhTxt.resizeTextMinSize = 11;
            lhTxt.resizeTextMaxSize = 16;
            lhTxt.raycastTarget = false;
            AddTextShadow(lhTxt);

            // Tier 1 Right: Invisible clickable hitbox directly over the sculpted Moon-Silver X button (X=[0.805..0.928], Y=[0.880..0.955])
            var closeBtnObj = CreateAnchoredBox(logPanel.transform, "CloseLogBtn", new Color(1f, 1f, 1f, 0.004f),
                new Vector2(0.805f, 0.880f), new Vector2(0.928f, 0.955f), true);
            var closeBtn = closeBtnObj.AddComponent<Button>();
            closeBtn.targetGraphic = closeBtnObj.GetComponent<Image>();
            var cbCols = closeBtn.colors;
            cbCols.normalColor = new Color(1f, 1f, 1f, 0.004f);
            cbCols.highlightedColor = new Color(0.92f, 0.96f, 1f, 0.16f);
            cbCols.pressedColor = new Color(0.80f, 0.88f, 1f, 0.28f);
            cbCols.selectedColor = cbCols.normalColor;
            closeBtn.colors = cbCols;
            AttachUiHoverSfx(closeBtnObj);
            closeBtn.onClick.AddListener(() =>
            {
                MonsterCardGame.Audio.SoundManager.Instance?.PlayUiClick();
                ui.ToggleCombatLogDrawer();
            });

            // Tier 2: Clean scrollable event log chamber strictly inside the veined black-marble frame (X=[0.068..0.932], Y=[0.042..0.845])
            var scrollObj = new GameObject("LogScrollView");
            scrollObj.transform.SetParent(logPanel.transform, false);
            var scrollRt = scrollObj.AddComponent<RectTransform>();
            scrollRt.anchorMin = new Vector2(0.068f, 0.042f);
            scrollRt.anchorMax = new Vector2(0.932f, 0.845f);
            scrollRt.offsetMin = Vector2.zero;
            scrollRt.offsetMax = Vector2.zero;

            var scrollRect = scrollObj.AddComponent<ScrollRect>();
            scrollRect.horizontal = false;
            scrollRect.vertical = true;
            scrollRect.movementType = ScrollRect.MovementType.Clamped;
            scrollRect.scrollSensitivity = 32f;
            scrollRect.inertia = true;
            scrollRect.decelerationRate = 0.135f;

            var viewportObj = new GameObject("Viewport");
            viewportObj.transform.SetParent(scrollObj.transform, false);
            var vpRt = viewportObj.AddComponent<RectTransform>();
            vpRt.anchorMin = Vector2.zero;
            vpRt.anchorMax = Vector2.one;
            vpRt.offsetMin = Vector2.zero;
            vpRt.offsetMax = new Vector2(-10f, 0f);
            var vpImg = viewportObj.AddComponent<Image>();
            vpImg.color = Color.clear;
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
            vlg.spacing = 5f;
            vlg.childAlignment = TextAnchor.UpperLeft;
            vlg.childControlWidth = true;
            vlg.childControlHeight = true;
            vlg.childForceExpandWidth = true;
            vlg.childForceExpandHeight = false;

            var csf = contentObj.AddComponent<ContentSizeFitter>();
            csf.horizontalFit = ContentSizeFitter.FitMode.Unconstrained;
            csf.verticalFit = ContentSizeFitter.FitMode.PreferredSize;
            scrollRect.content = contentRt;

            // Slim Matte Moon-Silver Scrollbar cleanly bounded inside LogScrollView
            var sbObj = new GameObject("LogScrollbarVertical");
            sbObj.transform.SetParent(scrollObj.transform, false);
            var sbRt = sbObj.AddComponent<RectTransform>();
            sbRt.anchorMin = new Vector2(1f, 0f);
            sbRt.anchorMax = new Vector2(1f, 1f);
            sbRt.pivot = new Vector2(1f, 0.5f);
            sbRt.offsetMin = new Vector2(-6f, 0f);
            sbRt.offsetMax = Vector2.zero;
            var sbTrack = sbObj.AddComponent<Image>();
            sbTrack.color = new Color(0.10f, 0.12f, 0.16f, 0.45f);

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
            hImg.color = new Color(0.68f, 0.75f, 0.85f, 0.78f);

            var sb = sbObj.AddComponent<Scrollbar>();
            sb.direction = Scrollbar.Direction.BottomToTop;
            sb.targetGraphic = hImg;
            sb.handleRect = hRt;
            scrollRect.verticalScrollbar = sb;
            scrollRect.verticalScrollbarVisibility = ScrollRect.ScrollbarVisibility.AutoHideAndExpandViewport;

            ui.combatLogScrollRect = scrollRect;
            ui.combatLogContent = contentRt;
            ui.combatLogScrollbar = sb;
            ui.combatLogText = null;
            ui.combatLogPanelObj = logPanel;
            logPanel.SetActive(false); // Closed by default so Card Details (40) stays visible!
        }

        private static void BuildSideLeaderSlot(Transform parent, BattleUIManager ui, bool isPlayerSide, float centerX, float centerY, float height)
        {
            string panelName = isPlayerSide ? "PlayerLeaderSlotPanel" : "EnemyLeaderSlotPanel";
            string cardBtnName = isPlayerSide ? "PlayerLeaderCardSlot" : "EnemyLeaderCardSlot";

            // Symmetrical Right-Wing Spirit Amulet sockets mirrored +/-0.190 around exact battlefield midline (Y_mid = 0.5125)
            // Player raised +0.025 (0.225..0.420) cleanly above taller Hand Tray; Enemy lowered -0.025 (0.605..0.800) identically!
            bool useMarble = MarbleUITheme.IsAvailable;
            bool isMobileLeader = UILayoutProfile.Current.isMobileLayout;
            Vector2 aMin = (useMarble && isMobileLeader)
                ? (isPlayerSide ? new Vector2(0.776f, 0.286f) : new Vector2(0.776f, 0.608f))
                : (useMarble
                    ? (isPlayerSide ? new Vector2(0.782f, 0.225f) : new Vector2(0.782f, 0.605f))
                    : (isPlayerSide ? new Vector2(0.7910f, 0.2215f) : new Vector2(0.7910f, 0.7646f)));
            Vector2 aMax = (useMarble && isMobileLeader)
                ? (isPlayerSide ? new Vector2(0.878f, 0.416f) : new Vector2(0.878f, 0.738f))
                : (useMarble
                    ? (isPlayerSide ? new Vector2(0.890f, 0.420f) : new Vector2(0.890f, 0.800f))
                    : (isPlayerSide ? new Vector2(0.8805f, 0.3896f) : new Vector2(0.8805f, 0.9326f)));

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
            if (useMarble)
            {
                var sqFit = circleAnchor.AddComponent<AspectRatioFitter>();
                sqFit.aspectMode = AspectRatioFitter.AspectMode.FitInParent;
                sqFit.aspectRatio = 1.0f;
            }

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

            Image dormantRuneImg = null;
            Image activeHaloOuterImg = null;

            // Single unified multi-color silky misty underglow behind the marble socket (awakens on Commander Spirit summon)
            if (useMarble)
            {
                var haloOuterObj = CreateAnchoredBox(cardObj.transform, "SpiritActiveHaloOuter", new Color(1f, 1f, 1f, 0f),
                    new Vector2(-0.38f, -0.38f), new Vector2(1.38f, 1.38f), false);
                activeHaloOuterImg = haloOuterObj.GetComponent<Image>();
                MarbleUITheme.ApplySprite(activeHaloOuterImg, MarbleUITheme.SpiritActiveHalo, true);
                activeHaloOuterImg.color = new Color(1f, 1f, 1f, 0f);
                activeHaloOuterImg.enabled = false;
            }

            Transform artParent = cardObj.transform;
            if (useMarble)
            {
                // Exact flush circular mask tucked 0.7% behind the 74.1% hollow opening [0.1291..0.8703]
                // so the Leader medallion welds cleanly into SpiritAmuletSocketFrame with zero dark gap!
                var artMaskObj = CreateAnchoredBox(cardObj.transform, "LeaderArtCircleMask", Color.white,
                    new Vector2(0.122f, 0.122f), new Vector2(0.878f, 0.878f), false);
                artMaskObj.GetComponent<Image>().sprite = GetCircleSprite();
                var maskComp = artMaskObj.AddComponent<Mask>();
                maskComp.showMaskGraphic = false;
                artParent = artMaskObj.transform;

                // Dormant carved black-marble arcane rune seal filling the empty socket cleanly
                var dormantObj = CreateAnchoredBox(artParent, "SpiritDormantRuneSeal", Color.white,
                    Vector2.zero, Vector2.one, false);
                dormantRuneImg = dormantObj.GetComponent<Image>();
                MarbleUITheme.ApplySprite(dormantRuneImg, MarbleUITheme.SpiritSocketDormantSeal, true);
                dormantRuneImg.color = new Color(0.92f, 0.94f, 0.98f, 1f);
            }

            var artObj = new GameObject("LeaderCardArt");
            artObj.transform.SetParent(artParent, false);
            var artRt = artObj.AddComponent<RectTransform>();
            // Expand 4.2% beyond the circular mask (with preserveAspect=true -> 0% stretch) so the outer
            // dark bevel of the medallion tucks cleanly behind the silver socket rim with zero gap!
            artRt.anchorMin = useMarble ? new Vector2(-0.042f, -0.042f) : new Vector2(0.01f, 0.01f);
            artRt.anchorMax = useMarble ? new Vector2(1.042f, 1.042f) : new Vector2(0.99f, 0.99f);
            artRt.offsetMin = Vector2.zero;
            artRt.offsetMax = Vector2.zero;
            var artImg = artObj.AddComponent<Image>();
            artImg.preserveAspect = true;
            artImg.raycastTarget = false;
            artObj.SetActive(false);

            // Polished Black Marble & Moon-Silver Circular Spirit Amulet Socket ON TOP (welds cleanly over both Top & Bottom Spirits!)
            if (useMarble)
            {
                var socketObj = CreateAnchoredBox(cardObj.transform, "SpiritAmuletSocketFrame", Color.white,
                    Vector2.zero, Vector2.one, false);
                MarbleUITheme.ApplySprite(socketObj.GetComponent<Image>(), MarbleUITheme.SpiritAmuletSocket, true);
            }

            var spiritCtrl = panel.AddComponent<CommanderSpiritSlotController>();
            spiritCtrl.isPlayerSide = isPlayerSide;
            spiritCtrl.slotButton = cardBtn;
            spiritCtrl.circleRoot = circleAnchorRt;
            spiritCtrl.dormantRuneSeal = dormantRuneImg;
            spiritCtrl.activeHaloOuter = activeHaloOuterImg;
            spiritCtrl.activeHaloInner = null;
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
            bool useRunicStone = UILayoutProfile.Current.useRunicCovenantStone;

            // PC: larger pc_active_covenant_frame (3:4) | Mobile: mob_covenant_runic_stone (1:1 compact octagon)
            // Far-Right Covenants pushed to Top-Right (Enemy: 0.755..0.960) & Bottom-Right (Player: 0.065..0.270)
            // Breaks the rigid 3-row grid and opens generous showcase room for the larger center Environment card!
            Vector2 aMin = useRunicStone
                ? (isPlayerSide ? new Vector2(0.902f, 0.220f) : new Vector2(0.902f, 0.765f))
                : (isPlayerSide ? new Vector2(0.902f, 0.065f) : new Vector2(0.902f, 0.755f));
            Vector2 aMax = useRunicStone
                ? (isPlayerSide ? new Vector2(0.992f, 0.375f) : new Vector2(0.992f, 0.920f))
                : (isPlayerSide ? new Vector2(0.988f, 0.270f) : new Vector2(0.988f, 0.960f));

            var slotObj = CreateAnchoredBox(parent, panelName, Color.white, aMin, aMax, true);
            var slotImg = slotObj.GetComponent<Image>();
            string socketSpriteKey = useRunicStone ? MarbleUITheme.MobCovenantStoneFrame : MarbleUITheme.CovenantSocketRunic;
            if (MarbleUITheme.ApplySprite(slotImg, socketSpriteKey, useRunicStone))
            {
                slotImg.type = Image.Type.Simple;
                slotImg.preserveAspect = useRunicStone;
            }
            else
            {
                slotImg.sprite = null;
                slotImg.color = Color.clear;
            }
            var btn = slotObj.AddComponent<Button>();
            btn.targetGraphic = slotImg;

            // Active Covenant visual:
            // - Mobile (useRunicStone): 1:1 intaglio carved stone inlay nestled flush inside frame 67 (0% stretch, zero chains!)
            // - PC: octagonal full Covenant card welded inside CovenantSocketRunic
            var artObj = new GameObject("CovenantCardArt");
            artObj.transform.SetParent(slotObj.transform, false);
            var artRt = artObj.AddComponent<RectTransform>();
            if (useRunicStone)
            {
                artRt.anchorMin = new Vector2(0.105f, 0.105f);
                artRt.anchorMax = new Vector2(0.895f, 0.895f);
            }
            else
            {
                artRt.anchorMin = new Vector2(-0.018f, 0.020f);
                artRt.anchorMax = new Vector2(1.015f, 0.980f);
            }
            artRt.offsetMin = Vector2.zero;
            artRt.offsetMax = Vector2.zero;
            var artImg = artObj.AddComponent<Image>();
            artImg.preserveAspect = useRunicStone;
            artImg.raycastTarget = false;
            artObj.SetActive(false);

            if (useRunicStone)
            {
                // Mobile uses clean runic stone inlays with ZERO forged chains / padlocks!
                if (isPlayerSide)
                {
                    ui.playerCovenantSlotButton = btn;
                    ui.playerCovenantCardArt = artImg;
                    ui.playerCovenantVfx = null;
                }
                else
                {
                    ui.enemyCovenantSlotButton = btn;
                    ui.enemyCovenantCardArt = artImg;
                    ui.enemyCovenantVfx = null;
                }
                return;
            }

            // Crisscrossing Forged-Iron Chains (+22° & -22°) + Center Padlock & Exact Split Halves for Octagonal Covenant!
            Image MakeChainImg(string objName, float rotZ, bool isRightOrigin, float fillAmt)
            {
                var go = CreateAnchoredBox(slotObj.transform, objName, Color.white,
                    new Vector2(-0.08f, 0.42f), new Vector2(1.08f, 0.58f), false);
                var rt = go.GetComponent<RectTransform>();
                rt.localRotation = Quaternion.Euler(0f, 0f, rotZ);
                var img = go.GetComponent<Image>();
                MarbleUITheme.ApplySprite(img, MarbleUITheme.CovenantChainStrand, false);
                img.type = Image.Type.Filled;
                img.fillMethod = Image.FillMethod.Horizontal;
                img.fillOrigin = isRightOrigin ? (int)Image.OriginHorizontal.Right : (int)Image.OriginHorizontal.Left;
                img.fillAmount = fillAmt;
                img.preserveAspect = false;
                img.raycastTarget = false;
                go.SetActive(false);
                return img;
            }

            Image MakePadlockImg(string objName, string spriteKey)
            {
                var go = CreateAnchoredBox(slotObj.transform, objName, Color.white,
                    new Vector2(0.28f, 0.34f), new Vector2(0.72f, 0.66f), false);
                var img = go.GetComponent<Image>();
                MarbleUITheme.ApplySprite(img, spriteKey, true);
                img.preserveAspect = true;
                img.raycastTarget = false;
                go.SetActive(false);
                return img;
            }

            var c1Full  = MakeChainImg("CovenantChain1Full",   22f, false, 0f);
            var c2Full  = MakeChainImg("CovenantChain2Full",  -22f, true,  0f);
            var c1Left  = MakeChainImg("CovenantChain1Left",   22f, false, 0.5f);
            var c1Right = MakeChainImg("CovenantChain1Right",  22f, true,  0.5f);
            var c2Left  = MakeChainImg("CovenantChain2Left",  -22f, false, 0.5f);
            var c2Right = MakeChainImg("CovenantChain2Right", -22f, true,  0.5f);

            var padIntact = MakePadlockImg("CovenantPadlockIntact", MarbleUITheme.CovenantCenterPadlock);
            var padLeft   = MakePadlockImg("CovenantPadlockLeft",   MarbleUITheme.CovenantPadlockLeft);
            var padRight  = MakePadlockImg("CovenantPadlockRight",  MarbleUITheme.CovenantPadlockRight);

            var lockSparkObj = CreateAnchoredBox(slotObj.transform, "CovenantLockSpark", new Color(1f, 0.88f, 0.52f, 0f),
                new Vector2(0.14f, 0.24f), new Vector2(0.86f, 0.76f), false);
            var lockSparkImg = lockSparkObj.GetComponent<Image>();
            MarbleUITheme.ApplySprite(lockSparkImg, MarbleUITheme.EndTurnSwordSpark, true);
            lockSparkImg.raycastTarget = false;
            lockSparkObj.SetActive(false);

            var covVfx = slotObj.AddComponent<CovenantSlotVFXController>();
            covVfx.chain1Full = c1Full;
            covVfx.chain2Full = c2Full;
            covVfx.chain1LeftHalf = c1Left;
            covVfx.chain1RightHalf = c1Right;
            covVfx.chain2LeftHalf = c2Left;
            covVfx.chain2RightHalf = c2Right;
            covVfx.padlockIntact = padIntact;
            covVfx.padlockLeftHalf = padLeft;
            covVfx.padlockRightHalf = padRight;
            covVfx.lockSparkImage = lockSparkImg;

            if (isPlayerSide)
            {
                ui.playerCovenantSlotButton = btn;
                ui.playerCovenantCardArt = artImg;
                ui.playerCovenantVfx = covVfx;
            }
            else
            {
                ui.enemyCovenantSlotButton = btn;
                ui.enemyCovenantCardArt = artImg;
                ui.enemyCovenantVfx = covVfx;
            }
        }

        private static void BuildSharedEnvironmentSlot(Transform parent, BattleUIManager ui, float centerX, float centerY, float width, float height)
        {
            // Larger Shared Environment Card socket (Right Wing Center — fills gap cleanly!)
            var envAltar = new GameObject("SharedEnvSlotPanel");
            envAltar.transform.SetParent(parent, false);
            var envAltarRt = envAltar.AddComponent<RectTransform>();
            bool useMarbleEnv = MarbleUITheme.IsAvailable;
            // Shared Environment Socket matched to EXACT 0.741 native aspect ratio (217x293 on 1920x1080 -> ZERO vertical stretching!)
            Vector2 envMin = useMarbleEnv ? new Vector2(0.881f, 0.377f) : new Vector2(0.8442f, 0.4806f);
            Vector2 envMax = useMarbleEnv ? new Vector2(0.994f, 0.648f) : new Vector2(0.9338f, 0.7056f);

            envAltarRt.anchorMin = envMin;
            envAltarRt.anchorMax = envMax;

            // Living compact 4-edge rectangular elemental flames emerging evenly around the Environment card frame!
            var envFireObj = new GameObject("SharedEnvFrameFireVFX");
            envFireObj.transform.SetParent(envAltar.transform, false);
            var envFireRt = envFireObj.AddComponent<RectTransform>();
            envFireRt.anchorMin = Vector2.zero;
            envFireRt.anchorMax = Vector2.one;
            envFireRt.offsetMin = Vector2.zero;
            envFireRt.offsetMax = Vector2.zero;
            var envFireVfx = envFireObj.AddComponent<MonsterCardGame.UI.VFX.CardStatusParticleVFX>();
            envFireVfx.Configure(MonsterCardGame.UI.VFX.CardStatusParticleVFX.EffectKind.EnvFrameFire);
            envFireObj.SetActive(false);

            var envVfxCtrl = envAltar.AddComponent<EnvironmentSlotVFXController>();
            envVfxCtrl.frameFireVfx = envFireVfx;
            ui.envSlotVfxController = envVfxCtrl;
            envAltarRt.offsetMin = Vector2.zero;
            envAltarRt.offsetMax = Vector2.zero;
            ui.envAltarPanel = envAltar;

            ui.testCycleEnvButton = null;
            ui.testCycleLevelButton = null;

            var envCardObj = CreateAnchoredBox(envAltar.transform, "SharedEnvCardSlot", Color.white,
                Vector2.zero, Vector2.one, true);
            var envSlotImg = envCardObj.GetComponent<Image>();
            if (MarbleUITheme.ApplySprite(envSlotImg, MarbleUITheme.EnvSocketRunic, false))
            {
                envSlotImg.type = Image.Type.Simple;
                envSlotImg.preserveAspect = false;
            }
            else
            {
                envSlotImg.sprite = null;
                envSlotImg.color = Color.clear;
            }
            var envSlotBtn = envCardObj.AddComponent<Button>();
            envSlotBtn.targetGraphic = envSlotImg;
            ui.envSlotButton = envSlotBtn;

            // Environment card sits cradled INSIDE the dark recessed black-marble inner lip with exact 0.750 native card proportion!
            var artObj = new GameObject("SharedEnvCardArt");
            artObj.transform.SetParent(envCardObj.transform, false);
            var artRt = artObj.AddComponent<RectTransform>();
            artRt.anchorMin = new Vector2(0.082f, 0.068f);
            artRt.anchorMax = new Vector2(0.918f, 0.932f);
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
            // In Marble UI, Environment cards are frameless inside the sculpted silver bezel (43)!
            ui.envCardFrameImage = useMarbleEnv ? null : frameImg;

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

        private static void BuildBattleSettingsModal(Transform canvas, BattleUIManager ui)
        {
            var overlay = CreatePanel(canvas, "BattleSettingsModalOverlay", new Color(0.01f, 0.02f, 0.05f, 0.82f),
                Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero);

            // Backdrop blocks battlefield clicks while Settings is open (ONLY closes via SAVE / CANCEL / RESUME!)
            overlay.GetComponent<Image>().raycastTarget = true;

            // Wide Marble Settings Modal matched to ui_modal_window.png's native ~2:1 proportions (ZERO squashing, ZERO procedural boxes/lines!)
            Vector2 modalSize = new Vector2(1040f, 560f);
            var modalBox = CreateOrnatePanel(overlay.transform, "BattleSettingsModalBox", new Color(0.035f, 0.045f, 0.075f, 0.98f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, modalSize);
            var modalImg = modalBox.GetComponent<Image>();
            bool hasMarbleModal = MarbleUITheme.ApplySprite(modalImg, MarbleUITheme.ModalWindow, false);
            if (hasMarbleModal)
            {
                modalImg.type = Image.Type.Simple;
                modalImg.preserveAspect = false;
            }
            var modalOutline = modalBox.GetComponent<Outline>() ?? modalBox.AddComponent<Outline>();
            modalOutline.effectColor = hasMarbleModal ? Color.clear : new Color(0.86f, 0.70f, 0.36f, 0.88f);
            modalOutline.effectDistance = new Vector2(2.5f, 2.5f);

            // Title Header positioned cleanly below the top-center crest inside the marble header band
            var titleTxt = CreateText(modalBox.transform, "TitleText", "BATTLE SETTINGS", 22,
                new Color(0.94f, 0.96f, 1.0f), TextAnchor.MiddleCenter, new Vector2(0f, 180f), new Vector2(560f, 34f));
            titleTxt.font = GetFantasyFont();
            titleTxt.fontStyle = FontStyle.Normal;
            titleTxt.raycastTarget = false;
            AddTextShadow(titleTxt);

            // Transparent layout container (ZERO procedural black box, ZERO gold outline, ZERO divider line!)
            var controlsCard = CreatePanel(modalBox.transform, "AudioControlsCard", Color.clear,
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(-215f, -14f), new Vector2(460f, 300f));
            controlsCard.GetComponent<Image>().raycastTarget = false;

            var sm = Application.isPlaying ? MonsterCardGame.Audio.SoundManager.Instance : null;
            float initSfx = sm != null ? sm.sfxVolume : 0.88f;
            float initAmb = sm != null ? sm.ambientVolume : 0.75f;

            // Left Column Row 1: Sound Effects Volume + Mute Plaque
            var sfxLbl = CreateText(controlsCard.transform, "SfxLabel", "SOUND EFFECTS", 14,
                new Color(0.88f, 0.92f, 0.98f), TextAnchor.MiddleLeft, new Vector2(-80f, 108f), new Vector2(260f, 24f));
            sfxLbl.font = GetFantasyFont();
            sfxLbl.fontStyle = FontStyle.Normal;
            sfxLbl.raycastTarget = false;
            AddTextShadow(sfxLbl);

            ui.settingsSfxPercentText = CreateText(controlsCard.transform, "SfxPercentText", $"{Mathf.RoundToInt(initSfx * 100f)}%", 14,
                new Color(0.92f, 0.96f, 1.0f), TextAnchor.MiddleRight, new Vector2(60f, 108f), new Vector2(100f, 24f));
            ui.settingsSfxPercentText.raycastTarget = false;
            AddTextShadow(ui.settingsSfxPercentText);

            ui.settingsSfxSlider = CreateOrnateVolumeSlider(controlsCard.transform, "SfxVolumeSlider",
                new Vector2(-56f, 70f), new Vector2(310f, 34f), initSfx,
                val =>
                {
                    MonsterCardGame.Audio.SoundManager.Instance?.SetSfxVolume(val);
                    ui.RefreshBattleSettingsUI();
                });

            var sfxMuteBtn = CreateMenuPlaqueButton(controlsCard.transform, "BtnSfxMuteToggle", "ON",
                new Vector2(162f, 70f), new Vector2(136f, 34f), 13, false,
                () =>
                {
                    MonsterCardGame.Audio.SoundManager.Instance?.ToggleSfxMute();
                    ui.RefreshBattleSettingsUI();
                });
            ui.settingsSfxMuteText = sfxMuteBtn.GetComponentInChildren<Text>();

            // Left Column Row 2: Arena Ambience Volume + Mute Plaque
            var ambLbl = CreateText(controlsCard.transform, "AmbienceLabel", "ARENA AMBIENCE", 14,
                new Color(0.88f, 0.92f, 0.98f), TextAnchor.MiddleLeft, new Vector2(-80f, 12f), new Vector2(260f, 24f));
            ambLbl.font = GetFantasyFont();
            ambLbl.fontStyle = FontStyle.Normal;
            ambLbl.raycastTarget = false;
            AddTextShadow(ambLbl);

            ui.settingsAmbPercentText = CreateText(controlsCard.transform, "AmbPercentText", $"{Mathf.RoundToInt(initAmb * 100f)}%", 14,
                new Color(0.92f, 0.96f, 1.0f), TextAnchor.MiddleRight, new Vector2(60f, 12f), new Vector2(100f, 24f));
            ui.settingsAmbPercentText.raycastTarget = false;
            AddTextShadow(ui.settingsAmbPercentText);

            ui.settingsAmbSlider = CreateOrnateVolumeSlider(controlsCard.transform, "AmbVolumeSlider",
                new Vector2(-56f, -26f), new Vector2(310f, 34f), initAmb,
                val =>
                {
                    MonsterCardGame.Audio.SoundManager.Instance?.SetAmbientVolume(val);
                    ui.RefreshBattleSettingsUI();
                });

            var ambMuteBtn = CreateMenuPlaqueButton(controlsCard.transform, "BtnAmbMuteToggle", "ON",
                new Vector2(162f, -26f), new Vector2(136f, 34f), 13, false,
                () =>
                {
                    MonsterCardGame.Audio.SoundManager.Instance?.ToggleAmbientMute();
                    ui.RefreshBattleSettingsUI();
                });
            ui.settingsAmbMuteText = ambMuteBtn.GetComponentInChildren<Text>();

            // Left Column Row 3: Display Mode Toggle (Exact 8.19:1 Slim Marble Plaque)
            var fsBtn = CreateMenuPlaqueButton(controlsCard.transform, "BtnSettingsDisplayMode",
                Screen.fullScreen ? "DISPLAY: FULLSCREEN" : "DISPLAY: WINDOWED",
                new Vector2(0f, -104f), new Vector2(360f, 44f), 15, false,
                () =>
                {
                    ui.ToggleFullScreen();
                    ui.RefreshBattleSettingsUI();
                });
            ui.settingsFullscreenText = fsBtn.GetComponentInChildren<Text>();

            // Right Column: Action Buttons — Exact Native Aspect Marble Plaques (0% stretch!)
            CreateMenuPlaqueButton(modalBox.transform, "BtnResumeBattle", "RESUME BATTLE",
                new Vector2(236f, 76f), new Vector2(285f, 56f), 19, true,
                () => ui.CloseBattleSettingsModal());

            CreateMenuPlaqueButton(modalBox.transform, "BtnRestartMatch", "RESTART MATCH",
                new Vector2(236f, 10f), new Vector2(344f, 42f), 16, false,
                () => ui.OnRestartFromSettings());

            CreateMenuPlaqueButton(modalBox.transform, "BtnReturnMainMenu", "MAIN MENU",
                new Vector2(236f, -52f), new Vector2(344f, 42f), 16, false,
                () => ui.OnReturnToMainMenuClicked(), playBackSfx: true);

            CreateMenuPlaqueButton(modalBox.transform, "BtnSettingsQuitApp", "QUIT GAME",
                new Vector2(236f, -114f), new Vector2(344f, 42f), 15, false,
                () => ui.OnQuitClicked(), isDanger: true, playBackSfx: true);

            // Explicit SAVE & CANCEL buttons at bottom-center (exact 5.09:1 Hero & 4.21:1 Normal aspects!)
            CreateMenuPlaqueButton(modalBox.transform, "BtnSettingsSave", "SAVE",
                new Vector2(-125f, -196f), new Vector2(224f, 44f), 16, true,
                () => ui.SaveAndCloseBattleSettingsModal());

            CreateMenuPlaqueButton(modalBox.transform, "BtnSettingsCancel", "CANCEL",
                new Vector2(125f, -196f), new Vector2(186f, 44f), 16, false,
                () => ui.CancelAndCloseBattleSettingsModal(), playBackSfx: true);

            overlay.SetActive(false);
            ui.battleSettingsPanel = overlay;
            ui.battleSettingsModalBox = modalBox.transform;
        }

        private static void BuildGameOverModal(Transform canvas, BattleUIManager ui)
        {
            var overlay = CreatePanel(canvas, "GameOverModalOverlay", new Color(0.01f, 0.015f, 0.03f, 0.86f),
                Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero);
            var overlayCg = overlay.AddComponent<CanvasGroup>();
            overlayCg.alpha = 0f;
            overlayCg.interactable = false;
            overlayCg.blocksRaycasts = false;

            // Dedicated Victory/Defeat Modal Container (exact native 1.4056 aspect of ui_result_modal_frame.png -> 984x700)
            var modalBox = CreatePanel(overlay.transform, "ModalBox", Color.clear,
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(984f, 700f));
            modalBox.GetComponent<Image>().raycastTarget = false;

            // LAYER 1 (BEHIND FRAME): Victory / Defeat Painting tucked slightly behind the hollow chamfered silver window
            // Hollow window measured: X=[0.0701..0.9293], Y=[0.5004..0.9022] -> tuck ~1.2% behind bevel so all 4 chamfered corners mask 100% flush!
            var heroContainer = CreateAnchoredBox(modalBox.transform, "HeroArtContainer", Color.clear,
                new Vector2(0.058f, 0.488f), new Vector2(0.942f, 0.916f), false);
            heroContainer.AddComponent<RectMask2D>();
            heroContainer.GetComponent<Image>().raycastTarget = false;

            var artGo = new GameObject("HeroArtImage", typeof(RectTransform), typeof(RawImage), typeof(AspectRatioFitter));
            artGo.transform.SetParent(heroContainer.transform, false);
            var artRt = artGo.GetComponent<RectTransform>();
            artRt.anchorMin = Vector2.zero;
            artRt.anchorMax = Vector2.one;
            artRt.offsetMin = Vector2.zero;
            artRt.offsetMax = Vector2.zero;
            var artFitter = artGo.GetComponent<AspectRatioFitter>();
            artFitter.aspectMode = AspectRatioFitter.AspectMode.EnvelopeParent;
            artFitter.aspectRatio = 21f / 9f;
            var artRaw = artGo.GetComponent<RawImage>();
            artRaw.color = Color.white;
            artRaw.raycastTarget = false;
            var defaultVictoryTex = MarbleUITheme.GetTexture(MarbleUITheme.VictoryBgWide) ?? Resources.Load<Texture2D>("UI/victory_art");
            if (defaultVictoryTex != null) artRaw.texture = defaultVictoryTex;
            ui.gameOverHeroArtImage = artRaw;

            // Heraldic Black Marble & Moon-Silver Victory/Defeat Crest centered cleanly inside the hollow picture window
            var crestBadgeObj = new GameObject("GameOverCrestBadge", typeof(RectTransform), typeof(Image));
            crestBadgeObj.transform.SetParent(heroContainer.transform, false);
            var cbrt = crestBadgeObj.GetComponent<RectTransform>();
            cbrt.anchorMin = new Vector2(0.5f, 0.5f);
            cbrt.anchorMax = new Vector2(0.5f, 0.5f);
            cbrt.pivot = new Vector2(0.5f, 0.5f);
            cbrt.sizeDelta = new Vector2(204f, 204f);
            cbrt.anchoredPosition = Vector2.zero;
            var cbImg = crestBadgeObj.GetComponent<Image>();
            cbImg.raycastTarget = false;
            if (!MarbleUITheme.ApplySprite(cbImg, MarbleUITheme.VictoryCrest, true))
            {
                crestBadgeObj.SetActive(false);
            }

            // LAYER 2 (ON TOP OF ART): Standalone Sculpted Hollow-Window Marble Frame (46 — ui_result_modal_frame.png)
            var frameObj = CreateAnchoredBox(modalBox.transform, "ResultFrameOverlay", Color.white,
                Vector2.zero, Vector2.one, false);
            var frameImg = frameObj.GetComponent<Image>();
            frameImg.raycastTarget = true;
            if (MarbleUITheme.ApplySprite(frameImg, MarbleUITheme.ResultModalFrame, false))
            {
                frameImg.type = Image.Type.Simple;
                frameImg.preserveAspect = false;
            }
            else if (MarbleUITheme.ApplySprite(frameImg, MarbleUITheme.ModalWindow, false))
            {
                frameImg.type = Image.Type.Simple;
                frameImg.preserveAspect = false;
            }
            else
            {
                frameImg.color = new Color(0.03f, 0.04f, 0.06f, 0.98f);
            }

            // LAYER 3 (LOWER BLACK-MARBLE CHAMBER): Clean Title, Subtitle & Marble Action Buttons
            ui.gameOverTitleText = CreateText(modalBox.transform, "TitleText", "VICTORY", 52,
                new Color(0.99f, 0.89f, 0.60f), TextAnchor.MiddleCenter, new Vector2(0f, -74f), new Vector2(760f, 68f));
            ui.gameOverTitleText.font = GetFantasyFont();
            ui.gameOverTitleText.fontStyle = FontStyle.Normal;
            ui.gameOverTitleText.raycastTarget = false;
            var titleSh = ui.gameOverTitleText.gameObject.AddComponent<Shadow>();
            titleSh.effectColor = new Color(0f, 0f, 0f, 0.92f);
            titleSh.effectDistance = new Vector2(0f, -3f);

            ui.gameOverSubtitleText = CreateText(modalBox.transform, "SubtitleText",
                "You triumphed over the enemy warlord and claimed supreme dominion over the arena.", 17,
                new Color(0.92f, 0.92f, 0.94f), TextAnchor.MiddleCenter, new Vector2(0f, -132f), new Vector2(820f, 36f));
            ui.gameOverSubtitleText.resizeTextForBestFit = true;
            ui.gameOverSubtitleText.resizeTextMinSize = 13;
            ui.gameOverSubtitleText.resizeTextMaxSize = 18;
            ui.gameOverSubtitleText.raycastTarget = false;
            AddTextShadow(ui.gameOverSubtitleText);

            // Cleanly null out legacy procedural / stat references
            ui.gameOverModalOutline = null;
            ui.gameOverHeroFrameOutline = null;
            ui.gameOverTitleRibbonOutline = null;
            ui.gameOverDividerImage = null;
            ui.gameOverDividerJewel = null;
            ui.gameOverStatValueTexts = null;
            ui.gameOverStatTileOutlines = null;
            ui.gameOverNextInfoText = null;
            ui.gameOverStatsText = null;

            // BOTTOM ACTION BUTTONS (Pure Native-Aspect Marble Plaque Buttons — 0% stretch!)
            ui.restartGameButton = CreateMenuPlaqueButton(modalBox.transform, "RestartBtn", "PLAY AGAIN",
                new Vector2(-190f, -216f), new Vector2(295f, 58f), 20, true,
                () => ui.OnRestartClicked());

            ui.gameOverQuitButton = CreateMenuPlaqueButton(modalBox.transform, "MainMenuBtn", "MAIN MENU",
                new Vector2(190f, -216f), new Vector2(344f, 42f), 17, false,
                () => ui.OnReturnToMainMenuClicked(), playBackSfx: true);

            overlay.SetActive(false);
            ui.gameOverPanel = overlay;
        }

        private static void BuildMarbleCommanderCitadel(Transform screenRoot, BattleUIManager ui, bool isPlayerSide, bool isMobile)
        {
            string prefix = isPlayerSide ? "Player" : "Enemy";

            // Unified Architectural Commander HUD Plate (exact 2.689:1 native aspect ratio -> zero stretching!)
            // Combines 45-degree Diamond Portrait + Name Strip + HP Bar Trough + Big Violet Mana & Moon-Teal Aether Chambers
            Vector2 rootMin = isPlayerSide ? new Vector2(0.006f, 0.012f) : new Vector2(0.006f, 0.822f);
            Vector2 rootMax = isPlayerSide ? new Vector2(0.242f, 0.168f) : new Vector2(0.242f, 0.978f);
            var hudRootObj = CreateAnchoredBox(screenRoot, $"{prefix}CommanderHudRoot", Color.clear, rootMin, rootMax, false);

            // 1. 45-Degree Diamond Commander Portrait tucked cleanly BEHIND the beveled silver diamond frame
            //    Measured diamond hole: X=[0.0368..0.3335], Y=[0.1022..0.8999]
            var portraitObj = CreateAnchoredBox(hudRootObj.transform, $"{prefix}AvatarImage", Color.white,
                new Vector2(0.032f, 0.095f), new Vector2(0.338f, 0.905f), false);
            var avImg = portraitObj.GetComponent<Image>();
            avImg.preserveAspect = false;
            avImg.raycastTarget = false;
            string avKey = isPlayerSide ? MarbleUITheme.CommanderAvatarPlayer : MarbleUITheme.CommanderAvatarEnemy;
            if (!MarbleUITheme.ApplySprite(avImg, avKey, false))
            {
                Sprite fallbackAv = isPlayerSide ? MonsterArtLoader.GetPlayerAvatarSprite() : MonsterArtLoader.GetEnemyAvatarSprite();
                if (fallbackAv != null) { avImg.sprite = fallbackAv; avImg.color = Color.white; }
                else avImg.color = isPlayerSide ? new Color(0.18f, 0.36f, 0.62f, 1f) : new Color(0.56f, 0.18f, 0.22f, 1f);
            }
            if (isPlayerSide) ui.playerAvatarImage = avImg;
            else ui.enemyAvatarImage = avImg;

            // 2. Unified Black Marble & Matte Moon-Silver HUD Frame ON TOP of the diamond portrait
            var plateObj = CreateAnchoredBox(hudRootObj.transform, $"{prefix}CommanderHudPlate", Color.white,
                Vector2.zero, Vector2.one, false);
            var plateImg = plateObj.GetComponent<Image>();
            MarbleUITheme.ApplySprite(plateImg,
                isMobile ? MarbleUITheme.MobCommanderHudPlate : MarbleUITheme.PcCommanderHudPlate, false);
            plateImg.type = Image.Type.Simple;
            plateImg.preserveAspect = false;
            plateImg.raycastTarget = false;

            // 2.5 Traveling Green (Player) / Red (Enemy) Flare + Subtle Micro-Sparks directly along the 45° Diamond Rim!
            var diamondFlareObj = new GameObject($"{prefix}DiamondEdgeFlareVFX");
            diamondFlareObj.transform.SetParent(hudRootObj.transform, false);
            var dfRt = diamondFlareObj.AddComponent<RectTransform>();
            dfRt.anchorMin = new Vector2(0.036f, 0.100f);
            dfRt.anchorMax = new Vector2(0.334f, 0.900f);
            dfRt.offsetMin = Vector2.zero;
            dfRt.offsetMax = Vector2.zero;
            var diamondFlareVfx = diamondFlareObj.AddComponent<MonsterCardGame.UI.VFX.CardStatusParticleVFX>();
            diamondFlareVfx.diamondFlareColor = isPlayerSide
                ? new Color(0.18f, 1.00f, 0.46f, 1f)  // Radiant Emerald Green for Player
                : new Color(1.00f, 0.18f, 0.24f, 1f); // Blazing Crimson Red for Enemy
            diamondFlareVfx.diamondFlareIntensity = 1f;
            diamondFlareVfx.Configure(MonsterCardGame.UI.VFX.CardStatusParticleVFX.EffectKind.DiamondEdgeFlare);

            // 3. Top Recessed Name Strip (X=[0.305..0.955], Y=[0.745..0.875])
            var titleHolder = CreateAnchoredBox(hudRootObj.transform, $"{prefix}TitleRibbon", Color.clear,
                new Vector2(0.305f, 0.745f), new Vector2(0.955f, 0.875f), false);
            var titleObj = new GameObject($"{prefix}LeaderTitle");
            titleObj.transform.SetParent(titleHolder.transform, false);
            var titleRt = titleObj.AddComponent<RectTransform>();
            titleRt.anchorMin = Vector2.zero; titleRt.anchorMax = Vector2.one; titleRt.offsetMin = Vector2.zero; titleRt.offsetMax = Vector2.zero;
            var titleTxt = titleObj.AddComponent<Text>();
            titleTxt.font = GetFont();
            titleTxt.fontStyle = FontStyle.Bold;
            titleTxt.text = isPlayerSide ? "PLAYER COMMANDER" : "ENEMY WARLORD";
            titleTxt.fontSize = 13;
            titleTxt.color = isPlayerSide ? new Color(0.88f, 0.93f, 1.0f) : new Color(0.98f, 0.84f, 0.84f);
            titleTxt.alignment = TextAnchor.MiddleCenter;
            titleTxt.resizeTextForBestFit = true; titleTxt.resizeTextMinSize = 9; titleTxt.resizeTextMaxSize = 14;
            titleTxt.raycastTarget = false;
            AddTextShadow(titleTxt);
            if (isPlayerSide) ui.playerTitleText = titleTxt;
            else ui.enemyTitleText = titleTxt;

            // 4. Middle Recessed HP Vitality Bar Trough (exact measured inner trough: X=[0.352..0.960], Y=[0.538..0.663])
            var hpBarObj = CreateAnchoredBox(hudRootObj.transform, $"{prefix}HpBar", Color.clear,
                new Vector2(0.352f, 0.538f), new Vector2(0.960f, 0.663f), false);
            var fillArea = new GameObject("Fill Area");
            fillArea.transform.SetParent(hpBarObj.transform, false);
            var faRt = fillArea.AddComponent<RectTransform>();
            faRt.anchorMin = Vector2.zero; faRt.anchorMax = Vector2.one;
            faRt.offsetMin = Vector2.zero;
            faRt.offsetMax = Vector2.zero;
            fillArea.AddComponent<RectMask2D>();

            // Delayed Damage Trail behind main HP fill (pure bright white-gold crystal bar with matching pointed triangle tip!)
            var trailObj = new GameObject("DamageTrailFill");
            trailObj.transform.SetParent(fillArea.transform, false);
            var trailRt = trailObj.AddComponent<RectTransform>();
            trailRt.anchorMin = Vector2.zero; trailRt.anchorMax = Vector2.one;
            trailRt.offsetMin = Vector2.zero; trailRt.offsetMax = Vector2.zero;
            var trailImg = trailObj.AddComponent<Image>();
            MarbleUITheme.ApplySprite(trailImg, MarbleUITheme.HpDamageTrailWhite, false);
            trailImg.type = Image.Type.Simple;
            trailImg.preserveAspect = false;
            trailImg.color = new Color(1.0f, 0.94f, 0.64f, 0.96f);
            trailImg.raycastTarget = false;
            trailImg.enabled = false;

            var fillObj = new GameObject("Fill");
            fillObj.transform.SetParent(fillArea.transform, false);
            var fRt = fillObj.AddComponent<RectTransform>();
            fRt.anchorMin = Vector2.zero; fRt.anchorMax = Vector2.one; fRt.offsetMin = Vector2.zero; fRt.offsetMax = Vector2.zero;
            // RectMask2D clips the liquid sheen strictly to the LIVE filled HP portion (never past current HP!)
            fillObj.AddComponent<RectMask2D>();
            var fImg = fillObj.AddComponent<Image>();
            if (!MarbleUITheme.ApplySprite(fImg, isPlayerSide ? MarbleUITheme.HpFillPlayer : MarbleUITheme.HpFillEnemy, false))
            {
                fImg.color = isPlayerSide ? new Color(0.16f, 0.72f, 0.34f, 0.96f) : new Color(0.82f, 0.18f, 0.24f, 0.96f);
            }
            // Image.Type.Simple lets Slider resize fRt.anchorMax.x while keeping the sculpted pointed triangle tip intact!
            fImg.type = Image.Type.Simple;
            fImg.preserveAspect = false;
            fImg.raycastTarget = false;

            // Liquid Light Sheen / Heal Shimmer sweeping cleanly inside the HP fill
            var sheenObj = new GameObject("HpBarLiquidSheen");
            sheenObj.transform.SetParent(fillObj.transform, false);
            var sheenRt = sheenObj.AddComponent<RectTransform>();
            sheenRt.anchorMin = new Vector2(-0.20f, 0f); sheenRt.anchorMax = new Vector2(0.08f, 1f);
            sheenRt.offsetMin = Vector2.zero; sheenRt.offsetMax = Vector2.zero;
            var sheenImg = sheenObj.AddComponent<Image>();
            MarbleUITheme.ApplySprite(sheenImg, MarbleUITheme.EndTurnSwordSpark, false);
            sheenImg.color = new Color(1f, 1f, 1f, 0f);
            sheenImg.raycastTarget = false;
            sheenImg.enabled = false;

            var hpSlider = hpBarObj.AddComponent<Slider>();
            hpSlider.fillRect = fRt;
            hpSlider.interactable = false;
            hpSlider.minValue = 0f;
            hpSlider.maxValue = 1f;
            hpSlider.value = 1f;

            var hpTxtObj = new GameObject($"{prefix}HpText");
            hpTxtObj.transform.SetParent(hpBarObj.transform, false);
            var hpTxtRt = hpTxtObj.AddComponent<RectTransform>();
            hpTxtRt.anchorMin = new Vector2(0.08f, -0.22f); hpTxtRt.anchorMax = new Vector2(1f, 1.22f); hpTxtRt.offsetMin = Vector2.zero; hpTxtRt.offsetMax = Vector2.zero;
            var hpTxt = hpTxtObj.AddComponent<Text>();
            hpTxt.font = GetFont(); hpTxt.fontStyle = FontStyle.Bold; hpTxt.text = "400 / 400";
            hpTxt.fontSize = 18; hpTxt.color = Color.white; hpTxt.alignment = TextAnchor.MiddleCenter;
            hpTxt.resizeTextForBestFit = true; hpTxt.resizeTextMinSize = 13; hpTxt.resizeTextMaxSize = 20;
            hpTxt.verticalOverflow = VerticalWrapMode.Overflow;
            hpTxt.raycastTarget = false;
            AddTextShadow(hpTxt);

            // Soft Additive Glow/Blur behind the Heart Crystal Gem (pulses with double-thump heartbeat & critical danger!)
            var heartGlowObj = CreateAnchoredBox(hudRootObj.transform, $"{prefix}HpHeartGlowBlur", new Color(1f, 0.28f, 0.36f, 0.35f),
                new Vector2(0.314f, 0.445f), new Vector2(0.440f, 0.758f), false);
            var heartGlowImg = heartGlowObj.GetComponent<Image>();
            MarbleUITheme.ApplySprite(heartGlowImg, MarbleUITheme.EndTurnDialHalo, true);
            heartGlowImg.raycastTarget = false;

            // Sculpted Ruby-Crimson Heart Crystal Gem clasp mounted cleanly on the left end of the HP bar (centered on Y=0.601)
            var heartObj = CreateAnchoredBox(hudRootObj.transform, $"{prefix}HpHeartGem", Color.white,
                new Vector2(0.336f, 0.495f), new Vector2(0.418f, 0.708f), false);
            var heartImg = heartObj.GetComponent<Image>();
            MarbleUITheme.ApplySprite(heartImg, MarbleUITheme.IconHpHeart, true);
            heartImg.preserveAspect = true;
            heartImg.raycastTarget = false;

            if (isPlayerSide) { ui.playerHpSlider = hpSlider; ui.playerHpText = hpTxt; }
            else { ui.enemyHpSlider = hpSlider; ui.enemyHpText = hpTxt; }

            // 5. Bottom-Left Oversized Moon-Teal MANA Chamber (big number ONLY — zero "MANA" text!)
            var manaBox = CreateAnchoredBox(hudRootObj.transform, $"{prefix}ManaChamber", Color.clear,
                new Vector2(0.435f, 0.165f), new Vector2(0.635f, 0.455f), false);
            var manaNumObj = new GameObject($"{prefix}ManaNumberText");
            manaNumObj.transform.SetParent(manaBox.transform, false);
            var mnRt = manaNumObj.AddComponent<RectTransform>();
            mnRt.anchorMin = Vector2.zero; mnRt.anchorMax = Vector2.one; mnRt.offsetMin = Vector2.zero; mnRt.offsetMax = Vector2.zero;
            var manaNumTxt = manaNumObj.AddComponent<Text>();
            manaNumTxt.font = GetFont(); manaNumTxt.fontStyle = FontStyle.Bold; manaNumTxt.text = "0";
            manaNumTxt.fontSize = 28; manaNumTxt.color = new Color(0.84f, 0.99f, 0.96f); manaNumTxt.alignment = TextAnchor.MiddleCenter;
            manaNumTxt.resizeTextForBestFit = true; manaNumTxt.resizeTextMinSize = 16; manaNumTxt.resizeTextMaxSize = 34;
            manaNumTxt.raycastTarget = false;
            AddTextShadow(manaNumTxt);

            // 6. Bottom-Right Oversized Royal Amethyst Violet AETHER Chamber (big number ONLY — zero "AETHER" text!)
            var aetherBox = CreateAnchoredBox(hudRootObj.transform, $"{prefix}AetherChamber", Color.clear,
                new Vector2(0.745f, 0.165f), new Vector2(0.950f, 0.455f), false);
            var aetherRect = aetherBox.GetComponent<RectTransform>();
            var aetherNumObj = new GameObject($"{prefix}AetherNumberText");
            aetherNumObj.transform.SetParent(aetherBox.transform, false);
            var anRt = aetherNumObj.AddComponent<RectTransform>();
            anRt.anchorMin = Vector2.zero; anRt.anchorMax = Vector2.one; anRt.offsetMin = Vector2.zero; anRt.offsetMax = Vector2.zero;
            var aetherNumTxt = aetherNumObj.AddComponent<Text>();
            aetherNumTxt.font = GetFont(); aetherNumTxt.fontStyle = FontStyle.Bold; aetherNumTxt.text = "0";
            aetherNumTxt.fontSize = 28; aetherNumTxt.color = new Color(0.95f, 0.88f, 1.0f); aetherNumTxt.alignment = TextAnchor.MiddleCenter;
            aetherNumTxt.resizeTextForBestFit = true; aetherNumTxt.resizeTextMinSize = 16; aetherNumTxt.resizeTextMaxSize = 34;
            aetherNumTxt.raycastTarget = false;
            AddTextShadow(aetherNumTxt);

            var deckOriginObj = new GameObject($"{prefix}DeckOrigin");
            deckOriginObj.transform.SetParent(aetherBox.transform, false);
            var deckOriginRect = deckOriginObj.AddComponent<RectTransform>();
            deckOriginRect.anchorMin = new Vector2(1f, 0.5f);
            deckOriginRect.anchorMax = new Vector2(1f, 0.5f);
            deckOriginRect.sizeDelta = new Vector2(16, 16);
            deckOriginRect.anchoredPosition = Vector2.zero;

            // Mana & Aether chamber starlight pulse flares (fire cleanly when Mana refreshes or Aether grows!)
            var manaFlareObj = CreateAnchoredBox(manaBox.transform, $"{prefix}ManaPulseFlare", new Color(0.58f, 1f, 0.86f, 0f),
                new Vector2(-0.35f, -0.35f), new Vector2(1.35f, 1.35f), false);
            var manaFlareImg = manaFlareObj.GetComponent<Image>();
            MarbleUITheme.ApplySprite(manaFlareImg, MarbleUITheme.DeckSapphireGemFlare, true);
            manaFlareImg.color = new Color(0.58f, 1f, 0.86f, 0f);
            manaFlareImg.enabled = false;

            var aetherFlareObj = CreateAnchoredBox(aetherBox.transform, $"{prefix}AetherPulseFlare", new Color(0.68f, 0.56f, 1f, 0f),
                new Vector2(-0.35f, -0.35f), new Vector2(1.35f, 1.35f), false);
            var aetherFlareImg = aetherFlareObj.GetComponent<Image>();
            MarbleUITheme.ApplySprite(aetherFlareImg, MarbleUITheme.EndTurnSwordSpark, true);
            aetherFlareImg.color = new Color(0.68f, 0.56f, 1f, 0f);
            aetherFlareImg.enabled = false;

            var hudVfx = hudRootObj.AddComponent<CommanderHUDVFXController>();
            hudVfx.isPlayerSide = isPlayerSide;
            hudVfx.hudShakeRoot = hudRootObj.GetComponent<RectTransform>();
            hudVfx.avatarImage = avImg;
            hudVfx.portraitTurnGlow = null;
            hudVfx.diamondEdgeFlareVfx = diamondFlareVfx;
            hudVfx.hpDamageTrailRect = trailRt;
            hudVfx.hpDamageTrailImage = trailImg;
            hudVfx.hpFillImage = fImg;
            hudVfx.hpSheenRect = sheenRt;
            hudVfx.hpSheenImage = sheenImg;
            hudVfx.heartGemRect = heartObj.GetComponent<RectTransform>();
            hudVfx.heartGlowBlur = heartGlowImg;
            hudVfx.manaTextRect = mnRt;
            hudVfx.manaPulseFlare = manaFlareImg;
            hudVfx.aetherTextRect = anRt;
            hudVfx.aetherPulseFlare = aetherFlareImg;

            if (isPlayerSide)
            {
                ui.playerHudVfx = hudVfx;
                ui.playerPowerAnchor = aetherRect;
                if (ui.playerDeckAnchor == null) ui.playerDeckAnchor = deckOriginRect;
                ui.playerPowerText = manaNumTxt;
                ui.playerAetherText = aetherNumTxt;
            }
            else
            {
                ui.enemyHudVfx = hudVfx;
                ui.enemyPowerAnchor = aetherRect;
                if (ui.enemyDeckAnchor == null) ui.enemyDeckAnchor = deckOriginRect;
                ui.enemyPowerText = manaNumTxt;
                ui.enemyAetherText = aetherNumTxt;
                ui.enemyHandCountText = null;
            }
        }

        private static void BuildCommanderCitadel(Transform screenRoot, BattleUIManager ui, bool isPlayerSide, Sprite dockArtSprite)
        {
            string prefix = isPlayerSide ? "Player" : "Enemy";
            bool useMarble = MarbleUITheme.IsAvailable;
            bool isMobile = UILayoutProfile.Current.isMobileLayout;

            if (useMarble)
            {
                BuildMarbleCommanderCitadel(screenRoot, ui, isPlayerSide, isMobile);
                return;
            }

            // Legacy non-Marble fallback below
            // 1. Title Ribbon
            Vector2 titleMin = isPlayerSide ? new Vector2(0.008f, 0.174f) : new Vector2(0.008f, 0.952f);
            Vector2 titleMax = isPlayerSide ? new Vector2(0.232f, 0.210f) : new Vector2(0.232f, 0.990f);
            var titleHolder = CreateAnchoredBox(screenRoot, $"{prefix}TitleRibbon", Color.clear, titleMin, titleMax, false);
            if (useMarble) MarbleUITheme.ApplySprite(titleHolder.GetComponent<Image>(), MarbleUITheme.RoundBanner, false);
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

            // 2. Commander Portrait (hidden in Marble PC/Mobile layout per clean no-portrait design!)
            if (!useMarble)
            {
                Vector2 portMin = isPlayerSide ? new Vector2(0.0103f, 0.0250f) : new Vector2(0.0103f, 0.8000f);
                Vector2 portMax = isPlayerSide ? new Vector2(0.0858f, 0.1667f) : new Vector2(0.0858f, 0.9417f);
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
            }
            else
            {
                if (isPlayerSide) ui.playerAvatarImage = null;
                else ui.enemyAvatarImage = null;
            }

            // 3. Full-Width Marble Vitality HP Bar + Luminous Emerald Green (Player) / Crimson Red (Enemy) Fill
            Vector2 hpMin = useMarble
                ? (isPlayerSide ? new Vector2(0.020f, 0.106f) : new Vector2(0.020f, 0.890f))
                : (isPlayerSide ? new Vector2(0.0939f, 0.1097f) : new Vector2(0.0939f, 0.8847f));
            Vector2 hpMax = useMarble
                ? (isPlayerSide ? new Vector2(0.220f, 0.158f) : new Vector2(0.220f, 0.942f))
                : (isPlayerSide ? new Vector2(0.2150f, 0.1583f) : new Vector2(0.2150f, 0.9333f));
            var hpBarObj = CreateAnchoredBox(screenRoot, $"{prefix}HpBar", new Color(0.04f, 0.05f, 0.07f, 0.72f), hpMin, hpMax, false);
            if (useMarble) MarbleUITheme.ApplySprite(hpBarObj.GetComponent<Image>(), MarbleUITheme.HpBarFrame, false);
            var fillArea = new GameObject("Fill Area");
            fillArea.transform.SetParent(hpBarObj.transform, false);
            var faRt = fillArea.AddComponent<RectTransform>();
            faRt.anchorMin = Vector2.zero; faRt.anchorMax = Vector2.one;
            faRt.offsetMin = useMarble ? new Vector2(6, 4) : new Vector2(2, 2);
            faRt.offsetMax = useMarble ? new Vector2(-6, -4) : new Vector2(-2, -2);
            var fillObj = new GameObject("Fill");
            fillObj.transform.SetParent(fillArea.transform, false);
            var fRt = fillObj.AddComponent<RectTransform>();
            fRt.anchorMin = Vector2.zero; fRt.anchorMax = Vector2.one; fRt.offsetMin = Vector2.zero; fRt.offsetMax = Vector2.zero;
            var fImg = fillObj.AddComponent<Image>();
            if (!MarbleUITheme.ApplyFilledBar(fImg, isPlayerSide ? MarbleUITheme.HpFillPlayer : MarbleUITheme.HpFillEnemy))
            {
                fImg.color = isPlayerSide ? new Color(0.16f, 0.72f, 0.34f, 0.96f) : new Color(0.82f, 0.18f, 0.24f, 0.96f);
            }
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
            hpTxt.font = GetFont(); hpTxt.fontStyle = FontStyle.Bold; hpTxt.text = "400 / 400 HP";
            hpTxt.fontSize = 14; hpTxt.color = Color.white; hpTxt.alignment = TextAnchor.MiddleCenter;
            hpTxt.resizeTextForBestFit = true; hpTxt.resizeTextMinSize = 11; hpTxt.resizeTextMaxSize = 16;
            hpTxt.raycastTarget = false;
            AddTextShadow(hpTxt);

            if (isPlayerSide) { ui.playerHpSlider = hpSlider; ui.playerHpText = hpTxt; }
            else { ui.enemyHpSlider = hpSlider; ui.enemyHpText = hpTxt; }

            // 4. Expanded Twin Chambers across full left wing width: Left = Sapphire MANA, Right = Golden AETHER
            Vector2 manaMin = useMarble
                ? (isPlayerSide ? new Vector2(0.020f, 0.022f) : new Vector2(0.020f, 0.806f))
                : (isPlayerSide ? new Vector2(0.0939f, 0.0319f) : new Vector2(0.0939f, 0.8069f));
            Vector2 manaMax = useMarble
                ? (isPlayerSide ? new Vector2(0.118f, 0.098f) : new Vector2(0.118f, 0.882f))
                : (isPlayerSide ? new Vector2(0.1505f, 0.0931f) : new Vector2(0.1505f, 0.8681f));
            var manaBox = CreateAnchoredBox(screenRoot, $"{prefix}ManaChamber", Color.clear, manaMin, manaMax, false);
            if (useMarble)
            {
                var manaGemObj = CreateAnchoredBox(manaBox.transform, $"{prefix}ManaGemIcon", Color.white,
                    new Vector2(0.02f, 0.04f), new Vector2(0.44f, 0.96f), false);
                MarbleUITheme.ApplySprite(manaGemObj.GetComponent<Image>(), MarbleUITheme.BadgeMana, true);
            }

            Vector2 aetherMin = useMarble
                ? (isPlayerSide ? new Vector2(0.122f, 0.022f) : new Vector2(0.122f, 0.806f))
                : (isPlayerSide ? new Vector2(0.1550f, 0.0319f) : new Vector2(0.1550f, 0.8069f));
            Vector2 aetherMax = useMarble
                ? (isPlayerSide ? new Vector2(0.220f, 0.098f) : new Vector2(0.220f, 0.882f))
                : (isPlayerSide ? new Vector2(0.2115f, 0.0931f) : new Vector2(0.2115f, 0.8681f));
            var aetherBox = CreateAnchoredBox(screenRoot, $"{prefix}AetherChamber", Color.clear, aetherMin, aetherMax, false);
            if (useMarble)
            {
                var aetherGemObj = CreateAnchoredBox(aetherBox.transform, $"{prefix}AetherGemIcon", Color.white,
                    new Vector2(0.02f, 0.05f), new Vector2(0.42f, 0.95f), false);
                MarbleUITheme.ApplySprite(aetherGemObj.GetComponent<Image>(), MarbleUITheme.BadgeAether, true);
            }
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
            mlTxt.fontSize = 10; mlTxt.color = new Color(0.52f, 0.94f, 0.98f); mlTxt.alignment = TextAnchor.MiddleCenter;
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
            alTxt.fontSize = 10; alTxt.color = new Color(0.84f, 0.66f, 1.00f); alTxt.alignment = TextAnchor.MiddleCenter;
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
                if (ui.enemyDeckAnchor == null) ui.enemyDeckAnchor = deckOriginRect;
                ui.enemyPowerText = manaNumTxt;
                ui.enemyAetherText = aetherNumTxt;
                ui.enemyHandCountText = null;
            }
        }

        private static void BuildHandDock(Transform parent, BattleUIManager ui, bool isPlayerSide, Sprite dockArtSprite)
        {
            if (isPlayerSide)
            {
                // 1. Unified Interactive Marble Deck Vault & Aether Draw Pedestal
                //    Acts as BOTH the card-draw origin AND the clickable Draw Card button (saving HUD space!)
                //    First place the luminous sapphire underglow pool BEHIND the Deck Vault so light shines out from underneath!
                bool isMobileDeck = UILayoutProfile.Current.isMobileLayout;
                var readyAuraObj = CreateAnchoredBox(parent, "DeckReadyUnderglow", new Color(1f, 1f, 1f, 0f),
                    isMobileDeck ? new Vector2(0.208f, -0.022f) : new Vector2(0.214f, -0.028f),
                    isMobileDeck ? new Vector2(0.336f, 0.228f) : new Vector2(0.358f, 0.228f), false);
                var readyAuraImg = readyAuraObj.GetComponent<Image>();
                MarbleUITheme.ApplySprite(readyAuraImg, MarbleUITheme.DeckReadyFrameGlow, true);
                readyAuraImg.color = new Color(1f, 1f, 1f, 0f);
                readyAuraImg.enabled = false;

                var deckDock = CreateAnchoredBox(parent, "PlayerDrawDeckDock", new Color(1f, 1f, 1f, 1f),
                    isMobileDeck ? new Vector2(0.241f, 0.008f) : new Vector2(0.250f, 0.008f),
                    isMobileDeck ? new Vector2(0.299f, 0.196f) : new Vector2(0.314f, 0.192f), true);
                var deckImg = deckDock.GetComponent<Image>();
                MarbleUITheme.ApplySprite(deckImg, MarbleUITheme.DeckPedestal, true);
                deckImg.type = Image.Type.Simple;
                deckImg.preserveAspect = true;
                deckImg.raycastTarget = true;

                var deckBtn = deckDock.AddComponent<Button>();
                deckBtn.targetGraphic = deckImg;
                deckBtn.transition = Selectable.Transition.None; // Driven smoothly by DeckVaultVFXController!
                deckBtn.navigation = new Navigation { mode = Navigation.Mode.None };
                deckBtn.onClick.AddListener(() =>
                {
                    if (ui.deckVaultController != null) ui.deckVaultController.TriggerDrawBurst(true);
                    GameManager.Instance?.OnPlayerAetherDrawClicked();
                });
                ui.aetherDrawButton = deckBtn;
                ui.aetherDrawButtonText = null;

                // Celestial Sapphire starlight glint over the top Mana Diamond Gem (lights up ONLY when canDraw == true)
                var gemFlareObj = CreateAnchoredBox(deckDock.transform, "DeckSapphireGemFlare", new Color(1f, 1f, 1f, 0f),
                    new Vector2(0.18f, 0.68f), new Vector2(0.82f, 1.14f), false);
                var gemFlareImg = gemFlareObj.GetComponent<Image>();
                MarbleUITheme.ApplySprite(gemFlareImg, MarbleUITheme.DeckSapphireGemFlare, true);
                gemFlareImg.color = new Color(1f, 1f, 1f, 0f);
                gemFlareImg.enabled = false;

                var deckVfxCtrl = deckDock.AddComponent<DeckVaultVFXController>();
                deckVfxCtrl.vaultRect = deckDock.GetComponent<RectTransform>();
                deckVfxCtrl.deckBaseImage = deckImg;
                deckVfxCtrl.readyAuraFrame = readyAuraImg;
                deckVfxCtrl.gemFlareImage = gemFlareImg;
                ui.deckVaultController = deckVfxCtrl;

                var deckOrigin = new GameObject("PlayerDeckOrigin");
                deckOrigin.transform.SetParent(deckDock.transform, false);
                var deckOriginRt = deckOrigin.AddComponent<RectTransform>();
                deckOriginRt.anchorMin = new Vector2(0.5f, 0.54f);
                deckOriginRt.anchorMax = new Vector2(0.5f, 0.54f);
                deckOriginRt.sizeDelta = new Vector2(16f, 16f);
                deckOriginRt.anchoredPosition = Vector2.zero;
                ui.playerDeckAnchor = deckOriginRt;

                // Dynamic Aether Draw cost number centered dead-center inside the large top-center Sapphire Diamond Gem
                // Adjusted for preserveAspect=true vertical letterboxing inside 123x199 dock (gem center Y = 0.860!)
                var drawCostObj = new GameObject("AetherDrawCostLabel");
                drawCostObj.transform.SetParent(deckDock.transform, false);
                var dcRt = drawCostObj.AddComponent<RectTransform>();
                dcRt.anchorMin = new Vector2(0.41f, 0.790f);
                dcRt.anchorMax = new Vector2(0.59f, 0.930f);
                dcRt.offsetMin = Vector2.zero;
                dcRt.offsetMax = Vector2.zero;
                var dcTxt = drawCostObj.AddComponent<Text>();
                dcTxt.font = GetFont();
                dcTxt.fontStyle = FontStyle.Bold;
                dcTxt.text = PlayerState.AetherDrawCost.ToString();
                dcTxt.fontSize = 18;
                dcTxt.color = new Color(0.96f, 0.99f, 1.0f);
                dcTxt.alignment = TextAnchor.MiddleCenter;
                dcTxt.resizeTextForBestFit = true;
                dcTxt.resizeTextMinSize = 10;
                dcTxt.resizeTextMaxSize = 20;
                dcTxt.raycastTarget = false;
                AddTextShadow(dcTxt);
                ui.aetherDrawButtonText = dcTxt;
                ui.playerDeckCountText = null;

                // 2. Hand Tray: PC uses 45 (5.25:1) untouched | Mobile uses MAXIMIZED slim 66 (4.8093:1 = 1440x299px on 2400x1080!)
                bool isMobileHand = UILayoutProfile.Current.isMobileLayout;
                var dock = CreateAnchoredBox(parent, "HandPanel", Color.clear,
                    isMobileHand ? new Vector2(0.298f, 0.004f) : new Vector2(0.324f, 0.008f),
                    isMobileHand ? new Vector2(0.898f, 0.282f) : new Vector2(0.836f, 0.198f), false);
                if (MarbleUITheme.IsAvailable)
                {
                    var railObj = CreateAnchoredBox(dock.transform, "MarbleHandDockRail", Color.white,
                        Vector2.zero, Vector2.one, false);
                    var railImg = railObj.GetComponent<Image>();
                    string trayKey = isMobileHand ? MarbleUITheme.MobHandTrayFrame : MarbleUITheme.HandTrayFrame;
                    if (MarbleUITheme.ApplySprite(railImg, trayKey, isMobileHand) ||
                        MarbleUITheme.ApplySprite(railImg, MarbleUITheme.HandTrayFrame, false))
                    {
                        railImg.type = Image.Type.Simple;
                        railImg.preserveAspect = isMobileHand;
                    }
                    else
                    {
                        MarbleUITheme.ApplySprite(railImg, MarbleUITheme.HandDockRail, false);
                    }
                }

                var cardsContainer = new GameObject("CardsContainer");
                cardsContainer.transform.SetParent(dock.transform, false);
                var rectCC = cardsContainer.AddComponent<RectTransform>();
                rectCC.anchorMin = new Vector2(0.5f, 0.5f);
                rectCC.anchorMax = new Vector2(0.5f, 0.5f);
                rectCC.pivot = new Vector2(0.5f, 0.5f);
                rectCC.sizeDelta = isMobileHand ? new Vector2(970f, 196f) : new Vector2(960f, 184f);
                rectCC.anchoredPosition = Vector2.zero;
                rectCC.localScale = Vector3.one * (isMobileHand ? 1.42f : 0.95f);

                var layout = cardsContainer.AddComponent<HorizontalLayoutGroup>();
                layout.padding = new RectOffset(0, 0, 0, 0);
                layout.spacing = 8f;
                layout.childAlignment = TextAnchor.MiddleCenter;
                layout.childControlWidth = false;
                layout.childControlHeight = false;
                layout.childForceExpandWidth = false;
                layout.childForceExpandHeight = false;
                ui.playerHandContainer = cardsContainer.transform;

                // 3. Marble Sacrifice / Card Burn Altar tucked cleanly beside Player Hand Tray (PC untouched | Mobile nudged right cleanly!)
                bool isMobileAltar = UILayoutProfile.Current.isMobileLayout;
                var graveDock = CreateAnchoredBox(parent, "PlayerSacrificeGraveyardDropZone", new Color(1f, 0.44f, 0.12f, 0f),
                    isMobileAltar ? new Vector2(0.902f, 0.062f) : new Vector2(0.839f, 0.068f),
                    isMobileAltar ? new Vector2(0.968f, 0.192f) : new Vector2(0.899f, 0.176f), true);
                var graveImg = graveDock.GetComponent<Image>();
                MarbleUITheme.ApplySprite(graveImg, MarbleUITheme.SacrificeBurnAltar, true);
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

                // Living volcanic fire & rising embers inside the recessed red pit of the Sacrifice Altar
                var altarFireObj = new GameObject("SacrificeAltarFireVFX");
                altarFireObj.transform.SetParent(graveDock.transform, false);
                var afRt = altarFireObj.AddComponent<RectTransform>();
                afRt.anchorMin = new Vector2(0.5f, 0.5f);
                afRt.anchorMax = new Vector2(0.5f, 0.5f);
                afRt.pivot = new Vector2(0.5f, 0.5f);
                afRt.sizeDelta = new Vector2(80f, 80f);
                afRt.anchoredPosition = new Vector2(0f, 1f);
                var altarFireVfx = altarFireObj.AddComponent<MonsterCardGame.UI.VFX.CardStatusParticleVFX>();
                altarFireVfx.Configure(MonsterCardGame.UI.VFX.CardStatusParticleVFX.EffectKind.AltarFire);
                ui.sacrificeAltarFireVfx = altarFireVfx;

                // Sacrifice Burn Altar stays 100% pure without "SACRIFICE" text overlay
                ui.sacrificeStatusText = null;
            }
            else
            {
                // 1. Identical Enemy Draw Deck Vault (34) with matching Sapphire Underglow, Gem Flare & "2" Cost Label!
                //    Aligned vertically with PlayerDrawDeckDock (X=[0.250..0.314]); all enemy drawn cards launch straight from here!
                var enemyReadyAuraObj = CreateAnchoredBox(parent, "EnemyDeckReadyUnderglow", new Color(1f, 1f, 1f, 0f),
                    new Vector2(0.214f, 0.772f), new Vector2(0.358f, 1.028f), false);
                var enemyReadyAuraImg = enemyReadyAuraObj.GetComponent<Image>();
                MarbleUITheme.ApplySprite(enemyReadyAuraImg, MarbleUITheme.DeckReadyFrameGlow, true);
                enemyReadyAuraImg.type = Image.Type.Simple;
                enemyReadyAuraImg.preserveAspect = true;
                enemyReadyAuraImg.color = new Color(1f, 1f, 1f, 0f);
                enemyReadyAuraImg.enabled = false;

                var enemyDeckDock = CreateAnchoredBox(parent, "EnemyDrawDeckDock", Color.white,
                    new Vector2(0.250f, 0.808f), new Vector2(0.314f, 0.992f), false);
                var enemyDeckImg = enemyDeckDock.GetComponent<Image>();
                if (MarbleUITheme.ApplySprite(enemyDeckImg, MarbleUITheme.DeckPedestal, true))
                {
                    enemyDeckImg.type = Image.Type.Simple;
                    enemyDeckImg.preserveAspect = true;
                }
                else
                {
                    enemyDeckImg.color = new Color(0.12f, 0.14f, 0.22f, 0.92f);
                }
                enemyDeckImg.raycastTarget = false;

                var enemyGemFlareObj = CreateAnchoredBox(enemyDeckDock.transform, "EnemyDeckSapphireGemFlare", new Color(1f, 1f, 1f, 0f),
                    new Vector2(0.31f, 0.71f), new Vector2(0.69f, 1.04f), false);
                var enemyGemFlareImg = enemyGemFlareObj.GetComponent<Image>();
                MarbleUITheme.ApplySprite(enemyGemFlareImg, MarbleUITheme.DeckSapphireGemFlare, true);
                enemyGemFlareImg.type = Image.Type.Simple;
                enemyGemFlareImg.preserveAspect = true;
                enemyGemFlareImg.color = new Color(1f, 1f, 1f, 0f);
                enemyGemFlareImg.enabled = false;

                var enemyDeckVfxCtrl = enemyDeckDock.AddComponent<DeckVaultVFXController>();
                enemyDeckVfxCtrl.vaultRect = enemyDeckDock.GetComponent<RectTransform>();
                enemyDeckVfxCtrl.deckBaseImage = enemyDeckImg;
                enemyDeckVfxCtrl.readyAuraFrame = enemyReadyAuraImg;
                enemyDeckVfxCtrl.gemFlareImage = enemyGemFlareImg;
                ui.enemyDeckVaultController = enemyDeckVfxCtrl;

                var enemyDeckOrigin = new GameObject("EnemyDeckOrigin");
                enemyDeckOrigin.transform.SetParent(enemyDeckDock.transform, false);
                var enemyDeckOriginRt = enemyDeckOrigin.AddComponent<RectTransform>();
                enemyDeckOriginRt.anchorMin = new Vector2(0.5f, 0.54f);
                enemyDeckOriginRt.anchorMax = new Vector2(0.5f, 0.54f);
                enemyDeckOriginRt.sizeDelta = new Vector2(16f, 16f);
                enemyDeckOriginRt.anchoredPosition = Vector2.zero;
                ui.enemyDeckAnchor = enemyDeckOriginRt;

                // Matching "2" Aether Draw cost centered inside the top-center Sapphire Diamond Gem
                var enemyDrawCostObj = new GameObject("EnemyAetherDrawCostLabel");
                enemyDrawCostObj.transform.SetParent(enemyDeckDock.transform, false);
                var edcRt = enemyDrawCostObj.AddComponent<RectTransform>();
                edcRt.anchorMin = new Vector2(0.41f, 0.790f);
                edcRt.anchorMax = new Vector2(0.59f, 0.930f);
                edcRt.offsetMin = Vector2.zero;
                edcRt.offsetMax = Vector2.zero;
                var edcTxt = enemyDrawCostObj.AddComponent<Text>();
                edcTxt.font = GetFont();
                edcTxt.fontStyle = FontStyle.Bold;
                edcTxt.text = PlayerState.AetherDrawCost.ToString();
                edcTxt.fontSize = 18;
                edcTxt.color = new Color(0.96f, 0.99f, 1.0f);
                edcTxt.alignment = TextAnchor.MiddleCenter;
                edcTxt.resizeTextForBestFit = true;
                edcTxt.resizeTextMinSize = 10;
                edcTxt.resizeTextMaxSize = 20;
                edcTxt.raycastTarget = false;
                AddTextShadow(edcTxt);

                // 2. Enemy Hand Tray: PC uses 45 (5.25:1) untouched | Mobile uses compact slim 66 (4.8093:1) to maximize arena height!
                bool isMobileEnemyHand = UILayoutProfile.Current.isMobileLayout;
                var dock = CreateAnchoredBox(parent, "TopHeaderZone", Color.clear,
                    isMobileEnemyHand ? new Vector2(0.422f, 0.846f) : new Vector2(0.324f, 0.802f),
                    isMobileEnemyHand ? new Vector2(0.746f, 0.996f) : new Vector2(0.836f, 0.992f), false);

                if (MarbleUITheme.IsAvailable)
                {
                    var topRailObj = CreateAnchoredBox(dock.transform, "EnemyHandCompassShelf", Color.white,
                        Vector2.zero, Vector2.one, false);
                    var topRailImg = topRailObj.GetComponent<Image>();
                    string enemyTrayKey = isMobileEnemyHand ? MarbleUITheme.MobHandTrayFrame : MarbleUITheme.HandTrayFrame;
                    if (MarbleUITheme.ApplySprite(topRailImg, enemyTrayKey, isMobileEnemyHand) ||
                        MarbleUITheme.ApplySprite(topRailImg, MarbleUITheme.HandTrayFrame, false))
                    {
                        topRailImg.type = Image.Type.Simple;
                        topRailImg.preserveAspect = isMobileEnemyHand;
                    }
                    else
                    {
                        topRailObj.SetActive(false);
                    }
                }

                var cardsContainer = new GameObject("EnemyCardsContainer");
                cardsContainer.transform.SetParent(dock.transform, false);
                var rectCC = cardsContainer.AddComponent<RectTransform>();
                rectCC.anchorMin = new Vector2(0.5f, 0.5f);
                rectCC.anchorMax = new Vector2(0.5f, 0.5f);
                rectCC.pivot = new Vector2(0.5f, 0.5f);
                rectCC.sizeDelta = isMobileEnemyHand ? new Vector2(960f, 184f) : new Vector2(960f, 184f);
                rectCC.anchoredPosition = Vector2.zero;
                rectCC.localScale = Vector3.one * (isMobileEnemyHand ? 0.76f : 0.95f);

                var layout = cardsContainer.AddComponent<HorizontalLayoutGroup>();
                layout.padding = new RectOffset(4, 4, 0, 0);
                layout.spacing = 8f;
                layout.childAlignment = TextAnchor.MiddleCenter;
                layout.childControlWidth = false;
                layout.childControlHeight = false;
                layout.childForceExpandWidth = false;
                layout.childForceExpandHeight = false;
                ui.enemyHandContainer = cardsContainer.transform;

                // 3. Matching Mirrored Enemy Marble Sacrifice / Card Burn Altar tucked cleanly between Enemy Hand Tray (0.836) & Enemy Covenant (0.902)
                //    100% vertically mirrored with Player Sacrifice Altar (Y=[0.824..0.932] vs [0.068..0.176]) — zero overlap with Enemy Spirit (0.800)!
                var enemyGraveDock = CreateAnchoredBox(parent, "EnemySacrificeGraveyardDropZone", new Color(1f, 0.44f, 0.12f, 0f),
                    new Vector2(0.839f, 0.824f), new Vector2(0.899f, 0.932f), false);
                var enemyGraveImg = enemyGraveDock.GetComponent<Image>();
                MarbleUITheme.ApplySprite(enemyGraveImg, MarbleUITheme.SacrificeBurnAltar, true);
                enemyGraveImg.raycastTarget = false;
                ui.enemyGraveyardAnchor = enemyGraveDock.GetComponent<RectTransform>();

                var enemyAltarFireObj = new GameObject("EnemySacrificeAltarFireVFX");
                enemyAltarFireObj.transform.SetParent(enemyGraveDock.transform, false);
                var eafRt = enemyAltarFireObj.AddComponent<RectTransform>();
                eafRt.anchorMin = new Vector2(0.5f, 0.5f);
                eafRt.anchorMax = new Vector2(0.5f, 0.5f);
                eafRt.pivot = new Vector2(0.5f, 0.5f);
                eafRt.sizeDelta = new Vector2(80f, 80f);
                eafRt.anchoredPosition = new Vector2(0f, 1f);
                var enemyAltarFireVfx = enemyAltarFireObj.AddComponent<MonsterCardGame.UI.VFX.CardStatusParticleVFX>();
                enemyAltarFireVfx.Configure(MonsterCardGame.UI.VFX.CardStatusParticleVFX.EffectKind.AltarFire);
                ui.enemySacrificeAltarFireVfx = enemyAltarFireVfx;
            }
        }

        private static void BuildSlotsRow(Transform parent, BattleUIManager ui, PlayerState player, bool isPlayerSide)
        {
            bool isMobile = UILayoutProfile.Current.isMobileLayout;
            float anchorY = isMobile
                ? (isPlayerSide ? 0.251f : 0.749f)
                : (isPlayerSide ? 0.255f : 0.745f);
            float slotScale = isMobile ? 1.60f : 0.94f;

            for (int i = 0; i < 6; i++)
            {
                float anchorX = (i + 0.5f) / 6f;

                var slotObj = CreatePanel(parent, $"{(isPlayerSide ? "P" : "E")}_SlotView_{i}",
                    Color.clear,
                    new Vector2(anchorX, anchorY), new Vector2(anchorX, anchorY), Vector2.zero, new Vector2(148, 184));
                slotObj.transform.localScale = Vector3.one * slotScale;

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
            return MarbleUITheme.GetSprite(MarbleUITheme.SummonFloorRing)
                   ?? LoadStreamingOrResourceSprite(ref _summoningCircleSprite, "summoning_circle.png", "summoning_circle", -0.5f)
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
