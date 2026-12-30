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
        private static Shader s_arcaneCrystalShardShader;
        private static Shader s_arcaneHarmonySweepShader;
        private static Shader s_arcaneEchoRippleShader;
        private static Shader s_arcaneLightningBoltShader;
        private static Shader s_arcaneShatterCracksShader;
        private static Shader s_arcaneStarfallCometShader;
        private static Shader s_arcanePolymorphVortexShader;
        private static Texture2D s_sparkTex;
        private static Texture2D s_bloomTex;
        private static Texture2D s_rimGlowTex;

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
            if (s_arcaneCrystalShardShader == null)
                s_arcaneCrystalShardShader = Resources.Load<Shader>("Shaders/ArcaneCrystalShardUI") ?? Shader.Find("UI/ArcaneCrystalShard");
            if (s_arcaneHarmonySweepShader == null)
                s_arcaneHarmonySweepShader = Resources.Load<Shader>("Shaders/ArcaneHarmonySweepUI") ?? Shader.Find("UI/ArcaneHarmonySweep");
            if (s_arcaneEchoRippleShader == null)
                s_arcaneEchoRippleShader = Resources.Load<Shader>("Shaders/ArcaneEchoRippleUI") ?? Shader.Find("UI/ArcaneEchoRipple");
            if (s_arcaneLightningBoltShader == null)
                s_arcaneLightningBoltShader = Resources.Load<Shader>("Shaders/ArcaneLightningBoltUI") ?? Shader.Find("UI/ArcaneLightningBolt");
            if (s_arcaneShatterCracksShader == null)
                s_arcaneShatterCracksShader = Resources.Load<Shader>("Shaders/ArcaneShatterCracksUI") ?? Shader.Find("UI/ArcaneShatterCracks");
            if (s_arcaneStarfallCometShader == null)
                s_arcaneStarfallCometShader = Resources.Load<Shader>("Shaders/ArcaneStarfallCometUI") ?? Shader.Find("UI/ArcaneStarfallComet");
            if (s_arcanePolymorphVortexShader == null)
                s_arcanePolymorphVortexShader = Resources.Load<Shader>("Shaders/ArcanePolymorphVortexUI") ?? Shader.Find("UI/ArcanePolymorphVortex");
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

        // =========================================================================
        // GROUP 2: ArcaneDrawTutor (#442, #446, #447, #453, #463)
        // ORIGINAL CONCEPT — Prismatic Crystal Shards falling rapidly like sparkling frost-snow
        // right down across the Hand Card Bar! (ZERO fake cards, ZERO recycled threads!)
        //   - #442 (1 card): Crisp flurry of 28 fast crystal shards cascading onto Hand Bar
        //   - #447 (2 cards): Rich 44-shard prismatic crystal snowfall + Deck Vault prism burst
        //   - #453 (3 cards): Full 60-shard dazzling crystal blizzard across the entire Hand Bar
        //   - #446 Quick Conversion: Upward crystal shatter pop from Hand -> fast 44-shard snowfall
        //   - #463 Grand Arcane Well: Upward crystal lift off Hand Bar -> brisk 56-shard fresh snowfall
        // =========================================================================
        public static IEnumerator AnimateArcaneDrawTutor(
            MonoBehaviour coroutineHost,
            Transform fxLayer,
            Vector3 originPos,
            Vector3 deckPos,
            Vector3 handPos,
            int spellCardId)
        {
            if (coroutineHost == null || fxLayer == null) yield break;
            EnsureAssetsLoaded();
            Material addMat = CardStatusParticleVFX.GetAdditiveUIMaterial();

            // Crisp prismatic crystal burst at Deck Vault to signal draw source
            coroutineHost.StartCoroutine(SpawnCrystalBurstAtPoint(fxLayer, deckPos, 24, 78f, 0.36f, addMat));

            if (spellCardId == 463)
            {
                // #463 Grand Arcane Well: Dense silky snowfall of 115 fine crystal flakes cascading down onto Hand Bar!
                coroutineHost.StartCoroutine(SpawnCrystalSnowfallOverHand(
                    fxLayer, handPos, shardCount: 115, barSpanX: 860f, fallHeight: 295f, fallDur: 0.48f, rising: false, addMat));
                yield break;
            }

            if (spellCardId == 446)
            {
                // #446 Quick Conversion: Crisp prism shatter burst at center/hand (discard) -> silky 95-flake snowfall!
                coroutineHost.StartCoroutine(SpawnCrystalBurstAtPoint(fxLayer, Vector3.Lerp(handPos, originPos, 0.45f), 28, 105f, 0.34f, addMat));
                yield return new WaitForSecondsRealtime(0.10f);

                coroutineHost.StartCoroutine(SpawnCrystalSnowfallOverHand(
                    fxLayer, handPos, shardCount: 95, barSpanX: 800f, fallHeight: 270f, fallDur: 0.46f, rising: false, addMat));
                yield break;
            }

            // Direct Draw / Tutor (#442 = 65 fine flakes, #447 = 95 fine flakes, #453 = 130 fine flakes)
            int shardCount = (spellCardId == 453) ? 130 : (spellCardId == 447 ? 95 : 65);
            float barSpan  = (spellCardId == 453) ? 880f : (spellCardId == 447 ? 780f : 660f);
            float fallH    = (spellCardId == 453) ? 305f : 265f;

            coroutineHost.StartCoroutine(SpawnCrystalSnowfallOverHand(
                fxLayer, handPos, shardCount, barSpan, fallH, 0.48f, rising: false, addMat));
        }

        /// <summary>
        /// Spawns a brisk, sparkling snowfall of faceted prismatic frost-silver & sky-blue crystal shards
        /// cascading rapidly across the Hand Card Bar (or lifting upward when rising=true).
        /// </summary>
        private static IEnumerator SpawnCrystalSnowfallOverHand(
            Transform layer,
            Vector3 handWorldPos,
            int shardCount,
            float barSpanX,
            float fallHeight,
            float fallDur,
            bool rising,
            Material addMat)
        {
            if (layer == null) yield break;
            EnsureAssetsLoaded();

            Vector3 localHand = layer.InverseTransformPoint(handWorldPos);

            var root = new GameObject("ArcaneCrystalSnowfall");
            root.transform.SetParent(layer, false);
            var rrt = root.AddComponent<RectTransform>();
            rrt.anchorMin = new Vector2(0.5f, 0.5f);
            rrt.anchorMax = new Vector2(0.5f, 0.5f);
            rrt.sizeDelta = new Vector2(barSpanX + 120f, fallHeight + 160f);
            rrt.localPosition = new Vector3(localHand.x, localHand.y, 0f);
            rrt.localScale = Vector3.one;

            Material sharedShardMat = s_arcaneCrystalShardShader != null ? new Material(s_arcaneCrystalShardShader) : null;
            if (sharedShardMat != null) sharedShardMat.SetFloat("_Seed", UnityEngine.Random.Range(0.5f, 47.0f));

            RectTransform[] rts = new RectTransform[shardCount];
            RawImage[] imgs = new RawImage[shardCount];
            float[] startX = new float[shardCount];
            float[] startY = new float[shardCount];
            float[] driftX = new float[shardCount];
            float[] speedMult = new float[shardCount];
            float[] delayFrac = new float[shardCount];
            float[] baseRot = new float[shardCount];
            float[] rotSpeed = new float[shardCount];
            Color[] tints = new Color[shardCount];

            for (int i = 0; i < shardCount; i++)
            {
                var sObj = new GameObject($"CrystalFlake_{i}");
                sObj.transform.SetParent(root.transform, false);
                var srt = sObj.AddComponent<RectTransform>();
                srt.anchorMin = new Vector2(0.5f, 0.5f);
                srt.anchorMax = new Vector2(0.5f, 0.5f);

                // Smaller, delicate fine frost-diamond flakes + tiny sparkling snow dust
                bool isLargeCrystal = (i % 4 == 0);
                float w = isLargeCrystal ? UnityEngine.Random.Range(8.5f, 13.0f) : UnityEngine.Random.Range(4.0f, 8.0f);
                float h = w * UnityEngine.Random.Range(1.08f, 1.35f);
                srt.sizeDelta = new Vector2(w, h);

                var simg = sObj.AddComponent<RawImage>();
                if (sharedShardMat != null)
                {
                    simg.material = sharedShardMat;
                }
                else
                {
                    simg.texture = s_sparkTex != null ? s_sparkTex : s_bloomTex;
                    simg.material = addMat;
                }
                Color c = Color.Lerp(ColElectric, ColFrost, UnityEngine.Random.Range(0.30f, 0.98f));
                tints[i] = c;
                simg.color = new Color(c.r, c.g, c.b, 0f);
                simg.raycastTarget = false;

                // Evenly distributed with jitter across the entire Hand Bar width
                float u = (i + UnityEngine.Random.Range(0.1f, 0.9f)) / shardCount;
                startX[i] = Mathf.Lerp(-barSpanX * 0.5f, barSpanX * 0.5f, u);
                startY[i] = rising
                    ? UnityEngine.Random.Range(-35f, 45f)
                    : UnityEngine.Random.Range(fallHeight * 0.58f, fallHeight * 1.08f);
                driftX[i] = UnityEngine.Random.Range(-38f, 38f);
                speedMult[i] = UnityEngine.Random.Range(0.88f, 1.28f);
                delayFrac[i] = UnityEngine.Random.Range(0.0f, 0.36f);
                baseRot[i] = UnityEngine.Random.Range(-28f, 28f);
                rotSpeed[i] = UnityEngine.Random.Range(-140f, 140f);

                rts[i] = srt;
                imgs[i] = simg;
            }

            float totalDur = fallDur + 0.34f;
            float t = 0f;
            while (t < totalDur)
            {
                if (root == null) { SafeDestroyMat(sharedShardMat); yield break; }
                t += Time.unscaledDeltaTime;
                float globalP = Mathf.Clamp01(t / totalDur);

                for (int i = 0; i < shardCount; i++)
                {
                    if (rts[i] == null || imgs[i] == null) continue;
                    if (globalP < delayFrac[i]) continue;

                    float lp = Mathf.Clamp01(((globalP - delayFrac[i]) / (1f - delayFrac[i] + 0.001f)) * speedMult[i]);
                    if (lp >= 1f)
                    {
                        Color doneC = tints[i]; doneC.a = 0f; imgs[i].color = doneC;
                        continue;
                    }

                    // Smooth, silky brisk snowfall with gentle lateral flutter
                    float travel = rising
                        ? (EaseOutCubic(lp) * fallHeight)
                        : -(Mathf.Pow(lp, 1.15f) * (fallHeight + 65f));
                    float flutter = Mathf.Sin(lp * 8.0f + i * 1.3f) * 9f;
                    float x = startX[i] + driftX[i] * lp + flutter;
                    float y = startY[i] + travel;
                    rts[i].anchoredPosition = new Vector2(x, y);
                    rts[i].localRotation = Quaternion.Euler(0f, 0f, baseRot[i] + rotSpeed[i] * lp);

                    // Soft dreamy fade-in & fade-out with delicate prism twinkle
                    float fadeIn = Mathf.Clamp01(lp / 0.20f);
                    float fadeOut = 1f - Mathf.Clamp01((lp - 0.58f) / 0.42f);
                    float twinkle = 0.74f + 0.26f * Mathf.Sin(lp * 15f + i * 2.7f);
                    Color c = tints[i];
                    c.a = fadeIn * fadeOut * twinkle * 0.90f;
                    imgs[i].color = c;
                }
                yield return null;
            }

            if (root != null) UnityEngine.Object.Destroy(root);
            SafeDestroyMat(sharedShardMat);
        }

        /// <summary>
        /// Compact radial burst of sparkling prismatic crystal shards at a focal point (Deck Vault / Discard pop).
        /// </summary>
        private static IEnumerator SpawnCrystalBurstAtPoint(
            Transform layer, Vector3 worldPos, int count, float radius, float dur, Material addMat)
        {
            if (layer == null) yield break;
            EnsureAssetsLoaded();

            Vector3 localPos = layer.InverseTransformPoint(worldPos);
            var root = new GameObject("ArcaneCrystalBurst");
            root.transform.SetParent(layer, false);
            var rrt = root.AddComponent<RectTransform>();
            rrt.anchorMin = new Vector2(0.5f, 0.5f);
            rrt.anchorMax = new Vector2(0.5f, 0.5f);
            rrt.sizeDelta = new Vector2(radius * 2.4f, radius * 2.4f);
            rrt.localPosition = new Vector3(localPos.x, localPos.y, 0f);
            rrt.localScale = Vector3.one;

            Material shardMat = s_arcaneCrystalShardShader != null ? new Material(s_arcaneCrystalShardShader) : null;
            if (shardMat != null) shardMat.SetFloat("_Seed", UnityEngine.Random.Range(0.5f, 41.0f));

            RectTransform[] rts = new RectTransform[count];
            RawImage[] imgs = new RawImage[count];
            Vector2[] dirs = new Vector2[count];
            Color[] tints = new Color[count];

            for (int i = 0; i < count; i++)
            {
                var sObj = new GameObject($"Shard_{i}");
                sObj.transform.SetParent(root.transform, false);
                var srt = sObj.AddComponent<RectTransform>();
                srt.anchorMin = new Vector2(0.5f, 0.5f);
                srt.anchorMax = new Vector2(0.5f, 0.5f);
                float sz = UnityEngine.Random.Range(10f, 20f);
                srt.sizeDelta = new Vector2(sz, sz * 1.4f);
                float ang = (i / (float)count) * Mathf.PI * 2f + UnityEngine.Random.Range(-0.22f, 0.22f);
                float dist = radius * UnityEngine.Random.Range(0.55f, 1.15f);
                dirs[i] = new Vector2(Mathf.Cos(ang) * dist, Mathf.Sin(ang) * dist);
                srt.localRotation = Quaternion.Euler(0f, 0f, ang * Mathf.Rad2Deg - 90f);

                var simg = sObj.AddComponent<RawImage>();
                if (shardMat != null) simg.material = shardMat;
                else { simg.texture = s_sparkTex; simg.material = addMat; }
                tints[i] = Color.Lerp(ColElectric, ColFrost, UnityEngine.Random.Range(0.3f, 0.95f));
                simg.color = tints[i];
                simg.raycastTarget = false;
                rts[i] = srt;
                imgs[i] = simg;
            }

            float t = 0f;
            while (t < dur)
            {
                if (root == null) { SafeDestroyMat(shardMat); yield break; }
                t += Time.unscaledDeltaTime;
                float p = Mathf.Clamp01(t / dur);
                float ep = EaseOutCubic(p);
                float a = Mathf.Clamp01(p / 0.14f) * (1f - Mathf.Clamp01((p - 0.52f) / 0.48f));
                for (int i = 0; i < count; i++)
                {
                    if (rts[i] == null || imgs[i] == null) continue;
                    rts[i].anchoredPosition = dirs[i] * ep;
                    rts[i].localScale = Vector3.one * Mathf.Lerp(1.1f, 0.35f, p);
                    Color c = tints[i]; c.a = a; imgs[i].color = c;
                }
                yield return null;
            }

            if (root != null) UnityEngine.Object.Destroy(root);
            SafeDestroyMat(shardMat);
        }

        // =========================================================================
        // GROUP 3: ArcaneHandEmpower (#443, #451, #459 Discount | #452, #457, #465 Copy/Echo)
        // TWO DISTINCT VISUAL FAMILIES targeting the CASTER'S OWN HAND BAR:
        //   - Cost Discount (#443, #451, #459): Silky Horizontal Harmony Wave sweeping across caster's Hand Bar
        //   - Copy / Echo   (#452, #457, #465): Hair-Thin Concentric Starlight Echo Ripples on caster's Hand Bar
        // =========================================================================
        public static IEnumerator AnimateArcaneHandEmpower(
            MonoBehaviour coroutineHost,
            Transform fxLayer,
            Vector3 originPos,
            Vector3 deckPos,
            Vector3 handPos,
            int spellCardId)
        {
            if (coroutineHost == null || fxLayer == null) yield break;
            EnsureAssetsLoaded();
            Material addMat = CardStatusParticleVFX.GetAdditiveUIMaterial();

            // --- FAMILY 3A: COST DISCOUNT (#443, #451, #459) ---
            if (spellCardId == 443 || spellCardId == 451 || spellCardId == 459)
            {
                bool isSingleBreeze = (spellCardId == 443);
                bool isMagicTorrent = (spellCardId == 459);

                float sweepW = isMagicTorrent ? 940f : (isSingleBreeze ? 680f : 860f);
                float sweepH = isMagicTorrent ? 225f : 185f;
                float sweepMode = isSingleBreeze ? 0f : 1f; // 0 = sleek breeze L->R, 1 = center-outward symphony wave

                coroutineHost.StartCoroutine(SpawnHarmonyWaveOverHand(
                    fxLayer, handPos, new Vector2(sweepW, sweepH), 0.46f, sweepMode, ColElectric, 0.96f));
                coroutineHost.StartCoroutine(SpawnRisingAetherMotes(fxLayer, handPos, isMagicTorrent ? 24 : 16, sweepW * 0.34f, addMat));

                if (isMagicTorrent)
                {
                    // #459 Magic Torrent (-2 all hand + draw 1): secondary frost-silver harmony wave + light crystal flurry!
                    yield return new WaitForSecondsRealtime(0.11f);
                    coroutineHost.StartCoroutine(SpawnHarmonyWaveOverHand(
                        fxLayer, handPos, new Vector2(sweepW * 1.06f, sweepH * 1.12f), 0.44f, 1f, ColFrost, 0.88f));
                    coroutineHost.StartCoroutine(SpawnCrystalSnowfallOverHand(
                        fxLayer, handPos, shardCount: 38, barSpanX: 720f, fallHeight: 230f, fallDur: 0.40f, rising: false, addMat));
                }
                yield break;
            }

            // --- FAMILY 3B: ECHO / COPY INTO CASTER'S OWN HAND (#452, #457, #465) ---
            if (spellCardId == 452)
            {
                // #452 Spell Salvage (copies cheapest T1-3 spell in your hand -> into your hand):
                // Misty Echo Ripples + soft phantom star-petals directly over your Hand Bar!
                coroutineHost.StartCoroutine(SpawnEchoRippleAtPoint(fxLayer, handPos, 285f, 0.62f, 3f, ColElectric, 0.95f));
                coroutineHost.StartCoroutine(SpawnRisingAetherMotes(fxLayer, handPos, 20, 110f, addMat));
                yield return new WaitForSecondsRealtime(0.11f);
                coroutineHost.StartCoroutine(SpawnEchoRippleAtPoint(fxLayer, handPos + new Vector3(48f, 10f, 0f), 215f, 0.50f, 2f, ColFrost, 0.88f));
                yield break;
            }

            if (spellCardId == 457)
            {
                // #457 Arcane Echo (adds 1 copy of your last spell to your hand at 1 mana):
                // Ethereal misty echo at center -> cascades straight down to a luminous misty ripple on your Hand Bar!
                coroutineHost.StartCoroutine(SpawnEchoRippleAtPoint(fxLayer, originPos, 245f, 0.52f, 2f, ColElectric, 0.90f));
                yield return new WaitForSecondsRealtime(0.11f);
                Vector3 midPt = Vector3.Lerp(originPos, handPos, 0.52f);
                coroutineHost.StartCoroutine(SpawnEchoRippleAtPoint(fxLayer, midPt, 195f, 0.44f, 2f, ColFrost, 0.76f));
                yield return new WaitForSecondsRealtime(0.10f);
                coroutineHost.StartCoroutine(SpawnEchoRippleAtPoint(fxLayer, handPos, 295f, 0.60f, 3f, ColFrost, 0.96f));
                coroutineHost.StartCoroutine(SpawnRisingAetherMotes(fxLayer, handPos, 22, 115f, addMat));
                yield break;
            }

            // #465 Grand Echo (adds 2 discounted copies of your last spell to your hand!):
            // Grand misty echo at center -> splits into TWO parallel misty echo ripples landing left & right on your Hand Bar!
            coroutineHost.StartCoroutine(SpawnEchoRippleAtPoint(fxLayer, originPos, 285f, 0.58f, 3f, ColElectric, 0.94f));
            yield return new WaitForSecondsRealtime(0.12f);
            Vector3 leftHandPt  = handPos + new Vector3(-140f, 8f, 0f);
            Vector3 rightHandPt = handPos + new Vector3(140f, 8f, 0f);
            coroutineHost.StartCoroutine(SpawnEchoRippleAtPoint(fxLayer, leftHandPt, 275f, 0.62f, 3f, ColFrost, 0.95f));
            coroutineHost.StartCoroutine(SpawnEchoRippleAtPoint(fxLayer, rightHandPt, 275f, 0.62f, 3f, ColElectric, 0.95f));
            coroutineHost.StartCoroutine(SpawnRisingAetherMotes(fxLayer, leftHandPt, 18, 95f, addMat));
            coroutineHost.StartCoroutine(SpawnRisingAetherMotes(fxLayer, rightHandPt, 18, 95f, addMat));
        }

        private static IEnumerator SpawnHarmonyWaveOverHand(
            Transform layer, Vector3 handWorldPos, Vector2 size, float dur, float mode, Color tint, float alphaMult)
        {
            if (layer == null) yield break;
            EnsureAssetsLoaded();

            Vector3 localPos = layer.InverseTransformPoint(handWorldPos);
            var obj = new GameObject("ArcaneHarmonyWave");
            obj.transform.SetParent(layer, false);
            var rt = obj.AddComponent<RectTransform>();
            rt.anchorMin = new Vector2(0.5f, 0.5f);
            rt.anchorMax = new Vector2(0.5f, 0.5f);
            rt.sizeDelta = size;
            rt.localPosition = new Vector3(localPos.x, localPos.y, 0f);
            rt.localScale = Vector3.one;

            Material mat = s_arcaneHarmonySweepShader != null ? new Material(s_arcaneHarmonySweepShader) : null;
            if (mat != null)
            {
                mat.SetFloat("_Progress", 0f);
                mat.SetFloat("_Mode", mode);
                mat.SetFloat("_Seed", UnityEngine.Random.Range(0.5f, 47.0f));
            }

            var img = obj.AddComponent<RawImage>();
            if (mat != null) img.material = mat;
            else { img.texture = s_bloomTex; img.material = CardStatusParticleVFX.GetAdditiveUIMaterial(); }
            img.color = new Color(tint.r, tint.g, tint.b, alphaMult);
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

        private static IEnumerator SpawnEchoRippleAtPoint(
            Transform layer, Vector3 worldPos, float size, float dur, float rings, Color tint, float alphaMult)
        {
            if (layer == null) yield break;
            EnsureAssetsLoaded();

            Vector3 localPos = layer.InverseTransformPoint(worldPos);
            var obj = new GameObject("ArcaneEchoRipple");
            obj.transform.SetParent(layer, false);
            var rt = obj.AddComponent<RectTransform>();
            rt.anchorMin = new Vector2(0.5f, 0.5f);
            rt.anchorMax = new Vector2(0.5f, 0.5f);
            rt.sizeDelta = new Vector2(size, size);
            rt.localPosition = new Vector3(localPos.x, localPos.y, 0f);
            rt.localScale = Vector3.one;

            Material mat = s_arcaneEchoRippleShader != null ? new Material(s_arcaneEchoRippleShader) : null;
            if (mat != null)
            {
                mat.SetFloat("_Progress", 0f);
                mat.SetFloat("_Rings", rings);
                mat.SetFloat("_Seed", UnityEngine.Random.Range(0.5f, 49.0f));
            }

            var img = obj.AddComponent<RawImage>();
            if (mat != null) img.material = mat;
            else { img.texture = s_bloomTex; img.material = CardStatusParticleVFX.GetAdditiveUIMaterial(); }
            img.color = new Color(tint.r, tint.g, tint.b, alphaMult);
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
        // GROUP 4: ArcaneSingleStrike (#444 Mana Overload, #469 Arcane Apocalypse, #460 Archive of Wisdom)
        //   - #444 Mana Overload: Living branching GPU Lightning Bolt from card -> target enemy + ionized blast!
        //   - #469 Arcane Apocalypse: Frost-blue rend bolt -> glowing crystal fracture cracks + falling armor shards!
        //   - #460 Archive of Wisdom: Misty vortex engulfs enemy -> fine threads banish it to Enemy Deck + light draw snowfall!
        // =========================================================================
        public static IEnumerator AnimateArcaneSingleStrike(
            MonoBehaviour coroutineHost,
            Transform fxLayer,
            Vector3 originPos,
            Vector3 targetPos,
            Vector3 enemyDeckPos,
            Vector3 casterHandPos,
            int spellCardId,
            int spellsCastThisTurn,
            GameObject heldBounceCardVisual = null,
            Action onBounceVisualDone = null)
        {
            if (coroutineHost == null || fxLayer == null)
            {
                if (heldBounceCardVisual != null) UnityEngine.Object.Destroy(heldBounceCardVisual);
                onBounceVisualDone?.Invoke();
                yield break;
            }
            EnsureAssetsLoaded();
            Material addMat = CardStatusParticleVFX.GetAdditiveUIMaterial();

            if (spellCardId == 460)
            {
                // #460 Archive of Wisdom: Vortex engulfs the held enemy monster right on its slot,
                // then fine threads whisk the card itself straight into the opponent's Deck Vault + light draw snowfall!
                coroutineHost.StartCoroutine(SpawnEchoRippleAtPoint(fxLayer, targetPos, 230f, 0.50f, 3f, ColElectric, 0.94f));
                coroutineHost.StartCoroutine(SpawnCrystalBurstAtPoint(fxLayer, targetPos, 18, 86f, 0.36f, addMat));
                yield return new WaitForSecondsRealtime(0.10f);

                // Two fine gossamer banish threads pull the target straight into the opponent's Deck Vault!
                coroutineHost.StartCoroutine(SpawnCurvedLightningConduit(
                    coroutineHost, fxLayer, targetPos, enemyDeckPos,
                    66f, 44f, 0.30f, 0.14f, ColElectric, addMat));
                coroutineHost.StartCoroutine(SpawnCurvedLightningConduit(
                    coroutineHost, fxLayer, targetPos, enemyDeckPos,
                    -54f, 42f, 0.32f, 0.13f, ColFrost, addMat));

                // Fly the held enemy card visual smoothly from its slot straight into the opponent's Deck Vault!
                if (heldBounceCardVisual != null)
                {
                    Vector3 startScale = heldBounceCardVisual.transform.localScale;
                    Vector3 diff = enemyDeckPos - targetPos;
                    Vector3 perp = diff.sqrMagnitude > 1f ? new Vector3(-diff.normalized.y, diff.normalized.x, 0f) : Vector3.up;
                    Vector3 midPt = (targetPos + enemyDeckPos) * 0.5f + perp * 52f;
                    float flyDur = 0.28f;
                    float ft = 0f;
                    while (ft < flyDur)
                    {
                        if (heldBounceCardVisual == null) break;
                        ft += Time.unscaledDeltaTime;
                        float p = Mathf.Clamp01(ft / flyDur);
                        float ep = EaseOutCubic(p);
                        Vector3 q1 = Vector3.Lerp(targetPos, midPt, ep);
                        Vector3 q2 = Vector3.Lerp(midPt, enemyDeckPos, ep);
                        heldBounceCardVisual.transform.position = Vector3.Lerp(q1, q2, ep);
                        heldBounceCardVisual.transform.localScale = Vector3.Lerp(startScale, startScale * 0.24f, ep);
                        heldBounceCardVisual.transform.localRotation = Quaternion.Euler(0f, 0f, Mathf.Lerp(0f, -18f, ep));
                        yield return null;
                    }
                    if (heldBounceCardVisual != null) UnityEngine.Object.Destroy(heldBounceCardVisual);
                    onBounceVisualDone?.Invoke();
                }
                else
                {
                    yield return new WaitForSecondsRealtime(0.20f);
                }

                coroutineHost.StartCoroutine(SpawnArcaneRuneBloom(fxLayer, enemyDeckPos, 175f, 0.46f, ColFrost, 0.90f));

                // Light crystal snowfall on caster's Hand Bar for the 1 drawn Spell
                coroutineHost.StartCoroutine(SpawnCrystalSnowfallOverHand(
                    fxLayer, casterHandPos, shardCount: 34, barSpanX: 640f, fallHeight: 220f, fallDur: 0.40f, rising: false, addMat));
                yield break;
            }

            if (spellCardId == 469)
            {
                // #469 Arcane Apocalypse (-50% current DEF): Sleek frost-silver rend strike -> glowing crystal fracture cracks + falling broken armor shards!
                coroutineHost.StartCoroutine(SpawnArcaneLightningBolt(fxLayer, originPos, targetPos, 145f, 0.32f, 0.95f, ColFrost, addMat));
                yield return new WaitForSecondsRealtime(0.06f);

                coroutineHost.StartCoroutine(SpawnShatterCracksAtPoint(fxLayer, targetPos, 215f, 0.56f, ColElectric));
                // Tumbling broken frost-crystal shards falling downward off the monster (visual armor melt!)
                coroutineHost.StartCoroutine(SpawnCrystalSnowfallOverHand(
                    fxLayer, targetPos + new Vector3(0f, -15f, 0f), shardCount: 28, barSpanX: 145f, fallHeight: 140f, fallDur: 0.42f, rising: false, addMat));
                yield break;
            }

            // #444 Mana Overload: Living Branching Lightning Strike (scales intensity with spellsCastThisTurn!)
            float overloadIntensity = Mathf.Clamp(1.0f + Mathf.Max(0, spellsCastThisTurn - 1) * 0.25f, 1.0f, 1.85f);
            coroutineHost.StartCoroutine(SpawnArcaneLightningBolt(fxLayer, originPos, targetPos, 175f, 0.40f, overloadIntensity, ColElectric, addMat));
            if (spellsCastThisTurn >= 2)
            {
                // Extra crackling secondary fork when Mana Overload is charged!
                coroutineHost.StartCoroutine(SpawnArcaneLightningBolt(fxLayer, originPos, targetPos, 195f, 0.36f, overloadIntensity * 0.85f, ColFrost, addMat));
            }

            yield return new WaitForSecondsRealtime(0.06f);
            // Crisp electric impact burst + shockwave ring + radial ionized sparks on struck enemy!
            coroutineHost.StartCoroutine(SpawnEchoRippleAtPoint(fxLayer, targetPos, 195f * (0.9f + overloadIntensity * 0.15f), 0.42f, 2f, ColFrost, 0.92f));
            coroutineHost.StartCoroutine(SpawnCrystalBurstAtPoint(fxLayer, targetPos, 22, 95f, 0.36f, addMat));
        }

        /// <summary>
        /// Fires a living GPU branching lightning strike spanning 100% unbroken in local Canvas space from startPos -> endPos.
        /// </summary>
        public static IEnumerator SpawnArcaneLightningBolt(
            Transform layer,
            Vector3 startPos,
            Vector3 endPos,
            float quadHeight,
            float dur,
            float intensity,
            Color tint,
            Material addMat)
        {
            if (layer == null) yield break;
            EnsureAssetsLoaded();

            Vector3 localStart = layer.InverseTransformPoint(startPos);
            Vector3 localEnd   = layer.InverseTransformPoint(endPos);
            Vector2 localDiff  = new Vector2(localEnd.x - localStart.x, localEnd.y - localStart.y);
            float localDist    = localDiff.magnitude;
            if (localDist < 12f) yield break;

            float ang = Mathf.Atan2(localDiff.y, localDiff.x) * Mathf.Rad2Deg;

            var obj = new GameObject("ArcaneLightningStrike");
            obj.transform.SetParent(layer, false);
            var rt = obj.AddComponent<RectTransform>();
            rt.anchorMin = new Vector2(0.5f, 0.5f);
            rt.anchorMax = new Vector2(0.5f, 0.5f);
            rt.sizeDelta = new Vector2(localDist, quadHeight);
            rt.localPosition = new Vector3((localStart.x + localEnd.x) * 0.5f, (localStart.y + localEnd.y) * 0.5f, 0f);
            rt.localRotation = Quaternion.Euler(0f, 0f, ang);
            rt.localScale = Vector3.one;

            Material mat = s_arcaneLightningBoltShader != null ? new Material(s_arcaneLightningBoltShader) : null;
            if (mat != null)
            {
                mat.SetFloat("_Progress", 0f);
                mat.SetFloat("_Intensity", intensity);
                mat.SetFloat("_Seed", UnityEngine.Random.Range(0.5f, 49.0f));
                mat.SetFloat("_QuadHeight", quadHeight);
            }

            var img = obj.AddComponent<RawImage>();
            if (mat != null) img.material = mat;
            else { img.texture = s_bloomTex; img.material = addMat; }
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

        private static IEnumerator SpawnShatterCracksAtPoint(
            Transform layer, Vector3 worldPos, float size, float dur, Color tint)
        {
            if (layer == null) yield break;
            EnsureAssetsLoaded();

            Vector3 localPos = layer.InverseTransformPoint(worldPos);
            var obj = new GameObject("ArcaneShatterCracks");
            obj.transform.SetParent(layer, false);
            var rt = obj.AddComponent<RectTransform>();
            rt.anchorMin = new Vector2(0.5f, 0.5f);
            rt.anchorMax = new Vector2(0.5f, 0.5f);
            rt.sizeDelta = new Vector2(size, size * 1.25f);
            rt.localPosition = new Vector3(localPos.x, localPos.y, 0f);
            rt.localScale = Vector3.one;

            Material mat = s_arcaneShatterCracksShader != null ? new Material(s_arcaneShatterCracksShader) : null;
            if (mat != null)
            {
                mat.SetFloat("_Progress", 0f);
                mat.SetFloat("_Seed", UnityEngine.Random.Range(0.5f, 47.0f));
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

        // =========================================================================
        // GROUP 5: ArcaneCommanderBeam (#455 Mind Storm)
        // Braided psychic sky-blue lightning bolts surging straight from card -> Enemy Commander HP Bar!
        // =========================================================================
        public static IEnumerator AnimateArcaneCommanderBeam(
            MonoBehaviour coroutineHost,
            Transform fxLayer,
            Vector3 originPos,
            Vector3 defenderLeaderPos,
            int handSpellCount)
        {
            if (coroutineHost == null || fxLayer == null) yield break;
            EnsureAssetsLoaded();
            Material addMat = CardStatusParticleVFX.GetAdditiveUIMaterial();

            int bolts = Mathf.Clamp(handSpellCount >= 3 ? 3 : 2, 2, 3);
            float intensity = Mathf.Clamp(1.05f + handSpellCount * 0.14f, 1.05f, 1.75f);

            for (int i = 0; i < bolts; i++)
            {
                Color tint = (i % 2 == 0) ? ColElectric : ColFrost;
                float qh = 175f + i * 22f;
                coroutineHost.StartCoroutine(SpawnArcaneLightningBolt(
                    fxLayer, originPos, defenderLeaderPos, qh, 0.40f, intensity, tint, addMat));
                if (i < bolts - 1) yield return new WaitForSecondsRealtime(0.055f);
            }

            yield return new WaitForSecondsRealtime(0.06f);
            coroutineHost.StartCoroutine(SpawnEchoRippleAtPoint(fxLayer, defenderLeaderPos, 235f, 0.50f, 3f, ColElectric, 0.96f));
            coroutineHost.StartCoroutine(SpawnCrystalBurstAtPoint(fxLayer, defenderLeaderPos, 24, 105f, 0.38f, addMat));
            coroutineHost.StartCoroutine(SpawnRisingAetherMotes(fxLayer, defenderLeaderPos, 18, 90f, addMat));
        }

        // =========================================================================
        // GROUP 6: ArcaneMultiVolley (#450 Arcane Bolt, #458 Arcane Cleave, #461 Starfall Volley, #462 Divine Power Burst)
        //   - #450 Arcane Bolt: 3 crisp targeted lightning bolts from card -> each struck enemy/Commander
        //   - #458 Arcane Cleave: Primary lightning strike -> forks into 2 Chain Lightning arcs hitting adjacent enemies!
        //   - #461 Starfall Volley: 6 sleek GPU shooting-star comets (ArcaneStarfallCometUI) raining diagonally from sky!
        //   - #462 Divine Power Burst: 4 towering vertical sky lightning pillars striking down onto hit targets!
        // =========================================================================
        public static IEnumerator AnimateArcaneMultiVolley(
            MonoBehaviour coroutineHost,
            Transform fxLayer,
            Vector3 originPos,
            Vector3 primaryTargetPos,
            List<Vector3> targetPositions,
            int spellCardId)
        {
            if (coroutineHost == null || fxLayer == null) yield break;
            EnsureAssetsLoaded();
            Material addMat = CardStatusParticleVFX.GetAdditiveUIMaterial();

            List<Vector3> pts = (targetPositions != null && targetPositions.Count > 0)
                ? targetPositions
                : new List<Vector3> { primaryTargetPos };

            if (spellCardId == 458)
            {
                // #458 Arcane Cleave: Heavy central lightning bolt -> Chain Lightning forks to left & right neighbors!
                coroutineHost.StartCoroutine(SpawnArcaneLightningBolt(
                    fxLayer, originPos, primaryTargetPos, 185f, 0.42f, 1.45f, ColElectric, addMat));
                yield return new WaitForSecondsRealtime(0.06f);
                coroutineHost.StartCoroutine(SpawnEchoRippleAtPoint(fxLayer, primaryTargetPos, 215f, 0.46f, 2f, ColFrost, 0.94f));
                coroutineHost.StartCoroutine(SpawnCrystalBurstAtPoint(fxLayer, primaryTargetPos, 22, 95f, 0.36f, addMat));

                // Fork chain-lightning bolts straight OUT of primaryTargetPos to adjacent neighbors!
                for (int i = 0; i < pts.Count; i++)
                {
                    if (Vector3.Distance(pts[i], primaryTargetPos) < 15f) continue;
                    coroutineHost.StartCoroutine(SpawnArcaneLightningBolt(
                        fxLayer, primaryTargetPos, pts[i], 145f, 0.36f, 1.15f, ColFrost, addMat));
                    coroutineHost.StartCoroutine(SpawnCrystalBurstAtPoint(fxLayer, pts[i], 16, 76f, 0.34f, addMat));
                    coroutineHost.StartCoroutine(SpawnEchoRippleAtPoint(fxLayer, pts[i], 170f, 0.40f, 2f, ColElectric, 0.88f));
                }
                yield break;
            }

            if (spellCardId == 461)
            {
                // #461 Starfall Volley: 6 sleek GPU shooting-star comets raining diagonally from the sky!
                int count = Mathf.Clamp(pts.Count, 4, 6);
                for (int i = 0; i < count; i++)
                {
                    Vector3 landPos = pts[i % pts.Count];
                    coroutineHost.StartCoroutine(SpawnStarfallComet(coroutineHost, fxLayer, landPos, 0.24f, 1.05f, addMat));
                    if (i < count - 1) yield return new WaitForSecondsRealtime(0.055f);
                }
                yield break;
            }

            if (spellCardId == 462)
            {
                // #462 Divine Power Burst: 4 towering vertical sky lightning pillars slamming straight down from above!
                int count = Mathf.Clamp(pts.Count, 3, 4);
                for (int i = 0; i < count; i++)
                {
                    Vector3 landPos = pts[i % pts.Count];
                    Vector3 skyStart = landPos + new Vector3(UnityEngine.Random.Range(-28f, 28f), 420f, 0f);
                    Color tint = (i % 2 == 0) ? ColElectric : ColFrost;
                    coroutineHost.StartCoroutine(SpawnArcaneLightningBolt(
                        fxLayer, skyStart, landPos, 175f, 0.38f, 1.38f, tint, addMat));
                    coroutineHost.StartCoroutine(SpawnEchoRippleAtPoint(fxLayer, landPos, 210f, 0.46f, 2f, ColFrost, 0.92f));
                    coroutineHost.StartCoroutine(SpawnCrystalBurstAtPoint(fxLayer, landPos, 20, 92f, 0.36f, addMat));
                    if (i < count - 1) yield return new WaitForSecondsRealtime(0.07f);
                }
                yield break;
            }

            // #450 Arcane Bolt: 3 crisp staggered electric bolts firing from card -> exact targets!
            int boltCount = Mathf.Clamp(pts.Count, 3, 3);
            for (int i = 0; i < boltCount; i++)
            {
                Vector3 dst = pts[i % pts.Count];
                Color tint = (i % 2 == 0) ? ColElectric : ColFrost;
                coroutineHost.StartCoroutine(SpawnArcaneLightningBolt(
                    fxLayer, originPos, dst, 155f, 0.34f, 1.12f, tint, addMat));
                coroutineHost.StartCoroutine(SpawnCrystalBurstAtPoint(fxLayer, dst, 16, 78f, 0.32f, addMat));
                coroutineHost.StartCoroutine(SpawnEchoRippleAtPoint(fxLayer, dst, 165f, 0.38f, 2f, tint, 0.86f));
                if (i < boltCount - 1) yield return new WaitForSecondsRealtime(0.075f);
            }
        }

        /// <summary>
        /// Drops a sleek GPU frost-silver & sky-blue shooting star diagonally from the sky onto landPos,
        /// exploding on impact with a crisp starlight burst & subtle echo ripple.
        /// </summary>
        public static IEnumerator SpawnStarfallComet(
            MonoBehaviour host, Transform layer, Vector3 landPos, float fallDur, float scale, Material addMat)
        {
            if (layer == null) yield break;
            EnsureAssetsLoaded();

            Vector3 localLand = layer.InverseTransformPoint(landPos);
            Vector3 localSky  = localLand + new Vector3(UnityEngine.Random.Range(-210f, -120f), 410f, 0f);
            Vector2 dir       = new Vector2(localLand.x - localSky.x, localLand.y - localSky.y);
            float ang         = Mathf.Atan2(dir.y, dir.x) * Mathf.Rad2Deg;

            var obj = new GameObject("ArcaneStarfallComet");
            obj.transform.SetParent(layer, false);
            var rt = obj.AddComponent<RectTransform>();
            rt.anchorMin = new Vector2(0.5f, 0.5f);
            rt.anchorMax = new Vector2(0.5f, 0.5f);
            rt.sizeDelta = new Vector2(210f * scale, 64f * scale);
            rt.localPosition = localSky;
            rt.localRotation = Quaternion.Euler(0f, 0f, ang);
            rt.localScale = Vector3.one;

            Material mat = s_arcaneStarfallCometShader != null ? new Material(s_arcaneStarfallCometShader) : null;
            if (mat != null) mat.SetFloat("_Seed", UnityEngine.Random.Range(0.5f, 47.0f));

            var img = obj.AddComponent<RawImage>();
            if (mat != null) img.material = mat;
            else { img.texture = s_bloomTex; img.material = addMat; }
            img.color = Color.white;
            img.raycastTarget = false;

            float t = 0f;
            float sparkAcc = 0f;
            while (t < fallDur)
            {
                if (obj == null) { SafeDestroyMat(mat); yield break; }
                float dt = Time.unscaledDeltaTime;
                t += dt;
                sparkAcc += dt;
                float p = Mathf.Clamp01(t / fallDur);
                float ease = p * p * (1.7f - 0.7f * p);
                Vector3 curLocal = Vector3.Lerp(localSky, localLand, ease);
                rt.localPosition = curLocal;
                img.color = new Color(1f, 1f, 1f, Mathf.Clamp01(p / 0.14f));

                if (sparkAcc >= 0.022f && s_sparkTex != null && host != null)
                {
                    sparkAcc = 0f;
                    Vector3 curWorld = layer.TransformPoint(curLocal);
                    host.StartCoroutine(SpawnIonizedSpark(layer, curWorld, addMat, UnityEngine.Random.Range(4.5f, 9.0f)));
                }
                yield return null;
            }

            if (obj != null) UnityEngine.Object.Destroy(obj);
            SafeDestroyMat(mat);

            // Crisp astral starlight impact burst + delicate echo ripple on target!
            if (host != null)
            {
                host.StartCoroutine(SpawnCrystalBurstAtPoint(layer, landPos, 18, 86f * scale, 0.34f, addMat));
                host.StartCoroutine(SpawnEchoRippleAtPoint(layer, landPos, 175f * scale, 0.40f, 2f, ColFrost, 0.90f));
            }
        }

        // =========================================================================
        // GROUP 7: ArcaneRowTempest (#445 Chain Spark, #470 Infinite Starstorm, #464 Arcane Tempest, #468 Spellbook Nova, #466 Grand Polymorph)
        // =========================================================================
        public static IEnumerator AnimateArcaneRowTempest(
            MonoBehaviour coroutineHost,
            Transform fxLayer,
            Vector3 originPos,
            Vector3 rowMidPos,
            float rowWidth,
            Vector3 defenderLeaderPos,
            Vector3 casterHandPos,
            List<Vector3> hitPositions,
            int spellCardId,
            int spellsCastThisTurn,
            int killedCount)
        {
            if (coroutineHost == null || fxLayer == null) yield break;
            EnsureAssetsLoaded();
            Material addMat = CardStatusParticleVFX.GetAdditiveUIMaterial();

            List<Vector3> pts = (hitPositions != null && hitPositions.Count > 0)
                ? hitPositions
                : new List<Vector3> { rowMidPos };

            // --- #445 Chain Spark: Jumping Chain Lightning hopping slot -> slot across the enemy row! ---
            if (spellCardId == 445)
            {
                pts.Sort((a, b) => a.x.CompareTo(b.x));
                Vector3 prev = originPos;
                for (int i = 0; i < pts.Count; i++)
                {
                    Color tint = (i % 2 == 0) ? ColElectric : ColFrost;
                    coroutineHost.StartCoroutine(SpawnArcaneLightningBolt(
                        fxLayer, prev, pts[i], 140f, 0.32f, 1.05f, tint, addMat));
                    coroutineHost.StartCoroutine(SpawnCrystalBurstAtPoint(fxLayer, pts[i], 14, 68f, 0.30f, addMat));
                    prev = pts[i];
                    if (i < pts.Count - 1) yield return new WaitForSecondsRealtime(0.045f);
                }
                yield break;
            }

            // --- #470 Infinite Starstorm: Synchronized shooting-star rain across every enemy in the row! ---
            if (spellCardId == 470)
            {
                int waves = spellsCastThisTurn >= 3 ? 2 : 1;
                for (int w = 0; w < waves; w++)
                {
                    for (int i = 0; i < pts.Count; i++)
                    {
                        coroutineHost.StartCoroutine(SpawnStarfallComet(
                            coroutineHost, fxLayer, pts[i], 0.23f, 0.96f + w * 0.12f, addMat));
                        if (i < pts.Count - 1) yield return new WaitForSecondsRealtime(0.04f);
                    }
                    if (w < waves - 1) yield return new WaitForSecondsRealtime(0.09f);
                }
                yield break;
            }

            // --- #466 Grand Polymorph: Twin-Current Rotating Misty Metamorphosis Vortex tightly wrapping EVERY polymorphed card! ---
            if (spellCardId == 466)
            {
                // 1) Twin delicate gossamer currents launch from the spell card straight into EVERY card being polymorphed!
                for (int i = 0; i < pts.Count; i++)
                {
                    coroutineHost.StartCoroutine(SpawnCurvedLightningConduit(
                        coroutineHost, fxLayer, originPos, pts[i],
                        62f, 42f, 0.24f, 0.13f, ColElectric, addMat));
                    coroutineHost.StartCoroutine(SpawnCurvedLightningConduit(
                        coroutineHost, fxLayer, originPos, pts[i],
                        -58f, 40f, 0.26f, 0.12f, ColFrost, addMat));
                }

                yield return new WaitForSecondsRealtime(0.14f);

                // 2) On EVERY polymorphed card: compact, rich rotating twin-current misty vortex + orbiting stardust!
                for (int i = 0; i < pts.Count; i++)
                {
                    coroutineHost.StartCoroutine(SpawnPolymorphVortexOnCard(fxLayer, pts[i], new Vector2(210f, 245f), 0.78f, ColElectric));
                    coroutineHost.StartCoroutine(SpawnEchoRippleAtPoint(fxLayer, pts[i], 195f, 0.62f, 2f, ColFrost, 0.82f));
                    coroutineHost.StartCoroutine(SpawnRisingAetherMotes(fxLayer, pts[i], 18, 82f, addMat));
                    if (i < pts.Count - 1) yield return new WaitForSecondsRealtime(0.035f);
                }
                yield break;
            }

            // --- #464 Arcane Tempest & #468 Spellbook Nova (T7 Apex!): Wide Tempest Sweep + Vertical Sky Bolts ---
            bool isApexNova = (spellCardId == 468);
            float sweepW = Mathf.Max(960f, rowWidth + 220f);

            coroutineHost.StartCoroutine(SpawnHarmonyWaveOverHand(
                fxLayer, rowMidPos, new Vector2(sweepW, isApexNova ? 290f : 245f), 0.52f, 1f, ColElectric, 0.98f));

            if (isApexNova)
            {
                // #468 Spellbook Nova: Grand dual-layer frost-silver shockwave + direct Commander lightning straight from under the card!
                coroutineHost.StartCoroutine(SpawnEchoRippleAtPoint(fxLayer, originPos, 320f, 0.60f, 3f, ColFrost, 0.95f));
                coroutineHost.StartCoroutine(SpawnArcaneLightningBolt(
                    fxLayer, originPos, defenderLeaderPos, 195f, 0.44f, 1.65f, ColElectric, addMat));
                coroutineHost.StartCoroutine(SpawnArcaneLightningBolt(
                    fxLayer, originPos, defenderLeaderPos, 210f, 0.40f, 1.35f, ColFrost, addMat));
                coroutineHost.StartCoroutine(SpawnEchoRippleAtPoint(fxLayer, defenderLeaderPos, 255f, 0.54f, 3f, ColFrost, 0.96f));
                coroutineHost.StartCoroutine(SpawnCrystalBurstAtPoint(fxLayer, defenderLeaderPos, 26, 110f, 0.40f, addMat));
            }

            yield return new WaitForSecondsRealtime(0.06f);
            for (int i = 0; i < pts.Count; i++)
            {
                Vector3 skyTop = pts[i] + new Vector3(UnityEngine.Random.Range(-22f, 22f), 430f, 0f);
                Color tint = (i % 2 == 0) ? ColElectric : ColFrost;
                coroutineHost.StartCoroutine(SpawnArcaneLightningBolt(
                    fxLayer, skyTop, pts[i], isApexNova ? 190f : 165f, 0.40f, isApexNova ? 1.55f : 1.32f, tint, addMat));
                coroutineHost.StartCoroutine(SpawnEchoRippleAtPoint(fxLayer, pts[i], isApexNova ? 225f : 195f, 0.46f, 2f, ColFrost, 0.92f));
                coroutineHost.StartCoroutine(SpawnCrystalBurstAtPoint(fxLayer, pts[i], isApexNova ? 24 : 18, 95f, 0.38f, addMat));
                if (i < pts.Count - 1) yield return new WaitForSecondsRealtime(0.04f);
            }

            // #464 Arcane Tempest: If any enemy monster was killed, trigger silky crystal snowfall over caster's Hand Bar!
            if (spellCardId == 464 && killedCount > 0)
            {
                yield return new WaitForSecondsRealtime(0.10f);
                int flakes = Mathf.Clamp(30 + killedCount * 22, 42, 96);
                coroutineHost.StartCoroutine(SpawnCrystalSnowfallOverHand(
                    fxLayer, casterHandPos, shardCount: flakes, barSpanX: 740f, fallHeight: 245f, fallDur: 0.44f, rising: false, addMat));
            }
        }

        /// <summary>
        /// Compact, card-hugging GPU Twin-Current Rotating Misty Polymorph Vortex for #466 Grand Polymorph.
        /// </summary>
        private static IEnumerator SpawnPolymorphVortexOnCard(
            Transform layer, Vector3 worldPos, Vector2 size, float dur, Color tint)
        {
            if (layer == null) yield break;
            EnsureAssetsLoaded();

            Vector3 localPos = layer.InverseTransformPoint(worldPos);
            var obj = new GameObject("ArcanePolymorphVortex");
            obj.transform.SetParent(layer, false);
            var rt = obj.AddComponent<RectTransform>();
            rt.anchorMin = new Vector2(0.5f, 0.5f);
            rt.anchorMax = new Vector2(0.5f, 0.5f);
            rt.sizeDelta = size;
            rt.localPosition = new Vector3(localPos.x, localPos.y, 0f);
            rt.localScale = Vector3.one;

            Material mat = s_arcanePolymorphVortexShader != null ? new Material(s_arcanePolymorphVortexShader) : null;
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

        // =========================================================================
        // GROUP 8: ArcaneAllySurge (#449 Mana Recycler)
        // Ultra-fine gossamer threads from card -> allied monster + misty echo ripple + transparent additive rim glow + rising motes!
        // =========================================================================
        public static IEnumerator AnimateArcaneAllySurge(
            MonoBehaviour coroutineHost,
            Transform fxLayer,
            Vector3 originPos,
            Vector3 allyPos,
            int spellsCastThisTurn)
        {
            if (coroutineHost == null || fxLayer == null) yield break;
            EnsureAssetsLoaded();
            Material addMat = CardStatusParticleVFX.GetAdditiveUIMaterial();

            // 1. Two delicate gossamer starlight threads arcing smoothly from card -> allied monster
            coroutineHost.StartCoroutine(SpawnCurvedLightningConduit(
                coroutineHost, fxLayer, originPos, allyPos,
                58f, 46f, 0.24f, 0.13f, ColElectric, addMat));
            coroutineHost.StartCoroutine(SpawnCurvedLightningConduit(
                coroutineHost, fxLayer, originPos, allyPos,
                -48f, 42f, 0.26f, 0.12f, ColFrost, addMat));

            yield return new WaitForSecondsRealtime(0.16f);

            // 2. Ethereal misty Echo Ripple + transparent additive sky-blue rim glow hugging the ally card + rising motes!
            float sc = Mathf.Clamp(1.0f + Mathf.Max(0, spellsCastThisTurn - 1) * 0.08f, 1.0f, 1.24f);
            coroutineHost.StartCoroutine(SpawnEchoRippleAtPoint(fxLayer, allyPos, 235f * sc, 0.56f, 3f, ColElectric, 0.94f));
            coroutineHost.StartCoroutine(SpawnRisingAetherMotes(fxLayer, allyPos, 22, 92f * sc, addMat));

            if (s_rimGlowTex != null)
            {
                Vector3 localAlly = fxLayer.InverseTransformPoint(allyPos);
                var rimObj = new GameObject("ArcaneAllyRimAura");
                rimObj.transform.SetParent(fxLayer, false);
                var rt = rimObj.AddComponent<RectTransform>();
                rt.anchorMin = new Vector2(0.5f, 0.5f);
                rt.anchorMax = new Vector2(0.5f, 0.5f);
                rt.sizeDelta = new Vector2(170f * sc, 218f * sc);
                rt.localPosition = new Vector3(localAlly.x, localAlly.y, 0f);
                rt.localScale = Vector3.one;

                var img = rimObj.AddComponent<RawImage>();
                img.texture = s_rimGlowTex;
                img.material = addMat;
                img.color = new Color(ColElectric.r, ColElectric.g, ColElectric.b, 0f);
                img.raycastTarget = false;

                float dur = 0.52f;
                float t = 0f;
                while (t < dur)
                {
                    if (rimObj == null) yield break;
                    t += Time.unscaledDeltaTime;
                    float p = Mathf.Clamp01(t / dur);
                    float env = Mathf.Sin(p * Mathf.PI);
                    rt.localScale = Vector3.one * Mathf.Lerp(0.94f, 1.08f, EaseOutCubic(p));
                    img.color = new Color(ColElectric.r, ColElectric.g, ColElectric.b, env * 0.90f);
                    yield return null;
                }
                if (rimObj != null) UnityEngine.Object.Destroy(rimObj);
            }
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
