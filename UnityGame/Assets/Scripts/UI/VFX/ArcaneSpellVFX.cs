using System;
using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;
using MonsterCardGame.UI.VFX;

namespace MonsterCardGame.UI
{
    /// <summary>
    /// Original Real-Time GPU Spell VFX Suite for the Arcane Playstyle (#441-#470).
    /// Visual Identity: Electric Sky-Blue (#29B6F6 / #00E5FF) + Frost Silver (#E3F6FF / #FFFFFF)
    /// with ZERO purple/violet and ZERO static moving clipart.
    /// </summary>
    public static class ArcaneSpellVFX
    {
        public enum ArcaneSpellArchetype
        {
            None = 0,
            ManaSurge,       // Group 1: #441, #448, #454, #456, #467 (Mana/Aether Conduits + Crystal Seal)
            DrawTutor,       // Group 2: #442, #446, #447, #453, #463
            HandEmpower,     // Group 3: #443, #451, #452, #457, #459, #465
            SingleStrike,    // Group 4: #444, #460, #469
            CommanderBeam,   // Group 5: #455
            MultiVolley,     // Group 6: #450, #458, #461, #462
            RowTempest,      // Group 7: #445, #464, #466, #468, #470
            AllySurge        // Group 8: #449
        }

        private static Shader s_arcaneVaporizeShader;
        private static Shader s_arcaneConduitShader;
        private static Shader s_arcaneRuneBloomShader;
        private static Texture2D s_sparkTex;
        private static Texture2D s_bloomTex;

        // Pure Electric Sky-Blue + Frost Silver palette (ZERO purple/violet)
        private static readonly Color ColDeepSky   = new Color(0.08f, 0.52f, 0.98f, 1f);
        private static readonly Color ColElectric  = new Color(0.20f, 0.86f, 1.00f, 1f);
        private static readonly Color ColFrost     = new Color(0.92f, 0.98f, 1.00f, 1f);

        private static void EnsureAssetsLoaded()
        {
            if (s_arcaneVaporizeShader == null)
                s_arcaneVaporizeShader = Resources.Load<Shader>("Shaders/CardArcaneVaporizeUI") ?? Shader.Find("UI/CardArcaneVaporize");
            if (s_arcaneConduitShader == null)
                s_arcaneConduitShader = Resources.Load<Shader>("Shaders/ArcaneLightningConduitUI") ?? Shader.Find("UI/ArcaneLightningConduit");
            if (s_arcaneRuneBloomShader == null)
                s_arcaneRuneBloomShader = Resources.Load<Shader>("Shaders/ArcaneRuneBloomUI") ?? Shader.Find("UI/ArcaneRuneBloom");
            if (s_sparkTex == null)
                s_sparkTex = Resources.Load<Texture2D>("StatusVFX/vfx_combat_num_spark") ?? Resources.Load<Texture2D>("StatusVFX/vfx_combat_num_bloom");
            if (s_bloomTex == null)
                s_bloomTex = Resources.Load<Texture2D>("StatusVFX/vfx_combat_num_bloom") ?? s_sparkTex;
        }

        private static void SafeDestroyMat(Material m)
        {
            if (m != null) UnityEngine.Object.Destroy(m);
        }

        private static float EaseOutCubic(float t)
        {
            float inv = 1f - Mathf.Clamp01(t);
            return 1f - inv * inv * inv;
        }

        private static float EaseOutBack(float t)
        {
            float c1 = 1.70158f;
            float c3 = c1 + 1f;
            float u = Mathf.Clamp01(t) - 1f;
            return 1f + c3 * u * u * u + c1 * u * u;
        }

