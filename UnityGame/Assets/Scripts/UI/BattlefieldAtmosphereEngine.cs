using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using UnityEngine;
using UnityEngine.Networking;
using UnityEngine.UI;
using UnityEngine.Video;
using MonsterCardGame.Core;
using MonsterCardGame.Data;
using MonsterCardGame.Utils;

namespace MonsterCardGame.UI
{
    /// <summary>
    /// Pure Artwork & Cinematic Video Battlefield Engine with Dual-Channel Seamless Crossfade,
    /// Video Audio Playback, and Level 3 Continuous Screen Shake.
    /// </summary>
    public class BattlefieldAtmosphereEngine : MonoBehaviour
    {
        public static BattlefieldAtmosphereEngine Instance { get; private set; }

        [Header("Layer References")]
        public Image arenaGroundImage;
        public Image transitionGroundImage;
        public Image transitionVeilImage;
        public Image ambientTintOverlay;
        public RectTransform battleBoardRect;
        public RectTransform wholeScreenRect;

        private bool isInitialized = false;
        private static readonly Dictionary<string, Sprite> envSpriteCache = new Dictionary<string, Sprite>();

        // Dual Video Channel Buffer for Zero-Bleed Cinematic Crossfading
        private class VideoChannel
        {
            public GameObject obj;
            public RectTransform rect;
            public RawImage rawImage;
            public VideoPlayer player;
            public AudioSource audio;
            public RenderTexture renderTexture;
            public VideoPlayer.FrameReadyEventHandler frameReadyHandler;
            public VideoPlayer.EventHandler prepareCompletedHandler;
            public VideoPlayer.EventHandler loopPointHandler;
            public VideoPlayer.ErrorEventHandler errorHandler;
            public string activePath = "";
            public float currentAlpha = 0f;
            public float targetAlpha = 0f;
            public bool isPreparing = false;
            public bool needsPrepareOnEnable = false;
            public bool hasRenderedFrame = false;
            public float prepareElapsed = 0f;
            public long lastObservedFrame = -1;
            public float stallElapsed = 0f;
            public int stallRecoverAttempts = 0;
        }

        private Coroutine androidExtractRoutine = null;

        private VideoChannel channelA;
        private VideoChannel channelB;
        private VideoChannel activeChannel;
        private VideoChannel inactiveChannel;

        private const float CrossfadeDuration = 1.65f; // Natural cinematic S-curve dissolve
        private const float VeilPeakAlpha = 0.22f;     // Soft atmospheric mist peak at midpoint
        private const float IncomingStartScale = 1.045f; // Gentle breathing settle on incoming video

        // Transition State
        private bool isVideoCrossfading = false;
        private bool fadingOutActiveToStatic = false;
        private float videoFadeProgress = 0f;
        private Color transitionVeilColor = new Color(0.14f, 0.16f, 0.22f, 1f);
        private Sprite pendingGroundSprite = null;
        private bool isStaticCrossfading = false;
        private float staticFadeProgress = 0f;
        private string queuedVideoPath = null;
        private bool hasQueuedVideo = false;
        private Color queuedVeilColor = new Color(0.14f, 0.16f, 0.22f, 1f);

        // State & Tremor
        private string currentElement = null;
        private int currentLevel = -1;
        private Vector2 baseGroundPos = Vector2.zero;
        private Vector2 baseBoardPos = new Vector2(0f, 58f);
        private float shakeIntensity = 0f;
        private float iceShiverTimer = 0f;
        private float waterVortexTimer = 0f;

        [NonSerialized] public float ambientVolume = 0.75f;
        [NonSerialized] public float loopSilenceDuration = 3.0f;
        [NonSerialized] public float ambientFadeDuration = 1.5f;

        [NonSerialized] private AudioSource ambientAudioSource;
        [NonSerialized] private AudioSource ambientAudioSourceB;
        [NonSerialized] private AudioSource activeAmbientChannel;
        [NonSerialized] private Coroutine ambientRoutine;
        [NonSerialized] private string activeAudioKey = "";
        [NonSerialized] private bool hasPendingAudio = false;
        [NonSerialized] private string pendingAudioElem = "";
        [NonSerialized] private string pendingAudioKey = "default";
        [NonSerialized] private int pendingAudioLvl = 0;

        public static BattlefieldAtmosphereEngine EnsureInstance(Transform canvasTransform, Image groundImg = null, Image overlayImg = null)
        {
            if (Instance != null)
            {
                if (!Instance.isInitialized || (groundImg != null && Instance.arenaGroundImage == null))
                {
                    Instance.InitializeLayers(
                        canvasTransform,
                        groundImg != null ? groundImg : Instance.arenaGroundImage,
                        overlayImg != null ? overlayImg : Instance.ambientTintOverlay);
                }
                return Instance;
            }

            var existing = FindObjectOfType<BattlefieldAtmosphereEngine>();
            if (existing != null)
            {
                Instance = existing;
                if (!existing.isInitialized || (groundImg != null && existing.arenaGroundImage == null))
                {
                    existing.InitializeLayers(
                        canvasTransform,
                        groundImg != null ? groundImg : existing.arenaGroundImage,
                        overlayImg != null ? overlayImg : existing.ambientTintOverlay);
                }
                return existing;
            }

            if (canvasTransform == null) return null;

            GameObject rootObj;
            if (overlayImg != null)
            {
                rootObj = overlayImg.gameObject;
            }
            else
            {
                rootObj = new GameObject("EnvironmentAtmosphereOverlay");
                rootObj.transform.SetParent(canvasTransform, false);
                rootObj.transform.SetSiblingIndex(1);
                var rt = rootObj.AddComponent<RectTransform>();
                rt.anchorMin = Vector2.zero;
                rt.anchorMax = Vector2.one;
                rt.sizeDelta = Vector2.zero;
                overlayImg = rootObj.AddComponent<Image>();
                overlayImg.raycastTarget = false;
            }

            var engine = rootObj.AddComponent<BattlefieldAtmosphereEngine>();
            engine.InitializeLayers(canvasTransform, groundImg, overlayImg);
            return engine;
        }

        private void Awake()
        {
            if (Instance == null) Instance = this;
            else if (Instance != this)
            {
                if (Application.isPlaying) Destroy(this);
                else DestroyImmediate(this);
            }
        }

        private void OnEnable()
        {
            if (!isInitialized) return;

            if (hasPendingAudio)
            {
                string pElem = pendingAudioElem;
                string pKey = pendingAudioKey;
                int pLvl = pendingAudioLvl;
                hasPendingAudio = false;
                TransitionToAudio(pElem, pKey, pLvl);
            }

            if (activeChannel != null && activeChannel.obj != null && activeChannel.obj.activeSelf &&
                activeChannel.player != null && !activeChannel.isPreparing && !fadingOutActiveToStatic &&
                !string.IsNullOrEmpty(activeChannel.activePath) && !activeChannel.player.isPlaying)
            {
                activeChannel.lastObservedFrame = -1;
                activeChannel.stallElapsed = 0f;
                activeChannel.player.enabled = true;
                activeChannel.player.isLooping = true;
                if (activeChannel.player.isPrepared)
                {
                    activeChannel.player.Play();
                }
                else
                {
                    activeChannel.player.Prepare();
                }
            }

            if (inactiveChannel != null && inactiveChannel.obj != null && inactiveChannel.obj.activeInHierarchy &&
                inactiveChannel.player != null && !string.IsNullOrEmpty(inactiveChannel.activePath) &&
                (inactiveChannel.needsPrepareOnEnable || (inactiveChannel.isPreparing && !inactiveChannel.player.isPrepared)))
            {
                BeginPrepareChannelUrl(inactiveChannel, inactiveChannel.activePath);
            }
        }

        private void OnDisable()
        {
            if (ambientRoutine != null)
            {
                StopCoroutine(ambientRoutine);
                ambientRoutine = null;
            }
            if (ambientAudioSource != null && ambientAudioSource.isPlaying)
            {
                ambientAudioSource.Stop();
                ambientAudioSource.volume = 0f;
            }
            if (ambientAudioSourceB != null && ambientAudioSourceB.isPlaying)
            {
                ambientAudioSourceB.Stop();
                ambientAudioSourceB.volume = 0f;
            }
            activeAmbientChannel = null;
            if (!string.IsNullOrEmpty(activeAudioKey))
            {
                pendingAudioElem = currentElement ?? "";
                pendingAudioKey = activeAudioKey;
                pendingAudioLvl = Mathf.Max(0, currentLevel);
                hasPendingAudio = true;
            }
        }

