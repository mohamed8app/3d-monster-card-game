using System;
using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;
using MonsterCardGame.UI.VFX;

namespace MonsterCardGame.UI
{
    /// <summary>
    /// Original Real-Time GPU Spell VFX Suite for the Alpha Playstyle (#171-#200 — Healing & Sanctuary).
    /// Visual Identity: Luminous Emerald Green (#1AE084) + Warm Sunlit Gold (#FFD966)
    /// with ZERO purple/violet and ZERO static moving clipart.
    /// </summary>
    public static class AlphaSpellVFX
    {
        public enum AlphaSpellArchetype
        {
            None = 0,
            CommanderHeal,      // Group 1: #171, #178, #182, #184, #187, #189, #197
            SingleAllyHeal,     // Group 2: #172, #173, #179, #198
            AllyBlessingWard,   // Group 3: #174, #180, #186, #188, #190
            BoardHealCleanse,   // Group 4: #175, #176, #183, #185, #192, #193, #199
            GrandSanctuary,     // Group 5: #195, #196, #200
            RadiantSmiteSiphon, // Group 6: #177, #191, #194
            AllyRescue          // Group 7: #181
        }

        private static Shader s_alphaCardBloomShader;
        private static Shader s_alphaLotusBloomShader;
        private static Shader s_alphaSanctuaryDomeShader;
        private static Shader s_alphaLightPetalShader;
        private static Shader s_alphaMendingSpiralShader;
        private static Shader s_alphaTimeRewindShader;
        private static Shader s_alphaSaintCrownShader;
        private static Shader s_alphaSacredVaporShader;
        private static Texture2D s_sparkTex;
        private static Texture2D s_bloomTex;
        private static Texture2D s_rimGlowTex;

        // Signature Alpha Palette: Emerald Green + Warm Sunlit Gold (ZERO purple/violet)
        private static readonly Color ColEmerald  = new Color(0.14f, 0.88f, 0.54f, 1f);
        private static readonly Color ColWarmGold = new Color(1.00f, 0.86f, 0.40f, 1f);
        private static readonly Color ColSunWhite = new Color(1.00f, 0.98f, 0.88f, 1f);

