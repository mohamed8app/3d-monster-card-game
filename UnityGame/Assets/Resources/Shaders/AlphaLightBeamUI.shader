// Real-Time GPU Descending Heavenly Sunbeam / Emerald-Gold Healing Pillar shader for Alpha Spells.
// Renders soft volumetric sunlit-gold light shafts wrapped in serene emerald luminescence
// with upward-drifting golden stardust pollen (ZERO hard edges, ZERO purple/violet!).
Shader "UI/AlphaLightBeam"
{
    Properties
    {
        [PerRendererData] _MainTex ("Sprite Texture", 2D) = "white" {}
        _Color ("Tint", Color) = (1, 1, 1, 1)
        _Progress ("Beam Progress (0..1)", Range(0, 1)) = 0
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
                float env = smoothstep(0.0, 0.16, prog) * (1.0 - smoothstep(0.62, 1.0, prog));
                if (env <= 0.004) return half4(0, 0, 0, 0);

                float t = _Time.y;
                float x = (uv.x - 0.5) * 2.0; // -1..1
                float y = uv.y;               // 0 bottom (target) -> 1 top (sky)

                // Beam descends swiftly from top (1 -> 0) in the first 28% of animation
                float descendY = 1.0 - saturate(prog / 0.28);
                float revealY = smoothstep(descendY - 0.12, descendY + 0.18, y);

                // Gently widens slightly as light blooms onto the target at bottom
                float widthProfile = lerp(0.54, 0.34, y);
                float xNorm = x / max(0.1, widthProfile);

                // Soft volumetric stained-glass light rays streaming downward
                float ray1 = vnoise(float2(xNorm * 3.8 + _Seed, y * 1.4 - t * 1.6));
                float ray2 = vnoise(float2(xNorm * 7.5 - _Seed, y * 2.2 - t * 2.2));
                float rays = lerp(0.55, 1.25, ray1 * 0.65 + ray2 * 0.35);

                // Serene sunlit-gold inner core + velvety emerald outer radiance
                float goldCore = exp(-xNorm * xNorm * 4.2) * rays;
                float emeraldAura = exp(-xNorm * xNorm * 1.45) * lerp(0.65, 1.10, ray1) * 0.72;

                // Soft luminous pool right where the sunbeam touches the target (y ~ 0.14)
                float basePool = exp(-pow((y - 0.14) * 5.2, 2.0)) * exp(-x * x * 4.2) * 1.05;

                // Vertical soft fade at very top & very bottom so quad borders NEVER show
                float fadeY = smoothstep(0.0, 0.14, y) * smoothstep(1.0, 0.72, y);
                float fadeX = smoothstep(1.0, 0.72, abs(x));

                float bright = (goldCore * 0.85 + basePool * 0.90) * revealY * fadeY * fadeX * env;
                float aura   = (emeraldAura + basePool * 0.45) * revealY * fadeY * fadeX * env;
                float total  = bright + aura;
                if (total <= 0.008) return half4(0, 0, 0, 0);

                // Signature Alpha Palette: Emerald Green + Warm Sunlit Gold (ZERO purple)
                float3 colEmerald  = float3(0.10, 0.86, 0.50);
                float3 colWarmGold = float3(1.00, 0.86, 0.38);
                float3 colSunWhite = float3(1.00, 0.98, 0.90);

                float3 rgb = lerp(colEmerald, colWarmGold, saturate(bright * 1.05));
                rgb = lerp(rgb, colSunWhite, saturate((bright - 0.45) * 0.90));

                float alpha = saturate(total * 0.86 * IN.color.a);
                return fixed4(rgb * IN.color.rgb, alpha);
            }
        ENDCG
        }
    }
}
