// Unified Screen-UV Rising Emerald-Gold Botanical Light Sublimation shader for Alpha Spell Card Activation.
// Dissolves the card smoothly from bottom to top into warm sunlit gold and serene emerald healing light
// (ZERO harsh fire, ZERO purple/violet, pixel-locked via _CardScreenUV).
Shader "UI/CardAlphaBloom"
{
    Properties
    {
        [PerRendererData] _MainTex ("Sprite Texture", 2D) = "white" {}
        _Color ("Tint", Color) = (1,1,1,1)

        _BloomProgress ("Bloom Progress", Range(0, 1)) = 0
        _HaloFlare ("Golden Ignition Halo", Range(0, 1)) = 0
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

            float _BloomProgress;
            float _HaloFlare;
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
                return lerp(
                    lerp(hash21(i), hash21(i + float2(1.0, 0.0)), f.x),
                    lerp(hash21(i + float2(0.0, 1.0)), hash21(i + float2(1.0, 1.0)), f.x),
                    f.y
                );
            }

            float fbm3(float2 p)
            {
                float v = 0.0;
                float a = 0.52;
                v += a * vnoise(p); p = p * 2.04 + float2(7.3, 13.1); a *= 0.5;
                v += a * vnoise(p); p = p * 2.03 + float2(19.7, 5.9); a *= 0.5;
                v += a * vnoise(p);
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

                // Signature Alpha Palette: Luminous Emerald Green + Warm Sunlit Gold (ZERO purple)
                float3 colEmerald  = float3(0.12, 0.88, 0.52);
                float3 colWarmGold = float3(1.00, 0.86, 0.40);
                float3 colSunWhite = float3(1.00, 0.98, 0.88);

                // 1. Warm Golden-Emerald Halo Ignition
                if (_HaloFlare > 0.001)
                {
                    float lum = dot(col.rgb, float3(0.299, 0.587, 0.114));
                    float inkMask = smoothstep(0.28, 0.78, lum);
                    col.rgb += colWarmGold * inkMask * (_HaloFlare * 0.52);
                    col.rgb += colEmerald * (1.0 - abs(cardUV.x - 0.5) * 2.0) * (_HaloFlare * 0.24);
                }

                // 2. Silky Bottom-to-Top Rising Botanical Light Sublimation
                if (_BloomProgress > 0.001)
                {
                    float t = _Time.y * 1.8;
                    float nWave = fbm3(cardUV * float2(3.6, 4.4) + float2(_Seed, -t * 0.55));
                    float nFine = fbm3(cardUV * float2(9.0, 11.0) + float2(_Seed * 1.9, -t * 1.1));

                    float arch = (1.0 - abs(cardUV.x - 0.5) * 2.0) * 0.08;
                    float bloomField = cardUV.y - arch + (nWave - 0.5) * 0.28 + (nFine - 0.5) * 0.08;
                    float cutoff = lerp(-0.18, 1.24, _BloomProgress);
                    float d = bloomField - cutoff;

                    // Soft feathery radiant fade (serene light sublimation, not harsh burn)
                    float alphaMask = smoothstep(-0.03, 0.10, d);
                    col.a *= alphaMask;

                    if (col.a > 0.002 && d < 0.34)
                    {
                        // Soft emerald healing wash ahead of the light edge
                        float emeraldBand = 1.0 - smoothstep(0.06, 0.32, d);
                        col.rgb = lerp(col.rgb, col.rgb * float3(0.86, 1.12, 0.94) + colEmerald * 0.28, emeraldBand * 0.72);

                        // Luminous warm sunlit-gold leading ribbon turning the card into light petals
                        float goldRim = 1.0 - smoothstep(-0.02, 0.12 + nFine * 0.04, d);
                        float sunCore = 1.0 - smoothstep(-0.02, 0.045, d);
                        float3 edgeCol = lerp(colWarmGold, colSunWhite, sunCore);
                        col.rgb = lerp(col.rgb, edgeCol, saturate(goldRim * 1.15));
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
