// Real-Time GPU Rolling Emerald-Gold Healing Vapor Tide & Botanical Light-Foam Wave shader.
// Sweeps an intricate domain-warped curling steam/mist wave with glowing filigree foam tendrils
// and sunlit pollen across the entire 6-slot allied row (ZERO flat bars, ZERO purple!).
Shader "UI/AlphaHealingTideWave"
{
    Properties
    {
        [PerRendererData] _MainTex ("Sprite Texture", 2D) = "white" {}
        _Color ("Tint", Color) = (1, 1, 1, 1)
        _Progress ("Tide Progress (0..1)", Range(0, 1)) = 0
        _Mode ("0=Gentle Breeze, 1=Surging Center-Outward Tide", Float) = 1
        _Seed ("Seed", Float) = 0

        _StencilComp ("Stencil Comparison", Float) = 8
        _Stencil ("Stencil ID", Float) = 0
        _StencilOp ("Stencil Operation", Float) = 0
        _StencilWriteMask ("Stencil Write Mask", Float) = 255
        _StencilReadMask ("Stencil Read Mask", Float) = 255
        _ColorMask ("Color Mask", Float) = 15
    }

    SubShader
    {
        Tags
        {
            "Queue"="Transparent"
            "IgnoreProjector"="True"
            "RenderType"="Transparent"
            "PreviewType"="Plane"
        }

        Stencil
        {
            Ref [_Stencil]
            Comp [_StencilComp]
            Pass [_StencilOp]
            ReadMask [_StencilReadMask]
            WriteMask [_StencilWriteMask]
        }

        Cull Off
        Lighting Off
        ZWrite Off
        ZTest [unity_GUIZTestMode]
        Blend SrcAlpha One
        ColorMask [_ColorMask]

        Pass
        {
            Name "Default"
        CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma target 3.0

            #include "UnityCG.cginc"

            struct appdata_t
            {
                float4 vertex   : POSITION;
                float4 color    : COLOR;
                float2 texcoord : TEXCOORD0;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };

            struct v2f
            {
                float4 vertex   : SV_POSITION;
                fixed4 color    : COLOR;
                float2 texcoord : TEXCOORD0;
                UNITY_VERTEX_OUTPUT_STEREO
            };

            fixed4 _Color;
            float _Progress;
            float _Mode;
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

            float fbm4(float2 p)
            {
                float v = 0.0;
                float a = 0.50;
                v += a * vnoise(p); p = p * 2.04 + float2(7.3, 13.1); a *= 0.5;
                v += a * vnoise(p); p = p * 2.05 + float2(19.7, 5.9); a *= 0.5;
                v += a * vnoise(p); p = p * 2.02 + float2(3.1, 27.4); a *= 0.5;
                v += a * vnoise(p);
                return v;
            }

            v2f vert(appdata_t v)
            {
                v2f OUT;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(OUT);
                OUT.vertex = UnityObjectToClipPos(v.vertex);
                OUT.texcoord = v.texcoord;
                OUT.color = v.color * _Color;
                return OUT;
            }

            fixed4 frag(v2f IN) : SV_Target
            {
                float2 uv = IN.texcoord;
                float prog = saturate(_Progress);
                float env = smoothstep(0.0, 0.14, prog) * (1.0 - smoothstep(0.66, 1.0, prog));
                if (env <= 0.004) return half4(0, 0, 0, 0);

                float t = _Time.y;
                float y = uv.y - 0.5;
                float fadeY = exp(-y * y * 7.5) * smoothstep(0.50, 0.32, abs(y));
                float fadeX = smoothstep(0.0, 0.07, uv.x) * smoothstep(1.0, 0.93, uv.x);

                // Domain-warped curling healing vapor texture across the wave
                float2 vUV = float2(uv.x * 6.5, uv.y * 3.8 - t * 1.1);
                float2 warp = float2(
                    fbm4(vUV + float2(_Seed, 1.7)),
                    fbm4(vUV + float2(_Seed + 5.3, -2.4))
                ) - 0.5;
                float mist = fbm4(vUV * 1.45 + warp * 1.35);
                float fine = fbm4(vUV * 3.20 + warp * 1.70 - float2(0.0, t * 0.8));

                float bow = (0.25 - y * y) * 0.14 + (mist - 0.5) * 0.07;
                float distCrest;
                float behind;
                if (_Mode > 0.5)
                {
                    float symX = abs(uv.x - 0.5) * 2.0;
                    float front = lerp(0.04, 1.14, pow(prog, 0.82)) + bow;
                    distCrest = front - symX;
                    behind = step(0.0, distCrest);
                }
                else
                {
                    float front = lerp(-0.08, 1.16, prog) + bow;
                    distCrest = front - uv.x;
                    behind = step(0.0, distCrest);
                }

                // 1. Delicate curling golden-foam leading crest + intricate misty vapor wake
                float ridge = 1.0 - abs(fine * 2.0 - 1.0);
                float foamTendrils = pow(saturate(ridge), 4.0) * 1.25;
                float crest = exp(-(distCrest * distCrest) / 0.0014) * (0.75 + 0.65 * fine);
                float vaporWake = behind * exp(-distCrest * 4.8) * smoothstep(0.24, 0.82, mist * 0.62 + fine * 0.38);

                // 2. Tiny sunlit pollen sparkles lifting inside the vapor wake
                float2 pg = float2(uv.x * 22.0 + warp.x * 2.0, uv.y * 7.0 - t * 2.4 + _Seed);
                float2 pid = floor(pg);
                float2 pf = frac(pg) - 0.5;
                float prnd = hash21(pid + _Seed);
                float pollen = step(0.66, prnd) * exp(-dot(pf, pf) * 75.0) * saturate(vaporWake * 2.0 + crest) * 1.35;

                float goldBright  = (crest * 1.15 + foamTendrils * vaporWake * 0.95 + pollen) * fadeY * fadeX * env;
                float emeraldMist = (vaporWake * 1.05 + crest * 0.45) * fadeY * fadeX * env;
                float total = goldBright + emeraldMist;
                if (total <= 0.008) return half4(0, 0, 0, 0);

                // Signature Alpha Palette: Deep Emerald -> Luminous Emerald -> Warm Sunlit Gold -> Ivory-Gold
                float3 colDeepEm   = float3(0.04, 0.56, 0.34);
                float3 colEmerald  = float3(0.14, 0.90, 0.54);
                float3 colWarmGold = float3(1.00, 0.86, 0.40);
                float3 colSunWhite = float3(1.00, 0.98, 0.88);

                float3 rgb = lerp(colDeepEm, colEmerald, saturate(emeraldMist * 1.3));
                rgb = lerp(rgb, colWarmGold, saturate(goldBright * 0.95));
                rgb = lerp(rgb, colSunWhite, saturate((pollen + crest * 0.5) * 0.60));

                float alpha = saturate(total * 0.88 * IN.color.a);
                return fixed4(rgb * IN.color.rgb, alpha);
            }
        ENDCG
        }
    }
}
