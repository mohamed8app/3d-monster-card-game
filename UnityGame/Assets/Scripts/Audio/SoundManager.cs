using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using MonsterCardGame.Data;

namespace MonsterCardGame.Audio
{
    /// <summary>
    /// Pure Asset Sound Effects Manager.
    /// Plays only authentic audio assets loaded from Resources/Audio/SFX (zero synthetic/procedural tones).
    /// </summary>
    public class SoundManager : MonoBehaviour
    {
        private static SoundManager _instance;
        public static SoundManager Instance
        {
            get
            {
                if (_instance == null)
                {
                    GameObject go = new GameObject("SoundManager");
                    _instance = go.AddComponent<SoundManager>();
                    if (Application.isPlaying) DontDestroyOnLoad(go);
                }
                return _instance;
            }
        }

        [Header("Audio Channels")]
        private AudioSource sfxSource;
        private AudioSource signatureSfxSource;
        private AudioSource bgmSource;
        private AudioSource bgmCrossfadeSource;

        [Header("Audio Settings")]
        [Range(0f, 1f)] public float sfxVolume = 0.88f;
        [Range(0f, 1f)] public float signatureSfxVolume = 0.95f;
        [Range(0f, 1f)] public float ambientVolume = 0.75f;
        [Range(0f, 1f)] public float bgmVolume = 0.72f;
        public bool IsBgmMuted { get; private set; }
        public bool IsSfxMuted { get; private set; }
        public bool IsAmbientMuted { get; private set; }
        public float EffectiveAmbientVolume => IsAmbientMuted ? 0f : Mathf.Clamp01(ambientVolume);
        public float EffectiveSfxVolume => IsSfxMuted ? 0f : Mathf.Clamp01(sfxVolume);

        private const string PrefSfxVol = "DeckOfVeils_SfxVolume";
        private const string PrefSfxMute = "DeckOfVeils_SfxMuted";
        private const string PrefAmbVol = "DeckOfVeils_AmbVolume";
        private const string PrefAmbMute = "DeckOfVeils_AmbMuted";
        private const string PrefBgmVol = "DeckOfVeils_BgmVolume";
        private const string PrefBgmMute = "DeckOfVeils_BgmMuted";

        private readonly Dictionary<string, AudioClip> sfxClips = new Dictionary<string, AudioClip>();
        private readonly Dictionary<string, AudioClip> spellClips = new Dictionary<string, AudioClip>();
        private readonly Dictionary<string, AudioClip> monsterClips = new Dictionary<string, AudioClip>();
        private readonly Dictionary<string, AudioClip> envClips = new Dictionary<string, AudioClip>();
        private readonly Dictionary<string, AudioClip> leaderClips = new Dictionary<string, AudioClip>();
        private readonly Dictionary<string, AudioClip> bgmClips = new Dictionary<string, AudioClip>();
        private readonly Dictionary<string, float> lastPlayTimes = new Dictionary<string, float>();
        private Coroutine bgmFadeCoroutine;
        private Coroutine bgmDelayCoroutine;
        private string activeBgmKey = "";
        private string lastMainMenuBgmKey = "";
        private string lastBattleBgmKey = "";
        private string lastClimaxBgmKey = "";
        private bool hasPlayedInitialMenuBgm = false;
        private bool bgmStopping = false;
        private bool bgmTransitioning = false;

        // Adaptive Battle BGM state & mixing
        private const float BattleBgmVolumeScale = 0.68f;
        private const float MainMenuInitialDelaySeconds = 2.5f;
        private const int BattleClimaxHpAbsolute = 120;
        private bool isBattleBgmActive = false;
        private bool isBattleClimaxActive = false;
        public bool IsBattleClimaxActive => isBattleClimaxActive;

        // Smooth Auto-Ducking state (for Covenant Cut-Ins, Leader Skills, etc.)
        private float bgmBaseMix = 0f;
        private float bgmCrossfadeMix = 0f;
        private float bgmDuckMultiplier = 1f;
        private float bgmDuckTarget = 1f;
        private float bgmDuckHoldUntil = 0f;
        private float bgmDuckAttackSpeed = 8f;
        private float bgmDuckReleaseSpeed = 2.5f;

        private void Awake()
        {
            if (_instance != null && _instance != this)
            {
                Destroy(gameObject);
                return;
            }
            _instance = this;
            if (Application.isPlaying) DontDestroyOnLoad(gameObject);

            LoadAudioPreferences();
            InitializeAudioSources();
            LoadAllAudioClips();
        }

        private void LoadAudioPreferences()
        {
            sfxVolume = Mathf.Clamp01(PlayerPrefs.GetFloat(PrefSfxVol, sfxVolume));
            signatureSfxVolume = Mathf.Clamp01(sfxVolume * 1.08f);
            IsSfxMuted = PlayerPrefs.GetInt(PrefSfxMute, 0) != 0;

            ambientVolume = Mathf.Clamp01(PlayerPrefs.GetFloat(PrefAmbVol, ambientVolume));
            IsAmbientMuted = PlayerPrefs.GetInt(PrefAmbMute, 0) != 0;

            bgmVolume = Mathf.Clamp01(PlayerPrefs.GetFloat(PrefBgmVol, bgmVolume));
            IsBgmMuted = PlayerPrefs.GetInt(PrefBgmMute, 0) != 0;
        }

        private void SaveAudioPreferences()
        {
            PlayerPrefs.SetFloat(PrefSfxVol, sfxVolume);
            PlayerPrefs.SetInt(PrefSfxMute, IsSfxMuted ? 1 : 0);
            PlayerPrefs.SetFloat(PrefAmbVol, ambientVolume);
            PlayerPrefs.SetInt(PrefAmbMute, IsAmbientMuted ? 1 : 0);
            PlayerPrefs.SetFloat(PrefBgmVol, bgmVolume);
            PlayerPrefs.SetInt(PrefBgmMute, IsBgmMuted ? 1 : 0);
            PlayerPrefs.Save();
        }

