using UnityEngine;

namespace MonsterCardGame.UI
{
    /// <summary>
    /// Procedurally generated sprites used by <see cref="SpellVFXSystem"/>.
    /// Everything is built in memory so the VFX package ships with zero extra art files.
    /// </summary>
    public static class SpellVFXTextures
    {
        private static Sprite _glow;
        private static Sprite _ring;
        private static Sprite _star;
        private static Sprite _shard;
        private static Sprite _rune;
        private static Sprite _beam;
        private static Sprite _slash;
        private static Sprite _card;
        private static Sprite _blade;
        private static Sprite _solid;
        private static Sprite _burst;
        private static Sprite _plus;
        private static Sprite _streak;

        public static Sprite Glow { get { if (_glow == null) _glow = BuildGlow(); return _glow; } }
        public static Sprite Ring { get { if (_ring == null) _ring = BuildRing(); return _ring; } }
        public static Sprite Star { get { if (_star == null) _star = BuildStar(); return _star; } }
        public static Sprite Shard { get { if (_shard == null) _shard = BuildShard(); return _shard; } }
        public static Sprite Rune { get { if (_rune == null) _rune = BuildRune(); return _rune; } }
        public static Sprite Beam { get { if (_beam == null) _beam = BuildBeam(); return _beam; } }
        public static Sprite Slash { get { if (_slash == null) _slash = BuildSlash(); return _slash; } }
        public static Sprite Card { get { if (_card == null) _card = BuildCard(); return _card; } }
        public static Sprite Blade { get { if (_blade == null) _blade = BuildBlade(); return _blade; } }
        public static Sprite Burst { get { if (_burst == null) _burst = BuildBurst(); return _burst; } }
        public static Sprite Plus { get { if (_plus == null) _plus = BuildPlus(); return _plus; } }
        public static Sprite Streak { get { if (_streak == null) _streak = BuildStreak(); return _streak; } }

        public static Sprite Solid
        {
            get
            {
                if (_solid == null)
                {
                    var tex = new Texture2D(4, 4, TextureFormat.RGBA32, false);
                    var px = new Color32[16];
                    for (int i = 0; i < px.Length; i++) px[i] = new Color32(255, 255, 255, 255);
                    tex.SetPixels32(px);
                    tex.Apply(false, false);
                    _solid = ToSprite(tex);
                }
                return _solid;
            }
        }

        private static Sprite ToSprite(Texture2D tex)
        {
            tex.wrapMode = TextureWrapMode.Clamp;
            tex.filterMode = FilterMode.Bilinear;
            return Sprite.Create(tex, new Rect(0, 0, tex.width, tex.height), new Vector2(0.5f, 0.5f), 100f, 0, SpriteMeshType.FullRect);
        }

        private static Texture2D MakeTex(int w, int h)
        {
            var tex = new Texture2D(w, h, TextureFormat.RGBA32, false);
            tex.wrapMode = TextureWrapMode.Clamp;
            tex.filterMode = FilterMode.Bilinear;
            return tex;
        }

        private static float Band(float r, float inner, float outer, float soft)
        {
            return Mathf.SmoothStep(0f, 1f, (r - inner + soft) / soft) *
                   (1f - Mathf.SmoothStep(0f, 1f, (r - outer) / soft));
        }

        // Soft radial falloff with a hot core.
        private static Sprite BuildGlow()
        {
            const int S = 128;
            var tex = MakeTex(S, S);
            var px = new Color32[S * S];
            for (int y = 0; y < S; y++)
            {
                for (int x = 0; x < S; x++)
                {
                    float u = (x + 0.5f) / S * 2f - 1f;
                    float v = (y + 0.5f) / S * 2f - 1f;
                    float r = Mathf.Sqrt(u * u + v * v);
                    float a = Mathf.Pow(Mathf.Clamp01(1f - r), 2.6f);
                    a = Mathf.Max(a, Mathf.Pow(Mathf.Clamp01(1f - r * 2.6f), 3f) * 0.85f);
                    px[y * S + x] = new Color(1f, 1f, 1f, Mathf.Clamp01(a));
                }
            }
            tex.SetPixels32(px);
            tex.Apply(false, false);
            return ToSprite(tex);
        }

