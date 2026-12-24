using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;
using UnityEngine.EventSystems;

namespace MonsterCardGame.UI
{
    /// <summary>
    /// Centralized cache for all 32 "Polished Black Marble & Matte Moon-Silver" UI sprites
    /// located in Assets/Resources/UI/Marble/.
    /// Loads Unity Sprite assets directly to preserve 9-Slice borders (Image.Type.Sliced).
    /// </summary>
    public static class MarbleUITheme
    {
        private const string BasePath = "UI/Marble/";
        private static readonly Dictionary<string, Sprite> _cache = new Dictionary<string, Sprite>();
        private static readonly Dictionary<string, Texture2D> _texCache = new Dictionary<string, Texture2D>();

        // Core Shared Battle Relics
        public const string CommanderFrame          = "ui_commander_octagon_frame";
        public const string SpiritAmuletSocket      = "ui_spirit_amulet_socket";
        public const string SpiritSocketDormantSeal = "ui_spirit_socket_dormant_seal";
        public const string SpiritActiveHalo        = "vfx_spirit_active_halo";
        public const string CommanderSpiritCardFrame = "card_frame_commander_spirit";
        public const string HpBarFrame          = "ui_hp_bar_frame";
        public const string HpFillPlayer            = "ui_hp_fill_player";
        public const string HpFillEnemy             = "ui_hp_fill_enemy";
        public const string HpDamageTrailWhite      = "vfx_hp_damage_trail_white";
        public const string IconHpHeart         = "ui_icon_hp_heart";
        public const string EndTurnDial             = "ui_end_turn_eclipse_dial";
        public const string EndTurnUnifiedDial      = "ui_end_turn_unified_dial";
        public const string EndTurnRoundCap         = "ui_end_turn_round_cap";
        public const string EndTurnTimerRing        = "vfx_end_turn_timer_ring";
        public const string EndTurnSwordSpark       = "vfx_end_turn_sword_spark";
        public const string EndTurnDialHalo         = "vfx_end_turn_dial_halo";
        public const string DrawCardButton          = "ui_draw_card_button";
        public const string DeckPedestal            = "ui_deck_pedestal";
        public const string DeckReadyFrameGlow      = "vfx_deck_ready_frame_glow";
        public const string DeckSapphireGemFlare    = "vfx_deck_sapphire_gem_flare";
        public const string EnvCardSocket           = "ui_env_card_socket";
        public const string EnvElementUnderglow     = "vfx_env_element_underglow";
        public const string CovenantChainFrame      = "vfx_covenant_chain_frame";
        public const string CovenantChainShatter    = "vfx_covenant_chain_shatter";
        public const string CovenantChainStrand     = "vfx_covenant_chain_strand";
        public const string CovenantCenterPadlock   = "vfx_covenant_center_padlock";
        public const string CovenantPadlockLeft     = "vfx_covenant_padlock_left";
        public const string CovenantPadlockRight    = "vfx_covenant_padlock_right";
        public const string EnvSocketRunic      = "ui_env_socket_runic";
        public const string CovenantSocketRunic = "ui_covenant_socket_runic";
        public const string SacrificeBurnAltar  = "ui_sacrifice_burn_altar";
        public const string RoundBanner         = "ui_round_banner";
        public const string HandDockRail        = "ui_hand_dock_rail";
        public const string HandCompassShelf    = "ui_hand_compass_shelf";
        public const string HandTrayFrame       = "ui_hand_tray_frame";
        public const string SummonFloorRing     = "ui_summon_floor_ring";

        // Stat Gems & Utility Seals (Swapped per user direction: Cyan/Teal gem -> Mana, Purple gem -> Aether)
        public const string BadgeMana           = "ui_badge_aether";
        public const string BadgeAether         = "ui_badge_mana";
        public const string BadgeAtk            = "ui_badge_atk";
        public const string BadgeDef            = "ui_badge_def";
        public const string SealChronicle           = "ui_seal_chronicle";
        public const string SealSettings            = "ui_seal_settings_gear";
        public const string InspectorChronicleLit   = "vfx_inspector_btn_chronicle_lit";
        public const string InspectorSettingsLit    = "vfx_inspector_btn_settings_lit";
        public const string SealAudio           = "ui_seal_audio";
        public const string SealClose           = "ui_seal_close";

        // 6 Status Badges
        public const string StatusBurn          = "ui_status_burn";
        public const string StatusFreeze        = "ui_status_freeze";
        public const string StatusPoison        = "ui_status_poison";
        public const string StatusShield        = "ui_status_shield";
        public const string StatusStun          = "ui_status_stun";
        public const string StatusBuff          = "ui_status_buff";

        // PC-Specific (16:9)
        public const string PcInspectorPanel    = "pc_card_inspector_panel";
        public const string PcChronicleTablet   = "pc_chronicle_tablet";
        public const string PcCovenantFrame     = "pc_active_covenant_frame";
        public const string PcCommanderHudPlate = "pc_commander_hud_plate";
        public const string CommanderAvatarPlayer = "commander_avatar_player";
        public const string CommanderAvatarEnemy  = "commander_avatar_enemy";