        /// <summary>
        /// Phase 1 + Phase 2 — Fast Arcane Card Flight to Center + Center-Outward Crystalline Lightning Vaporization.
        /// Fires onLaunchEffect seamlessly at 68% vaporization progress so the spell impact erupts straight out of the seal.
        /// </summary>
        public static IEnumerator AnimateArcaneCardActivation(
            MonoBehaviour coroutineHost,
            GameObject spellCardVisual,
            Transform fxLayer,
            Vector3 startPos,
            Vector3 centerPos,
            bool casterIsHuman,
            Action onComplete = null,
            Action onLaunchEffect = null)
        {
            Transform layer = fxLayer != null ? fxLayer : (spellCardVisual != null ? spellCardVisual.transform.parent : null);
            if (layer == null)
            {
                if (spellCardVisual != null) UnityEngine.Object.Destroy(spellCardVisual);
                onComplete?.Invoke();
                yield break;
            }

            EnsureAssetsLoaded();
            Material addMat = CardStatusParticleVFX.GetAdditiveUIMaterial();

            var rootObj = new GameObject("ArcaneCardActivationRoot");
            rootObj.transform.SetParent(layer, false);
            var rootRt = rootObj.AddComponent<RectTransform>();
            rootRt.anchorMin = new Vector2(0.5f, 0.5f);
            rootRt.anchorMax = new Vector2(0.5f, 0.5f);
            rootRt.pivot = new Vector2(0.5f, 0.5f);
            Vector2 cardSize = new Vector2(142f, 200f);
            rootRt.sizeDelta = cardSize;
            rootObj.transform.position = startPos;
            rootObj.transform.localScale = Vector3.one * 0.74f;

            Material vaporMat = null;
            List<Text> cardTexts = new List<Text>();
            if (spellCardVisual != null)
            {
                spellCardVisual.transform.SetParent(rootObj.transform, false);
                var bRt = spellCardVisual.GetComponent<RectTransform>();
                if (bRt != null)
                {
                    bRt.anchorMin = new Vector2(0.5f, 0.5f);
                    bRt.anchorMax = new Vector2(0.5f, 0.5f);
                    bRt.pivot = new Vector2(0.5f, 0.5f);
                    bRt.sizeDelta = cardSize;
                    bRt.anchoredPosition = Vector2.zero;
                    bRt.localScale = Vector3.one;
                    bRt.localRotation = Quaternion.identity;
                }
                if (s_arcaneVaporizeShader != null)
                {
                    vaporMat = new Material(s_arcaneVaporizeShader);
                    vaporMat.SetFloat("_VaporProgress", 0f);
                    vaporMat.SetFloat("_RuneFlare", 0f);
                    vaporMat.SetFloat("_Seed", UnityEngine.Random.Range(0.5f, 41.0f));
                    foreach (var img in spellCardVisual.GetComponentsInChildren<Image>(true))
                    {
                        if (img != null) img.material = vaporMat;
                    }
                    foreach (var rimg in spellCardVisual.GetComponentsInChildren<RawImage>(true))
                    {
                        if (rimg != null) rimg.material = vaporMat;
                    }
                }
                spellCardVisual.GetComponentsInChildren<Text>(true, cardTexts);
            }

            // STEP 1: Fast crisp flight to center arena
            float flyDur = casterIsHuman ? 0.20f : 0.26f;
            float baseScale = casterIsHuman ? 1.06f : 1.12f;
            float t = 0f;
            while (t < flyDur)
            {
                if (rootObj == null) { SafeDestroyMat(vaporMat); onComplete?.Invoke(); yield break; }
                t += Time.unscaledDeltaTime;
                float p = Mathf.Clamp01(t / flyDur);
                rootObj.transform.position = Vector3.Lerp(startPos, centerPos, EaseOutCubic(p));
                rootObj.transform.localScale = Vector3.one * Mathf.Lerp(0.74f, baseScale, EaseOutBack(p));
                yield return null;
            }
            if (rootObj == null) { SafeDestroyMat(vaporMat); onComplete?.Invoke(); yield break; }
            rootObj.transform.position = centerPos;
            rootObj.transform.localScale = Vector3.one * baseScale;

            float readBeat = casterIsHuman ? 0.06f : 0.32f;
            if (readBeat > 0f) yield return new WaitForSecondsRealtime(readBeat);
            if (rootObj == null) { SafeDestroyMat(vaporMat); onComplete?.Invoke(); yield break; }

            // STEP 2: Center-outward crystalline vaporization + delicate orbital threads at center synced to fade WITH the conduits!
            if (coroutineHost != null)
            {
                coroutineHost.StartCoroutine(SpawnArcaneRuneBloom(layer, centerPos, 235f, 1.02f, ColElectric, 0.85f));
            }

            Vector3[] cardWorldCorners = new Vector3[4];
            Canvas parentCanvas = rootObj.GetComponentInParent<Canvas>();
            Camera uiCam = (parentCanvas != null && parentCanvas.renderMode != RenderMode.ScreenSpaceOverlay)
                ? parentCanvas.worldCamera
                : null;

            // 22 ionized frost-blue crystal sparks bursting radially off the fracturing card
            const int sparkCount = 22;
            RectTransform[] spRts = new RectTransform[sparkCount];
            RawImage[] spImgs = new RawImage[sparkCount];
            Vector2[] spDirs = new Vector2[sparkCount];
            float[] spSpawnP = new float[sparkCount];
            for (int i = 0; i < sparkCount; i++)
            {
                var sObj = new GameObject($"ArcaneSpark_{i}");
                sObj.transform.SetParent(rootObj.transform, false);
                var srt = sObj.AddComponent<RectTransform>();
                srt.anchorMin = new Vector2(0.5f, 0.5f);
                srt.anchorMax = new Vector2(0.5f, 0.5f);
                float sz = UnityEngine.Random.Range(8f, 18f);
                srt.sizeDelta = new Vector2(sz, sz);
                var simg = sObj.AddComponent<RawImage>();
                simg.texture = s_sparkTex;
                simg.material = addMat;
                simg.color = Color.Lerp(ColElectric, ColFrost, UnityEngine.Random.Range(0.25f, 0.90f));
                Color sc = simg.color; sc.a = 0f; simg.color = sc;
                simg.raycastTarget = false;
                spRts[i] = srt;
                spImgs[i] = simg;
                float ang = (i / (float)sparkCount) * Mathf.PI * 2f + UnityEngine.Random.Range(-0.22f, 0.22f);
                float speed = UnityEngine.Random.Range(56f, 128f);
                spDirs[i] = new Vector2(Mathf.Cos(ang) * speed, Mathf.Sin(ang) * speed * 1.15f);
                spSpawnP[i] = Mathf.Lerp(0.08f, 0.78f, UnityEngine.Random.value);
            }

            float vaporDur = 0.46f;
            float vt = 0f;
            bool launched = false;
            while (vt < vaporDur)
            {
                if (rootObj == null) { SafeDestroyMat(vaporMat); onComplete?.Invoke(); yield break; }
                vt += Time.unscaledDeltaTime;
                float p = Mathf.Clamp01(vt / vaporDur);

                if (!launched && p >= 0.68f)
                {
                    launched = true;
                    onLaunchEffect?.Invoke();
                }

                float runeFlare = p < 0.14f ? (p / 0.14f) : Mathf.Clamp01(1f - (p - 0.14f) / 0.24f);
                float vapP = Mathf.Clamp01((p - 0.06f) / 0.88f);
                float easedVap = vapP * vapP * (3f - 2f * vapP);

                float scaleKick = p < 0.14f
                    ? Mathf.Lerp(baseScale, baseScale * 1.07f, p / 0.14f)
                    : Mathf.Lerp(baseScale * 1.07f, baseScale * 0.96f, Mathf.Clamp01((p - 0.14f) / 0.82f));
                rootObj.transform.localScale = Vector3.one * scaleKick;

                if (vaporMat != null)
                {
                    rootRt.GetWorldCorners(cardWorldCorners);
                    Vector2 spMin = RectTransformUtility.WorldToScreenPoint(uiCam, cardWorldCorners[0]);
                    Vector2 spMax = RectTransformUtility.WorldToScreenPoint(uiCam, cardWorldCorners[2]);
                    float sw = Mathf.Max(1f, Screen.width);
                    float sh = Mathf.Max(1f, Screen.height);
                    vaporMat.SetVector("_CardScreenUV", new Vector4(
                        spMin.x / sw, spMin.y / sh,
                        spMax.x / sw, spMax.y / sh));
                    vaporMat.SetFloat("_RuneFlare", runeFlare);
                    vaporMat.SetFloat("_VaporProgress", easedVap);
                }

                float textAlpha = 1f - Mathf.Clamp01((easedVap - 0.36f) / 0.26f);
                for (int i = 0; i < cardTexts.Count; i++)
                {
                    if (cardTexts[i] == null) continue;
                    Color tc = cardTexts[i].color;
                    tc.a = textAlpha;
                    cardTexts[i].color = tc;
                }

                for (int i = 0; i < sparkCount; i++)
                {
                    if (spRts[i] == null || spImgs[i] == null || p < spSpawnP[i]) continue;
                    float age = Mathf.Clamp01((p - spSpawnP[i]) / (1f - spSpawnP[i] + 0.001f));
                    spRts[i].anchoredPosition = spDirs[i] * Mathf.Sqrt(age);
                    float a = Mathf.Clamp01(age / 0.15f) * (1f - Mathf.Clamp01((age - 0.55f) / 0.45f));
                    Color c = spImgs[i].color; c.a = a; spImgs[i].color = c;
                    spRts[i].localScale = Vector3.one * Mathf.Lerp(1.1f, 0.25f, age);
                }

                yield return null;
            }

            if (!launched)
            {
                launched = true;
                onLaunchEffect?.Invoke();
            }

            if (rootObj != null) UnityEngine.Object.Destroy(rootObj);
            SafeDestroyMat(vaporMat);
            onComplete?.Invoke();
        }

