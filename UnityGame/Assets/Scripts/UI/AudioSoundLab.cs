using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;
using MonsterCardGame.Audio;

namespace MonsterCardGame.UI
{
    /// <summary>
    /// Interactive full-screen Audio Soundboard & Trigger Directory inside DEV LAB.
    /// Lists every game SFX & BGM with its exact filename, folder, in-game trigger,
    /// loaded duration status, and 1-click audition playback.
    /// </summary>
    public class AudioSoundLab : MonoBehaviour
    {
        private static AudioSoundLab _instance;

        private GameObject rootPanel;
        private Text nowPlayingText;
        private AudioSource previewSource;

        private struct SoundEntry
        {
            public string key;
            public string folder;
            public string triggerDesc;
        }

        private static readonly (string section, SoundEntry[] items)[] Catalog = new (string, SoundEntry[])[]
        {
            ("1. MENU & UI", new SoundEntry[]
            {
                new SoundEntry { key = "bgm_main_menu",       folder = "BGM/", triggerDesc = "Main Menu Random Pool #1 — Lift the Veil (Epic, 2.5s delayed intro)" },
                new SoundEntry { key = "bgm_main_menu_2",     folder = "BGM/", triggerDesc = "Main Menu Random Pool #2 — Silent Temple Lament (Quiet & Tragic)" },
                new SoundEntry { key = "bgm_battle_1",        folder = "BGM/", triggerDesc = "Battle Random Pool #1 (War Drums & Ancient Choir)" },
                new SoundEntry { key = "bgm_battle_2",        folder = "BGM/", triggerDesc = "Battle Random Pool #2 (Nordic War Drums & Monastic Choir)" },
                new SoundEntry { key = "bgm_battle_climax_1", folder = "BGM/", triggerDesc = "Battle Climax Pool #1 (Triggers <= 120 HP)" },
                new SoundEntry { key = "bgm_battle_climax_2", folder = "BGM/", triggerDesc = "Battle Climax Pool #2 (Triggers <= 120 HP)" },
                new SoundEntry { key = "ui_hover",      folder = "SFX/", triggerDesc = "Mouse hover over Main Menu & Collection buttons" },
                new SoundEntry { key = "ui_click",      folder = "SFX/", triggerDesc = "Click on any primary UI or filter button" },
                new SoundEntry { key = "ui_back",       folder = "SFX/", triggerDesc = "Back / Close modal / Quit buttons" },
                new SoundEntry { key = "error_invalid", folder = "SFX/", triggerDesc = "Invalid action (not enough Mana, locked slot, invalid target)" },
            }),
            ("2. MATCH & TURNS", new SoundEntry[]
            {
                new SoundEntry { key = "match_start",   folder = "SFX/", triggerDesc = "Duel opening when entering the battlefield" },
                new SoundEntry { key = "turn_switch",   folder = "SFX/", triggerDesc = "Every Turn Start (Player turn & Enemy turn)" },
                new SoundEntry { key = "victory",       folder = "SFX/", triggerDesc = "Match Victory screen fanfare" },
                new SoundEntry { key = "defeat",        folder = "SFX/", triggerDesc = "Match Defeat screen sting" },
            }),
            ("3. CARDS, SUMMONING & COMBAT", new SoundEntry[]
            {
                new SoundEntry { key = "card_draw",      folder = "SFX/", triggerDesc = "Drawing a card from Deck into Hand" },
                new SoundEntry { key = "card_hover",     folder = "SFX/", triggerDesc = "Hovering over a card in Player Hand" },
                new SoundEntry { key = "card_select",    folder = "SFX/", triggerDesc = "Clicking / picking up a card from Hand" },
                new SoundEntry { key = "card_sacrifice", folder = "SFX/", triggerDesc = "Sacrificing a card from Hand to gain +1 Aether Mana" },
                new SoundEntry { key = "card_summon",    folder = "SFX/", triggerDesc = "Deploying any normal Monster onto a board slot" },
                new SoundEntry { key = "barrier_summon", folder = "SFX/", triggerDesc = "Erecting a 0-ATK Barrier onto a board slot" },
                new SoundEntry { key = "card_attack_light", folder = "SFX/", triggerDesc = "Physical Attack — Light Strike (Live ATK 1–6)" },
                new SoundEntry { key = "card_attack",       folder = "SFX/", triggerDesc = "Physical Attack — Medium Strike (Live ATK 7–12)" },
                new SoundEntry { key = "card_attack_heavy", folder = "SFX/", triggerDesc = "Physical Attack — Heavy Colossal Strike (Live ATK 13+)" },
                new SoundEntry { key = "monster_skill",  folder = "SFX/", triggerDesc = "Monster activating an Active Skill" },
                new SoundEntry { key = "skill_hit",      folder = "SFX/", triggerDesc = "Enemy Monster taking Active Skill / effect damage" },
                new SoundEntry { key = "card_death",     folder = "SFX/", triggerDesc = "Living Monster dying (spirit release)" },
                new SoundEntry { key = "barrier_death",  folder = "SFX/", triggerDesc = "0-ATK Barrier shattered / demolished" },
            }),
            ("4. SPECIAL MECHANICS", new SoundEntry[]
            {
                new SoundEntry { key = "monster_evolve_s2",     folder = "SFX/", triggerDesc = "Evolving Monster ascending to Stage 2" },
                new SoundEntry { key = "monster_evolve_s3",     folder = "SFX/", triggerDesc = "Evolving Monster ascending to final Stage 3" },
                new SoundEntry { key = "hidden_stance_trigger_light",  folder = "SFX/HiddenStance/", triggerDesc = "Hidden Stance (A/B) Trigger — Light (Tier 1–2 Quick Trap)" },
                new SoundEntry { key = "hidden_stance_trigger_medium", folder = "SFX/HiddenStance/", triggerDesc = "Hidden Stance (A/B) Trigger — Medium (Tier 3–5 Arcane Ambush)" },
                new SoundEntry { key = "hidden_stance_trigger",        folder = "SFX/",              triggerDesc = "Hidden Stance (A/B) Trigger — Legendary (Tier 6–7 Current Sound)" },
                new SoundEntry { key = "env_activate",          folder = "SFX/",              triggerDesc = "Environment card shifting the arena realm" },
            }),
            ("5. FACTION COMMANDER SPIRITS (10 FACTIONS)", new SoundEntry[]
            {
                new SoundEntry { key = "leader_beasts",     folder = "SFX/Leaders/", triggerDesc = "Deploying a Beasts Clan Commander Spirit" },
                new SoundEntry { key = "leader_undead",     folder = "SFX/Leaders/", triggerDesc = "Deploying an Undead Faction Commander Spirit" },
                new SoundEntry { key = "leader_abyssals",   folder = "SFX/Leaders/", triggerDesc = "Deploying an Abyssals Faction Commander Spirit" },
                new SoundEntry { key = "leader_hybrids",    folder = "SFX/Leaders/", triggerDesc = "Deploying a Hybrids Faction Commander Spirit" },
                new SoundEntry { key = "leader_warriors",   folder = "SFX/Leaders/", triggerDesc = "Deploying a Warriors Clan Commander Spirit" },
                new SoundEntry { key = "leader_giants",     folder = "SFX/Leaders/", triggerDesc = "Deploying a Giants Clan Commander Spirit" },
                new SoundEntry { key = "leader_insects",    folder = "SFX/Leaders/", triggerDesc = "Deploying an Insects Clan Commander Spirit" },
                new SoundEntry { key = "leader_mages",      folder = "SFX/Leaders/", triggerDesc = "Deploying a Mages Clan Commander Spirit" },
                new SoundEntry { key = "leader_demons",     folder = "SFX/Leaders/", triggerDesc = "Deploying a Demons Clan Commander Spirit" },
                new SoundEntry { key = "leader_celestials", folder = "SFX/Leaders/", triggerDesc = "Deploying a Celestials Clan Commander Spirit" },
            }),
            ("6. SPELL PLAYSTYLES (10 PLAYSTYLES COVERING ALL 300 SPELLS)", new SoundEntry[]
            {
                new SoundEntry { key = "spell_alpha",     folder = "SFX/Spells/", triggerDesc = "Alpha Playstyle Spells (Light, Mending, Tempo & Siphon)" },
                new SoundEntry { key = "spell_sparta",    folder = "SFX/Spells/", triggerDesc = "Sparta Playstyle Spells (Shackle, Silence, Dispel & Control)" },
                new SoundEntry { key = "spell_pyro",      folder = "SFX/Spells/", triggerDesc = "Pyro Playstyle Spells (Ember, Burn, Burst & Direct Firepower)" },
                new SoundEntry { key = "spell_viper",     folder = "SFX/Spells/", triggerDesc = "Viper Playstyle Spells (Venom, Bleed, Acid & Corrosion)" },
                new SoundEntry { key = "spell_bastion",   folder = "SFX/Spells/", triggerDesc = "Bastion Playstyle Spells (Stone, Taunt, Armor & Fortification)" },
                new SoundEntry { key = "spell_mirage",    folder = "SFX/Spells/", triggerDesc = "Mirage Playstyle Spells (Stealth, Illusion, Pilfer & Mist)" },
                new SoundEntry { key = "spell_hive",      folder = "SFX/Spells/", triggerDesc = "Hive Playstyle Spells (Swarm, Brood, Pack Howl & Unity)" },
                new SoundEntry { key = "spell_reaper",    folder = "SFX/Spells/", triggerDesc = "Reaper Playstyle Spells (Soul Bargain, Graveyard & Necromancy)" },
                new SoundEntry { key = "spell_tactician", folder = "SFX/Spells/", triggerDesc = "Tactician Playstyle Spells (Skill Charge, Shift & Mastery)" },
                new SoundEntry { key = "spell_arcane",    folder = "SFX/Spells/", triggerDesc = "Arcane Playstyle Spells (Aether Surge, Mana & Pure Sorcery)" },
            }),
        };

