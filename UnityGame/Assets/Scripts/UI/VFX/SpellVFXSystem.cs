using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;

namespace MonsterCardGame.UI
{
    public enum SpellVFXKind
    {
        Damage = 0,
        LeaderDamage = 1,
        Aoe = 2,
        Buff = 3,
        Heal = 4,
        Draw = 5,
        Mana = 6,
        Summon = 7,
        Swap = 8,
        Counter = 9,
        Execute = 10,
        Utility = 11,
    }

    /// <summary>Everything an archetype needs to know about where to play.</summary>
    public class SpellVFXContext
    {
        public RectTransform caster;
        public RectTransform target;
        public RectTransform target2;
        public RectTransform[] targets;
        public RectTransform deck;
        public RectTransform hand;
        public RectTransform mana;
        public RectTransform center;
        public Color color = new Color(0.55f, 0.80f, 1f);
        public string amount = "";
        public string label = "";
    }

    /// <summary>
    /// Additive, fully procedural spell VFX layer for the battle canvas.
    /// One instance drives every archetype; all sprites are tweened in a single Update loop.
    /// </summary>
    public class SpellVFXSystem : MonoBehaviour
    {
        public static SpellVFXSystem Instance { get; private set; }

        private class Fx
        {
            public RectTransform rt;
            public Image img;
            public Text txt;
            public Vector2 from;
            public Vector2 to;
            public Vector2 ctrl;
            public bool curve;
            public float delay;
            public float life = 0.5f;
            public float t;
            public Vector2 s0 = Vector2.one;
            public Vector2 s1 = Vector2.one;
            public float r0;
            public float r1;
            public float a0 = 1f;
            public float a1 = 0f;
            public float aHold;
            public int ease = 1;
            public bool pop;
            public Color tint = Color.white;
            public RectTransform follow;
            public Vector2 followOffset;
        }

        private RectTransform layer;
        private Canvas canvas;
        private Material additive;
        private readonly List<Fx> nodes = new List<Fx>();
        private Coroutine shakeRoutine;
        private RectTransform shakeTarget;
        private Vector2 shakeBase;

        /// <summary>1 = normal speed, 0 = frozen (used for deterministic screenshots).</summary>
        public float Speed = 1f;

        public bool SlowMotion
        {
            get { return Speed < 0.9f; }
            set { Speed = value ? 0.30f : 1f; }
        }

        public static SpellVFXSystem Attach(RectTransform layerRect)
        {
            if (layerRect == null) return null;
            var sys = layerRect.GetComponent<SpellVFXSystem>();
            if (sys == null) sys = layerRect.gameObject.AddComponent<SpellVFXSystem>();
            return sys;
        }

        public static SpellVFXSystem EnsureOnBattleCanvas()
        {
            if (Instance != null) return Instance;
            var ui = BattleUIManager.Instance;
            if (ui == null) return null;

            Transform parent = null;
            if (ui.cardFlightLayer != null && ui.cardFlightLayer.parent != null)
            {
                parent = ui.cardFlightLayer.parent;
            }
            else
            {
                var canvasComp = ui.GetComponentInParent<Canvas>();
                parent = canvasComp != null ? canvasComp.transform : ui.transform;
            }

            var existing = parent.Find("BattleSpellVFXLayer") as RectTransform;
            if (existing == null)
            {
                var go = new GameObject("BattleSpellVFXLayer", typeof(RectTransform));
                existing = (RectTransform)go.transform;
                existing.SetParent(parent, false);
                existing.anchorMin = Vector2.zero;
                existing.anchorMax = Vector2.one;
                existing.offsetMin = Vector2.zero;
                existing.offsetMax = Vector2.zero;
                if (ui.cardFlightLayer != null)
                {
                    existing.SetSiblingIndex(ui.cardFlightLayer.GetSiblingIndex() + 1);
                }
                else
                {
                    existing.SetAsLastSibling();
                }
            }
            return Attach(existing);
        }

        private void Awake()
        {
            Instance = this;
            layer = (RectTransform)transform;
            canvas = GetComponentInParent<Canvas>();
            var shader = Shader.Find("UI/SpellAdditive");
            if (shader != null && shader.isSupported)
            {
                additive = new Material(shader);
                additive.hideFlags = HideFlags.HideAndDontSave;
            }
        }

        private void OnDestroy()
        {
            if (additive != null) Destroy(additive);
            if (Instance == this) Instance = null;
        }

        // ---------------------------------------------------------------- update

        private void Update()
        {
            float dt = Time.unscaledDeltaTime * Speed;
            if (dt <= 0f) return;

            for (int i = nodes.Count - 1; i >= 0; i--)
            {
                var n = nodes[i];
                n.t += dt;
                if (n.t < n.delay) continue;

                float p = Mathf.Clamp01((n.t - n.delay) / Mathf.Max(0.0001f, n.life));
                float e = Ease(n.ease, p);

                Vector2 pos = n.curve
                    ? Bezier(n.from, n.ctrl, n.to, e)
                    : Vector2.LerpUnclamped(n.from, n.to, e);
                if (n.follow != null) pos = ToLocal(n.follow) + n.followOffset;
                n.rt.anchoredPosition = pos;

                float sx = Mathf.LerpUnclamped(n.s0.x, n.s1.x, e);
                float sy = Mathf.LerpUnclamped(n.s0.y, n.s1.y, e);
                n.rt.localScale = new Vector3(sx, sy, 1f);
                n.rt.localRotation = Quaternion.Euler(0f, 0f, Mathf.LerpUnclamped(n.r0, n.r1, e));

                float a;
                if (n.aHold > 0f)
                {
                    a = p <= n.aHold
                        ? n.a0
                        : Mathf.Lerp(n.a0, n.a1, (p - n.aHold) / Mathf.Max(0.0001f, 1f - n.aHold));
                }
                else
                {
                    a = Mathf.LerpUnclamped(n.a0, n.a1, e);
                }

                if (n.pop)
                {
                    float inK = Mathf.Clamp01(p / 0.10f);
                    float outK = 1f - Mathf.SmoothStep(0f, 1f, Mathf.Clamp01((p - 0.68f) / 0.32f));
                    a *= inK * outK;
                }

                var c = n.tint;
                c.a *= a;
                if (n.img != null) n.img.color = c;
                else if (n.txt != null) n.txt.color = c;

                if (p >= 1f)
                {
                    if (n.rt != null) Destroy(n.rt.gameObject);
                    nodes.RemoveAt(i);
                }
            }
        }

        private static float Ease(int kind, float p)
        {
            switch (kind)
            {
                case 0: return p;
                case 2: return p * p;
                case 3:
                {
                    float c1 = 1.70158f, c3 = c1 + 1f, q = p - 1f;
                    return 1f + c3 * q * q * q + c1 * q * q;
                }
                case 4: return -(Mathf.Cos(Mathf.PI * p) - 1f) * 0.5f;
                case 5: { float q = 1f - p; return 1f - q * q * q; }
                case 6: return p * p * p;
                default: { float q = 1f - p; return 1f - q * q; }
            }
        }

        private static Vector2 Bezier(Vector2 a, Vector2 b, Vector2 c, float t)
        {
            float u = 1f - t;
            return u * u * a + 2f * u * t * b + t * t * c;
        }

        private Vector2 Bez(Vector2 a, Vector2 b, Vector2 c, float t) { return Bezier(a, b, c, t); }

        // -------------------------------------------------------------- spawning

        private Fx NewFx(Sprite sprite, Color tint, Vector2 pos, float w, float h, bool alphaBlend = false)
        {
            var go = new GameObject("vfx_sprite", typeof(RectTransform), typeof(Image));
            var rt = (RectTransform)go.transform;
            rt.SetParent(layer, false);
            rt.anchorMin = rt.anchorMax = new Vector2(0.5f, 0.5f);
            rt.pivot = new Vector2(0.5f, 0.5f);
            rt.anchoredPosition = pos;
            rt.sizeDelta = new Vector2(w, h);

            var img = go.GetComponent<Image>();
            img.sprite = sprite;
            img.color = tint;
            img.raycastTarget = false;
            img.type = Image.Type.Simple;
            if (!alphaBlend && additive != null) img.material = additive;

            var fx = new Fx { rt = rt, img = img, tint = tint, from = pos, to = pos };
            nodes.Add(fx);
            return fx;
        }