        // =========================================================================
        // GROUP 1: ArcaneManaSurge (#441, #448, #454, #456, #467)
        // Original Living GPU Braided Lightning Conduits + Rotating Crystal Seal on Mana Chamber
        // =========================================================================
        public static IEnumerator AnimateArcaneManaSurge(
            MonoBehaviour coroutineHost,
            Transform fxLayer,
            Vector3 originPos,
            Vector3 manaChamberPos,
            Vector3 deckPos,
            Vector3 handPos,
            int spellCardId,
            int tier)
        {
            if (coroutineHost == null || fxLayer == null) yield break;
            EnsureAssetsLoaded();
            Material addMat = CardStatusParticleVFX.GetAdditiveUIMaterial();

            bool isPermanentRamp = (spellCardId == 448 || spellCardId == 454 || spellCardId == 456 || spellCardId == 467);
            bool isGrandAether   = (spellCardId == 454 || spellCardId == 467);
            bool hasSecondaryDraw = (spellCardId == 467);

            int strandCount = isGrandAether ? 4 : (isPermanentRamp ? 3 : 2);
            float conduitWidth = isGrandAether ? 62f : (isPermanentRamp ? 54f : 48f);
            float travelDur = isGrandAether ? 0.34f : 0.28f;

            // 1. Launch staggered delicate starlight threads + twinkling stardust from vaporized card -> Mana Chamber
            for (int i = 0; i < strandCount; i++)
            {
                float spreadFrac = strandCount > 1 ? ((i / (float)(strandCount - 1)) - 0.5f) : 0f;
                float curveBow = spreadFrac * (isGrandAether ? 115f : 82f);
                float arcAmp = Mathf.Lerp(0.10f, 0.17f, (i % 2 == 0) ? 0.30f : 0.85f);
                Color strandTint = (i % 2 == 0) ? ColElectric : ColFrost;

                coroutineHost.StartCoroutine(SpawnCurvedLightningConduit(
                    coroutineHost, fxLayer, originPos, manaChamberPos,
                    curveBow, conduitWidth, travelDur, arcAmp, strandTint, addMat));

                if (i < strandCount - 1)
                    yield return new WaitForSecondsRealtime(0.045f);
            }

            // Wait until the leading threads strike the Mana Chamber
            yield return new WaitForSecondsRealtime(travelDur * 0.62f);

            // 2. Ignite Delicate Orbital Starlight Threads + Pinpoint Stardust right over the Mana / Aether Chamber!
            float sealSize = isGrandAether ? 210f : (isPermanentRamp ? 182f : 154f);
            coroutineHost.StartCoroutine(SpawnArcaneRuneBloom(fxLayer, manaChamberPos, sealSize, 0.54f, ColElectric, 0.96f));
            coroutineHost.StartCoroutine(SpawnRisingAetherMotes(fxLayer, manaChamberPos, isGrandAether ? 28 : (isPermanentRamp ? 22 : 16), sealSize * 0.46f, addMat));

            // Permanent Max Mana ramp (#448, #454, #456, #467): secondary frost-silver orbital thread shimmer!
            if (isPermanentRamp)
            {
                yield return new WaitForSecondsRealtime(0.085f);
                coroutineHost.StartCoroutine(SpawnArcaneRuneBloom(fxLayer, manaChamberPos, sealSize * 1.15f, 0.48f, ColFrost, 0.85f));
            }

            // #467 Overwhelming Aether: also sweep 2 delicate frost-silver draw threads from Deck Vault -> Hand!
            if (hasSecondaryDraw)
            {
                yield return new WaitForSecondsRealtime(0.06f);
                for (int d = 0; d < 2; d++)
                {
                    float bow = (d == 0) ? 62f : -48f;
                    coroutineHost.StartCoroutine(SpawnCurvedLightningConduit(
                        coroutineHost, fxLayer, deckPos, handPos,
                        bow, 34f, 0.28f, 0.12f, ColFrost, addMat));
                    yield return new WaitForSecondsRealtime(0.055f);
                }
                coroutineHost.StartCoroutine(SpawnArcaneRuneBloom(fxLayer, handPos, 156f, 0.42f, ColFrost, 0.80f));
            }
        }

