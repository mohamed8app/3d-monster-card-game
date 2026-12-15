using UnityEngine;
using UnityEngine.UI;
using MonsterCardGame.Core;

namespace MonsterCardGame.UI
{
    /// <summary>
    /// Brings both Player & Enemy Commander HUD citadels to life:
    /// 1. Delayed Damage Trail + Liquid Light Sheen + Heal Shimmer on the HP bar.
    /// 2. Realistic double-thump Heartbeat ("lub-dub") with soft Additive Glow/Blur that accelerates & flashes crimson below 30% HP.
    /// 3. Turn-reactive Additive Portrait Underglow + Impact Hit Shake & Crimson Flash on damage.
    /// 4. Crisp Mana & Aether chamber starlight pulses whenever Mana refreshes or Aether grows.
    /// </summary>
    public class CommanderHUDVFXController : MonoBehaviour
    {
        public bool isPlayerSide = true;
        public RectTransform hudShakeRoot;
        public Image avatarImage;
        public Image portraitTurnGlow;

        public RectTransform hpDamageTrailRect;
        public Image hpDamageTrailImage;
        public Image hpFillImage;
        public RectTransform hpSheenRect;
        public Image hpSheenImage;

        public RectTransform heartGemRect;
        public Image heartGlowBlur;

        public RectTransform manaTextRect;
        public Image manaPulseFlare;
        public RectTransform aetherTextRect;
        public Image aetherPulseFlare;

        private Vector2 baseHudAnchoredPos;
        private bool basePosCaptured = false;

        private bool hasInitializedStats = false;
        private int lastHp = -1;
        private int lastMaxHp = 400;
        private int lastMana = -1;
        private int lastAether = -1;

        private float currentHpNorm = 1f;
        private float trailHpNorm = 1f;
        private float trailHoldTimer = 0f;

        private float hitShakeTimer = 0f;
        private float hitFlashTimer = 0f;
        private float healFlashTimer = 0f;
        private float manaPulseTimer = 0f;
        private float aetherPulseTimer = 0f;
        private float turnGlowBlend = 0f;
        private float sheenPhase = 0f;
        private float heartPhase = 0f;

        private static Material s_additiveMat;

        private void Awake()
        {
            if (hudShakeRoot == null) hudShakeRoot = GetComponent<RectTransform>();
            if (hudShakeRoot != null)
            {
                baseHudAnchoredPos = hudShakeRoot.anchoredPosition;
                basePosCaptured = true;
            }
            sheenPhase = isPlayerSide ? 0.0f : 1.9f;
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
                if (portraitTurnGlow != null) portraitTurnGlow.material = s_additiveMat;
                if (heartGlowBlur != null) heartGlowBlur.material = s_additiveMat;
                if (hpSheenImage != null) hpSheenImage.material = s_additiveMat;
                if (manaPulseFlare != null) manaPulseFlare.material = s_additiveMat;
                if (aetherPulseFlare != null) aetherPulseFlare.material = s_additiveMat;
            }
        }

        public void SyncStats(int hp, int maxHp, int mana, int aether)
        {
            int safeMax = Mathf.Max(1, maxHp);
            float norm = Mathf.Clamp01((float)hp / safeMax);

            if (!hasInitializedStats)
            {
                hasInitializedStats = true;
                lastHp = hp;
                lastMaxHp = safeMax;
                lastMana = mana;
                lastAether = aether;
                currentHpNorm = norm;
                trailHpNorm = norm;
                ApplyTrailRect();
                return;
            }

            if (hp < lastHp)
            {
                // Took damage: hold the bright trail briefly, then glide down + shake portrait!
                if (trailHpNorm < currentHpNorm) trailHpNorm = currentHpNorm;
                trailHoldTimer = 0.28f;
                hitShakeTimer = 0.28f;
                hitFlashTimer = 0.34f;
            }
            else if (hp > lastHp)
            {
                // Healed: trail snaps up cleanly & green-gold shimmer plays
                trailHpNorm = Mathf.Max(trailHpNorm, norm);
                healFlashTimer = 0.55f;
            }

            if (mana > lastMana)
                manaPulseTimer = 0.52f;

            if (aether > lastAether)
                aetherPulseTimer = 0.58f;

            lastHp = hp;
            lastMaxHp = safeMax;
            lastMana = mana;
            lastAether = aether;
            currentHpNorm = norm;
        }