        private Fx NewTextFx(string content, Vector2 pos, int size, Color tint)
        {
            var go = new GameObject("vfx_text", typeof(RectTransform), typeof(Text), typeof(Outline));
            var rt = (RectTransform)go.transform;
            rt.SetParent(layer, false);
            rt.anchorMin = rt.anchorMax = new Vector2(0.5f, 0.5f);
            rt.pivot = new Vector2(0.5f, 0.5f);
            rt.anchoredPosition = pos;
            rt.sizeDelta = new Vector2(760f, 80f);

            var txt = go.GetComponent<Text>();
            txt.font = GameBootstrapper.GetFont();
            txt.text = content;
            txt.fontSize = size;
            txt.fontStyle = FontStyle.Bold;
            txt.alignment = TextAnchor.MiddleCenter;
            txt.horizontalOverflow = HorizontalWrapMode.Overflow;
            txt.verticalOverflow = VerticalWrapMode.Overflow;
            txt.raycastTarget = false;
            txt.color = tint;

            var ol = go.GetComponent<Outline>();
            ol.effectColor = new Color(0f, 0f, 0f, 0.9f);
            ol.effectDistance = new Vector2(2.6f, -2.6f);

            var fx = new Fx { rt = rt, txt = txt, tint = tint, from = pos, to = pos, life = 1f };
            nodes.Add(fx);
            return fx;
        }

        private Fx Glow(Vector2 pos, Color c, float size, float life, float alpha, float hold = 0.55f, bool alphaBlend = false)
        {
            var f = NewFx(SpellVFXTextures.Glow, c, pos, size, size, alphaBlend);
            f.life = life;
            f.a0 = alpha; f.a1 = 0f; f.aHold = hold;
            return f;
        }

        private Fx Shadow(Vector2 pos, float size, float life, float alpha)
        {
            var f = NewFx(SpellVFXTextures.Glow, Color.black, pos, size, size, true);
            f.life = life;
            f.a0 = alpha; f.a1 = 0f; f.aHold = 0.55f;
            return f;
        }

        private Fx Ring(Vector2 pos, Color c, float size, float life, float alpha = 0.9f, float hold = 0f, bool alphaBlend = false)
        {
            var f = NewFx(SpellVFXTextures.Ring, c, pos, size, size, alphaBlend);
            f.life = life;
            f.s0 = new Vector2(0.25f, 0.25f);
            f.s1 = new Vector2(1.20f, 1.20f);
            f.a0 = alpha; f.a1 = 0f; f.aHold = hold;
            return f;
        }

        private Fx Star(Vector2 pos, Color c, float size, float life, float alpha = 0.95f)
        {
            var f = NewFx(SpellVFXTextures.Star, c, pos, size, size);
            f.life = life;
            f.s0 = new Vector2(0.35f, 0.35f);
            f.s1 = new Vector2(1.30f, 1.30f);
            f.a0 = alpha; f.a1 = 0f;
            f.r0 = Random.Range(0f, 360f);
            f.r1 = f.r0 + Random.Range(-24f, 24f);
            return f;
        }

        private Fx Burst(Vector2 pos, Color c, float size, float life, float alpha = 0.9f)
        {
            var f = NewFx(SpellVFXTextures.Burst, c, pos, size, size);
            f.life = life;
            f.s0 = new Vector2(0.25f, 0.25f);
            f.s1 = new Vector2(1.25f, 1.25f);
            f.a0 = alpha; f.a1 = 0f;
            f.r0 = Random.Range(0f, 360f);
            f.r1 = f.r0 + Random.Range(-30f, 30f);
            return f;
        }

        private Fx Rune(Vector2 pos, Color c, float size, float life, float r0, float r1,
            float alpha, float hold, bool alphaBlend = false, float endAlpha = 0f)
        {
            var f = NewFx(SpellVFXTextures.Rune, c, pos, size, size, alphaBlend);
            f.life = life;
            f.r0 = r0; f.r1 = r1;
            f.s0 = new Vector2(0.35f, 0.35f);
            f.s1 = new Vector2(1f, 1f);
            f.a0 = alpha; f.a1 = endAlpha; f.aHold = hold;
            f.ease = 5;
            return f;
        }

        private void TextPop(string s, Vector2 pos, int size, Color c)
        {
            if (string.IsNullOrEmpty(s)) return;
            var f = NewTextFx(s, pos, size, c);
            f.life = 1.15f;
            f.pop = true;
            f.from = pos;
            f.to = pos + new Vector2(0f, 44f);
            f.a0 = 1f;
            f.a1 = 1f;
            f.s0 = new Vector2(0.7f, 0.7f);
            f.s1 = new Vector2(1.05f, 1.05f);
            f.ease = 5;
        }

        private void Spark(Vector2 pos, Color c, float size, float life, Vector2 drift)
        {
            var f = NewFx(SpellVFXTextures.Glow, c, pos, size, size);
            f.life = life;
            f.from = pos;
            f.to = pos + drift;
            f.a0 = 0.9f;
            f.a1 = 0f;
            f.s0 = new Vector2(1f, 1f);
            f.s1 = new Vector2(0.3f, 0.3f);
        }

        private void Shards(Vector2 p, Color c, int count, float power)
        {
            for (int i = 0; i < count; i++)
            {
                float ang = Random.Range(0f, 360f) * Mathf.Deg2Rad;
                var dir = new Vector2(Mathf.Cos(ang), Mathf.Sin(ang));
                var sh = NewFx(SpellVFXTextures.Shard, c, p, 14f, 42f);
                sh.life = Random.Range(0.36f, 0.6f);
                sh.from = p;
                sh.to = p + dir * Random.Range(70f, 180f) * power;
                sh.r0 = ang * Mathf.Rad2Deg - 90f;
                sh.r1 = sh.r0 + Random.Range(-60f, 60f);
                sh.a0 = 0.95f;
                sh.a1 = 0f;
                sh.s0 = new Vector2(1f, 1f);
                sh.s1 = new Vector2(0.35f, 0.35f);
            }
        }

        private void Impact(Vector2 p, Color c, float power, string amount, Color textColor)
        {
            Shadow(p, 280f * power, 0.8f, 0.55f);
            Burst(p, c, 400f * power, 0.42f, 0.85f);
            Star(p, Color.white, 220f * power, 0.28f);
            var s2 = Star(p, c, 340f * power, 0.46f);
            s2.s1 = new Vector2(1.10f, 1.10f);
            Ring(p, c, 260f * power, 0.60f, 0.85f, 0.18f);
            Ring(p, Color.white, 180f * power, 0.42f, 0.80f);
            Shards(p, c, Mathf.RoundToInt(7f * power) + 4, power);

            for (int i = 0; i < 9; i++)
            {
                float ang = Random.Range(0f, 360f) * Mathf.Deg2Rad;
                var dir = new Vector2(Mathf.Cos(ang), Mathf.Sin(ang));
                Spark(p + dir * Random.Range(4f, 26f), c, Random.Range(12f, 26f),
                    Random.Range(0.28f, 0.5f), dir * Random.Range(55f, 130f) * power);
            }

            if (!string.IsNullOrEmpty(amount))
                TextPop(amount, p + new Vector2(0f, 92f), 44, textColor);
        }

        private void Shake(float amp, float dur)
        {
            var ui = BattleUIManager.Instance;
            var target = ui != null ? ui.centerBoardRect : null;
            if (target == null) return;
            if (shakeRoutine != null)
            {
                StopCoroutine(shakeRoutine);
                if (shakeTarget != null) shakeTarget.anchoredPosition = shakeBase;
            }
            shakeTarget = target;
            shakeBase = target.anchoredPosition;
            shakeRoutine = StartCoroutine(ShakeRoutine(amp, dur));
        }