        private void InitializeAudioSources()
        {
            sfxSource = gameObject.AddComponent<AudioSource>();
            sfxSource.playOnAwake = false;
            sfxSource.spatialBlend = 0f;
            sfxSource.pitch = 1f;

            // Dedicated pure unpitched source for Spells, Signature Monsters, Environments, and Leaders
            signatureSfxSource = gameObject.AddComponent<AudioSource>();
            signatureSfxSource.playOnAwake = false;
            signatureSfxSource.spatialBlend = 0f;
            signatureSfxSource.pitch = 1f;

            // Dedicated smooth-looping dual BGM channels (Main Menu / Deck Builder / Adaptive Battle BGM Crossfade)
            bgmSource = CreateBgmAudioSource();
            bgmCrossfadeSource = CreateBgmAudioSource();
        }

        private AudioSource CreateBgmAudioSource()
        {
            AudioSource src = gameObject.AddComponent<AudioSource>();
            src.playOnAwake = false;
            src.loop = true;
            src.spatialBlend = 0f;
            src.pitch = 1f;
            src.priority = 0;
            src.ignoreListenerPause = true;
            src.bypassEffects = true;
            src.volume = 0f;
            return src;
        }

        private float GetActiveBgmScale()
        {
            return isBattleBgmActive ? BattleBgmVolumeScale : 1.0f;
        }

        private void ApplyBgmChannelVolumes()
        {
            float master = IsBgmMuted ? 0f : (bgmVolume * GetActiveBgmScale() * bgmDuckMultiplier);
            if (bgmSource != null)
            {
                bgmSource.volume = Mathf.Clamp01(bgmBaseMix * master);
            }
            if (bgmCrossfadeSource != null)
            {
                bgmCrossfadeSource.volume = Mathf.Clamp01(bgmCrossfadeMix * master);
            }
        }

        private void Update()
        {
            if (!bgmStopping && !bgmTransitioning && !string.IsNullOrEmpty(activeBgmKey) && bgmSource != null && bgmSource.clip != null)
            {
                if (!bgmSource.isPlaying && bgmSource.clip.loadState == AudioDataLoadState.Loaded)
                {
                    bgmSource.loop = true;
                    bgmSource.Play();
                }
            }

            // Smooth Auto-Ducking envelope
            float now = Time.unscaledTime;
            float desiredDuck = (now < bgmDuckHoldUntil) ? bgmDuckTarget : 1f;
            if (!Mathf.Approximately(bgmDuckMultiplier, desiredDuck))
            {
                float speed = (desiredDuck < bgmDuckMultiplier) ? bgmDuckAttackSpeed : bgmDuckReleaseSpeed;
                bgmDuckMultiplier = Mathf.MoveTowards(bgmDuckMultiplier, desiredDuck, Time.unscaledDeltaTime * speed);
                ApplyBgmChannelVolumes();
            }
        }

        public void ReloadAudioClips()
        {
            LoadAllAudioClips();
        }

        private void LoadAllAudioClips()
        {
            sfxClips.Clear();
            spellClips.Clear();
            monsterClips.Clear();
            envClips.Clear();
            leaderClips.Clear();
            bgmClips.Clear();

            // Load every pure audio asset anywhere under Resources/Audio/SFX
            LoadClipsInto("Audio/SFX", sfxClips);
            LoadClipsInto("Audio/SFX/Spells", spellClips);
            LoadClipsInto("Audio/SFX/Monsters", monsterClips);
            LoadClipsInto("Audio/SFX/Environments", envClips);
            LoadClipsInto("Audio/SFX/Leaders", leaderClips);
            LoadClipsInto("Audio/BGM", bgmClips);

            Debug.Log($"🔊 [SoundManager] Pure Audio Loaded: {sfxClips.Count} Total SFX | {spellClips.Count} Spells | {monsterClips.Count} Monsters | {envClips.Count} Environments | {leaderClips.Count} Leaders | {bgmClips.Count} BGM");
        }

        private static void LoadClipsInto(string resourceFolder, Dictionary<string, AudioClip> target)
        {
            AudioClip[] clips = Resources.LoadAll<AudioClip>(resourceFolder);
            if (clips == null) return;

            foreach (var clip in clips)
            {
                if (clip == null || string.IsNullOrEmpty(clip.name)) continue;
                string key = clip.name.Trim().ToLowerInvariant();
                target[key] = clip;
            }
        }

        private bool CheckCooldown(string key, float minInterval)
        {
            if (minInterval <= 0f) return true;
            float now = Time.unscaledTime;
            if (lastPlayTimes.TryGetValue(key, out float prev) && (now - prev) < minInterval)
            {
                return false;
            }
            lastPlayTimes[key] = now;
            return true;
        }

        private bool PlayClip(AudioClip clip, AudioSource channel, float volume, float pitchVariance = 0f, float minInterval = 0f, string cooldownKey = null)
        {
            if (IsSfxMuted || clip == null || channel == null) return false;

            string key = cooldownKey ?? clip.name;
            if (!CheckCooldown(key, minInterval)) return false;

            channel.pitch = (pitchVariance > 0.001f) ? (1.0f + Random.Range(-pitchVariance, pitchVariance)) : 1.0f;
            channel.PlayOneShot(clip, volume);
            return true;
        }

        public AudioClip FindClipByKey(string key)
        {
            if (string.IsNullOrEmpty(key)) return null;
            string k = key.Trim().ToLowerInvariant();
            if (sfxClips.TryGetValue(k, out AudioClip c) && c != null) return c;
            if (leaderClips.TryGetValue(k, out c) && c != null) return c;
            if (spellClips.TryGetValue(k, out c) && c != null) return c;
            if (monsterClips.TryGetValue(k, out c) && c != null) return c;
            if (envClips.TryGetValue(k, out c) && c != null) return c;
            if (bgmClips.TryGetValue(k, out c) && c != null) return c;
            return null;
        }