        // Thin luminous annulus.
        private static Sprite BuildRing()
        {
            const int S = 256;
            var tex = MakeTex(S, S);
            var px = new Color32[S * S];
            for (int y = 0; y < S; y++)
            {
                for (int x = 0; x < S; x++)
                {
                    float u = (x + 0.5f) / S * 2f - 1f;
                    float v = (y + 0.5f) / S * 2f - 1f;
                    float r = Mathf.Sqrt(u * u + v * v);
                    float a = Band(r, 0.76f, 0.87f, 0.05f);
                    a += Mathf.Exp(-Mathf.Pow((r - 0.82f) / 0.11f, 2f)) * 0.22f;
                    px[y * S + x] = new Color(1f, 1f, 1f, Mathf.Clamp01(a));
                }
            }
            tex.SetPixels32(px);
            tex.Apply(false, false);
            return ToSprite(tex);
        }

        // Four point star flare.
        private static Sprite BuildStar()
        {
            const int S = 256;
            var tex = MakeTex(S, S);
            var px = new Color32[S * S];
            for (int y = 0; y < S; y++)
            {
                for (int x = 0; x < S; x++)
                {
                    float u = (x + 0.5f) / S * 2f - 1f;
                    float v = (y + 0.5f) / S * 2f - 1f;
                    float r = Mathf.Sqrt(u * u + v * v);
                    float core = Mathf.Pow(Mathf.Clamp01(1f - r), 3.2f) * 1.15f;
                    float cross = Mathf.Pow(Mathf.Clamp01(1f - Mathf.Abs(u)), 14f) * Mathf.Pow(Mathf.Clamp01(1f - Mathf.Abs(v)), 1.6f);
                    cross += Mathf.Pow(Mathf.Clamp01(1f - Mathf.Abs(v)), 14f) * Mathf.Pow(Mathf.Clamp01(1f - Mathf.Abs(u)), 1.6f);
                    float diag = (Mathf.Pow(Mathf.Clamp01(1f - Mathf.Abs(u + v) * 1.41f), 10f) +
                                  Mathf.Pow(Mathf.Clamp01(1f - Mathf.Abs(u - v) * 1.41f), 10f)) * 0.25f;
                    px[y * S + x] = new Color(1f, 1f, 1f, Mathf.Clamp01(core + cross * 1.1f + diag));
                }
            }
            tex.SetPixels32(px);
            tex.Apply(false, false);
            return ToSprite(tex);
        }

        // Elongated diamond shard (points up).
        private static Sprite BuildShard()
        {
            const int S = 128;
            var tex = MakeTex(S, S);
            var px = new Color32[S * S];
            for (int y = 0; y < S; y++)
            {
                for (int x = 0; x < S; x++)
                {
                    float u = (x + 0.5f) / S * 2f - 1f;
                    float v = (y + 0.5f) / S * 2f - 1f;
                    float d = Mathf.Abs(u) / 0.17f + Mathf.Abs(v) / 0.92f;
                    float a = Mathf.Pow(Mathf.Clamp01(1f - d), 1.3f);
                    a *= 0.55f + 0.45f * Mathf.Clamp01(v * 0.5f + 0.6f);
                    px[y * S + x] = new Color(1f, 1f, 1f, Mathf.Clamp01(a));
                }
            }
            tex.SetPixels32(px);
            tex.Apply(false, false);
            return ToSprite(tex);
        }

        // Rotating arcane seal: double ring + tick marks + dashed inner circle.
        private static Sprite BuildRune()
        {
            const int S = 256;
            var tex = MakeTex(S, S);
            var px = new Color32[S * S];
            const float TAU = Mathf.PI * 2f;
            for (int y = 0; y < S; y++)
            {
                for (int x = 0; x < S; x++)
                {
                    float u = (x + 0.5f) / S * 2f - 1f;
                    float v = (y + 0.5f) / S * 2f - 1f;
                    float r = Mathf.Sqrt(u * u + v * v);
                    float ang = Mathf.Atan2(v, u);
                    if (ang < 0f) ang += TAU;

                    float a = Band(r, 0.78f, 0.86f, 0.035f);
                    a += Band(r, 0.70f, 0.72f, 0.02f) * 0.6f;

                    // 36 radial ticks between the two rings
                    float tick = ang / TAU * 36f;
                    float tickDist = Mathf.Abs(tick - Mathf.Floor(tick) - 0.5f);
                    if (tickDist < 0.055f && r > 0.725f && r < 0.775f) a += 0.9f;

                    // dashed inner circle
                    float dash = ang / TAU * 24f;
                    float dashFrac = dash - Mathf.Floor(dash);
                    if (dashFrac > 0.12f && dashFrac < 0.62f) a += Band(r, 0.52f, 0.545f, 0.02f) * 0.85f;

                    // center sigil: tiny diamond
                    float diamond = Mathf.Abs(u) + Mathf.Abs(v);
                    a += Band(diamond, 0.10f, 0.145f, 0.02f) * 0.9f;

                    px[y * S + x] = new Color(1f, 1f, 1f, Mathf.Clamp01(a));
                }
            }
            tex.SetPixels32(px);
            tex.Apply(false, false);
            return ToSprite(tex);
        }

