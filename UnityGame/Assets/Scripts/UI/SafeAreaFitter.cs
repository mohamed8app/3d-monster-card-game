using UnityEngine;

namespace MonsterCardGame.UI
{
    /// <summary>
    /// Automatically fits a RectTransform to Screen.safeArea on mobile devices (avoiding camera notches,
    /// Dynamic Island, and bottom gesture bars) while keeping full-bleed 0..1 anchors on Desktop PC.
    /// Place full-screen backgrounds OUTSIDE this container, and all interactive HUD elements INSIDE it.
    /// </summary>
    [RequireComponent(typeof(RectTransform))]
    public class SafeAreaFitter : MonoBehaviour
    {
        [Tooltip("Apply horizontal safe-area insets (camera notch / punch-hole in landscape).")]
        public bool conformX = true;

        [Tooltip("Apply vertical safe-area insets (status bar / home indicator).")]
        public bool conformY = true;

        private RectTransform _rect;
        private Rect _lastSafeArea = Rect.zero;
        private Vector2Int _lastScreenSize = Vector2Int.zero;
        private ScreenOrientation _lastOrientation = ScreenOrientation.AutoRotation;
        private bool _lastApplySafeArea = false;

        private void Awake()
        {
            _rect = GetComponent<RectTransform>();
        }

        private void OnEnable()
        {
            UILayoutProfile.OnProfileChanged += HandleProfileChanged;
            ApplySafeArea(true);
        }

        private void OnDisable()
        {
            UILayoutProfile.OnProfileChanged -= HandleProfileChanged;
        }

        private void Update()
        {
            if (_lastScreenSize.x != Screen.width ||
                _lastScreenSize.y != Screen.height ||
                _lastOrientation != Screen.orientation ||
                _lastSafeArea != Screen.safeArea ||
                _lastApplySafeArea != UILayoutProfile.Current.applySafeArea)
            {
                ApplySafeArea(false);
            }
        }

        private void HandleProfileChanged(UILayoutSpec _)
        {
            ApplySafeArea(true);
        }

        public void ApplySafeArea(bool force)
        {
            if (_rect == null) _rect = GetComponent<RectTransform>();
            if (_rect == null || Screen.width <= 0 || Screen.height <= 0) return;

            bool shouldApply = UILayoutProfile.Current.applySafeArea;
            Rect safeArea = shouldApply ? Screen.safeArea : new Rect(0f, 0f, Screen.width, Screen.height);

            if (!force &&
                safeArea == _lastSafeArea &&
                _lastScreenSize.x == Screen.width &&
                _lastScreenSize.y == Screen.height &&
                _lastOrientation == Screen.orientation &&
                _lastApplySafeArea == shouldApply)
            {
                return;
            }

            _lastSafeArea = safeArea;
            _lastScreenSize = new Vector2Int(Screen.width, Screen.height);
            _lastOrientation = Screen.orientation;
            _lastApplySafeArea = shouldApply;

            Vector2 anchorMin = safeArea.position;
            Vector2 anchorMax = safeArea.position + safeArea.size;

            anchorMin.x = conformX ? Mathf.Clamp01(anchorMin.x / Screen.width) : 0f;
            anchorMin.y = conformY ? Mathf.Clamp01(anchorMin.y / Screen.height) : 0f;
            anchorMax.x = conformX ? Mathf.Clamp01(anchorMax.x / Screen.width) : 1f;
            anchorMax.y = conformY ? Mathf.Clamp01(anchorMax.y / Screen.height) : 1f;

            _rect.anchorMin = anchorMin;
            _rect.anchorMax = anchorMax;
            _rect.offsetMin = Vector2.zero;
            _rect.offsetMax = Vector2.zero;
        }

        /// <summary>
        /// Creates a full-stretch SafeAreaContainer child under the given Canvas or parent transform.
        /// </summary>
        public static RectTransform CreateContainer(Transform parent, string name = "SafeAreaContainer")
        {
            var go = new GameObject(name, typeof(RectTransform), typeof(SafeAreaFitter));
            go.transform.SetParent(parent, false);
            var rt = go.GetComponent<RectTransform>();
            rt.anchorMin = Vector2.zero;
            rt.anchorMax = Vector2.one;
            rt.offsetMin = Vector2.zero;
            rt.offsetMax = Vector2.zero;
            return rt;
        }
    }
}
