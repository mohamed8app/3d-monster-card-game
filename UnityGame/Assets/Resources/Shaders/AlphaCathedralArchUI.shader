// Real-Time GPU Grand Cathedral Sanctuary Arch & Woven Golden-Emerald Mist Veil shader for #195 & #200.
// Arches gracefully across all 6 allied slots with curling sunlit vapor, sacred filigree shimmer,
// and a warm golden protective crest (ZERO flat rectangle, ZERO purple/violet!).
Shader "UI/AlphaCathedralArch"
{
    Properties
    {
        [PerRendererData] _MainTex ("Sprite Texture", 2D) = "white" {}
        _Color ("Tint", Color) = (1, 1, 1, 1)
        _Progress ("Arch Progress (0..1)", Range(0, 1)) = 0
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
                float2 uv = IN.texcoord;
                float prog = saturate(_Progress);
                float env = smoothstep(0.0, 0.16, prog) * (1.0 - smoothstep(0.66, 1.0, prog));
                if (env <= 0.004) return half4(0, 0, 0, 0);

                float t = _Time.y;
                float x = (uv.x - 0.5) * 2.0; // -1..1
                float y = uv.y;               // 0 bottom -> 1 top

                // Arch unfolds from center outward across all 6 slots!
                float spanOpen = lerp(0.15, 1.06, 1.0 - pow(1.0 - prog, 2.2));
                float xMask = 1.0 - smoothstep(spanOpen - 0.16, spanOpen, abs(x));

                // Graceful sanctuary canopy arch contour (highest at center, curving gently down at sides)
                float mist = fbm3(float2(uv.x * 7.0 + _Seed, uv.y * 4.5 - t * 1.1));
                float archY = 0.82 - 0.52 * (x * x) + (mist - 0.5) * 0.04;
                float dy = y - archY;

                // 1. Crisp sunlit-gold upper sanctuary arch crest + secondary inner filigree arch
                float outerArch = exp(-(dy * dy) / 0.00075) * 1.35 + exp(-(dy * dy) / 0.0095) * 0.42;
                float innerDy = y - (archY - 0.12);
                float innerArch = exp(-(innerDy * innerDy) / 0.00045) * 0.72;

                // 2. Soft translucent woven vapor canopy hanging gently beneath the arch
                float underArch = (1.0 - smoothstep(-0.02, 0.05, dy)) * smoothstep(0.04, 0.36, y);
                float weave = sin(uv.x * 48.0 + mist * 4.0) * sin(uv.y * 22.0 - t * 2.0);
                float lattice = pow(saturate(1.0 - abs(weave)), 5.0) * underArch * 0.45;
                float vaporFill = smoothstep(0.26, 0.80, mist) * underArch * 0.55;

                // 3. Soft vertical edge fades
                float fadeX = smoothstep(1.0, 0.86, abs(x));
                float fadeY = smoothstep(0.0, 0.10, y) * smoothstep(1.0, 0.90, y);

                float goldBright  = (outerArch + innerArch + lattice) * xMask * fadeX * fadeY * env;
                float emeraldMist = (vaporFill + outerArch * 0.35) * xMask * fadeX * fadeY * env;
                float total = goldBright + emeraldMist;
                if (total <= 0.008) return half4(0, 0, 0, 0);

                // Pure Emerald Green + Warm Sunlit Gold (ZERO purple/violet)
                float3 colEmerald  = float3(0.10, 0.88, 0.52);
                float3 colWarmGold = float3(1.00, 0.86, 0.38);
                float3 colSunWhite = float3(1.00, 0.98, 0.88);

                float3 rgb = lerp(colEmerald, colWarmGold, saturate(goldBright / max(0.05, total) * 1.1));
                rgb = lerp(rgb, colSunWhite, saturate((outerArch * 0.65) * 0.70));

                float alpha = saturate(total * 0.88 * IN.color.a);
                return fixed4(rgb * IN.color.rgb, alpha);
            }
        ENDCG
        }
    }
}