        private IEnumerator ShakeRoutine(float amp, float dur)
        {
            float t = 0f;
            while (t < dur)
            {
                t += Time.unscaledDeltaTime;
                float k = Mathf.Clamp01(1f - t / dur);
                shakeTarget.anchoredPosition = shakeBase + new Vector2(
                    Random.Range(-1f, 1f) * amp * k,
                    Random.Range(-1f, 1f) * amp * k);
                yield return null;
            }
            shakeTarget.anchoredPosition = shakeBase;
            shakeRoutine = null;
        }

        private void Flash(Color c, float life, float alpha, bool additive = true)
        {
            var f = NewFx(SpellVFXTextures.Solid, c, Vector2.zero,
                layer.rect.width + 60f, layer.rect.height + 60f, !additive);
            f.life = life;
            f.pop = true;
            f.a0 = alpha;
            f.a1 = alpha;
        }

        private void TintScreen(Color c, float alpha, float life)
        {
            var f = NewFx(SpellVFXTextures.Solid, c, Vector2.zero,
                layer.rect.width + 60f, layer.rect.height + 60f, true);
            f.life = life;
            f.a0 = alpha; f.a1 = 0f; f.aHold = 0.68f;
        }

        // --------------------------------------------------------------- public

        public void Play(SpellVFXKind kind, SpellVFXContext ctx)
        {
            if (ctx == null) ctx = new SpellVFXContext();
            Debug.Log("[SpellVFX] Play " + kind + " target=" + (ctx.target != null ? ctx.target.name : "null") +
                      " caster=" + (ctx.caster != null ? ctx.caster.name : "null") + " speed=" + Speed);
            StartCoroutine(Run(kind, ctx));
        }

        /// <summary>
        /// Dramatic multi-stage monster evolution transition burst centered on a board slot.
        /// Phase 1 (0.00-0.28s): inward energy vortex & rune charge synchronized with card contraction.
        /// Phase 2 (0.28s+): blind white-gold metamorphosis burst right as card artwork swaps Stage N -> N+1.
        /// </summary>
        public void PlayEvolution(RectTransform slotRt, Color elemColor, int newStage)
        {
            if (slotRt == null || !gameObject.activeInHierarchy) return;
            StartCoroutine(FxEvolution(slotRt, elemColor, newStage));
        }

        private IEnumerator FxEvolution(RectTransform slotRt, Color elemColor, int newStage)
        {
            Vector2 p = T(slotRt);
            bool isApex = newStage >= 3;
            Color gold = new Color(1.0f, 0.86f, 0.28f);
            Color coreColor = isApex ? Color.Lerp(elemColor, gold, 0.45f) : Color.Lerp(elemColor, Color.white, 0.28f);

            // Phase 1 (0.00-0.28s): inward vortex pull & contracting rune circle
            Shadow(p, isApex ? 290f : 240f, 0.38f, 0.48f);

            var chargeGlow = Glow(p, elemColor, isApex ? 280f : 230f, 0.30f, 0.90f, 0.20f);
            chargeGlow.s0 = new Vector2(1.45f, 1.45f);
            chargeGlow.s1 = new Vector2(0.40f, 0.40f);
            chargeGlow.a0 = 0.20f;
            chargeGlow.a1 = 0.95f;

            var chargeRune = Rune(p, isApex ? gold : Color.white, isApex ? 330f : 280f, 0.30f, 0f, isApex ? 240f : 180f, 0.88f, 0.30f);
            chargeRune.s0 = new Vector2(1.25f, 1.25f);
            chargeRune.s1 = new Vector2(0.32f, 0.32f);

            int pullCount = isApex ? 20 : 14;
            for (int i = 0; i < pullCount; i++)
            {
                float ang = (i / (float)pullCount) * Mathf.PI * 2f + Random.Range(-0.18f, 0.18f);
                float dist = Random.Range(115f, isApex ? 210f : 175f);
                Vector2 start = p + new Vector2(Mathf.Cos(ang), Mathf.Sin(ang)) * dist;
                Color ptCol = (i % 2 == 0) ? gold : coreColor;
                var mote = NewFx(SpellVFXTextures.Glow, ptCol, start, Random.Range(12f, 22f), Random.Range(12f, 22f));
                mote.life = 0.28f;
                mote.from = start;
                mote.to = p;
                mote.a0 = 0.95f;
                mote.a1 = 0.25f;
                mote.s0 = new Vector2(1.1f, 1.1f);
                mote.s1 = new Vector2(0.35f, 0.35f);
                mote.ease = 2;
            }

            yield return Wait(0.28f);

            // Re-sample position at exact peak in case board shifted
            if (slotRt != null) p = T(slotRt);

            // Phase 2 (0.28s): Apex Metamorphosis Explosion (synced with Stage 2/3 sprite swap!)
            Burst(p, Color.white, isApex ? 440f : 360f, 0.44f, 0.98f);
            Star(p, isApex ? gold : coreColor, isApex ? 480f : 390f, 0.56f, 1.0f);
            Glow(p, coreColor, isApex ? 490f : 400f, 0.68f, 0.92f, 0.25f);

            Ring(p, Color.white, isApex ? 290f : 240f, 0.42f, 0.95f);
            Ring(p, elemColor, isApex ? 420f : 350f, 0.58f, 0.90f);
            if (isApex)
            {
                Ring(p, gold, 540f, 0.72f, 0.95f);

                // Vertical Ascension Pillar for Stage 3 Apex Evolution
                var pillar = NewFx(SpellVFXTextures.Streak, gold, p + new Vector2(0f, 40f), 110f, 520f);
                pillar.life = 0.60f;
                pillar.r0 = 90f;
                pillar.r1 = 90f;
                pillar.s0 = new Vector2(0.4f, 1.1f);
                pillar.s1 = new Vector2(1.5f, 0.1f);
                pillar.a0 = 0.85f;
                pillar.a1 = 0f;
                pillar.aHold = 0.25f;

                var outerRune = Rune(p, gold, 380f, 0.75f, 0f, -150f, 0.80f, 0.30f);
                outerRune.s0 = new Vector2(0.75f, 0.75f);
                outerRune.s1 = new Vector2(1.20f, 1.20f);
            }

            Shards(p, coreColor, isApex ? 24 : 16, isApex ? 1.45f : 1.15f);

            int risingCount = isApex ? 18 : 12;
            for (int i = 0; i < risingCount; i++)
            {
                Vector2 rx = p + new Vector2(Random.Range(-72f, 72f), Random.Range(-70f, 20f));
                Color rc = (i % 3 == 0) ? Color.white : (i % 2 == 0 ? gold : elemColor);
                var spark = NewFx(i % 4 == 0 ? SpellVFXTextures.Star : SpellVFXTextures.Glow, rc, rx,
                    Random.Range(14f, 28f), Random.Range(14f, 28f));
                spark.life = Random.Range(0.45f, 0.82f);
                spark.delay = Random.Range(0f, 0.18f);
                spark.from = rx;
                spark.to = rx + new Vector2(Random.Range(-32f, 32f), Random.Range(95f, isApex ? 210f : 160f));
                spark.a0 = 0.95f;
                spark.a1 = 0f;
            }

            Shake(isApex ? 11f : 7f, isApex ? 0.36f : 0.24f);
            TextPop(isApex ? "STAGE 3 APEX!" : "EVOLVED!",
                p + new Vector2(0f, 128f),
                isApex ? 34 : 30,
                isApex ? gold : Color.white);
        }

