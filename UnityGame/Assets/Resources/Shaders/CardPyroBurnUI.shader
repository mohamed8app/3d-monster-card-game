// Unified Screen-UV Bottom-to-Top Jagged Ember Incineration shader for Pyro Spell Card Activation.
// Projects vertices through clip-space normalized screen UV (0..1, bottom=0, top=1) matching
// RectTransformUtility.WorldToScreenPoint / Screen.size so frame + inner art + backdrop burn along
// the EXACT same pixel-locked jagged fire front with ZERO gap across all Canvas modes & GPUs.
Shader "UI/CardPyroBurn"
{
    Properties
    {
        [PerRendererData] _MainTex ("Sprite Texture", 2D) = "white" {}
        _Color ("Tint", Color) = (1,1,1,1)

        _BurnProgress ("Burn Progress", Range(0, 1)) = 0
        _RuneFlare ("Rune Ignition Flare", Range(0, 1)) = 0
        _Seed ("Seed", Float) = 0
        _CardScreenUV ("Card Screen UV Bounds (minX, minY, maxX, maxY)", Vector) = (0, 0, 1, 1)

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
                float4 vertex        : SV_POSITION;
                fixed4 color         : COLOR;
                float2 texcoord      : TEXCOORD0;
                float4 localPosition : TEXCOORD1;
                float4 clipPos       : TEXCOORD2;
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
            float4 _CardScreenUV;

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
                OUT.localPosition = v.vertex;
                OUT.vertex = UnityObjectToClipPos(v.vertex);
                OUT.clipPos = OUT.vertex;
                OUT.texcoord = TRANSFORM_TEX(v.texcoord, _MainTex);
                OUT.color = v.color * _Color;
                return OUT;
            }

            fixed4 frag(v2f IN) : SV_Target
            {
                float2 uv = IN.texcoord;
                half4 col = (tex2D(_MainTex, uv) + _TextureSampleAdd) * IN.color;

                #ifdef UNITY_UI_CLIP_RECT
                col.a *= UnityGet2DClipping(IN.localPosition.xy, _ClipRect);
                #endif

                if (col.a <= 0.002)
                {
                    #ifdef UNITY_UI_ALPHACLIP
                    clip(-1);
                    #endif
                    return half4(0, 0, 0, 0);
                }

                // Normalized screen UV (0..1, bottom=0, top=1) -> unified card-space UV (0..1)
                float2 ndc = IN.clipPos.xy / max(0.0001, IN.clipPos.w);
                float2 screenUV = float2(
                    ndc.x * 0.5 + 0.5,
                    (ndc.y * _ProjectionParams.x) * 0.5 + 0.5
                );
                float cardW = max(0.0001, _CardScreenUV.z - _CardScreenUV.x);
                float cardH = max(0.0001, _CardScreenUV.w - _CardScreenUV.y);
                float2 cardUV = float2(
                    saturate((screenUV.x - _CardScreenUV.x) / cardW),
                    saturate((screenUV.y - _CardScreenUV.y) / cardH)
                );

                // 1. Brief initial molten-gold Rune Ignition Flare on bright sigil/ink pixels
                if (_RuneFlare > 0.001)
                {
                    float lum = dot(col.rgb, float3(0.299, 0.587, 0.114));
                    float runeMask = smoothstep(0.28, 0.72, lum);
                    col.rgb += float3(1.0, 0.74, 0.24) * runeMask * (_RuneFlare * 0.72);
                    float edgeDist = min(min(cardUV.x, 1.0 - cardUV.x), min(cardUV.y, 1.0 - cardUV.y));
                    float borderGlow = (1.0 - smoothstep(0.0, 0.08, edgeDist)) * _RuneFlare * 0.48;
                    col.rgb += float3(1.0, 0.44, 0.08) * borderGlow;
                }

                // 2. Unified Bottom-to-Top jagged parchment ember incineration (pixel-locked, zero gap)
                if (_BurnProgress > 0.001)
                {
                    float timeScroll = _Time.y * 2.4;
                    float nLarge = fbm4(cardUV * float2(4.6, 5.4) + float2(_Seed, -timeScroll * 0.18));
                    float nMid   = fbm4(cardUV * float2(11.0, 14.0) + float2(_Seed * 1.7, -timeScroll * 0.55));
                    float nFine  = vnoise(cardUV * float2(28.0, 32.0) + float2(_Seed * 2.9, -timeScroll * 1.1));

                    // Organic jagged paper-burn contour slightly faster in center & corners
                    float arch = (1.0 - abs(cardUV.x - 0.5) * 2.0) * 0.045;
                    float burnField = cardUV.y - arch + (nLarge - 0.5) * 0.20 + (nMid - 0.5) * 0.075;

                    float cutoff = lerp(-0.16, 1.22, _BurnProgress);
                    float d = burnField - cutoff;

                    // Razor-crisp ragged burn cutout (zero blurry smudge)
                    float alphaMask = smoothstep(0.0, 0.010, d);
                    col.a *= alphaMask;

                    if (col.a > 0.002 && d < 0.22)
                    {
                        // Outer warm scorched parchment singe (0.11..0.22)
                        float singeBand = 1.0 - smoothstep(0.09, 0.21, d);
                        col.rgb = lerp(col.rgb, col.rgb * float3(0.42, 0.22, 0.14), singeBand * 0.65);

                        // Deep charred black-brown burnt paper band (0.045..0.14)
                        float charBand = 1.0 - smoothstep(0.042, 0.135, d);
                        float3 charredPaper = float3(0.07, 0.028, 0.020);
                        col.rgb = lerp(col.rgb, charredPaper, charBand * 0.94);

                        // Glowing crimson charcoal ember veins cracking inside the burnt paper (0.02..0.10)
                        float emberZone = (1.0 - smoothstep(0.022, 0.105, d)) * smoothstep(0.006, 0.022, d);
                        float emberVeins = smoothstep(0.36, 0.78, nFine * 0.65 + nMid * 0.35);
                        col.rgb += float3(1.0, 0.22, 0.03) * emberZone * (0.45 + 1.15 * emberVeins);

                        // Active white-gold -> molten orange licking flame rim right on the burning edge (0.00..0.042)
                        float flameRim = 1.0 - smoothstep(0.0, 0.042 + nMid * 0.014, d);
                        float whiteCore = 1.0 - smoothstep(0.0, 0.016, d);
                        float3 fireCol = lerp(float3(1.0, 0.42, 0.05), float3(1.0, 0.95, 0.70), whiteCore);
                        col.rgb = lerp(col.rgb, fireCol, saturate(flameRim * 1.2));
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
