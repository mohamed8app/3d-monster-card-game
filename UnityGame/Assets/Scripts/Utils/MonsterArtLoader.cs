using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;
using MonsterCardGame.Data;

namespace MonsterCardGame.Utils
{
    /// <summary>
    /// Smart ID-based artwork loader for Monsters, Spells, and Environment cards.
    /// Automatically loads images by Card ID (e.g. 599.jpg) from disk or Resources/CardsArt.
    /// </summary>
    public static class MonsterArtLoader
    {
        private static readonly Dictionary<string, Texture2D> textureCache = new Dictionary<string, Texture2D>();
        private static readonly Dictionary<string, Sprite> spriteCache = new Dictionary<string, Sprite>();
        private static readonly Dictionary<string, Sprite> inspectorSpriteCache = new Dictionary<string, Sprite>();
        private static readonly Dictionary<string, List<Texture2D>> standbyFramesCache = new Dictionary<string, List<Texture2D>>();
        private static readonly Dictionary<string, Texture2D> depthTextureCache = new Dictionary<string, Texture2D>();
        private static readonly HashSet<string> missingTextureKeys = new HashSet<string>();
        private static readonly string[] SupportedExtensions = { ".png", ".jpg", ".jpeg", ".webp" };
        private static readonly string[] SubfolderCandidates = { "", "Monsters", "Spells", "Environments", "Leaders", "Covenants", "Tokens" };

        // Strict Frame-Only Isolation Mode: card artwork is isolated outside the game structure so only authentic card frames render cleanly.
        public static bool IsolateCardArtwork = true;

        public static string ResolveCardIdKey(CardData data)
        {
            if (data == null) return string.Empty;
            if (data.id > 0) return data.id.ToString();
            if (!string.IsNullOrEmpty(data.name)) return data.name.Trim();
            return string.Empty;
        }

        private static string BuildArtCacheKey(CardData data, string key, bool allowLeaderArt)
        {
            if (allowLeaderArt) return $"leader_{key}";
            if (data != null && (data.id <= 0 || data.id >= 9000) && !string.IsNullOrEmpty(data.name))
                return $"tok_{data.id}_{data.name.Trim().ToLowerInvariant()}";
            return key;
        }

        public static Sprite GetCardSprite(CardData data)
        {
            bool allowCustomArt = (data != null && (data.cardType == CardType.Leader || data.cardType == CardType.Monster || data.cardType == CardType.Covenant || data.cardType == CardType.Spell));
            if (IsolateCardArtwork && !allowCustomArt) return null;
            string key = ResolveCardIdKey(data);
            if (string.IsNullOrEmpty(key)) return null;

            bool allowLeaderArt = (data != null && data.cardType == CardType.Leader);
            string cacheKey = BuildArtCacheKey(data, key, allowLeaderArt);
            if (spriteCache.TryGetValue(cacheKey, out Sprite cached) && cached != null)
            {
                return cached;
            }

            Texture2D tex = LoadCardTexture(key);
            if (tex == null && data != null && (data.id <= 0 || data.id >= 9000) && !string.IsNullOrEmpty(data.name))
            {
                tex = LoadNamedTokenTexture(data.name);
            }
            if (tex == null && allowLeaderArt)
            {
                string fallbackKey = ResolveLeaderFallbackKey(data);
                if (!string.IsNullOrEmpty(fallbackKey))
                {
                    tex = LoadTextureByVariantKey(fallbackKey, false);
                }
            }
            if (tex != null)
            {
                // Full uncropped texture for Spells, Leaders/Spirits, and Environments
                bool isFullFrameCard = (data != null && (data.cardType == CardType.Spell || data.cardType == CardType.Leader || data.cardType == CardType.Environment));
                Sprite closeUp = isFullFrameCard
                    ? Sprite.Create(tex, new Rect(0, 0, tex.width, tex.height), new Vector2(0.5f, 0.5f), 100f)
                    : CreateFocusedSpriteFromTexture(tex, 0.02f, 0.06f, 0.96f, 0.92f);
                if (closeUp != null)
                {
                    spriteCache[cacheKey] = closeUp;
                    return closeUp;
                }
            }

            return null;
        }

        public static Sprite GetMonsterStageSprite(MonsterCardGame.Core.MonsterInstance unit)
        {
            if (unit == null || unit.data == null) return null;
            if (unit.isEvolving && unit.evoStage >= 2 && unit.data.id > 0)
            {
                string stageKey = $"{unit.data.id}_s{unit.evoStage}";
                if (spriteCache.TryGetValue(stageKey, out Sprite cachedStage) && cachedStage != null)
                    return cachedStage;
                Texture2D stageTex = LoadCardTexture(stageKey);
                if (stageTex != null)
                {
                    Sprite sp = CreateFocusedSpriteFromTexture(stageTex, 0.02f, 0.06f, 0.96f, 0.92f);
                    if (sp != null)
                    {
                        spriteCache[stageKey] = sp;
                        return sp;
                    }
                }
            }
            return GetCardSprite(unit.data);
        }

        private static Texture2D LoadNamedTokenTexture(string rawName)
        {
            if (string.IsNullOrWhiteSpace(rawName)) return null;
            string norm = rawName.Trim().ToLowerInvariant();
            // Strip trailing " token" if present
            if (norm.EndsWith(" token")) norm = norm.Substring(0, norm.Length - 6).Trim();
            var sb = new System.Text.StringBuilder(norm.Length);
            bool prevUnderscore = false;
            foreach (char ch in norm)
            {
                if ((ch >= 'a' && ch <= 'z') || (ch >= '0' && ch <= '9'))
                {
                    sb.Append(ch);
                    prevUnderscore = false;
                }
                else if (!prevUnderscore)
                {
                    sb.Append('_');
                    prevUnderscore = true;
                }
            }
            string slug = sb.ToString().Trim('_');
            if (string.IsNullOrEmpty(slug)) return null;

            // Map Polymorph Sheep / Goat / Cursed Hex-Effigy aliases to token_goat
            var candidates = new List<string>();
            if (slug == "sheep" || slug == "goat" || slug == "cursed_ram" || slug == "cursed_hex_effigy")
            {
                candidates.Add("token_goat");
            }
            else
            {
                candidates.Add($"token_{slug}");
                candidates.Add(slug);
                // If a clone spell copied a token (e.g. "Phantom Wild Cub"), strip clone prefix as fallback
                string[] clonePrefixes = { "phantom_", "doppel_", "mirage_", "wraith_" };
                foreach (string pfx in clonePrefixes)
                {
                    if (slug.StartsWith(pfx) && slug.Length > pfx.Length)
                    {
                        string baseSlug = slug.Substring(pfx.Length);
                        if (baseSlug == "sheep" || baseSlug == "goat" || baseSlug == "cursed_ram" || baseSlug == "cursed_hex_effigy")
                        {
                            candidates.Add("token_goat");
                        }
                        else
                        {
                            candidates.Add($"token_{baseSlug}");
                            candidates.Add(baseSlug);
                        }
                        break;
                    }
                }
            }

            foreach (string cand in candidates)
            {
                Texture2D resTex = Resources.Load<Texture2D>($"Tokens/{cand}");
                if (resTex != null) return resTex;
                Texture2D diskTex = LoadCardTexture(cand);
                if (diskTex != null) return diskTex;
            }
            return null;
        }