        /// <summary>
        /// Distinct crimson-scarlet snare-burst VFX played right on the board slot when a Hidden Dual-Stance
        /// condition triggers on the opponent's turn. Visual identity is sharply distinct from Evolution:
        /// dark-crimson snare lock -> crossed scarlet X-slash snap -> triple crimson shockwave & ember shards.
        /// </summary>
        public void PlayHiddenStanceTrigger(RectTransform slotRt, string stanceTag = "A", string detailLabel = "")
        {
            if (slotRt == null || !gameObject.activeInHierarchy) return;
            StartCoroutine(FxHiddenStanceTrigger(slotRt, stanceTag, detailLabel));
        }

        private IEnumerator FxHiddenStanceTrigger(RectTransform slotRt, string stanceTag, string detailLabel)
        {
            Vector2 p = T(slotRt);
            Color deepCrimson = new Color(0.76f, 0.05f, 0.14f);
            Color vividScarlet = new Color(1.00f, 0.16f, 0.24f);
            Color roseHot = new Color(1.00f, 0.80f, 0.84f);

            // Phase 1 (0.00-0.14s): Instant crimson snare-clamp + reverse-spinning crimson seal + crossed X-slashes
            Shadow(p, 300f, 0.42f, 0.58f);

            var sealRune = Rune(p, vividScarlet, 310f, 0.52f, 20f, -240f, 0.94f, 0.22f);
            sealRune.s0 = new Vector2(0.55f, 0.55f);
            sealRune.s1 = new Vector2(1.32f, 1.32f);

            // Crossed crimson trap-snap slashes (+45 and -45 degrees)
            for (int si = 0; si < 2; si++)
            {
                float ang = si == 0 ? 45f : -45f;
                var slash = NewFx(SpellVFXTextures.Streak, si == 0 ? vividScarlet : roseHot, p, 340f, 44f);
                slash.life = 0.26f;
                slash.r0 = ang;
                slash.r1 = ang;
                slash.s0 = new Vector2(0.18f, 1.35f);
                slash.s1 = new Vector2(1.45f, 0.12f);
                slash.a0 = 1.0f;
                slash.a1 = 0f;
                slash.aHold = 0.22f;
            }

            Ring(p, roseHot, 220f, 0.22f, 0.96f);

            yield return Wait(0.14f);
            if (slotRt != null) p = T(slotRt);

            // Phase 2 (0.14s): Crimson Seal Detonation — scarlet starburst, triple rings, shards & crimson embers
            Burst(p, roseHot, 390f, 0.36f, 0.98f);
            Star(p, vividScarlet, 450f, 0.50f, 1.0f);
            Glow(p, deepCrimson, 470f, 0.64f, 0.92f, 0.22f);

            Ring(p, roseHot, 270f, 0.34f, 0.95f);
            Ring(p, vividScarlet, 410f, 0.50f, 0.92f);
            Ring(p, deepCrimson, 530f, 0.66f, 0.88f);

            var outerCrimsonRune = Rune(p, deepCrimson, 390f, 0.68f, -35f, 120f, 0.78f, 0.26f);
            outerCrimsonRune.s0 = new Vector2(0.85f, 0.85f);
            outerCrimsonRune.s1 = new Vector2(1.30f, 1.30f);

            Shards(p, vividScarlet, 22, 1.35f);

            // Outward crimson sparks spiraling out like a sprung magic trap
            for (int i = 0; i < 16; i++)
            {
                float ang = (i / 16f) * Mathf.PI * 2f + Random.Range(-0.14f, 0.14f);
                float dist = Random.Range(95f, 195f);
                Vector2 end = p + new Vector2(Mathf.Cos(ang), Mathf.Sin(ang)) * dist;
                Color sc = (i % 3 == 0) ? roseHot : (i % 2 == 0 ? vividScarlet : deepCrimson);
                var sp = NewFx(i % 3 == 0 ? SpellVFXTextures.Star : SpellVFXTextures.Glow, sc, p,
                    Random.Range(14f, 26f), Random.Range(14f, 26f));
                sp.life = Random.Range(0.36f, 0.68f);
                sp.delay = Random.Range(0f, 0.08f);
                sp.from = p;
                sp.to = end;
                sp.s0 = new Vector2(1.15f, 1.15f);
                sp.s1 = new Vector2(0.25f, 0.25f);
                sp.a0 = 0.98f;
                sp.a1 = 0f;
            }

            Shake(10f, 0.30f);
            string tag = string.IsNullOrEmpty(stanceTag) ? "SECRET" : $"STANCE {stanceTag}";
            TextPop($"{tag} TRIGGERED!", p + new Vector2(0f, 128f), 32, vividScarlet);
        }

        public void PlayAll(SpellVFXContext ctx)
        {
            if (ctx == null) ctx = new SpellVFXContext();
            StopAllCoroutines();
            ClearNodes();
            StartCoroutine(PlayAllRoutine(ctx));
        }

        private IEnumerator PlayAllRoutine(SpellVFXContext ctx)
        {
            for (int i = 0; i <= (int)SpellVFXKind.Utility; i++)
            {
                Play((SpellVFXKind)i, ctx);
                yield return Wait(1.55f);
            }
        }

        public void Clear()
        {
            StopAllCoroutines();
            ClearNodes();
            if (shakeTarget != null) shakeTarget.anchoredPosition = shakeBase;
            shakeRoutine = null;
        }

        private void ClearNodes()
        {
            for (int i = 0; i < nodes.Count; i++)
                if (nodes[i].rt != null) Destroy(nodes[i].rt.gameObject);
            nodes.Clear();
        }

        public Vector2 ToLocal(RectTransform rt)
        {
            if (rt == null) return Vector2.zero;
            var cam = (canvas != null && canvas.renderMode != RenderMode.ScreenSpaceOverlay) ? canvas.worldCamera : null;
            Vector2 sp = RectTransformUtility.WorldToScreenPoint(cam, rt.position);
            Vector2 local;
            RectTransformUtility.ScreenPointToLocalPointInRectangle(layer, sp, cam, out local);
            return local;
        }

        private Vector2 T(RectTransform rt)
        {
            if (rt == null) return Vector2.zero;
            return ToLocal(rt);
        }

        private IEnumerator Wait(float seconds)
        {
            float need = seconds;
            while (need > 0f)
            {
                need -= Time.unscaledDeltaTime * Speed;
                yield return null;
            }
        }

        // ------------------------------------------------------------ archetypes

        private IEnumerator Run(SpellVFXKind kind, SpellVFXContext ctx)
        {
            switch (kind)
            {
                case SpellVFXKind.Damage: yield return FxDamage(ctx); break;
                case SpellVFXKind.LeaderDamage: yield return FxLeader(ctx); break;
                case SpellVFXKind.Aoe: yield return FxAoe(ctx); break;
                case SpellVFXKind.Buff: yield return FxBuff(ctx); break;
                case SpellVFXKind.Heal: yield return FxHeal(ctx); break;
                case SpellVFXKind.Draw: yield return FxDraw(ctx); break;
                case SpellVFXKind.Mana: yield return FxMana(ctx); break;
                case SpellVFXKind.Summon: yield return FxSummon(ctx); break;
                case SpellVFXKind.Swap: yield return FxSwap(ctx); break;
                case SpellVFXKind.Counter: yield return FxCounter(ctx); break;
                case SpellVFXKind.Execute: yield return FxExecute(ctx); break;
                case SpellVFXKind.Utility: yield return FxUtility(ctx); break;
            }
        }