        public bool PlaySFX(string clipName, float pitchVariance = 0.02f, float volumeScale = 1.0f, float minInterval = 0f)
        {
            if (string.IsNullOrEmpty(clipName) || sfxSource == null) return false;
            string key = clipName.Trim().ToLowerInvariant();
            if (!sfxClips.TryGetValue(key, out AudioClip clip) || clip == null) return false;

            return PlayClip(clip, sfxSource, sfxVolume * Mathf.Clamp01(volumeScale), pitchVariance, minInterval, key);
        }

        public bool PlayFirstAvailable(float pitchVariance, float volumeScale, float minInterval, params string[] keys)
        {
            if (keys == null) return false;
            foreach (var k in keys)
            {
                if (string.IsNullOrEmpty(k)) continue;
                string normalized = k.Trim().ToLowerInvariant();
                if (sfxClips.TryGetValue(normalized, out AudioClip clip) && clip != null)
                {
                    return PlayClip(clip, sfxSource, sfxVolume * Mathf.Clamp01(volumeScale), pitchVariance, minInterval, normalized);
                }
            }
            return false;
        }

        #region Core Gameplay & UI SFX

        public void PlayMatchStart() => PlaySFX("match_start", 0f, 1f, 0.25f);
        public void PlayTurnStart(bool isPlayerTurn)
        {
            if (isPlayerTurn) PlayFirstAvailable(0f, 0.95f, 0.40f, "turn_start_player", "turn_switch", "turn_start");
            else PlayFirstAvailable(0f, 0.88f, 0.40f, "turn_start_enemy", "turn_switch", "turn_start");
        }
        public void PlayTurnEnd() { /* Disabled: turn_switch handles both manual and automatic turn transitions */ }
        public void PlayCombatStart() { /* Disabled: attack button ui_click + 3-tier card_attack handle combat audio cleanly */ }

        public void PlayCardDraw() => PlaySFX("card_draw", 0.03f, 0.9f, 0.06f);
        public void PlayCardHover() => PlaySFX("card_hover", 0.02f, 0.45f, 0.09f);
        public void PlayCardSelect() => PlaySFX("card_select", 0.02f, 0.75f, 0.02f);
        public void PlayCardSacrifice() => PlaySFX("card_sacrifice", 0.02f, 1f, 0.08f);
        public void PlayCardPlay() => PlayFirstAvailable(0.02f, 1f, 0.05f, "card_summon", "card_play");

        public void PlayCardAttack(int effectiveAtk = 8)
        {
            // 3-Tier Dynamic Attack Weight based on live combat ATK (after Buffs/Auras/Environments):
            // 1..6 -> card_attack_light | 7..12 -> card_attack (Medium) | 13+ -> card_attack_heavy
            if (effectiveAtk >= 13)
                PlayFirstAvailable(0.02f, 1.0f, 0.05f, "card_attack_heavy", "card_attack");
            else if (effectiveAtk <= 6)
                PlayFirstAvailable(0.03f, 1.0f, 0.05f, "card_attack_light", "card_attack");
            else
                PlaySFX("card_attack", 0.03f, 1f, 0.05f);
        }
        public void PlayCardHit() { /* Disabled: physical strike impact is handled by 3-tier card_attack */ }
        public void PlaySkillHit() => PlaySFX("skill_hit", 0.03f, 0.85f, 0.06f);
        public void PlayCardImmune() => PlayFirstAvailable(0.02f, 0.95f, 0.08f, "card_immune", "card_shield_block");
        public void PlayCardEvade() => PlayFirstAvailable(0.03f, 0.92f, 0.08f, "card_evade", "card_shield_block");
        public void PlayCardShieldBlock() => PlayCardImmune();
        public void PlayCovenantBind(CardData covCard = null)
        {
            AudioClip clip = FindClipByKey("covenant_bind");
            if (clip != null)
            {
                DuckBgm(Mathf.Max(1.6f, clip.length), 0.35f);
                PlayClip(clip, signatureSfxSource, signatureSfxVolume, 0f, 0.15f, "covenant_bind");
            }
        }
        public void PlayCardDeath(bool isBarrier = false)
        {
            if (isBarrier) PlayFirstAvailable(0.02f, 1f, 0.07f, "barrier_death", "card_death");
            else PlaySFX("card_death", 0.02f, 1f, 0.07f);
        }

        public void PlayHpDamage() { /* Disabled: attacks, skills & spells carry their own impact audio */ }
        public void PlayHpHeal() { /* Disabled: healing spells & skills carry their own audio */ }

        public void PlayUiHover() => PlaySFX("ui_hover", 0.03f, 0.55f, 0.06f);
        public void PlayUiClick() => PlaySFX("ui_click", 0.02f, 0.85f, 0.04f);
        public void PlayUiBack() => PlaySFX("ui_back", 0.02f, 0.85f, 0.05f);
        public void PlayInvalidAction() => PlaySFX("error_invalid", 0.01f, 0.85f, 0.12f);
        public void PlayVictory() => PlaySFX("victory", 0f, 1f, 0.5f);
        public void PlayDefeat() => PlaySFX("defeat", 0f, 1f, 0.5f);

        #endregion

        #region Signature Spells, Monsters, Environments & Leaders

