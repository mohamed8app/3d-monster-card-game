using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;
using MonsterCardGame.Data;

namespace MonsterCardGame.UI
{
    /// <summary>
    /// Displays a large, dead-center, screen-facing (1:1 circular, zero rotation) Covenant Seal
    /// melted smoothly into the battlefield via CovenantGroundSealUI.shader:
    /// 1. 0.00s -> 0.65s : Smooth feathered 360-degree radial inscription with a glowing leading tip.
    /// 2. 0.48s -> 1.50s : Center Covenant Rune glyph (dark stone stripped cleanly) ignites steadily.
    /// 3. 1.50s -> 1.70s : Incandescent Flash Surge peak.
    /// 4. 1.70s -> 2.00s : Crisp flash dissolve into nothing.
    ///
    /// Asset convention (Resources/VFX/GroundSeals/):
    ///   seal_{playstyle}_lv{1|2|3}   (lv1 = T1-T2, lv2 = T3-T5, lv3 = T6-T7)
    /// </summary>
    public class CovenantGroundSealVFX : MonoBehaviour
    {
        private const float TotalDuration = 2.0f;
        private const float RadialRevealDuration = 0.65f;
        private const float FlashStartTime = 1.50f;
        private const float FlashPeakTime = 1.70f;

        private RectTransform _rootRt;
        private RectTransform _scaleHost;
        private Image _outerSealImg;
        private Image _centerRuneImg;
        private Material _outerMat;
        private Material _runeMat;
        private Coroutine _activeCo;

        private static readonly int PropReveal = Shader.PropertyToID("_Reveal");
        private static readonly int PropLumaLow = Shader.PropertyToID("_LumaCutLow");
        private static readonly int PropLumaHigh = Shader.PropertyToID("_LumaCutHigh");
        private static readonly int PropFlash = Shader.PropertyToID("_Flash");
        private static readonly int PropShimmer = Shader.PropertyToID("_Shimmer");
        private static readonly int PropSoftCircle = Shader.PropertyToID("_SoftCircleEdge");

        private static readonly Dictionary<string, Sprite> _sealCache = new Dictionary<string, Sprite>();
        private static readonly Dictionary<int, Sprite> _runeCache = new Dictionary<int, Sprite>();

        public static CovenantGroundSealVFX GetOrCreate(Transform screenHost, bool isPlayerSide)
        {
            if (screenHost == null) return null;
            // Single dead-center arena seal host (exact center of the battlefield)
            const string goName = "CovenantGroundSeal_Center";
            Transform existing = screenHost.Find(goName);
            if (existing != null)
            {
                var ctrl = existing.GetComponent<CovenantGroundSealVFX>();
                if (ctrl != null)
                {
                    ctrl.ApplyCenterAnchors();
                    ctrl.PositionUnderBattleSlots(screenHost);
                    return ctrl;
                }
            }

            var obj = new GameObject(goName);
            obj.transform.SetParent(screenHost, false);
            var rt = obj.AddComponent<RectTransform>();

            var comp = obj.AddComponent<CovenantGroundSealVFX>();
            comp.Initialize(rt);
            comp.ApplyCenterAnchors();
            comp.PositionUnderBattleSlots(screenHost);
            obj.SetActive(false);
            return comp;
        }

        private void ApplyCenterAnchors()
        {
            if (_rootRt == null) return;
            // Outer container 72% height so the delicate high-altitude circle inside the generous black margin
            // renders at ~42% screen height — matching env_air_3.mp4's exact arena clearing scale!
            _rootRt.anchorMin = new Vector2(0.14f, 0.14f);
            _rootRt.anchorMax = new Vector2(0.86f, 0.86f);
            _rootRt.offsetMin = Vector2.zero;
            _rootRt.offsetMax = Vector2.zero;
        }

