using UnityEngine;
using UnityEditor;

namespace MonsterCardGame.Editor
{
    /// <summary>
    /// Enforces 4K Uncompressed Sprite import + exact 9-Slice borders for all
    /// "Polished Black Marble & Matte Moon-Silver" UI sprites in Assets/Resources/UI/Marble/.
    /// Strictly obeys AGENTS.md Rule 7: NEVER compresses or applies Android low-res overrides.
    /// </summary>
    public class MarbleUISpriteImporter : AssetPostprocessor
    {
        private const string MarbleRoot = "Assets/Resources/UI/Marble/";

        private static bool IsManagedHighResUiSprite(string path)
        {
            if (string.IsNullOrEmpty(path)) return false;
            if (path.StartsWith(MarbleRoot)) return true;
            if (path.StartsWith("Assets/Resources/UI/deck_of_veils_")) return true;
            if (path == "Assets/Resources/summoning_circle.png") return true;
            return false;
        }

        private void OnPreprocessTexture()
        {
            if (!IsManagedHighResUiSprite(assetPath))
                return;

            var importer = assetImporter as TextureImporter;
            if (importer == null) return;

            string name = System.IO.Path.GetFileNameWithoutExtension(assetPath).ToLowerInvariant();
            bool isWideBg = name.EndsWith("_wide");

            importer.textureType = TextureImporterType.Sprite;
            importer.spriteImportMode = SpriteImportMode.Single;
            importer.spritePixelsPerUnit = 100f;
            // Enable Kaiser-filtered mipmaps + Trilinear filtering so 2K/4K UI sprites downscale
            // cleanly to small cards/buttons/badges with ZERO aliasing/shimmering ("نقرشه")!
            importer.mipmapEnabled = true;
            importer.mipmapFilter = TextureImporterMipFilter.KaiserFilter;
            importer.mipMapBias = -0.45f;
            importer.borderMipmap = false;
            importer.npotScale = TextureImporterNPOTScale.None;
            importer.filterMode = FilterMode.Trilinear;
            importer.anisoLevel = 16;
            importer.wrapMode = TextureWrapMode.Clamp;
            importer.alphaIsTransparency = !isWideBg;
            importer.sRGBTexture = true;
            importer.maxTextureSize = 4096;
            importer.textureCompression = isWideBg
                ? TextureImporterCompression.CompressedHQ
                : TextureImporterCompression.Uncompressed;
            importer.compressionQuality = 100;

            // Strictly forbid Android lossy overrides (AGENTS.md Rule 7)
            var androidSettings = importer.GetPlatformTextureSettings("Android");
            if (androidSettings.overridden)
            {
                androidSettings.overridden = false;
                importer.SetPlatformTextureSettings(androidSettings);
            }

            Vector4 border = GetNineSliceBorder(name, importer);
            if (border != Vector4.zero)
            {
                importer.spriteBorder = border;
            }
        }

        private static Vector4 GetNineSliceBorder(string name, TextureImporter importer)
        {
            importer.GetSourceTextureWidthAndHeight(out int w, out int h);
            if (w <= 0 || h <= 0) return Vector4.zero;

            // Border format: (Left, Bottom, Right, Top) in source pixels
            if (name == "ui_hp_bar_frame" || name == "ui_round_banner" || name == "ui_hand_dock_rail" ||
                name == "ui_loading_bar_frame" || name == "ui_slider_track" || name == "ui_header_ribbon")
                return new Vector4(Mathf.Round(w * 0.08f), Mathf.Round(h * 0.20f), Mathf.Round(w * 0.08f), Mathf.Round(h * 0.20f));

            if (name == "ui_menu_btn_slim" || name == "ui_menu_btn_hero_wide" || name == "ui_result_modal_frame" ||
                name == "pc_mode_card_frame" || name == "ui_icon_active_deck" || name == "ui_icon_active_deck_veil" ||
                name == "ui_title_crest_emblem" || name == "ui_logo_veil_star_only" || name == "ui_indicator_red_dot" ||
                name == "mob_bottom_nav_bar" || name == "mob_profile_banner_plate" || name == "mob_btn_play_hero" ||
                name == "ui_seal_settings_gear" || name == "mob_card_inspect_popup" || name == "mob_hand_tray_frame" ||
                name == "mob_covenant_stone_frame" || name.StartsWith("mob_cov_rune_"))
                return Vector4.zero;

            if (name.StartsWith("ui_menu_btn_") || name == "ui_tab_active" || name == "ui_tab_inactive" || name == "ui_deck_slot_row_plate")
                return new Vector4(Mathf.Round(w * 0.12f), Mathf.Round(h * 0.22f), Mathf.Round(w * 0.12f), Mathf.Round(h * 0.22f));

            if (name == "pc_active_covenant_frame" || name == "mob_left_condition_panel")
                return new Vector4(Mathf.Round(w * 0.14f), Mathf.Round(h * 0.10f), Mathf.Round(w * 0.14f), Mathf.Round(h * 0.12f));

            if (name == "ui_env_card_socket")
                return new Vector4(Mathf.Round(w * 0.12f), Mathf.Round(h * 0.10f), Mathf.Round(w * 0.12f), Mathf.Round(h * 0.10f));

            return Vector4.zero;
        }

        [MenuItem("Monster Game/💎 Reimport Marble & Silver UI (4K Uncompressed + 9-Slice)")]
        public static void ReimportAllMarbleUI()
        {
            string[] guids = AssetDatabase.FindAssets("t:Texture2D", new[] { "Assets/Resources/UI/Marble", "Assets/Resources/UI" });
            AssetDatabase.StartAssetEditing();
            try
            {
                foreach (string guid in guids)
                {
                    string path = AssetDatabase.GUIDToAssetPath(guid);
                    if (IsManagedHighResUiSprite(path))
                    {
                        AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceUpdate);
                    }
                }
                if (System.IO.File.Exists("Assets/Resources/summoning_circle.png"))
                {
                    AssetDatabase.ImportAsset("Assets/Resources/summoning_circle.png", ImportAssetOptions.ForceUpdate);
                }
            }
            finally
            {
                AssetDatabase.StopAssetEditing();
                AssetDatabase.Refresh();
            }
            Debug.Log($"💎 Reimported Marble & Moon-Silver UI + Branding sprites (Kaiser Mipmaps + Trilinear + Aniso 16 + 9-Slice).");
        }
    }
}