        public void PlaySpellCast(CardData spellCard)
        {
            if (spellCard == null)
            {
                PlaySFX("spell_cast", 0f, 1f, 0.08f);
                return;
            }

            AudioClip clip = null;
            string idKey = $"spell_{spellCard.id}";
            if (!spellClips.TryGetValue(idKey, out clip) && !string.IsNullOrEmpty(spellCard.name))
            {
                spellClips.TryGetValue($"spell_{spellCard.name.Trim().ToLowerInvariant()}", out clip);
            }

            if (clip == null && !string.IsNullOrEmpty(spellCard.playstyle))
            {
                string psBase = $"spell_{spellCard.playstyle.Trim().ToLowerInvariant()}";
                AudioClip v1 = null, v2 = null;
                if (!spellClips.TryGetValue($"{psBase}_1", out v1)) sfxClips.TryGetValue($"{psBase}_1", out v1);
                if (!spellClips.TryGetValue($"{psBase}_2", out v2)) sfxClips.TryGetValue($"{psBase}_2", out v2);

                if (v1 != null && v2 != null)
                {
                    clip = (Random.value < 0.5f) ? v1 : v2;
                }
                else if (v1 != null)
                {
                    clip = v1;
                }
                else if (v2 != null)
                {
                    clip = v2;
                }
                else if (!spellClips.TryGetValue(psBase, out clip))
                {
                    sfxClips.TryGetValue(psBase, out clip);
                }
            }

            if (clip == null)
            {
                string blob = $"{spellCard.name} {spellCard.description} {spellCard.element} {spellCard.role}".ToLowerInvariant();
                string archKey = "spell_utility";
                if (blob.Contains("freeze") || blob.Contains("frost") || blob.Contains("ice") || blob.Contains("glaci") || blob.Contains("blizzard"))
                    archKey = "spell_ice";
                else if (blob.Contains("poison") || blob.Contains("venom") || blob.Contains("acid") || blob.Contains("toxic") || blob.Contains("plague") || blob.Contains("corros"))
                    archKey = "spell_poison";
                else if (blob.Contains("lightning") || blob.Contains("thunder") || blob.Contains("storm") || blob.Contains("volt") || blob.Contains("starfall") || blob.Contains("bolt"))
                    archKey = "spell_lightning";
                else if (blob.Contains("burn") || blob.Contains("fire") || blob.Contains("flame") || blob.Contains("pyro") || blob.Contains("meteor") || blob.Contains("inferno") || blob.Contains("ember") || blob.Contains("scorch"))
                    archKey = "spell_fire";
                else if (blob.Contains("earth") || blob.Contains("quake") || blob.Contains("stone") || blob.Contains("seismic") || blob.Contains("crush") || blob.Contains("boulder"))
                    archKey = "spell_earth";
                else if (blob.Contains("curse") || blob.Contains("silence") || blob.Contains("destroy") || blob.Contains("execute") || blob.Contains("reaper") || blob.Contains("shadow") || blob.Contains("dark") || blob.Contains("bleed") || blob.Contains("drain") || blob.Contains("spy") || blob.Contains("void") || blob.Contains("root"))
                    archKey = "spell_shadow";
                else if (blob.Contains("heal") || blob.Contains("restore") || blob.Contains("cleanse") || blob.Contains("shield") || blob.Contains("ward") || blob.Contains("bless") || blob.Contains("grant") || blob.Contains("boost") || blob.Contains("double strike") || blob.Contains("immune") || blob.Contains("buff"))
                    archKey = "spell_buff_heal";

                if (!spellClips.TryGetValue(archKey, out clip))
                {
                    sfxClips.TryGetValue(archKey, out clip);
                }
            }

            if (clip == null)
            {
                if (!spellClips.TryGetValue("spell_utility", out clip))
                    sfxClips.TryGetValue("spell_cast", out clip);
            }

            if (clip != null)
            {
                // Monumental BGM ducking for apex Tier 7 Ultimate Spells (1 per Playstyle = 10 Ultimates)
                if (spellCard.tier_num >= 7 || spellCard.cost >= 7)
                {
                    DuckBgm(Mathf.Max(2.2f, clip.length), 0.28f);
                }
                PlayClip(clip, signatureSfxSource, signatureSfxVolume, 0f, 0.05f, idKey);
            }
        }

        public bool TryPlayMonsterSignatureClip(CardData monsterCard, string suffix)
        {
            if (monsterCard == null || string.IsNullOrEmpty(suffix)) return false;

            AudioClip clip = null;
            string cleanSuffix = suffix.Trim().ToLowerInvariant();
            string idKey = $"monster_{monsterCard.id}_{cleanSuffix}";

            if (!monsterClips.TryGetValue(idKey, out clip) && !string.IsNullOrEmpty(monsterCard.name))
            {
                monsterClips.TryGetValue($"monster_{monsterCard.name.Trim().ToLowerInvariant()}_{cleanSuffix}", out clip);
            }

            if (clip != null)
            {
                return PlayClip(clip, signatureSfxSource, signatureSfxVolume, 0f, 0.05f, idKey);
            }
            return false;
        }

        public void PlayMonsterSummon(CardData monsterCard)
        {
            if (monsterCard != null && monsterCard.is_barrier)
            {
                PlayFirstAvailable(0.02f, 1f, 0.05f, "barrier_summon", "card_summon", "card_play");
                return;
            }
            if (!TryPlayMonsterSignatureClip(monsterCard, "summon"))
            {
                PlayFirstAvailable(0.02f, 1f, 0.05f, "card_summon", "card_play");
            }
        }

        public void PlayMonsterSkill(CardData monsterCard)
        {
            if (!TryPlayMonsterSignatureClip(monsterCard, "skill"))
            {
                PlayFirstAvailable(0.02f, 1f, 0.05f, "monster_skill", "card_attack");
            }
        }

        public void PlayMonsterEvolution(CardData monsterCard, int newStage)
        {
            string stageSuffix = newStage >= 3 ? "evolve_s3" : "evolve_s2";
            if (TryPlayMonsterSignatureClip(monsterCard, stageSuffix) ||
                TryPlayMonsterSignatureClip(monsterCard, "evolve"))
            {
                return;
            }

            if (newStage >= 3)
            {
                PlayFirstAvailable(0f, 1f, 0.05f,
                    "monster_evolve_s3", "monster_evolve_s2", "monster_evolve", "leader_deploy", "env_activate");
            }
            else
            {
                PlayFirstAvailable(0f, 1f, 0.05f,
                    "monster_evolve_s2", "monster_evolve", "env_activate", "leader_deploy");
            }
        }