        private void OnDestroy()
        {
            if (ambientRoutine != null)
            {
                StopCoroutine(ambientRoutine);
                ambientRoutine = null;
            }
            if (ambientAudioSource != null && ambientAudioSource.isPlaying)
            {
                ambientAudioSource.Stop();
            }
            if (ambientAudioSourceB != null && ambientAudioSourceB.isPlaying)
            {
                ambientAudioSourceB.Stop();
            }
            activeAmbientChannel = null;
            ReleaseChannel(channelA);
            ReleaseChannel(channelB);
            if (Instance == this) Instance = null;
        }

        private void ReleaseChannel(VideoChannel ch)
        {
            if (ch == null) return;
            if (ch.player != null)
            {
                if (ch.frameReadyHandler != null)
                {
                    ch.player.frameReady -= ch.frameReadyHandler;
                    ch.frameReadyHandler = null;
                }
                if (ch.prepareCompletedHandler != null)
                {
                    ch.player.prepareCompleted -= ch.prepareCompletedHandler;
                    ch.prepareCompletedHandler = null;
                }
                if (ch.loopPointHandler != null)
                {
                    ch.player.loopPointReached -= ch.loopPointHandler;
                    ch.loopPointHandler = null;
                }
                if (ch.errorHandler != null)
                {
                    ch.player.errorReceived -= ch.errorHandler;
                    ch.errorHandler = null;
                }
                if (ch.player.isPlaying) ch.player.Stop();
            }
            if (ch.renderTexture != null)
            {
                ch.renderTexture.Release();
                Destroy(ch.renderTexture);
                ch.renderTexture = null;
            }
        }

        private void Start()
        {
            if (!isInitialized || arenaGroundImage == null || arenaGroundImage.sprite == null)
            {
                var canvas = GetComponentInParent<Canvas>();
                Image ground = arenaGroundImage;
                if (ground == null && transform.parent != null)
                {
                    var bgTr = transform.parent.Find("ArenaBackground");
                    if (bgTr != null) ground = bgTr.GetComponent<Image>();
                }
                if (ground == null && canvas != null)
                {
                    var bgTr = canvas.transform.Find("CenterBattleBoard/ArenaBackground");
                    if (bgTr == null) bgTr = canvas.transform.Find("ArenaBackground");
                    if (bgTr != null) ground = bgTr.GetComponent<Image>();
                }
                InitializeLayers(
                    transform.parent != null ? transform.parent : (canvas != null ? canvas.transform : transform),
                    ground,
                    ambientTintOverlay != null ? ambientTintOverlay : GetComponent<Image>());
            }
        }

        public void InitializeLayers(Transform canvasTransform, Image groundImg, Image overlayImg)
        {
            isInitialized = true;
            arenaGroundImage = groundImg;

            // Locate ScreenRootContainer (whole screen) and CenterBattleBoard for continuous Level 3 Screen Shake
            var canvas = GetComponentInParent<Canvas>();
            if (canvas != null)
            {
                var srTr = canvas.transform.Find("ScreenRootContainer");
                if (srTr != null)
                {
                    wholeScreenRect = srTr.GetComponent<RectTransform>();
                }

                var bbTr = canvas.transform.Find("ScreenRootContainer/CenterBattleBoard");
                if (bbTr == null) bbTr = canvas.transform.Find("CenterBattleBoard");
                if (bbTr != null)
                {
                    battleBoardRect = bbTr.GetComponent<RectTransform>();
                    baseBoardPos = battleBoardRect.anchoredPosition;
                }
            }

            if (arenaGroundImage != null)
            {
                baseGroundPos = arenaGroundImage.rectTransform.anchoredPosition;
                arenaGroundImage.color = Color.white;
                if (arenaGroundImage.transform.parent != null && arenaGroundImage.transform.parent.GetComponent<RectMask2D>() == null)
                {
                    arenaGroundImage.transform.parent.gameObject.AddComponent<RectMask2D>();
                }
                if (arenaGroundImage.GetComponent<RectMask2D>() == null)
                {
                    arenaGroundImage.gameObject.AddComponent<RectMask2D>();
                }
                var initialSprite = GetOrLoadGroundSprite("", 0);
                if (initialSprite != null)
                {
                    arenaGroundImage.sprite = initialSprite;
                }

                // 1. Static Ground Crossfade Overlay (index 0)
                var transTr = arenaGroundImage.transform.Find("GroundCrossfadeOverlay");
                if (transTr == null)
                {
                    var transObj = new GameObject("GroundCrossfadeOverlay");
                    transObj.transform.SetParent(arenaGroundImage.transform, false);
                    var rt = transObj.AddComponent<RectTransform>();
                    rt.anchorMin = Vector2.zero;
                    rt.anchorMax = Vector2.one;
                    rt.offsetMin = Vector2.zero;
                    rt.offsetMax = Vector2.zero;
                    transitionGroundImage = transObj.AddComponent<Image>();
                    transitionGroundImage.raycastTarget = false;
                    transitionGroundImage.color = new Color(1f, 1f, 1f, 0f);
                }
                else
                {
                    transitionGroundImage = transTr.GetComponent<Image>();
                    if (transitionGroundImage != null) transitionGroundImage.color = Color.clear;
                }

                // 2. Dual Video Channel System for Zero-Bleed Crossfading & Audio
                channelA = CreateVideoChannel("GroundVideoChannel_A", arenaGroundImage.transform);
                channelB = CreateVideoChannel("GroundVideoChannel_B", arenaGroundImage.transform);
                activeChannel = channelA;
                inactiveChannel = channelB;

                // 3. Soft Elemental Atmospheric Veil above both video channels (masks rapid cuts naturally)
                var veilTr = arenaGroundImage.transform.Find("VideoTransitionVeil");
                if (veilTr == null)
                {
                    var veilObj = new GameObject("VideoTransitionVeil");
                    veilObj.transform.SetParent(arenaGroundImage.transform, false);
                    var vrt = veilObj.AddComponent<RectTransform>();
                    vrt.anchorMin = Vector2.zero;
                    vrt.anchorMax = Vector2.one;
                    vrt.offsetMin = Vector2.zero;
                    vrt.offsetMax = Vector2.zero;
                    transitionVeilImage = veilObj.AddComponent<Image>();
                    transitionVeilImage.raycastTarget = false;
                    transitionVeilImage.color = Color.clear;
                }
                else
                {
                    transitionVeilImage = veilTr.GetComponent<Image>();
                    if (transitionVeilImage != null) transitionVeilImage.color = Color.clear;
                }
                if (transitionVeilImage != null)
                {
                    transitionVeilImage.transform.SetAsLastSibling();
                }

                isVideoCrossfading = false;
                fadingOutActiveToStatic = false;
                isStaticCrossfading = false;
                hasQueuedVideo = false;
                queuedVideoPath = null;
                pendingGroundSprite = initialSprite;
            }

            ambientTintOverlay = overlayImg;
            if (ambientTintOverlay != null)
            {
                ambientTintOverlay.raycastTarget = false;
                ambientTintOverlay.color = Color.clear;
            }

            // Ensure no mouse raycasts are blocked
            var cg = gameObject.GetComponent<CanvasGroup>();
            if (cg == null) cg = gameObject.AddComponent<CanvasGroup>();
            cg.blocksRaycasts = false;
            cg.interactable = false;

            // Remove all obsolete procedural effects/particles/runes/rifts/vignettes
            for (int i = transform.childCount - 1; i >= 0; i--)
            {
                if (Application.isPlaying)
                    Destroy(transform.GetChild(i).gameObject);
                else
                    DestroyImmediate(transform.GetChild(i).gameObject);
            }

            // Initialize dual ambient audio sources for seamless equal-power crossfade looping (zero abrupt cuts or silence gaps)
            if (ambientAudioSource == null)
            {
                ambientAudioSource = gameObject.GetComponent<AudioSource>();
                if (ambientAudioSource == null) ambientAudioSource = gameObject.AddComponent<AudioSource>();
                ambientAudioSource.playOnAwake = false;
                ambientAudioSource.loop = false;
                ambientAudioSource.spatialBlend = 0f;
                ambientAudioSource.volume = 0f;
            }
            if (ambientAudioSourceB == null)
            {
                ambientAudioSourceB = gameObject.AddComponent<AudioSource>();
                ambientAudioSourceB.playOnAwake = false;
                ambientAudioSourceB.loop = false;
                ambientAudioSourceB.spatialBlend = 0f;
                ambientAudioSourceB.volume = 0f;
            }

            // Apply current environment or default (00.jpg)
            var activeEnv = (GameManager.Instance != null) ? GameManager.Instance.activeEnvironment : null;
            currentElement = null;
            currentLevel = -1;
            ApplyEnvironmentProfile(activeEnv);
        }

