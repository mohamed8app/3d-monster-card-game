using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;

namespace MonsterCardGame.UI
{
    /// <summary>
    /// Centralized, zero-allocation cache for all 52 "Smoked Glass & Celestial Astrolabe" UI sprites
    /// located in Assets/Resources/UI/Astrolabe/.
    /// Loads Unity Sprite assets directly so 9-Slice borders (Image.Type.Sliced) are preserved 100%.
    /// </summary>
    public static class AstrolabeUITheme
    {
        private const string BasePath = "UI/Astrolabe/";
        private static readonly Dictionary<string, Sprite> _spriteCache = new Dictionary<string, Sprite>();
        private static readonly Dictionary<string, Texture2D> _texCache = new Dictionary<string, Texture2D>();

        // Batch 1 — Battle Screen Core
        public const string ArenaBorder         = "ui_arena_astrolabe_border";
        public const string CommanderFrame      = "ui_commander_diamond_frame";
        public const string HpBarFrame          = "ui_hp_bar_frame";
        public const string HpFillPlayer        = "ui_hp_fill_player";
        public const string HpFillEnemy         = "ui_hp_fill_enemy";
        public const string EndTurnDial         = "ui_astrolabe_end_turn_dial";
        public const string CardInspectorPanel  = "ui_card_inspector_panel";
        public const string ActiveCovenantFrame = "ui_active_covenant_frame";
        public const string DeckPedestalFrame   = "ui_deck_pedestal_frame";
        public const string SacrificeSeal       = "ui_sacrifice_seal";
        public const string RoundBanner         = "ui_round_banner";
        public const string HandDockRail        = "ui_hand_dock_rail";

        // Batch 2 — Indicators & Seals
        public const string BadgeMana           = "ui_badge_mana";
        public const string BadgeAether         = "ui_badge_aether";
        public const string BadgeAtk            = "ui_badge_atk";
        public const string BadgeDef            = "ui_badge_def";
        public const string SealChronicle       = "ui_seal_chronicle";
        public const string SealSettings        = "ui_seal_settings";
        public const string SealAudio           = "ui_seal_audio";
        public const string SealClose           = "ui_seal_close";
        public const string StatusBurn          = "ui_status_burn";
        public const string StatusFreeze        = "ui_status_freeze";
        public const string StatusPoison        = "ui_status_poison";
        public const string StatusShield        = "ui_status_shield";
        public const string StatusStun          = "ui_status_stun";
        public const string StatusBuff          = "ui_status_buff";
        public const string GemManaCost         = "ui_gem_mana_cost";
        public const string GemCommon           = "ui_gem_common";
        public const string GemRare             = "ui_gem_rare";
        public const string GemMythic           = "ui_gem_mythic";
        public const string SummonCircle        = "ui_summon_astrolabe_circle";

        // Batch 3 & 4 — Menus, Modals, Controls, Loading
        public const string MainMenuBgWide      = "ui_main_menu_eclipse_sanctuary_wide";
        public const string CollectionBgWide    = "ui_collection_vault_bg_wide";
        public const string TitleCrest          = "ui_title_crest_emblem";
        public const string MenuBtnHero         = "ui_menu_btn_hero";
        public const string MenuBtnNormal       = "ui_menu_btn_normal";
        public const string MenuBtnHover        = "ui_menu_btn_hover";
        public const string ModalWindow         = "ui_modal_astrolabe_window";
        public const string HeaderRibbon        = "ui_header_ribbon";
        public const string TabActive           = "ui_tab_active";
        public const string TabInactive         = "ui_tab_inactive";
        public const string SliderTrack         = "ui_slider_track";
        public const string SliderFill          = "ui_slider_fill";
        public const string SliderKnob          = "ui_slider_knob";
        public const string ToggleOn            = "ui_toggle_on";
        public const string VictoryCrest        = "ui_victory_crest";
        public const string DefeatCrest         = "ui_defeat_crest";
        public const string LoadingBarFrame     = "ui_loading_bar_frame";
        public const string LoadingBarFill      = "ui_loading_bar_fill";
        public const string DeckSlotRowPlate    = "ui_deck_slot_row_plate";

        // Batch 5 — Mobile-Specific Covenant Runic Stone & Left Condition Panel
        public const string MobCovenantStone    = "ui_mob_covenant_runic_stone";
        public const string MobLeftCondPanel    = "ui_mob_left_condition_panel";

        public static Sprite GetSprite(string key)
        {
            if (string.IsNullOrEmpty(key)) return null;
            if (_spriteCache.TryGetValue(key, out var cached) && cached != null)
                return cached;

            // Load Sprite directly first to preserve Unity 9-Slice borders!
            var sp = Resources.Load<Sprite>(BasePath + key);
            if (sp == null)
            {
                var tex = Resources.Load<Texture2D>(BasePath + key);
                if (tex != null)
                {
                    sp = Sprite.Create(tex, new Rect(0, 0, tex.width, tex.height), new Vector2(0.5f, 0.5f), 100f);
                }
            }
            if (sp != null) _spriteCache[key] = sp;
            return sp;
        }

        public static Texture2D GetTexture(string key)
        {
            if (string.IsNullOrEmpty(key)) return null;
            if (_texCache.TryGetValue(key, out var cached) && cached != null)
                return cached;

            var tex = Resources.Load<Texture2D>(BasePath + key);
            if (tex != null) _texCache[key] = tex;
            return tex;
        }

        /// <summary>
        /// Applies a Sprite cleanly to an Image: uses Sliced when the sprite has 9-Slice borders,
        /// otherwise Simple with optional preserveAspect so icons/medallions NEVER stretch or pixelate.
        /// </summary>
        public static bool ApplySprite(Image img, string key, bool preserveAspectIfNotSliced = true, float pixelsPerUnitMultiplier = 1f)
        {
            if (img == null) return false;
            var sp = GetSprite(key);
            if (sp == null) return false;

            img.sprite = sp;
            img.color = Color.white;
            bool hasBorder = sp.border.sqrMagnitude > 0.01f;
            if (hasBorder)
            {
                img.type = Image.Type.Sliced;
                img.pixelsPerUnitMultiplier = pixelsPerUnitMultiplier;
                img.preserveAspect = false;
            }
            else
            {
                img.type = Image.Type.Simple;
                img.preserveAspect = preserveAspectIfNotSliced;
            }
            return true;
        }
    }
}
