// Real-Time GPU Falling Astral Shooting-Star / Starfall Comet shader for #461 Starfall Volley.
// Renders a razor-bright 4-point frost-silver star head + sleek tapering sky-blue starlight tail
// + twinkling micro-stardust along the wake (ZERO thick blobs, ZERO black soot, ZERO purple!).
Shader "UI/ArcaneStarfallComet"
{
    Properties
    {
        [PerRendererData] _MainTex ("Sprite Texture", 2D) = "white" {}
        _Color ("Tint", Color) = (1, 1, 1, 1)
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
            float _Seed;

            float hash21(float2 p)
            {
                p = frac(p * float2(127.1, 311.7));
                p += dot(p, p + 34.23);
                return frac(p.x * p.y);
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
                float t = _Time.y;

                // Bright 4-point star head positioned at (0.84, 0.50), sleek tail streaming back to x = 0.02
                float2 head = float2(0.84, 0.50);
                float2 dh = (uv - head) * float2(1.9, 1.0);
                float hDist = length(dh);

                float starCore = exp(-hDist * hDist * 75.0) * 1.55;
                float starHalo = exp(-hDist * hDist * 14.0) * 0.65;
                float starCross = (exp(-abs(dh.x) * 32.0) * exp(-abs(dh.y) * 6.5)
                                +  exp(-abs(dh.y) * 28.0) * exp(-abs(dh.x) * 7.5)) * 1.15;

                // Sleek needle-fine tapering starlight tail behind the head
                float along = saturate((head.x - uv.x) / 0.80);
                float dy = abs(uv.y - 0.50);
                float tailMask = step(uv.x, head.x + 0.02) * smoothstep(0.0, 0.10, uv.x);
                float halfW = lerp(0.055, 0.006, pow(along, 0.65));
                float tailCore = exp(-(dy * dy) / max(0.00004, halfW * halfW * 0.22)) * pow(1.0 - along, 1.15) * tailMask * 1.20;
                float tailGlow = exp(-(dy * dy) / max(0.00035, halfW * halfW * 2.2))  * pow(1.0 - along, 1.40) * tailMask * 0.45;

                // Subtle pinpoint stardust glints trailing in the wake
                float2 g = float2(uv.x * 22.0 - t * 9.0 + _Seed, (uv.y - 0.5) * 9.0 + _Seed);
                float2 id = floor(g);
                float2 f = frac(g) - 0.5;
                float rnd = hash21(id + _Seed);
                float spark = step(0.68, rnd) * exp(-dot(f, f) * 70.0) * tailMask * exp(-dy * dy * 42.0) * (1.0 - along * 0.7);

                float edgeFade = smoothstep(0.0, 0.06, uv.x) * smoothstep(1.0, 0.94, uv.x)
                               * smoothstep(0.0, 0.08, uv.y) * smoothstep(1.0, 0.92, uv.y);

                float bright = (starCore + starCross + tailCore + spark * 1.2) * edgeFade;
                float aura   = (starHalo + tailGlow) * edgeFade;
                float total  = bright + aura;
                if (total <= 0.008) return half4(0, 0, 0, 0);

                // Pure Frost Silver + Electric Sky-Blue (ZERO purple/violet)
                float3 colSkyBlue = float3(0.18, 0.82, 1.00);
                float3 colFrost   = float3(0.96, 0.99, 1.00);

                float3 rgb = lerp(colSkyBlue, colFrost, saturate(bright * 0.80));
                float alpha = saturate(total * 0.95 * IN.color.a);
                return fixed4(rgb * IN.color.rgb, alpha);
            }
        ENDCG
        }
    }
}
