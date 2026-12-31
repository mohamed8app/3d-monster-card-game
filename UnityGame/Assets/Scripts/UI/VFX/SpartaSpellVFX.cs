using System;
using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;
using MonsterCardGame.UI.VFX;

namespace MonsterCardGame.UI
{
    /// <summary>
    /// Original Real-Time GPU Spell VFX Suite for the Sparta Playstyle (#201-#230 — Control, Siege & Frost-Steel).
    /// Visual Identity: Forged Steel Blue (#3A78B8) + Cold Silver (#D6E4F0)
    /// with ZERO purple/violet and ZERO repetition of Pyro/Arcane/Alpha signatures.
    /// </summary>
    public static class SpartaSpellVFX
    {
        public enum SpartaSpellArchetype
        {
            None = 0,
            ManaSiege,          // Group 1: #205, #214, #215, #217, #221, #226
            HandDeckSiege,      // Group 2: #209, #210, #222, #225, #230
            SingleControl,      // Group 3: #202, #203, #204, #207, #220, #228
            FrostLaneLock,      // Group 4: #201, #206, #212, #216
            BoardSilencePurge,  // Group 5: #208, #218, #223
            ForcedRecall,       // Group 6: #211, #224
            RelicShatter        // Group 7: #213, #219, #227, #229
        }

        private static Shader s_spartaCardClampShader;
        private static Shader s_spartaVaultLockShader;
        private static Shader s_spartaSteelLanceShader;
        private static Shader s_spartaIronGateShader;
        private static Shader s_spartaShackleSealShader;
        private static Shader s_spartaWinterPrisonShader;
        private static Shader s_spartaFrostSpikeShader;
        private static Shader s_spartaShockwaveSweepShader;
        private static Shader s_spartaRelicBreakerShader;
        private static Texture2D s_sparkTex;
        private static Texture2D s_bloomTex;

        // Refined Dark-Fantasy Sparta Palette: Smoked Iron + Glacial Slate + Moon Platinum (ZERO neon cyan, ZERO purple)
        private static readonly Color ColSteelDeep  = new Color(0.14f, 0.21f, 0.30f, 1f);
        private static readonly Color ColSteelBlue  = new Color(0.42f, 0.54f, 0.68f, 1f);
        private static readonly Color ColFrostIce   = new Color(0.76f, 0.84f, 0.92f, 1f);
        private static readonly Color ColColdSilver = new Color(0.95f, 0.97f, 1.00f, 1f);
        private static readonly Color ColBloodOath  = new Color(0.86f, 0.22f, 0.20f, 1f); // Only for #213 Betrayal self-HP sacrifice pulse

        private static void EnsureAssetsLoaded()
        {
            if (s_spartaCardClampShader == null)
                s_spartaCardClampShader = Resources.Load<Shader>("Shaders/CardSpartaClampUI") ?? Shader.Find("UI/CardSpartaClamp");
            if (s_spartaVaultLockShader == null)
                s_spartaVaultLockShader = Resources.Load<Shader>("Shaders/SpartaVaultLockUI") ?? Shader.Find("UI/SpartaVaultLock");
            if (s_spartaSteelLanceShader == null)
                s_spartaSteelLanceShader = Resources.Load<Shader>("Shaders/SpartaSteelLanceUI") ?? Shader.Find("UI/SpartaSteelLance");
            if (s_spartaIronGateShader == null)
                s_spartaIronGateShader = Resources.Load<Shader>("Shaders/SpartaIronGateUI") ?? Shader.Find("UI/SpartaIronGate");
            if (s_spartaShackleSealShader == null)
                s_spartaShackleSealShader = Resources.Load<Shader>("Shaders/SpartaShackleSealUI") ?? Shader.Find("UI/SpartaShackleSeal");
            if (s_spartaWinterPrisonShader == null)
                s_spartaWinterPrisonShader = Resources.Load<Shader>("Shaders/SpartaWinterPrisonUI") ?? Shader.Find("UI/SpartaWinterPrison");
            if (s_spartaFrostSpikeShader == null)
                s_spartaFrostSpikeShader = Resources.Load<Shader>("Shaders/SpartaFrostSpikeUI") ?? Shader.Find("UI/SpartaFrostSpike");
            if (s_spartaShockwaveSweepShader == null)
                s_spartaShockwaveSweepShader = Resources.Load<Shader>("Shaders/SpartaShockwaveSweepUI") ?? Shader.Find("UI/SpartaShockwaveSweep");
            if (s_spartaRelicBreakerShader == null)
                s_spartaRelicBreakerShader = Resources.Load<Shader>("Shaders/SpartaRelicBreakerUI") ?? Shader.Find("UI/SpartaRelicBreaker");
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
        /// Phase 1 + Phase 2 — Sparta Card Flight to Center + Forged-Steel Bilateral Clamp & Frost Shatter.
        /// Fires onLaunchEffect sharply right as the steel jaws slam shut at the center seam (~66%).
        /// </summary>
        public static IEnumerator AnimateSpartaCardActivation(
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

            var rootObj = new GameObject("SpartaCardActivationRoot");
            rootObj.transform.SetParent(layer, false);
            var rootRt = rootObj.AddComponent<RectTransform>();
            rootRt.anchorMin = new Vector2(0.5f, 0.5f);
            rootRt.anchorMax = new Vector2(0.5f, 0.5f);
            rootRt.pivot = new Vector2(0.5f, 0.5f);
            Vector2 cardSize = new Vector2(142f, 200f);
            rootRt.sizeDelta = cardSize;
            rootObj.transform.position = startPos;
            rootObj.transform.localScale = Vector3.one * 0.74f;

            Material clampMat = null;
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
                if (s_spartaCardClampShader != null)
                {
                    clampMat = new Material(s_spartaCardClampShader);
                    clampMat.SetFloat("_ClampProgress", 0f);
                    clampMat.SetFloat("_SeamFlash", 0f);
                    clampMat.SetFloat("_Seed", UnityEngine.Random.Range(0.5f, 41.0f));
                    foreach (var img in spellCardVisual.GetComponentsInChildren<Image>(true))
                        if (img != null) img.material = clampMat;
                    foreach (var rimg in spellCardVisual.GetComponentsInChildren<RawImage>(true))
                        if (rimg != null) rimg.material = clampMat;
                }
                spellCardVisual.GetComponentsInChildren<Text>(true, cardTexts);
            }

            // STEP 1: Crisp flight to center
            float flyDur = casterIsHuman ? 0.19f : 0.25f;
            float baseScale = casterIsHuman ? 1.06f : 1.12f;
            float t = 0f;
            while (t < flyDur)
            {
                if (rootObj == null) { SafeDestroyMat(clampMat); onComplete?.Invoke(); yield break; }
                t += Time.unscaledDeltaTime;
                float p = Mathf.Clamp01(t / flyDur);
                rootObj.transform.position = Vector3.Lerp(startPos, centerPos, EaseOutCubic(p));
                rootObj.transform.localScale = Vector3.one * Mathf.Lerp(0.74f, baseScale, EaseOutBack(p));
                yield return null;
            }
            if (rootObj == null) { SafeDestroyMat(clampMat); onComplete?.Invoke(); yield break; }
            rootObj.transform.position = centerPos;
            rootObj.transform.localScale = Vector3.one * baseScale;

            float readBeat = casterIsHuman ? 0.06f : 0.30f;
            if (readBeat > 0f) yield return new WaitForSecondsRealtime(readBeat);
            if (rootObj == null) { SafeDestroyMat(clampMat); onComplete?.Invoke(); yield break; }

            // STEP 2: Forged-Steel Clamp Shut + Vertical Spark Spray
            Vector3[] cardWorldCorners = new Vector3[4];
            Canvas parentCanvas = rootObj.GetComponentInParent<Canvas>();
            Camera uiCam = (parentCanvas != null && parentCanvas.renderMode != RenderMode.ScreenSpaceOverlay)
                ? parentCanvas.worldCamera : null;

            float clampDur = 0.44f;
            t = 0f;
            bool launched = false;
            bool sparksSpawned = false;
            while (t < clampDur)
            {
                if (rootObj == null) { SafeDestroyMat(clampMat); onComplete?.Invoke(); yield break; }
                t += Time.unscaledDeltaTime;
                float p = Mathf.Clamp01(t / clampDur);

                // Mechanical slam curve: rapid close into center seam, crisp micro-recoil
                float clampProg = Mathf.Pow(p, 0.78f);
                float seamFlash = Mathf.Exp(-Mathf.Pow((p - 0.62f) / 0.14f, 2f));

                if (clampMat != null)
                {
                    rootRt.GetWorldCorners(cardWorldCorners);
                    float minX = 1f, minY = 1f, maxX = 0f, maxY = 0f;
                    for (int ci = 0; ci < 4; ci++)
                    {
                        Vector2 sp = RectTransformUtility.WorldToScreenPoint(uiCam, cardWorldCorners[ci]);
                        float sx = sp.x / Mathf.Max(1f, Screen.width);
                        float sy = sp.y / Mathf.Max(1f, Screen.height);
                        if (sx < minX) minX = sx; if (sy < minY) minY = sy;
                        if (sx > maxX) maxX = sx; if (sy > maxY) maxY = sy;
                    }
                    clampMat.SetVector("_CardScreenUV", new Vector4(minX, minY, maxX, maxY));
                    clampMat.SetFloat("_ClampProgress", clampProg);
                    clampMat.SetFloat("_SeamFlash", seamFlash);
                }

                // Subtle horizontal compression feel as jaws clamp shut
                float squeezeX = Mathf.Lerp(1.0f, 0.88f, Mathf.Clamp01(p * 1.4f));
                float stretchY = Mathf.Lerp(1.0f, 1.05f, seamFlash);
                rootObj.transform.localScale = new Vector3(baseScale * squeezeX, baseScale * stretchY, 1f);

                // Fade card texts cleanly before jaws reach center
                float textAlpha = 1f - Mathf.Clamp01((p - 0.15f) / 0.38f);
                for (int ti = 0; ti < cardTexts.Count; ti++)
                {
                    if (cardTexts[ti] != null)
                    {
                        Color tc = cardTexts[ti].color;
                        tc.a = textAlpha;
                        cardTexts[ti].color = tc;
                    }
                }

                if (!sparksSpawned && p >= 0.56f)
                {
                    sparksSpawned = true;
                    if (coroutineHost != null)
                        coroutineHost.StartCoroutine(SpawnForgedSparkBurst(layer, centerPos, 18, 95f, 0.44f, addMat));
                }

                if (!launched && p >= 0.64f)
                {
                    launched = true;
                    onLaunchEffect?.Invoke();
                }

                yield return null;
            }

            if (!launched) onLaunchEffect?.Invoke();
            SafeDestroyMat(clampMat);
            if (rootObj != null) UnityEngine.Object.Destroy(rootObj);
            onComplete?.Invoke();
        }

