// Bottom-to-Top Jagged Ember Incineration shader for Pyro Spell Card Activation (Concept 1).
// Physically scorches & burns the dark parchment from bottom to top with incandescent molten gold-orange
// flame seam, glowing red charcoal border, and brief initial rune ignition flare (zero purple, zero flat crop).
Shader "UI/CardPyroBurn"
{
    Properties
    {
        [PerRendererData] _MainTex ("Sprite Texture", 2D) = "white" {}
        _Color ("Tint", Color) = (1,1,1,1)

        _BurnProgress ("Burn Progress", Range(0, 1)) = 0
        _RuneFlare ("Rune Ignition Flare", Range(0, 1)) = 0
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
            #pragma target 3.0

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

            float _BurnProgress;
            float _RuneFlare;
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
                float a = hash21(i);
                float b = hash21(i + float2(1.0, 0.0));
                float c = hash21(i + float2(0.0, 1.0));
                float d = hash21(i + float2(1.0, 1.0));
                return lerp(lerp(a, b, f.x), lerp(c, d, f.x), f.y);
            }

            float fbm4(float2 p)
            {
                float v = 0.0;
                float amp = 0.50;
                v += amp * vnoise(p); p = p * 2.07 + float2(7.3, 13.1); amp *= 0.5;
                v += amp * vnoise(p); p = p * 2.09 + float2(19.7, 5.9); amp *= 0.5;
                v += amp * vnoise(p); p = p * 2.05 + float2(3.1, 27.4); amp *= 0.5;
                v += amp * vnoise(p);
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
                float2 uv = IN.texcoord;
                half4 col = (tex2D(_MainTex, uv) + _TextureSampleAdd) * IN.color;

                #ifdef UNITY_UI_CLIP_RECT
                col.a *= UnityGet2DClipping(IN.worldPosition.xy, _ClipRect);
                #endif

                if (col.a <= 0.002)
                {
                    #ifdef UNITY_UI_ALPHACLIP
                    clip(-1);
                    #endif
                    return half4(0, 0, 0, 0);
                }

                // 1. Brief initial molten-gold Rune Ignition Flare on bright ink/sigil pixels
                if (_RuneFlare > 0.001)
                {
                    float lum = dot(col.rgb, float3(0.299, 0.587, 0.114));
                    float runeMask = smoothstep(0.28, 0.72, lum);
                    float3 moltenGold = float3(1.0, 0.74, 0.24);
                    col.rgb += moltenGold * runeMask * (_RuneFlare * 0.78);
                    // Subtle warm edge illumination on border
                    float edgeDist = min(min(uv.x, 1.0 - uv.x), min(uv.y, 1.0 - uv.y));
                    float borderGlow = (1.0 - smoothstep(0.0, 0.09, edgeDist)) * _RuneFlare * 0.55;
                    col.rgb += float3(1.0, 0.45, 0.10) * borderGlow;
                }

                // 2. Bottom-to-Top jagged parchment ember incineration
                if (_BurnProgress > 0.001)
                {
                    float nLarge = fbm4(uv * float2(4.4, 5.2) + float2(_Seed, -_BurnProgress * 1.1));
                    float nFine  = vnoise(uv * float2(24.0, 28.0) + float2(_Seed * 2.3, -_BurnProgress * 5.2));
                    // Slight center-faster arc so flames lick upward organically
                    float centerBoost = (1.0 - abs(uv.x - 0.5) * 2.0) * 0.055;
                    float burnField = uv.y - centerBoost + (nLarge - 0.5) * 0.22 + (nFine - 0.5) * 0.055;

                    float cutoff = lerp(-0.18, 1.24, _BurnProgress);
                    float d = burnField - cutoff;

                    // Crisp ragged cutout below the flame front
                    float alphaMask = smoothstep(0.0, 0.014, d);
                    col.a *= alphaMask;

                    if (col.a > 0.002 && d < 0.19)
                    {
                        // Scorched dark charcoal band ahead of the fire seam
                        float charBand = 1.0 - smoothstep(0.045, 0.155, d);
                        float3 scorchedChar = float3(0.09, 0.035, 0.025);
                        col.rgb = lerp(col.rgb, scorchedChar, charBand * 0.88);

                        // Glowing crimson charcoal crackle
                        float redGlow = (1.0 - smoothstep(0.022, 0.095, d)) * smoothstep(0.004, 0.022, d);
                        float crackle = smoothstep(0.32, 0.78, nFine);
                        col.rgb += float3(0.95, 0.18, 0.03) * redGlow * (0.65 + 0.75 * crackle);

                        // Blinding white-gold -> molten orange razor flame rim right on the burning edge
                        float hotRim = 1.0 - smoothstep(0.0, 0.038, d);
                        float coreWhite = 1.0 - smoothstep(0.0, 0.015, d);
                        float3 fireCol = lerp(float3(1.0, 0.42, 0.06), float3(1.0, 0.94, 0.68), coreWhite);
                        col.rgb = lerp(col.rgb, fireCol, saturate(hotRim * 1.15));
                    }
                }

                #ifdef UNITY_UI_ALPHACLIP
                clip(col.a - 0.001);
                #endif

                return col;
            }
        ENDCG
        }
    }
}
