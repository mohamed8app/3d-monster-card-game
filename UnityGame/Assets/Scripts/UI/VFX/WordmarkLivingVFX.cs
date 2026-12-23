using UnityEngine;
using UnityEngine.UI;

namespace MonsterCardGame.UI.VFX
{
    /// <summary>
    /// Living AAA visual presentation controller for the "DECK ✦ OF ✦ VEILS" Wordmark
    /// across PC (16:9), Mobile (20:9), and Loading Screen:
    /// 1. Metallic diagonal light sweep + subtle flowing veil-color shimmer shader on the letters
    /// 2. Soft breathing back-glow behind the wordmark
    /// 3. Twin alternating starlight glints locked precisely onto the two ✦ stars flanking "OF"
    /// 4. Rising golden sparks & moonlit cyan star-motes
    /// 5. Gentle cinematic micro-float (zero stretch, preserves exact native aspect ratio!)
    /// </summary>
    public class WordmarkLivingVFX : MonoBehaviour
    {
        private static readonly int AnimTimeId = Shader.PropertyToID("_AnimTime");
        private static readonly int SweepIntId = Shader.PropertyToID("_SweepIntensity");
        private static readonly int FlowIntId  = Shader.PropertyToID("_ColorFlowIntensity");

        // Exact measured normalized UV centers of the two ✦ diamond stars in deck_of_veils_wordmark.png
        private static readonly Vector2 LeftStarAnchor  = new Vector2(0.4278f, 0.4926f);
        private static readonly Vector2 RightStarAnchor = new Vector2(0.5686f, 0.5148f);

        private bool isMiniMode = false;
        private RawImage wordmarkImage;
        private Material shimmerMat;
        private RectTransform selfRt;
        private Vector2 baseAnchoredPos;
        private bool basePosCaptured = false;

        private RawImage backGlowImg;
        private RawImage leftStarFlare;
        private RawImage rightStarFlare;

        public static WordmarkLivingVFX Attach(GameObject wordmarkObj, bool isMini = false)
        {
            if (wordmarkObj == null) return null;
            var existing = wordmarkObj.GetComponent<WordmarkLivingVFX>();
            if (existing != null) return existing;

            var comp = wordmarkObj.AddComponent<WordmarkLivingVFX>();
            comp.Initialize(isMini);
            return comp;
        }

        private void Initialize(bool mini)
        {
            isMiniMode = mini;
            selfRt = GetComponent<RectTransform>();
            wordmarkImage = GetComponent<RawImage>();

            if (selfRt != null)
            {
                baseAnchoredPos = selfRt.anchoredPosition;
                basePosCaptured = true;
            }

            // 1. Custom Metallic Light Sweep + Flowing Veil Color Shimmer Shader on the wordmark itself
            if (wordmarkImage != null)
            {
                Shader sh = Resources.Load<Shader>("Shaders/WordmarkLivingShimmer") ?? Shader.Find("UI/WordmarkLivingShimmer");
                if (sh != null)
                {
                    shimmerMat = new Material(sh);
                    shimmerMat.hideFlags = HideFlags.HideAndDontSave;
                    shimmerMat.SetFloat(SweepIntId, isMiniMode ? 0.72f : 1.08f);
                    shimmerMat.SetFloat(FlowIntId,  isMiniMode ? 0.18f : 0.34f);
                    wordmarkImage.material = shimmerMat;
                }
            }

            if (isMiniMode) return; // Keep TopBar mini wordmark sleek & calm (metallic sweep only!)

            Material addMat = CardStatusParticleVFX.GetAdditiveUIMaterial();

            // 2. Soft Breathing Royal Back-Glow placed strictly behind the wordmark (inside parent box!)
            Transform backParent = transform.parent != null ? transform.parent : transform;
            Texture2D glowTex = Resources.Load<Texture2D>("StatusVFX/vfx_combat_num_bloom")
                             ?? Resources.Load<Texture2D>("StatusVFX/vfx_evo_underglow");
            if (glowTex != null)
            {
                var bgObj = new GameObject("WordmarkBreathBackGlow", typeof(RectTransform), typeof(RawImage));
                bgObj.transform.SetParent(backParent, false);
                bgObj.transform.SetAsFirstSibling();
                var bgRt = bgObj.GetComponent<RectTransform>();
                bgRt.anchorMin = new Vector2(0.04f, -0.25f);
                bgRt.anchorMax = new Vector2(0.96f, 1.25f);
                bgRt.offsetMin = Vector2.zero;
                bgRt.offsetMax = Vector2.zero;
                backGlowImg = bgObj.GetComponent<RawImage>();
                backGlowImg.texture = glowTex;
                backGlowImg.color = new Color(1.0f, 0.80f, 0.36f, 0.24f);
                backGlowImg.raycastTarget = false;
                if (addMat != null) backGlowImg.material = addMat;
            }

            // 3. Twin Starlight Flares locked precisely onto the two ✦ stars flanking "OF"
            Texture2D starTex = Resources.Load<Texture2D>("UI/Marble/vfx_deck_sapphire_gem_flare")
                             ?? Resources.Load<Texture2D>("StatusVFX/vfx_combat_num_spark");
            if (starTex != null)
            {
                leftStarFlare  = CreateStarFlare("LeftStarGlint",  LeftStarAnchor,  starTex, addMat);
                rightStarFlare = CreateStarFlare("RightStarGlint", RightStarAnchor, starTex, addMat);
            }

            // 4. Rising Golden Sparks & Celestial Motes emitter across the wordmark
            var sparkObj = new GameObject("WordmarkRisingSparks", typeof(RectTransform), typeof(WordmarkSparkParticles));
            sparkObj.transform.SetParent(transform, false);
            var spRt = sparkObj.GetComponent<RectTransform>();
            spRt.anchorMin = new Vector2(-0.04f, -0.15f);
            spRt.anchorMax = new Vector2(1.04f, 1.35f);
            spRt.offsetMin = Vector2.zero;
            spRt.offsetMax = Vector2.zero;
        }

