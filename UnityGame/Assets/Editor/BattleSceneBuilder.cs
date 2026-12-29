#if UNITY_EDITOR
using System;
using System.IO;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEngine;
using UnityEngine.UI;
using MonsterCardGame.Core;
using MonsterCardGame.UI;

namespace MonsterCardGame.Editor
{
    public class BattleSceneBuilder
    {
        [MenuItem("Monster Game/🚀 Setup Battle Scene")]
        public static void BuildScene()
        {
            var newScene = UnityEditor.SceneManagement.EditorSceneManager.NewScene(
                UnityEditor.SceneManagement.NewSceneSetup.EmptyScene,
                UnityEditor.SceneManagement.NewSceneMode.Single);

            // Build the interactive battlefield scene
            GameBootstrapper.AutoInitializeGame();

            // Save scene to Assets/Scenes/MainBattleScene.unity
            if (!AssetDatabase.IsValidFolder("Assets/Scenes"))
            {
                AssetDatabase.CreateFolder("Assets", "Scenes");
            }

            string scenePath = "Assets/Scenes/MainBattleScene.unity";
            UnityEditor.SceneManagement.EditorSceneManager.SaveScene(newScene, scenePath);

            Debug.Log($"🎉 Built and saved game scene at: {scenePath}");

            if (!Application.isBatchMode)
            {
                EditorUtility.DisplayDialog("Battlefield Setup Complete", "The tactical battlefield, leader panels, hand dock, and command controls have been built!\n\nPress Play (▶️) to start!", "OK");
            }
        }

        public static void ApplyDeckOfVeilsBranding()
        {
            PlayerSettings.productName = "Deck of Veils";

            string iconPath = "Assets/Resources/UI/deck_of_veils_icon.png";
            string emblemPath = "Assets/Resources/UI/deck_of_veils_emblem.png";

            // Ensure emblem is imported as Sprite with Kaiser Mipmaps + Trilinear (zero aliasing/shimmer)
            var emblemImporter = AssetImporter.GetAtPath(emblemPath) as TextureImporter;
            if (emblemImporter != null && (emblemImporter.textureType != TextureImporterType.Sprite || !emblemImporter.mipmapEnabled))
            {
                emblemImporter.textureType = TextureImporterType.Sprite;
                emblemImporter.alphaIsTransparency = true;
                emblemImporter.mipmapEnabled = true;
                emblemImporter.mipmapFilter = TextureImporterMipFilter.KaiserFilter;
                emblemImporter.mipMapBias = -0.45f;
                emblemImporter.filterMode = FilterMode.Trilinear;
                emblemImporter.anisoLevel = 16;
                emblemImporter.SaveAndReimport();
            }

            var iconTex = AssetDatabase.LoadAssetAtPath<Texture2D>(iconPath);
            if (iconTex != null)
            {
                PlayerSettings.SetIcons(NamedBuildTarget.Unknown, new Texture2D[] { iconTex }, IconKind.Any);
                int[] winSizes = PlayerSettings.GetIconSizes(NamedBuildTarget.Standalone, IconKind.Application);
                if (winSizes != null && winSizes.Length > 0)
                {
                    var winIcons = new Texture2D[winSizes.Length];
                    for (int i = 0; i < winIcons.Length; i++) winIcons[i] = iconTex;
                    PlayerSettings.SetIcons(NamedBuildTarget.Standalone, winIcons, IconKind.Application);
                }
                int[] andSizes = PlayerSettings.GetIconSizes(NamedBuildTarget.Android, IconKind.Application);
                if (andSizes != null && andSizes.Length > 0)
                {
                    var andIcons = new Texture2D[andSizes.Length];
                    for (int i = 0; i < andIcons.Length; i++) andIcons[i] = iconTex;
                    PlayerSettings.SetIcons(NamedBuildTarget.Android, andIcons, IconKind.Application);
                }
                Debug.Log("✅ [Branding] Set Deck of Veils App Icon for Windows (.exe) & Android (.apk).");
            }

            var emblemSprite = AssetDatabase.LoadAssetAtPath<Sprite>(emblemPath);
            if (emblemSprite != null)
            {
                PlayerSettings.SplashScreen.show = true;
                PlayerSettings.SplashScreen.showUnityLogo = false;
                PlayerSettings.SplashScreen.backgroundColor = new Color(0.025f, 0.02f, 0.035f, 1f);
                PlayerSettings.SplashScreen.animationMode = PlayerSettings.SplashScreen.AnimationMode.Dolly;
                PlayerSettings.SplashScreen.drawMode = PlayerSettings.SplashScreen.DrawMode.AllSequential;
                PlayerSettings.SplashScreen.logos = new PlayerSettings.SplashScreenLogo[]
                {
                    PlayerSettings.SplashScreenLogo.Create(2.4f, emblemSprite)
                };
                Debug.Log("✅ [Branding] Configured Deck of Veils Splash Screen Logo.");
            }

            AssetDatabase.SaveAssets();
        }