        /// <summary>
        /// Renders ONE single unbroken RawImage curved via shader _CurveBow (quadratic Bezier arch)
        /// so delicate starlight threads + twinkling stardust glide seamlessly from startPos to endPos
        /// with ZERO segment breaks, ZERO kinks, and 100% reliable Canvas rendering!
        /// </summary>
        private static IEnumerator SpawnCurvedLightningConduit(
            MonoBehaviour host,
            Transform layer,
            Vector3 startPos,
            Vector3 endPos,
            float bowOffset,
            float ribbonThickness,
            float travelDur,
            float arcAmp,
            Color tint,
            Material addMat)
        {
            if (layer == null) yield break;

            // Convert world endpoints into layer's LOCAL Canvas space so CanvasScaler NEVER shrinks/truncates the ribbon!
            Vector3 localStart = layer.InverseTransformPoint(startPos);
            Vector3 localEnd   = layer.InverseTransformPoint(endPos);
            Vector2 localDiff  = new Vector2(localEnd.x - localStart.x, localEnd.y - localStart.y);
            float localDist    = localDiff.magnitude;
            if (localDist < 12f) yield break;

            Vector2 localDirNorm = localDiff / localDist;
            Vector2 localPerp    = new Vector2(-localDirNorm.y, localDirNorm.x);
            float ang            = Mathf.Atan2(localDiff.y, localDiff.x) * Mathf.Rad2Deg;

            // Generous vertical headroom so abs(normalizedBow) <= 0.24 and the arched threads NEVER clip at top/bottom!
            float quadHeight    = Mathf.Max(220f, Mathf.Abs(bowOffset) * 4.2f + 110f);
            float normalizedBow = Mathf.Clamp(bowOffset / quadHeight, -0.24f, 0.24f);

            var obj = new GameObject("ArcaneThreadStream");
            obj.transform.SetParent(layer, false);
            var rt = obj.AddComponent<RectTransform>();
            rt.anchorMin = new Vector2(0.5f, 0.5f);
            rt.anchorMax = new Vector2(0.5f, 0.5f);
            rt.sizeDelta = new Vector2(localDist, quadHeight);
            rt.localPosition = new Vector3((localStart.x + localEnd.x) * 0.5f, (localStart.y + localEnd.y) * 0.5f, 0f);
            rt.localRotation = Quaternion.Euler(0f, 0f, ang);
            rt.localScale    = Vector3.one;

            Material mat = s_arcaneConduitShader != null ? new Material(s_arcaneConduitShader) : null;
            if (mat != null)
            {
                mat.SetFloat("_FlowHead", 0f);
                mat.SetFloat("_FlowTail", -0.20f);
                mat.SetFloat("_Seed", UnityEngine.Random.Range(0.5f, 49.0f));
                mat.SetFloat("_ArcAmp", arcAmp);
                mat.SetFloat("_CurveBow", normalizedBow);
                mat.SetFloat("_QuadHeight", quadHeight);
            }

            var img = obj.AddComponent<RawImage>();
            if (mat != null) img.material = mat;
            else
            {
                img.texture = s_bloomTex;
                img.material = addMat;
            }
            img.color = tint;
            img.raycastTarget = false;

            float holdDur  = 0.12f;
            float drainDur = 0.28f;
            float totalDur = travelDur + holdDur + drainDur;
            float t = 0f;
            float sparkAcc = 0f;
            while (t < totalDur)
            {
                if (obj == null) { SafeDestroyMat(mat); yield break; }
                float dt = Time.unscaledDeltaTime;
                t += dt;
                sparkAcc += dt;

                // 1) Head shoots 0 -> 1.15 while tail stays at -0.20 (100% FULL unbroken thread from card to Aether!)
                // 2) Holds full connected thread for holdDur (0.12s)
                // 3) Smoothly drains tail -0.20 -> 1.18 straight into the Aether gem!
                float headProg = Mathf.Clamp01(t / travelDur) * 1.15f;
                float tailProg = (t < travelDur + holdDur)
                    ? -0.20f
                    : Mathf.Lerp(-0.20f, 1.18f, Mathf.Clamp01((t - (travelDur + holdDur)) / drainDur));

                if (mat != null)
                {
                    mat.SetFloat("_FlowHead", headProg);
                    mat.SetFloat("_FlowTail", tailProg);
                }

                // Emit crisp tiny pinpoint stardust dots along the exact matching Bezier arch in world space
                if (sparkAcc >= 0.016f && t < travelDur + holdDur && s_sparkTex != null && host != null)
                {
                    sparkAcc = 0f;
                    float bp = Mathf.Clamp01(headProg / 1.10f);
                    Vector2 localPt = Vector2.Lerp(new Vector2(localStart.x, localStart.y), new Vector2(localEnd.x, localEnd.y), bp)
                                    + localPerp * (4f * bp * (1f - bp) * bowOffset);
                    Vector3 worldPt = layer.TransformPoint(new Vector3(localPt.x, localPt.y, 0f));
                    host.StartCoroutine(SpawnIonizedSpark(layer, worldPt, addMat, UnityEngine.Random.Range(4.5f, 9.5f)));
                }

                yield return null;
            }

            if (obj != null) UnityEngine.Object.Destroy(obj);
            SafeDestroyMat(mat);
        }

