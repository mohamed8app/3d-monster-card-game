using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;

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

        // Core Shared Battle Relics
        public const string CommanderFrame      = "ui_commander_octagon_frame";
        public const string SpiritAmuletSocket  = "ui_spirit_amulet_socket";
        public const string HpBarFrame          = "ui_hp_bar_frame";
        public const string HpFillPlayer        = "ui_hp_fill_player";
        public const string HpFillEnemy         = "ui_hp_fill_enemy";
        public const string EndTurnDial         = "ui_end_turn_eclipse_dial";
        public const string DrawCardButton      = "ui_draw_card_button";
        public const string DeckPedestal        = "ui_deck_pedestal";
        public const string EnvCardSocket       = "ui_env_card_socket";
        public const string SacrificeBurnAltar  = "ui_sacrifice_burn_altar";
        public const string RoundBanner         = "ui_round_banner";
        public const string HandDockRail        = "ui_hand_dock_rail";
        public const string SummonFloorRing     = "ui_summon_floor_ring";

        // Stat Gems & Utility Seals
        public const string BadgeMana           = "ui_badge_mana";
        public const string BadgeAether         = "ui_badge_aether";
        public const string BadgeAtk            = "ui_badge_atk";
        public const string BadgeDef            = "ui_badge_def";
        public const string SealChronicle       = "ui_seal_chronicle";
        public const string SealSettings        = "ui_seal_settings";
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
        public const string PcCovenantFrame     = "pc_active_covenant_frame";
        public const string PcCommanderHudPlate = "pc_commander_hud_plate";

        // Mobile-Specific (20:9)
        public const string MobCovenantStone    = "mob_covenant_runic_stone";
        public const string MobLeftCondPanel    = "mob_left_condition_panel";
        public const string MobCommanderHudPlate = "mob_commander_hud_plate";

        public static bool IsAvailable => GetSprite(EndTurnDial) != null;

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
    }
}
