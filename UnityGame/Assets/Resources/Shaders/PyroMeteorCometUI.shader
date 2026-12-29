// Clean, Luminous Additive GPU Falling Solar-Meteor Comet shader (ZERO static clipart, ZERO black soot).
// Distinct from SingleFireball: features a blazing incandescent solar-gold comet core, a crisp
// parabolic fiery bow-shock arc ahead of impact, and streaming multi-ribbon plasma wake behind.
Shader "UI/PyroMeteorComet"
{
    Properties
    {
        [PerRendererData] _MainTex ("Sprite Texture", 2D) = "white" {}
        _Color ("Tint", Color) = (1, 1, 1, 1)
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
                float a = 0.55;
                v += a * vnoise(p); p = p * 2.08 + float2(7.3, 13.1); a *= 0.5;
                v += a * vnoise(p); p = p * 2.05 + float2(19.7, 5.9); a *= 0.5;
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
                float t = _Time.y * 9.0;

                // Blazing comet nucleus at (0.80, 0.50), streaming fiery plasma wake toward x = 0.02
                float2 headCenter = float2(0.80, 0.50);
                float2 dHead = (uv - headCenter) * float2(2.3, 2.7);
                float headDist = length(dHead);

                float along = saturate((headCenter.x - uv.x) / 0.76);
                float dy = abs(uv.y - 0.50);

                // Turbulent multi-ribbon atmospheric re-entry wake
                float2 pNoise = float2(uv.x * 6.2 - t, (uv.y - 0.5) * 8.0 + _Seed);
                float n1 = fbm3(pNoise);
                float n2 = fbm3(pNoise * 1.8 + float2(n1 * 1.4 - t * 0.5, _Seed * 0.7));

                // 1) Blazing solar-white nucleus + intense golden halo
                float core = exp(-headDist * headDist * 5.2);
                float halo = exp(-headDist * headDist * 1.55) * 0.78;

                // 2) Crisp fiery atmospheric bow-shock cone wrapping the comet nose
                float shockX = headCenter.x + 0.08 - dy * dy * 1.55;
                float shockArc = exp(-pow((uv.x - shockX) / 0.042, 2.0))
                               * smoothstep(0.42, 0.04, dy)
                               * step(0.48, uv.x)
                               * (0.65 + 0.55 * n2);

                // 3) Swept twin-edge plasma tail behind the comet
                float tailW = lerp(0.24, 0.03, pow(along, 0.72));
                float dyW = dy + (n1 - 0.5) * 0.11 * (0.25 + along);
                float tailBody = step(uv.x, headCenter.x + 0.03)
                               * (1.0 - smoothstep(tailW * 0.12, tailW * 1.38, dyW))
                               * pow(1.0 - along, 1.05)
                               * lerp(0.45, 1.25, n2);

                float intensity = saturate(core * 1.45 + halo + shockArc * 0.95 + tailBody * 0.95);
                float2 edge = smoothstep(0.0, 0.06, uv) * smoothstep(0.0, 0.06, 1.0 - uv);
                intensity *= edge.x * edge.y;
                if (intensity <= 0.008) return half4(0, 0, 0, 0);

                // Hotter solar-cataclysm palette: fiery crimson-orange outer -> vivid gold -> incandescent white-hot core
                float3 colAmber  = float3(0.96, 0.26, 0.02);
                float3 colOrange = float3(1.00, 0.56, 0.08);
                float3 colGold   = float3(1.00, 0.90, 0.42);
                float3 colWhite  = float3(1.00, 0.99, 0.90);

                float h = saturate(intensity * 0.92 + core * 0.40 + shockArc * 0.22);
                float3 rgb = lerp(colAmber, colOrange, smoothstep(0.12, 0.44, h));
                rgb = lerp(rgb, colGold, smoothstep(0.42, 0.74, h));
                rgb = lerp(rgb, colWhite, smoothstep(0.74, 0.98, h));

                float alpha = saturate(intensity * 0.96 * IN.color.a);
                return fixed4(rgb * IN.color.rgb, alpha);
            }
        ENDCG
        }
    }
}
