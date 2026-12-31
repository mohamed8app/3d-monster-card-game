// Sparta Group #1 Reborn Secondary Shader: Flowing Glacial Smoke Stream & Razor Moon-Platinum Ice-Wisp.
// Drawn in CanvasScaler-safe local space (uv.x = 0 -> 1, uv.y = 0..1) using Alpha-Blended dark smoke + silver core.
// Mode 0: Siphon Frost-Smoke Current (#215 Power Siphon Rift)
// Mode 1: Sweeping Glacial Wind-Slash & Frost Comet (#217 Tactical Hush)
// Mode 2: Twin Braided Smoked-Iron & Platinum Mist Ribbons (#221 Chain Flay)
Shader "UI/SpartaSteelLance"
{
    Properties
    {
        _MainTex ("Texture", 2D) = "white" {}
        _Progress ("Progress", Range(0, 1)) = 0
        _Mode ("Mode (0=SiphonStream, 1=GlacialSlash, 2=BraidedMist)", Float) = 0
        _CurveBow ("Arch Curve Bow (UV Y)", Float) = 0.0
        _Seed ("Seed", Float) = 1.0
    }

    SubShader
    {
        Tags { "Queue"="Transparent" "IgnoreProjector"="True" "RenderType"="Transparent" }
        Cull Off
        Lighting Off
        ZWrite Off
        ZTest [unity_GUIZTestMode]
        Blend SrcAlpha OneMinusSrcAlpha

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
            float _Mode;
            float _CurveBow;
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
                v += a * vnoise(p); p = p * 2.02 + float2(19.7, 5.9); a *= 0.5;
                v += a * vnoise(p); p = p * 2.01 + float2(3.1, 17.4); a *= 0.5;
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
                float2 uv = i.uv;
                float p = saturate(_Progress);
                float fadeOut = 1.0 - smoothstep(0.70, 1.0, p);
                if (fadeOut <= 0.002) return fixed4(0, 0, 0, 0);

                // Refined Dark-Fantasy Sparta Palette (ZERO neon cyan, ZERO purple)
                float3 obsidianMist = float3(0.06, 0.09, 0.14);
                float3 smokedSteel  = float3(0.24, 0.35, 0.48);
                float3 silverSlate  = float3(0.60, 0.73, 0.85);
                float3 moonPlatinum = float3(0.95, 0.97, 1.00);

                float archY = 0.5 + _CurveBow * sin(uv.x * 3.14159265);
                float dy = uv.y - archY;
                float pxY = max(0.003, fwidth(uv.y) * 1.35);

                // Domain-warped cold vapor flow moving briskly from 0 -> 1
                float2 flowUV = float2(uv.x * 7.5 - p * 9.5, uv.y * 4.5 + _Seed);
                float n1 = fbm4(flowUV);
                float n2 = fbm4(flowUV * 2.1 + float2(n1 * 1.2, -n1 * 0.9));

                float3 col = obsidianMist;
                float alpha = 0.0;

                if (_Mode < 1.5)
                {
                    // Mode 0 (Siphon Current) & Mode 1 (Glacial Wind-Slash):
                    // Silky dark-edged frost comet with a luminous curling platinum-silver vapor wake
                    float headPos = lerp(-0.06, 1.22, saturate(p / 0.70));
                    float trailLen = (_Mode < 0.5) ? 0.58 : 0.68;
                    float relX = headPos - uv.x;

                    float bodyMask = smoothstep(-0.02, 0.025, relX) * smoothstep(trailLen, 0.0, relX);
                    float tailTaper = smoothstep(trailLen, 0.04, relX);

                    // Organic undulating wind-drift along the wake
                    float drift = (n1 - 0.5) * 0.16 * (1.0 - smoothstep(0.18, 0.0, relX));
                    float cdy = abs(dy - drift);

                    // Billowing dark smoked-iron outer shroud
                    float darkShroud = exp(-pow(cdy / (0.14 * tailTaper + 0.025), 2.0))
                                     * bodyMask * (0.45 + 0.55 * n2);

                    // Silky silver-slate inner current + razor-crisp moon-platinum leading wisp
                    float silverRibbon = exp(-pow(cdy / (0.048 * tailTaper + 0.012), 2.0))
                                       * bodyMask * (0.55 + 0.45 * n1);
                    float headCore = exp(-((relX * relX) * 140.0 + (cdy * cdy) * 260.0))
                                   * smoothstep(-0.04, 0.01, relX);

                    // Fine shimmering frost motes trailing in the slipstream
                    float moteRidge = pow(saturate(1.0 - abs(n2 * 2.0 - 1.0)), 5.0) * darkShroud;

                    col = lerp(obsidianMist, smokedSteel, darkShroud * 0.85);
                    col = lerp(col, silverSlate, saturate(silverRibbon * 0.85));
                    col = lerp(col, moonPlatinum, saturate(headCore * 0.95 + moteRidge * 0.85));
                    col += moonPlatinum * (headCore * 0.65 + silverRibbon * 0.28 + moteRidge * 0.40);

                    alpha = saturate(darkShroud * 0.78 + silverRibbon * 0.82 + headCore * 0.95) * fadeOut;
                }
                else
                {
                    // Mode 2 (#221 Chain Flay): Twin braided ribbons of smoked-iron mist & razor-fine platinum filaments!
                    float reach = saturate(p / 0.42);
                    float visLen = smoothstep(reach + 0.06, reach - 0.03, uv.x);
                    float endsFade = smoothstep(0.0, 0.08, uv.x) * smoothstep(1.0, 0.92, uv.x);

                    float phase = uv.x * 16.0 - p * 11.0;
                    float braidAmp = 0.075 * sin(uv.x * 3.14159265);
                    float yA = sin(phase) * braidAmp + (n1 - 0.5) * 0.05;
                    float yB = -sin(phase) * braidAmp + (n2 - 0.5) * 0.05;

                    float dA = abs(dy - yA);
                    float dB = abs(dy - yB);

                    // Dark smoked-iron haze hugging the braided path
                    float smokeHull = exp(-pow(dy / 0.16, 2.0)) * (0.40 + 0.60 * n1);
                    // Crisp silky platinum-silver braided strands (fwidth anti-aliased)
                    float strandA = exp(-pow(dA / (0.018 + pxY), 2.0));
                    float strandB = exp(-pow(dB / (0.018 + pxY), 2.0));
                    float strands = saturate(strandA + strandB);

                    col = lerp(obsidianMist, smokedSteel, smokeHull * 0.8);
                    col = lerp(col, silverSlate, strands * 0.75);
                    col = lerp(col, moonPlatinum, saturate(pow(strands, 1.8)));
                    col += moonPlatinum * strands * 0.35;

                    alpha = saturate(smokeHull * 0.62 + strands * 0.92) * visLen * endsFade * fadeOut;
                }

                float yEdge = smoothstep(0.0, 0.10, uv.y) * smoothstep(1.0, 0.90, uv.y);
                alpha *= yEdge * i.color.a;
                return fixed4(col * i.color.rgb, alpha);
            }
            ENDCG
        }
    }
}