        private void ApplyTrailRect()
        {
            if (hpDamageTrailRect != null)
            {
                hpDamageTrailRect.anchorMin = Vector2.zero;
                hpDamageTrailRect.anchorMax = new Vector2(Mathf.Clamp01(trailHpNorm), 1f);
                hpDamageTrailRect.offsetMin = Vector2.zero;
                hpDamageTrailRect.offsetMax = Vector2.zero;
            }
        }

        private void Update()
        {
            float dt = Mathf.Min(Time.unscaledDeltaTime, 0.05f);
            if (dt <= 0f) return;

            var gm = GameManager.Instance;
            bool isMyTurn = gm != null && (isPlayerSide ? gm.isPlayerTurn : !gm.isPlayerTurn);
            bool isCriticalHp = currentHpNorm > 0f && currentHpNorm <= 0.30f;

            // 1. Delayed Damage Trail on HP Bar
            if (trailHoldTimer > 0f)
            {
                trailHoldTimer = Mathf.Max(0f, trailHoldTimer - dt);
            }
            else if (trailHpNorm > currentHpNorm)
            {
                trailHpNorm = Mathf.MoveTowards(trailHpNorm, currentHpNorm, dt * 0.42f);
            }
            else if (trailHpNorm < currentHpNorm)
            {
                trailHpNorm = currentHpNorm;
            }
            ApplyTrailRect();

            if (hpDamageTrailImage != null)
            {
                bool showTrail = (trailHpNorm - currentHpNorm) > 0.002f;
                if (hpDamageTrailImage.enabled != showTrail) hpDamageTrailImage.enabled = showTrail;
                if (showTrail)
                {
                    // High-contrast blazing white-gold (Player) / ivory-amber (Enemy) clearly distinct from green & crimson!
                    float flash = hitFlashTimer > 0f ? 1.0f : 0.90f;
                    hpDamageTrailImage.color = isPlayerSide
                        ? new Color(1.0f, 0.93f, 0.54f, flash)
                        : new Color(1.0f, 0.96f, 0.78f, flash);
                }
            }

            // 2. Liquid Light Sheen sweeping strictly across the live HP portion (stops cleanly at current HP!)
            if (hpSheenRect != null && hpSheenImage != null)
            {
                sheenPhase = (sheenPhase + dt) % 4.0f;
                bool activeSweep = currentHpNorm > 0.01f && (sheenPhase < 0.85f || healFlashTimer > 0f);
                if (hpSheenImage.enabled != activeSweep) hpSheenImage.enabled = activeSweep;
                if (activeSweep)
                {
                    float u = healFlashTimer > 0f
                        ? (1f - healFlashTimer / 0.55f)
                        : (sheenPhase / 0.85f);
                    // Because Fill's RectTransform is now sized to [0..currentHpNorm] with RectMask2D,
                    // sweeping 0..1 sweeps strictly from 0 up to the exact live HP tip!
                    float halfW = Mathf.Clamp(0.14f / Mathf.Max(0.20f, currentHpNorm), 0.10f, 0.35f);
                    float xNorm = Mathf.Lerp(-halfW, 1.0f + halfW, u);
                    hpSheenRect.anchorMin = new Vector2(xNorm - halfW, 0f);
                    hpSheenRect.anchorMax = new Vector2(xNorm + halfW, 1f);
                    hpSheenRect.offsetMin = Vector2.zero;
                    hpSheenRect.offsetMax = Vector2.zero;

                    float env = Mathf.Sin(Mathf.Clamp01(u) * Mathf.PI);
                    hpSheenImage.color = healFlashTimer > 0f
                        ? new Color(0.55f, 1.0f, 0.72f, env * 0.82f)
                        : new Color(1.0f, 0.98f, 0.92f, env * 0.38f);
                }
            }

            // HP Fill subtle danger tint pulse when <= 30% HP
            if (hpFillImage != null)
            {
                if (healFlashTimer > 0f)
                {
                    float h = Mathf.Sin((healFlashTimer / 0.55f) * Mathf.PI);
                    hpFillImage.color = Color.Lerp(Color.white, new Color(0.75f, 1.0f, 0.82f, 1f), h * 0.65f);
                }
                else if (isCriticalHp)
                {
                    float alarm = 0.5f + 0.5f * Mathf.Sin(Time.unscaledTime * 7.5f);
                    hpFillImage.color = Color.Lerp(Color.white, new Color(1.0f, 0.42f, 0.42f, 1f), alarm * 0.55f);
                }
                else
                {
                    hpFillImage.color = Color.white;
                }
            }

            // 3. Realistic Double-Thump Heartbeat ("lub-dub") + Soft Glow/Blur
            float bpmRate = isCriticalHp ? 1.85f : 1.05f;
            heartPhase = (heartPhase + dt * bpmRate) % 1.0f;
            float beat1 = Mathf.Exp(-Mathf.Pow((heartPhase - 0.14f) / 0.055f, 2f));
            float beat2 = Mathf.Exp(-Mathf.Pow((heartPhase - 0.31f) / 0.065f, 2f)) * 0.72f;
            float beatVal = Mathf.Clamp01(beat1 + beat2);

            if (heartGemRect != null)
            {
                float amp = isCriticalHp ? 0.16f : 0.095f;
                float s = 1.0f + beatVal * amp + (healFlashTimer > 0f ? 0.08f : 0f);
                heartGemRect.localScale = new Vector3(s, s, 1f);
            }
            if (heartGlowBlur != null)
            {
                Color glowBase = healFlashTimer > 0f
                    ? new Color(0.42f, 1.0f, 0.65f, 1f)
                    : (isCriticalHp ? new Color(1.0f, 0.14f, 0.18f, 1f) : new Color(1.0f, 0.28f, 0.36f, 1f));
                float baseA = isCriticalHp ? 0.42f : 0.24f;
                float peakA = isCriticalHp ? 0.96f : 0.68f;
                glowBase.a = Mathf.Lerp(baseA, peakA, beatVal);
                heartGlowBlur.color = glowBase;
                float gs = (isCriticalHp ? 1.15f : 0.98f) + beatVal * (isCriticalHp ? 0.32f : 0.20f);
                heartGlowBlur.rectTransform.localScale = new Vector3(gs, gs, 1f);
            }

            // 4. Portrait Turn Underglow + Hit Shake & Damage Flash
            turnGlowBlend = Mathf.MoveTowards(turnGlowBlend, isMyTurn ? 1f : 0f, dt * 3.0f);
            if (portraitTurnGlow != null)
            {
                float showStrength = Mathf.Clamp01(turnGlowBlend + (isCriticalHp ? 0.55f : 0f) + (hitFlashTimer > 0f ? 0.8f : 0f));
                bool show = showStrength > 0.01f;
                if (portraitTurnGlow.enabled != show) portraitTurnGlow.enabled = show;
                if (show)
                {
                    float breath = 0.74f + 0.26f * Mathf.Sin(Time.unscaledTime * (isCriticalHp ? 5.5f : 2.3f));
                    Color turnCol = isPlayerSide
                        ? new Color(0.46f, 0.86f, 1.00f, 1f)  // Celestial Cyan-Blue for Player Turn
                        : new Color(0.96f, 0.24f, 0.28f, 1f); // Warlord Crimson for Enemy Turn

                    if (hitFlashTimer > 0f)
                        turnCol = Color.Lerp(turnCol, new Color(1.0f, 0.16f, 0.16f, 1f), Mathf.Clamp01(hitFlashTimer / 0.34f));
                    else if (isCriticalHp)
                        turnCol = Color.Lerp(turnCol, new Color(1.0f, 0.12f, 0.16f, 1f), 0.72f);

                    turnCol.a = Mathf.Clamp01(turnGlowBlend * breath * 0.72f + (isCriticalHp ? beatVal * 0.55f : 0f) + (hitFlashTimer > 0f ? 0.65f : 0f));
                    portraitTurnGlow.color = turnCol;
                    float ps = 1.00f + 0.03f * Mathf.Sin(Time.unscaledTime * 2.0f) + (isCriticalHp ? beatVal * 0.06f : 0f);
                    portraitTurnGlow.rectTransform.localScale = new Vector3(ps, ps, 1f);
                }
            }

            if (hitShakeTimer > 0f)
            {
                hitShakeTimer = Mathf.Max(0f, hitShakeTimer - dt);
                if (hudShakeRoot != null && basePosCaptured)
                {
                    float decay = hitShakeTimer / 0.28f;
                    float sx = Mathf.Sin(Time.unscaledTime * 72f) * 5.2f * decay;
                    float sy = Mathf.Cos(Time.unscaledTime * 61f) * 3.0f * decay;
                    hudShakeRoot.anchoredPosition = baseHudAnchoredPos + new Vector2(sx, sy);
                }
            }
            else if (hudShakeRoot != null && basePosCaptured && hudShakeRoot.anchoredPosition != baseHudAnchoredPos)
            {
                hudShakeRoot.anchoredPosition = baseHudAnchoredPos;
            }

            if (hitFlashTimer > 0f) hitFlashTimer = Mathf.Max(0f, hitFlashTimer - dt);
            if (healFlashTimer > 0f) healFlashTimer = Mathf.Max(0f, healFlashTimer - dt);

            if (avatarImage != null)
            {
                if (hitFlashTimer > 0f)
                {
                    float f = Mathf.Sin((hitFlashTimer / 0.34f) * Mathf.PI);
                    avatarImage.color = Color.Lerp(Color.white, new Color(1.0f, 0.44f, 0.44f, 1f), f * 0.78f);
                }
                else if (healFlashTimer > 0f)
                {
                    float f = Mathf.Sin((healFlashTimer / 0.55f) * Mathf.PI);
                    avatarImage.color = Color.Lerp(Color.white, new Color(0.72f, 1.0f, 0.80f, 1f), f * 0.55f);
                }
                else
                {
                    avatarImage.color = Color.white;
                }
            }

            // 5. Mana & Aether Chamber Starlight Pulses
            if (manaPulseTimer > 0f)
            {
                manaPulseTimer = Mathf.Max(0f, manaPulseTimer - dt);
                float p = Mathf.Sin((manaPulseTimer / 0.52f) * Mathf.PI);
                if (manaPulseFlare != null)
                {
                    if (!manaPulseFlare.enabled) manaPulseFlare.enabled = true;
                    manaPulseFlare.color = new Color(0.68f, 0.56f, 1.0f, p * 0.92f);
                    float s = 0.85f + p * 0.45f;
                    manaPulseFlare.rectTransform.localScale = new Vector3(s, s, 1f);
                }
                if (manaTextRect != null)
                {
                    float ts = 1.0f + p * 0.22f;
                    manaTextRect.localScale = new Vector3(ts, ts, 1f);
                }
            }
            else
            {
                if (manaPulseFlare != null && manaPulseFlare.enabled) manaPulseFlare.enabled = false;
                if (manaTextRect != null && manaTextRect.localScale != Vector3.one) manaTextRect.localScale = Vector3.one;
            }

            if (aetherPulseTimer > 0f)
            {
                aetherPulseTimer = Mathf.Max(0f, aetherPulseTimer - dt);
                float p = Mathf.Sin((aetherPulseTimer / 0.58f) * Mathf.PI);
                if (aetherPulseFlare != null)
                {
                    if (!aetherPulseFlare.enabled) aetherPulseFlare.enabled = true;
                    aetherPulseFlare.color = new Color(0.58f, 1.0f, 0.86f, p * 0.95f);
                    float s = 0.85f + p * 0.48f;
                    aetherPulseFlare.rectTransform.localScale = new Vector3(s, s, 1f);
                }
                if (aetherTextRect != null)
                {
                    float ts = 1.0f + p * 0.24f;
                    aetherTextRect.localScale = new Vector3(ts, ts, 1f);
                }
            }
            else
            {
                if (aetherPulseFlare != null && aetherPulseFlare.enabled) aetherPulseFlare.enabled = false;
                if (aetherTextRect != null && aetherTextRect.localScale != Vector3.one) aetherTextRect.localScale = Vector3.one;
            }
        }
    }
}