        private static void EnsureAssetsLoaded()
        {
            if (s_alphaCardBloomShader == null)
                s_alphaCardBloomShader = Resources.Load<Shader>("Shaders/CardAlphaBloomUI") ?? Shader.Find("UI/CardAlphaBloom");
            if (s_alphaLotusBloomShader == null)
                s_alphaLotusBloomShader = Resources.Load<Shader>("Shaders/AlphaLotusBloomUI") ?? Shader.Find("UI/AlphaLotusBloom");
            if (s_alphaSanctuaryDomeShader == null)
                s_alphaSanctuaryDomeShader = Resources.Load<Shader>("Shaders/AlphaSanctuaryDomeUI") ?? Shader.Find("UI/AlphaSanctuaryDome");
            if (s_alphaLightPetalShader == null)
                s_alphaLightPetalShader = Resources.Load<Shader>("Shaders/AlphaLightPetalUI") ?? Shader.Find("UI/AlphaLightPetal");
            if (s_alphaMendingSpiralShader == null)
                s_alphaMendingSpiralShader = Resources.Load<Shader>("Shaders/AlphaMendingSpiralUI") ?? Shader.Find("UI/AlphaMendingSpiral");
            if (s_alphaTimeRewindShader == null)
                s_alphaTimeRewindShader = Resources.Load<Shader>("Shaders/AlphaTimeRewindUI") ?? Shader.Find("UI/AlphaTimeRewind");
            if (s_alphaSaintCrownShader == null)
                s_alphaSaintCrownShader = Resources.Load<Shader>("Shaders/AlphaSaintCrownUI") ?? Shader.Find("UI/AlphaSaintCrown");
            if (s_alphaSacredVaporShader == null)
                s_alphaSacredVaporShader = Resources.Load<Shader>("Shaders/AlphaSacredVaporAuraUI") ?? Shader.Find("UI/AlphaSacredVaporAura");
            if (s_sparkTex == null)
                s_sparkTex = Resources.Load<Texture2D>("StatusVFX/vfx_combat_num_spark") ?? Resources.Load<Texture2D>("StatusVFX/vfx_combat_num_bloom");
            if (s_bloomTex == null)
                s_bloomTex = Resources.Load<Texture2D>("StatusVFX/vfx_combat_num_bloom") ?? s_sparkTex;
            if (s_rimGlowTex == null)
                s_rimGlowTex = Resources.Load<Texture2D>("StatusVFX/vfx_evo_rim_glow");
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
        /// Phase 1 + Phase 2 — Serene Alpha Card Flight to Center + Rising Emerald-Gold Botanical Light Sublimation.
        /// Fires onLaunchEffect smoothly at 68% bloom progress.
        /// </summary>
        public static IEnumerator AnimateAlphaCardActivation(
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

            var rootObj = new GameObject("AlphaCardActivationRoot");
            rootObj.transform.SetParent(layer, false);
            var rootRt = rootObj.AddComponent<RectTransform>();
            rootRt.anchorMin = new Vector2(0.5f, 0.5f);
            rootRt.anchorMax = new Vector2(0.5f, 0.5f);
            rootRt.pivot = new Vector2(0.5f, 0.5f);
            Vector2 cardSize = new Vector2(142f, 200f);
            rootRt.sizeDelta = cardSize;
            rootObj.transform.position = startPos;
            rootObj.transform.localScale = Vector3.one * 0.74f;

            Material bloomMat = null;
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
                if (s_alphaCardBloomShader != null)
                {
                    bloomMat = new Material(s_alphaCardBloomShader);
                    bloomMat.SetFloat("_BloomProgress", 0f);
                    bloomMat.SetFloat("_HaloFlare", 0f);
                    bloomMat.SetFloat("_Seed", UnityEngine.Random.Range(0.5f, 41.0f));
                    foreach (var img in spellCardVisual.GetComponentsInChildren<Image>(true))
                        if (img != null) img.material = bloomMat;
                    foreach (var rimg in spellCardVisual.GetComponentsInChildren<RawImage>(true))
                        if (rimg != null) rimg.material = bloomMat;
                }
                spellCardVisual.GetComponentsInChildren<Text>(true, cardTexts);
            }

            // STEP 1: Smooth flight to center
            float flyDur = casterIsHuman ? 0.20f : 0.26f;
            float baseScale = casterIsHuman ? 1.06f : 1.12f;
            float t = 0f;
            while (t < flyDur)
            {
                if (rootObj == null) { SafeDestroyMat(bloomMat); onComplete?.Invoke(); yield break; }
                t += Time.unscaledDeltaTime;
                float p = Mathf.Clamp01(t / flyDur);
                rootObj.transform.position = Vector3.Lerp(startPos, centerPos, EaseOutCubic(p));
                rootObj.transform.localScale = Vector3.one * Mathf.Lerp(0.74f, baseScale, EaseOutBack(p));
                yield return null;
            }
            if (rootObj == null) { SafeDestroyMat(bloomMat); onComplete?.Invoke(); yield break; }
            rootObj.transform.position = centerPos;
            rootObj.transform.localScale = Vector3.one * baseScale;

            float readBeat = casterIsHuman ? 0.06f : 0.32f;
            if (readBeat > 0f) yield return new WaitForSecondsRealtime(readBeat);
            if (rootObj == null) { SafeDestroyMat(bloomMat); onComplete?.Invoke(); yield break; }

            // STEP 2: Rising emerald-gold light petals + soft bottom-to-top radiant sublimation
            if (coroutineHost != null)
            {
                coroutineHost.StartCoroutine(SpawnRisingHealingPetals(layer, centerPos, 22, 130f, 165f, 0.72f, addMat));
            }

            Vector3[] cardWorldCorners = new Vector3[4];
            Canvas parentCanvas = rootObj.GetComponentInParent<Canvas>();
            Camera uiCam = (parentCanvas != null && parentCanvas.renderMode != RenderMode.ScreenSpaceOverlay)
                ? parentCanvas.worldCamera
                : null;

            float bloomDur = 0.46f;
            float bt = 0f;
            bool launched = false;
            while (bt < bloomDur)
            {
                if (rootObj == null) { SafeDestroyMat(bloomMat); onComplete?.Invoke(); yield break; }
                bt += Time.unscaledDeltaTime;
                float p = Mathf.Clamp01(bt / bloomDur);

                if (!launched && p >= 0.68f)
                {
                    launched = true;
                    onLaunchEffect?.Invoke();
                }

                float haloFlare = p < 0.14f ? (p / 0.14f) : Mathf.Clamp01(1f - (p - 0.14f) / 0.28f);
                float subP = Mathf.Clamp01((p - 0.05f) / 0.90f);
                float easedSub = subP * subP * (3f - 2f * subP);

                float scaleKick = p < 0.14f
                    ? Mathf.Lerp(baseScale, baseScale * 1.06f, p / 0.14f)
                    : Mathf.Lerp(baseScale * 1.06f, baseScale * 0.98f, Mathf.Clamp01((p - 0.14f) / 0.82f));
                rootObj.transform.localScale = Vector3.one * scaleKick;

                if (bloomMat != null)
                {
                    rootRt.GetWorldCorners(cardWorldCorners);
                    Vector2 spMin = RectTransformUtility.WorldToScreenPoint(uiCam, cardWorldCorners[0]);
                    Vector2 spMax = RectTransformUtility.WorldToScreenPoint(uiCam, cardWorldCorners[2]);
                    float sw = Mathf.Max(1f, Screen.width);
                    float sh = Mathf.Max(1f, Screen.height);
                    bloomMat.SetVector("_CardScreenUV", new Vector4(
                        spMin.x / sw, spMin.y / sh,
                        spMax.x / sw, spMax.y / sh));
                    bloomMat.SetFloat("_HaloFlare", haloFlare);
                    bloomMat.SetFloat("_BloomProgress", easedSub);
                }

                float textAlpha = 1f - Mathf.Clamp01((easedSub - 0.45f) / 0.26f);
                for (int i = 0; i < cardTexts.Count; i++)
                {
                    if (cardTexts[i] == null) continue;
                    Color tc = cardTexts[i].color;
                    tc.a = textAlpha;
                    cardTexts[i].color = tc;
                }

                yield return null;
            }

            if (!launched)
            {
                launched = true;
                onLaunchEffect?.Invoke();
            }

            if (rootObj != null) UnityEngine.Object.Destroy(rootObj);
            SafeDestroyMat(bloomMat);
            onComplete?.Invoke();
        }