        /// <summary>
        /// Real-time GPU Rotating Geometric Arcane Crystal Seal & Star Refraction Bloom.
        /// </summary>
        public static IEnumerator SpawnArcaneRuneBloom(
            Transform layer, Vector3 pos, float size, float dur, Color tint, float alphaMult)
        {
            if (layer == null) yield break;
            EnsureAssetsLoaded();

            var obj = new GameObject("ArcaneRuneBloom");
            obj.transform.SetParent(layer, false);
            var rt = obj.AddComponent<RectTransform>();
            rt.anchorMin = new Vector2(0.5f, 0.5f);
            rt.anchorMax = new Vector2(0.5f, 0.5f);
            rt.sizeDelta = new Vector2(size, size);
            obj.transform.position = pos;

            Material mat = s_arcaneRuneBloomShader != null ? new Material(s_arcaneRuneBloomShader) : null;
            if (mat != null)
            {
                mat.SetFloat("_Progress", 0f);
                mat.SetFloat("_Seed", UnityEngine.Random.Range(0.5f, 47.0f));
            }

            var img = obj.AddComponent<RawImage>();
            if (mat != null) img.material = mat;
            else
            {
                img.texture = s_bloomTex;
                img.material = CardStatusParticleVFX.GetAdditiveUIMaterial();
            }
            img.color = new Color(tint.r, tint.g, tint.b, alphaMult);
            img.raycastTarget = false;

            float t = 0f;
            while (t < dur)
            {
                if (obj == null) { SafeDestroyMat(mat); yield break; }
                t += Time.unscaledDeltaTime;
                float p = Mathf.Clamp01(t / dur);
                if (mat != null) mat.SetFloat("_Progress", p);
                else
                {
                    float env = Mathf.Sin(p * Mathf.PI);
                    img.color = new Color(tint.r, tint.g, tint.b, env * alphaMult);
                    rt.localScale = Vector3.one * Mathf.Lerp(0.6f, 1.25f, EaseOutCubic(p));
                }
                yield return null;
            }

            if (obj != null) UnityEngine.Object.Destroy(obj);
            SafeDestroyMat(mat);
        }