        [MenuItem("Monster Game/🖥️ UI Preview: Auto (Platform Default)")]
        public static void PreviewUIAuto()
        {
            MonsterCardGame.UI.UILayoutProfile.Mode = MonsterCardGame.UI.UILayoutMode.Auto;
            Debug.Log("🖥️ UI Preview Mode set to: Auto");
        }

        [MenuItem("Monster Game/🖥️ UI Preview: Force Desktop (PC)")]
        public static void PreviewUIDesktop()
        {
            MonsterCardGame.UI.UILayoutProfile.Mode = MonsterCardGame.UI.UILayoutMode.ForceDesktop;
            Debug.Log("🖥️ UI Preview Mode set to: ForceDesktop (PC)");
        }

        [MenuItem("Monster Game/📱 UI Preview: Force Mobile (Android-iOS)")]
        public static void PreviewUIMobile()
        {
            MonsterCardGame.UI.UILayoutProfile.Mode = MonsterCardGame.UI.UILayoutMode.ForceMobile;
            Debug.Log("📱 UI Preview Mode set to: ForceMobile (Runic Covenant Stone + Left Condition Panel + SafeArea)");
        }

        [MenuItem("Monster Game/📦 Build Windows Game .EXE")]
        public static void BuildWindowsExe()
        {
            Debug.Log("🚀 Building Windows Executable (DeckOfVeils.exe)...");

            ApplyDeckOfVeilsBranding();

            // Create a clean minimal boot scene (GameBootstrapper.AutoInitializeGame destroys pre-baked objects on Frame 1 anyway).
            // Keeping MainBattleScene minimal eliminates Unity 6's serialized 'level0 is corrupted! Position out of bounds!' crash
            // and removes ~437 MB of duplicate pre-baked sharedassets0 bloat!
            var bootScene = UnityEditor.SceneManagement.EditorSceneManager.NewScene(
                UnityEditor.SceneManagement.NewSceneSetup.DefaultGameObjects,
                UnityEditor.SceneManagement.NewSceneMode.Single);
            if (!AssetDatabase.IsValidFolder("Assets/Scenes"))
                AssetDatabase.CreateFolder("Assets", "Scenes");
            string scenePath = "Assets/Scenes/MainBattleScene.unity";
            UnityEditor.SceneManagement.EditorSceneManager.SaveScene(bootScene, scenePath);

            string projectRoot = Path.GetFullPath(Path.Combine(Application.dataPath, "../.."));
            string buildFolder = Path.Combine(projectRoot, "Builds", "Game_Windows_Exe");
            if (!Directory.Exists(buildFolder))
            {
                Directory.CreateDirectory(buildFolder);
            }

            string exePath = buildFolder + "/DeckOfVeils.exe";
            string[] scenes = new string[] { scenePath };

            BuildPlayerOptions buildPlayerOptions = new BuildPlayerOptions();
            buildPlayerOptions.scenes = scenes;
            buildPlayerOptions.locationPathName = exePath;
            buildPlayerOptions.target = BuildTarget.StandaloneWindows64;
            buildPlayerOptions.options = BuildOptions.CleanBuildCache;

            // Remove stale serialized level/asset/json files before building to prevent Unity 6 incremental corruption
            string dataDir = Path.Combine(buildFolder, "DeckOfVeils_Data");
            if (Directory.Exists(dataDir))
            {
                string[] stalePatterns = new string[] { "level*", "sharedassets*", "globalgamemanagers*", "resources.*", "RuntimeInitializeOnLoads.json", "ScriptingAssemblies.json" };
                foreach (string pattern in stalePatterns)
                {
                    foreach (string staleFile in Directory.GetFiles(dataDir, pattern))
                    {
                        try { File.Delete(staleFile); } catch { }
                    }
                }
            }

            BuildReport report = BuildPipeline.BuildPlayer(buildPlayerOptions);
            BuildSummary summary = report.summary;

            if (summary.result == BuildResult.Succeeded)
            {
                Debug.Log($"🎉 Build Succeeded! Size: {summary.totalSize} bytes. Path: {exePath}");
            }
            else
            {
                Debug.LogError($"❌ Build Failed: {summary.result}");
            }
        }

