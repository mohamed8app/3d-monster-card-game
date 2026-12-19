using System;
using UnityEngine;
using UnityEngine.UI;

namespace MonsterCardGame.UI.VFX
{
    /// <summary>
    /// Real-time, zero-GC, single-draw-call living particle VFX renderer for compact card status effects.
    /// Supports distinct physics & silhouettes per status:
    ///   - Burn: Compact roaring torch flame + fluttering rising embers
    ///   - Poison: Rising glossy hollow acid bubbles + curling emerald toxic vapor
    ///   - Bleed: Pulsing arterial wound + gravity-accelerating glossy crimson blood teardrops
    ///   - Contagion: Breathing bio-nucleus + orbiting & shedding bioluminescent fungal spores
    /// </summary>
    [RequireComponent(typeof(CanvasRenderer))]
    public class CardStatusParticleVFX : MaskableGraphic
    {
        public enum EffectKind
        {
            Burn = 0,
            Poison = 1,
            Bleed = 2,
            Contagion = 3,
            Freeze = 4,
            Stealth = 5,
            Leech = 6,
            Evasion = 7,
            AltarFire = 8,
            CardIncinerate = 9,
            EnvFrameFire = 10,
            DiamondEdgeFlare = 11,
            EvolutionAura = 12,
            EvoStage3Lightning = 13
        }

        private struct Particle
        {
            public bool active;
            public byte subKind; // 0 = primary, 1 = secondary (spark / bubble / falling drop / shed spore)
            public float age;
            public float lifetime;
            public float x, y;
            public float vx, vy;
            public float startSize;
            public float endSize;
            public float angle;
            public float angularVel;
            public float curlFreq;
            public float curlAmp;
            public float orbitRadiusX;
            public float orbitRadiusY;
            public float orbitTilt;
            public float seed;
            public int tileIndex; // 0..7 in 4x2 atlas
        }

        private const int MaxParticles = 72;
        private readonly Particle[] pool = new Particle[MaxParticles];

        [NonSerialized] public EffectKind effectKind = EffectKind.Burn;

        private float primaryEmitAccum = 0f;
        private float secondaryEmitAccum = 0f;
        private float simTime = 0f;
        private float altarSurgeTimer = 0f;
        private float altarSurgeDuration = 2.0f;
        [NonSerialized] public float incinerateLineY = -70f;
        [NonSerialized] public float incinerateEmitScale = 1f;
        [NonSerialized] public Color envFlameColor = new Color(1.0f, 0.28f, 0.08f, 1f);
        [NonSerialized] public float envFlameIntensity = 0f;
        [NonSerialized] public Color diamondFlareColor = new Color(0.18f, 1.0f, 0.48f, 1f);
        [NonSerialized] public float diamondFlareIntensity = 0f;
        [NonSerialized] public int evolutionStageLevel = 1;
        [NonSerialized] public Color evolutionAuraColor = new Color(1.0f, 0.92f, 0.45f, 1f);
        [NonSerialized] public bool evolutionDarkAlphaBlend = false;
        private float diamondProgress = 0f;
        private uint rngState = 2463534242u;

        public void TriggerAltarBurnSurge(float duration = 2.0f)
        {
            altarSurgeDuration = Mathf.Max(0.4f, duration);
            altarSurgeTimer = altarSurgeDuration;
        }

        public void SetEvolutionStage(int stage, Color stageColor, bool useDarkAlphaBlend = false)
        {
            int clamped = Mathf.Clamp(stage, 1, 3);
            evolutionAuraColor = stageColor;
            if (evolutionDarkAlphaBlend != useDarkAlphaBlend)
            {
                evolutionDarkAlphaBlend = useDarkAlphaBlend;
                ApplyMaterialForKind();
            }
            if (evolutionStageLevel != clamped)
            {
                evolutionStageLevel = clamped;
                if (isActiveAndEnabled && effectKind == EffectKind.EvolutionAura)
                    Prewarm(0.55f);
            }
        }

        private float GetAltarSurgeLevel()
        {
            if (altarSurgeTimer <= 0f || altarSurgeDuration <= 0.01f) return 0f;
            float elapsed = altarSurgeDuration - altarSurgeTimer;
            // Fast 0.18s roar ignition -> steady roaring blaze -> smooth 0.65s settle back down
            float rampIn = Mathf.Clamp01(elapsed / 0.18f);
            float rampOut = Mathf.Clamp01(altarSurgeTimer / 0.65f);
            return rampIn * rampOut;
        }

        private static Texture2D s_masterAtlas;
        private static Texture2D s_evasionWhiteWindTex;
        private static Texture2D s_evoLightningBoltTex;
        private static Material s_additiveMat;

        public static Material GetAdditiveUIMaterial()
        {
            if (s_additiveMat == null)
            {
                Shader sh = Resources.Load<Shader>("Shaders/SpellAdditiveUI") ?? Shader.Find("UI/SpellAdditive");
                if (sh != null)
                {
                    s_additiveMat = new Material(sh);
                    s_additiveMat.hideFlags = HideFlags.HideAndDontSave;
                }
            }
            return s_additiveMat;
        }

        public override Texture mainTexture
        {
            get
            {
                if (effectKind == EffectKind.Evasion)
                {
                    if (s_evasionWhiteWindTex == null)
                        s_evasionWhiteWindTex = Resources.Load<Texture2D>("StatusVFX/vfx_evasion_white_wind");
                    if (s_evasionWhiteWindTex != null) return s_evasionWhiteWindTex;
                }
                if (effectKind == EffectKind.EvoStage3Lightning)
                {
                    if (s_evoLightningBoltTex == null)
                        s_evoLightningBoltTex = Resources.Load<Texture2D>("StatusVFX/vfx_evo_lightning_bolt");
                    if (s_evoLightningBoltTex != null) return s_evoLightningBoltTex;
                }
                if (s_masterAtlas == null)
                    s_masterAtlas = Resources.Load<Texture2D>("StatusVFX/vfx_status_particle_atlas");
                return s_masterAtlas != null ? s_masterAtlas : base.mainTexture;
            }
        }

        protected override void Awake()
        {
            base.Awake();
            raycastTarget = false;
            rngState = (uint)(GetHashCode() * 2654435761 ^ 0x9E3779B9);
            if (rngState == 0) rngState = 1337u;
            ApplyMaterialForKind();
        }

        public void Configure(EffectKind kind)
        {
            effectKind = kind;
            ApplyMaterialForKind();
            if (isActiveAndEnabled)
                Prewarm(1.0f);
        }

        private void ApplyMaterialForKind()
        {
            if (effectKind == EffectKind.Bleed || effectKind == EffectKind.Stealth
                || (effectKind == EffectKind.EvolutionAura && evolutionDarkAlphaBlend))
            {
                // Standard UI alpha-blend preserves rich dark glossy crimson (Bleed), dark shadow veil (Stealth), and deep Dark-Element purple-black aura
                material = null;
                return;
            }

            if (s_additiveMat == null)
            {
                Shader sh = Resources.Load<Shader>("Shaders/SpellAdditiveUI") ?? Shader.Find("UI/SpellAdditive");
                if (sh != null)
                {
                    s_additiveMat = new Material(sh);
                    s_additiveMat.hideFlags = HideFlags.HideAndDontSave;
                }
            }
            if (s_additiveMat != null && material != s_additiveMat)
                material = s_additiveMat;
        }

        protected override void OnEnable()
        {
            base.OnEnable();
            ApplyMaterialForKind();
            Prewarm(1.0f);
        }

        protected override void OnDisable()
        {
            base.OnDisable();
            for (int i = 0; i < MaxParticles; i++)
                pool[i].active = false;
        }

        private float Rand01()
        {
            uint x = rngState;
            x ^= x << 13;
            x ^= x >> 17;
            x ^= x << 5;
            rngState = x;
            return (x & 0x00FFFFFFu) / 16777215f;
        }

        private float RandRange(float min, float max) => min + (max - min) * Rand01();

        public void Prewarm(float seconds)
        {
            for (int i = 0; i < MaxParticles; i++)
                pool[i].active = false;
            primaryEmitAccum = 0f;
            secondaryEmitAccum = 0f;

            const float step = 0.04f;
            int steps = Mathf.CeilToInt(seconds / step);
            for (int s = 0; s < steps; s++)
                StepSimulation(step);
            SetVerticesDirty();
        }

        private void Update()
        {
            float dt = Mathf.Min(Time.unscaledDeltaTime, 0.05f);
            if (dt <= 0f) return;
            StepSimulation(dt);
            SetVerticesDirty();
        }

