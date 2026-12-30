// Pure Tintable Luminous Botanical Light Petal shader for Alpha Healing & Sanctuary VFX.
// Renders a soft, graceful leaf/petal of warm sunlit gold or emerald light using IN.color directly
// (ZERO blue tint bleed, ZERO purple/violet, ZERO hard edges!).
Shader "UI/AlphaLightPetal"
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
                float2 p = (IN.texcoord - 0.5) * 2.0;
                float r2 = dot(p, p);
                if (r2 >= 0.98) return half4(0, 0, 0, 0);

                // Graceful curved botanical light-petal / teardrop silhouette
                float petalW = lerp(0.46, 0.14, saturate(p.y * 0.5 + 0.5));
                float dPetal = length(float2(p.x / max(0.08, petalW), p.y * 1.15));
                float body = 1.0 - smoothstep(0.42, 0.88, dPetal);
                float core = exp(-r2 * 7.5);
                float halo = exp(-r2 * 3.0) * 0.42;

                float shimmer = 0.78 + 0.25 * sin(_Time.y * 9.5 + _Seed * 17.3);
                float total = (body * 0.85 + core * 0.90 + halo) * shimmer * smoothstep(1.0, 0.60, sqrt(r2));
                if (total <= 0.008) return half4(0, 0, 0, 0);

                // Pure tintable emerald/gold body with warm sunlit-white core
                float3 sunWhite = float3(1.00, 0.98, 0.88);
                float3 rgb = lerp(IN.color.rgb, sunWhite, saturate(core * 0.65));
                float alpha = saturate(total * 0.90 * IN.color.a);
                return fixed4(rgb, alpha);
            }
        ENDCG
        }
    }
}