        // 1. Single target damage: cast charge -> four homing bolts -> heavy impact.
        private IEnumerator FxDamage(SpellVFXContext ctx)
        {
            var c = ctx.color;
            Vector2 a = T(ctx.caster), b = T(ctx.target);

            Shadow(a, 200f, 0.45f, 0.45f);
            var charge = Glow(a, c, 190f, 0.45f, 0.9f, 0.30f);
            charge.s0 = new Vector2(0.35f, 0.35f);
            charge.s1 = new Vector2(1.15f, 1.15f);
            Ring(a, c, 150f, 0.45f, 0.85f);
            Star(a, Color.white, 120f, 0.32f);
            yield return Wait(0.14f);

            for (int i = 0; i < 4; i++)
            {
                Vector2 s = a + new Vector2(Random.Range(-22f, 22f), Random.Range(-28f, 28f));
                Vector2 e = b + new Vector2(Random.Range(-28f, 28f), Random.Range(-28f, 28f));
                Vector2 ctrl = (s + e) * 0.5f + new Vector2(Random.Range(-90f, 90f), -Random.Range(40f, 120f));
                float d = i * 0.055f;

                var bolt = NewFx(SpellVFXTextures.Glow, c, s, 104f, 104f);
                bolt.curve = true; bolt.from = s; bolt.ctrl = ctrl; bolt.to = e;
                bolt.life = 0.26f; bolt.delay = d;
                bolt.s0 = new Vector2(0.4f, 0.4f); bolt.s1 = new Vector2(1.15f, 1.15f);
                bolt.a0 = 1f; bolt.a1 = 0.85f; bolt.ease = 4;

                var core = NewFx(SpellVFXTextures.Star, Color.white, s, 66f, 66f);
                core.curve = true; core.from = s; core.ctrl = ctrl; core.to = e;
                core.life = 0.26f; core.delay = d;
                core.s0 = new Vector2(0.35f, 0.35f); core.s1 = new Vector2(0.95f, 0.95f);
                core.a0 = 0.95f; core.a1 = 0.75f; core.ease = 4;

                for (int k = 1; k <= 7; k++)
                {
                    float q = k / 8f;
                    var tp = Bez(s, ctrl, e, q);
                    var tr = NewFx(SpellVFXTextures.Glow, c, tp, 30f, 30f);
                    tr.life = 0.24f;
                    tr.delay = d + q * 0.26f;
                    tr.a0 = 0.6f; tr.a1 = 0f;
                    tr.s0 = Vector2.one; tr.s1 = new Vector2(0.3f, 0.3f);
                }
            }

            yield return Wait(0.30f);
            Impact(b, c, 1.15f, ctx.amount, new Color(1f, 0.96f, 0.90f));
            var burn = Glow(b, c, 240f, 1.2f, 0.55f, 0.60f);
            burn.s0 = new Vector2(0.8f, 0.8f);
            burn.s1 = new Vector2(1.15f, 1.15f);
            Shake(6f, 0.30f);
        }

        // 2. Leader strike: charge seal -> thick beam -> commander impact + red pulse.
        private IEnumerator FxLeader(SpellVFXContext ctx)
        {
            var c = ctx.color;
            Vector2 a = T(ctx.caster), b = T(ctx.target);

            Rune(a, c, 230f, 0.55f, 0f, 90f, 0.75f, 0.35f, true);
            var aura = Glow(a, c, 260f, 0.55f, 0.6f, 0.3f);
            aura.s0 = new Vector2(0.3f, 0.3f);
            aura.s1 = new Vector2(1.05f, 1.05f);
            for (int i = 0; i < 3; i++)
            {
                var orb = NewFx(SpellVFXTextures.Glow, c, a, 70f, 70f);
                orb.life = 0.4f;
                orb.delay = i * 0.09f;
                orb.s0 = new Vector2(1.8f, 1.8f);
                orb.s1 = new Vector2(0.2f, 0.2f);
                orb.a0 = 0f; orb.a1 = 1f;
            }
            Star(a, Color.white, 160f, 0.34f);
            yield return Wait(0.32f);

            Vector2 mid = (a + b) * 0.5f;
            float dist = Vector2.Distance(a, b);
            float ang = Mathf.Atan2(b.y - a.y, b.x - a.x) * Mathf.Rad2Deg;

            var beam = NewFx(SpellVFXTextures.Beam, c, mid, 170f, dist);
            beam.rt.localRotation = Quaternion.Euler(0f, 0f, ang - 90f);
            beam.life = 0.6f;
            beam.s0 = new Vector2(1f, 0.08f);
            beam.s1 = new Vector2(1f, 1f);
            beam.a0 = 0.9f; beam.a1 = 0.25f; beam.aHold = 0.45f; beam.ease = 5;

            var core = NewFx(SpellVFXTextures.Beam, Color.white, mid, 52f, dist);
            core.rt.localRotation = Quaternion.Euler(0f, 0f, ang - 90f);
            core.life = 0.45f;
            core.s0 = new Vector2(1f, 0.1f);
            core.s1 = new Vector2(1f, 1f);
            core.a0 = 0.95f; core.a1 = 0f; core.aHold = 0.4f; core.ease = 5;

            yield return Wait(0.24f);
            Impact(b, c, 1.9f, ctx.amount, new Color(1f, 0.64f, 0.60f));
            Star(b, Color.white, 380f, 0.38f);
            Flash(new Color(0.85f, 0.06f, 0.10f), 0.40f, 0.28f, false);
            TintScreen(new Color(0.35f, 0.02f, 0.04f), 0.22f, 1.1f);
            Shake(10f, 0.36f);
        }

        // 3. AoE: a shockwave sweeps the enemy row and detonates each unit in sequence.
        private IEnumerator FxAoe(SpellVFXContext ctx)
        {
            var c = ctx.color;
            Vector2 a = T(ctx.caster);

            Rune(a, c, 250f, 0.6f, 0f, 80f, 0.6f, 0.35f, true);
            Star(a, c, 170f, 0.32f);
            Ring(a, c, 150f, 0.45f, 0.85f);
            yield return Wait(0.14f);

            var row = ctx.targets;
            if (row == null || row.Length == 0) row = new[] { ctx.target };

            float minX = float.MaxValue, maxX = float.MinValue, y = 0f;
            for (int i = 0; i < row.Length; i++)
            {
                if (row[i] == null) continue;
                var p = T(row[i]);
                minX = Mathf.Min(minX, p.x);
                maxX = Mathf.Max(maxX, p.x);
                y = p.y;
            }
            if (minX > maxX) { minX = -260f; maxX = 260f; y = 0f; }

            float left = minX - 200f;
            float right = maxX + 200f;

            // Wide energy curtain across the row.
            var curtain = NewFx(SpellVFXTextures.Beam, c, new Vector2((left + right) * 0.5f, y),
                280f, right - left, false);
            curtain.rt.localRotation = Quaternion.Euler(0f, 0f, -90f);
            curtain.life = 0.8f;
            curtain.s0 = new Vector2(1f, 0.3f);
            curtain.s1 = new Vector2(1f, 1.05f);
            curtain.a0 = 0.45f; curtain.a1 = 0f; curtain.aHold = 0.35f; curtain.ease = 5;

            var edge = NewFx(SpellVFXTextures.Solid, Color.white, new Vector2(left, y), 14f, 300f);
            edge.life = 0.55f;
            edge.from = new Vector2(left, y);
            edge.to = new Vector2(right, y);
            edge.a0 = 0.9f; edge.a1 = 0f; edge.ease = 5;

            var edgeGlow = NewFx(SpellVFXTextures.Streak, c, new Vector2(left, y), 120f, 300f);
            edgeGlow.life = 0.55f;
            edgeGlow.from = new Vector2(left, y);
            edgeGlow.to = new Vector2(right, y);
            edgeGlow.r0 = 90f; edgeGlow.r1 = 90f;
            edgeGlow.a0 = 0.8f; edgeGlow.a1 = 0f; edgeGlow.ease = 5;

            yield return Wait(0.34f);

            for (int i = 0; i < row.Length; i++)
            {
                if (row[i] == null) continue;
                var p = T(row[i]) + new Vector2(Random.Range(-16f, 16f), Random.Range(-16f, 16f));
                Impact(p, c, 0.8f, ctx.amount, new Color(1f, 0.96f, 0.90f));
                yield return Wait(0.085f);
            }

            var afterglow = NewFx(SpellVFXTextures.Glow, c, new Vector2((left + right) * 0.5f, y),
                right - left, 240f, true);
            afterglow.life = 1.0f;
            afterglow.a0 = 0.35f; afterglow.a1 = 0f; afterglow.aHold = 0.45f;

            Shake(7f, 0.32f);
        }

