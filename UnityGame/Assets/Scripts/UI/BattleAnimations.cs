using System;
using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;
using MonsterCardGame.Utils;

namespace MonsterCardGame.UI
{
    /// <summary>
    /// Motion, Transition and Combat Tweening Animations System.
    /// </summary>
    public static class BattleAnimations
    {
        /// <summary>
        /// Resolves the isolated in-battle transient VFX layer inside ScreenRootContainer so banners,
        /// floating text, and shockwaves NEVER spawn directly on MainCanvas or leak onto Main Menu.
        /// </summary>
        private static Transform ResolveBattleOverlayParent(Transform fallback)
        {
            var ui = BattleUIManager.Instance;
            if (ui != null)
            {
                var layer = ui.GetBattleTransientLayer();
                if (layer != null) return layer;
            }
            return fallback;
        }

        /// <summary>
        /// Turn Transition Banner Animation
        /// </summary>
        /// <summary>
        /// Helper: Creates a sleek, 0%-procedural Black Marble & Moon-Silver banner ribbon using ui_round_banner.png.
        /// Automatically clears any existing banner of the same name so banners never stack.
        /// </summary>
        private static GameObject CreateMarbleRibbonBanner(Transform host, string bannerName, string titleText, Color textColor, float posY, float width, float height, int fontSize)
        {
            // Prevent stacking multiple banners of the same type
            Transform existing = host.Find(bannerName);
            if (existing != null) GameObject.Destroy(existing.gameObject);

            var bannerObj = GameBootstrapper.CreatePanel(host, bannerName, Color.white,
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0f, posY), new Vector2(width, height));
            var bgImg = bannerObj.GetComponent<Image>();
            bgImg.raycastTarget = false;
            if (MarbleUITheme.ApplySprite(bgImg, MarbleUITheme.RoundBanner, false))
            {
                bgImg.type = Image.Type.Simple;
                bgImg.preserveAspect = false;
            }
            else
            {
                bgImg.color = new Color(0.05f, 0.06f, 0.09f, 0.90f);
            }

            // Inner safe text box staying strictly inside the carved black marble channel of ui_round_banner.png
            var txt = GameBootstrapper.CreateText(bannerObj.transform, "BannerText", titleText, fontSize,
                textColor, TextAnchor.MiddleCenter, Vector2.zero, new Vector2(width * 0.68f, height * 0.72f));
            txt.font = MonsterCardGame.Core.LocalizationManager.GetActiveFont(true);
            txt.fontStyle = MonsterCardGame.Core.LocalizationManager.RecommendedBoldStyle;
            txt.resizeTextForBestFit = true;
            txt.resizeTextMinSize = 11;
            txt.resizeTextMaxSize = fontSize;
            txt.horizontalOverflow = HorizontalWrapMode.Wrap;
            txt.verticalOverflow = VerticalWrapMode.Truncate;
            txt.raycastTarget = false;
            GameBootstrapper.AddTextShadow(txt);

            return bannerObj;
        }

        private static bool ShouldSkipBannerForCovenantVfx()
        {
            return BattleUIManager.Instance != null && BattleUIManager.Instance.IsCovenantVfxActive;
        }

        public static IEnumerator AnimateTurnBanner(Canvas canvas, string text, Color color, float duration = 1.0f)
        {
            if (canvas == null || ShouldSkipBannerForCovenantVfx()) yield break;

            var host = ResolveBattleOverlayParent(canvas.transform);
            Color cleanCol = Color.Lerp(color, Color.white, 0.30f);
            // Uniform refined 20px typography across ALL 3 banner states (YOUR TURN, ENEMY TURN, Insufficient Mana)
            var bannerObj = CreateMarbleRibbonBanner(host, "TurnBanner", text, cleanCol, 0f, 640f, 68f, 20);

            yield return AnimatePopupBanner(bannerObj, Mathf.Max(0.45f, duration - 0.48f), 0.24f, 0.24f, 70f);
        }

        /// <summary>
        /// Smooth post-landing settle (replaces sudden 0.3x flash pop)
        /// </summary>
        public static IEnumerator AnimateCardSummon(Transform target)
        {
            yield return AnimateCardSettle(target, 0.16f);
        }

        private static readonly Dictionary<Transform, Vector3> activeSettleBaseScales = new Dictionary<Transform, Vector3>();
        private static readonly Dictionary<Transform, int> activeSettleTokens = new Dictionary<Transform, int>();

        public static IEnumerator AnimateCardSettle(Transform target, float duration = 0.16f)
        {
            if (target == null) yield break;

            // Keep exact resting scale with zero shrink/pop bounce (preserves 1.60x on Mobile, 0.94x on PC)!
            if (!activeSettleBaseScales.TryGetValue(target, out Vector3 originalScale))
            {
                originalScale = target.localScale;
            }
            activeSettleTokens.Remove(target);
            activeSettleBaseScales.Remove(target);
            target.localScale = originalScale;
            yield break;
        }

        /// <summary>
        /// Smooth card draw slide from the Deck origin into the live seat inside Player/Enemy hand.
        /// </summary>
        public static IEnumerator AnimateDrawFlight(
            GameObject flyingCardVisual,
            Vector3 startWorldPos,
            Transform liveTargetHandSlot,
            Vector3 fallbackTargetPos,
            float duration,
            float delay,
            float startTiltDeg,
            Action onArrived,
            float targetScale = 1.0f)
        {
            if (flyingCardVisual == null)
            {
                onArrived?.Invoke();
                yield break;
            }

            flyingCardVisual.SetActive(false);

            if (delay > 0f)
            {
                yield return new WaitForSeconds(delay);
            }

            if (flyingCardVisual == null)
            {
                onArrived?.Invoke();
                yield break;
            }

            flyingCardVisual.SetActive(true);
            Transform tr = flyingCardVisual.transform;
            tr.position = startWorldPos;
            // Launch directly at the hand's true live scale (no tiny shrink-then-grow!)
            tr.localScale = Vector3.one * targetScale;
            tr.localRotation = Quaternion.Euler(0f, 0f, startTiltDeg);

            var cg = flyingCardVisual.GetComponent<CanvasGroup>();
            if (cg == null) cg = flyingCardVisual.AddComponent<CanvasGroup>();
            cg.blocksRaycasts = false;
            cg.interactable = false;
            cg.alpha = 0.25f;

            Vector3 lastValidTargetPos = (liveTargetHandSlot != null) ? liveTargetHandSlot.position : fallbackTargetPos;
            float liftDir = (startTiltDeg < 0f) ? 1f : -1f; // Player lifts upward out of Deck Vault; Enemy pulls downward
            Vector3 emergePeakPos = startWorldPos + new Vector3(0f, liftDir * 54f, 0f);
            float t = 0f;

            while (t < duration && flyingCardVisual != null)
            {
                t += Mathf.Min(Time.deltaTime, 0.05f);
                float p = Mathf.Clamp01(t / duration);

                if (liveTargetHandSlot != null)
                {
                    lastValidTargetPos = liveTargetHandSlot.position;
                }

                // Phase 1 (0..26%): Smooth vertical pull-out from inside the Deck Vault stack
                // Phase 2 (26..100%): Silky quadratic Bezier arc sweep into the Hand slot
                const float split = 0.26f;
                if (p < split)
                {
                    float u = EaseOutCubic(p / split);
                    tr.position = Vector3.Lerp(startWorldPos, emergePeakPos, u);
                    tr.localScale = Vector3.one * targetScale;
                    tr.localRotation = Quaternion.Euler(0f, 0f, Mathf.Lerp(0f, startTiltDeg, u));
                    cg.alpha = Mathf.Clamp01(0.25f + u * 1.9f);
                }
                else
                {
                    float u = EaseOutCubic((p - split) / (1f - split));
                    Vector3 midCtrl = Vector3.Lerp(emergePeakPos, lastValidTargetPos, 0.42f) + new Vector3(0f, liftDir * 44f, 0f);
                    float inv = 1f - u;
                    tr.position = inv * inv * emergePeakPos + 2f * inv * u * midCtrl + u * u * lastValidTargetPos;
                    tr.localScale = Vector3.one * targetScale;
                    tr.localRotation = Quaternion.Euler(0f, 0f, Mathf.Lerp(startTiltDeg, 0f, u));
                    cg.alpha = 1f;
                }

                yield return null;
            }

            onArrived?.Invoke();

            if (flyingCardVisual != null)
            {
                GameObject.Destroy(flyingCardVisual);
            }
        }

        /// <summary>
        /// Smooth card play / summon / spell / environment / sacrifice flight from hand to target on the board.
        /// Supports an optional mid-air reveal flip for opponent cards leaving a face-down hand.
        /// </summary>
        public static IEnumerator AnimateBoardCardFlight(
            GameObject flyingCardVisual,
            Vector3 startWorldPos,
            Vector3 targetWorldPos,
            float duration,
            float startScale,
            float endScale,
            float arcHeight,
            GameObject revealBackVisual,
            float endFadeOutDuration,
            Action onArrived)
        {
            if (flyingCardVisual == null)
            {
                onArrived?.Invoke();
                yield break;
            }

            Transform tr = flyingCardVisual.transform;
            tr.position = startWorldPos;
            tr.localScale = Vector3.one * startScale;

            var cg = flyingCardVisual.GetComponent<CanvasGroup>();
            if (cg == null) cg = flyingCardVisual.AddComponent<CanvasGroup>();
            cg.blocksRaycasts = false;
            cg.interactable = false;
            cg.alpha = 1f;

            bool hasRevealFlip = (revealBackVisual != null);
            if (hasRevealFlip)
            {
                revealBackVisual.SetActive(true);
            }

            float t = 0f;
            while (t < duration && flyingCardVisual != null)
            {
                t += Mathf.Min(Time.deltaTime, 0.05f);
                float p = Mathf.Clamp01(t / duration);
                float ease = EaseInOutCubic(p);

                Vector3 pos = Vector3.Lerp(startWorldPos, targetWorldPos, ease);
                float arc = Mathf.Sin(p * Mathf.PI) * arcHeight;
                tr.position = pos + new Vector3(0f, arc, 0f);

                float baseScale = Mathf.Lerp(startScale, endScale, ease);

                if (hasRevealFlip)
                {
                    if (p < 0.22f)
                    {
                        float fp = p / 0.22f;
                        float flipX = Mathf.Lerp(1f, 0.05f, fp);
                        tr.localScale = new Vector3(baseScale * flipX, baseScale, 1f);
                    }
                    else if (p < 0.44f)
                    {
                        if (revealBackVisual != null && revealBackVisual.activeSelf)
                        {
                            revealBackVisual.SetActive(false);
                        }
                        float fp = (p - 0.22f) / 0.22f;
                        float flipX = Mathf.Lerp(0.05f, 1f, fp);
                        tr.localScale = new Vector3(baseScale * flipX, baseScale, 1f);
                    }
                    else
                    {
                        if (revealBackVisual != null && revealBackVisual.activeSelf)
                        {
                            revealBackVisual.SetActive(false);
                        }
                        tr.localScale = new Vector3(baseScale, baseScale, 1f);
                    }
                }
                else
                {
                    tr.localScale = new Vector3(baseScale, baseScale, 1f);
                }

                // Subtle bank tilt while traveling laterally
                float deltaX = targetWorldPos.x - startWorldPos.x;
                float tilt = Mathf.Sin(p * Mathf.PI) * Mathf.Clamp(-deltaX * 0.012f, -6f, 6f);
                tr.localRotation = Quaternion.Euler(0f, 0f, tilt);

                yield return null;
            }

            if (revealBackVisual != null)
            {
                revealBackVisual.SetActive(false);
            }
            if (tr != null)
            {
                tr.position = targetWorldPos;
                tr.localRotation = Quaternion.identity;
            }

            onArrived?.Invoke();

            if (endFadeOutDuration > 0f && flyingCardVisual != null && cg != null)
            {
                float ft = 0f;
                Vector3 holdScale = tr.localScale;
                while (ft < endFadeOutDuration && flyingCardVisual != null)
                {
                    ft += Mathf.Min(Time.deltaTime, 0.05f);
                    float fp = Mathf.Clamp01(ft / endFadeOutDuration);
                    cg.alpha = 1f - fp;
                    tr.localScale = holdScale * Mathf.Lerp(1f, 0.88f, fp);
                    yield return null;
                }
            }

            if (flyingCardVisual != null)
            {
                GameObject.Destroy(flyingCardVisual);
            }
        }

        /// <summary>
        /// Lunge Forward, Strike &amp; Spring Back — dynamically computes true card-to-card edge contact
        /// in world/screen coordinates so both PC (16:9) and Mobile (20:9, preview or real device)
        /// pull back proportionally and stop right as the attacking card barely touches its target.
        /// </summary>
        public static IEnumerator AnimateCardAttack(Transform attacker, Vector3 targetPos, Action onImpact)
        {
            if (attacker == null)
            {
                onImpact?.Invoke();
                yield break;
            }

            Vector3 startPos = attacker.position;
            Vector3 delta = targetPos - startPos;
            float dist = delta.magnitude;
            if (dist < 0.001f)
            {
                onImpact?.Invoke();
                yield break;
            }

            Vector3 dir = delta / dist;

            // Measure the attacker's actual rendered size (includes slotScale + canvas.scaleFactor)
            float cardWorldW = 0f;
            float cardWorldH = 0f;
            RectTransform attackerRt = attacker.GetComponent<RectTransform>();
            if (attackerRt != null)
            {
                Vector3[] corners = new Vector3[4];
                attackerRt.GetWorldCorners(corners);
                cardWorldW = Vector3.Distance(corners[0], corners[3]);
                cardWorldH = Vector3.Distance(corners[0], corners[1]);
            }

            float pullDist;
            float lungeDist;
            if (cardWorldW > 0.001f && cardWorldH > 0.001f)
            {
                // Exact ray-to-edge half-extent of the axis-aligned card rectangle along dir
                float halfX = cardWorldW * 0.5f;
                float halfY = cardWorldH * 0.5f;
                float tx = Mathf.Abs(dir.x) > 0.0001f ? halfX / Mathf.Abs(dir.x) : float.MaxValue;
                float ty = Mathf.Abs(dir.y) > 0.0001f ? halfY / Mathf.Abs(dir.y) : float.MaxValue;
                float cardEdgeExtent = Mathf.Min(tx, ty);

                // Edge-to-edge distance assuming matching slot dimensions + crisp impact overlap
                float rawTouchDist = dist - (cardEdgeExtent * 2f);
                float kiss = cardWorldH * 0.10f;
                float minLunge = cardWorldH * 0.08f;
                float maxLunge = (dist > cardWorldH * 2.6f) ? (cardWorldH * 0.75f) : (cardWorldH * 1.25f);

                pullDist = cardWorldH * 0.14f;
                lungeDist = Mathf.Clamp(rawTouchDist + kiss, minLunge, maxLunge);
            }
            else
            {
                // Fallback if attacker has no RectTransform
                pullDist = dist * 0.08f;
                lungeDist = dist * 0.35f;
            }

            Vector3 pullPos = startPos - dir * pullDist;
            Vector3 strikePos = startPos + dir * lungeDist;

            // 1. Anticipation pullback
            float t = 0f;
            float pullDuration = 0.12f;
            while (t < pullDuration && attacker != null)
            {
                t += Mathf.Min(Time.deltaTime, 0.05f);
                float p = Mathf.Clamp01(t / pullDuration);
                attacker.position = Vector3.Lerp(startPos, pullPos, p);
                yield return null;
            }

            // 2. Lunge Forward cleanly from pullback to edge contact
            t = 0f;
            float strikeDuration = 0.12f;
            while (t < strikeDuration && attacker != null)
            {
                t += Mathf.Min(Time.deltaTime, 0.05f);
                float p = Mathf.Clamp01(t / strikeDuration);
                attacker.position = Vector3.Lerp(pullPos, strikePos, p * p);
                yield return null;
            }

            // 3. Impact!
            if (attacker != null) attacker.position = strikePos;
            onImpact?.Invoke();
            yield return new WaitForSeconds(0.08f);

            // 4. Spring Back
            t = 0f;
            float returnDuration = 0.18f;
            while (t < returnDuration && attacker != null)
            {
                t += Mathf.Min(Time.deltaTime, 0.05f);
                float p = Mathf.Clamp01(t / returnDuration);
                attacker.position = Vector3.Lerp(strikePos, startPos, EaseOutQuad(p));
                yield return null;
            }
            if (attacker != null) attacker.position = startPos;
        }

        private static readonly Dictionary<Transform, Color> activeShakeBaseColors = new Dictionary<Transform, Color>();
        private static readonly Dictionary<Transform, Vector3> activeShakeBasePositions = new Dictionary<Transform, Vector3>();
        private static readonly Dictionary<Transform, int> activeShakeTokens = new Dictionary<Transform, int>();

        /// <summary>
        /// Hit Shake & Flash (re-entrant safe: never locks flash tint as permanent base color on overlapping hits)
        /// </summary>
        public static IEnumerator AnimateHitShake(Transform target, Color flashColor, float intensity = 12f)
        {
            if (target == null) yield break;

            var img = target.GetComponent<Image>();

            if (!activeShakeBasePositions.ContainsKey(target))
            {
                activeShakeBasePositions[target] = target.localPosition;
            }
            if (img != null && !activeShakeBaseColors.ContainsKey(target))
            {
                activeShakeBaseColors[target] = img.color;
            }

            Vector3 originalLocalPos = activeShakeBasePositions[target];
            Color originalColor = (img != null && activeShakeBaseColors.TryGetValue(target, out Color bc)) ? bc : Color.white;

            int myToken = (activeShakeTokens.TryGetValue(target, out int prev) ? prev : 0) + 1;
            activeShakeTokens[target] = myToken;

            float duration = 0.28f;
            float t = 0f;

            while (t < duration && target != null)
            {
                if (!activeShakeTokens.TryGetValue(target, out int cur) || cur != myToken)
                {
                    yield break;
                }

                t += Mathf.Min(Time.deltaTime, 0.05f);
                float p = Mathf.Clamp01(1f - (t / duration));
                float offsetX = Mathf.Sin(t * 50f) * intensity * p;
                target.localPosition = originalLocalPos + new Vector3(offsetX, 0f, 0f);

                if (img != null)
                {
                    img.color = Color.Lerp(originalColor, flashColor, p * 0.7f);
                }
                yield return null;
            }

            if (target != null && activeShakeTokens.TryGetValue(target, out int endTok) && endTok == myToken)
            {
                target.localPosition = originalLocalPos;
                if (img != null) img.color = originalColor;
                activeShakeTokens.Remove(target);
                activeShakeBasePositions.Remove(target);
                activeShakeBaseColors.Remove(target);
            }
        }

        /// <summary>
        public enum CombatNumKind
        {
            Damage,
            HeavyDamage,
            LeaderDamage,
            Heal,
            AtkBuff,
            AtkDebuff
        }

        private static Texture2D s_combatNumSparkTex;
        private static Texture2D s_combatNumBloomTex;
        private static Texture2D s_skillEnergyTetherTex;
        private static Texture2D s_mistSmokeAtlasTex;