        /// <summary>
        /// Group #1: SpartaManaSiege (#205, #214, #215, #217, #221, #226)
        /// Interlocking Forged-Steel Vault Lock on opponent's Mana/Aether chamber,
        /// plus forged-steel siphon shard (#215), frost javelin (#217), or flaying steel chain (#221).
        /// </summary>
        public static IEnumerator AnimateSpartaManaSiege(
            MonoBehaviour coroutineHost,
            Transform fxLayer,
            Vector3 defenderManaPos,
            Vector3 defenderAetherPos,
            Vector3 casterManaPos,
            Vector3 defenderCommanderPos,
            int spellId,
            int tier)
        {
            if (coroutineHost == null || fxLayer == null) yield break;
            EnsureAssetsLoaded();
            Material addMat = CardStatusParticleVFX.GetAdditiveUIMaterial();

            float tierNorm = Mathf.Clamp01((tier - 1f) / 5f);
            bool isPermanentAether = (spellId == 214 || spellId == 226);
            bool isDualLock = (spellId == 226);
            bool isPowerSiphon = (spellId == 215);
            bool isTacticalHush = (spellId == 217);
            bool isChainFlay = (spellId == 221);

            Vector3 primaryLockPos = isPermanentAether ? defenderAetherPos : defenderManaPos;
            float primarySize = Mathf.Lerp(210f, 290f, tierNorm);
            float primaryDur = Mathf.Lerp(1.08f, 1.38f, tierNorm);

            // 1. Primary Glacial Iron Implosion & Organic Rime Crystallization on opponent's Mana/Aether chamber
            coroutineHost.StartCoroutine(SpawnVaultLock(
                fxLayer,
                primaryLockPos,
                primarySize,
                primaryDur,
                tierNorm,
                crackedCore: isPermanentAether ? 1f : 0f));

            // 2. Delicate drifting platinum frost-ash motes right on the freeze crystallization beat (0.28s)
            coroutineHost.StartCoroutine(DelayedSparkBurst(fxLayer, primaryLockPos, 0.28f, isDualLock ? 22 : 14, isDualLock ? 105f : 80f, addMat));

            // 3. #226 Mana Wither (T5): Also envelops Turn Mana in a secondary swirling frost veil if separate from Aether Gem
            if (isDualLock && Vector3.Distance(defenderManaPos, defenderAetherPos) > 12f)
            {
                coroutineHost.StartCoroutine(DelayedVaultLock(
                    coroutineHost,
                    fxLayer,
                    defenderManaPos,
                    0.14f,
                    220f,
                    1.18f,
                    0.85f,
                    0f,
                    addMat));
            }

            // 4. #215 Power Siphon Rift: Silky dark-edged platinum frost-smoke current flows into caster's Mana!
            if (isPowerSiphon)
            {
                yield return new WaitForSecondsRealtime(0.22f);
                coroutineHost.StartCoroutine(SpawnSteelLance(
                    fxLayer,
                    defenderManaPos,
                    casterManaPos,
                    mode: 0f,
                    width: 84f,
                    curveBow: 0.14f,
                    duration: 0.56f));

                yield return new WaitForSecondsRealtime(0.34f);
                coroutineHost.StartCoroutine(SpawnForgedSparkBurst(fxLayer, casterManaPos, 16, 76f, 0.52f, addMat));
                coroutineHost.StartCoroutine(SpawnSteelImpactRing(fxLayer, casterManaPos, 135f, 0.48f, addMat));
            }
            // 5. #217 Tactical Hush: Sweeping glacial wind-slash rockets from frozen Mana -> Enemy Commander Portrait!
            else if (isTacticalHush)
            {
                yield return new WaitForSecondsRealtime(0.20f);
                coroutineHost.StartCoroutine(SpawnSteelLance(
                    fxLayer,
                    defenderManaPos,
                    defenderCommanderPos,
                    mode: 1f,
                    width: 96f,
                    curveBow: -0.08f,
                    duration: 0.52f));

                yield return new WaitForSecondsRealtime(0.30f);
                coroutineHost.StartCoroutine(SpawnVaultLock(
                    fxLayer,
                    defenderCommanderPos,
                    195f,
                    0.88f,
                    0.55f,
                    crackedCore: 0f));
                coroutineHost.StartCoroutine(SpawnForgedSparkBurst(fxLayer, defenderCommanderPos, 18, 92f, 0.54f, addMat));
            }
            // 6. #221 Chain Flay: Twin braided smoked-iron & platinum mist ribbons coil from Mana -> Enemy Commander Portrait!
            else if (isChainFlay)
            {
                yield return new WaitForSecondsRealtime(0.16f);
                coroutineHost.StartCoroutine(SpawnSteelLance(
                    fxLayer,
                    defenderManaPos,
                    defenderCommanderPos,
                    mode: 2f,
                    width: 92f,
                    curveBow: 0.16f,
                    duration: 1.05f));

                yield return new WaitForSecondsRealtime(0.38f);
                coroutineHost.StartCoroutine(SpawnVaultLock(
                    fxLayer,
                    defenderCommanderPos,
                    215f,
                    0.96f,
                    0.75f,
                    crackedCore: 0f));
                coroutineHost.StartCoroutine(SpawnForgedSparkBurst(fxLayer, defenderCommanderPos, 20, 98f, 0.56f, addMat));
            }
        }

