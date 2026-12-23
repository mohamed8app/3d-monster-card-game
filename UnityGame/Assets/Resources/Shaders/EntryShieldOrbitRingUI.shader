// True 3D-tilted Orbiting Arcane Ward Ring shader for Summon Arrival Ward (30% Entry Shield).
// Splits cleanly into Back Arc (_HalfMode = 0, behind card) and Front Arc (_HalfMode = 1, in front of card)
// so the monster card sits physically INSIDE the continuously orbiting golden-silver rune ring!
Shader "UI/EntryShieldOrbitRing"
{
    Properties
    {
        [PerRendererData] _MainTex ("Ring Texture", 2D) = "white" {}
        _Color ("Tint", Color) = (1,1,1,1)

        _HalfMode ("Half Mode (0=Back, 1=Front)", Float) = 1
        _TiltRad ("Tilt Radians", Float) = -0.26
        _SquashY ("Perspective Squash Y", Range(0.2, 1.0)) = 0.42
        _SpinSpeed ("Orbit Spin Speed", Float) = 1.35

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
                float4 vertex   : SV_POSITION;
                fixed4 color    : COLOR;
                float2 texcoord : TEXCOORD0;
                float4 worldPosition : TEXCOORD1;
                UNITY_VERTEX_OUTPUT_STEREO
            };

            sampler2D _MainTex;
            fixed4 _Color;
            fixed4 _TextureSampleAdd;
            float4 _ClipRect;
            float4 _MainTex_ST;

            float _HalfMode;
            float _TiltRad;
            float _SquashY;
            float _SpinSpeed;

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
                // Normalized quad coords in [-1, 1]
                float2 p = (IN.texcoord - 0.5) * 2.0;

                // Rotate into tilted ring plane
                float ct = cos(-_TiltRad);
                float st = sin(-_TiltRad);
                float2 tp = float2(p.x * ct - p.y * st, p.x * st + p.y * ct);

                // Partition-of-unity split (Back + Front == 1.0 everywhere) with ZERO early branches before texture sampling!
                // (Branching before tex2D causes DX11 2x2 quad mipmap-derivative spikes -> a 1-2px dark seam line!)
                float seamT = smoothstep(-0.012, 0.012, tp.y);
                float halfMask = (_HalfMode < 0.5) ? seamT : (1.0 - seamT);

                // Un-squash perspective Y to recover true circular ring plane
                float2 cp = float2(tp.x, tp.y / max(0.15, _SquashY));
                float r = length(cp);

                // Smooth outer radial feather so zero thin cutoff line ever appears at the ring's outer edge
                float outerFade = smoothstep(0.94, 0.80, r);

                // Softly fade near the quad boundary so tilted tips never clip against the rect edge
                float quadEdge = min(min(IN.texcoord.x, 1.0 - IN.texcoord.x), min(IN.texcoord.y, 1.0 - IN.texcoord.y));
                float quadFade = smoothstep(0.0, 0.06, quadEdge);

                // Continuous smooth 360-degree orbital rotation around the card!
                float ang = _Time.y * _SpinSpeed;
                float ca = cos(ang);
                float sa = sin(ang);
                float2 rp = float2(cp.x * ca - cp.y * sa, cp.x * sa + cp.y * ca);

                float2 uv = saturate(rp * 0.5 + 0.5);
                // Explicit mip-0 lookup (tex2Dlod) guarantees zero derivative/mipmap seam across the Back/Front equator!
                half4 texCol = tex2Dlod(_MainTex, float4(uv, 0, 0)) + _TextureSampleAdd;

                // Smooth continuous 3D depth shading based on cp.y (zero sudden jump at tp.y == 0!)
                float depthGain = lerp(1.12, 0.78, saturate(cp.y * 0.5 + 0.5));
                half4 col = texCol * IN.color;
                col.rgb *= depthGain;
                col.a *= halfMask * outerFade * quadFade;

                #ifdef UNITY_UI_CLIP_RECT
                col.a *= UnityGet2DClipping(IN.worldPosition.xy, _ClipRect);
                #endif

                #ifdef UNITY_UI_ALPHACLIP
                clip (col.a - 0.001);
                #endif

                return col;
            }
        ENDCG
        }
    }
}
