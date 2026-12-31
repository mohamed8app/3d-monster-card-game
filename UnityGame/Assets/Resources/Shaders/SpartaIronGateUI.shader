// Sparta Group #2 Signature Shader: Forged-Steel Portcullis / Iron Siege Gate.
// Vertical beveled steel bars with frosted spear-tips, riveted horizontal crossbars,
// and curling cold-steel mist slamming over opponent's Hand Bar or Draw Deck.
Shader "UI/SpartaIronGate"
{
    Properties
    {
        _MainTex ("Texture", 2D) = "white" {}
        _Progress ("Progress", Range(0, 1)) = 0
        _BarCount ("Vertical Bar Count", Float) = 9.0
        _FlipY ("Flip Vertical (0=Drop Down, 1=Rise Up)", Float) = 0.0
        _Seed ("Seed", Float) = 1.0
    }

    SubShader
    {
        Tags { "Queue"="Transparent" "IgnoreProjector"="True" "RenderType"="Transparent" }
        Cull Off
        Lighting Off
        ZWrite Off
        ZTest [unity_GUIZTestMode]
        Blend SrcAlpha One

        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma target 3.0
            #include "UnityCG.cginc"

            struct appdata
            {
                float4 vertex : POSITION;
                float2 uv     : TEXCOORD0;
                fixed4 color  : COLOR;
            };

            struct v2f
            {
                float4 vertex : SV_POSITION;
                float2 uv     : TEXCOORD0;
                fixed4 color  : COLOR;
            };

            float _Progress;
            float _BarCount;
            float _FlipY;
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
                v += a * vnoise(p); p = p * 2.04 + float2(7.1, 13.7); a *= 0.5;
                v += a * vnoise(p); p = p * 2.01 + float2(17.3, 4.9); a *= 0.5;
                v += a * vnoise(p);
                return v;
            }

            v2f vert(appdata v)
            {
                v2f o;
                o.vertex = UnityObjectToClipPos(v.vertex);
                o.uv = v.uv;
                o.color = v.color;
                return o;
            }

            fixed4 frag(v2f i) : SV_Target
            {
                float2 uv = i.uv;
                if (_FlipY > 0.5) uv.y = 1.0 - uv.y;

                float p = saturate(_Progress);
                float slamT = saturate(p / 0.24);
                float slamEase = 1.0 - pow(1.0 - slamT, 3.0);
                // Micro-bounce on slam
                float bounce = sin(saturate((p - 0.24) / 0.14) * 3.14159265) * 0.025 * step(0.24, p);
                float gateDrop = lerp(0.95, 0.0, slamEase) + bounce;

                float impactFlash = exp(-pow((p - 0.25) / 0.07, 2.0));
                float fadeIn = smoothstep(0.0, 0.06, p);
                float fadeOut = 1.0 - smoothstep(0.72, 1.0, p);
                float env = fadeIn * fadeOut;

                // Forged Steel Blue + Cold Silver Palette (ZERO purple/violet)
                float3 steelDeep  = float3(0.14, 0.34, 0.62);
                float3 steelBlue  = float3(0.28, 0.60, 0.92);
                float3 frostIce   = float3(0.66, 0.86, 0.99);
                float3 coldSilver = float3(0.95, 0.98, 1.00);

                float pxX = max(0.003, fwidth(uv.x) * 1.4);
                float pxY = max(0.004, fwidth(uv.y) * 1.4);

                // Gate-local vertical coordinate (1 at top, 0 at bottom tips)
                float gy = uv.y - gateDrop;
                float inGateY = smoothstep(0.06, 0.12, gy) * smoothstep(0.98, 0.88, gy);

                // 1. Vertical Forged-Steel Bars with pointed spear tips at the bottom (gy = 0.08..0.24)
                float bars = max(3.0, _BarCount);
                float bx = frac(uv.x * bars) - 0.5; // -0.5..0.5 per cell
                float tipTaper = smoothstep(0.07, 0.24, gy);
                float barHalfW = 0.125 * tipTaper;
                float vBar = (1.0 - smoothstep(barHalfW - pxX * bars, barHalfW + pxX * bars, abs(bx))) * inGateY;
                float vBevel = exp(-pow((bx + barHalfW * 0.35) / 0.045, 2.0)) * vBar;

                // 2. Two Riveted Horizontal Crossbars (gy = 0.36 and gy = 0.72)
                float hBar1 = (1.0 - smoothstep(0.042 - pxY, 0.042 + pxY, abs(gy - 0.36))) * smoothstep(0.03, 0.08, uv.x) * smoothstep(0.97, 0.92, uv.x);
                float hBar2 = (1.0 - smoothstep(0.046 - pxY, 0.046 + pxY, abs(gy - 0.72))) * smoothstep(0.03, 0.08, uv.x) * smoothstep(0.97, 0.92, uv.x);
                float hBars = saturate(hBar1 + hBar2);
                float hBevel = (exp(-pow((gy - 0.382) / 0.012, 2.0)) * hBar1 + exp(-pow((gy - 0.744) / 0.012, 2.0)) * hBar2);

                // Glowing cold-silver rivets at every bar intersection
                float rivet1 = exp(-((bx * bx) * 45.0 + pow((gy - 0.36) * 26.0, 2.0)));
                float rivet2 = exp(-((bx * bx) * 45.0 + pow((gy - 0.72) * 26.0, 2.0)));
                float rivets = saturate(rivet1 + rivet2) * smoothstep(0.04, 0.10, uv.x) * smoothstep(0.96, 0.90, uv.x);

                // 3. Horizontal Impact Frost Shock-Line along the base when gate slams down
                float impactLine = exp(-pow((uv.y - 0.14) / 0.045, 2.0)) * impactFlash
                                 * smoothstep(0.02, 0.15, uv.x) * smoothstep(0.98, 0.85, uv.x);

                // 4. Rolling Cold-Steel Frost Vapor drifting beneath and around the bars
                float mistN = fbm3(float2(uv.x * 5.5 + p * 0.8, uv.y * 3.5 - p * 1.1) + _Seed);
                float mistMask = smoothstep(0.0, 0.16, uv.x) * smoothstep(1.0, 0.84, uv.x)
                               * smoothstep(0.0, 0.25, uv.y) * smoothstep(1.0, 0.35, uv.y);
                float mist = mistN * mistMask * (0.42 + 0.55 * impactFlash);

                float3 col = float3(0, 0, 0);
                col += lerp(steelDeep, steelBlue, 0.55) * mist * 0.85;
                col += lerp(steelDeep, steelBlue, 0.70) * saturate(vBar + hBars) * 0.95;
                col += coldSilver * saturate(vBevel + hBevel) * (1.05 + 0.55 * impactFlash);
                col += frostIce * rivets * (1.10 + 0.65 * impactFlash);
                col += coldSilver * impactLine * 1.65;

                // Soft outer edge feathering
                float edgeMask = smoothstep(0.0, 0.05, uv.x) * smoothstep(1.0, 0.95, uv.x)
                               * smoothstep(0.0, 0.06, uv.y) * smoothstep(1.0, 0.94, uv.y);
                float alpha = saturate(max(vBar, hBars) * 0.92 + rivets * 0.85 + impactLine * 0.9 + mist * 0.45);
                alpha *= env * edgeMask * i.color.a;

                return fixed4(col * i.color.rgb, alpha);
            }
            ENDCG
        }
    }
}