        private void StepSimulation(float dt)
        {
            simTime += dt;

            switch (effectKind)
            {
                case EffectKind.Burn:
                    primaryEmitAccum += dt * 44f;   // Living compact flame tongues
                    secondaryEmitAccum += dt * 13f; // Hot fluttering embers
                    while (primaryEmitAccum >= 1f) { primaryEmitAccum -= 1f; SpawnBurnFlame(); }
                    while (secondaryEmitAccum >= 1f) { secondaryEmitAccum -= 1f; SpawnBurnSpark(); }
                    break;

                case EffectKind.Poison:
                    primaryEmitAccum += dt * 20f;   // Slow curling toxic emerald fumes
                    secondaryEmitAccum += dt * 15f; // Glossy hollow acid bubbles
                    while (primaryEmitAccum >= 1f) { primaryEmitAccum -= 1f; SpawnPoisonVapor(); }
                    while (secondaryEmitAccum >= 1f) { secondaryEmitAccum -= 1f; SpawnPoisonBubble(); }
                    break;

                case EffectKind.Bleed:
                    primaryEmitAccum += dt * 10f;   // Pulsing crimson wound mist/glow
                    secondaryEmitAccum += dt * 14f; // Gravity-falling glossy blood teardrops
                    while (primaryEmitAccum >= 1f) { primaryEmitAccum -= 1f; SpawnBleedWoundPulse(); }
                    while (secondaryEmitAccum >= 1f) { secondaryEmitAccum -= 1f; SpawnBleedDrop(); }
                    break;

                case EffectKind.Contagion:
                    primaryEmitAccum += dt * 16f;   // Orbiting bioluminescent fungal spores
                    secondaryEmitAccum += dt * 14f; // Outward-shedding infectious spore motes
                    while (primaryEmitAccum >= 1f) { primaryEmitAccum -= 1f; SpawnContagionOrbiter(); }
                    while (secondaryEmitAccum >= 1f) { secondaryEmitAccum -= 1f; SpawnContagionShedSpore(); }
                    break;

                case EffectKind.Freeze:
                    primaryEmitAccum += dt * 14f;   // Heavy sinking cold frost mist off the frozen card
                    secondaryEmitAccum += dt * 16f; // Sparkling 6-point ice crystals & frost glints
                    while (primaryEmitAccum >= 1f) { primaryEmitAccum -= 1f; SpawnFreezeColdMist(); }
                    while (secondaryEmitAccum >= 1f) { secondaryEmitAccum -= 1f; SpawnFreezeSparkle(); }
                    break;

                case EffectKind.Stealth:
                    primaryEmitAccum += dt * 18f;   // Drifting dark shadow fog ribbons across the card
                    secondaryEmitAccum += dt * 6f;  // Subtle cool moonlit phantom motes in the mist
                    while (primaryEmitAccum >= 1f) { primaryEmitAccum -= 1f; SpawnStealthFog(); }
                    while (secondaryEmitAccum >= 1f) { secondaryEmitAccum -= 1f; SpawnStealthMote(); }
                    break;

                case EffectKind.Leech:
                    primaryEmitAccum += dt * 18f;   // Tight crimson-ruby siphon motes orbiting ATK ring
                    secondaryEmitAccum += dt * 10f; // Tiny crimson life sparks rising from ATK
                    while (primaryEmitAccum >= 1f) { primaryEmitAccum -= 1f; SpawnLeechOrbiter(); }
                    while (secondaryEmitAccum >= 1f) { secondaryEmitAccum -= 1f; SpawnLeechRiseSpark(); }
                    break;

                case EffectKind.Evasion:
                    primaryEmitAccum += dt * 4.4f;  // Serene pure white wind streaks gliding gently back-and-forth
                    secondaryEmitAccum = 0f;
                    while (primaryEmitAccum >= 1f) { primaryEmitAccum -= 1f; SpawnEvasionWhiteWind(); }
                    break;

                case EffectKind.AltarFire:
                {
                    if (altarSurgeTimer > 0f) altarSurgeTimer = Mathf.Max(0f, altarSurgeTimer - dt);
                    float surge = GetAltarSurgeLevel();
                    primaryEmitAccum += dt * Mathf.Lerp(40f, 76f, surge);   // Roars hotter when burning a card!
                    secondaryEmitAccum += dt * Mathf.Lerp(13f, 32f, surge); // Shower of rising embers on sacrifice
                    while (primaryEmitAccum >= 1f) { primaryEmitAccum -= 1f; SpawnAltarFlame(surge); }
                    while (secondaryEmitAccum >= 1f) { secondaryEmitAccum -= 1f; SpawnAltarEmber(surge); }
                    break;
                }

                case EffectKind.CardIncinerate:
                {
                    float eScale = Mathf.Clamp01(incinerateEmitScale);
                    primaryEmitAccum += dt * 78f * eScale;   // Wide roaring flames marching along the rising burn front
                    secondaryEmitAccum += dt * 36f * eScale; // Billowing glowing ash & embers rising from burned card
                    while (primaryEmitAccum >= 1f) { primaryEmitAccum -= 1f; SpawnCardIncinerateFlame(); }
                    while (secondaryEmitAccum >= 1f) { secondaryEmitAccum -= 1f; SpawnCardIncinerateEmber(); }
                    break;
                }

                case EffectKind.EnvFrameFire:
                {
                    float intens = Mathf.Clamp01(envFlameIntensity);
                    if (intens > 0.01f)
                    {
                        primaryEmitAccum += dt * 92f * intens;   // Even compact licking flames on all 4 rectangle edges
                        secondaryEmitAccum += dt * 22f * intens; // Subtle compact elemental sparks hugging the frame
                        while (primaryEmitAccum >= 1f) { primaryEmitAccum -= 1f; SpawnEnvFrameFlame(); }
                        while (secondaryEmitAccum >= 1f) { secondaryEmitAccum -= 1f; SpawnEnvFrameSpark(); }
                    }
                    break;
                }

                case EffectKind.DiamondEdgeFlare:
                {
                    float intens = Mathf.Clamp01(diamondFlareIntensity);
                    diamondProgress = (diamondProgress + dt * 0.34f) % 1f; // ~2.9s smooth loop around all 4 diamond edges
                    if (intens > 0.01f)
                    {
                        primaryEmitAccum += dt * 78f * intens;   // Silky glowing edge-hugging comet tail
                        secondaryEmitAccum += dt * 16f * intens; // Very subtle micro-sparks drifting off the flare head
                        while (primaryEmitAccum >= 1f) { primaryEmitAccum -= 1f; SpawnDiamondFlareTrail(); }
                        while (secondaryEmitAccum >= 1f) { secondaryEmitAccum -= 1f; SpawnDiamondMicroSpark(); }
                    }
                    break;
                }

                case EffectKind.EvolutionAura:
                {
                    int stg = Mathf.Clamp(evolutionStageLevel, 1, 3);
                    float moteRate   = stg == 1 ? 18f : (stg == 2 ? 36f : 56f);
                    float streamRate = stg == 1 ? 10f : (stg == 2 ? 22f : 36f);
                    secondaryEmitAccum += dt * moteRate;
                    primaryEmitAccum   += dt * streamRate;
                    while (secondaryEmitAccum >= 1f) { secondaryEmitAccum -= 1f; SpawnEvoEnergyMote(stg); }
                    while (primaryEmitAccum >= 1f)   { primaryEmitAccum   -= 1f; SpawnEvoEnergyStream(stg); }
                    break;
                }

                case EffectKind.EvoStage3Lightning:
                {
                    // Ultra-thin razor-sharp painted lightning bolts (03.jpeg) crackling around Stage 3 card edges!
                    primaryEmitAccum += dt * 8.5f;
                    while (primaryEmitAccum >= 1f) { primaryEmitAccum -= 1f; SpawnEvoThinLightningBolt(); }
                    break;
                }
            }

            // Integrate physics per particle
            for (int i = 0; i < MaxParticles; i++)
            {
                if (!pool[i].active) continue;
                ref Particle p = ref pool[i];
                p.age += dt;
                if (p.age >= p.lifetime)
                {
                    p.active = false;
                    continue;
                }

                float tNorm = p.age / p.lifetime;

                switch (effectKind)
                {
                    case EffectKind.Burn:
                        if (p.subKind == 0)
                        {
                            // Compact torch flame: pulls gently inward toward center spine as it rises!
                            p.vy += 26f * dt;
                            float inwardPull = -p.x * (2.6f + tNorm * 2.2f);
                            float curl = Mathf.Sin(simTime * p.curlFreq + p.seed + p.y * 0.14f) * p.curlAmp;
                            p.x += (p.vx + inwardPull + curl) * dt;
                            p.y += p.vy * dt;
                            p.angle += p.angularVel * dt;
                            p.vx *= (1f - 2.0f * dt);
                        }
                        else
                        {
                            float flutter = Mathf.Sin(simTime * p.curlFreq + p.seed) * p.curlAmp;
                            p.x += (p.vx + flutter) * dt;
                            p.y += p.vy * dt;
                            p.vy *= (1f - 0.5f * dt);
                            p.angle = Mathf.Atan2(p.vy, p.vx + flutter) - Mathf.PI * 0.5f;
                        }
                        break;

                    case EffectKind.Poison:
                        if (p.subKind == 0)
                        {
                            // Slow lazy curling toxic fumes
                            float sway = Mathf.Sin(simTime * p.curlFreq + p.seed + p.y * 0.10f) * p.curlAmp;
                            p.x += (p.vx + sway) * dt;
                            p.y += p.vy * dt;
                            p.angle += p.angularVel * dt;
                            p.vy *= (1f - 0.45f * dt);
                        }
                        else
                        {
                            // Hollow bubbles wobble side-to-side as they float upward
                            float wobble = Mathf.Sin(simTime * p.curlFreq + p.seed) * p.curlAmp;
                            p.x += (p.vx + wobble) * dt;
                            p.y += p.vy * dt;
                            p.vy += 8f * dt;
                        }
                        break;

                    case EffectKind.Bleed:
                        if (p.subKind == 0)
                        {
                            // Wound core breathes softly in place
                            p.angle += p.angularVel * dt;
                        }
                        else
                        {
                            // Blood teardrop hangs briefly at top, then accelerates DOWNWARD under real gravity!
                            if (tNorm > 0.16f)
                            {
                                p.vy -= 115f * dt; // Gravity!
                            }
                            p.x += p.vx * dt;
                            p.y += p.vy * dt;
                            p.angle = 0f; // Teardrop points straight up, heavy bulb downward
                        }
                        break;

                    case EffectKind.Contagion:
                        if (p.subKind == 0)
                        {
                            // Orbiting around bio-nucleus in tilted elliptical 3D-feel ring
                            p.angle += p.angularVel * dt;
                            float ox = Mathf.Cos(p.angle) * p.orbitRadiusX;
                            float oy = Mathf.Sin(p.angle) * p.orbitRadiusY;
                            float ct = Mathf.Cos(p.orbitTilt);
                            float st = Mathf.Sin(p.orbitTilt);
                            p.x = ox * ct - oy * st;
                            p.y = ox * st + oy * ct + 2f;
                        }
                        else
                        {
                            // Shed spores drift outward and gently swirl
                            float swirl = Mathf.Sin(simTime * p.curlFreq + p.seed) * p.curlAmp;
                            p.x += (p.vx + swirl) * dt;
                            p.y += (p.vy + Mathf.Cos(simTime * p.curlFreq + p.seed) * p.curlAmp * 0.6f) * dt;
                            p.vx *= (1f - 1.2f * dt);
                            p.vy *= (1f - 1.2f * dt);
                        }
                        break;

                    case EffectKind.Freeze:
                        if (p.subKind == 0)
                        {
                            // Cold heavy frost vapor sinks slowly downward and drifts gently
                            float drift = Mathf.Sin(simTime * p.curlFreq + p.seed) * p.curlAmp;
                            p.x += (p.vx + drift) * dt;
                            p.y += p.vy * dt;
                            p.angle += p.angularVel * dt;
                        }
                        else
                        {
                            // Ice sparkles drift gently down & twinkle/rotate
                            float sway = Mathf.Sin(simTime * p.curlFreq + p.seed) * p.curlAmp;
                            p.x += (p.vx + sway) * dt;
                            p.y += p.vy * dt;
                            p.angle += p.angularVel * dt;
                        }
                        break;

                    case EffectKind.Stealth:
                        if (p.subKind == 0)
                        {
                            // Shadow fog ribbons glide lazily across the card face & curl softly
                            float wave = Mathf.Sin(simTime * p.curlFreq + p.seed) * p.curlAmp;
                            p.x += p.vx * dt;
                            p.y += (p.vy + wave) * dt;
                            p.angle += p.angularVel * dt;
                        }
                        else
                        {
                            // Phantom motes float softly upward through the shadow mist
                            float drift = Mathf.Sin(simTime * p.curlFreq + p.seed) * p.curlAmp;
                            p.x += (p.vx + drift) * dt;
                            p.y += p.vy * dt;
                        }
                        break;

                    case EffectKind.Leech:
                        if (p.subKind == 0)
                        {
                            // Tight vampiric orbit around the ATK medallion
                            p.angle += p.angularVel * dt;
                            p.x = Mathf.Cos(p.angle) * p.orbitRadiusX;
                            p.y = Mathf.Sin(p.angle) * p.orbitRadiusY;
                        }
                        else
                        {
                            // Rising crimson life-siphon sparks curling upward from ATK
                            float swirl = Mathf.Sin(simTime * p.curlFreq + p.seed) * p.curlAmp;
                            p.x += (p.vx + swirl) * dt;
                            p.y += p.vy * dt;
                            p.angle = Mathf.Atan2(p.vy, p.vx + swirl) - Mathf.PI * 0.5f;
                        }
                        break;

                    case EffectKind.Evasion:
                        {
                            // Pure white wind streaks gliding horizontally back-and-forth across top, mid & bottom of card
                            p.x += p.vx * dt;
                            p.y += Mathf.Sin(simTime * p.curlFreq + p.seed) * p.curlAmp * dt;
                        }
                        break;

                    case EffectKind.AltarFire:
                        if (p.subKind == 0)
                        {
                            // Living volcanic pit fire: subtle vortex swirl + upward flame lick + inward taper
                            p.vy += 28f * dt;
                            float swirlX = -p.y * 1.15f;
                            float swirlY = p.x * 0.45f;
                            float inwardPull = -p.x * (1.8f + tNorm * 1.9f);
                            float curl = Mathf.Sin(simTime * p.curlFreq + p.seed + p.y * 0.12f) * p.curlAmp;
                            p.x += (p.vx + swirlX + inwardPull + curl) * dt;
                            p.y += (p.vy + swirlY) * dt;
                            p.angle += p.angularVel * dt;
                            p.vx *= (1f - 1.8f * dt);
                        }
                        else
                        {
                            float flutter = Mathf.Sin(simTime * p.curlFreq + p.seed) * p.curlAmp;
                            p.x += (p.vx + flutter) * dt;
                            p.y += p.vy * dt;
                            p.vy *= (1f - 0.35f * dt);
                            p.angle = Mathf.Atan2(p.vy, p.vx + flutter) - Mathf.PI * 0.5f;
                        }
                        break;

                    case EffectKind.CardIncinerate:
                        if (p.subKind == 0)
                        {
                            p.vy += 42f * dt;
                            float curl = Mathf.Sin(simTime * p.curlFreq + p.seed + p.y * 0.08f) * p.curlAmp;
                            p.x += (p.vx + curl) * dt;
                            p.y += p.vy * dt;
                            p.angle += p.angularVel * dt;
                            p.vx *= (1f - 1.4f * dt);
                        }
                        else
                        {
                            float flutter = Mathf.Sin(simTime * p.curlFreq + p.seed) * p.curlAmp;
                            p.x += (p.vx + flutter) * dt;
                            p.y += p.vy * dt;
                            p.vy *= (1f - 0.25f * dt);
                            p.angle = Mathf.Atan2(p.vy, p.vx + flutter) - Mathf.PI * 0.5f;
                        }
                        break;

                    case EffectKind.EnvFrameFire:
                    {
                        // Compact outward licking flame perpendicular to its edge (never spills onto neighboring UI!)
                        float sway = Mathf.Sin(simTime * p.curlFreq + p.seed) * p.curlAmp;
                        // Perpendicular tangent direction to outward velocity
                        float spd = Mathf.Sqrt(p.vx * p.vx + p.vy * p.vy) + 0.001f;
                        float tx = -p.vy / spd;
                        float ty = p.vx / spd;
                        p.x += (p.vx + tx * sway) * dt;
                        p.y += (p.vy + ty * sway) * dt;
                        p.vx *= (1f - 1.6f * dt);
                        p.vy *= (1f - 1.6f * dt);
                        break;
                    }

                    case EffectKind.DiamondEdgeFlare:
                    {
                        if (p.subKind == 0)
                        {
                            // Comet tail stays locked right along the diamond edge as it softly fades
                            p.x += p.vx * dt;
                            p.y += p.vy * dt;
                            p.vx *= (1f - 3.2f * dt);
                            p.vy *= (1f - 3.2f * dt);
                        }
                        else
                        {
                            // Delicate micro-sparks drift gently outward from the flare head
                            float drift = Mathf.Sin(simTime * p.curlFreq + p.seed) * p.curlAmp;
                            p.x += (p.vx + drift) * dt;
                            p.y += p.vy * dt;
                            p.vx *= (1f - 1.5f * dt);
                            p.vy *= (1f - 1.5f * dt);
                        }
                        break;
                    }

                    case EffectKind.EvolutionAura:
                    {
                        if (p.subKind == 0)
                        {
                            // Vertical surging Ki-energy ribbons streaming upward along card edges
                            float shimmer = Mathf.Sin(simTime * p.curlFreq + p.seed) * p.curlAmp;
                            p.x += (p.vx + shimmer) * dt;
                            p.y += p.vy * dt;
                            p.vx *= (1f - 2.6f * dt);
                            p.vy += (evolutionStageLevel >= 2 ? 68f : 22f) * dt;
                        }
                        else if (p.subKind == 1)
                        {
                            // Ascending pure energy motes & star-sparks
                            float sway = Mathf.Sin(simTime * p.curlFreq + p.seed) * p.curlAmp;
                            p.x += (p.vx + sway) * dt;
                            p.y += p.vy * dt;
                            p.vy += 36f * dt;
                        }
                        // subKind == 2 (Stage 3 lightning arcs) stay anchored & crackle sharply in place
                        break;
                    }
                }
            }
        }

