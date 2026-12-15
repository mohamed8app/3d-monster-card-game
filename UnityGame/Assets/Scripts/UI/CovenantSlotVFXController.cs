using System.Collections;
using UnityEngine;
using UnityEngine.UI;
using MonsterCardGame.Data;

namespace MonsterCardGame.UI
{
    /// <summary>
    /// Animates the forged-iron Covenant Binding Chain & Padlock around the Covenant Slot:
    /// - When a Covenant is placed: heavy chains sweep & wrap clockwise around the card perimeter (0 -> 360 deg),
    ///   then clamp-lock shut with a crisp metallic recoil & golden lock flash, staying locked & steady.
    /// - When the Covenant is broken / cancelled / muted by Oblivion: plays a violent metallic tremor,
    ///   shatters the chains & padlock outward with sparks, and smoothly fades out.
    /// </summary>
    public class CovenantSlotVFXController : MonoBehaviour
    {
        public Image chainLockedImage;
        public Image chainShatterImage;
        public Image lockSparkImage;

        private bool isBound = false;
        private int lastCovenantId = -1;
        private Coroutine animCo;
        private static Material s_additiveMat;

        private void Awake()
        {
            EnsureAdditiveMat();
            ResetImmediate(false);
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
            if (s_additiveMat != null && lockSparkImage != null)
                lockSparkImage.material = s_additiveMat;
        }

        public void ResetImmediate(bool bound)
        {
            if (animCo != null) { StopCoroutine(animCo); animCo = null; }
            isBound = bound;
            if (chainLockedImage != null)
            {
                chainLockedImage.type = Image.Type.Filled;
                chainLockedImage.fillMethod = Image.FillMethod.Radial360;
                chainLockedImage.fillOrigin = (int)Image.Origin360.Bottom;
                chainLockedImage.fillClockwise = true;
                chainLockedImage.fillAmount = bound ? 1f : 0f;
                chainLockedImage.color = bound ? Color.white : new Color(1f, 1f, 1f, 0f);
                chainLockedImage.rectTransform.localScale = Vector3.one;
                chainLockedImage.rectTransform.anchoredPosition = Vector2.zero;
                chainLockedImage.gameObject.SetActive(bound);
            }
            if (chainShatterImage != null)
            {
                chainShatterImage.color = new Color(1f, 1f, 1f, 0f);
                chainShatterImage.gameObject.SetActive(false);
            }
            if (lockSparkImage != null)
            {
                lockSparkImage.color = new Color(1f, 1f, 1f, 0f);
                lockSparkImage.gameObject.SetActive(false);
            }
        }

        public void SyncCovenant(CardData covenant, bool isMuted)
        {
            bool shouldBeBound = (covenant != null && !isMuted);
            int covId = covenant != null ? covenant.id : -1;

            if (shouldBeBound && (!isBound || covId != lastCovenantId))
            {
                isBound = true;
                lastCovenantId = covId;
                if (isActiveAndEnabled)
                {
                    if (animCo != null) StopCoroutine(animCo);
                    animCo = StartCoroutine(AnimateBindWrapAndLock());
                }
                else
                {
                    ResetImmediate(true);
                }
            }
            else if (!shouldBeBound && isBound)
            {
                isBound = false;
                lastCovenantId = -1;
                if (isActiveAndEnabled)
                {
                    if (animCo != null) StopCoroutine(animCo);
                    animCo = StartCoroutine(AnimateShatterAndBreak());
                }
                else
                {
                    ResetImmediate(false);
                }
            }
        }

        /// <summary>
        /// Explicitly triggers the break/shatter animation (used by Oblivion / Simulator Break test).
        /// </summary>
        public void TriggerBreakShatter()
        {
            isBound = false;
            lastCovenantId = -1;
            if (isActiveAndEnabled)
            {
                if (animCo != null) StopCoroutine(animCo);
                animCo = StartCoroutine(AnimateShatterAndBreak());
            }
            else
            {
                ResetImmediate(false);
            }
        }

