// Real-Time GPU Rising 3D Emerald-Gold Mending Scan Rings shader for #172 Mending Touch & #179 Gentle Renewal.
// Sweeps silky elliptical healing bands smoothly from the bottom of the ally card to the top
// with warm sunlit dew shimmer (ZERO lotus repetition, ZERO purple/violet!).
Shader "UI/AlphaMendingSpiral"
{
    Properties
    {
        [PerRendererData] _MainTex ("Sprite Texture", 2D) = "white" {}
        _Color ("Tint", Color) = (1, 1, 1, 1)
        _Progress ("Mending Progress (0..1)", Range(0, 1)) = 0
        _Waves ("Wave Count (1..2)", Float) = 1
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
            float _Waves;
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

            float mendingBand(float2 uv, float p, float delay, float seed)
            {
                float lp = saturate((p - delay) / max(0.001, 1.0 - delay));
                if (lp <= 0.001 || lp >= 0.999) return 0.0;
                float env = smoothstep(0.0, 0.14, lp) * (1.0 - smoothstep(0.68, 1.0, lp));
                float x = (uv.x - 0.5) * 2.0; // -1..1
                // Gentle 3D curved elliptical smile bowing slightly down in front of the card
                float curveY = lerp(0.06, 0.94, 1.0 - pow(1.0 - lp, 1.9)) - (1.0 - x * x) * 0.065;
                float ripple = (vnoise(float2(uv.x * 6.0 + seed, _Time.y * 2.6)) - 0.5) * 0.025;
                float dy = uv.y - (curveY + ripple);

                // Crisp luminous leading mending ring + soft silky trailing emerald wash below it
                float crest = exp(-(dy * dy) / 0.00055) * 1.35;
                float trail = step(dy, 0.0) * exp(dy * 9.5) * 0.62;
                float fadeX = exp(-x * x * 1.85) * smoothstep(1.0, 0.72, abs(x));
                return (crest + trail) * fadeX * env;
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
                float fadeY = smoothstep(0.0, 0.08, uv.y) * smoothstep(1.0, 0.90, uv.y);

                float w1 = mendingBand(uv, prog, 0.00, _Seed);
                float w2 = (_Waves > 1.5) ? mendingBand(uv, prog, 0.24, _Seed + 7.3) * 0.92 : 0.0;

                // Delicate rising dewdrop sparkles inside the emerald wash
                float2 g = float2(uv.x * 11.0 + _Seed, uv.y * 14.0 - _Time.y * 2.8);
                float2 id = floor(g);
                float2 f  = frac(g) - 0.5;
                float rnd = hash21(id + _Seed);
                float dew = step(0.68, rnd) * exp(-dot(f, f) * 75.0) * saturate((w1 + w2) * 1.4);

                float total = (w1 + w2 + dew * 1.3) * fadeY;
                if (total <= 0.008) return half4(0, 0, 0, 0);

                // Signature Alpha Palette: Emerald Green + Warm Sunlit Gold (ZERO purple)
                float3 colEmerald  = float3(0.10, 0.88, 0.52);
                float3 colWarmGold = float3(1.00, 0.86, 0.38);
                float3 colSunWhite = float3(1.00, 0.98, 0.88);

                float3 rgb = lerp(colEmerald, colWarmGold, saturate((w1 + w2) * 0.65 + dew * 0.5));
                rgb = lerp(rgb, colSunWhite, saturate((total - 0.70) * 0.85));

                float alpha = saturate(total * 0.90 * IN.color.a);
                return fixed4(rgb * IN.color.rgb, alpha);
            }
        ENDCG
        }
    }
}