        // Vertical light pillar: horizontal falloff, fades out at the top.
        private static Sprite BuildBeam()
        {
            const int S = 128;
            var tex = MakeTex(S, S);
            var px = new Color32[S * S];
            for (int y = 0; y < S; y++)
            {
                for (int x = 0; x < S; x++)
                {
                    float u = (x + 0.5f) / S * 2f - 1f;
                    float v = (y + 0.5f) / S * 2f - 1f;
                    float side = Mathf.Pow(Mathf.Clamp01(1f - Mathf.Abs(u)), 2.1f);
                    float vertical = Mathf.Pow(Mathf.Clamp01(1f - Mathf.Abs(v)), 0.85f);
                    float topFade = Mathf.Clamp01(1f - (v * 0.5f + 0.5f) * 0.85f);
                    float a = side * vertical * topFade * 1.6f;
                    a += Mathf.Pow(Mathf.Clamp01(1f - Mathf.Abs(u) * 6f), 3f) * vertical * 0.5f;
                    px[y * S + x] = new Color(1f, 1f, 1f, Mathf.Clamp01(a));
                }
            }
            tex.SetPixels32(px);
            tex.Apply(false, false);
            return ToSprite(tex);
        }

        // Crescent sword slash.
        private static Sprite BuildSlash()
        {
            const int S = 256;
            var tex = MakeTex(S, S);
            var px = new Color32[S * S];
            for (int y = 0; y < S; y++)
            {
                for (int x = 0; x < S; x++)
                {
                    float u = (x + 0.5f) / S * 2f - 1f;
                    float v = (y + 0.5f) / S * 2f - 1f;
                    float outer = 1.02f - Mathf.Sqrt(u * u + (v + 0.52f) * (v + 0.52f));
                    float inner = Mathf.Sqrt(u * u + (v + 0.40f) * (v + 0.40f)) - 0.98f;
                    float a = Mathf.Clamp01(outer * 18f) * Mathf.Clamp01(inner * 18f);
                    a *= Mathf.Clamp01(1f - Mathf.Abs(u) * 0.95f);
                    a *= Mathf.Clamp01(1f - Mathf.Abs(u) * 1.6f + 0.15f);
                    px[y * S + x] = new Color(1f, 1f, 1f, Mathf.Clamp01(a));
                }
            }
            tex.SetPixels32(px);
            tex.Apply(false, false);
            return ToSprite(tex);
        }

        // Card shaped plate: translucent fill with a bright rim.
        private static Sprite BuildCard()
        {
            const int W = 128, H = 176;
            var tex = MakeTex(W, H);
            var px = new Color32[W * H];
            for (int y = 0; y < H; y++)
            {
                for (int x = 0; x < W; x++)
                {
                    float u = (x + 0.5f) / W * 2f - 1f;
                    float v = (y + 0.5f) / H * 2f - 1f;
                    float qx = Mathf.Abs(u) - 0.80f + 0.12f;
                    float qy = Mathf.Abs(v) - 0.92f + 0.12f;
                    float d = Mathf.Min(Mathf.Max(qx, qy), 0f) +
                              Mathf.Sqrt(Mathf.Max(qx, 0f) * Mathf.Max(qx, 0f) + Mathf.Max(qy, 0f) * Mathf.Max(qy, 0f)) - 0.12f;
                    float inside = Mathf.Clamp01(-d * 30f);
                    float rim = Mathf.Clamp01(1f - Mathf.Abs(d + 0.035f) * 46f);
                    float fill = inside * 0.35f;
                    float innerGlow = inside * Mathf.Pow(Mathf.Clamp01(1f - Mathf.Abs(u)), 6f) * 0.25f;
                    float a = Mathf.Clamp01(fill + rim + innerGlow);
                    px[y * W + x] = new Color(1f, 1f, 1f, a);
                }
            }
            tex.SetPixels32(px);
            tex.Apply(false, false);
            return ToSprite(tex);
        }

