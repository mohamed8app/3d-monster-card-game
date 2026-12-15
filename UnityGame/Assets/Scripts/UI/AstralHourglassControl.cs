using System.Collections;
using UnityEngine;
using UnityEngine.UI;
using UnityEngine.EventSystems;
using MonsterCardGame.Core;

namespace MonsterCardGame.UI
{
    /// <summary>
    /// Tactile Astral Hourglass Medallion mounted on the center divider between the player's hand and battlefield.
    /// Acts as both a living turn indicator and an intuitive click/Spacebar end-turn pass control
    /// (with a 180-degree sand-flip animation and zero sidebar button clutter).
    /// </summary>
    public class AstralHourglassControl : MonoBehaviour, IPointerEnterHandler, IPointerExitHandler
    {
        public Button hourglassButton;
        public RectTransform scalePivot;
        public RectTransform flipPivot;
        public Image medallionImage;
        public Image outerRuneRing;
        public Image glowHalo;
        public Image flareCore;
        public Image swordSparkImage;
        public Image clashShockwaveImage;
        public Text captionText;
        public Image captionBgImage;

        private bool isHovered = false;
        private bool lastKnownPlayerActionReady = true;
        private bool hasInitializedState = false;
        private float currentFlipAngle = 0f;
        private float ringAngle = 0f;
        private float flareAngle = 0f;
        private float readyBlend = 1f;
        private float clashBurstTimer = 0f;
        private Coroutine flipCoroutine = null;
        private static Material s_additiveMat;

        private void Awake()
        {
            BindButton();
            EnsureAdditiveMat();
        }

        private void Start()
        {
            BindButton();
            EnsureAdditiveMat();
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
            if (s_additiveMat != null)
            {
                if (glowHalo != null && swordSparkImage != null) glowHalo.material = s_additiveMat;
                if (swordSparkImage != null) swordSparkImage.material = s_additiveMat;
                if (clashShockwaveImage != null) clashShockwaveImage.material = s_additiveMat;
            }
        }

        public void BindButton()
        {
            if (hourglassButton == null)
            {
                hourglassButton = GetComponent<Button>();
            }
            if (hourglassButton != null)
            {
                hourglassButton.onClick.RemoveListener(OnHourglassPressed);
                hourglassButton.onClick.AddListener(OnHourglassPressed);
            }
        }

        public void SyncStateImmediate(bool playerActionReady)
        {
            if (!hasInitializedState)
            {
                hasInitializedState = true;
                lastKnownPlayerActionReady = playerActionReady;
                currentFlipAngle = playerActionReady ? 0f : 180f;
                if (flipPivot != null)
                {
                    flipPivot.localRotation = Quaternion.Euler(0f, 0f, -currentFlipAngle);
                }
                if (hourglassButton != null)
                {
                    hourglassButton.interactable = playerActionReady;
                }
            }
        }

