using UnityEngine;
using UnityEngine.UI;
using UnityEngine.EventSystems;

namespace MonsterCardGame.UI
{
    /// <summary>
    /// Controls the interactive Marble Deck Vault & 2-Mana Aether Draw button visuals:
    /// - Shows a breathing painted sapphire-cyan aura frame + pulsing starlight gem flare ONLY when drawing is affordable & legal.
    /// - Smoothly lifts & scales on hover/press when ready; remains calm & matte when unavailable.
    /// - Fires a bright sapphire-gold ignition burst whenever a card is drawn out of the Deck Vault.
    /// </summary>
    public class DeckVaultVFXController : MonoBehaviour, IPointerEnterHandler, IPointerExitHandler, IPointerDownHandler, IPointerUpHandler
    {
        public RectTransform vaultRect;
        public Image deckBaseImage;
        public Image readyAuraFrame;
        public Image gemFlareImage;

        private bool isDrawReady = false;
        private bool isHovered = false;
        private bool isPressed = false;
        private float readyBlend = 0f;
        private float drawBurstTimer = 0f;
        private bool burstIsAether = false;
        private Vector2 baseAnchoredPos;
        private bool basePosCaptured = false;
        private static Material s_additiveMat;

        private void Awake()
        {
            if (vaultRect == null) vaultRect = GetComponent<RectTransform>();
            if (vaultRect != null)
            {
                baseAnchoredPos = vaultRect.anchoredPosition;
                basePosCaptured = true;
            }
            EnsureAdditiveGlowMaterial();
            SetDrawReady(false, true);
        }

        private void EnsureAdditiveGlowMaterial()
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
            if (s_additiveMat != null)
            {
                if (readyAuraFrame != null) readyAuraFrame.material = s_additiveMat;
                if (gemFlareImage != null) gemFlareImage.material = s_additiveMat;
            }
        }

        public void SetDrawReady(bool ready, bool instant = false)
        {
            isDrawReady = ready;
            if (!ready)
            {
                isHovered = false;
                isPressed = false;
            }
            if (instant)
            {
                readyBlend = ready ? 1f : 0f;
                ApplyVisuals(0f);
            }
        }

        public void TriggerDrawBurst(bool isAetherDraw)
        {
            drawBurstTimer = 0.58f;
            burstIsAether = isAetherDraw;
        }

        public void OnPointerEnter(PointerEventData eventData)
        {
            if (isDrawReady) isHovered = true;
        }

        public void OnPointerExit(PointerEventData eventData)
        {
            isHovered = false;
            isPressed = false;
        }

        public void OnPointerDown(PointerEventData eventData)
        {
            if (isDrawReady) isPressed = true;
        }

        public void OnPointerUp(PointerEventData eventData)
        {
            isPressed = false;
        }

        private void Update()
        {
            float dt = Mathf.Min(Time.unscaledDeltaTime, 0.05f);
            if (dt <= 0f) return;

            float target = isDrawReady ? 1f : 0f;
            readyBlend = Mathf.MoveTowards(readyBlend, target, dt * (isDrawReady ? 3.2f : 3.8f));

            if (drawBurstTimer > 0f)
                drawBurstTimer = Mathf.Max(0f, drawBurstTimer - dt);

            ApplyVisuals(dt);
        }