        public void PlayHiddenStanceTrigger(CardData monsterCard = null)
        {
            if (monsterCard != null && TryPlayMonsterSignatureClip(monsterCard, "hidden_trigger"))
            {
                return;
            }

            AudioClip clip = null;
            string key = "hidden_stance_trigger";

            // 3-Tier Hidden Dual-Stance (A/B) Trigger SFX:
            // T1-T2 -> hidden_stance_trigger_light | T3-T5 -> hidden_stance_trigger_medium | T6-T7 -> hidden_stance_trigger (Legendary)
            int tier = 0;
            if (monsterCard != null)
            {
                tier = (monsterCard.tier_num >= 1 && monsterCard.tier_num <= 7)
                    ? monsterCard.tier_num
                    : Mathf.Clamp(monsterCard.cost, 1, 7);

                string bandKey = (tier <= 2) ? "hidden_stance_trigger_light"
                               : (tier <= 5) ? "hidden_stance_trigger_medium"
                                             : "hidden_stance_trigger";

                if (sfxClips.TryGetValue(bandKey, out clip) && clip != null)
                {
                    key = bandKey;
                }
            }

            if (clip == null && !sfxClips.TryGetValue("hidden_stance_trigger", out clip))
            {
                sfxClips.TryGetValue("trap_trigger", out clip);
            }
            if (clip != null)
            {
                // Subtle BGM ducking for Legendary ambush reveals (T6 & T7)
                if (tier >= 7) DuckBgm(Mathf.Max(2.0f, clip.length), 0.30f);
                else if (tier == 6) DuckBgm(Mathf.Max(1.5f, clip.length), 0.45f);

                PlayClip(clip, signatureSfxSource, signatureSfxVolume, 0f, 0.08f, key);
                return;
            }
            PlayFirstAvailable(0f, 1f, 0.08f, "hidden_stance_trigger", "monster_skill", "spell_cast");
        }

        public void PlayEnvironmentActivate(EnvironmentCardData env)
        {
            AudioClip clip = null;
            string key = "env_activate";
            if (env != null && !string.IsNullOrEmpty(env.element))
            {
                string rawElem = env.element.Trim().ToLowerInvariant();
                string elemKey = $"env_{rawElem}";
                if (envClips.TryGetValue(elemKey, out clip) || sfxClips.TryGetValue(elemKey, out clip))
                {
                    key = elemKey;
                }
                else if (rawElem == "sand" && (envClips.TryGetValue("env_desert", out clip) || sfxClips.TryGetValue("env_desert", out clip)))
                {
                    key = "env_desert";
                }
            }

            if (clip == null && !envClips.TryGetValue("env_activate", out clip))
            {
                sfxClips.TryGetValue("env_activate", out clip);
            }

            if (clip != null)
            {
                PlayClip(clip, signatureSfxSource, signatureSfxVolume, 0f, 0.12f, key);
            }
        }

        public void PlayLeaderDeploy(CardData leaderCard)
        {
            AudioClip clip = null;
            string key = "leader_deploy";
            if (leaderCard != null)
            {
                string idKey = $"leader_{leaderCard.id}";
                if (leaderClips.TryGetValue(idKey, out clip) || sfxClips.TryGetValue(idKey, out clip))
                {
                    key = idKey;
                }
                else if (!string.IsNullOrEmpty(leaderCard.tribe))
                {
                    string clanKey = $"leader_{leaderCard.tribe.Trim().ToLowerInvariant()}";
                    if (leaderClips.TryGetValue(clanKey, out clip) || sfxClips.TryGetValue(clanKey, out clip))
                    {
                        key = clanKey;
                    }
                }
            }

            if (clip == null && !leaderClips.TryGetValue("leader_deploy", out clip))
            {
                sfxClips.TryGetValue("leader_deploy", out clip);
            }

            if (clip != null)
            {
                PlayClip(clip, signatureSfxSource, signatureSfxVolume, 0f, 0.12f, key);
            }
        }

        private void CancelPendingBgmDelay()
        {
            if (bgmDelayCoroutine != null)
            {
                StopCoroutine(bgmDelayCoroutine);
                bgmDelayCoroutine = null;
            }
        }

        private IEnumerator PlayMainMenuBgmDelayedRoutine(float delaySeconds, float fadeInDuration)
        {
            float elapsed = 0f;
            while (elapsed < delaySeconds)
            {
                elapsed += Time.unscaledDeltaTime;
                yield return null;
            }
            bgmDelayCoroutine = null;
            if (!isBattleBgmActive)
            {
                string chosenKey = PickRandomMainMenuBgmKey();
                PlayBGM(chosenKey, fadeInDuration);
            }
        }

        private string PickRandomMainMenuBgmKey()
        {
            var pool = new List<string>();
            foreach (var kv in bgmClips)
            {
                if (kv.Value == null) continue;
                if (kv.Key.StartsWith("bgm_main_menu")) pool.Add(kv.Key);
            }

            if (pool.Count == 0) return "bgm_main_menu";
            if (pool.Count == 1)
            {
                lastMainMenuBgmKey = pool[0];
                return pool[0];
            }

            var filtered = pool.FindAll(k => k != lastMainMenuBgmKey);
            if (filtered.Count == 0) filtered = pool;

            string chosen = filtered[Random.Range(0, filtered.Count)];
            lastMainMenuBgmKey = chosen;
            return chosen;
        }

        private string PickRandomBattleBgmKey(bool isClimax)
        {
            var pool = new List<string>();
            foreach (var kv in bgmClips)
            {
                if (kv.Value == null) continue;
                string k = kv.Key;
                if (isClimax)
                {
                    if (k.StartsWith("bgm_battle_climax")) pool.Add(k);
                }
                else
                {
                    if (k.StartsWith("bgm_battle") && !k.StartsWith("bgm_battle_climax")) pool.Add(k);
                }
            }

            if (pool.Count == 0) return isClimax ? "bgm_battle_climax" : "bgm_battle_main";
            if (pool.Count == 1) return pool[0];

            string lastKey = isClimax ? lastClimaxBgmKey : lastBattleBgmKey;
            var filtered = pool.FindAll(k => k != lastKey);
            if (filtered.Count == 0) filtered = pool;

            string chosen = filtered[Random.Range(0, filtered.Count)];
            if (isClimax) lastClimaxBgmKey = chosen;
            else lastBattleBgmKey = chosen;
            return chosen;
        }