        /// <summary>
        /// AAA Weight-Scaled Floating Damage Number (3 tiers of intensity + painted impact spark/starburst, zero "HP!" clutter).
        /// </summary>
        /// <summary>
        /// Fluid flowing braided ethereal mist veil ribbon (~0.44s) that visibly travels from the casting Monster
        /// (Skill 1 Blue, Skill 2 Red, Stance A Amethyst, Stance B Amber) into each affected target.
        /// For damage hits (spawnImpactSmoke = true), leaves a light curling smoke wisp puff rising off the hit target!
        /// </summary>
        public static IEnumerator AnimateSkillEnergyTether(Transform canvasTransform, Vector3 startWorldPos, Vector3 targetWorldPos, Color beamColor, bool spawnImpactSmoke = false)
        {
            if (canvasTransform == null) yield break;

            if (s_skillEnergyTetherTex == null)
                s_skillEnergyTetherTex = Resources.Load<Texture2D>("StatusVFX/vfx_skill_energy_tether");
            if (s_combatNumBloomTex == null)
                s_combatNumBloomTex = Resources.Load<Texture2D>("StatusVFX/vfx_combat_num_bloom");
            if (spawnImpactSmoke && s_mistSmokeAtlasTex == null)
                s_mistSmokeAtlasTex = Resources.Load<Texture2D>("StatusVFX/vfx_status_particle_atlas");
            if (s_skillEnergyTetherTex == null) yield break;

            Transform host = ResolveBattleOverlayParent(canvasTransform);
            var hostRt = host as RectTransform;
            if (hostRt == null) yield break;

            // Convert world positions into host local space so length & angle stay 100% accurate on PC 16:9 & Mobile 20:9!
            Vector2 p0 = hostRt.InverseTransformPoint(startWorldPos);
            Vector2 p1 = hostRt.InverseTransformPoint(targetWorldPos);
            Vector2 delta = p1 - p0;
            float dist = delta.magnitude;
            if (dist < 14f) yield break;
            float angleDeg = Mathf.Atan2(delta.y, delta.x) * Mathf.Rad2Deg;

            Material addMat = MonsterCardGame.UI.VFX.CardStatusParticleVFX.GetAdditiveUIMaterial();

            var rootObj = new GameObject("SkillMistVeilTetherVFX", typeof(RectTransform), typeof(CanvasGroup));
            rootObj.transform.SetParent(host, false);
            rootObj.transform.SetAsLastSibling();
            var rootRt = rootObj.GetComponent<RectTransform>();
            rootRt.anchorMin = new Vector2(0.5f, 0.5f);
            rootRt.anchorMax = new Vector2(0.5f, 0.5f);
            rootRt.pivot = new Vector2(0f, 0.5f);
            rootRt.anchoredPosition = p0;
            rootRt.localRotation = Quaternion.Euler(0f, 0f, angleDeg);
            rootRt.sizeDelta = new Vector2(dist, 54f);
            var rootCg = rootObj.GetComponent<CanvasGroup>();
            rootCg.blocksRaycasts = false;
            rootCg.interactable = false;

            const float mistHeight = 44f;
            const float wispHeight = 26f;

            // 1. Primary braided ethereal mist ribbon flowing from caster to target
            var outerObj = new GameObject("BraidedMistRibbon", typeof(RectTransform), typeof(RawImage));
            outerObj.transform.SetParent(rootObj.transform, false);
            var outerRt = outerObj.GetComponent<RectTransform>();
            outerRt.anchorMin = new Vector2(0f, 0.5f);
            outerRt.anchorMax = new Vector2(0f, 0.5f);
            outerRt.pivot = new Vector2(0f, 0.5f);
            outerRt.anchoredPosition = Vector2.zero;
            outerRt.sizeDelta = new Vector2(0f, mistHeight);
            var outerImg = outerObj.GetComponent<RawImage>();
            outerImg.texture = s_skillEnergyTetherTex;
            outerImg.color = new Color(beamColor.r, beamColor.g, beamColor.b, 0.88f);
            outerImg.raycastTarget = false;
            if (addMat != null) outerImg.material = addMat;

            // 2. Secondary counter-drifting mist silk wisp (gives organic undulating fog motion, zero laser rigidity!)
            var coreObj = new GameObject("DriftingMistWisp", typeof(RectTransform), typeof(RawImage));
            coreObj.transform.SetParent(rootObj.transform, false);
            var coreRt = coreObj.GetComponent<RectTransform>();
            coreRt.anchorMin = new Vector2(0f, 0.5f);
            coreRt.anchorMax = new Vector2(0f, 0.5f);
            coreRt.pivot = new Vector2(0f, 0.5f);
            coreRt.anchoredPosition = Vector2.zero;
            coreRt.sizeDelta = new Vector2(0f, wispHeight);
            var coreImg = coreObj.GetComponent<RawImage>();
            coreImg.texture = s_skillEnergyTetherTex;
            coreImg.color = Color.Lerp(beamColor, Color.white, 0.42f) * new Color(1f, 1f, 1f, 0.52f);
            coreImg.raycastTarget = false;
            if (addMat != null) coreImg.material = addMat;

            // 3. Soft ethereal mist bloom on target arrival
            RectTransform bloomRt = null;
            RawImage bloomImg = null;
            if (s_combatNumBloomTex != null)
            {
                var bObj = new GameObject("TargetMistBloom", typeof(RectTransform), typeof(RawImage));
                bObj.transform.SetParent(rootObj.transform, false);
                bloomRt = bObj.GetComponent<RectTransform>();
                bloomRt.anchorMin = new Vector2(0f, 0.5f);
                bloomRt.anchorMax = new Vector2(0f, 0.5f);
                bloomRt.pivot = new Vector2(0.5f, 0.5f);
                bloomRt.anchoredPosition = new Vector2(dist, 0f);
                bloomRt.sizeDelta = new Vector2(74f, 74f);
                bloomRt.localScale = Vector3.zero;
                bloomImg = bObj.GetComponent<RawImage>();
                bloomImg.texture = s_combatNumBloomTex;
                bloomImg.color = Color.Lerp(beamColor, Color.white, 0.25f) * new Color(1f, 1f, 1f, 0.78f);
                bloomImg.raycastTarget = false;
                if (addMat != null) bloomImg.material = addMat;
            }

            // 4. Optional light curling smoke puffs (Damage skills ONLY) — upright in host space so smoke rises naturally!
            GameObject smokeRoot = null;
            RectTransform[] smokeRts = null;
            RawImage[] smokeImgs = null;
            Vector2[] smokeStartPos = null;
            Vector2[] smokeDrift = null;
            float[] smokeRotSpeed = null;
            float[] smokeStartRot = null;
            float[] smokeBaseSize = null;
            float[] smokeDelay = null;
            Color smokeTint = Color.Lerp(new Color(0.58f, 0.62f, 0.68f, 1f), beamColor, 0.26f);

            if (spawnImpactSmoke && s_mistSmokeAtlasTex != null)
            {
                smokeRoot = new GameObject("SkillHitMistSmokeVFX", typeof(RectTransform), typeof(CanvasGroup));
                smokeRoot.transform.SetParent(host, false);
                smokeRoot.transform.SetAsLastSibling();
                var sRt = smokeRoot.GetComponent<RectTransform>();
                sRt.anchorMin = new Vector2(0.5f, 0.5f);
                sRt.anchorMax = new Vector2(0.5f, 0.5f);
                sRt.pivot = new Vector2(0.5f, 0.5f);
                sRt.anchoredPosition = p1;
                sRt.sizeDelta = new Vector2(140f, 140f);
                var sCg = smokeRoot.GetComponent<CanvasGroup>();
                sCg.blocksRaycasts = false;
                sCg.interactable = false;

                // Tile 9 in 4x3 vfx_status_particle_atlas.png = soft painted billowing mist/smoke cloud
                Rect smokeUv = new Rect(0.258f, 0.006f, 0.234f, 0.321f);
                const int puffCount = 4;
                smokeRts = new RectTransform[puffCount];
                smokeImgs = new RawImage[puffCount];
                smokeStartPos = new Vector2[puffCount];
                smokeDrift = new Vector2[puffCount];
                smokeRotSpeed = new float[puffCount];
                smokeStartRot = new float[puffCount];
                smokeBaseSize = new float[puffCount];
                smokeDelay = new float[puffCount];

                for (int i = 0; i < puffCount; i++)
                {
                    var pObj = new GameObject($"SmokeWisp_{i}", typeof(RectTransform), typeof(RawImage));
                    pObj.transform.SetParent(smokeRoot.transform, false);
                    var prt = pObj.GetComponent<RectTransform>();
                    prt.anchorMin = new Vector2(0.5f, 0.5f);
                    prt.anchorMax = new Vector2(0.5f, 0.5f);
                    prt.pivot = new Vector2(0.5f, 0.5f);
                    smokeStartPos[i] = new Vector2(UnityEngine.Random.Range(-22f, 22f), UnityEngine.Random.Range(-10f, 12f));
                    smokeDrift[i] = new Vector2(UnityEngine.Random.Range(-18f, 18f), UnityEngine.Random.Range(26f, 48f));
                    smokeStartRot[i] = UnityEngine.Random.Range(0f, 360f);
                    smokeRotSpeed[i] = UnityEngine.Random.Range(-52f, 52f);
                    smokeBaseSize[i] = UnityEngine.Random.Range(34f, 46f);
                    smokeDelay[i] = i * 0.045f;
                    prt.anchoredPosition = smokeStartPos[i];
                    prt.sizeDelta = new Vector2(smokeBaseSize[i], smokeBaseSize[i]);
                    prt.localRotation = Quaternion.Euler(0f, 0f, smokeStartRot[i]);

                    var pimg = pObj.GetComponent<RawImage>();
                    pimg.texture = s_mistSmokeAtlasTex;
                    pimg.uvRect = smokeUv;
                    pimg.color = new Color(smokeTint.r, smokeTint.g, smokeTint.b, 0f);
                    pimg.raycastTarget = false;
                    // Standard UI alpha-blend (material = null) so smoke reads as soft translucent curling mist/smoke!
                    smokeRts[i] = prt;
                    smokeImgs[i] = pimg;
                }
            }

            // Unified fluid journey timeline:
            // - 0.00s -> 0.22s: Mist head glides smoothly from caster (0) to target (dist)
            // - 0.10s -> 0.44s: Mist tail detaches from caster and flows smoothly into target (true traveling mist!)
            // - 0.18s -> 0.44s: Soft arrival bloom expands and dissipates on target
            // - 0.20s -> 0.72s: (Damage only) Light curling smoke rises softly off the hit monster & fades out
            const float headTravelDur = 0.22f;
            const float tailStartTime = 0.10f;
            const float ribbonEndTime = 0.44f;
            const float smokeStartTime = 0.20f;
            const float smokeLifeDur = 0.48f;
            float totalDur = (smokeRoot != null) ? (smokeStartTime + smokeLifeDur + 0.14f) : ribbonEndTime;

            float elapsed = 0f;
            float phaseSeed = UnityEngine.Random.Range(0f, 6.28f);
            while (elapsed < totalDur)
            {
                if (rootObj == null && smokeRoot == null) yield break;
                elapsed += Time.unscaledDeltaTime;

                // Animate traveling braided mist ribbon (0.00s -> 0.44s)
                if (rootObj != null)
                {
                    if (elapsed <= ribbonEndTime)
                    {
                        float headU = Mathf.Clamp01(elapsed / headTravelDur);
                        float headEase = 1f - Mathf.Pow(1f - headU, 2.3f); // Fluid fast launch, graceful arrival
                        float headX = dist * headEase;

                        float tailU = Mathf.Clamp01((elapsed - tailStartTime) / (ribbonEndTime - tailStartTime));
                        float tailEase = tailU * tailU * (3f - 2f * tailU); // SmoothStep catch-up flow
                        float tailX = dist * tailEase;

                        float segLen = Mathf.Max(0f, headX - tailX);

                        // Gentle organic mist undulation & breathing thickness
                        float sway1 = Mathf.Sin(elapsed * 22f + phaseSeed) * 3.2f;
                        float sway2 = Mathf.Cos(elapsed * 18f + phaseSeed + 1.4f) * 2.4f;
                        float swell = Mathf.Lerp(0.92f, 1.32f, tailU);

                        float ribbonAlpha = 1f;
                        if (elapsed < 0.05f) ribbonAlpha = elapsed / 0.05f;
                        else if (tailU > 0.55f)
                        {
                            float f = (tailU - 0.55f) / 0.45f;
                            ribbonAlpha = (1f - f) * (1f - f);
                        }

                        outerRt.anchoredPosition = new Vector2(tailX, sway1);
                        outerRt.sizeDelta = new Vector2(segLen, mistHeight * swell);
                        outerImg.color = new Color(beamColor.r, beamColor.g, beamColor.b, 0.88f * ribbonAlpha);

                        float wispTail = Mathf.Min(headX, tailX + segLen * 0.08f);
                        float wispLen = Mathf.Max(0f, headX - wispTail);
                        coreRt.anchoredPosition = new Vector2(wispTail, sway2);
                        coreRt.sizeDelta = new Vector2(wispLen, wispHeight * (swell * 0.96f));
                        Color coreCol = Color.Lerp(beamColor, Color.white, 0.42f);
                        coreImg.color = new Color(coreCol.r, coreCol.g, coreCol.b, 0.52f * ribbonAlpha);

                        // Soft target mist bloom on arrival (0.18s -> 0.44s)
                        if (bloomRt != null && bloomImg != null)
                        {
                            float bU = Mathf.Clamp01((elapsed - 0.18f) / (ribbonEndTime - 0.18f));
                            if (bU > 0f)
                            {
                                float bs = Mathf.Lerp(0.30f, 1.42f, EaseOutQuad(bU));
                                bloomRt.localScale = new Vector3(bs, bs, 1f);
                                float ba = Mathf.Sin(bU * Mathf.PI) * 0.78f;
                                Color bc = Color.Lerp(beamColor, Color.white, 0.25f);
                                bloomImg.color = new Color(bc.r, bc.g, bc.b, ba);
                            }
                        }
                    }
                    else
                    {
                        GameObject.Destroy(rootObj);
                        rootObj = null;
                    }
                }

                // Animate light curling impact smoke on hit target (Damage only!)
                if (smokeRoot != null && elapsed >= smokeStartTime)
                {
                    float sElapsed = elapsed - smokeStartTime;
                    for (int i = 0; i < smokeRts.Length; i++)
                    {
                        float pu = Mathf.Clamp01((sElapsed - smokeDelay[i]) / smokeLifeDur);
                        if (pu <= 0f || pu >= 1f)
                        {
                            smokeImgs[i].color = new Color(smokeTint.r, smokeTint.g, smokeTint.b, 0f);
                            continue;
                        }
                        float ease = EaseOutQuad(pu);
                        float curlX = Mathf.Sin(pu * 5.2f + i * 1.7f) * 6.5f;
                        smokeRts[i].anchoredPosition = smokeStartPos[i] + smokeDrift[i] * ease + new Vector2(curlX, 0f);
                        float curSize = smokeBaseSize[i] * Mathf.Lerp(0.72f, 1.85f, ease);
                        smokeRts[i].sizeDelta = new Vector2(curSize, curSize);
                        smokeRts[i].localRotation = Quaternion.Euler(0f, 0f, smokeStartRot[i] + smokeRotSpeed[i] * pu);

                        // Smooth fade in quickly, then linger and dissolve gently like real light smoke
                        float alphaEnv = pu < 0.22f ? (pu / 0.22f) : Mathf.Pow(1f - (pu - 0.22f) / 0.78f, 1.4f);
                        smokeImgs[i].color = new Color(smokeTint.r, smokeTint.g, smokeTint.b, 0.42f * alphaEnv);
                    }
                }

                yield return null;
            }

            if (rootObj != null) GameObject.Destroy(rootObj);
            if (smokeRoot != null) GameObject.Destroy(smokeRoot);
        }

        public static IEnumerator AnimateFloatingDamage(Transform canvasTransform, Vector3 worldPos, int damage, bool isLeaderHit, bool moveDownward = false)
        {
            if (canvasTransform == null || damage <= 0) yield break;
            CombatNumKind kind = isLeaderHit
                ? CombatNumKind.LeaderDamage
                : (damage >= 25 ? CombatNumKind.HeavyDamage : CombatNumKind.Damage);
            yield return AnimateFloatingStatDelta(canvasTransform, worldPos, -damage, kind, moveDownward);
        }

        /// <summary>
        /// Unified AAA Floating Combat Number for Damage (-DEF / -Leader), Heal (+DEF / +Leader), and ATK Buff/Debuff (+ATK / -ATK).
        /// Uses painted spark/starburst/bloom PNGs + weight-scaled Pop-Scale + micro hit-stop on heavy hits + clean Pop &amp; Fade.
        /// </summary>
        public static IEnumerator AnimateFloatingStatDelta(Transform canvasTransform, Vector3 worldPos, int delta, CombatNumKind kind, bool moveDownward = false)
        {
            if (canvasTransform == null || delta == 0) yield break;

            if (s_combatNumSparkTex == null)
                s_combatNumSparkTex = Resources.Load<Texture2D>("StatusVFX/vfx_combat_num_spark");
            if (s_combatNumBloomTex == null)
                s_combatNumBloomTex = Resources.Load<Texture2D>("StatusVFX/vfx_combat_num_bloom");
            if (s_pyroImpactBurstTex == null)
                s_pyroImpactBurstTex = Resources.Load<Texture2D>("StatusVFX/vfx_spell_pyro_impact_burst");

            Material addMat = MonsterCardGame.UI.VFX.CardStatusParticleVFX.GetAdditiveUIMaterial();

            int absVal = Mathf.Abs(delta);
            string content = delta > 0 ? $"+{absVal}" : $"-{absVal}";

            // Determine 3-tier scale, colors, backing painted graphic, and impact physics
            bool isMassive = (kind == CombatNumKind.LeaderDamage) || (kind == CombatNumKind.HeavyDamage) || (kind == CombatNumKind.Damage && absVal >= 25);
            bool isMediumDmg = !isMassive && kind == CombatNumKind.Damage && absVal >= 15;

            int fontSize;
            Color numColor;
            Color outlineColor;
            Texture2D backTex;
            Color backColor;
            float backSize;
            float duration;
            float peakScale;
            float hitStopDur = 0f;
            float riseY;
            float arcX = 0f;

            switch (kind)
            {
                case CombatNumKind.Heal:
                    fontSize = absVal >= 20 ? 28 : 24;
                    numColor = new Color(0.32f, 1.00f, 0.56f, 1f); // Radiant Emerald Green
                    outlineColor = new Color(0.02f, 0.18f, 0.08f, 1f);
                    backTex = s_combatNumBloomTex;
                    backColor = new Color(0.24f, 1.00f, 0.52f, 0.85f);
                    backSize = absVal >= 20 ? 86f : 72f;
                    duration = 1.38f;
                    peakScale = 1.24f;
                    riseY = 46f;
                    break;

                case CombatNumKind.AtkBuff:
                    fontSize = 23;
                    numColor = new Color(1.00f, 0.90f, 0.34f, 1f); // Bright Heroic Gold
                    outlineColor = new Color(0.18f, 0.10f, 0.02f, 1f);
                    backTex = s_combatNumBloomTex;
                    backColor = new Color(1.00f, 0.82f, 0.24f, 0.78f);
                    backSize = 68f;
                    duration = 1.28f;
                    peakScale = 1.22f;
                    riseY = 42f;
                    break;

                case CombatNumKind.AtkDebuff:
                    fontSize = 23;
                    numColor = new Color(1.00f, 0.42f, 0.50f, 1f); // Sharp Crimson-Rose
                    outlineColor = new Color(0.22f, 0.02f, 0.05f, 1f);
                    backTex = s_combatNumSparkTex;
                    backColor = new Color(0.95f, 0.22f, 0.32f, 0.72f);
                    backSize = 62f;
                    duration = 1.28f;
                    peakScale = 1.18f;
                    riseY = 42f; // Rises cleanly upward like all other combat numbers
                    break;

                case CombatNumKind.LeaderDamage:
                case CombatNumKind.HeavyDamage:
                    fontSize = absVal >= 30 ? 36 : 32;
                    numColor = new Color(1.00f, 0.84f, 0.28f, 1f); // Blazing Crimson-Gold
                    outlineColor = new Color(0.32f, 0.02f, 0.04f, 1f);
                    backTex = s_pyroImpactBurstTex != null ? s_pyroImpactBurstTex : s_combatNumSparkTex;
                    backColor = new Color(1.00f, 0.24f, 0.14f, 0.96f);
                    backSize = absVal >= 30 ? 116f : 100f;
                    duration = 1.58f;
                    peakScale = 1.48f;
                    hitStopDur = 0.055f;
                    riseY = 54f;
                    arcX = UnityEngine.Random.Range(-16f, 16f);
                    break;

                default: // Normal / Medium Damage
                    fontSize = isMediumDmg ? 29 : 25;
                    numColor = isMediumDmg ? new Color(1.00f, 0.68f, 0.24f, 1f) : new Color(1.00f, 0.92f, 0.86f, 1f);
                    outlineColor = new Color(0.30f, 0.03f, 0.05f, 1f);
                    backTex = s_combatNumSparkTex;
                    backColor = isMediumDmg ? new Color(1.00f, 0.36f, 0.12f, 0.92f) : new Color(0.98f, 0.20f, 0.22f, 0.86f);
                    backSize = isMediumDmg ? 86f : 72f;
                    duration = isMediumDmg ? 1.42f : 1.32f;
                    peakScale = isMediumDmg ? 1.34f : 1.22f;
                    riseY = 46f;
                    arcX = UnityEngine.Random.Range(-14f, 14f);
                    break;
            }

            var host = ResolveBattleOverlayParent(canvasTransform);
            var obj = new GameObject($"CombatNum_{kind}");
            obj.transform.SetParent(host, false);
            Vector3 startP = worldPos + new Vector3(UnityEngine.Random.Range(-5f, 5f), moveDownward ? -10f : 10f, 0f);
            obj.transform.position = startP;

            var rect = obj.AddComponent<RectTransform>();
            rect.sizeDelta = new Vector2(140f, 64f);
            var group = obj.AddComponent<CanvasGroup>();
            group.blocksRaycasts = false;
            group.interactable = false;

            // Painted Impact Spark / Volcanic Starburst / Emerald Healing Bloom behind the numeral
            RawImage backImg = null;
            RectTransform backRt = null;
            if (backTex != null)
            {
                var bObj = new GameObject("PaintedBackVFX");
                bObj.transform.SetParent(obj.transform, false);
                backRt = bObj.AddComponent<RectTransform>();
                backRt.anchorMin = new Vector2(0.5f, 0.5f);
                backRt.anchorMax = new Vector2(0.5f, 0.5f);
                backRt.sizeDelta = new Vector2(backSize, backSize);
                backRt.localRotation = Quaternion.Euler(0f, 0f, UnityEngine.Random.Range(-25f, 25f));
                backImg = bObj.AddComponent<RawImage>();
                backImg.texture = backTex;
                backImg.color = backColor;
                backImg.raycastTarget = false;
                if (addMat != null) backImg.material = addMat;
            }

            var txtObj = new GameObject("NumeralText");
            txtObj.transform.SetParent(obj.transform, false);
            var txtRt = txtObj.AddComponent<RectTransform>();
            txtRt.anchorMin = Vector2.zero;
            txtRt.anchorMax = Vector2.one;
            txtRt.offsetMin = Vector2.zero;
            txtRt.offsetMax = Vector2.zero;

            var txt = txtObj.AddComponent<Text>();
            txt.font = GameBootstrapper.GetFont();
            txt.fontStyle = FontStyle.Bold;
            txt.text = content;
            txt.fontSize = fontSize;
            txt.color = numColor;
            txt.alignment = TextAnchor.MiddleCenter;
            txt.raycastTarget = false;

            var outline = txtObj.AddComponent<Outline>();
            outline.effectColor = outlineColor;
            outline.effectDistance = isMassive ? new Vector2(2.4f, -2.4f) : new Vector2(1.8f, -1.8f);
            var shadow = txtObj.AddComponent<Shadow>();
            shadow.effectColor = new Color(0f, 0f, 0f, 0.92f);
            shadow.effectDistance = new Vector2(0f, -2.5f);

            // Phase A: Snappy Pop-In (0.11s) with white-hot impact flash on heavy hits
            float popDur = 0.11f;
            float t = 0f;
            while (t < popDur)
            {
                if (obj == null) yield break;
                t += Time.unscaledDeltaTime;
                float p = Mathf.Clamp01(t / popDur);
                float sc = Mathf.Lerp(0.42f, peakScale, EaseOutBack(p));
                obj.transform.localScale = Vector3.one * sc;
                if (isMassive)
                    txt.color = Color.Lerp(Color.white, numColor, p);
                yield return null;
            }

            // Brief weight hit-stop & micro-tremor for heavy/massive hits!
            if (hitStopDur > 0f && obj != null)
            {
                float ht = 0f;
                while (ht < hitStopDur)
                {
                    if (obj == null) yield break;
                    ht += Time.unscaledDeltaTime;
                    obj.transform.position = startP + new Vector3(Mathf.Sin(ht * 160f) * 3.2f, Mathf.Cos(ht * 140f) * 2.2f, 0f);
                    yield return null;
                }
            }

            // Phase B: Settle + Arc Drift + Crisp Fade-Out
            t = 0f;
            float bodyDur = Mathf.Max(0.45f, duration - popDur - hitStopDur);
            while (t < bodyDur)
            {
                if (obj == null) yield break;
                t += Time.unscaledDeltaTime;
                float p = Mathf.Clamp01(t / bodyDur);

                // Smooth settle from peakScale back to 1.0
                float settleP = Mathf.Clamp01(p / 0.28f);
                float sc = Mathf.Lerp(peakScale, 1.0f, EaseOutQuad(settleP));
                obj.transform.localScale = Vector3.one * sc;

                // Smooth vertical travel (upward everywhere, downward ONLY for Enemy Commander on Mobile so it never clips off top!)
                float yOff = (moveDownward ? -riseY : riseY) * EaseOutQuad(p);
                float xOff = arcX * EaseOutQuad(p);
                obj.transform.position = startP + new Vector3(xOff, yOff, 0f);

                // Painted backing spark expands & fades slightly faster so numeral stays ultra-crisp
                if (backImg != null && backRt != null)
                {
                    float bp = Mathf.Clamp01(p / 0.65f);
                    float bSc = Mathf.Lerp(0.85f, isMassive ? 1.38f : 1.18f, EaseOutQuad(bp));
                    backRt.localScale = new Vector3(bSc, bSc, 1f);
                    Color bc = backColor;
                    bc.a = backColor.a * (1f - bp * bp);
                    backImg.color = bc;
                }

                // Crisp full-opacity hold for first 64% so the player easily reads every number, then smooth fade-out
                group.alpha = p < 0.64f ? 1f : Mathf.Lerp(1f, 0f, (p - 0.64f) / 0.36f);
                yield return null;
            }

            if (obj != null) GameObject.Destroy(obj);
        }

        /// <summary>
        /// Modal Pop-in & Bounce
        /// </summary>
        public static IEnumerator AnimateModalPopIn(Transform target)
        {
            if (target == null) yield break;

            Vector3 origScale = Vector3.one;
            target.localScale = Vector3.one * 0.35f;

            float t = 0;
            float dur = 0.35f;
            while (t < dur)
            {
                t += Time.deltaTime;
                float p = t / dur;
                target.localScale = Vector3.one * Mathf.Lerp(0.35f, 1f, EaseOutBack(p));
                yield return null;
            }
            target.localScale = origScale;
        }

        /// <summary>
        /// Spell Cast Banner Animation
        /// </summary>
        public static IEnumerator AnimateSpellCast(Canvas canvas, MonsterCardGame.Data.CardData spellCard, string casterName)
        {
            if (canvas == null || spellCard == null || ShouldSkipBannerForCovenantVfx()) yield break;

            Color elemColor = Color.Lerp(MonsterArtLoader.GetElementColor(spellCard.element), Color.white, 0.40f);
            var host = ResolveBattleOverlayParent(canvas.transform);
            string title = $"{spellCard.name}";
            // Tucked neatly above the battlefield (y=+248) so it NEVER covers monsters or Covenant cut-in videos!
            var bannerObj = CreateMarbleRibbonBanner(host, "SpellCastBanner", title, elemColor, 248f, 540f, 54f, 19);

            yield return AnimatePopupBanner(bannerObj, 0.65f, 0.18f, 0.20f, 14f);
        }

        /// <summary>
        /// Environment Shift Banner Animation (Upper Marble Ribbon — zero overlap with center battlefield/Covenant VFX)
        /// </summary>
        public static IEnumerator AnimateEnvironmentShift(Canvas canvas, MonsterCardGame.Data.EnvironmentCardData envData, string activatorName, string actionVerb = "activated")
        {
            if (canvas == null || envData == null || ShouldSkipBannerForCovenantVfx()) yield break;

            Color elemColor = Color.Lerp(MonsterArtLoader.GetElementColor(envData.element), Color.white, 0.40f);
            var host = ResolveBattleOverlayParent(canvas.transform);
            string verb = string.IsNullOrEmpty(actionVerb) ? "ACTIVATED" : actionVerb.ToUpperInvariant();
            string title = $"{envData.element.ToUpperInvariant()} REALM {verb}  •  LV.{envData.level}";
            var bannerObj = CreateMarbleRibbonBanner(host, "EnvShiftBanner", title, elemColor, 248f, 580f, 56f, 19);

            yield return AnimatePopupBanner(bannerObj, 0.78f, 0.18f, 0.20f, 14f);
        }

        /// <summary>
        /// Monster Active Ability Cast Banner Animation (Upper Marble Ribbon — zero overlap with center battlefield/Covenant VFX)
        /// </summary>
        public static IEnumerator AnimateAbilityCast(Canvas canvas, MonsterCardGame.Data.CardData monsterData, string abilityText)
        {
            if (canvas == null || monsterData == null || ShouldSkipBannerForCovenantVfx()) yield break;

            Color elemColor = Color.Lerp(MonsterArtLoader.GetElementColor(monsterData.element), Color.white, 0.40f);
            var host = ResolveBattleOverlayParent(canvas.transform);
            string shortName = abilityText ?? "Special Ability";
            int colonIdx = shortName.IndexOf(':');
            string abilityTitle = colonIdx > 0 ? shortName.Substring(0, colonIdx).Trim() : shortName;
            var bannerObj = CreateMarbleRibbonBanner(host, "AbilityCastBanner", abilityTitle, elemColor, 248f, 540f, 54f, 19);

            yield return AnimatePopupBanner(bannerObj, 0.62f, 0.18f, 0.20f, 14f);
        }

        private static IEnumerator AnimatePopupBanner(GameObject bannerObj, float holdDuration, float inDur, float outDur, float slideY)
        {
            var rect = bannerObj.GetComponent<RectTransform>();
            var group = bannerObj.AddComponent<CanvasGroup>();
            group.blocksRaycasts = false;
            group.interactable = false;

            Vector2 restPos = rect.anchoredPosition;
            Vector2 topPos = restPos + new Vector2(0f, Mathf.Abs(slideY));
            rect.anchoredPosition = topPos;
            rect.localScale = Vector3.one;
            group.alpha = 0f;

            // Smooth slide DOWN from top into resting position
            float t = 0f;
            while (t < inDur)
            {
                if (bannerObj == null || ShouldSkipBannerForCovenantVfx())
                {
                    if (bannerObj != null) GameObject.Destroy(bannerObj);
                    yield break;
                }
                t += Time.deltaTime;
                float p = Mathf.Clamp01(t / inDur);
                float easeOut = 1f - Mathf.Pow(1f - p, 3f);
                rect.anchoredPosition = Vector2.Lerp(topPos, restPos, easeOut);
                group.alpha = easeOut;
                yield return null;
            }
            if (bannerObj == null) yield break;
            rect.anchoredPosition = restPos;
            group.alpha = 1f;

            yield return new WaitForSeconds(holdDuration);
            if (bannerObj == null) yield break;

            // Smooth slide BACK UP and fade out
            t = 0f;
            while (t < outDur)
            {
                if (bannerObj == null) yield break;
                t += Time.deltaTime;
                float p = Mathf.Clamp01(t / outDur);
                float easeIn = p * p * (3f - 2f * p);
                rect.anchoredPosition = Vector2.Lerp(restPos, topPos, easeIn);
                group.alpha = 1f - easeIn;
                yield return null;
            }

            if (bannerObj != null) GameObject.Destroy(bannerObj);
        }

