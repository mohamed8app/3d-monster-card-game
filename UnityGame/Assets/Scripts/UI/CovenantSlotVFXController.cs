using System.Collections;
using UnityEngine;
using UnityEngine.UI;
using MonsterCardGame.Data;

namespace MonsterCardGame.UI
{
    /// <summary>
    /// Animates two heavy forged-iron chains wrapping across the octagonal Covenant card
    /// followed by a sculpted iron-bronze Padlock clamping shut at the center intersection:
    /// - Bind: Chain 1 sweeps across (+22°), Chain 2 crosses (-22°), then Padlock slams & locks steady.
    /// - Break / Oblivion: Those exact same two chains snap in half & whip outward while the exact same
    ///   Padlock cracks down the middle into two glowing halves and fades out with sparks.
    /// </summary>
    public class CovenantSlotVFXController : MonoBehaviour
    {
        public Image chain1Full;
        public Image chain2Full;
        public Image chain1LeftHalf;
        public Image chain1RightHalf;
        public Image chain2LeftHalf;
        public Image chain2RightHalf;
        public Image padlockIntact;
        public Image padlockLeftHalf;
        public Image padlockRightHalf;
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

        private static void SetChainVisual(Image img, bool active, float fill, Color col)
        {
            if (img == null) return;
            img.gameObject.SetActive(active);
            img.fillAmount = fill;
            img.color = col;
            img.rectTransform.anchoredPosition = Vector2.zero;
            img.rectTransform.localScale = Vector3.one;
        }

