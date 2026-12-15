using System;
using UnityEngine;
using UnityEngine.UI;
using UnityEngine.EventSystems;

namespace MonsterCardGame.UI
{
    /// <summary>
    /// Tactile carved-marble button feedback for the Card Inspector's top Chronicle (Log) & Settings pockets:
    /// - 100% calm & invisible when idle.
    /// - Cool silver-cyan rim & icon illumination on Hover.
    /// - Warm golden illumination + crisp mechanical press-in sink on Click/Press.
    /// - Steady subtle antique-gold illumination while its linked drawer/modal is open.
    /// </summary>
    public class InspectorPocketButtonController : MonoBehaviour, IPointerEnterHandler, IPointerExitHandler, IPointerDownHandler, IPointerUpHandler
    {
        public Image litOverlayImage;
        public RectTransform pressTargetRect;
        public Func<bool> isActiveCheck;

        private bool isHovered = false;
        private bool isPressed = false;
        private float pressFlashTimer = 0f;
        private Color currentColor = new Color(1f, 1f, 1f, 0f);
        private Vector2 baseAnchoredPos;
        private bool basePosCaptured = false;
        private static Material s_additiveMat;

        private void Awake()
        {
            if (pressTargetRect == null && litOverlayImage != null)
                pressTargetRect = litOverlayImage.rectTransform;
            if (pressTargetRect != null)
            {
                baseAnchoredPos = pressTargetRect.anchoredPosition;
                basePosCaptured = true;
            }
            EnsureAdditiveMat();
            if (litOverlayImage != null)
            {
                litOverlayImage.color = new Color(1f, 1f, 1f, 0f);
                litOverlayImage.enabled = false;
            }
        }

        private void EnsureAdditiveMat()
        {
            if (s_additiveMat == null)
            {
                Shader sh = Resources.Load<Shader>("Shaders/SpellAdditiveUI") ?? Shader.Find("UI/SpellAdditive");
                if (sh != null)
                {
                    s_additiveMat = new Material(sh);
                    s_additiveMat.hideFlags = HideFlags.HideAndDontSave;
                }
            }
            if (s_additiveMat != null && litOverlayImage != null)
                litOverlayImage.material = s_additiveMat;
        }

        public void OnPointerEnter(PointerEventData eventData) => isHovered = true;

        public void OnPointerExit(PointerEventData eventData)
        {
            isHovered = false;
            isPressed = false;
        }

        public void OnPointerDown(PointerEventData eventData)
        {
            isPressed = true;
            pressFlashTimer = 0.24f;
        }

        public void OnPointerUp(PointerEventData eventData) => isPressed = false;

        private void Update()
        {
            float dt = Mathf.Min(Time.unscaledDeltaTime, 0.05f);
            if (dt <= 0f) return;

            if (pressFlashTimer > 0f)
                pressFlashTimer = Mathf.Max(0f, pressFlashTimer - dt);

            bool isOpen = isActiveCheck != null && isActiveCheck();
            Color targetColor;
            if (isPressed || pressFlashTimer > 0.08f)
            {
                // Warm golden-ivory press flash across rim + icon
                targetColor = new Color(1.00f, 0.88f, 0.52f, 0.92f);
            }
            else if (isOpen)
            {
                // Steady refined antique-gold illumination while drawer/modal is open
                targetColor = isHovered
                    ? new Color(1.00f, 0.90f, 0.58f, 0.86f)
                    : new Color(0.98f, 0.82f, 0.44f, 0.68f);
            }
            else if (isHovered)
            {
                // Crisp cool moon-silver / cyan rim & icon highlight on hover
                targetColor = new Color(0.76f, 0.92f, 1.00f, 0.58f);
            }
            else
            {
                // Completely calm & invisible when idle
                targetColor = new Color(currentColor.r, currentColor.g, currentColor.b, 0f);
            }

            currentColor = Color.Lerp(currentColor, targetColor, dt * 16f);
            if (litOverlayImage != null)
            {
                bool show = currentColor.a > 0.008f;
                if (litOverlayImage.enabled != show) litOverlayImage.enabled = show;
                if (show)
                {
                    if (s_additiveMat != null && litOverlayImage.material != s_additiveMat)
                        litOverlayImage.material = s_additiveMat;
                    litOverlayImage.color = currentColor;
                }
            }

            if (pressTargetRect != null && basePosCaptured)
            {
                float targetScale = isPressed ? 0.955f : 1.0f;
                float targetY = isPressed ? -1.4f : 0f;
                float s = Mathf.Lerp(pressTargetRect.localScale.x, targetScale, dt * 20f);
                pressTargetRect.localScale = new Vector3(s, s, 1f);
                float y = Mathf.Lerp(pressTargetRect.anchoredPosition.y, baseAnchoredPos.y + targetY, dt * 20f);
                pressTargetRect.anchoredPosition = new Vector2(baseAnchoredPos.x, y);
            }
        }
    }
}
