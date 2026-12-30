// Real-Time GPU Blooming Emerald-Gold Sacred Lotus shader for Alpha Commander & Ally Healing VFX.
// Unfolds two soft overlapping tiers of luminous botanical light petals (inner warm sunlit gold,
// outer velvety emerald green) with gentle breathing radiance (ZERO purple, ZERO stiff beam!).
Shader "UI/AlphaLotusBloom"
{
    Properties
    {
        [PerRendererData] _MainTex ("Sprite Texture", 2D) = "white" {}
        _Color ("Tint", Color) = (1, 1, 1, 1)
        _Progress ("Bloom Progress (0..1)", Range(0, 1)) = 0
        _Sanctuary ("Sanctuary Ward Ring (0..1)", Range(0, 1)) = 0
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
            float _Sanctuary;
            float _Seed;

            // Soft luminous botanical petal tier (N curved pointed petals unfolding smoothly)
            float lotusTier(float r, float ang, float numPetals, float openRadius, float rot)
            {
                float a = ang + rot;
                float lobe = 0.5 + 0.5 * cos(a * numPetals);
                // Smooth pointed lotus petal contour
                float petalEdge = openRadius * (0.34 + 0.66 * pow(lobe, 1.35));
                float fill = (1.0 - smoothstep(petalEdge - 0.14, petalEdge + 0.03, r)) * smoothstep(0.04, 0.22, r);
                float rim  = exp(-pow((r - petalEdge) * 26.0, 2.0)) * (0.45 + 0.55 * lobe);
                // Delicate central vein along each petal
                float vein = pow(lobe, 16.0) * (1.0 - smoothstep(petalEdge * 0.88, petalEdge, r)) * 0.65;
                return fill * 0.42 + rim * 1.10 + vein;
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
                float env = smoothstep(0.0, 0.16, prog) * (1.0 - smoothstep(0.60, 1.0, prog));
                if (env <= 0.004) return half4(0, 0, 0, 0);

                float ang = atan2(p.y, p.x);
                float unfold = 1.0 - pow(1.0 - prog, 2.4);

                // 1. Outer Emerald Lotus Tier (8 velvety emerald-green petals unfolding smoothly)
                float outerOpen = lerp(0.18, 0.86, unfold);
                float outerLotus = lotusTier(r, ang, 8.0, outerOpen, prog * 0.55 + _Seed);

                // 2. Inner Warm Sunlit-Gold Lotus Tier (8 offset petals counter-rotating gently)
                float innerOpen = lerp(0.12, 0.62, unfold);
                float innerLotus = lotusTier(r, ang, 8.0, innerOpen, -prog * 0.48 + 0.3927 + _Seed);

                // 3. Soft warm golden-white heart glow at center of the blooming flower
                float heartGlow = exp(-r * r * 11.0) * (0.95 - prog * 0.35);
                float softMist  = exp(-r * r * 2.8) * 0.36;

                // 4. Optional double-petal Sanctuary Ward Halo (#182 Chalice of Plenty)
                float wardRing = 0.0;
                if (_Sanctuary > 0.01)
                {
                    float wR = lerp(0.55, 0.88, unfold);
                    float dW = abs(r - wR);
                    wardRing = (exp(-(dW * dW) / 0.00055) * 1.25 + exp(-(dW * dW) / 0.008) * 0.35) * _Sanctuary;
                }

                float radFade = smoothstep(0.99, 0.72, r);
                float emeraldPart = (outerLotus * 0.95 + softMist) * radFade * env;
                float goldPart    = (innerLotus * 1.05 + heartGlow + wardRing) * radFade * env;
                float total       = emeraldPart + goldPart;
                if (total <= 0.008) return half4(0, 0, 0, 0);

                // Pure Emerald Green + Warm Sunlit Gold (ZERO purple/violet)
                float3 colEmerald  = float3(0.10, 0.88, 0.52);
                float3 colWarmGold = float3(1.00, 0.86, 0.38);
                float3 colSunWhite = float3(1.00, 0.98, 0.88);

                float goldRatio = saturate(goldPart / max(0.05, total));
                float3 rgb = lerp(colEmerald, colWarmGold, goldRatio);
                rgb = lerp(rgb, colSunWhite, saturate((heartGlow + innerLotus * 0.45) * 0.65));

                float alpha = saturate(total * 0.92 * IN.color.a);
                return fixed4(rgb * IN.color.rgb, alpha);
            }
        ENDCG
        }
    }
}