        /// <summary>
        /// Group #2: SpartaHandDeckSiege (#209, #210, #222, #225, #230)
        /// Forged-Steel Portcullis slamming over opponent's Hand Bar or Draw Deck,
        /// hand-strip grapple to Graveyard (#209), dual Aether+Hand crush (#225), and hand-to-commander javelin volley (#230).
        /// </summary>
        public static IEnumerator AnimateSpartaHandDeckSiege(
            MonoBehaviour coroutineHost,
            Transform fxLayer,
            Vector3 defenderHandPos,
            Vector3 defenderDeckPos,
            Vector3 defenderGraveyardPos,
            Vector3 defenderAetherPos,
            Vector3 defenderCommanderPos,
            bool casterIsHuman,
            int spellId)
        {
            if (coroutineHost == null || fxLayer == null) yield break;
            EnsureAssetsLoaded();
            Material addMat = CardStatusParticleVFX.GetAdditiveUIMaterial();
            bool flipForBottomHand = !casterIsHuman; // When Enemy casts onto Human's bottom hand bar, rise cleanly from bottom

            if (spellId == 209) // Hand Strip: Rip a card from opponent's hand to their graveyard
            {
                coroutineHost.StartCoroutine(SpawnIronGate(fxLayer, defenderHandPos, 320f, 140f, 6f, flipForBottomHand, 0.68f));
                coroutineHost.StartCoroutine(DelayedSparkBurst(fxLayer, defenderHandPos, 0.16f, 14, 80f, addMat));
                yield return new WaitForSecondsRealtime(0.18f);

                coroutineHost.StartCoroutine(SpawnSteelLance(
                    fxLayer,
                    defenderHandPos,
                    defenderGraveyardPos,
                    mode: 2f,
                    width: 68f,
                    curveBow: casterIsHuman ? -0.15f : 0.15f,
                    duration: 0.64f));

                coroutineHost.StartCoroutine(SpawnFlyingFrostCardShard(
                    fxLayer,
                    defenderHandPos,
                    defenderGraveyardPos,
                    casterIsHuman ? -45f : 45f,
                    0.46f,
                    addMat));

                yield return new WaitForSecondsRealtime(0.44f);
                coroutineHost.StartCoroutine(SpawnForgedSparkBurst(fxLayer, defenderGraveyardPos, 18, 92f, 0.44f, addMat));
                coroutineHost.StartCoroutine(SpawnSteelImpactRing(fxLayer, defenderGraveyardPos, 145f, 0.44f, addMat));
            }
            else if (spellId == 210) // Glacial Lock: Freeze & bolt the opponent's Draw Deck
            {
                coroutineHost.StartCoroutine(SpawnIronGate(fxLayer, defenderDeckPos, 195f, 195f, 5f, flipForBottomHand, 1.05f));
                coroutineHost.StartCoroutine(DelayedVaultLock(coroutineHost, fxLayer, defenderDeckPos, 0.14f, 180f, 0.96f, 0.65f, 0f, addMat));
                coroutineHost.StartCoroutine(DelayedSparkBurst(fxLayer, defenderDeckPos, 0.22f, 20, 95f, addMat));
            }
            else if (spellId == 222) // Supply Blockade: Wide forged-steel portcullis across entire opponent Hand Bar
            {
                coroutineHost.StartCoroutine(SpawnIronGate(fxLayer, defenderHandPos, 660f, 175f, 11f, flipForBottomHand, 1.15f));
                coroutineHost.StartCoroutine(DelayedSparkBurst(fxLayer, defenderHandPos + new Vector3(-180f, 0f, 0f), 0.22f, 12, 85f, addMat));
                coroutineHost.StartCoroutine(DelayedSparkBurst(fxLayer, defenderHandPos, 0.24f, 16, 95f, addMat));
                coroutineHost.StartCoroutine(DelayedSparkBurst(fxLayer, defenderHandPos + new Vector3(180f, 0f, 0f), 0.26f, 12, 85f, addMat));
            }
            else if (spellId == 225) // Crushing Balance: Simultaneous Aether crack + Hand Portcullis slam
            {
                coroutineHost.StartCoroutine(SpawnVaultLock(fxLayer, defenderAetherPos, 235f, 1.18f, 0.92f, crackedCore: 1f));
                coroutineHost.StartCoroutine(DelayedSparkBurst(fxLayer, defenderAetherPos, 0.24f, 22, 105f, addMat));
                coroutineHost.StartCoroutine(SpawnIronGate(fxLayer, defenderHandPos, 620f, 170f, 10f, flipForBottomHand, 1.12f));
                coroutineHost.StartCoroutine(DelayedSparkBurst(fxLayer, defenderHandPos, 0.24f, 20, 105f, addMat));
            }
            else if (spellId == 230) // Spartan Lockdown: Hand siege flash -> 5-javelin steel volley into Commander!
            {
                coroutineHost.StartCoroutine(SpawnIronGate(fxLayer, defenderHandPos, 560f, 150f, 9f, flipForBottomHand, 0.78f));
                yield return new WaitForSecondsRealtime(0.16f);

                float[] offsetsX = new float[] { -190f, -95f, 0f, 95f, 190f };
                for (int vi = 0; vi < offsetsX.Length; vi++)
                {
                    Vector3 origin = defenderHandPos + new Vector3(offsetsX[vi], 0f, 0f);
                    float bow = (vi - 2) * 0.05f;
                    coroutineHost.StartCoroutine(SpawnSteelLance(
                        fxLayer,
                        origin,
                        defenderCommanderPos,
                        mode: 1f,
                        width: 74f,
                        curveBow: bow,
                        duration: 0.38f));
                    coroutineHost.StartCoroutine(DelayedSparkBurst(fxLayer, defenderCommanderPos, 0.24f, 10, 88f, addMat));
                    if (vi == 2)
                        coroutineHost.StartCoroutine(DelayedImpactRing(fxLayer, defenderCommanderPos, 0.24f, 175f, 0.48f, addMat));
                    yield return new WaitForSecondsRealtime(0.06f);
                }
            }
        }