        public void PlayMainMenuBgm(float fadeInDuration = 1.6f)
        {
            CancelPendingBgmDelay();
            isBattleBgmActive = false;
            isBattleClimaxActive = false;

            if (!hasPlayedInitialMenuBgm)
            {
                hasPlayedInitialMenuBgm = true;
                bgmDelayCoroutine = StartCoroutine(PlayMainMenuBgmDelayedRoutine(MainMenuInitialDelaySeconds, fadeInDuration));
                return;
            }

            // If a main-menu track is already playing cleanly, keep it going instead of cutting it mid-phrase
            if (bgmSource != null && bgmSource.isPlaying && !bgmStopping && activeBgmKey.StartsWith("bgm_main_menu"))
            {
                if (bgmBaseMix < 0.98f)
                {
                    StartBgmFade(1f, Mathf.Max(0.25f, fadeInDuration * 0.5f), stopOnZero: false);
                }
                else
                {
                    ApplyBgmChannelVolumes();
                }
                return;
            }

            string chosenKey = PickRandomMainMenuBgmKey();
            PlayBGM(chosenKey, fadeInDuration);
        }

        public void StartBattleBgm(float fadeInDuration = 1.6f)
        {
            CancelPendingBgmDelay();
            isBattleBgmActive = true;
            isBattleClimaxActive = false;
            string chosenKey = PickRandomBattleBgmKey(isClimax: false);
            PlayBGM(chosenKey, fadeInDuration);
        }

        public void ResumeBattleBgm(int humanHp, int humanMaxHp, int aiHp, int aiMaxHp, int currentTurn, float fadeInDuration = 1.4f)
        {
            CancelPendingBgmDelay();
            isBattleBgmActive = true;
            bool shouldClimax = (humanHp <= BattleClimaxHpAbsolute || aiHp <= BattleClimaxHpAbsolute);
            isBattleClimaxActive = shouldClimax;
            string chosenKey = PickRandomBattleBgmKey(isClimax: shouldClimax);
            PlayBGM(chosenKey, fadeInDuration);
        }

        public void UpdateBattleBgmIntensity(int humanHp, int humanMaxHp, int aiHp, int aiMaxHp, int currentTurn)
        {
            if (!isBattleBgmActive || isBattleClimaxActive) return;

            if (humanHp <= BattleClimaxHpAbsolute || aiHp <= BattleClimaxHpAbsolute)
            {
                isBattleClimaxActive = true;
                string chosenClimax = PickRandomBattleBgmKey(isClimax: true);
                Debug.Log($"🔥 [SoundManager] Battle Climax triggered at <= {BattleClimaxHpAbsolute} HP -> '{chosenClimax}' (You: {humanHp}/{humanMaxHp}, Enemy: {aiHp}/{aiMaxHp}, Turn: {currentTurn})");
                TransitionToBGM(chosenClimax, fadeOutDuration: 1.6f, fadeInDuration: 1.8f, breathPause: 0.15f);
            }
        }

        public void StopBattleBgm(float fadeOutDuration = 0.6f)
        {
            CancelPendingBgmDelay();
            isBattleBgmActive = false;
            isBattleClimaxActive = false;
            StopBGM(fadeOutDuration);
        }

        public void DuckBgm(float durationSeconds, float duckFactor = 0.25f, float attackTime = 0.14f, float releaseTime = 0.45f)
        {
            if (durationSeconds <= 0f) return;
            float target = Mathf.Clamp(duckFactor, 0.08f, 1f);
            float holdUntil = Time.unscaledTime + durationSeconds;
            if (holdUntil > bgmDuckHoldUntil)
            {
                bgmDuckHoldUntil = holdUntil;
            }
            bgmDuckTarget = Mathf.Min(bgmDuckTarget, target);
            if (Time.unscaledTime >= bgmDuckHoldUntil - durationSeconds + 0.01f)
            {
                bgmDuckTarget = target;
            }
            bgmDuckAttackSpeed = 1f / Mathf.Max(0.05f, attackTime);
            bgmDuckReleaseSpeed = 1f / Mathf.Max(0.1f, releaseTime);
        }

        private AudioClip ResolveBgmClip(string clipName, out string normalizedKey)
        {
            normalizedKey = string.IsNullOrEmpty(clipName) ? "" : clipName.Trim().ToLowerInvariant();
            if (string.IsNullOrEmpty(normalizedKey)) return null;

            if (!bgmClips.TryGetValue(normalizedKey, out AudioClip clip) || clip == null)
            {
                clip = Resources.Load<AudioClip>($"Audio/BGM/{clipName}");
                if (clip != null) bgmClips[normalizedKey] = clip;
            }
            return clip;
        }

        public void PlayBGM(string clipName, float fadeInDuration = 1.5f)
        {
            if (string.IsNullOrEmpty(clipName) || bgmSource == null) return;
            AudioClip clip = ResolveBgmClip(clipName, out string key);
            if (clip == null) return;

            if (activeBgmKey == key && bgmSource.isPlaying && !bgmStopping)
            {
                if (bgmBaseMix < 0.98f)
                {
                    StartBgmFade(1f, Mathf.Max(0.25f, fadeInDuration * 0.5f), stopOnZero: false);
                }
                else
                {
                    ApplyBgmChannelVolumes();
                }
                return;
            }

            if (bgmSource.isPlaying && bgmSource.clip != null && !bgmStopping && bgmBaseMix > 0.05f)
            {
                TransitionToBGM(clipName, fadeOutDuration: Mathf.Clamp(fadeInDuration * 0.85f, 0.8f, 1.8f), fadeInDuration: fadeInDuration, breathPause: 0.12f);
                return;
            }

            if (clip.loadState != AudioDataLoadState.Loaded)
            {
                clip.LoadAudioData();
            }

            if (bgmCrossfadeSource != null && bgmCrossfadeSource.isPlaying)
            {
                bgmCrossfadeSource.Stop();
            }
            bgmCrossfadeMix = 0f;

            bgmStopping = false;
            bgmTransitioning = false;
            activeBgmKey = key;
            bgmSource.clip = clip;
            bgmSource.loop = true;
            bgmBaseMix = 0f;
            ApplyBgmChannelVolumes();
            bgmSource.Play();

            StartBgmFade(1f, fadeInDuration, stopOnZero: false);
            Debug.Log($"🎵 [SoundManager] Playing BGM '{key}' ({clip.length:F1}s, loop=true, scale={GetActiveBgmScale():F2})");
        }