        private void PositionUnderBattleSlots(Transform screenHost)
        {
            if (screenHost == null) return;
            // Place UNDER atmosphere/fog overlays and BattleSlotsOverlay so fog, dust, and monster cards
            // pass naturally ABOVE the distant ground seal!
            int targetIdx = -1;
            for (int i = 0; i < screenHost.childCount; i++)
            {
                string n = screenHost.GetChild(i).name;
                if (n.IndexOf("Atmosphere", System.StringComparison.OrdinalIgnoreCase) >= 0 ||
                    n.Equals("BattleSlotsOverlay", System.StringComparison.OrdinalIgnoreCase))
                {
                    targetIdx = i;
                    break;
                }
            }
            if (targetIdx >= 0)
                transform.SetSiblingIndex(targetIdx);
        }

        private void Initialize(RectTransform rootRt)
        {
            _rootRt = rootRt;
            Shader sealShader = Resources.Load<Shader>("Shaders/CovenantGroundSealUI")
                ?? Shader.Find("UI/CovenantGroundSeal")
                ?? Resources.Load<Shader>("Shaders/SpellAdditiveUI");

            if (sealShader != null)
            {
                _outerMat = new Material(sealShader) { hideFlags = HideFlags.HideAndDontSave };
                _outerMat.SetFloat(PropLumaLow, 0.08f);
                _outerMat.SetFloat(PropLumaHigh, 0.26f);
                _outerMat.SetFloat(PropShimmer, 0.08f);
                _outerMat.SetFloat(PropSoftCircle, 0.08f);

                // Higher dark-key threshold on center rune so the dark stone octagon background vanishes 100%,
                // leaving ONLY the pure glowing carved rune glyph floating inside the seal's center!
                _runeMat = new Material(sealShader) { hideFlags = HideFlags.HideAndDontSave };
                _runeMat.SetFloat(PropLumaLow, 0.24f);
                _runeMat.SetFloat(PropLumaHigh, 0.52f);
                _runeMat.SetFloat(PropReveal, 1.0f);
                _runeMat.SetFloat(PropShimmer, 0.06f);
                _runeMat.SetFloat(PropSoftCircle, 0.14f);
            }

            var scaleObj = new GameObject("ScaleHost");
            scaleObj.transform.SetParent(_rootRt, false);
            _scaleHost = scaleObj.AddComponent<RectTransform>();
            _scaleHost.anchorMin = Vector2.zero;
            _scaleHost.anchorMax = Vector2.one;
            _scaleHost.offsetMin = Vector2.zero;
            _scaleHost.offsetMax = Vector2.zero;
            _scaleHost.localScale = Vector3.one;

            var squareObj = new GameObject("SquareFit");
            squareObj.transform.SetParent(_scaleHost, false);
            var sqRt = squareObj.AddComponent<RectTransform>();
            sqRt.anchorMin = Vector2.zero;
            sqRt.anchorMax = Vector2.one;
            sqRt.offsetMin = Vector2.zero;
            sqRt.offsetMax = Vector2.zero;
            var arf = squareObj.AddComponent<AspectRatioFitter>();
            arf.aspectMode = AspectRatioFitter.AspectMode.FitInParent;
            arf.aspectRatio = 1f;

            // Outer rock-steady circular seal (NO rotation — feathered 360-degree radial shader reveal)
            var ringObj = new GameObject("OuterGroundSeal");
            ringObj.transform.SetParent(sqRt, false);
            var ringRt = ringObj.AddComponent<RectTransform>();
            ringRt.anchorMin = Vector2.zero;
            ringRt.anchorMax = Vector2.one;
            ringRt.offsetMin = Vector2.zero;
            ringRt.offsetMax = Vector2.zero;
            _outerSealImg = ringObj.AddComponent<Image>();
            _outerSealImg.preserveAspect = true;
            _outerSealImg.raycastTarget = false;
            if (_outerMat != null) _outerSealImg.material = _outerMat;

            // Inner glowing Covenant Rune glyph seated cleanly inside the high-altitude inner sanctuary
            var runeObj = new GameObject("CenterCovenantRune");
            runeObj.transform.SetParent(sqRt, false);
            var runeRt = runeObj.AddComponent<RectTransform>();
            runeRt.anchorMin = new Vector2(0.425f, 0.425f);
            runeRt.anchorMax = new Vector2(0.575f, 0.575f);
            runeRt.offsetMin = Vector2.zero;
            runeRt.offsetMax = Vector2.zero;
            _centerRuneImg = runeObj.AddComponent<Image>();
            _centerRuneImg.preserveAspect = true;
            _centerRuneImg.raycastTarget = false;
            if (_runeMat != null) _centerRuneImg.material = _runeMat;
        }

