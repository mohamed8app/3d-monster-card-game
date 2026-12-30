// Pure 90-degree Top-Down Battlefield Ground Seal Shader (modeled on env_air_3.mp4 ground integration).
// Key optical cues that anchor the seal physically onto the distant arena floor:
// 1. Crisp etched glowing core + wide soft ground-bounce light spill illuminating surrounding terrain.
// 2. Procedural fine terrain-grain occlusion (subtle rocky/dusty breakup so the seal looks etched into real ground, not a smooth digital sticker).
// 3. Luminance-keyed additive blending (zero dark edges, zero white-wash).
// 4. Smooth feathered 360-degree radial inscription reveal (_Reveal 0..1) + clean native-color ending flash (_Flash 0..1).
Shader "UI/CovenantGroundSeal"
{
    Properties
    {
        [PerRendererData] _MainTex ("Sprite Texture", 2D) = "white" {}
        _Color ("Tint", Color) = (1,1,1,1)
        _Reveal ("Radial Reveal (0..1)", Range(0, 1)) = 1
        _RevealSoftness ("Reveal Edge Softness", Range(0.01, 0.25)) = 0.08
        _LumaCutLow ("Dark Key Low", Range(0, 0.5)) = 0.08
        _LumaCutHigh ("Dark Key High", Range(0.05, 0.8)) = 0.28
        _Flash ("Ending Flash Surge", Range(0, 1)) = 0
        _Shimmer ("Living Shimmer Amount", Range(0, 0.5)) = 0.07
        _SoftCircleEdge ("Radial Vignette Softness", Range(0.0, 0.35)) = 0.08
        _GroundBloomRadius ("Ground Bounce Halo Radius", Range(0.0, 0.025)) = 0.012
        _GroundBloomStrength ("Ground Bounce Halo Strength", Range(0.0, 1.0)) = 0.42
        _TerrainGrain ("Terrain Grain Breakup", Range(0.0, 0.6)) = 0.30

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
            "CanUseSpriteAtlas"="True"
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
            #pragma target 2.0

            #include "UnityCG.cginc"
            #include "UnityUI.cginc"

            struct appdata_t
            {
                float4 vertex   : POSITION;
                float4 color    : COLOR;
                float2 texcoord : TEXCOORD0;
            };

            struct v2f
            {
                float4 vertex   : SV_POSITION;
                fixed4 color    : COLOR;
                float2 texcoord : TEXCOORD0;
            };

            sampler2D _MainTex;
            fixed4 _Color;
            float _Reveal;
            float _RevealSoftness;
            float _LumaCutLow;
            float _LumaCutHigh;
            float _Flash;
            float _Shimmer;
            float _SoftCircleEdge;
            float _GroundBloomRadius;
            float _GroundBloomStrength;
            float _TerrainGrain;

            // Fast 2D procedural rocky terrain-grain noise so the glowing lines break up naturally over dirt & stone
            float hash21(float2 p)
            {
                p = frac(p * float2(123.34, 456.21));
                p += dot(p, p + 45.32);
                return frac(p.x * p.y);
            }

            float valueNoise(float2 p)
            {
                float2 i = floor(p);
                float2 f = frac(p);
                f = f * f * (3.0 - 2.0 * f);
                float a = hash21(i);
                float b = hash21(i + float2(1.0, 0.0));
                float c = hash21(i + float2(0.0, 1.0));
                float d = hash21(i + float2(1.0, 1.0));
                return lerp(lerp(a, b, f.x), lerp(c, d, f.x), f.y);
            }

            v2f vert(appdata_t v)
            {
                v2f o;
                o.vertex = UnityObjectToClipPos(v.vertex);
                o.texcoord = v.texcoord;
                o.color = v.color * _Color;
                return o;
            }

            fixed4 frag(v2f i) : SV_Target
            {
                float2 uv = i.texcoord;

                // 1. Crisp etched core (tiny 1px softness so it doesn't alias harshly)
                float s = 0.0014;
                half4 core = tex2D(_MainTex, uv) * 0.56
                           + (tex2D(_MainTex, uv + float2( s, 0)) + tex2D(_MainTex, uv + float2(-s, 0))
                            + tex2D(_MainTex, uv + float2( 0, s)) + tex2D(_MainTex, uv + float2( 0,-s))) * 0.11;

                // 2. Wide soft ground-bounce light spill (like the soft turquoise ground glow in env_air_3.mp4!)
                float r = _GroundBloomRadius;
                float rd = r * 0.7071;
                half4 bloom = (tex2D(_MainTex, uv + float2( r,  0)) + tex2D(_MainTex, uv + float2(-r,  0))
                             + tex2D(_MainTex, uv + float2( 0,  r)) + tex2D(_MainTex, uv + float2( 0, -r))
                             + tex2D(_MainTex, uv + float2( rd, rd)) + tex2D(_MainTex, uv + float2(-rd, rd))
                             + tex2D(_MainTex, uv + float2( rd,-rd)) + tex2D(_MainTex, uv + float2(-rd,-rd))) * 0.125;

                // Luminance keys for core and ground-bounce halo
                float corePeak = max(core.r, max(core.g, core.b));
                float coreKey = smoothstep(_LumaCutLow, _LumaCutHigh, corePeak);

                float bloomPeak = max(bloom.r, max(bloom.g, bloom.b));
                float bloomKey = smoothstep(_LumaCutLow * 0.5, _LumaCutHigh * 1.1, bloomPeak);

                // 3. Multi-scale rocky/dusty terrain grain occlusion so the light sits IN the dirt & cracks
                float nCoarse = valueNoise(uv * 28.0);
                float nFine   = valueNoise(uv * 85.0);
                float terrainOcc = lerp(1.0, 0.55 + 0.65 * (nCoarse * 0.6 + nFine * 0.4), _TerrainGrain * (1.0 - _Flash * 0.5));

                // Pure 90-degree top-down polar coordinates (angle 0 at top, clockwise 0..1)
                float2 p = uv - float2(0.5, 0.5);
                float dist = length(p) * 2.0;
                float ang = atan2(p.x, p.y);
                float ang01 = frac(ang / 6.2831853 + 1.0);

                // Smooth feathered 360-degree radial inscription with a soft glowing leading tip
                float rev = _Reveal;
                float edgeMask = 1.0;
                float leadHot = 0.0;
                if (rev < 0.999)
                {
                    float soft = max(0.01, _RevealSoftness);
                    float prog = rev * (1.0 + soft);
                    edgeMask = 1.0 - smoothstep(prog - soft, prog, ang01);
                    float tipDist = abs(ang01 - (prog - soft * 0.5));
                    leadHot = exp(-tipDist * 28.0) * smoothstep(0.02, 0.12, rev) * (1.0 - smoothstep(0.92, 1.0, rev));
                }

                float outerSoft = 1.0 - smoothstep(1.0 - _SoftCircleEdge, 1.0, dist);

                // Subtle organic living shimmer
                float wave = sin(dist * 10.0 - _Time.y * 3.8 + ang * 2.0) * 0.5 + 0.5;
                float shimmerBoost = 1.0 + (wave - 0.5) * 2.0 * _Shimmer;

                // Combine crisp terrain-broken etched core + wide soft ground-bounce halo (zero white-wash!)
                float energyBoost = 1.0 + _Flash * 0.58 + leadHot * 0.35;
                half3 coreRgb = core.rgb * coreKey * terrainOcc;
                half3 haloRgb = bloom.rgb * bloomKey * _GroundBloomStrength * (0.85 + 0.30 * nCoarse);
                half3 combinedRgb = (coreRgb + haloRgb) * shimmerBoost * energyBoost;

                float combinedAlpha = saturate(max(coreKey * terrainOcc, bloomKey * _GroundBloomStrength * 0.9))
                                    * edgeMask * outerSoft * core.a * i.color.a * (1.0 + _Flash * 0.28 + leadHot * 0.18);

                return fixed4(combinedRgb * i.color.rgb, saturate(combinedAlpha));
            }
        ENDCG
        }
    }
}
