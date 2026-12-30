// Real-Time GPU Intricate Seraphic Light-Wings, Rising Divine Vapor & Immortal Halo Crown shader for #188.
// Combines multi-layered feathered wings with curling golden-emerald incense vapor, delicate
// filigree wisps, and a luminous floating golden halo crown (ZERO flat shapes, ZERO purple!).
Shader "UI/AlphaSaintCrown"
{
    Properties
    {
        [PerRendererData] _MainTex ("Sprite Texture", 2D) = "white" {}
        _Color ("Tint", Color) = (1, 1, 1, 1)
        _Progress ("Blessing Progress (0..1)", Range(0, 1)) = 0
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
                v += a * vnoise(p); p = p * 2.04 + float2(7.3, 13.1); a *= 0.5;
                v += a * vnoise(p); p = p * 2.03 + float2(19.7, 5.9); a *= 0.5;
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
                float2 p = (IN.texcoord - 0.5) * 2.0; // -1..1
                float prog = saturate(_Progress);
                float env = smoothstep(0.0, 0.16, prog) * (1.0 - smoothstep(0.64, 1.0, prog));
                if (env <= 0.004) return half4(0, 0, 0, 0);

                float t = _Time.y;
                float open = 1.0 - pow(1.0 - prog, 2.3);
                float ax = abs(p.x);

                // Swirling rising divine vapor mist behind & through the wings
                float mist1 = fbm3(float2(p.x * 3.2 + _Seed, p.y * 3.2 - t * 1.4));
                float mist2 = fbm3(float2(p.x * 6.5 - _Seed, p.y * 5.8 - t * 2.2 + mist1));
                float divineVapor = smoothstep(0.30, 0.82, mist1 * 0.6 + mist2 * 0.4) * exp(-dot(p, p) * 2.2) * 0.72;

                // 1. Floating Elliptical Golden Immortal Halo Crown with subtle vapor shimmer above card
                float2 hP = float2(p.x * 1.45, (p.y - lerp(0.48, 0.62, open)) * 4.8);
                float hR = length(hP) + (mist2 - 0.5) * 0.04;
                float haloRing = exp(-pow((hR - 0.52) * 18.0, 2.0)) * 1.35 + exp(-pow((hR - 0.52) * 5.0, 2.0)) * 0.45;

                // 2. Intricate Multi-Layered Feathered Light-Wings dissolving softly into golden vapor at tips
                float wingSpan = lerp(0.22, 0.92, open);
                float wingX = ax / max(0.08, wingSpan);
                float archY = 0.22 * sin(saturate(wingX) * 2.6) - 0.18 * wingX * wingX + (mist1 - 0.5) * 0.06;
                float dy = p.y - archY;
                float wingMask = smoothstep(0.08, 0.22, ax) * (1.0 - smoothstep(0.76, 1.02, wingX));

                float featherFine = 0.5 + 0.5 * cos(wingX * 22.0 - p.y * 9.0 + mist2 * 2.2);
                float wingThickness = lerp(0.28, 0.07, wingX);
                float wingBody = exp(-(dy * dy) / max(0.004, wingThickness * wingThickness))
                               * (0.35 + 0.75 * pow(featherFine, 2.2)) * lerp(0.65, 1.25, mist2) * wingMask;
                float wingTopRim = exp(-pow((dy - wingThickness * 0.48) * 18.0, 2.0)) * wingMask * 1.15;

                // Fine rising golden-emerald incense sparks
                float2 sg = float2(p.x * 9.0 + mist1, p.y * 9.0 - t * 2.8 + _Seed);
                float2 sid = floor(sg);
                float2 sf = frac(sg) - 0.5;
                float srnd = hash21(sid + _Seed);
                float sparks = step(0.72, srnd) * exp(-dot(sf, sf) * 85.0) * smoothstep(0.95, 0.25, length(p)) * 1.25;

                float boxFade = smoothstep(1.0, 0.78, max(abs(p.x), abs(p.y)));
                float goldBright  = (haloRing + wingTopRim + sparks + divineVapor * 0.42) * boxFade * env;
                float emeraldWing = (wingBody * 0.90 + divineVapor * 0.80) * boxFade * env;
                float total = goldBright + emeraldWing;
                if (total <= 0.008) return half4(0, 0, 0, 0);

                // Pure Warm Sunlit Gold + Luminous Emerald Green (ZERO purple/violet)
                float3 colEmerald  = float3(0.12, 0.88, 0.54);
                float3 colWarmGold = float3(1.00, 0.86, 0.38);
                float3 colSunWhite = float3(1.00, 0.98, 0.88);

                float3 rgb = lerp(colEmerald, colWarmGold, saturate(goldBright / max(0.05, total) * 1.15 + 0.22));
                rgb = lerp(rgb, colSunWhite, saturate((haloRing + sparks * 0.7 + wingTopRim * 0.5) * 0.62));

                float alpha = saturate(total * 0.90 * IN.color.a);
                return fixed4(rgb * IN.color.rgb, alpha);
            }
        ENDCG
        }
    }
}
