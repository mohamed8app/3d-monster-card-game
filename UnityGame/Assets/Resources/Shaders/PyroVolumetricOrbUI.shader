// Clean, Luminous Additive Procedural GPU Firebolt shader (ZERO black soot, ZERO static clipart).
// Pure golden-white plasma core with a sleek, tapered fiery amber-orange tail.
Shader "UI/PyroVolumetricOrb"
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
                float t = _Time.y * 7.5;

                // Focused plasma head at (0.78, 0.50) + sleek tapered comet wake to x = 0.04
                float2 headCenter = float2(0.78, 0.50);
                float2 dHead = (uv - headCenter) * float2(2.1, 3.1);
                float headDist = length(dHead);

                float along = saturate((headCenter.x - uv.x) / 0.72);
                float wakeHalfW = lerp(0.18, 0.015, pow(along, 0.75));
                float dy = abs(uv.y - 0.50);

                // Subtle organic flame ripple along the tail
                float2 pNoise = float2(uv.x * 5.2 - t, (uv.y - 0.5) * 7.0 + _Seed);
                float n = fbm3(pNoise);
                float dyWarped = dy + (n - 0.5) * 0.09 * (0.35 + along * 0.85);

                float headCore = exp(-headDist * headDist * 4.2);
                float headHalo = exp(-headDist * headDist * 1.35) * 0.72;
                float wake = step(uv.x, headCenter.x + 0.04)
                           * (1.0 - smoothstep(wakeHalfW * 0.15, wakeHalfW * 1.35, dyWarped))
                           * pow(1.0 - along, 1.15)
                           * lerp(0.55, 1.15, n);

                float intensity = saturate(headCore * 1.35 + headHalo + wake * 0.92);
                float2 edge = smoothstep(0.0, 0.06, uv) * smoothstep(0.0, 0.06, 1.0 - uv);
                intensity *= edge.x * edge.y;
                if (intensity <= 0.008) return half4(0, 0, 0, 0);

                // Pure luminous firelight gradient (zero black/brown mud)
                float3 colAmber  = float3(0.95, 0.24, 0.03);
                float3 colOrange = float3(1.00, 0.58, 0.10);
                float3 colWhite  = float3(1.00, 0.96, 0.80);

                float3 rgb = lerp(colAmber, colOrange, smoothstep(0.18, 0.58, intensity));
                rgb = lerp(rgb, colWhite, smoothstep(0.58, 0.95, intensity + headCore * 0.35));

                float alpha = saturate(intensity * 0.95 * IN.color.a);
                return fixed4(rgb * IN.color.rgb, alpha);
            }
        ENDCG
        }
    }
}
