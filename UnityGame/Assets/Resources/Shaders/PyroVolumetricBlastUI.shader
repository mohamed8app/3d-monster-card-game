// Clean, Crisp, Luminous Additive GPU Fiery Impact Burst shader (ZERO black soot, ZERO red circle!).
// Renders a surgical AAA card-game fire detonation:
//   1. Brief crisp incandescent white-gold star-flash at impact center
//   2. Refined radial flame tongues & delicate hot flare streaks expanding cleanly
//   3. Pure additive firelight dissipation — never muddy, never covers neighboring cards
Shader "UI/PyroVolumetricBlast"
{
    Properties
    {
        [PerRendererData] _MainTex ("Sprite Texture", 2D) = "white" {}
        _Color ("Tint", Color) = (1, 1, 1, 1)
        _Progress ("Explosion Progress", Range(0, 1)) = 0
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
                v += a * vnoise(p); p = p * 2.11 + float2(7.3, 13.1); a *= 0.5;
                v += a * vnoise(p); p = p * 2.06 + float2(19.7, 5.9); a *= 0.5;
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
                float2 p = IN.texcoord * 2.0 - 1.0;
                float r = length(p);
                if (r > 0.99) return half4(0, 0, 0, 0);

                float prog = saturate(_Progress);
                float expand = 1.0 - pow(1.0 - prog, 2.8);
                float2 dir = r > 0.001 ? (p / r) : float2(0.0, 1.0);

                // 1) Crisp radial flame streaks (seamless polar direction, breaks circular look cleanly)
                float angNoise = fbm3(dir * 3.8 + float2(_Seed, _Seed * 0.67) - dir * prog * 1.4);
                float fineRays = fbm3(dir * 7.5 - float2(_Seed * 0.5, prog * 2.2));
                float rayMask = pow(saturate(fineRays * 1.15 - 0.18), 2.0);

                // 2) Expanding hollowing fire-petal crown (crisp outer fire, clean open center as it fades)
                float ringRadius = lerp(0.10, 0.64, expand);
                float petalOffset = (angNoise - 0.45) * 0.34;
                float dRing = abs(r - (ringRadius + petalOffset));
                float flameCrown = exp(-dRing * dRing * lerp(26.0, 12.0, prog)) * lerp(0.55, 1.25, angNoise);

                // 3) Outward shooting sharp ember rays (0..0.65)
                float rayEnv = (1.0 - smoothstep(0.18, 0.68, prog)) * smoothstep(0.04, 0.20, r) * (1.0 - smoothstep(0.42, 0.92, r));
                float sharpRays = rayMask * rayEnv * 0.95;

                // 4) Brief crisp incandescent impact flash (0..0.28)
                float coreFlash = (1.0 - smoothstep(0.0, 0.28, prog)) * exp(-r * r * 11.0) * 1.35;

                // Soft dissolve into fine luminous wisps (zero dark soot!)
                float fadeOut = (1.0 - smoothstep(0.35, 1.0, prog));
                float edgeGuard = 1.0 - smoothstep(0.84, 0.99, r);

                float intensity = (flameCrown * fadeOut * 0.85 + sharpRays + coreFlash) * edgeGuard;
                if (intensity <= 0.008) return half4(0, 0, 0, 0);

                // Pure clean luminous firelight palette (amber -> vivid gold-orange -> crisp white core)
                float3 colAmber  = float3(0.96, 0.28, 0.03);
                float3 colOrange = float3(1.00, 0.58, 0.10);
                float3 colGold   = float3(1.00, 0.88, 0.38);
                float3 colWhite  = float3(1.00, 0.98, 0.88);

                float h = saturate(intensity * 0.92 + coreFlash * 0.5);
                float3 rgb = lerp(colAmber, colOrange, smoothstep(0.10, 0.42, h));
                rgb = lerp(rgb, colGold, smoothstep(0.40, 0.72, h));
                rgb = lerp(rgb, colWhite, smoothstep(0.72, 0.98, h));

                float envIn = smoothstep(0.0, 0.05, prog);
                float alpha = saturate(intensity * envIn * 0.92 * IN.color.a);
                return fixed4(rgb * IN.color.rgb, alpha);
            }
        ENDCG
        }
    }
}