        // =========================================================================
        // GROUP 1: AlphaCommanderHeal (#171, #178, #182, #184, #187, #189, #197)
        // 100% ORIGINAL ALPHA IDENTITY — Blooming Emerald-Gold Sacred Lotus + Floating Firefly Life Orbs!
        // (ZERO copied Arcane threads, ZERO stiff beams!)
        // =========================================================================
        public static IEnumerator AnimateAlphaCommanderHeal(
            MonoBehaviour coroutineHost,
            Transform fxLayer,
            Vector3 originPos,
            Vector3 casterLeaderPos,
            List<Vector3> allySourcePositions,
            int spellCardId,
            int tier)
        {
            if (coroutineHost == null || fxLayer == null) yield break;
            EnsureAssetsLoaded();
            Material addMat = CardStatusParticleVFX.GetAdditiveUIMaterial();

            // #178 Fountain of Life & #197 Restoring Meteor: Floating glowing Firefly Life Orbs lift off allies
            // and drift gracefully into your Commander's heart (ZERO Arcane threads!)
            if ((spellCardId == 178 || spellCardId == 197) && allySourcePositions != null && allySourcePositions.Count > 0)
            {
                int maxSrc = spellCardId == 197 ? Mathf.Min(2, allySourcePositions.Count) : allySourcePositions.Count;
                int orbsPerAlly = spellCardId == 197 ? 5 : 3;
                for (int i = 0; i < maxSrc; i++)
                {
                    coroutineHost.StartCoroutine(SpawnFloatingLifeOrbs(
                        coroutineHost, fxLayer, allySourcePositions[i], casterLeaderPos, orbsPerAlly, 0.36f, addMat));
                    if (i < maxSrc - 1) yield return new WaitForSecondsRealtime(0.05f);
                }
                yield return new WaitForSecondsRealtime(0.24f);
            }

            bool isHeavyHeal = (spellCardId == 187 || spellCardId == 189 || spellCardId == 197 || tier >= 4);
            bool isSanctuary = (spellCardId == 182);
            bool isCleanse   = (spellCardId == 184);

            // 1. Blooming Emerald-Gold Sacred Lotus unfolding softly right over your Commander!
            float lotusSize = isHeavyHeal ? 265f : (isSanctuary ? 250f : 215f);
            coroutineHost.StartCoroutine(SpawnAlphaLotusBloom(
                fxLayer, casterLeaderPos, lotusSize, isHeavyHeal ? 0.78f : 0.68f, isSanctuary ? 1.0f : 0.0f));

            // 2. Warm floating Emerald-Gold Firefly Petals rising gently around your Commander!
            int petalCount = isHeavyHeal ? 30 : 18;
            coroutineHost.StartCoroutine(SpawnRisingHealingPetals(
                fxLayer, casterLeaderPos, petalCount, isHeavyHeal ? 195f : 148f, 165f, 0.72f, addMat));

            // 3. Secondary Sanctuary Petal Halo for #182 Chalice of Plenty or double-bloom for #184 / Heavy Heals!
            if (isSanctuary)
            {
                yield return new WaitForSecondsRealtime(0.10f);
                coroutineHost.StartCoroutine(SpawnAlphaSanctuaryDome(fxLayer, casterLeaderPos, 248f, 0.80f, Color.white));
            }
            else if (isCleanse || isHeavyHeal)
            {
                yield return new WaitForSecondsRealtime(0.11f);
                coroutineHost.StartCoroutine(SpawnAlphaLotusBloom(
                    fxLayer, casterLeaderPos, lotusSize * 1.16f, 0.60f, 0.35f));
            }
        }

        /// <summary>
        /// Spawns a silky unfolding Emerald-Gold Sacred Lotus bloom directly on worldPos.
        /// </summary>
        public static IEnumerator SpawnAlphaLotusBloom(
            Transform layer, Vector3 worldPos, float size, float dur, float sanctuaryRing)
        {
            if (layer == null) yield break;
            EnsureAssetsLoaded();

            Vector3 localPos = layer.InverseTransformPoint(worldPos);
            var obj = new GameObject("AlphaLotusBloom");
            obj.transform.SetParent(layer, false);
            var rt = obj.AddComponent<RectTransform>();
            rt.anchorMin = new Vector2(0.5f, 0.5f);
            rt.anchorMax = new Vector2(0.5f, 0.5f);
            rt.sizeDelta = new Vector2(size, size);
            rt.localPosition = new Vector3(localPos.x, localPos.y, 0f);
            rt.localScale = Vector3.one;

            Material mat = s_alphaLotusBloomShader != null ? new Material(s_alphaLotusBloomShader) : null;
            if (mat != null)
            {
                mat.SetFloat("_Progress", 0f);
                mat.SetFloat("_Sanctuary", sanctuaryRing);
                mat.SetFloat("_Seed", UnityEngine.Random.Range(0.5f, 49.0f));
            }

            var img = obj.AddComponent<RawImage>();
            if (mat != null) img.material = mat;
            else { img.texture = s_bloomTex; img.material = CardStatusParticleVFX.GetAdditiveUIMaterial(); }
            img.color = Color.white;
            img.raycastTarget = false;

            float t = 0f;
            while (t < dur)
            {
                if (obj == null) { SafeDestroyMat(mat); yield break; }
                t += Time.unscaledDeltaTime;
                float p = Mathf.Clamp01(t / dur);
                if (mat != null) mat.SetFloat("_Progress", p);
                yield return null;
            }

            if (obj != null) UnityEngine.Object.Destroy(obj);
            SafeDestroyMat(mat);
        }