        private void OnDestroy()
        {
            if (_outerMat != null) Destroy(_outerMat);
            if (_runeMat != null) Destroy(_runeMat);
        }

        public bool Play(CardData covCard)
        {
            if (covCard == null) return false;

            Sprite sealSp = ResolveSealSprite(covCard);
            if (sealSp == null) return false;

            Sprite runeSp = ResolveCenterRuneSprite(covCard.id);

            _outerSealImg.sprite = sealSp;
            _outerSealImg.color = new Color(1f, 1f, 1f, 0.85f);
            if (_outerMat != null)
            {
                _outerMat.SetFloat(PropReveal, 0f);
                _outerMat.SetFloat(PropFlash, 0f);
            }

            if (runeSp != null)
            {
                _centerRuneImg.sprite = runeSp;
                _centerRuneImg.gameObject.SetActive(true);
                _centerRuneImg.color = new Color(1f, 1f, 1f, 0f);
                if (_runeMat != null)
                {
                    _runeMat.SetFloat(PropReveal, 1f);
                    _runeMat.SetFloat(PropFlash, 0f);
                }
            }
            else
            {
                _centerRuneImg.gameObject.SetActive(false);
            }

            gameObject.SetActive(true);
            if (_activeCo != null) StopCoroutine(_activeCo);
            _activeCo = StartCoroutine(AnimateSealRoutine());
            return true;
        }

        public void StopImmediate()
        {
            if (_activeCo != null)
            {
                StopCoroutine(_activeCo);
                _activeCo = null;
            }
            gameObject.SetActive(false);
        }

        private IEnumerator AnimateSealRoutine()
        {
            float elapsed = 0f;

            while (elapsed < TotalDuration)
            {
                elapsed += Time.unscaledDeltaTime;

                float reveal = 1f;
                float outerAlpha = 0.85f;
                float runeAlpha = 0f;
                float flash = 0f;
                float scale = 1f;

                if (elapsed < RadialRevealDuration)
                {
                    // Phase 1: Soft, subtle feathered 360-degree circular inscription (rock-steady, zero spin)
                    float t = Mathf.Clamp01(elapsed / RadialRevealDuration);
                    reveal = t * t * (3f - 2f * t);
                    outerAlpha = Mathf.Lerp(0.24f, 0.44f, reveal);
                    scale = 1.0f;

                    if (t > 0.60f)
                    {
                        float rt = Mathf.Clamp01((t - 0.60f) / 0.40f);
                        runeAlpha = rt * 0.48f;
                    }
                }
                else if (elapsed < FlashStartTime)
                {
                    // Phase 2: Restrained distant-ground hold melted beneath the atmosphere & cards
                    reveal = 1f;
                    float holdT = (elapsed - RadialRevealDuration) / Mathf.Max(0.01f, FlashStartTime - RadialRevealDuration);
                    outerAlpha = 0.41f + 0.05f * Mathf.Sin(holdT * Mathf.PI * 2.0f);
                    runeAlpha = 0.45f + 0.05f * Mathf.Sin(holdT * Mathf.PI * 2.0f);
                    scale = 1.0f;
                }
                else if (elapsed < FlashPeakTime)
                {
                    // Phase 3: Clean colored flash peak (clears distance haze, preserves native color, zero white-wash)
                    reveal = 1f;
                    float ft = Mathf.Clamp01((elapsed - FlashStartTime) / Mathf.Max(0.01f, FlashPeakTime - FlashStartTime));
                    flash = ft * ft;
                    outerAlpha = Mathf.Lerp(0.45f, 0.78f, flash);
                    runeAlpha = Mathf.Lerp(0.48f, 0.82f, flash);
                    scale = Mathf.Lerp(1.0f, 1.03f, flash);
                }
                else
                {
                    // Phase 4: Crisp smooth dissolve right out of the flash peak
                    reveal = 1f;
                    float dtOut = Mathf.Clamp01((elapsed - FlashPeakTime) / Mathf.Max(0.01f, TotalDuration - FlashPeakTime));
                    float fade = 1f - (dtOut * dtOut);
                    flash = fade * 0.55f;
                    outerAlpha = fade * 0.78f;
                    runeAlpha = fade * 0.82f;
                    scale = Mathf.Lerp(1.03f, 1.09f, dtOut);
                }

                _scaleHost.localScale = new Vector3(scale, scale, 1f);

                if (_outerMat != null)
                {
                    _outerMat.SetFloat(PropReveal, reveal);
                    _outerMat.SetFloat(PropFlash, flash);
                }
                if (_runeMat != null)
                {
                    _runeMat.SetFloat(PropFlash, flash);
                }

                _outerSealImg.color = new Color(1f, 1f, 1f, outerAlpha);
                if (_centerRuneImg != null && _centerRuneImg.gameObject.activeSelf)
                    _centerRuneImg.color = new Color(1f, 1f, 1f, runeAlpha);

                yield return null;
            }

            _activeCo = null;
            gameObject.SetActive(false);
        }

