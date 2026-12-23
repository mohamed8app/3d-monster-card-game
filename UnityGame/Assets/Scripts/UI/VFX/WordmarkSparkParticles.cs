using UnityEngine;
using UnityEngine.UI;

namespace MonsterCardGame.UI.VFX
{
    /// <summary>
    /// Zero-GC rising golden embers & moonlit celestial star-motes particle emitter
    /// specifically tailored for the "DECK OF VEILS" Hero Wordmark on PC (16:9) & Mobile (20:9).
    /// </summary>
    [RequireComponent(typeof(CanvasRenderer))]
    public class WordmarkSparkParticles : MaskableGraphic
    {
        private const int MaxSparks = 54;

        private struct Spark
        {
            public bool active;
            public byte kind; // 0 = golden spark, 1 = moon-cyan mote
            public float age;
            public float lifetime;
            public float x, y;
            public float vx, vy;
            public float startSize;
            public float endSize;
            public float curlFreq;
            public float curlAmp;
            public float seed;
            public int tileIndex;
        }

        private readonly Spark[] pool = new Spark[MaxSparks];
        private float emitAccum = 0f;
        private float simTime = 0f;
        private uint rngState = 88421319u;

        private static Texture2D s_atlasTex;
        private static Material s_addMat;

        public override Texture mainTexture
        {
            get
            {
                if (s_atlasTex == null)
                    s_atlasTex = Resources.Load<Texture2D>("StatusVFX/vfx_status_particle_atlas");
                return s_atlasTex != null ? s_atlasTex : base.mainTexture;
            }
        }

        protected override void Awake()
        {
            base.Awake();
            raycastTarget = false;
            rngState = (uint)(GetHashCode() * 2654435761 ^ 0x9E3779B9);
            if (rngState == 0) rngState = 424242u;
            ApplyAdditiveMat();
        }

        private void ApplyAdditiveMat()
        {
            if (s_addMat == null)
                s_addMat = CardStatusParticleVFX.GetAdditiveUIMaterial();
            if (s_addMat != null && material != s_addMat)
                material = s_addMat;
        }

        protected override void OnEnable()
        {
            base.OnEnable();
            ApplyAdditiveMat();
            Prewarm(1.2f);
        }

        protected override void OnDisable()
        {
            base.OnDisable();
            for (int i = 0; i < MaxSparks; i++) pool[i].active = false;
        }

        private float Rand01()
        {
            uint x = rngState;
            x ^= x << 13;
            x ^= x >> 17;
            x ^= x << 5;
            rngState = x;
            return (x & 0x00FFFFFFu) / 16777215f;
        }

        private float RandRange(float a, float b) => a + (b - a) * Rand01();

        private void Prewarm(float seconds)
        {
            for (int i = 0; i < MaxSparks; i++) pool[i].active = false;
            emitAccum = 0f;
            const float step = 0.05f;
            int n = Mathf.CeilToInt(seconds / step);
            for (int i = 0; i < n; i++) StepSim(step);
            SetVerticesDirty();
        }

        private void Update()
        {
            float dt = Mathf.Min(Time.unscaledDeltaTime, 0.05f);
            if (dt <= 0f) return;
            StepSim(dt);
            SetVerticesDirty();
        }

        private void StepSim(float dt)
        {
            simTime += dt;
            float rate = UILayoutProfile.IsMobile ? 14f : 22f;
            emitAccum += dt * rate;
            while (emitAccum >= 1f)
            {
                emitAccum -= 1f;
                SpawnSpark();
            }

            for (int i = 0; i < MaxSparks; i++)
            {
                if (!pool[i].active) continue;
                ref Spark s = ref pool[i];
                s.age += dt;
                if (s.age >= s.lifetime)
                {
                    s.active = false;
                    continue;
                }
                float sway = Mathf.Sin(simTime * s.curlFreq + s.seed) * s.curlAmp;
                s.x += (s.vx + sway) * dt;
                s.y += s.vy * dt;
                s.vy *= (1f - 0.18f * dt);
            }
        }