        private static string ResolveLeaderFallbackKey(CardData data)
        {
            if (data == null || data.cardType != CardType.Leader) return null;

            // 1. Exact ID / archetype portrait mapping across the 22 circular medallions
            switch (data.id)
            {
                // Celestials (11..16)
                case 11: case 12: case 15: return "leader_celestials_priestess";
                case 13: case 14: return "leader_celestials_seraph";
                case 16: return "leader_celestials_seraph"; // overridden by 16.png if present

                // Demons (17..22)
                case 17: return "leader_demons_lord"; // overridden by 17.png if present
                case 18: case 19: return "leader_demons_lord";
                case 20: case 21: case 22: return "leader_demons_baroness";

                // Undead (23..28)
                case 23: case 25: case 28: return "leader_ghosts_queen";
                case 24: case 26: case 27: return "leader_ghosts_archlich";

                // Mages (29..34)
                case 29: case 30: case 32: case 33: return "leader_mages_archmagus";
                case 31: case 34: return "leader_mages_voidseer";

                // Warriors (35..40)
                case 35: case 36: case 37: case 39: case 40: return "leader_warriors_marshal";
                case 38: return "leader_warriors_maiden";

                // Abyssals (41..46)
                case 41: case 42: case 44: case 45: case 46: return "leader_dwarves_forgeking";
                case 43: return "leader_dwarves_runesmith";

                // Giants (47..52)
                case 47: case 48: case 50: case 51: case 52: return "leader_giants_titan";
                case 49: return "leader_giants_matriarch";

                // Hybrids (53..58)
                case 53: case 58: return "leader_elves_elder";
                case 54: case 55: case 56: case 57: return "leader_elves_archer";

                // Beasts (59..64)
                case 60: case 61: case 62: case 63: return "leader_beasts_fenrir";
                case 59: case 64: return "leader_beasts_huntress";

                // Insects (65..70)
                case 65: case 69: return "leader_insects_queen";
                case 66: case 67: case 68: case 70: return "leader_insects_emperor";
            }

            // 2. Fallback by Tribe if synthetic/custom ID
            string t = (data.tribe ?? "").Trim().ToLowerInvariant();
            return t switch
            {
                "celestials" or "celestial" => "leader_celestials_seraph",
                "demons" or "demon" => "leader_demons_lord",
                "undead" => "leader_ghosts_archlich",
                "mages" or "mage" => "leader_mages_archmagus",
                "warriors" or "warrior" => "leader_warriors_marshal",
                "abyssals" or "abyssal" => "leader_dwarves_forgeking",
                "giants" or "giant" => "leader_giants_titan",
                "hybrids" or "hybrid" => "leader_elves_archer",
                "beasts" or "beast" => "leader_beasts_fenrir",
                "insects" or "insect" => "leader_insects_emperor",
                _ => null
            };
        }

        private static readonly Dictionary<string, Sprite> _envFramedCache = new Dictionary<string, Sprite>(StringComparer.OrdinalIgnoreCase);

        /// <summary>
        /// Returns the exact full composite framed card artwork for Environment cards (including element frame, top cost socket, and infinity tokens).
        /// </summary>
        public static Sprite GetEnvironmentFramedSprite(CardData data)
        {
            if (IsolateCardArtwork || data == null) return null;
            string key = ResolveCardIdKey(data);
            if (string.IsNullOrEmpty(key)) return null;

            if (_envFramedCache.TryGetValue(key, out Sprite cached) && cached != null)
            {
                return cached;
            }

            string framedKey = $"{key}_framed";
            Texture2D tex = LoadTextureByVariantKey(framedKey, false);
            if (tex == null && !string.IsNullOrEmpty(data.element))
            {
                string elemKey = data.element.ToLowerInvariant();
                tex = LoadTextureByVariantKey($"env_{elemKey}_framed", false);
                if (tex == null && elemKey == "sand")
                    tex = LoadTextureByVariantKey("env_desert_framed", false);
            }

            if (tex != null)
            {
                Sprite sprite = Sprite.Create(tex, new Rect(0, 0, tex.width, tex.height), new Vector2(0.5f, 0.5f), 100f);
                _envFramedCache[key] = sprite;
                return sprite;
            }

            return null;
        }

        public static Sprite GetInspectorSprite(CardData data)
        {
            bool allowCustomArt = (data != null && (data.cardType == CardType.Leader || data.cardType == CardType.Monster || data.cardType == CardType.Covenant || data.cardType == CardType.Spell));
            if (IsolateCardArtwork && !allowCustomArt) return null;
            string key = ResolveCardIdKey(data);
            if (string.IsNullOrEmpty(key)) return null;

            bool allowLeaderArt = (data != null && data.cardType == CardType.Leader);
            string cacheKey = BuildArtCacheKey(data, key, allowLeaderArt);
            if (inspectorSpriteCache.TryGetValue(cacheKey, out Sprite cached) && cached != null)
            {
                return cached;
            }

            if (data != null && data.cardType == CardType.Environment)
            {
                Sprite envFramed = GetEnvironmentFramedSprite(data);
                if (envFramed != null)
                {
                    inspectorSpriteCache[cacheKey] = envFramed;
                    return envFramed;
                }
            }

            Texture2D tex = LoadCardTexture(key);
            if (tex == null && data != null && (data.id <= 0 || data.id >= 9000) && !string.IsNullOrEmpty(data.name))
            {
                tex = LoadNamedTokenTexture(data.name);
            }
            if (tex == null && allowLeaderArt)
            {
                string fallbackKey = ResolveLeaderFallbackKey(data);
                if (!string.IsNullOrEmpty(fallbackKey))
                {
                    tex = LoadTextureByVariantKey(fallbackKey, false);
                }
            }
            if (tex != null)
            {
                bool isFullFrameCard = (data != null && (data.cardType == CardType.Spell || data.cardType == CardType.Leader || data.cardType == CardType.Environment));
                Sprite showcase = isFullFrameCard
                    ? Sprite.Create(tex, new Rect(0, 0, tex.width, tex.height), new Vector2(0.5f, 0.5f), 100f)
                    : CreateFocusedSpriteFromTexture(tex, 0.02f, 0.22f, 0.96f, 0.75f);
                if (showcase != null)
                {
                    inspectorSpriteCache[cacheKey] = showcase;
                    return showcase;
                }
            }

            return GetCardSprite(data);
        }