        /// <summary>
        /// Floating status / buff label above a board slot or commander
        /// </summary>
        private static bool ShouldSuppressFloatingStatusLabel(string label)
        {
            if (string.IsNullOrWhiteSpace(label)) return true;
            string u = label.ToUpperInvariant();

            // 1. Forbidden real-world/Pharaonic text
            if (u.Contains("PHARAOH")) return true;

            // 2. Evasion / Dodge callouts (sidestep + vanish animation speaks for itself!)
            if (u.Contains("EVAD") || u.Contains("DODGE") || u.Contains("PHASED") || u.Contains("ETHEREAL"))
                return true;

            // 3. Statuses that already have approved painted/particle VFX (#1-#5, #9-#15, #18, #24, #40)
            if (u.Contains("BURN") || u.Contains("POISON") || u.Contains("BLEED") || u.Contains("CONTAGION")
                || u.Contains("FROZEN") || u.Contains("SILENCED") || u.Contains("ROOTED")
                || u.Contains("VULNERABLE") || u.Contains("VULN") || u.Contains("WEAKENED")
                || u.Contains("2X SKILL") || u.Contains("DOUBLE STRIKE") || u.Contains("EVOLVED")
                || u.Contains("TAUNT"))
                return true;

            // 4. Redundant stat-delta & Commander HP callouts already displayed by AAA Floating Combat Numbers (#55)
            //    e.g., "+6 DEF", "-3 ATK", "+15 HP", "-12 HP 🔥", "+5 ATK / +15 DEF", "+4/+4", "FORTRESS +10 DEF"
            bool hasStatWord = u.Contains("ATK") || u.Contains("DEF") || u.Contains("HP") || u.Contains("/+");
            bool hasSignedNum = label.Contains("+") || label.Contains("-");
            if (hasStatWord && hasSignedNum
                && !u.Contains("SWAP") && !u.Contains("FLIP") && !u.Contains("DEVOUR")
                && !u.Contains("SIPHON") && !u.Contains("DISPLACED") && !u.Contains("CLEANSED")
                && !u.Contains("REVIVE"))
                return true;

            return false;
        }

        public static IEnumerator AnimateFloatingStatus(Transform canvasTransform, Vector3 worldPos, string label, Color textColor)
        {
            if (canvasTransform == null || ShouldSuppressFloatingStatusLabel(label)) yield break;

            var host = ResolveBattleOverlayParent(canvasTransform);
            var obj = new GameObject("FloatingStatus");
            obj.transform.SetParent(host, false);
            obj.transform.position = worldPos + new Vector3(0, 28f, 0);

            var rect = obj.AddComponent<RectTransform>();
            rect.sizeDelta = new Vector2(220, 44);

            var outline = obj.AddComponent<Outline>();
            outline.effectColor = Color.black;
            outline.effectDistance = new Vector2(2, 2);

            var txt = obj.AddComponent<Text>();
            txt.font = GameBootstrapper.GetFont();
            txt.fontStyle = FontStyle.Bold;
            txt.text = label;
            txt.fontSize = 19;
            txt.color = textColor;
            txt.alignment = TextAnchor.MiddleCenter;

            var group = obj.AddComponent<CanvasGroup>();

            float duration = 0.9f;
            float t = 0f;
            Vector3 startP = obj.transform.position;
            Vector3 targetP = startP + new Vector3(0, 52f, 0);

            while (t < duration)
            {
                if (obj == null) yield break;
                t += Time.deltaTime;
                float p = t / duration;
                obj.transform.position = Vector3.Lerp(startP, targetP, EaseOutQuad(p));
                group.alpha = 1f - (p * p);
                yield return null;
            }

            if (obj != null) GameObject.Destroy(obj);
        }

        public static IEnumerator AnimateFloatingHeal(Transform canvasTransform, Vector3 worldPos, int healAmount)
        {
            // Retired legacy heal popup: BattleUIManager automatically spawns a single unified AAA green Heal number
            // on Commander HP increase (preventing duplicate +HP numbers on Leech/Spells/Skills/Spirits).
            yield break;
        }

        /// <summary>
        /// Radiant expanding shockwave ring + star flash burst when a monster unleashes its Special Ability.
        /// </summary>
        public static IEnumerator AnimateAbilityShockwave(Transform canvasTransform, Transform slotTransform, Color elemColor)
        {
            if (canvasTransform == null || slotTransform == null) yield break;

            Vector3 originPos = slotTransform.position;
            var host = ResolveBattleOverlayParent(canvasTransform);

            var ringObj = new GameObject("AbilityShockwaveRing");
            ringObj.transform.SetParent(host, false);
            ringObj.transform.position = originPos;
            var ringRect = ringObj.AddComponent<RectTransform>();
            ringRect.sizeDelta = new Vector2(180f, 180f);
            var ringImg = ringObj.AddComponent<Image>();
            ringImg.sprite = GameBootstrapper.GetAbilityShockwaveRingSprite();
            ringImg.color = Color.Lerp(elemColor, Color.white, 0.35f);
            ringImg.raycastTarget = false;

            var flashObj = new GameObject("AbilityBurstFlash");
            flashObj.transform.SetParent(host, false);
            flashObj.transform.position = originPos;
            var flashRect = flashObj.AddComponent<RectTransform>();
            flashRect.sizeDelta = new Vector2(160f, 160f);
            var flashImg = flashObj.AddComponent<Image>();
            flashImg.sprite = GameBootstrapper.GetAbilityFlashCoreSprite();
            flashImg.color = Color.white;
            flashImg.raycastTarget = false;

            float duration = 0.42f;
            float t = 0f;

            while (t < duration)
            {
                if (ringObj == null || flashObj == null) yield break;
                t += Time.deltaTime;
                float p = Mathf.Clamp01(t / duration);
                float ease = EaseOutQuad(p);

                float ringScale = Mathf.Lerp(0.45f, 2.35f, ease);
                ringRect.localScale = new Vector3(ringScale, ringScale, 1f);
                ringRect.localRotation = Quaternion.Euler(0f, 0f, -p * 65f);
                Color rc = Color.Lerp(elemColor, Color.white, 0.3f);
                rc.a = (1f - p) * 0.95f;
                ringImg.color = rc;

                float flashScale = Mathf.Lerp(0.6f, 1.85f, ease);
                flashRect.localScale = new Vector3(flashScale, flashScale, 1f);
                Color fc = Color.Lerp(Color.white, elemColor, p * 0.6f);
                fc.a = Mathf.Pow(1f - p, 1.5f);
                flashImg.color = fc;

                yield return null;
            }

            GameObject.Destroy(ringObj);
            GameObject.Destroy(flashObj);
        }

        private static Shader s_cardVeilDissolveShader;
        private static Texture2D s_deathVeilSmokeTex;
        private static Texture2D s_deathAshFlakeTex;

        /// <summary>
        /// Monster Death Effect — High-Detail Veil Ash & Ember Disintegration (#83, 0% programmatic shapes, 0% white artifacts!):
        /// 1) 4-Octave Fractal Ash Erosion (0.06-0.78s): Card art & frame crumble organically from edges + bottom-up into
        ///    dark obsidian ash with a razor-fine antique-gold/elemental ember hairline (zero blurry blob, zero white glow).
        /// 2) 32 Tumbling Painted Ash & Ember Flakes: Spawn progressively along the eroding card body and drift upward on wind.
        /// 3) 6 Sculpted Alpha-Blended Veil Smoke Ribbons (vfx_death_veil_smoke.png): Deep shadow-slate & cool silver-ash plumes.
        /// 4) 14 Delicate Rising Spirit Motes: Tiny luminous pale-gold/elemental soul sparks ascending cleanly as the card vanishes.
        /// </summary>
        public static IEnumerator AnimateMonsterDeath(
            GameObject deathCardVisual,
            Transform vfxParent,
            Vector3 worldPos,
            Color elemColor,
            float duration = 1.05f,
            Action onCleanup = null)
        {
            duration = Mathf.Clamp(duration, 0.85f, 1.25f);
            Transform layer = (deathCardVisual != null && deathCardVisual.transform.parent != null)
                ? deathCardVisual.transform.parent
                : vfxParent;
            if (layer == null)
            {
                if (deathCardVisual != null) GameObject.Destroy(deathCardVisual);
                onCleanup?.Invoke();
                yield break;
            }

            if (s_cardVeilDissolveShader == null)
                s_cardVeilDissolveShader = Resources.Load<Shader>("Shaders/CardVeilDissolveUI") ?? Shader.Find("UI/CardVeilDissolve");
            if (s_deathVeilSmokeTex == null)
                s_deathVeilSmokeTex = Resources.Load<Texture2D>("StatusVFX/vfx_death_veil_smoke");
            if (s_deathAshFlakeTex == null)
                s_deathAshFlakeTex = Resources.Load<Texture2D>("StatusVFX/vfx_card_burn_char_frame");
            if (s_mistSmokeAtlasTex == null)
                s_mistSmokeAtlasTex = Resources.Load<Texture2D>("StatusVFX/vfx_status_particle_atlas");

            Material dissolveMat = null;
            var textGraphics = new List<Text>();
            var textBaseAlpha = new List<float>();

            // Warm antique-gold / cool silver-elemental ember rim (controlled brightness, never white blowout!)
            Color emberRimColor = Color.Lerp(new Color(0.94f, 0.78f, 0.50f, 1f), elemColor, 0.30f);
            Color soulMoteColor = Color.Lerp(new Color(0.98f, 0.88f, 0.62f, 1f), elemColor, 0.32f);

            if (deathCardVisual != null)
            {
                deathCardVisual.transform.position = worldPos;
                var cgGhost = deathCardVisual.GetComponent<CanvasGroup>();
                if (cgGhost == null) cgGhost = deathCardVisual.AddComponent<CanvasGroup>();
                cgGhost.blocksRaycasts = false;
                cgGhost.interactable = false;
                cgGhost.alpha = 1f;

                // Strip root backing panel, VisualRoot backing panel, & all Outlines so ZERO extra box ever renders!
                var rootBgImg = deathCardVisual.GetComponent<Image>();
                if (rootBgImg != null) rootBgImg.enabled = false;
                Transform visTr = deathCardVisual.transform.Find("VisualRoot");
                if (visTr != null)
                {
                    var visBg = visTr.GetComponent<Image>();
                    if (visBg != null) visBg.enabled = false;
                    var visRt = visTr as RectTransform;
                    if (visRt != null) visRt.sizeDelta = new Vector2(148f, 184f);
                }
                foreach (var ol in deathCardVisual.GetComponentsInChildren<Outline>(true))
                {
                    if (ol != null) ol.enabled = false;
                }

                if (s_cardVeilDissolveShader != null)
                {
                    dissolveMat = new Material(s_cardVeilDissolveShader);
                    dissolveMat.hideFlags = HideFlags.HideAndDontSave;
                    dissolveMat.SetFloat("_Dissolve", 0f);
                    dissolveMat.SetColor("_EdgeColor", emberRimColor);
                    dissolveMat.SetColor("_AshColor", new Color(0.06f, 0.07f, 0.10f, 1f));
                    dissolveMat.SetFloat("_Seed", UnityEngine.Random.Range(0f, 40f));
                }

                foreach (var g in deathCardVisual.GetComponentsInChildren<Graphic>(true))
                {
                    if (g == null || !g.enabled) continue;
                    g.raycastTarget = false;
                    if (g is Text txt)
                    {
                        textGraphics.Add(txt);
                        textBaseAlpha.Add(txt.color.a);
                    }
                    else if (dissolveMat != null && (g is Image || g is RawImage))
                    {
                        // Only apply dissolve to visible card art / frame / emblem layers
                        if (g.color.a > 0.02f) g.material = dissolveMat;
                    }
                }
            }

            // Root VFX container strictly ON TOP of the disintegrating card
            var fxRoot = new GameObject("DeathVeilDisintegrationVFX", typeof(RectTransform), typeof(CanvasGroup));
            fxRoot.transform.SetParent(layer, false);
            fxRoot.transform.position = worldPos;
            fxRoot.transform.SetAsLastSibling();
            var fxCg = fxRoot.GetComponent<CanvasGroup>();
            fxCg.blocksRaycasts = false;
            fxCg.interactable = false;

            Material addMat = MonsterCardGame.UI.VFX.CardStatusParticleVFX.GetAdditiveUIMaterial();

            // 1. Sculpted Alpha-Blended Veil Smoke Ribbons (6 plumes from vfx_death_veil_smoke.png — ZERO white additive wash!)
            const int smokeCount = 6;
            var smokeRts = new RectTransform[smokeCount];
            var smokeImgs = new RawImage[smokeCount];
            var smokeStart = new Vector2[smokeCount];
            var smokeDrift = new Vector2[smokeCount];
            var smokeBaseSz = new float[smokeCount];
            var smokeStartRot = new float[smokeCount];
            var smokeRotVel = new float[smokeCount];
            var smokeDelay = new float[smokeCount];
            var smokeCols = new Color[smokeCount];
            var smokePeakAlpha = new float[smokeCount];
            Texture2D veilSmokeTex = s_deathVeilSmokeTex != null ? s_deathVeilSmokeTex : s_mistSmokeAtlasTex;
            Rect smokeUv = s_deathVeilSmokeTex != null
                ? new Rect(0f, 0f, 1f, 1f)
                : new Rect(0.258f, 0.006f, 0.234f, 0.321f);

            if (veilSmokeTex != null)
            {
                for (int i = 0; i < smokeCount; i++)
                {
                    var sObj = new GameObject($"DeathVeilSmoke_{i}", typeof(RectTransform), typeof(RawImage));
                    sObj.transform.SetParent(fxRoot.transform, false);
                    var rt = sObj.GetComponent<RectTransform>();
                    rt.anchorMin = new Vector2(0.5f, 0.5f);
                    rt.anchorMax = new Vector2(0.5f, 0.5f);
                    rt.pivot = new Vector2(0.5f, 0.5f);

                    bool isDarkShadow = (i % 2 == 0);
                    float sideX = (i < 4)
                        ? ((i % 2 == 0 ? -1f : 1f) * UnityEngine.Random.Range(26f, 52f))
                        : UnityEngine.Random.Range(-18f, 18f);
                    float startY = Mathf.Lerp(-58f, 14f, i / (float)(smokeCount - 1)) + UnityEngine.Random.Range(-10f, 10f);

                    smokeStart[i] = new Vector2(sideX, startY);
                    smokeDrift[i] = new Vector2(
                        -sideX * 0.16f + UnityEngine.Random.Range(-16f, 22f),
                        UnityEngine.Random.Range(72f, 128f));
                    smokeBaseSz[i] = isDarkShadow ? UnityEngine.Random.Range(86f, 114f) : UnityEngine.Random.Range(68f, 92f);
                    smokeStartRot[i] = UnityEngine.Random.Range(-14f, 14f);
                    smokeRotVel[i] = UnityEngine.Random.Range(-16f, 16f);
                    smokeDelay[i] = 0.04f + i * 0.055f;

                    smokeCols[i] = isDarkShadow
                        ? Color.Lerp(new Color(0.08f, 0.09f, 0.14f, 1f), elemColor, 0.08f)
                        : Color.Lerp(new Color(0.52f, 0.56f, 0.64f, 1f), elemColor, 0.16f);
                    smokePeakAlpha[i] = isDarkShadow ? 0.68f : 0.44f;

                    rt.anchoredPosition = smokeStart[i];
                    rt.sizeDelta = new Vector2(smokeBaseSz[i], smokeBaseSz[i] * 1.15f);
                    rt.localRotation = Quaternion.Euler(0f, 0f, smokeStartRot[i]);
                    rt.localScale = new Vector3((i % 2 == 0) ? 1f : -1f, 1f, 1f);

                    var img = sObj.GetComponent<RawImage>();
                    img.texture = veilSmokeTex;
                    img.uvRect = smokeUv;
                    img.color = new Color(smokeCols[i].r, smokeCols[i].g, smokeCols[i].b, 0f);
                    img.raycastTarget = false;
                    // Strictly standard alpha-blend (no additive) so smoke looks dark & atmospheric, NEVER white!
                    smokeRts[i] = rt;
                    smokeImgs[i] = img;
                }
            }

            // 2. 32 Tumbling Painted Ash & Ember Flakes detaching progressively from the eroding card body!
            const int flakeCount = 32;
            var flakeRts = new RectTransform[flakeCount];
            var flakeImgs = new RawImage[flakeCount];
            var flakeStart = new Vector2[flakeCount];
            var flakeVel = new Vector2[flakeCount];
            var flakeSize = new Vector2[flakeCount];
            var flakeRot0 = new float[flakeCount];
            var flakeRotVel = new float[flakeCount];
            var flakeDelay = new float[flakeCount];
            var flakeLife = new float[flakeCount];
            var flakeIsEmber = new bool[flakeCount];
            var flakeCols = new Color[flakeCount];

            // Painted jagged charred-flake crops from vfx_card_burn_char_frame.png (fallback: mist atlas)
            Texture2D flakeTex = s_deathAshFlakeTex != null ? s_deathAshFlakeTex : s_mistSmokeAtlasTex;
            Rect[] flakeUvs = s_deathAshFlakeTex != null
                ? new Rect[]
                {
                    new Rect(0.11f, 0.42f, 0.08f, 0.08f),
                    new Rect(0.81f, 0.36f, 0.08f, 0.09f),
                    new Rect(0.32f, 0.85f, 0.09f, 0.07f),
                    new Rect(0.54f, 0.08f, 0.09f, 0.07f),
                    new Rect(0.13f, 0.22f, 0.07f, 0.09f),
                    new Rect(0.82f, 0.62f, 0.08f, 0.08f)
                }
                : new Rect[] { new Rect(0.258f, 0.006f, 0.234f, 0.321f) };

            if (flakeTex != null)
            {
                for (int i = 0; i < flakeCount; i++)
                {
                    var fObj = new GameObject($"DeathAshFlake_{i}", typeof(RectTransform), typeof(RawImage));
                    fObj.transform.SetParent(fxRoot.transform, false);
                    var rt = fObj.GetComponent<RectTransform>();
                    rt.anchorMin = new Vector2(0.5f, 0.5f);
                    rt.anchorMax = new Vector2(0.5f, 0.5f);
                    rt.pivot = new Vector2(0.5f, 0.5f);

                    // Progressive spawn from bottom/edges inward matching the shader's erosion wave!
                    float waveFrac = i / (float)flakeCount;
                    float fx = UnityEngine.Random.Range(-64f, 64f);
                    float fy = Mathf.Lerp(-82f, 76f, waveFrac) + UnityEngine.Random.Range(-14f, 14f);
                    flakeStart[i] = new Vector2(fx, fy);

                    // Wind-swept upward-right gentle drift + varied lift speed
                    flakeVel[i] = new Vector2(
                        UnityEngine.Random.Range(-22f, 42f),
                        UnityEngine.Random.Range(68f, 154f));

                    bool isEmber = (i % 3 == 0);
                    flakeIsEmber[i] = isEmber;
                    float w = isEmber ? UnityEngine.Random.Range(6f, 11f) : UnityEngine.Random.Range(8f, 16f);
                    float h = w * UnityEngine.Random.Range(0.55f, 1.35f);
                    flakeSize[i] = new Vector2(w, h);
                    flakeRot0[i] = UnityEngine.Random.Range(0f, 360f);
                    flakeRotVel[i] = UnityEngine.Random.Range(-240f, 240f);
                    flakeDelay[i] = 0.08f + waveFrac * 0.48f + UnityEngine.Random.Range(0f, 0.05f);
                    flakeLife[i] = UnityEngine.Random.Range(0.42f, 0.66f);

                    flakeCols[i] = isEmber
                        ? Color.Lerp(emberRimColor, new Color(1.0f, 0.62f, 0.24f, 1f), 0.35f)
                        : new Color(0.11f, 0.12f, 0.16f, 1f);

                    rt.anchoredPosition = flakeStart[i];
                    rt.sizeDelta = flakeSize[i];
                    rt.localRotation = Quaternion.Euler(0f, 0f, flakeRot0[i]);

                    var img = fObj.GetComponent<RawImage>();
                    img.texture = flakeTex;
                    img.uvRect = flakeUvs[i % flakeUvs.Length];
                    img.color = new Color(flakeCols[i].r, flakeCols[i].g, flakeCols[i].b, 0f);
                    img.raycastTarget = false;
                    if (isEmber && addMat != null) img.material = addMat;
                    flakeRts[i] = rt;
                    flakeImgs[i] = img;
                }
            }

            // 3. 14 Delicate Rising Spectral Spirit Motes (tiny crisp embers/soul sparks, Tile 6)
            const int moteCount = 14;
            var moteRts = new RectTransform[moteCount];
            var moteImgs = new RawImage[moteCount];
            var moteStart = new Vector2[moteCount];
            var moteDrift = new Vector2[moteCount];
            var moteBaseSz = new float[moteCount];
            var moteDelay = new float[moteCount];
            var moteCols = new Color[moteCount];
            Rect moteUv = new Rect(0.508f, 0.339f, 0.234f, 0.322f);

            if (s_mistSmokeAtlasTex != null)
            {
                for (int i = 0; i < moteCount; i++)
                {
                    var mObj = new GameObject($"DeathSoulMote_{i}", typeof(RectTransform), typeof(RawImage));
                    mObj.transform.SetParent(fxRoot.transform, false);
                    var rt = mObj.GetComponent<RectTransform>();
                    rt.anchorMin = new Vector2(0.5f, 0.5f);
                    rt.anchorMax = new Vector2(0.5f, 0.5f);
                    rt.pivot = new Vector2(0.5f, 0.5f);

                    moteStart[i] = new Vector2(UnityEngine.Random.Range(-58f, 58f), UnityEngine.Random.Range(-74f, 48f));
                    moteDrift[i] = new Vector2(UnityEngine.Random.Range(-18f, 34f), UnityEngine.Random.Range(95f, 185f));
                    moteBaseSz[i] = UnityEngine.Random.Range(6f, 13f);
                    moteDelay[i] = 0.10f + i * 0.032f;
                    moteCols[i] = (i % 3 == 0)
                        ? Color.Lerp(emberRimColor, Color.white, 0.25f)
                        : soulMoteColor;

                    rt.anchoredPosition = moteStart[i];
                    rt.sizeDelta = new Vector2(moteBaseSz[i], moteBaseSz[i]);

                    var img = mObj.GetComponent<RawImage>();
                    img.texture = s_mistSmokeAtlasTex;
                    img.uvRect = moteUv;
                    img.color = new Color(moteCols[i].r, moteCols[i].g, moteCols[i].b, 0f);
                    img.raycastTarget = false;
                    if (addMat != null) img.material = addMat;
                    moteRts[i] = rt;
                    moteImgs[i] = img;
                }
            }

            CanvasGroup cardCg = deathCardVisual != null ? deathCardVisual.GetComponent<CanvasGroup>() : null;
            Vector3 deathBaseScale = deathCardVisual != null ? deathCardVisual.transform.localScale : Vector3.one;
            float t = 0f;
            float dissolveStart = 0.06f;
            float dissolveEnd = duration * 0.74f;

            while (t < duration)
            {
                t += Mathf.Min(Time.unscaledDeltaTime, 0.05f);

                // Dying Card Ghost: Brief impact tremor -> crisp fractal ash disintegration + gentle upward pull
                if (deathCardVisual != null)
                {
                    float dp = Mathf.Clamp01((t - dissolveStart) / Mathf.Max(0.18f, dissolveEnd - dissolveStart));
                    float dEase = dp * dp * (3f - 2f * dp);

                    float shakeX = (t < 0.12f) ? Mathf.Sin(t * 74f) * 3.8f * (1f - t / 0.12f) : 0f;
                    deathCardVisual.transform.position = worldPos + new Vector3(shakeX, dEase * 20f, 0f);
                    float sc = Mathf.Lerp(1.00f, 0.95f, dEase);
                    deathCardVisual.transform.localScale = deathBaseScale * sc;

                    if (dissolveMat != null)
                    {
                        dissolveMat.SetFloat("_Dissolve", dEase);
                    }
                    else if (cardCg != null)
                    {
                        cardCg.alpha = Mathf.Pow(1f - dEase, 1.3f);
                    }

                    // Fade card numerals quickly as the ash creeps inward
                    float textFade = Mathf.Clamp01(1f - dp * 1.85f);
                    for (int i = 0; i < textGraphics.Count; i++)
                    {
                        if (textGraphics[i] != null)
                        {
                            Color tc = textGraphics[i].color;
                            tc.a = textBaseAlpha[i] * textFade;
                            textGraphics[i].color = tc;
                        }
                    }

                    if (dp >= 1f && deathCardVisual.activeSelf)
                    {
                        deathCardVisual.SetActive(false);
                    }
                }

                // 1. Alpha-blended veil smoke ribbons
                if (veilSmokeTex != null)
                {
                    float smokeLife = duration * 0.78f;
                    for (int i = 0; i < smokeCount; i++)
                    {
                        if (smokeRts[i] == null) continue;
                        float sp = Mathf.Clamp01((t - smokeDelay[i]) / smokeLife);
                        if (sp <= 0f || sp >= 1f)
                        {
                            smokeImgs[i].color = new Color(smokeCols[i].r, smokeCols[i].g, smokeCols[i].b, 0f);
                            continue;
                        }
                        float ease = EaseOutQuad(sp);
                        float curlX = Mathf.Sin(sp * 5.0f + i * 1.4f) * 10f;
                        smokeRts[i].anchoredPosition = smokeStart[i] + smokeDrift[i] * ease + new Vector2(curlX, 0f);
                        float szW = smokeBaseSz[i] * Mathf.Lerp(0.68f, 1.38f, ease);
                        float szH = szW * Mathf.Lerp(1.08f, 1.38f, ease);
                        smokeRts[i].sizeDelta = new Vector2(szW, szH);
                        smokeRts[i].localRotation = Quaternion.Euler(0f, 0f, smokeStartRot[i] + smokeRotVel[i] * sp);

                        float aEnv = sp < 0.22f ? (sp / 0.22f) : Mathf.Pow(1f - (sp - 0.22f) / 0.78f, 1.35f);
                        smokeImgs[i].color = new Color(smokeCols[i].r, smokeCols[i].g, smokeCols[i].b, smokePeakAlpha[i] * aEnv);
                    }
                }

                // 2. Tumbling painted ash & ember flakes detaching along the dissolve wave
                if (flakeTex != null)
                {
                    for (int i = 0; i < flakeCount; i++)
                    {
                        if (flakeRts[i] == null) continue;
                        float fp = Mathf.Clamp01((t - flakeDelay[i]) / flakeLife[i]);
                        if (fp <= 0f || fp >= 1f)
                        {
                            flakeImgs[i].color = new Color(flakeCols[i].r, flakeCols[i].g, flakeCols[i].b, 0f);
                            continue;
                        }
                        float ease = EaseOutQuad(fp);
                        float flutterX = Mathf.Sin(fp * 9.5f + i * 1.9f) * 9.0f;
                        flakeRts[i].anchoredPosition = flakeStart[i] + flakeVel[i] * ease + new Vector2(flutterX, 0f);
                        flakeRts[i].localRotation = Quaternion.Euler(0f, 0f, flakeRot0[i] + flakeRotVel[i] * fp);
                        // Flakes tumble (slight 3D perspective flip on scaleX) & shrink gently into dust
                        float tumbleX = Mathf.Cos(fp * 7.2f + i) * 0.55f + 0.45f;
                        float sc = Mathf.Lerp(1.05f, 0.25f, fp);
                        flakeRts[i].localScale = new Vector3(sc * Mathf.Max(0.28f, tumbleX), sc, 1f);

                        float aEnv = fp < 0.14f ? (fp / 0.14f) : Mathf.Pow(1f - (fp - 0.14f) / 0.86f, 1.35f);
                        float peakA = flakeIsEmber[i] ? 0.92f : 0.88f;
                        flakeImgs[i].color = new Color(flakeCols[i].r, flakeCols[i].g, flakeCols[i].b, peakA * aEnv);
                    }
                }

                // 3. Delicate rising spirit motes
                if (s_mistSmokeAtlasTex != null)
                {
                    float moteLife = duration * 0.70f;
                    for (int i = 0; i < moteCount; i++)
                    {
                        if (moteRts[i] == null) continue;
                        float mp = Mathf.Clamp01((t - moteDelay[i]) / moteLife);
                        if (mp <= 0f || mp >= 1f)
                        {
                            moteImgs[i].color = new Color(moteCols[i].r, moteCols[i].g, moteCols[i].b, 0f);
                            continue;
                        }
                        float ease = EaseOutQuad(mp);
                        float sway = Mathf.Sin(mp * 8.0f + i * 1.6f) * 10f;
                        moteRts[i].anchoredPosition = moteStart[i] + moteDrift[i] * ease + new Vector2(sway, 0f);
                        float sc = Mathf.Lerp(0.85f, 0.18f, mp);
                        moteRts[i].localScale = new Vector3(sc, sc, 1f);
                        float aEnv = mp < 0.16f ? (mp / 0.16f) : Mathf.Pow(1f - (mp - 0.16f) / 0.84f, 1.25f);
                        moteImgs[i].color = new Color(moteCols[i].r, moteCols[i].g, moteCols[i].b, 0.88f * aEnv);
                    }
                }

                yield return null;
            }

            if (deathCardVisual != null) GameObject.Destroy(deathCardVisual);
            if (fxRoot != null) GameObject.Destroy(fxRoot);
            if (dissolveMat != null) UnityEngine.Object.Destroy(dissolveMat);

            onCleanup?.Invoke();
        }