        private RawImage CreateStarFlare(string goName, Vector2 anchor, Texture2D tex, Material addMat)
        {
            var obj = new GameObject(goName, typeof(RectTransform), typeof(RawImage));
            obj.transform.SetParent(transform, false);
            var rt = obj.GetComponent<RectTransform>();
            rt.anchorMin = anchor;
            rt.anchorMax = anchor;
            rt.pivot = new Vector2(0.5f, 0.5f);
            rt.anchoredPosition = Vector2.zero;
            float sz = UILayoutProfile.IsMobile ? 34f : 42f;
            rt.sizeDelta = new Vector2(sz, sz);
            var img = obj.GetComponent<RawImage>();
            img.texture = tex;
            img.color = new Color(1.0f, 0.94f, 0.72f, 0.75f);
            img.raycastTarget = false;
            if (addMat != null) img.material = addMat;
            return img;
        }

        private void Update()
        {
            float t = Time.unscaledTime;

            // Update shader time
            if (shimmerMat != null)
            {
                shimmerMat.SetFloat(AnimTimeId, t);
            }

            if (isMiniMode) return;

            // 5. Subtle cinematic vertical micro-float (zero stretch!)
            if (selfRt != null && basePosCaptured)
            {
                float floatAmp = UILayoutProfile.IsMobile ? 2.4f : 3.2f;
                float dy = Mathf.Sin(t * 1.45f) * floatAmp;
                selfRt.anchoredPosition = new Vector2(baseAnchoredPos.x, baseAnchoredPos.y + dy);
            }

            // Breathing golden-moonlit back-glow
            if (backGlowImg != null)
            {
                float b = 0.5f + 0.5f * Mathf.Sin(t * 1.35f);
                float hueShift = 0.5f + 0.5f * Mathf.Sin(t * 0.65f);
                Color c = Color.Lerp(new Color(1.00f, 0.78f, 0.34f, 1f), new Color(0.42f, 0.82f, 1.00f, 1f), hueShift * 0.35f);
                c.a = Mathf.Lerp(0.16f, 0.32f, b);
                backGlowImg.color = c;
            }

            // Twin alternating starlight glints on ✦ OF ✦
            if (leftStarFlare != null)
            {
                float p1 = 0.5f + 0.5f * Mathf.Sin(t * 2.4f);
                float sc1 = Mathf.Lerp(0.72f, 1.24f, p1 * p1);
                leftStarFlare.rectTransform.localScale = new Vector3(sc1, sc1, 1f);
                leftStarFlare.rectTransform.localRotation = Quaternion.Euler(0f, 0f, Mathf.Sin(t * 0.9f) * 18f);
                leftStarFlare.color = Color.Lerp(
                    new Color(1.00f, 0.88f, 0.52f, 0.36f),
                    new Color(1.00f, 0.98f, 0.88f, 0.96f),
                    p1 * p1);
            }

            if (rightStarFlare != null)
            {
                float p2 = 0.5f + 0.5f * Mathf.Sin(t * 2.4f + Mathf.PI * 0.85f);
                float sc2 = Mathf.Lerp(0.72f, 1.24f, p2 * p2);
                rightStarFlare.rectTransform.localScale = new Vector3(sc2, sc2, 1f);
                rightStarFlare.rectTransform.localRotation = Quaternion.Euler(0f, 0f, -Mathf.Sin(t * 0.9f) * 18f);
                rightStarFlare.color = Color.Lerp(
                    new Color(0.55f, 0.90f, 1.00f, 0.36f),
                    new Color(1.00f, 0.98f, 0.92f, 0.96f),
                    p2 * p2);
            }
        }

        private void OnDestroy()
        {
            if (shimmerMat != null)
            {
                Destroy(shimmerMat);
                shimmerMat = null;
            }
        }
    }
}
