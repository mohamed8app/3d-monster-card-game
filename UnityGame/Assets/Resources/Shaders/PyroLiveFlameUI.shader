// Live Animated Fire & Organic Ember Erosion shader for Pyro Spell VFX.
// Turns hand-painted fire/explosion/wave/meteor textures into living, writhing combustion with
// multi-octave UV heat-turbulence, HDR incandescent core boost, and jagged fire dissolve (zero static sticker look!).
Shader "UI/PyroLiveFlame"
{
    Properties
    {
        [PerRendererData] _MainTex ("Sprite Texture", 2D) = "white" {}
        _Color ("Tint", Color) = (1,1,1,1)

        _Dissolve ("Organic Fire Erosion", Range(0, 1)) = 0
        _DistortAmp ("Heat Turbulence", Range(0, 0.15)) = 0.032
        _FlowSpeed ("Flame Scroll Speed", Float) = 3.2
        _FlowDir ("Flow Direction (XY)", Vector) = (0, -1, 0, 0)
        _HeatBoost ("Incandescent Core Boost", Range(0, 2.5)) = 0.85
        _Seed ("Random Seed", Float) = 0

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
        Blend SrcAlpha OneMinusSrcAlpha
        ColorMask [_ColorMask]

        Pass
        {
            Name "Default"
        CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma target 3.0

            #include "UnityCG.cginc"
            #include "UnityUI.cginc"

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

            sampler2D _MainTex;
            fixed4 _Color;
            fixed4 _TextureSampleAdd;
            float4 _MainTex_ST;

            float _Dissolve;
            float _DistortAmp;
            float _FlowSpeed;
            float4 _FlowDir;
            float _HeatBoost;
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
                float a = hash21(i);
                float b = hash21(i + float2(1.0, 0.0));
                float c = hash21(i + float2(0.0, 1.0));
                float d = hash21(i + float2(1.0, 1.0));
                return lerp(lerp(a, b, f.x), lerp(c, d, f.x), f.y);
            }

            float fbm3(float2 p)
            {
                float v = 0.0;
                float amp = 0.52;
                v += amp * vnoise(p); p = p * 2.08 + float2(7.1, 13.7); amp *= 0.5;
                v += amp * vnoise(p); p = p * 2.05 + float2(19.3, 5.4); amp *= 0.5;
                v += amp * vnoise(p);
                return v;
            }

            v2f vert(appdata_t v)
            {
                v2f OUT;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(OUT);
                OUT.vertex = UnityObjectToClipPos(v.vertex);
                OUT.texcoord = TRANSFORM_TEX(v.texcoord, _MainTex);
                OUT.color = v.color * _Color;
                return OUT;
            }

            fixed4 frag(v2f IN) : SV_Target
            {
                float2 uv = IN.texcoord;
                float t = _Time.y * _FlowSpeed;
                float2 flow = _FlowDir.xy * t;

                // Protect outer edge from clipping while distorting interior flames vigorously
                float2 edgeFade2 = smoothstep(0.0, 0.14, uv) * smoothstep(0.0, 0.14, 1.0 - uv);
                float edgeMask = edgeFade2.x * edgeFade2.y;

                float nx = fbm3(uv * 5.2 + flow + float2(_Seed, 3.1)) - 0.5;
                float ny = fbm3(uv * 5.2 + flow + float2(_Seed + 11.7, 8.9)) - 0.5;
                float2 warpedUV = uv + float2(nx, ny) * (_DistortAmp * edgeMask);

                half4 col = (tex2D(_MainTex, warpedUV) + _TextureSampleAdd) * IN.color;
                if (col.a <= 0.002) return half4(0, 0, 0, 0);

                // Animated live flicker & incandescent hot-core luminance boost
                float lum = dot(col.rgb, float3(0.299, 0.587, 0.114));
                float flicker = 0.88 + 0.24 * vnoise(uv * 9.0 + flow * 1.4 + _Seed);
                float hotCore = smoothstep(0.42, 0.92, lum);
                col.rgb += float3(1.0, 0.72, 0.28) * hotCore * (_HeatBoost * 0.55) * flicker;

                // Organic jagged combustion dissolve (melts away into bright embers instead of ghosting!)
                if (_Dissolve > 0.001)
                {
                    float erodeNoise = fbm3(uv * 7.5 + flow * 0.55 + float2(_Seed * 1.9, 4.3));
                    // Brighter fire core lingers slightly longer than outer dark smoke/edges
                    float field = erodeNoise * 0.72 + lum * 0.28;
                    float cut = lerp(-0.08, 1.08, _Dissolve);
                    float d = field - cut;
                    float mask = smoothstep(0.0, 0.09, d);
                    col.a *= mask;

                    // Incandescent molten ember rim right along the dissolving fire edges
                    float rim = (1.0 - smoothstep(0.0, 0.14, d)) * smoothstep(-0.02, 0.05, d);
                    col.rgb += float3(1.0, 0.52, 0.10) * rim * 1.15;
                }

                return col;
            }
        ENDCG
        }
    }
}
