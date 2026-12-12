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
        private string activeBgmKey = "";
        private bool bgmStopping = false;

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

            // Dedicated smooth-looping BGM channel (Main Menu / Deck Builder / Future Battle BGM)
            bgmSource = gameObject.AddComponent<AudioSource>();
            bgmSource.playOnAwake = false;
            bgmSource.loop = true;
            bgmSource.spatialBlend = 0f;
            bgmSource.pitch = 1f;
            bgmSource.priority = 0;
            bgmSource.ignoreListenerPause = true;
            bgmSource.bypassEffects = true;
            bgmSource.volume = 0f;
        }

        private void Update()
        {
            if (!bgmStopping && !string.IsNullOrEmpty(activeBgmKey) && bgmSource != null && bgmSource.clip != null)
            {
                if (!bgmSource.isPlaying && bgmSource.clip.loadState == AudioDataLoadState.Loaded)
                {
                    bgmSource.loop = true;
                    bgmSource.Play();
                }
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
        public void PlayTurnEnd() => PlaySFX("turn_end", 0f, 0.95f, 0.12f);
        public void PlayCombatStart() => PlaySFX("combat_start", 0f, 1f, 0.15f);

        public void PlayCardDraw() => PlaySFX("card_draw", 0.03f, 0.9f, 0.06f);
        public void PlayCardHover() => PlaySFX("card_hover", 0.02f, 0.45f, 0.09f);
        public void PlayCardSelect() => PlaySFX("card_select", 0.02f, 0.75f, 0.05f);
        public void PlayCardSacrifice() => PlaySFX("card_sacrifice", 0.02f, 1f, 0.08f);
        public void PlayCardPlay() => PlayFirstAvailable(0.02f, 1f, 0.05f, "card_summon", "card_play");

        public void PlayCardAttack() => PlaySFX("card_attack", 0.03f, 1f, 0.05f);
        public void PlayCardHit() => PlaySFX("card_hit", 0.03f, 0.95f, 0.05f);
        public void PlaySkillHit() => PlaySFX("skill_hit", 0.03f, 0.85f, 0.06f);
        public void PlayCardShieldBlock() => PlaySFX("card_shield_block", 0.02f, 0.95f, 0.08f);
        public void PlayCardDeath(bool isBarrier = false)
        {
            if (isBarrier) PlayFirstAvailable(0.02f, 1f, 0.07f, "barrier_death", "card_death");
            else PlaySFX("card_death", 0.02f, 1f, 0.07f);
        }

        public void PlayHpDamage() => PlaySFX("hp_damage", 0.02f, 1f, 0.08f);
        public void PlayHpHeal() => PlaySFX("hp_heal", 0.02f, 0.95f, 0.08f);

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
            if (!sfxClips.TryGetValue(key, out clip))
            {
                sfxClips.TryGetValue("trap_trigger", out clip);
            }
            if (clip != null)
            {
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
                string elemKey = $"env_{env.element.Trim().ToLowerInvariant()}";
                if (envClips.TryGetValue(elemKey, out clip) || sfxClips.TryGetValue(elemKey, out clip))
                {
                    key = elemKey;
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

        public void PlayMainMenuBgm(float fadeInDuration = 1.6f) => PlayBGM("bgm_main_menu", fadeInDuration);

        public void PlayBGM(string clipName, float fadeInDuration = 1.5f)
        {
            if (string.IsNullOrEmpty(clipName) || bgmSource == null) return;
            string key = clipName.Trim().ToLowerInvariant();

            if (!bgmClips.TryGetValue(key, out AudioClip clip) || clip == null)
            {
                clip = Resources.Load<AudioClip>($"Audio/BGM/{clipName}");
                if (clip != null) bgmClips[key] = clip;
            }
            if (clip == null) return;

            if (activeBgmKey == key && bgmSource.isPlaying && !bgmStopping)
            {
                if (!IsBgmMuted && bgmSource.volume < bgmVolume * 0.95f)
                {
                    StartBgmFade(bgmVolume, Mathf.Max(0.25f, fadeInDuration * 0.5f), stopOnZero: false);
                }
                return;
            }

            if (clip.loadState != AudioDataLoadState.Loaded)
            {
                clip.LoadAudioData();
            }

            bgmStopping = false;
            activeBgmKey = key;
            bgmSource.clip = clip;
            bgmSource.loop = true;
            bgmSource.volume = 0f;
            bgmSource.Play();

            float targetVol = IsBgmMuted ? 0f : bgmVolume;
            StartBgmFade(targetVol, fadeInDuration, stopOnZero: false);
            Debug.Log($"🎵 [SoundManager] Playing BGM '{key}' ({clip.length:F1}s, loop=true, targetVol={targetVol:F2})");
        }

        public void StopBGM(float fadeOutDuration = 0.85f)
        {
            if (bgmSource == null || !bgmSource.isPlaying)
            {
                activeBgmKey = "";
                bgmStopping = false;
                return;
            }
            activeBgmKey = "";
            bgmStopping = true;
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
            if (bgmSource != null && bgmSource.isPlaying && !bgmStopping)
            {
                if (bgmFadeCoroutine != null)
                {
                    StopCoroutine(bgmFadeCoroutine);
                    bgmFadeCoroutine = null;
                }
                bgmSource.volume = IsBgmMuted ? 0f : bgmVolume;
            }
            SaveAudioPreferences();
        }

        public bool ToggleBgmMute()
        {
            IsBgmMuted = !IsBgmMuted;
            if (bgmSource != null && bgmSource.isPlaying)
            {
                StartBgmFade(IsBgmMuted ? 0f : bgmVolume, 0.25f, stopOnZero: false);
            }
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

        private void StartBgmFade(float targetVolume, float duration, bool stopOnZero)
        {
            if (bgmFadeCoroutine != null) StopCoroutine(bgmFadeCoroutine);
            bgmFadeCoroutine = StartCoroutine(FadeBgmRoutine(targetVolume, duration, stopOnZero));
        }

        private IEnumerator FadeBgmRoutine(float targetVolume, float duration, bool stopOnZero)
        {
            if (bgmSource == null) yield break;
            float startVol = bgmSource.volume;
            if (duration <= 0.01f)
            {
                bgmSource.volume = targetVolume;
            }
            else
            {
                float elapsed = 0f;
                while (elapsed < duration)
                {
                    elapsed += Time.unscaledDeltaTime;
                    float t = Mathf.Clamp01(elapsed / duration);
                    bgmSource.volume = Mathf.Lerp(startVol, targetVolume, t);
                    yield return null;
                }
                bgmSource.volume = targetVolume;
            }

            if (stopOnZero && targetVolume <= 0.001f && bgmSource.isPlaying)
            {
                bgmSource.Stop();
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
