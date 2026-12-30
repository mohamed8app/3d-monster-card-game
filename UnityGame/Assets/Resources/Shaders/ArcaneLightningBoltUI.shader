// Real-Time GPU Living Branching Electric Sky-Blue & Frost-Silver Lightning Strike shader.
// Uses fwidth screen-pixel distance so the primary bolt + forked side-branches stay razor-crisp
// and unbroken at any CanvasScaler resolution (ZERO static clipart, ZERO purple/violet!).
Shader "UI/ArcaneLightningBolt"
{
    Properties
    {
        [PerRendererData] _MainTex ("Sprite Texture", 2D) = "white" {}
        _Color ("Tint", Color) = (1, 1, 1, 1)
        _Progress ("Strike Progress (0..1)", Range(0, 1)) = 0
        _Intensity ("Overload Branch Intensity (1..2)", Range(0.6, 2.2)) = 1.0
        _Seed ("Seed", Float) = 0
        _QuadHeight ("Quad Height In Local Units", Float) = 180.0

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
            float _Intensity;
            float _Seed;
            float _QuadHeight;

            float hash11(float p)
            {
                p = frac(p * 0.1031);
                p *= p + 33.33;
                p *= p + p;
                return frac(p);
            }

            // Sharp piecewise-linear jagged lightning displacement
            float jagNoise(float x, float seed)
            {
                float i = floor(x);
                float f = frac(x);
                return lerp(hash11(i + seed), hash11(i + 1.0 + seed), f) * 2.0 - 1.0;
            }

            float lightningPath(float x, float stepTime, float seed, float ampPx)
            {
                float n1 = jagNoise(x * 7.5  + stepTime * 3.1, seed) * 0.56;
                float n2 = jagNoise(x * 18.0 - stepTime * 5.7, seed + 13.7) * 0.30;
                float n3 = jagNoise(x * 38.0 + stepTime * 8.3, seed + 29.1) * 0.14;
                return (n1 + n2 + n3) * ampPx;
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
                float x = uv.x;
                float y = uv.y - 0.5;
                float prog = saturate(_Progress);

                // Snappy lightning strike: shoots 0->1 in first 22%, flashes bright, then crackles & fades out
                float head = saturate(prog / 0.22) * 1.12;
                float headMask = 1.0 - smoothstep(head - 0.08, head + 0.02, x);
                float flashEnv = smoothstep(0.0, 0.08, prog) * (1.0 - smoothstep(0.26, 1.0, prog));
                // Subtle high-frequency electric flicker during decay
                float flicker = 0.78 + 0.26 * sin(_Time.y * 55.0 + _Seed * 12.0);
                float masterEnv = headMask * flashEnv * flicker;
                if (masterEnv <= 0.005) return half4(0, 0, 0, 0);

                // Discrete stepped time so lightning snaps crisply between jagged shapes (~22 Hz)
                float stepTime = floor(_Time.y * 22.0);
                float endPin = sin(saturate(x) * 3.14159265);
                float pinFactor = pow(max(0.001, endPin), 0.55);
                float edgeY = smoothstep(0.50, 0.43, abs(y));
                float endFade = smoothstep(0.0, 0.015, x) * smoothstep(1.0, 0.985, x);

                float yPx = y * max(60.0, _QuadHeight);
                float pxPerScr = max(0.85, fwidth(yPx));

                // 1. Primary jagged electric bolt
                float mainOffPx = lightningPath(x, stepTime, _Seed, 34.0 * _Intensity) * pinFactor;
                float dMainScr = abs(yPx - mainOffPx) / pxPerScr;
                float mainCore = exp(-(dMainScr * dMainScr) / (1.8 * _Intensity)) * 1.55;
                float mainGlow = exp(-(dMainScr * dMainScr) / (26.0 * _Intensity)) * 0.52;

                // 2. Forked upper & lower crackling side-branches splitting off the main bolt
                float fork1T = saturate((x - 0.22) / 0.52);
                float fork1Mask = smoothstep(0.20, 0.24, x) * (1.0 - smoothstep(0.68, 0.78, x));
                float fork1Off = mainOffPx + fork1T * (28.0 * _Intensity) + lightningPath(x * 1.5, stepTime, _Seed + 41.3, 18.0) * fork1T;
                float dFork1Scr = abs(yPx - fork1Off) / pxPerScr;
                float fork1 = (exp(-(dFork1Scr * dFork1Scr) / 0.75) * 1.05 + exp(-(dFork1Scr * dFork1Scr) / 9.0) * 0.22) * fork1Mask;

                float fork2T = saturate((x - 0.42) / 0.44);
                float fork2Mask = smoothstep(0.40, 0.44, x) * (1.0 - smoothstep(0.80, 0.88, x));
                float fork2Off = mainOffPx - fork2T * (26.0 * _Intensity) + lightningPath(x * 1.7, stepTime, _Seed + 73.9, 16.0) * fork2T;
                float dFork2Scr = abs(yPx - fork2Off) / pxPerScr;
                float fork2 = (exp(-(dFork2Scr * dFork2Scr) / 0.65) * 0.90 + exp(-(dFork2Scr * dFork2Scr) / 8.0) * 0.18) * fork2Mask;

                float bright = (mainCore + fork1 * 0.85 + fork2 * 0.75) * masterEnv * edgeY * endFade;
                float aura   = (mainGlow + (fork1 + fork2) * 0.35) * masterEnv * edgeY * endFade;
                float total  = bright + aura;
                if (total <= 0.008) return half4(0, 0, 0, 0);

                // Pure Electric Sky-Blue + Frost Silver (ZERO purple/violet)
                float3 colDeepSky = float3(0.06, 0.48, 0.98);
                float3 colSkyBlue = float3(0.20, 0.86, 1.00);
                float3 colFrost   = float3(0.96, 0.99, 1.00);

                float3 rgb = lerp(colDeepSky, colSkyBlue, saturate(aura * 1.4));
                rgb = lerp(rgb, colFrost, saturate(bright * 0.82));

                float alpha = saturate(total * 0.96 * IN.color.a);
                return fixed4(rgb * IN.color.rgb, alpha);
            }
        ENDCG
        }
    }
}