        /// <summary>
        /// Spawns a cluster of glowing Emerald-Gold Firefly Life Orbs lifting organically off startPos
        /// and weaving softly through the air into endPos (100% distinct from Arcane's threads!).
        /// </summary>
        public static IEnumerator SpawnFloatingLifeOrbs(
            MonoBehaviour host, Transform layer, Vector3 startPos, Vector3 endPos, int orbCount, float flyDur, Material addMat)
        {
            if (layer == null) yield break;
            EnsureAssetsLoaded();

            Vector3 localStart = layer.InverseTransformPoint(startPos);
            Vector3 localEnd   = layer.InverseTransformPoint(endPos);
            Vector2 diff = new Vector2(localEnd.x - localStart.x, localEnd.y - localStart.y);
            Vector2 perp = diff.sqrMagnitude > 1f ? new Vector2(-diff.normalized.y, diff.normalized.x) : Vector2.right;

            var root = new GameObject("AlphaFloatingLifeOrbs");
            root.transform.SetParent(layer, false);
            var rrt = root.AddComponent<RectTransform>();
            rrt.anchorMin = new Vector2(0.5f, 0.5f);
            rrt.anchorMax = new Vector2(0.5f, 0.5f);
            rrt.sizeDelta = Vector2.zero;
            rrt.localPosition = Vector3.zero;
            rrt.localScale = Vector3.one;

            Material orbMat = s_alphaLightPetalShader != null ? new Material(s_alphaLightPetalShader) : null;

            RectTransform[] rts = new RectTransform[orbCount];
            RawImage[] imgs = new RawImage[orbCount];
            Vector2[] p0s = new Vector2[orbCount];
            Vector2[] p1s = new Vector2[orbCount];
            float[] delays = new float[orbCount];
            float[] wobbleAmp = new float[orbCount];
            Color[] tints = new Color[orbCount];

            for (int i = 0; i < orbCount; i++)
            {
                var oObj = new GameObject($"LifeOrb_{i}");
                oObj.transform.SetParent(root.transform, false);
                var ort = oObj.AddComponent<RectTransform>();
                ort.anchorMin = new Vector2(0.5f, 0.5f);
                ort.anchorMax = new Vector2(0.5f, 0.5f);
                float sz = UnityEngine.Random.Range(14f, 24f);
                ort.sizeDelta = new Vector2(sz, sz);

                var oimg = oObj.AddComponent<RawImage>();
                if (orbMat != null) oimg.material = orbMat;
                else { oimg.texture = s_bloomTex; oimg.material = addMat; }
                Color c = (i % 2 == 0) ? ColWarmGold : ColEmerald;
                tints[i] = c;
                oimg.color = new Color(c.r, c.g, c.b, 0f);
                oimg.raycastTarget = false;

                p0s[i] = new Vector2(localStart.x + UnityEngine.Random.Range(-32f, 32f), localStart.y + UnityEngine.Random.Range(-24f, 24f));
                float bow = UnityEngine.Random.Range(-115f, 115f);
                p1s[i] = (p0s[i] + new Vector2(localEnd.x, localEnd.y)) * 0.5f + perp * bow;
                delays[i] = i * 0.045f;
                wobbleAmp[i] = UnityEngine.Random.Range(8f, 18f);
                rts[i] = ort;
                imgs[i] = oimg;
            }

            float totalDur = flyDur + orbCount * 0.045f + 0.08f;
            float t = 0f;
            while (t < totalDur)
            {
                if (root == null) { SafeDestroyMat(orbMat); yield break; }
                t += Time.unscaledDeltaTime;
                for (int i = 0; i < orbCount; i++)
                {
                    if (rts[i] == null || imgs[i] == null || t < delays[i]) continue;
                    float lp = Mathf.Clamp01((t - delays[i]) / flyDur);
                    if (lp >= 1f) { Color z = tints[i]; z.a = 0f; imgs[i].color = z; continue; }

                    float ep = lp * lp * (3f - 2f * lp);
                    Vector2 q1 = Vector2.Lerp(p0s[i], p1s[i], ep);
                    Vector2 q2 = Vector2.Lerp(p1s[i], new Vector2(localEnd.x, localEnd.y), ep);
                    Vector2 pos = Vector2.Lerp(q1, q2, ep) + perp * (Mathf.Sin(lp * 9.5f + i * 2.1f) * wobbleAmp[i] * (1f - lp));
                    rts[i].localPosition = new Vector3(pos.x, pos.y, 0f);
                    float pulse = 0.85f + 0.25f * Mathf.Sin(lp * 14f + i);
                    rts[i].localScale = Vector3.one * pulse * Mathf.Lerp(0.75f, 1.15f, Mathf.Sin(lp * Mathf.PI));
                    float a = Mathf.Clamp01(lp / 0.16f) * (1f - Mathf.Clamp01((lp - 0.82f) / 0.18f));
                    Color c = tints[i]; c.a = a * 0.95f; imgs[i].color = c;
                }
                yield return null;
            }

            if (root != null) UnityEngine.Object.Destroy(root);
            SafeDestroyMat(orbMat);
        }

