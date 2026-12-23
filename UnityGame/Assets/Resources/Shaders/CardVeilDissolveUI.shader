// High-Detail 4-Octave Fractal Ash & Veil Disintegration shader for Monster Death VFX (#83).
// Erodes the card organically from all 4 outer edges + bottom-up wind pull into crisp crumbling dark ash
// with a razor-fine antique-gold/silver ember hairline (zero blurry blob, zero white blowout!).
Shader "UI/CardVeilDissolve"
{
    Properties
    {
        [PerRendererData] _MainTex ("Sprite Texture", 2D) = "white" {}
        _Color ("Tint", Color) = (1,1,1,1)

        _Dissolve ("Dissolve", Range(0, 1)) = 0
        _EdgeColor ("Ember Rim Color", Color) = (0.92, 0.80, 0.56, 1)
        _AshColor ("Charred Ash Color", Color) = (0.07, 0.08, 0.11, 1)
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

            float _Dissolve;
            fixed4 _EdgeColor;
            fixed4 _AshColor;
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

            // 4-octave detailed fractal noise for crisp flaking ash & torn veil tendrils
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
                half4 col = (tex2D(_MainTex, IN.texcoord) + _TextureSampleAdd) * IN.color;
                // Strictly preserve fully transparent pixels (zero glow on frame holes!)
                if (col.a <= 0.005) return fixed4(0, 0, 0, 0);

                float2 uv = saturate(IN.texcoord);

                // Asymmetric organic erosion: creeps inward from all 4 borders + rises bottom-to-top like wind-swept ash!
                float edgeX = min(uv.x, 1.0 - uv.x) * 2.0;
                float edgeY = min(uv.y, 1.0 - uv.y) * 2.0;
                float borderDist = min(edgeX, edgeY);
                float verticalBias = uv.y * 0.34; // Bottom crumbles slightly ahead of top

                // High-detail curling ash noise + fine grain speckles
                float2 flowUv = uv * float2(5.5, 7.2) + float2(_Seed, -_Dissolve * 1.45);
                float coarse = fbm4(flowUv);
                float fineGrain = vnoise(uv * float2(26.0, 34.0) + float2(_Seed * 2.1, -_Dissolve * 3.0));
                float detailNoise = coarse * 0.78 + fineGrain * 0.22;

                float mask = borderDist * 0.34 + verticalBias + detailNoise * 0.46;
                float threshold = _Dissolve * 1.32 - 0.06;
                float diff = mask - threshold;

                // Crisp torn-ash cutout (tight anti-aliased edge, zero muddy blur!)
                float alphaMask = smoothstep(-0.014, 0.014, diff);
                if (alphaMask <= 0.002) return fixed4(0, 0, 0, 0);

                // Desaturate and cool-darken card art gradually into somber ash as dissolve advances
                float luma = dot(col.rgb, float3(0.299, 0.587, 0.114));
                float ashFade = saturate(_Dissolve * 1.05);
                col.rgb = lerp(col.rgb, float3(luma * 0.62, luma * 0.64, luma * 0.72), ashFade * 0.85);

                // Charred obsidian-ash band immediately behind the crumbling edge
                float charBand = 1.0 - smoothstep(0.0, 0.13, diff);
                col.rgb = lerp(col.rgb, _AshColor.rgb, saturate(charBand * 0.94 * saturate(_Dissolve * 4.0)));

                // Razor-thin antique-gold / silver ember hairline strictly along the crumbling edge (never bright white!)
                float emberLine = smoothstep(0.032, 0.0, abs(diff - 0.012))
                                * saturate(_Dissolve * 5.0)
                                * (1.0 - smoothstep(0.90, 1.0, _Dissolve));
                // Subtle noise breakup along the ember hairline so it flickers like real dying embers!
                float emberSpark = 0.65 + 0.55 * fineGrain;
                col.rgb = lerp(col.rgb, _EdgeColor.rgb * (1.10 * emberSpark), saturate(emberLine * 0.92));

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
