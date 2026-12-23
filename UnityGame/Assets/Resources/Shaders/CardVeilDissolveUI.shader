// Organic edge-inward Veil Mist & Ash Dissolve shader for Monster Death VFX (#57).
// Erodes the dying card from all 4 outer edges inward into dark charred ash with a delicate pale-silver/veil glow rim.
Shader "UI/CardVeilDissolve"
{
    Properties
    {
        [PerRendererData] _MainTex ("Sprite Texture", 2D) = "white" {}
        _Color ("Tint", Color) = (1,1,1,1)

        _Dissolve ("Dissolve", Range(0, 1)) = 0
        _EdgeColor ("Veil Rim Color", Color) = (0.86, 0.90, 0.96, 1)
        _AshColor ("Ash Color", Color) = (0.10, 0.11, 0.15, 1)
        _Seed ("Seed", Float) = 0

        _StencilComp ("Stencil Comparison", Float) = 8
        _Stencil ("Stencil ID", Float) = 0
        _StencilOp ("Stencil Operation", Float) = 0
        _StencilWriteMask ("Stencil Write Mask", Float) = 255
        _StencilReadMask ("Stencil Read Mask", Float) = 255

        _ColorMask ("Color Mask", Float) = 15
        [Toggle(UNITY_UI_ALPHACLIP)] _UseUIAlphaClip ("Use Alpha Clip", Float) = 0
    }

    SubShader
    {
        Tags
        {
            "Queue"="Transparent"
            "IgnoreProjector"="True"
            "RenderType"="Transparent"
            "PreviewType"="Plane"
            "CanUseSpriteAtlas"="True"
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
        Blend SrcAlpha OneMinusSrcAlpha
        ColorMask [_ColorMask]

        Pass
        {
            Name "Default"
        CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma target 2.0

            #include "UnityCG.cginc"
            #include "UnityUI.cginc"

            #pragma multi_compile_local _ UNITY_UI_CLIP_RECT
            #pragma multi_compile_local _ UNITY_UI_ALPHACLIP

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
                float4 worldPosition : TEXCOORD1;
                UNITY_VERTEX_OUTPUT_STEREO
            };

            sampler2D _MainTex;
            fixed4 _Color;
            fixed4 _TextureSampleAdd;
            float4 _ClipRect;
            float4 _MainTex_ST;

            float _Dissolve;
            fixed4 _EdgeColor;
            fixed4 _AshColor;
            float _Seed;

            float hash21(float2 p)
            {
                p = frac(p * float2(123.34, 456.21));
                p += dot(p, p + 45.32);
                return frac(p.x * p.y);
            }

            float vnoise(float2 p)
            {
                float2 i = floor(p);
                float2 f = frac(p);
                f = f * f * (3.0 - 2.0 * f);
                float a = hash21(i);
                float b = hash21(i + float2(1.0, 0.0));
                float c = hash21(i + float2(0.0, 1.0));
                float d = hash21(i + float2(1.0, 1.0));
                return lerp(lerp(a, b, f.x), lerp(c, d, f.x), f.y);
            }

            float fbm2(float2 p)
            {
                float v = 0.0;
                v += 0.65 * vnoise(p);
                v += 0.35 * vnoise(p * 2.13 + float2(11.7, 5.3));
                return v;
            }

            v2f vert(appdata_t v)
            {
                v2f OUT;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(OUT);
                OUT.worldPosition = v.vertex;
                OUT.vertex = UnityObjectToClipPos(OUT.worldPosition);
                OUT.texcoord = TRANSFORM_TEX(v.texcoord, _MainTex);
                OUT.color = v.color * _Color;
                return OUT;
            }

            fixed4 frag(v2f IN) : SV_Target
            {
                half4 col = (tex2D(_MainTex, IN.texcoord) + _TextureSampleAdd) * IN.color;

                // Edge-inward distance (0 at all 4 card borders, 1 at center) + subtle bottom-to-top pull
                float2 uv = saturate(IN.texcoord);
                float edgeDist = min(min(uv.x, 1.0 - uv.x), min(uv.y, 1.0 - uv.y)) * 2.0;

                // Upward-curling smoky organic noise so erosion licks upward like rising veil mist
                float2 noiseUv = uv * float2(4.6, 5.8) + float2(_Seed, -_Dissolve * 2.2);
                float n = fbm2(noiseUv);
                float nFine = vnoise(uv * float2(11.0, 14.0) + float2(_Seed * 1.7, -_Dissolve * 3.4));
                float smokeNoise = n * 0.72 + nFine * 0.28;

                // Strong edge-inward creep (all 4 borders erode first) with organic smoky tendrils
                float mask = edgeDist * 0.56 + smokeNoise * 0.44;
                float threshold = _Dissolve * 1.24 - 0.10;
                float diff = mask - threshold;

                // Soft smoky feathered dissolution edge
                float alphaMask = smoothstep(-0.055, 0.030, diff);

                // Desaturate & cool-darken the card toward charcoal-ash as the Veil claims it
                float luma = dot(col.rgb, float3(0.299, 0.587, 0.114));
                col.rgb = lerp(col.rgb, float3(luma * 0.82, luma * 0.85, luma * 0.96), saturate(_Dissolve * 0.88));

                // Wide dark charred-ash band creeping inward ahead of the disappearing edge
                float ashBand = 1.0 - smoothstep(0.0, 0.24, diff);
                col.rgb = lerp(col.rgb, _AshColor.rgb, saturate(ashBand * 0.92 * saturate(_Dissolve * 3.5)));

                // Vivid luminous pale-gold / silver-white glowing ash rim along the eroding frontier
                float rimGlow = smoothstep(0.085, 0.0, abs(diff - 0.015)) * saturate(_Dissolve * 5.0) * (1.0 - smoothstep(0.86, 1.0, _Dissolve));
                col.rgb += _EdgeColor.rgb * (rimGlow * 2.15);

                col.a *= alphaMask;

                #ifdef UNITY_UI_CLIP_RECT
                col.a *= UnityGet2DClipping(IN.worldPosition.xy, _ClipRect);
                #endif

                #ifdef UNITY_UI_ALPHACLIP
                clip (col.a - 0.001);
                #endif

                return col;
            }
        ENDCG
        }
    }
}