        private static Texture2D s_cardBurnCharFrameTex;

        /// <summary>
        /// Cinematic 3-phase graphic Card Incineration animation for Enemy Sacrifice & Overdraw (>7 cards) burns:
        /// 1) Edge Ignition (0.00-0.20s): Painted charred-ember frame ignites around the card with trembling heat + rising flames.
        /// 2) Bottom-to-Top Consumption (0.20-0.74s): RectMask2D eats the card upward while roaring painted flames march along the burn line and the card chars dark ember-ash.
        /// 3) Rising Ash & Embers (0.74-1.08s): Final glowing embers & sparks drift upward cleanly and dissolve.
        /// </summary>
        public static IEnumerator AnimateCardIncineration(
            GameObject burnCardVisual,
            Transform fxLayer,
            Vector3 worldPos,
            Action onComplete = null)
        {
            Transform layer = fxLayer != null ? fxLayer : (burnCardVisual != null ? burnCardVisual.transform.parent : null);
            if (layer == null)
            {
                if (burnCardVisual != null) GameObject.Destroy(burnCardVisual);
                onComplete?.Invoke();
                yield break;
            }

            if (s_cardBurnCharFrameTex == null)
                s_cardBurnCharFrameTex = Resources.Load<Texture2D>("StatusVFX/vfx_card_burn_char_frame");

            var rootObj = new GameObject("CardIncinerationRoot");
            rootObj.transform.SetParent(layer, false);
            var rootRt = rootObj.AddComponent<RectTransform>();
            rootRt.anchorMin = new Vector2(0.5f, 0.5f);
            rootRt.anchorMax = new Vector2(0.5f, 0.5f);
            rootRt.pivot = new Vector2(0.5f, 0.5f);
            Vector2 cardSize = new Vector2(138f, 182f);
            if (burnCardVisual != null)
            {
                var bRt = burnCardVisual.GetComponent<RectTransform>();
                if (bRt != null && bRt.rect.width > 20f && bRt.rect.height > 20f)
                    cardSize = new Vector2(bRt.rect.width, bRt.rect.height);
            }
            rootRt.sizeDelta = cardSize;
            rootObj.transform.position = worldPos;

            var clipObj = new GameObject("BurnClipMask");
            clipObj.transform.SetParent(rootObj.transform, false);
            var clipRt = clipObj.AddComponent<RectTransform>();
            clipRt.anchorMin = Vector2.zero;
            clipRt.anchorMax = Vector2.one;
            clipRt.offsetMin = Vector2.zero;
            clipRt.offsetMax = Vector2.zero;
            clipObj.AddComponent<RectMask2D>();

            var cardHolder = new GameObject("CardHolder");
            cardHolder.transform.SetParent(clipObj.transform, false);
            var chRt = cardHolder.AddComponent<RectTransform>();
            chRt.anchorMin = new Vector2(0.5f, 1.0f);
            chRt.anchorMax = new Vector2(0.5f, 1.0f);
            chRt.pivot = new Vector2(0.5f, 1.0f);
            chRt.anchoredPosition = Vector2.zero;
            chRt.sizeDelta = cardSize;

            if (burnCardVisual != null)
            {
                burnCardVisual.transform.SetParent(cardHolder.transform, false);
                var bRt = burnCardVisual.GetComponent<RectTransform>();
                if (bRt != null)
                {
                    bRt.anchorMin = new Vector2(0.5f, 0.5f);
                    bRt.anchorMax = new Vector2(0.5f, 0.5f);
                    bRt.pivot = new Vector2(0.5f, 0.5f);
                    bRt.anchoredPosition = Vector2.zero;
                    bRt.localScale = Vector3.one;
                    bRt.localRotation = Quaternion.identity;
                }
            }

            RawImage charFrameImg = null;
            if (s_cardBurnCharFrameTex != null)
            {
                var charObj = new GameObject("CharredBurnFrame");
                charObj.transform.SetParent(cardHolder.transform, false);
                var cfRt = charObj.AddComponent<RectTransform>();
                cfRt.anchorMin = new Vector2(0.5f, 0.5f);
                cfRt.anchorMax = new Vector2(0.5f, 0.5f);
                cfRt.anchoredPosition = Vector2.zero;
                cfRt.sizeDelta = new Vector2(cardSize.x * 1.24f, cardSize.y * 1.22f);
                charFrameImg = charObj.AddComponent<RawImage>();
                charFrameImg.texture = s_cardBurnCharFrameTex;
                charFrameImg.color = new Color(1f, 1f, 1f, 0f);
                charFrameImg.raycastTarget = false;
            }

            var fireObj = new GameObject("CardIncinerateFireVFX");
            fireObj.transform.SetParent(rootObj.transform, false);
            var fRt = fireObj.AddComponent<RectTransform>();
            fRt.anchorMin = new Vector2(0.5f, 0.5f);
            fRt.anchorMax = new Vector2(0.5f, 0.5f);
            fRt.anchoredPosition = Vector2.zero;
            fRt.sizeDelta = new Vector2(cardSize.x * 1.5f, cardSize.y * 1.6f);
            var fireVfx = fireObj.AddComponent<MonsterCardGame.UI.VFX.CardStatusParticleVFX>();
            fireVfx.incinerateLineY = -cardSize.y * 0.48f;
            fireVfx.incinerateEmitScale = 1f;
            fireVfx.Configure(MonsterCardGame.UI.VFX.CardStatusParticleVFX.EffectKind.CardIncinerate);

            Graphic[] cardGraphics = burnCardVisual != null
                ? burnCardVisual.GetComponentsInChildren<Graphic>(true)
                : new Graphic[0];
            Color[] baseColors = new Color[cardGraphics.Length];
            for (int i = 0; i < cardGraphics.Length; i++)
                baseColors[i] = cardGraphics[i] != null ? cardGraphics[i].color : Color.white;

            const float igniteDur = 0.20f;
            const float consumeEnd = 0.74f;
            const float totalDur = 1.08f;
            float tiltTarget = (UnityEngine.Random.value < 0.5f ? -1f : 1f) * UnityEngine.Random.Range(4f, 7f);

            float t = 0f;
            while (t < totalDur && rootObj != null)
            {
                t += Mathf.Min(Time.deltaTime, 0.05f);

                if (t < igniteDur)
                {
                    float u = Mathf.Clamp01(t / igniteDur);
                    float shakeX = Mathf.Sin(t * 74f) * 4.5f * (1f - u * 0.35f);
                    rootObj.transform.position = worldPos + new Vector3(shakeX, u * 16f, 0f);
                    float sc = Mathf.Lerp(1.0f, 1.06f, EaseOutQuad(u));
                    rootRt.localScale = new Vector3(sc, sc, 1f);
                    if (charFrameImg != null) charFrameImg.color = new Color(1f, 1f, 1f, u);
                    fireVfx.incinerateLineY = -cardSize.y * 0.46f;
                    fireVfx.incinerateEmitScale = Mathf.Lerp(0.75f, 1.15f, u);

                    Color heat = Color.Lerp(Color.white, new Color(1.0f, 0.58f, 0.22f, 1f), u * 0.65f);
                    for (int i = 0; i < cardGraphics.Length; i++)
                        if (cardGraphics[i] != null) cardGraphics[i].color = baseColors[i] * heat;
                }
                else if (t < consumeEnd)
                {
                    float u = Mathf.Clamp01((t - igniteDur) / (consumeEnd - igniteDur));
                    float ease = u * u * (3f - 2f * u);
                    rootObj.transform.position = worldPos + new Vector3(0f, 16f + ease * 26f, 0f);
                    rootRt.localRotation = Quaternion.Euler(0f, 0f, tiltTarget * ease);
                    float sc = Mathf.Lerp(1.06f, 0.92f, ease);
                    rootRt.localScale = new Vector3(sc, sc, 1f);

                    clipRt.offsetMin = new Vector2(0f, ease * cardSize.y);
                    fireVfx.incinerateLineY = Mathf.Lerp(-cardSize.y * 0.46f, cardSize.y * 0.52f, ease);
                    fireVfx.incinerateEmitScale = 1.0f;

                    if (charFrameImg != null)
                        charFrameImg.color = new Color(1f, Mathf.Lerp(1f, 0.65f, u), Mathf.Lerp(1f, 0.35f, u), 1f);

                    Color charCol = Color.Lerp(new Color(1.0f, 0.58f, 0.22f, 1f), new Color(0.24f, 0.11f, 0.08f, 1f), u);
                    for (int i = 0; i < cardGraphics.Length; i++)
                        if (cardGraphics[i] != null) cardGraphics[i].color = baseColors[i] * charCol;
                }
                else
                {
                    clipRt.offsetMin = new Vector2(0f, cardSize.y + 4f);
                    if (clipObj.activeSelf) clipObj.SetActive(false);
                    fireVfx.incinerateEmitScale = 0f;
                }

                yield return null;
            }

            if (rootObj != null) GameObject.Destroy(rootObj);
            onComplete?.Invoke();
        }

        /// <summary>
        /// Magical Battlefield Mirage Effect clipped cleanly inside CenterBattleBoard (1200x688)
        /// when activating a Spell card. Transforms the arena with flowing iridescent caustic ripples,
        /// refractive prism sweep waves, and rising shimmering haze wisps without resizing arena_ground.
        /// </summary>
        public static IEnumerator AnimateBattlefieldMirage(RectTransform battleBoardRect, Color elemColor, float duration = 1.55f)
        {
            if (battleBoardRect == null) yield break;

            // Lower Floor Mirage Layer (sits right above ArenaBackground / Video and beneath battle slots)
            var floorOverlay = new GameObject("SpellMirageFloorOverlay");
            floorOverlay.transform.SetParent(battleBoardRect, false);
            int targetIdx = Mathf.Min(2, battleBoardRect.childCount - 1);
            floorOverlay.transform.SetSiblingIndex(targetIdx);
            var fRect = floorOverlay.AddComponent<RectTransform>();
            fRect.anchorMin = Vector2.zero;
            fRect.anchorMax = Vector2.one;
            fRect.offsetMin = Vector2.zero;
            fRect.offsetMax = Vector2.zero;
            var fMask = floorOverlay.AddComponent<RectMask2D>();
            var fCg = floorOverlay.AddComponent<CanvasGroup>();
            fCg.blocksRaycasts = false;
            fCg.interactable = false;

            // Upper Air Refraction Mirage Glint (subtle translucent shimmer over arena air)
            var airOverlay = new GameObject("SpellMirageAirOverlay");
            airOverlay.transform.SetParent(battleBoardRect, false);
            airOverlay.transform.SetAsLastSibling();
            var aRect = airOverlay.AddComponent<RectTransform>();
            aRect.anchorMin = Vector2.zero;
            aRect.anchorMax = Vector2.one;
            aRect.offsetMin = Vector2.zero;
            aRect.offsetMax = Vector2.zero;
            airOverlay.AddComponent<RectMask2D>();
            var aCg = airOverlay.AddComponent<CanvasGroup>();
            aCg.blocksRaycasts = false;
            aCg.interactable = false;

            Color mirageCyan = new Color(0.42f, 0.88f, 1.0f);
            Color mirageViolet = new Color(0.72f, 0.50f, 1.0f);
            Color primaryMirage = Color.Lerp(mirageCyan, elemColor, 0.44f);
            Color secondaryMirage = Color.Lerp(mirageViolet, elemColor, 0.36f);

            // 1. Ethereal base atmosphere haze tint on floor
            var washObj = new GameObject("MirageBaseWash");
            washObj.transform.SetParent(floorOverlay.transform, false);
            var washRect = washObj.AddComponent<RectTransform>();
            washRect.anchorMin = Vector2.zero;
            washRect.anchorMax = Vector2.one;
            washRect.offsetMin = Vector2.zero;
            washRect.offsetMax = Vector2.zero;
            var washImg = washObj.AddComponent<Image>();
            washImg.color = new Color(primaryMirage.r, primaryMirage.g, primaryMirage.b, 0f);
            washImg.raycastTarget = false;

            Sprite rippleSprite = GameBootstrapper.GetMirageRippleSprite();
            Sprite sweepSprite = GameBootstrapper.GetMirageWaveSweepSprite();
            Sprite flareSprite = GameBootstrapper.GetAbilityFlashCoreSprite();
            Sprite glowSprite = GameBootstrapper.GetCircularBlueFlareSprite();

            // 2. Twin undulating caustic mirage layers gliding in opposing directions
            var veilAObj = new GameObject("MirageRippleVeilA");
            veilAObj.transform.SetParent(floorOverlay.transform, false);
            var veilARect = veilAObj.AddComponent<RectTransform>();
            veilARect.anchorMin = new Vector2(0.5f, 0.5f);
            veilARect.anchorMax = new Vector2(0.5f, 0.5f);
            veilARect.sizeDelta = new Vector2(1680f, 820f);
            var veilAImg = veilAObj.AddComponent<Image>();
            veilAImg.sprite = rippleSprite;
            veilAImg.color = primaryMirage;
            veilAImg.raycastTarget = false;

            var veilBObj = new GameObject("MirageRippleVeilB");
            veilBObj.transform.SetParent(floorOverlay.transform, false);
            var veilBRect = veilBObj.AddComponent<RectTransform>();
            veilBRect.anchorMin = new Vector2(0.5f, 0.5f);
            veilBRect.anchorMax = new Vector2(0.5f, 0.5f);
            veilBRect.sizeDelta = new Vector2(1680f, 820f);
            var veilBImg = veilBObj.AddComponent<Image>();
            veilBImg.sprite = rippleSprite;
            veilBImg.color = secondaryMirage;
            veilBImg.raycastTarget = false;

            // 3. Diagonal Luminous Refractive Mirage Wave sweeping smoothly across air
            var sweepObj = new GameObject("MirageRefractionSweep");
            sweepObj.transform.SetParent(airOverlay.transform, false);
            var sweepRect = sweepObj.AddComponent<RectTransform>();
            sweepRect.anchorMin = new Vector2(0.5f, 0.5f);
            sweepRect.anchorMax = new Vector2(0.5f, 0.5f);
            sweepRect.sizeDelta = new Vector2(460f, 920f);
            sweepRect.localRotation = Quaternion.Euler(0f, 0f, -12f);
            var sweepImg = sweepObj.AddComponent<Image>();
            sweepImg.sprite = sweepSprite;
            sweepImg.color = Color.Lerp(primaryMirage, Color.white, 0.45f);
            sweepImg.raycastTarget = false;

            // 4. 14 Floating Mirage Heat/Mana Wisps ascending over the battlefield
            const int wispCount = 14;
            var wisps = new RectTransform[wispCount];
            var wispImgs = new Image[wispCount];
            var wispBase = new Vector2[wispCount];
            var wispPhase = new float[wispCount];
            for (int i = 0; i < wispCount; i++)
            {
                var wObj = new GameObject($"MirageWisp_{i}");
                wObj.transform.SetParent((i % 2 == 0) ? floorOverlay.transform : airOverlay.transform, false);
                var wRect = wObj.AddComponent<RectTransform>();
                wRect.anchorMin = new Vector2(0.5f, 0.5f);
                wRect.anchorMax = new Vector2(0.5f, 0.5f);
                float size = UnityEngine.Random.Range(32f, 82f);
                wRect.sizeDelta = new Vector2(size, size);
                var wImg = wObj.AddComponent<Image>();
                wImg.sprite = (i % 3 == 0) ? flareSprite : glowSprite;
                wImg.color = (i % 2 == 0) ? primaryMirage : secondaryMirage;
                wImg.raycastTarget = false;

                wispBase[i] = new Vector2(
                    UnityEngine.Random.Range(-540f, 540f),
                    UnityEngine.Random.Range(-290f, 220f));
                wispPhase[i] = UnityEngine.Random.Range(0f, Mathf.PI * 2f);
                wisps[i] = wRect;
                wispImgs[i] = wImg;
            }

            float t = 0f;
            while (t < duration && battleBoardRect != null)
            {
                t += Mathf.Min(Time.deltaTime, 0.05f);
                float p = Mathf.Clamp01(t / duration);

                // Smooth envelope: quick shimmering entrance -> dreamy wave sustain -> soft fade out
                float envelope = Mathf.Sin(p * Mathf.PI);
                float sustainEnv = Mathf.Clamp01(p / 0.18f) * Mathf.Clamp01((1f - p) / 0.34f);

                if (washImg != null)
                {
                    Color wc = Color.Lerp(primaryMirage, secondaryMirage, 0.5f + 0.5f * Mathf.Sin(t * 5f));
                    wc.a = sustainEnv * 0.22f;
                    washImg.color = wc;
                }

                // Counter-flowing liquid caustic mirage sheets (vertical shimmer + horizontal drift)
                if (veilARect != null)
                {
                    float driftX = Mathf.Lerp(-165f, 165f, p);
                    float undulateY = Mathf.Sin(t * 7.2f) * 18f;
                    veilARect.anchoredPosition = new Vector2(driftX, undulateY);
                    float sy = 1.0f + Mathf.Sin(t * 9.0f) * 0.045f;
                    veilARect.localScale = new Vector3(1.04f, sy, 1f);
                    Color vcA = primaryMirage;
                    vcA.a = sustainEnv * (0.48f + 0.14f * Mathf.Sin(t * 11f));
                    veilAImg.color = vcA;
                }

                if (veilBRect != null)
                {
                    float driftX = Mathf.Lerp(175f, -175f, p);
                    float undulateY = Mathf.Cos(t * 5.8f) * 16f;
                    veilBRect.anchoredPosition = new Vector2(driftX, undulateY);
                    float sy = 1.0f + Mathf.Cos(t * 8.2f) * 0.05f;
                    veilBRect.localScale = new Vector3(1.06f, sy, 1f);
                    Color vcB = secondaryMirage;
                    vcB.a = sustainEnv * (0.42f + 0.12f * Mathf.Cos(t * 9.5f));
                    veilBImg.color = vcB;
                }

                // Luminous refraction beam sweeping softly across the battlefield air
                if (sweepRect != null)
                {
                    float sweepP = Mathf.Clamp01(p / 0.85f);
                    float sweepX = Mathf.Lerp(-820f, 820f, EaseInOutCubic(sweepP));
                    sweepRect.anchoredPosition = new Vector2(sweepX, Mathf.Sin(p * Mathf.PI * 2f) * 20f);
                    Color sc = Color.Lerp(primaryMirage, Color.white, 0.42f);
                    sc.a = Mathf.Sin(sweepP * Mathf.PI) * 0.34f;
                    sweepImg.color = sc;
                }

                // Undulating Mirage Wisps floating upward across the field
                for (int i = 0; i < wispCount; i++)
                {
                    if (wisps[i] == null) continue;
                    float phase = wispPhase[i];
                    float wx = wispBase[i].x + Mathf.Sin(t * 4.5f + phase) * 24f;
                    float wy = wispBase[i].y + p * 115f + Mathf.Cos(t * 3.8f + phase) * 10f;
                    wisps[i].anchoredPosition = new Vector2(wx, wy);

                    float pulse = 0.82f + 0.26f * Mathf.Sin(t * 6.5f + phase);
                    wisps[i].localScale = new Vector3(pulse, pulse, 1f);

                    Color wc = (i % 2 == 0) ? primaryMirage : secondaryMirage;
                    wc.a = envelope * ((i % 2 == 0) ? 0.38f : 0.24f) * (0.7f + 0.3f * Mathf.Sin(t * 8f + phase));
                    wispImgs[i].color = wc;
                }

                yield return null;
            }

            if (floorOverlay != null) GameObject.Destroy(floorOverlay);
            if (airOverlay != null) GameObject.Destroy(airOverlay);
        }

        /// <summary>
        /// Screen Shake on Direct Leader Hit
        /// </summary>
        public static IEnumerator AnimateScreenShake(Transform target, float intensity = 8f, float duration = 0.22f)
        {
            if (target == null) yield break;
            if (target.GetComponent<Canvas>() != null && BattleUIManager.Instance != null && BattleUIManager.Instance.battleScreenRoot != null)
            {
                target = BattleUIManager.Instance.battleScreenRoot.transform;
            }

            Vector3 origin = target.localPosition;
            float t = 0;

            while (t < duration)
            {
                if (target == null || !target.gameObject.activeInHierarchy)
                {
                    if (target != null) target.localPosition = origin;
                    yield break;
                }
                t += Time.deltaTime;
                float p = 1f - (t / duration);
                float x = (UnityEngine.Random.value * 2f - 1f) * intensity * p;
                float y = (UnityEngine.Random.value * 2f - 1f) * intensity * p;
                target.localPosition = origin + new Vector3(x, y, 0);
                yield return null;
            }

            if (target != null) target.localPosition = origin;
        }

        private static Texture2D s_pyroFireballTex;
        private static Texture2D s_pyroImpactBurstTex;
        private static Texture2D s_pyroWaveTex;
        private static Texture2D s_pyroBurnFrontTex;