        public static Sprite GetInspectorStageSprite(MonsterCardGame.Core.MonsterInstance unit)
        {
            if (unit == null || unit.data == null) return null;
            if (unit.isEvolving && unit.evoStage >= 2 && unit.data.id > 0)
            {
                string stageKey = $"{unit.data.id}_s{unit.evoStage}";
                string cacheKey = $"insp_{stageKey}";
                if (inspectorSpriteCache.TryGetValue(cacheKey, out Sprite cachedStage) && cachedStage != null)
                    return cachedStage;
                Texture2D stageTex = LoadCardTexture(stageKey);
                if (stageTex != null)
                {
                    Sprite showcase = CreateFocusedSpriteFromTexture(stageTex, 0.02f, 0.22f, 0.96f, 0.75f);
                    if (showcase != null)
                    {
                        inspectorSpriteCache[cacheKey] = showcase;
                        return showcase;
                    }
                }
            }
            return GetInspectorSprite(unit.data);
        }

        private static readonly Dictionary<string, Sprite> _elementalFrameCache = new Dictionary<string, Sprite>(StringComparer.OrdinalIgnoreCase);
        private static Material _roundedCardClipMat;

        /// <summary>
        /// Shared GPU rounded-corner clip material matching the 1790x2240 elemental frame's exact corner radius.
        /// Eliminates all stray corner pixels / white matte specks on both FrameOverlay and MonsterArt without touching any PNG files!
        /// </summary>
        public static Material GetRoundedCardClipMaterial()
        {
            if (_roundedCardClipMat == null)
            {
                Shader sh = Resources.Load<Shader>("Shaders/CardRoundedCornerClipUI") ?? Shader.Find("UI/CardRoundedCornerClip");
                if (sh != null)
                {
                    _roundedCardClipMat = new Material(sh);
                    _roundedCardClipMat.hideFlags = HideFlags.HideAndDontSave;
                }
            }
            return _roundedCardClipMat;
        }

        public static Sprite GetCardFrameOverlaySprite(string element = "Fire")
        {
            if (string.IsNullOrWhiteSpace(element)) element = "Fire";
            string cleanElem = element.Trim().ToLowerInvariant();
            string frameFileElem = (cleanElem == "sand") ? "desert" : cleanElem;

            if (_elementalFrameCache.TryGetValue(cleanElem, out Sprite cached) && cached != null)
            {
                return cached;
            }

            string[] nameVariants = {
                $"card_frame_{cleanElem}",
                $"card_frame_{cleanElem}.png",
                $"card_frame_{frameFileElem}",
                $"card_frame_{frameFileElem}.png",
                "card_frame_overlay",
                "card_frame_overlay.png",
                "card_frame_fire",
                "card_frame_fire.png"
            };

            Texture2D tex = null;

            // 1. Check Resources FIRST (GPU-compressed DXT5/BC7; avoids CPU PNG decoding stall)
            foreach (var variant in nameVariants)
            {
                string resName = variant.EndsWith(".png") ? variant.Substring(0, variant.Length - 4) : variant;
                tex = Resources.Load<Texture2D>(resName);
                if (tex != null) break;
            }

            // 2. Fallback to StreamingAssets / external disk overrides only if missing from Resources
            if (tex == null && Application.isPlaying)
            {
                foreach (var variant in nameVariants)
                {
                    string filename = variant.EndsWith(".png") ? variant : variant + ".png";
                    string streamPath = Path.Combine(Application.streamingAssetsPath, filename);
                    if (File.Exists(streamPath))
                    {
                        tex = LoadTextureFromDisk(streamPath);
                        if (tex != null) break;
                    }
                }
            }

            // 3. Check external disk search directories at runtime
            if (tex == null && Application.isPlaying)
            {
                string[] baseDirs = GetSearchDirectories();
                foreach (string baseDir in baseDirs)
                {
                    if (string.IsNullOrEmpty(baseDir) || !Directory.Exists(baseDir)) continue;
                    foreach (var variant in nameVariants)
                    {
                        string filename = variant.EndsWith(".png") ? variant : variant + ".png";
                        string candidate = Path.Combine(baseDir, filename);
                        if (File.Exists(candidate))
                        {
                            tex = LoadTextureFromDisk(candidate);
                            if (tex != null) break;
                        }
                    }
                    if (tex != null) break;
                }
            }

            if (tex != null)
            {
                tex.filterMode = FilterMode.Trilinear;
                tex.anisoLevel = 16;
                tex.mipMapBias = -0.45f;
                Sprite sprite = Sprite.Create(tex, new Rect(0, 0, tex.width, tex.height), new Vector2(0.5f, 0.5f));
                _elementalFrameCache[cleanElem] = sprite;
                return sprite;
            }

            return null;
        }

        private static readonly Dictionary<string, Sprite> _clanEmblemCache = new Dictionary<string, Sprite>(StringComparer.OrdinalIgnoreCase);

        public static Sprite GetClanEmblemSprite(string tribe)
        {
            if (string.IsNullOrWhiteSpace(tribe) || tribe.Equals("None", StringComparison.OrdinalIgnoreCase))
            {
                return null;
            }

            string cleanTribe = tribe.Trim().ToLowerInvariant();
            if (_clanEmblemCache.TryGetValue(cleanTribe, out Sprite cached) && cached != null)
            {
                return cached;
            }

            string[] nameVariants = {
                $"clan_emblem_{cleanTribe}",
                $"clan_emblem_{cleanTribe}.png",
                $"tribe_emblem_{cleanTribe}",
                $"tribe_emblem_{cleanTribe}.png"
            };

            Texture2D tex = null;

            // 1. Check Resources FIRST (GPU-compressed assets; zero main-thread PNG decoding)
            foreach (var variant in nameVariants)
            {
                string resName = variant.EndsWith(".png") ? variant.Substring(0, variant.Length - 4) : variant;
                tex = Resources.Load<Texture2D>(resName);
                if (tex != null) break;
            }

            // 2. Fallback to StreamingAssets only if missing from Resources
            if (tex == null && Application.isPlaying)
            {
                foreach (var variant in nameVariants)
                {
                    string filename = variant.EndsWith(".png") ? variant : variant + ".png";
                    string streamPath = Path.Combine(Application.streamingAssetsPath, filename);
                    if (File.Exists(streamPath))
                    {
                        tex = LoadTextureFromDisk(streamPath);
                        if (tex != null) break;
                    }
                }
            }

            // 3. Check external disk search directories at runtime
            if (tex == null && Application.isPlaying)
            {
                string[] baseDirs = GetSearchDirectories();
                foreach (string baseDir in baseDirs)
                {
                    if (string.IsNullOrEmpty(baseDir) || !Directory.Exists(baseDir)) continue;
                    foreach (var variant in nameVariants)
                    {
                        string filename = variant.EndsWith(".png") ? variant : variant + ".png";
                        string candidate = Path.Combine(baseDir, filename);
                        if (File.Exists(candidate))
                        {
                            tex = LoadTextureFromDisk(candidate);
                            if (tex != null) break;
                        }
                    }
                    if (tex != null) break;
                }
            }

            if (tex != null)
            {
                tex.filterMode = FilterMode.Trilinear;
                tex.anisoLevel = 16;
                tex.mipMapBias = -0.45f;
                Sprite sprite = Sprite.Create(tex, new Rect(0, 0, tex.width, tex.height), new Vector2(0.5f, 0.5f));
                _clanEmblemCache[cleanTribe] = sprite;
                return sprite;
            }

            return null;
        }

