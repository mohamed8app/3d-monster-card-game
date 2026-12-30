// Real-Time GPU Luminous Emerald-Gold Sanctuary Dome & Sacred Lotus Halo shader for Alpha Spells.
// Renders a serene, translucent protective golden-emerald dome with soft swirling botanical
// light wisps and sunlit crescent highlight (ZERO hard geometry, ZERO purple/violet!).
Shader "UI/AlphaSanctuaryDome"
{
    Properties
    {
        [PerRendererData] _MainTex ("Sprite Texture", 2D) = "white" {}
        _Color ("Tint", Color) = (1, 1, 1, 1)
        _Progress ("Dome Progress (0..1)", Range(0, 1)) = 0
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
                float env = smoothstep(0.0, 0.16, prog) * (1.0 - smoothstep(0.62, 1.0, prog));
                if (env <= 0.004) return half4(0, 0, 0, 0);

                float t = _Time.y;
                float ang = atan2(p.y, p.x);
                float domeR = lerp(0.45, 0.84, 1.0 - pow(1.0 - prog, 2.2));

                // 1. Crisp sunlit-gold sanctuary dome rim + gentle inner emerald glass sheen
                float dRim = abs(r - domeR);
                float rimLine = exp(-(dRim * dRim) / 0.00075) * 1.25;
                float rimGlow = exp(-(dRim * dRim) / 0.012) * 0.48;
                float inside = 1.0 - smoothstep(domeR - 0.06, domeR + 0.02, r);

                // 2. Delicate rising botanical shimmer + subtle sunlit-gold top crescent highlight
                float wisp = vnoise(float2(p.x * 4.5 + _Seed, p.y * 4.5 - t * 2.2));
                float lotusPetals = pow(max(0.0, cos(ang * 3.0 + prog * 1.4 + _Seed)), 4.0) * exp(-pow((r - domeR * 0.72) * 6.5, 2.0)) * 0.65;
                float topCrescent = smoothstep(-0.1, 0.85, p.y / max(0.05, r)) * rimLine * 0.85;

                float glassFill = inside * (0.18 + 0.24 * wisp) * smoothstep(0.0, domeR, r);
                float radFade = smoothstep(0.99, 0.74, r);

                float bright = (rimLine + topCrescent + lotusPetals) * radFade * env;
                float aura   = (rimGlow + glassFill) * radFade * env;
                float total  = bright + aura;
                if (total <= 0.008) return half4(0, 0, 0, 0);

                // Signature Alpha Palette: Emerald Green + Warm Sunlit Gold (ZERO purple)
                float3 colEmerald  = float3(0.10, 0.86, 0.50);
                float3 colWarmGold = float3(1.00, 0.86, 0.38);
                float3 colSunWhite = float3(1.00, 0.98, 0.88);

                float3 rgb = lerp(colEmerald, colWarmGold, saturate(bright * 0.85 + topCrescent * 0.4));
                rgb = lerp(rgb, colSunWhite, saturate((bright - 0.55) * 0.85));

                float alpha = saturate(total * 0.90 * IN.color.a);
                return fixed4(rgb * IN.color.rgb, alpha);
            }
        ENDCG
        }
    }
}
