// Sparta Group #7 Signature Shader: Monumental Spartan Relic-Breaker Spear & Banishment Fissure.
// Plunges vertically onto opponent's Covenant or Leader card slot, shattering it with a
// blazing geometric cold-silver starburst & flying steel shards (#213, #219, #227, #229 Exorcism).
Shader "UI/SpartaRelicBreaker"
{
    Properties
    {
        _MainTex ("Texture", 2D) = "white" {}
        _Progress ("Progress", Range(0, 1)) = 0
        _IsExorcism ("Grand Exorcism Banishment Mode (0 or 1)", Range(0, 1)) = 0
        _Seed ("Seed", Float) = 1.0
    }

    SubShader
    {
        Tags { "Queue"="Transparent" "IgnoreProjector"="True" "RenderType"="Transparent" }
        Cull Off
        Lighting Off
        ZWrite Off
        ZTest [unity_GUIZTestMode]
        Blend SrcAlpha One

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
            float _IsExorcism;
            float _Seed;

            float hash21(float2 p)
            {
                p = frac(p * float2(127.1, 311.7));
                p += dot(p, p + 34.23);
                return frac(p.x * p.y);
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

            float fbm3(float2 p)
            {
                float v = 0.0;
                float a = 0.52;
                v += a * vnoise(p); p = p * 2.04 + float2(11.1, 4.3); a *= 0.5;
                v += a * vnoise(p); p = p * 2.02 + float2(5.9, 15.7); a *= 0.5;
                v += a * vnoise(p);
                return v;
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
                float ang = atan2(p.y, p.x);
                float prog = saturate(_Progress);

                // Forged Steel Blue + Cold Silver Palette (ZERO purple/violet)
                float3 steelDeep  = float3(0.14, 0.34, 0.66);
                float3 steelBlue  = float3(0.28, 0.62, 0.96);
                float3 frostIce   = float3(0.70, 0.90, 1.00);
                float3 coldSilver = float3(0.96, 0.99, 1.00);

                float strikeT = saturate(prog / 0.24);
                float strikeEase = 1.0 - pow(1.0 - strikeT, 3.2);
                float impactFlash = exp(-pow((prog - 0.24) / 0.075, 2.0));
                float fadeOut = 1.0 - smoothstep(0.74, 1.0, prog);
                float env = smoothstep(0.0, 0.04, prog) * fadeOut;

                // 1. Monumental Forged-Steel Spearhead descending from y = +1.35 -> y = -0.10
                float tipY = lerp(1.35, -0.12, strikeEase);
                float dy = p.y - tipY;
                float inSpear = smoothstep(-0.02, 0.02, dy) * smoothstep(1.25, 0.95, dy);
                // Ornate Spartan broad-blade spear silhouette with crossguard notch at dy = 0.42
                float bladeW = lerp(0.008, 0.17, smoothstep(0.0, 0.34, dy))
                             * (1.0 - 0.55 * smoothstep(0.36, 0.48, dy));
                float guardW = exp(-pow((dy - 0.42) / 0.045, 2.0)) * 0.24;
                float spearHalfW = max(bladeW, guardW);
                float px = max(0.004, fwidth(p.x) * 1.4);
                float spear = (1.0 - smoothstep(spearHalfW - px, spearHalfW + px, abs(p.x))) * inSpear;
                float spearSpine = exp(-pow(p.x / 0.022, 2.0)) * spear;
                float spearFade = 1.0 - smoothstep(0.54, 0.84, prog);

                // 2. Post-impact Geometric Shatter Starburst & Flying Relic Shards
                float postT = saturate((prog - 0.22) / 0.58);
                float postEase = 1.0 - pow(1.0 - postT, 2.3);
                float postMask = step(0.22, prog);

                // Sharp 6-ray geometric shatter cross + vertical banishment fissure
                float shatterCross = (exp(-pow(abs(p.x) / (0.045 * (1.0 - postT * 0.5)), 2.0)) * smoothstep(0.95, 0.05, abs(p.y))
                                    + exp(-pow(abs(p.y) / (0.032 * (1.0 - postT * 0.5)), 2.0)) * smoothstep(0.85, 0.05, abs(p.x)))
                                   * (0.35 + 1.15 * impactFlash) * postMask;

                // Shockwave diamond-ring expanding outward
                float diamR = (abs(p.x) + abs(p.y)) * 0.72;
                float waveR = lerp(0.08, 0.96, postEase);
                float shockDiam = exp(-pow((diamR - waveR) / 0.048, 2.0)) * (1.0 - postT) * postMask;

                // 10 angular relic-shatter fragments exploding radially outward
                float shardAng = ang + 0.15 * postEase;
                float sector10 = abs(frac(shardAng * (5.0 / 3.14159265) + 0.5) - 0.5) * 2.0;
                float shardDist = lerp(0.10, 0.92, postEase);
                float shards = smoothstep(0.22, 0.04, sector10)
                             * exp(-pow((r - shardDist) / 0.09, 2.0))
                             * (1.0 - smoothstep(0.68, 1.0, prog)) * postMask;

                // 3. #229 Exorcism (T7): Grand Vertical Silver-Blue Banishment Fissure swallowing the Leader aura!
                float fissure = 0.0;
                if (_IsExorcism > 0.01)
                {
                    float fNoise = fbm3(float2(p.x * 5.0 + _Seed, p.y * 3.0 - prog * 2.6));
                    float fWidth = lerp(0.04, 0.34, sin(postT * 3.14159265)) * (1.0 - abs(p.y) * 0.75);
                    float fBody = smoothstep(fWidth + 0.06, fWidth - 0.04, abs(p.x + (fNoise - 0.5) * 0.12))
                                * smoothstep(0.96, 0.25, abs(p.y)) * postMask;
                    float fEdge = exp(-pow((abs(p.x) - fWidth) / 0.025, 2.0)) * smoothstep(0.96, 0.25, abs(p.y)) * postMask;
                    fissure = saturate(fBody * 0.65 + fEdge * 1.4) * _IsExorcism;
                }

                float coreFlash = exp(-r * r * 10.0) * (0.35 + 1.35 * impactFlash) * postMask;

                float3 col = float3(0, 0, 0);
                col += lerp(steelDeep, steelBlue, 0.65) * spear * spearFade * 1.15;
                col += coldSilver * spearSpine * spearFade * 1.55;
                col += lerp(steelBlue, coldSilver, 0.72) * shockDiam * 1.40;
                col += coldSilver * (shatterCross * 1.35 + shards * 1.45 + coreFlash * 1.35);
                col += lerp(steelBlue, frostIce, 0.68) * fissure * 1.35;

                float edgeMask = smoothstep(1.0, 0.86, abs(p.x)) * smoothstep(1.0, 0.86, abs(p.y));
                float alpha = saturate(spear * spearFade * 0.95 + shockDiam * 0.92 + shatterCross * 0.90 + shards * 0.90 + coreFlash * 0.85 + fissure * 0.88);
                alpha *= env * edgeMask * i.color.a;

                return fixed4(col * i.color.rgb, alpha);
            }
            ENDCG
        }
    }
}