        private static Texture2D LoadCardTexture(string key)
        {
            return LoadTextureByVariantKey(key, true);
        }

        private static Texture2D LoadTextureByVariantKey(string key, bool allowPrefixVariants)
        {
            if (string.IsNullOrEmpty(key)) return null;

            if (textureCache.TryGetValue(key, out Texture2D cachedTex) && cachedTex != null)
            {
                return cachedTex;
            }
            if (missingTextureKeys.Contains(key))
            {
                return null;
            }

            string[] baseDirs = GetSearchDirectories();
            string[] fileVariants = allowPrefixVariants
                ? new[] { key, $"monster_{key}", $"spell_{key}", $"card_{key}" }
                : new[] { key };

            foreach (string baseDir in baseDirs)
            {
                if (string.IsNullOrEmpty(baseDir) || !Directory.Exists(baseDir)) continue;

                foreach (string sub in SubfolderCandidates)
                {
                    string targetDir = string.IsNullOrEmpty(sub) ? baseDir : Path.Combine(baseDir, sub);
                    if (!Directory.Exists(targetDir)) continue;

                    foreach (string nameVar in fileVariants)
                    {
                        foreach (string ext in SupportedExtensions)
                        {
                            string fullPath = Path.Combine(targetDir, nameVar + ext);
                            if (File.Exists(fullPath))
                            {
                                Texture2D diskTex = LoadTextureFromDisk(fullPath);
                                if (diskTex != null)
                                {
                                    textureCache[key] = diskTex;
                                    return diskTex;
                                }
                            }
                        }
                    }
                }
            }

            string[] resourcePaths = {
                $"CardsArt/{key}",
                $"CardsArt/Monsters/{key}",
                $"CardsArt/Spells/{key}",
                $"CardsArt/Leaders/{key}",
                $"CardsArt/Covenants/{key}",
                $"CardsArt/Environments/{key}",
                $"Monsters/{key}",
                $"Spells/{key}",
                $"Leaders/{key}",
                $"Covenants/{key}",
                $"Environments/{key}",
                key
            };

            foreach (string resPath in resourcePaths)
            {
                Texture2D resTex = Resources.Load<Texture2D>(resPath);
                if (resTex != null)
                {
                    resTex.wrapMode = TextureWrapMode.Clamp;
                    resTex.filterMode = FilterMode.Trilinear;
                    resTex.anisoLevel = 16;
                    resTex.mipMapBias = -0.65f;
                    textureCache[key] = resTex;
                    return resTex;
                }
            }

            missingTextureKeys.Add(key);
            return null;
        }

        /// <summary>
        /// Returns true when a custom artwork texture (disk or Resources) resolves for this card.
        /// Used to gate playable Commander Spirits until their portrait medallion asset exists.
        /// </summary>
        public static bool HasCustomCardArt(CardData data)
        {
            bool allowCustomArt = (data != null && (data.cardType == CardType.Leader || data.cardType == CardType.Monster || data.cardType == CardType.Covenant || data.cardType == CardType.Spell));
            if (IsolateCardArtwork && !allowCustomArt) return false;
            string key = ResolveCardIdKey(data);
            if (string.IsNullOrEmpty(key)) return false;
            if (LoadCardTexture(key) != null) return true;
            if (data != null && data.cardType == CardType.Leader)
            {
                string fallbackKey = ResolveLeaderFallbackKey(data);
                return !string.IsNullOrEmpty(fallbackKey) && LoadTextureByVariantKey(fallbackKey, false) != null;
            }
            return false;
        }

        /// <summary>
        /// Loads standby idle frame sequence ([key, key_idle_1, key_idle_2, ...]) if available.
        /// </summary>
        public static List<Texture2D> GetStandbyFrameTextures(CardData data)
        {
            if (IsolateCardArtwork) return null;
            string key = ResolveCardIdKey(data);
            if (string.IsNullOrEmpty(key)) return null;

            if (standbyFramesCache.TryGetValue(key, out var cachedList) && cachedList != null)
            {
                return cachedList;
            }

            var frames = new List<Texture2D>();
            Texture2D baseTex = LoadCardTexture(key);
            if (baseTex != null)
            {
                frames.Add(baseTex);
                for (int idx = 1; idx <= 12; idx++)
                {
                    Texture2D idleTex = LoadTextureByVariantKey($"{key}_idle_{idx}", false);
                    if (idleTex == null) break;
                    frames.Add(idleTex);
                }
            }

            standbyFramesCache[key] = frames;
            return frames;
        }

        /// <summary>
        /// Loads optional grayscale depth map (key_depth) for 2.5D parallax standby motion.
        /// </summary>
        public static Texture2D GetMonsterDepthTexture(CardData data)
        {
            if (IsolateCardArtwork) return null;
            string key = ResolveCardIdKey(data);
            if (string.IsNullOrEmpty(key)) return null;

            if (depthTextureCache.TryGetValue(key, out Texture2D cached))
            {
                return cached;
            }

            Texture2D depthTex = LoadTextureByVariantKey($"{key}_depth", false);
            depthTextureCache[key] = depthTex;
            return depthTex;
        }

        public static bool HasStandby25DAssets(CardData data)
        {
            if (IsolateCardArtwork || data == null || data.cardType != CardType.Monster) return false;
            if (GetMonsterDepthTexture(data) != null) return true;
            var frames = GetStandbyFrameTextures(data);
            return frames != null && frames.Count > 1;
        }

