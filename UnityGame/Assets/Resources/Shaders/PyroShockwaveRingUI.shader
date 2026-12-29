// Turbulent Fiery Shockwave Ring shader for Pyro Spell Impacts.
// Renders a fast-expanding ragged molten-gold & crimson shockwave ring with heat-distorted edges (zero flat circle).
Shader "UI/PyroShockwaveRing"
{
    Properties
    {
        [PerRendererData] _MainTex ("Sprite Texture", 2D) = "white" {}
        _Color ("Tint", Color) = (1, 0.58, 0.14, 1)
        _Progress ("Expansion Progress", Range(0, 1)) = 0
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
                    lerp(hash21(i), hash21(i + float2(1, 0)), f.x),
                    lerp(hash21(i + float2(0, 1)), hash21(i + float2(1, 1)), f.x),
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
                float2 p = IN.texcoord * 2.0 - 1.0;
                float r = length(p);
                if (r > 0.99) return half4(0, 0, 0, 0);

                float ang = atan2(p.y, p.x);
                float turb = vnoise(float2(ang * 3.5 + _Seed, _Progress * 4.5)) * 0.11
                           + vnoise(float2(ang * 9.0 - _Seed, r * 6.0)) * 0.045;

                float radius = lerp(0.08, 0.88, 1.0 - pow(1.0 - _Progress, 2.2));
                float width = lerp(0.16, 0.045, _Progress);

                float dist = abs((r + turb - 0.07) - radius);
                float ring = 1.0 - smoothstep(0.0, width, dist);
                float core = 1.0 - smoothstep(0.0, width * 0.38, dist);

                float fade = smoothstep(0.0, 0.12, _Progress) * (1.0 - smoothstep(0.35, 1.0, _Progress));
                float alpha = saturate(ring * fade * IN.color.a);

                float3 col = lerp(IN.color.rgb, float3(1.0, 0.94, 0.72), core * 0.85);
                return fixed4(col, alpha);
            }
        ENDCG
        }
    }
}
