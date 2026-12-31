// Real-Time GPU Radiant Solar Judgement Beam & Golden-Emerald Smite Lance shader for #177, #191, #194.
// Renders a blazing sunlit-gold plasma core wrapped in swirling emerald-gold radiant vapor ribbons
// (spans 100% unbroken in local Canvas space, ZERO purple/violet!).
Shader "UI/AlphaRadiantLance"
{
    Properties
    {
        [PerRendererData] _MainTex ("Sprite Texture", 2D) = "white" {}
        _Color ("Tint", Color) = (1, 1, 1, 1)
        _Progress ("Beam Progress (0..1)", Range(0, 1)) = 0
        _Intensity ("Beam Power (0.8..1.8)", Range(0.6, 2.0)) = 1.0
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
            float _Intensity;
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
                float x = uv.x;
                float y = uv.y - 0.5;
                float prog = saturate(_Progress);

                // Swift solar lance surge: head shoots 0->1.12 in 28% time, holds briefly, then dissolves softly
                float head = saturate(prog / 0.28) * 1.14;
                float headMask = 1.0 - smoothstep(head - 0.14, head + 0.02, x);
                float env = smoothstep(0.0, 0.10, prog) * (1.0 - smoothstep(0.50, 1.0, prog));
                float endFade = smoothstep(0.0, 0.03, x) * smoothstep(1.0, 0.96, x);
                float edgeY = smoothstep(0.50, 0.34, abs(y));
                float master = headMask * env * endFade * edgeY;
                if (master <= 0.005) return half4(0, 0, 0, 0);

                float t = _Time.y;
                float flow = vnoise(float2(x * 8.0 - t * 9.5 + _Seed, y * 6.0)) * 0.65
                           + vnoise(float2(x * 18.0 - t * 14.0, y * 12.0 + _Seed)) * 0.35;

                // 1. Blazing sunlit-white & warm-gold inner solar core
                float coreW = 0.042 * _Intensity * (0.82 + 0.36 * flow);
                float solarCore = exp(-(y * y) / max(0.0002, coreW * coreW)) * 1.45;

                // 2. Twin swirling emerald-gold plasma vapor helices coiling around the solar beam!
                float taper = sin(saturate(x) * 3.14159265);
                float h1 = sin(x * 14.0 - t * 16.0 + _Seed) * 0.14 * taper;
                float h2 = sin(x * 14.0 - t * 16.0 + _Seed + 3.14159) * 0.14 * taper;
                float helix = (exp(-pow((y - h1) * 16.0, 2.0)) + exp(-pow((y - h2) * 16.0, 2.0))) * 0.85;

                // 3. Soft emerald-gold radiant corona surrounding the lance
                float corona = exp(-(y * y) / (0.022 * _Intensity)) * lerp(0.55, 1.15, flow) * 0.68;

                float goldBright  = (solarCore + helix * 0.55) * master;
                float emeraldAura = (corona + helix * 0.65) * master;
                float total = goldBright + emeraldAura;
                if (total <= 0.008) return half4(0, 0, 0, 0);

                // Transition smoothly along beam length: Emerald-Gold at caster -> Blazing Solar Gold-Amber Smite at enemy tip!
                float3 colEmerald    = float3(0.12, 0.88, 0.54);
                float3 colWarmGold   = float3(1.00, 0.84, 0.32);
                float3 colSolarAmber = float3(1.00, 0.56, 0.14);
                float3 colSunWhite   = float3(1.00, 0.98, 0.88);

                float smiteBlend = smoothstep(0.35, 0.92, x);
                float3 auraCol = lerp(colEmerald, colSolarAmber, smiteBlend);
                float3 rgb = lerp(auraCol, colWarmGold, saturate(goldBright / max(0.05, total) * 1.15));
                rgb = lerp(rgb, colSunWhite, saturate(solarCore * 0.72));

                float alpha = saturate(total * 0.94 * IN.color.a);
                return fixed4(rgb * IN.color.rgb, alpha);
            }
        ENDCG
        }
    }
}