        public static Sprite GetMonsterSprite(CardData data)
        {
            return GetCardSprite(data);
        }

        /// <summary>
        /// Scans all custom art folders on disk and Resources/CardsArt to return all Card IDs that currently have custom artwork.
        /// </summary>
        private static HashSet<int> _cachedArtIds = null;
        private static HashSet<string> _cachedArtNames = null;

        public static void InvalidateArtAvailabilityCache()
        {
            _cachedArtIds = null;
            _cachedArtNames = null;
        }

        private static void EnsureArtAvailabilityIndex()
        {
            if (_cachedArtIds != null && _cachedArtNames != null) return;
            _cachedArtIds = new HashSet<int>();
            _cachedArtNames = new HashSet<string>(StringComparer.OrdinalIgnoreCase);

            string[] baseDirs = GetSearchDirectories();
            foreach (string baseDir in baseDirs)
            {
                if (string.IsNullOrEmpty(baseDir) || !Directory.Exists(baseDir)) continue;
                foreach (string sub in SubfolderCandidates)
                {
                    string targetDir = string.IsNullOrEmpty(sub) ? baseDir : Path.Combine(baseDir, sub);
                    if (!Directory.Exists(targetDir)) continue;
                    try
                    {
                        string[] files = Directory.GetFiles(targetDir);
                        for (int f = 0; f < files.Length; f++)
                        {
                            string file = files[f];
                            string ext = Path.GetExtension(file).ToLowerInvariant();
                            bool validExt = false;
                            for (int i = 0; i < SupportedExtensions.Length; i++)
                            {
                                if (SupportedExtensions[i] == ext) { validExt = true; break; }
                            }
                            if (!validExt) continue;

                            string rawName = Path.GetFileNameWithoutExtension(file).Trim();
                            if (!string.IsNullOrEmpty(rawName))
                            {
                                _cachedArtNames.Add(rawName);
                                if (TryParseCardIdFromFileName(rawName, out int parsedId))
                                {
                                    _cachedArtIds.Add(parsedId);
                                }
                            }
                        }
                    }
                    catch { }
                }
            }
        }

        /// <summary>
        /// Zero-VRAM, instant (<0.01ms) artwork existence check using cached disk filename index.
        /// Never loads or uploads any Texture2D to GPU VRAM!
        /// </summary>
        public static bool HasCardArtworkFast(CardData data)
        {
            if (data == null) return false;
            EnsureArtAvailabilityIndex();

            if (data.cardType == CardType.Environment)
            {
                return data.id >= 1 && data.id <= 10;
            }
            if (data.cardType == CardType.Leader)
            {
                return (data.id >= 11 && data.id <= 70) || _cachedArtIds.Contains(data.id);
            }

            if (data.id > 0 && _cachedArtIds.Contains(data.id)) return true;
            string key = ResolveCardIdKey(data);
            if (!string.IsNullOrEmpty(key))
            {
                if (_cachedArtNames.Contains(key)) return true;
                if (_cachedArtNames.Contains("monster_" + key)) return true;
                if (_cachedArtNames.Contains("spell_" + key)) return true;
                if (_cachedArtNames.Contains("card_" + key)) return true;
                if (_cachedArtNames.Contains("covenant_" + key)) return true;
            }
            return false;
        }

        public static HashSet<int> GetAvailableCustomArtCardIds()
        {
            EnsureArtAvailabilityIndex();
            return new HashSet<int>(_cachedArtIds);
        }

        private static bool TryParseCardIdFromFileName(string rawName, out int cardId)
        {
            cardId = 0;
            if (string.IsNullOrEmpty(rawName)) return false;

            string cleaned = rawName.ToLowerInvariant();
            string[] prefixes = { "monster_", "spell_", "card_" };
            foreach (string p in prefixes)
            {
                if (cleaned.StartsWith(p))
                {
                    cleaned = cleaned.Substring(p.Length).Trim();
                    break;
                }
            }

            return int.TryParse(cleaned, out cardId) && cardId > 0;
        }

        private static string[] GetSearchDirectories()
        {
            #if (UNITY_ANDROID || UNITY_IOS) && !UNITY_EDITOR
            return Array.Empty<string>();
            #else
            string dataPath = Application.dataPath;
            return new string[]
            {
                Path.Combine(Application.streamingAssetsPath, "CardsArt"),
                @"D:\deck game\UnityGame\Assets\StreamingAssets\CardsArt",
                @"D:\deck game\Builds\Game_Windows_Exe\MonsterCardGame_Data\StreamingAssets\CardsArt",
                Path.GetFullPath(Path.Combine(dataPath, "../CardsArt")),
                Path.GetFullPath(Path.Combine(dataPath, "Resources/CardsArt")),
                @"D:\deck game\UnityGame\Assets\Resources\CardsArt"
            };
            #endif
        }

        private static Texture2D LoadTextureFromDisk(string filePath)
        {
            try
            {
                byte[] bytes = File.ReadAllBytes(filePath);
                if (bytes == null || bytes.Length == 0) return null;

                Texture2D tex = new Texture2D(2, 2, TextureFormat.RGBA32, true);
                if (tex.LoadImage(bytes))
                {
                    tex.wrapMode = TextureWrapMode.Clamp;
                    tex.filterMode = FilterMode.Trilinear;
                    tex.anisoLevel = 16;
                    tex.mipMapBias = -0.65f;
                    tex.Apply(true, false);
                    return tex;
                }
            }
            catch (Exception ex)
            {
                Debug.LogWarning($"[MonsterArtLoader] Failed to load texture from {filePath}: {ex.Message}");
            }
            return null;
        }

        private static Sprite _cardBackSprite;
        private static Sprite _spellScrollSprite;
        private static readonly Dictionary<string, Sprite> _spellCategoryScrollSprites = new Dictionary<string, Sprite>(StringComparer.OrdinalIgnoreCase);
        private static Sprite _covenantFrameSprite;
        private static Sprite _playerAvatarSprite;
        private static Sprite _enemyAvatarSprite;

        [Serializable]
        private class SpellKindProbe { public string kind; }

        private static readonly HashSet<string> AttackSpellKinds = new HashSet<string>(StringComparer.OrdinalIgnoreCase)
        {
            "dmg_single", "aoe_enemy", "dmg_leader", "cleave_enemy", "execute_enemy",
            "def_slam", "detonate_dots", "random_bolts", "solar_sacrifice", "swarm_bite",
            "barrier_breaker", "board_wipe", "forced_duel", "giant_slayer", "grave_detonate",
            "hero_sacrifice", "mercy_execute", "self_oblivion", "shared_pain"
        };