        [MenuItem("Monster Game/📱 Build Compressed Android .APK")]
        public static void BuildCompressedAndroidApk()
        {
            Debug.Log("🚀 Preparing maximum-compression Android APK build...");
            ApplyDeckOfVeilsBranding();

            string projectRoot = Path.GetFullPath(Path.Combine(Application.dataPath, "../.."));
            string saFullPath = Path.Combine(Application.dataPath, "StreamingAssets");
            string saBackupPath = Path.Combine(projectRoot, "_AndroidBackup_StreamingAssets");
            string compressedVideosDir = Path.Combine(projectRoot, "Builds", "_AndroidBuildCache", "Videos");
            string tempResEnv = Path.Combine(Application.dataPath, "Resources", "Environments");
            string tempResCardsArt = Path.Combine(Application.dataPath, "Resources", "CardsArt");
            string apkFolder = Path.Combine(projectRoot, "Builds", "Game_Android_Apk");
            if (!Directory.Exists(apkFolder)) Directory.CreateDirectory(apkFolder);
            string apkPath = Path.Combine(apkFolder, "DeckOfVeils.apk");

            bool movedStreamingAssets = false;

            try
            {
                // 1. Recover cleanly if an interrupted staging backup exists
                if (Directory.Exists(saBackupPath))
                {
                    if (!Directory.Exists(saFullPath))
                    {
                        Directory.Move(saBackupPath, saFullPath);
                    }
                    else
                    {
                        Debug.LogError("❌ Found both StreamingAssets and _AndroidBackup_StreamingAssets. Aborting to protect assets.");
                        return;
                    }
                }

                // 2. Back up full-resolution PC StreamingAssets cleanly outside Assets
                if (Directory.Exists(saFullPath))
                {
                    Directory.Move(saFullPath, saBackupPath);
                    movedStreamingAssets = true;
                }

                // 3. Stage lightweight StreamingAssets (compressed 432p H.264 MP4 loops only)
                string stagedVideosDir = Path.Combine(saFullPath, "Environments", "Videos");
                Directory.CreateDirectory(stagedVideosDir);
                if (Directory.Exists(compressedVideosDir))
                {
                    foreach (string mp4 in Directory.GetFiles(compressedVideosDir, "*.mp4"))
                    {
                        File.Copy(mp4, Path.Combine(stagedVideosDir, Path.GetFileName(mp4)), true);
                    }
                }

                // 4. Copy Env JPGs, Env Ambient WAVs, and Leader PNGs temporarily into Resources so Unity compresses them (ASTC 8x8 + Mono Vorbis)
                string backupEnvDir = Path.Combine(saBackupPath, "Environments");
                if (Directory.Exists(backupEnvDir))
                {
                    Directory.CreateDirectory(tempResEnv);
                    foreach (string f in Directory.GetFiles(backupEnvDir))
                    {
                        string ext = Path.GetExtension(f).ToLowerInvariant();
                        if (ext == ".jpg" || ext == ".jpeg" || ext == ".png")
                        {
                            File.Copy(f, Path.Combine(tempResEnv, Path.GetFileName(f)), true);
                        }
                    }
                }

                string backupAudioDir = Path.Combine(saBackupPath, "Audio", "Environments");
                if (Directory.Exists(backupAudioDir))
                {
                    Directory.CreateDirectory(tempResEnv);
                    foreach (string f in Directory.GetFiles(backupAudioDir))
                    {
                        string ext = Path.GetExtension(f).ToLowerInvariant();
                        if (ext == ".wav" || ext == ".mp3" || ext == ".ogg")
                        {
                            File.Copy(f, Path.Combine(tempResEnv, Path.GetFileName(f)), true);
                        }
                    }
                }

                CopyCardsArtFolderToTempResources(saBackupPath, "Leaders", tempResCardsArt);
                CopyCardsArtFolderToTempResources(saBackupPath, "Monsters", tempResCardsArt);
                CopyCardsArtFolderToTempResources(saBackupPath, "Covenants", tempResCardsArt);

                AssetDatabase.Refresh(ImportAssetOptions.ForceUpdate);

                // 5. Apply Android-only Texture compression ONLY to temporary staged copies (NEVER touch permanent source images or .meta files in Assets/Resources or Assets/StreamingAssets!)
                if (Directory.Exists(tempResEnv)) ApplyAndroidTextureOverrides("Assets/Resources/Environments");
                if (Directory.Exists(tempResCardsArt)) ApplyAndroidTextureOverrides("Assets/Resources/CardsArt");
                ApplyAndroidAudioOverrides("Assets/Resources");

                // 6. Switch target & configure max compression PlayerSettings
                EditorUserBuildSettings.SwitchActiveBuildTarget(BuildTargetGroup.Android, BuildTarget.Android);
                EditorUserBuildSettings.buildAppBundle = false;

                PlayerSettings.productName = "Monster Card Game";
                PlayerSettings.companyName = "DeckGame";
                PlayerSettings.SetApplicationIdentifier(NamedBuildTarget.Android, "com.deckgame.monstercardgame");
                PlayerSettings.defaultInterfaceOrientation = UIOrientation.AutoRotation;
                PlayerSettings.allowedAutorotateToLandscapeLeft = true;
                PlayerSettings.allowedAutorotateToLandscapeRight = true;
                PlayerSettings.allowedAutorotateToPortrait = false;
                PlayerSettings.allowedAutorotateToPortraitUpsideDown = false;

                PlayerSettings.SetScriptingBackend(NamedBuildTarget.Android, ScriptingImplementation.IL2CPP);
                PlayerSettings.Android.targetArchitectures = AndroidArchitecture.ARM64;
                PlayerSettings.SetManagedStrippingLevel(NamedBuildTarget.Android, ManagedStrippingLevel.High);
                PlayerSettings.stripEngineCode = true;
                PlayerSettings.Android.minSdkVersion = AndroidSdkVersions.AndroidApiLevel26;
                PlayerSettings.Android.targetSdkVersion = AndroidSdkVersions.AndroidApiLevel34;
                PlayerSettings.Android.useCustomKeystore = false;

                BuildScene();

                BuildPlayerOptions opts = new BuildPlayerOptions
                {
                    scenes = new[] { "Assets/Scenes/MainBattleScene.unity" },
                    locationPathName = apkPath,
                    target = BuildTarget.Android,
                    options = BuildOptions.CompressWithLz4HC
                };

                BuildReport report = BuildPipeline.BuildPlayer(opts);
                BuildSummary summary = report.summary;

                if (summary.result == BuildResult.Succeeded && File.Exists(apkPath))
                {
                    long bytes = new FileInfo(apkPath).Length;
                    Debug.Log($"🎉 Android APK Build Succeeded! Size: {bytes / (1024f * 1024f):F2} MB ({bytes} bytes). Path: {apkPath}");
                }
                else
                {
                    Debug.LogError($"❌ Android APK Build Failed: {summary.result} (errors: {summary.totalErrors})");
                }
            }
            finally
            {
                // 7. Always restore original PC StreamingAssets and clean temporary Android staging from Resources
                try
                {
                    if (Directory.Exists(tempResEnv)) Directory.Delete(tempResEnv, true);
                    string envMeta = tempResEnv + ".meta";
                    if (File.Exists(envMeta)) File.Delete(envMeta);

                    if (Directory.Exists(tempResCardsArt)) Directory.Delete(tempResCardsArt, true);
                    string caMeta = tempResCardsArt + ".meta";
                    if (File.Exists(caMeta)) File.Delete(caMeta);

                    if (movedStreamingAssets && Directory.Exists(saBackupPath))
                    {
                        if (Directory.Exists(saFullPath)) Directory.Delete(saFullPath, true);
                        string saMeta = saFullPath + ".meta";
                        if (!Directory.Exists(saFullPath))
                        {
                            Directory.Move(saBackupPath, saFullPath);
                        }
                    }

                    AssetDatabase.Refresh();
                    EditorUserBuildSettings.SwitchActiveBuildTarget(BuildTargetGroup.Standalone, BuildTarget.StandaloneWindows64);
                }
                catch (Exception restoreEx)
                {
                    Debug.LogError($"⚠️ Error during PC project restore: {restoreEx.Message}");
                }
            }
        }

