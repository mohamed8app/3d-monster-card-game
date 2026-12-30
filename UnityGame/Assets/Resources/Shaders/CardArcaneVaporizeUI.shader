// Organic Silky Aether-Mist Vaporization shader for Arcane Spell Card Activation.
// Dissolves the card smoothly with billowing fBm celestial mist, soft frost-silver starlight
// sheen, and feathered electric sky-blue luminescence (ZERO harsh math edges, ZERO purple!).
Shader "UI/CardArcaneVaporize"
{
    Properties
    {
        [PerRendererData] _MainTex ("Sprite Texture", 2D) = "white" {}
        _Color ("Tint", Color) = (1,1,1,1)

        _VaporProgress ("Vaporize Progress", Range(0, 1)) = 0
        _RuneFlare ("Arcane Aura Ignition", Range(0, 1)) = 0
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

            float _VaporProgress;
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
                v += amp * vnoise(p); p = p * 2.03 + float2(7.3, 13.1); amp *= 0.5;
                v += amp * vnoise(p); p = p * 2.05 + float2(19.7, 5.9); amp *= 0.5;
                v += amp * vnoise(p); p = p * 2.02 + float2(3.1, 27.4); amp *= 0.5;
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

                // Soft Luminous Electric Sky-Blue + Silky Frost Silver (ZERO purple/violet)
                float3 colDeepSky = float3(0.08, 0.44, 0.88);
                float3 colSkyBlue = float3(0.28, 0.84, 1.00);
                float3 colSilver  = float3(0.92, 0.98, 1.00);

                float2 centered = (cardUV - 0.5) * float2(1.0, 1.32);
                float rad = length(centered);

                // 1. Soft Ethereal Mist Sheen on ignition (gentle luminance bloom, zero hard border)
                if (_RuneFlare > 0.001)
                {
                    float lum = dot(col.rgb, float3(0.299, 0.587, 0.114));
                    float inkGlow = smoothstep(0.26, 0.80, lum);
                    float softAura = exp(-rad * rad * 2.4);
                    col.rgb += colSkyBlue * (inkGlow * 0.42 + softAura * 0.30) * _RuneFlare;
                    col.rgb += colSilver * inkGlow * softAura * _RuneFlare * 0.35;
                }

                // 2. Silky Domain-Warped Aether Mist Sublimation (soft feathered vapor, zero sharp polygons)
                if (_VaporProgress > 0.001)
                {
                    float t = _Time.y * 1.65;
                    float2 warp = float2(
                        fbm4(cardUV * 3.2 + float2(_Seed, -t * 0.35)),
                        fbm4(cardUV * 3.2 + float2(_Seed + 5.7, t * 0.28))
                    ) - 0.5;
                    float mist = fbm4(cardUV * float2(3.8, 4.6) + warp * 0.85 + float2(_Seed * 1.3, -t * 0.5));
                    float wisps = fbm4(cardUV * float2(8.5, 10.0) + warp * 1.2 - float2(0.0, t * 0.9));

                    // Organic soft-billowing radial sublimation field
                    float vaporField = rad * 0.82 + (mist - 0.5) * 0.52 + (wisps - 0.5) * 0.14;
                    float cutoff = lerp(-0.22, 0.92, _VaporProgress);
                    float d = vaporField - cutoff;

                    // Soft feathered vapor transition (silky mist fade, not a harsh cut!)
                    float alphaMask = smoothstep(-0.04, 0.11, d);
                    col.a *= alphaMask;

                    if (col.a > 0.002 && d < 0.36)
                    {
                        // Cool velvety celestial wash ahead of the vapor wave
                        float wash = 1.0 - smoothstep(0.08, 0.35, d);
                        col.rgb = lerp(col.rgb, col.rgb * float3(0.84, 0.96, 1.12) + colDeepSky * 0.18, wash * 0.65);

                        // Soft glowing mist rim turning the parchment smoothly into starlight
                        float mistRim = 1.0 - smoothstep(-0.02, 0.16 + wisps * 0.05, d);
                        float silverCore = 1.0 - smoothstep(-0.02, 0.065, d);
                        float3 rimCol = lerp(colSkyBlue, colSilver, silverCore * (0.65 + 0.35 * wisps));
                        col.rgb = lerp(col.rgb, rimCol, saturate(mistRim * 1.05));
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