        private static IEnumerator SpawnIonizedSpark(Transform layer, Vector3 pos, Material addMat, float size)
        {
            if (layer == null || s_sparkTex == null) yield break;
            var obj = new GameObject("ArcaneIonSpark");
            obj.transform.SetParent(layer, false);
            var rt = obj.AddComponent<RectTransform>();
            rt.anchorMin = new Vector2(0.5f, 0.5f);
            rt.anchorMax = new Vector2(0.5f, 0.5f);
            rt.sizeDelta = new Vector2(size, size);
            obj.transform.position = pos + new Vector3(UnityEngine.Random.Range(-10f, 10f), UnityEngine.Random.Range(-10f, 10f), 0f);

            var img = obj.AddComponent<RawImage>();
            img.texture = s_sparkTex;
            img.material = addMat;
            Color c = Color.Lerp(ColElectric, ColFrost, UnityEngine.Random.Range(0.2f, 0.9f));
            img.color = c;
            img.raycastTarget = false;

            Vector3 drift = new Vector3(UnityEngine.Random.Range(-34f, 34f), UnityEngine.Random.Range(-22f, 44f), 0f);
            float dur = UnityEngine.Random.Range(0.18f, 0.28f);
            float t = 0f;
            Vector3 start = obj.transform.position;
            while (t < dur)
            {
                if (obj == null) yield break;
                t += Time.unscaledDeltaTime;
                float p = Mathf.Clamp01(t / dur);
                obj.transform.position = start + drift * EaseOutCubic(p);
                rt.localScale = Vector3.one * Mathf.Lerp(1.0f, 0.15f, p);
                img.color = new Color(c.r, c.g, c.b, 1f - p);
                yield return null;
            }
            if (obj != null) UnityEngine.Object.Destroy(obj);
        }