        /// <summary>
        /// Smooth sequential BGM transition: gradually fades the current track down to silence,
        /// pauses for a subtle musical breath, then gradually fades the new track in from 0.
        /// Prevents two different orchestral melodies from clashing on top of each other.
        /// </summary>
        public void TransitionToBGM(string clipName, float fadeOutDuration = 1.6f, float fadeInDuration = 1.8f, float breathPause = 0.15f)
        {
            if (string.IsNullOrEmpty(clipName) || bgmSource == null) return;
            AudioClip nextClip = ResolveBgmClip(clipName, out string key);
            if (nextClip == null) return;

            if (activeBgmKey == key && bgmSource.isPlaying && !bgmStopping)
            {
                ApplyBgmChannelVolumes();
                return;
            }

            if (nextClip.loadState != AudioDataLoadState.Loaded)
            {
                nextClip.LoadAudioData();
            }

            bgmStopping = false;
            bgmTransitioning = false;
            activeBgmKey = key;

            if (bgmFadeCoroutine != null) StopCoroutine(bgmFadeCoroutine);
            bgmFadeCoroutine = StartCoroutine(SequentialTransitionBgmRoutine(
                nextClip,
                key,
                Mathf.Max(0.2f, fadeOutDuration),
                Mathf.Max(0.2f, fadeInDuration),
                Mathf.Max(0f, breathPause)));
            Debug.Log($"🎵 [SoundManager] Sequential BGM Transition -> '{key}' (fadeOut={fadeOutDuration:F1}s, pause={breathPause:F2}s, fadeIn={fadeInDuration:F1}s)");
        }

        private IEnumerator SequentialTransitionBgmRoutine(AudioClip nextClip, string nextKey, float fadeOutDuration, float fadeInDuration, float breathPause)
        {
            bgmTransitioning = true;

            // 1. Smoothly fade out any currently playing BGM track(s) to silence
            float startBase = bgmBaseMix;
            float startCross = bgmCrossfadeMix;
            bool hadAudio = (bgmSource != null && bgmSource.isPlaying && startBase > 0.005f) ||
                            (bgmCrossfadeSource != null && bgmCrossfadeSource.isPlaying && startCross > 0.005f);

            if (hadAudio)
            {
                float elapsed = 0f;
                while (elapsed < fadeOutDuration)
                {
                    elapsed += Time.unscaledDeltaTime;
                    float t = Mathf.Clamp01(elapsed / fadeOutDuration);
                    float smoothOut = Mathf.Cos(t * Mathf.PI * 0.5f);
                    bgmBaseMix = startBase * smoothOut;
                    bgmCrossfadeMix = startCross * smoothOut;
                    ApplyBgmChannelVolumes();
                    yield return null;
                }
            }

            bgmBaseMix = 0f;
            bgmCrossfadeMix = 0f;
            ApplyBgmChannelVolumes();
            if (bgmSource != null && bgmSource.isPlaying) bgmSource.Stop();
            if (bgmCrossfadeSource != null && bgmCrossfadeSource.isPlaying) bgmCrossfadeSource.Stop();

            // 2. Subtle musical breath before starting the next theme
            if (hadAudio && breathPause > 0.01f)
            {
                float pauseElapsed = 0f;
                while (pauseElapsed < breathPause)
                {
                    pauseElapsed += Time.unscaledDeltaTime;
                    yield return null;
                }
            }

            // 3. Start next track from 0 and fade in smoothly
            activeBgmKey = nextKey;
            bgmSource.clip = nextClip;
            bgmSource.loop = true;
            bgmSource.time = 0f;
            bgmBaseMix = 0f;
            ApplyBgmChannelVolumes();
            bgmSource.Play();

            float inElapsed = 0f;
            while (inElapsed < fadeInDuration)
            {
                inElapsed += Time.unscaledDeltaTime;
                float t = Mathf.Clamp01(inElapsed / fadeInDuration);
                bgmBaseMix = Mathf.Sin(t * Mathf.PI * 0.5f);
                ApplyBgmChannelVolumes();
                yield return null;
            }

            bgmBaseMix = 1f;
            ApplyBgmChannelVolumes();
            bgmTransitioning = false;
            bgmFadeCoroutine = null;
        }

        public void CrossfadeToBGM(string clipName, float crossfadeDuration = 2.0f)
        {
            if (string.IsNullOrEmpty(clipName) || bgmSource == null || bgmCrossfadeSource == null) return;
            AudioClip nextClip = ResolveBgmClip(clipName, out string key);
            if (nextClip == null) return;

            if (activeBgmKey == key && bgmSource.isPlaying && !bgmStopping)
            {
                ApplyBgmChannelVolumes();
                return;
            }

            if (nextClip.loadState != AudioDataLoadState.Loaded)
            {
                nextClip.LoadAudioData();
            }

            // Swap: current bgmSource becomes the fading-out secondary deck; bgmCrossfadeSource becomes the new primary deck
            AudioSource oldPrimary = bgmSource;
            bgmSource = bgmCrossfadeSource;
            bgmCrossfadeSource = oldPrimary;

            bgmCrossfadeMix = bgmBaseMix;
            bgmBaseMix = 0f;
            bgmStopping = false;
            bgmTransitioning = false;
            activeBgmKey = key;

            bgmSource.clip = nextClip;
            bgmSource.loop = true;
            bgmSource.time = 0f;
            ApplyBgmChannelVolumes();
            bgmSource.Play();

            if (bgmFadeCoroutine != null) StopCoroutine(bgmFadeCoroutine);
            bgmFadeCoroutine = StartCoroutine(CrossfadeBgmRoutine(Mathf.Max(0.15f, crossfadeDuration)));
            Debug.Log($"🎵 [SoundManager] Crossfading BGM -> '{key}' ({nextClip.length:F1}s over {crossfadeDuration:F1}s)");
        }