        public void ResetImmediate(bool bound)
        {
            if (animCo != null) { StopCoroutine(animCo); animCo = null; }
            isBound = bound;

            SetChainVisual(chain1Full, bound, bound ? 1f : 0f, Color.white);
            SetChainVisual(chain2Full, bound, bound ? 1f : 0f, Color.white);
            if (chain1LeftHalf != null) chain1LeftHalf.gameObject.SetActive(false);
            if (chain1RightHalf != null) chain1RightHalf.gameObject.SetActive(false);
            if (chain2LeftHalf != null) chain2LeftHalf.gameObject.SetActive(false);
            if (chain2RightHalf != null) chain2RightHalf.gameObject.SetActive(false);

            if (padlockIntact != null)
            {
                padlockIntact.gameObject.SetActive(bound);
                padlockIntact.color = Color.white;
                padlockIntact.rectTransform.anchoredPosition = Vector2.zero;
                padlockIntact.rectTransform.localScale = Vector3.one;
            }
            if (padlockLeftHalf != null) padlockLeftHalf.gameObject.SetActive(false);
            if (padlockRightHalf != null) padlockRightHalf.gameObject.SetActive(false);
            if (lockSparkImage != null) lockSparkImage.gameObject.SetActive(false);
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
                    animCo = StartCoroutine(AnimateChainsWrapAndLock());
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
                    animCo = StartCoroutine(AnimateChainsAndLockBreak());
                }
                else
                {
                    ResetImmediate(false);
                }
            }
        }

        public void TriggerBreakShatter()
        {
            isBound = false;
            lastCovenantId = -1;
            if (isActiveAndEnabled)
            {
                if (animCo != null) StopCoroutine(animCo);
                animCo = StartCoroutine(AnimateChainsAndLockBreak());
            }
            else
            {
                ResetImmediate(false);
            }
        }

        private IEnumerator AnimateChainsWrapAndLock()
        {
            EnsureAdditiveMat();
            if (chain1LeftHalf != null) chain1LeftHalf.gameObject.SetActive(false);
            if (chain1RightHalf != null) chain1RightHalf.gameObject.SetActive(false);
            if (chain2LeftHalf != null) chain2LeftHalf.gameObject.SetActive(false);
            if (chain2RightHalf != null) chain2RightHalf.gameObject.SetActive(false);
            if (padlockLeftHalf != null) padlockLeftHalf.gameObject.SetActive(false);
            if (padlockRightHalf != null) padlockRightHalf.gameObject.SetActive(false);
            if (padlockIntact != null) padlockIntact.gameObject.SetActive(false);
            if (lockSparkImage != null) lockSparkImage.gameObject.SetActive(false);

            SetChainVisual(chain1Full, true, 0f, Color.white);
            SetChainVisual(chain2Full, true, 0f, Color.white);
            if (chain1Full != null) chain1Full.transform.SetAsLastSibling();
            if (chain2Full != null) chain2Full.transform.SetAsLastSibling();

            // Phase 1 (0.00 -> 0.56s): Chain 1 sweeps across (+22 deg), then Chain 2 crosses (-22 deg)!
            const float wrapTotal = 0.56f;
            float t = 0f;
            while (t < wrapTotal)
            {
                t += Mathf.Min(Time.unscaledDeltaTime, 0.05f);
                float u1 = Mathf.Clamp01(t / 0.36f);
                float e1 = 1f - (1f - u1) * (1f - u1) * (1f - u1);
                if (chain1Full != null)
                {
                    chain1Full.fillAmount = e1;
                    chain1Full.color = new Color(1f, 1f, 1f, Mathf.Clamp01(u1 * 3f));
                }

                float u2 = Mathf.Clamp01((t - 0.18f) / 0.38f);
                float e2 = 1f - (1f - u2) * (1f - u2) * (1f - u2);
                if (chain2Full != null)
                {
                    chain2Full.fillAmount = e2;
                    chain2Full.color = new Color(1f, 1f, 1f, u2 > 0f ? Mathf.Clamp01(u2 * 3f) : 0f);
                }
                yield return null;
            }
            if (chain1Full != null) { chain1Full.fillAmount = 1f; chain1Full.color = Color.white; }
            if (chain2Full != null) { chain2Full.fillAmount = 1f; chain2Full.color = Color.white; }

            // Phase 2 (0.56 -> 0.86s): Padlock slams onto the center intersection + golden clamp flash!
            if (padlockIntact != null)
            {
                padlockIntact.gameObject.SetActive(true);
                padlockIntact.transform.SetAsLastSibling();
                padlockIntact.rectTransform.anchoredPosition = Vector2.zero;
            }
            if (lockSparkImage != null)
            {
                lockSparkImage.gameObject.SetActive(true);
                lockSparkImage.transform.SetAsLastSibling();
            }

            const float slamDur = 0.30f;
            t = 0f;
            while (t < slamDur)
            {
                t += Mathf.Min(Time.unscaledDeltaTime, 0.05f);
                float u = Mathf.Clamp01(t / slamDur);
                if (padlockIntact != null)
                {
                    float sc = u < 0.40f
                        ? Mathf.Lerp(1.65f, 0.90f, (u / 0.40f) * (u / 0.40f))
                        : Mathf.Lerp(0.90f, 1.00f, (u - 0.40f) / 0.60f);
                    padlockIntact.rectTransform.localScale = new Vector3(sc, sc, 1f);
                    padlockIntact.color = new Color(1f, 1f, 1f, Mathf.Clamp01(u * 4f));
                }
                if (lockSparkImage != null)
                {
                    float su = Mathf.Clamp01((u - 0.28f) / 0.72f);
                    float flash = u >= 0.28f ? Mathf.Sin(su * Mathf.PI) : 0f;
                    lockSparkImage.color = new Color(1.0f, 0.88f, 0.50f, flash * 0.96f);
                    float s = Mathf.Lerp(0.50f, 1.45f, su);
                    lockSparkImage.rectTransform.localScale = new Vector3(s, s, 1f);
                }
                yield return null;
            }

            if (padlockIntact != null)
            {
                padlockIntact.rectTransform.localScale = Vector3.one;
                padlockIntact.color = Color.white;
            }
            if (lockSparkImage != null) lockSparkImage.gameObject.SetActive(false);
            animCo = null;
        }

        private IEnumerator AnimateChainsAndLockBreak()
        {
            EnsureAdditiveMat();

            // Phase 1 (0.00 -> 0.13s): Violent metallic strain tremor right before snapping!
            const float strainDur = 0.13f;
            float ts = 0f;
            while (ts < strainDur)
            {
                ts += Mathf.Min(Time.unscaledDeltaTime, 0.05f);
                float jx = Mathf.Sin(ts * 96f) * 3.8f;
                float jy = Mathf.Cos(ts * 82f) * 2.0f;
                Color strainTint = Color.Lerp(Color.white, new Color(1.0f, 0.72f, 0.42f, 1f), ts / strainDur);
                if (padlockIntact != null && padlockIntact.gameObject.activeSelf)
                {
                    padlockIntact.rectTransform.anchoredPosition = new Vector2(jx, jy);
                    padlockIntact.color = strainTint;
                }
                if (chain1Full != null && chain1Full.gameObject.activeSelf)
                    chain1Full.rectTransform.anchoredPosition = new Vector2(jx * 0.6f, 0f);
                if (chain2Full != null && chain2Full.gameObject.activeSelf)
                    chain2Full.rectTransform.anchoredPosition = new Vector2(-jx * 0.6f, 0f);
                yield return null;
            }

            // Hide intact chains & padlock, immediately spawn their EXACT split halves in the same positions!
            if (chain1Full != null) chain1Full.gameObject.SetActive(false);
            if (chain2Full != null) chain2Full.gameObject.SetActive(false);
            if (padlockIntact != null) padlockIntact.gameObject.SetActive(false);

            InitSplitHalf(chain1LeftHalf, 22f);
            InitSplitHalf(chain1RightHalf, 22f);
            InitSplitHalf(chain2LeftHalf, -22f);
            InitSplitHalf(chain2RightHalf, -22f);
            InitSplitHalf(padlockLeftHalf, 0f);
            InitSplitHalf(padlockRightHalf, 0f);

            if (lockSparkImage != null)
            {
                lockSparkImage.gameObject.SetActive(true);
                lockSparkImage.transform.SetAsLastSibling();
            }

            // Phase 2 (0.13 -> 0.76s): Chains whip & recoil outward, Padlock cracks apart into two halves + fade out!
            const float breakDur = 0.64f;
            float t = 0f;
            while (t < breakDur)
            {
                t += Mathf.Min(Time.unscaledDeltaTime, 0.05f);
                float u = Mathf.Clamp01(t / breakDur);
                float ease = 1f - (1f - u) * (1f - u);
                float drop = u * u * 26f;
                float alpha = u < 0.22f ? 1f : Mathf.Pow(1f - (u - 0.22f) / 0.78f, 1.25f);
                Color col = new Color(1f, 1f, 1f, Mathf.Clamp01(alpha));

                // Chain 1 (+22 deg): Left half recoils left-down, Right half recoils right-up
                AnimateHalf(chain1LeftHalf,  new Vector2(-34f * ease, -14f * ease - drop * 0.7f), 22f + 24f * ease, col);
                AnimateHalf(chain1RightHalf, new Vector2( 34f * ease,  14f * ease - drop * 0.7f), 22f - 24f * ease, col);
                // Chain 2 (-22 deg): Left half recoils left-up, Right half recoils right-down
                AnimateHalf(chain2LeftHalf,  new Vector2(-34f * ease,  14f * ease - drop * 0.7f), -22f - 24f * ease, col);
                AnimateHalf(chain2RightHalf, new Vector2( 34f * ease, -14f * ease - drop * 0.7f), -22f + 24f * ease, col);

                // Exact same Padlock splits cleanly in half, flying apart & tumbling downward!
                AnimateHalf(padlockLeftHalf,  new Vector2(-30f * ease, 8f * ease - drop),  36f * ease, col);
                AnimateHalf(padlockRightHalf, new Vector2( 30f * ease, 8f * ease - drop), -36f * ease, col);

                if (lockSparkImage != null)
                {
                    float flash = u < 0.52f ? Mathf.Sin((u / 0.52f) * Mathf.PI) : 0f;
                    lockSparkImage.color = new Color(1.0f, 0.78f, 0.42f, flash * 0.98f);
                    float s = Mathf.Lerp(0.75f, 1.90f, ease);
                    lockSparkImage.rectTransform.localScale = new Vector3(s, s, 1f);
                }
                yield return null;
            }

            if (chain1LeftHalf != null) chain1LeftHalf.gameObject.SetActive(false);
            if (chain1RightHalf != null) chain1RightHalf.gameObject.SetActive(false);
            if (chain2LeftHalf != null) chain2LeftHalf.gameObject.SetActive(false);
            if (chain2RightHalf != null) chain2RightHalf.gameObject.SetActive(false);
            if (padlockLeftHalf != null) padlockLeftHalf.gameObject.SetActive(false);
            if (padlockRightHalf != null) padlockRightHalf.gameObject.SetActive(false);
            if (lockSparkImage != null) lockSparkImage.gameObject.SetActive(false);
            animCo = null;
        }

        private static void InitSplitHalf(Image img, float rotZ)
        {
            if (img == null) return;
            img.gameObject.SetActive(true);
            img.transform.SetAsLastSibling();
            img.color = Color.white;
            img.rectTransform.anchoredPosition = Vector2.zero;
            img.rectTransform.localScale = Vector3.one;
            img.rectTransform.localRotation = Quaternion.Euler(0f, 0f, rotZ);
        }

        private static void AnimateHalf(Image img, Vector2 pos, float rotZ, Color col)
        {
            if (img == null) return;
            img.rectTransform.anchoredPosition = pos;
            img.rectTransform.localRotation = Quaternion.Euler(0f, 0f, rotZ);
            img.color = col;
        }
    }
}
