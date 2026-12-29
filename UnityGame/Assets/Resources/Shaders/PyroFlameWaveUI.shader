// Clean, Luminous Additive GPU Surging Curved Wall-of-Fire shader (ZERO static clipart, ZERO black soot).
// Erupts outward from the bottom center (y=0 -> y=1 in local quad; flipped vertically for Enemy casts)
// as a roaring, arched crescent tidal-wave of jagged licking flame tongues sweeping over the entire row.
Shader "UI/PyroFlameWave"
{
    Properties
    {
        [PerRendererData] _MainTex ("Sprite Texture", 2D) = "white" {}
        _Color ("Tint", Color) = (1, 1, 1, 1)
        _Progress ("Wave Progress", Range(0, 1)) = 0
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
                float a = 0.55;
                v += a * vnoise(p); p = p * 2.09 + float2(7.3, 13.1); a *= 0.5;
                v += a * vnoise(p); p = p * 2.06 + float2(19.7, 5.9); a *= 0.5;
                v += a * vnoise(p);
                return v;
            }

            float ridged2(float2 p)
            {
                float v = 0.0;
                float a = 0.58;
                float n = 1.0 - abs(vnoise(p) * 2.0 - 1.0);
                v += a * n * n; p = p * 2.14 + float2(11.3, 4.7); a *= 0.5;
                n = 1.0 - abs(vnoise(p) * 2.0 - 1.0);
                v += a * n * n;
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
                float prog = saturate(_Progress);
                float ease = 1.0 - pow(1.0 - prog, 2.3); // explosive surge outward then graceful deceleration

                // Horizontal coordinate centered at 0 (-1 left edge .. +1 right edge)
                float nx = (uv.x - 0.50) * 2.0;
                float nxAbs = abs(nx);

                // Expanding arched crescent wave front surging from bottom (y = 0.06) up past the row (y = 0.94)
                float waveY = lerp(0.08, 0.92, ease);
                // Natural wide bow-arc: center surges ahead, flanks trail back slightly
                float archY = waveY - nx * nx * 0.22;

                // Width expands rapidly from narrow center eruption to full 6-slot row span
                float halfSpan = lerp(0.28, 1.02, 1.0 - pow(1.0 - prog, 3.0));
                float xMask = 1.0 - smoothstep(halfSpan * 0.62, halfSpan, nxAbs);

                // High-frequency upward-licking flame tongues & turbulent fire veins
                float t = _Time.y * 7.2;
                float2 flameCoord = float2(uv.x * 11.5 + _Seed, uv.y * 4.2 - t);
                float nFlow   = fbm3(flameCoord);
                float nLicks  = ridged2(float2(uv.x * 16.0 - _Seed * 0.4, uv.y * 3.6 - t * 1.25 + nFlow * 1.3));
                float nDetail = fbm3(flameCoord * 2.0 + float2(nFlow * 1.4, -t * 0.5));

                // Jagged leading flame tongues pushing ahead of the arch
                float tongueReach = (nLicks - 0.35) * 0.24 + (nDetail - 0.45) * 0.12;
                float distBehind = (archY + tongueReach) - uv.y;

                // 1) Crisp incandescent shock-crest right along the curved front
                float crestDist = abs(uv.y - (archY + (nFlow - 0.5) * 0.06));
                float leadingArc = exp(-pow(crestDist / 0.048, 2.0)) * (0.75 + 0.65 * nLicks);

                // 2) Roaring jagged flame curtain surging behind the crest
                float frontEdge = smoothstep(-0.04, 0.05, distBehind);
                float backFade  = 1.0 - smoothstep(0.06, 0.38, distBehind - (nFlow - 0.45) * 0.12);
                float flameCurtain = frontEdge * backFade * smoothstep(0.20, 0.78, nLicks * 0.58 + nDetail * 0.42 + 0.16);

                // 3) Fine upward ember streaks whipping off the flame tips
                float tipMask = smoothstep(-0.14, 0.02, distBehind) * (1.0 - smoothstep(0.02, 0.14, distBehind));
                float flameTips = pow(saturate(nLicks * 1.2 - 0.22), 2.2) * tipMask * 1.15;

                // Smooth quad border guard & time envelope
                float yGuard = smoothstep(0.0, 0.08, uv.y) * smoothstep(0.0, 0.10, 1.0 - uv.y);
                float xGuard = smoothstep(0.0, 0.06, uv.x) * smoothstep(0.0, 0.06, 1.0 - uv.x);
                float timeEnv = smoothstep(0.0, 0.09, prog) * (1.0 - smoothstep(0.74, 1.0, prog));

                float intensity = (leadingArc * 1.15 + flameCurtain * 0.95 + flameTips * 0.85) * xMask * yGuard * xGuard * timeEnv;
                if (intensity <= 0.008) return half4(0, 0, 0, 0);

                // Pure clean luminous firelight palette (deep amber -> vivid orange -> solar gold -> white-hot crest)
                float3 colAmber  = float3(0.95, 0.22, 0.02);
                float3 colOrange = float3(1.00, 0.52, 0.06);
                float3 colGold   = float3(1.00, 0.86, 0.32);
                float3 colWhite  = float3(1.00, 0.98, 0.88);

                float h = saturate(intensity * 0.88 + leadingArc * 0.42);
                float3 rgb = lerp(colAmber, colOrange, smoothstep(0.08, 0.40, h));
                rgb = lerp(rgb, colGold, smoothstep(0.38, 0.72, h));
                rgb = lerp(rgb, colWhite, smoothstep(0.72, 0.98, h));

                float alpha = saturate(intensity * 0.94 * IN.color.a);
                return fixed4(rgb * IN.color.rgb, alpha);
            }
        ENDCG
        }
    }
}
