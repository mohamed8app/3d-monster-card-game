// Real-Time GPU Shimmering Rain of Mercy & Rising Healing Mist Curtain shader for #185 & #193.
// Renders delicate falling emerald-gold luminous raindrop streaks dissolving into velvety
// curling healing vapor across the entire allied row (ZERO purple/violet!).
Shader "UI/AlphaMercyRain"
{
    Properties
    {
        [PerRendererData] _MainTex ("Sprite Texture", 2D) = "white" {}
        _Color ("Tint", Color) = (1, 1, 1, 1)
        _Progress ("Rain Progress (0..1)", Range(0, 1)) = 0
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

            float rainLayer(float2 uv, float cols, float rows, float speed, float seed)
            {
                // Slight graceful slant as fine silky mercy drizzle falls softly across the cards
                float2 p = float2(uv.x + uv.y * 0.12, uv.y);
                float2 g = float2(p.x * cols + seed, p.y * rows + _Time.y * speed);
                float2 id = floor(g);
                float2 f  = frac(g);
                float rnd = hash21(id + seed);
                if (rnd < 0.42) return 0.0;
                float cx = 0.22 + 0.56 * hash21(id + 13.7);
                float cy = 0.20 + 0.50 * hash21(id + 29.1);
                float dx = abs(f.x - cx);
                float dy = f.y - cy;
                // Smaller, softer, velvety micro-droplet & fine silk mist trail (no big chunky lines!)
                float dropHead = exp(-((dx * dx) / 0.014 + (dy * dy) / 0.022));
                float fineTail = step(0.0, dy) * exp(-(dx * dx) / 0.008) * exp(-dy * 6.5) * 0.55;
                return (dropHead * 0.85 + fineTail) * (0.55 + 0.45 * rnd);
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
                float env = smoothstep(0.0, 0.18, prog) * (1.0 - smoothstep(0.60, 1.0, prog));
                if (env <= 0.004) return half4(0, 0, 0, 0);

                float t = _Time.y;
                float fadeX = smoothstep(0.0, 0.10, uv.x) * smoothstep(1.0, 0.90, uv.x);
                float fadeY = smoothstep(0.0, 0.14, uv.y) * smoothstep(1.0, 0.82, uv.y);

                // 1. Two dense, ultra-fine velvety curtains of tiny luminous emerald-gold rain droplets
                float r1 = rainLayer(uv, 44.0, 6.2, 4.6, _Seed);
                float r2 = rainLayer(uv, 68.0, 9.2, 6.0, _Seed + 19.3) * 0.72;
                float rain = (r1 + r2) * 0.85;

                // 2. Soft curling healing mist rising along the bottom where the rain touches the cards!
                float mistN = vnoise(float2(uv.x * 7.5 + _Seed, uv.y * 4.5 - t * 1.4)) * 0.65
                            + vnoise(float2(uv.x * 15.0 - t * 0.9, uv.y * 9.0 - t * 2.1)) * 0.35;
                float groundMist = smoothstep(0.30, 0.82, mistN) * exp(-pow((uv.y - 0.24) * 3.8, 2.0)) * 0.78;

                float goldBright  = (rain * 1.15) * fadeX * fadeY * env;
                float emeraldMist = (groundMist + rain * 0.42) * fadeX * fadeY * env;
                float total = goldBright + emeraldMist;
                if (total <= 0.008) return half4(0, 0, 0, 0);

                // Signature Alpha Palette: Emerald Green + Warm Sunlit Gold (ZERO purple)
                float3 colEmerald  = float3(0.12, 0.88, 0.54);
                float3 colWarmGold = float3(1.00, 0.86, 0.40);
                float3 colSunWhite = float3(1.00, 0.98, 0.88);

                float3 rgb = lerp(colEmerald, colWarmGold, saturate(goldBright / max(0.05, total) * 1.1));
                rgb = lerp(rgb, colSunWhite, saturate(rain * 0.55));

                float alpha = saturate(total * 0.90 * IN.color.a);
                return fixed4(rgb * IN.color.rgb, alpha);
            }
        ENDCG
        }
    }
}