        private int FindFreeSlot()
        {
            for (int i = 0; i < MaxParticles; i++)
                if (!pool[i].active) return i;
            return -1;
        }

        // --- 1. BURN (Compact Roaring Flame Torch) ---
        private void SpawnBurnFlame()
        {
            int idx = FindFreeSlot();
            if (idx < 0) return;

            float sx = RandRange(-6.5f, 6.5f);
            float centerFactor = 1f - Mathf.Abs(sx) / 9f;
            pool[idx] = new Particle
            {
                active = true,
                subKind = 0,
                age = 0f,
                lifetime = RandRange(0.36f, 0.66f) * (0.75f + 0.35f * centerFactor),
                x = sx,
                y = RandRange(-10f, -6f),
                vx = RandRange(-5f, 5f),
                vy = RandRange(24f, 40f) * (0.8f + 0.3f * centerFactor),
                startSize = RandRange(11f, 16f),
                endSize = RandRange(4f, 8f),
                angle = RandRange(0f, Mathf.PI * 2f),
                angularVel = RandRange(-3.0f, 3.0f),
                curlFreq = RandRange(6f, 11f),
                curlAmp = RandRange(8f, 16f),
                seed = RandRange(0f, 100f),
                tileIndex = (int)(Rand01() * 3f) % 3
            };
        }