        public void StopBGM(float fadeOutDuration = 0.85f)
        {
            bool anyPlaying = (bgmSource != null && bgmSource.isPlaying) || (bgmCrossfadeSource != null && bgmCrossfadeSource.isPlaying);
            if (!anyPlaying)
            {
                activeBgmKey = "";
                bgmStopping = false;
                bgmBaseMix = 0f;
                bgmCrossfadeMix = 0f;
                ApplyBgmChannelVolumes();
                return;
            }
            activeBgmKey = "";
            bgmStopping = true;
            bgmTransitioning = false;
            StartBgmFade(0f, fadeOutDuration, stopOnZero: true);
        }

        public void SetSfxVolume(float value)
        {
            sfxVolume = Mathf.Clamp01(value);
            signatureSfxVolume = Mathf.Clamp01(sfxVolume * 1.08f);
            if (sfxVolume > 0.01f && IsSfxMuted) IsSfxMuted = false;
            SaveAudioPreferences();
        }

        public void SetAmbientVolume(float value)
        {
            ambientVolume = Mathf.Clamp01(value);
            if (ambientVolume > 0.01f && IsAmbientMuted) IsAmbientMuted = false;
            SaveAudioPreferences();
            MonsterCardGame.UI.BattlefieldAtmosphereEngine.Instance?.ApplyLiveAmbientVolume();
        }

        public void SetBgmVolume(float value)
        {
            bgmVolume = Mathf.Clamp01(value);
            if (bgmVolume > 0.01f && IsBgmMuted) IsBgmMuted = false;
            ApplyBgmChannelVolumes();
            SaveAudioPreferences();
        }

        public bool ToggleBgmMute()
        {
            IsBgmMuted = !IsBgmMuted;
            ApplyBgmChannelVolumes();
            SaveAudioPreferences();
            return IsBgmMuted;
        }

        public bool ToggleSfxMute()
        {
            IsSfxMuted = !IsSfxMuted;
            SaveAudioPreferences();
            return IsSfxMuted;
        }

        public bool ToggleAmbientMute()
        {
            IsAmbientMuted = !IsAmbientMuted;
            SaveAudioPreferences();
            MonsterCardGame.UI.BattlefieldAtmosphereEngine.Instance?.ApplyLiveAmbientVolume();
            return IsAmbientMuted;
        }

        private void StartBgmFade(float targetMix, float duration, bool stopOnZero)
        {
            if (bgmFadeCoroutine != null) StopCoroutine(bgmFadeCoroutine);
            bgmFadeCoroutine = StartCoroutine(FadeBgmRoutine(targetMix, duration, stopOnZero));
        }

        private IEnumerator FadeBgmRoutine(float targetMix, float duration, bool stopOnZero)
        {
            if (bgmSource == null) yield break;
            float startMix = bgmBaseMix;
            float startCrossMix = bgmCrossfadeMix;
            if (duration <= 0.01f)
            {
                bgmBaseMix = targetMix;
                if (stopOnZero) bgmCrossfadeMix = 0f;
                ApplyBgmChannelVolumes();
            }
            else
            {
                float elapsed = 0f;
                while (elapsed < duration)
                {
                    elapsed += Time.unscaledDeltaTime;
                    float t = Mathf.Clamp01(elapsed / duration);
                    bgmBaseMix = Mathf.Lerp(startMix, targetMix, t);
                    if (stopOnZero) bgmCrossfadeMix = Mathf.Lerp(startCrossMix, 0f, t);
                    ApplyBgmChannelVolumes();
                    yield return null;
                }
                bgmBaseMix = targetMix;
                if (stopOnZero) bgmCrossfadeMix = 0f;
                ApplyBgmChannelVolumes();
            }

            if (stopOnZero && targetMix <= 0.001f)
            {
                if (bgmSource != null && bgmSource.isPlaying) bgmSource.Stop();
                if (bgmCrossfadeSource != null && bgmCrossfadeSource.isPlaying) bgmCrossfadeSource.Stop();
            }
            bgmFadeCoroutine = null;
        }

        private IEnumerator CrossfadeBgmRoutine(float duration)
        {
            float startOut = bgmCrossfadeMix;
            float elapsed = 0f;
            while (elapsed < duration)
            {
                elapsed += Time.unscaledDeltaTime;
                float t = Mathf.Clamp01(elapsed / duration);
                // Equal-power-like smooth curve so perceived loudness stays steady during crossfade
                bgmBaseMix = Mathf.Sin(t * Mathf.PI * 0.5f);
                bgmCrossfadeMix = startOut * Mathf.Cos(t * Mathf.PI * 0.5f);
                ApplyBgmChannelVolumes();
                yield return null;
            }

            bgmBaseMix = 1f;
            bgmCrossfadeMix = 0f;
            ApplyBgmChannelVolumes();
            if (bgmCrossfadeSource != null && bgmCrossfadeSource.isPlaying)
            {
                bgmCrossfadeSource.Stop();
            }
            bgmFadeCoroutine = null;
        }

        public void SetEnvironmentAmbience(string elementOrKey, float fadeDuration = 1.5f)
        {
            // Legacy procedural ambience removed completely — pure video audio + ElevenLabs SFX only.
        }

        public void StopAllAmbience()
        {
            // No procedural ambience sources exist.
        }

        #endregion
    }
}