        private void Update()
        {
            var gm = GameManager.Instance;
            bool isPlayerTurn = gm != null && gm.isPlayerTurn;
            bool isActionPhase = gm != null && gm.currentPhase == GamePhase.ActionPhase;
            bool playerActionReady = isPlayerTurn && isActionPhase;

            if (!hasInitializedState)
            {
                SyncStateImmediate(playerActionReady);
            }
            else if (lastKnownPlayerActionReady != playerActionReady)
            {
                lastKnownPlayerActionReady = playerActionReady;
                float targetAngle = playerActionReady ? 360f : 180f;
                StartFlipTransition(targetAngle);
            }

            if (hourglassButton != null)
            {
                hourglassButton.interactable = playerActionReady;
            }

            // Keyboard Spacebar quick pass when player holds cards intentionally
            // Disabled in Simulator Mode and whenever any UI InputField is focused (prevents Space from advancing turn while typing notes!)
            bool typingInInput = EventSystem.current != null
                && EventSystem.current.currentSelectedGameObject != null
                && EventSystem.current.currentSelectedGameObject.GetComponent<InputField>() != null;
            bool inSimMode = gm != null && gm.isSimulatorMode;
            if (playerActionReady && !inSimMode && !typingInInput && Input.GetKeyDown(KeyCode.Space))
            {
                OnHourglassPressed();
                return;
            }

            float dt = Mathf.Min(Time.unscaledDeltaTime, 0.05f);
            float t = Time.unscaledTime;
            readyBlend = Mathf.MoveTowards(readyBlend, playerActionReady ? 1f : 0f, dt * 3.0f);
            if (clashBurstTimer > 0f) clashBurstTimer = Mathf.Max(0f, clashBurstTimer - dt);
            float burstNorm = clashBurstTimer > 0f ? (1f - clashBurstTimer / 0.55f) : 0f;
            float burstPeak = clashBurstTimer > 0f ? Mathf.Sin((clashBurstTimer / 0.55f) * Mathf.PI) : 0f;

            // 1. Scale hover & clash recoil responsiveness
            if (scalePivot != null)
            {
                float recoil = clashBurstTimer > 0.38f ? -0.06f : burstPeak * 0.05f;
                float targetScale = ((playerActionReady && isHovered) ? 1.07f : 1.0f) + recoil;
                float curScale = scalePivot.localScale.x;
                if (Mathf.Abs(curScale - targetScale) > 0.002f)
                {
                    float s = Mathf.Lerp(curScale, targetScale, dt * 14f);
                    scalePivot.localScale = new Vector3(s, s, 1f);
                }
            }

            // 2. Living astrolabe ring rotation & aura
            float breath = 0.5f + 0.5f * Mathf.Sin(t * (isHovered ? 4.8f : 2.3f));

            if (outerRuneRing != null)
            {
                float speed = playerActionReady ? (isHovered ? -58f : -16f) : -5f;
                ringAngle = (ringAngle + speed * dt) % 360f;
                outerRuneRing.transform.localRotation = Quaternion.Euler(0f, 0f, ringAngle);

                if (playerActionReady)
                {
                    outerRuneRing.color = isHovered
                        ? new Color(0.66f, 0.94f, 1.0f, 0.95f)
                        : Color.Lerp(new Color(0.28f, 0.74f, 1.0f, 0.50f), new Color(0.46f, 0.88f, 1.0f, 0.80f), breath);
                }
                else
                {
                    outerRuneRing.color = new Color(0.22f, 0.52f, 0.88f, 0.34f);
                }
            }

            // 3. Painted Circular Underglow Halo (Golden-Cyan on Player Turn -> Subtle Deep Crimson on Enemy Turn)
            if (glowHalo != null)
            {
                if (swordSparkImage != null)
                {
                    if (s_additiveMat != null && glowHalo.material != s_additiveMat) glowHalo.material = s_additiveMat;
                    float rotSpeed = Mathf.Lerp(-5f, isHovered ? -36f : -13f, readyBlend) - burstPeak * 60f;
                    flareAngle = (flareAngle + rotSpeed * dt) % 360f;
                    glowHalo.transform.localRotation = Quaternion.Euler(0f, 0f, flareAngle);

                    float haloScale = Mathf.Lerp(0.95f, isHovered ? 1.10f : 1.02f, readyBlend)
                                    + 0.03f * Mathf.Sin(t * 2.1f) + burstPeak * 0.14f;
                    glowHalo.transform.localScale = new Vector3(haloScale, haloScale, 1f);

                    // Golden-warm/celestial ready tint vs subtle deep crimson enemy turn tint
                    Color readyCol = isHovered
                        ? new Color(1.00f, 0.88f, 0.54f, Mathf.Lerp(0.84f, 1.00f, breath))
                        : Color.Lerp(new Color(0.98f, 0.82f, 0.44f, 0.74f), new Color(0.58f, 0.88f, 1.00f, 0.86f), breath * 0.42f);
                    Color enemyCol = new Color(0.85f, 0.14f, 0.18f, Mathf.Lerp(0.32f, 0.46f, breath));
                    Color col = Color.Lerp(enemyCol, readyCol, readyBlend);
                    if (burstPeak > 0.01f)
                        col = Color.Lerp(col, new Color(1.0f, 0.94f, 0.68f, 1.0f), burstPeak * 0.75f);
                    glowHalo.color = col;
                }
                else
                {
                    float haloScale = playerActionReady
                        ? (isHovered ? Mathf.Lerp(1.08f, 1.16f, breath) : Mathf.Lerp(0.98f, 1.05f, breath))
                        : Mathf.Lerp(0.92f, 0.96f, breath);
                    glowHalo.transform.localScale = new Vector3(haloScale, haloScale, 1f);
                    glowHalo.color = playerActionReady
                        ? (isHovered ? new Color(0.42f, 0.88f, 1.0f, Mathf.Lerp(0.76f, 0.96f, breath)) : new Color(0.24f, 0.72f, 1.0f, Mathf.Lerp(0.46f, 0.68f, breath)))
                        : new Color(0.14f, 0.42f, 0.88f, Mathf.Lerp(0.22f, 0.36f, breath));
                }
            }

            // 4. Living Golden-White Sword Clash Spark dead-center on the crossed blades
            if (swordSparkImage != null)
            {
                if (s_additiveMat != null && swordSparkImage.material != s_additiveMat) swordSparkImage.material = s_additiveMat;
                float sparkAlpha = Mathf.Clamp01(readyBlend * (isHovered ? Mathf.Lerp(0.85f, 1.0f, breath) : Mathf.Lerp(0.56f, 0.88f, breath)) + burstPeak * 1.0f);
                bool showSpark = sparkAlpha > 0.01f;
                if (swordSparkImage.enabled != showSpark) swordSparkImage.enabled = showSpark;
                if (showSpark)
                {
                    float sScale = (isHovered ? 1.14f : 0.92f) + 0.10f * Mathf.Sin(t * 3.6f) + burstPeak * 0.58f;
                    swordSparkImage.transform.localScale = new Vector3(sScale, sScale, 1f);
                    swordSparkImage.transform.localRotation = Quaternion.Euler(0f, 0f, Mathf.Sin(t * 1.5f) * 6f + burstPeak * 34f);
                    swordSparkImage.color = new Color(1.0f, 0.96f, 0.82f, sparkAlpha);
                }
            }

            // 5. Expanding Golden Clash Shockwave Ring on click
            if (clashShockwaveImage != null)
            {
                bool showShock = clashBurstTimer > 0.005f;
                if (clashShockwaveImage.enabled != showShock) clashShockwaveImage.enabled = showShock;
                if (showShock)
                {
                    if (s_additiveMat != null && clashShockwaveImage.material != s_additiveMat) clashShockwaveImage.material = s_additiveMat;
                    float easeOut = 1f - (1f - burstNorm) * (1f - burstNorm);
                    float shScale = Mathf.Lerp(0.92f, 1.62f, easeOut);
                    clashShockwaveImage.transform.localScale = new Vector3(shScale, shScale, 1f);
                    clashShockwaveImage.color = new Color(1.0f, 0.90f, 0.56f, (1f - easeOut) * 0.95f);
                }
            }

            if (flareCore != null)
            {
                float flareSpeed = playerActionReady ? (isHovered ? 24f : 11f) : 4f;
                flareAngle = (flareAngle + flareSpeed * dt) % 360f;
                flareCore.transform.localRotation = Quaternion.Euler(0f, 0f, flareAngle);

                float fScale = playerActionReady
                    ? (isHovered ? Mathf.Lerp(1.08f, 1.18f, breath) : Mathf.Lerp(0.96f, 1.06f, breath))
                    : 0.88f;
                flareCore.transform.localScale = new Vector3(fScale, fScale, 1f);

                flareCore.color = playerActionReady
                    ? new Color(0.55f, 0.92f, 1.0f, isHovered ? Mathf.Lerp(0.72f, 0.92f, breath) : Mathf.Lerp(0.36f, 0.54f, breath))
                    : new Color(0.22f, 0.56f, 0.96f, 0.20f);
            }

            if (medallionImage != null)
            {
                Color targetTint = playerActionReady
                    ? (isHovered ? new Color(1.05f, 1.03f, 0.98f, 1.0f) : Color.white)
                    : new Color(0.76f, 0.68f, 0.70f, 0.94f);
                medallionImage.color = Color.Lerp(medallionImage.color, targetTint, dt * 10f);
            }

            // 4. Compact inscribed caption plaque integrated into the seam line
            if (captionText != null)
            {
                if (playerActionReady)
                {
                    captionText.text = isHovered ? "⚔ ATTACK / PASS" : "⏳ PASS TURN";
                    captionText.color = isHovered ? new Color(0.72f, 0.95f, 1.0f) : new Color(0.76f, 0.90f, 1.0f);
                }
                else if (isPlayerTurn)
                {
                    captionText.text = string.Empty;
                }
                else
                {
                    captionText.text = "ENEMY TURN";
                    captionText.color = new Color(0.56f, 0.76f, 0.96f);
                }
            }
        }