        /// <summary>
        /// Spawns a luminous translucent Emerald-Gold Sanctuary Dome / Sacred Lotus Halo at worldPos.
        /// </summary>
        public static IEnumerator SpawnAlphaSanctuaryDome(
            Transform layer, Vector3 worldPos, float size, float dur, Color tint)
        {
            if (layer == null) yield break;
            EnsureAssetsLoaded();

            Vector3 localPos = layer.InverseTransformPoint(worldPos);
            var obj = new GameObject("AlphaSanctuaryDome");
            obj.transform.SetParent(layer, false);
            var rt = obj.AddComponent<RectTransform>();
            rt.anchorMin = new Vector2(0.5f, 0.5f);
            rt.anchorMax = new Vector2(0.5f, 0.5f);
            rt.sizeDelta = new Vector2(size, size);
            rt.localPosition = new Vector3(localPos.x, localPos.y, 0f);
            rt.localScale = Vector3.one;

            Material mat = s_alphaSanctuaryDomeShader != null ? new Material(s_alphaSanctuaryDomeShader) : null;
            if (mat != null)
            {
                mat.SetFloat("_Progress", 0f);
                mat.SetFloat("_Seed", UnityEngine.Random.Range(0.5f, 49.0f));
            }

            var img = obj.AddComponent<RawImage>();
            if (mat != null) img.material = mat;
            else { img.texture = s_bloomTex; img.material = CardStatusParticleVFX.GetAdditiveUIMaterial(); }
            img.color = tint;
            img.raycastTarget = false;

            float t = 0f;
            while (t < dur)
            {
                if (obj == null) { SafeDestroyMat(mat); yield break; }
                t += Time.unscaledDeltaTime;
                float p = Mathf.Clamp01(t / dur);
                if (mat != null) mat.SetFloat("_Progress", p);
                yield return null;
            }

            if (obj != null) UnityEngine.Object.Destroy(obj);
            SafeDestroyMat(mat);
        }

        /// <summary>
        /// Spawns warm emerald-gold healing light petals drifting gently upward with delicate sway.
        /// </summary>
        public static IEnumerator SpawnRisingHealingPetals(
            Transform layer, Vector3 worldPos, int count, float spanX, float riseH, float dur, Material addMat)
        {
            if (layer == null) yield break;
            EnsureAssetsLoaded();

            Vector3 localPos = layer.InverseTransformPoint(worldPos);
            var root = new GameObject("AlphaHealingPetals");
            root.transform.SetParent(layer, false);
            var rrt = root.AddComponent<RectTransform>();
            rrt.anchorMin = new Vector2(0.5f, 0.5f);
            rrt.anchorMax = new Vector2(0.5f, 0.5f);
            rrt.sizeDelta = new Vector2(spanX + 80f, riseH + 120f);
            rrt.localPosition = new Vector3(localPos.x, localPos.y, 0f);
            rrt.localScale = Vector3.one;

            Material petalMat = s_alphaLightPetalShader != null ? new Material(s_alphaLightPetalShader) : null;
            if (petalMat != null) petalMat.SetFloat("_Seed", UnityEngine.Random.Range(0.5f, 41.0f));

            RectTransform[] rts = new RectTransform[count];
            RawImage[] imgs = new RawImage[count];
            float[] baseX = new float[count];
            float[] baseY = new float[count];
            float[] delay = new float[count];
            float[] rotSpd = new float[count];
            Color[] tints = new Color[count];

            for (int i = 0; i < count; i++)
            {
                var pObj = new GameObject($"Petal_{i}");
                pObj.transform.SetParent(root.transform, false);
                var prt = pObj.AddComponent<RectTransform>();
                prt.anchorMin = new Vector2(0.5f, 0.5f);
                prt.anchorMax = new Vector2(0.5f, 0.5f);
                float sz = (i % 3 == 0) ? UnityEngine.Random.Range(10f, 16f) : UnityEngine.Random.Range(5.5f, 10.5f);
                prt.sizeDelta = new Vector2(sz, sz * 1.45f);

                var pimg = pObj.AddComponent<RawImage>();
                if (petalMat != null) pimg.material = petalMat;
                else { pimg.texture = s_sparkTex; pimg.material = addMat; }

                Color c = (i % 2 == 0)
                    ? Color.Lerp(ColEmerald, ColWarmGold, UnityEngine.Random.Range(0.15f, 0.70f))
                    : Color.Lerp(ColWarmGold, ColSunWhite, UnityEngine.Random.Range(0.20f, 0.85f));
                tints[i] = c;
                pimg.color = new Color(c.r, c.g, c.b, 0f);
                pimg.raycastTarget = false;

                baseX[i] = UnityEngine.Random.Range(-spanX * 0.5f, spanX * 0.5f);
                baseY[i] = UnityEngine.Random.Range(-36f, 24f);
                delay[i] = UnityEngine.Random.Range(0f, 0.34f);
                rotSpd[i] = UnityEngine.Random.Range(-95f, 95f);
                rts[i] = prt;
                imgs[i] = pimg;
            }

            float t = 0f;
            while (t < dur)
            {
                if (root == null) { SafeDestroyMat(petalMat); yield break; }
                t += Time.unscaledDeltaTime;
                float gp = Mathf.Clamp01(t / dur);
                for (int i = 0; i < count; i++)
                {
                    if (rts[i] == null || imgs[i] == null || gp < delay[i]) continue;
                    float lp = Mathf.Clamp01((gp - delay[i]) / (1f - delay[i] + 0.001f));
                    float y = baseY[i] + EaseOutCubic(lp) * riseH;
                    float x = baseX[i] + Mathf.Sin(lp * 7.2f + i * 1.4f) * 18f;
                    rts[i].anchoredPosition = new Vector2(x, y);
                    rts[i].localRotation = Quaternion.Euler(0f, 0f, rotSpd[i] * lp);
                    float a = Mathf.Clamp01(lp / 0.18f) * (1f - Mathf.Clamp01((lp - 0.56f) / 0.44f));
                    Color c = tints[i]; c.a = a * 0.92f; imgs[i].color = c;
                }
                yield return null;
            }

            if (root != null) UnityEngine.Object.Destroy(root);
            SafeDestroyMat(petalMat);
        }

