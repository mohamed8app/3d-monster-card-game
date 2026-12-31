// Sparta Group #1 Reborn Signature Shader: Glacial Iron Implosion & Organic Rime Crystallization.
// Uses Alpha-Blended dark smoked-iron depth + luminous moon-platinum organic frost dendrites
// (ZERO target reticles, ZERO geometric crosshairs, ZERO neon cyan, ZERO purple).
Shader "UI/SpartaVaultLock"
{
    Properties
    {
        _MainTex ("Texture", 2D) = "white" {}
        _Progress ("Progress", Range(0, 1)) = 0
        _TierScale ("Tier Intensity (0..1)", Range(0, 1)) = 0.5
        _CrackedCore ("Permanent Aether Fracture (0 or 1)", Range(0, 1)) = 0
        _Seed ("Seed", Float) = 1.0
    }

    SubShader
    {
        Tags { "Queue"="Transparent" "IgnoreProjector"="True" "RenderType"="Transparent" }
        Cull Off
        Lighting Off
        ZWrite Off
        ZTest [unity_GUIZTestMode]
        Blend SrcAlpha OneMinusSrcAlpha

        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma target 3.0
            #include "UnityCG.cginc"

            struct appdata
            {
                float4 vertex : POSITION;
                float2 uv     : TEXCOORD0;
                fixed4 color  : COLOR;
            };

            struct v2f
            {
                float4 vertex : SV_POSITION;
                float2 uv     : TEXCOORD0;
                fixed4 color  : COLOR;
            };

            float _Progress;
            float _TierScale;
            float _CrackedCore;
            float _Seed;

            float hash21(float2 p)
            {
                p = frac(p * float2(127.1, 311.7));
                p += dot(p, p + 34.23);
                return frac(p.x * p.y);
            }

            float2 hash22(float2 p)
            {
                float n = sin(dot(p, float2(41.0, 289.0)));
                return frac(float2(262144.0, 32768.0) * n);
            }

            float vnoise(float2 p)
            {
                float2 i = floor(p);
                float2 f = frac(p);
                f = f * f * (3.0 - 2.0 * f);
                return lerp(
                    lerp(hash21(i), hash21(i + float2(1.0, 0.0)), f.x),
                    lerp(hash21(i + float2(0.0, 1.0)), hash21(i + float2(1.0, 1.0)), f.x),
                    f.y
                );
            }

            float fbm4(float2 p)
            {
                float v = 0.0;
                float a = 0.50;
                v += a * vnoise(p); p = p * 2.04 + float2(8.3, 13.7); a *= 0.5;
                v += a * vnoise(p); p = p * 2.03 + float2(19.1, 5.3); a *= 0.5;
                v += a * vnoise(p); p = p * 2.02 + float2(4.7, 21.9); a *= 0.5;
                v += a * vnoise(p);
                return v;
            }

            float voronoiEdge(float2 x)
            {
                float2 n = floor(x);
                float2 f = frac(x);
                float md1 = 8.0, md2 = 8.0;
                for (int j = -1; j <= 1; j++)
                {
                    for (int i = -1; i <= 1; i++)
                    {
                        float2 g = float2((float)i, (float)j);
                        float2 o = hash22(n + g + _Seed);
                        float2 r = g + o - f;
                        float d = dot(r, r);
                        if (d < md1) { md2 = md1; md1 = d; }
                        else if (d < md2) { md2 = d; }
                    }
                }
                return sqrt(md2) - sqrt(md1);
            }

            v2f vert(appdata v)
            {
                v2f o;
                o.vertex = UnityObjectToClipPos(v.vertex);
                o.uv = v.uv;
                o.color = v.color;
                return o;
            }

            fixed4 frag(v2f i) : SV_Target
            {
                float2 p = (i.uv - 0.5) * 2.0; // -1..1
                float r = length(p);
                if (r > 0.99) return fixed4(0, 0, 0, 0);

                float prog = saturate(_Progress);
                float fadeIn = smoothstep(0.0, 0.12, prog);
                float fadeOut = 1.0 - smoothstep(0.68, 1.0, prog);
                float env = fadeIn * fadeOut;
                if (env <= 0.002) return fixed4(0, 0, 0, 0);

                // Refined Dark-Fantasy Sparta Palette:
                // Deep Smoked Obsidian-Slate + Muted Brushed Steel + Luminous Moon-Platinum (ZERO neon cyan, ZERO purple)
                float3 obsidianMist = float3(0.05, 0.08, 0.13);
                float3 smokedSteel  = float3(0.20, 0.30, 0.42);
                float3 silverSlate  = float3(0.56, 0.69, 0.82);
                float3 moonPlatinum = float3(0.95, 0.97, 1.00);

                float t = _Time.y;
                float ang = atan2(p.y, p.x);

                // 1. Inward-Collapsing Glacial Smoke Vortex (literally chokes & drains the Mana gem!)
                // Coordinates pull inward radially + twist organically with 4-octave domain warp
                float swirlTwist = (1.15 - r) * 2.2 - prog * 3.4;
                float cs = cos(swirlTwist), sn = sin(swirlTwist);
                float2 swirlP = float2(p.x * cs - p.y * sn, p.x * sn + p.y * cs);
                float2 radialPull = swirlP * (1.55 + prog * 0.95);

                float2 warp = float2(
                    fbm4(radialPull * 1.4 + float2(_Seed, -t * 0.65)),
                    fbm4(radialPull * 1.4 + float2(_Seed + 5.7, t * 0.55))
                ) - 0.5;

                float smokeMain = fbm4(radialPull * 1.85 + warp * 1.55);
                float smokeFine = fbm4(radialPull * 3.80 + warp * 1.90 + float2(0.0, prog * 1.4));

                // Soft billowing dark smoked-iron cloud enveloping the Mana gem
                float cloudFalloff = smoothstep(0.96, 0.12, r);
                float darkCloud = smoothstep(0.24, 0.78, smokeMain * 0.65 + smokeFine * 0.35) * cloudFalloff;

                // 2. Silky Platinum-Silver Vapor Filaments spiraling inward inside the dark smoke
                float filamentRidge = 1.0 - abs(smokeFine * 2.0 - 1.0);
                float silverWisps = pow(saturate(filamentRidge), 4.2) * smoothstep(0.92, 0.18, r) * 1.15;

                // 3. Organic Spreading Frost Dendrites (Voronoi crystal veins growing out from center on freeze beat!)
                float freezeGrow = smoothstep(0.14, 0.44, prog);
                float freezePeak = exp(-pow((prog - 0.34) / 0.10, 2.0));
                float maxFrostR = lerp(0.06, 0.74 + 0.10 * _TierScale, freezeGrow);

                float vEdge = voronoiEdge(p * 4.4 + warp * 0.65);
                float frostVeins = (1.0 - smoothstep(0.012, 0.068, vEdge))
                                 * smoothstep(maxFrostR + 0.08, maxFrostR - 0.18, r)
                                 * freezeGrow;

                // Delicate fern-like rime crystal shimmer along the frost interior
                float rimeShiver = pow(saturate(1.0 - abs(fbm4(p * 7.5 + warp * 0.8) * 2.0 - 1.0)), 3.2)
                                 * smoothstep(maxFrostR, 0.05, r) * freezeGrow;

                // 4. Soft Implosion Chill Wave (pulls inward from 0.90 -> 0.14, then snaps with a quiet silver frost bloom)
                float implodeT = saturate(prog / 0.32);
                float implodeR = lerp(0.90, 0.10, 1.0 - pow(1.0 - implodeT, 2.2));
                float implodeMistRing = exp(-pow((r - implodeR) / 0.095, 2.0)) * (0.45 + 0.55 * smokeFine) * (1.0 - smoothstep(0.28, 0.42, prog));

                float coreChill = exp(-r * r * 10.5) * (0.35 + 0.95 * freezePeak);

                // 5. Optional Permanent Aether Shatter Fissure (#214 Mana Siphon & #226 Mana Wither)
                float shatterFissure = 0.0;
                if (_CrackedCore > 0.01)
                {
                    float jagged = abs(fbm4(float2(ang * 2.2 + _Seed, r * 4.8)) - 0.5);
                    shatterFissure = smoothstep(0.055, 0.010, jagged)
                                   * smoothstep(0.82, 0.05, r)
                                   * smoothstep(0.26, 0.42, prog) * _CrackedCore;
                }

                // Compose Alpha-Blended Dark-Fantasy Magic:
                // Dark obsidian-slate shadow base gives REAL weight, while silver wisps & frost veins glow cleanly on top!
                float3 col = lerp(obsidianMist, smokedSteel, smokeMain * 0.85);
                col = lerp(col, silverSlate, saturate(silverWisps * 0.72 + implodeMistRing * 0.85));
                col = lerp(col, moonPlatinum, saturate(frostVeins * 0.90 + rimeShiver * 0.65 + coreChill * 0.85 + shatterFissure * 0.98));
                // Subtle specular boost on the crystalline veins so they sparkle without neon saturation
                col += moonPlatinum * (frostVeins * 0.42 + coreChill * 0.48 + shatterFissure * 0.65 + silverWisps * 0.25);

                float alpha = saturate(darkCloud * 0.76 + silverWisps * 0.52 + frostVeins * 0.88 + implodeMistRing * 0.55 + coreChill * 0.72 + shatterFissure * 0.92);
                alpha *= env * smoothstep(0.98, 0.76, r) * i.color.a;

                return fixed4(col * i.color.rgb, alpha);
            }
            ENDCG
        }
    }
}