        /// <summary>
        /// Group #3: SpartaSingleControl (#202, #203, #204, #207, #220, #228)
        /// Cross-shackle iron seal (#202/#204/#207/#228), centrifugal dispel purge (#203),
        /// and bespoke crystalline stasis prism (#220 Winter Prison).
        /// </summary>
        public static IEnumerator AnimateSpartaSingleControl(
            MonoBehaviour coroutineHost,
            Transform fxLayer,
            Vector3 targetPos,
            int spellId,
            int tier)
        {
            if (coroutineHost == null || fxLayer == null) yield break;
            EnsureAssetsLoaded();
            Material addMat = CardStatusParticleVFX.GetAdditiveUIMaterial();
            float tierNorm = Mathf.Clamp01((tier - 1f) / 4f);

            if (spellId == 220) // Winter Prison: Bespoke Crystalline Ice-Steel Stasis Monolith Cage!
            {
                coroutineHost.StartCoroutine(SpawnWinterPrison(fxLayer, targetPos, 205f, 255f, 1.18f));
                coroutineHost.StartCoroutine(DelayedSparkBurst(fxLayer, targetPos, 0.26f, 22, 105f, addMat));
                coroutineHost.StartCoroutine(DelayedImpactRing(fxLayer, targetPos, 0.26f, 185f, 0.48f, addMat));
            }
            else if (spellId == 203) // Dispel Surge: Centrifugal silver-blue buff-shatter purge!
            {
                coroutineHost.StartCoroutine(SpawnShackleSeal(fxLayer, targetPos, 235f, mode: 1f, duration: 0.88f));
                coroutineHost.StartCoroutine(DelayedSparkBurst(fxLayer, targetPos, 0.14f, 20, 115f, addMat));
            }
            else // #202 Minor Gag, #204 Whisper of Dread, #207 Nullify, #228 Absolute Zero
            {
                float sz = Mathf.Lerp(195f, 230f, tierNorm);
                float dur = Mathf.Lerp(0.92f, 1.10f, tierNorm);
                coroutineHost.StartCoroutine(SpawnShackleSeal(fxLayer, targetPos, sz, mode: 0f, duration: dur));
                coroutineHost.StartCoroutine(DelayedSparkBurst(fxLayer, targetPos, 0.25f, 18, 92f, addMat));

                // 2-round locks (#207 Nullify & #228 Absolute Zero) add a crisp inner steel vault lock!
                if (spellId == 207 || spellId == 228)
                {
                    coroutineHost.StartCoroutine(DelayedVaultLock(coroutineHost, fxLayer, targetPos, 0.12f, 165f, 0.92f, 0.65f, 0f, addMat));
                }
            }
        }

        /// <summary>
        /// Group #4: SpartaFrostLaneLock (#201, #206, #212, #216)
        /// Vertical Forged-Steel & Glacial Crystal Obelisk plunging into board slot(s) with radiating frost cracks.
        /// </summary>
        public static IEnumerator AnimateSpartaFrostLaneLock(
            MonoBehaviour coroutineHost,
            Transform fxLayer,
            List<Vector3> targetSlotPositions,
            int spellId)
        {
            if (coroutineHost == null || fxLayer == null || targetSlotPositions == null || targetSlotPositions.Count == 0) yield break;
            EnsureAssetsLoaded();
            Material addMat = CardStatusParticleVFX.GetAdditiveUIMaterial();

            bool isFlankPair = (spellId == 212); // Spartan Hook (Slots 1 & 6)
            for (int i = 0; i < targetSlotPositions.Count; i++)
            {
                Vector3 pos = targetSlotPositions[i];
                float w = isFlankPair ? 225f : 205f;
                float h = isFlankPair ? 295f : 265f;
                coroutineHost.StartCoroutine(SpawnFrostSpike(fxLayer, pos, w, h, flipY: false, duration: 1.08f));
                coroutineHost.StartCoroutine(DelayedSparkBurst(fxLayer, pos + new Vector3(0f, -20f, 0f), 0.20f, 20, 98f, addMat));
                coroutineHost.StartCoroutine(DelayedImpactRing(fxLayer, pos + new Vector3(0f, -20f, 0f), 0.20f, 165f, 0.44f, addMat));

                if (isFlankPair && i == 0 && targetSlotPositions.Count > 1)
                    yield return new WaitForSecondsRealtime(0.08f);
            }
        }

        /// <summary>
        /// Group #5: SpartaBoardSilencePurge (#208, #218, #223)
        /// Full-row Forged-Steel & Glacial Shockwave Sweep (vertically symmetric when Enemy casts)
        /// + per-monster seal/purge reactions on every occupied enemy slot.
        /// </summary>
        public static IEnumerator AnimateSpartaBoardSilencePurge(
            MonoBehaviour coroutineHost,
            Transform fxLayer,
            Vector3 defRowMid,
            float defRowWidth,
            List<Vector3> occupiedEnemySlots,
            bool casterIsHuman,
            int spellId)
        {
            if (coroutineHost == null || fxLayer == null) yield break;
            EnsureAssetsLoaded();
            Material addMat = CardStatusParticleVFX.GetAdditiveUIMaterial();

            float sweepMode = (spellId == 208) ? 0f : (spellId == 218 ? 1f : 2f);
            float sweepDur = (spellId == 223) ? 1.18f : 1.02f;
            coroutineHost.StartCoroutine(SpawnShockwaveSweep(
                fxLayer,
                defRowMid,
                Mathf.Max(780f, defRowWidth),
                245f,
                sweepMode,
                flipY: !casterIsHuman,
                duration: sweepDur));

            if (occupiedEnemySlots != null && occupiedEnemySlots.Count > 0)
            {
                yield return new WaitForSecondsRealtime(0.16f);
                for (int i = 0; i < occupiedEnemySlots.Count; i++)
                {
                    Vector3 pos = occupiedEnemySlots[i];
                    if (spellId == 218) // Hubris Backlash: buff-strip shatter on every monster
                    {
                        coroutineHost.StartCoroutine(SpawnShackleSeal(fxLayer, pos, 185f, mode: 1f, duration: 0.78f));
                        coroutineHost.StartCoroutine(SpawnForgedSparkBurst(fxLayer, pos, 14, 92f, 0.40f, addMat));
                    }
                    else if (spellId == 223) // Absolute Silence: crisp steel silence lock on every monster
                    {
                        coroutineHost.StartCoroutine(SpawnShackleSeal(fxLayer, pos, 180f, mode: 0f, duration: 0.90f));
                        coroutineHost.StartCoroutine(DelayedSparkBurst(fxLayer, pos, 0.22f, 12, 80f, addMat));
                    }
                    else // #208 Earth Chains: ground iron spark burst
                    {
                        coroutineHost.StartCoroutine(SpawnForgedSparkBurst(fxLayer, pos, 12, 82f, 0.42f, addMat));
                        coroutineHost.StartCoroutine(SpawnSteelImpactRing(fxLayer, pos, 130f, 0.40f, addMat));
                    }
                }
            }
        }

        /// <summary>
        /// Group #6: SpartaForcedRecall (#211 Forced Recall, #224 Titan Banish Bounce)
        /// Interlocking forged-steel grapple tether latches onto target monster(s) and yanks
        /// the live held-card visual cleanly into the opponent's Hand Bar!
        /// </summary>
        public static IEnumerator AnimateSpartaForcedRecall(
            MonoBehaviour coroutineHost,
            Transform fxLayer,
            List<(Vector3 startPos, GameObject heldVisual)> recallTargets,
            Vector3 defenderHandPos,
            bool casterIsHuman,
            Action<GameObject> onVisualDone = null)
        {
            if (coroutineHost == null || fxLayer == null || recallTargets == null || recallTargets.Count == 0) yield break;
            EnsureAssetsLoaded();
            Material addMat = CardStatusParticleVFX.GetAdditiveUIMaterial();

            for (int i = 0; i < recallTargets.Count; i++)
            {
                var item = recallTargets[i];
                coroutineHost.StartCoroutine(AnimateSingleGrappleRecall(
                    coroutineHost,
                    fxLayer,
                    item.startPos,
                    defenderHandPos,
                    item.heldVisual,
                    casterIsHuman,
                    (i % 2 == 0) ? 1f : -1f,
                    addMat,
                    onVisualDone));

                if (i + 1 < recallTargets.Count)
                    yield return new WaitForSecondsRealtime(0.12f);
            }
        }