        // Mobile-Specific (20:9)
        public const string MobCovenantStone    = "mob_covenant_runic_stone";
        public const string MobLeftCondPanel    = "mob_left_condition_panel";
        public const string MobCommanderHudPlate = "mob_commander_hud_plate";

        // Phase 3 — Main Menu, Audio, Modals, Victory/Defeat & Collection Vault
        public const string MainMenuBgWide      = "ui_main_menu_bg_wide";
        public const string MainMenuBgSanctuary = "ui_main_menu_bg_sanctuary";
        public const string PcTopNavBar         = "pc_top_nav_bar";
        public const string PcActiveDeckBar     = "pc_active_deck_bar";
        public const string DiamondAvatarFrame  = "ui_diamond_avatar_frame";
        public const string PcModeCardFrame     = "pc_mode_card_frame";
        public const string PcModeArtAiDuel     = "pc_mode_art_ai_duel";
        public const string PcModeArtCampaign   = "pc_mode_art_campaign";
        public const string PcModeArtRanked     = "pc_mode_art_ranked";
        public const string IconActiveDeck      = "ui_icon_active_deck";
        public const string IconActiveDeckVeil  = "ui_icon_active_deck_veil";
        public const string LogoVeilStarOnly    = "ui_logo_veil_star_only";
        public const string IndicatorRedDot     = "ui_indicator_red_dot";

        // Mobile (20:9) Main Menu Hub
        public const string MobBottomNavBar     = "mob_bottom_nav_bar";
        public const string MobProfileBanner    = "mob_profile_banner_plate";
        public const string MobBtnPlayHero      = "mob_btn_play_hero";
        public const string MobCardInspectPopup = "mob_card_inspect_popup";
        public const string MobHandTrayFrame    = "mob_hand_tray_frame";
        public const string MobCovenantStoneFrame = "mob_covenant_stone_frame";
        public const string TitleCrest          = "ui_title_crest_emblem";
        public const string MenuBtnHero         = "ui_menu_btn_hero";
        public const string MenuBtnHeroWide     = "ui_menu_btn_hero_wide";
        public const string MenuBtnNormal       = "ui_menu_btn_normal";
        public const string MenuBtnSlim         = "ui_menu_btn_slim";
        public const string MenuBtnHover        = "ui_menu_btn_hover";
        public const string LoadingBarFrame     = "ui_loading_bar_frame";
        public const string LoadingBarFill      = "ui_loading_bar_fill";
        public const string SliderTrack         = "ui_slider_track";
        public const string SliderFill          = "ui_slider_fill";
        public const string SliderKnob          = "ui_slider_knob";
        public const string ToggleOn            = "ui_toggle_on";
        public const string ToggleOff           = "ui_toggle_off";
        public const string IconAudioMaster     = "ui_icon_audio_master";
        public const string IconAudioSfx        = "ui_icon_audio_sfx";
        public const string IconAudioMusic      = "ui_icon_audio_music";
        public const string IconLanguage        = "ui_icon_language";
        public const string ModalWindow         = "ui_modal_window";
        public const string ResultModalFrame    = "ui_result_modal_frame";
        public const string TabActive           = "ui_tab_active";
        public const string TabInactive         = "ui_tab_inactive";
        public const string HeaderRibbon        = "ui_header_ribbon";
        public const string VictoryCrest        = "ui_victory_crest";
        public const string DefeatCrest         = "ui_defeat_crest";
        public const string VictoryBgWide       = "ui_victory_bg_wide";
        public const string DefeatBgWide        = "ui_defeat_bg_wide";
        public const string DeckSlotRowPlate    = "ui_deck_slot_row_plate";
        public const string CollectionBgWide    = "ui_collection_vault_bg_wide";

        public static bool IsAvailable => GetSprite(EndTurnDial) != null;

        public static Texture2D GetTexture(string key)
        {
            if (string.IsNullOrEmpty(key)) return null;
            if (_texCache.TryGetValue(key, out var cached) && cached != null)
                return cached;
            var tex = Resources.Load<Texture2D>(BasePath + key);
            if (tex != null) _texCache[key] = tex;
            return tex;
        }

        public static Sprite GetSprite(string key)
        {
            if (string.IsNullOrEmpty(key)) return null;
            if (_cache.TryGetValue(key, out var cached) && cached != null)
                return cached;

            var sp = Resources.Load<Sprite>(BasePath + key);
            if (sp == null)
            {
                var tex = Resources.Load<Texture2D>(BasePath + key);
                if (tex != null)
                {
                    tex.filterMode = FilterMode.Trilinear;
                    tex.anisoLevel = 8;
                    sp = Sprite.Create(tex, new Rect(0, 0, tex.width, tex.height), new Vector2(0.5f, 0.5f), 100f);
                }
            }
            else if (sp.texture != null)
            {
                sp.texture.filterMode = FilterMode.Trilinear;
                sp.texture.anisoLevel = 8;
            }
            if (sp != null) _cache[key] = sp;
            return sp;
        }