        private static IEnumerator SpawnRisingAetherMotes(Transform layer, Vector3 pos, int count, float radius, Material addMat)
        {
            if (layer == null || s_sparkTex == null) yield break;
            var root = new GameObject("ArcaneAetherMotes");
            root.transform.SetParent(layer, false);
            var rrt = root.AddComponent<RectTransform>();
            rrt.anchorMin = new Vector2(0.5f, 0.5f);
            rrt.anchorMax = new Vector2(0.5f, 0.5f);
            rrt.sizeDelta = new Vector2(radius * 2f, radius * 2.2f);
            root.transform.position = pos;

            RectTransform[] rts = new RectTransform[count];
            RawImage[] imgs = new RawImage[count];
            float[] baseX = new float[count];
            float[] phase = new float[count];
            for (int i = 0; i < count; i++)
            {
                var mObj = new GameObject($"AetherMote_{i}");
                mObj.transform.SetParent(root.transform, false);
                var mrt = mObj.AddComponent<RectTransform>();
                mrt.anchorMin = new Vector2(0.5f, 0.5f);
                mrt.anchorMax = new Vector2(0.5f, 0.5f);
                float sz = UnityEngine.Random.Range(4.5f, 10.0f);
                mrt.sizeDelta = new Vector2(sz, sz);
                var mimg = mObj.AddComponent<RawImage>();
                mimg.texture = s_sparkTex;
                mimg.material = addMat;
                mimg.color = Color.Lerp(ColElectric, ColFrost, UnityEngine.Random.Range(0.25f, 0.95f));
                Color mc = mimg.color; mc.a = 0f; mimg.color = mc;
                mimg.raycastTarget = false;
                rts[i] = mrt;
                imgs[i] = mimg;
                baseX[i] = UnityEngine.Random.Range(-radius * 0.72f, radius * 0.72f);
                phase[i] = i / (float)count;
            }

            float dur = 0.54f;
            float t = 0f;
            while (t < dur)
            {
                if (root == null) yield break;
                t += Time.unscaledDeltaTime;
                float p = Mathf.Clamp01(t / dur);
                for (int i = 0; i < count; i++)
                {
                    if (rts[i] == null || imgs[i] == null) continue;
                    float lp = Mathf.Clamp01((p - phase[i] * 0.28f) / 0.72f);
                    float y = Mathf.Lerp(-radius * 0.45f, radius * 1.15f, EaseOutCubic(lp));
                    float x = baseX[i] + Mathf.Sin(lp * 8.0f + i) * 14f;
                    rts[i].anchoredPosition = new Vector2(x, y);
                    Color c = imgs[i].color;
                    c.a = Mathf.Sin(lp * Mathf.PI);
                    imgs[i].color = c;
                }
                yield return null;
            }
            if (root != null) UnityEngine.Object.Destroy(root);
        }
    }
}
