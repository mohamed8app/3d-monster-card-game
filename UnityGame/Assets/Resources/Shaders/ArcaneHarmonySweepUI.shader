// Real-Time GPU Silky Horizontal Harmony Wave / Prism Breeze Sweep shader for Arcane Hand Cost Discount.
// Sweeps a delicate electric sky-blue & frost-silver harmonic light curtain across the caster's Hand Bar
// (Mode 0: sleek left-to-right breeze; Mode 1: center-outward dual symphony wave) — ZERO purple, ZERO hard box!
Shader "UI/ArcaneHarmonySweep"
{
    Properties
    {
        [PerRendererData] _MainTex ("Sprite Texture", 2D) = "white" {}
        _Color ("Tint", Color) = (1, 1, 1, 1)
        _Progress ("Sweep Progress (0..1)", Range(0, 1)) = 0
        _Mode ("0=LeftToRight, 1=CenterOutward", Float) = 1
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
                float env = smoothstep(0.0, 0.14, prog) * (1.0 - smoothstep(0.70, 1.0, prog));
                if (env <= 0.004) return half4(0, 0, 0, 0);

                float t = _Time.y;
                float y = uv.y - 0.5;
                // Soft vertical & horizontal fade so quad edges NEVER show
                float fadeY = exp(-y * y * 10.5) * smoothstep(0.50, 0.34, abs(y));
                float fadeX = smoothstep(0.0, 0.08, uv.x) * smoothstep(1.0, 0.92, uv.x);

                // Subtle organic curved crest (gently bowed forward at center)
                float curveBias = (0.25 - y * y) * 0.14;
                float ripple = (vnoise(float2(uv.x * 6.0, uv.y * 5.0 - t * 2.5 + _Seed)) - 0.5) * 0.035;

                float distFromCrest;
                float behindMask;
                if (_Mode > 0.5)
                {
                    // Center-outward dual harmonic wave sweeping symmetrically across entire Hand Bar
                    float symX = abs(uv.x - 0.5) * 2.0; // 0 at center -> 1 at edges
                    float front = lerp(0.02, 1.08, pow(prog, 0.85)) + curveBias + ripple;
                    distFromCrest = front - symX;
                    behindMask = step(0.0, distFromCrest);
                }
                else
                {
                    // Left-to-right sleek breeze wave
                    float front = lerp(-0.08, 1.12, prog) + curveBias + ripple;
                    distFromCrest = front - uv.x;
                    behindMask = step(0.0, distFromCrest);
                }

                // 1. Razor-graceful frost-silver leading crest line
                float crestLine = exp(-(distFromCrest * distFromCrest) / 0.00045) * 1.30;
                // 2. Silky trailing harmonic ribbon wake + ethereal misty aurora wisps behind the crest
                float mist1 = vnoise(float2(uv.x * 7.5 - t * 2.2 + _Seed, uv.y * 5.5 + t * 0.8));
                float mist2 = vnoise(float2(uv.x * 15.0 + t * 1.6 + _Seed * 1.7, uv.y * 10.0 - t * 1.2));
                float mistCloud = saturate(mist1 * 0.65 + mist2 * 0.35);
                float wake = behindMask * exp(-distFromCrest * 6.8) * (0.48 + 0.58 * mistCloud);
                // 3. Delicate drifting misty petal/diamond glints floating softly inside the wake
                float2 glGrid = float2(uv.x * 14.0 - t * 1.5 + _Seed, uv.y * 4.5);
                float2 glId = floor(glGrid);
                float2 glF  = frac(glGrid) - 0.5;
                float glRnd = hash21(glId + _Seed);
                float glShape = step(0.62, glRnd) * exp(-(abs(glF.x) * 2.6 + abs(glF.y) * 2.0) * 4.8) * (0.5 + 0.5 * sin(t * 9.0 + glRnd * 30.0));
                // 4. Delicate horizontal harmonic light strings shimmering along the hand bar
                float str1 = exp(-pow(y - sin(uv.x * 9.0 - t * 5.0 + _Seed) * 0.06, 2.0) * 650.0) * 0.55;
                float str2 = exp(-pow(y + sin(uv.x * 12.0 + t * 4.2 + _Seed) * 0.08, 2.0) * 820.0) * 0.40;
                float strings = (str1 + str2) * (crestLine * 0.6 + wake * 1.0);

                float bright = (crestLine + strings + glShape * wake * 1.35) * fadeY * fadeX * env;
                float body   = (wake * 0.92 + crestLine * 0.35 + mistCloud * wake * 0.35) * fadeY * fadeX * env;
                float total  = bright + body;
                if (total <= 0.006) return half4(0, 0, 0, 0);

                // Pure Electric Sky-Blue + Frost Silver (ZERO purple/violet)
                float3 colSkyBlue = float3(0.18, 0.82, 1.00);
                float3 colFrost   = float3(0.95, 0.99, 1.00);

                float3 rgb = lerp(colSkyBlue, colFrost, saturate(bright * 0.78));
                float alpha = saturate(total * 0.90 * IN.color.a);
                return fixed4(rgb * IN.color.rgb, alpha);
            }
        ENDCG
        }
    }
}
