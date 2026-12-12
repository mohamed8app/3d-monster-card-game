Shader "UI/BlackKeyOverlay"
{
    Properties
    {
        [PerRendererData] _MainTex ("Sprite Texture", 2D) = "white" {}
        _Color ("Tint", Color) = (1,1,1,1)
        _EdgeStart ("Elliptical Vignette Start", Range(0.2, 1.0)) = 0.55
        _EdgeEnd ("Elliptical Vignette End", Range(0.5, 1.3)) = 0.98
        _MinVeilAlpha ("Light Background Veil", Range(0.0, 1.0)) = 0.26
        _CornerSoft ("Edge Darkness Blend", Range(0.0, 1.0)) = 1.0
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

        Cull Off
        Lighting Off
        ZWrite Off
        ZTest [unity_GUIZTestMode]
        Blend SrcAlpha OneMinusSrcAlpha

        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"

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
            float _EdgeStart;
            float _EdgeEnd;
            float _MinVeilAlpha;

            v2f vert(appdata_t IN)
            {
                v2f OUT;
                OUT.vertex = UnityObjectToClipPos(IN.vertex);
                OUT.texcoord = IN.texcoord;
                OUT.color = IN.color * _Color;
                return OUT;
            }

            fixed4 frag(v2f IN) : SV_Target
            {
                fixed4 c = tex2D(_MainTex, IN.texcoord);
                float2 uv = IN.texcoord * 2.0 - 1.0;
                // Smooth radial vignette fading the outer video edges seamlessly into the light 22% dimmed battlefield.
                // Pure-black video pixels are kept as a translucent 26% veil so cards/board stay visible underneath,
                // while all lit VFX subjects stay at 100% original crisp HD colors and opacity.
                float ellip = 1.0 - smoothstep(_EdgeStart, _EdgeEnd, length(uv));
                float lum = max(c.r, max(c.g, c.b));
                float contentAlpha = smoothstep(0.03, 0.16, lum);
                float veilAlpha = lerp(_MinVeilAlpha, 1.0, contentAlpha);

                fixed4 outCol;
                outCol.rgb = c.rgb * IN.color.rgb;
                outCol.a = c.a * veilAlpha * ellip * IN.color.a;
                return outCol;
            }
            ENDCG
        }
    }
}
