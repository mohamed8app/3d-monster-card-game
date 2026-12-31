// Real-Time GPU Eden Equilibrium Wave & Liquid-Light Harmony Ribbon shader for #199 Miracle of Eden.
// Renders two counter-oscillating emerald & sunlit-gold ribbons of liquid light + soft curling mist
// that gently dampen and flatten into one perfectly level golden line of equilibrium across all allies!
Shader "UI/AlphaEdenBalance"
{
    Properties
    {
        [PerRendererData] _MainTex ("Sprite Texture", 2D) = "white" {}
        _Color ("Tint", Color) = (1, 1, 1, 1)
        _Progress ("Balance Progress (0..1)", Range(0, 1)) = 0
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
                float env = smoothstep(0.0, 0.14, prog) * (1.0 - smoothstep(0.68, 1.0, prog));
                if (env <= 0.004) return half4(0, 0, 0, 0);

                float t = _Time.y;
                float x = uv.x;
                float y = uv.y - 0.5;
                float fadeX = smoothstep(0.0, 0.08, x) * smoothstep(1.0, 0.92, x);
                float fadeY = smoothstep(0.50, 0.34, abs(y));

                // Wave amplitude starts uneven/oscillating and smoothly dampens to PERFECTLY LEVEL (0) at prog ~ 0.62!
                float damp = pow(saturate(1.0 - prog / 0.68), 1.45);
                float mist = vnoise(float2(x * 7.0 + _Seed, y * 5.0 - t * 1.4)) * 0.65
                           + vnoise(float2(x * 15.0 - t * 1.1, y * 9.0 + _Seed)) * 0.35;

                // Two counter-oscillating silky equilibrium waves merging into one harmonious golden horizon!
                float w1Y = sin(x * 10.5 - t * 5.2 + _Seed) * 0.24 * damp + (mist - 0.5) * 0.04 * damp;
                float w2Y = -sin(x * 10.5 + t * 4.6 + _Seed) * 0.22 * damp - (mist - 0.5) * 0.04 * damp;

                float d1 = abs(y - w1Y);
                float d2 = abs(y - w2Y);
                float ribbon1 = exp(-(d1 * d1) / 0.00055) * 1.25 + exp(-(d1 * d1) / 0.0075) * 0.36;
                float ribbon2 = exp(-(d2 * d2) / 0.00055) * 1.15 + exp(-(d2 * d2) / 0.0075) * 0.34;

                // Soft misty harmony band filling between the two waves as they converge
                float bandMist = exp(-y * y * lerp(14.0, 48.0, 1.0 - damp)) * smoothstep(0.26, 0.80, mist) * 0.68;

                // Synchronized warm sunlit-gold equilibrium flash right when the waves level out (prog ~ 0.58)
                float levelFlash = exp(-pow((prog - 0.58) * 5.5, 2.0)) * exp(-y * y * 65.0) * 1.35;

                float goldBright  = (ribbon1 + levelFlash) * fadeX * fadeY * env;
                float emeraldWave = (ribbon2 + bandMist) * fadeX * fadeY * env;
                float total = goldBright + emeraldWave;
                if (total <= 0.008) return half4(0, 0, 0, 0);

                // Pure Emerald Green + Warm Sunlit Gold (ZERO purple/violet)
                float3 colEmerald  = float3(0.12, 0.88, 0.54);
                float3 colWarmGold = float3(1.00, 0.86, 0.40);
                float3 colSunWhite = float3(1.00, 0.98, 0.88);

                float3 rgb = lerp(colEmerald, colWarmGold, saturate(goldBright / max(0.05, total) * 1.1));
                rgb = lerp(rgb, colSunWhite, saturate((levelFlash + ribbon1 * 0.4) * 0.65));

                float alpha = saturate(total * 0.92 * IN.color.a);
                return fixed4(rgb * IN.color.rgb, alpha);
            }
        ENDCG
        }
    }
}
