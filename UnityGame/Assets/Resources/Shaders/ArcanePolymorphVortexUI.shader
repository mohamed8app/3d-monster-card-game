// Real-Time GPU Twin-Current Rotating Misty Polymorph Vortex shader for #466 Grand Polymorph.
// Wraps each polymorphed card tightly (compact card-hugging footprint) in TWO spinning helical
// sky-blue & frost-silver currents + rotating ethereal fBm mist shapes + metamorphosis flash (ZERO purple!).
Shader "UI/ArcanePolymorphVortex"
{
    Properties
    {
        [PerRendererData] _MainTex ("Sprite Texture", 2D) = "white" {}
        _Color ("Tint", Color) = (1, 1, 1, 1)
        _Progress ("Morph Progress (0..1)", Range(0, 1)) = 0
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
                float a = 0.52;
                v += a * vnoise(p); p = p * 2.04 + float2(7.3, 13.1); a *= 0.5;
                v += a * vnoise(p); p = p * 2.03 + float2(19.7, 5.9); a *= 0.5;
                v += a * vnoise(p);
                return v;
            }

            float2 rot2D(float2 p, float a)
            {
                float s = sin(a), c = cos(a);
                return float2(p.x * c - p.y * s, p.x * s + p.y * c);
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
                float2 p = (IN.texcoord - 0.5) * 2.0; // -1..1
                float r = length(p);
                if (r >= 0.99) return half4(0, 0, 0, 0);

                float prog = saturate(_Progress);
                float env = smoothstep(0.0, 0.14, prog) * (1.0 - smoothstep(0.68, 1.0, prog));
                if (env <= 0.004) return half4(0, 0, 0, 0);

                float t = _Time.y;
                float ang = atan2(p.y, p.x);

                // Smoothly accelerating spin during metamorphosis (pinches inward at peak morph, then releases!)
                float pinch = 1.0 - 0.28 * sin(prog * 3.14159265);
                float spin  = prog * 7.8 + t * 2.6 + _Seed;

                // 1. TWO Spiraling Luminous Currents wrapping tightly around the card!
                float spiral1 = sin((ang + spin) * 2.0 - r * 7.5);
                float spiral2 = sin((ang - spin * 0.85 + 1.57) * 2.0 + r * 6.5);
                float radialBand = exp(-pow((r - 0.52 * pinch) * 3.4, 2.0));
                float cur1 = pow(saturate(spiral1), 5.0) * radialBand * 1.35;
                float cur2 = pow(saturate(spiral2), 6.0) * exp(-pow((r - 0.36 * pinch) * 4.2, 2.0)) * 1.15;

                // Thin razor-silky core lines riding inside the twin currents
                float arm1 = exp(-pow(1.0 - spiral1, 2.0) * 38.0) * radialBand * 1.25;
                float arm2 = exp(-pow(1.0 - spiral2, 2.0) * 42.0) * exp(-pow((r - 0.36 * pinch) * 4.2, 2.0)) * 1.05;

                // 2. Rotating Ethereal Misty Morph Shapes (swirling cocoon of clouds & phantom wisps!)
                float2 sp1 = rot2D(p, spin * 0.55 + (1.0 - r) * 2.2);
                float2 sp2 = rot2D(p, -spin * 0.42 - (1.0 - r) * 1.6);
                float mistA = fbm3(sp1 * 3.2 + float2(_Seed, -prog * 2.2));
                float mistB = fbm3(sp2 * 4.4 + float2(_Seed + 6.1, prog * 1.8));
                float mistCocoons = smoothstep(0.26, 0.82, mistA * 0.62 + mistB * 0.38)
                                  * exp(-r * r * 2.6) * (0.65 + 0.55 * sin(prog * 3.14159265));

                // 3. Soft Metamorphosis Center Flash right at peak transformation (prog ~ 0.46)
                float morphPeak = exp(-pow((prog - 0.46) * 5.2, 2.0));
                float morphFlash = exp(-r * r * 6.5) * morphPeak * 1.15;
                float morphStar  = (exp(-abs(p.x) * 16.0) * exp(-abs(p.y) * 3.8)
                                 +  exp(-abs(p.y) * 16.0) * exp(-abs(p.x) * 3.8)) * morphPeak * 0.95;

                // 4. Soft circular edge fade (keeps footprint tightly hugging the card, zero square edges)
                float radFade = smoothstep(0.99, 0.66, r);

                float bright = (arm1 + arm2 + morphFlash + morphStar) * radFade * env;
                float misty  = (cur1 * 0.65 + cur2 * 0.65 + mistCocoons * 0.95) * radFade * env;
                float total  = bright + misty;
                if (total <= 0.008) return half4(0, 0, 0, 0);

                // Pure Electric Sky-Blue + Silky Frost Silver (ZERO purple/violet)
                float3 colDeepSky = float3(0.08, 0.48, 0.96);
                float3 colSkyBlue = float3(0.22, 0.84, 1.00);
                float3 colFrost   = float3(0.96, 0.99, 1.00);

                float3 rgb = lerp(colDeepSky, colSkyBlue, saturate(misty * 1.25));
                rgb = lerp(rgb, colFrost, saturate(bright * 0.80));

                float alpha = saturate(total * 0.92 * IN.color.a);
                return fixed4(rgb * IN.color.rgb, alpha);
            }
        ENDCG
        }
    }
}