        private static readonly HashSet<string> CurseSpellKinds = new HashSet<string>(StringComparer.OrdinalIgnoreCase)
        {
            "recall_spell", "mind_control", "melt_enemy_def", "pull_hook_spell", "drain_enemy_mana",
            "reduce_enemy_max_mana", "deck_burn_spell", "shifting_curse", "spy_plant_spell", "polymorph",
            "hand_discard_spell", "counter_betrayal", "counter_stand_alone", "counter_oblivion",
            "counter_exorcism", "swap_atk_enemy",
            "body_swap", "cursed_mirror", "death_prophecy", "delayed_vengeance", "disarm_enemy",
            "double_dot", "double_punish", "fate_link", "forbidden_slot", "gravity_shift",
            "halve_enemy_atk", "hand_tax_dmg", "mana_burn", "memory_lock", "plague_spread",
            "puppet_rebel", "purge_enemy_buffs", "reset_stats", "skill_tax", "slot_trap",
            "vengeful_curse"
        };

        private static readonly HashSet<string> BuffSpellKinds = new HashSet<string>(StringComparer.OrdinalIgnoreCase)
        {
            "buff_ally", "aoe_ally", "heal_leader", "double_skill_1t",
            "grant_double_strike", "boost_skills", "stat_flip", "time_rewind",
            "battle_legacy", "double_atk_1t", "elixir_immortality", "equalize_def",
            "glass_or_iron", "justice_mirror", "martyr_shield", "shadow_split",
            "spawn_tokens", "temp_evolve_hand"
        };

        public static Sprite GetCardBackSprite()
        {
            if (_cardBackSprite != null) return _cardBackSprite;
            _cardBackSprite = LoadSpriteByKey("card_back");
            return _cardBackSprite;
        }

        public static string GetSpellScrollCategory(CardData card)
        {
            if (card == null || string.IsNullOrEmpty(card.v2_ops_json)) return "attack";
            try
            {
                var probe = JsonUtility.FromJson<SpellKindProbe>(card.v2_ops_json);
                string kind = probe != null ? probe.kind : "";
                if (string.IsNullOrEmpty(kind)) return "attack";
                if (AttackSpellKinds.Contains(kind)) return "attack";
                if (CurseSpellKinds.Contains(kind)) return "curse";
                if (BuffSpellKinds.Contains(kind)) return "buff";
                return "utility";
            }
            catch
            {
                return "attack";
            }
        }

        public static Sprite GetSpellScrollSprite()
        {
            if (_spellScrollSprite != null) return _spellScrollSprite;
            _spellScrollSprite = LoadSpriteByKey("card_scroll_spell");
            return _spellScrollSprite;
        }

        private static readonly HashSet<string> PlaystyleScrollKeys = new HashSet<string>(StringComparer.OrdinalIgnoreCase)
        {
            "alpha", "sparta", "pyro", "viper", "bastion",
            "mirage", "hive", "reaper", "tactician", "arcane"
        };

        /// <summary>
        /// Exact measured Unity UI normalized anchor (x, 1 - yFromTop) of the top-center mana gemstone
        /// for each of the 10 Playstyle Spell Scroll frames (1752x2336).
        /// Keeps the mana numeral dead-center inside every unique gemstone at any card scale (PC & Mobile).
        /// </summary>
        public static Vector2 GetSpellScrollManaAnchor(CardData card)
        {
            string psKey = (card != null && !string.IsNullOrEmpty(card.playstyle))
                ? card.playstyle.Trim().ToLowerInvariant()
                : string.Empty;

            switch (psKey)
            {
                case "alpha":     return new Vector2(0.500f, 1f - 0.086f);
                case "arcane":    return new Vector2(0.498f, 1f - 0.095f);
                case "bastion":   return new Vector2(0.500f, 1f - 0.105f);
                case "hive":      return new Vector2(0.496f, 1f - 0.095f);
                case "mirage":    return new Vector2(0.501f, 1f - 0.106f);
                case "pyro":      return new Vector2(0.498f, 1f - 0.102f);
                case "reaper":    return new Vector2(0.499f, 1f - 0.077f);
                case "sparta":    return new Vector2(0.500f, 1f - 0.097f);
                case "tactician": return new Vector2(0.498f, 1f - 0.108f);
                case "viper":     return new Vector2(0.499f, 1f - 0.117f);
                default:          return new Vector2(0.500f, 1f - 0.095f);
            }
        }

        public static Sprite GetSpellScrollSprite(CardData card)
        {
            if (card != null && !string.IsNullOrEmpty(card.playstyle))
            {
                string psKey = card.playstyle.Trim().ToLowerInvariant();
                if (PlaystyleScrollKeys.Contains(psKey))
                {
                    if (_spellCategoryScrollSprites.TryGetValue(psKey, out var cachedPs) && cachedPs != null)
                    {
                        return cachedPs;
                    }
                    Sprite loadedPs = LoadSpriteByKey($"card_scroll_spell_{psKey}");
                    if (loadedPs != null)
                    {
                        _spellCategoryScrollSprites[psKey] = loadedPs;
                        return loadedPs;
                    }
                }
            }

            string cat = GetSpellScrollCategory(card);
            if (_spellCategoryScrollSprites.TryGetValue(cat, out var cached) && cached != null)
            {
                return cached;
            }
            Sprite loaded = LoadSpriteByKey($"card_scroll_spell_{cat}");
            if (loaded != null)
            {
                _spellCategoryScrollSprites[cat] = loaded;
                return loaded;
            }
            return GetSpellScrollSprite();
        }

        public static Sprite GetCovenantFrameSprite()
        {
            if (_covenantFrameSprite != null) return _covenantFrameSprite;
            _covenantFrameSprite = LoadSpriteByKey("card_frame_covenant");
            return _covenantFrameSprite;
        }

        public static Sprite GetPlayerAvatarSprite()
        {
            if (_playerAvatarSprite != null) return _playerAvatarSprite;
            _playerAvatarSprite = LoadSpriteByKey("player_avatar");
            return _playerAvatarSprite;
        }

        public static Sprite GetEnemyAvatarSprite()
        {
            if (_enemyAvatarSprite != null) return _enemyAvatarSprite;
            _enemyAvatarSprite = LoadSpriteByKey("enemy_avatar");
            return _enemyAvatarSprite;
        }