        // 4. Buff: golden pillar, rune at the feet, rising motes and a stat popup.
        private IEnumerator FxBuff(SpellVFXContext ctx)
        {
            var gold = new Color(1f, 0.84f, 0.36f);
            var c = Color.Lerp(ctx.color, gold, 0.6f);
            Vector2 p = T(ctx.target);

            var aura = NewFx(SpellVFXTextures.Glow, new Color(0.55f, 0.36f, 0.05f), p, 380f, 380f, true);
            aura.life = 1.25f;
            aura.a0 = 0.6f; aura.a1 = 0f; aura.aHold = 0.62f;

            var pillar = NewFx(SpellVFXTextures.Beam, c, p + new Vector2(0f, 120f), 220f, 460f, false);
            pillar.life = 1.2f;
            pillar.s0 = new Vector2(1f, 0.85f);
            pillar.s1 = new Vector2(1f, 1.05f);
            pillar.a0 = 0.42f; pillar.a1 = 0f; pillar.aHold = 0.55f;

            var core = NewFx(SpellVFXTextures.Beam, Color.white, p + new Vector2(0f, 120f), 58f, 420f);
            core.life = 1.05f;
            core.s0 = new Vector2(1f, 0.9f);
            core.s1 = new Vector2(1f, 1f);
            core.a0 = 0.65f; core.a1 = 0f; core.aHold = 0.45f;

            Rune(p + new Vector2(0f, -52f), c, 310f, 1.2f, 0f, 140f, 0.8f, 0.6f, true, 0.2f);

            for (int i = 0; i < 3; i++)
            {
                var ring = Ring(p + new Vector2(0f, -50f), c, 150f + i * 40f, 0.9f, 0.85f, 0.2f);
                ring.delay = i * 0.10f;
                ring.from = p + new Vector2(0f, -50f);
                ring.to = p + new Vector2(0f, -120f);
                ring.s1 = new Vector2(1.35f, 1.35f);
            }

            for (int i = 0; i < 24; i++)
            {
                float sx = Random.Range(-70f, 70f);
                Vector2 start = p + new Vector2(sx, Random.Range(-60f, 30f));
                var mote = NewFx(SpellVFXTextures.Glow, i % 3 == 0 ? Color.white : gold, start,
                    Random.Range(12f, 26f), Random.Range(12f, 26f));
                mote.life = Random.Range(0.55f, 0.95f);
                mote.delay = Random.Range(0f, 0.4f);
                mote.from = start;
                mote.to = start + new Vector2(Random.Range(-18f, 18f), Random.Range(100f, 180f));
                mote.a0 = 0.9f; mote.a1 = 0f;
                mote.s0 = Vector2.one; mote.s1 = new Vector2(0.25f, 0.25f);
            }

            Star(p + new Vector2(0f, 20f), gold, 190f, 0.55f);
            TextPop(ctx.amount, p + new Vector2(0f, 130f), 42, new Color(1f, 0.94f, 0.60f));
            yield return null;
        }

        // 5. Heal: green pillar, plus signs and restorative motes over the leader.
        private IEnumerator FxHeal(SpellVFXContext ctx)
        {
            var green = new Color(0.42f, 1f, 0.64f);
            var c = Color.Lerp(ctx.color, green, 0.65f);
            Vector2 p = T(ctx.target);

            var aura = NewFx(SpellVFXTextures.Glow, new Color(0.04f, 0.34f, 0.16f), p, 380f, 380f, true);
            aura.life = 1.25f;
            aura.a0 = 0.55f; aura.a1 = 0f; aura.aHold = 0.62f;

            var pillar = NewFx(SpellVFXTextures.Beam, c, p + new Vector2(0f, 110f), 210f, 440f, false);
            pillar.life = 1.2f;
            pillar.s0 = new Vector2(1f, 0.85f);
            pillar.s1 = new Vector2(1f, 1.05f);
            pillar.a0 = 0.38f; pillar.a1 = 0f; pillar.aHold = 0.55f;

            var core = NewFx(SpellVFXTextures.Beam, Color.white, p + new Vector2(0f, 110f), 54f, 400f);
            core.life = 1.05f;
            core.s0 = new Vector2(1f, 0.9f);
            core.s1 = new Vector2(1f, 1f);
            core.a0 = 0.6f; core.a1 = 0f; core.aHold = 0.45f;

            Rune(p + new Vector2(0f, -50f), c, 300f, 1.15f, 40f, -120f, 0.75f, 0.6f, true, 0.15f);

            for (int i = 0; i < 2; i++)
            {
                var ring = Ring(p + new Vector2(0f, -50f), c, 160f + i * 40f, 0.85f, 0.85f, 0.2f);
                ring.delay = i * 0.14f;
                ring.s0 = new Vector2(0.35f, 0.35f);
                ring.s1 = new Vector2(1.30f, 1.30f);
            }

            for (int i = 0; i < 20; i++)
            {
                float sx = Random.Range(-62f, 62f);
                Vector2 start = p + new Vector2(sx, Random.Range(-60f, 20f));
                var mote = NewFx(SpellVFXTextures.Glow, i % 3 == 0 ? Color.white : c, start,
                    Random.Range(12f, 24f), Random.Range(12f, 24f));
                mote.life = Random.Range(0.55f, 1.0f);
                mote.delay = Random.Range(0f, 0.4f);
                mote.from = start;
                mote.to = start + new Vector2(Random.Range(-20f, 20f), Random.Range(90f, 160f));
                mote.a0 = 0.9f; mote.a1 = 0f;
                mote.s0 = Vector2.one; mote.s1 = new Vector2(0.22f, 0.22f);
            }

            for (int i = 0; i < 8; i++)
            {
                Vector2 start = p + new Vector2(Random.Range(-74f, 74f), Random.Range(-80f, 10f));
                var plus = NewFx(SpellVFXTextures.Plus, i % 2 == 0 ? Color.white : c, start, 36f, 36f);
                plus.life = Random.Range(0.65f, 1.0f);
                plus.delay = Random.Range(0f, 0.35f);
                plus.from = start;
                plus.to = start + new Vector2(Random.Range(-12f, 12f), Random.Range(100f, 170f));
                plus.a0 = 0.95f; plus.a1 = 0f;
                plus.r0 = 0f; plus.r1 = Random.Range(-45f, 45f);
            }

            Star(p + new Vector2(0f, 16f), Color.white, 150f, 0.5f);
            TextPop(ctx.amount, p + new Vector2(0f, 126f), 42, new Color(0.78f, 1f, 0.84f));
            yield return null;
        }

        // 6. Draw: cards arc from the deck into the hand with luminous trails.
        private IEnumerator FxDraw(SpellVFXContext ctx)
        {
            var c = ctx.color;
            Vector2 d = T(ctx.deck), h = T(ctx.hand);

            Glow(d, c, 200f, 0.8f, 0.6f, 0.35f);
            Ring(d, c, 140f, 0.55f, 0.7f);

            for (int i = 0; i < 3; i++)
            {
                float delay = i * 0.13f;
                Vector2 s = d + new Vector2(Random.Range(-10f, 10f), Random.Range(-10f, 10f));
                Vector2 e = h + new Vector2(Random.Range(-90f, 90f), Random.Range(-10f, 10f));
                Vector2 ctrl = (s + e) * 0.5f + new Vector2(0f, 150f);

                var halo = NewFx(SpellVFXTextures.Glow, c, s, 170f, 220f);
                halo.curve = true; halo.from = s; halo.ctrl = ctrl; halo.to = e;
                halo.life = 0.55f; halo.delay = delay;
                halo.s0 = new Vector2(0.5f, 0.5f); halo.s1 = new Vector2(1.1f, 1.1f);
                halo.a0 = 0.6f; halo.a1 = 0.2f; halo.ease = 5;

                var card = NewFx(SpellVFXTextures.Card, Color.Lerp(c, Color.white, 0.25f), s, 112f, 154f, true);
                card.curve = true; card.from = s; card.ctrl = ctrl; card.to = e;
                card.life = 0.55f; card.delay = delay;
                card.s0 = new Vector2(0.45f, 0.45f); card.s1 = new Vector2(1f, 1f);
                card.r0 = -30f; card.r1 = 0f;
                card.a0 = 0f; card.a1 = 1f;
                card.pop = true;
                card.ease = 5;

                for (int k = 1; k <= 7; k++)
                {
                    float q = k / 8f;
                    var tp = Bez(s, ctrl, e, q);
                    var tr = NewFx(SpellVFXTextures.Glow, c, tp, 22f, 22f);
                    tr.life = 0.30f;
                    tr.delay = delay + q * 0.55f;
                    tr.a0 = 0.6f; tr.a1 = 0f;
                }
            }

            yield return Wait(0.52f);
            Ring(h, c, 210f, 0.55f, 0.85f);
            Star(h, Color.white, 150f, 0.35f);
            TextPop(ctx.amount, h + new Vector2(0f, 96f), 36, new Color(0.90f, 0.95f, 1f));
        }

