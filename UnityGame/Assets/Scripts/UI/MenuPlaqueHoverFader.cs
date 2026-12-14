using UnityEngine;
using UnityEngine.UI;
using UnityEngine.EventSystems;

namespace MonsterCardGame.UI
{
    /// <summary>
    /// Sleek Moon-Silver hover effect for Polished Black Marble menu buttons (ZERO yellow!):
    /// - Smooth subtle cool silver-white luminance lift & gentle 1.032x scale on hover.
    /// - Sweeping moon-silver glint/shimmer flash across the button upon hover + soft breathing silver gleam.
    /// </summary>
    public class MenuPlaqueHoverFader : MonoBehaviour, IPointerEnterHandler, IPointerExitHandler, IPointerDownHandler, IPointerUpHandler
    {
        public Image baseButtonImage;
        public RectTransform shimmerBar;
        public Image shimmerImage;
        public Image rimGlowImage;

        private bool _hovered = false;
        private bool _pressed = false;
        private float _hoverT = 0f;
        private float _scale = 1f;
        private float _sweepT = 2f; // 0..1 active sweep across button

        private void OnDisable()
        {
            _hovered = false;
            _pressed = false;
            _hoverT = 0f;
            _scale = 1f;
            _sweepT = 2f;
            if (baseButtonImage != null) baseButtonImage.color = Color.white;
            if (rimGlowImage != null) rimGlowImage.color = new Color(0.84f, 0.90f, 1.0f, 0f);
            if (shimmerImage != null) shimmerImage.color = new Color(0.92f, 0.96f, 1.0f, 0f);
            transform.localScale = Vector3.one;
        }

        public void OnPointerEnter(PointerEventData eventData)
        {
            _hovered = true;
            _sweepT = 0f; // Trigger crisp moon-silver shimmer sweep!
        }

        public void OnPointerExit(PointerEventData eventData)
        {
            _hovered = false;
            _pressed = false;
        }

        public void OnPointerDown(PointerEventData eventData)
        {
            _pressed = true;
            _sweepT = 0f;
        }

        public void OnPointerUp(PointerEventData eventData)
        {
            _pressed = false;
        }

        private void Update()
        {
            float targetHover = (_hovered || _pressed) ? 1f : 0f;
            float targetScale = _pressed ? 0.985f : (_hovered ? 1.032f : 1f);
            float dt = Time.unscaledDeltaTime;

            _hoverT = Mathf.Lerp(_hoverT, targetHover, dt * 11f);
            if (Mathf.Abs(_hoverT - targetHover) < 0.002f) _hoverT = targetHover;

            _scale = Mathf.Lerp(_scale, targetScale, dt * 12f);
            if (Mathf.Abs(_scale - targetScale) < 0.0005f) _scale = targetScale;
            transform.localScale = new Vector3(_scale, _scale, 1f);

            // Subtle cool moon-silver sheen on base marble image (zero yellow!)
            if (baseButtonImage != null)
            {
                float lift = 1f + 0.14f * _hoverT;
                baseButtonImage.color = new Color(lift * 0.98f, lift, lift * 1.04f, 1f);
            }

            // Gentle breathing moon-silver inner mist glow while hovered
            if (rimGlowImage != null)
            {
                float pulse = _hovered ? (0.85f + 0.15f * Mathf.Sin(Time.unscaledTime * 4.5f)) : 1f;
                float a = _hoverT * 0.13f * pulse;
                rimGlowImage.color = new Color(0.84f, 0.91f, 1.0f, a);
            }

            // Sweeping moon-silver glint flash across the marble button on hover/click
            if (shimmerBar != null && shimmerImage != null)
            {
                if (_sweepT < 1f)
                {
                    _sweepT += dt * 2.1f; // ~0.48s smooth sweep
                    float u = Mathf.Clamp01(_sweepT);
                    float xNorm = Mathf.Lerp(-0.25f, 1.25f, u);
                    shimmerBar.anchorMin = new Vector2(xNorm - 0.12f, 0.06f);
                    shimmerBar.anchorMax = new Vector2(xNorm + 0.12f, 0.94f);
                    shimmerBar.offsetMin = Vector2.zero;
                    shimmerBar.offsetMax = Vector2.zero;
                    float bell = Mathf.Sin(u * Mathf.PI);
                    shimmerImage.color = new Color(0.90f, 0.95f, 1.0f, bell * 0.34f);
                }
                else if (shimmerImage.color.a > 0.001f)
                {
                    shimmerImage.color = new Color(0.90f, 0.95f, 1.0f, 0f);
                }
            }
        }
    }
}