        private IEnumerator AnimateBindWrapAndLock()
        {
            EnsureAdditiveMat();
            if (chainShatterImage != null) chainShatterImage.gameObject.SetActive(false);

            if (chainLockedImage != null)
            {
                chainLockedImage.gameObject.SetActive(true);
                chainLockedImage.transform.SetAsLastSibling();
                chainLockedImage.type = Image.Type.Filled;
                chainLockedImage.fillMethod = Image.FillMethod.Radial360;
                chainLockedImage.fillOrigin = (int)Image.Origin360.Bottom;
                chainLockedImage.fillClockwise = true;
                chainLockedImage.fillAmount = 0f;
                chainLockedImage.color = new Color(1f, 1f, 1f, 0f);
                chainLockedImage.rectTransform.anchoredPosition = Vector2.zero;
                chainLockedImage.rectTransform.localScale = Vector3.one * 1.12f;
            }

            // Phase 1 (0.00 -> 0.62s): Heavy chains wrap clockwise around the Covenant perimeter link-by-link!
            const float wrapDur = 0.62f;
            float t = 0f;
            while (t < wrapDur)
            {
                t += Mathf.Min(Time.unscaledDeltaTime, 0.05f);
                float u = Mathf.Clamp01(t / wrapDur);
                float ease = 1f - (1f - u) * (1f - u) * (1f - u);
                if (chainLockedImage != null)
                {
                    chainLockedImage.fillAmount = ease;
                    chainLockedImage.color = new Color(1f, 1f, 1f, Mathf.Clamp01(u * 2.5f));
                    float sc = Mathf.Lerp(1.12f, 1.03f, ease);
                    chainLockedImage.rectTransform.localScale = new Vector3(sc, sc, 1f);
                }
                yield return null;
            }

            // Phase 2 (0.62 -> 0.88s): Metallic Clamp-Lock snap + golden lock spark flash at the bottom padlock!
            if (lockSparkImage != null)
            {
                lockSparkImage.gameObject.SetActive(true);
                lockSparkImage.transform.SetAsLastSibling();
            }

            const float clampDur = 0.26f;
            t = 0f;
            while (t < clampDur)
            {
                t += Mathf.Min(Time.unscaledDeltaTime, 0.05f);
                float u = Mathf.Clamp01(t / clampDur);
                if (chainLockedImage != null)
                {
                    chainLockedImage.fillAmount = 1f;
                    // Snappy heavy iron tighten: 1.03 -> 0.96 -> 1.00
                    float sc = u < 0.35f
                        ? Mathf.Lerp(1.03f, 0.96f, u / 0.35f)
                        : Mathf.Lerp(0.96f, 1.00f, (u - 0.35f) / 0.65f);
                    chainLockedImage.rectTransform.localScale = new Vector3(sc, sc, 1f);
                    chainLockedImage.color = Color.white;
                }
                if (lockSparkImage != null)
                {
                    float flash = Mathf.Sin(u * Mathf.PI);
                    lockSparkImage.color = new Color(1.0f, 0.88f, 0.52f, flash * 0.96f);
                    float s = Mathf.Lerp(0.55f, 1.35f, u);
                    lockSparkImage.rectTransform.localScale = new Vector3(s, s, 1f);
                }
                yield return null;
            }

            if (chainLockedImage != null)
            {
                chainLockedImage.fillAmount = 1f;
                chainLockedImage.rectTransform.localScale = Vector3.one;
                chainLockedImage.color = Color.white;
            }
            if (lockSparkImage != null) lockSparkImage.gameObject.SetActive(false);
            animCo = null;
        }

        private IEnumerator AnimateShatterAndBreak()
        {
            EnsureAdditiveMat();

            // Phase 1 (0.00 -> 0.12s): Brief violent metallic strain tremor right before the padlock snaps!
            if (chainLockedImage != null && chainLockedImage.gameObject.activeSelf)
            {
                const float strainDur = 0.12f;
                float ts = 0f;
                while (ts < strainDur)
                {
                    ts += Mathf.Min(Time.unscaledDeltaTime, 0.05f);
                    float shake = Mathf.Sin(ts * 95f) * 3.8f;
                    chainLockedImage.rectTransform.anchoredPosition = new Vector2(shake, 0f);
                    chainLockedImage.color = Color.Lerp(Color.white, new Color(1.0f, 0.72f, 0.45f, 1f), ts / strainDur);
                    yield return null;
                }
                chainLockedImage.rectTransform.anchoredPosition = Vector2.zero;
                chainLockedImage.gameObject.SetActive(false);
            }

            // Phase 2 (0.12 -> 0.72s): Padlock & iron links burst outward + golden-violet flash + smooth Fade out!
            if (chainShatterImage != null)
            {
                chainShatterImage.gameObject.SetActive(true);
                chainShatterImage.transform.SetAsLastSibling();
                chainShatterImage.rectTransform.localScale = Vector3.one * 0.96f;
                chainShatterImage.color = Color.white;
            }
            if (lockSparkImage != null)
            {
                lockSparkImage.gameObject.SetActive(true);
                lockSparkImage.transform.SetAsLastSibling();
            }

            const float burstDur = 0.62f;
            float t = 0f;
            while (t < burstDur)
            {
                t += Mathf.Min(Time.unscaledDeltaTime, 0.05f);
                float u = Mathf.Clamp01(t / burstDur);
                float ease = 1f - (1f - u) * (1f - u);

                if (chainShatterImage != null)
                {
                    float sc = Mathf.Lerp(0.96f, 1.38f, ease);
                    chainShatterImage.rectTransform.localScale = new Vector3(sc, sc, 1f);
                    float a = u < 0.25f ? 1f : Mathf.Pow(1f - (u - 0.25f) / 0.75f, 1.25f);
                    chainShatterImage.color = new Color(1f, 1f, 1f, Mathf.Clamp01(a));
                }
                if (lockSparkImage != null)
                {
                    float flash = Mathf.Sin(Mathf.Clamp01(u / 0.55f) * Mathf.PI) * (u < 0.55f ? 1f : 0f);
                    lockSparkImage.color = new Color(0.92f, 0.65f, 1.0f, flash * 0.95f);
                    float s = Mathf.Lerp(0.75f, 1.85f, ease);
                    lockSparkImage.rectTransform.localScale = new Vector3(s, s, 1f);
                }
                yield return null;
            }

            if (chainShatterImage != null) chainShatterImage.gameObject.SetActive(false);
            if (lockSparkImage != null) lockSparkImage.gameObject.SetActive(false);
            animCo = null;
        }
    }
}