        private static Sprite LoadSpriteByKey(string key)
        {
            Texture2D tex = null;
            string[] extensions = { ".jpg", ".png", ".jpeg" };

            // 1. StreamingAssets override at runtime
            if (Application.isPlaying)
            {
                foreach (var ext in extensions)
                {
                    string p = Path.Combine(Application.streamingAssetsPath, key + ext);
                    if (File.Exists(p))
                    {
                        tex = LoadTextureFromDisk(p);
                        if (tex != null) break;
                    }
                }
            }

            // 2. Resources
            if (tex == null)
            {
                tex = Resources.Load<Texture2D>(key);
            }

            // 3. External search directories at runtime
            if (tex == null && Application.isPlaying)
            {
                string[] baseDirs = GetSearchDirectories();
                foreach (string baseDir in baseDirs)
                {
                    if (string.IsNullOrEmpty(baseDir) || !Directory.Exists(baseDir)) continue;
                    foreach (var ext in extensions)
                    {
                        string p = Path.Combine(baseDir, key + ext);
                        if (File.Exists(p))
                        {
                            tex = LoadTextureFromDisk(p);
                            if (tex != null) break;
                        }
                    }
                    if (tex != null) break;
                }
            }

            if (tex != null)
            {
                tex.filterMode = FilterMode.Trilinear;
                return Sprite.Create(tex, new Rect(0, 0, tex.width, tex.height), new Vector2(0.5f, 0.5f), 100f);
            }
            return null;
        }

        private static Sprite CreateFocusedSpriteFromTexture(Texture2D tex, float normX, float normY, float normW, float normH)
        {
            if (tex == null) return null;
            float x = Mathf.Clamp01(normX) * tex.width;
            float y = Mathf.Clamp01(normY) * tex.height;
            float w = Mathf.Clamp(normW, 0.1f, 1f - normX) * tex.width;
            float h = Mathf.Clamp(normH, 0.1f, 1f - normY) * tex.height;
            return Sprite.Create(tex, new Rect(x, y, w, h), new Vector2(0.5f, 0.5f), 100f);
        }

        public static Color GetElementColor(string element)
        {
            return element switch
            {
                "Fire" => new Color(1f, 0.35f, 0.15f),
                "Water" => new Color(0.2f, 0.65f, 1f),
                "Ice" => new Color(0.4f, 0.9f, 1f),
                "Electric" => new Color(1f, 0.9f, 0.2f),
                "Dark" => new Color(0.6f, 0.25f, 0.85f),
                "Arcane" or "Arcane Monsters" => new Color(0.95f, 0.45f, 0.95f),
                "Desert" or "Sand" => new Color(0.92f, 0.70f, 0.15f),
                "Light" => new Color(1f, 0.95f, 0.55f),
                "Earth" => new Color(0.75f, 0.55f, 0.35f),
                "Air" => new Color(0.4f, 0.95f, 0.75f),
                "Nature" => new Color(0.3f, 0.85f, 0.35f),
                "Forest" => new Color(0.3f, 0.85f, 0.35f),
                _ => new Color(0.85f, 0.85f, 0.9f)
            };
        }

        public static Color GetSpiritCategoryColor(CardData spirit, bool isPlayerFallback = true)
        {
            if (spirit == null)
            {
                return isPlayerFallback
                    ? new Color(0.24f, 0.76f, 1.00f)
                    : new Color(0.96f, 0.28f, 0.28f);
            }

            string tribe = (spirit.tribe ?? "").Trim().ToLowerInvariant();
            switch (tribe)
            {
                case "undead":
                    return new Color(0.28f, 0.92f, 1.00f); // Spectral Ectoplasm Cyan
                case "demons":
                case "demon":
                    return new Color(1.00f, 0.22f, 0.26f); // Hellfire Abyssal Crimson
                case "celestials":
                case "celestial":
                    return new Color(1.00f, 0.88f, 0.34f); // Radiant Solar Gold
                case "mages":
                case "mage":
                    return new Color(0.78f, 0.36f, 1.00f); // Arcane Mystic Violet
                case "warriors":
                case "warrior":
                    return new Color(1.00f, 0.44f, 0.14f); // Blazing Battle Orange-Flame
                case "beasts":
                case "beast":
                    return new Color(0.96f, 0.64f, 0.18f); // Feral Savage Amber
                case "hybrids":
                case "hybrid":
                    return new Color(0.24f, 0.96f, 0.62f); // Sylvan Emerald Flame
                case "abyssals":
                case "abyssal":
                    return new Color(0.92f, 0.56f, 0.22f); // Molten Forge Copper
                case "giants":
                case "giant":
                    return new Color(0.86f, 0.48f, 0.24f); // Tectonic Magma Ochre
                case "insects":
                case "insect":
                    return new Color(0.48f, 0.96f, 0.24f); // Venomous Neon Jade
            }

            return isPlayerFallback
                ? new Color(0.24f, 0.76f, 1.00f)
                : new Color(0.96f, 0.28f, 0.28f);
        }

        public static Color GetSpiritCategorySecondaryColor(CardData spirit, bool isPlayerFallback = true)
        {
            if (spirit == null)
            {
                return isPlayerFallback
                    ? new Color(0.38f, 0.46f, 1.00f)
                    : new Color(1.00f, 0.48f, 0.16f);
            }

            string tribe = (spirit.tribe ?? "").Trim().ToLowerInvariant();
            return tribe switch
            {
                "undead" => new Color(0.56f, 0.36f, 1.00f),
                "demons" or "demon" => new Color(1.00f, 0.52f, 0.12f),
                "celestials" or "celestial" => new Color(1.00f, 0.68f, 0.22f),
                "mages" or "mage" => new Color(0.36f, 0.72f, 1.00f),
                "warriors" or "warrior" => new Color(1.00f, 0.20f, 0.16f),
                "beasts" or "beast" => new Color(0.42f, 0.88f, 0.28f),
                "hybrids" or "hybrid" => new Color(0.36f, 0.85f, 1.00f),
                "abyssals" or "abyssal" => new Color(0.64f, 0.22f, 0.92f),
                "giants" or "giant" => new Color(0.96f, 0.28f, 0.18f),
                "insects" or "insect" => new Color(0.20f, 0.86f, 0.68f),
                _ => Color.Lerp(GetSpiritCategoryColor(spirit, isPlayerFallback), new Color(1f, 0.55f, 0.25f), 0.22f)
            };
        }

        public static string GetArabicTribeName(string tribe)
        {
            return GetTribeDisplayName(tribe);
        }

        public static string GetTribeDisplayName(string tribe)
        {
            if (string.IsNullOrWhiteSpace(tribe)) return "Universal";
            return tribe.Trim().ToLowerInvariant() switch
            {
                "undead" => "Undead",
                "demons" or "demon" => "Demons",
                "celestials" or "celestial" => "Celestials",
                "mages" or "mage" => "Mages",
                "warriors" or "warrior" => "Warriors",
                "beasts" or "beast" => "Beasts",
                "hybrids" or "hybrid" => "Hybrids",
                "abyssals" or "abyssal" => "Abyssals",
                "giants" or "giant" => "Giants",
                "insects" or "insect" => "Insects",
                _ => char.ToUpper(tribe[0]) + tribe.Substring(1).ToLower()
            };
        }