        private VideoChannel CreateVideoChannel(string name, Transform parent)
        {
            var oldChild = parent.Find(name);
            if (oldChild != null)
            {
                if (Application.isPlaying) Destroy(oldChild.gameObject);
                else DestroyImmediate(oldChild.gameObject);
            }

            var vidObj = new GameObject(name);
            vidObj.transform.SetParent(parent, false);
            var vrt = vidObj.AddComponent<RectTransform>();
            vrt.anchorMin = Vector2.zero;
            vrt.anchorMax = Vector2.one;
            vrt.offsetMin = Vector2.zero;
            vrt.offsetMax = Vector2.zero;

            var rawImg = vidObj.AddComponent<RawImage>();
            rawImg.raycastTarget = false;
            rawImg.color = Color.clear;

            vidObj.SetActive(false);

            var ch = new VideoChannel
            {
                obj = vidObj,
                rect = vrt,
                rawImage = rawImg,
                player = null,
                audio = null,
                renderTexture = null,
                frameReadyHandler = null,
                currentAlpha = 0f,
                targetAlpha = 0f,
                activePath = "",
                isPreparing = false,
                hasRenderedFrame = false,
                prepareElapsed = 0f
            };

            return ch;
        }

        private void EnsureVideoChannelInitialized(VideoChannel ch)
        {
            if (ch == null || ch.player != null) return;

            var audioSrc = ch.obj.GetComponent<AudioSource>() ?? ch.obj.AddComponent<AudioSource>();
            audioSrc.playOnAwake = false;
            audioSrc.loop = true;
            audioSrc.spatialBlend = 0f;
            audioSrc.volume = 0f;

            // Native hardware-decoded video texture (APIOnly) — ZERO intermediate RenderTexture double-scaling or color washout!
            ch.renderTexture = null;

            var player = ch.obj.GetComponent<VideoPlayer>() ?? ch.obj.AddComponent<VideoPlayer>();
            player.enabled = true;
            player.playOnAwake = false;
            player.isLooping = true;
            player.waitForFirstFrame = false; // Avoid blocking native loop wraps on EOF->0 seek
            #if (UNITY_ANDROID || UNITY_IOS) && !UNITY_EDITOR
            player.skipOnDrop = true; // Prevents MediaCodec decoder stalls on mobile
            #else
            player.skipOnDrop = false;
            #endif
            player.sendFrameReadyEvents = false; // Enabled only during initial frame decode, then disabled
            player.renderMode = VideoRenderMode.APIOnly;
            player.targetTexture = null;
            player.audioOutputMode = VideoAudioOutputMode.None;
            player.controlledAudioTrackCount = 0;

            ch.frameReadyHandler = (vp, frameIdx) =>
            {
                if (frameIdx >= 0)
                {
                    if (vp != null && vp.texture != null && ch.rawImage != null && ch.rawImage.texture != vp.texture)
                    {
                        ch.rawImage.texture = vp.texture;
                    }
                    ch.hasRenderedFrame = true;
                    // Turn off per-frame callbacks immediately to prevent MediaCodec/decoder overhead
                    if (vp != null) vp.sendFrameReadyEvents = false;
                }
            };
            player.frameReady += ch.frameReadyHandler;

            ch.prepareCompletedHandler = (vp) =>
            {
                if (vp != null && ch.obj != null && ch.obj.activeSelf)
                {
                    vp.isLooping = true;
                    ch.lastObservedFrame = -1;
                    ch.stallElapsed = 0f;
                    if (vp.texture != null && ch.rawImage != null)
                    {
                        ch.rawImage.texture = vp.texture;
                    }
                    vp.Play();
                }
            };
            player.prepareCompleted += ch.prepareCompletedHandler;

            ch.loopPointHandler = (vp) =>
            {
                // NEVER call vp.time = 0d; vp.Play(); when vp.isLooping == true, or native seamless looping stalls!
                ch.lastObservedFrame = -1;
                ch.stallElapsed = 0f;
                if (vp != null && !vp.isLooping && ch.obj != null && ch.obj.activeSelf && !string.IsNullOrEmpty(ch.activePath))
                {
                    vp.isLooping = true;
                    vp.time = 0d;
                    vp.Play();
                }
            };
            player.loopPointReached += ch.loopPointHandler;

            ch.errorHandler = (vp, msg) =>
            {
                Debug.LogWarning($"[BattlefieldAtmosphereEngine] VideoPlayer error on {ch.activePath}: {msg}");
                ch.isPreparing = false;
            };
            player.errorReceived += ch.errorHandler;

            ch.audio = audioSrc;
            ch.renderTexture = null;
            ch.player = player;
        }

        /// <summary>
        /// Updates the battlefield image and looping video when the environment or level changes.
        /// </summary>
        public void ApplyEnvironmentProfile(EnvironmentCardData env)
        {
            string elem = env != null ? env.element : "";
            int lvl = env != null ? Mathf.Clamp(env.level, 1, 3) : 0;

            bool changed = (elem != currentElement) || (lvl != currentLevel);
            currentElement = elem;
            currentLevel = lvl;

            if (changed)
            {
                if (string.Equals(elem, "Ice", StringComparison.OrdinalIgnoreCase) && lvl == 3)
                {
                    iceShiverTimer = 0f;
                }
                else if (string.Equals(elem, "Water", StringComparison.OrdinalIgnoreCase) && lvl == 3)
                {
                    waterVortexTimer = 0f;
                }
                StartGroundCrossfade(elem);
            }
        }

        private static string[] _cachedExistingEnvFolders = null;
        private static string[] _cachedExistingVideoFolders = null;

        private static string[] GetEnvironmentSearchFolders()
        {
            if (_cachedExistingEnvFolders != null) return _cachedExistingEnvFolders;

            string dataPath = Application.dataPath;
            string[] candidates = new string[]
            {
                Path.Combine(Application.streamingAssetsPath, "Environments"),
                Path.Combine(Application.streamingAssetsPath, "Audio/Environments"),
                @"D:\deck game\UnityGame\Assets\StreamingAssets\Environments",
                @"D:\deck game\Builds\Game_Windows_Exe\MonsterCardGame_Data\StreamingAssets\Environments",
                Path.GetFullPath(Path.Combine(dataPath, "../Environments")),
                Path.GetFullPath(Path.Combine(dataPath, "../../Environments")),
                Path.GetFullPath(Path.Combine(dataPath, "Resources/Environments")),
                Path.GetFullPath(Path.Combine(dataPath, "Resources/Audio/SFX/Environments"))
            };

            var existing = new List<string>(candidates.Length);
            for (int i = 0; i < candidates.Length; i++)
            {
                string folder = candidates[i];
                if (!string.IsNullOrEmpty(folder) && Directory.Exists(folder))
                    existing.Add(folder);
            }
            _cachedExistingEnvFolders = existing.ToArray();
            return _cachedExistingEnvFolders;
        }

        private static string[] GetVideoSearchFolders()
        {
            if (_cachedExistingVideoFolders != null) return _cachedExistingVideoFolders;

            string dataPath = Application.dataPath;
            string[] candidates = new string[]
            {
                Path.Combine(Application.streamingAssetsPath, "Environments/Videos"),
                @"D:\deck game\UnityGame\Assets\StreamingAssets\Environments\Videos",
                @"D:\deck game\Builds\Game_Windows_Exe\MonsterCardGame_Data\StreamingAssets\Environments\Videos",
                Path.Combine(Application.streamingAssetsPath, "Environments"),
                @"D:\deck game\UnityGame\Assets\StreamingAssets\Environments",
                @"D:\deck game\Builds\Game_Windows_Exe\MonsterCardGame_Data\StreamingAssets\Environments",
                Path.GetFullPath(Path.Combine(dataPath, "../Environments/Videos")),
                Path.GetFullPath(Path.Combine(dataPath, "../../Environments/Videos")),
                Path.GetFullPath(Path.Combine(dataPath, "Resources/Environments"))
            };

            var existing = new List<string>(candidates.Length);
            for (int i = 0; i < candidates.Length; i++)
            {
                string folder = candidates[i];
                if (!string.IsNullOrEmpty(folder) && Directory.Exists(folder) && !existing.Contains(folder))
                    existing.Add(folder);
            }
            _cachedExistingVideoFolders = existing.ToArray();
            return _cachedExistingVideoFolders;
        }