        private void SpawnBurnSpark()
        {
            int idx = FindFreeSlot();
            if (idx < 0) return;

            pool[idx] = new Particle
            {
                active = true,
                subKind = 1,
                age = 0f,
                lifetime = RandRange(0.42f, 0.85f),
                x = RandRange(-6f, 6f),
                y = RandRange(-8f, 0f),
                vx = RandRange(-14f, 14f),
                vy = RandRange(36f, 62f),
                startSize = RandRange(3.2f, 5.2f),
                endSize = 1.2f,
                angle = 0f,
                angularVel = 0f,
                curlFreq = RandRange(8f, 14f),
                curlAmp = RandRange(12f, 22f),
                seed = RandRange(0f, 100f),
                tileIndex = 3
            };
        }

        // --- 2. POISON (Bubbling Toxic Acid & Emerald Fumes) ---
        private void SpawnPoisonVapor()
        {
            int idx = FindFreeSlot();
            if (idx < 0) return;

            pool[idx] = new Particle
            {
                active = true,
                subKind = 0,
                age = 0f,
                lifetime = RandRange(0.65f, 1.05f),
                x = RandRange(-8f, 8f),
                y = RandRange(-10f, -5f),
                vx = RandRange(-4f, 4f),
                vy = RandRange(12f, 22f),
                startSize = RandRange(10f, 15f),
                endSize = RandRange(16f, 22f),
                angle = RandRange(0f, Mathf.PI * 2f),
                angularVel = RandRange(-1.4f, 1.4f),
                curlFreq = RandRange(3.0f, 5.5f),
                curlAmp = RandRange(6f, 12f),
                seed = RandRange(0f, 100f),
                tileIndex = (int)(Rand01() * 3f) % 3
            };
        }

        private void SpawnPoisonBubble()
        {
            int idx = FindFreeSlot();
            if (idx < 0) return;

            pool[idx] = new Particle
            {
                active = true,
                subKind = 1,
                age = 0f,
                lifetime = RandRange(0.55f, 0.98f),
                x = RandRange(-9f, 9f),
                y = RandRange(-11f, -6f),
                vx = RandRange(-3f, 3f),
                vy = RandRange(16f, 28f),
                startSize = RandRange(3.0f, 4.8f),
                endSize = RandRange(6.5f, 9.8f), // Grows as it rises, then pops!
                angle = 0f,
                angularVel = 0f,
                curlFreq = RandRange(5f, 9f),
                curlAmp = RandRange(6f, 11f),
                seed = RandRange(0f, 100f),
                tileIndex = 4 // Hollow glossy bubble tile
            };
        }

        // --- 3. BLEED (Pulsing Crimson Wound + Gravity Blood Teardrops) ---
        private void SpawnBleedWoundPulse()
        {
            int idx = FindFreeSlot();
            if (idx < 0) return;

            pool[idx] = new Particle
            {
                active = true,
                subKind = 0,
                age = 0f,
                lifetime = RandRange(0.55f, 0.85f),
                x = RandRange(-4f, 4f),
                y = RandRange(6f, 11f),
                vx = 0f,
                vy = 0f,
                startSize = RandRange(11f, 15f),
                endSize = RandRange(15f, 19f),
                angle = RandRange(-0.5f, 0.5f),
                angularVel = RandRange(-0.6f, 0.6f),
                seed = RandRange(0f, 100f),
                tileIndex = 7 // Soft arterial core glow
            };
        }

        private void SpawnBleedDrop()
        {
            int idx = FindFreeSlot();
            if (idx < 0) return;

            pool[idx] = new Particle
            {
                active = true,
                subKind = 1,
                age = 0f,
                lifetime = RandRange(0.55f, 0.88f),
                x = RandRange(-8.5f, 8.5f),
                y = RandRange(7f, 12f),
                vx = RandRange(-2.5f, 2.5f),
                vy = RandRange(-3f, -8f),
                startSize = RandRange(5.5f, 8.8f),
                endSize = RandRange(4.0f, 6.2f),
                angle = 0f,
                angularVel = 0f,
                seed = RandRange(0f, 100f),
                tileIndex = 5 // Glossy 3D blood teardrop tile
            };
        }

        // --- 4. CONTAGION (Orbiting Bioluminescent Viral Spores) ---
        private void SpawnContagionOrbiter()
        {
            int idx = FindFreeSlot();
            if (idx < 0) return;

            float dir = Rand01() < 0.5f ? 1f : -1f;
            pool[idx] = new Particle
            {
                active = true,
                subKind = 0,
                age = 0f,
                lifetime = RandRange(0.95f, 1.45f),
                x = 0f,
                y = 2f,
                startSize = RandRange(5.5f, 8.5f),
                endSize = RandRange(4.0f, 6.5f),
                angle = RandRange(0f, Mathf.PI * 2f),
                angularVel = dir * RandRange(2.8f, 4.8f),
                orbitRadiusX = RandRange(6.5f, 12.5f),
                orbitRadiusY = RandRange(4.5f, 10.5f),
                orbitTilt = RandRange(0f, Mathf.PI),
                seed = RandRange(0f, 100f),
                tileIndex = 6 // Bioluminescent viral spore tile
            };
        }

        private void SpawnContagionShedSpore()
        {
            int idx = FindFreeSlot();
            if (idx < 0) return;

            float a = RandRange(0f, Mathf.PI * 2f);
            float spd = RandRange(12f, 24f);
            pool[idx] = new Particle
            {
                active = true,
                subKind = 1,
                age = 0f,
                lifetime = RandRange(0.55f, 0.95f),
                x = Mathf.Cos(a) * RandRange(2f, 5f),
                y = Mathf.Sin(a) * RandRange(2f, 5f) + 2f,
                vx = Mathf.Cos(a) * spd,
                vy = Mathf.Sin(a) * spd,
                startSize = RandRange(3.2f, 5.5f),
                endSize = 1.5f,
                curlFreq = RandRange(5f, 9f),
                curlAmp = RandRange(6f, 12f),
                seed = RandRange(0f, 100f),
                tileIndex = Rand01() < 0.65f ? 6 : 7
            };
        }

        // --- 5. FREEZE (Full-Card Sinking Cold Mist & Ice Crystal Sparkles) ---
        private void SpawnFreezeColdMist()
        {
            int idx = FindFreeSlot();
            if (idx < 0) return;

            // Spawn along the card perimeter & upper body so mist cascades gently downward
            float sx = RandRange(-64f, 64f);
            float sy = RandRange(-50f, 84f);
            pool[idx] = new Particle
            {
                active = true,
                subKind = 0,
                age = 0f,
                lifetime = RandRange(1.05f, 1.75f),
                x = sx,
                y = sy,
                vx = RandRange(-6f, 6f),
                vy = RandRange(-18f, -8f), // Cold air sinks!
                startSize = RandRange(24f, 38f),
                endSize = RandRange(40f, 58f),
                angle = RandRange(0f, Mathf.PI * 2f),
                angularVel = RandRange(-0.45f, 0.45f),
                curlFreq = RandRange(1.6f, 3.0f),
                curlAmp = RandRange(5f, 10f),
                seed = RandRange(0f, 100f),
                tileIndex = 9 // Soft billowing mist cloud
            };
        }

        private void SpawnFreezeSparkle()
        {
            int idx = FindFreeSlot();
            if (idx < 0) return;

            // Prefer corners & borders of the frozen card, with occasional gentle snowflakes across the ice
            float roll = Rand01();
            float sx, sy;
            if (roll < 0.65f)
            {
                bool horizEdge = Rand01() < 0.5f;
                sx = horizEdge ? RandRange(-66f, 66f) : (Rand01() < 0.5f ? RandRange(-68f, -50f) : RandRange(50f, 68f));
                sy = horizEdge ? (Rand01() < 0.5f ? RandRange(-88f, -66f) : RandRange(66f, 88f)) : RandRange(-84f, 84f);
            }
            else
            {
                sx = RandRange(-58f, 58f);
                sy = RandRange(-76f, 78f);
            }

            pool[idx] = new Particle
            {
                active = true,
                subKind = 1,
                age = 0f,
                lifetime = RandRange(0.75f, 1.45f),
                x = sx,
                y = sy,
                vx = RandRange(-5f, 5f),
                vy = RandRange(-12f, -3f),
                startSize = RandRange(7f, 14f),
                endSize = RandRange(4f, 9f),
                angle = RandRange(0f, Mathf.PI * 2f),
                angularVel = RandRange(-1.4f, 1.4f),
                curlFreq = RandRange(3.0f, 6.0f),
                curlAmp = RandRange(4f, 9f),
                seed = RandRange(0f, 100f),
                tileIndex = Rand01() < 0.68f ? 8 : 10 // 6-point snowflake sparkle or diamond frost shard
            };
        }

        // --- 6. STEALTH (Full-Card Living Shadow Fog Veil) ---
        private void SpawnStealthFog()
        {
            int idx = FindFreeSlot();
            if (idx < 0) return;

            float dir = Rand01() < 0.5f ? 1f : -1f;
            pool[idx] = new Particle
            {
                active = true,
                subKind = 0,
                age = 0f,
                lifetime = RandRange(1.45f, 2.35f),
                x = -dir * RandRange(28f, 62f),
                y = RandRange(-74f, 68f),
                vx = dir * RandRange(16f, 30f),
                vy = RandRange(-4f, 8f),
                startSize = RandRange(42f, 64f),
                endSize = RandRange(62f, 88f),
                angle = RandRange(-0.25f, 0.25f),
                angularVel = RandRange(-0.18f, 0.18f),
                curlFreq = RandRange(1.2f, 2.4f),
                curlAmp = RandRange(5f, 10f),
                seed = RandRange(0f, 100f),
                tileIndex = Rand01() < 0.60f ? 11 : 9 // Wispy fog ribbon or soft billowing shadow cloud
            };
        }

