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
        public Image timerRingImage;
        public Text roundCounterText;
        public RectTransform roundSocketRect;
        public Text captionText;
        public Image captionBgImage;

        // 30-Second Turn Timer & Round 40 Sudden-Death Shock Escalation
        public const float TurnDurationSeconds = 30f;
        private float turnTimerRemaining = TurnDurationSeconds;
        private int lastTrackedTurn = -1;
        private int lastDisplayedRound = -1;
        private float roundBumpTimer = 0f;
        private bool autoPassedCurrentTurn = false;

        // Progressive Painted Electricity VFX around the Round Counter (Rounds 35-39 subtle -> Round 40+ intense!)
        private RawImage[] shockBoltImgs;
        private RectTransform[] shockBoltRts;
        private float[] shockBoltNextFlicker;
        private RawImage shockAuraImg;
        private static Texture2D s_shockLightningTex;
        private static Texture2D s_shockBloomTex;
        private static Texture2D s_timerSparkTex;

        // Burning Fuse Flare + Trailing Painted Sparks on the moving tip of the 30s Radial Timer Ring
        private struct TimerTipSpark
        {
            public RawImage img;
            public RectTransform rt;
            public Vector2 pos;
            public Vector2 vel;
            public float life;
            public float maxLife;
            public float size;
            public float rotSpeed;
            public Color baseColor;
        }
        private RawImage timerTipBloomImg;
        private RectTransform timerTipBloomRt;
        private RawImage timerTipFlareImg;
        private RectTransform timerTipFlareRt;
        private TimerTipSpark[] timerSparks;
        private float timerSparkEmitAccum = 0f;
        private int timerSparkNextIdx = 0;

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
                if (timerRingImage != null) timerRingImage.material = s_additiveMat;
            }
        }

        private void EnsureTimerTipVfxCreated()
        {
            if (timerRingImage == null || timerTipFlareImg != null) return;
            if (s_shockBloomTex == null)
                s_shockBloomTex = Resources.Load<Texture2D>("StatusVFX/vfx_combat_num_bloom");
            if (s_timerSparkTex == null)
                s_timerSparkTex = Resources.Load<Texture2D>("StatusVFX/vfx_combat_num_spark");

            Transform parent = timerRingImage.rectTransform;

            // Soft intense radial bloom at the burning tip
            var bloomObj = new GameObject("TimerTipBloom", typeof(RectTransform), typeof(RawImage));
            bloomObj.transform.SetParent(parent, false);
            timerTipBloomRt = bloomObj.GetComponent<RectTransform>();
            timerTipBloomRt.anchorMin = new Vector2(0.5f, 0.5f);
            timerTipBloomRt.anchorMax = new Vector2(0.5f, 0.5f);
            timerTipBloomRt.pivot = new Vector2(0.5f, 0.5f);
            timerTipBloomRt.sizeDelta = new Vector2(36f, 36f);
            timerTipBloomImg = bloomObj.GetComponent<RawImage>();
            timerTipBloomImg.texture = s_shockBloomTex;
            timerTipBloomImg.color = Color.clear;
            timerTipBloomImg.raycastTarget = false;
            if (s_additiveMat != null) timerTipBloomImg.material = s_additiveMat;

            // Razor-sharp rotating painted star flare right on the burning tip
            var flareObj = new GameObject("TimerTipFlare", typeof(RectTransform), typeof(RawImage));
            flareObj.transform.SetParent(parent, false);
            timerTipFlareRt = flareObj.GetComponent<RectTransform>();
            timerTipFlareRt.anchorMin = new Vector2(0.5f, 0.5f);
            timerTipFlareRt.anchorMax = new Vector2(0.5f, 0.5f);
            timerTipFlareRt.pivot = new Vector2(0.5f, 0.5f);
            timerTipFlareRt.sizeDelta = new Vector2(44f, 44f);
            timerTipFlareImg = flareObj.GetComponent<RawImage>();
            timerTipFlareImg.texture = s_timerSparkTex != null ? s_timerSparkTex : s_shockBloomTex;
            timerTipFlareImg.color = Color.clear;
            timerTipFlareImg.raycastTarget = false;
            if (s_additiveMat != null) timerTipFlareImg.material = s_additiveMat;

            // Pool of 12 flying painted sparks trailing off the burning fuse
            const int sparkPool = 12;
            timerSparks = new TimerTipSpark[sparkPool];
            for (int i = 0; i < sparkPool; i++)
            {
                var spObj = new GameObject($"TimerTipSpark_{i}", typeof(RectTransform), typeof(RawImage));
                spObj.transform.SetParent(parent, false);
                var spRt = spObj.GetComponent<RectTransform>();
                spRt.anchorMin = new Vector2(0.5f, 0.5f);
                spRt.anchorMax = new Vector2(0.5f, 0.5f);
                spRt.pivot = new Vector2(0.5f, 0.5f);
                spRt.sizeDelta = new Vector2(12f, 12f);
                var spImg = spObj.GetComponent<RawImage>();
                spImg.texture = (i % 2 == 0 && s_timerSparkTex != null) ? s_timerSparkTex : s_shockBloomTex;
                spImg.color = Color.clear;
                spImg.raycastTarget = false;
                if (s_additiveMat != null) spImg.material = s_additiveMat;
                spObj.SetActive(false);

                timerSparks[i] = new TimerTipSpark
                {
                    img = spImg,
                    rt = spRt,
                    life = 0f,
                    maxLife = 0.4f
                };
            }
        }

        private Color EvaluateTimerRingColor(float frac, float t)
        {
            // Vivid saturated progression: Strong Emerald Green (1.0..0.55) -> Bright Molten Yellow (0.55..0.25) -> Fierce Blazing Red (0.25..0.0)
            Color greenStrong = new Color(0.08f, 1.00f, 0.34f, 0.98f);
            Color limeBright  = new Color(0.68f, 1.00f, 0.10f, 1.00f);
            Color yellowVivid = new Color(1.00f, 0.88f, 0.06f, 1.00f);
            Color orangeHot   = new Color(1.00f, 0.40f, 0.04f, 1.00f);
            Color redBlazing  = new Color(1.00f, 0.08f, 0.06f, 1.00f);

            if (frac > 0.55f)
            {
                float k = Mathf.InverseLerp(1.0f, 0.55f, frac);
                Color c = Color.Lerp(greenStrong, limeBright, k);
                float p = 0.5f + 0.5f * Mathf.Sin(t * 3.0f);
                return Color.Lerp(c * 0.90f, c, p);
            }
            else if (frac > 0.25f)
            {
                float k = Mathf.InverseLerp(0.55f, 0.25f, frac);
                Color c = Color.Lerp(yellowVivid, orangeHot, k);
                float p = 0.5f + 0.5f * Mathf.Sin(t * 6.5f);
                return Color.Lerp(c * 0.88f, Color.Lerp(c, Color.white, 0.14f), p);
            }
            else
            {
                float k = Mathf.InverseLerp(0.25f, 0.0f, frac);
                Color c = Color.Lerp(orangeHot, redBlazing, k);
                float p = 0.5f + 0.5f * Mathf.Sin(t * 14.0f);
                return Color.Lerp(new Color(0.95f, 0.06f, 0.05f, 0.84f), Color.Lerp(c, new Color(1f, 0.55f, 0.22f, 1f), 0.38f), p);
            }
        }

        private void UpdateTimerTipFlareAndSparks(bool activeCountdown, float frac, Color ringCol, float dt, float t)
        {
            if (timerRingImage == null) return;
            EnsureTimerTipVfxCreated();
            if (timerTipFlareImg == null) return;

            float ringW = timerRingImage.rectTransform.rect.width;
            if (ringW < 10f) ringW = 140f;
            // Ring sits at mean radius = 0.7501 of half-width (0.37505 * width)
            float grooveRadius = ringW * 0.375f;

            // Unity Radial360 (Origin360.Top, fillClockwise=true): moving tip is at cwRad = frac * 2*PI from 12 o'clock
            float cwRad = frac * Mathf.PI * 2f;
            Vector2 radialDir = new Vector2(Mathf.Sin(cwRad), Mathf.Cos(cwRad));
            Vector2 tipPos = radialDir * grooveRadius;
            // Tangential trail direction (clockwise into the burned groove)
            Vector2 tangentDir = new Vector2(Mathf.Cos(cwRad), -Mathf.Sin(cwRad));

            bool showHead = activeCountdown && frac > 0.004f && frac < 0.999f;

            if (timerTipBloomImg != null)
            {
                if (timerTipBloomImg.gameObject.activeSelf != showHead)
                    timerTipBloomImg.gameObject.SetActive(showHead);
                if (showHead)
                {
                    timerTipBloomRt.anchoredPosition = tipPos;
                    float urgency = 1f - frac;
                    float pulse = 1f + (0.14f + 0.16f * urgency) * Mathf.Sin(t * Mathf.Lerp(7f, 18f, urgency));
                    float bSz = ringW * 0.27f * pulse;
                    timerTipBloomRt.sizeDelta = new Vector2(bSz, bSz);
                    timerTipBloomImg.color = new Color(ringCol.r, ringCol.g, ringCol.b, 0.95f);
                }
            }

            if (timerTipFlareImg != null)
            {
                if (timerTipFlareImg.gameObject.activeSelf != showHead)
                    timerTipFlareImg.gameObject.SetActive(showHead);
                if (showHead)
                {
                    timerTipFlareRt.anchoredPosition = tipPos;
                    float urgency = 1f - frac;
                    float pulse = 1f + (0.18f + 0.20f * urgency) * Mathf.Sin(t * Mathf.Lerp(9f, 22f, urgency) + 1.2f);
                    float fSz = ringW * 0.32f * pulse;
                    timerTipFlareRt.sizeDelta = new Vector2(fSz, fSz);
                    timerTipFlareRt.localRotation = Quaternion.Euler(0f, 0f, t * Mathf.Lerp(110f, 260f, urgency));
                    // Hot white-core flare tinted with current vivid ring color
                    Color hotCore = Color.Lerp(ringCol, Color.white, 0.55f);
                    hotCore.a = 1f;
                    timerTipFlareImg.color = hotCore;
                }
            }

            // Emit & update flying sparks off the burning tip
            if (timerSparks != null)
            {
                if (showHead)
                {
                    float emitRate = Mathf.Lerp(16f, 34f, 1f - frac); // More sparks as timer heats into yellow/red!
                    timerSparkEmitAccum += dt * emitRate;
                    while (timerSparkEmitAccum >= 1f)
                    {
                        timerSparkEmitAccum -= 1f;
                        ref var sp = ref timerSparks[timerSparkNextIdx];
                        timerSparkNextIdx = (timerSparkNextIdx + 1) % timerSparks.Length;

                        sp.maxLife = UnityEngine.Random.Range(0.28f, 0.56f);
                        sp.life = sp.maxLife;
                        sp.pos = tipPos + radialDir * UnityEngine.Random.Range(-2.5f, 2.5f);
                        float speed = ringW * UnityEngine.Random.Range(0.22f, 0.54f);
                        Vector2 ejectDir = (tangentDir * UnityEngine.Random.Range(0.55f, 1.0f)
                                         + radialDir * UnityEngine.Random.Range(-0.45f, 0.85f)).normalized;
                        sp.vel = ejectDir * speed;
                        sp.size = ringW * UnityEngine.Random.Range(0.065f, 0.135f);
                        sp.rotSpeed = UnityEngine.Random.Range(-360f, 360f);
                        sp.baseColor = Color.Lerp(ringCol, Color.white, UnityEngine.Random.Range(0.25f, 0.70f));
                        sp.rt.anchoredPosition = sp.pos;
                        sp.rt.sizeDelta = new Vector2(sp.size, sp.size);
                        sp.rt.localRotation = Quaternion.Euler(0f, 0f, UnityEngine.Random.Range(0f, 360f));
                        sp.img.gameObject.SetActive(true);
                    }
                }

                for (int i = 0; i < timerSparks.Length; i++)
                {
                    ref var sp = ref timerSparks[i];
                    if (sp.life <= 0f) continue;

                    sp.life -= dt;
                    if (sp.life <= 0f)
                    {
                        sp.img.gameObject.SetActive(false);
                        continue;
                    }

                    float u = sp.life / sp.maxLife; // 1 -> 0
                    sp.pos += sp.vel * dt;
                    sp.vel *= Mathf.Pow(0.22f, dt); // Smooth air drag
                    sp.vel.y -= ringW * 0.14f * dt; // Subtle ember gravity drift
                    sp.rt.anchoredPosition = sp.pos;
                    float curSz = sp.size * (0.35f + 0.65f * u);
                    sp.rt.sizeDelta = new Vector2(curSz, curSz);
                    sp.rt.Rotate(0f, 0f, sp.rotSpeed * dt);
                    Color c = sp.baseColor;
                    c.a = Mathf.Clamp01(u * 1.15f);
                    sp.img.color = c;
                }
            }
        }

        private void EnsureRoundShockVfxCreated()
        {
            if (roundSocketRect == null || shockBoltImgs != null) return;
            if (s_shockLightningTex == null)
                s_shockLightningTex = Resources.Load<Texture2D>("StatusVFX/vfx_evo_lightning_bolt");
            if (s_shockBloomTex == null)
                s_shockBloomTex = Resources.Load<Texture2D>("StatusVFX/vfx_combat_num_bloom");

            // Soft electric rim bloom behind/around Round Counter socket
            if (s_shockBloomTex != null)
            {
                var auraObj = new GameObject("RoundShockElectricAura", typeof(RectTransform), typeof(RawImage));
                auraObj.transform.SetParent(roundSocketRect, false);
                auraObj.transform.SetAsFirstSibling();
                var aRt = auraObj.GetComponent<RectTransform>();
                aRt.anchorMin = new Vector2(-0.35f, -0.35f);
                aRt.anchorMax = new Vector2(1.35f, 1.35f);
                aRt.offsetMin = Vector2.zero;
                aRt.offsetMax = Vector2.zero;
                shockAuraImg = auraObj.GetComponent<RawImage>();
                shockAuraImg.texture = s_shockBloomTex;
                shockAuraImg.color = Color.clear;
                shockAuraImg.raycastTarget = false;
                if (s_additiveMat != null) shockAuraImg.material = s_additiveMat;
                auraObj.SetActive(false);
            }

            // 4 crackling painted lightning arcs orbiting the Round Counter medallion
            const int boltCount = 4;
            shockBoltImgs = new RawImage[boltCount];
            shockBoltRts = new RectTransform[boltCount];
            shockBoltNextFlicker = new float[boltCount];
            for (int i = 0; i < boltCount; i++)
            {
                var bObj = new GameObject($"RoundShockBolt_{i}", typeof(RectTransform), typeof(RawImage));
                bObj.transform.SetParent(roundSocketRect, false);
                bObj.transform.SetAsLastSibling();
                var bRt = bObj.GetComponent<RectTransform>();
                bRt.anchorMin = new Vector2(0.5f, 0.5f);
                bRt.anchorMax = new Vector2(0.5f, 0.5f);
                bRt.pivot = new Vector2(0.5f, 0.5f);
                bRt.sizeDelta = new Vector2(46f, 46f);
                var bImg = bObj.GetComponent<RawImage>();
                bImg.texture = s_shockLightningTex;
                bImg.color = Color.clear;
                bImg.raycastTarget = false;
                if (s_additiveMat != null) bImg.material = s_additiveMat;
                bObj.SetActive(false);
                shockBoltImgs[i] = bImg;
                shockBoltRts[i] = bRt;
                shockBoltNextFlicker[i] = 0f;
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

            // 0. Live 30-Second Turn Timer & Round Counter + Round 35..40+ Sudden Death Electric Warning
            UpdateTurnTimerAndRoundCounter(gm, playerActionReady, dt, t);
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

        private void UpdateTurnTimerAndRoundCounter(GameManager gm, bool playerActionReady, float dt, float t)
        {
            if (gm == null) return;

            // Detect new turn -> reset 30s countdown cleanly
            if (gm.currentTurn != lastTrackedTurn)
            {
                lastTrackedTurn = gm.currentTurn;
                turnTimerRemaining = TurnDurationSeconds;
                autoPassedCurrentTurn = false;
            }

            bool isBattleLive = BattleUIManager.Instance != null && BattleUIManager.Instance.IsBattleScreenVisible;
            bool timerActive = playerActionReady && isBattleLive && !gm.isSimulatorMode && !gm.isCoachReplayMode
                && gm.currentPhase != GamePhase.GameOver;

            if (timerActive)
            {
                turnTimerRemaining = Mathf.Max(0f, turnTimerRemaining - dt);
                if (turnTimerRemaining <= 0f && !autoPassedCurrentTurn)
                {
                    autoPassedCurrentTurn = true;
                    OnHourglassPressed();
                }
            }
            else if (!gm.isPlayerTurn)
            {
                turnTimerRemaining = TurnDurationSeconds;
                autoPassedCurrentTurn = false;
            }

            // Update Recessed 30s Radial Timer Ring inside the carved groove of the Unified Dial
            if (timerRingImage != null)
            {
                if (s_additiveMat != null && timerRingImage.material != s_additiveMat)
                    timerRingImage.material = s_additiveMat;

                if (gm.isPlayerTurn)
                {
                    float frac = Mathf.Clamp01(turnTimerRemaining / TurnDurationSeconds);
                    timerRingImage.fillAmount = frac;

                    Color ringCol = EvaluateTimerRingColor(frac, t);
                    timerRingImage.color = ringCol;

                    // Burning tip flare + flying sparks along the exact moving head of the 30s groove
                    UpdateTimerTipFlareAndSparks(timerActive, frac, ringCol, dt, t);
                }
                else
                {
                    // Enemy Turn: subtle dim crimson-silver ring seated inside the groove
                    timerRingImage.fillAmount = 1f;
                    timerRingImage.color = new Color(0.76f, 0.22f, 0.24f, 0.30f);
                    UpdateTimerTipFlareAndSparks(false, 1f, Color.clear, dt, t);
                }
            }

            // Update Round Counter (Rounds = 1 full cycle of Player + Enemy turns: (currentTurn + 1) / 2)
            int roundNum = Mathf.Max(1, (gm.currentTurn + 1) / 2);
            if (roundNum != lastDisplayedRound)
            {
                if (lastDisplayedRound > 0) roundBumpTimer = 0.36f;
                lastDisplayedRound = roundNum;
                if (roundCounterText != null) roundCounterText.text = roundNum.ToString();
            }

            if (roundBumpTimer > 0f) roundBumpTimer = Mathf.Max(0f, roundBumpTimer - dt);
            if (roundCounterText != null)
            {
                float bumpSc = roundBumpTimer > 0f ? (1f + 0.24f * Mathf.Sin((roundBumpTimer / 0.36f) * Mathf.PI)) : 1f;
                roundCounterText.transform.localScale = new Vector3(bumpSc, bumpSc, 1f);
            }

            // Progressive Sudden-Death Electric Shock Escalation (Rounds 35..39 light sparks -> Round 40+ full electric storm!)
            float shockLevel = 0f;
            if (roundNum >= 40) shockLevel = 1.0f;
            else if (roundNum >= 35) shockLevel = Mathf.Lerp(0.18f, 0.72f, (roundNum - 35) / 4f);

            if (shockLevel > 0.01f)
            {
                EnsureRoundShockVfxCreated();

                // Tint round number toward electric cyan-white (35..39) -> intense crackling storm-gold/cyan (40+)
                if (roundCounterText != null)
                {
                    float flash = 0.5f + 0.5f * Mathf.Sin(t * (roundNum >= 40 ? 14f : 5.5f));
                    roundCounterText.color = roundNum >= 40
                        ? Color.Lerp(new Color(0.55f, 0.90f, 1.00f, 1f), Color.white, flash)
                        : Color.Lerp(new Color(0.95f, 0.93f, 0.86f, 1f), new Color(0.62f, 0.90f, 1.00f, 1f), shockLevel * (0.6f + 0.4f * flash));
                }

                if (shockAuraImg != null)
                {
                    if (!shockAuraImg.gameObject.activeSelf) shockAuraImg.gameObject.SetActive(true);
                    float pulse = 0.5f + 0.5f * Mathf.Sin(t * (roundNum >= 40 ? 11f : 4.5f));
                    float a = shockLevel * Mathf.Lerp(0.32f, 0.88f, pulse);
                    shockAuraImg.color = Color.Lerp(new Color(0.28f, 0.72f, 1.00f, a), new Color(0.72f, 0.94f, 1.00f, a), pulse);
                }

                if (shockBoltImgs != null && s_shockLightningTex != null)
                {
                    int activeBolts = roundNum >= 40 ? shockBoltImgs.Length : Mathf.Clamp(1 + (roundNum - 35) / 2, 1, 3);
                    float flickerInterval = roundNum >= 40 ? 0.08f : Mathf.Lerp(0.42f, 0.16f, shockLevel);
                    float sockW = roundSocketRect != null ? Mathf.Max(36f, roundSocketRect.rect.width) : 44f;

                    for (int i = 0; i < shockBoltImgs.Length; i++)
                    {
                        bool allow = i < activeBolts;
                        if (!allow)
                        {
                            if (shockBoltImgs[i].gameObject.activeSelf) shockBoltImgs[i].gameObject.SetActive(false);
                            continue;
                        }
                        if (!shockBoltImgs[i].gameObject.activeSelf) shockBoltImgs[i].gameObject.SetActive(true);

                        if (t >= shockBoltNextFlicker[i])
                        {
                            shockBoltNextFlicker[i] = t + UnityEngine.Random.Range(flickerInterval * 0.6f, flickerInterval * 1.45f);
                            float ang = UnityEngine.Random.Range(0f, 360f);
                            float rad = sockW * UnityEngine.Random.Range(0.22f, 0.48f);
                            shockBoltRts[i].anchoredPosition = new Vector2(Mathf.Cos(ang * Mathf.Deg2Rad) * rad, Mathf.Sin(ang * Mathf.Deg2Rad) * rad);
                            shockBoltRts[i].localRotation = Quaternion.Euler(0f, 0f, UnityEngine.Random.Range(0f, 360f));
                            float bSz = sockW * (roundNum >= 40 ? UnityEngine.Random.Range(0.85f, 1.30f) : UnityEngine.Random.Range(0.55f, 0.90f));
                            shockBoltRts[i].sizeDelta = new Vector2(bSz, bSz);
                            float visChance = roundNum >= 40 ? 0.95f : Mathf.Lerp(0.38f, 0.78f, shockLevel);
                            bool lit = UnityEngine.Random.value <= visChance;
                            shockBoltImgs[i].color = lit
                                ? new Color(0.68f, 0.92f, 1.00f, roundNum >= 40 ? UnityEngine.Random.Range(0.75f, 1.0f) : UnityEngine.Random.Range(0.45f, 0.78f))
                                : Color.clear;
                        }
                    }
                }
            }
            else
            {
                if (roundCounterText != null) roundCounterText.color = new Color(0.98f, 0.87f, 0.58f, 1f);
                if (shockAuraImg != null && shockAuraImg.gameObject.activeSelf) shockAuraImg.gameObject.SetActive(false);
                if (shockBoltImgs != null)
                {
                    for (int i = 0; i < shockBoltImgs.Length; i++)
                        if (shockBoltImgs[i] != null && shockBoltImgs[i].gameObject.activeSelf)
                            shockBoltImgs[i].gameObject.SetActive(false);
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

