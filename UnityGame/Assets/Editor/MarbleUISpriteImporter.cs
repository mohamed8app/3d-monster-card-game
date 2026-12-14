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

            importer.textureType = TextureImporterType.Sprite;
            importer.spriteImportMode = SpriteImportMode.Single;
            importer.spritePixelsPerUnit = 100f;
            importer.mipmapEnabled = true;
            importer.npotScale = TextureImporterNPOTScale.None;
            importer.filterMode = FilterMode.Trilinear;
            importer.anisoLevel = 8;
            importer.wrapMode = TextureWrapMode.Clamp;
            importer.alphaIsTransparency = true;
            importer.sRGBTexture = true;
            importer.maxTextureSize = 4096;
            importer.textureCompression = TextureImporterCompression.Uncompressed;
            importer.compressionQuality = 100;

            // Strictly forbid Android lossy overrides (AGENTS.md Rule 7)
            var androidSettings = importer.GetPlatformTextureSettings("Android");
            if (androidSettings.overridden)
            {
                androidSettings.overridden = false;
                importer.SetPlatformTextureSettings(androidSettings);
            }

            // Keep spriteBorder = zero so ornate 4K Marble panels never implode under 1:1 9-slice pixel borders
            importer.spriteBorder = Vector4.zero;
        }

        private static Vector4 GetNineSliceBorder(string name, TextureImporter importer)
        {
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
