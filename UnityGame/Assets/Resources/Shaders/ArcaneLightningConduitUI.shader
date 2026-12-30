// Delicate Gossamer Arcane Light Threads + Twinkling Stardust shader.
// Renders whisper-thin weaving sky-blue & frost-silver silk-light filaments accompanied by
// tiny sparkling stardust dots (ZERO thick fog/clouds, ZERO heavy blobs, ZERO purple!).
Shader "UI/ArcaneLightningConduit"
{
    Properties
    {
        [PerRendererData] _MainTex ("Sprite Texture", 2D) = "white" {}
        _Color ("Tint", Color) = (1, 1, 1, 1)
        _FlowHead ("Stream Head (0..1.3)", Float) = 1.0
        _FlowTail ("Stream Tail (-0.2..1.0)", Float) = 0.0
        _Seed ("Seed", Float) = 0
        _ArcAmp ("Thread Wave Amplitude", Range(0, 0.35)) = 0.14
        _CurveBow ("Quadratic Arch Bow (-0.35..0.35)", Float) = 0.0
        _QuadHeight ("Quad Height In UI Pixels", Float) = 200.0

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
            float _FlowHead;
            float _FlowTail;
            float _Seed;
            float _ArcAmp;
            float _CurveBow;
            float _QuadHeight;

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

            // Soft pinpoint twinkling stardust field flowing along the ribbon
            float stardustLayer(float2 uv, float scaleX, float scaleY, float speed, float seed)
            {
                float2 g = float2(uv.x * scaleX - _Time.y * speed + seed, (uv.y - 0.5) * scaleY + seed * 1.7);
                float2 id = floor(g);
                float2 f = frac(g) - 0.5;
                float rnd = hash21(id + seed);
                if (rnd < 0.62) return 0.0;
                float2 jitter = float2(hash21(id + 13.7) - 0.5, hash21(id + 29.3) - 0.5) * 0.62;
                float d = length(f - jitter);
                float twinkle = 0.45 + 0.55 * sin(_Time.y * (7.0 + rnd * 9.0) + rnd * 40.0);
                return exp(-d * d * 85.0) * twinkle;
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
                float t = _Time.y;

                // Full-length reveal: head shoots 0->1.15 while tail holds at -0.20 so the ENTIRE thread stays 100% connected!
                float headMask = 1.0 - smoothstep(_FlowHead - 0.12, _FlowHead + 0.02, x);
                float tailMask = smoothstep(_FlowTail - 0.04, _FlowTail + 0.14, x);
                float endFade  = smoothstep(0.0, 0.02, x) * smoothstep(1.0, 0.98, x);
                float streamMask = headMask * tailMask * endFade;
                if (streamMask <= 0.004) return half4(0, 0, 0, 0);

                float endTaper = sin(saturate(x) * 3.14159265);
                float taper = pow(max(0.001, endTaper), 0.50);
                // Only soften the extreme 5% top/bottom quad border so curved arches NEVER get clipped in the middle!
                float edgeY = smoothstep(0.50, 0.45, abs(y));

                // Smooth unbroken quadratic Bezier arch right inside the single RawImage (zero joints/kinks!)
                float archY = 4.0 * x * (1.0 - x) * _CurveBow;
                float yRelPx = (y - archY) * max(40.0, _QuadHeight);

                // Organic gentle drift in EXACT pixels so threads stay hair-thin at any curve height!
                float waveAmpPx = _ArcAmp * 85.0 * taper;
                float driftA = (vnoise(float2(x * 3.4 - t * 2.4, _Seed)) - 0.5) * 14.0 * taper;
                float driftB = (vnoise(float2(x * 4.8 - t * 3.0, _Seed + 7.4)) - 0.5) * 16.0 * taper;

                // 3 truly hair-thin luminous silk-magic threads (~1.2-2.2px crisp core, ZERO thick bands!)
                float y1Px = sin(x * 8.5 - t * 6.8 + _Seed) * waveAmpPx * 0.72 + driftA;
                float y2Px = sin(x * 11.5 - t * 8.4 + _Seed + 2.1) * waveAmpPx * 0.95 + driftB;
                float y3Px = sin(x * 6.5 - t * 5.2 + _Seed + 4.3) * waveAmpPx * 0.58 - driftA * 0.8;

                // Exact screen-pixel anti-aliased distance (fwidth guarantees thin ~1.5px threads NEVER break into dots at any resolution!)
                float pxPerScreenPx = max(0.85, fwidth(yRelPx));
                float d1Scr = abs(yRelPx - y1Px) / pxPerScreenPx;
                float d2Scr = abs(yRelPx - y2Px) / pxPerScreenPx;
                float d3Scr = abs(yRelPx - y3Px) / pxPerScreenPx;

                // Razor-fine gossamer silk threads (ultra-thin sub-pixel-crisp filaments + whisper-light halo)
                float thread1 = exp(-(d1Scr * d1Scr) / 0.72) * 1.28 + exp(-(d1Scr * d1Scr) / 4.8) * 0.12;
                float thread2 = exp(-(d2Scr * d2Scr) / 0.60) * 1.02 + exp(-(d2Scr * d2Scr) / 3.8) * 0.09;
                float thread3 = exp(-(d3Scr * d3Scr) / 0.52) * 0.80 + exp(-(d3Scr * d3Scr) / 3.2) * 0.07;

                // Soft traveling shimmer along the threads
                float shimmer = 0.82 + 0.30 * sin(x * 16.0 - t * 14.0 + _Seed);

                // Tiny crisp pinpoint stardust dots accompanying the thin threads
                float2 archUV = float2(x, 0.5 + yRelPx / 120.0);
                float dots = (stardustLayer(archUV, 20.0, 7.0, 2.2, _Seed)
                           +  stardustLayer(archUV, 32.0, 10.0, 3.1, _Seed + 19.4) * 0.85)
                           * exp(-(yRelPx * yRelPx) / 900.0) * taper;

                // Small crisp starlight tip sparkle right on the arch at _FlowHead
                float tip = exp(-pow((x - (_FlowHead - 0.025)) * 18.0, 2.0) - (yRelPx * yRelPx) / 48.0) * 1.05;

                float core  = (thread1 * 0.85 + thread2 * 0.65 + dots * 1.25 + tip) * shimmer;
                float outer = (thread1 * 0.40 + thread2 * 0.45 + thread3 * 0.65 + dots * 0.55) * shimmer;
                float total = (core + outer) * streamMask * edgeY;
                if (total <= 0.008) return half4(0, 0, 0, 0);

                // Pure Electric Sky-Blue + Frost Silver (ZERO purple/violet)
                float3 colSkyBlue = float3(0.16, 0.78, 1.00);
                float3 colFrost   = float3(0.94, 0.99, 1.00);

                float3 rgb = lerp(colSkyBlue, colFrost, saturate(core * 0.85));
                float alpha = saturate(total * 0.92 * IN.color.a);
                return fixed4(rgb * IN.color.rgb, alpha);
            }
        ENDCG
        }
    }
}
