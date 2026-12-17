using System;
using UnityEngine;

namespace MonsterCardGame.UI
{
    public enum UILayoutMode
    {
        Auto = 0,
        ForceDesktop = 1,
        ForceMobile = 2
    }

    /// <summary>
    /// Single source of truth for Desktop (PC) vs Mobile (Android/iOS) UI layout metrics and interaction rules.
    /// Keeps gameplay Core 100% shared for Cross-Play while adapting HUD scale, touch offsets, SafeArea,
    /// and mobile-specific widgets (e.g., Runic Covenant Stone -> Left Condition Inspector on tap).
    /// </summary>
    [Serializable]
    public struct UILayoutSpec
    {
        public bool isMobileLayout;
        public bool applySafeArea;

        // Interaction rules
        public bool useHoverInspector;
        public bool useTapToPlay;
        public float dragFingerOffsetY;
        public float handSelectedLiftY;

        // Covenant mobile adaptation (Runic Stone on board -> tap opens Card + Conditions on the left)
        public bool useRunicCovenantStone;
        public bool covenantInspectorOnLeft;
        public float covenantRunicStoneSize;

        // Scaling & readability
        public float handCardScale;
        public float hudScale;
        public float hudFontScale;
        public float minTouchButtonHeight;
        public float sideMarginPadding;

        public static UILayoutSpec Desktop => new UILayoutSpec
        {
            isMobileLayout = false,
            applySafeArea = false,
            useHoverInspector = true,
            useTapToPlay = true,
            dragFingerOffsetY = 0f,
            handSelectedLiftY = 16f,
            useRunicCovenantStone = false,
            covenantInspectorOnLeft = false,
            covenantRunicStoneSize = 96f,
            handCardScale = 1.0f,
            hudScale = 1.0f,
            hudFontScale = 1.0f,
            minTouchButtonHeight = 48f,
            sideMarginPadding = 16f
        };

        public static UILayoutSpec Mobile => new UILayoutSpec
        {
            isMobileLayout = true,
            applySafeArea = true,
            useHoverInspector = false,
            useTapToPlay = true,
            dragFingerOffsetY = 95f,
            handSelectedLiftY = 26f,
            useRunicCovenantStone = true,
            covenantInspectorOnLeft = true,
            covenantRunicStoneSize = 116f,
            handCardScale = 1.18f,
            hudScale = 1.12f,
            hudFontScale = 1.18f,
            minTouchButtonHeight = 72f,
            sideMarginPadding = 24f
        };
    }

    public static class UILayoutProfile
    {
        private const string ModePrefKey = "DeckOfVeils_UILayoutMode";
        private static UILayoutMode _mode = UILayoutMode.Auto;
        private static bool _sessionForceMobile = false;
        private static bool _initialized = false;

        public static event Action<UILayoutSpec> OnProfileChanged;

        public static UILayoutMode Mode
        {
            get
            {
                EnsureInitialized();
                return _mode;
            }
            set
            {
                EnsureInitialized();
                if (_mode == value) return;
                _mode = value;
                PlayerPrefs.SetInt(ModePrefKey, (int)_mode);
                PlayerPrefs.Save();
                OnProfileChanged?.Invoke(Current);
            }
        }

        public static bool IsMobile
        {
            get
            {
                EnsureInitialized();
                if (_sessionForceMobile) return true;
                if (_mode == UILayoutMode.ForceDesktop) return false;
                if (_mode == UILayoutMode.ForceMobile) return true;

                if (Application.isMobilePlatform) return true;
                if (SystemInfo.deviceType == DeviceType.Handheld) return true;

#if UNITY_EDITOR
                // Allow Unity Device Simulator (ultra-wide mobile aspect + touch) to auto-switch in Editor
                if (Input.touchSupported && Screen.width > 0 && Screen.height > 0)
                {
                    float aspect = (float)Mathf.Max(Screen.width, Screen.height) / Mathf.Min(Screen.width, Screen.height);
                    if (aspect >= 1.9f && Screen.dpi >= 200f) return true;
                }
#endif
                return false;
            }
        }

        public static UILayoutSpec Current => IsMobile ? UILayoutSpec.Mobile : UILayoutSpec.Desktop;

        private static void EnsureInitialized()
        {
            if (_initialized) return;
            _initialized = true;

            try
            {
                string[] args = Environment.GetCommandLineArgs();
                if (args != null)
                {
                    for (int i = 0; i < args.Length; i++)
                    {
                        if (string.Equals(args[i], "-mobile-preview", StringComparison.OrdinalIgnoreCase))
                        {
                            _sessionForceMobile = true;
                            break;
                        }
                    }
                }
            }
            catch { }

            if (PlayerPrefs.HasKey(ModePrefKey))
            {
                int saved = PlayerPrefs.GetInt(ModePrefKey, 0);
                if (Enum.IsDefined(typeof(UILayoutMode), saved))
                {
                    _mode = (UILayoutMode)saved;
                }
            }
        }

        public static void ForceRefresh()
        {
            EnsureInitialized();
            OnProfileChanged?.Invoke(Current);
        }
    }
}
