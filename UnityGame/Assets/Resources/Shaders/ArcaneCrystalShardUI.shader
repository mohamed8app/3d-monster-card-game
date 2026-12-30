// Crisp Prismatic Diamond / Frost-Crystal Shard shader for Arcane Draw/Tutor Snowfall VFX.
// Renders a faceted sparkling sky-blue & frost-silver light crystal with twinkling starlight
// glint (ZERO square edges, ZERO thick fog, ZERO purple/violet!).
Shader "UI/ArcaneCrystalShard"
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
                float2 p = (IN.texcoord - 0.5) * 2.0; // -1..1
                float r2 = dot(p, p);
                if (r2 >= 0.98) return half4(0, 0, 0, 0);
                float t = _Time.y;

                // Soft feathered diamond-frost crystal flake (silky & delicate, zero harsh edges)
                float diamond = abs(p.x) * 1.35 + abs(p.y) * 0.95;
                float facetCore = 1.0 - smoothstep(0.14, 0.56, diamond);
                float softCore  = exp(-r2 * 8.5);

                // Gentle twinkling starlight shimmer + velvety outer mist halo
                float twinkle = 0.68 + 0.36 * sin(t * 11.0 + _Seed * 19.3);
                float crossGlint = (exp(-abs(p.x) * 11.0) * exp(-abs(p.y) * 3.0)
                                 +  exp(-abs(p.y) * 11.0) * exp(-abs(p.x) * 3.4)) * 0.55 * twinkle;
                float softHalo = exp(-r2 * 3.6) * 0.42;

                float bright = (softCore * 0.95 + crossGlint) * twinkle;
                float body   = (facetCore * 0.62 + softHalo);
                float total  = (bright + body) * smoothstep(1.0, 0.55, sqrt(r2));
                if (total <= 0.008) return half4(0, 0, 0, 0);

                // Pure Silky Frost Silver + Electric Sky-Blue (ZERO purple/violet)
                float3 colSkyBlue = float3(0.22, 0.84, 1.00);
                float3 colFrost   = float3(0.95, 0.99, 1.00);

                float3 rgb = lerp(colSkyBlue, colFrost, saturate(bright * 0.78));
                float alpha = saturate(total * 0.86 * IN.color.a);
                return fixed4(rgb * IN.color.rgb, alpha);
            }
        ENDCG
        }
    }
}