        private static int GetSealLevel(CardData covCard)
        {
            int tier = covCard.cost;
            if (tier <= 2) return 1;
            if (tier <= 5) return 2;
            return 3;
        }

        private static Sprite ResolveSealSprite(CardData covCard)
        {
            string ps = string.IsNullOrEmpty(covCard.playstyle)
                ? "pyro"
                : covCard.playstyle.Trim().ToLowerInvariant();
            int lv = GetSealLevel(covCard);

            Sprite sp = LoadSealCached($"VFX/GroundSeals/seal_{ps}_lv{lv}");
            if (sp != null) return sp;

            for (int fallbackLv = 3; fallbackLv >= 1; fallbackLv--)
            {
                if (fallbackLv == lv) continue;
                sp = LoadSealCached($"VFX/GroundSeals/seal_{ps}_lv{fallbackLv}");
                if (sp != null) return sp;
            }
            return null;
        }

        private static Sprite LoadSealCached(string resPath)
        {
            if (_sealCache.TryGetValue(resPath, out Sprite cached))
                return cached;

            Sprite sp = Resources.Load<Sprite>(resPath);
            if (sp == null)
            {
                Texture2D tex = Resources.Load<Texture2D>(resPath);
                if (tex != null)
                {
                    tex.filterMode = FilterMode.Trilinear;
                    tex.anisoLevel = 16;
                    tex.mipMapBias = -0.45f;
                    sp = Sprite.Create(tex, new Rect(0, 0, tex.width, tex.height), new Vector2(0.5f, 0.5f), 100f);
                }
            }
            _sealCache[resPath] = sp;
            return sp;
        }

        private static Sprite ResolveCenterRuneSprite(int cardId)
        {
            if (cardId <= 0) return null;
            if (_runeCache.TryGetValue(cardId, out Sprite cached))
                return cached;

            string path = $"UI/Marble/CovenantRunes/mob_cov_rune_{cardId}";
            Sprite sp = Resources.Load<Sprite>(path);
            if (sp == null)
            {
                Texture2D tex = Resources.Load<Texture2D>(path);
                if (tex != null)
                    sp = Sprite.Create(tex, new Rect(0, 0, tex.width, tex.height), new Vector2(0.5f, 0.5f), 100f);
            }
            _runeCache[cardId] = sp;
            return sp;
        }
    }
}
