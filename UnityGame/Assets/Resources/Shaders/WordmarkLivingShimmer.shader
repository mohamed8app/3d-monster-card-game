// Living metallic sweep & flowing veil-color shimmer shader for the "DECK OF VEILS" wordmark.
// Clips strictly to the wordmark's own alpha channel — zero rectangular halo, 100% mobile-safe (#pragma target 2.0).
Shader "UI/WordmarkLivingShimmer"
{
    Properties
    {
        [PerRendererData] _MainTex ("Wordmark Texture", 2D) = "white" {}
        _Color ("Tint", Color) = (1,1,1,1)
        _AnimTime ("Unscaled Time", Float) = 0
        _SweepIntensity ("Metallic Sweep Intensity", Range(0, 2)) = 1.05
        _ColorFlowIntensity ("Veil Color Flow Intensity", Range(0, 1)) = 0.34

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
            float _AnimTime;
            float _SweepIntensity;
            float _ColorFlowIntensity;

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
                half4 tex = (tex2D(_MainTex, IN.texcoord) + _TextureSampleAdd) * IN.color;
                half a = tex.a;

                #ifdef UNITY_UI_CLIP_RECT
                a *= UnityGet2DClipping(IN.worldPosition.xy, _ClipRect);
                #endif

                #ifdef UNITY_UI_ALPHACLIP
                clip (a - 0.001);
                #endif

                float2 uv = IN.texcoord;
                float t = _AnimTime;

                // Measure carved gold bevel brightness so specular light hugs metallic ridges naturally
                half lum = dot(tex.rgb, half3(0.299, 0.587, 0.114));
                half bevelMask = smoothstep(0.16, 0.72, lum);

                // 1. Flowing Veil Color Shimmer (Solar Gold <-> Moonlit Sapphire-Cyan <-> Warm Amber)
                float flowWave1 = 0.5 + 0.5 * sin(uv.x * 5.6 - t * 1.15 + uv.y * 1.6);
                float flowWave2 = 0.5 + 0.5 * sin(uv.x * 3.4 + t * 0.78 - uv.y * 2.0);
                half3 cyanVeil  = half3(0.38, 0.86, 1.00);
                half3 solarGold = half3(1.00, 0.88, 0.42);
                half3 warmAmber = half3(1.00, 0.56, 0.24);
                half3 veilTint  = lerp(lerp(solarGold, cyanVeil, flowWave1 * 0.65), warmAmber, flowWave2 * 0.35);

                // Apply delicate flowing chromatic sheen along the sculpted gold ridges
                half3 col = tex.rgb + veilTint * (bevelMask * _ColorFlowIntensity * (0.35 + 0.65 * flowWave1));

                // 2. Periodic Diagonal Metallic Light Sweep across the carved letters (every 4.2s)
                float cycle = frac(t / 4.2);
                // Active sweep during first 34% of cycle (~1.4s sweep, ~2.8s calm royal rest)
                float sweepNorm = saturate(cycle / 0.34);
                float sweepPos = lerp(-0.30, 1.35, sweepNorm);
                float diagCoord = uv.x - uv.y * 0.22;
                float dist = abs(diagCoord - sweepPos);

                // Broad warm golden sheen + razor-sharp white-gold specular core
                float broadBand = exp(-dist * dist * 52.0);
                float sharpCore = exp(-dist * dist * 340.0);
                float activeEnv = step(cycle, 0.345) * sin(sweepNorm * 3.14159265);

                half3 sweepCol = half3(1.00, 0.90, 0.58) * broadBand * 0.58
                               + half3(1.00, 0.99, 0.92) * sharpCore * 0.95;
                col += sweepCol * ((0.42 + 0.78 * bevelMask) * _SweepIntensity * activeEnv);

                // 3. Gentle royal breathing luminescence
                float breath = 0.96 + 0.06 * sin(t * 1.85);
                col *= breath;

                return fixed4(col, a);
            }
        ENDCG
        }
    }
}
