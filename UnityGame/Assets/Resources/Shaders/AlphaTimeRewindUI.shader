// Real-Time GPU Ethereal Reverse Golden Sands & Temporal Unwind Vortex shader for #198 Time Rewind.
// Replaces mechanical clock hands with silky counter-clockwise swirling golden-emerald light arcs,
// reverse-flowing stardust sands of time, and a warm purifying restoration flash (ZERO purple!).
Shader "UI/AlphaTimeRewind"
{
    Properties
    {
        [PerRendererData] _MainTex ("Sprite Texture", 2D) = "white" {}
        _Color ("Tint", Color) = (1, 1, 1, 1)
        _Progress ("Rewind Progress (0..1)", Range(0, 1)) = 0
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

            float2 rot2D(float2 p, float a)
            {
                float s = sin(a), c = cos(a);
                return float2(p.x * c - p.y * s, p.x * s + p.y * c);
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
                float r = length(p);
                if (r >= 0.99) return half4(0, 0, 0, 0);

                float prog = saturate(_Progress);
                float env = smoothstep(0.0, 0.14, prog) * (1.0 - smoothstep(0.66, 1.0, prog));
                if (env <= 0.004) return half4(0, 0, 0, 0);

                float t = _Time.y;
                float ang = atan2(p.y, p.x);

                // Smoothly accelerating COUNTER-CLOCKWISE reverse-time vortex (pulls inward then releases cleanly!)
                float pullR = lerp(0.88, 0.24, sin(prog * 3.14159265) * 0.65);
                float spinCCW = prog * 9.5 + t * 2.4;

                // 1. Three silky golden-emerald reverse-spiraling temporal ribbons (zero mechanical clock hands!)
                float spiralA = sin((ang - spinCCW) * 3.0 + r * 8.5);
                float ribbonA = exp(-pow(1.0 - spiralA, 2.0) * 28.0) * exp(-pow((r - pullR * 0.72) * 2.8, 2.0)) * 1.25;

                float spiralB = sin((ang - spinCCW * 1.35 + 1.05) * 2.0 + r * 6.0);
                float ribbonB = exp(-pow(1.0 - spiralB, 2.0) * 34.0) * exp(-pow((r - pullR * 0.48) * 3.2, 2.0)) * 1.05;

                // 2. Swirling misty golden sands of time flowing backward in polar space
                float2 sp = rot2D(p, -spinCCW * 0.65 + (1.0 - r) * 2.4);
                float mist = vnoise(sp * 4.2 + float2(_Seed, prog * 2.8)) * 0.65
                           + vnoise(sp * 8.5 - float2(_Seed * 1.7, prog * 4.0)) * 0.35;
                float sandMist = smoothstep(0.28, 0.84, mist) * exp(-r * r * 2.6) * 0.72;

                // 3. Pinpoint golden time-sand sparkles spiraling inward CCW!
                float2 g = sp * 7.5 + float2(_Seed, -prog * 3.5);
                float2 id = floor(g);
                float2 f = frac(g) - 0.5;
                float rnd = hash21(id + _Seed);
                float sandDots = step(0.66, rnd) * exp(-dot(f, f) * 85.0) * smoothstep(0.95, 0.18, r) * 1.35;

                // 4. Warm sunlit-gold renewal burst right as the rewind finishes (prog ~ 0.56)
                float renewPeak = exp(-pow((prog - 0.56) * 5.2, 2.0));
                float renewGlow = exp(-r * r * 5.5) * renewPeak * 1.15;
                float renewRing = exp(-pow((r - lerp(0.18, 0.86, saturate((prog - 0.42) / 0.45))) * 14.0, 2.0)) * renewPeak * 1.05;

                float radFade = smoothstep(0.99, 0.66, r);
                float goldBright = (ribbonA + sandDots + renewGlow + renewRing) * radFade * env;
                float emeraldBody = (ribbonB + sandMist) * radFade * env;
                float total = goldBright + emeraldBody;
                if (total <= 0.008) return half4(0, 0, 0, 0);

                // Pure Warm Sunlit Gold + Emerald Green (ZERO purple/violet)
                float3 colEmerald  = float3(0.12, 0.88, 0.54);
                float3 colWarmGold = float3(1.00, 0.86, 0.38);
                float3 colSunWhite = float3(1.00, 0.98, 0.88);

                float3 rgb = lerp(colEmerald, colWarmGold, saturate(goldBright / max(0.05, total) * 1.2));
                rgb = lerp(rgb, colSunWhite, saturate((renewGlow + sandDots * 0.6 + ribbonA * 0.35) * 0.65));

                float alpha = saturate(total * 0.92 * IN.color.a);
                return fixed4(rgb * IN.color.rgb, alpha);
            }
        ENDCG
        }
    }
}