        /// <summary>
        /// 3-Tier Painted AAA Pyro Spell Cast & Impact Choreography (Zero programmatic shapes):
        /// Phase 1 (0.22s): Actual Spell Card flies smoothly to center battlefield.
        /// Phase 2 (0.32s): Card ignites & burns bottom-to-top into glowing embers via vfx_card_burn_char_frame + CardIncinerate particles.
        private static Shader s_pyroBurnShader;
        private static Shader s_pyroLiveFlameShader;
        private static Shader s_pyroShockwaveShader;
        private static Shader s_pyroVolOrbShader;
        private static Shader s_pyroVolBlastShader;
        private static Shader s_pyroFlameWaveShader;
        private static Shader s_pyroMeteorCometShader;
        private static Texture2D s_pyroSparkTex;
        private static Texture2D s_pyroBloomTex;
        private static Texture2D s_pyroLanceTex;
        private static Texture2D s_pyroClusterBlastTex;
        private static Texture2D s_pyroMeteorTex;
        private static Texture2D s_pyroEvoWrapTex;
        private static Texture2D s_pyroEvoRimTex;

        public enum PyroSpellArchetype
        {
            SingleFireball,     // Group 1: #231, #233, #234, #235, #237, #243, #254
            CommanderFireLance, // Group 2: #232, #238, #239, #247, #248, #255
            ClusterExplosions,  // Group 3: #240, #244, #251, #257
            AoEFlameWave,       // Group 4a: #245, #246, #249, #250, #252
            MeteorCataclysm,    // Group 4b: #258, #259, #260
            BurnDetonate,       // Group 5: #242, #253
            AllyGoldenSurge     // Group 6: #236, #241, #256
        }

        /// <summary>
        /// Concept 1 — Fast 0.50s Bottom-to-Top Jagged Ember Incineration for Pyro Spell Card Activation.
        /// Fires optional onLaunchEffect seamlessly at 72% burn progress so the actual spell impact VFX
        /// launches straight out of the burning parchment with zero dead pause.
        /// </summary>
        public static IEnumerator AnimatePyroCardActivation(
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
                if (spellCardVisual != null) GameObject.Destroy(spellCardVisual);
                onComplete?.Invoke();
                yield break;
            }

            if (s_pyroBurnShader == null)
                s_pyroBurnShader = Resources.Load<Shader>("Shaders/CardPyroBurnUI") ?? Shader.Find("UI/CardPyroBurn");
            if (s_pyroBurnFrontTex == null)
                s_pyroBurnFrontTex = Resources.Load<Texture2D>("StatusVFX/vfx_pyro_card_burn_front");
            if (s_pyroImpactBurstTex == null)
                s_pyroImpactBurstTex = Resources.Load<Texture2D>("StatusVFX/vfx_spell_pyro_impact_burst");
            if (s_pyroSparkTex == null)
                s_pyroSparkTex = Resources.Load<Texture2D>("StatusVFX/vfx_combat_num_spark") ?? Resources.Load<Texture2D>("StatusVFX/vfx_combat_num_bloom");
            Texture2D smokeTex = Resources.Load<Texture2D>("StatusVFX/vfx_death_veil_smoke");
            Material addMat = MonsterCardGame.UI.VFX.CardStatusParticleVFX.GetAdditiveUIMaterial();

            var rootObj = new GameObject("PyroCardActivationRoot");
            rootObj.transform.SetParent(layer, false);
            var rootRt = rootObj.AddComponent<RectTransform>();
            rootRt.anchorMin = new Vector2(0.5f, 0.5f);
            rootRt.anchorMax = new Vector2(0.5f, 0.5f);
            rootRt.pivot = new Vector2(0.5f, 0.5f);
            Vector2 cardSize = new Vector2(142f, 200f);
            rootRt.sizeDelta = cardSize;
            rootObj.transform.position = startPos;
            rootObj.transform.localScale = Vector3.one * 0.74f;