        private static void CopyCardsArtFolderToTempResources(string saBackupPath, string subFolder, string tempResCardsArt)
        {
            string srcDir = Path.Combine(saBackupPath, "CardsArt", subFolder);
            if (!Directory.Exists(srcDir)) return;

            string dstDir = Path.Combine(tempResCardsArt, subFolder);
            Directory.CreateDirectory(dstDir);
            foreach (string f in Directory.GetFiles(srcDir))
            {
                string ext = Path.GetExtension(f).ToLowerInvariant();
                if (ext == ".png" || ext == ".jpg" || ext == ".jpeg")
                {
                    File.Copy(f, Path.Combine(dstDir, Path.GetFileName(f)), true);
                }
            }
        }

        private static void ApplyAndroidTextureOverrides(string rootFolder)
        {
            string[] guids = AssetDatabase.FindAssets("t:Texture2D", new[] { rootFolder });
            foreach (string guid in guids)
            {
                string path = AssetDatabase.GUIDToAssetPath(guid);
                if (string.IsNullOrEmpty(path)) continue;
                var importer = AssetImporter.GetAtPath(path) as TextureImporter;
                if (importer == null) continue;

                string lower = path.ToLowerInvariant();
                int maxSize = 512;
                if (lower.Contains("arena_ground") || lower.Contains("hand_tray") || lower.Contains("card_frame_") || lower.Contains("environments/") || lower.Contains("ui_"))
                {
                    maxSize = 1024;
                }
                if (lower.Contains("cardsart/leaders/"))
                {
                    maxSize = 256; // 154x154 circular medallions stay crisp at 256px and compress tiny
                }
                else if (lower.Contains("cardsart/monsters/") || lower.Contains("cardsart/covenants/"))
                {
                    maxSize = 512; // Keeps all monster & covenant artwork crisp while keeping APK compact (~65KB/tex ASTC 8x8)
                }

                var settings = importer.GetPlatformTextureSettings("Android");
                settings.overridden = true;
                settings.name = "Android";
                settings.maxTextureSize = maxSize;
                if (lower.Contains("ui_master_board_frame"))
                {
                    importer.mipmapEnabled = false;
                    importer.alphaIsTransparency = true;
                    importer.npotScale = TextureImporterNPOTScale.None;
                    settings.maxTextureSize = 4096;
                    settings.format = TextureImporterFormat.ASTC_4x4;
                    settings.compressionQuality = 80;
                }
                else
                {
                    settings.format = TextureImporterFormat.ASTC_8x8;
                    settings.compressionQuality = 35;
                }
                importer.SetPlatformTextureSettings(settings);
                importer.SaveAndReimport();
            }
        }

        private static void ApplyAndroidAudioOverrides(string rootFolder)
        {
            string[] guids = AssetDatabase.FindAssets("t:AudioClip", new[] { rootFolder });
            foreach (string guid in guids)
            {
                string path = AssetDatabase.GUIDToAssetPath(guid);
                if (string.IsNullOrEmpty(path)) continue;
                var importer = AssetImporter.GetAtPath(path) as AudioImporter;
                if (importer == null) continue;

                bool isAmbientEnv = path.ToLowerInvariant().Contains("environments/");
                var sample = importer.GetOverrideSampleSettings("Android");
                sample.compressionFormat = AudioCompressionFormat.Vorbis;
                sample.quality = isAmbientEnv ? 0.15f : 0.35f;
                sample.loadType = isAmbientEnv ? AudioClipLoadType.Streaming : AudioClipLoadType.CompressedInMemory;
                sample.sampleRateSetting = AudioSampleRateSetting.OverrideSampleRate;
                sample.sampleRateOverride = isAmbientEnv ? 22050u : 32000u;

                if (isAmbientEnv)
                {
                    importer.forceToMono = true;
                }
                importer.SetOverrideSampleSettings("Android", sample);
                importer.SaveAndReimport();
            }
        }
    }
}
#endif