        private static IEnumerator AnimateSingleGrappleRecall(
            MonoBehaviour host,
            Transform layer,
            Vector3 startWorld,
            Vector3 handWorld,
            GameObject heldVisual,
            bool casterIsHuman,
            float arcSide,
            Material addMat,
            Action<GameObject> onVisualDone)
        {
            // 1. Grapple chain shoots from opponent's hand side onto the monster + steel latch flash
            host.StartCoroutine(SpawnSteelLance(
                layer,
                handWorld,
                startWorld,
                mode: 2f,
                width: 72f,
                curveBow: 0.12f * arcSide,
                duration: 0.56f));
            host.StartCoroutine(SpawnShackleSeal(layer, startWorld, 185f, mode: 0f, duration: 0.52f));
            host.StartCoroutine(DelayedSparkBurst(layer, startWorld, 0.16f, 16, 86f, addMat));

            yield return new WaitForSecondsRealtime(0.20f);

            // 2. Yank the monster visual smoothly along a taut forged-steel wake directly into defenderHandPos!
            Vector3 localStart = layer.InverseTransformPoint(startWorld);
            Vector3 localEnd   = layer.InverseTransformPoint(handWorld);
            Vector3 midCtrl    = (localStart + localEnd) * 0.5f + new Vector3(arcSide * 65f, casterIsHuman ? 35f : -35f, 0f);

            // Live frost-steel glow aura locked 1:1 to the moving card
            var auraObj = new GameObject("SpartaRecallAura");
            auraObj.transform.SetParent(layer, false);
            var auraRt = auraObj.AddComponent<RectTransform>();
            auraRt.anchorMin = new Vector2(0.5f, 0.5f);
            auraRt.anchorMax = new Vector2(0.5f, 0.5f);
            auraRt.pivot = new Vector2(0.5f, 0.5f);
            auraRt.sizeDelta = new Vector2(185f, 235f);
            auraRt.localPosition = localStart;
            var auraImg = auraObj.AddComponent<RawImage>();
            auraImg.raycastTarget = false;
            auraImg.texture = s_bloomTex != null ? s_bloomTex : Texture2D.whiteTexture;
            if (addMat != null) auraImg.material = addMat;
            auraImg.color = new Color(ColSteelBlue.r, ColSteelBlue.g, ColSteelBlue.b, 0.85f);

            RectTransform cardRt = heldVisual != null ? heldVisual.GetComponent<RectTransform>() : null;
            if (heldVisual != null)
            {
                heldVisual.transform.SetParent(layer, false);
                if (cardRt != null) cardRt.localPosition = localStart;
            }

            float flightDur = 0.44f;
            float t = 0f;
            while (t < flightDur)
            {
                t += Time.unscaledDeltaTime;
                float p = Mathf.Clamp01(t / flightDur);
                float ease = p * p * (3f - 2f * p);
                float inv = 1f - ease;
                Vector3 pos = inv * inv * localStart + 2f * inv * ease * midCtrl + ease * ease * localEnd;

                if (auraRt != null)
                {
                    auraRt.localPosition = pos;
                    auraRt.localScale = Vector3.one * Mathf.Lerp(1.05f, 0.45f, ease);
                    Color ac = Color.Lerp(ColColdSilver, ColSteelBlue, ease);
                    ac.a = (1f - ease * 0.75f) * 0.88f;
                    auraImg.color = ac;
                }
                if (heldVisual != null)
                {
                    if (cardRt != null) cardRt.localPosition = pos;
                    else heldVisual.transform.localPosition = pos;
                    heldVisual.transform.localScale = Vector3.one * Mathf.Lerp(0.95f, 0.42f, ease);
                    heldVisual.transform.localRotation = Quaternion.Euler(0f, 0f, Mathf.Lerp(0f, arcSide * 14f, ease));
                }
                yield return null;
            }

            if (auraObj != null) UnityEngine.Object.Destroy(auraObj);
            if (heldVisual != null)
            {
                onVisualDone?.Invoke(heldVisual);
                UnityEngine.Object.Destroy(heldVisual);
            }

            host.StartCoroutine(SpawnForgedSparkBurst(layer, handWorld, 16, 85f, 0.38f, addMat));
            host.StartCoroutine(SpawnSteelImpactRing(layer, handWorld, 145f, 0.38f, addMat));
        }

        /// <summary>
        /// Group #7: SpartaRelicShatter (#213 Betrayal, #219 Stand Alone, #227 Oblivion, #229 Exorcism)
        /// Monumental Spartan Relic-Breaker Spear & Banishment Fissure on opponent's Covenant / Leader slots.
        /// </summary>
        public static IEnumerator AnimateSpartaRelicShatter(
            MonoBehaviour coroutineHost,
            Transform fxLayer,
            Vector3 defenderCovenantPos,
            Vector3 defenderLeaderCardPos,
            Vector3 defenderCommanderPos,
            Vector3 casterCommanderPos,
            int spellId)
        {
            if (coroutineHost == null || fxLayer == null) yield break;
            EnsureAssetsLoaded();
            Material addMat = CardStatusParticleVFX.GetAdditiveUIMaterial();

            if (spellId == 213) // Betrayal: Self-HP sacrifice flash on caster Commander -> Relic-Breaker shatters enemy Covenant
            {
                coroutineHost.StartCoroutine(SpawnBloodOathPulse(fxLayer, casterCommanderPos, 170f, 0.46f, addMat));
                yield return new WaitForSecondsRealtime(0.14f);

                coroutineHost.StartCoroutine(SpawnRelicBreaker(fxLayer, defenderCovenantPos, 245f, 305f, isExorcism: 0f, duration: 1.08f));
                coroutineHost.StartCoroutine(DelayedSparkBurst(fxLayer, defenderCovenantPos, 0.24f, 24, 112f, addMat));
                coroutineHost.StartCoroutine(DelayedImpactRing(fxLayer, defenderCovenantPos, 0.24f, 195f, 0.48f, addMat));
            }
            else if (spellId == 219) // Stand Alone: Dual Mute Lock on BOTH Leader Card & Covenant + Steel Binding Chain!
            {
                coroutineHost.StartCoroutine(SpawnSteelLance(
                    fxLayer,
                    defenderLeaderCardPos,
                    defenderCovenantPos,
                    mode: 2f,
                    width: 68f,
                    curveBow: 0.14f,
                    duration: 1.02f));
                coroutineHost.StartCoroutine(SpawnVaultLock(fxLayer, defenderLeaderCardPos, 200f, 1.12f, 0.85f, crackedCore: 0f));
                coroutineHost.StartCoroutine(SpawnVaultLock(fxLayer, defenderCovenantPos, 200f, 1.12f, 0.85f, crackedCore: 0f));
                coroutineHost.StartCoroutine(DelayedSparkBurst(fxLayer, defenderLeaderCardPos, 0.24f, 18, 95f, addMat));
                coroutineHost.StartCoroutine(DelayedSparkBurst(fxLayer, defenderCovenantPos, 0.24f, 18, 95f, addMat));
            }
            else if (spellId == 227) // Oblivion (T6): Massive clean Relic-Breaker Spear obliterating enemy Covenant
            {
                coroutineHost.StartCoroutine(SpawnRelicBreaker(fxLayer, defenderCovenantPos, 280f, 345f, isExorcism: 0f, duration: 1.18f));
                coroutineHost.StartCoroutine(DelayedSparkBurst(fxLayer, defenderCovenantPos, 0.24f, 28, 125f, addMat));
                coroutineHost.StartCoroutine(DelayedImpactRing(fxLayer, defenderCovenantPos, 0.24f, 225f, 0.54f, addMat));
            }
            else if (spellId == 229) // Exorcism (T7): Grand Banishment Spear & Silver-Blue Fissure swallowing enemy Leader!
            {
                coroutineHost.StartCoroutine(SpawnRelicBreaker(fxLayer, defenderLeaderCardPos, 315f, 385f, isExorcism: 1f, duration: 1.32f));
                coroutineHost.StartCoroutine(DelayedSparkBurst(fxLayer, defenderLeaderCardPos, 0.24f, 32, 138f, addMat));
                coroutineHost.StartCoroutine(DelayedImpactRing(fxLayer, defenderLeaderCardPos, 0.24f, 250f, 0.58f, addMat));
                if (Vector3.Distance(defenderLeaderCardPos, defenderCommanderPos) > 15f)
                    coroutineHost.StartCoroutine(DelayedImpactRing(fxLayer, defenderCommanderPos, 0.30f, 180f, 0.50f, addMat));
            }
        }

