// Real-Time GPU Intricate Rising Emerald-Gold Sacred Vapor, Curling Mist & Botanical Filigree shader.
// Replaces flat green frames/circles with living domain-warped 4-octave rising healing steam/vapor,
// curling golden-emerald mist tendrils, fine luminescent pollen, and optional woven ward filigree (ZERO purple!).
Shader "UI/AlphaSacredVaporAura"
{
    Properties
    {
        [PerRendererData] _MainTex ("Sprite Texture", 2D) = "white" {}
        _Color ("Tint", Color) = (1, 1, 1, 1)
        _Progress ("Vapor Progress (0..1)", Range(0, 1)) = 0
        _WardMode ("0=Vitality Vapor, 1=Woven Ward Vapor", Float) = 0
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
            float _Progress;
            float _WardMode;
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
                v += a * vnoise(p); p = p * 2.04 + float2(7.3, 13.1); a *= 0.5;
                v += a * vnoise(p); p = p * 2.05 + float2(19.7, 5.9); a *= 0.5;
                v += a * vnoise(p); p = p * 2.02 + float2(3.1, 27.4); a *= 0.5;
                v += a * vnoise(p);
                return v;
            }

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
                float2 uv = IN.texcoord;
                float2 p = (uv - 0.5) * 2.0; // -1..1
                float prog = saturate(_Progress);
                float env = smoothstep(0.0, 0.16, prog) * (1.0 - smoothstep(0.60, 1.0, prog));
                if (env <= 0.004) return half4(0, 0, 0, 0);

                float t = _Time.y;
                float r = length(p * float2(1.05, 0.88));
                if (r >= 0.99) return half4(0, 0, 0, 0);

                // 1. Domain-warped rising sacred steam / healing vapor (billows organically upward!)
                float2 riseUV = float2(p.x * 2.6, p.y * 2.4 - t * 1.15 - prog * 1.6);
                float2 warp = float2(
                    fbm4(riseUV + float2(_Seed, 2.3)),
                    fbm4(riseUV + float2(_Seed + 6.7, -3.1))
                ) - 0.5;
                float vaporMain = fbm4(riseUV * 1.35 + warp * 1.45 + float2(0.0, -t * 0.45));
                float vaporFine = fbm4(riseUV * 3.10 + warp * 1.80 - float2(0.0, t * 0.95));

                // Delicate curling vapor plumes hugging the card perimeter & drifting upward
                float cardHull = smoothstep(0.95, 0.28, r) * (0.45 + 0.55 * smoothstep(-0.85, 0.65, p.y));
                float curlingPlumes = smoothstep(0.32, 0.80, vaporMain * 0.62 + vaporFine * 0.38) * cardHull;

                // 2. Intricate glowing mist-tendril filaments weaving inside the rising steam!
                float ridge = 1.0 - abs(vaporFine * 2.0 - 1.0);
                float filaments = pow(saturate(ridge), 4.5) * cardHull * 1.15;

                // 3. Optional Woven Sacred Filigree Veil (_WardMode > 0.5 for #180 Purify Vow & #186 Lifelink)
                float wardFiligree = 0.0;
                if (_WardMode > 0.5)
                {
                    float ang = atan2(p.y, p.x);
                    float weave = sin(p.x * 16.0 + warp.x * 6.0) * sin(p.y * 16.0 - t * 2.2 + warp.y * 6.0);
                    float lattice = pow(saturate(1.0 - abs(weave)), 6.0) * smoothstep(0.86, 0.32, r) * 0.58;
                    float mistHaloR = lerp(0.50, 0.78, 1.0 - pow(1.0 - prog, 2.0)) + (vaporMain - 0.5) * 0.10;
                    float softRim = exp(-pow((r - mistHaloR) * 9.5, 2.0)) * (0.65 + 0.55 * vaporFine);
                    wardFiligree = (lattice + softRim * 0.85) * smoothstep(0.98, 0.65, r);
                }
                else
                {
                    // Living double-beat vitality swell ("Lub-Dub") breathing inside the rising vapor!
                    float b1 = exp(-pow((prog - 0.24) / 0.14, 2.0));
                    float b2 = exp(-pow((prog - 0.54) / 0.16, 2.0)) * 0.85;
                    float pulse = 0.55 + 0.65 * saturate(b1 + b2);
                    curlingPlumes *= pulse;
                    filaments *= pulse;
                }

                // 4. Fine golden-emerald luminescent vapor-pollen specks rising inside the steam
                float2 sg = float2(p.x * 7.5 + warp.x * 1.5, p.y * 8.5 - t * 2.6 + _Seed);
                float2 sid = floor(sg);
                float2 sf = frac(sg) - 0.5;
                float srnd = hash21(sid + _Seed);
                float pollen = step(0.68, srnd) * exp(-dot(sf, sf) * 85.0) * cardHull * 1.35;

                float radFade = smoothstep(0.99, 0.62, r);
                float goldDetail  = (filaments * 0.85 + wardFiligree * 0.90 + pollen) * radFade * env;
                float emeraldMist = (curlingPlumes * 0.95 + wardFiligree * 0.45) * radFade * env;
                float total = goldDetail + emeraldMist;
                if (total <= 0.008) return half4(0, 0, 0, 0);

                // Signature Alpha Palette: Deep Emerald Mist -> Bright Emerald -> Warm Sunlit Gold -> Ivory-Gold Highlights
                float3 colDeepEm   = float3(0.04, 0.58, 0.36);
                float3 colEmerald  = float3(0.14, 0.90, 0.54);
                float3 colWarmGold = float3(1.00, 0.86, 0.40);
                float3 colSunWhite = float3(1.00, 0.98, 0.88);

                float3 rgb = lerp(colDeepEm, colEmerald, saturate(emeraldMist * 1.25));
                rgb = lerp(rgb, colWarmGold, saturate(goldDetail * 0.95));
                rgb = lerp(rgb, colSunWhite, saturate((pollen + filaments * 0.45) * 0.65));

                float alpha = saturate(total * 0.88 * IN.color.a);
                return fixed4(rgb * IN.color.rgb, alpha);
            }
        ENDCG
        }
    }
}
