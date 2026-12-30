// Delicate Orbital Starlight Threads & Twinkling Stardust Bloom shader for Arcane Spells.
// Renders whisper-thin curved light filaments spiraling gracefully with sparkling pinpoint
// stardust dots (ZERO thick foggy nebula, ZERO rigid polygons, ZERO purple!).
Shader "UI/ArcaneRuneBloom"
{
    Properties
    {
        [PerRendererData] _MainTex ("Sprite Texture", 2D) = "white" {}
        _Color ("Tint", Color) = (1, 1, 1, 1)
        _Progress ("Animation Progress (0..1)", Range(0, 1)) = 0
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

            float2 rot2D(float2 p, float a)
            {
                float s = sin(a), c = cos(a);
                return float2(p.x * c - p.y * s, p.x * s + p.y * c);
            }

            // Pinpoint sparkling stardust pearls scattered in polar/cartesian space
            float sparkleDots(float2 p, float gridScale, float seed)
            {
                float2 g = p * gridScale + seed;
                float2 id = floor(g);
                float2 f = frac(g) - 0.5;
                float rnd = hash21(id + seed);
                if (rnd < 0.72) return 0.0;
                float2 off = float2(hash21(id + 11.3) - 0.5, hash21(id + 23.9) - 0.5) * 0.65;
                float d = length(f - off);
                float twinkle = 0.4 + 0.6 * sin(_Time.y * (8.0 + rnd * 10.0) + rnd * 31.0);
                return exp(-d * d * 95.0) * twinkle;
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
                float2 p = (IN.texcoord - 0.5) * 2.0;
                float r = length(p);
                if (r >= 0.99) return half4(0, 0, 0, 0);

                float prog = saturate(_Progress);
                float env = smoothstep(0.0, 0.12, prog) * (1.0 - smoothstep(0.64, 1.0, prog));
                if (env <= 0.004) return half4(0, 0, 0, 0);

                float t = _Time.y;
                float expand = lerp(0.36, 0.86, 1.0 - pow(1.0 - prog, 2.3));
                float ang = atan2(p.y, p.x);

                // 1. Two delicate whisper-thin curving orbital light threads (organic calligraphic arcs)
                float arc1R = expand * (0.78 + 0.055 * sin(ang * 2.0 + t * 2.6 + _Seed));
                float arc1Mask = smoothstep(-0.25, 0.75, sin(ang + t * 2.4 + prog * 3.0 + _Seed));
                float d1 = abs(r - arc1R);
                float thread1 = (exp(-d1 * d1 * 1250.0) * 1.15 + exp(-d1 * d1 * 190.0) * 0.22) * arc1Mask;

                float arc2R = expand * (0.58 + 0.060 * sin(ang * 3.0 - t * 3.1 + _Seed + 1.8));
                float arc2Mask = smoothstep(-0.20, 0.80, sin(ang - t * 2.8 - prog * 2.6 + _Seed + 2.5));
                float d2 = abs(r - arc2R);
                float thread2 = (exp(-d2 * d2 * 1400.0) * 0.95 + exp(-d2 * d2 * 220.0) * 0.18) * arc2Mask;

                // 2. Delicate inner hair-thin light wisp ring
                float d3 = abs(r - expand * 0.38);
                float thread3 = exp(-d3 * d3 * 1600.0) * 0.65 * (1.0 - prog * 0.5);

                // 3. Pinpoint twinkling stardust pearls drifting gently outward
                float2 pRot1 = rot2D(p, prog * 0.85 + t * 0.35) / max(0.35, expand);
                float2 pRot2 = rot2D(p, -prog * 0.65 - t * 0.25) / max(0.35, expand);
                float dots = (sparkleDots(pRot1, 4.8, _Seed) + sparkleDots(pRot2, 7.2, _Seed + 14.3) * 0.85)
                           * smoothstep(0.95, 0.25, r);

                // 4. Tiny crisp starlight glint at center (NOT a thick fog blob)
                float glint = exp(-r * r * 38.0) * (1.0 - prog * 0.55) * 0.95;

                float radFade = smoothstep(0.99, 0.72, r);
                float bright = (thread1 + thread2 * 0.85 + dots * 1.35 + glint) * radFade;
                float soft   = (thread1 * 0.35 + thread2 * 0.35 + thread3 + dots * 0.45) * radFade;
                float total  = (bright + soft) * env;
                if (total <= 0.008) return half4(0, 0, 0, 0);

                // Pure Electric Sky-Blue + Frost Silver (ZERO purple/violet)
                float3 colSkyBlue = float3(0.18, 0.80, 1.00);
                float3 colFrost   = float3(0.94, 0.99, 1.00);

                float3 rgb = lerp(colSkyBlue, colFrost, saturate(bright * 0.82));
                float alpha = saturate(total * 0.94 * IN.color.a);
                return fixed4(rgb * IN.color.rgb, alpha);
            }
        ENDCG
        }
    }
}
