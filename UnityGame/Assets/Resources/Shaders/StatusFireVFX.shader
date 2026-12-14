// Realistic animated dark-fantasy fire shader for card Burn status VFX.
// Renders a photographic flame texture with organic upward turbulence anchored at the base,
// layered with rising sparkling embers and hot core flicker.
Shader "UI/StatusFireVFX"
{
    Properties
    {
        [PerRendererData] _MainTex ("Flame Texture", 2D) = "white" {}
        _EmbersTex ("Embers Texture", 2D) = "black" {}
        _Color ("Tint", Color) = (1,1,1,1)
        _Speed ("Flame Speed", Range(0.2, 4.0)) = 1.65
        _Turbulence ("Flame Sway", Range(0.0, 0.12)) = 0.045
        _Intensity ("Glow Intensity", Range(0.5, 2.5)) = 1.35
        _EmberIntensity ("Ember Intensity", Range(0.0, 2.5)) = 1.15
        _PhaseOffset ("Phase Offset", Float) = 0.0

        _StencilComp ("Stencil Comparison", Float) = 8
        _Stencil ("Stencil ID", Float) = 0
        _StencilOp ("Stencil Operation", Float) = 0
        _StencilWriteMask ("Stencil Write Mask", Float) = 255
        _StencilReadMask ("Stencil Read Mask", Float) = 255
        _ColorMask ("Color Mask", Float) = 15
        [Toggle(UNITY_UI_ALPHACLIP)] _UseUIAlphaClip ("Use Alpha Clip", Float) = 0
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
        // Premultiplied-style additive-friendly blend: preserves rich crimson/orange body AND bright luminous fire
        Blend One OneMinusSrcAlpha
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

            #pragma multi_compile_local _ UNITY_UI_CLIP_RECT
            #pragma multi_compile_local _ UNITY_UI_ALPHACLIP

            struct appdata_t
            {
                float4 vertex   : POSITION;
                float4 color    : COLOR;
                float2 texcoord : TEXCOORD0;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };

            struct v2f
            {
                float4 vertex        : SV_POSITION;
                fixed4 color         : COLOR;
                float2 texcoord      : TEXCOORD0;
                float4 worldPosition : TEXCOORD1;
                UNITY_VERTEX_OUTPUT_STEREO
            };

            sampler2D _MainTex;
            sampler2D _EmbersTex;
            fixed4 _Color;
            float _Speed;
            float _Turbulence;
            float _Intensity;
            float _EmberIntensity;
            float _PhaseOffset;
            float4 _ClipRect;
            float4 _MainTex_ST;

            v2f vert(appdata_t v)
            {
                v2f OUT;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(OUT);
                OUT.worldPosition = v.vertex;
                OUT.vertex = UnityObjectToClipPos(OUT.worldPosition);
                OUT.texcoord = TRANSFORM_TEX(v.texcoord, _MainTex);
                OUT.color = v.color * _Color;
                return OUT;
            }

            fixed4 frag(v2f IN) : SV_Target
            {
                float2 uv = IN.texcoord;
                float t = _Time.y * _Speed + _PhaseOffset;

                // Height factor: 0 at base of flame, 1 at tips (flames sway more at the top!)
                float h = saturate((uv.y - 0.12) / 0.78);
                float h2 = h * h;

                // Primary organic flame wave (multi-frequency upward licking)
                float swayX =
                    sin(uv.y * 8.5 - t * 5.2) * 0.55 +
                    sin(uv.y * 15.0 - t * 8.7 + uv.x * 4.0) * 0.30 +
                    cos(uv.y * 23.0 - t * 12.1) * 0.15;

                float stretchY =
                    sin(uv.x * 10.0 - t * 6.4) * 0.45 +
                    cos(uv.y * 12.0 - t * 9.3) * 0.55;

                float2 flameUV1 = uv;
                flameUV1.x += swayX * _Turbulence * (0.25 + h2 * 1.15);
                flameUV1.y += stretchY * (_Turbulence * 0.45) * h;

                // Secondary counter-flicker layer for lush living fire depth
                float2 flameUV2 = uv;
                flameUV2.x = 1.0 - flameUV2.x; // mirror horizontally for asymmetric richness
                flameUV2.x -= sin(uv.y * 11.0 - t * 7.1 + 1.7) * _Turbulence * (0.2 + h * 0.9);
                flameUV2.y -= 0.03 * sin(t * 4.8 + uv.x * 6.0) * h;

                // Edge fade mask so distorted UVs never touch texture borders
                float2 edge = smoothstep(0.02, 0.12, flameUV1) * smoothstep(0.02, 0.12, 1.0 - flameUV1);
                float edgeMask = edge.x * edge.y;

                fixed4 f1 = tex2D(_MainTex, saturate(flameUV1));
                fixed4 f2 = tex2D(_MainTex, saturate(flameUV2));

                // Combine primary and secondary flame with subtle breathing flicker
                float flicker = 0.92 + 0.10 * sin(t * 9.7) + 0.05 * cos(t * 17.3);
                fixed3 flameRGB = max(f1.rgb, f2.rgb * 0.62) + (f1.rgb * f2.rgb * 0.55);
                flameRGB *= _Intensity * flicker * edgeMask;

                float flameAlpha = saturate(max(f1.a, f2.a * 0.65) * edgeMask);

                // Rising sparkling embers layer (two staggered rising passes)
                float2 emberUV1 = float2(
                    uv.x + sin(t * 2.4 + uv.y * 6.0) * 0.035,
                    frac(uv.y - t * 0.38)
                );
                float2 emberUV2 = float2(
                    1.0 - uv.x + cos(t * 1.9 + uv.y * 5.0) * 0.03,
                    frac(uv.y - t * 0.26 + 0.47)
                );
                // Soft vertical & horizontal fade for embers so they appear out of the flame and fade at top
                float emberMask = smoothstep(0.06, 0.25, uv.y) * smoothstep(0.98, 0.62, uv.y)
                                * smoothstep(0.05, 0.22, uv.x) * smoothstep(0.95, 0.78, uv.x);

                fixed3 e1 = tex2D(_EmbersTex, emberUV1).rgb;
                fixed3 e2 = tex2D(_EmbersTex, emberUV2).rgb;
                float twinkle = 0.78 + 0.22 * sin(t * 14.0 + uv.y * 20.0);
                fixed3 emberRGB = (e1 + e2 * 0.7) * _EmberIntensity * emberMask * twinkle;

                fixed3 finalRGB = (flameRGB + emberRGB) * IN.color.rgb * IN.color.a;
                // Keep alpha slightly lower than luminance so fire glows additively while preserving rich orange body
                fixed finalA = saturate(flameAlpha * 0.82 * IN.color.a);

                #ifdef UNITY_UI_CLIP_RECT
                float clipFactor = UnityGet2DClipping(IN.worldPosition.xy, _ClipRect);
                finalRGB *= clipFactor;
                finalA *= clipFactor;
                #endif

                #ifdef UNITY_UI_ALPHACLIP
                clip(finalA - 0.001);
                #endif

                return fixed4(finalRGB, finalA);
            }
        ENDCG
        }
    }
}