        private void SpawnStealthMote()
        {
            int idx = FindFreeSlot();
            if (idx < 0) return;

            pool[idx] = new Particle
            {
                active = true,
                subKind = 1,
                age = 0f,
                lifetime = RandRange(1.10f, 1.85f),
                x = RandRange(-56f, 56f),
                y = RandRange(-76f, 50f),
                vx = RandRange(-6f, 6f),
                vy = RandRange(10f, 22f),
                startSize = RandRange(4.5f, 8.0f),
                endSize = 2.0f,
                curlFreq = RandRange(2.5f, 4.5f),
                curlAmp = RandRange(6f, 12f),
                seed = RandRange(0f, 100f),
                tileIndex = 7
            };
        }

        // --- 7. LEECH (Crimson-Ruby Vampiric Siphon Ring around ATK) ---
        private void SpawnLeechOrbiter()
        {
            int idx = FindFreeSlot();
            if (idx < 0) return;

            float rad = RandRange(13.5f, 17.5f);
            pool[idx] = new Particle
            {
                active = true,
                subKind = 0,
                age = 0f,
                lifetime = RandRange(0.55f, 0.95f),
                x = 0f,
                y = 0f,
                startSize = RandRange(4.0f, 7.0f),
                endSize = 1.8f,
                angle = RandRange(0f, Mathf.PI * 2f),
                angularVel = RandRange(4.2f, 6.8f),
                orbitRadiusX = rad,
                orbitRadiusY = rad,
                seed = RandRange(0f, 100f),
                tileIndex = 7
            };
        }

        private void SpawnLeechRiseSpark()
        {
            int idx = FindFreeSlot();
            if (idx < 0) return;

            float a = RandRange(0f, Mathf.PI * 2f);
            pool[idx] = new Particle
            {
                active = true,
                subKind = 1,
                age = 0f,
                lifetime = RandRange(0.45f, 0.80f),
                x = Mathf.Cos(a) * RandRange(11f, 16f),
                y = Mathf.Sin(a) * RandRange(11f, 16f),
                vx = RandRange(-8f, 8f),
                vy = RandRange(24f, 44f),
                startSize = RandRange(3.2f, 5.2f),
                endSize = 1.2f,
                curlFreq = RandRange(7f, 12f),
                curlAmp = RandRange(8f, 15f),
                seed = RandRange(0f, 100f),
                tileIndex = 3
            };
        }

        // --- 12. DIAMOND EDGE FLARE (Glowing Green/Red Flare + Subtle Micro-Sparks tracing the 45° Commander Portrait) ---
        private void SampleDiamondPerimeter(float u01, out float px, out float py, out float tx, out float ty)
        {
            Rect r = rectTransform.rect;
            float hw = r.width > 16f ? r.width * 0.5f : 66f;
            float hh = r.height > 16f ? r.height * 0.5f : 66f;
            float seg = (u01 % 1f) * 4f;
            int side = (int)seg;
            float f = seg - side;

            Vector2 a, b;
            switch (side)
            {
                case 0: a = new Vector2(0f, hh);  b = new Vector2(hw, 0f);  break; // Top -> Right
                case 1: a = new Vector2(hw, 0f);  b = new Vector2(0f, -hh); break; // Right -> Bottom
                case 2: a = new Vector2(0f, -hh); b = new Vector2(-hw, 0f); break; // Bottom -> Left
                default: a = new Vector2(-hw, 0f); b = new Vector2(0f, hh); break; // Left -> Top
            }
            px = Mathf.Lerp(a.x, b.x, f);
            py = Mathf.Lerp(a.y, b.y, f);
            Vector2 dir = (b - a).normalized;
            tx = dir.x;
            ty = dir.y;
        }

        private void SpawnDiamondFlareTrail()
        {
            int idx = FindFreeSlot();
            if (idx < 0) return;

            SampleDiamondPerimeter(diamondProgress, out float px, out float py, out float tx, out float ty);
            float ang = Mathf.Atan2(ty, tx) - Mathf.PI * 0.5f;

            pool[idx] = new Particle
            {
                active = true,
                subKind = 0,
                age = 0f,
                lifetime = RandRange(0.26f, 0.42f),
                x = px,
                y = py,
                vx = -tx * RandRange(2f, 7f),
                vy = -ty * RandRange(2f, 7f),
                startSize = RandRange(11f, 15f),
                endSize = 2.5f,
                angle = ang,
                seed = RandRange(0f, 100f),
                tileIndex = 3
            };
        }

        private void SpawnDiamondMicroSpark()
        {
            int idx = FindFreeSlot();
            if (idx < 0) return;

            SampleDiamondPerimeter(diamondProgress, out float px, out float py, out float tx, out float ty);
            // Outward normal of clockwise diamond edge
            float nx = ty;
            float ny = -tx;
            float spd = RandRange(12f, 26f);

            pool[idx] = new Particle
            {
                active = true,
                subKind = 1,
                age = 0f,
                lifetime = RandRange(0.28f, 0.48f),
                x = px + nx * RandRange(-1f, 2f),
                y = py + ny * RandRange(-1f, 2f),
                vx = nx * spd - tx * RandRange(6f, 16f),
                vy = ny * spd - ty * RandRange(6f, 16f),
                startSize = RandRange(2.4f, 4.0f),
                endSize = 0.8f,
                angle = RandRange(0f, Mathf.PI * 2f),
                curlFreq = RandRange(8f, 14f),
                curlAmp = RandRange(5f, 11f),
                seed = RandRange(0f, 100f),
                tileIndex = 3
            };
        }

        // --- 8. EVASION (Pure White Horizontal Wind Streaks Back-and-Forth at Top/Mid/Bottom in Varied Sizes) ---
        private void SpawnEvasionWhiteWind()
        {
            int idx = FindFreeSlot();
            if (idx < 0) return;

            // 50% Left -> Right, 50% Right -> Left (back-and-forth horizontal wind!)
            float dir = Rand01() < 0.5f ? 1f : -1f;
            // Varied heights favoring upper & lower bands as well as mid
            float bandRoll = Rand01();
            float sy;
            if (bandRoll < 0.40f) sy = RandRange(34f, 84f);        // Top band
            else if (bandRoll < 0.80f) sy = RandRange(-84f, -34f); // Bottom band
            else sy = RandRange(-28f, 28f);                        // Mid band

            // Varied sizes: small quick wisps (36px) to sweeping gusts (92px)
            float baseLen = RandRange(36f, 92f);

            pool[idx] = new Particle
            {
                active = true,
                subKind = 0,
                age = 0f,
                lifetime = RandRange(1.55f, 2.45f),
                x = -dir * RandRange(44f, 70f),
                y = sy,
                vx = dir * RandRange(26f, 46f),
                vy = 0f,
                startSize = baseLen,
                endSize = baseLen * RandRange(1.05f, 1.20f),
                angle = dir > 0f ? 0f : Mathf.PI, // Flip cleanly horizontally for right->left gusts
                curlFreq = RandRange(1.2f, 2.2f),
                curlAmp = RandRange(2.5f, 6f),
                seed = RandRange(0f, 100f),
                tileIndex = -1 // Full-texture real painted vfx_evasion_white_wind.png
            };
        }

        // --- 9. SACRIFICE ALTAR FIRE (Living Volcanic Flame Pit + Rising Embers + 2s Burn Surge) ---
        private void SpawnAltarFlame(float surge = 0f)
        {
            int idx = FindFreeSlot();
            if (idx < 0) return;

            float a = RandRange(0f, Mathf.PI * 2f);
            float r = Mathf.Sqrt(Rand01()) * Mathf.Lerp(19.5f, 26.5f, surge);
            int tile = (int)(Rand01() * 3f) % 3;
            float sizeBoost = 1f + surge * 0.52f;
            float velBoost = 1f + surge * 0.48f;

            pool[idx] = new Particle
            {
                active = true,
                subKind = 0,
                age = 0f,
                lifetime = RandRange(0.42f, 0.74f) * (1f + surge * 0.22f),
                x = Mathf.Cos(a) * r,
                y = Mathf.Sin(a) * r * 0.85f - 6f,
                vx = RandRange(-8f, 8f) * velBoost,
                vy = RandRange(16f, 34f) * velBoost,
                startSize = RandRange(16f, 25f) * sizeBoost,
                endSize = RandRange(7f, 13f) * sizeBoost,
                angle = RandRange(-0.45f, 0.45f),
                angularVel = RandRange(-1.8f, 1.8f),
                curlFreq = RandRange(6f, 11f),
                curlAmp = RandRange(9f, 18f) * (1f + surge * 0.35f),
                seed = RandRange(0f, 100f),
                tileIndex = tile
            };
        }

        private void SpawnAltarEmber(float surge = 0f)
        {
            int idx = FindFreeSlot();
            if (idx < 0) return;

            float a = RandRange(0f, Mathf.PI * 2f);
            float r = RandRange(3f, Mathf.Lerp(20f, 28f, surge));
            float boost = 1f + surge * 0.50f;
            pool[idx] = new Particle
            {
                active = true,
                subKind = 1,
                age = 0f,
                lifetime = RandRange(0.65f, 1.18f) * (1f + surge * 0.20f),
                x = Mathf.Cos(a) * r,
                y = Mathf.Sin(a) * r * 0.75f - 2f,
                vx = RandRange(-12f, 12f) * boost,
                vy = RandRange(30f, 62f) * boost,
                startSize = RandRange(3.2f, 5.4f) * (1f + surge * 0.35f),
                endSize = 1.1f,
                curlFreq = RandRange(7f, 13f),
                curlAmp = RandRange(12f, 22f) * boost,
                seed = RandRange(0f, 100f),
                tileIndex = 3
            };
        }