        private static IEnumerator SpawnIronGate(
            Transform layer,
            Vector3 worldPos,
            float width,
            float height,
            float barCount,
            bool flipY,
            float duration)
        {
            if (layer == null || s_spartaIronGateShader == null) yield break;

            var obj = new GameObject("SpartaIronGate");
            obj.transform.SetParent(layer, false);
            var rt = obj.AddComponent<RectTransform>();
            rt.anchorMin = new Vector2(0.5f, 0.5f);
            rt.anchorMax = new Vector2(0.5f, 0.5f);
            rt.pivot = new Vector2(0.5f, 0.5f);
            rt.sizeDelta = new Vector2(width, height);
            rt.localPosition = layer.InverseTransformPoint(worldPos);

            var raw = obj.AddComponent<RawImage>();
            raw.raycastTarget = false;
            raw.texture = Texture2D.whiteTexture;
            raw.color = Color.white;

            Material mat = new Material(s_spartaIronGateShader);
            mat.SetFloat("_Progress", 0f);
            mat.SetFloat("_BarCount", barCount);
            mat.SetFloat("_FlipY", flipY ? 1f : 0f);
            mat.SetFloat("_Seed", UnityEngine.Random.Range(0.5f, 37.0f));
            raw.material = mat;

            float t = 0f;
            while (t < duration)
            {
                if (obj == null) { SafeDestroyMat(mat); yield break; }
                t += Time.unscaledDeltaTime;
                mat.SetFloat("_Progress", Mathf.Clamp01(t / duration));
                yield return null;
            }

            SafeDestroyMat(mat);
            if (obj != null) UnityEngine.Object.Destroy(obj);
        }

        private static IEnumerator SpawnShackleSeal(
            Transform layer,
            Vector3 worldPos,
            float size,
            float mode,
            float duration)
        {
            if (layer == null || s_spartaShackleSealShader == null) yield break;

            var obj = new GameObject("SpartaShackleSeal");
            obj.transform.SetParent(layer, false);
            var rt = obj.AddComponent<RectTransform>();
            rt.anchorMin = new Vector2(0.5f, 0.5f);
            rt.anchorMax = new Vector2(0.5f, 0.5f);
            rt.pivot = new Vector2(0.5f, 0.5f);
            rt.sizeDelta = new Vector2(size, size);
            rt.localPosition = layer.InverseTransformPoint(worldPos);

            var raw = obj.AddComponent<RawImage>();
            raw.raycastTarget = false;
            raw.texture = Texture2D.whiteTexture;
            raw.color = Color.white;

            Material mat = new Material(s_spartaShackleSealShader);
            mat.SetFloat("_Progress", 0f);
            mat.SetFloat("_Mode", mode);
            mat.SetFloat("_Seed", UnityEngine.Random.Range(0.5f, 37.0f));
            raw.material = mat;

            float t = 0f;
            while (t < duration)
            {
                if (obj == null) { SafeDestroyMat(mat); yield break; }
                t += Time.unscaledDeltaTime;
                mat.SetFloat("_Progress", Mathf.Clamp01(t / duration));
                yield return null;
            }

            SafeDestroyMat(mat);
            if (obj != null) UnityEngine.Object.Destroy(obj);
        }

        private static IEnumerator SpawnWinterPrison(
            Transform layer,
            Vector3 worldPos,
            float width,
            float height,
            float duration)
        {
            if (layer == null || s_spartaWinterPrisonShader == null) yield break;

            var obj = new GameObject("SpartaWinterPrison");
            obj.transform.SetParent(layer, false);
            var rt = obj.AddComponent<RectTransform>();
            rt.anchorMin = new Vector2(0.5f, 0.5f);
            rt.anchorMax = new Vector2(0.5f, 0.5f);
            rt.pivot = new Vector2(0.5f, 0.5f);
            rt.sizeDelta = new Vector2(width, height);
            rt.localPosition = layer.InverseTransformPoint(worldPos);

            var raw = obj.AddComponent<RawImage>();
            raw.raycastTarget = false;
            raw.texture = Texture2D.whiteTexture;
            raw.color = Color.white;

            Material mat = new Material(s_spartaWinterPrisonShader);
            mat.SetFloat("_Progress", 0f);
            mat.SetFloat("_Seed", UnityEngine.Random.Range(0.5f, 37.0f));
            raw.material = mat;

            float t = 0f;
            while (t < duration)
            {
                if (obj == null) { SafeDestroyMat(mat); yield break; }
                t += Time.unscaledDeltaTime;
                mat.SetFloat("_Progress", Mathf.Clamp01(t / duration));
                yield return null;
            }

            SafeDestroyMat(mat);
            if (obj != null) UnityEngine.Object.Destroy(obj);
        }

        private static IEnumerator SpawnFrostSpike(
            Transform layer,
            Vector3 worldPos,
            float width,
            float height,
            bool flipY,
            float duration)
        {
            if (layer == null || s_spartaFrostSpikeShader == null) yield break;

            var obj = new GameObject("SpartaFrostSpike");
            obj.transform.SetParent(layer, false);
            var rt = obj.AddComponent<RectTransform>();
            rt.anchorMin = new Vector2(0.5f, 0.5f);
            rt.anchorMax = new Vector2(0.5f, 0.5f);
            rt.pivot = new Vector2(0.5f, 0.5f);
            rt.sizeDelta = new Vector2(width, height);
            rt.localPosition = layer.InverseTransformPoint(worldPos) + new Vector3(0f, 18f, 0f);

            var raw = obj.AddComponent<RawImage>();
            raw.raycastTarget = false;
            raw.texture = Texture2D.whiteTexture;
            raw.color = Color.white;

            Material mat = new Material(s_spartaFrostSpikeShader);
            mat.SetFloat("_Progress", 0f);
            mat.SetFloat("_FlipY", flipY ? 1f : 0f);
            mat.SetFloat("_Seed", UnityEngine.Random.Range(0.5f, 37.0f));
            raw.material = mat;

            float t = 0f;
            while (t < duration)
            {
                if (obj == null) { SafeDestroyMat(mat); yield break; }
                t += Time.unscaledDeltaTime;
                mat.SetFloat("_Progress", Mathf.Clamp01(t / duration));
                yield return null;
            }

            SafeDestroyMat(mat);
            if (obj != null) UnityEngine.Object.Destroy(obj);
        }

        private static IEnumerator SpawnShockwaveSweep(
            Transform layer,
            Vector3 worldPos,
            float width,
            float height,
            float mode,
            bool flipY,
            float duration)
        {
            if (layer == null || s_spartaShockwaveSweepShader == null) yield break;

            var obj = new GameObject("SpartaShockwaveSweep");
            obj.transform.SetParent(layer, false);
            var rt = obj.AddComponent<RectTransform>();
            rt.anchorMin = new Vector2(0.5f, 0.5f);
            rt.anchorMax = new Vector2(0.5f, 0.5f);
            rt.pivot = new Vector2(0.5f, 0.5f);
            rt.sizeDelta = new Vector2(width, height);
            rt.localPosition = layer.InverseTransformPoint(worldPos);

            var raw = obj.AddComponent<RawImage>();
            raw.raycastTarget = false;
            raw.texture = Texture2D.whiteTexture;
            raw.color = Color.white;

            Material mat = new Material(s_spartaShockwaveSweepShader);
            mat.SetFloat("_Progress", 0f);
            mat.SetFloat("_Mode", mode);
            mat.SetFloat("_FlipY", flipY ? 1f : 0f);
            mat.SetFloat("_Seed", UnityEngine.Random.Range(0.5f, 37.0f));
            raw.material = mat;

            float t = 0f;
            while (t < duration)
            {
                if (obj == null) { SafeDestroyMat(mat); yield break; }
                t += Time.unscaledDeltaTime;
                mat.SetFloat("_Progress", Mathf.Clamp01(t / duration));
                yield return null;
            }

            SafeDestroyMat(mat);
            if (obj != null) UnityEngine.Object.Destroy(obj);
        }

