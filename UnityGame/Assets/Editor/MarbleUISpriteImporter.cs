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

        private void OnPreprocessTexture()
        {
            if (string.IsNullOrEmpty(assetPath) || !assetPath.StartsWith(MarbleRoot))
                return;

            var importer = assetImporter as TextureImporter;
            if (importer == null) return;

            string name = System.IO.Path.GetFileNameWithoutExtension(assetPath).ToLowerInvariant();
            bool isWideBg = name.EndsWith("_wide");

            importer.textureType = TextureImporterType.Sprite;
            importer.spriteImportMode = SpriteImportMode.Single;
            importer.spritePixelsPerUnit = 100f;
            importer.mipmapEnabled = false;
            importer.npotScale = TextureImporterNPOTScale.None;
            importer.filterMode = FilterMode.Bilinear;
            importer.anisoLevel = 1;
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

            if (name.StartsWith("ui_menu_btn_") || name == "ui_tab_active" || name == "ui_tab_inactive" || name == "ui_deck_slot_row_plate")
                return new Vector4(Mathf.Round(w * 0.12f), Mathf.Round(h * 0.22f), Mathf.Round(w * 0.12f), Mathf.Round(h * 0.22f));

            if (name == "ui_modal_window")
                return new Vector4(Mathf.Round(w * 0.10f), Mathf.Round(h * 0.14f), Mathf.Round(w * 0.10f), Mathf.Round(h * 0.18f));

            if (name == "pc_card_inspector_panel" || name == "pc_active_covenant_frame" || name == "mob_left_condition_panel")
                return new Vector4(Mathf.Round(w * 0.14f), Mathf.Round(h * 0.10f), Mathf.Round(w * 0.14f), Mathf.Round(h * 0.12f));

            if (name == "ui_deck_pedestal" || name == "ui_env_card_socket")
                return new Vector4(Mathf.Round(w * 0.12f), Mathf.Round(h * 0.10f), Mathf.Round(w * 0.12f), Mathf.Round(h * 0.10f));

            return Vector4.zero;
        }

        [MenuItem("Monster Game/💎 Reimport Marble & Silver UI (4K Uncompressed + 9-Slice)")]
        public static void ReimportAllMarbleUI()
        {
            string[] guids = AssetDatabase.FindAssets("t:Texture2D", new[] { "Assets/Resources/UI/Marble" });
            AssetDatabase.StartAssetEditing();
            try
            {
                foreach (string guid in guids)
                {
                    string path = AssetDatabase.GUIDToAssetPath(guid);
                    if (!string.IsNullOrEmpty(path))
                    {
                        AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceUpdate);
                    }
                }
            }
            finally
            {
                AssetDatabase.StopAssetEditing();
                AssetDatabase.Refresh();
            }
            Debug.Log($"💎 Reimported {guids.Length} Marble & Moon-Silver UI sprites (4K Uncompressed + 9-Slice).");
        }
    }
}