        // =========================================================================
        // GROUP 2: AlphaSingleAllyHeal (#172 Mending Touch, #179 Gentle Renewal, #198 Time Rewind, #173 Quicksilver Draw)
        // ZERO repetition of Group 1 Lotus — 2 brand-new GPU shaders (Rising Mending Scan + CCW Time Rewind Dial)!
        // =========================================================================
        public static IEnumerator AnimateAlphaSingleAllyHeal(
            MonoBehaviour coroutineHost,
            Transform fxLayer,
            Vector3 casterLeaderPos,
            Vector3 targetAllyPos,
            int spellCardId)
        {
            if (coroutineHost == null || fxLayer == null) yield break;
            EnsureAssetsLoaded();
            Material addMat = CardStatusParticleVFX.GetAdditiveUIMaterial();

            if (spellCardId == 198)
            {
                // #198 Time Rewind: Counter-clockwise Reverse Golden Sands Vortex + upward renewal wave!
                coroutineHost.StartCoroutine(SpawnAlphaTimeRewindDial(fxLayer, targetAllyPos, 240f, 0.82f));
                coroutineHost.StartCoroutine(SpawnAlphaMendingSpiral(fxLayer, targetAllyPos, new Vector2(185f, 230f), 0.66f, 1f));
                coroutineHost.StartCoroutine(SpawnRisingHealingPetals(fxLayer, targetAllyPos, 24, 135f, 155f, 0.76f, addMat));
                yield break;
            }

            if (spellCardId == 173)
            {
                // #173 Quicksilver Draw (Pay 15 Commander HP -> Ally +8 permanent DEF):
                // Warm golden-emerald life droplets lift from Commander -> Ally -> rising mending wave!
                coroutineHost.StartCoroutine(SpawnFloatingLifeOrbs(
                    coroutineHost, fxLayer, casterLeaderPos, targetAllyPos, 7, 0.34f, addMat));
                yield return new WaitForSecondsRealtime(0.20f);
                coroutineHost.StartCoroutine(SpawnAlphaMendingSpiral(fxLayer, targetAllyPos, new Vector2(185f, 230f), 0.62f, 2f));
                coroutineHost.StartCoroutine(SpawnRisingHealingPetals(fxLayer, targetAllyPos, 18, 125f, 145f, 0.64f, addMat));
                yield break;
            }

            // #172 Mending Touch (1 rising wave) & #179 Gentle Renewal (2 richer rising waves)
            bool isRenewal = (spellCardId == 179);
            coroutineHost.StartCoroutine(SpawnAlphaMendingSpiral(
                fxLayer, targetAllyPos, new Vector2(185f, 235f), isRenewal ? 0.72f : 0.60f, isRenewal ? 2f : 1f));
            coroutineHost.StartCoroutine(SpawnRisingHealingPetals(
                fxLayer, targetAllyPos, isRenewal ? 24 : 16, 130f, 155f, 0.66f, addMat));
        }

        private static IEnumerator SpawnAlphaMendingSpiral(
            Transform layer, Vector3 worldPos, Vector2 size, float dur, float waves)
        {
            if (layer == null) yield break;
            EnsureAssetsLoaded();

            Vector3 localPos = layer.InverseTransformPoint(worldPos);
            var obj = new GameObject("AlphaMendingSpiral");
            obj.transform.SetParent(layer, false);
            var rt = obj.AddComponent<RectTransform>();
            rt.anchorMin = new Vector2(0.5f, 0.5f);
            rt.anchorMax = new Vector2(0.5f, 0.5f);
            rt.sizeDelta = size;
            rt.localPosition = new Vector3(localPos.x, localPos.y, 0f);
            rt.localScale = Vector3.one;

            Material mat = s_alphaMendingSpiralShader != null ? new Material(s_alphaMendingSpiralShader) : null;
            if (mat != null)
            {
                mat.SetFloat("_Progress", 0f);
                mat.SetFloat("_Waves", waves);
                mat.SetFloat("_Seed", UnityEngine.Random.Range(0.5f, 47.0f));
            }

            var img = obj.AddComponent<RawImage>();
            if (mat != null) img.material = mat;
            else { img.texture = s_bloomTex; img.material = CardStatusParticleVFX.GetAdditiveUIMaterial(); }
            img.color = Color.white;
            img.raycastTarget = false;

            float t = 0f;
            while (t < dur)
            {
                if (obj == null) { SafeDestroyMat(mat); yield break; }
                t += Time.unscaledDeltaTime;
                float p = Mathf.Clamp01(t / dur);
                if (mat != null) mat.SetFloat("_Progress", p);
                yield return null;
            }

            if (obj != null) UnityEngine.Object.Destroy(obj);
            SafeDestroyMat(mat);
        }

        private static IEnumerator SpawnAlphaTimeRewindDial(
            Transform layer, Vector3 worldPos, float size, float dur)
        {
            if (layer == null) yield break;
            EnsureAssetsLoaded();

            Vector3 localPos = layer.InverseTransformPoint(worldPos);
            var obj = new GameObject("AlphaTimeRewindDial");
            obj.transform.SetParent(layer, false);
            var rt = obj.AddComponent<RectTransform>();
            rt.anchorMin = new Vector2(0.5f, 0.5f);
            rt.anchorMax = new Vector2(0.5f, 0.5f);
            rt.sizeDelta = new Vector2(size, size);
            rt.localPosition = new Vector3(localPos.x, localPos.y, 0f);
            rt.localScale = Vector3.one;

            Material mat = s_alphaTimeRewindShader != null ? new Material(s_alphaTimeRewindShader) : null;
            if (mat != null)
            {
                mat.SetFloat("_Progress", 0f);
                mat.SetFloat("_Seed", UnityEngine.Random.Range(0.5f, 49.0f));
            }

            var img = obj.AddComponent<RawImage>();
            if (mat != null) img.material = mat;
            else { img.texture = s_bloomTex; img.material = CardStatusParticleVFX.GetAdditiveUIMaterial(); }
            img.color = Color.white;
            img.raycastTarget = false;

            float t = 0f;
            while (t < dur)
            {
                if (obj == null) { SafeDestroyMat(mat); yield break; }
                t += Time.unscaledDeltaTime;
                float p = Mathf.Clamp01(t / dur);
                if (mat != null) mat.SetFloat("_Progress", p);
                yield return null;
            }

            if (obj != null) UnityEngine.Object.Destroy(obj);
            SafeDestroyMat(mat);
        }