        // --- 10. CARD INCINERATE (Wide Roaring Flames + Rising Ash/Embers marching up the burning card) ---
        private void SpawnCardIncinerateFlame()
        {
            int idx = FindFreeSlot();
            if (idx < 0) return;

            int tile = (int)(Rand01() * 3f) % 3;
            pool[idx] = new Particle
            {
                active = true,
                subKind = 0,
                age = 0f,
                lifetime = RandRange(0.28f, 0.52f),
                x = RandRange(-62f, 62f),
                y = incinerateLineY + RandRange(-10f, 12f),
                vx = RandRange(-18f, 18f),
                vy = RandRange(36f, 78f),
                startSize = RandRange(28f, 46f),
                endSize = RandRange(12f, 22f),
                angle = RandRange(-0.45f, 0.45f),
                angularVel = RandRange(-2.4f, 2.4f),
                curlFreq = RandRange(7f, 13f),
                curlAmp = RandRange(14f, 28f),
                seed = RandRange(0f, 100f),
                tileIndex = tile
            };
        }

        private void SpawnCardIncinerateEmber()
        {
            int idx = FindFreeSlot();
            if (idx < 0) return;

            pool[idx] = new Particle
            {
                active = true,
                subKind = 1,
                age = 0f,
                lifetime = RandRange(0.45f, 0.85f),
                x = RandRange(-66f, 66f),
                y = incinerateLineY + RandRange(-14f, 18f),
                vx = RandRange(-28f, 28f),
                vy = RandRange(65f, 135f),
                startSize = RandRange(4.5f, 8.5f),
                endSize = 1.4f,
                curlFreq = RandRange(7f, 14f),
                curlAmp = RandRange(18f, 34f),
                seed = RandRange(0f, 100f),
                tileIndex = 3
            };
        }

        // --- 11. ENVIRONMENT FRAME FIRE (Even compact outward flames around all 4 edges of the Environment Card) ---
        private void PickEnvEdgePoint(out float px, out float py, out float nx, out float ny)
        {
            Rect r = rectTransform.rect;
            float hw = r.width > 20f ? r.width * 0.5f : 106f;
            float hh = r.height > 20f ? r.height * 0.5f : 144f;
            // Weight edge probability strictly by edge length so flame density is 100% uniform on all 4 sides!
            float perim = 2f * (hw + hh);
            float pick = Rand01() * perim;
            if (pick < hw) // Top edge
            {
                px = RandRange(-hw, hw); py = hh - 1f; nx = 0f; ny = 1f;
            }
            else if (pick < 2f * hw) // Bottom edge
            {
                px = RandRange(-hw, hw); py = -hh + 1f; nx = 0f; ny = -1f;
            }
            else if (pick < 2f * hw + hh) // Left edge
            {
                px = -hw + 1f; py = RandRange(-hh, hh); nx = -1f; ny = 0f;
            }
            else // Right edge
            {
                px = hw - 1f; py = RandRange(-hh, hh); nx = 1f; ny = 0f;
            }
        }

        private void SpawnEnvFrameFlame()
        {
            int idx = FindFreeSlot();
            if (idx < 0) return;

            PickEnvEdgePoint(out float px, out float py, out float nx, out float ny);
            float outSpd = RandRange(24f, 40f); // Compact ~11-15px outward reach (never hits End Turn dial!)
            float outAngle = Mathf.Atan2(ny, nx) - Mathf.PI * 0.5f;
            int tile = (int)(Rand01() * 3f) % 3;

            pool[idx] = new Particle
            {
                active = true,
                subKind = 0,
                age = 0f,
                lifetime = RandRange(0.32f, 0.52f),
                x = px,
                y = py,
                vx = nx * outSpd + (-ny) * RandRange(-4f, 4f),
                vy = ny * outSpd + nx * RandRange(-4f, 4f),
                startSize = RandRange(17f, 24f),
                endSize = RandRange(6f, 11f),
                angle = outAngle + RandRange(-0.18f, 0.18f),
                curlFreq = RandRange(8f, 14f),
                curlAmp = RandRange(6f, 13f),
                seed = RandRange(0f, 100f),
                tileIndex = tile
            };
        }

        private void SpawnEnvFrameSpark()
        {
            int idx = FindFreeSlot();
            if (idx < 0) return;

            PickEnvEdgePoint(out float px, out float py, out float nx, out float ny);
            float outSpd = RandRange(32f, 52f);
            float outAngle = Mathf.Atan2(ny, nx) - Mathf.PI * 0.5f;

            pool[idx] = new Particle
            {
                active = true,
                subKind = 1,
                age = 0f,
                lifetime = RandRange(0.30f, 0.50f),
                x = px + nx * 2f,
                y = py + ny * 2f,
                vx = nx * outSpd + (-ny) * RandRange(-8f, 8f),
                vy = ny * outSpd + nx * RandRange(-8f, 8f),
                startSize = RandRange(3.2f, 5.2f),
                endSize = 1.0f,
                angle = outAngle,
                curlFreq = RandRange(9f, 15f),
                curlAmp = RandRange(8f, 15f),
                seed = RandRange(0f, 100f),
                tileIndex = 3
            };
        }

        // --- 12. EVOLUTION POWER AURA (Pure Rising Ki/Arcane Energy — ZERO Fire! Strictly aligned to 148x184 card frame) ---
        private void PickEvoRimPoint(int stg, out float px, out float py, out float outX, out float outY)
        {
            Rect r = rectTransform.rect;
            float hw = r.width > 20f ? r.width * 0.5f : 74f;
            float hh = r.height > 20f ? r.height * 0.5f : 92f;
            float pad = stg == 1 ? 3.5f : (stg == 2 ? 5.0f : 6.5f);
            // Bias towards Left (36%), Right (36%), Top (20%), Bottom (8%) for iconic rising power-up energy
            float pick = Rand01();
            if (pick < 0.36f) // Left edge
            {
                px = -hw - RandRange(0f, pad);
                py = RandRange(-hh + 8f, hh - 10f);
                outX = -1f; outY = 0f;
            }
            else if (pick < 0.72f) // Right edge
            {
                px = hw + RandRange(0f, pad);
                py = RandRange(-hh + 8f, hh - 10f);
                outX = 1f; outY = 0f;
            }
            else if (pick < 0.92f) // Top edge
            {
                px = RandRange(-hw + 4f, hw - 4f);
                py = hh + RandRange(0f, pad * 0.85f);
                outX = 0f; outY = 1f;
            }
            else // Bottom rim
            {
                px = RandRange(-hw + 8f, hw - 8f);
                py = -hh - RandRange(0f, pad * 0.55f);
                outX = 0f; outY = -1f;
            }
        }

        private void SpawnEvoEnergyStream(int stg)
        {
            int idx = FindFreeSlot();
            if (idx < 0) return;

            PickEvoRimPoint(stg, out float px, out float py, out float outX, out float outY);
            float outPush = stg == 1 ? RandRange(2f, 5f) : (stg == 2 ? RandRange(4f, 8f) : RandRange(5f, 11f));
            float upVel   = stg == 1 ? RandRange(32f, 56f) : (stg == 2 ? RandRange(66f, 112f) : RandRange(96f, 152f));
            float szStart = stg == 1 ? RandRange(4.5f, 6.5f) : (stg == 2 ? RandRange(5.5f, 8.2f) : RandRange(6.5f, 9.6f));
            float szEnd   = RandRange(1.6f, 2.8f);
            float life    = stg == 1 ? RandRange(0.42f, 0.68f) : (stg == 2 ? RandRange(0.30f, 0.50f) : RandRange(0.24f, 0.42f));

            pool[idx] = new Particle
            {
                active = true,
                subKind = 0,
                age = 0f,
                lifetime = life,
                x = px + outX * 2f,
                y = py,
                vx = outX * outPush,
                vy = upVel + Mathf.Max(0f, outY) * 10f,
                startSize = szStart,
                endSize = szEnd,
                angle = -outX * RandRange(0.02f, 0.08f),
                curlFreq = RandRange(8f, 14f),
                curlAmp = RandRange(2f, 5f),
                seed = RandRange(0f, 100f),
                tileIndex = 3 // Sleek fine vertical spark streak (thin & compact!)
            };
        }

        private void SpawnEvoEnergyMote(int stg)
        {
            int idx = FindFreeSlot();
            if (idx < 0) return;

            PickEvoRimPoint(stg, out float px, out float py, out float outX, out float outY);
            float upVel = stg == 1 ? RandRange(40f, 72f) : (stg == 2 ? RandRange(78f, 130f) : RandRange(110f, 175f));

            pool[idx] = new Particle
            {
                active = true,
                subKind = 1,
                age = 0f,
                lifetime = stg == 1 ? RandRange(0.50f, 0.85f) : RandRange(0.36f, 0.62f),
                x = px + outX * RandRange(2f, 6f),
                y = py + outY * 2f,
                vx = outX * RandRange(4f, 12f),
                vy = upVel,
                startSize = stg == 1 ? RandRange(3.2f, 5.0f) : (stg == 2 ? RandRange(3.8f, 6.0f) : RandRange(4.4f, 6.8f)),
                endSize = 1.0f,
                angle = 0f,
                curlFreq = RandRange(7f, 13f),
                curlAmp = RandRange(4f, 9f),
                seed = RandRange(0f, 100f),
                tileIndex = 6 // Crisp glowing rising energy mote
            };
        }

