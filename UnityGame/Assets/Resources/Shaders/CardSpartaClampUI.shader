// Sparta Phase 2 Card Activation: Organic Glacial Rime-Frost Crystallization & Smoked-Iron Shatter.
// Real dark-fantasy magic: organic Voronoi/fBm frost creeps inward from the card edges, turning the card
// into dark smoked-slate ice laced with luminous moon-platinum veins, before sublimating into cold mist.
// ZERO neon cyan, ZERO purple/violet, ZERO flat geometric bars.
Shader "UI/CardSpartaClamp"
{
    Properties
    {
        [PerRendererData] _MainTex ("Sprite Texture", 2D) = "white" {}
        _Color ("Tint", Color) = (1,1,1,1)

        _ClampProgress ("Frost Shatter Progress", Range(0, 1)) = 0
        _SeamFlash ("Crystallization Peak Flash", Range(0, 1)) = 0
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

            float _ClampProgress;
            float _SeamFlash;
            float _Seed;
            float4 _CardScreenUV;

            float hash21(float2 p)
            {
                p = frac(p * float2(127.1, 311.7));
                p += dot(p, p + 34.23);
                return frac(p.x * p.y);
            }

            float2 hash22(float2 p)
            {
                float n = sin(dot(p, float2(41.0, 289.0)));
                return frac(float2(262144.0, 32768.0) * n);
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

            float fbm4(float2 p)
            {
                float v = 0.0;
                float a = 0.50;
                v += a * vnoise(p); p = p * 2.03 + float2(9.1, 4.7); a *= 0.5;
                v += a * vnoise(p); p = p * 2.05 + float2(17.3, 11.9); a *= 0.5;
                v += a * vnoise(p); p = p * 2.01 + float2(3.7, 23.1); a *= 0.5;
                v += a * vnoise(p);
                return v;
            }

            // Voronoi crystal cell distance & sharp ice-facet edge distance
            float2 voronoiCrystal(float2 x)
            {
                float2 n = floor(x);
                float2 f = frac(x);
                float md1 = 8.0;
                float md2 = 8.0;
                for (int j = -1; j <= 1; j++)
                {
                    for (int i = -1; i <= 1; i++)
                    {
                        float2 g = float2((float)i, (float)j);
                        float2 o = hash22(n + g + _Seed);
                        float2 r = g + o - f;
                        float d = dot(r, r);
                        if (d < md1) { md2 = md1; md1 = d; }
                        else if (d < md2) { md2 = d; }
                    }
                }
                return float2(sqrt(md1), sqrt(md2) - sqrt(md1));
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
                float2 cardUV = saturate(float2(
                    (screenUV.x - _CardScreenUV.x) / cardW,
                    (screenUV.y - _CardScreenUV.y) / cardH
                ));

                // Refined Sparta Palette: Smoked Obsidian Iron + Muted Glacial Slate + Moon Platinum (ZERO neon blue, ZERO purple)
                float3 ironObsidian = float3(0.07, 0.10, 0.15);
                float3 glacialSlate = float3(0.36, 0.49, 0.63);
                float3 frostMist    = float3(0.70, 0.79, 0.88);
                float3 moonPlatinum = float3(0.94, 0.96, 0.99);

                float p = saturate(_ClampProgress);

                // Domain-warped organic frost & Voronoi ice-crystal fracture network
                float2 cPos = (cardUV - 0.5) * float2(1.0, 1.35);
                float edgeDist = length(cPos); // 0 at center, ~0.85 at corners
                float2 warp = float2(
                    fbm4(cardUV * 5.0 + float2(_Seed, p * 0.6)),
                    fbm4(cardUV * 5.0 + float2(_Seed + 7.3, -p * 0.6))
                ) - 0.5;

                float rimeNoise = fbm4(cardUV * 6.5 + warp * 1.15);
                float2 vor = voronoiCrystal(cardUV * float2(5.5, 7.5) + warp * 0.55);
                float crystalEdge = 1.0 - smoothstep(0.015, 0.085, vor.y);

                // Organic frost front creeps inward from corners/edges -> dissolves into cold platinum-iron mist
                float frostField = (1.0 - edgeDist * 0.82) * 0.55 + rimeNoise * 0.45;
                float freezeThreshold = lerp(1.15, -0.18, p);
                float dissolveThreshold = lerp(1.38, -0.10, smoothstep(0.22, 1.0, p));

                // Area already flash-frozen into dark smoked-iron ice
                float frozenMask = smoothstep(freezeThreshold + 0.12, freezeThreshold - 0.08, frostField);
                // Area already sublimated/shattered away
                float goneMask = smoothstep(dissolveThreshold + 0.10, dissolveThreshold - 0.06, frostField);

                // Bright shimmering rime-frost crystallization ridge right along the freezing & shattering fronts
                float freezeRim = exp(-pow((frostField - freezeThreshold) / 0.065, 2.0));
                float shatterRim = exp(-pow((frostField - dissolveThreshold) / 0.055, 2.0)) * smoothstep(0.18, 0.45, p);

                // Desaturate and tint frozen card area into dark smoked-iron + faceted crystal silver
                float luma = dot(col.rgb, float3(0.299, 0.587, 0.114));
                float3 smokedIceCard = lerp(ironObsidian, glacialSlate, luma * 0.78 + vor.x * 0.28);
                smokedIceCard += moonPlatinum * crystalEdge * (0.45 + 0.55 * _SeamFlash);

                float3 finalRgb = lerp(col.rgb, smokedIceCard, frozenMask * 0.88);
                finalRgb += lerp(frostMist, moonPlatinum, 0.72) * freezeRim * 1.15;
                finalRgb += moonPlatinum * shatterRim * 1.55;

                // Soft sinking cold vapor trail briefly visible as shards vanish
                float mistTrail = goneMask * (1.0 - smoothstep(0.65, 1.0, p)) * smoothstep(0.35, 0.78, rimeNoise) * 0.55;
                finalRgb = lerp(finalRgb, lerp(ironObsidian, frostMist, rimeNoise), mistTrail);

                float remain = 1.0 - goneMask;
                float finalAlpha = col.a * saturate(remain + shatterRim * 0.85 + mistTrail);
                finalAlpha *= (1.0 - smoothstep(0.86, 1.0, p));

                #ifdef UNITY_UI_ALPHACLIP
                clip(finalAlpha - 0.001);
                #endif

                return fixed4(finalRgb, finalAlpha);
            }
        ENDCG
        }
    }
}
