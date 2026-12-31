// Sparta Group #3 Bespoke Shader (#220 Winter Prison):
// Crystalline Ice-Steel Monolith Stasis Cage — faceted hexagonal prism walls & vertical frost bars
// crystallizing around the phased-out enemy monster with refracted specular ice facets.
Shader "UI/SpartaWinterPrison"
{
    Properties
    {
        _MainTex ("Texture", 2D) = "white" {}
        _Progress ("Progress", Range(0, 1)) = 0
        _Seed ("Seed", Float) = 1.0
    }

    SubShader
    {
        Tags { "Queue"="Transparent" "IgnoreProjector"="True" "RenderType"="Transparent" }
        Cull Off
        Lighting Off
        ZWrite Off
        ZTest [unity_GUIZTestMode]
        Blend SrcAlpha One

        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma target 3.0
            #include "UnityCG.cginc"

            struct appdata
            {
                float4 vertex : POSITION;
                float2 uv     : TEXCOORD0;
                fixed4 color  : COLOR;
            };

            struct v2f
            {
                float4 vertex : SV_POSITION;
                float2 uv     : TEXCOORD0;
                fixed4 color  : COLOR;
            };

            float _Progress;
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

            float fbm3(float2 p)
            {
                float v = 0.0;
                float a = 0.52;
                v += a * vnoise(p); p = p * 2.03 + float2(9.7, 5.3); a *= 0.5;
                v += a * vnoise(p); p = p * 2.01 + float2(3.1, 14.9); a *= 0.5;
                v += a * vnoise(p);
                return v;
            }

            v2f vert(appdata v)
            {
                v2f o;
                o.vertex = UnityObjectToClipPos(v.vertex);
                o.uv = v.uv;
                o.color = v.color;
                return o;
            }

            fixed4 frag(v2f i) : SV_Target
            {
                float2 p = (i.uv - 0.5) * 2.0; // -1..1
                float prog = saturate(_Progress);

                float freezeIn = smoothstep(0.0, 0.28, prog);
                float lockFlash = exp(-pow((prog - 0.28) / 0.08, 2.0));
                float fadeOut = 1.0 - smoothstep(0.76, 1.0, prog);
                float env = smoothstep(0.0, 0.06, prog) * fadeOut;

                // Forged Steel Blue + Cold Silver Palette (ZERO purple/violet)
                float3 steelDeep  = float3(0.14, 0.36, 0.68);
                float3 steelBlue  = float3(0.30, 0.66, 0.96);
                float3 frostIce   = float3(0.72, 0.91, 1.00);
                float3 coldSilver = float3(0.95, 0.99, 1.00);

                // Tall hexagonal/beveled crystal prism silhouette enclosing the monster card
                float2 q = float2(abs(p.x) * 1.18, abs(p.y) * 0.92);
                float prismDist = max(q.x, max(q.y, (q.x * 0.82 + q.y * 0.58)));
                float growMask = smoothstep(lerp(0.98, 0.0, freezeIn), lerp(0.98, 0.0, freezeIn) + 0.14, abs(p.y));

                float px = max(0.004, fwidth(prismDist) * 1.4);
                float insidePrism = 1.0 - smoothstep(0.82 - px, 0.82 + px, prismDist);
                float prismEdge = exp(-pow((prismDist - 0.82) / 0.032, 2.0));
                float innerFacetEdge = exp(-pow((prismDist - 0.66) / 0.016, 2.0));

                // 5 vertical crystalline prism bars locking the stasis cage
                float barX = abs(frac(i.uv.x * 5.0) - 0.5);
                float bars = (1.0 - smoothstep(0.065, 0.095, barX)) * insidePrism * (0.45 + 0.55 * smoothstep(0.12, 0.35, prog));
                float barGlint = exp(-pow(barX / 0.022, 2.0)) * insidePrism;

                // Diagonal refracted specular crystal planes sweeping across the ice monolith
                float facetSweep = sin((p.x * 3.8 + p.y * 2.2) - prog * 4.5);
                float crystalFacet = smoothstep(0.55, 0.95, facetSweep) * insidePrism * 0.38;

                // Internal sub-zero frost fractures & swirling mist
                float frostNoise = fbm3(p * 4.2 + float2(_Seed, prog * 0.9));
                float crackLine = smoothstep(0.045, 0.01, abs(frostNoise - 0.5)) * insidePrism * 0.72;

                // Crystal grows from top & bottom inward to meet at center (growMask)
                float reveal = saturate(growMask + smoothstep(0.24, 0.34, prog));

                float3 col = float3(0, 0, 0);
                col += lerp(steelDeep, steelBlue, frostNoise) * insidePrism * 0.42;
                col += lerp(steelBlue, frostIce, 0.65) * bars * 0.82;
                col += coldSilver * barGlint * (0.65 + 0.55 * lockFlash);
                col += frostIce * crystalFacet * 1.15;
                col += coldSilver * crackLine * 0.95;
                col += lerp(frostIce, coldSilver, 0.7) * (prismEdge * (1.35 + 0.75 * lockFlash) + innerFacetEdge * 0.85);

                float alpha = saturate(insidePrism * 0.38 + bars * 0.65 + prismEdge * 0.95 + innerFacetEdge * 0.7 + crackLine * 0.6);
                alpha *= env * reveal * i.color.a;

                return fixed4(col * i.color.rgb, alpha);
            }
            ENDCG
        }
    }
}