        private void SpawnEvoThinLightningBolt()
        {
            int idx = FindFreeSlot();
            if (idx < 0) return;

            PickEvoRimPoint(3, out float px, out float py, out float outX, out float outY);
            bool isTop = outY > 0.5f;
            float rot = isTop
                ? (Mathf.PI * 0.5f + RandRange(-0.18f, 0.18f))
                : RandRange(-0.22f, 0.22f);

            pool[idx] = new Particle
            {
                active = true,
                subKind = 0,
                age = 0f,
                lifetime = RandRange(0.11f, 0.22f), // Crisp quick electric crackle!
                x = px + outX * RandRange(3f, 8f),
                y = py + outY * RandRange(2f, 6f),
                vx = 0f,
                vy = 0f,
                startSize = RandRange(15f, 21f), // Very thin delicate width!
                endSize = RandRange(13f, 18f),
                angle = rot,
                seed = RandRange(0f, 1000f),
                tileIndex = -1 // Full vfx_evo_lightning_bolt.png
            };
        }

        private Color EvaluateColor(float t, byte subKind)
        {
            switch (effectKind)
            {
                case EffectKind.Burn:
                {
                    if (subKind == 1)
                    {
                        float a = t < 0.12f ? (t / 0.12f) : (1f - Mathf.Clamp01((t - 0.55f) / 0.45f));
                        Color c = Color.Lerp(new Color(1.0f, 0.96f, 0.65f, 1f), new Color(1.0f, 0.34f, 0.04f, 1f), t);
                        c.a = a * 0.95f;
                        return c;
                    }
                    Color col;
                    if (t < 0.18f)
                        col = Color.Lerp(new Color(1.0f, 0.97f, 0.74f, 1f), new Color(1.0f, 0.60f, 0.10f, 1f), t / 0.18f);
                    else if (t < 0.58f)
                        col = Color.Lerp(new Color(1.0f, 0.60f, 0.10f, 1f), new Color(0.92f, 0.16f, 0.02f, 1f), (t - 0.18f) / 0.40f);
                    else
                        col = Color.Lerp(new Color(0.92f, 0.16f, 0.02f, 1f), new Color(0.42f, 0.03f, 0.00f, 1f), (t - 0.58f) / 0.42f);

                    float fadeIn = Mathf.Clamp01(t / 0.12f);
                    float fadeOut = 1f - Mathf.Clamp01((t - 0.42f) / 0.58f);
                    col.a = fadeIn * fadeOut * 0.72f;
                    return col;
                }

                case EffectKind.Poison:
                {
                    if (subKind == 1)
                    {
                        // Hollow acid bubble: bright lime-green, sharp pop at end of life!
                        float fadeIn = Mathf.Clamp01(t / 0.14f);
                        float popOut = t > 0.88f ? (1f - (t - 0.88f) / 0.12f) : 1f;
                        Color c = Color.Lerp(new Color(0.55f, 1.0f, 0.35f, 1f), new Color(0.18f, 0.92f, 0.28f, 1f), t);
                        c.a = fadeIn * popOut * 0.92f;
                        return c;
                    }
                    // Curling dark-emerald toxic vapor
                    Color vCol = Color.Lerp(new Color(0.32f, 0.98f, 0.22f, 1f), new Color(0.06f, 0.46f, 0.14f, 1f), t);
                    float vIn = Mathf.Clamp01(t / 0.20f);
                    float vOut = 1f - Mathf.Clamp01((t - 0.45f) / 0.55f);
                    vCol.a = vIn * vOut * 0.42f;
                    return vCol;
                }

                case EffectKind.Bleed:
                {
                    if (subKind == 0)
                    {
                        // Deep dark arterial wound glow
                        float a = Mathf.Sin(t * Mathf.PI) * 0.55f;
                        return new Color(0.52f, 0.02f, 0.06f, a);
                    }
                    // Glossy rich crimson blood teardrop (opaque wet red, fades at bottom)
                    float dIn = Mathf.Clamp01(t / 0.15f);
                    float dOut = 1f - Mathf.Clamp01((t - 0.72f) / 0.28f);
                    Color bCol = Color.Lerp(new Color(0.92f, 0.08f, 0.14f, 1f), new Color(0.62f, 0.02f, 0.06f, 1f), t);
                    bCol.a = dIn * dOut * 0.98f;
                    return bCol;
                }

                case EffectKind.Contagion:
                {
                    float cIn = Mathf.Clamp01(t / 0.18f);
                    float cOut = 1f - Mathf.Clamp01((t - 0.65f) / 0.35f);
                    Color sCol = subKind == 0
                        ? Color.Lerp(new Color(0.84f, 0.98f, 0.24f, 1f), new Color(0.46f, 0.72f, 0.10f, 1f), t)
                        : Color.Lerp(new Color(0.92f, 1.0f, 0.42f, 1f), new Color(0.42f, 0.64f, 0.08f, 1f), t);
                    sCol.a = cIn * cOut * (subKind == 0 ? 0.88f : 0.78f);
                    return sCol;
                }

                case EffectKind.Freeze:
                {
                    if (subKind == 0)
                    {
                        // Soft icy pale-cyan cold vapor sinking off the card
                        float a = Mathf.Sin(t * Mathf.PI) * 0.20f;
                        return Color.Lerp(new Color(0.76f, 0.95f, 1.0f, a), new Color(0.45f, 0.82f, 1.0f, a), t);
                    }
                    // Crisp sparkling diamond-white & ice-blue crystals
                    float twinkle = Mathf.Sin(t * Mathf.PI);
                    Color ic = Color.Lerp(new Color(0.92f, 0.99f, 1.0f, 1f), new Color(0.50f, 0.88f, 1.0f, 1f), t);
                    ic.a = twinkle * 0.90f;
                    return ic;
                }

                case EffectKind.Stealth:
                {
                    if (subKind == 0)
                    {
                        // Rich smoky midnight-indigo shadow mist drifting across the card
                        float a = Mathf.Sin(t * Mathf.PI) * 0.36f;
                        return Color.Lerp(new Color(0.06f, 0.09f, 0.18f, a), new Color(0.14f, 0.20f, 0.34f, a), t);
                    }
                    // Subtle cool moonlit phantom dust glints inside the fog
                    float aM = Mathf.Sin(t * Mathf.PI) * 0.48f;
                    return new Color(0.68f, 0.80f, 1.0f, aM);
                }

                case EffectKind.Leech:
                {
                    float a = Mathf.Sin(t * Mathf.PI);
                    Color c = subKind == 0
                        ? Color.Lerp(new Color(1.0f, 0.16f, 0.32f, 1f), new Color(0.75f, 0.04f, 0.18f, 1f), t)
                        : Color.Lerp(new Color(1.0f, 0.42f, 0.56f, 1f), new Color(0.85f, 0.06f, 0.20f, 1f), t);
                    c.a = a * (subKind == 0 ? 0.90f : 0.85f);
                    return c;
                }

                case EffectKind.AltarFire:
                case EffectKind.CardIncinerate:
                {
                    if (subKind == 1)
                    {
                        float a = t < 0.14f ? (t / 0.14f) : (1f - Mathf.Clamp01((t - 0.52f) / 0.48f));
                        Color c = Color.Lerp(new Color(1.00f, 0.94f, 0.56f, 1f), new Color(1.00f, 0.24f, 0.03f, 1f), t);
                        c.a = a * 0.94f;
                        return c;
                    }
                    Color col;
                    if (t < 0.20f)
                        col = Color.Lerp(new Color(1.00f, 0.86f, 0.42f, 1f), new Color(1.00f, 0.44f, 0.06f, 1f), t / 0.20f);
                    else if (t < 0.62f)
                        col = Color.Lerp(new Color(1.00f, 0.44f, 0.06f, 1f), new Color(0.92f, 0.10f, 0.02f, 1f), (t - 0.20f) / 0.42f);
                    else
                        col = Color.Lerp(new Color(0.92f, 0.10f, 0.02f, 1f), new Color(0.45f, 0.02f, 0.00f, 1f), (t - 0.62f) / 0.38f);

                    float fadeIn = Mathf.Clamp01(t / 0.14f);
                    float fadeOut = 1f - Mathf.Clamp01((t - 0.44f) / 0.56f);
                    col.a = fadeIn * fadeOut * 0.68f;
                    return col;
                }

                case EffectKind.EnvFrameFire:
                {
                    float intens = Mathf.Clamp01(envFlameIntensity);
                    Color baseElem = envFlameColor;
                    Color hotCore = Color.Lerp(baseElem, Color.white, 0.55f);
                    Color deepTip = Color.Lerp(baseElem, new Color(baseElem.r * 0.45f, baseElem.g * 0.45f, baseElem.b * 0.45f, 1f), 0.55f);

                    if (subKind == 1)
                    {
                        float a = (t < 0.15f ? (t / 0.15f) : (1f - Mathf.Clamp01((t - 0.50f) / 0.50f))) * 0.92f * intens;
                        Color sc = Color.Lerp(hotCore, baseElem, t);
                        sc.a = a;
                        return sc;
                    }

                    Color col = t < 0.28f
                        ? Color.Lerp(hotCore, baseElem, t / 0.28f)
                        : Color.Lerp(baseElem, deepTip, (t - 0.28f) / 0.72f);
                    float fadeIn = Mathf.Clamp01(t / 0.16f);
                    float fadeOut = 1f - Mathf.Clamp01((t - 0.42f) / 0.58f);
                    col.a = fadeIn * fadeOut * 0.68f * intens;
                    return col;
                }

                case EffectKind.DiamondEdgeFlare:
                {
                    float intens = Mathf.Clamp01(diamondFlareIntensity);
                    Color baseCol = diamondFlareColor;
                    Color hotCore = Color.Lerp(baseCol, Color.white, 0.65f);
                    if (subKind == 1)
                    {
                        float a = (1f - t) * (1f - t) * 0.90f * intens;
                        Color sc = Color.Lerp(hotCore, baseCol, t);
                        sc.a = a;
                        return sc;
                    }
                    Color col = Color.Lerp(hotCore, baseCol, Mathf.Clamp01(t * 1.4f));
                    col.a = Mathf.Pow(1f - t, 1.35f) * 0.78f * intens;
                    return col;
                }

                case EffectKind.EvolutionAura:
                {
                    int stg = Mathf.Clamp(evolutionStageLevel, 1, 3);
                    float fadeIn = Mathf.Clamp01(t / 0.14f);
                    float fadeOut = 1f - Mathf.Clamp01((t - 0.38f) / 0.62f);
                    float env = fadeIn * fadeOut;

                    Color baseCol = evolutionAuraColor;
                    if (evolutionDarkAlphaBlend)
                    {
                        // Dark Element: Deep Abyssal Purple -> Pitch Shadow-Black rising motes
                        Color darkCore = Color.Lerp(baseCol, new Color(0.48f, 0.14f, 0.78f, 1f), subKind == 1 ? 0.50f : 0.25f);
                        Color darkTail = new Color(0.05f, 0.01f, 0.09f, 1f);
                        Color dc = Color.Lerp(darkCore, darkTail, Mathf.Clamp01(t * 1.15f));
                        dc.a = env * (stg == 1 ? 0.85f : (stg == 2 ? 0.94f : 1.00f));
                        return dc;
                    }
                    Color brightCore = Color.Lerp(baseCol, Color.white, subKind == 1 ? 0.55f : 0.35f);
                    Color c = Color.Lerp(brightCore, baseCol, Mathf.Clamp01(t * 1.25f));
                    float stageAlpha = stg == 1 ? 0.78f : (stg == 2 ? 0.90f : 0.98f);
                    c.a = env * stageAlpha * (subKind == 1 ? 1.0f : 0.80f);
                    return c;
                }

                case EffectKind.EvoStage3Lightning:
                {
                    // Sharp crackling white-hot core tinted with Element Stage 3 color
                    float flash = (1f - t) * (0.76f + 0.24f * Mathf.Sin(t * 32f));
                    Color c = Color.Lerp(Color.white, evolutionAuraColor, 0.42f);
                    c.a = Mathf.Clamp01(flash) * 0.94f;
                    return c;
                }

                default: // Evasion (pure crisp white airy wind streaks)
                {
                    float a = Mathf.Sin(t * Mathf.PI) * 0.68f;
                    return new Color(1.0f, 1.0f, 1.0f, a);
                }
            }
        }

