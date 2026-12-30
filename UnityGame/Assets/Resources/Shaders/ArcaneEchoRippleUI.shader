// Real-Time GPU Ethereal Misty Echo Ripples & Phantom Starlight Shapes shader for Arcane Copy / Echo Spells.
// Combines hair-thin cascading concentric echo rings with soft swirling fBm starlight mist,
// delicate floating phantom star-petals, and twinkling pinpoint frost dust (ZERO purple!).
Shader "UI/ArcaneEchoRipple"
{
    Properties
    {
        [PerRendererData] _MainTex ("Sprite Texture", 2D) = "white" {}
        _Color ("Tint", Color) = (1, 1, 1, 1)
        _Progress ("Echo Progress (0..1)", Range(0, 1)) = 0
        _Rings ("Echo Ring Count (2..3)", Float) = 3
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
            float _Rings;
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

            float echoRing(float r, float ang, float p, float delay, float phaseOff)
            {
                float lp = saturate((p - delay) / max(0.001, 1.0 - delay));
                if (lp <= 0.001 || lp >= 0.999) return 0.0;
                float env = smoothstep(0.0, 0.12, lp) * (1.0 - smoothstep(0.50, 1.0, lp));
                float rad = lerp(0.06, 0.88, 1.0 - pow(1.0 - lp, 2.2));
                float shimmer = 0.78 + 0.28 * sin(ang * 4.0 + _Time.y * 5.0 + phaseOff);
                float d = abs(r - rad);
                float thinCore = exp(-(d * d) / 0.00028) * 1.18;
                float softRim  = exp(-(d * d) / 0.0038) * 0.30;
                return (thinCore + softRim) * shimmer * env;
            }

            fixed4 frag(v2f IN) : SV_Target
            {
                float2 p = (IN.texcoord - 0.5) * 2.0; // -1..1
                float r = length(p);
                if (r >= 0.99) return half4(0, 0, 0, 0);

                float prog = saturate(_Progress);
                float t = _Time.y;
                float ang = atan2(p.y, p.x);
                float globalEnv = smoothstep(0.0, 0.14, prog) * (1.0 - smoothstep(0.52, 1.0, prog));

                // 1. Cascading hair-thin concentric liquid-starlight echo ripples
                float r1 = echoRing(r, ang, prog, 0.00, _Seed);
                float r2 = echoRing(r, ang, prog, 0.18, _Seed + 2.1) * 0.85;
                float r3 = (_Rings > 2.5) ? echoRing(r, ang, prog, 0.34, _Seed + 4.3) * 0.72 : 0.0;

                // 2. Soft swirling translucent starlight mist breathing inside the echo
                float2 sp = rot2D(p, (1.0 - r) * 1.1 + prog * 1.2 + t * 0.5);
                float mist = fbm3(sp * 3.0 + float2(_Seed, -prog * 1.3));
                float mistGlow = smoothstep(0.28, 0.84, mist) * exp(-r * r * 3.2) * 0.44 * globalEnv;

                // 3. Delicate misty phantom star-petals / spectral diamond wisps floating gently outward
                float petalExpand = lerp(0.14, 0.62, 1.0 - pow(1.0 - prog, 2.0));
                float petalAng = ang + prog * 0.85 + _Seed;
                float petalWave = pow(max(0.0, cos(petalAng * 4.0)), 6.0);
                float petalBand = exp(-pow((r - petalExpand) * 7.5, 2.0));
                float phantomPetals = petalWave * petalBand * (0.55 + 0.45 * mist) * 0.72 * globalEnv;

                // Secondary smaller counter-rotating ethereal petals
                float petalAng2 = ang - prog * 0.75 + 0.39 + _Seed;
                float petalWave2 = pow(max(0.0, cos(petalAng2 * 4.0)), 8.0);
                float petalBand2 = exp(-pow((r - petalExpand * 0.62) * 9.5, 2.0));
                float phantomPetals2 = petalWave2 * petalBand2 * 0.55 * globalEnv;

                // 4. Soft frost-silver center star glint + subtle misty halo
                float centerEnv = smoothstep(0.0, 0.10, prog) * (1.0 - smoothstep(0.38, 0.88, prog));
                float starGlint = (exp(-abs(p.x) * 18.0) * exp(-abs(p.y) * 4.2)
                                +  exp(-abs(p.y) * 18.0) * exp(-abs(p.x) * 4.2)) * 0.72 * centerEnv;
                float coreMist  = exp(-r * r * 14.0) * 0.52 * centerEnv;

                float radFade = smoothstep(0.99, 0.68, r);
                float bright = (r1 + r2 + r3 + starGlint + phantomPetals * 0.65) * radFade;
                float soft   = (mistGlow + phantomPetals * 0.55 + phantomPetals2 + coreMist) * radFade;
                float total  = bright + soft;
                if (total <= 0.008) return half4(0, 0, 0, 0);

                // Pure Electric Sky-Blue + Frost Silver (ZERO purple/violet)
                float3 colDeepSky = float3(0.08, 0.46, 0.94);
                float3 colSkyBlue = float3(0.20, 0.82, 1.00);
                float3 colFrost   = float3(0.95, 0.99, 1.00);

                float3 rgb = lerp(colDeepSky, colSkyBlue, saturate(soft * 1.4));
                rgb = lerp(rgb, colFrost, saturate(bright * 0.76));

                float alpha = saturate(total * 0.90 * IN.color.a);
                return fixed4(rgb * IN.color.rgb, alpha);
            }
        ENDCG
        }
    }
}