        // =========================================================================
        // GROUP 3: AlphaAllyBlessingWard (#174 Minor Siphon, #190 Vitality Surge, #180 Purify Vow, #186 Pure Lifelink, #188 Saint's Immunity)
        //   - #174 / #190: Living Double-Beat Vitality Heartbeat Rim Pulse + inward life droplets
        //   - #180 Purify Vow: Translucent Purifying Emerald-Gold Sanctuary Dome hugging the ally
        //   - #186 Pure Lifelink: Glowing Golden Martyr Life Orbs linking Commander <-> Ally + twin ward halos
        //   - #188 Saint's Immunity: Seraphic Golden-Emerald Wings & Immortal Halo Crown (AlphaSaintCrownUI.shader)
        // =========================================================================
        public static IEnumerator AnimateAlphaAllyBlessingWard(
            MonoBehaviour coroutineHost,
            Transform fxLayer,
            Vector3 casterLeaderPos,
            Vector3 targetAllyPos,
            int spellCardId)
        {
            if (coroutineHost == null || fxLayer == null) yield break;
            EnsureAssetsLoaded();
            Material addMat = CardStatusParticleVFX.GetAdditiveUIMaterial();

            if (spellCardId == 188)
            {
                // #188 Saint's Immunity (Elixir of Immortality): Seraphic Wings + Rising Divine Vapor + Immortal Crown Halo!
                coroutineHost.StartCoroutine(SpawnAlphaSacredVaporAura(fxLayer, targetAllyPos, new Vector2(230f, 270f), 0.84f, wardMode: 0f));
                coroutineHost.StartCoroutine(SpawnAlphaSaintCrown(fxLayer, targetAllyPos, new Vector2(315f, 265f), 0.88f));
                coroutineHost.StartCoroutine(SpawnRisingHealingPetals(fxLayer, targetAllyPos, 30, 175f, 180f, 0.82f, addMat));
                yield break;
            }

            if (spellCardId == 186)
            {
                // #186 Pure Lifelink (Martyr Shield): Woven Sacred Vapor on Commander -> Floating Golden Life Orbs -> Woven Vapor on Ally!
                coroutineHost.StartCoroutine(SpawnAlphaSacredVaporAura(fxLayer, casterLeaderPos, new Vector2(215f, 225f), 0.72f, wardMode: 1f));
                coroutineHost.StartCoroutine(SpawnFloatingLifeOrbs(
                    coroutineHost, fxLayer, casterLeaderPos, targetAllyPos, 8, 0.36f, addMat));
                yield return new WaitForSecondsRealtime(0.20f);
                coroutineHost.StartCoroutine(SpawnAlphaSacredVaporAura(fxLayer, targetAllyPos, new Vector2(235f, 275f), 0.78f, wardMode: 1f));
                coroutineHost.StartCoroutine(SpawnRisingHealingPetals(fxLayer, targetAllyPos, 24, 145f, 155f, 0.72f, addMat));
                yield break;
            }

            if (spellCardId == 180)
            {
                // #180 Purify Vow: Intricate Woven Sacred Filigree Vapor rising around the ally (ZERO plain green circle!)
                coroutineHost.StartCoroutine(SpawnAlphaSacredVaporAura(fxLayer, targetAllyPos, new Vector2(235f, 275f), 0.80f, wardMode: 1f));
                coroutineHost.StartCoroutine(SpawnRisingHealingPetals(fxLayer, targetAllyPos, 24, 140f, 155f, 0.72f, addMat));
                yield break;
            }

            // #174 Minor Siphon (25% Leech) & #190 Vitality Surge (50% Blood Siphon):
            // Intricate Rising Emerald-Gold Sacred Vapor with living double-beat heartbeat filaments (ZERO plain green frame!)
            bool isVitalitySurge = (spellCardId == 190);
            Vector2 vaporSize = isVitalitySurge ? new Vector2(250f, 290f) : new Vector2(225f, 265f);
            coroutineHost.StartCoroutine(SpawnAlphaSacredVaporAura(fxLayer, targetAllyPos, vaporSize, isVitalitySurge ? 0.84f : 0.74f, wardMode: 0f));
            coroutineHost.StartCoroutine(SpawnRisingHealingPetals(fxLayer, targetAllyPos, isVitalitySurge ? 30 : 20, 140f, 160f, 0.74f, addMat));
            if (isVitalitySurge)
            {
                yield return new WaitForSecondsRealtime(0.14f);
                coroutineHost.StartCoroutine(SpawnAlphaSacredVaporAura(fxLayer, targetAllyPos, new Vector2(265f, 305f), 0.66f, wardMode: 1f));
            }
        }