        // 7. Mana: a large aether orb rises from the deck and pulses into the crystal.
        private IEnumerator FxMana(SpellVFXContext ctx)
        {
            var c = ctx.color;
            Vector2 d = T(ctx.deck), m = T(ctx.mana);
            Vector2 ctrl = (d + m) * 0.5f + new Vector2(80f, 110f);

            Glow(d, c, 220f, 0.8f, 0.6f, 0.4f);
            Ring(d, c, 150f, 0.55f, 0.75f);

            var orb = NewFx(SpellVFXTextures.Glow, c, d, 180f, 180f);
            orb.curve = true; orb.from = d; orb.ctrl = ctrl; orb.to = m;
            orb.life = 0.65f;
            orb.s0 = new Vector2(0.35f, 0.35f); orb.s1 = new Vector2(1.15f, 1.15f);
            orb.a0 = 1f; orb.a1 = 0.9f;
            orb.ease = 4;

            var core = NewFx(SpellVFXTextures.Star, Color.white, d, 100f, 100f);
            core.curve = true; core.from = d; core.ctrl = ctrl; core.to = m;
            core.life = 0.65f;
            core.s0 = new Vector2(0.35f, 0.35f); core.s1 = new Vector2(0.85f, 0.85f);
            core.a0 = 0.95f; core.a1 = 0.8f;
            core.ease = 4;

            for (int k = 1; k <= 11; k++)
            {
                float q = k / 12f;
                var tp = Bez(d, ctrl, m, q);
                var tr = NewFx(SpellVFXTextures.Glow, c, tp, 32f, 32f);
                tr.life = 0.36f;
                tr.delay = q * 0.65f;
                tr.a0 = 0.6f; tr.a1 = 0f;
            }

            yield return Wait(0.65f);
            Ring(m, c, 180f, 0.55f, 0.9f, 0.15f);
            Ring(m, Color.white, 110f, 0.4f, 0.8f);
            Star(m, c, 180f, 0.45f);
            TextPop(string.IsNullOrEmpty(ctx.amount) ? "+2 MANA" : ctx.amount,
                m + new Vector2(0f, 88f), 36, new Color(0.78f, 0.92f, 1f));
        }

        // 8. Summon: rune circle, light pillar and a materialisation burst.
        private IEnumerator FxSummon(SpellVFXContext ctx)
        {
            var c = ctx.color;
            Vector2 p = T(ctx.target);

            Rune(p + new Vector2(0f, -6f), c, 360f, 1.3f, 0f, 210f, 0.9f, 0.55f, true, 0.35f);
            Rune(p + new Vector2(0f, -6f), Color.white, 260f, 1.1f, 60f, -140f, 0.55f, 0.45f);

            var pillar = NewFx(SpellVFXTextures.Beam, c, p + new Vector2(0f, 150f), 230f, 560f, false);
            pillar.life = 1.15f;
            pillar.s0 = new Vector2(1f, 0.85f);
            pillar.s1 = new Vector2(1f, 1.05f);
            pillar.a0 = 0.45f; pillar.a1 = 0f; pillar.aHold = 0.5f;

            var pillarCore = NewFx(SpellVFXTextures.Beam, Color.white, p + new Vector2(0f, 150f), 64f, 520f);
            pillarCore.life = 1.0f;
            pillarCore.s0 = new Vector2(1f, 0.9f);
            pillarCore.s1 = new Vector2(1f, 1f);
            pillarCore.a0 = 0.7f; pillarCore.a1 = 0f; pillarCore.aHold = 0.4f;

            for (int i = 0; i < 28; i++)
            {
                Vector2 start = p + new Vector2(Random.Range(-80f, 80f), Random.Range(-40f, 30f));
                var mote = NewFx(SpellVFXTextures.Glow, i % 4 == 0 ? Color.white : c, start,
                    Random.Range(12f, 28f), Random.Range(12f, 28f));
                mote.life = Random.Range(0.6f, 1.1f);
                mote.delay = Random.Range(0f, 0.45f);
                mote.from = start;
                mote.to = start + new Vector2(Random.Range(-20f, 20f), Random.Range(140f, 260f));
                mote.a0 = 0.9f; mote.a1 = 0f;
                mote.s0 = Vector2.one; mote.s1 = new Vector2(0.18f, 0.18f);
            }

            yield return Wait(0.62f);
            Impact(p, c, 1.15f, "", Color.white);
            Ring(p + new Vector2(0f, -30f), c, 220f, 0.55f, 0.9f);
            TextPop(string.IsNullOrEmpty(ctx.amount) ? "SUMMONED" : ctx.amount,
                p + new Vector2(0f, 130f), 40, new Color(0.92f, 0.97f, 1f));
            Shake(5f, 0.28f);
        }

        // 9. Swap: two cards physically trade places on mirrored arcs.
        private IEnumerator FxSwap(SpellVFXContext ctx)
        {
            var c = ctx.color;
            Vector2 a = T(ctx.target), b = T(ctx.target2);
            Vector2 mid = (a + b) * 0.5f;

            var link = NewFx(SpellVFXTextures.Streak, c, mid, 320f, 90f);
            link.life = 0.9f;
            link.from = a; link.to = b;
            link.s0 = new Vector2(0.4f, 0.4f);
            link.s1 = new Vector2(1.1f, 1.1f);
            link.r0 = Mathf.Atan2(b.y - a.y, b.x - a.x) * Mathf.Rad2Deg;
            link.r1 = link.r0;
            link.a0 = 0.5f; link.a1 = 0f; link.aHold = 0.4f;

            Vector2 c1 = new Vector2(a.x - 170f, mid.y);
            Vector2 c2 = new Vector2(b.x + 170f, mid.y);

            var cardA = NewFx(SpellVFXTextures.Card, c, a, 116f, 160f, true);
            cardA.curve = true; cardA.from = a; cardA.ctrl = c1; cardA.to = b;
            cardA.life = 0.7f;
            cardA.s0 = Vector2.one; cardA.s1 = Vector2.one;
            cardA.a0 = 0f; cardA.a1 = 1f;
            cardA.pop = true;
            cardA.r0 = 0f; cardA.r1 = 360f;
            cardA.ease = 4;

            var cardB = NewFx(SpellVFXTextures.Card, Color.white, b, 116f, 160f, true);
            cardB.curve = true; cardB.from = b; cardB.ctrl = c2; cardB.to = a;
            cardB.life = 0.7f;
            cardB.s0 = Vector2.one; cardB.s1 = Vector2.one;
            cardB.a0 = 0f; cardB.a1 = 1f;
            cardB.pop = true;
            cardB.r0 = 0f; cardB.r1 = -360f;
            cardB.ease = 4;

            for (int k = 1; k <= 8; k++)
            {
                float q = k / 9f;
                var ta = Bez(a, c1, b, q);
                var tb = Bez(b, c2, a, q);
                var g1 = NewFx(SpellVFXTextures.Glow, c, ta, 24f, 24f);
                g1.life = 0.32f; g1.delay = q * 0.7f; g1.a0 = 0.7f; g1.a1 = 0f;
                var g2 = NewFx(SpellVFXTextures.Glow, Color.white, tb, 24f, 24f);
                g2.life = 0.32f; g2.delay = q * 0.7f; g2.a0 = 0.7f; g2.a1 = 0f;
            }

            Ring(a, c, 170f, 0.55f, 0.8f);
            Ring(b, c, 170f, 0.55f, 0.8f);
            yield return Wait(0.7f);
            Impact(a, c, 0.65f, "", Color.white);
            Impact(b, Color.white, 0.65f, "", Color.white);
            TextPop(string.IsNullOrEmpty(ctx.amount) ? "SWAP" : ctx.amount,
                mid + new Vector2(0f, 110f), 40, new Color(0.92f, 0.95f, 1f));
        }