        private static IEnumerator SpawnRelicBreaker(
            Transform layer,
            Vector3 worldPos,
            float width,
            float height,
            float isExorcism,
            float duration)
        {
            if (layer == null || s_spartaRelicBreakerShader == null) yield break;

            var obj = new GameObject("SpartaRelicBreaker");
            obj.transform.SetParent(layer, false);
            var rt = obj.AddComponent<RectTransform>();
            rt.anchorMin = new Vector2(0.5f, 0.5f);
            rt.anchorMax = new Vector2(0.5f, 0.5f);
            rt.pivot = new Vector2(0.5f, 0.5f);
            rt.sizeDelta = new Vector2(width, height);
            rt.localPosition = layer.InverseTransformPoint(worldPos) + new Vector3(0f, 16f, 0f);

            var raw = obj.AddComponent<RawImage>();
            raw.raycastTarget = false;
            raw.texture = Texture2D.whiteTexture;
            raw.color = Color.white;

            Material mat = new Material(s_spartaRelicBreakerShader);
            mat.SetFloat("_Progress", 0f);
            mat.SetFloat("_IsExorcism", isExorcism);
            mat.SetFloat("_Seed", UnityEngine.Random.Range(0.5f, 37.0f));
            raw.material = mat;

            float t = 0f;
            while (t < duration)
            {
                if (obj == null) { SafeDestroyMat(mat); yield break; }
                t += Time.unscaledDeltaTime;
                mat.SetFloat("_Progress", Mathf.Clamp01(t / duration));
                yield return null;
            }

            SafeDestroyMat(mat);
            if (obj != null) UnityEngine.Object.Destroy(obj);
        }

        private static IEnumerator SpawnFlyingFrostCardShard(
            Transform layer,
            Vector3 startWorld,
            Vector3 endWorld,
            float arcY,
            float duration,
            Material addMat)
        {
            if (layer == null) yield break;
            Vector3 localStart = layer.InverseTransformPoint(startWorld);
            Vector3 localEnd   = layer.InverseTransformPoint(endWorld);
            Vector3 midCtrl    = (localStart + localEnd) * 0.5f + new Vector3(0f, arcY, 0f);

            var obj = new GameObject("SpartaStrippedCardShard");
            obj.transform.SetParent(layer, false);
            var rt = obj.AddComponent<RectTransform>();
            rt.anchorMin = new Vector2(0.5f, 0.5f);
            rt.anchorMax = new Vector2(0.5f, 0.5f);
            rt.pivot = new Vector2(0.5f, 0.5f);
            rt.sizeDelta = new Vector2(64f, 88f);
            rt.localPosition = localStart;

            var img = obj.AddComponent<RawImage>();
            img.raycastTarget = false;
            img.texture = s_bloomTex != null ? s_bloomTex : Texture2D.whiteTexture;
            if (addMat != null) img.material = addMat;

            float t = 0f;
            while (t < duration)
            {
                if (obj == null) yield break;
                t += Time.unscaledDeltaTime;
                float p = Mathf.Clamp01(t / duration);
                float inv = 1f - p;
                rt.localPosition = inv * inv * localStart + 2f * inv * p * midCtrl + p * p * localEnd;
                rt.localRotation = Quaternion.Euler(0f, 0f, Mathf.Lerp(0f, 220f, p));
                rt.localScale = Vector3.one * Mathf.Lerp(1.0f, 0.42f, p);
                Color c = Color.Lerp(ColColdSilver, ColSteelBlue, p);
                c.a = (1f - p * 0.35f) * 0.92f;
                img.color = c;
                yield return null;
            }

            if (obj != null) UnityEngine.Object.Destroy(obj);
        }

        private static IEnumerator SpawnBloodOathPulse(Transform layer, Vector3 worldPos, float maxSize, float duration, Material addMat)
        {
            if (layer == null || s_bloomTex == null) yield break;
            var obj = new GameObject("SpartaBetrayalPulse");
            obj.transform.SetParent(layer, false);
            var rt = obj.AddComponent<RectTransform>();
            rt.anchorMin = new Vector2(0.5f, 0.5f);
            rt.anchorMax = new Vector2(0.5f, 0.5f);
            rt.pivot = new Vector2(0.5f, 0.5f);
            rt.sizeDelta = new Vector2(maxSize, maxSize);
            rt.localPosition = layer.InverseTransformPoint(worldPos);

            var raw = obj.AddComponent<RawImage>();
            raw.raycastTarget = false;
            raw.texture = s_bloomTex;
            if (addMat != null) raw.material = addMat;

            float t = 0f;
            while (t < duration)
            {
                if (obj == null) yield break;
                t += Time.unscaledDeltaTime;
                float p = Mathf.Clamp01(t / duration);
                rt.localScale = Vector3.one * Mathf.Lerp(0.35f, 1.18f, EaseOutCubic(p));
                Color c = Color.Lerp(ColBloodOath, ColSteelBlue, p * 0.65f);
                c.a = (1f - p) * (1f - p) * 0.92f;
                raw.color = c;
                yield return null;
            }

            if (obj != null) UnityEngine.Object.Destroy(obj);
        }

        private static IEnumerator DelayedImpactRing(Transform layer, Vector3 worldPos, float delay, float maxSize, float duration, Material addMat)
        {
            if (delay > 0f) yield return new WaitForSecondsRealtime(delay);
            if (layer == null) yield break;
            yield return SpawnSteelImpactRing(layer, worldPos, maxSize, duration, addMat);
        }

        private static IEnumerator DelayedVaultLock(
            MonoBehaviour host,
            Transform layer,
            Vector3 worldPos,
            float delay,
            float size,
            float dur,
            float tierNorm,
            float crackedCore,
            Material addMat)
        {
            if (delay > 0f) yield return new WaitForSecondsRealtime(delay);
            if (host == null || layer == null) yield break;
            host.StartCoroutine(SpawnVaultLock(layer, worldPos, size, dur, tierNorm, crackedCore));
            host.StartCoroutine(DelayedSparkBurst(layer, worldPos, 0.24f, 14, 80f, addMat));
        }

        private static IEnumerator DelayedSparkBurst(Transform layer, Vector3 worldPos, float delay, int count, float radius, Material addMat)
        {
            if (delay > 0f) yield return new WaitForSecondsRealtime(delay);
            if (layer == null) yield break;
            yield return SpawnForgedSparkBurst(layer, worldPos, count, radius, 0.44f, addMat);
        }