        // Guillotine blade: square shoulders, slanted cutting edge.
        private static Sprite BuildBlade()
        {
            const int W = 128, H = 256;
            var tex = MakeTex(W, H);
            var px = new Color32[W * H];
            for (int y = 0; y < H; y++)
            {
                for (int x = 0; x < W; x++)
                {
                    float u = (x + 0.5f) / W * 2f - 1f;
                    float v = (y + 0.5f) / H * 2f - 1f;
                    float bottom = -0.62f + u * 0.22f;
                    bool inside = u > -0.72f && u < 0.72f && v < 0.94f && v > bottom;
                    float a = 0f;
                    if (inside)
                    {
                        a = 0.82f;
                        float edge = Mathf.Clamp01(1f - Mathf.Abs(v - bottom) * 14f);
                        a = Mathf.Max(a, edge);
                        // subtle top bevel
                        if (v > 0.88f) a = Mathf.Max(a, 0.95f);
                    }
                    px[y * W + x] = new Color(1f, 1f, 1f, a);
                }
            }
            tex.SetPixels32(px);
            tex.Apply(false, false);
            return ToSprite(tex);
        }

        // Twelve-point radiant burst used for impacts and seals.
        private static Sprite BuildBurst()
        {
            const int S = 256;
            var tex = MakeTex(S, S);
            var px = new Color32[S * S];
            for (int y = 0; y < S; y++)
            {
                for (int x = 0; x < S; x++)
                {
                    float u = (x + 0.5f) / S * 2f - 1f;
                    float v = (y + 0.5f) / S * 2f - 1f;
                    float r = Mathf.Sqrt(u * u + v * v);
                    float ang = Mathf.Atan2(v, u);
                    float rays = Mathf.Pow(Mathf.Abs(Mathf.Cos(ang * 6f)), 9f);
                    float a = rays * Mathf.Pow(Mathf.Clamp01(1f - r), 0.75f) * 1.35f;
                    a += Mathf.Pow(Mathf.Clamp01(1f - r), 3.4f) * 0.75f;
                    a += Mathf.Pow(Mathf.Clamp01(1f - r * 2.2f), 2f) * 0.35f;
                    px[y * S + x] = new Color(1f, 1f, 1f, Mathf.Clamp01(a));
                }
            }
            tex.SetPixels32(px);
            tex.Apply(false, false);
            return ToSprite(tex);
        }

        // Rounded cross used by healing and cleanse effects.
        private static Sprite BuildPlus()
        {
            const int S = 128;
            var tex = MakeTex(S, S);
            var px = new Color32[S * S];
            for (int y = 0; y < S; y++)
            {
                for (int x = 0; x < S; x++)
                {
                    float u = (x + 0.5f) / S * 2f - 1f;
                    float v = (y + 0.5f) / S * 2f - 1f;
                    float ax = Mathf.Abs(u), ay = Mathf.Abs(v);
                    const float arm = 0.24f, len = 0.80f, soft = 0.07f;
                    float h = Mathf.Clamp01((arm - ay) / soft) * Mathf.Clamp01((len - ax) / soft);
                    float vert = Mathf.Clamp01((arm - ax) / soft) * Mathf.Clamp01((len - ay) / soft);
                    float a = Mathf.Max(h, vert);
                    a = Mathf.Pow(a, 0.75f);
                    a += Mathf.Pow(Mathf.Clamp01(1f - Mathf.Sqrt(ax * ax + ay * ay) * 2f), 3f) * 0.35f;
                    px[y * S + x] = new Color(1f, 1f, 1f, Mathf.Clamp01(a));
                }
            }
            tex.SetPixels32(px);
            tex.Apply(false, false);
            return ToSprite(tex);
        }

        // Soft horizontal streak for motion trails.
        private static Sprite BuildStreak()
        {
            const int W = 256, H = 64;
            var tex = MakeTex(W, H);
            var px = new Color32[W * H];
            for (int y = 0; y < H; y++)
            {
                for (int x = 0; x < W; x++)
                {
                    float u = (x + 0.5f) / W * 2f - 1f;
                    float v = (y + 0.5f) / H * 2f - 1f;
                    float along = Mathf.Pow(Mathf.Clamp01(1f - Mathf.Abs(u)), 1.15f);
                    float across = Mathf.Pow(Mathf.Clamp01(1f - Mathf.Abs(v)), 2.6f);
                    float core = Mathf.Pow(Mathf.Clamp01(1f - Mathf.Abs(v) * 2.4f), 3f) * along * 0.6f;
                    px[y * W + x] = new Color(1f, 1f, 1f, Mathf.Clamp01(along * across + core));
                }
            }
            tex.SetPixels32(px);
            tex.Apply(false, false);
            return ToSprite(tex);
        }
    }
}