        private static string[] GetCandidateNamesForElement(string elem, string key, int lvl = 1)
        {
            if (string.IsNullOrEmpty(elem) || lvl <= 0)
            {
                return new[] { "00", "battlefield", "arena_ground", "ground", "default", "0" };
            }

            string[] baseNames = elem switch
            {
                "Fire" => new[] { "env_fire", "fire", "9989" },
                "Water" => new[] { "env_water", "water", "9990" },
                "Ice" => new[] { "env_ice", "ice", "9991" },
                "Earth" => new[] { "env_earth", "earth", "9992" },
                "Electric" => new[] { "env_electric", "electric", "9993" },
                "Air" => new[] { "env_air", "env_wind", "air", "wind", "9994" },
                "Nature" => new[] { "env_forest", "env_nature", "forest", "nature", "9995" },
                "Forest" => new[] { "env_forest", "env_nature", "forest", "nature", "9995" },
                "Light" => new[] { "env_light", "light", "9996" },
                "Dark" => new[] { "env_dark", "dark", "9997" },
                "Sand" => new[] { "env_desert", "desert", "env_sand", "sand", "10", "450", "00", "battlefield" },
                "Desert" => new[] { "env_desert", "desert", "10", "450", "00", "battlefield" },
                "Arcane" => new[] { "env_desert", "desert", "env_magic", "arcane" },
                _ => new[] { "00", "battlefield", "arena_ground", "ground", "default", "0" }
            };

            var list = new List<string>();

            // For Fire environment, prioritize 01, 02, 03 corresponding to Levels 1, 2, 3
            if (elem == "Fire")
            {
                list.Add($"0{lvl}");
            }

            // Check level-specific names (e.g., env_fire_1, fire_2, env_fire_lvl3, etc.)
            foreach (string b in baseNames)
            {
                list.Add($"{b}_{lvl}");
                list.Add($"{b}_0{lvl}");
                list.Add($"{b}_lvl{lvl}");
                list.Add($"{b}_level{lvl}");
            }

            // Fallback to base element names
            if (elem == "Fire")
            {
                list.Add("01");
            }
            foreach (string b in baseNames)
            {
                list.Add(b);
            }

            return list.ToArray();
        }

        private static readonly HashSet<string> KnownMobileVideoStems = new HashSet<string>(StringComparer.OrdinalIgnoreCase)
        {
            "arena_ground",
            "env_dark_1", "env_dark_2", "env_dark_3",
            "env_desert_1", "env_desert_2", "env_desert_3",
            "env_fire_1", "env_fire_2", "env_fire_3",
            "env_forest_1", "env_forest_2", "env_forest_3",
            "env_ice_1", "env_ice_2", "env_ice_3",
            "env_water_1", "env_water_2", "env_water_3"
        };

        private static Texture2D TryLoadDiskEnvironmentTexture(string elem, string key, int lvl = 1)
        {
            #if (UNITY_ANDROID || UNITY_IOS) && !UNITY_EDITOR
            return null;
            #endif
            string[] folders = GetEnvironmentSearchFolders();
            string[] names = GetCandidateNamesForElement(elem, key, lvl);
            string[] exts = { ".jpg", ".png", ".jpeg", ".webp" };

            foreach (string folder in folders)
            {
                if (string.IsNullOrEmpty(folder) || !Directory.Exists(folder)) continue;
                foreach (string name in names)
                {
                    foreach (string ext in exts)
                    {
                        string fullPath = Path.Combine(folder, name + ext);
                        if (File.Exists(fullPath))
                        {
                            try
                            {
                                byte[] bytes = File.ReadAllBytes(fullPath);
                                if (bytes != null && bytes.Length > 0)
                                {
                                    Texture2D tex = new Texture2D(2, 2, TextureFormat.RGBA32, true);
                                    if (tex.LoadImage(bytes))
                                    {
                                        tex.wrapMode = TextureWrapMode.Clamp;
                                        tex.filterMode = FilterMode.Trilinear;
                                        tex.anisoLevel = 16;
                                        tex.mipMapBias = -0.5f;
                                        tex.Apply(true, false);
                                        return tex;
                                    }
                                }
                            }
                            catch { }
                        }
                    }
                }
            }
            return null;
        }

        private static string TryFindDiskEnvironmentVideo(string elem, string key, int lvl = 1)
        {
            string[] names = GetCandidateNamesForElement(elem, key, lvl);
            #if (UNITY_ANDROID || UNITY_IOS) && !UNITY_EDITOR
            string streamBase = (Application.streamingAssetsPath ?? "").TrimEnd('/');
            if (!string.IsNullOrEmpty(streamBase))
            {
                foreach (string name in names)
                {
                    if (KnownMobileVideoStems.Contains(name))
                    {
                        return $"{streamBase}/Environments/Videos/{name}.mp4";
                    }
                }
            }
            return null;
            #else
            string[] folders = GetVideoSearchFolders();
            string[] videoExts = { ".mp4", ".webm", ".mov" };

            foreach (string folder in folders)
            {
                if (string.IsNullOrEmpty(folder) || !Directory.Exists(folder)) continue;
                foreach (string name in names)
                {
                    foreach (string ext in videoExts)
                    {
                        string fullPath = Path.Combine(folder, name + ext);
                        if (File.Exists(fullPath))
                        {
                            return fullPath;
                        }
                    }
                }
            }

            return null;
            #endif
        }

        private static string TryFindDiskEnvironmentAudio(string elem, string key, int lvl = 1)
        {
            #if (UNITY_ANDROID || UNITY_IOS) && !UNITY_EDITOR
            return null;
            #else
            string[] folders = GetEnvironmentSearchFolders();
            string[] names = GetCandidateNamesForElement(elem, key, lvl);
            string[] audioExts = { ".wav", ".mp3", ".ogg" };

            foreach (string folder in folders)
            {
                if (string.IsNullOrEmpty(folder) || !Directory.Exists(folder)) continue;
                foreach (string name in names)
                {
                    foreach (string ext in audioExts)
                    {
                        string fullPath = Path.Combine(folder, name + ext);
                        if (File.Exists(fullPath))
                        {
                            return fullPath;
                        }
                    }
                }
            }

            return null;
            #endif
        }

        public static Sprite GetOrLoadGroundSprite(string elem, int lvl = 1)
        {
            string baseKey = elem switch
            {
                "Fire" => "fire",
                "Water" => "water",
                "Ice" => "ice",
                "Earth" => "earth",
                "Electric" => "electric",
                "Air" => "wind",
                "Nature" => "forest",
                "Forest" => "forest",
                "Light" => "light",
                "Dark" => "dark",
                "Mecha" => "mecha",
                "Undead" => "ghost",
                "Sand" => "desert",
                "Desert" => "desert",
                "Arcane" => "desert",
                _ => "default"
            };

            string cacheKey = (baseKey == "default" || lvl <= 0) ? "default" : $"{baseKey}_{Mathf.Clamp(lvl, 1, 3)}";

            if (envSpriteCache.TryGetValue(cacheKey, out var cached) && cached != null)
            {
                return cached;
            }

            // 1. At runtime, allow external disk/StreamingAssets overrides first.
            // In Editor/scene-baking mode, prefer Resources GUID references to keep scene files lightweight.
            if (Application.isPlaying)
            {
                Texture2D diskTex = TryLoadDiskEnvironmentTexture(elem, baseKey, lvl);
                if (diskTex == null && baseKey != "default")
                {
                    diskTex = TryLoadDiskEnvironmentTexture("", "default", 0);
                }
                if (diskTex != null)
                {
                    var diskSp = Sprite.Create(diskTex, new Rect(0, 0, diskTex.width, diskTex.height), new Vector2(0.5f, 0.5f));
                    envSpriteCache[cacheKey] = diskSp;
                    return diskSp;
                }
            }

            // 2. Built-in Resources (supports level-specific Fire textures 01/02/03 as well as env_<element>)
            Texture2D tex = null;
            if (baseKey == "default" || lvl <= 0)
            {
                tex = Resources.Load<Texture2D>("arena_ground") ?? Resources.Load<Texture2D>("Environments/00");
            }
            else
            {
                if (baseKey == "fire")
                {
                    tex = Resources.Load<Texture2D>($"Environments/0{Mathf.Clamp(lvl, 1, 3)}")
                          ?? Resources.Load<Texture2D>("Environments/01");
                }
                if (tex == null)
                {
                    tex = Resources.Load<Texture2D>($"Environments/env_{baseKey}_{Mathf.Clamp(lvl, 1, 3)}")
                          ?? Resources.Load<Texture2D>($"Environments/env_{baseKey}")
                          ?? Resources.Load<Texture2D>("arena_ground");
                }
            }

            if (tex != null)
            {
                var sp = Sprite.Create(tex, new Rect(0, 0, tex.width, tex.height), new Vector2(0.5f, 0.5f));
                envSpriteCache[cacheKey] = sp;
                return sp;
            }
            return null;
        }

        private static Color ComputeTransitionVeilColor(string elem)
        {
            if (string.IsNullOrEmpty(elem))
            {
                return new Color(0.10f, 0.12f, 0.18f, 1f);
            }
            Color elemAtmos = MonsterArtLoader.GetEnvironmentAtmosphereColor(elem);
            // Deep atmospheric haze keeps the dissolve organic without washing out or flashing white
            return Color.Lerp(elemAtmos, new Color(0.08f, 0.09f, 0.14f, 1f), 0.52f);
        }

