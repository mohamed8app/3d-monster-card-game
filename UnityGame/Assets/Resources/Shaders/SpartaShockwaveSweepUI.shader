// Sparta Group #5 Signature Shader: Forged-Steel & Glacial Row Shockwave Sweep.
// Sweeps cleanly across all 6 enemy board slots with vertical symmetry (_FlipY for Enemy casts).
// Mode 0: Earth Chains (#208) — ground-hugging interlocking steel chain surge
// Mode 1: Hubris Backlash (#218) — razor silver-blue shearing blade wall stripping all buffs
// Mode 2: Absolute Silence (#223) — solemn glacial-steel silence curtain & frost wave
Shader "UI/SpartaShockwaveSweep"
{
    Properties
    {
        _MainTex ("Texture", 2D) = "white" {}
        _Progress ("Progress", Range(0, 1)) = 0
        _Mode ("Mode (0=EarthChains, 1=DispelBlade, 2=SilenceCurtain)", Float) = 0
        _FlipY ("Flip Vertical (0=Human Cast, 1=Enemy Cast)", Float) = 0.0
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
            float _Mode;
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
                v += a * vnoise(p); p = p * 2.03 + float2(8.1, 5.7); a *= 0.5;
                v += a * vnoise(p); p = p * 2.01 + float2(14.3, 11.2); a *= 0.5;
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

                float p = saturate(_Progress);
                float fadeIn = smoothstep(0.0, 0.08, p);
                float fadeOut = 1.0 - smoothstep(0.76, 1.0, p);
                float env = fadeIn * fadeOut;

                // Forged Steel Blue + Cold Silver Palette (ZERO purple/violet)
                float3 steelDeep  = float3(0.14, 0.34, 0.64);
                float3 steelBlue  = float3(0.28, 0.62, 0.94);
                float3 frostIce   = float3(0.68, 0.88, 1.00);
                float3 coldSilver = float3(0.95, 0.98, 1.00);

                // Expanding shockwave front from center outward across all 6 slots (0.5 -> 0.0 & 1.0)
                float dxCenter = abs(uv.x - 0.5) * 2.0; // 0 at center, 1 at flanks
                float front = lerp(0.0, 1.18, 1.0 - pow(1.0 - saturate(p / 0.72), 2.1));
                float behindFront = smoothstep(front + 0.08, front - 0.04, dxCenter);
                float atFront = exp(-pow((dxCenter - front) / 0.09, 2.0));

                // Sweeping arched blade-wall silhouette (curves gracefully forward at y = 0.5)
                float arcOffset = (1.0 - pow((uv.y - 0.5) * 2.0, 2.0)) * 0.14;
                float bladeFront = exp(-pow((dxCenter - (front - arcOffset)) / 0.055, 2.0));

                float mist = fbm3(float2(uv.x * 7.0, uv.y * 4.0 - p * 2.2) + _Seed);
                float edgeMask = smoothstep(0.0, 0.07, uv.x) * smoothstep(1.0, 0.93, uv.x)
                               * smoothstep(0.0, 0.12, uv.y) * smoothstep(1.0, 0.88, uv.y);

                float3 col = float3(0, 0, 0);
                float alpha = 0.0;

                if (_Mode < 0.5)
                {
                    // Mode 0 (#208 Earth Chains): Twin horizontal forged-steel chain bands surging across the row
                    float y1 = abs(uv.y - 0.30);
                    float y2 = abs(uv.y - 0.62);
                    float lx = frac(uv.x * 26.0 - p * 3.0) - 0.5;
                    float chain1 = (1.0 - smoothstep(0.045, 0.068, y1)) * (0.55 + 0.45 * smoothstep(0.10, 0.34, abs(lx)));
                    float chain2 = (1.0 - smoothstep(0.042, 0.064, y2)) * (0.55 + 0.45 * smoothstep(0.10, 0.34, abs(lx)));
                    float chains = saturate(chain1 + chain2) * behindFront;
                    float chainCore = (exp(-pow(y1 / 0.014, 2.0)) + exp(-pow(y2 / 0.014, 2.0))) * behindFront;
                    float groundFrost = mist * smoothstep(0.85, 0.10, uv.y) * behindFront * 0.55;

                    col += lerp(steelDeep, steelBlue, 0.65) * groundFrost;
                    col += lerp(steelBlue, frostIce, 0.55) * chains * 1.15;
                    col += coldSilver * (chainCore * 0.95 + atFront * 1.25);
                    alpha = saturate(chains * 0.92 + atFront * 0.80 + groundFrost * 0.55);
                }
                else if (_Mode < 1.5)
                {
                    // Mode 1 (#218 Hubris Backlash): Razor silver shearing blade wall + fractured buff-strip glints
                    float shearTrail = smoothstep(front - 0.36, front - 0.02, dxCenter) * behindFront;
                    float streak = vnoise(float2(uv.x * 24.0, uv.y * 12.0 + _Seed)) * shearTrail;
                    float horizSlash = exp(-pow((uv.y - 0.5) / 0.065, 2.0)) * behindFront * 0.75;

                    col += lerp(steelDeep, steelBlue, 0.60) * mist * shearTrail * 0.85;
                    col += lerp(steelBlue, coldSilver, 0.75) * bladeFront * 1.55;
                    col += coldSilver * (horizSlash * 1.10 + streak * 0.65);
                    alpha = saturate(bladeFront * 0.96 + horizSlash * 0.75 + shearTrail * 0.48);
                }
                else
                {
                    // Mode 2 (#223 Absolute Silence): Solemn glacial-steel silence curtain descending & sweeping outward
                    float curtainNoise = fbm3(float2(uv.x * 9.0, uv.y * 5.0 + p * 1.8) + _Seed);
                    float verticalBars = smoothstep(0.35, 0.92, cos(uv.x * 37.699)) * 0.28; // 6-slot subtle harmonic pillars
                    float curtain = (0.48 + 0.52 * curtainNoise + verticalBars) * behindFront;
                    float crest = exp(-pow((uv.y - 0.78) / 0.045, 2.0)) * behindFront;

                    col += lerp(steelDeep, steelBlue, curtainNoise) * curtain * 0.95;
                    col += lerp(frostIce, coldSilver, 0.70) * (bladeFront * 1.45 + crest * 1.10);
                    alpha = saturate(curtain * 0.62 + bladeFront * 0.95 + crest * 0.80);
                }

                alpha *= env * edgeMask * i.color.a;
                return fixed4(col * i.color.rgb, alpha);
            }
            ENDCG
        }
    }
}