        private void StartFlipTransition(float targetAngle)
        {
            if (flipPivot == null) return;
            if (flipCoroutine != null) StopCoroutine(flipCoroutine);
            flipCoroutine = StartCoroutine(AnimateFlipRoutine(targetAngle));
        }

        private IEnumerator AnimateFlipRoutine(float targetAngle)
        {
            float startAngle = currentFlipAngle;
            if (Mathf.Approximately(startAngle, 360f) && targetAngle == 180f)
            {
                startAngle = 0f;
            }

            float duration = 0.42f;
            float t = 0f;
            while (t < duration && flipPivot != null)
            {
                t += Mathf.Min(Time.unscaledDeltaTime, 0.05f);
                float p = Mathf.Clamp01(t / duration);
                float ease = 1f - Mathf.Pow(1f - p, 3f);
                currentFlipAngle = Mathf.Lerp(startAngle, targetAngle, ease);
                flipPivot.localRotation = Quaternion.Euler(0f, 0f, -currentFlipAngle);
                yield return null;
            }

            currentFlipAngle = targetAngle % 360f;
            if (flipPivot != null)
            {
                flipPivot.localRotation = Quaternion.Euler(0f, 0f, -currentFlipAngle);
            }
            flipCoroutine = null;
        }

        public void OnHourglassPressed()
        {
            if (EventSystem.current != null)
            {
                EventSystem.current.SetSelectedGameObject(null);
            }

            var gm = GameManager.Instance;
            if (gm == null || !gm.isPlayerTurn || gm.currentPhase != GamePhase.ActionPhase) return;
            clashBurstTimer = 0.55f;

            isHovered = false;

            var canvas = GetComponentInParent<Canvas>();
            if (canvas != null && scalePivot != null)
            {
                StartCoroutine(BattleAnimations.AnimateAbilityShockwave(
                    canvas.transform, scalePivot, new Color(0.36f, 0.84f, 1.0f)));
            }

            if (BattleUIManager.Instance != null)
            {
                BattleUIManager.Instance.OnHourglassEndTurnClicked();
            }
        }

        public void OnPointerEnter(PointerEventData eventData)
        {
            isHovered = true;
        }

        public void OnPointerExit(PointerEventData eventData)
        {
            isHovered = false;
        }
    }
}

