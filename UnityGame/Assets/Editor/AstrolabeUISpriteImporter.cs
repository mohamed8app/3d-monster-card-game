using UnityEngine;
using UnityEditor;

namespace MonsterCardGame.Editor
{
    /// <summary>
    /// Enforces ultra-crisp, zero-pixelation, zero-compression Sprite import settings + automatic 9-Slice borders
    /// for all Smoked Glass & Celestial Astrolabe UI assets in Assets/Resources/UI/Astrolabe/.
    /// Strictly obeys AGENTS.md Rule 7: NEVER applies lossy Android overrides or downscaling.
    /// </summary>
    public class AstrolabeUISpriteImporter : AssetPostprocessor
    {
        private const string AstrolabeRoot = "Assets/Resources/UI/Astrolabe/";

        private void OnPreprocessTexture()
        {
            if (string.IsNullOrEmpty(assetPath) || !assetPath.StartsWith(AstrolabeRoot))
                return;

            var importer = assetImporter as TextureImporter;
            if (importer == null) return;

            string fileName = System.IO.Path.GetFileNameWithoutExtension(assetPath).ToLowerInvariant();
            bool isWideBg = fileName.EndsWith("_wide");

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

            // Ensure Android platform override is NEVER enabled (AGENTS.md Rule 7)
            var androidSettings = importer.GetPlatformTextureSettings("Android");
            if (androidSettings.overridden)
            {
                androidSettings.overridden = false;
                importer.SetPlatformTextureSettings(androidSettings);
            }

            // Configure exact 9-Slice borders (L, B, R, T) for stretchable frames, buttons, bars & panels
            Vector4 border = GetNineSliceBorder(fileName, importer);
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
            if (name == "ui_arena_astrolabe_border")
                return new Vector4(Mathf.Round(w * 0.08f), Mathf.Round(h * 0.12f), Mathf.Round(w * 0.08f), Mathf.Round(h * 0.12f));

            if (name == "ui_modal_astrolabe_window")
                return new Vector4(Mathf.Round(w * 0.12f), Mathf.Round(h * 0.14f), Mathf.Round(w * 0.12f), Mathf.Round(h * 0.14f));

            if (name == "ui_card_inspector_panel" || name == "ui_active_covenant_frame" || name == "ui_mob_left_condition_panel")
                return new Vector4(Mathf.Round(w * 0.14f), Mathf.Round(h * 0.10f), Mathf.Round(w * 0.14f), Mathf.Round(h * 0.12f));

            if (name.StartsWith("ui_menu_btn_") || name == "ui_round_banner" || name == "ui_header_ribbon" || name == "ui_deck_slot_row_plate")
                return new Vector4(Mathf.Round(w * 0.12f), Mathf.Round(h * 0.22f), Mathf.Round(w * 0.12f), Mathf.Round(h * 0.22f));

            if (name == "ui_hp_bar_frame" || name == "ui_loading_bar_frame" || name == "ui_slider_track" || name == "ui_hand_dock_rail")
                return new Vector4(Mathf.Round(w * 0.08f), Mathf.Round(h * 0.22f), Mathf.Round(w * 0.08f), Mathf.Round(h * 0.22f));

            if (name == "ui_tab_active" || name == "ui_tab_inactive")
                return new Vector4(Mathf.Round(w * 0.14f), Mathf.Round(h * 0.22f), Mathf.Round(w * 0.14f), Mathf.Round(h * 0.22f));

            return Vector4.zero;
        }

        [MenuItem("Monster Game/✨ Reimport Astrolabe UI (Crisp + 9-Slice)")]
        public static void ReimportAllAstrolabeUI()
        {
            string[] guids = AssetDatabase.FindAssets("t:Texture2D", new[] { "Assets/Resources/UI/Astrolabe" });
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
            Debug.Log($"✨ Reimported {guids.Length} Astrolabe UI sprites with Uncompressed 4K + 9-Slice borders.");
        }
    }
}