        private void SpawnSpark()
        {
            int slot = -1;
            for (int i = 0; i < MaxSparks; i++)
            {
                if (!pool[i].active) { slot = i; break; }
            }
            if (slot < 0) return;

            Rect r = rectTransform.rect;
            float hw = r.width > 20f ? r.width * 0.48f : 240f;
            float hh = r.height > 10f ? r.height * 0.42f : 44f;
            bool isCyan = Rand01() < 0.30f; // 70% warm solar gold embers, 30% moonlit veil cyan motes

            pool[slot] = new Spark
            {
                active = true,
                kind = (byte)(isCyan ? 1 : 0),
                age = 0f,
                lifetime = RandRange(1.25f, 2.35f),
                x = RandRange(-hw, hw),
                y = RandRange(-hh * 0.70f, hh * 0.65f),
                vx = RandRange(-8f, 12f),
                vy = RandRange(16f, 40f),
                startSize = isCyan ? RandRange(4.0f, 7.2f) : RandRange(4.8f, 8.8f),
                endSize = 1.1f,
                curlFreq = RandRange(2.2f, 4.6f),
                curlAmp = RandRange(7f, 16f),
                seed = RandRange(0f, 100f),
                tileIndex = isCyan ? 6 : (Rand01() < 0.45f ? 3 : 6)
            };
        }

        protected override void OnPopulateMesh(VertexHelper vh)
        {
            vh.Clear();
            int vertBase = 0;
            for (int i = 0; i < MaxSparks; i++)
            {
                if (!pool[i].active) continue;
                ref readonly Spark s = ref pool[i];
                float t = Mathf.Clamp01(s.age / s.lifetime);
                float fadeIn = Mathf.Clamp01(t / 0.18f);
                float fadeOut = 1f - Mathf.Clamp01((t - 0.50f) / 0.50f);
                float twinkle = 0.76f + 0.24f * Mathf.Sin(simTime * 7.5f + s.seed);
                float a = fadeIn * fadeOut * twinkle * (s.kind == 1 ? 0.80f : 0.92f);

                Color col = s.kind == 1
                    ? Color.Lerp(new Color(0.84f, 0.97f, 1.00f, a), new Color(0.32f, 0.80f, 1.00f, a), t)
                    : Color.Lerp(new Color(1.00f, 0.96f, 0.72f, a), new Color(1.00f, 0.62f, 0.16f, a), t);

                float sz = Mathf.Lerp(s.startSize, s.endSize, t);
                float hx = sz * 0.5f;
                float hy = sz * (s.tileIndex == 3 ? 0.90f : 0.50f);

                int colIdx = s.tileIndex & 3;
                int rowIdx = s.tileIndex >> 2;
                float u0 = colIdx * 0.25f + 0.010f;
                float u1 = (colIdx + 1) * 0.25f - 0.010f;
                const float rowH = 1f / 3f;
                float v1 = 1f - rowIdx * rowH - 0.008f;
                float v0 = 1f - (rowIdx + 1) * rowH + 0.008f;

                UIVertex v = UIVertex.simpleVert;
                v.color = col;
                v.position = new Vector2(s.x - hx, s.y - hy); v.uv0 = new Vector2(u0, v0); vh.AddVert(v);
                v.position = new Vector2(s.x - hx, s.y + hy); v.uv0 = new Vector2(u0, v1); vh.AddVert(v);
                v.position = new Vector2(s.x + hx, s.y + hy); v.uv0 = new Vector2(u1, v1); vh.AddVert(v);
                v.position = new Vector2(s.x + hx, s.y - hy); v.uv0 = new Vector2(u1, v0); vh.AddVert(v);
                vh.AddTriangle(vertBase, vertBase + 1, vertBase + 2);
                vh.AddTriangle(vertBase, vertBase + 2, vertBase + 3);
                vertBase += 4;
            }
        }
    }
}
