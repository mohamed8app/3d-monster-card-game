// Sparta Group #3 Signature Shader: Forged-Steel Cross-Shackle & Purge Seal.
// Mode 0: Crossed X-chains clamping onto a monster card with central Spartan iron lock seal (#202,#204,#207,#228).
// Mode 1: Centrifugal Frost-Steel Dispel Purge blasting buff shards outward (#203 Dispel Surge).
Shader "UI/SpartaShackleSeal"
{
    Properties
    {
        _MainTex ("Texture", 2D) = "white" {}
        _Progress ("Progress", Range(0, 1)) = 0
        _Mode ("Mode (0=Shackle, 1=DispelPurge)", Float) = 0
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
            float _Mode;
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
                float2 p = (i.uv - 0.5) * 2.0; // -1..1
                float r = length(p);
                if (r > 1.05) return fixed4(0, 0, 0, 0);

                float prog = saturate(_Progress);
                float px = max(0.004, fwidth(r) * 1.4);

                // Forged Steel Blue + Cold Silver Palette (ZERO purple/violet)
                float3 steelDeep  = float3(0.15, 0.36, 0.65);
                float3 steelBlue  = float3(0.30, 0.62, 0.94);
                float3 frostIce   = float3(0.70, 0.88, 1.00);
                float3 coldSilver = float3(0.95, 0.98, 1.00);

                float fadeIn = smoothstep(0.0, 0.08, prog);
                float fadeOut = 1.0 - smoothstep(0.74, 1.0, prog);
                float env = fadeIn * fadeOut;

                float3 col = float3(0, 0, 0);
                float alpha = 0.0;

                if (_Mode < 0.5)
                {
                    // Mode 0: Crossed X-Forged Steel Chains slamming inward + Central Spartan Octagon Lock
                    float clampT = saturate(prog / 0.28);
                    float clampEase = 1.0 - pow(1.0 - clampT, 3.0);
                    float snapFlash = exp(-pow((prog - 0.28) / 0.07, 2.0));

                    // Diagonal chain coordinates (45 deg & -45 deg)
                    float2 d1 = float2((p.x + p.y) * 0.70710678, (p.y - p.x) * 0.70710678);
                    float2 d2 = float2((p.x - p.y) * 0.70710678, (p.x + p.y) * 0.70710678);

                    // Chains slide inward from corners toward center
                    float reach = lerp(1.15, 0.0, clampEase);
                    float vis1 = smoothstep(reach - 0.05, reach + 0.08, abs(d1.x));
                    float vis2 = smoothstep(reach - 0.05, reach + 0.08, abs(d2.x));

                    // Chain link pattern along each diagonal
                    float link1 = abs(frac(d1.x * 7.5) - 0.5);
                    float link2 = abs(frac(d2.x * 7.5) - 0.5);
                    float band1 = (1.0 - smoothstep(0.068 - px, 0.068 + px, abs(d1.y)))
                                * (0.55 + 0.45 * smoothstep(0.12, 0.36, link1))
                                * smoothstep(0.95, 0.78, abs(d1.x)) * (1.0 - vis1 * 0.0);
                    // Actually chains grow FROM outer corners inward: visible where abs(d.x) >= reach
                    float chain1 = (1.0 - smoothstep(0.062 - px, 0.062 + px, abs(d1.y)))
                                 * smoothstep(reach - 0.04, reach + 0.04, abs(d1.x))
                                 * smoothstep(0.98, 0.80, abs(d1.x));
                    float chain2 = (1.0 - smoothstep(0.062 - px, 0.062 + px, abs(d2.y)))
                                 * smoothstep(reach - 0.04, reach + 0.04, abs(d2.x))
                                 * smoothstep(0.98, 0.80, abs(d2.x));

                    // Link interior cutouts for crisp forged-chain detail
                    float hole1 = smoothstep(0.28, 0.14, link1) * (1.0 - smoothstep(0.022, 0.032, abs(d1.y)));
                    float hole2 = smoothstep(0.28, 0.14, link2) * (1.0 - smoothstep(0.022, 0.032, abs(d2.y)));
                    chain1 = saturate(chain1 - hole1 * 0.65);
                    chain2 = saturate(chain2 - hole2 * 0.65);

                    float chains = saturate(chain1 + chain2);
                    float chainHighlight = (exp(-pow(d1.y / 0.016, 2.0)) * chain1 + exp(-pow(d2.y / 0.016, 2.0)) * chain2);

                    // Central Octagonal Spartan Lock Medallion locking at center on snap
                    float octDist = max(max(abs(p.x), abs(p.y)), (abs(p.x) + abs(p.y)) * 0.70710678);
                    float lockAppear = smoothstep(0.20, 0.30, prog);
                    float lockRing = (1.0 - smoothstep(0.032 - px, 0.032 + px, abs(octDist - 0.24))) * lockAppear;
                    float lockCore = (1.0 - smoothstep(0.14, 0.18, octDist)) * lockAppear;
                    float keyhole = (1.0 - smoothstep(0.045, 0.06, length(p - float2(0, 0.035))))
                                  + (1.0 - smoothstep(0.024, 0.035, abs(p.x))) * step(p.y, 0.03) * step(-0.08, p.y);
                    float lockFace = saturate(lockCore - keyhole * 0.85);

                    // Expanding silver shockwave on lock snap
                    float waveAge = saturate((prog - 0.26) / 0.36);
                    float waveR = lerp(0.18, 0.94, 1.0 - pow(1.0 - waveAge, 2.2));
                    float shockwave = exp(-pow((r - waveR) / 0.042, 2.0)) * (1.0 - waveAge) * step(0.26, prog);

                    col += lerp(steelDeep, steelBlue, 0.65) * chains * 1.05;
                    col += coldSilver * chainHighlight * (0.95 + 0.65 * snapFlash);
                    col += lerp(steelBlue, frostIce, 0.55) * lockFace * 0.95;
                    col += coldSilver * lockRing * (1.25 + 0.75 * snapFlash);
                    col += lerp(frostIce, coldSilver, 0.65) * shockwave * 1.35;

                    alpha = saturate(chains * 0.92 + lockRing * 0.95 + lockFace * 0.80 + shockwave * 0.88);
                }
                else
                {
                    // Mode 1 (#203 Dispel Surge): Centrifugal Silver-Blue Purge Ring + Spinning Broken Buff Shards!
                    float ang = atan2(p.y, p.x);
                    float burstT = saturate((prog - 0.06) / 0.65);
                    float easeOut = 1.0 - pow(1.0 - burstT, 2.6);

                    // Twin razor shockwaves tearing buff auras off the monster
                    float r1 = lerp(0.08, 0.96, easeOut);
                    float r2 = lerp(0.04, 0.78, saturate(easeOut * 1.15 - 0.12));
                    float ring1 = exp(-pow((r - r1) / 0.048, 2.0)) * (1.0 - burstT);
                    float ring2 = exp(-pow((r - r2) / 0.026, 2.0)) * (1.0 - burstT * 0.9);

                    // 8 angular steel-silver dispel shards spinning outward
                    float spinAng = ang - prog * 2.4;
                    float sector = abs(frac(spinAng * (4.0 / 3.14159265) + 0.5) - 0.5) * 2.0;
                    float shardR = lerp(0.16, 0.88, easeOut);
                    float shard = smoothstep(0.24, 0.04, sector)
                                * exp(-pow((r - shardR) / 0.085, 2.0))
                                * (1.0 - smoothstep(0.65, 1.0, prog));

                    // Cold mist dispersal
                    float mist = vnoise(p * 4.5 + float2(_Seed, -prog * 3.0)) * smoothstep(0.95, 0.15, r) * (1.0 - burstT * 0.7);

                    col += lerp(steelDeep, steelBlue, 0.6) * mist * 0.75;
                    col += lerp(steelBlue, coldSilver, 0.72) * (ring1 * 1.45 + ring2 * 1.15);
                    col += coldSilver * shard * 1.55;

                    alpha = saturate(ring1 * 0.95 + ring2 * 0.85 + shard * 0.92 + mist * 0.42);
                }

                float edgeMask = smoothstep(1.02, 0.88, r);
                alpha *= env * edgeMask * i.color.a;
                return fixed4(col * i.color.rgb, alpha);
            }
            ENDCG
        }
    }
}