        public void StartGroundCrossfade(string elem)
        {
            if (arenaGroundImage == null) return;

            int lvl = string.IsNullOrEmpty(elem) ? 0 : Mathf.Clamp(currentLevel, 1, 3);
            string key = string.IsNullOrEmpty(elem) ? "default" : elem.ToLowerInvariant();

            var newSprite = GetOrLoadGroundSprite(elem, lvl);
            pendingGroundSprite = newSprite;
            Color veilCol = ComputeTransitionVeilColor(elem);

            string videoPath = TryFindDiskEnvironmentVideo(elem, key, lvl);
            if (string.IsNullOrEmpty(videoPath))
            {
                // Static-only ground: crossfade cleanly without an abrupt sprite snap
                bool hasLiveVideo = activeChannel != null && activeChannel.obj != null && activeChannel.obj.activeSelf && activeChannel.currentAlpha > 0.05f;
                if (!hasLiveVideo && newSprite != null && arenaGroundImage.sprite != newSprite)
                {
                    if (transitionGroundImage != null && arenaGroundImage.sprite != null)
                    {
                        transitionGroundImage.sprite = arenaGroundImage.sprite;
                        transitionGroundImage.color = Color.white;
                        transitionGroundImage.transform.SetSiblingIndex(0);
                        isStaticCrossfading = true;
                        staticFadeProgress = 0f;
                        transitionVeilColor = veilCol;
                    }
                    arenaGroundImage.sprite = newSprite;
                    arenaGroundImage.color = Color.white;
                }
            }

            TransitionToVideo(videoPath, veilCol);
            TransitionToAudio(elem, key, lvl);
        }

        private void TransitionToAudio(string elem, string key, int lvl)
        {
            if (!gameObject.activeInHierarchy)
            {
                hasPendingAudio = true;
                pendingAudioElem = elem;
                pendingAudioKey = key;
                pendingAudioLvl = lvl;
                activeAudioKey = "";
                return;
            }

            hasPendingAudio = false;
            string audioKey = $"{elem}_{lvl}";
            if (audioKey == activeAudioKey) return;
            activeAudioKey = audioKey;

            if (ambientRoutine != null)
            {
                StopCoroutine(ambientRoutine);
                ambientRoutine = null;
            }

            ambientRoutine = StartCoroutine(TransitionAudioRoutine(elem, key, lvl));
        }

        private IEnumerator TransitionAudioRoutine(string elem, string key, int lvl)
        {
            if (ambientAudioSource == null) yield break;

            // 1. Smoothly fade out any currently playing ambient channel(s)
            bool anyPlaying = (ambientAudioSource != null && ambientAudioSource.isPlaying && ambientAudioSource.volume > 0f)
                           || (ambientAudioSourceB != null && ambientAudioSourceB.isPlaying && ambientAudioSourceB.volume > 0f);
            if (anyPlaying)
            {
                float fadeOutTime = 0.85f;
                float startVolA = ambientAudioSource != null ? ambientAudioSource.volume : 0f;
                float startVolB = ambientAudioSourceB != null ? ambientAudioSourceB.volume : 0f;
                float elapsed = 0f;
                while (elapsed < fadeOutTime)
                {
                    elapsed += Time.deltaTime;
                    float k = 1f - Mathf.Clamp01(elapsed / fadeOutTime);
                    if (ambientAudioSource != null) ambientAudioSource.volume = startVolA * k;
                    if (ambientAudioSourceB != null) ambientAudioSourceB.volume = startVolB * k;
                    yield return null;
                }
                if (ambientAudioSource != null) { ambientAudioSource.Stop(); ambientAudioSource.volume = 0f; }
                if (ambientAudioSourceB != null) { ambientAudioSourceB.Stop(); ambientAudioSourceB.volume = 0f; }
                activeAmbientChannel = null;
            }

            AudioClip clip = null;

            // 2. Look for disk audio (.wav, .mp3, .ogg) in StreamingAssets / Environments
            string filePath = TryFindDiskEnvironmentAudio(elem, key, lvl);
            if (!string.IsNullOrEmpty(filePath))
            {
                AudioType audioType = AudioType.UNKNOWN;
                string ext = Path.GetExtension(filePath).ToLowerInvariant();
                if (ext == ".wav") audioType = AudioType.WAV;
                else if (ext == ".mp3") audioType = AudioType.MPEG;
                else if (ext == ".ogg") audioType = AudioType.OGGVORBIS;

                string uri = "file:///" + filePath.Replace('\\', '/');
                using (var uwr = UnityWebRequestMultimedia.GetAudioClip(uri, audioType))
                {
                    yield return uwr.SendWebRequest();
                    if (uwr.result == UnityWebRequest.Result.Success)
                    {
                        clip = DownloadHandlerAudioClip.GetContent(uwr);
                        if (clip != null)
                        {
                            clip.name = Path.GetFileNameWithoutExtension(filePath);
                            Debug.Log($"[BattlefieldAtmosphereEngine] Loaded ambient audio: {filePath} ({clip.length:F1}s)");
                        }
                    }
                    else
                    {
                        Debug.LogWarning($"[BattlefieldAtmosphereEngine] Audio load error {uri}: {uwr.error}");
                    }
                }
            }

            // 3. Fallback to Resources
            if (clip == null)
            {
                string[] candidates = GetCandidateNamesForElement(elem, key, lvl);
                foreach (var c in candidates)
                {
                    clip = Resources.Load<AudioClip>($"Audio/SFX/Environments/{c}")
                        ?? Resources.Load<AudioClip>($"Environments/{c}");
                    if (clip != null) break;
                }
            }

            if (clip == null) yield break;

            // 4. Seamless Dual-Channel Equal-Power Crossfade Loop (zero abrupt stops, zero silence gaps!)
            if (ambientAudioSourceB == null)
            {
                ambientAudioSourceB = gameObject.AddComponent<AudioSource>();
                ambientAudioSourceB.playOnAwake = false;
                ambientAudioSourceB.loop = false;
                ambientAudioSourceB.spatialBlend = 0f;
                ambientAudioSourceB.volume = 0f;
            }

            AudioSource cur = ambientAudioSource;
            AudioSource next = ambientAudioSourceB;
            float crossfade = Mathf.Clamp(Mathf.Max(1.5f, ambientFadeDuration), 0.6f, Mathf.Max(0.6f, clip.length * 0.35f));

            // Initial gentle fade-in
            cur.clip = clip;
            cur.time = 0f;
            cur.volume = 0f;
            cur.Play();
            activeAmbientChannel = cur;

            float introFade = Mathf.Min(1.2f, crossfade);
            float t = 0f;
            while (t < introFade && cur.isPlaying)
            {
                t += Time.deltaTime;
                cur.volume = Mathf.Lerp(0f, GetTargetAmbientVolume(), Mathf.Clamp01(t / introFade));
                yield return null;
            }
            cur.volume = GetTargetAmbientVolume();

            while (true)
            {
                // Track actual AudioSource playback time so pauses/frame-drops never cause premature/late cuts
                float triggerTime = Mathf.Max(0.2f, clip.length - crossfade);
                while (cur.isPlaying && cur.time < triggerTime)
                {
                    cur.volume = GetTargetAmbientVolume();
                    yield return null;
                }

                // Start next channel from 0s and equal-power crossfade smoothly into it
                next.clip = clip;
                next.time = 0f;
                next.volume = 0f;
                next.Play();
                activeAmbientChannel = next;

                float cf = 0f;
                while (cf < crossfade)
                {
                    cf += Time.deltaTime;
                    float p = Mathf.Clamp01(cf / crossfade);
                    float targetVol = GetTargetAmbientVolume();
                    // Equal-power sin/cos curve keeps perceived loudness 100% constant across the seam
                    cur.volume = targetVol * Mathf.Cos(p * Mathf.PI * 0.5f);
                    next.volume = targetVol * Mathf.Sin(p * Mathf.PI * 0.5f);
                    yield return null;
                }

                cur.Stop();
                cur.volume = 0f;
                next.volume = GetTargetAmbientVolume();

                // Swap channels for the next seamless cycle
                var tmp = cur;
                cur = next;
                next = tmp;
            }
        }

        private float GetTargetAmbientVolume()
        {
            var sm = MonsterCardGame.Audio.SoundManager.Instance;
            return sm != null ? sm.EffectiveAmbientVolume : ambientVolume;
        }

        public void ApplyLiveAmbientVolume()
        {
            float target = GetTargetAmbientVolume();
            if (activeAmbientChannel != null && activeAmbientChannel.isPlaying)
            {
                activeAmbientChannel.volume = target;
            }
            else if (ambientAudioSource != null && ambientAudioSource.isPlaying)
            {
                ambientAudioSource.volume = target;
            }
            else if (ambientAudioSourceB != null && ambientAudioSourceB.isPlaying)
            {
                ambientAudioSourceB.volume = target;
            }
        }