            // Attach card visual cleanly inside root
            Material burnMatInstance = null;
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
                if (s_pyroBurnShader != null)
                {
                    burnMatInstance = new Material(s_pyroBurnShader);
                    burnMatInstance.SetFloat("_BurnProgress", 0f);
                    burnMatInstance.SetFloat("_RuneFlare", 0f);
                    burnMatInstance.SetFloat("_Seed", UnityEngine.Random.Range(0.5f, 37.0f));
                    foreach (var img in spellCardVisual.GetComponentsInChildren<Image>(true))
                    {
                        if (img != null)
                            img.material = burnMatInstance;
                    }
                    foreach (var rimg in spellCardVisual.GetComponentsInChildren<RawImage>(true))
                    {
                        if (rimg != null)
                            rimg.material = burnMatInstance;
                    }
                }
                spellCardVisual.GetComponentsInChildren<Text>(true, cardTexts);
            }

            // ---------------- STEP 1: Fast Clean Flight to Center Arena ----------------
            float flyDur = casterIsHuman ? 0.22f : 0.28f;
            float baseScale = casterIsHuman ? 1.06f : 1.12f;
            float t = 0f;
            while (t < flyDur)
            {
                if (rootObj == null) { CleanupPyroMat(burnMatInstance); onComplete?.Invoke(); yield break; }
                t += Time.unscaledDeltaTime;
                float p = Mathf.Clamp01(t / flyDur);
                float e = EaseOutCubic(p);
                rootObj.transform.position = Vector3.Lerp(startPos, centerPos, e);
                rootObj.transform.localScale = Vector3.one * Mathf.Lerp(0.74f, baseScale, EaseOutBack(p));
                yield return null;
            }
            if (rootObj == null) { CleanupPyroMat(burnMatInstance); onComplete?.Invoke(); yield break; }
            rootObj.transform.position = centerPos;
            rootObj.transform.localScale = Vector3.one * baseScale;

            // Brief read beat (snappy 0.06s for player, 0.34s for enemy so player clearly sees enemy's spell)
            float readBeat = casterIsHuman ? 0.06f : 0.34f;
            if (readBeat > 0f) yield return new WaitForSecondsRealtime(readBeat);
            if (rootObj == null) { CleanupPyroMat(burnMatInstance); onComplete?.Invoke(); yield break; }

            // ---------------- STEP 2 (Slow-Mo Inspection): Unified Screen-UV Bottom-to-Top Ember Incineration ----------------
            // Uses clip-space normalized Screen UV (0..1) matching RectTransformUtility.WorldToScreenPoint / Screen.size.
            Vector3[] cardWorldCorners = new Vector3[4];
            Canvas parentCanvas = rootObj.GetComponentInParent<Canvas>();
            Camera uiCam = (parentCanvas != null && parentCanvas.renderMode != RenderMode.ScreenSpaceOverlay)
                ? parentCanvas.worldCamera
                : null;

            // 22 small crisp glowing embers peeling directly off the live burning edge
            const int emberCount = 22;
            RectTransform[] emberRts = new RectTransform[emberCount];
            RawImage[] emberImgs = new RawImage[emberCount];
            Vector2[] emberStartOffsets = new Vector2[emberCount];
            Vector2[] emberDriftDirs = new Vector2[emberCount];
            float[] emberSpawnP = new float[emberCount];
            for (int i = 0; i < emberCount; i++)
            {
                var eObj = new GameObject($"PyroEmber_{i}");
                eObj.transform.SetParent(rootObj.transform, false);
                var ert = eObj.AddComponent<RectTransform>();
                ert.anchorMin = new Vector2(0.5f, 0.5f);
                ert.anchorMax = new Vector2(0.5f, 0.5f);
                float sz = UnityEngine.Random.Range(8f, 17f);
                ert.sizeDelta = new Vector2(sz, sz);
                var eimg = eObj.AddComponent<RawImage>();
                eimg.texture = s_pyroSparkTex != null ? s_pyroSparkTex : s_pyroImpactBurstTex;
                eimg.material = addMat;
                eimg.color = new Color(1f, UnityEngine.Random.Range(0.44f, 0.82f), UnityEngine.Random.Range(0.08f, 0.26f), 0f);
                eimg.raycastTarget = false;
                emberRts[i] = ert;
                emberImgs[i] = eimg;
                emberSpawnP[i] = Mathf.Lerp(0.06f, 0.86f, (i + UnityEngine.Random.Range(-0.25f, 0.25f)) / emberCount);
                emberStartOffsets[i] = new Vector2(UnityEngine.Random.Range(-cardSize.x * 0.44f, cardSize.x * 0.44f), 0f);
                emberDriftDirs[i] = new Vector2(UnityEngine.Random.Range(-38f, 38f), UnityEngine.Random.Range(32f, 84f));
            }

            // 6 curling dark volcanic smoke wisps rising softly right off the charred edge
            const int smokeCount = 6;
            RectTransform[] smokeRts = new RectTransform[smokeCount];
            RawImage[] smokeImgs = new RawImage[smokeCount];
            Vector2[] smokeAnchors = new Vector2[smokeCount];
            float[] smokeSpawnP = new float[smokeCount];
            if (smokeTex != null)
            {
                for (int i = 0; i < smokeCount; i++)
                {
                    var sObj = new GameObject($"PyroAshSmoke_{i}");
                    sObj.transform.SetParent(rootObj.transform, false);
                    var srt = sObj.AddComponent<RectTransform>();
                    srt.anchorMin = new Vector2(0.5f, 0.5f);
                    srt.anchorMax = new Vector2(0.5f, 0.5f);
                    float sz = UnityEngine.Random.Range(56f, 88f);
                    srt.sizeDelta = new Vector2(sz, sz);
                    var simg = sObj.AddComponent<RawImage>();
                    simg.texture = smokeTex;
                    simg.color = new Color(0.10f, 0.06f, 0.05f, 0f);
                    simg.raycastTarget = false;
                    smokeRts[i] = srt;
                    smokeImgs[i] = simg;
                    smokeSpawnP[i] = 0.10f + i * 0.13f;
                    smokeAnchors[i] = new Vector2(UnityEngine.Random.Range(-cardSize.x * 0.34f, cardSize.x * 0.34f), 0f);
                }
            }

            float burnDur = 0.50f; // Approved snappy 0.50s Pyro parchment ember incineration
            float bt = 0f;
            bool effectLaunched = false;
            while (bt < burnDur)
            {
                if (rootObj == null) { CleanupPyroMat(burnMatInstance); onComplete?.Invoke(); yield break; }
                bt += Time.unscaledDeltaTime;
                float p = Mathf.Clamp01(bt / burnDur);
                if (!effectLaunched && p >= 0.72f)
                {
                    effectLaunched = true;
                    onLaunchEffect?.Invoke();
                }

                // Brief rune flare at ignition + subtle anticipation scale
                float runeFlare = p < 0.10f ? (p / 0.10f) : Mathf.Clamp01(1f - (p - 0.10f) / 0.22f);
                float burnP = Mathf.Clamp01((p - 0.05f) / 0.90f);
                float easedBurn = burnP * burnP * (3f - 2f * burnP);

                float scaleKick = p < 0.12f
                    ? Mathf.Lerp(baseScale, baseScale * 1.05f, p / 0.12f)
                    : Mathf.Lerp(baseScale * 1.05f, baseScale * 0.99f, Mathf.Clamp01((p - 0.12f) / 0.80f));
                rootObj.transform.localScale = Vector3.one * scaleKick;

                if (burnMatInstance != null)
                {
                    rootRt.GetWorldCorners(cardWorldCorners);
                    Vector2 spMin = RectTransformUtility.WorldToScreenPoint(uiCam, cardWorldCorners[0]);
                    Vector2 spMax = RectTransformUtility.WorldToScreenPoint(uiCam, cardWorldCorners[2]);
                    float sw = Mathf.Max(1f, Screen.width);
                    float sh = Mathf.Max(1f, Screen.height);
                    burnMatInstance.SetVector("_CardScreenUV", new Vector4(
                        spMin.x / sw, spMin.y / sh,
                        spMax.x / sw, spMax.y / sh));
                    burnMatInstance.SetFloat("_RuneFlare", runeFlare);
                    burnMatInstance.SetFloat("_BurnProgress", easedBurn);
                }

                // Fade numerals cleanly right as the burn line crosses their Y level
                float textAlpha = 1f - Mathf.Clamp01((easedBurn - 0.58f) / 0.22f);
                for (int i = 0; i < cardTexts.Count; i++)
                {
                    if (cardTexts[i] == null) continue;
                    Color tc = cardTexts[i].color;
                    tc.a = textAlpha;
                    cardTexts[i].color = tc;
                }

                // Update 22 embers peeling directly off the exact live burn cutoff Y
                for (int i = 0; i < emberCount; i++)
                {
                    if (emberRts[i] == null || emberImgs[i] == null) continue;
                    if (p < emberSpawnP[i]) continue;
                    float age = Mathf.Clamp01((p - emberSpawnP[i]) / (1f - emberSpawnP[i] + 0.001f));
                    float spBurn = Mathf.Clamp01((emberSpawnP[i] - 0.05f) / 0.90f);
                    float spCutoff = Mathf.Clamp01(Mathf.Lerp(-0.16f, 1.22f, spBurn * spBurn * (3f - 2f * spBurn)));
                    float spawnSeamY = Mathf.Lerp(-cardSize.y * 0.50f, cardSize.y * 0.50f, spCutoff);
                    Vector2 driftedPos = new Vector2(emberStartOffsets[i].x, spawnSeamY) + emberDriftDirs[i] * Mathf.Sqrt(age);
                    emberRts[i].anchoredPosition = driftedPos;
                    float emberA = Mathf.Clamp01(age / 0.14f) * (1f - Mathf.Clamp01((age - 0.62f) / 0.38f));
                    Color ec = emberImgs[i].color;
                    ec.a = emberA;
                    emberImgs[i].color = ec;
                    emberRts[i].localScale = Vector3.one * Mathf.Lerp(1.05f, 0.28f, age);
                }

                // Update 6 curling volcanic ash smoke wisps rising right off the charred edge
                for (int i = 0; i < smokeCount; i++)
                {
                    if (smokeRts[i] == null || smokeImgs[i] == null) continue;
                    if (p < smokeSpawnP[i]) continue;
                    float age = Mathf.Clamp01((p - smokeSpawnP[i]) / 0.65f);
                    float spBurn = Mathf.Clamp01((smokeSpawnP[i] - 0.05f) / 0.90f);
                    float spCutoff = Mathf.Clamp01(Mathf.Lerp(-0.16f, 1.22f, spBurn * spBurn * (3f - 2f * spBurn)));
                    float spawnSeamY = Mathf.Lerp(-cardSize.y * 0.50f, cardSize.y * 0.50f, spCutoff);
                    smokeRts[i].anchoredPosition = new Vector2(smokeAnchors[i].x + Mathf.Sin(age * 4f + i) * 14f, spawnSeamY + age * 64f);
                    smokeRts[i].localScale = Vector3.one * Mathf.Lerp(0.55f, 1.32f, age);
                    smokeRts[i].localRotation = Quaternion.Euler(0f, 0f, age * (i % 2 == 0 ? 28f : -28f));
                    float sa = Mathf.Sin(age * Mathf.PI) * 0.42f * (1f - Mathf.Clamp01((p - 0.84f) / 0.16f));
                    smokeImgs[i].color = new Color(0.10f, 0.06f, 0.05f, sa);
                }

                yield return null;
            }

            if (!effectLaunched)
                onLaunchEffect?.Invoke();
            if (rootObj != null) GameObject.Destroy(rootObj);
            CleanupPyroMat(burnMatInstance);
            onComplete?.Invoke();
        }

        private static void CleanupPyroMat(Material mat)
        {
            if (mat != null) GameObject.Destroy(mat);
        }

        /// <summary>
        /// Unified, 100% two-way symmetric Pyro Spell Impact VFX covering all 6 approved archetypes
        /// across all 30 Pyro spells (#231-#260) with bespoke hand-painted sprites per group.
        /// Works identically whether the Human casts toward Enemy OR the Enemy casts toward Human.
        /// </summary>
        public static IEnumerator AnimatePyroSpellImpact(
            MonoBehaviour coroutineHost,
            Transform fxLayer,
            PyroSpellArchetype archetype,
            Vector3 originPos,
            Vector3 primaryTargetPos,
            Vector3 defenderLeaderPos,
            Vector3 rowLeftPos,
            Vector3 rowRightPos,
            List<Vector3> targetPositions,
            bool casterIsHuman,
            bool isHeavyTier,
            bool alsoHitsLeader)
        {
            if (fxLayer == null || coroutineHost == null) yield break;

            if (s_pyroLiveFlameShader == null)
                s_pyroLiveFlameShader = Resources.Load<Shader>("Shaders/PyroLiveFlameUI") ?? Shader.Find("UI/PyroLiveFlame");
            if (s_pyroShockwaveShader == null)
                s_pyroShockwaveShader = Resources.Load<Shader>("Shaders/PyroShockwaveRingUI") ?? Shader.Find("UI/PyroShockwaveRing");
            if (s_pyroVolOrbShader == null)
                s_pyroVolOrbShader = Resources.Load<Shader>("Shaders/PyroVolumetricOrbUI") ?? Shader.Find("UI/PyroVolumetricOrb");
            if (s_pyroVolBlastShader == null)
                s_pyroVolBlastShader = Resources.Load<Shader>("Shaders/PyroVolumetricBlastUI") ?? Shader.Find("UI/PyroVolumetricBlast");
            if (s_pyroFlameWaveShader == null)
                s_pyroFlameWaveShader = Resources.Load<Shader>("Shaders/PyroFlameWaveUI") ?? Shader.Find("UI/PyroFlameWave");
            if (s_pyroMeteorCometShader == null)
                s_pyroMeteorCometShader = Resources.Load<Shader>("Shaders/PyroMeteorCometUI") ?? Shader.Find("UI/PyroMeteorComet");
            if (s_pyroFireballTex == null)
                s_pyroFireballTex = Resources.Load<Texture2D>("StatusVFX/vfx_spell_pyro_fireball");
            if (s_pyroImpactBurstTex == null)
                s_pyroImpactBurstTex = Resources.Load<Texture2D>("StatusVFX/vfx_spell_pyro_impact_burst");
            if (s_pyroWaveTex == null)
                s_pyroWaveTex = Resources.Load<Texture2D>("StatusVFX/vfx_spell_pyro_wave");
            if (s_pyroLanceTex == null)
                s_pyroLanceTex = Resources.Load<Texture2D>("StatusVFX/vfx_spell_pyro_lance");
            if (s_pyroClusterBlastTex == null)
                s_pyroClusterBlastTex = Resources.Load<Texture2D>("StatusVFX/vfx_spell_pyro_cluster_blast");
            if (s_pyroMeteorTex == null)
                s_pyroMeteorTex = Resources.Load<Texture2D>("StatusVFX/vfx_spell_pyro_meteor");
            if (s_pyroSparkTex == null)
                s_pyroSparkTex = Resources.Load<Texture2D>("StatusVFX/vfx_combat_num_spark") ?? Resources.Load<Texture2D>("StatusVFX/vfx_combat_num_bloom");
            if (s_pyroBloomTex == null)
                s_pyroBloomTex = Resources.Load<Texture2D>("StatusVFX/vfx_combat_num_bloom") ?? s_pyroSparkTex;
            if (s_pyroEvoWrapTex == null)
                s_pyroEvoWrapTex = Resources.Load<Texture2D>("StatusVFX/vfx_evo_edge_wrap");
            if (s_pyroEvoRimTex == null)
                s_pyroEvoRimTex = Resources.Load<Texture2D>("StatusVFX/vfx_evo_rim_glow");
            Texture2D smokeTex = Resources.Load<Texture2D>("StatusVFX/vfx_death_veil_smoke");
            Material addMat = MonsterCardGame.UI.VFX.CardStatusParticleVFX.GetAdditiveUIMaterial();

            switch (archetype)
            {
                case PyroSpellArchetype.SingleFireball:
                {
                    // 100% Real-Time GPU Volumetric Fireball + Volumetric Explosion (ZERO static clipart!)
                    float fbScale = isHeavyTier ? 1.22f : 1.0f;
                    coroutineHost.StartCoroutine(SpawnPyroLaunchFlash(fxLayer, addMat, originPos, 1.05f));
                    yield return coroutineHost.StartCoroutine(
                        SpawnVolumetricFireballAndBlast(coroutineHost, fxLayer, smokeTex, addMat,
                            originPos, primaryTargetPos, 0.26f, fbScale, 52f));
                    if (alsoHitsLeader)
                    {
                        // Carry over the EXACT same fireball size from the dying monster straight to the Commander!
                        coroutineHost.StartCoroutine(
                            SpawnVolumetricFireballAndBlast(coroutineHost, fxLayer, smokeTex, addMat,
                                primaryTargetPos, defenderLeaderPos, 0.22f, fbScale, 34f, 0.62f));
                    }
                    break;
                }

                case PyroSpellArchetype.CommanderFireLance:
                {
                    // Group 2: Sleek 100% GPU Luminous Fire Lance + compact restrained burst on Commander HP bar (ZERO clipart, ZERO soot!)
                    float sc = isHeavyTier ? 1.05f : 0.90f;
                    coroutineHost.StartCoroutine(SpawnPyroLaunchFlash(fxLayer, addMat, originPos, 0.85f));
                    yield return coroutineHost.StartCoroutine(
                        SpawnVolumetricFireLanceAndBlast(coroutineHost, fxLayer, addMat,
                            originPos, defenderLeaderPos, 0.22f, sc));
                    if (isHeavyTier)
                        coroutineHost.StartCoroutine(TriggerPyroBoardTremor(fxLayer, 4.0f, 0.14f));
                    break;
                }

                case PyroSpellArchetype.ClusterExplosions:
                {
                    // Group 3: Falling GPU volumetric fireballs descending from the sky onto EVERY EXACT hit card
                    // + clean luminous additive explosion on impact (zero missed cards, zero soot!)
                    List<Vector3> blastPts = (targetPositions != null && targetPositions.Count > 0)
                        ? targetPositions
                        : new List<Vector3> { primaryTargetPos };
                    float scale = isHeavyTier ? 1.04f : 0.92f;
                    float skyDirY = casterIsHuman ? 340f : 340f;
                    for (int i = 0; i < blastPts.Count; i++)
                    {
                        Vector3 pt = blastPts[i];
                        Vector3 skyOrigin = pt + new Vector3(UnityEngine.Random.Range(-115f, -55f), skyDirY, 0f);
                        coroutineHost.StartCoroutine(
                            SpawnVolumetricFireballAndBlast(coroutineHost, fxLayer, null, addMat,
                                skyOrigin, pt, 0.24f, scale, 18f, 0.92f));
                        if (i < blastPts.Count - 1)
                            yield return new WaitForSecondsRealtime(0.035f);
                    }
                    yield return new WaitForSecondsRealtime(0.24f);
                    coroutineHost.StartCoroutine(TriggerPyroBoardTremor(fxLayer, isHeavyTier ? 4.8f : 3.4f, 0.14f));
                    break;
                }

                case PyroSpellArchetype.AoEFlameWave:
                {
                    // Group 4a: Classic surging crescent flame wave launching from under the spell card
                    // outward across all 6 defender slots (symmetric upward/downward) + exact-hit luminous bursts!
                    float sc = isHeavyTier ? 1.08f : 0.96f;
                    Vector3 rowMid = (rowLeftPos + rowRightPos) * 0.5f;
                    float rowWidth = Mathf.Max(720f, Vector3.Distance(rowLeftPos, rowRightPos) + 340f);
                    coroutineHost.StartCoroutine(
                        AnimatePyroFlameWave(fxLayer, originPos, rowMid, rowWidth, casterIsHuman, 0.44f, addMat));
                    coroutineHost.StartCoroutine(TriggerPyroBoardTremor(fxLayer, isHeavyTier ? 4.4f : 3.0f, 0.18f));

                    List<Vector3> hitPts = (targetPositions != null && targetPositions.Count > 0)
                        ? new List<Vector3>(targetPositions)
                        : new List<Vector3>();
                    float halfRowW = Mathf.Max(1f, Vector3.Distance(rowLeftPos, rowRightPos) * 0.5f);

                    // Ignite exact-hit luminous bursts on every damaged/killed card as the wave washes over it!
                    for (int i = 0; i < hitPts.Count; i++)
                    {
                        float centerDistFrac = Mathf.Clamp01(Mathf.Abs(hitPts[i].x - rowMid.x) / halfRowW);
                        float arriveDelay = Mathf.Lerp(0.14f, 0.21f, centerDistFrac * centerDistFrac);
                        coroutineHost.StartCoroutine(
                            SpawnDelayedVolumetricBlast(coroutineHost, fxLayer, addMat, hitPts[i], arriveDelay, sc * 0.82f, 0.34f, 9));
                    }
                    if (alsoHitsLeader)
                    {
                        // #250 Volcanic Eruption & #252 Solar Sacrifice: sleek fire lance launches directly from under the spell card (originPos) into Commander HP bar!
                        coroutineHost.StartCoroutine(
                            SpawnVolumetricFireLanceAndBlast(coroutineHost, fxLayer, addMat, originPos, defenderLeaderPos, 0.22f, 0.90f));
                    }
                    break;
                }

                case PyroSpellArchetype.MeteorCataclysm:
                {
                    // Group 4b: Large painted falling flaming meteors (vfx_spell_pyro_meteor.png)
                    // covering ALL affected slots across both boards (up to 12 for #259 Pyro Apocalypse) + cluster blasts!
                    List<Vector3> dropPts = (targetPositions != null && targetPositions.Count > 0)
                        ? targetPositions
                        : new List<Vector3>
                        {
                            Vector3.Lerp(rowLeftPos, rowRightPos, 0.16f),
                            Vector3.Lerp(rowLeftPos, rowRightPos, 0.50f),
                            Vector3.Lerp(rowLeftPos, rowRightPos, 0.84f)
                        };
                    int count = Mathf.Clamp(dropPts.Count, 3, 12);
                    float sc = isHeavyTier ? 1.12f : 0.98f;
                    float stagger = count > 6 ? 0.045f : 0.065f;
                    Texture2D meteorBlastTex = s_pyroClusterBlastTex != null ? s_pyroClusterBlastTex : s_pyroImpactBurstTex;
                    for (int i = 0; i < count; i++)
                    {
                        Vector3 landPos = dropPts[i % dropPts.Count];
                        if (s_pyroMeteorTex != null)
                        {
                            coroutineHost.StartCoroutine(
                                SpawnPyroFallingMeteor(coroutineHost, fxLayer, s_pyroMeteorTex, meteorBlastTex, smokeTex, addMat, landPos, sc));
                        }
                        else
                        {
                            coroutineHost.StartCoroutine(
                                SpawnVolumetricMeteorCometAndBlast(coroutineHost, fxLayer, addMat, landPos, 0.24f, sc, 1.04f));
                        }
                        if (i < count - 1)
                            yield return new WaitForSecondsRealtime(stagger);
                    }
                    yield return new WaitForSecondsRealtime(0.22f);
                    coroutineHost.StartCoroutine(TriggerPyroBoardTremor(fxLayer, 6.0f, 0.20f));
                    if (alsoHitsLeader)
                    {
                        // #260 Starfire Cataclysm & #259 Pyro Apocalypse (when enemy monsters die): meteor drops onto Enemy Commander!
                        if (s_pyroMeteorTex != null)
                        {
                            coroutineHost.StartCoroutine(
                                SpawnPyroFallingMeteor(coroutineHost, fxLayer, s_pyroMeteorTex, meteorBlastTex, smokeTex, addMat, defenderLeaderPos, 0.82f));
                        }
                        else
                        {
                            coroutineHost.StartCoroutine(
                                SpawnVolumetricMeteorCometAndBlast(coroutineHost, fxLayer, addMat, defenderLeaderPos, 0.22f, 0.86f, 0.68f));
                        }
                    }
                    break;
                }

                case PyroSpellArchetype.BurnDetonate:
                {
                    // Group 5: Internal volcanic geyser erupting straight out of burning enemy units!
                    List<Vector3> detPts = (targetPositions != null && targetPositions.Count > 0)
                        ? targetPositions
                        : new List<Vector3> { primaryTargetPos };
                    for (int i = 0; i < detPts.Count; i++)
                    {
                        coroutineHost.StartCoroutine(
                            SpawnPyroBurnDetonation(coroutineHost, fxLayer, s_pyroClusterBlastTex != null ? s_pyroClusterBlastTex : s_pyroImpactBurstTex,
                                s_pyroBurnFrontTex, smokeTex, addMat, detPts[i], isHeavyTier ? 1.20f : 0.98f));
                        coroutineHost.StartCoroutine(TriggerPyroBoardTremor(fxLayer, 5.5f, 0.16f));
                        if (i < detPts.Count - 1)
                            yield return new WaitForSecondsRealtime(0.065f);
                    }
                    break;
                }

                case PyroSpellArchetype.AllyGoldenSurge:
                {
                    // Group 6: Heroic sunlit golden-flame stream from the spell card into allied unit(s) + clean additive aura
                    List<Vector3> allyPts = (targetPositions != null && targetPositions.Count > 0)
                        ? targetPositions
                        : new List<Vector3> { primaryTargetPos };
                    for (int i = 0; i < allyPts.Count; i++)
                    {
                        coroutineHost.StartCoroutine(
                            SpawnPyroAllyGoldenSurge(coroutineHost, fxLayer, originPos, s_pyroEvoRimTex, s_pyroBloomTex, s_pyroSparkTex, addMat, allyPts[i], isHeavyTier ? 1.12f : 1.0f));
                        if (i < allyPts.Count - 1)
                            yield return new WaitForSecondsRealtime(0.055f);
                    }
                    break;
                }
            }
        }

        private static Material CreateLiveFlameMat(float distortAmp, float flowSpeed, Vector2 flowDir, float heatBoost)
        {
            if (s_pyroLiveFlameShader == null) return null;
            var m = new Material(s_pyroLiveFlameShader);
            m.SetFloat("_Dissolve", 0f);
            m.SetFloat("_DistortAmp", distortAmp);
            m.SetFloat("_FlowSpeed", flowSpeed);
            m.SetVector("_FlowDir", new Vector4(flowDir.x, flowDir.y, 0f, 0f));
            m.SetFloat("_HeatBoost", heatBoost);
            m.SetFloat("_Seed", UnityEngine.Random.Range(0.5f, 41.0f));
            return m;
        }

        private static IEnumerator TriggerPyroBoardTremor(Transform fxLayer, float amplitude, float duration)
        {
            var ui = BattleUIManager.Instance;
            RectTransform board = ui != null ? ui.centerBoardRect : null;
            if (board == null) yield break;
            Vector2 orig = board.anchoredPosition;
            float t = 0f;
            while (t < duration)
            {
                if (board == null) yield break;
                t += Time.unscaledDeltaTime;
                float p = Mathf.Clamp01(t / duration);
                float damp = (1f - p) * (1f - p);
                float ox = Mathf.Sin(t * 74f) * amplitude * damp;
                float oy = Mathf.Cos(t * 62f) * amplitude * 0.72f * damp;
                board.anchoredPosition = orig + new Vector2(ox, oy);
                yield return null;
            }
            if (board != null) board.anchoredPosition = orig;
        }

        private static IEnumerator SpawnPyroLaunchFlash(Transform layer, Material addMat, Vector3 pos, float scale)
        {
            if (layer == null || s_pyroBloomTex == null) yield break;
            var obj = new GameObject("PyroLaunchFlash");
            obj.transform.SetParent(layer, false);
            var rt = obj.AddComponent<RectTransform>();
            rt.anchorMin = new Vector2(0.5f, 0.5f);
            rt.anchorMax = new Vector2(0.5f, 0.5f);
            rt.sizeDelta = new Vector2(145f * scale, 145f * scale);
            obj.transform.position = pos;
            var img = obj.AddComponent<RawImage>();
            img.texture = s_pyroBloomTex;
            img.material = addMat;
            img.color = new Color(1f, 0.80f, 0.34f, 0.95f);
            img.raycastTarget = false;

            float dur = 0.16f;
            float t = 0f;
            while (t < dur)
            {
                if (obj == null) yield break;
                t += Time.unscaledDeltaTime;
                float p = Mathf.Clamp01(t / dur);
                rt.localScale = Vector3.one * Mathf.Lerp(0.35f, 1.35f, EaseOutCubic(p));
                img.color = new Color(1f, 0.72f, 0.24f, (1f - p) * (1f - p) * 0.92f);
                yield return null;
            }
            if (obj != null) GameObject.Destroy(obj);
        }

        private static IEnumerator SpawnPyroShockwaveRing(Transform layer, Vector3 pos, Color tint, float maxSize, float dur)
        {
            if (layer == null || s_pyroShockwaveShader == null) yield break;
            var obj = new GameObject("PyroShockwaveRing");
            obj.transform.SetParent(layer, false);
            var rt = obj.AddComponent<RectTransform>();
            rt.anchorMin = new Vector2(0.5f, 0.5f);
            rt.anchorMax = new Vector2(0.5f, 0.5f);
            rt.sizeDelta = new Vector2(maxSize, maxSize);
            obj.transform.position = pos;

            var mat = new Material(s_pyroShockwaveShader);
            mat.SetFloat("_Seed", UnityEngine.Random.Range(0.5f, 35f));
            mat.SetFloat("_Progress", 0f);
            var img = obj.AddComponent<RawImage>();
            img.material = mat;
            img.color = tint;
            img.raycastTarget = false;

            float t = 0f;
            while (t < dur)
            {
                if (obj == null) { CleanupPyroMat(mat); yield break; }
                t += Time.unscaledDeltaTime;
                float p = Mathf.Clamp01(t / dur);
                mat.SetFloat("_Progress", p);
                yield return null;
            }
            if (obj != null) GameObject.Destroy(obj);
            CleanupPyroMat(mat);
        }

        private static IEnumerator SpawnPyroTrailPuff(Transform layer, Texture2D smokeTex, Material addMat, Vector3 pos, Vector2 driftVel, float scale, bool withSmoke)
        {
            if (layer == null) yield break;
            // 1. Glowing molten ember trail puff
            if (s_pyroBloomTex != null)
            {
                var obj = new GameObject("PyroTrailEmber");
                obj.transform.SetParent(layer, false);
                var rt = obj.AddComponent<RectTransform>();
                rt.anchorMin = new Vector2(0.5f, 0.5f);
                rt.anchorMax = new Vector2(0.5f, 0.5f);
                float sz = UnityEngine.Random.Range(24f, 44f) * scale;
                rt.sizeDelta = new Vector2(sz, sz);
                obj.transform.position = pos + new Vector3(UnityEngine.Random.Range(-10f, 10f), UnityEngine.Random.Range(-10f, 10f), 0f);
                var img = obj.AddComponent<RawImage>();
                img.texture = UnityEngine.Random.value > 0.45f ? s_pyroSparkTex : s_pyroBloomTex;
                img.material = addMat;
                Color cStart = new Color(1f, UnityEngine.Random.Range(0.55f, 0.85f), 0.18f, 0.85f);
                Color cEnd = new Color(0.85f, 0.16f, 0.02f, 0f);
                img.color = cStart;
                img.raycastTarget = false;

                // Optional curling volcanic smoke puff alongside the ember
                RectTransform srt = null;
                RawImage simg = null;
                GameObject sObj = null;
                if (withSmoke && smokeTex != null)
                {
                    sObj = new GameObject("PyroTrailSmoke");
                    sObj.transform.SetParent(layer, false);
                    srt = sObj.AddComponent<RectTransform>();
                    srt.anchorMin = new Vector2(0.5f, 0.5f);
                    srt.anchorMax = new Vector2(0.5f, 0.5f);
                    float ssz = UnityEngine.Random.Range(42f, 68f) * scale;
                    srt.sizeDelta = new Vector2(ssz, ssz);
                    sObj.transform.position = pos;
                    simg = sObj.AddComponent<RawImage>();
                    simg.texture = smokeTex;
                    simg.color = new Color(0.11f, 0.065f, 0.055f, 0.36f);
                    simg.raycastTarget = false;
                }

                float dur = UnityEngine.Random.Range(0.22f, 0.36f);
                float t = 0f;
                Vector3 p0 = obj.transform.position;
                float rotDir = UnityEngine.Random.value > 0.5f ? 1f : -1f;
                while (t < dur)
                {
                    if (obj == null) break;
                    t += Time.unscaledDeltaTime;
                    float p = Mathf.Clamp01(t / dur);
                    Vector3 offset = new Vector3(driftVel.x * p, driftVel.y * p + p * 18f, 0f);
                    obj.transform.position = p0 + offset;
                    rt.localScale = Vector3.one * Mathf.Lerp(1.0f, 0.22f, p);
                    img.color = Color.Lerp(cStart, cEnd, p);
                    if (sObj != null && srt != null && simg != null)
                    {
                        sObj.transform.position = p0 + offset * 0.75f + new Vector3(0f, p * 22f, 0f);
                        srt.localScale = Vector3.one * Mathf.Lerp(0.55f, 1.35f, p);
                        srt.localRotation = Quaternion.Euler(0f, 0f, p * 42f * rotDir);
                        simg.color = new Color(0.11f, 0.065f, 0.055f, (1f - p) * 0.36f);
                    }
                    yield return null;
                }
                if (obj != null) GameObject.Destroy(obj);
                if (sObj != null) GameObject.Destroy(sObj);
            }
        }

        private static IEnumerator SpawnPyroImpactSparksAndSmoke(
            Transform layer, Texture2D smokeTex, Material addMat, Vector3 pos, int sparkCount, int smokeCount, float scale)
        {
            if (layer == null) yield break;
            var root = new GameObject("PyroImpactDebris");
            root.transform.SetParent(layer, false);
            var rrt = root.AddComponent<RectTransform>();
            rrt.anchorMin = new Vector2(0.5f, 0.5f);
            rrt.anchorMax = new Vector2(0.5f, 0.5f);
            rrt.sizeDelta = new Vector2(10f, 10f);
            root.transform.position = pos;

            // Ground illumination flash (0.12s)
            RawImage flashImg = null;
            RectTransform flashRt = null;
            if (s_pyroBloomTex != null)
            {
                var fObj = new GameObject("ImpactFlash");
                fObj.transform.SetParent(root.transform, false);
                flashRt = fObj.AddComponent<RectTransform>();
                flashRt.anchorMin = new Vector2(0.5f, 0.5f);
                flashRt.anchorMax = new Vector2(0.5f, 0.5f);
                flashRt.sizeDelta = new Vector2(215f * scale, 215f * scale);
                flashImg = fObj.AddComponent<RawImage>();
                flashImg.texture = s_pyroBloomTex;
                flashImg.material = addMat;
                flashImg.color = new Color(1f, 0.88f, 0.52f, 1f);
                flashImg.raycastTarget = false;
            }

            // Physics sparks bursting outward with drag + upward thermal lift
            RectTransform[] spRts = new RectTransform[sparkCount];
            RawImage[] spImgs = new RawImage[sparkCount];
            Vector2[] spVel = new Vector2[sparkCount];
            for (int i = 0; i < sparkCount; i++)
            {
                var sObj = new GameObject($"ImpSpark_{i}");
                sObj.transform.SetParent(root.transform, false);
                var srt = sObj.AddComponent<RectTransform>();
                srt.anchorMin = new Vector2(0.5f, 0.5f);
                srt.anchorMax = new Vector2(0.5f, 0.5f);
                float sz = UnityEngine.Random.Range(9f, 21f) * scale;
                srt.sizeDelta = new Vector2(sz, sz);
                var simg = sObj.AddComponent<RawImage>();
                simg.texture = s_pyroSparkTex;
                simg.material = addMat;
                simg.color = new Color(1f, UnityEngine.Random.Range(0.42f, 0.88f), UnityEngine.Random.Range(0.08f, 0.28f), 1f);
                simg.raycastTarget = false;
                float ang = UnityEngine.Random.Range(0f, Mathf.PI * 2f);
                float spd = UnityEngine.Random.Range(110f, 290f) * scale;
                spVel[i] = new Vector2(Mathf.Cos(ang) * spd, Mathf.Sin(ang) * spd);
                spRts[i] = srt;
                spImgs[i] = simg;
            }

            // Rising dark volcanic smoke plumes
            RectTransform[] smRts = new RectTransform[smokeCount];
            RawImage[] smImgs = new RawImage[smokeCount];
            Vector2[] smOff = new Vector2[smokeCount];
            if (smokeTex != null)
            {
                for (int i = 0; i < smokeCount; i++)
                {
                    var mObj = new GameObject($"ImpSmoke_{i}");
                    mObj.transform.SetParent(root.transform, false);
                    var mrt = mObj.AddComponent<RectTransform>();
                    mrt.anchorMin = new Vector2(0.5f, 0.5f);
                    mrt.anchorMax = new Vector2(0.5f, 0.5f);
                    float sz = UnityEngine.Random.Range(72f, 118f) * scale;
                    mrt.sizeDelta = new Vector2(sz, sz);
                    var mimg = mObj.AddComponent<RawImage>();
                    mimg.texture = smokeTex;
                    mimg.color = new Color(0.11f, 0.065f, 0.055f, 0f);
                    mimg.raycastTarget = false;
                    smOff[i] = new Vector2(UnityEngine.Random.Range(-42f, 42f) * scale, UnityEngine.Random.Range(-18f, 18f) * scale);
                    smRts[i] = mrt;
                    smImgs[i] = mimg;
                }
            }

            float dur = 0.56f;
            float t = 0f;
            while (t < dur)
            {
                if (root == null) yield break;
                float dt = Time.unscaledDeltaTime;
                t += dt;
                float p = Mathf.Clamp01(t / dur);

                if (flashRt != null && flashImg != null)
                {
                    float fp = Mathf.Clamp01(t / 0.14f);
                    flashRt.localScale = Vector3.one * Mathf.Lerp(0.45f, 1.38f, EaseOutCubic(fp));
                    flashImg.color = new Color(1f, 0.84f, 0.44f, (1f - fp) * (1f - fp));
                }

                for (int i = 0; i < sparkCount; i++)
                {
                    if (spRts[i] == null || spImgs[i] == null) continue;
                    spVel[i] *= Mathf.Pow(0.12f, dt); // strong air drag
                    spVel[i].y += 65f * dt; // warm thermal lift
                    spRts[i].anchoredPosition += spVel[i] * dt;
                    spRts[i].localScale = Vector3.one * Mathf.Lerp(1.1f, 0.2f, p);
                    Color sc = spImgs[i].color;
                    sc.a = 1f - Mathf.Pow(p, 1.4f);
                    spImgs[i].color = sc;
                }

                for (int i = 0; i < smokeCount; i++)
                {
                    if (smRts[i] == null || smImgs[i] == null) continue;
                    smRts[i].anchoredPosition = smOff[i] + new Vector2(Mathf.Sin(p * 3.5f + i) * 16f, p * 74f * scale);
                    smRts[i].localScale = Vector3.one * Mathf.Lerp(0.55f, 1.45f, p);
                    smRts[i].localRotation = Quaternion.Euler(0f, 0f, p * (i % 2 == 0 ? 32f : -32f));
                    smImgs[i].color = new Color(0.11f, 0.065f, 0.055f, Mathf.Sin(p * Mathf.PI) * 0.42f);
                }

                yield return null;
            }
            if (root != null) GameObject.Destroy(root);
        }

        private static IEnumerator SpawnPyroProjectileAndBurst(
            MonoBehaviour host, Transform layer, Texture2D projTex, Texture2D burstTex, Texture2D smokeTex, Material addMat,
            Vector3 fromPos, Vector3 toPos, Vector2 size, float flyDur, float burstScale, bool spinSlightly, float arcHeight)
        {
            if (layer == null) yield break;
            var obj = new GameObject("PyroProjectile");
            obj.transform.SetParent(layer, false);
            var rt = obj.AddComponent<RectTransform>();
            rt.anchorMin = new Vector2(0.5f, 0.5f);
            rt.anchorMax = new Vector2(0.5f, 0.5f);
            rt.sizeDelta = size;
            obj.transform.position = fromPos;

            Material liveMat = CreateLiveFlameMat(0.030f, 4.5f, new Vector2(-1.4f, 0f), 1.15f);
            var img = obj.AddComponent<RawImage>();
            img.texture = projTex;
            if (liveMat != null) img.material = liveMat;
            img.color = new Color(1f, 0.96f, 0.88f, 0f);
            img.raycastTarget = false;

            Vector3 dirTotal = toPos - fromPos;
            Vector3 perp = new Vector3(-dirTotal.y, dirTotal.x, 0f).normalized;
            float sideSign = (UnityEngine.Random.value > 0.5f ? 1f : -1f);
            Vector3 ctrlPt = (fromPos + toPos) * 0.5f + perp * (arcHeight * sideSign);

            float t = 0f;
            float trailAccum = 0f;
            Vector3 prevPos = fromPos;
            while (t < flyDur)
            {
                if (obj == null) { CleanupPyroMat(liveMat); yield break; }
                float dt = Time.unscaledDeltaTime;
                t += dt;
                trailAccum += dt;
                float p = Mathf.Clamp01(t / flyDur);
                float ease = p * p * (1.85f - 0.85f * p); // snappy acceleration into impact
                // Quadratic Bezier curve for dynamic organic flight (zero robotic straight line!)
                Vector3 a = Vector3.Lerp(fromPos, ctrlPt, ease);
                Vector3 b = Vector3.Lerp(ctrlPt, toPos, ease);
                Vector3 curPos = Vector3.Lerp(a, b, ease);
                obj.transform.position = curPos;

                Vector3 vel = curPos - prevPos;
                if (vel.sqrMagnitude > 0.01f)
                {
                    float ang = Mathf.Atan2(vel.y, vel.x) * Mathf.Rad2Deg;
                    rt.localRotation = Quaternion.Euler(0f, 0f, ang + (spinSlightly ? Mathf.Sin(p * 22f) * 5f : 0f));
                }
                rt.localScale = Vector3.one * Mathf.Lerp(0.68f, 1.16f, p);
                img.color = new Color(1f, 0.96f, 0.88f, Mathf.Clamp01(p / 0.12f));

                if (trailAccum >= 0.018f)
                {
                    trailAccum = 0f;
                    Vector2 backDrift = vel.sqrMagnitude > 0.01f ? -((Vector2)vel.normalized * 24f) : Vector2.zero;
                    host.StartCoroutine(SpawnPyroTrailPuff(layer, smokeTex, addMat, curPos, backDrift, burstScale * 0.85f, true));
                }
                prevPos = curPos;
                yield return null;
            }
            if (obj != null) GameObject.Destroy(obj);
            CleanupPyroMat(liveMat);

            yield return SpawnPyroImpactPop(host, layer, burstTex, smokeTex, addMat, toPos, burstScale, 0.44f);
        }

        private static IEnumerator SpawnPyroImpactPop(
            MonoBehaviour host, Transform layer, Texture2D burstTex, Texture2D smokeTex, Material addMat, Vector3 pos, float scale, float dur)
        {
            if (layer == null || burstTex == null) yield break;
            host.StartCoroutine(SpawnPyroShockwaveRing(layer, pos, new Color(1f, 0.56f, 0.12f, 0.95f), 260f * scale, 0.28f));
            host.StartCoroutine(SpawnPyroImpactSparksAndSmoke(layer, smokeTex, addMat, pos, 14, 4, scale));

            var obj = new GameObject("PyroImpactBurst");
            obj.transform.SetParent(layer, false);
            var rt = obj.AddComponent<RectTransform>();
            rt.anchorMin = new Vector2(0.5f, 0.5f);
            rt.anchorMax = new Vector2(0.5f, 0.5f);
            rt.sizeDelta = new Vector2(196f * scale, 196f * scale);
            obj.transform.position = pos;
            rt.localScale = Vector3.one * 0.25f;
            float baseRot = UnityEngine.Random.Range(0f, 360f);

            Material liveMat = CreateLiveFlameMat(0.036f, 3.8f, new Vector2(0f, -1f), 1.35f);
            var img = obj.AddComponent<RawImage>();
            img.texture = burstTex;
            if (liveMat != null) img.material = liveMat;
            img.color = new Color(1f, 0.96f, 0.84f, 1f);
            img.raycastTarget = false;

            float t = 0f;
            while (t < dur)
            {
                if (obj == null) { CleanupPyroMat(liveMat); yield break; }
                t += Time.unscaledDeltaTime;
                float p = Mathf.Clamp01(t / dur);
                float sc = p < 0.26f
                    ? Mathf.Lerp(0.22f, 1.12f, EaseOutBack(p / 0.26f))
                    : Mathf.Lerp(1.12f, 1.32f, (p - 0.26f) / 0.74f);
                rt.localScale = Vector3.one * sc;
                rt.localRotation = Quaternion.Euler(0f, 0f, baseRot + p * 34f);
                if (liveMat != null)
                {
                    float diss = Mathf.Clamp01((p - 0.22f) / 0.78f);
                    liveMat.SetFloat("_Dissolve", diss * diss);
                    liveMat.SetFloat("_HeatBoost", Mathf.Lerp(1.6f, 0.4f, p));
                }
                yield return null;
            }
            if (obj != null) GameObject.Destroy(obj);
            CleanupPyroMat(liveMat);
        }

        private static IEnumerator SpawnVolumetricFireballAndBlast(
            MonoBehaviour host, Transform layer, Texture2D smokeTex, Material addMat,
            Vector3 fromPos, Vector3 toPos, float flyDur, float scale, float arcHeight, float blastScaleMultiplier = 0.95f)
        {
            if (layer == null) yield break;
            var obj = new GameObject("PyroVolumetricFireball");
            obj.transform.SetParent(layer, false);
            var rt = obj.AddComponent<RectTransform>();
            rt.anchorMin = new Vector2(0.5f, 0.5f);
            rt.anchorMax = new Vector2(0.5f, 0.5f);
            rt.sizeDelta = new Vector2(118f * scale, 56f * scale);
            obj.transform.position = fromPos;

            Material orbMat = s_pyroVolOrbShader != null ? new Material(s_pyroVolOrbShader) : null;
            if (orbMat != null) orbMat.SetFloat("_Seed", UnityEngine.Random.Range(0.5f, 41f));
            var img = obj.AddComponent<RawImage>();
            if (orbMat != null) img.material = orbMat;
            img.color = new Color(1f, 1f, 1f, 0f);
            img.raycastTarget = false;

            Vector3 dirTotal = toPos - fromPos;
            Vector3 perp = new Vector3(-dirTotal.y, dirTotal.x, 0f).normalized;
            float sideSign = (UnityEngine.Random.value > 0.5f ? 1f : -1f);
            Vector3 ctrlPt = (fromPos + toPos) * 0.5f + perp * (arcHeight * sideSign);

            float t = 0f;
            float trailAccum = 0f;
            Vector3 prevPos = fromPos;
            while (t < flyDur)
            {
                if (obj == null) { CleanupPyroMat(orbMat); yield break; }
                float dt = Time.unscaledDeltaTime;
                t += dt;
                trailAccum += dt;
                float p = Mathf.Clamp01(t / flyDur);
                float ease = p * p * (1.85f - 0.85f * p);
                Vector3 a = Vector3.Lerp(fromPos, ctrlPt, ease);
                Vector3 b = Vector3.Lerp(ctrlPt, toPos, ease);
                Vector3 curPos = Vector3.Lerp(a, b, ease);
                obj.transform.position = curPos;

                Vector3 vel = curPos - prevPos;
                if (vel.sqrMagnitude > 0.01f)
                {
                    float ang = Mathf.Atan2(vel.y, vel.x) * Mathf.Rad2Deg;
                    rt.localRotation = Quaternion.Euler(0f, 0f, ang);
                }
                rt.localScale = Vector3.one * Mathf.Lerp(0.82f, 1.0f, p);
                img.color = new Color(1f, 1f, 1f, Mathf.Clamp01(p / 0.12f));

                if (trailAccum >= 0.024f)
                {
                    trailAccum = 0f;
                    Vector2 backDrift = vel.sqrMagnitude > 0.01f ? -((Vector2)vel.normalized * 18f) : Vector2.zero;
                    host.StartCoroutine(SpawnPyroTrailPuff(layer, null, addMat, curPos, backDrift, scale * 0.45f, false));
                }
                prevPos = curPos;
                yield return null;
            }
            if (obj != null) GameObject.Destroy(obj);
            CleanupPyroMat(orbMat);

            yield return SpawnVolumetricBlast(host, layer, null, addMat, toPos, scale * blastScaleMultiplier, 0.36f, 10);
        }

        private static IEnumerator SpawnVolumetricFireLanceAndBlast(
            MonoBehaviour host, Transform layer, Material addMat,
            Vector3 fromPos, Vector3 toPos, float flyDur, float scale)
        {
            if (layer == null) yield break;
            var obj = new GameObject("PyroVolumetricLance");
            obj.transform.SetParent(layer, false);
            var rt = obj.AddComponent<RectTransform>();
            rt.anchorMin = new Vector2(0.5f, 0.5f);
            rt.anchorMax = new Vector2(0.5f, 0.5f);
            // Sleek, piercing straight fire-lance proportions (distinct from curved SingleFireball)
            rt.sizeDelta = new Vector2(138f * scale, 34f * scale);
            obj.transform.position = fromPos;

            Material orbMat = s_pyroVolOrbShader != null ? new Material(s_pyroVolOrbShader) : null;
            if (orbMat != null) orbMat.SetFloat("_Seed", UnityEngine.Random.Range(0.5f, 41f));
            var img = obj.AddComponent<RawImage>();
            if (orbMat != null) img.material = orbMat;
            img.color = new Color(1f, 0.94f, 0.72f, 0f);
            img.raycastTarget = false;

            Vector3 dirTotal = toPos - fromPos;
            float baseAng = Mathf.Atan2(dirTotal.y, dirTotal.x) * Mathf.Rad2Deg;
            rt.localRotation = Quaternion.Euler(0f, 0f, baseAng);

            float t = 0f;
            float trailAccum = 0f;
            while (t < flyDur)
            {
                if (obj == null) { CleanupPyroMat(orbMat); yield break; }
                float dt = Time.unscaledDeltaTime;
                t += dt;
                trailAccum += dt;
                float p = Mathf.Clamp01(t / flyDur);
                float ease = p * p * (1.8f - 0.8f * p);
                Vector3 curPos = Vector3.Lerp(fromPos, toPos, ease);
                obj.transform.position = curPos;
                rt.localScale = Vector3.one * Mathf.Lerp(0.85f, 1.0f, p);
                img.color = new Color(1f, 0.94f, 0.72f, Mathf.Clamp01(p / 0.10f));

                if (trailAccum >= 0.026f)
                {
                    trailAccum = 0f;
                    Vector2 backDrift = dirTotal.sqrMagnitude > 0.01f ? -((Vector2)dirTotal.normalized * 16f) : Vector2.zero;
                    host.StartCoroutine(SpawnPyroTrailPuff(layer, null, addMat, curPos, backDrift, scale * 0.34f, false));
                }
                yield return null;
            }
            if (obj != null) GameObject.Destroy(obj);
            CleanupPyroMat(orbMat);

            // Compact, restrained luminous burst directly on the Commander HP bar (never oversized!)
            yield return SpawnVolumetricBlast(host, layer, null, addMat, toPos, scale * 0.60f, 0.30f, 8);
        }

        private static IEnumerator SpawnVolumetricBlast(
            MonoBehaviour host, Transform layer, Texture2D smokeTex, Material addMat,
            Vector3 pos, float scale, float dur, int sparkCount)
        {
            if (layer == null) yield break;
            host.StartCoroutine(SpawnPyroShockwaveRing(layer, pos, new Color(1f, 0.62f, 0.16f, 0.85f), 178f * scale, 0.22f));
            host.StartCoroutine(SpawnPyroImpactSparksAndSmoke(layer, null, addMat, pos, Mathf.Clamp(sparkCount, 8, 12), 0, scale * 0.72f));

            var obj = new GameObject("PyroVolumetricBlast");
            obj.transform.SetParent(layer, false);
            var rt = obj.AddComponent<RectTransform>();
            rt.anchorMin = new Vector2(0.5f, 0.5f);
            rt.anchorMax = new Vector2(0.5f, 0.5f);
            rt.sizeDelta = new Vector2(162f * scale, 162f * scale);
            obj.transform.position = pos;
            float baseRot = UnityEngine.Random.Range(0f, 360f);
            rt.localRotation = Quaternion.Euler(0f, 0f, baseRot);

            Material blastMat = s_pyroVolBlastShader != null ? new Material(s_pyroVolBlastShader) : null;
            if (blastMat != null)
            {
                blastMat.SetFloat("_Seed", UnityEngine.Random.Range(0.5f, 47f));
                blastMat.SetFloat("_Progress", 0f);
            }
            var img = obj.AddComponent<RawImage>();
            if (blastMat != null) img.material = blastMat;
            img.color = Color.white;
            img.raycastTarget = false;

            float t = 0f;
            while (t < dur)
            {
                if (obj == null) { CleanupPyroMat(blastMat); yield break; }
                t += Time.unscaledDeltaTime;
                float p = Mathf.Clamp01(t / dur);
                if (blastMat != null) blastMat.SetFloat("_Progress", p);
                rt.localRotation = Quaternion.Euler(0f, 0f, baseRot + p * 16f);
                yield return null;
            }
            if (obj != null) GameObject.Destroy(obj);
            CleanupPyroMat(blastMat);
        }

        private static IEnumerator SpawnPyroClusterBlast(
            MonoBehaviour host, Transform layer, Texture2D blastTex, Texture2D smokeTex, Material addMat, Vector3 pos, float scale, float dur)
        {
            // Clean Luminous Additive GPU Impact Burst (ZERO static clipart, ZERO black soot!)
            yield return SpawnVolumetricBlast(host, layer, null, addMat, pos, scale * 0.98f, 0.40f, 12);
        }

        private static IEnumerator SpawnDelayedVolumetricBlast(
            MonoBehaviour host, Transform layer, Material addMat, Vector3 pos, float delay, float scale, float dur, int sparkCount)
        {
            if (delay > 0f) yield return new WaitForSecondsRealtime(delay);
            yield return SpawnVolumetricBlast(host, layer, null, addMat, pos, scale, dur, sparkCount);
        }

        private static IEnumerator SpawnVolumetricRowFlameWave(
            MonoBehaviour host, Transform layer, Material addMat, Vector3 originPos, Vector3 rowLeftPos, Vector3 rowRightPos, bool casterIsHuman, float scale)
        {
            if (layer == null) yield break;
            Vector3 rowMid = (rowLeftPos + rowRightPos) * 0.5f;
            float rowSpan = Mathf.Max(760f, Vector3.Distance(rowLeftPos, rowRightPos) + 240f);
            float travelDist = Mathf.Max(210f, Mathf.Abs(rowMid.y - originPos.y) + 150f);

            var obj = new GameObject("PyroVolumetricFlameWave");
            obj.transform.SetParent(layer, false);
            var rt = obj.AddComponent<RectTransform>();
            rt.anchorMin = new Vector2(0.5f, 0.5f);
            rt.anchorMax = new Vector2(0.5f, 0.5f);
            rt.sizeDelta = new Vector2(rowSpan, travelDist * scale);

            // Position the wave canvas spanning from the burning spell card forward past the entire defender row!
            float dirSign = casterIsHuman ? 1f : -1f;
            obj.transform.position = new Vector3(rowMid.x, Mathf.Lerp(originPos.y, rowMid.y, 0.58f) + dirSign * 26f, rowMid.z);
            rt.localScale = new Vector3(1f, dirSign, 1f);

            Material waveMat = s_pyroFlameWaveShader != null ? new Material(s_pyroFlameWaveShader) : null;
            if (waveMat != null)
            {
                waveMat.SetFloat("_Seed", UnityEngine.Random.Range(0.5f, 43f));
                waveMat.SetFloat("_Progress", 0f);
            }
            var img = obj.AddComponent<RawImage>();
            if (waveMat != null) img.material = waveMat;
            img.color = Color.white;
            img.raycastTarget = false;

            float dur = 0.42f;
            float t = 0f;
            float sparkAccum = 0f;
            while (t < dur)
            {
                if (obj == null) { CleanupPyroMat(waveMat); yield break; }
                float dt = Time.unscaledDeltaTime;
                t += dt;
                sparkAccum += dt;
                float p = Mathf.Clamp01(t / dur);
                if (waveMat != null) waveMat.SetFloat("_Progress", p);

                if (sparkAccum >= 0.022f && p > 0.06f && p < 0.85f)
                {
                    sparkAccum = 0f;
                    float rx = UnityEngine.Random.Range(-0.46f, 0.46f) * rowSpan * Mathf.Lerp(0.35f, 1.0f, p);
                    float ease = 1f - Mathf.Pow(1f - p, 2.3f);
                    float ry = Mathf.Lerp(originPos.y, rowMid.y + dirSign * 65f, ease);
                    Vector3 sparkPos = new Vector3(rowMid.x + rx, ry, rowMid.z);
                    host.StartCoroutine(SpawnPyroTrailPuff(layer, null, addMat, sparkPos, new Vector2(rx * 0.08f, dirSign * 38f), scale * 0.48f, false));
                }
                yield return null;
            }
            if (obj != null) GameObject.Destroy(obj);
            CleanupPyroMat(waveMat);
        }

        private static IEnumerator SpawnVolumetricMeteorCometAndBlast(
            MonoBehaviour host, Transform layer, Material addMat, Vector3 landPos, float fallDur, float scale, float blastScaleMult)
        {
            if (layer == null) yield break;
            Vector3 skyOrigin = landPos + new Vector3(UnityEngine.Random.Range(-175f, -105f), 430f, 0f);

            var obj = new GameObject("PyroVolumetricMeteorComet");
            obj.transform.SetParent(layer, false);
            var rt = obj.AddComponent<RectTransform>();
            rt.anchorMin = new Vector2(0.5f, 0.5f);
            rt.anchorMax = new Vector2(0.5f, 0.5f);
            rt.sizeDelta = new Vector2(152f * scale, 72f * scale);
            obj.transform.position = skyOrigin;

            Material cometMat = s_pyroMeteorCometShader != null ? new Material(s_pyroMeteorCometShader) : null;
            if (cometMat != null) cometMat.SetFloat("_Seed", UnityEngine.Random.Range(0.5f, 47f));
            var img = obj.AddComponent<RawImage>();
            if (cometMat != null) img.material = cometMat;
            img.color = new Color(1f, 0.98f, 0.90f, 0f);
            img.raycastTarget = false;

            Vector3 dir = landPos - skyOrigin;
            float ang = Mathf.Atan2(dir.y, dir.x) * Mathf.Rad2Deg;
            rt.localRotation = Quaternion.Euler(0f, 0f, ang);

            float t = 0f;
            float trailAccum = 0f;
            while (t < fallDur)
            {
                if (obj == null) { CleanupPyroMat(cometMat); yield break; }
                float dt = Time.unscaledDeltaTime;
                t += dt;
                trailAccum += dt;
                float p = Mathf.Clamp01(t / fallDur);
                float ease = p * p * (1.75f - 0.75f * p); // accelerating gravity slam
                Vector3 curPos = Vector3.Lerp(skyOrigin, landPos, ease);
                obj.transform.position = curPos;
                rt.localScale = Vector3.one * Mathf.Lerp(0.76f, 1.06f, p);
                img.color = new Color(1f, 0.98f, 0.90f, Mathf.Clamp01(p / 0.14f));

                if (trailAccum >= 0.022f)
                {
                    trailAccum = 0f;
                    Vector2 backDrift = dir.sqrMagnitude > 0.01f ? -((Vector2)dir.normalized * 22f) : Vector2.zero;
                    host.StartCoroutine(SpawnPyroTrailPuff(layer, null, addMat, curPos, backDrift, scale * 0.50f, false));
                }
                yield return null;
            }
            if (obj != null) GameObject.Destroy(obj);
            CleanupPyroMat(cometMat);

            yield return SpawnVolumetricBlast(host, layer, null, addMat, landPos, scale * blastScaleMult, 0.38f, 12);
        }

        private static IEnumerator SpawnPyroRowWave(
            MonoBehaviour host, Transform layer, Texture2D waveTex, Texture2D smokeTex, Material addMat, Vector3 rowLeftPos, Vector3 rowRightPos, bool casterIsHuman, float scale)
        {
            if (layer == null || waveTex == null) yield break;
            var obj = new GameObject("PyroRowFlameWave");
            obj.transform.SetParent(layer, false);
            var rt = obj.AddComponent<RectTransform>();
            rt.anchorMin = new Vector2(0.5f, 0.5f);
            rt.anchorMax = new Vector2(0.5f, 0.5f);
            float rowSpan = Mathf.Max(430f, Vector3.Distance(rowLeftPos, rowRightPos) * 0.62f);
            rt.sizeDelta = new Vector2(rowSpan, 224f * scale);
            rt.localScale = new Vector3(1f, casterIsHuman ? 1f : -1f, 1f);

            Material liveMat = CreateLiveFlameMat(0.044f, 5.2f, new Vector2(-1.5f, -0.6f), 1.30f);
            var img = obj.AddComponent<RawImage>();
            img.texture = waveTex;
            if (liveMat != null) img.material = liveMat;
            img.color = new Color(1f, 0.94f, 0.80f, 0f);
            img.raycastTarget = false;

            Vector3 startP = rowLeftPos - (rowRightPos - rowLeftPos).normalized * 95f;
            Vector3 endP = rowRightPos + (rowRightPos - rowLeftPos).normalized * 95f;
            float dur = 0.54f;
            float t = 0f;
            float trailAccum = 0f;
            while (t < dur)
            {
                if (obj == null) { CleanupPyroMat(liveMat); yield break; }
                float dt = Time.unscaledDeltaTime;
                t += dt;
                trailAccum += dt;
                float p = Mathf.Clamp01(t / dur);
                Vector3 curPos = Vector3.Lerp(startP, endP, EaseOutCubic(p));
                obj.transform.position = curPos;
                float fadeIn = Mathf.Clamp01(p / 0.14f);
                img.color = new Color(1f, 0.94f, 0.80f, fadeIn);
                if (liveMat != null)
                {
                    float diss = Mathf.Clamp01((p - 0.58f) / 0.42f);
                    liveMat.SetFloat("_Dissolve", diss * diss);
                }
                if (trailAccum >= 0.025f && p < 0.85f)
                {
                    trailAccum = 0f;
                    Vector3 spawnPt = curPos + new Vector3(UnityEngine.Random.Range(-70f, 70f), UnityEngine.Random.Range(-32f, 32f), 0f);
                    host.StartCoroutine(SpawnPyroTrailPuff(layer, smokeTex, addMat, spawnPt, new Vector2(-38f, 24f), scale, true));
                }
                yield return null;
            }
            if (obj != null) GameObject.Destroy(obj);
            CleanupPyroMat(liveMat);
        }

        private static IEnumerator SpawnPyroFallingMeteor(
            MonoBehaviour host, Transform layer, Texture2D meteorTex, Texture2D blastTex, Texture2D smokeTex, Material addMat, Vector3 landPos, float scale)
        {
            if (layer == null) yield break;
            Vector3 startPos = landPos + new Vector3(290f, 360f, 0f);
            var obj = new GameObject("PyroFallingMeteor");
            obj.transform.SetParent(layer, false);
            var rt = obj.AddComponent<RectTransform>();
            rt.anchorMin = new Vector2(0.5f, 0.5f);
            rt.anchorMax = new Vector2(0.5f, 0.5f);
            rt.sizeDelta = new Vector2(204f * scale, 214f * scale);
            obj.transform.position = startPos;

            Material liveMat = CreateLiveFlameMat(0.026f, 4.8f, new Vector2(0.8f, 1.0f), 1.10f);
            var img = obj.AddComponent<RawImage>();
            img.texture = meteorTex;
            if (liveMat != null) img.material = liveMat;
            img.color = new Color(1f, 0.96f, 0.90f, 0f);
            img.raycastTarget = false;

            float fallDur = 0.28f;
            float t = 0f;
            float trailAccum = 0f;
            while (t < fallDur)
            {
                if (obj == null) { CleanupPyroMat(liveMat); yield break; }
                float dt = Time.unscaledDeltaTime;
                t += dt;
                trailAccum += dt;
                float p = Mathf.Clamp01(t / fallDur);
                Vector3 curPos = Vector3.Lerp(startPos, landPos, p * p);
                obj.transform.position = curPos;
                rt.localScale = Vector3.one * Mathf.Lerp(0.72f, 1.15f, p);
                img.color = new Color(1f, 0.96f, 0.90f, Mathf.Clamp01(p / 0.16f));

                if (trailAccum >= 0.018f)
                {
                    trailAccum = 0f;
                    host.StartCoroutine(SpawnPyroTrailPuff(layer, smokeTex, addMat, curPos + new Vector3(26f, 32f, 0f), new Vector2(36f, 48f), scale * 1.15f, true));
                }
                yield return null;
            }
            if (obj != null) GameObject.Destroy(obj);
            CleanupPyroMat(liveMat);

            host.StartCoroutine(TriggerPyroBoardTremor(layer, 8.0f * scale, 0.18f));
            yield return SpawnPyroClusterBlast(host, layer, blastTex, smokeTex, addMat, landPos, scale * 1.08f, 0.50f);
        }

        private static IEnumerator SpawnPyroBurnDetonation(
            MonoBehaviour host, Transform layer, Texture2D blastTex, Texture2D frontTex, Texture2D smokeTex, Material addMat, Vector3 pos, float scale)
        {
            if (layer == null) yield break;
            host.StartCoroutine(SpawnPyroShockwaveRing(layer, pos, new Color(1f, 0.34f, 0.04f, 1f), 285f * scale, 0.28f));
            host.StartCoroutine(SpawnPyroImpactSparksAndSmoke(layer, smokeTex, addMat, pos, 20, 5, scale * 1.05f));

            var root = new GameObject("PyroBurnDetonation");
            root.transform.SetParent(layer, false);
            var rrt = root.AddComponent<RectTransform>();
            rrt.anchorMin = new Vector2(0.5f, 0.5f);
            rrt.anchorMax = new Vector2(0.5f, 0.5f);
            rrt.sizeDelta = new Vector2(180f * scale, 220f * scale);
            root.transform.position = pos;

            Material liveMat = CreateLiveFlameMat(0.045f, 5.0f, new Vector2(0f, -1.6f), 1.50f);
            RawImage crownImg = null;
            RectTransform crownRt = null;
            if (frontTex != null)
            {
                var cObj = new GameObject("DetonateCrown");
                cObj.transform.SetParent(root.transform, false);
                crownRt = cObj.AddComponent<RectTransform>();
                crownRt.anchorMin = new Vector2(0.5f, 0.5f);
                crownRt.anchorMax = new Vector2(0.5f, 0.5f);
                crownRt.sizeDelta = new Vector2(182f * scale, 94f * scale);
                crownImg = cObj.AddComponent<RawImage>();
                crownImg.texture = frontTex;
                if (liveMat != null) crownImg.material = liveMat;
                crownImg.color = new Color(1f, 0.90f, 0.68f, 1f);
                crownImg.raycastTarget = false;
            }

            RawImage burstImg = null;
            RectTransform burstRt = null;
            if (blastTex != null)
            {
                var bObj = new GameObject("DetonateCore");
                bObj.transform.SetParent(root.transform, false);
                burstRt = bObj.AddComponent<RectTransform>();
                burstRt.anchorMin = new Vector2(0.5f, 0.5f);
                burstRt.anchorMax = new Vector2(0.5f, 0.5f);
                burstRt.sizeDelta = new Vector2(198f * scale, 198f * scale);
                burstImg = bObj.AddComponent<RawImage>();
                burstImg.texture = blastTex;
                if (liveMat != null) burstImg.material = liveMat;
                burstImg.color = Color.white;
                burstImg.raycastTarget = false;
            }

            float dur = 0.52f;
            float t = 0f;
            while (t < dur)
            {
                if (root == null) { CleanupPyroMat(liveMat); yield break; }
                t += Time.unscaledDeltaTime;
                float p = Mathf.Clamp01(t / dur);
                if (liveMat != null)
                {
                    float diss = Mathf.Clamp01((p - 0.28f) / 0.72f);
                    liveMat.SetFloat("_Dissolve", diss * diss);
                }
                if (burstRt != null)
                {
                    float sc = p < 0.26f ? Mathf.Lerp(0.15f, 1.18f, EaseOutBack(p / 0.26f)) : Mathf.Lerp(1.18f, 1.36f, (p - 0.26f) / 0.74f);
                    burstRt.localScale = Vector3.one * sc;
                    burstRt.anchoredPosition = new Vector2(0f, p * 34f);
                }
                if (crownRt != null)
                {
                    crownRt.anchoredPosition = new Vector2(0f, Mathf.Lerp(-54f, 68f, EaseOutCubic(p)));
                    crownRt.localScale = new Vector3(Mathf.Lerp(0.85f, 1.30f, p), Mathf.Lerp(0.75f, 1.55f, p), 1f);
                }
                yield return null;
            }
            if (root != null) GameObject.Destroy(root);
            CleanupPyroMat(liveMat);
        }

        private static IEnumerator SpawnPyroAllyGoldenSurge(
            MonoBehaviour host, Transform layer, Vector3 originPos, Texture2D rimTex, Texture2D bloomTex, Texture2D sparkTex, Material addMat, Vector3 pos, float scale)
        {
            if (layer == null) yield break;

            // Phase A: Sleek golden-amber energy orb flies from under the burning spell card to the buffed ally (0.18s)
            float flyDur = 0.18f;
            if (Vector3.Distance(originPos, pos) > 20f)
            {
                var orbObj = new GameObject("PyroGoldenBuffOrb");
                orbObj.transform.SetParent(layer, false);
                var ort = orbObj.AddComponent<RectTransform>();
                ort.anchorMin = new Vector2(0.5f, 0.5f);
                ort.anchorMax = new Vector2(0.5f, 0.5f);
                ort.sizeDelta = new Vector2(78f * scale, 78f * scale);
                orbObj.transform.position = originPos;

                var oimg = orbObj.AddComponent<RawImage>();
                oimg.texture = bloomTex != null ? bloomTex : sparkTex;
                oimg.material = addMat;
                oimg.color = new Color(1f, 0.86f, 0.34f, 0.95f);
                oimg.raycastTarget = false;

                Vector3 midCtrl = (originPos + pos) * 0.5f + new Vector3(UnityEngine.Random.Range(-28f, 28f), 42f, 0f);
                float ft = 0f;
                float trailAcc = 0f;
                while (ft < flyDur)
                {
                    if (orbObj == null) yield break;
                    float dt = Time.unscaledDeltaTime;
                    ft += dt;
                    trailAcc += dt;
                    float p = Mathf.Clamp01(ft / flyDur);
                    float ep = EaseOutCubic(p);
                    Vector3 a = Vector3.Lerp(originPos, midCtrl, ep);
                    Vector3 b = Vector3.Lerp(midCtrl, pos, ep);
                    Vector3 cur = Vector3.Lerp(a, b, ep);
                    orbObj.transform.position = cur;
                    ort.localScale = Vector3.one * Mathf.Lerp(0.75f, 1.15f, p);

                    if (trailAcc >= 0.025f && sparkTex != null)
                    {
                        trailAcc = 0f;
                        host.StartCoroutine(SpawnPyroTrailPuff(layer, null, addMat, cur, new Vector2(0f, 18f), scale * 0.42f, false));
                    }
                    yield return null;
                }
                if (orbObj != null) GameObject.Destroy(orbObj);
            }

            // Phase B: Clean luminous additive golden surge hugging the ally card (ZERO opaque rectangle!)
            host.StartCoroutine(SpawnPyroShockwaveRing(layer, pos, new Color(1f, 0.84f, 0.30f, 0.92f), 215f * scale, 0.30f));

            var root = new GameObject("PyroAllyGoldenSurge");
            root.transform.SetParent(layer, false);
            var rrt = root.AddComponent<RectTransform>();
            rrt.anchorMin = new Vector2(0.5f, 0.5f);
            rrt.anchorMax = new Vector2(0.5f, 0.5f);
            rrt.sizeDelta = new Vector2(180f * scale, 230f * scale);
            root.transform.position = pos;

            // Soft additive radial golden bloom at card center
            RawImage bloomImg = null;
            RectTransform bloomRt = null;
            if (bloomTex != null)
            {
                var bObj = new GameObject("GoldenCoreBloom");
                bObj.transform.SetParent(root.transform, false);
                bloomRt = bObj.AddComponent<RectTransform>();
                bloomRt.anchorMin = new Vector2(0.5f, 0.5f);
                bloomRt.anchorMax = new Vector2(0.5f, 0.5f);
                bloomRt.sizeDelta = new Vector2(210f * scale, 210f * scale);
                bloomImg = bObj.AddComponent<RawImage>();
                bloomImg.texture = bloomTex;
                bloomImg.material = addMat;
                bloomImg.color = new Color(1f, 0.82f, 0.28f, 0f);
                bloomImg.raycastTarget = false;
            }

            // Transparent-edge rim glow hugging the card frame with Additive blend
            RawImage rimImg = null;
            RectTransform rimRt = null;
            if (rimTex != null)
            {
                var wObj = new GameObject("GoldenRimAura");
                wObj.transform.SetParent(root.transform, false);
                rimRt = wObj.AddComponent<RectTransform>();
                rimRt.anchorMin = new Vector2(0.5f, 0.5f);
                rimRt.anchorMax = new Vector2(0.5f, 0.5f);
                rimRt.sizeDelta = new Vector2(168f * scale, 216f * scale);
                rimImg = wObj.AddComponent<RawImage>();
                rimImg.texture = rimTex;
                rimImg.material = addMat;
                rimImg.color = new Color(1f, 0.84f, 0.32f, 0f);
                rimImg.raycastTarget = false;
            }

            // 18 rising sunlit-gold flame embers spiraling upward
            const int spCount = 18;
            RectTransform[] spRts = new RectTransform[spCount];
            RawImage[] spImgs = new RawImage[spCount];
            float[] spX = new float[spCount];
            float[] spPhase = new float[spCount];
            for (int i = 0; i < spCount; i++)
            {
                var sObj = new GameObject($"GoldEmber_{i}");
                sObj.transform.SetParent(root.transform, false);
                var srt = sObj.AddComponent<RectTransform>();
                srt.anchorMin = new Vector2(0.5f, 0.5f);
                srt.anchorMax = new Vector2(0.5f, 0.5f);
                float sz = UnityEngine.Random.Range(11f, 24f);
                srt.sizeDelta = new Vector2(sz, sz);
                var simg = sObj.AddComponent<RawImage>();
                simg.texture = sparkTex != null ? sparkTex : bloomTex;
                simg.material = addMat;
                simg.color = new Color(1f, 0.88f, 0.42f, 0f);
                simg.raycastTarget = false;
                spRts[i] = srt;
                spImgs[i] = simg;
                spX[i] = UnityEngine.Random.Range(-62f, 62f);
                spPhase[i] = i / (float)spCount;
            }

            float dur = 0.54f;
            float t = 0f;
            while (t < dur)
            {
                if (root == null) yield break;
                t += Time.unscaledDeltaTime;
                float p = Mathf.Clamp01(t / dur);
                float env = Mathf.Sin(p * Mathf.PI);

                if (bloomRt != null && bloomImg != null)
                {
                    bloomRt.localScale = Vector3.one * Mathf.Lerp(0.65f, 1.32f, EaseOutCubic(p));
                    bloomImg.color = new Color(1f, 0.80f, 0.25f, env * 0.62f);
                }
                if (rimRt != null && rimImg != null)
                {
                    rimRt.localScale = Vector3.one * Mathf.Lerp(0.94f, 1.08f, EaseOutCubic(p));
                    rimImg.color = new Color(1f, 0.86f, 0.34f, env * 0.92f);
                }
                for (int i = 0; i < spCount; i++)
                {
                    if (spRts[i] == null || spImgs[i] == null) continue;
                    float lp = Mathf.Clamp01((p - spPhase[i] * 0.30f) / 0.70f);
                    float y = Mathf.Lerp(-82f, 108f, lp);
                    float x = spX[i] + Mathf.Sin(lp * 7.6f + i) * 18f;
                    spRts[i].anchoredPosition = new Vector2(x, y);
                    spImgs[i].color = new Color(1f, 0.90f, 0.44f, Mathf.Sin(lp * Mathf.PI));
                }
                yield return null;
            }
            if (root != null) GameObject.Destroy(root);
        }

        /// Phase 3 (overlapping last 0.08s of Phase 2):
        ///   - Level 1 (T1-T3 Single Target, ~0.92s total): Blazing fireball bolt -> localized crimson-gold impact burst.
        ///   - Level 2 (T4-T5 / AoE Row Sweep, ~1.18s total): Wide roaring crescent flame wave sweeping enemy row + staggered impact bursts.
        ///   - Level 3 (T6-T7 Apex Cataclysm, ~1.38s total): Double volcanic shockwave + 3 cascading crimson-gold meteors + screen tremor.
        /// </summary>
        public static IEnumerator AnimatePyroSpellSequence(
            MonoBehaviour coroutineHost,
            GameObject spellCardVisual,
            Transform fxLayer,
            Vector3 startPos,
            Vector3 centerPos,
            Vector3 targetPos,
            Vector3 rowLeftPos,
            Vector3 rowRightPos,
            int tierLevel,
            bool casterIsHuman,
            Action onComplete = null)
        {
            Transform layer = fxLayer != null ? fxLayer : (spellCardVisual != null ? spellCardVisual.transform.parent : null);
            if (layer == null)
            {
                if (spellCardVisual != null) GameObject.Destroy(spellCardVisual);
                onComplete?.Invoke();
                yield break;
            }

            if (s_cardBurnCharFrameTex == null)
                s_cardBurnCharFrameTex = Resources.Load<Texture2D>("StatusVFX/vfx_card_burn_char_frame");
            if (s_pyroFireballTex == null)
                s_pyroFireballTex = Resources.Load<Texture2D>("StatusVFX/vfx_spell_pyro_fireball");
            if (s_pyroImpactBurstTex == null)
                s_pyroImpactBurstTex = Resources.Load<Texture2D>("StatusVFX/vfx_spell_pyro_impact_burst");
            if (s_pyroWaveTex == null)
                s_pyroWaveTex = Resources.Load<Texture2D>("StatusVFX/vfx_spell_pyro_wave");
            if (s_pyroBurnFrontTex == null)
                s_pyroBurnFrontTex = Resources.Load<Texture2D>("StatusVFX/vfx_pyro_card_burn_front");

            Material addMat = MonsterCardGame.UI.VFX.CardStatusParticleVFX.GetAdditiveUIMaterial();
            int level = Mathf.Clamp(tierLevel, 1, 3);

            // ---------------- PHASE 1 (0.22s): Fly Spell Card to Center Battlefield ----------------
            var rootObj = new GameObject("PyroSpellCastRoot");
            rootObj.transform.SetParent(layer, false);
            var rootRt = rootObj.AddComponent<RectTransform>();
            rootRt.anchorMin = new Vector2(0.5f, 0.5f);
            rootRt.anchorMax = new Vector2(0.5f, 0.5f);
            rootRt.pivot = new Vector2(0.5f, 0.5f);
            Vector2 cardSize = new Vector2(132f, 186f);
            rootRt.sizeDelta = cardSize;
            rootObj.transform.position = startPos;
            rootObj.transform.localScale = Vector3.one * 0.72f;

            var clipObj = new GameObject("PyroBurnClip");
            clipObj.transform.SetParent(rootObj.transform, false);
            var clipRt = clipObj.AddComponent<RectTransform>();
            clipRt.anchorMin = Vector2.zero;
            clipRt.anchorMax = Vector2.one;
            clipRt.offsetMin = Vector2.zero;
            clipRt.offsetMax = Vector2.zero;
            clipObj.AddComponent<RectMask2D>();

            var holderObj = new GameObject("PyroCardHolder");
            holderObj.transform.SetParent(clipObj.transform, false);
            var holderRt = holderObj.AddComponent<RectTransform>();
            holderRt.anchorMin = new Vector2(0.5f, 0.5f);
            holderRt.anchorMax = new Vector2(0.5f, 0.5f);
            holderRt.sizeDelta = cardSize;
            holderRt.anchoredPosition = Vector2.zero;

            if (spellCardVisual != null)
            {
                spellCardVisual.transform.SetParent(holderObj.transform, false);
                var bRt = spellCardVisual.GetComponent<RectTransform>();
                if (bRt != null)
                {
                    bRt.anchorMin = new Vector2(0.5f, 0.5f);
                    bRt.anchorMax = new Vector2(0.5f, 0.5f);
                    bRt.sizeDelta = cardSize;
                    bRt.anchoredPosition = Vector2.zero;
                    bRt.localScale = Vector3.one;
                    bRt.localRotation = Quaternion.identity;
                }
            }

            float flyDur = 0.20f;
            float t = 0f;
            float targetCardScale = level >= 3 ? 1.12f : (level == 2 ? 1.06f : 1.00f);
            while (t < flyDur)
            {
                if (rootObj == null) { onComplete?.Invoke(); yield break; }
                t += Time.unscaledDeltaTime;
                float p = Mathf.Clamp01(t / flyDur);
                float e = EaseOutCubic(p);
                rootObj.transform.position = Vector3.Lerp(startPos, centerPos, e);
                rootObj.transform.localScale = Vector3.one * Mathf.Lerp(0.72f, targetCardScale, EaseOutBack(p));
                yield return null;
            }
            if (rootObj == null) { onComplete?.Invoke(); yield break; }
            rootObj.transform.position = centerPos;
            rootObj.transform.localScale = Vector3.one * targetCardScale;

            // Brief 0.08s beat so the player clearly sees the card right before it catches fire!
            yield return new WaitForSecondsRealtime(0.08f);
            if (rootObj == null) { onComplete?.Invoke(); yield break; }

            // ---------------- PHASE 2 (0.48s): Crisp Visible Bottom-to-Top Card Incineration ----------------
            var charObj = new GameObject("PyroCharGlow");
            charObj.transform.SetParent(rootObj.transform, false);
            var charRt = charObj.AddComponent<RectTransform>();
            charRt.anchorMin = Vector2.zero;
            charRt.anchorMax = Vector2.one;
            charRt.offsetMin = new Vector2(-12f, -12f);
            charRt.offsetMax = new Vector2(12f, 12f);
            var charImg = charObj.AddComponent<RawImage>();
            charImg.texture = s_cardBurnCharFrameTex;
            charImg.color = new Color(1.0f, 0.48f, 0.12f, 0f);
            charImg.raycastTarget = false;
            if (addMat != null) charImg.material = addMat;

            // Dedicated hand-painted burning parchment & charred-ash fire front riding up the card!
            var burnLineObj = new GameObject("PyroBurnEdgeFlame");
            burnLineObj.transform.SetParent(rootObj.transform, false);
            var burnLineRt = burnLineObj.AddComponent<RectTransform>();
            burnLineRt.anchorMin = new Vector2(0.5f, 0f);
            burnLineRt.anchorMax = new Vector2(0.5f, 0f);
            burnLineRt.pivot = new Vector2(0.5f, 0.5f);
            // Exact 2:1 native aspect ratio (512x256) matching the card width cleanly with 0% stretch!
            float stripW = cardSize.x * 1.18f;
            burnLineRt.sizeDelta = new Vector2(stripW, stripW * 0.5f);
            burnLineRt.anchoredPosition = new Vector2(0f, 0f);
            var burnLineImg = burnLineObj.AddComponent<RawImage>();
            burnLineImg.texture = s_pyroBurnFrontTex != null ? s_pyroBurnFrontTex : s_cardBurnCharFrameTex;
            burnLineImg.color = new Color(1.0f, 1.0f, 1.0f, 0f);
            burnLineImg.raycastTarget = false;
            // Standard alpha-blended material so the dark charred ash cracks stay crisp & opaque under the bright flames!

            var emberObj = new GameObject("PyroEmberParticles");
            emberObj.transform.SetParent(rootObj.transform, false);
            var emberRt = emberObj.AddComponent<RectTransform>();
            emberRt.anchorMin = new Vector2(0.5f, 0.5f);
            emberRt.anchorMax = new Vector2(0.5f, 0.5f);
            emberRt.sizeDelta = new Vector2(cardSize.x + 68f, cardSize.y + 84f);
            var emberVfx = emberObj.AddComponent<MonsterCardGame.UI.VFX.CardStatusParticleVFX>();
            emberVfx.Configure(MonsterCardGame.UI.VFX.CardStatusParticleVFX.EffectKind.CardIncinerate);

            var cardCg = holderObj.AddComponent<CanvasGroup>();
            float burnDur = 0.48f;
            float launchPoint = burnDur * 0.78f; // Launch Phase 3 right as the final top edge burns away!
            bool phase3Launched = false;

            t = 0f;
            while (t < burnDur)
            {
                if (rootObj == null) break;
                t += Time.unscaledDeltaTime;
                float p = Mathf.Clamp01(t / burnDur);
                float ease = p * p * (3f - 2f * p);

                // Clip bottom-to-top while keeping unburned top half 100% solid & readable!
                float cut = ease * cardSize.y;
                clipRt.offsetMin = new Vector2(0f, cut);
                holderRt.anchoredPosition = new Vector2(0f, -cut * 0.5f);
                burnLineRt.anchoredPosition = new Vector2(0f, cut + 6f);

                // Vivid burning parchment edge & charred ash riding right along the rising burn line
                float lineA = p < 0.12f ? Mathf.Lerp(0f, 1f, p / 0.12f) : (p > 0.88f ? Mathf.Lerp(1f, 0f, (p - 0.88f) / 0.12f) : 1f);
                burnLineImg.color = new Color(1.0f, 1.0f, 1.0f, lineA);
                burnLineRt.localScale = new Vector3(1.0f, Mathf.Lerp(0.94f, 1.08f, Mathf.Sin(p * Mathf.PI)), 1f);

                float glowA = p < 0.20f ? Mathf.Lerp(0f, 1f, p / 0.20f) : Mathf.Lerp(1f, 0f, (p - 0.20f) / 0.80f);
                charImg.color = new Color(1.0f, Mathf.Lerp(0.42f, 0.88f, p), 0.14f, glowA);
                cardCg.alpha = p < 0.78f ? 1.0f : Mathf.Lerp(1.0f, 0.0f, (p - 0.78f) / 0.22f);

                // Subtle intense burn tremor
                float shakeAmp = level >= 3 ? 4.2f : 2.2f;
                rootObj.transform.position = centerPos + new Vector3(
                    Mathf.Sin(t * 68f) * shakeAmp * (1f - p * 0.4f),
                    Mathf.Cos(t * 54f) * (shakeAmp * 0.6f) * (1f - p * 0.4f),
                    0f);

                if (!phase3Launched && t >= launchPoint && coroutineHost != null)
                {
                    phase3Launched = true;
                    coroutineHost.StartCoroutine(ExecutePyroPhase3Impact(
                        coroutineHost, layer, centerPos, targetPos, rowLeftPos, rowRightPos, level, casterIsHuman, addMat));
                }
                yield return null;
            }

            if (!phase3Launched && coroutineHost != null)
            {
                coroutineHost.StartCoroutine(ExecutePyroPhase3Impact(
                    coroutineHost, layer, centerPos, targetPos, rowLeftPos, rowRightPos, level, casterIsHuman, addMat));
            }

            if (rootObj != null) GameObject.Destroy(rootObj);
            onComplete?.Invoke();
        }

        private static IEnumerator ExecutePyroPhase3Impact(
            MonoBehaviour host,
            Transform layer,
            Vector3 centerPos,
            Vector3 targetPos,
            Vector3 rowLeftPos,
            Vector3 rowRightPos,
            int level,
            bool casterIsHuman,
            Material addMat)
        {
            if (layer == null) yield break;

            if (level == 1)
            {
                // LEVEL 1 (Single Target Bolt): Fast crimson-gold fireball -> crisp localized impact burst!
                yield return AnimatePyroFireballBolt(layer, centerPos, targetPos, 0.18f, 96f, addMat);
                yield return AnimatePyroImpactBurst(layer, targetPos, 0.28f, 165f, 1.0f, addMat);
            }
            else if (level == 2)
            {
                // LEVEL 2 (AoE / Row Sweep): Extra-wide roaring crescent flame wave spanning ALL 6 enemy slots + 3 staggered bursts!
                Vector3 rowMid = (rowLeftPos + rowRightPos) * 0.5f;
                float rowWidth = Mathf.Max(720f, Vector3.Distance(rowLeftPos, rowRightPos) + 340f);
                if (host != null)
                {
                    host.StartCoroutine(AnimatePyroFlameWave(layer, centerPos, rowMid, rowWidth, casterIsHuman, 0.44f, addMat));
                }
                yield return new WaitForSecondsRealtime(0.16f);
                if (host != null)
                {
                    host.StartCoroutine(AnimatePyroImpactBurst(layer, Vector3.Lerp(rowLeftPos, rowRightPos, 0.18f), 0.30f, 175f, 1.0f, addMat));
                    yield return new WaitForSecondsRealtime(0.06f);
                    host.StartCoroutine(AnimatePyroImpactBurst(layer, rowMid, 0.32f, 210f, 1.1f, addMat));
                    yield return new WaitForSecondsRealtime(0.06f);
                    host.StartCoroutine(AnimatePyroImpactBurst(layer, Vector3.Lerp(rowLeftPos, rowRightPos, 0.82f), 0.30f, 175f, 1.0f, addMat));
                }
            }
            else
            {
                // LEVEL 3 (Apex Cataclysm T6-T7): Pure relentless multi-wave Meteor Rain falling from the sky (NO Level 2 wave!)
                if (host != null)
                {
                    // Center ignition flash
                    host.StartCoroutine(AnimatePyroImpactBurst(layer, centerPos, 0.28f, 220f, 1.15f, addMat));

                    // 7 blazing crimson-gold meteors raining rapidly from above across the enemy board & commander!
                    Vector3 rowMid = (rowLeftPos + rowRightPos) * 0.5f;
                    Vector3[] impactPts = {
                        Vector3.Lerp(rowLeftPos, rowRightPos, 0.12f),
                        Vector3.Lerp(rowLeftPos, rowRightPos, 0.52f),
                        Vector3.Lerp(rowLeftPos, rowRightPos, 0.88f),
                        targetPos,
                        Vector3.Lerp(rowLeftPos, rowRightPos, 0.30f) + new Vector3(0f, 22f, 0f),
                        Vector3.Lerp(rowLeftPos, rowRightPos, 0.72f) + new Vector3(0f, -18f, 0f),
                        rowMid
                    };
                    float[] boltSizes  = { 112f, 128f, 114f, 142f, 118f, 122f, 148f };
                    float[] burstSizes = { 190f, 215f, 195f, 250f, 200f, 210f, 265f };

                    float skyDir = casterIsHuman ? 1f : -1f;
                    for (int m = 0; m < impactPts.Length; m++)
                    {
                        Vector3 dst = impactPts[m];
                        float slantX = ((m % 2 == 0) ? -125f : -75f) + UnityEngine.Random.Range(-25f, 25f);
                        Vector3 skySrc = dst + new Vector3(slantX, 310f * skyDir, 0f);
                        host.StartCoroutine(AnimatePyroMeteorStrike(layer, skySrc, dst, 0.19f, boltSizes[m], burstSizes[m], addMat));

                        if ((m == 2 || m == 6) && BattleUIManager.Instance != null)
                        {
                            BattleUIManager.Instance.ShakeScreen();
                        }
                        yield return new WaitForSecondsRealtime(0.075f);
                    }
                }
            }
        }

        private static IEnumerator AnimatePyroMeteorStrike(Transform layer, Vector3 fromPos, Vector3 toPos, float flyDur, float boltSize, float burstSize, Material addMat)
        {
            yield return AnimatePyroFireballBolt(layer, fromPos, toPos, flyDur, boltSize, addMat);
            yield return AnimatePyroImpactBurst(layer, toPos, 0.34f, burstSize, 1.15f, addMat);
        }

        private static IEnumerator AnimatePyroFireballBolt(Transform layer, Vector3 fromPos, Vector3 toPos, float duration, float size, Material addMat)
        {
            if (layer == null || s_pyroFireballTex == null) yield break;

            var obj = new GameObject("PyroFireballBolt");
            obj.transform.SetParent(layer, false);
            var rt = obj.AddComponent<RectTransform>();
            rt.anchorMin = new Vector2(0.5f, 0.5f);
            rt.anchorMax = new Vector2(0.5f, 0.5f);
            rt.sizeDelta = new Vector2(size, size);
            obj.transform.position = fromPos;

            Vector3 dir = toPos - fromPos;
            float angle = Mathf.Atan2(dir.y, dir.x) * Mathf.Rad2Deg - 90f; // Texture points straight UP
            rt.localRotation = Quaternion.Euler(0f, 0f, angle);

            var img = obj.AddComponent<RawImage>();
            img.texture = s_pyroFireballTex;
            img.color = Color.white;
            img.raycastTarget = false;
            if (addMat != null) img.material = addMat;

            float t = 0f;
            while (t < duration)
            {
                if (obj == null) yield break;
                t += Time.unscaledDeltaTime;
                float p = Mathf.Clamp01(t / duration);
                float e = p * p; // Accelerating fiery rocket strike!
                obj.transform.position = Vector3.Lerp(fromPos, toPos, e);
                float stretchY = Mathf.Lerp(0.85f, 1.38f, p);
                float scaleX = Mathf.Lerp(0.75f, 1.05f, p);
                rt.localScale = new Vector3(scaleX, stretchY, 1f);
                yield return null;
            }
            if (obj != null) GameObject.Destroy(obj);
        }

        private static IEnumerator AnimatePyroImpactBurst(Transform layer, Vector3 pos, float duration, float maxSize, float intensity, Material addMat)
        {
            if (layer == null || s_pyroImpactBurstTex == null) yield break;

            var obj = new GameObject("PyroImpactBurst");
            obj.transform.SetParent(layer, false);
            var rt = obj.AddComponent<RectTransform>();
            rt.anchorMin = new Vector2(0.5f, 0.5f);
            rt.anchorMax = new Vector2(0.5f, 0.5f);
            rt.sizeDelta = new Vector2(maxSize, maxSize);
            obj.transform.position = pos;
            float baseRot = UnityEngine.Random.Range(0f, 360f);

            var img = obj.AddComponent<RawImage>();
            img.texture = s_pyroImpactBurstTex;
            img.color = Color.white;
            img.raycastTarget = false;
            if (addMat != null) img.material = addMat;

            float t = 0f;
            while (t < duration)
            {
                if (obj == null) yield break;
                t += Time.unscaledDeltaTime;
                float p = Mathf.Clamp01(t / duration);
                float sc = Mathf.Lerp(0.28f, 1.22f * intensity, EaseOutCubic(p));
                rt.localScale = new Vector3(sc, sc, 1f);
                rt.localRotation = Quaternion.Euler(0f, 0f, baseRot + p * 34f);
                float a = p < 0.22f ? Mathf.Lerp(0.7f, 1.0f, p / 0.22f) : Mathf.Lerp(1.0f, 0f, (p - 0.22f) / 0.78f);
                img.color = new Color(1.0f, Mathf.Lerp(1.0f, 0.65f, p), Mathf.Lerp(0.95f, 0.35f, p), a);
                yield return null;
            }
            if (obj != null) GameObject.Destroy(obj);
        }

        private static IEnumerator AnimatePyroFlameWave(Transform layer, Vector3 fromCenter, Vector3 targetRowMid, float waveWidth, bool upward, float duration, Material addMat)
        {
            if (layer == null || s_pyroWaveTex == null) yield break;

            var obj = new GameObject("PyroFlameWave");
            obj.transform.SetParent(layer, false);
            var rt = obj.AddComponent<RectTransform>();
            rt.anchorMin = new Vector2(0.5f, 0.5f);
            rt.anchorMax = new Vector2(0.5f, 0.5f);
            rt.sizeDelta = new Vector2(waveWidth, waveWidth * 0.42f);
            obj.transform.position = fromCenter;

            var img = obj.AddComponent<RawImage>();
            img.texture = s_pyroWaveTex;
            img.color = Color.white;
            img.raycastTarget = false;
            if (addMat != null) img.material = addMat;

            float flipY = upward ? 1f : -1f;
            Vector3 overshoot = targetRowMid + (targetRowMid - fromCenter) * 0.32f;

            float t = 0f;
            while (t < duration)
            {
                if (obj == null) yield break;
                t += Time.unscaledDeltaTime;
                float p = Mathf.Clamp01(t / duration);
                float e = EaseOutQuad(p);
                obj.transform.position = Vector3.Lerp(fromCenter, overshoot, e);
                float sx = Mathf.Lerp(0.46f, 1.36f, EaseOutCubic(p));
                float sy = Mathf.Lerp(0.44f, 1.10f, EaseOutCubic(p)) * flipY;
                rt.localScale = new Vector3(sx, sy, 1f);
                float a = p < 0.18f ? Mathf.Lerp(0f, 1.0f, p / 0.18f) : Mathf.Lerp(1.0f, 0f, Mathf.Pow((p - 0.18f) / 0.82f, 1.35f));
                img.color = new Color(1.0f, Mathf.Lerp(1.0f, 0.72f, p), Mathf.Lerp(0.95f, 0.40f, p), a);
                yield return null;
            }
            if (obj != null) GameObject.Destroy(obj);
        }

        // Easing Functions
        private static float EaseOutBack(float x)
        {
            const float c1 = 1.70158f;
            const float c3 = c1 + 1f;
            return 1f + c3 * Mathf.Pow(x - 1f, 3) + c1 * Mathf.Pow(x - 1f, 2);
        }

        private static float EaseOutQuad(float x)
        {
            return 1f - (1f - x) * (1f - x);
        }

        private static float EaseOutCubic(float x)
        {
            float inv = 1f - x;
            return 1f - inv * inv * inv;
        }

        private static float EaseInOutCubic(float x)
        {
            return x < 0.5f ? 4f * x * x * x : 1f - Mathf.Pow(-2f * x + 2f, 3f) / 2f;
        }
    }
}