        protected override void OnPopulateMesh(VertexHelper vh)
        {
            vh.Clear();

            int vertBase = 0;

            // For Contagion, draw a subtle breathing bio-nucleus in the center so orbiting spores have a clear focal point
            if (effectKind == EffectKind.Contagion)
            {
                float pulse = 1f + 0.14f * Mathf.Sin(simTime * 4.5f);
                AddQuad(vh, ref vertBase, 0f, 2f, 7.5f * pulse, 7.5f * pulse, simTime * 0.6f, 6,
                    new Color(0.72f, 0.92f, 0.16f, 0.75f));
            }
            else if (effectKind == EffectKind.AltarFire)
            {
                // Breathing molten ember heat glow pulsing across the recessed volcanic pit (flares hot on card burn!)
                float surge = GetAltarSurgeLevel();
                float flicker = 0.88f + 0.12f * Mathf.Sin(simTime * 7.2f) * Mathf.Cos(simTime * 4.3f);
                float coreRadius = Mathf.Lerp(27f, 40f, surge) * flicker;
                Color coreCol = Color.Lerp(new Color(1.00f, 0.26f, 0.04f, 0.34f), new Color(1.00f, 0.62f, 0.14f, 0.68f), surge);
                coreCol.a *= flicker;
                AddQuad(vh, ref vertBase, 0f, surge * 5f, coreRadius, coreRadius, -simTime * (0.85f + surge * 1.4f), 0, coreCol);
            }
            else if (effectKind == EffectKind.DiamondEdgeFlare && diamondFlareIntensity > 0.01f)
            {
                // Crisp luminous comet head gliding right along the 45-degree diamond bevel!
                SampleDiamondPerimeter(diamondProgress, out float hx, out float hy, out float htx, out float hty);
                float hAng = Mathf.Atan2(hty, htx) - Mathf.PI * 0.5f;
                float intens = Mathf.Clamp01(diamondFlareIntensity);
                Color outerC = diamondFlareColor; outerC.a = 0.85f * intens;
                Color coreC = Color.Lerp(diamondFlareColor, Color.white, 0.78f); coreC.a = 0.98f * intens;
                AddQuad(vh, ref vertBase, hx, hy, 11f, 20f, hAng, 3, outerC);
                AddQuad(vh, ref vertBase, hx, hy, 5.5f, 11f, hAng, 3, coreC);
            }

            for (int i = 0; i < MaxParticles; i++)
            {
                if (!pool[i].active) continue;
                ref readonly Particle p = ref pool[i];
                float t = Mathf.Clamp01(p.age / p.lifetime);

                float size = Mathf.Lerp(p.startSize, p.endSize, t);
                float stretchY = 1.0f;

                if (effectKind == EffectKind.Burn || effectKind == EffectKind.AltarFire || effectKind == EffectKind.CardIncinerate || effectKind == EffectKind.EnvFrameFire)
                {
                    if (p.subKind == 0)
                    {
                        float swell = t < 0.20f ? Mathf.Lerp(0.7f, 1.12f, t / 0.20f) : Mathf.Lerp(1.12f, 0.42f, (t - 0.20f) / 0.80f);
                        size *= swell;
                        stretchY = Mathf.Lerp(1.08f, 1.44f, t);
                    }
                    else
                    {
                        stretchY = 1.60f;
                    }
                }
                else if (effectKind == EffectKind.Bleed && p.subKind == 1)
                {
                    // Stretch blood teardrop slightly as it accelerates downward
                    stretchY = Mathf.Lerp(1.10f, 1.55f, t);
                }
                else if (effectKind == EffectKind.Evasion)
                {
                    // Natural sleek aspect ratio of vfx_evasion_white_wind.png
                    stretchY = 0.28f;
                }
                else if (effectKind == EffectKind.EvolutionAura)
                {
                    // Sleek rising sparks (subKind 0) & crisp glowing motes (subKind 1)
                    stretchY = p.subKind == 0 ? 2.25f : 1.0f;
                }
                else if (effectKind == EffectKind.EvoStage3Lightning)
                {
                    // Very slim, tall, razor-thin lightning arcs (03.jpeg)!
                    stretchY = 3.15f;
                }

                AddQuad(vh, ref vertBase, p.x, p.y, size * 0.5f, size * 0.5f * stretchY, p.angle, p.tileIndex,
                    EvaluateColor(t, p.subKind));
            }
        }

        private static void AddQuad(VertexHelper vh, ref int vertBase,
            float px, float py, float hx, float hy, float angle, int tileIndex, Color col)
        {
            float cosA = Mathf.Cos(angle);
            float sinA = Mathf.Sin(angle);

            Vector2 c0 = new Vector2(-hx * cosA - (-hy) * sinA + px, -hx * sinA + (-hy) * cosA + py);
            Vector2 c1 = new Vector2(-hx * cosA - (hy) * sinA + px, -hx * sinA + (hy) * cosA + py);
            Vector2 c2 = new Vector2(hx * cosA - (hy) * sinA + px, hx * sinA + (hy) * cosA + py);
            Vector2 c3 = new Vector2(hx * cosA - (-hy) * sinA + px, hx * sinA + (-hy) * cosA + py);

            // Dedicated UV modes: -10 = Left half (01 Ki Wisp), -11 = Right half (03 Lightning Bolt), <0 = Full texture, >=0 = 4x3 atlas
            float u0, u1, v0, v1;
            if (tileIndex == -10)
            {
                u0 = 0.005f; u1 = 0.495f;
                v0 = 0.005f; v1 = 0.995f;
            }
            else if (tileIndex == -11)
            {
                u0 = 0.505f; u1 = 0.995f;
                v0 = 0.005f; v1 = 0.995f;
            }
            else if (tileIndex < 0)
            {
                u0 = 0.005f; u1 = 0.995f;
                v0 = 0.005f; v1 = 0.995f;
            }
            else
            {
                int colIdx = tileIndex & 3;
                int rowIdx = tileIndex >> 2;
                u0 = colIdx * 0.25f + 0.008f;
                u1 = (colIdx + 1) * 0.25f - 0.008f;
                const float rowH = 1f / 3f;
                v1 = 1f - rowIdx * rowH - 0.006f;
                v0 = 1f - (rowIdx + 1) * rowH + 0.006f;
            }

            UIVertex v = UIVertex.simpleVert;
            v.color = col;

            v.position = c0; v.uv0 = new Vector2(u0, v0); vh.AddVert(v);
            v.position = c1; v.uv0 = new Vector2(u0, v1); vh.AddVert(v);
            v.position = c2; v.uv0 = new Vector2(u1, v1); vh.AddVert(v);
            v.position = c3; v.uv0 = new Vector2(u1, v0); vh.AddVert(v);

            vh.AddTriangle(vertBase, vertBase + 1, vertBase + 2);
            vh.AddTriangle(vertBase, vertBase + 2, vertBase + 3);
            vertBase += 4;
        }
    }
}