        // 10. Counter: the board dims, a giant seal rises, then shatters.
        private IEnumerator FxCounter(SpellVFXContext ctx)
        {
            var c = ctx.color;
            Vector2 p = ctx.center != null ? T(ctx.center) : Vector2.zero;

            TintScreen(new Color(0f, 0f, 0.02f), 0.62f, 1.5f);

            var outer = Rune(p, c, 480f, 0.55f, -40f, 110f, 0.95f, 0.95f, true, 0.95f);
            outer.s0 = new Vector2(0.45f, 0.45f);
            var inner = Rune(p, Color.white, 340f, 0.55f, 40f, -150f, 0.6f, 0.95f, false, 0.6f);
            inner.s0 = new Vector2(0.4f, 0.4f);

            Ring(p, c, 260f, 0.6f, 0.85f);
            Ring(p, Color.white, 180f, 0.45f, 0.75f);

            yield return Wait(0.46f);

            Burst(p, c, 620f, 0.5f, 0.95f);
            Star(p, new Color(1f, 0.96f, 0.75f), 460f, 0.5f);
            Star(p, Color.white, 260f, 0.3f);
            Ring(p, c, 380f, 0.6f, 0.9f, 0.15f);
            Ring(p, Color.white, 260f, 0.45f, 0.8f);
            Shards(p, c, 22, 1.5f);
            Flash(new Color(1f, 0.96f, 0.82f), 0.34f, 0.30f);
            TextPop("COUNTERED", p + new Vector2(0f, 200f), 48, new Color(1f, 0.94f, 0.66f));
            Shake(10f, 0.34f);
        }

        // 11. Execute: a guillotine blade drops, followed by a red slash and heavy hit.
        private IEnumerator FxExecute(SpellVFXContext ctx)
        {
            var c = new Color(1f, 0.28f, 0.36f);
            Vector2 p = T(ctx.target);
            Vector2 start = p + new Vector2(0f, 760f);
            Vector2 end = p + new Vector2(0f, 225f);

            TintScreen(new Color(0.25f, 0f, 0.03f), 0.28f, 1.4f);
            Rune(p + new Vector2(0f, -60f), c, 330f, 1.1f, 0f, 120f, 0.55f, 0.6f, true, 0.2f);

            for (int i = 0; i < 7; i++)
            {
                var streak = NewFx(SpellVFXTextures.Streak, c, start + new Vector2(-72f + i * 24f, 40f), 10f, 150f);
                streak.life = 0.36f;
                streak.from = start + new Vector2(-72f + i * 24f, 40f);
                streak.to = end + new Vector2(-72f + i * 24f, 40f);
                streak.r0 = 90f; streak.r1 = 90f;
                streak.a0 = 0.45f; streak.a1 = 0f;
                streak.ease = 2;
            }

            var blade = NewFx(SpellVFXTextures.Blade, new Color(0.84f, 0.88f, 1f), start, 230f, 420f);
            blade.life = 0.40f;
            blade.from = start; blade.to = end;
            blade.a0 = 0f; blade.a1 = 1f;
            blade.ease = 6;

            var edge = NewFx(SpellVFXTextures.Solid, c, start + new Vector2(0f, -200f), 210f, 9f);
            edge.life = 0.40f;
            edge.from = start + new Vector2(0f, -200f);
            edge.to = end + new Vector2(0f, -200f);
            edge.a0 = 0.9f; edge.a1 = 0.9f;
            edge.ease = 6;

            yield return Wait(0.42f);

            var slash = NewFx(SpellVFXTextures.Slash, c, p, 460f, 300f);
            slash.life = 0.4f;
            slash.r0 = -12f; slash.r1 = 8f;
            slash.s0 = new Vector2(0.5f, 0.5f);
            slash.s1 = new Vector2(1.25f, 1.25f);
            slash.a0 = 1f; slash.a1 = 0f;

            Burst(p, c, 520f, 0.45f, 0.9f);
            Impact(p, c, 1.5f, "", Color.white);
            Shards(p, c, 16, 1.4f);
            Flash(new Color(0.8f, 0.03f, 0.10f), 0.34f, 0.30f, false);
            TextPop("EXECUTED", p + new Vector2(0f, -180f), 48, new Color(1f, 0.64f, 0.64f));
            Shake(12f, 0.38f);
        }

        // 12. Utility: twin counter-rotating seals, a cleanse sweep and rising motes.
        private IEnumerator FxUtility(SpellVFXContext ctx)
        {
            var c = ctx.color;
            Vector2 p = ctx.center != null ? T(ctx.center) : Vector2.zero;

            var outer = Rune(p, c, 460f, 1.1f, 0f, 150f, 0.8f, 0.6f, true, 0.25f);
            outer.s0 = new Vector2(0.5f, 0.5f);
            var inner = Rune(p, Color.white, 330f, 1.0f, 40f, -160f, 0.6f, 0.55f, false, 0.2f);
            inner.s0 = new Vector2(0.4f, 0.4f);

            var sweep = NewFx(SpellVFXTextures.Streak, c, p, 520f, 140f);
            sweep.life = 0.8f;
            sweep.from = p + new Vector2(-260f, 0f);
            sweep.to = p + new Vector2(260f, 0f);
            sweep.s0 = new Vector2(1f, 0.2f);
            sweep.s1 = new Vector2(1f, 1f);
            sweep.a0 = 0.65f; sweep.a1 = 0f; sweep.aHold = 0.3f;
            sweep.ease = 4;

            for (int i = 0; i < 30; i++)
            {
                Vector2 start = p + new Vector2(Random.Range(-180f, 180f), Random.Range(-130f, 130f));
                var mote = NewFx(SpellVFXTextures.Glow, i % 3 == 0 ? Color.white : c, start,
                    Random.Range(10f, 20f), Random.Range(10f, 20f));
                mote.life = Random.Range(0.6f, 1.0f);
                mote.delay = Random.Range(0f, 0.45f);
                mote.from = start;
                mote.to = start + new Vector2(Random.Range(-36f, 36f), Random.Range(40f, 120f));
                mote.a0 = 0.85f; mote.a1 = 0f;
            }

            for (int i = 0; i < 6; i++)
            {
                Vector2 start = p + new Vector2(Random.Range(-150f, 150f), Random.Range(-90f, 60f));
                var plus = NewFx(SpellVFXTextures.Plus, Color.white, start, 30f, 30f);
                plus.life = Random.Range(0.6f, 0.95f);
                plus.delay = Random.Range(0f, 0.4f);
                plus.from = start;
                plus.to = start + new Vector2(Random.Range(-20f, 20f), Random.Range(70f, 130f));
                plus.a0 = 0.8f; plus.a1 = 0f;
            }

            yield return Wait(0.45f);
            Ring(p, c, 280f, 0.6f, 0.85f);
            Ring(p, Color.white, 190f, 0.45f, 0.7f);
            TextPop(string.IsNullOrEmpty(ctx.amount) ? "PURGE" : ctx.amount,
                p + new Vector2(0f, 210f), 40, new Color(0.90f, 0.96f, 1f));
        }
    }
}