        private void EnforceChannelSiblingOrder()
        {
            if (transitionGroundImage != null) transitionGroundImage.transform.SetSiblingIndex(0);
            if (activeChannel != null && activeChannel.obj != null) activeChannel.obj.transform.SetSiblingIndex(1);
            if (inactiveChannel != null && inactiveChannel.obj != null) inactiveChannel.obj.transform.SetSiblingIndex(2);
            if (transitionVeilImage != null) transitionVeilImage.transform.SetAsLastSibling();
        }

        private void StopChannelImmediate(VideoChannel ch)
        {
            if (ch == null) return;
            ch.isPreparing = false;
            ch.needsPrepareOnEnable = false;
            ch.hasRenderedFrame = false;
            ch.prepareElapsed = 0f;
            ch.currentAlpha = 0f;
            ch.targetAlpha = 0f;
            ch.activePath = "";
            if (ch.player != null && ch.player.isPlaying)
            {
                ch.player.Stop();
            }
            if (ch.rawImage != null)
            {
                ch.rawImage.color = Color.clear;
            }
            if (ch.rect != null)
            {
                ch.rect.localScale = Vector3.one;
            }
            if (ch.obj != null)
            {
                ch.obj.SetActive(false);
            }
        }

        private void TransitionToVideo(string videoPath, Color veilCol)
        {
            if (channelA == null || channelB == null) return;

            // 1. Transitioning to a static-only environment (no video)
            if (string.IsNullOrEmpty(videoPath))
            {
                hasQueuedVideo = false;
                queuedVideoPath = null;
                isVideoCrossfading = false;
                if (inactiveChannel != null) StopChannelImmediate(inactiveChannel);

                // Update underlying static sprite safely behind the opaque active video before fading down
                if (pendingGroundSprite != null && arenaGroundImage != null)
                {
                    arenaGroundImage.sprite = pendingGroundSprite;
                    arenaGroundImage.color = Color.white;
                }

                if (activeChannel != null && activeChannel.obj != null && activeChannel.obj.activeSelf && activeChannel.currentAlpha > 0.001f)
                {
                    fadingOutActiveToStatic = true;
                    videoFadeProgress = 0f;
                    transitionVeilColor = veilCol;
                }
                else
                {
                    fadingOutActiveToStatic = false;
                    if (activeChannel != null) StopChannelImmediate(activeChannel);
                }
                return;
            }

            // 2. If requested video is already playing solidly as the active channel and no switch is queued
            if (!isVideoCrossfading && !fadingOutActiveToStatic &&
                (inactiveChannel == null || !inactiveChannel.isPreparing) &&
                activeChannel != null && activeChannel.player != null &&
                activeChannel.activePath == videoPath && activeChannel.player.isPlaying)
            {
                activeChannel.currentAlpha = 1f;
                activeChannel.targetAlpha = 1f;
                if (activeChannel.rawImage != null) activeChannel.rawImage.color = Color.white;
                if (activeChannel.rect != null) activeChannel.rect.localScale = Vector3.one;
                hasQueuedVideo = false;
                queuedVideoPath = null;
                return;
            }

            // 3. Handle rapid environment switching while another video crossfade is in flight
            if (isVideoCrossfading && inactiveChannel != null)
            {
                if (inactiveChannel.activePath == videoPath)
                {
                    hasQueuedVideo = false;
                    queuedVideoPath = null;
                    return;
                }

                if (inactiveChannel.currentAlpha < 0.22f)
                {
                    // Incoming video has barely appeared; cleanly cancel it while activeChannel stays 1.0f underneath
                    isVideoCrossfading = false;
                    StopChannelImmediate(inactiveChannel);
                }
                else
                {
                    // Queue newest video so the current blend completes gracefully without any cut or card flash
                    queuedVideoPath = videoPath;
                    queuedVeilColor = veilCol;
                    hasQueuedVideo = true;
                    return;
                }
            }

            // If we were fading out to static and a new video was selected, cancel static fade-out cleanly
            fadingOutActiveToStatic = false;
            if (activeChannel != null && activeChannel.obj != null && activeChannel.obj.activeSelf && activeChannel.player != null && activeChannel.player.isPlaying)
            {
                activeChannel.currentAlpha = 1f;
                activeChannel.targetAlpha = 1f;
                if (activeChannel.rawImage != null) activeChannel.rawImage.color = Color.white;
                if (activeChannel.rect != null) activeChannel.rect.localScale = Vector3.one;
            }

            // 4. Prepare the incoming channel silently (alpha = 0) until its first frame is rendered
            var incoming = inactiveChannel;
            if (incoming == null) return;

            if (incoming.isPreparing && incoming.activePath == videoPath)
            {
                transitionVeilColor = veilCol;
                return;
            }

            try
            {
                EnsureVideoChannelInitialized(incoming);
                incoming.activePath = videoPath;
                incoming.currentAlpha = 0f;
                incoming.targetAlpha = 0f;
                incoming.rawImage.color = new Color(1f, 1f, 1f, 0f);
                if (incoming.rect != null) incoming.rect.localScale = Vector3.one * IncomingStartScale;
                incoming.audio.volume = 0f;
                incoming.isPreparing = true;
                incoming.hasRenderedFrame = false;
                incoming.prepareElapsed = 0f;
                incoming.lastObservedFrame = -1;
                incoming.stallElapsed = 0f;
                incoming.stallRecoverAttempts = 0;
                transitionVeilColor = veilCol;

                incoming.obj.SetActive(true);
                EnforceChannelSiblingOrder();

                incoming.player.Stop();
                incoming.hasRenderedFrame = false;

                BeginPrepareChannelUrl(incoming, videoPath);
            }
            catch (Exception ex)
            {
                Debug.LogWarning($"[BattlefieldAtmosphereEngine] Video crossfade error: {ex.Message}");
                StopChannelImmediate(incoming);
            }
        }

        private void BeginPrepareChannelUrl(VideoChannel ch, string playableUrl)
        {
            if (ch == null || ch.player == null || string.IsNullOrEmpty(playableUrl)) return;
            ch.player.enabled = true;
            ch.hasRenderedFrame = false;
            ch.lastObservedFrame = -1;
            ch.stallElapsed = 0f;
            ch.prepareElapsed = 0f;
            ch.player.source = VideoSource.Url;
            ch.player.url = playableUrl;
            ch.player.isLooping = true;
            #if (UNITY_ANDROID || UNITY_IOS) && !UNITY_EDITOR
            ch.player.skipOnDrop = true;
            #else
            ch.player.skipOnDrop = false;
            #endif
            ch.player.renderMode = VideoRenderMode.APIOnly;
            ch.player.targetTexture = null;

            if (!gameObject.activeInHierarchy || ch.obj == null || !ch.obj.activeInHierarchy)
            {
                // Never call VideoPlayer.Prepare() or StartCoroutine() while parent container is inactive!
                ch.isPreparing = true;
                ch.needsPrepareOnEnable = true;
                return;
            }

            ch.needsPrepareOnEnable = false;

            #if UNITY_ANDROID && !UNITY_EDITOR
            if (playableUrl.Contains("://"))
            {
                if (androidExtractRoutine != null)
                {
                    StopCoroutine(androidExtractRoutine);
                    androidExtractRoutine = null;
                }
                androidExtractRoutine = StartCoroutine(ExtractAndPlayAndroidVideoRoutine(ch, playableUrl));
                return;
            }
            #endif

            ch.player.Stop();
            ch.player.sendFrameReadyEvents = true; // Auto-disabled inside frameReadyHandler after frame 0
            ch.player.Prepare(); // prepareCompleted handler starts Play() cleanly with zero race
        }

        private IEnumerator ExtractAndPlayAndroidVideoRoutine(VideoChannel ch, string jarUri)
        {
            string fileName = Path.GetFileName(jarUri);
            string cacheDir = Path.Combine(Application.persistentDataPath, "env_videos_v2");
            string localPath = Path.Combine(cacheDir, fileName);

            bool needExtract = true;
            try
            {
                if (!Directory.Exists(cacheDir)) Directory.CreateDirectory(cacheDir);
                if (File.Exists(localPath) && new FileInfo(localPath).Length > 10240)
                {
                    needExtract = false;
                }
            }
            catch { }

            if (needExtract)
            {
                using (var req = UnityWebRequest.Get(jarUri))
                {
                    yield return req.SendWebRequest();
                    if (req.result == UnityWebRequest.Result.Success && req.downloadHandler != null && req.downloadHandler.data != null && req.downloadHandler.data.Length > 10240)
                    {
                        try
                        {
                            File.WriteAllBytes(localPath, req.downloadHandler.data);
                        }
                        catch (Exception ex)
                        {
                            Debug.LogWarning($"[BattlefieldAtmosphereEngine] Failed caching Android video {fileName}: {ex.Message}");
                            localPath = jarUri;
                        }
                    }
                    else
                    {
                        Debug.LogWarning($"[BattlefieldAtmosphereEngine] Android video extract error ({jarUri}): {req.error}");
                        localPath = jarUri;
                    }
                }
            }

            androidExtractRoutine = null;
            if (ch != null && ch.obj != null && ch.obj.activeSelf && ch.activePath == jarUri)
            {
                BeginPrepareChannelUrl(ch, localPath);
            }
        }

