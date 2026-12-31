// Sparta Group #4 Signature Shader: Forged-Steel & Glacial Frost Stake.
// A razor-faceted steel-ice obelisk plunges vertically into a board lane or monster,
// shattering into radiating frost cracks, crystalline ice shards, and sub-zero mist.
Shader "UI/SpartaFrostSpike"
{
    Properties
    {
        _MainTex ("Texture", 2D) = "white" {}
        _Progress ("Progress", Range(0, 1)) = 0
        _FlipY ("Flip Vertical (0=Drop Down, 1=Rise Up)", Float) = 0.0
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
            float _FlipY;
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
                v += a * vnoise(p); p = p * 2.04 + float2(6.3, 12.1); a *= 0.5;
                v += a * vnoise(p); p = p * 2.02 + float2(14.7, 3.9); a *= 0.5;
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
                float2 uv = i.uv;
                if (_FlipY > 0.5) uv.y = 1.0 - uv.y;

                float2 p = (uv - 0.5) * 2.0; // -1..1
                float prog = saturate(_Progress);

                // Forged Steel Blue + Cold Silver Palette (ZERO purple/violet)
                float3 steelDeep  = float3(0.14, 0.35, 0.66);
                float3 steelBlue  = float3(0.28, 0.62, 0.94);
                float3 frostIce   = float3(0.68, 0.88, 1.00);
                float3 coldSilver = float3(0.95, 0.98, 1.00);

                // Fast plunge (0..0.22), impact freeze burst at 0.22, crystalline hold & clean fade
                float plungeT = saturate(prog / 0.22);
                float plungeEase = 1.0 - pow(1.0 - plungeT, 3.0);
                float impactFlash = exp(-pow((prog - 0.22) / 0.065, 2.0));
                float fadeOut = 1.0 - smoothstep(0.72, 1.0, prog);
                float env = smoothstep(0.0, 0.05, prog) * fadeOut;

                // 1. Vertical Forged-Steel & Ice Stake plunging from top (y = +1.35 -> y = -0.32)
                float tipY = lerp(1.25, -0.34, plungeEase);
                float dySpike = p.y - tipY; // 0 at sharp tip, positive up the shaft
                float spikeLen = 1.15;
                float inSpikeY = smoothstep(-0.02, 0.03, dySpike) * smoothstep(spikeLen + 0.05, spikeLen - 0.12, dySpike);
                // Diamond-faceted spear profile: narrows cleanly to a razor point at tipY
                float halfW = lerp(0.006, 0.16, smoothstep(0.0, 0.42, dySpike))
                            * (1.0 - 0.28 * smoothstep(0.55, spikeLen, dySpike));
                float px = max(0.004, fwidth(p.x) * 1.4);
                float spikeBody = (1.0 - smoothstep(halfW - px, halfW + px, abs(p.x))) * inSpikeY;
                // Center beveled steel ridge & left/right facet shading
                float spikeRidge = exp(-pow(p.x / 0.022, 2.0)) * spikeBody;
                float spikeFacet = smoothstep(0.0, halfW, p.x) * spikeBody * 0.45;
                // Stake dissolves slightly faster than the lingering frost crater
                float spikeFade = 1.0 - smoothstep(0.62, 0.90, prog);

                // 2. Ground Frost Impact Crater & Radiating Jagged Ice Cracks centered around (0, -0.22)
                float2 cp = float2(p.x, (p.y + 0.22) * 1.25);
                float cr = length(cp);
                float cAng = atan2(cp.y, cp.x);

                float burstAge = saturate((prog - 0.20) / 0.45);
                float burstGrow = 1.0 - pow(1.0 - burstAge, 2.5);
                float postImpact = step(0.20, prog);

                // 8 jagged radiating crystal frost rays / fissures
                float crackNoise = fbm3(float2(cAng * 2.8 + _Seed, cr * 4.5));
                float rayWave = abs(sin(cAng * 4.0 + (crackNoise - 0.5) * 1.6));
                float cracks = smoothstep(0.14, 0.015, rayWave)
                             * smoothstep(burstGrow * 0.92, burstGrow * 0.15, cr)
                             * smoothstep(0.02, 0.12, cr) * postImpact;

                // Jagged hexagonal ice-crystal ring freezing the slot floor
                float hexMod = 1.0 + 0.12 * cos(cAng * 6.0);
                float ringR = lerp(0.12, 0.78, burstGrow) * hexMod;
                float frostRing = exp(-pow((cr - ringR) / 0.055, 2.0)) * (1.0 - burstAge * 0.65) * postImpact;

                // Sub-zero crystalline mist pooling around the impact
                float mist = fbm3(cp * 3.8 + float2(_Seed, -prog * 1.6))
                           * smoothstep(0.92, 0.10, cr) * postImpact * (0.45 + 0.55 * impactFlash);

                // Central impact starburst
                float coreBurst = exp(-cr * cr * 12.0) * (0.35 + 1.15 * impactFlash) * postImpact;

                float3 col = float3(0, 0, 0);
                col += lerp(steelDeep, steelBlue, 0.6) * mist * 0.85;
                col += lerp(steelDeep, steelBlue, 0.65) * spikeBody * spikeFade * 1.05;
                col += frostIce * spikeFacet * spikeFade;
                col += coldSilver * spikeRidge * spikeFade * (1.25 + 0.55 * impactFlash);
                col += lerp(steelBlue, coldSilver, 0.70) * cracks * 1.35;
                col += lerp(frostIce, coldSilver, 0.65) * frostRing * 1.30;
                col += coldSilver * coreBurst * 1.45;

                float edgeMask = smoothstep(1.0, 0.86, abs(p.x)) * smoothstep(1.0, 0.88, abs(p.y));
                float alpha = saturate(spikeBody * spikeFade * 0.95 + cracks * 0.90 + frostRing * 0.88 + coreBurst * 0.85 + mist * 0.45);
                alpha *= env * edgeMask * i.color.a;

                return fixed4(col * i.color.rgb, alpha);
            }
            ENDCG
        }
    }
}