        private void ApplyVisuals(float dt)
        {
            float t = Time.unscaledTime;
            float burst = drawBurstTimer > 0f ? Mathf.Sin((drawBurstTimer / 0.58f) * Mathf.PI) : 0f;

            // 1. Subtle matte dim when unavailable vs crisp full-bright when ready
            if (deckBaseImage != null)
            {
                Color dimCol = new Color(0.70f, 0.74f, 0.80f, 1f);
                Color litCol = isHovered ? new Color(1.06f, 1.08f, 1.12f, 1f) : Color.white;
                deckBaseImage.color = Color.Lerp(dimCol, litCol, Mathf.Clamp01(readyBlend + burst * 0.5f));
            }

            // 2. Interactive button lift & tactile press (active ONLY when canDraw == true)
            if (vaultRect != null && basePosCaptured)
            {
                float targetScale = 1f;
                float targetLiftY = 0f;
                if (isDrawReady)
                {
                    if (isPressed)
                    {
                        targetScale = 0.955f;
                        targetLiftY = -1.5f;
                    }
                    else if (isHovered)
                    {
                        targetScale = 1.048f;
                        targetLiftY = 4.5f;
                    }
                }
                targetScale += burst * 0.045f;

                if (dt > 0f)
                {
                    float curS = Mathf.Lerp(vaultRect.localScale.x, targetScale, dt * 14f);
                    vaultRect.localScale = new Vector3(curS, curS, 1f);
                    float curY = Mathf.Lerp(vaultRect.anchoredPosition.y, baseAnchoredPos.y + targetLiftY, dt * 14f);
                    vaultRect.anchoredPosition = new Vector2(baseAnchoredPos.x, curY);
                }
            }

            // 3. Bright Sapphire-Gem Underglow radiating from beneath the Deck Vault
            if (readyAuraFrame != null)
            {
                if (s_additiveMat != null && readyAuraFrame.material != s_additiveMat)
                    readyAuraFrame.material = s_additiveMat;
                float auraStrength = Mathf.Clamp01(readyBlend + burst * 0.95f);
                bool showAura = auraStrength > 0.01f;
                if (readyAuraFrame.enabled != showAura) readyAuraFrame.enabled = showAura;
                if (showAura)
                {
                    float breath = 0.84f + 0.16f * Mathf.Sin(t * 2.6f);
                    float hoverBoost = (isDrawReady && isHovered) ? 0.22f : 0f;
                    // Vivid light sapphire-gem color (#5CC2FF) with bright burst highlight
                    Color baseCol = burstIsAether && burst > 0.05f
                        ? Color.Lerp(new Color(0.56f, 0.86f, 1.0f, 1f), new Color(1.0f, 0.96f, 0.78f, 1f), burst * 0.42f)
                        : new Color(0.56f, 0.86f, 1.0f, 1f);
                    baseCol.a = Mathf.Clamp01(readyBlend * (breath + hoverBoost) + burst * 0.95f);
                    readyAuraFrame.color = baseCol;
                    float sc = 1.02f + 0.028f * Mathf.Sin(t * 2.2f) + (isHovered ? 0.04f : 0f) + burst * 0.09f;
                    readyAuraFrame.rectTransform.localScale = new Vector3(sc, sc, 1f);
                }
            }

            // 4. Celestial Sapphire Diamond Gem Starlight Flare at top of the Deck Vault
            if (gemFlareImage != null)
            {
                float flareStrength = Mathf.Clamp01(readyBlend + burst);
                bool showFlare = flareStrength > 0.01f;
                if (gemFlareImage.enabled != showFlare) gemFlareImage.enabled = showFlare;
                if (showFlare)
                {
                    float twinkle = 0.62f + 0.34f * Mathf.Pow(0.5f + 0.5f * Mathf.Sin(t * 3.4f), 2f);
                    float hoverBoost = (isDrawReady && isHovered) ? 0.28f : 0f;
                    Color fc = burstIsAether && burst > 0.05f
                        ? Color.Lerp(Color.white, new Color(1.0f, 0.94f, 0.68f, 1f), burst * 0.55f)
                        : Color.white;
                    fc.a = Mathf.Clamp01(readyBlend * (twinkle + hoverBoost) + burst * 0.95f);
                    gemFlareImage.color = fc;
                    float fSc = 0.88f + 0.16f * Mathf.Sin(t * 3.4f) + (isHovered ? 0.12f : 0f) + burst * 0.45f;
                    gemFlareImage.rectTransform.localScale = new Vector3(fSc, fSc, 1f);
                    gemFlareImage.rectTransform.localRotation = Quaternion.Euler(0f, 0f, Mathf.Sin(t * 1.4f) * 8f + burst * 28f);
                }
            }
        }
    }
}