        private void CompleteIncomingVideoCrossfade()
        {
            if (inactiveChannel == null) return;

            inactiveChannel.currentAlpha = 1f;
            inactiveChannel.targetAlpha = 1f;
            if (inactiveChannel.rawImage != null) inactiveChannel.rawImage.color = Color.white;
            if (inactiveChannel.rect != null) inactiveChannel.rect.localScale = Vector3.one;
            if (transitionVeilImage != null) transitionVeilImage.color = Color.clear;

            // Safely sync static sprite only after incoming video covers 100% of the arena
            if (pendingGroundSprite != null && arenaGroundImage != null)
            {
                arenaGroundImage.sprite = pendingGroundSprite;
                arenaGroundImage.color = Color.white;
            }

            var outgoing = activeChannel;
            activeChannel = inactiveChannel;
            inactiveChannel = outgoing;

            if (outgoing != null)
            {
                StopChannelImmediate(outgoing);
            }

            EnforceChannelSiblingOrder();
            isVideoCrossfading = false;

            if (hasQueuedVideo)
            {
                string nextPath = queuedVideoPath;
                Color nextVeil = queuedVeilColor;
                hasQueuedVideo = false;
                queuedVideoPath = null;
                TransitionToVideo(nextPath, nextVeil);
            }
        }

        private void UpdateVideoAndGroundTransitions(float dt)
        {
            // 1. Check if incoming video finished preparing and delivered its first rendered frame
            if (inactiveChannel != null && inactiveChannel.isPreparing && inactiveChannel.player != null)
            {
                if (inactiveChannel.needsPrepareOnEnable && inactiveChannel.obj != null && inactiveChannel.obj.activeInHierarchy)
                {
                    BeginPrepareChannelUrl(inactiveChannel, inactiveChannel.activePath);
                }

                inactiveChannel.prepareElapsed += dt;
                bool frameDecoded = inactiveChannel.player.isPrepared &&
                                    (inactiveChannel.hasRenderedFrame || inactiveChannel.player.frame >= 1);

                if (frameDecoded)
                {
                    if (inactiveChannel.player.texture != null && inactiveChannel.rawImage != null)
                        inactiveChannel.rawImage.texture = inactiveChannel.player.texture;
                    inactiveChannel.isPreparing = false;
                    inactiveChannel.targetAlpha = 1f;
                    EnforceChannelSiblingOrder();
                    isVideoCrossfading = true;
                    fadingOutActiveToStatic = false;
                    videoFadeProgress = 0f;
                }
                else if (inactiveChannel.prepareElapsed > 5.5f)
                {
                    // Timeout safeguard if an external video fails to decode
                    Debug.LogWarning($"[BattlefieldAtmosphereEngine] Video prepare timeout: {inactiveChannel.activePath}");
                    StopChannelImmediate(inactiveChannel);
                }
            }

            // 1.5 Active Video Loop & Stall Watchdog (non-intrusive unless player stops or freezes >= 3.5s)
            if (activeChannel != null && activeChannel.obj != null && activeChannel.obj.activeSelf &&
                activeChannel.player != null && !activeChannel.isPreparing && !fadingOutActiveToStatic &&
                !string.IsNullOrEmpty(activeChannel.activePath))
            {
                if (activeChannel.player.isPrepared)
                {
                    long curFrame = activeChannel.player.frame;
                    if (activeChannel.player.isPlaying)
                    {
                        if (activeChannel.player.texture != null && activeChannel.rawImage != null &&
                            activeChannel.rawImage.texture != activeChannel.player.texture)
                        {
                            activeChannel.rawImage.texture = activeChannel.player.texture;
                        }
                        if (curFrame != activeChannel.lastObservedFrame && curFrame >= 0)
                        {
                            activeChannel.lastObservedFrame = curFrame;
                            activeChannel.stallElapsed = 0f;
                            activeChannel.stallRecoverAttempts = 0;
                        }
                        else
                        {
                            activeChannel.stallElapsed += dt;
                            if (activeChannel.stallElapsed >= 3.5f)
                            {
                                activeChannel.stallElapsed = 0f;
                                activeChannel.lastObservedFrame = -1;
                                activeChannel.stallRecoverAttempts++;
                                activeChannel.player.isLooping = true;
                                if (activeChannel.stallRecoverAttempts <= 2)
                                {
                                    activeChannel.player.time = 0d;
                                    activeChannel.player.Play();
                                }
                                else
                                {
                                    string currentUrl = activeChannel.player.url;
                                    activeChannel.stallRecoverAttempts = 0;
                                    activeChannel.player.Stop();
                                    activeChannel.player.url = currentUrl;
                                    activeChannel.player.Prepare();
                                }
                            }
                        }
                    }
                    else
                    {
                        // Video stopped playing unexpectedly (e.g. a mobile decoder dropped out at EOF)
                        activeChannel.stallElapsed += dt;
                        if (activeChannel.stallElapsed >= 0.45f)
                        {
                            activeChannel.stallElapsed = 0f;
                            activeChannel.lastObservedFrame = -1;
                            activeChannel.stallRecoverAttempts++;
                            activeChannel.player.isLooping = true;
                            if (activeChannel.stallRecoverAttempts <= 2)
                            {
                                if (activeChannel.player.length > 0.5d && activeChannel.player.time >= activeChannel.player.length - 0.25d)
                                {
                                    activeChannel.player.time = 0d;
                                }
                                activeChannel.player.Play();
                            }
                            else
                            {
                                string currentUrl = activeChannel.player.url;
                                activeChannel.stallRecoverAttempts = 0;
                                activeChannel.player.Stop();
                                activeChannel.player.url = currentUrl;
                                activeChannel.player.Prepare();
                            }
                        }
                    }
                }
            }

            float veilAlpha = 0f;

            // 2. SmoothStep Video-to-Video Dissolve (incoming 0->1 ON TOP while outgoing stays solid 1.0 underneath)
            if (isVideoCrossfading && inactiveChannel != null)
            {
                float speedMult = hasQueuedVideo ? 2.2f : 1.0f;
                videoFadeProgress = Mathf.MoveTowards(videoFadeProgress, 1f, dt * speedMult / CrossfadeDuration);

                // Smooth Hermite S-curve removes linear start/stop abruptness
                float u = videoFadeProgress * videoFadeProgress * (3f - 2f * videoFadeProgress);
                float scaleEase = 1f - Mathf.Pow(1f - videoFadeProgress, 3f);

                inactiveChannel.currentAlpha = u;
                if (inactiveChannel.rawImage != null)
                {
                    inactiveChannel.rawImage.color = new Color(1f, 1f, 1f, u);
                }
                if (inactiveChannel.rect != null)
                {
                    inactiveChannel.rect.localScale = Vector3.one * Mathf.Lerp(IncomingStartScale, 1f, scaleEase);
                }

                // Keep activeChannel at 100% solid alpha so underlying static card sprite never leaks through!
                if (activeChannel != null && activeChannel.obj != null && activeChannel.obj.activeSelf)
                {
                    activeChannel.currentAlpha = 1f;
                    if (activeChannel.rawImage != null) activeChannel.rawImage.color = Color.white;
                }

                veilAlpha = Mathf.Max(veilAlpha, Mathf.Pow(Mathf.Sin(u * Mathf.PI), 1.35f) * VeilPeakAlpha);

                if (videoFadeProgress >= 1f)
                {
                    CompleteIncomingVideoCrossfade();
                    veilAlpha = 0f;
                }
            }
            // 3. Video-to-Static Dissolve (when switching from a video environment to a static-image environment)
            else if (fadingOutActiveToStatic && activeChannel != null)
            {
                videoFadeProgress = Mathf.MoveTowards(videoFadeProgress, 1f, dt / CrossfadeDuration);
                float u = videoFadeProgress * videoFadeProgress * (3f - 2f * videoFadeProgress);
                float outAlpha = 1f - u;

                activeChannel.currentAlpha = outAlpha;
                if (activeChannel.rawImage != null)
                {
                    activeChannel.rawImage.color = new Color(1f, 1f, 1f, outAlpha);
                }
                veilAlpha = Mathf.Max(veilAlpha, Mathf.Pow(Mathf.Sin(u * Mathf.PI), 1.35f) * (VeilPeakAlpha * 0.85f));

                if (videoFadeProgress >= 1f)
                {
                    fadingOutActiveToStatic = false;
                    StopChannelImmediate(activeChannel);
                    veilAlpha = 0f;
                }
            }

            // 4. Static-to-Static Dissolve (Air / Earth / Electric / Light)
            if (isStaticCrossfading && transitionGroundImage != null)
            {
                staticFadeProgress = Mathf.MoveTowards(staticFadeProgress, 1f, dt / CrossfadeDuration);
                float u = staticFadeProgress * staticFadeProgress * (3f - 2f * staticFadeProgress);
                transitionGroundImage.color = new Color(1f, 1f, 1f, 1f - u);
                veilAlpha = Mathf.Max(veilAlpha, Mathf.Pow(Mathf.Sin(u * Mathf.PI), 1.35f) * (VeilPeakAlpha * 0.75f));

                if (staticFadeProgress >= 1f)
                {
                    isStaticCrossfading = false;
                    transitionGroundImage.color = Color.clear;
                    transitionGroundImage.sprite = null;
                }
            }

            if (transitionVeilImage != null)
            {
                if (veilAlpha > 0.001f)
                {
                    transitionVeilImage.transform.SetAsLastSibling();
                    transitionVeilImage.color = new Color(transitionVeilColor.r, transitionVeilColor.g, transitionVeilColor.b, veilAlpha);
                }
                else if (transitionVeilImage.color.a > 0f)
                {
                    transitionVeilImage.color = Color.clear;
                }
            }
        }