        private static IEnumerator SpawnVaultLock(
            Transform layer,
            Vector3 worldPos,
            float size,
            float duration,
            float tierNorm,
            float crackedCore)
        {
            if (layer == null || s_spartaVaultLockShader == null) yield break;

            var obj = new GameObject("SpartaVaultLock");
            obj.transform.SetParent(layer, false);
            var rt = obj.AddComponent<RectTransform>();
            rt.anchorMin = new Vector2(0.5f, 0.5f);
            rt.anchorMax = new Vector2(0.5f, 0.5f);
            rt.pivot = new Vector2(0.5f, 0.5f);
            rt.sizeDelta = new Vector2(size, size);
            rt.localPosition = layer.InverseTransformPoint(worldPos);

            var raw = obj.AddComponent<RawImage>();
            raw.raycastTarget = false;
            raw.texture = Texture2D.whiteTexture;
            raw.color = Color.white;

            Material mat = new Material(s_spartaVaultLockShader);
            mat.SetFloat("_Progress", 0f);
            mat.SetFloat("_TierScale", tierNorm);
            mat.SetFloat("_CrackedCore", crackedCore);
            mat.SetFloat("_Seed", UnityEngine.Random.Range(0.5f, 37.0f));
            raw.material = mat;

            float t = 0f;
            while (t < duration)
            {
                if (obj == null) { SafeDestroyMat(mat); yield break; }
                t += Time.unscaledDeltaTime;
                float p = Mathf.Clamp01(t / duration);
                mat.SetFloat("_Progress", p);
                yield return null;
            }

            SafeDestroyMat(mat);
            if (obj != null) UnityEngine.Object.Destroy(obj);
        }

        /// <summary>
        /// CanvasScaler-safe Local-Space Forged Steel Lance / Shard / Flaying Chain.
        /// Always computes distance & angle via layer.InverseTransformPoint so it never clips or shrinks.
        /// </summary>
        private static IEnumerator SpawnSteelLance(
            Transform layer,
            Vector3 startWorld,
            Vector3 endWorld,
            float mode,
            float width,
            float curveBow,
            float duration)
        {
            if (layer == null || s_spartaSteelLanceShader == null) yield break;

            Vector3 localStart = layer.InverseTransformPoint(startWorld);
            Vector3 localEnd   = layer.InverseTransformPoint(endWorld);
            Vector3 delta = localEnd - localStart;
            float localDist = Mathf.Max(40f, delta.magnitude);
            float angleDeg = Mathf.Atan2(delta.y, delta.x) * Mathf.Rad2Deg;

            var obj = new GameObject("SpartaSteelLance");
            obj.transform.SetParent(layer, false);
            var rt = obj.AddComponent<RectTransform>();
            rt.anchorMin = new Vector2(0.5f, 0.5f);
            rt.anchorMax = new Vector2(0.5f, 0.5f);
            rt.pivot = new Vector2(0.5f, 0.5f);
            rt.sizeDelta = new Vector2(localDist, width);
            rt.localPosition = (localStart + localEnd) * 0.5f;
            rt.localRotation = Quaternion.Euler(0f, 0f, angleDeg);

            var raw = obj.AddComponent<RawImage>();
            raw.raycastTarget = false;
            raw.texture = Texture2D.whiteTexture;
            raw.color = Color.white;

            Material mat = new Material(s_spartaSteelLanceShader);
            mat.SetFloat("_Progress", 0f);
            mat.SetFloat("_Mode", mode);
            mat.SetFloat("_CurveBow", curveBow);
            mat.SetFloat("_Seed", UnityEngine.Random.Range(0.5f, 37.0f));
            raw.material = mat;

            float t = 0f;
            while (t < duration)
            {
                if (obj == null) { SafeDestroyMat(mat); yield break; }
                t += Time.unscaledDeltaTime;
                mat.SetFloat("_Progress", Mathf.Clamp01(t / duration));
                yield return null;
            }

            SafeDestroyMat(mat);
            if (obj != null) UnityEngine.Object.Destroy(obj);
        }

        private static IEnumerator SpawnSteelImpactRing(Transform layer, Vector3 worldPos, float maxSize, float duration, Material addMat)
        {
            if (layer == null || s_bloomTex == null) yield break;

            var obj = new GameObject("SpartaSteelImpact");
            obj.transform.SetParent(layer, false);
            var rt = obj.AddComponent<RectTransform>();
            rt.anchorMin = new Vector2(0.5f, 0.5f);
            rt.anchorMax = new Vector2(0.5f, 0.5f);
            rt.pivot = new Vector2(0.5f, 0.5f);
            rt.sizeDelta = new Vector2(maxSize, maxSize);
            rt.localPosition = layer.InverseTransformPoint(worldPos);

            var raw = obj.AddComponent<RawImage>();
            raw.raycastTarget = false;
            raw.texture = s_bloomTex;
            if (addMat != null) raw.material = addMat;

            float t = 0f;
            while (t < duration)
            {
                if (obj == null) yield break;
                t += Time.unscaledDeltaTime;
                float p = Mathf.Clamp01(t / duration);
                float scale = Mathf.Lerp(0.28f, 1.15f, EaseOutCubic(p));
                rt.localScale = Vector3.one * scale;
                Color c = Color.Lerp(ColColdSilver, ColSteelBlue, p);
                c.a = (1f - p) * (1f - p) * 0.92f;
                raw.color = c;
                yield return null;
            }

            if (obj != null) UnityEngine.Object.Destroy(obj);
        }

        private static IEnumerator SpawnForgedSparkBurst(
            Transform layer,
            Vector3 worldPos,
            int count,
            float spreadRadius,
            float duration,
            Material addMat)
        {
            if (layer == null || s_sparkTex == null) yield break;

            Vector3 localCenter = layer.InverseTransformPoint(worldPos);
            var sparks = new List<(RectTransform rt, RawImage img, Vector2 vel, float baseSize, float rot, bool isSilver)>(count);

            for (int i = 0; i < count; i++)
            {
                var go = new GameObject("SpartaSpark");
                go.transform.SetParent(layer, false);
                var rt = go.AddComponent<RectTransform>();
                rt.anchorMin = new Vector2(0.5f, 0.5f);
                rt.anchorMax = new Vector2(0.5f, 0.5f);
                rt.pivot = new Vector2(0.5f, 0.5f);
                rt.localPosition = localCenter;

                float ang = (i / (float)count) * Mathf.PI * 2f + UnityEngine.Random.Range(-0.22f, 0.22f);
                float spd = spreadRadius * UnityEngine.Random.Range(0.55f, 1.35f) / Mathf.Max(0.15f, duration);
                Vector2 vel = new Vector2(Mathf.Cos(ang), Mathf.Sin(ang)) * spd;

                float sz = UnityEngine.Random.Range(7f, 17f);
                rt.sizeDelta = new Vector2(sz * 2.1f, sz * 0.58f);
                float rotDeg = ang * Mathf.Rad2Deg;
                rt.localRotation = Quaternion.Euler(0f, 0f, rotDeg);

                var img = go.AddComponent<RawImage>();
                img.raycastTarget = false;
                img.texture = s_sparkTex;
                if (addMat != null) img.material = addMat;
                bool isSilver = (i % 2 == 0);
                img.color = isSilver ? ColColdSilver : ColSteelBlue;

                sparks.Add((rt, img, vel, sz, rotDeg, isSilver));
            }

            float t = 0f;
            while (t < duration)
            {
                t += Time.unscaledDeltaTime;
                float p = Mathf.Clamp01(t / duration);
                float drag = 1f - p * 0.65f;
                float alpha = (1f - p) * (1f - p * 0.5f);

                for (int i = 0; i < sparks.Count; i++)
                {
                    var s = sparks[i];
                    if (s.rt == null) continue;
                    Vector3 pos = s.rt.localPosition;
                    pos.x += s.vel.x * drag * Time.unscaledDeltaTime;
                    pos.y += (s.vel.y * drag - 42f * p) * Time.unscaledDeltaTime;
                    s.rt.localPosition = pos;
                    s.rt.localScale = Vector3.one * Mathf.Lerp(1.05f, 0.32f, p);

                    Color c = s.isSilver
                        ? Color.Lerp(ColColdSilver, ColFrostIce, p)
                        : Color.Lerp(ColFrostIce, ColSteelDeep, p);
                    c.a = alpha;
                    s.img.color = c;
                }
                yield return null;
            }

            for (int i = 0; i < sparks.Count; i++)
                if (sparks[i].rt != null) UnityEngine.Object.Destroy(sparks[i].rt.gameObject);
        }
    }
}
