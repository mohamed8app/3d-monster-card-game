// Real-Time GPU Crystalline Armor-Shatter & Glowing Fracture Veins shader for #469 Arcane Apocalypse.
// Renders a razor diagonal energy slash followed by branching frost-blue crystal fracture cracks
// spreading across the struck enemy monster (communicating -50% DEF melt) — ZERO purple/violet!
Shader "UI/ArcaneShatterCracks"
{
    Properties
    {
        [PerRendererData] _MainTex ("Sprite Texture", 2D) = "white" {}
        _Color ("Tint", Color) = (1, 1, 1, 1)
        _Progress ("Shatter Progress (0..1)", Range(0, 1)) = 0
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
                float2 p = (IN.texcoord - 0.5) * 2.0; // -1..1
                float r = length(p);
                if (r >= 0.99) return half4(0, 0, 0, 0);

                float prog = saturate(_Progress);
                float env = smoothstep(0.0, 0.10, prog) * (1.0 - smoothstep(0.56, 1.0, prog));
                if (env <= 0.004) return half4(0, 0, 0, 0);

                // 1. Sharp diagonal arcane rend slash flashing across the monster in the first 35%
                float slashEnv = smoothstep(0.0, 0.08, prog) * (1.0 - smoothstep(0.18, 0.42, prog));
                float dSlash = abs(p.x * 0.72 + p.y * 0.68);
                float slashLen = smoothstep(0.95, 0.45, abs(p.x * 0.68 - p.y * 0.72));
                float slashLine = (exp(-(dSlash * dSlash) / 0.0012) * 1.45 + exp(-(dSlash * dSlash) / 0.018) * 0.45) * slashLen * slashEnv;

                // 2. Branching crystalline fracture veins radiating outward from center (armor breaking!)
                float spread = lerp(0.12, 0.92, pow(saturate(prog / 0.45), 0.75));
                float ang = atan2(p.y, p.x);
                float angWarp = (vnoise(p * 4.5 + _Seed) - 0.5) * 0.55 + (vnoise(p * 11.0 + _Seed * 2.1) - 0.5) * 0.22;
                float spokes = abs(sin((ang + angWarp) * 3.5 + _Seed));
                float mainCracks = exp(-(spokes * spokes) / (0.0035 + r * 0.006)) * step(r, spread) * smoothstep(spread, spread - 0.16, r);

                // Secondary fine cross-fractures
                float crossNoise = abs(vnoise(p * 8.0 + float2(_Seed, _Seed * 1.3)) * 2.0 - 1.0);
                float subCracks = exp(-(crossNoise * crossNoise) / 0.0025) * exp(-r * r * 3.4) * smoothstep(0.08, 0.25, prog) * 0.70;

                // Soft chilled shatter core glow
                float shatterCore = exp(-r * r * 7.5) * 0.55 * (1.0 - prog * 0.5);

                float radFade = smoothstep(0.99, 0.70, r);
                float bright = (slashLine + mainCracks * 1.15 + subCracks * 0.85) * radFade * env;
                float aura   = (shatterCore + mainCracks * 0.35 + slashLine * 0.35) * radFade * env;
                float total  = bright + aura;
                if (total <= 0.008) return half4(0, 0, 0, 0);

                // Pure Electric Sky-Blue + Frost Silver (ZERO purple/violet)
                float3 colSkyBlue = float3(0.18, 0.82, 1.00);
                float3 colFrost   = float3(0.95, 0.99, 1.00);

                float3 rgb = lerp(colSkyBlue, colFrost, saturate(bright * 0.80));
                float alpha = saturate(total * 0.95 * IN.color.a);
                return fixed4(rgb * IN.color.rgb, alpha);
            }
        ENDCG
        }
    }
}