        public static Sprite GetCovenantRuneSprite(int cardId)
        {
            if (cardId <= 0) return null;
            return GetSprite($"CovenantRunes/mob_cov_rune_{cardId}");
        }

        public static bool ApplySprite(Image img, string key, bool preserveAspectIfNotSliced = true, float ppuMult = 1f)
        {
            if (img == null) return false;
            var sp = GetSprite(key);
            if (sp == null) return false;

            img.sprite = sp;
            img.color = Color.white;
            if (sp.border.sqrMagnitude > 0.01f)
            {
                img.type = Image.Type.Sliced;
                img.pixelsPerUnitMultiplier = ppuMult;
                img.preserveAspect = false;
            }
            else
            {
                img.type = Image.Type.Simple;
                img.preserveAspect = preserveAspectIfNotSliced;
            }
            return true;
        }

        public static bool ApplyFilledBar(Image img, string key)
        {
            if (img == null) return false;
            var sp = GetSprite(key);
            if (sp == null) return false;

            img.sprite = sp;
            img.color = Color.white;
            img.type = Image.Type.Filled;
            img.fillMethod = Image.FillMethod.Horizontal;
            img.fillOrigin = (int)Image.OriginHorizontal.Left;
            img.preserveAspect = false;
            return true;
        }

        private static Sprite _shimmerGradSprite;

        private static Sprite GetHorizontalShimmerSprite()
        {
            if (_shimmerGradSprite != null) return _shimmerGradSprite;
            int w = 64, h = 4;
            var tex = new Texture2D(w, h, TextureFormat.RGBA32, false);
            tex.wrapMode = TextureWrapMode.Clamp;
            tex.filterMode = FilterMode.Bilinear;
            for (int x = 0; x < w; x++)
            {
                float t = (float)x / (w - 1);
                float a = Mathf.Pow(Mathf.Sin(t * Mathf.PI), 1.8f);
                Color c = new Color(1f, 1f, 1f, a);
                for (int y = 0; y < h; y++) tex.SetPixel(x, y, c);
            }
            tex.Apply();
            _shimmerGradSprite = Sprite.Create(tex, new Rect(0, 0, w, h), new Vector2(0.5f, 0.5f));
            return _shimmerGradSprite;
        }

        /// <summary>
        /// Attaches a sleek Moon-Silver hover shimmer sweep & subtle silver gleam (ZERO yellow!).
        /// </summary>
        public static void AttachSmoothHoverFade(GameObject btnGo, Sprite hoverSprite = null, bool useSliced = true)
        {
            if (btnGo == null) return;
            var btn = btnGo.GetComponent<Button>();
            if (btn != null) btn.transition = Selectable.Transition.None;

            // Clipped interior container for the sweeping moon-silver shimmer glint
            var fxClip = new GameObject("SilverShimmerClip", typeof(RectTransform), typeof(RectMask2D));
            fxClip.transform.SetParent(btnGo.transform, false);
            fxClip.transform.SetAsFirstSibling();
            var crt = fxClip.GetComponent<RectTransform>();
            crt.anchorMin = new Vector2(0.03f, 0.08f);
            crt.anchorMax = new Vector2(0.97f, 0.92f);
            crt.offsetMin = Vector2.zero;
            crt.offsetMax = Vector2.zero;

            var rimGo = new GameObject("SilverGleamOverlay", typeof(RectTransform), typeof(Image));
            rimGo.transform.SetParent(fxClip.transform, false);
            var rrt = rimGo.GetComponent<RectTransform>();
            rrt.anchorMin = Vector2.zero;
            rrt.anchorMax = Vector2.one;
            rrt.offsetMin = Vector2.zero;
            rrt.offsetMax = Vector2.zero;
            var rimImg = rimGo.GetComponent<Image>();
            rimImg.sprite = GetHorizontalShimmerSprite();
            rimImg.color = new Color(0.84f, 0.91f, 1.0f, 0f);
            rimImg.raycastTarget = false;

            var shimGo = new GameObject("SilverShimmerSweep", typeof(RectTransform), typeof(Image));
            shimGo.transform.SetParent(fxClip.transform, false);
            var srt = shimGo.GetComponent<RectTransform>();
            srt.anchorMin = new Vector2(-0.3f, 0f);
            srt.anchorMax = new Vector2(-0.1f, 1f);
            srt.offsetMin = Vector2.zero;
            srt.offsetMax = Vector2.zero;
            var shimImg = shimGo.GetComponent<Image>();
            shimImg.sprite = GetHorizontalShimmerSprite();
            shimImg.color = new Color(0.90f, 0.95f, 1.0f, 0f);
            shimImg.raycastTarget = false;

            var fader = btnGo.GetComponent<MenuPlaqueHoverFader>() ?? btnGo.AddComponent<MenuPlaqueHoverFader>();
            fader.baseButtonImage = btnGo.GetComponent<Image>();
            fader.rimGlowImage = rimImg;
            fader.shimmerBar = srt;
            fader.shimmerImage = shimImg;
        }
    }
}