        public void TriggerActionPulse(Color pulseColor, float intensity = 1.0f)
        {
            // Procedural overlays remain disabled so the painted artwork and video loop are 100% pure.
        }

        private void Update()
        {
            float dt = Time.unscaledDeltaTime;

            if (arenaGroundImage != null)
            {
                arenaGroundImage.color = Color.white;
            }

            if (ambientTintOverlay != null && ambientTintOverlay.color.a > 0f)
            {
                ambientTintOverlay.color = Color.clear;
            }

            // 1. Zero-Bleed Cinematic Dual-Channel Video & Ground Crossfade
            UpdateVideoAndGroundTransitions(dt);

            // 2. Level 3 Cataclysm Continuous Screen Tremor / Ice Shiver / Water Vortex
            if (currentLevel == 3)
            {
                shakeIntensity = Mathf.MoveTowards(shakeIntensity, 1f, dt * 2.2f);
                if (string.Equals(currentElement, "Ice", StringComparison.OrdinalIgnoreCase))
                {
                    iceShiverTimer += dt;
                }
                else if (string.Equals(currentElement, "Water", StringComparison.OrdinalIgnoreCase))
                {
                    waterVortexTimer += dt;
                }
            }
            else
            {
                shakeIntensity = Mathf.MoveTowards(shakeIntensity, 0f, dt * 3.5f);
                iceShiverTimer = 0f;
                waterVortexTimer = 0f;
            }

            float groundShakeX = 0f;
            float groundShakeY = 0f;

            if (shakeIntensity > 0.001f)
            {
                float t = Time.time;
                float shakeOffsetX = 0f;
                float shakeOffsetY = 0f;

                if (string.Equals(currentElement, "Ice", StringComparison.OrdinalIgnoreCase))
                {
                    // === ICE CATACLYSM: 3s Subtle Shiver / 5s Calm Rest Cadence ===
                    const float ShiverDuration = 3.0f;
                    const float RestDuration = 5.0f;
                    const float CycleDuration = ShiverDuration + RestDuration; // 3s shiver + 5s calm = 8s
                    float cyclePos = iceShiverTimer % CycleDuration;

                    if (cyclePos < ShiverDuration)
                    {
                        float envelope;
                        if (cyclePos < 0.3f)
                            envelope = cyclePos / 0.3f;
                        else if (cyclePos > (ShiverDuration - 0.3f))
                            envelope = (ShiverDuration - cyclePos) / 0.3f;
                        else
                            envelope = 1.0f;

                        float spasmPulse = 0.80f + 0.20f * Mathf.Abs(Mathf.Sin(iceShiverTimer * 10f));
                        float shiverJitterX = Mathf.Sin(t * 58f) * 0.70f + Mathf.Sin(t * 41f) * 0.30f;
                        float shiverJitterY = Mathf.Cos(t * 64f) * 0.70f + Mathf.Cos(t * 47f) * 0.30f;
                        float microNoiseX = (Mathf.PerlinNoise(t * 50f, 0f) - 0.5f) * 2f;
                        float microNoiseY = (Mathf.PerlinNoise(0f, t * 50f) - 0.5f) * 2f;

                        float totalPower = envelope * spasmPulse * shakeIntensity;
                        shakeOffsetX = (shiverJitterX * 0.85f + microNoiseX * 0.55f) * totalPower;
                        shakeOffsetY = (shiverJitterY * 0.70f + microNoiseY * 0.45f) * totalPower;
                    }
                }
                else if (string.Equals(currentElement, "Water", StringComparison.OrdinalIgnoreCase))
                {
                    // === WATER CATACLYSM: Gentle Ground Orbital Sway + Periodic Tidal Pulse ===
                    float orbitSpeed = 1.8f;
                    float orbitX = Mathf.Cos(waterVortexTimer * orbitSpeed) * 1.6f;
                    float orbitY = Mathf.Sin(waterVortexTimer * orbitSpeed) * 1.2f;

                    const float SurgeCadence = 5.0f;
                    const float SurgeDuration = 1.2f;
                    float surgeCycle = waterVortexTimer % SurgeCadence;

                    float surgePower = 0f;
                    if (surgeCycle < SurgeDuration)
                    {
                        float surgeNorm = surgeCycle / SurgeDuration;
                        surgePower = Mathf.Sin(surgeNorm * Mathf.PI);
                    }

                    float tidalRumbleX = (Mathf.Sin(t * 14f) * 0.7f + Mathf.Sin(t * 8f) * 0.3f) * 1.8f;
                    float tidalRumbleY = (Mathf.Cos(t * 12f) * 0.7f + Mathf.Cos(t * 7f) * 0.3f) * 1.6f;

                    shakeOffsetX = (orbitX + tidalRumbleX * surgePower) * shakeIntensity;
                    shakeOffsetY = (orbitY + tidalRumbleY * surgePower) * shakeIntensity;
                }
                else
                {
                    // === FIRE / LIGHT / SHADOW / EARTH CATACLYSMS: Subtle Battlefield-Only Micro-Tremor ===
                    float rumbleX = (Mathf.Sin(t * 26f) * 0.55f + Mathf.Sin(t * 13.5f) * 0.45f);
                    float rumbleY = (Mathf.Cos(t * 22f) * 0.55f + Mathf.Cos(t * 11.2f) * 0.45f);
                    float perlinX = (Mathf.PerlinNoise(t * 18f, 0f) - 0.5f) * 2f;
                    float perlinY = (Mathf.PerlinNoise(0f, t * 18f) - 0.5f) * 2f;

                    shakeOffsetX = (rumbleX * 1.9f + perlinX * 1.4f) * shakeIntensity;
                    shakeOffsetY = (rumbleY * 1.6f + perlinY * 1.2f) * shakeIntensity;
                }

                // Restrict Level 3 tremor purely to the battlefield ground floor (never shake HUD/frame/cards)
                groundShakeX = shakeOffsetX * 0.30f;
                groundShakeY = shakeOffsetY * 0.30f;
            }

            if (arenaGroundImage != null)
            {
                var rt = arenaGroundImage.rectTransform;
                var parentRt = rt.parent as RectTransform;
                if (parentRt != null && parentRt.rect.width > 10f && parentRt.rect.height > 10f)
                {
                    // Preserve strict 16:9 aspect ratio via EnvelopeParent inside CenterBattleBoard RectMask2D
                    // so circular sigils (e.g., env_light_3 center circle) stay 100% geometrically round.
                    float pw = parentRt.rect.width;
                    float ph = parentRt.rect.height;
                    const float targetAspect = 16f / 9f;
                    float overscan = (shakeIntensity > 0.001f) ? 1.015f : 1.0f;
                    float fitW = Mathf.Max(pw, ph * targetAspect) * overscan;
                    float fitH = Mathf.Max(ph, pw / targetAspect) * overscan;
                    float padX = (fitW - pw) * 0.5f;
                    float padY = (fitH - ph) * 0.5f;

                    rt.anchorMin = Vector2.zero;
                    rt.anchorMax = Vector2.one;
                    rt.offsetMin = new Vector2(-padX + groundShakeX, -padY + groundShakeY);
                    rt.offsetMax = new Vector2(padX + groundShakeX, padY + groundShakeY);
                }
                else
                {
                    rt.anchoredPosition = baseGroundPos + new Vector2(groundShakeX, groundShakeY);
                }
            }
        }
    }
}