        public static void Open()
        {
            if (_instance == null)
            {
                Canvas host = UnityEngine.Object.FindAnyObjectByType<Canvas>();
                if (host == null) return;
                var go = new GameObject("AudioSoundLabOverlay");
                go.transform.SetParent(host.transform, false);
                _instance = go.AddComponent<AudioSoundLab>();
                _instance.BuildUI();
            }

            if (_instance.rootPanel != null)
            {
                _instance.rootPanel.SetActive(true);
                _instance.transform.SetAsLastSibling();
            }
            SoundManager.Instance?.StopBGM(0.3f);
        }

        public static void Close()
        {
            if (_instance == null) return;
            _instance.StopPreview();
            if (_instance.rootPanel != null) _instance.rootPanel.SetActive(false);
            SoundManager.Instance?.PlayMainMenuBgm(1.0f);
        }

        private void BuildUI()
        {
            previewSource = gameObject.AddComponent<AudioSource>();
            previewSource.playOnAwake = false;
            previewSource.spatialBlend = 0f;
            previewSource.ignoreListenerPause = true;

            var rootRt = gameObject.AddComponent<RectTransform>();
            rootRt.anchorMin = Vector2.zero;
            rootRt.anchorMax = Vector2.one;
            rootRt.offsetMin = Vector2.zero;
            rootRt.offsetMax = Vector2.zero;

            rootPanel = GameBootstrapper.CreatePanel(transform, "AudioLabBg",
                new Color(0.025f, 0.022f, 0.038f, 0.985f),
                Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero);

            Font fantasyFont = Resources.Load<Font>("Fonts/Metamorphous-Regular")
                               ?? Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
            Color goldBright = new Color(0.98f, 0.88f, 0.58f);
            Color goldBorder = new Color(0.84f, 0.68f, 0.36f, 0.78f);

            // Top Header Bar
            var topBar = GameBootstrapper.CreateOrnatePanel(rootPanel.transform, "AudioLabTopBar",
                new Color(0.055f, 0.048f, 0.078f, 0.98f),
                new Vector2(0.5f, 1f), new Vector2(0.5f, 1f), new Vector2(0f, -34f), new Vector2(1880f, 56f));
            var topOut = topBar.AddComponent<Outline>();
            topOut.effectColor = goldBorder;

            var title = GameBootstrapper.CreateText(topBar.transform, "Title",
                "AUDIO SOUND LAB  —  CLICK ANY SOUND TO AUDITION", 20,
                goldBright, TextAnchor.MiddleLeft, new Vector2(-560f, 0f), new Vector2(720f, 40f));
            title.font = fantasyFont;
            title.fontStyle = FontStyle.Normal;
            GameBootstrapper.AddTextShadow(title);

            nowPlayingText = GameBootstrapper.CreateText(topBar.transform, "NowPlaying",
                "Ready — select any tile below to test its sound & verify its trigger.", 13,
                new Color(0.76f, 0.92f, 1f), TextAnchor.MiddleCenter, new Vector2(180f, 0f), new Vector2(640f, 36f));
            GameBootstrapper.AddTextShadow(nowPlayingText);

            GameBootstrapper.CreateBeveledButton(topBar.transform, "BtnStopAudio", "STOP AUDIO",
                new Color(0.36f, 0.24f, 0.10f, 0.96f), goldBright,
                new Vector2(675f, 0f), new Vector2(150f, 36f), 12,
                () => StopPreview());

            GameBootstrapper.CreateBeveledButton(topBar.transform, "BtnCloseAudioLab", "CLOSE",
                new Color(0.40f, 0.13f, 0.15f, 0.96f), Color.white,
                new Vector2(842f, 0f), new Vector2(140f, 36f), 12,
                () => Close());

            // ScrollView Area
            var scrollGo = new GameObject("AudioLabScroll", typeof(RectTransform), typeof(Image), typeof(ScrollRect));
            scrollGo.transform.SetParent(rootPanel.transform, false);
            var srt = scrollGo.GetComponent<RectTransform>();
            srt.anchorMin = new Vector2(0.5f, 0.5f);
            srt.anchorMax = new Vector2(0.5f, 0.5f);
            srt.sizeDelta = new Vector2(1860f, 960f);
            srt.anchoredPosition = new Vector2(0f, -32f);
            scrollGo.GetComponent<Image>().color = new Color(0.02f, 0.018f, 0.03f, 0.85f);

            var viewportGo = new GameObject("Viewport", typeof(RectTransform), typeof(Image), typeof(Mask));
            viewportGo.transform.SetParent(scrollGo.transform, false);
            var vrt = viewportGo.GetComponent<RectTransform>();
            vrt.anchorMin = Vector2.zero; vrt.anchorMax = Vector2.one;
            vrt.offsetMin = new Vector2(8f, 8f); vrt.offsetMax = new Vector2(-8f, -8f);
            viewportGo.GetComponent<Image>().color = Color.white;
            viewportGo.GetComponent<Mask>().showMaskGraphic = false;

            var contentGo = new GameObject("Content", typeof(RectTransform));
            contentGo.transform.SetParent(viewportGo.transform, false);
            var crt = contentGo.GetComponent<RectTransform>();
            crt.anchorMin = new Vector2(0f, 1f);
            crt.anchorMax = new Vector2(1f, 1f);
            crt.pivot = new Vector2(0.5f, 1f);
            crt.anchoredPosition = Vector2.zero;

            var sr = scrollGo.GetComponent<ScrollRect>();
            sr.viewport = vrt;
            sr.content = crt;
            sr.horizontal = false;
            sr.vertical = true;
            sr.scrollSensitivity = 42f;

            // Populate all sections & 4-column tiles
            float curY = -14f;
            int cols = 4;
            float tileW = 438f;
            float tileH = 92f;
            float gapX = 14f;
            float gapY = 12f;
            float startX = -((cols - 1) * (tileW + gapX)) * 0.5f;

            var sm = SoundManager.Instance;
            int loadedCount = 0;
            int totalCount = 0;

            foreach (var group in Catalog)
            {
                // Section Header
                var secGo = GameBootstrapper.CreatePanel(contentGo.transform, $"Sec_{group.section}",
                    new Color(0.08f, 0.068f, 0.11f, 0.94f),
                    new Vector2(0.5f, 1f), new Vector2(0.5f, 1f), new Vector2(0f, curY - 16f), new Vector2(1800f, 32f));
                var secTxt = GameBootstrapper.CreateText(secGo.transform, "SecTitle", group.section, 14,
                    goldBright, TextAnchor.MiddleLeft, new Vector2(14f, 0f), new Vector2(1760f, 28f));
                secTxt.font = fantasyFont;
                secTxt.fontStyle = FontStyle.Normal;
                curY -= 44f;

                int count = group.items.Length;
                int rows = Mathf.CeilToInt((float)count / cols);
                for (int i = 0; i < count; i++)
                {
                    totalCount++;
                    var entry = group.items[i];
                    AudioClip clip = sm != null ? sm.FindClipByKey(entry.key) : null;
                    bool isLoaded = clip != null;
                    if (isLoaded) loadedCount++;

                    int r = i / cols;
                    int c = i % cols;
                    float x = startX + c * (tileW + gapX);
                    float y = curY - r * (tileH + gapY) - tileH * 0.5f;

                    var tileGo = new GameObject($"Tile_{entry.key}", typeof(RectTransform), typeof(Image), typeof(Button), typeof(Outline));
                    tileGo.transform.SetParent(contentGo.transform, false);
                    var trt = tileGo.GetComponent<RectTransform>();
                    trt.anchorMin = new Vector2(0.5f, 1f);
                    trt.anchorMax = new Vector2(0.5f, 1f);
                    trt.pivot = new Vector2(0.5f, 0.5f);
                    trt.anchoredPosition = new Vector2(x, y);
                    trt.sizeDelta = new Vector2(tileW, tileH);

                    var tImg = tileGo.GetComponent<Image>();
                    tImg.color = isLoaded
                        ? new Color(0.065f, 0.075f, 0.105f, 0.96f)
                        : new Color(0.14f, 0.05f, 0.06f, 0.92f);

                    var tOut = tileGo.GetComponent<Outline>();
                    tOut.effectColor = isLoaded
                        ? new Color(0.76f, 0.62f, 0.34f, 0.55f)
                        : new Color(0.82f, 0.24f, 0.24f, 0.70f);

                    var btn = tileGo.GetComponent<Button>();
                    var capturedEntry = entry;
                    var capturedClip = clip;
                    btn.onClick.AddListener(() => AuditionSound(capturedEntry, capturedClip));

                    // Key Name + Play icon
                    var nameTxt = GameBootstrapper.CreateText(tileGo.transform, "Name",
                        (isLoaded ? "▶  " : "✕  ") + entry.key, 14,
                        isLoaded ? goldBright : new Color(1f, 0.55f, 0.55f),
                        TextAnchor.MiddleLeft, new Vector2(-42f, 24f), new Vector2(320f, 24f));
                    nameTxt.fontStyle = FontStyle.Bold;
                    GameBootstrapper.AddTextShadow(nameTxt);

                    // Status & Duration badge on right
                    string badge = isLoaded ? $"OK • {clip.length:F2}s" : "MISSING";
                    var stTxt = GameBootstrapper.CreateText(tileGo.transform, "Status", badge, 11,
                        isLoaded ? new Color(0.56f, 0.96f, 0.66f) : new Color(1f, 0.45f, 0.45f),
                        TextAnchor.MiddleRight, new Vector2(138f, 24f), new Vector2(138f, 22f));
                    stTxt.fontStyle = FontStyle.Bold;

                    // Trigger Description
                    var descTxt = GameBootstrapper.CreateText(tileGo.transform, "Desc",
                        $"{entry.folder}{entry.key} — {entry.triggerDesc}", 11,
                        new Color(0.84f, 0.86f, 0.92f),
                        TextAnchor.UpperLeft, new Vector2(0f, -14f), new Vector2(414f, 44f));
                    descTxt.lineSpacing = 1.15f;
                }

                curY -= rows * (tileH + gapY) + 16f;
            }

            crt.sizeDelta = new Vector2(0f, Mathf.Abs(curY) + 30f);
            if (nowPlayingText != null)
            {
                nowPlayingText.text = $"Loaded {loadedCount} / {totalCount} game sounds — click any tile to play.";
            }
        }

        private void AuditionSound(SoundEntry entry, AudioClip clip)
        {
            StopPreview();
            if (clip == null)
            {
                if (nowPlayingText != null)
                    nowPlayingText.text = $"MISSING: {entry.folder}{entry.key} (not installed in Resources/Audio)";
                return;
            }
            if (previewSource != null)
            {
                previewSource.clip = clip;
                previewSource.volume = 0.92f;
                previewSource.loop = (entry.key == "bgm_main_menu");
                previewSource.Play();
            }
            if (nowPlayingText != null)
            {
                nowPlayingText.text = $"PLAYING: {entry.key} ({clip.length:F2}s)  |  Trigger: {entry.triggerDesc}";
            }
        }

        private void StopPreview()
        {
            if (previewSource != null && previewSource.isPlaying)
            {
                previewSource.Stop();
            }
            if (nowPlayingText != null)
            {
                nowPlayingText.text = "Stopped — click any tile below to audition.";
            }
        }
    }
}