        /// <summary>
        /// Spawns intricate curling emerald-gold sacred vapor / healing steam with fine filigree tendrils & golden pollen.
        /// </summary>
        public static IEnumerator SpawnAlphaSacredVaporAura(
            Transform layer, Vector3 worldPos, Vector2 size, float dur, float wardMode)
        {
            if (layer == null) yield break;
            EnsureAssetsLoaded();

            Vector3 localPos = layer.InverseTransformPoint(worldPos);
            var obj = new GameObject("AlphaSacredVaporAura");
            obj.transform.SetParent(layer, false);
            var rt = obj.AddComponent<RectTransform>();
            rt.anchorMin = new Vector2(0.5f, 0.5f);
            rt.anchorMax = new Vector2(0.5f, 0.5f);
            rt.sizeDelta = size;
            rt.localPosition = new Vector3(localPos.x, localPos.y + 10f, 0f);
            rt.localScale = Vector3.one;

            Material mat = s_alphaSacredVaporShader != null ? new Material(s_alphaSacredVaporShader) : null;
            if (mat != null)
            {
                mat.SetFloat("_Progress", 0f);
                mat.SetFloat("_WardMode", wardMode);
                mat.SetFloat("_Seed", UnityEngine.Random.Range(0.5f, 49.0f));
            }

            var img = obj.AddComponent<RawImage>();
            if (mat != null) img.material = mat;
            else { img.texture = s_bloomTex; img.material = CardStatusParticleVFX.GetAdditiveUIMaterial(); }
            img.color = Color.white;
            img.raycastTarget = false;

            float t = 0f;
            while (t < dur)
            {
                if (obj == null) { SafeDestroyMat(mat); yield break; }
                t += Time.unscaledDeltaTime;
                float p = Mathf.Clamp01(t / dur);
                if (mat != null) mat.SetFloat("_Progress", p);
                yield return null;
            }

            if (obj != null) UnityEngine.Object.Destroy(obj);
            SafeDestroyMat(mat);
        }

        private static IEnumerator SpawnAlphaSaintCrown(
            Transform layer, Vector3 worldPos, Vector2 size, float dur)
        {
            if (layer == null) yield break;
            EnsureAssetsLoaded();

            Vector3 localPos = layer.InverseTransformPoint(worldPos);
            var obj = new GameObject("AlphaSaintCrown");
            obj.transform.SetParent(layer, false);
            var rt = obj.AddComponent<RectTransform>();
            rt.anchorMin = new Vector2(0.5f, 0.5f);
            rt.anchorMax = new Vector2(0.5f, 0.5f);
            rt.sizeDelta = size;
            rt.localPosition = new Vector3(localPos.x, localPos.y + 14f, 0f);
            rt.localScale = Vector3.one;

            Material mat = s_alphaSaintCrownShader != null ? new Material(s_alphaSaintCrownShader) : null;
            if (mat != null)
            {
                mat.SetFloat("_Progress", 0f);
                mat.SetFloat("_Seed", UnityEngine.Random.Range(0.5f, 47.0f));
            }

            var img = obj.AddComponent<RawImage>();
            if (mat != null) img.material = mat;
            else { img.texture = s_bloomTex; img.material = CardStatusParticleVFX.GetAdditiveUIMaterial(); }
            img.color = Color.white;
            img.raycastTarget = false;

            float t = 0f;
            while (t < dur)
            {
                if (obj == null) { SafeDestroyMat(mat); yield break; }
                t += Time.unscaledDeltaTime;
                float p = Mathf.Clamp01(t / dur);
                if (mat != null) mat.SetFloat("_Progress", p);
                yield return null;
            }

            if (obj != null) UnityEngine.Object.Destroy(obj);
            SafeDestroyMat(mat);
        }

        private static IEnumerator SpawnAlphaHeartbeatRimPulse(
            Transform layer, Vector3 worldPos, float scale, Color tint, Material addMat)
        {
            if (layer == null || s_rimGlowTex == null) yield break;
            Vector3 localPos = layer.InverseTransformPoint(worldPos);

            var obj = new GameObject("AlphaHeartbeatRim");
            obj.transform.SetParent(layer, false);
            var rt = obj.AddComponent<RectTransform>();
            rt.anchorMin = new Vector2(0.5f, 0.5f);
            rt.anchorMax = new Vector2(0.5f, 0.5f);
            rt.sizeDelta = new Vector2(174f * scale, 222f * scale);
            rt.localPosition = new Vector3(localPos.x, localPos.y, 0f);
            rt.localScale = Vector3.one;

            var img = obj.AddComponent<RawImage>();
            img.texture = s_rimGlowTex;
            img.material = addMat;
            img.color = new Color(tint.r, tint.g, tint.b, 0f);
            img.raycastTarget = false;

            float dur = 0.68f;
            float t = 0f;
            while (t < dur)
            {
                if (obj == null) yield break;
                t += Time.unscaledDeltaTime;
                float p = Mathf.Clamp01(t / dur);
                // Two distinct heartbeat swells ("Lub-Dub") at p=0.22 and p=0.52!
                float b1 = Mathf.Exp(-Mathf.Pow((p - 0.22f) / 0.12f, 2f));
                float b2 = Mathf.Exp(-Mathf.Pow((p - 0.54f) / 0.14f, 2f)) * 0.92f;
                float beat = Mathf.Clamp01(b1 + b2);
                rt.localScale = Vector3.one * (0.94f + beat * 0.16f);
                img.color = new Color(tint.r, tint.g, tint.b, beat * 0.95f);
                yield return null;
            }
            if (obj != null) UnityEngine.Object.Destroy(obj);
        }
    }
}