        public static string FormatSpiritTitle(CardData spirit)
        {
            if (spirit == null) return "Commander Spirit";
            bool hasCustomName = !string.IsNullOrEmpty(spirit.name) && !int.TryParse(spirit.name.Trim(), out _);
            if (hasCustomName)
            {
                return spirit.name.Trim();
            }
            if (!string.IsNullOrEmpty(spirit.tribe))
            {
                return $"Commander Spirit: {spirit.tribe}";
            }
            return $"Commander Spirit #{spirit.id}";
        }

        public static Color GetEnvironmentAtmosphereColor(string element)
        {
            return element switch
            {
                "Fire" => new Color(0.18f, 0.08f, 0.08f, 0.95f),
                "Water" => new Color(0.06f, 0.12f, 0.22f, 0.95f),
                "Ice" => new Color(0.07f, 0.15f, 0.24f, 0.95f),
                "Earth" => new Color(0.15f, 0.11f, 0.07f, 0.95f),
                "Electric" => new Color(0.14f, 0.13f, 0.06f, 0.95f),
                "Air" => new Color(0.07f, 0.15f, 0.14f, 0.95f),
                "Nature" => new Color(0.06f, 0.15f, 0.08f, 0.95f),
                "Forest" => new Color(0.06f, 0.15f, 0.08f, 0.95f),
                "Light" => new Color(0.17f, 0.16f, 0.09f, 0.95f),
                "Dark" => new Color(0.09f, 0.05f, 0.15f, 0.95f),
                "Arcane" or "Arcane Monsters" => new Color(0.16f, 0.06f, 0.18f, 0.95f),
                _ => new Color(0.08f, 0.09f, 0.13f, 1f)
            };
        }

        public static string GetElementEmoji(string element)
        {
            return element switch
            {
                "Fire" => "🔥",
                "Water" => "💧",
                "Ice" => "❄️",
                "Earth" => "🪨",
                "Electric" => "⚡",
                "Air" => "🌪️",
                "Nature" => "🌿",
                "Forest" => "🌿",
                "Light" => "✨",
                "Dark" => "🌑",
                "Arcane" or "Arcane Monsters" => "🔮",
                "Desert" or "Sand" => "🏜️",
                _ => "⭐"
            };
        }

        public static string GetSpellIcon(SpellType type)
        {
            int id = (int)type;
            if (id >= 241 && id <= 300)
            {
                return id switch
                {
                    241 or 246 or 251 => "🩸",
                    242 or 250 or 288 => "💎",
                    243 or 270 or 278 => "🛡️",
                    244 => "📜",
                    245 => "🕯️",
                    247 or 290 => "🌑",
                    248 or 249 => "♻️",
                    252 => "⚖️",
                    253 or 257 => "⚡",
                    254 => "🏹",
                    255 or 258 or 296 => "💀",
                    256 or 263 or 294 => "☄️",
                    259 or 273 or 291 => "⚔️",
                    260 => "🌊",
                    261 => "🗿",
                    262 or 286 => "🔱",
                    264 => "👻",
                    265 or 297 => "💥",
                    266 or 298 => "🤝",
                    267 or 282 => "🔄",
                    268 or 279 => "🏅",
                    269 or 283 or 292 => "💢",
                    271 or 276 => "💚",
                    272 or 284 or 285 => "⚡",
                    274 or 280 => "🏰",
                    275 => "📣",
                    277 => "✨",
                    281 => "🩸",
                    287 => "⚖️",
                    289 => "🔗",
                    293 => "🌟",
                    295 => "👥",
                    299 => "🌪️",
                    300 => "⚰️",
                    _ => "🔮"
                };
            }

            return type switch
            {
                SpellType.LinkWingsStrike => "🔗",
                SpellType.CopySupportPassive => "✨",
                SpellType.LinkCenterTwin => "⛓️",
                SpellType.ElementalSynergyShield => "🛡️",
                SpellType.SwapWingWithCenter => "🔄",
                SpellType.PullEnemyCenterToWing => "🧲",
                SpellType.PushEnemyCenterOpenLane => "🌪️",
                SpellType.TeleportAttackerToWeakest => "⚡",
                SpellType.ConvertDefToAtk => "⚔️",
                SpellType.DistributeShieldToWings => "🛡️",
                SpellType.InvertEnemyStats => "🔄",
                SpellType.SiphonDefToAtk => "🩸",
                SpellType.ZeroSkillCostBoost => "⚡",
                SpellType.DoubleStrikeCenter => "🗡️",
                SpellType.CleanseAndFortify => "✨",
                SpellType.SupportBatteryHeal => "💚",
                SpellType.ArcanePiercingShot => "🏹",
                SpellType.DrawTwoAndStrike => "📜",
                SpellType.ReviveFromGraveyard => "💀",
                SpellType.ManaStealAndAOE => "💥",
                SpellType.DirectDamage => "☄️",
                SpellType.BoardAOE => "⚡",
                SpellType.LeaderHeal => "💚",
                SpellType.BoardBuff => "🛡️",
                SpellType.FreezeBoard => "❄️",
                SpellType.DrawAndEnergy => "📜",
                SpellType.LifeDrain => "🩸",
                SpellType.ManaTheft => "🔮",
                SpellType.ExecuteStrongest => "💀",
                SpellType.ArcaneBlast => "💥",
                _ => "✨"
            };
        }

        public static string GetTribeEmoji(string tribe)
        {
            return tribe switch
            {
                "Beasts" => "🐺",
                "Undead" => "💀",
                "Abyssals" => "👁️",
                "Hybrids" => "🦁",
                "Warriors" => "⚔️",
                "Giants" => "🗿",
                "Insects" => "🕷️",
                "Mages" => "🧙",
                "Demons" => "👹",
                "Celestials" => "👼",
                _ => ""
            };
        }

        public static string GetEnvironmentEmoji(string element)
        {
            return element switch
            {
                "Fire" => "🌋",
                "Water" => "🌊",
                "Ice" => "❄️",
                "Earth" => "🪨",
                "Electric" => "⚡",
                "Air" => "🌪️",
                "Nature" => "🌿",
                "Forest" => "🌿",
                "Light" => "✨",
                "Dark" => "🌑",
                "Arcane" or "Arcane Monsters" => "🔮",
                "Desert" or "Sand" => "🏜️",
                _ => "☀️"
            };
        }
    }
}
